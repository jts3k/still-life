"""Pose: landmark normalization, smoothing and movement descriptors. numpy only (safe inside TD).

Coordinates after `normalize`: origin at mid-hip, y up, 1 unit = torso length (mid-shoulder to mid-hip).
"""
from __future__ import annotations

import math

import numpy as np

N = 33
NOSE, L_SH, R_SH, L_EL, R_EL, L_WR, R_WR = 0, 11, 12, 13, 14, 15, 16
L_HIP, R_HIP, L_KN, R_KN, L_AN, R_AN = 23, 24, 25, 26, 27, 28
EXTREMITIES = [NOSE, L_WR, R_WR, L_AN, R_AN]
PAIRS = [(11, 12), (13, 14), (15, 16), (23, 24), (25, 26), (27, 28), (31, 32)]

# MediaPipe POSE_CONNECTIONS
EDGES = [
    (0, 1), (1, 2), (2, 3), (3, 7), (0, 4), (4, 5), (5, 6), (6, 8), (9, 10),
    (11, 12), (11, 13), (13, 15), (15, 17), (15, 19), (15, 21), (17, 19),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22), (18, 20),
    (11, 23), (12, 24), (23, 24), (23, 25), (24, 26), (25, 27), (26, 28),
    (27, 29), (28, 30), (29, 31), (30, 32), (27, 31), (28, 32),
]

FEATURES = ["qom", "travel", "sharpness", "extension", "height", "spread", "tilt", "asymmetry"]


def is_present(raw: np.ndarray) -> bool:
    return bool(np.any(raw)) and np.all(np.isfinite(raw))


def to_body(raw: np.ndarray, aspect: float = 16 / 9) -> tuple[np.ndarray, np.ndarray, float]:
    """Raw MediaPipe image landmarks (99,) -> (body coords (33,3), hip centre in image units, torso)."""
    p = np.asarray(raw, np.float64).reshape(N, 3).copy()
    p[:, 0] *= aspect                     # square pixels
    p[:, 2] *= aspect                     # MediaPipe z is on the x scale
    p[:, 1] *= -1.0                       # y up
    hip = 0.5 * (p[L_HIP] + p[R_HIP])
    sh = 0.5 * (p[L_SH] + p[R_SH])
    torso = float(np.linalg.norm((sh - hip)[:2]))
    return p - hip, hip, torso


def descriptors(body: np.ndarray) -> dict[str, float]:
    """Static shape descriptors of one normalized body (33,3)."""
    ext = float(np.mean(np.linalg.norm(body[EXTREMITIES], axis=1)))
    ys, xs = body[:, 1], body[:, 0]
    sh = 0.5 * (body[L_SH] + body[R_SH])
    cos_t = sh[1] / (np.linalg.norm(sh[:2]) + 1e-9)          # 1 upright, -1 inverted
    mirror = body.copy()
    mirror[:, 0] *= -1
    asym = float(np.mean([np.linalg.norm(body[a] - mirror[b]) for a, b in PAIRS]))
    return {
        "extension": float(np.clip((ext - 1.0) / 1.5, 0, 1)),
        "height": float(np.clip((ys.max() - ys.min()) / 3.3, 0, 1)),
        "spread": float(np.clip((xs.max() - xs.min()) / 3.0, 0, 1)),
        "tilt": float(np.clip((1.0 - cos_t) / 2.0, 0, 1)),
        "asymmetry": float(np.clip(asym / 1.5, 0, 1)),
    }


class OneEuro:
    """Vectorized One-Euro filter (Casiez et al. 2012): low lag when moving, smooth when still.
    Returns the filtered value and its filtered derivative."""

    def __init__(self, min_cutoff=1.0, beta=0.3, d_cutoff=2.0):
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.x = None
        self.dx = None

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, dt):
        if self.x is None:
            self.x, self.dx = x.copy(), np.zeros_like(x)
            return self.x, self.dx
        dx = (x - self.x) / dt
        self.dx = self.dx + self._alpha(self.d_cutoff, dt) * (dx - self.dx)
        cutoff = self.min_cutoff + self.beta * np.abs(self.dx)
        a = self._alpha(cutoff, dt)
        self.x = self.x + a * (x - self.x)
        return self.x, self.dx


class PoseTracker:
    """Per-dancer state: smoothing, velocity, acceleration, feature vector.

    Robust to trackers that run slower than the control clock: repeated identical frames are held,
    and derivatives use the real time between new frames. Movement features subtract a noise floor
    (deadband) measured on tracker jitter, so stillness really reads as zero.
    """

    def __init__(self, rate: float = 60.0, aspect: float = 16 / 9,
                 qom_floor=0.15, qom_scale=1.2, travel_floor=0.12, travel_scale=0.6,
                 sharp_floor=1.5, sharp_scale=40.0, min_cutoff=1.0, beta=0.3):
        self.dt_tick = 1.0 / rate
        self.aspect = aspect
        self.qom_floor, self.qom_scale = qom_floor, qom_scale
        self.travel_floor, self.travel_scale = travel_floor, travel_scale
        self.sharp_floor, self.sharp_scale = sharp_floor, sharp_scale
        self.filter_args = (min_cutoff, beta)
        self.reset()

    def reset(self):
        self.body = np.zeros((N, 3))
        self.vel = np.zeros((N, 3))
        self.acc_mag = 0.0
        self.travel = 0.0
        self.torso = None
        self.hip = None
        self.last_raw = None
        self.since_new = 0.0
        self.present = False
        self.f_body = OneEuro(*self.filter_args)
        self.f_hip = OneEuro(0.5, 0.2)

    def update(self, raw: np.ndarray, fresh: bool) -> tuple[np.ndarray, np.ndarray]:
        """One control tick. Returns (live pose (99,) float32, features (8,) float32)."""
        if not fresh or not is_present(raw):
            if self.present:
                self.reset()
            return np.zeros(3 * N, np.float32), np.zeros(len(FEATURES), np.float32)
        self.since_new += self.dt_tick
        if self.last_raw is not None and np.array_equal(raw, self.last_raw):
            # held frame: decay derivatives gently instead of reporting a false stop
            self.vel *= 0.9
            self.acc_mag *= 0.9
            self.travel *= 0.9
            return self._out()
        dt = max(self.since_new, self.dt_tick)
        self.since_new = 0.0
        self.last_raw = np.array(raw, copy=True)
        body, hip, torso = to_body(raw, self.aspect)
        self.torso = torso if self.torso is None else 0.9 * self.torso + 0.1 * torso
        scale = max(self.torso, 1e-3)
        body = body / scale
        first = not self.present
        self.present = True
        prev_body, prev_hip = self.body, self.hip
        self.body, _ = self.f_body(body, dt)
        self.hip, _ = self.f_hip(hip / scale, dt)
        if first:
            self.vel = np.zeros_like(self.body)
            return self._out()
        vel = 0.6 * self.vel + 0.4 * (self.body - prev_body) / dt     # derivative of the filtered pose
        # sharpness: how fast overall speed changes (snaps, accents), not vector acceleration,
        # which mostly measures jitter. Averaging over 33 joints first suppresses noise.
        sp_new = float(np.mean(np.linalg.norm(vel, axis=1)))
        sp_old = float(np.mean(np.linalg.norm(self.vel, axis=1)))
        self.acc_mag = 0.85 * self.acc_mag + 0.15 * abs(sp_new - sp_old) / dt
        self.vel = vel
        self.travel = 0.8 * self.travel + 0.2 * float(np.linalg.norm((self.hip - prev_hip)[:2]) / dt)
        return self._out()

    @staticmethod
    def _shape(v, floor, scale):
        return 1 - math.exp(-max(0.0, v - floor) / scale)

    def _out(self):
        speed = float(np.mean(np.linalg.norm(self.vel, axis=1)))
        d = descriptors(self.body)
        f = np.array([
            self._shape(speed, self.qom_floor, self.qom_scale),
            self._shape(self.travel, self.travel_floor, self.travel_scale),
            self._shape(self.acc_mag, self.sharp_floor, self.sharp_scale),
            d["extension"], d["height"], d["spread"], d["tilt"], d["asymmetry"],
        ], np.float32)
        return self.body.astype(np.float32).ravel(), f
