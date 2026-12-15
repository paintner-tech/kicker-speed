"""Maßstab Pixel -> Meter.

Drei Wege:
1. Zwei Punkte mit bekanntem Abstand (z. B. Tormaße, Linealmarken).
2. Balldurchmesser in Pixeln (Standard-Kickerball ca. 35 mm).
3. Perspektivkorrektur per Homographie aus 4 Tischpunkten mit bekannten
   Tischkoordinaten (in Metern). Dann werden Bildpunkte direkt in
   Tischkoordinaten umgerechnet.

Reines numpy, kein OpenCV, damit es auch im Browser (Pyodide) läuft.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np

DEFAULT_BALL_DIAMETER_M = 0.035

Point = tuple[float, float]


class Calibration:
    """Basisklasse: rechnet Bildpunkte (Pixel) in Meter-Koordinaten um."""

    def to_meters(self, points: np.ndarray) -> np.ndarray:
        raise NotImplementedError


@dataclass
class ScaleCalibration(Calibration):
    """Einfacher, überall gleicher Maßstab (Kamera senkrecht über dem Tisch)."""

    meters_per_pixel: float

    def to_meters(self, points: np.ndarray) -> np.ndarray:
        return np.asarray(points, dtype=float) * self.meters_per_pixel

    @classmethod
    def from_two_points(cls, p1: Point, p2: Point, distance_m: float) -> "ScaleCalibration":
        if distance_m <= 0:
            raise ValueError("Abstand muss positiv sein")
        px = float(np.hypot(p2[0] - p1[0], p2[1] - p1[1]))
        if px == 0:
            raise ValueError("Die beiden Punkte sind identisch")
        return cls(distance_m / px)

    @classmethod
    def from_ball_diameter(
        cls, diameter_px: float, diameter_m: float = DEFAULT_BALL_DIAMETER_M
    ) -> "ScaleCalibration":
        if diameter_px <= 0 or diameter_m <= 0:
            raise ValueError("Durchmesser muss positiv sein")
        return cls(diameter_m / diameter_px)


def compute_homography(src: Sequence[Point], dst: Sequence[Point]) -> np.ndarray:
    """3x3-Homographie H mit dst ~ H @ src aus genau 4 (oder mehr) Punktpaaren (DLT)."""
    src = np.asarray(src, dtype=float)
    dst = np.asarray(dst, dtype=float)
    if src.shape != dst.shape or src.shape[0] < 4 or src.shape[1] != 2:
        raise ValueError("Mindestens 4 Punktpaare (x, y) nötig")
    rows = []
    for (x, y), (u, v) in zip(src, dst):
        rows.append([-x, -y, -1, 0, 0, 0, u * x, u * y, u])
        rows.append([0, 0, 0, -x, -y, -1, v * x, v * y, v])
    _, s, vt = np.linalg.svd(np.asarray(rows))
    if s[-2] < 1e-12 * s[0]:
        raise ValueError("Punkte sind entartet (z. B. drei auf einer Linie)")
    h = vt[-1].reshape(3, 3)
    return h / h[2, 2]


@dataclass
class HomographyCalibration(Calibration):
    """Perspektivkorrektur: Bildpunkte -> Tischkoordinaten in Metern."""

    H: np.ndarray

    @classmethod
    def from_points(
        cls, image_points: Sequence[Point], table_points_m: Sequence[Point]
    ) -> "HomographyCalibration":
        return cls(compute_homography(image_points, table_points_m))

    @classmethod
    def from_rectangle(
        cls, image_corners: Sequence[Point], width_m: float, height_m: float
    ) -> "HomographyCalibration":
        """4 Ecken eines Rechtecks (z. B. Spielfeld) im Uhrzeigersinn ab oben links."""
        table = [(0.0, 0.0), (width_m, 0.0), (width_m, height_m), (0.0, height_m)]
        return cls.from_points(image_corners, table)

    def to_meters(self, points: np.ndarray) -> np.ndarray:
        pts = np.atleast_2d(np.asarray(points, dtype=float))
        homog = np.hstack([pts, np.ones((len(pts), 1))]) @ self.H.T
        return homog[:, :2] / homog[:, 2:3]
