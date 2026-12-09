"""Liste nach dem Merge, Teil A (27.10.2026):  python tests/test_material_nach_merge.py  oder pytest

Übrig ist die Oberfläche (statisch). 18 (Rückruf „für alle Artikel“ nach einem bestätigten Antrag wieder offen) und 19
(„keine Mail hinaus“ nach dem Stand beim Versand) stehen seit dem 09.12.2026 in tests/test_mat_rueckruf.py, die Texte der
Oberfläche dazu als Ablauf in tests/test_mat_antrag_browser.py („Rückrufe“); die gekürzte Importherkunft seit dem
09.12.2026 in test_mat_katalogimport.py. 1 (Lebenslauf-Kennung nach dem Zurückspielen), 2 (HEAD auf lebenslauf.pdf), 3
(Abrufbremse), 5/6 (Seite „Echtheit prüfen“) und 15 (Schritt 32) stehen seit dem 09.12.2026 in test_mat_nachweis.py bzw.
als Ablauf in test_mat_pruefung_browser.py. Alles Platzhalter."""
import os

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def test_oberflaeche_statisch():
    """7 Journal am Telefon als Karten, 8 Mangeltext im Banner (seit 02.11.2026 über die ganze Breite), 11 Reiter bei 344 px, 14 Verbesserungen
    der Browserberichte (Artikelseite „Mehr“, „Löschen“ der Produktseite im Menü, abgeschlossene Durchgänge zugeklappt,
    Grund am ausgegrauten „Durchgang abschließen“, Inventarnummer ohne Umbruch, Katalogimport lesbar, Meine PSA am
    Finger, Kontrast auf Rot-hell, Tokens, Begriffe)."""
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    # 7
    assert 'data-l="vorher">${seite(j.vorher, f)}</td><td data-l="nachher"' in js
    karte = css[css.index("@container mat-seite (max-width: 600px) {\n  .mat-diff,"):]
    karte = karte[:karte.index("\n}\n")]
    for regel in (".mat-diff, .mat-diff tbody, .mat-diff tr, .mat-diff th, .mat-diff td { display: block; }",
                  ".mat-diff thead { display: none; }", '.mat-diff td[data-l]::before { content: attr(data-l) ": ";',
                  ".mat-diff td.mat-j-vorher.leer { display: none; }", "overflow-wrap: break-word;"):
        assert regel in karte, regel
    # 8 und 11
    # Banner und Liste „Gemeldete Mängel“ seit dem 02.11.2026 über die ganze Breite (Nutzer), umbrechen aber weiter.
    assert ".mat-mangel-banner p { margin: 0 0 6px; overflow-wrap: anywhere; }" in css
    assert ".mat-mangel-liste p { margin: 2px 0; overflow-wrap: anywhere; }" in css
    assert "div.mat-banner.s-gesperrt > p { margin: 0 0 6px; overflow-wrap: break-word; }" in css
    assert "@media (max-width: 350px) { .mat-nav.enger .mat-reiter > a { padding-left: 4px; padding-right: 4px; } }" in css
    # 14: Artikelseite – Verschieben, Lebenslauf, Löschen im Menü „Mehr“, kein Erklärabsatz zwischen den Knopfreihen
    assert "function artikelMehr(a, eintraege) {" in js and '<p class="help mat-nur-touch">Lebenslauf (PDF)' not in js
    assert 'darfPflegen && frei ? "verschieben" : "", darf.grund ? "lebenslauf" : "", darfPflegen && a.darf_loeschen ? "loeschen" : ""' in js
    assert "Prüfen dürfen Prüfer mit Urkundennummer und Prüffreigabe (Häkchen" not in js
    produkt = js[js.index("const produktMenue = "):js.index("] });", js.index("const produktMenue = "))]
    assert 'p.loeschbar && { text: "Löschen", satz: "Nur ohne Artikel dieses Produkts.", attrs: \'data-act="loeschen"\' }' in produkt   # S.menue
    assert """${p.loeschbar ? '<button class="btn secondary small" data-act="loeschen">Löschen</button>' : ""}${produktMenue}""" not in js
    # Prüfungen: laufende oben; die abgeschlossenen seit dem 27.10.2026 auf eigener Seite (Menü „Prüfdurchgänge“,
    # test_material_dg_archiv); ausgegrautes „Durchgang abschließen“ mit Grund
    assert 'rundenKasten($("#pr-runden"), true)' in js and "mat-runden-alt" not in js
    # (seit UI/UX vor dem Merge, B1: aria-disabled, der Grund als Satz direkt über der Knopfzeile)
    assert 'data-act="schliessen"${knopfAus("dg-abschluss", abschlussGrund)}' in js and '${grundSatz("dg-abschluss", abschlussGrund)}' in js
    # Inventarnummer ohne Umbruch, Begriffe, Katalogimport lesbar
    assert '<h1><span class="mat-inv">${esc(a.inventory_no)}</span>' in js
    assert '<h1>Prüfung <span class="mat-inv">${esc(a.inventory_no)}</span>' in js
    assert "<h2>Prüfdurchgang anlegen</h2>" in js and ">Eröffnen</button>" not in js
    assert '(oben ? "Gliederung anlegen" : "Unterordner anlegen")' in js
    assert "function fundstelleLesbar(z) {" in js and "orte.length >= 3 && orte.every(Boolean)" in js
    # Meine PSA am Finger, Kontrast auf Rot-hell, Tokens statt freier Schatten
    touch = css[css.index("/* --- Liste nach dem Merge, Teil A"):]
    assert ".mat-psa-doks .mat-doks > li > a, .mat-psa-titel h2 > a, .mat-psa-knoepfe > a" in touch
    assert "display: inline-flex; align-items: center; min-height: 44px; }" in touch
    # Kontrast auf Rot-hell seit UI/UX A5 als app-weite Regel in app.css („Text auf hellen Flächen“, test_module_uiux_u1b).
    app_css = lies("app/static/css/app.css")
    assert ":is(.muted, .help, .sub, small) { color: var(--anthrazit); }" in app_css
    assert ":is(a:not(.btn), .lnk) { color: var(--rot-auf-flaeche); }" not in app_css   # Links seit 08.12.2026 Anthrazit
    assert "rgba(0, 0, 0, .16)" not in css and "rgba(0, 0, 0, .18)" not in css and "font-size: .85rem" not in css
    print("Oberfläche (statisch) bestanden.")


if __name__ == "__main__":
    test_oberflaeche_statisch()
