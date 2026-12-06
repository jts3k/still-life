import numpy as np

from shared import features_pose as fp
from shared.features_audio import AudioFeatures
from shared.sim import SimDancer


def test_silence_is_exactly_zero():
    af = AudioFeatures()
    af.push(np.zeros(4096, np.float32))
    assert np.all(af.frame() == 0)
    af.push(np.random.default_rng(0).normal(0, 1e-5, 4096).astype(np.float32))   # noise floor
    assert np.all(af.frame() == 0)


def test_tone_features():
    sr = 48000
    t = np.arange(4096) / sr
    lo, hi = AudioFeatures(sr), AudioFeatures(sr)
    lo.push(0.3 * np.sin(2 * np.pi * 200 * t))
    hi.push(0.3 * np.sin(2 * np.pi * 4000 * t))
    flo, fhi = lo.frame(), hi.frame()
    assert flo[0] > 0.5 and fhi[0] > 0.5
    assert fhi[1] > flo[1]                       # brightness tracks pitch
    assert np.argmax(flo[3:]) < np.argmax(fhi[3:])


def test_body_normalization():
    raw = SimDancer(0).step()
    body, hip, torso = fp.to_body(raw)
    body /= torso
    mid_hip = 0.5 * (body[fp.L_HIP] + body[fp.R_HIP])
    mid_sh = 0.5 * (body[fp.L_SH] + body[fp.R_SH])
    assert np.allclose(mid_hip, 0, atol=1e-6)
    assert abs(np.linalg.norm(mid_sh[:2]) - 1) < 1e-5
    assert mid_sh[1] > 0                          # y up


def test_absent_body_reads_zero():
    tr = fp.PoseTracker()
    live, f = tr.update(np.zeros(99, np.float32), True)
    assert not live.any() and not f.any()
    live, f = tr.update(SimDancer(0).step(), False)          # stale
    assert not live.any() and not f.any()


def test_stillness_reads_zero_movement():
    base = SimDancer(0).step()
    rng = np.random.default_rng(1)
    tr = fp.PoseTracker()
    for _ in range(300):
        _, f = tr.update(base + rng.normal(0, 0.0015, 99).astype(np.float32), True)
    qom, travel, sharp = f[:3]
    assert qom < 0.02 and travel < 0.02 and sharp < 0.05
    assert f[4] > 0.5                              # still standing: height is a state, not zero


def test_movement_reads_nonzero_and_held_frames_tolerated():
    d = SimDancer(0, styles=["sharp"])
    tr = fp.PoseTracker()
    qs = []
    for t in range(600):
        raw = d.step()
        if t % 2:                                  # 30 fps tracker: every other tick repeats
            raw = prev
        prev = raw
        _, f = tr.update(raw, True)
        qs.append(f[0])
    assert np.mean(qs[120:]) > 0.3
    assert min(qs[120:]) > 0.0                     # held frames never fake a full stop
