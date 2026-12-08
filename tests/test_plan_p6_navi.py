"""Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „Kopfleiste, Startseite, Leitstelle, Ankerplätze,
Auslieferung“:  python tests/test_plan_p6_navi.py  oder  pytest tests/test_plan_p6_navi.py

P2
C6  Der aktive Punkt der Hauptnavigation und der markierte Reiter der Materialablage tragen aria-current="page".
B2  Ankerplätze: Die zugeklappte Leiste ist inert, aria-hidden und unsichtbar – kein Tab-Stopp darin, der Kartenrahmen
    rollt nicht zur Seite; offen ist sie bedienbar, der Fokus steht auf ihrer Überschrift.
BN2 Marken, deren Mitte unter der offenen Leiste liegt, sind inert; nach dem Schließen wieder bedienbar.
F8  Filter der Ankerplätze neben der offenen Leiste (673 und 768 px, Touch): 44 px hoch in einer Zeile, die rollt;
    „Alben“ steht nicht unter der Leiste.
F6  „Neu und geändert“ am Telefon: Titel in der ersten Zeile, Modul und Zeit darunter.

P3 und Zusatz
C9 = B9   Großansicht der Ankerplätze heißt wie ihr Bild; nach dem Schließen steht der Fokus auf dem Vorschaubild.
B10       Mausziele: Kästchenzeilen im Dialog 24 px, „Standort verwenden“ ≥ 24 px, Kontaktzeilen und Fuß-Adressen
          untereinander mindestens 24 px auseinander (auch bei 320 px).
C11 = B8  Kopfleisten-Knöpfe geöffnet auf --rot-dunkel (Weiß darauf ≥ 7 : 1), Hinweisseite ohne Netz ohne Deckkraft,
          Klappzeile überfahren in --rot-auf-flaeche.
C12       Anmeldung: aria-invalid an beiden Feldern nach einem Fehlversuch; Kopfzelle „Aktionen“ in der Leitstelle.
C13 = B14 Der Seitenfuß steht auf kurzen Seiten von Anfang an am unteren Fensterrand.
F10       Seitenmenüs in der Farbe der Kopfleisten-Menüs (Anthrazit).
F12, F13, F28, F31  Leitstelle: „Konto“ statt „Nutzer“, „in den Ankerplätzen die Alben ansehen“, Stufe „kein Zugriff“
          ausgeschrieben, „Inhalte“ als eine Zahl und „Bearbeiten“/„Mehr“ nebeneinander.
F25       Das Suchfeld, in das „/“ springt, trägt am Rechner den Hinweis (title, aria-keyshortcuts).
F27       Modulkacheln der Startseite in der Reihenfolge der Kopfleiste, eine Kante.
B17       Eine Info öffnet nach oben, wenn sie unter den Fensterrand ragte.
Zusatz 4  Strict-Transport-Security nur über HTTPS, einmal, ohne includeSubDomains und preload.

1. Statisch: Vorlagen, Skripte, CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung). Gewartet wird auf
Zustände, nicht auf feste Zeiten. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"X-Requested-With": "XMLHttpRequest"}
LANG = "Platzhalter: Rechte in den Riegenkarten"      # 39 Zeichen – neben Modul und Zeit passte er bei 360 px nicht


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def ohne_kommentare(js):
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    return re.sub(r"(?m)(^|\s)//[^\n]*", r"\1", js)


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    basis = lies("app/templates/base.html")
    # C6: jede Stelle, die „active“ an einen Link der Hauptnavigation setzt, setzt auch aria-current.
    aktiv = re.findall(r"""<a href="[^"]+" class="\{% if active == '(\w+)' %\}active\{% endif %\}"([^>]*)>""", basis)
    assert [a for a, _ in aktiv] == ["wiki", "map", "pruefungen", "material", "meine_psa", "admin", "profile"], aktiv
    for name, rest in aktiv:
        assert rest == "{%% if active == '%s' %%} aria-current=\"page\"{%% endif %%}" % name, (name, rest)
    mat = lies("app/material/static/material.js")
    assert 'if (an) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");' in mat
    # B2: Die Leiste steht zugeklappt im HTML; nur panelAuf klappt sie auf und zu.
    assert '<aside class="panel" id="panel" inert aria-hidden="true">' in lies("app/templates/index.html")
    karte = ohne_kommentare(lies("app/static/js/map.js"))
    assert 'panel.classList.add("open")' not in karte and 'panel.classList.remove("open")' not in karte
    assert karte.count('panel.classList.toggle("open", an);') == 1 and karte.count("panelAuf(") == 5
    css = lies("app/static/css/app.css")
    m = re.search(r"(?m)^\.panel \{([^}]*)\}", css)
    assert m and "visibility: hidden;" in m.group(1) and "transition: transform .2s ease-out, visibility 0s .2s;" in m.group(1)
    assert ".panel.open { transform: translateX(0); visibility: visible; transition: transform .2s ease-out; }" in css
    # F8: Die Randhinweise der Filterzeile gelten in jeder Breite (einmal, nicht mehr nur in der Telefon-Regel).
    assert css.count(".karten-filter.rollt-rechts {") == 1 and css.count(".karten-filter.rollt-links.rollt-rechts {") == 1
    assert ".map-shell:has(.panel.open) .map-tools .chip { flex: none; white-space: nowrap; }" in css
    # F6: zweizeilig nur im schmalen Container der Startseite.
    assert re.search(r"@container start \(max-width: 480px\) \{\s*\.start-liste li > a \{ flex-direction: column;", css)
    # C11 = B8: keine aufgehellte Fläche mehr in der Kopfleiste; Hinweisseite ohne Netz ohne Deckkraft am Zusatz.
    assert "rgba(255,255,255,.12)" not in css and "rgba(255,255,255,.16)" not in css
    assert '.nav-mehr-knopf[aria-expanded="true"], .nav-profil-knopf[aria-expanded="true"] { background: var(--rot-dunkel); }' in css
    offline = lies("app/templates/offline.html")
    assert ".bauchbinde .name small { display: block; font-weight: 400; font-size: .74rem; }" in offline
    assert "details.accordion > summary:hover { color: var(--schwarz); }" in css   # nicht rot (Maßnahmenplan 08.12.2026)
    # C9: Der Dialog verweist auf die Überschrift, die map.js in beiden Fassungen (Ansicht, Formular) zeichnet.
    assert '<dialog id="lightbox" class="lightbox" aria-labelledby="lb-titel">' in lies("app/templates/index.html")
    assert karte.count('<h2 id="lb-titel">') == 2
    # C12: keine leere Kopfzelle; aria-invalid an beiden Anmeldefeldern, weg bei der nächsten Eingabe.
    admin_html = re.sub(r"(?s)\{#.*?#\}|<!--.*?-->", "", lies("app/templates/admin.html"))
    assert '<th scope="col"></th>' not in admin_html and '<th scope="col"><span class="nur-vorlesen">Aktionen</span></th>' in admin_html
    auth = lies("app/static/js/auth.js")
    assert '[form.email, form.password].forEach((f) => f.setAttribute("aria-invalid", "true"));' in auth
    assert '[fLogin.email, fLogin.password].forEach((f) => f.removeAttribute("aria-invalid"));' in auth
    # F12, F13, F28: Wörter der Leitstelle – in Vorlage und Skript (ohne Kommentare) kein „Nutzer“ und kein „Spots“ mehr.
    admin_js = ohne_kommentare(lies("app/static/js/admin.js"))
    for wort in ("Nutzer", "Spots", "„–“ heißt", "Ohne Zugriff (–)"):
        assert wort not in admin_html and wort not in admin_js, wort
    assert 'const STUFEN = [[ST.kein, "kein Zugriff"], [ST.mitglied, "Mitglied"]' in admin_js
    assert '{% if modul.name.karte.endswith("e") %}n{% endif %} die Alben ansehen' in admin_html
    # F10: eine Menüfarbe.
    m = re.search(r":is\(\.menue-liste, \.mat-menue-liste, \.zeilenmenue-liste, \.menue-schwebend, \.tree-menu\) > :is\(a, button\) \{ display: block;([^}]*)\}", css)
    assert m and "color: var(--anthrazit);" in m.group(1) and "font-weight: 600;" in m.group(1) and "var(--rot)" not in m.group(1)
    # F27: Reihenfolge des Servers, eine Kante.
    start = lies("app/static/js/start.js")
    assert "mitZahlen" not in start and "d.kacheln.map((k) => (k.zeilen.length ? kachelHtml(k) : kompaktHtml(k))).join(\"\")" in start
    assert "border-top: 4px solid var(--linie)" not in css
    # C13: Mindesthöhe der Seite aus Kopfleiste und Fuß.
    assert "main.page { min-height: calc(100vh - var(--kopf-hoehe) - var(--fuss-hoehe));" in css and "--fuss-hoehe: 45px;" in css
    # B10: Regeln nur für die Maus.
    assert "label.inline, dialog details > summary { min-height: 24px; }" in css
    print("Statisch bestanden.")


def test_hsts():
    """Zusatz 4: Der Kopf steht nur auf Antworten zu HTTPS-Anfragen (direkt oder hinter dem Proxy mit X-Forwarded-Proto),
    genau einmal, ein Jahr, ohne includeSubDomains und preload – auf Seiten, Schnittstelle und statischen Dateien."""
    import tempfile
    from test_material import make_app
    with tempfile.TemporaryDirectory() as tmp:
        c = make_app(tmp).test_client()
        for pfad in ("/login", "/api/me", "/static/css/app.css", "/gibt-es-nicht"):
            assert c.get(pfad).headers.getlist("Strict-Transport-Security") == [], pfad
            for r in (c.get(pfad, base_url="https://localhost"), c.get(pfad, headers={"X-Forwarded-Proto": "https"})):
                assert r.headers.getlist("Strict-Transport-Security") == ["max-age=31536000"], (pfad, r.headers)
        # Über HTTP hinter dem Proxy (X-Forwarded-Proto: http) bleibt er weg.
        assert "Strict-Transport-Security" not in c.get("/login", headers={"X-Forwarded-Proto": "http"}).headers
    readme = lies("README.md")
    assert "Strict-Transport-Security: max-age=31536000" in readme and "includeSubDomains" in readme
    print("HSTS bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def fehlerfrei(s, wo):
    s.sammeln()
    assert not s.fehler, (wo, s.fehler)
    assert not s.js("document.documentElement.scrollWidth > innerWidth"), (wo, "waagerechter Bildlauf")


def angebot_weg(s):
    """Das Angebot der Einführung schließen, falls es kommt – und warten, bis seine Leiste unten weg ist."""
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
    assert da(s, "!document.querySelector('#einf-nicht-jetzt') && !document.documentElement.classList.contains('fuehrung-leiste')", 5)


def jpeg(farbe=(30, 120, 200)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (200, 150), farbe).save(buf, "JPEG")
    buf.seek(0)
    return buf


def aufbauen(u):
    """Drei Platzhalter-Alben (je Art eins) mit je einem Bild mit Position – das erste mit Ansprechpartner (Telefon und
    E-Mail als Links in der Leiste); eine Seite der Strömipedia mit langem Titel."""
    ids = []
    for i, art in enumerate(("seil", "wasser", "sonstiges")):
        angaben = {"title": f"Platzhalter-Album {i + 1}", "category": art}
        if i == 0:
            angaben.update({"contact_name": "Platzhalter Person", "contact_phone": "0000 000000",
                            "contact_email": "platzhalter@example.invalid"})
        r = u.adm.post("/api/albums", json=angaben)
        assert r.status_code == 201, r.get_json()
        ids.append(r.json["album"]["id"])
        r = u.adm.post(f"/api/albums/{ids[-1]}/photos", data={"files": (jpeg(), "platzhalter.jpg")},
                       content_type="multipart/form-data", headers=H)
        assert r.status_code == 201, r.get_json()
        assert u.adm.put(f"/api/photos/{r.json['photos'][0]['id']}", json={"lat": 50.0 + i, "lon": 7.0 + 2 * i}).status_code == 200
    r = u.adm.post("/api/wiki/pages", json={"title": LANG, "content": "Platzhalter", "parent_id": None})
    assert r.status_code == 201, r.get_json()
    return {"alben": ids}


AKTIV = ("[...document.querySelectorAll('header.bauchbinde .nav a[aria-current], header.bauchbinde .nav button[aria-current]')]"
         ".map((e) => [e.textContent.trim(), e.getAttribute('aria-current'), e.classList.contains('active')])")
REITER = "[...document.querySelectorAll('.mat-nav a')].filter((a) => a.classList.contains('aktiv') || a.hasAttribute('aria-current')).map((a) => [a.textContent.trim(), a.getAttribute('aria-current'), a.classList.contains('aktiv')])"


def aktive_seite(u):
    """C6: Hauptnavigation (Plattform-Verwaltung sieht alle Module) und Reiter der Materialablage."""
    s = u.seite_admin(1280, 900)
    try:
        for pfad, name in (("/stroemipedia", "Strömipedia"), ("/ankerplaetze", "Ankerplätze"), ("/riegenkarten", "Riegenkarten"),
                           ("/materialablage", "Materialablage"), ("/leitstelle", "Leitstelle"), ("/profil", "Profil")):
            s.oeffnen(pfad, warten=0.5)
            assert da(s, "document.querySelector('header.bauchbinde .nav')")
            assert s.js(AKTIV) == [[name, "page", True]], (pfad, s.js(AKTIV))
        # Startseite: kein Punkt aktiv (hierher führt das Logo).
        s.oeffnen("/", warten=0.5)
        assert da(s, "document.querySelector('header.bauchbinde .nav')") and s.js(AKTIV) == [], s.js(AKTIV)
        # Reiter der Materialablage: genau der markierte; die Lebensdauer markiert keinen (F54).
        for pfad, name in (("/materialablage", "Übersicht"), ("/materialablage/pruefungen", "Prüfungen"),
                           ("/materialablage/bestand", "Bestand"), ("/materialablage/katalog", "Katalog"),
                           ("/materialablage/katalog/formulare", "Prüfformulare")):
            s.oeffnen(pfad, warten=0.5)
            assert da(s, "document.querySelector('.mat-nav a.aktiv')", 15), pfad
            assert s.js(REITER) == [[name, "page", True]], (pfad, s.js(REITER))
        s.oeffnen("/materialablage/lebensdauer", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt h1')", 15) and s.js(REITER) == [], s.js(REITER)
        fehlerfrei(s, "aktive Seite")
    finally:
        s.schliessen()


LEISTE = """(() => { const p = document.getElementById('panel'), st = getComputedStyle(p), r = p.getBoundingClientRect();
  const drin = [...p.querySelectorAll('a[href], button, input, select, textarea, [tabindex]')]
    .filter((e) => e.tabIndex >= 0 && !e.closest('[inert]') && getComputedStyle(e).visibility !== 'hidden').length;
  return { offen: p.classList.contains('open'), inert: p.inert, versteckt: p.getAttribute('aria-hidden'), sichtbar: st.visibility,
           drin, links: Math.round(r.left), fokus: document.activeElement.id || document.activeElement.tagName,
           rollt: document.querySelector('main.map-shell').scrollLeft }; })()"""
LEISTE_RUHT = ("document.getElementById('panel').classList.contains('open') && "
               "new DOMMatrix(getComputedStyle(document.getElementById('panel')).transform).isIdentity")
LEISTE_ZU = "!document.getElementById('panel').classList.contains('open') && getComputedStyle(document.getElementById('panel')).visibility === 'hidden'"
MARKEN = """(() => { const p = document.getElementById('panel').getBoundingClientRect();
  return [...document.querySelectorAll('#map .leaflet-marker-icon')].map((e) => { const q = e.getBoundingClientRect();
    const x = q.left + q.width / 2, y = q.top + q.height / 2;
    return { drunter: x >= p.left && x <= p.right && y >= p.top && y <= p.bottom, inert: e.inert, tab: e.tabIndex }; }); })()"""


def leiste(u, daten):
    """B2 und BN2 am Rechner."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/ankerplaetze", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.leaflet-marker-icon') && document.querySelector('.chip .chip-zahl')", 15)
        z = s.js(LEISTE)
        assert (z["offen"], z["inert"], z["versteckt"], z["sichtbar"], z["drin"]) == (False, True, "true", "hidden", 0), z
        # Tab über die ganze Seite: kein Stopp in der Leiste, der Kartenrahmen rollt nicht (vorher 420 px).
        s.js("document.querySelector('.sprunglink').focus(); true")
        stopps = []
        for _ in range(60):
            s.taste("Tab", "Tab", 9)
            wo = s.js("(() => { const e = document.activeElement; return e === document.body ? '' : (e.closest('#panel') ? 'LEISTE ' : '')"
                      " + (e.id || e.className || e.tagName) + ':' + (e.getAttribute('aria-label') || e.textContent.trim().slice(0, 20)); })()")
            if not wo or (stopps and wo == stopps[0]):
                break
            stopps.append(wo)
        assert len(stopps) > 8 and not [x for x in stopps if x.startswith("LEISTE")], stopps
        assert s.js("document.querySelector('main.map-shell').scrollLeft") == 0
        # Liste öffnen: bedienbar, Fokus auf der Überschrift; schließen: wieder zu, Fokus zurück auf „Alben“.
        s.js("document.getElementById('btn-albums').focus(); document.getElementById('btn-albums').click(); true")
        assert da(s, LEISTE_RUHT + " && document.querySelector('#panel .album-wahl')", 10)
        z = s.js(LEISTE)
        assert (z["inert"], z["versteckt"], z["sichtbar"], z["fokus"]) == (False, None, "visible", "panel-title") and z["drin"] > 3, z
        # BN2: Karte mit den Pfeiltasten schieben, bis eine Marke unter der Leiste liegt – sie ist dann inert, die übrigen nicht.
        s.js("document.getElementById('map').focus(); true")
        gefunden = False
        for _ in range(14):
            if da(s, f"{MARKEN}.some((m) => m.drunter && m.inert) && {MARKEN}.some((m) => !m.drunter)", 1.5):
                gefunden = True
                break
            s.taste("ArrowLeft", "ArrowLeft", 37)
        m = s.js(MARKEN)
        assert gefunden and all(x["inert"] == x["drunter"] for x in m), m
        assert all(x["tab"] >= 0 for x in m if not x["drunter"]), m
        # Schließen: Marken wieder bedienbar, Leiste zu und leer für die Tastatur – auch nach einem Album.
        s.js("document.getElementById('panel-close').click(); true")
        assert da(s, LEISTE_ZU, 5) and da(s, f"{MARKEN}.every((m) => !m.inert)", 5), s.js(MARKEN)
        s.oeffnen("/profil", warten=0.3)             # nur der Anker zu ändern lädt die Karte nicht neu
        s.oeffnen(f"/ankerplaetze#album={daten['alben'][0]}", warten=0.5)
        assert da(s, LEISTE_RUHT + " && document.querySelector('#panel dl.contact a')", 15)
        assert s.js(LEISTE)["drin"] >= 4
        s.js("document.getElementById('panel-close').click(); true")
        assert da(s, LEISTE_ZU, 5)
        z = s.js(LEISTE)
        assert (z["inert"], z["versteckt"], z["drin"]) == (True, "true", 0), z
        fehlerfrei(s, "Leiste der Ankerplätze")
    finally:
        s.schliessen()


FILTER = """(() => { const r = (e) => e.getBoundingClientRect(), zeile = document.getElementById('karten-filter');
  const chips = [...zeile.querySelectorAll('.chip')].map(r), a = r(document.getElementById('btn-albums')), p = r(document.getElementById('panel'));
  const t = document.elementFromPoint(a.left + a.width / 2, a.top + a.height / 2);
  return { hoehen: chips.map((c) => Math.round(c.height)), zeilen: new Set(chips.map((c) => Math.round(c.top))).size,
           ueberlauf: zeile.scrollWidth > zeile.clientWidth + 1, klasse: zeile.className, werkzeuge: Math.round(r(document.querySelector('.map-tools')).height),
           albenFrei: Math.round(p.left - a.right), albenTrifft: !!t && t.closest('#btn-albums') !== null }; })()"""


def filter_neben_leiste(u, daten):
    """F8: Fold offen (673 px) und Tablet hochkant (768 px) mit offener Liste und offenem Album; am Rechner unverändert."""
    for breite, hoehe in ((673, 841), (768, 1024)):
        s = u.seite("redakteur", breite, hoehe, True, angebot=False)
        try:
            for was in ("liste", "album"):
                s.oeffnen("/profil", warten=0.3)     # nur der Anker zu ändern lädt die Karte nicht neu
                s.oeffnen("/ankerplaetze" + (f"#album={daten['alben'][0]}" if was == "album" else ""), warten=0.5)
                angebot_weg(s)
                assert da(s, "document.querySelector('.leaflet-marker-icon') && document.querySelector('.chip .chip-zahl')", 15)
                if was == "liste":
                    s.js("document.getElementById('btn-albums').click(); true")
                assert da(s, LEISTE_RUHT, 10), (breite, was)
                assert da(s, "document.getElementById('karten-filter').classList.contains('rollt-rechts')", 5), (breite, was, s.js(FILTER))
                f = s.js(FILTER)
                # Vorher: Filter 85 px hoch (Beschriftung dreizeilig), Werkzeuge 185 px, „Alben“ bei 673 px 17 px unter der Leiste.
                assert f["hoehen"] == [44, 44, 44, 44] and f["zeilen"] == 1 and f["ueberlauf"], (breite, was, f)
                assert f["werkzeuge"] <= 150 and f["albenFrei"] >= 6 and f["albenTrifft"], (breite, was, f)
                # Ans Ende gerollt: Randhinweis links.
                s.js("const z = document.getElementById('karten-filter'); z.scrollLeft = z.scrollWidth; true")
                assert da(s, "document.getElementById('karten-filter').className === 'karten-filter rollt-links'", 5), s.js(FILTER)
                s.js("document.getElementById('panel-close').click(); true")
                assert da(s, LEISTE_ZU, 5)
            fehlerfrei(s, f"Filter {breite}")
        finally:
            s.schliessen()
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/ankerplaetze", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.chip .chip-zahl')", 15)
        s.js("document.getElementById('btn-albums').click(); true")
        assert da(s, LEISTE_RUHT, 10)
        f = s.js(FILTER)
        assert f["zeilen"] == 1 and not f["ueberlauf"] and f["klasse"] == "karten-filter", f
        fehlerfrei(s, "Filter 1280")
    finally:
        s.schliessen()


LISTE = """(() => [...document.querySelectorAll('#start-neu')].map((h) => [...h.closest('section').querySelectorAll('li > a')].map((a) => {
  const t = a.querySelector('.start-titel'), m = a.querySelector('.start-meta'), r = (e) => e.getBoundingClientRect();
  return { titel: t.title, gekuerzt: t.scrollWidth > t.clientWidth + 1, titelBreite: Math.round(r(t).width), zeileBreite: Math.round(r(a).width),
           darunter: r(m).top >= r(t).bottom - 1, daneben: r(m).left >= r(t).right - 1, hoehe: Math.round(r(a).height),
           metaGanz: m.scrollWidth <= m.clientWidth + 1 && r(m).right <= r(a).right + 1, meta: m.textContent.trim() }; }))[0])()"""


def neu_und_geaendert(u):
    """F6: am Telefon zweizeilig (der Titel hat die ganze Breite), am Rechner einzeilig wie bisher."""
    s = u.seite("redakteur", 360, 780, True, angebot=False)
    try:
        s.oeffnen("/", warten=0.5)
        assert da(s, "document.querySelector('#start-neu')", 15)
        angebot_weg(s)
        z = s.js(LISTE)
        assert z and [x for x in z if x["titel"] == LANG], z
        for x in z:
            assert x["darunter"] and not x["daneben"] and x["metaGanz"] and x["hoehe"] >= 44, x
            assert x["titelBreite"] == x["zeileBreite"] and x["zeileBreite"] >= 320, x
            assert not x["gekuerzt"], x          # auch der Titel mit 39 Zeichen passt jetzt (vorher blieben ihm rund 150 px)
        fehlerfrei(s, "Startseite 360")
    finally:
        s.schliessen()
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/", warten=0.5)
        assert da(s, "document.querySelector('#start-neu')", 15)
        z = s.js(LISTE)
        assert z and all(x["daneben"] and not x["darunter"] and x["metaGanz"] for x in z), z
        fehlerfrei(s, "Startseite 1280")
    finally:
        s.schliessen()

# Kontrast der Schrift gegen den Grund dahinter (Flächen aller Vorfahren übereinandergelegt).
KONTRAST = """((sel) => { const el = document.querySelector(sel);
  const zerlege = (t) => { const z = (t.match(/[\\d.]+/g) || []).map(Number); return [z[0], z[1], z[2], z.length > 3 ? z[3] : 1]; };
  const ueber = (o, u) => [0, 1, 2].map((i) => o[i] * o[3] + u[i] * (1 - o[3]));
  const kette = [];
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) kette.push(e);
  let grund = [255, 255, 255];
  kette.slice().reverse().forEach((e) => { grund = ueber(zerlege(getComputedStyle(e).backgroundColor), grund); });
  const f = zerlege(getComputedStyle(el).color);
  const lum = (c) => { const [r, g, b] = c.map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
                       return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const [a, b] = [lum(ueber(f, grund)), lum(grund)].sort((x, y) => y - x);
  return Math.round((a + 0.05) / (b + 0.05) * 100) / 100; })"""
ZIELE = """((sel) => [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect();
  return { text: e.textContent.trim().slice(0, 30), hoehe: Math.round(r.height * 10) / 10, mitte: Math.round(r.top + r.height / 2) }; }))"""


def ax_name(s, sel):
    """Der zugängliche Name aus dem Accessibility-Baum des Browsers."""
    doc = s.b.rufen("DOM.getDocument", depth=0)["root"]["nodeId"]
    n = s.b.rufen("DOM.querySelector", nodeId=doc, selector=sel)["nodeId"]
    assert n, sel
    k = s.b.rufen("Accessibility.getPartialAXTree", nodeId=n, fetchRelatives=False)["nodes"][0]
    return (k.get("name") or {}).get("value")


def abstand(ziele):
    """Kleinster Abstand der Mitten untereinander stehender Ziele."""
    m = sorted(z["mitte"] for z in ziele)
    return min((b - a for a, b in zip(m, m[1:])), default=99)


def kopfleiste_und_menues(u):
    """C11 = B8 (Knopf der Kopfleiste geöffnet), F10 (eine Menüfarbe), F12/F13/F28/F31/C12 (Leitstelle), F25 (Taste „/“)."""
    s = u.seite_admin(1280, 900)
    try:
        s.oeffnen("/leitstelle", warten=0.5)
        angebot_weg(s)
        uid = u.ids["mitglied"]
        zeile = f"#users tr[data-id='{uid}']"
        assert da(s, f"document.querySelector(\"{zeile} select[data-modul=material]\")", 15)
        # F12: ein Wort – „Konto“.
        w = s.js("""({ reiter: document.getElementById('reiter-nutzer').textContent, knopf: document.getElementById('btn-new-user').textContent.trim(),
          suche: document.getElementById('u-suche').getAttribute('aria-label'), titel: document.title,
          hilfe: document.querySelector('#bereich-nutzer > p.help').textContent, sichtbar: document.querySelector('main').innerText })""")
        assert (w["reiter"], w["knopf"], w["suche"]) == ("Konten", "+ Konto anlegen", "Konten suchen: Name, E-Mail oder Gliederung"), w
        assert w["titel"].startswith("Konten – ") and "Beim Löschen eines Kontos" in w["hilfe"] and "Nutzer" not in w["sichtbar"], w
        # F13: Hilfe „Rechte je Modul“.
        hilfe = s.js("document.querySelector('.leitstelle-hilfe .accordion-body').textContent.replace(/\\s+/g, ' ')")
        assert "in den Ankerplätzen die Alben ansehen" in hilfe and "Spots" not in hilfe and "„kein Zugriff“ sperrt das Modul" in hilfe, hilfe
        # F28: „kein Zugriff“ ausgeschrieben und im Feld ganz zu lesen (Schriftbreite gegen die Breite des Felds ohne Pfeil).
        f = s.js(f"""(() => {{ const f = document.querySelector("{zeile} select[data-modul=wiki]"), st = getComputedStyle(f);
          const c = document.createElement('canvas').getContext('2d'); c.font = `${{st.fontWeight}} ${{st.fontSize}} ${{st.fontFamily}}`;
          return {{ optionen: [...f.options].map((o) => o.textContent), gewaehlt: f.options[f.selectedIndex].textContent,
                   text: Math.ceil(c.measureText('kein Zugriff').width), platz: Math.floor(f.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight)) - 16 }}; }})()""")
        assert f["optionen"] == ["kein Zugriff", "Mitglied", "Redakteur", "Verwaltung"] and f["text"] <= f["platz"], f
        # C12: Kopfzelle über den Aktionen hat einen Namen.
        assert s.js("document.querySelector('#users thead th:last-child').textContent") == "Aktionen"
        # F31: „Bearbeiten“ und „Mehr“ nebeneinander, „Inhalte“ eine Zahl mit Aufzählung im title; Zeile nicht mehr 81 px.
        z = s.js(f"""(() => {{ const tr = document.querySelector("{zeile}"), k = [...tr.querySelectorAll('td.tabelle-aktionen .btn-row > *')].map((e) => e.getBoundingClientRect());
          const zahl = tr.querySelector('.u-inhalte-zahl'), lang = tr.querySelector('.u-inhalte-lang'), td = tr.querySelector('td.tabelle-aktionen').getBoundingClientRect();
          return {{ oben: k.map((r) => Math.round(r.top)), rechts: Math.round(Math.max(...k.map((r) => r.right)) - td.right), zahl: zahl.textContent, titel: zahl.title, lang: lang.textContent,
                   langBreite: Math.round(lang.getBoundingClientRect().width), hoehe: Math.round(tr.getBoundingClientRect().height),
                   alle: [...document.querySelectorAll('#users tbody tr')].every((t) => new Set([...t.querySelectorAll('td.tabelle-aktionen .btn-row > *')].map((e) => Math.round(e.getBoundingClientRect().top))).size === 1) }}; }})()""")
        assert len(z["oben"]) == 2 and z["oben"][0] == z["oben"][1] and z["rechts"] <= 0 and z["alle"], z
        assert z["zahl"] == "0" and z["titel"] == z["lang"] == "0 Artikel, 0 Alben, 0 Bilder" and z["langBreite"] <= 1 and z["hoehe"] < 81, z
        # F25: Hinweis auf „/“ erst, wenn die Maus übers Feld fährt; die Taste springt hinein.
        assert s.js("document.getElementById('u-suche').getAttribute('aria-keyshortcuts')") is None
        p = s.punkt("#u-suche")
        s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=p["x"], y=p["y"])
        assert da(s, "document.getElementById('u-suche').getAttribute('aria-keyshortcuts') === '/'", 5)
        assert s.js("document.getElementById('u-suche').title") == "Taste „/“ springt in dieses Feld"
        s.js("document.activeElement.blur(); true")
        s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="/", code="Slash", text="/", windowsVirtualKeyCode=191)
        s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="/", code="Slash", windowsVirtualKeyCode=191)
        assert da(s, "document.activeElement.id === 'u-suche' && document.activeElement.value === ''", 5)
        # F10: Zeilenmenü in der Farbe des Profilmenüs; C11: der geöffnete Knopf der Kopfleiste dunkel, Weiß darauf ≥ 7 : 1.
        s.js(f"document.querySelector(\"{zeile} details.zeilenmenue > summary\").click(); true")
        assert da(s, f"document.querySelector(\"{zeile} details[open] .zeilenmenue-liste > :is(a, button)\")", 5)
        eintrag = s.js(f"(() => {{ const st = getComputedStyle(document.querySelector(\"{zeile} details[open] .zeilenmenue-liste > :is(a, button)\")); return [st.color, st.fontWeight]; }})()")
        s.taste()
        s.js("document.getElementById('nav-profil-knopf').click(); true")
        assert da(s, "!document.getElementById('nav-profil-liste').hidden", 5)
        profil = s.js("(() => { const st = getComputedStyle(document.querySelector('#nav-profil-liste button')); return [st.color, st.fontWeight]; })()")
        assert eintrag == profil == ["rgb(87, 87, 86)", "600"], (eintrag, profil)
        k = s.js(f"({KONTRAST})('#nav-profil-knopf')")
        assert k >= 7 and s.js("getComputedStyle(document.getElementById('nav-profil-knopf')).backgroundColor") == "rgb(179, 0, 14)", k
        s.taste()
        # B10: Kästchenzeilen im Dialog „Konto anlegen“ 24 px hoch.
        assert s.klick("#btn-new-user") is None
        assert da(s, "document.querySelector('dialog[open] label.inline')", 5)
        assert s.js("document.querySelector('dialog[open] h2').textContent") == "Konto anlegen"
        kaestchen = s.js(f"({ZIELE})('dialog[open] label.inline')")
        assert len(kaestchen) >= 2 and all(x["hoehe"] >= 24 for x in kaestchen), kaestchen
        s.taste()
        fehlerfrei(s, "Leitstelle 1280")
    finally:
        s.schliessen()
    # Als Karte (Telefon): statt der Summe die Aufzählung; am Finger kein Hinweis auf die Taste.
    s = u.seite_admin(390, 844, True)
    try:
        s.oeffnen("/leitstelle", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#users tbody .u-auf')", 15)
        s.js("document.querySelector('#users tbody .u-auf').click(); true")
        assert da(s, "document.querySelector('#users tr.offen .u-inhalte-lang').getBoundingClientRect().width > 40", 5)
        assert s.js("getComputedStyle(document.querySelector('#users tr.offen .u-inhalte-zahl')).display") == "none"
        s.js("document.getElementById('u-suche').focus(); true")
        assert s.js("document.getElementById('u-suche').getAttribute('aria-keyshortcuts')") is None
        fehlerfrei(s, "Leitstelle 390")
    finally:
        s.schliessen()
    # Fold offen (882 px): Die Tabelle rollt in ihrem Rahmen – die Seite nicht, auch nicht durch die Texte zum Vorlesen
    # rechts im rollenden Teil (Kopfzelle „Aktionen“, Aufzählung der Inhalte).
    s = u.seite_admin(882, 690, True)
    try:
        s.oeffnen("/leitstelle", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#users tbody tr')", 15)
        r = s.js("(() => { const f = document.querySelector('.nutzer-rahmen'); return [f.scrollWidth > f.clientWidth, getComputedStyle(f).overflowX]; })()")
        assert r == [True, "auto"], r
        fehlerfrei(s, "Leitstelle 882")
    finally:
        s.schliessen()


def grossansicht_und_ziele(u, daten):
    """C9 = B9 (Name und Fokus der Großansicht) und B10 (Mausziele in der Leiste)."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/ankerplaetze#album={daten['alben'][0]}", warten=0.5)
        angebot_weg(s)
        assert da(s, LEISTE_RUHT + " && document.querySelector('#panel .photo-grid button')", 15)
        # B10: Telefon und E-Mail untereinander, die Adressen im Fuß der Leiste untereinander – je ≥ 24 px von Mitte zu Mitte.
        kontakt = s.js(f"({ZIELE})('#panel dl.contact a')")
        fuss = s.js(f"({ZIELE})('#panel .seitenfuss a')")
        assert len(kontakt) == 2 and abstand(kontakt) >= 24, kontakt
        assert len(fuss) == 2 and abstand(fuss) >= 24, fuss
        # C9 = B9: Die Großansicht heißt wie ihr Bild; Esc bringt den Fokus auf das Vorschaubild zurück.
        s.js("(() => { const k = document.querySelector('#panel .photo-grid button'); k.focus(); k.click(); return true; })()")
        assert da(s, "document.querySelector('#lightbox[open] #lb-titel')", 5)
        name = s.js("document.getElementById('lb-titel').textContent")
        assert name and ax_name(s, "#lightbox") == name, (name, ax_name(s, "#lightbox"))
        # Nach der Großansicht zeichnet die Leiste das Album neu (Abruf) – erst das neue Vorschaubild zählt.
        s.js("document.querySelector('#panel .photo-grid').dataset.alt = '1'; true")
        s.taste()
        assert da(s, "!document.querySelector('#lightbox[open]')", 5)
        assert da(s, "document.querySelector('#panel .photo-grid') && !document.querySelector('#panel .photo-grid[data-alt]')", 5)
        assert da(s, "document.activeElement.matches('#panel .photo-grid button[data-i=\"0\"]')", 5), s.js("document.activeElement.outerHTML.slice(0, 120)")
        # B10: „Standort verwenden“ in der Liste.
        s.js("document.getElementById('panel-close').click(); true")
        assert da(s, LEISTE_ZU, 5)
        s.js("document.getElementById('btn-albums').click(); true")
        assert da(s, "document.getElementById('al-standort')", 10)
        assert s.js(f"({ZIELE})('#al-standort')")[0]["hoehe"] >= 24
        fehlerfrei(s, "Großansicht")
        # B10: Fuß bei 320 px (400 % Zoom) – beide Adressen untereinander, ≥ 24 px auseinander. C13: Auf einer kurzen Seite
        # steht der Fuß bei 1280 px am unteren Fensterrand (vorher direkt unter dem Inhalt, bis das Skript gezeichnet hatte).
        s.oeffnen("/riegenkarten", warten=0.5)
        assert da(s, "document.querySelector('body > .seitenfuss') && document.querySelector('main.page h1')", 15)
        lage = s.js("(() => { const f = document.querySelector('body > .seitenfuss').getBoundingClientRect(); return [Math.round(f.bottom), innerHeight, document.documentElement.scrollHeight]; })()")
        assert lage[0] == lage[1] == lage[2], lage
        s.b.rufen("Emulation.setDeviceMetricsOverride", width=320, height=640, deviceScaleFactor=1, mobile=False)
        assert da(s, "innerWidth === 320", 5)
        fuss = s.js(f"({ZIELE})('body > .seitenfuss a')")
        assert len(fuss) == 2 and abstand(fuss) >= 24, fuss
        fehlerfrei(s, "Fuß 320")
    finally:
        s.schliessen()


INFO = """(async (oben, zeilen) => { document.querySelectorAll('.p6-info').forEach((e) => e.remove());
  const main = document.querySelector('main');
  main.insertAdjacentHTML('beforeend', '<p class="p6-info" style="position: absolute; left: 40px; top: ' + oben + 'px">Platzhalter'
    + S.info('Platzhalter', 'Platzhaltertext einer Info. '.repeat(zeilen)) + '</p>');
  const k = document.querySelector('.p6-info .info-knopf');
  k.click(); await new Promise((r) => setTimeout(r, 150));
  const t = document.querySelector('.p6-info .info-text').getBoundingClientRect(), kr = k.getBoundingClientRect();
  return { oben: Math.round(t.top), unten: Math.round(t.bottom), knopf: [Math.round(kr.top), Math.round(kr.bottom)], hoch: document.querySelector('.p6-info .info').classList.contains('nach-oben'),
           rollt: getComputedStyle(document.querySelector('.p6-info .info-text')).overflowY, fenster: document.documentElement.clientHeight }; })"""


def info_nach_oben(u):
    """B17: mitten im Fenster nach unten (wie bisher); am unteren Rand nach oben; passt sie nirgends, rollt sie in sich."""
    for breite, hoehe, touch in ((1280, 900, False), (390, 844, True)):
        s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen("/profil", warten=0.5)
            assert da(s, "window.S && S.info && document.querySelector('main')", 10)
            s.js("document.querySelector('main').style.position = 'relative'; window.scrollTo(0, 0); true")
            mitte = s.js(f"({INFO})(200, 4)")
            # Am Finger ist das „i“ 44 px hoch und ragt über seine Zeile – verglichen wird deshalb mit seiner Mitte.
            assert not mitte["hoch"] and mitte["oben"] >= sum(mitte["knopf"]) / 2 and mitte["unten"] <= mitte["fenster"], (breite, mitte)
            rand = s.js(f"({INFO})(innerHeight - 110, 12)")
            assert rand["hoch"] and rand["unten"] <= sum(rand["knopf"]) / 2 and rand["oben"] >= 52 and rand["rollt"] != "auto", (breite, rand)
            lang = s.js(f"({INFO})(Math.round(innerHeight / 2) - 60, 60)")
            assert lang["rollt"] == "auto" and lang["oben"] >= 52 and lang["unten"] <= lang["fenster"], (breite, lang)
            s.js("document.querySelectorAll('.p6-info').forEach((e) => e.remove()); true")
            fehlerfrei(s, f"Info {breite}")
        finally:
            s.schliessen()


def anmeldung(u):
    """C12: Nach einem Fehlversuch tragen beide Felder aria-invalid; die nächste Eingabe nimmt es weg."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.b.rufen("Network.clearBrowserCookies")
        s.oeffnen("/login", warten=0.5)
        assert da(s, "document.getElementById('f-login')", 10)
        assert s.tippen("#f-login input[name=email]", "uebung-redakteur@example.invalid") is None
        assert s.tippen("#f-login input[name=password]", "falsches-passwort") is None
        s.js("document.querySelector('#f-login button[type=submit]').click(); true")
        assert da(s, "document.getElementById('err').textContent.length > 0", 10)
        z = s.js("(() => { const f = document.getElementById('f-login'); return [f.email.getAttribute('aria-invalid'), f.password.getAttribute('aria-invalid'), document.activeElement.name]; })()")
        assert z == ["true", "true", "password"], z
        s.b.rufen("Input.insertText", text="x")
        assert da(s, "!document.getElementById('f-login').email.hasAttribute('aria-invalid') && !document.getElementById('f-login').password.hasAttribute('aria-invalid')", 5)
    finally:
        s.schliessen()


KACHELN = """(() => ({ nav: [...document.querySelectorAll('header.bauchbinde .nav a[href]')].map((a) => a.textContent.trim()),
  module: [...document.querySelectorAll('.start-kacheln > li')].map((li) => li.querySelector('h2, .start-modulname').textContent.trim()),
  kanten: [...document.querySelectorAll('.start-kacheln > li > *')].map((e) => getComputedStyle(e.matches('.start-kompakt > a, .start-kachel') ? e : e.firstElementChild).borderTopColor),
  arten: [...document.querySelectorAll('.start-kacheln > li')].map((li) => li.className || 'kachel') }))()"""


def kacheln(u):
    """F27: Module der Startseite in der Reihenfolge der Kopfleiste, alle mit derselben Kante – mit und ohne Zahlen."""
    s = u.seite_admin(1920, 1000)
    try:
        s.oeffnen("/", warten=0.5)
        assert da(s, "document.querySelector('.start-kacheln > li')", 15)
        k = s.js(KACHELN)
        erwartet = [n for n in k["nav"] if n in k["module"]]
        assert k["module"] == erwartet and len(k["module"]) >= 4, k
        assert "kachel" in k["arten"] and "start-kompakt" in k["arten"], k           # beide Formen kommen vor
        assert len(set(k["kanten"])) == 1 and k["kanten"][0] == "rgb(87, 87, 86)", k
        fehlerfrei(s, "Startseite Kacheln")
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen, Seite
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
        daten = aufbauen(u)
        aktive_seite(u)
        print("C6 aktive Seite bestanden.")
        leiste(u, daten)
        print("B2/BN2 Leiste der Ankerplätze bestanden.")
        filter_neben_leiste(u, daten)
        print("F8 Filter neben der Leiste bestanden.")
        neu_und_geaendert(u)
        print("F6 Neu und geändert bestanden.")
        kopfleiste_und_menues(u)
        print("C11, C12, F10, F12, F13, F25, F28, F31 Leitstelle und Kopfleiste bestanden.")
        grossansicht_und_ziele(u, daten)
        print("C9, B10, C13 Großansicht, Mausziele, Fuß bestanden.")
        info_nach_oben(u)
        print("B17 Info bestanden.")
        anmeldung(u)
        print("C12 Anmeldung bestanden.")
        kacheln(u)
        print("F27 Kacheln bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_hsts()
    test_browser()
    print(json.dumps({"ok": True}))
