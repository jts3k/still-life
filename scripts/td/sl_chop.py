"""Script CHOP callbacks: exposes the core's vectors as CHOP channels for meters and mapping.

Channels: audio_feat (level, brightness, ...), pose_feat, z, state, audio_params, present, connected.
Drive TD audio, lights or anything else from these with Select CHOPs.
"""
LABELS = {
    "audio_feat": ["level", "brightness", "onset"] + [f"mel{i}" for i in range(8)],
    "pose_feat": ["qom", "travel", "sharpness", "extension", "height", "spread", "tilt", "asymmetry"],
    "audio_params": ["amp", "pitch", "brightness", "density", "roughness", "space", "pan", "grain"],
    "state": ["pc0", "pc1", "pc2"],
    "audio_pred": ["level", "brightness", "onset"] + [f"mel{i}" for i in range(8)],
}
# control-matrix destinations, exposed as out_<name> (mirror of scripts/shared/matrix.py DESTS)
MATRIX_OUT = ["amp", "pitch", "brightness", "density", "roughness", "space", "pan", "grain",
              "text_level", "text_bright", "text_onset", "live_alpha", "ghost_alpha", "gen_alpha", "text_alpha"]


def onSetupParameters(scriptOp):
    return


def onCook(scriptOp):
    m = op("td_main").module  # noqa: F821
    s = m.state()
    scriptOp.clear()
    scriptOp.numSamples = 1
    for group, labels in LABELS.items():
        v = s["vec"].get(group)
        for i, name in enumerate(labels):
            c = scriptOp.appendChan(f"{group}_{name}")
            c[0] = float(v[i]) if v is not None and i < len(v) else 0.0
    mo = s["vec"].get("matrix")
    for i, name in enumerate(MATRIX_OUT):
        c = scriptOp.appendChan(f"out_{name}")
        c[0] = float(mo[i]) if mo is not None and i < len(mo) else (1.0 if name.endswith("alpha") else 0.0)
    z = s["vec"].get("z")
    for i in range(24):
        c = scriptOp.appendChan(f"z{i}")
        c[0] = float(z[i]) if z is not None and i < len(z) else 0.0
    for i in range(2):
        c = scriptOp.appendChan(f"present{i}")
        c[0] = float(s["present"][i]) if i < len(s["present"]) else 0.0
    c = scriptOp.appendChan("connected")
    c[0] = 1.0 if m.connected() else 0.0
    return
