"""Callbacks for the OSC In DAT (/project1/sl/oscin). Receives everything the core sends."""
import time

import numpy as np

POSE = {
    "/sl/out/pose/live": "live",
    "/sl/out/pose/live/1": "live1",
    "/sl/out/pose/pred": "pred",
    "/sl/out/pose/gen": "gen",
}
VEC = {
    "/sl/core/z": "z",
    "/sl/core/state": "state",
    "/sl/in/audio/feat": "audio_feat",
    "/sl/in/pose/feat": "pose_feat",
    "/sl/in/speech/rate": "speech_rate",
    "/sl/out/audio/params": "audio_params",
    "/sl/out/audio/pred": "audio_pred",
    "/sl/out/matrix": "matrix",
}


def _main():
    return op("td_main").module  # noqa: F821


def onReceiveOSC(dat, rowIndex, message, byteData, timeStamp, address, args, peer):
    m = _main()
    s = m.state()
    s["last_rx"] = time.monotonic()
    if address in POSE:
        s["pose"][POSE[address]] = np.asarray(args, np.float32)
    elif address in VEC:
        s["vec"][VEC[address]] = np.asarray(args, np.float32)
    elif address == "/sl/out/pose/present":
        s["present"] = [int(a) for a in args]
    elif address == "/sl/core/status":
        m.set_status(args[0])
    elif address == "/sl/in/speech/text":
        s["speech"] = str(args[0])
        d = op("speech_text")  # noqa: F821
        if d is not None:
            d.text = s["speech"]
    elif address == "/sl/out/text":
        s["text"] = (s["text"] + str(args[0]))[-600:]
        d = op("reservoir_text")  # noqa: F821
        if d is not None:
            d.text = s["text"]
    return
