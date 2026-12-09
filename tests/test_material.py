"""Rauchtest für das Modul „Material“ (ohne Browser):  python tests/test_material.py  oder  pytest tests/test_material.py

Lieferung 1 – Fundament: Migration, Rollen, Katalog mit Dokumenten und Formularen, Ordnerbaum mit
Systemordnern, Artikel mit vergebenen Nummern, Suche, Journal und Katalogimport. Der Katalog (ohne Import) steht seit dem
09.12.2026 in tests/test_mat_katalog.py, Ordner, Artikel und Monatsangaben in tests/test_mat_bestand.py, Prüfen, Festschreiben, Berichtigung und Unterschrift in
tests/test_mat_pruefung.py, die Rollen in tests/test_mat_freigaben.py,
Produktmeldungen in tests/test_mat_mangel_psa.py, Journal, Prüfseite und Befundtabelle des Prüfprotokolls in
tests/test_mat_nachweis.py. Alle Namen, Hersteller und Prüfpunkte hier sind erfunden und
nur für den Test da."""
import json
import os
import sqlite3
import sys
import tempfile
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Die Grundbausteine (Konten, Gliederung, Katalog, Prüfung, PDF-Text) stehen seit Dezember 2026 in tests/mat_welt.py –
# hier weitergereicht, weil viele Testdateien sie von hier importieren.
from mat_welt import (_KONTEN, NUTZUNG_TEST, NUTZUNG_TEST_JAHRE, H, _flach, _heute, _konten, _seitenzahl,  # noqa: E402,F401
                      abschluss, anmelden, festschreiben, formular_neu, freigeben, gliederung, jpeg, katalog_grund,
                      make_app,
                      mails_abfangen, mails_zurueck, neuer_artikel, neues_konto, nutzung_setzen, pdf_seiten,
                      protokoll_zeile, pruef_formulare, standardfreigaben, starten, umgebung, unterschreiben,
                      unterschrift_daten, unterschrift_hinterlegen, zweiter_pruefer)
# Seit dem Umbau der Prüfungstests (Dezember 2026) ebenfalls in mat_welt.py.
from mat_welt import befund_zeile, pdf_layout_seiten, punkte_von  # noqa: E402,F401


PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def import_abwarten(c, r, sekunden=120):
    """Katalogimport im Hintergrund (seit 24.10.2026): r ist die Antwort auf POST …/katalog/import (202 mit dem
    Auftrag). Wartet auf den Thread des Laufs und liefert den Auftrag samt Bericht."""
    from app.material.services import importauftrag
    assert r.status_code == 202, (r.status_code, r.get_json())
    kennung = r.json["auftrag"]["id"]
    assert importauftrag.warten(kennung, sekunden), "Der Import ist nicht fertig geworden."
    s = c.get(f"/api/material/katalog/import/{kennung}")
    assert s.status_code == 200, s.get_json()
    assert s.json["auftrag"]["zustand"] in ("fertig", "fehlgeschlagen"), s.json
    return s.json["auftrag"]


# --- 1. Migration -----------------------------------------------------------------------------------

def test_migration():
    with tempfile.TemporaryDirectory() as tmp:
        make_app(tmp)
        make_app(tmp)                                   # zweiter Start: nichts doppelt, kein Fehler
        from app.material import models
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        assert models.migrieren(conn) == models.SCHEMA_VERSION
        assert models.migrieren(conn) == models.SCHEMA_VERSION          # direkt zweimal hintereinander
        meta = dict(conn.execute("SELECT schluessel, wert FROM mat_meta"))
        assert meta["schema_version"] == str(models.SCHEMA_VERSION) and meta["inventar_zaehler"] == "0", meta
        tabellen = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        erwartet = {"mat_meta", "mat_category", "mat_product", "mat_product_document", "mat_form", "mat_checklist_item",
                    "mat_folder", "mat_item", "mat_inspection", "mat_inspection_result", "mat_inspection_attachment",
                    "mat_round", "mat_round_item", "mat_folder_grant", "mat_reminder_log", "mat_audit",
                    "mat_product_request", "mat_recall"}
        assert erwartet <= tabellen, erwartet - tabellen
        # Schritt 7: Kategorien und Produkte tragen eine dauerhafte Kennung für den Katalogaustausch.
        for tabelle in ("mat_category", "mat_product"):
            assert "uid" in {r[1] for r in conn.execute(f"PRAGMA table_info({tabelle})")}, tabelle
        spalten = {r[1] for r in conn.execute("PRAGMA table_info(users)")}
        assert {"recht_material", "mat_pruefer", "urkundennummer", "signature_png"} <= spalten
        assert "mat_katalog" not in spalten                              # seit Schritt 37 (Aufräumen) weg
        # Eine Datenbank aus der Zeit vor dem Modul (ohne mat_*-Tabellen) wird beim Start ergänzt.
        for t in sorted(tabellen):
            if t.startswith("mat_") and not t.endswith(("_data", "_idx", "_config", "_docsize", "_content")):
                conn.execute(f"DROP TABLE IF EXISTS {t}")
        conn.execute("DROP TABLE IF EXISTS mat_meta")
        conn.commit()
        assert not {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE name LIKE 'mat_%' AND type = 'table' "
                                                "AND name NOT LIKE '%fts%'")}
        conn.close()
        make_app(tmp)
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        assert erwartet <= {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == str(models.SCHEMA_VERSION)
    print("Migrationstest bestanden.")


# --- 2. Rollen und Rechte: seit dem 09.12.2026 in tests/test_mat_freigaben.py::test_rollen (Plan „Tests nach Funktion“)


# --- 3. Katalog ---------------------------------------------------------------------------------------

# --- 6. Suche: seit dem 09.12.2026 in tests/test_mat_bestand.py::test_suche (Plan „Tests nach Funktion“) ------------


# --- 7. Journal: seit dem 09.12.2026 in tests/test_mat_nachweis.py::test_journal ----------------------------------

# --- 8. Formulare und Dokumente ------------------------------------------------------------------------------

# --- 9. Status: Python und SQL sagen dasselbe ---------------------------------------------------------------

# --- 10. Katalogimport ---------------------------------------------------------------------------------------

KATALOG = {
    "format": "stroemis-material-katalog", "version": 1,
    "kategorien": [{"name": "PSA gegen Absturz", "unterkategorien": [
        {"name": "Auffang- und Haltegurte", "norm": "EN 361, EN 12277, EN 813", "materialart": "textil", "intervall_monate": 12},
        {"name": "HMS-Karabiner", "norm": "EN 362, EN 12275", "materialart": "metall_hardware", "intervall_monate": 12}]},
        {"name": "Wasserrettung", "unterkategorien": [
            {"name": "Schwimmhilfen", "norm": "EN 12402-5", "materialart": "sonstiges", "intervall_monate": 12}]}],
    "produkte": [
        {"kategorie": ["PSA gegen Absturz", "Auffang- und Haltegurte"], "hersteller": "Importwerk", "modell": "Gurt I",
         "artikelnummer": "I-1", "materialart": "textil", "lebensdauer_jahre": 10, "lebensdauer_quelle": "Anleitung S. 3"},
        {"kategorie": "PSA gegen Absturz / HMS-Karabiner", "hersteller": "Importwerk", "modell": "HMS I",
         "materialart": "metall_hardware"}],
    "formulare": [
        {"kategorie": ["PSA gegen Absturz", "Auffang- und Haltegurte"], "titel": "Import generisch",
         "punkte": [{"gruppe": "G", "text": "Importpunkt", "art": "yesno", "soll": "nein", "kritisch": True}]},
        {"produkt": {"hersteller": "Importwerk", "modell": "HMS I"}, "titel": "Import spezifisch",
         "punkte": [{"text": "Importpunkt Karabiner", "art": "yesno", "soll": "ja"}]}],
}


def test_import():
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        datei = os.path.join(tmp, "katalog.json")
        runner = app.test_cli_runner()

        def lauf(daten, *zusatz):
            with open(datei, "w", encoding="utf-8") as fh:
                json.dump(daten, fh, ensure_ascii=False)
            return runner.invoke(args=["material", "import-catalog", datei, *zusatz])

        def zahl(sql):
            with app.app_context():
                from app import db
                return db.query(sql, one=True)["n"]

        r = lauf(KATALOG, "--trocken")
        assert r.exit_code == 0 and "Trockenlauf" in r.output, r.output
        assert zahl("SELECT COUNT(*) AS n FROM mat_product") == 0
        r = lauf(KATALOG)
        assert r.exit_code == 0 and "Gespeichert" in r.output, r.output
        assert "Kategorien  neu 5" in r.output and "Produkte    neu 2" in r.output and "Formulare   neu 2" in r.output, r.output
        assert zahl("SELECT COUNT(*) AS n FROM mat_form WHERE active = 1") == 2
        assert zahl("SELECT COUNT(*) AS n FROM mat_audit WHERE user_name = 'Katalogimport (katalog.json)'") >= 9
        # Wiederholt: nichts doppelt, nichts neu.
        r = lauf(KATALOG)
        assert "Kategorien  neu 0, geaendert 0, unveraendert 5" in r.output and "Formulare   neu 0, unveraendert 2" in r.output, r.output
        # Eine Änderung in der Datei wird übernommen – ein geändertes Formular als neue Version.
        geaendert = json.loads(json.dumps(KATALOG))
        geaendert["produkte"][1]["norm"] = "EN 362"
        geaendert["formulare"][0]["punkte"].append({"text": "Zweiter Importpunkt", "art": "text"})
        r = lauf(geaendert)
        assert "Produkte    neu 0, geaendert 1" in r.output and "Formulare   neu 1, unveraendert 1" in r.output, r.output
        assert zahl("SELECT COUNT(*) AS n FROM mat_form WHERE active = 1") == 2
        # Ein Fehler irgendwo: nichts gespeichert, jeder Fehler mit seiner Stelle.
        kaputt = json.loads(json.dumps(KATALOG))
        kaputt["produkte"].append({"kategorie": ["PSA gegen Absturz", "Auffang- und Haltegurte"], "hersteller": "X",
                                   "modell": "Ohne Lebensdauer", "materialart": "textil"})
        kaputt["produkte"].append({"kategorie": ["Gibt", "Es nicht"], "hersteller": "X", "modell": "Y", "materialart": "textil"})
        r = lauf(kaputt)
        assert r.exit_code == 1 and "produkte[2]" in r.output and "produkte[3]" in r.output and "Nichts gespeichert" in r.output, r.output
        assert zahl("SELECT COUNT(*) AS n FROM mat_product") == 2
        assert lauf({"format": "etwas anderes"}).exit_code == 1
    print("Importtest bestanden.")


# --- 11. Befunde aus dem Review vom 16.10.2026 – jeder einmal nachgestellt -------------------------------

def test_review_befunde():
    import threading
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, adm = k["wart"], k["adm"]
        gid, system = gliederung(w)
        heute = _heute()
        morgen = (heute + timedelta(days=1)).isoformat()
        grenze12 = None

        # 1. Kauf und Erstgebrauch in der Zukunft gibt es nicht; der Vorschlag liegt nie hinter heute + Intervall.
        for feld in ("first_use_on", "purchased_on"):
            r = w.post("/api/material/artikel", json={"product_id": ids["hms"], "folder_id": gid, feld: morgen})
            assert r.status_code == 400 and "Zukunft" in r.json["error"], (feld, r.get_json())
            r = w.get(f"/api/material/artikel/vorschlag?product_id={ids['hms']}&folder_id={gid}&{feld}={morgen}")
            assert r.status_code == 400, r.get_json()
        v = w.get(f"/api/material/artikel/vorschlag?product_id={ids['hms']}&folder_id={gid}").json["vorschlag"]
        grenze12 = v["spaetestens"]
        assert v["next_due_on"] <= grenze12

        # 2. Kürzeres Intervall zieht die Fälligkeit nach – Produktwechsel, Artikelintervall, Ordner.
        r = adm.post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                                     "model": "Kurz", "material_kind": "metall_hardware", "interval_months": 3})
        kurz = r.json["produkt"]["id"]
        a = w.post("/api/material/artikel", json={"product_id": ids["hms"], "folder_id": gid}).json["artikel"]
        assert a["next_due_on"] == grenze12
        r = w.put(f"/api/material/artikel/{a['id']}", json={"product_id": kurz})
        from app.material.services.interval import plus_monate
        assert r.status_code == 200 and r.json["artikel"]["next_due_on"] == plus_monate(heute, 3).isoformat(), r.get_json()
        assert any(j["action"] == "faelligkeit" for j in r.json["artikel"]["journal"])
        b = w.post("/api/material/artikel", json={"product_id": ids["hms"], "folder_id": gid}).json["artikel"]
        r = w.put(f"/api/material/artikel/{b['id']}", json={"interval_months": 1})
        assert r.json["artikel"]["next_due_on"] == plus_monate(heute, 1).isoformat()
        c = w.post("/api/material/artikel", json={"product_id": ids["hms"], "folder_id": gid}).json["artikel"]
        assert w.put(f"/api/material/ordner/{gid}", json={"interval_months": 2}).status_code == 200
        assert w.get(f"/api/material/artikel/{c['id']}").json["artikel"]["next_due_on"] == plus_monate(heute, 2).isoformat()
        assert w.put(f"/api/material/ordner/{gid}", json={"interval_months": None}).status_code == 200
        # … und auch eine kürzere Vorgabe im Katalog (Produktintervall).
        d = w.post("/api/material/artikel", json={"product_id": ids["hms"], "folder_id": gid}).json["artikel"]
        assert k["katalog"].put(f"/api/material/produkte/{ids['hms']}", json={"interval_months": 6}).status_code == 200
        assert w.get(f"/api/material/artikel/{d['id']}").json["artikel"]["next_due_on"] == plus_monate(heute, 6).isoformat()

        # 3. Eine Kategorie verliert ihr Intervall nicht, solange Produkte davon erben.
        r = adm.put(f"/api/material/kategorien/{ids['gurte']}", json={"default_interval_months": None})
        assert r.status_code == 409 and "Gurt Alpha" in r.json["error"], r.get_json()
        assert adm.put(f"/api/material/kategorien/{ids['gurte']}", json={"parent_id": None}).status_code == 200  # Umhängen geht
        # Ohne Fälligkeit (Altbestand) lässt sich keine beliebige setzen.
        with app.app_context():
            from app import db
            db.execute("UPDATE mat_item SET next_due_on = NULL WHERE id = ?", (d["id"],))
        assert w.put(f"/api/material/artikel/{d['id']}", json={"next_due_on": "2099-01-01"}).status_code == 400
        assert w.put(f"/api/material/artikel/{d['id']}", json={"next_due_on": heute.isoformat()}).status_code == 200

        # 4. + 5. Lebensende: vorgezogen bleibt vorgezogen – nicht zurückschiebbar, leer behält, Korrekturen
        # an der Lebensdauer hin und zurück ändern nichts daran.
        g = w.post("/api/material/artikel", json={"product_id": ids["gurt"], "folder_id": gid, "manufactured_on": "2020-03"}).json["artikel"]
        assert g["retire_by"] == "2030-03-01"
        assert w.put(f"/api/material/artikel/{g['id']}", json={"retire_by": "2029-01-01"}).json["artikel"]["retire_by"] == "2029-01-01"
        r = w.put(f"/api/material/artikel/{g['id']}", json={"retire_by": "2030-03-01"})
        assert r.status_code == 400 and "vorziehen" in r.json["error"]
        assert w.put(f"/api/material/artikel/{g['id']}", json={"retire_by": ""}).json["artikel"]["retire_by"] == "2029-01-01"
        kp = k["katalog"]
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"lifetime_years": 8}).status_code == 200
        assert w.get(f"/api/material/artikel/{g['id']}").json["artikel"]["retire_by"] == "2028-03-01"
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"lifetime_years": 10}).status_code == 200
        a2 = w.get(f"/api/material/artikel/{g['id']}").json["artikel"]
        assert a2["retire_by"] == "2029-01-01" and a2["lebensdauer"]["vorgezogen"], a2["lebensdauer"]
        # Herstelldatum hin und zurück: dasselbe.
        assert w.put(f"/api/material/artikel/{g['id']}", json={"manufactured_on": "2018-03"}).json["artikel"]["retire_by"] == "2028-03-01"
        assert w.put(f"/api/material/artikel/{g['id']}", json={"manufactured_on": "2020-03"}).json["artikel"]["retire_by"] == "2029-01-01"

        # 6. Ausgesonderte Artikel bleiben, wie sie sind – auch wenn sich die Lebensdauer am Produkt ändert.
        with app.app_context():
            db.execute("UPDATE mat_item SET lock_state = 'ausgesondert', folder_id = ? WHERE id = ?", (system["ausgesondert"], g["id"]))
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"lifetime_years": 12}).status_code == 200
        assert w.get(f"/api/material/artikel/{g['id']}").json["artikel"]["retire_by"] == "2029-01-01"

        # 8. Genau ein Treffer, aber Seite 2: leere Liste statt 500.
        r = w.get(f"/api/material/suche?q={a['inventory_no']}&seite=2")
        assert r.status_code == 200 and r.json["treffer"] == [] and r.json["eindeutig"] is None, r.get_json()
        # 9. Steuerzeichen im Suchbegriff: kein 500.
        for url in ("/api/material/suche?q=abc%00def", "/api/material/suche?q=ab%00", "/api/material/produkte?q=abc%00def",
                    "/materialablage/suche?q=abc%00def"):
            assert w.get(url).status_code in (200, 400), url
        # 15. Negative Seitengröße wird geklemmt, nicht „alles“.
        assert len(w.get("/api/material/faellig?status=einsatzbereit,ueberfaellig,bald_faellig&pro_seite=-1").json["artikel"]) <= 1
        assert w.get(f"/api/material/ordner/{gid}?pro_seite=-5").status_code == 200

        # 10. Jede Dokumentversion hat höchstens einen Nachfolger – auch direkt in der Datenbank.
        r = kp.post(f"/api/material/produkte/{ids['hms']}/dokumente", json={"kind": "datenblatt", "title": "D", "url": "https://x.example/d"})
        doc = r.json["dokument_id"]
        assert kp.post(f"/api/material/dokumente/{doc}/version", json={"url": "https://x.example/d2"}).status_code == 201
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            conn.execute("INSERT INTO mat_product_document (product_id, kind, title, url, valid_from, replaces_id, uploaded_at) "
                         "VALUES (?, 'datenblatt', 'Zweiter', 'https://x.example/d3', '2026-01-01', ?, 'x')", (ids["hms"], doc))
            raise AssertionError("zweiter Nachfolger ging durch")
        except sqlite3.IntegrityError:
            pass
        conn.rollback(); conn.close()

        # 11. Gleichzeitig A→B und B→A: nie ein Zyklus.
        fa = w.post("/api/material/ordner", json={"name": "A", "kind": "standort", "parent_id": gid}).json["ordner"]["id"]
        fb = w.post("/api/material/ordner", json={"name": "B", "kind": "standort", "parent_id": gid}).json["ordner"]["id"]
        c1, c2 = anmelden(app, "wart@example.org", "passwort1"), anmelden(app, "wart@example.org", "passwort1")
        for _ in range(8):
            t1 = threading.Thread(target=lambda: c1.post(f"/api/material/ordner/{fa}/verschieben", json={"parent_id": fb}))
            t2 = threading.Thread(target=lambda: c2.post(f"/api/material/ordner/{fb}/verschieben", json={"parent_id": fa}))
            t1.start(); t2.start(); t1.join(); t2.join()
            baum = {o["id"]: o["parent_id"] for o in w.get("/api/material/ordner").json["ordner"]}
            for start in (fa, fb):
                x, gesehen = start, set()
                while x is not None:
                    assert x not in gesehen, "Zyklus im Ordnerbaum"
                    gesehen.add(x); x = baum[x]
            for f in (fa, fb):
                w.post(f"/api/material/ordner/{f}/verschieben", json={"parent_id": gid})

        # 12. „Bald fällig“ ab 0 Tagen heißt: nur am Fälligkeitstag – nicht stillschweigend 30.
        assert adm.put("/api/admin/einstellungen", json={"werte": {"MATERIAL_BALD_FAELLIG_TAGE": "0"}}).status_code == 200
        assert w.get("/api/material/start").json["schwelle_tage"] == 0

        # 13. Ohne Zugang zum Modul verrät die Schnittstelle nicht, welche Artikel es gibt.
        assert k["nutzer"].get(f"/api/material/artikel/{a['id']}").status_code == 403
        assert k["nutzer"].get("/api/material/artikel/999999").status_code == 403

        # 14. Eine Urkundennummer aus unsichtbaren Zeichen ist keine.
        nid = [u for u in adm.get("/api/admin/users").json["users"] if u["email"] == "nutzer@example.org"][0]["id"]
        for unsichtbar in ("​", "﻿­", "⁠ -"):
            r = adm.put(f"/api/admin/users/{nid}", json={"mat_pruefer": True, "urkundennummer": unsichtbar})
            assert r.status_code == 400, (repr(unsichtbar), r.get_json())
        r = adm.put(f"/api/admin/users/{nid}", json={"mat_pruefer": True, "urkundennummer": "​1012-7​"})
        assert r.status_code == 200 and r.json["user"]["urkundennummer"] == "1012-7", r.get_json()

    # 7. Import: Namen werden vereinheitlicht wie beim Speichern – der zweite Lauf findet alles wieder.
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        datei = os.path.join(tmp, "k.json")
        daten = {"format": "stroemis-material-katalog", "version": 1,
                 "kategorien": [{"name": "PSA  gegen   Absturz", "unterkategorien": [{"name": "Gurte", "materialart": "textil", "intervall_monate": 12}]}],
                 "produkte": [{"kategorie": ["PSA gegen  Absturz", " Gurte"], "hersteller": "X", "modell": "Y", "materialart": "textil",
                               "lebensdauer_jahre": 10}],
                 "formulare": [{"kategorie": "PSA gegen Absturz / Gurte", "titel": "Doppelt  Leer", "punkte": [{"text": "P", "art": "yesno", "soll": "ja"}]}]}
        with open(datei, "w", encoding="utf-8") as fh:
            json.dump(daten, fh)
        runner = app.test_cli_runner()
        r1 = runner.invoke(args=["material", "import-catalog", datei])
        assert r1.exit_code == 0, r1.output
        r2 = runner.invoke(args=["material", "import-catalog", datei])
        assert r2.exit_code == 0 and "Kategorien  neu 0" in r2.output and "Formulare   neu 0, unveraendert 1" in r2.output, r2.output
    print("Review-Befunde nachgestellt und behoben.")


# --- Lieferung 2: Prüfung ---------------------------------------------------------------------------------

def test_sperre_und_aussonderung():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        gid, system = gliederung(w)
        lager = w.post("/api/material/ordner", json={"name": "Lager", "kind": "standort", "parent_id": gid}).json["ordner"]["id"]
        h = _heute()
        bestand_vorher = w.get("/api/material/start").json["bestand"]
        # Textil nach Ablauf der Lebensdauer: „einsatzbereit“ ist nicht mehr wählbar.
        alt = neuer_artikel(w, ids["gurt"], lager, manufactured_on=f"{h.year - 11}-01")
        assert alt["status"] == "lebensdauer"
        # Der Materialwart sondert nur aus, was ein Prüfer vorher gesperrt hat.
        r = w.post(f"/api/material/artikel/{alt['id']}/aussondern", json={"grund": "lebensdauer"})
        assert r.status_code == 409 and "gesperrte" in r.json["error"], r.get_json()
        pr = starten(p1, alt["id"]).json["pruefung"]
        assert pr["lebensdauer"]["erreicht"] and pr["einsatzbereit_gesperrt"], pr
        p1.put(f"/api/material/pruefungen/{pr['id']}/punkte/{punkte_von(pr)['Testpunkt Messwert']}", json={"wert": "1"})
        r = abschluss(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 400 and "Lebensende" in r.json["error"], r.get_json()
        # Prüfer sondern seit Schritt 28 nicht aus; „aussondern empfohlen“ braucht ohne Mangel einen Grund und sperrt.
        r = abschluss(p1, pr["id"], ergebnis="aussondern", grund="Lebensdauer überschritten")
        assert r.status_code == 400 and "aussondern empfohlen" in r.json["error"], r.get_json()
        r = abschluss(p1, pr["id"], ergebnis="aussondern_empfohlen")
        assert r.status_code == 400 and "Grund" in r.json["error"], r.get_json()
        r = abschluss(p1, pr["id"], ergebnis="aussondern_empfohlen", grund="Lebensdauer überschritten")
        assert r.status_code == 200, r.get_json()
        assert w.get(f"/api/material/artikel/{alt['id']}").json["artikel"]["lock_state"] == "gesperrt"
        assert w.post(f"/api/material/artikel/{alt['id']}/aussondern", json={"grund": "lebensdauer"}).status_code == 200
        a = w.get(f"/api/material/artikel/{alt['id']}").json["artikel"]
        assert a["status"] == "ausgesondert" and a["folder_id"] == system["ausgesondert"], a
        # Die Aussonderung ist ein eigener Vorgang (durch den Materialwart, ohne „Grundlage“).
        assert [x["art"] for x in a["pruefungen"]] == ["aussonderung", "eingang"], a["pruefungen"]
        assert a["pruefungen"][0]["basis_id"] is None and a["pruefungen"][0]["ergebnis"] == "aussondern"
        # Ausgesondert: zählt nicht mehr als Bestand, wird nicht mehr geprüft, gesperrt oder bearbeitet.
        assert w.get("/api/material/start").json["bestand"] == bestand_vorher
        assert starten(p1, alt["id"]).status_code == 409
        assert p1.post(f"/api/material/artikel/{alt['id']}/sperren", json={"grund": "verlust"}).status_code == 409
        assert w.put(f"/api/material/artikel/{alt['id']}", json={"notes": "x"}).status_code == 409

        # Metall: Sperre ohne Prüfung nur durch Prüfer, Aussonderung danach durch den Materialwart. Seit 01.11.2026 nur
        # noch mit „verlust“ und „rueckruf“ – Beschädigung und Sturzbelastung gehen über „Mangel melden“.
        b = neuer_artikel(w, ids["hms"], lager)
        assert w.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "rueckruf"}).status_code == 403
        assert p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "unfug"}).status_code == 400
        for alt_grund in ("sturz", "beschaedigung"):
            r = p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": alt_grund, "text": "Platzhalter"})
            assert r.status_code == 400 and "„Mangel melden“" in r.json["error"], r.get_json()
        r = p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "rueckruf", "text": "Platzhalter Rückruf"})
        assert r.status_code == 200, r.get_json()
        a = r.json["artikel"]
        assert a["status"] == "gesperrt" and a["folder_id"] == system["gesperrt"] and a["origin_folder_id"] == lager, a
        assert a["lock_state"] == "gesperrt" and a["lock_reason"] == "Rückruf: Platzhalter Rückruf"
        assert p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "verlust"}).status_code == 409
        # Aussondern darf der Prüfer ohne Prüfung nicht – das ist Sache des Materialwarts.
        assert p1.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "irreparabel"}).status_code == 403
        morgen = (h + timedelta(days=1)).isoformat()
        assert w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "irreparabel", "datum": morgen}).status_code == 400
        # Nach einer direkten Sperre erst nach einer Prüfung (Schritt 28).
        assert w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "irreparabel"}).status_code == 409
        pr = starten(p1, b["id"]).json["pruefung"]
        assert abschluss(p1, pr["id"], ergebnis="instandsetzen", grund="Riss").status_code == 200
        r = w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "irreparabel", "bemerkung": "Bruch"})
        assert r.status_code == 200, r.get_json()
        a = r.json["artikel"]
        # Seit Phase 2 behält ein ausgesonderter Artikel seine Herkunft – sie ist seine Heimat (Rechte, Export).
        assert a["status"] == "ausgesondert" and a["folder_id"] == system["ausgesondert"] and a["origin_folder_id"] == lager
        assert a["pruefungen"][0]["art"] == "aussonderung" and a["pruefungen"][0]["grund"] == "irreparabel"
        assert a["pruefungen"][0]["pruefer"] == "wart"
        # Verlust: Der Prüfer sperrt ohne Prüfung mit Grund „Verlust“, der Materialwart sondert aus.
        c = neuer_artikel(w, ids["hms"], lager, serial_no="V-1")
        a = p1.post(f"/api/material/artikel/{c['id']}/sperren", json={"grund": "verlust"}).json["artikel"]
        assert a["lock_state"] == "verloren" and a["status"] == "gesperrt", a
        a = w.post(f"/api/material/artikel/{c['id']}/aussondern", json={"grund": "verlust"}).json["artikel"]
        assert a["status"] == "ausgesondert"
        # Im Ordner „Ausgesondert“ liegen beide samt Lebenslauf; im Bestand zählen sie nicht.
        inhalt = w.get(f"/api/material/ordner/{system['ausgesondert']}").json["ordner"]
        assert {x["id"] for x in inhalt["artikel"]} == {alt["id"], b["id"], c["id"]}
        assert w.get("/api/material/start").json["bestand"] == bestand_vorher
        # Ein Entwurf blockiert Sperre und Aussonderung: Darüber entscheidet die laufende Prüfung.
        d = neuer_artikel(w, ids["hms"], lager, serial_no="E-1")
        starten(p1, d["id"])
        r = p1.post(f"/api/material/artikel/{d['id']}/sperren", json={"grund": "verlust"})
        assert r.status_code == 409 and "In Prüfung bei" in r.json["error"], r.get_json()
    print("Sperr- und Aussonderungstest bestanden.")


def test_migration_lieferung2():
    """Eine Datenbank aus Lieferung 1 (Schemaversion 1) kommt mit allen Zeilen auf Version 2."""
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        make_app(tmp)
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        for t in sorted(r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")):
            if t.startswith("mat_") and not t.endswith(("_data", "_idx", "_config", "_docsize", "_content")):
                conn.execute(f"DROP TABLE IF EXISTS {t}")
        conn.execute("DROP TABLE IF EXISTS mat_meta")
        conn.execute("CREATE TABLE mat_meta (schluessel TEXT PRIMARY KEY, wert TEXT NOT NULL)")
        for sql in models.SCHRITT_1:
            conn.execute(sql)
        conn.executemany("INSERT INTO mat_meta VALUES (?, ?)", [("schema_version", "1"), ("inventar_zaehler", "2"),
                                                               ("volltext", "0")])
        ts = "2026-10-16T08:00:00+00:00"
        conn.execute("INSERT INTO mat_category (id, name, created_at, updated_at) VALUES (1, 'K', ?, ?)", (ts, ts))
        conn.execute("INSERT INTO mat_product (id, category_id, manufacturer, model, dedupe_key, material_kind, interval_months, "
                     "created_at, updated_at) VALUES (1, 1, 'H', 'M', 'hm', 'metall_hardware', 12, ?, ?)", (ts, ts))
        conn.execute("INSERT INTO mat_folder (id, name, kind, created_at, updated_at) VALUES (1, 'G', 'gliederung', ?, ?)", (ts, ts))
        for iid in (1, 2):
            conn.execute("INSERT INTO mat_item (id, product_id, folder_id, serial_no, inventory_no, next_due_on, qr_token, "
                         "created_at, updated_at) VALUES (?, 1, 1, ?, ?, '2027-01-01', ?, ?, ?)",
                         (iid, f"S{iid}", f"M-00000{iid}", f"tok{iid}", ts, ts))
        conn.execute("INSERT INTO mat_inspection (id, item_id, inspected_on, kind, result, completed_at, created_at, updated_at) "
                     "VALUES (1, 1, '2026-05-01', 'periodisch', 'einsatzbereit', ?, ?, ?)", (ts, ts, ts))
        conn.execute("INSERT INTO mat_inspection (id, item_id, inspected_on, kind, created_at, updated_at) "
                     "VALUES (2, 2, '2026-06-01', 'periodisch', ?, ?)", (ts, ts))
        conn.execute("INSERT INTO mat_inspection_result (inspection_id, checklist_text, editor) VALUES (1, 'a', 'yesno'), "
                     "(2, 'b', 'yesno')")
        conn.execute("INSERT INTO mat_inspection_attachment (inspection_id, kind, file_path, sha256, uploaded_at) "
                     "VALUES (1, 'sonstiges', 'x.pdf', '00', ?)", (ts,))
        conn.execute("INSERT INTO mat_product_document (id, product_id, kind, title, url, valid_from, uploaded_at) "
                     "VALUES (7, 1, 'gebrauchsanleitung', 'Anleitung', 'https://example.org/a.pdf', '2026-01-01', ?)", (ts,))
        conn.commit()
        conn.close()
        app = make_app(tmp)
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == str(models.SCHEMA_VERSION)
        # Schritt 3: Dokumente bleiben; eins hängt jetzt an Produkt oder Kategorie, nie an beidem oder keinem.
        assert conn.execute("SELECT id, product_id, category_id, title FROM mat_product_document").fetchall() == \
            [(7, 1, None, "Anleitung")]
        conn.execute("INSERT INTO mat_product_document (category_id, kind, title, url, valid_from, uploaded_at) "
                     "VALUES (1, 'pflegehinweis', 'Pflege', 'https://example.org/p.pdf', '2026-01-01', ?)", (ts,))
        for falsch in ("NULL, NULL", "1, 1"):
            try:
                conn.execute(f"INSERT INTO mat_product_document (product_id, category_id, kind, title, url, valid_from, "
                             f"uploaded_at) VALUES ({falsch}, 'sonstiges', 'x', 'https://example.org/x', '2026-01-01', ?)", (ts,))
                raise AssertionError("Dokument ohne bzw. mit zwei Zielen angenommen: " + falsch)
            except sqlite3.IntegrityError:
                pass
        conn.rollback()
        assert conn.execute("SELECT id, item_id, kind, result FROM mat_inspection ORDER BY id").fetchall() == \
            [(1, 1, "periodisch", "einsatzbereit"), (2, 2, "periodisch", None)]
        assert conn.execute("SELECT COUNT(*) FROM mat_inspection_result").fetchone()[0] == 2
        assert conn.execute("SELECT COUNT(*) FROM mat_inspection_attachment").fetchone()[0] == 1
        # Wer schon geprüft wurde, ist nicht „neu“; wer nur einen Entwurf hat, schon.
        assert conn.execute("SELECT id, last_inspected_on FROM mat_item ORDER BY id").fetchall() == [(1, "2026-05-01"), (2, None)]
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        # Schritt 4: die Tabelle für Produktmeldungen; eine Ablehnung braucht eine Begründung.
        assert conn.execute("SELECT COUNT(*) FROM mat_product_request").fetchone()[0] == 0
        # Schritt 5: Durchgänge lassen sich abbrechen.
        assert "aborted" in {r[1] for r in conn.execute("PRAGMA table_info(mat_round)")}
        try:
            conn.execute("INSERT INTO mat_product_request (manufacturer, model, dedupe_key, status, created_at, resolved_at) "
                         "VALUES ('H', 'M', 'h|m|', 'abgelehnt', ?, ?)", (ts, ts))
            raise AssertionError("Ablehnung ohne Begründung angenommen")
        except sqlite3.IntegrityError:
            pass
        conn.rollback()              # sonst bliebe die Transaktion offen, und das Pragma unten wirkte nicht
        # Die Eingangsprüfung ist jetzt eine erlaubte Art; der Entwurf je Artikel bleibt einzig.
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("INSERT INTO mat_inspection (item_id, inspected_on, kind, created_at, updated_at) "
                     "VALUES (1, '2026-10-17', 'eingang', ?, ?)", (ts, ts))
        try:
            conn.execute("INSERT INTO mat_inspection (item_id, inspected_on, kind, created_at, updated_at) "
                         "VALUES (1, '2026-10-17', 'periodisch', ?, ?)", (ts, ts))
            raise AssertionError("zweiter offener Entwurf angenommen")
        except sqlite3.IntegrityError:
            pass
        # Seit Schritt 6 (Lieferung 3) ist eine abgeschlossene Prüfung unlöschbar – auch per SQL; ihre Befunde und
        # Anhänge ebenso. Ein Entwurf nimmt beim Löschen seine Befunde mit.
        for sql in ("DELETE FROM mat_inspection WHERE id = 1", "DELETE FROM mat_inspection_result WHERE inspection_id = 1",
                    "DELETE FROM mat_inspection_attachment WHERE inspection_id = 1",
                    "UPDATE mat_inspection SET remarks = 'nachträglich' WHERE id = 1"):
            try:
                conn.execute(sql)
                raise AssertionError("abgeschlossene Prüfung geändert: " + sql)
            except sqlite3.IntegrityError as exc:
                assert "unveränderlich" in str(exc), exc
        conn.execute("DELETE FROM mat_inspection WHERE id = 2")
        assert conn.execute("SELECT COUNT(*) FROM mat_inspection_result WHERE inspection_id = 2").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM mat_inspection_attachment").fetchone()[0] == 1
        conn.rollback()
        conn.close()
        # Ein zweiter Start ändert nichts mehr.
        make_app(tmp)
        with app.app_context():
            from app import db
            assert db.query("SELECT COUNT(*) AS n FROM mat_inspection", one=True)["n"] == 2
    print("Migrationstest Lieferung 2 bestanden.")


# --- Meldungen fehlender Produkte ----------------------------------------------------------------------

# --- Lieferung 3: Nachweis ----------------------------------------------------------------------------------

ST_VERA = "/home/harness/devtools/bin/st-vera"


def pdfa_pruefer():
    """Der Aufruf, mit dem die Tests ein PDF als PDF/A prüfen (Datei als letztes Argument; bestanden: Rückgabewert 0 und
    „PASS“ in der Ausgabe) – st-vera auf dem Entwicklungsrechner, sonst veraPDF selbst, wenn VERAPDF den Aufruf nennt
    (in GitHub Actions: java -cp …/* org.verapdf.apps.GreenfieldCliWrapper, siehe tests/verapdf/pom.xml); sonst None,
    dann prüfen die Tests nur die Kennung in den XMP-Daten."""
    import shlex
    if os.path.exists(ST_VERA):
        return [ST_VERA]
    if os.environ.get("VERAPDF"):
        return shlex.split(os.environ["VERAPDF"]) + ["--format", "text"]
    return None


def test_aussonderungsprotokoll():
    """Jede Aussonderung hat ihr eigenes festgeschriebenes Protokoll – aus der Prüfung und durch den Materialwart."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        gid, system = gliederung(w)
        h = _heute()
        alt = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{h.year - 11}-01")
        pr = starten(p1, alt["id"]).json["pruefung"]
        p1.put(f"/api/material/pruefungen/{pr['id']}/punkte/{punkte_von(pr)['Testpunkt Messwert']}", json={"wert": "1"})
        r = festschreiben(p1, pr["id"], ergebnis="aussondern_empfohlen", grund="Lebensdauer überschritten")
        assert r.status_code == 200, r.get_json()
        # Seit Schritt 28 sondert der Materialwart nach der Empfehlung aus.
        assert w.post(f"/api/material/artikel/{alt['id']}/aussondern", json={"grund": "lebensdauer"}).status_code == 200
        lauf = w.get(f"/api/material/artikel/{alt['id']}").json["artikel"]["pruefungen"]
        aus, pruef = lauf[0], lauf[1]
        jahr = h.year
        assert aus["art"] == "aussonderung" and aus["protokoll"]["id"] == f"A-{jahr}-{aus['id']:06d}", aus
        assert pruef["protokoll"]["id"] == f"P-{jahr}-{pr['id']:06d}"
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, aus["id"])["pdf_path"]))))
        assert "Aussonderungsprotokoll" in text and pruef["protokoll"]["id"] in text and "Lebensdauer überschritten" in text
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, pr["id"])["pdf_path"]))))
        assert "aussondern empfohlen" in text and "Der Prüfer empfiehlt" in text, text[:800]
        # Ein ausgesonderter Artikel lässt sich nicht berichtigen.
        assert p1.post(f"/api/material/pruefungen/{pr['id']}/berichtigen", json={"grund": "x"}).status_code == 409
        # Durch den Materialwart: nur mit hinterlegter Unterschrift.
        b = neuer_artikel(w, ids["hms"], gid)
        assert p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "verlust"}).status_code == 200
        assert w.delete("/api/material/unterschrift", headers=H).status_code == 200
        r = w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "verlust", "bemerkung": "Seit Übung weg"})
        assert r.status_code == 403 and "Unterschrift" in r.json["error"], r.get_json()
        unterschreiben(w)
        r = w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "verlust", "bemerkung": "Seit Übung weg"})
        assert r.status_code == 200, r.get_json()
        aid = r.json["aussonderung"]
        zeile = protokoll_zeile(app, aid)
        assert zeile["protocol_id"] == f"A-{jahr}-{aid:06d}" and zeile["locked_login"] == "wart@example.org"
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, zeile["pdf_path"]))))
        assert "Verlust" in text and "Seit Übung weg" in text and "Materialwart" in text and b["inventory_no"] in text
        assert "verloren" in text, text[:900]
        r = k["fuehrung"].get(f"/materialablage/pruefung/{aid}/pdf")
        assert r.status_code == 200 and r.mimetype == "application/pdf"
    print("Aussonderungsprotokolltest bestanden.")


if __name__ == "__main__":
    test_migration()
    test_import()
    test_review_befunde()
    test_sperre_und_aussonderung()
    test_migration_lieferung2()
    test_aussonderungsprotokoll()
