"""Rauchtest für das Modul „Material“, Lieferung 5 (Feinschliff nach Pilot):  python tests/test_material_l5.py

Was die Prüfung betrifft (Mangel braucht Foto und Bemerkung, Korrekturen an der Urkundennummer, Tippen im Prüfformular),
steht seit Dezember 2026 in tests/test_mat_pruefung.py; Seitengerüst, Katalog ohne Nummernsuche, Rechte je Ordner,
Produktfoto und CSS-Klammern in tests/test_mat_oberflaeche.py, test_mat_oberflaeche_browser.py und
test_regeln_quelltext.py (Oberfläche Teil A). Was hier noch steht, ist im Inventar offen (Teil A2).
Alle Namen und Nummern hier sind erfunden und nur für den Test da."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_geraete_nachbesserung():
    """Nachbesserung nach der Geräte-Prüfung vom 21.10.2026 (statisch; geprüft in drei Engines mit st-geraete):
    Tippflächen am Finger als echte Fläche des Bedienelements (kein ::after mehr an Sortierköpfen, Zählern,
    Klappknöpfen), Kontrast über das Token --rot-auf-flaeche, Lesemaß als Token, Legende der Zähler im Bestand,
    leerer Ordner mit Zahl in den Unterordnern und ohne Filter, kurze Wörter mit Bindestrich als ein Stück,
    Schloss außerhalb der Unterstreichung, Nullkacheln am Telefon kompakt, breite Bildschirme bis 2200 px."""
    import re
    wurzel = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    lies = lambda rel: open(os.path.join(wurzel, rel), encoding="utf-8").read()  # noqa: E731
    js, css, app = lies("app/material/static/material.js"), lies("app/material/static/material.css"), lies("app/static/css/app.css")
    # Kontrast: Rot auf hellem Grund über ein Token, nicht als Einzelfarbe. Links in Hinweisen brauchen seit dem
    # Maßnahmenplan vom 08.12.2026 (Phase 1) keine eigene Farbe mehr – sie sind überall Anthrazit.
    assert "--rot-auf-flaeche: var(--rot-dunkel);" in app
    assert ".notice a {" not in app and "a { color: var(--anthrazit);" in app
    # Gewählter Filter-Umschalter: seit F16 (Nachtrag zu Phase 6) die gemeinsame Auswahlregel – Schrift dunkel auf Weiß
    # statt Rot auf hellem Rot.
    assert re.search(r":is\(\.karten-filter, \.c-tabs:not\(\.reiter-linie\)[^{]*\{[^}]*color: var\(--auswahl-schrift, var\(--schwarz\)\)", app)
    # Kopfleiste: Name so kräftig wie „Profil“; kurze Punkte am Finger 44 px breit.
    assert ".nav .user { color: var(--weiss); font-weight: inherit;" in app
    assert ".nav > a, .nav > button { min-width: 44px; justify-content: center; }" in app
    # Tippflächen: echte Flächen; die Sortierköpfe stehen nicht mehr in der ::after-Liste.
    block = css[css.index("/* Nachbesserung nach der Geräte-Prüfung vom 21.10.2026"):]
    # (Sortierköpfe, Klappknopf und Brotkrumen seit der zweiten Nachbesserung anders: test_geraete_nachbesserung_zwei)
    # .lnk seit UI/UX D9 app-weit (44 px Trefferfläche ohne höhere Zeile, test_module_uiux_u1b).
    for regel in ("#kat-q { min-height: 44px; }",
                  "background-clip: padding-box;"):
        assert regel in block, regel
    assert ".mat-sort)::after" not in css and ".mat-sort, .mat-summe)::after" not in css
    assert ".mat-ue-klapp::after" not in css
    assert ".mat-tree .tg { width: 44px;" in css and ".mat-tree a { padding-top: 11px; padding-bottom: 11px; min-height: 44px; }" in css
    # Lesemaß als Token – seit dem 25.10.2026 nur noch für Stammdatenwerte; Hilfe und Hinweise laufen über die volle
    # Breite (test_material_textbreite).
    assert "--mat-lesemass: 38em;" in css
    assert "#mat-inhalt :is(p.help, p.mat-text, p.small) { max-width" not in css
    # Übersicht: weiche Trennstelle, Nullkacheln, nebeneinander auf breiten Bildschirmen.
    assert '["neu", "neu (Eingangs\\u00adprüfung)"]' in js
    # Nullen seit Plan Phase 2, F5 (04.12.2026) als eine Zeile statt eigener Kacheln (test_material_plan_p2).
    # Plan Phase 5d, F56: die Nullen als Satz („Nichts überfällig, …“) statt „0 Artikel: …“.
    assert '<p class="mat-nullzeile">${esc(nullSatz(' in js and ".mat-kachel.null" not in css and '" null"' not in js
    assert '<div class="mat-nebeneinander">' in js and "@media (min-width: 1600px) {" in css
    # Bestand: Legende mit allen fünf Zählern in der Reihenfolge von zahlen().
    leg = js[js.index("const ZAEHLER_LEGENDE"):js.index("function zahlen(z)")]
    folge = [leg.index(f'class="mat-zahl s-{s}"') for s in ("ueberfaellig", "neu", "lebensdauer", "gesperrt", "bald_faellig")]
    assert folge == sorted(folge) and "${ZAEHLER_LEGENDE}" in js
    # Ordner: Filter nur mit Artikeln (oder gesetztem Filter). Seit dem 25.10.2026 steht der Filter in der Seitenleiste
    # (Filtermenü) – mit Kategorie; seit dem 05.11.2026 zeigt die Liste den ganzen Zweig (test_material_bestand_zweig),
    # der Satz „Hier liegen keine Artikel direkt – … in Unterordnern“ entfällt.
    assert "const zeigeFilter = Boolean(zweigAlle || filter || person || kategorie);" in js
    assert "liegen in Unterordnern." not in js
    # Die Bereichswahl der Meldungen gibt es seit dem 24.10.2026 nicht mehr (Änderungsanträge im Bestand).
    assert ".mat-filter button { flex: 0 0 auto; white-space: nowrap; }" in css
    # Produktname, Schloss, Katalogsuche.
    assert '`<span class="mat-wort">${esc(w)}</span>`' in js and ".mat-wort { white-space: nowrap; }" in css
    assert "🔒 " not in js and '<span class="mat-schloss" aria-hidden="true">🔒</span>' in js
    assert 'aria-label="${KAT_SUCHE}"' in js and 'data-kurz="Hersteller, Modell, Art.-Nr., Norm|' in js
    print("Geräte-Nachbesserung bestanden.")


def test_geraete_nachbesserung_zwei():
    """Zweite Nachbesserung nach der Geräte-Prüfung vom 22.10.2026 (statisch; geprüft mit st-geraete und
    elementFromPoint-Trefferproben): Sortierköpfe ohne negative Ränder, Klappknopf ohne Überlappung, Ergebnisknöpfe
    umbrechend, Einrückung gedeckelt, Ordnerleiste ohne Zeichenumbruch, 44 px für Felder und Durchgangslink,
    Nullkacheln im Dokument hinten, Filterknöpfe ohne Wachsen, Breiten je Seitenart, Hinweiskästen gleich breit,
    Artikelnummer als ein Stück, Brotkrumen als umbrechende Reihe, Platzhalter."""
    import re
    wurzel = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    lies = lambda rel: open(os.path.join(wurzel, rel), encoding="utf-8").read()  # noqa: E731
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    seite = lies("app/material/templates/material/seite.html")
    # B1: keine negativen Ränder an Sortierköpfen; jede Kopfzeile ein eigener 44-px-Streifen.
    assert "margin-block: -12.5px" not in css
    assert "#mat-inhalt table.list th[aria-sort] .mat-sort { display: flex; width: 100%; min-height: 44px; }" in css
    assert ".mat-ue-klapp { width: 44px; height: 44px; margin: -6px 0 -6px -6px; }" in css
    assert "text-indent: -38px;" in css
    # B2, B3, B6: Umbruch statt waagerechtem Bildlauf.
    assert ".mat-ergebnis { flex-wrap: wrap; }" in css
    assert "min(var(--tiefe, 0), 3) * 22px + max(var(--tiefe, 0) - 3, 0) * 8px" in css
    assert "var(--tiefe, 0) * 22px" not in css
    assert "#mat-inhalt .mat-daten dd { overflow-wrap: anywhere; }" in css
    # B4: Ordnerleiste – ab Tiefe 3 wenig Einzug, Klappknopf in die Einrückung, kein Zeichenumbruch.
    assert ".mat-tree ul ul ul { margin-left: 0; padding-left: 7px; }" in css
    assert ".mat-tree .tg { margin-left: -14px;" in css
    # Seit Plan Phase 2, F3 (04.12.2026) brechen lange Namen auch am Finger um, statt mit „…“ zu enden.
    leiste = css[css.index("/* Ordnerleiste am Finger bei tiefen Bäumen"):]
    leiste = leiste[:leiste.index("\n}\n") + 3]
    assert "text-overflow: ellipsis;" not in leiste and "hyphens: manual" not in leiste
    # B5: echte Flächen statt ::after an Durchgangslink und Prüfsumme; Felder 44 px.
    assert ".mat-runden li > a)::after" not in css and ".mat-summe)::after" not in css
    assert "#mat-inhalt .mat-runden li > a { display: inline-flex; align-items: center; min-height: 44px; }" in css
    assert "#mat-inhalt .mat-summe { display: inline-flex;" in css
    assert re.search(r":is\(#mat-inhalt, #dlg\) :is\(input:not\([^)]*\), select, textarea\) \{\s*min-height: 44px; \}", css)
    # Formular-Editor: Griff und „⋯“ statt Pfeil- und Entfernen-Knöpfen (04.11.2026, Ablauf in test_mat_formular_browser).
    assert ".mat-formtabelle .fp-griff { width: 44px; height: 44px; }" in css
    # V1: Nullen im Dokument hinten, kein CSS order mehr – seit Plan Phase 2, F5 eine Zeile hinter den Kacheln.
    assert not re.search(r"mat-kachel\.null \{[^}]*order:", css)
    assert "const mitZahl = kacheln.filter(([s]) => z[s]), nullen = kacheln.filter(([s]) => !z[s]);" in js
    assert js.index("${mitZahl.map(kachel).join(\"\")}") < js.index('<p class="mat-nullzeile">')
    # V2, V3, V5, V6.
    # Die Bereichswahl der Meldungen gibt es seit dem 24.10.2026 nicht mehr (Änderungsanträge im Bestand).
    assert ".mat-filter button { flex: 0 0 auto;" in css and "flex: 1 1 auto; white-space: nowrap" not in css
    assert "max-width: 2200px" not in css and "max-width: 1800px;" in css
    for ansicht in ("pruefung", "pruefung_neu", "artikel_neu", "formular"):
        assert f'[data-ansicht="{ansicht}"]' in css
    assert "--mat-kastenmass" not in css and "#mat-inhalt .notice { max-width" not in css      # seit dem 25.10.2026
    assert "#mat-inhalt .notice :is(a:not(.btn), .lnk)" not in css   # seit dem 08.12.2026 Anthrazit wie jeder Link
    # V7: Artikelnummern als ein Stück – keine nackte, leise Artikelnummer mehr.
    assert 'const artNrKurz = (nr) => (nr ? ` <span class="muted mat-ganz">${esc(nr)}</span>` : "");' in js
    assert not re.search(r'<span class="muted">\$\{esc\(\w+(\.\w+)?\.article_no', js)
    # V8: Brotkrumen als umbrechende Reihe, kein 44-px-Zeilenabstand.
    assert ".mat-pfad { line-height: 44px; }" not in css
    assert ".mat-pfad { display: flex; flex-wrap: wrap; align-items: center; gap: 0 6px; }" in css
    # V9: kurzer Platzhalter der Nummernsuche (seit dem Gerätetest T2 derselbe in Zeile und Navigation), Katalogsuche
    # folgt dem Drehen – seit Plan Phase 5d (Befund 1) nach der gemessenen Feldbreite (data-kurz, platzhalterAnpassen).
    assert 'placeholder="Inventar-, Serien-, Herstellernr."' in seite and 'aria-label="Artikel suchen: ' in seite
    assert "KAT_SCHMAL" not in js and 'placeholder="${KAT_SUCHE}" data-kurz=' in js and "new ResizeObserver((liste) => liste.forEach((e) => platzhalterAnpassen(e.target)))" in js
    print("Zweite Geräte-Nachbesserung bestanden.")


if __name__ == "__main__":
    test_geraete_nachbesserung()
    test_geraete_nachbesserung_zwei()
