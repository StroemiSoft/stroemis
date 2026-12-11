"""Maßnahmenplan Phase 5c (Konsistenz), Paket „Navigation, Strömipedia-Zeichen und Ankerplätze“ (Critique vom 04.12.2026):
python tests/test_plan_p5c_navi.py  oder  pytest tests/test_plan_p5c_navi.py

F11 „☰“ heißt nur noch „Schublade mit der Navigation öffnen“: Seitenbaum der Strömipedia (Suchzeile, Editor-Leiste) und
    Ordner/Kategorien der Materialablage. Das Inhaltsverzeichnis heißt überall „Inhalt“ – auch der Knopf im Artikelkopf am
    Rechner (#pg-toc, vorher „☰“); angemeldet und im Lesemodus.
F10 Keine Emoji als Bedien- und Zustandszeichen in der Strömipedia: der gesperrte Bearbeiten-Knopf am Telefon sagt
    „Vorname“ über „bearbeitet“ (vorher „✏ Vorname“), die Marke am Rechner „Name bearbeitet“; die Freigabe im Seitenbaum
    ist ein gezeichneter Globus (eigene Freigabe: blaue Scheibe, geerbt: grauer Umriss) ohne Graufilter und Deckkraft,
    Kontrast ≥ 4,5 : 1 mit eingerechneter Deckkraft, Tooltip und Vorlesetext bleiben.
F42 Ankerplätze am Telefon: Suche + „Alben“, darunter die Filter als EINE rollende Zeile mit Randhinweis; „+ Album“ unten
    links in der Daumenzone (≥ 44 px, ein Tipp auf die Mitte trifft ihn). Die Leiste endet bei y ≤ 158 statt 208.
F43 Kategorie-Marke und gewählter Filter in der Farbe der Art aus der Callout-Palette, nie --rot; Schrift ≥ 4,5 : 1.
B11 Seitenfuß bei 390 px und 32 px Grundschrift ohne Überlauf; bei normaler Schrift steht jede Angabe in einer Zeile.

1. Statisch: Vorlagen, Skripte, CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung): 1280 × 900 Maus,
390 × 844 und 360 × 780 Touch, Lesemodus (Konto ohne Stufe im Wiki). Keine Konsolenfehler, kein waagerechter Bildlauf.
Gewartet wird auf Zustände, nicht auf feste Zeiten. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROT = "rgb(227, 6, 19)"


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def regel(css, selektor):
    """Der Rumpf der ersten Regel, die genau mit dem Selektor beginnt (Zeilenanfang)."""
    m = re.search(r"(?m)^\s*" + re.escape(selektor) + r"\s*\{([^}]*)\}", css)
    assert m, selektor
    return m.group(1)


def ohne_kommentare(js):
    """Skript ohne Block- und Zeilenkommentare (grob, reicht für die Suche nach Zeichen in Markup-Zeichenketten)."""
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    return re.sub(r"(?m)(^|\s)//[^\n]*", r"\1", js)


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

# „☰“ ist seit dem UI/UX-Audit (DS-04) das gezeichnete Zeichen „menue“ (symbol("menue") bzw. S.symbol("menue")).
KNOPF_MIT_STRICH = re.compile(r"<button\b[^>]*>(?:(?!</button>).)*(?:☰|symbol\(\"menue\"\))(?:(?!</button>).)*</button>", re.S)


def test_statisch():
    # F11: Jeder Knopf mit „☰“ öffnet eine Schublade (aria-controls auf den Seitenbaum). Die Ordnerleiste der
    # Materialablage prüfen seit Dezember 2026 test_mat_oberflaeche.py::test_modulnavigation_je_ansicht (gerendert) und
    # test_regeln_quelltext.py::test_strich_knopf_nur_an_der_schublade (material.js).
    quellen = {rel: lies(rel) for rel in ("app/templates/wiki.html", "app/templates/wiki_lesemodus.html")}
    quellen.update({rel: ohne_kommentare(lies(rel)) for rel in ("app/static/js/wiki.js", "app/static/js/public.js",
                                                                 "app/static/js/markdown.js")})
    knoepfe = []
    for rel, text in quellen.items():
        for m in KNOPF_MIT_STRICH.finditer(re.sub(r"(?s)\{#.*?#\}", "", text)):
            ziel = re.search(r'aria-controls="([^"]+)"', m.group(0))
            knoepfe.append((rel, ziel and ziel.group(1)))
    assert sorted({z for _, z in knoepfe}) == ["wiki-side"], knoepfe
    assert len(knoepfe) == 3, knoepfe          # zwei Suchzeilen (public.html ist seit Plan Phase 6, C17, entfernt), Editor-Leiste
    wiki = lies("app/static/js/wiki.js")
    assert ("'<button class=\"btn secondary small kopfknopf kopfknopf-wort\" id=\"pg-toc\" type=\"button\" "
            "title=\"Inhaltsverzeichnis ein- oder ausblenden\">Inhalt</button>'") in wiki
    assert 'aria-label="Inhaltsverzeichnis">☰' not in wiki
    # Der Knopf des Editors für den Seitenbaum heißt wie der in der Suchzeile („Seiten“).
    assert 'id="pg-baum" type="button" title="Seiten" aria-label="Seiten"' in wiki
    assert "„Inhalt“ oben rechts blendet sie ein." in lies("app/static/js/uebung/wiki.js")
    # F10: kein ✏ und kein 🌐 mehr im Markup der Strömipedia.
    code = ohne_kommentare(wiki)
    assert "✏" not in code and "🌐" not in code
    # Seit Plan Phase 5d (F59) mit „du“, wenn die eigene Person auf einem anderen Gerät schreibt.
    assert 'feld.textContent = schreiber.eigen ? "Du bearbeitest auf einem anderen Gerät" : `${schreiber.name} bearbeitet`;' in wiki
    # Der Name im Knopf „Bearbeiten“ (Telefon, 12.11.2026) ist seit Plan Phase 6 (F24) ausgebaut: Am Telefon steht die
    # Artikel-Leiste nicht mehr, den Schreiber zeigt „⋯“ in der Suchzeile (tests/test_plan_p6_kopf.py).
    assert "ed-schreiber" not in wiki and 'zeilenMehr.classList.toggle("schreibt", !!wer);' in wiki
    assert "const GLOBUS = '<svg viewBox=\"0 0 16 16\" aria-hidden=\"true\" focusable=\"false\">" in wiki
    css = lies("app/static/css/app.css")
    for sel in (".tree .pub", ".tree .pub.geerbt"):
        assert "opacity" not in regel(css, sel) and "filter" not in regel(css, sel), sel
    assert "color: var(--grau);" in regel(css, ".tree .pub.geerbt") and "color: var(--wasser);" in regel(css, ".tree .pub")
    # F43: Kategorien ohne --rot; Marke, gewählter Filter und Bildrahmen in derselben Farbe.
    # Seit Phase 6 (F16) trägt der Filter die Farbe der Art als Punkt (.chip-punkt), nicht mehr als Fläche des gewählten.
    for sel in (".cat", ".cat.seil", ".cat.wasser", ".chip.seil .chip-punkt", ".thumb-marker .tm.seil"):
        assert "--rot" not in regel(css, sel), sel
    assert "var(--co-flieder-fl)" in regel(css, ".cat.seil") and "var(--co-flieder-ka)" in regel(css, ".chip.seil .chip-punkt")
    assert "var(--co-flieder-ka)" in regel(css, ".thumb-marker .tm.seil")
    # F42: Filter als Gruppe; „+ Album“ bleibt im DOM nach den Filtern (Tab-Reihenfolge).
    idx = lies("app/templates/index.html")
    gruppe = idx[idx.index('<div class="karten-filter rollrand" id="karten-filter" role="group" aria-label="Alben nach Art filtern">'):]
    # Seit Plan Phase 5d (F7) heißt der Filter wie die Marke („Übungsgewässer“), und „Sonstiges“ kam dazu.
    # Seit Phase 6 (F16) trägt jeder Filter aria-pressed schon in der Vorlage.
    assert gruppe.index('data-cat="sonstiges" aria-pressed="false">Sonstiges</button>') < gruppe.index("</div>") < gruppe.index('id="btn-new-album"')
    karte = lies("app/static/js/map.js")
    assert "if (filterZeile) S.rollrand(filterZeile);" in karte   # Randhinweis über den Baustein .rollrand (DS-15)
    # B11: Die Angaben im Fuß dürfen in sich umbrechen.
    assert "nowrap" not in regel(css, ".fuss-teil") and "overflow-wrap: anywhere;" in regel(css, ".fuss-teil")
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


def ax(s, sel):
    """Rolle, Name und Eigenschaften aus dem Accessibility-Baum des Browsers."""
    doc = s.b.rufen("DOM.getDocument", depth=0)["root"]["nodeId"]
    n = s.b.rufen("DOM.querySelector", nodeId=doc, selector=sel)["nodeId"]
    assert n, sel
    k = s.b.rufen("Accessibility.getPartialAXTree", nodeId=n, fetchRelatives=False)["nodes"][0]
    return (k.get("role", {}).get("value"), (k.get("name") or {}).get("value"),
            {e["name"]: (e.get("value") or {}).get("value") for e in k.get("properties", [])})


# Kontrast einer Farbe (Schrift oder Kante) gegen den Grund dahinter, Deckkraft aller Vorfahren eingerechnet.
KONTRAST = """window.__kontrast = (el, farbe) => {
  const zerlege = (t) => { const z = (t.match(/[\\d.]+/g) || []).map(Number); return [z[0], z[1], z[2], z.length > 3 ? z[3] : 1]; };
  const ueber = (o, u) => [0, 1, 2].map((i) => o[i] * o[3] + u[i] * (1 - o[3]));
  const kette = [];
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) kette.push(e);
  let grund = [255, 255, 255];
  kette.slice().reverse().forEach((e) => { grund = ueber(zerlege(getComputedStyle(e).backgroundColor), grund); });
  const deck = kette.reduce((d, e) => d * parseFloat(getComputedStyle(e).opacity), 1);
  const f = zerlege(farbe || getComputedStyle(el).color);
  const text = ueber([f[0], f[1], f[2], f[3] * deck], grund);
  const lum = (c) => { const [r, g, b] = c.map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
                       return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const [a, b] = [lum(text), lum(grund)].sort((x, y) => y - x);
  return { k: Math.round((a + 0.05) / (b + 0.05) * 100) / 100, deck, filter: kette.map((e) => getComputedStyle(e).filter).filter((x) => x !== 'none') };
}; true"""


def kontrast(s, sel, farbe=None):
    s.js(KONTRAST)
    return s.js(f"window.__kontrast(document.querySelector({json.dumps(sel)}), {json.dumps(farbe)})")


# Alle sichtbaren Elemente mit „☰“ im eigenen Text: Knopf, aria-controls, Name des Ziels
STRICHE = """[...document.querySelectorAll('button, a, [role=button]')].filter((b) => b.getClientRects().length
  && getComputedStyle(b).visibility !== 'hidden' && b.querySelector('use[href="#sym-menue"]')).map((b) => [b.id, b.getAttribute('aria-controls')])"""
# Sichtbarer Text der Seite mit den Bedienzeichen, die es nicht mehr gibt
EMOJI = "['✏', '🌐'].filter((z) => document.body.innerText.includes(z))"
TREFFER = """((sel) => { const el = document.querySelector(sel); const r = el.getBoundingClientRect();
  const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { b: Math.round(r.width), h: Math.round(r.height), oben: Math.round(r.top), unten: Math.round(r.bottom),
           links: Math.round(r.left), trifft: !!t && (t === el || el.contains(t)) }; })"""


def aufbauen(u):
    """Verwaltung: ein freigegebener Abschnitt (mit Unterseiten) samt Unterseite, die die Freigabe erbt, eine selbst
    freigegebene Seite mit Überschriften; drei Platzhalter-Alben (je Art eins) mit je einem Bild mit Position."""
    def seite(titel, eltern=None):
        r = u.adm.post("/api/wiki/pages", json={"title": titel, "parent_id": eltern,
                                                 "content": f"# {titel}\n\nPlatzhaltertext.\n\n## Abschnitt A\n\nText.\n\n## Abschnitt B\n\nText."})
        assert r.status_code == 201, r.get_json()
        return r.json["page"]
    p = {"abschnitt": seite("Platzhalter Abschnitt")}
    p["kind"] = seite("Platzhalter Unterseite", p["abschnitt"]["id"])
    p["frei"] = seite("Platzhalter frei")
    for k, kinder in (("abschnitt", True), ("frei", False)):
        r = u.adm.put(f"/api/wiki/pages/{p[k]['id']}/share", json={"is_public": True, "public_children": kinder})
        assert r.status_code == 200, r.get_json()
    with open(os.path.join(WURZEL, "app/static/uebung/karte/uebungsbild-1.jpg"), "rb") as fh:
        bild = fh.read()
    for i, art in enumerate(("seil", "wasser", "sonstiges")):
        r = u.adm.post("/api/albums", json={"title": f"Platzhalter-Album {i + 1}", "category": art})
        assert r.status_code == 201, r.get_json()
        r = u.adm.post(f"/api/albums/{r.json['album']['id']}/photos", data={"files": (io.BytesIO(bild), "platzhalter.jpg")},
                       content_type="multipart/form-data", headers={"X-Requested-With": "XMLHttpRequest"})
        assert r.status_code == 201, r.get_json()
        assert u.adm.put(f"/api/photos/{r.json['photos'][0]['id']}", json={"lat": 50.0 + i, "lon": 7.0 + 2 * i}).status_code == 200
    return p


def baum_pruefen(s, wo):
    """F10: Globen im Baum gezeichnet, ohne Filter und Deckkraft, Kontrast ≥ 4,5 : 1 (Scheibe bzw. Umriss); eigene
    Freigabe gefüllt, geerbte nur Umriss; Tooltip und Vorlesetext."""
    assert da(s, "document.querySelector('#tree .pub.geerbt svg')"), wo
    marken = s.js("""[...document.querySelectorAll('#tree .pub')].map((g) => ({ geerbt: g.classList.contains('geerbt'),
      svg: !!g.querySelector('svg'), text: g.textContent, tooltip: g.title,
      fuellung: getComputedStyle(g.querySelector('svg circle')).fill, farbe: getComputedStyle(g).color }))""")
    assert len(marken) == 3, (wo, marken)
    for m in marken:
        assert m["svg"], (wo, m)
        if m["geerbt"]:
            assert m["text"] == " (über „Platzhalter Abschnitt“ freigegeben)" and m["fuellung"] == "none", (wo, m)
            assert m["tooltip"] == "über „Platzhalter Abschnitt“ für alle Angemeldeten freigegeben", (wo, m)
            assert m["farbe"] == "rgb(109, 109, 108)", (wo, m)                    # --grau
        else:
            assert m["text"] == " (für alle Angemeldeten freigegeben)" and m["fuellung"] == "rgb(0, 105, 180)", (wo, m)
            assert m["tooltip"] == "für alle Angemeldeten freigegeben" and m["farbe"] == "rgb(0, 105, 180)", (wo, m)
    for sel in ("#tree .pub:not(.geerbt) svg", "#tree .pub.geerbt svg"):
        w = kontrast(s, sel)
        assert w["k"] >= 4.5 and w["deck"] == 1 and not w["filter"], (wo, sel, w)


def wiki_rechner(u, p):
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pg-toc') && document.querySelector('#toc a')", 15)
        # F11: kein sichtbares „☰“ am Rechner (Seitenbaum steht fest links); „Inhalt“ blendet die Gliederung aus und ein.
        assert s.js(STRICHE) == [], s.js(STRICHE)
        rolle, name, eig = ax(s, "#pg-toc")
        assert (rolle, name, eig.get("pressed")) == ("button", "Inhalt", "true"), (rolle, name, eig)
        assert s.js("document.getElementById('pg-toc').textContent") == "Inhalt"
        assert s.klick("#pg-toc") is None
        assert da(s, "document.body.classList.contains('toc-aus') && document.getElementById('pg-toc').getAttribute('aria-pressed') === 'false'")
        assert s.klick("#pg-toc") is None
        assert da(s, "!document.body.classList.contains('toc-aus') && document.getElementById('pg-toc').getAttribute('aria-pressed') === 'true'")
        # Kopfzeile bleibt einzeilig, „Inhalt“ so hoch wie die Nachbarn.
        h = s.js("[...document.querySelectorAll('.wiki-head .btn-row > *')].filter((e) => e.getClientRects().length)"
                 ".map((e) => Math.round(e.getBoundingClientRect().top + e.getBoundingClientRect().height / 2))")
        assert max(h) - min(h) <= 1, h
        baum_pruefen(s, "Baum 1280")
        assert s.js(EMOJI) == [], s.js(EMOJI)
        fehlerfrei(s, "Strömipedia 1280")
        # Editor: „Inhalt“ auch dort; „☰“ (Seitenbaum) steht erst unter 1024 px.
        s.js("document.getElementById('pg-edit').click(); true")
        assert da(s, "document.body.classList.contains('editing') && document.querySelector('.editing-head #pg-toc')", 15)
        assert s.js("document.querySelector('.editing-head #pg-toc').textContent") == "Inhalt"
        assert s.js(STRICHE) == [], s.js(STRICHE)
        fehlerfrei(s, "Editor 1280")
    finally:
        s.schliessen()


def wiki_telefon(u, p):
    s = u.seite("wikiverwaltung", 390, 844, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['frei']['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#wiki-inhalt-knopf') && document.querySelector('#wiki-inhalt-knopf').getClientRects().length", 15)
        # F11: sichtbar nur das „☰“ der Suchzeile, es öffnet den Seitenbaum; das Inhaltsverzeichnis heißt „Inhalt“.
        assert s.js(STRICHE) == [["wiki-menu", "wiki-side"]], s.js(STRICHE)
        assert ax(s, "#wiki-menu")[1] == "Seiten" and ax(s, "#wiki-inhalt-knopf")[1] == "Inhalt"
        for sel in ("#wiki-menu", "#wiki-inhalt-knopf"):
            t = s.js(f"({TREFFER})({json.dumps(sel)})")
            assert t["b"] >= 44 and t["h"] >= 44 and t["trifft"], (sel, t)
        assert s.klick("#wiki-menu") is None
        assert da(s, "document.getElementById('wiki-side').classList.contains('open')")
        baum_pruefen(s, "Schublade 390")
        fehlerfrei(s, "Strömipedia 390")
        # Editor auf einer anderen Seite als „frei“: Den Schreibplatz dort prüft schreiber() mit einem fremden Reiter.
        s.oeffnen(f"/stroemipedia/{p['abschnitt']['slug']}", warten=0.5)
        assert da(s, "document.querySelector('#pg-edit')", 15)
        # Editor am Telefon: „☰“ in der Leiste öffnet den Seitenbaum und heißt wie das der Suchzeile.
        s.js("document.getElementById('pg-edit').click(); true")
        assert da(s, "document.body.classList.contains('editing') && document.querySelector('#pg-baum') && document.querySelector('#pg-baum').getClientRects().length", 15)
        assert s.js(STRICHE) == [["pg-baum", "wiki-side"]], s.js(STRICHE)
        assert ax(s, "#pg-baum")[1] == "Seiten"
        fehlerfrei(s, "Editor 390")
    finally:
        s.schliessen()


def schreiber(u, p):
    """F10: Hält jemand anderes den Schreibplatz, steht nirgends ein ✏ – am Rechner die Marke „Name bearbeitet“. Am
    Telefon trug bis Plan Phase 6 der Knopf „Vorname“ über „bearbeitet“; seit F24 steht die Artikel-Leiste dort nicht
    mehr, „⋯“ in der Suchzeile ist gelb (44 px, in einer Zeile mit Suchfeld und „☰“) und nennt den Namen zum Vorlesen."""
    name = u.sql("SELECT name FROM users WHERE email = 'admin@example.org'")[0]["name"]
    puls = {"reiter": "p5c-fremd", "page_id": p["frei"]["id"], "modus": "schreiben"}
    for breite, touch in ((344, True), (390, True), (1280, False)):
        assert u.adm.post("/api/wiki/praesenz", json=puls).status_code == 200
        s = u.seite("wikiverwaltung", breite, 800, touch, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{p['frei']['slug']}", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelector('#pg-edit') && document.querySelector('#pg-edit').disabled", 15), breite
            k = s.js("""(() => { const ed = document.getElementById('pg-edit'), m = document.getElementById('pg-praesenz');
              const mehr = document.getElementById('wiki-mehr');
              const mitten = [...document.querySelectorAll('#wiki-suchzeile > button, #wiki-suchzeile > input')].filter((e) => e.getClientRects().length)
                .map((e) => Math.round(e.getBoundingClientRect().top + e.getBoundingClientRect().height / 2));
              return { text: ed.innerText.trim(), h: Math.round(mehr.getBoundingClientRect().height), mitten,
                       gelb: mehr.classList.contains('schreibt') && getComputedStyle(mehr).backgroundColor, name: mehr.getAttribute('aria-label'),
                       marke: m && m.getClientRects().length ? m.textContent : null }; })()""")
            if touch:
                assert k["gelb"] == "rgb(255, 237, 0)" and k["marke"] is None, (breite, k)
                assert k["name"] == f"Mehr: weitere Aktionen – {name} bearbeitet gerade", (breite, k)
                assert 44 <= k["h"] <= 45 and len(k["mitten"]) >= 3 and max(k["mitten"]) - min(k["mitten"]) <= 2, (breite, k)
            else:
                assert k["marke"] == f"{name} bearbeitet" and k["text"] == "Bearbeiten", (breite, k)
            assert s.js(EMOJI) == [], (breite, s.js(EMOJI))
            fehlerfrei(s, f"Schreiber {breite}")
        finally:
            s.schliessen()
    assert u.adm.post("/api/wiki/praesenz", json={"reiter": "p5c-fremd", "weg": True}).status_code == 200


def lesemodus(u, p):
    """Konto ohne Stufe im Wiki: am Rechner kein „☰“, die Gliederung heißt „Inhalt“; am Telefon „☰“ nur für den Baum."""
    for breite, touch in ((1280, False), (390, True)):
        s = u.seite("pruefer", breite, 844, touch, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{p['frei']['slug']}", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelector('.wiki-shell').dataset.modus === 'lesemodus' && document.querySelector('#toc a, #wiki-inhalt-knopf:not(.hidden)')", 15)
            if touch:
                assert s.js(STRICHE) == [["wiki-menu", "wiki-side"]], s.js(STRICHE)
                assert s.js("document.getElementById('wiki-inhalt-knopf').textContent") == "Inhalt"
                assert s.klick("#wiki-inhalt-knopf") is None
                assert da(s, "document.querySelector('#wiki-inhalt.open .rail-title')")
                assert s.js("document.querySelector('#wiki-inhalt .rail-title').textContent") == "Inhalt"
            else:
                assert s.js(STRICHE) == [], s.js(STRICHE)
                assert s.js("document.querySelector('#toc .rail-title').textContent") == "Inhalt"
            fehlerfrei(s, f"Lesemodus {breite}")
        finally:
            s.schliessen()


KARTE = """(() => { const r = (e) => e.getBoundingClientRect();
  const tools = document.querySelector('.map-tools'), zeile = document.getElementById('karten-filter');
  const chips = [...zeile.querySelectorAll('.chip')].map((c) => Math.round(r(c).top));
  return { unten: Math.round(r(tools).bottom), chipsOben: [...new Set(chips)], ueberlauf: zeile.scrollWidth > zeile.clientWidth + 1,
           rollt: getComputedStyle(zeile).overflowX, klasse: zeile.className, hoehe: innerHeight,
           kontrolle: [...document.querySelectorAll('.leaflet-control')].map((c) => [Math.round(r(c).left), Math.round(r(c).top), Math.round(r(c).right), Math.round(r(c).bottom)]) }; })()"""


def karte_telefon(u):
    for breite, hoehe in ((390, 844), (360, 780)):
        s = u.seite("redakteur", breite, hoehe, True, angebot=False)
        try:
            s.oeffnen("/ankerplaetze", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelector('.leaflet-marker-icon.thumb-marker') && document.querySelector('.chip .chip-zahl')", 15)
            k = s.js(KARTE)
            # Leiste: Kopfleiste 52 + 12 + Suche 44 + 6 + Filter 44 = 158 (vorher 208); Filter in einer Zeile.
            assert k["unten"] <= 158 and len(k["chipsOben"]) == 1 and k["rollt"] == "auto", (breite, k)
            # Vier Filter seit Plan Phase 5d (F7, „Sonstiges“ und „Übungsgewässer“): Sie rollen schon bei normaler Schrift,
            # der Randhinweis zeigt es (vorher passten drei ohne Rollen).
            assert k["ueberlauf"] and k["klasse"] == "karten-filter rollrand rollt-rechts", (breite, k)
            a = s.js(f"({TREFFER})('#btn-new-album')")
            assert a["b"] >= 44 and a["h"] >= 44 and a["trifft"], (breite, a)
            # Daumenzone: unteres Drittel, links, frei von den Kartenknöpfen rechts.
            assert a["oben"] >= k["hoehe"] * 2 / 3 and a["unten"] <= k["hoehe"] - 20 and a["links"] <= 16, (breite, a, k)
            # Kein Kartenknopf und nicht der Rechtehinweis (unten über die Breite) überlappen ihn.
            assert all(c[0] >= a["links"] + a["b"] or c[1] >= a["unten"] or c[3] <= a["oben"] for c in k["kontrolle"]), (breite, a, k)
            # Am Telefon „+ Album“ („ anlegen“ nur zum Vorlesen, Designsprache).
            assert s.js("[getComputedStyle(document.querySelector('#btn-new-album .k-anlegen')).position,"
                        " document.getElementById('btn-new-album').textContent]") == ["absolute", "+ Album anlegen"]
            assert s.klick("#btn-new-album") is None
            assert da(s, "document.querySelector('dialog[open] #al-cat')", 5)
            s.taste()
            assert da(s, "!document.querySelector('dialog[open]')", 5)
            # Offene Liste deckt den Knopf (die Leiste liegt darüber). Gewartet wird, bis sie ganz oben ist – am Telefon fährt
            # sie von unten herein (translateY); m41 allein war schon während der Bewegung 0 (Wackler, Plan Phase 5d).
            s.js("document.getElementById('btn-albums').click(); true")
            assert da(s, "document.getElementById('panel').classList.contains('open') && new DOMMatrix(getComputedStyle(document.getElementById('panel')).transform).isIdentity", 5)
            assert not s.js(f"({TREFFER})('#btn-new-album')")["trifft"]
            fehlerfrei(s, f"Ankerplätze {breite}")
        finally:
            s.schliessen()
    # Große Schrift: Die Filter passen nicht mehr – sie rollen in ihrer Zeile, statt umzubrechen; Randhinweis rechts, nach
    # dem Rollen ans Ende links. Die Leiste wächst nur um die größere Schrift, nicht um Zeilen.
    s = u.seite("redakteur", 360, 780, True, angebot=False)
    try:
        s.b.rufen("Page.setFontSizes", fontSizes={"standard": 24, "fixed": 24})
        s.oeffnen("/ankerplaetze", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.chip .chip-zahl') && document.getElementById('karten-filter').classList.contains('rollt-rechts')", 15), s.js(KARTE)
        k = s.js(KARTE)
        assert k["ueberlauf"] and len(k["chipsOben"]) == 1 and k["klasse"] == "karten-filter rollrand rollt-rechts", k
        s.js("const z = document.getElementById('karten-filter'); z.scrollLeft = z.scrollWidth; true")
        assert da(s, "document.getElementById('karten-filter').className === 'karten-filter rollrand rollt-links'", 5), s.js(KARTE)
        fehlerfrei(s, "Ankerplätze 24 px")
    finally:
        s.schliessen()


def karte_farben(u):
    """F43: Marken der Art im Album und gewählter Filter in derselben Farbe, nie Rot, Schrift ≥ 4,5 : 1."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/ankerplaetze", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.leaflet-marker-icon.thumb-marker') && document.querySelector('.chip .chip-zahl')", 15)
        s.js("document.getElementById('btn-albums').click(); true")
        assert da(s, "document.querySelectorAll('#panel .cat').length === 3", 10)
        marken = s.js("Object.fromEntries([...document.querySelectorAll('#panel .cat')].map((e) => [e.classList[1] || 'sonst', getComputedStyle(e).backgroundColor]))")
        assert ROT not in marken.values() and len(set(marken.values())) == 3, marken
        for sel in ("#panel .cat.seil", "#panel .cat.wasser", "#panel .cat.sonstiges"):
            w = kontrast(s, sel)
            assert w["k"] >= 4.5, (sel, w)
        for art in ("seil", "wasser"):
            s.js(f"document.querySelector('.chip[data-cat={art}]').click(); true")
            assert da(s, f"document.querySelector('.chip[data-cat={art}]').getAttribute('aria-pressed') === 'true'")
            chip = s.js(f"(() => {{ const c = document.querySelector('.chip[data-cat={art}]'); return [getComputedStyle(c).backgroundColor,"
                        " getComputedStyle(c, '::before').content, getComputedStyle(c).borderTopColor,"
                        " getComputedStyle(c.querySelector('.chip-punkt')).backgroundColor]; })()")
            # Seit Phase 6 (F16): gewählt weiß mit „✓“ und Rand in Anthrazit; die Farbe der Art als Punkt, nie rot.
            assert chip[0] == "rgb(255, 255, 255)" and chip[2] == "rgb(87, 87, 86)" and chip[3] != ROT and "✓" in chip[1], (art, chip, marken)
            assert kontrast(s, f".chip[data-cat={art}]")["k"] >= 4.5
        # Bildrahmen auf der Karte in derselben Farbe wie die Kante der Marke
        rahmen = s.js("getComputedStyle(document.querySelector('.thumb-marker .tm.seil') || document.body).boxShadow")
        if rahmen and rahmen != "none":
            assert "227, 6, 19" not in rahmen, rahmen
        fehlerfrei(s, "Ankerplätze 1280")
    finally:
        s.schliessen()


FUSS = """(() => { const f = document.querySelector('.seitenfuss');
  const teile = [...f.querySelectorAll('.fuss-teil')].map((t) => { const r = document.createRange(); r.selectNodeContents(t.firstChild);
    const a = t.querySelector('a').getBoundingClientRect(), w = r.getBoundingClientRect();
    return { zeilen: Math.abs((a.top + a.height / 2) - (w.top + w.height / 2)) <= 2, rechts: a.right }; });
  return { mehr: document.documentElement.scrollWidth - innerWidth, breite: innerWidth, teile }; })()"""


def seitenfuss(u):
    """B11: Bei 390 px und 32 px Grundschrift ragt keine Adresse über den Rand; bei 16 px steht jede Angabe in EINER Zeile
    (Wort und Adresse auf einer Höhe) wie bisher."""
    for schrift in (32, 16):
        s = u.seite("redakteur", 390, 844, True, angebot=False)
        try:
            s.b.rufen("Page.setFontSizes", fontSizes={"standard": schrift, "fixed": schrift})
            for pfad in ("/", "/stroemipedia"):
                s.oeffnen(pfad, warten=0.5)
                angebot_weg(s)
                assert da(s, "document.querySelectorAll('.seitenfuss .fuss-teil a').length === 2", 10), pfad
                f = s.js(FUSS)
                assert f["mehr"] <= 0 and f["breite"] == 390 and all(t["rechts"] <= 390 for t in f["teile"]), (schrift, pfad, f)
                if schrift == 16:
                    assert all(t["zeilen"] for t in f["teile"]), (pfad, f)
                fehlerfrei(s, f"Fuß {schrift} {pfad}")
        finally:
            s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        p = aufbauen(u)
        wiki_rechner(u, p)
        print("Strömipedia am Rechner bestanden.")
        wiki_telefon(u, p)
        print("Strömipedia am Telefon bestanden.")
        schreiber(u, p)
        print("Schreiber bestanden.")
        lesemodus(u, p)
        print("Lesemodus bestanden.")
        karte_telefon(u)
        print("Ankerplätze am Telefon bestanden.")
        karte_farben(u)
        print("Ankerplätze Farben bestanden.")
        seitenfuss(u)
        print("Seitenfuß bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
