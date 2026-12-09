"""Prüfung – Teil A: der Prüfablauf (app/material/services/pruefung.py, status.py, interval.py, faelligkeit.py,
unterschrift.py, stempel.py und die Routen /api/material/artikel/<id>/pruefungen und …/sperren, /api/material/pruefungen…,
/api/material/unterschrift, /api/material/urkundennummer, /materialablage/pruefung…):
python tests/test_mat_pruefung.py  oder  pytest tests/test_mat_pruefung.py

Schnittstelle, Dienst und Datenbank über den Test-Client, nach Verhalten gegliedert:
  1. Status und Fälligkeit (eine Regel für Liste und SQL, Intervall kürzer, „Bald fällig“ 0–365)
  2. Prüfen: Starten, Reservierung, Prüfart, Prüfpunkte, Mangel mit Foto und Bemerkung, Ergebnis, Freiprüfung, Verwerfen
  3. Ergebnis, Grund und „Nächste Prüfung“ am Entwurf (Plan Phase 5d, F30, Schema 42)
  4. Sperren ohne Prüfung (Verlust, Rückruf; Entscheidung vom 01.11.2026)
  5. Anhänge (Scan, PDF, Grenzen)
  6. Festschreiben (Unterschrift, Protokoll-ID, Unveränderlichkeit, Prüfsumme, Stempel, Befunde Lieferung 3)
  7. Berichtigung
  8. Unterschrift (Profil, Signatur-Pad, Unterschriftsfelder im Formular) und Urkundennummer
  9. Prüfung und Durchgang, Kennungen, veraltete Dialoge (Befunde Lieferung 2)
Die Abläufe im Browser (Prüfseite, Artikelkopf, Dialog „Unterschrift“, Leitstelle) stehen in test_mat_pruefung_browser.py.
Die Prüfformulare selbst (Editor, Pool, Gruppen, Längen- und Bestandteil-Punkte) folgen als Teil B. Herkunft je Test als
Kommentar (alte Datei/Befund/Wunsch). Alle Namen, Nummern, Prüfpunkte und Gründe sind Platzhalter."""
import base64
import hashlib
import io
import json
import logging
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw  # noqa: E402

from mat_welt import (API, H, _flach, anmelden, befund_zeile, durchgang, festschreiben, formular_neu,  # noqa: E402
                      freigeben, heute, jpeg, make_app, neuer_artikel, nutzung_setzen, ordner, pdf_layout_seiten,
                      pdf_seiten, protokoll_zeile, pruefung_festschreiben, punkte_von, starten, umgebung, unterschreiben,
                      unterschrift_daten, welt, zeilen, zweiter_pruefer)

abschluss = festschreiben


def _entwurf(c, pid):
    r = c.get(f"{API}/pruefungen/{pid}")
    assert r.status_code == 200, r.get_json()
    return r.json["pruefung"]


def _png(bild):
    buf = io.BytesIO()
    bild.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _abgewiesen(conn, befehl, args=(), text="unveränderlich"):
    """befehl muss an einem Trigger scheitern (IntegrityError mit text) – rollt nicht zurück."""
    try:
        conn.execute(befehl, args)
    except sqlite3.IntegrityError as exc:
        assert text is None or text in str(exc), (befehl, exc)
        return
    raise AssertionError("an den Triggern vorbei: " + befehl)


# --- 1. Status und Fälligkeit -------------------------------------------------------------------------------------------

def test_status():
    """status.status (Python) und status.status_sql (SQL) ergeben für jeden Fall denselben Status."""
    # Herkunft: test_material.py::test_status_einheitlich.
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        with app.app_context():
            from app import db
            from app.material.services import status as st
            h = date(2026, 10, 16)
            g = "2026-01-01"          # zuletzt geprüft; None = noch nie (Eingangsprüfung offen)
            faelle = [("frei", "2026-10-15", None, g, "ueberfaellig"), ("frei", "2026-10-16", None, g, "bald_faellig"),
                      ("frei", "2026-11-15", None, g, "bald_faellig"), ("frei", "2026-11-16", None, g, "einsatzbereit"),
                      ("frei", None, None, g, "ueberfaellig"), ("frei", "2027-01-01", "2026-10-16", g, "lebensdauer"),
                      ("frei", "2026-01-01", "2026-10-15", g, "lebensdauer"), ("frei", "2027-01-01", "2026-10-17", g, "einsatzbereit"),
                      ("gesperrt", "2027-01-01", None, g, "gesperrt"), ("verloren", "2020-01-01", "2020-01-01", g, "gesperrt"),
                      ("ausgesondert", "2020-01-01", "2020-01-01", g, "ausgesondert"),
                      # Ohne Prüfung ist ein Artikel „neu“ – auch mit Fälligkeit in der Zukunft oder schon überfällig.
                      ("frei", "2027-01-01", None, None, "neu"), ("frei", "2026-10-15", None, None, "neu"),
                      ("frei", None, None, None, "neu"), ("frei", "2027-01-01", "2026-10-17", None, "neu"),
                      # Schwerer als „neu“: Lebensende, Sperre, Aussonderung.
                      ("frei", "2027-01-01", "2026-10-16", None, "lebensdauer"), ("gesperrt", "2027-01-01", None, None, "gesperrt"),
                      ("verloren", None, None, None, "gesperrt"), ("ausgesondert", None, None, None, "ausgesondert")]
            sql = st.status_sql("x")
            for lock, due, retire, geprueft, soll in faelle:
                item = {"lock_state": lock, "next_due_on": due, "retire_by": retire, "last_inspected_on": geprueft}
                assert st.status(item, h, 30) == soll, (item, st.status(item, h, 30))
                r = db.query(f"SELECT {sql} AS s FROM (SELECT :l AS lock_state, :d AS next_due_on, :r AS retire_by, "
                             f":g AS last_inspected_on) x",
                             dict(st.parameter(h, 30), l=lock, d=due, r=retire, g=geprueft), one=True)
                assert r["s"] == soll, (item, r["s"])
    print("Status bestanden.")


def test_faelligkeit():
    """Wird ein Intervall kürzer, zieht die Fälligkeit nach („letzte Prüfung + neues Intervall“, ohne Prüfung „heute +
    Intervall“) – über Produktwechsel, Artikel-, Ordner- und Katalogintervall; eine Fälligkeit liegt nie vor der letzten
    Prüfung, ein veralteter Bearbeiten-Dialog überschreibt keine Prüfung."""
    # Herkunft: test_material.py::test_review_lieferung2_robust (veralteter Dialog), ::test_review_lieferung2 (Befund 5),
    # ::test_review_befunde (Befund 2 und Ende von 3). Reihenfolge: das Katalogintervall des HMS ändert sich zuletzt.
    from app.material.services.interval import plus_monate
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        w, p1, adm, kp, ids, gid = t.w, t.p, t.adm, t.k["katalog"], t.ids, t.gid
        h = heute()
        lager = ordner(w, gid, "Lager")
        # Ein veralteter Bearbeiten-Dialog überschreibt keine Prüfung; eine Fälligkeit liegt nie vor der letzten Prüfung.
        d = neuer_artikel(w, ids["hms"], lager, serial_no="D")
        stand = d["stand"]
        assert abschluss(p1, starten(p1, d["id"]).json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
        r = w.put(f"{API}/artikel/{d['id']}", json={"stand": stand, "notes": "aus altem Dialog", "next_due_on": "2020-01-01"})
        assert r.status_code == 409 and "neu laden" in r.json["error"], r.get_json()
        d = w.get(f"{API}/artikel/{d['id']}").json["artikel"]
        r = w.put(f"{API}/artikel/{d['id']}", json={"stand": d["stand"], "next_due_on": d["last_inspected_on"]})
        assert r.status_code == 400 and "nach der letzten Prüfung" in r.json["error"], r.get_json()
        r = w.put(f"{API}/artikel/{d['id']}", json={"stand": d["stand"], "notes": "neu geladen"})
        assert r.status_code == 200, r.get_json()

        # Intervall des Ordners kürzer: „letzte Prüfung + neues Intervall“ – hier schon überfällig, mit Journal.
        fahrzeug = ordner(w, gid, "Fahrzeug", "fahrzeug")
        a = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="A")
        vor = (h - timedelta(days=200)).isoformat()
        with t.app.app_context():
            from app import db
            db.execute("UPDATE mat_item SET last_inspected_on = ?, next_due_on = ? WHERE id = ?",
                       (vor, plus_monate(date.fromisoformat(vor), 12).isoformat(), a["id"]))
        assert w.put(f"{API}/ordner/{fahrzeug}", json={"interval_months": 6}).status_code == 200
        a = w.get(f"{API}/artikel/{a['id']}").json["artikel"]
        assert a["next_due_on"] == plus_monate(date.fromisoformat(vor), 6).isoformat(), a["next_due_on"]
        assert a["status"] == "ueberfaellig", a["status"]
        assert any(e["action"] == "faelligkeit" and "letzten Prüfung" in (e["nachher"] or {}).get("grund", "")
                   for e in a["journal"])

        # Ohne Prüfung: heute + Intervall – Produktwechsel, Artikelintervall, Ordner, Katalog.
        grenze12 = w.get(f"{API}/artikel/vorschlag?product_id={ids['hms']}&folder_id={gid}").json["vorschlag"]["spaetestens"]
        r = adm.post(f"{API}/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                              "model": "Kurz", "material_kind": "metall_hardware", "interval_months": 3})
        kurz = r.json["produkt"]["id"]
        a = neuer_artikel(w, ids["hms"], gid)
        assert a["next_due_on"] == grenze12
        r = w.put(f"{API}/artikel/{a['id']}", json={"product_id": kurz})
        assert r.status_code == 200 and r.json["artikel"]["next_due_on"] == plus_monate(h, 3).isoformat(), r.get_json()
        assert any(j["action"] == "faelligkeit" for j in r.json["artikel"]["journal"])
        b = neuer_artikel(w, ids["hms"], gid)
        r = w.put(f"{API}/artikel/{b['id']}", json={"interval_months": 1})
        assert r.json["artikel"]["next_due_on"] == plus_monate(h, 1).isoformat()
        c = neuer_artikel(w, ids["hms"], gid)
        assert w.put(f"{API}/ordner/{gid}", json={"interval_months": 2}).status_code == 200
        assert w.get(f"{API}/artikel/{c['id']}").json["artikel"]["next_due_on"] == plus_monate(h, 2).isoformat()
        assert w.put(f"{API}/ordner/{gid}", json={"interval_months": None}).status_code == 200
        d = neuer_artikel(w, ids["hms"], gid)
        assert kp.put(f"{API}/produkte/{ids['hms']}", json={"interval_months": 6}).status_code == 200
        assert w.get(f"{API}/artikel/{d['id']}").json["artikel"]["next_due_on"] == plus_monate(h, 6).isoformat()
        # Ohne Fälligkeit (Altbestand) lässt sich keine beliebige setzen.
        with t.app.app_context():
            db.execute("UPDATE mat_item SET next_due_on = NULL WHERE id = ?", (d["id"],))
        assert w.put(f"{API}/artikel/{d['id']}", json={"next_due_on": "2099-01-01"}).status_code == 400
        assert w.put(f"{API}/artikel/{d['id']}", json={"next_due_on": h.isoformat()}).status_code == 200
    print("Fälligkeit bestanden.")


def test_bald_faellig():
    """„Bald fällig ab … Tagen“ in der Leitstelle: nur 0–365 (sonst 400), gespeichert = angezeigt = wirksam; 0 heißt nur
    am Fälligkeitstag; ein unbrauchbarer Wert in der Datenbank gilt nicht, in keinem Arbeitsprozess."""
    # Herkunft: test_material_vor_merge.py::test_bald_faellig_bereich (Befund 2 übrige Module), test_material.py::
    # test_review_befunde (Befund 12). Das Feld der Leitstelle (min/max) misst test_mat_pruefung_browser.py.
    from app import db, einstellungen
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        url = "/api/admin/einstellungen"

        def feld(d):
            return [f for f in d["felder"] if f["schluessel"] == "MATERIAL_BALD_FAELLIG_TAGE"][0]
        for roh in ("-5", "366", "1000", "abc", "1.5"):
            r = adm.put(url, json={"werte": {"MATERIAL_BALD_FAELLIG_TAGE": roh}})
            assert r.status_code == 400, (roh, r.get_json())
            assert "zwischen 0 und 365" in r.json["error"] or "braucht eine Zahl" in r.json["error"], r.json
        assert feld(adm.get(url).json)["quelle"] != "gespeichert"
        assert w.get(f"{API}/start").json["schwelle_tage"] == 30
        for roh, zahl in (("365", 365), (" 045 ", 45), ("0", 0)):
            r = adm.put(url, json={"werte": {"MATERIAL_BALD_FAELLIG_TAGE": roh}})
            assert r.status_code == 200, r.get_json()
            f = feld(r.json)
            assert (f["wert"], f["quelle"], f["bereich"]) == (str(zahl), "gespeichert", [0, 365]), f
            assert w.get(f"{API}/start").json["schwelle_tage"] == zahl
        # Ein unbrauchbarer Wert aus der Zeit vor der Prüfung (von Hand in der Datenbank): nicht angezeigt, nicht
        # wirksam – in jedem Arbeitsprozess der Grundstand, nicht der zuletzt geltende Wert (hier 0).
        with app.app_context():
            db.execute("UPDATE einstellungen SET wert = '-5' WHERE schluessel = 'MATERIAL_BALD_FAELLIG_TAGE'")
        f = feld(adm.get(url).json)
        assert (f["wert"], f["quelle"]) == ("30", "vorgabe"), f
        assert w.get(f"{API}/start").json["schwelle_tage"] == 30
        with app.app_context():
            assert einstellungen.NACH_SCHLUESSEL["MATERIAL_BALD_FAELLIG_TAGE"].wert("1000") is None
    print("„Bald fällig“ 0–365 bestanden.")


class _Sammler(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.zeilen = []

    def emit(self, record):
        self.zeilen.append(record.getMessage())


def test_bald_faellig_aus_der_env():
    """MATERIAL_BALD_FAELLIG_TAGE in der Umgebung: 0–365 gilt (Leitstelle „umgebung“); alles andere – auch „abc“ – gilt
    nicht: Warnung im Log, Vorgabe 30, Leitstelle zeigt 30 als Vorgabe. Leer heißt Vorgabe ohne Warnung. Ein gültiger
    gespeicherter Wert liegt darüber."""
    # Herkunft: test_material_vor_merge_2.py::test_bald_faellig_aus_der_env (Nachbesserung vor dem Merge, Runde 2).
    sammler = _Sammler()
    log = logging.getLogger("app")
    log.addHandler(sammler)
    alt = os.environ.get("MATERIAL_BALD_FAELLIG_TAGE")
    try:
        for roh, wirksam, warnung in (("abc", 30, True), ("1000", 30, True), ("366", 30, True), ("-5", 30, True),
                                      ("1.5", 30, True), ("1e2", 30, True), ("", 30, False), ("0", 0, False),
                                      ("365", 365, False), (" 45 ", 45, False)):
            os.environ["MATERIAL_BALD_FAELLIG_TAGE"] = roh
            sammler.zeilen.clear()
            with tempfile.TemporaryDirectory() as tmp:
                app = make_app(tmp)                      # startet – auch bei „abc“
                assert app.config["MATERIAL_BALD_FAELLIG_TAGE"] == wirksam, (roh, app.config["MATERIAL_BALD_FAELLIG_TAGE"])
                treffer = [z for z in sammler.zeilen if "MATERIAL_BALD_FAELLIG_TAGE" in z]
                assert bool(treffer) == warnung, (roh, sammler.zeilen)
                if warnung:
                    assert "es gilt die Vorgabe 30" in treffer[0] and repr(roh.strip()) in treffer[0], treffer
                adm = anmelden(app, "admin@example.org", "geheim123")
                felder = adm.get("/api/admin/einstellungen").json["felder"]
                f = [x for x in felder if x["schluessel"] == "MATERIAL_BALD_FAELLIG_TAGE"][0]
                erwartet = (roh, "umgebung") if not warnung and roh else (str(wirksam), "vorgabe")
                assert (f["wert"], f["quelle"]) == erwartet, (roh, f)
                assert adm.get(f"{API}/start").json["schwelle_tage"] == wirksam
                r = adm.put("/api/admin/einstellungen", json={"werte": {"MATERIAL_BALD_FAELLIG_TAGE": "12"}})
                assert r.status_code == 200, r.get_json()
                assert adm.get(f"{API}/start").json["schwelle_tage"] == 12
    finally:
        log.removeHandler(sammler)
        if alt is None:
            os.environ.pop("MATERIAL_BALD_FAELLIG_TAGE", None)
        else:
            os.environ["MATERIAL_BALD_FAELLIG_TAGE"] = alt
    print("„Bald fällig“ aus der .env bestanden.")


# --- 2. Prüfen ------------------------------------------------------------------------------------------------------------

def test_pruefen():
    """Neu angelegt heißt „neu“; prüfen dürfen nur Prüfer mit Urkundennummer; die erste Prüfung ist die Eingangsprüfung;
    das Formular des Produkts schlägt das der Kategorie; vorbelegt mit dem Soll; eine benutzte Formularversion bleibt;
    Reservierung („in Prüfung bei …“); Pflichtpunkt, Zahl, Mangel mit Foto; „instandsetzen“ sperrt, Freiprüfung bringt
    zurück; die nächste Prüfung lässt sich vorziehen, nicht verschieben; Prüfart am Entwurf; Verwerfen; Lesen."""
    # Herkunft: test_material.py::test_pruefung (Lieferung 2).
    from app.material.services.interval import plus_monate
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        k, w, p1, ids, system = t.k, t.w, t.p, t.ids, t.system
        p2 = zweiter_pruefer(t.app, t.adm)
        f = {x["title"]: x["id"] for x in zeilen(t.app, "SELECT id, title FROM mat_form")}
        fahrzeug = ordner(w, t.gid, "Fahrzeug 1", "fahrzeug")
        h = heute()
        a = neuer_artikel(w, ids["gurt"], fahrzeug, manufactured_on=f"{h.year - 2}-01")
        iid = a["id"]
        # Neu angelegt heißt „neu“, nicht einsatzbereit: Die Eingangsprüfung steht aus.
        assert a["status"] == "neu" and a["last_inspected_on"] is None, a
        assert a["pruefarten"] == {"arten": ["eingang"], "vorschlag": "eingang"}
        z = w.get(f"{API}/start").json["zaehlung"]
        assert z["neu"] == 1 and z["einsatzbereit"] == 0, z
        assert [x["id"] for x in w.get(f"{API}/faellig").json["artikel"]] == [iid]
        assert [x["id"] for x in w.get(f"{API}/ordner/{fahrzeug}?status=neu").json["ordner"]["artikel"]] == [iid]
        # Prüfen dürfen nur Prüfer mit Urkundennummer.
        for c in (w, k["fuehrung"], k["katalog"], k["adm"]):
            assert starten(c, iid).status_code == 403
        assert starten(k["nutzer"], iid).status_code == 403
        # Die erste Prüfung ist die Eingangsprüfung – eine andere Art wird abgewiesen.
        r = starten(p1, iid, art="periodisch")
        assert r.status_code == 400 and "Eingangsprüfung" in r.json["error"], r.get_json()
        r = starten(p1, iid)
        assert r.status_code == 201, r.get_json()
        pr = r.json["pruefung"]
        assert pr["art"] == "eingang" and pr["entwurf"] and pr["eigen"] and pr["pruefer"] == "pruefer"
        # Das spezifische Formular des Produkts schlägt das generische der Kategorie.
        assert pr["formular"]["id"] == f["Gurt spezifisch"], pr["formular"]
        assert [x["text"] for x in pr["punkte"]] == ["Testpunkt Schnitt", "Testpunkt Kennzeichnung", "Testpunkt Messwert",
                                                     "Testpunkt Bemerkung"]
        # Alle Punkte sind mit ihrem Sollwert vorbelegt – der Prüfer ändert nur Abweichungen.
        assert all(x["befund"] == "ok" for x in pr["punkte"])
        assert [x["wert"] for x in pr["punkte"] if x["art"] == "yesno"] == ["nein", "ja"]
        # Eine benutzte Formularversion bleibt, wie sie ist.
        assert k["katalog"].put(f"{API}/formulare/{f['Gurt spezifisch']}", json={"titel": "x"}).status_code == 409
        # Noch einmal starten: derselbe Entwurf. Eine zweite Prüferin bekommt „in Prüfung bei …“.
        r = starten(p1, iid)
        assert r.status_code == 200 and r.json["pruefung"]["id"] == pr["id"]
        r = starten(p2, iid)
        assert r.status_code == 409 and "In Prüfung bei pruefer" in r.json["error"], r.get_json()
        assert w.get(f"{API}/artikel/{iid}").json["artikel"]["entwurf"]["pruefer"] == "pruefer"
        pid, pk = pr["id"], punkte_von(pr)
        url = f"{API}/pruefungen/{pid}/punkte"
        # Fremde ändern am Entwurf nichts – auch keine andere Prüferin.
        assert p2.put(f"{url}/{pk['Testpunkt Messwert']}", json={"wert": "1"}).status_code == 403
        # Ein Pflichtpunkt ohne Wert blockiert den Abschluss.
        r = abschluss(p1, pid, ergebnis="einsatzbereit")
        assert r.status_code == 400 and "Testpunkt Messwert" in r.json["error"], r.get_json()
        assert p1.put(f"{url}/{pk['Testpunkt Messwert']}", json={"wert": "abc"}).status_code == 400
        assert p1.put(f"{url}/{pk['Testpunkt Messwert']}", json={"wert": "12,5"}).json["punkt"]["wert"] == "12,5"
        # Der erste Punkt (im Formular einst „kritisch“) weicht ab → Mangel. Ohne Foto lässt sich nicht abschließen.
        r = p1.put(f"{url}/{pk['Testpunkt Schnitt']}", json={"wert": "ja", "notiz": "Schnitt im Band"})
        assert r.status_code == 200 and r.json["punkt"]["befund"] == "mangel", r.get_json()
        r = abschluss(p1, pid, ergebnis="instandsetzen")
        assert r.status_code == 400 and "Foto" in r.json["error"], r.get_json()
        r = p1.post(f"{url}/{pk['Testpunkt Schnitt']}/foto", data={"file": (jpeg(), "mangel.jpg")}, headers=H,
                    content_type="multipart/form-data")
        assert r.status_code == 200 and r.json["punkt"]["foto"]["vorschau"], r.get_json()
        assert k["fuehrung"].get(r.json["punkt"]["foto"]["vorschau"]).status_code == 200
        # Bei einem Mangel wählt der Prüfer das Ergebnis selbst – „einsatzbereit“ ist nicht gesperrt (seit 03.11.2026).
        assert p1.get(f"{API}/pruefungen/{pid}").json["pruefung"]["einsatzbereit_gesperrt"] == []
        # „instandsetzen“ sperrt und verschiebt nach „Gesperrt“; der Herkunftsordner bleibt gemerkt.
        r = abschluss(p1, pid, ergebnis="instandsetzen", bemerkung="zum Hersteller")
        assert r.status_code == 200 and r.json["pruefung"]["ergebnis"] == "instandsetzen", r.get_json()
        assert not r.json["pruefung"]["entwurf"]
        a = w.get(f"{API}/artikel/{iid}").json["artikel"]
        assert a["status"] == "gesperrt" and a["lock_state"] == "gesperrt", a
        assert a["folder_id"] == system["gesperrt"] and a["origin_folder_id"] == fahrzeug, a
        assert a["last_inspected_on"] == h.isoformat() and "instandsetzen" in a["lock_reason"]
        # Abgeschlossen heißt: nichts mehr zu ändern, nichts mehr zu verwerfen.
        assert p1.put(f"{url}/{pk['Testpunkt Messwert']}", json={"wert": "13"}).status_code == 409
        assert p1.delete(f"{API}/pruefungen/{pid}", headers=H).status_code == 409
        # Von Hand zurückverschieben scheitert – auch für den Materialwart.
        r = w.post(f"{API}/artikel/verschieben", json={"ids": [iid], "folder_id": fahrzeug})
        assert r.status_code == 409 and "Freiprüfung" in r.json["error"], r.get_json()
        # Freiprüfung: Vorschlag „Reparatur“; „einsatzbereit“ bringt den Artikel zurück in den Herkunftsordner.
        assert a["pruefarten"]["vorschlag"] == "reparatur" and "eingang" not in a["pruefarten"]["arten"]
        r = starten(p2, iid)
        assert r.status_code == 201 and r.json["pruefung"]["art"] == "reparatur" and r.json["pruefung"]["freipruefung"]
        pr2 = r.json["pruefung"]
        pid2 = pr2["id"]
        p2.put(f"{API}/pruefungen/{pid2}/punkte/{punkte_von(pr2)['Testpunkt Messwert']}", json={"wert": "12"})
        # Die nächste Prüfung lässt sich vorziehen, nicht verschieben.
        vorschlag = date.fromisoformat(pr2["vorschlag_naechste"])
        assert pr2["vorschlag_naechste"] == plus_monate(h, 12).isoformat(), pr2["vorschlag_naechste"]   # Kategorie: 12 Monate
        r = abschluss(p2, pid2, ergebnis="einsatzbereit", next_due_on=(vorschlag + timedelta(days=1)).isoformat())
        assert r.status_code == 400 and "vorziehen" in r.json["error"], r.get_json()
        r = abschluss(p2, pid2, ergebnis="einsatzbereit", next_due_on=h.isoformat())
        assert r.status_code == 400
        frueher = (h + timedelta(days=90)).isoformat()
        r = abschluss(p2, pid2, ergebnis="einsatzbereit", next_due_on=frueher)
        assert r.status_code == 200, r.get_json()
        a = w.get(f"{API}/artikel/{iid}").json["artikel"]
        assert a["status"] == "einsatzbereit" and a["lock_state"] == "frei", a
        assert a["folder_id"] == fahrzeug and a["origin_folder_id"] is None and a["next_due_on"] == frueher, a
        assert [x["art"] for x in a["pruefungen"]] == ["reparatur", "eingang"], a["pruefungen"]
        assert [x["ergebnis"] for x in a["pruefungen"]] == ["einsatzbereit", "instandsetzen"]
        aktionen = [e["action"] for e in a["journal"] if e["entity"] == "item"]
        assert "gesperrt" in aktionen and "freigeprueft" in aktionen, aktionen
        # Prüfen geht jederzeit, auch wenn nichts fällig ist – Vorschlag „außerplanmäßig“.
        assert a["pruefarten"]["vorschlag"] == "ausserplanmaessig", a["pruefarten"]
        r = starten(p1, iid)
        assert r.status_code == 201 and r.json["pruefung"]["art"] == "ausserplanmaessig"
        pid3 = r.json["pruefung"]["id"]
        # Die Prüfart lässt sich am Entwurf ändern – aber nicht in eine Eingangsprüfung.
        assert p1.put(f"{API}/pruefungen/{pid3}", json={"art": "eingang"}).status_code == 400
        assert p1.put(f"{API}/pruefungen/{pid3}", json={"art": "periodisch"}).json["pruefung"]["art"] == "periodisch"
        # Den eigenen Entwurf verwirft der Prüfer selbst; dann ist der Artikel wieder frei.
        assert p2.delete(f"{API}/pruefungen/{pid3}", headers=H).status_code == 403
        assert p1.delete(f"{API}/pruefungen/{pid3}", headers=H).status_code == 200
        assert w.get(f"{API}/artikel/{iid}").json["artikel"]["entwurf"] is None
        assert p1.get(f"{API}/pruefungen/{pid3}").status_code == 404
        # Lesen dürfen alle mit Zugang zum Modul, Nutzer ohne Recht nicht.
        assert k["fuehrung"].get(f"{API}/pruefungen/{pid}").status_code == 200
        assert k["nutzer"].get(f"{API}/pruefungen/{pid}").status_code == 403
        assert k["fuehrung"].get(f"/materialablage/pruefung/{pid}").status_code == 200
        assert k["fuehrung"].get(f"/materialablage/artikel/{iid}/pruefung/neu").status_code == 200
    print("Prüfen bestanden.")


def test_pruefpunkte():
    """Ein Mangel braucht Foto UND Bemerkung (Leerraum zählt nicht); Wert und Bemerkung werden schon beim Tippen
    gespeichert, ohne Spur im Journal; ein alter Entwurf mit „kritisch“ an der Ergebniszeile sperrt „einsatzbereit“ nicht,
    und nichts nennt „kritisch“; bei Zahl und Text ist das Soll nur ein Hinweis – vorbelegt wird nur eine reine Zahl."""
    # Herkunft: test_material_l5.py::test_mangel_braucht_bemerkung und ::test_pruefform_tippen_speichern (Lieferung 5),
    # test_material_ohne_kritisch.py::test_pruefung_einsatzbereit_trotz_alter_markierung (Entscheidung vom 03.11.2026),
    # test_material.py::test_review_lieferung2 (Befund 1).
    from app.material.services import pdf
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, w, p1, ids, gid = t.app, t.w, t.p, t.ids, t.gid

        # Mangel mit Foto, aber ohne Bemerkung: nicht festschreibbar; nur Leerraum zählt nicht.
        a = neuer_artikel(w, ids["gurt"], gid, manufactured_on="2025-01")
        pr = starten(p1, a["id"]).json["pruefung"]
        pk = punkte_von(pr)
        url = f"{API}/pruefungen/{pr['id']}/punkte"
        assert p1.put(f"{url}/{pk['Testpunkt Messwert']}", json={"wert": "1"}).status_code == 200
        r = p1.put(f"{url}/{pk['Testpunkt Schnitt']}", json={"wert": "ja"})
        assert r.status_code == 200 and r.json["punkt"]["befund"] == "mangel", r.get_json()
        r = p1.post(f"{url}/{pk['Testpunkt Schnitt']}/foto", data={"file": (jpeg(), "m.jpg")}, headers=H,
                    content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        r = abschluss(p1, pr["id"], ergebnis="instandsetzen")
        assert r.status_code == 400 and "Bemerkung" in r.json["error"] and "Testpunkt Schnitt" in r.json["error"], r.get_json()
        assert p1.put(f"{url}/{pk['Testpunkt Schnitt']}", json={"notiz": "   "}).status_code == 200
        assert abschluss(p1, pr["id"], ergebnis="instandsetzen").status_code == 400
        assert p1.put(f"{url}/{pk['Testpunkt Schnitt']}", json={"notiz": "Schnitt im Band, 2 cm"}).status_code == 200
        r = abschluss(p1, pr["id"], ergebnis="instandsetzen")
        assert r.status_code == 200, r.get_json()

        # Speichern beim Tippen (material.js, entprellt, keepalive): ein PUT nur mit „notiz“ bzw. „wert“ lässt das andere
        # stehen, derselbe Stand zweimal ändert nichts, eine halbe Zahl wird abgelehnt, der Entwurf trägt den letzten Stand,
        # Zwischenstände füllen das Journal nicht.
        a = neuer_artikel(w, ids["gurt"], gid, manufactured_on="2025-01")
        pr = starten(p1, a["id"]).json["pruefung"]
        pk = punkte_von(pr)
        url = f"{API}/pruefungen/{pr['id']}/punkte"

        def journal_anzahl():
            return zeilen(app, "SELECT COUNT(*) AS n FROM mat_audit")[0]["n"]
        vorher = journal_anzahl()
        schnitt = pk["Testpunkt Schnitt"]
        r = p1.put(f"{url}/{schnitt}", json={"wert": "ja"})
        assert r.status_code == 200 and r.json["punkt"]["befund"] == "mangel", r.get_json()
        for stand in ("Schnitt", "Schnitt im Band", "Schnitt im Band, 2 cm", "Schnitt im Band, 2 cm"):
            r = p1.put(f"{url}/{schnitt}", json={"notiz": stand})
            assert r.status_code == 200, r.get_json()
            assert r.json["punkt"]["notiz"] == stand and r.json["punkt"]["befund"] == "mangel" and r.json["punkt"]["wert"] == "ja"
        mw = pk["Testpunkt Messwert"]
        assert p1.put(f"{url}/{mw}", json={"wert": "1"}).status_code == 200
        assert p1.put(f"{url}/{mw}", json={"wert": "1,"}).status_code == 200
        r = p1.put(f"{url}/{mw}", json={"wert": "-"})
        assert r.status_code == 400 and "Zahl" in r.json["error"], r.get_json()
        r = p1.put(f"{url}/{mw}", json={"wert": "1,5"})
        assert r.status_code == 200 and r.json["punkt"]["wert"] == "1,5", r.get_json()
        r = p1.put(f"{url}/{mw}", json={"notiz": "an der dünnsten Stelle"})
        assert r.status_code == 200 and r.json["punkt"]["wert"] == "1,5" and r.json["punkt"]["notiz"] == "an der dünnsten Stelle"
        for stand in ("Schnapper", "Schnapper gereinigt"):
            assert p1.put(f"{API}/pruefungen/{pr['id']}", json={"bemerkung": stand}).status_code == 200
        d = _entwurf(p1, pr["id"])
        pkt = {x["id"]: x for x in d["punkte"]}
        assert pkt[schnitt]["notiz"] == "Schnitt im Band, 2 cm" and pkt[mw]["wert"] == "1,5" and d["bemerkung"] == "Schnapper gereinigt"
        assert journal_anzahl() == vorher, (journal_anzahl(), vorher)
        # Ohne X-Requested-With (etwa ein fremdes Formular) wird nichts gespeichert – keepalive ändert daran nichts.
        r = p1.put(f"{url}/{schnitt}", data='{"notiz": "fremd"}', headers={"Content-Type": "text/plain"})
        assert r.status_code in (400, 403), r.status_code
        assert p1.delete(f"{API}/pruefungen/{pr['id']}", headers=H).status_code == 200

        # Ein Entwurf von vor dem Umbau trägt „kritisch“ noch an der Ergebniszeile: „einsatzbereit“ bleibt wählbar, und
        # weder Befunde noch Protokoll, Lebenslauf oder Jahresbericht nennen „kritisch“; das Protokoll bleibt, wie es ist.
        a = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{heute().year - 2}-01")
        pr = starten(p1, a["id"]).json["pruefung"]
        pk = punkte_von(pr)
        with app.app_context():
            from app import db
            db.execute("UPDATE mat_inspection_result SET is_critical = 1 WHERE id = ?", (pk["Testpunkt Schnitt"],))
        assert zeilen(app, "SELECT is_critical FROM mat_inspection_result WHERE id = ?", (pk["Testpunkt Schnitt"],))[0]["is_critical"] == 1
        url = f"{API}/pruefungen/{pr['id']}/punkte"
        r = p1.put(f"{url}/{pk['Testpunkt Schnitt']}", json={"wert": "ja", "notiz": "Platzhalter Schnitt"})
        assert r.status_code == 200 and r.json["punkt"]["befund"] == "mangel" and "kritisch" not in r.json["punkt"]
        r = p1.post(f"{url}/{pk['Testpunkt Schnitt']}/foto", data={"file": (jpeg(), "m.jpg")}, headers=H,
                    content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        assert p1.put(f"{url}/{pk['Testpunkt Messwert']}", json={"wert": "3"}).status_code == 200
        d = _entwurf(p1, pr["id"])
        assert d["einsatzbereit_gesperrt"] == [] and all("kritisch" not in x for x in d["punkte"]), d
        gesetzt, original = [], pdf._setzen

        def mitschreiben(html):
            gesetzt.append(html)
            return original(html)
        pdf._setzen = mitschreiben
        try:
            r = festschreiben(p1, pr["id"], ergebnis="einsatzbereit")
        finally:
            pdf._setzen = original
        assert r.status_code == 200 and r.json["pruefung"]["ergebnis"] == "einsatzbereit", r.get_json()
        assert all("kritisch" not in x for x in r.json["pruefung"]["punkte"])
        artikel = w.get(f"{API}/artikel/{a['id']}").json["artikel"]
        assert artikel["lock_state"] == "frei" and artikel["status"] == "einsatzbereit", artikel
        html = [h for h in gesetzt if 'class="liste befunde' in h]
        assert len(html) == 1 and "kritisch" not in html[0].lower(), [h[:200] for h in html]
        zeile = protokoll_zeile(app, pr["id"])
        pfad = os.path.join(tmp, zeile["pdf_path"])
        text = _flach(" ".join(pdf_seiten(pfad)))
        assert "kritisch" not in text.lower() and "Platzhalter Schnitt" in text and "1 Mangel" in text, text[:2000]
        with open(pfad, "rb") as fh:
            vorher_pdf = fh.read()
        assert hashlib.sha256(vorher_pdf).hexdigest() == zeile["file_sha256"]
        # Lesen der Prüfung, des Lebenslaufs und des Jahresberichts rendert das Protokoll nicht neu.
        assert p1.get(f"{API}/pruefungen/{pr['id']}").status_code == 200
        r = w.get(f"/materialablage/artikel/{a['id']}/lebenslauf.pdf")
        assert r.status_code == 200 and r.data.startswith(b"%PDF"), r.status_code
        ll = os.path.join(tmp, "lebenslauf.pdf")
        with open(ll, "wb") as fh:
            fh.write(r.data)
        assert "kritisch" not in _flach(" ".join(pdf_seiten(ll))).lower()
        assert w.get(f"{API}/ordner/{gid}/bericht").status_code == 200
        r = w.get(f"/materialablage/pruefung/{pr['id']}/pdf")
        assert r.status_code == 200 and r.data == vorher_pdf
        with open(pfad, "rb") as fh:
            assert fh.read() == vorher_pdf
        assert protokoll_zeile(app, pr["id"])["file_sha256"] == zeile["file_sha256"]

        # Bei Zahl und Text ist das Soll ein Hinweis, kein Messwert – nur eine reine Zahl wird vorbelegt (das Formular
        # „Zahlen“ wird Standard der Karabiner).
        formular_neu(t.k["katalog"], {"kategorie_id": ids["karabiner"]}, "Zahlen", [
            {"text": "Öffnungsweite", "art": "number", "soll": "max. 22 mm"}, {"text": "Bandbreite", "art": "number", "soll": "45"},
            {"text": "Zustand", "art": "text", "soll": "Hinweis für den Prüfer", "pflicht": False}])
        a = neuer_artikel(w, ids["hms"], gid, serial_no="ZAHL")
        pr = starten(p1, a["id"]).json["pruefung"]
        assert {x["text"]: x["wert"] for x in pr["punkte"]} == {"Öffnungsweite": "", "Bandbreite": "45", "Zustand": ""}
        r = abschluss(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 400 and "Öffnungsweite" in r.json["error"], r.get_json()
        p1.put(f"{API}/pruefungen/{pr['id']}/punkte/{punkte_von(pr)['Öffnungsweite']}", json={"wert": "21"})
        assert abschluss(p1, pr["id"], ergebnis="einsatzbereit").status_code == 200
    print("Prüfpunkte bestanden.")


# --- 3. Ergebnis, Grund und „Nächste Prüfung“ am Entwurf --------------------------------------------------------------------

def test_entwurf_abschluss():
    """PUT …/pruefungen/<id> nimmt „ergebnis“ (wählbar oder leer), „grund“ und „next_due_on“ einzeln wie die übrigen
    Felder – nur der Prüfer des Entwurfs; eine zweite Sitzung sieht denselben Stand; Festschreiben ohne die Angaben nimmt
    den Stand am Server und leert die Entwurfsspalten; danach kein Schreiben mehr (409, Trigger)."""
    # Herkunft: test_plan_p5d_pruefung.py::test_dienst (Plan Phase 5d, F30, Entscheidung 3 vom 06.12.2026).
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, w, p1, leser = t.app, t.w, t.p, t.f
        p2 = zweiter_pruefer(app, t.adm)
        a = neuer_artikel(w, t.ids["hms"], t.gid)
        r = starten(p1, a["id"])
        assert r.status_code == 201, r.get_json()
        pr = r.json["pruefung"]
        pid = pr["id"]
        assert (pr["entwurf_ergebnis"], pr["entwurf_naechste"], pr["grund"]) == (None, None, ""), pr
        morgen = (heute() + timedelta(days=1)).isoformat()
        r = p1.put(f"{API}/pruefungen/{pid}", json={"ergebnis": "instandsetzen"})
        assert r.status_code == 200 and r.json["pruefung"]["entwurf_ergebnis"] == "instandsetzen", r.get_json()
        r = p1.put(f"{API}/pruefungen/{pid}", json={"grund": "Platzhalter Grund"})
        assert r.status_code == 200 and r.json["pruefung"]["grund"] == "Platzhalter Grund", r.get_json()
        r = p1.put(f"{API}/pruefungen/{pid}", json={"next_due_on": morgen})
        assert r.status_code == 200, r.get_json()
        pr = r.json["pruefung"]
        assert (pr["entwurf_ergebnis"], pr["entwurf_naechste"], pr["grund"]) == ("instandsetzen", morgen, "Platzhalter Grund")
        # Eine zweite Sitzung desselben Kontos (anderes Gerät) sieht denselben Stand.
        pr = _entwurf(anmelden(app, "pruefer@example.org", "passwort1"), pid)
        assert (pr["entwurf_ergebnis"], pr["entwurf_naechste"], pr["grund"]) == ("instandsetzen", morgen, "Platzhalter Grund")
        # Ungültiges lehnt der Server ab, ohne etwas zu ändern.
        for body in ({"ergebnis": "aussondern"}, {"ergebnis": "gut"}, {"next_due_on": "01.02.2030"}, {"grund": "x" * 301}):
            r = p1.put(f"{API}/pruefungen/{pid}", json=body)
            assert r.status_code == 400, (body, r.get_json())
        assert _entwurf(p1, pid)["entwurf_ergebnis"] == "instandsetzen"
        # Rechte wie bei den übrigen Feldern: eine andere Prüferin (403), wer nur liest (403), nie ohne Anmeldung.
        for c, code in ((p2, 403), (leser, 403), (app.test_client(), 401)):
            r = c.put(f"{API}/pruefungen/{pid}", json={"ergebnis": "einsatzbereit"})
            assert r.status_code == code, (code, r.status_code, r.get_json())
        assert _entwurf(p1, pid)["entwurf_ergebnis"] == "instandsetzen"
        # Festschreiben ohne die drei Angaben in der Anfrage: es gilt der Stand am Server.
        r = p1.put(f"{API}/pruefungen/{pid}", json={"ergebnis": "einsatzbereit"})
        assert r.status_code == 200, r.get_json()
        nutzung_setzen(p1, pid)
        r = p1.post(f"{API}/pruefungen/{pid}/festschreiben", json={})
        assert r.status_code == 200, r.get_json()
        pr = r.json["pruefung"]
        assert (pr["ergebnis"], pr["naechste"], pr["grund"]) == ("einsatzbereit", morgen, ""), pr
        assert "entwurf_ergebnis" not in pr and "entwurf_naechste" not in pr
        assert zeilen(app, "SELECT draft_result, draft_next_due_on FROM mat_inspection WHERE id = ?", (pid,)) == [
            {"draft_result": None, "draft_next_due_on": None}]
        # Danach: kein Schreiben mehr – weder über die Schnittstelle noch an der Datenbank vorbei.
        assert p1.put(f"{API}/pruefungen/{pid}", json={"ergebnis": "instandsetzen"}).status_code == 409
        with app.app_context():
            from app import db
            for befehl in ("UPDATE mat_inspection SET draft_result = 'instandsetzen' WHERE id = ?",
                           "UPDATE mat_inspection SET draft_next_due_on = '2030-01-01' WHERE id = ?"):
                try:
                    db.execute(befehl, (pid,))
                    raise AssertionError(f"müsste scheitern: {befehl}")
                except sqlite3.IntegrityError as e:
                    assert "unveränderlich" in str(e), e
        # Ohne Ergebnis im Entwurf und in der Anfrage: „Ergebnis“ fehlt. Mit Ergebnis in der Anfrage gilt die Anfrage; ein
        # „instandsetzen“ ohne Mangel braucht seinen Grund – aus dem Entwurf genügt er.
        pid2 = starten(p1, a["id"]).json["pruefung"]["id"]
        nutzung_setzen(p1, pid2)
        r = p1.post(f"{API}/pruefungen/{pid2}/festschreiben", json={})
        assert r.status_code == 400 and "Ergebnis" in r.json["error"], r.get_json()
        assert p1.put(f"{API}/pruefungen/{pid2}", json={"ergebnis": "einsatzbereit", "grund": "Platzhalter B"}).status_code == 200
        r = p1.post(f"{API}/pruefungen/{pid2}/festschreiben", json={"ergebnis": "instandsetzen"})
        assert r.status_code == 200 and (r.json["pruefung"]["ergebnis"], r.json["pruefung"]["grund"]) == (
            "instandsetzen", "Platzhalter B"), r.get_json()
        # Ein Datum außerhalb der Grenzen im Entwurf lehnt erst das Festschreiben ab (wie vorher das mitgeschickte).
        pid3 = starten(p1, a["id"]).json["pruefung"]["id"]
        nutzung_setzen(p1, pid3)
        gestern = (heute() - timedelta(days=1)).isoformat()
        assert p1.put(f"{API}/pruefungen/{pid3}", json={"ergebnis": "einsatzbereit", "next_due_on": gestern}).status_code == 200
        r = p1.post(f"{API}/pruefungen/{pid3}/festschreiben", json={})
        assert r.status_code in (400, 409) and "nächste prüfung" in r.json["error"].lower(), r.get_json()
    print("Ergebnis, Grund und „Nächste Prüfung“ am Entwurf bestanden.")


def test_migration_42():
    """Schritt 42: Spalten draft_result/draft_next_due_on und Trigger mat_inspection_entwurf_fest – frisch, 41 → 42 mit
    Altbestand (ein Entwurf, eine festgeschriebene Prüfung; nichts ändert sich), zweiter Lauf."""
    # Herkunft: test_plan_p5d_pruefung.py::test_migration.
    from app.material import models
    from mat_welt import bis_schritt
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        with app.app_context():
            from app import db
            assert db.query("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'", one=True)["wert"] == "42"
            spalten = [r["name"] for r in db.query("PRAGMA table_info(mat_inspection)")]
            assert {"draft_result", "draft_next_due_on"} <= set(spalten), spalten
            namen = {r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type = 'trigger'")}
            assert "mat_inspection_entwurf_fest" in namen
    with tempfile.TemporaryDirectory() as tmp:
        def altbestand():
            t = welt(tmp)
            a = neuer_artikel(t.w, t.ids["hms"], t.gid)
            b = neuer_artikel(t.w, t.ids["hms"], t.gid)
            pid = starten(t.p, a["id"]).json["pruefung"]["id"]
            return pid, pruefung_festschreiben(t.p, b["id"])
        pid, fest = bis_schritt(41)(altbestand)
        pfad = os.path.join(tmp, "stroemis.db")
        con = sqlite3.connect(pfad)
        assert con.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "41"
        # bis_schritt rüstet die Spalten nach (die Dienste lesen sie) – den Trigger gibt es auf Stand 41 nicht.
        assert not con.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_inspection_entwurf_fest'").fetchone()
        vorher = con.execute("SELECT * FROM mat_inspection ORDER BY id").fetchall()
        con.close()
        app = make_app(tmp)                                  # 41 → 42
        with app.app_context():
            from app import db
            assert db.query("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'", one=True)["wert"] == "42"
            assert db.query("SELECT 1 FROM sqlite_master WHERE name = 'mat_inspection_entwurf_fest'", one=True)
            nachher = [tuple(r) for r in db.get_db().execute("SELECT * FROM mat_inspection ORDER BY id").fetchall()]
        assert nachher == [tuple(r) for r in vorher]            # am Altbestand ändert sich nichts
        app = make_app(tmp)
        with app.app_context():
            from app import db
            con = db.get_db()
            models._schritt_42(con)
            assert [tuple(r) for r in con.execute("SELECT * FROM mat_inspection ORDER BY id").fetchall()] == nachher
            assert [r["name"] for r in db.query("PRAGMA table_info(mat_inspection)")].count("draft_result") == 1
            try:
                db.execute("UPDATE mat_inspection SET draft_result = 'instandsetzen' WHERE id = ?", (fest,))
                raise AssertionError("müsste scheitern")
            except sqlite3.IntegrityError:
                pass
            db.execute("UPDATE mat_inspection SET draft_result = 'instandsetzen' WHERE id = ?", (pid,))   # Entwurf: geht
    print("Schritt 42 bestanden.")


# --- 4. Sperren ohne Prüfung --------------------------------------------------------------------------------------------

def test_sperren():
    """Ohne Prüfung sperrt nur ein Prüfer und nur bei Verlust („verloren“) oder Rückruf („gesperrt“); „sturz“ und
    „beschaedigung“ gehen über „Mangel melden“ (400 mit Hinweis, nichts ändert sich, kein Journal); ohne und mit unbekanntem
    Grund 400; schon gesperrt 409; Text höchstens 300 Zeichen; ein Entwurf blockiert die Sperre."""
    # Herkunft: test_material_verlust_melden.py::test_server_gruende (Entscheidung vom 01.11.2026).
    from app.material.services import pruefung as dienst
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        p, w = t.p, t.w
        lager = ordner(w, t.gid, "Lager Platzhalter")
        a1, a2, a3, a4 = (neuer_artikel(w, t.ids["hms"], lager, serial_no=f"PSA-{n}")["id"] for n in (1, 2, 3, 4))

        def sperren(c, iid, grund, text=""):
            return c.post(f"{API}/artikel/{iid}/sperren", json={"grund": grund, "text": text})

        def artikel(iid):
            return w.get(f"{API}/artikel/{iid}").json["artikel"]
        vorher = artikel(a1)
        for alt in ("sturz", "beschaedigung"):
            r = sperren(p, a1, alt, "Platzhalter")
            assert r.status_code == 400 and r.json["error"] == dienst.SPERRE_ALT_GRUND, r.get_json()
            assert "„Mangel melden“" in r.json["error"]
        nachher = artikel(a1)
        assert nachher["lock_state"] == "frei" and nachher["journal"] == vorher["journal"], nachher["journal"][:2]
        for falsch in ("", "unfug", None):
            assert sperren(p, a1, falsch).status_code == 400
        # Wer nicht prüfen darf, kommt gar nicht bis zum Grund.
        assert sperren(w, a1, "verlust").status_code == 403
        assert sperren(w, a1, "sturz").status_code == 403
        r = sperren(p, a1, "verlust", "Platzhalter nach dem Einsatz weg")
        assert r.status_code == 200, r.get_json()
        a = r.json["artikel"]
        assert a["lock_state"] == "verloren" and a["status"] == "gesperrt" and a["folder_id"] == t.system["gesperrt"]
        assert a["origin_folder_id"] == lager and a["lock_reason"] == "Verlust: Platzhalter nach dem Einsatz weg"
        # Verloren gemeldet: Der Materialwart kann sofort aussondern, Grund „Verlust“.
        assert artikel(a1)["aussondern"] == {"ok": True, "grund": ""}
        r = sperren(p, a2, "rueckruf", "Platzhalter-Rückruf")
        assert r.status_code == 200 and r.json["artikel"]["lock_state"] == "gesperrt", r.get_json()
        assert r.json["artikel"]["lock_reason"] == "Rückruf: Platzhalter-Rückruf"
        # Schon gesperrt: 409 – ein alter Grund bleibt dennoch 400 (er ist nie erlaubt).
        assert sperren(p, a2, "verlust").status_code == 409
        assert sperren(p, a2, "sturz").status_code == 400
        assert sperren(p, a3, "verlust", "x" * 301).status_code == 400
        assert sperren(p, a3, "verlust", "x" * 300).status_code == 200
        # Ein Entwurf blockiert die Sperre: Darüber entscheidet die laufende Prüfung (Herkunft: test_material.py::
        # test_sperre_und_aussonderung – dort bleibt der Rest, Funktion lebensdauer).
        starten(p, a4)
        r = sperren(p, a4, "verlust")
        assert r.status_code == 409 and "In Prüfung bei" in r.json["error"], r.get_json()
    print("Sperren ohne Prüfung bestanden.")


# --- 5. Anhänge ------------------------------------------------------------------------------------------------------------

def _pdf(*seiten):
    from pypdf import PdfWriter
    schreiber = PdfWriter()
    for breite, hoehe in seiten:
        schreiber.add_blank_page(breite, hoehe)
    puffer = io.BytesIO()
    schreiber.write(puffer)
    return puffer.getvalue()


def pdf_roh(objekte):
    """Ein PDF aus {Nummer: Inhalt} mit gültiger Querverweistabelle – für absichtlich kaputte Anhänge."""
    aus = bytearray(b"%PDF-1.7\n")
    lage = {}
    for n in sorted(objekte):
        lage[n] = len(aus)
        aus += f"{n} 0 obj\n{objekte[n]}\nendobj\n".encode("latin-1")
    xref, groesse = len(aus), max(objekte) + 1
    aus += f"xref\n0 {groesse}\n0000000000 65535 f \n".encode()
    for n in range(1, groesse):
        aus += (f"{lage[n]:010d} 00000 n \n" if n in lage else "0000000000 65535 f \n").encode()
    aus += f"trailer\n<< /Size {groesse} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(aus)


def test_anhaenge():
    """Ein mehrseitiger Scan wird ein PDF; ein einzelnes PDF bleibt Byte für Byte; Fotos und PDFs zusammen werden eins;
    anderes, kaputtes, leeres und zu viele Seiten werden abgewiesen (nichts Halbes bleibt liegen); nur der Prüfer des
    Entwurfs hängt an und entfernt; wer den Entwurf verwirft, verwirft die Anhänge mit."""
    # Herkunft: test_material.py::test_anhang_scan (Lieferung 2), ::test_review_lieferung2_robust (Anhänge).
    from pypdf import PdfReader
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        k, w, p1 = t.k, t.w, t.p
        a = neuer_artikel(w, t.ids["hms"], t.gid)
        pid = starten(p1, a["id"]).json["pruefung"]["id"]
        url = f"{API}/pruefungen/{pid}/anhaenge"

        def hochladen(c, dateien, **felder):
            return c.post(url, data=dict(felder, file=dateien), headers=H, content_type="multipart/form-data")
        r = hochladen(p1, [(jpeg(), "seite1.jpg"), (jpeg(240, 320), "seite2.jpg"), (jpeg(), "seite3.jpg")],
                      art="externes_pruefformular", titel="Prüfkarte des Herstellers", im_protokoll="ja")
        assert r.status_code == 201, r.get_json()
        scan = r.json["anhang"]
        assert scan["seiten"] == 3 and scan["im_protokoll"] and scan["titel"] == "Prüfkarte des Herstellers"
        datei = k["fuehrung"].get(scan["datei"])
        assert datei.status_code == 200 and datei.data.startswith(b"%PDF-")
        assert len(PdfReader(io.BytesIO(datei.data)).pages) == 3
        assert hashlib.sha256(datei.data).hexdigest() == scan["sha256"]
        assert k["nutzer"].get(scan["datei"]).status_code == 403
        pdf = _pdf((595, 842), (595, 842))
        r = hochladen(p1, [(io.BytesIO(pdf), "bericht.pdf")], art="pruefbericht")
        assert r.status_code == 201 and r.json["anhang"]["seiten"] == 2, r.get_json()
        assert r.json["anhang"]["sha256"] == hashlib.sha256(pdf).hexdigest()
        r = hochladen(p1, [(jpeg(), "foto.jpg"), (io.BytesIO(pdf), "bericht.pdf")], art="sonstiges")
        assert r.status_code == 201 and r.json["anhang"]["seiten"] == 3, r.get_json()
        assert hochladen(p1, [(io.BytesIO(b"hallo"), "notiz.txt")]).status_code == 400
        assert hochladen(p1, [(io.BytesIO(b"%PDF-1.4 kaputt"), "kaputt.pdf")]).status_code == 400
        assert hochladen(p1, [], art="sonstiges").status_code == 400
        p2 = zweiter_pruefer(t.app, t.adm)
        assert hochladen(p2, [(jpeg(), "x.jpg")]).status_code == 403
        pr = k["fuehrung"].get(f"{API}/pruefungen/{pid}").json["pruefung"]
        assert [x["seiten"] for x in pr["anhaenge"]] == [3, 2, 3]
        assert p1.delete(f"{url}/{scan['id']}", headers=H).status_code == 200
        assert k["fuehrung"].get(scan["datei"]).status_code == 404
        assert len(k["fuehrung"].get(f"{API}/pruefungen/{pid}").json["pruefung"]["anhaenge"]) == 2
        rest = [x["datei"] for x in k["fuehrung"].get(f"{API}/pruefungen/{pid}").json["pruefung"]["anhaenge"]]
        assert p1.delete(f"{API}/pruefungen/{pid}", headers=H).status_code == 200
        assert all(k["fuehrung"].get(x).status_code == 404 for x in rest)

        # Zu viele Seiten scheitern, bevor sie zusammengefügt werden; ein PDF, das sich nicht anfügen lässt (kaputte
        # Anmerkung), wird auch allein abgewiesen – nichts Halbes bleibt liegen.
        pid = starten(p1, a["id"]).json["pruefung"]["id"]
        url = f"{API}/pruefungen/{pid}/anhaenge"
        seiten = " ".join("3 0 R" for _ in range(300))
        viele = pdf_roh({1: "<< /Type /Catalog /Pages 2 0 R >>", 2: f"<< /Type /Pages /Kids [{seiten}] /Count 300 >>",
                         3: "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 9 9] >>"})
        r = hochladen(p1, [(io.BytesIO(viele), "viele.pdf"), (jpeg(), "x.jpg")])
        assert r.status_code == 400 and "Seiten" in r.json["error"], r.get_json()
        kaputt = pdf_roh({1: "<< /Type /Catalog /Pages 2 0 R >>", 2: "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                          3: "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 9 9] /Annots [5 0 R] >>",
                          5: "<< /Subtype /Link /Dest [99 0 R /XYZ] /A 77 0 R"})
        r = hochladen(p1, [(io.BytesIO(kaputt), "kaputt.pdf")])
        assert r.status_code == 400, (r.status_code, r.get_json())
        ablage = os.path.join(tmp, "media", "material", "anhang")
        assert not os.path.isdir(ablage) or not os.listdir(ablage)
    print("Anhänge bestanden.")


# --- 6. Festschreiben ------------------------------------------------------------------------------------------------------

def test_festschreiben():
    """Ohne Unterschrift im Profil und ohne Urkundennummer kein Festschreiben; Protokoll-ID und Ablage; danach ist jede
    Änderung abgewiesen – auch an der Schnittstelle vorbei (Trigger); die aufgedruckte Prüfsumme gleicht head -c N und der
    Datenbank, file_sha256 der Datei (schreibgeschützt); der Stempel steht auf jeder Seite; Anhänge mit Prüfsumme im
    Protokoll; Befundtabelle ohne „kritisch“; Auslieferung nur mit Leserecht und nur unverändert."""
    # Herkunft: test_material.py::test_festschreiben (Smoke-Tests aus dem Auftrag zu Lieferung 3).
    from pypdf import PdfWriter
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, k, w, p1 = t.app, t.k, t.w, t.p
        a = neuer_artikel(w, t.ids["hms"], t.gid)
        pid = starten(p1, a["id"]).json["pruefung"]["id"]
        # Ohne Unterschrift im Profil scheitert das Festschreiben – mit Hinweis, wo sie hingehört.
        assert p1.delete(f"{API}/unterschrift", headers=H).status_code == 200
        r = festschreiben(p1, pid, ergebnis="einsatzbereit")
        assert r.status_code == 403 and "Unterschrift" in r.json["error"], r.get_json()
        # Ohne Urkundennummer ebenso (die Prüferrolle hängt daran; der Dienst prüft es selbst noch einmal).
        with app.test_request_context():
            from app.material.services import Abgelehnt, pruefung
            try:
                pruefung.abschliessen(pid, {"ergebnis": "einsatzbereit"},
                                      {"id": k["pruefer_id"], "name": "pruefer", "urkunde": "", "unterschrift": b"x"})
                raise AssertionError("ohne Urkundennummer festgeschrieben")
            except Abgelehnt as exc:
                assert exc.code == 403 and "Urkundennummer" in str(exc)
        assert festschreiben(w, pid, ergebnis="einsatzbereit").status_code == 403        # Materialwart ist kein Prüfer
        unterschreiben(p1)
        # Zwei Anhänge: einer kommt hinten ans Protokoll, der andere steht nur im Verzeichnis.
        url = f"{API}/pruefungen/{pid}/anhaenge"
        ah1 = p1.post(url, data={"file": [(jpeg(800, 1100), "karte.jpg")], "art": "externes_pruefformular",
                                 "titel": "Prüfkarte des Herstellers", "im_protokoll": "ja"},
                      headers=H, content_type="multipart/form-data").json["anhang"]
        schreiber = PdfWriter()
        schreiber.add_blank_page(595, 842)
        schreiber.add_blank_page(842, 595)
        buf = io.BytesIO()
        schreiber.write(buf)
        buf.seek(0)
        ah2 = p1.post(url, data={"file": [(buf, "bericht.pdf")], "art": "pruefbericht", "titel": "Bericht Dienstleister",
                                 "im_protokoll": "nein"}, headers=H, content_type="multipart/form-data").json["anhang"]
        r = festschreiben(p1, pid, ergebnis="einsatzbereit", bemerkung="Alles in Ordnung – äöü ß")
        assert r.status_code == 200, r.get_json()
        pr = r.json["pruefung"]
        jahr = heute().year
        assert pr["protokoll"]["id"] == f"P-{jahr}-{pid:06d}", pr["protokoll"]
        assert pr["protokoll"]["url"] == f"/materialablage/pruefung/{pid}/pdf" and pr["unterschrift"].startswith("data:image/png")
        zeile = protokoll_zeile(app, pid)
        assert zeile["locked_at"] and zeile["signature_png"] and zeile["locked_login"] == "pruefer@example.org"
        assert zeile["pdf_path"] == f"pdf/{jahr}/P-{jahr}-{pid:06d}.pdf"

        # Nach dem Festschreiben ist jede Änderung abgewiesen.
        rid = pr["punkte"][0]["id"]
        assert p1.put(f"{API}/pruefungen/{pid}/punkte/{rid}", json={"wert": "nein"}).status_code == 409
        assert p1.put(f"{API}/pruefungen/{pid}", json={"bemerkung": "später"}).status_code == 409
        assert p1.post(url, data={"file": [(jpeg(), "x.jpg")]}, headers=H,
                       content_type="multipart/form-data").status_code == 409
        assert p1.delete(f"{url}/{ah1['id']}", headers=H).status_code == 409
        assert p1.delete(f"{API}/pruefungen/{pid}", headers=H).status_code == 409
        assert w.delete(f"{API}/pruefungen/{pid}", headers=H).status_code == 409
        assert festschreiben(p1, pid, ergebnis="einsatzbereit").status_code == 409
        # … auch an der Schnittstelle vorbei, direkt in der Datenbank (Trigger).
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        for befehl in (f"UPDATE mat_inspection SET result = 'instandsetzen' WHERE id = {pid}",
                       f"UPDATE mat_inspection SET pdf_sha256 = 'x' WHERE id = {pid}",
                       f"DELETE FROM mat_inspection WHERE id = {pid}",
                       f"UPDATE mat_inspection_result SET finding = 'mangel' WHERE inspection_id = {pid}",
                       f"DELETE FROM mat_inspection_attachment WHERE inspection_id = {pid}"):
            _abgewiesen(conn, befehl)
        conn.close()

        # head -c N über die Datei ergibt den aufgedruckten Wert und den in der Datenbank.
        pfad = os.path.join(tmp, zeile["pdf_path"])
        with open(pfad, "rb") as fh:
            daten = fh.read()
        n = zeile["pdf_hashed_bytes"]
        kopf = subprocess.run(f"head -c {n} '{pfad}' | sha256sum", shell=True, capture_output=True,
                              text=True).stdout.split()[0]
        assert kopf == zeile["pdf_sha256"] == hashlib.sha256(daten[:n]).hexdigest() == pr["protokoll"]["sha256"]
        # file_sha256 passt zur abgelegten Datei; sie ist schreibgeschützt.
        assert hashlib.sha256(daten).hexdigest() == zeile["file_sha256"]
        assert not os.access(pfad, os.W_OK) or os.geteuid() == 0
        # Der Stempeltext steht auf jeder Seite – auch auf der hinten angefügten Anhangseite.
        seiten = pdf_seiten(pfad)
        stempel = f"SHA-256 (erste {n} Bytes): {zeile['pdf_sha256']}"
        assert len(seiten) >= 2 and all(stempel in _flach(s) for s in seiten), [s[-300:] for s in seiten]
        # Anhänge stehen mit Prüfsumme im Protokoll; nur der angefügte kommt als Seite dazu.
        text = _flach(" ".join(seiten))
        for ah in (ah1, ah2):
            assert ah["titel"] in text and ah["sha256"] in text.replace(" ", ""), ah
        assert "pruefer" in text and "1012-4711" in text and f"P-{jahr}-{pid:06d}" in text and a["inventory_no"] in text
        # Mit angefügtem Anhang sagt der Fuß, dass dessen Seiten nicht mitzählen (UI/UX vor dem Merge, B13; Herkunft:
        # test_material_uiux_u2.py::test_b13_kleinigkeiten).
        assert "Die Seiten der Anhänge zählen nicht zur Seitenangabe dieses Protokolls." in text
        # Die Spalte „kritisch“ (19.10.2026) ist mit der Funktion am 03.11.2026 entfallen – auch am Punkt, der im
        # Formular noch „kritisch“ hieß (Testpunkt Verschluss).
        lay = pdf_layout_seiten(pfad)
        assert re.search(r"Nr\.\s+Prüfpunkt\s+Soll\s+Befund\s+Wert / Bemerkung", lay[0]), lay[0][:1500]
        assert re.search(r"Testpunkt Verschluss\s+Ja\s+in Ordnung\s+Ja$", befund_zeile(lay, "Testpunkt Verschluss"))
        assert re.search(r"Testpunkt Verschleiß\s+Nein\s+in Ordnung\s+Nein$", befund_zeile(lay, "Testpunkt Verschleiß"))
        assert "kritisch" not in text.lower()
        # Ausliefern: nur mit Leserecht, nur unverändert.
        r = k["fuehrung"].get(f"/materialablage/pruefung/{pid}/pdf")
        assert r.status_code == 200 and r.mimetype == "application/pdf" and r.data == daten
        assert f"P-{jahr}-{pid:06d}_{a['inventory_no']}.pdf" in r.headers["Content-Disposition"]
        assert "sandbox" not in r.headers["Content-Security-Policy"]
        assert k["nutzer"].get(f"/materialablage/pruefung/{pid}/pdf").status_code == 403
        r = app.test_client().get(f"/materialablage/pruefung/{pid}/pdf")
        assert r.status_code == 302 and "/login" in r.headers["Location"]
        assert k["fuehrung"].get(f"/materialablage/pruefung/{pid + 99}/pdf").status_code == 404
        # Im Lebenslauf: Protokoll-ID und Link.
        lauf = w.get(f"{API}/artikel/{a['id']}").json["artikel"]["pruefungen"]
        assert lauf[0]["protokoll"]["id"] == f"P-{jahr}-{pid:06d}", lauf
        # Eine nachträglich veränderte Datei liefert der Server nicht mehr aus.
        os.chmod(pfad, 0o644)
        with open(pfad, "r+b") as fh:
            fh.seek(n // 2)
            b = fh.read(1)
            fh.seek(n // 2)
            fh.write(bytes([b[0] ^ 1]))
        r = k["fuehrung"].get(f"/materialablage/pruefung/{pid}/pdf")
        assert r.status_code == 409 and b"Pr\xc3\xbcfsumme" in r.data, r.status_code
    print("Festschreiben bestanden.")


def pdf_mit_skript():
    """Ein PDF mit Seitenaktion (JavaScript), einem Launch-Verweis, einem JavaScript-Verweis, einem normalen Verweis
    und einem ausgefüllten Formularfeld mit Tastenaktion – so etwas soll nie ins Protokoll gelangen."""
    from pypdf import PdfWriter
    from pypdf.generic import (ArrayObject, DecodedStreamObject, DictionaryObject, FloatObject, NameObject, NumberObject,
                               TextStringObject)
    w = PdfWriter()
    seite = w.add_blank_page(595, 842)

    def objekt(d):
        return w._add_object(DictionaryObject(d))

    def js():
        return objekt({NameObject("/S"): NameObject("/JavaScript"), NameObject("/JS"): TextStringObject("app.alert(1)")})

    def verweis(aktion, x):
        return objekt({NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Link"),
                       NameObject("/Rect"): ArrayObject([FloatObject(v) for v in (x, 10, x + 30, 30)]),
                       NameObject("/A"): aktion, NameObject("/F"): NumberObject(4)})
    seite[NameObject("/AA")] = DictionaryObject({NameObject("/O"): js()})
    uri = objekt({NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject("https://example.org/")})
    launch = objekt({NameObject("/S"): NameObject("/Launch"), NameObject("/F"): TextStringObject("calc.exe")})
    bild = DecodedStreamObject()
    bild.set_data(b"0 0 1 rg 0 0 50 20 re f")
    bild.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"),
                 NameObject("/BBox"): ArrayObject([FloatObject(v) for v in (0, 0, 50, 20)])})
    feld = objekt({NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Widget"),
                   NameObject("/FT"): NameObject("/Tx"), NameObject("/T"): TextStringObject("feld"),
                   NameObject("/V"): TextStringObject("ausgefuellt"), NameObject("/F"): NumberObject(4),
                   NameObject("/Rect"): ArrayObject([FloatObject(v) for v in (100, 100, 150, 120)]),
                   NameObject("/AP"): DictionaryObject({NameObject("/N"): w._add_object(bild)}),
                   NameObject("/AA"): DictionaryObject({NameObject("/K"): js()})})
    seite[NameObject("/Annots")] = ArrayObject([verweis(uri, 10), verweis(launch, 60), verweis(js(), 110), feld])
    w._root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/Fields"): ArrayObject([feld])})
    w._root_object[NameObject("/OpenAction")] = js()
    puffer = io.BytesIO()
    w.write(puffer)
    puffer.seek(0)
    return puffer


def test_festschreiben_robust():
    """Befunde der Durchsicht von Lieferung 3: Trigger gegen INSERT OR REPLACE, Umhängen und Nachschieben; Kontokennung
    nur auf NULL; ein abgeschlossener Durchgang bleibt zu; die Prüfseite nennt keine ID zu einer erfundenen Kennung;
    Skripte eines Anhangs nicht ins Protokoll; Zeichen außerhalb der Schrift; ein geändertes Byte der Stempelkennung;
    eigener Streifen für den Stempel angefügter Seiten; „Freiprüfung nötig“; ein gestempeltes Protokoll als Anhang behält
    seinen Stempel; AES-verschlüsselte Anhänge; Folgenummer statt doppelter ID; verwaiste Protokolldatei beim Start."""
    # Herkunft: test_material.py::test_review_lieferung3 (Befunde 4–15; 1 steht unter Berichtigung, 2 und 3 in
    # test_mat_durchgang.py::test_kennung_einbeziehen_berichtigung).
    from pypdf import PdfReader, PdfWriter
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, k, w, p1, ids, gid = t.app, t.k, t.w, t.p, t.ids, t.gid
        db_pfad = os.path.join(tmp, "stroemis.db")
        a = neuer_artikel(w, ids["hms"], gid)
        c = neuer_artikel(w, ids["hms"], gid)
        rid = durchgang(w, gid, "Zählung")
        pid = pruefung_festschreiben(p1, c["id"], rid)

        def pruefen(daten):
            return app.test_client().post(f"{API}/pruefen", data={"datei": (io.BytesIO(daten), "x.pdf")}, headers=H,
                                          content_type="multipart/form-data").json

        def anhaengen_und_festschreiben(daten, name):
            x = neuer_artikel(w, ids["hms"], gid)
            nr = starten(p1, x["id"]).json["pruefung"]["id"]
            r = p1.post(f"{API}/pruefungen/{nr}/anhaenge", data={"file": [(daten, name)], "im_protokoll": "ja"},
                        headers=H, content_type="multipart/form-data")
            assert r.status_code == 201, r.get_json()
            assert festschreiben(p1, nr, ergebnis="einsatzbereit").status_code == 200
            return nr

        # 4. Die Trigger halten auch INSERT OR REPLACE, Umhängen und Nachschieben stand.
        fest = protokoll_zeile(app, pid)
        conn = sqlite3.connect(db_pfad)
        conn.execute("PRAGMA foreign_keys = ON")
        entwurf = starten(p1, c["id"]).json["pruefung"]["id"]
        befund_entwurf = conn.execute("SELECT id FROM mat_inspection_result WHERE inspection_id = ?", (entwurf,)).fetchone()[0]
        befund_fest = conn.execute("SELECT id FROM mat_inspection_result WHERE inspection_id = ?", (pid,)).fetchone()[0]
        for befehl, args in [
            ("INSERT OR REPLACE INTO mat_inspection (id, item_id, inspected_on, kind, result, created_at, updated_at) "
             "VALUES (?, ?, '2026-01-01', 'periodisch', 'instandsetzen', 'x', 'x')", (pid, c["id"])),
            ("UPDATE mat_inspection_result SET inspection_id = ? WHERE id = ?", (pid, befund_entwurf)),
            ("INSERT OR REPLACE INTO mat_inspection_result (id, inspection_id, checklist_text, editor) VALUES (?, ?, 'x', 'yesno')",
             (befund_fest, entwurf)),
            ("UPDATE mat_inspection SET round_id = ? WHERE id = ?", (rid, entwurf)),
            # REPLACE über eine eindeutige Spalte löschte sonst die andere Prüfung ohne Lösch-Trigger.
            ("UPDATE OR REPLACE mat_inspection SET protocol_id = ? WHERE id = ?", (fest["protocol_id"], entwurf)),
            ("INSERT OR REPLACE INTO mat_inspection (item_id, protocol_id, inspected_on, kind, created_at, updated_at) "
             "VALUES (?, ?, '2026-01-01', 'periodisch', 'x', 'x')", (a["id"], fest["protocol_id"])),
            ("INSERT INTO mat_inspection (item_id, round_id, inspected_on, kind, created_at, updated_at) "
             "VALUES (?, ?, '2026-01-01', 'periodisch', 'x', 'x')", (a["id"], rid)),
        ]:
            if "round_id = ?" in befehl or "round_id, inspected_on" in befehl:
                conn.execute("UPDATE mat_round SET closed_on = '2026-10-17' WHERE id = ? AND closed_on IS NULL", (rid,))
            _abgewiesen(conn, befehl, args)
        # Die Kontokennung des Prüfers geht beim Löschen eines Kontos auf NULL – auf ein anderes Konto nie.
        anderer = conn.execute("SELECT id FROM users WHERE email = 'wart@example.org'").fetchone()[0]
        _abgewiesen(conn, "UPDATE mat_inspection SET inspector_user_id = ? WHERE id = ?", (anderer, pid), None)
        conn.execute("UPDATE mat_inspection SET inspector_user_id = NULL WHERE id = ?", (pid,))
        # Ein abgeschlossener Durchgang (hier ohne Sammelprotokoll, wie aus Lieferung 2) lässt sich nicht wieder öffnen.
        _abgewiesen(conn, "UPDATE mat_round SET closed_on = NULL WHERE id = ?", (rid,), None)
        conn.rollback()
        conn.close()
        assert protokoll_zeile(app, pid)["result"] == fest["result"]

        # 5. Die Prüfseite nennt keine Protokoll-ID zu einer erfundenen Kennung.
        falsch = (b"%PDF-1.4\n%Stroemis-Protokoll " + fest["protocol_id"].encode() + b" N=1 SHA-256=" + b"0" * 64 + b"\n")
        e = pruefen(falsch)
        assert e["ergebnis"] == "unbekannt" and e["protokoll_id"] is None, e

        # 6. Skripte und ausführende Aktionen eines Anhangs kommen nicht ins Protokoll; Verweise und Felder bleiben.
        assert p1.delete(f"{API}/pruefungen/{entwurf}", headers=H).status_code == 200
        mit_skript = anhaengen_und_festschreiben(pdf_mit_skript(), "karte.pdf")
        with open(os.path.join(tmp, protokoll_zeile(app, mit_skript)["pdf_path"]), "rb") as fh:
            daten = fh.read()
        assert b"/JavaScript" not in daten and b"/Launch" not in daten and b"/OpenAction" not in daten
        assert b"/URI" in daten and b"/AP" in daten

        # 7. Riesige Unterschriften werden abgewiesen (Speicher), bevor sie dekodiert werden.
        r = p1.put(f"{API}/unterschrift", json={"bild": _png(Image.new("RGBA", (2500, 2000), (0, 0, 0, 0)))})
        assert r.status_code == 400, r.get_json()

        # 8. Zeichen, die der fette Schnitt von DLRG Univers nicht hat, kommen richtig ins Protokoll (und als PDF/A).
        r = k["katalog"].post(f"{API}/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Łukasz",
                                                       "model": "Ŝpezial −5 μm", "material_kind": "metall_hardware",
                                                       "interval_months": 12})
        assert r.status_code == 201, r.get_json()
        f = neuer_artikel(w, r.json["produkt"]["id"], gid)
        nr = pruefung_festschreiben(p1, f["id"])
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, nr)["pdf_path"]))))
        assert "Łukasz" in text and "−5 μm" in text, text[:400]

        # 10. Ein geändertes Byte in der Kennung des Stempels: weiter „verändert“ mit Protokoll-ID (über die %%EOF-Grenzen).
        zeile = protokoll_zeile(app, nr)
        with open(os.path.join(tmp, zeile["pdf_path"]), "rb") as fh:
            kopie = bytearray(fh.read())
        kopie[kopie.index(b"%Stroemis-Protokoll") + 25] ^= 1
        e = pruefen(bytes(kopie))
        assert e["ergebnis"] == "veraendert" and e["protokoll_id"] == zeile["protocol_id"], e

        # 11. Angefügte Seiten bekommen unten einen eigenen Streifen für den Stempel – er verdeckt nichts vom Anhang.
        angefuegt = PdfReader(os.path.join(tmp, protokoll_zeile(app, mit_skript)["pdf_path"])).pages[-1]
        assert float(angefuegt.mediabox.bottom) < -39 and float(angefuegt.mediabox.top) == 842, angefuegt.mediabox

        # 12. Ohne Fälligkeit (instandsetzen) sagt das Protokoll, warum – die EN-365-Karte nennt sie immer.
        g2 = neuer_artikel(w, ids["hms"], gid)
        nr = pruefung_festschreiben(p1, g2["id"], ergebnis="instandsetzen", grund="Feder lahm")
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, nr)["pdf_path"]))))
        assert "Nächste Prüfung" in text and "Freiprüfung nötig" in text, text[:900]

        # 13. Ein schon gestempeltes Protokoll als Anhang behält auf seinen Seiten den eigenen Stempel.
        alt = protokoll_zeile(app, nr)
        with open(os.path.join(tmp, alt["pdf_path"]), "rb") as fh:
            alt_daten = fh.read()
        neu = protokoll_zeile(app, anhaengen_und_festschreiben(io.BytesIO(alt_daten), "alt.pdf"))
        seiten = pdf_seiten(os.path.join(tmp, neu["pdf_path"]))
        alter_stempel = f"SHA-256 (erste {alt['pdf_hashed_bytes']} Bytes): {alt['pdf_sha256']}"
        neuer_stempel = f"SHA-256 (erste {neu['pdf_hashed_bytes']} Bytes): {neu['pdf_sha256']}"
        assert alter_stempel in _flach(seiten[-1]) and neuer_stempel in _flach(seiten[-1]), seiten[-1][-500:]

        # 14. Mit AES verschlüsselte Anhänge (leeres Benutzerkennwort, wie bei Herstellern üblich) lassen sich anhängen.
        geschuetzt = PdfWriter()
        geschuetzt.add_blank_page(595, 842)
        geschuetzt.encrypt(user_password="", owner_password="hersteller", algorithm="AES-128")
        buf = io.BytesIO()
        geschuetzt.write(buf)
        buf.seek(0)
        nr = anhaengen_und_festschreiben(buf, "geschuetzt.pdf")
        seiten = pdf_seiten(os.path.join(tmp, protokoll_zeile(app, nr)["pdf_path"]))
        assert "SHA-256 (erste" in _flach(seiten[-1]) and len(seiten) >= 2

        # 15. Liegt unter einer ID schon ein Protokoll (nach dem Zurückspielen einer Sicherung wieder offener Entwurf,
        #     sein ausgehändigtes Protokoll in pdf/verwaist/), bekommt das neue eine Folgenummer – nie dieselbe ID.
        j2 = neuer_artikel(w, ids["hms"], gid)
        nr = starten(p1, j2["id"]).json["pruefung"]["id"]
        jahr = heute().year
        os.makedirs(os.path.join(tmp, "pdf", "verwaist"), exist_ok=True)
        with open(os.path.join(tmp, "pdf", "verwaist", f"P-{jahr}-{nr:06d}-20260101000000.pdf"), "wb") as fh:
            fh.write(b"%PDF-1.7\n")
        r = festschreiben(p1, nr, ergebnis="einsatzbereit")
        assert r.status_code == 200 and r.json["pruefung"]["protokoll"]["id"] == f"P-{jahr}-{nr:06d}-2", r.get_json()
        with open(os.path.join(tmp, protokoll_zeile(app, nr)["pdf_path"]), "rb") as fh:
            e = pruefen(fh.read())
        assert e["ergebnis"] == "unveraendert" and e["protokoll_id"] == f"P-{jahr}-{nr:06d}-2", e

        # 9. Eine Protokolldatei ohne Datenbankzeile (Absturz vor dem Commit) wird beim Start beiseitegelegt …
        waise = os.path.join(tmp, "pdf", str(jahr), f"A-{jahr}-999999.pdf")
        with open(waise, "wb") as fh:
            fh.write(b"%PDF-1.7\n")
        make_app(tmp)
        assert not os.path.exists(waise) and os.listdir(os.path.join(tmp, "pdf", "verwaist")), os.listdir(os.path.join(tmp, "pdf"))
        # … und ihre Nummer wird nicht noch einmal vergeben (etwa nach dem Zurückspielen einer älteren Sicherung).
        conn = sqlite3.connect(db_pfad)
        assert conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'mat_inspection'").fetchone()[0] >= 999999
        conn.close()
        assert os.path.exists(os.path.join(tmp, protokoll_zeile(app, nr)["pdf_path"]))
    print("Festschreiben: Befunde Lieferung 3 bestanden.")


# --- 7. Berichtigung -------------------------------------------------------------------------------------------------------

def test_berichtigung():
    """Eine Korrektur entsteht als neue Prüfung mit Verweis (nur durch den Prüfer, mit Grund, Prüfart fest); das Original
    bleibt Byte für Byte; Verwerfen gibt es frei, seine Fotos bleiben; die Berichtigung wirkt am Artikel (Freiprüfung);
    nur die letzte Prüfung des Artikels; keine Berichtigung hebt eine spätere Sperre auf; eine Prüfung aus Lieferung 2
    (ohne Protokoll) ist unveränderlich und lässt sich berichtigen."""
    # Herkunft: test_material.py::test_berichtigung, ::test_review_lieferung3 (Befund 1), ::test_lieferung2_bestand.
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, k, w, p1, ids, gid = t.app, t.k, t.w, t.p, t.ids, t.gid
        p2 = zweiter_pruefer(app, t.adm)
        a = neuer_artikel(w, ids["hms"], gid)
        pr = starten(p1, a["id"]).json["pruefung"]
        pk = punkte_von(pr)
        p1.put(f"{API}/pruefungen/{pr['id']}/punkte/{pk['Testpunkt Verschleiß']}", json={"wert": "ja", "notiz": "Kerbe"})
        p1.post(f"{API}/pruefungen/{pr['id']}/punkte/{pk['Testpunkt Verschleiß']}/foto",
                data={"file": (jpeg(), "kerbe.jpg")}, headers=H, content_type="multipart/form-data")
        assert festschreiben(p1, pr["id"], ergebnis="instandsetzen").status_code == 200
        alt = protokoll_zeile(app, pr["id"])
        with open(os.path.join(tmp, alt["pdf_path"]), "rb") as fh:
            alt_summe = hashlib.sha256(fh.read()).hexdigest()
        url = f"{API}/pruefungen/{pr['id']}/berichtigen"
        # Nur wer geprüft hat, berichtigt – und nur mit Grund.
        assert p2.post(url, json={"grund": "x"}).status_code == 403
        assert w.post(url, json={"grund": "x"}).status_code == 403
        r = p1.post(url, json={})
        assert r.status_code == 400 and "Grund" in r.json["error"]
        r = p1.post(url, json={"grund": "Kerbe war Schmutz – Befund falsch"})
        assert r.status_code == 201, r.get_json()
        b = r.json["pruefung"]
        assert b["entwurf"] and b["berichtigt"]["id"] == pr["id"] and b["art"] == pr["art"], b
        assert b["datum"] == alt["inspected_on"] and b["grund_berichtigung"].startswith("Kerbe war")
        kopie = {x["text"]: x for x in b["punkte"]}
        assert kopie["Testpunkt Verschleiß"]["befund"] == "mangel" and kopie["Testpunkt Verschleiß"]["foto"]
        assert kopie["Testpunkt Verschleiß"]["foto"]["web"] != [x for x in pr["punkte"]][0].get("foto")
        # Das Original zeigt die laufende Berichtigung; ein zweiter Versuch scheitert.
        o = p1.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"]
        assert o["berichtigt_durch"]["entwurf"] and not o["berichtigbar"]["ok"], o["berichtigbar"]
        assert p1.post(url, json={"grund": "nochmal"}).status_code == 409
        # Die Prüfart einer Berichtigung steht fest.
        assert p1.put(f"{API}/pruefungen/{b['id']}", json={"art": "periodisch"}).status_code == 409
        # Verwerfen gibt das Original wieder frei – seine Fotos bleiben.
        assert p1.delete(f"{API}/pruefungen/{b['id']}", headers=H).status_code == 200
        foto_alt = [x for x in p1.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"]["punkte"] if x["foto"]][0]
        assert p1.get(foto_alt["foto"]["web"]).status_code == 200
        b = p1.post(url, json={"grund": "Kerbe war Schmutz – Befund falsch"}).json["pruefung"]
        kb = punkte_von(b)
        assert p1.put(f"{API}/pruefungen/{b['id']}/punkte/{kb['Testpunkt Verschleiß']}",
                      json={"wert": "nein"}).status_code == 200
        r = festschreiben(p1, b["id"], ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        b = r.json["pruefung"]
        jahr = heute().year
        assert b["protokoll"]["id"] == f"P-{jahr}-{b['id']:06d}" and b["datum"] == alt["inspected_on"]
        # Die Berichtigung wirkt am Artikel: Freiprüfung aus „Gesperrt“ zurück.
        art = w.get(f"{API}/artikel/{a['id']}").json["artikel"]
        assert art["status"] != "gesperrt" and art["folder_id"] == gid, art
        # Das Original: unverändert, mit Verweis auf die Berichtigung.
        neu = protokoll_zeile(app, pr["id"])
        assert {kk: neu[kk] for kk in ("result", "pdf_sha256", "file_sha256", "locked_at")} == \
            {kk: alt[kk] for kk in ("result", "pdf_sha256", "file_sha256", "locked_at")}
        with open(os.path.join(tmp, neu["pdf_path"]), "rb") as fh:
            assert hashlib.sha256(fh.read()).hexdigest() == alt_summe
        o = p1.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"]
        assert o["berichtigt_durch"]["protokoll_id"] == b["protokoll"]["id"] and not o["berichtigt_durch"]["entwurf"]
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, b["id"])["pdf_path"]))))
        assert "Berichtigung" in text and alt["protocol_id"] in text and "Kerbe war Schmutz" in text, text[:600]
        # Berichtigen lässt sich nur die letzte Prüfung des Artikels.
        r = p1.post(f"{API}/pruefungen/{b['id']}/berichtigen", json={"grund": "x"})
        assert r.status_code == 201, r.get_json()
        assert p1.delete(f"{API}/pruefungen/{r.json['pruefung']['id']}", headers=H).status_code == 200
        pruefung_festschreiben(p1, a["id"])
        r = p1.post(f"{API}/pruefungen/{b['id']}/berichtigen", json={"grund": "x"})
        assert r.status_code == 409 and "letzte Prüfung" in r.json["error"], r.get_json()
        aktionen = [x["action"] for x in zeilen(app, "SELECT action FROM mat_audit WHERE entity = 'inspection' "
                                                     "AND entity_id = ? ORDER BY id", (pr["id"],))]
        assert aktionen[-1] == "berichtigt" and "festgeschrieben" in aktionen, aktionen

        # Eine Berichtigung hebt keine spätere Sperre auf (sonst gäbe ein Protokoll mit dem alten Prüftag den Artikel nach
        # einem Rückruf wieder frei).
        c = neuer_artikel(w, ids["hms"], gid)
        pid = pruefung_festschreiben(p1, c["id"])
        assert p1.post(f"{API}/artikel/{c['id']}/sperren", json={"grund": "rueckruf"}).status_code == 200
        r = p1.post(f"{API}/pruefungen/{pid}/berichtigen", json={"grund": "x"})
        assert r.status_code == 409 and "gesperrt" in r.json["error"], r.get_json()

        # Prüfungen, die vor Lieferung 3 abgeschlossen wurden, haben kein Protokoll und bleiben trotzdem unveränderlich;
        # berichtigen lassen sie sich wie jede abgeschlossene Prüfung.
        d = neuer_artikel(w, ids["hms"], gid)
        with app.app_context():
            from app import db
            ts = db.now()
            pid = db.execute("INSERT INTO mat_inspection (item_id, inspector_user_id, inspector_name, inspector_certificate, "
                             "inspected_on, kind, result, next_due_on, completed_at, created_at, updated_at) "
                             "VALUES (?, ?, 'pruefer', '1012-4711', ?, 'eingang', 'einsatzbereit', ?, ?, ?, ?)",
                             (d["id"], k["pruefer_id"], heute().isoformat(),
                              (heute() + timedelta(days=300)).isoformat(), ts, ts, ts))
        pr = p1.get(f"{API}/pruefungen/{pid}").json["pruefung"]
        assert pr["protokoll"] is None and pr["berichtigbar"]["ok"], pr
        assert k["fuehrung"].get(f"/materialablage/pruefung/{pid}/pdf").status_code == 404
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        _abgewiesen(conn, f"UPDATE mat_inspection SET result = 'instandsetzen' WHERE id = {pid}", text=None)
        conn.close()
        r = p1.post(f"{API}/pruefungen/{pid}/berichtigen", json={"grund": "Protokoll fehlte"})
        assert r.status_code == 201, r.get_json()
        b = r.json["pruefung"]
        r = festschreiben(p1, b["id"], ergebnis="einsatzbereit")
        assert r.status_code == 200 and r.json["pruefung"]["protokoll"], r.get_json()
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, b["id"])["pdf_path"]))))
        assert "ohne Protokoll" in text, text[:600]
    print("Berichtigung bestanden.")


# --- 8. Unterschrift und Urkundennummer -----------------------------------------------------------------------------------

def test_unterschrift():
    """Unterschrift im Profil: nur PNG vom Signatur-Pad, nicht leer, nicht riesig; normalisiert gespeichert (Rand
    abgeschnitten); im Journal ohne das Bild; Löschen. Abschnitt und Schnittstelle hat, wer mit Zugang festschreibt oder
    aussondert (Materialwart mit Stufe Mitglied, Material-Verwaltung, Prüfer), sonst niemand."""
    # Herkunft: test_material.py::test_unterschrift (Lieferung 3), test_material_stufen.py::test_profil_unterschrift.
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        from mat_welt import gliederung
        gliederung(k["adm"])
        p1 = k["pruefer"]
        for wer in ("wart", "katalog", "pruefer"):
            html = k[wer].get("/profil").get_data(as_text=True)
            assert 'id="unterschrift" data-setzen="1"' in html, wer
            assert k[wer].put(f"{API}/unterschrift", json={"bild": unterschrift_daten()}).status_code == 200, wer
        assert zeilen(app, "SELECT recht_material FROM users WHERE id = ?", (k["wart_id"],))[0]["recht_material"] == 1
        html = k["fuehrung"].get("/profil").get_data(as_text=True)
        assert 'id="unterschrift"' not in html
        r = k["fuehrung"].put(f"{API}/unterschrift", json={"bild": unterschrift_daten()})
        assert r.status_code == 403, r.get_json()
        assert k["nutzer"].put(f"{API}/unterschrift", json={"bild": unterschrift_daten()}).status_code == 403
        assert app.test_client().get(f"{API}/unterschrift").status_code == 401

        r = p1.get(f"{API}/unterschrift")
        assert r.status_code == 200 and r.json["unterschrift"].startswith("data:image/png;base64,")
        gespeichert = Image.open(io.BytesIO(base64.b64decode(r.json["unterschrift"].split(",", 1)[1])))
        assert gespeichert.mode == "RGBA" and gespeichert.width < 420           # leerer Rand abgeschnitten

        def setzen(bild):
            return p1.put(f"{API}/unterschrift", json={"bild": bild})
        assert setzen("kein Bild").status_code == 400
        buf = io.BytesIO()
        Image.new("RGB", (50, 50), (0, 0, 0)).save(buf, "JPEG")
        assert setzen("data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()).status_code == 400
        assert setzen("data:image/png;base64,@@@").status_code == 400
        r = setzen(_png(Image.new("RGBA", (400, 150), (0, 0, 0, 0))))
        assert r.status_code == 400 and "leer" in r.json["error"], r.get_json()
        # Riesige Unterschriften werden abgewiesen (Speicher), bevor sie dekodiert werden (Befund 7 Lieferung 3, dort
        # ebenso in test_festschreiben_robust).
        assert setzen(_png(Image.new("RGBA", (2500, 2000), (0, 0, 0, 0)))).status_code == 400
        # Auch ein Bild mit weißem Hintergrund (ohne Alpha) taugt: Tinte ist, was dunkel ist.
        weiss = Image.new("RGB", (400, 150), (255, 255, 255))
        ImageDraw.Draw(weiss).line([(20, 100), (200, 30), (380, 110)], fill=(0, 0, 0), width=5)
        r = setzen(_png(weiss))
        assert r.status_code == 200, r.get_json()
        eintraege = zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'user' AND action = 'unterschrift'")
        assert len(eintraege) >= 3 and all("signature" not in (e["after_json"] or "") for e in eintraege)
        assert p1.delete(f"{API}/unterschrift", headers=H).json["unterschrift"] is None
        assert p1.get(f"{API}/start").json["darf"]["unterschrift"] is False
    print("Unterschrift bestanden.")


def bilder_im_pdf(pfad):
    """Alle Bilder im PDF mit Seite, Pixelgröße und waagerechter Lage auf der Seite in mm (links, rechts) – aus der
    Transformationsmatrix beim Zeichnen (Operator Do)."""
    from pypdf import PdfReader
    bilder = []
    for nr, seite in enumerate(PdfReader(pfad).pages, 1):
        xo = seite["/Resources"].get("/XObject")
        xo = xo.get_object() if xo else {}

        def besuch(op, args, cm, tm, xo=xo, nr=nr):
            if op == b"Do" and args[0] in xo and xo[args[0]].get_object().get("/Subtype") == "/Image":
                o = xo[args[0]].get_object()
                bilder.append({"seite": nr, "px": (int(o["/Width"]), int(o["/Height"])),
                               "links": cm[4] * 25.4 / 72, "rechts": (cm[4] + cm[0]) * 25.4 / 72})
        seite.extract_text(visitor_operand_before=besuch)
    return bilder


def test_unterschriftsfeld():
    """Unterschriftsfelder eines Formulars: auf dem Signatur-Pad zu füllen (kein Wert, kein Foto), Pflicht wie andere
    Punkte, „nicht zutreffend“ nimmt die Unterschrift weg; eine sehr breite Unterschrift bleibt im Protokoll in ihrer
    Zelle; nach dem Festschreiben unveränderlich."""
    # Herkunft: test_material.py::test_unterschriftsfeld (Lieferung 3).
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, p1 = t.app, t.p
        formular_neu(t.k["katalog"], {"produkt_id": t.ids["hms"]}, "HMS mit Unterschrift", [
            {"text": "Testpunkt Sicht", "art": "yesno", "soll": "ja"},
            {"text": "Unterschrift Gerätewart", "art": "signature"}])
        a = neuer_artikel(t.w, t.ids["hms"], t.gid)
        pr = starten(p1, a["id"]).json["pruefung"]
        sig = punkte_von(pr)["Unterschrift Gerätewart"]
        r = festschreiben(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 400 and "Unterschrift Gerätewart" in r.json["error"], r.get_json()
        url = f"{API}/pruefungen/{pr['id']}/punkte/{sig}"
        assert p1.put(url, json={"wert": "x"}).status_code == 400
        assert p1.post(url + "/foto", data={"file": (jpeg(), "x.jpg")}, headers=H,
                       content_type="multipart/form-data").status_code == 400
        assert p1.put(url, json={"unterschrift": "data:image/png;base64,AAAA"}).status_code == 400
        r = p1.put(url, json={"unterschrift": unterschrift_daten("G")})
        assert r.status_code == 200 and r.json["punkt"]["unterschrift"].startswith("data:image/png"), r.get_json()
        r = p1.put(url, json={"befund": "nicht_zutreffend"})
        assert r.json["punkt"]["befund"] == "nicht_zutreffend" and r.json["punkt"]["unterschrift"] is None
        assert p1.put(url, json={"unterschrift": unterschrift_daten("G")}).json["punkt"]["befund"] == "ok"
        # Eine sehr breite Unterschrift (ein langer Strich) bleibt im Protokoll in der Spalte „Wert / Bemerkung“: Sie endet
        # am Polster der Zelle (rechter Tabellenrand 195 mm, Polster 1,5 mm) – mit der früheren festen Breite von 48 mm
        # ragte sie über den Tabellenrand.
        strich = Image.new("RGBA", (900, 60), (0, 0, 0, 0))
        ImageDraw.Draw(strich).line([(10, 30), (890, 30)], fill=(10, 20, 90, 255), width=5)
        assert p1.put(url, json={"unterschrift": _png(strich)}).json["punkt"]["befund"] == "ok"
        r = festschreiben(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        zeile = zeilen(app, "SELECT signature_png FROM mat_inspection_result WHERE id = ?", (sig,))[0]
        assert zeile["signature_png"].startswith(b"\x89PNG")
        groesse = Image.open(io.BytesIO(zeile["signature_png"])).size
        bilder = [b for b in bilder_im_pdf(os.path.join(tmp, protokoll_zeile(app, pr["id"])["pdf_path"]))
                  if b["px"] == groesse]
        assert len(bilder) == 1, (groesse, bilder)
        assert bilder[0]["rechts"] <= 195 - 1.5 + 0.05 and bilder[0]["rechts"] - bilder[0]["links"] > 30, bilder
        assert p1.put(url, json={"unterschrift": None}).status_code == 409
    print("Unterschriftsfelder bestanden.")


def _darf(c):
    return c.get(f"{API}/start").json["darf"]


def test_urkundennummer():
    """Die Verwaltung setzt nur das Häkchen „Prüfer“; die Urkundennummer trägt der Prüfer selbst im Profil ein
    (PUT /api/material/urkundennummer). Ohne gültige Nummer liest er, prüft aber nicht; unsichtbare Zeichen zählen nicht;
    Journal am Konto; nur das eigene Konto; Leer entfernt sie; Häkchen weg → Nummer weg, nichts gilt ungefragt wieder;
    die Verwaltung schreibt keinen alten Stand zurück; aufs Protokoll nur die Nummer eines wirksamen Prüfers."""
    # Herkunft: test_material_profil.py::test_urkundennummer_im_profil (Lieferung 5), test_material_l5.py::
    # test_urkunde_korrekturen, test_material.py::test_review_befunde (Befund 14).
    URL = f"{API}/urkundennummer"
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, k, adm, gid = t.app, t.k, t.adm, t.gid
        a = neuer_artikel(t.w, t.ids["hms"], gid)

        def journal(uid):
            return [(e["action"], json.loads(e["before_json"]) if e["before_json"] else None,
                     json.loads(e["after_json"]) if e["after_json"] else None)
                    for e in zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'user' AND entity_id = ? ORDER BY id", (uid,))]

        def nummer(uid):
            return zeilen(app, "SELECT urkundennummer FROM users WHERE id = ?", (uid,))[0]["urkundennummer"]

        # 1. Die Verwaltung setzt nur das Häkchen – ohne Nummer geht das.
        r = adm.post("/api/admin/users", json={"email": "neu@example.org", "password": "passwort1", "name": "Neue Prüferin",
                                               "mat_pruefer": True})
        assert r.status_code == 201, r.get_json()
        neu_id = r.json["user"]["id"]
        # Seit Phase 2: Bestand und Prüfen über Freigaben am Ordner (die Prüffreigabe wirkt erst mit Urkundennummer).
        freigeben(adm, gid, neu_id, "lesen")
        freigeben(adm, gid, neu_id, "pruefen")
        assert r.json["user"]["mat_pruefer"] and r.json["user"]["urkundennummer"] == "" and not r.json["user"]["urkunde_gueltig"]
        liste = {u["id"]: u for u in adm.get("/api/admin/users").json["users"]}
        assert liste[neu_id]["mat_pruefer"] and not liste[neu_id]["urkunde_gueltig"]
        assert liste[k["pruefer_id"]]["urkunde_gueltig"]
        p = anmelden(app, "neu@example.org", "passwort1")

        # 2. Häkchen ohne Nummer: lesen ja, prüfen nein – und die Meldung sagt, wo die Nummer hingehört.
        d = _darf(p)
        assert d["lesen"] and d["pruefer_haekchen"] and d["pruefen"] is False and d["urkundennummer"] == "", d
        r = starten(p, a["id"])
        assert r.status_code == 403 and "Profil" in r.json["error"] and "Urkundennummer" in r.json["error"], r.get_json()
        r = p.post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Test"})
        assert r.status_code == 403 and "Profil" in r.json["error"], r.get_json()
        # Die Unterschrift darf er schon hinterlegen – Urkundennummer und Unterschrift in beliebiger Reihenfolge.
        assert p.put(f"{API}/unterschrift", json={"bild": unterschrift_daten()}).status_code == 200

        # 3. Profilseite: Reihenfolge Profilbild → Stammdaten → Urkundennummer und Unterschrift → Passwort; Feld und Hinweis.
        html = p.get("/profil").get_data(as_text=True)
        stellen = [html.index(x) for x in ("<h2>Profilbild", "<h2>Stammdaten</h2>",
                                           "<h2>Urkundennummer und Unterschrift</h2>", "<h2>Passwort ändern</h2>")]
        assert stellen == sorted(stellen), stellen
        assert html.index('id="f-profile"') > html.index("<h2>Stammdaten</h2>")
        assert 'id="f-urkunde"' in html and 'id="urkundennummer"' in html
        assert 'class="notice" id="ur-hinweis"' in html, "Hinweis „noch keine Urkundennummer“ fehlt"

        # 4. Ungültige Eingaben: 400, nichts gespeichert, kein Journal; CSRF wie überall.
        for falsch in (" - ", "​", "⁠ -", "__", "x" * 41, 1012, ["1012"]):
            r = p.put(URL, json={"urkundennummer": falsch})
            assert r.status_code == 400 and "Urkundennummer" in r.json["error"], (falsch, r.get_json())
        assert nummer(neu_id) == ""
        assert [e for e in journal(neu_id) if e[0] == "urkundennummer"] == []
        r = p.put(URL, data="urkundennummer=1012-1", content_type="application/x-www-form-urlencoded")
        assert r.status_code == 403 and "X-Requested-With" in r.json["error"], r.get_json()
        r = p.put(URL, json={"urkundennummer": "1012-1"}, headers={"Sec-Fetch-Site": "cross-site"})
        assert r.status_code == 403 and nummer(neu_id) == ""

        # 5. Gültige Nummer (unsichtbare Zeichen fliegen raus) → darf prüfen; Journal am Konto mit vorher/nachher.
        r = p.put(URL, json={"urkundennummer": "​ 1012-0900 "})
        assert r.status_code == 200 and r.json == {"urkundennummer": "1012-0900", "pruefen": True}, r.get_json()
        assert _darf(p)["pruefen"] and _darf(p)["urkundennummer"] == "1012-0900"
        r = starten(p, a["id"])
        assert r.status_code == 201, r.get_json()
        assert p.delete(f"{API}/pruefungen/{r.json['pruefung']['id']}", headers=H).status_code == 200
        eintraege = [e for e in journal(neu_id) if e[0] == "urkundennummer"]
        assert eintraege == [("urkundennummer", {"urkundennummer": ""}, {"urkundennummer": "1012-0900"})], eintraege
        e = zeilen(app, "SELECT user_id, user_name FROM mat_audit WHERE action = 'urkundennummer' ORDER BY id DESC")[0]
        assert e["user_id"] == neu_id and e["user_name"] == "Neue Prüferin"
        # Das Journal am Konto liest die Oberfläche mit Beschriftung (wie im Lebenslauf-PDF).
        from app.material.services.beschriftung import AKTION
        assert AKTION["urkundennummer"] == "Urkundennummer geändert"
        liste = {u["id"]: u for u in adm.get("/api/admin/users").json["users"]}
        assert liste[neu_id]["urkundennummer"] == "1012-0900" and liste[neu_id]["urkunde_gueltig"]
        html = p.get("/profil").get_data(as_text=True)
        assert 'class="notice hidden" id="ur-hinweis"' in html and 'value="1012-0900"' in html
        # Dieselbe Nummer noch einmal: kein zweiter Eintrag.
        assert p.put(URL, json={"urkundennummer": "1012-0900"}).status_code == 200
        assert len([e for e in journal(neu_id) if e[0] == "urkundennummer"]) == 1

        # 6. Fremdes Konto: Die Route kennt keine Kennung – was in der Anfrage steht, ändert nur das eigene Konto.
        vorher_pruefer = nummer(k["pruefer_id"])
        r = p.put(URL, json={"urkundennummer": "1012-0901", "id": k["pruefer_id"], "user_id": k["pruefer_id"]})
        assert r.status_code == 200 and nummer(k["pruefer_id"]) == vorher_pruefer == "1012-4711"
        assert nummer(neu_id) == "1012-0901"
        assert p.put(f"{URL}/{k['pruefer_id']}", json={"urkundennummer": "X1"}).status_code in (404, 405)

        # 7. Leer speichern entfernt sie – dann darf er nicht mehr prüfen, und das Profil zeigt den Hinweis wieder.
        r = p.put(URL, json={"urkundennummer": "  "})
        assert r.status_code == 200 and r.json == {"urkundennummer": "", "pruefen": False}, r.get_json()
        assert not _darf(p)["pruefen"] and starten(p, a["id"]).status_code == 403
        assert 'class="notice" id="ur-hinweis"' in p.get("/profil").get_data(as_text=True)
        assert journal(neu_id)[-1] == ("urkundennummer", {"urkundennummer": "1012-0901"}, {"urkundennummer": ""})

        # 8. Ohne Häkchen „Prüfer“: 403 – Materialwart, Führungskraft, Material-Verwaltung, Plattform-Verwaltung; ohne
        #    Modul ebenso. Profil ohne Häkchen: kein Feld; ein Materialwart sieht nur „Unterschrift“.
        for c in (k["wart"], k["fuehrung"], k["katalog"], adm, k["nutzer"]):
            r = c.put(URL, json={"urkundennummer": "1012-0999"})
            assert r.status_code == 403, r.get_json()
        r = k["wart"].put(URL, json={"urkundennummer": "1012-0999"})
        assert "Häkchen" in r.json["error"] and "Leitstelle" in r.json["error"], r.get_json()
        assert zeilen(app, "SELECT COUNT(*) AS n FROM users WHERE urkundennummer = '1012-0999'")[0]["n"] == 0
        html = k["wart"].get("/profil").get_data(as_text=True)
        assert 'id="f-urkunde"' not in html and "<h2>Unterschrift</h2>" in html
        assert "<h2>Stammdaten</h2>" in html
        html = k["fuehrung"].get("/profil").get_data(as_text=True)
        assert 'id="f-urkunde"' not in html and 'id="unterschrift"' not in html

        # 9. Nimmt die Verwaltung das Häkchen, geht die Nummer mit – eintragen geht dann nicht mehr. Häkchen wieder
        #    gesetzt: Erst mit einer neu eingetragenen Nummer darf er prüfen – nichts gilt ungefragt wieder.
        assert p.put(URL, json={"urkundennummer": "1012-0902"}).status_code == 200
        assert adm.put(f"/api/admin/users/{neu_id}", json={"mat_pruefer": False}).status_code == 200
        assert p.put(URL, json={"urkundennummer": "1012-0903"}).status_code == 403
        assert nummer(neu_id) == "" and not _darf(p)["pruefen"] and not _darf(p)["pruefer_haekchen"]
        assert 'id="f-urkunde"' not in p.get("/profil").get_data(as_text=True)
        assert adm.put(f"/api/admin/users/{neu_id}", json={"mat_pruefer": True}).status_code == 200
        assert not _darf(p)["pruefen"] and _darf(p)["pruefer_haekchen"]
        assert p.put(URL, json={"urkundennummer": "1012-0902"}).status_code == 200 and _darf(p)["pruefen"]

        # 10. Eine Urkundennummer aus unsichtbaren Zeichen ist keine – auch nicht über die Nutzerverwaltung.
        nid = k["nutzer_id"]
        for unsichtbar in ("​", "﻿­", "⁠ -"):
            r = adm.put(f"/api/admin/users/{nid}", json={"mat_pruefer": True, "urkundennummer": unsichtbar})
            assert r.status_code == 400, (repr(unsichtbar), r.get_json())
        r = adm.put(f"/api/admin/users/{nid}", json={"mat_pruefer": True, "urkundennummer": "​1012-7​"})
        assert r.status_code == 200 and r.json["user"]["urkundennummer"] == "1012-7", r.get_json()

        # 11. Korrekturen: PUT ohne das Feld löscht nichts; die Verwaltung speichert nur die Rechte – die Nummer bleibt die
        #     neue; Häkchen weg → Nummer weg; Häkchen wieder → ohne Nummer, also noch kein Prüfer.
        p1, pid = k["pruefer"], k["pruefer_id"]
        assert nummer(pid) == "1012-4711"
        for koerper in ({}, {"nummer": "1012-1"}):
            r = p1.put(URL, json=koerper)
            assert r.status_code == 400, (koerper, r.get_json())
        assert nummer(pid) == "1012-4711"
        assert p1.put(URL, json={"urkundennummer": "1012-0815"}).status_code == 200
        assert adm.put(f"/api/admin/users/{pid}", json={"gliederung": "OG Test", "rechte": {"material": 1}}).status_code == 200
        assert nummer(pid) == "1012-0815"
        assert adm.put(f"/api/admin/users/{pid}", json={"mat_pruefer": False}).status_code == 200
        assert nummer(pid) == ""
        assert adm.put(f"/api/admin/users/{pid}", json={"mat_pruefer": True}).status_code == 200
        assert nummer(pid) == "" and not _darf(p1)["pruefen"]
        # pruefer_aus: ohne Häkchen trägt das Protokoll keine (alte) Nummer.
        with app.app_context():
            from app.material.services import pruefung
            konto = {"id": 99, "name": "x", "email": "x@example.org", "mat_pruefer": 0, "urkundennummer": "1012-9999",
                     "signature_png": None}
            assert pruefung.pruefer_aus(konto)["urkunde"] == ""
            konto["mat_pruefer"] = 1
            assert pruefung.pruefer_aus(konto)["urkunde"] == "1012-9999"
    print("Urkundennummer bestanden.")


# --- 9. Prüfung und Durchgang, Kennungen ------------------------------------------------------------------------------------

def test_durchgang_und_kennungen():
    """Ein Entwurf, der vor der Eröffnung eines Durchgangs begann, zählt dort; ein Durchgang für einen Unterordner erfasst
    auch, was aus ihm nach „Gesperrt“ gewandert ist; ein ausgesonderter Artikel bleibt ausgenommen. Eine verworfene
    Prüfung gibt ihre Kennung nicht weiter; ein gelöschter Artikel darf seine Kennung abgeben – seine Geschichte nicht."""
    # Herkunft: test_material.py::test_review_lieferung2 (Befunde 2–4), ::test_review_lieferung2_robust (Kennungen; die
    # Kennung des Durchgangs und „wieder einbeziehen“ stehen in test_mat_durchgang.py::test_kennung_einbeziehen_berichtigung).
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        w, p1, ids, gid = t.w, t.p, t.ids, t.gid
        fahrzeug = ordner(w, gid, "Fahrzeug", "fahrzeug")
        lager = ordner(w, gid, "Lager")
        b = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="B")
        pb = starten(p1, b["id"]).json["pruefung"]
        assert pb["round_id"] is None
        rid = durchgang(w, fahrzeug, "Fahrzeug")
        assert p1.get(f"{API}/pruefungen/{pb['id']}").json["pruefung"]["round_id"] == rid
        assert abschluss(p1, pb["id"], ergebnis="einsatzbereit").status_code == 200
        zeilen_ = {x["id"]: x for x in w.get(f"{API}/durchgaenge/{rid}").json["durchgang"]["artikel"]}
        assert zeilen_[b["id"]]["zustand"] == "erledigt", zeilen_[b["id"]]
        c = neuer_artikel(w, ids["hms"], lager, serial_no="C")
        d = neuer_artikel(w, ids["hms"], lager, serial_no="D")
        assert p1.post(f"{API}/artikel/{c['id']}/sperren", json={"grund": "verlust"}).status_code == 200
        r = w.post(f"{API}/durchgaenge", json={"folder_id": lager, "titel": "Lager"})
        assert r.status_code == 201 and r.json["durchgang"]["zaehlung"]["gesamt"] == 2, r.get_json()
        rid2 = r.json["durchgang"]["id"]
        assert w.post(f"{API}/artikel/{c['id']}/aussondern", json={"grund": "irreparabel"}).status_code == 200
        zeilen_ = {x["id"]: x for x in w.get(f"{API}/durchgaenge/{rid2}").json["durchgang"]["artikel"]}
        assert zeilen_[c["id"]]["zustand"] == "ausgenommen"
        r = w.post(f"{API}/durchgaenge/{rid2}/einbeziehen", json={"item_id": c["id"]})
        assert r.status_code == 409 and "ausgesondert" in r.json["error"], r.get_json()
        assert d["id"] in zeilen_

        # Eine verworfene Prüfung gibt ihre Kennung nicht weiter – ihr Journal bliebe sonst am falschen Vorgang.
        x = neuer_artikel(w, ids["hms"], gid, serial_no="X")
        y = neuer_artikel(w, ids["hms"], gid, serial_no="Y")
        pa = starten(p1, x["id"]).json["pruefung"]["id"]
        assert p1.delete(f"{API}/pruefungen/{pa}", headers=H).status_code == 200
        pb = starten(p1, y["id"]).json["pruefung"]["id"]
        assert pb > pa, (pa, pb)
        assert p1.delete(f"{API}/pruefungen/{pb}", headers=H).status_code == 200
        # Ein gelöschter Artikel darf seine Kennung abgeben – seine Geschichte aber nicht.
        z = neuer_artikel(w, ids["hms"], gid, serial_no="Z")
        assert w.delete(f"{API}/artikel/{z['id']}", headers=H).status_code == 200
        n = neuer_artikel(w, ids["hms"], gid, serial_no="N")
        eigene = [e for e in n["journal"] if e["entity"] == "item"]
        assert [e["action"] for e in eigene] == ["angelegt"] and eigene[0]["nachher"]["serial_no"] == "N", eigene
    print("Prüfung und Durchgang, Kennungen bestanden.")


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print("Alle Tests der Prüfung (Teil A) bestanden.")
