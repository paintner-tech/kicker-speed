# kicker-speed

Ermittelt die **Schussgeschwindigkeit beim Tischkicker** (z. B. ein Jet) aus einem
Video, das mit dem Handy in Zeitlupe aufgenommen wurde. Du klickst den Ball in
einigen Frames an, legst einmal den Maßstab fest – das Programm rechnet daraus
m/s und km/h.

## Download (ohne Python)

Unter [Releases](https://github.com/paintner-tech/kicker-speed/releases) gibt es fertige Programme:

- **Windows:** `kicker-speed-windows.zip` entpacken, dann das Video einfach auf
  `kicker-speed.exe` ziehen (oder die .exe starten und das Video auswählen).
- **Linux:** `kicker-speed-linux.tar.gz` entpacken und `./kicker-speed video.mp4`
  starten.

Neben dem Videofenster öffnet sich ein Konsolenfenster: Dort fragt das Programm
Zahlen ab (fps, Abstände) und zeigt am Ende das Ergebnis.

## Voraussetzungen

- Ein **Rechner mit Bildschirm** (Windows, Linux mit Desktop oder macOS). Das
  Programm öffnet ein Fenster, in dem du klickst. Auf einem Server ohne
  grafische Oberfläche (z. B. per SSH angemeldet) läuft es nicht direkt – siehe
  [Fehlerbehebung](#fehlerbehebung).
- Für den Start aus dem Quellcode: **Python 3.10 oder neuer**.

## Installation aus dem Quellcode

**Linux / macOS:**

```bash
git clone https://github.com/paintner-tech/kicker-speed.git
cd kicker-speed
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py mein_schuss.mp4 --fps 240
```

**Windows** (Eingabeaufforderung oder PowerShell; Python von
[python.org](https://www.python.org/downloads/), bei der Installation
„Add python.exe to PATH" anhaken):

```bat
git clone https://github.com/paintner-tech/kicker-speed.git
cd kicker-speed
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py mein_schuss.mp4 --fps 240
```

Ohne git: auf GitHub „Code → Download ZIP" und entpacken.

## Testen

**Automatische Tests** (Rechnung, Maßstab, Metadaten – ohne Fenster, laufen auch auf einem Server):

```bash
pytest
```

**Ganzes Programm mit einem Testvideo**, dessen Geschwindigkeit bekannt ist:

```bash
python tools/make_test_video.py          # erzeugt test_30kmh.mp4 (30 km/h, 240 fps)
python app.py test_30kmh.mp4 --fps 240
```

1. Taste `2`, die beiden Enden des weißen Strichs unten anklicken, im Terminal `100` (cm) eingeben.
   Alternativ Taste `3` und linken/rechten Ballrand anklicken.
2. Taste `1`, in ca. 10 Frames die Ballmitte anklicken.
3. Oben im Fenster sollte **ca. 30 km/h** stehen (±1 km/h durch Klickungenauigkeit).

Gegenprobe: mit `--fps 30` kommt ein Achtel heraus (ca. 3,75 km/h) – so sieht man,
wie wichtig die richtige fps ist. Andere Geschwindigkeit: `--kmh 45`.

## Bedienung

1. **fps angeben** – beim Start (`--fps 240` oder Abfrage im Terminal), später mit Taste `f`.
   Vorschlag: der Wert aus den Video-Metadaten, falls vorhanden, sonst **240**.
2. **Maßstab festlegen** – eine der drei Möglichkeiten:
   - `2`: zwei Punkte mit bekanntem Abstand anklicken, Abstand in cm im Terminal eingeben.
   - `3`: linken und rechten Rand des Balls anklicken (Ball = 35 mm, änderbar mit `--ball-mm`).
   - `4`: vier Ecken eines bekannten Rechtecks auf dem Spielfeld anklicken
     (oben links, oben rechts, unten rechts, unten links), Breite und Höhe in cm
     eingeben. Gleicht eine schräge Kameraperspektive aus.
3. **Ball anklicken** – im Modus `1` (Standard) auf die Ballmitte klicken; das
   Programm springt danach automatisch einen Frame weiter. Am besten 5–15 Frames
   vom Abschuss bis kurz vor dem Tor.
4. **Ergebnis ablesen** – oben im Fenster:
   - *Mittel*: Ausgleichsgerade durch alle Punkte (robust gegen Klickungenauigkeit).
   - *Max (3 Punkte)*: schnellster Abschnitt aus je 3 aufeinanderfolgenden Punkten.
   - *Streuung*: wie weit die Klicks im Mittel von der Geraden abweichen – große
     Werte heißen: ungenau geklickt oder der Ball wurde abgelenkt.

| Taste | Funktion |
|---|---|
| `a` / `d` | Frame zurück / vor |
| `A` / `D` | 10 Frames zurück / vor |
| Linksklick | Punkt setzen |
| Rechtsklick / `x` | Ballpunkt im aktuellen Frame löschen |
| `1` `2` `3` `4` | Modus: Ball / Maßstab 2 Punkte / Maßstab Ball / Perspektive |
| `f` | echte fps eingeben |
| `c` | alle Ballpunkte löschen |
| `h` | Hilfe ein/aus |
| `q` / `Esc` | Beenden |

## fps richtig wählen – das Wichtigste!

Handy-Zeitlupen werden mit hoher Bildrate **aufgenommen** (z. B. 120 oder 240
Bilder pro Sekunde), aber als Datei meist mit **30 fps abgespielt**. Das
Programm zeigt die Datei-fps an – für die Rechnung brauchst du aber die
**echte Aufnahme-fps**:

- **Samsung „Zeitlupe": 240 fps** – das ist der Standardwert des Programms.
  („Super-Zeitlupe" mit 960 fps ist etwas anderes und nur für ganz kurze Momente.)
- iPhone „Slo-Mo": 120 oder 240 fps (Einstellungen → Kamera → Slo-Mo aufnehmen).
- Android: je nach Gerät 120, 240, 480 oder 960 fps (oft in der Kamera-App angezeigt).
  Bei 480/960 fps rechnen manche Geräte Zwischenbilder dazu – dann lieber 240 wählen.

Wer die Datei-fps (30) statt 240 angibt, bekommt eine **8-mal zu niedrige**
Geschwindigkeit.

Das Programm liest beim Start die Metadaten des Videos. Viele Android-Handys
speichern dort die echte Aufnahme-fps (`com.android.capture.fps`). Wird sie
gefunden, wird sie vorgeschlagen und im Terminal angezeigt. Wird keine gefunden,
schlägt das Programm 240 vor. Spielt die Datei selbst schon mit ca. 240 fps ab, passt das auch.

Tipp zum Prüfen: Etwas mit bekannter Geschwindigkeit filmen, oder eine Stoppuhr
mitfilmen und zählen, wie viele Frames eine Sekunde dauert.

## Maßstab richtig wählen

- **Kamera möglichst senkrecht** über dem Tisch und den Ball **in der Bildebene**
  des Maßstabs messen. Was näher an der Kamera ist, wirkt größer.
- Für die Methoden `2` und `3` den Maßstab **dort** bestimmen, wo der Ball fliegt
  (z. B. den Ball selbst im Schussbereich), nicht am Bildrand.
- Bei schräger Kamera Methode `4` nehmen und ein großes Rechteck wählen
  (z. B. Spielfeld oder Strafraum). Genauer wird es, je größer das Rechteck im Bild ist.
- Der Ball liegt etwas über der Spielfläche (Mittelpunkt ca. 17 mm hoch); bei
  schräger Kamera entsteht dadurch ein kleiner Fehler.

## Genauigkeit

Bei 240 fps fliegt ein Ball mit 30 km/h ca. 3,5 cm pro Frame – also etwa einen
Balldurchmesser. Mehr Punkte über eine längere Strecke machen das Ergebnis
genauer. Bewegungsunschärfe: auf die Mitte des verwischten Balls klicken.

## Fehlerbehebung

**„Kein Bildschirm gefunden" oder `Could not load the Qt platform plugin "xcb"` … `Aborted (core dumped)`**

Der Rechner hat keine grafische Oberfläche – typisch, wenn du per SSH auf einem
Server arbeitest. Lösungen:

- **Am einfachsten:** das Programm auf dem PC starten, an dem du sitzt (Windows-Download
  oder Installation aus dem Quellcode, siehe oben). Das Video vorher auf den PC
  kopieren, z. B. `scp benutzer@server:/pfad/video.mp4 .`
- **Fenster per SSH auf den eigenen PC holen** (X-Weiterleitung; der PC braucht
  Linux mit Desktop, unter Windows zusätzlich einen X-Server wie VcXsrv oder MobaXterm):
  ```bash
  sudo apt install xauth libsm6 libice6      # einmalig auf dem Server
  ssh -X benutzer@server                     # direkt als dieser Benutzer, nicht per su/sudo wechseln
  ```
  Das Klicken von Frame zu Frame kann dabei träge sein.

**Steht `xcb` gefunden, aber trotzdem Fehler – und es gibt einen Bildschirm:** Es
fehlen Systembibliotheken für Qt. Unter Debian/Ubuntu:
`sudo apt install libsm6 libice6 libxcb-xinerama0 libxkbcommon-x11-0`.

**Geschwindigkeit ist etwa 8-mal zu klein:** Es wurde die Datei-fps (30) statt
der Aufnahme-fps (240) verwendet – siehe [fps richtig wählen](#fps-richtig-wählen--das-wichtigste).

## Aufbau

| Datei | Inhalt |
|---|---|
| `kickerspeed/video.py` | Video öffnen, Metadaten, Frames lesen (OpenCV) |
| `kickerspeed/metadata.py` | echte Aufnahme-fps aus MP4/MOV-Metadaten (ohne OpenCV) |
| `kickerspeed/calibration.py` | Maßstab: 2 Punkte, Balldurchmesser, Homographie (nur numpy) |
| `kickerspeed/tracking.py` | Ballpositionen; manuell, Schnittstelle für automatisches Tracking |
| `kickerspeed/speed.py` | Geschwindigkeit per Regression, Maximum (nur numpy) |
| `app.py` | Desktop-Oberfläche (OpenCV-Fenster) |
| `tools/make_test_video.py` | Testvideo mit bekannter Geschwindigkeit erzeugen |

Die Rechenlogik hängt nicht von der Oberfläche ab und soll später auch im
Browser (PyScript/Pyodide) laufen.

## Neue Version veröffentlichen

```bash
git tag v0.1.0
git push origin v0.1.0
```

GitHub Actions baut dann die Programme für Windows und Linux und legt sie im
Release ab.

## Lizenz

MIT – siehe [LICENSE](LICENSE).
