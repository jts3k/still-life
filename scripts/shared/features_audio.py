"""Audio features at control rate: level, brightness, onset, 8 mel bands. numpy only.

Silence maps to exactly zero: brightness, onset and mels are gated by level, and level has a floor.
"""
from __future__ import annotations

import numpy as np

N_MELS = 8


def _mel(f):
    return 2595.0 * np.log10(1.0 + f / 700.0)


def mel_filterbank(sr: int, n_fft: int, n_mels: int = N_MELS, fmin=40.0, fmax=12000.0) -> np.ndarray:
    fmax = min(fmax, sr / 2)
    pts = np.linspace(_mel(fmin), _mel(fmax), n_mels + 2)
    hz = 700.0 * (10 ** (pts / 2595.0) - 1.0)
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)
    fb = np.zeros((n_mels, freqs.size))
    for m in range(n_mels):
        lo, c, hi = hz[m], hz[m + 1], hz[m + 2]
        up = (freqs - lo) / (c - lo)
        down = (hi - freqs) / (hi - c)
        fb[m] = np.maximum(0.0, np.minimum(up, down))
    fb /= np.maximum(fb.sum(axis=1, keepdims=True), 1e-9)
    return fb


class AudioFeatures:
    """Stateful extractor. Feed it blocks of mono samples; call `frame()` once per control tick."""

    def __init__(self, sr: int = 48000, n_fft: int = 2048, floor_db=-60.0, ceil_db=-6.0,
                 trim_db=0.0, bright_hz=6000.0, onset_gain=4.0, mel_floor_db=-70.0):
        self.sr, self.n_fft = sr, n_fft
        self.floor_db, self.ceil_db, self.trim_db = floor_db, ceil_db, trim_db
        self.bright_hz, self.onset_gain, self.mel_floor_db = bright_hz, onset_gain, mel_floor_db
        self.window = np.hanning(n_fft).astype(np.float32)
        self.freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)
        self.fb = mel_filterbank(sr, n_fft)
        self.buf = np.zeros(n_fft, np.float32)
        self.prev_mag: np.ndarray | None = None

    def push(self, samples: np.ndarray) -> None:
        s = np.asarray(samples, np.float32).ravel()
        if s.size >= self.n_fft:
            self.buf[:] = s[-self.n_fft:]
        else:
            self.buf = np.roll(self.buf, -s.size)
            self.buf[-s.size:] = s

    def frame(self) -> np.ndarray:
        x = self.buf
        rms = float(np.sqrt(np.mean(x * x)) + 1e-12)
        db = 20 * np.log10(rms) + self.trim_db
        level = float(np.clip((db - self.floor_db) / (self.ceil_db - self.floor_db), 0, 1))
        mag = np.abs(np.fft.rfft(x * self.window))
        tot = float(mag.sum()) + 1e-12
        centroid = float((self.freqs * mag).sum() / tot)
        gate = min(1.0, level * 4.0)          # fade descriptors in over the bottom quarter of level
        brightness = float(np.clip(centroid / self.bright_hz, 0, 1)) * gate
        if self.prev_mag is None:
            flux = 0.0
        else:
            flux = float(np.maximum(mag - self.prev_mag, 0).sum() / tot)
        self.prev_mag = mag
        onset = float(np.clip(flux * self.onset_gain, 0, 1)) * gate
        power = self.fb @ (mag * mag) / (self.n_fft ** 2)
        mel_db = 10 * np.log10(power + 1e-20) + self.trim_db
        mels = np.clip((mel_db - self.mel_floor_db) / (-self.mel_floor_db - 10.0), 0, 1) * gate
        out = np.empty(3 + N_MELS, np.float32)
        out[:3] = level, brightness, onset
        out[3:] = mels
        return out
