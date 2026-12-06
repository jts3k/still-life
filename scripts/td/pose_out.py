"""Sends tracked pose from TD to the core as /sl/in/pose/raw (and /sl/in/pose/raw/1).

Point the Select CHOPs `pose_in0` / `pose_in1` (inside /project1/sl) at the MediaPipe plugin's pose
landmark output. Accepted layouts, detected automatically:
  * 1 sample x 99+ channels in landmark order (x0 y0 z0 x1 ...), extra channels ignored
  * 33 samples x channels named *x / *y / *z (or exactly 3+ channels: first three are x, y, z)
Values should be MediaPipe image-normalized coords (x, y in 0..1, y down). If the plugin outputs
pixels, set the `Posescale` custom parameter on the panel (e.g. 1/1280) — TODO once the plugin is
in hand: confirm its channel naming and units.
"""
import numpy as np

_last = {}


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
    for i in range(2):
        v = _read(comp.op(f"pose_in{i}"))
        if v is None:
            continue
        if scale != 1.0:
            v = v * scale
        out.sendOSC("/sl/in/pose/raw" + (f"/{i}" if i else ""), [float(x) for x in v])
