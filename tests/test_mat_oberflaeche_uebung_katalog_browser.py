"""Übung der Materialablage mit Katalog im Browser:  python tests/test_mat_oberflaeche_uebung_katalog_browser.py  oder  pytest …

Zweite Hälfte von test_mat_oberflaeche_uebung_browser.py (Entscheidung 9 des Plans „Tests der Materialablage nach
Funktion umbauen“: Browserdateien über ~200 s teilen, je Hälfte ein Server; die Hilfen stehen in der ersten Datei). Hier
die Übung mit Produkten und Prüfformularen aus einem Platzhalter-Katalog (mat_welt.katalog_platzhalter, Wunsch vom
04.11.2026) – bis Dezember 2026 test_einfuehrung_material.py::test_durchlauf_katalog und ::test_lebensdauer:

  5. Alle vier Teile bei 1280 × 900 (Maus) und 360 × 740 (Touch), der Grundteil dazu bei 844 × 390 (Touch): die Seiten
     zeigen Produkte und Formulare der Auswahl, ihre Bilder laden (und nur sie), kein Bild bleibt kaputt, die Datenbank
     bleibt unverändert.
  6. Lebensdauer nach Nutzung in der Schicht der Übung, gegen lebensdauer.rechnen; mit Lebensdauer des neuen Artikels ist
     die Herstellung Pflicht (ändert den Katalog – darum zuletzt).
Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import katalog_platzhalter, uebung_durchlauf  # noqa: E402
from test_mat_oberflaeche_uebung_browser import TEILE, lebensdauer_der_uebung  # noqa: E402


# Was je Teil mit dem Testkatalog auf den Seiten der Übung stehen muss (Namen aus mat_welt.katalog_platzhalter).
IM_TEXT = {"grund": ("Platzhalter Gurt mit Bild",), "pruefer": ("Platzhalter Seil mit Formular", "Platzhalter Datum"),
           "materialwart": ("Platzhalter Karabiner",), "verwaltung": ("Platzhalter Gurt mit Bild", "Platzhalter Gurte")}
BILDPROBE = """(() => {
  const b = [...document.images].filter((i) => (i.getAttribute('src') || '').startsWith('/media/'));
  return { kaputt: b.filter((i) => i.complete && !i.naturalWidth).map((i) => i.getAttribute('src')),
           geladen: b.filter((i) => i.naturalWidth).map((i) => i.getAttribute('src')), text: document.body.innerText };
})()"""


def test_uebung_mit_katalog():
    """Mit dem Platzhalter-Katalog: alle vier Teile bei 1280 × 900 (Maus) und 360 × 740 (Touch), der Grundteil dazu bei
    844 × 390 (Touch). Die Seiten zeigen die Produkte und Formulare der Auswahl, ihre Bilder laden (und nur sie,
    Umgebung.medien_frei), kein Bild bleibt kaputt, die Datenbank – Bestand und Katalog – bleibt unverändert. Danach die
    Lebensdauer (ändert den Katalog)."""
    # Herkunft: test_einfuehrung_material.py::test_durchlauf_katalog, ::test_lebensdauer.
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        katalog_platzhalter(u.app)
        with u.app.test_request_context():
            from app import einfuehrung
            auswahl = einfuehrung.katalog_material()
            u.medien_frei = einfuehrung.katalog_bilder()
        assert {r: p and p["modell"] for r, p in auswahl["produkte"].items()} == {
            "gurt": "Gurt mit Bild", "seil": "Seil mit Formular", "helm": "Karabiner"}, auswahl
        geladen = set()
        for breite, hoehe, touch, teile in ((1280, 900, False, TEILE), (360, 740, True, TEILE), (844, 390, True, ("grund",))):
            for teil in teile:
                gesehen, kaputt = [], set()

                def probe(seite, _z, kaputt=kaputt, gesehen=gesehen):
                    r = seite.js(BILDPROBE)
                    kaputt.update(r["kaputt"])
                    geladen.update(r["geladen"])
                    gesehen.append(r["text"])
                befunde, dauer = uebung_durchlauf(u, teil, breite, hoehe, touch, probe)
                befunde += [f"Bild lädt nicht: {b}" for b in sorted(kaputt)]
                befunde += [f"Nicht auf den Seiten: {w}" for w in IM_TEXT[teil] if not any(w in t for t in gesehen)]
                assert not befunde, (teil, breite, befunde)
                print(f"5. material/{teil} mit Katalog {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({dauer:.1f} s)")
        assert geladen and geladen <= u.medien_frei, (geladen, u.medien_frei)
        los = time.time()
        lebensdauer_der_uebung(u)
        print(f"6. Lebensdauer: bestanden ({time.time() - los:.1f} s)")
    print("Übung mit Katalog bestanden.")


if __name__ == "__main__":
    test_uebung_mit_katalog()
    print(json.dumps({"ok": True}))
