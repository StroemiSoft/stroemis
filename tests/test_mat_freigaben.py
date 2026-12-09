"""Freigaben, Rechte und Modulstufe der Materialablage:  python tests/test_mat_freigaben.py  oder  pytest …

Nach Funktion statt nach Lieferung (Plan „Tests der Materialablage nach Funktion umbauen“, Teil A der Funktion
„freigaben“). Die Tests standen bis Dezember 2026 in test_material_freigaben.py (Phase 2 · Lieferung 1, Paket B),
test_material_rechte_dialog.py (Dialog „Rechte ändern“, 02./03.11.2026), test_material_stufen.py (Modulstufe,
18.10.2026), test_material.py::test_rollen und test_material_feinschliff.py::test_e3_verlauf_des_kontos; die Herkunft
steht am einzelnen Test. Was dort als Quelltext von freigaben.js, freigaben.css, material.js und admin.js geprüft wurde,
misst jetzt test_mat_bestand_browser.py im Browser (Abschnitt „Freigaben“, kein eigener Server – Entscheidung 3 des
Plans). Die Gliederungstrennung (test_material_trennung.py) folgt als Teil B.

  1. Modulstufe und Rollen: Stufe und Häkchen aus der Nutzerverwaltung, Migration Schritt 10, ohne Stufe wirkt nichts,
     Mitglied und Material-Verwaltung, namenlose Konten, Meldungen, Vorgabe neuer Konten.
  2. Freigaben erteilen, ändern, entziehen: Journal ohne Notiz, Vorlagen in einer Transaktion, die Grenzen aus 1.6,
     Übernahme-Schutz, Notiz, Listen und Verlängern, dauerhaft prüfen, offene Entwürfe, ruhende Freigaben.
  3. „Rechte ändern“ je Person: PUT …/freigaben/person/<konto> und die Rollen aus freigaben.js (mit Node.js) gegen die
     Schnittstelle.
  4. Personensuche und „Meine Freigaben“.
  5. Nutzerverwaltung: Material als Stufe, Abfragezahl, letzter Materialwart, Verlauf des Kontos.

Alle Konten, Namen und Nummern sind Platzhalter."""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (H, _heute, abschluss, anmelden, freigeben, gliederung, jpeg, katalog_grund,  # noqa: E402
                      mails, mails_abfangen, mails_zurueck, make_app, neuer_artikel, neues_konto, ohne_post,
                      pruef_formulare, sql, starten, umgebung, unterschreiben, unterschrift_daten, zeilen)
from mat_welt import gleich_wie_unbekannt  # noqa: E402
from mat_welt import ordner as ordner_neu  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRG = os.path.join(WURZEL, "app/material/static/freigaben.js")
FR = "/api/material/ordner/{}/freigaben"
PERSON = "/api/material/ordner/{}/freigaben/person/{}"
ZU = "/api/material/artikel/{}/zuordnung"
RR = "/api/material/produkte/{}/rueckrufe"
EINTRAG = {"id", "ordner", "konto", "recht", "bis", "gueltig", "wirkt", "wirkt_nicht", "grundrecht_dort", "traegt_pruefen",
           "laeuft_ab_in_tagen", "vergeben_von", "seit", "aenderbar", "entziehbar", "eigen"}
KONTO = {"id", "name", "gliederung", "aktiv", "haekchen", "qualifiziert", "zugang"}


# --- Hilfen ---------------------------------------------------------------------------------------------------------------

def tag(n):
    return (_heute() + timedelta(days=n)).isoformat()


def erteilen(c, fid, **d):
    return c.post(FR.format(fid), json=d)


def liste(c, fid):
    r = c.get(FR.format(fid))
    assert r.status_code == 200, r.get_json()
    return r.json


def grant(app, fid, uid, recht):
    r = zeilen(app, "SELECT * FROM mat_folder_grant WHERE folder_id = ? AND user_id = ? AND permission = ?",
               (fid, uid, recht))
    return r[0] if r else None


def journal(app, fid):
    """Die Freigabe-Einträge am Ordner, älteste zuerst – mit gelesenem JSON."""
    out = []
    for e in zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'folder' AND entity_id = ? AND action LIKE 'freigabe_%' "
                         "ORDER BY id", (fid,)):
        out.append(dict(e, vorher=json.loads(e["before_json"]) if e["before_json"] else None,
                        nachher=json.loads(e["after_json"]) if e["after_json"] else None))
    return out


def ref(app, uid):
    return zeilen(app, "SELECT mat_ref FROM users WHERE id = ?", (uid,))[0]["mat_ref"]


def adm_id(adm):
    return adm.get("/api/me").json["user"]["id"]


def endversion():
    """Die Schemaversion, auf die jeder Start migriert – als Text wie in mat_meta (wie test_material_trennung)."""
    from app.material import models
    return str(models.SCHEMA_VERSION)


def post_abfangen():
    """Rückrufmails direkt statt im Hintergrund und nur in eine Liste (wie test_material_rueckruf.post_abfangen)."""
    from app.material.services import rueckruf
    post = []
    return post, mails_abfangen(rueckruf, lambda an, betreff, inhalt: post.append((an, betreff, inhalt)) or True)


post_zurueck = mails_zurueck


def post_der_meldungen():
    """Mails der Produktmeldungen direkt statt im Hintergrund und nur in eine Liste (wie test_material_zuordnung)."""
    from app.material.services import meldung
    return mails(meldung)


# --- 1. Modulstufe und Rollen -------------------------------------------------------------------------------------------


# Herkunft: test_material.py::test_rollen (Stufen und Häkchen der Nutzerverwaltung, Nachbesserung „Modulstufe“).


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


# Herkunft der folgenden Tests: test_material_stufen.py (Modulstufe, Nachbesserung vom 18.10.2026).


def _konto_sql(app, mail, name="", **spalten):
    """Ein Konto direkt in der Datenbank (wie es eine ältere Datenbank hinterlassen hat) – Passwort „passwort1“."""
    from werkzeug.security import generate_password_hash
    werte = dict({"email": mail, "password_hash": generate_password_hash("passwort1"), "name": name,
                  "created_at": "2026-10-01T00:00:00+00:00"}, **spalten)
    with app.app_context():
        from app import db
        return db.execute(f"INSERT INTO users ({', '.join(werte)}) VALUES ({','.join('?' * len(werte))})",
                          tuple(werte.values()))


def test_migration_9_10():
    """Eine Datenbank im Stand von Schritt 9 (Stufen aus Phase 1 in recht_material, Katalog-Häkchen, Freigaben aus
    Schritt 8): Schritt 10 setzt die Stufe – 2 für bisherige Katalogpfleger und die Plattform-Verwaltung, 1 für eine
    Stufe aus Phase 1 (auch den Materialwart mit 2), eine Freigabe (auch abgelaufen) oder das Häkchen Prüfer, sonst 0.
    Name, Aktivität und Status zählen nicht. mat_pruefer bleibt, mat_katalog fällt danach mit Schritt 37. Je geänderter
    Stufe und je aufgelöstem Katalog-Häkchen ein Journaleintrag „rollen“ am Konto, das Konto nur als Verweis. Ein
    zweiter Start und ein direkter zweiter Aufruf ändern nichts."""
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = anmelden(app, "admin@example.org", "geheim123")
        r = adm.post("/api/material/ordner", json={"name": "OG Migration", "kind": "gliederung"})
        assert r.status_code == 201, r.get_json()
        gid = r.json["ordner"]["id"]
        gestern = (_heute() - timedelta(days=1)).isoformat()
        # Die Spalte des Katalog-Häkchens bringt eine Sicherung aus Phase 1 mit – angelegt wird sie seit Schritt 37 nicht
        # mehr (db.MIGRATIONS).
        sql(app, "ALTER TABLE users ADD COLUMN mat_katalog INTEGER NOT NULL DEFAULT 0")
        faelle = {  # Name: (Spalten, Freigabe (Recht, bis) oder None, Stufe nach Schritt 10, Journal?)
            "phase1_mitglied": ({"recht_material": 1}, ("lesen", None), 1, False),
            "phase1_wart": ({"recht_material": 2}, ("verwalten", None), 1, True),
            "katalog_1": ({"recht_material": 1, "mat_katalog": 1}, ("lesen", None), 2, True),
            "katalog_0": ({"mat_katalog": 1}, None, 2, True),
            "haekchen": ({"mat_pruefer": 1, "urkundennummer": "1012-1010"}, None, 1, True),
            "freigabe": ({}, ("lesen", None), 1, True),
            "abgelaufen": ({}, ("lesen", gestern), 1, True),
            "nichts": ({}, None, 0, False),
            "pv": ({"recht_verwaltung": 2, "recht_material": 2}, None, 2, False),
            "pv_ohne": ({"recht_verwaltung": 2, "recht_material": 0}, None, 2, True),
            "ohne_namen": ({"name": ""}, ("lesen", None), 1, True),
            "deaktiviert": ({"recht_material": 1, "active": 0}, None, 1, False),
            "wartend": ({"status": "pending", "active": 0}, None, 0, False),
        }
        ids = {}
        for n, (spalten, freigabe, _, _) in faelle.items():
            spalten = dict({"name": f"Test {n}", "recht_material": 0}, **spalten)
            ids[n] = _konto_sql(app, f"{n}@example.org", **spalten)
            if freigabe:
                freigeben(adm, gid, ids[n], freigabe[0], bis=freigabe[1])
        admin_id = zeilen(app, "SELECT id FROM users WHERE email = 'admin@example.org'")[0]["id"]
        # Stand 9: Die Schemaversion zurück, kein Eintrag von Schritt 10, Kontoverweise nur teilweise.
        sql(app, "UPDATE mat_meta SET wert = '9' WHERE schluessel = 'schema_version'")
        # Die Plattform-Verwaltung trug damals überall 2 (Schritt 33 hebt sie erst später auf 3).
        sql(app, "UPDATE users SET recht_karte = 2, recht_wiki = 2, recht_pruefungen = 2, recht_material = 2, "
                 "recht_verwaltung = 2 WHERE email = 'admin@example.org'")
        sql(app, "UPDATE users SET mat_ref = NULL WHERE email LIKE 'katalog%' OR email LIKE 'phase1%'")
        vorher = {u["id"]: u for u in zeilen(app, "SELECT * FROM users")}
        katalog_alt = [(u["mat_katalog"], uid) for uid, u in vorher.items()]
        journal_vorher = zeilen(app, "SELECT MAX(id) AS m FROM mat_audit")[0]["m"] or 0

        app = make_app(tmp)                                    # Neustart: Schritt 10 läuft
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        nachher = {u["id"]: u for u in zeilen(app, "SELECT * FROM users")}
        # Schritt 10 schreibt die Verwaltung noch als 2, Schritt 33 (Stufe Redakteur) hebt sie danach auf 3 – das Journal
        # von Schritt 10 behält die 2.
        assert {n: nachher[ids[n]]["recht_material"] for n in faelle} == {n: 3 if f[2] == 2 else f[2] for n, f in faelle.items()}
        assert nachher[admin_id]["recht_material"] == 3
        # Nur die Stufe ändert sich: Häkchen, Urkundennummer, Name, Aktivität bleiben; mat_katalog entfernt Schritt 37
        # im selben Start. Die übrigen Stufen hebt nur Schritt 33 (Verwaltung 2 → 3).
        for uid, u in nachher.items():
            assert "mat_katalog" not in u
            assert {k_: v for k_, v in u.items() if k_ not in ("recht_material", "mat_ref")} == \
                {k_: (3 if k_.startswith("recht_") and v == 2 else v) for k_, v in vorher[uid].items()
                 if k_ not in ("recht_material", "mat_ref", "mat_katalog")}, u
        # Journal: je Konto mit geänderter Stufe oder aufgelöstem Katalog-Häkchen genau ein Eintrag – ohne E-Mail und
        # ohne Namen, das Konto als Verweis; keiner für 2 → 2, 1 → 1 und 0 → 0.
        e = zeilen(app, "SELECT * FROM mat_audit WHERE id > ? ORDER BY id", (journal_vorher,))
        assert all((x["entity"], x["action"], x["user_id"], x["user_name"]) == ("user", "rollen", None,
                                                                                "Migration Schritt 10") for x in e), e
        assert sorted(x["entity_id"] for x in e) == sorted(ids[n] for n, f in faelle.items() if f[3]), e
        for x in e:
            n = next(n for n, uid in ids.items() if uid == x["entity_id"])
            v, nach = json.loads(x["before_json"]), json.loads(x["after_json"])
            alt = dict({"recht_material": 0}, **faelle[n][0]).get("recht_material", 0)
            assert v == dict({"recht_material": alt}, **({"mat_katalog": 1} if "katalog" in n else {})), (n, v)
            assert nach == {"recht_material": faelle[n][2], "konto": {"ref": nachher[x["entity_id"]]["mat_ref"]},
                            "grund": "Modulstufe Material (Schritt 10)"}, (n, nach)
            assert len(nach["konto"]["ref"]) == 32
            assert "@" not in x["before_json"] + x["after_json"] and "Test " not in x["after_json"]

        # Wirkung: der bisherige Katalogpfleger ist Material-Verwaltung (alles, Katalog, Gliederungen); der Materialwart
        # aus Phase 1 verwaltet weiter nur über seine Freigabe; ohne Namen und ohne alles kein Zugang.
        kp = anmelden(app, "katalog_1@example.org", "passwort1")
        d = kp.get("/api/material/start").json["darf"]
        assert d["alles"] and d["katalog"] and d["gliederung_anlegen"] and not d["pruefen"], d
        wart = anmelden(app, "phase1_wart@example.org", "passwort1")
        d = wart.get("/api/material/start").json["darf"]
        assert d["verwalten"] and not d["alles"] and not d["katalog"], d
        assert wart.post("/api/material/ordner", json={"name": "OG Eigen", "kind": "gliederung"}).status_code == 403
        r = anmelden(app, "ohne_namen@example.org", "passwort1").get("/api/material/start")
        assert r.status_code == 403 and "Namen" in r.json["error"], r.get_json()
        r = anmelden(app, "nichts@example.org", "passwort1").get("/api/material/start")
        assert r.status_code == 403 and "nicht freigeschaltet" in r.json["error"], r.get_json()
        # Ohne Namen und ohne Stufe: zuerst die Stufe – der Name allein hülfe nicht (sonst zwei Runden).
        sql(app, "UPDATE users SET name = '' WHERE email = 'nichts@example.org'")
        r = anmelden(app, "nichts@example.org", "passwort1").get("/api/material/start")
        assert r.status_code == 403 and "nicht freigeschaltet" in r.json["error"], r.get_json()
        sql(app, "UPDATE users SET name = 'Test nichts' WHERE email = 'nichts@example.org'")
        r = anmelden(app, "abgelaufen@example.org", "passwort1").get("/api/material/start")
        assert r.status_code == 200 and not r.json["darf"]["lesen"], r.get_json()     # Zugang, kein Bestand

        # Ein zweiter Start ändert nichts – und Schritt 10 selbst ist wiederholbar.
        def stand():
            return {t: zeilen(app, f"SELECT * FROM {t} ORDER BY rowid") for t in ("users", "mat_audit", "mat_folder_grant")}
        vorher = stand()
        app = make_app(tmp)
        assert stand() == vorher
        # Seit Schritt 33 (Verwaltung = 3) ist Schritt 10 allein kein Leerlauf mehr – er schriebe die Verwaltung als 2;
        # in der Reihe mit Schritt 33, wie die Migration ihn immer laufen lässt, bleibt jede Stufe, wie sie war. Seit
        # Schritt 37 gehört die Spalte mat_katalog dazu, die Schritt 10 noch liest (hier mit den alten Werten zurück).
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        conn.execute("BEGIN")
        stufen = conn.execute("SELECT id, recht_material, recht_verwaltung FROM users ORDER BY id").fetchall()
        conn.execute("ALTER TABLE users ADD COLUMN mat_katalog INTEGER NOT NULL DEFAULT 0")
        conn.executemany("UPDATE users SET mat_katalog = ? WHERE id = ?", katalog_alt)
        models._schritt_10(conn)
        models._schritt_33(conn)
        models._schritt_37(conn)
        assert conn.execute("SELECT id, recht_material, recht_verwaltung FROM users ORDER BY id").fetchall() == stufen
        conn.rollback()
        conn.close()
    print("Migration 9 → 10 bestanden.")


def test_migration_produktion():
    """Eine Datenbank ohne Modul Material (wie main): Die Spalte recht_material entsteht mit der Plattform-Verwaltung
    auf 2, alle anderen 0 – Schritt 10 ändert daran nichts und schreibt nichts ins Journal."""
    from app import db as db_mod
    with tempfile.TemporaryDirectory() as tmp:
        alt = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        alt.executescript(db_mod.SCHEMA)
        for mail, verwaltung in (("admin@example.org", 2), ("mitglied@example.org", 0), ("gast@example.org", 0)):
            alt.execute("INSERT INTO users (email, password_hash, name, recht_verwaltung, created_at) VALUES (?,?,?,?,?)",
                        (mail, "x", mail.split("@")[0], verwaltung, "2026-01-01T00:00:00"))
        alt.commit()
        alt.close()
        app = make_app(tmp)
        stufen = {u["email"]: u["recht_material"] for u in zeilen(app, "SELECT email, recht_material FROM users")}
        # Die Nacharbeit schreibt 2 (Verwaltung damals), Schritt 33 hebt sie auf 3.
        assert stufen == {"admin@example.org": 3, "mitglied@example.org": 0, "gast@example.org": 0}, stufen
        assert not zeilen(app, "SELECT 1 FROM mat_audit WHERE user_name = 'Migration Schritt 10'")
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
    print("Migration ohne Modul (Produktion) bestanden.")


OHNE_STUFE_ERLAUBT = {
    "material.static": 200,                      # die Skripte des Moduls (keine Daten)
    "material.pruefseite": 200,                  # die Prüfseite für Protokolle ist öffentlich
    ("POST", "material_api.pruefen"): 400,       # ebenso ihre Schnittstelle (ohne Datei: 400)
    "material_api.meine_freigaben": 200,         # „Meine Freigaben“ – sagt, warum keine wirkt
    "material_api.unterschrift_lesen": 200,      # die eigene Unterschrift – im Profil nur zum Entfernen
    ("DELETE", "material_api.unterschrift_entfernen"): 200,   # seine Daten (hier ist keine da)
    # Die eigene Meldung löschen darf der Melder auch ohne Stufe (test_meldung_ohne_stufe) – eine fremde antwortet wie
    # eine unbekannte.
    ("DELETE", "material_api.meldung_loeschen"): 404,
    # „Meine PSA“ (Phase 3 · L1) für jedes aktive Konto mit Namen: die Seite und die Liste öffnen sich (hier leer), ein
    # Artikel, der nicht zugeordnet ist, antwortet wie ein unbekannter; die eigene Einstellung ohne „an“ 400. Mangel
    # melden ohne Stufe nur an der eigenen PSA – sonst 403 „nicht freigeschaltet“ wie jede Route.
    "material.meine_psa": 200,
    "material.meine_psa_artikel": 404,
    "material_api.psa_liste": 200,
    ("PUT", "material_api.psa_mails"): 400,
}


NUR_PLATTFORM_VERWALTUNG = {"material_api.konto_freigaben", "material_api.globalsuche_protokoll"}


def test_ohne_stufe_rundum():
    """Ein Konto mit Verwalter- und Prüffreigabe in B, Häkchen und Urkundennummer, aber ohne Stufe in der Materialablage:
    Jede Route der Material-Blueprints (über app.url_map) antwortet 403 – vor jeder Frage nach dem Gegenstand –, außer
    den wenigen in OHNE_STUFE_ERLAUBT; nichts ändert sich. Kein Reiter, Seiten und Medien 403. Mit Stufe Mitglied
    wirken dieselben Freigaben sofort."""
    from test_material_trennung import trennung_aufbau
    from test_material_ueberblick import MULTIPART, _stand, _url
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t, b = trennung_aufbau(tmp)
        app, ids = t.app, t.ids
        c, uid = neues_konto(app, "stufenlos@example.org", name="Stufenlos Test", stufe=0, mat_pruefer=True,
                             urkundennummer="1012-5555")
        freigeben(t.adm, t.b, uid, "verwalten")
        freigeben(t.adm, t.b, uid, "pruefen")
        form = zeilen(app, "SELECT id FROM mat_form ORDER BY id LIMIT 1")[0]["id"]
        pool = zeilen(app, "SELECT formular_id FROM mat_form WHERE id = ?", (form,))[0]["formular_id"]
        kennungen = {"iid": t.art_b["id"], "mid": b.meldung, "aid": b.anhang_id, "token": b.token, "gid": b.freigabe,
                     "kid": ids["karabiner"], "did": 999999, "ruid": 999999, "anid": 999999, "mfid": 999999, "sid": 999999,
                     "uid": uid,                            # „Rechte ändern“ je Person (02.11.2026)
                     "filename": "material.js", "n": 1,     # n: Datei einer Recherche (21.11.2026)
                     "lid": 999999,                         # Lauf der Recherche im Produktdialog (22.11.2026)
                     "art": "web", "dateiname": b.ordnerfoto[0].rsplit("/", 1)[1],
                     "jahr": _heute().year,                 # Jahresbericht (P4-L1) über („ordner“/„export“, fid)
                     ("produkte", "pid"): ids["hms"], ("produkt", "pid"): ids["hms"],
                     ("pruefungen", "pid"): t.entwurf_b, ("pruefung", "pid"): t.entwurf_b, ("punkte", "rid"): b.punkt,
                     ("ordner", "fid"): t.lager_b, ("export", "fid"): t.lager_b, ("formulare", "fid"): form,
                     ("formular", "fid"): form, ("durchgaenge", "rid"): t.durchgang_b, ("durchgang", "rid"): t.durchgang_b,
                     ("import", "kennung"): "0" * 32,       # Katalogimport im Hintergrund (24.10.2026)
                     "pf": pool}                            # Formular im Pool (Schritt 38)
        regeln = [r for r in app.url_map.iter_rules() if r.endpoint.split(".")[0] in ("material", "material_api")]
        vorher = _stand(app)
        gezaehlt = 0
        for regel in regeln:
            url = _url(regel, kennungen)
            for methode in sorted(regel.methods - {"HEAD", "OPTIONS"}):
                if methode == "GET":
                    r = c.get(url)
                elif regel.endpoint in MULTIPART:
                    r = c.open(url, method=methode, headers=H, content_type="multipart/form-data",
                               data={"file": (jpeg(), "x.jpg"), "titel": "x"})
                else:
                    r = c.open(url, method=methode, headers=H, json={})
                soll = OHNE_STUFE_ERLAUBT.get((methode, regel.endpoint), OHNE_STUFE_ERLAUBT.get(regel.endpoint, 403))
                assert r.status_code == soll, (methode, url, r.status_code, r.get_json(silent=True))
                if soll == 403 and r.is_json and regel.endpoint not in NUR_PLATTFORM_VERWALTUNG:
                    assert "nicht freigeschaltet" in r.json["error"], (methode, url, r.get_json())
                gezaehlt += 1
        assert gezaehlt >= 120, gezaehlt
        assert _stand(app) == vorher, "Ein Konto ohne Stufe hat etwas geändert."
        # Medien aus B (Ordnerfoto) und die Seiten: 403; kein Reiter in der Kopfleiste.
        for url in b.ordnerfoto + ["/materialablage", f"/materialablage/ordner/{t.lager_b}", f"/m/{b.token}"]:
            assert c.get(url).status_code == 403, url
        assert 'href="/materialablage"' not in c.get("/profil").get_data(as_text=True)
        assert c.get("/api/me").json["user"]["rechte"]["material"] == 0
        # „Meine Freigaben“ und die Liste am Ordner sagen, warum nichts wirkt.
        m = c.get("/api/material/freigaben/meine").json
        assert not m["zugang"] and {f["wirkt_nicht"] for f in m["freigaben"]} == {"kein Zugang zur Materialablage"}, m
        liste = t.wart_b.get(f"/api/material/ordner/{t.b}/freigaben").json["direkt"]
        z = [f for f in liste if f["konto"]["id"] == uid]
        assert {(f["recht"], f["wirkt"], f["wirkt_nicht"]) for f in z} == {
            ("verwalten", False, "kein Zugang zur Materialablage"), ("pruefen", False, "kein Zugang zur Materialablage")}
        # Mit Stufe Mitglied wirken dieselben Freigaben sofort – Verwalten und Prüfen in B.
        assert t.adm.put(f"/api/admin/users/{uid}", json={"rechte": {"material": 1}}).status_code == 200
        d = c.get("/api/material/start").json["darf"]
        assert d["verwalten"] and d["pruefen"] and d["qualifiziert"] and not d["alles"], d
        assert c.get(f"/api/material/ordner/{t.lager_b}").status_code == 200
        assert 'href="/materialablage"' in c.get("/profil").get_data(as_text=True)
    print("Ohne Stufe rundum bestanden.")


def test_mitglied_und_material_verwaltung():
    """Mitglied ohne Freigabe: Katalog lesen, Suche, keine Bestände, Katalog pflegen 403, keine Gliederung. Die
    Material-Verwaltung ohne Plattform-Verwaltung: sieht alle Bestände, pflegt den Katalog, legt Gliederungen und
    Rückrufe an, vergibt Freigaben überall (mit Notiz) – aber Nutzerverwaltung und Protokoll der globalen Suchen bleiben
    der Plattform-Verwaltung, und prüfen kann sie nur mit Häkchen, Urkundennummer und eigener Prüffreigabe."""
    pa = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            adm, mv = k["adm"], k["katalog"]
            ids = katalog_grund(adm)
            pruef_formulare(mv, ids)
            gid, _ = gliederung(adm)
            lager = ordner_neu(k["wart"], gid, "Lager")
            art = neuer_artikel(k["wart"], ids["hms"], lager, serial_no="ST-0001")["id"]
            mg, mg_id = neues_konto(app, "mitglied@example.org", name="Mitglied Test")
            r = mg.get("/api/material/start")
            assert r.status_code == 200 and r.json["bestand"] == 0, r.get_json()
            assert not any(v for x, v in r.json["darf"].items() if x in ("lesen", "verwalten", "pruefen", "katalog", "alles"))
            assert mg.get("/api/material/kategorien").status_code == 200
            assert mg.get(f"/api/material/produkte/{ids['hms']}").status_code == 200
            assert mg.get("/api/material/suche", query_string={"q": "ST-0001"}).json["gesamt"] == 0
            assert mg.get("/api/material/ordner").json["ordner"] == []
            gleich_wie_unbekannt(mg.get(f"/api/material/artikel/{art}"), mg.get("/api/material/artikel/999999"))
            r = mg.post("/api/material/kategorien", json={"name": "Neue Kategorie"})
            assert r.status_code == 403 and "Material-Verwaltung" in r.json["error"], r.get_json()
            r = mg.post("/api/material/ordner", json={"name": "OG Eigen", "kind": "gliederung"})
            assert r.status_code == 403 and "Material-Verwaltung" in r.json["error"], r.get_json()
            assert mg.post(RR.format(ids["hms"]), json={"title": "x"}).status_code == 403

            # Material-Verwaltung ohne Plattform-Verwaltung.
            assert zeilen(app, "SELECT recht_verwaltung FROM users WHERE id = ?", (k["katalog_id"],))[0][
                "recht_verwaltung"] == 0
            sql(app, "DELETE FROM mat_folder_grant WHERE user_id = ?", (k["katalog_id"],))   # ganz ohne Freigabe
            assert mv.get(f"/api/material/artikel/{art}").status_code == 200
            assert mv.get("/api/material/suche", query_string={"q": "ST-0001"}).json["gesamt"] == 1
            assert mv.post("/api/material/kategorien", json={"name": "Neue Kategorie"}).status_code == 201
            r = mv.post("/api/material/ordner", json={"name": "OG Neu", "kind": "gliederung"})
            assert r.status_code == 201, r.get_json()
            neu = r.json["ordner"]["id"]
            # Den ersten Materialwart der neuen Gliederung setzt sie selbst ein – an ein Mitglied, mit Notiz.
            r = mv.post(f"/api/material/ordner/{neu}/freigaben", json={"user_id": mg_id, "grundrecht": "verwalten",
                                                                         "notiz": "erster Materialwart"})
            assert r.status_code == 201 and r.json["liste"]["direkt"][0]["notiz"] == "erster Materialwart", r.get_json()
            assert mg.get("/api/material/start").json["darf"]["verwalten"]
            assert mg.post(f"/api/material/ordner/{neu}/freigaben",
                           json={"user_id": k["fuehrung_id"], "grundrecht": "lesen"}).status_code == 201
            r = mv.post(RR.format(ids["hms"]), json={"title": "Testrückruf", "mail": False})
            assert r.status_code == 201 and r.json["betroffen"] == 1 and "empfaenger" in r.json, r.get_json()
            assert mv.get("/api/admin/users").status_code == 403 and mv.get("/leitstelle").status_code == 403
            assert mv.get("/api/material/globalsuche/protokoll").status_code == 403
            assert mv.get("/api/material/freigaben", query_string={"user_id": mg_id}).status_code == 403
            # Prüfen: nicht von selbst – erst mit Häkchen, Urkundennummer und eigener Prüffreigabe.
            r = starten(mv, art)
            assert r.status_code == 403 and "Prüfer" in r.json["error"], r.get_json()
            assert adm.put(f"/api/admin/users/{k['katalog_id']}", json={"mat_pruefer": True,
                                                                         "urkundennummer": "1012-2020"}).status_code == 200
            assert starten(mv, art).status_code == 403
            # Die Prüffreigabe gibt sie sich selbst (Regel 1.6 Nr. 1, wie bisher die Plattform-Verwaltung) – dauerhaft
            # auch ohne Zeile für lesen oder verwalten, denn das Grundrecht hat sie überall.
            r = mv.post(f"/api/material/ordner/{gid}/freigaben", json={"user_id": k["katalog_id"], "pruefen": True})
            assert r.status_code == 201 and r.json["freigaben"][0]["bis"] is None and r.json["freigaben"][0]["wirkt"], \
                r.get_json()
            r = starten(mv, art)
            assert r.status_code == 201, r.get_json()
    finally:
        post_zurueck(pa[1])
    print("Mitglied und Material-Verwaltung bestanden.")


def test_haekchen_ohne_stufe():
    """Häkchen „Prüfer“ und Urkundennummer ohne Stufe: kein Zugang, die Prüffreigabe wirkt nicht („kein Zugang zum Modul
    Material“), keine Rückrufmail, die Personensuche für Freigaben findet das Konto nicht, die Urkundennummer lässt sich
    nicht eintragen, neu unterschreiben auch nicht – die hinterlegte Unterschrift zeigt das Profil nur zum Entfernen."""
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            adm, w = k["adm"], k["wart"]
            ids = katalog_grund(adm)
            pruef_formulare(k["katalog"], ids)
            gid, _ = gliederung(adm)
            art = neuer_artikel(w, ids["hms"], gid, serial_no="HK-0001")["id"]
            p, pid = neues_konto(app, "haken@example.org", name="Haken Test", mat_pruefer=True, urkundennummer="1012-3030")
            freigeben(adm, gid, pid, "lesen")
            freigeben(adm, gid, pid, "pruefen")
            unterschreiben(p)
            # Mit Stufe geprüft – danach nimmt die Verwaltung die Stufe (Häkchen und Nummer bleiben, wirken aber nicht).
            r = starten(p, art)
            assert r.status_code == 201, r.get_json()
            assert abschluss(p, r.json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
            assert adm.put(f"/api/admin/users/{pid}", json={"rechte": {"material": 0}}).status_code == 200
            u = {x["id"]: x for x in adm.get("/api/admin/users").json["users"]}[pid]
            assert u["mat_pruefer"] and u["urkunde_gueltig"] and u["rechte"]["material"] == 0 and u["mat_freigaben"] == 2
            r = p.get("/api/material/start")
            assert r.status_code == 403 and "nicht freigeschaltet" in r.json["error"], r.get_json()
            liste = {f["recht"]: f for f in w.get(f"/api/material/ordner/{gid}/freigaben").json["direkt"]
                     if f["konto"]["id"] == pid}
            assert {r_: (f["wirkt"], f["wirkt_nicht"], f["konto"]["qualifiziert"], f["konto"]["zugang"])
                    for r_, f in liste.items()} == {"lesen": (False, "kein Zugang zur Materialablage", False, False),
                                                   "pruefen": (False, "kein Zugang zur Materialablage", False, False)}
            # Eine neue Prüffreigabe gibt es dafür nicht (409), die Personensuche für Freigaben kennt das Konto nicht.
            r = w.post(f"/api/material/ordner/{gid}/freigaben", json={"user_id": pid, "pruefen": True,
                                                                       "pruefen_bis": (_heute() + timedelta(days=30)).isoformat()})
            assert r.status_code == 409 and "keinen Zugang zur Materialablage" in r.json["error"], r.get_json()
            assert w.get("/api/material/nutzer", query_string={"q": "Haken"}).json["nutzer"] == []
            assert [x["id"] for x in w.get("/api/material/nutzer", query_string={"q": "Haken", "zweck": "zuordnung"})
                    .json["nutzer"]] == [pid]
            # Keine Rückrufmail – er sieht den Artikel nicht mehr; der Verwalter schon.
            del post[:]
            assert k["katalog"].post(RR.format(ids["hms"]), json={"title": "Testrückruf"}).status_code == 201
            assert sorted(an for an, _, _ in post) == ["wart@example.org"], post
            # Profil: Urkundennummer 403, neu unterschreiben 403. Die hinterlegte Unterschrift zeigt der Abschnitt
            # trotzdem – nur zum Entfernen (ihre eigenen Daten, auch ohne Zugang); danach ist er weg.
            html = p.get("/profil").get_data(as_text=True)
            assert 'id="unterschrift" data-setzen="0"' in html and 'id="f-urkunde"' not in html, html
            assert "<h2>Unterschrift</h2>" in html and "keinen Zugang zur Materialablage" in html
            assert p.put("/api/material/urkundennummer", json={"urkundennummer": "1012-3031"}).status_code == 403
            assert p.put("/api/material/unterschrift", json={"bild": unterschrift_daten()}).status_code == 403
            r = p.get("/api/material/unterschrift")
            assert r.status_code == 200 and r.json["unterschrift"].startswith("data:image/png"), r.get_json()
            assert p.delete("/api/material/unterschrift", headers=H).status_code == 200
            assert zeilen(app, "SELECT signature_png FROM users WHERE id = ?", (pid,)) == [{"signature_png": None}]
            assert zeilen(app, "SELECT action, user_id FROM mat_audit WHERE entity = 'user' AND entity_id = ? "
                               "ORDER BY id DESC LIMIT 1", (pid,)) == [{"action": "unterschrift", "user_id": pid}]
            assert 'id="unterschrift"' not in p.get("/profil").get_data(as_text=True)
    finally:
        post_zurueck(alt)
    print("Häkchen ohne Stufe bestanden.")


def test_namenlos_startseite():
    """Ein namenloses Konto von früher mit Stufe Mitglied (Schritt 10 setzt auch solche auf 1): Die Startseite (seit dem
    02.11.2026 über alle Module) zeigt keine Kachel der Materialablage, nur den Lesemodus des Wikis, und die Kopfleiste
    zeigt „Material“ nicht – beides erst mit Namen. /materialablage selbst sagt, was fehlt."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        uid = _konto_sql(app, "namenlos@example.org", name="", recht_material=1, recht_wiki=0, recht_karte=0)
        c = anmelden(app, "namenlos@example.org", "passwort1")
        # Die Strömipedia steht als Abschnitt mit Karten, ohne Kachel (Plan Phase 5d, F48).
        kacheln = lambda: [x["modul"] for x in c.get("/api/start").json["kacheln"]]  # noqa: E731
        assert c.get("/").status_code == 200 and kacheln() == [] and c.get("/api/start").json["abschnitte"] is not None
        assert 'href="/materialablage"' not in c.get("/profil").get_data(as_text=True)
        r = c.get("/materialablage")
        assert r.status_code == 403 and "braucht dein Konto einen Namen" in r.get_data(as_text=True)
        sql(app, "UPDATE users SET name = 'Namenlos Test' WHERE id = ?", (uid,))
        assert kacheln() == ["material"]
        assert 'href="/materialablage"' in c.get("/profil").get_data(as_text=True)
        assert c.get("/materialablage").status_code == 200
    print("Namenloses Konto: Startseite bestanden.")


def test_meldung_ohne_stufe():
    """Ein Melder, dem die Verwaltung die Stufe nimmt, liest seine Meldung nicht mehr (403 „nicht freigeschaltet“ wie
    jede Route des Moduls – sie zeigt Katalog und Antwort der Material-Verwaltung), die Liste und die Fotos auch nicht.
    Löschen darf er seine eigene weiter (seine Angaben); eine fremde antwortet wie eine unbekannte. Mit Stufe liest er
    sie wieder."""
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        anderer, _ = neues_konto(app, "wart2@example.org", "verwalten", name="Wart Zwei")
        gid, _ = gliederung(adm)

        def melden(c, modell):
            r = c.post("/api/material/meldungen", headers=H, content_type="multipart/form-data",
                       data={"manufacturer": "Meldewerk", "model": modell, "folder_id": str(gid),
                             "fotos": [(jpeg(), "foto.jpg")]})
            assert r.status_code == 201, r.get_json()
            return r.json["meldung"]
        eigene, behalten = melden(w, "Modell Eigen"), melden(w, "Modell Bleibt")
        fremde = melden(anderer, "Modell Fremd")
        foto = eigene["fotos"][0]["web"]
        assert w.get(f"/api/material/meldungen/{eigene['id']}").status_code == 200 and w.get(foto).status_code == 200
        assert adm.put(f"/api/admin/users/{k['wart_id']}", json={"rechte": {"material": 0}}).status_code == 200
        for url in (f"/api/material/meldungen/{eigene['id']}", f"/api/material/meldungen/{fremde['id']}",
                    "/api/material/meldungen/999999", "/api/material/meldungen"):
            r = w.get(url)
            assert r.status_code == 403 and "nicht freigeschaltet" in r.json["error"], (url, r.get_json())
        assert w.get(foto).status_code == 403
        gleich_wie_unbekannt(w.delete(f"/api/material/meldungen/{fremde['id']}", headers=H),
                             w.delete("/api/material/meldungen/999999", headers=H))
        assert w.delete(f"/api/material/meldungen/{eigene['id']}", headers=H).status_code == 200
        assert [m["id"] for m in zeilen(app, "SELECT id FROM mat_product_request ORDER BY id")] == [behalten["id"],
                                                                                                    fremde["id"]]
        assert adm.put(f"/api/admin/users/{k['wart_id']}", json={"rechte": {"material": 1}}).status_code == 200
        assert w.get(f"/api/material/meldungen/{behalten['id']}").status_code == 200
    print("Meldung ohne Stufe bestanden.")


def test_mail_meldung():
    """Eine neue Produktmeldung geht an die Material-Verwaltung ohne Plattform-Verwaltung – nicht an deaktivierte und
    namenlose Konten der Stufe Verwaltung; gibt es keine, an die Plattform-Verwaltung."""
    with post_der_meldungen() as post, tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        gid, _ = gliederung(k["adm"])
        _, weg = neues_konto(app, "mv-weg@example.org", name="MV Deaktiviert", rechte={"material": 3})
        _, leer = neues_konto(app, "mv-leer@example.org", name="MV Leer", rechte={"material": 3})
        assert k["adm"].put(f"/api/admin/users/{weg}", json={"active": False}).status_code == 200
        sql(app, "UPDATE users SET name = '' WHERE id = ?", (leer,))

        def melden(modell):
            del post[:]
            r = k["wart"].post("/api/material/meldungen", headers=H, json={"manufacturer": "Meldewerk", "model": modell,
                                                                           "folder_id": gid})
            assert r.status_code == 201, r.get_json()
            return sorted(an for an, _, _ in post)
        assert melden("Modell Eins") == ["katalog@example.org"]
        sql(app, "UPDATE users SET recht_material = 1 WHERE id = ?", (k["katalog_id"],))
        assert melden("Modell Zwei") == ["admin@example.org"]
    print("Mail zur Meldung bestanden.")


def test_vorgabe_neue_konten():
    """Neue Konten (Kontoanfrage und Nutzerverwaltung ohne Angabe) bekommen Mitglied in der Materialablage und sonst nichts;
    der allererste Nutzer weiter überall Verwaltung. Vorhandene Konten bleiben, wie sie sind. Mit der Freigabe einer
    Kontoanfrage steht die Stufe im Journal des Moduls („rollen“)."""
    keys = ("ADMIN_EMAIL", "ADMIN_PASSWORD")
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as leer:
        make_app(tmp)                                          # setzt die Umgebung wie alle Tests
        alt = {x: os.environ.get(x) for x in keys + ("DATA_DIR",)}
        os.environ.update({x: "" for x in keys})
        os.environ["DATA_DIR"] = leer                          # eine leere Datenbank ohne Administrator aus der .env
        try:
            from app import create_app
            app = create_app()
            app.config["TESTING"] = True
            erst = app.test_client()
            r = erst.post("/api/auth/register", json={"email": "erst@example.org", "password": "passwort1",
                                                      "name": "Erste Person", "gliederung": "OG Test"})
            assert r.status_code == 201 and r.json["pending"] is False, r.get_json()
            assert r.json["user"]["rechte"] == {m: 3 for m in ("karte", "wiki", "pruefungen", "material", "verwaltung")}
            zweit = app.test_client()
            r = zweit.post("/api/auth/register", json={"email": "zweit@example.org", "password": "passwort1",
                                                       "name": "Zweite Person", "gliederung": "OG Test"})
            assert r.status_code == 201 and r.json["pending"] is True, r.get_json()
            u = [x for x in erst.get("/api/admin/users").json["users"] if x["email"] == "zweit@example.org"][0]
            assert u["rechte"] == {"karte": 0, "wiki": 0, "pruefungen": 0, "material": 1, "verwaltung": 0}, u
            assert zeilen(app, "SELECT recht_karte, recht_wiki, recht_material FROM users WHERE id = ?", (u["id"],)) == [
                {"recht_karte": 0, "recht_wiki": 0, "recht_material": 1}]
            # Die Stufe steht im Journal des Moduls, sobald sie wirkt – mit der Freigabe der Anfrage, die freigebende
            # Verwaltung als Handelnde (wie beim Anlegen in der Nutzerverwaltung). Vorher und für eine abgelehnte
            # Anfrage nichts.
            def rollen(uid):
                return zeilen(app, "SELECT user_id, user_name, before_json, after_json FROM mat_audit WHERE entity = 'user' "
                                   "AND entity_id = ? AND action = 'rollen'", (uid,))
            assert rollen(u["id"]) == []
            dritt = app.test_client().post("/api/auth/register", json={
                "email": "dritt@example.org", "password": "passwort1", "name": "Dritte Person", "gliederung": "OG Test"})
            assert dritt.status_code == 201
            d_id = [x for x in erst.get("/api/admin/users").json["users"] if x["email"] == "dritt@example.org"][0]["id"]
            assert erst.post(f"/api/admin/users/{d_id}/reject", headers=H, json={}).status_code == 200
            assert rollen(d_id) == []
            r = erst.post(f"/api/admin/users/{u['id']}/approve", headers=H, json={})
            assert r.status_code == 200, r.get_json()
            erst_id = zeilen(app, "SELECT id FROM users WHERE email = 'erst@example.org'")[0]["id"]
            e = rollen(u["id"])
            assert len(e) == 1 and e[0]["user_id"] == erst_id and e[0]["user_name"] == "Erste Person", e
            assert e[0]["before_json"] is None and json.loads(e[0]["after_json"]) == {
                "recht_material": 1, "mat_pruefer": 0, "grund": "Kontoanfrage freigegeben"}, e
            # Gesamtprüfung: Das Profil eines neuen Kontos (Wiki im Lesemodus, Material Mitglied) erklärt das Profilbild
            # mit Wiki-Seiten – „Artikel“ heißt in der Materialablage der Ausrüstungsgegenstand.
            neu = app.test_client()
            assert neu.post("/api/auth/login", json={"email": "zweit@example.org", "password": "passwort1"}).status_code == 200
            profil = neu.get("/profil").get_data(as_text=True)
            assert "neben deinem Namen an jeder Seite der Strömipedia, die du erstellt oder bearbeitet hast" in profil
            assert "an jedem Artikel" not in profil
            # Eine Kontoanfrage, der die Verwaltung vor der Freigabe Material „–“ gibt, hinterlässt beim Freigeben nichts.
            assert app.test_client().post("/api/auth/register", json={
                "email": "viert@example.org", "password": "passwort1", "name": "Vierte Person",
                "gliederung": "OG Test"}).status_code == 201
            v_id = [x for x in erst.get("/api/admin/users").json["users"] if x["email"] == "viert@example.org"][0]["id"]
            assert erst.put(f"/api/admin/users/{v_id}", json={"rechte": {"material": 0}}).status_code == 200
            n = len(rollen(v_id))
            assert erst.post(f"/api/admin/users/{v_id}/approve", headers=H, json={}).status_code == 200
            assert len(rollen(v_id)) == n
        finally:
            for x, v in alt.items():
                os.environ[x] = v or ""
    # Die Vorgabe steht an einer Stelle (auth.VORGABE_NEU) – Nutzerverwaltung und Oberfläche nennen dieselbe.
    from app import api_admin, auth
    assert api_admin.VORGABE == auth.VORGABE_NEU == {"karte": 0, "wiki": 0, "pruefungen": 0, "material": 1,
                                                     "verwaltung": 0}
    # Dieselbe Vorgabe im Dialog „Neues Konto“ der Nutzerverwaltung misst test_mat_bestand_browser.py (freigaben_leitstelle).
    print("Vorgabe neuer Konten bestanden.")


# --- 2. Freigaben erteilen, ändern, entziehen (Bauentwurf 8.3, Regeln 1.6) ------------------------------------------------


# Herkunft: test_material_freigaben.py (Phase 2 · Lieferung 1, Paket B) – bis Abschnitt 5 ohne eigenen Vermerk.


def test_erteilen_aendern_entziehen():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        lager = ordner_neu(w, gid, "Lager")
        helfer, helfer_id = neues_konto(app, "helfer@example.org", name="Helfer Test")
        # Mitglied ohne Freigabe: Modulzugang (Katalog, Suche), aber kein Bestand.
        r = helfer.get("/api/material/start")
        assert r.status_code == 200 and not r.json["darf"]["lesen"], r.get_json()

        r = erteilen(w, lager, user_id=helfer_id, grundrecht="lesen", notiz="Testnotiz Schrank 3")
        assert r.status_code == 201, r.get_json()
        f = r.json["freigaben"][0]
        assert set(f) == EINTRAG | {"notiz"} and set(f["konto"]) == KONTO, f
        assert (f["recht"], f["bis"], f["notiz"], f["vergeben_von"], f["aenderbar"], f["wirkt"]) == (
            "lesen", None, "Testnotiz Schrank 3", "wart", True, True), f
        assert f["ordner"] == {"id": lager, "pfad": "OG Musterstadt / Lager"}, f
        assert [x["id"] for x in r.json["liste"]["direkt"]] == [f["id"]]
        # Wirkt sofort – die Person sieht das Lager, aber nicht die Gliederung darüber.
        assert helfer.get(f"/api/material/ordner/{lager}").status_code == 200
        assert helfer.get(f"/api/material/ordner/{gid}").status_code == 404

        e = journal(app, lager)
        assert [x["action"] for x in e] == ["freigabe_erteilt"] and e[0]["user_name"] == "wart"
        assert e[0]["vorher"] is None and e[0]["nachher"] == {
            "freigabe": f["id"], "konto": {"ref": ref(app, helfer_id)}, "recht": "lesen", "bis": None,
            "notiz_geaendert": True}, e[0]

        # Ändern: Recht, Ende, Notiz – im Journal vorher und nachher, die Notiz nur als „geändert“.
        r = w.put(f"/api/material/freigaben/{f['id']}", json={"recht": "verwalten", "bis": tag(100), "notiz": "Testnotiz neu"})
        assert r.status_code == 200 and r.json["freigabe"]["recht"] == "verwalten", r.get_json()
        assert r.json["freigabe"]["bis"] == tag(100) and r.json["freigabe"]["notiz"] == "Testnotiz neu"
        r = w.put(f"/api/material/freigaben/{f['id']}", json={"notiz": "Testnotiz drei"})
        assert r.status_code == 200, r.get_json()
        assert w.put(f"/api/material/freigaben/{f['id']}", json={"notiz": "Testnotiz drei"}).status_code == 200   # nichts neu
        e = journal(app, lager)
        assert [x["action"] for x in e] == ["freigabe_erteilt", "freigabe_geaendert", "freigabe_geaendert"], e
        assert e[1]["vorher"] == {"freigabe": f["id"], "konto": {"ref": ref(app, helfer_id)}, "recht": "lesen", "bis": None}
        assert e[1]["nachher"] == {"freigabe": f["id"], "konto": {"ref": ref(app, helfer_id)}, "recht": "verwalten",
                                   "bis": tag(100), "notiz_geaendert": True}
        assert e[2]["vorher"]["recht"] == e[2]["nachher"]["recht"] == "verwalten" and e[2]["nachher"]["notiz_geaendert"]
        assert grant(app, lager, helfer_id, "verwalten")["updated_at"]

        # Entziehen: Journal mit dem Stand davor; danach ist das Lager zu.
        r = w.delete(f"/api/material/freigaben/{f['id']}", headers=H)
        assert r.status_code == 200 and r.json["offene_entwuerfe"] == 0, r.get_json()
        e = journal(app, lager)
        assert e[-1]["action"] == "freigabe_entzogen" and e[-1]["nachher"] is None
        assert e[-1]["vorher"] == {"freigabe": f["id"], "konto": {"ref": ref(app, helfer_id)}, "recht": "verwalten",
                                   "bis": tag(100)}
        assert helfer.get(f"/api/material/ordner/{lager}").status_code == 404     # Mitglied ohne Freigabe: wie unbekannt
        assert w.delete(f"/api/material/freigaben/{f['id']}", headers=H).json == w.delete("/api/material/freigaben/999999", headers=H).json

        # Die Notiz steht nirgends im Journal – auch Name und E-Mail der Person nicht (nur der Verweis).
        alles = json.dumps(zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'folder'"), ensure_ascii=False, default=str)
        assert "Testnotiz" not in alles and "helfer@example.org" not in alles and "Helfer Test" not in alles
        # Der Verlauf nennt das Konto mit Namen – den Verweis selbst gibt er nicht heraus.
        v = liste(w, lager)["verlauf"]
        assert [x["aktion"] for x in v] == ["freigabe_entzogen", "freigabe_geaendert", "freigabe_geaendert",
                                            "freigabe_erteilt"], v
        assert {x["konto"] for x in v} == {"Helfer Test"} and {x["wer"] for x in v} == {"wart"}
        assert v[2]["recht_vorher"] == "lesen" and v[2]["bis_vorher"] is None and v[2]["notiz_geaendert"]
        assert ref(app, helfer_id) not in json.dumps(v)

        # Nach jedem Schreiben gilt sofort der neue Stand (sicht_verwerfen): Setzt sich der Materialwart selbst auf
        # lesen herab, zeigt schon die Antwort, dass er die Zeile nicht mehr ändern darf.
        w2, w2_id = neues_konto(app, "wart2@example.org", name="Wart Zwei")
        freigeben(adm, gid, w2_id, "verwalten")
        eigen = grant(app, gid, k["wart_id"], "verwalten")
        r = w.put(f"/api/material/freigaben/{eigen['id']}", json={"recht": "lesen"})
        assert r.status_code == 200 and r.json["freigabe"]["recht"] == "lesen", r.get_json()
        assert r.json["freigabe"]["eigen"] and not r.json["freigabe"]["aenderbar"], r.get_json()
        assert w.get(FR.format(gid)).status_code == 403
        # Ebenso beim Erteilen: Die Liste in der Antwort zeigt die neue Zeile mit Notiz.
        r = erteilen(w2, gid, user_id=helfer_id, grundrecht="lesen", notiz="Testnotiz")
        assert r.status_code == 201 and helfer_id in [x["konto"]["id"] for x in r.json["liste"]["direkt"]], r.get_json()
    print("Erteilen, ändern, entziehen bestanden.")


def test_vorlagen_eine_transaktion():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        vorher = len(journal(app, gid))
        # „Prüfer“ an ein Konto ohne Qualifikation: Die Prüffreigabe scheitert – und das Grundrecht entsteht auch nicht.
        _, ohne_id = neues_konto(app, "ohne-quali@example.org", name="Ohne Quali")
        r = erteilen(w, gid, user_id=ohne_id, grundrecht="lesen", pruefen_bis=tag(200))
        assert r.status_code == 409 and "Prüferqualifikation" in r.json["error"], r.get_json()
        assert not zeilen(app, "SELECT 1 FROM mat_folder_grant WHERE user_id = ?", (ohne_id,))
        assert len(journal(app, gid)) == vorher

        p2, p2_id = neues_konto(app, "pruefer2@example.org", name="Prüferin Zwei", mat_pruefer=True, urkundennummer="1012-4712")
        r = erteilen(w, gid, user_id=p2_id, grundrecht="lesen", pruefen_bis=tag(200))          # Vorlage „Prüfer“
        assert r.status_code == 201 and [(f["recht"], f["bis"]) for f in r.json["freigaben"]] == [
            ("lesen", None), ("pruefen", tag(200))], r.get_json()
        e = journal(app, gid)[vorher:]
        assert [(x["action"], x["nachher"]["recht"]) for x in e] == [("freigabe_erteilt", "lesen"),
                                                                      ("freigabe_erteilt", "pruefen")], e
        # Noch einmal mit anderem Ende: die vorhandenen Zeilen ändern sich, es entsteht keine zweite.
        r = erteilen(w, gid, user_id=p2_id, grundrecht="verwalten", pruefen_bis=tag(300))     # „Materialwart und Prüfer“
        assert r.status_code == 201, r.get_json()
        assert [(x["permission"], x["valid_until"]) for x in zeilen(
            app, "SELECT permission, valid_until FROM mat_folder_grant WHERE user_id = ? ORDER BY permission", (p2_id,))] == [
            ("pruefen", tag(300)), ("verwalten", None)]
        assert [x["action"] for x in journal(app, gid)[vorher + 2:]] == ["freigabe_geaendert", "freigabe_geaendert"]
        # „Externer Prüfer“: nur die Prüffreigabe, an einem Unterordner.
        lager = ordner_neu(w, gid, "Lager")
        ext, ext_id = neues_konto(app, "extern@example.org", name="Extern Test", mat_pruefer=True, urkundennummer="1012-8001")
        r = erteilen(w, lager, user_id=ext_id, grundrecht=None, pruefen_bis=tag(60))
        assert r.status_code == 201 and [f["recht"] for f in r.json["freigaben"]] == ["pruefen"], r.get_json()
        assert ext.get(f"/api/material/ordner/{lager}").status_code == 200
        # Weder Grundrecht noch Prüffreigabe: 400.
        r = erteilen(w, gid, user_id=ext_id, grundrecht=None, pruefen_bis=None)
        assert r.status_code == 400 and "Recht wählen" in r.json["error"], r.get_json()
        r = erteilen(w, gid, user_id=ext_id, grundrecht="pruefen")
        assert r.status_code == 400, r.get_json()
    print("Vorlagen in einer Transaktion bestanden.")


def test_grenzen():
    from app.material.services.interval import plus_monate
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, sys_a = gliederung(adm)
        lager = ordner_neu(w, gid, "Lager")
        b, sys_b = gliederung(adm, "OG Nachbarstadt", standard=False)
        wart_b, wart_b_id = neues_konto(app, "wart_b@example.org", name="Wart Nachbarstadt")
        fremd = freigeben(adm, b, wart_b_id, "verwalten")
        helfer, helfer_id = neues_konto(app, "helfer@example.org", name="Helfer Test")

        # Nr. 11: fremder Ordner (andere Gliederung) antwortet wie ein unbekannter – beim Lesen, Erteilen, Ändern.
        for m in ("get", "post"):
            r1 = getattr(w, m)(FR.format(b), json={"user_id": helfer_id, "grundrecht": "lesen"})
            r2 = getattr(w, m)(FR.format(999999), json={"user_id": helfer_id, "grundrecht": "lesen"})
            assert r1.status_code == r2.status_code == 404 and r1.json == r2.json, (r1.get_json(), r2.get_json())
        for m in ("put", "delete"):
            r1 = getattr(w, m)(f"/api/material/freigaben/{fremd}", json={"bis": tag(5)}, headers=H)
            r2 = getattr(w, m)("/api/material/freigaben/999999", json={"bis": tag(5)}, headers=H)
            assert r1.status_code == r2.status_code == 404 and r1.json == r2.json, (r1.get_json(), r2.get_json())
        r = w.post(f"{FR.format(b)}/verlaengern", json={"bis": tag(30)})
        assert r.status_code == 404 and r.json == w.post(f"{FR.format(999999)}/verlaengern", json={}).json
        # Sichtbar, aber nicht verwaltet: 403 (Führungskraft).
        assert k["fuehrung"].get(FR.format(gid)).status_code == 403
        assert erteilen(k["fuehrung"], gid, user_id=helfer_id, grundrecht="lesen").status_code == 403
        eigen_w = grant(app, gid, k["wart_id"], "verwalten")["id"]
        assert k["fuehrung"].put(f"/api/material/freigaben/{eigen_w}", json={}).status_code == 403
        # Nr. 11: Systemordner 409 – auch für den Verwalter der Gliederung.
        for s in sys_a.values():
            r = erteilen(w, s, user_id=helfer_id, grundrecht="lesen")
            assert r.status_code == 409 and "Gesperrt" in r.json["error"], r.get_json()
            assert w.get(FR.format(s)).status_code == 409

        # Nr. 12: nicht vorhanden, deaktiviert, ohne Namen – dieselbe 404; Unsinn 400; „7“ und 7.0 gelten.
        inaktiv, inaktiv_id = neues_konto(app, "inaktiv@example.org", name="Inaktiv Test")
        assert adm.put(f"/api/admin/users/{inaktiv_id}", json={"active": False}).status_code == 200
        ohne = adm.post("/api/admin/users", json={"email": "ohne@example.org", "password": "passwort1",
                                                  "rechte": {"material": 0}}).json["user"]["id"]
        antworten = [erteilen(w, gid, user_id=u, grundrecht="lesen") for u in (999999, inaktiv_id, ohne)]
        assert all(r.status_code == 404 for r in antworten) and len({json.dumps(r.json) for r in antworten}) == 1, \
            [r.get_json() for r in antworten]
        assert antworten[0].json == {"error": "Konto nicht gefunden."}
        assert erteilen(w, gid, user_id="sieben", grundrecht="lesen").status_code == 400
        assert erteilen(w, gid, user_id=str(helfer_id), grundrecht="lesen").status_code == 201
        assert erteilen(w, gid, user_id=float(helfer_id), grundrecht="verwalten").status_code == 201
        # Nr. 2/12: ein aktives Konto mit Namen, aber ohne Zugang zum Modul (Stufe 0) – 409 mit Klartext, nichts
        # geschrieben; zuordnen ließe sich ihm dagegen ein Artikel (test_material_stufen).
        stufenlos, stufenlos_id = neues_konto(app, "stufenlos@example.org", name="Stufenlos Test", stufe=0)
        r = erteilen(w, gid, user_id=stufenlos_id, grundrecht="lesen")
        assert r.status_code == 409 and "keinen Zugang zur Materialablage" in r.json["error"], r.get_json()
        assert grant(app, gid, stufenlos_id, "lesen") is None

        # Nr. 8 und 9: Enddaten. Ohne Ende („“ oder null) nur mit Grundrecht am Anker – das hat der Prüfer (lesen an
        # der Gliederung), der externe Prüfer nicht (Nachbesserung vom 18.10.2026, mehr in test_dauerhaft_pruefen).
        ext, ext_id = neues_konto(app, "extern@example.org", name="Extern Test", mat_pruefer=True, urkundennummer="1012-8001")
        r = erteilen(w, gid, user_id=ext_id, pruefen_bis="")
        assert r.status_code == 400 and "nur zusammen mit lesen oder verwalten" in r.json["error"], r.get_json()
        assert grant(app, gid, ext_id, "pruefen") is None
        assert erteilen(w, gid, user_id=ext_id, pruefen_bis=tag(30)).status_code == 201
        pz = grant(app, gid, ext_id, "pruefen")["id"]
        r = w.put(f"/api/material/freigaben/{pz}", json={"bis": None})
        assert r.status_code == 400 and "Enddatum" in r.json["error"], r.get_json()
        assert grant(app, gid, ext_id, "pruefen")["valid_until"] == tag(30)
        assert erteilen(w, gid, user_id=k["pruefer_id"], pruefen_bis="").status_code == 201
        assert grant(app, gid, k["pruefer_id"], "pruefen")["valid_until"] is None
        grenze = plus_monate(_heute(), 24)
        r = erteilen(w, gid, user_id=k["pruefer_id"], pruefen_bis=(grenze + timedelta(days=1)).isoformat())
        assert r.status_code == 400 and "24 Monate" in r.json["error"], r.get_json()
        assert erteilen(w, gid, user_id=k["pruefer_id"], pruefen_bis=grenze.isoformat()).status_code == 201
        r = erteilen(w, gid, user_id=helfer_id, grundrecht="lesen", grund_bis=tag(-1))
        assert r.status_code == 400 and "Vergangenheit" in r.json["error"], r.get_json()
        assert erteilen(w, gid, user_id=helfer_id, grundrecht="lesen", grund_bis="31.12.2027").status_code == 400
        # Nr. 8: ohne Qualifikation – Häkchen fehlt oder Urkundennummer fehlt – 409 mit demselben Text.
        urk, urk_id = neues_konto(app, "haekchen@example.org", name="Nur Häkchen", mat_pruefer=True)
        r1 = erteilen(w, gid, user_id=helfer_id, pruefen_bis=tag(30))
        r2 = erteilen(w, gid, user_id=urk_id, pruefen_bis=tag(30))
        assert r1.status_code == r2.status_code == 409 and r1.json == r2.json, (r1.get_json(), r2.get_json())
        assert "Häkchen der Verwaltung und Urkundennummer" in r1.json["error"]
        # Nr. 10: Notiz höchstens 200 Zeichen, eine Zeile.
        assert erteilen(w, gid, user_id=helfer_id, grundrecht="lesen", notiz="x" * 201).status_code == 400
        assert erteilen(w, gid, user_id=helfer_id, grundrecht="lesen", notiz="Testzeile eins\nTestzeile zwei").status_code == 201
        assert grant(app, gid, helfer_id, "lesen")["note"] == "Testzeile eins Testzeile zwei"

        # Nr. 3 und 5 mit einem befristeten Verwalter (verwalten bis in 80 Tagen, dazu eine eigene Lesefreigabe am Lager).
        gast, gast_id = neues_konto(app, "gast@example.org", name="Gast Test")
        freigeben(adm, gid, gast_id, "verwalten", bis=tag(80))
        eigen = freigeben(adm, lager, gast_id, "lesen", bis=tag(20))
        hilfe2, hilfe2_id = neues_konto(app, "helfer2@example.org", name="Helfer Zwei")
        r = erteilen(gast, lager, user_id=hilfe2_id, grundrecht="lesen")
        assert r.status_code == 403 and "Dauerhaft vergibt nur" in r.json["error"], r.get_json()
        r = erteilen(gast, lager, user_id=hilfe2_id, grundrecht="lesen", grund_bis=tag(81))
        assert r.status_code == 403 and "eigene Verwalterfreigabe" in r.json["error"], r.get_json()
        assert erteilen(gast, lager, user_id=hilfe2_id, grundrecht="lesen", grund_bis=tag(80)).status_code == 201
        r = gast.put(f"/api/material/freigaben/{eigen}", json={"bis": tag(30)})                # eigene verlängern
        assert r.status_code == 403 and "eigene Freigabe" in r.json["error"], r.get_json()
        r = gast.put(f"/api/material/freigaben/{eigen}", json={"recht": "verwalten"})          # eigene heraufsetzen
        assert r.status_code == 403, r.get_json()
        r = erteilen(gast, lager, user_id=gast_id, pruefen_bis=tag(10))                         # sich selbst neu
        assert r.status_code == 403 and "Dir selbst" in r.json["error"], r.get_json()
        assert gast.put(f"/api/material/freigaben/{eigen}", json={"bis": tag(10)}).status_code == 200   # verkürzen geht
        assert grant(app, lager, gast_id, "lesen")["valid_until"] == tag(10)

        # Nr. 1: Die Verwaltung darf überall – dauerhaft, auch sich selbst eine Prüffreigabe (mit Qualifikation); die
        # 24 Monate und die Qualifikation gelten auch für sie.
        assert erteilen(adm, b, user_id=helfer_id, grundrecht="verwalten").status_code == 201
        a_id = adm_id(adm)
        assert erteilen(adm, b, user_id=a_id, pruefen_bis=tag(30)).status_code == 409
        assert adm.put(f"/api/admin/users/{a_id}", json={"mat_pruefer": True, "urkundennummer": "1012-0099"}).status_code == 200
        assert erteilen(adm, b, user_id=a_id, pruefen_bis=tag(30)).status_code == 201
        assert erteilen(adm, b, user_id=a_id, pruefen_bis=(grenze + timedelta(days=1)).isoformat()).status_code == 400
        assert erteilen(adm, sys_b["gesperrt"], user_id=helfer_id, grundrecht="lesen").status_code == 409
    print("Grenzen aus 1.6 bestanden.")


# Übernahme-Schutz (Kritik 4).


def test_uebernahme_schutz():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        gast, gast_id = neues_konto(app, "gast@example.org", name="Gast Test")
        freigeben(adm, gid, gast_id, "verwalten", bis=tag(40))
        dauer = grant(app, gid, k["wart_id"], "verwalten")["id"]
        # Der befristete Gast kann den dauerhaften Verwalter weder entziehen noch kürzen noch herabsetzen.
        for m, d in (("delete", None), ("put", {"bis": tag(10)}), ("put", {"recht": "lesen"})):
            r = getattr(gast, m)(f"/api/material/freigaben/{dauer}", json=d, headers=H)
            assert r.status_code == 403 and "reicht weiter als deine eigene" in r.json["error"], (m, d, r.get_json())
        assert grant(app, gid, k["wart_id"], "verwalten")["valid_until"] is None
        assert not [x for x in liste(gast, gid)["direkt"] if x["id"] == dauer][0]["aenderbar"]

        # Der dauerhafte Verwalter entzieht oder kürzt sich nicht, wenn danach nur der Gast bliebe – die Liste sagt es
        # vorab („entziehbar“), statt „Entziehen“ anzubieten. Der Gast dagegen kann sich selbst entziehen.
        eigen = [x for x in liste(w, gid)["direkt"] if x["id"] == dauer][0]
        assert eigen["eigen"] and eigen["aenderbar"] and not eigen["entziehbar"], eigen
        g_eigen = [x for x in liste(gast, gid)["direkt"] if x["eigen"]][0]
        assert g_eigen["aenderbar"] and g_eigen["entziehbar"], g_eigen
        for m, d in (("delete", None), ("put", {"bis": tag(30)}), ("put", {"recht": "lesen"})):
            r = getattr(w, m)(f"/api/material/freigaben/{dauer}", json=d, headers=H)
            assert r.status_code == 409 and "das macht nur die Material-Verwaltung" in r.json["error"], (m, d, r.get_json())
        assert grant(app, gid, k["wart_id"], "verwalten")["valid_until"] is None
        assert not [x for x in journal(app, gid) if x["action"] != "freigabe_erteilt"]
        # Mit einem zweiten dauerhaften geht es.
        w2, w2_id = neues_konto(app, "wart2@example.org", name="Wart Zwei")
        zweit = freigeben(adm, gid, w2_id, "verwalten")
        assert [x for x in liste(w, gid)["direkt"] if x["id"] == dauer][0]["entziehbar"]
        # Fremde Zeilen: entziehbar, soweit änderbar; die Verwaltung entzieht alles.
        assert all(x["entziehbar"] == x["aenderbar"] for x in liste(w, gid)["direkt"] if not x["eigen"])
        assert all(x["entziehbar"] for x in liste(adm, gid)["direkt"])
        assert w.delete(f"/api/material/freigaben/{dauer}", headers=H).status_code == 200
        assert grant(app, gid, k["wart_id"], "verwalten") is None

        # Zwei dauerhafte ändern sich gegenseitig – wer danach kürzer verwaltet, kommt an den anderen nicht mehr heran.
        dauer = freigeben(adm, gid, k["wart_id"], "verwalten")
        r = w2.put(f"/api/material/freigaben/{dauer}", json={"bis": tag(200)})
        assert r.status_code == 200, r.get_json()
        assert w.put(f"/api/material/freigaben/{zweit}", json={"bis": tag(100)}).status_code == 403
        assert w2.put(f"/api/material/freigaben/{dauer}", json={"bis": None}).status_code == 200
        assert w.put(f"/api/material/freigaben/{zweit}", json={"recht": "lesen"}).status_code == 200
        assert grant(app, gid, w2_id, "lesen") and not grant(app, gid, w2_id, "verwalten")
        # Die Verwaltung ist an die Grenzen nicht gebunden: Sie entzieht auch den letzten dauerhaften Verwalter.
        assert adm.delete(f"/api/material/freigaben/{dauer}", headers=H).status_code == 200
        # Gleichrangige Gäste (gleiches Ende) ändern sich gegenseitig.
        gast2, gast2_id = neues_konto(app, "gast2@example.org", name="Gast Zwei")
        g2 = freigeben(adm, gid, gast2_id, "verwalten", bis=tag(40))
        assert gast.put(f"/api/material/freigaben/{g2}", json={"bis": tag(20)}).status_code == 200
    print("Übernahme-Schutz bestanden.")


# Eigene Zeilen: verkürzen und entziehen gehen immer (1.6 Nr. 5).


def test_eigene_laenger_als_verwalten():
    """Eine eigene Freigabe, die länger läuft als das eigene Verwalten (hier eine Prüffreigabe von der Verwaltung), lässt
    sich verkürzen und entziehen – Nr. 4 („reicht weiter als deine eigene“) gilt nur für fremde Zeilen. Was danach
    bleibt, endet nach Nr. 3 nicht später als das eigene Verwalten."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm = k["adm"]
        gid, _ = gliederung(adm)
        gast, gast_id = neues_konto(app, "gast@example.org", name="Gast Test", mat_pruefer=True, urkundennummer="1012-0042")
        freigeben(adm, gid, gast_id, "verwalten", bis=tag(30))
        eigen = freigeben(adm, gid, gast_id, "pruefen", bis=tag(300))
        zeile = [x for x in liste(gast, gid)["direkt"] if x["id"] == eigen][0]
        assert zeile["eigen"] and zeile["aenderbar"], zeile
        r = gast.put(f"/api/material/freigaben/{eigen}", json={"bis": tag(200)})          # Nr. 3: länger als bis +30
        assert r.status_code == 403 and "eigene Verwalterfreigabe" in r.json["error"], r.get_json()
        r = gast.put(f"/api/material/freigaben/{eigen}", json={"bis": tag(20)})
        assert r.status_code == 200 and r.json["freigabe"]["bis"] == tag(20), r.get_json()
        assert gast.put(f"/api/material/freigaben/{eigen}", json={"bis": tag(25)}).status_code == 403   # nie verlängern
        freigeben(adm, gid, gast_id, "pruefen", bis=tag(300))
        eigen = grant(app, gid, gast_id, "pruefen")["id"]
        assert gast.delete(f"/api/material/freigaben/{eigen}", headers=H).status_code == 200
        assert grant(app, gid, gast_id, "pruefen") is None
        # Fremde Zeilen, die weiter reichen, bleiben gesperrt (Nr. 4).
        fremd = grant(app, gid, k["wart_id"], "verwalten")["id"]
        assert gast.delete(f"/api/material/freigaben/{fremd}", headers=H).status_code == 403
    print("Eigene Freigabe länger als das eigene Verwalten bestanden.")


# Notiz: nie geerbt, nie unter „Meine Freigaben“.


def test_notiz_geerbt_und_meine():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        lager = ordner_neu(w, gid, "Lager")
        helfer, helfer_id = neues_konto(app, "helfer@example.org", name="Helfer Test")
        assert erteilen(w, gid, user_id=helfer_id, grundrecht="lesen", notiz="Testnotiz oben").status_code == 201
        lw, lw_id = neues_konto(app, "lagerwart@example.org", name="Lagerwart Test")
        freigeben(adm, lager, lw_id, "verwalten")
        d = liste(lw, lager)
        oben = [x for x in d["geerbt"] if x["konto"]["id"] == helfer_id][0]
        assert "notiz" not in oben and not oben["aenderbar"] and oben["ordner"]["pfad"] == "OG Musterstadt", oben
        assert all("notiz" not in x for x in d["geerbt"])
        assert all("notiz" in x for x in d["direkt"]) and d["direkt"][0]["konto"]["id"] == lw_id
        # Auch wer oben verwaltet, sieht in der Liste des Unterordners keine Notiz geerbter Zeilen – dafür „aenderbar“.
        oben_w = [x for x in liste(w, lager)["geerbt"] if x["konto"]["id"] == helfer_id][0]
        assert "notiz" not in oben_w and oben_w["aenderbar"]
        assert [x for x in liste(w, gid)["direkt"] if x["konto"]["id"] == helfer_id][0]["notiz"] == "Testnotiz oben"
        # Unter „Meine Freigaben“ nie – dafür Pfad, Zustand und wer verlängern kann.
        r = helfer.get("/api/material/freigaben/meine")
        assert r.status_code == 200 and "Testnotiz" not in r.get_data(as_text=True), r.get_json()
        m = r.json["freigaben"]
        assert len(m) == 1 and set(m[0]) == {"id", "ordner", "recht", "bis", "gueltig", "wirkt", "wirkt_nicht", "grundrecht_dort",
                                             "laeuft_ab_in_tagen", "verwalter"}, m
        assert m[0]["ordner"]["pfad"] == "OG Musterstadt" and m[0]["verwalter"] == ["wart"] and m[0]["wirkt"]
        assert r.json["zugang"] and not r.json["alles"]
        # Die Verwaltung sieht sie in der Nutzerverwaltung.
        r = adm.get("/api/material/freigaben", query_string={"user_id": helfer_id})
        assert r.status_code == 200 and r.json["freigaben"][0]["notiz"] == "Testnotiz oben", r.get_json()
    print("Notiz geerbt und unter Meine Freigaben bestanden.")


def test_listen_und_verlaengern():
    from app.material.services.interval import plus_monate
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        lager = ordner_neu(w, gid, "Lager")
        fach = ordner_neu(w, lager, "Fach")
        konten = {}
        for n, felder in (("frisch", {"urkundennummer": "1012-0101"}), ("alt", {"urkundennummer": "1012-0102"}),
                          ("uralt", {"urkundennummer": "1012-0103"}), ("ohne", {}), ("lang", {"urkundennummer": "1012-0104"}),
                          ("weg", {"urkundennummer": "1012-0105"})):
            konten[n] = neues_konto(app, f"{n}@example.org", name=f"Prüfer {n}", mat_pruefer=True, **felder)[1]
        freigeben(adm, gid, k["pruefer_id"], "pruefen", bis=tag(10))           # gilt, läuft bald ab
        freigeben(adm, lager, konten["alt"], "pruefen", bis=tag(-30))           # seit 30 Tagen abgelaufen
        freigeben(adm, lager, konten["uralt"], "pruefen", bis=tag(-100))        # zu lange her – bleibt außen vor
        freigeben(adm, fach, konten["ohne"], "pruefen", bis=tag(5))             # Urkundennummer fehlt
        lang = plus_monate(_heute(), 24)
        freigeben(adm, fach, konten["lang"], "pruefen", bis=lang)                # läuft schon so lange wie möglich
        freigeben(adm, fach, konten["weg"], "pruefen", bis=tag(15))             # Konto deaktiviert
        freigeben(adm, lager, konten["frisch"], "lesen")
        assert adm.put(f"/api/admin/users/{konten['weg']}", json={"active": False}).status_code == 200

        d = liste(w, lager)
        assert set(d) == {"ordner", "anker_wahl", "anker_vorgabe", "direkt", "geerbt", "unten", "verlauf", "laeuft_ab",
                          "grenzen", "alles", "kette"}, set(d)
        assert d["ordner"] == {"id": lager, "name": "Lager", "pfad": "OG Musterstadt / Lager", "gliederung": False}
        assert [a["id"] for a in d["anker_wahl"]] == [lager, gid] and d["anker_vorgabe"] == gid
        assert all(a["ende"] is None for a in d["anker_wahl"])
        assert {x["ordner"]["id"] for x in d["direkt"]} == {lager} and {x["ordner"]["id"] for x in d["geerbt"]} == {gid}
        assert {x["ordner"]["id"] for x in d["unten"]} == {fach} and len(d["unten"]) == 3
        for x in d["direkt"] + d["geerbt"] + d["unten"]:
            assert set(x) - {"notiz"} == EINTRAG and set(x["konto"]) == KONTO, x
        zeile = {x["konto"]["id"]: x for x in d["direkt"] + d["unten"]}
        assert not zeile[konten["alt"]]["gueltig"] and not zeile[konten["alt"]]["wirkt"]
        assert zeile[konten["ohne"]]["gueltig"] and not zeile[konten["ohne"]]["wirkt"]
        assert not zeile[konten["ohne"]]["konto"]["qualifiziert"] and zeile[konten["ohne"]]["konto"]["haekchen"]
        assert not zeile[konten["weg"]]["konto"]["aktiv"] and not zeile[konten["weg"]]["wirkt"]
        assert zeile[konten["ohne"]]["laeuft_ab_in_tagen"] == 5 and zeile[konten["lang"]]["laeuft_ab_in_tagen"] is None
        assert d["laeuft_ab"] == 2                                       # ohne (5 Tage) und weg (15 Tage) im Zweig
        assert liste(w, gid)["laeuft_ab"] == 3                           # dazu der Prüfer an der Gliederung
        assert d["grenzen"]["vorgabe_bis"] == min(f"{_heute().year + 1}-12-31", d["grenzen"]["pruefen_max"])
        # Wer nur das Lager verwaltet, wählt nur das Lager als Anker – Vorgabe ist dann der Ordner selbst.
        lw, lw_id = neues_konto(app, "lagerwart@example.org", name="Lagerwart Test")
        freigeben(adm, lager, lw_id, "verwalten", bis=tag(400))
        dl = liste(lw, lager)
        assert [(a["id"], a["ende"]) for a in dl["anker_wahl"]] == [(lager, tag(400))] and dl["anker_vorgabe"] == lager
        assert not [x for x in dl["geerbt"] if x["aenderbar"]]

        # Verlängern: alle Prüffreigaben im Zweig der Gliederung – gültige und seit höchstens 90 Tagen abgelaufene.
        bis = d["grenzen"]["vorgabe_bis"]

        def eintraege():
            return {e["id"]: e for f in (gid, lager, fach) for e in journal(app, f)}
        vorher = set(eintraege())
        r = w.post(f"{FR.format(gid)}/verlaengern", json={"bis": bis})
        assert r.status_code == 200, r.get_json()
        assert r.json["verlaengert"] == 2, r.get_json()
        assert grant(app, gid, k["pruefer_id"], "pruefen")["valid_until"] == bis
        assert grant(app, lager, konten["alt"], "pruefen")["valid_until"] == bis
        assert grant(app, lager, konten["uralt"], "pruefen")["valid_until"] == tag(-100)
        gruende = {u["konto"]: u["grund"] for u in r.json["uebersprungen"]}
        assert gruende == {"Prüfer ohne": "Qualifikation fehlt", "Prüfer lang": f"läuft schon bis {lang.strftime('%d.%m.%Y')}",
                           "Prüfer weg": "Konto deaktiviert"}, gruende
        assert all(u["ordner"] == "OG Musterstadt / Lager / Fach" for u in r.json["uebersprungen"])
        neu = [e for i, e in eintraege().items() if i not in vorher]
        assert len(neu) == 2 and {e["action"] for e in neu} == {"freigabe_geaendert"}
        assert all(e["nachher"]["bis"] == bis and e["nachher"]["grund"] == "alle verlängert" for e in neu)
        # Eingaben: ohne Datum, über 24 Monate.
        assert w.post(f"{FR.format(gid)}/verlaengern", json={}).status_code == 400
        assert w.post(f"{FR.format(gid)}/verlaengern", json={"bis": tag(800)}).status_code == 400
        # Der befristete Lagerwart: nicht über sein eigenes Ende; was weiter reicht als er, überspringt er.
        assert lw.post(f"{FR.format(lager)}/verlaengern", json={"bis": tag(401)}).status_code == 403
        freigeben(adm, lager, konten["alt"], "pruefen", bis=tag(500))
        freigeben(adm, lager, konten["frisch"], "pruefen", bis=tag(20))
        r = lw.post(f"{FR.format(lager)}/verlaengern", json={"bis": tag(390)})
        assert r.status_code == 200 and r.json["verlaengert"] == 1, r.get_json()      # nur „frisch“
        assert grant(app, lager, konten["frisch"], "pruefen")["valid_until"] == tag(390)
        gruende = {u["konto"]: u["grund"] for u in r.json["uebersprungen"]}
        assert gruende["Prüfer lang"] == gruende["Prüfer alt"] == "reicht weiter als deine eigene Freigabe", gruende

        # Ein Konto ohne Namen (etwa aus der Migration, die Freigaben unabhängig vom Namen vergibt): Die Liste nennt es
        # „(Konto ohne Namen)“ – nie mit E-Mail – und die Zeile wirkt nicht.
        ohne_name = adm.post("/api/admin/users", json={"email": "ohne-name@example.org", "password": "passwort1",
                                                       "rechte": {"material": 0}}).json["user"]["id"]
        freigeben(adm, fach, ohne_name, "lesen")
        x = [x for x in liste(w, lager)["unten"] if x["konto"]["id"] == ohne_name][0]
        assert x["konto"]["name"] == "(Konto ohne Namen)" and not x["wirkt"] and x["wirkt_nicht"] == "Konto ohne Namen", x
        assert "ohne-name@example.org" not in w.get(FR.format(lager)).get_data(as_text=True)
    print("Listen und Verlängern bestanden.")


# Prüffreigaben dauerhaft mit Grundrecht, befristet nur für externe (Nachbesserung vom 18.10.2026).


def test_dauerhaft_pruefen():
    """1.6 Nr. 8 neu: Eine Prüffreigabe darf dauerhaft sein, wo die Person am Anker oder darüber ein Grundrecht hat –
    auch eins aus derselben Anfrage (Vorlagen) oder geerbt von oben; ohne (externer Prüfer) 400 mit Klartext. Mit Ende
    höchstens 24 Monate, dauerhaft nur, wer selbst dauerhaft verwaltet (Nr. 3). Zur Laufzeit wirkt eine dauerhafte nur
    mit gültigem Grundrecht am Anker oder darüber: entzogen oder abgelaufen – kein Prüfrecht, keine Prüfsicht (auch
    nicht in einem Unterordner mit eigenem Grundrecht), „wirkt nicht“ in der Liste; wieder erteilt – wirkt wieder.
    „Alle verlängern“ übergeht dauerhafte; Entziehen und Kürzen eines Grundrechts sagen vorher, welche dauerhafte daran
    hängt (traegt_pruefen), und das Entziehen zählt die offenen Prüfungen mit."""
    from app.material.services import rechte
    from app.material.services.interval import plus_monate
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        ids = katalog_grund(adm)
        pruef_formulare(k["katalog"], ids)
        gid, _ = gliederung(adm)
        lager = ordner_neu(w, gid, "Lager")
        fach = ordner_neu(w, lager, "Fach")
        artikel = neuer_artikel(w, ids["hms"], fach)["id"]

        def konto(name, nummer):
            return neues_konto(app, f"{name}@example.org", name=f"Prüfer {name}", mat_pruefer=True,
                               urkundennummer=nummer)

        def sicht(uid):
            with app.app_context():
                from app import db
                return rechte.sicht(db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True))

        def zeile_von(fid, uid, recht="pruefen", art="direkt"):
            return [x for x in liste(w, fid)[art] if x["konto"]["id"] == uid and x["recht"] == recht][0]

        # Vorlage „Prüfer“ (lesen und prüfen) und „Materialwart und Prüfer“: dauerhaft in einem Schritt – das
        # Grundrecht aus derselben Anfrage zählt.
        eins, eins_id = konto("eins", "1012-5001")
        r = erteilen(w, gid, user_id=eins_id, grundrecht="lesen", pruefen=True, pruefen_bis=None)
        assert r.status_code == 201 and [(f["recht"], f["bis"], f["wirkt"]) for f in r.json["freigaben"]] == [
            ("lesen", None, True), ("pruefen", None, True)], r.get_json()
        assert sicht(eins_id).darf("pruefen", fach) and sicht(eins_id).ende("pruefen", fach) is None
        assert journal(app, gid)[-1]["nachher"]["bis"] is None
        zwei, zwei_id = konto("zwei", "1012-5002")
        r = erteilen(w, lager, user_id=zwei_id, grundrecht="verwalten", pruefen=True)
        assert r.status_code == 201 and grant(app, lager, zwei_id, "pruefen")["valid_until"] is None, r.get_json()
        # „Einzeln“: nur die Prüffreigabe, das Grundrecht geerbt von oben (lesen an der Gliederung, prüfen am Lager).
        drei, drei_id = konto("drei", "1012-5003")
        assert erteilen(w, gid, user_id=drei_id, grundrecht="lesen").status_code == 201
        r = erteilen(w, lager, user_id=drei_id, pruefen=True)
        assert r.status_code == 201 and r.json["freigaben"][0]["grundrecht_dort"], r.get_json()
        assert sicht(drei_id).darf("pruefen", fach)

        # Ohne Grundrecht am Anker oder darüber – der externe Prüfer – 400, nichts geschrieben; auch ein Grundrecht nur
        # weiter unten zählt nicht.
        ext, ext_id = konto("extern", "1012-8001")
        vorher = len(journal(app, lager))
        for d in ({"pruefen": True}, {"pruefen": True, "pruefen_bis": ""}, {"pruefen_bis": ""}):
            r = erteilen(w, lager, user_id=ext_id, **d)
            assert r.status_code == 400 and "nur zusammen mit lesen oder verwalten" in r.json["error"], (d, r.get_json())
            assert "externe Prüfer" in r.json["error"] and "24 Monate" in r.json["error"]
        assert grant(app, lager, ext_id, "pruefen") is None and len(journal(app, lager)) == vorher
        assert erteilen(w, fach, user_id=ext_id, grundrecht="lesen").status_code == 201
        assert erteilen(w, lager, user_id=ext_id, pruefen=True).status_code == 400
        assert erteilen(w, lager, user_id=ext_id, pruefen=True, pruefen_bis=tag(60)).status_code == 201
        # „pruefen“: false heißt keine Prüffreigabe, auch mit Datum; Unsinn 400.
        assert erteilen(w, lager, user_id=eins_id, pruefen=False, pruefen_bis=tag(5)).status_code == 400   # nichts
        assert erteilen(w, lager, user_id=eins_id, pruefen="vielleicht").status_code == 400
        assert grant(app, lager, eins_id, "pruefen") is None
        # Befristet höchstens 24 Monate – auch mit Grundrecht.
        grenze = plus_monate(_heute(), 24)
        r = erteilen(w, gid, user_id=eins_id, pruefen=True, pruefen_bis=(grenze + timedelta(days=1)).isoformat())
        assert r.status_code == 400 and "24 Monate" in r.json["error"], r.get_json()
        assert grant(app, gid, eins_id, "pruefen")["valid_until"] is None

        # Ein befristeter Verwalter vergibt kein dauerhaftes Grundrecht (Nr. 3) – eine dauerhafte Prüffreigabe aber
        # schon, wo die Person dort oder darüber ein Grundrecht hat („Prüfen folgt dem Grundrecht“, Nutzer 03.11.2026);
        # sie wirkt, solange das Grundrecht gilt – hier das von oben bis Tag 200, länger als er selbst verwaltet.
        gast, gast_id = neues_konto(app, "gast@example.org", name="Gast Test")
        freigeben(adm, gid, gast_id, "verwalten", bis=tag(80))
        vier, vier_id = konto("vier", "1012-5004")
        freigeben(adm, gid, vier_id, "lesen", bis=tag(200))
        assert erteilen(gast, lager, user_id=vier_id, pruefen=True, pruefen_bis=tag(60)).status_code == 201
        # Ändern: befristet → dauerhaft mit Grundrecht (Dauer dann so lang wie das Grundrecht), zurück auf ein Datum.
        pv = grant(app, lager, vier_id, "pruefen")["id"]
        r = gast.put(f"/api/material/freigaben/{pv}", json={"bis": None})
        assert r.status_code == 200 and r.json["freigabe"]["bis"] is None, r.get_json()
        assert sicht(vier_id).ende("pruefen", fach) == tag(200)              # endet mit dem Grundrecht
        # Danach trägt sie ein Grundrecht bis Tag 200 – länger als er verwaltet: für ihn nicht mehr änderbar (Nr. 4,
        # „Nur innerhalb seiner Zeit“, Nutzer 03.11.2026); der dauerhafte Verwalter ändert sie weiter.
        assert not r.json["freigabe"]["aenderbar"]
        for m, d in (("put", {"bis": tag(60)}), ("put", {"bis": tag(81)}), ("delete", None)):
            r = getattr(gast, m)(f"/api/material/freigaben/{pv}", json=d, headers=H)
            assert r.status_code == 403 and "reicht weiter als deine eigene" in r.json["error"], (m, d, r.get_json())
        assert w.put(f"/api/material/freigaben/{pv}", json={"bis": tag(60)}).status_code == 200
        r = erteilen(gast, lager, user_id=vier_id, pruefen=True)
        assert r.status_code == 201 and grant(app, lager, vier_id, "pruefen")["valid_until"] is None, r.get_json()
        # Ohne Grundrecht dort oder darüber (der externe Prüfer) auch vom befristeten Verwalter nicht – 400 wie für alle.
        ext2, ext2_id = konto("extern2", "1012-8002")
        r = erteilen(gast, lager, user_id=ext2_id, pruefen=True)
        assert r.status_code == 400 and "nur zusammen mit lesen oder verwalten" in r.json["error"], r.get_json()
        assert grant(app, lager, ext2_id, "pruefen") is None
        r = w.put(f"/api/material/freigaben/{pv}", json={"bis": None})
        assert r.status_code == 200 and r.json["freigabe"]["bis"] is None and r.json["freigabe"]["wirkt"], r.get_json()
        assert sicht(vier_id).ende("pruefen", fach) == tag(200)              # endet mit dem Grundrecht
        assert w.put(f"/api/material/freigaben/{pv}", json={"bis": tag(100)}).status_code == 200
        assert w.put(f"/api/material/freigaben/{pv}", json={"bis": None}).status_code == 200
        pe = grant(app, lager, ext_id, "pruefen")["id"]
        r = w.put(f"/api/material/freigaben/{pe}", json={"bis": None})
        assert r.status_code == 400 and "nur zusammen mit lesen oder verwalten" in r.json["error"], r.get_json()
        # Aus einem Grundrecht wird eine Prüffreigabe nur mit ausdrücklichem „bis“; dauerhaft nur, wenn danach noch ein
        # Grundrecht bleibt.
        fuenf, fuenf_id = konto("fuenf", "1012-5005")
        assert erteilen(w, fach, user_id=fuenf_id, grundrecht="lesen").status_code == 201
        g5 = grant(app, fach, fuenf_id, "lesen")["id"]
        r = w.put(f"/api/material/freigaben/{g5}", json={"recht": "pruefen"})
        assert r.status_code == 400 and "„bis“" in r.json["error"], r.get_json()
        r = w.put(f"/api/material/freigaben/{g5}", json={"recht": "pruefen", "bis": None})
        assert r.status_code == 400 and "nur zusammen mit" in r.json["error"], r.get_json()
        assert grant(app, fach, fuenf_id, "lesen")["id"] == g5
        assert w.put(f"/api/material/freigaben/{g5}", json={"recht": "pruefen", "bis": tag(30)}).status_code == 200

        # Die Plattform-Verwaltung hat das Grundrecht überall – auch ohne Zeile dauerhaft.
        a_id = adm_id(adm)
        assert adm.put(f"/api/admin/users/{a_id}", json={"mat_pruefer": True, "urkundennummer": "1012-0099"}).status_code == 200
        r = erteilen(adm, lager, user_id=a_id, pruefen=True)
        assert r.status_code == 201 and r.json["freigaben"][0]["wirkt"], r.get_json()
        assert sicht(a_id).darf("pruefen", fach)

        # Zur Laufzeit: Wer das Grundrecht verliert, prüft nicht mehr – keine Prüfsicht, „wirkt nicht“; wieder erteilt,
        # wirkt es wieder. Entziehen und Kürzen sagen vorher, was daran hängt.
        g3 = grant(app, gid, drei_id, "lesen")["id"]
        oben = zeile_von(gid, drei_id, "lesen")
        assert oben["traegt_pruefen"] == 1 and zeile_von(lager, drei_id)["grundrecht_dort"], oben
        assert zeile_von(gid, eins_id, "lesen")["traegt_pruefen"] == 1             # trägt ihre Prüffreigabe an der Gliederung
        assert zeile_von(gid, k["pruefer_id"], "lesen")["traegt_pruefen"] == 0     # dessen Prüffreigabe ist befristet
        assert drei.get(f"/api/material/ordner/{fach}").status_code == 200
        r = w.delete(f"/api/material/freigaben/{g3}", headers=H)
        assert r.status_code == 200 and r.json["offene_entwuerfe"] == 0, r.get_json()
        assert not sicht(drei_id).darf("pruefen", lager) and not sicht(drei_id).menge("pruefen")
        assert drei.get(f"/api/material/ordner/{fach}").status_code == 404
        z = zeile_von(lager, drei_id)
        assert (z["bis"], z["gueltig"], z["wirkt"], z["grundrecht_dort"]) == (None, True, False, False), z
        m = drei.get("/api/material/freigaben/meine").json["freigaben"]
        assert [(x["recht"], x["wirkt"], x["grundrecht_dort"], x["laeuft_ab_in_tagen"]) for x in m] == [
            ("pruefen", False, False, None)], m
        assert erteilen(w, gid, user_id=drei_id, grundrecht="lesen").status_code == 201
        assert sicht(drei_id).darf("pruefen", fach) and zeile_von(lager, drei_id)["wirkt"]
        # Abgelaufen wie entzogen; zwei Grundrechte tragen gemeinsam – keins allein.
        sql(app, "UPDATE mat_folder_grant SET valid_until = ? WHERE folder_id = ? AND user_id = ? AND permission = 'lesen'",
            (tag(-1), gid, drei_id))
        assert not sicht(drei_id).darf("pruefen", fach) and not zeile_von(lager, drei_id)["wirkt"]
        sql(app, "UPDATE mat_folder_grant SET valid_until = NULL WHERE folder_id = ? AND user_id = ? AND permission = 'lesen'",
            (gid, drei_id))
        assert erteilen(w, lager, user_id=drei_id, grundrecht="lesen").status_code == 201
        assert zeile_von(gid, drei_id, "lesen")["traegt_pruefen"] == 0 == zeile_von(lager, drei_id, "lesen")["traegt_pruefen"]
        # Ein Grundrecht nur weiter unten trägt eine dauerhafte Prüffreigabe auch zur Laufzeit nicht – wie Schreibregel
        # und Liste: Oben entzogen, unten behalten, prüft die Person auch im Unterordner nicht mehr.
        sechs, sechs_id = konto("sechs", "1012-5006")
        assert erteilen(w, gid, user_id=sechs_id, grundrecht="lesen", pruefen=True).status_code == 201
        assert erteilen(w, fach, user_id=sechs_id, grundrecht="lesen").status_code == 201
        assert zeile_von(gid, sechs_id, "lesen")["traegt_pruefen"] == 1
        assert zeile_von(fach, sechs_id, "lesen")["traegt_pruefen"] == 0                # das untere trägt sie nicht
        r = w.delete(f"/api/material/freigaben/{grant(app, gid, sechs_id, 'lesen')['id']}", headers=H)
        assert r.status_code == 200 and r.json["offene_entwuerfe"] == 0, r.get_json()
        assert not sicht(sechs_id).darf("pruefen", fach) and not sicht(sechs_id).menge("pruefen")
        assert sicht(sechs_id).darf("lesen", fach) and sechs.get(f"/api/material/ordner/{fach}").status_code == 200
        z = zeile_von(gid, sechs_id)
        assert (z["bis"], z["wirkt"], z["grundrecht_dort"]) == (None, False, False), z
        assert [(x["recht"], x["wirkt"]) for x in sechs.get("/api/material/freigaben/meine").json["freigaben"]] == [
            ("pruefen", False), ("lesen", True)]
        r = starten(sechs, artikel)
        assert r.status_code == 403 and r.json["error"] == rechte.KEINE_PRUEFFREIGABE, r.get_json()
        assert erteilen(w, gid, user_id=sechs_id, grundrecht="lesen").status_code == 201        # wieder erteilt
        assert sicht(sechs_id).darf("pruefen", fach) and sicht(sechs_id).ende("pruefen", fach) is None

        # „Alle Prüffreigaben verlängern“ übergeht dauerhafte – nicht einmal unter „übersprungen“; ablaufen tun sie nie.
        dauerhaft = {x["id"] for x in zeilen(app, "SELECT id FROM mat_folder_grant WHERE permission = 'pruefen' "
                                                  "AND valid_until IS NULL")}
        r = w.post(f"{FR.format(gid)}/verlaengern", json={"bis": liste(w, gid)["grenzen"]["vorgabe_bis"]})
        assert r.status_code == 200 and r.json["verlaengert"] >= 1, r.get_json()
        namen = {u["konto"] for u in r.json["uebersprungen"]}
        assert not namen & {"Prüfer eins", "Prüfer zwei", "Prüfer drei", "Prüfer vier"}, namen
        assert {x["id"] for x in zeilen(app, "SELECT id FROM mat_folder_grant WHERE permission = 'pruefen' "
                                             "AND valid_until IS NULL")} == dauerhaft
        assert all(x["laeuft_ab_in_tagen"] is None for x in liste(w, gid)["unten"] + liste(w, gid)["direkt"]
                   if x["bis"] is None)
        assert w.post(f"{FR.format(gid)}/verlaengern", json={"bis": None}).status_code == 400

        # Entzieht man das Grundrecht, an dem eine dauerhafte Prüffreigabe hängt, zählen offene Prüfungen mit.
        pz = grant(app, gid, k["pruefer_id"], "pruefen")["id"]
        assert w.put(f"/api/material/freigaben/{pz}", json={"bis": None}).status_code == 200
        assert starten(k["pruefer"], artikel).status_code == 201
        r = w.delete(f"/api/material/freigaben/{grant(app, gid, k['pruefer_id'], 'lesen')['id']}", headers=H)
        assert r.status_code == 200 and r.json["offene_entwuerfe"] == 1, r.get_json()
    print("Prüffreigaben dauerhaft mit Grundrecht bestanden.")


def test_entziehen_offene_entwuerfe():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        ids = katalog_grund(adm)
        pruef_formulare(k["katalog"], ids)
        gid, _ = gliederung(adm)
        lager = ordner_neu(w, gid, "Lager")
        a = neuer_artikel(w, ids["hms"], lager)["id"]
        assert starten(k["pruefer"], a).status_code == 201
        lesen = grant(app, gid, k["pruefer_id"], "lesen")["id"]
        pruefen = grant(app, gid, k["pruefer_id"], "pruefen")["id"]
        r = w.delete(f"/api/material/freigaben/{lesen}", headers=H)
        assert r.status_code == 200 and r.json["offene_entwuerfe"] == 0, r.get_json()   # prüfen darf er noch
        r = w.delete(f"/api/material/freigaben/{pruefen}", headers=H)
        assert r.status_code == 200 and r.json["offene_entwuerfe"] == 1, r.get_json()
        # Der Entwurf bleibt – der Materialwart gibt ihn frei.
        assert zeilen(app, "SELECT 1 FROM mat_inspection WHERE item_id = ? AND completed_at IS NULL", (a,))
    print("Entziehen mit offenen Entwürfen bestanden.")


# Ordner löschen schreibt „freigabe_entfernt“ (Paket A1; bis Dezember 2026 mit @braucht – A1 ist längst da).


def test_ordner_loeschen_journal():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        fach = ordner_neu(w, gid, "Fach")
        helfer, helfer_id = neues_konto(app, "helfer@example.org", name="Helfer Test")
        f = erteilen(w, fach, user_id=helfer_id, grundrecht="lesen", notiz="Testnotiz").json["freigaben"][0]
        assert w.delete(f"/api/material/ordner/{fach}", headers=H).status_code == 200
        assert not zeilen(app, "SELECT 1 FROM mat_folder_grant WHERE id = ?", (f["id"],))
        e = journal(app, fach)
        assert [x["action"] for x in e] == ["freigabe_erteilt", "freigabe_entfernt"], e
        spur = e[-1]["vorher"] or e[-1]["nachher"]
        assert spur["freigabe"] == f["id"] and spur["konto"] == {"ref": ref(app, helfer_id)} and spur["recht"] == "lesen"
        assert "Testnotiz" not in (e[-1]["before_json"] or "") + (e[-1]["after_json"] or "")
    print("Ordner löschen schreibt freigabe_entfernt bestanden.")


# Herkunft: test_material_stufen.py (Modulstufe).


def test_ruhende_freigabe_nicht_hochstufen():
    """Eine Freigabe, die ruht, weil das Konto keine Stufe hat (1.6 Nr. 12): Hochstufen (lesen → verwalten), ein
    späteres Ende oder aus lesen ein dauerhaftes Grundrecht machen geht per PUT so wenig wie beim Erteilen – 409 mit
    demselben Klartext, nichts geschrieben, auch nicht durch die Material-Verwaltung. Kürzen, Herabsetzen, die Notiz und
    Entziehen gehen weiter. Mit Stufe Mitglied geht das Hochstufen wieder."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w, mv = k["adm"], k["wart"], k["katalog"]
        gid, _ = gliederung(adm)
        _, uid = neues_konto(app, "ruhend@example.org", name="Ruhend Test")
        _, uid2 = neues_konto(app, "ruhend2@example.org", name="Ruhend Zwei")
        bis = (_heute() + timedelta(days=30)).isoformat()
        lesen = freigeben(adm, gid, uid, "lesen", bis=bis)
        verwalten = freigeben(adm, gid, uid2, "verwalten")
        for x in (uid, uid2):
            assert adm.put(f"/api/admin/users/{x}", json={"rechte": {"material": 0}}).status_code == 200

        def zeile(gid_):
            return zeilen(app, "SELECT permission, valid_until, note FROM mat_folder_grant WHERE id = ?", (gid_,))[0]
        vorher = zeile(lesen)
        spaeter = (_heute() + timedelta(days=60)).isoformat()
        for c in (w, mv, adm):
            for d in ({"recht": "verwalten"}, {"bis": spaeter}, {"bis": None}, {"recht": "verwalten", "bis": bis}):
                r = c.put(f"/api/material/freigaben/{lesen}", headers=H, json=d)
                assert r.status_code == 409 and "keinen Zugang zur Materialablage" in r.json["error"], (d, r.get_json())
        assert zeile(lesen) == vorher
        # Kürzen und die Notiz gehen, ebenso Herabsetzen und Kürzen der dauerhaften Verwalterzeile – und Entziehen.
        kuerzer = (_heute() + timedelta(days=10)).isoformat()
        r = w.put(f"/api/material/freigaben/{lesen}", headers=H, json={"bis": kuerzer, "notiz": "ruht"})
        assert r.status_code == 200, r.get_json()
        assert zeile(lesen) == {"permission": "lesen", "valid_until": kuerzer, "note": "ruht"}
        r = w.put(f"/api/material/freigaben/{verwalten}", headers=H, json={"recht": "lesen", "bis": bis})
        assert r.status_code == 200, r.get_json()
        assert zeile(verwalten)["permission"] == "lesen" and zeile(verwalten)["valid_until"] == bis
        assert w.delete(f"/api/material/freigaben/{verwalten}", headers=H).status_code == 200
        # Mit Stufe Mitglied ist es eine gewöhnliche Zeile.
        assert adm.put(f"/api/admin/users/{uid}", json={"rechte": {"material": 1}}).status_code == 200
        r = w.put(f"/api/material/freigaben/{lesen}", headers=H, json={"recht": "verwalten"})
        assert r.status_code == 200 and zeile(lesen)["permission"] == "verwalten", r.get_json()
    print("Ruhende Freigabe nicht hochstufen bestanden.")


# Herkunft: test_material_stufen.py (Modulstufe).


def test_verwalter_ohne_stufe():
    """verwalter_von zählt nur Konten mit Stufe Mitglied und Namen – nicht die Material-Verwaltung, nicht ein Verwalter
    ohne Stufe oder ohne Namen. Regel 1.6 Nr. 7 rechnet damit: Der einzige wirksame Verwalter entzieht sich nicht. Ein
    Rückruf an einem Artikel, dessen einziger Verwalter keine Stufe hat, geht an die Material-Verwaltung."""
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            adm, w = k["adm"], k["wart"]
            ids = katalog_grund(adm)
            gid, _ = gliederung(adm)
            neuer_artikel(w, ids["hms"], gid, serial_no="VW-0001")
            _, ohne_stufe = neues_konto(app, "vw0@example.org", name="Verwalter ohne Stufe", stufe=0)
            _, ohne_name = neues_konto(app, "vwn@example.org", name="Verwalter ohne Namen")
            freigeben(adm, gid, ohne_stufe, "verwalten")
            freigeben(adm, gid, ohne_name, "verwalten")
            freigeben(adm, gid, k["katalog_id"], "verwalten")
            sql(app, "UPDATE users SET name = '' WHERE id = ?", (ohne_name,))
            with app.app_context():
                from app.material.services import rechte
                assert [v["id"] for v in rechte.verwalter_von(gid)] == [k["wart_id"]]
            # Nr. 7: Der Materialwart ist der einzige wirksame Verwalter – entziehen kann er sich nicht.
            eigene = zeilen(app, "SELECT id FROM mat_folder_grant WHERE user_id = ? AND folder_id = ? AND "
                                 "permission = 'verwalten'", (k["wart_id"], gid))[0]["id"]
            r = w.delete(f"/api/material/freigaben/{eigene}", headers=H)
            assert r.status_code == 409 and "Material-Verwaltung" in r.json["error"], r.get_json()
            # Hat der Materialwart keine Stufe mehr, verwaltet niemand wirksam: Der Rückruf geht an die Material-Verwaltung.
            assert adm.put(f"/api/admin/users/{k['wart_id']}", json={"rechte": {"material": 0}}).status_code == 200
            del post[:]
            r = adm.post(RR.format(ids["hms"]), json={"title": "Testrückruf"})
            assert r.status_code == 201, r.get_json()
            assert sorted(an for an, _, _ in post) == ["katalog@example.org"], post
            # „Verlängern kann …“ nennt dann die Material-Verwaltung (freigaben.js) – die Liste der Verwalter ist leer.
            m = k["fuehrung"].get("/api/material/freigaben/meine").json["freigaben"]
            assert m and all(f["verwalter"] == [] for f in m), m
    finally:
        post_zurueck(alt)
    print("Verwalter ohne Stufe bestanden.")


# --- 3. „Rechte ändern“ je Person (02.11.2026) und die Rollen aus freigaben.js ---------------------------------------------


# Herkunft: test_material_freigaben.py – PUT /ordner/<fid>/freigaben/person/<uid>.


def grant_von(app, gid):
    return zeilen(app, "SELECT * FROM mat_folder_grant WHERE id = ?", (gid,))[0]


def person(c, fid, uid, **d):
    return c.put(PERSON.format(fid, uid), json=d)


def test_person_setzen():
    """Grundrecht und Prüffreigabe einer Person in einem Aufruf anlegen, ändern, einzeln und beide entziehen: Die
    Kennungen bleiben beim Ändern, unveränderte Rechte kommen nicht ins Journal, die Notiz nie (nur
    „notiz_geaendert“); Journal je Zeile wie bisher – auch im Verlauf."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        _, hid = neues_konto(app, "helfer@example.org", name="Helfer Test", mat_pruefer=True, urkundennummer="1012-0101")
        vorher = len(journal(app, gid))

        # Neu: verwalten dauerhaft und prüfen dauerhaft – das Grundrecht aus derselben Anfrage trägt die Prüffreigabe.
        r = person(w, gid, hid, grundrecht={"recht": "verwalten", "bis": None}, pruefen={"bis": None},
                   notiz="Testnotiz Person")
        assert r.status_code == 200, r.get_json()
        assert set(r.json) == {"freigaben", "liste", "offene_entwuerfe", "mail"} and r.json["offene_entwuerfe"] == 0
        assert [(f["recht"], f["bis"], f["notiz"]) for f in r.json["freigaben"]] == [
            ("verwalten", None, "Testnotiz Person"), ("pruefen", None, "Testnotiz Person")], r.get_json()
        assert hid in {f["konto"]["id"] for f in r.json["liste"]["direkt"]}
        g_id, p_id = grant(app, gid, hid, "verwalten")["id"], grant(app, gid, hid, "pruefen")["id"]
        e = journal(app, gid)[vorher:]
        assert [(x["action"], x["nachher"]["recht"], x["nachher"]["notiz_geaendert"]) for x in e] == [
            ("freigabe_erteilt", "verwalten", True), ("freigabe_erteilt", "pruefen", True)], e

        # Ändern: herabsetzen und befristen – dieselben Kennungen, je Zeile ein Eintrag.
        r = person(w, gid, hid, grundrecht={"recht": "lesen", "bis": tag(100)}, pruefen={"bis": tag(50)},
                   notiz="Testnotiz Person")
        assert r.status_code == 200, r.get_json()
        assert grant(app, gid, hid, "lesen")["id"] == g_id and grant(app, gid, hid, "pruefen")["id"] == p_id
        assert (grant(app, gid, hid, "lesen")["valid_until"], grant(app, gid, hid, "pruefen")["valid_until"]) == (
            tag(100), tag(50))
        e = journal(app, gid)[vorher + 2:]
        assert [(x["action"], x["vorher"]["recht"], x["nachher"]["recht"], x["nachher"]["bis"]) for x in e] == [
            ("freigabe_geaendert", "verwalten", "lesen", tag(100)), ("freigabe_geaendert", "pruefen", "pruefen", tag(50))]
        assert not any(x["nachher"].get("notiz_geaendert") for x in e)
        # Dasselbe noch einmal: nichts geschrieben; „recht“ und „bis“ fehlen – bleiben.
        n = len(journal(app, gid))
        assert person(w, gid, hid, grundrecht={"recht": "lesen", "bis": tag(100)}, pruefen={"bis": tag(50)},
                      notiz="Testnotiz Person").status_code == 200
        assert person(w, gid, hid, grundrecht={}, pruefen={}).status_code == 200
        assert len(journal(app, gid)) == n
        # Nur die Notiz: gilt für beide Rechte – ins Journal nur „notiz_geaendert“.
        r = person(w, gid, hid, notiz="Testnotiz zwei")
        assert r.status_code == 200 and {f["notiz"] for f in r.json["freigaben"]} == {"Testnotiz zwei"}, r.get_json()
        assert grant(app, gid, hid, "lesen")["note"] == grant(app, gid, hid, "pruefen")["note"] == "Testnotiz zwei"
        assert [x["nachher"].get("notiz_geaendert") for x in journal(app, gid)[n:]] == [True, True]
        # Mit einem Recht mitgeschickt: die Notiz gilt nur für das mitgeschickte.
        assert person(w, gid, hid, pruefen={}, notiz="Testnotiz drei").status_code == 200
        assert (grant(app, gid, hid, "lesen")["note"], grant(app, gid, hid, "pruefen")["note"]) == (
            "Testnotiz zwei", "Testnotiz drei")

        # Einzeln entziehen, dann das andere; ein nicht vorhandenes zu entziehen ist nichts zu tun.
        r = person(w, gid, hid, pruefen=None)
        assert r.status_code == 200 and r.json["freigaben"] == [] and grant(app, gid, hid, "pruefen") is None, r.get_json()
        assert grant(app, gid, hid, "lesen")["id"] == g_id
        n = len(journal(app, gid))
        assert person(w, gid, hid, pruefen=None).status_code == 200 and len(journal(app, gid)) == n
        assert person(w, gid, hid, grundrecht=None, pruefen=None).status_code == 200
        assert not zeilen(app, "SELECT 1 FROM mat_folder_grant WHERE folder_id = ? AND user_id = ?", (gid, hid))
        e = journal(app, gid)[n:]
        assert [(x["action"], x["vorher"]["recht"], x["nachher"]) for x in e] == [("freigabe_entzogen", "lesen", None)], e

        # Nichts mitgeschickt: 400; Unsinn je Recht mit Vorsatz.
        r = person(w, gid, hid)
        assert r.status_code == 400 and r.json["error"] == "Nichts zu ändern.", r.get_json()
        r = person(w, gid, hid, grundrecht={"recht": "pruefen"})
        assert r.status_code == 400 and r.json["error"].startswith("„Grundrecht“: "), r.get_json()
        r = person(w, gid, hid, grundrecht="lesen")
        assert r.status_code == 400 and r.json["error"].startswith("„Grundrecht“: "), r.get_json()
        r = person(w, gid, hid, pruefen={})
        assert r.status_code == 400 and r.json["error"].startswith("„Prüffreigabe“: ") and "„bis“" in r.json["error"]
        r = person(w, gid, hid, grundrecht={"recht": "lesen", "bis": tag(-1)})
        assert r.status_code == 400 and r.json["error"] == "„Grundrecht“: Das Enddatum liegt in der Vergangenheit."

        # Die Notiz steht nirgends im Journal, auch nicht Name oder Adresse; der Verlauf nennt die Person je Zeile.
        alles = json.dumps(zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'folder'"), ensure_ascii=False, default=str)
        assert "Testnotiz" not in alles and "helfer@example.org" not in alles and "Helfer Test" not in alles
        v = [x for x in liste(w, gid)["verlauf"] if x["konto"] == "Helfer Test"]
        assert len(v) == len(journal(app, gid)) - vorher, v
    print("Rechte ändern je Person bestanden.")


def test_person_setzen_alles_oder_nichts():
    """Scheitert ein Recht, bleibt alles, wie es war – auch das schon geschriebene Grundrecht; die Meldung nennt das
    Recht, an dessen Feld sie im Dialog steht."""
    from app.material.services.interval import plus_monate
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        _, ohne_id = neues_konto(app, "ohne-quali@example.org", name="Ohne Quali")
        _, qid = neues_konto(app, "quali@example.org", name="Mit Quali", mat_pruefer=True, urkundennummer="1012-0102")
        freigeben(adm, gid, ohne_id, "lesen")
        q_grund = freigeben(adm, gid, qid, "verwalten")

        def stand():
            return zeilen(app, "SELECT * FROM mat_folder_grant ORDER BY id")
        vorher, j = stand(), len(journal(app, gid))

        # Grundrecht geändert, Prüffreigabe ohne Qualifikation: 409 am Feld „Prüffreigabe“, lesen bleibt lesen.
        r = person(w, gid, ohne_id, grundrecht={"recht": "verwalten", "bis": None}, pruefen={"bis": tag(30)})
        assert r.status_code == 409 and r.json["error"].startswith("„Prüffreigabe“: Prüffreigaben nur an Konten"), r.get_json()
        # verwalten → lesen und prüfen länger als 24 Monate: 400, verwalten bleibt.
        zu_lang = (plus_monate(_heute(), 24) + timedelta(days=1)).isoformat()
        r = person(w, gid, qid, grundrecht={"recht": "lesen", "bis": None}, pruefen={"bis": zu_lang})
        assert r.status_code == 400 and r.json["error"].startswith("„Prüffreigabe“: ") and "24 Monate" in r.json["error"]
        # Grundrecht weg und prüfen neu dauerhaft: 400 (Nr. 8) – das Entziehen des Grundrechts rollt mit zurück.
        r = person(w, gid, qid, grundrecht=None, pruefen={"bis": None})
        assert r.status_code == 400 and r.json["error"].startswith("„Prüffreigabe“: Dauerhaft gibt es"), r.get_json()
        # Die eigene letzte Verwalterfreigabe herabsetzen (Nr. 7): 409, auch die Notiz bleibt. qid verwaltet hier auch
        # dauerhaft – der Materialwart muss dafür der letzte sein: erst qid auf lesen.
        sql(app, "UPDATE mat_folder_grant SET permission = 'lesen' WHERE id = ?", (q_grund,))
        vorher = stand()
        r = person(w, gid, k["wart_id"], grundrecht={"recht": "lesen"}, notiz="Testnotiz neu")
        assert r.status_code == 409 and r.json["error"].startswith("„Grundrecht“: Danach hätte die Gliederung"), r.get_json()
        assert stand() == vorher and len(journal(app, gid)) == j
        # Mit Grundrecht aus derselben Anfrage geht dauerhaft prüfen.
        sql(app, "DELETE FROM mat_folder_grant WHERE id = ?", (q_grund,))
        r = person(w, gid, qid, grundrecht={"recht": "lesen", "bis": None}, pruefen={"bis": None})
        assert r.status_code == 200 and grant(app, gid, qid, "pruefen")["valid_until"] is None, r.get_json()
        assert grant(app, gid, qid, "lesen")["valid_until"] is None
    print("Rechte ändern – alles oder nichts bestanden.")


def test_person_setzen_rechte():
    """Wer was darf – je Recht dieselben Regeln wie beim Erteilen und Ändern (1.6): Material-Verwaltung überall (Nr. 8
    gilt), befristeter Verwalter (Nr. 3/4), eigene Zeile (Nr. 5), Leser 403, fremde Gliederung 404 wie Unbekanntes,
    Systemordner 409, Konten nach Nr. 12."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w, mv = k["adm"], k["wart"], k["katalog"]
        gid, sys_a = gliederung(adm)
        b, _ = gliederung(adm, "OG Nachbarstadt", standard=False)
        _, hid = neues_konto(app, "helfer@example.org", name="Helfer Test", mat_pruefer=True, urkundennummer="1012-0103")
        gast, gast_id = neues_konto(app, "gast@example.org", name="Gast Test", mat_pruefer=True, urkundennummer="1012-0104")
        freigeben(adm, gid, gast_id, "verwalten", bis=tag(80))

        # Material-Verwaltung: auch in B, dauerhaft; die Qualifikation (Nr. 8) gilt auch für sie.
        r = person(mv, b, hid, grundrecht={"recht": "verwalten", "bis": None}, pruefen={"bis": None})
        assert r.status_code == 200, r.get_json()
        _, ohne_id = neues_konto(app, "ohne@example.org", name="Ohne Quali")
        r = person(mv, b, ohne_id, pruefen={"bis": tag(30)})
        assert r.status_code == 409 and r.json["error"].startswith("„Prüffreigabe“: "), r.get_json()
        # Nur prüfen dauerhaft ohne Grundrecht – auch für sie 400.
        r = person(mv, gid, hid, pruefen={"bis": None})
        assert r.status_code == 400 and "nur zusammen mit lesen oder verwalten" in r.json["error"], r.get_json()

        # Befristeter Verwalter: an den dauerhaften kommt er nicht heran (Nr. 4), dauerhaft vergibt er nicht (Nr. 3).
        r = person(gast, gid, k["wart_id"], grundrecht={"recht": "verwalten", "bis": tag(10)})
        assert r.status_code == 403 and r.json["error"].startswith("„Grundrecht“: Diese Freigabe reicht weiter"), r.get_json()
        r = person(gast, gid, hid, grundrecht={"recht": "lesen", "bis": None})
        assert r.status_code == 403 and "Dauerhaft vergibt nur" in r.json["error"], r.get_json()
        r = person(gast, gid, hid, grundrecht={"recht": "lesen", "bis": tag(81)})
        assert r.status_code == 403 and "eigene Verwalterfreigabe" in r.json["error"], r.get_json()
        r = person(gast, gid, hid, grundrecht={"recht": "lesen", "bis": tag(80)}, pruefen={"bis": tag(20)})
        assert r.status_code == 200, r.get_json()
        # Die eigene Zeile: verlängern 403, sich selbst prüfen neu 403 (EIGENE_NEU), verkürzen geht.
        r = person(gast, gid, gast_id, grundrecht={"bis": tag(90)})
        assert r.status_code == 403 and "eigene Verwalterfreigabe" in r.json["error"], r.get_json()
        eigen_lesen = freigeben(adm, ordner_neu(w, gid, "Lager"), gast_id, "lesen", bis=tag(20))
        anker = grant_von(app, eigen_lesen)["folder_id"]
        r = person(gast, anker, gast_id, grundrecht={"recht": "verwalten"})                # eigene heraufsetzen
        assert r.status_code == 403 and r.json["error"] == "„Grundrecht“: Deine eigene Freigabe kannst du nur " \
            "verkürzen, herabsetzen oder entziehen.", r.get_json()
        r = person(gast, gid, gast_id, pruefen={"bis": tag(10)})
        assert r.status_code == 403 and r.json["error"].startswith("„Prüffreigabe“: Dir selbst"), r.get_json()
        assert person(gast, gid, gast_id, grundrecht={"bis": tag(60)}).status_code == 200
        assert grant(app, gid, gast_id, "verwalten")["valid_until"] == tag(60)

        # Leser 403; fremde Gliederung und Unbekanntes 404 gleich; Systemordner 409.
        assert person(k["fuehrung"], gid, hid, grundrecht=None).status_code == 403
        r1, r2 = person(w, b, hid, grundrecht=None), person(w, 999999, hid, grundrecht=None)
        assert r1.status_code == r2.status_code == 404 and r1.json == r2.json, (r1.get_json(), r2.get_json())
        r = person(w, sys_a["gesperrt"], hid, grundrecht={"recht": "lesen"})
        assert r.status_code == 409 and "Gesperrt" in r.json["error"], r.get_json()
        # Nr. 12: unbekannt und deaktiviert (ohne Rechte hier) – dieselbe 404.
        _, inaktiv_id = neues_konto(app, "inaktiv@example.org", name="Inaktiv Test")
        assert adm.put(f"/api/admin/users/{inaktiv_id}", json={"active": False}).status_code == 200
        antworten = [person(w, gid, u, grundrecht={"recht": "lesen"}) for u in (999999, inaktiv_id)]
        assert [r.status_code for r in antworten] == [404, 404] and antworten[0].json == antworten[1].json == {
            "error": "Konto nicht gefunden."}, [r.get_json() for r in antworten]
        # Ohne Zugang zum Modul: ausweiten 409, kürzen und entziehen gehen.
        _, stufenlos_id = neues_konto(app, "stufenlos@example.org", name="Stufenlos Test", stufe=0)
        freigeben(adm, gid, stufenlos_id, "lesen")
        r = person(w, gid, stufenlos_id, grundrecht={"recht": "verwalten"})
        assert r.status_code == 409 and "keinen Zugang zur Materialablage" in r.json["error"], r.get_json()
        assert person(w, gid, stufenlos_id, grundrecht={"bis": tag(10)}).status_code == 200
        assert person(w, gid, stufenlos_id, grundrecht=None).status_code == 200
        # Deaktiviert mit Rechten hier: entziehen geht.
        freigeben(adm, gid, inaktiv_id, "lesen")
        assert person(w, gid, inaktiv_id, grundrecht=None, pruefen=None).status_code == 200
        assert grant(app, gid, inaktiv_id, "lesen") is None
        # Ohne Qualifikation: prüfen neu 409 – und das Grundrecht dazu entsteht auch nicht.
        r = person(w, gid, ohne_id, grundrecht={"recht": "lesen"}, pruefen={"bis": tag(30)})
        assert r.status_code == 409 and grant(app, gid, ohne_id, "lesen") is None, r.get_json()
    print("Rechte ändern – wer was darf bestanden.")


def test_person_setzen_entwuerfe_und_erinnerung():
    """offene_entwuerfe wie beim Entziehen (nur wenn ein Recht wegfällt oder kürzer wird), „mail“ in der Antwort; das
    Erinnerungslog einer geänderten Zeile bleibt (dieselbe Kennung)."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        ids = katalog_grund(adm)
        pruef_formulare(k["katalog"], ids)
        gid, _ = gliederung(adm)
        lager = ordner_neu(w, gid, "Lager")
        a = neuer_artikel(w, ids["hms"], lager)["id"]
        assert starten(k["pruefer"], a).status_code == 201
        pid = k["pruefer_id"]
        pruefen = grant(app, gid, pid, "pruefen")
        sql(app, "UPDATE mat_folder_grant SET valid_until = ? WHERE id = ?", (tag(20), pruefen["id"]))
        sql(app, "INSERT INTO mat_reminder_log (item_id, grant_id, kind, due_on, konto_ref, sent_at) VALUES "
                 "(NULL, ?, 'freigabe_ablauf', ?, ?, ?)", (pruefen["id"], tag(20), "testref", "2026-01-01T00:00:00"))
        r = person(w, gid, pid, pruefen={"bis": tag(10)}, notiz="Testnotiz")
        assert r.status_code == 200 and r.json["offene_entwuerfe"] == 0 and "mail" in r.json, r.get_json()
        assert grant(app, gid, pid, "pruefen")["id"] == pruefen["id"]
        assert zeilen(app, "SELECT grant_id FROM mat_reminder_log")[0]["grant_id"] == pruefen["id"]
        r = person(w, gid, pid, grundrecht=None, pruefen=None)
        assert r.status_code == 200 and r.json["offene_entwuerfe"] == 1, r.get_json()
        assert zeilen(app, "SELECT 1 FROM mat_inspection WHERE item_id = ? AND completed_at IS NULL", (a,))
        # Wer sich selbst herabsetzt, verwaltet danach nicht mehr – die Antwort hat dann keine Liste.
        _, w2_id = neues_konto(app, "wart2@example.org", name="Wart Zwei")
        freigeben(adm, gid, w2_id, "verwalten")
        r = person(w, gid, k["wart_id"], grundrecht={"recht": "lesen"})
        assert r.status_code == 200 and r.json["liste"] is None and r.json["freigaben"][0]["recht"] == "lesen", r.get_json()
    print("Rechte ändern – Entwürfe und Erinnerungen bestanden.")


# Herkunft der folgenden Tests: test_material_rechte_dialog.py (Dialog „Rechte ändern“ mit Rollen, Wunsch vom
# 02.11.2026; „Prüfen folgt dem Grundrecht“, 03.11.2026). Die reinen Teile aus freigaben.js laufen mit Node.js – die
# Oberfläche selbst misst test_mat_bestand_browser.py (Abschnitt „Freigaben“).


NODE = shutil.which("node")


SKRIPT = r"""
const fs = require("fs");
const js = fs.readFileSync(process.argv[1], "utf8");
const teil = (a, b) => { const i = js.indexOf(a); return js.slice(i, js.indexOf(b, i)); };
const code = teil("  /* Die Rollen (Nutzer 02.11.2026", "  // Die Erklärungen hinter den")
  + teil("  /* Die Rolle zu den heutigen Rechten", "  /* Gültigkeit als Radiogruppe");
const f = new Function(code + `; return { ROLLEN, rolleMit, rolleZu, rollenGruende, rolleAnlegen, rolleAendern,
  texte: { OHNE_QUALIFIKATION, EIGENE_NEU, EIGENE_MEHR, FEST_ROLLE, NUR_PV_HERAB, OHNE_ZUGANG_MEHR, PRUEFEN_FOLGT } };`)();
// Die Gültigkeitszeile (gueltig) mit einem nachgebauten DOM: zwei Radioknöpfe, Datumsfeld, Hilfezeile.
const gcode = teil("  // „2027-12-31“ → „31.12.2027“", "  /* Datumsfelder wie im Modul")
  + teil("  function datumWert(feld, name) {", "  /* Zustand einer Zeile")
  + teil("  // Ein Fehler mit dem Feld,", "  // Ablehnungen des Servers");
const G = new Function("$", gcode + "; return { gueltig, eigenesEndeText };")((sel, el) => el.querySelector(sel));
function element(mehr) {
  const hoerer = {};
  const klassen = new Set();
  return Object.assign({ value: "", hidden: false, textContent: "",
    classList: { toggle: (k, an) => (an ? klassen.add(k) : klassen.delete(k)), contains: (k) => klassen.has(k),
      remove: (k) => klassen.delete(k), add: (k) => klassen.add(k) },
    addEventListener: (t, h) => { (hoerer[t] = hoerer[t] || []).push(h); },
    feuern: (t) => (hoerer[t] || []).forEach((h) => h({})) }, mehr);
}
function zeile(vorschlag) {
  let wahl = null;
  const knopf = (v) => { const r = element(); Object.defineProperty(r, "checked", { get: () => wahl === v,
    set: (x) => { if (x) wahl = v; else if (wahl === v) wahl = null; } }); return r; };
  const dauer = knopf("dauerhaft");
  const bis = knopf("bis");
  const gruppe = element({ getAttribute: () => "Gültig", querySelector: (s) => (s.includes("dauerhaft") ? dauer : bis) });
  const feld = element();
  const hilfe = element({ hidden: true });
  const wurzel = { querySelector: (s) => ({ "#z": gruppe, "#z-bis": feld, "#z-hilfe": hilfe })[s] };
  let rufe = 0;
  const g = G.gueltig(wurzel, "z", vorschlag, () => { rufe += 1; });
  const stand = () => ({ wahl, feld: feld.value, nurBis: gruppe.classList.contains("nur-bis"), vomNutzer: g.vomNutzer(),
    dauerhaft: g.dauerhaft(), wert: (() => { try { return g.wert(); } catch (e) { return { fehler: e.message, amFeld: e.feld === feld }; } })() });
  const klick = (r) => { r.checked = true; r.feuern("change"); };
  return { g, stand, dauer, bis, feld, klick, rufe: () => rufe };
}
function gueltigFaelle() {
  const out = {};
  // Ohne Vorschlag (alle Rollen außer dem externen Prüfer): „bis“ wählen lässt das Feld leer; Speichern → Fehler am Feld.
  let z = zeile(null);
  z.g.setzen(null);
  out.dauerhaft = z.stand();
  z.klick(z.bis);
  out.bisGeklickt = z.stand();
  // Befristeter Verwalter: „dauerhaft“ geht nicht – „bis“ mit leerem Feld, Satz ohne „oder dauerhaft“.
  z = zeile(null);
  z.g.setzen("");
  z.g.erlauben(false);
  out.nurBisLeer = z.stand();
  // „dauerhaft“ war gewählt und ging nicht mehr (Einzeln: Grundrecht abgewählt) – geht es wieder, kommt es zurück.
  z = zeile(null);
  z.g.setzen(null);
  z.g.erlauben(false);
  out.erzwungen = z.stand();
  z.g.erlauben(true);
  out.zurueck = z.stand();
  // Der Nutzer tippt ein Datum: angefasst – ein Rollenwechsel ließe es; setzen() fängt neu an.
  z = zeile(null);
  z.g.setzen(null);
  z.feld.value = "31.12.2026";
  z.feld.feuern("input");
  out.getippt = z.stand();
  z.g.setzen("2027-06-30");
  out.neuGesetzt = z.stand();
  // Mit Vorschlag (externer Prüfer): erzwungenes „bis“ bekommt ihn, ein schon gefülltes Feld bleibt.
  z = zeile(() => "2027-12-31");
  z.g.setzen(null);
  z.g.erlauben(false);
  out.extern = z.stand();
  z = zeile(() => "2027-12-31");
  z.g.setzen("2027-03-31");
  z.g.erlauben(false);
  out.externGespeichert = z.stand();
  out.eigenesEnde = [G.eigenesEndeText("2028-11-02"), G.eigenesEndeText(null)];
  return out;
}
const aufrufe = JSON.parse(process.argv[2]);
const aus = aufrufe.map(([was, ...a]) => {
  if (was === "rollen") return f.ROLLEN.map((r) => [r.k, r.t, r.kurz, r.grund, r.pruefen]);
  if (was === "texte") return f.texte;
  if (was === "rolleZu") return f.rolleZu(...a);
  if (was === "rollenGruende") return f.rollenGruende(...a);
  if (was === "rolleAnlegen") return f.rolleAnlegen(f.rolleMit(a[0]), a[1]);
  if (was === "rolleAendern") return f.rolleAendern(f.rolleMit(a[0]), a[1], a[2], a[3]);
  if (was === "gueltig") return gueltigFaelle();
  throw new Error(was);
});
console.log(JSON.stringify(aus));
"""


def js(*aufrufe):
    """Ruft die reinen Funktionen aus freigaben.js mit Node.js auf – eine Liste von [Name, Argumente …]."""
    aus = subprocess.run([NODE, "-e", SKRIPT, FRG, json.dumps(list(aufrufe))], capture_output=True, text=True,
                         check=True, timeout=60).stdout
    return json.loads(aus)


def ohne_node(name):
    if NODE:
        return False
    meldung = f"{name}: übersprungen (kein Node.js)."
    if "pytest" in sys.modules:
        import pytest
        pytest.skip(meldung)
    print(meldung)
    return True


def gr(recht, bis=None, entziehbar=True):
    return {"recht": recht, "bis": bis, "entziehbar": entziehbar}


def pr(bis=None):
    return {"recht": "pruefen", "bis": bis}


def test_rollen_zuordnung_und_gruende():
    if ohne_node("test_rollen_zuordnung_und_gruende"):
        return
    d = tag(40)
    zu = [  # (Grundrecht, Prüffreigabe) → Rolle
        (gr("lesen"), None, "fuehrungskraft"),
        (gr("lesen", d), None, "fuehrungskraft"),
        (gr("verwalten"), None, "materialwart"),
        (gr("lesen"), pr(), "pruefer"),
        (gr("lesen", d), pr(), "pruefer"),                       # Grundrecht befristet, Prüfen gilt solange
        (gr("verwalten"), pr(), "materialwart_pruefer"),
        (None, pr(d), "extern"),
        (gr("lesen"), pr(d), "einzeln"),                         # befristet prüfen mit Grundrecht
        (gr("verwalten", tag(90)), pr(d), "einzeln"),            # verschiedene Enddaten
        (None, pr(), "einzeln"),                                 # dauerhaft prüfen, Grundrecht nur von oben
        (None, None, None),
    ]
    rollen, texte, *aus = js(["rollen"], ["texte"], *[["rolleZu", g, p] for g, p, _ in zu])
    assert aus == [r for *_, r in zu], aus
    # Karten: Titel und Kurztexte wie in der Skizze, in ihrer Reihenfolge.
    assert [r[:3] for r in rollen] == [
        ["fuehrungskraft", "Führungskraft", "ansehen, Mängel melden"],
        ["materialwart", "Materialwart", "Ordner und Artikel pflegen"],
        ["materialwart_pruefer", "Materialwart und Prüfer", "wie Materialwart, dazu prüfen"],
        ["pruefer", "Prüfer", "ansehen und prüfen"],
        ["extern", "Externer Prüfer", "nur prüfen, höchstens 24 Monate"],
        ["einzeln", "Einzeln", ""]], rollen

    x = {"fest": False, "eigen": False, "qualifiziert": True, "ohneZugang": False}
    faelle = [
        # fremde, qualifizierte Person: alles wählbar
        (gr("lesen"), None, x, {}),
        # ohne Qualifikation: keine neue oder längere Prüffreigabe – eine schon dauerhafte bleibt wählbar
        (gr("lesen"), None, dict(x, qualifiziert=False),
         {k: "OHNE_QUALIFIKATION" for k in ("materialwart_pruefer", "pruefer", "extern")}),
        (gr("lesen"), pr(), dict(x, qualifiziert=False), {}),
        (gr("lesen"), pr(d), dict(x, qualifiziert=False),
         {k: "OHNE_QUALIFIKATION" for k in ("materialwart_pruefer", "pruefer")}),
        # eigene Rechte: nur herab und kürzen
        (gr("verwalten"), None, dict(x, eigen=True), {k: "EIGENE_NEU" for k in ("materialwart_pruefer", "pruefer", "extern")}),
        (gr("lesen"), None, dict(x, eigen=True),
         {"materialwart": "EIGENE_MEHR", "materialwart_pruefer": "EIGENE_NEU", "pruefer": "EIGENE_NEU", "extern": "EIGENE_NEU"}),
        (gr("lesen"), pr(), dict(x, eigen=True), {"materialwart": "EIGENE_MEHR", "materialwart_pruefer": "EIGENE_MEHR"}),
        (gr("lesen"), pr(d), dict(x, eigen=True),
         {"materialwart": "EIGENE_MEHR", "materialwart_pruefer": "EIGENE_MEHR", "pruefer": "EIGENE_MEHR"}),
        # eigene letzte Verwalterfreigabe (Nr. 7): nicht herab, nicht weg
        (gr("verwalten", entziehbar=False), pr(), dict(x, eigen=True),
         {k: "NUR_PV_HERAB" for k in ("fuehrungskraft", "pruefer", "extern")}),
        # ein Recht reicht weiter als das eigene Verwalten: nur „Einzeln“
        (gr("lesen"), pr(d), dict(x, fest=True), {k: "FEST_ROLLE" for k in ("fuehrungskraft", "materialwart",
                                                                            "materialwart_pruefer", "pruefer", "extern")}),
        # Konto ohne Zugang oder deaktiviert: nichts mehr, nur kürzen und weniger
        (gr("lesen"), None, dict(x, ohneZugang=True),
         {k: "OHNE_ZUGANG_MEHR" for k in ("materialwart", "materialwart_pruefer", "pruefer", "extern")}),
    ]
    aus = js(*[["rollenGruende", g, p, kx] for g, p, kx, _ in faelle])
    for (g, p, kx, erwartet), ist in zip(faelle, aus):
        assert ist == {k: texte[v] for k, v in erwartet.items()}, (g, p, kx, ist)
    assert texte["OHNE_QUALIFIKATION"] == "Prüfen erst mit Häkchen durch die Verwaltung und Urkundennummer im Profil."
    print("Zuordnung Rechte → Rolle und Gründe bestanden.")


def test_rolle_als_anfrage():
    if ohne_node("test_rolle_als_anfrage"):
        return
    d = "2027-06-30"
    aus = js(["rolleAnlegen", "fuehrungskraft", None], ["rolleAnlegen", "materialwart", d],
             ["rolleAnlegen", "pruefer", None], ["rolleAnlegen", "pruefer", d],
             ["rolleAnlegen", "materialwart_pruefer", d], ["rolleAnlegen", "extern", d],
             ["rolleAendern", "fuehrungskraft", None, gr("lesen"), pr()],
             ["rolleAendern", "materialwart", d, None, pr(d)],
             ["rolleAendern", "pruefer", d, gr("verwalten"), None],
             ["rolleAendern", "materialwart_pruefer", d, gr("verwalten"), pr()],
             ["rolleAendern", "extern", d, gr("lesen"), pr()],
             ["rolleAendern", "extern", d, None, None])
    assert aus == [
        {"grundrecht": "lesen", "grund_bis": None, "pruefen": False, "pruefen_bis": None},
        {"grundrecht": "verwalten", "grund_bis": d, "pruefen": False, "pruefen_bis": None},
        {"grundrecht": "lesen", "grund_bis": None, "pruefen": True, "pruefen_bis": None},
        {"grundrecht": "lesen", "grund_bis": d, "pruefen": True, "pruefen_bis": None},      # prüft, solange lesen gilt
        {"grundrecht": "verwalten", "grund_bis": d, "pruefen": True, "pruefen_bis": None},   # auch selbst befristet
        {"grundrecht": None, "grund_bis": None, "pruefen": True, "pruefen_bis": d},
        {"grundrecht": {"recht": "lesen", "bis": None}, "pruefen": None},                   # Prüfen fällt weg
        {"grundrecht": {"recht": "verwalten", "bis": d}, "pruefen": None},
        {"grundrecht": {"recht": "lesen", "bis": d}, "pruefen": {"bis": None}},
        {"grundrecht": {"recht": "verwalten", "bis": d}, "pruefen": {"bis": None}},          # Prüfen folgt dem Grundrecht
        {"grundrecht": None, "pruefen": {"bis": d}},                                        # Grundrecht fällt weg
        {"pruefen": {"bis": d}}], aus
    print("Rolle als Anfrage bestanden.")


def test_gueltigkeit_ohne_vorbelegung():
    """„Prüfen folgt dem Grundrecht“ (03.11.2026): Die Gültigkeitszeile schlägt nur dort ein Datum vor, wo man ihr einen
    Vorschlag gibt (nur der externe Prüfer); sonst bleibt „bis“ leer, Speichern ohne Datum ist ein Fehler am Feld. Was
    man selbst angefasst hat, merkt sie sich (der Rollenwechsel lässt es); ein erzwungenes „bis“ wird wieder
    „dauerhaft“, sobald das geht und niemand die Zeile angefasst hat."""
    if ohne_node("test_gueltigkeit_ohne_vorbelegung"):
        return
    f, texte = js(["gueltig"], ["texte"])
    assert f["dauerhaft"] == {"wahl": "dauerhaft", "feld": "", "nurBis": False, "vomNutzer": False, "dauerhaft": True,
                              "wert": None}, f
    assert f["bisGeklickt"] == {"wahl": "bis", "feld": "", "nurBis": False, "vomNutzer": True, "dauerhaft": False,
                                "wert": {"fehler": "Bitte ein Datum angeben – oder „dauerhaft“.", "amFeld": True}}, f
    assert f["nurBisLeer"] == {"wahl": "bis", "feld": "", "nurBis": True, "vomNutzer": False, "dauerhaft": False,
                               "wert": {"fehler": "Bitte ein Datum angeben.", "amFeld": True}}, f
    assert (f["erzwungen"]["wahl"], f["erzwungen"]["feld"], f["erzwungen"]["nurBis"]) == ("bis", "", True), f
    assert (f["zurueck"]["wahl"], f["zurueck"]["nurBis"], f["zurueck"]["wert"]) == ("dauerhaft", False, None), f
    assert (f["getippt"]["wahl"], f["getippt"]["vomNutzer"], f["getippt"]["wert"]) == ("bis", True, "2026-12-31"), f
    assert (f["neuGesetzt"]["wahl"], f["neuGesetzt"]["feld"], f["neuGesetzt"]["vomNutzer"]) == ("bis", "30.06.2027", False), f
    assert (f["extern"]["wahl"], f["extern"]["feld"], f["extern"]["wert"]) == ("bis", "31.12.2027", "2027-12-31"), f
    assert f["externGespeichert"]["feld"] == "31.03.2027", f          # ein gespeichertes Datum bleibt
    assert f["eigenesEnde"] == ["Du verwaltest hier bis 02.11.2028 – länger geht nicht.", ""], f
    assert texte["PRUEFEN_FOLGT"] == "Prüfen gilt, solange das Grundrecht gilt."
    print("Gültigkeit ohne Vorbelegung bestanden.")


def _rechte(c, fid, uid):
    """Grundrecht und Prüffreigabe einer Person am Ordner aus der Liste des Reiters (wie der Dialog sie bekommt)."""
    r = c.get(FR.format(fid))
    assert r.status_code == 200, r.get_json()
    zeilen = [f for f in r.json["direkt"] if f["konto"]["id"] == uid]
    g = next((f for f in zeilen if f["recht"] != "pruefen"), None)
    p = next((f for f in zeilen if f["recht"] == "pruefen"), None)
    return g, p


def _kurz(g, p):
    return ((g["recht"], g["bis"]) if g else None, p["bis"] if p else "keine")


def test_rollen_gegen_die_schnittstelle():
    if ohne_node("test_rollen_gegen_die_schnittstelle"):
        return
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        _, hid = neues_konto(app, "helfer@example.org", name="Helfer Platzhalter", mat_pruefer=True,
                             urkundennummer="1012-0201")
        _, oid = neues_konto(app, "ohne@example.org", name="Ohne Platzhalter")
        d50, d100 = tag(50), tag(100)

        # Anlegen: jede Rolle über rolleAnlegen (der Anlegende verwaltet dauerhaft) an je eine neue Person.
        erwartet = {"fuehrungskraft": (("lesen", None), "keine"), "materialwart": (("verwalten", None), "keine"),
                    "materialwart_pruefer": (("verwalten", None), None), "pruefer": (("lesen", None), None),
                    "extern": (None, d100)}
        for i, (rolle, soll) in enumerate(erwartet.items()):
            _, uid = neues_konto(app, f"neu{i}@example.org", name=f"Neu {i} Platzhalter", mat_pruefer=True,
                                 urkundennummer=f"1012-03{i:02d}")
            daten, = js(["rolleAnlegen", rolle, d100 if rolle == "extern" else None])
            r = w.post(FR.format(gid), json=dict(daten, user_id=uid))
            assert r.status_code == 201, (rolle, r.get_json())
            assert _kurz(*_rechte(w, gid, uid)) == soll, (rolle, _rechte(w, gid, uid))

        # Ändern: dieselbe Person reihum durch alle Rollen – mit den Rechten aus der Liste, wie der Dialog sie hat.
        schritte = [("fuehrungskraft", None, (("lesen", None), "keine")),
                    ("materialwart_pruefer", None, (("verwalten", None), None)),
                    ("materialwart", None, (("verwalten", None), "keine")),            # Prüfen fällt weg
                    ("pruefer", d50, (("lesen", d50), None)),                          # prüft, solange lesen gilt
                    ("extern", d100, (None, d100)),                                    # Grundrecht fällt weg
                    ("fuehrungskraft", d50, (("lesen", d50), "keine"))]
        for rolle, bis, soll in schritte:
            g, p = _rechte(w, gid, hid)
            daten, zu = js(["rolleAendern", rolle, bis, g, p], ["rolleZu", g, p])
            r = w.put(PERSON.format(gid, hid), json=daten)
            assert r.status_code == 200, (rolle, r.get_json())
            assert _kurz(*_rechte(w, gid, hid)) == soll, (rolle, _rechte(w, gid, hid))
            assert js(["rolleZu", *_rechte(w, gid, hid)]) == [rolle], rolle            # öffnet wieder in dieser Rolle

        # Externer Prüfer: höchstens 24 Monate – der Server lehnt mit „„Prüffreigabe“: …“ ab (Fehler am Feld).
        with app.app_context():
            from app.material.services import freigaben
            grenze = freigaben.pruefen_max()
        g, p = _rechte(w, gid, hid)
        zuviel = (_heute().fromisoformat(grenze) + timedelta(days=1)).isoformat()
        daten, = js(["rolleAendern", "extern", zuviel, g, p])
        r = w.put(PERSON.format(gid, hid), json=daten)
        assert r.status_code == 400 and r.json["error"].startswith("„Prüffreigabe“: Eine Prüffreigabe läuft höchstens 24 Monate"), r.get_json()
        assert _kurz(*_rechte(w, gid, hid)) == (("lesen", d50), "keine")                 # alles oder nichts
        daten, = js(["rolleAendern", "extern", grenze, g, p])
        assert w.put(PERSON.format(gid, hid), json=daten).status_code == 200
        assert _kurz(*_rechte(w, gid, hid)) == (None, grenze)

        # Ohne Qualifikation: Was der Dialog ausgraut, lehnt der Server ab (409); Führungskraft (gekürzt) geht.
        freigeben(adm, gid, oid, "lesen")
        g, p = _rechte(w, gid, oid)
        x = {"fest": False, "eigen": False, "qualifiziert": g["konto"]["qualifiziert"], "ohneZugang": False}
        gruende, = js(["rollenGruende", g, p, x])
        assert set(gruende) == {"materialwart_pruefer", "pruefer", "extern"}, gruende
        for rolle in gruende:
            daten, = js(["rolleAendern", rolle, d100 if rolle == "extern" else None, g, p])
            r = w.put(PERSON.format(gid, oid), json=daten)
            assert r.status_code == 409 and "Prüferqualifikation" in r.json["error"], (rolle, r.get_json())
        daten, = js(["rolleAendern", "fuehrungskraft", d50, g, p])
        assert w.put(PERSON.format(gid, oid), json=daten).status_code == 200
        assert _kurz(*_rechte(w, gid, oid)) == (("lesen", d50), "keine")

        # Eigene Rechte: In einer zweiten Gliederung ist der Materialwart der einzige Verwalter – herab geht nicht (Nr. 7),
        # mehr nie (Nr. 5).
        b, _ = gliederung(adm, "OG Nachbarstadt", standard=False)
        freigeben(adm, b, k["wart_id"], "verwalten")
        g, p = _rechte(w, b, k["wart_id"])
        assert g["eigen"] and g["entziehbar"] is False, g
        x = {"fest": False, "eigen": True, "qualifiziert": True, "ohneZugang": False}
        gruende, = js(["rollenGruende", g, p, x])
        assert set(gruende) == {"fuehrungskraft", "materialwart_pruefer", "pruefer", "extern"}, gruende
        for rolle in gruende:
            daten, = js(["rolleAendern", rolle, d100 if rolle == "extern" else None, g, p])
            r = w.put(PERSON.format(b, k["wart_id"]), json=daten)
            assert r.status_code in (403, 409), (rolle, r.get_json())
        # Mit einem zweiten dauerhaften Verwalter: herabsetzen und kürzen gehen, die Prüfrollen bleiben gesperrt.
        freigeben(adm, b, hid, "verwalten")
        g, p = _rechte(w, b, k["wart_id"])
        gruende, = js(["rollenGruende", g, p, x])
        assert set(gruende) == {"materialwart_pruefer", "pruefer", "extern"}, gruende
        daten, = js(["rolleAendern", "materialwart", d50, g, p])
        assert w.put(PERSON.format(b, k["wart_id"]), json=daten).status_code == 200      # kürzen
        g, p = _rechte(w, b, k["wart_id"])
        daten, = js(["rolleAendern", "materialwart", d100, g, p])
        r = w.put(PERSON.format(b, k["wart_id"]), json=daten)                              # verlängern: nein
        assert r.status_code == 403, r.get_json()
        daten, = js(["rolleAendern", "fuehrungskraft", d50, g, p])
        r = w.put(PERSON.format(b, k["wart_id"]), json=daten)                              # herabsetzen
        assert r.status_code == 200 and r.json["liste"] is None, r.get_json()               # verwaltet nicht mehr
        assert _kurz(*_rechte(adm, b, k["wart_id"])) == (("lesen", d50), "keine")
    print("Rollen gegen die Schnittstelle bestanden.")


def test_pruefen_folgt_dem_grundrecht():
    """Entscheidung des Nutzers vom 03.11.2026: Bei internen Rollen ist Prüfen immer dauerhaft und gilt, solange das
    Grundrecht gilt – auch vom befristeten Verwalter. Das Grundrecht bleibt höchstens bis zu seinem eigenen Ende, ohne
    Grundrecht gibt es kein dauerhaftes Prüfen, extern höchstens 24 Monate, die eigene Zeile nur herab. Dazu der Fall
    aus dem Anlass: Wer befristet über heute + 24 Monate hinaus verwaltet, gibt „Prüfer“ mit seinem eigenen Ende – der
    Server lehnte das mit „höchstens 24 Monate“ ab, weil das Prüfen dasselbe Datum bekam."""
    if ohne_node("test_pruefen_folgt_dem_grundrecht"):
        return
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        with app.app_context():
            from app.material.services import freigaben
            grenze = freigaben.pruefen_max()
        ende_lang, ende_kurz = tag(900), tag(80)              # > 24 Monate und < 24 Monate
        assert ende_lang > grenze > ende_kurz
        lang, lang_id = neues_konto(app, "lang@example.org", name="Lang Platzhalter", mat_pruefer=True,
                                    urkundennummer="1012-0401")
        kurz, kurz_id = neues_konto(app, "kurz@example.org", name="Kurz Platzhalter", mat_pruefer=True,
                                    urkundennummer="1012-0402")
        freigeben(adm, gid, lang_id, "verwalten", bis=ende_lang)
        freigeben(adm, gid, kurz_id, "verwalten", bis=ende_kurz)

        def person_neu(i):
            return neues_konto(app, f"p{i}@example.org", name=f"Person {i} Platzhalter", mat_pruefer=True,
                               urkundennummer=f"1012-05{i:02d}")[1]

        # Anlegen: „Prüfer“ und „Materialwart und Prüfer“ mit dem eigenen Ende (bzw. früher) – Prüfen dauerhaft.
        for c, ende, i in ((lang, ende_lang, 1), (kurz, ende_kurz, 2)):
            for rolle, recht in (("pruefer", "lesen"), ("materialwart_pruefer", "verwalten")):
                uid = person_neu(i * 10 + len(rolle) % 10)
                daten, = js(["rolleAnlegen", rolle, ende])
                assert daten["pruefen_bis"] is None, daten
                r = c.post(FR.format(gid), json=dict(daten, user_id=uid))
                assert r.status_code == 201, (rolle, ende, r.get_json())
                g, p = _rechte(c, gid, uid)
                assert _kurz(g, p) == ((recht, ende), None), (rolle, _kurz(g, p))
                # Die Zeile bleibt für ihn änderbar und öffnet wieder in derselben Rolle (nichts ausgegraut).
                assert g["aenderbar"] and p["aenderbar"] and js(["rolleZu", g, p]) == [rolle], (g, p)
                gruende, = js(["rollenGruende", g, p, {"fest": False, "eigen": False, "qualifiziert": True,
                                                       "ohneZugang": False}])
                assert gruende == {}, gruende
                # Das Grundrecht nicht über das eigene Ende, nicht dauerhaft (Phase-2-Regel bleibt).
                for bis, text in ((tag(901 if c is lang else 81), "eigene Verwalterfreigabe"), (None, "Dauerhaft vergibt nur")):
                    daten, = js(["rolleAendern", rolle, bis, g, p])
                    r = c.put(PERSON.format(gid, uid), json=daten)
                    assert r.status_code == 403 and r.json["error"].startswith("„Grundrecht“: ") and text in r.json["error"], r.get_json()
                assert _kurz(*_rechte(c, gid, uid)) == ((recht, ende), None)

        # Der Fall aus dem Anlass: Führungskraft bis zum eigenen Ende (> 24 Monate) → „Prüfer“ mit diesem Datum.
        uid = person_neu(31)
        daten, = js(["rolleAnlegen", "fuehrungskraft", ende_lang])
        assert lang.post(FR.format(gid), json=dict(daten, user_id=uid)).status_code == 201
        g, p = _rechte(lang, gid, uid)
        daten, = js(["rolleAendern", "pruefer", g["bis"], g, p])               # der Dialog zeigt das gespeicherte Ende
        assert daten == {"grundrecht": {"recht": "lesen", "bis": ende_lang}, "pruefen": {"bis": None}}, daten
        r = lang.put(PERSON.format(gid, uid), json=daten)
        assert r.status_code == 200, r.get_json()
        assert _kurz(*_rechte(lang, gid, uid)) == (("lesen", ende_lang), None)
        # Befristetes Prüfen mit Grundrecht (Bestand, „Einzeln“) → „Prüfer“: wird dauerhaft.
        uid = person_neu(32)
        r = kurz.post(FR.format(gid), json={"user_id": uid, "grundrecht": "lesen", "grund_bis": tag(40), "pruefen": True,
                                            "pruefen_bis": tag(30)})
        assert r.status_code == 201, r.get_json()
        g, p = _rechte(kurz, gid, uid)
        assert js(["rolleZu", g, p]) == ["einzeln"]
        daten, = js(["rolleAendern", "pruefer", g["bis"], g, p])
        assert kurz.put(PERSON.format(gid, uid), json=daten).status_code == 200
        assert _kurz(*_rechte(kurz, gid, uid)) == (("lesen", tag(40)), None)
        # „Prüfer“ → „Externer Prüfer“: Das Grundrecht fällt (zuerst geschrieben) weg, die bis eben dauerhafte
        # Prüffreigabe ist für ihn änderbar (Stand vor der Anfrage) und bekommt das Datum.
        g, p = _rechte(kurz, gid, uid)
        daten, = js(["rolleAendern", "extern", tag(60), g, p])
        r = kurz.put(PERSON.format(gid, uid), json=daten)
        assert r.status_code == 200, r.get_json()
        assert _kurz(*_rechte(kurz, gid, uid)) == (None, tag(60))

        # Ohne Grundrecht kein dauerhaftes Prüfen – auch nicht vom befristeten Verwalter (400 wie für alle).
        uid = person_neu(33)
        for c in (lang, kurz):
            r = c.post(FR.format(gid), json={"user_id": uid, "pruefen": True, "pruefen_bis": None})
            assert r.status_code == 400 and "nur zusammen mit lesen oder verwalten" in r.json["error"], r.get_json()
            r = c.put(PERSON.format(gid, uid), json={"pruefen": {"bis": None}})
            assert r.status_code == 400 and r.json["error"].startswith("„Prüffreigabe“: Dauerhaft gibt es"), r.get_json()
        # Extern: höchstens 24 Monate (und nicht länger als das eigene Verwalten).
        zuviel = (_heute().fromisoformat(grenze) + timedelta(days=1)).isoformat()
        for daten in ({"user_id": uid, "pruefen": True, "pruefen_bis": zuviel},):
            r = lang.post(FR.format(gid), json=daten)
            assert r.status_code == 400 and "24 Monate" in r.json["error"], r.get_json()
        r = lang.put(PERSON.format(gid, uid), json={"pruefen": {"bis": zuviel}})
        assert r.status_code == 400 and "24 Monate" in r.json["error"], r.get_json()
        r = kurz.put(PERSON.format(gid, uid), json={"pruefen": {"bis": tag(81)}})
        assert r.status_code == 403 and "eigene Verwalterfreigabe" in r.json["error"], r.get_json()
        assert lang.put(PERSON.format(gid, uid), json={"pruefen": {"bis": grenze}}).status_code == 200
        assert _kurz(*_rechte(lang, gid, uid)) == (None, grenze)

        # „Nur innerhalb seiner Zeit“ (Nutzer 03.11.2026): Eine dauerhafte Prüffreigabe ändert ein befristeter Verwalter
        # nur, wenn das Grundrecht, das sie vor der Anfrage trug, nicht länger läuft als sein Verwalten.
        lager = ordner_neu(w, gid, "Lager")
        # (a) eigene Vergabe mit Grundrecht bis vor seinem Ende: kürzen und entziehen gehen, auch einzeln an der Zeile.
        for i, weg in ((34, "put"), (35, "delete")):
            uid = person_neu(i)
            daten, = js(["rolleAnlegen", "pruefer", tag(40)])
            assert kurz.post(FR.format(gid), json=dict(daten, user_id=uid)).status_code == 201
            g, p = _rechte(kurz, gid, uid)
            assert p["aenderbar"] and p["entziehbar"], p
            if weg == "put":
                assert kurz.put(PERSON.format(gid, uid), json={"pruefen": {"bis": tag(30)}}).status_code == 200
                assert kurz.put(PERSON.format(gid, uid), json={"pruefen": None}).status_code == 200
            else:
                assert kurz.delete(f"/api/material/freigaben/{p['id']}", headers=H).status_code == 200
            assert _kurz(*_rechte(kurz, gid, uid)) == (("lesen", tag(40)), "keine")
        # (b) dauerhaftes bzw. längeres Grundrecht hier (von der Verwaltung): nicht änderbar – Liste, PUT, Entziehen.
        # (c) geerbt: lesen dauerhaft an der Gliederung, dauerhaftes Prüfen am Lager – vergeben darf er es, danach
        # ändern nicht mehr.
        faelle = []
        for i, bis in ((36, None), (37, tag(200))):
            uid = person_neu(i)
            freigeben(adm, gid, uid, "lesen", bis=bis)
            r = adm.put(PERSON.format(gid, uid), json={"pruefen": {"bis": None}})
            assert r.status_code == 200, r.get_json()
            faelle.append((gid, uid))
        uid = person_neu(38)
        freigeben(adm, gid, uid, "lesen")
        r = kurz.post(FR.format(lager), json={"user_id": uid, "pruefen": True, "pruefen_bis": None})
        assert r.status_code == 201 and r.json["freigaben"][0]["bis"] is None, r.get_json()
        assert not r.json["freigaben"][0]["aenderbar"], r.get_json()
        faelle.append((lager, uid))
        for fid, uid in faelle:
            p = next(f for f in kurz.get(FR.format(fid)).json["direkt"] if f["konto"]["id"] == uid and f["recht"] == "pruefen")
            assert (p["bis"], p["aenderbar"], p["entziehbar"]) == (None, False, False), p
            gruende, = js(["rollenGruende", None, p, {"fest": True, "eigen": False, "qualifiziert": True, "ohneZugang": False}])
            assert set(gruende) == {"fuehrungskraft", "materialwart", "materialwart_pruefer", "pruefer", "extern"}, gruende
            for daten in ({"pruefen": {"bis": tag(30)}}, {"pruefen": None}, {"pruefen": {"bis": None}, "notiz": "x"}):
                r = kurz.put(PERSON.format(fid, uid), json=daten)
                assert r.status_code == 403 and r.json["error"].startswith("„Prüffreigabe“: Diese Freigabe reicht weiter"), (daten, r.get_json())
            r = kurz.delete(f"/api/material/freigaben/{p['id']}", headers=H)
            assert r.status_code == 403 and "reicht weiter als deine eigene" in r.json["error"], r.get_json()
            assert _rechte(adm, fid, uid)[1]["bis"] is None
        # Der dauerhafte Verwalter und die Material-Verwaltung ändern sie weiter.
        fid, uid = faelle[0]
        assert w.put(PERSON.format(fid, uid), json={"pruefen": {"bis": tag(30)}}).status_code == 200
        fid, uid = faelle[2]
        assert adm.put(PERSON.format(fid, uid), json={"pruefen": None}).status_code == 200
        # Grundrecht genau bis zu seinem Ende: änderbar.
        uid = person_neu(39)
        freigeben(adm, gid, uid, "lesen", bis=ende_kurz)
        assert kurz.put(PERSON.format(gid, uid), json={"pruefen": {"bis": None}}).status_code == 200
        assert _rechte(kurz, gid, uid)[1]["aenderbar"]
        assert kurz.put(PERSON.format(gid, uid), json={"pruefen": None}).status_code == 200

        # Die eigene Zeile bleibt, wie sie war: befristetes eigenes Prüfen nicht dauerhaft, kein neues eigenes Prüfen.
        freigeben(adm, gid, kurz_id, "pruefen", bis=tag(30))
        g, p = _rechte(kurz, gid, kurz_id)
        assert g["eigen"] and p["bis"] == tag(30)
        r = kurz.put(PERSON.format(gid, kurz_id), json={"pruefen": {"bis": None}})
        assert r.status_code == 403 and r.json["error"] == "„Prüffreigabe“: Deine eigene Freigabe kannst du nur " \
            "verkürzen, herabsetzen oder entziehen.", r.get_json()
        assert _rechte(kurz, gid, kurz_id)[1]["bis"] == tag(30)
        r = lang.put(PERSON.format(gid, lang_id), json={"pruefen": {"bis": None}})
        assert r.status_code == 403 and r.json["error"].startswith("„Prüffreigabe“: Dir selbst"), r.get_json()
    print("Prüfen folgt dem Grundrecht bestanden.")


# --- 4. Personensuche und „Meine Freigaben“ -------------------------------------------------------------------------------


# Herkunft: test_material_freigaben.py.


def test_nutzersuche():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gliederung(adm)
        for n in range(25):
            assert adm.post("/api/admin/users", json={"email": f"tp{n}@example.org", "password": "passwort1",
                                                      "name": f"Testperson {n:02d}", "gliederung": "OG Test"}).status_code == 201
        inaktiv = adm.post("/api/admin/users", json={"email": "ti@example.org", "password": "passwort1",
                                                     "name": "Testperson Inaktiv"}).json["user"]["id"]
        assert adm.put(f"/api/admin/users/{inaktiv}", json={"active": False}).status_code == 200
        adm.post("/api/admin/users", json={"email": "Testperson@example.org", "password": "passwort1",
                                           "rechte": {"material": 0}})                                     # ohne Namen
        neues_konto(app, "joerg@example.org", name="Jörg Prüfmann", mat_pruefer=True, urkundennummer="1012-7001")

        r = w.get("/api/material/nutzer", query_string={"q": "Testperson"})
        assert r.status_code == 200 and len(r.json["nutzer"]) == 20 and r.json["mehr"], r.get_json()
        assert all(set(x) == {"id", "name", "gliederung", "qualifiziert", "grundrecht_ueberall"} for x in r.json["nutzer"])
        assert "@" not in r.get_data(as_text=True) and "Inaktiv" not in r.get_data(as_text=True)
        assert r.json["nutzer"][0] == {"id": r.json["nutzer"][0]["id"], "name": "Testperson 00", "gliederung": "OG Test",
                                       "qualifiziert": False, "grundrecht_ueberall": False}
        r = w.get("/api/material/nutzer", query_string={"q": "person 2"})
        assert [x["name"] for x in r.json["nutzer"]] == [f"Testperson {n}" for n in range(20, 25)] and not r.json["mehr"]
        # Groß und klein egal, auch bei Umlauten; qualifiziert sagt, ob Prüfvorlagen gehen. Keine Urkundennummer.
        r = w.get("/api/material/nutzer", query_string={"q": "PRÜFM"})
        assert [(x["name"], x["qualifiziert"]) for x in r.json["nutzer"]] == [("Jörg Prüfmann", True)], r.get_json()
        assert "1012-7001" not in r.get_data(as_text=True)
        # Die Material-Verwaltung (Plattform-Verwaltung eingeschlossen) hat das Grundrecht überall – der Reiter bietet
        # ihr beim Prüfen „dauerhaft“ auch ohne lesen oder verwalten an, wie der Dienst es annimmt (grundrecht_an).
        r = w.get("/api/material/nutzer", query_string={"q": "Plattform-Verwaltung"})
        assert [(x["name"], x["grundrecht_ueberall"]) for x in r.json["nutzer"]] == [("Plattform-Verwaltung", True)], r.get_json()
        r = w.get("/api/material/nutzer", query_string={"q": "katalog"})
        assert [(x["name"], x["grundrecht_ueberall"]) for x in r.json["nutzer"]] == [("katalog", True)], r.get_json()
        # Unter 3 Zeichen 400; Führungskraft 403; Material-Verwaltung und Plattform-Verwaltung dürfen; ohne Anmeldung 401.
        for q in ("Te", " T ", "", None):
            r = w.get("/api/material/nutzer", query_string={"q": q} if q is not None else None)
            assert r.status_code == 400 and "3 Zeichen" in r.json["error"], (q, r.get_json())
        assert k["fuehrung"].get("/api/material/nutzer", query_string={"q": "Test"}).status_code == 403
        assert k["katalog"].get("/api/material/nutzer", query_string={"q": "Test"}).status_code == 200
        assert adm.get("/api/material/nutzer", query_string={"q": "Test"}).status_code == 200
        assert app.test_client().get("/api/material/nutzer", query_string={"q": "Test"}).status_code == 401

        # Zweck: Für Freigaben (Vorgabe) nur Konten mit Zugang zum Modul, für die Zuordnung alle aktiven mit Namen.
        stufenlos = neues_konto(app, "tp-ohne@example.org", name="Testperson ohne Stufe", stufe=0)[1]
        haekchen = neues_konto(app, "tp-haken@example.org", name="Testperson Häkchen", stufe=0, mat_pruefer=True,
                               urkundennummer="1012-7002")[1]
        for zweck in (None, "freigabe"):
            q = {"q": "Testperson", **({"zweck": zweck} if zweck else {})}
            namen = {x["name"] for x in w.get("/api/material/nutzer", query_string=dict(q, q="ohne Stufe")).json["nutzer"]}
            assert namen == set(), (zweck, namen)
            assert w.get("/api/material/nutzer", query_string=dict(q, q="Häkchen")).json["nutzer"] == []
        r = w.get("/api/material/nutzer", query_string={"q": "ohne Stufe", "zweck": "zuordnung"})
        assert [x["id"] for x in r.json["nutzer"]] == [stufenlos], r.get_json()
        # Das Häkchen ohne Stufe wirkt nicht: nicht qualifiziert.
        r = w.get("/api/material/nutzer", query_string={"q": "Häkchen", "zweck": "zuordnung"})
        assert [(x["id"], x["qualifiziert"]) for x in r.json["nutzer"]] == [(haekchen, False)], r.get_json()
        assert w.get("/api/material/nutzer", query_string={"q": "Testperson", "zweck": "irgendwas"}).status_code == 400

        # Der Kontoverweis löst sich zum Namen auf – ohne Namen „(ohne Namen)“, nie zur E-Mail.
        ohne = adm.post("/api/admin/users", json={"email": "ohne@example.org", "password": "passwort1",
                                                  "rechte": {"material": 0}}).json["user"]["id"]
        with app.app_context():
            from app.material.services import journal as mj
            assert mj.konto_name(mj.konto_ref(ohne)["ref"]) == "(ohne Namen)"
            assert mj.konto_name(mj.konto_ref(k["wart_id"])["ref"]) == "wart"
            assert mj.konto_name("0" * 32) == "(gelöschtes Konto)"
    print("Nutzersuche bestanden.")


# Herkunft: test_material_stufen.py.


def test_personensuche_zweck():
    """Ein aktives Konto mit Namen, aber ohne Stufe: Freigabe erteilen 409 mit Klartext (und die Suche für Freigaben
    findet es nicht), einen Artikel zuordnen geht (Personen mit PSA brauchen keinen Modulzugang)."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        ids = katalog_grund(adm)
        gid, _ = gliederung(adm)
        art = neuer_artikel(w, ids["hms"], gid, serial_no="PS-0001")["id"]
        _, uid = neues_konto(app, "psa@example.org", name="Psa Träger", stufe=0)
        r = w.post(f"/api/material/ordner/{gid}/freigaben", json={"user_id": uid, "grundrecht": "lesen"})
        assert r.status_code == 409 and "keinen Zugang zur Materialablage" in r.json["error"], r.get_json()
        assert not zeilen(app, "SELECT 1 FROM mat_folder_grant WHERE user_id = ?", (uid,))
        for zweck, gefunden in ((None, []), ("freigabe", []), ("zuordnung", [uid])):
            q = {"q": "Träger", **({"zweck": zweck} if zweck else {})}
            assert [x["id"] for x in w.get("/api/material/nutzer", query_string=q).json["nutzer"]] == gefunden, zweck
        r = w.put(ZU.format(art), json={"user_id": uid})
        assert r.status_code == 200, r.get_json()
        # Ein Mitglied findet die Suche für beides, und erteilen geht.
        _, mg = neues_konto(app, "mitglied@example.org", name="Mitglied Träger")
        assert [x["id"] for x in w.get("/api/material/nutzer", query_string={"q": "Mitglied Tr"}).json["nutzer"]] == [mg]
        assert w.post(f"/api/material/ordner/{gid}/freigaben", json={"user_id": mg, "grundrecht": "lesen"}).status_code == 201
    print("Personensuche je Zweck bestanden.")


# Herkunft: test_material_freigaben.py.


def test_meine_ohne_zugang():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm = k["adm"]
        gid, _ = gliederung(adm)
        r = k["nutzer"].get("/api/material/freigaben/meine")
        assert r.status_code == 200 and r.json == {"freigaben": [], "alles": False, "qualifiziert": False,
                                                   "zugang": False}, r.get_json()
        assert app.test_client().get("/api/material/freigaben/meine").status_code == 401
        # Eine vor 100 Tagen abgelaufene Freigabe steht da (mit dem Verwalter, der verlängern kann), eine vor 400 nicht.
        freigeben(adm, gid, k["nutzer_id"], "lesen", bis=tag(-100))
        lager = ordner_neu(k["wart"], gid, "Lager")
        freigeben(adm, lager, k["nutzer_id"], "pruefen", bis=tag(-400))
        assert k["nutzer"].get("/api/material/start").status_code == 403
        m = k["nutzer"].get("/api/material/freigaben/meine").json["freigaben"]
        assert [(x["ordner"]["id"], x["gueltig"], x["bis"], x["verwalter"], x["wirkt_nicht"]) for x in m] == [
            (gid, False, tag(-100), ["wart"], None)], m
        # Eine gültige Freigabe ohne Stufe im Modul wirkt nicht – und sagt warum.
        freigeben(adm, lager, k["nutzer_id"], "lesen")
        assert k["nutzer"].get("/api/material/start").status_code == 403
        x = [x for x in k["nutzer"].get("/api/material/freigaben/meine").json["freigaben"] if x["gueltig"]][0]
        assert (x["wirkt"], x["wirkt_nicht"]) == (False, "kein Zugang zur Materialablage"), x
        z = [f for f in adm.get("/api/material/freigaben", query_string={"user_id": k["nutzer_id"]}).json["freigaben"]
             if f["gueltig"]][0]
        assert (z["wirkt"], z["wirkt_nicht"], z["konto"]["zugang"]) == (False, "kein Zugang zur Materialablage", False), z
        sql(app, "DELETE FROM mat_folder_grant WHERE folder_id = ? AND user_id = ? AND permission = 'lesen'",
            (lager, k["nutzer_id"]))
        # Höchstens drei Verwalter, nach Namen.
        for n in "bcde":
            freigeben(adm, gid, neues_konto(app, f"w{n}@example.org", name=f"Verwalter {n}")[1], "verwalten")
        assert k["nutzer"].get("/api/material/freigaben/meine").json["freigaben"][0]["verwalter"] == [
            "Verwalter b", "Verwalter c", "Verwalter d"]
        assert adm.get("/api/material/freigaben/meine").json["alles"]
        assert k["katalog"].get("/api/material/freigaben/meine").json["alles"]          # Material-Verwaltung
        assert not k["wart"].get("/api/material/freigaben/meine").json["alles"]
    print("Meine Freigaben ohne Modulzugang bestanden.")


# --- 5. Nutzerverwaltung ----------------------------------------------------------------------------------------------------


# Herkunft: test_material_freigaben.py.


def test_nutzerverwaltung():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm = k["adm"]
        gid, _ = gliederung(adm)
        # Freigaben eines Kontos: nur die Verwaltung; unbekannt 404, Unsinn 400.
        r = adm.get("/api/material/freigaben", query_string={"user_id": k["pruefer_id"]})
        assert r.status_code == 200 and sorted(f["recht"] for f in r.json["freigaben"]) == ["lesen", "pruefen"], r.get_json()
        assert all("notiz" in f and f["aenderbar"] for f in r.json["freigaben"])
        assert adm.get("/api/material/freigaben", query_string={"user_id": 999999}).status_code == 404
        assert adm.get("/api/material/freigaben", query_string={"user_id": "x"}).status_code == 400
        assert adm.get("/api/material/freigaben").status_code == 400
        for c in (k["wart"], k["fuehrung"], k["nutzer"]):
            assert c.get("/api/material/freigaben", query_string={"user_id": k["pruefer_id"]}).status_code == 403
        # Ein Konto aus Phase 1 – Migration und vergeben von „Migration“ (kein Konto).
        sql(app, "UPDATE users SET recht_material = 1 WHERE id = ?", (k["nutzer_id"],))
        z = freigeben(adm, gid, k["nutzer_id"], "lesen")
        sql(app, "UPDATE mat_folder_grant SET granted_by = NULL WHERE id = ?", (z,))
        sql(app, "INSERT INTO mat_audit (entity, entity_id, user_id, user_name, action, after_json, created_at) VALUES "
                 "('folder', ?, NULL, 'Migration Schritt 8', 'freigabe_erteilt', ?, '2026-10-18T00:00:00+00:00')",
            (gid, json.dumps({"freigabe": z, "recht": "lesen"})))
        assert adm.get("/api/material/freigaben", query_string={"user_id": k["nutzer_id"]}).json["freigaben"][0][
            "vergeben_von"] == "Migration"

        # list_users: Zahl gültiger Freigaben; Material ist die gespeicherte Stufe (die Plattform-Verwaltung hat 3).
        sql(app, "UPDATE mat_folder_grant SET valid_until = ? WHERE id = ?", (tag(-1), z))
        nutzer = {u["id"]: u for u in adm.get("/api/admin/users").json["users"]}
        assert (nutzer[k["nutzer_id"]]["mat_freigaben"], nutzer[k["nutzer_id"]]["rechte"]["material"]) == (0, 1)
        assert (nutzer[k["pruefer_id"]]["mat_freigaben"], nutzer[k["pruefer_id"]]["rechte"]["material"]) == (2, 1)
        assert (nutzer[k["wart_id"]]["mat_freigaben"], nutzer[k["wart_id"]]["rechte"]["material"]) == (1, 1)
        assert nutzer[k["katalog_id"]]["rechte"]["material"] == 3 and nutzer[adm_id(adm)]["rechte"]["material"] == 3
        assert all("mat_stufe_alt" not in u and "mat_katalog" not in u for u in nutzer.values())

        # Material wie jedes Modul: 0/1/3 wird gespeichert und gelesen – beim Anlegen wie beim Ändern; Unsinn und die
        # Stufe Redakteur (2, gibt es hier nicht) 400; Verwaltung zieht auf 3 (Schritt 33).
        r = adm.post("/api/admin/users", json={"email": "neu@example.org", "password": "passwort1", "name": "Neu Test",
                                               "rechte": {"material": 3, "wiki": 3}})
        assert r.status_code == 201 and r.json["user"]["rechte"]["material"] == 3 and r.json["user"]["rechte"]["wiki"] == 3
        neu = r.json["user"]["id"]
        stufe = lambda: zeilen(app, "SELECT recht_material FROM users WHERE id = ?", (neu,))[0]["recht_material"]  # noqa: E731
        assert stufe() == 3
        assert adm.put(f"/api/admin/users/{neu}", json={"rechte": {"material": 1}}).status_code == 200 and stufe() == 1
        assert adm.put(f"/api/admin/users/{neu}", json={"rechte": {"material": "Unsinn"}}).status_code == 400
        assert adm.put(f"/api/admin/users/{neu}", json={"rechte": {"material": 2}}).status_code == 400 and stufe() == 1
        assert adm.put(f"/api/admin/users/{neu}", json={"rechte": {"verwaltung": 3}}).status_code == 200 and stufe() == 3
        # Die Plattform-Verwaltung wieder weg: Material bleibt auf Verwaltung, bis es jemand einzeln senkt.
        assert adm.put(f"/api/admin/users/{neu}", json={"rechte": {"verwaltung": 0}}).status_code == 200 and stufe() == 3
        assert adm.put(f"/api/admin/users/{neu}", json={"rechte": {"material": 1}}).status_code == 200 and stufe() == 1

        # Der Rolleneintrag beim Anlegen trägt keine E-Mail – und die Stufe.
        r = adm.post("/api/admin/users", json={"email": "rolle@example.org", "password": "passwort1", "name": "Rolle Test",
                                               "mat_pruefer": True})
        assert r.status_code == 201, r.get_json()
        e = zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'user' AND entity_id = ?", (r.json["user"]["id"],))
        assert len(e) == 1 and e[0]["action"] == "rollen" and "@" not in e[0]["after_json"], e
        assert json.loads(e[0]["after_json"]) == {"mat_pruefer": 1, "recht_material": 1}
        # Stufe und Häkchen nur mit Namen – beim Anlegen und wenn eines dazukommt oder der Name verschwindet.
        for wunsch in ({"mat_pruefer": True, "rechte": {"material": 0}}, {"rechte": {"material": 1}},
                       {"rechte": {"material": 3}}, {}):
            r = adm.post("/api/admin/users", json=dict({"email": "x@example.org", "password": "passwort1"}, **wunsch))
            assert r.status_code == 400 and "Erst einen Namen eintragen" in r.json["error"], (wunsch, r.get_json())
        # Das Häkchen „Produktkatalogpfleger“ gibt es nicht mehr – auch nicht beim Anlegen.
        r = adm.post("/api/admin/users", json={"email": "x@example.org", "password": "passwort1", "name": "X",
                                               "mat_katalog": False})
        assert r.status_code == 400 and "Produktkatalogpfleger" in r.json["error"], r.get_json()
        ohne = adm.post("/api/admin/users", json={"email": "ohne@example.org", "password": "passwort1",
                                                  "rechte": {"material": 0}}).json["user"]["id"]
        for wunsch in ({"mat_pruefer": True}, {"rechte": {"material": 1}}):
            r = adm.put(f"/api/admin/users/{ohne}", json=wunsch)
            assert r.status_code == 400 and "Erst einen Namen eintragen" in r.json["error"], (wunsch, r.get_json())
        assert adm.put(f"/api/admin/users/{ohne}", json={"rechte": {"material": 1}, "name": "Jetzt mit Namen"}).status_code == 200
        r = adm.put(f"/api/admin/users/{k['pruefer_id']}", json={"name": ""})
        assert r.status_code == 400 and "Erst einen Namen eintragen" in r.json["error"], r.get_json()
        # Plattform-Verwaltung ohne Namen geht (sie hat Material von selbst, die Stufe bringt dort nichts Neues).
        assert adm.put(f"/api/admin/users/{ohne}", json={"name": "", "rechte": {"material": 0}}).status_code == 200
        assert adm.put(f"/api/admin/users/{ohne}", json={"rechte": {"verwaltung": 3}}).status_code == 200
        assert adm.put(f"/api/admin/users/{ohne}", json={"rechte": {"verwaltung": 0}}).status_code == 200
        # Ein namenloses Konto mit Stufe und Häkchen aus der Zeit davor bleibt bearbeitbar – etwa um beides zu nehmen.
        sql(app, "UPDATE users SET name = '', mat_pruefer = 1, recht_material = 1 WHERE id = ?", (neu,))
        assert adm.put(f"/api/admin/users/{neu}", json={"phone": "0000"}).status_code == 200
        assert adm.put(f"/api/admin/users/{neu}", json={"name": "", "mat_pruefer": True,
                                                        "rechte": {"material": 1}}).status_code == 200   # wie der Dialog
        assert adm.put(f"/api/admin/users/{neu}", json={"rechte": {"material": 3}}).status_code == 400
        assert adm.put(f"/api/admin/users/{neu}", json={"mat_pruefer": False, "rechte": {"material": 0}}).status_code == 200
    print("Nutzerverwaltung bestanden.")


def test_list_users_abfragen():
    """list_users: die Zahl der Abfragen hängt nicht an der Zahl der Konten (gruppierte Abfrage für die Freigaben), und
    die Stufe Material ist die gespeicherte (die Plattform-Verwaltung hat 3)."""
    from app import db as db_mod
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm = k["adm"]
        gid, _ = gliederung(adm)
        abfragen = []
        alt = db_mod.get_db

        def mit_zaehler():
            conn = alt()
            conn.set_trace_callback(abfragen.append)
            return conn

        def zaehlen():
            del abfragen[:]
            db_mod.get_db = mit_zaehler
            try:
                r = adm.get("/api/admin/users")
            finally:
                db_mod.get_db = alt
            assert r.status_code == 200
            return len(abfragen), r.json["users"]

        def konten(von, bis):
            for n in range(von, bis):
                uid = adm.post("/api/admin/users", json={"email": f"k{n}@example.org", "password": "passwort1",
                                                         "name": f"Konto {n}", "rechte": {"material": (0, 1, 3)[n % 3]}}).json["user"]["id"]
                if n % 2:
                    freigeben(adm, gid, uid, "verwalten" if n % 4 == 1 else "lesen")
        konten(0, 10)
        wenige, _ = zaehlen()
        konten(10, 50)
        viele, users = zaehlen()
        assert len(users) >= 55 and viele == wenige, (wenige, viele)
        with app.app_context():
            from app import db
            for u in users:
                r = db.query("SELECT recht_material, recht_verwaltung FROM users WHERE id = ?", (u["id"],), one=True)
                assert u["rechte"]["material"] == (3 if r["recht_verwaltung"] == 3 else r["recht_material"]), u
    print("list_users: Abfragezahl bestanden.")


def test_liste_abfragen():
    """GET /ordner/<fid>/freigaben: Die Zahl der Abfragen hängt nicht an der Länge des Verlaufs – die Namen hinter den
    Kontoverweisen kommen mit einer Abfrage (journal.konto_namen), nicht je Eintrag."""
    from app import db as db_mod
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, w = k["adm"], k["wart"]
        gid, _ = gliederung(adm)
        lager = ordner_neu(w, gid, "Lager")
        konten = [neues_konto(app, f"helfer{n}@example.org", name=f"Helfer {n}")[1] for n in range(6)]
        abfragen = []
        alt = db_mod.get_db

        def mit_zaehler():
            conn = alt()
            conn.set_trace_callback(abfragen.append)
            return conn

        def zaehlen():
            del abfragen[:]
            db_mod.get_db = mit_zaehler
            try:
                r = w.get(FR.format(lager))
            finally:
                db_mod.get_db = alt
            assert r.status_code == 200, r.get_json()
            return len(abfragen), r.json["verlauf"]

        assert erteilen(w, lager, user_id=konten[0], grundrecht="lesen").status_code == 201
        wenige, verlauf = zaehlen()
        assert len(verlauf) == 1
        for runde in range(4):
            for uid in konten:
                assert erteilen(w, lager, user_id=uid, grundrecht="lesen", grund_bis=tag(10 + runde)).status_code == 201
        viele, verlauf = zaehlen()
        assert len(verlauf) == 25 and {v["konto"] for v in verlauf} == {f"Helfer {n}" for n in range(6)}, verlauf
        assert viele == wenige, (wenige, viele)
        # Dieselben Namen wie konto_name – auch für unbekannte Verweise und Konten ohne Namen.
        sql(app, "UPDATE users SET name = '' WHERE id = ?", (konten[1],))
        with app.app_context():
            from app.material.services import journal as jn
            refs = [ref(app, uid) for uid in konten[:3]] + ["0" * 32]
            assert jn.konto_namen(refs + [None, ""]) == {r: jn.konto_name(r) for r in refs}
            assert jn.konto_namen(refs)["0" * 32] == "(gelöschtes Konto)" and jn.konto_namen(refs)[refs[1]] == "(ohne Namen)"
    print("Freigabenliste: Abfragezahl bestanden.")


# Herkunft: test_material_stufen.py (Entscheidung des Betreibers vom 18.10.2026); die Rückfrage in der Oberfläche misst
# test_mat_bestand_browser.py (Abschnitt „Freigaben“).


def test_letzter_materialwart():
    """Feld „letzter_materialwart“ von GET /api/admin/users/<uid>/material-folgen (Entscheidung des Betreibers vom
    18.10.2026: Die Nutzerverwaltung fragt nach, bevor sie den einzigen Materialwart einer Gliederung auf Material „–“
    stellt oder deaktiviert; der Dialog „Löschen“ nennt es). Darin stehen die Gliederungen, deren einziger wirksamer
    Verwalter das Konto heute ist – mit verwalten an der Gliederung oder geerbt von oben, auch eine verschachtelte. Nicht
    mitgezählt: die Material-Verwaltung, ein Mitverwalter mit abgelaufener Freigabe, ein deaktivierter und einer ohne
    Stufe. Eine eigene abgelaufene Freigabe oder eine nur unterhalb der Gliederung macht niemanden zum Materialwart. Nur
    die Plattform-Verwaltung liest das Feld; gesperrt wird nichts."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, wart_id = k["adm"], k["wart_id"]
        gid, _ = gliederung(adm)                                    # der Materialwart verwaltet dort (Grundrecht)
        ot = ordner_neu(adm, gid, "OT Nord", kind="gliederung")     # verschachtelt: verwaltet geerbt von oben
        lager = ordner_neu(adm, gid, "Lager")
        nachbar, _ = gliederung(adm, "OG Nachbarstadt", standard=False)
        gestern = _heute() - timedelta(days=1)

        def folgen(uid):
            r = adm.get(f"/api/admin/users/{uid}/material-folgen")
            assert r.status_code == 200, r.get_json()
            assert set(r.json) == {"freigaben", "zuordnungen", "entwuerfe", "pruefungen", "maengel", "antraege",
                                   "letzter_materialwart"}, r.json
            return [(x["id"], x["name"], x["pfad"]) for x in r.json["letzter_materialwart"]]

        beide = [(gid, "OG Musterstadt", "OG Musterstadt"), (ot, "OT Nord", "OG Musterstadt / OT Nord")]
        assert folgen(wart_id) == beide
        assert folgen(k["fuehrung_id"]) == [] and folgen(k["nutzer_id"]) == []
        # Die Material-Verwaltung zählt nicht als Materialwart – weder neben ihm noch selbst.
        freigeben(adm, gid, k["katalog_id"], "verwalten")
        assert folgen(wart_id) == beide and folgen(k["katalog_id"]) == []
        # Eine Mitverwalterin mit abgelaufener Freigabe zählt nicht; verwaltet sie die verschachtelte Gliederung gültig,
        # hat die zwei Materialwarte, die obere weiter einen.
        _, zweit = neues_konto(app, "zweit@example.org", name="Zweite Verwalterin")
        freigeben(adm, gid, zweit, "verwalten", bis=gestern)
        assert folgen(wart_id) == beide and folgen(zweit) == []
        freigeben(adm, ot, zweit, "verwalten")
        assert folgen(wart_id) == beide[:1] and folgen(zweit) == []
        # Verwalten nur unterhalb der Gliederung (Lager) macht niemanden zu ihrem Materialwart.
        _, lagerwart = neues_konto(app, "lagerwart@example.org", name="Lagerwart")
        freigeben(adm, lager, lagerwart, "verwalten")
        assert folgen(lagerwart) == [] and folgen(wart_id) == beide[:1]
        # Zwei wirksame Materialwarte an der Gliederung: keiner ist der einzige.
        freigeben(adm, gid, zweit, "verwalten")
        assert folgen(wart_id) == [] and folgen(zweit) == []
        # Deaktiviert zählt die Mitverwalterin nicht, ohne Stufe auch nicht.
        assert adm.put(f"/api/admin/users/{zweit}", json={"active": False}).status_code == 200
        assert folgen(wart_id) == beide and folgen(zweit) == []
        assert adm.put(f"/api/admin/users/{zweit}", json={"active": True}).status_code == 200
        assert folgen(wart_id) == []
        assert adm.put(f"/api/admin/users/{zweit}", json={"rechte": {"material": 0}}).status_code == 200
        assert folgen(wart_id) == beide
        # Die eigene abgelaufene Freigabe an einer Gliederung ohne Verwalter zählt nicht.
        freigeben(adm, nachbar, wart_id, "verwalten", bis=gestern)
        assert folgen(wart_id) == beide
        # Nur die Plattform-Verwaltung liest das – die Material-Verwaltung und der Materialwart selbst nicht.
        for c in (k["katalog"], k["wart"], k["fuehrung"]):
            assert c.get(f"/api/admin/users/{wart_id}/material-folgen").status_code == 403
        # Nur eine Warnung: Material „–“ und Deaktivieren speichern trotzdem; danach ist er kein Materialwart mehr.
        assert adm.put(f"/api/admin/users/{wart_id}", json={"rechte": {"material": 0}}).status_code == 200
        assert folgen(wart_id) == []
        with app.app_context():
            from app.material.services import rechte
            assert rechte.verwalter_von(gid) == [] and rechte.verwalter_von(ot) == []
        assert adm.put(f"/api/admin/users/{wart_id}", json={"rechte": {"material": 1}}).status_code == 200
        assert folgen(wart_id) == beide
        assert adm.put(f"/api/admin/users/{wart_id}", json={"active": False}).status_code == 200
        assert folgen(wart_id) == []
    print("Letzter Materialwart bestanden.")


# Herkunft: test_material_feinschliff.py::test_e3_verlauf_des_kontos (Verlauf des Kontos, E3 A); das Aufklappen in der
# Nutzerverwaltung misst test_mat_bestand_browser.py (Abschnitt „Freigaben“).


def test_e3_verlauf_des_kontos():
    """E3 A: GET /api/admin/users/<id>/journal – nur die Plattform-Verwaltung; die letzten 50 Einträge am Konto, mit
    Namen statt E-Mail, die Unterschrift nur als „hinterlegt“; Einträge eines gelöschten Vorgängers mit derselben
    Kennung bleiben draußen."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        uid = k["pruefer_id"]
        url = f"/api/admin/users/{uid}/journal"
        assert app.test_client().get(url).status_code == 401
        for wer in ("wart", "katalog", "pruefer", "nutzer"):              # Mitglied, Material-Verwaltung, ohne Stufe
            assert k[wer].get(url).status_code == 403, wer
        assert k["adm"].get("/api/admin/users/999999/journal").status_code == 404
        # Urkundennummer ändern (Verwaltung), Unterschrift neu (Profil) – beides steht im Journal am Konto.
        assert k["adm"].put(f"/api/admin/users/{uid}", json={"urkundennummer": "Platzhalter-2"}).status_code == 200
        assert k["pruefer"].put("/api/material/unterschrift", json={"bild": unterschrift_daten("U")}).status_code == 200
        r = k["adm"].get(url)
        assert r.status_code == 200, r.get_json()
        d = r.json
        assert d["max"] == 50
        aktionen = [z["aktion"] for z in d["eintraege"]]
        assert aktionen[0] == "Unterschrift geändert" and "Rollen" in aktionen, aktionen
        unterschrift = d["eintraege"][0]["felder"]
        assert unterschrift == [{"feld": "Unterschrift", "vorher": "hinterlegt", "nachher": "hinterlegt",
                                 "nur_nachher": False}], unterschrift
        text = r.get_data(as_text=True)
        assert "data:image" not in text and "pruefer@example.org" not in text and "admin@example.org" not in text
        assert "Platzhalter-2" in text and all(z["von"] and "@" not in z["von"] for z in d["eintraege"]), d
        # Höchstens 50, neueste zuerst.
        with app.app_context():
            from app import db
            with db.transaction():
                for i in range(60):
                    db.execute("INSERT INTO mat_audit (entity, entity_id, user_id, user_name, action, before_json, "
                               "after_json, created_at) VALUES ('user', ?, NULL, 'System', 'urkundennummer', ?, ?, ?)",
                               (uid, '{"urkundennummer": ""}', f'{{"urkundennummer": "P-{i}"}}', db.now()))
        d = k["adm"].get(url).json
        assert len(d["eintraege"]) == 50 and "P-59" in str(d["eintraege"][0]), d["eintraege"][0]
        # Ein Eintrag eines Vorgängers mit derselben Kennung (vor der Anlage des Kontos) – gehört nicht dazu.
        _, nid = neues_konto(app, "nachfolger@example.org", name="Nachfolger Platzhalter")
        with app.app_context():
            from app import db
            with db.transaction():
                db.execute("INSERT INTO mat_audit (entity, entity_id, user_id, user_name, action, before_json, "
                           "after_json, created_at) VALUES ('user', ?, NULL, 'System', 'urkundennummer', NULL, ?, ?)",
                           (nid, '{"urkundennummer": "VORGAENGER"}', "2000-01-01T00:00:00+00:00"))
        d = k["adm"].get(f"/api/admin/users/{nid}/journal").json
        assert "VORGAENGER" not in str(d), d
        # Dieselbe Kennung in derselben Sekunde (Sicherheitsprüfung, Befund 1): Löschen setzt einen Grenzstein
        # „geloescht“ am Konto, der Nachfolger sieht nichts davor – unabhängig von der Uhr. Ebenso eine abgelehnte Anfrage.
        from app.material.services import journal as mat_journal
        for weg in ("loeschen", "ablehnen"):
            adm = k["adm"]
            if weg == "loeschen":
                r = adm.post("/api/admin/users", json={"email": f"vorg-{weg}@example.org", "password": "passwort1",
                                                       "name": "Vorgänger Platzhalter", "mat_pruefer": True,
                                                       "urkundennummer": "VORG-1"})
                alt_id = r.json["user"]["id"]
                assert adm.delete(f"/api/admin/users/{alt_id}", headers=H).status_code == 200
            else:
                c = app.test_client()
                c.post("/api/auth/register", json={"email": f"vorg-{weg}@example.org", "password": "passwort1",
                                                   "name": "Anfrage Platzhalter", "gliederung": "OG Platzhalter"})
                alt_id = [u for u in adm.get("/api/admin/users").json["users"] if u["email"] == f"vorg-{weg}@example.org"][0]["id"]
                assert adm.put(f"/api/admin/users/{alt_id}", json={"mat_pruefer": True, "urkundennummer": "VORG-2"}).status_code == 200
                assert adm.post(f"/api/admin/users/{alt_id}/reject", json={}).status_code == 200
            r = adm.post("/api/admin/users", json={"email": f"nach-{weg}@example.org", "password": "passwort1",
                                                   "name": "Nachfolger Platzhalter"})
            neu_id = r.json["user"]["id"]
            assert neu_id == alt_id, (neu_id, alt_id)                    # dieselbe Kennung wird neu vergeben
            with app.app_context():
                from app import db
                # Der Schnitt hängt an der Journalkennung, nicht an der Uhr: journal.lesen allein lässt den Vorgänger weg.
                assert "VORG" not in str(mat_journal.lesen([("user", neu_id)]))
                # Anlage des Nachfolgers „vor“ allen Einträgen – so ließe der Zeitvergleich allein den Vorgänger durch.
                with db.transaction():
                    db.execute("UPDATE users SET created_at = '2000-01-01T00:00:00+00:00' WHERE id = ?", (neu_id,))
            d = adm.get(f"/api/admin/users/{neu_id}/journal").json
            assert "VORG" not in str(d) and d["eintraege"], (weg, d)
    # Oberfläche (eingeklappt im Dialog „Bearbeiten“ mit „i“, geladen erst beim Aufklappen): test_mat_bestand_browser.py.
    print("E3 A bestanden.")



if __name__ == "__main__":
    test_rollen()
    test_migration_9_10()
    test_migration_produktion()
    test_ohne_stufe_rundum()
    test_mitglied_und_material_verwaltung()
    test_haekchen_ohne_stufe()
    test_namenlos_startseite()
    test_meldung_ohne_stufe()
    test_mail_meldung()
    test_vorgabe_neue_konten()
    test_erteilen_aendern_entziehen()
    test_vorlagen_eine_transaktion()
    test_grenzen()
    test_uebernahme_schutz()
    test_eigene_laenger_als_verwalten()
    test_notiz_geerbt_und_meine()
    test_listen_und_verlaengern()
    test_dauerhaft_pruefen()
    test_entziehen_offene_entwuerfe()
    test_ordner_loeschen_journal()
    test_ruhende_freigabe_nicht_hochstufen()
    test_verwalter_ohne_stufe()
    test_person_setzen()
    test_person_setzen_alles_oder_nichts()
    test_person_setzen_rechte()
    test_person_setzen_entwuerfe_und_erinnerung()
    test_rollen_zuordnung_und_gruende()
    test_rolle_als_anfrage()
    test_gueltigkeit_ohne_vorbelegung()
    test_rollen_gegen_die_schnittstelle()
    test_pruefen_folgt_dem_grundrecht()
    test_nutzersuche()
    test_personensuche_zweck()
    test_meine_ohne_zugang()
    test_nutzerverwaltung()
    test_list_users_abfragen()
    test_liste_abfragen()
    test_letzter_materialwart()
    test_e3_verlauf_des_kontos()
    print("Alle Tests zu Freigaben und Rechten bestanden.")
