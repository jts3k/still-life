"""Camo (step 9): a pose sets the knobs of a camouflage pattern, learned from examples. Numpy only.

The tracker's /bodies numbers (161 floats, see Bodies.send in pose_stereo.py) -> one body's 13 joints ->
features: shape (joints around the hips, in torso lengths), place (hips in the picture) and speed.
An example pairs those with a knob setting. Kernel regression blends the settings of the examples whose
pose is closest, the way Wekinator or the Regressor do: with one recording you always get its setting,
and between two poses you get a mix.
"""
import json
import math
import os

import numpy as np

# name, label, low, high, default. The shader's meaning of each is in camo_masks.frag.
KNOBS = [
    ("Size", "Blob size (picture heights)", 0.03, 1.0, 0.25),
    ("Stretch", "Stretch", 0.0, 1.0, 0.3),
    ("Angle", "Angle (deg)", 0.0, 180.0, 0.0),
    ("Warp", "Warp", 0.0, 1.0, 0.5),
    ("Detail", "Detail", 0.0, 1.0, 0.4),
    ("Flow", "Flow (changes per s)", 0.0, 2.0, 0.2),
    ("Edge", "Edge softness", 0.0, 1.0, 0.05),
    ("Sharetl", "TL share", 0.0, 1.0, 0.5),
    ("Sharetr", "TR share", 0.0, 1.0, 0.5),
    ("Sharebl", "BL share", 0.0, 1.0, 0.5),
    ("Sharebr", "BR share", 0.0, 1.0, 0.5),
]
NAMES = [k[0] for k in KNOBS]
LOW = np.array([k[2] for k in KNOBS])
HIGH = np.array([k[3] for k in KNOBS])
ANGLE = NAMES.index("Angle")

RUNTIME = {}        # live state shared by the Script CHOP and the buttons (scripts/td/camo.py)


def encode(values):
    """Knob values -> a vector to average: each knob 0..1, the angle as a direction (170 and 10 deg are close)."""
    v = (np.asarray(values, float) - LOW) / (HIGH - LOW)
    a = math.radians(values[ANGLE]) * 2.0          # 2x: an angle and the same + 180 are one stripe
    return np.concatenate([np.delete(v, ANGLE), [0.5 * math.cos(a), 0.5 * math.sin(a)]])


def decode(vec):
    vec = np.asarray(vec, float)
    v = np.insert(np.clip(vec[:-2], 0.0, 1.0), ANGLE, 0.0)
    v = LOW + v * (HIGH - LOW)
    v[ANGLE] = math.degrees(math.atan2(vec[-1], vec[-2])) / 2.0 % 180.0
    return v


def from_unit(values01):
    """0..1 per knob (as the Regressor sends them) -> knob values."""
    v = np.clip(np.asarray(values01, float)[:len(KNOBS)], 0.0, 1.0)
    out = np.array([k[4] for k in KNOBS], float)
    out[:len(v)] = LOW[:len(v)] + v * (HIGH - LOW)[:len(v)]
    return out


def body(nums, who=-1, live=True):
    """The 161 numbers -> (13, 3) joints [x 0..1 of width, y 0..1 downward, visibility], or None if not there."""
    v = np.asarray(nums, float)
    if v.size < 161:
        return None
    if who < 0:                       # the body the tracker follows, else whichever is there
        who = 1 if v[160] % 1.0 > 0.25 else 0
        if v[who * 80 + 39] <= 0:
            who = 1 - who
    f = who * 2 + (0 if live else 1)
    if v[f * 40 + 39] <= 0:
        return None
    return v[f * 40:f * 40 + 39].reshape(13, 3)


def features(joints, aspect):
    """-> shape (26: joints around the hips in torso lengths), hips (x, y in picture heights), torso, xy (13, 2)."""
    xy = joints[:, :2] * [aspect, 1.0]
    hips, neck = xy[7:9].mean(0), xy[1:3].mean(0)
    torso = max(float(np.linalg.norm(neck - hips)), 0.03)
    return ((xy - hips) / torso).ravel(), hips, torso, xy


class Learner:
    """Examples of (pose, knobs), grouped in recordings; predict() blends the knobs of the nearest poses."""

    def __init__(self, examples=()):
        self.ex = list(examples)
        self._fit()

    # -- the examples
    def add(self, rec, shape, place, speed, knobs):
        self.ex.append({"rec": int(rec), "shape": [float(x) for x in shape], "place": [float(x) for x in place],
                        "speed": float(speed), "knobs": [float(x) for x in knobs]})
        self._fit()

    def next_rec(self):
        return max((e["rec"] for e in self.ex), default=0) + 1

    def recordings(self):
        return len({e["rec"] for e in self.ex})

    def forget_last(self):
        last = max((e["rec"] for e in self.ex), default=None)
        self.ex = [e for e in self.ex if e["rec"] != last]
        self._fit()

    def clear(self):
        self.ex = []
        self._fit()

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"knobs": NAMES, "examples": self.ex}, f)

    @classmethod
    def load(cls, path):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return cls()
        names = data.get("knobs", NAMES)
        ex = []
        for e in data.get("examples", []):
            k = dict(zip(names, e["knobs"]))          # knobs added later get their default
            e["knobs"] = [k.get(n, d[4]) for n, d in zip(NAMES, KNOBS)]
            ex.append(e)
        return cls(ex)

    # -- the regression
    def _fit(self):
        n = len(self.ex)
        self.S = np.array([e["shape"] for e in self.ex], float).reshape(n, 26)
        self.P = np.array([e["place"] for e in self.ex], float).reshape(n, 2)
        self.V = np.array([e["speed"] for e in self.ex], float)
        self.R = np.array([e["rec"] for e in self.ex], int)
        self.Y = np.array([encode(e["knobs"]) for e in self.ex], float).reshape(n, len(KNOBS) + 1)
        self._sigma = {}

    @staticmethod
    def _d2(S, P, V, shape, place, speed, w):
        return (w[0] * ((S - shape) ** 2).mean(-1) + w[1] * ((P - place) ** 2).sum(-1)
                + w[2] * ((V - speed) / 2.0) ** 2)

    def sigma(self, w):
        """Typical distance between different recordings: how wide the blend is when Blend = 1."""
        key = tuple(round(float(x), 4) for x in w)
        if key not in self._sigma:
            s = 1.0
            if len(set(self.R.tolist())) > 1:
                d2 = self._d2(self.S[:, None], self.P[:, None], self.V[:, None],
                              self.S[None], self.P[None], self.V[None], w)
                d2[self.R[:, None] == self.R[None]] = np.inf
                s = float(np.sqrt(np.median(d2.min(1)))) * 0.3
            self._sigma[key] = max(s, 1e-3)
        return self._sigma[key]

    def predict(self, shape, place, speed, w=(1.0, 0.5, 0.5), blend=1.0):
        """-> (knob values, the recording that is closest), or (None, None) with no examples."""
        if not self.ex:
            return None, None
        d2 = self._d2(self.S, self.P, self.V, np.asarray(shape), np.asarray(place), speed, w)
        s = self.sigma(w) * max(blend, 1e-3)
        k = np.exp(-(d2 - d2.min()) / (2 * s * s))
        return decode(k @ self.Y / k.sum()), int(self.R[int(np.argmin(d2))])
