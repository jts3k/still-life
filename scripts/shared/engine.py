"""The core: latent -> ESN -> readouts, one tick at a time. numpy only.

`Engine.tick` is the whole live system minus networking, so the OSC service, offline replays and
tests all run exactly the same code. `train` builds a `CoreModel` from a recorded session in seconds.

Prediction ("the media leads"):
  * horizon readouts predict pose PCs at t+h for h in HORIZONS_S; the live horizon interpolates.
  * a next-step readout predicts z(t+1); feeding it back closes the loop (free-run).
  * alpha blends driven (1) and autonomous (0) input: u = alpha*z_ext + (1-alpha)*z_hat.
All readouts are residual (they predict the change from now), so shrinkage means "hold the present".
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import features_pose as fp
from .esn import ESN
from .latent import CCA, LatentMap, PosePCA, ridge
from .matrix import SYNTH, TEXT, VISUAL, Matrix, default_matrix
from .schema import Schema

HORIZONS_S = (0.25, 0.5, 1.0, 2.0)
INPUT_STREAMS = ("audio_feat", "speech_embed", "speech_rate")


# --------------------------------------------------------------------------------------------
@dataclass
class CoreModel:
    esn: ESN
    pca: PosePCA | None
    W_next: np.ndarray                          # (F, D) residual next-step readout
    W_pose: dict = field(default_factory=dict)  # horizon seconds -> (F, k) residual pose readout
    R_gen: np.ndarray | None = None             # (k, n) Stage A generator projection
    R_aud: np.ndarray | None = None             # (m-1, n) Stage A audio projection
    meta: dict = field(default_factory=dict)
    # Stage B cross-modal (from paired takes): CCA audio <-> body, plus maps through the shared space
    cca: CCA | None = None
    W_a2p: np.ndarray | None = None             # [audio canonical; 1] -> pose PCs   (sound -> body)
    W_p2a: np.ndarray | None = None             # [body canonical; 1]  -> audio feat (body -> sound)

    @classmethod
    def untrained(cls, schema: Schema, n: int = 400, seed: int = 0, pca: PosePCA | None = None,
                  rho=0.95, leak=0.1) -> "CoreModel":
        D = schema["z"].dims
        esn = ESN(D, n=n, seed=seed, rho=rho, leak=leak)
        m = cls(esn, pca, np.zeros((n + D + 1, D), np.float32), meta={"trained": False})
        m._init_projections(schema, seed)
        return m

    def _init_projections(self, schema: Schema, seed: int):
        rng = np.random.default_rng(seed + 99)
        n = self.esn.n
        k = self.pca.k if self.pca is not None else 0
        m = schema["audio_params"].dims
        self.R_gen = (rng.standard_normal((k, n)) * 3 / np.sqrt(n)).astype(np.float32)
        self.R_aud = (rng.standard_normal((m - 1, n)) * 3 / np.sqrt(n)).astype(np.float32)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        d = {**self.esn.to_dict(), "W_next": self.W_next, "R_gen": self.R_gen, "R_aud": self.R_aud,
             "horizons": np.array(sorted(self.W_pose), np.float64), "meta": np.array(json.dumps(self.meta))}
        if self.pca is not None:
            d.update(self.pca.to_dict())
        for h, W in self.W_pose.items():
            d[f"W_pose_{h:g}"] = W
        if self.cca is not None:
            d.update(self.cca.to_dict())
            d["W_a2p"], d["W_p2a"] = self.W_a2p, self.W_p2a
        tmp = path.with_name(path.stem + ".tmp.npz")
        np.savez_compressed(tmp, **d)
        tmp.replace(path)
        return path

    @classmethod
    def load(cls, path: str | Path) -> "CoreModel":
        with np.load(path, allow_pickle=False) as d:
            d = dict(d)
        pca = PosePCA.from_dict(d) if "pca_mean" in d else None
        W_pose = {float(h): d[f"W_pose_{float(h):g}"] for h in d["horizons"]}
        m = cls(ESN.from_dict(d), pca, d["W_next"], W_pose, d["R_gen"], d["R_aud"],
                json.loads(str(d["meta"])))
        if "cca_Wx" in d:
            m.cca, m.W_a2p, m.W_p2a = CCA.from_dict(d), d["W_a2p"], d["W_p2a"]
        return m


# --------------------------------------------------------------------------------------------
class StateViz:
    """Streaming PCA of the reservoir state (3 components) for the residue drawing.
    Signs are aligned between updates so the trace does not flip."""

    def __init__(self, n: int, k: int = 3, tau_ticks: float = 600, seed: int = 0):
        rng = np.random.default_rng(seed)
        self.mean = np.zeros(n)
        self.C = np.eye(n) * 1e-4
        self.V = np.linalg.qr(rng.standard_normal((n, k)))[0]
        self.a = 1.0 / tau_ticks
        self.scale = np.ones(k)
        self.count = 0

    def __call__(self, x: np.ndarray) -> np.ndarray:
        a = self.a
        self.mean += a * (x - self.mean)
        d = x - self.mean
        self.C += a * (np.outer(d, d) - self.C)
        self.count += 1
        if self.count % 30 == 0:
            V = np.linalg.qr(self.C @ self.V)[0]
            V *= np.sign(np.sum(V * self.V, axis=0) + 1e-12)
            self.V = V
        y = d @ self.V
        self.scale += a * (np.abs(y) - self.scale)
        return np.clip(y / (3 * np.maximum(self.scale, 1e-6)), -1, 1).astype(np.float32)


# --------------------------------------------------------------------------------------------
DEFAULT_PARAMS = {
    "horizon": 0.5,      # seconds ahead for the ghost
    "alpha": 1.0,        # 1 = driven by the room, 0 = autonomous (free-run)
    "rho": None,         # live feedback (None = model value)
    "leak": None,        # live leak (None = model value)
    "input_gain": 1.0,   # scales z before it enters the reservoir
    "noise": 0.0,        # reservoir noise
    "gen_gain": 1.0,     # Stage A generated body: amplitude of movement
    "gen_smooth": 0.85,  # Stage A generated body: smoothing (0..0.99)
    "xmodal": 0.6,       # generated body: 0 = reservoir motion (Stage A), 1 = learned sound->body (CCA)
}


class Engine:
    def __init__(self, schema: Schema, model: CoreModel, n_dancers: int = 2):
        self.schema = schema
        self.rate = schema.control_rate
        self.latent = LatentMap(schema)
        self.n_dancers = n_dancers
        self.trackers = [fp.PoseTracker(self.rate) for _ in range(n_dancers)]
        self.params = dict(DEFAULT_PARAMS)
        self.D = schema["z"].dims
        self.m_aud = schema["audio_params"].dims
        self.matrix: Matrix = default_matrix()
        self.set_model(model)

    def set_model(self, model: CoreModel):
        old = getattr(self, "model", None)
        self.model = model
        n = model.esn.n
        if old is None or old.esn.n != n:
            self.viz = StateViz(n)
        if old is not None and old.esn.n == n:
            model.esn.x = old.esn.x.copy()        # hot swap without a jump
        self.z_hat = np.zeros(self.D, np.float32)
        k = model.pca.k if model.pca is not None else 0
        self.gen_pcs = np.zeros(k, np.float32)
        self.xm_pcs = np.zeros(k, np.float32)
        self.x_mean = None

    def set_param(self, name: str, value: float):
        if name in self.params:
            self.params[name] = float(value)

    def _pose(self, poses):
        lives, feats, present = [], [], []
        for i, tr in enumerate(self.trackers):
            raw, fresh = poses[i] if i < len(poses) else (None, False)
            if raw is None:
                raw = np.zeros(99, np.float32)
            live, f = tr.update(raw, fresh)
            lives.append(live)
            feats.append(f)
            present.append(tr.present)
        return lives, feats, present

    def tick(self, inputs: dict[str, np.ndarray], poses: list[tuple[np.ndarray, bool]]) -> dict:
        p = self.params
        m = self.model
        esn = m.esn
        if p["rho"] is not None:
            esn.rho = p["rho"]
        if p["leak"] is not None:
            esn.leak = p["leak"]

        lives, feats, present = self._pose(poses)
        # body descriptors: the more active dancer wins; PCs come from the first tracked dancer
        pose_feat = np.max(np.stack(feats), axis=0)
        lead = next((i for i, pr in enumerate(present) if pr), None)
        pcs = m.pca.encode(lives[lead]) if (m.pca is not None and lead is not None) else None

        frames = {name: inputs.get(name, self.schema[name].zeros()) for name in INPUT_STREAMS}
        frames["pose_feat"] = pose_feat
        z_ext = self.latent(frames, pcs)

        a = p["alpha"]
        u = (a * z_ext + (1 - a) * self.z_hat) * p["input_gain"]
        x = esn.step(u, noise=p["noise"])
        phi = ESN.features(x, u)
        # readouts are residual: prediction = what was fed in + predicted change
        self.z_hat = np.clip(u + phi @ m.W_next, -1, 1).astype(np.float32)

        out = {"pose_live": lives, "present": present, "pose_feat": pose_feat, "z": u, "z_ext": z_ext,
               "z_hat": self.z_hat, "state": self.viz(x)}

        xc = self._centered(x)
        k = m.pca.k if m.pca is not None else 0
        surprise = 0.0
        if k:
            pc0 = self.latent.pc0
            now = u[pc0:pc0 + k]
            out["pose_pred"] = m.pca.decode(now + self._horizon_readout(phi, p["horizon"]))
            out["pose_gen"] = self._generate(xc, frames)
            if lead is not None:
                d = np.linalg.norm((out["pose_pred"] - lives[lead]).reshape(33, 3), axis=1).mean()
                surprise = float(np.clip(d / 0.6, 0, 1))
        if m.cca is not None:
            out["audio_pred"] = self._body_to_sound(pose_feat, pcs)

        # ---- control matrix: sources -> sound / text / visuals ----
        res = 0.5 + 0.5 * np.tanh(m.R_aud[:4] @ xc)
        a, pf = frames["audio_feat"], pose_feat
        src = {"const": 1.0, "energy": u[0], "level": a[0], "brightness": a[1], "onset": a[2],
               "low": a[3:5].mean(), "mid": a[5:8].mean(), "high": a[8:11].mean(),
               "speech": frames["speech_rate"][0], "energy_pred": self.z_hat[0], "surprise": surprise,
               "learned_sound": out["audio_pred"][0] if "audio_pred" in out else 0.0}
        src.update({name: pf[i] for i, name in enumerate(fp.FEATURES)})
        src.update({f"res{i + 1}": res[i] for i in range(4)})
        dests = self.matrix.apply(src)
        out["sources"] = src
        out["matrix"] = dests
        out["audio_params"] = dests[SYNTH]
        out["text_drive"] = dests[TEXT]
        out["visual"] = dests[VISUAL]
        return out

    def _body_to_sound(self, pose_feat, pcs):
        """Stage B body->sound: the audio features this movement has co-occurred with."""
        m = self.model
        if pcs is None:
            return np.zeros(m.W_p2a.shape[1], np.float32)
        up = m.cca.transform_y(np.concatenate([pose_feat, pcs]))
        return np.clip(np.append(up, 1.0) @ m.W_p2a, 0, 1).astype(np.float32)

    def _horizon_readout(self, phi, h):
        W_pose = self.model.W_pose
        if not W_pose:
            return np.zeros(self.model.pca.k, np.float32)
        hs = sorted(W_pose)
        h = float(np.clip(h, hs[0], hs[-1]))
        hi = next(i for i, v in enumerate(hs) if v >= h)
        if hs[hi] == h or hi == 0:
            return phi @ W_pose[hs[hi]]
        h0, h1 = hs[hi - 1], hs[hi]
        w = (h - h0) / (h1 - h0)
        return (1 - w) * (phi @ W_pose[h0]) + w * (phi @ W_pose[h1])

    def _centered(self, x):
        """Reservoir state minus its slow running mean: the bias fixed point does not read as a pose."""
        if self.x_mean is None:
            self.x_mean = x.copy()
        self.x_mean += (x - self.x_mean) / (10 * self.rate)
        return x - self.x_mean

    def _generate(self, xc, frames):
        """sound->body. Stage A: the reservoir 'dances' through the dancers' own pose space.
        Stage B (if trained on paired takes): audio -> CCA space -> pose PCs, blended by xmodal."""
        p, m = self.params, self.model
        target = np.tanh(m.R_gen @ xc) * p["gen_gain"]
        if m.cca is not None:
            ua = m.cca.transform_x(frames["audio_feat"])
            xm = np.clip(np.append(ua, 1.0) @ m.W_a2p, -1.5, 1.5)
            w = float(np.clip(p["xmodal"], 0, 1))
            target = (1 - w) * target + w * xm * max(p["gen_gain"], 0.0)
        s = float(np.clip(p["gen_smooth"], 0, 0.99))
        self.gen_pcs = (s * self.gen_pcs + (1 - s) * target).astype(np.float32)
        return m.pca.decode(self.gen_pcs)

# --------------------------------------------------------------------------------------------
def replay_poses(session: dict, rate: float, n_dancers: int = 2):
    """Run pose trackers over recorded raw landmarks. Returns (lives[d] (T,99), feats (T,8), present (d,T))."""
    T = len(session["t"])
    lives, feats, pres = [], [], []
    for i in range(n_dancers):
        key = f"pose_raw_{i}"
        tr = fp.PoseTracker(rate)
        L = np.zeros((T, 99), np.float32)
        F = np.zeros((T, len(fp.FEATURES)), np.float32)
        P = np.zeros(T, bool)
        if key in session:
            raw, fresh = session[key], session.get(key + "_fresh", np.ones(T, bool))
            for t in range(T):
                L[t], F[t] = tr.update(raw[t], bool(fresh[t]))
                P[t] = tr.present
        lives.append(L)
        feats.append(F)
        pres.append(P)
    return lives, np.max(np.stack(feats), axis=0), np.stack(pres)


def train(session: dict, schema: Schema, n: int = 400, seed: int = 0, lam: float = 3e-2,
          input_noise: float = 0.02, rho: float = 0.95, leak: float = 0.1,
          horizons=HORIZONS_S, holdout: float = 0.2, log=print) -> CoreModel:
    """Fit pose PCA, drive a fresh reservoir with the session's z, fit all readouts by ridge."""
    t0 = time.perf_counter()
    rate = schema.control_rate
    latent = LatentMap(schema)
    lives, pose_feat, pres = replay_poses(session, rate)
    lead = np.where(pres[0], 0, np.where(pres[1], 1, -1)) if len(pres) > 1 else np.where(pres[0], 0, -1)
    live_lead = np.where((lead == 1)[:, None], lives[1] if len(lives) > 1 else lives[0], lives[0])
    present = lead >= 0
    T = len(present)
    if present.sum() < 10 * rate:
        raise ValueError(f"session has only {present.sum() / rate:.1f}s of tracked body; need 10s+")

    pca = PosePCA.fit(live_lead[present], k=latent.n_pcs)
    pcs = pca.encode(live_lead)
    frames = {name: session.get(name, np.zeros((T, schema[name].dims), np.float32)) for name in INPUT_STREAMS}
    frames["pose_feat"] = pose_feat
    Z = latent.batch(frames, pcs)

    model = CoreModel.untrained(schema, n=n, seed=seed, pca=pca, rho=rho, leak=leak)
    X = model.esn.run(Z, input_noise=input_noise, seed=seed + 1)
    Phi = ESN.features(X, Z)
    wash = int(2 * rate)
    split = wash + int((T - wash) * (1 - holdout))
    report = {}
    lams = sorted({lam, 1e-2, 3e-2, 1e-1, 3e-1, 1.0, 3.0})
    chosen = {}

    def fit(rows_ok, s, Y, name):
        """Residual readout: predicts Y[t+s] - Y[t]. Ridge shrinkage then falls back to 'hold
        the present' rather than 'collapse to the mean pose', which reads far better on stage.
        lambda is chosen on a contiguous holdout (one eigendecomposition, then each lambda is
        cheap), so short takes degrade gracefully toward 'hold' instead of overfitting."""
        idx = np.arange(wash, T - s)
        idx = idx[rows_ok[idx]]
        tr, te = idx[idx < split - s], idx[idx >= split]
        best_lam = lam
        if len(te) > rate and len(tr) > 2 * rate:
            P = Phi[tr].astype(np.float64)
            w, V = np.linalg.eigh(P.T @ P)
            VB = V.T @ (P.T @ (Y[tr + s] - Y[tr]))
            var = np.var(Y[te + s], axis=0).sum() + 1e-9
            best = -np.inf
            for lm in lams:
                W = V @ (VB / (w + lm * len(tr))[:, None])
                err = Y[te] + Phi[te] @ W - Y[te + s]
                r2 = float(1 - (err ** 2).mean(0).sum() / var)
                if r2 > best:
                    best, best_lam = r2, lm
            report[name] = round(best, 3)                                         # R^2 on holdout
            base = Y[te] - Y[te + s]                                              # "no change" baseline
            report[name + "_hold"] = round(float(1 - (base ** 2).mean(0).sum() / var), 3)
        chosen[name] = best_lam
        # refit on everything for the live model
        return ridge(Phi[idx], Y[idx + s] - Y[idx], best_lam)

    model.W_next = fit(np.ones(T, bool), 1, Z, "next")
    target_ok = present.copy()
    for h in horizons:
        s = max(1, int(round(h * rate)))
        ok = target_ok & np.roll(target_ok, -s)
        model.W_pose[float(h)] = fit(ok, s, pcs, f"pose@{h:g}s")
    xm_report = _fit_crossmodal(model, frames["audio_feat"], pose_feat, pcs, present, lam)
    if xm_report:
        report.update(xm_report)
    model.meta = {"trained": True, "frames": int(T), "seconds": round(T / rate, 1),
                  "tracked_seconds": round(float(present.sum()) / rate, 1), "n": n, "seed": seed,
                  "lam": chosen, "rho": rho, "leak": leak, "z_labels": schema["z"].labels,
                  "holdout_r2": report,
                  "train_seconds": round(time.perf_counter() - t0, 2),
                  "created": time.strftime("%Y-%m-%d %H:%M:%S")}
    log(f"trained in {model.meta['train_seconds']}s on {model.meta['seconds']}s: {report}")
    return model


def _fit_crossmodal(model: CoreModel, audio: np.ndarray, pose_feat: np.ndarray, pcs: np.ndarray,
                    present: np.ndarray, lam: float, k: int = 4) -> dict:
    """Stage B: CCA between synchronized audio features and body (descriptors + PCs), then linear
    maps through the canonical space in both directions. Needs frames where both are active."""
    rows = present & (audio[:, 0] > 0.02)
    if rows.sum() < 20 * 60:                   # < ~20 s of paired activity: skip, Stage A only
        return {}
    X, Y = audio[rows], np.hstack([pose_feat, pcs])[rows]
    cca = CCA.fit(X, Y, k=k, reg=1e-2)
    ua, up = cca.transform_x(X), cca.transform_y(Y)
    one = np.ones((len(X), 1))
    model.cca = cca
    model.W_a2p = ridge(np.hstack([ua, one]), pcs[rows], lam)
    model.W_p2a = ridge(np.hstack([up, one]), X, lam)
    return {"cca_corr": [round(float(c), 3) for c in cca.corr], "paired_seconds": round(float(rows.sum()) / 60, 1)}


def evaluate(model: CoreModel, session: dict, schema: Schema, horizon: float = 0.5,
             params: dict | None = None) -> dict:
    """Run the live Engine over a session (driven) and score the ghost against the real future
    pose, in body space, against the 'hold the present pose' baseline. Use a take the model was
    not trained on."""
    rate = schema.control_rate
    model.esn.reset()
    eng = Engine(schema, model)
    eng.set_param("horizon", horizon)
    for k, v in (params or {}).items():
        eng.set_param(k, v)
    T = len(session["t"])
    s = max(1, int(round(horizon * rate)))
    live = np.zeros((T, 99), np.float32)
    pred = np.zeros((T, 99), np.float32)
    pres = np.zeros(T, bool)
    keys = [f"pose_raw_{i}" for i in range(2)]
    for t in range(T):
        vec = {k: session[k][t] for k in INPUT_STREAMS if k in session}
        poses = [(session[k][t], bool(session.get(k + "_fresh", np.ones(T, bool))[t])) if k in session
                 else (None, False) for k in keys]
        o = eng.tick(vec, poses)
        live[t], pres[t] = o["pose_live"][0], o["present"][0]
        if "pose_pred" in o:
            pred[t] = o["pose_pred"]
    idx = np.arange(int(2 * rate), T - s)
    idx = idx[pres[idx] & pres[idx + s]]
    if len(idx) < rate:
        return {"frames": int(len(idx))}
    target = live[idx + s]
    var = float(((target - target.mean(0)) ** 2).sum(1).mean())
    e_pred = float(((pred[idx] - target) ** 2).sum(1).mean())
    e_hold = float(((live[idx] - target) ** 2).sum(1).mean())
    return {"horizon": horizon, "frames": int(len(idx)), "r2": round(1 - e_pred / var, 3),
            "r2_hold": round(1 - e_hold / var, 3), "rmse": round(float(np.sqrt(e_pred / 33)), 3),
            "rmse_hold": round(float(np.sqrt(e_hold / 33)), 3)}
