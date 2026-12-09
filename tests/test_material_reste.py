"""Reste vor dem finalen Test (27.10.2026) – fünf kleine Punkte aus der Liste nach dem Merge, Teil A:
python tests/test_material_reste.py  oder  pytest tests/test_material_reste.py

  1  Langer Mangeltext im Banner der Artikelseite: ab 600 Zeichen eingeklappt, „Weiterlesen“ zeigt den Rest – seit
     Dezember 2026 in tests/test_mat_mangel_psa.py (Server) und tests/test_mat_pruefung_browser.py (Banner).
  2  Brotkrumen am Telefon in einer Zeile: lange Glieder mit „…“, ab vier Gliedern „…“ für den Mittelteil.
  3  Knopf „Produktmeldungen“ im Katalog (vorher „Meldungen“), Seitentitel ebenso – seit Dezember 2026 ebenda.
  4  Ergebnisseite einer Prüfung ohne doppeltes „Ergebnis / Ergebnis“.
  5  Unterschrift-Dialog: Fokus beim Öffnen – seit Dezember 2026 im Browser in tests/test_mat_pruefung_browser.py.

Gemessen wird im Browser (Bericht); hier die Server-Seite und die Stellen im Code, an denen die Lösungen hängen. Alle
Namen und Texte sind Platzhalter."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def _block(text, anfang, ende="\n  }\n"):
    i = text.index(anfang)
    return text[i:text.index(ende, i) + len(ende)]


def test_brotkrumen_eine_zeile():
    """2: Jedes Glied in .mat-pfad-glied. Am Telefon seit Plan Phase 5d (F38) statt des gekürzten Pfads mit Lücke „…“
    nur „← Elternordner“ (das letzte verlinkte Glied) – die Lücke, ihr Knopf und ihre Regeln sind ausgebaut."""
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    pfad = _block(js, "  function pfadHtml(glieder) {")
    assert 'return liste.map((g, i) => `<span class="mat-pfad-glied">${i ? "/ " : ""}${g}</span>`).join(" ") + zurueck;' in pfad
    assert "const eltern = [...liste].reverse().find((g) => /^<a\\s/.test(g));" in pfad
    assert '<span class="mat-pfad-zurueck">${eltern.replace(/^(<a\\b[^>]*>)/, \'$1<span aria-hidden="true">← </span>\')}</span>' in pfad
    for weg in ("mat-pfad-luecke", "mat-pfad-mehr", 'pfad.classList.add("offen")'):
        assert weg not in js and weg not in css, weg
    assert ".mat-pfad:not(.offen)" not in css
    assert "\n.mat-pfad-zurueck { display: none; }\n" in css
    block = css[css.index("/* Brotkrumen am Telefon (Plan Phase 5d, F38)"):]
    block = block[:block.index("/* Zweite Nachbesserung")]
    for regel in (".mat-pfad:has(> .mat-pfad-zurueck) > .mat-pfad-glied { display: none; }",
                  ".mat-pfad > .mat-pfad-zurueck { display: block; flex: 1 1 auto; min-width: 0; }",
                  "white-space: nowrap; text-overflow: ellipsis;", ".mat-pfad-zurueck > a { display: block; min-height: 44px; line-height: 44px; }"):
        assert regel in block, regel
    # Die Prüfseite (Vorlage) hat ihre zwei Glieder ebenfalls je in einem .mat-pfad-glied.
    pruefen = lies("app/material/templates/material/pruefen.html")
    assert ('<div class="mat-pfad"><span class="mat-pfad-glied"><a href="/materialablage">Materialablage</a></span> '
            '<span class="mat-pfad-glied">/ <a href="/materialablage/pruefungen">Prüfungen</a></span></div>') in pruefen
    print("Brotkrumen bestanden.")


def test_ergebnis_einmal():
    """4: Unter „Ergebnis“ steht die Marke, keine Zeile „Ergebnis“ mehr."""
    js = lies("app/material/static/material.js")
    box = js[js.index("      const ergebnisBox = pr.entwurf ?"):]
    box = box[:box.index("</dl></section>${protokollHtml()}</div>`;")]
    assert '<h2>Ergebnis</h2><p class="mat-ergebnis-zeile">${ergebnisMarke(pr.ergebnis)}</p><dl class="mat-daten">' in box
    assert "<dt>Ergebnis</dt>" not in box
    assert ".mat-ergebnis-zeile { margin: 0 0 10px; }" in lies("app/material/static/material.css")
    print("Ergebnis bestanden.")


if __name__ == "__main__":
    test_brotkrumen_eine_zeile()
    test_ergebnis_einmal()
