import json

import numpy as np

from services.core_service import CoreService
from shared.engine import CoreModel


class FakeSender:
    def __init__(self):
        self.sent = []

    def send(self, address, args):
        self.sent.append((address, args))

    def announce(self, schema, names=None):
        pass


def test_service_ticks_and_controls(schema, model, tmp_path):
    tx = FakeSender()
    svc = CoreService(schema, tx, None, model, "test")      # no receiver -> simulator source
    svc.recorder.root = tmp_path
    svc.handle_ctrl("horizon", [1.0])
    svc.handle_ctrl("alpha", [0.5])
    svc.handle_ctrl("record/start", ["svc"])
    for _ in range(90):
        svc.tick()
    svc.handle_ctrl("record/stop", [])
    svc.recorder._saving.join()
    svc.handle_ctrl("bogus", [1])                           # must not raise
    assert svc.engine.params["horizon"] == 1.0 and svc.engine.params["alpha"] == 0.5
    addrs = {a for a, _ in tx.sent}
    for a in ("/sl/out/pose/live", "/sl/out/pose/pred", "/sl/out/pose/gen", "/sl/core/z",
              "/sl/out/audio/params", "/sl/core/status", "/sl/in/audio/feat"):
        assert a in addrs, a
    pred = [v for a, v in tx.sent if a == "/sl/out/pose/pred"][-1]
    assert len(pred) == 99 and np.all(np.isfinite(pred))
    status = json.loads([v for a, v in tx.sent if a == "/sl/core/status"][-1][0])
    assert status["msg"] == "unknown control bogus"
    assert (svc.recorder.last_path / "take.npz").exists()


def test_speaker_speaks_and_learns(schema, model, tmp_path, monkeypatch):
    import services.core_service as cs
    monkeypatch.setattr(cs, "LIVE_CORPUS", tmp_path / "corpus_live.txt")
    tx = FakeSender()
    svc = CoreService(schema, tx, None, model, "test")
    svc.handle_ctrl("text/rate", [30])
    svc.handle_ctrl("text/preset", ["echo"])
    for _ in range(120):
        svc.tick()
    text = "".join(v[0] for a, v in tx.sent if a == "/sl/out/text")
    assert len(text) > 20
    svc.speaker.hear("the geophone hums under the floor")
    assert "geophone" in svc.speaker.corpus()
    assert (tmp_path / "corpus_live.txt").read_text(encoding="utf-8").startswith("the geophone")


def test_matrix_file_hot_reload(schema, model, tmp_path, monkeypatch):
    import services.core_service as cs
    from shared.matrix import Matrix
    monkeypatch.setattr(cs, "MATRICES", tmp_path)
    tx = FakeSender()
    svc = CoreService(schema, tx, None, model, "test", speaker=False)
    assert (tmp_path / "default.tsv").exists()                # created on first run
    m = Matrix(name="x"); m.set("const", "amp", 0.42)
    m.save(tmp_path / "default.tsv")
    import os, time
    os.utime(tmp_path / "default.tsv", (time.time() + 5, time.time() + 5))
    for _ in range(31):
        svc.tick()
    assert np.isclose(svc.engine.matrix.G[0, 0], 0.42)
    amp = [v for a, v in tx.sent if a == "/sl/out/audio/params"][-1][0]
    assert np.isclose(amp, 0.42)
