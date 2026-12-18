"""Depth from a pose seen by two FourEyes cameras (numpy only, so it is testable without a camera).

TL and BL are captured at the same instant and sit one above the other (baseline about 93 mm).
On the rectified plane, a point at inverse depth w = 1/Z appears in camera j at

    p_j = p_TL - o_j * w        (pixels; o_j from rig.offsets, about (0.8, 24.3) px*m for BL)

so the same joint's displacement d = p_TL - p_BL is o_BL * w. Projecting d onto o gives w;
the part of d perpendicular to o should be about 0 and is the *epipolar error*. That error is
how we check that two detections really are the same joint of the same person.

Landmarks come in MediaPipe's tile-normalized coords (x, y in 0..1, y down).
"""
import numpy as np

TORSO = (11, 12, 23, 24)          # shoulders, hips: the most stable joints for "where the body is"
Z_RANGE = (0.3, 15.0)             # metres we believe (FourEyes depth starts about 0.25 m)


def joint_depths(lm_a, lm_b, offset, tile):
    """Per-joint (w, epipolar_err_px) for one person seen in views a and b.

    lm_a, lm_b: (33, >=2) normalized landmarks. offset: o_b - o_a in px*m at `tile` size.
    Returns w (33,) inverse depth in 1/m, err (33,) px perpendicular to the baseline.
    """
    o = np.asarray(offset, np.float64)
    d = (lm_a[:, :2] - lm_b[:, :2]) * np.asarray(tile, np.float64)   # px
    oo = float(o @ o)
    w = (d @ o) / oo
    perp = np.array([-o[1], o[0]]) / np.sqrt(oo)
    return w, np.abs(d @ perp)


def body_depth(w, err, vis, max_err=4.0, min_vis=0.5, joints=TORSO):
    """Robust distance (m) of the body from the torso joints, or None if nothing trustworthy."""
    ok = [j for j in joints if vis[j] >= min_vis and err[j] <= max_err
          and 1 / Z_RANGE[1] <= w[j] <= 1 / Z_RANGE[0]]
    if not ok:
        return None
    return 1.0 / float(np.median(w[ok]))


def match(people_a, people_b, offset, tile, max_err=8.0):
    """Pair up people across views. Returns [(ia, ib)] with the lowest torso epipolar error.

    people_*: lists of (33, 4) arrays [x, y, z_mediapipe, visibility]. With 2 people per view
    there are only 2 ways to pair them, so we just try both.
    """
    if not people_a or not people_b:
        return []

    def cost(a, b):
        w, err = joint_depths(a, b, offset, tile)
        t = list(TORSO)
        bad = (w[t] < 1 / Z_RANGE[1]) | (w[t] > 1 / Z_RANGE[0])
        return float(np.mean(err[t]) + 20.0 * bad.sum())

    na, nb = len(people_a), len(people_b)
    C = np.array([[cost(a, b) for b in people_b] for a in people_a])
    if na == 1 or nb == 1:
        i, j = np.unravel_index(np.argmin(C), C.shape)
        pairs = [(int(i), int(j))]
    else:   # 2x2 (MediaPipe is set to at most 2 people)
        pairs = [(0, 0), (1, 1)] if C[0, 0] + C[1, 1] <= C[0, 1] + C[1, 0] else [(0, 1), (1, 0)]
    return [(i, j) for i, j in pairs if C[i, j] <= max_err]


class Slots:
    """Keep person 0 / person 1 stable over time by following torso centres."""

    def __init__(self, n=2, forget=0.5):
        self.centres = [None] * n
        self.last_seen = [0.0] * n
        self.forget = forget

    def assign(self, centres, now):
        """centres: list of (x, y). Returns slot index for each, in order."""
        for k in range(len(self.centres)):
            if self.centres[k] is not None and now - self.last_seen[k] > self.forget:
                self.centres[k] = None
        free = list(range(len(self.centres)))
        out = [None] * len(centres)
        # greedy: closest (centre, slot) pairs first
        cand = sorted((np.hypot(*(np.subtract(c, self.centres[k]))), i, k)
                      for i, c in enumerate(centres) for k in free if self.centres[k] is not None)
        for _, i, k in cand:
            if out[i] is None and k in free:
                out[i] = k
                free.remove(k)
        for i in range(len(centres)):
            if out[i] is None and free:
                out[i] = free.pop(0)
        for i, k in enumerate(out):
            if k is not None:
                self.centres[k] = tuple(centres[i])
                self.last_seen[k] = now
        return out
