"""UI/UX-Audit, Abschnitt PDF (11.12.2026) – DP-14: einheitliche Dateinamen aller Downloads.
python tests/test_ux_pdf_dateinamen.py  oder  pytest tests/test_ux_pdf_dateinamen.py

Jeder Download der Materialablage und der Strömipedia trägt seinen Namen nach einer Regel (services.dateiname und
services.anhang_kopf): Teile mit „_“, keine Leerzeichen, Gedankenstrich als „-“, Umlaute bleiben im filename* (UTF-8),
der einfache filename ist ASCII mit „ue“ statt „ü“. Geprüft an den Antworten selbst (Content-Disposition), nicht am
Quelltext. Alle Namen und Texte sind Platzhalter."""
import os
import re
import sys
import tempfile
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import H, _heute, nachweis_welt

ZEIT = r"\d{4}-\d{2}-\d{2}_\d{4}"


def kopf(r):
    """(Art, ASCII-Name, voller Name) aus der Content-Disposition einer Antwort – beide Namen müssen da sein."""
    cd = r.headers.get("Content-Disposition", "")
    m = re.fullmatch(r'(attachment|inline); filename="([^"]*)"; filename\*=UTF-8\'\'(\S+)', cd)
    assert m, cd
    art, ascii_name, voll = m.group(1), m.group(2), unquote(m.group(3))
    assert ascii_name.isascii() and " " not in ascii_name, cd
    assert " " not in voll and "–" not in voll and "—" not in voll and "__" not in voll, voll
    return art, ascii_name, voll


def test_materialablage():
    """Export, Protokolle als ZIP, Jahresbericht (PDF und CSV), Lebenslauf, festgeschriebenes Protokoll und Katalog."""
    with tempfile.TemporaryDirectory() as tmp:
        _, k, o, a = nachweis_welt(tmp)
        w, f = k["wart"], k["fuehrung"]
        jahr = _heute().year
        # Ordner „Fach 1 – Gurte“: der Gedankenstrich wird „-“, die Leerzeichen „_“.
        art, ascii_name, voll = kopf(w.get(f"/materialablage/export/{o['fach']}.csv"))
        assert art == "attachment" and re.fullmatch(rf"Artikel_Fach_1-Gurte_{ZEIT}\.csv", voll), voll
        assert ascii_name == voll
        art, _, voll = kopf(w.get(f"/materialablage/export/{o['fach']}-protokolle.zip"))
        assert art == "attachment" and re.fullmatch(rf"Protokolle_Fach_1-Gurte_{ZEIT}\.zip", voll), voll
        # Durchgang „Jahresprüfung Fach 1“: das „ü“ bleibt im vollen Namen, der Ersatz schreibt „ue“.
        art, ascii_name, voll = kopf(w.get(f"/materialablage/durchgang/{o['rid']}/protokolle.zip"))
        assert re.fullmatch(rf"Protokolle_Jahresprüfung_Fach_1_S-\d{{4}}-\d{{6}}_{ZEIT}\.zip", voll), voll
        assert ascii_name == voll.replace("ü", "ue"), (ascii_name, voll)
        # Jahresbericht der Gliederung „OG Übungsstadt“: PDF im Browser, CSV zum Speichern – „Prüfungen“ mit Umlaut.
        art, ascii_name, voll = kopf(w.get(f"/materialablage/ordner/{o['gid']}/bericht-{jahr}.pdf"))
        assert art == "inline" and re.fullmatch(rf"Jahresbericht_OG_Übungsstadt_{jahr}_{ZEIT}\.pdf", voll), voll
        assert ascii_name.startswith("Jahresbericht_OG_Uebungsstadt_"), ascii_name
        art, ascii_name, voll = kopf(w.get(f"/materialablage/export/{o['gid']}-pruefungen-{jahr}-mit-pruefern.csv"))
        assert art == "attachment" and re.fullmatch(
            rf"Prüfungen_OG_Übungsstadt_{jahr}-mit-pruefern_{ZEIT}\.csv", voll), voll
        assert ascii_name.startswith("Pruefungen_OG_Uebungsstadt_"), ascii_name
        # Lebenslauf: im Browser, mit Kennung.
        art, _, voll = kopf(f.get(f"/materialablage/artikel/{a['formel']['id']}/lebenslauf.pdf"))
        assert art == "inline" and re.fullmatch(
            rf"Lebenslauf_{a['formel']['inventory_no']}_{ZEIT}_L-\d{{4}}-\d{{6}}\.pdf", voll), voll
        # Festgeschriebenes Protokoll: Name wie bisher (Protokoll-ID und Inventarnummer), nur die Kopfzeile wie überall.
        art, ascii_name, voll = kopf(f.get(f"/materialablage/pruefung/{o['pid']}/pdf"))
        assert art == "inline" and re.fullmatch(rf"P-\d{{4}}-\d{{6}}_{a['formel']['inventory_no']}\.pdf", voll), voll
        # Katalog (Material-Verwaltung).
        art, _, voll = kopf(k["katalog"].get("/api/material/katalog/export"))
        assert art == "attachment" and re.fullmatch(rf"Katalog_{ZEIT}\.zip", voll), voll
    print("Dateinamen der Materialablage bestanden.")


def test_stroemipedia():
    """Markdown- und ZIP-Export einer Seite: „Platzhalter – Seite über Äpfel“ wird „Platzhalter-Seite_über_Äpfel“; der
    Content-Type nennt den Zeichensatz einmal. Die Namen IM ZIP bleiben, wie sie waren (Seitentitel ohne Pfadtrenner,
    api_wiki._export_name) – der Import liest den Titel aus dem Inhalt."""
    import io
    import zipfile
    with tempfile.TemporaryDirectory() as tmp:
        _, k, _, _ = nachweis_welt(tmp)
        adm = k["adm"]
        titel = "Platzhalter – Seite über Äpfel"
        r = adm.post("/api/wiki/pages", json={"title": titel, "content": f"# {titel}\n\nPlatzhaltertext."}, headers=H)
        assert r.status_code in (200, 201), r.get_json()
        pid = r.json["page"]["id"]
        r = adm.get(f"/api/wiki/pages/{pid}/export")
        assert r.status_code == 200 and r.headers["Content-Type"] == "text/markdown; charset=utf-8", r.headers["Content-Type"]
        art, ascii_name, voll = kopf(r)
        assert art == "attachment" and re.fullmatch(rf"Platzhalter-Seite_über_Äpfel_{ZEIT}\.md", voll), voll
        assert ascii_name.startswith("Platzhalter-Seite_ueber_Aepfel_"), ascii_name
        r = adm.get(f"/api/wiki/pages/{pid}/export?children=1")
        art, _, voll = kopf(r)
        assert art == "attachment" and re.fullmatch(rf"Platzhalter-Seite_über_Äpfel_{ZEIT}\.zip", voll), voll
        with zipfile.ZipFile(io.BytesIO(r.get_data())) as z:
            assert z.namelist() == ["Platzhalter _ Seite über Äpfel.md"], z.namelist()
    print("Dateinamen der Strömipedia bestanden.")


def test_dateiname():
    """Die Regel selbst an Grenzfällen: Pfadtrenner, Zeichen ohne Platz im Namen, nur Satzzeichen, sehr lang."""
    from app.material.services import anhang_kopf, dateiname
    assert dateiname("OG › Wache/Süd 🚒") == "OG_Wache_Süd"
    assert dateiname("Lager — Regal 3 (alt)") == "Lager-Regal_3_alt"
    assert dateiname("...") == "Export" and dateiname("", "seite") == "seite"
    assert len(dateiname("Platzhalter " * 30)) <= 120 and not dateiname("Platzhalter " * 30).endswith("_")
    assert anhang_kopf("Große_Öfen.csv") == ("attachment; filename=\"Grosse_Oefen.csv\"; "
                                             "filename*=UTF-8''Gro%C3%9Fe_%C3%96fen.csv")
    print("Dateiname bestanden.")


if __name__ == "__main__":
    test_materialablage()
    test_stroemipedia()
    test_dateiname()
    print("Alle Dateinamen-Tests bestanden.")
