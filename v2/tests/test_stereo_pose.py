import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from sl2 import rig, stereo_pose as sp  # noqa: E402

O = rig.offsets()
OFF = np.subtract(O["BL"], O["TL"])
TILE = rig.TILE


def person(cx, cy, Z, rng, noise_px=0.0):
    """Synthetic person: TL landmarks around (cx, cy), and BL = TL shifted by the rig geometry."""
    a = np.zeros((33, 4))
    a[:, 0] = cx + rng.uniform(-0.05, 0.05, 33)
    a[:, 1] = cy + rng.uniform(-0.2, 0.2, 33)
    a[:, 3] = 1.0
    b = a.copy()
    b[:, :2] -= OFF / Z / np.array(TILE)
    b[:, :2] += rng.normal(0, noise_px, (33, 2)) / np.array(TILE)
    return a, b


def test_recovers_distance():
    rng = np.random.default_rng(0)
    for Z in (0.8, 2.0, 4.0):
        a, b = person(0.5, 0.5, Z, rng)
        w, err = sp.joint_depths(a, b, OFF, TILE)
        assert abs(sp.body_depth(w, err, a[:, 3]) - Z) < 1e-6
        assert err.max() < 1e-9


def test_noise_is_tolerable():
    # 1 px landmark noise at 3 m: torso median should land within about 15%
    rng = np.random.default_rng(1)
    zs = []
    for _ in range(200):
        a, b = person(0.5, 0.5, 3.0, rng, noise_px=1.0)
        w, err = sp.joint_depths(a, b, OFF, TILE)
        z = sp.body_depth(w, err, a[:, 3])
        if z:
            zs.append(z)
    assert abs(np.median(zs) - 3.0) < 0.15


def test_matches_two_people_crossed():
    rng = np.random.default_rng(2)
    a0, b0 = person(0.3, 0.5, 1.5, rng)
    a1, b1 = person(0.7, 0.5, 3.0, rng)
    pairs = sp.match([a0, a1], [b1, b0], OFF, TILE)     # BL detections come in the other order
    assert sorted(pairs) == [(0, 1), (1, 0)]


def test_slots_follow_people():
    s = sp.Slots()
    assert s.assign([(0.2, 0.5), (0.8, 0.5)], 0.0) == [0, 1]
    assert s.assign([(0.79, 0.5), (0.21, 0.5)], 0.1) == [1, 0]   # order swapped, slots kept
    assert s.assign([(0.8, 0.5)], 0.2) == [1]
