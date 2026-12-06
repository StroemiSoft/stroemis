"""Statische Dateien mit Stempel (app/statisch.py, Optimierung vom 02.12.2026):
python tests/test_statisch.py  oder  pytest tests/test_statisch.py

url_for hängt an jede statische Adresse ?v=<Prüfsumme> – auch für die Materialablage unter /static/material/. Nur eine
Anfrage mit dem aktuellen Stempel darf der Browser ein Jahr behalten (auch als 304); ohne Stempel oder mit einem anderen
bleibt es bei „no-cache“. Der Stempel folgt dem Inhalt, ein Name außerhalb des Ordners hat keinen. Keine Mails."""
import hashlib
import os
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_module_pwa_kontakt import _app  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANG = "public, max-age=31536000, immutable"


def _pruefsumme(rel):
    with open(os.path.join(WURZEL, rel), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:10]


def test_seiten_tragen_stempel():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = _app(tmp)
        html = app.test_client().get("/login").get_data(as_text=True)
        assert f'href="/static/css/app.css?v={_pruefsumme("app/static/css/app.css")}"' in html, html[:2000]
        assert f'src="/static/js/common.js?v={_pruefsumme("app/static/js/common.js")}"' in html
        # Jede über url_for gebaute Adresse in /static/ trägt einen Stempel (Bibliotheken unter vendor/ fehlen
        # außerhalb des Docker-Abbilds – ihre Adresse bleibt dann ohne).
        for url in re.findall(r'(?:src|href)="(/static/[^"]+)"', html):
            # Die Schriften lädt app.css ohne Stempel; ihr Vorladen in base.html (Plan Phase 5b, B3) muss genau dieselbe
            # Adresse nennen, sonst holt der Browser sie zweimal.
            if not url.startswith(("/static/vendor/", "/static/fonts/")):
                assert re.search(r"\?v=[0-9a-f]{10}$", url), url
        with app.test_request_context():
            from flask import url_for
            mat = url_for("material.static", filename="material.js")
        assert mat == f'/static/material/material.js?v={_pruefsumme("app/material/static/material.js")}', mat


def test_haltbarkeit():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = _app(tmp)
        c = app.test_client()
        with app.test_request_context():
            from flask import url_for
            css = url_for("static", filename="css/app.css")
            mat = url_for("material.static", filename="material.js")
        for url in (css, mat):
            r = c.get(url)
            assert r.status_code == 200 and r.headers["Cache-Control"] == LANG, (url, r.headers)
            # Nachfrage mit ETag: 304, und der Browser darf weiter ein Jahr behalten.
            r304 = c.get(url, headers={"If-None-Match": r.headers["ETag"]})
            assert r304.status_code == 304 and r304.headers["Cache-Control"] == LANG, r304.headers
            ohne = url.split("?")[0]
            for anders in (ohne, ohne + "?v=0123456789", ohne + "?v="):
                r = c.get(anders)
                assert r.status_code == 200 and r.headers["Cache-Control"] == "no-cache", (anders, r.headers)
        # Fehlt die Datei, gibt es keinen Stempel und nichts zu behalten.
        assert c.get("/static/css/gibt-es-nicht.css?v=0123456789").status_code == 404
        # Andere Antworten bleiben, wie sie sind – auch mit einem v in der Abfrage.
        assert "immutable" not in (c.get("/login?v=1").headers.get("Cache-Control") or "")


def test_stempel_folgt_inhalt():
    from app import statisch
    with tempfile.TemporaryDirectory() as ordner:
        pfad = os.path.join(ordner, "a.js")
        with open(pfad, "w") as fh:
            fh.write("eins")
        erst = statisch.stempel(ordner, "a.js")
        assert erst == hashlib.sha256(b"eins").hexdigest()[:10]
        assert statisch.stempel(ordner, "a.js") == erst
        time.sleep(0.01)
        with open(pfad, "w") as fh:
            fh.write("zwei")
        assert statisch.stempel(ordner, "a.js") == hashlib.sha256(b"zwei").hexdigest()[:10]
        assert statisch.stempel(ordner, "fehlt.js") is None
        assert statisch.stempel(ordner, "../a.js") is None
        assert statisch.stempel(ordner, "") is None and statisch.stempel(None, "a.js") is None


if __name__ == "__main__":
    test_seiten_tragen_stempel()
    test_haltbarkeit()
    test_stempel_folgt_inhalt()
    print("Statische Dateien mit Stempel bestanden.")
