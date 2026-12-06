import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from shared.schema import Schema  # noqa: E402
from shared import sim  # noqa: E402


@pytest.fixture(scope="session")
def schema():
    return Schema()


@pytest.fixture(scope="session")
def sim_train():
    return sim.simulate_session(150, seed=5)


@pytest.fixture(scope="session")
def sim_test():
    return sim.simulate_session(60, seed=99)


@pytest.fixture(scope="session")
def model(sim_train, schema):
    from shared.engine import train
    return train(sim_train, schema, n=250, log=lambda m: None)
