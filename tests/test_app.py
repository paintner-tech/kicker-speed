"""Bedienung der Oberfläche ohne Fenster: Klicks und Tasten werden direkt an App geschickt."""
import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
import app  # noqa: E402
from app import App  # noqa: E402

ENTER, ESC, BACKSPACE = 13, 27, 8
LEFT_WIN, RIGHT_LINUX = 2424832, 65363


class FakeVideo:
    """Ball (35 px = 35 mm) fliegt mit 34,72 px pro Frame = 30 km/h bei 240 fps."""

    def __init__(self, w=1400, h=500, n=40):
        self.info = type("Info", (), {"width": w, "height": h, "file_fps": 30.0})()
        self.n = n

    def __len__(self):
        return self.n

    def frame(self, i):
        img = np.full((self.info.height, self.info.width, 3), (40, 120, 40), np.uint8)
        cv2.circle(img, (int(50 + i * 34.72), self.info.height // 2), 17, (255, 255, 255), -1)
        return img


def click(a, x, y):
    s = a.scale
    a.on_mouse(cv2.EVENT_LBUTTONDOWN, int(round(x * s)), int(round(y * s)), 0, None)


def type_keys(a, text):
    for ch in text:
        a.on_key(ord(ch))


def ball_clicks(a, frames, y=250):
    for f in frames:
        a.goto(f)
        click(a, 50 + f * 34.72, y)


def test_ball_diameter_and_speed():
    a = App(FakeVideo(), 240, 0.035)
    a.on_key(ord("3"))
    click(a, 33, 250)
    click(a, 68, 250)
    assert a.calib is not None and a.prompt is None
    ball_clicks(a, range(5, 15))
    assert a.index == 15  # springt nach jedem Klick weiter
    assert "30.0 km/h" in a.speed_lines()[0]


def test_two_points_number_typed_in_window():
    a = App(FakeVideo(), 240, 0.035)
    a.on_key(ord("2"))
    click(a, 100, 400)
    click(a, 1100, 400)
    assert a.prompt is not None
    type_keys(a, "19")
    a.on_key(BACKSPACE)
    type_keys(a, "00,0")
    a.on_key(ENTER)
    assert a.prompt is None and a.calib_desc == "2 Punkte, 100 cm"
    ball_clicks(a, range(0, 20, 2))
    assert "30.0 km/h" in a.speed_lines()[0]


def test_homography_two_prompts_and_escape():
    a = App(FakeVideo(), 240, 0.035)
    a.on_key(ord("4"))
    for pt in [(100, 100), (1100, 100), (1100, 400), (100, 400)]:
        click(a, *pt)
    type_keys(a, "100")
    a.on_key(ENTER)
    assert a.prompt is not None and "Hoehe" in a.prompt.text
    type_keys(a, "30")
    a.on_key(ENTER)
    assert a.prompt is None and a.calib_desc == "Rechteck 100 x 30 cm"

    a.on_key(ord("4"))
    click(a, 1, 1)
    a.on_key(ESC)
    assert a.pending == [] and a.mode == app.MODE_BALL


def test_invalid_number_keeps_prompt():
    a = App(FakeVideo(), 240, 0.035)
    a.on_key(ord("f"))
    a.on_key(ord("0"))
    a.on_key(ENTER)
    assert a.prompt is not None and a.prompt.error
    a.on_key(BACKSPACE)
    a.on_key(ENTER)  # leer -> Vorschlag (bisherige fps)
    assert a.prompt is None and a.real_fps == 240


def test_fps_change_in_window():
    a = App(FakeVideo(), 240, 0.035)
    type_keys(a, "f120")
    a.on_key(ENTER)
    assert a.real_fps == 120


def test_navigation_and_undo():
    a = App(FakeVideo(), 240, 0.035)
    a.on_key(RIGHT_LINUX)
    a.on_key(RIGHT_LINUX)
    a.on_key(LEFT_WIN)
    assert a.index == 1
    a.on_key(ord("D"))
    assert a.index == 11
    ball_clicks(a, [3, 4, 5])
    a.on_key(ord("z"))
    assert sorted(a.tracker.result.positions) == [3, 4] and a.index == 5
    a.on_key(ord("2"))
    click(a, 10, 10)
    a.on_key(BACKSPACE)
    assert a.pending == []
    a.on_key(ord(" "))
    a.goto(len(a.video) - 2)
    a.tick()
    a.tick()
    assert not a.playing and a.index == len(a.video) - 1


def test_q_quits_esc_does_not():
    a = App(FakeVideo(), 240, 0.035)
    assert a.on_key(ESC) is True
    assert a.on_key(ord("q")) is False


@pytest.mark.parametrize("w,h", [(1400, 500), (1080, 1920), (640, 360)])
def test_render_sizes(w, h, tmp_path):
    a = App(FakeVideo(w, h), 240, 0.035)
    a.mouse = (w / 2, h / 2)
    img = a.render()
    assert img.shape[1] == int(round(w * a.scale)) or abs(img.shape[1] - w * a.scale) <= 1
    a.on_key(ord("2"))
    click(a, 10, 10)
    click(a, 200, 10)
    img = a.render()  # mit Eingabezeile
    assert img.ndim == 3


def test_mouse_wheel_and_page_keys():
    a = App(FakeVideo(), 240, 0.035)
    a.goto(5)
    a.on_mouse(cv2.EVENT_MOUSEWHEEL, 10, 10, -7864318, None)  # runter (Linux/Qt gemessen)
    assert a.index == 6
    a.on_mouse(cv2.EVENT_MOUSEWHEEL, 10, 10, 7864322, None)  # hoch
    assert a.index == 5
    a.on_key(65366)  # Bild ab (Linux)
    assert a.index == 15
    a.on_key(2162688)  # Bild auf (Windows)
    assert a.index == 5
