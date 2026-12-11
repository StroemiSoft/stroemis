"""Prüfung – Teil B: die Prüfformulare (Formular-Pool, Zuweisung und Auflösung, Versionen, Journal des Editors, Gruppen
und Untergruppen, optionale Punkte, Prüfpunkt „Länge“ und Bestandteile in der Prüfung; app/material/services/katalog.py
ab „Prüfformulare: Formular-Pool je Kategorie“, pruefung.py, protokoll.py, die Routen /api/material/formular-pool…,
/api/material/formulare…, /materialablage/katalog/formular… und die Migrationen 20, 38 und 39):
python tests/test_mat_formular.py  oder  pytest tests/test_mat_formular.py

Schnittstelle, Dienst und Datenbank über den Test-Client, nach Verhalten gegliedert:
  1. Formular-Pool: Auflösung und Zuweisen, Titel, Kopie und Vorlage, Verschieben und Löschen, Trigger, Rechte und
     Routen (mit dem Reiter „Prüfformulare“ in der gerenderten Seite), Zähler katalog_stand, standard_n je Kategorie
  2. Das Formular in der Prüfung und im Protokoll
  3. Speichern ohne Knopf: Journal-Regel, kein „kritisch“ mehr
  4. Untergruppen: Regel, Schnittstelle, Export/Import, Prüfung und Protokoll
  5. Optionale Punkte und „n. z.“ je Gruppe: Dienst, Bericht, CSV und Protokoll
  6. Prüfpunkt „Länge“
  7. Bestandteile in der Prüfung
  8. Migrationen 19 → 20, 37 → 38 und 38 → 39
Die Abläufe im Browser (Editor, automatisches Speichern, Untergruppen, Reiter, „n. z.“ je Gruppe) stehen in
test_mat_formular_browser.py; der Prüfablauf ohne Formularfragen in test_mat_pruefung.py. Export und Import der
Katalogdatei (Format 3, alte Formate, Sicherheit) gehören zum Katalog (test_mat_katalog.py, test_transfer_* und
test_sicherheit_*). Herkunft je Test als Kommentar (alte Datei/Befund/Wunsch). Alle Namen, Hersteller,
Längen, Nummern und Prüfpunkte sind Platzhalter."""
import contextlib
import hashlib
import json
import logging
import os
import re
import sqlite3
import sys
import tempfile
import time
from datetime import timedelta
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, _flach, anmelden, beantragen, bestaetigen, festschreiben, formular_neu,  # noqa: E402
                      geltend, gliederung, heute, journal, jpeg, kategorie_neu, katalog_grund, mails, make_app,
                      neuer_artikel, neues_konto, ordner, pdf_layout_seiten, pdf_seiten, pool_neu, produkt_neu,
                      protokoll_zeile, pruef_formulare, starten, umgebung, zeilen, zuweisen)

abschluss = festschreiben
ART = f"{API}/artikel"


def ok(r, code=200):
    assert r.status_code == code, (r.status_code, r.get_json())
    return r.json


def punkt(pr, text):
    return next(x for x in pr["punkte"] if x["text"] == text)


def ordnung(punkte):
    return [(p["gruppe"], p["untergruppe"], p["text"]) for p in punkte]


# --- 1. Formular-Pool ------------------------------------------------------------------------------------------------------

def pool_aufbau(tmp):
    """katalog_grund (PSA gegen Absturz › Gurte, Karabiner) und darunter „Karabiner › Verschluss (Test)“, je ein Produkt
    A und B in Karabiner, C in der Unterkategorie."""
    app, k = umgebung(tmp)
    kp = k["katalog"]
    ids = katalog_grund(k["adm"])
    ids["unter"] = kategorie_neu(kp, "Verschluss (Test)", ids["karabiner"])
    ids["a"] = produkt_neu(kp, ids["karabiner"], "Platzhalter A", "PA-1")
    ids["b"] = produkt_neu(kp, ids["karabiner"], "Platzhalter B", "PB-1")
    ids["c"] = produkt_neu(kp, ids["unter"], "Platzhalter C", "PC-1")
    return app, k, ids


def test_aufloesung_und_zuweisen():
    """Auflösung: Zuweisung am Produkt → Standard der Kategorie → der nächsten Oberkategorie (S1) → keins (S2); eine neue
    aktive Version gilt sofort. Zuweisen als vollständige Menge: nur im Teilbaum der Heimat (Z1), Standard einer
    Unterkategorie aus dem Pool darüber (Z2), ausdrücklich auch der Standard (Z3), nur aktiv, zugewiesen nicht
    deaktivieren oder löschen (Z4), ein Haken holt die Zuweisung her (Z5), Länge, Journal; Pool-Seite und Formularseite."""
    # Herkunft: test_material_formular_pool.py::test_aufloesung_und_zuweisen (Schritt 38, Wunsch vom 04.11.2026).
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = pool_aufbau(tmp)
        kp = k["katalog"]
        assert geltend(kp, ids["c"]) is None
        psa, psa_v = pool_neu(kp, ids["psa"], "Platzhalter PSA")
        assert zuweisen(kp, psa, kategorien=[ids["psa"]]).json["geaendert"] == 1
        f = geltend(kp, ids["c"])
        assert f["id"] == psa_v and f["art"] == "standard" and f["quelle"] == "Standard der Kategorie „PSA gegen Absturz“"
        assert f["formular"] == {"id": psa, "titel": "Platzhalter PSA", "heimat": {"id": ids["psa"],
                                                                                   "name": "PSA gegen Absturz"}}
        assert f["standard_von"] == {"id": ids["psa"], "name": "PSA gegen Absturz"}
        kara, kara_v = pool_neu(kp, ids["psa"], "Platzhalter Karabiner")
        assert zuweisen(kp, kara, kategorien=[ids["karabiner"]]).status_code == 200
        assert geltend(kp, ids["c"])["id"] == kara_v and geltend(kp, ids["a"])["id"] == kara_v
        eigen, eigen_v = pool_neu(kp, ids["karabiner"], "Platzhalter Eigen")
        r = zuweisen(kp, eigen, produkte=[ids["a"]])
        assert r.status_code == 200 and r.json["geaendert"] == 1, r.get_json()
        assert r.json["formular"]["zugewiesen"][0]["id"] == ids["a"] and r.json["formular"]["wirksam_n"] == 1
        f = geltend(kp, ids["a"])
        assert f["id"] == eigen_v and f["art"] == "zugewiesen" and f["quelle"] == "dem Produkt zugewiesen"
        neu = kp.post(f"{API}/formulare", json={"formular_id": eigen, "vorlage_id": eigen_v}).json["formular"]
        assert neu["version"] == 2 and neu["titel"] == "Platzhalter Eigen"
        assert geltend(kp, ids["a"])["id"] == eigen_v                      # Entwurf gilt noch nicht
        assert kp.post(f"{API}/formulare/{neu['id']}/aktivieren", json={}).status_code == 200
        assert geltend(kp, ids["a"])["id"] == neu["id"]
        r = zuweisen(kp, eigen, produkte=[ids["a"], ids["gurt"]])
        assert r.status_code == 409 and "liegt nicht unter „PSA gegen Absturz / Karabiner“" in r.json["error"], r.json
        r = zuweisen(kp, eigen, kategorien=[ids["gurte"]], produkte=[ids["a"]])
        assert r.status_code == 409 and "Gurte" in r.json["error"], r.json
        r = zuweisen(kp, eigen, kategorien=[ids["karabiner"]], produkte=[ids["a"]])
        assert r.status_code == 200 and r.json["geaendert"] == 1, r.get_json()
        assert geltend(kp, ids["b"])["id"] == neu["id"] and geltend(kp, ids["b"])["art"] == "standard"
        kand = kp.get(f"{API}/formular-pool/{kara}/kandidaten").json
        zeile = next(x for x in kand["kategorien"] if x["id"] == ids["karabiner"])
        assert zeile["bisher"] == {"id": eigen, "titel": "Platzhalter Eigen"} and not zeile["gewaehlt"]
        journal_f = kp.get(f"{API}/formulare/{kara_v}").json["formular"]["journal"]
        assert any(j["action"] == "zuweisung_geloest" and j["entity"] == "formular" for j in journal_f), journal_f
        pj = kp.get(f"{API}/produkte/{ids['a']}").json["produkt"]["journal"]
        assert any(j["action"] == "formular_zugewiesen" and j["nachher"]["formular"] == "Platzhalter Eigen"
                   for j in pj), pj
        kand = kp.get(f"{API}/formular-pool/{eigen}/kandidaten").json
        b = next(x for x in kand["produkte"] if x["id"] == ids["b"])
        assert b["ueber_standard"] and b["standard"] == {"id": eigen, "titel": "Platzhalter Eigen"} and not b["gewaehlt"]
        assert zuweisen(kp, eigen, kategorien=[ids["karabiner"]], produkte=[ids["a"], ids["b"]]).json["geaendert"] == 1
        assert zuweisen(kp, kara, kategorien=[ids["karabiner"]]).json["geaendert"] == 1
        assert geltend(kp, ids["b"])["id"] == neu["id"] and geltend(kp, ids["c"])["id"] == kara_v
        assert zuweisen(kp, eigen, produkte=[ids["b"]]).json["geaendert"] == 1
        assert geltend(kp, ids["a"])["id"] == kara_v
        ent, ent_v = pool_neu(kp, ids["karabiner"], "Platzhalter Entwurf", aktivieren=False)
        r = zuweisen(kp, ent, produkte=[ids["a"]])
        assert r.status_code == 409 and "aktiver Version" in r.json["error"], r.json
        assert kp.get(f"{API}/formular-pool/{ent}/kandidaten").json["grund"]
        r = kp.post(f"{API}/formulare/{neu['id']}/deaktivieren", json={})
        assert r.status_code == 409 and "Testwerk Platzhalter B" in r.json["error"], r.json
        r = kp.delete(f"{API}/formulare/{neu['id']}", headers=H)
        assert r.status_code == 409, (r.status_code, r.get_json())
        r = kp.delete(f"{API}/formulare/{ent_v}", headers=H)
        assert r.status_code == 200 and r.json["formular_geloescht"] is True, r.get_json()
        assert kp.get(f"{API}/formular-pool/{ent}/kandidaten").status_code == 404
        lang, _ = pool_neu(kp, ids["karabiner"], "Platzhalter Länge", punkte=[{"text": "Platzhalter Länge",
                                                                             "art": "laenge"}])
        kand = kp.get(f"{API}/formular-pool/{lang}/kandidaten").json
        assert kand["laenge"] and "keine Länge" in next(x for x in kand["produkte"] if x["id"] == ids["b"])["grund"]
        r = zuweisen(kp, lang, produkte=[ids["b"]])
        assert r.status_code == 409 and "Länge" in r.json["error"], r.json
        pool = kp.get(f"{API}/formular-pool").json
        kats = {x["name"]: x for x in pool["kategorien"]}
        assert kats["Gurte"]["standard"]["geerbt_von"] == {"id": ids["psa"], "name": "PSA gegen Absturz"}
        assert kats["Verschluss (Test)"]["standard"]["titel"] == "Platzhalter Karabiner"
        titel = {f["titel"]: f for f in kats["Karabiner"]["formulare"]}
        assert set(titel) == {"Platzhalter Eigen", "Platzhalter Länge"}, titel
        assert titel["Platzhalter Eigen"]["zugewiesen"][0]["id"] == ids["b"]
        assert titel["Platzhalter Eigen"]["wirksam_n"] == 1 and titel["Platzhalter Eigen"]["versionen"] == 2
        assert titel["Platzhalter Länge"]["aktive_version"]["version"] == 1 and titel["Platzhalter Länge"]["wirksam_n"] == 0
        assert pool["auswahl"] == []
        nur = kp.get(f"{API}/formular-pool?kategorie={ids['karabiner']}").json
        assert [x["name"] for x in nur["kategorien"]] == ["Karabiner", "Verschluss (Test)"], nur
        # Brotkrumen der Seite „Prüfformulare / …“ (Wunsch vom 05.11.2026): der Pfad der gewählten Kategorie.
        # Herkunft: test_material_reiter_formulare.py::test_skript_und_stil (Quelltext „auswahl“ in katalog.py).
        assert nur["auswahl"] == [{"id": ids["psa"], "name": "PSA gegen Absturz"},
                                  {"id": ids["karabiner"], "name": "Karabiner"}], nur["auswahl"]
        f = kp.get(f"{API}/formulare/{kara_v}").json["formular"]
        assert f["formular"]["standard_fuer"] == [{"id": ids["karabiner"], "name": "PSA gegen Absturz / Karabiner"}]
        assert f["formular"]["wirksam_n"] == 3 and f["formular"]["heimat"]["name"] == "PSA gegen Absturz", f["formular"]
        assert [p["name"] for p in kp.get(f"{API}/formulare/{kara_v}/wirksam").json["produkte"]] == [
            "Testwerk HMS Beta", "Testwerk Platzhalter A", "Testwerk Platzhalter C"]
        assert [v["version"] for v in kp.get(f"{API}/formulare?formular={eigen}").json["formulare"]] == [2, 1]
    print("Auflösung und Zuweisen bestanden.")


def test_titel_kopie_und_vorlage():
    """Titel Pflicht (O5), „Prüfpunkte übernehmen von …“ und „Kopie anlegen“ (O4), Journal „angelegt“ mit Heimat."""
    # Herkunft: test_material_formular_pool.py::test_titel_kopie_und_vorlage.
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = pool_aufbau(tmp)
        kp = k["katalog"]
        r = kp.post(f"{API}/formular-pool", json={"kategorie_id": ids["karabiner"], "titel": "  "})
        assert r.status_code == 400 and "Titel" in r.json["error"], r.json
        pf, v1 = pool_neu(kp, ids["karabiner"], "Platzhalter Vorlage", punkte=[
            {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Eins", "art": "yesno", "soll": "nein"},
            {"text": "Platzhalter Zwei", "art": "text", "pflicht": False}], aktivieren=False)
        r = kp.put(f"{API}/formulare/{v1}", json={"titel": ""})
        assert r.status_code == 400 and "Titel" in r.json["error"], r.json
        r = kp.post(f"{API}/formulare", json={"kategorie_id": ids["karabiner"]})
        assert r.status_code == 400 and "formular-pool" in r.json["error"], r.json
        r = kp.post(f"{API}/formular-pool", json={"kategorie_id": ids["unter"], "titel": "Platzhalter Kopie",
                                                   "vorlage_id": v1})
        assert r.status_code == 201, r.get_json()
        kopie = r.json["formular"]
        assert kopie["version"] == 1 and kopie["formular_id"] != pf and not kopie["aktiv"]
        assert [(p["gruppe"], p["text"], p["art"], p["soll"], p["pflicht"]) for p in kopie["punkte"]] == [
            ("Platzhalter Gruppe", "Platzhalter Eins", "yesno", "nein", True),
            ("", "Platzhalter Zwei", "text", "", False)], kopie["punkte"]
        r = kp.post(f"{API}/formular-pool", json={"kategorie_id": ids["unter"], "titel": "Platzhalter Leer"})
        assert r.status_code == 201 and r.json["formular"]["punkte"] == []
        assert kp.post(f"{API}/formular-pool", json={"kategorie_id": 99999, "titel": "X"}).status_code == 404
        j = kp.get(f"{API}/formulare/{kopie['id']}").json["formular"]["journal"]
        assert any(x["entity"] == "formular" and x["action"] == "angelegt"
                   and x["nachher"]["heimat"] == "PSA gegen Absturz / Karabiner / Verschluss (Test)" for x in j), j
    print("Titel, Kopie und Vorlage bestanden.")


def test_verschieben_loeschen_trigger():
    """Verschieben löst, was aus dem Teilbaum fiele (Z6), und sagt es vorher (…/formular-pool/folgen); Trigger gegen
    Zuweisungen außerhalb des Teilbaums per SQL; Produkt und Kategorie löschen nehmen Zuweisungen bzw. Formulare mit."""
    # Herkunft: test_material_formular_pool.py::test_verschieben_loeschen_trigger.
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = pool_aufbau(tmp)
        kp = k["katalog"]
        pf, v = pool_neu(kp, ids["karabiner"], "Platzhalter Karabiner")
        assert zuweisen(kp, pf, kategorien=[ids["unter"]], produkte=[ids["a"], ids["c"]]).status_code == 200
        r = kp.get(f"{API}/formular-pool/folgen?produkt={ids['c']}&kategorie={ids['karabiner']}")
        assert r.status_code == 200 and r.json["folgen"] == [], r.json
        r = kp.get(f"{API}/formular-pool/folgen?produkt={ids['a']}&kategorie={ids['gurte']}")
        assert r.json["folgen"] == [{"formular_id": pf, "formular": "Platzhalter Karabiner",
                                     "ziel": "„Testwerk Platzhalter A“", "kategorie_id": None}], r.json
        r = kp.put(f"{API}/produkte/{ids['a']}", json={"category_id": ids["gurte"], "material_kind": "metall_hardware"})
        assert r.status_code == 200, r.get_json()
        assert r.json["produkt"]["formular"] is None                          # Gurte hat keinen Standard
        pj = kp.get(f"{API}/produkte/{ids['a']}").json["produkt"]["journal"]
        assert any(j["action"] == "formular_zuweisung_geloest" and j["nachher"] == {
            "grund": "Produkt in eine andere Kategorie verschoben"} for j in pj), pj
        r = kp.get(f"{API}/formular-pool/folgen?kategorie={ids['unter']}&parent={ids['gurte']}")
        assert sorted(x["ziel"] for x in r.json["folgen"]) == [
            "Kategorie „PSA gegen Absturz / Karabiner / Verschluss (Test)“", "„Testwerk Platzhalter C“"], r.json
        assert sorted((x["kategorie_id"] or 0) for x in r.json["folgen"]) == [0, ids["unter"]], r.json
        r = kp.put(f"{API}/kategorien/{ids['unter']}", json={"parent_id": ids["gurte"]})
        assert r.status_code == 200, r.get_json()
        assert geltend(kp, ids["c"]) is None
        assert kp.get(f"{API}/formulare/{v}").json["formular"]["formular"]["zugewiesen"] == []
        assert kp.put(f"{API}/kategorien/{ids['unter']}", json={"parent_id": ids["karabiner"]}).status_code == 200
        assert zuweisen(kp, pf, kategorien=[ids["unter"]], produkte=[ids["c"]]).status_code == 200
        kp.put(f"{API}/kategorien/{ids['karabiner']}", json={"name": "Karabiner"})        # nur Name: nichts
        assert geltend(kp, ids["c"])["id"] == v
        with app.app_context():
            from app import db
            for befehl, args in (
                    ("INSERT INTO mat_formular_zuweisung (formular_id, product_id, created_at) VALUES (?, ?, 'x')",
                     (pf, ids["gurt"])),
                    ("INSERT INTO mat_formular_zuweisung (formular_id, category_id, created_at) VALUES (?, ?, 'x')",
                     (pf, ids["gurte"])),
                    ("UPDATE mat_product SET category_id = ? WHERE id = ?", (ids["gurte"], ids["c"])),
                    ("UPDATE mat_category SET parent_id = ? WHERE id = ?", (ids["gurte"], ids["unter"])),
                    ("UPDATE mat_formular SET category_id = ? WHERE id = ?", (ids["gurte"], pf))):
                try:
                    with db.transaction():
                        db.execute(befehl, args)
                    raise AssertionError(befehl)
                except sqlite3.IntegrityError as exc:
                    assert "nur in seiner Kategorie" in str(exc), exc
            with db.transaction():
                db.execute("UPDATE mat_formular SET category_id = ? WHERE id = ?", (ids["psa"], pf))
                db.execute("UPDATE mat_formular SET category_id = ? WHERE id = ?", (ids["karabiner"], pf))
        assert zuweisen(kp, pf, kategorien=[ids["unter"]], produkte=[ids["c"], ids["b"]]).status_code == 200
        assert kp.delete(f"{API}/produkte/{ids['b']}", headers=H).status_code == 200
        j = kp.get(f"{API}/formulare/{v}").json["formular"]["journal"]
        assert any(x["action"] == "zuweisung_geloest" and x["vorher"] == {"produkt": "Testwerk Platzhalter B"}
                   and x["nachher"] == {"grund": "Produkt gelöscht"} for x in j), j
        leer = kategorie_neu(kp, "Leer (Test)", ids["karabiner"])
        lf, _ = pool_neu(kp, leer, "Platzhalter Leer")
        assert zuweisen(kp, lf, kategorien=[leer]).status_code == 200
        assert zuweisen(kp, pf, kategorien=[ids["unter"], leer], produkte=[ids["c"]]).status_code == 200
        assert kp.delete(f"{API}/kategorien/{leer}", headers=H).status_code == 200
        assert kp.get(f"{API}/formular-pool/{lf}/kandidaten").status_code == 404
        assert kp.get(f"{API}/formulare/{v}").json["formular"]["formular"]["standard_fuer"] == [
            {"id": ids["unter"], "name": "PSA gegen Absturz / Karabiner / Verschluss (Test)"}]
    print("Verschieben, Löschen und Trigger bestanden.")


REITER = '<a href="/materialablage/katalog/formulare" data-nav="formulare">Prüfformulare</a>'


def navigation(html):
    m = re.search(r'<nav class="mat-nav" aria-label="Materialablage">(.*?)</nav>', html, re.S)
    assert m, html[:400]
    return m.group(1)


def test_rechte_und_routen():
    """Rechte je Rolle (O6 B: die Seite „Prüfformulare“ und ihr Reiter nur für die Material-Verwaltung, Formularseiten
    für alle mit Modulzugang – auch in der Übung nach den Rechten des Teils); die Übernehmen-Routen aus Schritt 35
    antworten 404, und die Produkte tragen ihre Felder nicht mehr."""
    # Herkunft: test_material_formular_pool.py::test_rechte_und_routen und ::test_oberflaeche_statisch (die Übernehmen-
    # Stellen in material.js – ohne Routen und Felder hat die Oberfläche nichts mehr zu zeigen),
    # test_material_reiter_formulare.py::test_markup (gerenderte Seite).
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = pool_aufbau(tmp)
        kp, adm = k["katalog"], k["adm"]
        pf, v = pool_neu(kp, ids["karabiner"], "Platzhalter Rechte")
        demo, _ = neues_konto(app, "demo-konto@example.invalid", "lesen")
        gliederung(adm)
        for c, pool_code, lesen_code in ((k["nutzer"], 403, 403), (k["fuehrung"], 403, 200), (k["pruefer"], 403, 200),
                                         (demo, 403, 200), (k["wart"], 403, 200), (kp, 200, 200), (adm, 200, 200)):
            assert c.get(f"{API}/formular-pool").status_code == pool_code
            assert c.get(f"{API}/formular-pool/{pf}/kandidaten").status_code == pool_code
            assert c.get(f"{API}/formular-pool/folgen?produkt={ids['a']}&kategorie={ids['gurte']}").status_code == pool_code
            assert c.get(f"{API}/formulare/{v}").status_code == lesen_code
            assert c.get(f"{API}/formulare/{v}/wirksam").status_code == lesen_code
            seite = c.get("/materialablage/katalog/formulare")
            assert seite.status_code == (200 if pool_code == 200 else 403), seite.status_code
            if pool_code != 200:
                assert c.post(f"{API}/formular-pool", json={"kategorie_id": ids["karabiner"], "titel": "X"}).status_code == 403
                assert zuweisen(c, pf, produkte=[ids["a"]]).status_code == 403
                assert c.post(f"{API}/formulare", json={"formular_id": pf}).status_code == 403
        assert "nur die Material-Verwaltung" in k["fuehrung"].get("/materialablage/katalog/formulare").get_data(as_text=True)
        assert zuweisen(adm, pf, produkte=[ids["a"]]).status_code == 200            # Plattform-Verwaltung darf
        assert kp.get(f"{API}/produkte/{ids['a']}/formularquellen").status_code == 404
        assert kp.put(f"{API}/produkte/{ids['b']}/formular-von", json={"quelle": ids["a"]}).status_code in (404, 405)
        assert kp.delete(f"{API}/produkte/{ids['b']}/formular-von", headers=H).status_code in (404, 405)
        p = kp.get(f"{API}/produkte/{ids['a']}").json["produkt"]
        assert not {"formular_von", "formular_genutzt_von", "formulare", "aktives_formular"} & set(p), sorted(p)
        assert kp.get(f"{API}/formulare?kategorie={ids['karabiner']}").status_code == 400
        with app.test_client() as anonym:
            assert anonym.get("/materialablage/katalog/formulare").status_code == 302
            assert anonym.get(f"{API}/formular-pool").status_code == 401

        # Reiter „Prüfformulare“ rechts neben „Katalog“ – nur bei der Material-Verwaltung, auf jeder Seite des Moduls.
        seiten = ("/materialablage", "/materialablage/pruefungen", "/materialablage/bestand", "/materialablage/katalog",
                  f"/materialablage/katalog?kategorie={ids['karabiner']}", f"/materialablage/katalog/produkt/{ids['a']}",
                  f"/materialablage/katalog/formular/{v}", "/materialablage/katalog/meldungen",
                  "/materialablage/katalog/formulare", f"/materialablage/katalog/formulare?kategorie={ids['karabiner']}")
        for konto, mit in (("adm", True), ("katalog", True), ("wart", False), ("fuehrung", False), ("pruefer", False)):
            for pfad in seiten:
                r = k[konto].get(pfad)
                if pfad.startswith("/materialablage/katalog/formulare"):
                    assert r.status_code == (200 if mit else 403), (konto, pfad, r.status_code)
                    if not mit:
                        continue
                assert r.status_code == 200, (konto, pfad, r.status_code)
                nav = navigation(r.get_data(as_text=True))
                assert (REITER in nav) is mit, (konto, pfad)
                assert nav.count('data-nav="formulare"') == (1 if mit else 0), (konto, pfad)
                if mit:
                    reiter = re.search(r'<div class="mat-reiter rollrand">(.*?)</div>', nav, re.S).group(1)
                    assert re.findall(r'data-nav="(\w+)"', reiter) == ["dashboard", "pruefungen", "bestand", "katalog",
                                                                       "formulare"], (konto, pfad)
        for konto, pfad, mit in (("katalog", "/materialablage/katalog?uebung=verwaltung", True),
                                 ("katalog", "/materialablage/katalog/formulare?uebung=verwaltung", True),
                                 ("wart", "/materialablage/artikel/neu?ordner=900000002&uebung=materialwart", False)):
            r = k[konto].get(pfad)
            assert r.status_code == 200, (konto, pfad, r.status_code)
            assert (REITER in navigation(r.get_data(as_text=True))) is mit, (konto, pfad)
    print("Rechte, Routen und Reiter bestanden.")


def test_katalog_stand():
    """Der Zähler mat_meta.katalog_stand ändert sich bei jeder Änderung an Formularen, Zuweisungen und Produkten – auch
    zweimal in derselben Sekunde –, Lesen schreibt nichts; der Schlüssel der Übung folgt ihm."""
    # Herkunft: test_material_formular_pool.py::test_katalog_stand (Nachtrag zu Schritt 38).
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = pool_aufbau(tmp)
        kp = k["katalog"]
        with app.app_context():
            from app import db
            from app.einfuehrung import _KATALOG_STAND

            def stand():
                return db.query("SELECT wert FROM mat_meta WHERE schluessel = 'katalog_stand'", one=True)["wert"]

            def schluessel():
                return db.query(_KATALOG_STAND, one=True)["stand"]
            vorher, s0 = stand(), schluessel()
        pf, v = pool_neu(kp, ids["karabiner"], "Platzhalter Stand", aktivieren=False)
        with app.app_context():
            s1, n1 = schluessel(), stand()
            assert s1 != s0 and int(n1) > int(vorher)
        kp.get(f"{API}/formular-pool")
        kp.get(f"{API}/produkte/{ids['a']}")
        with app.app_context():
            assert schluessel() == s1                                           # Lesen schreibt nichts
            with db.transaction():
                db.execute("UPDATE mat_checklist_item SET label = 'Platzhalter A' WHERE form_id = ?", (v,))
            s2 = schluessel()
            with db.transaction():
                db.execute("UPDATE mat_checklist_item SET label = 'Platzhalter B' WHERE form_id = ?", (v,))
            s3 = schluessel()
            assert len({s1, s2, s3}) == 3, (s1, s2, s3)
            for tabelle in ("mat_formular", "mat_formular_zuweisung", "mat_form", "mat_product", "mat_category"):
                assert {f"trg_{tabelle}_stand_{a}" for a in ("insert", "update", "delete")} <= {r["name"] for r in db.query(
                    "SELECT name FROM sqlite_master WHERE type = 'trigger'")}, tabelle
        assert kp.post(f"{API}/formulare/{v}/aktivieren", json={}).status_code == 200
        assert zuweisen(kp, pf, produkte=[ids["a"]]).status_code == 200
        with app.app_context():
            assert schluessel() != s3
    print("Katalog-Stand bestanden.")


def test_standard_n_je_kategorie():
    """Die Formularliste zählt je Kategorie die Produkte, für die ihr eigener Standard gilt („Standard für alle Produkte
    der Kategorie ohne eigenes Formular (n)“) – ein produkteigenes Formular nimmt sein Produkt heraus. Dieselbe Angabe in
    der Übung prüft test_mat_oberflaeche_listen_browser.py::uebung_standard_n."""
    # Herkunft: test_plan_p5d_seiten.py::test_standard_n (Plan Phase 5d, F16/F36).
    with tempfile.TemporaryDirectory() as tmp:
        _app, k = umgebung(tmp)
        adm = k["adm"]
        ids = katalog_grund(adm)
        ok(adm.post(f"{API}/produkte", json={"category_id": ids["gurte"], "manufacturer": "Testwerk", "model": "Gurt Gamma",
                                             "article_no": "GG-1", "material_kind": "textil", "lifetime_years": 10}), 201)
        formular_neu(adm, {"kategorie_id": ids["gurte"]}, "Platzhalter Standard", [{"text": "Platzhalter", "art": "yesno", "soll": "ja"}])

        def standard_n():
            return {x["id"]: x["standard_n"] for x in ok(adm.get(f"{API}/formular-pool"))["kategorien"]}
        n = standard_n()
        assert n[ids["gurte"]] == 2 and all(v == 0 for kid, v in n.items() if kid != ids["gurte"]), n
        formular_neu(adm, {"produkt_id": ids["gurt"]}, "Platzhalter eigen", [{"text": "Platzhalter", "art": "yesno", "soll": "ja"}])
        assert standard_n()[ids["gurte"]] == 1
    print("standard_n je Kategorie bestanden.")


# --- 2. Das Formular in der Prüfung ---------------------------------------------------------------------------------------

def test_formular_in_der_pruefung():
    """Eine Prüfung nimmt das zugewiesene Formular; eine laufende behält ihre Version, auch wenn die Zuweisung wechselt;
    eine benutzte Version bleibt unverändert; das Protokoll nennt die Heimat; Kategorie mit benutzter Version → 409."""
    # Herkunft: test_material_formular_pool.py::test_pruefung_und_protokoll.
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = pool_aufbau(tmp)
        kp, w, p1 = k["katalog"], k["wart"], k["pruefer"]
        pf, v = pool_neu(kp, ids["unter"], "Platzhalter Verschluss", punkte=[
            {"text": "Platzhalter Verschluss", "art": "yesno", "soll": "ja"}])
        assert zuweisen(kp, pf, produkte=[ids["c"]]).status_code == 200
        gid, _ = gliederung(w)
        a1 = neuer_artikel(w, ids["c"], gid)
        a2 = neuer_artikel(w, ids["c"], gid)
        artikel = w.get(f"{ART}/{a1['id']}").json["artikel"]
        assert artikel["formular"]["id"] == v and artikel["formular"]["quelle"] == "dem Produkt zugewiesen"
        pr = starten(p1, a1["id"]).json["pruefung"]
        assert pr["formular"]["id"] == v
        laufend = starten(p1, a2["id"]).json["pruefung"]
        anders, anders_v = pool_neu(kp, ids["unter"], "Platzhalter Anders")
        assert zuweisen(kp, anders, produkte=[ids["c"]]).status_code == 200
        assert p1.get(f"{API}/pruefungen/{laufend['id']}").json["pruefung"]["formular"]["id"] == v
        assert geltend(kp, ids["c"])["id"] == anders_v
        r = abschluss(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        zeile = protokoll_zeile(app, pr["id"])
        text = " ".join(" ".join(pdf_seiten(os.path.join(tmp, zeile["pdf_path"]))).split())
        assert "„Platzhalter Verschluss“, Version 1 (Prüfformular der Kategorie „Verschluss (Test)“)" in text, text[:3000]
        assert kp.put(f"{API}/formulare/{v}", json={"titel": "Anders"}).status_code == 409
        assert kp.get(f"{API}/formulare/{v}").json["formular"]["benutzt"] is True
        assert kp.put(f"{API}/produkte/{ids['c']}", json={"category_id": ids["karabiner"]}).status_code == 200
        r = kp.delete(f"{API}/kategorien/{ids['unter']}", headers=H)
        assert r.status_code == 409 and "Prüfungen benutzt" in r.json["error"], r.get_json()
    print("Formular in der Prüfung bestanden.")


# --- 3. Speichern ohne Knopf, kein „kritisch“ --------------------------------------------------------------------------------

PUNKTE_JOURNAL = [{"gruppe": "Gruppe A", "text": "Platzhalter 1", "art": "yesno", "soll": "ja"},
                  {"gruppe": "Gruppe A", "text": "Platzhalter 2", "art": "text"},
                  {"gruppe": "Gruppe B", "untergruppe": "Untergruppe B1", "text": "Platzhalter 3", "art": "yesno",
                   "soll": "nein"},
                  {"gruppe": "Gruppe B", "text": "Platzhalter 4", "art": "number"}]


def form_journal(app, fid):
    """Die Journaleinträge einer Formularversion: (Name, Aktion, vorher, nachher)."""
    out = zeilen(app, "SELECT user_name, action, before_json, after_json FROM mat_audit WHERE entity = 'form' "
                      "AND entity_id = ? ORDER BY id", (fid,))
    return [(z["user_name"], z["action"], json.loads(z["before_json"]) if z["before_json"] else None,
             json.loads(z["after_json"]) if z["after_json"] else None) for z in out]


def journal_stand(eintraege):
    """Titel und Prüfpunkte, wie das Journal sie nennt (angelegt, danach je „geändert“ das Geänderte)."""
    stand = {}
    for _w, _a, _v, nachher in eintraege:
        stand.update({k: nachher[k] for k in ("title", "punkte") if nachher and k in nachher})
    return stand


def db_stand(app, fid):
    with app.app_context():
        from app.material.services import katalog
        return katalog._form_stand(fid)


def test_journal_regel():
    """Automatisches Speichern (Wunsch vom 06.11.2026): höchstens ein Eintrag „geändert“ je Version und Bearbeiter in
    zehn Minuten; ein anderes Konto bekommt sofort einen eigenen, der Rest des ersten kommt vorher in dessen Namen;
    nach zehn Minuten nennt der neue Eintrag alles seit dem letzten; Aktivieren, Deaktivieren, eine neue Version und die
    erste Prüfung tragen den Rest nach – das Journal ergibt dann den Stand der Datenbank; eine benutzte Version bleibt
    unveränderlich (409); Zeitstempel ohne Zeitzone stören nicht."""
    # Herkunft: test_material_formular_autosave.py::test_journal_regel und ::put.
    def put(c, fid, **d):
        r = c.put(f"{API}/formulare/{fid}", json=d)
        assert r.status_code == 200, r.get_json()
        return r.json["formular"]

    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        a, b = k["katalog"], k["adm"]              # zwei Konten der Material-Verwaltung
        name_a = a.get("/api/me").json["user"]["name"]
        name_b = b.get("/api/me").json["user"]["name"]
        pf, fid = pool_neu(a, ids["gurte"], "Platzhalter Journal", PUNKTE_JOURNAL, aktivieren=False)
        geaendert = lambda: [e for e in form_journal(app, fid) if e[1] == "geaendert"]   # noqa: E731
        assert form_journal(app, fid)[-1][1] == "angelegt"
        put(a, fid, titel="Platzhalter T1")
        assert [(e[0], e[2], e[3]) for e in geaendert()] == [(name_a, {"title": "Platzhalter Journal"},
                                                               {"title": "Platzhalter T1"})]
        put(a, fid, titel="Platzhalter T2")
        put(a, fid, punkte=PUNKTE_JOURNAL + [{"gruppe": "Gruppe B", "text": "Platzhalter 5", "art": "text"}])
        put(a, fid, titel="Platzhalter T3")
        assert len(geaendert()) == 1
        put(b, fid, titel="Platzhalter T4")
        g = geaendert()
        assert len(g) == 3, g
        assert g[1][0] == name_a and g[1][2]["title"] == "Platzhalter T1" and g[1][3]["title"] == "Platzhalter T3"
        assert any("Platzhalter 5" in p for p in g[1][3]["punkte"]) and not any("Platzhalter 5" in p for p in g[1][2]["punkte"])
        assert (g[2][0], g[2][2], g[2][3]) == (name_b, {"title": "Platzhalter T3"}, {"title": "Platzhalter T4"})
        assert journal_stand(form_journal(app, fid)) == db_stand(app, fid)
        put(b, fid, titel="Platzhalter T5")
        assert len(geaendert()) == 3
        from app.material.services import katalog
        echt = katalog._jetzt_utc
        katalog._jetzt_utc = lambda: echt() + timedelta(minutes=11)
        try:
            put(b, fid, titel="Platzhalter T6")
        finally:
            katalog._jetzt_utc = echt
        g = geaendert()
        assert len(g) == 4 and (g[3][0], g[3][2], g[3][3]) == (name_b, {"title": "Platzhalter T4"},
                                                               {"title": "Platzhalter T6"}), g[3]
        put(a, fid, titel="Platzhalter T7")
        put(a, fid, titel="Platzhalter T8")
        assert len(geaendert()) == 5
        assert b.post(f"{API}/formulare/{fid}/aktivieren", json={}).status_code == 200
        alle = form_journal(app, fid)
        assert [(e[0], e[1]) for e in alle[-2:]] == [(name_a, "geaendert"), (name_b, "aktiviert")], alle[-2:]
        assert alle[-2][2:] == ({"title": "Platzhalter T7"}, {"title": "Platzhalter T8"})
        assert journal_stand(alle) == db_stand(app, fid)
        with app.app_context():
            from app import db
            with db.transaction():
                assert not katalog.journal_nachziehen(fid)
        put(a, fid, titel="Platzhalter T9")
        put(a, fid, titel="Platzhalter T10")
        r = b.post(f"{API}/formulare", json={"formular_id": pf, "vorlage_id": fid})
        assert r.status_code == 201, r.get_json()
        neu = r.json["formular"]["id"]
        assert form_journal(app, fid)[-1][:2] == (name_a, "geaendert")
        assert form_journal(app, fid)[-1][3] == {"title": "Platzhalter T10"}
        assert journal_stand(form_journal(app, fid)) == db_stand(app, fid)
        assert form_journal(app, neu)[-1][1] == "angelegt"
        assert zuweisen(a, pf, kategorien=[ids["gurte"]]).status_code == 200
        put(a, fid, titel="Platzhalter T11")
        put(a, fid, titel="Platzhalter T12")
        gid, _ = gliederung(k["wart"])
        art = neuer_artikel(k["wart"], ids["gurt"], gid, manufactured_on=f"{heute().year - 1}-01")
        r = starten(k["pruefer"], art["id"])
        assert r.status_code == 201, r.get_json()
        assert r.json["pruefung"]["formular"]["id"] == fid
        assert form_journal(app, fid)[-1][:2] == (name_a, "geaendert")
        assert form_journal(app, fid)[-1][3] == {"title": "Platzhalter T12"}
        assert journal_stand(form_journal(app, fid)) == db_stand(app, fid)
        r = a.put(f"{API}/formulare/{fid}", json={"titel": "Platzhalter T13"})
        assert r.status_code == 409 and db_stand(app, fid)["title"] == "Platzhalter T12"
        assert b.post(f"{API}/formulare/{neu}/aktivieren", json={}).status_code == 200
        assert zuweisen(a, pf).status_code == 200
        put(a, neu, titel="Platzhalter N1")
        put(a, neu, titel="Platzhalter N2")
        assert b.post(f"{API}/formulare/{neu}/deaktivieren", json={}).status_code == 200
        assert [(e[0], e[1]) for e in form_journal(app, neu)[-2:]] == [(name_a, "geaendert"), (name_b, "deaktiviert")]
        assert journal_stand(form_journal(app, neu)) == db_stand(app, neu)
        with app.app_context():
            from app import db
            uid = db.query("SELECT id FROM users WHERE email = 'katalog@example.org'", one=True)["id"]
            db.execute("INSERT INTO mat_audit (entity, entity_id, user_id, user_name, action, before_json, after_json, "
                       "created_at) VALUES ('form', ?, ?, ?, 'geaendert', '{}', '{}', ?)",
                       (neu, uid, name_a, time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())))
        put(a, neu, titel="Platzhalter N3")
        assert form_journal(app, neu)[-1][3] == {}       # binnen zehn Minuten nach dem eigenen (alten) Eintrag: keiner
    print("Journal-Regel bestanden.")


def test_ohne_kritisch():
    """Die Schnittstelle der Formulare liefert Punkte ohne „kritisch“ und übergeht das Feld beim Anlegen und Speichern –
    auch an Text-Punkten und mit unbrauchbarem Wert; die Spalte gibt es nicht mehr, das Journal nennt es nicht."""
    # Herkunft: test_material_ohne_kritisch.py::test_formular_editor (Entscheidung vom 03.11.2026). Die Stellen in
    # material.js stehen jetzt als Ablauf in test_mat_formular_browser.py (kein „kritisch“ im Editor).
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        kp = k["katalog"]
        r = kp.post(f"{API}/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "Platzhalter-Formular", "punkte": [
            {"text": "Platzhalter Ja/Nein", "art": "yesno", "soll": "nein", "kritisch": True},
            {"text": "Platzhalter Text", "art": "text", "kritisch": True},
            {"text": "Platzhalter Zahl", "art": "number", "kritisch": "vielleicht"}]})
        assert r.status_code == 201, r.get_json()
        f = r.json["formular"]
        assert [p["text"] for p in f["punkte"]] == ["Platzhalter Ja/Nein", "Platzhalter Text", "Platzhalter Zahl"]
        assert all("kritisch" not in p for p in f["punkte"]), f["punkte"]
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_checklist_item WHERE form_id = ?", (f["id"],))[0]["n"] == 3
        assert "is_critical" not in {s["name"] for s in zeilen(app, "SELECT name FROM pragma_table_info('mat_checklist_item')")}
        r = kp.put(f"{API}/formulare/{f['id']}", json={"punkte": [
            {"text": "Platzhalter Ja/Nein", "art": "yesno", "soll": "ja", "kritisch": True}]})
        assert r.status_code == 200, r.get_json()
        assert all("kritisch" not in p for p in kp.get(f"{API}/formulare/{f['id']}").json["formular"]["punkte"])
        j = zeilen(app, "SELECT before_json, after_json FROM mat_audit WHERE entity = 'form' AND entity_id = ?", (f["id"],))
        assert j and not any("kritisch" in ((x["before_json"] or "") + (x["after_json"] or "")) for x in j), j
    print("Ohne „kritisch“ bestanden.")


# --- 4. Untergruppen ----------------------------------------------------------------------------------------------------------

GA, GB = "Platzhalter Gruppe A", "Platzhalter Gruppe B"
UK, UN = "Platzhalter UG Körper", "Platzhalter UG Nase"
# Ungeordnet geschickt: K1 vor D1, K2 nach N1 – der Server ordnet (Entscheidung 2 zu Schritt 39).
UNGEORDNET = [
    {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K1", "art": "yesno", "soll": "ja"},
    {"gruppe": GA, "text": "Platzhalter D1", "art": "yesno", "soll": "ja"},
    {"gruppe": GA, "untergruppe": "  Platzhalter UG\tNase ", "text": "Platzhalter N1", "art": "text", "pflicht": False},
    {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K2", "art": "yesno", "soll": "nein"},
    {"gruppe": GA, "untergruppe": "", "text": "Platzhalter D2", "art": "number"},
    {"gruppe": GB, "text": "Platzhalter B1", "art": "yesno", "soll": "ja"},
]
GEORDNET = [(GA, "", "Platzhalter D1"), (GA, "", "Platzhalter D2"), (GA, UK, "Platzhalter K1"), (GA, UK, "Platzhalter K2"),
            (GA, UN, "Platzhalter N1"), (GB, "", "Platzhalter B1")]


def test_untergruppen_regel():
    """Normalisierung wie „gruppe“ (eine Zeile, 80 Zeichen, fehlt = leer) und Reihenfolge: in jedem Gruppenblock erst
    ohne Untergruppe, dann die Untergruppen als Blöcke in der Reihenfolge ihres ersten Punkts; getrennte Blöcke bleiben
    getrennt; ohne Untergruppen unverändert."""
    # Herkunft: test_material_untergruppen.py::test_dienst (Schritt 39, Wunsch vom 04.11.2026).
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        with app.app_context():
            from app.material.services import Abgelehnt
            from app.material.services.katalog import punkte_pruefen
            out = punkte_pruefen(UNGEORDNET)
            assert [(p["group_name"], p["untergruppe"], p["label"]) for p in out] == GEORDNET, out
            assert [p["position"] for p in out] == [1, 2, 3, 4, 5, 6]
            alt = [{"gruppe": "G1", "text": "a", "art": "text"}, {"gruppe": "G2", "text": "b", "art": "text"},
                   {"gruppe": "G1", "text": "c", "art": "text"}, {"text": "d", "art": "text"}]
            out = punkte_pruefen(alt)
            assert [(p["group_name"], p["untergruppe"], p["label"], p["position"]) for p in out] == [
                ("G1", "", "a", 1), ("G2", "", "b", 2), ("G1", "", "c", 3), ("", "", "d", 4)]
            out = punkte_pruefen([{"gruppe": "G1", "untergruppe": "U", "text": "a", "art": "text"},
                                  {"gruppe": "G2", "text": "b", "art": "text"},
                                  {"gruppe": "G1", "text": "c", "art": "text"},
                                  {"gruppe": "G1", "untergruppe": "U", "text": "d", "art": "text"}])
            assert [(p["group_name"], p["untergruppe"], p["label"]) for p in out] == [
                ("G1", "U", "a"), ("G2", "", "b"), ("G1", "", "c"), ("G1", "U", "d")]
            out = punkte_pruefen([{"untergruppe": "U", "text": "a", "art": "text"}, {"text": "b", "art": "text"}])
            assert [(p["group_name"], p["untergruppe"], p["label"]) for p in out] == [("", "", "b"), ("", "U", "a")]
            assert punkte_pruefen([{"untergruppe": "x" * 80, "text": "a", "art": "text"}])[0]["untergruppe"] == "x" * 80
            assert punkte_pruefen([{"untergruppe": "a\x01\nb", "text": "a", "art": "text"}])[0]["untergruppe"] == "a b"
            assert punkte_pruefen([{"untergruppe": None, "text": "a", "art": "text"}])[0]["untergruppe"] == ""
            for falsch, satz in (("x" * 81, "Untergruppe von Prüfpunkt 2“ ist zu lang"),
                                 (7, "Untergruppe von Prüfpunkt 2“ muss Text sein"), (["U"], "muss Text sein")):
                try:
                    punkte_pruefen([{"text": "a", "art": "text"}, {"untergruppe": falsch, "text": "b", "art": "text"}])
                    raise AssertionError(falsch)
                except Abgelehnt as exc:
                    assert satz in str(exc), exc
    print("Untergruppen-Regel bestanden.")


def test_untergruppen_schnittstelle_und_transfer():
    """PUT …/formulare/<id> mit „untergruppe“ je Punkt, GET geordnet, Journal; neue Version und Kopie übernehmen sie;
    Katalog-Export (Format 3) und Import in eine zweite Anlage rund, zweiter Import ändert nichts, eine geänderte
    Untergruppe gibt eine neue Version, eine ältere Datei ohne das Feld kommt mit leerer Untergruppe herein."""
    # Herkunft: test_material_untergruppen.py::test_schnittstelle_und_transfer.
    from mat_welt import (katalog_export as exportieren, katalog_import as importieren, katalog_umschreiben as umschreiben,
                          katalogjson)
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app, k = umgebung(tmp_a)
        ids = katalog_grund(k["adm"])
        kp = k["katalog"]
        pf, fid = pool_neu(kp, ids["gurte"], "Platzhalter Untergruppen", [{"text": "Platzhalter", "art": "text"}], False)
        r = kp.put(f"{API}/formulare/{fid}", json={"punkte": UNGEORDNET})
        assert r.status_code == 200, r.get_json()
        f = kp.get(f"{API}/formulare/{fid}").json["formular"]
        assert ordnung(f["punkte"]) == GEORDNET and [p["position"] for p in f["punkte"]] == [1, 2, 3, 4, 5, 6]
        z = zeilen(app, "SELECT group_name, untergruppe, label FROM mat_checklist_item WHERE form_id = ? ORDER BY position",
                   (fid,))
        assert [(x["group_name"], x["untergruppe"], x["label"]) for x in z] == GEORDNET
        j = zeilen(app, "SELECT after_json FROM mat_audit WHERE entity = 'form' AND entity_id = ? ORDER BY id DESC LIMIT 1",
                   (fid,))[0]
        punkte_journal = json.loads(j["after_json"])["punkte"]
        assert punkte_journal[2].startswith(f"{GA} › {UK}: Platzhalter K1 [yesno"), punkte_journal
        assert punkte_journal[0].startswith(f"{GA}: Platzhalter D1"), punkte_journal
        r = kp.put(f"{API}/formulare/{fid}", json={"punkte": UNGEORDNET + [{"untergruppe": "U", "text": "x", "art": "text"}]})
        assert r.status_code == 200
        with app.app_context():
            from app import db
            from app.material.services import katalog
            zahl = db.query("SELECT COUNT(*) AS n FROM mat_audit WHERE entity = 'form' AND entity_id = ?", (fid,), one=True)["n"]
            with db.transaction():
                assert katalog.journal_nachziehen(fid)
            j = db.query("SELECT after_json FROM mat_audit WHERE entity = 'form' AND entity_id = ? ORDER BY id DESC LIMIT 1",
                         (fid,), one=True)
            assert db.query("SELECT COUNT(*) AS n FROM mat_audit WHERE entity = 'form' AND entity_id = ?", (fid,),
                            one=True)["n"] == zahl + 1
        assert json.loads(j["after_json"])["punkte"][-1].startswith("U: x ["), j
        assert kp.put(f"{API}/formulare/{fid}", json={"punkte": UNGEORDNET}).status_code == 200
        r = kp.put(f"{API}/formulare/{fid}", json={"punkte": [{"untergruppe": "y" * 81, "text": "a", "art": "text"}]})
        assert r.status_code == 400 and "Untergruppe von Prüfpunkt 1" in r.json["error"], r.get_json()
        assert kp.post(f"{API}/formulare/{fid}/aktivieren", json={}).status_code == 200
        r = kp.post(f"{API}/formulare", json={"formular_id": pf, "vorlage_id": fid})
        assert r.status_code == 201 and ordnung(r.json["formular"]["punkte"]) == GEORDNET, r.get_json()
        r = kp.post(f"{API}/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "Platzhalter Kopie", "vorlage_id": fid})
        assert r.status_code == 201 and ordnung(r.json["formular"]["punkte"]) == GEORDNET, r.get_json()
        assert zuweisen(kp, pf, produkte=[ids["gurt"]]).status_code == 200

        roh = exportieren(kp)
        daten = katalogjson(roh)
        assert daten["version"] == 3
        eintrag = next(x for x in daten["formulare"] if x["titel"] == "Platzhalter Untergruppen")
        assert [(p["gruppe"], p["untergruppe"], p["text"]) for p in eintrag["punkte"]] == GEORDNET
        app_b, kb = umgebung(tmp_b)
        ber = importieren(kb["katalog"], roh, False)
        assert ber["gespeichert"] and not ber["fehler"], ber

        def formular_b(titel="Platzhalter Untergruppen"):
            return zeilen(app_b, "SELECT f.id, f.version FROM mat_form f WHERE f.title = ? AND f.active = 1", (titel,))[0]
        fb = formular_b()
        assert ordnung(kb["katalog"].get(f"{API}/formulare/{fb['id']}").json["formular"]["punkte"]) == GEORDNET
        ber = importieren(kb["katalog"], roh, False)
        assert ber["gespeichert"] and ber["formulare"]["neu"] == 0, ber
        assert formular_b()["id"] == fb["id"]

        def umbenennen(d):
            for e in d["formulare"]:
                for p in e["punkte"]:
                    if p["untergruppe"] == UN:
                        p["untergruppe"] = "Platzhalter UG Schnapper"
        ber = importieren(kb["katalog"], umschreiben(roh, umbenennen), False)
        assert ber["gespeichert"] and ber["formulare"]["neu"] == 1, ber
        neu = formular_b()
        assert neu["version"] == fb["version"] + 1
        assert ordnung(kb["katalog"].get(f"{API}/formulare/{neu['id']}").json["formular"]["punkte"])[4] == (
            GA, "Platzhalter UG Schnapper", "Platzhalter N1")

        def ohne_feld(d):
            for e in d["formulare"]:
                e["titel"] = "Platzhalter alt"
                for p in e["punkte"]:
                    p.pop("untergruppe", None)
        ber = importieren(kb["katalog"], umschreiben(roh, ohne_feld), False)
        assert ber["gespeichert"] and not ber["fehler"], ber
        alt = formular_b("Platzhalter alt")
        punkte = kb["katalog"].get(f"{API}/formulare/{alt['id']}").json["formular"]["punkte"]
        assert {p["untergruppe"] for p in punkte} == {""} and [p["gruppe"] for p in punkte] == [g for g, _, _ in GEORDNET]
    print("Untergruppen: Schnittstelle, Versionen, Export und Import bestanden.")


def pdf_zeilen(c, pid, tmp, name):
    """Das Prüfprotokoll (Bytes) und seine Textzeilen in der Anordnung der Seite."""
    r = c.get(f"/materialablage/pruefung/{pid}/pdf")
    assert r.status_code == 200 and r.mimetype == "application/pdf"
    pfad = os.path.join(tmp, name)
    with open(pfad, "wb") as fh:
        fh.write(r.get_data())
    return r.get_data(), "\n".join(pdf_layout_seiten(pfad)).splitlines()


def test_untergruppen_in_der_pruefung():
    """Die Befundzeilen tragen eine Kopie der Untergruppe; das Protokoll zeigt sie als Zwischenzeile mit eingezogenen
    Punkten; ein festgeschriebenes Protokoll bleibt unverändert, wenn das Formular später andere Untergruppen bekommt;
    die Kopie ist per SQL unveränderlich; die Berichtigung kopiert sie; eine neue Prüfung nimmt die neue Version."""
    # Herkunft: test_material_untergruppen.py::test_pruefung_und_protokoll und ::test_statisch (Vorlage
    # pruefprotokoll.html: Zwischenzeile und Einzug – hier am PDF gemessen).
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        kp, w, p1 = k["katalog"], k["wart"], k["pruefer"]
        pf, fid = pool_neu(kp, ids["gurte"], "Platzhalter Prüfung", UNGEORDNET)
        assert zuweisen(kp, pf, kategorien=[ids["gurte"]]).status_code == 200
        gid, _ = gliederung(w)
        a = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{heute().year - 1}-01")
        r = starten(p1, a["id"])
        assert r.status_code == 201, r.get_json()
        pr = r.json["pruefung"]
        assert ordnung(pr["punkte"]) == GEORDNET
        zahl = punkt(pr, "Platzhalter D2")
        assert p1.put(f"{API}/pruefungen/{pr['id']}/punkte/{zahl['id']}", json={"wert": "3"}).status_code == 200
        r = abschluss(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        assert ordnung(w.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"]["punkte"]) == GEORDNET
        roh, z = pdf_zeilen(w, pr["id"], tmp, "a.pdf")

        def stelle(t):
            treffer = [i for i, x in enumerate(z) if t in x]
            assert treffer, (t, z)
            return treffer[0]
        folge = [stelle(t) for t in (GA, "Platzhalter D1", "Platzhalter D2", UK, "Platzhalter K1", "Platzhalter K2", UN,
                                     "Platzhalter N1", GB, "Platzhalter B1")]
        assert folge == sorted(folge), folge
        assert z[stelle(UK)].strip() == UK and z[stelle(UN)].strip() == UN
        spalte = lambda t: z[stelle(t)].index(t)   # noqa: E731
        assert spalte("Platzhalter K1") > spalte("Platzhalter D1") and spalte("Platzhalter N1") > spalte("Platzhalter D2"), (
            z[stelle("Platzhalter D1")], z[stelle("Platzhalter K1")])
        with app.app_context():
            from app import db
            from app.material.services import protokoll
            gruppen, _f, _m = protokoll._befunde(pr["id"])
            assert [(p["untergruppe"], p["untergruppe_neu"]) for p in gruppen[0]["punkte"]] == [
                ("", False), ("", False), (UK, True), (UK, False), (UN, True)]
            zeile = db.query("SELECT * FROM mat_inspection WHERE id = ?", (pr["id"],), one=True)
            befunde = db.query("SELECT * FROM mat_inspection_result WHERE inspection_id = ? ORDER BY id", (pr["id"],))
        assert zeile["locked_at"] and hashlib.sha256(roh).hexdigest() == zeile["file_sha256"]
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            conn.execute("UPDATE mat_inspection_result SET untergruppe = 'x' WHERE inspection_id = ?", (pr["id"],))
            raise AssertionError("Untergruppe einer abgeschlossenen Prüfung geändert")
        except sqlite3.IntegrityError as exc:
            assert "unveränderlich" in str(exc), exc
        conn.close()
        r = kp.post(f"{API}/formulare", json={"formular_id": pf, "vorlage_id": fid})
        neu = r.json["formular"]
        punkte = [dict(p, untergruppe="Platzhalter UG neu" if p["untergruppe"] else "") for p in neu["punkte"]]
        assert kp.put(f"{API}/formulare/{neu['id']}", json={"punkte": punkte}).status_code == 200
        assert kp.post(f"{API}/formulare/{neu['id']}/aktivieren", json={}).status_code == 200
        roh2, _ = pdf_zeilen(w, pr["id"], tmp, "b.pdf")
        assert roh2 == roh
        assert zeilen(app, "SELECT * FROM mat_inspection_result WHERE inspection_id = ? ORDER BY id", (pr["id"],)) == befunde
        assert zeilen(app, "SELECT * FROM mat_inspection WHERE id = ?", (pr["id"],))[0] == zeile
        r = p1.post(f"{API}/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter Grund"})
        assert r.status_code == 201, r.get_json()
        assert ordnung(r.json["pruefung"]["punkte"]) == GEORDNET
        a2 = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{heute().year - 1}-01")
        r = starten(p1, a2["id"])
        assert r.status_code == 201 and {x["untergruppe"] for x in r.json["pruefung"]["punkte"]} == {"", "Platzhalter UG neu"}
    print("Untergruppen in Prüfung und Protokoll bestanden.")


# --- 5. Optionale Punkte und „n. z.“ je Gruppe ---------------------------------------------------------------------------------

GV, US = "Platzhalter Gruppe Viele", "Platzhalter UG Schnapper"
PUNKTE_NZ = [
    {"gruppe": GA, "text": "Platzhalter A1", "art": "yesno", "soll": "ja"},
    {"gruppe": GA, "text": "Platzhalter A2 optional", "art": "yesno", "soll": "ja", "pflicht": False},
    {"gruppe": GA, "text": "Platzhalter A3 optional", "art": "text", "soll": "Platzhalter Hinweis", "pflicht": False},
    {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K1", "art": "yesno", "soll": "ja"},
    {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K2", "art": "text"},
    {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K3", "art": "number"},
    {"gruppe": GA, "untergruppe": US, "text": "Platzhalter S1", "art": "yesno", "soll": "nein"},
    {"gruppe": GA, "untergruppe": US, "text": "Platzhalter S2 optional", "art": "number", "pflicht": False},
    {"gruppe": GB, "text": "Platzhalter B1", "art": "yesno", "soll": "ja"},
    {"gruppe": GB, "text": "Platzhalter B2 optional", "art": "date", "pflicht": False},
    {"gruppe": GB, "text": "Platzhalter B3 Foto optional", "art": "photo", "pflicht": False},
] + [{"gruppe": GV, "text": f"Platzhalter V{n}", "art": "yesno", "soll": "ja"} for n in range(1, 31)]
OPTIONAL = ("Platzhalter A2 optional", "Platzhalter A3 optional", "Platzhalter S2 optional", "Platzhalter B2 optional")


def formular_nz(c, kategorie, titel="Platzhalter Gruppe n. z."):
    """Das Formular mit Gruppen, Untergruppen, optionalen Punkten und 30 Punkten in „Viele“ – aktiv und Standard der
    Kategorie. Liefert die Version. (Bis Dezember 2026 test_material_gruppe_nz.formular.)"""
    pf, fid = pool_neu(c, kategorie, titel, PUNKTE_NZ)
    r = zuweisen(c, pf, kategorien=[kategorie])
    assert r.status_code == 200, r.get_json()
    return fid


def test_optionale_punkte():
    """Ein optionaler Ja/Nein-, Text-, Zahl- oder Datumspunkt nimmt nur seine Antwort auf – „in Ordnung“ (auch „Nein“
    gegen das Soll), Mangel, „n. z.“, Bemerkung und Foto lehnt er ab; Foto bleibt wie Pflichtpunkte. Ein älterer Entwurf
    mit Mangel bzw. „n. z.“ an einem solchen Punkt wird beim Festschreiben „in Ordnung“; keine Mängel in Journal,
    Lebenslauf, Jahresbericht und CSV; Protokoll: Befund „optional“, die Antwort im Wert, keine Mangel-Legende. Eine
    Gruppe auf „n. z.“ je Punkt über die vorhandene Schnittstelle: 30 Punkte in der Zeit."""
    # Herkunft: test_material_gruppe_nz.py::test_dienst_und_protokoll (Wünsche vom 05.11.2026).
    from mat_welt import csv_lesen
    from app.material.services.pruefung import NUR_ANTWORT
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, p1 = k["wart"], k["pruefer"]
        formular_nz(k["katalog"], ids["gurte"])
        gid, _ = gliederung(w)
        a = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{heute().year - 1}-01")
        r = starten(p1, a["id"])
        assert r.status_code == 201, r.get_json()
        pr = r.json["pruefung"]
        pid, n = pr["id"], {x["text"]: x["id"] for x in pr["punkte"]}
        url = lambda t: f"{API}/pruefungen/{pid}/punkte/{n[t]}"   # noqa: E731

        def setzen(t, **d):
            return p1.put(url(t), json=d)
        r = setzen("Platzhalter A2 optional", wert="nein")
        assert r.status_code == 200 and (r.json["punkt"]["befund"], r.json["punkt"]["wert"]) == ("ok", "nein"), r.get_json()
        assert setzen("Platzhalter A1", wert="nein").json["punkt"]["befund"] == "mangel"
        assert setzen("Platzhalter A1", wert="ja").json["punkt"]["befund"] == "ok"
        for t in OPTIONAL:
            for d in ({"befund": "mangel"}, {"befund": "nicht_zutreffend"}, {"notiz": "Platzhalter Bemerkung"}):
                r = setzen(t, **d)
                assert r.status_code == 400 and r.json["error"] == NUR_ANTWORT, (t, d, r.get_json())
            r = p1.post(f"{url(t)}/foto", data={"file": (jpeg(40, 30), "a.jpg")}, content_type="multipart/form-data",
                        headers=H)
            assert r.status_code == 400 and r.json["error"] == NUR_ANTWORT, (t, r.get_json())
            r = setzen(t, befund="ok", notiz="")
            assert r.status_code == 200 and r.json["punkt"]["befund"] == "ok", (t, r.get_json())
        assert setzen("Platzhalter A3 optional", wert="Platzhalter Antwort").json["punkt"]["befund"] == "ok"
        assert setzen("Platzhalter S2 optional", wert="7").json["punkt"]["wert"] == "7"
        assert setzen("Platzhalter B2 optional", wert="2026-01-02").json["punkt"]["befund"] == "ok"
        assert setzen("Platzhalter A2 optional", wert="nein").json["punkt"]["wert"] == "nein"
        assert setzen("Platzhalter B3 Foto optional", befund="nicht_zutreffend").json["punkt"]["befund"] == "nicht_zutreffend"
        r = p1.post(f"{url('Platzhalter B3 Foto optional')}/foto", data={"file": (jpeg(40, 30), "a.jpg")},
                    content_type="multipart/form-data", headers=H)
        assert r.status_code == 200 and r.json["punkt"]["foto"], r.get_json()
        los = time.time()
        for x in range(1, 31):
            assert setzen(f"Platzhalter V{x}", befund="nicht_zutreffend").status_code == 200
        dauer = time.time() - los
        assert dauer < 3, dauer
        with app.app_context():
            from app import db
            db.execute("UPDATE mat_inspection_result SET finding = 'mangel', note = 'Platzhalter alt' WHERE id = ?",
                       (n["Platzhalter A2 optional"],))
            db.execute("UPDATE mat_inspection_result SET finding = 'nicht_zutreffend' WHERE id = ?",
                       (n["Platzhalter A3 optional"],))
        assert setzen("Platzhalter K2", wert="Platzhalter").status_code == 200
        assert setzen("Platzhalter K3", wert="3").status_code == 200
        r = abschluss(p1, pid, ergebnis="instandsetzen")
        assert r.status_code == 400 and "einen Grund" in r.json["error"], r.get_json()
        r = abschluss(p1, pid, ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        z = {x["checklist_text"]: x for x in zeilen(app, "SELECT * FROM mat_inspection_result WHERE inspection_id = ?", (pid,))}
        j = zeilen(app, "SELECT after_json FROM mat_audit WHERE entity = 'inspection' AND entity_id = ? AND "
                        "action = 'abgeschlossen'", (pid,))[0]
        assert (z["Platzhalter A2 optional"]["finding"], z["Platzhalter A2 optional"]["value"],
                z["Platzhalter A2 optional"]["note"]) == ("ok", "nein", "Platzhalter alt")
        assert z["Platzhalter A3 optional"]["finding"] == "ok"
        assert not [t for t, x in z.items() if x["finding"] == "mangel"]
        assert json.loads(j["after_json"])["maengel"] == 0
        art = w.get(f"{ART}/{a['id']}").json["artikel"]
        eintrag = next(x for x in art["pruefungen"] if x["id"] == pid)
        assert not eintrag.get("maengel"), eintrag
        b = w.get(f"{API}/ordner/{gid}/bericht").json["bericht"]
        assert b["pruefungen"]["mit_mangel"] == 0 and b["pruefungen"]["gesamt"] == 1, b["pruefungen"]
        r = w.get(f"/materialablage/export/{gid}-pruefungen-{heute().year}.csv")
        assert r.status_code == 200, r.status_code
        _kopf, csv_zeilen = csv_lesen(r.get_data())
        assert [x["Mängel"] for x in csv_zeilen] == ["0"], csv_zeilen
        _roh, zeilen_pdf = pdf_zeilen(w, pid, tmp, "p.pdf")

        def zeile(t):
            treffer = [x for x in zeilen_pdf if t in x]
            assert treffer, (t, zeilen_pdf)
            return " ".join(treffer[0].split())
        assert zeile("Platzhalter A2 optional").endswith("Ja optional Nein"), zeile("Platzhalter A2 optional")
        assert "optional Platzhalter Antwort" in zeile("Platzhalter A3 optional"), zeile("Platzhalter A3 optional")
        assert zeile("Platzhalter S2 optional").endswith("optional 7"), zeile("Platzhalter S2 optional")
        assert zeile("Platzhalter B2 optional").endswith("optional 02.01.2026"), zeile("Platzhalter B2 optional")
        assert zeile("Platzhalter A1").endswith("Ja in Ordnung Ja"), zeile("Platzhalter A1")
        assert "nicht zutreffend" in zeile("Platzhalter V1")
        assert not any(x.strip() == "Nr. Mangel" or "Mangel" in x.split() for x in zeilen_pdf), [
            x for x in zeilen_pdf if "Mangel" in x]
        x = punkt(w.get(f"{API}/pruefungen/{pid}").json["pruefung"], "Platzhalter A2 optional")
        assert (x["befund"], x["wert"], x["pflicht"]) == ("ok", "nein", False)
    print("Optionale Punkte bestanden.")


# --- 6. Prüfpunkt „Länge“ ----------------------------------------------------------------------------------------------------

def laenge_aufbau(tmp):
    """Umgebung mit Katalog plus Kategorie „Seile“ (Häkchen „Artikel haben eine Länge“) mit Unterkategorie
    „Statikseile“ und dem Produkt „Seil Gamma“; Formular der Seile mit Längen- und Ja/Nein-Punkt; Gliederung mit Lager.
    (Bis Dezember 2026 test_material_laenge.aufbau.)"""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    kp = k["katalog"]
    seile = kategorie_neu(kp, "Seile", ids["psa"], default_material_kind="textil", default_interval_months=12,
                          items_have_length=True)
    statik = kategorie_neu(kp, "Statikseile", seile)
    r = kp.post(f"{API}/produkte", json={"category_id": statik, "manufacturer": "Testwerk", "model": "Seil Gamma",
                                         "article_no": "SG-1", "material_kind": "textil", "lifetime_years": 10})
    assert r.status_code == 201, r.get_json()
    form = formular_neu(kp, {"kategorie_id": seile}, "Seilprüfung Platzhalter", [
        {"gruppe": "Maße", "text": "Testpunkt Seillänge", "art": "laenge"},
        {"gruppe": "Mantel", "text": "Testpunkt Mantel", "art": "yesno", "soll": "nein"}])
    f = pruef_formulare(kp, ids)
    gid, system = gliederung(k["adm"])
    lager = ordner(k["wart"], gid, "Lager Platzhalter")
    return SimpleNamespace(app=app, k=k, ids=ids, kp=kp, seile=seile, statik=statik, seil=r.json["produkt"]["id"],
                           form=form, formulare=f, gid=gid, system=system, lager=lager, w=k["wart"], p=k["pruefer"],
                           adm=k["adm"], herst=f"{heute().year - 1}-03")


def artikel_lesen(c, iid):
    r = c.get(f"{ART}/{iid}")
    assert r.status_code == 200, r.get_json()
    return r.json["artikel"]


def setzen(c, pid, rid, **d):
    return c.put(f"{API}/pruefungen/{pid}/punkte/{rid}", json=d)


def fest(c, pid):
    r = festschreiben(c, pid, ergebnis="einsatzbereit")
    assert r.status_code == 200, r.get_json()
    return r


def journal_laenge(app, iid):
    return [(json.loads(r["before_json"]), json.loads(r["after_json"])) for r in zeilen(
        app, "SELECT before_json, after_json FROM mat_audit WHERE entity = 'item' AND entity_id = ? "
             "AND action = 'laenge_geaendert' ORDER BY id", (iid,))]


def protokoll_text(app, tmp, pid):
    zeile = protokoll_zeile(app, pid)
    return _flach(" ".join(pdf_seiten(os.path.join(tmp, zeile["pdf_path"]))))


def test_laenge_in_der_pruefung():
    """Editor: Art „laenge“ ohne Sollwert (ein Feld „kritisch“ wird übergangen). Prüfung: vorbelegt mit der
    Artikellänge; „55“ wird „55,0“; Festschreiben übernimmt den abweichenden Wert (Journal mit Verweis, Protokoll
    „57,5 m → 55,0 m“); unverändert → kein Journal, „(unverändert)“; ohne Länge am Artikel: leer und Pflicht;
    Berichtigung ebenso; ohne vorgesehene Länge: „nicht zutreffend“, Wert 409; Ergebniszeilen festgeschrieben
    unveränderlich; Lebenslauf und Meine PSA zeigen die Länge."""
    # Herkunft: test_material_laenge.py::test_pruefung_laenge (Schritt 20, Wunsch vom 22.10.2026).
    with tempfile.TemporaryDirectory() as tmp:
        t = laenge_aufbau(tmp)
        kp, w, p = t.kp, t.w, t.p
        f = kp.get(f"{API}/formulare/{t.form}").json
        assert f["editoren"]["laenge"] == "Länge (m)"
        pl = next(x for x in f["formular"]["punkte"] if x["art"] == "laenge")
        assert pl["soll"] == "" and pl["pflicht"] is True and "kritisch" not in pl
        r = kp.post(f"{API}/formular-pool", json={"kategorie_id": t.statik, "titel": "x", "punkte": [
            {"text": "Testpunkt Länge", "art": "laenge", "soll": "50", "kritisch": True}]})
        assert r.status_code == 201 and r.json["formular"]["punkte"][0]["soll"] == "", r.get_json()
        assert "kritisch" not in r.json["formular"]["punkte"][0]
        fid = formular_neu(kp, {"kategorie_id": t.statik}, "Statik Platzhalter",
                           [{"text": "Testpunkt Länge", "art": "laenge", "soll": "50"}], aktivieren=False)
        assert kp.get(f"{API}/formulare/{fid}").json["formular"]["punkte"][0]["soll"] == ""
        assert kp.delete(f"{API}/formulare/{fid}", headers=H).status_code == 200

        a = neuer_artikel(w, t.seil, t.lager, manufactured_on=t.herst, serial_no="SL-1", length_m="57,5")
        r = starten(p, a["id"])
        assert r.status_code == 201, r.get_json()
        pr = r.json["pruefung"]
        assert pr["laenge"] == {"wert": 57.5, "text": "57,5 m", "moeglich": True}, pr["laenge"]
        x = punkt(pr, "Testpunkt Seillänge")
        assert (x["befund"], x["wert"], x["soll"], x["art"]) == ("ok", "57,5", "57,5", "laenge"), x
        assert setzen(p, pr["id"], x["id"], wert="abc").status_code == 400
        assert setzen(p, pr["id"], x["id"], wert="0").status_code == 400
        r = setzen(p, pr["id"], x["id"], wert="55")
        assert r.status_code == 200 and r.json["punkt"]["wert"] == "55,0", r.get_json()
        assert setzen(p, pr["id"], x["id"], wert="55.04").json["punkt"]["wert"] == "55,0"
        assert artikel_lesen(w, a["id"])["length_m"] == 57.5
        fest(p, pr["id"])
        assert artikel_lesen(w, a["id"])["length_m"] == 55.0
        j = journal_laenge(t.app, a["id"])
        assert j == [({"length_m": 57.5}, {"length_m": 55.0, "pruefung": pr["id"], "art": "eingang"})], j
        erg = zeilen(t.app, "SELECT expected_value, value, finding FROM mat_inspection_result WHERE inspection_id = ? "
                            "AND editor = 'laenge'", (pr["id"],))[0]
        assert (erg["expected_value"], erg["value"], erg["finding"]) == ("57,5", "55,0", "ok")
        text = protokoll_text(t.app, tmp, pr["id"])
        assert "57,5 m → 55,0 m" in text, text[:2000]
        lese = p.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"]
        assert punkt(lese, "Testpunkt Seillänge")["wert"] == "55,0"
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            conn.execute("UPDATE mat_inspection_result SET value = '99,0' WHERE inspection_id = ? AND editor = 'laenge'",
                         (pr["id"],))
            raise AssertionError("festgeschriebene Ergebniszeile geändert")
        except sqlite3.IntegrityError:
            pass
        finally:
            conn.close()
        st = artikel_lesen(w, a["id"])
        assert st["laenge_text"] == "55,0 m" and any(e["action"] == "laenge_geaendert" for e in st["journal"])
        pr2 = starten(p, a["id"]).json["pruefung"]
        x2 = punkt(pr2, "Testpunkt Seillänge")
        assert (x2["wert"], x2["soll"]) == ("55,0", "55,0")
        fest(p, pr2["id"])
        assert len(journal_laenge(t.app, a["id"])) == 1 and artikel_lesen(w, a["id"])["length_m"] == 55.0
        assert "55,0 m (unverändert)" in protokoll_text(t.app, tmp, pr2["id"])
        r = p.post(f"{API}/pruefungen/{pr2['id']}/berichtigen", json={"grund": "Platzhalter: falsch gemessen"})
        assert r.status_code == 201, r.get_json()
        ber = r.json["pruefung"]
        xb = punkt(ber, "Testpunkt Seillänge")
        assert xb["wert"] == "55,0"
        assert setzen(p, ber["id"], xb["id"], wert="54,5").status_code == 200
        fest(p, ber["id"])
        assert artikel_lesen(w, a["id"])["length_m"] == 54.5
        j = journal_laenge(t.app, a["id"])
        assert len(j) == 2 and j[1] == ({"length_m": 55.0}, {"length_m": 54.5, "pruefung": ber["id"], "art": pr2["art"]}), j
        assert "55,0 m → 54,5 m" in protokoll_text(t.app, tmp, ber["id"])
        o = neuer_artikel(w, t.seil, t.lager, manufactured_on=t.herst, serial_no="SL-2")
        pro = starten(p, o["id"]).json["pruefung"]
        assert pro["laenge"] == {"wert": None, "text": "", "moeglich": True}
        xo = punkt(pro, "Testpunkt Seillänge")
        assert (xo["befund"], xo["wert"], xo["soll"]) == ("ok", "", "")
        r = festschreiben(p, pro["id"], ergebnis="einsatzbereit")
        assert r.status_code == 400 and "Testpunkt Seillänge" in r.json["error"], r.get_json()
        assert setzen(p, pro["id"], xo["id"], wert="30").status_code == 200
        fest(p, pro["id"])
        assert artikel_lesen(w, o["id"])["length_m"] == 30.0
        assert journal_laenge(t.app, o["id"]) == [({"length_m": None}, {"length_m": 30.0, "pruefung": pro["id"],
                                                                        "art": "eingang"})]
        assert "30,0 m" in protokoll_text(t.app, tmp, pro["id"]) and "→" not in protokoll_text(t.app, tmp, pro["id"])
        o2 = neuer_artikel(w, t.seil, t.lager, manufactured_on=t.herst, serial_no="SL-3", length_m="20")
        pro2 = starten(p, o2["id"]).json["pruefung"]
        xo2 = punkt(pro2, "Testpunkt Seillänge")
        assert setzen(p, pro2["id"], xo2["id"], befund="nicht_zutreffend").status_code == 200
        fest(p, pro2["id"])
        assert artikel_lesen(w, o2["id"])["length_m"] == 20.0 and not journal_laenge(t.app, o2["id"])
        formular_neu(kp, {"kategorie_id": t.ids["karabiner"]}, "Karabiner mit Länge", [
            {"text": "Testpunkt Verschluss", "art": "yesno", "soll": "ja"}, {"text": "Testpunkt Länge", "art": "laenge"}])
        hms = neuer_artikel(w, t.ids["hms"], t.lager, serial_no="HB-1")
        prh = starten(p, hms["id"]).json["pruefung"]
        assert prh["laenge"]["moeglich"] is False
        xh = punkt(prh, "Testpunkt Länge")
        assert (xh["befund"], xh["wert"], xh["soll"]) == ("nicht_zutreffend", "", "")
        r = setzen(p, prh["id"], xh["id"], wert="1")
        assert r.status_code == 409 and "keine Länge vorgesehen" in r.json["error"], r.get_json()
        fest(p, prh["id"])
        assert artikel_lesen(w, hms["id"])["length_m"] is None and not journal_laenge(t.app, hms["id"])
        assert "nicht zutreffend" in protokoll_text(t.app, tmp, prh["id"])
        r = w.get(f"/materialablage/artikel/{a['id']}/lebenslauf.pdf")
        assert r.status_code == 200
        pfad = os.path.join(tmp, "lebenslauf.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        text = _flach(" ".join(pdf_seiten(pfad)))
        assert "Länge 54,5 m" in text and "Länge geändert" in text and "57,5 m" in text, text[:3000]
        person, person_id = neues_konto(t.app, "person@example.org", name="Person Platzhalter", stufe=0)
        assert w.put(f"{ART}/{a['id']}/zuordnung", json={"user_id": person_id}).status_code == 200
        karte = person.get(f"{API}/meine-psa").json["artikel"][0]
        assert karte["id"] == a["id"] and karte["length_m"] == 54.5 and karte["laenge_text"] == "54,5 m", karte
    print("Länge in der Prüfung bestanden.")


def test_laenge_nachbesserung():
    """B1: Länge während der Prüfung geändert → 409, der Längenpunkt bekommt die neue Länge (ein eigener Messwert
    bleibt). B2: NaN, Infinity, „1e309“ → 400, kein Journal mit NaN. B3: Berichtigung behält das Soll des Originals.
    B4: ohne vorgesehene Länge nur „nicht zutreffend“; ein Mangel von vorher zählt nicht mehr, der Messwert steht in der
    Bemerkung (V5). V1: 0 ist 400. V3: höchstens ein Längenpunkt je Formular. V4: Produktwechsel ohne Länge leert sie."""
    # Herkunft: test_material_laenge.py::test_nachbesserung_pruefung (Prüfung vom 22.10.2026).
    with tempfile.TemporaryDirectory() as tmp:
        t = laenge_aufbau(tmp)
        kp, w, p = t.kp, t.w, t.p
        a = neuer_artikel(w, t.seil, t.lager, manufactured_on=t.herst, serial_no="NB-1", length_m="57,5")
        for roh in ('NaN', 'Infinity', '-Infinity', '1e309', '"1e309"', '"NaN"'):
            r = w.put(f"{ART}/{a['id']}", data='{"length_m": %s}' % roh, content_type="application/json")
            assert r.status_code == 400, (roh, r.status_code, r.get_data()[:200])
            r = w.post(ART, data='{"product_id": %d, "folder_id": %d, "serial_no": "NB-X", "length_m": %s}'
                       % (t.seil, t.lager, roh), content_type="application/json")
            assert r.status_code == 400, (roh, r.status_code, r.get_data()[:200])
        assert all("NaN" not in (x["after_json"] or "") and "Infinity" not in (x["after_json"] or "")
                   for x in zeilen(t.app, "SELECT after_json FROM mat_audit"))
        st = w.get(f"{ART}/{a['id']}")
        assert st.status_code == 200 and b"NaN" not in st.data and st.json["artikel"]["length_m"] == 57.5
        with t.app.app_context():
            from app.material.services import journal as dienst
            try:
                dienst.eintragen("item", a["id"], "geaendert", {"length_m": 1.0}, {"length_m": float("nan")}, name="Test")
                raise AssertionError("NaN im Journal angenommen")
            except ValueError:
                pass
        pr = starten(p, a["id"]).json["pruefung"]
        x = punkt(pr, "Testpunkt Seillänge")
        assert (x["wert"], x["soll"]) == ("57,5", "57,5")
        assert w.put(f"{ART}/{a['id']}", json={"length_m": "60"}).status_code == 200
        r = festschreiben(p, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 409 and "60,0 m geändert" in r.json["error"], r.get_json()
        assert artikel_lesen(w, a["id"])["length_m"] == 60.0
        x = punkt(p.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"], "Testpunkt Seillänge")
        assert (x["wert"], x["soll"]) == ("60,0", "60,0"), x
        fest(p, pr["id"])
        assert artikel_lesen(w, a["id"])["length_m"] == 60.0
        assert journal_laenge(t.app, a["id"]) == [], journal_laenge(t.app, a["id"])
        assert "60,0 m (unverändert)" in protokoll_text(t.app, tmp, pr["id"])
        pr = starten(p, a["id"]).json["pruefung"]
        x = punkt(pr, "Testpunkt Seillänge")
        assert setzen(p, pr["id"], x["id"], wert="55").status_code == 200
        assert w.put(f"{ART}/{a['id']}", json={"length_m": "58"}).status_code == 200
        r = festschreiben(p, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 409, r.get_json()
        x = punkt(p.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"], "Testpunkt Seillänge")
        assert (x["wert"], x["soll"]) == ("55,0", "58,0"), x
        fest(p, pr["id"])
        assert artikel_lesen(w, a["id"])["length_m"] == 55.0
        assert journal_laenge(t.app, a["id"])[-1] == ({"length_m": 58.0}, {"length_m": 55.0, "pruefung": pr["id"],
                                                                           "art": pr["art"]})
        assert "58,0 m → 55,0 m" in protokoll_text(t.app, tmp, pr["id"])
        b = neuer_artikel(w, t.seil, t.lager, manufactured_on=t.herst, serial_no="NB-2", length_m="57,5")
        pr = starten(p, b["id"]).json["pruefung"]
        assert setzen(p, pr["id"], punkt(pr, "Testpunkt Seillänge")["id"], wert="5").status_code == 200
        fest(p, pr["id"])
        assert artikel_lesen(w, b["id"])["length_m"] == 5.0
        r = p.post(f"{API}/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter: Tippfehler"})
        assert r.status_code == 201, r.get_json()
        ber = r.json["pruefung"]
        assert setzen(p, ber["id"], punkt(ber, "Testpunkt Seillänge")["id"], wert="57,5").status_code == 200
        fest(p, ber["id"])
        assert artikel_lesen(w, b["id"])["length_m"] == 57.5
        text = protokoll_text(t.app, tmp, ber["id"])
        assert "57,5 m (unverändert)" in text and "5,0 m → 57,5 m" not in text, text[:2000]
        assert journal_laenge(t.app, b["id"])[-1][1]["length_m"] == 57.5
        c = neuer_artikel(w, t.seil, t.lager, manufactured_on=t.herst, serial_no="NB-3", length_m="57,5")
        pr = starten(p, c["id"]).json["pruefung"]
        assert setzen(p, pr["id"], punkt(pr, "Testpunkt Seillänge")["id"], wert="50").status_code == 200
        fest(p, pr["id"])
        r = p.post(f"{API}/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter: Mantel"})
        ber = r.json["pruefung"]
        assert setzen(p, ber["id"], punkt(ber, "Testpunkt Mantel")["id"], notiz="Platzhalter").status_code == 200
        fest(p, ber["id"])
        assert artikel_lesen(w, c["id"])["length_m"] == 50.0 and len(journal_laenge(t.app, c["id"])) == 1
        assert "57,5 m → 50,0 m" in protokoll_text(t.app, tmp, ber["id"])
        d = neuer_artikel(w, t.seil, t.lager, manufactured_on=t.herst, serial_no="NB-4", length_m="20")
        pr = starten(p, d["id"]).json["pruefung"]
        xd = punkt(pr, "Testpunkt Seillänge")
        assert setzen(p, pr["id"], xd["id"], wert=0).status_code == 400
        assert setzen(p, pr["id"], xd["id"], wert="０５７").status_code == 400
        assert punkt(p.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"], "Testpunkt Seillänge")["wert"] == "20,0"
        assert setzen(p, pr["id"], xd["id"], wert="12").status_code == 200
        assert setzen(p, pr["id"], xd["id"], befund="mangel", notiz="Platzhalter: Mantel offen").status_code == 200
        assert kp.put(f"{API}/kategorien/{t.seile}", json={"items_have_length": False}).status_code == 200
        for befund in ("ok", "mangel"):
            r = setzen(p, pr["id"], xd["id"], befund=befund)
            assert r.status_code == 409 and "nicht zutreffend" in r.json["error"], r.get_json()
        r = festschreiben(p, pr["id"], ergebnis="instandsetzen")
        assert r.status_code == 400 and "Grund" in r.json["error"], r.get_json()
        fest(p, pr["id"])
        z = zeilen(t.app, "SELECT finding, value, note FROM mat_inspection_result WHERE inspection_id = ? "
                          "AND editor = 'laenge'", (pr["id"],))[0]
        assert z["finding"] == "nicht_zutreffend" and z["value"] == "" and "Gemessen: 12,0 m" in z["note"], dict(z)
        assert artikel_lesen(w, d["id"])["length_m"] == 20.0
        pr = starten(p, d["id"]).json["pruefung"]
        xd = punkt(pr, "Testpunkt Seillänge")
        assert setzen(p, pr["id"], xd["id"], befund="nicht_zutreffend").status_code == 200
        assert setzen(p, pr["id"], xd["id"], befund="ok").status_code == 409
        assert kp.put(f"{API}/kategorien/{t.seile}", json={"items_have_length": True}).status_code == 200
        r = kp.post(f"{API}/formular-pool", json={"kategorie_id": t.statik, "titel": "Zwei Längen", "punkte": [
            {"text": "Testpunkt Länge A", "art": "laenge"}, {"text": "Testpunkt Länge B", "art": "laenge"}]})
        assert r.status_code == 400 and "höchstens einen" in r.json["error"], r.get_json()
        e = neuer_artikel(w, t.seil, t.lager, manufactured_on=t.herst, serial_no="NB-5", length_m="40")
        r = w.put(f"{ART}/{e['id']}", json={"product_id": t.ids["hms"], "length_m": "40", "manufactured_on": ""})
        assert r.status_code == 200, r.get_json()
        assert artikel_lesen(w, e["id"])["length_m"] is None
    print("Länge: Nachbesserungen bestanden.")


# --- 7. Bestandteile in der Prüfung --------------------------------------------------------------------------------------------

LISTE = [{"bezeichnung": "Platzhalter Bestandteil A", "anzahl": 2}, {"bezeichnung": "Platzhalter Tasche", "anzahl": 1}]
TASCHE = "Platzhalter Tasche vorhanden"


def bestandteile_aufbau(tmp):
    """Konten, Katalog mit Formularen und ein Produkt „Lieferumfang Alpha“ (Karabiner) mit Bestandteil-Liste LISTE;
    Gliederung mit Lager. (Bis Dezember 2026 test_material_bestandteile.aufbau.)"""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], ids)
    t = SimpleNamespace(app=app, k=k, ids=ids, w=k["wart"], p=k["pruefer"], mv=k["katalog"], f=k["fuehrung"], adm=k["adm"])
    t.produkt = ok(t.mv.post(f"{API}/produkte", json={
        "category_id": ids["karabiner"], "manufacturer": "Testwerk", "model": "Lieferumfang Alpha", "article_no": "LA-1",
        "material_kind": "metall_hardware", "interval_months": 12, "bestandteile": LISTE}), 201)["produkt"]
    t.pid = t.produkt["id"]
    t.gid, t.system = gliederung(t.w)
    t.lager = ordner(t.w, t.gid, "Lager")
    t.pos = {z["bezeichnung"]: z["id"] for z in t.produkt["bestandteile"]}
    return t


def nummern(t, **werte):
    """bestandteil_nummern aus {"A1": …, "A2": …, "T": …} (A: Bestandteil A, Stück 1/2; T: Tasche)."""
    a, tasche = t.pos["Platzhalter Bestandteil A"], t.pos["Platzhalter Tasche"]
    ziel = {"A1": (a, 1), "A2": (a, 2), "T": (tasche, 1)}
    return [{"bestandteil_id": ziel[k][0], "stueck": ziel[k][1], "seriennummer": v} for k, v in werte.items()]


def pruefung_von(c, iid):
    r = starten(c, iid)
    assert r.status_code in (200, 201), r.get_json()
    return r.json["pruefung"]


def art_nummern(t, iid):
    return [z["nummern"] for z in ok(t.w.get(f"{ART}/{iid}"))["artikel"]["bestandteile"]]


def serien_von(t, pid, text):
    return punkt(ok(t.p.get(f"{API}/pruefungen/{pid}"))["pruefung"], text)["nummern"]


def nummern_setzen(t, pr, text, werte):
    return t.p.put(f"{API}/pruefungen/{pr['id']}/punkte/{punkt(pr, text)['id']}", json={"seriennummern": werte})


def test_bestandteile_zeilen():
    """Je Position eine Ja/Nein-Zeile „… vorhanden“ hinter den Formularpunkten, „(2×)“ bei mehr als einem Stück; „nein“
    ist ein Mangel mit Foto und Bemerkung; eine Liste, die sich während des Entwurfs ändert, ändert ihn nicht; Durchgang
    ebenso; Berichtigung kopiert; Protokoll-PDF."""
    # Herkunft: test_material_bestandteile.py::test_pruefung_zeilen und ::pruefung_von (Schritt 25, Wunsch vom 25.10.2026).
    with tempfile.TemporaryDirectory() as tmp:
        t = bestandteile_aufbau(tmp)
        art = neuer_artikel(t.w, t.pid, t.lager, serial_no="BT-P-1")
        pr = pruefung_von(t.p, art["id"])
        texte = [(x["gruppe"], x["text"], x["bestandteil"]) for x in pr["punkte"]]
        assert texte[-2:] == [("Bestandteile", "Platzhalter Bestandteil A (2×) vorhanden", True),
                              ("Bestandteile", "Platzhalter Tasche vorhanden", True)], texte
        assert not any(b for _, _, b in texte[:-2])
        a = punkt(pr, "Platzhalter Bestandteil A (2×) vorhanden")
        assert (a["art"], a["soll"], a["wert"], a["befund"], a["pflicht"], "kritisch" in a) == \
            ("yesno", "ja", "ja", "ok", True, False)
        assert [n["stueck"] for n in a["nummern"]] == [1, 2]
        ok(t.mv.put(f"{API}/produkte/{t.pid}/bestandteile", json={"bestandteile": LISTE + [{"bezeichnung": "Neu"}]}))
        assert len(pruefung_von(t.p, art["id"])["punkte"]) == len(pr["punkte"])
        url = f"{API}/pruefungen/{pr['id']}/punkte/{a['id']}"
        assert ok(t.p.put(url, json={"wert": "nein"}))["punkt"]["befund"] == "mangel"
        r = abschluss(t.p, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 400 and "Foto" in r.json["error"], r.get_json()
        ok(t.p.post(f"{url}/foto", headers=H, data={"file": (jpeg(), "a.jpg")}, content_type="multipart/form-data"))
        r = abschluss(t.p, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 400 and "Bemerkung" in r.json["error"], r.get_json()
        ok(t.p.put(url, json={"notiz": "Platzhalter: ein Stück fehlt"}))
        ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
        x = zeilen(t.app, "SELECT pdf_path FROM mat_inspection WHERE id = ?", (pr["id"],))[0]
        text = " ".join(" ".join(pdf_seiten(os.path.join(tmp, x["pdf_path"]))).split())
        assert "Bestandteile" in text and "Platzhalter Bestandteil A (2×) vorhanden" in text, text[-800:]
        pr2 = pruefung_von(t.p, art["id"])
        assert [x["text"] for x in pr2["punkte"] if x["bestandteil"]][-1] == "Neu vorhanden"
        ok(t.p.delete(f"{API}/pruefungen/{pr2['id']}", headers=H))
        b = ok(t.p.post(f"{API}/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter"}), 201)
        bp = ok(t.p.get(f"{API}/pruefungen/{b['pruefung']['id']}"))["pruefung"]
        assert [x["text"] for x in bp["punkte"] if x["bestandteil"]] == [x["text"] for x in pr["punkte"] if x["bestandteil"]]
        art2 = neuer_artikel(t.w, t.pid, t.lager, serial_no="BT-P-2")
        d = ok(t.w.post(f"{API}/durchgaenge", json={"folder_id": t.lager, "titel": "Platzhalter-Durchgang"}), 201)
        pr3 = ok(starten(t.p, art2["id"], durchgang_id=d["durchgang"]["id"]), 201)["pruefung"]
        assert [x["text"] for x in pr3["punkte"] if x["bestandteil"]] == \
            ["Platzhalter Bestandteil A (2×) vorhanden", "Platzhalter Tasche vorhanden", "Neu vorhanden"]
        hms = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="BT-P-3")
        assert not any(x["bestandteil"] for x in pruefung_von(t.p, hms["id"])["punkte"])
    print("Bestandteile: Prüfzeilen bestanden.")


def test_bestandteile_berichtigung_wirksamer_wert():
    """Die Berichtigung vergleicht mit dem wirksamen Wert – setzt sie die Nummer des Originals zurück, geht das in den
    Artikel; hat ein Antrag sie nach dem Original geändert, nennt das Protokoll diesen Stand als „alt“. Ein Stück, das
    sie nicht anfasst, bleibt wie im Original."""
    # Herkunft: test_material_bestandteile.py::test_berichtigung_wirksamer_wert (B2 Prüfung Ablauf, S3 Sicherheit).
    from app.material.services import antrag
    with tempfile.TemporaryDirectory() as tmp, mails(antrag):
        t = bestandteile_aufbau(tmp)
        app = t.app

        def original(sn, vorher, eingetragen):
            a = ok(t.w.post(ART, json={"product_id": t.pid, "folder_id": t.lager, "serial_no": sn,
                                       "bestandteil_nummern": nummern(t, A1="A1-FEST", T=vorher)}), 201)["artikel"]
            pr = pruefung_von(t.p, a["id"])
            ok(nummern_setzen(t, pr, TASCHE, [eingetragen]))
            ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
            return a, pr

        def berichtigen(pr, eingabe=None, a_eingabe=None):
            b = ok(t.p.post(f"{API}/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter"}), 201)["pruefung"]
            if eingabe is not None:
                ok(nummern_setzen(t, b, TASCHE, [eingabe]))
            if a_eingabe is not None:
                ok(nummern_setzen(t, b, "Platzhalter Bestandteil A (2×) vorhanden", a_eingabe))
            return b

        a, pr = original("BER-1", "ALT1", "NEU1")
        b = berichtigen(pr, "ALT1")
        assert [n["artikel"] for n in punkt(ok(t.p.get(f"{API}/pruefungen/{b['id']}"))["pruefung"],
                                            TASCHE)["nummern"]] == ["NEU1"]
        ok(festschreiben(t.p, b["id"], ergebnis="einsatzbereit"))
        assert art_nummern(t, a["id"])[1] == ["ALT1"]
        assert [(n["alt"], n["neu"]) for n in serien_von(t, b["id"], TASCHE)] == [("NEU1", "ALT1")]
        assert journal(app, a["id"], "bestandteil_nummern")[-1]["nachher"]["pruefung"] == b["id"]
        for sn, eingabe in (("BER-2", "D-NEU"), ("BER-3", "A-T")):
            a, pr = original(sn, "A-T", "P1")
            kid = ok(beantragen(t.w, a["id"], bestandteil_nummern=nummern(t, T="AN")), 201)["antrag"]["id"]
            ok(bestaetigen(t.w, kid))
            b = berichtigen(pr, eingabe)
            ok(festschreiben(t.p, b["id"], ergebnis="einsatzbereit"))
            assert art_nummern(t, a["id"])[1] == [eingabe], sn
            assert [(n["alt"], n["neu"]) for n in serien_von(t, b["id"], TASCHE)] == [("AN", eingabe)], sn
        a, pr = original("BER-4", "A-T", "P1")
        kid = ok(beantragen(t.w, a["id"], bestandteil_nummern=nummern(t, T="AN")), 201)["antrag"]["id"]
        ok(bestaetigen(t.w, kid))
        b = berichtigen(pr, "P1", a_eingabe=["A1-FEST", ""])
        ok(festschreiben(t.p, b["id"], ergebnis="einsatzbereit"))
        assert art_nummern(t, a["id"]) == [["A1-FEST", ""], ["AN"]]
        assert [(n["alt"], n["neu"]) for n in serien_von(t, b["id"], TASCHE)] == [("A-T", "P1")]
        a, pr = original("BER-5", "A-T", "P1")
        b = berichtigen(pr, "X-ZWISCHEN")
        ok(nummern_setzen(t, b, TASCHE, ["P1"]))
        ok(festschreiben(t.p, b["id"], ergebnis="einsatzbereit"))
        assert art_nummern(t, a["id"])[1] == ["P1"]
        assert [(n["alt"], n["neu"]) for n in serien_von(t, b["id"], TASCHE)] == [("A-T", "P1")]
    print("Bestandteile: Berichtigung mit wirksamem Wert bestanden.")


def test_bestandteile_nicht_uebernommen_und_wettlauf():
    """„n. z.“ mit eingetragener Nummer, gesunkene Anzahl und entfallene Position – das Protokoll hält kein „alt → neu“
    fest, das am Artikel nicht geschah. Ein Antrag, der die Nummer nach dem Eintrag des Prüfers ändert, wird nicht still
    überschrieben – 409 wie bei der Länge, danach gilt der Eintrag mit dem neuen „alt“."""
    # Herkunft: test_material_bestandteile.py::test_nicht_uebernommen_und_wettlauf (B3, B4 Prüfung Ablauf).
    from app.material.services import antrag
    with tempfile.TemporaryDirectory() as tmp, mails(antrag):
        t = bestandteile_aufbau(tmp)
        a = ok(t.w.post(ART, json={"product_id": t.pid, "folder_id": t.lager, "serial_no": "NZ-1",
                                   "bestandteil_nummern": nummern(t, T="ALT2")}), 201)["artikel"]
        pr = pruefung_von(t.p, a["id"])
        ok(nummern_setzen(t, pr, TASCHE, ["NEU2"]))
        ok(t.p.put(f"{API}/pruefungen/{pr['id']}/punkte/{punkt(pr, TASCHE)['id']}", json={"befund": "nicht_zutreffend"}))
        ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
        assert art_nummern(t, a["id"])[1] == ["ALT2"]
        assert [(n["alt"], n["neu"]) for n in serien_von(t, pr["id"], TASCHE)] == [("ALT2", None)]
        x = zeilen(t.app, "SELECT pdf_path FROM mat_inspection WHERE id = ?", (pr["id"],))[0]
        flach = " ".join(" ".join(pdf_seiten(os.path.join(tmp, x["pdf_path"]))).split()).replace("-", "")
        assert "NEU2" not in flach, flach[-600:]
        a = ok(t.w.post(ART, json={"product_id": t.pid, "folder_id": t.lager, "serial_no": "NZ-2"}), 201)["artikel"]
        pr = pruefung_von(t.p, a["id"])
        ok(nummern_setzen(t, pr, "Platzhalter Bestandteil A (2×) vorhanden", ["N-A1", "N-A2"]))
        ok(nummern_setzen(t, pr, TASCHE, ["N-T"]))
        ok(t.mv.put(f"{API}/produkte/{t.pid}/bestandteile",
                    json={"bestandteile": [{"bezeichnung": "Platzhalter Bestandteil A", "anzahl": 1}]}))
        ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
        assert art_nummern(t, a["id"]) == [["N-A1"]]
        assert [n["neu"] for n in serien_von(t, pr["id"], "Platzhalter Bestandteil A (2×) vorhanden")] == ["N-A1", None]
        assert [n["neu"] for n in serien_von(t, pr["id"], TASCHE)] == [None]
    with tempfile.TemporaryDirectory() as tmp, mails(antrag):
        t = bestandteile_aufbau(tmp)
        a = ok(t.w.post(ART, json={"product_id": t.pid, "folder_id": t.lager, "serial_no": "WL-1",
                                   "bestandteil_nummern": nummern(t, T="ALT")}), 201)["artikel"]
        ok(festschreiben(t.p, pruefung_von(t.p, a["id"])["id"], ergebnis="einsatzbereit"))
        pr = pruefung_von(t.p, a["id"])
        ok(nummern_setzen(t, pr, TASCHE, ["PRUEFER"]))
        kid = ok(beantragen(t.w, a["id"], bestandteil_nummern=nummern(t, T="ANTRAG")), 201)["antrag"]["id"]
        ok(bestaetigen(t.w, kid))
        r = festschreiben(t.p, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 409 and "während der Prüfung geändert" in r.json["error"] and \
            "Platzhalter Tasche: jetzt ANTRAG" in r.json["error"], r.get_json()
        assert art_nummern(t, a["id"])[1] == ["ANTRAG"]
        assert [(n["alt"], n["wert"]) for n in serien_von(t, pr["id"], TASCHE)] == [("ANTRAG", "PRUEFER")]
        ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
        assert art_nummern(t, a["id"])[1] == ["PRUEFER"]
        assert [(n["alt"], n["neu"]) for n in serien_von(t, pr["id"], TASCHE)] == [("ANTRAG", "PRUEFER")]
        pr = pruefung_von(t.p, a["id"])
        kid = ok(beantragen(t.w, a["id"], bestandteil_nummern=nummern(t, T="ANTRAG-2")), 201)["antrag"]["id"]
        ok(bestaetigen(t.w, kid))
        ok(nummern_setzen(t, pr, TASCHE, ["PRUEFER-2"]))
        ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
        assert [(n["alt"], n["neu"]) for n in serien_von(t, pr["id"], TASCHE)] == [("ANTRAG-2", "PRUEFER-2")]
    print("Bestandteile: nicht übernommen und Wettlauf bestanden.")


# --- 8. Migrationen -----------------------------------------------------------------------------------------------------------

def _tabelle_sql(pfad, name):
    conn = sqlite3.connect(pfad)
    try:
        return conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone()[0]
    finally:
        conn.close()


def _spalten(pfad, tabelle):
    conn = sqlite3.connect(pfad)
    try:
        return [r[1] for r in conn.execute(f"PRAGMA table_info({tabelle})")]
    finally:
        conn.close()


def _schema(pfad):
    conn = sqlite3.connect(pfad)
    try:
        return {(r[0], r[1]): r[2] for r in conn.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE "
                                                           "'sqlite_%' ORDER BY type, name")}
    finally:
        conn.close()


def _auf_stand_19(pfad):
    """Eine Datenbank auf Stand 20 so zurückbauen, wie Stand 19 sie hatte: beide Spalten weg, mat_checklist_item mit dem
    CHECK aus Schritt 1 (ohne „laenge“), Schemaversion 19 – Zeilen und Kennungen bleiben."""
    from app.material import models
    conn = sqlite3.connect(pfad)
    conn.execute("PRAGMA foreign_keys = OFF")
    with conn:
        conn.execute("ALTER TABLE mat_item DROP COLUMN length_m")
        conn.execute("ALTER TABLE mat_category DROP COLUMN items_have_length")
        alt = next(x for x in models.SCHRITT_1 if "mat_checklist_item (" in x)
        conn.execute(alt.replace("IF NOT EXISTS mat_checklist_item", "mat_checklist_item_alt"))
        # Spalten mit Namen: Seit Schritt 37 fehlt is_critical (die Fassung aus Schritt 1 hat sie, mit Vorgabe 0); die
        # Spalte untergruppe aus Schritt 39 kennt Stand 19 nicht (sie ist hier leer und kommt mit der Migration wieder).
        alt_spalten = {r[1] for r in conn.execute("PRAGMA table_info(mat_checklist_item_alt)")}
        spalten = ", ".join(r[1] for r in conn.execute("PRAGMA table_info(mat_checklist_item)") if r[1] in alt_spalten)
        conn.execute(f"INSERT INTO mat_checklist_item_alt ({spalten}) SELECT {spalten} FROM mat_checklist_item")
        conn.execute("DROP TABLE mat_checklist_item")
        conn.execute("ALTER TABLE mat_checklist_item_alt RENAME TO mat_checklist_item")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_mat_checklist_form ON mat_checklist_item(form_id, position)")
        conn.execute("UPDATE mat_meta SET wert = '19' WHERE schluessel = 'schema_version'")
    conn.close()


def test_migration_20():
    """19 → 20 mit Bestand: beide Spalten kommen dazu, mat_checklist_item wird mit dem CHECK neu aufgebaut – alle Zeilen,
    Kennungen und der Index bleiben, kein Fremdschlüssel bricht; Schema danach wie frisch; zweiter Lauf und Schritt 20
    für sich ändern nichts; bis Schritt 19 fehlen Spalten und „laenge“ im CHECK; die CHECKs greifen."""
    # Herkunft: test_material_laenge.py::test_migration_20 und ::_auf_stand_19.
    from app.material import models
    from mat_welt import bis_schritt, endversion
    with tempfile.TemporaryDirectory() as tmp:
        app19 = bis_schritt(19, nachruesten=False)(make_app, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        assert zeilen(app19, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == "19"
        assert "items_have_length" not in _spalten(pfad, "mat_category") and "length_m" not in _spalten(pfad, "mat_item")
        assert "'laenge'" not in _tabelle_sql(pfad, "mat_checklist_item")
    with tempfile.TemporaryDirectory() as tmp:
        pfad = os.path.join(tmp, "stroemis.db")
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        gid, _ = gliederung(k["adm"])
        lager = ordner(k["wart"], gid, "Lager")
        a = neuer_artikel(k["wart"], ids["hms"], lager, serial_no="MIG-20")
        pid = starten(k["pruefer"], a["id"]).json["pruefung"]["id"]
        assert festschreiben(k["pruefer"], pid, ergebnis="einsatzbereit").status_code == 200
        punkte_vorher = zeilen(app, "SELECT * FROM mat_checklist_item ORDER BY id")
        ergebnisse_vorher = zeilen(app, "SELECT id, checklist_item_id FROM mat_inspection_result ORDER BY id")
        schema_20 = _schema(pfad)
        spalten_item_20 = _spalten(pfad, "mat_item")
        tabellen = ("mat_checklist_item", "mat_inspection_result", "mat_item", "mat_category", "mat_form", "mat_audit")
        zahlen_vorher = {t: zeilen(app, f"SELECT COUNT(*) AS n FROM {t}")[0]["n"] for t in tabellen}
        assert len(punkte_vorher) >= 7 and any(r["checklist_item_id"] for r in ergebnisse_vorher)
        _auf_stand_19(pfad)
        assert "items_have_length" not in _spalten(pfad, "mat_category") and "length_m" not in _spalten(pfad, "mat_item")
        assert "'laenge'" not in _tabelle_sql(pfad, "mat_checklist_item")

        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        assert int(endversion()) >= 20
        assert "items_have_length" in _spalten(pfad, "mat_category") and "length_m" in _spalten(pfad, "mat_item")
        sql = _tabelle_sql(pfad, "mat_checklist_item")
        assert "'laenge'" in sql and "_neu" not in sql and "_alt" not in sql, sql
        assert zeilen(app, "SELECT * FROM mat_checklist_item ORDER BY id") == punkte_vorher
        assert zeilen(app, "SELECT id, checklist_item_id FROM mat_inspection_result ORDER BY id") == ergebnisse_vorher
        assert {t: zeilen(app, f"SELECT COUNT(*) AS n FROM {t}")[0]["n"] for t in tabellen} == zahlen_vorher
        schema = _schema(pfad)
        assert sorted(_spalten(pfad, "mat_item")) == sorted(spalten_item_20)
        schema.pop(("table", "mat_item"))
        schema_20.pop(("table", "mat_item"))
        assert schema == schema_20, {k: (schema.get(k), schema_20.get(k)) for k in set(schema) | set(schema_20)
                                     if schema.get(k) != schema_20.get(k)}
        assert ("index", "idx_mat_checklist_form") in schema
        conn = sqlite3.connect(pfad)
        try:
            assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
            assert conn.execute("SELECT COUNT(*) FROM mat_category WHERE items_have_length <> 0").fetchone()[0] == 0
            assert conn.execute("SELECT COUNT(*) FROM mat_item WHERE length_m IS NOT NULL").fetchone()[0] == 0
            for befehl in ("UPDATE mat_item SET length_m = 0", "UPDATE mat_item SET length_m = 10000",
                           "UPDATE mat_category SET items_have_length = 2", "UPDATE mat_checklist_item SET editor = 'x'"):
                try:
                    conn.execute(befehl)
                    raise AssertionError(befehl)
                except sqlite3.IntegrityError:
                    conn.rollback()
            conn.execute("UPDATE mat_checklist_item SET editor = 'laenge'")
            conn.execute("UPDATE mat_item SET length_m = 9999.9")
            conn.rollback()
            assert models.migrieren(conn) == models.SCHEMA_VERSION >= 20
            conn.execute("BEGIN")
            n = conn.total_changes
            models._schritt_20(conn)
            assert conn.total_changes == n
            conn.rollback()
        finally:
            conn.close()
        make_app(tmp)
        schema = _schema(pfad)
        schema.pop(("table", "mat_item"))                 # Spaltenreihenfolge seit Schritt 21, siehe oben
        assert schema == schema_20
        assert k["wart"].put(f"{ART}/{a['id']}", json={"notes": "nach der Migration"}).status_code == 200
        pid2 = starten(k["pruefer"], a["id"]).json["pruefung"]["id"]
        assert festschreiben(k["pruefer"], pid2, ergebnis="einsatzbereit").status_code == 200
        assert models.SCHRITTE[20] is models._schritt_20 and "laenge" in models.EDITOREN and "laenge" not in models.EDITOREN_1
    print("Migration 19 → 20 bestanden.")


@contextlib.contextmanager
def startprotokoll():
    out = []
    h = logging.Handler()
    h.emit = lambda r: out.append(r.getMessage())
    log = logging.getLogger("app.material.models")
    log.addHandler(h)
    try:
        yield out
    finally:
        log.removeHandler(h)


def altbestand_37(tmp):
    """Stand 37 mit Altbestand (generisch/spezifisch/formular_von) – Katalog über die Dienste, Formulare per SQL in der
    alten Form. Liefert (Pfad, Kennungen)."""
    from mat_welt import bis_schritt
    app = bis_schritt(37, nachruesten=False)(make_app, tmp)
    pfad = os.path.join(tmp, "stroemis.db")
    with app.test_request_context():
        from flask import g

        from app.material.services import katalog
        g.mat_akteur = "Test"
        ids = {}
        for name, oben in (("r1", None), ("k1", "r1"), ("k1a", "k1"), ("k2", "r1"), ("r2", None), ("k3", "r2"),
                           ("d", None)):
            ids[name] = katalog.kategorie_anlegen({"name": f"Platzhalter {name.upper()}", "parent_id": ids.get(oben)},
                                                  demo=name == "d")
        for name, kat in (("p1", "k1"), ("p2", "k1"), ("p3", "k1a"), ("p4", "k2"), ("p5", "k3"), ("p6", "k1"),
                          ("p7", "k2"), ("p8", "k3"), ("p9", "k3"), ("pd", "d"), ("pd2", "d")):
            ids[name] = katalog.produkt_anlegen({"category_id": ids[kat], "manufacturer": "Testwerk",
                                                 "model": f"Platzhalter {name.upper()}", "article_no": name.upper(),
                                                 "material_kind": "metall_hardware", "interval_months": 12})
    conn = sqlite3.connect(pfad)
    assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "37"
    assert "category_id" in [r[1] for r in conn.execute("PRAGMA table_info(mat_form)")]

    def form(spalte, ziel, version, titel, aktiv, punkte, demo=0):
        fid = conn.execute(f"INSERT INTO mat_form ({spalte}, version, title, valid_from, active, demo, created_at, "
                           "updated_at) VALUES (?,?,?,?,?,?,'2026-11-01T10:00:00+00:00','2026-11-01T10:00:00+00:00')",
                           (ziel, version, titel, "2026-11-01" if aktiv else None, aktiv, demo)).lastrowid
        for n, text in enumerate(punkte, 1):
            conn.execute("INSERT INTO mat_checklist_item (form_id, group_name, position, label, editor, mandatory, "
                         "expected_value) VALUES (?, '', ?, ?, 'yesno', 1, 'ja')", (fid, n, text))
        return fid
    ids["g1v1"] = form("category_id", ids["k1"], 1, "", 0, ["Platzhalter G1 alt"])        # benutzt, ohne Titel
    ids["g1v2"] = form("category_id", ids["k1"], 2, "Generisch K1", 1, ["Platzhalter G1"])
    ids["g3"] = form("category_id", ids["k3"], 1, "", 1, ["Platzhalter G3"])               # unbenutzt, ohne Titel
    ids["s1"] = form("product_id", ids["p1"], 1, "Spezifisch P1", 1, ["Platzhalter S1 a", "Platzhalter S1 b"])
    ids["s6"] = form("product_id", ids["p6"], 1, "", 0, ["Platzhalter S6"])                # ohne aktive Version
    ids["s9"] = form("product_id", ids["p9"], 1, "Spezifisch P9", 0, ["Platzhalter S9"])
    ids["gd"] = form("category_id", ids["d"], 1, "DEMO Platzhalter", 1, ["Platzhalter D"], demo=1)
    ids["sd"] = form("product_id", ids["pd"], 1, "DEMO spezifisch", 1, ["Platzhalter SD"], demo=1)
    for b, a in (("p2", "p1"), ("p3", "p1"), ("p4", "p1"), ("p5", "p1"), ("p8", "p9"), ("pd2", "pd")):
        conn.execute("UPDATE mat_product SET formular_von = ? WHERE id = ?", (ids[a], ids[b]))
    ordner_id = conn.execute("INSERT INTO mat_folder (name, created_at, updated_at) VALUES ('Platzhalter', 'x', 'x')").lastrowid
    item = conn.execute("INSERT INTO mat_item (product_id, folder_id, serial_no, inventory_no, qr_token, created_at, "
                        "updated_at) VALUES (?, ?, 'PLATZ-1', 'M-900001', 'platzhalter1', 'x', 'x')",
                        (ids["p6"], ordner_id)).lastrowid
    ids["pruefung"] = conn.execute("INSERT INTO mat_inspection (item_id, form_id, form_version, inspected_on, kind, "
                                   "created_at, updated_at) VALUES (?, ?, 1, '2026-11-01', 'periodisch', 'x', 'x')",
                                   (item, ids["g1v1"])).lastrowid
    conn.commit()
    conn.close()
    return pfad, ids


def _formulare(conn):
    return conn.execute("SELECT id, version, title, valid_from, active, demo, created_at FROM mat_form ORDER BY id").fetchall()


def test_migration_37_38():
    """Migration 37 → 38 mit Altbestand (generisch/spezifisch aktiv und inaktiv, Verweise in derselben Kategorie, in
    Unterkategorien, in einem anderen Baum, Quelle ohne aktive Version, Titel leer benutzt/unbenutzt, DEMO): je Produkt
    dieselbe Version, Kennungen und Prüfungen unverändert, Journal, Startprotokoll, Integrität; zweiter Lauf ändert
    nichts."""
    # Herkunft: test_material_formular_pool.py::test_migration_37_38 und ::altbestand_37.
    with tempfile.TemporaryDirectory() as tmp:
        pfad, ids = altbestand_37(tmp)
        conn = sqlite3.connect(pfad)
        from app.material import models
        vorher = models._geltend_vorher_38(conn)
        assert vorher[ids["p2"]] == vorher[ids["p5"]] == ids["s1"] and vorher[ids["p6"]] == ids["g1v2"]
        assert vorher[ids["p7"]] is None and vorher[ids["p8"]] == ids["g3"]
        formen_vorher = _formulare(conn)
        punkte_vorher = conn.execute("SELECT * FROM mat_checklist_item ORDER BY id").fetchall()
        punkt_spalten = ", ".join(r[1] for r in conn.execute("PRAGMA table_info(mat_checklist_item)"))
        pruefung_spalten = ", ".join(r[1] for r in conn.execute("PRAGMA table_info(mat_inspection)"))
        pruefung_vorher = conn.execute("SELECT * FROM mat_inspection ORDER BY id").fetchall()
        conn.close()
        with startprotokoll() as log:
            app = make_app(tmp)                                            # Start: Schritt 38
        conn = sqlite3.connect(pfad)
        conn.row_factory = sqlite3.Row
        assert (conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0]
                == str(models.SCHEMA_VERSION))
        spalten = [r[1] for r in conn.execute("PRAGMA table_info(mat_form)")]
        assert "category_id" not in spalten and "product_id" not in spalten and "formular_id" in spalten
        assert "formular_von" not in [r[1] for r in conn.execute("PRAGMA table_info(mat_product)")]
        namen = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
        assert not set(models.TRIGGER_WEG_38) & namen and "idx_mat_product_formular_von" not in namen
        assert {models._trigger_name(x) for x in models.TRIGGER_38} <= namen
        nachher = {r["id"]: r for r in conn.execute("SELECT * FROM mat_form")}
        for r in formen_vorher:
            n = nachher[r[0]]
            assert (n["version"], n["valid_from"], n["active"], n["demo"], n["created_at"]) == (r[1], r[3], r[4], r[5],
                                                                                                 r[6]), r
            if r[0] not in (ids["g3"], ids["s6"]):
                assert n["title"] == r[2], (r, dict(n))
        assert nachher[ids["g3"]]["title"] == "Prüfformular Platzhalter K3"            # M3: unbenutzt
        assert nachher[ids["s6"]]["title"] == "Prüfformular Testwerk Platzhalter P6"
        assert nachher[ids["g1v1"]]["title"] == ""                                       # M3: benutzt bleibt
        assert [tuple(r) for r in conn.execute(f"SELECT {punkt_spalten} FROM mat_checklist_item WHERE form_id IN "
                                               "(SELECT value FROM json_each(?)) ORDER BY id",
                                               (json.dumps([r[0] for r in formen_vorher]),))
                ] == [tuple(r) for r in punkte_vorher]
        assert [tuple(r) for r in conn.execute(f"SELECT {pruefung_spalten} FROM mat_inspection ORDER BY id")] == [
            tuple(r) for r in pruefung_vorher]
        heimat = {r["id"]: r for r in conn.execute("SELECT * FROM mat_formular")}
        pf = {r[0]: nachher[r[0]]["formular_id"] for r in formen_vorher}
        assert pf[ids["g1v1"]] == pf[ids["g1v2"]] and heimat[pf[ids["g1v2"]]]["category_id"] == ids["k1"]
        assert heimat[pf[ids["g1v2"]]]["herkunft"] == "Kategorie „Platzhalter K1“"
        assert heimat[pf[ids["s1"]]]["category_id"] == ids["r1"]                       # M1: gemeinsame Oberkategorie
        assert heimat[pf[ids["s6"]]]["category_id"] == ids["k1"] and heimat[pf[ids["s9"]]]["category_id"] == ids["k3"]
        assert heimat[pf[ids["gd"]]]["demo"] == 1 and heimat[pf[ids["s1"]]]["demo"] == 0
        assert all(len(r["uid"]) == 32 for r in heimat.values())
        zuw = {(r["category_id"], r["product_id"]): r["formular_id"] for r in conn.execute(
            "SELECT * FROM mat_formular_zuweisung")}
        assert zuw[(ids["k1"], None)] == pf[ids["g1v2"]] and zuw[(ids["k3"], None)] == pf[ids["g3"]]
        for p in ("p1", "p2", "p3", "p4"):
            assert zuw[(None, ids[p])] == pf[ids["s1"]], p
        assert (None, ids["p6"]) not in zuw and (None, ids["p8"]) not in zuw and (None, ids["p9"]) not in zuw   # M2
        kopie = zuw[(None, ids["p5"])]
        assert kopie not in pf.values() and heimat[kopie]["category_id"] == ids["k3"]               # M1: Kopie
        kv = conn.execute("SELECT * FROM mat_form WHERE formular_id = ?", (kopie,)).fetchone()
        assert kv["active"] == 1 and kv["title"] == "Spezifisch P1" and kv["id"] > max(r[0] for r in formen_vorher)
        assert [r["label"] for r in conn.execute("SELECT label FROM mat_checklist_item WHERE form_id = ? ORDER BY position",
                                                 (kv["id"],))] == ["Platzhalter S1 a", "Platzhalter S1 b"]
        neu = models.geltend_je_produkt(conn)
        for p, alt in vorher.items():
            if p == ids["p5"]:
                assert neu[p][0] == kv["id"]
            else:
                assert neu.get(p, (None,))[0] == alt, (p, alt, neu.get(p))
        j = conn.execute("SELECT entity, action, after_json FROM mat_audit WHERE user_name = 'Migration Schritt 38'").fetchall()
        assert sum(1 for x in j if x["entity"] == "formular" and x["action"] == "angelegt") == len(heimat)
        assert any(x["entity"] == "product" and x["action"] == "formular_zugewiesen" for x in j)
        assert any(x["entity"] == "category" and x["action"] == "standard_gesetzt" for x in j)
        assert any(x["entity"] == "formular" and x["action"] == "verschoben" for x in j)
        text = "\n".join(log)
        assert ("Schritt 38 (Materialablage): 8 Prüfformulare im Pool, 3 Standards von Kategorien, 7 Zuweisungen an "
                "Produkte" in text), text
        assert "aus einem anderen Kategorienbaum" in text and "gemeinsamen Oberkategorie" in text, text
        assert "keine aktive Version hat" in text and "ohne aktive Version" in text and "ohne Titel ist schon benutzt" in text
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        stand = [tuple(r) for t in ("mat_form", "mat_formular", "mat_formular_zuweisung", "mat_checklist_item",
                                    "mat_audit") for r in conn.execute(f"SELECT * FROM {t} ORDER BY id")]
        models._schritt_38(conn)
        conn.commit()
        assert [tuple(r) for t in ("mat_form", "mat_formular", "mat_formular_zuweisung", "mat_checklist_item",
                                   "mat_audit") for r in conn.execute(f"SELECT * FROM {t} ORDER BY id")] == stand
        conn.close()
        make_app(tmp)
        adm = anmelden(app, "admin@example.org", "geheim123")
        assert geltend(adm, ids["p8"])["quelle"] == "Standard der Kategorie „Platzhalter K3“"
        k1 = next(x for x in adm.get(f"{API}/formular-pool").json["kategorien"] if x["id"] == ids["k1"])
        assert {f["titel"] for f in k1["formulare"]} == {"Generisch K1", "Prüfformular Testwerk Platzhalter P6"}
    print("Migration 37 → 38 bestanden.")


def test_migration_38_abbruch():
    """Gälte nach dem Umbau für ein Produkt eine andere Version, bricht der Schritt ab – die Datenbank bleibt auf 37."""
    # Herkunft: test_material_formular_pool.py::test_migration_abbruch.
    with tempfile.TemporaryDirectory() as tmp:
        pfad, ids = altbestand_37(tmp)
        from app.material import models
        conn = sqlite3.connect(pfad)
        vorher = [tuple(r) for r in conn.execute("SELECT * FROM mat_form ORDER BY id")]
        echt = models.geltend_je_produkt
        models.geltend_je_produkt = lambda c: {p: (None, None, None) for p, in c.execute("SELECT id FROM mat_product")}
        try:
            models.migrieren(conn)
            raise AssertionError("kein Abbruch")
        except sqlite3.IntegrityError as exc:
            assert "anderes Prüfformular" in str(exc), exc
        finally:
            models.geltend_je_produkt = echt
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "37"
        assert [tuple(r) for r in conn.execute("SELECT * FROM mat_form ORDER BY id")] == vorher
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_formular'").fetchone()
        assert models.migrieren(conn) == models.SCHEMA_VERSION                         # danach regulär
        conn.close()
    print("Abbruch der Migration 38 bestanden.")


def test_migration_frisch():
    """Frisch: Tabellen und Trigger aus Schritt 38 (kein formular_von, Zähler katalog_stand, kein Startprotokoll ohne
    Formulare) und 39 (Spalten „untergruppe“ mit '' und der Trigger der Kopie); Schritt 39 noch einmal ändert nichts."""
    # Herkunft: test_material_formular_pool.py::test_migration_frisch, test_material_untergruppen.py::test_migration_frisch.
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        with startprotokoll() as log:
            make_app(tmp)
        assert not any("Schritt 38" in z for z in log), log
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        namen = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
        assert {"mat_formular", "mat_formular_zuweisung", "ux_mat_form_aktiv", "ux_mat_zuweisung_produkt",
                "ux_mat_zuweisung_kategorie", "trg_mat_formular_uid"} <= namen
        assert {models._trigger_name(x) for x in models.TRIGGER_38 + models.STAND_TRIGGER_38} <= namen
        assert not set(models.TRIGGER_WEG_38) & namen
        assert "formular_von" not in [r[1] for r in conn.execute("PRAGMA table_info(mat_product)")]
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'katalog_stand'").fetchone()
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == str(
            models.SCHEMA_VERSION)
        for tabelle in ("mat_checklist_item", "mat_inspection_result"):
            spalte = [r for r in conn.execute(f"PRAGMA table_info({tabelle})") if r[1] == "untergruppe"]
            assert spalte and spalte[0][2] == "TEXT" and spalte[0][3] == 1 and spalte[0][4] == "''", (tabelle, spalte)
        assert conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'trigger' AND name = 'mat_result_untergruppe'").fetchone()
        schema = conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
        models._schritt_39(conn)
        conn.commit()
        assert conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall() == schema
        conn.close()
    print("Migration frisch bestanden.")


def _auf_38(pfad):
    """Eine Datenbank von Stand 39 auf den von Stand 38 zurückbauen: Trigger und Spalten aus Schritt 39 weg,
    Schemaversion 38. Die Untergruppen sind dort alle leer – so sähe derselbe Bestand unter Stand 38 aus."""
    from app.material import models
    conn = sqlite3.connect(pfad)
    for befehl in models.TRIGGER_39:
        conn.execute(f"DROP TRIGGER IF EXISTS {models._trigger_name(befehl)}")
    for tabelle, spalte, _art in models.SPALTEN_39:
        assert not conn.execute(f"SELECT 1 FROM {tabelle} WHERE {spalte} <> ''").fetchone()
        conn.execute(f"ALTER TABLE {tabelle} DROP COLUMN {spalte}")
    conn.execute("UPDATE mat_meta SET wert = '38' WHERE schluessel = 'schema_version'")
    conn.commit()
    conn.close()


def test_migration_38_39():
    """Altbestand von Stand 38 (Formulare mit Gruppen, festgeschriebene Prüfung mit PDF): Spalten mit '' dazu, sonst
    nichts verändert, Trigger da, Protokoll unverändert; zweiter Lauf ändert nichts."""
    # Herkunft: test_material_untergruppen.py::test_migration_38_39 und ::_auf_38.
    if sqlite3.sqlite_version_info < (3, 35):
        print("Migration 38 → 39 übersprungen – SQLite ohne DROP COLUMN.")
        return
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        kp, w, p1 = k["katalog"], k["wart"], k["pruefer"]
        pf, fid = pool_neu(kp, ids["gurte"], "Platzhalter Altbestand", [dict(p, untergruppe="") for p in UNGEORDNET])
        assert zuweisen(kp, pf, kategorien=[ids["gurte"]]).status_code == 200
        gid, _ = gliederung(w)
        a = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{heute().year - 1}-01")
        pr = starten(p1, a["id"]).json["pruefung"]
        zahl = punkt(pr, "Platzhalter D2")
        assert p1.put(f"{API}/pruefungen/{pr['id']}/punkte/{zahl['id']}", json={"wert": "3"}).status_code == 200
        assert abschluss(p1, pr["id"], ergebnis="einsatzbereit").status_code == 200
        roh, _ = pdf_zeilen(w, pr["id"], tmp, "vorher.pdf")
        pfad = os.path.join(tmp, "stroemis.db")
        _auf_38(pfad)
        conn = sqlite3.connect(pfad)
        tabellen = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'mat_%' "
                                               "ORDER BY name")]
        vorher = {t: conn.execute(f"SELECT * FROM {t} ORDER BY 1").fetchall() for t in tabellen}
        spalten = {t: [r[1] for r in conn.execute(f"PRAGMA table_info({t})")] for t in tabellen}
        trigger = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'")}
        conn.close()
        assert "mat_result_untergruppe" not in trigger

        make_app(tmp)                                                             # Start: Schritt 39 (und folgende)
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == str(
            models.SCHEMA_VERSION)
        for t in tabellen:
            nachher = conn.execute(f"SELECT {', '.join(spalten[t])} FROM {t} ORDER BY 1").fetchall()
            if t == "mat_meta":
                nachher = [z for z in nachher if z[0] != "schema_version"]
                vorher[t] = [z for z in vorher[t] if z[0] != "schema_version"]
            assert nachher == vorher[t], t
        for tabelle in ("mat_checklist_item", "mat_inspection_result"):
            assert conn.execute(f"SELECT COUNT(*) FROM {tabelle} WHERE untergruppe <> ''").fetchone()[0] == 0
            assert conn.execute(f"SELECT COUNT(*) FROM {tabelle}").fetchone()[0] > 0
        neu_trigger = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger'")}
        assert neu_trigger == trigger | {"mat_result_untergruppe"}
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        stand = [tuple(r) for t in tabellen for r in conn.execute(f"SELECT * FROM {t} ORDER BY 1")]
        schema = conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
        models._schritt_39(conn)
        conn.commit()
        assert [tuple(r) for t in tabellen for r in conn.execute(f"SELECT * FROM {t} ORDER BY 1")] == stand
        assert conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall() == schema
        conn.close()
        app = make_app(tmp)
        w2 = anmelden(app, "wart@example.org", "passwort1")
        roh2, _ = pdf_zeilen(w2, pr["id"], tmp, "nachher.pdf")
        assert roh2 == roh
        punkte = w2.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"]["punkte"]
        assert [(x["gruppe"], x["untergruppe"]) for x in punkte] == [(g, "") for g, _u, _t in GEORDNET], punkte
    print("Migration 38 → 39 bestanden.")


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print(json.dumps({"ok": True}))
