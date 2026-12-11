"""Plan Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „kopf“ – Artikelkopf der Strömipedia am Telefon (F24):
python tests/test_plan_p6_kopf.py  oder  pytest tests/test_plan_p6_kopf.py

F24  Am Telefon standen mit Stufe zwei Leisten vor dem Titel: die Suchzeile und die Artikel-Leiste „Bearbeiten / Lesen /
     Kommentieren / ⋯“ – sieben Bedienelemente, der Titel begann bei 206 px. Bis 640 px entfällt die Artikel-Leiste in
     der Leseansicht eines Artikels; ihre Funktionen stehen im Menü „⋯“ rechts in der Suchzeile: „Bearbeiten“,
     „Kommentieren“, dann die Einträge von „Mehr“ in ihren Gruppen. Vier Bedienelemente, der Titel bei 124 px.
     - Ab 641 px (Tablet hochkant), im Editor, auf Übersicht, Trefferseite und „Seite nicht gefunden“ bleibt alles.
     - Schreibt gerade jemand anderes, ist „⋯“ gelb und nennt den Namen (aria-label); im Menü ist „Bearbeiten“ nicht
       zu benutzen und trägt den Namen, wer nicht bearbeiten darf, liest ihn in einer Zeile über den Einträgen.
     - Der Fokus kehrt nach dem Menü zu „⋯“ zurück; der Weg in den Editor und zurück verliert ihn nicht.
     - Die Übung führt am Telefon über „⋯“ zu „Kommentieren“ und „Bearbeiten“.

1. Statisch. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung). Ohne Chromium „übersprungen“. Alle Inhalte
sind Platzhalter."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GELB = "rgb(255, 237, 0)"              # --gelb
REITER = "fremder-reiter-p6-kopf"
ALLE = ["edit", "comment", "share", "---", "history", "fav", "watch", "---", "export", "exportzip", "print", "---",
        "icon", "template", "move", "dup", "---", "del"]


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def abschnitt(text, anfang, ende):
    a = text.index(anfang)
    return text[a:text.index(ende, a + len(anfang))]


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    wiki, css, html, ueb = (lies("app/static/js/wiki.js"), lies("app/static/css/app.css"), lies("app/templates/wiki.html"),
                            lies("app/static/js/uebung/wiki.js"))
    # Der Knopf steht in der Suchzeile hinter „Inhalt“, vor der Trefferliste; im Lesemodus (ohne Stufe) gibt es ihn nicht.
    zeile = abschnitt(html, '<div class="wiki-suchzeile" id="wiki-suchzeile" role="search">', "\n    </div>")
    assert ('<button class="btn secondary small wiki-mehr-knopf" type="button" id="wiki-mehr" aria-haspopup="menu" '
            'title="Weitere Aktionen" aria-label="Mehr: weitere Aktionen"><span aria-hidden="true">⋯</span></button>') in zeile
    assert zeile.index('id="wiki-inhalt-knopf"') < zeile.index('id="wiki-mehr"') < zeile.index('id="zeilen-treffer"')
    assert "wiki-mehr" not in lies("app/templates/wiki_lesemodus.html")
    # Stylesheet: zu sehen nur bis 640 px über einem Artikel (dessen Leiste #pg-more trägt), dort entfällt die Leiste.
    assert ".wiki-mehr-knopf { display: none; }" in css
    block = abschnitt(css, ".wiki-mehr-knopf { display: none; }\n@media (max-width: 640px) {", "\n}\n")
    assert ("body:not(.editing) .wiki-shell:has(#wiki-content > .wiki-head #pg-more) .wiki-suchzeile > .wiki-mehr-knopf {\n"
            "    display: inline-flex;") in block
    assert "body:not(.editing) #wiki-content > .wiki-head:has(#pg-more) { display: none; }" in block
    assert "scroll-margin-top: calc(var(--topbar) + var(--wiki-suchzeile, 0px) + 8px);" in block
    assert ".wiki-mehr-knopf { min-height: 44px; min-width: 44px; padding: 9px 12px; }" in css
    assert (".wiki-mehr-knopf.schreibt, .wiki-mehr-knopf.schreibt:active { background: var(--gelb); "
            "border-color: var(--anthrazit); color: var(--anthrazit); }") in css
    assert "@media (pointer: coarse) and (max-height: 780px) {\n  .menue-schwebend > .menue-trenner { margin: 2px 0; }\n}" in css
    # wiki.js: ein Menü für beide Stellen; die Einträge der Leiste kommen dazu, wenn sie nicht steht.
    assert 'const zeilenMehr = $("#wiki-mehr");' in wiki
    assert "const kopfImMenue = () => !!zeilenMehr && zeilenMehr.offsetWidth > 0;" in wiki
    assert ('if (zeilenMehr) zeilenMehr.addEventListener("click", () => { if (state.current && !state.editor) '
            "pageMenu(zeilenMehr, state.current); });") in wiki
    seite = abschnitt(wiki, "  function pageMenu(anchor, p) {", "const close = S.menueSchwebend(anchor, box);")
    reihen = [seite.index(f'data-a="{a}"') for a in ("edit", "comment", "share", "history")]
    assert reihen == sorted(reihen) and seite.count("`, `") == 4          # „Bearbeiten“ und „Kommentieren“ in der ersten Gruppe
    assert ('${ohneLeiste && ed ? `<button type="button" data-a="edit"${ed.disabled ? \' aria-disabled="true"\' : ""}>'
            "Bearbeiten${wer}</button>` : \"\"}") in seite
    assert 'if (a === "comment") return commentDialog("");' in wiki
    assert "if (knopf.disabled) { if (knopf.title) toast(knopf.title, true); return; }" in wiki
    assert 'zeilenMehr.classList.toggle("schreibt", !!wer);' in wiki
    # Keine Leichen: Der Name im Knopf „Bearbeiten“ (12.11.2026) stand nur am Telefon – dort steht der Knopf nicht mehr.
    for text, name in ((wiki, "wiki.js"), (css, "app.css")):
        assert "ed-schreiber" not in text and "ed-wort" not in text, name
    # Übung: am Telefon über „⋯“ – „Kommentieren“ und „Bearbeiten“ je mit Menüschritt; „Mehr“ trifft den sichtbaren Knopf.
    assert 'const ohneLeiste = () => passt("(max-width: 640px)");' in ueb and 'const MEHR = "#pg-more, #wiki-mehr";' in ueb
    for a in ("comment", "edit"):
        assert f'{{ wenn: ohneLeiste, ziel: MENUE("{a}"),' in ueb, a
    assert ueb.count('wenn: ohneLeiste, ziel: aufSeiteZiel("Übung: Seite lesen", "#wiki-mehr")') == 2
    assert ueb.count('wenn: () => !ohneLeiste(), ziel: aufSeiteZiel("Übung: Seite lesen", "#pg-') == 2
    assert 'warten: { klick: "#pg-more" }' not in ueb and ueb.count("warten: { klick: MEHR }") == 2
    print("Statisch bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def fehlerfrei(s, wo):
    s.sammeln()
    assert not s.fehler, (wo, s.fehler)
    assert not s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth"), (wo, "waagerechter Bildlauf")


def angebot_weg(s):
    """Das Angebot der Einführung schließen, falls es kommt – und warten, bis seine Leiste unten weg ist."""
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
    assert da(s, "!document.querySelector('#einf-nicht-jetzt') && !document.documentElement.classList.contains('fuehrung-leiste')", 5)


def tipp(s, sel, sek=5):
    """Wie s.klick, wartet aber, bis die Mitte des Ziels frei ist (Menü oder Schublade mit Übergang)."""
    ende = time.monotonic() + sek
    while True:
        befund = s.klick(sel)
        if befund is None or time.monotonic() > ende:
            return befund
        s.b.warten(0.2)


SICHTBAR = "((sel) => { const e = document.querySelector(sel); return !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden'; })"
# Was vor dem Titel steht: y des Titels, die sichtbaren Bedienelemente im Inhalt darüber, Lage von Suchzeile und Leiste.
KOPF = """(() => { const h = document.querySelector('h1.seitentitel'); if (!h) return null;
  const oben = h.getBoundingClientRect().top;
  const sicht = (e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && getComputedStyle(e).visibility !== 'hidden'
    && !e.closest('[inert], [hidden]'); };
  const el = [...document.querySelectorAll('#wiki-main button, #wiki-main input, #wiki-main a')].filter(sicht)
    .filter((e) => e.getBoundingClientRect().bottom <= oben + 1);
  const q = (x) => { const e = document.querySelector(x); if (!e || !e.getClientRects().length) return null; const r = e.getBoundingClientRect();
    return [Math.round(r.top), Math.round(r.bottom), Math.round(r.width), Math.round(r.height)]; };
  return { titel: Math.round(oben), elemente: el.map((e) => e.id || e.dataset.mode || (e.closest('.pfad-zurueck-zeile') ? 'eltern' : e.className)),
           leiste: q('#wiki-content > .wiki-head'), mehr: q('#wiki-mehr'), feld: q('#zeilen-suche') }; })()"""
# Das offene schwebende Menü: Einträge („---“ = Strich, „!“ = nicht zu benutzen), Höhen, Lage und was den Fokus hat.
MENUE = """(() => { const m = document.querySelector('.menue-schwebend'); if (!m) return null; const r = m.getBoundingClientRect();
  return { reihe: [...m.children].map((x) => (x.tagName === 'HR' ? '---' : (x.dataset.a || x.className) + (x.getAttribute('aria-disabled') ? '!' : ''))),
           texte: [...m.children].filter((x) => x.tagName !== 'HR').map((x) => x.innerText.replace(/\\s*\\n\\s*/g, ' | ')),
           hoehe: Math.min(...[...m.querySelectorAll('button')].map((b) => b.getBoundingClientRect().height)),
           imBild: r.bottom <= innerHeight && r.top >= 0, rollt: m.scrollHeight > m.clientHeight,
           fokus: (document.activeElement.dataset || {}).a || null, anker: m.menueAnker && m.menueAnker.id }; })()"""
KNOPF = """(() => { const k = document.querySelector('#wiki-mehr'), cs = getComputedStyle(k);
  return { grund: cs.backgroundColor, name: k.getAttribute('aria-label'), titel: k.title, gelb: k.classList.contains('schreibt') }; })()"""


def aufbauen(u):
    """Ein Abschnitt mit einer langen Seite (Überschriften) – angelegt von der Plattform-Verwaltung."""
    def seite(titel, inhalt, eltern=None):
        r = u.adm.post("/api/wiki/pages", json={"title": titel, "parent_id": eltern, "content": f"# {titel}\n\n{inhalt}"})
        assert r.status_code == 201, r.get_json()
        return r.json["page"]
    p = {"abschnitt": seite("Platzhalter Kopf", "Platzhaltertext.")}
    p["lang"] = seite("Platzhalter Gliederung", "".join(f"## Abschnitt {n}\n\n{'Text. ' * 160}\n\n" for n in "ABCD"), p["abschnitt"]["id"])
    return p


def artikel(s, slug):
    s.oeffnen(f"/stroemipedia/{slug}", warten=0.3)
    angebot_weg(s)
    assert da(s, "document.querySelector('h1.seitentitel') && document.querySelector('#pg-more')", 15), slug


def menue_auf(s, knopf):
    assert tipp(s, knopf) is None, knopf
    assert da(s, "document.querySelector('.menue-schwebend button')"), knopf
    # Das Menü setzt den Fokus selbst auf den ersten Eintrag – erst danach weiter (sonst holt es ihn später zurück).
    assert da(s, "document.activeElement && document.activeElement.closest('.menue-schwebend')", 5), knopf
    return s.js(MENUE)


def menue_zu(s):
    s.taste()
    assert da(s, "!document.querySelector('.menue-schwebend')")
    s.b.warten(0.4)                 # das Menü gibt seinen Schritt im Verlauf zurück


def groesse(s, breite, hoehe, slug):
    """Das Fenster auf eine andere Größe stellen und den Artikel dort neu laden."""
    s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=hoehe, deviceScaleFactor=1, mobile=s.touch)
    artikel(s, slug)
    assert da(s, f"innerWidth === {breite}", 5), (breite, s.js("innerWidth"))


def kopf_messen(u, p):
    """Telefon: eine Leiste vor dem Titel, vier Bedienelemente, „⋯“ 44 × 44 px; Tablet hochkant und Rechner: wie zuvor."""
    slug = p["lang"]["slug"]
    s = u.seite("wikiverwaltung", 360, 780, True, angebot=False)
    try:
        for breite, hoehe in ((360, 780), (390, 844), (640, 900)):
            groesse(s, breite, hoehe, slug)
            assert da(s, f"{SICHTBAR}('#wiki-mehr')", 5), breite
            k = s.js(KOPF)
            assert k["leiste"] is None, (breite, k)
            # Seit dem UI/UX-Audit vom 11.12.2026 (V-01) steht über dem Titel einer Unterseite „← Oberseite“ (44 + 6 px).
            assert k["elemente"] == ["wiki-menu", "zeilen-suche", "wiki-inhalt-knopf", "wiki-mehr", "eltern"], (breite, k)
            assert k["titel"] <= 130 + 50, (breite, k)                          # vorher 206
            assert k["mehr"][2] >= 44 and k["mehr"][3] >= 44, (breite, k)       # Tippfläche gemessen
            assert k["feld"][2] >= 150, (breite, k)                             # das Suchfeld bleibt benutzbar
            p_ = s.punkt("#wiki-mehr")
            assert p_ and p_["trifft"], (breite, p_)
            fehlerfrei(s, f"Kopf {breite}")
        # Ab 641 px bleibt die Artikel-Leiste (mit Pfad) – „⋯“ der Suchzeile steht nicht, das Menü „Mehr“ beginnt wie bisher.
        groesse(s, 768, 1024, slug)
        k = s.js(KOPF)
        assert k["leiste"] and k["mehr"] is None and "pg-more" in k["elemente"] and "pg-edit" in k["elemente"], k
        m = menue_auf(s, "#pg-more")
        assert m["reihe"][:2] == ["share", "---"] and "edit" not in m["reihe"] and "comment" not in m["reihe"] and m["anker"] == "pg-more", m
        menue_zu(s)
        fehlerfrei(s, "Kopf 768")
    finally:
        s.schliessen()
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        artikel(s, slug)
        k = s.js(KOPF)
        assert k["leiste"] and k["mehr"] is None and k["elemente"][-1] == "pg-more", k
        m = menue_auf(s, "#pg-more")
        assert m["reihe"][0] == "history" and "edit" not in m["reihe"] and "comment" not in m["reihe"], m
        menue_zu(s)
        fehlerfrei(s, "Kopf 1280")
    finally:
        s.schliessen()


def menue_telefon(u, p):
    """„⋯“ der Suchzeile: „Bearbeiten“, „Kommentieren“, dann die Gruppen von „Mehr“ – jeder Eintrag 44 px; „Kommentieren“
    öffnet den Dialog, „Bearbeiten“ den Editor, „Lesen“ führt zurück."""
    slug = p["lang"]["slug"]
    s = u.seite("wikiverwaltung", 360, 780, True, angebot=False)
    try:
        artikel(s, slug)
        m = menue_auf(s, "#wiki-mehr")
        assert m["reihe"] == ALLE and m["anker"] == "wiki-mehr" and m["fokus"] == "edit", m
        assert m["texte"][:3] == ["Bearbeiten", "Kommentieren", "Teilen"], m
        # Am kleinen Telefon passen alle 14 Einträge unter den Knopf, ohne dass das Menü in sich rollt.
        assert m["hoehe"] >= 44 and m["imBild"] and not m["rollt"], m
        # Zwei Tipps bis „Kommentieren“: Der Dialog geht auf, nichts wird gespeichert.
        assert tipp(s, ".menue-schwebend [data-a=\"comment\"]") is None
        assert da(s, "document.querySelector('dialog[open] #c-text')"), "Kommentar-Dialog"
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')")
        s.b.warten(0.4)
        # Zwei Tipps bis „Bearbeiten“: der Editor mit seiner Leiste, die Suchzeile steht dort nicht.
        menue_auf(s, "#wiki-mehr")
        assert tipp(s, ".menue-schwebend [data-a=\"edit\"]") is None
        assert da(s, "document.body.classList.contains('editing') && document.querySelector('#ed-read')", 20), "Editor"
        assert not s.js(f"{SICHTBAR}('#wiki-mehr')") and s.js(f"{SICHTBAR}('.wiki-head.editing-head')")
        assert da(s, "document.querySelector('.toastui-editor-ww-container .ProseMirror')", 20)
        # Zurück ins Lesen: wieder eine Leiste, „⋯“ steht da.
        assert tipp(s, "#ed-read") is None
        assert da(s, f"!document.body.classList.contains('editing') && {SICHTBAR}('#wiki-mehr')", 20), "zurück im Lesen"
        assert s.js(KOPF)["leiste"] is None
        # „In den Papierkorb“ am Ende trifft – die Rückfrage folgt, nichts wird gelöscht.
        menue_auf(s, "#wiki-mehr")
        assert tipp(s, ".menue-schwebend [data-a=\"del\"]") is None
        assert da(s, "document.querySelector('dialog[open]') && /Papierkorb/.test(document.querySelector('dialog[open]').textContent)"), "Rückfrage"
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')")
        fehlerfrei(s, "Menü 360")
        # Übersicht, Trefferseite, „Seite nicht gefunden“: keine Seite offen – kein „⋯“, die Überschrift bleibt.
        for pfad, titel in (("/stroemipedia", "Strömipedia"), ("/stroemipedia?suche=Platzhalter", "Suche"),
                            ("/stroemipedia/platzhalter-gibt-es-nicht", "Seite nicht gefunden")):
            s.oeffnen(pfad, warten=0.3)
            assert da(s, f"document.querySelector('#wiki-content > .wiki-head h1') && document.querySelector('#wiki-content > .wiki-head h1').textContent.startsWith('{titel}')", 15), pfad
            assert s.js(f"{SICHTBAR}('#wiki-content > .wiki-head')") and not s.js(f"{SICHTBAR}('#wiki-mehr')"), pfad
            assert s.js(f"{SICHTBAR}('#wiki-menu')") and s.js(f"{SICHTBAR}('#zeilen-suche')"), pfad
        s.sammeln()                     # die Antwort 404 auf die fehlende Seite ist gewollt – kein Befund
        s.fehler[:] = [f for f in s.fehler if "platzhalter-gibt-es-nicht" not in f]
        fehlerfrei(s, "andere Ansichten 360")
    finally:
        s.schliessen()
    # Mitglied: liest und kommentiert – „Kommentieren“ zuerst, kein „Bearbeiten“.
    s = u.seite("mitglied", 390, 844, True, angebot=False)
    try:
        artikel(s, slug)
        k = s.js(KOPF)
        assert k["leiste"] is None and k["elemente"] == ["wiki-menu", "zeilen-suche", "wiki-inhalt-knopf", "wiki-mehr", "eltern"], k
        m = menue_auf(s, "#wiki-mehr")
        assert m["reihe"] == ["comment", "---", "history", "fav", "watch", "---", "export", "exportzip", "print"], m
        menue_zu(s)
        fehlerfrei(s, "Menü Mitglied 390")
    finally:
        s.schliessen()


def puls(u, seiten_id, weg=False):
    body = {"reiter": REITER, "weg": True} if weg else {"reiter": REITER, "page_id": seiten_id, "modus": "schreiben"}
    r = u.adm.post("/api/wiki/praesenz", json=body)
    assert r.status_code == 200, r.get_json()


def schreiber(u, p):
    """Jemand anderes hat die Seite im Editor: „⋯“ ist gelb und nennt den Namen, „Bearbeiten“ im Menü ist nicht zu
    benutzen und trägt ihn; wer nicht bearbeiten darf, liest ihn über den Einträgen. Ist die Seite frei, ist alles weg."""
    slug, pid = p["lang"]["slug"], p["lang"]["id"]
    name = u.sql("SELECT name FROM users WHERE email = 'admin@example.org'")[0]["name"]
    puls(u, pid)
    s = u.seite("wikiverwaltung", 390, 844, True, angebot=False)
    try:
        artikel(s, slug)
        assert da(s, "document.querySelector('#wiki-mehr.schreibt')", 10), "Marke"
        k = s.js(KNOPF)
        assert k["grund"] == GELB and k["name"] == f"Mehr: weitere Aktionen – {name} bearbeitet gerade", k
        assert name in k["titel"], k
        m = menue_auf(s, "#wiki-mehr")
        assert m["reihe"][:3] == ["edit!", "comment", "share"] and m["texte"][0] == f"Bearbeiten | {name} bearbeitet", m
        assert m["fokus"] == "edit", m                                      # erreichbar, nur nicht zu benutzen
        assert s.js("getComputedStyle(document.querySelector('.menue-schwebend .praesenz')).backgroundColor") == GELB
        # Ein Tipp sagt, warum – der Editor geht nicht auf.
        assert tipp(s, ".menue-schwebend [data-a=\"edit\"]") is None
        assert da(s, f"document.getElementById('toast').textContent.includes('{name} bearbeitet diese Seite gerade')", 5)
        assert not s.js("document.body.classList.contains('editing')")
        # Die Seite wird frei: Marke und Sperre gehen von selbst weg.
        puls(u, pid, weg=True)
        assert da(s, "!document.querySelector('#wiki-mehr.schreibt')", 20), "wieder frei"
        k = s.js(KNOPF)
        assert k["grund"] != GELB and k["name"] == "Mehr: weitere Aktionen" and k["titel"] == "Weitere Aktionen", k
        m = menue_auf(s, "#wiki-mehr")
        assert m["reihe"][0] == "edit" and m["texte"][0] == "Bearbeiten", m
        menue_zu(s)
        fehlerfrei(s, "Schreiber 390")
    finally:
        s.schliessen()
    puls(u, pid)
    s = u.seite("mitglied", 390, 844, True, angebot=False)
    try:
        artikel(s, slug)
        assert da(s, "document.querySelector('#wiki-mehr.schreibt')", 10), "Marke Mitglied"
        assert s.js(KNOPF)["name"] == f"Mehr: weitere Aktionen – {name} bearbeitet gerade"
        m = menue_auf(s, "#wiki-mehr")
        assert m["reihe"][:2] == ["menue-notiz", "comment"] and m["texte"][0] == f"{name} bearbeitet" and m["fokus"] == "comment", m
        menue_zu(s)
        fehlerfrei(s, "Schreiber Mitglied 390")
    finally:
        s.schliessen()
        puls(u, pid, weg=True)


def eingabetaste(s):
    """Enter wie von der Tastatur – mit Zeichen, sonst löst Chromium an einem Knopf keinen Klick aus."""
    s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13, text="\r")
    s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)


def tastatur(u, p):
    """Schmales Fenster mit Tastatur (600 px, Maus): Esc gibt den Fokus an „⋯“ zurück; der Weg in den Editor landet auf
    dem gedrückten Umschalter, der Weg zurück auf „⋯“."""
    s = u.seite("wikiverwaltung", 600, 800, False, angebot=False)
    try:
        artikel(s, p["lang"]["slug"])
        assert da(s, f"{SICHTBAR}('#wiki-mehr')", 5)
        s.js("document.querySelector('#wiki-mehr').focus(); true")
        eingabetaste(s)
        assert da(s, "document.activeElement && document.activeElement.dataset.a === 'edit'", 5), s.js(MENUE)
        s.taste("ArrowDown", "ArrowDown", 40)
        assert da(s, "document.activeElement.dataset.a === 'comment'", 3), s.js(MENUE)
        menue_zu(s)
        assert da(s, "document.activeElement && document.activeElement.id === 'wiki-mehr'", 3)
        eingabetaste(s)
        assert da(s, "document.activeElement && document.activeElement.dataset.a === 'edit'", 5), s.js(MENUE)
        eingabetaste(s)
        assert da(s, "document.body.classList.contains('editing') && document.querySelector('#ed-read')", 20), "Editor"
        assert da(s, "document.activeElement && document.activeElement.matches('.mode-toggle button.on')", 5), \
            s.js("document.activeElement.outerHTML.slice(0, 120)")
        s.js("document.querySelector('#ed-read').focus(); true")
        eingabetaste(s)
        assert da(s, f"!document.body.classList.contains('editing') && {SICHTBAR}('#wiki-mehr')", 20), "zurück im Lesen"
        assert da(s, "document.activeElement && document.activeElement.id === 'wiki-mehr'", 5), \
            s.js("document.activeElement.outerHTML.slice(0, 120)")
        fehlerfrei(s, "Tastatur 600")
    finally:
        s.schliessen()


def sprung(u, p):
    """Ein Sprung aus „Inhalt“ legt die Überschrift am Telefon dicht unter die Kopfleiste (die Suchzeile rollt beim
    Runterrollen weg) – nicht mehr 72 px tiefer für eine Leiste, die dort nicht steht."""
    s = u.seite("wikiverwaltung", 390, 844, True, angebot=False)
    try:
        artikel(s, p["lang"]["slug"])
        assert da(s, f"{SICHTBAR}('#wiki-inhalt-knopf')", 5)
        assert tipp(s, "#wiki-inhalt-knopf") is None
        assert da(s, "document.querySelectorAll('#wiki-inhalt.open .toc-list a').length === 4")
        assert tipp(s, "#wiki-inhalt.open .toc-list li:nth-child(3) a") is None
        lage = """(() => { const h = [...document.querySelectorAll('#article h2')][2].getBoundingClientRect();
          const kopf = document.querySelector('header.bauchbinde').getBoundingClientRect().bottom;
          return Math.round(h.top - kopf); })()"""
        assert da(s, f"scrollY > 400 && {lage} >= 0 && {lage} <= 24", 8), s.js(f"[scrollY, {lage}]")
        s.b.warten(0.5)
        assert 0 <= s.js(lage) <= 24, s.js(lage)
        fehlerfrei(s, "Sprung 390")
    finally:
        s.schliessen()


def uebung(u):
    """Die Übung „Strömipedia“, Grundteil (Lesen, Suchen, Kommentieren, Bearbeiten), am Telefon ganz durch: Die Schritte
    zu „Kommentieren“ und „Bearbeiten“ gehen dort über „⋯“ der Suchzeile."""
    befunde = u.durchlauf("wiki", "grund", 390, 844, touch=True)
    assert not befunde, befunde


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser: übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        p = aufbauen(u)
        for name, teil in (("Kopf messen", kopf_messen), ("Menü am Telefon", menue_telefon), ("Schreiber", schreiber),
                           ("Tastatur", tastatur), ("Sprung", sprung)):
            teil(u, p)
            print(f"{name} bestanden.")
        uebung(u)
        print("Übung bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print("ok")
