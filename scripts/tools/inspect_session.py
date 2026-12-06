"""List recorded takes, or score a model on a take it was not trained on.

    python scripts/tools/inspect_session.py                       # list takes
    python scripts/tools/inspect_session.py --eval last           # score models/core.npz on the newest take
    python scripts/tools/inspect_session.py --eval take3 --model core_sim.npz
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from shared import config  # noqa: E402
from shared.engine import CoreModel, evaluate, replay_poses  # noqa: E402
from shared.recorder import list_sessions, load_session, resolve_session  # noqa: E402
from shared.schema import Schema  # noqa: E402


def summarize(path: Path, rate: float) -> str:
    s = load_session(path)
    T = len(s["t"])
    _, feat, pres = replay_poses(s, rate)
    level = s.get("audio_feat", np.zeros((T, 1)))[:, 0]
    words = sum(len(str(e["args"][0]).split()) for e in s["_text"]
                if e["stream"] == "speech_text" and len(e["args"]) > 1 and e["args"][1])
    return (f"{path.name:40s} {T / rate:6.1f}s  tracked {pres.any(0).mean():4.0%}  "
            f"2 dancers {pres.all(0).mean():4.0%}  moving {np.mean(feat[:, 0] > 0.05):4.0%}  "
            f"sound {np.mean(level > 0.05):4.0%}  words {words}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", default=None, help="take to score on (name, partial name, or 'last')")
    ap.add_argument("--model", default="core.npz")
    a = ap.parse_args()
    schema = Schema()
    if a.eval is None:
        takes = list_sessions()
        if not takes:
            print("no takes in data/sessions yet")
        for t in takes:
            print(summarize(t.parent, schema.control_rate))
        return
    path = resolve_session(a.eval)
    model = CoreModel.load(config.MODELS / a.model)
    trained_on = model.meta.get("session", [])
    if path.name in (trained_on if isinstance(trained_on, list) else [trained_on]):
        print(f"warning: {a.model} was trained on {path.name}; this score is optimistic")
    sess = load_session(path)
    for h in (0.25, 0.5, 1.0, 2.0):
        r = evaluate(model, sess, schema, horizon=h)
        print(json.dumps(r))


if __name__ == "__main__":
    main()
