"""Prüfdurchgänge (app/material/services/durchgang.py und die Routen /api/material/durchgaenge…, /materialablage/durchgang…,
/materialablage/durchgaenge):  python tests/test_mat_durchgang.py  oder  pytest tests/test_mat_durchgang.py

Schnittstelle und gerenderte Seiten über den Test-Client, nach Verhalten gegliedert:
  1. Eröffnen, Reservieren, Ausnehmen, Abschließen, Löschen
  2. Artikel aufnehmen (Wunsch vom 29.11.2026)
  3. Abbrechen
  4. Sammelprotokoll
  5. Sets: Set-Protokolle beim Abschluss, zweistufiger und gleichzeitiger Abschluss, Rechte und ZIP
  6. Verschieben und Gliederungstrennung
  7. Abgeschlossene Prüfdurchgänge (Archiv, Wunsch vom 27.10.2026)
Die Abläufe im Browser stehen in test_mat_durchgang_browser.py. Herkunft je Test als Kommentar (alte Datei/Befund/Wunsch).
Alle Namen, Nummern und Gründe sind Platzhalter."""
import csv
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
import zipfile
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (API, H, _flach, anmelden, ausnehmen, durchgang, festschreiben, freigeben,  # noqa: E402
                      gleich_wie_unbekannt, gliederung, heute, katalog_grund, konto, neuer_artikel, neues_konto,
                      ohne_post, ordner, pdf_seiten, pdf_text, protokoll_zeile, pruef_formulare, pruefung_festschreiben,
                      roh, sets_abgeschlossen, sets_aufbau, starten, uhr, umgebung, unterschreiben, welt, zeilen,
                      zwei_gliederungen, zweiter_pruefer)

abschluss = festschreiben


# --- 1. Eröffnen, Reservieren, Ausnehmen, Abschließen, Löschen ----------------------------------------------------------

def test_ablauf():
    # Herkunft: test_material.py::test_durchgang (Lieferung 2).
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        p2 = zweiter_pruefer(app, k["adm"])
        gid, system = gliederung(w)
        fahrzeug = ordner(w, gid, "Fahrzeug", "fahrzeug")
        a = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="A")
        b = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="B")
        c = neuer_artikel(w, ids["hms"], gid, serial_no="C")
        # Eröffnen: Materialwart oder Prüfer (und die Material-Verwaltung) – nicht Führungskraft oder Nutzer.
        for x in (k["fuehrung"], k["nutzer"]):
            assert x.post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Jahresprüfung"}).status_code == 403
        assert w.post(f"{API}/durchgaenge", json={"folder_id": gid}).status_code == 400
        assert w.post(f"{API}/durchgaenge", json={"folder_id": system["gesperrt"], "titel": "x"}).status_code == 409
        r = w.post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Jahresprüfung 2027"})
        assert r.status_code == 201, r.get_json()
        rid = r.json["durchgang"]["id"]
        assert r.json["durchgang"]["zaehlung"] == {"gesamt": 3, "offen": 3, "in_pruefung": 0, "erledigt": 0, "ausgenommen": 0}
        # Ein Artikel steht höchstens in einem offenen Durchgang.
        r = p1.post(f"{API}/durchgaenge", json={"folder_id": fahrzeug, "titel": "Fahrzeugcheck"})
        assert r.status_code == 409 and "Jahresprüfung 2027" in r.json["error"], r.get_json()
        # Wer einen Artikel öffnet, reserviert ihn; die anderen sehen „in Prüfung bei …“.
        r = starten(p1, a["id"], durchgang_id=rid)
        assert r.status_code == 201 and r.json["pruefung"]["round_id"] == rid
        pid_a = r.json["pruefung"]["id"]
        r = starten(p2, a["id"], durchgang_id=rid)
        assert r.status_code == 409 and "In Prüfung bei pruefer" in r.json["error"], r.get_json()
        d = k["fuehrung"].get(f"{API}/durchgaenge/{rid}").json["durchgang"]
        zeile = {x["id"]: x for x in d["artikel"]}
        assert zeile[a["id"]]["zustand"] == "in_pruefung" and zeile[a["id"]]["entwurf"]["pruefer"] == "pruefer"
        assert d["zaehlung"]["in_pruefung"] == 1 and not d["abschliessbar"]
        # Abschließen geht erst, wenn alles geprüft oder ausgenommen ist.
        r = w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={})
        assert r.status_code == 409 and "offen" in r.json["error"], r.get_json()
        # Eine liegen gebliebene Reservierung hebt der Materialwart auf – nicht die andere Prüferin, nicht die Führungskraft.
        assert p2.delete(f"{API}/pruefungen/{pid_a}", headers=H).status_code == 403
        assert k["fuehrung"].delete(f"{API}/pruefungen/{pid_a}", headers=H).status_code == 403
        assert w.delete(f"{API}/pruefungen/{pid_a}", headers=H).status_code == 200
        journal_a = w.get(f"{API}/artikel/{a['id']}").json["artikel"]["journal"]
        assert any(e["action"] == "reservierung_freigegeben" for e in journal_a)
        r = starten(p2, a["id"], durchgang_id=rid)
        assert r.status_code == 201, r.get_json()
        assert abschluss(p2, r.json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
        # Ausnehmen braucht einen Grund; ein geprüfter Artikel lässt sich nicht mehr ausnehmen.
        aus = f"{API}/durchgaenge/{rid}/ausnehmen"
        assert w.post(aus, json={"item_id": b["id"]}).status_code == 400
        assert w.post(aus, json={"item_id": a["id"], "grund": "x"}).status_code == 409
        assert k["fuehrung"].post(aus, json={"item_id": b["id"], "grund": "x"}).status_code == 403
        assert w.post(aus, json={"item_id": b["id"], "grund": "nicht auffindbar"}).status_code == 200
        # Ausgenommen heißt: nicht in diesem Durchgang prüfen – bis er wieder einbezogen ist.
        assert starten(p1, b["id"], durchgang_id=rid).status_code == 409
        assert w.post(f"{API}/durchgaenge/{rid}/einbeziehen", json={"item_id": b["id"]}).status_code == 200
        assert w.post(aus, json={"item_id": b["id"], "grund": "nicht auffindbar"}).status_code == 200
        # Ohne Angabe des Durchgangs ordnet das System eine Prüfung dem offenen Durchgang des Artikels zu.
        r = starten(p1, c["id"])
        assert r.json["pruefung"]["round_id"] == rid, r.get_json()
        pid_c = r.json["pruefung"]["id"]
        d = w.get(f"{API}/durchgaenge/{rid}").json["durchgang"]
        assert d["zaehlung"] == {"gesamt": 3, "offen": 0, "in_pruefung": 1, "erledigt": 1, "ausgenommen": 1}
        assert w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={}).status_code == 409
        assert abschluss(p1, pid_c, ergebnis="einsatzbereit").status_code == 200
        d = w.get(f"{API}/durchgaenge/{rid}").json["durchgang"]
        assert d["abschliessbar"] and {x["name"] for x in d["pruefer"]} == {"pruefer", "Prüferin Zwei"}
        assert {x["urkunde"] for x in d["pruefer"]} == {"1012-4711", "1012-4712"}
        assert not d["loeschbar"]
        r = p1.post(f"{API}/durchgaenge/{rid}/abschliessen", json={})
        assert r.status_code == 200 and not r.json["durchgang"]["offen"], r.get_json()
        assert w.post(aus, json={"item_id": a["id"], "grund": "x"}).status_code == 409
        # Danach ist der Weg frei für den nächsten Durchgang; ein leerer lässt sich wieder löschen.
        r = p1.post(f"{API}/durchgaenge", json={"folder_id": fahrzeug, "titel": "Nachprüfung"})
        assert r.status_code == 201, r.get_json()
        rid2 = r.json["durchgang"]["id"]
        assert r.json["durchgang"]["zaehlung"]["gesamt"] == 2
        assert {x["id"] for x in w.get(f"{API}/durchgaenge").json["durchgaenge"]} == {rid, rid2}
        assert w.delete(f"{API}/durchgaenge/{rid2}", headers=H).status_code == 200
        assert w.get(f"{API}/durchgaenge/{rid2}").status_code == 404
        assert w.delete(f"{API}/durchgaenge/{rid}", headers=H).status_code == 409
        assert k["fuehrung"].get(f"/materialablage/durchgang/{rid}").status_code == 200
        # Wird ein Artikel eines offenen Durchgangs ausgesondert, nimmt das System ihn mit Grund heraus.
        rid3 = durchgang(w, fahrzeug, "Dritter")
        assert p1.post(f"{API}/artikel/{b['id']}/sperren", json={"grund": "verlust"}).status_code == 200
        assert w.post(f"{API}/artikel/{b['id']}/aussondern", json={"grund": "verlust"}).status_code == 200
        d = w.get(f"{API}/durchgaenge/{rid3}").json["durchgang"]
        zeile = {x["id"]: x for x in d["artikel"]}
        assert zeile[b["id"]]["zustand"] == "ausgenommen" and "ausgesondert" in zeile[b["id"]]["ausnahme"]["grund"]
    print("Ablauf bestanden.")


def test_kennung_einbeziehen_berichtigung():
    """Ein gelöschter Durchgang gibt seine Kennung nicht weiter; „Wieder einbeziehen“ übernimmt eine Prüfung, die begann,
    während der Artikel ausgenommen war; ein neuer Durchgang übernimmt keinen offenen Berichtigungsentwurf; eine im
    Durchgang berichtigte Prüfung zählt bei den Prüfern nur einmal."""
    # Herkunft: test_material.py::test_review_lieferung2_robust (Review Lieferung 2) und ::test_review_lieferung3
    # (Befunde 2 und 3) – dort bleiben die übrigen Befunde.
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        w, p1 = t.w, t.p
        lager = ordner(w, t.gid, "Lager")
        b = neuer_artikel(w, t.ids["hms"], lager, serial_no="B")
        r1 = durchgang(w, lager, "eins")
        assert w.delete(f"{API}/durchgaenge/{r1}", headers=H).status_code == 200
        r2 = durchgang(w, lager, "zwei")
        assert r2 > r1, (r1, r2)
        assert w.delete(f"{API}/durchgaenge/{r2}", headers=H).status_code == 200
        # Wieder einbeziehen: Die Prüfung, die während der Ausnahme begann, zählt danach hier.
        rid = durchgang(w, lager, "drei")
        assert w.post(f"{API}/durchgaenge/{rid}/ausnehmen", json={"item_id": b["id"], "grund": "verliehen"}).status_code == 200
        pr = starten(p1, b["id"]).json["pruefung"]
        assert pr["round_id"] is None
        assert w.post(f"{API}/durchgaenge/{rid}/einbeziehen", json={"item_id": b["id"]}).status_code == 200
        assert abschluss(p1, pr["id"], ergebnis="einsatzbereit").status_code == 200
        zeilen_ = {x["id"]: x for x in w.get(f"{API}/durchgaenge/{rid}").json["durchgang"]["artikel"]}
        assert zeilen_[b["id"]]["zustand"] == "erledigt", zeilen_[b["id"]]
        assert w.post(f"{API}/durchgaenge/{rid}/abbrechen", json={}).status_code == 200
        # Ein neuer Durchgang übernimmt keinen offenen Berichtigungsentwurf.
        gid = t.gid
        x = neuer_artikel(w, t.ids["hms"], gid)
        pid = pruefung_festschreiben(p1, x["id"])
        ber = p1.post(f"{API}/pruefungen/{pid}/berichtigen", json={"grund": "Tippfehler"}).json["pruefung"]
        rid = durchgang(w, gid, "Jahresprüfung")
        assert p1.get(f"{API}/pruefungen/{ber['id']}").json["pruefung"]["round_id"] is None
        assert festschreiben(p1, ber["id"], ergebnis="einsatzbereit").status_code == 200
        zeile = [z for z in w.get(f"{API}/durchgaenge/{rid}").json["durchgang"]["artikel"] if z["id"] == x["id"]][0]
        assert zeile["zustand"] == "offen", zeile
        assert w.post(f"{API}/durchgaenge/{rid}/abbrechen", json={}).json["durchgang"] is None
        # Eine im Durchgang berichtigte Prüfung zählt bei den Prüfern nur einmal.
        c = neuer_artikel(w, t.ids["hms"], gid)
        rid = durchgang(w, gid, "Zählung")
        pid = pruefung_festschreiben(p1, c["id"], rid)
        ber = p1.post(f"{API}/pruefungen/{pid}/berichtigen", json={"grund": "Tippfehler"}).json["pruefung"]
        assert ber["round_id"] == rid
        assert festschreiben(p1, ber["id"], ergebnis="einsatzbereit").status_code == 200
        d = w.get(f"{API}/durchgaenge/{rid}").json["durchgang"]
        assert [z["anzahl"] for z in d["pruefer"]] == [1], d["pruefer"]
    print("Kennung, Einbeziehen und Berichtigung bestanden.")


# --- 2. Artikel aufnehmen -----------------------------------------------------------------------------------------------

def test_aufnehmen():
    """Nur Artikel aus dem Ordner des Durchgangs und darunter, die nicht darin stehen; alle oder keiner; ein offener
    Entwurf zählt danach im Durchgang; Rechte wie beim Ausnehmen."""
    # Herkunft: test_material_durchgang_aufnehmen.py::test_aufnehmen_api (Wunsch vom 29.11.2026, Nr. 1).
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, k, w, p1, ids = t.app, t.k, t.w, t.p, t.ids
        fahrzeug = ordner(w, t.gid, "Fahrzeug Platzhalter", "fahrzeug")
        lager = ordner(w, t.gid, "Lager Platzhalter")
        a = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="PH-A")["id"]
        b = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="PH-B")["id"]
        r = w.post(f"{API}/durchgaenge", json={"folder_id": fahrzeug, "titel": "Fahrzeugcheck"})
        assert r.status_code == 201, r.get_json()
        rid = r.json["durchgang"]["id"]
        assert r.json["durchgang"]["zaehlung"]["gesamt"] == 2
        url = f"{API}/durchgaenge/{rid}"

        def aufnehmen(c, item_ids):
            return c.post(f"{url}/aufnehmen", json={"item_ids": item_ids})

        def lesen(c=w):
            return c.get(url).json["durchgang"]

        # Nach der Eröffnung dazugekommen: neu angelegt und hineinverschoben. Außerhalb bleibt außerhalb.
        neu = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="PH-N")["id"]
        rein = neuer_artikel(w, ids["hms"], lager, serial_no="PH-R")["id"]
        draussen = neuer_artikel(w, ids["hms"], lager, serial_no="PH-D")["id"]
        assert w.post(f"{API}/artikel/verschieben", json={"ids": [rein], "folder_id": fahrzeug}).status_code == 200
        # Ein Entwurf, begonnen vor dem Aufnehmen, zählt noch in keinem Durchgang.
        r = starten(p1, neu)
        assert r.status_code == 201 and r.json["pruefung"]["round_id"] is None, r.get_json()
        pid_neu = r.json["pruefung"]["id"]
        d = lesen()
        assert d["aufnehmbar"] == 2 and d["zaehlung"]["gesamt"] == 2, (d["aufnehmbar"], d["zaehlung"])
        kand = {x["id"]: x for x in w.get(f"{url}/kandidaten").json["artikel"]}
        assert set(kand) == {neu, rein}, sorted(kand)
        assert kand[neu]["entwurf"]["pruefer"] == "pruefer" and kand[rein]["entwurf"] is None
        assert kand[neu]["inventory_no"] and kand[neu]["pfad"]
        # Rechte wie beim Ausnehmen: Führungskraft (nur lesen) und Nutzer ohne Stufe nicht; die Zahl sehen sie als 0.
        for x in (k["fuehrung"], k["nutzer"]):
            assert x.get(f"{url}/kandidaten").status_code in (403, 404)
            assert aufnehmen(x, [neu]).status_code in (403, 404)
        assert lesen(k["fuehrung"])["aufnehmbar"] == 0
        # Eingaben
        assert aufnehmen(w, []).status_code == 400
        assert w.post(f"{url}/aufnehmen", json={}).status_code == 400
        assert aufnehmen(w, ["x"]).status_code == 400
        assert aufnehmen(w, [10 ** 9]).status_code == 404
        # Alle oder keiner: Ein Artikel von außerhalb lässt nichts aufnehmen.
        r = aufnehmen(w, [neu, draussen])
        assert r.status_code == 409 and "nicht im Bereich dieses Durchgangs" in r.json["error"], r.get_json()
        assert lesen()["zaehlung"]["gesamt"] == 2
        r = aufnehmen(w, [a])
        assert r.status_code == 409 and "steht schon im Durchgang." in r.json["error"], r.get_json()
        assert w.post(f"{url}/ausnehmen", json={"item_id": b, "grund": "Platzhalter"}).status_code == 200
        r = aufnehmen(w, [b])
        assert r.status_code == 409 and "„Einbeziehen“" in r.json["error"], r.get_json()
        # Der Prüfer nimmt auf; doppelt genannt zählt einmal. Der Entwurf zählt jetzt im Durchgang.
        r = aufnehmen(p1, [neu, rein, neu])
        assert r.status_code == 200 and r.json["aufgenommen"] == 2, r.get_json()
        d = lesen()
        assert d["aufnehmbar"] == 0 and d["zaehlung"]["gesamt"] == 4 and d["zaehlung"]["in_pruefung"] == 1, d["zaehlung"]
        zeilen_ = {x["id"]: x for x in d["artikel"]}
        assert zeilen_[neu]["zustand"] == "in_pruefung" and zeilen_[rein]["zustand"] == "offen"
        assert zeilen(app, "SELECT round_id FROM mat_inspection WHERE id = ?", (pid_neu,))[0]["round_id"] == rid
        journal = zeilen(app, "SELECT after_json FROM mat_audit WHERE entity = 'round' AND entity_id = ? "
                              "AND action = 'aufgenommen' ORDER BY id", (rid,))
        assert [json.loads(j["after_json"])["item_id"] for j in journal] == [neu, rein], journal
        assert aufnehmen(w, [neu]).status_code == 409
        # Ein Artikel, der in einem anderen offenen Durchgang zu prüfen ist, wird nicht angeboten und nicht aufgenommen.
        fach = ordner(w, fahrzeug, "Fach Platzhalter")
        h = neuer_artikel(w, ids["hms"], fach, serial_no="PH-H")["id"]
        rid2 = durchgang(p1, fach, "Fach")
        assert lesen()["aufnehmbar"] == 0 and w.get(f"{url}/kandidaten").json["artikel"] == []
        r = aufnehmen(w, [h])
        assert r.status_code == 409 and "„Fach“" in r.json["error"], r.get_json()
        assert w.delete(f"{API}/durchgaenge/{rid2}", headers=H).status_code == 200
        assert lesen()["aufnehmbar"] == 1
        # Abschließen erst, wenn auch die Aufgenommenen geprüft oder ausgenommen sind.
        assert abschluss(p1, pid_neu, ergebnis="einsatzbereit").status_code == 200
        pruefung_festschreiben(p1, a, rid)
        assert not lesen()["abschliessbar"]
        assert w.post(f"{url}/ausnehmen", json={"item_id": rein, "grund": "Platzhalter"}).status_code == 200
        assert lesen()["abschliessbar"]
        r = w.post(f"{url}/abschliessen", json={})
        assert r.status_code == 200, r.get_json()
        zeilen_ = {x["id"]: x for x in lesen()["artikel"]}
        assert zeilen_[neu]["zustand"] == "erledigt" and zeilen_[rein]["zustand"] == "ausgenommen"
        # Geschlossen: nichts mehr aufnehmen, keine Zahl mehr.
        assert lesen()["aufnehmbar"] == 0
        assert aufnehmen(w, [h]).status_code == 409 and w.get(f"{url}/kandidaten").status_code == 409
    print("Aufnehmen bestanden.")


# --- 3. Abbrechen -------------------------------------------------------------------------------------------------------

def test_abbrechen():
    """Ein Durchgang lässt sich vorzeitig beenden: Ohne Abgeschlossenes verschwindet er, sonst endet er als
    „abgebrochen“. Offene Prüfungen darin laufen als einzelne Prüfungen weiter."""
    # Herkunft: test_material.py::test_durchgang_abbrechen (Lieferung 2).
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, k, w, p1, gid = t.app, t.k, t.w, t.p, t.gid
        a, b, c = (neuer_artikel(w, t.ids["hms"], gid, serial_no=s) for s in "ABC")
        # Nur ein Entwurf darin: Abbrechen entfernt den Durchgang, der Entwurf läuft einzeln weiter.
        rid = durchgang(w, gid, "Versehen")
        pid_a = starten(p1, a["id"], durchgang_id=rid).json["pruefung"]["id"]
        for x in (k["fuehrung"], k["nutzer"]):          # die Material-Verwaltung dürfte (verwaltet überall)
            assert x.post(f"{API}/durchgaenge/{rid}/abbrechen", json={}).status_code == 403
        r = w.post(f"{API}/durchgaenge/{rid}/abbrechen", json={})
        assert r.status_code == 200 and r.json["durchgang"] is None, r.get_json()
        assert w.get(f"{API}/durchgaenge/{rid}").status_code == 404
        assert p1.get(f"{API}/pruefungen/{pid_a}").json["pruefung"]["round_id"] is None
        # Mit Geprüftem endet er als abgebrochen: Geprüftes bleibt, der Rest steht darin als nicht geprüft.
        rid = durchgang(w, gid, "Jahresprüfung")
        assert p1.get(f"{API}/pruefungen/{pid_a}").json["pruefung"]["round_id"] == rid   # übernommen
        pruefung_festschreiben(p1, b["id"], rid)
        r = p1.post(f"{API}/durchgaenge/{rid}/abbrechen", json={})
        assert r.status_code == 200, r.get_json()
        d = r.json["durchgang"]
        assert not d["offen"] and d["abgebrochen"] and d["zaehlung"] == {
            "gesamt": 3, "offen": 0, "in_pruefung": 0, "erledigt": 1, "ausgenommen": 0, "nicht_geprueft": 2}, d
        zustand = {x["id"]: x["zustand"] for x in w.get(f"{API}/durchgaenge/{rid}").json["durchgang"]["artikel"]}
        assert zustand == {a["id"]: "nicht_geprueft", b["id"]: "erledigt", c["id"]: "nicht_geprueft"}, zustand
        # Der Entwurf ist wieder eine einzelne Prüfung: abschließbar, zählt aber nicht mehr zum Durchgang.
        assert p1.get(f"{API}/pruefungen/{pid_a}").json["pruefung"]["round_id"] is None
        assert abschluss(p1, pid_a, ergebnis="einsatzbereit").status_code == 200
        d = w.get(f"{API}/durchgaenge/{rid}").json["durchgang"]
        assert d["zaehlung"]["erledigt"] == 1 and d["zaehlung"]["nicht_geprueft"] == 2, d["zaehlung"]
        # Vorbei ist vorbei; ein normal abgeschlossener Durchgang heißt weiter nicht „abgebrochen“.
        assert w.post(f"{API}/durchgaenge/{rid}/abbrechen", json={}).status_code == 409
        assert w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={}).status_code == 409
        assert w.post(f"{API}/durchgaenge/{rid}/ausnehmen", json={"item_id": c["id"], "grund": "x"}).status_code == 409
        aktionen = [x["action"] for x in zeilen(app, "SELECT action FROM mat_audit WHERE entity = 'round' AND entity_id = ? "
                                                     "ORDER BY id", (rid,))]
        entwurf = [x["action"] for x in zeilen(app, "SELECT action FROM mat_audit WHERE entity = 'inspection' "
                                                    "AND entity_id = ? ORDER BY id", (pid_a,))]
        # Seit Lieferung 3 bekommt auch ein abgebrochener Durchgang sein Sammelprotokoll („festgeschrieben“).
        assert aktionen[0] == "eroeffnet" and aktionen[-2:] == ["abgebrochen", "festgeschrieben"], aktionen
        assert entwurf.count("geaendert") == 2, entwurf
        rid2 = durchgang(w, gid, "Neu")
        for x in (a, b, c):
            pruefung_festschreiben(p1, x["id"], rid2)
        d = w.post(f"{API}/durchgaenge/{rid2}/abschliessen", json={}).json["durchgang"]
        assert not d["offen"] and not d["abgebrochen"] and d["zaehlung"]["nicht_geprueft"] == 0, d
    print("Abbrechen bestanden.")


# --- 4. Sammelprotokoll -------------------------------------------------------------------------------------------------

def test_sammelprotokoll():
    """Abschluss eines Durchgangs: Sammelprotokoll mit allen Artikeln, Ausnahmen, Prüfern samt Urkundennummer und den
    Einzelprotokollen; danach ist der Durchgang unveränderlich. Auch ein Abbruch bekommt eins."""
    # Herkunft: test_material.py::test_sammelprotokoll (Lieferung 3).
    with tempfile.TemporaryDirectory() as tmp:
        t = welt(tmp)
        app, k, w, p1, gid = t.app, t.k, t.w, t.p, t.gid
        p2 = zweiter_pruefer(app, t.adm)
        artikel = [neuer_artikel(w, t.ids["hms"], gid) for _ in range(3)]
        rid = durchgang(w, gid, "Jahresprüfung Test")
        einzel = [protokoll_zeile(app, pruefung_festschreiben(c, x["id"], rid))
                  for c, x in ((p1, artikel[0]), (p2, artikel[1]))]
        ausnehmen(w, rid, artikel[2]["id"], "nicht auffindbar")
        r = w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={})
        assert r.status_code == 200, r.get_json()
        d = r.json["durchgang"]
        jahr = heute().year
        assert d["protokoll"]["id"] == f"S-{jahr}-{rid:06d}" and d["protokoll"]["url"] == f"/materialablage/durchgang/{rid}/sammelprotokoll"
        zeile = protokoll_zeile(app, rid=rid)
        seiten = pdf_seiten(os.path.join(tmp, zeile["pdf_path"]))
        stempel = f"SHA-256 (erste {zeile['pdf_hashed_bytes']} Bytes): {zeile['pdf_sha256']}"
        assert all(stempel in _flach(s) for s in seiten)
        text = _flach(" ".join(seiten))
        for x in artikel:
            assert x["inventory_no"] in text, x["inventory_no"]
        for e in einzel:
            assert e["protocol_id"] in text and e["file_sha256"] in text.replace(" ", ""), e["protocol_id"]
        assert "pruefer" in text and "1012-4711" in text and "Prüferin Zwei" in text and "1012-4712" in text
        assert "nicht auffindbar" in text and "Jahresprüfung Test" in text
        r = k["fuehrung"].get(f"/materialablage/durchgang/{rid}/sammelprotokoll")
        assert r.status_code == 200 and r.mimetype == "application/pdf"
        # Abgeschlossen heißt unveränderlich – auch in der Datenbank.
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        for befehl in (f"UPDATE mat_round SET title = 'x' WHERE id = {rid}", f"DELETE FROM mat_round WHERE id = {rid}",
                       f"DELETE FROM mat_round_item WHERE round_id = {rid}",
                       f"UPDATE mat_round_item SET excluded_reason = 'y' WHERE round_id = {rid}"):
            try:
                conn.execute(befehl)
                raise AssertionError("abgeschlossenen Durchgang geändert: " + befehl)
            except sqlite3.IntegrityError as exc:
                assert "unveränderlich" in str(exc), exc
        conn.close()
        # Ein abgebrochener Durchgang: Sammelprotokoll mit „nicht geprüft“.
        rid2 = durchgang(w, gid, "Abbruch Test")
        pruefung_festschreiben(p1, artikel[0]["id"], rid2)
        r = w.post(f"{API}/durchgaenge/{rid2}/abbrechen", json={})
        assert r.status_code == 200 and r.json["durchgang"]["protokoll"]["id"] == f"S-{jahr}-{rid2:06d}", r.get_json()
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, rid=rid2)["pdf_path"]))))
        assert "abgebrochen" in text and "nicht geprüft" in text, text[:800]
    print("Sammelprotokoll bestanden.")


# --- 5. Sets ------------------------------------------------------------------------------------------------------------

def _set_zeilen(t, rid):
    return {z["folder_id"]: z for z in zeilen(t.app, "SELECT * FROM mat_round_setprotokoll WHERE round_id = ? ORDER BY id",
                                               (rid,))}


def _datei(t, rel):
    with open(os.path.join(t.app.config["DATA_DIR"], rel), "rb") as fh:
        return fh.read()


def test_set_als_durchgang_abbruch_und_fehler():
    """Ein Durchgang für Set A: S + T(B) (A selbst hat sein Sammelprotokoll). Abbruch: kein T. Fehler beim Rendern eines
    T: nichts festgeschrieben, keine neue Datei."""
    # Herkunft: test_material_setprotokolle.py (Schritt 27, Wunsch vom 25.10.2026, F2 b).
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = sets_aufbau(tmp)
        rid = durchgang(t.w, t.a, "Platzhalter Set A")
        for x in (t.a1, t.a2, t.b1):
            pruefung_festschreiben(t.p, x["id"], rid)
        ausnehmen(t.w, rid, t.a3["id"])
        ausnehmen(t.w, rid, t.a4["id"])
        assert t.w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={}).status_code == 200
        assert set(_set_zeilen(t, rid)) == {t.b}
        # Abbruch nach einer Prüfung in C: das Sammelprotokoll ja, ein Set-Protokoll nicht (F2 b).
        rid2 = durchgang(t.w, t.g, "Platzhalter Abbruch")
        pruefung_festschreiben(t.p, t.c1["id"], rid2)
        r = t.w.post(f"{API}/durchgaenge/{rid2}/abbrechen", json={})
        assert r.status_code == 200 and r.json["durchgang"]["protokoll"], r.get_json()
        assert _set_zeilen(t, rid2) == {} and r.json["durchgang"]["set_protokolle"] == []
        haupt = pdf_text(t.w.get(f"/materialablage/durchgang/{rid2}/sammelprotokoll").data)
        assert "kein Set-Protokoll (Durchgang abgebrochen)" in haupt
        # Fehler beim Rendern eines Set-Protokolls.
        rid4 = durchgang(t.w, t.lager, "Platzhalter Lager")
        pruefung_festschreiben(t.p, t.l1["id"], rid4)
        pruefung_festschreiben(t.p, t.d1["id"], rid4)
        from app.material.services import pdf
        echt = pdf.rendern

        def kaputt(vorlage, daten):
            if vorlage == "setprotokoll":
                raise RuntimeError("Platzhalter-Fehler")
            return echt(vorlage, daten)
        ablage = os.path.join(tmp, "pdf", os.listdir(os.path.join(tmp, "pdf"))[0])
        vorher = sorted(os.listdir(ablage))
        pdf.rendern = kaputt
        try:
            r = t.w.post(f"{API}/durchgaenge/{rid4}/abschliessen", json={})
        finally:
            pdf.rendern = echt
        assert r.status_code == 500 and "nichts wurde festgeschrieben" in r.json["error"], r.get_json()
        assert sorted(os.listdir(ablage)) == vorher
        runde = zeilen(t.app, "SELECT closed_on, locked_at FROM mat_round WHERE id = ?", (rid4,))[0]
        assert runde == {"closed_on": None, "locked_at": None} and _set_zeilen(t, rid4) == {}
        assert t.w.post(f"{API}/durchgaenge/{rid4}/abschliessen", json={}).status_code == 200
        assert set(_set_zeilen(t, rid4)) == {t.d}
    print("Set als Durchgang, Abbruch und Fehler bestanden.")


def test_set_protokolle_rechte_und_zip():
    """F4 a: Leser nur am Set A → T(A) und T(B) (B liegt in A) ja, T(C), S und ZIP 404; Leser am Durchgang → alles;
    fremde Gliederung 404; ohne Modul 403. Ordnerseite des Sets: „sammelprotokolle“. ZIP des Durchgangs (F5 a): S, alle
    T, Verzeichnis.csv; Ordner-Export von A mit T(A) und T(B). Die Antwort des Durchgangs nennt die Set-Protokolle."""
    # Herkunft: test_material_setprotokolle.py::test_rechte_ordnerseite_und_zip und (Schnittstelle) ::test_abschluss.
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = sets_abgeschlossen(tmp)
        s = _set_zeilen(t, t.rid)
        assert len(t.antwort["set_protokolle"]) == 3
        d = t.w.get(f"{API}/durchgaenge/{t.rid}").json["durchgang"]
        x = next(x for x in d["set_protokolle"] if x["folder_id"] == t.a)
        assert x["artikel"] == 4 and x["ordner_sichtbar"] is True and x["protokoll"]["id"] == s[t.a]["protocol_id"]
        assert x["protokoll"]["url"] == f"/materialablage/durchgang/{t.rid}/set/{s[t.a]['id']}.pdf"
        url = {fid: f"/materialablage/durchgang/{t.rid}/set/{z['id']}.pdf" for fid, z in s.items()}
        haupt_url, zip_url = f"/materialablage/durchgang/{t.rid}/sammelprotokoll", f"/materialablage/durchgang/{t.rid}/protokolle.zip"
        leser, _ = konto(t.app, "leser_set", [(t.a, "lesen")], name="Leser Set")
        assert leser.get(url[t.a]).status_code == 200 and leser.get(url[t.b]).status_code == 200
        for u in (url[t.c], haupt_url, zip_url, f"/materialablage/durchgang/{t.rid}/set/{s[t.a]['id'] + 99}.pdf",
                  f"/materialablage/durchgang/{t.rid + 1}/set/{s[t.a]['id']}.pdf"):
            assert leser.get(u).status_code == 404, u
        assert leser.get(f"{API}/durchgaenge/{t.rid}").status_code == 404
        f = t.k["fuehrung"]
        for u in list(url.values()) + [haupt_url, zip_url]:
            assert f.get(u).status_code == 200, u
        fremd, _ = konto(t.app, "fremd_set", [(t.g2, "lesen")], name="Fremd")
        for u in list(url.values()) + [zip_url]:
            assert fremd.get(u).status_code == 404, u
        assert t.k["nutzer"].get(url[t.a]).status_code == 403
        # Ordnerseite des Sets A (als Leser): sein Set-Protokoll; ohne Link zum Durchgang.
        o = leser.get(f"{API}/ordner/{t.a}").json["ordner"]
        assert [(x["art"], x["protokoll"]["id"], x["durchgang"]["sichtbar"]) for x in o["sammelprotokolle"]] == \
            [("set", s[t.a]["protocol_id"], False)], o["sammelprotokolle"]
        assert "sammelprotokolle" not in t.w.get(f"{API}/ordner/{t.lager}").json["ordner"]
        # ZIP des Durchgangs.
        r = f.get(zip_url)
        z = zipfile.ZipFile(io.BytesIO(r.data))
        namen = z.namelist()
        assert "Verzeichnis.csv" in namen and len([n for n in namen if n.endswith(".pdf")]) == 4, namen
        verzeichnis = z.read("Verzeichnis.csv").decode("utf-8-sig")
        assert verzeichnis.count(";Set-Protokoll;") == 3 and "unverändert" in verzeichnis
        # Das Set steht in der eigenen Spalte „Set“, nicht unter „Grund“ (Browserprüfung vom 25.10.2026).
        reihen = list(csv.DictReader(io.StringIO(verzeichnis), delimiter=";"))
        t_a = next(x for x in reihen if x["Protokoll-ID"] == s[t.a]["protocol_id"])
        assert t_a["Set"] == "OG Setstadt › Fahrzeug › Rucksack A" and t_a["Grund"] == "" and t_a["Art"] == "Set-Protokoll"
        assert all(x["Set"] == "" for x in reihen if x["Art"] == "Sammelprotokoll")
        assert sorted(n for n in namen if n.endswith(".pdf"))[0].startswith("Sammelprotokolle/")
        assert all(n.startswith("Set-Protokolle/") for n in namen if "/T-" in n)
        kopf = r.headers["Content-Disposition"]
        assert kopf.startswith('attachment; filename="Protokolle_Platzhalter-Durchgang_S-') and "filename*=UTF-8''" in kopf
        # Mit Datum und Uhrzeit des Abrufs, ohne Leerzeichen (UI/UX vor dem Merge, B13).
        assert re.search(r'filename="Protokolle_Platzhalter-Durchgang_S-\d{4}-\d{6}_\d{4}-\d{2}-\d{2}_\d{4}\.zip"', kopf), kopf
        # Ordner-Export von A: T(A) und T(B).
        r = t.w.get(f"/materialablage/export/{t.a}-protokolle.zip")
        z = zipfile.ZipFile(io.BytesIO(r.data))
        texte = " ".join(z.namelist())
        assert s[t.a]["protocol_id"] in texte and s[t.b]["protocol_id"] in texte and s[t.c]["protocol_id"] not in texte
        assert f"Set-Protokolle/{s[t.a]['protocol_id'].split('-')[1]}/{s[t.a]['protocol_id']}.pdf" in z.namelist()
        assert z.read("Verzeichnis.csv").decode("utf-8-sig").count(";Set-Protokoll;") == 2
        ziel = os.environ.get("SETPROTOKOLL_ABLAGE")              # für eine PDF/A-Prüfung von Hand – nur, wenn angegeben
        if ziel:
            with open(ziel + "-T.pdf", "wb") as fh:
                fh.write(f.get(url[t.a]).data)
            with open(ziel + "-S.pdf", "wb") as fh:
                fh.write(f.get(haupt_url).data)
    print("Set-Protokolle: Rechte, Ordnerseite und ZIP bestanden.")


def test_abschluss_zweistufig():
    """Die PDFs entstehen ohne Schreibsperre – während des Renderns schreibt eine andere Verbindung ohne zu warten. Ändert
    sich zwischen Rendern und Festschreiben etwas, das in den Protokollen stünde, wird verworfen und neu gerendert (keine
    Zwischendatei bleibt; die vorab reservierten Nummern des verworfenen Versuchs bleiben eine Lücke – N1); ändert es
    sich jedes Mal, 409 mit verständlicher Meldung und nichts festgeschrieben. verwaiste_beiseite löscht nur alte
    Zwischendateien."""
    # Herkunft: test_material_setprotokolle.py::test_abschluss_zweistufig (Ablauf B2 = Sicherheit 1, Prüfung vom 25.10.2026).
    from app.material.services import durchgang as durchgang_dienst
    from app.material.services import pdf, protokoll
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = sets_aufbau(tmp)
        rid = durchgang(t.w, t.g)
        for x in (t.a1, t.a2, t.b1, t.c1, t.l1):
            pruefung_festschreiben(t.p, x["id"], rid)
        for x in (t.d1, t.a3, t.a4):
            ausnehmen(t.w, rid, x["id"])
        echt_rendern, echt_vorab = pdf.rendern, protokoll.durchgang_rendern
        schreiber = []

        def rendern_mit_schreiber(vorlage, daten):
            # Eine andere Verbindung (wie eine Anmeldung) schreibt – ohne Wartezeit: Niemand hält die Sperre.
            conn = sqlite3.connect(t.app.config["DB_PATH"], timeout=0)
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("UPDATE users SET last_login = last_login WHERE id = 1")
                conn.commit()
                schreiber.append(vorlage)
            finally:
                conn.close()
            return echt_rendern(vorlage, daten)
        aufrufe = []

        def vorab_dann_umbenennen(v):
            echt_vorab(v)
            aufrufe.append(1)
            if len(aufrufe) == 1:
                # Nach dem Rendern, vor dem Festschreiben: Set C bekommt einen neuen Namen – steht in den Protokollen.
                conn = roh(t.app)
                with conn:
                    conn.execute("UPDATE mat_folder SET name = 'Kiste C neu' WHERE id = ?", (t.c,))
                conn.close()
        pdf.rendern, protokoll.durchgang_rendern = rendern_mit_schreiber, vorab_dann_umbenennen
        try:
            r = t.w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={})
        finally:
            pdf.rendern, protokoll.durchgang_rendern = echt_rendern, echt_vorab
        assert r.status_code == 200, r.get_json()
        assert len(aufrufe) == 2 and schreiber.count("setprotokoll") == 6 and schreiber.count("sammelprotokoll") == 2
        s = _set_zeilen(t, rid)
        jahr = s[t.a]["protocol_id"].split("-")[1]
        assert sorted(z["protocol_id"] for z in s.values()) == [f"T-{jahr}-{n:06d}" for n in (4, 5, 6)]
        assert s[t.c]["ordner"] == "OG Setstadt › Kiste C neu"
        assert "Kiste C neu" in pdf_text(t.w.get(f"/materialablage/durchgang/{rid}/sammelprotokoll").data)
        ablage = os.path.join(tmp, "pdf", jahr)
        assert not [x for x in os.listdir(ablage) if x.endswith(protokoll.ZWISCHEN_ENDUNG)], os.listdir(ablage)
        for z in s.values():
            assert hashlib.sha256(_datei(t, z["pdf_path"])).hexdigest() == z["file_sha256"]
            assert oct(os.stat(os.path.join(tmp, z["pdf_path"])).st_mode & 0o777) == "0o444"
        assert len([x for x in os.listdir(ablage) if x.endswith(".pdf")]) == 5 + 3 + 1     # P ×5, T ×3, S

        # Ändert sich jedes Mal etwas: nach VERSUCHE Versuchen 409, nichts festgeschrieben, keine Datei.
        rid2 = durchgang(t.w, t.c, "Platzhalter immer anders")
        pruefung_festschreiben(t.p, t.c1["id"], rid2)
        vorher = sorted(os.listdir(ablage))
        zaehler = []

        def immer_anders(v):
            echt_vorab(v)
            zaehler.append(1)
            conn = roh(t.app)
            with conn:
                conn.execute("UPDATE mat_folder SET name = ? WHERE id = ?", (f"Kiste C {len(zaehler)}", t.c))
            conn.close()
        protokoll.durchgang_rendern = immer_anders
        try:
            r = t.w.post(f"{API}/durchgaenge/{rid2}/abschliessen", json={})
        finally:
            protokoll.durchgang_rendern = echt_vorab
        assert r.status_code == 409 and r.json["error"] == durchgang_dienst.GEAENDERT, r.get_json()
        assert len(zaehler) == durchgang_dienst.VERSUCHE
        assert sorted(os.listdir(ablage)) == vorher
        assert zeilen(t.app, "SELECT closed_on, locked_at FROM mat_round WHERE id = ?", (rid2,))[0] == \
            {"closed_on": None, "locked_at": None}
        assert t.w.post(f"{API}/durchgaenge/{rid2}/abschliessen", json={}).status_code == 200

        # Abbruch geht denselben Weg (nur das Sammelprotokoll).
        rid3 = durchgang(t.w, t.lager, "Platzhalter Abbruch")
        pruefung_festschreiben(t.p, t.l1["id"], rid3)
        r = t.w.post(f"{API}/durchgaenge/{rid3}/abbrechen", json={})
        assert r.status_code == 200 and r.json["durchgang"]["protokoll"] and r.json["durchgang"]["set_protokolle"] == []

        # verwaiste_beiseite: alte Zwischendateien weg, junge (ein anderer Prozess rendert vielleicht) bleiben.
        alt, jung = os.path.join(ablage, ".T-2026-000099.aaaa.teil"), os.path.join(ablage, ".T-2026-000098.bbbb.teil")
        for pfad in (alt, jung):
            with open(pfad, "wb") as fh:
                fh.write(b"%PDF-Platzhalter")
        os.utime(alt, (1, 1))
        with t.app.app_context():
            from app import db
            protokoll.verwaiste_beiseite(db.get_db())
        assert not os.path.exists(alt) and os.path.exists(jung)
        # Zwischennamen sind keine Protokolldateien: Sie heben den Zähler nicht (Durchgang auf Set C: kein weiteres T).
        assert zeilen(t.app, "SELECT seq FROM sqlite_sequence WHERE name = 'mat_round_setprotokoll'")[0]["seq"] == 6
        assert not os.path.isdir(os.path.join(tmp, "pdf", "verwaist"))
    print("Zweistufiger Abschluss bestanden.")


def test_gleichzeitige_abschluesse():
    """Vier Durchgänge in vier Gliederungen, gleichzeitig abgeschlossen (je zwei Sets): alle 200, jeder rendert genau
    einmal (die T-Nummern sind vorab reserviert – ein fremder Abschluss verdrängt keinen), acht verschiedene Nummern ohne
    Lücke. Die 409-Meldung nennt auch den gleichzeitigen Abschluss."""
    # Herkunft: test_material_setprotokolle.py::test_gleichzeitige_abschluesse (Nachprüfung vom 25.10.2026, N1).
    import threading
    from app.material.services import durchgang as durchgang_dienst
    from app.material.services import protokoll
    assert "gleichzeitig ein anderer Durchgang abgeschlossen" in durchgang_dienst.GEAENDERT
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p = k["wart"], k["pruefer"]
        runden = []
        for n in range(4):
            g, _ = gliederung(k["adm"], f"OG Parallel {n}")
            for m in range(2):
                neuer_artikel(w, ids["hms"], ordner(w, g, f"Rucksack {n}-{m}", "set"), serial_no=f"PAR-{n}-{m}")
            rid = durchgang(w, g, f"Platzhalter {n}")
            for x in zeilen(app, "SELECT item_id FROM mat_round_item WHERE round_id = ?", (rid,)):
                pruefung_festschreiben(p, x["item_id"], rid)
            runden.append(rid)
        echt, gerendert = protokoll.durchgang_rendern, []

        def zaehlen(v):
            gerendert.append(v["r"]["id"])
            echt(v)
        protokoll.durchgang_rendern = zaehlen
        ergebnis, start = {}, threading.Barrier(4)

        def abschliessen(rid):
            c = anmelden(app, "wart@example.org", "passwort1")
            start.wait()
            r = c.post(f"{API}/durchgaenge/{rid}/abschliessen", json={})
            ergebnis[rid] = (r.status_code, r.get_json())
        try:
            faeden = [threading.Thread(target=abschliessen, args=(rid,)) for rid in runden]
            for f in faeden:
                f.start()
            for f in faeden:
                f.join(timeout=600)
        finally:
            protokoll.durchgang_rendern = echt
        assert all(ergebnis[rid][0] == 200 for rid in runden), ergebnis
        assert sorted(gerendert) == sorted(runden), gerendert          # keiner verworfen
        nummern = sorted(z["protocol_id"] for z in zeilen(app, "SELECT protocol_id FROM mat_round_setprotokoll"))
        jahr = nummern[0].split("-")[1]
        assert nummern == [f"T-{jahr}-{n:06d}" for n in range(1, 9)], nummern
    print("Gleichzeitige Abschlüsse bestanden.")


# --- 6. Verschieben und Gliederungstrennung -----------------------------------------------------------------------------

def test_verschieben_und_gliederungen():
    """Ein offener Durchgang in A, X wird nach B verschoben: In A ist X „verschoben am …“ ausgenommen (A schließt ab),
    B eröffnet ohne Konflikt einen eigenen, die Prüfung aus B hängt an Bs Durchgang, und As Sammelprotokoll nennt weder
    Pfad noch Prüferin aus B. Einbeziehen in A: 409; Bs Prüfung mit As durchgang_id: 404 wie unbekannt. Ebenso innerhalb
    einer Gliederung – ein offener Entwurf verliert dabei seinen Durchgang."""
    # Herkunft: test_material_trennung.py::test_verschieben_und_durchgaenge (Phase 2, Bauentwurf 1.7 Nr. 4–7).
    with tempfile.TemporaryDirectory() as tmp:
        t = zwei_gliederungen(tmp)
        app, k, w, ids = t.app, t.k, t.wart_a, t.ids
        x = t.art_a["id"]
        y = neuer_artikel(w, ids["hms"], t.a, serial_no="TEST-A-0002")["id"]
        r = w.post(f"{API}/durchgaenge", json={"folder_id": t.a, "titel": "Testdurchgang Musterstadt"})
        assert r.status_code == 201 and r.json["durchgang"]["zaehlung"]["gesamt"] == 2, r.get_json()
        r_a = r.json["durchgang"]["id"]
        pruefung_festschreiben(k["pruefer"], y, r_a)
        halle_b = ordner(t.wart_b, t.b, "Halle Nachbarstadt")
        r = t.adm.post(f"{API}/artikel/verschieben", json={"ids": [x], "folder_id": halle_b})
        assert r.status_code == 200, r.get_json()
        # In A: ausgenommen mit Grund, ohne Link (A sieht X nicht mehr), Pfad nicht aus B.
        d = w.get(f"{API}/durchgaenge/{r_a}").json["durchgang"]
        zeile = next(a for a in d["artikel"] if not a["sichtbar"])
        assert zeile["zustand"] == "ausgenommen" and zeile["ausnahme"]["von"] == "System", zeile
        assert zeile["ausnahme"]["grund"] == f"verschoben am {heute().strftime('%d.%m.%Y')} – nicht mehr im Bereich des Durchgangs"
        assert zeile["pfad"] == "(aus dem Bereich des Durchgangs verschoben)" and "id" not in zeile, zeile
        assert d["zaehlung"]["ausgenommen"] == 1 and d["abschliessbar"], d["zaehlung"]
        assert "Nachbarstadt" not in json.dumps(d, ensure_ascii=False)
        r = w.post(f"{API}/durchgaenge/{r_a}/einbeziehen", json={"item_id": x})
        assert r.status_code == 409 and "nicht mehr im Bereich" in r.json["error"], r.get_json()
        # Auch y, in A schon geprüft, geht nach B: Die erledigte Zeile bleibt in A als Nachweis stehen (nicht
        # ausgenommen) – und sperrt Bs neuen Durchgang trotzdem nicht (1.7 Nr. 6).
        r = t.adm.post(f"{API}/artikel/verschieben", json={"ids": [y], "folder_id": halle_b})
        assert r.status_code == 200, r.get_json()
        z_a = w.get(f"{API}/durchgaenge/{r_a}").json["durchgang"]["zaehlung"]
        assert (z_a["erledigt"], z_a["ausgenommen"], z_a["offen"]) == (1, 1, 0), z_a
        # B: eigener Durchgang ohne Konflikt; As Durchgang taugt dort nicht (404 wie unbekannt); die Prüfung hängt an B.
        r = t.wart_b.post(f"{API}/durchgaenge", json={"folder_id": halle_b, "titel": "Testdurchgang Halle"})
        assert r.status_code == 201 and r.json["durchgang"]["zaehlung"]["gesamt"] == 2, r.get_json()
        r_b = r.json["durchgang"]["id"]
        gleich_wie_unbekannt(starten(t.pruefer_b, x, durchgang_id=r_a), starten(t.pruefer_b, x, durchgang_id=999999))
        r = starten(t.pruefer_b, x)
        assert r.status_code == 201 and r.json["pruefung"]["round_id"] == r_b, r.get_json()
        assert r.json["pruefung"]["durchgang"] == {"id": r_b, "titel": "Testdurchgang Halle",
                                                   "ordner": "OG Nachbarstadt / Halle Nachbarstadt", "sichtbar": True}
        unterschreiben(t.pruefer_b)
        assert festschreiben(t.pruefer_b, r.json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
        # A schließt ab; das Sammelprotokoll nennt nichts aus B.
        r = w.post(f"{API}/durchgaenge/{r_a}/abschliessen", json={})
        assert r.status_code == 200, r.get_json()
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, rid=r_a)["pdf_path"]))))
        for fremd in ("Nachbarstadt", "1012-9001", "Prüferin"):
            assert fremd not in text, (fremd, text[:2000])
        assert "aus dem Bereich des Durchgangs verschoben" in text, text[:2000]
        assert "pruefer" in text and "1012-4711" in text

        # Innerhalb einer Gliederung: vom Lager ins Fahrzeug – ein offener Entwurf verliert seinen Durchgang.
        lager2 = ordner(w, t.a, "Lager Zwei")
        fahrzeug = ordner(w, t.a, "Fahrzeug Eins", "fahrzeug")
        z = neuer_artikel(w, ids["hms"], lager2, serial_no="TEST-A-0003")["id"]
        neuer_artikel(w, ids["hms"], lager2, serial_no="TEST-A-0004")
        r_l = durchgang(w, lager2, "Testdurchgang Lager Zwei")
        entwurf = starten(k["pruefer"], z, durchgang_id=r_l).json["pruefung"]["id"]
        assert w.post(f"{API}/artikel/verschieben", json={"ids": [z], "folder_id": fahrzeug}).status_code == 200
        d = w.get(f"{API}/durchgaenge/{r_l}").json["durchgang"]
        zeile = next(a for a in d["artikel"] if a.get("id") == z)
        assert zeile["sichtbar"] and zeile["zustand"] == "ausgenommen" and zeile["ausnahme"]["grund"].startswith("verschoben am")
        assert zeile["pfad"] == "(aus dem Bereich des Durchgangs verschoben)", zeile
        pr = k["pruefer"].get(f"{API}/pruefungen/{entwurf}").json["pruefung"]
        assert pr["round_id"] is None and pr["durchgang"] is None and pr["entwurf"], pr
        assert zeilen(app, "SELECT 1 FROM mat_audit WHERE entity = 'inspection' AND entity_id = ? AND action = 'geaendert'",
                      (entwurf,))
        r = w.post(f"{API}/durchgaenge/{r_l}/einbeziehen", json={"item_id": z})
        assert r.status_code == 409 and "nicht mehr im Bereich" in r.json["error"], r.get_json()
        # Zurück ins Lager: dann lässt er sich wieder einbeziehen – aber nicht, solange er anderswo offen steht.
        assert w.post(f"{API}/artikel/verschieben", json={"ids": [z], "folder_id": lager2}).status_code == 200
        r = w.post(f"{API}/durchgaenge", json={"folder_id": t.a, "titel": "Testdurchgang Gliederung"})
        assert r.status_code == 409 and "Testdurchgang Lager Zwei" in r.json["error"], r.get_json()
        assert w.post(f"{API}/durchgaenge/{r_l}/einbeziehen", json={"item_id": z}).status_code == 200
        pr = k["pruefer"].get(f"{API}/pruefungen/{entwurf}").json["pruefung"]
        assert pr["round_id"] == r_l, pr                       # der offene Entwurf zählt wieder hier
    print("Verschieben und Gliederungen bestanden.")


# --- 7. Abgeschlossene Prüfdurchgänge (Archiv) --------------------------------------------------------------------------

def _beenden(c, rid, iids, abbrechen=False, pruefer=None):
    """Alle Artikel ausnehmen und abschließen – oder einen prüfen und abbrechen (dann bleibt er „abgebrochen“)."""
    if abbrechen:
        pruefung_festschreiben(pruefer, iids[0], rid)
        r = c.post(f"{API}/durchgaenge/{rid}/abbrechen", json={})
    else:
        for iid in iids:
            ausnehmen(c, rid, iid)
        r = c.post(f"{API}/durchgaenge/{rid}/abschliessen", json={})
    assert r.status_code == 200, r.get_json()
    assert r.json["durchgang"]["offen"] is False


def archiv_aufbau(tmp):
    """Gliederung G („OG Archivstadt“) mit Lager, Fahrzeug › Rucksack; beendete Durchgänge in drei Jahren (die Uhr des
    Moduls wird dafür verstellt), einer davon abgebrochen, dazu ein offener über G und ein beendeter in einer fremden
    Gliederung."""
    app, k = umgebung(tmp)
    adm, w, p = k["adm"], k["wart"], k["pruefer"]
    ids = katalog_grund(adm)
    pruef_formulare(k["katalog"], ids)
    g, _ = gliederung(adm, "OG Archivstadt")
    fremd, _ = gliederung(adm, "OG Fremdort", standard=False)
    lager = ordner(w, g, "Lager", "standort")
    fz = ordner(w, g, "Fahrzeug", "fahrzeug")
    rucksack = ordner(w, fz, "Rucksack", "set")
    fremd_lager = ordner(adm, fremd, "Fremdlager", "standort")
    n = iter(range(1, 100))

    def art(c, fid):
        return neuer_artikel(c, ids["hms"], fid, serial_no=f"DG-{next(n):03d}")["id"]
    from types import SimpleNamespace
    t = SimpleNamespace(app=app, k=k, adm=adm, w=w, p=p, g=g, fremd=fremd, lager=lager, fz=fz, rucksack=rucksack,
                        fremd_lager=fremd_lager)
    t.l1, t.f1, t.r1, t.x1 = art(w, lager), art(w, fz), art(w, rucksack), art(adm, fremd_lager)
    J = heute().year
    t.J = J
    t.rid = {}
    with uhr(date(J - 2, 5, 10)):
        t.rid["lager_alt"] = rid = durchgang(w, lager, "Platzhalter Lager alt")
        _beenden(w, rid, [t.l1])
    with uhr(date(J - 1, 3, 1)):
        t.rid["fahrzeug"] = rid = durchgang(w, fz, "Platzhalter Fahrzeug")
        _beenden(w, rid, [t.f1, t.r1])
        t.rid["fremd"] = rid = durchgang(adm, fremd_lager, "Platzhalter fremd")
        _beenden(adm, rid, [t.x1])
    with uhr(date(J - 1, 9, 20)):
        t.rid["rucksack"] = rid = durchgang(w, rucksack, "Platzhalter Rucksack 100%")
        _beenden(w, rid, [t.r1])
    # Laufendes Jahr: zwei abgeschlossene am selben Tag (Reihenfolge nach Kennung), ein abgebrochener.
    t.rid["lager_neu"] = rid = durchgang(w, lager, "Platzhalter Lager neu")
    _beenden(w, rid, [t.l1])
    t.rid["lager_nach"] = rid = durchgang(w, lager, "Platzhalter Lager Nachprüfung")
    _beenden(w, rid, [t.l1])
    t.rid["abbruch"] = rid = durchgang(w, fz, "Platzhalter abgebrochen")
    _beenden(w, rid, [t.f1], abbrechen=True, pruefer=p)
    t.rid["offen"] = durchgang(w, g, "Platzhalter offen")
    return t


def archiv(c, **q):
    q.setdefault("abgeschlossen", "1")
    return c.get(f"{API}/durchgaenge", query_string=q)


def titel(r):
    return [x["titel"] for x in r.json["durchgaenge"]]


def test_archiv_rechte_und_gliederung():
    """Ein Aufbau, zwei Teile. (a) Jahre mit Anzahl (neueste zuerst), ohne ?jahr= das neueste mit seinen Durchgängen
    (neueste Abschlüsse zuerst, gleiches Datum nach Kennung), Filter Jahr, Ordner (Zweig), Titel; Seiten; Eingaben; alte
    Liste unverändert. (b) Der Server liefert nur Sichtbares: Gliederungstrennung, Leser eines Unterordners, Ordnerfilter
    nur auf sichtbare Ordner (fremd und unbekannt gleich: 404), ohne Stufe 403, ohne Anmeldung 401."""
    # Herkunft: test_material_dg_archiv.py::test_api_jahre_und_filter und ::test_rechte_und_gliederung (Wunsch vom
    # 27.10.2026) – zusammengelegt, weil beide denselben Aufbau brauchen (er ist der teure Teil).
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = archiv_aufbau(tmp)
        J, w = t.J, t.w
        r = archiv(w)
        assert r.status_code == 200, r.get_json()
        d = r.json
        assert d["jahre"] == [{"jahr": J, "anzahl": 3}, {"jahr": J - 1, "anzahl": 2}, {"jahr": J - 2, "anzahl": 1}], d["jahre"]
        assert (d["jahr"], d["gesamt"], d["seite"], d["pro_seite"]) == (J, 3, 1, 50)
        assert titel(r) == ["Platzhalter abgebrochen", "Platzhalter Lager Nachprüfung", "Platzhalter Lager neu"], titel(r)
        abbruch = r.json["durchgaenge"][0]
        assert abbruch["abgebrochen"] is True and abbruch["offen"] is False and abbruch["protokoll"]["url"]
        assert abbruch["zaehlung"]["erledigt"] == 1 and abbruch["ordner"].endswith("Fahrzeug")
        assert all(x["protokoll"] and not x["offen"] for x in r.json["durchgaenge"])
        # Ein Jahr, ein leeres Jahr, Unsinn.
        r = archiv(w, jahr=str(J - 1))
        assert (r.json["jahr"], r.json["gesamt"]) == (J - 1, 2)
        assert titel(r) == ["Platzhalter Rucksack 100%", "Platzhalter Fahrzeug"], titel(r)
        assert [x["eroeffnet_am"][:4] for x in r.json["durchgaenge"]] == [str(J - 1)] * 2
        r = archiv(w, jahr="2000")
        assert r.status_code == 200 and (r.json["gesamt"], r.json["durchgaenge"]) == (0, [])
        assert len(r.json["jahre"]) == 3
        for falsch in ("1800", "abc", "20 24", "２０２５", "-2025", "99999"):
            r = archiv(w, jahr=falsch)
            assert r.status_code == 400 and "1990 und 2100" in r.json["error"], (falsch, r.get_json())
        # Ordner: der Zweig – Fahrzeug enthält den Rucksack, das Lager nicht.
        r = archiv(w, ordner=str(t.fz))
        assert r.json["jahre"] == [{"jahr": J, "anzahl": 1}, {"jahr": J - 1, "anzahl": 2}], r.json["jahre"]
        assert titel(r) == ["Platzhalter abgebrochen"]
        assert titel(archiv(w, ordner=t.fz, jahr=J - 1)) == ["Platzhalter Rucksack 100%", "Platzhalter Fahrzeug"]
        r = archiv(w, ordner=t.rucksack)
        assert r.json["jahre"] == [{"jahr": J - 1, "anzahl": 1}] and r.json["jahr"] == J - 1
        assert titel(r) == ["Platzhalter Rucksack 100%"]
        r = archiv(w, ordner=t.g)
        assert sum(j["anzahl"] for j in r.json["jahre"]) == 6
        # Titel: jedes Wort, ohne Rücksicht auf Groß/klein (ASCII); % und _ sind keine Platzhalter.
        assert titel(archiv(w, q="lager", jahr=J)) == ["Platzhalter Lager Nachprüfung", "Platzhalter Lager neu"]
        r = archiv(w, q="LAGER NEU")
        assert r.json["jahre"] == [{"jahr": J, "anzahl": 1}] and titel(r) == ["Platzhalter Lager neu"]
        assert archiv(w, q="lager").json["jahre"] == [{"jahr": J, "anzahl": 2}, {"jahr": J - 2, "anzahl": 1}]
        assert titel(archiv(w, q="100%")) == ["Platzhalter Rucksack 100%"]
        r = archiv(w, q="%")
        assert r.json["jahre"] == [{"jahr": J - 1, "anzahl": 1}], r.json["jahre"]
        r = archiv(w, q="Platz_alter")
        assert r.json["jahre"] == [] and r.json["jahr"] is None and r.json["durchgaenge"] == []
        assert titel(archiv(w, q="Rucksack", ordner=t.lager)) == []
        assert archiv(w, q="x" * 201).status_code == 400
        # Seiten: höchstens 100 je Abruf, sonst wie bestellt.
        r = archiv(w, pro_seite=2)
        assert titel(r) == ["Platzhalter abgebrochen", "Platzhalter Lager Nachprüfung"] and r.json["gesamt"] == 3
        r = archiv(w, pro_seite=2, seite=2)
        assert titel(r) == ["Platzhalter Lager neu"] and r.json["seite"] == 2
        assert archiv(w, pro_seite=2, seite=3).json["durchgaenge"] == []
        assert archiv(w, pro_seite=500).json["pro_seite"] == 100
        assert archiv(w, seite="x").status_code == 400
        # Die bisherige Liste bleibt: ?offen=1 nur der offene, ohne Parameter alle (offene zuerst).
        r = w.get(f"{API}/durchgaenge?offen=1")
        assert titel(r) == ["Platzhalter offen"] and "jahre" not in r.json
        r = w.get(f"{API}/durchgaenge")
        assert titel(r)[0] == "Platzhalter offen" and len(r.json["durchgaenge"]) == 7
        assert archiv(w, abgeschlossen="0").json == r.json

        # (b) Rechte und Gliederungstrennung.
        alle = lambda c: sorted(x["titel"] for j in archiv(c).json["jahre"]  # noqa: E731
                                for x in archiv(c, jahr=j["jahr"]).json["durchgaenge"])
        eigene = ["Platzhalter Fahrzeug", "Platzhalter Lager Nachprüfung", "Platzhalter Lager alt", "Platzhalter Lager neu",
                  "Platzhalter Rucksack 100%", "Platzhalter abgebrochen"]
        # Materialwart, Prüfer und Führungskraft der Gliederung: nur G; die Material-Verwaltung alles.
        for name in ("wart", "pruefer", "fuehrung"):
            assert alle(t.k[name]) == eigene, (name, alle(t.k[name]))
        assert alle(t.k["katalog"]) == sorted(eigene + ["Platzhalter fremd"])
        assert archiv(t.k["katalog"], jahr=J - 1).json["gesamt"] == 3
        # Fremder Ordner und unbekannter Ordner: dieselbe Antwort.
        for oid in (t.fremd_lager, t.fremd, 987654):
            r = archiv(t.w, ordner=oid)
            assert r.status_code == 404 and r.json["error"] == "Ordner nicht gefunden.", (oid, r.get_json())
        assert archiv(t.k["katalog"], ordner=t.fremd_lager).json["jahre"] == [{"jahr": J - 1, "anzahl": 1}]
        assert archiv(t.w, ordner="x").status_code == 400
        assert archiv(t.w, ordner="0").status_code == 400
        # Ein Leser nur des Rucksacks sieht nur dessen Durchgang; Fahrzeug und G sind für ihn nur Pfad (404).
        leser, _ = konto(t.app, "leser", [(t.rucksack, "lesen")])
        assert alle(leser) == ["Platzhalter Rucksack 100%"]
        assert archiv(leser, ordner=t.rucksack).json["jahre"] == [{"jahr": J - 1, "anzahl": 1}]
        for oid in (t.fz, t.g):
            assert archiv(leser, ordner=oid).status_code == 404
        # Ohne Freigabe: leer, aber kein Fehler (leerer Zustand der Seite).
        ohne, _ = konto(t.app, "ohne")
        r = archiv(ohne)
        assert r.status_code == 200 and r.json == {"jahre": [], "jahr": None, "gesamt": 0, "seite": 1, "pro_seite": 50,
                                                   "durchgaenge": []}, r.json
        assert archiv(t.k["nutzer"]).status_code == 403
        assert archiv(t.app.test_client()).status_code == 401
    print("Archiv: Schnittstelle, Rechte und Gliederungstrennung bestanden.")


def _darf(html):
    m = re.search(r'data-darf="([^"]*)"', html)
    return json.loads(m.group(1).replace("&#34;", '"').replace("&quot;", '"'))


def test_seiten_je_rolle():
    """Die Seiten /materialablage/durchgaenge und /materialablage/durchgang/<id>: Ansicht, Seitentitel, Ordnerleiste,
    für jede Rolle mit Zugang; ohne Stufe 403, ohne Anmeldung zur Anmeldung. Das Menü „Prüfdurchgänge“ zeigt
    „Prüfdurchgang anlegen“ nach DARF.verwalten/pruefen – die Seite liefert dafür je Rolle die passenden Flags
    (Material-Verwaltung, Materialwart, Prüfer mit und ohne Prüffreigabe, Leser). Keine Kamerafreigabe für die Seite
    (der QR-Scan nimmt ein Foto)."""
    # Herkunft: test_material_dg_archiv.py::test_seite_und_menue_je_rolle; dazu ersetzt (Grundsatz 3, gerenderte Seite
    # statt Quelltext): ::test_oberflaeche_statisch (Leiste aus routes.MIT_LEISTE, Seitentitel aus seite.html) und
    # test_material_geraetetest4.py::test_w3_durchgang_suche_und_vorgabe („camera=()“ in app/__init__.py).
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        g, _ = gliederung(k["adm"], "OG Archivstadt")
        neuer_artikel(k["wart"], ids["hms"], g)
        rid = durchgang(k["wart"], g, "Platzhalter offen")
        p2, p2_id = neues_konto(app, "pruefer2@example.org", mat_pruefer=True, urkundennummer="1012-0815")
        # p2 hat das Häkchen „Prüfer“ und liest G, aber ohne Prüffreigabe (nach der Gliederung angelegt): kein Anlegen.
        freigeben(k["adm"], g, p2_id, "lesen")
        erwartet = {"katalog": True, "wart": True, "pruefer": True, "fuehrung": False}
        for name, anlegen in list(erwartet.items()) + [("p2", False)]:
            c = p2 if name == "p2" else k[name]
            r = c.get("/materialablage/durchgaenge")
            html = r.get_data(as_text=True)
            assert r.status_code == 200, name
            assert 'data-ansicht="durchgaenge"' in html and 'class="mat-shell mit-leiste"' in html, name
            assert "<title>Abgeschlossene Prüfdurchgänge – Materialablage – strömis.de</title>" in html, name
            assert "camera=()" in r.headers["Permissions-Policy"], r.headers.get("Permissions-Policy")
            d = _darf(html)
            assert bool(d["verwalten"] or d["pruefen"]) is anlegen, (name, d)
            assert d["lesen"] is True, (name, d)
            r = c.get("/materialablage/pruefungen")
            assert r.status_code == 200 and _darf(r.get_data(as_text=True)) == d
            r = c.get(f"/materialablage/durchgang/{rid}")
            html = r.get_data(as_text=True)
            assert r.status_code == 200 and 'data-ansicht="durchgang"' in html and 'class="mat-shell mit-leiste"' in html
            assert "<title>Prüfdurchgang – Materialablage – strömis.de</title>" in html, name
        r = k["nutzer"].get("/materialablage/durchgaenge")
        assert r.status_code == 403
        r = app.test_client().get("/materialablage/durchgaenge?ordner=3")
        assert r.status_code == 302 and "/login" in r.headers["Location"] and "durchgaenge" in r.headers["Location"]
    print("Seiten je Rolle bestanden.")


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print("Alle Tests der Prüfdurchgänge bestanden.")
