"""Step 9 in TD: the Script CHOP that turns the pose into camo knobs, and the Record / Forget buttons.

The learning itself is in sl2/camo.py. Examples are saved to v2/config/camo_examples.json after every change.
Channels out: the knobs (see sl2.camo.KNOBS), phase (flow added up over time), hx, hy (hips, picture heights,
y up), here (1 while the body is seen), speed (torso lengths per second).
"""
import math
import os
import re
import sys

# build.py also adds this path, but only for the session it runs in; a reopened .toe needs it here.
_scripts = os.path.abspath(os.path.join(project.folder, "..", "scripts"))  # noqa: F821
if _scripts not in sys.path:
    sys.path.insert(0, _scripts)

import numpy as np  # noqa: E402

from sl2 import camo  # noqa: E402

EXAMPLES = os.path.abspath(os.path.join(project.folder, "..", "config", "camo_examples.json"))  # noqa: F821
S = camo.RUNTIME
SAMPLE_EVERY = 0.1          # s between examples taken during a recording


def learner():
    if "learner" not in S:
        S["learner"] = camo.Learner.load(EXAMPLES)
    return S["learner"]


def by_number(chop, word):
    """Channels named <word>1, <word>2, ... in number order (the OSC In CHOP's names for one message)."""
    found = []
    for ch in chop.chans():
        m = re.search(word + r"(\d+)$", ch.name)
        if m:
            found.append((int(m.group(1)), ch[0]))
    return [v for _, v in sorted(found)]


def hand(p):
    return np.array([float(getattr(p, n).eval()) for n in camo.NAMES])


def onCook(scriptOp):
    comp = scriptOp.parent()
    p = comp.par
    now, _ = absTime.seconds, absTime.frame  # noqa: F821  (reading absTime makes this cook every frame)
    dt = min(max(now - S.get("t", now), 0.0), 0.2)
    S["t"] = now
    L = learner()
    mine = hand(p)

    nums = by_number(scriptOp.inputs[0], "bodies") if scriptOp.inputs else []
    j = camo.body(nums, int(p.Follow.eval()), p.Body.eval() == "live")
    view = comp.op("view_TL")
    aspect = view.width / max(view.height, 1) if view is not None else 16 / 9
    seen = j is not None
    S.setdefault("speed", 0.0)
    target, near = None, None
    if seen:
        shape, hips, torso, xy = camo.features(j, aspect)
        count = int(nums[160])
        if count != S.get("count"):                      # a new frame from the tracker
            if S.get("prev") is not None and S["prev"].shape == xy.shape:
                gap = max(now - S["prev_t"], 1e-3)
                move = float(np.linalg.norm(xy - S["prev"], axis=1).mean()) / torso / gap
                S["speed"] += (min(move, 10.0) - S["speed"]) * (1 - math.exp(-gap / 0.3))
            S["prev"], S["prev_t"], S["count"] = xy, now, count
        S["hips"] = hips
        # recording: an example every SAMPLE_EVERY s while it runs
        if S.get("rec_start", 1e9) <= now < S.get("rec_end", 0) and now - S.get("rec_last", 0) >= SAMPLE_EVERY:
            L.add(S["rec"], shape, hips, S["speed"], mine)
            S["rec_last"], S["dirty"] = now, True
        w = (p.Posew.eval(), p.Placew.eval(), p.Speedw.eval())
        if p.Mode.eval() == "learned":
            target, near = L.predict(shape, hips, S["speed"], w, p.Blend.eval())
    if S.get("dirty") and now >= S.get("rec_end", 0):
        L.save(EXAMPLES)
        S["dirty"] = False
    S["near"] = near

    mode = p.Mode.eval()
    if mode == "hand":
        target = mine
    elif mode == "osc":
        vals = [ch[0] for ch in comp.op("regressor_in").chans()] if comp.op("regressor_in") else []
        target = camo.from_unit(vals) if vals else mine
    if target is None:                                   # learned, but nobody there or no examples: hold
        target = S.get("target", mine)
    S["target"] = target

    # glide to the target (in the encoded space, so the angle turns the short way round)
    a = 1 - math.exp(-dt / max(p.Smooth.eval(), 1e-3))
    enc = S.get("enc")
    enc = camo.encode(target) if enc is None else enc + (camo.encode(target) - enc) * a
    S["enc"] = enc
    knobs = camo.decode(enc)
    S["phase"] = (S.get("phase", 0.0) + knobs[camo.NAMES.index("Flow")] * dt) % 1000.0
    hips = S.get("hips", np.array([aspect / 2, 0.5]))
    S["shown"] = S.get("shown", hips) + (hips - S.get("shown", hips)) * a
    S["here"] = S.get("here", 0.0) + ((1.0 if seen else 0.0) - S.get("here", 0.0)) * (1 - math.exp(-dt / 0.5))

    scriptOp.clear()
    scriptOp.numSamples = 1
    out = list(zip(camo.NAMES, knobs)) + [("phase", S["phase"]), ("hx", S["shown"][0]), ("hy", 1 - S["shown"][1]),
                                         ("here", S["here"]), ("speed", S["speed"])]
    for name, v in out:
        scriptOp.appendChan(name)[0] = float(v)
    return


def on_pulse(par):
    L = learner()
    now = absTime.seconds  # noqa: F821
    p = par.owner.par
    if par.name == "Record":
        S["rec"] = L.next_rec()
        S["rec_start"] = now + p.Recdelay.eval()
        S["rec_end"] = S["rec_start"] + p.Rectime.eval()
    elif par.name == "Forgetlast":
        L.forget_last()
        L.save(EXAMPLES)
    elif par.name == "Forgetall":
        L.clear()
        L.save(EXAMPLES)


def status(_tick=0):
    L = learner()
    now = absTime.seconds  # noqa: F821
    msg = f"{L.recordings()} recordings ({len(L.ex)} poses)"
    if now < S.get("rec_start", 0):
        msg += f" - recording in {S['rec_start'] - now:.0f} s"
    elif now < S.get("rec_end", 0):
        msg += " - RECORDING"
    if S.get("near"):
        msg += f" - closest: recording {S['near']}"
    if S.get("here", 0) < 0.5:
        msg += " - no body"
    return msg
