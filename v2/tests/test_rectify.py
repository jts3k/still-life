import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from sl2 import rig  # noqa: E402


def test_quad_map_matches_opencv():
    """Our rectification (also the maths of rectify.frag) agrees with the OpenCV one FourEyes uses."""
    c = rig.load()
    w, h = 1152, 648
    s = w / c["image_size"][0]

    def scaled(K):
        K = np.array(K, float)
        K[0, 0], K[1, 1] = K[0, 0] * s, K[1, 1] * s
        K[0, 2], K[1, 2] = (K[0, 2] + 0.5) * s - 0.5, (K[1, 2] + 0.5) * s - 0.5
        return K
    X, Y = rig.quad_map((2 * w, 2 * h))
    for k in rig.CAMS:
        mx, my = cv2.initUndistortRectifyMap(scaled(c["cams"][k]["K"]), np.array(c["cams"][k]["dist"]),
                                             np.array(c["rect"]["cams"][k]["R"]), scaled(c["rect"]["K"]),
                                             (w, h), cv2.CV_32FC1)
        r, q = rig.QUAD_OF[k]
        x, y = X[r * h:(r + 1) * h, q * w:(q + 1) * w], Y[r * h:(r + 1) * h, q * w:(q + 1) * w]
        seen = x > -5
        assert seen.mean() > 0.8
        row, col = rig.MOSAIC_OF[k]
        assert np.abs(x - mx - col * w)[seen].max() < 0.01
        assert np.abs(y - my - row * h)[seen].max() < 0.01
