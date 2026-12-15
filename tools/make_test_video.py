"""Erzeugt ein Testvideo mit bekannter Geschwindigkeit, um das Programm zu prüfen.

Ein Ball (35 mm = 35 Pixel, also 1 px = 1 mm) fliegt waagerecht mit der gewünschten
Geschwindigkeit. "Aufgenommen" mit 240 fps, gespeichert mit 30 fps – wie eine
Handy-Zeitlupe. Unten ist ein 100-cm-Maßstab eingezeichnet.

    python tools/make_test_video.py              # 30 km/h -> test_30kmh.mp4
    python tools/make_test_video.py --kmh 45
"""
from __future__ import annotations

import argparse

import cv2
import numpy as np

W, H = 1400, 500


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kmh", type=float, default=30.0, help="Ballgeschwindigkeit (Standard 30)")
    ap.add_argument("--fps", type=float, default=240.0, help="simulierte Aufnahme-fps (Standard 240)")
    ap.add_argument("-o", "--out", help="Ausgabedatei (Standard test_<kmh>kmh.mp4)")
    args = ap.parse_args()

    out_path = args.out or f"test_{args.kmh:g}kmh.mp4"
    step = args.kmh / 3.6 * 1000 / args.fps  # mm = px pro Frame
    n = int((W - 100) / step)
    out = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"mp4v"), 30, (W, H))
    for i in range(n):
        img = np.full((H, W, 3), (40, 120, 40), np.uint8)
        cv2.line(img, (100, 420), (1100, 420), (255, 255, 255), 2)
        for x in (100, 1100):
            cv2.line(img, (x, 405), (x, 435), (255, 255, 255), 2)
        cv2.putText(img, "100 cm", (560, 460), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.circle(img, (int(round(50 + i * step)), 220), 17, (255, 255, 255), -1)
        out.write(img)
    out.release()
    print(f"{out_path}: {n} Frames, Ball {args.kmh:g} km/h, Aufnahme {args.fps:g} fps "
          f"({step:.1f} mm pro Frame)")


if __name__ == "__main__":
    main()
