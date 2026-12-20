import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from sl2 import camo  # noqa: E402

DEFAULT = np.array([k[4] for k in camo.KNOBS])


def knobs(**kw):
    v = DEFAULT.copy()
    for n, x in kw.items():
        v[camo.NAMES.index(n)] = x
    return v


def pose(arm):
    """13 joints, 0..1, arms at height `arm` (0 = down at the hips, 1 = straight up)."""
    j = np.zeros((13, 3))
    j[:, 2] = 1
    pts = [(.5, .30), (.55, .4), (.45, .4), (.6, .5), (.4, .5), (.62, .6), (.38, .6),
           (.53, .6), (.47, .6), (.53, .75), (.47, .75), (.53, .9), (.47, .9)]
    j[:, :2] = pts
    for e, w in ((3, 5), (4, 6)):
        j[e, 1] = .4 - 0.15 * arm
        j[w, 1] = .4 - 0.3 * arm
    return j


def test_encode_roundtrip_and_angle_wrap():
    v = knobs(Angle=170, Size=0.6, Sharebr=0.1)
    assert np.allclose(camo.decode(camo.encode(v)), v)
    mid = camo.decode((camo.encode(knobs(Angle=170)) + camo.encode(knobs(Angle=10))) / 2)
    assert min(mid[camo.ANGLE], 180 - mid[camo.ANGLE]) < 1      # through 0, not 90


def test_body_picks_and_absent():
    nums = np.zeros(161)
    assert camo.body(nums) is None
    nums[80:119] = pose(0).ravel()
    nums[119] = 1                       # only person 2 there
    j = camo.body(nums)
    assert j is not None and np.allclose(j, pose(0))
    assert camo.body(nums, who=0) is None


def test_learner_returns_and_blends(tmp_path):
    L = camo.Learner()
    assert L.predict(np.zeros(26), (0, 0), 0)[0] is None
    for rec, arm, size in ((1, 0.0, 0.1), (2, 1.0, 0.9)):
        s, h, _, _ = camo.features(pose(arm), 16 / 9)
        for _ in range(5):
            L.add(rec, s, h, 0.0, knobs(Size=size))
    lo = L.predict(camo.features(pose(0), 16 / 9)[0], (0.89, 0.6), 0.0)
    hi = L.predict(camo.features(pose(1), 16 / 9)[0], (0.89, 0.6), 0.0)
    mid = L.predict(camo.features(pose(0.5), 16 / 9)[0], (0.89, 0.6), 0.0)
    assert abs(lo[0][0] - 0.1) < 0.05 and lo[1] == 1
    assert abs(hi[0][0] - 0.9) < 0.05 and hi[1] == 2
    assert 0.3 < mid[0][0] < 0.7
    path = str(tmp_path / "ex.json")
    L.save(path)
    L2 = camo.Learner.load(path)
    assert L2.recordings() == 2
    L2.forget_last()
    assert L2.recordings() == 1 and L2.next_rec() == 2
