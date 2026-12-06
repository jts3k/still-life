"""Runs INSIDE TouchDesigner (module of the synced Text DAT /project1/sl/td_main).

Holds the shared state that OSC callbacks write and Script SOPs/CHOPs read, plus the per-frame
hook. Imports only numpy and the stdlib (both ship with TD).

State lives in COMP storage (sl.storage['sl']), so it survives this module being re-synced.
"""
import json
import time

import numpy as np

BODIES = ("live", "live1", "pred", "gen")
FORCE_COOK = ("geo_live/skel", "geo_live1/skel", "geo_pred/skel", "geo_gen/skel", "sl_chans")


def sl():
    return me.parent()  # noqa: F821  (me is provided by TD)


def state():
    comp = sl()
    s = comp.fetch("sl", None, search=False)
    if s is None:
        s = {
            "pose": {b: None for b in BODIES},
            "present": [0, 0],
            "vec": {},            # name -> np.ndarray: z, state, audio_feat, pose_feat, audio_params, speech_rate
            "status": {},
            "speech": "",
            "text": "",
            "last_rx": 0.0,
        }
        comp.store("sl", s)
    return s


def on_start():
    state()
    print("[still, life] TD runtime ready; listening for the core on the OSC In DAT")


def frame_end(frame):
    comp = sl()
    for path in FORCE_COOK:
        o = comp.op(path)
        if o is not None:
            o.cook(force=True)
    pose_out = comp.op("pose_out")
    if pose_out is not None:
        pose_out.module.send_pose(comp)


def connected(timeout=1.0):
    return time.monotonic() - state()["last_rx"] < timeout


def set_status(js):
    s = state()
    try:
        s["status"] = json.loads(js)
    except ValueError:
        return
    st = s["status"]
    panel = sl().op("panel")
    mname = st.get("matrix")
    if mname and panel is not None and hasattr(panel.par, "Matrix") and panel.par.Matrix.eval() != mname:
        panel.par.Matrix = mname            # a preset switched the matrix: follow it
    dat = sl().op("status")
    if dat is not None:
        dat.text = (f"{st.get('msg', '')}\n"
                    f"source {st.get('source')}  model {st.get('model')}  matrix {st.get('matrix')}  "
                    f"{'REC ' + str(st.get('rec_seconds')) + 's' if st.get('recording') else ''}"
                    f"{' TRAINING' if st.get('training') else ''}  tick {st.get('tick_ms')} ms")
