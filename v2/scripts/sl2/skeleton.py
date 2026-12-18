"""Skeleton OSC in the layout Jesse's Regressor (Max for Live) already uses. Numpy only.

One message per person, always 99 floats, grouped by axis:

    x0 .. x32, y0 .. y32, z0 .. z32        (33 MediaPipe pose landmarks; y points down)

    /pose/1, /pose/2            centred on the hips: how the body is shaped, not where it stands
    /pose/raw/1, /pose/raw/2    the same, uncentred: x, y are 0..1 across the TL camera's view

z is MediaPipe's own estimate (about the same scale as x, hips near 0, negative = toward the camera),
not the stereo distance in metres. Nothing is sent while a body is not seen, so the Regressor
holds its last input.
"""
import numpy as np

HIPS = (23, 24)


def flat(landmarks, centred=True):
    """(33, >=3) landmarks -> 99 floats, x's then y's then z's."""
    p = np.array(landmarks, np.float64)[:, :3]
    if centred:
        p[:, :2] -= p[list(HIPS), :2].mean(0)
    return [float(v) for v in p.T.ravel()]


def messages(slot, landmarks):
    """[(address, floats)] for person slot 0 or 1. Addresses count from 1, like the Regressor's."""
    return [(f"/pose/{slot + 1}", flat(landmarks)), (f"/pose/raw/{slot + 1}", flat(landmarks, centred=False))]
