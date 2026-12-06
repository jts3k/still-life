"""Pretend to be TouchDesigner + the audio service: send simulated pose and audio over OSC.

Exercises the real live path (OSC -> schema validation -> core) with no camera or mic.

    python scripts/tools/simulate.py                 # one dancer, 60 Hz pose, 60 Hz audio
    python scripts/tools/simulate.py --dancers 2 --pose-rate 30 --dropout 0.05
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from shared import config, features_pose as fp  # noqa: E402
from shared.osc import Sender  # noqa: E402
from shared.sim import SimAudio, SimDancer  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dancers", type=int, default=1)
    ap.add_argument("--pose-rate", type=float, default=60.0, help="tracker fps (camera-like: 30)")
    ap.add_argument("--dropout", type=float, default=0.0, help="chance per second of losing tracking for ~1s")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    ports = config.ports()
    tx = Sender([(ports.get("host", "127.0.0.1"), ports["core_in"])])
    rate = 60.0
    dancers = [SimDancer(a.seed + 17 * i, rate=rate, x0=0.35 + 0.3 * i) for i in range(a.dancers)]
    audio = SimAudio(a.seed + 1000, rate)
    tracker = fp.PoseTracker(rate)
    rng = np.random.default_rng(a.seed)
    lost_until = [0.0] * a.dancers
    pose_every = max(1, int(round(rate / a.pose_rate)))
    print(f"simulating {a.dancers} dancer(s) -> core :{ports['core_in']}  (ctrl-c to stop)")
    t_next, n = time.perf_counter(), 0
    while True:
        now = time.perf_counter()
        if now < t_next:
            time.sleep(t_next - now)
        t_next += 1 / rate
        raws = [d.step() for d in dancers]
        _, feat = tracker.update(raws[0], True)
        if n % pose_every == 0:
            for i, raw in enumerate(raws):
                if rng.random() < a.dropout / a.pose_rate:
                    lost_until[i] = now + rng.uniform(0.5, 1.5)
                if now >= lost_until[i]:
                    tx.send("/sl/in/pose/raw" + (f"/{i}" if i else ""), raw)
        if not a.no_audio:
            tx.send("/sl/in/audio/feat", audio.step(feat))
        if n % 300 == 0:
            print(f"t={n / rate:6.1f}s  style={dancers[0].style}")
        n += 1


if __name__ == "__main__":
    main()
