"""Regeln, die der Quelltext selbst ist (Grundsatz 3 des Plans „Tests der Materialablage nach Funktion umbauen“):
python tests/test_regeln_quelltext.py  oder  pytest tests/test_regeln_quelltext.py

Hier steht nur, was sich nicht als Verhalten prüfen lässt, weil es um die Abwesenheit von etwas im Code geht. Die Regeln
kommen gesammelt mit den Phasen des Umbaus dazu; jede nennt ihre Herkunft."""
import os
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
    """Ein Journalfeld trägt dieselbe Beschriftung im Server (beschriftung.FELD, für PDF und Export) und in der Oberfläche
    (material.js) – die zwei Tabellen sind von Hand gepflegt."""
    # Herkunft: test_material_setprotokolle.py::test_oberflaeche_statisch (Schritt 27).
    sys.path.insert(0, WURZEL)
    from app.material.services import beschriftung
    js = lies("app/material/static/material.js")
    # Dazu die Felder der Änderungsanträge (test_material_antrag.py::test_oberflaeche_statisch und ::…_pruefung).
    for feld in ("set_protokolle", "antrag", "beantragt_von", "ablehnung", "rueckruf_nicht_mehr", "rueckruf_neu"):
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


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print("Alle Regeln zum Quelltext bestanden.")
