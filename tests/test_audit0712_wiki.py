"""Audit vom 07.12.2026, Paket „wiki“ (Strömipedia):
python tests/test_audit0712_wiki.py  oder  pytest tests/test_audit0712_wiki.py

A16  Das Inhaltsverzeichnis ist in jeder Ansicht und Breite mit einem Klick erreichbar: Entweder steht die Spalte da oder
     ein Knopf „Inhalt“. Zwischen 1024 und 1180 px steht er mit Stufe in der Artikel-Leiste (vorher nur im Menü „Mehr“),
     im Lesemodus in der Pfadzeile; am Finger bleibt „Inhalt“ ab 1181 px stehen, solange die Gliederung ausgeblendet ist.
A12  Randhinweis an seitlich rollenden Tabellen: deutlicher (24 px, --abdunkeln) und auch dann gesetzt, wenn der Browser
     kein Bild zeichnet (Seite im Hintergrund – der ResizeObserver meldet dann nicht).
A22  Lange Links brechen um – im Artikel, im Titel einer Klappbox und in den Listen unter dem Artikel; bei 320 px kein
     waagerechter Bildlauf. In Tabellen entscheidet weiter die Zelle.
A9   Links auf Flächen (Hervorhebung, Marke einer kommentierten Stelle, gelb hinterlegter Text, Kopfzelle, Code,
     Klappbox-Titel, Zitat, Callouts) mit mindestens 4,5 : 1 – in der Leseansicht, im Lesemodus und im Editor.

1. Statisch. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung). Ohne Chromium „übersprungen“.
Alle Inhalte sind Platzhalter."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUNKELROT = "rgb(179, 0, 14)"          # --rot-auf-flaeche
LANG = "https://www.example.org/platzhalter/pfad_ohne_trennstelle_" + "abcdefghij" * 9 + ".html"
LANGER_TITEL = "Platzhalterseitentitelohnetrennstelle_mit_sehr_vielen_Zeichen_2026_v2.pdf"
BREIT = ("| Stufe | Lesen | Kommentieren | Bearbeiten | Anlegen | Freigeben | Veröffentlichen | Importieren |\n"
         "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
         "| Platzhalter | ja | ja | freigegebene | nein | nein | nein | nein |\n"
         "| Platzhalter | ja | ja | eigene | ja | eigene | nein | nein |\n")
FARBEN = ("rosa", "pfirsich", "sonne", "mint", "himmel", "flieder", "sand", "stein")


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def abschnitt(text, anfang, ende):
    a = text.index(anfang)
    return text[a:text.index(ende, a + len(anfang))]


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    wiki, md, css = lies("app/static/js/wiki.js"), lies("app/static/js/markdown.js"), lies("app/static/css/app.css")
    # A16: derselbe Knopf wie im Lesemodus in der Artikel-Leiste der Leseansicht, nicht im Editor; eine Schublade.
    knopf = ('\'<button class="btn secondary small kopfknopf kopfknopf-wort lese-inhalt-knopf hidden" type="button" '
             'aria-controls="wiki-inhalt" aria-expanded="false">Inhalt</button>\'')
    assert knopf in abschnitt(wiki, "  const inhaltKnopf = () =>", ";")
    assert wiki.count("${inhaltKnopf()}") == 1 and "${tocKnopf()}${inhaltKnopf()}" in wiki
    assert 'MD.inhaltEinrichten(shell, ["#wiki-inhalt-knopf", ".lese-inhalt-knopf"], tocEl);' in wiki
    assert '"#wiki-inhalt-knopf, .lese-inhalt-knopf"' in abschnitt(wiki, "  const tocImMenue = () => {", "};")
    block = abschnitt(css, "@media (min-width: 1024px) and (max-width: 1180px) {\n  .wiki-head .kopfknopf.lese-inhalt-knopf", "\n}")
    assert ".wiki-head .kopfknopf.lese-inhalt-knopf:not(.hidden) { display: inline-flex; flex: none; }" in block
    assert ".wiki-head > .lese-inhalt-knopf { margin-left: auto; }" in block
    assert ".wiki-shell.lesemodus .wiki-head > .lese-inhalt-knopf" not in css
    assert ".btn-row #pg-share, body:not(.toc-aus) .btn-row #pg-toc, .editing-head .btn-row #pg-toc { display: none; }" in css
    # A12: breiter, dunkler; Nachmessen ohne Bild – gebündelt, nicht beim Umbau (B4 bleibt).
    rand = abschnitt(css, ".tabelle-rand::before, .tabelle-rand::after {", ".tabelle-rand.mehr-links::before")
    assert "width: 24px;" in rand and rand.count("var(--abdunkeln), transparent") == 2 and "--abdunkeln-leicht" not in rand
    hinweis = abschnitt(md, "  function randhinweis(boxen) {", "\n  }\n")
    assert "const offen = boxen.filter((box) => box.isConnected && !randGemeldet.has(box));" in hinweis
    assert "}, RAND_FRIST);" in hinweis and "boxen.forEach((box) => randGemeldet.add(box));" in md
    # A22: Links brechen überall, in Tabellen nach der Zelle; Listen unter dem Artikel und Klappbox-Titel.
    for regel in (".wiki-content a { overflow-wrap: anywhere; }", ".wiki-content :is(th, td) a { overflow-wrap: inherit; }",
                  ".children-list { margin-top: 30px; border-top: 1px solid var(--linie); padding-top: 12px; overflow-wrap: anywhere; }"):
        assert regel in css, regel
    assert "overflow-wrap: anywhere;" in abschnitt(css, "details.accordion > summary {", "}")
    # A9: die Flächen im Artikel in der Liste „Text auf hellen Flächen“, die Fläche im Link, und der Editor.
    liste = abschnitt(css, ":is(.notice, .note-box, .mail-bericht,", "{ color: var(--rot-auf-flaeche); }")
    assert ".wiki-content :is(mark, .tc-gelb, th, code), details.accordion > summary," in liste
    assert ".wiki-content a:not(.btn) :is(mark, code) { color: var(--rot-auf-flaeche); }" in css
    editor = abschnitt(css, "/* Links auf Flächen im Editor", "{ color: var(--rot-auf-flaeche); }")
    for teil in (':is(mark, .tc-gelb, th, code, blockquote, [class^="co-"], [class*=" co-"], [class*="coz-"], .ak-titel) a:not(',
                 'a:not([href*="/media/wiki/"]) :is(mark, code)'):
        assert teil in editor, teil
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


def breite(s, b, hoehe=800):
    s.b.rufen("Emulation.setDeviceMetricsOverride", width=b, height=hoehe, deviceScaleFactor=1, mobile=s.touch)


# Wo das Inhaltsverzeichnis steht: die Spalte (mit Einträgen, im Fenster) und jeder sichtbare Knopf „Inhalt“.
VERZEICHNIS = """(() => {
  const sicht = (el) => { if (!el) return false; const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && r.right > 0 && r.left < innerWidth; };
  const toc = document.querySelector('.wiki-rail #toc');
  return { spalte: !!toc && !!toc.querySelector('a') && sicht(toc),
           knoepfe: ['#pg-toc', '#wiki-inhalt-knopf', '.lese-inhalt-knopf'].filter((sel) => sicht(document.querySelector(sel))) }; })()"""
TREFFER = """((sel) => { const el = document.querySelector(sel); const r = el.getBoundingClientRect();
  const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { b: Math.round(r.width), h: Math.round(r.height), trifft: !!t && (t === el || el.contains(t)) }; })"""
# Kontrast jedes Linktexts gegen die Fläche darunter (deckende Hintergründe bis zum ersten undurchsichtigen).
KONTRAST = """((wurzel) => {
  const rgb = (s) => { const m = /rgba?\\(([^)]+)\\)/.exec(s); if (!m) return null; const t = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number);
    return { r: t[0], g: t[1], b: t[2], a: t.length > 3 ? t[3] : 1 }; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const flaeche = (el) => { for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c && c.a === 1) return c; }
    return { r: 255, g: 255, b: 255, a: 1 }; };
  const aus = [];
  document.querySelectorAll(wurzel + ' a').forEach((a) => {
    if (a.classList.contains('h-anchor') || !a.getClientRects().length) return;
    const lauf = document.createTreeWalker(a, NodeFilter.SHOW_TEXT);
    for (let n = lauf.nextNode(); n; n = lauf.nextNode()) { if (!n.textContent.trim()) continue; const el = n.parentElement;
      const fg = rgb(getComputedStyle(el).color), bg = flaeche(el), l1 = lum(fg), l2 = lum(bg);
      aus.push([n.textContent.trim().slice(0, 30), getComputedStyle(el).color, Math.round((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05) * 100) / 100]); }
  });
  return aus; })"""


def aufbauen(u):
    """Ein freigegebener Abschnitt mit: einer Seite mit Überschriften (A16), einer mit breiten Tabellen (A12), einer mit
    langen Links samt Unterseite mit langem Titel (A22) und einer mit Links auf allen Flächen (A9)."""
    def seite(titel, inhalt, eltern=None):
        r = u.adm.post("/api/wiki/pages", json={"title": titel, "parent_id": eltern, "content": f"# {titel}\n\n{inhalt}"})
        assert r.status_code == 201, r.get_json()
        return r.json["page"]
    p = {"abschnitt": seite("Platzhalter Audit", "Platzhaltertext.")}
    oben = p["abschnitt"]["id"]
    p["inhalt"] = seite("Platzhalter Gliederung", "".join(f"## Abschnitt {n}\n\n{'Text. ' * 120}\n\n" for n in "ABCD"), oben)
    p["tabellen"] = seite("Platzhalter Tabellen", f"{BREIT}\n:::info\nIm Callout:\n\n{BREIT}\n:::\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n", oben)
    p["links"] = seite("Platzhalter Links", f"Im Text [{LANG}]({LANG}) und weiter.\n\n- [{LANG}]({LANG})\n\n"
                       f":::accordion [{LANG}]({LANG})\nText\n:::\n\n| Quelle | Adresse |\n| --- | --- |\n| Platzhalter | [{LANG}]({LANG}) |\n", oben)
    p["lang"] = seite(LANGER_TITEL, f"Verweis nach [oben](/stroemipedia/{p['links']['slug']}).", p["links"]["id"])
    flaechen = ("[==Link in Hervorhebung==](https://example.org/a) und <mark>markiert mit <a href=\"https://example.org/b\">Link im mark</a></mark>.\n\n"
                "{{gelb:Hinweis mit [Link in Gelb](https://example.org/c)}} und [`link im code`](https://example.org/d).\n\n"
                "> [Link im Zitat](https://example.org/e)\n\n"
                "| Kopf mit [Link im Kopf](https://example.org/f) | Zelle |\n| --- | --- |\n| [Link in Zelle](https://example.org/g) | Text |\n\n"
                + "".join(f":::{art}\n[Link {art}](https://example.org/{art})\n:::\n\n" for art in ("info", "warning", "danger", "success", "note"))
                + "".join(f":::info 💡 farbe:{f}\n[Link {f}](https://example.org/{f})\n:::\n\n" for f in FARBEN)
                + ":::accordion Klappbox mit [Link im Titel](https://example.org/i)\nText\n:::\n")
    p["flaechen"] = seite("Platzhalter Flächen", flaechen, oben)
    r = u.adm.post(f"/api/wiki/pages/{p['flaechen']['id']}/comments", json={"body": "Platzhalter", "quote": "Link in Zelle"})
    assert r.status_code == 201, r.get_json()
    r = u.adm.put(f"/api/wiki/pages/{oben}/share", json={"is_public": True, "public_children": True})
    assert r.status_code == 200, r.get_json()
    return p


def a16_erreichbar(u, p):
    """Bei 768 bis 1280 px steht in jeder Ansicht die Spalte oder genau ein Knopf „Inhalt“; der Knopf der Artikel-Leiste
    öffnet die Schublade von rechts, Esc gibt ihm den Fokus zurück, das Menü „Mehr“ führt dann kein Inhaltsverzeichnis."""
    for rolle in ("wikiverwaltung", "mitglied", "pruefer"):          # pruefer: ohne Stufe im Wiki – Lesemodus
        s = u.seite(rolle, 1280, 800, False)
        try:
            for b in (768, 1023, 1024, 1100, 1180, 1181, 1279, 1280):
                breite(s, b)
                s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
                angebot_weg(s)
                assert da(s, "document.querySelectorAll('#toc a').length === 4", 15), (rolle, b)
                v = s.js(VERZEICHNIS)
                assert v["spalte"] or len(v["knoepfe"]) == 1, (rolle, b, v)
                if b <= 1180:
                    assert not v["spalte"] and v["knoepfe"] == ["#wiki-inhalt-knopf" if b < 1024 else ".lese-inhalt-knopf"], (rolle, b, v)
                else:
                    assert v["spalte"] and v["knoepfe"] == ([] if rolle == "pruefer" else ["#pg-toc"]), (rolle, b, v)
                if b == 1100:
                    t = s.js(f"({TREFFER})('.lese-inhalt-knopf')")
                    assert t["trifft"] and t["h"] >= 24, (rolle, t)
                    assert s.klick(".lese-inhalt-knopf") is None
                    assert da(s, "document.querySelector('#wiki-inhalt.open') && document.querySelector('.lese-inhalt-knopf').getAttribute('aria-expanded') === 'true'"), rolle
                    assert da(s, "Math.round(document.getElementById('wiki-inhalt').getBoundingClientRect().right) === document.documentElement.clientWidth", 3), rolle
                    assert s.js("document.querySelectorAll('#wiki-inhalt a').length") == 4
                    s.taste()
                    assert da(s, "!document.querySelector('#wiki-inhalt.open') && document.activeElement.classList.contains('lese-inhalt-knopf')"), rolle
                    if rolle != "pruefer":
                        s.b.warten(0.4)                 # die Schublade gibt ihren Schritt im Verlauf zurück
                        assert s.klick("#pg-more") is None and da(s, "document.querySelector('.tree-menu button')"), rolle
                        assert not s.js("!!document.querySelector('.tree-menu [data-a=\"toc\"]')"), rolle
                        s.taste()
                        assert da(s, "!document.querySelector('.tree-menu')"), rolle
                        s.b.warten(0.6)
                        # Die Artikel-Leiste bleibt eine Zeile.
                        m = s.js("[...document.querySelectorAll('.wiki-head .btn-row > *')].filter((e) => e.offsetWidth)"
                                 ".map((e) => Math.round(e.getBoundingClientRect().top + e.getBoundingClientRect().height / 2))")
                        assert max(m) - min(m) <= 1, (rolle, m)
                fehlerfrei(s, f"A16 {rolle} {b}")
        finally:
            s.schliessen()
    # Am Finger: 1024 px (Tablet quer) mit 44 px; ab 1181 px bleibt „Inhalt“ stehen, solange die Gliederung ausgeblendet ist.
    s = u.seite("wikiverwaltung", 1024, 768, True)
    try:
        s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
        angebot_weg(s)
        assert da(s, "document.querySelector('.lese-inhalt-knopf:not(.hidden)')", 15)
        t = s.js(f"({TREFFER})('.lese-inhalt-knopf')")
        assert t["trifft"] and t["h"] >= 44 and t["b"] >= 44, t
        assert s.js("document.querySelector('.wiki-head').offsetHeight") <= 64
        assert s.klick(".lese-inhalt-knopf") is None and da(s, "document.querySelector('#wiki-inhalt.open')")
        s.taste()
        assert da(s, "!document.querySelector('#wiki-inhalt.open')")
        fehlerfrei(s, "A16 Touch 1024")
        breite(s, 1194, 834)
        s.js("localStorage.setItem('stroemis-toc-aus', '1'); true")
        s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
        assert da(s, "document.querySelectorAll('#toc a').length === 4 && document.body.classList.contains('toc-aus')", 15)
        v = s.js(VERZEICHNIS)
        assert not v["spalte"] and v["knoepfe"] == ["#pg-toc"], v
        t = s.js(f"({TREFFER})('#pg-toc')")
        assert t["trifft"] and t["h"] >= 44, t
        assert s.klick("#pg-toc") is None
        assert da(s, "!document.body.classList.contains('toc-aus')")
        v = s.js(VERZEICHNIS)
        assert v["spalte"] and v["knoepfe"] == [], v                  # die Spalte steht wieder, der Knopf weicht
        assert s.js("!!document.activeElement.closest('#toc')")       # der Fokus geht zur Gliederung, nicht auf die Seite
        assert s.js("document.querySelector('.wiki-head').offsetHeight") <= 64
        fehlerfrei(s, "A16 Touch 1194")
    finally:
        s.schliessen()


def a16_uebung(u):
    """Die Übung „Lesen“ führt zwischen 1024 und 1180 px über „Inhalt“ in der Artikel-Leiste (vorher über das Menü „Mehr“,
    das den Eintrag dort nicht mehr hat) – der ganze Grundteil läuft bei 1100 px durch."""
    befunde = u.durchlauf("wiki", "grund", 1100, 800, touch=False)
    assert not befunde, befunde
    js = lies("app/static/js/uebung/wiki.js")
    assert 'const INHALT_KNOPF = "#wiki-inhalt-knopf, .lese-inhalt-knopf";' in js and 'MENUE("toc")' not in js


def a12_randhinweis(u, p):
    """Der Hinweis steht an jeder rollenden Tabelle direkt nach dem Laden (375 und 320 px), ist 24 px breit und an der
    Kante mit --abdunkeln gefüllt; meldet der ResizeObserver nicht (Seite im Hintergrund), misst die Frist nach."""
    for rolle in ("wikiverwaltung", "pruefer"):
        s = u.seite(rolle, 375, 800, True)
        try:
            for b in (375, 320):
                breite(s, b)
                s.oeffnen(f"/stroemipedia/{p['tabellen']['slug']}", warten=0.3)
                angebot_weg(s)
                assert da(s, "document.querySelectorAll('#article .tabelle-rand.mehr-rechts').length === 2", 15), (rolle, b)
                t = s.js("""[...document.querySelectorAll('#article .tabelle-rand')].map((r) => { const box = r.firstElementChild, st = getComputedStyle(r, '::after');
                  return [box.scrollWidth - box.clientWidth > 1, r.classList.contains('mehr-rechts'), st.opacity, st.width, st.backgroundImage, st.pointerEvents]; })""")
                assert [x[:2] for x in t] == [[True, True], [True, True], [False, False]], (rolle, b, t)
                for x in t[:2]:
                    assert x[2] == "1" and x[3] == "24px" and x[5] == "none", (rolle, b, x)
                    assert x[4] == "linear-gradient(to left, rgba(60, 60, 59, 0.55), rgba(0, 0, 0, 0))", (rolle, b, x)
                assert t[2][2] == "0", t
                fehlerfrei(s, f"A12 {rolle} {b}")
            # Ohne Meldung des ResizeObserver (wie in einem Reiter im Hintergrund): Die Frist setzt den Hinweis trotzdem.
            s.b.rufen("Page.addScriptToEvaluateOnNewDocument",
                      source="window.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };")
            s.oeffnen(f"/stroemipedia/{p['tabellen']['slug']}", warten=0.3)
            assert da(s, "document.querySelectorAll('#article .tabelle-rand.mehr-rechts').length === 2", 15), rolle
            assert s.js("document.querySelectorAll('#article .tabelle-rand').length") == 3
        finally:
            s.schliessen()


def a22_lange_links(u, p):
    """320 px, Finger und Maus, mit Stufe und im Lesemodus: kein waagerechter Bildlauf, kein Link ragt über den Rand – auch
    im Klappbox-Titel und in den Listen unter dem Artikel; in der Tabelle erbt der Link den Umbruch der Zelle."""
    for rolle, touch in (("wikiverwaltung", True), ("wikiverwaltung", False), ("pruefer", True)):
        s = u.seite(rolle, 320, 800, touch)
        try:
            for seite in ("links", "lang"):
                s.oeffnen(f"/stroemipedia/{p[seite]['slug']}", warten=0.3)
                angebot_weg(s)
                assert da(s, "document.querySelector('#article a')", 15), (rolle, seite)
                if seite == "links" and rolle != "pruefer":          # der lange Titel unter „Unterseiten“ und „Was hierher verweist“
                    assert da(s, "document.querySelector('#pg-unterseiten a') && document.querySelector('#pg-backlinks a')", 10), rolle
                raus = s.js("""(() => { const cw = document.documentElement.clientWidth;
                  const rollt = (e) => { for (let x = e.parentElement; x && x !== document.body; x = x.parentElement) { const o = getComputedStyle(x).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden') return true; } return false; };
                  return [...document.querySelectorAll('#wiki-content a')].filter((a) => a.getClientRects().length && !rollt(a)
                    && Math.max(...[...a.getClientRects()].map((r) => r.right)) > cw + 0.5).map((a) => a.textContent.slice(0, 30)); })()""")
                assert raus == [], (rolle, touch, seite, raus)
                fehlerfrei(s, f"A22 {rolle} {'Finger' if touch else 'Maus'} {seite}")
            s.oeffnen(f"/stroemipedia/{p['links']['slug']}", warten=0.3)
            assert da(s, "document.querySelector('#article td a')", 15)
            u_ = s.js("[getComputedStyle(document.querySelector('#article p a')).overflowWrap, getComputedStyle(document.querySelector('#article td a')).overflowWrap,"
                      " getComputedStyle(document.querySelector('#article td a').closest('td')).overflowWrap, getComputedStyle(document.querySelector('#article summary')).overflowWrap]")
            assert u_[0] == "anywhere" and u_[1] == u_[2] and u_[3] == "anywhere", u_
        finally:
            s.schliessen()


def a9_links_auf_flaechen(u, p):
    """Jeder Linktext auf der Seite mit allen Flächen hat mindestens 4,5 : 1 – Leseansicht (mit Marke der kommentierten
    Stelle), Lesemodus und Editor; auf Flächen steht das dunkle Rot."""
    for rolle in ("wikiverwaltung", "pruefer"):
        s = u.seite(rolle, 1280, 900, False)
        try:
            s.oeffnen(f"/stroemipedia/{p['flaechen']['slug']}", warten=0.3)
            angebot_weg(s)
            assert da(s, "document.querySelectorAll('#article .callout a').length === 13", 15), rolle
            if rolle == "wikiverwaltung":
                assert da(s, "document.querySelector('#article a mark.cq')", 10)
            s.js("document.querySelectorAll('#article details').forEach((d) => { d.open = true; }); true")
            k = s.js(f"{KONTRAST}('#article')")
            assert len(k) >= 21 and all(x[2] >= 4.5 for x in k), (rolle, [x for x in k if x[2] < 4.5])
            farbe = {x[0]: x[1] for x in k}
            for text in ("Link in Hervorhebung", "Link im mark", "Link in Gelb", "link im code", "Link im Kopf", "Link im Titel",
                         "Link im Zitat", "Link flieder") + (("Link in Zelle",) if rolle == "wikiverwaltung" else ()):
                assert farbe[text] == DUNKELROT, (rolle, text, farbe[text])
            fehlerfrei(s, f"A9 {rolle}")
            if rolle == "wikiverwaltung":
                s.js("document.getElementById('pg-edit').click(); true")
                ww = ".toastui-editor-ww-container .toastui-editor-contents"
                assert da(s, f"document.body.classList.contains('editing') && document.querySelectorAll('{ww} a').length >= 18", 30)
                k = s.js(f"{KONTRAST}('{ww}')")
                assert len(k) >= 18 and all(x[2] >= 4.5 for x in k), [x for x in k if x[2] < 4.5]
                farbe = {x[0]: x[1] for x in k}
                for text in ("Link in Hervorhebung", "link im code", "Link im Kopf", "Link im Zitat", "Link info", "Link flieder", "Link im Titel"):
                    assert farbe[text] == DUNKELROT, (text, farbe[text])
                fehlerfrei(s, "A9 Editor")
        finally:
            s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        p = aufbauen(u)
        a16_erreichbar(u, p)
        print("A16 Inhaltsverzeichnis bestanden.")
        a16_uebung(u)
        print("A16 Übung bei 1100 px bestanden.")
        a12_randhinweis(u, p)
        print("A12 Randhinweis bestanden.")
        a22_lange_links(u, p)
        print("A22 lange Links bestanden.")
        a9_links_auf_flaechen(u, p)
        print("A9 Links auf Flächen bestanden.")


if __name__ == "__main__":
    test_statisch()
    t0 = time.time()
    test_browser()
    print(json.dumps({"ok": True, "browser_s": round(time.time() - t0)}))
