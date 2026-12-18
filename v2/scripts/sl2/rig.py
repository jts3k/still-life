"""FourEyes rig geometry for refocusing in TD (stdlib only).

The Pi rectifies all four cameras onto one common image plane before sending the quad stream.
On that plane, a point at distance Z metres appears in camera j shifted relative to TL by

    shift_j = offset_j / Z        offset_j = f * (C_j - C_TL)   (pixels * metres)

So to *focus* at distance Z you shift each view by +offset_j / Z and average. Things at Z line up
(sharp), and everything else lands in 4 places (the ghost). No depth map is needed, only these
4 constant offsets.

The calibration is copied from FourEyes-repo/calib/foureyes.json into v2/config/. Re-copy it
if the rig is recalibrated. It is only valid at LensPosition 1.5.

    python v2/scripts/sl2/rig.py        # print the offsets at quad-tile resolution
"""
import json
import os

CAMS = ("TL", "TR", "BL", "BR")
REF = "TL"
CALIB = os.path.join(os.path.dirname(__file__), "..", "..", "config", "foureyes_calib.json")
TILE = (576, 324)   # working size for depth and pose. The quad may arrive at twice this (quad_size full)


def load(path=CALIB):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def offsets(size=TILE, calib=None):
    """{cam: (ox, oy)} in pixels*metres at `size`, OpenCV convention (x right, y down)."""
    c = calib or load()
    r = c["rect"]
    sx = size[0] / r["size"][0]
    sy = size[1] / r["size"][1]
    fx, fy = r["K"][0][0] * sx, r["K"][1][1] * sy
    p0 = r["cams"][REF]["pos"]
    return {k: (fx * (r["cams"][k]["pos"][0] - p0[0]), fy * (r["cams"][k]["pos"][1] - p0[1])) for k in CAMS}


def offsets_frac(size=TILE, calib=None):
    """Same, as fractions of the tile (x right, y down). These hold at any resolution."""
    return {k: (ox / size[0], oy / size[1]) for k, (ox, oy) in offsets(size, calib).items()}


if __name__ == "__main__":
    o = offsets()
    print(f"offsets at {TILE[0]}x{TILE[1]} (px*m). Shift at Z metres = offset / Z")
    for k in CAMS:
        ox, oy = o[k]
        print(f"  {k}: ({ox:6.2f}, {oy:6.2f})   at 1 m: {ox:5.1f},{oy:5.1f} px   at 4 m: {ox/4:4.1f},{oy/4:4.1f} px")
