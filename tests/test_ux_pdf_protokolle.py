"""UI/UX-Audit, Abschnitt PDF (11.12.2026): neu gesetzte Protokolle, Lebenslauf und Jahresbericht.
python tests/test_ux_pdf_protokolle.py  oder  pytest tests/test_ux_pdf_protokolle.py

  DP-07  Pfadtrenner „ / “ in neu gesetzten Protokollen (Ordner und Kategorie) – wie Oberfläche, CSV und Import;
         festgeschriebene Protokolle bleiben Byte für Byte, wie sie sind.
  DP-08  Lebenslauf: je Banner der Artikelansicht ein Kasten mit denselben Wörtern – auch für einen laufenden Rückruf.
  DP-09  „einsatzbereit“ grün auch im Sammel- und Set-Protokoll.
  DP-10  Lebenslauf-Ereignisse: Prüfart mit vollem Wort, Bildänderung ohne Dateinamen, Kennungen in Monospace; ebenso
         die Protokoll-ID der letzten Prüfung im Aussonderungsprotokoll.
  DP-11  keine Silbentrennung in Namen und Pfaden der PDF-Tabellen.
  DP-05  Jahresbericht: „Stand …, … Uhr“ als eigene Zeile, der Fuß einzeilig (auch bei langem Ordnernamen).

Geprüft an den gesetzten PDFs selbst: Text (pdftotext/pypdf) und je Textlauf Schrift und Füllfarbe (pypdf). Alle Namen
und Texte sind Platzhalter."""
import hashlib
import io
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (
    H,
    _flach,
    _heute,
    festschreiben,
    gliederung,
    jpeg,
    make_app,
    mangel_melden,
    nachweis_welt,
    pdf_layout_seiten,
    pdf_seiten,
    post_mangel,
    protokoll_zeile,
    pruefung_festschreiben,
    rueckruf_anlegen,
    sets_welt,
    starten,
    zeilen,
)

API = "/api/material"
GRUEN = (0.169, 0.478, 0.239)          # --ok #2b7a3d in den PDF-Vorlagen
SILBE = "\u2010"                       # Trennstrich, den WeasyPrint bei Silbentrennung einsetzt


def laeufe(daten, seiten=None):
    """Die Textläufe eines PDFs als (Text, Schrift, Füllfarbe) – Füllfarbe aus dem letzten rg/g vor dem Lauf."""
    from pypdf import PdfReader
    out, farbe = [], [None]

    def vor(op, args, cm, tm):
        if op in (b"rg", b"sc", b"scn") and len(args) == 3:
            farbe[0] = tuple(round(float(x), 3) for x in args)
        elif op == b"g" and args:
            farbe[0] = (round(float(args[0]), 3),) * 3

    def text(t, cm, tm, schrift, groesse):
        if t.strip():
            out.append((t.strip(), str((schrift or {}).get("/BaseFont", "")), farbe[0]))
    leser = PdfReader(io.BytesIO(daten))
    for i, seite in enumerate(leser.pages):
        if seiten is None or i in seiten:
            seite.extract_text(visitor_operand_before=vor, visitor_text=text)
    return out


def _text(daten, tmp, name="x"):
    pfad = os.path.join(tmp, name + ".pdf")
    with open(pfad, "wb") as fh:
        fh.write(daten)
    return pdf_seiten(pfad), pdf_layout_seiten(pfad)


def _datei(app, rel):
    with open(os.path.join(app.config["DATA_DIR"], rel), "rb") as fh:
        return fh.read()


# --- Sammel- und Set-Protokoll ------------------------------------------------------------------------------------------

def test_sammel_und_set_protokoll():
    """DP-07 und DP-09 am echten Abschluss eines Durchgangs mit Sets: Pfade mit „ / “ (Kopf, Zwischenzeilen, Spalte
    „Produkt und Ordner“, Verzeichnis der Set-Protokolle, gespeicherter Ordner des Set-Protokolls), „einsatzbereit“ grün."""
    with tempfile.TemporaryDirectory() as tmp:
        t = sets_welt(tmp)
        runde = zeilen(t.app, "SELECT * FROM mat_round WHERE id = ?", (t.rid,))[0]
        sets = zeilen(t.app, "SELECT * FROM mat_round_setprotokoll WHERE round_id = ? ORDER BY id", (t.rid,))
        assert sets and all(" / " in s["ordner"] and "›" not in s["ordner"] for s in sets), [s["ordner"] for s in sets]
        for daten in [_datei(t.app, runde["pdf_path"])] + [_datei(t.app, s["pdf_path"]) for s in sets]:
            seiten, _ = _text(daten, tmp)
            text = _flach(" ".join(seiten))
            assert "›" not in text and "OG Setstadt / " in text, text[:800]
            ergebnisse = [x for x in laeufe(daten) if x[0] == "einsatzbereit"]
            assert ergebnisse and all(farbe == GRUEN for _, _, farbe in ergebnisse), ergebnisse
        haupt = _flach(" ".join(_text(_datei(t.app, runde["pdf_path"]), tmp)[0]))
        assert "Set OG Setstadt / Fahrzeug / Rucksack A" in haupt, haupt
    print("Sammel- und Set-Protokoll bestanden.")


def test_namen_ohne_silbentrennung():
    """DP-11: lange Ordner-, Produkt- und Personennamen in schmalen Spalten werden nie mit Trennstrich geteilt – auch
    nicht im Set-Protokoll (dieselbe Vorlage); ein zu langes Wort bricht ohne Strich."""
    ordner = "Platzhalterkreisverbandsgliederung / Platzhalterfahrzeughalle / Platzhaltereinsatzgruppenausrüstung"
    artikel = [{"nr": i, "inventarnummer": f"M-{i:06d}", "seriennummer": f"SN-{i:04d}",
                "produkt_name": "Platzhalterhochleistungsschraubkarabiner", "produkt_zusatz": "Platzhalterbeschreibung",
                "ordner": ordner, "zustand": "erledigt", "ergebnis": "einsatzbereit", "ergebnis_text": "einsatzbereit",
                "datum": "24.10.2026", "pruefer": "Platzhalterprüferin Mustermannsdorfer", "urkunde": "0000-0000",
                "protokoll_id": f"P-2026-9{i:05d}", "datei_sha256": "0" * 64, "zwischen": [], "im_set": False}
               for i in range(1, 7)]
    daten = {"dokument": {"titel": "Sammelprotokoll", "protokoll_id": "S-2026-900001", "festgeschrieben": "27.10.2026, 08:00 Uhr",
                          "demo": False, "plattform": "beispiel.invalid", "pruefseite": "https://beispiel.invalid/pruefen",
                          "art": "sammelprotokoll"},
             "durchgang": {"titel": "Platzhalterjahresprüfung Platzhaltereinsatzgruppenausrüstung", "ordner": ordner,
                           "gliederung": "Platzhalterkreisverbandsgliederung", "eroeffnet": "01.10.2026 von Platzhalter",
                           "abgeschlossen": "27.10.2026, 08:00 Uhr von Platzhalter", "abgebrochen": False},
             "set_info": None, "zaehlung": [{"text": "Artikel im Durchgang", "anzahl": 6}],
             "pruefer": [{"name": "Platzhalterprüferin Mustermannsdorfer", "urkunde": "0000-0000", "anzahl": 6,
                          "unterschrift": None}],
             "artikel": artikel, "ohne_protokoll": 0,
             "set_protokolle": [{"protokoll_id": "T-2026-000001", "ordner": ordner, "artikel": 6, "file_sha256": "0" * 64,
                                 "kennung": 1}]}
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        from app.material.services import pdf
        with app.app_context():
            sammel = pdf.rendern("sammelprotokoll", daten)
            setp = pdf.rendern("setprotokoll", dict(daten, set_info={"name": "Platzhalterset", "teil_von": "S-2026-900001",
                                                                     "durchgang_ordner": ordner}, set_protokolle=[]))
        for name, inhalt in (("sammel", sammel), ("set", setp)):
            seiten, _ = _text(inhalt, tmp, name)
            text = " ".join(seiten)
            assert SILBE not in text, (name, [z for z in text.splitlines() if SILBE in z][:5])
            # Die Wörter stehen ganz oder ohne Strich geteilt da.
            for wort in ("Platzhalterhochleistungsschraubkarabiner", "Mustermannsdorfer", "Platzhalterfahrzeughalle"):
                assert wort in text.replace("\n", ""), (name, wort)
    print("Namen ohne Silbentrennung bestanden.")


# --- Prüf- und Aussonderungsprotokoll -----------------------------------------------------------------------------------

def test_pruef_und_aussonderungsprotokoll():
    """DP-07: Kategorie- und Ordnerpfad mit „ / “ im neuen Prüf- und Aussonderungsprotokoll; DP-10: die Protokoll-ID der
    letzten Prüfung im Aussonderungsprotokoll in Monospace wie die im Kopf. Festgeschriebene Dateien bleiben, wie sie
    sind: dieselbe Prüfsumme, und die Prüfseite erkennt sie."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, _, a = nachweis_welt(tmp)
        p1, w = k["pruefer"], k["wart"]
        iid = a["lager"]["id"]
        erste = pruefung_festschreiben(p1, iid)
        pr = starten(p1, iid).json["pruefung"]
        assert festschreiben(p1, pr["id"], ergebnis="instandsetzen", grund="Platzhalter-Grund").status_code == 200
        r = w.post(f"{API}/artikel/{iid}/aussondern", json={"grund": "irreparabel"})
        assert r.status_code == 200, r.get_json()
        pruef = protokoll_zeile(app, erste)
        aus = protokoll_zeile(app, r.json["aussonderung"])
        for zeile in (pruef, aus):
            daten = _datei(app, zeile["pdf_path"])
            assert hashlib.sha256(daten).hexdigest() == zeile["file_sha256"]
            text = _flach(" ".join(_text(daten, tmp)[0]))
            assert "›" not in text and "OG Übungsstadt / Lager Süd" in text, text[:1500]
        # Kategorie: „Oberkategorie / Unterkategorie“ wie in der Oberfläche.
        assert re.search(r"\S / \S", _flach(" ".join(_text(_datei(app, pruef["pdf_path"]), tmp)[0])))
        letzte = protokoll_zeile(app, pr["id"])["protocol_id"]             # die Instandsetzen-Prüfung
        ids = [x for x in laeufe(_datei(app, aus["pdf_path"])) if x[0] == letzte]
        assert ids and all("Mono" in schrift for _, schrift, _ in ids), ids
        # Unverändert: das festgeschriebene Protokoll wird Byte für Byte ausgeliefert und erkannt.
        r = k["fuehrung"].get(f"/materialablage/pruefung/{erste}/pdf")
        assert r.status_code == 200 and hashlib.sha256(r.data).hexdigest() == pruef["file_sha256"]
        r = app.test_client().post("/api/material/pruefen", data={"datei": (io.BytesIO(r.data), "p.pdf")},
                                   content_type="multipart/form-data", headers=H)
        assert r.status_code == 200 and r.json["ergebnis"] == "unveraendert", r.get_json()
    print("Prüf- und Aussonderungsprotokoll bestanden.")


# --- Lebenslauf -----------------------------------------------------------------------------------------------------------

def _lebenslauf(c, iid, tmp):
    r = c.get(f"/materialablage/artikel/{iid}/lebenslauf.pdf")
    assert r.status_code == 200, r.status_code
    seiten, layout = _text(r.data, tmp, f"ll-{iid}")
    return r.data, seiten, layout


def test_lebenslauf_ereignisse():
    """DP-10 und DP-11 im Lebenslauf: „Art: außerplanmäßige Prüfung“ wie in der Prüfungstabelle (nicht mehr die
    Kurzform), eine Bildänderung am Produkt als „Produkt Bild geändert“ ohne Dateinamen, die Protokoll-IDs der Ereignisse
    in Monospace; Prüfart, Prüfer, Ereignis und „von“ ohne Trennstrich; Ordnerpfade mit „ / “."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        iid = a["formel"]["id"]
        produkt = zeilen(app, "SELECT product_id FROM mat_item WHERE id = ?", (iid,))[0]["product_id"]
        r = k["katalog"].post(f"{API}/produkte/{produkt}/bild", data={"file": (jpeg(), "platzhalter.jpg")}, headers=H,
                              content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        bild = zeilen(app, "SELECT image FROM mat_product WHERE id = ?", (produkt,))[0]["image"]
        pruefung_festschreiben(k["pruefer"], iid)                 # außerplanmäßig: vor der Fälligkeit
        daten, seiten, layout = _lebenslauf(k["fuehrung"], iid, tmp)
        text = _flach(" ".join(seiten))
        assert "Art: außerplanmäßige Prüfung" in text and "Art: außerplanmäßig Ergebnis" not in text, text[-2500:]
        assert "Produkt Bild geändert" in text and os.path.basename(bild) not in text and "Bild: " not in text, text[-2500:]
        assert "›" not in text and "OG Übungsstadt / Fahrzeug GW-Wasserrettung / Fach 1 – Gurte" in text, text[:2500]
        assert SILBE not in " ".join(layout), [z for s in layout for z in s.splitlines() if SILBE in z]
        # Kennungen in den Ereignissen („Prüfung: P-…“) in Monospace – wie überall im PDF.
        pid = protokoll_zeile(app, o["pid"])["protocol_id"]
        ids = [x for x in laeufe(daten) if x[0] == pid]
        assert len(ids) >= 2 and all("Mono" in schrift for _, schrift, _ in ids), ids
    print("Ereignisse im Lebenslauf bestanden.")


def test_lebenslauf_hinweise():
    """DP-08: oben auf Seite 1 je Banner der Artikelansicht ein Kasten mit denselben Wörtern – „NEU“ und ein laufender
    Rückruf (bisher fehlte er), eine Mangelmeldung als „MANGEL GEMELDET“ statt „GESPERRT“."""
    from app.material.services import lebenslauf
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        produkt = zeilen(app, "SELECT product_id FROM mat_item WHERE id = ?", (a["lager"]["id"],))[0]["product_id"]
        r = rueckruf_anlegen(k["adm"], produkt, title="Platzhalter-Rückruf Schnapper", mail=False)
        assert r.status_code == 201, r.get_json()
        _, seiten, _ = _lebenslauf(k["wart"], a["lager"]["id"], tmp)
        kopf = _flach(seiten[0].split("Artikel\n")[0])
        assert f"NEU {lebenslauf.NEU_EINGANG}" in kopf, kopf
        assert "RÜCKRUF: Platzhalter-Rückruf Schnapper" in kopf and "für diesen Artikel offen" in kopf, kopf
        # Mangel gemeldet: der Kasten wie das Banner, der Melder für den Materialwart mit Namen.
        with post_mangel() as post:                                  # Mails nur in die Liste, nie hinaus
            r = mangel_melden(k["fuehrung"], a["formel"]["id"], "Platzhalter-Mangel am Schnapper")
        assert r.status_code == 201 and post, r.get_json()
        _, seiten, _ = _lebenslauf(k["wart"], a["formel"]["id"], tmp)
        kopf = _flach(seiten[0].split("Artikel\n")[0])
        assert re.search(r"MANGEL GEMELDET am \d\d\.\d\d\.\d{4}, \d\d:\d\d Uhr · von \S", kopf), kopf
        assert "Platzhalter-Mangel am Schnapper" in kopf and _flach(lebenslauf.MANGEL_TUN) in kopf, kopf
        assert "GESPERRT" not in kopf, kopf
        # Wer den Inhalt nicht sehen darf (Lesen ohne Prüfen, nicht der Melder): Kasten ohne Namen und Text.
        _, seiten, _ = _lebenslauf(_leser(app, k, o), a["formel"]["id"], tmp)
        kopf = _flach(seiten[0].split("Artikel\n")[0])
        assert "MANGEL GEMELDET am" in kopf and " · von " not in kopf and "Platzhalter-Mangel" not in kopf, kopf
    print("Hinweiskästen im Lebenslauf bestanden.")


def _leser(app, k, o):
    """Ein zweites Konto mit Lesefreigabe an der Gliederung – nicht Melder, nicht Prüfer."""
    from mat_welt import freigeben, neues_konto
    c, uid = neues_konto(app, "leser-ux-pdf@example.org", stufe=1)
    freigeben(k["adm"], o["gid"], uid, "lesen")
    return c


# --- Jahresbericht ----------------------------------------------------------------------------------------------------------

def test_jahresbericht_kopf_und_fuss():
    """DP-05: Rechts im Kopf steht „Stand …, … Uhr“ als eigene Zeile („Uhr“ nie allein), der Fuß jeder Seite ist eine
    Zeile mit „· kein Prüfnachweis“ und „Seite x von y“ – auch bei einem langen Ordnernamen (gekürzt mit „…“)."""
    with tempfile.TemporaryDirectory() as tmp:
        _, k, o, _ = nachweis_welt(tmp)
        jahr = _heute().year
        lang, _ = gliederung(k["adm"], "OG Platzhalterstadt mit einem sehr langen Namen für Umbruchprüfungen")
        for fid in (o["gid"], lang):
            r = k["adm"].get(f"/materialablage/ordner/{fid}/bericht-{jahr}.pdf")
            assert r.status_code == 200, r.status_code
            _, layout = _text(r.data, tmp, f"bericht-{fid}")
            erste = layout[0].splitlines()
            assert any(re.fullmatch(r"\s*Stand \d\d\.\d\d\.\d{4}, \d\d:\d\d Uhr", z) or
                       re.search(r"\s{2,}Stand \d\d\.\d\d\.\d{4}, \d\d:\d\d Uhr$", z) for z in erste), erste[:14]
            assert not any(z.strip() == "Uhr" for z in erste), erste[:14]
            for n, seite in enumerate(layout, start=1):
                fuss = [z for z in seite.splitlines() if f"Seite {n} von {len(layout)}" in z]
                assert len(fuss) == 1 and "kein Prüfnachweis" in fuss[0] and "Jahresbericht" in fuss[0], seite[-400:]
        assert "…" in fuss[0] and "Umbruchprüfungen" not in fuss[0], fuss
    print("Kopf und Fuß des Jahresberichts bestanden.")


if __name__ == "__main__":
    test_sammel_und_set_protokoll()
    test_namen_ohne_silbentrennung()
    test_pruef_und_aussonderungsprotokoll()
    test_lebenslauf_ereignisse()
    test_lebenslauf_hinweise()
    test_jahresbericht_kopf_und_fuss()
    print("Alle PDF-Tests des UI/UX-Audits bestanden.")
