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
    print("Statisch bestanden.")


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
    s = u.seite("redakteur", 1280, 900, False)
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
        s = u.seite("redakteur", breite, hoehe, True)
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
    s = u.seite("redakteur", 1280, 900, False)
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
    s = u.seite("redakteur", 360, 780, True)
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
    s = u.seite("redakteur", 1280, 900, False)
    try:
        s.oeffnen("/", warten=0.5)
        assert da(s, "document.querySelector('#start-neu')", 15)
        z = s.js(LISTE)
        assert z and all(x["daneben"] and not x["darunter"] and x["metaGanz"] for x in z), z
        fehlerfrei(s, "Startseite 1280")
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


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
