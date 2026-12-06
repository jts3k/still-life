"""Control matrix: sources (inputs + core signals) -> destinations (sound, text, visuals).

    out[j] = clip( sum_i  gain[i, j] * source[i] , 0, 1 )

Stored as a tab-separated file config/matrix/<name>.tsv: first row = "source" + destination names,
then one row per source (blank cell = 0). Unknown rows/columns are ignored, missing ones are 0, so
the file can be edited by hand, in Excel, or from the TD table without breaking anything.
Raw-input rows are the legible one-to-one routes; reservoir rows (res*, energy_pred, surprise) go
through the ESN. numpy only (also imported inside TD for the labels).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

# (name, description) — order is the wire order of nothing; sources are looked up by name.
SOURCES = [
    ("const", "constant 1: use for baselines"),
    ("energy", "energy fed into the reservoir (follows room; in free-run, the reservoir's own)"),
    ("level", "mic level"),
    ("brightness", "mic spectral brightness"),
    ("onset", "mic onsets / attacks"),
    ("low", "mic low bands"),
    ("mid", "mic mid bands"),
    ("high", "mic high bands"),
    ("qom", "body: quantity of motion"),
    ("travel", "body: travelling through space"),
    ("sharpness", "body: sudden changes of speed"),
    ("extension", "body: limbs away from centre"),
    ("height", "body: vertical extent (low = floor work)"),
    ("spread", "body: horizontal extent"),
    ("tilt", "body: torso off vertical"),
    ("asymmetry", "body: left/right difference"),
    ("speech", "speech activity"),
    ("energy_pred", "reservoir's predicted energy (leads; continues in free-run)"),
    ("surprise", "distance between ghost and dancer (misprediction)"),
    ("res1", "reservoir signal 1"),
    ("res2", "reservoir signal 2"),
    ("res3", "reservoir signal 3"),
    ("res4", "reservoir signal 4"),
    ("learned_sound", "learned body->sound level (after training on takes with sound)"),
]
DESTS = [
    ("amp", "synth"), ("pitch", "synth"), ("brightness", "synth"), ("density", "synth"),
    ("roughness", "synth"), ("space", "synth"), ("pan", "synth"), ("grain", "synth"),
    ("text_level", "speaking reservoir disturbance (like loudness)"),
    ("text_bright", "speaking reservoir disturbance (like brightness)"),
    ("text_onset", "speaking reservoir disturbance (like attacks)"),
    ("live_alpha", "visual: opacity of the tracked body"),
    ("ghost_alpha", "visual: opacity of the ghost"),
    ("gen_alpha", "visual: opacity of the generated body"),
    ("text_alpha", "visual: opacity of the text"),
]
SOURCE_NAMES = [s for s, _ in SOURCES]
DEST_NAMES = [d for d, _ in DESTS]
SYNTH = slice(0, 8)
TEXT = slice(8, 11)
VISUAL = slice(11, 15)


class Matrix:
    def __init__(self, gains: np.ndarray | None = None, name: str = "default"):
        self.G = np.zeros((len(SOURCES), len(DESTS)), np.float32) if gains is None else gains.astype(np.float32)
        self.name = name
        self.warnings: list[str] = []

    def apply(self, src: dict[str, float]) -> np.ndarray:
        v = np.array([float(src.get(n, 0.0)) for n in SOURCE_NAMES], np.float32)
        return np.clip(v @ self.G, 0, 1)

    def set(self, source: str, dest: str, gain: float):
        self.G[SOURCE_NAMES.index(source), DEST_NAMES.index(dest)] = gain

    # ---- tsv ----
    @classmethod
    def parse(cls, text: str, name: str = "default") -> "Matrix":
        m = cls(name=name)
        lines = [ln.rstrip("\r") for ln in text.splitlines() if ln.strip()]
        if not lines:
            return m
        header = [h.strip() for h in lines[0].split("\t")]
        cols = {}
        for j, h in enumerate(header[1:], start=1):
            if h in DEST_NAMES:
                cols[j] = DEST_NAMES.index(h)
            elif h:
                m.warnings.append(f"unknown destination column {h!r}")
        for ln in lines[1:]:
            cells = ln.split("\t")
            src = cells[0].strip()
            if src not in SOURCE_NAMES:
                m.warnings.append(f"unknown source row {src!r}")
                continue
            i = SOURCE_NAMES.index(src)
            for j, c in enumerate(cells[1:], start=1):
                c = c.strip()
                if j in cols and c:
                    try:
                        m.G[i, cols[j]] = float(c)
                    except ValueError:
                        m.warnings.append(f"bad number {c!r} at {src}/{header[j]}")
        return m

    def to_tsv(self) -> str:
        rows = ["source\t" + "\t".join(DEST_NAMES)]
        for i, s in enumerate(SOURCE_NAMES):
            rows.append(s + "\t" + "\t".join("" if g == 0 else f"{g:g}" for g in self.G[i]))
        return "\n".join(rows) + "\n"

    @classmethod
    def load(cls, path: str | Path) -> "Matrix":
        path = Path(path)
        return cls.parse(path.read_text(encoding="utf-8"), name=path.stem)

    def save(self, path: str | Path):
        Path(path).write_text(self.to_tsv(), encoding="utf-8", newline="\n")


def default_matrix() -> Matrix:
    m = Matrix(name="default")
    for s, d, g in [
        ("energy", "amp", 1.0),
        ("const", "pitch", 0.3), ("res1", "pitch", 0.4), ("height", "pitch", 0.3),
        ("brightness", "brightness", 0.5), ("extension", "brightness", 0.5),
        ("onset", "density", 0.5), ("sharpness", "density", 0.5),
        ("res2", "roughness", 0.6), ("surprise", "roughness", 0.4),
        ("const", "space", 0.3), ("res3", "space", 0.5),
        ("const", "pan", 0.35), ("res4", "pan", 0.3),
        ("qom", "grain", 0.5), ("travel", "grain", 0.5),
        ("energy", "text_level", 1.0),
        ("brightness", "text_bright", 0.6), ("extension", "text_bright", 0.6),
        ("onset", "text_onset", 0.6), ("sharpness", "text_onset", 0.6),
        ("const", "live_alpha", 1.0), ("const", "ghost_alpha", 0.85),
        ("const", "gen_alpha", 1.0), ("const", "text_alpha", 1.0),
    ]:
        m.set(s, d, g)
    return m


def legible_matrix() -> Matrix:
    """Teach the grammar: raw inputs drive outputs one-to-one, no reservoir rows."""
    m = Matrix(name="legible")
    for s, d, g in [
        ("level", "amp", 1.0), ("qom", "amp", 0.6),
        ("height", "pitch", 0.8), ("const", "pitch", 0.1),
        ("brightness", "brightness", 1.0), ("onset", "density", 1.0),
        ("sharpness", "roughness", 1.0), ("extension", "space", 1.0),
        ("const", "pan", 0.5), ("travel", "grain", 1.0),
        ("level", "text_level", 1.0), ("brightness", "text_bright", 1.0), ("onset", "text_onset", 1.0),
        ("const", "live_alpha", 1.0), ("const", "ghost_alpha", 0.3),
        ("const", "gen_alpha", 0.5), ("const", "text_alpha", 1.0),
    ]:
        m.set(s, d, g)
    return m
