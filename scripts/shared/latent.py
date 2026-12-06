"""Shared latent space: Stage A slot mixing, pose PCA, and CCA (Stage B). numpy only."""
from __future__ import annotations

import numpy as np

from .schema import Schema


class LatentMap:
    """Builds z from the current stream frames according to the `latent:` block of streams.yaml.

    z = [descriptor slots | scaled pose PCs]. Zero inputs give zero descriptor slots, and an absent
    body gives zero PCs (the PCA mean pose), so "nothing happening" is the origin of z.
    """

    MIX = {"max": np.max, "mean": np.mean, "sum": np.sum}

    def __init__(self, schema: Schema):
        lat = schema.cfg.get("latent", {})
        self.dims = schema["z"].dims
        self.labels = schema["z"].labels
        self.slots = []
        for sl in lat.get("slots", []):
            refs = []
            for ref in sl["from"]:
                sname, label = ref.split(".")
                refs.append((sname, schema[sname].index(label)))
            mix = sl.get("mix", "max")
            if mix not in self.MIX:
                raise ValueError(f"latent slot {sl['name']}: unknown mix {mix}")
            self.slots.append((sl["name"], refs, self.MIX[mix], float(sl.get("gain", 1.0))))
        self.n_slots = len(self.slots)
        self.n_pcs = int(lat.get("pose_pcs", 0))
        self.pc0 = self.n_slots

    def __call__(self, frames: dict[str, np.ndarray], pose_pcs: np.ndarray | None = None) -> np.ndarray:
        z = np.zeros(self.dims, np.float32)
        for i, (_, refs, mix, gain) in enumerate(self.slots):
            vals = [frames[s][j] for s, j in refs if s in frames]
            if vals:
                z[i] = gain * mix(np.asarray(vals))
        if pose_pcs is not None and self.n_pcs:
            k = min(self.n_pcs, pose_pcs.size)
            z[self.pc0:self.pc0 + k] = pose_pcs[:k]
        return np.clip(z, -1, 1)

    def batch(self, frames: dict[str, np.ndarray], pose_pcs: np.ndarray | None = None) -> np.ndarray:
        """Vectorized version for offline training: frames[name] is (T, dims)."""
        T = next(iter(frames.values())).shape[0]
        Z = np.zeros((T, self.dims), np.float32)
        for i, (_, refs, mix, gain) in enumerate(self.slots):
            cols = [frames[s][:, j] for s, j in refs if s in frames]
            if cols:
                Z[:, i] = gain * mix(np.stack(cols, 1), axis=1)
        if pose_pcs is not None and self.n_pcs:
            k = min(self.n_pcs, pose_pcs.shape[1])
            Z[:, self.pc0:self.pc0 + k] = pose_pcs[:, :k]
        return np.clip(Z, -1, 1)


class PosePCA:
    """PCA of normalized poses. Encoded coefficients are scaled by 1/(3·std) so they sit in ~[-1, 1];
    decoding any coefficient vector gives a plausible body (mean + combination of learned modes)."""

    def __init__(self, mean: np.ndarray, components: np.ndarray, std: np.ndarray):
        self.mean = mean.astype(np.float32)
        self.components = components.astype(np.float32)   # (k, 99)
        self.std = np.maximum(std.astype(np.float32), 1e-6)

    @property
    def k(self) -> int:
        return self.components.shape[0]

    @classmethod
    def fit(cls, poses: np.ndarray, k: int = 10) -> "PosePCA":
        P = np.asarray(poses, np.float64)
        P = P[np.any(P != 0, axis=1)]                      # drop frames with nobody tracked
        if len(P) < k + 1:
            raise ValueError(f"need more than {k} tracked frames to fit pose PCA, got {len(P)}")
        mean = P.mean(0)
        _, s, vt = np.linalg.svd(P - mean, full_matrices=False)
        std = s[:k] / np.sqrt(len(P) - 1)
        return cls(mean, vt[:k], std)

    def encode(self, pose: np.ndarray) -> np.ndarray:
        """(..., 99) -> (..., k) scaled coefficients. All-zero (absent) poses encode to zeros."""
        P = np.asarray(pose, np.float32)
        c = (P - self.mean) @ self.components.T / (3 * self.std)
        present = np.any(P != 0, axis=-1, keepdims=True)
        return np.where(present, c, 0).astype(np.float32)

    def decode(self, coeffs: np.ndarray) -> np.ndarray:
        c = np.clip(np.asarray(coeffs, np.float32), -2, 2)
        return (self.mean + (c * 3 * self.std) @ self.components).astype(np.float32)

    def to_dict(self, prefix="pca_") -> dict:
        return {prefix + "mean": self.mean, prefix + "components": self.components, prefix + "std": self.std}

    @classmethod
    def from_dict(cls, d, prefix="pca_") -> "PosePCA":
        return cls(d[prefix + "mean"], d[prefix + "components"], d[prefix + "std"])


def ridge(Phi: np.ndarray, Y: np.ndarray, lam: float) -> np.ndarray:
    """Solve (ΦᵀΦ + λI) W = ΦᵀY. λ is scaled by the number of rows, as in the browser prototype."""
    Phi = np.asarray(Phi, np.float64)
    A = Phi.T @ Phi
    A[np.diag_indices_from(A)] += lam * len(Phi)
    return np.linalg.solve(A, Phi.T @ np.asarray(Y, np.float64)).astype(np.float32)


class CCA:
    """Regularized canonical correlation analysis between two synchronized feature sets.

    transform_x / transform_y map either modality into the same k-dim canonical space, where
    corresponding dimensions are maximally correlated. That shared space is what lets body drive
    sound and sound drive body (Stage B).
    """

    def __init__(self, mx, my, Wx, Wy, corr):
        self.mx, self.my, self.Wx, self.Wy, self.corr = mx, my, Wx, Wy, corr

    @classmethod
    def fit(cls, X: np.ndarray, Y: np.ndarray, k: int = 4, reg: float = 1e-3) -> "CCA":
        X = np.asarray(X, np.float64)
        Y = np.asarray(Y, np.float64)
        mx, my = X.mean(0), Y.mean(0)
        Xc, Yc = X - mx, Y - my
        n = len(X) - 1
        Cxx = Xc.T @ Xc / n
        Cyy = Yc.T @ Yc / n
        Cxy = Xc.T @ Yc / n
        Cxx += reg * np.trace(Cxx) / len(Cxx) * np.eye(len(Cxx)) + 1e-9 * np.eye(len(Cxx))
        Cyy += reg * np.trace(Cyy) / len(Cyy) * np.eye(len(Cyy)) + 1e-9 * np.eye(len(Cyy))

        def inv_sqrt(C):
            w, V = np.linalg.eigh(C)
            return V @ np.diag(1 / np.sqrt(np.maximum(w, 1e-12))) @ V.T

        Kx, Ky = inv_sqrt(Cxx), inv_sqrt(Cyy)
        U, s, Vt = np.linalg.svd(Kx @ Cxy @ Ky)
        k = min(k, len(s))
        return cls(mx, my, Kx @ U[:, :k], Ky @ Vt[:k].T, s[:k])

    def transform_x(self, X):
        return (np.asarray(X) - self.mx) @ self.Wx

    def transform_y(self, Y):
        return (np.asarray(Y) - self.my) @ self.Wy

    def to_dict(self, prefix="cca_") -> dict:
        return {prefix + k: getattr(self, k) for k in ("mx", "my", "Wx", "Wy", "corr")}

    @classmethod
    def from_dict(cls, d, prefix="cca_") -> "CCA":
        return cls(*(d[prefix + k] for k in ("mx", "my", "Wx", "Wy", "corr")))
