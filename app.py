"""kicker-speed – Desktop-Oberfläche (OpenCV-Fenster).

Aufruf:
    python app.py <video> [--fps 240] [--ball-mm 35]

Bedienung steht im Fenster (Taste h blendet die Hilfe ein/aus).
"""

from __future__ import annotations

import argparse
import os
import sys

try:
    import cv2
except ImportError as e:  # typisch auf Linux ohne Desktop: libGL fehlt
    sys.exit(
        f"OpenCV konnte nicht geladen werden: {e}\n"
        "Unter Ubuntu/Debian hilft meist:  sudo apt install libgl1 libglib2.0-0"
    )
import numpy as np

from kickerspeed import __version__
from kickerspeed.calibration import (
    DEFAULT_BALL_DIAMETER_M,
    Calibration,
    HomographyCalibration,
    ScaleCalibration,
)
from kickerspeed.speed import fit_speed, max_speed
from kickerspeed.metadata import capture_fps
from kickerspeed.tracking import ManualTracker
from kickerspeed.video import Video

WINDOW = "kicker-speed"
DEFAULT_REAL_FPS = 240.0  # typische Handy-Zeitlupe (z. B. Samsung "Zeitlupe")
MAX_DISPLAY_W, MAX_DISPLAY_H = 1280, 720

MODE_BALL, MODE_TWO_POINTS, MODE_BALL_DIAMETER, MODE_HOMOGRAPHY = 1, 2, 3, 4
MODE_NAMES = {
    MODE_BALL: "Ball anklicken",
    MODE_TWO_POINTS: "Massstab: 2 Punkte mit bekanntem Abstand",
    MODE_BALL_DIAMETER: "Massstab: linken und rechten Ballrand anklicken",
    MODE_HOMOGRAPHY: "Perspektive: 4 Spielfeldecken (oben links, im Uhrzeigersinn)",
}
MODE_CLICKS = {MODE_TWO_POINTS: 2, MODE_BALL_DIAMETER: 2, MODE_HOMOGRAPHY: 4}

HELP = [
    "a / d       Frame -1 / +1",
    "A / D       Frame -10 / +10",
    "Linksklick  Punkt setzen (Ball: springt danach 1 Frame weiter)",
    "Rechtsklick / x  Ballpunkt in diesem Frame loeschen",
    "1           Modus Ball anklicken",
    "2           Massstab aus 2 Punkten (Abstand im Terminal)",
    "3           Massstab aus Balldurchmesser",
    "4           Perspektive aus 4 Spielfeldecken (Masse im Terminal)",
    "f           echte Aufnahme-fps im Terminal eingeben",
    "c           alle Ballpunkte loeschen",
    "h           Hilfe ein/aus      q / Esc  Beenden",
]


def ask_float(prompt: str, default: float | None = None) -> float | None:
    """Zahl im Terminal abfragen (Komma oder Punkt). Leere Eingabe -> default."""
    suffix = f" [{default:g}]" if default is not None else ""
    while True:
        try:
            raw = input(f"{prompt}{suffix}: ").strip().replace(",", ".")
        except EOFError:
            return default
        if not raw:
            return default
        try:
            value = float(raw)
            if value > 0:
                return value
        except ValueError:
            pass
        print("Bitte eine positive Zahl eingeben.")


def choose_video() -> str | None:
    """Dateiauswahl, falls kein Pfad übergeben wurde (z. B. Doppelklick auf die .exe)."""
    print("Bitte Video auswählen (Dateiauswahl-Fenster) ...\n"
          "Tipp: Video direkt auf kicker-speed.exe ziehen, dann entfällt dieser Schritt.",
          flush=True)
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        # Unter Windows geht der Dialog sonst oft hinter dem Konsolenfenster auf.
        root.attributes("-topmost", True)
        root.update()
        path = filedialog.askopenfilename(
            parent=root,
            title="Kicker-Video wählen",
            filetypes=[("Videos", "*.mp4 *.mov *.avi *.mkv *.m4v"), ("Alle Dateien", "*.*")],
        )
        root.destroy()
        return path or None
    except Exception as e:
        print(f"Dateiauswahl nicht möglich ({e}).")
        try:
            return input("Pfad zum Video: ").strip().strip('"') or None
        except EOFError:
            return None


class App:
    def __init__(self, video: Video, real_fps: float, ball_m: float):
        self.video = video
        self.real_fps = real_fps
        self.ball_m = ball_m
        self.index = 0
        self.mode = MODE_BALL
        self.pending: list[tuple[float, float]] = []  # Kalibrier-Klicks
        self.calib: Calibration | None = None
        self.calib_desc = "kein Massstab"
        self.tracker = ManualTracker()
        self.show_help = True
        w, h = video.info.width, video.info.height
        self.scale = min(1.0, MAX_DISPLAY_W / w, MAX_DISPLAY_H / h) if w and h else 1.0

    # ---------- Ergebnis ----------
    def result_lines(self) -> list[str]:
        idx, xy = self.tracker.result.as_arrays()
        if len(idx) < 2:
            return [f"Ballpunkte: {len(idx)} (mind. 2 noetig)"]
        if self.calib is None:
            return [f"Ballpunkte: {len(idx)} - erst Massstab setzen (2, 3 oder 4)"]
        pts = self.calib.to_meters(xy)
        avg = fit_speed(idx, pts, self.real_fps)
        lines = [
            f"Ballpunkte: {avg.n_points}  Strecke {avg.distance_m * 100:.1f} cm"
            f"  in {avg.duration_s * 1000:.1f} ms",
            f"Mittel: {avg.speed_ms:.2f} m/s = {avg.speed_kmh:.1f} km/h"
            f"  (Streuung {avg.rms_residual_m * 1000:.1f} mm)",
        ]
        if len(idx) >= 4:
            mx = max_speed(idx, pts, self.real_fps, window=3)
            lines.append(f"Max (3 Punkte): {mx.speed_ms:.2f} m/s = {mx.speed_kmh:.1f} km/h")
        return lines

    # ---------- Zeichnen ----------
    def render(self) -> np.ndarray:
        img = self.video.frame(self.index)
        if img is None:
            img = np.zeros((self.video.info.height or 480, self.video.info.width or 640, 3), np.uint8)
        img = img.copy()
        s = self.scale
        if s != 1.0:
            img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)

        def p(pt):
            return int(round(pt[0] * s)), int(round(pt[1] * s))

        # Ballspur
        idx, xy = self.tracker.result.as_arrays()
        for a, b in zip(xy[:-1], xy[1:]):
            cv2.line(img, p(a), p(b), (0, 200, 255), 1, cv2.LINE_AA)
        for i, pt in zip(idx, xy):
            here = i == self.index
            cv2.circle(img, p(pt), 7 if here else 4, (0, 0, 255) if here else (0, 200, 255), 2, cv2.LINE_AA)
        for pt in self.pending:
            cv2.drawMarker(img, p(pt), (255, 0, 255), cv2.MARKER_CROSS, 14, 2)

        lines = [
            f"Frame {self.index + 1}/{len(self.video)}   echte fps: {self.real_fps:g}"
            f"   Datei-fps: {self.video.info.file_fps:g}",
            f"Modus {self.mode}: {MODE_NAMES[self.mode]}",
            f"Massstab: {self.calib_desc}",
        ]
        lines += self.result_lines()
        if self.show_help:
            lines += [""] + HELP
        y = 22
        for line in lines:
            for color, thick in (((0, 0, 0), 4), ((255, 255, 255), 1)):
                cv2.putText(img, line, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, thick, cv2.LINE_AA)
            y += 22
        return img

    # ---------- Eingaben ----------
    def goto(self, index: int) -> None:
        self.index = int(np.clip(index, 0, max(len(self.video) - 1, 0)))

    def on_mouse(self, event, x, y, flags, param) -> None:
        pt = (x / self.scale, y / self.scale)
        if event == cv2.EVENT_RBUTTONDOWN and self.mode == MODE_BALL:
            self.tracker.result.remove(self.index)
        elif event == cv2.EVENT_LBUTTONDOWN:
            if self.mode == MODE_BALL:
                self.tracker.click(self.index, *pt)
                self.goto(self.index + 1)
            else:
                self.pending.append(pt)
                if len(self.pending) >= MODE_CLICKS[self.mode]:
                    self.finish_calibration()

    def finish_calibration(self) -> None:
        pts, mode = self.pending, self.mode
        self.pending = []
        self.mode = MODE_BALL
        try:
            if mode == MODE_TWO_POINTS:
                d = ask_float("Abstand der beiden Punkte in cm")
                if d is None:
                    return
                self.calib = ScaleCalibration.from_two_points(pts[0], pts[1], d / 100)
                self.calib_desc = f"2 Punkte, {d:g} cm"
            elif mode == MODE_BALL_DIAMETER:
                dpx = float(np.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]))
                self.calib = ScaleCalibration.from_ball_diameter(dpx, self.ball_m)
                self.calib_desc = f"Ball {self.ball_m * 1000:g} mm = {dpx:.1f} px"
            elif mode == MODE_HOMOGRAPHY:
                w = ask_float("Breite des Rechtecks (oben links -> oben rechts) in cm")
                h = ask_float("Hoehe des Rechtecks (oben rechts -> unten rechts) in cm")
                if w is None or h is None:
                    return
                self.calib = HomographyCalibration.from_rectangle(pts, w / 100, h / 100)
                self.calib_desc = f"Perspektive, {w:g} x {h:g} cm"
            print(f"Massstab gesetzt: {self.calib_desc}")
        except ValueError as e:
            print(f"Kalibrierung fehlgeschlagen: {e}")

    def on_key(self, key: int) -> bool:
        """False -> beenden."""
        ch = chr(key) if 0 <= key < 256 else ""
        if key == 27 or ch == "q":
            return False
        steps = {"a": -1, "d": 1, "A": -10, "D": 10}
        if ch in steps:
            self.goto(self.index + steps[ch])
        elif ch and ch in "1234":
            self.mode = int(ch)
            self.pending = []
        elif ch == "x":
            self.tracker.result.remove(self.index)
        elif ch == "c":
            self.tracker.result.clear()
        elif ch == "f":
            self.real_fps = ask_float("Echte Aufnahme-fps", self.real_fps) or self.real_fps
        elif ch == "h":
            self.show_help = not self.show_help
        return True

    def run(self) -> None:
        try:
            cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
        except cv2.error as e:
            sys.exit(
                f"Fenster konnte nicht geöffnet werden ({e}).\n"
                "Läuft eine grafische Oberfläche? Über SSH z. B. mit 'ssh -X' verbinden. "
                "Mit 'opencv-python-headless' gibt es keine Fenster – dann 'opencv-python' installieren."
            )
        cv2.setMouseCallback(WINDOW, self.on_mouse)
        while True:
            cv2.imshow(WINDOW, self.render())
            key = cv2.waitKey(30)
            if key != -1 and not self.on_key(key & 0xFF):
                break
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
        cv2.destroyAllWindows()
        print("\n".join(["", "Ergebnis:"] + self.result_lines()))


NO_DISPLAY_MSG = """\
Kein Bildschirm gefunden: Das Programm braucht eine grafische Oberfläche für das Videofenster.
Dieser Rechner hat keine Anzeige (DISPLAY/WAYLAND_DISPLAY ist nicht gesetzt), z. B. ein Server per SSH.
  - Am einfachsten: das Programm direkt auf dem PC mit Bildschirm starten (siehe README).
  - Oder per SSH mit X-Weiterleitung verbinden: 'ssh -X benutzer@server'
    (auf dem Server werden dafür xauth, libsm6 und libice6 gebraucht)."""


def display_available() -> bool:
    """Unter Linux nur mit X11/Wayland ein Fenster möglich; Windows/macOS haben immer eins."""
    if not sys.platform.startswith("linux"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Schussgeschwindigkeit beim Tischkicker aus einem Video.")
    ap.add_argument("video", nargs="?", help="Pfad zum Video")
    ap.add_argument("--fps", type=float, help="echte Aufnahme-fps (Standard: aus Metadaten, sonst 240)")
    ap.add_argument("--ball-mm", type=float, default=DEFAULT_BALL_DIAMETER_M * 1000,
                    help="Balldurchmesser in mm (Standard 35)")
    ap.add_argument("--version", action="version", version=f"kicker-speed {__version__}")
    args = ap.parse_args(argv)

    if not display_available():
        print(NO_DISPLAY_MSG, file=sys.stderr)
        return 2

    path = args.video or choose_video()
    if not path:
        print("Kein Video gewählt.")
        return 1
    try:
        video = Video(path)
    except IOError as e:
        print(e)
        return 1
    info = video.info
    print(f"Video: {path}\n  {info.width}x{info.height}, {info.frame_count} Frames, "
          f"Datei-fps {info.file_fps:g}")
    meta_fps = capture_fps(path)
    if meta_fps:
        print(f"  Aufnahme-fps laut Metadaten: {meta_fps:g}")
    else:
        print("  Keine Aufnahme-fps in den Metadaten gefunden.")
    if info.file_fps and abs(info.file_fps - (meta_fps or DEFAULT_REAL_FPS)) > 1:
        print(f"  Hinweis: Datei spielt mit {info.file_fps:g} fps ab (Zeitlupe) - "
              "für die Rechnung zählt die echte Aufnahme-fps.")
    default_fps = meta_fps or DEFAULT_REAL_FPS
    fps = args.fps or ask_float(
        "Echte Aufnahme-fps (Enter = Vorschlag, nicht die Datei-fps)", default_fps
    )
    App(video, fps, args.ball_mm / 1000).run()
    video.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
