"""Bestand – Artikel, Ordner, Nummern und Teilnummern (app/material/services/bestand.py, nummern.py, teilnummern.py und
die Artikel- und Ordnerrouten in routes.py):  python tests/test_mat_bestand.py  oder  pytest tests/test_mat_bestand.py

Schnittstelle und gerenderte Seiten über den Test-Client, nach Verhalten gegliedert:
  1. Ordner: Baum, Systemordner, Rechte, Löschen, Verschieben ohne Zyklus, Ordnerfoto
  2. Artikel anlegen und ändern: Inventar- und Seriennummern, Lebensende, Fälligkeit, Intervall, Monatsangaben,
     Verschieben, QR-Adresse
  3. Stammdaten stehen seit der ersten Prüfung fest (Dienst, Trigger, Migration 14)
  4. Systemnummer statt Herstellernummer (Wunsch vom 08.11.2026)
  5. Artikellänge (Schritt 20)
  6. Seriennummern der Bestandteile (Teilnummern, Schritt 25)
  7. Ordnerseite mit dem ganzen Zweig: Gruppen, Filter, Kategorie, Nachladen, Sortierung, Rechte, Leistung
Suche, Globalsuche und Zuordnung folgen als Teil B. Die Abläufe im Browser stehen in test_mat_bestand_browser.py.
Herkunft je Test als Kommentar (alte Datei/Befund/Wunsch). Alle Namen, Nummern und Listen sind Platzhalter."""
import io
import json
import os
import sqlite3
import sys
import tempfile
import threading
import time
from datetime import date, timedelta
from urllib.parse import urlencode

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (API, H, abgewiesen, anmelden, artikel_lesen, beantragen, bestaetigen, festschreiben, freigeben,  # noqa: E402
                      gliederung, heute, item, journal, jpeg, katalog_grund, mails, make_app, neuer_artikel,
                      neues_konto, ordner, pdf_seiten, pruefung_festschreiben, roh, sql, starten, umgebung, welt,
                      zeilen, zwei_gliederungen)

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
    """Ein Aufbau für „Verschieben ohne Zyklus“ und „Ordnerfoto und Suchfeld“."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        gid, _ = gliederung(k["wart"])
        ordner_verschieben_ohne_zyklus(app, k, gid)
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
    from test_material_trennung import bis_schritt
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


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print(json.dumps({"ergebnis": "Alle Tests zum Bestand (Artikel, Ordner, Nummern) bestanden."}, ensure_ascii=False))
