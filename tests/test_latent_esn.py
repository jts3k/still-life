import numpy as np

from shared.esn import ESN
from shared.latent import CCA, LatentMap, PosePCA, ridge
from shared.sim import simulate_session


def test_nothing_happening_is_origin(schema):
    lat = LatentMap(schema)
    frames = {n: schema[n].zeros() for n in ("audio_feat", "pose_feat", "speech_embed", "speech_rate")}
    assert not lat(frames, None).any()
    assert not lat(frames, np.zeros(10, np.float32)).any()


def test_latent_slot_mixing(schema):
    lat = LatentMap(schema)
    frames = {n: schema[n].zeros() for n in ("audio_feat", "pose_feat", "speech_embed", "speech_rate")}
    frames["audio_feat"] = frames["audio_feat"].copy(); frames["audio_feat"][0] = 0.3
    frames["pose_feat"] = frames["pose_feat"].copy(); frames["pose_feat"][0] = 0.7
    z = lat(frames)
    assert np.isclose(z[0], 0.7)                    # energy = max(audio level, body qom)
    T = 5
    zb = lat.batch({k: np.tile(v, (T, 1)) for k, v in frames.items()})
    assert np.allclose(zb, z)


def test_pose_pca_roundtrip():
    from shared.engine import replay_poses
    s = simulate_session(30, seed=2)
    lives, _, pres = replay_poses(s, 60)
    P = lives[0][pres[0]]
    pca = PosePCA.fit(P, 10)
    rec = pca.decode(pca.encode(P))
    rel = np.linalg.norm(rec - P) / np.linalg.norm(P - pca.mean)
    assert rel < 0.5
    assert not pca.encode(np.zeros(99, np.float32)).any()


def test_cca_finds_shared_signal():
    rng = np.random.default_rng(0)
    s = rng.standard_normal((2000, 2))
    X = np.hstack([s @ rng.standard_normal((2, 5)), rng.standard_normal((2000, 3))])
    Y = np.hstack([s @ rng.standard_normal((2, 4)), rng.standard_normal((2000, 6))]) + 0.1 * rng.standard_normal((2000, 10))
    cca = CCA.fit(X, Y, k=3)
    assert cca.corr[0] > 0.95 and cca.corr[1] > 0.9 and cca.corr[2] < 0.3
    a, b = cca.transform_x(X)[:, 0], cca.transform_y(Y)[:, 0]
    assert abs(np.corrcoef(a, b)[0, 1]) > 0.95


def test_esn_radius_and_echo():
    esn = ESN(3, n=200, seed=1, rho=0.8, leak=1.0, bias_scale=0.0)
    assert abs(np.max(np.abs(np.linalg.eigvals(esn.W.astype(np.float64)))) - 1) < 1e-3
    esn.step(np.ones(3, np.float32))
    for _ in range(200):
        esn.step(np.zeros(3, np.float32))
    assert np.abs(esn.x).max() < 1e-3                # rho < 1: echoes fade


def test_esn_roundtrip():
    a = ESN(4, n=50, seed=3)
    b = ESN.from_dict(a.to_dict())
    u = np.ones(4, np.float32) * 0.2
    assert np.allclose(a.step(u), b.step(u))


def test_ridge_recovers_linear_map():
    rng = np.random.default_rng(0)
    X = rng.standard_normal((500, 6))
    W = rng.standard_normal((6, 2))
    assert np.allclose(ridge(X, X @ W, 1e-8), W, atol=1e-4)
