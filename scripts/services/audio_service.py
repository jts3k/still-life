"""Mic -> features at the control rate -> OSC /sl/in/audio/feat (to the core, which echoes to TD).

    python scripts/services/audio_service.py --list
    python scripts/services/audio_service.py --device "Microphone Array" --channel 0 --trim 6

Survives a lost device: it keeps sending zeros (silence) and retries opening the stream.
On Windows prefer a WASAPI or MME device; ASIO devices usually can't be shared with TD.
"""
from __future__ import annotations

import argparse
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import sounddevice as sd  # noqa: E402

from shared import config  # noqa: E402
from shared.features_audio import AudioFeatures  # noqa: E402
from shared.osc import Sender  # noqa: E402


def pick_device(spec: str | None):
    if spec is None:
        return None
    if spec.isdigit():
        return int(spec)
    for i, d in enumerate(sd.query_devices()):
        if spec.lower() in d["name"].lower() and d["max_input_channels"] > 0:
            api = sd.query_hostapis(d["hostapi"])["name"]
            if "WDM-KS" not in api:            # WDM-KS is fragile; prefer WASAPI/MME/DirectSound
                return i
    raise SystemExit(f"no input device matching {spec!r} (try --list)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--device", default=None)
    ap.add_argument("--channel", type=int, default=0)
    ap.add_argument("--sr", type=int, default=48000)
    ap.add_argument("--trim", type=float, default=0.0, help="dB gain before features")
    ap.add_argument("--rate", type=float, default=60.0)
    a = ap.parse_args()
    if a.list:
        print(sd.query_devices())
        return

    ports = config.ports()
    tx = Sender([(ports.get("host", "127.0.0.1"), ports["core_in"])])
    feats = AudioFeatures(sr=a.sr, trim_db=a.trim)
    lock = threading.Lock()
    last_audio = [0.0]
    dev = pick_device(a.device)

    def callback(indata, frames, t, status):
        with lock:
            feats.push(indata[:, min(a.channel, indata.shape[1] - 1)])
        last_audio[0] = time.monotonic()

    stream, retry_at = None, 0.0
    period, t_next, n = 1.0 / a.rate, time.perf_counter(), 0
    print(f"audio -> core :{ports['core_in']}  device={dev if dev is not None else 'default'}")
    while True:
        if stream is None:
            try:
                info = sd.query_devices(dev, "input")
                stream = sd.InputStream(device=dev, channels=min(a.channel + 1, info["max_input_channels"]),
                                        samplerate=a.sr, blocksize=int(a.sr / a.rate), callback=callback)
                stream.start()
                print(f"opened {info['name']}")
            except Exception as e:
                print(f"audio device unavailable ({e}); sending silence, retrying in 2s")
                stream, retry_at = None, time.perf_counter() + 2
        now = time.perf_counter()
        if now < t_next:
            time.sleep(t_next - now)
        t_next += period
        if stream is not None and time.monotonic() - last_audio[0] > 1.0 and n > a.rate:
            print("audio stalled; reopening")
            try:
                stream.close()
            except Exception:
                pass
            stream = None
        if stream is None:
            tx.send("/sl/in/audio/feat", np.zeros(11, np.float32))
            if now < retry_at:
                n += 1
                continue
        else:
            with lock:
                f = feats.frame()
            tx.send("/sl/in/audio/feat", f)
            if n % int(a.rate) == 0:
                bar = "#" * int(f[0] * 30)
                print(f"\rlevel {f[0]:.2f} {bar:<30} bright {f[1]:.2f} onset {f[2]:.2f}", end="", flush=True)
        n += 1


if __name__ == "__main__":
    main()
