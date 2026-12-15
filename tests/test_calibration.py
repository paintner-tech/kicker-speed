import numpy as np
import pytest

from kickerspeed.calibration import (
    HomographyCalibration,
    ScaleCalibration,
    compute_homography,
)


def test_two_points():
    c = ScaleCalibration.from_two_points((100, 100), (400, 500), 1.0)  # 500 px
    assert c.meters_per_pixel == pytest.approx(0.002)
    assert np.allclose(c.to_meters([[500, 250]]), [[1.0, 0.5]])


def test_ball_diameter_default_35mm():
    c = ScaleCalibration.from_ball_diameter(70)
    assert c.meters_per_pixel == pytest.approx(0.0005)


@pytest.mark.parametrize("args", [((0, 0), (0, 0), 1.0), ((0, 0), (1, 0), 0.0)])
def test_two_points_invalid(args):
    with pytest.raises(ValueError):
        ScaleCalibration.from_two_points(*args)


def test_ball_diameter_invalid():
    with pytest.raises(ValueError):
        ScaleCalibration.from_ball_diameter(0)


def _project(H, pts):
    pts = np.asarray(pts, float)
    h = np.hstack([pts, np.ones((len(pts), 1))]) @ H.T
    return h[:, :2] / h[:, 2:3]


def test_homography_recovers_table_coordinates():
    # Bekannte Perspektive Tisch(m) -> Bild(px), dann umkehren lassen
    H_true = np.array([[800.0, 120.0, 200.0], [-30.0, 700.0, 150.0], [0.05, 0.4, 1.0]])
    w, h = 1.2, 0.68
    table = np.array([(0, 0), (w, 0), (w, h), (0, h)])
    image = _project(H_true, table)
    c = HomographyCalibration.from_rectangle(image, w, h)

    test_table = np.array([[0.3, 0.2], [1.0, 0.5], [0.6, 0.34]])
    test_image = _project(H_true, test_table)
    assert np.allclose(c.to_meters(test_image), test_table, atol=1e-9)


def test_homography_identity_like():
    src = [(0, 0), (1, 0), (1, 1), (0, 1)]
    dst = [(0, 0), (2, 0), (2, 2), (0, 2)]
    H = compute_homography(src, dst)
    assert np.allclose(_project(H, [(0.5, 0.25)]), [(1.0, 0.5)])


def test_homography_degenerate():
    with pytest.raises(ValueError):
        compute_homography([(0, 0), (1, 1), (2, 2), (3, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def test_homography_too_few_points():
    with pytest.raises(ValueError):
        compute_homography([(0, 0), (1, 0), (1, 1)], [(0, 0), (1, 0), (1, 1)])
