"""still, life core service: the hub between input adapters, the ESN core and TouchDesigner.

    python scripts/services/core_service.py                 # live OSC inputs
    python scripts/services/core_service.py --source sim    # no camera/mic needed
    python scripts/services/core_service.py --source replay:last

Listens on ports.core_in for /sl/in/* and /sl/ctrl/*; sends everything to ports.td_in (+ monitors).

Control messages (/sl/ctrl/...):
    horizon f | alpha f | rho f | leak f | input_gain f | noise f | gen_gain f | gen_smooth f
    xmodal f            generated body: 0 reservoir motion .. 1 learned sound->body (needs paired takes)
    source s            live | sim | replay[:<session>]
    record/start [s]    take name           record/stop
    train [s]           last (default) | all | today | name[,name...] -> trains in background, hot-swaps
    model/load s        file in models/ (e.g. core.npz)
    preset s            config/presets/<name>.yaml (params, plus optional source)
    reset               clear reservoir state
    status              force a status message
    matrix s            control matrix config/matrix/<name>.tsv (edits to the file apply live)
    text/<p> f          speaking reservoir: rho leak temp dist chaos rate gate on
    text/preset s       stage | echo | dream        text/retrain        text/reset_corpus
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from shared import config  # noqa: E402
from shared.char_esn import Speaker  # noqa: E402
from shared.engine import CoreModel, Engine, train  # noqa: E402
from shared.matrix import Matrix, default_matrix  # noqa: E402
from shared.osc import Receiver, Sender  # noqa: E402
from shared.recorder import (Recorder, concat_sessions, load_session, resolve_session,  # noqa: E402
                             resolve_sessions)
from shared.schema import Schema  # noqa: E402
from shared.sources import LiveSource, ReplaySource, SimSource  # noqa: E402

DEFAULT_MODEL = config.MODELS / "core.npz"
FALLBACK_MODEL = config.MODELS / "core_sim.npz"
CORPUS = config.CONFIG / "corpus" / "still_life.txt"
LIVE_CORPUS = config.DATA / "corpus_live.txt"       # words heard by STT (gitignored, persists)
MATRICES = config.CONFIG / "matrix"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


class CoreService:
    def __init__(self, schema: Schema, sender: Sender, receiver: Receiver | None, model: CoreModel,
                 model_name: str = "?", n_dancers: int = 2, speaker: bool = True):
        self.schema, self.tx, self.rx = schema, sender, receiver
        self.n_dancers = n_dancers
        self.engine = Engine(schema, model, n_dancers)
        self.model_name = model_name
        self.recorder = Recorder(schema.control_rate)
        self.source = LiveSource(schema, receiver, n_dancers) if receiver else SimSource(schema)
        self.training: threading.Thread | None = None
        self.pending_model: tuple[CoreModel, str] | None = None
        self.message = "started"
        self.ticks = 0
        self.tick_ms = 0.0
        self.A = {s.name: s.address for s in schema.streams.values()}
        self.matrix_path: Path | None = None
        self.matrix_mtime = 0.0
        self.load_matrix("default")
        self.speaker = None
        if speaker:
            try:
                self.speaker = Speaker(CORPUS.read_text(encoding="utf-8"), LIVE_CORPUS, log=log)
            except Exception as e:
                log(f"speaking reservoir disabled: {e}")

    # ---------------- control ----------------
    def handle_ctrl(self, name: str, args: list):
        arg = args[0] if args else None
        try:
            if name in self.engine.params:
                self.engine.set_param(name, float(arg))
                return
            if name == "matrix":
                self.load_matrix(str(arg or "default"))
            elif name.startswith("text/"):
                self.text_ctrl(name[5:], arg)
            elif name == "source":
                self.set_source(str(arg or "live"))
            elif name == "record/start":
                self.recorder.start(str(arg or "take"), {"source": self.source.name,
                                                         "params": dict(self.engine.params)})
                self.say(f"recording {self.recorder.take}")
            elif name == "record/stop":
                p = self.recorder.stop()
                self.say(f"saved {p.name}" if p else "not recording")
            elif name == "train":
                self.start_training(str(arg) if arg else "last")
            elif name == "model/load":
                p = config.MODELS / str(arg)
                self.engine.set_model(CoreModel.load(p))
                self.model_name = p.name
                self.say(f"loaded {p.name}")
            elif name == "preset":
                self.load_preset(str(arg))
            elif name == "reset":
                self.engine.model.esn.reset()
                self.say("reservoir reset")
            elif name == "status":
                self.send_status()
            else:
                self.say(f"unknown control {name}")
        except Exception as e:                     # a bad control message must never stop the show
            self.say(f"ctrl {name} failed: {e}")
            traceback.print_exc()

    def load_matrix(self, name: str):
        path = MATRICES / f"{name}.tsv"
        if not path.exists():
            if name != "default":
                raise FileNotFoundError(f"no matrix {path.name}")
            MATRICES.mkdir(parents=True, exist_ok=True)
            default_matrix().save(path)
        self.matrix_path = path
        self._reload_matrix(force=True)

    def _reload_matrix(self, force=False):
        """Pick up edits to the active matrix file (from TD, Excel or a text editor)."""
        try:
            mt = self.matrix_path.stat().st_mtime
        except OSError:
            return
        if not force and mt == self.matrix_mtime:
            return
        self.matrix_mtime = mt
        try:
            m = Matrix.load(self.matrix_path)
        except Exception as e:
            self.say(f"matrix {self.matrix_path.name} unreadable: {e}")
            return
        self.engine.matrix = m
        warn = f" ({'; '.join(m.warnings[:3])})" if m.warnings else ""
        self.say(f"matrix {m.name}{warn}")

    def text_ctrl(self, sub: str, arg):
        if self.speaker is None:
            raise RuntimeError("speaking reservoir is disabled")
        if sub == "retrain":
            self.speaker.retrain()
        elif sub == "reset_corpus":
            self.speaker.reset_corpus()
            self.say("speaker corpus reset")
        elif sub == "preset":
            self.speaker.set("preset", str(arg))
        else:
            self.speaker.set(sub, float(arg))

    def set_source(self, spec: str):
        if spec == "live":
            if self.rx is None:
                raise RuntimeError("no OSC receiver")
            self.source = LiveSource(self.schema, self.rx, self.n_dancers)
        elif spec == "sim":
            self.source = SimSource(self.schema)
        elif spec.startswith("replay"):
            _, _, which = spec.partition(":")
            path = resolve_session(which or "last")
            self.source = ReplaySource(self.schema, load_session(path), self.n_dancers)
            spec = f"replay:{path.name}"
        else:
            raise ValueError(f"unknown source {spec}")
        self.say(f"source {spec}")

    def load_preset(self, name: str):
        p = config.PRESETS / f"{name}.yaml"
        d = config.load_yaml(p)
        for k, v in (d.get("params") or {}).items():
            self.engine.set_param(k, v)
        if d.get("matrix"):
            self.load_matrix(str(d["matrix"]))
        for k, v in (d.get("text") or {}).items():
            self.text_ctrl(k, v)
        if d.get("source"):
            self.set_source(d["source"])
        self.say(f"preset {name}")

    def start_training(self, which: str):
        if self.training and self.training.is_alive():
            self.say("already training")
            return
        paths = resolve_sessions(which)
        label = paths[0].name if len(paths) == 1 else f"{len(paths)} takes"

        def job():
            try:
                self.say(f"training on {label}...")
                sess = concat_sessions([load_session(p) for p in paths])
                model = train(sess, self.schema, log=lambda m: log(m))
                model.meta["session"] = [p.name for p in paths]
                stamp = time.strftime("%Y%m%d-%H%M%S")
                model.save(config.MODELS / f"core_{stamp}.npz")
                model.save(DEFAULT_MODEL)
                self.pending_model = (model, DEFAULT_MODEL.name)
                r2 = model.meta["holdout_r2"]
                got, hold = r2.get("pose@0.5s"), r2.get("pose@0.5s_hold")
                warn = ""
                if model.meta["tracked_seconds"] < 90:
                    warn = " | short: record 2+ min of movement for a better ghost"
                elif got is not None and hold is not None and got <= hold:
                    warn = " | not beating 'hold' yet: record more varied takes"
                self.say(f"trained on {label} ({model.meta['tracked_seconds']}s tracked, "
                         f"{model.meta['train_seconds']}s) ghost R2={got} vs hold {hold}{warn}")
            except Exception as e:
                self.say(f"training failed: {e}")
                traceback.print_exc()

        self.training = threading.Thread(target=job, daemon=True)
        self.training.start()

    def say(self, msg: str):
        self.message = msg
        log(msg)
        self.send_status()

    def send_status(self):
        st = {"msg": self.message, "source": self.source.name, "model": self.model_name,
              "matrix": self.engine.matrix.name,
              "trained": bool(self.engine.model.meta.get("trained")),
              "recording": self.recorder.active, "rec_seconds": round(self.recorder.seconds, 1),
              "training": bool(self.training and self.training.is_alive()),
              "tick_ms": round(self.tick_ms, 2), "params": self.engine.params}
        self.tx.send("/sl/core/status", [json.dumps(st)])

    # ---------------- tick ----------------
    def tick(self):
        if self.pending_model:
            model, name = self.pending_model
            self.pending_model = None
            self.engine.set_model(model)
            self.model_name = name
        if self.ticks % 30 == 0 and self.matrix_path is not None:
            self._reload_matrix()
        if self.rx:
            for name, args in self.rx.drain(self.rx.ctrl):
                self.handle_ctrl(name, args)
            for stream, args, _ in self.rx.drain(self.rx.text):
                self.recorder.add_text(stream, args)
                if stream == "speech_text":
                    self.tx.send(self.A["speech_text"], args)       # echo for TD display
                    final = len(args) < 2 or bool(args[1])
                    if final and self.speaker and args:
                        self.speaker.hear(str(args[0]))             # what they say becomes its vocabulary

        vec, poses = self.source.read()
        rec = dict(vec)
        for i, p in enumerate(poses):
            rec[f"pose_raw_{i}"] = p
        self.recorder.tick(rec)

        out = self.engine.tick({k: v for k, (v, _) in vec.items()}, poses)
        self.send(out, vec)
        if self.speaker:
            chunk = self.speaker.tick(out["text_drive"], 1.0 / self.schema.control_rate)
            if chunk:
                self.tx.send(self.A["text"], [chunk])
        self.ticks += 1

    def send(self, out: dict, vec: dict):
        A, tx = self.A, self.tx
        for i, live in enumerate(out["pose_live"]):
            tx.send(A["pose_live"] + (f"/{i}" if i else ""), live)
        tx.send("/sl/out/pose/present", [int(p) for p in out["present"]])
        if "pose_pred" in out:
            tx.send(A["pose_pred"], out["pose_pred"])
            tx.send(A["pose_gen"], out["pose_gen"])
        tx.send(A["z"], out["z"])
        tx.send(A["state"], out["state"])
        tx.send(A["audio_params"], out["audio_params"])
        tx.send(A["matrix_out"], out["matrix"])
        if "audio_pred" in out:
            tx.send(A["audio_pred"], out["audio_pred"])
        tx.send(A["pose_feat"], out["pose_feat"])
        for k in ("audio_feat", "speech_rate"):                     # echo inputs for meters
            tx.send(A[k], vec[k][0])

    def run(self, rate: float):
        period = 1.0 / rate
        next_t = time.perf_counter()
        last_meta = last_status = 0.0
        while True:
            now = time.perf_counter()
            if now < next_t:
                time.sleep(min(next_t - now, 0.002))
                continue
            t0 = time.perf_counter()
            try:
                self.tick()
            except Exception:
                traceback.print_exc()
            self.tick_ms = 0.95 * self.tick_ms + 0.05 * (time.perf_counter() - t0) * 1000
            next_t += period
            if time.perf_counter() - next_t > 0.25:                # fell far behind: resync, don't burst
                next_t = time.perf_counter()
            if now - last_meta > 3.0:
                self.tx.announce(self.schema)
                last_meta = now
            if now - last_status > 1.0:
                self.send_status()
                last_status = now


def load_default_model(schema: Schema, path: str | None):
    for p in [Path(path)] if path else [DEFAULT_MODEL, FALLBACK_MODEL]:
        if p.exists():
            try:
                return CoreModel.load(p), p.name
            except Exception as e:
                log(f"could not load {p}: {e}")
    log("no trained model found; running untrained (run scripts/tools/train.py --sim to make one)")
    return CoreModel.untrained(schema), "untrained"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default="live", help="live | sim | replay[:session]")
    ap.add_argument("--model", default=None)
    ap.add_argument("--preset", default=None)
    args = ap.parse_args()

    schema = Schema()
    ports = config.ports()
    host = ports.get("host", "127.0.0.1")
    dests = [(host, ports["td_in"])] + [(m["host"], m["port"]) for m in ports.get("monitors") or []]
    tx = Sender(dests)
    rx = Receiver(schema, host, ports["core_in"]).start()
    model, name = load_default_model(schema, args.model)
    svc = CoreService(schema, tx, rx, model, name)
    if args.source != "live":
        svc.set_source(args.source)
    if args.preset:
        svc.load_preset(args.preset)
    log(f"core: listening {host}:{ports['core_in']} -> sending {dests} at {schema.control_rate:g} Hz, "
        f"model {name}")
    tx.announce(schema)
    try:
        svc.run(schema.control_rate)
    except KeyboardInterrupt:
        if svc.recorder.active:
            p = svc.recorder.stop(block=True)
            log(f"saved {p}")
        rx.close()


if __name__ == "__main__":
    main()
