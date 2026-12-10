"""Letzte offene Punkte (27.10.2026, Auftrag planung/material-phase4/auftrag_letzte_offene.md):
python tests/test_module_letzte_offene.py  oder  pytest tests/test_module_letzte_offene.py

  1. Datenschutz-Sonderfälle: Wo ein „i“ und ein sichtbarer Satz am selben Begriff stehen, bleibt der Datenschutz als
     eine Zeile sichtbar, der Rest steht im „i“ (Jahresbericht „Prüfer nennen“, Bestandsimport „Personen“; die Prüfanleitung
     „wer sieht sie“ entfiel am 04.11.2026 mit der Funktion).
  2. Strömipedia: über dem Seitenbaum „Neue Seite“ und „⋯“ (Papierkorb, Import) – die Zeile bricht nicht mehr um
     (Menü: test_wiki_import; Tippflächen gemessen, Bericht).
  3. „Angaben zur Seite“: ein gezeichnetes Blatt statt des kursiven „i“, das dem Info-„i“ glich.
  4. Fehlerart beim Ablegen von Dateien: test_wiki_fehlerart.
  6. Nachtrag: eine Abschnittsaktion rechts neben der Überschrift (.mat-kastenkopf) – Protokoll, Sammelprotokoll,
     Prüfformular und Herstellerdokumente.
  7. Nachtrag: Leitstelle – die Marken der Nutzerliste in der Box „Hilfe: Rechte je Modul“ statt im „i“ am Seitentitel
     (test_module_info_i, Marken je Liste).
Punkt 1 und 6 (Materialablage) prüfen seit dem Umbau C1 (Dezember 2026) test_mat_oberflaeche_browser.py (Abschnitt 17:
Jahresbericht, Abschnittsköpfe von Protokoll, Sammelprotokoll, Prüfformular, „Gilt für“, Herstellerdokumente),
test_mat_bestand_browser.py (Bestandsimport) und test_regeln_quelltext.py (kein Rest). Alle Inhalte sind Platzhalter."""
import os
import re

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def test_baumknoepfe_einzeilig():
    html, css = lies("app/templates/wiki.html"), lies("app/static/css/app.css")
    zeile = html[html.index('<div class="btn-row baum-knoepfe">'):]   # Abstand als Klasse seit UI/UX D12
    zeile = zeile[:zeile.index("</div>")]
    # Zwei Knöpfe: die Hauptaktion rot, daneben grau – mit Wiki-Verwaltung „⋯“ (Papierkorb, Import), sonst der Knopf
    # „Papierkorb“ (eine Funktion steht als Knopf da, Nutzer 27.10.2026); am Finger je mindestens 44 px.
    assert re.findall(r'<button class="([^"]+)"', zeile) == ["btn small", "btn secondary small", "btn secondary small"]
    # Seit der Stufe Redakteur (01.11.2026) die Zeile nur ab Redakteur, das „⋯“ nur mit Wiki-Verwaltung.
    assert '{% if rechte.wiki >= stufe.verwaltung %}<button class="btn secondary small" id="btn-baum-mehr"' in zeile
    assert '{% else %}<button class="btn secondary small" id="btn-papierkorb" type="button">Papierkorb</button>{% endif %}' in zeile
    js = lies("app/static/js/wiki.js")
    assert 'if (baumMehr) baumMehr.addEventListener' in js and 'if (papierkorbKnopf) papierkorbKnopf.addEventListener' in js
    assert ".wiki-side .btn-row .btn.small, .wiki-menu-btn { min-height: 44px; min-width: 44px; padding: 9px 12px; }" in css
    print("Baumknöpfe einzeilig bestanden.")


def test_angaben_zur_seite_ohne_i():
    js, css = lies("app/static/js/wiki.js"), lies("app/static/css/app.css")
    assert ('<button type="button" class="rundknopf" id="pg-info" title="Angaben zur Seite" aria-label="Angaben zur Seite" '
            'aria-expanded="false">${I.seite}</button>') in js        # aria-expanded seit der Folgerunde zu Phase 6
    assert re.search(r'seite: +ico\(\'<path d="M4 1\.5h5\.5l2\.5 2\.5v10\.5H4z"/>', js)
    assert 'aria-label="Angaben zur Seite">i</button>' not in js
    assert ".rundknopf svg {" in css and "stroke: currentColor;" in css[css.index(".rundknopf svg {"):]
    print("Angaben zur Seite ohne i bestanden.")


if __name__ == "__main__":
    test_baumknoepfe_einzeilig()
    test_angaben_zur_seite_ohne_i()
