"""kicker-speed – Desktop-Oberfläche (OpenCV-Fenster).

Aufruf:
    python app.py <video> [--fps 240] [--ball-mm 35]

Bedienung steht im Fenster (Taste h blendet die Hilfe ein/aus).
Zahlen (Abstände, fps) werden direkt im Fenster eingetippt.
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
TRACKBAR = "Frame"
DEFAULT_REAL_FPS = 240.0  # typische Handy-Zeitlupe (z. B. Samsung "Zeitlupe")
MAX_RENDER_W, MAX_RENDER_H = 1600, 1400  # Auflösung, in der gezeichnet wird
MAX_WINDOW_W, MAX_WINDOW_H = 1200, 800  # Startgröße des Fensters (danach frei änderbar)
LOUPE_ZOOM = 3  # Vergrößerung der Lupe gegenüber der Anzeige

MODE_BALL, MODE_TWO_POINTS, MODE_BALL_DIAMETER, MODE_HOMOGRAPHY = 1, 2, 3, 4
MODE_NAMES = {
    MODE_BALL: "Ball anklicken",
    MODE_TWO_POINTS: "Massstab: 2 Punkte mit bekanntem Abstand",
    MODE_BALL_DIAMETER: "Massstab: Balldurchmesser",
    MODE_HOMOGRAPHY: "Perspektive: Rechteck mit 4 Ecken",
}
MODE_CLICKS = {MODE_TWO_POINTS: 2, MODE_BALL_DIAMETER: 2, MODE_HOMOGRAPHY: 4}
MODE_STEPS = {
    MODE_TWO_POINTS: ["ersten Punkt klicken", "zweiten Punkt klicken"],
    MODE_BALL_DIAMETER: ["LINKEN Ballrand klicken", "RECHTEN Ballrand klicken"],
    MODE_HOMOGRAPHY: ["Ecke OBEN LINKS klicken", "Ecke OBEN RECHTS klicken",
                      "Ecke UNTEN RECHTS klicken", "Ecke UNTEN LINKS klicken"],
}

HELP = [
    "Pfeil links/rechts, Mausrad, a/d   Frame -1 / +1",
    "Pfeil runter/hoch, Bild auf/ab     Frame -10 / +10",
    "Regler (Frame)                     schnell spulen",
    "Leertaste                          Abspielen / Pause",
    "Linksklick       Punkt setzen (Ball: danach 1 Frame weiter)",
    "Rechtsklick / x  Ballpunkt in diesem Frame loeschen",
    "z / Ruecktaste   letzten Klick rueckgaengig",
    "1 Ball   2 Strecke   3 Balldurchmesser   4 Rechteck (schraeg)",
    "f fps aendern   c Ballpunkte loeschen   Esc abbrechen",
    "h Hilfe ein/aus   q Beenden",
]

# Sondertasten aus cv2.waitKeyEx (Windows / Linux)
KEYS_LEFT = {2424832, 65361}
KEYS_RIGHT = {2555904, 65363}
KEYS_UP = {2490368, 65362}
KEYS_DOWN = {2621440, 65364}
KEYS_PAGE_UP = {2162688, 65365}
KEYS_PAGE_DOWN = {2228224, 65366}
KEYS_ENTER = {13, 10, 65293, 65421}
KEYS_BACKSPACE = {8, 127, 65288}
KEY_ESC = 27
NUMPAD = {65456 + i: str(i) for i in range(10)} | {65454: ".", 65452: ","}

GREEN, YELLOW, ORANGE, RED, MAGENTA, WHITE = (
    (80, 220, 80), (0, 230, 255), (0, 200, 255), (0, 0, 255), (255, 0, 255), (255, 255, 255))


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


class NumberPrompt:
    """Zahleneingabe direkt im Videofenster (statt im Terminal)."""

    def __init__(self, text: str, on_done, default: float | None = None):
        self.text = text
        self.on_done = on_done  # wird mit der Zahl aufgerufen
        self.default = default
        self.buffer = ""
        self.error = ""

    def key(self, key: int) -> bool | None:
        """True = fertig, False = abgebrochen, None = weiter tippen."""
        ch = NUMPAD.get(key) or (chr(key) if 32 <= key < 127 else "")
        if key in KEYS_ENTER:
            raw = self.buffer.replace(",", ".")
            if not raw and self.default is not None:
                self.on_done(self.default)
                return True
            try:
                value = float(raw)
            except ValueError:
                value = 0.0
            if value > 0:
                self.on_done(value)
                return True
            self.error = "bitte positive Zahl"
        elif key == KEY_ESC:
            return False
        elif key in KEYS_BACKSPACE:
            self.buffer = self.buffer[:-1]
        elif ch and (ch.isdigit() or ch in ",.") and len(self.buffer) < 10:
            self.buffer += ch
            self.error = ""
        return None

    def line(self) -> str:
        shown = self.buffer or (f"{self.default:g}" if self.default is not None else "")
        err = f"  ({self.error})" if self.error else ""
        return f"{self.text}: {shown}_   Enter = OK, Esc = Abbruch{err}"


class App:
    def __init__(self, video: Video, real_fps: float, ball_m: float):
        self.video = video
        self.real_fps = real_fps
        self.ball_m = ball_m
        self.index = 0
        self.mode = MODE_BALL
        self.pending: list[tuple[float, float]] = []  # Kalibrier-Klicks
        self.calib: Calibration | None = None
        self.calib_desc = "keiner"
        self.calib_pts: list[tuple[float, float]] = []  # zum Einzeichnen
        self.tracker = ManualTracker()
        self.history: list[int] = []  # Frames der Ballklicks, für Rückgängig
        self.prompt: NumberPrompt | None = None
        self.prompt_pts: list[tuple[float, float]] = []  # Klicks, zu denen gerade eine Zahl fehlt
        self.message = ""  # kurze Rückmeldung, z. B. "Massstab gesetzt"
        self.show_help = True
        self.playing = False
        self.mouse: tuple[float, float] | None = None  # in Video-Pixeln
        self.window_open = False
        w, h = video.info.width or 640, video.info.height or 480
        self.scale = min(1.0, MAX_RENDER_W / w, MAX_RENDER_H / h)
        self.window_size = self._fit(w * self.scale, h * self.scale, MAX_WINDOW_W, MAX_WINDOW_H)
        self._frame_cache: tuple[int, np.ndarray] | None = None

    @staticmethod
    def _fit(w: float, h: float, max_w: int, max_h: int) -> tuple[int, int]:
        f = min(1.0, max_w / w, max_h / h)
        return int(w * f), int(h * f)

    # ---------- Ergebnis ----------
    def speed_lines(self) -> list[str]:
        idx, xy = self.tracker.result.as_arrays()
        if len(idx) < 2 or self.calib is None:
            return []
        pts = self.calib.to_meters(xy)
        avg = fit_speed(idx, pts, self.real_fps)
        lines = [
            f"Mittel: {avg.speed_kmh:.1f} km/h = {avg.speed_ms:.2f} m/s"
            f"   (Streuung {avg.rms_residual_m * 1000:.1f} mm)",
            f"{avg.n_points} Punkte, {avg.distance_m * 100:.1f} cm in {avg.duration_s * 1000:.1f} ms",
        ]
        if len(idx) >= 4:
            mx = max_speed(idx, pts, self.real_fps, window=3)
            lines.insert(1, f"Max (3 Punkte): {mx.speed_kmh:.1f} km/h = {mx.speed_ms:.2f} m/s")
        return lines

    def result_lines(self) -> list[str]:
        """Für die Ausgabe im Terminal beim Beenden."""
        n = len(self.tracker.result)
        if n < 2:
            return [f"Ballpunkte: {n} (mind. 2 noetig)"]
        if self.calib is None:
            return [f"Ballpunkte: {n} - kein Massstab gesetzt"]
        return [f"Massstab: {self.calib_desc}, fps: {self.real_fps:g}"] + self.speed_lines()

    def next_step(self) -> str:
        """Was der Nutzer als Nächstes tun soll (gelbe Zeile)."""
        if self.prompt:
            return self.prompt.line()
        if self.mode in MODE_STEPS:
            steps = MODE_STEPS[self.mode]
            k = len(self.pending)
            return f"{MODE_NAMES[self.mode]} - {steps[k]} ({k + 1}/{len(steps)})   Esc = Abbruch"
        n = len(self.tracker.result)
        if self.calib is None:
            return "Zuerst Massstab: 3 = Ball messen, 2 = bekannte Strecke, 4 = Rechteck (bei schraeger Kamera)"
        if n == 0:
            return "Zum Abschuss spulen (Pfeiltasten, Mausrad, Regler), dann Ballmitte anklicken"
        if n < 5:
            return f"Weiter Ballmitte anklicken ({n} Punkte, besser 5-15)"
        return "Fertig? q = Beenden (Ergebnis steht auch im Terminal)"

    # ---------- Zeichnen ----------
    def _display_frame(self) -> np.ndarray:
        if self._frame_cache and self._frame_cache[0] == self.index:
            return self._frame_cache[1]
        img = self.video.frame(self.index)
        if img is None:
            img = np.zeros((self.video.info.height or 480, self.video.info.width or 640, 3), np.uint8)
        if self.scale != 1.0:
            img = cv2.resize(img, None, fx=self.scale, fy=self.scale, interpolation=cv2.INTER_AREA)
        self._frame_cache = (self.index, img)
        return img

    def render(self) -> np.ndarray:
        img = self._display_frame().copy()
        s = self.scale
        H, W = img.shape[:2]
        # Schrift so groß, dass sie im (verkleinerten) Fenster lesbar bleibt
        win_factor = W / self.window_size[0]
        fs = max(0.45, min(1.2, 0.6 * win_factor))
        lh = int(26 * fs / 0.6)
        thick = max(1, int(round(fs * 1.6)))

        def p(pt):
            return int(round(pt[0] * s)), int(round(pt[1] * s))

        r = max(4, int(5 * win_factor))
        # Maßstab einzeichnen
        if len(self.calib_pts) >= 2:
            pts = [p(q) for q in self.calib_pts]
            closed = len(pts) == 4
            cv2.polylines(img, [np.array(pts, np.int32)], closed, GREEN, thick, cv2.LINE_AA)
        # Ballspur
        idx, xy = self.tracker.result.as_arrays()
        for a, b in zip(xy[:-1], xy[1:]):
            cv2.line(img, p(a), p(b), ORANGE, thick, cv2.LINE_AA)
        for i, pt in zip(idx, xy):
            here = i == self.index
            cv2.circle(img, p(pt), int(r * 1.6) if here else r, RED if here else ORANGE, thick + 1, cv2.LINE_AA)
        for pt in self.pending + (self.prompt_pts if self.prompt else []):
            cv2.drawMarker(img, p(pt), MAGENTA, cv2.MARKER_CROSS, 4 * r, thick + 1)
        if self.pending and self.mouse and self.mode in (MODE_TWO_POINTS, MODE_BALL_DIAMETER):
            cv2.line(img, p(self.pending[-1]), p(self.mouse), MAGENTA, thick, cv2.LINE_AA)

        # Textfeld oben
        status = (f"Frame {self.index + 1}/{len(self.video)}{'  >' if self.playing else ''}"
                  f"   {self.real_fps:g} fps   Massstab: {self.calib_desc}")
        lines: list[tuple[str, tuple]] = [(status, WHITE), (self.next_step(), YELLOW)]
        if self.message:
            lines.append((self.message, GREEN))
        lines += [(t, GREEN) for t in self.speed_lines()]
        if self.show_help:
            lines += [("", WHITE)] + [(t, WHITE) for t in HELP]
        else:
            lines.append(("h = Hilfe", (200, 200, 200)))
        self._text_panel(img, lines, fs, lh, thick)

        self._loupe(img, win_factor, thick)
        return img

    @staticmethod
    def _text_panel(img, lines, fs, lh, thick) -> None:
        font = cv2.FONT_HERSHEY_SIMPLEX
        H, W = img.shape[:2]
        lines = [(part, color) for text, color in lines
                 for part in App._wrap(text, W - 20, fs, thick)]
        width = max(cv2.getTextSize(t, font, fs, thick)[0][0] for t, _ in lines) + 20
        height = lh * len(lines) + lh // 2
        x2, y2 = min(W, width), min(H, height)
        roi = img[0:y2, 0:x2]
        roi[:] = (roi * 0.35).astype(np.uint8)  # abgedunkelter Hintergrund
        y = lh
        for text, color in lines:
            if text:
                cv2.putText(img, text, (10, y), font, fs, color, thick, cv2.LINE_AA)
            y += lh

    @staticmethod
    def _wrap(text: str, max_w: int, fs: float, thick: int) -> list[str]:
        """Zeile an Wortgrenzen umbrechen, damit sie ins Bild passt."""
        font = cv2.FONT_HERSHEY_SIMPLEX
        if not text or cv2.getTextSize(text, font, fs, thick)[0][0] <= max_w:
            return [text]
        out, cur = [], ""
        for word in text.split(" "):
            cand = f"{cur} {word}" if cur else word
            if cur and cv2.getTextSize(cand, font, fs, thick)[0][0] > max_w:
                out.append(cur)
                cur = "   " + word
            else:
                cur = cand
        out.append(cur)
        return out

    def _loupe(self, img, win_factor, thick) -> None:
        """Vergrößerter Ausschnitt um den Mauszeiger, für genaues Klicken."""
        if self.mouse is None or self.prompt:
            return
        src = self.video.frame(self.index)
        if src is None:
            return
        H, W = img.shape[:2]
        size = int(min(W, H) * 0.32)
        # Lupe zeigt LOUPE_ZOOM-mal größer als das Video im Fenster erscheint
        zoom = LOUPE_ZOOM * self.scale  # Video-Pixel -> Bild-Pixel der Lupe
        half = max(4, int(size / zoom / 2))
        mx = int(np.clip(round(self.mouse[0]), 0, src.shape[1] - 1))
        my = int(np.clip(round(self.mouse[1]), 0, src.shape[0] - 1))
        pad = cv2.copyMakeBorder(src, half, half, half, half, cv2.BORDER_CONSTANT, value=(0, 0, 0))
        crop = pad[my:my + 2 * half + 1, mx:mx + 2 * half + 1]
        if crop.size == 0:
            return
        crop = cv2.resize(crop, (size, size), interpolation=cv2.INTER_LINEAR)
        c = size // 2
        cv2.line(crop, (c - size // 8, c), (c + size // 8, c), RED, 1)
        cv2.line(crop, (c, c - size // 8), (c, c + size // 8), RED, 1)
        cv2.rectangle(crop, (0, 0), (size - 1, size - 1), WHITE, thick)
        # unten rechts, oder links, wenn die Maus dort ist
        mx_disp, my_disp = self.mouse[0] * self.scale, self.mouse[1] * self.scale
        x0 = W - size - 10
        if mx_disp > W - size - 30 and my_disp > H - size - 30:
            x0 = 10
        y0 = H - size - 10
        if x0 >= 0 and y0 >= 0:
            img[y0:y0 + size, x0:x0 + size] = crop

    # ---------- Eingaben ----------
    def goto(self, index: int) -> None:
        self.index = int(np.clip(index, 0, max(len(self.video) - 1, 0)))
        if self.window_open and cv2.getTrackbarPos(TRACKBAR, WINDOW) != self.index:
            cv2.setTrackbarPos(TRACKBAR, WINDOW, self.index)

    def on_trackbar(self, pos: int) -> None:
        if pos != self.index:
            self.playing = False
            self.goto(pos)

    def on_mouse(self, event, x, y, flags, param) -> None:
        pt = (x / self.scale, y / self.scale)
        if event == cv2.EVENT_MOUSEMOVE:
            self.mouse = pt
        elif event == cv2.EVENT_MOUSEWHEEL:
            # Richtung steht in den oberen 16 Bit von flags (getMouseWheelDelta fehlt in Python)
            self.goto(self.index + (1 if (flags >> 16) < 0 else -1))
        elif self.prompt:
            return  # erst Zahl eingeben
        elif event == cv2.EVENT_RBUTTONDOWN and self.mode == MODE_BALL:
            self.tracker.result.remove(self.index)
        elif event == cv2.EVENT_LBUTTONDOWN:
            self.mouse = pt
            self.playing = False
            self.show_help = False
            self.message = ""
            if self.mode == MODE_BALL:
                self.tracker.click(self.index, *pt)
                self.history.append(self.index)
                self.goto(self.index + 1)
            else:
                self.pending.append(pt)
                if len(self.pending) >= MODE_CLICKS[self.mode]:
                    self.finish_calibration()

    def _set_calibration(self, calib: Calibration, desc: str, pts) -> None:
        self.calib, self.calib_desc, self.calib_pts = calib, desc, list(pts)
        self.message = f"Massstab gesetzt: {desc}"
        print(self.message)

    def _ask(self, text: str, on_done, default: float | None = None) -> None:
        def done(value: float) -> None:
            try:
                on_done(value)
            except ValueError as e:
                self.message = f"Kalibrierung fehlgeschlagen: {e}"
        self.prompt = NumberPrompt(text, done, default)

    def finish_calibration(self) -> None:
        pts, mode = list(self.pending), self.mode
        self.pending = []
        self.prompt_pts = pts
        self.mode = MODE_BALL
        if mode == MODE_TWO_POINTS:
            self._ask("Abstand der beiden Punkte in cm", lambda d: self._set_calibration(
                ScaleCalibration.from_two_points(pts[0], pts[1], d / 100), f"2 Punkte, {d:g} cm", pts))
        elif mode == MODE_BALL_DIAMETER:
            dpx = float(np.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]))
            try:
                self._set_calibration(ScaleCalibration.from_ball_diameter(dpx, self.ball_m),
                                      f"Ball {self.ball_m * 1000:g} mm = {dpx:.0f} px", pts)
            except ValueError as e:
                self.message = f"Kalibrierung fehlgeschlagen: {e}"
        elif mode == MODE_HOMOGRAPHY:
            def got_width(w: float) -> None:
                self._ask("Hoehe des Rechtecks (oben rechts -> unten rechts) in cm",
                          lambda h: self._set_calibration(
                              HomographyCalibration.from_rectangle(pts, w / 100, h / 100),
                              f"Rechteck {w:g} x {h:g} cm", pts))
            self._ask("Breite des Rechtecks (oben links -> oben rechts) in cm", got_width)

    def undo(self) -> None:
        if self.pending:
            self.pending.pop()
            return
        while self.history:
            frame = self.history.pop()
            if frame in self.tracker.result.positions:
                self.tracker.result.remove(frame)
                self.goto(frame)
                return

    def on_key(self, key: int) -> bool:
        """Taste aus cv2.waitKeyEx verarbeiten. False -> beenden."""
        if self.prompt:
            prompt = self.prompt
            if prompt.key(key) is not None and self.prompt is prompt:
                self.prompt = None  # fertig/abgebrochen (on_done kann neuen Prompt setzen)
            return True
        if key in KEYS_LEFT:
            self.goto(self.index - 1)
            return True
        if key in KEYS_RIGHT:
            self.goto(self.index + 1)
            return True
        if key in KEYS_UP | KEYS_PAGE_DOWN:
            self.goto(self.index + 10)
            return True
        if key in KEYS_DOWN | KEYS_PAGE_UP:
            self.goto(self.index - 10)
            return True
        if key == KEY_ESC:
            self.pending = []
            self.mode = MODE_BALL
            self.playing = False
            return True
        if key in KEYS_BACKSPACE:
            self.undo()
            return True
        ch = chr(key) if 0 <= key < 256 else ""
        if ch == "q":
            return False
        steps = {"a": -1, "d": 1, "A": -10, "D": 10}
        if ch in steps:
            self.goto(self.index + steps[ch])
        elif ch == " ":
            self.playing = not self.playing
        elif ch and ch in "1234":
            self.mode = int(ch)
            self.pending = []
            self.show_help = False
            self.message = ""
        elif ch == "x":
            self.tracker.result.remove(self.index)
        elif ch == "z":
            self.undo()
        elif ch == "c":
            self.tracker.result.clear()
            self.history.clear()
        elif ch == "f":
            def set_fps(v: float) -> None:
                self.real_fps = v
                self.message = f"Aufnahme-fps: {v:g}"
            self._ask("Echte Aufnahme-fps (nicht die Datei-fps)", set_fps, self.real_fps)
        elif ch == "h":
            self.show_help = not self.show_help
        return True

    def tick(self) -> None:
        """Ein Schritt beim Abspielen."""
        if self.playing:
            if self.index >= len(self.video) - 1:
                self.playing = False
            else:
                self.goto(self.index + 1)

    def run(self) -> None:
        try:
            cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO | cv2.WINDOW_GUI_NORMAL)
        except cv2.error as e:
            sys.exit(
                f"Fenster konnte nicht geöffnet werden ({e}).\n"
                "Läuft eine grafische Oberfläche? Über SSH z. B. mit 'ssh -X' verbinden. "
                "Mit 'opencv-python-headless' gibt es keine Fenster – dann 'opencv-python' installieren."
            )
        cv2.resizeWindow(WINDOW, *self.window_size)
        cv2.setMouseCallback(WINDOW, self.on_mouse)
        if len(self.video) > 1:
            cv2.createTrackbar(TRACKBAR, WINDOW, 0, len(self.video) - 1, self.on_trackbar)
        self.window_open = True
        while True:
            cv2.imshow(WINDOW, self.render())
            key = cv2.waitKeyEx(15 if self.playing else 30)
            if key != -1 and not self.on_key(key):
                break
            self.tick()
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
        self.window_open = False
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
    if args.fps:
        fps = args.fps
        print(f"  Aufnahme-fps: {fps:g} (--fps)")
    else:
        fps = meta_fps or DEFAULT_REAL_FPS
        print(f"  Aufnahme-fps: {fps:g} ({'Metadaten' if meta_fps else 'Standard'})"
              " - im Fenster mit Taste f änderbar")
    App(video, fps, args.ball_mm / 1000).run()
    video.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
