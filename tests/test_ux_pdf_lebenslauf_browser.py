"""UI/UX-Audit, Abschnitt PDF (11.12.2026) – DP-08 im Browser: Die Kästen oben im Lebenslauf tragen dieselben Titel und
Sätze wie die Banner der Artikelansicht, in derselben Reihenfolge.
python tests/test_ux_pdf_lebenslauf_browser.py  oder  pytest tests/test_ux_pdf_lebenslauf_browser.py

Echte App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium – ohne Chromium „übersprungen“ mit rc 0. Zwei
Artikel des Materialwarts: einer neu und mit laufendem Rückruf seines Produkts, einer mit gemeldetem Mangel. Je Artikel
werden die Banner der Seite gelesen und im Lebenslauf (vom selben Konto abgerufen) gesucht. Alle Namen sind
Platzhalter."""
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (
    API,
    _flach,
    katalog_grund,
    mangel_melden,
    neuer_artikel,
    post_mangel,
    rueckruf_anlegen,
)


def _ohne_zeit(text):
    """Zeitpunkte gleichgemacht: Die Seite schreibt sie in der Zeitzone des Browsers ohne „Uhr“, das PDF in deutscher
    Zeit wie alle Zeitpunkte der Protokolle („11.12.2026, 13:07 Uhr“)."""
    return re.sub(r"\d\d\.\d\d\.\d{4},? \d\d:\d\d(?: Uhr)?", "<Zeit>", text)


def _kopf_im_pdf(c, iid):
    """Der Text von Seite 1 des Lebenslaufs bis zur Überschrift „Artikel“ – dort stehen die Kästen."""
    from pypdf import PdfReader
    r = c.get(f"/materialablage/artikel/{iid}/lebenslauf.pdf")
    assert r.status_code == 200, r.status_code
    text = PdfReader(io.BytesIO(r.data)).pages[0].extract_text()
    return _ohne_zeit(_flach(text.split("\nArtikel\n")[0]))


def _banner(s, iid):
    """Die Banner der Artikelansicht als (Titel, Satz) – Titel ist die erste Zeile bis „ – “, der Satz der Rest."""
    s.oeffnen(f"/materialablage/artikel/{iid}")
    assert s.warte("!!document.querySelector('.mat-artikelkopf')", 15)
    texte = s.js("[...document.querySelectorAll('.mat-banner')].map(b => (b.querySelector('p') || b).textContent)")
    out = []
    for t in texte:
        t = _ohne_zeit(_flach(t))
        titel, _, satz = t.partition(" – ")
        out.append((titel, satz))
    return out


def test_browser():
    from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        ids = katalog_grund(u.adm)
        gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
        r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter Lager", "kind": "standort", "parent_id": gid})
        assert r.status_code == 201, r.get_json()
        lager = r.json["ordner"]["id"]
        neu = neuer_artikel(u.adm, ids["hms"], lager, serial_no="PLATZH-NEU")
        defekt = neuer_artikel(u.adm, ids["gurt"], lager, serial_no="PLATZH-MANGEL", manufactured_on="2025-01")
        r = rueckruf_anlegen(u.adm, ids["hms"], title="Platzhalter-Rückruf Schnapper", mail=False)
        assert r.status_code == 201, r.get_json()
        wart = u._anmelden(mail("materialwart"), PASSWORT)
        with post_mangel():                                          # Mails nur in eine Liste, nie hinaus
            assert mangel_melden(wart, defekt["id"], "Platzhalter-Mangel am Gurtband").status_code == 201
        s = u.seite("materialwart", angebot=False)
        for iid, erwartet in ((neu["id"], {"NEU", "RÜCKRUF: Platzhalter-Rückruf Schnapper"}),
                              (defekt["id"], {"MANGEL GEMELDET"})):
            banner = _banner(s, iid)
            kopf = _kopf_im_pdf(wart, iid)
            titel = [t for t, _ in banner]
            assert all(any(t.startswith(e) for t in titel) for e in erwartet), (titel, erwartet)
            stellen = []
            for t, satz in banner:
                assert t in kopf, (t, kopf)
                stellen.append(kopf.index(t))
                # Der Satz nach dem Gedankenstrich steht im Kasten (dort ohne Strich, groß begonnen).
                if satz:
                    assert satz.lower() in kopf.lower(), (satz, kopf)
            assert stellen == sorted(stellen), (titel, kopf)
            print(f"Artikel {iid}: {' | '.join(titel)}")
        assert "MANGEL GEMELDET am <Zeit> · von Übungskonto materialwart" in _kopf_im_pdf(wart, defekt["id"])
        s.schliessen()
    print("Hinweiskästen wie die Banner bestanden.")


if __name__ == "__main__":
    test_browser()
