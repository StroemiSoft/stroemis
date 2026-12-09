"""Wünsche vom 25.10.2026 (Entwurf entwurf_l2c_wuensche.md, Entscheidungen F1–F4 je Option A):
python tests/test_material_wuensche_2510.py

  W1 Artikelseite: die Norm in einer eigenen Zeile der Stammdaten (nicht mehr hinter Name und Bemerkung).
  W2 Nacharbeit des Bestandsimports: Prüfen und Übernehmen je Produktangabe (Karte, „Übernehmen“ und direkt nach dem
     Zuordnen), „Fehlendes Produkt melden“ für Konten ohne Katalogrecht, Bemerkung der Meldung vorbelegt.
     Seit dem 09.12.2026 in tests/test_mat_bestandsimport.py (Schnittstelle) und test_mat_bestand_browser.py (Abschnitt 8,
     Oberfläche der Nacharbeit).
  W3 Bestand: Spalte „Kategorie“ in der Artikelliste des Ordners, Filter nach Kategorie (mit Status und Person
     kombiniert), Zahlen je Gruppe, Sortierung; Filtermenü in der Seitenleiste, „Filter (n)“ über der Liste.
     Seit dem 09.12.2026 in tests/test_mat_bestand.py (Schnittstelle) und test_mat_bestand_browser.py (Filtermenü).
Der Wiki-Import (W4) steht in tests/test_wiki_import.py. Alle Namen, Nummern und Texte sind Platzhalter."""
import os

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _js():
    return open(os.path.join(WURZEL, "app/material/static/material.js"), encoding="utf-8").read()


# --- W1 ---------------------------------------------------------------------------------------------------------------

def test_norm_eigene_zeile():
    js = _js()
    artikel = js[js.index("async function artikel()"):js.index("function artikelDialog(a)")]
    assert '${zeile("Produkt", `${nameHtml(p)}${zusatzHtml(p)}`)}' in artikel
    assert '${zeile("Norm", p.norm ? esc(p.norm) : \'<span class="muted">–</span>\')}' in artikel
    assert "· ${esc(p.norm)}" not in artikel
    print("W1 Norm in eigener Zeile bestanden.")


if __name__ == "__main__":
    test_norm_eigene_zeile()
