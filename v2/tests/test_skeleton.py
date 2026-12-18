import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from sl2 import skeleton  # noqa: E402


def test_layout_matches_regressor():
    lm = np.random.default_rng(0).uniform(0, 1, (33, 4))
    msgs = dict(skeleton.messages(1, lm))
    assert set(msgs) == {"/pose/2", "/pose/raw/2"}
    raw, cen = np.array(msgs["/pose/raw/2"]), np.array(msgs["/pose/2"])
    assert len(raw) == len(cen) == 99
    assert np.allclose(raw, np.concatenate([lm[:, 0], lm[:, 1], lm[:, 2]]))     # grouped by axis
    # like the Regressor's stored examples: the two hips mirror each other around 0
    assert np.isclose(cen[23], -cen[24]) and np.isclose(cen[33 + 23], -cen[33 + 24])
    assert np.allclose(cen[66:], lm[:, 2])


def test_centred_ignores_position():
    lm = np.random.default_rng(1).uniform(0, 1, (33, 4))
    moved = lm.copy()
    moved[:, :2] += (0.2, -0.1)
    assert np.allclose(skeleton.flat(lm), skeleton.flat(moved))
