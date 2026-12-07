"""Plan Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „lesen“ – Strömipedia: Leseansicht, Suche, Menüs:
python tests/test_plan_p6_lesen.py  oder  pytest tests/test_plan_p6_lesen.py

C5   Suchvorschläge über dem Seitenbaum stehen auf der grauen Seitenleiste im dunklen Rot (vorher Hausrot, 4,40 : 1) –
     mit Stufe und im Lesemodus. B8: ebenso der gerade gelesene Abschnitt im Inhaltsverzeichnis als Schublade („Inhalt“).
C6   Die offene Seite trägt im Seitenbaum aria-current="page" (vorher nur die Klasse) – mit Stufe und im Lesemodus; auf
     der Übersicht und auf „Seite nicht gefunden“ trägt es keine Zeile.
F7   Das Menü „Mehr“ am Artikel steht in Gruppen mit Strich und Abstand (verfolgen · ausgeben · Seite), „In den
     Papierkorb“ abgesetzt am Ende – auch im „⋯“ der Baumzeile. Eine Gruppe ohne Einträge fällt samt Strich weg; die
     Pfeiltasten gehen über den Strich hinweg.

1. Statisch. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung). Ohne Chromium „übersprungen“. Alle Inhalte
sind Platzhalter."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUNKELROT = "rgb(179, 0, 14)"          # --rot-auf-flaeche
GRAU_HELL = "rgb(243, 243, 243)"       # --grau-hell


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def abschnitt(text, anfang, ende):
    a = text.index(anfang)
    return text[a:text.index(ende, a + len(anfang))]


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    wiki, pub, css = lies("app/static/js/wiki.js"), lies("app/static/js/public.js"), lies("app/static/css/app.css")
    # C5/B8: Rot auf der grauen Seitenleiste und in der grauen Schublade im dunklen Rot.
    assert ".wiki-side .search-results a { color: var(--rot-auf-flaeche); }" in css
    assert ".toc.wiki-inhalt .toc-list a.active { color: var(--rot-auf-flaeche); }" in css
    assert "@media (hover: hover) and (pointer: fine) { .toc.wiki-inhalt .toc-list a:hover { color: var(--rot-auf-flaeche); } }" in css
    assert css.index(".toc-list a.active { color: var(--rot); font-weight: 700; }") < css.index(".toc.wiki-inhalt .toc-list a.active")
    # C6: aria-current neben der Klasse, in beiden Lesern; „nicht gefunden“ nimmt beides weg.
    assert ('class="${state.current && state.current.id === p.id ? "active" : ""}"'
            '${state.current && state.current.id === p.id ? \' aria-current="page"\' : ""}>') in wiki
    assert 'class="${r.slug === current ? "active" : ""}"${r.slug === current ? \' aria-current="page"\' : ""}>' in pub
    assert 'a.classList.remove("active"); a.removeAttribute("aria-current");' in pub
    # F7: Gruppen über eine Hilfe, der Strich wie in S.menue; leere Gruppen fallen weg.
    assert ("const menueGruppen = (gruppen) => gruppen.map((g) => g.trim()).filter(Boolean)"
            ".join('<hr class=\"menue-trenner\">');") in wiki
    seite = abschnitt(wiki, "  function pageMenu(anchor, p) {", "const close = S.menueSchwebend(anchor, box);")
    assert seite.count("`, `") == 4 and "box.innerHTML = menueGruppen([`" in seite
    reihen = [seite.index(f'data-a="{a}"') for a in ("share", "history", "fav", "watch", "export", "exportzip", "print", "icon",
                                                      "template", "move", "dup", "del")]
    assert reihen == sorted(reihen)
    for vor, nach in (("tocMenueEintrag()}", "history"), ("watch", "export"), ("print", "icon"), ("dup", "del")):
        a = seite.index(vor)
        assert "`, `" in seite[a:seite.index(f'data-a="{nach}"', a)], (vor, nach)
    zeile = abschnitt(wiki, "  function treeRowMenu(anchor, page) {", "const close = S.menueSchwebend(anchor, box);")
    assert zeile.count("`, `") == 1 and zeile.index("`, `") > zeile.index('data-a="export"') and zeile.index("`, `") < zeile.index('data-a="del"')
    assert ".menue-schwebend > .menue-trenner { margin: 6px 0; }" in css
    assert ":is(.menue-trenner, .mat-menue-trenner) { border: 0; border-top: 2px solid var(--linie); margin: 0; }" in css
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


# Farbe und Kontrast der Elemente zu sel gegen die erste deckende Fläche darunter: [[Text, Farbe, Fläche, Kontrast], …]
KONTRAST = """((sel) => {
  const rgb = (s) => { const m = /rgba?\\(([^)]+)\\)/.exec(s); if (!m) return null; const t = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number);
    return { r: t[0], g: t[1], b: t[2], a: t.length > 3 ? t[3] : 1 }; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const flaeche = (el) => { for (let e = el; e; e = e.parentElement) { const f = getComputedStyle(e).backgroundColor; const c = rgb(f);
    if (c && c.a === 1) return [f, c]; } return ['rgb(255, 255, 255)', { r: 255, g: 255, b: 255, a: 1 }]; };
  return [...document.querySelectorAll(sel)].filter((el) => el.getClientRects().length).map((el) => {
    const farbe = getComputedStyle(el).color, bg = flaeche(el), l1 = lum(rgb(farbe)), l2 = lum(bg[1]);
    return [el.textContent.trim().slice(0, 30), farbe, bg[0], Math.round((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05) * 100) / 100]; }); })"""
# Das offene schwebende Menü: Einträge („---“ = Strich), Abstände und was den Fokus hat.
MENUE = """(() => { const m = document.querySelector('.menue-schwebend'); if (!m) return null;
  const k = [...m.children];
  const vor = (sel) => { const e = m.querySelector(sel); const v = e && e.previousElementSibling; const w = v && v.previousElementSibling;
    return e && v && w ? [v.tagName, Math.round(e.getBoundingClientRect().top - w.getBoundingClientRect().bottom)] : null; };
  return { reihe: k.map((x) => (x.tagName === 'HR' ? '---' : x.dataset.a)), rollen: k.map((x) => x.getAttribute('role') || x.tagName),
           papierkorb: vor('[data-a="del"]'), fokus: (document.activeElement.dataset || {}).a || null,
           imBild: m.getBoundingClientRect().bottom <= innerHeight && m.getBoundingClientRect().top >= 0 }; })()"""


def aufbauen(u):
    """Ein für alle Angemeldeten freigegebener Abschnitt mit drei Seiten; eine davon mit Überschriften (Inhalt)."""
    def seite(titel, inhalt, eltern=None):
        r = u.adm.post("/api/wiki/pages", json={"title": titel, "parent_id": eltern, "content": f"# {titel}\n\n{inhalt}"})
        assert r.status_code == 201, r.get_json()
        return r.json["page"]
    p = {"abschnitt": seite("Platzhalter Lesen", "Platzhaltertext.")}
    oben = p["abschnitt"]["id"]
    p["inhalt"] = seite("Platzhalter Gliederung", "".join(f"## Abschnitt {n}\n\n{'Text. ' * 120}\n\n" for n in "ABCD"), oben)
    p["zweite"] = seite("Platzhalter Nachbarseite", "Platzhaltertext mit [Verweis ins Leere](/stroemipedia/platzhalter-gibt-es-nicht).", oben)
    r = u.adm.put(f"/api/wiki/pages/{oben}/share", json={"is_public": True, "public_children": True})
    assert r.status_code == 200, r.get_json()
    return p


def suchen(s, feld, begriff):
    """Den Begriff ins Feld tippen (echte Eingabe) – die Vorschläge kommen 250 ms nach dem letzten Zeichen."""
    assert s.tippen(feld, begriff) is None


def c5_vorschlaege(u, p):
    """Vorschläge über dem Seitenbaum: jeder Link im dunklen Rot auf Grau, mindestens 4,5 : 1 – mit Stufe und im Lesemodus."""
    for rolle in ("wikiverwaltung", "pruefer"):          # pruefer: ohne Stufe im Wiki – Lesemodus
        s = u.seite(rolle, 1280, 900, False)
        try:
            s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
            angebot_weg(s)
            assert da(s, "document.querySelector('#tree a.active')", 15), rolle
            suchen(s, "#wiki-search", "Platzhalter")
            assert da(s, "document.querySelectorAll('#search-results a').length === 4", 10), rolle      # 3 Seiten + „Alle Treffer zeigen“
            k = s.js(f"{KONTRAST}('#search-results a')")
            assert len(k) == 4 and all(x[1] == DUNKELROT and x[2] == GRAU_HELL and x[3] >= 4.5 for x in k), (rolle, k)
            fehlerfrei(s, f"C5 {rolle}")
        finally:
            s.schliessen()


def b8_inhalt_schublade(u, p):
    """Am Telefon liegt das Inhaltsverzeichnis als Schublade auf Grau: der gerade gelesene Abschnitt im dunklen Rot."""
    for rolle in ("wikiverwaltung", "pruefer"):
        s = u.seite(rolle, 390, 844, True)
        try:
            s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
            angebot_weg(s)
            assert da(s, "document.querySelector('#wiki-inhalt-knopf') && document.querySelector('#wiki-inhalt-knopf').offsetWidth", 15), rolle
            assert tipp(s, "#wiki-inhalt-knopf") is None
            assert da(s, "document.querySelector('#wiki-inhalt.open .toc-list a.active')"), rolle
            assert da(s, "Math.round(document.getElementById('wiki-inhalt').getBoundingClientRect().right) === document.documentElement.clientWidth", 3), rolle
            k = s.js(f"{KONTRAST}('#wiki-inhalt .toc-list a.active')")
            assert len(k) == 1 and k[0][1] == DUNKELROT and k[0][2] == GRAU_HELL and k[0][3] >= 4.5, (rolle, k)
            alle = s.js(f"{KONTRAST}('#wiki-inhalt .toc-list a')")
            assert len(alle) == 4 and all(x[3] >= 4.5 for x in alle), (rolle, alle)
            fehlerfrei(s, f"B8 {rolle}")
        finally:
            s.schliessen()


AKTUELL = """JSON.stringify([...document.querySelectorAll('#tree [aria-current]')].map((a) => [a.getAttribute('aria-current'),
  a.classList.contains('active'), a.querySelector('.baum-titel').firstChild.textContent.trim()]))"""


def c6_seitenbaum(u, p):
    """Genau die offene Seite trägt im Baum aria-current="page" – sie wandert beim Blättern mit; Übersicht und „Seite
    nicht gefunden“ haben keine."""
    for rolle in ("wikiverwaltung", "pruefer"):
        s = u.seite(rolle, 1280, 900, False)
        try:
            s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
            angebot_weg(s)
            assert da(s, "document.querySelector('#tree a.active')", 15), rolle
            assert json.loads(s.js(AKTUELL)) == [["page", True, "Platzhalter Gliederung"]], rolle
            assert s.js("document.querySelectorAll('#tree a.active').length") == 1
            # Blättern über den Baum: die Markierung wandert, die alte Zeile gibt sie ab.
            assert tipp(s, f"#tree a[href$=\"/{p['zweite']['slug']}\"]") is None
            assert da(s, "document.querySelector('h1.seitentitel') && document.querySelector('h1.seitentitel').textContent.includes('Nachbarseite')"), rolle
            assert da(s, "document.querySelector('#tree a.active .baum-titel').textContent.includes('Nachbarseite')"), rolle
            assert json.loads(s.js(AKTUELL)) == [["page", True, "Platzhalter Nachbarseite"]], rolle
            # Ein Verweis auf eine Seite, die es nicht gibt: Der Baum bleibt stehen, die Markierung der verlassenen Seite
            # geht samt aria-current weg (im Lesemodus wird der Baum dabei nicht neu gezeichnet).
            assert tipp(s, "#article a[href$=\"/platzhalter-gibt-es-nicht\"]") is None
            assert da(s, "document.title.startsWith('Seite nicht gefunden')", 10), rolle
            assert da(s, "document.querySelector('#tree li') && document.querySelectorAll('#tree [aria-current], #tree a.active').length === 0", 5), (rolle, s.js(AKTUELL))
            s.sammeln()                 # die Antwort 404 auf die fehlende Seite ist gewollt – kein Befund
            s.fehler[:] = [f for f in s.fehler if "platzhalter-gibt-es-nicht" not in f]
            # Übersicht: keine Seite offen.
            s.oeffnen("/stroemipedia", warten=0.3)
            assert da(s, "document.querySelector('#tree li')", 15), rolle
            assert json.loads(s.js(AKTUELL)) == [] and s.js("document.querySelectorAll('#tree a.active').length") == 0, rolle
            fehlerfrei(s, f"C6 {rolle}")
        finally:
            s.schliessen()


def menue_auf(s, knopf):
    assert tipp(s, knopf) is None, knopf
    assert da(s, "document.querySelector('.menue-schwebend button')"), knopf
    return s.js(MENUE)


def menue_zu(s):
    s.taste()
    assert da(s, "!document.querySelector('.menue-schwebend')")
    s.b.warten(0.4)                 # das Menü gibt seinen Schritt im Verlauf zurück


def gruppen_ok(m, wo):
    """Kein Strich am Anfang, am Ende oder doppelt; jeder Strich ist ein hr, jeder Eintrag ein menuitem."""
    r = m["reihe"]
    assert r and r[0] != "---" and r[-1] != "---", (wo, r)
    assert all(not (a == "---" and b == "---") for a, b in zip(r, r[1:])), (wo, r)
    assert all((rolle == "HR") == (a == "---") and (a == "---" or rolle == "menuitem") for a, rolle in zip(r, m["rollen"])), (wo, m)
    assert m["imBild"], (wo, m)


def f7_menue(u, p):
    """„Mehr“ am Artikel: Gruppen verfolgen · ausgeben · Seite · Papierkorb; je Konto fällt weg, was es nicht darf."""
    slug = p["inhalt"]["slug"]
    s = u.seite("wikiverwaltung", 1280, 900, False)
    try:
        s.oeffnen(f"/stroemipedia/{slug}", warten=0.3)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pg-more') && document.querySelector('#tree a.active')", 15)
        m = menue_auf(s, "#pg-more")
        assert m["reihe"] == ["history", "fav", "watch", "---", "export", "exportzip", "print", "---",
                              "icon", "template", "move", "dup", "---", "del"], m
        gruppen_ok(m, "Verwaltung 1280")
        # Abgesetzt: zwischen „Duplizieren“ und „In den Papierkorb“ liegt ein Strich mit Luft (vorher 1 px Linie).
        assert m["papierkorb"][0] == "HR" and m["papierkorb"][1] >= 12, m
        # Pfeiltasten gehen über den Strich: vom letzten der ersten Gruppe zum ersten der zweiten und zurück.
        s.js("document.querySelector('.menue-schwebend [data-a=\"watch\"]').focus(); true")
        s.taste("ArrowDown", "ArrowDown", 40)
        assert da(s, "document.activeElement.dataset.a === 'export'", 3), s.js(MENUE)
        s.taste("ArrowUp", "ArrowUp", 38)
        assert da(s, "document.activeElement.dataset.a === 'watch'", 3), s.js(MENUE)
        s.taste("End", "End", 35)
        assert da(s, "document.activeElement.dataset.a === 'del'", 3), s.js(MENUE)
        menue_zu(s)
        assert da(s, "document.activeElement && document.activeElement.id === 'pg-more'", 3)
        # „⋯“ der Baumzeile: der Papierkorb abgesetzt am Ende.
        m = menue_auf(s, "#tree .row:has(> a.active) > .row-menu")
        assert m["reihe"] == ["child", "fav", "icon", "move", "dup", "export", "---", "del"], m
        gruppen_ok(m, "Baumzeile")
        assert m["papierkorb"][0] == "HR" and m["papierkorb"][1] >= 12, m
        menue_zu(s)
        fehlerfrei(s, "F7 Verwaltung 1280")
    finally:
        s.schliessen()
    # Mitglied: liest und kommentiert – keine Gruppe „Seite“, kein Papierkorb, also auch kein Strich am Ende.
    s = u.seite("mitglied", 1280, 900, False)
    try:
        s.oeffnen(f"/stroemipedia/{slug}", warten=0.3)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pg-more') && document.querySelector('#tree a.active')", 15)
        m = menue_auf(s, "#pg-more")
        assert m["reihe"] == ["history", "fav", "watch", "---", "export", "exportzip", "print"], m
        gruppen_ok(m, "Mitglied 1280")
        menue_zu(s)
        fehlerfrei(s, "F7 Mitglied 1280")
    finally:
        s.schliessen()
    # Telefon: „Teilen“ weicht ins Menü aus und bildet mit dem, was sonst in der Leiste steht, die erste Gruppe; das Menü
    # bleibt im Bild, jeder Eintrag 44 px hoch.
    s = u.seite("wikiverwaltung", 390, 844, True)
    try:
        s.oeffnen(f"/stroemipedia/{slug}", warten=0.3)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pg-more') && document.querySelector('#pg-more').offsetWidth", 15)
        m = menue_auf(s, "#pg-more")
        assert m["reihe"][:3] == ["share", "---", "history"] and m["reihe"][-2:] == ["---", "del"], m
        gruppen_ok(m, "Verwaltung 390")
        assert s.js("Math.min(...[...document.querySelectorAll('.menue-schwebend button')].map((b) => b.getBoundingClientRect().height))") >= 44
        # Ein Tipp auf die Mitte von „In den Papierkorb“ trifft den Eintrag – die Rückfrage folgt, nichts wird gelöscht.
        assert tipp(s, ".menue-schwebend [data-a=\"del\"]") is None
        assert da(s, "document.querySelector('dialog[open]') && /Papierkorb/.test(document.querySelector('dialog[open]').textContent)"), "Rückfrage"
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')")
        fehlerfrei(s, "F7 Verwaltung 390")
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        p = aufbauen(u)
        c5_vorschlaege(u, p)
        print("C5 Suchvorschläge bestanden.")
        b8_inhalt_schublade(u, p)
        print("B8 Inhalt als Schublade bestanden.")
        c6_seitenbaum(u, p)
        print("C6 Seitenbaum bestanden.")
        f7_menue(u, p)
        print("F7 Menü „Mehr“ bestanden.")


if __name__ == "__main__":
    test_statisch()
    t0 = time.time()
    test_browser()
    print(json.dumps({"ok": True, "browser_s": round(time.time() - t0)}))
