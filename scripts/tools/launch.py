"""Start the Python side of the system and keep it running. Crashed services restart with backoff.

    python scripts/tools/launch.py                         # core (live) + audio (default mic)
    python scripts/tools/launch.py --source sim --no-audio # no hardware at all
    python scripts/tools/launch.py --audio-device "Microphone Array" --stt

Then open td/still_life.toe. Ctrl-C stops everything.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable


class Service:
    def __init__(self, name: str, args: list[str]):
        self.name, self.args = name, args
        self.proc: subprocess.Popen | None = None
        self.backoff = 1.0
        self.started = 0.0

    def start(self):
        print(f"[launch] starting {self.name}: {' '.join(self.args)}", flush=True)
        self.proc = subprocess.Popen([PY, *self.args], cwd=ROOT)
        self.started = time.monotonic()

    def check(self):
        if self.proc is None or self.proc.poll() is None:
            return
        code = self.proc.returncode
        if time.monotonic() - self.started > 30:
            self.backoff = 1.0                          # it ran for a while: restart quickly
        print(f"[launch] {self.name} exited ({code}); restarting in {self.backoff:.0f}s", flush=True)
        time.sleep(self.backoff)
        self.backoff = min(self.backoff * 2, 30)
        self.start()

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="live")
    ap.add_argument("--preset", default=None)
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--audio-device", default=None)
    ap.add_argument("--trim", default="0")
    ap.add_argument("--stt", action="store_true", help="also run speech-to-text")
    ap.add_argument("--stt-device", default=None)
    a = ap.parse_args()

    core = ["scripts/services/core_service.py", "--source", a.source]
    if a.preset:
        core += ["--preset", a.preset]
    services = [Service("core", core)]
    if not a.no_audio:
        audio = ["scripts/services/audio_service.py", "--trim", a.trim]
        if a.audio_device:
            audio += ["--device", a.audio_device]
        services.append(Service("audio", audio))
    if a.stt:
        stt = ["scripts/services/stt_service.py"]
        if a.stt_device or a.audio_device:
            stt += ["--device", a.stt_device or a.audio_device]
        services.append(Service("stt", stt))

    for s in services:
        s.start()
    try:
        while True:
            time.sleep(0.5)
            for s in services:
                s.check()
    except KeyboardInterrupt:
        print("[launch] stopping", flush=True)
    finally:
        for s in reversed(services):
            s.stop()


if __name__ == "__main__":
    main()
