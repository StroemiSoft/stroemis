"""Suchausschnitte der Strömipedia ohne Markdown-Rohtext (Maßnahmenplan Phase 5a, Paket F5; Befund F5 der Critique vom
04.12.2026, Richtung „Suchausschnitte als Klartext“ vom Nutzer am 04.12.2026 bestätigt):
python tests/test_plan_p5a_suche.py  oder  pytest tests/test_plan_p5a_suche.py

  1. Klartext (api_wiki.klartext): jede Schreibweise, die markdown.js liest und der Editor schreibt – Titelzeile,
     Überschriften, Auszeichnungen, Code, Farbe und Status, Bilder (ganz weg, Unterschrift bleibt; Alt-Text nur auf
     Wunsch), Links, Tabellen samt verbundener Zellen, alle „:::“-Marken, Zitate, Listen, Kästchen, Trennlinien,
     Codeblöcke, Escapes, HTML, Kommentare, Entitäten, Verweisziele.
  2. Ausschnitt (_ausschnitt): um die Fundstelle im Klartext, Länge wie bisher (60 davor, 140 ab ihr, ohne Fundstelle 160),
     an Wortgrenzen; Wort nur im Alt-Text → Ausschnitt mit Alt-Text; nur im Titel oder in einer Adresse → Anfang.
  3. Schnittstelle: /api/wiki/search und /api/public/search liefern Ausschnitte ohne ![, ](, **, #, |, :::; Treffer,
     Reihenfolge und Zahlen wie vorher; die Übung (uebung/wiki.js) nimmt ebenfalls den Klartext.
  4. Browser (Chromium, echte App im Faden): Trefferseite und Vorschläge bei 1280 (Maus) und 360 px (Touch), dazu der
     Lesemodus – Ausschnitt als Klartext, Suchwort markiert, keine Konsolenfehler, kein waagerechter Bildlauf. Ohne
     Chromium übersprungen.
Alle Inhalte sind Platzhalter."""
import json
import os
import sys
import tempfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from test_rechte_redakteur import anmelden, konto, make_app  # noqa: E402

ROH = ("![", "](", "**", "#", "|", ":::", "<", ">", "{{", "==", "++")

# Ein Seiteninhalt mit allem, was der Editor schreibt – nur Platzhalter.
ALLES = """# Platzhalter Titel

Absatz mit **fett**, __auch fett__, *kursiv*, _auch kursiv_, ~~gestrichen~~, ++unterstrichen++, ==hervorgehoben==, \
10^3^, H~2~O, `co*de*` und {{rot:Farbtext}} {status:offen}, snake_case_name bleibt.

## Überschrift zwei ##

![Bild Alt](/media/wiki/abc.jpg#w=60%)
![Alt mit Titel](/media/wiki/def.jpg "Bildunterschrift")
[Linktext](/stroemipedia/platzhalter-seite) und <https://example.org/pfad> und [![Bild im Link](/media/wiki/x.jpg)](/stroemipedia/y)

| Kopf A | Kopf B |
| --- | :---: |
| Zelle 1 | @cols=2:Zelle 2 |
| a \\| b | `x \\| y` |

:::info 🧗 farbe:mint
Callout-Text
:::

:::accordion #### **Klapptitel**
Klapptext
:::

:::columns
Spalte eins
|||
Spalte zwei
:::

:::toc
:::

:::warning Einzeiler :::

> Zitat
> - [x] Zitatpunkt
> [!NOTE]

- Punkt
1. Nummer
* [ ] Kästchen

---

```python
**bleibt** im Code
```

Text mit \\*Sternchen\\* und 5 \\# Raute
<details><summary>Zusammenfassung</summary>Inhalt</details>
<!-- Kommentar -->
&nbsp;
Zeile mit Umbruch\\
weiter &amp; Ende
[verweis]: https://example.org
| :::warning Zellen-Callout ::: |
Unterstrichen
===
"""

ALLES_KLAR = (
    "Absatz mit fett, auch fett, kursiv, auch kursiv, gestrichen, unterstrichen, hervorgehoben, 103, H2O, co*de* und "
    "Farbtext offen, snake_case_name bleibt. Überschrift zwei Bildunterschrift Linktext und https://example.org/pfad und "
    "Kopf A · Kopf B · Zelle 1 · Zelle 2 · a | b · x | y Callout-Text Klapptitel Klapptext Spalte eins Spalte zwei Einzeiler Zitat "
    "Zitatpunkt Punkt Nummer Kästchen **bleibt** im Code Text mit *Sternchen* und 5 # Raute Zusammenfassung Inhalt "
    "Zeile mit Umbruch weiter & Ende Zellen-Callout Unterstrichen")


# --- 1. Klartext -----------------------------------------------------------------------------------------------------

def test_klartext():
    from app.api_wiki import klartext
    assert klartext(ALLES) == ALLES_KLAR, klartext(ALLES)
    # Mit Alt-Text: an der Stelle der Bilder steht ihr Alt-Text (die Unterschrift bleibt dahinter).
    mit = klartext(ALLES, bildtext=True)
    assert "Überschrift zwei Bild Alt Alt mit Titel Bildunterschrift Linktext" in mit and "Bild im Link Kopf A ·" in mit, mit
    # Einzelfälle
    faelle = {
        "": "",
        None: "",
        "# Nur der Titel": "",
        "Text davor\n# Zweite Zeile ist kein Titel": "Text davor Zweite Zeile ist kein Titel",
        "\n\n# Titel nach Leerzeilen\nText": "Text",
        "## Erste Zeile Ebene zwei\nText": "Erste Zeile Ebene zwei Text",
        "#Kein Titel ohne Leerzeichen": "#Kein Titel ohne Leerzeichen",
        "Satz\n\n### Abschnitt ###\n\nweiter": "Satz Abschnitt weiter",
        "![](/media/wiki/a.mp4)Film ohne Text": "Film ohne Text",
        "![Alt](</media/wiki/mit leer.jpg>) danach": "danach",
        "[Klammer](/media/wiki/datei(1).pdf) danach": "Klammer danach",
        "[Referenz][ziel] danach\n\n[ziel]: /stroemipedia/x": "Referenz danach",
        "> Zitat eins\n>> Zitat zwei": "Zitat eins Zitat zwei",
        "+ Plus\n2) Klammer\n- [X] Groß": "Plus Klammer Groß",
        "***\n___\n- - -\nText": "Text",
        "~~~\n:::info im Code\n~~~\nText": ":::info im Code Text",
        "````\n```\nverschachtelt\n```\n````": "``` verschachtelt ```",
        "```\nnicht geschlossen **x**": "nicht geschlossen **x**",
        "`` a`b ``": "a`b",
        "Text <b>fett</b> und <span class='x'>Spanne</span>": "Text fett und Spanne",
        "a<br>b": "a b",
        "5 < 6 und 7 > 3": "5 < 6 und 7 > 3",
        "&lt;b&gt; bleibt Text": "<b> bleibt Text",
        "{{blau:blau}} {{lila:bleibt}} {status:in Prüfung}": "blau {{lila:bleibt}} in Prüfung",
        ":::align center\nMittig\n:::": "Mittig",
        ":::unterseiten\n:::\n:::seitenumbruch\n:::\nnach": "nach",
        ":::accordion\nOhne Titel\n:::": "Ohne Titel",
        "   :::note eingerückt\n   Notiz\n   :::": "Notiz",
        ":::\nnur Schluss": "nur Schluss",
        "| A |\n| --- |\n| B |": "A · B",
        "| A | | C |\n|---|---|---|\n| D | E | |\n\n| F |": "A · C · D · E F",
        "Spalte | ohne Rand": "Spalte | ohne Rand",
        "Zeile eins  \nZeile zwei": "Zeile eins Zeile zwei",
        "Leer\u00a0zeichen\t und\r\n Zeilen": "Leer zeichen und Zeilen",
        "Text \ue0000\ue001 mit Steuerzeichen": "Text 0 mit Steuerzeichen",
        "2 * 3 * 4": "2 * 3 * 4",
        "a_b_c und _kursiv_.": "a_b_c und kursiv.",
        "**fett *mit kursiv* darin**": "fett mit kursiv darin",
    }
    for roh, klar in faelle.items():
        assert klartext(roh) == klar, (roh, klartext(roh), klar)
    # Zeilen voller öffnender Zeichen ohne Gegenstück kosten nicht quadratisch (je rund 100 000 Zeichen; auf dem
    # Entwicklungsrechner unter einer Sekunde, die Grenze lässt einem langsamen Testrechner Luft).
    import time
    for probe in ("**a ", "__a ", "~~a ", "[", "![", "<!--", "`a", "{{rot:", "|a|\n", ":::info a "):
        t = time.monotonic()
        klartext(probe * (100_000 // len(probe)))
        assert time.monotonic() - t < 5, (probe, time.monotonic() - t)
    print("Klartext bestanden.")


def test_klartext_anleitungen():
    """Echte Anleitungsartikel (ZIP-Lieferungen unter planung/wiki-module, nur wenn vorhanden – auf dem
    Entwicklungsrechner): außerhalb von Code bleibt keine Bild-, Link-, Callout- oder Tabellenschreibweise stehen."""
    import glob
    import re
    import zipfile
    from app.api_wiki import klartext
    zips = glob.glob("/home/harness/planung/wiki-module/lieferung-*/*.zip")
    if not zips:
        print("übersprungen – keine Anleitungs-ZIPs")
        return
    code_re = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)")
    gezaehlt = 0
    for pfad in zips:
        with zipfile.ZipFile(pfad) as z:
            for name in z.namelist():
                if not name.endswith(".md"):
                    continue
                roh = z.read(name).decode("utf-8")
                # Was in Code steht, ist auch im Artikel so zu lesen – nur der übrige Text zählt: Codeblöcke fallen vorher
                # weg, der Inhalt von Code im Fließtext nachher aus dem Klartext.
                # Ein Strich bleibt nur, wo er auch im Artikel steht: geschützt („\\|“) oder im Fließtext außerhalb einer Tabelle.
                zeilen, zaun, code, striche = [], False, set(), 0
                for zeile in roh.split("\n"):
                    if re.match(r"^[ \t]{0,3}(`{3,}|~{3,})", zeile):
                        zaun = not zaun
                        zeilen.append("")
                        continue
                    zeilen.append("" if zaun else zeile)
                    if not zaun:
                        code.update(m.group(2).strip().replace("\\|", "|") for m in code_re.finditer(zeile))
                        rest = code_re.sub(" ", zeile)
                        striche += rest.count("\\|") if rest.lstrip().startswith("|") else rest.count("|")
                text = klartext("\n".join(zeilen))
                for c in sorted(code, key=len, reverse=True):
                    text = text.replace(c, " ")
                assert text.count("|") <= striche, (pfad, name, text.count("|"), striche)
                for muster in ("![", "](", "**", ":::", "## ", "{{", "{status:"):
                    assert muster not in text, (pfad, name, muster, text[max(0, text.find(muster) - 60):text.find(muster) + 60])
                gezaehlt += 1
    assert gezaehlt > 20, gezaehlt
    print(f"Anleitungen bestanden ({gezaehlt} Seiten).")


# --- 2. Ausschnitt ---------------------------------------------------------------------------------------------------

def test_ausschnitt():
    from app.api_wiki import AUSSCHNITT_AB, AUSSCHNITT_ANFANG, AUSSCHNITT_VOR, _ausschnitt
    assert (AUSSCHNITT_VOR, AUSSCHNITT_AB, AUSSCHNITT_ANFANG) == (60, 140, 160)
    inhalt = ("# Platzhalter Titel\n\n![ALTWORT Bild](/media/wiki/adresswort.jpg)\n\n_Unterschrift_ Erster Satz. "
              + "wort " * 60 + "**ZIELWORT** " + "wort " * 60)
    s = _ausschnitt(inhalt, ["zielwort"])
    assert "ZIELWORT" in s and not any(r in s for r in ROH), s
    # Wortgrenzen: kein angeschnittenes Wort am Anfang oder Ende, Länge wie bisher (höchstens 60 + 140 + zwei „…“).
    assert s.startswith("…wort ") and s.endswith(" wort…") and len(s) <= AUSSCHNITT_VOR + AUSSCHNITT_AB + 2, s
    assert s.index("ZIELWORT") >= AUSSCHNITT_VOR - 20 - 1, s
    # Nur im Alt-Text: der Alt-Text zählt mit, damit zu sehen ist, warum die Seite trifft.
    s = _ausschnitt(inhalt, ["altwort"])
    assert s.startswith("ALTWORT Bild Unterschrift Erster Satz.") and s.endswith("…"), s
    # Nur in der Adresse eines Bildes oder im Titel: der Anfang des Texts, ohne Fundstelle.
    for begriff in ("adresswort", "titel"):
        s = _ausschnitt(inhalt, [begriff])
        assert s.startswith("Unterschrift Erster Satz. wort") and begriff not in s.lower(), (begriff, s)
        assert s.endswith("wort…") and len(s) <= AUSSCHNITT_ANFANG + 1, s
    # Kurzer Text: ganz, ohne „…“; mehrere Begriffe: der erste im Text.
    assert _ausschnitt("# T\n\nKurz **und** knapp.", ["knapp"]) == "Kurz und knapp."
    assert _ausschnitt("# T\n\nEins zwei drei.", ["drei", "zwei"]) == "Eins zwei drei."
    # Ein langes Wort ohne Leerzeichen wird hart geschnitten (der Spielraum findet keine Grenze).
    s = _ausschnitt("x" * 400, ["zz"])
    assert s == "x" * 160 + "…", s
    # Gelesen werden höchstens AUSSCHNITT_LESEN Zeichen: Steht das Wort erst dahinter, kommt der Anfang.
    from app.api_wiki import AUSSCHNITT_LESEN
    assert _ausschnitt("Anfang " + "wort " * (AUSSCHNITT_LESEN // 5) + "SPAETWORT", ["spaetwort"]).startswith("Anfang wort")
    assert "SPAETWORT" in _ausschnitt("Anfang " + "wort " * 100 + "SPAETWORT", ["spaetwort"])
    print("Ausschnitt bestanden.")


# --- 3. Schnittstelle ------------------------------------------------------------------------------------------------

INHALT = """# Platzhalter Trefferseite

![ALTWORT Platzhalterbild](/media/wiki/adresswort.jpg)

_Platzhalter Unterschrift_ mit **SUCHWORT** im Fließtext.

| Spalte A | Spalte B |
| --- | --- |
| **SUCHWORT** in der Tabelle | [Platzhalter Link](/stroemipedia/platzhalter) |

:::info 💡 farbe:mint
Callout mit SUCHWORT
:::
"""


def _seite(c, titel, inhalt, eltern=None):
    r = c.post("/api/wiki/pages", json={"title": titel, "content": inhalt, "parent_id": eltern})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["page"]


def _ok(r):
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def _sauber(snippet):
    return not any(r in snippet for r in ROH)


def test_schnittstelle():
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = anmelden(app, "admin@example.org", "geheim123")
        leser, _ = konto(app, adm, "leser@example.org", "Platzhalter Leser", {"material": 1})
        seite = _seite(adm, "Platzhalter Trefferseite", INHALT)
        reihe = [_seite(adm, f"Platzhalter Reihe {i:02d}", f"# Platzhalter Reihe {i:02d}\n\n![Bild](/media/wiki/b{i}.jpg) "
                              f"**SUCHWORT** in [Zeile](/stroemipedia/x) {i}.") for i in range(35)]
        _ok(adm.put(f"/api/wiki/pages/{seite['id']}/share", json={"is_public": True, "public_children": False}))
        for p in reihe[:3]:
            _ok(adm.put(f"/api/wiki/pages/{p['id']}/share", json={"is_public": True, "public_children": False}))

        for adresse in ("/api/wiki/search?q=SUCHWORT", "/api/wiki/search?q=SUCHWORT&alle=1"):
            d = _ok(adm.get(adresse))
            assert d["gesamt"] == 36 and d["terms"] == ["SUCHWORT"], d["gesamt"]
            assert len(d["results"]) == (36 if "alle" in adresse else 30)
            assert all(r["snippet"] and _sauber(r["snippet"]) and "SUCHWORT" in r["snippet"] for r in d["results"]), d
            # Felder wie bisher: Ausschnitt und Begriffe an jedem Treffer.
            assert all(set(r) == {"id", "title", "slug", "snippet", "terms"} for r in d["results"]), d["results"][0]
        treffer = {r["slug"]: r["snippet"] for r in _ok(adm.get("/api/wiki/search?q=SUCHWORT&alle=1"))["results"]}
        assert treffer[seite["slug"]] == ("Platzhalter Unterschrift mit SUCHWORT im Fließtext. Spalte A · Spalte B · "
                                          "SUCHWORT in der Tabelle · Platzhalter Link Callout mit SUCHWORT"), treffer[seite["slug"]]
        assert treffer[reihe[7]["slug"]] == "SUCHWORT in Zeile 7.", treffer[reihe[7]["slug"]]
        # Nur im Alt-Text, nur in der Bildadresse, nur im Titel.
        d = _ok(adm.get("/api/wiki/search?q=ALTWORT"))
        assert [r["slug"] for r in d["results"]] == [seite["slug"]]
        assert d["results"][0]["snippet"].startswith("ALTWORT Platzhalterbild Platzhalter Unterschrift"), d
        for begriff in ("adresswort", "Trefferseite"):
            d = _ok(adm.get(f"/api/wiki/search?q={begriff}"))
            assert [r["slug"] for r in d["results"]] == [seite["slug"]], (begriff, d)
            assert d["results"][0]["snippet"].startswith("Platzhalter Unterschrift mit SUCHWORT"), (begriff, d)
        # Eine Fundstelle nur im Markdown („:::info“ steht in keinem Text): Treffer wie bisher, Anfang des Klartexts.
        d = _ok(adm.get("/api/wiki/search?q=farbe:mint"))
        assert [r["slug"] for r in d["results"]] == [seite["slug"]] and _sauber(d["results"][0]["snippet"]), d

        # Lesemodus: dieselben Ausschnitte, nur über freigegebene Seiten.
        d = _ok(leser.get("/api/public/search?q=SUCHWORT&alle=1"))
        assert d["gesamt"] == 4 and all(_sauber(r["snippet"]) and "SUCHWORT" in r["snippet"] for r in d["results"]), d
        assert {r["slug"]: r["snippet"] for r in d["results"]}[seite["slug"]] == treffer[seite["slug"]]
        d = _ok(leser.get("/api/public/search?q=ALTWORT"))
        assert d["results"][0]["snippet"].startswith("ALTWORT Platzhalterbild"), d
    print("Schnittstelle bestanden.")


def test_uebung():
    """Die Übung der Einführung (uebung/wiki.js) spielt die Suche nach – auch ihr Ausschnitt nimmt den Klartext."""
    with open(os.path.join(WURZEL, "app", "static", "js", "uebung", "wiki.js"), encoding="utf-8") as fh:
        js = fh.read()
    assert "function klartext(md)" in js and "const text = klartext(p.content);" in js
    assert 'String(p.content || "").replace(/\\s+/g, " ")' not in js
    print("Übung bestanden.")


# --- 4. Browser ------------------------------------------------------------------------------------------------------

AUSZUEGE = """(() => ({
  auszuege: [...document.querySelectorAll('#wiki-content .trefferliste .treffer-auszug')].map((p) => p.textContent),
  markiert: [...document.querySelectorAll('#wiki-content .trefferliste .treffer-auszug mark')].map((m) => m.textContent),
  quer: document.documentElement.scrollWidth - innerWidth }))()"""


def _vorschlaege(s, feld, liste):
    s.js(f"document.querySelector({json.dumps(feld)}).value = ''")
    assert s.tippen(feld, "SUCHWORT") is None
    assert s.warte(f"!!document.querySelector('{liste}:not(.hidden) li.treffer-alle')", sek=10), feld
    return s.js(f"[...document.querySelectorAll('{liste} .snip')].map((d) => d.textContent)")


def _pruefen(s, rolle, breite, feld, liste, erwartet):
    from test_wiki_trefferseite import _fehler, _treffer_da
    s.oeffnen("/stroemipedia?suche=SUCHWORT", warten=0.5)
    assert _treffer_da(s, "SUCHWORT"), (rolle, breite)
    z = s.js(AUSZUEGE)
    assert len(z["auszuege"]) == erwartet and all(_sauber(a) and "SUCHWORT" in a for a in z["auszuege"]), (rolle, breite, z)
    assert z["markiert"] and set(z["markiert"]) == {"SUCHWORT"} and z["quer"] <= 0, (rolle, breite, z)
    snips = _vorschlaege(s, feld, liste)
    assert len(snips) == erwartet and all(_sauber(t) and "SUCHWORT" in t for t in snips), (rolle, breite, snips)
    assert not _fehler(s), (rolle, breite, _fehler(s))
    assert s.js("document.documentElement.scrollWidth - innerWidth") <= 0, (rolle, breite)


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        a = u.adm
        seite = _seite(a, "Platzhalter Trefferseite", INHALT)
        zweite = _seite(a, "Platzhalter Zweite", "# Platzhalter Zweite\n\n> - [x] **SUCHWORT** im Zitat mit "
                                                 "[Link](/stroemipedia/platzhalter-trefferseite)\n")
        for p in (seite, zweite):
            _ok(a.put(f"/api/wiki/pages/{p['id']}/share", json={"is_public": True, "public_children": False}))
        # Strömipedia (Mitglied) am Rechner und am Telefon, Lesemodus (Konto ohne Stufe) am Telefon.
        for rolle, breite, hoehe, touch in (("mitglied", 1280, 900, False), ("mitglied", 360, 780, True),
                                            ("materialwart", 360, 780, True)):
            s = u.seite(rolle, breite, hoehe, touch)
            try:
                feld, liste = ("#wiki-search", "#search-results") if breite >= 1024 else ("#zeilen-suche", "#zeilen-treffer")
                _pruefen(s, rolle, breite, feld, liste, 2)
            finally:
                s.schliessen()
    print("Browser bestanden.")


if __name__ == "__main__":
    test_klartext()
    test_klartext_anleitungen()
    test_ausschnitt()
    test_schnittstelle()
    test_uebung()
    test_browser()
