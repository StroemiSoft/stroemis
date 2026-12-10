"""Bestand – Artikel, Ordner, Nummern, Teilnummern, Suche und Zuordnung (app/material/services/bestand.py, nummern.py,
teilnummern.py, search.py, globalsuche.py, zuordnung.py, die Artikel-, Ordner- und Suchrouten in routes.py,
routes_global.py und routes_zuordnung.py):  python tests/test_mat_bestand.py  oder  pytest tests/test_mat_bestand.py

Schnittstelle und gerenderte Seiten über den Test-Client, nach Verhalten gegliedert:
  1. Ordner: Baum, Systemordner, Rechte, Löschen, Verschieben ohne Zyklus, Ordnerfoto
  2. Artikel anlegen und ändern: Inventar- und Seriennummern, Lebensende, Fälligkeit, Intervall, Monatsangaben,
     Verschieben, QR-Adresse
  3. Stammdaten stehen seit der ersten Prüfung fest (Dienst, Trigger, Migration 14)
  4. Systemnummer statt Herstellernummer (Wunsch vom 08.11.2026)
  5. Artikellänge (Schritt 20)
  6. Seriennummern der Bestandteile (Teilnummern, Schritt 25)
  7. Ordnerseite mit dem ganzen Zweig: Gruppen, Filter, Kategorie, Nachladen, Sortierung, Rechte, Leistung
Teil B (services/search.py, globalsuche.py, zuordnung.py, routes_global.py, routes_zuordnung.py):
  8. Suche: Nummern (Serien-, Inventar-, Herstellernummer, Teile), Produkte über die Beschreibung, mit und ohne Index
  9. Suche außerhalb des eigenen Bereichs (globale Seriennummernsuche): Eingaben, Angebot, Steckbrief, Sperrwort,
     QR-Steckbrief und QR-Seite, nur Fremdes, zehn und mehr, Protokoll der Verwaltung, keine Bremse
 10. Personenzuordnung: zuordnen, ändern, lösen, Sammelaktion, Personen eines Ordners, Anzeige und Filter, Lebenslauf
     ohne Namen, Lösen beim Aussondern
Die Abläufe im Browser stehen in test_mat_bestand_browser.py. Abschnitte mit gleichem Aufbau teilen ihn (eine
test_-Funktion ruft mehrere Abschnitte nacheinander).
Herkunft je Test als Kommentar (alte Datei/Befund/Wunsch). Alle Namen, Nummern und Listen sind Platzhalter."""
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (API, H, abgewiesen, anmelden, artikel_lesen, beantragen, bestaetigen, festschreiben, freigeben,  # noqa: E402
                      gleich_wie_unbekannt, gliederung, global_suchen, heute, item, journal, jpeg, katalog_grund, mails,
                      make_app, neuer_artikel, neues_konto, ordner, pdf_seiten, pruefung_festschreiben, roh, sperren,
                      sql, starten, such_protokoll, umgebung, welt, zeilen, zwei_gliederungen)
# Seit Phase 4 nur noch in mat_welt (vorher Kopien hier, Entscheidung 21 des Plans).
from mat_welt import nur_verweis, ref_von, zugeordnet  # noqa: E402

ART = f"{API}/artikel"
FEST = ("Seit der ersten Prüfung stehen die Stammdaten fest – sie sind Teil des Prüfnachweises. Eine Änderung beantragst "
        "du mit Begründung; entscheiden die Materialwarte des Ordners.")


def ok(r, code=200):
    assert r.status_code == code, (r.status_code, r.get_json())
    return r.json


def ordner_lesen(c, fid, **q):
    r = c.get(f"{API}/ordner/{fid}", query_string=q)
    assert r.status_code == 200, r.get_json()
    return r.json["ordner"]


def aendern(c, iid, **d):
    return c.put(f"{ART}/{iid}", json=d)


# --- 1. Ordner --------------------------------------------------------------------------------------------------------

def test_ordner():
    # Herkunft: test_material.py::test_ordner (Lieferung 1, Phase 2).
    with tempfile.TemporaryDirectory() as tmp:
        _app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w = k["wart"]
        gid, system = gliederung(w)
        assert set(system) == {"gesperrt", "ausgesondert"}, system
        for sid in system.values():
            assert w.delete(f"{API}/ordner/{sid}", headers=H).status_code == 409
            assert w.put(f"{API}/ordner/{sid}", json={"name": "Umbenannt"}).status_code == 409
            assert w.post(f"{API}/ordner/{sid}/verschieben", json={"parent_id": None}).status_code == 409
            assert w.post(f"{API}/ordner", json={"name": "Darin", "parent_id": sid}).status_code == 409
            r = w.post(ART, json={"product_id": ids["hms"], "folder_id": sid})
            assert r.status_code == 409, r.get_json()
        # Oben stehen nur Gliederungen – und die legt seit Phase 2 nur die Verwaltung an.
        assert w.post(f"{API}/ordner", json={"name": "Lose", "kind": "standort"}).status_code == 403
        assert k["adm"].post(f"{API}/ordner", json={"name": "Lose", "kind": "standort"}).status_code == 400
        r = w.post(f"{API}/ordner", json={"name": "Fahrzeug GW-W", "kind": "fahrzeug", "parent_id": gid})
        assert r.status_code == 201
        fz = r.json["ordner"]["id"]
        assert w.post(f"{API}/ordner/{fz}/verschieben", json={"parent_id": None}).status_code == 400
        assert w.post(f"{API}/ordner/{gid}/verschieben", json={"parent_id": fz}).status_code == 400   # in sich selbst
        # Eine Gliederung bleibt eine Gliederung.
        assert w.put(f"{API}/ordner/{gid}", json={"kind": "standort"}).status_code == 409
        # Ein Ordner, der zur Gliederung wird, bekommt seine Systemordner.
        bez = ordner(w, gid, "Bezirk")
        assert w.put(f"{API}/ordner/{bez}", json={"kind": "gliederung"}).status_code == 200
        kinder = [o for o in w.get(f"{API}/ordner").json["ordner"] if o["parent_id"] == bez]
        assert sorted(o["system_kind"] for o in kinder) == ["ausgesondert", "gesperrt"]
        # Lesen ja, ändern nein: Führungskraft und Prüfer verwalten keine Ordner.
        for wer in ("fuehrung", "pruefer"):
            assert k[wer].get(f"{API}/ordner/{gid}").status_code == 200
            assert k[wer].post(f"{API}/ordner", json={"name": "X", "kind": "gliederung"}).status_code == 403
            assert k[wer].put(f"{API}/ordner/{fz}", json={"name": "X"}).status_code == 403
        # Löschen nur leer; die Gliederung nimmt ihre leeren Systemordner mit.
        r = w.post(ART, json={"product_id": ids["hms"], "folder_id": fz})
        assert r.status_code == 201, r.get_json()
        assert w.delete(f"{API}/ordner/{fz}", headers=H).status_code == 409
        assert w.delete(f"{ART}/{r.json['artikel']['id']}", headers=H).status_code == 200
        assert w.delete(f"{API}/ordner/{fz}", headers=H).status_code == 200
        # Löschen darf, wer den Ordner darüber verwaltet – eine Gliederung auf oberster Ebene nur die Verwaltung.
        assert w.delete(f"{API}/ordner/{gid}", headers=H).status_code == 403
        assert k["adm"].delete(f"{API}/ordner/{gid}", headers=H).status_code == 409     # Bezirk liegt darin
        assert w.delete(f"{API}/ordner/{bez}", headers=H).status_code == 200
        assert k["adm"].delete(f"{API}/ordner/{gid}", headers=H).status_code == 200
        assert not [o for o in k["adm"].get(f"{API}/ordner").json["ordner"]]
    print("Ordner bestanden.")


def test_ordner_verschieben_foto_suchfeld():
    """Ein Aufbau für „Verschieben ohne Zyklus“, „Ordner in den eigenen Zweig verschieben“ und „Ordnerfoto und
    Suchfeld“."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        gid, _ = gliederung(k["wart"])
        ordner_verschieben_ohne_zyklus(app, k, gid)
        ordner_in_den_eigenen_zweig(app, k, gid)
        ordnerfoto_und_suchfeld(k, gid)


def ordner_verschieben_ohne_zyklus(app, k, gid):
    # Herkunft: test_material.py::test_review_befunde, Befund 11 (Review Lieferung 1): gleichzeitig A→B und B→A.
    w = k["wart"]
    fa, fb = ordner(w, gid, "A"), ordner(w, gid, "B")
    c1, c2 = anmelden(app, "wart@example.org", "passwort1"), anmelden(app, "wart@example.org", "passwort1")
    for _ in range(8):
        t1 = threading.Thread(target=lambda: c1.post(f"{API}/ordner/{fa}/verschieben", json={"parent_id": fb}))
        t2 = threading.Thread(target=lambda: c2.post(f"{API}/ordner/{fb}/verschieben", json={"parent_id": fa}))
        for x in (t1, t2):
            x.start()
        for x in (t1, t2):
            x.join()
        baum = {o["id"]: o["parent_id"] for o in w.get(f"{API}/ordner").json["ordner"]}
        for start in (fa, fb):
            x, gesehen = start, set()
            while x is not None:
                assert x not in gesehen, "Zyklus im Ordnerbaum"
                gesehen.add(x)
                x = baum[x]
        for f in (fa, fb):
            w.post(f"{API}/ordner/{f}/verschieben", json={"parent_id": gid})
    print("Verschieben ohne Zyklus bestanden.")


def ordner_in_den_eigenen_zweig(app, k, gid):
    """Ein Ordner in seinen eigenen Elternordner verschoben: nichts geschieht (kein Journaleintrag, Antwort 200). Der
    Elternordner in seinen eigenen Unterordner: Die Schnittstelle lehnt ab, und der Dienst selbst lehnt unter seiner
    Schreibsperre ebenso ab – bisher erreichte das nur der Wettlauf in ordner_verschieben_ohne_zyklus (bestand.py,
    „Ein Ordner kann nicht in sich selbst liegen.“)."""
    # Herkunft: Plan „Tests der Materialablage nach Funktion umbauen“, Entscheidung 13 (Phase 4, 10.12.2026).
    from flask import g

    from app import db
    from app.material.services import Abgelehnt, bestand
    w = k["wart"]
    eltern = ordner(w, gid, "Platzhalter Eltern")
    kind = ordner(w, eltern, "Platzhalter Kind")

    def verschoben(fid):
        return zeilen(app, "SELECT COUNT(*) AS n FROM mat_audit WHERE entity = 'folder' AND entity_id = ? "
                           "AND action = 'verschoben'", (fid,))[0]["n"]

    r = w.post(f"{API}/ordner/{kind}/verschieben", json={"parent_id": eltern})
    assert r.status_code == 200 and r.json["ordner"]["parent_id"] == eltern, r.get_json()
    assert verschoben(kind) == 0
    r = w.post(f"{API}/ordner/{eltern}/verschieben", json={"parent_id": kind})
    assert r.status_code == 400, r.get_json()
    with app.test_request_context():
        g.user = db.query("SELECT * FROM users WHERE id = ?", (k["wart_id"],), one=True)
        try:
            bestand.ordner_verschieben(eltern, kind)
            raise AssertionError("Elternordner in den eigenen Unterordner verschoben")
        except Abgelehnt as exc:
            assert str(exc) == "Ein Ordner kann nicht in sich selbst liegen." and exc.code == 400, (str(exc), exc.code)
    baum = {o["id"]: o["parent_id"] for o in w.get(f"{API}/ordner").json["ordner"]}
    assert baum[eltern] == gid and baum[kind] == eltern, baum
    assert verschoben(eltern) == 0
    print("Ordner in den eigenen Zweig verschieben bestanden.")


def ordnerfoto_und_suchfeld(k, gid):
    """Das Ordnerfoto öffnet groß wie ein Produktbild: Der Ordner liefert neben Web- und Vorschaufassung das Original
    (nur für Konten mit Zugang zum Modul). Das Nummernsuchfeld korrigiert nichts und schreibt groß (iOS)."""
    # Herkunft: test_material_l5.py::test_formulare_ordnerfoto_und_suchfeld (Lieferung 5, Geräte).
    from PIL import Image
    w, f = k["wart"], k["fuehrung"]
    o = w.get(f"{API}/ordner/{gid}").json["ordner"]
    assert o["foto"] is None and o["original"] is None, o
    r = w.post(f"{API}/ordner/{gid}/foto", data={"file": (jpeg(400, 200), "regal.jpg")}, headers=H,
               content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    o = f.get(f"{API}/ordner/{gid}").json["ordner"]
    assert o["original"].startswith("/media/material/orig/") and o["foto"].startswith("/media/material/web/"), o
    assert f.get(o["foto"]).status_code == 200
    r = f.get(o["original"])
    assert r.status_code == 200 and Image.open(io.BytesIO(r.data)).size == (400, 200)
    assert k["nutzer"].get(o["original"]).status_code == 403
    # Auch in der Liste der Ordner (Leiste) steht das Original, ohne Foto keins.
    baum = {x["id"]: x for x in f.get(f"{API}/ordner").json["ordner"]}
    assert baum[gid]["original"] == o["original"]
    assert w.delete(f"{API}/ordner/{gid}/foto", headers=H).status_code == 200
    assert f.get(f"{API}/ordner/{gid}").json["ordner"]["original"] is None
    html = f.get(f"/materialablage/ordner/{gid}").get_data(as_text=True)
    feld = html[html.index('name="q"'):]
    feld = feld[:feld.index(">")]
    for attr in ('autocapitalize="characters"', 'autocorrect="off"', 'spellcheck="false"', 'enterkeyhint="search"'):
        assert attr in feld, (attr, feld)
    print("Ordnerfoto (Original) und Suchfeld bestanden.")


# --- 2. Artikel anlegen und ändern --------------------------------------------------------------------------------------

def test_artikel():
    # Herkunft: test_material.py::test_artikel (Lieferung 1: Nummern, Lebensende, Fälligkeit, Verschieben, QR).
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w = k["wart"]
        gid, system = gliederung(w)
        tag = heute()
        # Ohne Herstellernummer: eindeutige Inventar- und Seriennummer vom System.
        nummern = []
        for _ in range(3):
            a = ok(w.post(ART, json={"product_id": ids["hms"], "folder_id": gid}), 201)["artikel"]
            nummern.append((a["inventory_no"], a["serial_no"], a["serial_generated"]))
        assert [n[0] for n in nummern] == ["M-000001", "M-000002", "M-000003"], nummern
        assert [n[1] for n in nummern] == ["STR-000001", "STR-000002", "STR-000003"] and all(n[2] for n in nummern)
        # Mit Herstellernummer bleibt sie; dieselbe Nummer beim selben Produkt ist eine Dublette.
        r = w.post(ART, json={"product_id": ids["hms"], "folder_id": gid, "serial_no": "HB7-0001"})
        assert r.status_code == 201 and r.json["artikel"]["serial_no"] == "HB7-0001" and not r.json["artikel"]["serial_generated"]
        hms_mit = r.json["artikel"]
        assert w.post(ART, json={"product_id": ids["hms"], "folder_id": gid, "serial_no": "hb7-0001"}).status_code == 409
        # Das Muster der vergebenen Nummern ist für Herstellernummern gesperrt.
        assert w.post(ART, json={"product_id": ids["hms"], "folder_id": gid, "serial_no": "STR-999999"}).status_code == 400
        # Eine gelöschte Inventarnummer wird nie wieder vergeben.
        assert w.delete(f"{ART}/{hms_mit['id']}", headers=H).status_code == 200
        r = w.post(ART, json={"product_id": ids["hms"], "folder_id": gid})
        assert r.json["artikel"]["inventory_no"] == "M-000005", r.json["artikel"]["inventory_no"]

        # retire_by nur bei textil: Herstelldatum (Monat genügt) + Lebensdauer; bei Metall leer.
        r = w.post(ART, json={"product_id": ids["gurt"], "folder_id": gid})
        assert r.status_code == 400 and "Herstelldatum" in r.json["error"]
        r = w.post(ART, json={"product_id": ids["gurt"], "folder_id": gid, "manufactured_on": "2020-03"})
        assert r.status_code == 201 and r.json["artikel"]["retire_by"] == "2030-03-01", r.get_json()
        gurt = r.json["artikel"]
        assert gurt["lebensdauer"]["festgeschrieben"] and gurt["lebensdauer"]["jahre"] == 10
        metall = w.get(f"{ART}/1").json["artikel"]
        assert metall["retire_by"] is None and metall["lebensdauer"] is None
        assert w.post(ART, json={"product_id": ids["hms"], "folder_id": gid, "retire_by": "2030-01-01"}).status_code == 400
        assert w.put(f"{ART}/1", json={"retire_by": "2030-01-01"}).status_code == 400
        # Lebensende nur vorziehen, nie verschieben.
        r = w.put(f"{ART}/{gurt['id']}", json={"retire_by": "2031-01-01"})
        assert r.status_code == 400 and "vorziehen" in r.json["error"]
        r = w.put(f"{ART}/{gurt['id']}", json={"retire_by": "2029-06-30"})
        assert r.status_code == 200 and r.json["artikel"]["retire_by"] == "2029-06-30"
        # Eine textile Probe mit abgelaufener Lebensdauer: Status „Lebensdauer erreicht“.
        r = w.post(ART, json={"product_id": ids["gurt"], "folder_id": gid, "manufactured_on": "2010-05"})
        assert r.json["artikel"]["status"] == "lebensdauer", r.json["artikel"]["status"]

        # Fälligkeit: Vorschlag = Beginn der Nutzung + Intervall; ohne Prüfung höchstens heute + Intervall;
        # danach nur vorziehen.
        erst = (tag - timedelta(days=30)).isoformat()
        v = w.get(f"{ART}/vorschlag?product_id={ids['hms']}&folder_id={gid}&first_use_on={erst}").json["vorschlag"]
        assert v["intervall"]["monate"] == 12 and v["retire_by"] is None
        a = w.post(ART, json={"product_id": ids["hms"], "folder_id": gid, "first_use_on": erst}).json["artikel"]
        assert a["next_due_on"] == v["next_due_on"], (a["next_due_on"], v)
        zu_spaet = (tag + timedelta(days=400)).isoformat()
        r = w.post(ART, json={"product_id": ids["hms"], "folder_id": gid, "next_due_on": zu_spaet})
        assert r.status_code == 400 and "höchstens ein Intervall" in r.json["error"]
        frueher = (date.fromisoformat(a["next_due_on"]) - timedelta(days=60)).isoformat()
        r = w.put(f"{ART}/{a['id']}", json={"next_due_on": frueher})
        assert r.status_code == 200 and r.json["artikel"]["next_due_on"] == frueher
        r = w.put(f"{ART}/{a['id']}", json={"next_due_on": a["next_due_on"]})
        assert r.status_code == 400 and "vorziehen" in r.json["error"]
        # Intervall: Die Organisation kann verschärfen, nicht verlängern.
        assert w.put(f"{ART}/{a['id']}", json={"interval_months": 18}).status_code == 400
        r = w.post(f"{API}/ordner", json={"name": "Fahrzeug", "kind": "fahrzeug", "parent_id": gid, "interval_months": 6})
        fz = r.json["ordner"]["id"]
        assert w.post(f"{ART}/verschieben", json={"ids": [a["id"]], "folder_id": fz}).status_code == 200
        iv = w.get(f"{ART}/{a['id']}").json["artikel"]["intervall"]
        assert iv["monate"] == 6 and "Fahrzeug" in iv["quelle"], iv
        assert w.put(f"{API}/ordner/{fz}", json={"interval_months": 24}).status_code == 200
        iv = w.get(f"{ART}/{a['id']}").json["artikel"]["intervall"]
        assert iv["monate"] == 12 and iv["organisation"][0] == 24, iv

        # Mehrfachauswahl: mehrere Artikel auf einmal verschieben; nie in einen Systemordner.
        # Die Ordnerseite zeigt seit dem 05.11.2026 den ganzen Zweig – hier die Artikel direkt in der Gliederung.
        alle = [x["id"] for x in w.get(f"{API}/ordner/{gid}").json["ordner"]["artikel"] if x["folder_id"] == gid]
        assert w.post(f"{ART}/verschieben", json={"ids": alle, "folder_id": system["gesperrt"]}).status_code == 409
        r = w.post(f"{ART}/verschieben", json={"ids": alle, "folder_id": fz})
        assert r.status_code == 200 and r.json["verschoben"] == len(alle)
        assert [g["id"] for g in w.get(f"{API}/ordner/{gid}").json["ordner"]["gruppen"]] == [fz]
        # Ein gesperrter Artikel bleibt, wo er ist (hier von Hand gesetzt; die Sperre selbst prüft die Prüfung).
        sql(app, "UPDATE mat_item SET lock_state = 'gesperrt', folder_id = ?, origin_folder_id = ? WHERE id = ?",
            (system["gesperrt"], fz, alle[0]))
        r = w.post(f"{ART}/verschieben", json={"ids": [alle[0]], "folder_id": fz})
        assert r.status_code == 409 and "Freiprüfung" in r.json["error"]
        # Nur der Materialwart (und die Material-Verwaltung) legt an und verschiebt.
        for wer in ("fuehrung", "pruefer"):
            assert k[wer].post(ART, json={"product_id": ids["hms"], "folder_id": fz}).status_code == 403
            assert k[wer].post(f"{ART}/verschieben", json={"ids": alle[1:2], "folder_id": gid}).status_code == 403
        # Die QR-Adresse führt über die Anmeldung zum Artikel.
        art = w.get(f"{ART}/{alle[1]}").json["artikel"]
        assert art["qr_adresse"].startswith("https://xn--strmis-yxa.de/m/"), art["qr_adresse"]
        token = art["qr_adresse"].rsplit("/", 1)[1]
        r = app.test_client().get(f"/m/{token}")
        assert r.status_code == 302 and "/login" in r.headers["Location"]
        r = k["fuehrung"].get(f"/m/{token}")
        assert r.status_code == 302 and r.headers["Location"].endswith(f"/materialablage/artikel/{alle[1]}")
        assert k["nutzer"].get(f"/m/{token}").status_code == 403
        assert k["fuehrung"].get("/m/gibt-es-nicht").status_code == 404
        # Ohne Zugang zum Modul verrät die Schnittstelle nicht, welche Artikel es gibt.
        # Herkunft: test_material.py::test_review_befunde, Befund 13.
        assert k["nutzer"].get(f"{ART}/{art['id']}").status_code == 403
        assert k["nutzer"].get(f"{ART}/999999").status_code == 403
        datumsangaben(k, ids, gid)
    print("Artikel bestanden.")


def datumsangaben(k, ids, gid):
    """Kauf und Erstgebrauch wie die Herstellung auch als Monat: gespeichert wie eingegeben, gerechnet ab dem
    Monatsersten; der laufende Monat liegt nicht in der Zukunft, der Monat der Herstellung nicht davor. Ein Tag in der
    Zukunft gibt es nicht; der Vorschlag liegt nie hinter heute + Intervall."""
    # Herkunft: test_material.py::test_monatsangaben und ::test_review_befunde, Befund 1 (Review Lieferung 1).
    # Läuft im Aufbau von test_artikel (eigene Artikel direkt in der Gliederung).
    w = k["wart"]
    dieser = heute().strftime("%Y-%m")
    naechster = (heute().replace(day=28) + timedelta(days=5)).strftime("%Y-%m")
    morgen = (heute() + timedelta(days=1)).isoformat()
    vorschlag = f"{ART}/vorschlag?product_id={ids['hms']}&folder_id={gid}"

    def anlegen(**f):
        return w.post(ART, json=dict({"product_id": ids["hms"], "folder_id": gid}, **f))
    for feld in ("first_use_on", "purchased_on"):
        r = anlegen(**{feld: morgen})
        assert r.status_code == 400 and "Zukunft" in r.json["error"], (feld, r.get_json())
        r = w.get(f"{vorschlag}&{feld}={morgen}")
        assert r.status_code == 400, r.get_json()
    v = w.get(vorschlag).json["vorschlag"]
    assert v["next_due_on"] <= v["spaetestens"]
    r = w.get(f"{vorschlag}&first_use_on=2025-04")
    assert r.status_code == 200 and r.json["vorschlag"]["next_due_on"] == "2026-04-01", r.get_json()
    r = anlegen(manufactured_on="2025-01", purchased_on="2025-03", first_use_on="2025-04")
    assert r.status_code == 201, r.get_json()
    a = r.json["artikel"]
    assert (a["purchased_on"], a["first_use_on"], a["next_due_on"]) == ("2025-03", "2025-04", "2026-04-01"), a
    # Der laufende Monat ist erlaubt, der nächste liegt in der Zukunft.
    assert anlegen(purchased_on=dieser).status_code == 201
    r = anlegen(first_use_on=naechster)
    assert r.status_code == 400 and "Zukunft" in r.json["error"], r.get_json()
    r = w.get(f"{vorschlag}&purchased_on={naechster}")
    assert r.status_code == 400 and "Zukunft" in r.json["error"], r.get_json()
    # Vor der Herstellung nicht – im selben Monat schon, auch neben einem Tagesdatum der Herstellung.
    r = anlegen(manufactured_on="2025-05", first_use_on="2025-04")
    assert r.status_code == 400 and "vor dem Herstelldatum" in r.json["error"], r.get_json()
    assert anlegen(manufactured_on="2025-05-20", first_use_on="2025-05").status_code == 201
    for falsch in ("2025-13", "05/2025", "2025-5"):
        assert anlegen(purchased_on=falsch).status_code == 400, falsch
    # Ändern: ein Monat statt eines Tagesdatums und zurück.
    stand = w.get(f"{ART}/{a['id']}").json["artikel"]["stand"]
    r = w.put(f"{ART}/{a['id']}", json={"stand": stand, "purchased_on": "2025-02-14"})
    assert r.status_code == 200 and r.json["artikel"]["purchased_on"] == "2025-02-14", r.get_json()
    r = w.put(f"{ART}/{a['id']}", json={"stand": r.json["artikel"]["stand"], "purchased_on": "2025-02"})
    assert r.status_code == 200 and r.json["artikel"]["purchased_on"] == "2025-02", r.get_json()
    print("Datumsangaben bestanden.")


# --- 3. Stammdaten stehen seit der ersten Prüfung fest ----------------------------------------------------------------

def stammdaten_aufbau(tmp):
    """welt mit Lager und zwei Karabinern (HMS Beta): eigen mit Herstellernummer, system mit STR-Nummer."""
    t = welt(tmp)
    t.lager = ordner(t.w, t.gid, "Lager")
    t.eigen = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="SD-100a", manufactured_on="2024-03")["id"]
    t.system = neuer_artikel(t.w, t.ids["hms"], t.lager, manufactured_on="2024-03")
    assert t.system["serial_no"].startswith("STR-"), t.system
    t.system = t.system["id"]
    return t


def test_stammdaten_fest():
    """Vor der Prüfung und mit Entwurf frei änderbar; nach der ersten abgeschlossenen Prüfung 409 bei jeder echten
    Änderung, 200 bei denselben Werten (auch Groß/klein, leere Seriennummer, weggelassene Felder)."""
    # Herkunft: test_material_stammdaten.py::test_dienst (Nachbesserung vom 21.10.2026).
    with tempfile.TemporaryDirectory() as tmp:
        t = stammdaten_aufbau(tmp)
        w, p, eigen = t.w, t.p, t.eigen
        a = artikel_lesen(w, eigen)
        assert a["stammdaten_fest"] is False, a
        # Vor der ersten Prüfung: beides änderbar.
        r = aendern(w, eigen, serial_no="SD-100", manufactured_on="2024-02")
        assert r.status_code == 200, r.get_json()
        assert (r.json["artikel"]["serial_no"], r.json["artikel"]["manufactured_on"]) == ("SD-100", "2024-02")
        # Ein offener Entwurf zählt nicht.
        r = starten(p, eigen)
        assert r.status_code in (200, 201), r.get_json()
        pid = r.json["pruefung"]["id"]
        assert artikel_lesen(w, eigen)["stammdaten_fest"] is False
        r = aendern(w, eigen, serial_no="SD-101", manufactured_on="2024-01")
        assert r.status_code == 200, r.get_json()
        # Abgeschlossen: ab jetzt fest.
        r = festschreiben(p, pid, ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        a = artikel_lesen(w, eigen)
        assert a["stammdaten_fest"] is True and a["serial_no"] == "SD-101" and a["manufactured_on"] == "2024-01", a
        vorher = item(t.app, eigen)
        for d in ({"serial_no": "SD-999"}, {"manufactured_on": "2023-12"}, {"manufactured_on": "2024-01-15"},
                  {"manufactured_on": ""}, {"manufactured_on": None},
                  {"serial_no": "SD-999", "manufactured_on": "2024-01"}):
            r = aendern(w, eigen, **d)
            assert r.status_code == 409 and r.json["error"] == FEST, (d, r.status_code, r.get_json())
        assert item(t.app, eigen) == vorher
        # Dieselben Werte stören nicht – auch nicht in anderer Schreibweise; gespeichert bleibt die bisherige.
        for d in ({"serial_no": "SD-101", "manufactured_on": "2024-01", "notes": "Bemerkung 1"},
                  {"serial_no": "sd-101", "notes": "Bemerkung 2"},
                  {"serial_no": "", "notes": "Bemerkung 3"},
                  {"serial_no": " SD-101 ", "manufactured_on": " 2024-01 ", "notes": "Bemerkung 4"},
                  {"notes": "Bemerkung 5"}):                        # so schickt es der Dialog bei festen Werten
            r = aendern(w, eigen, **d)
            assert r.status_code == 200, (d, r.get_json())
            z = item(t.app, eigen)
            assert (z["serial_no"], z["manufactured_on"], z["notes"]) == ("SD-101", "2024-01", d["notes"]), z
        # Mit dem Stand aus dem Dialog (stand) wie in der Oberfläche; der Kauf ist seit dem 24.10.2026 ebenfalls fest.
        a = artikel_lesen(w, eigen)
        r = aendern(w, eigen, stand=a["stand"], notes="")
        assert r.status_code == 200 and r.json["artikel"]["notes"] == "", r.get_json()
        r = aendern(w, eigen, purchased_on="2024-04")
        assert r.status_code == 409 and r.json["error"] == FEST, r.get_json()

        # Vom System vergebene STR-Nummer: vor der Prüfung ersetzt eine Herstellernummer sie …
        r = aendern(w, t.system, serial_no="SD-200")
        assert r.status_code == 200 and r.json["artikel"]["serial_generated"] is False, r.get_json()
        # … ein anderer Artikel bleibt bei seiner STR-Nummer, wird geprüft, und danach ist auch sie fest.
        anderer = neuer_artikel(w, a["product_id"], a["folder_id"], manufactured_on="2024-03")
        str_nr = anderer["serial_no"]
        r = starten(p, anderer["id"])
        assert festschreiben(p, r.json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
        r = aendern(w, anderer["id"], serial_no="SD-300")
        assert r.status_code == 409 and r.json["error"] == FEST, r.get_json()
        for d in ({"serial_no": ""}, {"serial_no": str_nr}, {"serial_no": str_nr.lower()}):
            r = aendern(w, anderer["id"], notes="ok", **d)
            assert r.status_code == 200, (d, r.get_json())
            z = item(t.app, anderer["id"])
            assert (z["serial_no"], z["serial_generated"]) == (str_nr, 1), z
        assert artikel_lesen(w, anderer["id"])["stammdaten_fest"] is True
    print("Stammdaten fest bestanden.")


def test_stammdaten_trigger():
    """Der Trigger fängt eine Änderung an der Datenbank vorbei – nur nach einer abgeschlossenen Prüfung, nur bei einem
    anderen Wert. Über die Schnittstelle käme er als 409 an (Fehlerbehandler für Integritätsfehler)."""
    # Herkunft: test_material_stammdaten.py::test_trigger (Schritt 14).
    with tempfile.TemporaryDirectory() as tmp:
        t = stammdaten_aufbau(tmp)
        p, eigen = t.p, t.eigen
        pid = starten(p, eigen).json["pruefung"]["id"]
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            # Entwurf: noch frei.
            conn.execute("UPDATE mat_item SET serial_no = 'SD-Entwurf', manufactured_on = '2024-02' WHERE id = ?",
                         (eigen,))
            conn.execute("UPDATE mat_item SET serial_no = 'SD-100a', manufactured_on = '2024-03' WHERE id = ?", (eigen,))
            conn.commit()
        finally:
            conn.close()
        assert festschreiben(p, pid, ergebnis="einsatzbereit").status_code == 200
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            for befehl in ("UPDATE mat_item SET serial_no = 'SD-anders' WHERE id = ?",
                           "UPDATE mat_item SET serial_no = 'sd-100A' WHERE id = ?",          # auch Groß/klein
                           "UPDATE mat_item SET manufactured_on = '2024-03-01' WHERE id = ?",
                           "UPDATE mat_item SET manufactured_on = NULL WHERE id = ?"):
                try:
                    conn.execute(befehl, (eigen,))
                    raise AssertionError(befehl)
                except sqlite3.IntegrityError as e:
                    assert "ersten Prüfung fest" in str(e), e
            # Derselbe Wert und andere Spalten gehen durch; der ungeprüfte Artikel bleibt frei.
            conn.execute("UPDATE mat_item SET serial_no = serial_no, manufactured_on = manufactured_on, notes = 'x' "
                         "WHERE id = ?", (eigen,))
            conn.execute("UPDATE mat_item SET serial_no = 'SD-frei', manufactured_on = NULL WHERE id = ?", (t.system,))
            conn.commit()
        finally:
            conn.close()
        assert (item(t.app, eigen)["serial_no"], item(t.app, t.system)["serial_no"]) == ("SD-100a", "SD-frei")
    print("Stammdaten-Trigger bestanden.")


def _schema_14(pfad):
    conn = sqlite3.connect(pfad)
    try:
        version = conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0]
        trigger = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger' "
                                              "AND tbl_name = 'mat_item'")}
        return version, trigger
    finally:
        conn.close()


def _tabellen(pfad):
    conn = sqlite3.connect(pfad)
    try:
        return {n: conn.execute(f"SELECT * FROM {n} ORDER BY rowid").fetchall() for (n,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'mat%' AND name NOT LIKE '%fts%'")}
    finally:
        conn.close()


def test_stammdaten_migration_14():
    """Frisch, 13 → Endversion (Trigger entfernt, Version 13; Daten unverändert), zweiter Lauf ohne Änderung; 7 → Endversion
    aus einer Kopie, wenn MATERIAL_KOPIE_STAND_7 sie nennt (die Quelle bleibt unberührt). Seit Schritt 15 ersetzt dieser
    den Trigger aus Schritt 14 (gleicher Name, mit den Ausnahmen des Änderungsantrags)."""
    # Herkunft: test_material_stammdaten.py::test_migration_14.
    import shutil

    from app.material import models
    trigger_14, trigger_15 = "mat_item_stammdaten_fest", "mat_item_antrag_angewendet"
    endversion = str(models.SCHEMA_VERSION)
    with tempfile.TemporaryDirectory() as tmp:
        make_app(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        version, trigger = _schema_14(pfad)
        assert version == endversion and trigger_14 in trigger, (version, trigger)
        conn = sqlite3.connect(pfad)
        conn.execute("INSERT INTO mat_meta (schluessel, wert) VALUES ('probe', 'x')")
        conn.execute(f"DROP TRIGGER {trigger_14}")
        conn.execute("UPDATE mat_meta SET wert = '13' WHERE schluessel = 'schema_version'")
        conn.commit()
        conn.close()
        stand = _tabellen(pfad)
        make_app(tmp)
        version, trigger = _schema_14(pfad)
        assert version == endversion and trigger_14 in trigger, (version, trigger)
        nachher = _tabellen(pfad)
        for x in (stand, nachher):
            x["mat_meta"] = [r for r in x["mat_meta"] if r[0] != "schema_version"]
        assert nachher == stand
        conn = sqlite3.connect(pfad)
        assert models.migrieren(conn) == models.SCHEMA_VERSION >= 14
        conn.execute("BEGIN")
        n = conn.total_changes
        models._schritt_14(conn)
        assert conn.total_changes == n
        conn.rollback()
        conn.close()
    kopie = os.environ.get("MATERIAL_KOPIE_STAND_7") or ""
    if not (kopie and os.path.exists(kopie)):
        print("Migration 7 → Endversion übersprungen (MATERIAL_KOPIE_STAND_7 nicht gesetzt).")
        return
    from mat_welt import bis_schritt
    with tempfile.TemporaryDirectory() as tmp13, tempfile.TemporaryDirectory() as tmp14:
        for d in (tmp13, tmp14):
            shutil.copyfile(kopie, os.path.join(d, "stroemis.db"))
        bis_schritt(13)(make_app, tmp13)
        make_app(tmp14)
        v13, t13 = _schema_14(os.path.join(tmp13, "stroemis.db"))
        v14, t14 = _schema_14(os.path.join(tmp14, "stroemis.db"))
        # Seit Schritt 16 kommen die Trigger gegen Umwege an der Sperre vorbei dazu.
        umwege = {"mat_item_ersetzen", "mat_item_kennung", "mat_item_geprueft_loeschen", "mat_item_produkt_fest"}
        assert (v13, v14) == ("13", endversion) and trigger_14 not in t13 and \
            t14 == t13 | {trigger_14, trigger_15} | umwege, (v13, v14, t13, t14)
        vorher, nachher = _tabellen(os.path.join(tmp13, "stroemis.db")), _tabellen(os.path.join(tmp14, "stroemis.db"))
        for x in (vorher, nachher):
            x["mat_meta"] = [r for r in x["mat_meta"] if r[0] != "schema_version"]
        assert nachher.pop("mat_item_change") == []                    # Schritt 15: neu und leer
        assert {n: len(z) for n, z in vorher.items()} == {n: len(z) for n, z in nachher.items()}
        assert len(nachher["mat_item"]) > 0
        conn = sqlite3.connect(os.path.join(tmp14, "stroemis.db"))
        try:
            geprueft = conn.execute("SELECT item_id FROM mat_inspection WHERE completed_at IS NOT NULL LIMIT 1").fetchone()
            if geprueft:
                try:
                    conn.execute("UPDATE mat_item SET serial_no = serial_no || '-x' WHERE id = ?", geprueft)
                    raise AssertionError("Trigger fehlt")
                except sqlite3.IntegrityError:
                    pass
        finally:
            conn.close()
    print("Migration 14 bestanden.")


# --- 4. Systemnummer statt Herstellernummer -----------------------------------------------------------------------------

SCHON = "schon eine Seriennummer vom System"


def systemnummer_aufbau(tmp):
    """welt mit Lager: Karabiner k1 (AN-100) und k2 (STR-Nummer) geprüft, Karabiner neu1 (AN-NEU) ungeprüft."""
    t = welt(tmp)
    t.lager = ordner(t.w, t.gid, "Lager")
    t.k1 = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="AN-100", manufactured_on="2024-03",
                         purchased_on="2024-05")["id"]
    t.k2 = neuer_artikel(t.w, t.ids["hms"], t.lager)["id"]
    t.neu1 = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="AN-NEU")["id"]
    for iid in (t.k1, t.k2):
        pruefung_festschreiben(t.p, iid)
    return t


def systemnummer(app, iid):
    """Die erwartete Systemnummer: STR- mit der Zahl der Inventarnummer."""
    return "STR-" + item(app, iid)["inventory_no"][2:]


def test_systemnummer():
    """Materialwart: AN-NEU → STR-<Inventarnummer>, serial_generated 1, Journal „geaendert“ mit alter und neuer Nummer;
    die Artikelansicht nennt die Systemnummer nur, solange er keine hat. Zweites Mal 409, zugleich eine andere Nummer
    400, kein Ja/Nein 400. Prüfer 403, Führungskraft 403, nach der ersten Prüfung 409 (nur per Antrag). Eine echte
    Herstellernummer ersetzt sie wieder; die Nummer bekommt nie ein anderer Artikel – liegt sie (per SQL) schon bei
    einem anderen Artikel desselben Produkts, 409."""
    # Herkunft: test_material_systemnummer.py::test_direkt (Wunsch vom 08.11.2026).
    from app.material.services import antrag
    with mails(antrag), tempfile.TemporaryDirectory() as tmp:
        t = systemnummer_aufbau(tmp)
        systemnummer_direkt(t)
        systemnummer_trigger(t, tmp)


def systemnummer_direkt(t):
    sn = systemnummer(t.app, t.neu1)
    a = artikel_lesen(t.w, t.neu1)
    assert a["systemnummer"] == sn and not a["serial_generated"] and not a["stammdaten_fest"], a
    assert artikel_lesen(t.w, t.k2)["systemnummer"] is None            # hat schon eine vom System
    for c in (t.p, t.f):
        r = aendern(c, t.neu1, systemnummer=True)
        assert r.status_code == 403, r.get_json()
    r = aendern(t.w, t.neu1, systemnummer=True, serial_no="AN-ANDERS")
    assert r.status_code == 400 and "nicht beides" in r.json["error"], r.get_json()
    r = aendern(t.w, t.neu1, systemnummer="vielleicht")
    assert r.status_code == 400 and "ja oder nein" in r.json["error"], r.get_json()
    assert item(t.app, t.neu1)["serial_no"] == "AN-NEU"
    # Nach der ersten Prüfung nur per Antrag.
    r = aendern(t.w, t.k1, systemnummer=True)
    assert r.status_code == 409 and r.json["error"] == FEST, r.get_json()
    # Gleiche Nummer wie bisher mitgeschickt (der Dialog leert das Feld, ein älterer schickt sie mit): geht.
    r = aendern(t.w, t.neu1, systemnummer=True, serial_no="an-neu", stand=a["stand"])
    assert r.status_code == 200, r.get_json()
    z = item(t.app, t.neu1)
    assert (z["serial_no"], z["serial_generated"]) == (sn, 1), z
    j = journal(t.app, t.neu1, "geaendert")[-1]
    assert j["vorher"] == {"serial_no": "AN-NEU", "serial_generated": False}, j
    assert j["nachher"] == {"serial_no": sn, "serial_generated": True}, j
    neu = r.json["artikel"]
    assert neu["systemnummer"] is None and neu["serial_generated"] is True and neu["serial_no"] == sn
    r = aendern(t.w, t.neu1, systemnummer=True)
    assert r.status_code == 409 and SCHON in r.json["error"], r.get_json()
    # Wieder eine Herstellernummer: die Systemnummer ist frei – aber nur für diesen Artikel.
    assert aendern(t.w, t.neu1, serial_no="AN-NEU-2").status_code == 200
    assert (item(t.app, t.neu1)["serial_no"], item(t.app, t.neu1)["serial_generated"]) == ("AN-NEU-2", 0)
    andere = neuer_artikel(t.w, t.ids["hms"], t.lager)
    assert andere["serial_no"] != sn and andere["serial_no"] == systemnummer(t.app, andere["id"])
    assert artikel_lesen(t.w, t.neu1)["systemnummer"] == sn
    # Nie doppelt: Trägt (an der Schnittstelle vorbei) ein anderer Artikel desselben Produkts die Nummer, 409.
    x = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="AN-X1")["id"]
    sql(t.app, "UPDATE mat_item SET serial_no = ? WHERE id = ?", (systemnummer(t.app, x), t.neu1))
    r = aendern(t.w, x, systemnummer=True)
    assert r.status_code == 409 and "gibt es bei diesem Produkt schon" in r.json["error"], r.get_json()
    assert item(t.app, x)["serial_no"] == "AN-X1"
    # Eine getippte STR-Nummer bleibt gesperrt, auch die eigene.
    r = aendern(t.w, x, serial_no=systemnummer(t.app, x))
    assert r.status_code == 400 and "STR-" in r.json["error"], r.get_json()
    print("Systemnummer bestanden.")


def systemnummer_trigger(t, tmp):
    """An der Schnittstelle vorbei: Nach der ersten Prüfung geht die Systemnummer nicht ohne bestätigten Antrag in den
    Artikel, auch nicht mit offenem; der bestätigte Antrag wirkt genau einmal, sein Inhalt bleibt fest."""
    # Herkunft: test_material_systemnummer.py::test_trigger.
    antrag_fest = "Ein Änderungsantrag lässt sich nur einmal entscheiden"
    sn = systemnummer(t.app, t.k1)
    # Ohne offene Transaktion (autocommit) – zwischendurch schreibt die Schnittstelle.
    conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"), isolation_level=None)

    def geht_nicht(befehl, args=(), text="seit seiner ersten Prüfung fest"):
        try:
            conn.execute(befehl, args)
        except sqlite3.IntegrityError as e:
            assert text in str(e), (befehl, e)
            return
        raise AssertionError(befehl)
    try:
        geht_nicht("UPDATE mat_item SET serial_no = ?, serial_generated = 1 WHERE id = ?", (sn, t.k1))
        aid = beantragen(t.w, t.k1, systemnummer=True).json["antrag"]["id"]
        geht_nicht("UPDATE mat_item SET serial_no = ?, serial_generated = 1 WHERE id = ?", (sn, t.k1))
        geht_nicht("UPDATE mat_item_change SET new_value = 'STR-999999' WHERE id = ?", (aid,), antrag_fest)
        assert bestaetigen(t.w, aid).status_code == 200
        # Einmal angewendet: zurück und wieder hin geht nicht.
        geht_nicht("UPDATE mat_item SET serial_no = 'AN-100', serial_generated = 0 WHERE id = ?", (t.k1,))
        geht_nicht("UPDATE mat_item_change SET new_value = 'AN-100' WHERE id = ?", (aid,), antrag_fest)
        geht_nicht("DELETE FROM mat_item_change WHERE id = ?", (aid,), antrag_fest)
    finally:
        conn.close()
    assert item(t.app, t.k1)["serial_no"] == sn
    print("Systemnummer-Trigger bestanden.")


# --- 5. Artikellänge ----------------------------------------------------------------------------------------------------

def test_artikel_laenge():
    """Anlegen und Bearbeiten mit „57,5“ oder „57.5“, Rundung auf eine Nachkommastelle, Grenzen 0,1 bis 9999,9, 409 ohne
    vorgesehene Länge (Kategorie), Journal „geaendert“ mit length_m, Steckbrief-Felder, Listen tragen die Länge; weg ist
    das Häkchen, bleibt die Länge – nur ein anderer Wert ist dann 409."""
    # Herkunft: test_material_laenge.py::test_artikel_laenge (Schritt 20, Wunsch vom 22.10.2026).
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        kp, w = k["katalog"], k["wart"]
        seile = ok(kp.post(f"{API}/kategorien", json={"name": "Seile", "parent_id": ids["psa"],
                                                       "default_material_kind": "textil", "default_interval_months": 12,
                                                       "items_have_length": True}), 201)["kategorie"]["id"]
        statik = ok(kp.post(f"{API}/kategorien", json={"name": "Statikseile", "parent_id": seile}), 201)["kategorie"]["id"]
        seil = ok(kp.post(f"{API}/produkte", json={"category_id": statik, "manufacturer": "Testwerk", "model": "Seil Gamma",
                                                    "article_no": "SG-1", "material_kind": "textil", "lifetime_years": 10}),
                  201)["produkt"]["id"]
        gid, _ = gliederung(k["adm"])
        lager = ordner(w, gid, "Lager Platzhalter")
        herst = f"{heute().year - 1}-03"
        a = neuer_artikel(w, seil, lager, manufactured_on=herst, serial_no="SL-1", length_m="57,5")
        assert a["length_m"] == 57.5 and a["laenge_text"] == "57,5 m" and a["laenge_moeglich"] is True, a
        b = neuer_artikel(w, seil, lager, manufactured_on=herst, serial_no="SL-2", length_m="57.56")
        assert b["length_m"] == 57.6, b
        c = neuer_artikel(w, seil, lager, manufactured_on=herst, serial_no="SL-3", length_m=30)
        assert c["length_m"] == 30.0 and c["laenge_text"] == "30,0 m"
        ohne = neuer_artikel(w, seil, lager, manufactured_on=herst, serial_no="SL-4")
        assert ohne["length_m"] is None and ohne["laenge_text"] == "" and ohne["laenge_moeglich"] is True
        for wert, text in (("0", "zwischen 0,1 und 9999,9"), ("0,04", "zwischen"), ("10000", "zwischen"), ("abc", "keine Zahl"),
                           (True, "keine Zahl"), ("-5", "zwischen")):
            r = w.post(ART, json={"product_id": seil, "folder_id": lager, "manufactured_on": herst,
                                  "serial_no": "SL-X", "length_m": wert})
            assert r.status_code == 400 and text in r.json["error"], (wert, r.get_json())
        # Ohne vorgesehene Länge (Karabiner): 409 mit Klartext – ohne Länge geht es.
        r = w.post(ART, json={"product_id": ids["hms"], "folder_id": lager, "serial_no": "HB-1", "length_m": "1,5"})
        assert r.status_code == 409 and "keine Länge vorgesehen" in r.json["error"], r.get_json()
        hms = neuer_artikel(w, ids["hms"], lager, serial_no="HB-1")
        assert hms["length_m"] is None and hms["laenge_moeglich"] is False
        assert w.put(f"{ART}/{hms['id']}", json={"length_m": "2"}).status_code == 409
        assert w.put(f"{ART}/{hms['id']}", json={"length_m": None}).status_code == 200
        # Bearbeiten: Komma oder Punkt, Journal „geaendert“ mit length_m; weggelassen bleibt; null leert.
        r = w.put(f"{ART}/{a['id']}", json={"stand": a["stand"], "length_m": "60.0"})
        assert r.status_code == 200 and r.json["artikel"]["length_m"] == 60.0, r.get_json()
        j = journal(app, a["id"], "geaendert")[-1]
        assert j["vorher"] == {"length_m": 57.5} and j["nachher"] == {"length_m": 60.0}, j
        assert w.put(f"{ART}/{a['id']}", json={"notes": "Platzhalter"}).json["artikel"]["length_m"] == 60.0
        assert w.put(f"{ART}/{a['id']}", json={"length_m": "60,0"}).status_code == 200
        assert len(journal(app, a["id"], "geaendert")) == 2                      # derselbe Wert: kein neuer Eintrag
        assert w.put(f"{ART}/{a['id']}", json={"length_m": None}).json["artikel"]["length_m"] is None
        assert w.put(f"{ART}/{a['id']}", json={"length_m": "57,5"}).json["artikel"]["length_m"] == 57.5
        assert artikel_lesen(w, a["id"])["journal"][0]["action"] == "geaendert"
        # Listen: die Ordneransicht trägt die Länge je Artikel.
        liste = {x["id"]: x for x in ordner_lesen(w, lager)["artikel"]}
        assert liste[a["id"]]["length_m"] == 57.5 and liste[a["id"]]["laenge_text"] == "57,5 m" and \
            liste[hms["id"]]["length_m"] is None
        # Häkchen weg: die Länge bleibt lesbar und unverändert speicherbar, ein anderer Wert ist 409, leeren geht.
        assert kp.put(f"{API}/kategorien/{seile}", json={"items_have_length": False}).status_code == 200
        x = artikel_lesen(w, a["id"])
        assert x["length_m"] == 57.5 and x["laenge_moeglich"] is False
        assert w.put(f"{ART}/{a['id']}", json={"notes": "bleibt"}).status_code == 200
        assert w.put(f"{ART}/{a['id']}", json={"length_m": "57,5"}).status_code == 200
        assert w.put(f"{ART}/{a['id']}", json={"length_m": "58"}).status_code == 409
        assert w.put(f"{ART}/{c['id']}", json={"length_m": None}).json["artikel"]["length_m"] is None
        assert w.put(f"{ART}/{c['id']}", json={"length_m": "30"}).status_code == 409
        # Datenbank: ein Wert außerhalb der Grenzen kommt nicht hinein (CHECK).
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            conn.execute("UPDATE mat_item SET length_m = 12000 WHERE id = ?", (a["id"],))
            raise AssertionError("CHECK fehlt")
        except sqlite3.IntegrityError:
            pass
        finally:
            conn.close()
    print("Artikel mit Länge bestanden.")


# --- 6. Seriennummern der Bestandteile (Teilnummern) --------------------------------------------------------------------

LISTE = [{"bezeichnung": "Platzhalter Bestandteil A", "anzahl": 2}, {"bezeichnung": "Platzhalter Tasche", "anzahl": 1}]
TASCHE = "Platzhalter Tasche vorhanden"


def teile_aufbau(tmp):
    """welt plus Produkt „Lieferumfang Alpha“ (Metall, Kategorie Karabiner – dort gilt das generische Formular) mit der
    Bestandteil-Liste LISTE; ein Lager in der Gliederung. t.pos: Kennung je Bezeichnung."""
    t = welt(tmp)
    t.mv = t.k["katalog"]
    t.produkt = ok(t.mv.post(f"{API}/produkte", json={
        "category_id": t.ids["karabiner"], "manufacturer": "Testwerk", "model": "Lieferumfang Alpha", "article_no": "LA-1",
        "material_kind": "metall_hardware", "interval_months": 12, "bestandteile": LISTE}), 201)["produkt"]
    t.pid = t.produkt["id"]
    t.lager = ordner(t.w, t.gid, "Lager")
    t.pos = {z["bezeichnung"]: z["id"] for z in t.produkt["bestandteile"]}
    return t


def teilnummern(t, **werte):
    """bestandteil_nummern aus {"A1": …, "A2": …, "T": …} (A: Bestandteil A, Stück 1/2; T: Tasche)."""
    a, tasche = t.pos["Platzhalter Bestandteil A"], t.pos["Platzhalter Tasche"]
    ziel = {"A1": (a, 1), "A2": (a, 2), "T": (tasche, 1)}
    return [{"bestandteil_id": ziel[k][0], "stueck": ziel[k][1], "seriennummer": v} for k, v in werte.items()]


def pruefung_von(c, iid):
    r = starten(c, iid)
    assert r.status_code in (200, 201), r.get_json()
    return r.json["pruefung"]


def zeile(pr, text):
    return next(x for x in pr["punkte"] if x["text"] == text)


def test_teilnummern():
    """Beim Anlegen und bis zur ersten Prüfung direkt (Materialwart; Prüfer 403), danach 409; in der Prüfung trägt der
    Prüfer sie ein (übernommen beim Festschreiben, Protokoll alt → neu, Journal); per Antrag; Suche; Meine PSA;
    Lebenslauf; Liste ändern behält die Nummern unveränderter Positionen."""
    # Herkunft: test_material_bestandteile.py::test_seriennummern (Schritt 25, Wunsch vom 25.10.2026).
    from app.material.services import antrag
    with tempfile.TemporaryDirectory() as tmp, mails(antrag):
        t = teile_aufbau(tmp)
        r = t.w.post(ART, json={"product_id": t.pid, "folder_id": t.lager, "serial_no": "BT-S-1",
                                "bestandteil_nummern": teilnummern(t, A1="TN-A1", T="")})
        a = ok(r, 201)["artikel"]
        assert [z["nummern"] for z in a["bestandteile"]] == [["TN-A1", ""], [""]]
        assert a["bestandteile_direkt"] is True and a["produkt"]["bestandteile"] == LISTE
        angelegt = journal(t.app, a["id"], "angelegt")[0]["nachher"]
        assert angelegt["bestandteil_nummern"] == [{"bestandteil": "Platzhalter Bestandteil A (Stück 1 von 2)",
                                                    "seriennummer": "TN-A1"}]
        # Fehler: fremde Position, Stück über der Anzahl, zu lang.
        for falsch, text in (([{"bestandteil_id": 999999, "stueck": 1, "seriennummer": "X"}], "nicht in der Bestandteil-Liste"),
                             ([{"bestandteil_id": t.pos["Platzhalter Tasche"], "stueck": 2, "seriennummer": "X"}], "Stück"),
                             (teilnummern(t, T="X" * 81), "zu lang")):
            r = t.w.put(f"{ART}/{a['id']}", json={"bestandteil_nummern": falsch})
            assert r.status_code == 400 and text in r.json["error"], r.get_json()
        # Bearbeiten vor der ersten Prüfung: Materialwart ja, Prüfer nein.
        assert t.p.put(f"{ART}/{a['id']}", json={"bestandteil_nummern": teilnummern(t, T="TN-T")}).status_code == 403
        a = ok(t.w.put(f"{ART}/{a['id']}", json={"bestandteil_nummern": teilnummern(t, A2="TN-A2", T="TN-T")}))["artikel"]
        assert [z["nummern"] for z in a["bestandteile"]] == [["TN-A1", "TN-A2"], ["TN-T"]]
        assert journal(t.app, a["id"], "bestandteil_nummern")[-1]["nachher"]["bestandteil_nummern"][-1] == \
            {"bestandteil": "Platzhalter Tasche", "seriennummer": "TN-T"}
        # Suche über die Nummer eines Bestandteils.
        treffer = ok(t.w.get(f"{API}/suche?q=TN-A2"))
        assert [x["id"] for x in treffer["treffer"]] == [a["id"]] and treffer["exakt_lokal"] is True, treffer
        assert [x["id"] for x in ok(t.w.get(f"{API}/suche?q=n-a"))["treffer"]] == [a["id"]]
        # Prüfung: der Prüfer trägt eine neue Nummer ein und entfernt eine.
        pr = pruefung_von(t.p, a["id"])
        za = zeile(pr, "Platzhalter Bestandteil A (2×) vorhanden")
        assert [(n["alt"], n["neu"], n["wert"]) for n in za["nummern"]] == [("TN-A1", None, "TN-A1"),
                                                                            ("TN-A2", None, "TN-A2")]
        url = f"{API}/pruefungen/{pr['id']}/punkte/{za['id']}"
        assert t.p.put(url, json={"seriennummern": ["nur eins"]}).status_code == 400
        x = ok(t.p.put(url, json={"seriennummern": ["TN-A1", "TN-A2-NEU"]}))["punkt"]
        assert [n["neu"] for n in x["nummern"]] == [None, "TN-A2-NEU"]
        zt = zeile(pr, TASCHE)
        ok(t.p.put(f"{API}/pruefungen/{pr['id']}/punkte/{zt['id']}", json={"seriennummern": [""]}))
        # Fremde Prüfzeile ohne Bestandteil nimmt keine Nummern.
        frei = next(x for x in pr["punkte"] if not x["bestandteil"])
        assert t.p.put(f"{API}/pruefungen/{pr['id']}/punkte/{frei['id']}", json={"seriennummern": ["X"]}).status_code == 400
        ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
        a = artikel_lesen(t.w, a["id"])
        assert [z["nummern"] for z in a["bestandteile"]] == [["TN-A1", "TN-A2-NEU"], [""]]
        assert a["bestandteile_direkt"] is False
        j = journal(t.app, a["id"], "bestandteil_nummern")[-1]
        assert j["nachher"]["pruefung"] == pr["id"] and j["vorher"]["bestandteil_nummern"] == [
            {"bestandteil": "Platzhalter Bestandteil A (Stück 2 von 2)", "seriennummer": "TN-A2"},
            {"bestandteil": "Platzhalter Tasche", "seriennummer": "TN-T"}], j
        x = zeilen(t.app, "SELECT pdf_path FROM mat_inspection WHERE id = ?", (pr["id"],))[0]
        text = " ".join(" ".join(pdf_seiten(os.path.join(tmp, x["pdf_path"]))).split())
        # pdftotext zieht ein am Bindestrich umbrochenes „TN-A2“ zu „TNA2“ zusammen – deshalb ohne Bindestriche verglichen.
        flach = text.replace("-", "")
        assert "Stück 2: Seriennummer TNA2 → TNA2NEU" in flach and "Seriennummer TNT → –" in flach, text[:2500]
        assert "Stück 1: Seriennummer TNA1" in flach
        # Danach direkt nicht mehr – 409; per Antrag ja.
        r = t.w.put(f"{ART}/{a['id']}", json={"bestandteil_nummern": teilnummern(t, T="TN-T2")})
        assert r.status_code == 409 and "Seit der ersten Prüfung" in r.json["error"], r.get_json()
        kid = ok(beantragen(t.w, a["id"], bestandteil_nummern=teilnummern(t, A1="TN-A1-B", T="TN-T2")), 201)["antrag"]["id"]
        x = artikel_lesen(t.w, a["id"])["antraege"][0]
        assert [(y["feld_text"], y["alt_text"], y["neu_text"]) for y in x["aenderungen"]] == [
            ("Seriennummer Bestandteil „Platzhalter Bestandteil A (Stück 1 von 2)“", "TN-A1", "TN-A1-B"),
            ("Seriennummer Bestandteil „Platzhalter Tasche“", "(leer)", "TN-T2")], x
        ok(bestaetigen(t.w, kid))
        a = artikel_lesen(t.w, a["id"])
        assert [z["nummern"] for z in a["bestandteile"]] == [["TN-A1-B", "TN-A2-NEU"], ["TN-T2"]]
        assert all(r["applied_at"] for r in zeilen(t.app, "SELECT applied_at FROM mat_item_change WHERE item_id = ?",
                                                   (a["id"],)))
        assert journal(t.app, a["id"], "antrag_bestaetigt")[-1]["nachher"]["bestandteil_nummern"][1] == \
            {"bestandteil": "Platzhalter Tasche", "seriennummer": "TN-T2"}
        # Meine PSA und Lebenslauf.
        ok(t.w.put(f"{ART}/{a['id']}/zuordnung", json={"user_id": t.k["fuehrung_id"]}))
        psa = ok(t.f.get(f"{API}/meine-psa"))
        karte = next(k for k in psa["artikel"] if k["id"] == a["id"])
        assert [(b["bezeichnung"], b["anzahl"], b["nummern"]) for b in karte["bestandteile"]] == \
            [("Platzhalter Bestandteil A", 2, ["TN-A1-B", "TN-A2-NEU"]), ("Platzhalter Tasche", 1, ["TN-T2"])]
        with t.app.test_request_context():
            from flask import g

            from app import db
            from app.material.services import lebenslauf
            g.user = db.query("SELECT * FROM users WHERE id = ?", (t.k["wart_id"],), one=True)
            d = lebenslauf.daten(a["id"])
        assert d["bestandteile"] == [{"text": "2 × Platzhalter Bestandteil A",
                                      "nummern": "Stück 1: TN-A1-B, Stück 2: TN-A2-NEU"},
                                     {"text": "1 × Platzhalter Tasche", "nummern": "TN-T2"}], d["bestandteile"]
        # Liste ändern: Tasche fällt weg, Anzahl A sinkt auf 1 – Nummer von A1 bleibt, die anderen gehen ins Journal.
        ok(t.mv.put(f"{API}/produkte/{t.pid}/bestandteile",
                    json={"bestandteile": [{"bezeichnung": "Platzhalter Bestandteil A", "anzahl": 1},
                                           {"bezeichnung": "Neu", "anzahl": 1}]}))
        a = artikel_lesen(t.w, a["id"])
        assert [(z["bezeichnung"], z["nummern"]) for z in a["bestandteile"]] == [("Platzhalter Bestandteil A", ["TN-A1-B"]),
                                                                               ("Neu", [""])]
        j = journal(t.app, a["id"], "bestandteil_nummern")[-1]
        assert j["nachher"]["grund"] == "Bestandteil-Liste des Produkts geändert" and \
            {x["seriennummer"] for x in j["vorher"]["bestandteil_nummern"]} == {"TN-A2-NEU", "TN-T2"}, j
    print("Seriennummern der Bestandteile bestanden.")


def test_teilnummern_trigger_und_steuerzeichen():
    """Ein Aufbau für die Trigger (Schritt 25) und die Steuerzeichen (S1/V1) – beide lassen die Liste des Produkts stehen."""
    from app.material.services import antrag
    with tempfile.TemporaryDirectory() as tmp, mails(antrag) as post:
        t = teile_aufbau(tmp)
        teilnummern_trigger(t)
        teilnummern_steuerzeichen_und_mail(t, post)


def teilnummern_trigger(t):
    """Direkt in SQLite: Text-Position erlaubt, einzeln geführt nicht (Fassung von Schritt 26). Seriennummern
    nur an einer Position des Produkts des Artikels; nach der ersten Prüfung nur gedeckt (Antrag oder offene Prüfung),
    ein bestätigter Antrag wirkt einmal; mit der Position, nach einem Produktwechsel und beim Kürzen der Anzahl gehen
    sie; INSERT OR REPLACE über die Kennung nie."""
    # Herkunft: test_material_bestandteile.py::test_trigger_25.
    art = neuer_artikel(t.w, t.pid, t.lager, serial_no="BT-T-1")
    a = t.pos["Platzhalter Bestandteil A"]
    conn = roh(t.app)
    try:
        conn.execute("INSERT INTO mat_product_component (set_product_id, bezeichnung, anzahl) VALUES (?, 'Zusatz', 1)",
                     (t.ids["gurt"],))
        conn.rollback()
        abgewiesen(conn, "INSERT INTO mat_product_component (set_product_id, component_product_id, bezeichnung, anzahl, "
                         "einzeln) VALUES (?, ?, 'X', 1, 1)", (t.pid, t.ids["hms"]), "ist nur Text")
        abgewiesen(conn, "UPDATE mat_product_component SET einzeln = 1, component_product_id = ? WHERE id = ?",
                   (t.ids["hms"], a), "ist nur Text")
        ts = "2026-10-25T08:00:00+00:00"
        ein = "INSERT INTO mat_item_component_serial (item_id, component_id, stueck, serial_no, updated_at) VALUES (?,?,?,?,?)"
        abgewiesen(conn, ein, (art["id"], a, 3, "X", ts), "gehört zu einem Stück")          # Stück über der Anzahl
        andere = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="BT-T-2")
        abgewiesen(conn, ein, (andere["id"], a, 1, "X", ts), "gehört zu einem Stück")       # fremdes Produkt
        conn.execute(ein, (art["id"], a, 1, "VOR-1", ts))                                   # ungeprüft: direkt
        conn.execute(ein, (art["id"], a, 2, "VOR-2", ts))
        conn.commit()
    finally:
        conn.close()
    pr = pruefung_von(t.p, art["id"])
    ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
    conn = roh(t.app)
    try:
        abgewiesen(conn, "UPDATE mat_item_component_serial SET serial_no = 'NEU' WHERE item_id = ?", (art["id"],),
                   "seit der ersten Prüfung fest")
        abgewiesen(conn, "DELETE FROM mat_item_component_serial WHERE item_id = ?", (art["id"],),
                   "seit der ersten Prüfung fest")
        abgewiesen(conn, ein, (art["id"], t.pos["Platzhalter Tasche"], 1, "NEU-T", ts), "seit der ersten Prüfung fest")
        sid = conn.execute("SELECT id FROM mat_item_component_serial WHERE item_id = ? AND stueck = 1",
                           (art["id"],)).fetchone()[0]
        abgewiesen(conn, "INSERT OR REPLACE INTO mat_item_component_serial (id, item_id, component_id, stueck, serial_no, "
                         "updated_at) VALUES (?,?,?,?,?,?)", (sid, art["id"], a, 1, "VOR-1", ts))
        abgewiesen(conn, "UPDATE mat_item_component_serial SET stueck = 2 WHERE id = ?", (sid,))
        # Ein bestätigter Antrag deckt genau seine Änderung – einmal (abgewiesen rollt zurück: jeweils committen).
        kid = conn.execute("INSERT INTO mat_item_change (item_id, field, old_value, new_value, reason, created_by_name, "
                           "created_at, component_id, stueck, component_label) VALUES (?, 'component_serial', 'VOR-1', "
                           "'NACH-1', 'Platzhalter', 'wart', ?, ?, 1, 'A')", (art["id"], ts, a)).lastrowid
        conn.commit()
        abgewiesen(conn, "UPDATE mat_item_component_serial SET serial_no = 'NACH-1' WHERE id = ?", (sid,))
        conn.execute("UPDATE mat_item_change SET status = 'bestaetigt', resolved_by_name = 'wart', resolved_at = ? "
                     "WHERE id = ?", (ts, kid))
        conn.commit()
        abgewiesen(conn, "UPDATE mat_item_component_serial SET serial_no = 'ANDERS' WHERE id = ?", (sid,))
        conn.execute("UPDATE mat_item_component_serial SET serial_no = 'NACH-1' WHERE id = ?", (sid,))
        assert conn.execute("SELECT applied_at FROM mat_item_change WHERE id = ?", (kid,)).fetchone()[0]
        conn.commit()
        abgewiesen(conn, "UPDATE mat_item_component_serial SET serial_no = 'VOR-1' WHERE id = ?", (sid,))
        # Mit der Position geht die Nummer (ON DELETE CASCADE).
        conn.execute("DELETE FROM mat_product_component WHERE id = ?", (a,))
        assert not conn.execute("SELECT 1 FROM mat_item_component_serial WHERE item_id = ?", (art["id"],)).fetchone()
        conn.rollback()
        # Gekürzte Anzahl: das Stück darüber gilt nicht mehr und darf weg.
        conn.execute("UPDATE mat_product_component SET anzahl = 1 WHERE id = ?", (a,))
        conn.execute("DELETE FROM mat_item_component_serial WHERE item_id = ? AND stueck = 2", (art["id"],))
        abgewiesen(conn, "DELETE FROM mat_item_component_serial WHERE item_id = ? AND stueck = 1", (art["id"],),
                   "seit der ersten Prüfung fest")
        assert conn.execute("SELECT COUNT(*) FROM mat_item_component_serial WHERE item_id = ?",
                            (art["id"],)).fetchone()[0] == 2
    finally:
        conn.close()
    print("Teilnummern-Trigger bestanden.")


def teilnummern_steuerzeichen_und_mail(t, post):
    """S1 (Prüfung Sicherheit): Eine Eingabe nur aus Steuerzeichen ist leer – keine Nummer bzw. „Bitte eine Bezeichnung
    angeben“ statt 409 „anderswo geändert“; Antrag ohne Änderung 400; Prüfzeile und Abschließen laufen; die
    Katalogdatei nennt Produkt und Position. V1 (Prüfung Ablauf): Leerzeichen nach dem Doppelpunkt in der Antragsmail."""
    # Herkunft: test_material_bestandteile.py::test_steuerzeichen_und_mail (Prüfungen vom 25.10.2026, S1 und V1).
    from app.material.services import importer
    a = ok(t.w.post(ART, json={"product_id": t.pid, "folder_id": t.lager, "serial_no": "SZ-1",
                               "bestandteil_nummern": teilnummern(t, A1="\x01SN-1", T="\x01")}), 201)["artikel"]
    assert [z["nummern"] for z in artikel_lesen(t.w, a["id"])["bestandteile"]] == [["SN-1", ""], [""]]
    ok(t.w.put(f"{ART}/{a['id']}", json={"bestandteil_nummern": teilnummern(t, A2="\x00\x01")}))
    r = t.mv.put(f"{API}/produkte/{t.pid}/bestandteile", json={"bestandteile": [{"bezeichnung": "\x01"}]})
    assert r.status_code == 400 and "Position 1: Bitte eine Bezeichnung angeben" in r.json["error"], r.get_json()
    pr = pruefung_von(t.p, a["id"])
    ok(t.p.put(f"{API}/pruefungen/{pr['id']}/punkte/{zeile(pr, TASCHE)['id']}", json={"seriennummern": ["\x01"]}))
    ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
    r = beantragen(t.p, a["id"], bestandteil_nummern=teilnummern(t, T="\x01"))
    assert r.status_code == 400 and "mindestens ein Feld" in r.json["error"], r.get_json()
    del post[:]
    ok(beantragen(t.p, a["id"], bestandteil_nummern=teilnummern(t, T="MT-1")), 201)
    zeile_ = [x for x in post[0][2].splitlines() if "Bestandteil" in x]
    assert zeile_ == ["Seriennummer Bestandteil „Platzhalter Tasche“: (leer) → MT-1"], zeile_
    datei = {"format": "stroemis-material-katalog", "version": 2, "demo": False, "quelle": "Platzhalter",
             "kategorien": [{"name": "Platzhalter Kategorie", "materialart": "metall_hardware", "intervall_monate": 12}],
             "produkte": [{"kategorie": ["Platzhalter Kategorie"], "hersteller": "Platzhalterwerk",
                           "modell": "Lieferumfang Beta", "artikelnummer": "LB-1", "materialart": "metall_hardware",
                           "beschreibung": "", "bestandteile": [{"bezeichnung": "Gut"}, {"bezeichnung": "\x01"}]}]}
    with t.app.app_context():
        b = importer.importieren(datei, trocken=True, quelle="Test")
    assert any("Lieferumfang Beta" in f and "Position 2: Bitte eine Bezeichnung angeben" in f for f in b["fehler"]), b
    print("Steuerzeichen und Mail bestanden.")


# --- 7. Ordnerseite mit dem ganzen Zweig --------------------------------------------------------------------------------

def zweig_aufbau(tmp):
    """OG Nordstadt mit Zentrallager › Regal 3, Fahrzeug (ohne eigene Artikel) und Fahrzeug › Tasche; je ein Artikel direkt
    in der Gliederung und im Lager, drei im Regal (einer gesperrt → „Gesperrt“), einer in der Tasche ausgesondert (über
    „aussondern empfohlen“). Dazu die fremde Gliederung OG Südstadt."""
    t = welt(tmp, "OG Nordstadt")
    t.mv, t.ga, t.sys = t.k["katalog"], t.gid, t.system
    t.gb, _ = gliederung(t.adm, "OG Südstadt", standard=False)
    t.lager = ordner(t.w, t.ga, "Zentrallager")
    t.regal = ordner(t.w, t.lager, "Regal 3")
    t.fahrzeug = ordner(t.w, t.ga, "Fahrzeug", "fahrzeug")
    t.tasche = ordner(t.w, t.fahrzeug, "Tasche", "set")
    hms = t.ids["hms"]
    t.a_gl = neuer_artikel(t.w, hms, t.ga, serial_no="Z-GL")["id"]
    t.a_lager = neuer_artikel(t.w, hms, t.lager, serial_no="Z-LA")["id"]
    t.a_regal = [neuer_artikel(t.w, hms, t.regal, serial_no=f"Z-RE-{n}")["id"] for n in range(3)]
    t.a_gurt = neuer_artikel(t.w, t.ids["gurt"], t.regal, serial_no="Z-GU", manufactured_on="2025-01")["id"]
    t.a_aus = neuer_artikel(t.w, hms, t.tasche, serial_no="Z-AUS")["id"]
    for iid in (t.a_regal[2], t.a_aus):                                      # gesperrt mit Empfehlung
        pruefung_festschreiben(t.p, iid, ergebnis="aussondern_empfohlen", grund="Platzhalter")
    ok(t.w.post(f"{ART}/{t.a_aus}/aussondern", json={"grund": "irreparabel"}))
    t.b1 = neuer_artikel(t.adm, hms, t.gb, serial_no="Z-SUED")["id"]
    return t


def gruppen(o):
    return [(g["id"], g["pfad"], g["gesamt"]) for g in o["gruppen"]]


def ids_je_gruppe(o):
    out = {}
    for a in o["artikel"]:
        out.setdefault(a["folder_id"], []).append(a["id"])
    return out


def test_zweig():
    """Ein Aufbau für Gruppen und Filter, Rechte und Nachladen (in dieser Reihenfolge – das Nachladen legt Artikel an)."""
    with tempfile.TemporaryDirectory() as tmp:
        t = zweig_aufbau(tmp)
        zweig_gruppen_und_filter(t)
        zweig_rechte(t)
        zweig_nachladen_und_sortierung(t)


def zweig_gruppen_und_filter(t):
    # Herkunft: test_material_bestand_zweig.py::test_zweig_gruppen_und_filter (Wunsch vom 05.11.2026).
    o = ordner_lesen(t.w, t.ga)
    # Baumreihenfolge: die Gliederung selbst, Lager, Regal, (Fahrzeug und Tasche ohne Treffer fehlen), Gesperrt.
    assert gruppen(o) == [(t.ga, [], 1), (t.lager, ["Zentrallager"], 1), (t.regal, ["Zentrallager", "Regal 3"], 3),
                          (t.sys["gesperrt"], ["Gesperrt"], 1)], gruppen(o)
    assert [g["system_kind"] for g in o["gruppen"]] == [None, None, None, "gesperrt"]
    assert ids_je_gruppe(o) == {t.ga: [t.a_gl], t.lager: [t.a_lager], t.regal: sorted([t.a_regal[0], t.a_regal[1], t.a_gurt]),
                                t.sys["gesperrt"]: [t.a_regal[2]]}, ids_je_gruppe(o)
    # Die Artikel kommen gruppenweise hintereinander, in Gruppenreihenfolge.
    folge = [a["folder_id"] for a in o["artikel"]]
    assert folge == sorted(folge, key=[g["id"] for g in o["gruppen"]].index)
    assert o["artikel_gesamt"] == 6 and o["pro_gruppe"] == 50
    # Abschnitt „Unterordner“ bleibt: nur die direkten (nach Position und Name, Systemordner zuletzt).
    assert [u["id"] for u in o["unterordner"]] == [t.fahrzeug, t.lager, t.sys["gesperrt"], t.sys["ausgesondert"]]
    # Zahlen im ganzen Zweig – auch die ausgesonderten (für den Filter „ausgesondert“), dazu die Empfehlung.
    z = o["zahlen"]
    assert (z["neu"], z["gesperrt"], z["ausgesondert"], o["empfohlen"]) == (5, 1, 1, 1), (z, o["empfohlen"])
    assert {k["name"]: k["n"] for k in o["kategorien"]} == {"Karabiner": 5, "Gurte": 1}, o["kategorien"]
    # „Direkt“ zählt wie im Baum nur, was direkt hier liegt.
    assert sum(o["direkt"].values()) == 1
    # Ausgesondert nur mit dem Filter – dann als eigene Gruppe; auf der Seite von „Ausgesondert“ ohne Filter.
    o = ordner_lesen(t.w, t.ga, status="ausgesondert")
    assert gruppen(o) == [(t.sys["ausgesondert"], ["Ausgesondert"], 1)] and [a["id"] for a in o["artikel"]] == [t.a_aus]
    assert {k["name"]: k["n"] for k in o["kategorien"]} == {"Karabiner": 1}
    o = ordner_lesen(t.w, t.sys["ausgesondert"])
    assert gruppen(o) == [(t.sys["ausgesondert"], [], 1)] and o["artikel_gesamt"] == 1
    # Ein Ordner ohne Unterordner sieht aus wie bisher: eine Gruppe ohne Pfad.
    o = ordner_lesen(t.w, t.regal)
    assert gruppen(o) == [(t.regal, [], 3)] and o["unterordner"] == []
    # Statusfilter im Zweig: gesperrt → nur die Gruppe „Gesperrt“; Aussonderung empfohlen ebenso.
    assert gruppen(ordner_lesen(t.w, t.ga, status="gesperrt")) == [(t.sys["gesperrt"], ["Gesperrt"], 1)]
    o = ordner_lesen(t.w, t.ga, status="aussonderung_empfohlen")
    assert [a["id"] for a in o["artikel"]] == [t.a_regal[2]]
    # Kategorie im Zweig: Gurte → nur das Regal; die Statuszahlen zählen mit der Kategorie, die Kategorien ohne sie.
    o = ordner_lesen(t.w, t.ga, kategorie=t.ids["gurte"])
    assert gruppen(o) == [(t.regal, ["Zentrallager", "Regal 3"], 1)]
    assert sum(o["zahlen"].values()) == 1 and len(o["kategorien"]) == 2
    o = ordner_lesen(t.w, t.ga, kategorie=999999)
    assert o["gruppen"] == [] and o["artikel"] == [] and o["artikel_gesamt"] == 0
    # Zugeordnet an: über den ganzen Zweig; die Zahlen zählen ohne den Personenfilter.
    ok(t.w.post(f"{ART}/zuordnen", json={"ids": [t.a_regal[0], t.a_gl], "user_id": t.k["fuehrung_id"]}))
    o = ordner_lesen(t.w, t.ga, zugeordnet=t.k["fuehrung_id"])
    assert gruppen(o) == [(t.ga, [], 1), (t.regal, ["Zentrallager", "Regal 3"], 1)]
    assert sum(o["zahlen"].values()) == 7
    # Unbekannter Status und Sortierspalte: 400 wie bisher.
    assert t.w.get(f"{API}/ordner/{t.ga}?status=quatsch").status_code == 400
    assert t.w.get(f"{API}/ordner/{t.ga}?sort=quatsch").status_code == 400
    print("Zweig mit Gruppen, Filter und Zahlen bestanden.")


def zweig_nachladen_und_sortierung(t):
    # Herkunft: test_material_bestand_zweig.py::test_nachladen_und_sortierung.
    weitere = [neuer_artikel(t.w, t.ids["hms"], t.regal, serial_no=f"Z-MEHR-{n:02d}")["id"] for n in range(6)]
    alle_regal = sorted([t.a_regal[0], t.a_regal[1], t.a_gurt] + weitere)
    o = ordner_lesen(t.w, t.ga, pro_gruppe=4)
    assert gruppen(o)[2] == (t.regal, ["Zentrallager", "Regal 3"], 9) and o["pro_gruppe"] == 4
    geholt = ids_je_gruppe(o)[t.regal]
    assert len(geholt) == 4
    # Nachladen ab 4 und ab 8 mit derselben Größe: zusammen alle, in der Reihenfolge der Inventarnummer.
    for ab in (4, 8):
        r = t.w.get(f"{API}/ordner/{t.ga}/gruppe/{t.regal}?ab={ab}&pro_gruppe=4")
        assert r.status_code == 200 and r.json["gesamt"] == 9 and r.json["ab"] == ab, r.get_json()
        geholt += [a["id"] for a in r.json["artikel"]]
    assert geholt == alle_regal, geholt
    # Sortierung innerhalb jeder Gruppe: Seriennummer absteigend – die Gruppen bleiben in Baumreihenfolge.
    o = ordner_lesen(t.w, t.ga, sort="serie", richtung="ab", pro_gruppe=4)
    assert [g["id"] for g in o["gruppen"]] == [t.ga, t.lager, t.regal, t.sys["gesperrt"]]
    regal = [a["serial_no"] for a in o["artikel"] if a["folder_id"] == t.regal]
    alle_serien = sorted([f"Z-RE-{n}" for n in range(2)] + ["Z-GU"] + [f"Z-MEHR-{n:02d}" for n in range(6)], reverse=True)
    assert regal == alle_serien[:4], regal
    r = t.w.get(f"{API}/ordner/{t.ga}/gruppe/{t.regal}?ab=4&pro_gruppe=4&sort=serie&richtung=ab")
    assert [a["serial_no"] for a in r.json["artikel"]] == alle_serien[4:8]
    # Nachladen mit Filtern: Kategorie Gurte im Regal → nur der Gurt.
    r = t.w.get(f"{API}/ordner/{t.ga}/gruppe/{t.regal}?kategorie={t.ids['gurte']}")
    assert [a["id"] for a in r.json["artikel"]] == [t.a_gurt] and r.json["gesamt"] == 1
    # Ausgesondert nachladen nur mit dem Filter.
    r = t.w.get(f"{API}/ordner/{t.ga}/gruppe/{t.sys['ausgesondert']}")
    assert r.status_code == 200 and r.json["artikel"] == []
    r = t.w.get(f"{API}/ordner/{t.ga}/gruppe/{t.sys['ausgesondert']}?status=ausgesondert")
    assert [a["id"] for a in r.json["artikel"]] == [t.a_aus]
    # Eine Gruppe außerhalb des Zweigs: 404 (Geschwister, Oberordner, fremde Gliederung, Unbekanntes).
    for fid, gid in ((t.lager, t.fahrzeug), (t.regal, t.lager), (t.ga, t.gb), (t.ga, 999999)):
        assert t.w.get(f"{API}/ordner/{fid}/gruppe/{gid}").status_code == 404, (fid, gid)
    # Grenzen: pro_gruppe wird auf 1 … 500 begrenzt, ab nie negativ.
    assert ordner_lesen(t.w, t.ga, pro_gruppe=-5)["pro_gruppe"] == 1
    assert ordner_lesen(t.w, t.ga, pro_gruppe=10 ** 6)["pro_gruppe"] == 500
    r = t.w.get(f"{API}/ordner/{t.ga}/gruppe/{t.regal}?ab=-3")
    assert r.status_code == 200 and r.json["ab"] == 0
    print("Nachladen und Sortierung je Gruppe bestanden.")


def zweig_rechte(t):
    # Herkunft: test_material_bestand_zweig.py::test_rechte.
    # Ein Konto mit Lesefreigabe nur am Zentrallager.
    c, uid = neues_konto(t.app, "lager-leser@example.org")
    freigeben(t.adm, t.lager, uid, "lesen")
    assert c.get(f"{API}/ordner/{t.ga}").status_code == 404
    assert c.get(f"{API}/ordner/{t.ga}/gruppe/{t.lager}").status_code == 404
    o = ordner_lesen(c, t.lager)
    assert gruppen(o) == [(t.lager, [], 1), (t.regal, ["Regal 3"], 3)], gruppen(o)
    assert sum(o["zahlen"].values()) == 4 and o["artikel_gesamt"] == 4
    # Der gesperrte Artikel aus dem Regal liegt in „Gesperrt“ der Gliederung – dort (teilweise sichtbar) sieht das
    # Konto ihn, im Zweig des Lagers nicht; eine fremde Gruppe holt es nicht nach.
    assert c.get(f"{API}/ordner/{t.lager}/gruppe/{t.sys['gesperrt']}").status_code == 404
    o = ordner_lesen(c, t.sys["gesperrt"])
    assert o.get("teilweise") and [a["id"] for a in o["artikel"]] == [t.a_regal[2]]
    # Fremde Gliederung: 404, auch über die Gruppe; die Material-Verwaltung sieht beide.
    assert t.w.get(f"{API}/ordner/{t.gb}").status_code == 404
    assert t.w.get(f"{API}/ordner/{t.gb}/gruppe/{t.gb}").status_code == 404
    assert [a["id"] for a in ordner_lesen(t.mv, t.gb)["artikel"]] == [t.b1]
    assert ordner_lesen(t.mv, t.ga)["artikel_gesamt"] == 6
    # Ohne Grundrecht kein Personenfilter: Prüfer (lesen + prüfen) sehen die Liste, der Filter gilt nur mit Grundrecht.
    assert ordner_lesen(t.p, t.ga)["artikel_gesamt"] == 6
    print("Rechte im Zweig bestanden.")


def _zaehle_artikelabfragen(aufruf):
    """Wie oft db.query mit einer Abfrage auf mat_item läuft, während aufruf() die Ordnerseite holt."""
    from app import db
    zahl = [0]
    original = db.query

    def zaehlend(befehl, *a, **k):
        if "FROM mat_item" in befehl:
            zahl[0] += 1
        return original(befehl, *a, **k)
    db.query = zaehlend
    try:
        aufruf()
    finally:
        db.query = original
    return zahl[0]


def test_zweig_abfragen_und_leistung():
    """Liste und Gruppenzahlen kommen aus gleich vielen Abfragen auf mat_item, egal wie viele Gruppen (kein Abruf je
    Gruppe); Antwortzeit bei 1000 Artikeln in 20 Unterordnern (gemessen, ausgegeben)."""
    # Herkunft: test_material_bestand_zweig.py::test_abfragen_und_leistung.
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        hms = t.ids["hms"]
        # Zwei Gliederungen mit je 6 Artikeln: einmal in einem Unterordner, einmal in sechs.
        g1, _ = gliederung(t.adm, "OG Eins")
        g2, _ = gliederung(t.adm, "OG Zwei")
        u1 = ordner(t.w, g1, "Platzhalter A")
        for n in range(6):
            neuer_artikel(t.w, hms, u1, serial_no=f"Q1-{n}")
            neuer_artikel(t.w, hms, ordner(t.w, g2, f"Platzhalter {n}"), serial_no=f"Q2-{n}")
        eins = _zaehle_artikelabfragen(lambda: ordner_lesen(t.w, g1))
        zwei = _zaehle_artikelabfragen(lambda: ordner_lesen(t.w, g2))
        assert len(ordner_lesen(t.w, g2)["gruppen"]) == 6
        assert eins == zwei, (eins, zwei)
        # Leistung: 1000 Artikel in 20 Unterordnern (je 50 – jede Gruppe ganz geladen) direkt über den Dienst angelegt.
        g3, _ = gliederung(t.adm, "OG Leistung")
        regale = [ordner(t.w, g3, f"Platzhalter Regal {n:02d}") for n in range(20)]
        with t.app.test_request_context():
            from flask import g

            from app import db
            from app.material.services import bestand
            g.user = db.query("SELECT * FROM users WHERE email = 'wart@example.org'", one=True)
            g.mat_akteur = "Test"
            for n in range(1000):
                with db.transaction():
                    bestand.artikel_anlegen({"product_id": hms, "folder_id": regale[n % 20], "serial_no": f"L-{n:04d}"})
        zeiten = []
        for _ in range(3):
            los = time.perf_counter()
            o = ordner_lesen(t.w, g3)
            zeiten.append(time.perf_counter() - los)
        assert o["artikel_gesamt"] == 1000 and len(o["gruppen"]) == 20 and len(o["artikel"]) == 1000
        los = time.perf_counter()
        r = t.w.get(f"{API}/ordner/{g3}/gruppe/{regale[3]}?ab=25")
        nachladen = time.perf_counter() - los
        assert r.status_code == 200 and len(r.json["artikel"]) == 25
        print(f"Ordnerseite mit 1000 Artikeln in 20 Gruppen: {min(zeiten):.2f} s (bester von 3), Nachladen 25: "
              f"{nachladen:.2f} s")
        assert min(zeiten) < 10, zeiten
    print("Abfragen und Leistung bestanden.")


def _ordner_q(c, fid, **q):
    return c.get(f"{API}/ordner/{fid}?{urlencode(q)}")


def test_zweig_kategorie():
    """lager_a: Gurt S (Gurt Alpha in „Gurte“), F und art_a (HMS Beta in „Karabiner“), dazu ein Artikel in einer
    zweiten Kategorie „Karabiner“ unter „Wasserrettung“ (gleicher Name, anderer Pfad): Kategorie je Artikel, Filter,
    Zahlen mit den übrigen Filtern, Sortierung, Rechte."""
    # Herkunft: test_material_wuensche_2510.py::test_bestand_kategorie (Wunsch W3 vom 25.10.2026).
    from app.material.services import meldung
    with tempfile.TemporaryDirectory() as tmp, mails(meldung):
        t = zwei_gliederungen(tmp)
        w, mv = t.wart_a, t.k["katalog"]
        s = neuer_artikel(w, t.ids["gurt"], t.lager_a, serial_no="KAT-S-1", manufactured_on="2024-01")
        f = neuer_artikel(w, t.ids["hms"], t.lager_a, serial_no="KAT-F-1")
        wr = ok(mv.post(f"{API}/kategorien", json={"name": "Wasserrettung"}), 201)["kategorie"]["id"]
        kar2 = ok(mv.post(f"{API}/kategorien", json={"name": "Karabiner", "parent_id": wr,
                                                      "default_material_kind": "metall_hardware"}), 201)["kategorie"]["id"]
        p2 = ok(mv.post(f"{API}/produkte", json={"category_id": kar2, "manufacturer": "Testwerk", "model": "Schnapper Zeta",
                                                  "article_no": "SZ-1", "material_kind": "metall_hardware",
                                                  "interval_months": 12}), 201)["produkt"]["id"]
        z = neuer_artikel(w, p2, t.lager_a, serial_no="KAT-Z-1")
        d = ok(_ordner_q(w, t.lager_a))["ordner"]
        assert len(d["artikel"]) == 4 and all(a["kategorie"] for a in d["artikel"])
        kats = {(k["id"], k["name"], k["pfad"], k["n"]) for k in d["kategorien"]}
        assert kats == {(t.ids["gurte"], "Gurte", "PSA gegen Absturz / Gurte", 1),
                        (t.ids["karabiner"], "Karabiner", "PSA gegen Absturz / Karabiner", 2),
                        (kar2, "Karabiner", "Wasserrettung / Karabiner", 1)}, kats
        assert [k["name"] for k in d["kategorien"]] == ["Gurte", "Karabiner", "Karabiner"]
        # Filter nach der Kategorie des Produkts.
        d = ok(_ordner_q(w, t.lager_a, kategorie=t.ids["gurte"]))["ordner"]
        assert [a["id"] for a in d["artikel"]] == [s["id"]] and d["artikel_gesamt"] == 1
        d = ok(_ordner_q(w, t.lager_a, kategorie=t.ids["karabiner"]))["ordner"]
        assert {a["id"] for a in d["artikel"]} == {f["id"], t.art_a["id"]}
        # Zahlen je Gruppe mit den übrigen Filtern: Status mit Kategorie, Kategorien mit Status (im ganzen Zweig).
        assert sum(d["zahlen"].values()) == 2, d["zahlen"]
        assert {k["id"]: k["n"] for k in d["kategorien"]}[t.ids["gurte"]] == 1      # Kategorien ohne Kategoriefilter
        status = ok(_ordner_q(w, t.lager_a))["ordner"]["artikel"]
        s_status = next(a["status"] for a in status if a["id"] == s["id"])
        d = ok(_ordner_q(w, t.lager_a, status=s_status, kategorie=t.ids["gurte"]))["ordner"]
        assert [a["id"] for a in d["artikel"]] == [s["id"]]
        nach_status = {k["id"]: k["n"] for k in ok(_ordner_q(w, t.lager_a, status="gesperrt"))["ordner"]["kategorien"]}
        assert sum(nach_status.values()) == sum(1 for a in status if a["status"] == "gesperrt")
        # Mit Person kombiniert: niemandem zugeordnet → leer.
        d = ok(_ordner_q(w, t.lager_a, kategorie=t.ids["karabiner"], zugeordnet=t.k["wart_id"]))["ordner"]
        assert d["artikel"] == [] and d["artikel_gesamt"] == 0
        # Unbekannte Kennung: leere Liste; keine Zahl: 400.
        d = ok(_ordner_q(w, t.lager_a, kategorie=999999))["ordner"]
        assert d["artikel"] == [] and d["artikel_gesamt"] == 0
        assert _ordner_q(w, t.lager_a, kategorie="abc").status_code == 400
        # Sortierung nach Kategorie auf und ab.
        auf = [a["kategorie"]["name"] for a in ok(_ordner_q(w, t.lager_a, sort="kategorie"))["ordner"]["artikel"]]
        ab = [a["kategorie"]["name"] for a in ok(_ordner_q(w, t.lager_a, sort="kategorie", richtung="ab"))["ordner"]["artikel"]]
        assert auf == ["Gurte", "Karabiner", "Karabiner", "Karabiner"] and ab == auf[::-1], (auf, ab)
        # Rechte: Leser sieht Kategorie und Filter, fremde Gliederung 404.
        d = ok(_ordner_q(t.k["fuehrung"], t.lager_a, kategorie=kar2))["ordner"]
        assert [a["id"] for a in d["artikel"]] == [z["id"]]
        assert _ordner_q(t.wart_b, t.lager_a, kategorie=t.ids["gurte"]).status_code == 404
        # Fällige: Kategorie sortierbar, schadet nicht.
        assert w.get(f"{API}/faellig?sort=kategorie").status_code == 200
    print("Kategorie im Bestand bestanden.")


# --- 8. Suche (Nummern- und Produktsuche) ----------------------------------------------------------------------------------

def test_suche():
    # Herkunft: test_material.py::test_suche (Lieferung 1, Abschnitt 6), ::test_review_befunde Befunde 8, 9 und 15 (Review
    # vom 16.10.2026) und test_material_beschreibung.py::test_suche_ueber_beschreibung.
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w = k["wart"]
        gid, _ = gliederung(w)
        art = {sn: neuer_artikel(w, ids["hms"], gid, serial_no=sn) for sn in ("AX-55501", "AX-55502", "QQ-777")}
        neuer_artikel(w, ids["gurt"], gid, manufactured_on="2024-01")

        def treffer(c, q):
            r = c.get(f"{API}/suche", query_string={"q": q})
            assert r.status_code == 200, r.get_json()
            return sorted(t["serial_no"] for t in r.json["treffer"]), r.json["eindeutig"]

        for c in (w, k["fuehrung"]):
            assert treffer(c, "555")[0] == ["AX-55501", "AX-55502"]          # Teil der Seriennummer
            assert treffer(c, "55502") == (["AX-55502"], art["AX-55502"]["id"])   # eindeutig → Kennung
            assert treffer(c, "qq")[0] == ["QQ-777"]                         # kurz: ohne Index, mit LIKE
            assert treffer(c, "M-000004")[0] == ["STR-000004"]               # Inventarnummer
            assert treffer(c, "m-4")[0] == ["STR-000004"]                    # … auch in Kurzform
            assert treffer(c, "000")[1] is None                              # Teil vieler Inventarnummern
            assert len(treffer(c, "HB-7")[0]) == 3                           # Herstellernummer (Artikelnummer)
            assert treffer(c, "B-7")[0] == ["AX-55501", "AX-55502", "QQ-777"]
        # Ein eindeutiger Treffer öffnet den Artikel direkt – mit der Anfrage für das Angebot der globalen Suche
        # (Phase 2); sonst die Trefferliste.
        r = w.get("/materialablage/suche?q=QQ-777")
        assert r.status_code == 302 and r.headers["Location"].endswith(
            f"/materialablage/artikel/{art['QQ-777']['id']}?q=QQ-777"), r.headers.get("Location")
        assert w.get("/materialablage/suche?q=AX").status_code == 200
        assert k["nutzer"].get(f"{API}/suche?q=AX").status_code == 403
        # Befund 8: genau ein Treffer, aber Seite 2 – leere Liste statt 500.
        r = w.get(f"{API}/suche", query_string={"q": art["QQ-777"]["inventory_no"], "seite": 2})
        assert r.status_code == 200 and r.json["treffer"] == [] and r.json["eindeutig"] is None, r.get_json()
        # Befund 9: Steuerzeichen im Suchbegriff – kein 500.
        for url in (f"{API}/suche?q=abc%00def", f"{API}/suche?q=ab%00", f"{API}/produkte?q=abc%00def",
                    "/materialablage/suche?q=abc%00def"):
            assert w.get(url).status_code in (200, 400), url
        # Befund 15: eine negative Seitengröße wird geklemmt, nicht „alles“.
        assert len(w.get(f"{API}/faellig?status=einsatzbereit,ueberfaellig,bald_faellig&pro_seite=-1").json["artikel"]) <= 1
        assert w.get(f"{API}/ordner/{gid}?pro_seite=-5").status_code == 200
        # Die Produktsuche (Katalog, Artikel anlegen, Meldung zuordnen) findet auch über die Beschreibung – ganze und halbe
        # Wörter, kurze (LIKE) wie lange (Trigrammindex), gemischt mit dem Modell; mit und ohne Volltextindex.
        kp = k["katalog"]
        r = kp.post(f"{API}/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk", "model": "D Classic",
                                             "article_no": "DC-1", "material_kind": "metall_hardware", "interval_months": 12,
                                             "description": "Screwlock"})
        assert r.status_code == 201, r.get_json()
        dc = r.json["produkt"]["id"]

        def produkte(c, q):
            r = c.get(f"{API}/produkte", query_string={"q": q})
            assert r.status_code == 200, r.get_json()
            return [p["id"] for p in r.json["produkte"]]

        volltext = zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'volltext'")
        for stufe in (["1", "0"] if volltext and volltext[0]["wert"] == "1" else ["0"]):
            sql(app, "UPDATE mat_meta SET wert = ? WHERE schluessel = 'volltext'", (stufe,))
            for q in ("Screwlock", "screwl", "Classic Screwlock", "Testwerk crew", "D Screwlock DC-1"):
                assert produkte(kp, q) == [dc], (stufe, q, produkte(kp, q))
            assert dc in produkte(kp, "sc"), stufe
            assert produkte(kp, "Twistlock") == [] and produkte(kp, "Classic Twistlock") == [], stufe
            assert produkte(w, "Screwlock") == [dc], stufe                  # Artikel anlegen nutzt dieselbe Suche
        # Ohne Volltextindex (altes SQLite, hier steht er jetzt auf 0) findet die Nummernsuche dasselbe über LIKE.
        assert treffer(w, "555")[0] == ["AX-55501", "AX-55502"]
        assert treffer(w, "HB-7")[0] == ["AX-55501", "AX-55502", "QQ-777"]
        assert w.get(f"{API}/produkte?q=Alpha").json["gesamt"] == 1
    print("Suche bestanden.")


# --- 9. Globale Seriennummernsuche und QR-Steckbrief -------------------------------------------------------------------------

SUCHE = f"{API}/globalsuche"
QR = f"{API}/globalsuche/qr"
PROTOKOLL = f"{API}/globalsuche/protokoll"
GEHEIM = ("Bemerkung geheim Test", "Sperrgrund geheim Test", "Spind Erika Test", "Fach Oben Test")


def steckbrief_holen(c, token, **mehr):
    return c.post(QR, json=dict({"token": token, "bestaetigt": True}, **mehr), headers=H)


def token_von(a):
    return a["qr_adresse"].rsplit("/", 1)[1]


def protokoll_leeren(app):
    """Jeder Abschnitt eines geteilten Aufbaus beginnt mit leerem Suchprotokoll (wie früher mit eigenem Aufbau)."""
    sql(app, "DELETE FROM mat_global_search")


def bremszeilen(app):
    """Zeilen der früheren Bremse in login_attempts (Bereich „mat-global:<Konto>“) – seit dem 18.10.2026 entsteht keine
    mehr."""
    return zeilen(app, "SELECT COUNT(*) AS n FROM login_attempts WHERE scope LIKE 'mat-global:%'")[0]["n"]


def alte_zeile(app, tage, anfrage="TEST-ALT-0001"):
    zeit = (datetime.now(timezone.utc) - timedelta(days=tage)).replace(microsecond=0).isoformat()
    sql(app, "INSERT INTO mat_global_search (user_id, user_name, art, anfrage, treffer, item_ids, created_at) "
             "VALUES (NULL, 'Testkonto alt', 'suche', ?, 0, '[]', ?)", (anfrage, zeit))


def seiten_daten(r):
    """DATEN einer Modulseite (data-daten im HTML)."""
    html = r.get_data(as_text=True)
    return json.loads(re.search(r'data-daten="([^"]*)"', html).group(1).replace("&#34;", '"').replace("&quot;", '"'))


def steckbrief_aufbau(tmp):
    """Zwei Gliederungen (zwei_gliederungen) und in B Artikel in allen Lagen, die der Steckbrief kennen muss: im
    Fahrzeug, unter einem persönlichen Ordner, gesperrt und verloren (mit Herkunft), ausgesondert ohne Herkunft und
    direkt in einer verschachtelten Gliederung. Das Produkt „HMS Beta“ hat ein Bild, der Gurt keins. Jeder Artikel in B
    trägt eine Bemerkung, die nie hinausgehen darf."""
    t = zwei_gliederungen(tmp)
    w = t.wart_b
    r = t.k["katalog"].post(f"{API}/produkte/{t.ids['hms']}/bild", data={"file": (jpeg(), "hms.jpg")}, headers=H,
                            content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    t.fahrzeug_b = ordner(w, t.lager_b, "Fahrzeug NS", "fahrzeug")
    t.spind_b = ordner(w, t.fahrzeug_b, "Spind Erika Test", "persoenlich")
    t.fach_b = ordner(w, t.spind_b, "Fach Oben Test", "sonstiges")
    t.teil_b = ordner(w, t.b, "Ortsgruppe Teil Test", "gliederung")
    t.gurt_b = neuer_artikel(w, t.ids["gurt"], t.fahrzeug_b, serial_no="TEST-G-0001", manufactured_on="2020-03")
    t.pers_b = neuer_artikel(w, t.ids["hms"], t.fach_b, serial_no="TEST-G-0002")
    t.gesp_b = neuer_artikel(w, t.ids["hms"], t.lager_b, serial_no="TEST-G-0003")
    t.aus_b = neuer_artikel(w, t.ids["hms"], t.lager_b, serial_no="TEST-G-0004")
    t.verl_b = neuer_artikel(w, t.ids["hms"], t.fahrzeug_b, serial_no="TEST-G-0005")
    t.teil_art_b = neuer_artikel(w, t.ids["hms"], t.teil_b, serial_no="TEST-G-0006")
    # Sperrzustände direkt in der Tabelle – so, wie Sperre, Verlustmeldung und eine Aussonderung aus Phase 1 sie
    # hinterlassen (Ausgesonderte aus Phase 1 haben keine Herkunft).
    sql(t.app, "UPDATE mat_item SET lock_state = 'gesperrt', lock_reason = ?, folder_id = ?, origin_folder_id = ? "
               "WHERE id = ?", (GEHEIM[1], t.sys_b["gesperrt"], t.lager_b, t.gesp_b["id"]))
    sql(t.app, "UPDATE mat_item SET lock_state = 'verloren', lock_reason = ?, folder_id = ?, origin_folder_id = ? "
               "WHERE id = ?", (GEHEIM[1], t.sys_b["gesperrt"], t.fahrzeug_b, t.verl_b["id"]))
    sql(t.app, "UPDATE mat_item SET lock_state = 'ausgesondert', lock_reason = ?, folder_id = ?, origin_folder_id = NULL "
               "WHERE id = ?", (GEHEIM[1], t.sys_b["ausgesondert"], t.aus_b["id"]))
    t.alle_b = [t.art_b, t.gurt_b, t.pers_b, t.gesp_b, t.aus_b, t.verl_b, t.teil_art_b]
    for x in t.alle_b:
        sql(t.app, "UPDATE mat_item SET notes = ? WHERE id = ?", (GEHEIM[0], x["id"]))
    return t


def nichts_geheimes(t, r, *weitere):
    """Die Antwort nennt weder Kennungen noch Links, Status, Prüfungen, Bemerkungen oder verdeckte Ordner."""
    text = r.get_data(as_text=True)
    for wort in GEHEIM + weitere + ('"id"', "/materialablage/artikel/", "/m/", "Prüferin Nachbarstadt", "1012-9001",
                                    "Testdurchgang", '"status', "einsatzbereit", "faellig", "next_due", "notes"):
        assert wort not in text, (wort, text)
    for x in getattr(t, "alle_b", [t.art_b]):
        assert token_von(x) not in text, text


def test_globalsuche_steckbrief():
    """Ein Aufbau mit Artikeln in allen Lagen für: QR-Steckbrief, Sperrwort, QR-Seite eines fremden Artikels und den
    Steckbrief der Suche (zuletzt – er vergibt am Ende eine Systemnummer)."""
    with tempfile.TemporaryDirectory() as tmp:
        t = steckbrief_aufbau(tmp)
        qr_steckbrief(t)
        sperrwort(t)
        qr_seite_fremd(t)
        steckbrief(t)


def qr_steckbrief(t):
    # Herkunft: test_material_globalsuche.py::test_qr_steckbrief – POST /globalsuche/qr erst nach Bestätigung (sonst 400,
    # ohne Protokoll); unbekanntes Token 404 wie „gibt es nicht“; ein fremder Artikel gibt denselben Steckbrief wie die
    # Suche (Zeile „qr“ mit der Inventarnummer); ein eigener führt zum Artikel – ohne Protokoll.
    from app.material.services import globalsuche
    protokoll_leeren(t.app)
    w, uid = t.wart_a, t.k["wart_id"]
    token_b = token_von(t.art_b)
    for d in ({"token": token_b}, {"token": token_b, "bestaetigt": "ja"}, {"token": token_b, "bestaetigt": False}, {}):
        r = w.post(QR, json=d, headers=H)
        assert r.status_code == 400 and r.json["error"] == globalsuche.BESTAETIGEN_QR, (d, r.get_json())
    assert such_protokoll(t.app) == []
    unbekannt = steckbrief_holen(w, "GibtEsNicht-0000")
    assert unbekannt.status_code == 404 and unbekannt.json == {"error": "Artikel nicht gefunden."}, unbekannt.get_json()
    for token in ("", None, 123, ["x"]):
        r = steckbrief_holen(w, token)
        assert (r.status_code, r.get_json()) == (404, unbekannt.get_json()), (token, r.get_json())
    r = steckbrief_holen(w, token_b)
    assert r.status_code == 200 and set(r.json) == {"treffer", "mehr", "hinweis"}, r.get_json()
    assert r.json["mehr"] is False and r.json["hinweis"] == globalsuche.HINWEIS and len(r.json["treffer"]) == 1
    x = r.json["treffer"][0]
    assert set(x) == globalsuche.FELDER and x == global_suchen(t.k["fuehrung"], "TEST-B-0001").json["treffer"][0], x
    nichts_geheimes(t, r)
    r = steckbrief_holen(w, token_von(t.pers_b))
    assert r.json["treffer"][0]["ordner"] == "Lager Nachbarstadt / Fahrzeug NS / persönlicher Ordner", r.json
    nichts_geheimes(t, r)
    r = steckbrief_holen(w, token_von(t.gesp_b))
    assert r.json["treffer"][0]["ordner"] == "Lager Nachbarstadt" and r.json["treffer"][0]["sperre"] == "gesperrt"
    nichts_geheimes(t, r, "Gesperrt")
    p = [z for z in such_protokoll(t.app) if z["user_id"] == uid]
    assert [(z["art"], z["anfrage"], z["treffer"], json.loads(z["item_ids"])) for z in p] == [
        ("qr", t.art_b["inventory_no"], 1, [t.art_b["id"]]), ("qr", t.pers_b["inventory_no"], 1, [t.pers_b["id"]]),
        ("qr", t.gesp_b["inventory_no"], 1, [t.gesp_b["id"]])], p
    # Eigener Artikel (auch gesperrt, über die Heimat): weiter zum Artikel, nichts protokolliert.
    vorher = len(such_protokoll(t.app))
    assert steckbrief_holen(w, token_von(t.art_a)).json == {"weiter": f"/materialablage/artikel/{t.art_a['id']}"}
    assert steckbrief_holen(t.wart_b, token_von(t.gesp_b)).json == {"weiter": f"/materialablage/artikel/{t.gesp_b['id']}"}
    assert len(such_protokoll(t.app)) == vorher
    # Ohne Anmeldung 401, ohne Modulzugang 403.
    assert t.app.test_client().post(QR, json={"token": token_b, "bestaetigt": True}, headers=H).status_code == 401
    assert steckbrief_holen(t.k["nutzer"], token_b).status_code == 403


def sperrwort(t):
    # Herkunft: test_material_globalsuche.py::test_sperrwort (Entscheidung 1 vom 18.10.2026) – der Steckbrief trägt immer
    # „sperre“: genau ein Wort („gesperrt“, „verloren gemeldet“, „ausgesondert“) oder null bei frei, ohne Grund und Datum;
    # in der Suche wie im QR-Steckbrief. Auch ein Sperrgrund, der einen Rückruf nennt, geht nicht hinaus. Die Texte der
    # Oberfläche dazu (Rückfrage, Angebot) prüft test_mat_bestand_browser.py::test_browser (Ablauf globalsuche).
    from app.material.services import globalsuche
    assert not hasattr(globalsuche, "STECKBRIEF_MIT_SPERRE")
    assert "sperre" in globalsuche.FELDER and len(globalsuche.FELDER) == 16
    assert set(globalsuche.SPERRE.values()) == {"gesperrt", "verloren gemeldet", "ausgesondert"}
    sql(t.app, "UPDATE mat_item SET lock_reason = 'Rückruf Testwerk geheim' WHERE id = ?", (t.verl_b["id"],))
    for q, sperre in (("TEST-G-0003", "gesperrt"), ("TEST-G-0005", "verloren gemeldet"),
                      ("TEST-G-0004", "ausgesondert"), ("TEST-B-0001", None), ("TEST-G-0001", None)):
        r = global_suchen(t.wart_a, q)
        x = r.json["treffer"][0]
        assert set(x) == globalsuche.FELDER and x["sperre"] == sperre, (q, x)
        text = r.get_data(as_text=True)
        for wort in (GEHEIM[1], "Rückruf", "lock_", "Gesperrt", "Ausgesondert"):
            assert wort not in text, (q, wort, text)
    for a, sperre in ((t.aus_b, "ausgesondert"), (t.verl_b, "verloren gemeldet"), (t.gesp_b, "gesperrt"),
                      (t.art_b, None)):
        r = steckbrief_holen(t.wart_a, token_von(a))
        x = r.json["treffer"][0]
        assert set(x) == globalsuche.FELDER and x["sperre"] == sperre, x
        assert "Rückruf" not in r.get_data(as_text=True) and GEHEIM[1] not in r.get_data(as_text=True)
    sql(t.app, "UPDATE mat_item SET lock_reason = ? WHERE id = ?", (GEHEIM[1], t.verl_b["id"]))


def qr_seite_fremd(t):
    # Herkunft: test_material_globalsuche.py::test_qr_seite_fremd (Paket A1R) – /m/<token> eines fremden Artikels: die
    # Seite „fremd“ ohne Artikeldaten im HTML, nur das Token für den Knopf; kein Protokoll beim Laden; der Steckbrief
    # erst nach Bestätigung. Ein eigener Artikel: Weiterleitung. Den Knopf drückt test_mat_bestand_browser.py.
    protokoll_leeren(t.app)
    w = t.wart_a
    token_b = token_von(t.art_b)
    r = w.get(f"/m/{token_b}")
    assert r.status_code == 200, r.status_code
    html = r.get_data(as_text=True)
    assert 'data-ansicht="fremd"' in html, html[-600:]
    assert seiten_daten(r) == {"token": token_b}
    for wort in (t.art_b["inventory_no"], "TEST-B-0001", "OG Nachbarstadt", "Lager Nachbarstadt", "HMS Beta",
                 "mat-banner") + GEHEIM:
        assert wort not in html, wort
    assert such_protokoll(t.app) == []
    assert steckbrief_holen(w, token_b).json["treffer"][0]["inventory_no"] == t.art_b["inventory_no"]
    assert [z["art"] for z in such_protokoll(t.app)] == ["qr"]
    r = w.get(f"/m/{token_von(t.art_a)}")
    assert r.status_code == 302 and r.headers["Location"].endswith(f"/materialablage/artikel/{t.art_a['id']}"), r.headers


def steckbrief(t):
    # Herkunft: test_material_globalsuche.py::test_steckbrief – ein fremder Treffer hat genau die Schlüssel aus FELDER:
    # keine Kennung, kein Link, kein Prüfstatus, keine Prüfdaten, den Sperrzustand nur als ein Wort. Die Zugehörigkeit
    # kommt aus der Heimat: Gesperrte und Verlorene unter ihrem Herkunftsordner, Ausgesonderte ohne Herkunft nur bei der
    # Gliederung, ein persönlicher Ordner nur als „persönlicher Ordner“, eine verschachtelte Gliederung mit eigenem
    # Namen. Suchen darf jeder mit Modulzugang, auch ohne Bestand; wer B sieht, findet dort nichts Fremdes, und die
    # Verwaltung sieht alles und bekommt deshalb 409.
    from app.material.services import globalsuche
    protokoll_leeren(t.app)
    w = t.wart_a
    gurt = t.wart_b.get(f"{API}/artikel/{t.gurt_b['id']}").json["artikel"]
    assert gurt["retire_by"], gurt

    def einer(q):
        r = global_suchen(w, q)
        assert r.status_code == 200, (q, r.get_json())
        assert set(r.json) == {"treffer", "mehr", "hinweis"} and r.json["mehr"] is False, r.json
        assert r.json["hinweis"] == globalsuche.HINWEIS and len(r.json["treffer"]) == 1, r.json
        x = r.json["treffer"][0]
        assert set(x) == globalsuche.FELDER, set(x) ^ globalsuche.FELDER
        nichts_geheimes(t, r)
        return x, r

    x, r = einer("test-g-0001")                         # ohne Rücksicht auf Groß/klein
    assert x == {"inventory_no": t.gurt_b["inventory_no"], "serial_no": "TEST-G-0001", "hersteller": "Testwerk",
                 "modell": "Gurt Alpha", "beschreibung": "", "artikelnummer": "GA-100", "norm": "",
                 "materialart": "textil", "kategorie": "PSA gegen Absturz / Gurte", "vorschau": None,
                 "hergestellt": "2020-03", "lebensende": gurt["retire_by"], "gliederung": "OG Nachbarstadt",
                 "ordner": "Lager Nachbarstadt / Fahrzeug NS", "sperre": None, "demo": False}, x
    x, r = einer("TEST-B-0001")
    assert x["inventory_no"] == t.art_b["inventory_no"] and x["ordner"] == "Lager Nachbarstadt", x
    assert x["materialart"] == "Metall" and x["lebensende"] is None and x["hergestellt"] is None, x
    assert x["sperre"] is None, x
    assert x["kategorie"] == "PSA gegen Absturz / Karabiner" and x["modell"] == "HMS Beta", x
    # Das Produktbild ist Katalog und ohnehin global – als Vorschau, die jeder mit Modulzugang laden darf.
    assert re.fullmatch(r"/media/material/thumb/[0-9a-f]+\.jpg", x["vorschau"]), x
    assert w.get(x["vorschau"]).status_code == 200
    x, r = einer("TEST-G-0002")
    assert x["ordner"] == "Lager Nachbarstadt / Fahrzeug NS / persönlicher Ordner", x
    # Gesperrt, verloren und ausgesondert: genau ein Wort – der Systemordner steht nicht im Pfad, der Grund nirgends.
    x, r = einer("TEST-G-0003")                         # gesperrt, Herkunft Lager
    assert x["ordner"] == "Lager Nachbarstadt" and x["sperre"] == "gesperrt", x
    nichts_geheimes(t, r, "Gesperrt")
    x, r = einer("TEST-G-0005")                         # verloren, Herkunft Fahrzeug
    assert x["ordner"] == "Lager Nachbarstadt / Fahrzeug NS" and x["sperre"] == "verloren gemeldet", x
    nichts_geheimes(t, r, "Gesperrt")
    x, r = einer("TEST-G-0004")                         # ausgesondert ohne Herkunft (Filter NULL: fremd)
    assert x["ordner"] == "" and x["gliederung"] == "OG Nachbarstadt" and x["sperre"] == "ausgesondert", x
    nichts_geheimes(t, r, "Ausgesondert")
    x, r = einer("TEST-G-0006")
    assert x["gliederung"] == "Ortsgruppe Teil Test" and x["ordner"] == "", x
    # Jede Suche steht im Protokoll – Normalform, Treffer, Kennungen.
    p = such_protokoll(t.app)
    assert [(z["art"], z["anfrage"], z["treffer"], json.loads(z["item_ids"]), z["user_id"], z["user_name"])
            for z in p] == [("suche", q, 1, [i], t.k["wart_id"], "wart") for q, i in (
                ("test-g-0001", t.gurt_b["id"]), ("TEST-B-0001", t.art_b["id"]), ("TEST-G-0002", t.pers_b["id"]),
                ("TEST-G-0003", t.gesp_b["id"]), ("TEST-G-0005", t.verl_b["id"]), ("TEST-G-0004", t.aus_b["id"]),
                ("TEST-G-0006", t.teil_art_b["id"]))], p
    # Eine Seriennummer, die es nirgends gibt: 200 ohne Treffer – und trotzdem im Protokoll.
    r = global_suchen(w, "TEST-NIRGENDS-0815")
    assert r.status_code == 200 and r.json == {"treffer": [], "mehr": False, "hinweis": globalsuche.HINWEIS}, r.json
    assert such_protokoll(t.app)[-1]["treffer"] == 0
    # Suchen darf jeder mit Modulzugang: ein Mitglied ohne Bestand, ein Prüfer mit Häkchen ohne Freigabe – das Häkchen
    # ohne Stufe im Modul gibt keinen Zugang.
    mg, _ = neues_konto(t.app, "mitglied2@example.org", name="Mitglied Test")
    assert mg.get(f"{API}/start").json["darf"]["lesen"] is False
    assert global_suchen(mg, "TEST-B-0001").json["treffer"][0]["inventory_no"] == t.art_b["inventory_no"]
    pr, _ = neues_konto(t.app, "pruefer3@example.org", name="Prüfer Test", mat_pruefer=True, urkundennummer="1012-0003")
    assert global_suchen(pr, "TEST-B-0001").status_code == 200
    nur_haken, _ = neues_konto(t.app, "pruefer4@example.org", name="Prüfer ohne Stufe", stufe=0, mat_pruefer=True,
                               urkundennummer="1012-0004")
    r = global_suchen(nur_haken, "TEST-B-0001")
    assert r.status_code == 403 and "nicht freigeschaltet" in r.json["error"], r.get_json()
    # Wer B sieht – auch nur zum Prüfen –, findet den Artikel mit der normalen Suche; die globale zeigt nur Fremdes (hier
    # nichts). Die Verwaltung sieht alles: 409 – ebenso die Material-Verwaltung ohne Plattform-Verwaltung.
    for c in (t.wart_b, t.pruefer_b):
        r = global_suchen(c, "TEST-B-0001")
        assert r.status_code == 200 and r.json["treffer"] == [], r.get_json()
    for c in (t.adm, t.k["katalog"]):
        r = global_suchen(c, "TEST-B-0001")
        assert r.status_code == 409 and r.json["error"] == globalsuche.SIEHT_ALLES, r.get_json()
    # Vom System vergebene Seriennummern findet die globale Suche nie (die Anfrage käme ohnehin nicht durch).
    sql(t.app, "UPDATE mat_item SET serial_generated = 1 WHERE id = ?", (t.art_b["id"],))
    assert global_suchen(w, "TEST-B-0001").json["treffer"] == []


def test_globalsuche():
    """Ein Aufbau (zwei_gliederungen) für die übrigen Abschnitte der globalen Suche – je Abschnitt mit leerem
    Suchprotokoll. Die Reihenfolge zählt: „nur Fremde“ gibt dem Materialwart von A am Ende Lesen in B, die Probe der
    Anmeldebremse („keine Bremse“) steht zuletzt."""
    with tempfile.TemporaryDirectory() as tmp:
        t = zwei_gliederungen(tmp)
        t.mitglied, t.mitglied_id = neues_konto(t.app, "mitglied2@example.org", name="Mitglied Test")
        globalsuche_eingaben(t)
        angebot(t)
        angebot_ueber_suche(t)
        eindeutiger_treffer(t)
        dublette_ohne_bremse(t)
        produkte = zehn_und_mehr(t)
        teilfreigabe(t)
        protokoll_der_verwaltung(t)
        nur_fremde(t, produkte)
        keine_bremse(t)


def globalsuche_eingaben(t):
    # Herkunft: test_material_globalsuche.py::test_eingaben und test_material_systemnummer.py::test_import_drei_zeichen
    # (die Zeilen zur Suche, Wunsch vom 08.11.2026) – ohne Bestätigung, zu kurz oder zu lang, vergebene Nummern: 400. Die
    # Material-Verwaltung sieht alles: 409. Nichts davon steht im Protokoll. Eine Seriennummer aus dem eigenen Bereich
    # hält die Suche nicht mehr auf (Entscheidung vom 18.10.2026) – sie läuft, steht im Protokoll und findet nur
    # Fremdes. Ohne Anmeldung 401, ohne Modulzugang 403.
    from app.material.services import globalsuche
    protokoll_leeren(t.app)
    w = t.wart_a
    for d in ({"q": "TEST-B-0001"}, {"q": "TEST-B-0001", "bestaetigt": "true"},
              {"q": "TEST-B-0001", "bestaetigt": 1}, {"q": "TEST-B-0001", "bestaetigt": False}, {}):
        r = w.post(SUCHE, json=d, headers=H)
        assert r.status_code == 400 and r.json["error"] == globalsuche.BESTAETIGEN, (d, r.get_json())
    # Seit dem 08.11.2026 ab 3 Zeichen (vorher 4): „AB“ und „ A  “ (Leerraum außen zählt nicht) sind zu kurz.
    assert globalsuche.MIN_ZEICHEN == 3 and "Mindestens 3 und" in globalsuche.ZU_KURZ
    for q in ("AB", "  A ", " A  ", "x" * 81, "", None, 12345678, ["TEST-B-0001"]):
        r = global_suchen(w, q)
        assert r.status_code == 400 and r.json["error"] == globalsuche.ZU_KURZ, (q, r.get_json())
    assert global_suchen(w, "x" * 80).status_code == 200            # 80 Zeichen gehen noch
    for q in ("M-000001", "m-000001", "M-TEST1", "STR-000001", "str-12345", " STR-000001 "):
        r = global_suchen(w, q)
        assert r.status_code == 400 and r.json["error"] == globalsuche.NUR_HERSTELLER, (q, r.get_json())
    assert len(such_protokoll(t.app)) == 1                                  # nur die Suche mit 80 Zeichen
    r = global_suchen(w, "ABC")                                             # drei Zeichen gehen
    assert r.status_code == 200 and r.json["treffer"] == [], r.get_json()
    assert len(such_protokoll(t.app)) == 2
    # Im eigenen Bereich – auch klein geschrieben und mit Leerraum: Die Suche läuft und zeigt nur Fremdes (hier nichts);
    # sie steht im Protokoll.
    for q in ("TEST-A-0001", "test-a-0001", "  TEST-A-0001 "):
        r = global_suchen(w, q)
        assert r.status_code == 200 and r.json["treffer"] == [] and r.json["mehr"] is False, (q, r.get_json())
    assert [(z["anfrage"], z["treffer"]) for z in such_protokoll(t.app)][2:] == [
        ("TEST-A-0001", 0), ("test-a-0001", 0), ("TEST-A-0001", 0)]
    # Die Material-Verwaltung sieht alles – für sie gibt es nichts Fremdes: 409, nicht protokolliert. Eine unbrauchbare
    # Anfrage bleibt auch bei ihr beim eigenen Fehler (400).
    for q in ("TEST-B-0001", "TEST-A-0001", "TEST-NIRGENDS-0815"):
        r = global_suchen(t.adm, q)
        assert r.status_code == 409 and r.json["error"] == globalsuche.SIEHT_ALLES, (q, r.get_json())
    assert global_suchen(t.adm, "STR-000001").json["error"] == globalsuche.NUR_HERSTELLER
    assert t.adm.post(SUCHE, json={"q": "TEST-B-0001"}, headers=H).json["error"] == globalsuche.BESTAETIGEN
    assert len(such_protokoll(t.app)) == 5 and bremszeilen(t.app) == 0
    # Leerraum in der Mitte zählt einfach, Steuerzeichen als Leerraum – so steht die Anfrage im Protokoll.
    assert global_suchen(w, "TEST \t  NIRGENDS\x00 0815").status_code == 200
    assert such_protokoll(t.app)[-1]["anfrage"] == "TEST NIRGENDS 0815"
    # Ohne Anmeldung 401, ohne Modulzugang 403 mit dem Grund.
    assert t.app.test_client().post(SUCHE, json={"q": "TEST-B-0001", "bestaetigt": True}, headers=H).status_code == 401
    r = global_suchen(t.k["nutzer"], "TEST-B-0001")
    assert r.status_code == 403 and "nicht freigeschaltet" in r.json["error"], r.get_json()
    # GET gibt es nicht – die Suche ändert das Protokoll.
    assert w.get(f"{SUCHE}?q=TEST-B-0001").status_code == 405


def angebot(t):
    # Herkunft: test_material_globalsuche.py::test_angebot (Entscheidung 2 vom 18.10.2026) – angeboten wird die globale
    # Suche zu jeder tauglichen Anfrage (3–80 Zeichen, keine vergebene Nummer), unabhängig von lokalen Treffern, auch wenn
    # ein eigener Artikel genau diese Nummer hat. Nur wer alles sieht (Material-Verwaltung, die Plattform-Verwaltung
    # eingeschlossen), bekommt kein Angebot; ein Konto ganz ohne Bestand (Mitglied ohne Freigabe) schon. Die Schalter der
    # Lieferung sind fort.
    from flask import g

    from app.material.services import globalsuche
    for name in ("ANGEBOT", "ANGEBOTE", "IM_BEREICH", "exakt_sichtbar"):
        assert not hasattr(globalsuche, name), name
    adm_id = zeilen(t.app, "SELECT id FROM users WHERE email = 'admin@example.org'")[0]["id"]
    fragen = ("TEST-A-0001", " test-a-0001 ", "TEST-B-0001", "TEST-A-000", "TEST", "AB", "x" * 81, "STR-000001",
              "M-000001")
    tauglich = [True] * 5 + [False] * 4

    def als(uid):
        with t.app.test_request_context():
            from app import db
            g.user = db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
            return [globalsuche.angebot(q) for q in fragen], globalsuche.sieht_alles()
    assert als(t.k["wart_id"]) == (tauglich, False)          # eigene, fremde und Teilnummern
    assert als(t.mitglied_id) == (tauglich, False)           # ohne Bestand (artikel_filter „0“)
    assert als(adm_id) == ([False] * len(fragen), True)      # sieht alles
    assert als(t.k["katalog_id"]) == ([False] * len(fragen), True)     # Material-Verwaltung: ebenso


def angebot_ueber_suche(t):
    # Herkunft: test_material_globalsuche.py::test_angebot_ueber_suche (Paket A1R) – GET /suche liefert exakt_lokal und
    # global_angebot (über globalsuche.angebot): Angebot bei fremder und bei eigener Seriennummer, auch neben
    # Teiltreffern – exakt_lokal sagt, ob ein eigener Artikel genau diese Nummer hat. Ein Mitglied ohne Bestand bekommt
    # das Angebot (und keinen Treffer), die Material-Verwaltung nie. Die lokale Suche protokolliert nichts.
    protokoll_leeren(t.app)
    w = t.wart_a
    r = w.get(f"{API}/suche", query_string={"q": "TEST-B-0001"})
    assert r.status_code == 200 and r.json["treffer"] == [] and r.json["exakt_lokal"] is False, r.get_json()
    assert r.json["global_angebot"] is True, r.json
    r = w.get(f"{API}/suche", query_string={"q": "test-a-0001"})
    assert r.json["gesamt"] == 1 and r.json["exakt_lokal"] is True and r.json["global_angebot"] is True, r.json
    r = w.get(f"{API}/suche", query_string={"q": "TEST-A-000"})               # Teiltreffer, kein exakter
    assert r.json["gesamt"] >= 1 and r.json["exakt_lokal"] is False and r.json["global_angebot"] is True, r.json
    for q in ("AB", "M-000001", "STR-000001"):
        assert w.get(f"{API}/suche", query_string={"q": q}).json["global_angebot"] is False, q
    r = t.mitglied.get(f"{API}/suche", query_string={"q": "TEST-B-0001"})
    assert r.status_code == 200 and r.json["treffer"] == [] and r.json["global_angebot"] is True, r.get_json()
    for q in ("TEST-A-0001", "TEST-B-0001", "TEST-NIRGENDS-0815"):
        for c in (t.adm, t.k["katalog"]):
            r = c.get(f"{API}/suche", query_string={"q": q})
            assert r.status_code == 200 and r.json["global_angebot"] is False, (q, r.json)
    assert t.adm.get(f"{API}/suche", query_string={"q": "TEST-B-0001"}).json["gesamt"] == 1
    assert such_protokoll(t.app) == []


def eindeutiger_treffer(t):
    # Herkunft: test_material_globalsuche.py::test_eindeutiger_treffer (Prüfung der Nachbesserung, Entscheidung 2) – ein
    # eindeutiger eigener Treffer öffnet den Artikel weiter direkt; taugt die Anfrage für die globale Suche, nimmt die
    # Weiterleitung sie mit (?q=), und die Artikelseite bekommt sie als „suche“ für das Angebot unter dem Kopf, auch bei
    # einem Teiltreffer. Ohne q bei Inventarnummern, zu kurzen Anfragen und für die Material-Verwaltung; das Laden steht
    # nicht im Protokoll; ein fremder Artikel bleibt 404, auch mit q.
    protokoll_leeren(t.app)
    w, a = t.wart_a, t.art_a
    for q in ("TEST-A-0001", "test-a-0001", "TEST-A-000"):
        r = w.get("/materialablage/suche", query_string={"q": q})
        assert r.status_code == 302, (q, r.status_code)
        assert r.headers["Location"].endswith(f"/materialablage/artikel/{a['id']}?q={q}"), r.headers["Location"]
        r = w.get(f"/materialablage/artikel/{a['id']}", query_string={"q": q})
        assert r.status_code == 200 and seiten_daten(r) == {"id": a["id"], "suche": q}, seiten_daten(r)
    # Inventarnummern taugen nicht für die globale Suche: Weiterleitung ohne q.
    r = w.get("/materialablage/suche", query_string={"q": a["inventory_no"]})
    assert r.status_code == 302 and r.headers["Location"].endswith(f"/materialablage/artikel/{a['id']}"), r.headers
    # Was nicht taugt, übergeht die Artikelseite.
    for q in (a["inventory_no"], "STR-000001", "AB", "x" * 81, ""):
        assert seiten_daten(w.get(f"/materialablage/artikel/{a['id']}", query_string={"q": q})) == {"id": a["id"]}, q
    # Die Material-Verwaltung (hier die Plattform-Verwaltung) sieht alles: kein Angebot, also auch kein q.
    r = t.adm.get("/materialablage/suche", query_string={"q": "TEST-B-0001"})
    assert r.status_code == 302 and r.headers["Location"].endswith(f"/materialablage/artikel/{t.art_b['id']}"), r.headers
    r = t.adm.get(f"/materialablage/artikel/{t.art_b['id']}", query_string={"q": "TEST-B-0001"})
    assert seiten_daten(r) == {"id": t.art_b["id"]}
    # Fremdes bleibt fremd – auch mit q.
    r = w.get(f"/materialablage/artikel/{t.art_b['id']}", query_string={"q": "TEST-B-0001"})
    assert r.status_code == 404 and "TEST-B-0001" not in r.get_data(as_text=True)
    assert such_protokoll(t.app) == []


def dublette_ohne_bremse(t):
    # Herkunft: test_material_globalsuche.py::test_dublette_ohne_bremse (A1R, 3.7; 18.10.2026) – die fremde Dublette beim
    # Anlegen steht weiter im Protokoll (Art „dublette“), gebremst wird sie nicht: zwölf Suchen und zwölf Dubletten im
    # Wechsel – jede Suche 200, jede Dublette 409 mit dem festen Text (ohne Inventarnummer und Gliederung), nie 429, und
    # alle 24 im Protokoll. Die Meldung nennt den Weg wie die Oberfläche – keine „globale Suche“.
    from app.material.services.bestand import FremdeDublette
    protokoll_leeren(t.app)
    w = t.wart_a
    for n in range(12):
        assert global_suchen(w, "TEST-B-0001").status_code == 200, n
        r = w.post(f"{API}/artikel", json={"product_id": t.ids["hms"], "folder_id": t.lager_a, "serial_no": "TEST-B-0001"},
                   headers=H)
        assert r.status_code == 409 and r.json["error"] == FremdeDublette.TEXT, (n, r.get_json())
    assert t.art_b["inventory_no"] not in r.json["error"] and "Nachbarstadt" not in r.json["error"], r.get_json()
    assert "Außerhalb deines Bereichs" in r.json["error"] and "global" not in r.json["error"], r.get_json()
    p = such_protokoll(t.app)
    assert [z["art"] for z in p] == ["suche", "dublette"] * 12, p
    assert {(z["user_id"], z["anfrage"], z["treffer"], z["item_ids"]) for z in p} == {
        (t.k["wart_id"], "TEST-B-0001", 1, json.dumps([t.art_b["id"]]))}, p
    assert bremszeilen(t.app) == 0
    assert not zeilen(t.app, "SELECT 1 FROM mat_item WHERE serial_no = 'TEST-B-0001' AND id <> ?", (t.art_b["id"],))


def zehn_und_mehr(t):
    # Herkunft: test_material_globalsuche.py::test_zehn_und_mehr – dieselbe Seriennummer an elf Artikeln (verschiedene
    # Produkte): höchstens zehn Treffer, nach Kennung, und „mehr“ – eine Gesamtzahl gibt es nicht. Mit genau zehn ist
    # „mehr“ falsch. Liefert die elf Produkte („Testkarabiner 01“ bis „11“) für nur_fremde.
    protokoll_leeren(t.app)
    ids, produkte = [], []
    for n in range(11):
        r = t.k["katalog"].post(f"{API}/produkte", json={
            "category_id": t.ids["karabiner"], "manufacturer": "Testwerk", "model": f"Testkarabiner {n + 1:02d}",
            "material_kind": "metall_hardware", "interval_months": 12})
        assert r.status_code == 201, r.get_json()
        produkte.append(r.json["produkt"]["id"])
        ids.append(neuer_artikel(t.wart_b, produkte[-1], t.lager_b, serial_no="TEST-ELF-0001")["id"])
        if n == 9:
            r = global_suchen(t.wart_a, "TEST-ELF-0001")
            assert len(r.json["treffer"]) == 10 and r.json["mehr"] is False, r.json
    r = global_suchen(t.wart_a, "test-elf-0001")
    assert r.status_code == 200 and len(r.json["treffer"]) == 10 and r.json["mehr"] is True, r.json
    assert "gesamt" not in r.json and "11" not in json.dumps([x["modell"] for x in r.json["treffer"]])
    assert [x["modell"] for x in r.json["treffer"]] == [f"Testkarabiner {n:02d}" for n in range(1, 11)]
    z = such_protokoll(t.app)[-1]
    assert z["treffer"] == 10 and json.loads(z["item_ids"]) == ids[:10], z
    return produkte


def teilfreigabe(t):
    # Herkunft: test_material_globalsuche.py::test_teilfreigabe (Prüfung der Nachbesserung) – ein externer Prüfer mit
    # Freigabe nur am Lager von A findet global auch einen Artikel aus dem Fahrzeug von A (derselben Gliederung, aber
    # außerhalb seiner Freigabe) mit „OG Musterstadt“ als Zugehörigkeit. Darum sprechen die Texte von „außerhalb deines
    # Bereichs“ und der Hinweis von der Freigabe am Ordner; die Texte der Oberfläche (Angebot, Trennlinie, Rückfrage,
    # Übersicht ohne Freigabe) prüft test_mat_bestand_browser.py::test_browser (Ablauf globalsuche).
    from app.material.services import globalsuche
    protokoll_leeren(t.app)
    fahrzeug_a = ordner(t.wart_a, t.a, "Fahrzeug Musterstadt", "fahrzeug")
    im_lager = neuer_artikel(t.wart_a, t.ids["hms"], t.lager_a, serial_no="TEST-TEIL-0001")
    im_fahrzeug = neuer_artikel(t.wart_a, t.ids["gurt"], fahrzeug_a, serial_no="TEST-TEIL-0001", manufactured_on="2024-01")
    extern, extern_id = neues_konto(t.app, "extern@example.org", name="Prüfer extern Test", mat_pruefer=True,
                                    urkundennummer="1012-9002")
    freigeben(t.adm, t.lager_a, extern_id, "pruefen")
    # Lokal sieht er nur den aus dem Lager – und bekommt das Angebot.
    s = extern.get(f"{API}/suche", query_string={"q": "TEST-TEIL-0001"}).json
    assert [x["id"] for x in s["treffer"]] == [im_lager["id"]] and s["exakt_lokal"] is True, s
    assert s["global_angebot"] is True, s
    # Global der aus dem Fahrzeug: dieselbe Gliederung, außerhalb seiner Freigabe.
    r = global_suchen(extern, "TEST-TEIL-0001")
    assert r.status_code == 200 and r.json["mehr"] is False, r.get_json()
    assert [(x["inventory_no"], x["gliederung"], x["ordner"]) for x in r.json["treffer"]] == [
        (im_fahrzeug["inventory_no"], "OG Musterstadt", "Fahrzeug Musterstadt")], r.json
    assert json.loads(such_protokoll(t.app)[-1]["item_ids"]) == [im_fahrzeug["id"]]
    assert r.json["hinweis"] == globalsuche.HINWEIS and "in der Gliederung" not in globalsuche.HINWEIS
    assert "Ordner" in globalsuche.HINWEIS
    # Die Rückmeldung ohne Bestätigung sagt „außerhalb deines Bereichs“, nicht „global“.
    r = extern.post(SUCHE, json={"q": "TEST-TEIL-0001"}, headers=H)
    assert r.status_code == 400 and r.json["error"] == globalsuche.BESTAETIGEN, r.get_json()
    assert "außerhalb deines Bereichs" in globalsuche.BESTAETIGEN and "global" not in globalsuche.BESTAETIGEN
    # Der Materialwart von A sieht beide – global findet er nichts.
    assert global_suchen(t.wart_a, "TEST-TEIL-0001").json["treffer"] == []


def protokoll_der_verwaltung(t):
    # Herkunft: test_material_globalsuche.py::test_protokoll – das Protokoll liest nur die Plattform-Verwaltung: neueste
    # zuerst, je Zeile Zeit, Name, Art, Anfrage, Treffer und die Gliederungen der Treffer, seitenweise. Was älter als
    # zwölf Monate ist, fällt heraus – beim Schreiben einer neuen Zeile, beim Neustart der Anwendung und beim Lesen.
    from app.material.routes_global import NUR_VERWALTUNG
    protokoll_leeren(t.app)
    assert global_suchen(t.wart_a, "TEST-B-0001").status_code == 200
    assert steckbrief_holen(t.k["fuehrung"], token_von(t.art_b)).status_code == 200
    assert global_suchen(t.wart_a, "TEST-NIRGENDS-0815").status_code == 200
    r = t.adm.get(PROTOKOLL)
    assert r.status_code == 200 and (r.json["gesamt"], r.json["seite"], r.json["pro_seite"]) == (3, 1, 50), r.json
    e = r.json["eintraege"]
    assert [(x["name"], x["art"], x["anfrage"], x["treffer"], x["gliederungen"]) for x in e] == [
        ("wart", "suche", "TEST-NIRGENDS-0815", 0, []),
        ("fuehrung", "qr", t.art_b["inventory_no"], 1, ["OG Nachbarstadt"]),
        ("wart", "suche", "TEST-B-0001", 1, ["OG Nachbarstadt"])], e
    assert all(set(x) == {"id", "zeit", "name", "art", "anfrage", "treffer", "gliederungen"} for x in e), e
    assert datetime.fromisoformat(e[0]["zeit"]) >= datetime.fromisoformat(e[-1]["zeit"])
    # Nur die Plattform-Verwaltung – Materialwarte (auch der Gliederung der Treffer), Führungskraft, die
    # Material-Verwaltung und Prüfer nicht (ein Protokoll über Personen); ohne Modulzugang ebenso 403, ohne Anmeldung 401.
    for c in (t.wart_a, t.wart_b, t.k["fuehrung"], t.k["katalog"], t.k["pruefer"], t.pruefer_b, t.k["nutzer"]):
        r = c.get(PROTOKOLL)
        assert r.status_code == 403 and r.json["error"] == NUR_VERWALTUNG, r.get_json()
    assert t.app.test_client().get(PROTOKOLL).status_code == 401
    # Seiten: Unsinn 400, hinter dem Ende leer.
    for s in ("abc", "0", "-1", "1.5"):
        assert t.adm.get(PROTOKOLL, query_string={"seite": s}).status_code == 400, s
    r = t.adm.get(PROTOKOLL, query_string={"seite": 2})
    assert r.status_code == 200 and r.json["eintraege"] == [] and r.json["gesamt"] == 3, r.json
    # Zwölf Monate: beim Lesen …
    alte_zeile(t.app, 366)
    alte_zeile(t.app, 300, "TEST-JUENGER-0001")
    r = t.adm.get(PROTOKOLL)
    assert [x["anfrage"] for x in r.json["eintraege"]][-1] == "TEST-JUENGER-0001" and r.json["gesamt"] == 4, r.json
    assert {z["anfrage"] for z in such_protokoll(t.app)} == {"TEST-B-0001", t.art_b["inventory_no"], "TEST-NIRGENDS-0815",
                                                              "TEST-JUENGER-0001"}
    # … beim Schreiben einer neuen Zeile (Suche wie QR) …
    alte_zeile(t.app, 400)
    assert global_suchen(t.wart_a, "TEST-B-0001").status_code == 200
    assert "TEST-ALT-0001" not in {z["anfrage"] for z in such_protokoll(t.app)}
    alte_zeile(t.app, 400)
    assert steckbrief_holen(t.wart_a, token_von(t.art_b)).status_code == 200
    assert "TEST-ALT-0001" not in {z["anfrage"] for z in such_protokoll(t.app)}
    # … und beim Neustart der Anwendung.
    alte_zeile(t.app, 366)
    make_app(os.path.dirname(t.app.config["DB_PATH"]))
    anfragen = [z["anfrage"] for z in such_protokoll(t.app)]
    assert "TEST-ALT-0001" not in anfragen and "TEST-JUENGER-0001" in anfragen and len(anfragen) == 6, anfragen
    # Seitenweise: 50 je Seite.
    for n in range(50):
        alte_zeile(t.app, 1, f"TEST-SEITE-{n:04d}")
    r1, r2 = t.adm.get(PROTOKOLL).json, t.adm.get(PROTOKOLL, query_string={"seite": 2}).json
    assert len(r1["eintraege"]) == 50 and len(r2["eintraege"]) == 6 and r1["gesamt"] == r2["gesamt"] == 56
    assert not {x["id"] for x in r1["eintraege"]} & {x["id"] for x in r2["eintraege"]}
    # Angezeigt wird es als zugeklappter Abschnitt in der Nutzerverwaltung.
    html = t.adm.get("/leitstelle").get_data(as_text=True)
    assert 'id="mat-globalsuche"' in html and "Globale Suchen (Materialablage)" in html, html[-800:]
    assert "js/admin_globalsuche.js" in html


def nur_fremde(t, produkte):
    # Herkunft: test_material_globalsuche.py::test_nur_fremde (Entscheidung 2 vom 18.10.2026) – dieselbe Seriennummer in A
    # (sichtbar) und B (fremd): Die globale Suche von A liefert nur die Artikel aus B und protokolliert nur deren
    # Kennungen; aus Sicht von B ist es umgekehrt. Die Bedingung steht in der Abfrage: Elf eigene Artikel mit kleineren
    # Kennungen verdrängen die fremden nicht aus den zehn Treffern, und „mehr“ zählt nur Fremde. Wer beide Gliederungen
    # sieht, findet global nichts mehr. Die Produkte 01–11 stammen aus zehn_und_mehr, 12 und 13 kommen dazu.
    from app.material.services import globalsuche
    protokoll_leeren(t.app)
    for n in (12, 13):
        r = t.k["katalog"].post(f"{API}/produkte", json={
            "category_id": t.ids["karabiner"], "manufacturer": "Testwerk", "model": f"Testkarabiner {n:02d}",
            "material_kind": "metall_hardware", "interval_months": 12})
        assert r.status_code == 201, r.get_json()
        produkte.append(r.json["produkt"]["id"])
    # Erst elf in A (kleinere Kennungen), dann zwei in B – alle mit derselben Seriennummer, je ein anderes Produkt.
    eigen = [neuer_artikel(t.wart_a, produkte[n], t.lager_a, serial_no="TEST-BEIDE-0001")["id"] for n in range(11)]
    fremd = [neuer_artikel(t.wart_b, produkte[n], t.lager_b, serial_no="TEST-BEIDE-0001")["id"] for n in (11, 12)]
    # Die lokale Suche von A findet die eigenen und bietet die globale trotzdem an.
    s = t.wart_a.get(f"{API}/suche", query_string={"q": "TEST-BEIDE-0001"}).json
    assert s["gesamt"] == 11 and s["exakt_lokal"] is True and s["global_angebot"] is True, s
    r = global_suchen(t.wart_a, "test-beide-0001")
    assert r.status_code == 200 and r.json["mehr"] is False, r.get_json()
    assert [(x["modell"], x["gliederung"]) for x in r.json["treffer"]] == [
        ("Testkarabiner 12", "OG Nachbarstadt"), ("Testkarabiner 13", "OG Nachbarstadt")], r.json
    nichts_geheimes(t, r)
    p = such_protokoll(t.app)
    assert len(p) == 1 and (p[-1]["art"], p[-1]["anfrage"], p[-1]["treffer"]) == ("suche", "test-beide-0001", 2) \
        and json.loads(p[-1]["item_ids"]) == fremd, p[-1]
    # Aus Sicht von B sind die elf aus A fremd: zehn Treffer (die kleinsten Kennungen) und „mehr“.
    r = global_suchen(t.wart_b, "TEST-BEIDE-0001")
    assert len(r.json["treffer"]) == 10 and r.json["mehr"] is True, r.json
    assert {x["gliederung"] for x in r.json["treffer"]} == {"OG Musterstadt"}
    assert json.loads(such_protokoll(t.app)[-1]["item_ids"]) == eigen[:10]
    # Genau zehn fremde: „mehr“ ist falsch – die eigenen zwei in B zählen nicht mit.
    sql(t.app, "UPDATE mat_item SET serial_no = 'TEST-ANDERS-0001' WHERE id = ?", (eigen[-1],))
    r = global_suchen(t.wart_b, "TEST-BEIDE-0001")
    assert len(r.json["treffer"]) == 10 and r.json["mehr"] is False, r.json
    # Ohne Bestätigung nichts – nicht protokolliert.
    n = len(such_protokoll(t.app))
    r = t.wart_a.post(SUCHE, json={"q": "TEST-BEIDE-0001"}, headers=H)
    assert r.status_code == 400 and r.json["error"] == globalsuche.BESTAETIGEN
    assert len(such_protokoll(t.app)) == n
    # Wer beide Gliederungen sieht, findet global nichts mehr – die normale Suche hat alle.
    freigeben(t.adm, t.b, t.k["wart_id"], "lesen")
    r = global_suchen(t.wart_a, "TEST-BEIDE-0001")
    assert r.status_code == 200 and r.json["treffer"] == [] and r.json["mehr"] is False, r.json
    assert json.loads(such_protokoll(t.app)[-1]["item_ids"]) == [] and such_protokoll(t.app)[-1]["treffer"] == 0
    assert t.wart_a.get(f"{API}/suche", query_string={"q": "TEST-BEIDE-0001"}).json["gesamt"] == 12


def keine_bremse(t):
    # Herkunft: test_material_globalsuche.py::test_keine_bremse (Wunsch des Betreibers vom 18.10.2026: „Entferne die
    # Bremse komplett.“) – zwölf Suchen nach einer fremden und zwölf nach einer eigenen Seriennummer und zwölf
    # QR-Steckbriefe hintereinander: alle 200, nie 429, alle 36 mit Namen im Protokoll (auch in der Ansicht der
    # Verwaltung); keine Zeile „mat-global:…“ in login_attempts. Was ohnehin scheitert, antwortet wie sonst und steht
    # nicht im Protokoll. Die Anmeldebremse bleibt – darum zuletzt.
    from app.material.services import globalprotokoll, globalsuche
    for name in ("bremse", "GRENZE", "ZU_VIELE", "_bereich"):
        assert not hasattr(globalprotokoll, name), name
    protokoll_leeren(t.app)
    f, uid = t.k["fuehrung"], t.k["fuehrung_id"]
    token_b = token_von(t.art_b)
    for n in range(12):
        r = global_suchen(f, "TEST-B-0001")
        assert r.status_code == 200, (n, r.get_json())
        assert [x["inventory_no"] for x in r.json["treffer"]] == [t.art_b["inventory_no"]], (n, r.json)
        r = global_suchen(f, "TEST-A-0001")                     # eigene Seriennummer: zeigt nur Fremdes (nichts)
        assert r.status_code == 200 and r.json["treffer"] == [], (n, r.get_json())
        r = steckbrief_holen(f, token_b)
        assert r.status_code == 200 and len(r.json["treffer"]) == 1, (n, r.get_json())
    p = such_protokoll(t.app)
    assert [(z["art"], z["anfrage"], z["treffer"]) for z in p] == [
        ("suche", "TEST-B-0001", 1), ("suche", "TEST-A-0001", 0), ("qr", t.art_b["inventory_no"], 1)] * 12, p
    assert {(z["user_id"], z["user_name"]) for z in p} == {(uid, "fuehrung")}, p
    assert bremszeilen(t.app) == 0
    r = t.adm.get(PROTOKOLL)
    assert r.json["gesamt"] == 36 and len(r.json["eintraege"]) == 36, r.json
    assert {x["name"] for x in r.json["eintraege"]} == {"fuehrung"}
    # Was ohnehin scheitert, bleibt beim eigenen Fehler – ohne Protokollzeile; ein eigener Artikel per QR führt weiter.
    r = f.post(SUCHE, json={"q": "TEST-B-0001"}, headers=H)
    assert r.status_code == 400 and r.json["error"] == globalsuche.BESTAETIGEN
    assert global_suchen(f, "AB").status_code == 400
    assert global_suchen(t.adm, "TEST-B-0001").status_code == 409
    assert steckbrief_holen(f, token_von(t.art_a)).json == {"weiter": f"/materialablage/artikel/{t.art_a['id']}"}
    assert len(such_protokoll(t.app)) == 36
    # Ein anderes Konto sucht daneben wie immer (der Materialwart von A sieht B inzwischen – nur_fremde).
    assert global_suchen(t.wart_b, "TEST-A-0001").status_code == 200 and len(such_protokoll(t.app)) == 37
    # Die Anmeldebremse ist unberührt: zehn Fehlversuche, dann 429.
    angriff = t.app.test_client()
    codes = [angriff.post("/api/auth/login", json={"email": "admin@example.org", "password": "falsch"},
                          headers=H).status_code for _ in range(11)]
    assert codes[:10] == [401] * 10 and codes[10] == 429, codes
    assert bremszeilen(t.app) == 0


# --- 10. Personenzuordnung -----------------------------------------------------------------------------------------------

ZU = f"{API}/artikel/{{}}/zuordnung"
SAMMEL = f"{API}/artikel/zuordnen"


def zuordnung_aufbau(tmp):
    """Umgebung mit Katalog und Formularen, eine Gliederung (Standardfreigaben) mit Lager, dazu Personen ohne
    Modulzugang: zwei mit Namen, eine deaktivierte, eine ohne Namen. Die Artikel legt jeder Abschnitt selbst an."""
    t = welt(tmp)
    t.lager = ordner(t.w, t.gid, "Lager")
    t.personen = {}
    for name, mail in (("Person Eins", "person1@example.org"), ("Person Zwei", "person2@example.org"),
                       ("Person Inaktiv", "inaktiv@example.org"), ("", "namenlos@example.org")):
        t.personen[mail.split("@")[0]] = neues_konto(t.app, mail, name=name, stufe=0)[1]
    assert t.adm.put(f"/api/admin/users/{t.personen['inaktiv']}", json={"active": False}).status_code == 200
    return t


def karabiner(t, fid, *nummern):
    return [neuer_artikel(t.w, t.ids["hms"], fid, serial_no=n)["id"] for n in nummern]


def journal_am(app, iid, *aktionen):
    return zeilen(app, f"SELECT * FROM mat_audit WHERE entity = 'item' AND entity_id = ? AND action IN "
                       f"({','.join('?' * len(aktionen))}) ORDER BY id", (iid, *aktionen))


def lebenslauf_text(t, tmp, iid):
    r = t.w.get(f"/materialablage/artikel/{iid}/lebenslauf.pdf")
    assert r.status_code == 200 and r.data[:4] == b"%PDF", r.status_code
    pfad = os.path.join(tmp, f"lebenslauf-{iid}.pdf")
    with open(pfad, "wb") as fh:
        fh.write(r.data)
    # Schmale Tabellenspalten trennen Wörter („geän‐ dert“) – die Trennung zählt hier nicht.
    return " ".join(" ".join(pdf_seiten(pfad)).split()).replace("‐ ", "")


def test_zuordnung():
    """Ein Aufbau für Anzeige und Filter, Lebenslauf, Lösen beim Aussondern und Zuordnen/Ändern/Lösen – je Abschnitt
    eigene Artikel. Was ein Konto deaktiviert, steht am Ende."""
    with tempfile.TemporaryDirectory() as tmp:
        t = zuordnung_aufbau(tmp)
        anzeige_und_filter(t, tmp)
        lebenslauf_ohne_namen(t, tmp)
        loesen_beim_aussondern(t)
        zuordnen(t)


def anzeige_und_filter(t, tmp):
    # Herkunft: test_material_zuordnung.py::test_anzeige_und_filter_a1r (Bauentwurf 6.3, Paket A1R) – mit Grundrecht
    # steht die Person am Artikel (zugeordnet, auch deaktiviert) und in Listen (zugeordnet_name); in der Prüfsicht null.
    # Filter ?zugeordnet in Ordner und Fällig, CSV mit „Zugeordnet an“, im Lebenslauf „Zuordnung geändert“ ohne Namen.
    import csv
    p, w = t.personen, t.w
    fach = ordner(w, t.gid, "Fach Anzeige")
    art = karabiner(t, fach, "ZA-1", "ZA-2", "ZA-3")
    for iid in art[:2]:
        assert w.put(ZU.format(iid), json={"user_id": p["person1"]}).status_code == 200
    r = w.put(ZU.format(art[0]), json={"user_id": p["person2"]})
    assert r.json["artikel"]["zugeordnet"] == {"id": p["person2"], "name": "Person Zwei", "gliederung": "",
                                               "aktiv": True}, r.json["artikel"]
    a = t.f.get(f"{API}/artikel/{art[1]}").json["artikel"]
    assert a["zugeordnet"]["name"] == "Person Eins", a["zugeordnet"]
    ext, ext_id = neues_konto(t.app, "extern@example.org", name="Externer Prüfer", mat_pruefer=True,
                              urkundennummer="1012-8001")
    freigeben(t.adm, fach, ext_id, "pruefen")
    a = ext.get(f"{API}/artikel/{art[1]}").json["artikel"]
    assert a["zugeordnet"] is None and a["journal"] is None, a
    assert "Person Eins" not in ext.get(f"{API}/ordner/{fach}").get_data(as_text=True)
    liste = {x["id"]: x for x in w.get(f"{API}/ordner/{fach}").json["ordner"]["artikel"]}
    assert (liste[art[0]]["zugeordnet_name"], liste[art[2]]["zugeordnet_name"]) == ("Person Zwei", None)
    r = w.get(f"{API}/ordner/{fach}", query_string={"zugeordnet": p["person1"]})
    assert [x["id"] for x in r.json["ordner"]["artikel"]] == [art[1]], r.get_json()
    r = w.get(f"{API}/faellig", query_string={"zugeordnet": p["person1"]})
    assert [x["id"] for x in r.json["artikel"]] == [art[1]], r.get_json()
    text = w.get(f"/materialablage/export/{fach}.csv").data.decode("utf-8-sig")
    tabelle = list(csv.DictReader(io.StringIO(text, newline=""), delimiter=";"))
    assert {z["Zugeordnet an"] for z in tabelle} == {"Person Zwei", "Person Eins", ""}, tabelle
    text = lebenslauf_text(t, tmp, art[0])
    assert "Zuordnung geändert" in text and "(Person)" in text and "Person Zwei" not in text, text[:2000]
    t.anzeige_person2 = art[0]          # „aktiv“ nach dem Deaktivieren prüft zuordnen() am Ende


def lebenslauf_ohne_namen(t, tmp):
    # Herkunft: test_material_zuordnung.py::test_lebenslauf_ohne_namen – der Lebenslauf (zur Weitergabe gedacht) nennt
    # die zugeordnete Person nie, weder Namen noch E-Mail.
    p, w = t.personen, t.w
    iid, = karabiner(t, t.lager, "ZL-1")
    assert w.put(ZU.format(iid), json={"user_id": p["person1"]}).status_code == 200
    assert w.put(ZU.format(iid), json={"user_id": p["person2"]}).status_code == 200
    text = lebenslauf_text(t, tmp, iid)
    for verboten in ("Person Eins", "Person Zwei", "person1", "person2"):
        assert verboten not in text, (verboten, text[:2000])


def loesen_beim_aussondern(t):
    # Herkunft: test_material_zuordnung.py::test_loesen_beim_aussondern_a1r (Bauentwurf 6.1, Paket A1R; Phase 3 · L1) –
    # die zugeordnete Person meldet einen Mangel (die Sperre des Prüfers bleibt); das Aussondern erledigt die Meldung mit
    # und löst die Zuordnung – Journal „zuordnung_geloest“ mit Verweis und Grund.
    from app.material.services import mangel
    p, w = t.personen, t.w
    iid, = karabiner(t, t.lager, "ZS-1")
    assert w.put(ZU.format(iid), json={"user_id": p["person1"]}).status_code == 200
    sperren(t.p, iid, "verlust")  # seit Schritt 28: ohne Prüfung nur nach Verlust aussondern
    with mails(mangel):
        r = anmelden(t.app, "person1@example.org", "passwort1").post(
            f"{API}/artikel/{iid}/mangel", headers=H, json={"beschreibung": "Platzhaltermangel"})
    assert r.status_code == 201 and r.json["gesperrt"] is False, r.get_json()
    r = w.post(f"{API}/artikel/{iid}/aussondern", json={"grund": "irreparabel"})
    assert r.status_code == 200, r.get_json()
    assert zeilen(t.app, "SELECT closed_inspection_id FROM mat_defect_report WHERE item_id = ?", (iid,)) == [
        {"closed_inspection_id": r.json["aussonderung"]}]
    assert zugeordnet(t.app, iid) is None
    e = journal_am(t.app, iid, "zuordnung_geloest")
    assert len(e) == 1, e
    nur_verweis(e[0]["after_json"], ref_von(t.app, p["person1"]), ("Person Eins",), p["person1"], grund="ausgesondert")


def zuordnen(t):
    # Herkunft: test_material_zuordnung.py::test_zuordnen (Bauentwurf 8.3) – zuordnen, ändern, lösen am einzelnen Artikel:
    # nur der Verwalter, an jedes aktive Konto mit Namen (auch ohne Modulzugang). Inaktiv, ohne Namen und nicht vorhanden
    # antworten gleich; ausgesonderte Artikel bekommen niemanden. Im Journal steht die Person nur als Kontoverweis,
    # einmal je Änderung. Am Ende: deaktivierte Konten behalten ihre Zuordnung (auch die aus anzeige_und_filter).
    app, p, w, k = t.app, t.personen, t.w, t.k
    a1, a2, a3 = karabiner(t, t.lager, "ZU-1", "ZU-2", "ZU-3")
    r = w.put(ZU.format(a1), json={"user_id": p["person1"]})
    assert r.status_code == 200 and r.json["artikel"]["id"] == a1, r.get_json()
    assert zugeordnet(app, a1) == p["person1"]
    ref1 = ref_von(app, p["person1"])           # seit dem ersten Eintrag gesetzt (journal.konto_ref)
    e = journal_am(app, a1, "zugeordnet")
    assert len(e) == 1 and e[0]["before_json"] is None and e[0]["user_name"] == "wart", e
    nur_verweis(e[0]["after_json"], ref1, ("Person Eins", "person1"), p["person1"])
    # Ändern: vorher das alte Konto, nachher das neue – wieder nur Verweise.
    r = w.put(ZU.format(a1), json={"user_id": str(p["person2"])})              # „7“ gilt wie 7
    assert r.status_code == 200 and zugeordnet(app, a1) == p["person2"], r.get_json()
    e = journal_am(app, a1, "zugeordnet")
    assert len(e) == 2, e
    ref2 = ref_von(app, p["person2"])
    assert ref2 != ref1
    nur_verweis(e[1]["before_json"], ref1, ("Person Eins",), p["person1"])
    nur_verweis(e[1]["after_json"], ref2, ("Person Zwei",), p["person2"])
    # Dieselbe Person noch einmal: nichts geändert, kein Eintrag.
    assert w.put(ZU.format(a1), json={"user_id": float(p["person2"])}).status_code == 200
    assert len(journal_am(app, a1, "zugeordnet", "zuordnung_geloest")) == 2
    # Lösen.
    r = w.put(ZU.format(a1), json={"user_id": None})
    assert r.status_code == 200 and zugeordnet(app, a1) is None, r.get_json()
    e = journal_am(app, a1, "zuordnung_geloest")
    assert len(e) == 1 and e[0]["before_json"] is None, e
    nur_verweis(e[0]["after_json"], ref2, ("Person Zwei",), p["person2"])
    assert w.put(ZU.format(a1), json={"user_id": None}).status_code == 200          # schon gelöst: kein Eintrag
    assert len(journal_am(app, a1, "zugeordnet", "zuordnung_geloest")) == 3

    # Eingaben: Person fehlt, Unsinn, nicht vorhanden – inaktiv und ohne Namen antworten wie nicht vorhanden.
    assert w.put(ZU.format(a2), json={}).status_code == 400
    assert w.put(ZU.format(a2), json={"user_id": "abc"}).status_code == 400
    assert w.put(ZU.format(a2), json={"user_id": True}).status_code == 400
    unbekannt = w.put(ZU.format(a2), json={"user_id": 999999})
    assert unbekannt.status_code == 404 and unbekannt.json["error"] == "Konto nicht gefunden.", unbekannt.get_json()
    for uid in (p["inaktiv"], p["namenlos"], str(p["inaktiv"]), float(p["namenlos"])):
        gleich_wie_unbekannt(w.put(ZU.format(a2), json={"user_id": uid}), unbekannt)
    assert zugeordnet(app, a2) is None

    # Rechte: nur wer den Artikel verwaltet. Führungskraft und Prüfer sehen ihn (403), wer keinen Modulzugang hat,
    # erfährt das (403), ohne Anmeldung 401.
    for wer in ("fuehrung", "pruefer"):
        r = k[wer].put(ZU.format(a2), json={"user_id": p["person1"]})
        assert r.status_code == 403 and "Materialwarte" in r.json["error"], (wer, r.get_json())
    r = k["nutzer"].put(ZU.format(a2), json={"user_id": p["person1"]})
    assert r.status_code == 403 and "nicht freigeschaltet" in r.json["error"], r.get_json()
    assert app.test_client().put(ZU.format(a2), json={"user_id": p["person1"]}, headers=H).status_code == 401
    assert w.put(ZU.format(999999), json={"user_id": p["person1"]}).status_code == 404
    # Die Material-Verwaltung darf überall – auch ohne Plattform-Verwaltung.
    assert k["katalog"].put(ZU.format(a2), json={"user_id": p["person2"]}).status_code == 200
    assert t.adm.put(ZU.format(a2), json={"user_id": p["person1"]}).status_code == 200
    assert zugeordnet(app, a2) == p["person1"]

    # Gesperrt: zuordnen geht (die PSA gehört weiter der Person). Ausgesondert: 409, lösen geht.
    sperren(t.p, a3, "verlust")  # seit Schritt 28: ohne Prüfung nur nach Verlust aussondern
    assert w.put(ZU.format(a3), json={"user_id": p["person1"]}).status_code == 200
    assert w.post(f"{API}/artikel/{a3}/aussondern", json={"grund": "irreparabel"}).status_code == 200
    assert zugeordnet(app, a3) is None                                  # das Aussondern löst (loesen_beim_aussondern)
    r = w.put(ZU.format(a3), json={"user_id": p["person2"]})
    assert r.status_code == 409 and "Ausgesondert" in r.json["error"], r.get_json()
    assert zugeordnet(app, a3) is None
    sql(app, "UPDATE mat_item SET assigned_user_id = ? WHERE id = ?", (p["person2"], a3))      # Altbestand
    assert w.put(ZU.format(a3), json={"user_id": None}).status_code == 200 and zugeordnet(app, a3) is None
    # Später deaktivierte Konten: Die Zuordnung bleibt, die Anzeige vermerkt es.
    assert t.adm.put(f"/api/admin/users/{p['person1']}", json={"active": False}).status_code == 200
    assert zugeordnet(app, a2) == p["person1"]
    assert t.adm.put(f"/api/admin/users/{p['person2']}", json={"active": False}).status_code == 200
    assert w.get(f"{API}/artikel/{t.anzeige_person2}").json["artikel"]["zugeordnet"]["aktiv"] is False


def test_zuordnung_sammeln_und_zugeordnete():
    """Ein Aufbau mit zwei Gliederungen für die Sammelaktion und die Personen eines Ordners (in dieser Reihenfolge – die
    Sammelaktion zählt alle Journaleinträge der Zuordnung)."""
    with tempfile.TemporaryDirectory() as tmp:
        t = zwei_gliederungen(tmp)
        sammelaktion(t)
        zugeordnete(t)


def sammelaktion(t):
    # Herkunft: test_material_zuordnung.py::test_sammelaktion – POST /artikel/zuordnen: ganz oder gar nicht. Ein fremder
    # oder unbekannter Artikel → 404 (gleich), ein ausgesonderter → 409, ohne Verwalten → 403; dabei ändert sich nichts.
    # Kennungen wie im Dienst („7“, 7.0).
    app, w, ids = t.app, t.wart_a, t.ids
    _, person = neues_konto(app, "person@example.org", name="Person Sammel")
    a = [t.art_a["id"]] + [neuer_artikel(w, ids["hms"], t.lager_a, serial_no=f"SA-{n}")["id"] for n in (1, 2)]
    weg = neuer_artikel(w, ids["hms"], t.lager_a, serial_no="SA-9")["id"]
    sperren(t.k["pruefer"], weg, "verlust")  # seit Schritt 28: ohne Prüfung nur nach Verlust aussondern
    assert w.post(f"{API}/artikel/{weg}/aussondern", json={"grund": "irreparabel"}).status_code == 200
    eintraege = zeilen(app, "SELECT COUNT(*) AS n FROM mat_audit")[0]["n"]

    def stand():
        return [zugeordnet(app, i) for i in a + [t.art_b["id"]]]
    r = w.post(SAMMEL, json={"ids": [a[0], str(a[1]), float(a[2])], "user_id": person})
    assert r.status_code == 200 and r.json == {"geaendert": 3}, r.get_json()
    assert stand() == [person, person, person, None]
    assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_audit")[0]["n"] == eintraege + 3
    # Noch einmal: nichts zu tun. Doppelte Kennungen zählen einmal.
    assert w.post(SAMMEL, json={"ids": [a[0], a[0]], "user_id": person}).json == {"geaendert": 0}
    # Ganz oder gar nicht: fremd wie unbekannt, ausgesondert 409 – nichts geändert.
    unbekannt = w.post(SAMMEL, json={"ids": [a[0], 999999], "user_id": None})
    assert unbekannt.status_code == 404 and unbekannt.json["error"] == "Artikel nicht gefunden.", unbekannt.get_json()
    for fremd in (t.art_b["id"], str(t.art_b["id"]), float(t.art_b["id"])):
        gleich_wie_unbekannt(w.post(SAMMEL, json={"ids": [a[0], fremd], "user_id": None}), unbekannt)
    r = w.post(SAMMEL, json={"ids": [a[0], weg], "user_id": t.wart_b_id})
    assert r.status_code == 409, r.get_json()
    assert stand() == [person, person, person, None]
    # Ein fremder Artikel antwortet 404, auch wenn die Person nicht taugt – erst die Artikel, dann die Person.
    gleich_wie_unbekannt(w.post(SAMMEL, json={"ids": [t.art_b["id"]], "user_id": 999999}), unbekannt)
    r = w.post(SAMMEL, json={"ids": [a[0]], "user_id": 999999})
    assert r.status_code == 404 and r.json["error"] == "Konto nicht gefunden.", r.get_json()
    # Eingaben: leer, zu viele, keine Liste, Unsinn.
    for falsch in ({"user_id": None}, {"ids": [], "user_id": None}, {"ids": list(range(1, 502)), "user_id": None},
                   {"ids": a[0], "user_id": None}, {"ids": ["abc"], "user_id": None}, {"ids": [a[0]]}):
        assert w.post(SAMMEL, json=falsch).status_code == 400, falsch
    # Rechte: wer nirgends verwaltet 403; wer B verwaltet, sieht A nicht (404); ohne Modulzugang 403.
    r = t.k["fuehrung"].post(SAMMEL, json={"ids": [a[0]], "user_id": None})
    assert r.status_code == 403 and r.json["error"], r.get_json()
    gleich_wie_unbekannt(t.wart_b.post(SAMMEL, json={"ids": [a[0]], "user_id": None}),
                         t.wart_b.post(SAMMEL, json={"ids": [999999], "user_id": None}))
    assert t.k["nutzer"].post(SAMMEL, json={"ids": [a[0]], "user_id": None}).status_code == 403
    assert stand() == [person, person, person, None]
    # An eine Person aus der anderen Gliederung zuordnen geht (jedes aktive Konto mit Namen) – und lösen.
    assert w.post(SAMMEL, json={"ids": a[:2], "user_id": t.wart_b_id}).json == {"geaendert": 2}
    assert w.post(SAMMEL, json={"ids": a, "user_id": None}).json == {"geaendert": 3}
    assert stand() == [None, None, None, None]
    e = zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'item' AND action IN ('zugeordnet', 'zuordnung_geloest') "
                    "ORDER BY id")
    assert len(e) == 8 and all("Sammel" not in (x["after_json"] or "") + (x["before_json"] or "") for x in e), e


def zugeordnete(t):
    # Herkunft: test_material_zuordnung.py::test_zugeordnete – GET /ordner/<fid>/zugeordnete: Personen mit Zuordnungen im
    # Zweig (über die Heimat, also auch gesperrte Artikel im Systemordner), je mit Zahl und „aktiv“ – nur mit Grundrecht:
    # Prüfsicht 403, Fremdes 404 wie Unbekanntes.
    app, w, ids = t.app, t.wart_a, t.ids
    _, eins = neues_konto(app, "eins@example.org", name="Anna Eins")
    _, zwei = neues_konto(app, "zwei@example.org", name="Bert Zwei")
    fach = ordner(w, t.lager_a, "Fach")
    a_fach = neuer_artikel(w, ids["hms"], fach, serial_no="ZG-1")["id"]
    a_gesperrt = neuer_artikel(w, ids["hms"], t.lager_a, serial_no="ZG-2")["id"]
    a_halle = neuer_artikel(w, ids["hms"], ordner(w, t.a, "Halle"), serial_no="ZG-3")["id"]
    for iid, uid in ((t.art_a["id"], eins), (a_fach, eins), (a_gesperrt, zwei), (a_halle, zwei)):
        assert w.put(ZU.format(iid), json={"user_id": uid}).status_code == 200
    assert t.wart_b.put(ZU.format(t.art_b["id"]), json={"user_id": eins}).status_code == 200
    sperren(t.k["pruefer"], a_gesperrt)                      # liegt jetzt in „Gesperrt“, Heimat bleibt das Lager
    r = w.get(f"{API}/ordner/{t.lager_a}/zugeordnete")
    assert r.status_code == 200, r.get_json()
    assert r.json["zugeordnete"] == [{"id": eins, "name": "Anna Eins", "anzahl": 2, "aktiv": True},
                                     {"id": zwei, "name": "Bert Zwei", "anzahl": 1, "aktiv": True}], r.json
    assert [(x["id"], x["anzahl"]) for x in w.get(f"{API}/ordner/{t.a}/zugeordnete").json["zugeordnete"]] \
        == [(eins, 2), (zwei, 2)]
    assert w.get(f"{API}/ordner/{fach}/zugeordnete").json["zugeordnete"][0]["anzahl"] == 1
    # In B nur die eigene Zuordnung von B – die Zuordnung an „eins“ aus A zählt dort nicht mit.
    assert t.wart_b.get(f"{API}/ordner/{t.b}/zugeordnete").json["zugeordnete"] == [
        {"id": eins, "name": "Anna Eins", "anzahl": 1, "aktiv": True}]
    # Deaktiviert: steht weiter da, mit aktiv false.
    assert t.adm.put(f"/api/admin/users/{zwei}", json={"active": False}).status_code == 200
    assert w.get(f"{API}/ordner/{t.a}/zugeordnete").json["zugeordnete"][1]["aktiv"] is False
    # Rechte: Führungskraft liest (Grundrecht), die Prüfsicht nicht, Fremdes wie Unbekanntes.
    assert t.k["fuehrung"].get(f"{API}/ordner/{t.lager_a}/zugeordnete").status_code == 200
    ext, ext_id = neues_konto(app, "extern@example.org", name="Externer Prüfer", mat_pruefer=True,
                              urkundennummer="1012-8001")
    freigeben(t.adm, t.lager_a, ext_id, "pruefen")
    r = ext.get(f"{API}/ordner/{t.lager_a}/zugeordnete")
    assert r.status_code == 403 and "Prüffreigabe allein" in r.json["error"], r.get_json()
    gleich_wie_unbekannt(w.get(f"{API}/ordner/{t.lager_b}/zugeordnete"), w.get(f"{API}/ordner/999999/zugeordnete"))
    gleich_wie_unbekannt(ext.get(f"{API}/ordner/{t.a}/zugeordnete"), ext.get(f"{API}/ordner/999999/zugeordnete"))
    assert t.k["nutzer"].get(f"{API}/ordner/{t.a}/zugeordnete").status_code == 403

if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print(json.dumps({"ergebnis": "Alle Tests zum Bestand (Artikel, Ordner, Nummern, Suche, Zuordnung) bestanden."}, ensure_ascii=False))
