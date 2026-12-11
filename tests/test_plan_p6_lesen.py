"""Plan Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „lesen“ – Strömipedia: Leseansicht, Suche, Menüs:
python tests/test_plan_p6_lesen.py  oder  pytest tests/test_plan_p6_lesen.py

C5   Suchvorschläge über dem Seitenbaum stehen auf der grauen Seitenleiste im dunklen Rot (vorher Hausrot, 4,40 : 1) –
     mit Stufe und im Lesemodus. B8: ebenso der gerade gelesene Abschnitt im Inhaltsverzeichnis als Schublade („Inhalt“).
C6   Die offene Seite trägt im Seitenbaum aria-current="page" (vorher nur die Klasse) – mit Stufe und im Lesemodus; auf
     der Übersicht und auf „Seite nicht gefunden“ trägt es keine Zeile.
F7   Das Menü „Mehr“ am Artikel steht in Gruppen mit Strich und Abstand (verfolgen · ausgeben · Seite), „In den
     Papierkorb“ abgesetzt am Ende – auch im „⋯“ der Baumzeile. Eine Gruppe ohne Einträge fällt samt Strich weg; die
     Pfeiltasten gehen über den Strich hinweg.
Z3   Zusatz 3: gelb hinterlegter Text ({{gelb:…}}) steht im dunklen Rot (vorher Hausrot auf Gelb, 4,04 : 1) – Leseansicht,
     Lesemodus und Editor.
C10  Die Suchvorschläge melden sich: eine Zeile nur zum Vorlesen (role="status") hinter der Liste nennt ihre Zahl bzw.
     „Keine Treffer“; das Feld nennt die Liste (aria-controls) – über dem Baum und in der Suchzeile, in beiden Lesern.
F23  Lesemodus: Der Hinweis „Du siehst die Seiten …“ steht nur noch auf der Übersicht; auf einem Artikel trägt ihn ein
     „i“ hinter dem Stand (am Telefon 44 px, die Info bleibt im Bild).
C16  Die acht Callout-Farben stehen nur noch im Stylesheet (--co-<name>-fl); die Farbauswahl im Editor zeigt sie daraus.
C17  Die Vorlage public.html ist entfernt – samt body.public im Stylesheet und den Zweigen ohne common.js in public.js und
     markdown.js; der Lesemodus und die Weiterleitung von /oeffentlich/ arbeiten wie zuvor.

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
ANTHRAZIT, SCHWARZ = "rgb(87, 87, 86)", "rgb(60, 60, 59)"   # Links bzw. gelesener Abschnitt seit dem 08.12.2026
GRAU_HELL = "rgb(243, 243, 243)"       # --grau-hell
GELB = "rgb(255, 237, 0)"              # --gelb
FARBEN = ("rosa", "pfirsich", "sonne", "mint", "himmel", "flieder", "sand", "stein")
HINWEIS = ("Du siehst die Seiten der Strömipedia, die für alle Angemeldeten freigegeben sind. "
           "Für alle übrigen schaltet dich die Plattform-Verwaltung frei.")


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def abschnitt(text, anfang, ende):
    a = text.index(anfang)
    return text[a:text.index(ende, a + len(anfang))]


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    wiki, pub, css = lies("app/static/js/wiki.js"), lies("app/static/js/public.js"), lies("app/static/css/app.css")
    # C5/B8: auf der grauen Seitenleiste und in der grauen Schublade lesbar – seit dem Maßnahmenplan vom 08.12.2026
    # (Phase 1) ohne Rot: Vorschläge in Anthrazit, der gelesene Abschnitt fett in Schwarz; keine Sonderregel für die Schublade.
    assert ".wiki-side .search-results a { color: var(--anthrazit); }" in css
    assert ".toc-list a.active { color: var(--schwarz); font-weight: 700; }" in css and ".toc.wiki-inhalt .toc-list a" not in css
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
    assert ".menue-schwebend > .menue-trenner { margin: 4px 0; }" in css
    assert ":is(.menue-trenner, .mat-menue-trenner) { border: 0; border-top: 2px solid var(--linie); margin: 0; }" in css
    md, lese = lies("app/static/js/markdown.js"), lies("app/templates/wiki_lesemodus.html")
    # Zusatz 3: Schrift auf Gelb im dunklen Rot.
    assert ".tc-gelb { background: var(--gelb); color: var(--rot-dunkel); font-weight: 600; padding: 0 3px; }" in css
    # C10: die Ansage steht von Anfang an (leer) hinter der Liste; Zahl, Einzahl, „Keine Treffer“; geleert mit der Liste.
    such = abschnitt(md, "  function sucheVerdrahten(feld, liste, {", "\n  }\n")
    assert ('const ansage = document.createElement("p");\n    ansage.className = "nur-vorlesen";\n'
            '    ansage.setAttribute("role", "status");\n    liste.after(ansage);') in such
    assert 'if (liste.id && !feld.hasAttribute("aria-controls")) feld.setAttribute("aria-controls", liste.id);' in such
    assert ('ansage.textContent = !treffer.length ? "Keine Treffer" : treffer.length === 1 ? "1 Vorschlag" '
            ': `${treffer.length} Vorschläge`;') in such
    assert 'const leeren = () => { stand = ""; liste.innerHTML = ""; ansage.textContent = ""; zeigen(false); };' in such
    # F23: Hinweis nur auf der Übersicht (Klasse schon vom Server), am Artikel als „i“ mit demselben Wortlaut.
    assert ".wiki-shell:not(.uebersicht) .lesemodus-hinweis { display: none; }" in css
    assert '<div class="wiki-shell lesemodus{% if not slug %} uebersicht{% endif %}" data-slug="{{ slug }}"' in lese
    assert f'<p class="lesemodus-hinweis" role="note">{HINWEIS}</p>' in lese and f'const HINWEIS = "{HINWEIS}";' in pub
    assert ('<div class="autorzeile"><span class="autorname">Stand ${S.fmtDate(p.updated_at)}</span>'
            '<span>${S.info("freigegebenen Seiten", esc(HINWEIS))}</span></div>') in pub
    # C16: Namen hier, Farbwerte nur im Stylesheet – je Name ein Token.
    assert ('const CALLOUT_FARBEN = Object.fromEntries(["rosa", "pfirsich", "sonne", "mint", "himmel", "flieder", "sand", "stein"]\n'
            '    .map((name) => [name, `var(--co-${name}-fl)`]));') in md
    for name in FARBEN:
        assert css.count(f"--co-{name}-fl: #") == 1, name
        wert = css[css.index(f"--co-{name}-fl: #") + len(f"--co-{name}-fl: "):][:7]
        assert wert not in md and wert not in wiki, (name, wert)
    # C17: Vorlage weg, nichts mehr für sie im Stylesheet und in den Lesern; nur base.html-Seiten laden die Skripte.
    assert not os.path.exists(os.path.join(WURZEL, "app/templates/public.html"))
    assert "body.public" not in css and ".wiki-shell.public" not in css
    for text, name in ((pub, "public.js"), (md, "markdown.js")):
        assert "window.S" not in text and "window.STROEMIS" not in text and "STROEMIS." not in text, name
    assert "oeffentlich" not in pub and "dataset.modus" not in pub and "MutationObserver" not in pub
    assert "const prefix = shell.dataset.prefix;\n  const start = shell.dataset.start;" in pub
    assert 'data-prefix="/stroemipedia/" data-start="/stroemipedia"' in lese
    for vorlage in sorted(os.listdir(os.path.join(WURZEL, "app/templates"))):
        text = lies(f"app/templates/{vorlage}")
        assert "public.html" not in text, vorlage
        if "js/markdown.js" in text or "js/public.js" in text:
            assert text.startswith('{% extends "base.html" %}'), vorlage          # base.html lädt common.js davor
    assert "render_template(\"public.html\"" not in lies("app/__init__.py")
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
    """Ein für alle Angemeldeten freigegebener Abschnitt mit vier Seiten: eine mit Überschriften (Inhalt), eine mit einem
    Verweis ins Leere, eine mit gelb hinterlegtem Text und einem Callout."""
    def seite(titel, inhalt, eltern=None):
        r = u.adm.post("/api/wiki/pages", json={"title": titel, "parent_id": eltern, "content": f"# {titel}\n\n{inhalt}"})
        assert r.status_code == 201, r.get_json()
        return r.json["page"]
    p = {"abschnitt": seite("Platzhalter Lesen", "Platzhaltertext.")}
    oben = p["abschnitt"]["id"]
    p["inhalt"] = seite("Platzhalter Gliederung", "".join(f"## Abschnitt {n}\n\n{'Text. ' * 120}\n\n" for n in "ABCD"), oben)
    p["zweite"] = seite("Platzhalter Nachbarseite", "Platzhaltertext mit [Verweis ins Leere](/stroemipedia/platzhalter-gibt-es-nicht).", oben)
    p["gelb"] = seite("Platzhalter Farben", "Text mit {{gelb:gelb hinterlegtem Hinweis}} und {{gelb:Hinweis mit [Link in Gelb](https://example.org/c)}}.\n\n"
                      ":::info\nPlatzhalter im Callout\n:::\n", oben)
    r = u.adm.put(f"/api/wiki/pages/{oben}/share", json={"is_public": True, "public_children": True})
    assert r.status_code == 200, r.get_json()
    return p


def suchen(s, feld, begriff):
    """Den Begriff ins Feld tippen (echte Eingabe) – die Vorschläge kommen 250 ms nach dem letzten Zeichen."""
    assert s.tippen(feld, begriff) is None


def c5_vorschlaege(u, p):
    """Vorschläge über dem Seitenbaum: jeder Link in Anthrazit auf Grau (bis 08.12.2026 dunkles Rot), mindestens 4,5 : 1 –
    mit Stufe und im Lesemodus."""
    for rolle in ("wikiverwaltung", "pruefer"):          # pruefer: ohne Stufe im Wiki – Lesemodus
        s = u.seite(rolle, 1280, 900, False, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
            angebot_weg(s)
            assert da(s, "document.querySelector('#tree a.active')", 15), rolle
            suchen(s, "#wiki-search", "Platzhalter")
            assert da(s, "document.querySelectorAll('#search-results a').length === 5", 10), rolle      # 4 Seiten + „Alle Treffer anzeigen“
            k = s.js(f"{KONTRAST}('#search-results a')")
            assert len(k) == 5 and all(x[1] == ANTHRAZIT and x[2] == GRAU_HELL and x[3] >= 4.5 for x in k), (rolle, k)
            fehlerfrei(s, f"C5 {rolle}")
        finally:
            s.schliessen()


def b8_inhalt_schublade(u, p):
    """Am Telefon liegt das Inhaltsverzeichnis als Schublade auf Grau: der gerade gelesene Abschnitt fett in Schwarz (bis
    08.12.2026 im dunklen Rot)."""
    for rolle in ("wikiverwaltung", "pruefer"):
        s = u.seite(rolle, 390, 844, True, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
            angebot_weg(s)
            assert da(s, "document.querySelector('#wiki-inhalt-knopf') && document.querySelector('#wiki-inhalt-knopf').offsetWidth", 15), rolle
            assert tipp(s, "#wiki-inhalt-knopf") is None
            assert da(s, "document.querySelector('#wiki-inhalt.open .toc-list a.active')"), rolle
            assert da(s, "Math.round(document.getElementById('wiki-inhalt').getBoundingClientRect().right) === document.documentElement.clientWidth", 3), rolle
            k = s.js(f"{KONTRAST}('#wiki-inhalt .toc-list a.active')")
            assert len(k) == 1 and k[0][1] == SCHWARZ and k[0][2] == GRAU_HELL and k[0][3] >= 4.5, (rolle, k)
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
        s = u.seite(rolle, 1280, 900, False, angebot=False)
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
    # Das Menü setzt den Fokus selbst auf den ersten Eintrag – erst danach weiter (sonst holt es ihn später zurück).
    assert da(s, "document.activeElement && document.activeElement.closest('.menue-schwebend')", 5), knopf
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
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{slug}", warten=0.3)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pg-more') && document.querySelector('#tree a.active')", 15)
        m = menue_auf(s, "#pg-more")
        assert m["reihe"] == ["history", "fav", "watch", "---", "export", "exportzip", "print", "---",
                              "icon", "template", "move", "dup", "---", "del"], m
        gruppen_ok(m, "Verwaltung 1280")
        # Abgesetzt: zwischen „Duplizieren“ und „In den Papierkorb“ liegt ein Strich mit Luft (vorher 1 px Linie).
        assert m["papierkorb"][0] == "HR" and m["papierkorb"][1] >= 10, m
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
        assert m["papierkorb"][0] == "HR" and m["papierkorb"][1] >= 10, m
        menue_zu(s)
        fehlerfrei(s, "F7 Verwaltung 1280")
    finally:
        s.schliessen()
    # Mitglied: liest und kommentiert – keine Gruppe „Seite“, kein Papierkorb, also auch kein Strich am Ende.
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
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
    # bleibt im Bild, jeder Eintrag 44 px hoch. Seit F24 (tests/test_plan_p6_kopf.py) steht die Artikel-Leiste am Telefon
    # nicht mehr: Das Menü hängt an „⋯“ in der Suchzeile und beginnt mit „Bearbeiten“ und „Kommentieren“.
    s = u.seite("wikiverwaltung", 390, 844, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{slug}", warten=0.3)
        angebot_weg(s)
        assert da(s, "document.querySelector('#wiki-mehr') && document.querySelector('#wiki-mehr').offsetWidth", 15)
        m = menue_auf(s, "#wiki-mehr")
        assert m["reihe"][:5] == ["edit", "comment", "share", "---", "history"] and m["reihe"][-2:] == ["---", "del"], m
        gruppen_ok(m, "Verwaltung 390")
        assert s.js("Math.min(...[...document.querySelectorAll('.menue-schwebend button')].map((b) => b.getBoundingClientRect().height))") >= 44
        # Am kleinen Telefon (360 × 780) passen alle 14 Einträge samt Strichen unter den Knopf – das Menü rollt nicht in sich.
        menue_zu(s)
        s.b.rufen("Emulation.setDeviceMetricsOverride", width=360, height=780, deviceScaleFactor=1, mobile=True)
        assert da(s, "innerWidth === 360 && document.querySelector('#wiki-mehr').offsetWidth", 5)
        m = menue_auf(s, "#wiki-mehr")
        gruppen_ok(m, "Verwaltung 360")
        assert len([a for a in m["reihe"] if a != "---"]) == 14, m
        assert s.js("(() => { const m = document.querySelector('.menue-schwebend'); return m.scrollHeight <= m.clientHeight; })()"), "rollt in sich"
        # Ein Tipp auf die Mitte von „In den Papierkorb“ trifft den Eintrag – die Rückfrage folgt, nichts wird gelöscht.
        assert tipp(s, ".menue-schwebend [data-a=\"del\"]") is None
        assert da(s, "document.querySelector('dialog[open]') && /Papierkorb/.test(document.querySelector('dialog[open]').textContent)"), "Rückfrage"
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')")
        fehlerfrei(s, "F7 Verwaltung 390")
    finally:
        s.schliessen()


def z3_gelb(u, p):
    """Gelb hinterlegter Text: dunkles Rot auf Gelb, mindestens 4,5 : 1 – Leseansicht, Lesemodus und Editor; ein Link darin
    seit dem 08.12.2026 in Anthrazit wie jeder Link."""
    for rolle in ("wikiverwaltung", "pruefer"):
        s = u.seite(rolle, 1280, 900, False, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{p['gelb']['slug']}", warten=0.3)
            angebot_weg(s)
            assert da(s, "document.querySelectorAll('#article .tc-gelb').length === 2", 15), rolle
            k = s.js(f"{KONTRAST}('#article .tc-gelb')")
            assert len(k) == 2 and all(x[1] == DUNKELROT and x[2] == GELB and x[3] >= 4.5 for x in k), (rolle, k)
            k = s.js(f"{KONTRAST}('#article .tc-gelb a')")
            assert len(k) == 1 and all(x[1] == ANTHRAZIT and x[2] == GELB and x[3] >= 4.5 for x in k), (rolle, k)
            # Der Link im gelben Text bleibt am Unterstrich zu erkennen.
            assert "underline" in s.js("getComputedStyle(document.querySelector('#article .tc-gelb a')).textDecorationLine"), rolle
            fehlerfrei(s, f"Zusatz 3 {rolle}")
            if rolle == "wikiverwaltung":
                s.js("document.getElementById('pg-edit').click(); true")
                ww = ".toastui-editor-ww-container .toastui-editor-contents"
                assert da(s, f"document.body.classList.contains('editing') && document.querySelector('{ww} .tc-gelb')", 30)
                k = s.js(f"{KONTRAST}('{ww} .tc-gelb')")
                assert k and all(x[1] == DUNKELROT and x[2] == GELB and x[3] >= 4.5 for x in k), k
                c16_farbauswahl(s)
                fehlerfrei(s, "Zusatz 3 und C16 Editor")
        finally:
            s.schliessen()


def c16_farbauswahl(s):
    """Im Editor (offen, Seite mit Callout): Die Farbauswahl der Hinweiskiste zeigt die acht Farben aus den Tokens."""
    ww = ".toastui-editor-ww-container .toastui-editor-contents"
    # Ein Klick in den Text der Hinweiskiste zeigt ihre Leiste (die 10 px hohe Marke darüber nicht).
    assert da(s, f"document.querySelector('{ww} p.co')", 10)
    assert tipp(s, f"{ww} p.co") is None
    assert da(s, "document.querySelector('.ed-ctx:not(.hidden) [data-act=\"farbe\"]')", 10), "Leiste der Hinweiskiste"
    befund = tipp(s, ".ed-ctx [data-act=\"farbe\"]")
    assert befund is None, befund
    assert da(s, "document.querySelectorAll('.ed-farben .farbe[data-f]:not([data-f=\"\"])').length === 8", 5)
    felder = s.js("""(() => { const probe = document.createElement('i'); document.body.appendChild(probe);
      const aus = [...document.querySelectorAll('.ed-farben .farbe[data-f]:not([data-f=""])')].map((b) => {
        probe.style.background = getComputedStyle(document.documentElement).getPropertyValue('--co-' + b.dataset.f + '-fl');
        return [b.dataset.f, b.getAttribute('style'), getComputedStyle(b).backgroundColor, getComputedStyle(probe).backgroundColor]; });
      probe.remove(); return aus; })()""")
    assert [f[0] for f in felder] == list(FARBEN), felder
    for name, stil, ist, soll in felder:
        assert stil == f"background:var(--co-{name}-fl)" and ist == soll and ist not in ("rgba(0, 0, 0, 0)", "rgb(255, 255, 255)"), (name, stil, ist, soll)
    assert len({f[2] for f in felder}) == 8, felder
    s.taste()
    assert da(s, "!document.querySelector('.ed-farben')", 3)


ANSAGE = """((feld, liste) => { const f = document.querySelector(feld), l = document.querySelector(liste), a = l.nextElementSibling;
  const r = a.getBoundingClientRect();
  return { controls: f.getAttribute('aria-controls'), rolle: a.getAttribute('role'), klasse: a.className, text: a.textContent,
           links: l.querySelectorAll('a').length, box: [Math.round(r.width), Math.round(r.height)] }; })"""


def c10_ansage(u, p):
    """Die Zeile hinter der Liste nennt, was gekommen ist – über dem Baum (1280) und in der Suchzeile (390), mit Stufe
    und im Lesemodus; sie nimmt keinen Platz."""
    for rolle in ("wikiverwaltung", "pruefer"):
        for b, h, touch, feld, liste in ((1280, 900, False, "#wiki-search", "#search-results"), (390, 844, True, "#zeilen-suche", "#zeilen-treffer")):
            s = u.seite(rolle, b, h, touch, angebot=False)
            try:
                s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
                angebot_weg(s)
                assert da(s, f"document.querySelector('{feld}') && document.querySelector('{feld}').offsetWidth", 15), (rolle, b)
                wo = (rolle, b)
                stand = f"{ANSAGE}('{feld}', '{liste}')"
                a = s.js(stand)
                assert a == {"controls": liste[1:], "rolle": "status", "klasse": "nur-vorlesen", "text": "", "links": 0, "box": [1, 1]}, (wo, a)
                hoehe = s.js("document.querySelector('#wiki-suchzeile').getBoundingClientRect().height")
                suchen(s, feld, "Platzhalter")
                assert da(s, f"{stand}.text === '4 Vorschläge'", 10), (wo, s.js(stand))
                assert s.js(stand)["links"] == 5, wo                                   # vier Seiten und „Alle Treffer anzeigen“
                assert s.js("document.querySelector('#wiki-suchzeile').getBoundingClientRect().height") == hoehe, wo
                s.js(f"document.querySelector('{feld}').select(); true")
                suchen(s, feld, "Nachbarseite")
                assert da(s, f"{stand}.text === '1 Vorschlag'", 10), (wo, s.js(stand))
                s.js(f"document.querySelector('{feld}').select(); true")
                suchen(s, feld, "xyzxyzxyz")
                assert da(s, f"{stand}.text === 'Keine Treffer'", 10), (wo, s.js(stand))
                # Geleert: Liste und Ansage sind wieder leer.
                s.js(f"(() => {{ const f = document.querySelector('{feld}'); f.value = ''; f.dispatchEvent(new Event('input', {{ bubbles: true }})); return true; }})()")
                assert da(s, f"{stand}.text === '' && {stand}.links === 0", 5), (wo, s.js(stand))
                # Enter öffnet die Trefferseite – sie sagt ihre Zahl selbst an, die Ansage der Vorschläge schweigt.
                suchen(s, feld, "Platzhalter")
                assert da(s, f"{stand}.text === '4 Vorschläge'", 10), (wo, s.js(stand))
                s.js(f"document.querySelector('{feld}').focus(); true")
                s.taste("Enter", "Enter", 13)
                assert da(s, "document.querySelector('.treffer-zahl') && /4 Treffer/.test(document.querySelector('.treffer-zahl').textContent)", 10), wo
                assert s.js(stand)["text"] == "", (wo, s.js(stand))
                fehlerfrei(s, f"C10 {rolle} {b}")
            finally:
                s.schliessen()


LESE = """(() => { const r = (e) => (e && e.getClientRects().length ? { oben: Math.round(e.getBoundingClientRect().top),
    b: Math.round(e.getBoundingClientRect().width), h: Math.round(e.getBoundingClientRect().height) } : null);
  const i = document.querySelector('.autorzeile .info-knopf');
  return { hinweis: r(document.querySelector('.lesemodus-hinweis')), titel: r(document.querySelector('#wiki-content h1')),
           i: r(i), name: i && i.getAttribute('aria-label'), uebersicht: document.querySelector('.wiki-shell').classList.contains('uebersicht') }; })()"""


def f23_lesemodus_hinweis(u, p):
    """Lesemodus am Telefon (360 × 780): Der Hinweis steht nur auf der Übersicht; am Artikel beginnt der Titel höher und
    ein „i“ hinter dem Stand trägt den Satz. Mit Stufe gibt es weder Zeile noch „i“."""
    s = u.seite("pruefer", 360, 780, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
        assert da(s, "document.querySelector('h1.seitentitel') && document.querySelector('#tree a.active')", 15)
        m = s.js(LESE)
        assert m["hinweis"] is None and not m["uebersicht"], m
        assert m["titel"]["oben"] <= 200, m                       # vorher 257 px (mit der 63 px hohen Zeile darüber)
        assert m["name"] == "Info zu freigegebenen Seiten" and m["i"]["b"] >= 44 and m["i"]["h"] >= 44, m
        # Der Server liefert die Klasse passend zur Adresse – der Hinweis rückt beim Laden nicht nach.
        html = s.js("fetch(location.pathname).then((r) => r.text())")
        assert 'class="wiki-shell lesemodus"' in html and HINWEIS in html
        assert 'class="wiki-shell lesemodus uebersicht"' in s.js("fetch('/stroemipedia').then((r) => r.text())")
        # Tipp auf das „i“: der Satz, ganz im Bild.
        assert tipp(s, ".autorzeile .info-knopf") is None
        assert da(s, "document.querySelector('.autorzeile .info-text') && !document.querySelector('.autorzeile .info-text').hidden", 5)
        info = s.js("""(() => { const t = document.querySelector('.autorzeile .info-text'); const r = t.getBoundingClientRect();
          return { text: t.textContent, links: Math.round(r.left), rechts: Math.round(r.right), b: innerWidth,
                   offen: document.querySelector('.autorzeile .info-knopf').getAttribute('aria-expanded') }; })()""")
        assert info["text"] == HINWEIS and info["links"] >= 0 and info["rechts"] <= info["b"] and info["offen"] == "true", info
        s.taste()
        assert da(s, "document.querySelector('.autorzeile .info-text').hidden", 5)
        fehlerfrei(s, "F23 Artikel 360")
        # Übersicht: die Zeile steht da, kein „i“; zurück auf einen Artikel (ohne Neuladen) ist sie wieder weg.
        assert tipp(s, "#wiki-menu") is None
        assert da(s, "document.querySelector('#wiki-side.open')", 5)
        s.oeffnen("/stroemipedia", warten=0.3)
        assert da(s, "document.querySelector('.wiki-karten') && document.querySelector('.wiki-shell.uebersicht')", 15)
        m = s.js(LESE)
        assert m["hinweis"] and m["hinweis"]["h"] >= 18 and m["i"] is None and m["hinweis"]["oben"] < m["titel"]["oben"], m
        assert s.js("document.querySelector('.lesemodus-hinweis').textContent") == HINWEIS
        assert tipp(s, f".wiki-karten a[href$=\"/{p['abschnitt']['slug']}\"]") is None
        assert da(s, "document.querySelector('.autorzeile .info-knopf') && !document.querySelector('.wiki-shell.uebersicht')", 10)
        assert s.js(LESE)["hinweis"] is None
        # Trefferseite und „Seite nicht gefunden“: keine Zeile über dem Titel.
        s.oeffnen("/stroemipedia?suche=Platzhalter", warten=0.3)
        assert da(s, "document.querySelector('.trefferliste')", 15)
        assert s.js(LESE)["hinweis"] is None
        fehlerfrei(s, "F23 Übersicht 360")
    finally:
        s.schliessen()
    s = u.seite("wikiverwaltung", 360, 780, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
        angebot_weg(s)
        assert da(s, "document.querySelector('h1.seitentitel')", 15)
        assert s.js("!document.querySelector('.lesemodus-hinweis') && !document.querySelector('.autorzeile .info-knopf')")
    finally:
        s.schliessen()


def c17_lesemodus_steht(u, p):
    """Ohne public.html: Die alte Adresse /oeffentlich/<seite> führt das Konto ohne Stufe in den Lesemodus; Baum, Suche über
    dem Baum, Inhaltsverzeichnis und die Schublade am Telefon arbeiten, ohne Fehler in der Konsole."""
    s = u.seite("pruefer", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/oeffentlich/{p['inhalt']['slug']}", warten=0.3)
        assert da(s, f"location.pathname === '/stroemipedia/{p['inhalt']['slug']}' && document.querySelector('#tree a.active')", 15)
        assert s.js("document.querySelector('.wiki-shell').dataset.modus") == "lesemodus"
        assert da(s, "document.querySelectorAll('#toc a').length === 4 && document.querySelector('#toc a.active')", 10)
        assert s.js("document.querySelector('.autorzeile .autorname').textContent").startswith("Stand ")
        assert s.js("/^Stand \\d\\d\\.\\d\\d\\.\\d{4}$/.test(document.querySelector('.autorzeile .autorname').textContent)")
        fehlerfrei(s, "C17 1280")
    finally:
        s.schliessen()
    s = u.seite("pruefer", 390, 844, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['inhalt']['slug']}", warten=0.3)
        assert da(s, "document.querySelector('#wiki-menu') && document.querySelector('#wiki-menu').offsetWidth && document.querySelector('#tree li')", 15)
        assert s.js("document.querySelector('#wiki-menu').getAttribute('aria-expanded')") == "false"
        assert tipp(s, "#wiki-menu") is None
        assert da(s, "document.querySelector('#wiki-side.open') && document.querySelector('#wiki-menu').getAttribute('aria-expanded') === 'true'", 5)
        # Zurück schließt die Schublade (S.klassenVerlauf) – die Seite bleibt.
        s.js("history.back(); true")
        assert da(s, "!document.querySelector('#wiki-side.open') && document.querySelector('#wiki-menu').getAttribute('aria-expanded') === 'false'", 5)
        assert s.js("location.pathname") == f"/stroemipedia/{p['inhalt']['slug']}"
        fehlerfrei(s, "C17 390")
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
        z3_gelb(u, p)
        print("Zusatz 3 gelb hinterlegter Text und C16 Farbauswahl bestanden.")
        c10_ansage(u, p)
        print("C10 Ansage der Vorschläge bestanden.")
        f23_lesemodus_hinweis(u, p)
        print("F23 Hinweis im Lesemodus bestanden.")
        c17_lesemodus_steht(u, p)
        print("C17 Lesemodus ohne public.html bestanden.")


if __name__ == "__main__":
    test_statisch()
    t0 = time.time()
    test_browser()
    print(json.dumps({"ok": True, "browser_s": round(time.time() - t0)}))
