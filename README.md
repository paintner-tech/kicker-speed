# kicker-speed

Ermittelt die **Schussgeschwindigkeit beim Tischkicker** (z. B. ein Jet) aus einem
Video, das mit dem Handy in Zeitlupe aufgenommen wurde. Du klickst den Ball in
einigen Frames an, legst einmal den Maßstab fest – das Programm rechnet daraus
m/s und km/h.

<p align="center">
  <img src="docs/screenshot.png" alt="kicker-speed: Ballpunkte über mehrere Frames angeklickt, oben das Ergebnis in km/h" width="435">
</p>

## Download

**Fertige Programme, kein Python nötig** – immer die neueste Version:

| System | Download |
|---|---|
| **Windows** | [kicker-speed-windows.zip](https://github.com/paintner-tech/kicker-speed/releases/latest/download/kicker-speed-windows.zip) |
| **Linux** | [kicker-speed-linux.tar.gz](https://github.com/paintner-tech/kicker-speed/releases/latest/download/kicker-speed-linux.tar.gz) |

Ältere Versionen und Änderungen: [alle Releases](https://github.com/paintner-tech/kicker-speed/releases).

- **Windows:** ZIP entpacken, dann das Video einfach auf `kicker-speed.exe` ziehen
  (oder die .exe starten und das Video auswählen). Am bequemsten über PowerShell –
  siehe [Starten unter Windows](#starten-unter-windows-mit-powershell-empfohlen).
  Meldet Windows „Der Computer wurde durch Windows geschützt", auf
  „Weitere Informationen" → „Trotzdem ausführen" klicken (die .exe ist nicht signiert).
- **Linux:** entpacken und `./kicker-speed video.mp4` starten (braucht einen Desktop
  oder ein virtuelles Display, siehe [Fehlerbehebung](#fehlerbehebung)).

Neben dem Videofenster öffnet sich ein Konsolenfenster mit Hinweisen; dort steht
am Ende auch das Ergebnis. Welche Version du hast, zeigt `kicker-speed --version`.

## Schnellstart mit dem Beispielvideo

Im Ordner `examples/` liegt ein echter Schuss, mit Samsung-Zeitlupe (240 fps)
gefilmt – ein 8-Sekunden-Ausschnitt, der Ball fliegt ungefähr ab **Frame 100**.
Damit kannst du das Programm sofort ausprobieren (Installation siehe unten):

```bash
python app.py examples/test.mp4 --fps 240
```

Windows (fertige .exe, im entpackten Ordner per PowerShell). Das Beispielvideo ist
nicht in der ZIP-Datei – [hier herunterladen](https://github.com/paintner-tech/kicker-speed/raw/main/examples/test.mp4):

```powershell
.\kicker-speed.exe "C:\Pfad\zu\kicker-speed\examples\test.mp4" --fps 240
```

Linux-Server ohne Bildschirm, mit virtuellem Display (z. B. Xvfb auf `:99`, Ansicht per VNC):

```bash
DISPLAY=:99 .venv/bin/python app.py examples/test.mp4 --fps 240
```

Dann: zum Schuss spulen (Regler unten ziehen, Pfeiltasten), `3` drücken und
linken/rechten Ballrand anklicken – oder bei der schrägen Kamera besser `4` und
ein Rechteck auf dem Spielfeld – und anschließend die Ballmitte in mehreren
Frames anklicken. Details unter [Bedienung](#bedienung).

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

1. Taste `2`, die beiden Enden des weißen Strichs unten anklicken, `100` tippen, `Enter`.
   Alternativ Taste `3` und linken/rechten Ballrand anklicken.
2. Taste `1`, in ca. 10 Frames die Ballmitte anklicken.
3. Oben im Fenster sollte **ca. 30 km/h** stehen (±1 km/h durch Klickungenauigkeit).

Gegenprobe: mit `--fps 30` kommt ein Achtel heraus (ca. 3,75 km/h) – so sieht man,
wie wichtig die richtige fps ist. Andere Geschwindigkeit: `--kmh 45`.

## Starten unter Windows mit PowerShell (empfohlen)

Per Doppelklick geht es auch, aber über PowerShell siehst du alle Meldungen,
kannst die fps gleich mitgeben und das Fenster schließt sich nicht unbemerkt.

1. Im Explorer den Ordner öffnen, in dem `kicker-speed.exe` liegt, mit der rechten
   Maustaste in eine freie Stelle klicken → **„Im Terminal öffnen"**.
2. Im Explorer mit der rechten Maustaste auf das Video → **„Als Pfad kopieren"**.
3. In PowerShell eintippen und den Pfad mit Rechtsklick (oder `Strg+V`) einfügen:

```powershell
.\kicker-speed.exe "C:\Users\DEINNAME\Videos\schuss.mp4" --fps 240
```

Wichtig: `.\` vor dem Programmnamen und den Pfad in Anführungszeichen (wegen
Leerzeichen im Pfad). Mit der Taste `↑` holst du den letzten Befehl zurück und
musst für das nächste Video nur den Pfad ändern.

**Aus dem Quellcode** (Installation siehe oben) startest du in PowerShell so:

```powershell
cd C:\kicker-speed
.venv\Scripts\activate
python app.py "C:\Users\DEINNAME\Videos\schuss.mp4" --fps 240
```

Meldet `activate` „Die Ausführung von Skripts ist auf diesem System deaktiviert",
einmalig `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` eingeben.

Weitere Optionen: `--ball-mm 34` (anderer Balldurchmesser), `--help` zeigt alle.

## Bedienung

Alles geschieht im Videofenster – auch Zahlen (Abstände, fps) tippst du direkt
dort ein und bestätigst mit `Enter`. Die gelbe Zeile oben sagt immer, was als
Nächstes zu tun ist. Das Fenster lässt sich größer ziehen oder maximieren.

0. **fps prüfen** – oben im Fenster steht die verwendete Aufnahme-fps (Standard 240,
   siehe [fps richtig wählen](#fps-richtig-wählen--das-wichtigste)); ändern mit `f`.
1. **Zum Schuss spulen** – mit dem Regler „Frame" (Knopf ziehen), den Pfeiltasten, dem Mausrad oder
   `Leertaste` (abspielen/anhalten).
2. **Maßstab festlegen** (einmal pro Video) – eine der drei Möglichkeiten:
   - `3`: linken und rechten Rand des Balls anklicken (Ball = 35 mm, änderbar mit `--ball-mm`).
     Am schnellsten, aber ungenauer, weil der Ball im Bild klein ist.
   - `2`: zwei Punkte mit bekanntem Abstand anklicken, Abstand in cm eintippen, `Enter`.
   - `4`: vier Ecken eines bekannten Rechtecks auf dem Spielfeld anklicken
     (oben links, oben rechts, unten rechts, unten links), dann Breite und Höhe in cm
     eintippen. Gleicht eine **schräge Kamera** aus.

   Der Maßstab wird grün eingezeichnet. Verklickt? `z` nimmt den letzten Klick
   zurück, `Esc` bricht ab.
3. **Ball anklicken** – auf die Ballmitte klicken; das Programm springt danach
   automatisch einen Frame weiter. Am besten 5–15 Frames vom Abschuss bis kurz vor
   dem Tor. Die **Lupe** unten rechts zeigt die Umgebung des Mauszeigers vergrößert –
   das rote Kreuz dort ist genau die Klickstelle.
4. **Ergebnis ablesen** – oben im Fenster (grün); beim Beenden mit `q` steht es
   auch in der Konsole:
   - *Mittel*: Ausgleichsgerade durch alle Punkte (robust gegen Klickungenauigkeit).
   - *Max (3 Punkte)*: schnellster Abschnitt aus je 3 aufeinanderfolgenden Punkten.
   - *Streuung*: wie weit die Klicks im Mittel von der Geraden abweichen – große
     Werte heißen: ungenau geklickt oder der Ball wurde abgelenkt.

| Taste / Maus | Funktion |
|---|---|
| `←` / `→`, Mausrad, `a` / `d` | 1 Frame zurück / vor |
| `↓` / `↑`, `Bild↑` / `Bild↓` | 10 Frames zurück / vor |
| Regler „Frame" (Knopf ziehen) | schnell spulen |
| `Leertaste` | abspielen / anhalten |
| Linksklick | Punkt setzen (Ball: danach 1 Frame weiter) |
| Rechtsklick / `x` | Ballpunkt im aktuellen Frame löschen |
| `z` / `Rücktaste` | letzten Klick rückgängig |
| `1` `2` `3` `4` | Ball anklicken / Maßstab 2 Punkte / Maßstab Ball / Rechteck (Perspektive) |
| `f` | echte Aufnahme-fps ändern |
| `c` | alle Ballpunkte löschen |
| `Esc` | Eingabe bzw. Maßstab-Klicks abbrechen |
| `h` | Hilfe ein/aus |
| `q` | Beenden (oder Fenster schließen) |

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
gefunden, wird sie verwendet, sonst **240**. `--fps` beim Start hat Vorrang. Der
verwendete Wert steht oben im Fenster und lässt sich dort jederzeit mit `f` ändern –
das Ergebnis wird sofort neu berechnet.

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
| `examples/test.mp4` | echtes Beispielvideo (Samsung-Zeitlupe, 240 fps, Ausschnitt) |
| `docs/screenshot.png` | Bildschirmfoto für dieses README |

Die Rechenlogik hängt nicht von der Oberfläche ab und soll später auch im
Browser (PyScript/Pyodide) laufen.

## Versionen

| Version | Neu |
|---|---|
| [1.0.0](https://github.com/paintner-tech/kicker-speed/releases/tag/v1.0.0) | Fixes aus dem Test im echten Fenster: Mausrad funktioniert, keine störende Werkzeugleiste mehr, `Bild↑`/`Bild↓` springen 10 Frames. Beispielvideo, Screenshot und Schnellstart im README. |
| [0.2.0](https://github.com/paintner-tech/kicker-speed/releases/tag/v0.2.0) | Neue Bedienung: Zahlen direkt im Fenster eintippen, Frame-Regler, Pfeiltasten, Abspielen mit Leertaste, Lupe, Rückgängig (`z`), gelbe Zeile mit dem nächsten Schritt. Dateiauswahl erscheint im Vordergrund. Klare Meldung ohne Bildschirm statt Absturz, Testvideo-Generator, README mit Testen und Fehlerbehebung. |
| [0.1.0](https://github.com/paintner-tech/kicker-speed/releases/tag/v0.1.0) | Erste Version: Maßstab (2 Punkte, Ball, Rechteck), Ball anklicken, Geschwindigkeit per Ausgleichsgerade und Maximum. |

Hinweis: Die Programme aus den Releases 0.2.0 und 1.0.0 zeigen bei `--version` noch
`0.1.0` an; ab dem nächsten Release stimmt die Nummer automatisch mit dem Tag überein.

## Neue Version veröffentlichen

```bash
git tag v1.0.1
git push origin v1.0.1
```

Die Versionsnummer, die das Programm mit `--version` anzeigt, übernimmt der
Build automatisch aus dem Tag (`v1.0.1` → `1.0.1`).

GitHub Actions baut dann die Programme für Windows und Linux und legt sie im
Release ab.

## Lizenz

MIT – siehe [LICENSE](LICENSE).
