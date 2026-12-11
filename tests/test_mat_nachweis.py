"""Nachweise – Prüf-, Sammel- und Set-Protokolle, Lebenslauf, Echtheit prüfen, QR-Ziel, Journal:
python tests/test_mat_nachweis.py  oder  pytest tests/test_mat_nachweis.py

Funktion „nachweis“ des Plans „Tests der Materialablage nach Funktion umbauen“ (Dienste pdf, protokoll, lebenslauf, qr,
stempel; Routen der Protokolle, des Lebenslaufs und der Seite „Echtheit prüfen“). Bis Dezember 2026 standen diese
Prüfungen in test_material.py (Journal, Prüfseite, Befundtabelle), test_material_lebenslauf_summe.py (Schritt 31),
test_material_pdf_umbruch.py, test_material_setprotokolle.py (Schritt 27), test_material_nach_merge.py (Kennung nach dem
Zurückspielen, HEAD und Bremse, Schritt 32), test_material_vor_merge.py (Schritt 30), test_material_export.py
(Lebenslauf), test_material_ueberblick.py (QR-Ziel), test_material_feinschliff.py („Artikel online“) und
test_material_uiux_u2.py (B10); die Herkunft steht an jedem Test. Was dort als Quelltext von pruefen.js, material.js
und pruefen.html geprüft wurde, steht als gerenderte Seite (test_pruefseite_texte) bzw. als Ablauf im Browser in
test_mat_pruefung_browser.py (Abschnitt 5, „Echtheit prüfen“).

  1. Prüfprotokoll: Befundtabelle ohne „kritisch“, QR „Artikel online“, Umbrüche (Abschluss auf neuer Seite, Tabellenkopf).
  2. Sammel- und Set-Protokolle: Verzeichnis und Artikelliste ohne Schusterjungen, Set-Protokolle beim Abschluss,
     Zwischenzeilen nach der Kette der Sets.
  3. Echtheit prüfen: Protokoll, Lebenslauf, Set-Protokoll – unverändert, verändert, Stempel fehlt, angehängt, fremd;
     Bremse; Link nur mit Zugang; Texte der Seite.
  4. Lebenslauf: Inhalt, PDF/A, Kennung L-<jahr>-<nr> mit Verzeichnis und Prüfsumme, je Jahr, nach dem Zurückspielen
     einer Sicherung nie doppelt, HEAD, Abrufbremse, deutsche Zeit, Kürzung des Journals.
  5. QR-Code: /m/<token> führt zum Artikel, der Hinweis steht schon im HTML.
  6. Journal: Einträge, unveränderlich, überdauert das Konto.
  7. Unveränderlich gegen SQL von Hand und Migration: Schritte 27, 30, 31, 32 (frisch = migriert, zweiter Lauf).

Die Tests auf dem neuesten Stand bauen auf nachweis_welt bzw. sets_welt (mat_welt.welt_kopie): Die Welt entsteht je
Prozess einmal und wird je Test kopiert (Entscheidung 12 des Plans); Migrationstests bauen unter bis_schritt frisch.
Alle Namen, Hersteller, Nummern und Texte hier sind Platzhalter und nur für den Test da."""
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (H, PDF, WURZEL, _flach, _heute, abgewiesen, befund_zeile, bis_schritt, endversion,  # noqa: E402
                      festschreiben, formular_neu, gliederung, jpeg, katalog_grund, mailfehler_einfuegen, make_app,
                      nachweis_welt, neuer_artikel, ohne_post, ordner, pdf_layout_seiten, pdf_rohtext, pdf_seiten,
                      protokoll_zeile, pruef_formulare, pruefung_festschreiben, punkte_von, roh, schema_objekte,
                      schema_unterschied, sets_abgeschlossen, sets_welt, sperren, starten, umgebung, versuch, zeilen,
                      zeilen_je_tabelle)
from mat_welt import durchgang  # noqa: E402
from mat_welt import CSP_PDF  # noqa: E402  (seit Phase 4 nur noch dort, Entscheidung 17)

API = "/api/material"


# --- Hilfen -------------------------------------------------------------------------------------------------------------

SHA = "0123456789abcdef" * 4


def _dokument(art, pid):
    return {"titel": art, "protokoll_id": pid, "festgeschrieben": "27.10.2026, 08:00 Uhr", "demo": False,
            "plattform": "beispiel.invalid", "pruefseite": "https://beispiel.invalid/pruefen", "art": art}


def _sammel(n):
    artikel = [{"nr": i, "inventarnummer": f"M-{i:06d}", "seriennummer": f"SN-PLATZHALTER-{i:04d}",
                "produkt_name": "Platzhalter-Produkt", "produkt_zusatz": "Platzhalter-Beschreibung",
                "ordner": "Platzhalter-Gliederung / Platzhalter-Lager", "zustand": "erledigt",
                "ergebnis": "einsatzbereit", "ergebnis_text": "einsatzbereit", "datum": "24.10.2026",
                "pruefer": "Platzhalter-Prüfer", "urkunde": "0000-0000", "protokoll_id": f"P-2026-9{i:05d}",
                "datei_sha256": SHA, "zwischen": [], "im_set": False}
               for i in range(1, n + 1)]
    return {"dokument": _dokument("Sammelprotokoll", "S-2026-900001"),
            "durchgang": {"titel": "Platzhalter-Durchgang", "ordner": "Platzhalter-Gliederung / Platzhalter-Lager",
                          "gliederung": "Platzhalter-Gliederung", "eroeffnet": "01.10.2026 von Platzhalter",
                          "abgeschlossen": "27.10.2026, 08:00 Uhr von Platzhalter", "abgebrochen": False},
            "set_info": None, "zaehlung": [{"text": "Artikel im Durchgang", "anzahl": n}, {"text": "geprüft", "anzahl": n}],
            "pruefer": [{"name": "Platzhalter-Prüfer", "urkunde": "0000-0000", "anzahl": n, "unterschrift": None}],
            "artikel": artikel, "ohne_protokoll": 0, "set_protokolle": []}


def _punkt(nr, notiz=""):
    return {"nr": nr, "text": f"Platzhalter-Prüfpunkt {nr}", "soll": "Ja", "befund": "ok",
            "befund_text": "in Ordnung", "wert": "Ja", "nummern": [], "foto_nr": None, "notiz": notiz, "unterschrift": None}


def _pruef(punkte, dokumente=()):
    return {"dokument": _dokument("Prüfprotokoll", "P-2026-900001"),
            "artikel": {"produkt_name": "Platzhalter-Produkt", "produkt_zusatz": "", "kategorie": "Platzhalter-Kategorie",
                        "seriennummer": "SN-PLATZHALTER", "seriennummer_vergeben": False, "inventarnummer": "M-000001",
                        "hersteller": "Platzhalter-Hersteller", "gliederung": "Platzhalter-Gliederung",
                        "ordner": "Platzhalter-Lager", "bild": None, "qr_svg": None},
            "pruefung": {"art": "Regelprüfung", "datum": "27.10.2026", "pruefer": "Platzhalter-Prüfer",
                         "urkunde": "0000-0000", "login": "pruefer@example.org", "formular": "Platzhalter-Formular",
                         "durchgang": "", "grund": "", "ergebnis": "einsatzbereit", "ergebnis_text": "einsatzbereit",
                         "naechste": "27.10.2027", "lebensdauer": "", "bemerkung": "Platzhalter-Bemerkung", "folge": "",
                         "berichtigt": None},
            "gruppen": [{"name": "Platzhalter-Gruppe", "punkte": punkte}], "maengel": 0, "fotos": [],
            "dokumente": list(dokumente), "anhaenge": [], "anhaenge_angefuegt": 0,
            "unterschrift": {"bild": None, "name": "Platzhalter-Prüfer", "urkunde": "0000-0000",
                             "login": "pruefer@example.org", "zeit": "27.10.2026, 08:00 Uhr"}}


def _seiten(app, tmp, vorlage, daten, name):
    from app.material.services import pdf
    with app.app_context():
        inhalt = pdf.rendern(vorlage, daten)
    pfad = os.path.join(tmp, name + ".pdf")
    with open(pfad, "wb") as f:
        f.write(inhalt)
    return pdf_layout_seiten(pfad)


def _zaehlen(seite, muster):
    return sum(1 for z in seite.splitlines() if re.match(muster, z))


def _befundtabelle(html):
    """Aus dem HTML eines Prüfprotokolls: Spaltenköpfe, Spalten (colgroup), Gruppenzeilen und je Befundzeile die
    Zellen als (Klassen, Inhalt), nach dem Text des Prüfpunkts."""
    import re
    tabelle = re.search(r'<table class="liste befunde[^"]*">(.*?)</table>', html, re.S).group(1)   # dazu ggf. „kurz“
    koepfe = re.findall(r"<th(?:\s[^>]*)?>(.*?)</th>", tabelle)
    spalten = re.findall(r"<col[ >]", tabelle)
    gruppen = re.findall(r'<tr class="gruppe"><td colspan="(\d+)">(.*?)</td></tr>', tabelle)
    zeilen = {}
    for klasse, inhalt in re.findall(r'<tr class="(befund[^"]*)">(.*?)</tr>', tabelle, re.S):
        zellen = [(re.search(r'class="([^"]*)"', attr).group(1) if "class=" in attr else "", z.strip())
                  for attr, z in re.findall(r"<td([^>]*)>(.*?)</td>", inhalt, re.S)]
        text = re.search(r'<span class="text">(.*?)</span>', zellen[1][1], re.S).group(1)
        zeilen[text] = {"klasse": klasse, "zellen": zellen}
    return koepfe, spalten, gruppen, zeilen


def _set_zeilen(t, rid):
    return {z["folder_id"]: z for z in zeilen(t.app, "SELECT * FROM mat_round_setprotokoll WHERE round_id = ? ORDER BY id",
                                               (rid,))}


def _datei(t, rel):
    with open(os.path.join(t.app.config["DATA_DIR"], rel), "rb") as fh:
        return fh.read()


def _zwischen(app, rid, wurzel=None):
    """Die Zwischenzeilen je Artikel (Inventarnummer → Liste der Texte) im Sammel- bzw. Set-Protokoll."""
    with app.test_request_context():
        from app import db
        from app.material.services import protokoll
        r = db.query("SELECT * FROM mat_round WHERE id = ?", (rid,), one=True)
        d = protokoll._sammelprotokoll(r, "X", r["locked_at"], wurzel=wurzel,
                                       haupt={"protokoll_id": "S", "ordner": "G"} if wurzel else None,
                                       je_set={z["folder_id"]: {"protokoll_id": z["protocol_id"], "kennung": z["id"]}
                                               for z in protokoll.set_protokolle(rid)})
        return [(a["inventarnummer"], a["zwischen"], a["im_set"]) for a in d["artikel"]]


KENNUNG = re.compile(r"L-(\d{4})-(\d{6})")


def _abruf(c, iid):
    r = c.get(f"/materialablage/artikel/{iid}/lebenslauf.pdf?stand=1")
    assert r.status_code == 200 and r.data[:4] == b"%PDF", r.status_code
    kennung = KENNUNG.search(r.headers["Content-Disposition"]).group(0)
    return r.data, kennung


def _zeilen(app):
    with app.app_context():
        from app import db
        return [dict(z) for z in db.query("SELECT * FROM mat_lebenslauf ORDER BY id")]


def _pruefen(c, daten, name="lebenslauf.pdf"):
    r = c.post("/api/material/pruefen", data={"datei": (io.BytesIO(daten), name)}, headers=H,
               content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    return r.json


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def _zaehlerdateien(app):
    ordner = os.path.join(app.config["DATA_DIR"], "pdf", "lebenslauf")
    return sorted(os.listdir(ordner)) if os.path.isdir(ordner) else []


def _dateien(wurzel):
    """Dateien unter wurzel – ohne die Zählerdatei der Lebensläufe (pdf/lebenslauf/<Kennung>, leer; seit der Liste nach
    dem Merge, test_material_nach_merge.py)."""
    return {os.path.join(d, n) for d, _, namen in os.walk(wurzel) for n in namen
            if os.path.basename(d) != "lebenslauf"}


def _zahlen(app):
    with app.app_context():
        from app import db
        return {t: db.query(f"SELECT COUNT(*) AS n FROM {t}", one=True)["n"] for t in ("mat_inspection", "mat_audit", "mat_round")}


def _bestand_mit_offenem(tmp, welt=sets_welt):
    """Abgeschlossener Durchgang mit Prüfungen (sets_abgeschlossen; welt=sets_welt kopiert sie schnell), dazu ein offener Prüfentwurf mit
    Anhang an einem nie geprüften Artikel, ein offener Durchgang und ein geprüfter Artikel."""
    t = welt(tmp)
    t.neu = neuer_artikel(t.w, t.ids["hms"], t.a, serial_no="NM-OFFEN")
    for iid in (t.d1["id"], t.neu["id"]):                    # festgeschrieben mit Anhang, dann ein Entwurf mit Anhang
        pr = starten(t.p, iid).json["pruefung"]
        r = t.p.post(f"{API}/pruefungen/{pr['id']}/anhaenge", headers=H, content_type="multipart/form-data",
                     data={"file": [(jpeg(), "scan.jpg")], "art": "foto", "titel": "Platzhalter-Scan"})
        assert r.status_code in (200, 201), r.get_json()
        if iid == t.d1["id"]:
            assert festschreiben(t.p, pr["id"], ergebnis="einsatzbereit").status_code == 200
    t.entwurf = pr["id"]
    t.offen_rid = durchgang(t.w, t.c, "Offener Platzhalter-Durchgang")
    return t


# --- 1. Prüfprotokoll (PDF) ---------------------------------------------------------------------------------------------

# Herkunft: test_material::test_befundtabelle_ohne_kritisch
def test_befundtabelle_ohne_kritisch():
    """Befundtabelle des Prüfprotokolls ohne die Spalte „kritisch“ (bis 03.11.2026 eine eigene schmale Spalte neben dem
    Prüfpunkt, seit dem Wunsch vom 19.10.2026; mit der Funktion entfallen). Geprüft am HTML der Vorlage (Kopf, fünf
    Spalten, Gruppenzeilen über alle Spalten, Legende nur „Mangel“) und am PDF (pdftotext -layout): kein „kritisch“,
    auch mit Mangel an einem Punkt, den das Formular noch als kritisch übergab, mit langem Text und über mehrere Seiten
    mit wiederholtem Tabellenkopf. Prüfpunkte erfunden, nur für den Test."""
    import re

    from app.material.services import pdf
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        gid, _ = gliederung(w)
        gesetzt = []
        original = pdf._setzen

        def mitschreiben(html):
            gesetzt.append(html)
            return original(html)

        def protokoll(pid, **d):
            """Festschreiben; liefert das HTML des Prüfprotokolls und den Text je Seite."""
            gesetzt.clear()
            pdf._setzen = mitschreiben
            try:
                r = festschreiben(p1, pid, **d)
            finally:
                pdf._setzen = original
            assert r.status_code == 200, r.get_json()
            html = [h for h in gesetzt if 'class="liste befunde' in h]      # dazu ggf. „kurz“ (Seitenumbruch)
            assert len(html) == 1, len(html)
            pfad = os.path.join(tmp, protokoll_zeile(app, pid)["pdf_path"])
            return html[0], pfad

        # 1. Gurt Alpha, Formular „Gurt spezifisch“: Gruppe „Band“ mit zwei Punkten (der erste kam mit „kritisch“),
        #    dahinter zwei Punkte ohne Gruppe. Mangel am ersten Punkt (mit Foto und Bemerkung).
        a = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{_heute().year - 2}-01")
        pr = starten(p1, a["id"]).json["pruefung"]
        pk = punkte_von(pr)
        url = f"/api/material/pruefungen/{pr['id']}/punkte"
        assert p1.put(f"{url}/{pk['Testpunkt Schnitt']}", json={"wert": "ja", "notiz": "Schnitt im Band"}).status_code == 200
        r = p1.post(f"{url}/{pk['Testpunkt Schnitt']}/foto", data={"file": (jpeg(), "m.jpg")}, headers=H,
                    content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        assert p1.put(f"{url}/{pk['Testpunkt Messwert']}", json={"wert": "3"}).status_code == 200
        html, pfad = protokoll(pr["id"], ergebnis="instandsetzen", grund="Schnitt im Band")
        koepfe, spalten, gruppen, zeilen = _befundtabelle(html)
        assert koepfe == ["Nr.", "Prüfpunkt", "Soll", "Befund", "Wert / Bemerkung"], koepfe
        assert len(spalten) == 5 and gruppen == [("5", "Band")], (spalten, gruppen)
        assert set(zeilen) == {"Testpunkt Schnitt", "Testpunkt Kennzeichnung", "Testpunkt Messwert", "Testpunkt Bemerkung"}
        for text, z in zeilen.items():
            assert len(z["zellen"]) == 5 and z["zellen"][2][0] != "krit", (text, z)
        assert "mangel" in zeilen["Testpunkt Schnitt"]["klasse"]
        assert "kritisch" not in html.lower() and 'class="krit' not in html and "c-krit" not in html
        legende = html[html.find('<div class="legende">'):]
        assert legende.startswith('<div class="legende"><span class="muster">Nr.</span> Mangel</div>'), legende[:300]
        # Im PDF: Kopf ohne „kritisch“, Soll direkt hinter dem Prüfpunkt.
        lay = pdf_layout_seiten(pfad)
        assert re.search(r"Nr\.\s+Prüfpunkt\s+Soll\s+Befund\s+Wert / Bemerkung", "\n".join(lay))
        assert re.search(r"Testpunkt Schnitt\s+Nein\s+Mangel\s+Ja$", befund_zeile(lay, "Testpunkt Schnitt"))
        assert re.search(r"Testpunkt Kennzeichnung\s+Ja\s+in Ordnung\s+Ja$", befund_zeile(lay, "Testpunkt Kennzeichnung"))
        text = _flach(" ".join(pdf_seiten(pfad)))
        assert "kritisch" not in text.lower() and "Nr. Mangel" in text

        # 2. Ein Formular über mehrere Seiten: zwei Gruppen, jeder dritte Punkt mit dem alten Feld „kritisch“, einer mit
        #    langem Text. Der Kopf wiederholt sich auf jeder Seite der Tabelle; nirgends steht „kritisch“.
        lang = ("Testpunkt 7 mit langem Text, der in der Spalte Prüfpunkt über mehrere Zeilen umbrechen muss – "
                "Platzhalter für eine ausführliche Prüfanweisung, nur für den Test. ") * 3
        punkte = [{"gruppe": "Testgruppe A" if i <= 20 else "Testgruppe B",
                   "text": lang.strip() if i == 7 else f"Testpunkt {i}", "art": "yesno", "soll": "nein",
                   "kritisch": i % 3 == 1} for i in range(1, 46)]
        fid = formular_neu(k["katalog"], {"produkt_id": ids["hms"]}, "HMS lang", punkte)
        r = k["katalog"].get(f"/api/material/formulare/{fid}")
        assert all("kritisch" not in x for x in r.json["formular"]["punkte"]), r.json["formular"]["punkte"][:2]
        b = neuer_artikel(w, ids["hms"], gid)
        pid = starten(p1, b["id"]).json["pruefung"]["id"]
        html, pfad = protokoll(pid, ergebnis="einsatzbereit")
        koepfe, spalten, gruppen, zeilen = _befundtabelle(html)
        assert gruppen == [("5", "Testgruppe A"), ("5", "Testgruppe B")] and len(zeilen) == 45, (gruppen, len(zeilen))
        assert "kritisch" not in html.lower() and 'class="legende"' not in html
        lay = pdf_layout_seiten(pfad)
        mit_tabelle = [s for s in lay if re.search(r"^\s*\d+\s+Testpunkt \d", s, re.M)]
        assert len(mit_tabelle) >= 2, len(mit_tabelle)
        for s in mit_tabelle:
            assert re.search(r"Nr\.\s+Prüfpunkt\s+Soll\s+Befund\s+Wert / Bemerkung", s), s[:600]
        for i, p in enumerate(punkte, 1):
            if i == 7:
                continue
            z = befund_zeile(lay, p["text"])
            assert re.search(p["text"] + r"\s+Nein\s+in Ordnung\s+Nein$", z), z
        z = befund_zeile(lay, "Testpunkt 7 mit langem Text,")
        assert re.search(r"\s+Nein\s+in Ordnung\s+Nein$", z), z
        assert "kritisch" not in _flach(" ".join(pdf_seiten(pfad))).lower()
    print("Befundtabelle ohne „kritisch“ im Prüfprotokoll bestanden.")


# Herkunft: test_material_feinschliff::test_protokoll_artikel_online
def test_protokoll_artikel_online():
    """T12: Der QR-Code neuer Prüfprotokolle heißt „Artikel online“ (er führt zur Artikelseite bzw. „Meine PSA“)."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        gid, _ = gliederung(k["wart"])
        a = neuer_artikel(k["wart"], ids["hms"], gid)
        pid = starten(k["pruefer"], a["id"]).json["pruefung"]["id"]
        assert festschreiben(k["pruefer"], pid, ergebnis="einsatzbereit").status_code == 200
        zeile = protokoll_zeile(app, pid)
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, zeile["pdf_path"]))))
        assert "Artikel online" in text and "Lebenslauf online" not in text, text[:600]
        # Für veraPDF (Browserprobe/Abschluss): eine Kopie, wenn ST_PDF_KOPIE gesetzt ist.
        ziel = os.environ.get("ST_PDF_KOPIE")
        if ziel:
            with open(os.path.join(tmp, zeile["pdf_path"]), "rb") as q, open(ziel, "wb") as z:
                z.write(q.read())
    print("Protokoll „Artikel online“ bestanden.")


# Herkunft: test_material_pdf_umbruch::test_pruefprotokoll_abschluss_auf_neuer_seite
def test_pruefprotokoll_abschluss_auf_neuer_seite():
    """Ergebnis, Bemerkung, Herstellerdokumente und Unterschrift ab einer neuen Seite und zusammen; die Spalten der
    Herstellerdokumente zerhacken weder Art noch Version noch Datum."""
    dokumente = [{"titel": f"Platzhalter-Dokument {i}", "art": "Konformitätserklärung",
                  "version": "ausgestellt 20.01.2025 (Musterort)", "gueltig_ab": "20.01.2025", "sha256": SHA,
                  "herkunft": "Produkt"} for i in (1, 2)]
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        for n in (3, 30):
            seiten = _seiten(app, tmp, "pruefprotokoll", _pruef([_punkt(i) for i in range(1, n + 1)], dokumente),
                             f"pruef-{n}")
            ergebnis = [i for i, s in enumerate(seiten) if re.search(r"^\s*Ergebnis\s*$", s, re.M)]
            assert len(ergebnis) == 1 and ergebnis[0] >= 1, (n, ergebnis)
            seite = seiten[ergebnis[0]]
            # Die Seite beginnt mit dem Abschluss: keine Befundzeile davor, Überschrift als erste Zeile nach dem Kopf.
            assert not re.search(r"Platzhalter-Prüfpunkt", seite), (n, seite[:400])
            zeilen = [z.strip() for z in seite.splitlines() if z.strip()]
            assert zeilen[1] == "Ergebnis", (n, zeilen[:3])
            for teil in ("Platzhalter-Bemerkung", "Herstellerdokumente am Prüftag", "Unterschrift", "Platzhalter-Dokument 2"):
                assert teil in seite, (n, teil)
            assert re.search(r"Konformitätserklärung\s+20\.01\.2025", seite), seite
            assert "ausgestellt 20.01.2025" in seite, seite
            for zerhackt in ("ausge-", "Konformitäts-", "20.01.20 ", "Konformitätser-"):
                assert zerhackt not in seite, (n, zerhackt)
    print("Prüfprotokoll: Abschluss auf neuer Seite bestanden.")


# Herkunft: test_material_pdf_umbruch::test_pruefprotokoll_lange_bemerkungen_mit_kopf
def test_pruefprotokoll_lange_bemerkungen_mit_kopf():
    """Befunde mit sehr langen Bemerkungen (unter der Grenze für umbrechende Zeilen): Jede Seite mit Befunden trägt den
    Tabellenkopf, die Überschrift „Befunde“ steht mit mindestens einem Prüfpunkt auf ihrer Seite."""
    notiz = "Platzhalter-Bemerkung mit langem Text. " * 25        # rund 1000 Zeichen je Zeile
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        seiten = _seiten(app, tmp, "pruefprotokoll", _pruef([_punkt(i, notiz) for i in range(1, 9)]), "pruef-lang")
        mit_punkt = [i for i, s in enumerate(seiten) if "Platzhalter-Prüfpunkt" in s]
        assert len(mit_punkt) >= 2, mit_punkt
        for i in mit_punkt:
            assert re.search(r"Prüfpunkt\s+Soll\s+Befund", seiten[i]), ("Tabellenkopf fehlt", i)
        kopf = [i for i, s in enumerate(seiten) if re.search(r"^\s*Befunde\s*$", s, re.M)]
        assert len(kopf) == 1 and kopf[0] in mit_punkt, (kopf, mit_punkt)
    print("Prüfprotokoll: lange Bemerkungen mit Tabellenkopf bestanden.")


# --- 2. Sammel- und Set-Protokolle --------------------------------------------------------------------------------------

# Herkunft: test_material_pdf_umbruch::test_sammelprotokoll_verzeichnis_und_artikelliste
def test_sammelprotokoll_verzeichnis_und_artikelliste():
    """Das Verzeichnis beginnt an verschiedenen Stellen der Seite – nie mit weniger als vier Zeilen unter der
    Überschrift, nie mit weniger als drei Zeilen allein am Ende; kurz (bis 20) ungeteilt."""
    verz = r"^\s*P-2026-9\d{5}\s"                  # Zeile des Verzeichnisses: beginnt mit der Protokoll-ID
    art = r"^\s*\d+\s+M-\d{6}\s"                     # Zeile der Artikelliste: Nr. und Inventarnummer
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        for n in (6, 12, 18, 20, 22, 26, 30, 34, 38):
            seiten = _seiten(app, tmp, "sammelprotokoll", _sammel(n), f"sammel-{n}")
            mit_v = [i for i, s in enumerate(seiten) if _zaehlen(s, verz)]
            kopf = [i for i, s in enumerate(seiten) if "Verzeichnis der Einzelprotokolle" in s]
            assert len(kopf) == 1 and kopf[0] == mit_v[0], (n, kopf, mit_v)
            je_seite = [_zaehlen(seiten[i], verz) for i in mit_v]
            assert sum(je_seite) == n, (n, je_seite)
            if n <= 20:
                assert len(mit_v) == 1, ("kurzes Verzeichnis geteilt", n, je_seite)
            assert je_seite[0] >= min(4, n), ("Anfang", n, je_seite)
            assert len(je_seite) == 1 or je_seite[-1] >= 3, ("Ende", n, je_seite)
            a_seite = [_zaehlen(s, art) for s in seiten if _zaehlen(s, art)]
            assert sum(a_seite) == n, (n, a_seite)
            assert len(a_seite) == 1 or a_seite[-1] >= 3, ("Ende der Artikelliste", n, a_seite)
    print("Sammelprotokoll: Umbrüche im Verzeichnis und in der Artikelliste bestanden.")


# Herkunft: test_material_setprotokolle::test_abschluss
def test_set_protokolle():
    """1 S + 3 T, Inhalt je PDF nach F1 b, Nummern T-<jahr>-<nr>, Prüfer je Set, Haupt-PDF mit Zwischenzeilen und
    Verzeichnis, Journal, Antwort der Schnittstelle."""
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = sets_welt(tmp)
        s = _set_zeilen(t, t.rid)
        assert set(s) == {t.a, t.b, t.c}, s
        assert (s[t.a]["artikel"], s[t.b]["artikel"], s[t.c]["artikel"]) == (4, 1, 1)
        jahr = s[t.a]["protocol_id"].split("-")[1]
        assert [z["protocol_id"] for z in sorted(s.values(), key=lambda z: z["id"])] == \
            [f"T-{jahr}-{n:06d}" for n in (1, 2, 3)]
        runde = zeilen(t.app, "SELECT * FROM mat_round WHERE id = ?", (t.rid,))[0]
        for z in s.values():
            daten = _datei(t, z["pdf_path"])
            assert hashlib.sha256(daten).hexdigest() == z["file_sha256"]
        text_a = pdf_rohtext(_datei(t, s[t.a]["pdf_path"]))
        for x in (t.a1, t.a2, t.b1, t.a4):
            assert x["inventory_no"] in text_a, x["inventory_no"]
        for x in (t.c1, t.l1, t.d1, t.a3):
            assert x["inventory_no"] not in text_a, x["inventory_no"]
        flach = " ".join(text_a.split())
        assert f"Teil von Sammelprotokoll {runde['protocol_id']}" in flach and "Prüfer in diesem Set" in flach, flach[:600]
        assert "Artikel im Set" in flach and "Set Rucksack A" in flach
        # Innere Sets haben in A eine Zwischenzeile mit ihrem Protokoll.
        assert f"Beutel B · 1 Artikel · Set-Protokoll {s[t.b]['protocol_id']}" in flach, flach
        text_b = " ".join(pdf_rohtext(_datei(t, s[t.b]["pdf_path"])).split())
        assert t.b1["inventory_no"] in text_b and t.a1["inventory_no"] not in text_b
        # Haupt-PDF: alle Artikel, Zwischenzeilen, Verzeichnis der Set-Protokolle mit SHA-256.
        haupt = " ".join(pdf_rohtext(_datei(t, runde["pdf_path"])).split())
        for x in (t.a1, t.a2, t.b1, t.c1, t.l1, t.d1, t.a3, t.a4):
            assert x["inventory_no"] in haupt, x["inventory_no"]
        assert "Set-Protokolle dieses Durchgangs" in haupt
        for z in s.values():
            assert z["protocol_id"] in haupt and z["file_sha256"][:20] in haupt.replace(" ", ""), z["protocol_id"]
        assert "Kiste D · 1 Artikel · kein Set-Protokoll (nichts geprüft)" in haupt, haupt
        # Zusammenhängend: die Zeilen des Sets A (mit Tasche und B) stehen hintereinander.
        pos = sorted((haupt.index(x["inventory_no"]), x["inventory_no"]) for x in (t.a1, t.a2, t.b1, t.a4, t.c1, t.l1))
        block = [nr for _, nr in pos]
        a_nrn = {x["inventory_no"] for x in (t.a1, t.a2, t.b1, t.a4)}
        innen = [i for i, nr in enumerate(block) if nr in a_nrn]
        assert innen == list(range(innen[0], innen[0] + 4)), block
        # Journal und Schnittstelle.
        j = zeilen(t.app, "SELECT after_json FROM mat_audit WHERE entity = 'round' AND entity_id = ? "
                          "AND action = 'festgeschrieben'", (t.rid,))
        nachher = json.loads(j[0]["after_json"])
        assert {x["protocol_id"] for x in nachher["set_protokolle"]} == {z["protocol_id"] for z in s.values()}
        assert len(t.antwort["set_protokolle"]) == 3
        d = t.w.get(f"{API}/durchgaenge/{t.rid}").json["durchgang"]
        x = next(x for x in d["set_protokolle"] if x["folder_id"] == t.a)
        assert x["artikel"] == 4 and x["ordner_sichtbar"] is True and x["protokoll"]["id"] == s[t.a]["protocol_id"]
        assert x["protokoll"]["url"] == f"/materialablage/durchgang/{t.rid}/set/{s[t.a]['id']}.pdf"
        assert t.w.get(x["protokoll"]["url"]).status_code == 200
    print("Abschluss mit Set-Protokollen bestanden.")


# Herkunft: test_material_setprotokolle::test_zwischenzeilen
def test_zwischenzeilen():
    """Ablauf B1 = Browser 1: Zwischenzeilen nach der ganzen Kette der Sets. Proben b3/b4 der Ablaufprüfung (Set nur mit
    innerem Set, erster Artikel im inneren Set über einen Unterordner, Artikel ohne Set nach einem Set-Block, dasselbe im
    Set-Protokoll des äußeren Sets) und der Fall aus Browser S-2.png (Artikel nach einem inneren Set); „n Artikel“ zählt
    genau die Zeilen darunter."""
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p = k["wart"], k["pruefer"]
        g, _ = gliederung(k["adm"], "OG Zeilen")
        f1 = ordner(w, g, "Fahrzeug 1", "fahrzeug")
        rr = ordner(w, f1, "Rucksack R", "set")
        rb = ordner(w, rr, "Beutel RB", "set")
        f2 = ordner(w, g, "Fahrzeug 2", "fahrzeug")
        a = ordner(w, g, "Rucksack A", "set")
        t1 = ordner(w, a, "Tasche1", "sonstiges")
        y = ordner(w, t1, "Beutel Y", "set")
        t2 = ordner(w, a, "Tasche2", "sonstiges")
        kk = ordner(w, g, "Kiste K", "set")
        ee = ordner(w, kk, "Etui E", "set")
        n = {name: neuer_artikel(w, ids["hms"], fid, serial_no=f"ZZ-{name}")["inventory_no"] for name, fid in
             (("r1", rr), ("rb1", rb), ("f2", f2), ("y1", y), ("t2", t2), ("e1", ee))}
        nach_nr = {v: k_ for k_, v in n.items()}
        rid = w.post(f"{API}/durchgaenge", json={"folder_id": g, "titel": "Platzhalter Zeilen"}).json["durchgang"]["id"]
        for iid in [x["item_id"] for x in zeilen(app, "SELECT item_id FROM mat_round_item WHERE round_id = ?", (rid,))]:
            pruefung_festschreiben(p, iid, rid)
        assert w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={}).status_code == 200
        t = {z["folder_id"]: z["protocol_id"] for z in zeilen(app, "SELECT folder_id, protocol_id FROM "
                                                              "mat_round_setprotokoll WHERE round_id = ?", (rid,))}
        assert set(t) == {rr, rb, a, y, kk, ee}
        G = "OG Zeilen"
        erwartet = [
            ("r1", [f"Set {G} / Fahrzeug 1 / Rucksack R · 1 Artikel, im ganzen Set 2 · Set-Protokoll {t[rr]}"], True),
            ("rb1", [f"Set {G} / Fahrzeug 1 / Rucksack R / Beutel RB · 1 Artikel · Set-Protokoll {t[rb]}"], True),
            # Browser S-2.png: der Artikel nach dem inneren Set steht nicht mehr unter dessen Zwischenzeile.
            ("f2", [f"Außerhalb von Sets · {G} / Fahrzeug 2 · 1 Artikel"], False),
            # b4: Kiste K hat nur das innere Set – trotzdem eine Zeile mit ihrem Set-Protokoll, vor der inneren.
            ("e1", [f"Set {G} / Kiste K · im ganzen Set 1 Artikel · Set-Protokoll {t[kk]}",
                    f"Set {G} / Kiste K / Etui E · 1 Artikel · Set-Protokoll {t[ee]}"], True),
            # b3: der erste Artikel von A liegt über Tasche1 im inneren Set Y – A steht davor, nicht dahinter.
            ("y1", [f"Set {G} / Rucksack A · im ganzen Set 2 Artikel · Set-Protokoll {t[a]}",
                    f"Set {G} / Rucksack A / Tasche1 / Beutel Y · 1 Artikel · Set-Protokoll {t[y]}"], True),
            ("t2", [f"Set {G} / Rucksack A (Fortsetzung) · 1 Artikel"], True),
        ]
        assert [(nach_nr[x], z, i) for x, z, i in _zwischen(app, rid)] == erwartet
        # Set-Protokoll von A: A ist die äußerste Ebene – nach Y „Rucksack A (Fortsetzung)“, nicht unter Y.
        assert [(nach_nr[x], z, i) for x, z, i in _zwischen(app, rid, a)] == [
            ("y1", [f"Set {G} / Rucksack A / Tasche1 / Beutel Y · 1 Artikel · Set-Protokoll {t[y]}"], True),
            ("t2", [f"Set {G} / Rucksack A (Fortsetzung) · 1 Artikel"], False)]
        assert [(nach_nr[x], z) for x, z, _ in _zwischen(app, rid, rr)] == [
            ("r1", []), ("rb1", [f"Set {G} / Fahrzeug 1 / Rucksack R / Beutel RB · 1 Artikel · Set-Protokoll {t[rb]}"])]
        # So steht es auch im PDF.
        pfad = zeilen(app, "SELECT pdf_path FROM mat_round WHERE id = ?", (rid,))[0]["pdf_path"]
        with open(os.path.join(tmp, pfad), "rb") as fh:
            haupt = " ".join(pdf_rohtext(fh.read()).split())
        for _, texte, _ in erwartet:
            for text in texte:
                assert text in haupt, text
        assert haupt.index(f"Set {G} / Kiste K · im ganzen") < haupt.index(f"Set {G} / Kiste K / Etui E")
        # Ein Durchgang direkt auf dem Set A: A als äußerste Ebene, wie im Set-Protokoll.
        rid2 = w.post(f"{API}/durchgaenge", json={"folder_id": a, "titel": "Platzhalter A"}).json["durchgang"]["id"]
        for name in ("y1", "t2"):
            iid = zeilen(app, "SELECT id FROM mat_item WHERE inventory_no = ?", (n[name],))[0]["id"]
            pruefung_festschreiben(p, iid, rid2)
        assert w.post(f"{API}/durchgaenge/{rid2}/abschliessen", json={}).status_code == 200
        assert [(nach_nr[x], z) for x, z, _ in _zwischen(app, rid2)][1] == \
            ("t2", [f"Set {G} / Rucksack A (Fortsetzung) · 1 Artikel"])
    print("Zwischenzeilen bestanden.")


# --- 3. Echtheit prüfen -------------------------------------------------------------------------------------------------

# Herkunft: test_material::test_pruefseite
def test_pruefseite_protokoll():
    """/materialablage/pruefen meldet das Original als unverändert und eine um ein Byte geänderte Kopie als verändert –
    ohne Anmeldung und ohne Personendaten."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        gid, _ = gliederung(w)
        a = neuer_artikel(w, ids["hms"], gid)
        pid = starten(p1, a["id"]).json["pruefung"]["id"]
        assert festschreiben(p1, pid, ergebnis="einsatzbereit").status_code == 200
        zeile = protokoll_zeile(app, pid)
        with open(os.path.join(tmp, zeile["pdf_path"]), "rb") as fh:
            original = fh.read()
        n = zeile["pdf_hashed_bytes"]
        anon = app.test_client()
        assert anon.get("/materialablage/pruefen").status_code == 200

        def pruefen(daten, c=anon):
            r = c.post("/api/material/pruefen", data={"datei": (io.BytesIO(daten), "protokoll.pdf")}, headers=H,
                       content_type="multipart/form-data")
            assert r.status_code == 200, r.get_json()
            return r.json

        e = pruefen(original)
        assert e["ergebnis"] == "unveraendert" and e["protokoll_id"] == zeile["protocol_id"], e
        # Keine Personendaten: nur Ergebnis, Protokoll-ID, Art und ein Hinweis.
        assert set(e) <= {"ergebnis", "protokoll_id", "art", "hinweis"}, e
        assert "pruefer" not in json.dumps(e) and "1012" not in json.dumps(e)
        # Ein Byte im Protokoll geändert → verändert.
        kopie = bytearray(original)
        kopie[n // 2] ^= 1
        e = pruefen(bytes(kopie))
        assert e["ergebnis"] == "veraendert" and e["protokoll_id"] == zeile["protocol_id"], e
        # Ein Byte hinter den ersten N geändert: Inhalt intakt, Datei trotzdem nicht die ausgegebene.
        kopie = bytearray(original)
        kopie[-5] ^= 1
        e = pruefen(bytes(kopie))
        assert e["ergebnis"] == "veraendert" and f"ersten {n} Bytes" in e["hinweis"], e
        # Ohne Stempel (nur die ersten N Bytes) ebenso.
        e = pruefen(original[:n])
        assert e["ergebnis"] == "veraendert" and "Stempel" in e["hinweis"], e
        # Ein fremdes PDF ist kein Protokoll von strömis.de.
        assert pruefen(PDF)["ergebnis"] == "unbekannt"
        # Angemeldet mit Zugang zum Modul: dazu der Weg zum Vorgang.
        assert pruefen(original, k["fuehrung"])["link"] == f"/materialablage/pruefung/{pid}"
        assert "link" not in pruefen(original, k["nutzer"])
        r = anon.post("/api/material/pruefen", data={}, headers=H, content_type="multipart/form-data")
        assert r.status_code == 400
        # Gebremst: zu viele Prüfungen in einer Viertelstunde von einer Adresse.
        codes = [anon.post("/api/material/pruefen", data={"datei": (io.BytesIO(PDF), "x.pdf")}, headers=H,
                           content_type="multipart/form-data").status_code for _ in range(25)]
        assert 429 in codes, codes
    print("Prüfseitentest bestanden.")


# Herkunft: test_material_lebenslauf_summe::test_pruefseite
def test_pruefseite_lebenslauf():
    """Unverändert, Stempel fehlt, angehängt, Inhalt verändert, fremde Datei, Kennung mit falscher Summe – ohne
    Inventarnummer; den Link zum Artikel bekommt nur, wer ihn sehen darf."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        w, inv = k["wart"], a["lager"]["inventory_no"]
        daten, kennung = _abruf(w, a["lager"]["id"])
        (z,) = _zeilen(app)
        n = z["pdf_hashed_bytes"]
        anon = app.test_client()
        r = _pruefen(anon, daten)
        assert set(r) == {"ergebnis", "protokoll_id", "art", "hinweis", "stand"}, r
        assert (r["ergebnis"], r["protokoll_id"], r["art"]) == ("unveraendert", kennung, "Lebenslauf"), r
        assert re.fullmatch(r"\d\d\.\d\d\.\d{4}, \d\d:\d\d Uhr", r["stand"]) and "Byte für Byte der Lebenslauf" in r["hinweis"]
        assert inv not in str(r) and "Auszug" not in str(r) and "festgeschrieben" not in str(r)
        # Angemeldet mit Leserecht: Link zum Artikel; ohne Zugang zum Modul keiner.
        r = _pruefen(w, daten)
        assert r["link"] == f"/materialablage/artikel/{a['lager']['id']}", r
        assert "link" not in _pruefen(k["nutzer"], daten)
        # Stempel fehlt (nur die ersten N Bytes).
        r = _pruefen(anon, daten[:n])
        assert (r["ergebnis"], r["protokoll_id"]) == ("veraendert", kennung) and "Stempel fehlt" in r["hinweis"], r
        # Angehängt: der Lebenslauf selbst unverändert, danach etwas dazu.
        r = _pruefen(anon, daten + b"\n% angehaengt\n%%EOF\n")
        assert (r["ergebnis"], r["protokoll_id"]) == ("veraendert", kennung), r
        assert f"Die ersten {n} Bytes (der Lebenslauf selbst) sind unverändert" in r["hinweis"], r
        # Inhalt verändert: ein Byte innerhalb der ersten N Bytes.
        i = n // 2
        r = _pruefen(anon, daten[:i] + bytes([daten[i] ^ 1]) + daten[i + 1:])
        assert (r["ergebnis"], r["protokoll_id"]) == ("veraendert", kennung), r
        assert r["hinweis"] == "Der Inhalt des Lebenslaufs wurde verändert – die Prüfsumme stimmt nicht mehr.", r
        # Fremde Datei.
        r = _pruefen(anon, b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n")
        assert r["ergebnis"] == "unbekannt" and r["protokoll_id"] is None and "kein Lebenslauf" in r["hinweis"], r
        # Kennung mit falscher Summe bzw. falscher Länge, erfundene Kennung: verrät nichts.
        for kommentar in (f"%Stroemis-Lebenslauf {kennung} N={n} SHA-256={'0' * 64}",
                          f"%Stroemis-Lebenslauf {kennung} N={n + 1} SHA-256={z['pdf_sha256']}",
                          f"%Stroemis-Protokoll {kennung} N={n} SHA-256={'1' * 64}",
                          f"%Stroemis-Lebenslauf L-{_heute().year}-000999 N={n} SHA-256={z['pdf_sha256']}"):
            r = _pruefen(anon, b"%PDF-1.4\n% Platzhalter\n%%EOF\n" + kommentar.encode() + b"\n%%EOF\n")
            assert r["ergebnis"] == "unbekannt" and r["protokoll_id"] is None and "L-" not in str(r), (kommentar, r)
        # Ein Lebenslauf eines später gelöschten Artikels (ohne Prüfung) bleibt erkennbar – ohne Link.
        neu, kennung_neu = _abruf(w, a["textil"]["id"])
        assert w.delete(f"/api/material/artikel/{a['textil']['id']}", headers=H).status_code == 200
        r = _pruefen(w, neu)
        assert (r["ergebnis"], r["protokoll_id"]) == ("unveraendert", kennung_neu) and "link" not in r, r
        # Protokolle unverändert erkannt (Gegenprobe).
        with app.app_context():
            from app import db
            from app.material.services import protokoll
            p = db.query("SELECT protocol_id, pdf_path FROM mat_inspection WHERE id = ?", (o["pid"],), one=True)
            with open(protokoll.voller_pfad(p["pdf_path"]), "rb") as fh:
                pdf = fh.read()
        r = _pruefen(anon, pdf)
        assert (r["ergebnis"], r["protokoll_id"], r["art"]) == ("unveraendert", p["protocol_id"], "Prüfprotokoll"), r
        assert "stand" not in r and r["hinweis"] == "Die Datei ist Byte für Byte das festgeschriebene Protokoll."
    print("Prüfseite bestanden.")


# Herkunft: test_material_setprotokolle::test_pruefseite_und_ablage
def test_pruefseite_set_und_ablage():
    """Prüfseite erkennt T (unverändert, verändert); _nummern_schuetzen hebt den Zähler der Tabelle; verwaiste_beiseite
    lässt T-Dateien liegen."""
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = sets_welt(tmp)
        z = _set_zeilen(t, t.rid)[t.a]
        original = _datei(t, z["pdf_path"])
        anon = t.app.test_client()

        def pruefen_(daten):
            r = anon.post(f"{API}/pruefen", data={"datei": (io.BytesIO(daten), "protokoll.pdf")}, headers=H,
                          content_type="multipart/form-data")
            assert r.status_code == 200, r.get_json()
            return r.json
        e = pruefen_(original)
        assert e == {"ergebnis": "unveraendert", "protokoll_id": z["protocol_id"], "art": "Set-Protokoll",
                     "hinweis": e["hinweis"]}, e
        kopie = bytearray(original)
        kopie[len(kopie) // 3] ^= 1
        e = pruefen_(bytes(kopie))
        assert e["ergebnis"] == "veraendert" and e["protokoll_id"] == z["protocol_id"], e
        # Zähler zurückgesetzt (Sicherung zurückgespielt) → der Start hebt ihn; die Dateien bleiben liegen.
        conn = sqlite3.connect(t.app.config["DB_PATH"])
        with conn:
            conn.execute("UPDATE sqlite_sequence SET seq = 0 WHERE name = 'mat_round_setprotokoll'")
        conn.close()
        with t.app.app_context():
            from app import db
            from app.material.services import protokoll
            protokoll.verwaiste_beiseite(db.get_db())
        assert zeilen(t.app, "SELECT seq FROM sqlite_sequence WHERE name = 'mat_round_setprotokoll'")[0]["seq"] == 3
        assert _datei(t, z["pdf_path"]) == original
        assert not os.path.isdir(os.path.join(tmp, "pdf", "verwaist"))
    print("Prüfseite und Ablage bestanden.")


# Herkunft: test_material_nach_merge::test_pruefseite_texte (Seite) und test_material_uiux_u2::test_b10_echtheit_pruefen
# (Vorlage pruefen.html → hier die gerenderte Seite). Die Teile aus pruefen.js und material.js (kein Toast, „Nicht geprüft“,
# Knopf „Echtheit prüfen“ auf „Prüfungen“, kein „Prüfseite“) prüft der Ablauf echtheit_pruefen in test_mat_pruefung_browser.py.
def test_pruefseite_texte():
    """Titel und Überschrift seit UI/UX vor dem Merge (B10) „Echtheit prüfen“; Ablagefläche und „Prüfen“ oben, die
    Erklärung und das Nachrechnen zugeklappt dahinter; Hinweis auf Lebensläufe ohne Kennung."""
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        r = app.test_client().get("/materialablage/pruefen")
        assert r.status_code == 200
        assert "<title>Echtheit prüfen – Materialablage – strömis.de</title>" in r.text
        assert "<h1>Echtheit prüfen</h1>" in r.text
        assert "<summary>Wie funktioniert das?</summary>" in r.text and "<summary>Selbst nachrechnen</summary>" in r.text
        assert r.text.index('id="pr-form"') < r.text.index("Wie funktioniert das?") < r.text.index("head -c N")
        text = " ".join(r.text.split())
        assert "bevor sie eine Kennung (L-…) bekamen, tragen keine Prüfsumme – sie werden hier nicht erkannt." in text
    print("Seite „Echtheit prüfen“ bestanden.")


# --- 4. Lebenslauf ------------------------------------------------------------------------------------------------------


# Herkunft: test_material_export::test_lebenslauf
def test_lebenslauf():
    from pypdf import PdfReader
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        f = k["fuehrung"]
        p, b, s = protokoll_zeile(app, o["pid"]), protokoll_zeile(app, o["ber"]), protokoll_zeile(app, rid=o["rid"])
        vorher, zahlen = _dateien(os.path.join(tmp, "pdf")), _zahlen(app)
        r = f.get(f"/materialablage/artikel/{a['formel']['id']}/lebenslauf.pdf")
        assert r.status_code == 200 and r.mimetype == "application/pdf" and r.data.startswith(b"%PDF"), r.status_code
        cd = r.headers["Content-Disposition"]
        assert cd.startswith("inline") and re.search(
            rf"Lebenslauf_{a['formel']['inventory_no']}_{_heute().isoformat()}_\d{{4}}_L-{_heute().year}-\d{{6}}\.pdf", cd), cd
        assert "no-store" in r.headers["Cache-Control"] and r.headers["Content-Security-Policy"] == CSP_PDF
        # Kein Protokoll: keine neue Datei unter DATA_DIR/pdf, keine Zeile in mat_inspection, kein Journaleintrag (die Zeile
        # in mat_lebenslauf prüft test_material_lebenslauf_summe.py).
        assert _dateien(os.path.join(tmp, "pdf")) == vorher and _zahlen(app) == zahlen
        pfad = os.path.join(tmp, "lebenslauf.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        seiten = pdf_seiten(pfad)
        text = _flach(" ".join(seiten))
        for wert in (a["formel"]["inventory_no"], p["protocol_id"], b["protocol_id"], s["protocol_id"], "Kennung L-",
                     "Lebenslauf", "Testwerk HMS Beta", "Jahresprüfung Fach 1", "Bemerkung vergessen", "Nachgetragen",
                     "Urkunde 1012-4711", "zweite Zeile äöüß", "angelegt", "geprüft"):
            assert wert in text, (wert, text[:1500])
        # Prüfsummen der Protokolldateien in voller Länge; älteste Prüfung zuerst, die Berichtigung dahinter.
        ohne_leer = text.replace(" ", "")
        assert p["file_sha256"] in ohne_leer and b["file_sha256"] in ohne_leer and s["file_sha256"] in ohne_leer
        assert text.index(f"Protokoll {p['protocol_id']}") < text.index(f"Protokoll {b['protocol_id']}"), text[:2000]
        # Kein Protokoll: keine Unterschrift, keine Protokoll-Kennung im Kopf, kein „festgeschrieben“ (Nachtrag des Nutzers
        # vom 27.10.2026); eigener Fuß mit Kennung und der Prüfsummen-Stempel auf jeder Seite (Schritt 31).
        assert "Unterschrift" not in text and "Prüfnachweis" not in text and "nicht festgeschrieben" not in text
        kennung = re.search(r"L-\d{4}-\d{6}", cd).group(0)
        assert all(f"Lebenslauf {a['formel']['inventory_no']} · {kennung} · Stand" in _flach(x)
                   and f"Lebenslauf {kennung} · SHA-256 (erste" in _flach(x) for x in seiten), seiten[0][-400:]
        leser = PdfReader(pfad)
        assert leser.metadata.get("/Keywords", "").startswith("strömis-lebenslauf"), leser.metadata
        assert "protokoll" not in leser.metadata.get("/Keywords", "")
        # PDF/A-3b wie die Protokolle (die Kennung steht in den XMP-Metadaten; geprüft mit veraPDF, siehe Notizen).
        xmp = leser.trailer["/Root"]["/Metadata"].get_object().get_data()
        assert b'pdfaid:part="3"' in xmp and b'pdfaid:conformance="B"' in xmp, xmp[:600]
        # Ausgesondert: Aussonderungsnachweis mit Protokoll und Grund; gesperrt: Sperrgrund und Herkunft.
        aus = protokoll_zeile(app, o["aus"])
        r = f.get(f"/materialablage/artikel/{a['weg']['id']}/lebenslauf.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        text = _flach(" ".join(pdf_seiten(pfad)))
        assert "AUSGESONDERT" in text and aus["protocol_id"] in text and "Bei Übung weg" in text and "Verlust" in text, text[:1200]
        r = f.get(f"/materialablage/artikel/{a['gesperrt']['id']}/lebenslauf.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        text = _flach(" ".join(pdf_seiten(pfad)))
        assert "GESPERRT" in text and "Riss am Schnapper" in text and "Fahrzeug GW-Wasserrettung" in text, text[:1200]
        # Ohne Prüfung: ein kurzer Lebenslauf mit Hinweis.
        r = f.get(f"/materialablage/artikel/{a['lager']['id']}/lebenslauf.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        text = _flach(" ".join(pdf_seiten(pfad)))
        assert "noch keine abgeschlossene Prüfung" in text and "Eingangsprüfung ausstehend" in text, text[:1200]
        assert _dateien(os.path.join(tmp, "pdf")) == vorher and _zahlen(app) == zahlen
    print("Lebenslauftest bestanden.")


# Herkunft: test_material_export::test_review_lieferung4
def test_lebenslauf_ausnahme_und_kuerzung():
    """Befunde aus dem Review: Das Datum einer Ausnahme im Durchgang steht in deutscher Zeit (nicht als UTC-Datum),
    und „die ältesten fehlen“ erscheint nur, wenn das Journal wirklich mehr Einträge hat, als der Lebenslauf aufnimmt."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w = k["wart"]
        gid, _ = gliederung(w)
        a = neuer_artikel(w, ids["hms"], gid)
        rid = w.post("/api/material/durchgaenge", json={"folder_id": gid, "titel": "Nachtschicht"}).json["durchgang"]["id"]
        r = w.post(f"/api/material/durchgaenge/{rid}/ausnehmen", json={"item_id": a["id"], "grund": "nicht auffindbar"}, headers=H)
        assert r.status_code == 200, r.get_json()
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        conn.execute("UPDATE mat_round_item SET excluded_at = '2026-01-15T23:30:00+00:00' WHERE round_id = ?", (rid,))
        conn.commit()
        conn.close()
        r = w.get(f"/materialablage/artikel/{a['id']}/lebenslauf.pdf")
        pfad = os.path.join(tmp, "ll.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        text = " ".join(" ".join(pdf_seiten(pfad)).split())
        assert "16.01.2026" in text and "15.01.2026" not in text, text[:1500]
        for bemerkung in ("erste", "zweite"):                     # Journal: angelegt plus zwei Änderungen
            assert w.put(f"/api/material/artikel/{a['id']}", json={"notes": bemerkung}).status_code == 200
        # Genau so viele Journaleinträge, wie der Lebenslauf aufnimmt: nichts fehlt.
        from app.material.services import lebenslauf
        with app.app_context():
            from app import db
            n = db.query("SELECT COUNT(*) AS n FROM mat_audit WHERE entity = 'item' AND entity_id = ?", (a["id"],), one=True)["n"]
            alt = lebenslauf.JOURNAL_MAX
            try:
                lebenslauf.JOURNAL_MAX = n
                d = lebenslauf.daten(a["id"])
                assert not d["ereignisse_gekuerzt"] and len(d["ereignisse"]) == n, (n, d["ereignisse_gekuerzt"])
                lebenslauf.JOURNAL_MAX = n - 1
                d = lebenslauf.daten(a["id"])
                assert d["ereignisse_gekuerzt"] and len(d["ereignisse"]) == n - 1, (n, d["ereignisse_gekuerzt"])
                assert d["ereignisse"][0]["aktion"] != "angelegt"      # der älteste („angelegt“) fällt weg
            finally:
                lebenslauf.JOURNAL_MAX = alt
    print("Review-Befunde Lieferung 4 (Export) bestanden.")


# Herkunft: test_material_lebenslauf_summe::test_abruf_und_verzeichnis
def test_lebenslauf_kennung_und_verzeichnis():
    """Ein Abruf – genau eine Zeile mit den Prüfsummen der ausgelieferten Datei; zwei Abrufe – zwei Kennungen. Stempel,
    Kopf und Fuß auf jeder Seite, kein „nicht festgeschrieben“; die ersten N Bytes rechnen nach."""
    from pypdf import PdfReader
    from app.material.services import stempel
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        w, iid, inv = k["wart"], a["lager"]["id"], a["lager"]["inventory_no"]
        # Mehrere Seiten: Ereignisse im Journal.
        for n in range(45):
            assert w.put(f"/api/material/artikel/{iid}", json={"notes": f"Platzhalter-Notiz {n} " + "x" * 60}).status_code == 200
        assert _zeilen(app) == []
        daten, kennung = _abruf(w, iid)
        jahr = str(_heute().year)
        assert kennung == f"L-{jahr}-000001", kennung
        (z,) = _zeilen(app)
        assert set(z) == {"id", "kennung", "inventory_no", "stand", "pdf_sha256", "pdf_hashed_bytes", "file_sha256"}, z
        assert (z["kennung"], z["inventory_no"]) == (kennung, inv)
        assert z["file_sha256"] == hashlib.sha256(daten).hexdigest()
        n = z["pdf_hashed_bytes"]
        assert 0 < n < len(daten) and z["pdf_sha256"] == hashlib.sha256(daten[:n]).hexdigest()
        assert stempel.kennung_lesen(daten) == (kennung, n, z["pdf_sha256"])
        assert f"%Stroemis-Lebenslauf {kennung} N={n}".encode() in daten
        pfad = os.path.join(tmp, "ll.pdf")
        with open(pfad, "wb") as fh:
            fh.write(daten)
        seiten = pdf_seiten(pfad)
        assert len(seiten) >= 2, len(seiten)
        for s in map(_flach, seiten):
            assert f"Lebenslauf {inv} · {kennung} · Stand" in s, s[-500:]
            assert f"Lebenslauf {kennung} · SHA-256 (erste {n} Bytes): {z['pdf_sha256']}" in s.replace("- ", "-"), s[-500:]
            assert f"nachrechnen: head -c {n} datei.pdf | sha256sum" in s and "/materialablage/pruefen" in s, s[-500:]
            assert "nicht festgeschrieben" not in s and "Auszug" not in s, s[-500:]
        text = _flach(" ".join(seiten))
        assert f"Kennung {kennung}" in text and f"Dieser Lebenslauf ({kennung}, Stand" in text, text[:800]
        assert "und die genannten Protokolle lassen sich mit ihrer Prüfsumme prüfen" in text, text[-600:]
        leser = PdfReader(pfad)
        assert kennung in leser.metadata.get("/Keywords", ""), leser.metadata
        xmp = leser.trailer["/Root"]["/Metadata"].get_object().get_data()
        assert b'pdfaid:part="3"' in xmp and b'pdfaid:conformance="B"' in xmp
        # Zweiter Abruf: neue Kennung, neue Zeile, andere Datei (Stand und Kennung im Inhalt). Kein Konto in der Zeile.
        daten2, kennung2 = _abruf(k["fuehrung"], iid)
        assert kennung2 == f"L-{jahr}-000002" and daten2 != daten
        assert [z["kennung"] for z in _zeilen(app)] == [kennung, kennung2]
        # Ohne Zugang zum Modul: kein Lebenslauf, keine Zeile.
        assert k["nutzer"].get(f"/materialablage/artikel/{iid}/lebenslauf.pdf").status_code == 403
        assert len(_zeilen(app)) == 2
    print("Abruf und Verzeichnis bestanden.")


# Herkunft: test_material_lebenslauf_summe::test_kennung_je_jahr
def test_kennung_je_jahr():
    """Fortlaufend je Jahr (deutsche Zeit); ein vergebener, nie verzeichneter Abruf hinterlässt eine Lücke; der Zähler
    folgt der höchsten verzeichneten Nummer, falls er fehlt."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        with app.app_context():
            from app import db
            from app.material.services import lebenslauf
            assert lebenslauf.kennung_vergeben("2027-06-01T10:00:00+00:00") == "L-2027-000001"
            # 31.12. 23:30 UTC ist in Deutschland schon der 1.1.
            assert lebenslauf.kennung_vergeben("2027-12-31T23:30:00+00:00") == "L-2028-000001"
            assert lebenslauf.kennung_vergeben("2027-03-01T10:00:00+00:00") == "L-2027-000002"
        jahr = _heute().year
        _, k1 = _abruf(k["wart"], a["lager"]["id"])
        with app.app_context():
            assert lebenslauf.kennung_vergeben(db.now()) == f"L-{jahr}-000002"        # reserviert, nie verzeichnet
        _, k3 = _abruf(k["wart"], a["lager"]["id"])
        assert (k1, k3) == (f"L-{jahr}-000001", f"L-{jahr}-000003")
        with app.app_context():
            db.execute("DELETE FROM mat_meta WHERE schluessel = ?", (f"lebenslauf_zaehler_{jahr}",))
        _, k4 = _abruf(k["wart"], a["lager"]["id"])
        assert k4 == f"L-{jahr}-000004", k4
        with app.app_context():
            from app.material.services import pdf
            zeilen = lebenslauf.stempel_zeilen("L-2026-000001", 99_999_999, "0" * 64)
            assert all(len(z) + len("dev.") <= pdf.STEMPEL_ZEICHEN for z in zeilen), [len(z) for z in zeilen]
    print("Kennung je Jahr bestanden.")


# Herkunft: test_material_nach_merge::test_kennung_nach_zurueckspielen
def test_kennung_nach_zurueckspielen():
    """Abruf → Sicherung → zwei Abrufe → Sicherung zurück (Datenbank ersetzt, pdf/ nur ergänzt, wie README
    „Zurückspielen“) → der nächste Abruf bekommt eine neue Nummer, keine schon ausgegebene. Ohne Zählerdatei gäbe es die
    Kennung ein zweites Mal (Gegenprobe)."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        w, iid = k["wart"], a["lager"]["id"]
        _, k1 = _abruf(w, iid)
        jahr = k1.split("-")[1]
        assert k1 == f"L-{jahr}-000001" and _zaehlerdateien(app) == [k1]
        pfad = os.path.join(tmp, "stroemis.db")
        sicherung = os.path.join(tmp, "sicherung.db")
        quelle = sqlite3.connect(pfad)
        ziel = sqlite3.connect(sicherung)
        quelle.backup(ziel)
        quelle.close()
        ziel.close()
        _, k2 = _abruf(w, iid)
        _, k3 = _abruf(w, a["formel"]["id"])
        assert (k2, k3) == (f"L-{jahr}-000002", f"L-{jahr}-000003") and _zaehlerdateien(app) == [k3]

        def zurueckspielen():
            quelle = sqlite3.connect(sicherung)
            ziel = sqlite3.connect(pfad)
            quelle.backup(ziel)
            quelle.close()
            ziel.close()
        zurueckspielen()
        # rsync ~/data.bak/pdf/ data/pdf/ ergänzt: Die Zählerdatei aus der Sicherung liegt danach neben der neueren.
        open(os.path.join(tmp, "pdf", "lebenslauf", k1), "w").close()
        assert [z["kennung"] for z in _zeilen(app)] == [k1]
        _, k4 = _abruf(w, iid)
        assert k4 == f"L-{jahr}-000004", k4
        assert _zaehlerdateien(app) == [k4]
        # Gegenprobe: ohne Zählerdatei vergäbe die zurückgespielte Datenbank 000002 noch einmal.
        zurueckspielen()
        os.remove(os.path.join(tmp, "pdf", "lebenslauf", k4))
        _, k5 = _abruf(w, iid)
        assert k5 == f"L-{jahr}-000002", k5
        # Je Jahr eine Datei; ein anderes Jahr lässt die Datei dieses Jahres stehen.
        with app.app_context():
            from app.material.services import lebenslauf
            assert lebenslauf.kennung_vergeben("2031-06-01T10:00:00+00:00") == "L-2031-000001"
        assert _zaehlerdateien(app) == sorted([k5, "L-2031-000001"])
        # Ist die Ablage nicht beschreibbar, geht der Abruf trotzdem (Warnung im Log).
        os.chmod(os.path.join(tmp, "pdf", "lebenslauf"), 0o500)
        try:
            _, k6 = _abruf(w, iid)
            assert k6 == f"L-{jahr}-000003", k6
        finally:
            os.chmod(os.path.join(tmp, "pdf", "lebenslauf"), 0o700)
    readme = " ".join(lies("README.md").split())
    assert "pdf/lebenslauf/" in readme and "Kennung eines ausgegebenen Lebenslaufs wird nicht noch einmal vergeben" in readme
    print("Kennung nach dem Zurückspielen bestanden.")


# Herkunft: test_material_nach_merge::test_head_und_bremse
def test_lebenslauf_head_und_bremse():
    """HEAD: nach der Rechteprüfung nur Kopfzeilen (keine Kennung, keine Zeile, kein Zähler); ohne Recht wie GET.
    Bremse je Konto: über der Grenze 429 mit Klartext und Retry-After, keine Zeile; ein anderes Konto ruft weiter ab."""
    from app.material import routes_export
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        w, iid = k["wart"], a["lager"]["id"]
        r = w.head(f"/materialablage/artikel/{iid}/lebenslauf.pdf?stand=1")
        assert r.status_code == 200 and r.mimetype == "application/pdf" and r.data == b"", (r.status_code, r.data[:20])
        assert "no-store" in r.headers["Cache-Control"] and "Content-Disposition" not in r.headers, dict(r.headers)
        # Set-Cookie ausgenommen: das zufällige Sitzungscookie enthielt gelegentlich „L-“ (Suite bed771b, 27.10.2026).
        assert not any("L-" in v for kopf, v in r.headers if kopf != "Set-Cookie"), dict(r.headers)
        assert _zeilen(app) == [] and _zaehlerdateien(app) == []
        with app.app_context():
            from app import db
            assert not db.query("SELECT 1 FROM mat_meta WHERE schluessel LIKE 'lebenslauf_zaehler_%'")
        assert k["nutzer"].head(f"/materialablage/artikel/{iid}/lebenslauf.pdf").status_code == 403
        assert w.head("/materialablage/artikel/999999/lebenslauf.pdf").status_code == 404
        # Bremse (Grenze für den Test auf 2 gesenkt).
        alt = routes_export.LEBENSLAUF_JE_VIERTELSTUNDE
        routes_export.LEBENSLAUF_JE_VIERTELSTUNDE = 2
        try:
            _abruf(w, iid)
            _abruf(w, iid)
            r = w.get(f"/materialablage/artikel/{iid}/lebenslauf.pdf")
            assert r.status_code == 429 and r.headers["Retry-After"] == "900", r.status_code
            assert "sehr viele Lebensläufe abgerufen" in r.text and "Viertelstunde" in r.text, r.text[:500]
            assert len(_zeilen(app)) == 2
            # HEAD zählt nicht und wird nicht gebremst; ein anderes Konto ruft weiter ab.
            assert w.head(f"/materialablage/artikel/{iid}/lebenslauf.pdf").status_code == 200
            _abruf(k["fuehrung"], iid)
            assert len(_zeilen(app)) == 3
            # Abgewiesenes (fremd, ohne Recht) zählt nicht: Die Führungskraft hat einen Abruf frei.
            assert k["nutzer"].get(f"/materialablage/artikel/{iid}/lebenslauf.pdf").status_code == 403
            _abruf(k["fuehrung"], iid)
            assert k["fuehrung"].get(f"/materialablage/artikel/{iid}/lebenslauf.pdf").status_code == 429
        finally:
            routes_export.LEBENSLAUF_JE_VIERTELSTUNDE = alt
    print("HEAD und Bremse bestanden.")


# --- 5. QR-Code ---------------------------------------------------------------------------------------------------------

# Herkunft: test_material_ueberblick::test_qr_ausgesondert
def test_qr_ausgesondert():
    """/m/<token> führt zum richtigen Artikel; ist er ausgesondert (oder gesperrt, am Lebensende), steht das schon
    im HTML der Seite – vor material.js – und die Schnittstelle meldet den Status."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, p1, f = k["wart"], k["pruefer"], k["fuehrung"]
        h = _heute()
        gid, system = gliederung(w)
        a = neuer_artikel(w, ids["hms"], gid)
        b = neuer_artikel(w, ids["hms"], gid)
        alt = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{h.year - 11}-01")

        def token(x):
            return x["qr_adresse"].rsplit("/", 1)[1]

        def seite_ueber_qr(x):
            r = f.get(f"/m/{token(x)}")
            assert r.status_code == 302 and urlparse(r.headers["Location"]).path == f"/materialablage/artikel/{x['id']}", r.headers
            r = f.get(r.headers["Location"])
            assert r.status_code == 200
            return r.get_data(as_text=True)

        # Im Dienst: kein Hinweis.
        assert "mat-banner" not in seite_ueber_qr(b)
        # Gesperrt: Hinweis mit Grund; Lebensdauer erreicht: ebenso.
        sperren(p1, a["id"])
        html = seite_ueber_qr(a)
        assert 'class="mat-banner s-gesperrt"' in html and f"– {a['inventory_no']} nicht verwenden" in html, html[-900:]
        assert "Rückruf: Testsperre" in html
        assert 'class="mat-banner s-lebensdauer"' in seite_ueber_qr(alt)
        # Ausgesondert: Weiterleitung zum richtigen Artikel, der Hinweis prominent in #mat-inhalt (material.js ersetzt
        # ihn beim Zeichnen durch die Ansicht mit eigenem Banner), die Schnittstelle meldet „ausgesondert“.
        # Seit Schritt 28 sondert der Materialwart erst nach einer Prüfung aus („instandsetzen“ am gesperrten Artikel).
        pruef_formulare(k["katalog"], ids)
        pr = starten(p1, a["id"]).json["pruefung"]
        assert festschreiben(p1, pr["id"], ergebnis="instandsetzen", grund="Platzhalter").status_code == 200
        r = w.post(f"/api/material/artikel/{a['id']}/aussondern", json={"grund": "irreparabel"})
        assert r.status_code == 200, r.get_json()
        html = seite_ueber_qr(a)
        assert re.search(r'<div id="mat-inhalt"><p class="mat-banner s-ausgesondert" role="alert">AUSGESONDERT – '
                         + re.escape(a["inventory_no"]) + " ist außer Dienst und darf nicht mehr verwendet werden.</p>", html), \
            html[-900:]
        x = f.get(f"/api/material/artikel/{a['id']}").json["artikel"]
        assert x["status"] == "ausgesondert" and x["folder_id"] == system["ausgesondert"], x
        assert "mat-banner" not in seite_ueber_qr(b)
        # Unbekanntes Token: 404. Ohne Anmeldung: zur Anmeldung, danach zurück zum Token. Ohne Zugang: 403, kein Hinweis.
        assert f.get("/m/GibtEsNicht-0000").status_code == 404
        r = app.test_client().get(f"/m/{token(a)}")
        ziel = urlparse(r.headers["Location"])
        assert r.status_code == 302 and ziel.path == "/login" and parse_qs(ziel.query)["next"] == [f"/m/{token(a)}"], r.headers
        assert k["nutzer"].get(f"/m/{token(a)}").status_code == 403
        r = k["nutzer"].get(f"/materialablage/artikel/{a['id']}")
        assert r.status_code == 403 and "AUSGESONDERT" not in r.get_data(as_text=True)
        r = app.test_client().get(f"/materialablage/artikel/{a['id']}")
        assert r.status_code == 302 and "AUSGESONDERT" not in r.get_data(as_text=True)
    print("QR-Ziel ausgesondert bestanden.")


# --- 6. Journal ---------------------------------------------------------------------------------------------------------

# Herkunft: test_material::test_journal
def test_journal():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w = k["wart"]
        gid, _ = gliederung(w)
        r = w.post("/api/material/artikel", json={"product_id": ids["hms"], "folder_id": gid, "notes": "Neu"})
        iid = r.json["artikel"]["id"]
        assert k["katalog"].put(f"/api/material/produkte/{ids['hms']}", json={"model": "HMS Beta 2", "norm": "EN 362:2004"}).status_code == 200
        assert w.put(f"/api/material/artikel/{iid}", json={"notes": "Geändert", "serial_no": "HB7-9"}).status_code == 200
        p = k["fuehrung"].get(f"/api/material/produkte/{ids['hms']}").json["produkt"]
        e = [j for j in p["journal"] if j["action"] == "geaendert"][0]
        assert e["vorher"] == {"model": "HMS Beta", "norm": ""} and e["nachher"] == {"model": "HMS Beta 2", "norm": "EN 362:2004"}, e
        assert e["user_name"] == "katalog"
        a = k["fuehrung"].get(f"/api/material/artikel/{iid}").json["artikel"]
        aktionen = [(j["entity"], j["action"]) for j in a["journal"]]
        assert ("item", "angelegt") in aktionen and ("item", "geaendert") in aktionen and ("product", "geaendert") in aktionen, aktionen
        e = [j for j in a["journal"] if j["entity"] == "item" and j["action"] == "geaendert"][0]
        assert e["vorher"]["notes"] == "Neu" and e["nachher"]["notes"] == "Geändert"
        assert e["vorher"]["serial_no"] == "STR-000001" and e["nachher"]["serial_no"] == "HB7-9"
        assert e["nachher"]["serial_generated"] == 0 and e["user_name"] == "wart"
        # Eine Änderung ohne Unterschied schreibt keinen Eintrag.
        vorher = len(k["fuehrung"].get(f"/api/material/artikel/{iid}").json["artikel"]["journal"])
        assert w.put(f"/api/material/artikel/{iid}", json={"notes": "Geändert"}).status_code == 200
        assert len(k["fuehrung"].get(f"/api/material/artikel/{iid}").json["artikel"]["journal"]) == vorher
        # Das Journal ist unveränderlich – auch direkt in der Datenbank.
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        for sql in ("UPDATE mat_audit SET action = 'x'", "DELETE FROM mat_audit"):
            try:
                conn.execute(sql)
                raise AssertionError(sql + " ging durch")
            except sqlite3.IntegrityError as exc:
                assert "unveränderlich" in str(exc)
        conn.rollback()
        conn.close()
        # Ein gelöschtes Konto nimmt seine Einträge nicht mit – der Name bleibt stehen.
        wart_id = [u for u in k["adm"].get("/api/admin/users").json["users"] if u["email"] == "wart@example.org"][0]["id"]
        assert k["adm"].delete(f"/api/admin/users/{wart_id}", headers=H).status_code == 200
        a = k["fuehrung"].get(f"/api/material/artikel/{iid}").json["artikel"]
        assert "wart" in {j["user_name"] for j in a["journal"]}
    print("Journaltest bestanden.")


# --- 7. Unveränderlich: Trigger und Migration ---------------------------------------------------------------------------

# Herkunft: test_material_lebenslauf_summe::test_trigger
def test_lebenslauf_trigger():
    """Unveränderlich auch gegen SQL von Hand: kein UPDATE (auch über rowid), kein DELETE, kein INSERT OR REPLACE bzw.
    UPSERT über Kennung oder Zeile – mit und ohne recursive_triggers/Fremdschlüssel. Neue Zeilen gehen."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        _abruf(k["wart"], a["lager"]["id"])
        _abruf(k["wart"], a["formel"]["id"])
        pfad = os.path.join(tmp, "stroemis.db")
        spalten = "kennung, inventory_no, stand, pdf_sha256, pdf_hashed_bytes, file_sha256"
        verboten = [
            "UPDATE mat_lebenslauf SET kennung = 'L-2026-999999' WHERE id = 1",
            "UPDATE mat_lebenslauf SET id = 900000 WHERE id = 1",
            "UPDATE mat_lebenslauf SET rowid = rowid + 900000",
            "UPDATE mat_lebenslauf SET stand = '2020-01-01T00:00:00+00:00'",
            "UPDATE mat_lebenslauf SET file_sha256 = pdf_sha256",
            "UPDATE mat_lebenslauf SET inventory_no = 'M-999999'",
            "DELETE FROM mat_lebenslauf",
            "DELETE FROM mat_lebenslauf WHERE id = 2",
            f"INSERT OR REPLACE INTO mat_lebenslauf ({spalten}) SELECT kennung, 'M-999999', stand, pdf_sha256, "
            "pdf_hashed_bytes, file_sha256 FROM mat_lebenslauf WHERE id = 1",
            f"REPLACE INTO mat_lebenslauf (id, {spalten}) SELECT id, 'L-2026-888888', 'M-999999', stand, pdf_sha256, "
            "pdf_hashed_bytes, file_sha256 FROM mat_lebenslauf WHERE id = 1",
            f"INSERT INTO mat_lebenslauf ({spalten}) SELECT kennung, inventory_no, '2020-01-01', pdf_sha256, "
            "pdf_hashed_bytes, file_sha256 FROM mat_lebenslauf WHERE id = 1 ON CONFLICT(kennung) DO UPDATE SET stand = "
            "excluded.stand",
            f"INSERT INTO mat_lebenslauf ({spalten}) VALUES ('P-2026-000001', 'M-1', '2026', 'a', 1, 'b')",
        ]
        for fk, rek in ((True, True), (False, False), (True, False), (False, True)):
            for sql in verboten:
                fehler = versuch(pfad, sql, fk=fk, rekursiv=rek)
                assert fehler and fehler != "nichts geändert", (fk, rek, sql, fehler)
        assert versuch(pfad, f"INSERT INTO mat_lebenslauf ({spalten}) VALUES ('L-2026-777777', 'M-1', '2026', 'a', 1, "
                              "'b')") is None
    print("Trigger bestanden.")


# Herkunft: test_material_setprotokolle::test_schritt_27
def test_schritt_27():
    """Frisch: Tabelle, Index, Trigger. 26 → 27: die Tabelle kommt dazu, sonst nichts; zweiter Lauf ändert nichts; frisch
    = migriert. Trigger: Einfügen nur beim Festschreiben eines regulär abgeschlossenen Durchgangs, nie ändern, löschen
    oder ersetzen."""
    from app.material import models
    with tempfile.TemporaryDirectory() as frisch:
        make_app(frisch)
        schema_frisch = schema_objekte(os.path.join(frisch, "stroemis.db"))
    assert ("table", "mat_round_setprotokoll") in schema_frisch
    for name in ("mat_setprotokoll_neu", "mat_setprotokoll_aendern", "mat_setprotokoll_loeschen"):
        assert ("trigger", name) in schema_frisch, name
    with tempfile.TemporaryDirectory() as tmp:
        bis_schritt(26)(make_app, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "26"
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_round_setprotokoll'").fetchone()
        conn.close()
        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        schema = schema_objekte(pfad)
        assert schema == schema_frisch, schema_unterschied(schema, schema_frisch)
        conn = sqlite3.connect(pfad)
        conn.execute("BEGIN")
        n = conn.total_changes
        models._schritt_27(conn)
        assert conn.total_changes == n
        conn.rollback()
        conn.close()
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = sets_welt(tmp)
        offen = durchgang(t.w, t.c, "Platzhalter offen")
        z = _set_zeilen(t, t.rid)[t.a]
        conn = roh(t.app)
        try:
            text = "Set-Protokoll entsteht nur"
            einfuegen = ("INSERT INTO mat_round_setprotokoll (round_id, folder_id, ordner, artikel, protocol_id, locked_at, "
                         "pdf_path, pdf_sha256, pdf_hashed_bytes, file_sha256) VALUES (?, ?, 'x', 1, ?, 'x', 'x', 'x', 1, 'x')")
            abgewiesen(conn, einfuegen, (offen, t.c, "T-2099-000099"), text)
            abgewiesen(conn, einfuegen, (t.rid, t.e, "T-2099-000098"), text)          # schon festgeschrieben
            abgewiesen(conn, "UPDATE mat_round_setprotokoll SET artikel = 9 WHERE id = ?", (z["id"],), text)
            abgewiesen(conn, "DELETE FROM mat_round_setprotokoll WHERE id = ?", (z["id"],), text)
            abgewiesen(conn, "INSERT OR REPLACE INTO mat_round_setprotokoll (id, round_id, folder_id, ordner, artikel, "
                       "protocol_id, locked_at, pdf_path, pdf_sha256, pdf_hashed_bytes, file_sha256) VALUES "
                       "(?, ?, ?, 'x', 1, 'T-2099-000097', 'x', 'x', 'x', 1, 'x')", (z["id"], t.rid, t.a), text)
        finally:
            conn.close()
        # Ordner löschen: ein Set mit Set-Protokoll bleibt (409), auch leer.
        r = t.w.post(f"{API}/artikel/verschieben", json={"ids": [t.c1["id"]], "folder_id": t.lager})
        assert r.status_code == 200, r.get_json()
        assert t.w.delete(f"{API}/durchgaenge/{offen}", headers=H).status_code == 200
        r = t.w.delete(f"{API}/ordner/{t.c}", headers=H)
        assert r.status_code == 409 and "Set-Protokolle" in r.json["error"], r.get_json()
        assert t.w.delete(f"{API}/ordner/{t.e}", headers=H).status_code == 200      # ohne Protokoll geht es
    print("Schritt 27 bestanden.")


# Herkunft: test_material_vor_merge::test_schritt_30_trigger
def test_schritt_30_trigger():
    """Befund 1 der Sicherheitsprüfung vor dem Merge: jede Änderung der Kennung festgeschriebener Nachweise (auch über
    rowid), Kontoverweise nur auf NULL, kein INSERT OR REPLACE im Journal – mit der Verbindung der App und mit der
    Vorgabe des sqlite3-Werkzeugs. Was die App selbst tut (Konto löschen setzt Verweise auf NULL), geht weiter."""
    with tempfile.TemporaryDirectory() as tmp:
        t = sets_welt(tmp)                                      # abgeschlossener Durchgang mit Prüfungen und Set-Protokollen
        pr = starten(t.p, t.d1["id"]).json["pruefung"]
        r = t.p.post(f"{API}/pruefungen/{pr['id']}/anhaenge", headers=H, content_type="multipart/form-data",
                     data={"file": [(jpeg(), "scan.jpg")], "art": "foto", "titel": "Platzhalter-Scan"})
        assert r.status_code in (200, 201), r.get_json()
        assert festschreiben(t.p, pr["id"], ergebnis="einsatzbereit").status_code == 200
        r = t.w.post(f"{API}/artikel/{t.a1['id']}/mangel", headers=H, json={"beschreibung": "Platzhalter-Mangel"})
        assert r.status_code in (200, 201), r.get_json()
        mailfehler_einfuegen(t.app, "k-platzhalter")
        r = t.p.post(f"{API}/artikel/{t.a2['id']}/antrag", json={"serial_no": "SP-NEU", "begruendung": "Platzhalter"})
        assert r.status_code == 201, r.get_json()
        pfad = os.path.join(tmp, "stroemis.db")
        c = sqlite3.connect(pfad)
        eins = lambda sql: c.execute(sql).fetchone()[0]                                        # noqa: E731
        fest = eins("SELECT id FROM mat_inspection WHERE locked_at IS NOT NULL AND id IN "
                    "(SELECT inspection_id FROM mat_inspection_attachment) ORDER BY id LIMIT 1")
        letzte = eins("SELECT MAX(id) FROM mat_inspection WHERE completed_at IS NOT NULL")
        geprueft = eins("SELECT item_id FROM mat_inspection WHERE completed_at IS NOT NULL ORDER BY id LIMIT 1")
        anderes = eins("SELECT MAX(id) FROM users")
        assert eins(f"SELECT COUNT(*) FROM mat_round WHERE id = {t.rid} AND closed_on IS NOT NULL") == 1
        assert eins("SELECT COUNT(*) FROM mat_round_setprotokoll") > 0 and eins("SELECT COUNT(*) FROM mat_defect_report")
        assert eins(f"SELECT COUNT(*) FROM mat_round_item WHERE round_id = {t.rid} AND excluded_by IS NOT NULL")
        c.close()
        neu = "rowid + 900000"
        kennung = [
            f"UPDATE mat_inspection SET id = 900000 WHERE id = {letzte}",
            f"UPDATE mat_inspection SET rowid = {neu} WHERE id = {fest}",
            "UPDATE mat_audit SET id = 900000 WHERE id = (SELECT MIN(id) FROM mat_audit)",
            f"UPDATE mat_audit SET rowid = {neu} WHERE id = (SELECT MIN(id) FROM mat_audit)",
            f"UPDATE mat_inspection_attachment SET rowid = {neu} WHERE inspection_id = {fest}",
            f"UPDATE mat_inspection_attachment SET id = 900000 WHERE inspection_id = {fest}",
            f"UPDATE mat_inspection_result SET rowid = {neu} WHERE inspection_id = {fest}",
            f"UPDATE mat_defect_report SET rowid = {neu}",
            f"UPDATE mat_round SET rowid = {neu} WHERE id = {t.rid}",
            f"UPDATE mat_round_item SET rowid = {neu} WHERE round_id = {t.rid}",
            f"UPDATE mat_round_setprotokoll SET rowid = {neu}",
            f"UPDATE mat_item_change SET rowid = {neu}",
            f"UPDATE mat_mail_fehler SET rowid = {neu}",
            f"UPDATE mat_item SET rowid = {neu} WHERE id = {geprueft}",
            f"UPDATE mat_product SET rowid = {neu} WHERE id = {t.ids['hms']}",
            # Kontoverweise und Prüfpunkt: nur auf NULL
            f"UPDATE mat_audit SET user_id = {anderes} WHERE id = (SELECT MIN(id) FROM mat_audit WHERE user_id IS NOT NULL "
            f"AND user_id <> {anderes})",
            f"UPDATE mat_round SET opened_by = {anderes} WHERE id = {t.rid}",
            f"UPDATE mat_round SET closed_by = {anderes} WHERE id = {t.rid}",
            f"UPDATE mat_inspection_attachment SET uploaded_by = {anderes} WHERE inspection_id = {fest}",
            f"UPDATE mat_inspection_result SET checklist_item_id = (SELECT MAX(id) FROM mat_checklist_item) "
            f"WHERE inspection_id = {fest} AND checklist_item_id IS NOT (SELECT MAX(id) FROM mat_checklist_item)",
            # Journal ersetzen (ohne recursive_triggers griffe der Lösch-Trigger nicht)
            "INSERT OR REPLACE INTO mat_audit (id, entity, entity_id, user_id, user_name, action, before_json, after_json, "
            "created_at) SELECT id, entity, entity_id, user_id, 'Ersetzt', 'ersetzt', NULL, NULL, created_at FROM mat_audit "
            "WHERE id = (SELECT MIN(id) FROM mat_audit)",
        ]
        kennung.append(f"UPDATE mat_round_item SET excluded_by = {anderes} WHERE round_id = {t.rid} "
                       "AND excluded_by IS NOT NULL")
        for fk, rek in ((True, True), (False, False), (True, False), (False, True)):
            for sql in kennung:
                fehler = versuch(pfad, sql, fk=fk, rekursiv=rek)
                assert fehler and fehler != "nichts geändert", (fk, rek, sql, fehler)
        # Was erlaubt bleibt: Kontoverweise auf NULL (Konto gelöscht), eine Zeile ohne Änderung der Kennung.
        for sql in ("UPDATE mat_audit SET user_id = NULL WHERE user_id IS NOT NULL",
                    f"UPDATE mat_round SET opened_by = NULL, closed_by = NULL WHERE id = {t.rid}",
                    f"UPDATE mat_inspection_attachment SET uploaded_by = NULL WHERE inspection_id = {fest}",
                    f"UPDATE mat_inspection_result SET checklist_item_id = NULL WHERE inspection_id = {fest}",
                    f"UPDATE mat_round_item SET excluded_by = NULL WHERE round_id = {t.rid} AND excluded_by IS NOT NULL",
                    "UPDATE mat_mail_fehler SET erledigt_at = '2026-10-26T12:00:00+00:00', erledigt_von_name = 'Test'",
                    f"UPDATE mat_item SET notes = 'Platzhalter' WHERE id = {geprueft}"):
            assert versuch(pfad, sql) is None, sql
        # Die App löscht ein Konto mit Journal, Anhang, Durchgang und Prüfungen (Verweise werden NULL).
        pid = t.k["pruefer_id"]
        r = t.adm.delete(f"/api/admin/users/{pid}", headers=H)
        assert r.status_code == 200, r.get_json()
        c = sqlite3.connect(pfad)
        assert c.execute("SELECT COUNT(*) FROM mat_audit WHERE user_id = ?", (pid,)).fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM mat_inspection_attachment WHERE uploaded_by = ?", (pid,)).fetchone()[0] == 0
        c.close()
    print("Schritt 30 (Trigger) bestanden.")


# Herkunft: test_material_vor_merge::test_schritt_30_migration
def test_schritt_30_migration():
    """Frisch und 29 → 30 (mit Altbestand: abgeschlossener Durchgang, Set-Protokolle, Journal) ergeben dasselbe Schema;
    Schritt 30 ändert keine Zeile; ein zweiter Lauf ändert nichts."""
    from app.material import models
    with tempfile.TemporaryDirectory() as frisch:
        make_app(frisch)
        schema_frisch = schema_objekte(os.path.join(frisch, "stroemis.db"))
    assert ("trigger", "mat_audit_zeile") in schema_frisch and ("trigger", "mat_round_konto") in schema_frisch
    with tempfile.TemporaryDirectory() as tmp:
        bis_schritt(29)(sets_abgeschlossen, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "29"
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_audit_zeile'").fetchone()
        conn.close()
        vorher = zeilen_je_tabelle(pfad)
        assert vorher["mat_round_setprotokoll"] and vorher["mat_audit"] and vorher["mat_inspection"]
        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        schema = schema_objekte(pfad)
        assert schema == schema_frisch, schema_unterschied(schema, schema_frisch)
        assert zeilen_je_tabelle(pfad, ("mat_lebenslauf",)) == vorher
        conn = sqlite3.connect(pfad)
        n = conn.total_changes
        for sql in models.SCHRITT_30:
            conn.execute(sql)
        assert conn.total_changes == n
        conn.close()
        make_app(tmp)                                        # zweiter Start: nichts ändert sich
        assert schema_objekte(pfad) == schema_frisch and zeilen_je_tabelle(pfad, ("mat_lebenslauf",)) == vorher
    print("Schritt 30 (Migration) bestanden.")


# Herkunft: test_material_lebenslauf_summe::test_migration
def test_schritt_31_migration():
    """Frisch und 30 → 31 (mit Altbestand: abgeschlossener Durchgang, Set-Protokolle, Journal) ergeben dasselbe Schema;
    Schritt 31 ändert keine Zeile; ein zweiter Lauf ändert nichts; danach geht der Abruf."""
    from app.material import models
    with tempfile.TemporaryDirectory() as frisch:
        make_app(frisch)
        schema_frisch = schema_objekte(os.path.join(frisch, "stroemis.db"))
    assert ("table", "mat_lebenslauf") in schema_frisch and ("trigger", "mat_lebenslauf_aendern") in schema_frisch
    with tempfile.TemporaryDirectory() as tmp:
        t = bis_schritt(30)(sets_abgeschlossen, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "30"
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_lebenslauf'").fetchone()
        conn.close()
        vorher = zeilen_je_tabelle(pfad)
        assert vorher["mat_round_setprotokoll"] and vorher["mat_audit"] and vorher["mat_inspection"]
        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        schema = schema_objekte(pfad)
        assert schema == schema_frisch, schema_unterschied(schema, schema_frisch)
        nachher = zeilen_je_tabelle(pfad)
        assert nachher.pop("mat_lebenslauf") == [] and nachher == vorher
        conn = sqlite3.connect(pfad)
        n = conn.total_changes
        for sql in models.SCHRITT_31:
            conn.execute(sql)
        assert conn.total_changes == n
        conn.close()
        make_app(tmp)                                        # zweiter Start: nichts ändert sich
        assert schema_objekte(pfad) == schema_frisch
        _, kennung = _abruf(t.w, t.a1["id"])
        assert kennung.endswith("-000001")
    print("Schritt 31 (Migration) bestanden.")


# Herkunft: test_material_nach_merge::test_schritt_32_trigger
def test_schritt_32_trigger():
    """Befund 1 der Sicherheitsprüfung vor dem Merge: REPLACE über eine offene Zeile bzw. über einen anderen eindeutigen
    Schlüssel des Artikels – abgewiesen mit der Verbindung der App und mit der Vorgabe des sqlite3-Werkzeugs (ohne
    recursive_triggers und Fremdschlüssel). Was die App tut, geht weiter."""
    with tempfile.TemporaryDirectory() as tmp:
        t = _bestand_mit_offenem(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        c = sqlite3.connect(pfad)
        eins = lambda sql: c.execute(sql).fetchone()[0]                                        # noqa: E731
        fest = eins("SELECT MIN(id) FROM mat_inspection WHERE completed_at IS NOT NULL")
        fest_befund = eins(f"SELECT MIN(id) FROM mat_inspection_result WHERE inspection_id = {fest}")
        entwurf_befund = eins(f"SELECT MIN(id) FROM mat_inspection_result WHERE inspection_id = {t.entwurf}")
        fest_anhang = eins("SELECT MIN(a.id) FROM mat_inspection_attachment a JOIN mat_inspection x "
                           "ON x.id = a.inspection_id WHERE x.completed_at IS NOT NULL")
        entwurf_anhang = eins(f"SELECT MIN(id) FROM mat_inspection_attachment WHERE inspection_id = {t.entwurf}")
        zu_zeile = eins(f"SELECT MIN(rowid) FROM mat_round_item WHERE round_id = {t.rid}")
        offen_zeile = eins(f"SELECT MIN(rowid) FROM mat_round_item WHERE round_id = {t.offen_rid}")
        geprueft = t.a1["id"]
        inv, qr, serie = c.execute(f"SELECT inventory_no, qr_token, serial_no FROM mat_item WHERE id = {geprueft}").fetchone()
        assert eins(f"SELECT COUNT(*) FROM mat_inspection WHERE item_id = {geprueft} AND completed_at IS NOT NULL")
        assert eins(f"SELECT completed_at IS NULL FROM mat_inspection WHERE id = {t.entwurf}") == 1
        assert None not in (fest_befund, entwurf_befund, fest_anhang, entwurf_anhang, zu_zeile, offen_zeile)
        c.close()
        neu, prod = t.neu["id"], t.ids["hms"]
        spalten = "product_id, folder_id, serial_no, inventory_no, qr_token, created_at, updated_at"
        verboten = [
            f"UPDATE OR REPLACE mat_inspection SET id = {fest} WHERE id = {t.entwurf}",
            f"UPDATE mat_inspection SET id = 900000 WHERE id = {t.entwurf}",
            f"UPDATE mat_inspection SET rowid = rowid + 900000 WHERE id = {t.entwurf}",
            f"UPDATE OR REPLACE mat_inspection_result SET id = {fest_befund} WHERE id = {entwurf_befund}",
            f"UPDATE OR REPLACE mat_inspection_attachment SET id = {fest_anhang} WHERE id = {entwurf_anhang}",
            f"UPDATE OR REPLACE mat_round SET id = {t.rid} WHERE id = {t.offen_rid}",
            f"UPDATE mat_round SET rowid = rowid + 900000 WHERE id = {t.offen_rid}",
            f"UPDATE OR REPLACE mat_round_item SET rowid = {zu_zeile} WHERE rowid = {offen_zeile}",
            f"UPDATE OR REPLACE mat_item SET inventory_no = '{inv}' WHERE id = {neu}",
            f"UPDATE OR REPLACE mat_item SET qr_token = '{qr}' WHERE id = {neu}",
            f"UPDATE OR REPLACE mat_item SET serial_no = lower('{serie}') WHERE id = {neu}",
            f"INSERT OR REPLACE INTO mat_item ({spalten}) SELECT product_id, folder_id, serial_no, 'M-999999', 'qr-neu', "
            f"created_at, updated_at FROM mat_item WHERE id = {geprueft}",
            f"INSERT OR REPLACE INTO mat_item ({spalten}) SELECT product_id, folder_id, 'NM-ANDERS', inventory_no, "
            f"'qr-neu', created_at, updated_at FROM mat_item WHERE id = {geprueft}",
            f"REPLACE INTO mat_item ({spalten}) SELECT {prod}, folder_id, 'NM-ANDERS', 'M-999999', qr_token, created_at, "
            f"updated_at FROM mat_item WHERE id = {geprueft}",
        ]
        for fk, rek in ((True, True), (False, False), (True, False), (False, True)):
            for sql in verboten:
                fehler = versuch(pfad, sql, fk=fk, rekursiv=rek)
                assert fehler and fehler != "nichts geändert", (fk, rek, sql, fehler)
        # Erlaubt bleibt: Inhalte offener Zeilen, ein ungeprüfter Artikel mit eigenem Schlüssel, Notizen am geprüften.
        for sql in (f"UPDATE mat_inspection SET remarks = 'Platzhalter' WHERE id = {t.entwurf}",
                    f"UPDATE mat_round SET title = 'Platzhalter neu' WHERE id = {t.offen_rid}",
                    f"UPDATE mat_item SET serial_no = 'NM-OFFEN-2' WHERE id = {neu}",
                    f"UPDATE mat_item SET notes = 'Platzhalter' WHERE id = {geprueft}",
                    f"INSERT INTO mat_item ({spalten}) SELECT product_id, folder_id, 'NM-FREI', 'M-999998', 'qr-frei', "
                    f"created_at, updated_at FROM mat_item WHERE id = {geprueft}"):
            assert versuch(pfad, sql, fk=False, rekursiv=False) is None, sql
            assert versuch(pfad, sql) is None, sql
        # Die App arbeitet weiter: Entwurf festschreiben, offenen Durchgang abbrechen, Artikel ändern.
        r = festschreiben(t.p, t.entwurf, ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        assert t.w.put(f"{API}/artikel/{neu}", json={"notes": "Platzhalter-Notiz"}).status_code == 200
        r = t.w.post(f"{API}/durchgaenge/{t.offen_rid}/abbrechen", json={"grund": "Platzhalter"})
        assert r.status_code == 200, r.get_json()
    print("Schritt 32 (Trigger) bestanden.")


# Herkunft: test_material_nach_merge::test_schritt_32_migration
def test_schritt_32_migration():
    """Frisch und 31 → 32 (Altbestand mit Prüfungen, Durchgängen, Rückruf und Lebenslauf) ergeben dasselbe Schema;
    Schritt 32 ändert keine Zeile (nur die neue, leere Spalte mail_still); ein zweiter Lauf ändert nichts."""
    with tempfile.TemporaryDirectory() as frisch:
        make_app(frisch)
        schema_frisch = schema_objekte(os.path.join(frisch, "stroemis.db"))
    assert ("trigger", "mat_item_schluessel_neu") in schema_frisch and ("trigger", "mat_item_schluessel_aendern") in schema_frisch

    def altbestand(tmp):
        t = _bestand_mit_offenem(tmp, sets_abgeschlossen)
        r = t.k["katalog"].post(f"{API}/produkte/{t.ids['hms']}/rueckrufe",
                                json={"title": "Platzhalter-Rückruf", "mail": False})
        assert r.status_code == 201, r.get_json()
        _abruf(t.w, t.a1["id"])
        return t
    with tempfile.TemporaryDirectory() as tmp:
        t = bis_schritt(31)(altbestand, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "31"
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_item_schluessel_neu'").fetchone()
        alt_trigger = conn.execute("SELECT sql FROM sqlite_master WHERE name = 'mat_inspection_zeile'").fetchone()[0]
        assert "completed_at" in alt_trigger
        conn.close()
        vorher = zeilen_je_tabelle(pfad)
        assert vorher["mat_recall"] and vorher["mat_lebenslauf"] and vorher["mat_inspection"] and vorher["mat_round_item"]
        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion() and int(endversion()) >= 32
        schema = schema_objekte(pfad)
        assert schema == schema_frisch, schema_unterschied(schema, schema_frisch)
        nachher = zeilen_je_tabelle(pfad)
        rest = dict(nachher)
        assert [z[:-1] for z in rest.pop("mat_recall")] == vorher.pop("mat_recall")
        assert rest == vorher
        assert [z["mail_still"] for z in zeilen(app, "SELECT mail_still FROM mat_recall")] == [None]
        conn = sqlite3.connect(pfad)
        from app.material import models
        conn.execute("BEGIN")
        models._schritt_32(conn)                             # Schritt 32 noch einmal: nichts ändert sich
        conn.commit()
        conn.close()
        assert schema_objekte(pfad) == schema_frisch and zeilen_je_tabelle(pfad) == nachher
        make_app(tmp)                                        # zweiter Start: nichts ändert sich
        assert schema_objekte(pfad) == schema_frisch
        # Danach geht alles wie zuvor: Abruf, Prüfung.
        _, kennung = _abruf(t.w, t.a1["id"])
        assert kennung.endswith("-000002"), kennung
        r = festschreiben(t.p, t.entwurf, ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
    print("Schritt 32 (Migration) bestanden.")


if __name__ == "__main__":
    test_befundtabelle_ohne_kritisch()
    test_protokoll_artikel_online()
    test_pruefprotokoll_abschluss_auf_neuer_seite()
    test_pruefprotokoll_lange_bemerkungen_mit_kopf()
    test_sammelprotokoll_verzeichnis_und_artikelliste()
    test_set_protokolle()
    test_zwischenzeilen()
    test_pruefseite_protokoll()
    test_pruefseite_lebenslauf()
    test_pruefseite_set_und_ablage()
    test_pruefseite_texte()
    test_lebenslauf()
    test_lebenslauf_ausnahme_und_kuerzung()
    test_lebenslauf_kennung_und_verzeichnis()
    test_kennung_je_jahr()
    test_kennung_nach_zurueckspielen()
    test_lebenslauf_head_und_bremse()
    test_qr_ausgesondert()
    test_journal()
    test_lebenslauf_trigger()
    test_schritt_27()
    test_schritt_30_trigger()
    test_schritt_30_migration()
    test_schritt_31_migration()
    test_schritt_32_trigger()
    test_schritt_32_migration()
    print("Alle Nachweis-Tests bestanden.")
