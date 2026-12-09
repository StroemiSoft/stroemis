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
Alle Inhalte sind Platzhalter."""
import os
import re

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


MAT = "app/material/static/material.js"


def test_datenschutz_eine_zeile():
    mat = lies(MAT)
    # Jahresbericht: sichtbar eine Zeile, die Einzelheiten im „i“ an „Prüfer nennen“.
    wahl = mat[mat.index('<div class="mat-bericht-wahl">'):mat.index('<div id="be-inhalt">')]
    assert 'Prüfer nennen${infoKnopf("Prüfer nennen", PRUEFER_NENNEN_INFO)}</label>' in wahl
    assert '<span class="help">Ohne Haken nennt keine Ausgabe einen Prüfer.</span>' in wahl
    assert "weder die Seite noch PDF oder CSV" not in mat
    assert ('const PRUEFER_NENNEN_INFO = "Mit Haken nennen die Seite, das PDF und die CSV die Prüfer mit Urkundennummer und '
            'wer ausgesondert hat.";') in mat
    # Bestandsimport: „Personen werden nicht übernommen.“ sichtbar, was danach zu tun ist, im „i“ an „Spalten“ – nur wenn
    # die Liste eine Personenspalte hat.
    assert 'const IMPORT_PERSONEN = "Personen werden nicht übernommen.";' in mat
    assert 'const IMPORT_PERSONEN_INFO = "Artikel ordnest du nach dem Import im Ordner über „Zuordnen“ einer Person zu.";' in mat
    assert ('${b.spalten.some((x) => x.gesperrt) ? `<span class="info-absatz">${esc(IMPORT_PERSONEN_INFO)}</span>` : ""}${mehrDazu("import_spalten")}`)}'
            '</summary>') in mat
    assert '${b.spalten.some((x) => x.gesperrt) ? `<p class="help">${esc(IMPORT_PERSONEN)}</p>` : ""}</details>' in mat
    # Die Prüfanleitung aus der Strömipedia (Zeile und Dialog) entfiel am 04.11.2026 (tests/test_mat_dokumente.py, Abschnitt 10).
    assert "das sind alle neuen Konten" not in mat and "NEUE_KONTEN" not in mat
    # Jeder sichtbare Satz ist kurz genug für eine Zeile (höchstens 80 Zeichen).
    for satz in ("Ohne Haken nennt keine Ausgabe einen Prüfer.", "Personen werden nicht übernommen."):
        assert len(satz) <= 80, satz
    print("Datenschutz eine Zeile bestanden.")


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


def test_abschnittsaktion_in_der_kopfzeile():
    mat = lies(MAT)
    # Prüfung: „Protokoll (PDF)“ neben „Protokoll“, die Kennung allein darunter.
    prot = mat[mat.index("function protokollHtml() {"):mat.index("function bearbeitenHtml() {")]
    assert ('<div class="abschnittskopf"><h2>Protokoll</h2>\n          <a class="btn secondary small" href="${esc(p.url)}" '
            'target="_blank" rel="noopener">Protokoll (PDF)</a></div>\n        <div class="mat-protokoll-kopf"><span '
            'class="mat-protokoll-id mat-hash">${esc(p.id)}</span></div>') in prot
    # Durchgang: „Sammelprotokoll (PDF)“ nicht mehr im Seitenkopf, sondern neben der Überschrift „Sammelprotokoll“.
    # Der Knopf heißt dort „Protokoll (PDF)“ – die Überschrift sagt „Sammelprotokoll“, und so passt beides am Telefon in eine Zeile.
    assert ('<div class="abschnittskopf"><h2>Sammelprotokoll</h2>\n          ${d.offen ? "" : `<a class="btn secondary small" '
            'href="${esc(d.protokoll.url)}" target="_blank" rel="noopener" title="Sammelprotokoll ${esc(d.protokoll.id)} öffnen">'
            'Protokoll (PDF)</a>`}</div>') in mat
    assert "Sammelprotokoll (PDF)</a>" not in mat
    # Produkt: Prüfformular und Herstellerdokumente – je eine Aktion neben der Überschrift.
    # Seit dem Formular-Pool (Schritt 38) ist „Prüfformular“ am Produkt nur Anzeige (ohne Aktion); die eine Aktion
    # „Zuweisen“ steht neben „Gilt für“ auf der Formularseite (seit 08.11.2026 ohne aktive Version mit Grund und
    # „Aktivieren“ daneben, zuweisenKnoepfe).
    assert '<section class="section"><h2>Prüfformular${pruefformularInfo(p.category_id)}</h2>' in mat
    assert "formularMenue" not in mat and "Spezifisches Formular bearbeiten" not in mat
    assert ('<div class="abschnittskopf"><h2>Gilt für${infoKnopf("Gilt für", GILT_FUER_INFO)}</h2>\n          ${DARF.katalog ? '
            'zuweisenKnoepfe("fp-zw-grund", Boolean(pool.aktive_version)) : ""}</div>') in mat
    doks = mat[mat.index('<div class="abschnittskopf"><h2>Herstellerdokumente'):]
    doks = doks[:doks.index("</section>")]
    assert doks.index('data-act="dok-neu"') < doks.index("</div>") < doks.index("dokTabelle(p.dokumente, k)")
    # Das Muster (Linie unter Überschrift und Aktion) gilt für <button> und <a> mit .btn – seit UI/UX D5 als gemeinsamer
    # Abschnittskopf in app.css.
    css = lies("app/static/css/app.css")
    assert ".section .abschnittskopf:has(> :not(h2, h3)) { border-bottom: 1px solid var(--linie);" in css
    print("Abschnittsaktion in der Kopfzeile bestanden.")


if __name__ == "__main__":
    test_datenschutz_eine_zeile()
    test_baumknoepfe_einzeilig()
    test_angaben_zur_seite_ohne_i()
    test_abschnittsaktion_in_der_kopfzeile()
