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


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print("Alle Regeln zum Quelltext bestanden.")
