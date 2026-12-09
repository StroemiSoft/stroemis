"""Prüfformulare im Browser, zweite Hälfte:  python tests/test_mat_formular_gruppen_browser.py

Untergruppen (Schritt 39), „n. z.“ je Gruppe und Untergruppe, der Reiter „Prüfformulare“ und die Übung mit Untergruppen –
Punkte 3 bis 5 aus test_mat_formular_browser.py, dessen Hilfen hier genutzt werden. Eigene Datei, damit sie neben Editor
und automatischem Speichern auf einem anderen Läufer laufen. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind
Platzhalter."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import katalog_grund, pool_neu, unterschrift_hinterlegen  # noqa: E402
from test_mat_formular_browser import (GROESSEN, PUNKTE_NZ, gruppe_nz, reiter, untergruppen,  # noqa: E402
                                       untergruppen_pruefung)


def test_gruppen():
    """Untergruppen im Editor, in der Nur-Lese-Ansicht und in der Prüfung, „n. z.“ je Gruppe und der Reiter
    „Prüfformulare“ bei 1280 × 900 (Maus) und 360 × 740 (Touch)."""
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        ids = katalog_grund(u.adm)
        unterschrift_hinterlegen(u.app, u.ids["pruefer"])
        for breite, hoehe, touch in GROESSEN:
            los = time.time()
            fid = untergruppen(u, ids["gurte"], breite, hoehe, touch)
            print(f"Untergruppen {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({time.time() - los:.1f} s)")
        untergruppen_pruefung(u, ids, fid)
        print("Untergruppen in der Prüfung: bestanden")
        _, fid = pool_neu(u.adm, ids["gurte"], "Platzhalter Gruppe n. z.", PUNKTE_NZ)
        for breite, hoehe, touch in GROESSEN:
            los = time.time()
            gruppe_nz(u, ids, fid, breite, hoehe, touch)
            print(f"„n. z.“ je Gruppe {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({time.time() - los:.1f} s)")
        los = time.time()
        reiter(u)
        print(f"Reiter „Prüfformulare“: bestanden ({time.time() - los:.1f} s)")
    print("Gruppen bestanden.")


def test_uebung_mit_untergruppen():
    """Übung der Materialablage mit Katalog: Hat das Katalogformular Untergruppen, zeigen der Editor (Teil
    „Material-Verwaltung“) und die Prüfung (Teil „Prüfer“) sie; jede Übung kommt bis „Geschafft“, die Datenbank bleibt
    unverändert. Ein eigener Server – der Katalog der Übung braucht den Testkatalog allein."""
    # Herkunft: test_material_untergruppen.py::test_uebung.
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    from test_einfuehrung_katalog import katalog_platzhalter
    from test_einfuehrung_material import durchlauf
    with Umgebung() as u:
        kat = katalog_platzhalter(u.app)
        with u.app.test_request_context():
            from flask import g
            from app.material.services import katalog
            g.mat_akteur = "Test"
            for fid in (kat["form_gurte"], kat["form_seil"]):
                punkte = [dict(katalog.punkt_json(p)) for p in katalog.punkte(fid)]
                for p in punkte[1:]:
                    p["untergruppe"] = "Platzhalter Untergruppe"
                katalog.formular_speichern(fid, {"punkte": punkte})
            from app import einfuehrung
            einfuehrung.katalog_vergessen()
            auswahl = einfuehrung.katalog_material()
            u.medien_frei = einfuehrung.katalog_bilder()
        assert {p["untergruppe"] for f in auswahl["formulare"][:2] for p in f["punkte"]} == {"", "Platzhalter Untergruppe"}
        for breite, hoehe, touch in GROESSEN:
            for teil, sel in (("verwaltung", "#fp-tabelle tr.fp-ug-zeile .fp-ug-name"), ("pruefer", "h4.mat-untergruppe")):
                gesehen = []

                def probe(seite, _z, sel=sel, gesehen=gesehen):
                    gesehen.append(seite.js(f"[...document.querySelectorAll({json.dumps(sel)})].map((e) => e.value || e.textContent)"))
                befunde, dauer = durchlauf(u, teil, breite, hoehe, touch, probe)
                assert not befunde, (teil, breite, befunde)
                assert any("Platzhalter Untergruppe" in x for x in gesehen), (teil, breite, gesehen)
                print(f"Übung material/{teil} mit Untergruppen {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({dauer:.1f} s)")



if __name__ == "__main__":
    test_gruppen()
    test_uebung_mit_untergruppen()
    print(json.dumps({"ok": True}))
