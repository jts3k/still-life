"""Input sources for the core: live OSC, simulator, or a looping recorded take.
All return the same thing per tick, so demos run identically with or without camera/mic."""
from __future__ import annotations

import numpy as np

from .schema import Schema
from .sim import SimAudio, SimDancer
from . import features_pose as fp

VECTOR_INPUTS = ("audio_feat", "speech_embed", "speech_rate")


class LiveSource:
    name = "live"

    def __init__(self, schema: Schema, receiver, n_dancers: int = 2):
        self.schema, self.rx, self.n = schema, receiver, n_dancers

    def read(self):
        vec = {k: self.rx.get(self.schema[k]) for k in VECTOR_INPUTS}
        poses = [self.rx.get(self.schema["pose_raw"], i) for i in range(self.n)]
        return vec, poses


class SimSource:
    name = "sim"

    def __init__(self, schema: Schema, n_dancers: int = 1, seed: int = 0):
        self.schema = schema
        rate = schema.control_rate
        self.dancers = [SimDancer(seed + 17 * i, rate=rate, x0=0.35 + 0.3 * i) for i in range(n_dancers)]
        self.audio = SimAudio(seed + 1000, rate)
        self.tracker = fp.PoseTracker(rate)

    def read(self):
        poses = [(d.step(), True) for d in self.dancers]
        _, feat = self.tracker.update(poses[0][0], True)
        vec = {"audio_feat": (self.audio.step(feat), True),
               "speech_embed": (self.schema["speech_embed"].zeros(), False),
               "speech_rate": (self.schema["speech_rate"].zeros(), False)}
        return vec, poses


class ReplaySource:
    name = "replay"

    def __init__(self, schema: Schema, session: dict, n_dancers: int = 2, loop: bool = True):
        self.schema, self.s, self.n, self.loop = schema, session, n_dancers, loop
        self.T = len(session["t"])
        self.i = 0
        self.path = session.get("_meta", {}).get("take", "?")

    def _get(self, key, dims):
        if key in self.s:
            fresh = self.s.get(key + "_fresh")
            return self.s[key][self.i], bool(fresh[self.i]) if fresh is not None else True
        return np.zeros(dims, np.float32), False

    def read(self):
        vec = {k: self._get(k, self.schema[k].dims) for k in VECTOR_INPUTS}
        poses = [self._get(f"pose_raw_{d}", 99) for d in range(self.n)]
        self.i += 1
        if self.i >= self.T:
            self.i = 0 if self.loop else self.T - 1
        return vec, poses
