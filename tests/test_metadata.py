import struct

from kickerspeed.metadata import capture_fps, mp4_metadata


def atom(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body) + 8) + kind + body


def android_moov(fps: float, iso_meta: bool = False) -> bytes:
    """moov mit meta/keys/ilst wie bei Android-Zeitlupen."""
    keys = [b"com.android.version", b"com.android.capture.fps"]
    keys_body = struct.pack(">II", 0, len(keys)) + b"".join(
        struct.pack(">I", len(k) + 8) + b"mdta" + k for k in keys
    )
    ilst_body = atom(struct.pack(">I", 1), atom(b"data", struct.pack(">II", 1, 0) + b"14")) + atom(
        struct.pack(">I", 2), atom(b"data", struct.pack(">II", 23, 0) + struct.pack(">f", fps))
    )
    meta_body = atom(b"hdlr", b"\0" * 24) + atom(b"keys", keys_body) + atom(b"ilst", ilst_body)
    if iso_meta:
        return atom(b"moov", atom(b"mvhd", b"\0" * 100) + atom(b"udta", atom(b"meta", b"\0\0\0\0" + meta_body)))
    return atom(b"moov", atom(b"mvhd", b"\0" * 100) + atom(b"meta", meta_body))


def test_parse_android_capture_fps():
    meta = mp4_metadata(android_moov(240.0))
    assert meta["com.android.capture.fps"] == 240.0
    assert meta["com.android.version"] == "14"


def test_parse_iso_meta_in_udta():
    assert mp4_metadata(android_moov(120.0, iso_meta=True))["com.android.capture.fps"] == 120.0


def test_capture_fps_from_file(tmp_path):
    f = tmp_path / "shot.mp4"
    # ftyp, großer mdat (Videodaten), dann moov – wie bei Handyvideos üblich
    f.write_bytes(atom(b"ftyp", b"isom" + b"\0" * 12) + atom(b"mdat", b"\x55" * 5000) + android_moov(240.0))
    assert capture_fps(str(f)) == 240.0


def test_capture_fps_missing(tmp_path):
    f = tmp_path / "plain.mp4"
    f.write_bytes(atom(b"ftyp", b"isom") + atom(b"moov", atom(b"mvhd", b"\0" * 100)))
    assert capture_fps(str(f)) is None
    assert capture_fps(str(tmp_path / "gibtsnicht.mp4")) is None
    assert mp4_metadata(b"kaputt") == {}
