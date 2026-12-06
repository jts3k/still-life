"""Train the core from a recorded session (or from the simulator) and save a model.

    python scripts/tools/train.py                      # newest session -> models/core.npz
    python scripts/tools/train.py --session 20261215   # partial name match
    python scripts/tools/train.py --sim                # simulated dancer -> models/core_sim.npz (fallback model)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shared import config, sim  # noqa: E402
from shared.engine import train  # noqa: E402
from shared.recorder import concat_sessions, load_session, resolve_sessions  # noqa: E402
from shared.schema import Schema  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", default="last", help="last | all | today | name[,name...]")
    ap.add_argument("--sim", action="store_true", help="train on a simulated dancer instead")
    ap.add_argument("--seconds", type=float, default=600, help="simulated length")
    ap.add_argument("--out", default=None)
    ap.add_argument("--n", type=int, default=400, help="reservoir size")
    ap.add_argument("--lam", type=float, default=3e-2, help="ridge")
    ap.add_argument("--leak", type=float, default=0.1)
    ap.add_argument("--rho", type=float, default=0.95)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    schema = Schema()
    if a.sim:
        print(f"simulating {a.seconds:g}s...")
        sess, name = sim.simulate_session(a.seconds, seed=a.seed), "sim"
        out = Path(a.out) if a.out else config.MODELS / "core_sim.npz"
    else:
        paths = resolve_sessions(a.session)
        sess = concat_sessions([load_session(p) for p in paths])
        name = [p.name for p in paths]
        out = Path(a.out) if a.out else config.MODELS / "core.npz"
    model = train(sess, schema, n=a.n, seed=a.seed, lam=a.lam, leak=a.leak, rho=a.rho)
    model.meta["session"] = name
    model.save(out)
    print(f"saved {out}")
    print(json.dumps(model.meta["holdout_r2"], indent=2))


if __name__ == "__main__":
    main()
