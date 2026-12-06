"""The speaking reservoir (D3): a Python port of prototypes/reservoir-speaking.

An ESN trained as a character-level language model with NO external input. While it speaks, a
3-vector disturbance (from the shared latent: energy, expansion, sharpness — the analogues of the
prototype's level, brightness, onsets) pushes it off the paths it learned. Findings carried over:
  * silence must inject exactly zero; steady strong input locks it into one letter ("eeee")
  * usable disturbance gain ~0.1-0.4 (gain = dist*0.4), plus noise and temperature scaled by level
  * readout features [x; one-hot; 1], ridge 1e-4*T; feedback/leak changed live give "modes"
numpy only.
"""
from __future__ import annotations

import re
import threading
import time
from pathlib import Path

import numpy as np

PRESETS = {
    "stage": dict(rho=0.88, leak=0.8, temp=0.04, dist=0.8, chaos=0.15, rate=20, gate=0.5),
    "echo": dict(rho=0.99, leak=0.5, temp=0.05, dist=0.5, chaos=0.1, rate=16, gate=0.0),
    "dream": dict(rho=1.18, leak=0.45, temp=0.08, dist=0.35, chaos=0.08, rate=9, gate=0.0),
}
DEFAULTS = dict(rho=0.95, leak=0.6, temp=0.05, dist=0.5, chaos=0.12, rate=18, gate=0.0, on=1.0)


def clean(text: str, lower: bool = True) -> str:
    t = re.sub(r"[‘’]", "'", text)
    t = re.sub(r"[“”]", '"', t)
    t = re.sub(r"[–—]", "-", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t.lower() if lower else t


class CharESN:
    def __init__(self, text: str, n: int = 400, seed: int = 7, k_in: int = 10):
        self.text = text
        self.chars = sorted(set(text))
        self.V = len(self.chars)
        self.idx = {c: i for i, c in enumerate(self.chars)}
        self.n = n
        rng = np.random.default_rng(seed)
        W = np.zeros((n, n))
        for i in range(n):                                   # K incoming connections per neuron
            W[i, rng.integers(0, n, k_in)] += rng.standard_normal(k_in)
        W /= max(float(np.max(np.abs(np.linalg.eigvals(W)))), 1e-9)
        self.W = W.astype(np.float32)
        self.Win = (np.where(rng.random((self.V, n)) < 0.5, -1, 1) * (0.3 + 0.7 * rng.random((self.V, n)))).astype(np.float32)
        self.Wa = rng.standard_normal((3, n)).astype(np.float32)
        self.b = (rng.standard_normal(n) * 0.2).astype(np.float32)
        self.x = np.zeros(n, np.float32)
        self.Wout: np.ndarray | None = None
        self.cur = 0
        self.rng = np.random.default_rng(seed + 1)

    def step(self, c: int, a=None, rho=0.95, leak=0.6, in_scale=1.0, gain=0.0, noise=0.0):
        pre = rho * (self.W @ self.x) + in_scale * self.Win[c] + self.b
        if a is not None and gain:
            pre = pre + gain * (np.asarray(a, np.float32) @ self.Wa)
        if noise:
            pre = pre + noise * self.rng.uniform(-1, 1, self.n).astype(np.float32)
        self.x = ((1 - leak) * self.x + leak * np.tanh(pre)).astype(np.float32)
        return self.x

    def train(self, rho=0.95, leak=0.6, ridge=1e-4, max_t=12000, wash=60) -> "CharESN":
        ids = [self.idx[c] for c in self.text]
        seq = list(ids)
        while len(seq) < 4000:
            seq += ids
        seq = seq[:max_t + 1]
        T = len(seq) - 1 - wash
        F = self.n + self.V + 1
        Phi = np.zeros((T, F), np.float32)
        Y = np.zeros(T, np.int64)
        self.x[:] = 0
        for t in range(len(seq) - 1):
            x = self.step(seq[t], rho=rho, leak=leak)
            if t >= wash:
                r = t - wash
                Phi[r, :self.n] = x
                Phi[r, self.n + seq[t]] = 1
                Phi[r, -1] = 1
                Y[r] = seq[t + 1]
        A = Phi.T.astype(np.float64) @ Phi
        A[np.diag_indices_from(A)] += ridge * T
        B = np.zeros((F, self.V))
        np.add.at(B.T, Y, Phi)                               # B[:, v] = sum of phi where next == v
        self.Wout = np.linalg.solve(A, B).astype(np.float32)
        self.cur = seq[-1]
        return self

    def next_char(self, a=(0.0, 0.0, 0.0), p: dict = DEFAULTS) -> str:
        """One character. a = (level, brightness, onset)-like disturbance in 0..1."""
        level = float(a[0])
        phi = np.concatenate([self.x, np.zeros(self.V, np.float32), [1.0]]).astype(np.float32)
        phi[self.n + self.cur] = 1
        y = phi @ self.Wout
        tau = max(1e-3, p["temp"] + p["chaos"] * level)
        z = (y - y.max()) / tau
        pr = np.exp(z)
        self.cur = int(self.rng.choice(self.V, p=pr / pr.sum()))
        self.step(self.cur, a, rho=p["rho"], leak=p["leak"], gain=p["dist"] * 0.4, noise=p["dist"] * 0.8 * level)
        return self.chars[self.cur]


class Speaker:
    """Runs the speaking reservoir at its own character rate inside the core's 60 Hz clock.
    Corpus = base text + words heard by STT; retrains in the background as the corpus grows."""

    def __init__(self, base_text: str, live_corpus: Path | None = None, n: int = 400, seed: int = 7, log=print):
        self.base = clean(base_text)
        self.live_path = live_corpus
        self.learned = clean(live_corpus.read_text(encoding="utf-8")) if live_corpus and live_corpus.exists() else ""
        self.n, self.seed, self.log = n, seed, log
        self.p = dict(DEFAULTS)
        self.env = np.zeros(3)
        self.acc = 0.0
        self.model = self._build()
        self.pending: CharESN | None = None
        self.training: threading.Thread | None = None
        self.since_retrain = 0
        self.last_retrain = time.monotonic()

    def corpus(self) -> str:
        return (self.base + " " + self.learned).strip()

    def _build(self) -> CharESN:
        t0 = time.perf_counter()
        m = CharESN(self.corpus(), n=self.n, seed=self.seed).train(rho=self.p["rho"], leak=self.p["leak"])
        self.log(f"speaker trained on {len(self.corpus())} chars, V={m.V}, {time.perf_counter() - t0:.1f}s")
        return m

    def hear(self, text: str):
        """Add a final STT phrase to the corpus (persisted), retrain when enough is new."""
        t = clean(text)
        if not t:
            return
        self.learned = (self.learned + " " + t).strip()
        if self.live_path:
            self.live_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.live_path, "a", encoding="utf-8") as f:
                f.write(t + "\n")
        self.since_retrain += len(t)
        if self.since_retrain > 80 and time.monotonic() - self.last_retrain > 15:
            self.retrain()

    def retrain(self):
        if self.training and self.training.is_alive():
            return
        self.since_retrain = 0
        self.last_retrain = time.monotonic()

        def job():
            self.pending = self._build()

        self.training = threading.Thread(target=job, daemon=True)
        self.training.start()

    def reset_corpus(self):
        self.learned = ""
        if self.live_path and self.live_path.exists():
            self.live_path.unlink()
        self.retrain()

    def set(self, name: str, value):
        if name == "preset" and value in PRESETS:
            self.p.update(PRESETS[value])
        elif name in self.p:
            self.p[name] = float(value)

    def tick(self, drive: np.ndarray, dt: float) -> str:
        """Called every control tick with the 3-vector disturbance (text_level, text_bright,
        text_onset from the control matrix). Returns the characters due this tick."""
        if self.pending is not None:
            self.model, self.pending = self.pending, None
        # ~ (level, brightness, onset), enveloped like the prototype
        raw = np.clip(np.asarray(drive, np.float64)[:3], 0, 1)
        k = np.where(raw > self.env, 0.5, 0.07)
        self.env += k * (raw - self.env)
        if self.p["on"] < 0.5:
            return ""
        level = self.env[0]
        g = self.p["gate"]
        self.acc += self.p["rate"] * dt * ((1 - g) + g * min(1.0, 2.5 * level))
        out = []
        while self.acc >= 1.0 and len(out) < 8:
            self.acc -= 1.0
            out.append(self.model.next_char(self.env, self.p))
        self.acc = min(self.acc, 1.0)
        return "".join(out)
