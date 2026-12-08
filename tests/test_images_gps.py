"""Aufnahmeort und -höhe aus EXIF (app/images.py, read_exif und _dms_to_deg) – Lücke aus der Testabdeckung vom 08.12.2026:
python tests/test_images_gps.py  oder  pytest tests/test_images_gps.py

Bis dahin lief nur der Normalfall (Nord/Ost) durch die Suite. Hier: Süd und West werden negativ (sonst steht ein Foto
auf der anderen Erdhalbkugel), Höhe unter dem Meeresspiegel negativ, 0/0 („keine Ortung“) und Werte außerhalb der Erde
gelten als kein Ort, kaputte Angaben bringen das Bild nie zu Fall und liefern nur keinen Ort. Ohne Server, ohne Mail."""
import io
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.images import GPS_IFD, _dms_to_deg, read_exif  # noqa: E402


def bild(gps):
    """Ein JPEG mit den GPS-Feldern gps (Pillow-Tags 1–6), wieder eingelesen wie beim Hochladen."""
    img = Image.new("RGB", (8, 8), "white")
    exif = img.getexif()
    exif[GPS_IFD] = gps
    puffer = io.BytesIO()
    img.save(puffer, "JPEG", exif=exif.tobytes())
    puffer.seek(0)
    return Image.open(puffer)


def nah(a, b):
    return a is not None and abs(a - b) < 1e-6


def test_dms_vorzeichen():
    assert nah(_dms_to_deg((52, 30, 0), "N"), 52.5)
    assert nah(_dms_to_deg((13, 24, 36), "E"), 13.41)
    assert nah(_dms_to_deg((33, 52, 12), "S"), -33.87)
    assert nah(_dms_to_deg((70, 30, 0), "W"), -70.5)


def test_dms_kaputt():
    assert _dms_to_deg(None, "N") is None
    assert _dms_to_deg((52, 30), "N") is None              # zu kurz
    assert _dms_to_deg(52.5, "N") is None                  # nackte Zahl statt Tripel (TypeError)
    assert _dms_to_deg((52, None, 0), "N") is None          # Teil fehlt


def test_read_exif_sued_west_und_hoehe():
    out = read_exif(bild({1: "S", 2: (33.0, 52.0, 12.0), 3: "W", 4: (70.0, 30.0, 0.0), 5: b"\x01", 6: 12.5}))
    assert nah(out["lat"], -33.87) and nah(out["lon"], -70.5), out
    assert nah(out["altitude"], -12.5), out                 # Bezug 1: unter dem Meeresspiegel
    out = read_exif(bild({1: "N", 2: (52.0, 30.0, 0.0), 3: "E", 4: (13.0, 24.0, 36.0), 5: b"\x00", 6: 34.0}))
    assert nah(out["lat"], 52.5) and nah(out["lon"], 13.41) and nah(out["altitude"], 34.0), out


def test_read_exif_kein_ort():
    # 0/0 schreiben manche Kameras ohne Ortung – das ist kein Ort im Atlantik.
    out = read_exif(bild({1: "N", 2: (0.0, 0.0, 0.0), 3: "E", 4: (0.0, 0.0, 0.0)}))
    assert out["lat"] is None and out["lon"] is None, out
    # Breite über 90° gibt es nicht.
    out = read_exif(bild({1: "N", 2: (95.0, 0.0, 0.0), 3: "E", 4: (10.0, 0.0, 0.0)}))
    assert out["lat"] is None and out["lon"] is None, out
    # Nur Breite, keine Länge: kein halber Ort.
    out = read_exif(bild({1: "N", 2: (52.0, 30.0, 0.0)}))
    assert out["lat"] is None and out["lon"] is None, out
    # Ohne EXIF überhaupt: alles leer, kein Fehler.
    puffer = io.BytesIO()
    Image.new("RGB", (8, 8)).save(puffer, "JPEG")
    puffer.seek(0)
    assert read_exif(Image.open(puffer)) == {"lat": None, "lon": None, "altitude": None, "taken_at": None}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
