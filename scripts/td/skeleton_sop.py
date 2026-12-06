"""Script SOP callbacks: draws one wireframe body from the latest pose in TD state.

Each Script SOP lives inside a Geometry COMP named geo_<body> (live, live1, pred, gen) and
reads that body. Absent bodies (all zeros) draw nothing.
"""
import numpy as np

# MediaPipe POSE_CONNECTIONS (kept in sync with scripts/shared/features_pose.py:EDGES)
EDGES = [
    (0, 1), (1, 2), (2, 3), (3, 7), (0, 4), (4, 5), (5, 6), (6, 8), (9, 10),
    (11, 12), (11, 13), (13, 15), (15, 17), (15, 19), (15, 21), (17, 19),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22), (18, 20),
    (11, 23), (12, 24), (23, 24), (23, 25), (24, 26), (25, 27), (26, 28),
    (27, 29), (28, 30), (29, 31), (30, 32), (27, 31), (28, 32),
]
FACE = set(range(1, 11))


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    scriptOp.clear()
    body = scriptOp.parent().name.replace("geo_", "")
    s = op("td_main").module.state()  # noqa: F821
    pose = s["pose"].get(body)
    if pose is None or pose.size != 99 or not np.any(pose):
        return
    P = pose.reshape(33, 3)
    pts = []
    for i in range(33):
        p = scriptOp.appendPoint()
        p.P = (float(P[i, 0]), float(P[i, 1]), float(-P[i, 2]))   # MediaPipe z is toward camera
        pts.append(p)
    for a, b in EDGES:
        if a in FACE and b in FACE:
            continue                                                # keep the face minimal
        poly = scriptOp.appendPoly(2, closed=False, addPoints=False)
        poly[0].point = pts[a]
        poly[1].point = pts[b]
    return
