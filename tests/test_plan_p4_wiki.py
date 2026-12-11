"""Maßnahmenplan Phase 4 nach Critique und Audit vom 04.12.2026, Paket G – Strömipedia:
python tests/test_plan_p4_wiki.py  oder  pytest tests/test_plan_p4_wiki.py

F13  Knopf „Inhalt“ in der Suchzeile (unter 1024 px): öffnet das Inhaltsverzeichnis als Schublade von rechts, ein Tipp
     springt und schließt sie, Esc (Fokus zurück auf den Knopf), Tippen daneben und Zurück schließen; nur mit
     Überschriften; das „⋯“-Menü führt dann keinen Eintrag „Inhaltsverzeichnis“ mehr. Auch im Lesemodus.
F14  Die Suchzeile rollt beim Runterrollen weg und ist beim kleinsten Hochrollen wieder da (gemessene Lage der Leisten),
     bleibt, solange ihr Feld den Fokus hat; Sprungziele landen nicht unter der Leiste; „Bewegung reduzieren“ ohne
     Gleiten; der Text springt nicht.
F17  Gleichnamige Seiten tragen den Abschnitt („Halten (Platzhalter Abschnitt A)“) – nur, wenn der Titel unter den Seiten,
     die das Konto sieht, mehrfach vorkommt: Schnittstelle der Startseite, Suchvorschläge, Trefferseite, Übersicht,
     Unterseiten, Merkliste, Verweise, „Zuletzt besucht“, Reitertitel, Lesemodus (nur freigegebene Seiten zählen) und
     ohne Leserecht (kein Name einer Seite, die das Konto nicht lesen darf). Baum und Brotkrumen bleiben ohne.
F21  Blocksatz mit Silbentrennung (hyphens: auto), Sprache de.
F22  Brotkrumen: Die kurze erste Ebene bleibt ganz, gekürzt wird die mittlere.
A12  Tabellen am Telefon: Randhinweis an der Kante, solange seitlich mehr kommt; lange Wörter brechen nur, wenn die
     Tabelle dadurch passt (kein unnötiges Verbreitern). Auch im Lesemodus.

1. Statisch: Vorlagen, Skripte, CSS. 2. Python: api_wiki.titel_zusaetze und GET /api/start. 3. Browser (Chromium über
tests/einfuehrung_browser.Umgebung): 360 × 780 und 390 × 844 Touch, 1280 × 900 Maus; keine Konsolenfehler, kein
waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, B, GEHEIM = "Platzhalter Abschnitt A", "Platzhalter Abschnitt B", "Platzhalter Geheim"


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def abschnitt(text, anfang, ende):
    i = text.index(anfang)
    return text[i:text.index(ende, i + len(anfang))]


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

KNOPF = ('<button class="btn secondary small wiki-inhalt-knopf hidden" type="button" aria-controls="wiki-inhalt" '
         'aria-expanded="false" id="wiki-inhalt-knopf">Inhalt</button>')


def test_statisch():
    # F13: derselbe Knopf in beiden Lesern, in der Suchzeile hinter dem Feld, ohne Zeichen und ohne „…“ (public.html, der
    # dritte, ist seit Plan Phase 6, C17, entfernt).
    for vorlage in ("app/templates/wiki.html", "app/templates/wiki_lesemodus.html"):
        html = lies(vorlage)
        zeile = abschnitt(html, '<div class="wiki-suchzeile" id="wiki-suchzeile" role="search">', "\n    </div>")
        assert zeile.count(KNOPF) == 1, vorlage
        assert zeile.index('id="zeilen-suche"') < zeile.index('id="wiki-inhalt-knopf"') < zeile.index('id="zeilen-treffer"')
        # F21: Silbentrennung braucht die Sprache.
        assert '<html lang="de">' in (html if "<html" in html else lies("app/templates/base.html")), vorlage
    md = lies("app/static/js/markdown.js")
    wiki, pub = lies("app/static/js/wiki.js"), lies("app/static/js/public.js")
    # Seit Plan Phase 5d im Lesemodus dazu „Inhalt“ in der Pfadzeile (1024–1180 px) – dieselbe Schublade; seit dem Audit
    # vom 07.12.2026 (A16) auch mit Stufe in der Artikel-Leiste.
    assert 'MD.inhaltEinrichten(shell, ["#wiki-inhalt-knopf", ".lese-inhalt-knopf"], tocEl);' in wiki
    assert 'MD.inhaltEinrichten(shell, ["#wiki-inhalt-knopf", ".lese-inhalt-knopf"], tocEl);' in pub
    inhalt = abschnitt(md, "  function inhaltEinrichten(shell, knoepfe, quelle) {", "\n  }\n")
    for teil in ('lade.className = "toc wiki-inhalt";', "lade.inert = !offen();", 'k.setAttribute("aria-expanded"',
                 'S.klassenVerlauf(lade, "open"', 'e.key === "Escape" && offen()', "if (fokus) (knopf.isConnected ? knopf",
                 'window.addEventListener("popstate", bei, true);', 'k.classList.toggle("hidden", !liste());',
                 '"(prefers-reduced-motion: reduce)"'):
        assert teil in inhalt, teil
    # Das „⋯“-Menü führt das Verzeichnis nur noch, wenn kein „Inhalt“ zu sehen ist (Editor; seit A16 nicht mehr 1024–1180 px).
    assert "!k.offsetWidth && !inhalt &&" in abschnitt(wiki, "  const tocImMenue = () => {", "};")
    # F14: in suchzeileEinrichten eingehängt; Lage zwischen 0 und Seitenende, 2 px hoch zeigt, 8 px runter versteckt.
    assert "    zeileWegrollen(shell, zeile, zeilenSuche.feld, grenze);\n  }" in md
    weg = abschnitt(md, "  function zeileWegrollen(shell, zeile, feld, grenze) {", "\n  }\n")
    for teil in ('shell.classList.toggle("suchzeile-weg", an);', "Math.min(Math.max(window.scrollY, 0),",
                 "bezug - y >= 2", "y - bezug >= 8", 'zeile.classList.contains("treffer-auf")', "ae === feld",
                 "requestAnimationFrame(pruefen)"):
        assert teil in weg, teil
    css = lies("app/static/css/app.css")
    for regel in ("body:not(.editing) .wiki-shell.suchzeile-weg .wiki-head { top: var(--topbar); }",
                  "body:not(.editing) .wiki-suchzeile { transition: top .2s ease; }",
                  "body:has(.wiki-side.open, .wiki-inhalt.open)::after {",
                  ".tabelle-rand.mehr-links::before, .tabelle-rand.mehr-rechts::after { opacity: 1; }",
                  ".wiki-content :is(th, td).lang-wort { overflow-wrap: anywhere;",
                  ".wiki-head .krumen > .krume:first-child:not([aria-current]) { flex-shrink: 0; }"):
        assert regel in css, regel
    assert re.search(r"\.align-justify, [^{]*\.al-justify \{ -webkit-hyphens: auto; hyphens: auto; \}", css)
    # Touch-Regeln nur unter (pointer: coarse), keine Hover-Regel ohne Maus-Abfrage, nur Tokens.
    assert ".wiki-inhalt-knopf { min-height: 44px; min-width: 44px; padding: 9px 12px; }" in css
    neu = abschnitt(css, "/* Randhinweis (Audit vom 04.12.2026, A12", "/* Codeblock mit Kopierknopf")
    assert "#" not in re.sub(r"/\*.*?\*/", "", neu, flags=re.S) and "rgb" not in neu, "nur Tokens"
    # F17: ein Helfer je Seite, in den Listen und im Reitertitel.
    for teil in ("state.zusatz = MD.titelZusaetze(d.pages);", "document.title = `${anzeigeTitel(d.page)} – Strömipedia",
                 "titel: anzeigeTitel,", "zusatz: (r) => state.zusatz.get(r.id) || \"\","):
        assert teil in wiki, teil
    for teil in ("zusaetze = MD.titelZusaetze(alleSeiten);", "document.title = `${anzeige(p)} – Strömipedia",
                 "titel: anzeige,"):
        assert teil in pub, teil
    # Baum und Brotkrumen bleiben ohne Abschnitt.
    assert "anzeigeTitel" not in abschnitt(wiki, "  function branch(pid, depth) {", "\n  }\n")
    assert "anzeigeTitel" not in abschnitt(wiki, "  function krumenPfad(crumbs, p, neu) {", "\n  }\n")
    print("Statisch bestanden.")


# --- 2. Python ---------------------------------------------------------------------------------------------------------

def test_titel_zusaetze():
    from app.api_wiki import mit_zusatz, titel_zusaetze

    def s(i, titel, eltern=None):
        return {"id": i, "title": titel, "parent_id": eltern}
    seiten = [s(1, "Abschnitt A"), s(2, "Abschnitt B"), s(3, "Halten", 1), s(4, "halten ", 2), s(5, "Einzeln", 1),
              s(6, "Gemeinsam", 1), s(7, "Gemeinsam", 2), s(8, "Vorstieg", 6), s(9, "Vorstieg", 7), s(10, "Oben"),
              s(11, "Oben", 1)]
    z = titel_zusaetze(seiten)
    # Elternseite; groß/klein und Leerzeichen gleich; Einzelne ohne; gleiche Eltern → nächste unterscheidende Ebene;
    # ganz oben ohne Abschnitt (die gleichnamige Unterseite trägt ihren).
    assert z == {3: "Abschnitt A", 4: "Abschnitt B", 6: "Abschnitt A", 7: "Abschnitt B", 8: "Abschnitt A",
                 9: "Abschnitt B", 11: "Abschnitt A"}, z
    assert mit_zusatz("Halten", z.get(3)) == "Halten (Abschnitt A)" and mit_zusatz("Einzeln", z.get(5)) == "Einzeln"
    # Nur unter den übergebenen Seiten: Fehlt die Elternseite (nicht lesbar), steht ihr Name nirgends.
    z = titel_zusaetze([s(3, "Halten", 1), s(4, "Halten", 2), s(2, "Abschnitt B")])
    assert z == {4: "Abschnitt B"}, z
    print("titel_zusaetze bestanden.")


def aufbauen(u):
    """A › Halten, A › Vorstieg, A › Mitte (langer Titel) › Langer Artikel (Überschriften, zwei Tabellen, Blocksatz);
    B › Halten; Geheim (lesebeschränkt) › Halten, Vorstieg; Ziel (Verweise von beiden Halten). A und B für alle
    Angemeldeten freigegeben."""
    c = u.adm

    def seite(titel, inhalt, eltern=None):
        r = c.post("/api/wiki/pages", json={"title": titel, "content": f"# {titel}\n\n{inhalt}", "parent_id": eltern})
        assert r.status_code == 201, r.get_json()
        return r.json["page"]
    p = {"a": seite(A, "Text."), "b": seite(B, "Text."), "geheim": seite(GEHEIM, "Text.")}
    p["ziel"] = seite("Platzhalter Ziel", "Ziel der Verweise.")
    for k, e in (("ha", "a"), ("hb", "b"), ("hg", "geheim")):
        p[k] = seite("Halten", f"Halten unter {e}. [Ziel](/stroemipedia/{p['ziel']['slug']})", p[e]["id"])
    p["va"] = seite("Vorstieg", "Text.", p["a"]["id"])
    p["vg"] = seite("Vorstieg", "Text.", p["geheim"]["id"])
    p["mitte"] = seite("Platzhalter mittlere Ebene mit sehr langem Titel", "Text.", p["a"]["id"])
    absatz = "Platzhaltertext, der die Seite hoch macht. " * 14
    teile = "\n\n".join(f"## Abschnitt {i}\n\n{absatz}\n\n{absatz}" for i in range(1, 9))
    breit = ("| Spalte eins | Spalte zwei | Spalte drei | Spalte vier | Spalte fünf | Spalte sechs |\n|---|---|---|---|---|---|\n"
             + "| Strömungsrettungsausbildungsunterlagen | b | c | d | e | f |\n" * 3)
    schmal = "| Begriff | Erklärung |\n|---|---|\n| Strömungsrettungsausbildungsunterlagenverwaltung | kurz |\n"
    block = ":::align justify\n" + "Blocksatz mit Strömungsrettungsausbildung und Seilrollenbremssystem. " * 5 + "\n:::\n"
    p["lang"] = seite("Platzhalter Langer Artikel", f"{block}\n\n## Tabellen\n\n{breit}\n\n{schmal}\n\n{teile}", p["mitte"]["id"])
    assert c.put(f"/api/wiki/pages/{p['geheim']['id']}/restrict", json={"read_restricted": True}).status_code == 200
    for k in ("a", "b"):
        assert c.put(f"/api/wiki/pages/{p[k]['id']}/share", json={"is_public": True, "public_children": True}).status_code == 200
    return p


def test_startseite():
    """GET /api/start: „Zuletzt besucht“ und „Neu und geändert“ tragen den Abschnitt gleichnamiger Seiten – gezählt über
    die Seiten des Kontos; der Lesemodus zählt nur freigegebene."""
    from einfuehrung_browser import PASSWORT, Umgebung, mail
    with Umgebung() as u:
        p = aufbauen(u)
        for rolle, gesehen in (("mitglied", ("ha", "hb", "va")), ("wikiverwaltung", ("ha", "hb", "hg", "va", "vg")),
                               ("pruefer", ("ha", "hb", "va"))):
            c = u._anmelden(mail(rolle), PASSWORT)
            for k in gesehen:
                pfad = "/api/public/pages/" if rolle == "pruefer" else "/api/wiki/pages/"
                assert c.get(pfad + p[k]["slug"]).status_code == 200, (rolle, k)
            d = c.get("/api/start").json
            zuletzt = [e["titel"] for e in d["zuletzt"] if e["modul"] == "wiki"]
            neu = [e["titel"] for e in d["neu"] if e["modul"] == "wiki"]
            text = json.dumps(d, ensure_ascii=False)
            assert f"Halten ({A})" in zuletzt and f"Halten ({B})" in zuletzt, (rolle, zuletzt)
            assert all(t.startswith("Halten (") for t in neu if t.startswith("Halten")), (rolle, neu)
            if rolle == "wikiverwaltung":
                assert f"Halten ({GEHEIM})" in zuletzt and f"Vorstieg ({A})" in zuletzt, zuletzt
            else:
                # Ohne Leserecht bzw. im Lesemodus: Geheim kommt nicht vor – auch nicht als Abschnitt, und „Vorstieg“
                # ist für dieses Konto eindeutig.
                assert GEHEIM not in text and "Vorstieg" in zuletzt and "Vorstieg (" not in text, (rolle, zuletzt)
    print("Startseite bestanden.")


# --- 3. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def oeffnen(s, pfad, warten="document.querySelector('.wiki-head')"):
    s.oeffnen(pfad, warten=1.0)
    s.ruhe(1.0)
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")
    assert da(s, warten), pfad


def rollen(s, y, sek=0.5):
    s.js(f"window.scrollTo(0, {y}); true")
    s.b.warten(sek)


def tipp(s, x, y):
    s.b.rufen("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
    s.b.rufen("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])


LAGE = """(() => {
  const r = (sel) => { const e = document.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect();
    return { top: b.top, bottom: b.bottom, h: b.height, w: b.width, sichtbar: getComputedStyle(e).visibility === 'visible' }; };
  return { y: scrollY, bauch: r('.bauchbinde'), zeile: r('#wiki-suchzeile'), kopf: r('.wiki-head'), knopf: r('#wiki-inhalt-knopf'),
    titel: r('h1.seitentitel'), eltern: r('.pfad-zurueck-zeile'),
    weg: document.querySelector('.wiki-shell').classList.contains('suchzeile-weg'),
    breit: document.documentElement.scrollWidth > innerWidth };
})()"""

INHALT_ZU = "!document.querySelector('#wiki-inhalt').classList.contains('open')"


def fehlerfrei(s, wo):
    s.sammeln()
    assert not s.fehler, (wo, s.fehler)
    assert not s.js("document.documentElement.scrollWidth > innerWidth"), (wo, "waagerechter Bildlauf")


def warte_ruhig(s, sek=2.0):
    """Bis die Leisten nach dem Gleiten (0,2 s) und ein weiches Rollen still stehen."""
    letzte, ende = None, time.time() + sek
    while time.time() < ende:
        lage = s.js("JSON.stringify([scrollY, document.querySelector('.wiki-head').getBoundingClientRect().top])")
        if lage == letzte:
            return
        letzte = lage
        s.b.warten(0.15)


def suchzeile_f14(s, p, lesemodus=False):
    """F14 am Telefon: runter → weg, 3 px hoch → da, Fokus im Feld hält sie, der Text springt nicht, Bewegung reduzieren.
    Mit Stufe steht am Telefon seit Plan Phase 6 (F24, tests/test_plan_p6_kopf.py) keine Artikel-Leiste mehr – unter der
    Suchzeile folgt der Titel, beim Runterrollen bleibt nur die Kopfleiste. Im Lesemodus bleibt die Pfadzeile."""
    oeffnen(s, f"/stroemipedia/{p['lang']['slug']}")
    oben = s.js(LAGE)
    assert not oben["weg"] and oben["zeile"]["top"] == oben["bauch"]["bottom"], oben
    if lesemodus:
        # Die Pfadzeile folgt unter der Suchzeile (dazwischen steht der Hinweis).
        assert oben["zeile"]["bottom"] < oben["kopf"]["top"], oben
    else:
        # Keine Artikel-Leiste: Der Titel folgt mit 12 px Abstand – auf einer Unterseite steht seit dem UI/UX-Audit vom
        # 11.12.2026 (V-01) dazwischen die Zeile „← Oberseite“, mit demselben Abstand darüber und 6 px darunter.
        e = oben["eltern"]
        assert oben["kopf"]["h"] == 0 and e and 0 < e["top"] - oben["zeile"]["bottom"] < 13, oben
        assert 0 < oben["titel"]["top"] - e["bottom"] < 13, oben
    vorher = oben["bauch"]["h"] + oben["zeile"]["h"] + oben["kopf"]["h"]
    anker = "document.getElementById('abschnitt-3').getBoundingClientRect().top + scrollY"
    a0 = s.js(anker)
    rollen(s, 1500)
    warte_ruhig(s)
    unten = s.js(LAGE)
    assert unten["weg"] and not unten["zeile"]["sichtbar"], unten
    assert unten["zeile"]["bottom"] <= unten["bauch"]["bottom"] + 0.5, unten
    assert not lesemodus or abs(unten["kopf"]["top"] - unten["bauch"]["bottom"]) < 0.5, unten
    assert abs(s.js(anker) - a0) < 0.5, "der Text ist gesprungen"
    nachher = unten["bauch"]["h"] + unten["kopf"]["h"]
    # Ein kleines Stück hoch: wieder da, Artikel-Leiste direkt darunter.
    rollen(s, 1497)
    warte_ruhig(s)
    hoch = s.js(LAGE)
    assert not hoch["weg"] and hoch["zeile"]["sichtbar"] and abs(hoch["zeile"]["top"] - hoch["bauch"]["bottom"]) < 0.5, hoch
    assert not lesemodus or abs(hoch["kopf"]["top"] - hoch["zeile"]["bottom"]) < 0.5, hoch
    # Am Seitenanfang immer da – auch nach dem Wegrollen.
    rollen(s, 1800)
    rollen(s, 0)
    assert not s.js(LAGE)["weg"]
    # Fokus im Feld hält sie (auch beim Runterrollen), danach rollt sie wieder weg.
    assert s.js("(() => { const f = document.getElementById('zeilen-suche'); f.focus(); return document.activeElement === f; })()")
    rollen(s, 1500)
    warte_ruhig(s)
    assert not s.js(LAGE)["weg"], "Fokus im Feld hält die Zeile nicht"
    s.js("document.getElementById('zeilen-suche').blur(); true")
    rollen(s, 1600)
    warte_ruhig(s)
    assert s.js(LAGE)["weg"]
    # Bewegung reduzieren: kein Gleiten.
    s.b.rufen("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
    try:
        dauer = s.js("[getComputedStyle(document.getElementById('wiki-suchzeile')).transitionDuration,"
                     " getComputedStyle(document.querySelector('.wiki-head')).transitionDuration]")
        assert all(set(d.replace("s", "").replace(",", " ").split()) <= {"0"} for d in dauer), dauer
    finally:
        s.b.rufen("Emulation.setEmulatedMedia", features=[])
    fehlerfrei(s, "F14")
    return round(vorher), round(nachher)


def inhalt_angekommen(s):
    """Die Schublade „Inhalt“ ist ganz hereingeglitten (0,2 s) – eine feste Pause reichte auf dem ausgelasteten CI-Rechner
    nicht (rechte Kante noch 6 px außerhalb des Bilds), und ein Tipp während des Gleitens träfe daneben."""
    assert da(s, "Math.round(document.getElementById('wiki-inhalt').getBoundingClientRect().right) === innerWidth"), \
        s.js("[document.getElementById('wiki-inhalt').getBoundingClientRect().right, innerWidth]")
    s.ruhe(0.2)


def inhalt_f13(s, p, lesemodus=False):
    """F13: „Inhalt“ öffnet, springt (Ziel unter der Leiste sichtbar), schließt mit Esc, Tippen daneben und Zurück."""
    oeffnen(s, f"/stroemipedia/{p['lang']['slug']}")
    k = s.js("(() => { const b = document.getElementById('wiki-inhalt-knopf').getBoundingClientRect(); return {w: b.width, h: b.height}; })()")
    assert k["w"] >= 44 and k["h"] >= 44, k
    assert s.js("document.getElementById('wiki-inhalt').inert && document.getElementById('wiki-inhalt').getAttribute('aria-hidden') === 'true'")
    assert s.klick("#wiki-inhalt-knopf") is None
    assert da(s, "document.querySelector('#wiki-inhalt.open')")
    inhalt_angekommen(s)
    z = s.js("JSON.stringify({exp: document.getElementById('wiki-inhalt-knopf').getAttribute('aria-expanded'),"
             " fokus: document.activeElement.closest('#wiki-inhalt') !== null, n: document.querySelectorAll('#wiki-inhalt a').length,"
             " min: Math.min(...[...document.querySelectorAll('#wiki-inhalt a')].map((a) => a.getBoundingClientRect().height)),"
             " rechts: Math.round(document.getElementById('wiki-inhalt').getBoundingClientRect().right), w: innerWidth})")
    z = json.loads(z)
    assert z["exp"] == "true" and z["fokus"] and z["n"] == 9 and z["min"] >= 44 and z["rechts"] == z["w"], z
    # Ein Tipp auf „Abschnitt 6“: Schublade zu, Sprung, das Ziel steht unter der Artikel-Leiste, hat den Fokus.
    adresse = s.js("location.pathname")
    assert s.klick("#wiki-inhalt a[href='#abschnitt-6']") is None
    assert da(s, INHALT_ZU)
    assert da(s, "document.activeElement && document.activeElement.id === 'abschnitt-6'", 5)
    warte_ruhig(s, 3)
    # (kopf: Unterkante der Pfadzeile im Lesemodus; mit Stufe steht am Telefon keine Artikel-Leiste – dort die Kopfleiste)
    lage = s.js("JSON.stringify({h: document.getElementById('abschnitt-6').getBoundingClientRect().top,"
                " kopf: Math.max(document.querySelector('.wiki-head').getBoundingClientRect().bottom,"
                " document.querySelector('.bauchbinde').getBoundingClientRect().bottom), hash: location.hash,"
                " pfad: location.pathname, exp: document.getElementById('wiki-inhalt-knopf').getAttribute('aria-expanded')})")
    lage = json.loads(lage)
    assert lage["kopf"] <= lage["h"] < lage["kopf"] + 120, lage
    assert lage["hash"] == "#abschnitt-6" and lage["pfad"] == adresse and lage["exp"] == "false", lage
    # Hoch zu „Tabellen“ (die Zeile kommt dabei zurück) – auch dann nicht unter den Leisten.
    rollen(s, s.js("scrollY") - 5)
    assert s.klick("#wiki-inhalt-knopf") is None and da(s, "document.querySelector('#wiki-inhalt.open')")
    inhalt_angekommen(s)
    assert s.klick("#wiki-inhalt a[href='#tabellen']") is None and da(s, INHALT_ZU)
    assert da(s, "document.activeElement && document.activeElement.id === 'tabellen'", 5)
    warte_ruhig(s, 3)
    lage = json.loads(s.js("JSON.stringify({h: document.getElementById('tabellen').getBoundingClientRect().top,"
                           " unten: Math.max(document.querySelector('.wiki-head').getBoundingClientRect().bottom,"
                           " document.getElementById('wiki-suchzeile').getBoundingClientRect().bottom)})"))
    assert lage["unten"] <= lage["h"], lage
    # Esc schließt, der Fokus geht auf den Knopf zurück.
    assert s.klick("#wiki-inhalt-knopf") is None and da(s, "document.querySelector('#wiki-inhalt.open')")
    inhalt_angekommen(s)
    s.taste()
    assert da(s, INHALT_ZU) and da(s, "document.activeElement.id === 'wiki-inhalt-knopf'"), s.js("document.activeElement.outerHTML.slice(0, 80)")
    # Tippen daneben (links auf die abgedunkelte Seite) schließt.
    s.b.warten(0.4)
    assert s.klick("#wiki-inhalt-knopf") is None and da(s, "document.querySelector('#wiki-inhalt.open')")
    inhalt_angekommen(s)
    tipp(s, 12, 500)
    assert da(s, INHALT_ZU)
    # Zurück schließt die Schublade, die Seite bleibt.
    s.b.warten(0.4)
    assert s.klick("#wiki-inhalt-knopf") is None and da(s, "document.querySelector('#wiki-inhalt.open')")
    inhalt_angekommen(s)
    s.js("history.back(); true")
    assert da(s, INHALT_ZU) and s.js("location.pathname") == adresse
    if not lesemodus:
        # Das „⋯“-Menü führt kein Inhaltsverzeichnis mehr, solange „Inhalt“ dasteht (am Telefon hängt es seit Plan
        # Phase 6, F24, an „⋯“ in der Suchzeile).
        rollen(s, 0)
        assert s.klick("#wiki-mehr") is None and da(s, "document.querySelector('.tree-menu button')")
        assert not s.js("!!document.querySelector('.tree-menu [data-a=\"toc\"]')")
        s.taste()
        # Das Menü gibt seinen Verlaufseintrag mit einem Schritt zurück ab – erst danach die nächste Seite laden.
        assert da(s, "!document.querySelector('.tree-menu')")
        s.b.warten(0.8)
    # Ohne Überschriften kein Knopf.
    oeffnen(s, f"/stroemipedia/{p['ha']['slug']}")
    assert da(s, "document.getElementById('wiki-inhalt-knopf').classList.contains('hidden')")
    assert s.js("document.getElementById('wiki-inhalt-knopf').getBoundingClientRect().width") == 0
    fehlerfrei(s, "F13")


def tabellen_a12(s, p):
    """A12 am Telefon: die breite Tabelle rollt mit Randhinweis (rechts, nach dem Rollen links, am Ende keiner rechts),
    ihre Wörter bleiben ganz; die schmale passt, weil ihr langes Wort umbricht – „Erklärung“ bricht nicht."""
    # Der Randhinweis kommt aus dem ResizeObserver nach dem ersten Layout (Plan Phase 5b, B4) – darauf warten.
    oeffnen(s, f"/stroemipedia/{p['lang']['slug']}", "document.querySelectorAll('.tabelle-rand').length === 2"
                                                      " && document.querySelector('.tabelle-rand.mehr-rechts')")
    t = json.loads(s.js("""JSON.stringify([...document.querySelectorAll('.tabelle-rand')].map((r) => {
      const b = r.querySelector('.table-scroll');
      return { cls: r.className, sw: b.scrollWidth, cw: b.clientWidth, randW: r.getBoundingClientRect().width,
               spalte: document.getElementById('article').getBoundingClientRect().width,
               kopf: [...r.querySelectorAll('th')].map((th) => Math.round(th.getBoundingClientRect().height)),
               nachRechts: getComputedStyle(r, '::after').opacity };
    }))"""))
    breit, schmal = t
    assert "mehr-rechts" in breit["cls"] and "mehr-links" not in breit["cls"] and "ganz" in breit["cls"], breit
    assert breit["sw"] > breit["cw"] and breit["randW"] <= breit["spalte"] + 0.5 and breit["nachRechts"] == "1", breit
    assert schmal["sw"] <= schmal["cw"] and "mehr-" not in schmal["cls"] and "ganz" not in schmal["cls"], schmal
    assert len(set(schmal["kopf"])) == 1, schmal    # „Begriff“ und „Erklärung“ einzeilig, gleich hoch
    s.js("const b = document.querySelector('.table-scroll'); b.scrollLeft = b.scrollWidth; true")
    assert da(s, "document.querySelector('.tabelle-rand').classList.contains('mehr-links')"
                 " && !document.querySelector('.tabelle-rand').classList.contains('mehr-rechts')", 3)
    # Der Hinweis fängt keine Tipps ab.
    assert s.js("getComputedStyle(document.querySelector('.tabelle-rand'), '::before').pointerEvents") == "none"
    # F21: Blocksatz mit Silbentrennung.
    assert s.js("getComputedStyle(document.querySelector('#article .align-justify')).hyphens") == "auto"
    fehlerfrei(s, "A12")


def titel_f17(s, p, lesemodus=False):
    """F17 im Browser: Reitertitel, Suchvorschläge, Trefferseite, Übersicht; Baum und Brotkrumen ohne Abschnitt."""
    oeffnen(s, f"/stroemipedia/{p['ha']['slug']}")
    assert da(s, f"document.title === {json.dumps(f'Halten ({A}) – Strömipedia – strömis.de')}"), s.js("document.title")
    baum = s.js("[...document.querySelectorAll('#tree .baum-titel')].map((t) => t.firstChild.textContent.trim())")
    assert baum.count("Halten") == 2 and not any(t.startswith("Halten (") for t in baum), baum
    assert s.js("document.querySelector('h1.seitentitel').textContent").strip().startswith("Halten")
    # Vorschläge der Suchzeile (Telefon) bzw. über dem Baum (Rechner).
    feld = "#zeilen-suche" if s.touch else "#wiki-search"
    liste = "#zeilen-treffer" if s.touch else "#search-results"
    assert s.tippen(feld, "Halten") is None
    assert da(s, f"document.querySelectorAll('{liste} li a:not([data-alle])').length >= 2")
    vorschlaege = s.js(f"[...document.querySelectorAll('{liste} li a:not([data-alle])')].map((a) => a.textContent)")
    assert f"Halten ({A})" in vorschlaege and f"Halten ({B})" in vorschlaege, vorschlaege
    assert all(GEHEIM not in v for v in vorschlaege), vorschlaege
    s.taste("Enter", "Enter", 13)
    assert da(s, "document.querySelectorAll('.trefferliste .treffer-titel').length >= 2")
    treffer = s.js("[...document.querySelectorAll('.trefferliste .treffer-titel')].map((a) => a.textContent)")
    assert f"Halten ({A})" in treffer and f"Halten ({B})" in treffer and all(GEHEIM not in t for t in treffer), treffer
    # Eindeutig für dieses Konto: „Vorstieg“ ohne Abschnitt (der zweite liegt im lesebeschränkten Abschnitt).
    oeffnen(s, f"/stroemipedia/{p['va']['slug']}")
    assert da(s, "document.title === 'Vorstieg – Strömipedia – strömis.de'"), s.js("document.title")
    # Übersicht: die Karten nennen die Unterseiten mit Abschnitt, wo nötig.
    oeffnen(s, "/stroemipedia", "document.querySelector('.wiki-karte')")
    karten = s.js("[...document.querySelectorAll('.wiki-karte li a')].map((a) => a.textContent.trim())")
    assert f"Halten ({A})" in karten and f"Halten ({B})" in karten and "Vorstieg" in karten, karten
    fehlerfrei(s, "F17")


def listen_f17(u, p):
    """F17 in Merkliste, Verweisen, Unterseiten und „Zuletzt besucht“ (Mitglied, 1280 Maus) und für die Wiki-Verwaltung
    mit drei „Halten“ und zwei „Vorstieg“."""
    from einfuehrung_browser import PASSWORT, mail
    c = u._anmelden(mail("mitglied"), PASSWORT)
    for k in ("ha", "hb"):
        assert c.put(f"/api/wiki/pages/{p[k]['id']}/favorite", json={"favorite": True}).status_code == 200
        assert c.get(f"/api/wiki/pages/{p[k]['slug']}").status_code == 200
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
    try:
        oeffnen(s, f"/stroemipedia/{p['ziel']['slug']}", "document.querySelector('#pg-backlinks a')")
        verweise = s.js("[...document.querySelectorAll('#pg-backlinks a')].map((a) => a.textContent.trim())")
        assert sorted(verweise) == [f"Halten ({A})", f"Halten ({B})"], verweise
        merk = s.js("[...document.querySelectorAll('#favorites a')].map((a) => a.textContent.replace(/^★ /, '').trim())")
        assert sorted(merk) == [f"Halten ({A})", f"Halten ({B})"], merk
        oeffnen(s, f"/stroemipedia/{p['a']['slug']}", "document.querySelector('#pg-unterseiten a')")
        unter = s.js("[...document.querySelectorAll('#pg-unterseiten a')].map((a) => a.textContent.trim())")
        assert f"Halten ({A})" in unter and "Vorstieg" in unter, unter
        oeffnen(s, "/stroemipedia", "document.querySelector('#home-recent a')")
        zuletzt = s.js("[...document.querySelectorAll('#home-recent a')].map((a) => a.firstChild.textContent.trim())")
        assert f"Halten ({A})" in zuletzt and f"Halten ({B})" in zuletzt, zuletzt
        assert GEHEIM not in s.js("document.body.innerText"), "Name einer nicht lesbaren Seite"
        fehlerfrei(s, "F17 Listen")
    finally:
        s.schliessen()
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        oeffnen(s, f"/stroemipedia/{p['hg']['slug']}")
        assert da(s, f"document.title === {json.dumps(f'Halten ({GEHEIM}) – Strömipedia – strömis.de')}"), s.js("document.title")
        oeffnen(s, f"/stroemipedia/{p['va']['slug']}")
        assert da(s, f"document.title === {json.dumps(f'Vorstieg ({A}) – Strömipedia – strömis.de')}"), s.js("document.title")
        fehlerfrei(s, "F17 Verwaltung")
    finally:
        s.schliessen()


KRUMEN = """(() => { const n = document.querySelector('.wiki-head .krumen');
  return { kurz: n.classList.contains('kurz'), glieder: [...n.querySelectorAll('.krume')].filter((k) => k.getClientRects().length)
    .map((k) => { const t = k.querySelector('.krume-text'); return { text: t.textContent, gekuerzt: t.scrollWidth > t.clientWidth + 1,
      mitte: !!k.closest('.krumen-mitte') }; }) }; })()"""


def krumen_f22(u, p):
    """F22: Die erste Ebene bleibt immer ganz. Seit Plan Phase 5d (F18) tragen die Kopfknöpfe ab 560 px Kopfbreite ihr
    Wort und nehmen dem Pfad Platz: Am Tablet quer (1024 px, Touch) weicht der Mittelteil „…“ (vorher kürzte er sich nur),
    mit der Maus bei 1280 px (Baum und Spur daneben) bleibt nur die erste Ebene (.nur-erste)."""
    for breite in (1024, 1280):
        s = u.seite("wikiverwaltung", breite, 900, breite == 1024, angebot=False)
        try:
            oeffnen(s, f"/stroemipedia/{p['lang']['slug']}")
            s.b.warten(0.3)
            k = s.js(KRUMEN)
            erste = k["glieder"][0]
            assert erste["text"] == A and not erste["gekuerzt"], (breite, k)
            nur_erste = s.js("document.querySelector('.wiki-head .krumen').classList.contains('nur-erste')")
            if breite == 1024:
                assert k["kurz"] and not nur_erste and [g["mitte"] for g in k["glieder"]] == [False, False], k
            else:
                assert nur_erste and len(k["glieder"]) == 1, k
            # Am Rechner keine Suchzeile und kein „Inhalt“.
            assert s.js("document.getElementById('wiki-inhalt-knopf').getBoundingClientRect().width") == 0
            fehlerfrei(s, f"F22 {breite}")
        finally:
            s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        p = aufbauen(u)
        s = u.seite("mitglied", 360, 780, True, angebot=False)
        try:
            hoehen = suchzeile_f14(s, p)
            print(f"F14 bestanden (klebende Leisten {hoehen[0]} → {hoehen[1]} px).")
            inhalt_f13(s, p)
            print("F13 bestanden.")
            tabellen_a12(s, p)
            print("A12/F21 bestanden.")
            titel_f17(s, p)
        finally:
            s.schliessen()
        listen_f17(u, p)
        s = u.seite("mitglied", 1280, 900, False, angebot=False)
        try:
            titel_f17(s, p)
        finally:
            s.schliessen()
        print("F17 bestanden.")
        # Lesemodus (Konto ohne Stufe in der Strömipedia): nur freigegebene Seiten zählen.
        s = u.seite("pruefer", 390, 844, True, angebot=False)
        try:
            oeffnen(s, f"/stroemipedia/{p['lang']['slug']}")
            assert s.js("document.querySelector('.wiki-shell').dataset.modus") == "lesemodus"
            suchzeile_f14(s, p, lesemodus=True)
            inhalt_f13(s, p, lesemodus=True)
            tabellen_a12(s, p)
            titel_f17(s, p, lesemodus=True)
        finally:
            s.schliessen()
        print("Lesemodus bestanden.")
        krumen_f22(u, p)
        print("F22 bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_titel_zusaetze()
    test_startseite()
    test_browser()
    print(json.dumps({"ok": True}))
