"""The data contract: stream descriptions loaded from config/streams.yaml.

Each numeric stream has a fixed size and nominal range. `Schema.coerce` turns an incoming OSC
argument list into a float32 vector of the right size (or rejects it), so nothing downstream ever
sees a malformed frame. `Stream.meta_args` is what gets announced at /sl/meta/<name>.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import config

N_LANDMARKS = 33


def _expand_labels(labels, dims: int) -> list[str]:
    if labels == "landmarks33_xyz":
        return [f"{a}{i}" for i in range(N_LANDMARKS) for a in "xyz"]
    if isinstance(labels, list):
        return [str(x) for x in labels]
    return [f"v{i}" for i in range(dims)]


@dataclass
class Stream:
    name: str
    address: str
    kind: str = "vector"          # "vector" | "text"
    dims: int = 0
    lo: float = 0.0
    hi: float = 1.0
    labels: list[str] = field(default_factory=list)
    doc: str = ""

    def index(self, label: str) -> int:
        return self.labels.index(label)

    def meta_args(self) -> list:
        return [self.name, self.address, self.kind, int(self.dims), float(self.lo), float(self.hi),
                ",".join(self.labels)]

    def zeros(self) -> np.ndarray:
        return np.zeros(self.dims, np.float32)


class Schema:
    def __init__(self, cfg: dict | None = None):
        cfg = cfg if cfg is not None else config.streams_config()
        self.cfg = cfg
        self.control_rate = float(cfg.get("control_rate", 60))
        self.stale_after = float(cfg.get("stale_after", 0.5))
        self.streams: dict[str, Stream] = {}
        latent = cfg.get("latent", {})
        for name, s in cfg["streams"].items():
            kind = s.get("kind", "vector")
            dims = int(s.get("dims", 0))
            lo, hi = s.get("range", [0, 1])
            labels = s.get("labels")
            if labels == "latent_slots":
                labels = [sl["name"] for sl in latent.get("slots", [])] + [
                    f"pose_pc{i}" for i in range(int(latent.get("pose_pcs", 0)))]
                labels = labels + [f"z{i}" for i in range(len(labels), dims)]
                if len(labels) != dims:
                    raise ValueError(f"latent has {len(labels)} slots but z.dims={dims}")
            st = Stream(name, s["address"], kind, dims, float(lo), float(hi),
                        _expand_labels(labels, dims) if kind == "vector" else [], s.get("doc", ""))
            if kind == "vector" and len(st.labels) != dims:
                raise ValueError(f"stream {name}: {len(st.labels)} labels for {dims} dims")
            self.streams[name] = st
        self.by_address = {s.address: s for s in self.streams.values()}

    def __getitem__(self, name: str) -> Stream:
        return self.streams[name]

    def resolve(self, address: str) -> tuple[Stream | None, int]:
        """Map an OSC address to (stream, instance index). '/sl/in/pose/raw/1' -> (pose_raw, 1)."""
        s = self.by_address.get(address)
        if s is not None:
            return s, 0
        head, _, tail = address.rpartition("/")
        if tail.isdigit() and head in self.by_address:
            return self.by_address[head], int(tail)
        return None, 0

    def coerce(self, stream: Stream, args) -> np.ndarray | None:
        """Validate an OSC arg list against a vector stream. Returns None if unusable."""
        if stream.kind != "vector":
            return None
        try:
            v = np.asarray(args, dtype=np.float32).ravel()
        except (TypeError, ValueError):
            return None
        if v.size != stream.dims:
            return None
        v = np.nan_to_num(v, nan=0.0, posinf=stream.hi, neginf=stream.lo)
        return np.clip(v, stream.lo, stream.hi, out=v)
