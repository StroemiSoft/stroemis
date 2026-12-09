"""Rauchtest für das Modul „Material“ (ohne Browser):  python tests/test_material.py  oder  pytest tests/test_material.py

Lieferung 1 – Fundament: Migration, Rollen, Katalog mit Dokumenten und Formularen, Ordnerbaum mit
Systemordnern, Artikel mit vergebenen Nummern, Suche, Journal und Katalogimport. Ordner, Artikel und Monatsangaben
stehen seit dem 09.12.2026 in tests/test_mat_bestand.py, Prüfen, Festschreiben, Berichtigung und Unterschrift in
tests/test_mat_pruefung.py. Alle Namen, Hersteller und Prüfpunkte hier sind erfunden und
nur für den Test da."""
import io
import json
import os
import sqlite3
import sys
import tempfile
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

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


# --- 2. Rollen und Rechte ------------------------------------------------------------------------------

def test_rollen():
    """Stufen und Häkchen aus der Nutzerverwaltung und was jede Rolle angeboten bekommt. Seit der Nachbesserung
    „Modulstufe“ (Schritt 10) gibt die Stufe in der Materialablage den Zugang (Mitglied) bzw. alles (Verwaltung); Bestand
    gibt es für Mitglieder nur über Freigaben je Ordner (hier die Standardfreigaben von gliederung)."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm = k["adm"]
        gid, _ = gliederung(adm)
        # Das Häkchen „Prüfer“ geht auch ohne Urkundennummer (die trägt der Prüfer selbst im Profil ein, Lieferung 5) –
        # beim Anlegen wie beim Ändern; prüfen darf das Konto aber erst mit Nummer (und Prüffreigabe).
        r = adm.post("/api/admin/users", json={"email": "ohne@example.org", "password": "passwort1", "name": "Ohne Nummer",
                                               "mat_pruefer": True, "rechte": {"material": 0}})
        assert r.status_code == 201 and r.json["user"]["mat_pruefer"] and not r.json["user"]["urkunde_gueltig"], r.get_json()
        # Das Häkchen allein gibt keinen Modulzugang mehr – erst mit der Stufe Mitglied.
        assert r.json["user"]["rechte"]["material"] == 0
        ohne_id = r.json["user"]["id"]
        ohne = anmelden(app, "ohne@example.org", "passwort1")
        r = ohne.get("/api/material/start")
        assert r.status_code == 403 and "nicht freigeschaltet" in r.json["error"], r.get_json()
        assert adm.put(f"/api/admin/users/{ohne_id}", json={"rechte": {"material": 1}}).status_code == 200
        d = ohne.get("/api/material/start").json["darf"]
        assert d["pruefen"] is False and d["lesen"] is False and d["pruefer_haekchen"] and not d["qualifiziert"], d
        nutzer_id = k["nutzer_id"]
        r = adm.put(f"/api/admin/users/{nutzer_id}", json={"mat_pruefer": True, "urkundennummer": "   "})
        assert r.status_code == 200 and r.json["user"]["urkundennummer"] == "", r.get_json()
        # Die Schnittstelle nimmt „urkundennummer“ weiter an (Skripte, Tests) – geprüft wie im Profil.
        r = adm.put(f"/api/admin/users/{nutzer_id}", json={"urkundennummer": " - "})
        assert r.status_code == 400 and "Urkundennummer" in r.json["error"], r.get_json()
        # Mit Urkundennummer qualifiziert – aber ohne Stufe wirkt das nicht: kein Zugang, nicht qualifiziert.
        r = adm.put(f"/api/admin/users/{nutzer_id}", json={"mat_pruefer": True, "urkundennummer": "1012-0815"})
        assert r.status_code == 200 and r.json["user"]["rechte"]["material"] == 0 and r.json["user"]["mat_pruefer"], r.get_json()
        assert r.json["user"]["urkunde_gueltig"]
        assert k["nutzer"].get("/api/material/start").status_code == 403
        # Mit Stufe Mitglied: Modulzugang, qualifiziert; prüfen erst mit einer Prüffreigabe am Ordner.
        r = adm.put(f"/api/admin/users/{nutzer_id}", json={"rechte": {"material": 1}})
        assert r.status_code == 200 and r.json["user"]["rechte"]["material"] == 1, r.get_json()
        d = k["nutzer"].get("/api/material/start").json["darf"]
        assert d["qualifiziert"] and not d["pruefen"] and not d["lesen"], d
        # Stufe 0 nimmt den Zugang wieder – Häkchen und Urkundennummer bleiben gespeichert, wirken aber nicht.
        r = adm.put(f"/api/admin/users/{nutzer_id}", json={"rechte": {"material": 0}})
        assert r.status_code == 200 and r.json["user"]["rechte"]["material"] == 0 and r.json["user"]["mat_pruefer"], r.get_json()
        assert k["nutzer"].get("/api/material/start").status_code == 403
        assert adm.put(f"/api/admin/users/{nutzer_id}", json={"mat_pruefer": False}).status_code == 200
        # Das Häkchen „Produktkatalogpfleger“ gibt es nicht mehr – wer es schickt, erfährt es.
        r = adm.put(f"/api/admin/users/{nutzer_id}", json={"mat_katalog": True})
        assert r.status_code == 400 and "Verwaltung" in r.json["error"], r.get_json()
        # Die Rollenänderungen stehen im Journal des Moduls – mit dem Häkchen geht auch die Urkundennummer (Lieferung 5).
        with app.app_context():
            from app import db
            eintraege = db.query("SELECT * FROM mat_audit WHERE entity = 'user' AND entity_id = ? ORDER BY id", (nutzer_id,))
        assert [json.loads(e["after_json"]) for e in eintraege] == [{"mat_pruefer": 1},
                                                                    {"urkundennummer": "1012-0815"},
                                                                    {"recht_material": 1}, {"recht_material": 0},
                                                                    {"mat_pruefer": 0, "urkundennummer": ""}], eintraege

        # Was jede Rolle in der Oberfläche angeboten bekommt – „irgendwo“; am Objekt steht „darf“ (der Server prüft
        # trotzdem jede Aktion).
        def darf(c):
            r = c.get("/api/material/start")
            if r.status_code != 200:
                return r.status_code
            d = dict(r.json["darf"])
            assert isinstance(d.pop("uid"), int)          # eigene Kennung: „meine Prüfung“, „in Prüfung bei mir“
            return d
        assert darf(k["fuehrung"]) == {"lesen": True, "grund": True, "verwalten": False, "pruefen": False, "katalog": False,
                                       "alles": False, "gliederung_anlegen": False, "qualifiziert": False,
                                       "urkundennummer": "", "pruefer_haekchen": False, "unterschrift": False,
                                       "recherche": False}
        assert darf(k["wart"])["verwalten"] and not darf(k["wart"])["pruefen"] and not darf(k["wart"])["alles"]
        assert not darf(k["wart"])["katalog"]
        assert darf(k["pruefer"])["pruefen"] and darf(k["pruefer"])["qualifiziert"] and not darf(k["pruefer"])["verwalten"]
        # Die Material-Verwaltung (ohne Plattform-Verwaltung): Katalog, alles, Gliederungen – prüfen nie von selbst. Den
        # Reiter „Recherche“ im Produktdialog (22.11.2026) gibt es nur mit API-Schlüssel – hier keiner.
        assert darf(k["katalog"]) == {"lesen": True, "grund": True, "verwalten": True, "pruefen": False, "katalog": True,
                                      "alles": True, "gliederung_anlegen": True, "qualifiziert": False,
                                      "urkundennummer": "", "pruefer_haekchen": False, "unterschrift": False,
                                      "recherche": False}
        # Admin (Plattform-Verwaltung): auch Material-Verwaltung – Prüfer aber nie von selbst.
        assert darf(adm) == {"lesen": True, "grund": True, "verwalten": True, "pruefen": False, "katalog": True,
                             "alles": True, "gliederung_anlegen": True, "qualifiziert": False,
                             "urkundennummer": "", "pruefer_haekchen": False, "unterschrift": False,
                             "recherche": False}
        assert darf(k["nutzer"]) == 403
        # Die Stufe für Kopfleiste, Startweiche und Profil ist die gespeicherte (die Plattform-Verwaltung hat 3).
        stufen = {u["email"]: u["rechte"]["material"] for u in adm.get("/api/admin/users").json["users"]}
        assert {m: stufen[m + "@example.org"] for m in ("admin", "wart", "fuehrung", "katalog", "pruefer", "nutzer")} == \
            {"admin": 3, "wart": 1, "fuehrung": 1, "katalog": 3, "pruefer": 1, "nutzer": 0}, stufen
        # Ohne Namen kein Modulzugang – auch nicht mit Stufe und Freigabe. Die Nutzerverwaltung vergibt einem Konto ohne
        # Namen keine Stufe; ein Altkonto bekommt sie hier per SQL.
        c, uid = neues_konto(app, "namenlos@example.org", name="")
        with app.app_context():
            from app import db
            db.execute("UPDATE users SET recht_material = 1 WHERE id = ?", (uid,))
        freigeben(adm, gid, uid, "lesen")
        r = c.get("/api/material/start")
        assert r.status_code == 403 and "Namen" in r.json["error"], r.get_json()
        # Seiten: Modul nur mit Stufe; der Reiter erscheint nur dann.
        assert k["fuehrung"].get("/materialablage").status_code == 200
        assert 'href="/materialablage"' in k["fuehrung"].get("/materialablage").get_data(as_text=True)
        assert k["nutzer"].get("/materialablage").status_code == 403
        assert 'href="/materialablage"' not in k["nutzer"].get("/profil").get_data(as_text=True)
        r = app.test_client().get("/materialablage")
        assert r.status_code == 302 and "/login" in r.headers["Location"]
    print("Rollentest bestanden.")


# --- 3. Katalog: Rechte, Dubletten, Lebensdauer -------------------------------------------------------------

def test_katalog():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        gliederung(k["adm"])          # Zugang zum Modul gibt seit Phase 2 erst eine Freigabe (hier: an der Gliederung)
        neu = {"category_id": ids["karabiner"], "manufacturer": "Andere AG", "model": "Delta", "material_kind": "metall_hardware",
               "interval_months": 12}
        # Nur die Material-Verwaltung (hier mit und ohne Plattform-Verwaltung) ändert den Katalog; alle anderen 403.
        for wer in ("wart", "fuehrung", "pruefer", "nutzer"):
            c = k[wer]
            assert c.post("/api/material/produkte", json=neu).status_code == 403, wer
            assert c.put(f"/api/material/produkte/{ids['gurt']}", json={"model": "x"}).status_code == 403, wer
            assert c.post("/api/material/kategorien", json={"name": "X"}).status_code == 403, wer
            assert c.put(f"/api/material/kategorien/{ids['gurte']}", json={"norm": "x"}).status_code == 403, wer
            assert c.delete(f"/api/material/kategorien/{ids['karabiner']}", headers=H).status_code == 403, wer
            assert c.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "x"}).status_code == 403, wer
            assert c.post(f"/api/material/produkte/{ids['gurt']}/dokumente", data={"kind": "datenblatt", "file": (io.BytesIO(PDF), "d.pdf")},
                          headers=H, content_type="multipart/form-data").status_code == 403, wer
            assert c.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "b.jpg")}, headers=H,
                          content_type="multipart/form-data").status_code == 403, wer
        r = k["katalog"].post("/api/material/produkte", json=neu)
        assert r.status_code == 201, r.get_json()
        # Lesen dürfen alle mit Zugang zum Modul, ohne Zugang niemand.
        assert k["fuehrung"].get("/api/material/produkte?q=Delta").json["gesamt"] == 1
        assert k["nutzer"].get("/api/material/produkte").status_code == 403

        # Dublette Hersteller + Modell + Artikelnummer – auch in anderer Schreibweise.
        for variante in ({"manufacturer": "Testwerk", "model": "Gurt Alpha", "article_no": "GA-100"},
                         {"manufacturer": "testwerk ", "model": "GURT-ALPHA", "article_no": "ga 100"}):
            r = k["adm"].post("/api/material/produkte", json=dict(variante, category_id=ids["gurte"], material_kind="textil",
                                                                   lifetime_years=10))
            assert r.status_code == 409 and "schon im Katalog" in r.json["error"], r.get_json()
        # „-“ als Artikelnummer zählt als keine: zweimal „ohne Nummer“ ist eine Dublette.
        assert k["adm"].post("/api/material/produkte", json=dict(neu, model="Ohne", article_no="-")).status_code == 201
        assert k["adm"].post("/api/material/produkte", json=dict(neu, model="ohne", article_no=".")).status_code == 409
        # Auch beim Ändern: Ein Produkt darf nicht zur Dublette eines anderen werden.
        r = k["adm"].put(f"/api/material/produkte/{ids['hms']}", json={"manufacturer": "Testwerk", "model": "Gurt Alpha",
                                                                       "article_no": "GA-100"})
        assert r.status_code == 409

        # Lebensdauer: Pflicht bei textil, verboten bei Metall, bei „sonstiges“ nur mit Herstellerangabe.
        textil = {"category_id": ids["gurte"], "manufacturer": "Testwerk", "model": "Gurt Gamma", "material_kind": "textil"}
        r = k["adm"].post("/api/material/produkte", json=textil)
        assert r.status_code == 400 and "Lebensdauer" in r.json["error"], r.get_json()
        r = k["adm"].post("/api/material/produkte", json=dict(neu, model="Epsilon", lifetime_years=10))
        assert r.status_code == 400 and "Metall" in r.json["error"], r.get_json()
        sonst = dict(neu, model="Helm Zeta", material_kind="sonstiges", lifetime_years=10)
        r = k["adm"].post("/api/material/produkte", json=sonst)
        assert r.status_code == 400 and "Herstellerangabe" in r.json["error"]
        r = k["adm"].post("/api/material/produkte", json=dict(sonst, lifetime_source="Gebrauchsanleitung, Abschnitt 8"))
        assert r.status_code == 201, r.get_json()
        # Auch nachträglich: Ein Metallprodukt bekommt keine Lebensdauer.
        assert k["adm"].put(f"/api/material/produkte/{ids['hms']}", json={"lifetime_years": 5}).status_code == 400
        # Ohne Intervall am Produkt und in der Kategorie gibt es kein Produkt.
        r = k["adm"].post("/api/material/produkte", json=dict(neu, model="Kein Intervall", interval_months=None))
        assert r.status_code == 400 and "Prüfintervall" in r.json["error"]
        # Lebensdauer an einer Kategorie nur bei textil.
        r = k["adm"].post("/api/material/kategorien", json={"name": "Seile", "default_lifetime_years": 10})
        assert r.status_code == 400

        # Katalogsuche serverseitig mit Seiten; „Gurt“ findet auch Teilwörter, die Kategorie filtert mit Unterkategorien.
        r = k["fuehrung"].get("/api/material/produkte?q=urt&pro_seite=1&seite=1")
        assert r.json["gesamt"] == 1 and len(r.json["produkte"]) == 1, r.get_json()
        r = k["fuehrung"].get(f"/api/material/produkte?kategorie={ids['psa']}&pro_seite=2&seite=2")
        assert r.json["gesamt"] == 5 and len(r.json["produkte"]) == 2 and r.json["seite"] == 2, r.get_json()
    print("Katalogtest bestanden.")


# --- 6. Suche: seit dem 09.12.2026 in tests/test_mat_bestand.py::test_suche (Plan „Tests nach Funktion“) ------------


# --- 7. Journal ------------------------------------------------------------------------------------------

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


# --- 8. Formulare und Dokumente ------------------------------------------------------------------------------

def test_formulare_und_dokumente():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        kp = k["katalog"]
        punkte = [{"gruppe": "Kennzeichnung", "text": "Testpunkt A", "art": "yesno", "soll": "ja", "kritisch": True},
                  {"gruppe": "Zustand", "text": "Testpunkt B", "art": "yesno", "soll": "nein"},
                  {"text": "Bemerkung zum Test", "art": "text", "pflicht": False}]
        # Ja/Nein braucht einen Sollwert. („kritisch“ – bis 03.11.2026 nur an Ja/Nein-Punkten – wird übergangen.)
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "x",
                                                          "punkte": [{"text": "x", "art": "yesno"}]})
        assert r.status_code == 400 and "Sollwert" in r.json["error"]
        # Seit dem Formular-Pool (Schritt 38): ein Formular im Pool der Kategorie, Standard der Kategorie per Zuweisung.
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "Gurt generisch",
                                                          "punkte": punkte})
        assert r.status_code == 201, r.get_json()
        generisch = r.json["formular"]
        pool = generisch["formular_id"]
        assert generisch["version"] == 1 and not generisch["aktiv"] and len(generisch["punkte"]) == 3
        assert kp.post(f"/api/material/formulare/{generisch['id']}/aktivieren", json={}).status_code == 200
        assert kp.put(f"/api/material/formular-pool/{pool}/zuweisung", json={"kategorien": [ids["gurte"]], "produkte": []}).status_code == 200
        # Gilt für jedes Produkt der Kategorie – bis dem Produkt ein anderes zugewiesen ist.
        p = kp.get(f"/api/material/produkte/{ids['gurt']}").json["produkt"]
        assert p["formular"]["id"] == generisch["id"] and "Gurte" in p["formular"]["quelle"], p["formular"]
        spezifisch = kp.get(f"/api/material/formulare/{formular_neu(kp, {'produkt_id': ids['gurt']}, 'Gurt Alpha spezifisch', punkte[:1])}").json["formular"]
        p = kp.get(f"/api/material/produkte/{ids['gurt']}").json["produkt"]
        assert p["formular"]["id"] == spezifisch["id"] and p["formular"]["quelle"] == "dem Produkt zugewiesen"
        assert kp.put(f"/api/material/formular-pool/{spezifisch['formular_id']}/zuweisung",
                      json={"kategorien": [], "produkte": []}).status_code == 200
        assert kp.get(f"/api/material/produkte/{ids['gurt']}").json["produkt"]["formular"]["id"] == generisch["id"]
        # Neue Version übernimmt die Punkte; Aktivieren löst die alte ab – höchstens eine aktiv.
        r = kp.post("/api/material/formulare", json={"formular_id": pool})
        v2 = r.json["formular"]
        assert v2["version"] == 2 and [x["text"] for x in v2["punkte"]] == ["Testpunkt A", "Testpunkt B", "Bemerkung zum Test"]
        assert kp.post(f"/api/material/formulare/{v2['id']}/aktivieren", json={}).status_code == 200
        versionen = kp.get(f"/api/material/formulare?formular={pool}").json["formulare"]
        assert [(f["version"], f["aktiv"]) for f in versionen] == [(2, True), (1, False)]
        # Eine benutzte Version bleibt unverändert; geändert wird über eine neue.
        with app.app_context():
            from app import db
            db.execute("INSERT INTO mat_folder (name, kind, created_at, updated_at) VALUES ('G', 'gliederung', 'x', 'x')")
            db.execute("INSERT INTO mat_item (product_id, folder_id, serial_no, inventory_no, qr_token, created_at, updated_at) "
                       "VALUES (?, 1, 'S', 'M-999999', 't', 'x', 'x')", (ids["hms"],))
            db.execute("INSERT INTO mat_inspection (item_id, form_id, form_version, inspected_on, kind, created_at, updated_at) "
                       "VALUES (1, ?, 2, '2026-10-01', 'periodisch', 'x', 'x')", (v2["id"],))
        r = kp.put(f"/api/material/formulare/{v2['id']}", json={"titel": "geändert"})
        assert r.status_code == 409 and "neue Version" in r.json["error"]
        assert kp.delete(f"/api/material/formulare/{v2['id']}", headers=H).status_code == 409
        assert kp.get(f"/api/material/formulare/{v2['id']}").json["formular"]["benutzt"] is True
        assert kp.post("/api/material/formulare", json={"formular_id": pool}).json["formular"]["version"] == 3
        # Unbenutzt und inaktiv: löschbar; die Formularpflege steht im Journal.
        assert kp.delete(f"/api/material/formulare/{generisch['id']}", headers=H).status_code == 200
        journal = kp.get(f"/api/material/formulare/{v2['id']}").json["formular"]["journal"]
        assert [j["action"] for j in journal if j["entity"] == "form" and j["entity_id"] == v2["id"]][-2:] == [
            "aktiviert", "angelegt"], journal

        # Herstellerdokumente: PDF hochladen, neue Version, zurückziehen – am Produkt, für alle Artikel.
        def hoch(url, inhalt, name, **felder):
            return kp.post(url, data=dict(felder, file=(io.BytesIO(inhalt), name)), headers=H, content_type="multipart/form-data")
        r = hoch(f"/api/material/produkte/{ids['gurt']}/dokumente", PDF, "anleitung.pdf", kind="gebrauchsanleitung",
                 version="03/2024", valid_from="2024-03-01")
        assert r.status_code == 201, r.get_json()
        d1 = r.json["dokumente"][0]
        assert d1["gilt"] and d1["sha256"] and d1["datei"].startswith("/media/material/dok/")
        assert hoch(f"/api/material/produkte/{ids['gurt']}/dokumente", b"<html>x</html>", "boese.pdf", kind="datenblatt").status_code == 400
        assert hoch(f"/api/material/produkte/{ids['gurt']}/dokumente", b"MZ", "x.exe", kind="datenblatt").status_code == 400
        r = hoch(f"/api/material/dokumente/{d1['id']}/version", PDF + b"%v2", "anleitung-v2.pdf", version="09/2026")
        assert r.status_code == 201, r.get_json()
        docs = {d["id"]: d for d in r.json["dokumente"]}
        neu_id = r.json["dokument_id"]
        assert docs[neu_id]["gilt"] and not docs[d1["id"]]["gilt"] and docs[d1["id"]]["abgeloest_durch"] == neu_id
        assert docs[neu_id]["kind"] == "gebrauchsanleitung" and docs[neu_id]["title"] == "anleitung"
        assert hoch(f"/api/material/dokumente/{d1['id']}/version", PDF, "x.pdf").status_code == 409   # nur die neueste ersetzen
        r = kp.post(f"/api/material/produkte/{ids['gurt']}/dokumente", json={"kind": "datenblatt", "title": "Online",
                                                                             "url": "https://hersteller.example/blatt"})
        assert r.status_code == 201
        url_doc = [d for d in r.json["dokumente"] if d["url"]][0]
        assert kp.post(f"/api/material/dokumente/{url_doc['id']}/zurueckziehen", json={}).status_code == 200
        assert kp.post(f"/api/material/dokumente/{url_doc['id']}/zurueckziehen", json={}).status_code == 409
        # Das am Prüftag gültige Dokument (für Protokolle): vor der neuen Version die alte.
        with app.app_context():
            from app.material.services import katalog
            alt = katalog.gueltige_dokumente(ids["gurt"], "2025-01-01")
            assert [d["id"] for d in alt] == [d1["id"]], alt
        # Auslieferung nur mit Zugang zum Modul – den gibt der Führungskraft seit Phase 2 erst eine Freigabe.
        gliederung(k["adm"], "OG Zugang")
        assert k["fuehrung"].get(docs[neu_id]["datei"]).status_code == 200
        assert k["fuehrung"].get(docs[neu_id]["datei"]).headers["Content-Security-Policy"].startswith("default-src 'none'")
        assert k["nutzer"].get(docs[neu_id]["datei"]).status_code == 403
        assert app.test_client().get(docs[neu_id]["datei"]).status_code in (302, 401)
        # Produktbild über die vorhandene Pipeline (Web- und Vorschaufassung).
        r = kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H,
                    content_type="multipart/form-data")
        assert r.status_code == 200 and r.json["produkt"]["vorschau"].endswith(".jpg"), r.get_json()
        assert k["fuehrung"].get(r.json["produkt"]["vorschau"]).status_code == 200
        assert kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (io.BytesIO(PDF), "x.pdf")}, headers=H,
                       content_type="multipart/form-data").status_code == 400
        # Die Vorschau eines Produktbilds zeigt das ganze Produkt, auch hochkant – kein Ausschnitt aus der
        # Mitte. Ordnerfotos bleiben beim quadratischen Ausschnitt (wie Karte und Alben).
        r = kp.post(f"/api/material/produkte/{ids['hms']}/bild", data={"file": (jpeg(200, 400), "hoch.jpg")}, headers=H,
                    content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        assert Image.open(io.BytesIO(k["fuehrung"].get(r.json["produkt"]["vorschau"]).data)).size == (128, 256)
        gid, _ = gliederung(k["wart"])
        r = k["wart"].post(f"/api/material/ordner/{gid}/foto", data={"file": (jpeg(200, 400), "ordner.jpg")}, headers=H,
                           content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        assert Image.open(io.BytesIO(k["wart"].get(r.json["ordner"]["vorschau"]).data)).size == (256, 256)
    print("Formular- und Dokumenttest bestanden.")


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


def test_listen_und_formular():
    """Wünsche aus der Durchsicht von Lieferung 2: lange Prüfanweisungen, sortierbare Listen."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, kp, w, p1 = k["adm"], k["katalog"], k["wart"], k["pruefer"]
        ids = katalog_grund(adm)
        pruef_formulare(kp, ids)
        # Ein Prüfpunkt darf eine ganze Prüfanweisung sein (bis 1000 Zeichen) – im Editor wie im Import.
        anweisung = "Kontrolle des Zustands der Verriegelungshülse (z. B. Deformierungen, Risse, Korrosion). " * 10
        assert 800 < len(anweisung.strip()) <= 1000
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "Lang", "punkte": [
            {"text": anweisung, "art": "yesno", "soll": "nein"}]})
        assert r.status_code == 201 and r.json["formular"]["punkte"][0]["text"] == anweisung.strip(), r.get_json()
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "Zu lang", "punkte": [
            {"text": "x" * 1001, "art": "yesno", "soll": "nein"}]})
        assert r.status_code == 400 and "1000" in r.json["error"], r.get_json()
        # Das Formular, das einem Produkt zugewiesen ist, nennt seine Heimat (die Leiste links markiert sie).
        spez = kp.get(f"/api/material/produkte/{ids['gurt']}").json["produkt"]["formular"]["id"]
        assert kp.get(f"/api/material/formulare/{spez}").json["formular"]["formular"]["heimat"]["id"] == ids["gurte"]

        # Katalog: sortierbar nach Hersteller, Intervall (auch geerbt), Bestand – auf dem Server, über alle Seiten.
        r = adm.post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Alpenwerk",
                                                     "model": "HMS Zeta", "material_kind": "metall_hardware", "interval_months": 6})
        assert r.status_code == 201, r.get_json()
        zeta = r.json["produkt"]["id"]
        def produkte(**a):
            r = kp.get("/api/material/produkte", query_string=dict(a, pro_seite=2))
            assert r.status_code == 200, r.get_json()
            return [x["id"] for x in r.json["produkte"]], r.json["gesamt"]
        assert produkte(sort="hersteller") == ([zeta, ids["gurt"]], 3)
        assert produkte(sort="hersteller", richtung="ab")[0][0] in (ids["gurt"], ids["hms"])
        assert produkte(sort="intervall", seite=1)[0][0] == zeta                   # 6 Monate vor 12
        assert produkte(sort="intervall", richtung="ab", seite=2)[0] == [zeta]      # absteigend: zuletzt
        gid, _ = gliederung(w)
        neuer_artikel(w, ids["hms"], gid, serial_no="H1")
        neuer_artikel(w, ids["hms"], gid, serial_no="H2")
        assert produkte(sort="bestand", richtung="ab")[0][0] == ids["hms"]
        for falsch in ({"sort": "passwort"}, {"sort": "hersteller", "richtung": "quer"}):
            assert kp.get("/api/material/produkte", query_string=falsch).status_code == 400

        # Artikellisten: Ordner, Fälligkeiten und Suche sortieren nach Spalte, Status nach Dringlichkeit.
        z = neuer_artikel(w, zeta, gid, serial_no="Z1")
        assert abschluss(p1, starten(p1, z["id"]).json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
        def ordner(**a):
            r = w.get(f"/api/material/ordner/{gid}", query_string=a)
            assert r.status_code == 200, r.get_json()
            return [x["serial_no"] for x in r.json["ordner"]["artikel"]]
        assert ordner(sort="hersteller") == ["Z1", "H1", "H2"]
        assert ordner(sort="serie", richtung="ab") == ["Z1", "H2", "H1"]
        assert ordner(sort="status")[-1] == "Z1"                                    # neu vor einsatzbereit
        assert ordner(sort="faellig")[:2] == ["H1", "H2"]                           # Eingangsprüfung zuerst
        r = w.get("/api/material/faellig", query_string={"status": "neu,einsatzbereit", "sort": "hersteller"})
        assert [x["serial_no"] for x in r.json["artikel"]] == ["Z1", "H1", "H2"], r.get_json()
        r = w.get("/api/material/suche", query_string={"q": "M-0", "sort": "serie", "richtung": "ab"})
        assert [x["serial_no"] for x in r.json["treffer"]] == ["Z1", "H2", "H1"], r.get_json()
        assert w.get(f"/api/material/ordner/{gid}", query_string={"sort": "ablage; DROP TABLE mat_item"}).status_code == 400

        # Den Namen eines Herstellerdokuments ändert die Material-Verwaltung nachträglich – nur den Namen.
        r = kp.post(f"/api/material/produkte/{ids['hms']}/dokumente", data={"kind": "gebrauchsanleitung", "title": "scan_0815",
                    "url": "https://example.org/anleitung.pdf"}, headers=H, content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        did = r.json["dokument_id"]
        assert w.put(f"/api/material/dokumente/{did}", json={"title": "x"}).status_code == 403
        assert kp.put(f"/api/material/dokumente/{did}", json={"title": "  "}).status_code == 400
        r = kp.put(f"/api/material/dokumente/{did}", json={"title": "Gebrauchsanleitung HMS Beta"})
        assert r.status_code == 200, r.get_json()
        dok = next(x for x in r.json["dokumente"] if x["id"] == did)
        assert dok["title"] == "Gebrauchsanleitung HMS Beta" and dok["url"] == "https://example.org/anleitung.pdf"
        eintrag = next(e for e in kp.get(f"/api/material/produkte/{ids['hms']}").json["produkt"]["journal"] if e["action"] == "umbenannt")
        assert eintrag["vorher"] == {"title": "scan_0815"} and eintrag["nachher"] == {"title": "Gebrauchsanleitung HMS Beta"}

        # Dokumente an einer Kategorie gelten für alle Produkte darin und in den Unterkategorien.
        kat_url = f"/api/material/kategorien/{ids['psa']}/dokumente"
        assert w.post(kat_url, json={"kind": "pflegehinweis", "url": "https://example.org/pflege.pdf"}).status_code == 403
        r = kp.post(kat_url, data={"kind": "pflegehinweis", "title": "Pflegehinweise PSA", "url": "https://example.org/pflege.pdf"},
                    headers=H, content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        kdid = r.json["dokument_id"]
        assert [d["title"] for d in kp.get(kat_url).json["dokumente"]] == ["Pflegehinweise PSA"]
        geerbt = kp.get(f"/api/material/produkte/{ids['hms']}").json["produkt"]["kategorie_dokumente"]   # HMS: Unterkategorie
        assert [(d["title"], d["herkunft"]["id"]) for d in geerbt] == [("Pflegehinweise PSA", ids["psa"])], geerbt
        h1 = next(x for x in w.get(f"/api/material/ordner/{gid}").json["ordner"]["artikel"] if x["serial_no"] == "H1")
        assert "Pflegehinweise PSA" in [d["title"] for d in w.get(f"/api/material/artikel/{h1['id']}").json["artikel"]["dokumente"]]
        # Umbenennen, neue Version, zurückziehen wie am Produkt; die Prüfung merkt sich, was am Prüftag galt.
        assert kp.put(f"/api/material/dokumente/{kdid}", json={"title": "Pflegehinweise PSA (Hersteller)"}).status_code == 200
        r = kp.post(f"/api/material/dokumente/{kdid}/version", data={"title": "Pflegehinweise PSA 2026", "url": "https://example.org/pflege2.pdf"},
                    headers=H, content_type="multipart/form-data")
        assert r.status_code == 201 and [d["title"] for d in r.json["dokumente"] if d["gilt"]] == ["Pflegehinweise PSA 2026"], r.get_json()
        pr = starten(p1, h1["id"]).json["pruefung"]
        assert abschluss(p1, pr["id"], ergebnis="einsatzbereit").status_code == 200
        doks = p1.get(f"/api/material/pruefungen/{pr['id']}").json["pruefung"]["dokumente"]
        assert any(d["title"] == "Pflegehinweise PSA 2026" and d["kategorie"] == "PSA gegen Absturz" for d in doks), doks
        # Eine leere Kategorie lässt sich samt ihren Dokumenten löschen; das Journal vermerkt es.
        leer_id = adm.post("/api/material/kategorien", json={"name": "Leer"}).json["kategorie"]["id"]
        r = kp.post(f"/api/material/kategorien/{leer_id}/dokumente", data={"kind": "sonstiges", "url": "https://example.org/x.pdf"},
                    headers=H, content_type="multipart/form-data")
        leer_dok = r.json["dokument_id"]
        assert kp.delete(f"/api/material/kategorien/{leer_id}", headers=H).status_code == 200
        with app.app_context():
            from app import db
            assert db.query("SELECT 1 FROM mat_product_document WHERE id = ?", (leer_dok,), one=True) is None
            assert db.query("SELECT 1 FROM mat_audit WHERE entity = 'document' AND entity_id = ? AND action = 'geloescht'",
                            (leer_dok,), one=True)
    print("Listen- und Formulartest bestanden.")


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

def test_produktmeldung():
    """Ein Materialwart meldet ein Produkt, das im Katalog fehlt; die Material-Verwaltung pflegt es ein (neu oder
    vorhanden) oder lehnt ab. Die Material-Verwaltung bekommt die Meldung, der Melder den Bescheid per Mail."""
    from app.material.services import meldung
    post = []
    alt = mails_abfangen(meldung, lambda an, betreff, inhalt: post.append((an, betreff, inhalt)) or True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            ids = katalog_grund(k["adm"])
            gid, _ = gliederung(k["wart"])

            def melden(c, **f):
                return c.post("/api/material/meldungen", json=dict({"manufacturer": "Irgendwer", "model": "Ding"}, **f), headers=H)

            # Melden mit Foto, Links (doppelt, ohne Schema, Leerzeile), Kategorie und Ordner – als Formular.
            r = k["wart"].post("/api/material/meldungen", headers=H, data={
                "manufacturer": "Bergwerk", "model": "Rettungsgurt Gamma", "article_no": "RG-3", "norm": "EN 813",
                "category_id": str(ids["gurte"]), "folder_id": str(gid),
                "links": "https://example.org/gamma\nwww.example.org/gamma.pdf\n\nhttps://example.org/gamma",
                "note": "Größe M/L\nfür die Strömungsretter", "fotos": (jpeg(), "etikett.jpg")})
            assert r.status_code == 201, r.get_json()
            m = r.json["meldung"]
            assert m["status"] == "offen" and m["eigen"] and m["note"] == "Größe M/L\nfür die Strömungsretter", m
            assert m["links"] == ["https://example.org/gamma", "https://www.example.org/gamma.pdf"], m["links"]
            assert len(m["fotos"]) == 1 and m["fotos"][0]["vorschau"].startswith("/media/material/thumb/"), m["fotos"]
            assert m["kategorie"]["pfad"] == "PSA gegen Absturz / Gurte" and m["ordner"]["pfad"] == "OG Musterstadt", m
            assert k["wart"].get(m["fotos"][0]["vorschau"]).status_code == 200
            assert [p[0] for p in post] == ["katalog@example.org"], post
            assert "Rettungsgurt Gamma" in post[0][1] and "https://www.example.org/gamma.pdf" in post[0][2] \
                and "https://strömis.de/materialablage/katalog/meldungen" in post[0][2] and "OG Musterstadt" in post[0][2], post[0]

            # Eingaben: Pflichtfelder, nur http(s)-Links, höchstens fünf, Kategorie muss es geben.
            for falsch, teil in (({"manufacturer": " "}, "Hersteller"), ({"links": "javascript:alert(1)"}, "http"),
                                 ({"links": "ftp://example.org/x"}, "http"), ({"links": ["https://example.org/a", 3]}, "Text"),
                                 ({"links": "\n".join(f"https://example.org/{i}" for i in range(6))}, "Höchstens"),
                                 ({"links": "https://example.org/" + "x" * 500}, "zu lang"), ({"category_id": 99999}, "Kategorie"),
                                 ({"folder_id": 99999}, "Ordner"), ({"note": "x" * 2001}, "Bemerkung")):
                r = melden(k["wart"], **falsch)
                assert r.status_code in (400, 404) and teil in r.json["error"], (falsch, r.get_json())
            # Fotos: höchstens drei, nur Bilder – und ein abgewiesenes lässt keine Datei zurück.
            orig = os.path.join(app.config["MEDIA_DIR"], "material", "orig")
            vorher = sorted(os.listdir(orig))
            r = k["wart"].post("/api/material/meldungen", headers=H, data={
                "manufacturer": "X", "model": "Y", "fotos": [(jpeg(), "a.jpg"), (io.BytesIO(PDF), "b.pdf")]})
            assert r.status_code == 400 and "kein Foto" in r.json["error"] and sorted(os.listdir(orig)) == vorher, r.get_json()
            r = k["wart"].post("/api/material/meldungen", headers=H, data={
                "manufacturer": "X", "model": "Y", "fotos": [(jpeg(), f"{i}.jpg") for i in range(4)]})
            assert r.status_code == 400 and "Höchstens 3 Fotos" in r.json["error"] and sorted(os.listdir(orig)) == vorher
            # Was schon im Katalog steht (gleiche Dublette, andere Schreibweise), wird nicht gemeldet.
            r = melden(k["wart"], manufacturer="testwerk", model="Gurt-Alpha", article_no="GA 100")
            assert r.status_code == 409 and "steht schon im Katalog" in r.json["error"], r.get_json()
            # Melden dürfen Materialwarte (die Material-Verwaltung ist überall Materialwart), sonst niemand.
            for wer in ("fuehrung", "pruefer", "nutzer"):
                assert melden(k[wer]).status_code == 403, wer
            r = melden(k["adm"], manufacturer="Adminwerk", model="Seil Delta", folder_id=gid)
            assert r.status_code == 201
            m2 = r.json["meldung"]["id"]
            assert post[-1][0] == "katalog@example.org"

            # Sehen: der Materialwart standardmäßig seine, die Material-Verwaltung alle offenen (älteste zuerst). Lesen
            # darf jeder mit Zugang zum Modul (Lieferung 4), seit Phase 2 nur, wer den Ordner der Meldung sieht (beide hier
            # für die Gliederung; ohne Ordner nur Melder und Material-Verwaltung: test_material_zuordnung) – abarbeiten
            # („bearbeiten“) nur die Material-Verwaltung.
            r = k["wart"].get("/api/material/meldungen")
            assert r.status_code == 200 and not r.json["alle"] and [x["id"] for x in r.json["meldungen"]] == [m["id"]]
            assert k["wart"].get(f"/api/material/meldungen/{m2}").status_code == 200
            r = k["katalog"].get("/api/material/meldungen")
            assert r.json["alle"] and r.json["bearbeiten"] and [x["id"] for x in r.json["meldungen"]] == [m["id"], m2] \
                and r.json["offen"] == 2
            for wer in ("fuehrung", "wart"):
                r = k[wer].get("/api/material/meldungen", query_string={} if wer == "fuehrung" else {"eigene": "0"})
                assert r.status_code == 200 and r.json["alle"] and not r.json["bearbeiten"], (wer, r.get_json())
                assert [x["id"] for x in r.json["meldungen"]] == [m["id"], m2], wer
            assert k["nutzer"].get("/api/material/meldungen").status_code == 403
            assert k["katalog"].get("/api/material/start").json["meldungen_offen"] == 2
            assert k["wart"].get("/api/material/start").json["meldungen_offen"] is None
            assert k["katalog"].get("/materialablage/katalog/meldungen").status_code == 200
            assert k["wart"].get("/materialablage/katalog/meldungen").status_code == 200
            assert k["nutzer"].get("/materialablage/katalog/meldungen").status_code == 403

            # Einpflegen als neues Produkt: Produkt und erledigte Meldung in einem Zug, Bescheid an den Melder.
            post.clear()
            daten = {"category_id": ids["gurte"], "manufacturer": "Bergwerk", "model": "Rettungsgurt Gamma", "article_no": "RG-3",
                     "material_kind": "textil", "lifetime_years": 10, "antwort": "Mit Gebrauchsanleitung angelegt."}
            assert k["wart"].post(f"/api/material/meldungen/{m['id']}/produkt", json=daten, headers=H).status_code == 403
            r = k["katalog"].post(f"/api/material/meldungen/{m['id']}/produkt", json=daten, headers=H)
            assert r.status_code == 201, r.get_json()
            pid = r.json["produkt"]["id"]
            assert r.json["meldung"]["status"] == "eingepflegt" and r.json["meldung"]["produkt"]["id"] == pid
            assert [p[0] for p in post] == ["wart@example.org"], post
            assert f"https://strömis.de/materialablage/artikel/neu?produkt={pid}&ordner={gid}" in post[0][2] \
                and "Mit Gebrauchsanleitung angelegt." in post[0][2] and "ist im Katalog" in post[0][1], post[0]
            with app.app_context():
                from app import db
                anzahl = db.query("SELECT COUNT(*) AS n FROM mat_product", one=True)["n"]
            r = k["katalog"].post(f"/api/material/meldungen/{m['id']}/produkt", json=dict(daten, model="Gurt Gamma 2"), headers=H)
            assert r.status_code == 409 and "schon erledigt" in r.json["error"], r.get_json()
            with app.app_context():
                assert db.query("SELECT COUNT(*) AS n FROM mat_product", one=True)["n"] == anzahl
            journal = k["katalog"].get(f"/api/material/produkte/{pid}").json["produkt"]["journal"]
            assert {("request", "angelegt"), ("request", "eingepflegt"), ("product", "angelegt")} <= \
                {(e["entity"], e["action"]) for e in journal}, journal
            # Eine Meldung, deren Produkt inzwischen anders in den Katalog kam, zeigt es als Treffer – ein Klick ordnet zu.
            r = k["katalog"].post("/api/material/produkte", headers=H, json={
                "category_id": ids["karabiner"], "manufacturer": "Adminwerk", "model": "Seil-Delta", "material_kind": "metall_hardware",
                "interval_months": 12})
            p2 = r.json["produkt"]["id"]
            treffer = {x["id"]: x["treffer"] for x in k["katalog"].get("/api/material/meldungen").json["meldungen"]}
            assert treffer == {m2: treffer[m2]} and treffer[m2]["id"] == p2, treffer
            post.clear()
            r = k["katalog"].post(f"/api/material/meldungen/{m2}/zuordnen", json={"product_id": p2}, headers=H)
            assert r.status_code == 200 and r.json["meldung"]["status"] == "eingepflegt" and r.json["meldung"]["treffer"] is None
            assert [p[0] for p in post] == ["admin@example.org"], post

            # Ablehnen nur mit Begründung; danach ist die Meldung zu.
            m3 = melden(k["wart"], manufacturer="Leuchtwerk", model="Stirnlampe").json["meldung"]["id"]
            assert k["katalog"].post(f"/api/material/meldungen/{m3}/ablehnen", json={"antwort": "  "}, headers=H).status_code == 400
            post.clear()
            r = k["katalog"].post(f"/api/material/meldungen/{m3}/ablehnen", json={"antwort": "Lampen gehören nicht ins Modul."},
                                  headers=H)
            assert r.status_code == 200 and r.json["meldung"]["status"] == "abgelehnt", r.get_json()
            assert [p[0] for p in post] == ["wart@example.org"] and "nicht aufgenommen" in post[0][1] \
                and "Lampen gehören nicht ins Modul." in post[0][2], post
            assert k["katalog"].post(f"/api/material/meldungen/{m3}/zuordnen", json={"product_id": p2}, headers=H).status_code == 409
            eigene = k["wart"].get("/api/material/meldungen").json
            assert eigene["filter"] == "alle" and [(x["id"], x["status"]) for x in eigene["meldungen"]] == \
                [(m3, "abgelehnt"), (m["id"], "eingepflegt")], eigene
            assert {x["id"] for x in k["katalog"].get("/api/material/meldungen?status=erledigt").json["meldungen"]} == {m["id"], m2, m3}
            assert k["katalog"].get("/api/material/meldungen").json["meldungen"] == []

            # Wird das Produkt gelöscht, bleibt die Meldung eingepflegt – ohne Produkt.
            assert k["katalog"].delete(f"/api/material/produkte/{pid}", headers=H).status_code == 200
            x = k["wart"].get(f"/api/material/meldungen/{m['id']}").json["meldung"]
            assert x["status"] == "eingepflegt" and x["produkt"] is None and x["produkt_geloescht"], x
            # Ohne Material-Verwaltung (außer der Plattform-Verwaltung) geht die Meldung an die Plattform-Verwaltung.
            with app.app_context():
                db.execute("UPDATE users SET recht_material = 1 WHERE recht_material = 3 AND recht_verwaltung < 3")
            post.clear()
            assert melden(k["wart"], manufacturer="Helmwerk", model="Helm Epsilon").status_code == 201
            assert [p[0] for p in post] == ["admin@example.org"], post
    finally:
        mails_zurueck(alt)
    print("Meldungstest bestanden.")


def test_produktmeldung_loeschen():
    """Wer eine Meldung gemacht hat, löscht sie – offen oder erledigt; sonst niemand. Ein Produkt aus der Meldung
    bleibt, ihre Fotos gehen mit, das Journal vermerkt die Löschung."""
    from app.material.services import meldung
    alt = mails_abfangen(meldung, lambda an, betreff, inhalt: True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            ids = katalog_grund(k["adm"])
            gliederung(k["adm"])      # melden darf, wer irgendwo verwaltet – seit Phase 2 über eine Freigabe
            orig = os.path.join(app.config["MEDIA_DIR"], "material", "orig")
            vorher = sorted(os.listdir(orig)) if os.path.isdir(orig) else []
            r = k["wart"].post("/api/material/meldungen", headers=H, data={"manufacturer": "Bergwerk", "model": "Gurt Zeta",
                                                                          "fotos": (jpeg(), "etikett.jpg")})
            assert r.status_code == 201, r.get_json()
            m1 = r.json["meldung"]["id"]
            assert len(os.listdir(orig)) == len(vorher) + 1
            # Wer die Meldung sieht (Katalogpflege, Verwaltung), aber nicht gemacht hat: 403. Wer sie nicht sieht
            # (ohne Ordner nur Melder, Katalogpflege und Verwaltung): dieselbe 404 wie für eine, die es nicht gibt.
            for wer in ("katalog", "adm"):
                assert k[wer].delete(f"/api/material/meldungen/{m1}", headers=H).status_code == 403, wer
            for wer in ("fuehrung", "nutzer"):
                r = k[wer].delete(f"/api/material/meldungen/{m1}", headers=H)
                assert r.status_code == 404 and r.json == k[wer].delete("/api/material/meldungen/999999", headers=H).json, wer
            assert app.test_client().delete(f"/api/material/meldungen/{m1}", headers=H).status_code == 401
            assert k["wart"].delete(f"/api/material/meldungen/{m1}", headers=H).status_code == 200
            assert k["wart"].get(f"/api/material/meldungen/{m1}").status_code == 404
            assert sorted(os.listdir(orig)) == vorher
            # Wer die Meldung gerade abarbeiten wollte, erfährt, dass sie weg ist – und es entsteht kein Produkt.
            gamma = {"category_id": ids["gurte"], "manufacturer": "Bergwerk", "model": "Gurt Zeta", "material_kind": "textil",
                     "lifetime_years": 10}
            assert k["katalog"].post(f"/api/material/meldungen/{m1}/produkt", headers=H, json=gamma).status_code == 404
            assert k["katalog"].get("/api/material/produkte?q=Zeta").json["gesamt"] == 0
            # Eine erledigte Meldung löschen: Das Produkt aus ihr bleibt.
            m2 = k["wart"].post("/api/material/meldungen", headers=H, json={"manufacturer": "Bergwerk", "model": "Gurt Eta"}).json["meldung"]["id"]
            r = k["katalog"].post(f"/api/material/meldungen/{m2}/produkt", headers=H, json=dict(gamma, model="Gurt Eta"))
            assert r.status_code == 201, r.get_json()
            pid = r.json["produkt"]["id"]
            assert k["wart"].delete(f"/api/material/meldungen/{m2}", headers=H).status_code == 200
            assert k["katalog"].get(f"/api/material/produkte/{pid}").status_code == 200
            assert k["wart"].get("/api/material/meldungen").json["meldungen"] == []
            with app.app_context():
                from app import db
                aktionen = [x["action"] for x in db.query("SELECT action FROM mat_audit WHERE entity = 'request' AND entity_id = ? "
                                                          "ORDER BY id", (m2,))]
            assert aktionen == ["angelegt", "eingepflegt", "geloescht"], aktionen
    finally:
        mails_zurueck(alt)
    print("Meldungs-Löschtest bestanden.")


def test_artikelnummer_eindeutig():
    """Eine Artikelnummer gibt es je Hersteller nur einmal – Schreibweise egal, leer zählt nicht; bei einem anderen
    Hersteller ist sie ein anderes Produkt (Entscheidung vom 22.10.2026: Petzl und Rock Exotica vergeben beide P53
    und P54). Geprüft beim Anlegen, beim Ändern der Nummer oder des Herstellers, im Katalogimport und bei Meldungen;
    die Oberfläche fragt schon beim Tippen nach – mit dem Hersteller aus dem Formular."""
    from app.material.services import meldung
    alt = mails_abfangen(meldung, lambda an, betreff, inhalt: True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            ids = katalog_grund(k["adm"])
            gliederung(k["adm"])      # Zugang zum Modul gibt seit Phase 2 erst eine Freigabe (hier: an der Gliederung)
            kp = k["katalog"]

            def neu(**f):
                return kp.post("/api/material/produkte", json=dict({"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                                                   "model": "Karabiner X", "material_kind": "metall_hardware",
                                                                   "interval_months": 12}, **f))
            # Anlegen: dieselbe Nummer beim selben Hersteller (anders geschrieben, anderes Modell) wird abgewiesen …
            for nr in ("GA-100", "ga 100", "GA100"):
                r = neu(article_no=nr)
                assert r.status_code == 409 and "bei Testwerk schon vergeben" in r.json["error"] \
                    and "Gurt Alpha" in r.json["error"], r.get_json()
            # … bei einem anderen Hersteller (auch nur anders geschrieben zählt nicht: „Test-Werk“ ist Testwerk) nicht.
            assert neu(manufacturer="Test-Werk", article_no="GA-100").status_code == 409
            r = neu(manufacturer="Anderwerk", article_no="GA-100")
            assert r.status_code == 201, r.get_json()
            fremd = r.json["produkt"]["id"]
            # Ohne Artikelnummer (auch „-“ oder „/“) beliebig oft.
            for i, nr in enumerate(("", "-", "", "/")):
                assert neu(model=f"Ohne Nummer {i}", article_no=nr).status_code == 201, nr
            r = neu(article_no="AX-1")
            assert r.status_code == 201
            ax = r.json["produkt"]["id"]
            # Ändern: auf eine beim Hersteller vergebene Nummer nicht; die eigene (anders geschrieben) behalten schon.
            r = kp.put(f"/api/material/produkte/{ax}", json={"article_no": "HB 7"})
            assert r.status_code == 409 and "HMS Beta" in r.json["error"], r.get_json()
            assert kp.put(f"/api/material/produkte/{ax}", json={"article_no": "ax1", "description": "neu"}).status_code == 200
            # Auch der Hersteller zählt: Das Anderwerk-Produkt mit GA-100 darf nicht zu Testwerk werden …
            r = kp.put(f"/api/material/produkte/{fremd}", json={"manufacturer": "Testwerk"})
            assert r.status_code == 409 and "Gurt Alpha" in r.json["error"], r.get_json()
            # … zu einem dritten Hersteller schon; und die Nummer des anderen Herstellers ist für Anderwerk frei.
            assert kp.put(f"/api/material/produkte/{fremd}", json={"manufacturer": "Drittwerk"}).status_code == 200
            assert kp.put(f"/api/material/produkte/{fremd}", json={"article_no": "HB-7"}).status_code == 200
            # Eine Dopplung aus der Zeit vor der Regel blockiert andere Änderungen nicht – nur eine neue vergebene Nummer.
            with app.app_context():
                from app import db
                from app.material.services import katalog as kat
                ts = "2026-01-01T00:00:00+00:00"
                db.execute("INSERT INTO mat_product (category_id, manufacturer, model, article_no, dedupe_key, material_kind, "
                           "interval_months, created_at, updated_at) VALUES (?, 'Testwerk', 'Altmodell', 'GA-100', ?, "
                           "'metall_hardware', 12, ?, ?)", (ids["karabiner"], kat.dedupe_key("Testwerk", "Altmodell", "GA-100"), ts, ts))
                altid = db.query("SELECT id FROM mat_product WHERE model = 'Altmodell'", one=True)["id"]
            assert kp.put(f"/api/material/produkte/{altid}", json={"description": "geändert"}).status_code == 200
            assert kp.put(f"/api/material/produkte/{altid}", json={"article_no": "AX-1"}).status_code == 409
            # Hinweis beim Tippen: wem die Nummer bei diesem Hersteller gehört (ohne das gerade bearbeitete Produkt);
            # ohne Hersteller oder bei einem anderen kein Treffer.
            r = kp.get("/api/material/produkte/artikelnummer?nr=ga%20100&hersteller=test-werk")
            assert r.status_code == 200 and r.json["produkt"]["name"] == "Testwerk Gurt Alpha", r.get_json()
            # Der Name mit der Beschreibung als Zusatz, ohne Strich (Nachbesserungen vom 18.10.2026).
            assert kp.get(f"/api/material/produkte/artikelnummer?nr=GA-100&hersteller=Testwerk&ausser={ids['gurt']}").json["produkt"]["name"] \
                == "Testwerk Altmodell geändert"
            for q in ("nr=-&hersteller=Testwerk", "nr=ZZ-9&hersteller=Testwerk", "nr=&hersteller=Testwerk", "nr=GA-100",
                      "nr=GA-100&hersteller=Anderwerk"):
                assert kp.get(f"/api/material/produkte/artikelnummer?{q}").json["produkt"] is None, q
            assert k["wart"].get("/api/material/produkte/artikelnummer?nr=GA-100&hersteller=Testwerk").status_code == 200
            assert k["nutzer"].get("/api/material/produkte/artikelnummer?nr=GA-100&hersteller=Testwerk").status_code == 403
            # Meldungen: Gehört die Nummer bei diesem Hersteller schon einem Produkt, gibt es nichts zu melden –
            # bei einem anderen Hersteller ist es ein anderes Produkt.
            r = k["wart"].post("/api/material/meldungen", headers=H, json={"manufacturer": "Testwerk", "model": "Irgendwas",
                                                                          "article_no": "hb-7"})
            assert r.status_code == 409 and "HMS Beta" in r.json["error"], r.get_json()
            r = k["wart"].post("/api/material/meldungen", headers=H, json={"manufacturer": "Fremdwerk", "model": "Irgendwas",
                                                                          "article_no": "hb-7"})
            assert r.status_code == 201, r.get_json()
            mid = r.json["meldung"]["id"]
            # Als Treffer („steht inzwischen im Katalog“) zählt nur das Produkt desselben Herstellers mit der Nummer –
            # nicht Testwerk HMS Beta oder das Drittwerk-Produkt, die sie auch tragen.
            assert kp.get(f"/api/material/meldungen/{mid}").json["meldung"]["treffer"] is None
            r = neu(manufacturer="Fremdwerk", model="Irgendwas Neu", article_no="HB-7")
            assert r.status_code == 201, r.get_json()
            assert kp.get(f"/api/material/meldungen/{mid}").json["meldung"]["treffer"]["id"] == r.json["produkt"]["id"]
            # Katalogimport: dieselbe Regel, mit Fehlerzeile – und nichts gespeichert; bei einem anderen Hersteller
            # geht die Nummer durch (Format 2 wie Format 1).
            with app.app_context():
                from app.material.services import importer
                zeile = {"kategorie": ["PSA gegen Absturz", "Karabiner"], "hersteller": "Testwerk", "modell": "Kopie",
                         "artikelnummer": "GA 100", "materialart": "metall_hardware", "intervall_monate": 12}
                bericht = importer.importieren({"format": "stroemis-material-katalog", "version": 1, "produkte": [zeile]})
                assert not bericht["gespeichert"] and any("schon vergeben" in f for f in bericht["fehler"]), bericht
                bericht = importer.importieren({"format": "stroemis-material-katalog", "version": 2,
                                                "kategorien": [{"uid": "c" * 32, "name": "Importkategorie"}],
                                                "produkte": [dict(zeile, uid="d" * 32, kategorie=["Importkategorie"],
                                                                  hersteller="Importwerk")]})
                assert bericht["gespeichert"] and not bericht["fehler"], bericht
                assert [p["manufacturer"] for p in kat.produkte_mit_artikelnummer("ga100")] == ["Testwerk", "Testwerk", "Importwerk"]
    finally:
        mails_zurueck(alt)
    print("Artikelnummerntest bestanden.")


def test_produkt_variante():
    """Ein Produkt als neue Variante kopieren: Stammdaten ja, eine eigene Artikelnummer Pflicht, Dokumente nach
    Wahl (nur aktuelle, Dateien kopiert), Produktbild und spezifische Formulare nie."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)                 # u. a. ein spezifisches Formular für den Gurt Alpha
        kp, gurt = k["katalog"], ids["gurt"]
        assert kp.post(f"/api/material/produkte/{gurt}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H).status_code == 200
        dok = f"/api/material/produkte/{gurt}/dokumente"
        r = kp.post(dok, headers=H, data={"kind": "gebrauchsanleitung", "title": "Anleitung", "valid_from": "2026-01-01",
                                          "file": (io.BytesIO(PDF), "anleitung.pdf")})
        alt_v1 = r.json["dokument_id"]
        r = kp.post(f"/api/material/dokumente/{alt_v1}/version", headers=H, data={"title": "Anleitung", "version": "2026",
                                                                                 "valid_from": "2026-02-01",
                                                                                 "file": (io.BytesIO(PDF + b"%v2"), "anleitung2.pdf")})
        assert r.status_code == 201, r.get_json()
        v2 = r.json["dokument_id"]
        link = kp.post(dok, headers=H, json={"kind": "datenblatt", "title": "Datenblatt", "url": "https://example.org/gurt"}).json["dokument_id"]
        weg = kp.post(dok, headers=H, json={"kind": "sonstiges", "title": "Alt", "url": "https://example.org/alt"}).json["dokument_id"]
        assert kp.post(f"/api/material/dokumente/{weg}/zurueckziehen", headers=H, json={}).status_code == 200
        quelle = kp.get(f"/api/material/produkte/{gurt}").json["produkt"]
        stamm = {f: quelle[f] for f in ("category_id", "manufacturer", "model", "norm", "material_kind", "interval_months",
                                        "lifetime_years", "lifetime_source", "description")}
        url = f"/api/material/produkte/{gurt}/variante"
        assert k["wart"].post(url, json=dict(stamm, article_no="GA-200"), headers=H).status_code == 403
        r = kp.post(url, json=dict(stamm, article_no=" - "), headers=H)
        assert r.status_code == 400 and "eigene Artikelnummer" in r.json["error"], r.get_json()
        r = kp.post(url, json=dict(stamm, article_no="ga 100"), headers=H)            # die alte Nummer: dasselbe Produkt
        assert r.status_code == 409 and "Gurt Alpha" in r.json["error"], r.get_json()
        r = kp.post(url, json=dict(stamm, model="Gurt Alpha L", article_no="HB-7"), headers=H)   # vergeben an HMS Beta
        assert r.status_code == 409 and "schon vergeben" in r.json["error"], r.get_json()
        # Bei einem anderen Hersteller ist dieselbe Nummer frei (seit dem 22.10.2026 nur je Hersteller eindeutig).
        r = kp.post(url, json=dict(stamm, manufacturer="Fremdwerk", article_no="HB-7"), headers=H)
        assert r.status_code == 201 and r.json["produkt"]["manufacturer"] == "Fremdwerk", r.get_json()
        for falsch in ([alt_v1], [weg], [999999], ["x"]):
            r = kp.post(url, json=dict(stamm, article_no="GA-200", dokumente=falsch), headers=H)
            assert r.status_code == 400, (falsch, r.get_json())
        orig = os.path.join(app.config["MEDIA_DIR"], "material", "dok")
        vorher = set(os.listdir(orig))
        r = kp.post(url, json=dict(stamm, article_no="GA-200", model="Gurt Alpha L", dokumente=[v2, link]), headers=H)
        assert r.status_code == 201, r.get_json()
        neu = r.json["produkt"]
        assert neu["article_no"] == "GA-200" and neu["model"] == "Gurt Alpha L" and neu["lifetime_years"] == quelle["lifetime_years"]
        assert neu["bild"] is None, neu["bild"]
        docs = {d["title"]: d for d in neu["dokumente"]}
        assert set(docs) == {"Anleitung", "Datenblatt"} and docs["Anleitung"]["version"] == "2026", docs
        alt_v2 = next(d for d in quelle["dokumente"] if d["id"] == v2)
        # Seit Schritt 18 nennt die Variante dieselbe Datei (eine je Inhalt) – bis dahin wurde sie kopiert.
        assert docs["Anleitung"]["sha256"] == alt_v2["sha256"] and docs["Anleitung"]["datei"] == alt_v2["datei"]
        assert docs["Datenblatt"]["url"] == "https://example.org/gurt" and not docs["Datenblatt"]["datei"]
        assert set(os.listdir(orig)) == vorher                                 # keine Kopie, der Link ohnehin nicht
        # Eine Zuweisung kommt nicht mit (Formular-Pool): Für die Variante gilt der Standard der Kategorie.
        f = kp.get(f"/api/material/produkte/{neu['id']}").json["produkt"]["formular"]
        assert f is None or f["art"] == "standard", f
        journal = kp.get(f"/api/material/produkte/{neu['id']}").json["produkt"]["journal"]
        assert any(e["action"] == "variante" and e["nachher"]["von"] == gurt for e in journal), journal
        # Ohne Dokumente geht es auch; und das Löschen der Variante lässt die gemeinsame Datei beim Original.
        r = kp.post(url, json=dict(stamm, article_no="GA-300", model="Gurt Alpha XL"), headers=H)
        assert r.status_code == 201 and r.json["produkt"]["dokumente"] == [], r.get_json()
        assert kp.delete(f"/api/material/produkte/{neu['id']}", headers=H).status_code == 200
        assert set(os.listdir(orig)) == vorher
        assert kp.get(alt_v2["datei"]).status_code == 200
        assert kp.get(f"/api/material/produkte/{gurt}").json["produkt"]["bild"]
    print("Variantentest bestanden.")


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


def test_pruefseite():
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


def test_durchsichtige_bilder():
    """Produktbilder mit durchsichtigem Hintergrund (freigestellte PNGs) stehen auf Weiß, nicht auf Schwarz – neu
    hochgeladene sofort, schon vorhandene nach der einmaligen Reparatur beim Start."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        frei = Image.new("RGBA", (600, 400), (0, 0, 0, 0))
        from PIL import ImageDraw
        ImageDraw.Draw(frei).ellipse([150, 80, 450, 320], fill=(220, 120, 20, 255))
        for modus in ("RGBA", "P", "LA"):
            buf = io.BytesIO()
            (frei if modus == "RGBA" else frei.convert(modus)).save(buf, "PNG", **({"transparency": 0} if modus == "P" else {}))
            buf.seek(0)
            r = k["katalog"].post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (buf, "frei.png")}, headers=H,
                                  content_type="multipart/form-data")
            assert r.status_code == 200, r.get_json()
            p = r.json["produkt"]
            for url in (p["bild"], p["vorschau"]):
                bild = Image.open(io.BytesIO(k["katalog"].get(url).data)).convert("RGB")
                assert min(bild.getpixel((1, 1))) > 240, (modus, url, bild.getpixel((1, 1)))
        # Ein Bild aus der Zeit davor (Vorschau schwarz) wird beim nächsten Start aus dem Original neu erzeugt.
        medien = os.path.join(tmp, "media", "material")
        key = os.path.splitext(p["original"].rsplit("/", 1)[1])[0]
        for art in ("web", "thumb"):
            Image.new("RGB", (60, 40), (0, 0, 0)).save(os.path.join(medien, art, key + ".jpg"), "JPEG")
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        conn.execute("DELETE FROM mat_meta WHERE schluessel = 'bilder_weiss'")
        conn.commit()
        conn.close()
        make_app(tmp)
        for art in ("web", "thumb"):
            bild = Image.open(os.path.join(medien, art, key + ".jpg")).convert("RGB")
            assert bild.size != (60, 40) and min(bild.getpixel((1, 1))) > 240, (art, bild.size, bild.getpixel((1, 1)))
    print("Bildtest (durchsichtiger Hintergrund) bestanden.")


if __name__ == "__main__":
    test_migration()
    test_rollen()
    test_katalog()
    test_journal()
    test_formulare_und_dokumente()
    test_import()
    test_review_befunde()
    test_sperre_und_aussonderung()
    test_listen_und_formular()
    test_migration_lieferung2()
    test_produktmeldung()
    test_produktmeldung_loeschen()
    test_artikelnummer_eindeutig()
    test_produkt_variante()
    test_pruefseite()
    test_aussonderungsprotokoll()
    test_befundtabelle_ohne_kritisch()
    test_durchsichtige_bilder()
