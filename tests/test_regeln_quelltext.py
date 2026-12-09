"""Regeln, die der Quelltext selbst ist (Grundsatz 3 des Plans „Tests der Materialablage nach Funktion umbauen“):
python tests/test_regeln_quelltext.py  oder  pytest tests/test_regeln_quelltext.py

Hier steht nur, was sich nicht als Verhalten prüfen lässt, weil es um die Abwesenheit von etwas im Code geht. Die Regeln
kommen gesammelt mit den Phasen des Umbaus dazu; jede nennt ihre Herkunft."""
import os
import re
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def test_kein_kamerabild():
    """Die Materialablage liest QR-Codes aus einem Foto (input capture) – nie ein Kamerabild in der Seite. Die App gibt
    die Kamera nicht frei (Permissions-Policy camera=(), test_mat_durchgang.py::test_seiten_je_rolle); ein getUserMedia
    im Skript liefe dort nur ins Leere."""
    # Herkunft: test_material_geraetetest4.py::test_w3_durchgang_suche_und_vorgabe (Gerätetest vom 01.11.2026, W3).
    for pfad in ("app/material/static/material.js", "app/static/js/common.js"):
        assert "getUserMedia" not in lies(pfad), pfad
    print("Kein Kamerabild bestanden.")



def test_journalfelder_in_beiden_sprachen():
    """Ein Journalfeld und eine Journalaktion tragen dieselbe Beschriftung im Server (beschriftung.FELD und .AKTION, für
    PDF und Export) und in der Oberfläche (material.js) – die Tabellen sind von Hand gepflegt."""
    # Herkunft: test_material_setprotokolle.py::test_oberflaeche_statisch (Schritt 27).
    sys.path.insert(0, WURZEL)
    from app.material.services import beschriftung
    js = lies("app/material/static/material.js")
    # Dazu die Felder der Änderungsanträge (test_material_antrag.py::test_oberflaeche_statisch und ::…_pruefung).
    for feld in ("set_protokolle", "antrag", "beantragt_von", "ablehnung", "rueckruf_nicht_mehr", "rueckruf_neu"):
        assert f'{feld}: "{beschriftung.FELD[feld]}"' in js, feld
    # Katalog: Seriennummern der Bestandteile, Produktwechsel (test_material_bestandteile.py und
    # test_material_produktwechsel.py::test_oberflaeche_statisch) – Felder und Aktionen.
    for feld in ("bestandteil_nummern", "produkt"):
        assert f'{feld}: "{beschriftung.FELD[feld]}"' in js, feld
    for aktion in ("bestandteile", "bestandteil_nummern", "produkt_geaendert"):
        assert f'{aktion}: "{beschriftung.AKTION[aktion]}"' in js, aktion
    # Produktrecherche (test_material_recherche.py::test_statisch, test_material_recherche_reiter.py::
    # test_oberflaeche_statisch) – Aktionen, Felder und die Einträge „Recherche“ und „KI-Lauf“.
    for aktion in ("recherche_gestartet", "recherche_beendet", "recherche_uebernommen", "recherche_nachgeladen"):
        assert f'{aktion}: "{beschriftung.AKTION[aktion]}"' in js, aktion
    for feld in ("domains", "bemerkung_mit", "ki_modell", "effort", "ki_lauf", "belegt", "produkte", "ausfuehrung", "felder"):
        assert f'{feld}: "{beschriftung.FELD[feld]}"' in js, feld
    for art in ("recherche", "ki_lauf"):
        assert f'{art}: "{beschriftung.ENTITAET[art]}"' in js, art
    # Lebensdauer nach Nutzung (Schritt 41) und Aussonderung (Schritt 28): Felder, Aktion und Entität
    # (test_material_lebensdauer.py::test_statisch, test_material_aussondern.py::test_oberflaeche_statisch).
    for feld in ("usage_class", "usage_start_class", "retire_by_calc", "lifetime_consumed", "empfehlung"):
        assert f'{feld}: "{beschriftung.FELD[feld]}"' in js, feld
    assert f'neu_berechnet: "{beschriftung.AKTION["neu_berechnet"]}"' in js
    assert f'usage_class: "{beschriftung.ENTITAET["usage_class"]}"' in js
    # Prüfanleitung aus der Strömipedia (entfernt am 04.11.2026): alte Journal-Einträge „wiki“ bleiben lesbar
    # (test_material_wiki.py::test_routen_und_formular).
    assert f'wiki: "{beschriftung.AKTION["wiki"]}",' in js
    # Aufräumen (Schritt 37): Die Spalten mat_katalog und set_teile sind weg, ihre alten Journal-Einträge bleiben lesbar
    # (test_material_aufraeumen.py::test_statisch; die Werte prüft test_mat_pflege.py::test_schritt_37_reste).
    for feld in ("mat_katalog", "set_teile"):
        assert f'{feld}: "{beschriftung.FELD[feld]}"' in js, feld
    print("Journalfelder in beiden Sprachen bestanden.")


def test_kein_ghost_knopf():
    """Die Materialablage kennt keine „ghost“-Knöpfe (nur Text, ohne Fläche): Nebenaktionen sind grau (secondary)."""
    # Herkunft: test_material_antrag.py::test_oberflaeche_statisch, test_material_antrag_zustaendig.py::
    # test_oberflaeche_statisch (Wunsch vom 24.10.2026).
    assert "btn ghost" not in lies("app/material/static/material.js")
    print("Kein ghost-Knopf bestanden.")


def test_wortlaut_ohne_rueckfall():
    """Einmal berichtigte Wörter kommen nicht zurück."""
    # Herkunft: test_material_setprotokolle.py::test_oberflaeche_statisch (Nachbesserung 25.10.2026: „einzelner Stücke“).
    js = lies("app/material/static/material.js")
    assert "einzelner Stücke" in js and "einzelner Stück " not in js
    print("Wortlaut ohne Rückfall bestanden.")


def test_doku_nennt_bedienelemente():
    """README und CHANGELOG nennen die Bedienelemente, die eine Funktion sichtbar machen – die Doku ist hier selbst die
    Regel."""
    # Herkunft: test_material_systemnummer.py::test_oberflaeche_statisch (Wunsch vom 08.11.2026).
    for pfad in ("README.md", "CHANGELOG-Material.md"):
        assert "Durch Systemnummer ersetzen" in lies(pfad), pfad
    print("Doku nennt die Bedienelemente bestanden.")



# Set-Rückbau (Plan „Tests nach Funktion“, katalog Teil A): die Set-Funktion ist ausgebaut, nur Lesetexte bleiben.
ERLAUBT = {"app/material/models.py", "app/material/services/beschriftung.py", "app/material/services/bestand_leeren.py",
           "tests/mat_welt.py", "tests/test_mat_katalog.py", "tests/test_regeln_quelltext.py"}
SET_BEGRIFFE = re.compile(r"parent_item_id|lock_cause|set_lock_origin|set_pruefen|\bis_set\b|set_lauf_id|mat_item_set_slot|"
                          r"mat_set_lauf|mat_set_protokoll_zeile|\b(?:sets|setlauf|setaustausch|setkopie)\.")


def test_kein_set_rest():
    """Kein Bezug mehr auf die Set-Strukturen in app/ und scripts/ (außer ERLAUBT; Docstrings und Kommentare zählen mit –
    nur Hinweise auf „is_set“ als übergangener Schlüssel sind erlaubt) und keiner auf die Set-Module in tests/; keine
    Set-Module; material.js ohne die Wege der Set-Funktion."""
    # Herkunft: test_material_set_rueckbau.py::test_kein_set_rest (Set-Rückbau). Die Migration und den Altbestand prüft
    # test_mat_katalog.py (test_set_rueckbau_*).
    for name in ("sets", "setlauf", "setaustausch", "setkopie"):
        assert not os.path.exists(os.path.join(WURZEL, "app", "material", "services", f"{name}.py")), name
    assert not os.path.exists(os.path.join(WURZEL, "app", "material", "routes_sets.py"))
    funde = []
    for wurzel in ("app", "scripts"):
        for ordner, _, dateien in os.walk(os.path.join(WURZEL, wurzel)):
            for datei in dateien:
                if not datei.endswith((".py", ".html")):
                    continue
                pfad = os.path.relpath(os.path.join(ordner, datei), WURZEL)
                if pfad in ERLAUBT:
                    continue
                for n, zeile in enumerate(lies(pfad).splitlines(), start=1):
                    if SET_BEGRIFFE.search(zeile.replace("„is_set“", "")):
                        funde.append(f"{pfad}:{n}: {zeile.strip()[:100]}")
    # Tests prüfen die Abwesenheit der Schlüssel („"is_set" not in …“) – dort zählen nur Bezüge auf die Set-Module.
    for ordner, _, dateien in os.walk(os.path.join(WURZEL, "tests")):
        for datei in dateien:
            pfad = os.path.relpath(os.path.join(ordner, datei), WURZEL)
            if datei.endswith(".py") and pfad not in ERLAUBT:
                for n, zeile in enumerate(lies(pfad).splitlines(), start=1):
                    if re.search(r"\b(?:sets|setlauf|setaustausch|setkopie)\.|test_material_sets", zeile):
                        funde.append(f"{pfad}:{n}: {zeile.strip()[:100]}")
    assert not funde, "\n".join(funde)
    # Die Lesetexte des Journals (FELD, AKTION, SET_WERTE) behalten die Wörter der Set-Funktion für den Altbestand.
    js = re.sub(r"\n  const (?:FELD|AKTION|SET_WERTE) = \{.*?\n  \};", "", lies("app/material/static/material.js"), flags=re.S)
    for wort in ("Set anlegen", "Set prüfen", "set_lauf", "teil_von", "is_set", "Set-Ordner", "stueckliste-uebertragen",
                 "/set-lauf", "teil-entnehmen", "aufloesen"):
        assert wort not in js, wort
    sys.path.insert(0, WURZEL)
    from app.material.models import ORDNERARTEN
    assert ORDNERARTEN["set"] == "Set"
    print("Kein Set-Rest bestanden.")


def test_anleitung_themen_in_beiden_sprachen():
    """Die Oberfläche fragt nur nach Themen der Tabelle anleitung.THEMEN (Python), und jedes Thema hat dort eine Stelle
    (keine toten Einträge) – die Tabelle und die Aufrufe in material.js und freigaben.js sind von Hand gepflegt. Einige
    Themen nennt nur der Server (Ordner, Systemordner, Übersicht, „Echtheit prüfen“)."""
    # Herkunft: test_material_anleitung.py::test_hinweis_und_links_in_der_oberflaeche (Wunsch vom 28.10.2026). Was die
    # Links tun, prüft test_mat_dokumente.py (Auflösung) und test_mat_antrag_browser.py (Abschnitt „Anleitung“).
    sys.path.insert(0, WURZEL)
    from app.material.services.anleitung import THEMEN
    js = lies("app/material/static/material.js")
    benutzt = set(re.findall(r'(?:mehrDazu|anleitungKopf|anleitungUrl)\("([a-z_]+)"\)', js))
    benutzt |= set(re.findall(r'mehrDazu\("([a-z_]+)"\)', lies("app/material/static/freigaben.js")))
    benutzt |= {"ordner_system", "ordner", "uebersicht", "echtheit"}
    assert benutzt <= set(THEMEN), benutzt - set(THEMEN)
    assert set(THEMEN) <= benutzt, set(THEMEN) - benutzt
    print("Themen der Anleitung in beiden Sprachen bestanden.")


def test_kein_rest_der_pruefanleitung():
    """Die Prüfanleitung aus der Strömipedia am Prüfformular ist entfernt (Wunsch vom 04.11.2026): kein Dienst, keine
    Route, keine Namen, Klassen und Texte der Funktion in Oberfläche, Übung und Einführung; das Thema „pruefanleitung“
    ist weg. Ebenso der blaue Hinweiskasten der Anleitung auf der Übersicht (seit dem 02.11.2026 ein „i“ an der
    Überschrift)."""
    # Herkunft: test_material_wiki.py::test_quelltext_ohne_funktion; Hinweiskasten: test_material_anleitung.py::
    # test_hinweis_und_links_in_der_oberflaeche. Routen 404, kein Feld, keine Spalte: test_mat_dokumente.py (Abschnitt 10).
    for pfad in ("app/material/services/wikiverweis.py", "app/material/routes_wiki.py"):
        assert not os.path.exists(os.path.join(WURZEL, pfad)), pfad
    js, css, app_css = (lies("app/material/static/material.js"), lies("app/material/static/material.css"),
                        lies("app/static/css/app.css"))
    for wort in ("wikiZeile", "wikiWahl", "wiki-waehlen", "fp-wiki", "/wiki/seiten", "/wiki`", "wiki_aendern",
                 "f.wiki", "anleitungBauen", "anleitungLaden", "anleitungEinsetzen", "abschnittPruefung",
                 "ANLEITUNG_REINIGUNG", "markdownBereit", "pr.anleitung", "mat-anleitung\"", ".mat-anleitung",
                 "mat-wikizeile", "mat-wikiwahl", "Prüfanleitung aus der Strömipedia", "Prüfanleitung in der Strömipedia",
                 "Prüfanleitung verknüpft", 'mehrDazu("pruefanleitung")', "anleitungHinweis", "mat-anleitung-hinweis"):
        assert wort not in js, wort
    for wort in ("mat-wikizeile", "mat-wikiwahl", ".mat-anleitung {", ".mat-anleitung >", ".mat-anleitung-"):
        assert wort not in css and wort not in app_css, wort
    # Übung: keine Felder der Funktion in den Antworten, keine Schritte dazu.
    uebung = lies("app/static/js/uebung/material.js")
    assert "wiki_aendern" not in uebung and "anleitung: null" not in uebung and "wiki: null" not in uebung
    assert "Prüfanleitung" not in uebung and "Prüfanleitung" not in lies("app/einfuehrung.py")
    assert '"pruefanleitung"' not in lies("app/material/services/anleitung.py")
    for pfad in ("app/anleitung.py", "app/material/services/katalog.py", "app/material/services/pruefung.py",
                 "app/material/routes.py"):
        assert "wikiverweis import" not in lies(pfad) and "import wikiverweis" not in lies(pfad), pfad
    print("Kein Rest der Prüfanleitung bestanden.")


def test_kein_rest_von_schritt_37():
    """Aufräumen (Schritt 37, Wunsch vom 04.11.2026): Die Klassen komm-kopf/erg-kopf im Prüfungen-Modul, „Teile laut
    Meldung“ der Produktmeldungen in material.js und wiki_page_id in der Übung sind weg. Dass die Schnittstelle die
    Felder und Wege nicht mehr kennt (Produkt, Meldung, …/abschliessen, /api/wiki/watches), prüft
    test_mat_pflege.py::test_schritt_37_schnittstelle."""
    # Herkunft: test_material_aufraeumen.py::test_statisch.
    for pfad in ("app/static/css/pruefungen.css", "app/static/js/pruefungen.js"):
        assert "komm-kopf" not in lies(pfad) and "erg-kopf" not in lies(pfad), pfad
    js = lies("app/material/static/material.js")
    assert "Teile laut Meldung" not in js and "m.set_teile" not in js
    assert "wiki_page_id" not in lies("app/static/js/uebung/material.js")
    print("Kein Rest von Schritt 37 bestanden.")


def test_css_klammern():
    """Die Stylesheets lassen sich parsen: Jede geöffnete Klammer wird geschlossen (Kommentare und Zeichenketten
    ausgenommen). Beim Zusammenführen der Geräte-Pakete gingen zwei „}“ verloren – die Regeln dahinter hingen dann in
    fremden Media-Abfragen und griffen fast nirgends, ohne dass ein Test es merkte."""
    # Herkunft: test_material_l5.py::test_css_klammern.
    for rel in ("app/static/css/app.css", "app/static/css/pruefungen.css", "app/material/static/material.css"):
        text = lies(rel)
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        text = re.sub(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', '""', text)
        tiefe = 0
        for nr, zeile in enumerate(text.split("\n"), 1):
            for z in zeile:
                tiefe += (z == "{") - (z == "}")
                assert tiefe >= 0, f"{rel}: überzählige }} (Zeile {nr} ohne Kommentare)"
        assert tiefe == 0, f"{rel}: {tiefe} Block/Blöcke nicht geschlossen"
    print("CSS-Klammern bestanden.")


def test_knopftexte_ohne_auslassung():
    """Nachtrag 4: kein nachgestelltes „…“ in Knopf- und Menütexten aller Module (reine „…“-Knöpfe, Platzhalter,
    Ladeanzeigen und gekürzte Werte ausgenommen). Nachtrag 3: Katalog-Export ohne „von dev in die Produktion“. Nachtrag 5:
    „Änderung beantragen“ und „Bestandteile bearbeiten“ neben der Überschrift."""
    # Herkunft: test_material_dg_archiv.py::test_knopftexte_ohne_auslassung (Nachträge 3–5).
    dateien = []
    for wurzel in ("app/static/js", "app/material/static", "app/templates", "app/material/templates"):
        for ordner, _, namen in os.walk(os.path.join(WURZEL, wurzel)):
            dateien += [os.path.join(ordner, n) for n in namen if n.endswith((".js", ".html")) and "vendor" not in ordner]
    funde = []
    muster = re.compile(r"[^\s>…⋯] ?(…|\.\.\.)\s*(</(button|strong|summary|a)>|<input)")
    for d in dateien:
        with open(d, encoding="utf-8") as fh:
            for nr, zeile in enumerate(fh, 1):
                for m in muster.finditer(zeile):
                    if not re.search(r"(Wird|wird|Lade|Hochladen|Prüfen, ob)[^<>]*$", zeile[:m.start() + 1]):
                        funde.append(f"{os.path.relpath(d, WURZEL)}:{nr}: {zeile.strip()[:120]}")
    assert not funde, "\n".join(funde)
    js = lies("app/material/static/material.js")
    for alt in ("Mangel melden …", "Zuordnen …", "Änderung beantragen …", "Verschieben nach …</button>", "Zuordnen an …</button>",
                "Prüfdurchgang anlegen …", "Löschen …</strong>", "Übernehmen …</button>"):
        assert alt not in js, alt
    assert '<label class="btn secondary mat-bildwahl-knopf">${esc(wort)} wählen<input' in js
    assert '{ text: "Reset-Mail senden", attrs: \'data-act="reset"\' }' in lies("app/static/js/admin.js")   # S.menue (A3)
    assert ">Seiten aus ZIP importieren</button>" in lies("app/static/js/wiki.js")
    assert "von dev in die Produktion" not in js and "Zum Sichern oder für eine andere Installation" in js
    assert ("<div class=\"abschnittskopf\"><h2>Bestandteile${infoKnopf(\"Bestandteile\", BESTANDTEILE_INFO + mehrDazu(\"bestandteile\"))}</h2>${k ? '<button class=\"btn secondary small\" "
            "data-act=\"stueckliste\">") in js
    assert ".section .abschnittskopf:has(> :not(h2, h3)) { border-bottom: 1px solid var(--linie);" in lies("app/static/css/app.css")
    print("Knopftexte ohne „…“ bestanden.")


# Zeilenbreite (bis Dezember 2026 test_material_textbreite.py, dort die Geschichte der Regeln).
TEXTKLASSEN = re.compile(r"\.(notice|help|muted|mat-text)\b|p\.small\b|\.mat-bericht-fuss\b")
REGEL_TEXT = ":where(#mat-inhalt, #mat-side) :is(.help, p.small, p.muted, .mat-bericht-fuss):not(.notice, .notice *) { max-width: var(--zeilenbreite); }"
REGEL_KASTEN = ".notice:not(dialog *) { padding-right: var(--kasten-rand, 12px); }"
KASTEN = re.compile(r"\.(notice|mat-anleitung-hinweis)\b")
# Alle Stylesheets, die auf Seiten mit Hinweiskästen geladen werden (app.css zuerst, dann die der Module).
BLAETTER = ("app/static/css/app.css", "app/static/css/pruefungen.css", "app/material/static/material.css",
            "app/material/static/freigaben.css", "app/material/static/global.css")


def _regeln(css):
    """(Selektor, Block) je Regel – auch in @media/@container (eine Ebene tief genügt hier)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return re.findall(r"([^{}]+)\{([^{}]*)\}", css)


def _oben(text, zeichen):
    """text an zeichen zerlegen, aber nicht innerhalb von Klammern (:is(a, b), :not(x y))."""
    teile, tiefe, puffer = [], 0, ""
    for c in text:
        tiefe += (c == "(") - (c == ")")
        if tiefe == 0 and c in zeichen:
            teile.append(puffer)
            puffer = ""
        else:
            puffer += c
    return [t for t in teile + [puffer] if t.strip()]


def _trifft_kasten(selektor):
    """Wählt der Selektor (ein Teil der Liste) den Kasten SELBST – nicht ein Element darin? Maßgeblich ist der letzte
    Teil nach dem letzten Kombinator; was in :not(…) steht, schließt aus und zählt nicht."""
    letzter = _oben(selektor.strip(), " >+~")[-1]
    return bool(KASTEN.search(re.sub(r":not\((?:[^()]|\([^()]*\))*\)", "", letzter)))


def test_eine_zeilenbreite_fuer_hilfetexte():
    """Hilfe- und Erklärtexte ohne Kasten haben genau EINE Höchstbreite (--zeilenbreite, etwa 70 Zeichen); keine andere
    Regel setzt eine eigene (gemessen: test_mat_oberflaeche_browser.py::jahresbericht_textbreite)."""
    # Herkunft: test_material_textbreite.py::test_texte_hoechstens_70_zeichen.
    for datei in ("app/material/static/material.css", "app/material/static/global.css"):
        css = lies(datei)
        for selektor, block in _regeln(css):
            if TEXTKLASSEN.search(selektor) and re.search(r"(^|;|\s)max-width\s*:", block):
                regel = f"{selektor.strip()} {{ {block.strip()} }}"
                assert regel == REGEL_TEXT, f"{datei}: {regel}"
        assert "--mat-kastenmass" not in css
    mat_css = lies("app/material/static/material.css")
    assert mat_css.count(REGEL_TEXT) == 1
    # Weitere Sätze der Materialablage mit derselben Breite; keine Regel dort setzt noch 100ch.
    assert ".mat-knopfgrund { margin: 0 0 6px; font-size: var(--fs-klein); color: var(--anthrazit); max-width: var(--zeilenbreite); }" in mat_css
    assert ".mat-recherche-zeile > span { max-width: var(--zeilenbreite); }" in mat_css
    assert ".mat-journal > li { max-width: 90ch; }" in mat_css
    assert not re.search(r"max-width:\s*100ch", re.sub(r"/\*.*?\*/", "", mat_css, flags=re.S))
    app_css = lies("app/static/css/app.css")
    assert ".leitstelle-hilfe .accordion-body, #bereich-nutzer > p.help, #bereich-einstellungen > p.help { max-width: var(--zeilenbreite); }" in app_css
    # Riegenkarten: die Hilfetexte (auch div.help) und Beschreibungen – der Hinweiskasten nicht (F15).
    assert '.pruef .help:not(.notice, .notice *), .pruef .beschreibung-kopf .md, .leistung-karte .md-vorschau, .pruef-dlg details.beschreibung .md,\n#dlg .pl-fest > * { max-width: var(--zeilenbreite); }' in lies("app/static/css/pruefungen.css")
    # Der Wiki-Fließtext behält seine Lesebreite.
    assert "--lesebreite: 690px;" in app_css and "max-width: calc(var(--lesebreite) + 2 * var(--lesepad));" in app_css
    print("Texte höchstens 70 Zeichen bestanden.")


def test_kaesten_und_ihr_text_ganze_breite():
    """Ein Kasten hat keine Höchstbreite (und keine feste Breite), sein Text auch nicht – über die eine Regel."""
    # Herkunft: test_material_textbreite.py::test_kaesten_und_ihr_text_ganze_breite.
    assert "100% - 100ch" not in lies("app/static/css/app.css")
    app_css = lies("app/static/css/app.css")
    assert app_css.count(REGEL_KASTEN) == 1
    # Die Regel steht direkt hinter der Grundregel des Kastens; nur die setzt den Innenabstand als Kurzform.
    grund = ".notice { background: var(--grau-hell); border-left: 4px solid var(--gelb); padding: 10px 12px; margin: 12px 0; }"
    assert app_css.index(grund) < app_css.index(REGEL_KASTEN)
    for datei in BLAETTER:
        for selektor, block in _regeln(lies(datei)):
            regel = f"{selektor.strip()} {{ {block.strip()} }}"
            if regel in (REGEL_KASTEN, grund) or not any(_trifft_kasten(s) for s in _oben(selektor, ",")):
                continue
            eigenschaften = [e.split(":", 1)[0].strip() for e in block.split(";") if ":" in e]
            for verboten in ("max-width", "width", "max-inline-size", "inline-size"):
                assert verboten not in eigenschaften, f"{datei}: {regel}"
            # Kein späterer Innenabstand rechts – er überstimmte die Regel (die Kurzform „padding“ setzt ihn mit).
            for verboten in ("padding", "padding-right", "padding-inline", "padding-inline-end"):
                assert verboten not in eigenschaften, f"{datei}: {regel}"
    # Den Anleitungshinweis (eigener Rahmen) gibt es seit dem 02.11.2026 nicht mehr – die Anleitung steht als „i“ an der
    # Überschrift (test_module_kleinigkeiten.py).
    assert "mat-anleitung-hinweis {" not in lies("app/material/static/material.css")
    # Gegenprobe der Prüfung selbst: Diese Regeln wären Verstöße bzw. keine.
    assert _trifft_kasten(".notice.mat-anleitung-hinweis") and _trifft_kasten("#mat-inhalt p.notice")
    assert not _trifft_kasten("#mat-inhalt .notice :is(a:not(.btn), .lnk)")
    # Die Zeile zur Prüfanleitung (.mat-wikizeile) entfiel am 04.11.2026 mit der Funktion.
    assert not any("mat-wikizeile" in lies(b) for b in BLAETTER)
    assert not _trifft_kasten(":where(#mat-inhalt, #mat-side) :is(.help, p.small, p.muted, .mat-bericht-fuss):not(.notice)")
    print("Kästen über die ganze Breite bestanden.")


def test_kein_alter_wortlaut_feinschliff():
    """Alte Wortlaute fehlen, neue stehen da (Feinschliff K9, K19, K21, T12, T20, T24, E1 A, E2 B, E6 C)."""
    # Herkunft: test_material_feinschliff.py::test_texte_statisch.
    mjs, fjs, ajs = lies("app/material/static/material.js"), lies("app/material/static/freigaben.js"), \
        lies("app/static/js/admin.js")
    profil, basis, bericht = lies("app/templates/profil.html"), lies("app/material/templates/material/pdf/basis.html"), \
        lies("app/material/templates/material/pdf/bericht.html")
    weg = {
        "freigaben.js": (fjs, ["Offene Prüfungen freigeben"]),
        "admin.js": (ajs, ["Offene Prüfungen freigeben", "Qualifikation 1012"]),
        "material.js": (mjs, ["ausgesonderte bei ihrer Gliederung", "Sperren und Freigaben im Jahr",
                              "Das geht nur, solange er leer ist.", "ohne Unterordner, Artikel und Prüfdurchgänge;",
                              "generisches Prüfformular von ${DARF.katalog"]),
        "basis.html": (basis, ["Lebenslauf online"]),
        "bericht.html": (bericht, ["Sperren und Freigaben im Jahr"]),
        "profil.html": (profil, ["Qualifikation 1012"]),
    }
    for name, (text, alt) in weg.items():
        for w in alt:
            assert w not in text, (name, w)
    da = {
        "freigaben.js": (fjs, ["→ „Offene Prüfungen“ mit „Reservierung aufheben“."]),
        "admin.js": (ajs, ["→ „Offene Prüfungen“ mit „Reservierung aufheben“.", "> Prüfer (Sachkundiger)${S.info(\"Prüfer\", "]),
        "material.js": (mjs, [
            # Menüeinträge seit UI/UX vor dem Merge (A3 e) kurz – die Bedingungen nennt die Rückfrage darunter.
            'satz: "Alle Artikel hier und darunter – für Excel."',
            "Sperren und Freiprüfungen im Jahr",
            '{ text: "Löschen", satz: "Nur ein leerer Ordner.", attrs: \'data-act="loeschen"\' }',
            "endgültig löschen? Danach ist er weg. Das geht nur bei einem leeren Ordner – ohne Unterordner und Artikel, "
            "ohne Prüfdurchgänge und Set-Protokolle,",
            "„Deine PSA“ an die Personen, denen hier etwas zugeordnet ist",
            # K9: geerbtes generisches Formular in der Angabenzeile der Kategorie – seit dem Formular-Pool (Schritt 38)
            # das Standard-Prüfformular der nächsten Oberkategorie mit einem („geerbt von“).
            "pfad.slice(0, -1).reverse().find((x) => x.standard_formular)",
            'Standard-Prüfformular <a href="/materialablage/katalog/formular/${std.version_id}">',
            'data-act="kategorie" data-id="${geerbt.id}">„${esc(geerbt.name)}“</a>']),
        "basis.html": (basis, ['<div class="qr-titel">Artikel online</div>']),
        "bericht.html": (bericht, ["Sperren und Freiprüfungen im Jahr"]),
        "profil.html": (profil, ["Urkundennummer (Prüfernummer)</label>", "zusammen mit deiner Anmeldung (E-Mail-Adresse)",
                                 "auch wenn der Materialwart für den Ordner die Erinnerungsmails abgeschaltet hat"]),
    }
    for name, (text, neu) in da.items():
        for w in neu:
            assert w in text, (name, w)
    print("Texte bestanden.")


def test_kein_rest_von_kritisch():
    """Prüfung, Befunde, Jahresbericht, CSS, PDF-Vorlagen und Anleitungsthemen ohne „kritisch“."""
    # Herkunft: test_material_ohne_kritisch.py::test_oberflaeche_statisch.
    sys.path.insert(0, WURZEL)
    js = lies("app/material/static/material.js")
    css = lies("app/material/static/material.css")
    for alt in ("mat-kritisch", "mat-krit-spalte", "x.kritisch", "h.kritisch", "pr.kritisch", "mit kritischem Mangel",
                'infoKnopf("kritisch"', 'mehrDazu("kritisch")', "kritischer Mangel – nicht einsatzbereit",
                "ein kritischer schließt"):
        assert alt not in js, alt
    assert "mat-kritisch" not in css and "mat-krit-spalte" not in css
    assert "<h2>Befunde</h2>" in js and "Ein Mangel braucht ein Foto und eine Bemerkung." in js
    # Die Sperre von „einsatzbereit“ in der Oberfläche: nur noch das Lebensende (wie auf dem Server).
    assert "einsatzSperre: !!ldErreicht" in js
    protokoll = lies("app/material/templates/material/pdf/pruefprotokoll.html")
    assert "c-krit" not in protokoll and 'class="krit' not in protokoll and "p.kritisch" not in protokoll
    assert 'colspan="5"' in protokoll and 'colspan="6"' not in protokoll
    assert "kritisch" not in lies("app/material/templates/material/pdf/bericht.html")
    from app.material.services import anleitung, bericht
    assert "kritisch" not in anleitung.THEMEN and "pruefpunkte" in anleitung.THEMEN
    assert "kritischer Mangel" not in bericht.CSV_SPALTEN
    print("Oberfläche statisch bestanden.")


def test_doku_schublade_und_csv():
    """CHANGELOG und README beschreiben das Verhalten, wie es ist: Nach Zurück, Esc und „✕“ kehrt der Fokus zu „☰“
    zurück, nach Tippen daneben nicht (gemessen: test_mat_oberflaeche_browser.py::suchzeile_telefon, ::ordnerleiste);
    die Nacharbeit korrigiert man über den Knopf „Als CSV herunterladen“ (test_mat_bestand_browser.py)."""
    # Herkunft: test_material_nachtrag_sammel.py::test_changelog_fokus_und_readme_csv (Teil Doku).
    log = lies("CHANGELOG-Material.md")
    abschnitt = log[log.index("### Nachtrag: auf alle Seiten ausgeweitet"):log.index("## Letzte offene Punkte")]
    assert "Zurück, Esc und Tippen daneben schließen\n  sie, der Fokus kehrt zu dem Knopf zurück" not in abschnitt
    assert ("Nach Zurück, Esc und „✕“ kehrt der Fokus zu dem Knopf zurück, der sie geöffnet hat, nach Tippen daneben\n"
            "  nicht") in abschnitt
    readme = lies("README.md")
    assert "Mehr → Als CSV herunterladen" not in readme
    assert "Werte korrigiert man in der CSV (Knopf „Als CSV herunterladen“, Spalte „Nacharbeit-Nr.“ nicht ändern)" in readme
    print("Doku Schublade und CSV bestanden.")


def test_journalbeschriftung_vollstaendig():
    """Die Tabellen FELD und AKTION in material.js sind dieselben wie beschriftung.FELD und .AKTION (Journal und
    Lebenslauf-PDF) – kein Eintrag fehlt oder weicht ab, auch für Freigaben und Zuordnung."""
    # Herkunft: test_material_l5.py::test_oberflaeche_rechte_je_ordner (Journal).
    sys.path.insert(0, WURZEL)
    from app.material.services import beschriftung
    js = lies("app/material/static/material.js")
    for name, py in (("FELD", beschriftung.FELD), ("AKTION", beschriftung.AKTION)):
        anfang = js.index(f"const {name} = {{")
        paare = dict(re.findall(r'([a-z_0-9]+): "([^"]*)"', js[anfang:js.index("}", anfang)]))
        assert paare == py, (name, {k: (paare.get(k), py.get(k)) for k in set(paare) | set(py) if paare.get(k) != py.get(k)})
    for schluessel in ("freigabe_erteilt", "freigabe_geaendert", "freigabe_entzogen", "freigabe_entfernt", "zugeordnet",
                       "zuordnung_geloest"):
        assert schluessel in beschriftung.AKTION, schluessel
    print("Journalbeschriftung vollständig bestanden.")


def test_seitentitel_nur_ueber_s_titel():
    """material.js setzt den Titel im Reiter nur über S.titel (common.js) – mit „Materialablage“ und „strömis.de“ wie die
    übrigen Module, nie selbst über document.title (Runde 3 V2; die Titel vom Server prüft test_mat_oberflaeche.py)."""
    # Herkunft: test_material_vor_merge_3.py::test_materialablage_statisch (V2).
    js = lies("app/material/static/material.js")
    assert 'const seitenTitel = (...teile) => S.titel(teile, OHNE_MODUL ? "" : "material");' in js
    assert "document.title" not in js
    print("Seitentitel nur über S.titel bestanden.")


def _ohne_hover_medien(css):
    """CSS ohne die Blöcke @media (hover: hover) … – Klammern gezählt."""
    aus, i = [], 0
    while True:
        j = css.find("@media (hover: hover)", i)
        if j < 0:
            return "".join(aus) + css[i:]
        aus.append(css[i:j])
        k, tiefe = css.index("{", j), 0
        while True:
            if css[k] == "{":
                tiefe += 1
            elif css[k] == "}":
                tiefe -= 1
                if tiefe == 0:
                    break
            k += 1
        i = k + 1


def test_hover_nur_mit_maus():
    """Überfahren gibt es nur mit einer Maus: Jede :hover-Regel der Materialablage und der app-weiten Stile steht in
    @media (hover: hover) – am Finger bliebe sie sonst nach dem Tippen hängen (Plan Phase 4, Gerätetest B4)."""
    # Herkunft: test_plan_p4_material.py::test_statisch („kein :hover im neuen Teil“); test_material_uiux_u2.py::
    # test_b1_ausgegraute_hauptknoepfe (Überfahren ausgegrauter Knöpfe – das Verhalten misst
    # test_mat_oberflaeche_browser.py::pruefen_und_formular).
    for pfad in ("app/material/static/material.css", "app/static/css/app.css", "app/material/static/freigaben.css"):
        rest = re.sub(r"/\*.*?\*/", "", _ohne_hover_medien(lies(pfad)), flags=re.S)
        assert ":hover" not in rest, (pfad, rest[max(0, rest.find(":hover") - 120):rest.find(":hover") + 40])
    print("Hover nur mit Maus bestanden.")


def test_kein_rest_der_alten_oberflaeche():
    """Was die Plan-Phasen 2–5 und die Nachbesserungen vor und nach dem Merge ersetzt haben, kommt nicht zurück: der
    Umbruch der Modulnavigation (heute rollen die Reiter), die 240 px breite Leiste, eigene Farben für Links in der Leiste
    und Treffer der Nummernsuche, die alten Statustokens, feste Schatten und Schriftgrößen, alte Sätze in material.js und
    die feste Liste der Ansichten mit Nummernsuche."""
    # Herkunft: test_plan_p4_material.py::test_statisch (F18 kein Umbruch, A9 Leiste und Vorschläge);
    # test_material_plan_p2.py::test_statisch (F3 nicht 240 px); test_material_nach_merge.py::test_oberflaeche_statisch
    # (alter Satz zur Prüffreigabe, Schatten und .85rem); test_material_vor_merge.py::test_oberflaeche_statisch (Tokens);
    # test_material_uiux_u2.py::test_b2_abschlussleiste, ::test_b13_kleinigkeiten (alte Sätze);
    # test_material_vor_merge_3.py::test_materialablage_statisch (V4 feste Liste).
    css, js = lies("app/material/static/material.css"), lies("app/material/static/material.js")
    for alt in (".mat-nav.umbruch", "grid-template-columns: 240px", ".mat-side .lnk,", ".mv-inv mark", "--mat-gesperrt",
                "--mat-lebensdauer", "rgba(0, 0, 0, .16)", "rgba(0, 0, 0, .18)", "font-size: .85rem"):
        assert alt not in css, alt
    for alt in ("Prüfen dürfen Prüfer mit Urkundennummer und Prüffreigabe (Häkchen", "Ihre Befunde",
                "Den Zugang zur Strömipedia vergibt die Plattform-Verwaltung in der Leitstelle.", "„Mehr → Als CSV herunterladen“",
                '["dashboard", "bestand", "suche"].includes(ANSICHT)'):
        assert alt not in js, alt
    print("Kein Rest der alten Oberfläche bestanden.")


def test_aussonderung_an_der_pruefung():
    """Eine Prüfung, aus der eine Aussonderung hervorging, verweist auf deren Protokoll – das PDF mit seinem Namen im
    aria-label. Solche Aussonderungen entstehen seit Schritt 28 nicht mehr (aus einer Prüfung kommt nur noch „aussondern
    empfohlen“), und eine abgeschlossene Prüfung lässt sich nicht nachträglich verknüpfen: Der Verweis zeigt nur noch alte
    Daten und ist im Ablauf nicht herzustellen."""
    # Herkunft: test_material_uiux_u2.py::test_b13_kleinigkeiten.
    js = lies("app/material/static/material.js")
    assert ('aria-label="Aussonderungsprotokoll ${esc(a.protokoll.id)} (PDF)"' in js
            and "aussonderung = liste.find((x) => x.art === \"aussonderung\" && x.basis_id === pr.id)" in js)
    print("Aussonderung an der Prüfung bestanden.")


def test_seitenwechsel_ueber_s_ziel():
    """In der Übung trägt jede Seite die Kennung ?uebung=… – darum geht in den Skripten der Materialablage jeder
    programmatische Seitenwechsel über S.ziel(…) (common.js), außer den Wegen nach /login. Ein vergessener hielte die
    Übung nicht an (die Führung fängt ihn mit der Navigation API ab, Toast „In der Übung nicht verfügbar.“ –
    test_mat_oberflaeche_uebung_browser.py::seiten_ohne_uebungszweig), führte aber auf einer Seite mit Übungszweig aus
    der Übung heraus. Welche Wege es gibt, steht nur im Quelltext."""
    # Herkunft: test_einfuehrung_material.py::test_statisch (Bauvorlage planung/tutorial/entwurf.md 2.2).
    for pfad in ("app/material/static/material.js", "app/material/static/suche.js", "app/material/static/global.js",
                 "app/material/static/freigaben.js"):
        for nr, zeile in enumerate(lies(pfad).splitlines(), 1):
            for treffer in re.finditer(r"location\.href\s*=(?!=)|location\.(?:replace|assign)\(|window\.open\(", zeile):
                rest = zeile[treffer.end():].lstrip()
                if rest.startswith("S.ziel(") or rest.startswith('"/login') or "/login?next=" in rest[:40]:
                    continue
                raise AssertionError(f"{pfad}:{nr}: Seitenwechsel ohne S.ziel: {zeile.strip()}")
    print("Seitenwechsel über S.ziel bestanden.")


def test_uebungsdatei_material_nur_platzhalter():
    """Die Übungsdatei der Materialablage (app/static/js/uebung/material.js) nennt nur Platzhalter: Kennungen im Bereich
    der Materialablage (900000001–900000999), keine Adressen außerhalb, keine echten Medien, nur Übungsdateien unter
    /static/uebung/ (die es gibt), nur Adressen @example.invalid, Namen von Ordnern, Produkten, Personen, Formular und
    Prüfpunkten mit „Übung“ bzw. „Platzhalter“. Was die Datei zur Laufzeit liefert (Teile, Abläufe, Bestand), prüft
    test_mat_oberflaeche.py::test_uebungsdatei_teile_und_bestand; dass keine Anfrage das Netz erreicht, die Durchläufe in
    test_mat_oberflaeche_uebung_browser.py."""
    # Herkunft: test_einfuehrung_material.py::test_statisch.
    js = lies("app/static/js/uebung/material.js")
    for zahl in re.findall(r"\b9\d{8}\b", js):
        assert 900000001 <= int(zahl) <= 900000999, zahl
    assert not re.search(r"https?://", js), "keine Adressen außerhalb"
    assert "/media/" not in js, "keine echten Medien"
    for adresse in re.findall(r'"(/static/[^"]+)"', js):
        assert adresse.startswith("/static/uebung/") and os.path.isfile(os.path.join(WURZEL, "app", adresse[1:])), adresse
    for mail in re.findall(r"[\w.+-]+@[\w.-]+", js):
        assert mail.endswith("@example.invalid"), mail
    namen = re.findall(r'\b(?:ordner\(ID\.\w+|produkt\(ID\.\w+, "\w+"|name:)\s*,?\s*"([^"]+)"', js)
    assert namen
    for n in namen:
        if n in ("Gesperrt", "Ausgesondert"):            # die Systemordner jeder Gliederung heißen so
            continue
        assert "Übung" in n or "Platzhalter" in n, n
    # Personen der Freigaben und die Unterschrift: Platzhalter (Hersteller, Prüfintervall und Lebensdauer der Produkte
    # prüft test_mat_oberflaeche.py::test_uebungsdatei_teile_und_bestand an dem, was die Datei liefert).
    assert "Übungsperson A" in js and "Übungsperson B" in js and "data:image/png;base64," in js
    print("Übungsdatei nur mit Platzhaltern bestanden.")


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print("Alle Regeln zum Quelltext bestanden.")
