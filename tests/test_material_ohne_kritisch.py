"""Die Funktion „kritisch“ der Prüfpunkte ist entfernt (Entscheidung des Nutzers vom 03.11.2026, „Funktion ganz
entfernen“):  python tests/test_material_ohne_kritisch.py  oder  pytest tests/test_material_ohne_kritisch.py

  - Formular-Editor (seit Dezember 2026 in tests/test_mat_formular.py::test_ohne_kritisch und im Editor-Ablauf von
    tests/test_mat_formular_browser.py): kein „kritisch“ im Editor; die Schnittstelle liefert Punkte ohne „kritisch“
    und übergeht das Feld beim Speichern (auch an Text-Punkten und mit unbrauchbarem Wert – früher Fehler).
  - Prüfung (seit Dezember 2026 in tests/test_mat_pruefung.py::test_pruefpunkte): Mangel an einem Punkt, dessen
    Ergebniszeile noch is_critical = 1 trägt (wie aus einem Entwurf vor dem
    Umbau; am Formularpunkt gibt es die Spalte seit Schritt 37 nicht mehr) – „einsatzbereit“ ist nicht gesperrt und lässt sich über die Schnittstelle
    festschreiben; Befunde ohne „kritisch“; Prüfprotokoll (HTML und PDF-Text) und Lebenslauf ohne „kritisch“; das
    gespeicherte Protokoll bleibt beim Lesen von Prüfung, Lebenslauf und Jahresbericht Byte für Byte, wie es war.
  - Jahresbericht (Schnittstelle, PDF) und CSV-Prüfungsliste ohne „mit kritischem Mangel“ bzw. „kritischer Mangel“ (seit
    Dezember 2026 in tests/test_mat_export_bericht.py::test_bericht_ohne_kritisch).
  - Katalog (seit Dezember 2026 in tests/test_mat_katalogimport.py::test_import_ohne_kritisch): Import einer Datei mit
    „kritisch“ geht ohne Fehler, der Wert wird nicht gespeichert (die Spalte is_critical gibt es seit Schritt 37 nicht
    mehr); ein erneuter Import derselben Datei legt keine neue Version an; der Export schreibt „kritisch“ nicht mehr.
  - Oberfläche statisch: Prüfung, Befunde, Jahresbericht und CSS ohne Marke, Spalte und „i“ „kritisch“; das
    Anleitungsthema „kritisch“ ist entfallen.
Alle Namen, Nummern und Prüfpunkte hier sind Platzhalter."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def test_oberflaeche_statisch():
    """Prüfung, Befunde, Jahresbericht, CSS, PDF-Vorlagen und Anleitungsthemen ohne „kritisch“."""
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


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_") and callable(f):
            f()
