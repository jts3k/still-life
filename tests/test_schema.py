import numpy as np


def test_streams_load(schema):
    z = schema["z"]
    assert z.dims == 24 and len(z.labels) == 24
    assert z.labels[0] == "energy" and z.labels[14] == "pose_pc0"
    assert schema["pose_raw"].dims == 99 and len(schema["pose_raw"].labels) == 99


def test_resolve_instance_suffix(schema):
    s, i = schema.resolve("/sl/in/pose/raw/1")
    assert s.name == "pose_raw" and i == 1
    assert schema.resolve("/sl/in/pose/raw")[1] == 0
    assert schema.resolve("/nope")[0] is None


def test_coerce_rejects_and_cleans(schema):
    a = schema["audio_feat"]
    assert schema.coerce(a, [0.5] * 10) is None
    assert schema.coerce(a, ["x"] * 11) is None
    v = schema.coerce(a, [float("nan"), 2.0, -1.0] + [0.1] * 8)
    assert v.dtype == np.float32 and v[0] == 0 and v[1] == 1 and v[2] == 0


def test_meta_args(schema):
    m = schema["audio_feat"].meta_args()
    assert m[0] == "audio_feat" and m[3] == 11 and m[6].startswith("level,")
