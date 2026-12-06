"""Echo state network. numpy only, small enough for a Raspberry Pi.

x <- (1-leak)·x + leak·tanh(rho·W·x + Win·u + b)
W is normalized to spectral radius 1, so `rho` *is* the live feedback control (as in the
reservoir-speaking prototype): < 1 echoes fade, ~1 long memory, > 1 self-sustaining.
"""
from __future__ import annotations

import numpy as np


class ESN:
    def __init__(self, n_in: int, n: int = 400, density: float = 0.05, rho: float = 0.95,
                 leak: float = 0.3, in_scale: float = 0.6, bias_scale: float = 0.2, seed: int = 0,
                 W=None, Win=None, b=None):
        self.n_in, self.n = n_in, n
        self.rho, self.leak = float(rho), float(leak)
        self.seed = seed
        rng = np.random.default_rng(seed)
        if W is None:
            mask = rng.random((n, n)) < density
            W = np.where(mask, rng.standard_normal((n, n)), 0.0)
            radius = float(np.max(np.abs(np.linalg.eigvals(W))))
            W = W / max(radius, 1e-9)
        if Win is None:
            Win = rng.uniform(-1, 1, (n, n_in)) * in_scale
        if b is None:
            b = rng.standard_normal(n) * bias_scale
        self.W = np.asarray(W, np.float32)
        self.Win = np.asarray(Win, np.float32)
        self.b = np.asarray(b, np.float32)
        self.x = np.zeros(n, np.float32)

    def reset(self):
        self.x = np.zeros(self.n, np.float32)

    def step(self, u: np.ndarray, noise: float = 0.0, rng=None) -> np.ndarray:
        pre = self.rho * (self.W @ self.x) + self.Win @ u + self.b
        if noise:
            pre = pre + noise * (rng or np.random).uniform(-1, 1, self.n)
        self.x = ((1 - self.leak) * self.x + self.leak * np.tanh(pre)).astype(np.float32)
        return self.x

    def run(self, U: np.ndarray, input_noise: float = 0.0, seed: int = 1) -> np.ndarray:
        """Drive with a whole input sequence from a zero state. Returns states (T, n)."""
        rng = np.random.default_rng(seed)
        self.reset()
        X = np.empty((len(U), self.n), np.float32)
        for t, u in enumerate(np.asarray(U, np.float32)):
            if input_noise:
                u = u + input_noise * rng.standard_normal(u.shape).astype(np.float32)
            X[t] = self.step(u)
        return X

    @staticmethod
    def features(X: np.ndarray, U: np.ndarray) -> np.ndarray:
        """Readout features [x; u; 1] for one step (1-D) or a batch (2-D)."""
        if X.ndim == 1:
            return np.concatenate([X, U, [1.0]]).astype(np.float32)
        return np.hstack([X, U, np.ones((len(X), 1), np.float32)])

    def to_dict(self, prefix="esn_") -> dict:
        return {prefix + "W": self.W, prefix + "Win": self.Win, prefix + "b": self.b,
                prefix + "params": np.array([self.rho, self.leak, self.seed], np.float64)}

    @classmethod
    def from_dict(cls, d, prefix="esn_") -> "ESN":
        rho, leak, seed = d[prefix + "params"]
        Win = d[prefix + "Win"]
        return cls(Win.shape[1], n=Win.shape[0], rho=rho, leak=leak, seed=int(seed),
                   W=d[prefix + "W"], Win=Win, b=d[prefix + "b"])
