import numpy as np

from shared.engine import CoreModel, Engine, evaluate
from shared.recorder import Recorder, concat_sessions, load_session


def test_trained_ghost_beats_hold(model, sim_test, schema):
    r = evaluate(model, sim_test, schema, horizon=0.5)
    assert r["frames"] > 1000
    assert r["r2"] > r["r2_hold"]


def test_model_save_load_identical(model, schema, sim_test, tmp_path):
    p = model.save(tmp_path / "m.npz")
    m2 = CoreModel.load(p)
    outs = []
    for m in (model, m2):
        m.esn.reset()
        e = Engine(schema, m)
        for t in range(120):
            o = e.tick({"audio_feat": sim_test["audio_feat"][t]}, [(sim_test["pose_raw_0"][t], True)])
        outs.append(o)
    for k in ("pose_pred", "pose_gen", "audio_params", "z"):
        assert np.allclose(outs[0][k], outs[1][k], atol=1e-5), k


def test_no_inputs_and_free_run_stay_finite(model, schema):
    model.esn.reset()
    e = Engine(schema, model)
    e.set_param("alpha", 0.0)
    e.set_param("rho", 1.3)
    for _ in range(600):
        o = e.tick({}, [])
    for k in ("pose_pred", "pose_gen", "audio_params", "z", "state"):
        assert np.all(np.isfinite(o[k])), k
    assert o["present"] == [False, False]
    assert not o["pose_live"][0].any()


def test_untrained_model_runs(schema):
    e = Engine(schema, CoreModel.untrained(schema, n=100))
    o = e.tick({}, [])
    assert "pose_pred" not in o and o["audio_params"].shape == (8,)


def test_hot_swap_keeps_state(model, schema, sim_test):
    model.esn.reset()
    e = Engine(schema, model)
    for t in range(60):
        e.tick({}, [(sim_test["pose_raw_0"][t], True)])
    x = model.esn.x.copy()
    clone = CoreModel.load(model.save(__import__("pathlib").Path(__import__("tempfile").mkdtemp()) / "c.npz"))
    e.set_model(clone)
    assert np.allclose(clone.esn.x, x)


def test_recorder_roundtrip_and_concat(tmp_path, schema):
    rec = Recorder(60, root=tmp_path)
    rec.start("unit test!")
    for t in range(30):
        rec.tick({"audio_feat": (np.full(11, t / 30, np.float32), True),
                  "pose_raw_0": (np.full(99, 0.5, np.float32), t % 2 == 0)})
    rec.add_text("speech_text", ["hello", 1])
    path = rec.stop(block=True)
    assert path.name.endswith("unit-test")
    s = load_session(path)
    assert s["audio_feat"].shape == (30, 11) and s["pose_raw_0_fresh"].sum() == 15
    assert s["_text"][0]["args"] == ["hello", 1] and s["_meta"]["frames"] == 30
    both = concat_sessions([s, s])
    assert both["audio_feat"].shape[0] == 2 * (30 + 60) and len(both["t"]) == 180   # 1 s gap per take
    assert not both["audio_feat_fresh"][30:90].any()


def test_crossmodal_stage_b(model, schema, sim_test):
    assert model.cca is not None, "sim audio is coupled to movement, so CCA should be fitted"
    assert model.meta["holdout_r2"]["cca_corr"][0] > 0.5
    model.esn.reset()
    e = Engine(schema, model)
    e.set_param("xmodal", 1.0)
    for t in range(120):
        o = e.tick({"audio_feat": sim_test["audio_feat"][t]}, [(sim_test["pose_raw_0"][t], True)])
    assert o["audio_pred"].shape == (11,) and np.all(np.isfinite(o["pose_gen"]))
