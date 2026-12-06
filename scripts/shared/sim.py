"""Simulators so everything runs with no camera or mic.

SimDancer: a procedural forward-kinematic body that emits MediaPipe-style image landmarks (99,).
It moves in phrases (still / sustained / sharp / travelling) so the stillness → zero path, the
predictor and the free-run loop all get exercised. SimAudio: features loosely coupled to the dancer,
like contact mics on materials the dancer handles, so CCA has a real relationship to find.
"""
from __future__ import annotations

import math

import numpy as np

from . import features_pose as fp

STYLES = {
    #            energy tempo(Hz) sharp travel
    "still":     (0.00, 0.3, 0.0, 0.0),
    "breath":    (0.15, 0.25, 0.0, 0.0),
    "sustained": (0.55, 0.35, 0.1, 0.2),
    "sharp":     (0.80, 1.1, 0.9, 0.1),
    "travel":    (0.60, 0.6, 0.3, 1.0),
    "floor":     (0.45, 0.3, 0.2, 0.0),
}


class SimDancer:
    JOINTS = ["spine", "l_sh", "l_el", "r_sh", "r_el", "l_hip", "l_kn", "r_hip", "r_kn", "crouch", "twist"]

    def __init__(self, seed: int = 0, aspect: float = 16 / 9, rate: float = 60.0, x0: float = 0.5,
                 phrase=(4.0, 9.0), styles=None):
        self.rng = np.random.default_rng(seed)
        self.aspect, self.dt = aspect, 1.0 / rate
        self.t = 0.0
        self.x = x0
        self.phrase_range = phrase
        self.styles = styles or list(STYLES)
        nj = len(self.JOINTS)
        self.phase = self.rng.uniform(0, 2 * np.pi, (nj, 3))
        self.freq_mult = self.rng.uniform(0.6, 1.6, (nj, 3))
        self.amp = np.zeros(nj)
        self.target_amp = np.zeros(nj)
        self.base = np.zeros(nj)
        self.target_base = np.zeros(nj)
        self.energy = self.tempo = self.sharp = self.travel = 0.0
        self.style = "still"
        self.target = STYLES["still"]
        self.next_phrase = 0.0
        self.dir = 1.0
        self.jolt = np.zeros(nj)

    def _new_phrase(self):
        self.style = str(self.rng.choice(self.styles))
        self.target = STYLES[self.style]
        nj = len(self.JOINTS)
        self.target_amp = self.rng.uniform(0.2, 1.0, nj)
        self.target_base = self.rng.normal(0, 0.35, nj)
        if self.style == "floor":
            self.target_base[self.JOINTS.index("crouch")] = 0.9
            self.target_base[0] = 1.1
        self.dir = self.rng.choice([-1.0, 1.0])
        self.next_phrase = self.t + self.rng.uniform(*self.phrase_range)

    def angles(self) -> np.ndarray:
        e, tempo, sharp, _ = self.energy, self.tempo, self.sharp, self.travel
        w = 2 * np.pi * tempo * self.freq_mult
        osc = np.sin(w * self.t + self.phase)
        osc = osc[:, 0] + 0.5 * osc[:, 1] + 0.25 * osc[:, 2]
        if sharp > 0:
            osc = np.tanh(osc * (1 + 6 * sharp))            # snap between poses
        if self.rng.random() < sharp * 0.04:                 # occasional accent
            self.jolt += self.rng.normal(0, 0.8, self.jolt.shape) * sharp
        self.jolt *= 0.9
        return self.base + e * self.amp * osc * 1.2 + self.jolt + 0.03 * math.sin(2 * np.pi * 0.25 * self.t)

    def body(self) -> np.ndarray:
        a = dict(zip(self.JOINTS, self.angles()))
        B = np.zeros((33, 3))
        crouch = float(np.clip(a["crouch"], 0, 1.2))
        spine = a["spine"] * 0.5
        up = np.array([math.sin(spine), math.cos(spine), 0.0])
        right = np.array([math.cos(spine), -math.sin(spine), 0.0])
        tw = a["twist"] * 0.4
        depth = np.array([0, 0, 1.0])
        sh_c = up * 1.0
        sh_l = sh_c + right * 0.35 * math.cos(tw) + depth * 0.35 * math.sin(tw)
        sh_r = sh_c - right * 0.35 * math.cos(tw) - depth * 0.35 * math.sin(tw)
        nose = sh_c + up * 0.4
        B[fp.NOSE] = nose
        for i, off in zip(range(1, 11), [(-.05, .03), (-.07, .03), (-.09, .03), (.05, .03), (.07, .03),
                                          (.09, .03), (-.13, 0), (.13, 0), (-.04, -.06), (.04, -.06)]):
            B[i] = nose + right * off[0] + up * off[1]
        B[fp.L_SH], B[fp.R_SH] = sh_l, sh_r

        def limb(origin, ang, l1, l2, bend, side):
            d1 = np.array([side * math.sin(ang), -math.cos(ang), 0.0])
            ang2 = ang + bend * side
            d2 = np.array([side * math.sin(ang2), -math.cos(ang2), 0.0])
            j1 = origin + d1 * l1
            return j1, j1 + d2 * l2

        # arms: angle 0 = hanging, ~pi/2 = horizontal, pi = overhead
        la = 0.3 + 1.4 * (a["l_sh"] + 0.4)
        ra = 0.3 + 1.4 * (a["r_sh"] + 0.4)
        B[fp.L_EL], B[fp.L_WR] = limb(sh_l, la, 0.55, 0.5, abs(a["l_el"]), 1)
        B[fp.R_EL], B[fp.R_WR] = limb(sh_r, ra, 0.55, 0.5, abs(a["r_el"]), -1)
        for wr, el, ids in ((fp.L_WR, fp.L_EL, (17, 19, 21)), (fp.R_WR, fp.R_EL, (18, 20, 22))):
            d = B[wr] - B[el]
            d /= np.linalg.norm(d) + 1e-9
            for k, i in enumerate(ids):
                B[i] = B[wr] + d * 0.1 + np.array([0.02 * (k - 1), 0, 0])
        hip_l, hip_r = right * 0.2, -right * 0.2
        B[fp.L_HIP], B[fp.R_HIP] = hip_l, hip_r
        lk = 0.1 + 0.6 * a["l_hip"] * 0.5
        rk = 0.1 + 0.6 * a["r_hip"] * 0.5
        B[fp.L_KN], B[fp.L_AN] = limb(hip_l, lk, 0.85, 0.85, -(abs(a["l_kn"]) * 0.6 + crouch * 1.6), 1)
        B[fp.R_KN], B[fp.R_AN] = limb(hip_r, rk, 0.85, 0.85, -(abs(a["r_kn"]) * 0.6 + crouch * 1.6), -1)
        for an, heel, toe, s in ((fp.L_AN, 29, 31, 1), (fp.R_AN, 30, 32, -1)):
            B[heel] = B[an] + np.array([-0.05 * s, -0.08, 0])
            B[toe] = B[an] + np.array([0.18 * s, -0.1, 0.05])
        return B

    def step(self) -> np.ndarray:
        """Advance one tick; returns raw MediaPipe-style landmarks (99,) in image coords."""
        if self.t >= self.next_phrase:
            self._new_phrase()
        k = 1 - math.exp(-self.dt / 0.8)                     # phrase transitions take ~1 s
        e, tempo, sharp, travel = self.target
        self.energy += k * (e - self.energy)
        self.tempo += k * (tempo - self.tempo)
        self.sharp += k * (sharp - self.sharp)
        self.travel += k * (travel - self.travel)
        self.amp += k * (self.target_amp - self.amp)
        self.base += k * (self.target_base - self.base)
        self.x += self.dir * self.travel * 0.08 * self.dt
        if self.x < 0.25 or self.x > 0.75:
            self.dir *= -1
            self.x = float(np.clip(self.x, 0.25, 0.75))
        self.t += self.dt
        B = self.body()
        # place in the image: torso = 0.17 image heights, feet near the bottom
        s = 0.17
        drop = max(0.0, -B[:, 1].min() - 1.7) + float(np.clip(self.base[self.JOINTS.index("crouch")], 0, 1.2)) * 0.6
        root_y = 0.88 - 1.7 * s + drop * s
        img = np.empty((33, 3))
        img[:, 0] = (self.x * self.aspect + B[:, 0] * s) / self.aspect
        img[:, 1] = root_y - B[:, 1] * s
        img[:, 2] = B[:, 2] * s / self.aspect
        img += self.rng.normal(0, 0.0015, img.shape)          # tracker jitter
        return img.ravel().astype(np.float32)


class SimAudio:
    """Audio features (11,) partly driven by a dancer's movement, partly independent events."""

    def __init__(self, seed: int = 1, rate: float = 60.0, coupling: float = 0.8):
        self.rng = np.random.default_rng(seed)
        self.dt = 1.0 / rate
        self.coupling = coupling
        self.level = 0.0
        self.hit = 0.0
        self.tilt = 0.0
        self.prev_level = 0.0

    def step(self, pose_feat: np.ndarray | None = None) -> np.ndarray:
        qom = sharp = ext = 0.0
        if pose_feat is not None:
            qom, sharp, ext = float(pose_feat[0]), float(pose_feat[2]), float(pose_feat[3])
        if self.rng.random() < 0.004:                         # independent material sounds
            self.hit = self.rng.uniform(0.4, 1.0)
        self.hit *= 0.93
        target = self.coupling * (0.8 * qom + 0.5 * sharp) + self.hit
        target *= 0.8 + 0.4 * self.rng.random()
        self.level += (0.5 if target > self.level else 0.08) * (target - self.level)
        level = float(np.clip(self.level, 0, 1))
        if level < 0.02:
            level = 0.0
        self.tilt += 0.02 * ((ext - 0.4) * 2 + self.rng.normal(0, 0.5) - self.tilt)
        gate = min(1.0, level * 4)
        brightness = float(np.clip(0.3 + 0.3 * self.tilt + 0.3 * sharp, 0, 1)) * gate
        onset = float(np.clip((level - self.prev_level) * 12, 0, 1)) * gate
        self.prev_level = level
        bands = np.arange(8) / 7.0
        shape = np.clip(1.0 - np.abs(bands - (0.3 + 0.3 * self.tilt)) * 1.3, 0, 1)
        mels = np.clip(level * (0.4 + 0.6 * shape) + self.rng.normal(0, 0.02, 8), 0, 1) * gate
        return np.concatenate([[level, brightness, onset], mels]).astype(np.float32)


def simulate_session(seconds: float = 120.0, seed: int = 0, rate: float = 60.0, n_dancers: int = 1) -> dict:
    """Produce arrays in the recorder's session format (see recorder.py)."""
    T = int(seconds * rate)
    dancers = [SimDancer(seed + 17 * i, rate=rate, x0=0.35 + 0.3 * i) for i in range(n_dancers)]
    audio = SimAudio(seed + 1000, rate)
    tracker = fp.PoseTracker(rate)
    out = {"t": np.arange(T, dtype=np.float64) / rate,
           "audio_feat": np.zeros((T, 11), np.float32), "audio_feat_fresh": np.ones(T, bool)}
    for i in range(n_dancers):
        out[f"pose_raw_{i}"] = np.zeros((T, 99), np.float32)
        out[f"pose_raw_{i}_fresh"] = np.ones(T, bool)
    for t in range(T):
        for i, d in enumerate(dancers):
            out[f"pose_raw_{i}"][t] = d.step()
        _, feat = tracker.update(out["pose_raw_0"][t], True)
        out["audio_feat"][t] = audio.step(feat)
    return out
