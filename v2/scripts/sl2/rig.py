"""FourEyes rig geometry for refocusing in TD (stdlib only).

All four cameras are rectified onto one common image plane: by us when the Pi sends FOUREYES (raw)
(rectify_uniforms, used by rectify.frag and quad_map), or by the Pi when it sends FOUREYES (quad).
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
TILE = (576, 324)   # working size for depth. The views themselves are twice this from FOUREYES (raw)

# camera -> (row, col) from the top left, in the raw mosaic and in the quad we make of it (FourEyes layout.py)
MOSAIC_OF = {"BL": (0, 0), "TL": (0, 1), "TR": (1, 0), "BR": (1, 1)}
QUAD_OF = {"TL": (0, 0), "TR": (0, 1), "BL": (1, 0), "BR": (1, 1)}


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


def rectify_uniforms(calib=None):
    """{cam: {"R0", "R1", "R2", "K", "P"}}, 4 numbers each: what rectify.frag needs (layout described there).

    Positions are fractions of one view, so the numbers hold at any resolution.
    """
    c = calib or load()
    W, H = c["image_size"]

    def frac(K):            # fx fy cx cy as fractions; pixel centres are at +0.5
        return K[0][0] / W, K[1][1] / H, (K[0][2] + 0.5) / W, (K[1][2] + 0.5) / H
    fx, fy, cx, cy = frac(c["rect"]["K"])
    out = {}
    for k in CAMS:
        R = c["rect"]["cams"][k]["R"]                   # camera -> common plane; its transpose goes back
        k1, k2, p1, p2, k3 = c["cams"][k]["dist"]
        row, col = MOSAIC_OF[k]
        u = {}
        for i, lens in enumerate((k1, k2, k3)):
            a, b, d = R[0][i], R[1][i], R[2][i]
            u[f"R{i}"] = (a / fx, b / fy, d - a * cx / fx - b * cy / fy, lens)
        u["K"] = frac(c["cams"][k]["K"])
        u["P"] = (p1, p2, col, row)
        out[k] = u
    return out


def quad_map(size, calib=None):
    """(x, y) maps for cv2.remap: raw mosaic of `size` -> rectified quad of `size`. rectify.frag in numpy."""
    import numpy as np
    w, h = size[0] // 2, size[1] // 2
    v, u = np.mgrid[0:h, 0:w]
    o = np.stack([(u + 0.5) / w, (v + 0.5) / h, np.ones((h, w))], -1)
    X, Y = np.empty((2 * h, 2 * w), np.float32), np.empty((2 * h, 2 * w), np.float32)
    for k, n in rectify_uniforms(calib).items():
        ray = np.stack([o @ np.array(n[f"R{i}"][:3]) for i in range(3)], -1)
        x, y = ray[..., 0] / ray[..., 2], ray[..., 1] / ray[..., 2]
        k1, k2, k3 = (n[f"R{i}"][3] for i in range(3))
        fx, fy, cx, cy = n["K"]
        p1, p2, col, row = n["P"]
        r2 = x * x + y * y
        s = 1 + r2 * (k1 + r2 * (k2 + r2 * k3))
        mx = ((x * s + 2 * p1 * x * y + p2 * (r2 + 2 * x * x)) * fx + cx) * w - 0.5
        my = ((y * s + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y) * fy + cy) * h - 0.5
        gone = (mx < 0) | (mx > w - 1) | (my < 0) | (my > h - 1)        # outside this camera: black
        mx, my = mx + col * w, my + row * h
        mx[gone] = my[gone] = -10
        r, q = QUAD_OF[k]
        X[r * h:(r + 1) * h, q * w:(q + 1) * w], Y[r * h:(r + 1) * h, q * w:(q + 1) * w] = mx, my
    return X, Y


if __name__ == "__main__":
    o = offsets()
    print(f"offsets at {TILE[0]}x{TILE[1]} (px*m). Shift at Z metres = offset / Z")
    for k in CAMS:
        ox, oy = o[k]
        print(f"  {k}: ({ox:6.2f}, {oy:6.2f})   at 1 m: {ox:5.1f},{oy:5.1f} px   at 4 m: {ox/4:4.1f},{oy/4:4.1f} px")
