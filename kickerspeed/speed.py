"""Geschwindigkeit aus Ballpositionen.

Zeit eines Frames = Frame-Index / echte Aufnahme-fps (nicht die Datei-fps!).
Positionen werden vorher per Kalibrierung in Meter umgerechnet.

- ``fit_speed``: lineare Regression x(t), y(t) über alle Punkte -> mittlere
  Geschwindigkeit, robust gegen Klickungenauigkeit.
- ``max_speed``: größte Geschwindigkeit in einem gleitenden Fenster aus
  ``window`` Punkten (jeweils per Regression), damit einzelne Klickfehler
  keinen Ausreißer erzeugen.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

MS_TO_KMH = 3.6


@dataclass
class SpeedResult:
    speed_ms: float
    n_points: int
    duration_s: float
    distance_m: float
    rms_residual_m: float  # mittlerer Abstand der Punkte zur Ausgleichsgeraden

    @property
    def speed_kmh(self) -> float:
        return self.speed_ms * MS_TO_KMH


def _times(frame_indices, real_fps: float) -> np.ndarray:
    if real_fps <= 0:
        raise ValueError("fps muss positiv sein")
    return np.asarray(frame_indices, dtype=float) / real_fps


def fit_speed(frame_indices, positions_m, real_fps: float) -> SpeedResult:
    """Mittlere Geschwindigkeit per linearer Regression (mind. 2 Punkte)."""
    t = _times(frame_indices, real_fps)
    p = np.asarray(positions_m, dtype=float).reshape(-1, 2)
    if len(t) != len(p):
        raise ValueError("Gleich viele Frames und Positionen nötig")
    if len(t) < 2:
        raise ValueError("Mindestens 2 Punkte nötig")
    if np.ptp(t) == 0:
        raise ValueError("Punkte müssen in verschiedenen Frames liegen")
    A = np.vstack([t, np.ones_like(t)]).T
    coef, *_ = np.linalg.lstsq(A, p, rcond=None)  # coef[0] = (vx, vy)
    v = coef[0]
    residuals = p - A @ coef
    rms = float(np.sqrt(np.mean(np.sum(residuals**2, axis=1))))
    duration = float(np.ptp(t))
    speed = float(np.hypot(*v))
    return SpeedResult(
        speed_ms=speed,
        n_points=len(t),
        duration_s=duration,
        distance_m=speed * duration,
        rms_residual_m=rms,
    )


def max_speed(frame_indices, positions_m, real_fps: float, window: int = 3) -> SpeedResult:
    """Höchste Geschwindigkeit über gleitende Fenster von ``window`` Punkten."""
    idx = np.asarray(frame_indices)
    p = np.asarray(positions_m, dtype=float).reshape(-1, 2)
    order = np.argsort(idx)
    idx, p = idx[order], p[order]
    window = max(2, int(window))
    if len(idx) <= window:
        return fit_speed(idx, p, real_fps)
    best = None
    for i in range(len(idx) - window + 1):
        r = fit_speed(idx[i : i + window], p[i : i + window], real_fps)
        if best is None or r.speed_ms > best.speed_ms:
            best = r
    return best


def segment_speeds(frame_indices, positions_m, real_fps: float) -> np.ndarray:
    """Geschwindigkeit (m/s) zwischen je zwei aufeinanderfolgenden Punkten."""
    t = _times(frame_indices, real_fps)
    p = np.asarray(positions_m, dtype=float).reshape(-1, 2)
    order = np.argsort(t)
    t, p = t[order], p[order]
    return np.hypot(*np.diff(p, axis=0).T) / np.diff(t)
