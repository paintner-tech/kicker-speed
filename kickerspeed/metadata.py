"""Metadaten aus MP4/MOV-Dateien lesen, ohne OpenCV (läuft auch in Pyodide).

Android-Handys (auch Samsung) schreiben bei Zeitlupe oft den Schlüssel
"com.android.capture.fps" (echte Aufnahme-fps, z. B. 240) in moov/meta
(keys + ilst). Nicht jedes Gerät tut das; dann gibt ``capture_fps`` None zurück.
"""

from __future__ import annotations

import numpy as np

_CONTAINERS = {b"moov", b"udta", b"meta", b"trak", b"mdia", b"minf"}


def _atoms(data: bytes, start: int = 0, end: int | None = None):
    end = len(data) if end is None else end
    pos = start
    while pos + 8 <= end:
        size = int.from_bytes(data[pos : pos + 4], "big")
        kind = data[pos + 4 : pos + 8]
        header = 8
        if size == 1 and pos + 16 <= end:
            size = int.from_bytes(data[pos + 8 : pos + 16], "big")
            header = 16
        elif size == 0:
            size = end - pos
        if size < header or pos + size > end:
            return
        yield kind, pos + header, pos + size
        pos += size


def _parse_meta(data: bytes, start: int, end: int) -> dict[str, object]:
    # QuickTime-meta hat keinen Versions-Header, ISO-meta (in udta) schon
    if data[start + 4 : start + 8] not in (b"hdlr", b"keys", b"ilst"):
        start += 4
    keys: list[str] = []
    values: dict[str, object] = {}
    for kind, s, e in _atoms(data, start, end):
        if kind == b"keys":
            pos = s + 8  # version/flags + Anzahl
            while pos + 8 <= e:
                ksize = int.from_bytes(data[pos : pos + 4], "big")
                if ksize < 8:
                    break
                keys.append(data[pos + 8 : pos + ksize].decode("utf-8", "replace"))
                pos += ksize
        elif kind == b"ilst":
            for item, s2, e2 in _atoms(data, s, e):
                n = int.from_bytes(item, "big")
                if not 1 <= n <= len(keys):
                    continue
                for dkind, s3, e3 in _atoms(data, s2, e2):
                    if dkind != b"data" or e3 - s3 < 8:
                        continue
                    typ = int.from_bytes(data[s3 : s3 + 4], "big") & 0xFFFFFF
                    raw = data[s3 + 8 : e3]
                    if typ == 23 and len(raw) == 4:
                        values[keys[n - 1]] = float(np.frombuffer(raw, ">f4")[0])
                    elif typ == 24 and len(raw) == 8:
                        values[keys[n - 1]] = float(np.frombuffer(raw, ">f8")[0])
                    elif typ in (21, 22) and 1 <= len(raw) <= 8:
                        values[keys[n - 1]] = int.from_bytes(raw, "big", signed=typ == 21)
                    elif typ == 1:
                        values[keys[n - 1]] = raw.decode("utf-8", "replace")
    return values


def mp4_metadata(data: bytes) -> dict[str, object]:
    """Metadaten (keys/ilst) aus den Bytes einer MP4/MOV-Datei."""
    result: dict[str, object] = {}

    def walk(start: int, end: int) -> None:
        for kind, s, e in _atoms(data, start, end):
            if kind == b"meta":
                result.update(_parse_meta(data, s, e))
            elif kind in _CONTAINERS:
                walk(s, e)

    walk(0, len(data))
    return result


def _read_moov(path: str) -> bytes | None:
    """Nur den moov-Block der Datei lesen (Videos können sehr groß sein)."""
    with open(path, "rb") as f:
        while True:
            head = f.read(8)
            if len(head) < 8:
                return None
            size = int.from_bytes(head[:4], "big")
            kind = head[4:8]
            header = 8
            if size == 1:
                size = int.from_bytes(f.read(8), "big")
                header = 16
            if kind == b"moov":
                body = f.read(size - header) if size else f.read()
                return (len(body) + 8).to_bytes(4, "big") + kind + body
            if size == 0 or size < header:
                return None
            f.seek(size - header, 1)


def capture_fps(path: str) -> float | None:
    """Echte Aufnahme-fps laut Metadaten (z. B. 240), falls die Datei sie enthält."""
    try:
        moov = _read_moov(path)
    except OSError:
        return None
    if not moov:
        return None
    value = mp4_metadata(moov).get("com.android.capture.fps")
    try:
        return float(value) if value is not None and float(value) > 0 else None
    except (TypeError, ValueError):
        return None
