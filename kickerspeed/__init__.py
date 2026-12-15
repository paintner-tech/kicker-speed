"""kicker-speed: Schussgeschwindigkeit beim Tischkicker aus einem Video ermitteln.

Die Rechenlogik (calibration, speed, tracking) ist bewusst unabhängig von der
Oberfläche und von OpenCV gehalten, damit sie später auch im Browser
(PyScript/Pyodide) laufen kann. Nur ``video.py`` und ``app.py`` brauchen OpenCV.
"""

__version__ = "0.1.0"
