"""UI/UX-Audit, Abschnitt PDF (11.12.2026): neu gesetzte Protokolle, Lebenslauf und Jahresbericht.
python tests/test_ux_pdf_protokolle.py  oder  pytest tests/test_ux_pdf_protokolle.py

  DP-07  Pfadtrenner „ / “ in neu gesetzten Protokollen (Ordner und Kategorie) – wie Oberfläche, CSV und Import;
         festgeschriebene Protokolle bleiben Byte für Byte, wie sie sind.
  DP-08  Lebenslauf: je Banner der Artikelansicht ein Kasten mit denselben Wörtern und derselben Farbe (rot oder grau)
         – auch für einen laufenden Rückruf.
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
import time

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
    neuer_artikel,
    pdf_layout_seiten,
    pdf_seiten,
    post_mangel,
    protokoll_zeile,
    pruefung_festschreiben,
    rueckruf_anlegen,
    sets_welt,
    sql,
    starten,
    zeilen,
)

API = "/api/material"
GRUEN = (0.169, 0.478, 0.239)          # --ok #2b7a3d in den PDF-Vorlagen
ROT = (0.89, 0.024, 0.075)             # --rot #e30613
GRAU = (0.427, 0.427, 0.424)           # --grau #6d6d6c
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


def kaesten(daten):
    """Die Hinweiskästen auf Seite 1, von oben nach unten, als [(Titel, Farbe des linken Rands)]. Den Rand (1,5 mm,
    .kasten in basis.html) zeichnet WeasyPrint als schmales senkrechtes Viereck – Pfad m/l/l/l mit Ausschnitt (n) –,
    gefüllt mit der Farbe aus dem folgenden rg. Text malt es erst nach allen Rändern: Titel ist der oberste Textlauf
    innerhalb der Höhe des Rands (Seitenkoordinaten über die jeweilige Matrix cm bzw. tm·cm)."""
    from pypdf import PdfReader
    raender, laeufe_, zustand = [], [], {"pfad": [], "rand": None}

    def punkt(x, y, m):
        return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]

    def vor(op, args, cm, tm):
        if op in (b"m", b"l"):
            zustand["pfad"] = ([] if op == b"m" else zustand["pfad"]) + [punkt(float(args[0]), float(args[1]), cm)]
        elif op == b"n":
            pfad, zustand["rand"] = zustand["pfad"], None
            if len(pfad) == 4:
                xs, ys = [x for x, _ in pfad], [y for _, y in pfad]
                if 3.5 < max(xs) - min(xs) < 5 and max(ys) - min(ys) > 10:          # 1,5 mm = 4,25 pt
                    zustand["rand"] = (min(ys), max(ys))
            zustand["pfad"] = []
        elif op == b"rg" and zustand["rand"]:
            raender.append((zustand["rand"], tuple(round(float(x), 3) for x in args)))
            zustand["rand"] = None

    def text(t, cm, tm, schrift, groesse):
        if t.strip():
            laeufe_.append((punkt(tm[4], tm[5], cm)[1], t.strip()))
    PdfReader(io.BytesIO(daten)).pages[0].extract_text(visitor_operand_before=vor, visitor_text=text)
    out = []
    for (unten, oben), farbe in sorted(raender, key=lambda r: -r[0][1]):
        drin = [(y, t) for y, t in laeufe_ if unten <= y <= oben]
        out.append((max(drin)[1] if drin else "", farbe))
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
        # Ausgenommen: Grund, dahinter „(Name, Datum)“ (DP-11: der Name für sich, ohne Silbentrennung).
        aus = zeilen(t.app, "SELECT excluded_reason, excluded_by_name FROM mat_round_item WHERE round_id = ? "
                            "AND excluded_reason IS NOT NULL AND excluded_by_name <> 'System' ORDER BY item_id", (t.rid,))
        assert len(aus) == 2, aus                                   # d1 und a4, vom Materialwart ausgenommen
        for z in aus:
            assert re.search(re.escape(f"{z['excluded_reason']} ({z['excluded_by_name']}, ") + r"\d\d\.\d\d\.\d{4}\)",
                             haupt), (z, haupt[-1500:])
    print("Sammel- und Set-Protokoll bestanden.")


def test_namen_ohne_silbentrennung():
    """DP-11: lange Ordner-, Produkt- und Personennamen in schmalen Spalten werden nie mit Trennstrich geteilt – auch
    nicht im Set-Protokoll (dieselbe Vorlage) und nicht der Name hinter einer Ausnahme; ein zu langes Wort bricht ohne
    Strich."""
    ordner = "Platzhalterkreisverbandsgliederung / Platzhalterfahrzeughalle / Platzhaltereinsatzgruppenausrüstung"
    artikel = [{"nr": i, "inventarnummer": f"M-{i:06d}", "seriennummer": f"SN-{i:04d}",
                "produkt_name": "Platzhalterhochleistungsschraubkarabiner", "produkt_zusatz": "Platzhalterbeschreibung",
                "ordner": ordner, "zustand": "erledigt", "ergebnis": "einsatzbereit", "ergebnis_text": "einsatzbereit",
                "datum": "24.10.2026", "pruefer": "Platzhalterprüferin Mustermannsdorfer", "urkunde": "0000-0000",
                "protokoll_id": f"P-2026-9{i:05d}", "datei_sha256": "0" * 64, "zwischen": [], "im_set": False}
               for i in range(1, 7)]
    # Ausgenommen von jemandem mit langem, mehrteiligem Namen (PDF-B01): „(Name, Datum)“ ohne Trennstrich.
    artikel += [dict(artikel[0], nr=n, inventarnummer=f"M-{n:06d}", zustand="ausgenommen", ergebnis="", ergebnis_text="",
                     datum="", pruefer="", urkunde="", protokoll_id="", ausnahme="Platzhalter nicht auffindbar",
                     ausnahme_von="DEMO-Materialwartin Platzhalterflussland-Mustermannsdorfer, 11.12.2026")
                for n in (7, 8)]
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
            for wort in ("Platzhalterhochleistungsschraubkarabiner", "Mustermannsdorfer", "Platzhalterfahrzeughalle",
                         "Platzhalterflussland"):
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
    Rückruf (bisher fehlte er), eine Mangelmeldung als „MANGEL GEMELDET“ statt „GESPERRT“; der Handlungssatz wie im
    Banner nach dem Recht des Kontos („beiseitelegen“ für den Materialwart, sonst „… und beim Materialwart abgeben“), eine
    wieder offene Meldung mit „(jetzt: …)“."""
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
        assert "Platzhalter-Mangel am Schnapper" in kopf and _flach(lebenslauf.MANGEL_TUN[True]) in kopf, kopf
        assert "beim Materialwart abgeben" not in kopf and "GESPERRT" not in kopf, kopf
        # Wer den Inhalt nicht sehen darf (Lesen ohne Prüfen, nicht der Melder): Kasten ohne Namen und Text; er verwaltet
        # nicht – also „… und beim Materialwart abgeben“.
        leser = _leser(app, k, o)
        _, seiten, _ = _lebenslauf(leser, a["formel"]["id"], tmp)
        kopf = _flach(seiten[0].split("Artikel\n")[0])
        assert "MANGEL GEMELDET am" in kopf and " · von " not in kopf and "Platzhalter-Mangel" not in kopf, kopf
        assert _flach(lebenslauf.MANGEL_TUN[False]) in kopf, kopf
        # Wieder offen: freigeprüft, die Freiprüfung danach zu „instandsetzen“ berichtigt – „(jetzt: instandsetzen)“.
        p = k["pruefer"]
        frei = pruefung_festschreiben(p, a["formel"]["id"])
        r = p.post(f"{API}/pruefungen/{frei}/berichtigen", json={"grund": "Platzhalter: falsch bewertet"})
        assert r.status_code == 201, r.get_json()
        assert festschreiben(p, r.json["pruefung"]["id"], ergebnis="instandsetzen",
                             grund="Platzhalter: doch Schaden").status_code == 200
        _, seiten, _ = _lebenslauf(k["wart"], a["formel"]["id"], tmp)
        kopf = _flach(seiten[0].split("Artikel\n")[0])
        assert ("Freiprüfung später berichtigt (jetzt: instandsetzen) – die Meldung ist wieder offen, die nächste "
                "Freiprüfung hakt sie ab.") in kopf, kopf
    print("Hinweiskästen im Lebenslauf bestanden.")


def test_lebenslauf_kastenfarben():
    """DP-08: Der linke Rand der Kästen ist rot, wo das Banner der Artikelansicht rot ist – NEU, LEBENSDAUER ERREICHT,
    MANGEL GEMELDET und ein offener Rückruf –, grau bei AUSGESONDERT und bei einem erledigten Rückruf."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, _, a = nachweis_welt(tmp)
        w, iid = k["wart"], a["lager"]["id"]
        produkt = zeilen(app, "SELECT product_id FROM mat_item WHERE id = ?", (iid,))[0]["product_id"]
        assert rueckruf_anlegen(k["adm"], produkt, title="Platzhalter-Rückruf Farbe", mail=False).status_code == 201
        angelegt = zeilen(app, "SELECT created_at FROM mat_recall WHERE product_id = ?", (produkt,))[0]["created_at"]

        def farben(artikel):
            r = w.get(f"/materialablage/artikel/{artikel}/lebenslauf.pdf")
            assert r.status_code == 200, r.status_code
            return [(titel.split(" ")[0].rstrip(":"), farbe) for titel, farbe in kaesten(r.data)]
        assert farben(iid) == [("NEU", ROT), ("RÜCKRUF", ROT)], farben(iid)
        # Eine Prüfung aus derselben Sekunde zählt als vor dem Rückruf (rueckruf.zustand) – erst in der nächsten Sekunde
        # prüfen, sonst bliebe der Rückruf je nach Takt offen (PDF-N01). Nicht zurückdatieren: Dann zählte auch die
        # Prüfung von „formel“ aus dem Aufbau als nach dem Rückruf.
        _spaeter_als(angelegt)
        pruefung_festschreiben(k["pruefer"], iid)                       # nach dem Rückruf geprüft: erledigt
        assert farben(iid) == [("RÜCKRUF", GRAU)], farben(iid)
        assert farben(a["weg"]["id"]) == [("AUSGESONDERT", GRAU)], farben(a["weg"]["id"])
        sql(app, "UPDATE mat_item SET retire_by = '2000-01-01' WHERE id = ?", (a["formel"]["id"],))
        # Gleiches Produkt: der Rückruf ist dort noch offen (rot).
        assert farben(a["formel"]["id"]) == [("LEBENSDAUER", ROT), ("RÜCKRUF", ROT)], farben(a["formel"]["id"])
        with post_mangel():
            assert mangel_melden(k["fuehrung"], a["formel"]["id"], "Platzhalter-Mangel Farbe").status_code == 201
        assert [f for t, f in farben(a["formel"]["id"]) if t == "MANGEL"] == [ROT], farben(a["formel"]["id"])
    print("Farben der Kästen im Lebenslauf bestanden.")


def _spaeter_als(zeit):
    """Warten (höchstens 5 s), bis die Uhr der Anwendung (db.now, sekundengenau) später als zeit zeigt."""
    from app import db
    ende = time.monotonic() + 5
    while db.now() <= zeit:
        assert time.monotonic() < ende, (zeit, db.now())
        time.sleep(0.05)


def _leser(app, k, o):
    """Ein zweites Konto mit Lesefreigabe an der Gliederung – nicht Melder, nicht Prüfer."""
    from mat_welt import freigeben, neues_konto
    c, uid = neues_konto(app, "leser-ux-pdf@example.org", stufe=1)
    freigeben(k["adm"], o["gid"], uid, "lesen")
    return c


# --- Jahresbericht ----------------------------------------------------------------------------------------------------------

def test_jahresbericht_kopf_und_fuss():
    """DP-05: Rechts im Kopf steht „Stand …, … Uhr“ als eigene Zeile („Uhr“ nie allein), der Fuß jeder Seite ist eine
    Zeile mit „· kein Prüfnachweis“ und „Seite x von y“ – auch bei einem langen Ordnernamen (gekürzt mit „…“), auch mit
    „[DEMO] “ davor und in Großbuchstaben (gekürzt nach der Breite, nicht nach der Zahl der Zeichen)."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = nachweis_welt(tmp)
        jahr = _heute().year
        lang, _ = gliederung(k["adm"], "OG Platzhalterstadt mit einem sehr langen Namen für Umbruchprüfungen")
        gross, _ = gliederung(k["adm"], "PLATZHALTER-ORTSGRUPPE MUSTERSTADT WASSERRETTUNG")
        produkt = zeilen(app, "SELECT product_id FROM mat_item WHERE id = ?", (a["lager"]["id"],))[0]["product_id"]
        neuer_artikel(k["adm"], produkt, gross, serial_no="PLATZH-DEMO-1")
        sql(app, "UPDATE mat_product SET demo = 1 WHERE id = ?", (produkt,))        # DEMO: „[DEMO] “ vor dem Titel
        for fid in (o["gid"], lang, gross):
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
                assert not any(z.strip() == "Prüfnachweis" for z in seite.splitlines()), seite[-400:]
            if fid == lang:
                assert "…" in fuss[0] and "Umbruchprüfungen" not in fuss[0], fuss
            if fid == gross:
                assert "[DEMO] Jahresbericht PLATZHALTER-ORTSGRUPPE" in fuss[0] and "…" in fuss[0], fuss
    print("Kopf und Fuß des Jahresberichts bestanden.")


if __name__ == "__main__":
    test_sammel_und_set_protokoll()
    test_namen_ohne_silbentrennung()
    test_pruef_und_aussonderungsprotokoll()
    test_lebenslauf_ereignisse()
    test_lebenslauf_hinweise()
    test_lebenslauf_kastenfarben()
    test_jahresbericht_kopf_und_fuss()
    print("Alle PDF-Tests des UI/UX-Audits bestanden.")
