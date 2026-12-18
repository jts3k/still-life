import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from sl2 import predict  # noqa: E402

BASE = np.zeros((33, 4))
BASE[:, 3] = 1
for j, xy in zip(predict.JOINTS, [(0, -.30), (.04, -.2), (-.04, -.2), (.08, -.1), (-.08, -.1), (.09, 0), (-.09, 0),
                                  (.03, 0), (-.03, 0), (.03, .15), (-.03, .15), (.03, .3), (-.03, .3)]):
    BASE[j, :2] = xy


def dancer(seconds, period, rng, fps=20.0, noise=0.002):
    """A phrase of smooth random joint movement that repeats every `period` s (inf = never), with jitter."""
    t = np.arange(0, seconds, 1 / fps) + rng.uniform(0, 0.01, int(seconds * fps))
    phase = t if np.isinf(period) else t + 0.15 * np.sin(t / 7)          # not perfectly in time
    f = np.arange(1, 6) / (8.0 if np.isinf(period) else period)
    if np.isinf(period):
        f = f * rng.uniform(0.7, 1.3, 5) * np.sqrt(2)
    amp, ph = rng.normal(0, 0.02, (5, 33, 2)), rng.uniform(0, 6.28, (5, 33, 2))
    walk, wp = rng.normal(0, 0.05, (5, 2)), rng.uniform(0, 6.28, (5, 2))
    s = np.sin(2 * np.pi * phase[:, None, None, None] * f[:, None, None] + ph)
    out = np.repeat(BASE[None], len(t), 0)
    out[:, :, :2] += (s * amp).sum(1) + (np.sin(2 * np.pi * phase[:, None, None] * f[:, None] + wp) * walk).sum(1)[:, None]
    out[:, :, :2] += 0.5 + rng.normal(0, noise, (len(t), 33, 2))
    return t, out


def run(horizon, period, seconds=60):
    p = predict.Predictor(1, horizon)
    for t, lm in zip(*dancer(seconds, period, np.random.default_rng(3))):
        pts, conf = p.update(0, t, lm)
        assert pts.shape == (13, 2) and np.isfinite(pts).all() and 0 <= conf <= 1
    return p


def test_repeating_phrase_is_predicted_5s_ahead():
    assert run(5.0, 8.0).skill(0) > 0.6


def test_short_horizon():
    assert run(0.5, 8.0).skill(0) > 0.4


def test_zero_horizon_is_the_live_body():
    p = predict.Predictor(1, 0.0)
    _, lm = dancer(3, 8.0, np.random.default_rng(0))
    for i, a in enumerate(lm):
        pts, _ = p.update(0, i / 15, a)
    assert np.abs(pts - a[list(predict.JOINTS), :2]).max() < 0.03


def test_lost_body_and_changing_horizon():
    p = predict.Predictor(2, 5.0)
    t, lm = dancer(40, 8.0, np.random.default_rng(1))
    for i, (ti, a) in enumerate(zip(t, lm)):
        if 400 < i < 440:
            continue                          # out of sight for 2 s
        p.set_horizon(1.0 + i % 300 / 60)
        pts, _ = p.update(i // 200 % 2, ti, a)     # slots swap too
        assert np.isfinite(pts).all()


def test_memory_stays_bounded(monkeypatch):
    monkeypatch.setattr(predict, "MEMORY", 20)
    p = run(2.0, 8.0, 70)
    assert p.tracks[0].n <= 300 and p.tracks[0].dropped > 0
    assert p.skill(0) > 0.5


def test_followed_body_is_kept_until_gone():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "services"))
    import pose_stereo as ps
    b, sent = ps.Bodies(2, 5.0, "127.0.0.1", 9199, 0), []
    b.osc.send_message = lambda _a, v: sent.append(v)
    body = (0.0, [1.0] * 80)

    def second(t, *here):
        b.figs = [(t, body[1]) if h else None for h in here]
        b.send(t)
        assert len(sent[-1]) == 161
        return sent[-1][160] % 1 > 0.25
    assert not second(0, True, False)
    assert not second(1, True, True)
    assert second(2, False, True)
    assert second(3, True, True)          # the first one is back: no jump
    assert second(4, False, False)
    assert not second(5, True, False)
