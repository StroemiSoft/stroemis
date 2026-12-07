"""Ladegewicht (Maßnahmenplan nach Critique und Audit vom 04.12.2026, Phase 1):
python tests/test_ladegewicht.py  oder  pytest tests/test_ladegewicht.py

A8: Medientypen, die python:3.12-slim ohne mime.types nicht kennt (statisch.MEDIENTYPEN), gehen mit Typ hinaus – .webp,
.woff2 und die Anhänge der Strömipedia. A2: Strömipedia und Riegenkarten laden den Editor erst beim Bearbeiten
(editor-laden.js); die Seite nennt nur seine Adressen. A3: Das Produktbild der Materialablage lädt die 400-px-Fassung
(/media/material/mittel/…, beim ersten Abruf angelegt, Rechte wie die Web-Fassung, mit dem Bild gelöscht), große
Artikel-PNGs gehen an ein <img> als WebP – Aufrufen, Herunterladen und kleine PNGs bleiben PNG, eine WebP-Fassung ohne
PNG räumt die Medienpflege weg –, und die Seite der Strömipedia bringt Breite und Höhe ihrer Bilder mit (bildmasse).
test_im_browser prüft beides in Chromium: Seite ohne Editor, WebP und Maße am <img>, Editor erst nach „Bearbeiten“,
in den Riegenkarten erst mit dem Dialog. Keine Mails."""
import io
import mimetypes
import os
import random
import sys
import tempfile

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import H, neues_konto  # noqa: E402
from test_material_trennung import zwei_gliederungen  # noqa: E402
from test_smoke import make_app  # noqa: E402

BILD = {"Sec-Fetch-Dest": "image", "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8"}
SEITE = {"Sec-Fetch-Dest": "document", "Accept": "text/html,application/xhtml+xml,image/webp,*/*;q=0.8"}


def _admin(tmp):
    app = make_app(tmp)
    c = app.test_client()
    assert c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
    return app, c


def _rauschen(breite, hoehe, modus="RGB", fmt="PNG"):
    """Ein Bild aus Rauschen mit glatten Flächen – groß als PNG, gut zu verkleinern als WebP/JPEG."""
    zufall = random.Random(4)
    img = Image.new(modus, (breite, hoehe), (240, 240, 240, 255) if modus == "RGBA" else (240, 240, 240))
    px = img.load()
    for y in range(0, hoehe, 2):
        for x in range(breite // 2):
            v = zufall.randrange(256)
            px[x, y] = (v, 255 - v, v // 2, 200) if modus == "RGBA" else (v, 255 - v, v // 2)
    buf = io.BytesIO()
    img.save(buf, fmt)
    return buf.getvalue()


def test_medientypen():
    from app import statisch
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, c = _admin(tmp)
        for endung, typ in statisch.MEDIENTYPEN.items():
            assert mimetypes.guess_type("x" + endung)[0] == typ, endung
        for url, typ in (("/static/img/maskottchen.webp", "image/webp"),
                         ("/static/fonts/dlrg-univers-regular.woff2", "font/woff2")):
            r = c.get(url)
            assert r.status_code == 200 and r.headers["Content-Type"] == typ, (url, r.headers)
        # Ein Anhang der Strömipedia (Werkzeug hängt an Texttypen ein charset an, an diese nicht).
        wiki = os.path.join(app.config["MEDIA_DIR"], "wiki")
        os.makedirs(wiki, exist_ok=True)
        with open(os.path.join(wiki, "liste.docx"), "wb") as fh:
            fh.write(b"PK\x03\x04 kein echtes docx")
        r = c.get("/media/wiki/liste.docx")
        assert r.status_code == 200 and r.headers["Content-Type"] == statisch.MEDIENTYPEN[".docx"], r.headers


def test_editor_erst_beim_bearbeiten():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        _, c = _admin(tmp)
        for url, dateien in (("/stroemipedia", ("toastui-editor-all.min.js", "toastui-editor-plugin-table-merged-cell.min.js",
                                                "de-de.js", "toastui-editor.min.css")),
                             ("/riegenkarten/kataloge", ("toastui-editor-all.min.js", "de-de.js", "toastui-editor.min.css"))):
            r = c.get(url)
            assert r.status_code == 200, (url, r.status_code)
            html = r.get_data(as_text=True)
            # Kein Skript und kein Stil des Editors im Kopf – nur seine Adressen am Ladeskript.
            assert 'src="/static/vendor/toastui/' not in html and 'href="/static/vendor/toastui/' not in html, url
            start = html.index('src="/static/js/editor-laden.js')
            tag = html[start:html.index("</script>", start)]
            for d in dateien:
                assert f"/static/vendor/toastui/{d}" in tag, (url, d, tag)
            assert html.index("editor-laden.js") < html.index("/static/js/markdown.js"), url


def test_produktbild_mittel():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        t = zwei_gliederungen(tmp)
        kat = t.k["katalog"]
        r = kat.post(f"/api/material/produkte/{t.ids['hms']}/bild", data={"file": (io.BytesIO(_rauschen(1600, 1200, fmt="JPEG")),
                     "hms.jpg")}, headers=H, content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        p = kat.get(f"/api/material/produkte/{t.ids['hms']}").json["produkt"]
        assert p["bild_mittel"] == p["bild"].replace("/web/", "/mittel/"), p
        web, mittel = kat.get(p["bild"]), kat.get(p["bild_mittel"])
        assert web.status_code == 200 and mittel.status_code == 200, (web.status_code, mittel.status_code)
        assert mittel.headers["Content-Type"] == "image/jpeg" and "private" in mittel.headers["Cache-Control"]
        with Image.open(io.BytesIO(mittel.data)) as img:
            assert max(img.size) == 400, img.size
        assert len(mittel.data) * 4 < len(web.data), (len(mittel.data), len(web.data))
        medien = os.path.join(t.app.config["DATA_DIR"], "media", "material")
        datei = os.path.join(medien, "mittel", p["bild"].rsplit("/", 1)[1])
        assert os.path.isfile(datei)
        assert kat.get(p["bild_mittel"]).data == mittel.data          # zweiter Abruf: die abgelegte Datei
        # Rechte wie die Web-Fassung: ohne Stufe in der Materialablage nichts, Unbekanntes 404.
        ohne, _ = neues_konto(t.app, "ohne-stufe@example.org", stufe=0)
        assert ohne.get(p["bild_mittel"]).status_code == ohne.get(p["bild"]).status_code == 403
        assert kat.get("/media/material/mittel/gibt-es-nicht.jpg").status_code == 404
        # Mit dem Bild fällt auch die mittlere Fassung weg.
        assert kat.delete(f"/api/material/produkte/{t.ids['hms']}/bild", headers=H).status_code == 200
        assert not os.path.exists(datei)


def test_wiki_png_als_webp():
    from app import images, medienpflege
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, c = _admin(tmp)
        wiki = os.path.join(app.config["MEDIA_DIR"], "wiki")
        os.makedirs(os.path.join(wiki, "import"), exist_ok=True)
        gross = _rauschen(900, 700, "RGBA")
        klein = _rauschen(40, 30, "RGBA")
        assert len(gross) > images.WIKI_WEBP_AB > len(klein)
        for name, daten in (("import/skizze.png", gross), ("symbol.png", klein)):
            with open(os.path.join(wiki, name), "wb") as fh:
                fh.write(daten)
        r = c.get("/media/wiki/import/skizze.png", headers=BILD)
        assert r.status_code == 200 and r.headers["Content-Type"] == "image/webp", r.headers
        assert "Accept" in r.headers["Vary"] and "Sec-Fetch-Dest" in r.headers["Vary"], r.headers
        assert len(r.data) <= len(gross) * images.WIKI_WEBP_ANTEIL
        with Image.open(io.BytesIO(r.data)) as img:
            assert img.size == (900, 700) and img.mode == "RGBA", (img.size, img.mode)
        webp = os.path.join(app.config["MEDIA_DIR"], "wiki_webp", "import", "skizze.png.webp")
        assert os.path.isfile(webp)
        # Aufrufen und Herunterladen, ein Browser ohne WebP und ein kleines PNG: das PNG, wie es liegt.
        for kopf in (SEITE, {"Sec-Fetch-Dest": "image", "Accept": "image/png,image/*"}, {}):
            r = c.get("/media/wiki/import/skizze.png", headers=kopf)
            assert r.headers["Content-Type"] == "image/png" and r.data == gross, kopf
        r = c.get("/media/wiki/symbol.png", headers=BILD)
        assert r.headers["Content-Type"] == "image/png" and r.data == klein
        assert not os.path.exists(os.path.join(app.config["MEDIA_DIR"], "wiki_webp", "symbol.png.webp"))
        # Ein neueres PNG bekommt eine neue Fassung.
        alt = os.path.getmtime(webp)
        os.utime(os.path.join(wiki, "import/skizze.png"), (alt + 10, alt + 10))
        assert c.get("/media/wiki/import/skizze.png", headers=BILD).headers["Content-Type"] == "image/webp"
        assert os.path.getmtime(webp) > alt
        # Ohne Anmeldung nichts – auch keine WebP-Fassung.
        anonym = app.test_client().get("/media/wiki/import/skizze.png", headers=BILD)
        assert anonym.status_code == 302 and anonym.headers["Location"].startswith("/login"), anonym.status_code
        # Kaum kleiner als WebP: das PNG (ANTEIL), ohne Fehler.
        anteil = images.WIKI_WEBP_ANTEIL
        try:
            images.WIKI_WEBP_ANTEIL = 0.0001
            r = c.get("/media/wiki/import/skizze.png", headers=BILD)
            assert r.headers["Content-Type"] == "image/png" and r.data == gross
        finally:
            images.WIKI_WEBP_ANTEIL = anteil
        # Kein PNG mehr: Die Medienpflege räumt die Fassung weg, eine mit PNG bleibt.
        with open(os.path.join(wiki, "zweite.png"), "wb") as fh:
            fh.write(gross)
        assert c.get("/media/wiki/zweite.png", headers=BILD).headers["Content-Type"] == "image/webp"
        os.remove(os.path.join(wiki, "import/skizze.png"))
        assert medienpflege._webp_waisen(app.config["MEDIA_DIR"]) == 1
        assert not os.path.exists(webp)
        assert os.path.isfile(os.path.join(app.config["MEDIA_DIR"], "wiki_webp", "zweite.png.webp"))


def test_wiki_bildmasse():
    """Die Seite bringt Breite und Höhe ihrer Rasterbilder mit (auch aus Unterordnern und mit kodiertem Namen); was
    fehlt, kein Bild ist oder kein Raster, fehlt. Ändert sich die Datei, ändern sich die Maße."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, c = _admin(tmp)
        wiki = os.path.join(app.config["MEDIA_DIR"], "wiki")
        os.makedirs(os.path.join(wiki, "import"), exist_ok=True)
        for name, groesse in (("import/foto 1.jpg", (640, 480)), ("quer.png", (300, 120))):
            Image.new("RGB", groesse, (10, 20, 30)).save(os.path.join(wiki, name))
        with open(os.path.join(wiki, "kaputt.png"), "wb") as fh:
            fh.write(b"kein Bild")
        with open(os.path.join(wiki, "plan.svg"), "w", encoding="utf-8") as fh:
            fh.write('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"/>')
        inhalt = ("# Maße\n\n![a](/media/wiki/import/foto%201.jpg)\n\n![b](/media/wiki/quer.png#w=150)\n\n"
                  "![c](/media/wiki/kaputt.png)\n\n![d](/media/wiki/plan.svg)\n\n![e](/media/wiki/fehlt.png)")
        r = c.post("/api/wiki/pages", json={"title": "Maße", "content": inhalt})
        assert r.status_code == 201, r.get_json()
        slug = r.json["page"]["slug"]
        assert r.json["page"]["bildmasse"] == {"import/foto 1.jpg": [640, 480], "quer.png": [300, 120]}, r.json["page"]
        Image.new("RGB", (200, 200), (10, 20, 30)).save(os.path.join(wiki, "quer.png"))
        st = os.stat(os.path.join(wiki, "quer.png"))
        os.utime(os.path.join(wiki, "quer.png"), ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))
        assert c.get(f"/api/wiki/pages/{slug}").json["page"]["bildmasse"]["quer.png"] == [200, 200]
        # Der Lesemodus (Konto ohne Stufe in der Strömipedia, freigegebene Seite) bekommt sie auch.
        pid = r.json["page"]["id"]
        assert c.put(f"/api/wiki/pages/{pid}/share", json={"is_public": True, "public_children": False}).status_code == 200
        r = c.post("/api/admin/users", json={"email": "leser@example.org", "password": "passwort1", "name": "Leser",
                                             "rechte": {"wiki": 0, "material": 0, "karte": 0}})
        assert r.status_code == 201, r.get_json()
        leser = app.test_client()
        assert leser.post("/api/auth/login", json={"email": "leser@example.org", "password": "passwort1"}).status_code == 200
        r = leser.get(f"/api/public/pages/{slug}")
        assert r.status_code == 200 and r.json["page"]["bildmasse"]["quer.png"] == [200, 200], r.get_json()


def test_im_browser():
    """Chromium (ohne übersprungen): Eine Seite der Strömipedia lädt ohne Editor, ihr großes PNG kommt als WebP und mit
    Breite und Höhe am <img>; erst „Bearbeiten“ holt den Editor. In den Riegenkarten öffnet „Prüfungsleistung anlegen“
    den Dialog mit Editor, obwohl die Seite ohne ihn geladen hat."""
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        wiki = os.path.join(u.app.config["MEDIA_DIR"], "wiki")
        os.makedirs(wiki, exist_ok=True)
        gross = _rauschen(900, 700, "RGBA")
        with open(os.path.join(wiki, "skizze-gross.png"), "wb") as fh:
            fh.write(gross)
        r = u.adm.post("/api/wiki/pages", json={"title": "Platzhalter Ladegewicht",
                                                 "content": "# Platzhalter Ladegewicht\n\n![Skizze](/media/wiki/skizze-gross.png)"})
        assert r.status_code == 201, r.get_json()
        slug = r.json["page"]["slug"]
        s = u.seite("wikiverwaltung", 1280, 900)
        try:
            s.oeffnen(f"/stroemipedia/{slug}", warten=1.0)
            assert s.warte("!!document.querySelector('#article img, .wiki-content img')", sek=15), "Bild fehlt"
            img = "document.querySelector('.wiki-content img')"
            assert s.js(f"[{img}.getAttribute('width'), {img}.getAttribute('height')]") == ["900", "700"]
            # Seit dem Audit vom 07.12.2026 (A3) trägt das Bild srcset – naturalWidth rechnet der Browser dann auf die
            # Anzeigebreite um. Geladen ist das Bild selbst (900 px deckt die Lesespalte, die 400-px-Fassung nicht).
            assert s.warte(f"{img}.complete && {img}.naturalWidth > 0 && {img}.currentSrc.endsWith('/media/wiki/skizze-gross.png')",
                           sek=15), "Bild nicht geladen"
            groesse = s.js("(performance.getEntriesByType('resource').find((e) => e.name.endsWith('/media/wiki/skizze-gross.png'))"
                           " || {}).encodedBodySize || 0")
            assert 0 < groesse <= len(gross) * 0.7, (groesse, len(gross))
            assert s.js("typeof window.toastui") == "undefined", "Editor schon beim Lesen geladen"
            assert s.js("[...document.querySelectorAll('script[src], link[rel=stylesheet]')].some((e) => "
                        "/toastui/.test(e.src || e.href))") is False
            assert s.klick("#pg-edit") is None
            assert s.warte("!!(window.toastui && document.querySelector('.wiki-editor .toastui-editor-ww-container .ProseMirror'))",
                           sek=20), "Editor kam nicht"
            # Die Stile des Editors stehen gleich hinter app.css (wie vorher im Kopf).
            reihe = s.js("[...document.querySelectorAll('link[rel=stylesheet]')].map((l) => l.href.split('?')[0].split('/').pop())")
            i = reihe.index("app.css")
            assert reihe[i + 1:i + 3] == ["toastui-editor.min.css", "toastui-editor-plugin-table-merged-cell.min.css"], reihe
            fehler = [f for f in s.b.fehler() if "favicon" not in f]
            assert not fehler, fehler
        finally:
            s.schliessen()
        lg = next(x for x in u.adm.get("/api/pruefungen/lehrgaenge").json["lehrgaenge"] if x["titel"] == "Übung Platzhalter")
        s = u.seite("leitung", 1280, 900)
        try:
            s.oeffnen(f"/riegenkarten/{lg['id']}#leistungen", warten=1.0)
            assert s.warte("!!document.querySelector('[data-act=\"pl-neu\"]')", sek=15), "Knopf fehlt"
            assert s.js("typeof window.toastui") == "undefined"
            assert s.klick('[data-act="pl-neu"]') is None
            assert s.warte("!!document.querySelector('#dlg[open] #pl-editor .toastui-editor-ww-container .ProseMirror')",
                           sek=20), "Editor im Dialog fehlt"
            reihe = s.js("[...document.querySelectorAll('link[rel=stylesheet]')].map((l) => l.href.split('?')[0].split('/').pop())")
            assert reihe.index("toastui-editor.min.css") < reihe.index("pruefungen.css"), reihe
            fehler = [f for f in s.b.fehler() if "favicon" not in f]
            assert not fehler, fehler
        finally:
            s.schliessen()


if __name__ == "__main__":
    test_medientypen()
    test_editor_erst_beim_bearbeiten()
    test_produktbild_mittel()
    test_wiki_png_als_webp()
    test_wiki_bildmasse()
    test_im_browser()
    print("ok")
