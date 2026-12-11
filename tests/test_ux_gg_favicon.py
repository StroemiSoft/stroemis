"""UI/UX-Audit vom 11.12.2026, Abschnitt GG, DS-14: Das Favicon kommt aus derselben Vorlage wie das App-Symbol
(Maskottchen auf Rot, scripts/pwa_symbole.py) – 16/32/48 px als PNG und alle drei in einer ICO-Datei, auf dev mit der
Marke „dev“. Geprüft über die ausgelieferten Seiten und Dateien: jede Seite mit Kopfleiste verweist darauf, die Dateien
kommen als Bild mit den Maßen, die der Verweis nennt; die Hinweisseite ohne Netz trägt es als data:-Bild; ändert sich
das Favicon, ändert sich der Stand des Service Workers."""
import base64
import io
import os
import re
import sys
import tempfile

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_smoke import make_app


def _verweise(html):
    return re.findall(r'<link rel="icon" href="([^"]+)"([^>]*)>', html)


def _lauf(dev):
    alt = os.environ.get("STROEMIS_NAME")
    os.environ["STROEMIS_NAME"] = "stroemis-dev" if dev else "stroemis-test"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app = make_app(tmp)
            c = app.test_client()
            zusatz = "-dev" if dev else ""
            for pfad in ("/login", "/register"):
                html = c.get(pfad).get_data(as_text=True)
                verweise = _verweise(html)
                assert [v.split("?")[0] for v, _ in verweise] == [f"/static/img/pwa/favicon{zusatz}.ico",
                                                                 f"/static/img/pwa/favicon-32{zusatz}.png"], (pfad, verweise)
                assert 'sizes="16x16 32x32 48x48"' in verweise[0][1] and 'type="image/png" sizes="32x32"' in verweise[1][1], verweise
                assert "favicon.svg" not in html
            ico, png = (c.get(v) for v, _ in _verweise(c.get("/login").get_data(as_text=True)))
            assert ico.status_code == 200 and png.status_code == 200
            assert png.mimetype == "image/png" and Image.open(io.BytesIO(png.data)).size == (32, 32)
            bild = Image.open(io.BytesIO(ico.data))
            assert bild.format == "ICO" and bild.info["sizes"] == {(16, 16), (32, 32), (48, 48)}, bild.info
            # Maskottchen auf Rot: die Ecke oben links ist das Rot des App-Symbols.
            ecke = Image.open(io.BytesIO(png.data)).convert("RGB").getpixel((0, 0))
            assert abs(ecke[0] - 0xE3) < 12 and ecke[1] < 30 and ecke[2] < 40, ecke
            for g in (16, 48):
                r = c.get(f"/static/img/pwa/favicon-{g}{zusatz}.png")
                assert r.status_code == 200 and Image.open(io.BytesIO(r.data)).size == (g, g), g
            assert c.get("/static/img/favicon.svg").status_code == 404
            # Hinweisseite ohne Netz: dasselbe Favicon als data:-Bild (sie lädt ohne Netz nichts nach).
            off = c.get("/offline").get_data(as_text=True)
            m = re.search(r'<link rel="icon" href="data:image/png;base64,([^"]+)" type="image/png" sizes="32x32">', off)
            assert m and base64.b64decode(m.group(1)) == png.data, off[:400]
            return png.data, app.config["PWA_STAND"]
    finally:
        if alt is None:
            os.environ.pop("STROEMIS_NAME", None)
        else:
            os.environ["STROEMIS_NAME"] = alt


def test_favicon():
    echt, stand_echt = _lauf(dev=False)
    dev, stand_dev = _lauf(dev=True)
    # dev trägt die Marke „dev“ – ein anderes Bild, ein anderer Stand des Workers.
    assert echt != dev and stand_echt != stand_dev


if __name__ == "__main__":
    test_favicon()
    print("test_ux_gg_favicon bestanden.")
