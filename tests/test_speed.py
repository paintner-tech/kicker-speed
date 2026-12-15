import numpy as np
import pytest

from kickerspeed.speed import fit_speed, max_speed, segment_speeds


def straight_shot(v_ms=10.0, fps=240.0, n=12, angle_deg=30.0, noise=0.0, seed=0):
    idx = np.arange(5, 5 + n)
    t = idx / fps
    d = np.array([np.cos(np.radians(angle_deg)), np.sin(np.radians(angle_deg))])
    pts = np.outer(t * v_ms, d) + np.array([0.1, 0.2])
    if noise:
        pts += np.random.default_rng(seed).normal(0, noise, pts.shape)
    return idx, pts


def test_constant_speed_exact():
    idx, pts = straight_shot(v_ms=10.0)
    r = fit_speed(idx, pts, 240)
    assert r.speed_ms == pytest.approx(10.0)
    assert r.speed_kmh == pytest.approx(36.0)
    assert r.n_points == 12
    assert r.duration_s == pytest.approx(11 / 240)
    assert r.rms_residual_m == pytest.approx(0.0, abs=1e-12)


def test_wrong_fps_scales_speed():
    # Datei-fps 30 statt echter 240 -> 8x zu langsam
    idx, pts = straight_shot(v_ms=10.0, fps=240)
    assert fit_speed(idx, pts, 30).speed_ms == pytest.approx(10.0 / 8)


def test_regression_robust_to_noise():
    idx, pts = straight_shot(v_ms=15.0, n=20, noise=0.002)
    r = fit_speed(idx, pts, 240)
    assert r.speed_ms == pytest.approx(15.0, rel=0.03)
    assert r.rms_residual_m > 0


def test_unordered_and_gaps():
    idx, pts = straight_shot(v_ms=8.0)
    keep = [0, 3, 4, 9, 11]
    order = np.array(keep)[::-1]
    assert fit_speed(idx[order], pts[order], 240).speed_ms == pytest.approx(8.0)


def test_max_speed_finds_fast_part():
    fps = 240.0
    idx = np.arange(10)
    x = np.concatenate([np.arange(5) * 0.01, 0.04 + np.arange(1, 6) * 0.05])  # 2.4 m/s, dann 12 m/s
    pts = np.column_stack([x, np.zeros_like(x)])
    assert max_speed(idx, pts, fps, window=3).speed_ms == pytest.approx(12.0)
    assert fit_speed(idx, pts, fps).speed_ms < 12.0


def test_segment_speeds():
    idx, pts = straight_shot(v_ms=5.0, n=4)
    assert np.allclose(segment_speeds(idx, pts, 240), 5.0)


@pytest.mark.parametrize(
    "idx,pts,fps",
    [
        ([1], [[0, 0]], 240),
        ([1, 1], [[0, 0], [1, 1]], 240),
        ([1, 2], [[0, 0], [1, 1]], 0),
        ([1, 2, 3], [[0, 0], [1, 1]], 240),
    ],
)
def test_invalid_input(idx, pts, fps):
    with pytest.raises(ValueError):
        fit_speed(idx, pts, fps)
