"""Ballpositionen über die Frames.

Zuerst manuell (Nutzer klickt den Ball in einzelnen Frames an). Automatische
Verfahren (Hintergrundsubtraktion, Farbe, Hough-Kreise) können später als
weitere ``Tracker``-Klasse eingesteckt werden: Sie müssen nur ``track(frames)``
implementieren und ein ``Track`` zurückgeben.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Protocol

import numpy as np


@dataclass
class Track:
    """Ballpositionen in Pixeln, je Frame-Index höchstens eine."""

    positions: dict[int, tuple[float, float]] = field(default_factory=dict)

    def set(self, frame_index: int, x: float, y: float) -> None:
        self.positions[int(frame_index)] = (float(x), float(y))

    def remove(self, frame_index: int) -> None:
        self.positions.pop(int(frame_index), None)

    def clear(self) -> None:
        self.positions.clear()

    def __len__(self) -> int:
        return len(self.positions)

    def as_arrays(self) -> tuple[np.ndarray, np.ndarray]:
        """(frame_indices, xy) sortiert nach Frame; xy hat Form (n, 2)."""
        if not self.positions:
            return np.empty(0, dtype=int), np.empty((0, 2))
        idx = np.array(sorted(self.positions), dtype=int)
        xy = np.array([self.positions[i] for i in idx], dtype=float)
        return idx, xy


class Tracker(Protocol):
    """Schnittstelle für automatische Tracker."""

    def track(self, frames: Iterable[tuple[int, np.ndarray]]) -> Track: ...


class ManualTracker:
    """Positionen kommen von Mausklicks; die Oberfläche ruft ``click`` auf."""

    def __init__(self) -> None:
        self.result = Track()

    def click(self, frame_index: int, x: float, y: float) -> None:
        self.result.set(frame_index, x, y)

    def track(self, frames: Iterable[tuple[int, np.ndarray]] = ()) -> Track:
        return self.result
