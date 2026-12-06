"""Sends tracked pose from TD to the core as /sl/in/pose/raw (and /sl/in/pose/raw/1).

Preferred: point the Select DAT `pose_json` at the MediaPipe plugin's pose DAT output (the plugin
sends MediaPipe results as JSON). The parser below searches the JSON for lists of 33 {x, y, z}
landmarks, so it does not depend on the plugin's key names. Keys containing "world" are skipped
(world landmarks are metres; the core wants normalized image coords). Person 0 -> /raw, 1 -> /raw/1.

Alternative: point the Select CHOPs `pose_in0` / `pose_in1` (inside /project1/sl) at the MediaPipe plugin's pose
landmark output. Accepted layouts, detected automatically:
  * 1 sample x 99+ channels in landmark order (x0 y0 z0 x1 ...), extra channels ignored
  * 33 samples x channels named *x / *y / *z (or exactly 3+ channels: first three are x, y, z)
Values should be MediaPipe image-normalized coords (x, y in 0..1, y down). If the plugin outputs
pixels, set the `Posescale` custom parameter on the panel (e.g. 1/1280) — TODO once the plugin is
in hand: confirm its channel naming and units.
"""
import json

import numpy as np

_last = {"json": None, "people": []}


def _bodies(node, out):
    """Collect every list of 33 landmark dicts (x, y, z) anywhere in the JSON tree."""
    if isinstance(node, list):
        if len(node) == 33 and all(isinstance(d, dict) and "x" in d and "y" in d for d in node):
            out.append(np.array([[d["x"], d["y"], d.get("z", 0.0)] for d in node], np.float32))
            return out
        for v in node:
            _bodies(v, out)
    elif isinstance(node, dict):
        for k, v in node.items():
            if "world" in str(k).lower():
                continue                      # world landmarks are metres; we want image coords
            _bodies(v, out)
    return out


def read_json(dat):
    if dat is None:
        return []
    txt = dat.text
    if not txt or txt == _last["json"]:
        return _last["people"] if txt else []
    _last["json"] = txt
    try:
        people = _bodies(json.loads(txt), [])
    except ValueError:
        people = []
    _last["people"] = [b.ravel() for b in people if np.all(np.isfinite(b)) and np.any(b)]
    return _last["people"]


def _read(chop):
    if chop is None or chop.numChans == 0:
        return None
    if chop.numSamples == 1 and chop.numChans >= 99:
        v = np.array([chop[i][0] for i in range(99)], np.float32)
    elif chop.numSamples >= 33:
        names = [c.name.lower() for c in chop.chans()]

        def pick(axis, fallback):
            for i, n in enumerate(names):
                if n.endswith(axis) or n.endswith("_" + axis) or n == axis:
                    return i
            return fallback

        ix, iy, iz = pick("x", 0), pick("y", 1), pick("z", 2 if chop.numChans > 2 else None)
        xs = chop[ix].numpyArray()[:33]
        ys = chop[iy].numpyArray()[:33]
        zs = chop[iz].numpyArray()[:33] if iz is not None else np.zeros(33)
        v = np.stack([xs, ys, zs], 1).astype(np.float32).ravel()
    else:
        return None
    if not np.any(v) or not np.all(np.isfinite(v)):
        return None
    return v


def send_pose(comp):
    out = comp.op("oscout")
    panel = comp.op("panel")
    scale = 1.0
    if panel is not None and hasattr(panel.par, "Posescale"):
        scale = float(panel.par.Posescale.eval()) or 1.0
    people = read_json(comp.op("pose_json"))
    for i in range(2):
        v = people[i] if i < len(people) else _read(comp.op(f"pose_in{i}"))
        if v is None:
            continue
        if scale != 1.0:
            v = v * scale
        out.sendOSC("/sl/in/pose/raw" + (f"/{i}" if i else ""), [float(x) for x in v])
