"""Video öffnen und Frames lesen (OpenCV).

Wichtig bei Zeitlupe: Die in der Datei gespeicherte fps-Angabe (oft 30) ist
NICHT die echte Aufnahmerate (z. B. 240). Für die Geschwindigkeit zählt nur die
echte Aufnahme-fps, die der Nutzer angeben muss.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class VideoInfo:
    path: str
    frame_count: int
    file_fps: float
    width: int
    height: int

    @property
    def duration_s(self) -> float:
        """Abspieldauer laut Datei (nicht die echte Ereignisdauer bei Zeitlupe)."""
        return self.frame_count / self.file_fps if self.file_fps > 0 else 0.0


class Video:
    """Kleiner Wrapper um ``cv2.VideoCapture`` mit wahlfreiem Frame-Zugriff."""

    def __init__(self, path: str):
        self.path = path
        self._cap = cv2.VideoCapture(path)
        if not self._cap.isOpened():
            raise IOError(f"Video konnte nicht geöffnet werden: {path}")
        self.info = VideoInfo(
            path=path,
            frame_count=int(self._cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            file_fps=float(self._cap.get(cv2.CAP_PROP_FPS)),
            width=int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            height=int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        )
        self._cache: dict[int, np.ndarray] = {}
        self._next_index = 0  # Position des Decoders

    def __len__(self) -> int:
        return self.info.frame_count

    def frame(self, index: int) -> np.ndarray | None:
        """Frame ``index`` (0-basiert) als BGR-Bild, oder None, falls nicht lesbar."""
        if index in self._cache:
            return self._cache[index]
        if index != self._next_index:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, img = self._cap.read()
        self._next_index = index + 1
        if not ok:
            return None
        if len(self._cache) > 400:  # einfacher Speicherschutz
            self._cache.clear()
        self._cache[index] = img
        return img

    def frames(self):
        """Alle Frames nacheinander als (index, bild)."""
        for i in range(self.info.frame_count):
            img = self.frame(i)
            if img is None:
                break
            yield i, img

    def close(self) -> None:
        self._cap.release()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def probe(path: str) -> VideoInfo:
    """Nur die Metadaten eines Videos lesen."""
    with Video(path) as v:
        return v.info

