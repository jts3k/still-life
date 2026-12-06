"""Synchronized session recorder. Records what the core sampled on each control tick, so all
streams are aligned by construction, plus text events. Saving runs on a background thread.

Layout: data/sessions/<YYYYmmdd-HHMMSS>_<take>/
    take.npz     t, <stream>, <stream>_fresh, pose_raw_<i>, pose_raw_<i>_fresh
    text.jsonl   one {"t":..., "stream":..., "args":[...]} per text message
    meta.json    take name, rate, duration, notes, versions
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

import numpy as np

from . import config


def _slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", s).strip("-")[:40] or "take"


class Recorder:
    def __init__(self, rate: float, root: Path | None = None):
        self.rate = rate
        self.root = Path(root) if root else config.SESSIONS
        self.active = False
        self.last_path: Path | None = None
        self._saving: threading.Thread | None = None

    def start(self, take: str = "take", meta: dict | None = None) -> None:
        self.take = _slug(take)
        self.meta = dict(meta or {})
        self.t0 = time.monotonic()
        self.started = time.strftime("%Y%m%d-%H%M%S")
        self.cols: dict[str, list] = {"t": []}
        self.text: list[dict] = []
        self.active = True

    def tick(self, vectors: dict[str, tuple[np.ndarray, bool]]) -> None:
        if not self.active:
            return
        self.cols["t"].append(time.monotonic() - self.t0)
        n = len(self.cols["t"]) - 1
        for name, (v, fresh) in vectors.items():
            if name not in self.cols:                     # stream appeared mid-take: back-fill zeros
                self.cols[name] = [np.zeros_like(v)] * n
                self.cols[name + "_fresh"] = [False] * n
            self.cols[name].append(np.array(v, np.float32, copy=True))
            self.cols[name + "_fresh"].append(bool(fresh))
        for name, col in self.cols.items():               # stream vanished mid-take: pad
            if len(col) < n + 1:
                col.append(np.zeros_like(col[-1]) if name[-6:] != "_fresh" else False)

    def add_text(self, stream: str, args: list) -> None:
        if self.active:
            self.text.append({"t": time.monotonic() - self.t0, "stream": stream, "args": args})

    @property
    def seconds(self) -> float:
        return len(self.cols["t"]) / self.rate if self.active else 0.0

    def stop(self, block: bool = False) -> Path | None:
        if not self.active:
            return None
        self.active = False
        cols, text = self.cols, self.text
        path = self.root / f"{self.started}_{self.take}"
        meta = {**self.meta, "take": self.take, "started": self.started, "rate": self.rate,
                "frames": len(cols["t"]), "seconds": round(len(cols["t"]) / self.rate, 2)}
        self._saving = threading.Thread(target=self._save, args=(path, cols, text, meta), daemon=False)
        self._saving.start()
        if block:
            self._saving.join()
        self.last_path = path
        return path

    @staticmethod
    def _save(path: Path, cols: dict, text: list, meta: dict) -> None:
        path.mkdir(parents=True, exist_ok=True)
        arrays = {k: np.asarray(v) for k, v in cols.items()}
        np.savez(path / "take.npz", **arrays)
        with open(path / "text.jsonl", "w", encoding="utf-8") as f:
            for ev in text:
                f.write(json.dumps(ev) + "\n")
        (path / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def list_sessions(root: Path | None = None) -> list[Path]:
    root = Path(root) if root else config.SESSIONS
    return sorted(p for p in root.glob("*/take.npz")) if root.exists() else []


def resolve_session(name: str | None, root: Path | None = None) -> Path:
    """'last' / None -> newest take; otherwise a folder name, partial name, or path."""
    if name and Path(name).exists():
        p = Path(name)
        return p if p.is_dir() else p.parent
    takes = list_sessions(root)
    if not takes:
        raise FileNotFoundError("no recorded sessions in data/sessions")
    if not name or name == "last":
        return takes[-1].parent
    hits = [t.parent for t in takes if name in t.parent.name]
    if not hits:
        raise FileNotFoundError(f"no session matching {name!r}")
    return hits[-1]


def load_session(path: str | Path) -> dict:
    path = Path(path)
    if path.is_dir():
        path = path / "take.npz"
    with np.load(path) as d:
        out = {k: d[k] for k in d.files}
    meta_p = path.parent / "meta.json"
    out["_meta"] = json.loads(meta_p.read_text()) if meta_p.exists() else {}
    text_p = path.parent / "text.jsonl"
    out["_text"] = [json.loads(l) for l in text_p.read_text(encoding="utf-8").splitlines() if l.strip()] \
        if text_p.exists() else []
    return out


def concat_sessions(sessions: list[dict], gap_seconds: float = 1.0) -> dict:
    """Join takes for training. A gap of non-fresh frames between takes resets the pose trackers,
    so no false velocity spike is learned at the joins."""
    if len(sessions) == 1:
        return sessions[0]
    keys = sorted({k for s in sessions for k in s if not k.startswith("_") and k != "t"
                   and not k.endswith("_fresh")})
    rate = float(sessions[0].get("_meta", {}).get("rate", 60))
    gap = int(gap_seconds * rate)
    out: dict[str, list] = {k: [] for k in keys}
    fr: dict[str, list] = {k: [] for k in keys}
    T = 0
    for s in sessions:
        n = len(s["t"])
        for k in keys:
            dims = next(x[k].shape[1:] for x in sessions if k in x)
            v = s[k] if k in s else np.zeros((n, *dims), np.float32)
            f = s.get(k + "_fresh", np.ones(n, bool)) if k in s else np.zeros(n, bool)
            out[k] += [v, np.zeros((gap, *dims), np.float32)]
            fr[k] += [f, np.zeros(gap, bool)]
        T += n + gap
    res = {k: np.concatenate(v) for k, v in out.items()}
    res.update({k + "_fresh": np.concatenate(v) for k, v in fr.items()})
    res["t"] = np.arange(T) / rate
    res["_meta"] = {"take": "+".join(s.get("_meta", {}).get("take", "?") for s in sessions), "rate": rate}
    res["_text"] = [ev for s in sessions for ev in s.get("_text", [])]
    return res


def resolve_sessions(spec: str | None, root: Path | None = None) -> list[Path]:
    """'last' | 'all' | 'today' | comma-separated names -> session folders (oldest first)."""
    spec = (spec or "last").strip()
    takes = [t.parent for t in list_sessions(root)]
    if spec == "all":
        out = takes
    elif spec == "today":
        day = time.strftime("%Y%m%d")
        out = [p for p in takes if p.name.startswith(day)]
    else:
        out = [resolve_session(s.strip(), root) for s in spec.split(",") if s.strip()]
    if not out:
        raise FileNotFoundError(f"no sessions for {spec!r}")
    return out
