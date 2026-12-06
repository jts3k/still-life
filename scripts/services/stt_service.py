"""Mic -> streaming transcription -> OSC (to the core, which echoes text to TD and feeds the speaker).

    python scripts/services/stt_service.py --device "Microphone Array"
    python scripts/services/stt_service.py --model large-v3-turbo      # GPU; default small.en

Sends
    /sl/in/speech/text   [text, final]   partials while speaking (final=0), then the phrase (final=1)
    /sl/in/speech/rate   [r]             words/s / 4, decays to 0 in silence
    /sl/in/speech/embed  [e0..e7]        sentence embedding (MiniLM) projected to 8 dims, decays to 0

Segmentation is energy-based (speech = level above --threshold dB); Whisper's own VAD filter
cleans each segment. CUDA float16 is tried first, then CPU int8.
"""
from __future__ import annotations

import argparse
import queue
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import sounddevice as sd  # noqa: E402

from shared import config  # noqa: E402
from shared.osc import Sender  # noqa: E402

SR = 16000


def load_whisper(name: str, device: str):
    from faster_whisper import WhisperModel
    tries = [("cuda", "float16"), ("cpu", "int8")] if device == "auto" else [(device, "float16" if device == "cuda" else "int8")]
    for dev, ct in tries:
        try:
            m = WhisperModel(name, device=dev, compute_type=ct)
            m.transcribe(np.zeros(SR, np.float32), language="en")       # warm up / fail fast
            print(f"whisper {name} on {dev} ({ct})", flush=True)
            return m
        except Exception as e:
            print(f"whisper on {dev} failed: {e}", flush=True)
    raise SystemExit("could not load whisper")


class Embedder:
    """MiniLM sentence embedding -> fixed random projection to 8 dims (stable across runs)."""

    def __init__(self, dims: int = 8):
        self.dims = dims
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
            n = self.model.get_sentence_embedding_dimension()
            self.P = np.random.default_rng(1234).standard_normal((n, dims)) / np.sqrt(n) * 4
            print("embedder: all-MiniLM-L6-v2", flush=True)
        except Exception as e:
            print(f"embedder disabled ({e})", flush=True)
            self.model = None

    def __call__(self, text: str) -> np.ndarray:
        if self.model is None or not text.strip():
            return np.zeros(self.dims, np.float32)
        e = self.model.encode([text], normalize_embeddings=True)[0]
        return np.tanh(e @ self.P).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default=None, help="input device name/index (see audio_service --list)")
    ap.add_argument("--model", default="small.en")
    ap.add_argument("--compute", default="auto", help="auto | cuda | cpu")
    ap.add_argument("--threshold", type=float, default=-42.0, help="speech level, dBFS")
    ap.add_argument("--hang", type=float, default=0.7, help="seconds of silence that end a phrase")
    ap.add_argument("--max-phrase", type=float, default=10.0)
    ap.add_argument("--partial-every", type=float, default=1.0)
    a = ap.parse_args()

    ports = config.ports()
    tx = Sender([(ports.get("host", "127.0.0.1"), ports["core_in"])])
    whisper = load_whisper(a.model, a.compute)
    embed = Embedder()

    dev = None
    if a.device is not None:
        from services.audio_service import pick_device
        dev = pick_device(a.device)
    info = sd.query_devices(dev, "input")
    dev_sr = int(info["default_samplerate"])
    blocks: queue.Queue = queue.Queue()

    def callback(indata, frames, t, status):
        blocks.put(indata[:, 0].copy())

    jobs: queue.Queue = queue.Queue(maxsize=2)
    out_state = {"rate": 0.0, "embed": np.zeros(8, np.float32), "last_final": 0.0}
    lock = threading.Lock()

    def worker():
        while True:
            audio, final, dur = jobs.get()
            try:
                segs, _ = whisper.transcribe(audio, language="en", beam_size=1 if not final else 3,
                                             vad_filter=final, condition_on_previous_text=False)
                text = " ".join(s.text.strip() for s in segs).strip()
            except Exception as e:
                print(f"transcribe failed: {e}", flush=True)
                continue
            if not text:
                continue
            tx.send("/sl/in/speech/text", [text, int(final)])
            if final:
                words = len(text.split())
                e = embed(text)
                with lock:
                    out_state["rate"] = min(1.0, words / max(dur, 0.5) / 4.0)
                    out_state["embed"] = e
                    out_state["last_final"] = time.monotonic()
                print(f"> {text}", flush=True)

    threading.Thread(target=worker, daemon=True).start()

    def resample(x):
        if dev_sr == SR:
            return x
        n = int(len(x) * SR / dev_sr)
        return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)

    with sd.InputStream(device=dev, channels=1, samplerate=dev_sr, blocksize=int(dev_sr * 0.02), callback=callback):
        print(f"listening on {info['name']} @ {dev_sr} Hz -> core :{ports['core_in']}", flush=True)
        phrase: list[np.ndarray] = []
        speaking, silent_for, last_partial, last_send = False, 0.0, 0.0, 0.0
        pre_roll: list[np.ndarray] = []
        while True:
            try:
                b = resample(blocks.get(timeout=0.1))
            except queue.Empty:
                b = None
            now = time.monotonic()
            if b is not None:
                db = 20 * np.log10(np.sqrt(np.mean(b * b)) + 1e-9)
                loud = db > a.threshold
                dt = len(b) / SR
                if loud and not speaking:
                    speaking, phrase, silent_for = True, list(pre_roll), 0.0
                if speaking:
                    phrase.append(b)
                    silent_for = 0.0 if loud else silent_for + dt
                    dur = sum(len(x) for x in phrase) / SR
                    if silent_for > a.hang or dur > a.max_phrase:
                        speaking = False
                        if dur - silent_for > 0.3:
                            _submit(jobs, np.concatenate(phrase), True, dur - silent_for)
                        phrase = []
                    elif now - last_partial > a.partial_every and dur > 0.8:
                        last_partial = now
                        _submit(jobs, np.concatenate(phrase), False, dur)
                pre_roll = (pre_roll + [b])[-10:]                     # 200 ms pre-roll
            if now - last_send > 1 / 30:                              # decaying descriptors at 30 Hz
                last_send = now
                with lock:
                    age = now - out_state["last_final"]
                    k = np.exp(-age / 3.0)
                    tx.send("/sl/in/speech/rate", [float(out_state["rate"] * np.exp(-age / 1.5))])
                    tx.send("/sl/in/speech/embed", out_state["embed"] * k)


def _submit(jobs: queue.Queue, audio: np.ndarray, final: bool, dur: float):
    try:
        jobs.put_nowait((audio, final, dur))
    except queue.Full:
        if final:                                  # finals matter more than partials: make room
            try:
                jobs.get_nowait()
            except queue.Empty:
                pass
            jobs.put_nowait((audio, final, dur))


if __name__ == "__main__":
    main()
