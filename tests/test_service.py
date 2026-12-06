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
