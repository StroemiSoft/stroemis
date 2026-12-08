"""Audit vom 07.12.2026, Paket „rest“.

A21 – Leitstelle: Die Reiter „Nutzer“ und „Einstellungen“ schalten zwei Flächen derselben Seite. Sie sind jetzt ein
tablist mit Namen, role="tab" mit aria-selected und aria-controls, die Flächen role="tabpanel" mit aria-labelledby;
nur der gewählte Reiter liegt in der Tab-Reihenfolge, Pfeil links/rechts, Pos1 und Ende wählen den Nachbarn (mit
Umlauf) – wie die Reiter der Riegenkarten (Plan Phase 5a).

A3 Rest – Bilder: width und height an den <img> der Vorlagen und der per Skript gezeichneten Listen (Kasten aus dem
CSS, wo es ihn fest gibt, sonst die Maße der Fassung); Kacheln der Karte; Großansichten über S.webMasse. Artikelbilder
der Strömipedia bekommen schmalere Fassungen (400, 1000, 1800 px breit – die Größen, die es schon gibt) über srcset,
der Server legt sie beim ersten Abruf als WebP ab („?b=<Breite>“, images.wiki_webp); ein Bild mit Breite in % bekommt
sein Seitenverhältnis als Stil.

A1 – Packen: Textdateien unter /static/ und /static/material/ gehen mit gzip hinaus, wenn die Anfrage es annimmt
(app/statisch.py – je Datei einmal je Prozess gepackt, im Speicher gehalten); Kopfzeilen, bedingte Anfragen, HEAD,
Range, kleine und schon gepackte Dateien. A19 – die eigenen CSS-Dateien gehen ohne Kommentare und Leerzeilen hinaus;
im Browser sind Zahl und Text der Regeln (CSSOM) dieselben wie in der Quelle.

A18 – Diashow der Anmeldeseite: nach einem Durchlauf endet der Takt, das letzte Bild steht; ein einzelnes Bild und
„Bewegung reduzieren“ stehen von Anfang an.

1. Statisch und am Server (Flask-Testclient). 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung).

Aufruf: python tests/test_audit0712_rest.py
"""
import gzip
import io
import json
import os
import random
import sys
import tempfile
import time

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_smoke import make_app  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BILD = {"Sec-Fetch-Dest": "image", "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8"}
SEITE = {"Sec-Fetch-Dest": "document", "Accept": "text/html,application/xhtml+xml,image/webp,*/*;q=0.8"}


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as f:
        return f.read()


def _admin(tmp):
    app = make_app(tmp)
    c = app.test_client()
    assert c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
    return app, c


def _foto(breite, hoehe, fmt="JPEG", modus="RGB", exif=None):
    """Ein Platzhalterbild mit Körnung – schwer wie ein Foto, gut zu verkleinern."""
    zufall = random.Random(7)
    klein = Image.new("RGB", (max(2, breite // 8), max(2, hoehe // 8)))
    klein.putdata([(zufall.randrange(256), zufall.randrange(256), zufall.randrange(256)) for _ in range(klein.width * klein.height)])
    img = klein.resize((breite, hoehe), Image.Resampling.BICUBIC).convert(modus)
    if modus == "RGBA":
        img.paste((0, 0, 0, 0), (0, 0, breite // 4, hoehe // 4))            # eine durchsichtige Ecke
    buf = io.BytesIO()
    img.save(buf, fmt, **({"quality": 88} if fmt == "JPEG" else {}), **({"exif": exif} if exif else {}))
    return buf.getvalue()


# --- A21 ---------------------------------------------------------------------------------------------------------------

def test_leitstelle_statisch():
    js = lies("app/static/js/admin.js")
    assert 'b.setAttribute("aria-selected", String(an));' in js and "b.tabIndex = an ? 0 : -1;" in js
    assert "{ ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key]" in js
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        _, c = _admin(tmp)
        html = c.get("/leitstelle").text
    assert '<div class="c-tabs reiter-linie" role="tablist" aria-label="Bereiche der Leitstelle">' in html
    assert ('<button type="button" role="tab" id="reiter-nutzer" aria-controls="bereich-nutzer" aria-selected="true" '
            'data-reiter="nutzer" class="sel">Konten</button>') in html
    assert ('<button type="button" role="tab" id="reiter-einstellungen" aria-controls="bereich-einstellungen" '
            'aria-selected="false" tabindex="-1" data-reiter="einstellungen">Einstellungen</button>') in html
    assert '<section id="bereich-nutzer" role="tabpanel" aria-labelledby="reiter-nutzer">' in html
    assert '<section id="bereich-einstellungen" class="hidden" role="tabpanel" aria-labelledby="reiter-einstellungen">' in html
    print("Leitstelle statisch bestanden.")


# Zustand der Reiter: gewählt, in der Tab-Reihenfolge, Fokus, sichtbare Fläche und ihr Name.
REITER = """JSON.stringify((() => {
  const tabs = [...document.querySelectorAll('.leitstelle [role=tablist] [role=tab]')];
  const sel = tabs.filter((t) => t.getAttribute('aria-selected') === 'true');
  const flaechen = [...document.querySelectorAll('.leitstelle [role=tabpanel]')].filter((p) => p.getClientRects().length);
  return { alle: tabs.length, ohneZustand: tabs.filter((t) => !['true', 'false'].includes(t.getAttribute('aria-selected'))).length,
           sel: sel.map((t) => t.id), tabstopp: tabs.filter((t) => t.tabIndex === 0).map((t) => t.id),
           fokus: document.activeElement && document.activeElement.id, markiert: tabs.filter((t) => t.classList.contains('sel')).map((t) => t.id),
           sichtbar: flaechen.map((p) => p.id), name: flaechen.map((p) => p.getAttribute('aria-labelledby')),
           steuert: sel.map((t) => t.getAttribute('aria-controls')), hash: location.hash }; })())"""
PFEILE = {"ArrowRight": ("ArrowRight", 39), "ArrowLeft": ("ArrowLeft", 37), "Home": ("Home", 36), "End": ("End", 35)}


def leitstelle_browser(u):
    s = u.seite_admin(1280, 900)

    def erwarte(name, fokus=True):
        assert s.warte(f"document.querySelector('.leitstelle [role=tab][aria-selected=true]') && "
                       f"document.querySelector('.leitstelle [role=tab][aria-selected=true]').id === 'reiter-{name}'", 5), \
            (name, s.js(REITER))
        z = json.loads(s.js(REITER))
        assert z["alle"] == 2 and z["ohneZustand"] == 0, z
        assert z["sel"] == z["tabstopp"] == z["markiert"] == z["name"] == [f"reiter-{name}"], z
        assert z["sichtbar"] == z["steuert"] == [f"bereich-{name}"], z
        assert z["hash"] == ("" if name == "nutzer" else "#einstellungen"), z
        if fokus:
            assert z["fokus"] == f"reiter-{name}", z

    try:
        s.oeffnen("/leitstelle", warten=0.5)
        if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
            s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
            s.warte("!document.querySelector('.einfuehrung-angebot')", 5)
        erwarte("nutzer", fokus=False)
        s.js("document.getElementById('reiter-nutzer').focus(); true")
        for taste, ziel in (("ArrowRight", "einstellungen"), ("ArrowRight", "nutzer"), ("ArrowLeft", "einstellungen"),
                            ("Home", "nutzer"), ("End", "einstellungen")):
            s.taste(taste, *PFEILE[taste])
            erwarte(ziel)
        assert s.warte("!!document.querySelector('#einst-form details.einst-gruppe')", 10), "Einstellungen nicht geladen"
        # Mit der Maus gewählt: derselbe Zustand.
        assert s.klick("#reiter-nutzer") is None
        erwarte("nutzer", fokus=False)
        # Mit der Adresse geöffnet: „Einstellungen“ ist gewählt, ehe jemand klickt (von einer anderen Seite aus – auf
        # der Leitstelle selbst wäre es nur ein Sprung zur Marke, die Seite lädt nicht neu).
        s.oeffnen("/profil", warten=0.3)
        s.oeffnen("/leitstelle#einstellungen", warten=0.5)
        erwarte("einstellungen", fokus=False)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("Leitstelle im Browser (1280, Maus und Tastatur) bestanden.")


# --- A3 Rest -----------------------------------------------------------------------------------------------------------

def test_bilder_statisch():
    mat = lies("app/material/static/material.js")
    for stueck in ('<img class="mat-ordnerfoto" src="${esc(d.vorschau)}" alt="" width="96" height="96">',
                   '<img class="mat-mini" src="${esc(a.vorschau)}" alt="" width="40" height="40" loading="lazy">',
                   '<img class="mat-mini" src="${esc(x.vorschau)}" alt="" width="40" height="40" loading="lazy">',
                   '<img class="mat-mini" src="${esc(f.vorschau)}" alt="" width="64" height="64">',
                   '<img class="mat-produktbild" src="${esc(p.bild_mittel || p.bild)}" alt="" width="180" height="180">',
                   '<img class="mat-psa-bild" src="${esc(p.vorschau)}" alt="" width="88" height="88">',
                   'alt="Foto zur Meldung" width="72" height="72" loading="lazy">'):
        assert stueck in mat, stueck
    assert mat.count('<img class="mat-mini" src="${esc(p.vorschau)}" alt="" width="40" height="40">') == 2
    assert mat.count('alt="Foto zu ${esc(x.text)}" width="64" height="64">') == 2
    # Die Kästen dazu stehen im CSS – ändert sich dort eine Größe, gehört sie hier nachgezogen.
    css = lies("app/material/static/material.css")
    for regel in (".mat-mini { width: 40px; height: 40px;", ".mat-produktbild { width: 180px; height: 180px;",
                  ".mat-ordnerfoto { display: block; width: 96px; height: 96px;", ".mat-psa-bild { display: block; width: 88px; height: 88px;",
                  ".mat-mangel-fotos .mat-mini { width: 64px; height: 64px;", ".mat-meldung-fotos img { width: 72px; height: 72px;",
                  ".mat-punkt-foto img { width: 64px; height: 64px;", ".mat-vs-bild img { display: block; width: 72px; height: 72px;",
                  ".mat-ue-bild img { width: 56px; height: 56px;", ".mv-bild { flex: 0 0 52px; width: 52px; height: 52px;"):
        assert regel in css, regel
    assert ".mg-bild { flex: 0 0 72px; width: 72px; height: 72px;" in lies("app/material/static/global.css")
    assert 'class="mv-bild" src="${esc(a.vorschau)}" alt="" width="52" height="52" loading="lazy">' in lies("app/material/static/suche.js")
    assert 'class="mg-bild" src="${esc(t.vorschau)}" alt="" width="72" height="72" loading="lazy">' in lies("app/material/static/global.js")
    karte = lies("app/static/js/map.js")
    assert '<img src="${esc(a.cover)}" alt="" width="56" height="56">' in karte
    assert 'width="256" height="256" loading="lazy">' in karte and '${S.webMasse(p.width, p.height)}>' in karte
    assert "L.TileLayer.addInitHook(function () {" in karte and "e.tile.width = g.x; e.tile.height = g.y;" in karte
    riegen = lies("app/static/js/pruefungen.js")
    assert '<img src="${esc(a)}" alt="" width="256" height="256" loading="lazy">' in riegen
    assert '${S.webMasse(m.width, m.height)}>' in riegen
    assert '<img src="${esc(a)}" alt="" width="256" height="256" loading="lazy">' in lies("app/static/js/wiki.js")
    app_css = lies("app/static/css/app.css")
    assert ".lb-img img { width: auto; height: auto; max-width: 100%; max-height: 92vh; object-fit: contain; }" in app_css
    assert ".album-list img, .album-list .noimg { width: 56px; height: 56px;" in app_css
    assert ".locate-banner img { width: 44px; height: 44px;" in app_css
    md = lies("app/static/js/markdown.js")
    assert "const STUFEN = [400, 1000, 1800];" in md and "const LESESPALTE = 690;" in md
    assert "--lesebreite: 690px;" in app_css
    from app import images
    assert images.WIKI_STUFEN == (400, 1000, 1800) == (images.MITTEL_MAX, images.SLIDE_MAX, images.WEB_MAX)
    print("Bilder statisch bestanden.")


def test_maskottchen_masse():
    """Das Zeichen der Kopfleiste trägt Breite und Höhe seiner Datei – angemeldet, auf der Anmeldeseite und ohne Netz."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, c = _admin(tmp)
        datei = app.config["MASKOTTCHEN"]
        assert datei, "Maskottchen fehlt"
        with Image.open(os.path.join(app.static_folder, datei)) as img:
            b, h = img.size
        assert app.config["MASKOTTCHEN_MASSE"] == (b, h)
        masse = f'alt="strömis.de" width="{b}" height="{h}">'
        assert masse in c.get("/").text and masse in app.test_client().get("/login").text
        assert f'alt="" width="{b}" height="{h}">' in app.test_client().get("/offline").text
        assert 'alt="" width="256" height="256">' not in c.get("/profil").text          # ohne Profilbild kein <img>
    print("Maskottchen bestanden.")


def test_wiki_schmalere_fassungen():
    from app import images, medienpflege
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, c = _admin(tmp)
        medien = app.config["MEDIA_DIR"]
        wiki = os.path.join(medien, "wiki")
        os.makedirs(os.path.join(wiki, "alt"), exist_ok=True)
        foto = _foto(2400, 1600)
        frei = _foto(1500, 900, "PNG", "RGBA")
        bewegt = _foto(1200, 800, "GIF")
        for name, daten in (("alt/foto.jpg", foto), ("frei.png", frei), ("bewegt.gif", bewegt)):
            with open(os.path.join(wiki, name), "wb") as fh:
                fh.write(daten)
        # JPEG: jede Stufe als WebP in genau dieser Breite, Seitenverhältnis gewahrt, leichter als das Bild.
        vorher = len(foto)
        for breite in images.WIKI_STUFEN:
            r = c.get(f"/media/wiki/alt/foto.jpg?b={breite}", headers=BILD)
            assert r.status_code == 200 and r.headers["Content-Type"] == "image/webp", (breite, r.headers)
            assert "Accept" in r.headers["Vary"] and "Sec-Fetch-Dest" in r.headers["Vary"], r.headers
            with Image.open(io.BytesIO(r.data)) as img:
                assert img.size == (breite, round(1600 * breite / 2400)), (breite, img.size)
            assert len(r.data) < vorher, (breite, len(r.data), vorher)
            assert os.path.isfile(os.path.join(medien, "wiki_webp", "alt", f"foto.jpg.{breite}.webp"))
        # Durchsichtiges PNG bleibt durchsichtig.
        r = c.get("/media/wiki/frei.png?b=400", headers=BILD)
        with Image.open(io.BytesIO(r.data)) as img:
            assert img.size == (400, 240) and img.mode == "RGBA" and img.getpixel((5, 5))[3] == 0, (img.size, img.mode)
        # Ohne Stufe, mit fremder Breite, mit einer Breite, die das Bild nicht übertrifft: wie bisher (JPEG bleibt JPEG,
        # ein großes PNG kommt in voller Größe als WebP).
        for adresse in ("/media/wiki/alt/foto.jpg", "/media/wiki/alt/foto.jpg?b=401", "/media/wiki/alt/foto.jpg?b=abc",
                        "/media/wiki/alt/foto.jpg?b=-400"):
            r = c.get(adresse, headers=BILD)
            assert r.headers["Content-Type"] == "image/jpeg" and r.data == foto, adresse
        r = c.get("/media/wiki/frei.png?b=1800", headers=BILD)
        with Image.open(io.BytesIO(r.data)) as img:
            assert img.size == (1500, 900), img.size
        assert not os.path.exists(os.path.join(medien, "wiki_webp", "frei.png.1800.webp"))
        # Aufrufen, Herunterladen, ein Browser ohne WebP: das Bild selbst. GIF nie.
        for kopf in (SEITE, {"Sec-Fetch-Dest": "image", "Accept": "image/png,image/*"}, {}):
            r = c.get("/media/wiki/alt/foto.jpg?b=400", headers=kopf)
            assert r.headers["Content-Type"] == "image/jpeg" and r.data == foto, kopf
        r = c.get("/media/wiki/bewegt.gif?b=400", headers=BILD)
        assert r.headers["Content-Type"] == "image/gif" and r.data == bewegt
        # Rechte wie das Bild: ohne Anmeldung zur Anmeldung, aus dem Ordner hinaus nichts.
        anonym = app.test_client().get("/media/wiki/alt/foto.jpg?b=400", headers=BILD)
        assert anonym.status_code == 302 and anonym.headers["Location"].startswith("/login"), anonym.status_code
        assert c.get("/media/wiki/../stroemis.db?b=400", headers=BILD).status_code == 404
        # Ein neueres Bild bekommt eine neue Fassung.
        ziel = os.path.join(medien, "wiki_webp", "alt", "foto.jpg.400.webp")
        alt = os.path.getmtime(ziel)
        os.utime(os.path.join(wiki, "alt/foto.jpg"), (alt + 10, alt + 10))
        assert c.get("/media/wiki/alt/foto.jpg?b=400", headers=BILD).headers["Content-Type"] == "image/webp"
        assert os.path.getmtime(ziel) > alt
        # Medienpflege: Fassungen bleiben, solange ihr Bild liegt – danach fallen alle weg.
        assert medienpflege._webp_waisen(medien) == 0
        os.remove(os.path.join(wiki, "alt/foto.jpg"))
        assert medienpflege._webp_waisen(medien) == len(images.WIKI_STUFEN)
        assert not os.path.exists(ziel) and os.path.isfile(os.path.join(medien, "wiki_webp", "frei.png.400.webp"))
        # Ein Foto, das laut EXIF auf der Seite liegt (nicht über das Hochladen gekommen): Maße und Fassung so, wie der
        # Browser es zeigt – hochkant.
        exif = Image.Exif()
        exif[0x0112] = 6
        with open(os.path.join(wiki, "alt/gedreht.jpg"), "wb") as fh:
            fh.write(_foto(1600, 1200, exif=exif.tobytes()))
        assert images.bildmasse(os.path.join(wiki, "alt/gedreht.jpg")) == (1200, 1600)
        r = c.get("/media/wiki/alt/gedreht.jpg?b=400", headers=BILD)
        with Image.open(io.BytesIO(r.data)) as img:
            assert img.size == (400, 533), img.size
        r = c.post("/api/wiki/pages", json={"title": "Platzhalter gedreht", "content": "# Platzhalter gedreht\n\n![a](/media/wiki/alt/gedreht.jpg)"})
        assert r.status_code == 201 and r.json["page"]["bildmasse"] == {"alt/gedreht.jpg": [1200, 1600]}, r.get_json()
    print("Schmalere Fassungen bestanden.")


# Je Artikelbild: Attribute, gewählte Fassung, Anzeigebreite.
BILDER = """JSON.stringify([...document.querySelectorAll('.wiki-content img')].map((i) => ({
  alt: i.alt, breite: i.getAttribute('width'), hoehe: i.getAttribute('height'), srcset: i.getAttribute('srcset') || '',
  sizes: i.getAttribute('sizes') || '', src: i.getAttribute('src'), gewaehlt: i.currentSrc.replace(location.origin, ''),
  nw: i.naturalWidth, kasten: Math.round(i.getBoundingClientRect().width), verh: i.style.aspectRatio, fertig: i.complete })))"""


def bilder_browser(u):
    wiki = os.path.join(u.app.config["MEDIA_DIR"], "wiki")
    os.makedirs(os.path.join(wiki, "alt"), exist_ok=True)
    for name, daten in (("alt/gross.jpg", _foto(2400, 1600)), ("alt/klein.jpg", _foto(420, 280))):
        with open(os.path.join(wiki, name), "wb") as fh:
            fh.write(daten)
    inhalt = ("# Platzhalter Bildfassungen\n\n![ohne](/media/wiki/alt/gross.jpg)\n\n![schmal](/media/wiki/alt/gross.jpg#w=119)\n\n"
              "![halb](/media/wiki/alt/gross.jpg#w=50%)\n\n![klein](/media/wiki/alt/klein.jpg)\n\n"
              "| A | B | C |\n| --- | --- | --- |\n| Platzhalter | ![zelle](/media/wiki/alt/gross.jpg) | Platzhalter |\n")
    r = u.adm.post("/api/wiki/pages", json={"title": "Platzhalter Bildfassungen", "content": inhalt})
    assert r.status_code == 201, r.get_json()
    slug = r.json["page"]["slug"]
    for breite, hoehe, touch in ((1280, 900, False), (360, 800, True)):
        s = u.seite("wikiverwaltung", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{slug}", warten=1.0)
            assert s.warte("document.querySelectorAll('.wiki-content img').length === 5", 15), "Bilder fehlen"
            # Bis nach unten rollen, damit auch die Bilder weiter unten laden (loading=lazy), dann auf alle warten.
            s.js("document.querySelectorAll('.wiki-content img').forEach((i) => i.scrollIntoView()); true")
            assert s.warte("[...document.querySelectorAll('.wiki-content img')].every((i) => i.complete && i.naturalWidth > 0)", 20), s.js(BILDER)
            b = {x["alt"]: x for x in json.loads(s.js(BILDER))}
            voll = "/media/wiki/alt/gross.jpg?b=400 400w, /media/wiki/alt/gross.jpg?b=1000 1000w, /media/wiki/alt/gross.jpg?b=1800 1800w, /media/wiki/alt/gross.jpg 2400w"
            # Ohne Breite: Maße des Bildes, sizes = gemessene Anzeigebreite, die kleinste Fassung, die sie deckt.
            o = b["ohne"]
            assert (o["breite"], o["hoehe"], o["srcset"]) == ("2400", "1600", voll), o
            assert o["sizes"] == f"{o['kasten']}px" and o["src"] == "/media/wiki/alt/gross.jpg", o
            # (naturalWidth taugt hier nicht als Probe: Mit srcset rechnet der Browser es auf die Anzeigebreite um.)
            erwartet = 400 if o["kasten"] <= 400 else 1000
            assert o["gewaehlt"] == f"/media/wiki/alt/gross.jpg?b={erwartet}", o
            # Breite in px: sizes ist genau sie – 2400 px in 119 px laden jetzt 400 px.
            m = b["schmal"]
            assert (m["breite"], m["hoehe"], m["sizes"], m["srcset"]) == ("119", "79", "119px", voll), m
            assert m["gewaehlt"] == "/media/wiki/alt/gross.jpg?b=400" and m["kasten"] == 119, m
            # Breite in %: Seitenverhältnis als Stil, sizes gemessen.
            h = b["halb"]
            assert h["breite"] == "50%" and h["hoehe"] is None and h["verh"] == "auto 2400 / 1600", h
            assert h["sizes"] == f"{h['kasten']}px" and h["gewaehlt"] == "/media/wiki/alt/gross.jpg?b=400" and h["kasten"] <= 400, h
            # In der Tabelle: gemessen an der Zelle.
            z = b["zelle"]
            assert z["sizes"] == f"{z['kasten']}px" and z["kasten"] < o["kasten"] and z["gewaehlt"] == "/media/wiki/alt/gross.jpg?b=400", z
            # Ein kleines Bild bleibt, wie es ist.
            k = b["klein"]
            assert (k["breite"], k["hoehe"], k["srcset"], k["nw"], k["gewaehlt"]) == ("420", "280", "", 420, "/media/wiki/alt/klein.jpg"), k
            # Die Großansicht zeigt das Bild selbst, nicht die schmale Fassung.
            s.js("document.querySelector('.wiki-content img[alt=schmal]').click(); true")
            assert s.warte("document.querySelector('.md-lightbox img') && document.querySelector('.md-lightbox img').naturalWidth === 2400", 15), \
                s.js("(document.querySelector('.md-lightbox img') || {}).currentSrc")
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()
    print("Artikelbilder im Browser (1280 und 360) bestanden.")


def karte_browser(u):
    """Kacheln der Karte und die Liste der Alben: kein <img> ohne width und height."""
    s = u.seite("redakteur", 1280, 900, angebot=False)
    try:
        s.oeffnen("/ankerplaetze", warten=1.0)
        assert s.warte("document.querySelectorAll('#map img.leaflet-tile').length > 0", 15), "keine Kacheln"
        ohne = s.js("[...document.querySelectorAll('img')].filter((i) => !(i.hasAttribute('width') && i.hasAttribute('height')))"
                    ".map((i) => i.className + ' ' + i.src.slice(0, 80))")
        assert ohne == [], ohne
        assert s.js("(() => { const t = document.querySelector('#map img.leaflet-tile'); return [t.getAttribute('width'), t.style.width]; })()") == ["256", "256px"]
    finally:
        s.schliessen()
    print("Karte im Browser bestanden.")


# --- A1 und A19 --------------------------------------------------------------------------------------------------------

LANG = "public, max-age=31536000, immutable"
GZIP = {"Accept-Encoding": "gzip, deflate, br, zstd"}
EIGENES_CSS = (("static", "css/app.css", "app/static/css/app.css"), ("static", "css/pruefungen.css", "app/static/css/pruefungen.css"),
               ("material.static", "material.css", "app/material/static/material.css"),
               ("material.static", "freigaben.css", "app/material/static/freigaben.css"),
               ("material.static", "global.css", "app/material/static/global.css"))


def test_css_ohne_kommentare():
    from app.statisch import css_ohne_kommentare as ohne
    # Kommentare und Leerzeilen weg, sonst Zeichen für Zeichen.
    assert ohne("/* Kopf */\n\na { color: red; }  /* hinten */\n\n\n/* mehr\n   Zeilen */\nb { margin: 0; }\n") == \
        "a { color: red; }\nb { margin: 0; }\n"
    # Zeichenketten und url(…) bleiben, auch mit „/*“ darin; maskierte Anführungszeichen beenden nichts.
    for bleibt in ('a::before { content: "/* kein Kommentar */"; }', "a::before { content: '/* \\' */'; }",
                   "a { background: url(data:image/svg+xml;utf8,<svg/*x*/>); }", 'a { background: url( "b/*c*/d.png" ); }',
                   "a { background: URL(e/*f.png); }", "@font-face { unicode-range: U+0000-00FF; }",
                   "a { width: calc(100% / 3); }"):
        assert ohne(bleibt) == bleibt, bleibt
    # Ein Kommentar zwischen zwei Wörtern lässt sie nicht zusammenwachsen; am Rand von Leerraum bleibt nichts stehen.
    assert ohne("a { margin: 1px/**/2px; }") == "a { margin: 1px 2px; }"
    assert ohne("a { margin: 1px /* x */ 2px; }") == "a { margin: 1px  2px; }"
    # Nicht geschlossen: bis zum Ende weg, kein Fehler. Leerer Text bleibt leer.
    assert ohne("a { b: c; }\n/* offen") == "a { b: c; }\n" and ohne("") == ""
    # Eine Zeichenkette über ein Zeilenende (mit Rückstrich): Die Zeilen bleiben dann, wie sie sind.
    mehr = 'a::after { content: "eins \\\n\n zwei"; }\n\n/* weg */\nb { c: d; }\n'
    assert ohne(mehr) == 'a::after { content: "eins \\\n\n zwei"; }\n\n\nb { c: d; }\n'
    # Die eigenen Dateien: kein Kommentar bleibt, jede Zeile der gekürzten Fassung steht so in der Quelle, Klammern gleich.
    gespart = 0
    for _, _, quelle in EIGENES_CSS:
        text = lies(quelle)
        kurz = ohne(text)
        assert "/*" not in kurz and "*/" not in kurz and "\n\n" not in kurz, quelle
        for zeichen in "{}();":
            assert kurz.count(zeichen) <= text.count(zeichen), (quelle, zeichen)
        assert kurz.count("{") == kurz.count("}"), quelle
        assert len(kurz) < len(text), quelle
        gespart += len(text.encode()) - len(kurz.encode())
    assert gespart > 150_000, gespart
    print("CSS ohne Kommentare bestanden.")


def test_statisch_gepackt():
    from app import statisch
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, c = _admin(tmp)
        with app.test_request_context():
            from flask import url_for
            css = url_for("static", filename="css/app.css")
            js = url_for("material.static", filename="material.js")
        quelle_css = lies("app/static/css/app.css")
        kurz = statisch.css_ohne_kommentare(quelle_css).encode()
        with open(os.path.join(WURZEL, "app/material/static/material.js"), "rb") as fh:
            quelle_js = fh.read()
        etags = set()
        for url, erwartet, typ, zusatz in ((css, kurz, "text/css; charset=utf-8", "ohne"), (js, quelle_js, "text/javascript; charset=utf-8", "")):
            # Gepackt: Kopfzeilen, Länge, Inhalt; ein Jahr haltbar nur mit dem aktuellen Stempel.
            r = c.get(url, headers=GZIP)
            assert r.status_code == 200 and r.headers["Content-Encoding"] == "gzip", (url, r.headers)
            assert r.headers["Content-Type"] == typ and "Accept-Encoding" in r.headers["Vary"], r.headers
            assert int(r.headers["Content-Length"]) == len(r.data) and r.headers["Accept-Ranges"] == "none", r.headers
            assert gzip.decompress(r.data) == erwartet, url
            assert len(r.data) < len(erwartet) * 0.4, (url, len(r.data), len(erwartet))
            assert r.headers["Cache-Control"] == LANG, r.headers
            gepackt_etag = r.headers["ETag"]
            assert gepackt_etag.endswith(('-ohne-gzip"' if zusatz else '-gzip"')), gepackt_etag
            assert c.get(url.split("?")[0], headers=GZIP).headers["Cache-Control"] == "no-cache"
            assert c.get(url.split("?")[0] + "?v=0123456789", headers=GZIP).headers["Cache-Control"] == "no-cache"
            # Zweiter Abruf: dieselben Bytes aus dem Speicher.
            assert c.get(url, headers=GZIP).data == r.data
            # Ungepackt (kein Accept-Encoding, nur andere Verfahren, gzip abgelehnt): der Inhalt selbst, Vary trotzdem.
            for kopf in ({}, {"Accept-Encoding": "br, zstd"}, {"Accept-Encoding": "gzip;q=0, identity"}):
                u = c.get(url, headers=kopf)
                assert u.status_code == 200 and "Content-Encoding" not in u.headers and u.data == erwartet, (url, kopf, u.headers)
                assert "Accept-Encoding" in u.headers["Vary"] and u.headers["Content-Type"] == typ, u.headers
                assert int(u.headers["Content-Length"]) == len(erwartet) and u.headers["Cache-Control"] == LANG, u.headers
            assert c.get(url, headers={"Accept-Encoding": "*"}).headers.get("Content-Encoding") == "gzip"
            # Jede Fassung hat ihren ETag; die Nachfrage damit gibt 304 mit Vary und derselben Haltbarkeit – mit dem
            # ETag der anderen Fassung kommt der Inhalt.
            ungepackt_etag = u.headers["ETag"]
            assert ungepackt_etag != gepackt_etag, (ungepackt_etag, gepackt_etag)
            etags.update((ungepackt_etag, gepackt_etag))
            for kopf, etag in ((GZIP, gepackt_etag), ({}, ungepackt_etag)):
                n = c.get(url, headers=dict(kopf, **{"If-None-Match": etag}))
                assert n.status_code == 304 and n.data == b"" and n.headers["ETag"] == etag, (url, n.status_code, n.headers)
                assert "Accept-Encoding" in n.headers["Vary"] and n.headers["Cache-Control"] == LANG, n.headers
                assert "Content-Encoding" not in n.headers, n.headers
            # (Umgekehrt darf 304 kommen: Wer die ungepackte Datei schon hat, behält sie – ihr ETag ist der der Datei.)
            assert c.get(url, headers={"If-None-Match": gepackt_etag}).status_code == 200
            # HEAD: dieselben Kopfzeilen wie GET, kein Inhalt.
            h = c.head(url, headers=GZIP)
            assert h.status_code == 200 and h.data == b"" and h.headers["Content-Encoding"] == "gzip", h.headers
            assert h.headers["Content-Length"] == r.headers["Content-Length"] and h.headers["ETag"] == gepackt_etag, h.headers
            # Range: ein Stück der Datei selbst, ungepackt.
            t = c.get(url, headers=dict(GZIP, Range="bytes=0-99"))
            assert t.status_code == 206 and "Content-Encoding" not in t.headers and len(t.data) == 100, (t.status_code, t.headers)
        assert len(etags) == 4, etags
        # Nie gepackt: schon gepackte Formate und sehr kleine Dateien (die kleine Textdatei trägt aber Vary).
        bild = c.get("/static/" + app.config["MASKOTTCHEN"], headers=GZIP)
        assert bild.status_code == 200 and "Content-Encoding" not in bild.headers and "Accept-Encoding" not in bild.headers.get("Vary", ""), bild.headers
        assert bild.headers["Accept-Ranges"] == "bytes"
        klein = c.get("/static/img/favicon.svg", headers=GZIP)
        assert os.path.getsize(os.path.join(WURZEL, "app/static/img/favicon.svg")) < statisch.KLEIN
        assert klein.status_code == 200 and "Content-Encoding" not in klein.headers and "Accept-Encoding" in klein.headers["Vary"]
        assert c.get("/static/css/gibt-es-nicht.css", headers=GZIP).status_code == 404
        # Andere Antworten bleiben, wie sie sind: Seiten und die Schnittstelle packt die App nicht.
        for url in ("/login", "/api/me", "/manifest.webmanifest"):
            assert "Content-Encoding" not in c.get(url, headers=GZIP).headers, url
        # Eine Übungsseite der Einführung behält „no-store“ – auch gepackt.
        r = c.get(css, headers=dict(GZIP, Referer="http://localhost/materialablage?uebung=grund"))
        assert r.status_code == 200 and r.headers.get("Content-Encoding") == "gzip", r.headers
        normal = c.get("/materialablage?uebung=grund", headers=GZIP)
        assert normal.headers["Cache-Control"] == "no-store" and "Content-Encoding" not in normal.headers, normal.headers
    # Der Speicher folgt der Datei; vendor/ wird gepackt, aber nicht gekürzt; Fremdes und Fehlendes hat keine Fassung.
    with tempfile.TemporaryDirectory() as ordner:
        os.makedirs(os.path.join(ordner, "vendor"))
        text = "/* Kommentar */\n" + "a { color: red; }\n" * 200
        for name in ("eigen.css", "vendor/fremd.css"):
            with open(os.path.join(ordner, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        ohne, gepackt = statisch.fassung(ordner, "eigen.css")
        assert ohne == ("a { color: red; }\n" * 200).encode() and gzip.decompress(gepackt) == ohne
        assert statisch.fassung(ordner, "eigen.css")[1] is gepackt, "nicht aus dem Speicher"
        fremd = statisch.fassung(ordner, "vendor/fremd.css")
        assert fremd[0] is None and gzip.decompress(fremd[1]) == text.encode()
        time.sleep(0.01)
        with open(os.path.join(ordner, "eigen.css"), "w", encoding="utf-8") as fh:
            fh.write("b { margin: 0; }\n" * 300)
        st = os.stat(os.path.join(ordner, "eigen.css"))
        os.utime(os.path.join(ordner, "eigen.css"), ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))
        assert gzip.decompress(statisch.fassung(ordner, "eigen.css")[1]) == ("b { margin: 0; }\n" * 300).encode()
        with open(os.path.join(ordner, "latin.css"), "wb") as fh:
            fh.write(("/* ü */ a { b: c; }\n" * 100).encode("latin-1"))
        latin = statisch.fassung(ordner, "latin.css")
        assert latin[0] is None and gzip.decompress(latin[1]) == ("/* ü */ a { b: c; }\n" * 100).encode("latin-1")
        for name in ("fehlt.css", "../eigen.css", "", "bild.png"):
            assert statisch.fassung(ordner, name) == (None, None), name
        assert statisch.fassung(None, "eigen.css") == (None, None)
    print("Statische Dateien gepackt bestanden.")


# Alle Regeln eines Stylesheets als Text, verschachtelte (@media, @container, @supports, @layer) eingeschlossen.
REGELN = """(async () => {
  const flach = (regeln, aus) => { for (const r of regeln) { aus.push(r.cssText); } return aus; };
  const zaehlen = (regeln) => [...regeln].reduce((n, r) => n + 1 + (r.cssRules ? zaehlen(r.cssRules) : 0), 0);
  const lesen = (text) => { const b = new CSSStyleSheet(); b.replaceSync(text); return b.cssRules; };
  const geliefert = await (await fetch(%s, { cache: 'reload' })).text();
  const a = lesen(%s), b = lesen(geliefert);
  const ta = flach(a, []), tb = flach(b, []);
  return JSON.stringify({ oben: [ta.length, tb.length], alle: [zaehlen(a), zaehlen(b)],
                          gleich: ta.length === tb.length && ta.every((t, i) => t === tb[i]),
                          erste: ta.findIndex((t, i) => t !== tb[i]), kommentar: geliefert.includes('/*'), laenge: geliefert.length });
})()"""


def statisch_browser(u):
    """Chromium: Die eigenen CSS-Dateien kommen gepackt und ohne Kommentare – und ergeben dieselben Regeln wie die Quelle."""
    s = u.seite("matverwaltung", 1280, 900, angebot=False)
    try:
        s.oeffnen("/materialablage", warten=1.0)
        assert s.warte("document.readyState === 'complete'", 15)
        with u.app.test_request_context():
            from flask import url_for
            adressen = [(url_for(endpunkt, filename=name), quelle) for endpunkt, name, quelle in EIGENES_CSS]
        for adresse, quelle in adressen:
            text = lies(quelle)
            z = json.loads(s.js(REGELN % (json.dumps(adresse), json.dumps(text))))
            assert z["gleich"] and z["oben"][0] == z["oben"][1] > 0 and z["alle"][0] == z["alle"][1], (quelle, z)
            assert not z["kommentar"] and z["laenge"] < len(text), (quelle, z)
        # Die Seite selbst hat app.css, material.css und material.js gepackt geladen (übertragen deutlich weniger als
        # entpackt) – und die Regeln greifen (Kopfleiste rot).
        lasten = json.loads(s.js("JSON.stringify(performance.getEntriesByType('resource').filter((e) => /\\/static\\/.*\\.(css|js)(\\?|$)/.test(e.name))"
                                 ".map((e) => [e.name.replace(location.origin, '').split('?')[0], e.encodedBodySize, e.decodedBodySize]))"))
        gross = {name: (kodiert, entpackt) for name, kodiert, entpackt in lasten if entpackt >= 4096}
        for name in ("/static/css/app.css", "/static/material/material.css", "/static/material/material.js"):
            assert name in gross and 0 < gross[name][0] < gross[name][1] * 0.4, (name, gross.get(name))
        assert all(kodiert < entpackt for kodiert, entpackt in gross.values()), gross
        assert s.js("getComputedStyle(document.querySelector('header')).backgroundColor") == "rgb(227, 6, 19)"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("Gepackt und ohne Kommentare im Browser bestanden.")


# --- A18 ---------------------------------------------------------------------------------------------------------------

def test_diashow_statisch():
    js = lies("app/static/js/auth.js")
    show = js[js.index("/* Slideshow auf der Anmeldeseite"):]
    assert "const TAKT = 9000;" in show and "takt = setInterval(next, TAKT);" in show
    assert "if (i >= images.length) { anhalten(); return; }" in show and "clearInterval(takt);" in show
    assert 'const ruhig = window.matchMedia("(prefers-reduced-motion: reduce)").matches;' in show
    assert ".slideshow.steht .slide { animation-play-state: paused; }" in lies("app/static/css/app.css")
    print("Diashow statisch bestanden.")


# Vor dem Skript der Seite: Der Takt von 9 s läuft im Test in 700 ms (die Uhr der Seite, nicht ihr Code); dazu, welche
# Takte laufen und welche Bilder die Diashow nacheinander zeigt.
UHR = """(() => {
  const an = window.setInterval, aus = window.clearInterval;
  window.__takte = new Set(); window.__bilder = [];
  window.setInterval = (f, ms, ...rest) => { const id = an(f, ms === 9000 ? 700 : ms, ...rest); if (ms === 9000) window.__takte.add(id); return id; };
  window.clearInterval = (id) => { window.__takte.delete(id); return aus(id); };
  document.addEventListener('DOMContentLoaded', () => {
    const box = document.getElementById('slideshow');
    if (!box) return;
    new MutationObserver((liste) => liste.forEach((m) => {
      const bild = m.target.style.backgroundImage;
      if (m.target.classList.contains('slide') && bild && window.__bilder[window.__bilder.length - 1] !== bild) window.__bilder.push(bild);
    })).observe(box, { subtree: true, attributes: true, attributeFilter: ['style'] });
  });
})()"""
DIASHOW = """JSON.stringify((() => {
  const box = document.getElementById('slideshow');
  const gezeigt = box.querySelector('.slide.show');
  return { an: box.classList.contains('on'), steht: box.classList.contains('steht'), bilder: window.__bilder.length,
           verschieden: new Set(window.__bilder).size, takte: window.__takte.size,
           wandert: gezeigt ? /pan-[ab]/.test(gezeigt.className) : null,
           zustand: gezeigt ? getComputedStyle(gezeigt).animationPlayState : null,
           laeuft: document.getAnimations().filter((a) => a instanceof CSSAnimation && a.playState === 'running').length }; })())"""


def diashow_browser(u):
    from test_smoke import H
    r = u.adm.post("/api/albums", json={"title": "Platzhalter Diashow", "category": "seil"})
    assert r.status_code == 201, r.get_json()
    aid = r.json["album"]["id"]
    r = u.adm.post(f"/api/albums/{aid}/photos", data={"files": [(io.BytesIO(_foto(320 + 20 * i, 240)), f"{i}.jpg") for i in range(3)]},
                   headers=H, content_type="multipart/form-data")
    assert r.status_code == 201 and len(r.json["photos"]) == 3, r.get_json()
    fotos = [p["id"] for p in r.json["photos"]]

    def anmeldeseite(ruhig=False):
        s = u.seite("mitglied", 1280, 900, angebot=False)
        s.b.rufen("Network.clearBrowserCookies")                      # die Anmeldeseite sieht nur, wer nicht angemeldet ist
        s.b.rufen("Page.addScriptToEvaluateOnNewDocument", source=UHR)
        if ruhig:
            s.b.rufen("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
        s.oeffnen("/login", warten=0.3)
        assert s.warte("document.getElementById('slideshow') && document.getElementById('slideshow').classList.contains('on')", 15), \
            "Diashow startet nicht"
        return s

    def zustand(s):
        return json.loads(s.js(DIASHOW))

    # Drei Bilder: jedes einmal, dann endet der Takt, und das letzte steht.
    s = anmeldeseite()
    try:
        assert s.warte("window.__bilder.length >= 1 && !!document.querySelector('#slideshow .slide.show')", 10), zustand(s)
        z = zustand(s)
        assert z["wandert"] and z["zustand"] == "running" and z["takte"] == 1 and not z["steht"], z
        assert s.warte("document.getElementById('slideshow').classList.contains('steht')", 15), zustand(s)
        z = zustand(s)
        assert z["bilder"] == z["verschieden"] == 3 and z["takte"] == 0, z
        assert z["zustand"] == "paused" and z["laeuft"] == 0, z
        # Mehrere Takte später: kein weiteres Bild, nichts bewegt sich.
        s.b.warten(1.6)
        assert zustand(s) == z, (zustand(s), z)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # „Bewegung reduzieren“: ein stehendes Bild von Anfang an (vorher blieb die Fläche leer), kein Takt.
    s = anmeldeseite(ruhig=True)
    try:
        assert s.warte("window.__bilder.length >= 1 && !!document.querySelector('#slideshow .slide.show')", 10), zustand(s)
        s.b.warten(1.6)
        z = zustand(s)
        assert z["steht"] and z["bilder"] == 1 and z["takte"] == 0 and z["wandert"] is False and z["laeuft"] == 0, z
        geladen = s.js("performance.getEntriesByType('resource').filter((e) => e.name.includes('/media/slide/')).length")
        assert geladen == 1, geladen
    finally:
        s.schliessen()
    # Nur ein Bild: Es steht, nichts bewegt sich.
    for pid in fotos[1:]:
        assert u.adm.delete(f"/api/photos/{pid}", headers=H).status_code == 200
    s = anmeldeseite()
    try:
        assert s.warte("window.__bilder.length >= 1 && !!document.querySelector('#slideshow .slide.show')", 10), zustand(s)
        s.b.warten(1.6)
        z = zustand(s)
        assert z["steht"] and z["bilder"] == 1 and z["takte"] == 0 and z["wandert"] is False and z["laeuft"] == 0, z
    finally:
        s.schliessen()
    print("Diashow im Browser bestanden.")


def test_browser():
    from einfuehrung_browser import Seite, Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return

    class Admin(Seite):
        """Die Leitstelle braucht die Plattform-Verwaltung (admin@example.org aus make_app)."""
        def __init__(self, u, breite, hoehe, touch):
            import einfuehrung_browser as eb
            alt = eb.mail, eb.PASSWORT
            eb.mail, eb.PASSWORT = (lambda _r: "admin@example.org"), "geheim123"
            try:
                super().__init__(u, "admin", breite, hoehe, touch)
            finally:
                eb.mail, eb.PASSWORT = alt

    with Umgebung() as u:
        def seite_admin(breite, hoehe, touch=False):
            s = Admin(u, breite, hoehe, touch)
            u.seiten.append(s)
            return s
        u.seite_admin = seite_admin
        leitstelle_browser(u)
        bilder_browser(u)
        karte_browser(u)
        statisch_browser(u)
        diashow_browser(u)


if __name__ == "__main__":
    test_leitstelle_statisch()
    test_bilder_statisch()
    test_maskottchen_masse()
    test_wiki_schmalere_fassungen()
    test_css_ohne_kommentare()
    test_statisch_gepackt()
    test_diashow_statisch()
    test_browser()
    print("Audit 07.12.2026, Paket rest: alles bestanden.")
