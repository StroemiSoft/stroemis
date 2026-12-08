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

A17  Alternativtexte (Entscheidung des Nutzers „Editor fragt + Liste der Altfälle“): Nach dem Einfügen eines Bildes – über
     das Einfügemenü, aus der Zwischenablage, durch Hineinziehen, eines oder mehrere – öffnet der Dialog
     „Bildbeschreibung“; der Dateiname wird nicht mehr eingetragen. „Schmuckbild – ohne Beschreibung“ schreibt
     ![Schmuckbild](…): leeres alt in der Leseansicht, kein Eintrag in der Liste – und übersteht Speichern, Neuladen,
     „Als Markdown kopieren“, Export und Import. Die Liste „Bilder ohne Beschreibung“ zeigt je Seite, die das Konto
     bearbeiten darf, die Bilder mit leerem Alternativtext ohne Bildunterschrift oder nur mit Dateinamen.

1. Statisch. 2. Schnittstelle (Test-Client). 3. Browser (Chromium über tests/einfuehrung_browser.Umgebung). Ohne Chromium
„übersprungen“. Alle Inhalte sind Platzhalter."""
import base64
import io
import json
import os
import sys
import tempfile
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANTHRAZIT = "rgb(87, 87, 86)"          # Links seit dem Maßnahmenplan vom 08.12.2026 (vorher --rot-auf-flaeche auf Flächen)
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
    assert "overflow-wrap: anywhere;" in abschnitt(css, "\n.toc-list a { display: block;", "}")
    # A9: Links auf Flächen – seit dem Maßnahmenplan vom 08.12.2026 (Phase 1) überall Anthrazit, auch im Editor; keine
    # eigene Regel mehr für Flächen. Hervorhebung und Code im Link übernehmen die Farbe des Links.
    assert "a { color: var(--anthrazit); text-decoration: underline;" in css and "{ color: var(--rot-auf-flaeche); }" not in css
    assert ('.wiki-content a:not(.btn) :is(mark, code),\n.wiki-editor .toastui-editor-ww-container .toastui-editor-contents '
            'a:not([href*="/media/wiki/"]) :is(mark, code) { color: inherit; }') in css
    assert ('.toastui-editor-contents a:not([href*="/media/wiki/"]) { color: var(--anthrazit); text-decoration: underline; }') in css
    # A17: ein Dialog für alle Wege; der Dateiname wird nirgends mehr zur Beschreibung; die Marke an einer Stelle je Sprache.
    py, ueb = lies("app/api_wiki.py"), lies("app/static/js/uebung/wiki.js")
    assert 'const SCHMUCKBILD = "Schmuckbild";' in md and 'SCHMUCKBILD = "Schmuckbild"' in py
    assert 'alt="${esc(istSchmuckbild(text) ? "" : text || "")}"' in md
    assert 'if (istSchmuckbild(img.getAttribute("alt"))) img.setAttribute("alt", "");' in md
    assert "SCHMUCKBILD, istSchmuckbild," in md
    for teil in ('const alt = r.kind === "image" ? "" : nameOhneEndung(f.name);',
                 'if (r.kind === "image") { insert(`![](${r.url})\\n`); bilder.push(r.url); }',
                 'if (state.editor) state.editor.exec("addImage", { imageUrl: r.url, altText: "" });',
                 "if (state.bildNachfrage) state.bildNachfrage([r.url]);", "state.bildNachfrage = bildNachfragen;",
                 "state.bildNachfrage = null;", 'if (kind === "image") bildNachfragen([url]);',
                 "bildNachfragen(bilder);", "beschreibungDialog([index], false);",
                 '${btn("data-act", "alt", "Bildbeschreibung", "ALT", "abbr")}',
                 "texte.set(b.i, schmuck ? MD.SCHMUCKBILD : text);",
                 'art.querySelectorAll("img").forEach((img, n) => { img.id = `bild:${n + 1}`; });',
                 'const BILDERLISTE = "/stroemipedia?bilder=ohne-beschreibung";',
                 "if (q === null && bilderlisteInAdresse()) return zeigeBilderliste();"):
        assert teil in wiki, teil
    assert "den Alternativtext trägst du am Bild" not in wiki and wiki.count("<h2>Bildbeschreibung</h2>") == 1
    # Der alte Dialog bleibt nur für den Titel eines Bausteins.
    assert "altDialog" not in wiki and 'titelDialog(fr, "Titel des Bausteins",' in wiki
    assert '@bp.get("/bilder-ohne-beschreibung")' in py and "if bilder and can_edit(r) and can_read(r):" in py
    assert "alt = m.group(1) if bildtext and not ist_schmuckbild(m.group(1)) else \"\"" in py
    assert '["GET", "/api/wiki/bilder-ohne-beschreibung", () => ({ bilder: 0, seiten: [] })],' in ueb
    for regel in (".bildtext-zeile { display: flex;", ".bilderliste { list-style: none;", "#home-bilder a { white-space: nowrap; }",
                  "  #home-bilder a { padding-top: 14px; padding-bottom: 14px; }"):
        assert regel in css, regel
    print("Statisch bestanden.")


# --- 2. Schnittstelle --------------------------------------------------------------------------------------------------

def test_regeln():
    """bilder_ohne_beschreibung: was zählt – und was nicht (Schmuckbild, Bildunterschrift, Video, Ton, Baustein, Code)."""
    from app import api_wiki as w
    namen = {"abc123.jpg": "Platzhalter am Fluss.JPG"}
    faelle = {
        "Text\n\n![](/media/wiki/abc123.jpg)\n\nText": [(1, "leer", "")],
        "![Platzhalterbeschreibung](/media/wiki/abc123.jpg#w=60%)": [],
        "![Schmuckbild](/media/wiki/abc123.jpg) und ![ schmuckbild ](/media/wiki/x.png)": [],
        '![](/media/wiki/abc123.jpg "Unterschrift")': [],
        "![](/media/wiki/abc123.jpg)\n\n*Die Unterschrift*\n": [],
        "![](/media/wiki/abc123.jpg)\n_Die Unterschrift_\n": [],
        "![](/media/wiki/abc123.jpg)\n\n***fett und kursiv***": [],
        "> ![](/media/wiki/abc123.jpg)\n>\n> *Unterschrift im Zitat*": [],
        "![](/media/wiki/abc123.jpg)\n\nText\n\n*kursiv, aber nicht direkt darunter*": [(1, "leer", "")],
        "![](/media/wiki/abc123.jpg)\n\n*a* und *b*": [(1, "leer", "")],
        "![](/media/wiki/abc123.jpg)\n\n**nur fett**": [(1, "leer", "")],
        "![foto.png](/media/wiki/abc123.jpg)": [(1, "dateiname", "foto.png")],
        "![Platzhalter am Fluss](/media/wiki/abc123.jpg)": [(1, "dateiname", "Platzhalter am Fluss")],      # Name beim Hochladen
        "![abc123](/media/wiki/abc123.jpg)": [(1, "dateiname", "abc123")],                                  # abgelegter Name
        "![IMG_2034](/media/wiki/q.jpg) ![Screenshot 2026-11-03 at 10.22.11](/media/wiki/r.png)":
            [(1, "dateiname", "IMG_2034"), (2, "dateiname", "Screenshot 2026-11-03 at 10.22.11")],
        "![P-Schlinge am Baum](/media/wiki/q.jpg) ![Bild 3 der Reihe](/media/wiki/r.png)": [],
        "![Video](/media/wiki/film.mp4) ![](/media/wiki/ton.mp3) ![Baustein](/media/wiki/x.html#h=420) ![](/media/wiki/b.jpg)":
            [(1, "leer", "")],
        "```\n![](/media/wiki/a.jpg)\n```\n\n`![](/media/wiki/b.jpg)` und ![](/media/wiki/c.jpg)": [(1, "leer", "")],
        '<img src="/media/wiki/a.jpg"> <img alt="Platzhalter" src="/media/wiki/b.jpg"> <figure><img src="/media/wiki/c.jpg">'
        '<figcaption>U</figcaption></figure> <img src="/media/wiki/d.jpg" alt="Schmuckbild">': [(1, "leer", "")],
        "![Foto \\[1\\]](/media/wiki/a.jpg) ![\\[1\\].jpg](/media/wiki/b.jpg)": [(2, "dateiname", "[1].jpg")],
        "| A | B |\n| --- | --- |\n| ![](/media/wiki/a.jpg) | ![Platzhalter](/media/wiki/b.jpg) |": [(1, "leer", "")],
        "Kein Bild, nur Text mit ! und [Link](/stroemipedia/x).": [],
    }
    for text, soll in faelle.items():
        ist = [(b["nr"], b["art"], b["alt"]) for b in w.bilder_ohne_beschreibung(text, namen)]
        assert ist == soll, (text, ist)
    assert w.bilder_ohne_beschreibung("![](/media/wiki/a.jpg#w=40%)")[0]["url"] == "/media/wiki/a.jpg"
    # Die Marke ist kein Bildtext: Der Ausschnitt der Suche zeigt sie nicht.
    assert w.klartext("Vor ![Schmuckbild](/media/wiki/a.jpg) ![Platzhalter](/media/wiki/b.jpg) nach", bildtext=True) == "Vor Platzhalter nach"
    print("Regeln bestanden.")


def test_schnittstelle():
    """Die Liste mit Rechtegrenze (nur Seiten, die das Konto bearbeiten darf; Lesemodus 403), die Zahlen für den Hinweis,
    Papierkorb – und die Schmuckbild-Marke durch Markdown-Export, ZIP-Export und Import."""
    from test_smoke import H, jpeg, make_app
    from test_wiki_lesemodus import konto

    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = app.test_client()
        assert adm.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        red, red_id = konto(app, adm, "redakteur@example.org", "Redakteurin Platzhalter", {"wiki": 2})
        mit, mit_id = konto(app, adm, "mitglied@example.org", "Mitglied Platzhalter", {"wiki": 1})
        ohne, _ = konto(app, adm, "ohne@example.org", "Mitglied ohne Freigabe", {"wiki": 1})
        leser, _ = konto(app, adm, "leser@example.org", "Leserin Platzhalter", {"wiki": 0, "karte": 1})

        def datei(c, name):
            r = c.post("/api/wiki/files", data={"file": (jpeg(False), name)}, headers=H, content_type="multipart/form-data")
            assert r.status_code == 200, r.get_json()
            return r.json["url"]

        def seite(c, titel, inhalt, parent=None):
            r = c.post("/api/wiki/pages", json={"title": titel, "content": f"# {titel}\n\n{inhalt}", "parent_id": parent})
            assert r.status_code == 201, r.get_json()
            return r.json["page"]

        def liste(c, zahl=False):
            r = c.get("/api/wiki/bilder-ohne-beschreibung" + ("?zahl=1" if zahl else ""))
            assert r.status_code == 200, r.get_json()
            return r.json

        u1, u2 = datei(adm, "IMG_2034.jpg"), datei(adm, "Platzhalter am Ufer.jpg")
        a = seite(adm, "Platzhalter A", f"![]({u1})\n\n![Platzhalter am Ufer]({u2}#w=50%)\n\n![Eine echte Beschreibung]({u1})\n\n"
                                         f"![Schmuckbild]({u2})\n\n![]({u2})\n\n*Mit Bildunterschrift*\n")
        b = seite(red, "Platzhalter B", f"Text ![]({datei(red, 'platzhalter-b.jpg')}) Text")
        seite(adm, "Platzhalter C", f"![IMG_2034]({u1})", a["id"])                     # Unterseite von A
        d = seite(adm, "Platzhalter D", f"![]({u1})")
        seite(adm, "Platzhalter E", f"![Beschrieben]({u1}) und ![Schmuckbild]({u2})")   # nichts offen
        assert adm.put(f"/api/wiki/pages/{d['id']}/editors", json={"user_ids": [mit_id]}).status_code == 200

        alle = liste(adm)
        assert alle["bilder"] == 5 and [s["title"] for s in alle["seiten"]] == ["Platzhalter A", "Platzhalter B", "Platzhalter C", "Platzhalter D"], alle
        assert [(x["nr"], x["art"], x["alt"], x["url"]) for x in alle["seiten"][0]["bilder"]] == [
            (1, "leer", "", u1), (2, "dateiname", "Platzhalter am Ufer", u2)], alle["seiten"][0]
        assert alle["seiten"][2]["bilder"] == [{"nr": 1, "art": "dateiname", "alt": "IMG_2034", "url": u1}]
        assert alle["seiten"][0]["slug"] == a["slug"] and alle["seiten"][0]["id"] == a["id"]
        assert liste(adm, zahl=True) == {"bilder": 5, "seiten": 4}
        # Rechtegrenze: Redakteurin nur ihre eigene Seite, das Mitglied nur die freigegebene, ohne Freigabe nichts.
        assert [s["title"] for s in liste(red)["seiten"]] == ["Platzhalter B"]
        assert [s["title"] for s in liste(mit)["seiten"]] == ["Platzhalter D"] and liste(mit, zahl=True) == {"bilder": 1, "seiten": 1}
        assert liste(ohne) == {"bilder": 0, "seiten": []} and liste(ohne, zahl=True) == {"bilder": 0, "seiten": 0}
        # Eine Freigabe an A gilt auch für die Unterseite C.
        assert adm.put(f"/api/wiki/pages/{a['id']}/editors", json={"user_ids": [mit_id]}).status_code == 200
        assert [s["title"] for s in liste(mit)["seiten"]] == ["Platzhalter A", "Platzhalter C", "Platzhalter D"]
        # Lesemodus und ohne Anmeldung: keine Liste.
        assert leser.get("/api/wiki/bilder-ohne-beschreibung").status_code == 403
        assert app.test_client().get("/api/wiki/bilder-ohne-beschreibung").status_code == 401
        # Eintragen nimmt das Bild aus der Liste – als Beschreibung wie als Schmuckbild; der Papierkorb ebenso.
        inhalt = adm.get(f"/api/wiki/pages/{d['slug']}?leise=1").json["page"]
        r = adm.put(f"/api/wiki/pages/{d['id']}", json={"title": "Platzhalter D", "content": inhalt["content"].replace("![](", "![Schmuckbild]("),
                                                         "format": "markdown", "base_version": inhalt["version"]})
        assert r.status_code == 200, r.get_json()
        assert "Platzhalter D" not in [s["title"] for s in liste(adm)["seiten"]]
        assert adm.delete(f"/api/wiki/pages/{b['id']}", headers=H).status_code == 200
        assert [s["title"] for s in liste(adm)["seiten"]] == ["Platzhalter A", "Platzhalter C"]

        # Die Marke übersteht den Markdown-Export …
        r = adm.get(f"/api/wiki/pages/{a['id']}/export")
        assert r.status_code == 200 and f"![Schmuckbild]({u2})" in r.get_data(as_text=True)
        # … den ZIP-Export samt Unterseiten und den Import (Adressen werden umgeschrieben, die Beschreibung bleibt).
        r = adm.get(f"/api/wiki/pages/{a['id']}/export?children=1")
        assert r.status_code == 200, r.get_json()
        archiv = r.get_data()
        with zipfile.ZipFile(io.BytesIO(archiv)) as z:
            md = next(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith("Platzhalter A.md"))
        assert "![Schmuckbild](" in md and "![](" in md
        ziel = seite(adm, "Platzhalter Import", "Text.")
        r = adm.post("/api/wiki/import", data={"file": (io.BytesIO(archiv), "import.zip"), "parent_id": str(ziel["id"])}, headers=H,
                     content_type="multipart/form-data")
        assert r.status_code in (200, 201), r.get_json()
        neu = next(x for x in r.json["seiten"] if x["title"] == "Platzhalter A")
        text = adm.get(f"/api/wiki/pages/{neu['slug']}?leise=1").json["page"]["content"]
        assert text.count("![Schmuckbild](/media/wiki/") == 1 and "![Eine echte Beschreibung](/media/wiki/" in text, text
        importiert = next(s for s in liste(adm)["seiten"] if s["id"] == neu["id"])
        # „Platzhalter am Ufer“ war der Name beim Hochladen – den kennt die importierte Datei nicht mehr (sie heißt nach
        # der abgelegten); ein gewöhnliches Wort gilt dann als Beschreibung. Das leere Bild bleibt in der Liste.
        assert [(x["nr"], x["art"]) for x in importiert["bilder"]] == [(1, "leer")], importiert
        # Die Suche findet die Seite weiter, der Ausschnitt nennt die Marke nicht.
        r = adm.get("/api/wiki/search?q=Schmuckbild&alle=1")
        assert r.status_code == 200 and r.json["results"] and all("Schmuckbild" not in (x.get("snippet") or "") for x in r.json["results"]), r.json
    print("Schnittstelle bestanden.")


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
    p["links"] = seite("Platzhalter Links", f"Im Text [{LANG}]({LANG}) und weiter.\n\n## {LANGER_TITEL}\n\n- [{LANG}]({LANG})\n\n"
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
        s = u.seite(rolle, 1280, 800, False, angebot=False)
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
    s = u.seite("wikiverwaltung", 1024, 768, True, angebot=False)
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
        s = u.seite(rolle, 375, 800, True, angebot=False)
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
        s = u.seite(rolle, 320, 800, touch, angebot=False)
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
            # Eine Überschrift aus einem langen Wort bricht auch im Inhaltsverzeichnis um – hier in der Schublade.
            if rolle == "wikiverwaltung" and touch:
                assert s.klick("#wiki-inhalt-knopf") is None and da(s, "document.querySelector('#wiki-inhalt.open a')")
                s.b.warten(0.4)
                assert s.js("[...document.querySelectorAll('#wiki-inhalt a')].every((a) => a.scrollWidth <= a.clientWidth + 1)"
                            " && document.getElementById('wiki-inhalt').scrollWidth <= document.getElementById('wiki-inhalt').clientWidth + 1")
                s.taste()
                assert da(s, "!document.querySelector('#wiki-inhalt.open')")
        finally:
            s.schliessen()
    # … und in der Spur am Rechner (236 px): kein Eintrag breiter als sein Kasten, die Spur rollt nicht seitwärts.
    s = u.seite("wikiverwaltung", 1280, 800, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['links']['slug']}", warten=0.3)
        angebot_weg(s)
        assert da(s, "document.querySelector('.wiki-rail #toc a')", 15)
        assert s.js("[...document.querySelectorAll('.wiki-rail #toc a')].every((a) => a.scrollWidth <= a.clientWidth + 1)"
                    " && document.getElementById('wiki-rail').scrollWidth <= document.getElementById('wiki-rail').clientWidth + 1")
        fehlerfrei(s, "A22 Spur 1280")
    finally:
        s.schliessen()


def a9_links_auf_flaechen(u, p):
    """Jeder Linktext auf der Seite mit allen Flächen hat mindestens 4,5 : 1 – Leseansicht (mit Marke der kommentierten
    Stelle), Lesemodus und Editor; Links stehen überall in Anthrazit (seit dem 08.12.2026, vorher auf Flächen dunkelrot)."""
    for rolle in ("wikiverwaltung", "pruefer"):
        s = u.seite(rolle, 1280, 900, False, angebot=False)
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
                assert farbe[text] == ANTHRAZIT, (rolle, text, farbe[text])
            fehlerfrei(s, f"A9 {rolle}")
            if rolle == "wikiverwaltung":
                s.js("document.getElementById('pg-edit').click(); true")
                ww = ".toastui-editor-ww-container .toastui-editor-contents"
                assert da(s, f"document.body.classList.contains('editing') && document.querySelectorAll('{ww} a').length >= 18", 30)
                k = s.js(f"{KONTRAST}('{ww}')")
                assert len(k) >= 18 and all(x[2] >= 4.5 for x in k), [x for x in k if x[2] < 4.5]
                farbe = {x[0]: x[1] for x in k}
                for text in ("Link in Hervorhebung", "link im code", "Link im Kopf", "Link im Zitat", "Link info", "Link flieder", "Link im Titel"):
                    assert farbe[text] == ANTHRAZIT, (text, farbe[text])
                fehlerfrei(s, "A9 Editor")
        finally:
            s.schliessen()


# --- A17 im Browser ------------------------------------------------------------------------------------------------------

BILD = os.path.join(WURZEL, "app/static/uebung/karte/uebungsbild-1.jpg")
PM = ".toastui-editor-ww-container .ProseMirror"
DIALOG = """(() => { const d = document.querySelector('dialog[open]');
  return { titel: d.querySelector('h2').textContent, knoepfe: [...d.querySelectorAll('.dlg-actions button')].map((k) => k.textContent),
    zeilen: [...d.querySelectorAll('.bildtext-zeile')].map((z) => [z.querySelector('label').textContent, z.querySelector('input[type=text]').value,
      z.querySelector('input[type=text]').disabled, z.querySelector('input[type=checkbox]').checked, z.querySelector('img').naturalWidth > 0]) }; })()"""


def datei_js(name):
    """Ein File-Objekt mit dem Übungsbild unter dem Namen name – für Einfügen und Hineinziehen."""
    with open(BILD, "rb") as fh:
        roh = base64.b64encode(fh.read()).decode()
    return f"new File([Uint8Array.from(atob('{roh}'), (c) => c.charCodeAt(0))], {json.dumps(name)}, {{ type: 'image/jpeg' }})"


def editor_bilder(s):
    """[Alternativtext, …] der Bilder im Editor, in der Reihenfolge des Texts."""
    return s.js(f"[...document.querySelectorAll('{PM} img')].filter((i) => !i.classList.contains('ProseMirror-separator')).map((i) => i.getAttribute('alt'))")


def dialog_offen(s, wo):
    assert da(s, "document.querySelector('dialog[open] #bt-ok') && [...document.querySelectorAll('dialog[open] .bildtext-zeile img')].every((i) => i.complete)", 20), wo
    return s.js(DIALOG)


def dialog_zu(s):
    assert da(s, "!document.querySelector('dialog[open]')", 5)
    s.b.warten(0.3)                      # der Dialog gibt seinen Schritt im Verlauf zurück


def editor_oeffnen(s, slug):
    s.oeffnen(f"/stroemipedia/{slug}", warten=0.3)
    angebot_weg(s)
    assert da(s, "document.getElementById('pg-edit')", 15)
    s.js("document.getElementById('pg-edit').click(); true")
    assert da(s, f"document.body.classList.contains('editing') && document.querySelector('{PM}')", 30)
    s.b.warten(0.8)


def einfuegen(s, namen):
    """Dateien aus der Zwischenablage in den Editor einfügen (eine: Toast UI ruft addImageBlobHook, mehrere: uploadMany)."""
    dateien = "".join(f"dt.items.add({datei_js(n)}); " for n in namen)
    s.js(f"(() => {{ const pm = document.querySelector('{PM}'); pm.focus(); const dt = new DataTransfer(); {dateien}"
         "pm.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); return true; })()")


def a17_einfuegen(u):
    """Jeder Weg, auf dem ein Bild in den Artikel kommt, fragt nach der Bildbeschreibung – ein Dialog, auch für mehrere
    Bilder; nie steht der Dateiname als Beschreibung im Text. Schmuckbild und „Später“ unterscheiden sich; alles übersteht
    „Als Markdown kopieren“, Speichern und Neuladen."""
    r = u.adm.post("/api/wiki/pages", json={"title": "Platzhalter Bilder", "content": "# Platzhalter Bilder\n\nErster Absatz.\n\nZweiter Absatz.\n"})
    assert r.status_code == 201, r.get_json()
    p = r.json["page"]
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        editor_oeffnen(s, p["slug"])
        # A: „Bild“ im Einfügemenü (Dateiauswahl)
        s.b.rufen("Page.setInterceptFileChooserDialog", enabled=True)
        s.js(f"(() => {{ const pm = document.querySelector('{PM}'); pm.focus(); const a = getSelection(); a.selectAllChildren(pm.lastElementChild); a.collapseToEnd(); return true; }})()")
        s.taste("Enter", "Enter", 13)
        s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="/", code="Slash", text="/", unmodifiedText="/", windowsVirtualKeyCode=191)
        s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="/", code="Slash", windowsVirtualKeyCode=191)
        assert da(s, "document.querySelector('.ed-slash:not(.hidden) button')", 5)
        s.b.ereignisse = []
        s.b.js("[...document.querySelectorAll('.ed-slash button')].find((k) => k.querySelector('strong').textContent === 'Bild').click(); true")
        knoten, ende = None, time.time() + 10
        while knoten is None and time.time() < ende:
            s.b.warten(0.1)
            knoten = next((e["params"]["backendNodeId"] for e in s.b.ereignisse if e.get("method") == "Page.fileChooserOpened"), None)
        assert knoten, "„Bild“ öffnet keine Dateiauswahl"
        s.b.rufen("DOM.setFileInputFiles", files=[BILD], backendNodeId=knoten)
        d = dialog_offen(s, "Einfügemenü")
        assert d == {"titel": "Bildbeschreibung", "knoepfe": ["Später", "Übernehmen"], "zeilen": [["Beschreibung", "", False, False, True]]}, d
        assert editor_bilder(s) == [""], editor_bilder(s)                    # ohne Dateinamen im Text
        assert s.js("document.activeElement.id") == "bt-0"
        s.b.rufen("Input.insertText", text="Platzhalter: Retter am Ufer")
        s.taste("Enter", "Enter", 13)
        dialog_zu(s)
        assert editor_bilder(s) == ["Platzhalter: Retter am Ufer"]
        assert s.js("document.getElementById('toast').textContent") == "Bild hochgeladen"
        # B: eine Datei aus der Zwischenablage – „48698.jpg“ kam über Toast UI bisher als Alternativtext in den Text
        einfuegen(s, ["48698.jpg"])
        d = dialog_offen(s, "Zwischenablage")
        assert d["zeilen"] == [["Beschreibung", "", False, False, True]], d
        assert editor_bilder(s)[1] == "", editor_bilder(s)
        assert s.klick("dialog[open] #bs-0") is None
        assert da(s, "document.querySelector('dialog[open] #bt-0').disabled && document.querySelector('dialog[open] #bs-0').checked")
        assert s.klick("dialog[open] #bt-ok") is None
        dialog_zu(s)
        assert editor_bilder(s) == ["Platzhalter: Retter am Ufer", "Schmuckbild"]
        # C: eine Datei hineinziehen – „Später“ lässt das Bild unbeschrieben (nicht Schmuckbild)
        s.js(f"(() => {{ const pm = document.querySelector('{PM}'); const r = pm.lastElementChild.getBoundingClientRect(); const dt = new DataTransfer();"
             f" dt.items.add({datei_js('Platzhalter Datei.jpg')});"
             " pm.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true, clientX: r.left + 20, clientY: r.top + 5 })); return true; })()")
        dialog_offen(s, "Hineinziehen")
        assert s.klick("dialog[open] [data-close]") is None
        dialog_zu(s)
        assert editor_bilder(s) == ["Platzhalter: Retter am Ufer", "Schmuckbild", ""]
        # D: zwei Dateien auf einmal – ein Dialog mit zwei Zeilen, nicht zwei Dialoge nacheinander
        einfuegen(s, ["IMG_2034.jpg", "Platzhalter Zwei.jpg"])
        d = dialog_offen(s, "zwei Dateien")
        assert d["zeilen"] == [["Bild 1 von 2", "", False, False, True], ["Bild 2 von 2", "", False, False, True]], d
        s.js("document.querySelector('dialog[open] #bt-0').focus(); true")
        s.b.rufen("Input.insertText", text="Platzhalter [1]")
        assert s.klick("dialog[open] #bt-ok") is None
        dialog_zu(s)
        assert editor_bilder(s) == ["Platzhalter: Retter am Ufer", "Schmuckbild", "", "Platzhalter [1]", ""]
        assert da(s, "/^1 Bild noch ohne Beschreibung/.test(document.getElementById('toast').textContent)", 3)
        # E: „ALT“ am Bild öffnet denselben Dialog mit dem heutigen Stand; „Abbrechen“ ändert nichts
        s.js(f"(() => {{ const i = [...document.querySelectorAll('{PM} img')].find((x) => x.getAttribute('alt') === 'Schmuckbild'); i.id = 'probe-schmuck';"
             " i.scrollIntoView({ block: 'center' }); return true; })()")
        s.b.warten(0.4)
        assert s.klick("#probe-schmuck") is None and da(s, "document.querySelector('.ed-ctx:not(.hidden) [data-act=alt]')", 5)
        assert s.js("(() => { const k = document.querySelector('.ed-ctx [data-act=alt]'); return [k.title, k.textContent]; })()") == ["Bildbeschreibung", "ALT"]
        s.js("document.querySelector('.ed-ctx [data-act=alt]').click(); true")
        d = dialog_offen(s, "ALT")
        assert d == {"titel": "Bildbeschreibung", "knoepfe": ["Abbrechen", "Übernehmen"], "zeilen": [["Beschreibung", "", True, True, True]]}, d
        assert s.klick("dialog[open] [data-close]") is None
        dialog_zu(s)
        assert editor_bilder(s)[1] == "Schmuckbild"
        # „Als Markdown kopieren“ (Strg+Umschalt+C) und Speichern
        s.js("navigator.clipboard.writeText = (t) => { window.__kopiert = t; return Promise.resolve(); }; true")
        s.js(f"document.querySelector('{PM}').focus(); true")
        s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="C", code="KeyC", windowsVirtualKeyCode=67, modifiers=10)
        s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="C", code="KeyC", windowsVirtualKeyCode=67, modifiers=10)
        assert da(s, "window.__kopiert", 5)
        kopiert = s.js("window.__kopiert")
        assert da(s, "/^Gespeichert/.test(document.getElementById('ed-status').textContent)", 30), s.js("document.getElementById('ed-status').textContent")
        gespeichert = u.adm.get(f"/api/wiki/pages/{p['slug']}?leise=1").json["page"]["content"]
        for text in (kopiert, gespeichert):
            assert text.count("![Schmuckbild](/media/wiki/") == 1 and text.count("![](/media/wiki/") == 2, text
            assert "![Platzhalter: Retter am Ufer](/media/wiki/" in text and "![Platzhalter \\[1\\]](/media/wiki/" in text, text
            for name in ("48698", "uebungsbild", "Platzhalter Datei", "IMG_2034", "Platzhalter Zwei"):
                assert name not in text, (name, text)
        fehlerfrei(s, "A17 Editor 1280")
        # Leseansicht nach dem Neuladen: Schmuckbild mit leerem alt, jedes Bild mit seiner Kennung
        s.oeffnen(f"/stroemipedia/{p['slug']}", warten=0.3)
        assert da(s, "document.querySelectorAll('#article img').length === 5", 15)
        assert s.js("[...document.querySelectorAll('#article img')].map((i) => [i.id, i.getAttribute('alt')])") == [
            ["bild:1", "Platzhalter: Retter am Ufer"], ["bild:2", ""], ["bild:3", ""], ["bild:4", "Platzhalter [1]"], ["bild:5", ""]]
        offen = next(x for x in u.adm.get("/api/wiki/bilder-ohne-beschreibung").json["seiten"] if x["id"] == p["id"])
        assert [(b["nr"], b["art"]) for b in offen["bilder"]] == [(3, "leer"), (5, "leer")], offen       # das Schmuckbild (2) fehlt
        fehlerfrei(s, "A17 Leseansicht 1280")
    finally:
        s.schliessen()
    # Am Telefon: derselbe Dialog mit Tippflächen ab 44 px; der Titel nimmt den Fokus (keine Tastatur über dem Dialog).
    s = u.seite("wikiverwaltung", 390, 844, True, angebot=False)
    try:
        editor_oeffnen(s, p["slug"])
        einfuegen(s, ["Platzhalter Telefon.jpg"])
        d = dialog_offen(s, "Telefon")
        assert d["zeilen"] == [["Beschreibung", "", False, False, True]], d
        for sel in ("dialog[open] #bt-0", "dialog[open] label.inline", "dialog[open] [data-close]", "dialog[open] #bt-ok"):
            t = s.js(f"({TREFFER})({json.dumps(sel)})")
            assert t["trifft"] and t["h"] >= 44, (sel, t)
        assert s.js("document.activeElement.tagName") == "H2"
        assert not s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        assert s.klick("dialog[open] #bs-0") is None
        assert da(s, "document.querySelector('dialog[open] #bs-0').checked")
        assert s.klick("dialog[open] #bt-ok") is None
        dialog_zu(s)
        assert editor_bilder(s).count("Schmuckbild") == 2, editor_bilder(s)           # das neue steht an der Schreibstelle
        assert da(s, "/^Gespeichert/.test(document.getElementById('ed-status').textContent)", 30)
        fehlerfrei(s, "A17 Editor 390")
    finally:
        s.schliessen()


def a17_liste(u):
    """Hinweis auf der Übersicht → Liste „Bilder ohne Beschreibung“ → Sprung an das Bild; nur für Seiten, die das Konto
    bearbeiten darf; im Lesemodus keine Liste."""
    with open(BILD, "rb") as fh:
        r = u.adm.post("/api/wiki/files", data={"file": (io.BytesIO(fh.read()), "IMG_2034.jpg")}, headers={"X-Requested-With": "XMLHttpRequest"},
                       content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    url = r.json["url"]
    text = "".join(f"## Abschnitt {n}\n\n{'Text. ' * 150}\n\n" for n in "AB")
    r = u.adm.post("/api/wiki/pages", json={"title": "Platzhalter Altfälle", "content": f"# Platzhalter Altfälle\n\n![Beschrieben]({url})\n\n{text}"
                                             f"![IMG_2034]({url})\n\n{text}![]({url})\n\n![Schmuckbild]({url})\n\n![]({url})\n\n*Unterschrift*\n"})
    assert r.status_code == 201, r.get_json()
    p = r.json["page"]
    soll = u.adm.get("/api/wiki/bilder-ohne-beschreibung?zahl=1").json
    assert soll["bilder"] >= 2 and soll["seiten"] >= 1, soll
    for breite, hoehe, touch in ((1280, 900, False), (390, 844, True)):
        s = u.seite("wikiverwaltung", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen("/stroemipedia", warten=0.3)
            angebot_weg(s)
            assert da(s, "document.querySelector('#home-bilder .notice a')", 15), breite
            hinweis = s.js("document.querySelector('#home-bilder .notice').innerText.replace(/\\s+/g, ' ')")
            n_b, n_s = soll["bilder"], soll["seiten"]
            assert hinweis.startswith(f"{n_b} Bilder auf {n_s} Seite{'' if n_s == 1 else 'n'}, die du bearbeiten darfst, haben noch keine Beschreibung"), hinweis
            assert s.js("document.querySelector('#home-bilder a').getClientRects().length") == 1      # der Link bricht nicht um
            s.js("document.getElementById('home-bilder').scrollIntoView({ block: 'center' }); true")
            t = s.js(f"({TREFFER})('#home-bilder .notice a')")
            assert t["trifft"] and t["h"] >= (44 if touch else 17), (breite, t)                       # am Finger 44 px, die Zeile bleibt
            fehlerfrei(s, f"A17 Übersicht {breite}")
            assert s.klick("#home-bilder .notice a") is None
            assert da(s, "document.querySelector('.bilderliste a') && [...document.querySelectorAll('.bilderliste img')].slice(0, 2).every((i) => i.complete)", 15), breite
            assert s.js("[location.pathname + location.search, document.title, document.querySelector('#wiki-content h1').textContent, document.activeElement.className]") == [
                "/stroemipedia?bilder=ohne-beschreibung", "Bilder ohne Beschreibung – Strömipedia – strömis.de", "Bilder ohne Beschreibung", "treffer-kopf"]
            assert s.js("document.querySelector('.bilder-zahl').textContent") == f"{n_b} Bilder auf {n_s} Seite{'' if n_s == 1 else 'n'}"
            eintrag = s.js(f"""(() => {{ const sec = document.getElementById('bs-{p["id"]}').closest('section');
              return {{ titel: sec.querySelector('h2 a').textContent, zahl: sec.querySelector('h2 .badge').textContent,
                bilder: [...sec.querySelectorAll('.bilderliste a')].map((a) => [a.getAttribute('href'), a.innerText.replace(/\\s+/g, ' ').trim(),
                  a.querySelector('img').naturalWidth > 0, Math.round(a.getBoundingClientRect().height)]) }}; }})()""")
            assert eintrag["titel"] == "Platzhalter Altfälle" and eintrag["zahl"] == "2", eintrag
            assert [b[:3] for b in eintrag["bilder"]] == [
                [f"/stroemipedia/{p['slug']}#bild:2", "Bild 2, nur der Dateiname: „IMG_2034“", True],
                [f"/stroemipedia/{p['slug']}#bild:3", "Bild 3, ohne Beschreibung", True]], eintrag
            assert all(b[3] >= 44 for b in eintrag["bilder"]), eintrag
            fehlerfrei(s, f"A17 Liste {breite}")
            # Sprung an die Stelle: das dritte Bild steht unter den Leisten im Fenster; Zurück führt zur Liste.
            assert s.klick(f"#bs-{p['id']} ~ .bilderliste li:nth-child(2) a") is None
            assert da(s, "location.hash === '#bild:3' && document.getElementById('bild:3')", 15), breite
            assert da(s, "(() => { const r = document.getElementById('bild:3').getBoundingClientRect(); return r.top >= 40 && r.top < innerHeight / 2; })()", 5), \
                s.js("Math.round(document.getElementById('bild:3').getBoundingClientRect().top)")
            fehlerfrei(s, f"A17 Sprung {breite}")
            s.js("history.back(); true")
            assert da(s, "location.search === '?bilder=ohne-beschreibung' && document.querySelector('.bilderliste a')", 15), breite
        finally:
            s.schliessen()
    # Mitglied ohne Bearbeitungsrecht: kein Hinweis, die Liste ist leer – mit Satz und Weg zurück.
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/stroemipedia", warten=0.3)
        angebot_weg(s)
        assert da(s, "document.querySelector('#home-recent h2')", 15)
        s.b.warten(0.8)
        assert s.js("document.getElementById('home-bilder').innerHTML") == ""
        s.oeffnen("/stroemipedia?bilder=ohne-beschreibung", warten=0.3)
        assert da(s, "document.querySelector('.bilder-inhalt .leerzustand')", 15)
        assert s.js("[document.querySelector('.bilder-zahl').textContent, document.querySelector('.leerzustand strong').textContent,"
                    " !!document.querySelector('.leerzustand a[data-uebersicht]'), !!document.querySelector('.bilderliste')]") == [
            "Kein Bild ohne Beschreibung", "Alle Bilder sind beschrieben", True, False]
        fehlerfrei(s, "A17 Mitglied")
    finally:
        s.schliessen()
    # Lesemodus: die Adresse zeigt die Übersicht der freigegebenen Seiten – keine Liste, keine Anfrage an die interne Schnittstelle.
    s = u.seite("pruefer", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/stroemipedia?bilder=ohne-beschreibung", warten=0.8)
        assert da(s, "document.querySelector('.wiki-shell.lesemodus #wiki-content > *')", 15)
        assert not s.js("!!document.querySelector('.bilderliste, .bilder-inhalt, #home-bilder')")
        s.sammeln()
        assert not [a for a in s.anfragen if "bilder-ohne-beschreibung" in a[0] and "/api/" in a[0]], s.anfragen
        assert not s.fehler, s.fehler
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
        a17_liste(u)
        print("A17 Liste bestanden.")
        a17_einfuegen(u)
        print("A17 Bildbeschreibung im Editor bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_regeln()
    test_schnittstelle()
    t0 = time.time()
    test_browser()
    print(json.dumps({"ok": True, "browser_s": round(time.time() - t0)}))
