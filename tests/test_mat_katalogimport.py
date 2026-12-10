"""Katalog – Teil B: Katalogaustausch und Katalogimport (app/material/services/importer.py, katalog_export.py,
importauftrag.py, routes_katalog.py mit /api/material/katalog/export…, /api/material/katalog/import…; die Befehle
flask material import-catalog und export-catalog; scripts/dev-skripte/petzl_punkte_neutral.py):
python tests/test_mat_katalogimport.py  oder  pytest tests/test_mat_katalogimport.py

Funktion „katalog“ des Plans „Tests der Materialablage nach Funktion umbauen“, Teil B (Teil A: test_mat_katalog.py).
Bis Dezember 2026 standen diese Prüfungen in test_material_katalog.py (Lieferung 4: Export als ZIP, Import, ZIP-Sicherheit,
Befunde der Durchsicht), test_material_importauftrag.py (Import im Hintergrund, 24.10.2026),
test_material_import_kategoriewechsel.py (Warnung bei Kategoriewechsel, 09.11.2026), test_plan_p5d_petzl_skript.py
(Petzl-Skript, 07.12.2026) und einzeln in test_material.py (Import über die Kommandozeile), test_material_ohne_kritisch.py
(Import mit „kritisch“) und test_material_nach_merge.py (Herkunft gekürzt); die Herkunft steht an jedem Test. Was
test_material_importauftrag.py als Quelltext von material.js prüfte (Dialog „Katalog importieren“: erst fragen, dann
hochladen mit Fortschritt, „Datei wird abgelegt …“, Fokus auf den Stand, „Übernehmen“, nach dem Neuladen Fokus auf „Bericht
ansehen“, „davon … durch Kategoriewechsel“ in älteren Berichten), steht als Ablauf im Browser in
test_mat_bestand_browser.py (Abschnitt 7, „Katalogimport“).

  1. Katalogaustausch: Export als ZIP aus Instanz A, Import in Instanz B (Rundlauf, Wiederholung, Umbenennen und
     Verschieben über die Kennung, Probelauf ohne jede Datei, DEMO bleibt draußen), Nebenwirkungen auf Artikel, Format 1
     und reine JSON-Datei, Kommandozeile, Rechte.
  2. Befunde aus der Durchsicht: Intervall wandert an das Produkt, Dokumentketten mit gleichem Titel, Formular über die
     Kennung, Namensketten, Bild an der Uploadgrenze, Herkunft gekürzt, „kritisch“ in der Datei.
  3. Sicherheit beim ZIP: Zip-Slip, Dateitypen, Größen, Packbomben, verschlüsselt und beschädigt, Inhaltsverzeichnis vor
     dem Lesen (auch Zip64).
  4. Kategorie umbenennen; Produkte wechseln die Kategorie, Kategorien werden verschoben (Warnungen, Zusammenfassung,
     Gruppen, Kommandozeile).
  5. Import im Hintergrund: Auftrag, Bericht wie synchron, Übernehmen, höchstens einer gleichzeitig, Prozess weg
     (SIGKILL), Rechte, Fehlerfälle, Aufräumen, Fortschritt, gelöschtes Konto, Plattenplatz.
  6. Petzl-Skript: Prüfformulare auf dev neutral fassen, danach per Export/Import in die Produktion.

Alle Namen, Hersteller und Prüfpunkte hier sind Platzhalter und nur für den Test da (die Petzl-Prüfpunkte kommen aus der
Recherche-Kopie im Repository)."""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
import select
import signal
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time
import warnings
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (H, PDF, WURZEL, anmelden, formular_neu, gliederung, import_abwarten, jpeg,  # noqa: E402
                      katalog_grund, katalog_zip, katalogjson, make_app, neuer_artikel, neues_konto, starten, umgebung,
                      welt_kopie)
from mat_welt import (katalog_export as exportieren, katalog_hoch as auftrag_hoch,  # noqa: E402
                      katalog_import as importieren, katalog_umschreiben as umschreiben)

REPO = WURZEL


# --- 1. Katalogaustausch: Export als ZIP, Import, Format 1 und JSON, Kommandozeile, Rechte ------------------------------


# Herkunft: test_material::KATALOG (Katalog im Format 1)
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


def png(farbe=(20, 120, 200)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), farbe).save(buf, "PNG")
    return buf.getvalue()


def sha(daten):
    return hashlib.sha256(daten).hexdigest()


def hoch(c, url, inhalt, name, **felder):
    return c.post(url, data=dict(felder, file=(io.BytesIO(inhalt), name)), headers=H, content_type="multipart/form-data")


def dateien_zaehlen(tmp):
    """Alle Dateien unter media/material – jede abgelegte Datei zählt."""
    n = 0
    for _wurzel, _ordner, namen in os.walk(os.path.join(tmp, "media", "material")):
        n += len(namen)
    return n


def zahlen(app, *tabellen):
    with app.app_context():
        from app import db
        return {t: db.query(f"SELECT COUNT(*) AS n FROM {t}", one=True)["n"] for t in tabellen}


TABELLEN = ("mat_category", "mat_product", "mat_form", "mat_formular", "mat_formular_zuweisung", "mat_checklist_item",
            "mat_product_document", "mat_audit")


def quellkatalog(k):
    """Instanz A: Kategorien, zwei Produkte (eins mit Bild), Dokumente als Datei und als Link an Produkt und Kategorie,
    ein Prüfformular als Standard von Gurte (aktiv) und eins im Pool von Karabiner (nur Entwurf), dazu ein DEMO-Teil."""
    kp = k["katalog"]
    ids = katalog_grund(k["adm"])
    assert hoch(kp, f"/api/material/produkte/{ids['gurt']}/bild", jpeg().getvalue(), "gurt.jpg").status_code == 200
    r = hoch(kp, f"/api/material/produkte/{ids['gurt']}/dokumente", PDF + b"%alpha", "anleitung.pdf",
             kind="gebrauchsanleitung", title="Anleitung Gurt Alpha", version="03/2024", valid_from="2024-03-01")
    assert r.status_code == 201, r.get_json()
    ids["gurt_dok"] = r.json["dokument_id"]
    r = kp.post(f"/api/material/produkte/{ids['hms']}/dokumente",
                json={"kind": "datenblatt", "title": "Datenblatt HMS Beta", "version": "2",
                      "url": "https://hersteller.example/hms-beta", "valid_from": "2025-01-01"})
    assert r.status_code == 201, r.get_json()
    # Abgelöst und zurückgezogen: beides kommt nicht mit.
    r = hoch(kp, f"/api/material/produkte/{ids['hms']}/dokumente", PDF + b"%alt", "alt.pdf", kind="konformitaetserklaerung",
             title="Konformität HMS", valid_from="2023-01-01")
    alt = r.json["dokument_id"]
    r = hoch(kp, f"/api/material/dokumente/{alt}/version", PDF + b"%neu", "neu.pdf", valid_from="2025-06-01")
    assert r.status_code == 201, r.get_json()
    r = kp.post(f"/api/material/produkte/{ids['hms']}/dokumente",
                json={"kind": "sonstiges", "title": "Rückzug", "url": "https://hersteller.example/weg"})
    weg = r.json["dokument_id"]
    assert kp.post(f"/api/material/dokumente/{weg}/zurueckziehen", json={}).status_code == 200
    r = hoch(kp, f"/api/material/kategorien/{ids['gurte']}/dokumente", PDF + b"%pflege", "pflege.pdf",
             kind="pflegehinweis", title="Pflegehinweis Gurte", valid_from="2024-01-01")
    assert r.status_code == 201, r.get_json()
    # Standard für Gurte, aktiv; im Pool von Karabiner einer für HMS Beta nur als Entwurf (nicht aktiv, nicht im Export).
    formular_neu(kp, {"kategorie_id": ids["gurte"]}, "Gurtprüfung (Test)", [
        {"gruppe": "Testgruppe", "text": "Testpunkt Gurt", "art": "yesno", "soll": "nein", "kritisch": True},
        {"text": "Testbemerkung", "art": "text", "pflicht": False}])
    r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["karabiner"], "titel": "HMS Beta (Entwurf)",
                                                      "punkte": [{"text": "Testpunkt Verschluss", "art": "yesno",
                                                                  "soll": "ja"}]})
    assert r.status_code == 201, r.get_json()
    ids["hms_formular"] = r.json["formular"]["id"]

    # DEMO: über die Dienste mit Kennzeichen (der Import übernimmt seit dem 04.11.2026 keins mehr) …
    with kp.application.test_request_context():
        from flask import g

        from app.material.services import katalog
        g.mat_akteur = "Test"
        baum = katalog.kategorie_anlegen({"name": "DEMO Testbaum"}, demo=True)
        unter = katalog.kategorie_anlegen({"name": "DEMO Unterbaum", "parent_id": baum,
                                           "default_material_kind": "metall_hardware", "default_interval_months": 12},
                                          demo=True)
        katalog.produkt_anlegen({"category_id": unter, "manufacturer": "DEMO-Testwerk", "model": "DEMO Teil",
                                 "article_no": "DEMO-T-1", "material_kind": "metall_hardware"}, demo=True)
        katalog.produkt_anlegen({"category_id": ids["karabiner"], "manufacturer": "DEMO-Testwerk", "model": "DEMO Karabiner",
                                 "article_no": "DEMO-K-9", "material_kind": "metall_hardware", "interval_months": 12},
                                demo=True)
        pf, vid = katalog.pool_anlegen({"kategorie_id": unter, "titel": "DEMO-Formular", "punkte": [
            {"text": "DEMO-Prüfpunkt", "art": "yesno", "soll": "ja"}]}, demo=True)
        katalog.formular_aktivieren(vid)
        katalog.zuweisung_setzen(pf, {"kategorien": [unter]})
    # … und ohne: über die Oberfläche in einer DEMO-Kategorie angelegt (trägt selbst kein Kennzeichen).
    kats = {x["name"]: x for x in kp.get("/api/material/kategorien").json["kategorien"]}
    r = kp.post("/api/material/produkte", json={"category_id": kats["DEMO Unterbaum"]["id"], "manufacturer": "Testwerk",
                                                "model": "Im DEMO-Baum", "material_kind": "metall_hardware"})
    assert r.status_code == 201, r.get_json()
    assert not r.json["produkt"]["demo"]
    assert kp.post(f"/api/material/produkte/{r.json['produkt']['id']}/dokumente",
                   json={"kind": "datenblatt", "url": "https://hersteller.example/demo"}).status_code == 201
    return ids


# Herkunft: test_material_katalog::test_rundlauf
def test_rundlauf():
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app_a, k = umgebung(tmp_a)
        kp = k["katalog"]
        ids = quellkatalog(k)

        # Vorschau: was mitkommt und was nicht.
        v = kp.get("/api/material/katalog/export/vorschau").json["export"]
        assert v["enthalten"] == {"kategorien": 3, "produkte": 2, "bilder": 1, "formulare": 1, "dokumente": 4}, v
        assert v["ausgelassen"]["kategorien"] == 2 and v["ausgelassen"]["produkte"] == 3, v
        assert v["ausgelassen"]["formulare"] == 1 and v["ausgelassen"]["dokumente"] == 1, v
        assert v["ausgelassen"]["ohne_kennzeichen"] == 1 and "DEMO Testbaum" in v["ausgelassen"]["namen"], v

        r = kp.get("/api/material/katalog/export")
        assert r.status_code == 200 and r.mimetype == "application/zip"
        assert "attachment" in r.headers["Content-Disposition"] and "Katalog_" in r.headers["Content-Disposition"]
        assert "no-store" in r.headers["Cache-Control"]
        roh = r.get_data()
        with zipfile.ZipFile(io.BytesIO(roh)) as z:
            namen = z.namelist()
            daten = json.loads(z.read("katalog.json"))
            assert "bericht.txt" in namen and "Ausgelassen (DEMO)" in z.read("bericht.txt").decode()
            for n in namen:                                   # jede Datei heißt nach ihrer Prüfsumme
                if n.startswith("dateien/"):
                    assert os.path.splitext(n.rsplit("/", 1)[1])[0] == sha(z.read(n)), n
        assert daten["format"] == "stroemis-material-katalog" and daten["version"] == 3
        text = json.dumps(daten, ensure_ascii=False)
        assert "DEMO" not in text and "Im DEMO-Baum" not in text and "Rückzug" not in text, text
        gurt = next(p for p in daten["produkte"] if p["modell"] == "Gurt Alpha")
        hms = next(p for p in daten["produkte"] if p["modell"] == "HMS Beta")
        assert gurt["bild"].startswith("dateien/bilder/") and len(gurt["uid"]) == 32 and gurt["kategorie_uid"]
        assert [d["titel"] for d in hms["dokumente"]] == ["Datenblatt HMS Beta", "Konformität HMS"], hms["dokumente"]
        assert hms["dokumente"][1]["gueltig_ab"] == "2025-06-01" and hms["dokumente"][0]["url"]
        psa = daten["kategorien"][0]
        assert psa["name"] == "PSA gegen Absturz" and [u["name"] for u in psa["unterkategorien"]] == ["Gurte", "Karabiner"]
        assert psa["unterkategorien"][0]["dokumente"][0]["datei"].startswith("dateien/dokumente/")
        # Format 3: je Formular des Pools mit aktiver Version eins, samt Zuweisungen; der Entwurf bleibt draußen (E1).
        gurte = psa["unterkategorien"][0]
        assert [(f["titel"], f["kategorie"], f["kategorie_uid"], f["standard_fuer"], f["zugewiesen"])
                for f in daten["formulare"]] == [("Gurtprüfung (Test)", ["PSA gegen Absturz", "Gurte"], gurte["uid"],
                                                  [{"kategorie": ["PSA gegen Absturz", "Gurte"],
                                                    "kategorie_uid": gurte["uid"]}], [])], daten["formulare"]
        assert len(daten["formulare"][0]["uid"]) == 32 and "aktivieren" not in daten["formulare"][0]
        assert daten["version"] == 3

        # Instanz B, leer: Probelauf schreibt nichts – weder Datenbank noch Dateien.
        app_b = make_app(tmp_b)
        b = anmelden(app_b, "admin@example.org", "geheim123")
        vorher, dateien_vorher = zahlen(app_b, *TABELLEN), dateien_zaehlen(tmp_b)
        ber = importieren(b, roh, True)
        assert not ber["gespeichert"] and not ber["fehler"] and ber["trocken"], ber
        assert ber["kategorien"]["neu"] == 3 and ber["produkte"]["neu"] == 2 and ber["formulare"]["neu"] == 1, ber
        assert ber["bilder"]["neu"] == 1 and ber["dokumente"]["neu"] == 4 and ber["zuweisungen"]["neu"] == 1, ber
        assert zahlen(app_b, *TABELLEN) == vorher and dateien_zaehlen(tmp_b) == dateien_vorher
        assert ber["herkunft"]["quelle"] == "https://strömis.de"

        # Echter Lauf: alles da, Dateien mit gleicher Prüfsumme, gleiche Kennungen.
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and not ber["fehler"], ber
        assert ber["bilder"]["neu"] == 1 and ber["dokumente"]["neu"] == 4, ber
        assert dateien_zaehlen(tmp_b) == dateien_vorher + 3 + 3     # Bild (orig, web, thumb) und drei PDF
        with app_b.app_context():
            from app import db
            from app.material.services import katalog
            p = db.query("SELECT * FROM mat_product WHERE uid = ?", (gurt["uid"],), one=True)
            assert p and p["model"] == "Gurt Alpha" and p["demo"] == 0
            with open(os.path.join(katalog.medien_dir(), "orig", p["image"]), "rb") as fh:
                assert sha(fh.read()) == os.path.splitext(gurt["bild"].rsplit("/", 1)[1])[0]
            assert os.path.isfile(os.path.join(katalog.medien_dir(), "thumb", os.path.splitext(p["image"])[0] + ".jpg"))
            docs = db.query("SELECT * FROM mat_product_document ORDER BY id")
            assert len(docs) == 4 and all(d["sha256"] for d in docs if d["file_path"])
            for d in docs:
                if d["file_path"]:
                    with open(os.path.join(katalog.dok_dir(), d["file_path"]), "rb") as fh:
                        assert sha(fh.read()) == d["sha256"]
            assert {r["uid"] for r in db.query("SELECT uid FROM mat_category")} == \
                {psa["uid"]} | {u["uid"] for u in psa["unterkategorien"]}
            assert [(f["title"], f["active"], f["demo"]) for f in db.query("SELECT * FROM mat_form")] == [
                ("Gurtprüfung (Test)", 1, 0)]
            assert katalog.formular_fuer_produkt(p["id"])["quelle"] == "Standard der Kategorie „Gurte“"
            assert db.query("SELECT COUNT(*) AS n FROM mat_audit WHERE user_name = 'Katalogimport (katalog.zip)'",
                            one=True)["n"] == 0                       # in der Anfrage: der angemeldete Nutzer
        dateien_nach = dateien_zaehlen(tmp_b)

        # Zweiter Import derselben Datei: alles unverändert, keine Datei mehr.
        ber = importieren(b, roh, False)
        assert ber["gespeichert"], ber
        for teil in ("kategorien", "produkte", "bilder"):
            assert ber[teil]["neu"] == 0 and ber[teil]["geaendert"] == 0, (teil, ber)
        assert ber["formulare"] == {"neu": 0, "unveraendert": 1} and ber["dokumente"]["unveraendert"] == 4, ber
        assert ber["zuweisungen"] == {"neu": 0, "geloest": 0, "unveraendert": 1}, ber
        assert not ber["aenderungen"] and dateien_zaehlen(tmp_b) == dateien_nach

        # In A: Produkt umbenennen, Kategorie umbenennen und verschieben, neues Bild, neue Dokumentversion.
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"model": "Gurt Alpha II"}).status_code == 200
        assert kp.put(f"/api/material/kategorien/{ids['karabiner']}", json={"name": "Verbindungsmittel",
                                                                              "parent_id": None}).status_code == 200
        assert hoch(kp, f"/api/material/produkte/{ids['gurt']}/bild", png(), "neu.png").status_code == 200
        r = hoch(kp, f"/api/material/dokumente/{ids['gurt_dok']}/version", PDF + b"%alpha2", "anleitung2.pdf",
                 version="09/2026", valid_from="2026-09-01")
        assert r.status_code == 201, r.get_json()
        roh2 = exportieren(kp)
        with app_b.app_context():
            altes_bild = db.query("SELECT image FROM mat_product WHERE uid = ?", (gurt["uid"],), one=True)["image"]
        ber = importieren(b, roh2, False)
        assert ber["gespeichert"] and not ber["fehler"], ber
        assert ber["kategorien"] == {"neu": 0, "geaendert": 1, "unveraendert": 2}, ber
        assert ber["produkte"] == {"neu": 0, "geaendert": 1, "unveraendert": 1}, ber
        assert ber["bilder"] == {"neu": 0, "geaendert": 1, "unveraendert": 0}, ber
        assert ber["dokumente"] == {"neu": 0, "neue_version": 1, "unveraendert": 3}, ber
        assert any("Verbindungsmittel" in z and "Name, Oberkategorie" in z for z in ber["aenderungen"]), ber["aenderungen"]
        with app_b.app_context():
            assert db.query("SELECT COUNT(*) AS n FROM mat_product", one=True)["n"] == 2          # keine Dublette
            assert db.query("SELECT COUNT(*) AS n FROM mat_category", one=True)["n"] == 3
            p = db.query("SELECT * FROM mat_product WHERE uid = ?", (gurt["uid"],), one=True)
            assert p["model"] == "Gurt Alpha II" and p["image"] != altes_bild
            k2 = db.query("SELECT * FROM mat_category WHERE name = 'Verbindungsmittel'", one=True)
            assert k2 and k2["parent_id"] is None
            alt = db.query("SELECT * FROM mat_product_document WHERE title = 'Anleitung Gurt Alpha' ORDER BY id", one=True)
            assert db.query("SELECT replaces_id FROM mat_product_document WHERE replaces_id = ?", (alt["id"],), one=True)
            # Das alte Bild ist weg – erst nach dem Speichern gelöscht.
            assert not os.path.exists(os.path.join(katalog.medien_dir(), "orig", altes_bild))

        # Kommandozeile: export-catalog in A, import-catalog (ZIP an „PK“ erkannt) in B.
        ziel = os.path.join(tmp_a, "export.zip")
        r = app_a.test_cli_runner().invoke(args=["material", "export-catalog", ziel])
        assert r.exit_code == 0 and "Geschrieben" in r.output and "Ausgelassen (DEMO)" in r.output, r.output
        r = app_b.test_cli_runner().invoke(args=["material", "import-catalog", ziel, "--trocken"])
        assert r.exit_code == 0 and "Trockenlauf" in r.output, r.output
        assert "Kategorien  neu 0, geaendert 0, unveraendert 3" in r.output and "Bilder      neu 0" in r.output, r.output
    print("Rundlauftest bestanden.")


# Herkunft: test_material_katalog::test_zuordnung_und_nebenwirkungen
def test_zuordnung_und_nebenwirkungen():
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app_a, ka = umgebung(tmp_a)
        app_b, kb = umgebung(tmp_b)
        ids_a = katalog_grund(ka["adm"])
        ids_b = katalog_grund(kb["adm"])                  # gleiche Namen, aber eigene Kennungen
        # In B gibt es echte Artikel der beiden Produkte.
        w = kb["wart"]
        gid, _ = gliederung(w, "OG Testdorf")          # Gliederungen legt seit Phase 2 die Verwaltung an
        assert w.post("/api/material/artikel", json={"product_id": ids_b["hms"], "folder_id": gid}).status_code == 201
        r = w.post("/api/material/artikel", json={"product_id": ids_b["gurt"], "folder_id": gid, "manufactured_on": "2024-01"})
        assert r.status_code == 201, r.get_json()

        # Erster Austausch: über Name und Dublette zugeordnet, die Kennungen kommen aus A.
        ber = importieren(kb["katalog"], exportieren(ka["katalog"]), False)
        assert ber["gespeichert"] and ber["kategorien"]["neu"] == 0 and ber["produkte"]["neu"] == 0, ber
        assert any("3 Kategorien und 2 Produkte" in h for h in ber["hinweise"]), ber["hinweise"]
        with app_a.app_context():
            from app import db
            uids_a = {r["name"]: r["uid"] for r in db.query("SELECT name, uid FROM mat_category")}
        with app_b.app_context():
            uids_b = {r["name"]: r["uid"] for r in db.query("SELECT name, uid FROM mat_category")}
            assert db.query("SELECT COUNT(*) AS n FROM mat_audit WHERE entity = 'category' AND after_json LIKE '%uid%'",
                            one=True)["n"] == 3
        assert uids_a == uids_b

        # In A: „Karabiner“ heißt jetzt „Karabiner alt“, und eine neue Kategorie bekommt den alten Namen.
        kp = ka["katalog"]
        assert kp.put(f"/api/material/kategorien/{ids_a['karabiner']}", json={"name": "Karabiner alt"}).status_code == 200
        assert kp.post("/api/material/kategorien", json={"name": "Karabiner", "parent_id": ids_a["psa"]}).status_code == 201
        # … und Nebenwirkungen: kürzeres Intervall und andere Lebensdauer.
        assert kp.put(f"/api/material/produkte/{ids_a['hms']}", json={"interval_months": 6}).status_code == 200
        assert kp.put(f"/api/material/produkte/{ids_a['gurt']}", json={"lifetime_years": 8}).status_code == 200
        roh = exportieren(kp)
        vorher = zahlen(app_b, "mat_item", "mat_audit")
        with app_b.app_context():
            faellig_vorher = db.query("SELECT next_due_on FROM mat_item WHERE product_id = ?", (ids_b["hms"],), one=True)
        ber = importieren(kb["katalog"], roh, True)
        assert not ber["fehler"], ber
        assert ber["kategorien"] == {"neu": 1, "geaendert": 1, "unveraendert": 2}, ber
        warn = " | ".join(ber["warnungen"])
        assert "HMS Beta" in warn and "Prüfintervall 12 → 6 Monate" in warn and "bei 1 rückt die nächste Prüfung vor" in warn, warn
        assert "Gurt Alpha" in warn and "Lebensdauer 10 → 8 Jahre" in warn and "ändert sich das Lebensende" in warn, warn
        assert zahlen(app_b, "mat_item", "mat_audit") == vorher          # der Probelauf hat nichts geschrieben
        ber = importieren(kb["katalog"], roh, False)
        assert ber["gespeichert"], ber
        with app_b.app_context():
            assert db.query("SELECT next_due_on FROM mat_item WHERE product_id = ?", (ids_b["hms"],), one=True) != faellig_vorher
            assert {r["name"] for r in db.query("SELECT name FROM mat_category")} == \
                {"PSA gegen Absturz", "Gurte", "Karabiner", "Karabiner alt"}
            alt = db.query("SELECT * FROM mat_category WHERE name = 'Karabiner alt'", one=True)
            assert alt["id"] == ids_b["karabiner"]                 # die alte, mit ihrem Produkt
            assert db.query("SELECT category_id FROM mat_product WHERE id = ?", (ids_b["hms"],), one=True)["category_id"] == alt["id"]

        # Materialart wechselt in A, in B gibt es Artikel: klarer Fehler mit Produktnamen, nichts gespeichert.
        assert kp.put(f"/api/material/produkte/{ids_a['gurt']}", json={"material_kind": "sonstiges",
                                                                       "lifetime_source": "Testangabe"}).status_code == 200
        vorher = zahlen(app_b, *TABELLEN)
        ber = importieren(kb["katalog"], exportieren(kp), False)
        assert not ber["gespeichert"] and len(ber["fehler"]) == 1, ber
        assert "Gurt Alpha" in ber["fehler"][0] and "Materialart" in ber["fehler"][0] and "1 Artikel" in ber["fehler"][0], ber
        assert zahlen(app_b, *TABELLEN) == vorher
    print("Zuordnungs- und Nebenwirkungstest bestanden.")


# Herkunft: test_material_katalog::test_format1_und_json
def test_format1_und_json():
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        ber = importieren(c, json.dumps(KATALOG).encode(), False, "katalog.json")
        assert ber["gespeichert"] and ber["version"] == 1, ber
        assert ber["kategorien"]["neu"] == 5 and ber["produkte"]["neu"] == 2 and ber["formulare"]["neu"] == 2, ber
        ber = importieren(c, json.dumps(KATALOG).encode(), False, "katalog.json")
        assert ber["kategorien"]["unveraendert"] == 5 and ber["formulare"]["unveraendert"] == 2, ber
        # Format 2 ohne Dateien (Links) geht auch als reine JSON-Datei; eine ungültige Kennung ist ein Fehler.
        k2 = _katalog()
        k2["produkte"][0]["dokumente"] = [{"art": "datenblatt", "titel": "Online", "url": "https://hersteller.example/zw"}]
        ber = importieren(c, json.dumps(k2).encode(), False, "katalog.json")
        assert ber["gespeichert"] and ber["dokumente"]["neu"] == 1 and ber["version"] == 2, ber
        k2["produkte"][0]["uid"] = "nicht-hex"
        ber = importieren(c, json.dumps(k2).encode(), False, "katalog.json")
        assert not ber["gespeichert"] and "Katalogkennung" in ber["fehler"][0], ber
        k2["produkte"][0]["uid"] = k2["kategorien"][0]["uid"] = "c" * 32
        k2["produkte"].append(dict(k2["produkte"][0], modell="Zwilling", artikelnummer="ZW-2"))
        ber = importieren(c, json.dumps(k2).encode(), False, "katalog.json")
        assert "mehrfach" in ber["fehler"][0] and "produkte[0], produkte[1]" in ber["fehler"][0], ber
        # Unbekannt ist erst Version 4 (Format 3 seit dem Formular-Pool, Schritt 38).
        assert importieren(c, json.dumps({"format": "stroemis-material-katalog", "version": 4}).encode(), True,
                           "x.json")["fehler"]
        assert not importieren(c, json.dumps({"format": "stroemis-material-katalog", "version": 3}).encode(), True,
                               "x.json")["fehler"]

        # Über die Kennung: Ober- und Unterkategorie tauschen die Plätze – ohne Zyklus, ohne neue Kategorie.
        def baum(aussen, innen):
            return {"format": "stroemis-material-katalog", "version": 2, "kategorien": [
                {"uid": aussen[0], "name": aussen[1], "unterkategorien": [{"uid": innen[0], "name": innen[1]}]}]}
        ober, unter = ("d" * 32, "Tauschober"), ("e" * 32, "Tauschunter")
        assert importieren(c, json.dumps(baum(ober, unter)).encode(), False, "k.json")["kategorien"]["neu"] == 2
        ber = importieren(c, json.dumps(baum(unter, ober)).encode(), False, "k.json")
        assert ber["gespeichert"] and ber["kategorien"] == {"neu": 0, "geaendert": 2, "unveraendert": 0}, ber
        with app.app_context():
            from app import db
            k = {r["uid"]: r for r in db.query("SELECT * FROM mat_category WHERE uid IN (?, ?)", (ober[0], unter[0]))}
            assert k[unter[0]]["parent_id"] is None and k[ober[0]]["parent_id"] == k[unter[0]]["id"]
        # Eine Kategorie in ihrem eigenen Teilbaum ginge nur mit derselben Kennung zweimal – abgewiesen.
        zyklus = baum(ober, (ober[0], "Noch einmal"))
        ber = importieren(c, json.dumps(zyklus).encode(), False, "k.json")
        assert not ber["gespeichert"] and "mehrfach" in ber["fehler"][0], ber
    print("Format-1-Test bestanden.")


# Herkunft: test_material::test_import
def test_import_kommandozeile():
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


# Herkunft: test_material_katalog::test_rechte
def test_austausch_rechte():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        roh = json.dumps(KATALOG).encode()
        for rolle in ("fuehrung", "wart", "pruefer", "nutzer"):
            c = k[rolle]
            assert c.get("/api/material/katalog/export").status_code == 403, rolle
            assert c.get("/api/material/katalog/export/vorschau").status_code == 403, rolle
            assert hoch(c, "/api/material/katalog/import", roh, "k.json", trocken="1").status_code == 403, rolle
        anonym = app.test_client()
        assert anonym.get("/api/material/katalog/export").status_code == 401
        assert hoch(anonym, "/api/material/katalog/import", roh, "k.json", trocken="1").status_code == 401
        # Ohne X-Requested-With kein Upload (CSRF), auch nicht für die Material-Verwaltung.
        r = k["katalog"].post("/api/material/katalog/import", data={"file": (io.BytesIO(roh), "k.json")},
                              content_type="multipart/form-data")
        assert r.status_code == 403
        assert k["katalog"].get("/api/material/katalog/export").status_code == 200
        import_abwarten(k["katalog"], hoch(k["katalog"], "/api/material/katalog/import", roh, "k.json", trocken="1"))
        import_abwarten(k["adm"], hoch(k["adm"], "/api/material/katalog/import", roh, "k.json", trocken="1"))
        # Die Grenze der Route steht in UPLOAD_GRENZEN (sonst gälte 1 MB).
        from app.material.routes import UPLOAD_GRENZEN
        assert UPLOAD_GRENZEN["material_api.katalog_importieren"] > 1024 ** 3
    print("Rechtetest bestanden.")


# --- 2. Befunde aus der Durchsicht --------------------------------------------------------------------------------------


def _admin(tmp):
    app = make_app(tmp)
    return app, anmelden(app, "admin@example.org", "geheim123")


# Herkunft: test_material_katalog::test_intervall_wandert_von_kategorie_ans_produkt
def test_intervall_wandert_von_kategorie_ans_produkt():
    """Die Kategorie verliert ihre Vorgabe, das Produkt bekommt in derselben Datei ein eigenes Intervall – in A gültig,
    also auch im Import. „Jedes Produkt hat ein Prüfintervall“ prüft der Import erst nach den Produkten; die Oberfläche
    prüft wie bisher, und zwar bevor sie etwas schreibt."""
    from app import db
    from app.material.services import Abgelehnt, katalog
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app_a, a = _admin(tmp_a)
        app_b, b = _admin(tmp_b)
        ids = katalog_grund(a)
        assert importieren(b, exportieren(a), False)["gespeichert"]
        assert a.put(f"/api/material/produkte/{ids['gurt']}", json={"interval_months": 24}).status_code == 200
        r = a.put(f"/api/material/kategorien/{ids['gurte']}", json={"default_interval_months": None})
        assert r.status_code == 200, r.get_json()
        roh = exportieren(a)
        ber = importieren(b, roh, True)
        assert not ber["fehler"] and ber["kategorien"]["geaendert"] == 1 and ber["produkte"]["geaendert"] == 1, ber
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and not ber["fehler"], ber
        with app_b.app_context():
            gurt_b = db.query("SELECT * FROM mat_product WHERE model = 'Gurt Alpha'", one=True)
            assert gurt_b["interval_months"] == 24
            gurte_b = db.query("SELECT * FROM mat_category WHERE name = 'Gurte'", one=True)
            assert gurte_b["default_interval_months"] is None

        # Bliebe danach wirklich ein Produkt ohne Intervall (hier eins, das es nur in B gibt), meldet der Import das an
        # der Kategorie – mit der Meldung der Oberfläche – und speichert nichts.
        assert b.put(f"/api/material/kategorien/{gurte_b['id']}", json={"default_interval_months": 12}).status_code == 200
        r = b.post("/api/material/produkte", json={"category_id": gurte_b["id"], "manufacturer": "Testwerk",
                                                   "model": "Nur in B", "material_kind": "textil", "lifetime_years": 10})
        assert r.status_code == 201, r.get_json()
        vorher = zahlen(app_b, *TABELLEN)
        ber = importieren(b, roh, False)
        assert not ber["gespeichert"] and len(ber["fehler"]) == 1, ber
        assert ber["fehler"][0].startswith("kategorien[0].unterkategorien[0] (Gurte): Danach hätten diese Produkte kein "
                                           "Prüfintervall mehr: Testwerk Nur in B"), ber
        assert zahlen(app_b, *TABELLEN) == vorher

        # Die Oberfläche lehnt wie bisher ab – und hat vorher nichts geschrieben, auch nicht in einer äußeren
        # Transaktion, in der ein halber Stand sonst stehen bliebe.
        assert a.put(f"/api/material/kategorien/{ids['gurte']}", json={"default_interval_months": 12}).status_code == 200
        assert a.put(f"/api/material/produkte/{ids['gurt']}", json={"interval_months": None}).status_code == 200
        r = a.put(f"/api/material/kategorien/{ids['gurte']}", json={"default_interval_months": None})
        assert r.status_code == 409 and "kein Prüfintervall mehr: Testwerk Gurt Alpha" in r.json["error"], r.get_json()
        with app_a.app_context():
            with db.transaction():
                try:
                    katalog.kategorie_aendern(ids["gurte"], {"default_interval_months": None})
                    raise AssertionError("Die Kategorie verlor ihre Vorgabe, obwohl ein Produkt sie braucht.")
                except Abgelehnt as exc:
                    assert exc.code == 409 and "Gurt Alpha" in str(exc), exc
                assert katalog.kategorie(ids["gurte"])["default_interval_months"] == 12
            # Verschoben unter eine Oberkategorie ohne Vorgabe – dieselbe Regel, ebenfalls vor dem Schreiben geprüft.
            with db.transaction():
                try:
                    katalog.kategorie_aendern(ids["gurte"], {"default_interval_months": None,
                                                             "parent_id": ids["karabiner"]})
                    raise AssertionError("Verschoben ohne Intervall.")
                except Abgelehnt as exc:
                    assert exc.code == 409, exc
                assert katalog.kategorie(ids["gurte"])["parent_id"] == ids["psa"]
    print("Intervall-Reihenfolgetest bestanden.")


def _ohne_vorgaenger(daten):
    for p in daten["produkte"]:
        for x in p.get("dokumente", []):
            x.pop("vorgaenger", None)


# Herkunft: test_material_katalog::test_dokumentketten_mit_gleichem_titel
def test_dokumentketten_mit_gleichem_titel():
    """Zwei aktuelle Dokumente gleicher Art und gleichen Titels an einem Produkt (Fassung de als Datei, en als Link)
    bekommen beide eine neue Version. Der Export nennt je Dokument seine früheren Versionen, der Import hängt damit jede
    neue Version an ihre eigene Kette. Ohne diese Angabe (ältere Exporte) nur, wenn es eindeutig ist – sonst ein
    Fehler „mehrdeutig“ statt über Kreuz verknüpfter Ketten."""
    from app import db
    for de2, en2 in (("2024-06-01", "2025-06-01"), ("2025-06-01", "2025-07-01")):
        with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
            app_a, a = _admin(tmp_a)
            app_b, b = _admin(tmp_b)
            ids = katalog_grund(a)
            url = f"/api/material/produkte/{ids['gurt']}/dokumente"
            r = hoch(a, url, PDF + b"%de-1", "db.pdf", kind="datenblatt", title="Datenblatt", version="de",
                     valid_from="2024-01-01")
            assert r.status_code == 201, r.get_json()
            de = r.json["dokument_id"]
            r = a.post(url, json={"kind": "datenblatt", "title": "Datenblatt", "version": "en",
                                  "url": "https://hersteller.example/db-en", "valid_from": "2025-01-01"})
            assert r.status_code == 201, r.get_json()
            en = r.json["dokument_id"]
            assert importieren(b, exportieren(a), False)["gespeichert"]
            r = hoch(a, f"/api/material/dokumente/{de}/version", PDF + b"%de-2", "db.pdf", version="de2", valid_from=de2)
            assert r.status_code == 201, r.get_json()
            r = a.post(f"/api/material/dokumente/{en}/version", json={"url": "https://hersteller.example/db-en-2",
                                                                       "version": "en2", "valid_from": en2})
            assert r.status_code == 201, r.get_json()
            roh = exportieren(a)
            gurt = next(p for p in katalogjson(roh)["produkte"] if p["modell"] == "Gurt Alpha")
            docs = {d["version"]: d for d in gurt["dokumente"]}
            assert docs["de2"]["vorgaenger"] == [{"sha256": sha(PDF + b"%de-1")}], docs
            assert docs["en2"]["vorgaenger"] == [{"url": "https://hersteller.example/db-en", "version": "en"}], docs

            # Ohne „vorgaenger“: eindeutig nur, wenn bei Beginn der neuen Version genau eins der beiden schon gilt.
            ber = importieren(b, umschreiben(roh, _ohne_vorgaenger), True)
            if de2 < "2025-01-01":
                assert not ber["fehler"] and ber["dokumente"]["neue_version"] == 2, ber
            else:
                assert ber["fehler"] and all("Mehrdeutig" in f and "„Datenblatt“" in f for f in ber["fehler"]), ber

            ber = importieren(b, roh, False)
            assert ber["gespeichert"] and not ber["fehler"], ber
            assert ber["dokumente"] == {"neu": 0, "neue_version": 2, "unveraendert": 0}, ber
            with app_b.app_context():
                alle = {x["id"]: x for x in db.query("SELECT * FROM mat_product_document")}
                kette = {x["version"]: alle[x["replaces_id"]]["version"] for x in alle.values() if x["replaces_id"]}
                assert kette == {"de2": "de", "en2": "en"}, kette
            ber = importieren(b, roh, False)
            assert ber["dokumente"] == {"neu": 0, "neue_version": 0, "unveraendert": 2}, ber
    print("Dokumentkettentest bestanden.")


# Herkunft: test_material_katalog::test_formular_titel_und_kennung
def test_formular_titel_und_kennung():
    """Seit dem Formular-Pool (Format 3): Ein Formular findet sich in der Zielinstanz über seine uid wieder – auch nach
    einem neuen Titel (dann eine neue Version, kein zweites Formular); ein zweiter Import derselben Datei ändert nichts.
    Titel sind Pflicht – eine Datei ohne Titel (ältere Stände) bekommt „Prüfformular <Kategorie>“."""
    from app import db
    punkte1 = [{"text": "Testpunkt eins", "art": "yesno", "soll": "ja"}]

    def formulare(app):
        with app.app_context():
            return [(f["formular_id"], f["version"], f["title"], f["active"])
                    for f in db.query("SELECT * FROM mat_form ORDER BY id")]

    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app_a, a = _admin(tmp_a)
        app_b, b = _admin(tmp_b)
        ids = katalog_grund(a)
        f1 = formular_neu(a, {"kategorie_id": ids["gurte"]}, "Gurtprüfung", punkte1)
        assert importieren(b, exportieren(a), False)["gespeichert"]
        # Neue Version in A mit neuem Titel, aktiviert: in B eine neue Version desselben Formulars.
        r = a.post("/api/material/formulare", json={"formular_id": a.get(f"/api/material/formulare/{f1}").json[
            "formular"]["formular_id"], "vorlage_id": f1, "titel": "Gurtprüfung (neu)"})
        assert r.status_code == 201, r.get_json()
        assert a.post(f"/api/material/formulare/{r.json['formular']['id']}/aktivieren", json={}).status_code == 200
        roh = exportieren(a)
        assert [f["titel"] for f in katalogjson(roh)["formulare"]] == ["Gurtprüfung (neu)"]
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and ber["formulare"] == {"neu": 1, "unveraendert": 0}, ber
        for _ in range(2):
            ber = importieren(b, roh, False)
            assert ber["gespeichert"] and ber["formulare"] == {"neu": 0, "unveraendert": 1}, ber
            assert not ber["aenderungen"], ber["aenderungen"]
        assert [x[1:] for x in formulare(app_b)] == [(1, "Gurtprüfung", 0), (2, "Gurtprüfung (neu)", 1)], formulare(app_b)
        assert len({x[0] for x in formulare(app_b)}) == 1
        # Ohne Titel (eine ältere Datei, Format 1): „Prüfformular <Kategorie>“.
        alt = {"format": "stroemis-material-katalog", "version": 1, "formulare": [
            {"kategorie": ["PSA gegen Absturz", "Karabiner"], "titel": "", "punkte": punkte1}]}
        ber = importieren(b, json.dumps(alt).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"], ber
        assert any(f[2] == "Prüfformular Karabiner" and f[3] == 1 for f in formulare(app_b)), formulare(app_b)
    print("Formulartitel und Kennung bestanden.")


# Herkunft: test_material_katalog::test_namenskette
def test_namenskette():
    """„Das alte Modell bekommt einen Zusatz, das neue den alten Namen“ – bei Produkten und bei Geschwisterkategorien,
    die beide schon in B stehen, gleich in welcher Reihenfolge die Datei sie bringt; ebenso eine Artikelnummer, die
    von einem Produkt zum anderen wandert. Ein echter Tausch bleibt ein klarer Fehler."""
    from app import db
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app_a, a = _admin(tmp_a)
        app_b, b = _admin(tmp_b)
        ids = katalog_grund(a)

        def produkt(modell):
            r = a.post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                                       "model": modell, "material_kind": "metall_hardware",
                                                       "interval_months": 12})
            assert r.status_code == 201, r.get_json()
            return r.json["produkt"]["id"]

        def kategorie(name):
            r = a.post("/api/material/kategorien", json={"name": name, "parent_id": ids["psa"]})
            assert r.status_code == 201, r.get_json()
            return r.json["kategorie"]["id"]

        def aendern(*schritte):
            for url, felder in schritte:
                r = a.put(f"/api/material/{url}", json=felder)
                assert r.status_code == 200, (url, r.get_json())

        def namen(app):
            with app.app_context():
                return ({r["uid"]: (r["model"], r["article_no"]) for r in db.query("SELECT * FROM mat_product")},
                        {r["uid"]: r["name"] for r in db.query("SELECT * FROM mat_category")})

        p1, p2 = produkt("Karabiner K"), produkt("Karabiner K Neu")
        s1, s2 = kategorie("Seile"), kategorie("Seile neu")
        assert importieren(b, exportieren(a), False)["gespeichert"]
        aendern((f"produkte/{p1}", {"model": "Karabiner K 2019"}), (f"produkte/{p2}", {"model": "Karabiner K"}),
                (f"kategorien/{s1}", {"name": "Seile alt"}), (f"kategorien/{s2}", {"name": "Seile"}))
        roh = exportieren(a)
        vorher = zahlen(app_b, "mat_product", "mat_category")
        ber = importieren(b, roh, True)
        assert not ber["fehler"], ber
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and not ber["fehler"], ber
        assert ber["produkte"]["geaendert"] == 2 and ber["kategorien"]["geaendert"] == 2, ber
        assert namen(app_b) == namen(app_a) and zahlen(app_b, "mat_product", "mat_category") == vorher

        # Die Artikelnummer wandert: „HMS Beta“ (in der Datei vorn) übernimmt die, die „Karabiner K 2019“ abgibt.
        aendern((f"produkte/{p1}", {"article_no": "KK-1"}))
        assert importieren(b, exportieren(a), False)["gespeichert"]
        aendern((f"produkte/{p1}", {"article_no": "KK-1-alt"}), (f"produkte/{ids['hms']}", {"article_no": "KK-1"}))
        ber = importieren(b, exportieren(a), False)
        assert ber["gespeichert"] and not ber["fehler"] and ber["produkte"]["geaendert"] == 2, ber
        assert namen(app_b) == namen(app_a)

        # Zwei Geschwister tauschen die Namen: Das löst kein zweiter Versuch – beide Fehler, nichts gespeichert.
        aendern((f"kategorien/{s1}", {"name": "Zwischenname"}), (f"kategorien/{s2}", {"name": "Seile alt"}),
                (f"kategorien/{s1}", {"name": "Seile"}))
        vorher = zahlen(app_b, *TABELLEN)
        ber = importieren(b, exportieren(a), False)
        assert not ber["gespeichert"] and len(ber["fehler"]) == 2, ber
        assert all("gibt es an dieser Stelle schon" in f for f in ber["fehler"]), ber
        assert zahlen(app_b, *TABELLEN) == vorher
    print("Namenskettentest bestanden.")


# Herkunft: test_material_katalog::test_namenskette_grenze
def test_namenskette_grenze():
    """Zurückgestellte Einträge kommen höchstens MAX_NACHHOLRUNDEN-mal erneut dran – eine längere Kette ist ein Fehler
    mit Hinweis, statt die Schreibsperre quadratisch lange zu halten."""
    from app.material.services import importer
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app_a, a = _admin(tmp_a)
        app_b, b = _admin(tmp_b)
        ids = katalog_grund(a)
        neu = [a.post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                                      "model": m, "material_kind": "metall_hardware",
                                                      "interval_months": 12}).json["produkt"]["id"]
               for m in ("Kette A", "Kette B")]
        assert importieren(b, exportieren(a), False)["gespeichert"]
        # „Kette B“ übernimmt den Namen von „Kette A“, das „Kette Z“ heißt – in der Datei steht „Kette A“ (neu) vorn.
        assert a.put(f"/api/material/produkte/{neu[0]}", json={"model": "Kette Z"}).status_code == 200
        assert a.put(f"/api/material/produkte/{neu[1]}", json={"model": "Kette A"}).status_code == 200
        roh = exportieren(a)
        alt = importer.MAX_NACHHOLRUNDEN
        try:
            importer.MAX_NACHHOLRUNDEN = 0
            ber = importieren(b, roh, True)
            assert ber["fehler"] and "Umbenennungen warten hier aufeinander" in ber["fehler"][0], ber
        finally:
            importer.MAX_NACHHOLRUNDEN = alt
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and not ber["fehler"], ber
    print("Namenskettengrenze bestanden.")


# Herkunft: test_material_katalog::test_bild_an_der_uploadgrenze
def test_bild_an_der_uploadgrenze():
    """Ein Produktbild, das das Hochladen annimmt (begrenzt ist dort die Anfrage: BILD_MAX_BYTES + 1 MB), nimmt auch
    der Import an. Eine noch größere Datei (von früher, von Hand abgelegt) lässt der Export aus und nennt sie."""
    from PIL import Image
    from app import db
    from app.material.routes import UPLOAD_GRENZEN
    from app.material.services import importer, katalog
    buf = io.BytesIO()
    Image.frombytes("RGB", (3260, 3260), os.urandom(3260 * 3260 * 3)).save(buf, "PNG", compress_level=0)
    gross = buf.getvalue()
    assert katalog.BILD_MAX_BYTES < len(gross) < UPLOAD_GRENZEN["material_api.produkt_bild"] - 64 * 1024, len(gross)
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app_a, a = _admin(tmp_a)
        app_b, b = _admin(tmp_b)
        ids = katalog_grund(a)
        r = hoch(a, f"/api/material/produkte/{ids['gurt']}/bild", gross, "foto.png")
        assert r.status_code == 200, r.get_json()
        v = a.get("/api/material/katalog/export/vorschau").json["export"]
        assert v["enthalten"]["bilder"] == 1 and not v.get("zu_gross"), v
        roh = exportieren(a)
        ber = importieren(b, roh, True)
        assert not ber["fehler"] and ber["bilder"]["neu"] == 1, ber
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and ber["bilder"]["neu"] == 1, ber
        assert importer.BILD_MAX_IMPORT >= UPLOAD_GRENZEN["material_api.produkt_bild"]

        # Größer, als der Import annähme: Das Bild bleibt draußen (der Import ginge sonst gar nicht), Vorschau und
        # bericht.txt sagen es.
        with app_a.app_context():
            name = db.query("SELECT image FROM mat_product WHERE id = ?", (ids["gurt"],), one=True)["image"]
            with open(os.path.join(katalog.medien_dir(), "orig", name), "r+b") as fh:
                fh.truncate(importer.BILD_MAX_IMPORT + 1)
        v = a.get("/api/material/katalog/export/vorschau").json["export"]
        assert v["enthalten"]["bilder"] == 0 and len(v["zu_gross"]) == 1, v
        assert "Gurt Alpha" in v["zu_gross"][0] and "höchstens 31 MB" in v["zu_gross"][0], v
        roh = exportieren(a)
        with zipfile.ZipFile(io.BytesIO(roh)) as z:
            assert "nicht annähme" in z.read("bericht.txt").decode()
            assert not any(n.startswith("dateien/bilder/") for n in z.namelist())
        assert "bild" not in next(p for p in katalogjson(roh)["produkte"] if p["modell"] == "Gurt Alpha")
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and ber["bilder"] == {"neu": 0, "geaendert": 0, "unveraendert": 0}, ber
    print("Bildgrenzentest bestanden.")


# Herkunft: test_material_nach_merge::test_importherkunft_gekuerzt
def test_importherkunft_gekuerzt():
    """Die Herkunft einer Katalogdatei (quelle) höchstens 200 Zeichen – am Wortende mit „…“, nicht mitten im Wort."""
    from app.material.services.importer import _gekuerzt
    assert _gekuerzt("kurz", 200) == "kurz"
    lang = "Karabiner, Selbstsicherungen, Verbindungsmittel " * 10
    k = _gekuerzt(lang, 200)
    assert len(k) <= 200 and k.endswith("\u00a0…") and k[:-2] == lang[:len(k) - 2] and lang[len(k) - 2] == " ", k
    assert _gekuerzt("x" * 300, 200) == "x" * 198 + "\u00a0…"
    print("Importherkunft bestanden.")


DATEI_KRITISCH = {
    "format": "stroemis-material-katalog", "version": 1,
    "kategorien": [{"name": "Platzhalterbaum", "unterkategorien": [
        {"name": "Platzhalter-Gurte", "materialart": "sonstiges", "intervall_monate": 12}]}],
    "produkte": [],
    "formulare": [{"kategorie": ["Platzhalterbaum", "Platzhalter-Gurte"], "titel": "Platzhalter-Formular", "punkte": [
        {"gruppe": "G", "text": "Platzhalter Ja/Nein", "art": "yesno", "soll": "nein", "kritisch": True},
        {"text": "Platzhalter Text", "art": "text", "pflicht": False, "kritisch": True},
        {"text": "Platzhalter Zahl", "art": "number", "pflicht": False, "kritisch": "vielleicht"}]}]}


# Herkunft: test_material_ohne_kritisch::test_katalog_import_und_export
def test_import_ohne_kritisch():
    """Import mit „kritisch“ geht (Wert übergangen – die Spalte gibt es seit Schritt 37 nicht mehr), ein zweiter Lauf
    legt keine neue Version an; der Export schreibt „kritisch“ nicht."""
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        with app.app_context():
            from flask import g

            from app import db
            from app.material.services import importer, katalog_export
            g.mat_akteur = "Test"
            bericht = importer.importieren(DATEI_KRITISCH, quelle="Test")
            assert not bericht["fehler"], bericht["fehler"]
            formulare = db.query("SELECT * FROM mat_form")
            assert len(formulare) == 1 and formulare[0]["active"], formulare
            fid = formulare[0]["id"]
            punkte = db.query("SELECT * FROM mat_checklist_item WHERE form_id = ? ORDER BY position", (fid,))
            assert [p["label"] for p in punkte] == ["Platzhalter Ja/Nein", "Platzhalter Text", "Platzhalter Zahl"]
            assert all("is_critical" not in p for p in punkte), punkte
            # Derselbe Import ist unverändert – keine neue Version nur wegen der Marke in der Datei.
            bericht = importer.importieren(DATEI_KRITISCH, quelle="Test")
            assert not bericht["fehler"], bericht["fehler"]
            assert [f["id"] for f in db.query("SELECT id FROM mat_form")] == [fid]
            # Ohne „kritisch“ in der Datei ebenso.
            ohne = {**DATEI_KRITISCH, "formulare": [{**DATEI_KRITISCH["formulare"][0], "punkte": [
                {k: v for k, v in p.items() if k != "kritisch"} for p in DATEI_KRITISCH["formulare"][0]["punkte"]]}]}
            assert not importer.importieren(ohne, quelle="Test")["fehler"]
            assert [f["id"] for f in db.query("SELECT id FROM mat_form")] == [fid]
            # Export: Punkte ohne „kritisch“.
            daten, _, _ = katalog_export.sammeln(mit_dateien=False)
            punkte = [p for f in daten["formulare"] for p in f["punkte"]]
            assert len(punkte) == 3 and all("kritisch" not in p for p in punkte), punkte
            assert set(punkte[0]) == {"gruppe", "untergruppe", "text", "art", "pflicht", "soll"}, punkte[0]   # untergruppe: Schritt 39
            # Und zurück: der Export lässt sich wieder importieren, ohne neue Version.
            assert not importer.importieren(daten, quelle="Test")["fehler"]
            assert [f["id"] for f in db.query("SELECT id FROM mat_form")] == [fid]
    print("Katalogimport mit und Export ohne „kritisch“ bestanden.")


# --- 3. Sicherheit beim ZIP ---------------------------------------------------------------------------------------------


def _zip(eintraege, katalog=None):
    """Ein Archiv aus {Name: Inhalt}; katalog wird katalog.json."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if katalog is not None:
            z.writestr("katalog.json", json.dumps(katalog))
        for name, inhalt in eintraege.items():
            z.writestr(name, inhalt)
    return buf.getvalue()


def _verschluesselt(roh, name):
    """Das Kennzeichen „verschlüsselt“ an einem Eintrag setzen (lokaler Kopf und Inhaltsverzeichnis) – zipfile
    schreibt selbst keine verschlüsselten Einträge."""
    roh = bytearray(roh)
    with zipfile.ZipFile(io.BytesIO(bytes(roh))) as z:
        kopf = z.getinfo(name).header_offset
    roh[kopf + 6] |= 0x1
    stelle = roh.find(b"PK\x01\x02")
    while stelle >= 0:
        laenge = struct.unpack("<H", roh[stelle + 28:stelle + 30])[0]
        if roh[stelle + 46:stelle + 46 + laenge] == name.encode():
            roh[stelle + 8] |= 0x1
        stelle = roh.find(b"PK\x01\x02", stelle + 4)
    return bytes(roh)


def _katalog(bild=None, dokument=None):
    produkt = {"uid": "a" * 32, "kategorie": ["Testkategorie"], "hersteller": "Zipwerk", "modell": "Probe",
               "artikelnummer": "ZW-1", "materialart": "metall_hardware", "intervall_monate": 12}
    if bild is not None:
        produkt["bild"] = bild
    if dokument is not None:
        produkt["dokumente"] = [{"art": "datenblatt", "titel": "Testblatt", "datei": dokument}]
    return {"format": "stroemis-material-katalog", "version": 2,
            "kategorien": [{"uid": "b" * 32, "name": "Testkategorie"}], "produkte": [produkt]}


# Herkunft: test_material_katalog::test_zip_sicherheit
def test_zip_sicherheit():
    from app.material.services import importer
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        bild = jpeg().getvalue()
        vorher, dateien_vorher = zahlen(app, *TABELLEN), dateien_zaehlen(tmp)

        def fehler(roh, *teile):
            ber = importieren(c, roh, False)
            text = " | ".join(ber["fehler"])
            assert not ber["gespeichert"] and all(t in text for t in teile), (teile, ber)
            assert zahlen(app, *TABELLEN) == vorher and dateien_zaehlen(tmp) == dateien_vorher

        def abgewiesen(roh, teil):
            # Seit dem Hintergrundimport (24.10.2026) kein 400 mehr: Der Auftrag endet „fehlgeschlagen“, der Bericht
            # nennt den Grund.
            a = import_abwarten(c, hoch(c, "/api/material/katalog/import", roh, "katalog.zip", trocken="0"))
            assert a["zustand"] == "fehlgeschlagen" and teil in a["bericht"]["fehler"][0], a
            assert zahlen(app, *TABELLEN) == vorher and dateien_zaehlen(tmp) == dateien_vorher

        # Zip-Slip: Verweise nach oben, absolut oder mit Rückstrich – auch wenn der Eintrag so im Archiv steht.
        for pfad in ("../boese.jpg", "dateien/../../boese.jpg", "/tmp/boese.jpg", "dateien\\bilder\\boese.jpg"):
            fehler(_zip({pfad: bild}, _katalog(bild=pfad)), "produkte[0].bild", "Unzulässiger Dateiverweis")
        assert not os.path.exists(os.path.join(os.path.dirname(tmp), "boese.jpg"))
        # Verweis ins Leere.
        fehler(_zip({}, _katalog(bild="dateien/bilder/fehlt.jpg")), "fehlt im Archiv")
        # Falscher Dateityp: Endung, Inhalt, kein Bild.
        fehler(_zip({"dateien/bilder/x.exe": b"MZ"}, _katalog(bild="dateien/bilder/x.exe")), "kein Foto")
        fehler(_zip({"dateien/dokumente/x.pdf": b"<html>x</html>"}, _katalog(dokument="dateien/dokumente/x.pdf")),
               "produkte[0].dokumente[0]", "passt nicht zur Endung")
        fehler(_zip({"dateien/bilder/x.jpg": b"\xff\xd8\xffkein Bild"}, _katalog(bild="dateien/bilder/x.jpg")),
               "nicht als Bild lesen")
        # Übergröße: größer als die Grenze für Bilder (die des Hochladens, 30 MB + 1 MB je Anfrage) – und eine
        # Packbombe (stark gepackt) als Dokument.
        fehler(_zip({"dateien/bilder/gross.jpg": b"\0" * (32 * 1024 * 1024)}, _katalog(bild="dateien/bilder/gross.jpg")),
               "größer als 31 MB")
        fehler(_zip({"dateien/dokumente/bombe.pdf": b"%PDF-" + b"\0" * (8 * 1024 * 1024)},
                    _katalog(dokument="dateien/dokumente/bombe.pdf")), "ungewöhnlich stark gepackt")
        # Verschlüsselt (Kennzeichen im Eintrag) und beschädigt (Prüfsumme stimmt nicht).
        fehler(_verschluesselt(_zip({"dateien/bilder/v.jpg": bild}, _katalog(bild="dateien/bilder/v.jpg")),
                               "dateien/bilder/v.jpg"), "verschlüsselt")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            z.writestr("katalog.json", json.dumps(_katalog(bild="dateien/bilder/k.jpg")))
            z.writestr("dateien/bilder/k.jpg", bild)
        roh = bytearray(buf.getvalue())
        stelle = roh.find(bild[200:240])
        roh[stelle] ^= 0xFF
        fehler(bytes(roh), "beschädigt")
        # Reine JSON-Datei mit Dateiverweis.
        fehler(json.dumps(_katalog(bild="dateien/bilder/x.jpg")).encode(), "reine JSON-Datei")

        # Das Archiv als Ganzes: doppelte Namen, zu viele Einträge, zu groß entpackt, ohne katalog.json, kaputt.
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("katalog.json", json.dumps(_katalog()))
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                z.writestr("katalog.json", json.dumps(_katalog()))
        abgewiesen(buf.getvalue(), "doppelt")
        abgewiesen(_zip({"leer.txt": b"x"}), "katalog.json")
        abgewiesen(b"PK\x03\x04kaputt", "beschädigt")
        abgewiesen(_zip({}, {"x": "y" * (6 * 1024 * 1024)}), "größer als 5 MB")
        grenzen = importer.MAX_EINTRAEGE, importer.MAX_ENTPACKT
        try:
            importer.MAX_EINTRAEGE = 3
            abgewiesen(_zip({f"f{i}": b"x" for i in range(5)}, _katalog()), "Einträge")
            importer.MAX_EINTRAEGE, importer.MAX_ENTPACKT = grenzen[0], 1024
            abgewiesen(_zip({"f": b"x" * 4096}, _katalog()), "entpackt")
        finally:
            importer.MAX_EINTRAEGE, importer.MAX_ENTPACKT = grenzen
        a = import_abwarten(c, hoch(c, "/api/material/katalog/import", b"{kein json", "katalog.json", trocken="1"))
        assert a["zustand"] == "fehlgeschlagen" and "JSON" in a["bericht"]["fehler"][0], a
        assert c.post("/api/material/katalog/import", data={"trocken": "1"}, headers=H,
                      content_type="multipart/form-data").status_code == 400

        # Die Gegenprobe: dasselbe Archiv in Ordnung wird angenommen.
        ber = importieren(c, _zip({"dateien/bilder/ok.jpg": bild, "dateien/dokumente/ok.pdf": PDF},
                                  _katalog(bild="dateien/bilder/ok.jpg", dokument="dateien/dokumente/ok.pdf")), False)
        assert ber["gespeichert"] and ber["bilder"]["neu"] == 1 and ber["dokumente"]["neu"] == 1, ber
        # Ohne „trocken“ ist es ein Probelauf.
        b = import_abwarten(c, hoch(c, "/api/material/katalog/import", _zip({}, _katalog()), "katalog.zip"))["bericht"]
        assert b["trocken"] and not b["gespeichert"], b
    print("ZIP-Sicherheitstest bestanden.")


def _zip64(eintraege):
    """Ein Archiv mit Zip64-Ende-Satz, wie es Packprogramme ab 65 535 Einträgen schreiben: Im alten Ende-Satz stehen
    dann nur Platzhalter (0xFFFF Einträge, 0xFFFFFFFF Bytes), die echten Zahlen im Zip64-Satz davor."""
    grenze = zipfile.ZIP_FILECOUNT_LIMIT
    try:
        zipfile.ZIP_FILECOUNT_LIMIT = 1           # sonst schreibt zipfile den Zip64-Satz erst ab 65 535 Einträgen
        roh = bytearray(_zip(eintraege, _katalog()))
    finally:
        zipfile.ZIP_FILECOUNT_LIMIT = grenze
    assert b"PK\x06\x06" in roh
    struct.pack_into("<HHII", roh, roh.rfind(b"PK\x05\x06") + 8, 0xFFFF, 0xFFFF, 0xFFFFFFFF, 0xFFFFFFFF)
    return bytes(roh)


# Herkunft: test_material_katalog::test_zip_verzeichnis_vor_dem_lesen
def test_zip_verzeichnis_vor_dem_lesen():
    """Zahl der Einträge und Größe des Inhaltsverzeichnisses werden am Ende-Satz des Archivs geprüft, bevor zipfile das
    Verzeichnis einliest (und je Eintrag Speicher belegt) – auch im Zip64-Format."""
    from app.material.services import Abgelehnt, importer
    viele = _zip({f"f{i}": b"x" for i in range(30)}, _katalog())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:                # wenige Einträge, aber ein großes Inhaltsverzeichnis
        z.writestr("katalog.json", json.dumps(_katalog()))
        info = zipfile.ZipInfo("lang.txt")
        info.comment = b"k" * 4000
        z.writestr(info, b"x")
    lang = buf.getvalue()
    zip64 = _zip64({f"g{i}": b"x" for i in range(5)})
    geoeffnet = []
    echt = zipfile.ZipFile

    class Spion(echt):
        def __init__(self, *args, **kwargs):
            geoeffnet.append(args)
            super().__init__(*args, **kwargs)

    def lesen(roh):
        geoeffnet.clear()
        try:
            _daten, archiv = importer.datei_lesen(io.BytesIO(roh))
        except Abgelehnt as exc:
            return str(exc)
        archiv.close()
        return ""

    grenzen = importer.MAX_EINTRAEGE, getattr(importer, "MAX_VERZEICHNIS", None)
    try:
        zipfile.ZipFile = Spion
        importer.MAX_EINTRAEGE, importer.MAX_VERZEICHNIS = 10, 2000
        fehler = lesen(viele)
        assert "31 Einträge" in fehler and not geoeffnet, (fehler, geoeffnet)
        fehler = lesen(lang)
        assert "Inhaltsverzeichnis" in fehler and not geoeffnet, (fehler, geoeffnet)
        # Zip64: gezählt wird nach dem Zip64-Satz (6 Einträge), nicht nach den Platzhaltern im alten Ende-Satz.
        assert lesen(zip64) == "" and geoeffnet
        importer.MAX_EINTRAEGE = 5
        fehler = lesen(zip64)
        assert "6 Einträge" in fehler and not geoeffnet, (fehler, geoeffnet)
    finally:
        zipfile.ZipFile = echt
        importer.MAX_EINTRAEGE, importer.MAX_VERZEICHNIS = grenzen
    # Ein Archiv ohne Ende-Satz ist keins – wie bisher.
    assert "beschädigt" in lesen(b"PK\x03\x04" + b"\0" * 100)
    print("ZIP-Verzeichnistest bestanden.")


# --- 4. Kategorie umbenennen; Produkte wechseln die Kategorie, Kategorien werden verschoben -----------------------------


def _serie(name):
    """Eine Datei wie die Katalogserie (Format 2, ohne uid, nur JSON): eine Oberkategorie mit der Schlingen-Kategorie
    unter dem Namen name und zwei Platzhalterprodukten darin."""
    produkte = [{"kategorie": ["PSA (Test)", name], "hersteller": "Testwerk", "modell": modell, "artikelnummer": nr,
                 "materialart": "textil", "lebensdauer_jahre": 10, "lebensdauer_quelle": "Testquelle S. 1"}
                for modell, nr in (("Schlinge Delta", "SD-1"), ("Schlinge Epsilon", "SE-1"))]
    return json.dumps({"format": "stroemis-material-katalog", "version": 2, "kategorien": [
        {"name": "PSA (Test)", "unterkategorien": [{"name": name, "materialart": "textil", "intervall_monate": 12}]}],
        "produkte": produkte}, ensure_ascii=False).encode()


# Herkunft: test_material_katalog::test_kategorie_umbenennen
def test_kategorie_umbenennen():
    """„Textilmaterial“ heißt seit dem 09.11.2026 „Schlingen“ (README „Kategorie im Katalog umbenennen“): Umbenennen
    darf nur die Material-Verwaltung (Katalog → Kategorie → „Bearbeiten“ → „Kategorie bearbeiten“). Es ändert nur den
    Namen – Kennung, Prüfformular-Pool, Standard, Zuweisungen und Artikel bleiben, der Export schreibt den neuen Namen.
    Eine Serie mit dem neuen Namen ergibt danach „unverändert“; ein Katalog-Export von vorher (mit Kennung) benennt sie
    zurück. Eine ALTE Serie (ohne Kennung, Kategorien am Namen
    erkannt) legt „Textilmaterial“ neu an und schiebt ihre Produkte dorthin zurück: Das Produkt mit eigener Zuweisung
    verliert sie, keins hat danach ein Prüfformular – deshalb die Warnung im README, alte Dateien nicht mehr einzuspielen;
    seit dem 09.11.2026 warnt auch der Bericht."""
    from app.material.services import katalog, katalog_export
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        kp, w = k["katalog"], k["wart"]
        ber = importieren(kp, _serie("Textilmaterial"), False, name="serie.json")
        assert ber["gespeichert"] and ber["kategorien"]["neu"] == 2 and ber["produkte"]["neu"] == 2, ber
        with app.app_context():
            from app import db
            kid = db.query("SELECT id FROM mat_category WHERE name = 'Textilmaterial'", one=True)["id"]
            delta, epsilon = (db.query("SELECT id FROM mat_product WHERE model = ?", (m,), one=True)["id"]
                              for m in ("Schlinge Delta", "Schlinge Epsilon"))
        standard = formular_neu(kp, {"kategorie_id": kid}, "Schlingen-Prüfung (Test)",
                                [{"text": "Testpunkt Standard", "art": "yesno", "soll": "ja"}])
        eigenes = formular_neu(kp, {"produkt_id": epsilon}, "Epsilon-Prüfung (Test)",
                               [{"text": "Testpunkt Epsilon", "art": "yesno", "soll": "ja"}])
        gid, _ = gliederung(w, "OG Testdorf")
        artikel = w.post("/api/material/artikel", json={"product_id": delta, "folder_id": gid, "manufactured_on": "2025-01"})
        assert artikel.status_code == 201, artikel.get_json()
        with app.app_context():
            vorher = {t: db.query(f"SELECT * FROM {t} ORDER BY id") for t in (
                "mat_formular", "mat_formular_zuweisung", "mat_form", "mat_product", "mat_item")}
            uid = db.query("SELECT uid FROM mat_category WHERE id = ?", (kid,), one=True)["uid"]
        export_alt = exportieren(kp)                      # „Katalog exportieren“ vor dem Umbenennen (mit Kennungen)

        # Nur die Material-Verwaltung; der Materialwart nicht.
        assert w.put(f"/api/material/kategorien/{kid}", json={"name": "Schlingen"}).status_code == 403
        r = kp.put(f"/api/material/kategorien/{kid}", json={"name": "Schlingen"})
        assert r.status_code == 200 and r.json["kategorie"]["name"] == "Schlingen", r.get_json()
        with app.app_context():
            k_neu = db.query("SELECT * FROM mat_category WHERE id = ?", (kid,), one=True)
            assert (k_neu["name"], k_neu["uid"], k_neu["default_interval_months"]) == ("Schlingen", uid, 12), dict(k_neu)
            for t, zeilen in vorher.items():
                assert db.query(f"SELECT * FROM {t} ORDER BY id") == zeilen, t
            geltend = katalog.formular_fuer_produkt(delta)
            assert (geltend["id"], geltend["quelle"]) == (standard, "Standard der Kategorie „Schlingen“"), geltend
            assert katalog.formular_fuer_produkt(epsilon)["id"] == eigenes
            j = db.query("SELECT * FROM mat_audit WHERE entity = 'category' AND entity_id = ? ORDER BY id DESC", (kid,),
                         one=True)
            assert "Textilmaterial" in j["before_json"] and "Schlingen" in j["after_json"], dict(j)
            daten, _, _ = katalog_export.sammeln(mit_dateien=False)
            assert [u["name"] for u in daten["kategorien"][0]["unterkategorien"]] == ["Schlingen"], daten["kategorien"]
            assert {tuple(p["kategorie"]) for p in daten["produkte"]} == {("PSA (Test)", "Schlingen")}
            assert {f["kategorie"][-1] for f in daten["formulare"]} == {"Schlingen"}, daten["formulare"]

        # Die neue Serie („Schlingen“): unverändert, Formulare und Zuweisungen bleiben.
        ber = importieren(kp, _serie("Schlingen"), False, name="serie-neu.json")
        assert ber["gespeichert"] and not ber["fehler"], ber
        assert ber["kategorien"] == {"neu": 0, "geaendert": 0, "unveraendert": 2}, ber
        assert ber["produkte"]["neu"] == 0 and ber["produkte"]["geaendert"] == 0, ber
        with app.app_context():
            for t, zeilen in vorher.items():
                assert db.query(f"SELECT * FROM {t} ORDER BY id") == zeilen, t

        # Ein Katalog-Export von vor dem Umbenennen trägt die Kennung: Er findet die Kategorie und benennt sie zurück.
        ber = importieren(kp, export_alt, True)
        assert not ber["fehler"] and ber["kategorien"] == {"neu": 0, "geaendert": 1, "unveraendert": 1}, ber
        assert "Kategorie „PSA (Test) / Textilmaterial“: geändert (Name)" in ber["aenderungen"], ber["aenderungen"]

        # Eine alte Serie („Textilmaterial“): der Probelauf zeigt es – eine neue Kategorie, zwei geänderte Produkte.
        ber = importieren(kp, _serie("Textilmaterial"), True, name="serie-alt.json")
        assert not ber["fehler"], ber
        assert ber["kategorien"]["neu"] == 1 and ber["produkte"]["geaendert"] == 2, ber
        assert ber["aenderungen"] == ["Kategorie „PSA (Test) / Textilmaterial“: neu",
                                      "Produkt „Testwerk Schlinge Delta“: geändert (Kategorie)",
                                      "Produkt „Testwerk Schlinge Epsilon“: geändert (Kategorie)"], ber["aenderungen"]
        # Seit dem 09.11.2026 mit Warnung (Delta hat einen Artikel; Epsilon ohne Artikel keine), Zusammenfassung samt
        # Hinweis auf eine alte Datei und der gelösten Zuweisung an Epsilon (Abschnitt 4 unten).
        assert ber["warnungen"] == [
            "produkte[0] (Testwerk Schlinge Delta): Kategorie „Schlingen“ → „Textilmaterial“ (unter „PSA (Test)“) – "
            "betrifft 1 Artikel im Bestand; er hat danach kein Prüfformular mehr (bisher „Schlingen-Prüfung (Test)“, "
            "Standard der Kategorie „Schlingen“) und lässt sich nicht prüfen."], ber["warnungen"]
        assert ber["zuweisungen"]["geloest"] == 1, ber["zuweisungen"]
        assert ber["kategoriewechsel"]["zusammenfassung"] == (
            "2 Produkte wechseln die Kategorie – davon 1 mit Artikeln im Bestand (1 Artikel); 1 Artikel verliert sein "
            "Prüfformular, 1 Produkt-Zuweisung wird gelöst."), ber["kategoriewechsel"]
        assert ber["kategoriewechsel"]["alte_datei"].startswith(
            "Neu angelegt: „Textilmaterial“ (unter „PSA (Test)“) nimmt 2 Produkte aus „Schlingen“ auf."), ber
        ber = importieren(kp, _serie("Textilmaterial"), False, name="serie-alt.json")
        assert ber["gespeichert"], ber
        with app.app_context():
            alt = db.query("SELECT id FROM mat_category WHERE name = 'Textilmaterial'", one=True)["id"]
            assert alt != kid
            assert {r["category_id"] for r in db.query("SELECT category_id FROM mat_product")} == {alt}
            assert katalog.formular_fuer_produkt(delta) is None and katalog.formular_fuer_produkt(epsilon) is None
            assert db.query("SELECT COUNT(*) AS n FROM mat_formular WHERE category_id = ?", (kid,), one=True)["n"] == 2
            assert not db.query("SELECT 1 FROM mat_formular_zuweisung WHERE product_id = ?", (epsilon,), one=True)
            j = db.query("SELECT * FROM mat_audit WHERE entity = 'product' AND entity_id = ? AND "
                         "action = 'formular_zuweisung_geloest'", (epsilon,), one=True)
            assert j and "Produkt in eine andere Kategorie verschoben" in j["after_json"], j
    print("Kategorie umbenennen bestanden.")


PUNKT = [{"text": "Testpunkt", "art": "yesno", "soll": "ja"}]


def _datei(produkte, kategorien):
    """Eine Datei wie die Katalogserie (Format 2, ohne uid, nur JSON). produkte: (Modell, Kategoriepfad)."""
    return json.dumps({"format": "stroemis-material-katalog", "version": 2, "kategorien": kategorien, "produkte": [
        {"kategorie": list(pfad), "hersteller": "Testwerk", "modell": modell, "artikelnummer": f"T-{i}",
         "materialart": "textil", "lebensdauer_jahre": 10, "lebensdauer_quelle": "Testquelle S. 1"}
        for i, (modell, pfad) in enumerate(produkte)]}, ensure_ascii=False).encode()


def _kat(name, *unter):
    return {"name": name, "materialart": "textil", "intervall_monate": 12, "unterkategorien": list(unter)}


def _ids(app, tabelle, spalte, werte):
    from app import db
    with app.app_context():
        return [db.query(f"SELECT id FROM {tabelle} WHERE {spalte} = ?", (w,), one=True)["id"] for w in werte]


def _artikel(w, pid, gid, n=1):
    out = []
    for _ in range(n):
        r = w.post("/api/material/artikel", json={"product_id": pid, "folder_id": gid, "manufactured_on": "2025-01"})
        assert r.status_code == 201, r.get_json()
        out.append(r.json["artikel"]["id"])
    return out


def _stand(app):
    from app import db
    with app.app_context():
        return {t: db.query(f"SELECT * FROM {t} ORDER BY id") for t in (
            "mat_category", "mat_product", "mat_formular_zuweisung", "mat_formular", "mat_form", "mat_item")}


SCHLINGEN, ALT, ANDERE = ("PSA (Test)", "Schlingen (Test)"), ("PSA (Test)", "Alt (Test)"), ("PSA (Test)", "Andere (Test)")


MODELLE = ("Delta", "Epsilon", "Zeta", "Eta", "Theta")


def wechsel_aufbau(tmp):
    """Katalog wie die neue Serie: „PSA (Test)“ mit „Schlingen (Test)“ (Standard „Schlingen-Prüfung“) und „Andere
    (Test)“ (Standard „Andere-Prüfung“). Delta (2 Artikel, einer davon ausgesondert, dazu einer mehr), Epsilon (1 Artikel,
    eigene Zuweisung), Zeta (ohne Artikel, eigene Zuweisung), Eta (1 Artikel) und Theta (1 Artikel) in „Schlingen (Test)“."""
    app, k = umgebung(tmp)
    kp, w = k["katalog"], k["wart"]
    neu = _datei([(m, SCHLINGEN) for m in MODELLE], [_kat("PSA (Test)", _kat("Schlingen (Test)"), _kat("Andere (Test)"))])
    ber = importieren(kp, neu, False, name="serie-neu.json")
    assert ber["gespeichert"] and ber["produkte"]["neu"] == 5 and ber["kategoriewechsel"] is None, ber
    schlingen, andere = _ids(app, "mat_category", "name", ("Schlingen (Test)", "Andere (Test)"))
    p = dict(zip(MODELLE, _ids(app, "mat_product", "model", MODELLE)))
    formular_neu(kp, {"kategorie_id": schlingen}, "Schlingen-Prüfung (Test)", PUNKT)
    formular_neu(kp, {"kategorie_id": andere}, "Andere-Prüfung (Test)", PUNKT)
    formular_neu(kp, {"produkt_id": p["Epsilon"]}, "Epsilon-Prüfung (Test)", PUNKT)
    formular_neu(kp, {"produkt_id": p["Zeta"]}, "Zeta-Prüfung (Test)", PUNKT)
    gid, _ = gliederung(w, "OG Testdorf")
    delta = _artikel(w, p["Delta"], gid, 3)
    for m in ("Epsilon", "Eta", "Theta"):
        _artikel(w, p[m], gid)
    # Ein ausgesonderter Artikel zählt nicht mit (wie bei den übrigen Folgen-Warnungen).
    with sqlite3.connect(os.path.join(tmp, "stroemis.db")) as conn:
        conn.execute("UPDATE mat_item SET lock_state = 'ausgesondert' WHERE id = ?", (delta[2],))
    return app, k, p, neu


def wechsel_welt(tmp):
    """wechsel_aufbau(tmp), schnell kopiert (mat_welt.welt_kopie) – liefert (app, k, p, neu)."""
    return welt_kopie(wechsel_aufbau, tmp)


ALTE_DATEI = _datei([("Delta", ALT), ("Epsilon", ALT), ("Zeta", ALT), ("Eta", ANDERE), ("Theta", SCHLINGEN)],
                    [_kat("PSA (Test)", _kat("Alt (Test)"), _kat("Schlingen (Test)"), _kat("Andere (Test)"))])


WARNUNGEN = [
    "produkte[0] (Testwerk Delta): Kategorie „Schlingen (Test)“ → „Alt (Test)“ (unter „PSA (Test)“) – betrifft 2 "
    "Artikel im Bestand; sie haben danach kein Prüfformular mehr (bisher „Schlingen-Prüfung (Test)“, Standard der "
    "Kategorie „Schlingen (Test)“) und lassen sich nicht prüfen.",
    "produkte[1] (Testwerk Epsilon): Kategorie „Schlingen (Test)“ → „Alt (Test)“ (unter „PSA (Test)“) – betrifft 1 "
    "Artikel im Bestand; die Zuweisung von „Epsilon-Prüfung (Test)“ an das Produkt wird gelöst; er hat danach kein "
    "Prüfformular mehr und lässt sich nicht prüfen.",
    "produkte[3] (Testwerk Eta): Kategorie „Schlingen (Test)“ → „Andere (Test)“ (unter „PSA (Test)“) – betrifft 1 "
    "Artikel im Bestand; künftig gilt „Andere-Prüfung (Test)“ (Standard der Kategorie „Andere (Test)“) statt "
    "„Schlingen-Prüfung (Test)“ (Standard der Kategorie „Schlingen (Test)“).",
]


WARNUNGEN_GESPEICHERT = [WARNUNGEN[0], WARNUNGEN[1].replace("an das Produkt wird gelöst", "an das Produkt wurde gelöst"),
                         WARNUNGEN[2].replace("; künftig gilt", "; jetzt gilt")]
assert WARNUNGEN_GESPEICHERT != WARNUNGEN


ZAHLEN = {"produkte": 4, "mit_artikeln": 3, "artikel": 4, "ohne_formular": 3, "anderes_formular": 1,
          "zuweisungen_geloest": 2, "neue_kategorien": [{"kategorie": "PSA (Test) / Alt (Test)", "produkte": 3,
                                                         "aus": ["PSA (Test) / Schlingen (Test)"]}]}


def _zahlen(kw):
    return {s: kw[s] for s in ZAHLEN}


def _gruppen(fertig):
    """Die Gruppen der Oberfläche zur alten Datei (Prüfung Browser r3, Verbesserung 1): je alte → neue Kategorie eine Zeile
    mit Zahlen und Folge, aufklappbar je gleicher Folge die Einzelheiten – die Warnungen 0 und 1 bzw. 2 fassen sie zusammen."""
    def zeit(probe, ergebnis):
        return ergebnis if fertig else probe
    pfeil = "Kategorie „Schlingen (Test)“ → „{}“ (unter „PSA (Test)“)"
    return [
        {"zeile": pfeil.format("Alt (Test)") + " – 2 Produkte mit 3 Artikeln im Bestand; 3 Artikel "
                  + zeit("verlieren ihr Prüfformular", "haben ihr Prüfformular verloren") + ", 1 Produkt-Zuweisung "
                  + zeit("wird gelöst", "wurde gelöst") + ".",
         "folgen": [{"zeile": "2 Artikel (Testwerk Delta): sie haben danach kein Prüfformular mehr (bisher „Schlingen-"
                              "Prüfung (Test)“, Standard der Kategorie „Schlingen (Test)“) und lassen sich nicht prüfen.",
                     "einzeln": []},
                    {"zeile": "1 Artikel (Testwerk Epsilon): die Zuweisung von „Epsilon-Prüfung (Test)“ an das Produkt "
                              + zeit("wird gelöst", "wurde gelöst") + "; er hat danach kein Prüfformular mehr und lässt "
                              "sich nicht prüfen.", "einzeln": []}],
         "warnungen": [0, 1]},
        {"zeile": pfeil.format("Andere (Test)") + " – Testwerk Eta mit 1 Artikel im Bestand; 1 Artikel "
                  + zeit("bekommt ein anderes Prüfformular", "hat ein anderes Prüfformular bekommen") + ".",
         "folgen": [{"zeile": "1 Artikel (Testwerk Eta): " + zeit("künftig gilt", "jetzt gilt") + " „Andere-Prüfung "
                              "(Test)“ (Standard der Kategorie „Andere (Test)“) statt „Schlingen-Prüfung (Test)“ (Standard "
                              "der Kategorie „Schlingen (Test)“).", "einzeln": []}],
         "warnungen": [2]}]


# Herkunft: test_material_import_kategoriewechsel::test_alte_datei_probelauf_und_echter_lauf
def test_alte_datei_probelauf_und_echter_lauf():
    """Probelauf: je Produkt mit Artikeln eine Warnung (Zeta ohne Artikel keine, Theta bleibt), Zusammenfassung mit
    Hinweis auf eine alte Datei, beide gelösten Produkt-Zuweisungen gezählt, nichts gespeichert. Echter Lauf: dasselbe,
    die Zusammenfassung als Ergebnis; die Zuweisungen sind gelöst. Ein zweiter Lauf meldet nichts mehr."""
    from app import db
    from app.material.services import katalog
    with tempfile.TemporaryDirectory() as tmp:
        app, k, p, neu = wechsel_welt(tmp)
        kp = k["katalog"]
        vorher = _stand(app)

        ber = importieren(kp, ALTE_DATEI, True, name="serie-alt.json")
        assert not ber["fehler"] and not ber["gespeichert"], ber
        assert ber["kategorien"]["neu"] == 1 and ber["produkte"]["geaendert"] == 4, ber
        assert ber["warnungen"] == WARNUNGEN, ber["warnungen"]
        assert ber["zuweisungen"] == {"neu": 0, "geloest": 2, "unveraendert": 0}, ber["zuweisungen"]
        kw = ber["kategoriewechsel"]
        assert _zahlen(kw) == ZAHLEN, kw
        assert kw["zusammenfassung"] == ("4 Produkte wechseln die Kategorie – davon 3 mit Artikeln im Bestand (4 "
                                         "Artikel); 3 Artikel verlieren ihr Prüfformular, 1 Artikel bekommt ein anderes "
                                         "Prüfformular, 2 Produkt-Zuweisungen werden gelöst."), kw
        assert kw["davon"] == "davon 2 durch Kategoriewechsel" and kw["verschiebung"] is None, kw
        assert kw["gruppen"] == _gruppen(False), kw["gruppen"]
        # Der gemeinsame Oberpfad nur einmal (Prüfung Browser r2, Verbesserung 2).
        assert kw["alte_datei"] == ("Neu angelegt: „Alt (Test)“ (unter „PSA (Test)“) nimmt 3 Produkte aus „Schlingen "
                                    "(Test)“ auf. Vielleicht ist die Datei älter und nennt eine Kategorie noch "
                                    "mit ihrem früheren Namen – dann nicht übernehmen, sondern eine aktuelle Datei "
                                    "nehmen."), kw
        # Die Zeile „geändert (Kategorie)“ bleibt – auch für Zeta ohne Artikel.
        assert "Produkt „Testwerk Zeta“: geändert (Kategorie)" in ber["aenderungen"], ber["aenderungen"]
        assert _stand(app) == vorher                                   # Probelauf: nichts gespeichert

        ber = importieren(kp, ALTE_DATEI, False, name="serie-alt.json")
        assert ber["gespeichert"] and not ber["fehler"], ber
        assert ber["warnungen"] == WARNUNGEN_GESPEICHERT, ber["warnungen"]
        assert ber["zuweisungen"]["geloest"] == 2, ber["zuweisungen"]
        kw = ber["kategoriewechsel"]
        assert _zahlen(kw) == ZAHLEN, kw
        assert kw["zusammenfassung"] == ("4 Produkte haben die Kategorie gewechselt – davon 3 mit Artikeln im Bestand "
                                         "(4 Artikel); 3 Artikel haben ihr Prüfformular verloren, 1 Artikel hat ein "
                                         "anderes Prüfformular bekommen, 2 Produkt-Zuweisungen wurden gelöst."), kw
        assert kw["gruppen"] == _gruppen(True), kw["gruppen"]
        assert kw["alte_datei"].endswith("– dann jedes Produkt auf seiner Seite über „Bearbeiten“ (Feld „Kategorie“) "
                                         "zurückverschieben und seine Zuweisungen neu setzen."), kw
        with app.app_context():
            assert katalog.formular_fuer_produkt(p["Delta"]) is None and katalog.formular_fuer_produkt(p["Epsilon"]) is None
            assert katalog.formular_fuer_produkt(p["Eta"])["title"] == "Andere-Prüfung (Test)"
            assert katalog.formular_fuer_produkt(p["Theta"])["title"] == "Schlingen-Prüfung (Test)"
            assert not db.query("SELECT 1 FROM mat_formular_zuweisung WHERE product_id IN (?, ?)",
                                (p["Epsilon"], p["Zeta"]), one=True)
            for m in ("Epsilon", "Zeta"):
                j = db.query("SELECT after_json FROM mat_audit WHERE entity = 'product' AND entity_id = ? AND "
                             "action = 'formular_zuweisung_geloest'", (p[m],), one=True)
                assert j and "Produkt in eine andere Kategorie verschoben" in j["after_json"], (m, j)

        # Derselbe Lauf noch einmal: kein Wechsel mehr, keine Warnung, nichts gelöst.
        ber = importieren(kp, ALTE_DATEI, True, name="serie-alt.json")
        assert not ber["fehler"] and not ber["warnungen"] and ber["kategoriewechsel"] is None, ber
        assert ber["zuweisungen"]["geloest"] == 0, ber["zuweisungen"]
        # Zurück mit der neuen Serie: Wechsel in eine BESTEHENDE Kategorie – Warnungen, aber kein Hinweis auf eine alte
        # Datei; Delta bekommt wieder ein Prüfformular.
        ber = importieren(kp, neu, True, name="serie-neu.json")
        assert not ber["fehler"], ber
        kw = ber["kategoriewechsel"]
        assert kw["alte_datei"] is None and kw["neue_kategorien"] == [], kw
        assert (kw["produkte"], kw["mit_artikeln"], kw["ohne_formular"], kw["anderes_formular"]) == (4, 3, 0, 1), kw
        assert kw["zusammenfassung"] == ("4 Produkte wechseln die Kategorie – davon 3 mit Artikeln im Bestand (4 "
                                         "Artikel); 1 Artikel bekommt ein anderes Prüfformular."), kw
        assert ("produkte[0] (Testwerk Delta): Kategorie „Alt (Test)“ → „Schlingen (Test)“ (unter „PSA (Test)“) – "
                "betrifft 2 Artikel im Bestand; künftig gilt „Schlingen-Prüfung (Test)“ (Standard der Kategorie "
                "„Schlingen (Test)“), bisher keins.") in ber["warnungen"], ber["warnungen"]
    print("Alte Datei: Probelauf und echter Lauf bestanden.")


# Herkunft: test_material_import_kategoriewechsel::test_unter
def test_kategoriewechsel_unter():
    """„Neu angelegt: …“ nennt den gemeinsamen Oberpfad der neuen und aller bisherigen Kategorien nur einmal (Prüfung
    Browser r2, Verbesserung 2); ohne gemeinsamen Anfang bleiben die vollen Pfade."""
    from app.material.services.importer import _unter
    assert _unter(["A (Test)", "B (Test)", "Neu (Test)"], [["A (Test)", "B (Test)", "Alt (Test)"]]) == (
        "„Neu (Test)“ (unter „A (Test) / B (Test)“)", ["„Alt (Test)“"])
    assert _unter(["A (Test)", "Neu (Test)"], [["A (Test)", "X (Test)"], ["B (Test)", "Y (Test)"]]) == (
        "„A (Test) / Neu (Test)“", ["„A (Test) / X (Test)“", "„B (Test) / Y (Test)“"])
    assert _unter(["A (Test)", "Neu (Test)"], [["A (Test)"]]) == ("„A (Test) / Neu (Test)“", ["„A (Test)“"])
    assert _unter(["Neu (Test)"], [["X (Test)"]]) == ("„Neu (Test)“", ["„X (Test)“"])


# Herkunft: test_material_import_kategoriewechsel::test_gilt_weiter_und_ohne_formular
def test_gilt_weiter_und_ohne_formular():
    """Wechsel ohne Folgen für das Formular: Der Standard der Oberkategorie gilt weiter; ein Produkt ohne Formular
    bleibt ohne. Ein Produkt ohne Artikel bekommt keine Warnung, zählt aber in der Zusammenfassung mit."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        kp, w = k["katalog"], k["wart"]
        kategorien = [_kat("Ober (Test)", _kat("A (Test)"), _kat("B (Test)")), _kat("C (Test)"), _kat("D (Test)")]
        ber = importieren(kp, _datei([("Pi", ("Ober (Test)", "A (Test)")), ("Rho", ("Ober (Test)", "A (Test)")),
                                      ("Sigma", ("C (Test)",))], kategorien), False, name="eins.json")
        assert ber["gespeichert"], ber
        ober, = _ids(app, "mat_category", "name", ("Ober (Test)",))
        pi, sigma = _ids(app, "mat_product", "model", ("Pi", "Sigma"))
        formular_neu(kp, {"kategorie_id": ober}, "Ober-Prüfung (Test)", PUNKT)
        gid, _ = gliederung(w, "OG Testdorf")
        _artikel(w, pi, gid)
        _artikel(w, sigma, gid)
        ber = importieren(kp, _datei([("Pi", ("Ober (Test)", "B (Test)")), ("Rho", ("C (Test)",)),
                                      ("Sigma", ("D (Test)",))], kategorien), True, name="zwei.json")
        assert not ber["fehler"] and ber["zuweisungen"]["geloest"] == 0, ber
        assert ber["warnungen"] == [
            "produkte[0] (Testwerk Pi): Kategorie „A (Test)“ → „B (Test)“ (unter „Ober (Test)“) – betrifft 1 Artikel im "
            "Bestand; das Prüfformular „Ober-Prüfung (Test)“ gilt weiter (Standard der Kategorie „Ober (Test)“).",
            "produkte[2] (Testwerk Sigma): Kategorie „C (Test)“ → „D (Test)“ – betrifft 1 Artikel im Bestand; ein "
            "Prüfformular hat er weiterhin nicht."], ber["warnungen"]
        kw = ber["kategoriewechsel"]
        assert kw["zusammenfassung"] == ("3 Produkte wechseln die Kategorie – davon 2 mit Artikeln im Bestand (2 "
                                         "Artikel)."), kw
        assert kw["davon"] is None, kw
        assert kw["alte_datei"] is None, kw
        # Nur ein Produkt ohne Artikel wechselt in eine bestehende Kategorie: keine Warnung, keine Zusammenfassung.
        ber = importieren(kp, _datei([("Pi", ("Ober (Test)", "A (Test)")), ("Rho", ("D (Test)",)),
                                      ("Sigma", ("C (Test)",))], kategorien), False, name="drei.json")
        assert ber["gespeichert"], ber
        ber = importieren(kp, _datei([("Pi", ("Ober (Test)", "A (Test)")), ("Rho", ("C (Test)",)),
                                      ("Sigma", ("C (Test)",))], kategorien), True, name="vier.json")
        assert not ber["warnungen"], ber["warnungen"]
        kw = ber["kategoriewechsel"]
        assert (kw["produkte"], kw["mit_artikeln"], kw["zusammenfassung"], kw["alte_datei"]) == (1, 0, None, None), kw
        # Genau ein Produkt mit mehreren Artikeln (Prüfung Ablauf r1, Befund 1): „mit 2 Artikeln hier“.
        _artikel(w, pi, gid)
        fuenf = _datei([("Pi", ("Ober (Test)", "B (Test)")), ("Rho", ("D (Test)",)), ("Sigma", ("C (Test)",))], kategorien)
        for speichern, satz in ((False, "1 Produkt wechselt die Kategorie – mit 2 Artikeln im Bestand."),
                                (True, "1 Produkt hat die Kategorie gewechselt – mit 2 Artikeln im Bestand.")):
            ber = importieren(kp, fuenf, not speichern, name="fuenf.json")
            assert not ber["fehler"] and ber["gespeichert"] is speichern, ber
            assert ber["kategoriewechsel"]["zusammenfassung"] == satz, ber["kategoriewechsel"]
            assert ber["warnungen"] == [
                "produkte[0] (Testwerk Pi): Kategorie „A (Test)“ → „B (Test)“ (unter „Ober (Test)“) – betrifft 2 "
                "Artikel im Bestand; das Prüfformular „Ober-Prüfung (Test)“ gilt weiter (Standard der Kategorie „Ober "
                "(Test)“)."], ber["warnungen"]
    print("Gilt weiter und ohne Formular bestanden.")


# Herkunft: test_material_import_kategoriewechsel::test_kommandozeile
def test_kategoriewechsel_kommandozeile():
    """flask material import-catalog: Zusammenfassung und Hinweis als „ACHTUNG“, die Warnungen je Produkt, die gelösten
    Zuweisungen mit „davon … durch Kategoriewechsel“ – im Trockenlauf und im echten Lauf."""
    with tempfile.TemporaryDirectory() as tmp:
        app, _k, _p, _neu = wechsel_welt(tmp)
        datei = os.path.join(tmp, "serie-alt.json")
        with open(datei, "wb") as fh:
            fh.write(ALTE_DATEI)
        for zusatz, schluss, satz in (
                (["--trocken"], "Trockenlauf – nichts gespeichert.", "4 Produkte wechseln die Kategorie"),
                ([], "Gespeichert.", "4 Produkte haben die Kategorie gewechselt")):
            r = app.test_cli_runner().invoke(args=["material", "import-catalog", datei, *zusatz])
            assert r.exit_code == 0, r.output
            zeilen = r.output.splitlines()
            assert "Zuweisungen neu 0, geloest 2, unveraendert 0 (davon 2 durch Kategoriewechsel)" in zeilen, r.output
            achtung = [z for z in zeilen if z.startswith("ACHTUNG ")]
            assert achtung[0].startswith(f"ACHTUNG {satz} – davon 3 mit Artikeln im Bestand"), r.output
            assert achtung[1].startswith("ACHTUNG Neu angelegt: „Alt (Test)“ (unter „PSA (Test)“)"), r.output
            assert achtung[2:] == [f"ACHTUNG {w}" for w in (WARNUNGEN_GESPEICHERT if not zusatz else WARNUNGEN)], r.output
            assert zeilen[-1] == schluss, r.output
    print("Kommandozeile bestanden.")


def _pool(kp, heimat, titel, kategorien=(), produkte=()):
    """Ein aktives Formular im Pool der Kategorie heimat, zugewiesen an genau diese Kategorien und Produkte."""
    r = kp.post("/api/material/formular-pool", json={"kategorie_id": heimat, "titel": titel, "punkte": PUNKT})
    assert r.status_code == 201, r.get_json()
    f = r.json["formular"]
    assert kp.post(f"/api/material/formulare/{f['id']}/aktivieren", json={}).status_code == 200
    r = kp.put(f"/api/material/formular-pool/{f['formular_id']}/zuweisung",
               json={"kategorien": list(kategorien), "produkte": list(produkte)})
    assert r.status_code == 200, r.get_json()


# Herkunft: test_material_import_kategoriewechsel::test_gruppen
def test_kategoriewechsel_gruppen():
    """Die Oberfläche bekommt je alte → neue Kategorie EINE Zeile mit Zahlen und Folge (Prüfung Browser r3, Verbesserung
    1), darunter je gleicher Folge eine Zeile: zwei Produkte mit gleichem Standard zusammen, mit ihren Namen; zwei mit
    derselben eigenen Zuweisung zusammen („die Zuweisungen … an die Produkte“). Die Warnungen je Produkt bleiben in
    „warnungen“ (Kommandozeile)."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        kp, w = k["katalog"], k["wart"]
        kategorien = [_kat("Ober (Test)", _kat("A (Test)"), _kat("B (Test)"))]
        a, b = ("Ober (Test)", "A (Test)"), ("Ober (Test)", "B (Test)")
        modelle = ("Kappa", "Lambda", "My", "Ny")
        ber = importieren(kp, _datei([(m, a) for m in modelle], kategorien), False, name="eins.json")
        assert ber["gespeichert"], ber
        ka, kb = _ids(app, "mat_category", "name", ("A (Test)", "B (Test)"))
        p = dict(zip(modelle, _ids(app, "mat_product", "model", modelle)))
        formular_neu(kp, {"kategorie_id": ka}, "A-Prüfung (Test)", PUNKT)
        formular_neu(kp, {"kategorie_id": kb}, "B-Prüfung (Test)", PUNKT)
        _pool(kp, ka, "Eigen-Prüfung (Test)", produkte=(p["My"], p["Ny"]))
        gid, _ = gliederung(w, "OG Testdorf")
        for m, n in (("Kappa", 1), ("Lambda", 2), ("My", 1), ("Ny", 1)):
            _artikel(w, p[m], gid, n)
        zwei = _datei([(m, b) for m in modelle], kategorien)
        for speichern in (False, True):
            ber = importieren(kp, zwei, not speichern, name="zwei.json")
            assert not ber["fehler"] and ber["gespeichert"] is speichern, ber
            gilt, geloest = ("jetzt gilt", "wurden gelöst") if speichern else ("künftig gilt", "werden gelöst")
            pfeil = "Kategorie „A (Test)“ → „B (Test)“ (unter „Ober (Test)“)"
            b_std = "„B-Prüfung (Test)“ (Standard der Kategorie „B (Test)“)"
            verlieren = "haben ein anderes Prüfformular bekommen" if speichern else "bekommen ein anderes Prüfformular"
            assert ber["kategoriewechsel"]["gruppen"] == [{
                "zeile": f"{pfeil} – 4 Produkte mit 5 Artikeln im Bestand; 5 Artikel {verlieren}, 2 Produkt-Zuweisungen "
                         f"{geloest}.",
                "folgen": [
                    {"zeile": f"3 Artikel (2 Produkte): {gilt} {b_std} statt „A-Prüfung (Test)“ (Standard der Kategorie "
                              "„A (Test)“).", "einzeln": ["Testwerk Kappa (1 Artikel)", "Testwerk Lambda (2 Artikel)"]},
                    {"zeile": f"2 Artikel (2 Produkte): die Zuweisungen von „Eigen-Prüfung (Test)“ an die Produkte "
                              f"{geloest}; {gilt} {b_std}.", "einzeln": ["Testwerk My (1 Artikel)", "Testwerk Ny (1 Artikel)"]}],
                "warnungen": [0, 1, 2, 3]}], ber["kategoriewechsel"]["gruppen"]
            assert len(ber["warnungen"]) == 4 and ber["warnungen"][1].startswith(
                f"produkte[1] (Testwerk Lambda): {pfeil} – betrifft 2 Artikel im Bestand; {gilt} {b_std}"), ber["warnungen"]
            assert ber["zuweisungen"]["geloest"] == 2 and ber["kategoriewechsel"]["davon"] == \
                "davon 2 durch Kategoriewechsel", ber
    print("Gruppen bestanden.")


def _kategorien_mit_kennung(schlingen_unter):
    """Format 2 mit Kennung (wie ein Katalog-Export): „PSA (Test)“ mit „Andere (Test)“, „Wasser (Test)“ – „Schlingen
    (Test)“ steht unter schlingen_unter („oben“: auf der obersten Ebene). Nur über die Kennung kann eine Datei eine
    Kategorie verschieben."""
    schlingen = dict(_kat("Schlingen (Test)"), uid="5" * 32)
    psa = dict(_kat("PSA (Test)", *([schlingen] if schlingen_unter == "PSA" else []),
                    dict(_kat("Andere (Test)"), uid="6" * 32)), uid="1" * 32)
    wasser = dict(_kat("Wasser (Test)", *([schlingen] if schlingen_unter == "Wasser" else [])), uid="7" * 32)
    return [psa, wasser] + ([schlingen] if schlingen_unter == "oben" else [])


VERSCHOBEN_MODELLE = ("Delta", "Epsilon", "Eta", "Zeta", "Theta")


def verschoben_aufbau(tmp):
    """„PSA (Test)“ mit „Schlingen (Test)“ (Standard „Schlingen-Prüfung“ aus dem Pool von „PSA“) und „Andere (Test)“,
    daneben „Wasser (Test)“; „PSA-Prüfung“ ist Standard von „PSA“. Delta (2 Artikel), Epsilon (1 Artikel, „Extra-Prüfung“
    aus dem Pool von „PSA“), Eta (1 Artikel, eigenes Formular) und Zeta (ohne Artikel) in „Schlingen“, Theta (1 Artikel)
    in „Andere“. Liefert app, Konten, Produkte und die Kennungen von „PSA“, „Schlingen“, „Wasser“."""
    app, k = umgebung(tmp)
    kp, w = k["katalog"], k["wart"]
    modelle, alt_schl = VERSCHOBEN_MODELLE, ("PSA (Test)", "Schlingen (Test)")
    eins = _datei([(m, alt_schl) for m in modelle[:4]] + [("Theta", ("PSA (Test)", "Andere (Test)"))],
                  _kategorien_mit_kennung("PSA"))
    ber = importieren(kp, eins, False, name="eins.json")
    assert ber["gespeichert"] and not ber["fehler"], ber
    psa, schlingen, wasser = _ids(app, "mat_category", "name", ("PSA (Test)", "Schlingen (Test)", "Wasser (Test)"))
    p = dict(zip(modelle, _ids(app, "mat_product", "model", modelle)))
    formular_neu(kp, {"kategorie_id": psa}, "PSA-Prüfung (Test)", PUNKT)
    _pool(kp, psa, "Schlingen-Prüfung (Test)", kategorien=(schlingen,))
    _pool(kp, psa, "Extra-Prüfung (Test)", produkte=(p["Epsilon"],))
    formular_neu(kp, {"produkt_id": p["Eta"]}, "Eta-Prüfung (Test)", PUNKT)       # Heimat „Schlingen“: bleibt
    gid, _ = gliederung(w, "OG Testdorf")
    for m, n in (("Delta", 2), ("Epsilon", 1), ("Eta", 1), ("Theta", 1)):
        _artikel(w, p[m], gid, n)
    return app, k, p, (psa, schlingen, wasser)


def verschoben_welt(tmp):
    """verschoben_aufbau(tmp), schnell kopiert (mat_welt.welt_kopie) – liefert (app, k, p, (psa, schlingen, wasser))."""
    return welt_kopie(verschoben_aufbau, tmp)


# Herkunft: test_material_import_kategoriewechsel::test_verschobene_kategorie
def test_verschobene_kategorie():
    """Eine Datei mit Kennung verschiebt „Schlingen (Test)“ von „PSA (Test)“ unter „Wasser (Test)“ (Wunsch des Nutzers vom
    09.11.2026, Frage 1 des Berichts zu import-warnung-kategorie): Der Standard von „Schlingen“ aus dem Pool von „PSA“ und
    die Zuweisung eines Formulars aus diesem Pool an Epsilon liegen danach außerhalb ihrer Heimat und werden gelöst (Z6)
    – sie zählen unter „gelöst“ („davon 2 durch verschobene Kategorien“), die Warnung „verschoben – betrifft n Artikel“
    der Kategorie nennt die Folgen für die Prüfformulare (Delta und Epsilon verlieren es, Eta behält seins), oben steht
    eine eigene Zusammenfassung. Theta wechselt selbst in die verschobene Kategorie: eigene Warnung, nicht doppelt
    gezählt. Probelauf = echter Lauf, Kommandozeile; ein zweiter Lauf meldet nichts mehr."""
    from app import db
    from app.material.services import katalog
    with tempfile.TemporaryDirectory() as tmp:
        app, k, p, (psa, schlingen, wasser) = verschoben_welt(tmp)
        kp, modelle = k["katalog"], VERSCHOBEN_MODELLE
        alt_schl, neu_schl = ("PSA (Test)", "Schlingen (Test)"), ("Wasser (Test)", "Schlingen (Test)")
        vorher = _stand(app)
        zwei = _datei([(m, neu_schl) for m in modelle], _kategorien_mit_kennung("Wasser"))

        def erwartet(fertig):
            wird = "wurden gelöst" if fertig else "werden gelöst"
            folgen = ("2 Artikel haben danach kein Prüfformular mehr (bisher „Schlingen-Prüfung (Test)“, Standard der "
                      "Kategorie „Schlingen (Test)“) und lassen sich nicht prüfen; 1 Artikel hat danach kein Prüfformular "
                      "mehr (bisher „Extra-Prüfung (Test)“, dem Produkt zugewiesen) und lässt sich nicht prüfen; für 1 "
                      "Artikel gilt „Eta-Prüfung (Test)“ weiter (dem Produkt zugewiesen); 2 Zuweisungen " + wird
                      + ": „Schlingen-Prüfung (Test)“ an Kategorie „PSA (Test) / Schlingen (Test)“, „Extra-Prüfung "
                      "(Test)“ an "
                      "„Testwerk Epsilon“.")
            satz = ("verschoben „PSA (Test) / Schlingen (Test)“ → „Wasser (Test) / Schlingen (Test)“ – betrifft 4 Artikel "
                    "im Bestand; " + folgen)
            theta = ("Kategorie „PSA (Test) / Andere (Test)“ → „Wasser (Test) / Schlingen (Test)“ – betrifft 1 Artikel im "
                     "Bestand; er hat danach kein Prüfformular mehr (bisher „PSA-Prüfung (Test)“, Standard der "
                     "Kategorie „PSA (Test)“) und lässt sich nicht prüfen.")
            warnungen = [f"kategorien[1].unterkategorien[0] (Schlingen (Test)): {satz}",
                         "produkte[4] (Testwerk Theta): " + theta]
            verloren = "haben ihr Prüfformular verloren" if fertig else "verlieren ihr Prüfformular"
            gruppen = [{"zeile": "Kategorie „PSA (Test) / Andere (Test)“ → „Wasser (Test) / Schlingen (Test)“ – Testwerk "
                                 "Theta mit 1 Artikel im Bestand; 1 Artikel "
                                 + ("hat sein Prüfformular verloren." if fertig else "verliert sein Prüfformular."),
                        "folgen": [{"zeile": "1 Artikel (Testwerk Theta): er hat danach kein Prüfformular mehr (bisher "
                                             "„PSA-Prüfung (Test)“, Standard der Kategorie „PSA (Test)“) und lässt sich "
                                             "nicht prüfen.", "einzeln": []}], "warnungen": [1]},
                       {"zeile": "Kategorie „Schlingen (Test)“: verschoben „PSA (Test) / Schlingen (Test)“ → „Wasser (Test) "
                                 f"/ Schlingen (Test)“ – betrifft 4 Artikel im Bestand; 3 Artikel {verloren}, 2 Zuweisungen "
                                 f"{wird}.",
                        "folgen": [
                            {"zeile": "2 Artikel (Testwerk Delta): sie haben danach kein Prüfformular mehr (bisher "
                                      "„Schlingen-Prüfung (Test)“, Standard der Kategorie „Schlingen (Test)“) und lassen sich "
                                      "nicht prüfen.", "einzeln": []},
                            {"zeile": "1 Artikel (Testwerk Epsilon): er hat danach kein Prüfformular mehr (bisher "
                                      "„Extra-Prüfung (Test)“, dem Produkt zugewiesen) und lässt sich nicht prüfen.",
                             "einzeln": []},
                            {"zeile": "1 Artikel (Testwerk Eta): das Prüfformular „Eta-Prüfung (Test)“ gilt weiter (dem "
                                      "Produkt zugewiesen).", "einzeln": []},
                            {"zeile": f"2 Zuweisungen {wird}: „Schlingen-Prüfung (Test)“ an Kategorie „PSA (Test) / "
                                      "Schlingen (Test)“, „Extra-Prüfung (Test)“ an „Testwerk Epsilon“.", "einzeln": []}],
                        "warnungen": [0]}]
            return warnungen, gruppen

        for speichern in (False, True):
            ber = importieren(kp, zwei, not speichern, name="zwei.json")
            assert not ber["fehler"] and ber["gespeichert"] is speichern, ber
            assert ber["kategorien"]["geaendert"] == 1 and ber["produkte"]["geaendert"] == 1, ber
            warnungen, gruppen = erwartet(speichern)
            assert ber["warnungen"] == warnungen, ber["warnungen"]
            assert ber["zuweisungen"] == {"neu": 0, "geloest": 2, "unveraendert": 0}, ber["zuweisungen"]
            kw = ber["kategoriewechsel"]
            assert kw["verschoben"] == {"kategorien": 1, "mit_artikeln": 3, "artikel": 4, "ohne_formular": 3,
                                        "anderes_formular": 0, "zuweisungen_geloest": 2}, kw
            assert (kw["produkte"], kw["mit_artikeln"], kw["ohne_formular"], kw["zuweisungen_geloest"]) == (1, 1, 1, 0), kw
            assert kw["davon"] == "davon 2 durch verschobene Kategorien", kw
            assert kw["zusammenfassung"] == (
                "1 Produkt hat die Kategorie gewechselt – mit 1 Artikel im Bestand; 1 Artikel hat sein Prüfformular "
                "verloren." if speichern else
                "1 Produkt wechselt die Kategorie – mit 1 Artikel im Bestand; 1 Artikel verliert sein Prüfformular."), kw
            assert kw["verschiebung"] == (
                "1 Kategorie wurde verschoben – darin 3 Produkte mit Artikeln im Bestand (4 Artikel); 3 Artikel haben "
                "ihr Prüfformular verloren, 2 Zuweisungen wurden gelöst." if speichern else
                "1 Kategorie wird verschoben – darin 3 Produkte mit Artikeln im Bestand (4 Artikel); 3 Artikel verlieren "
                "ihr Prüfformular, 2 Zuweisungen werden gelöst."), kw
            assert kw["alte_datei"] is None and kw["gruppen"] == gruppen, kw
            if not speichern:
                assert _stand(app) == vorher                                   # Probelauf: nichts gespeichert
                # Kommandozeile (Trockenlauf): dieselben Sätze, „davon … durch verschobene Kategorien“.
                datei = os.path.join(tmp, "zwei.json")
                with open(datei, "wb") as fh:
                    fh.write(zwei)
                r = app.test_cli_runner().invoke(args=["material", "import-catalog", datei, "--trocken"])
                assert r.exit_code == 0, r.output
                zeilen = r.output.splitlines()
                assert "Zuweisungen neu 0, geloest 2, unveraendert 0 (davon 2 durch verschobene Kategorien)" in zeilen, \
                    r.output
                assert [z for z in zeilen if z.startswith("ACHTUNG ")] == [
                    f"ACHTUNG {kw['zusammenfassung']}", f"ACHTUNG {kw['verschiebung']}"] + \
                    [f"ACHTUNG {x}" for x in warnungen], r.output
                assert _stand(app) == vorher
        with app.app_context():
            assert db.query("SELECT parent_id FROM mat_category WHERE id = ?", (schlingen,), one=True)["parent_id"] == wasser
            assert katalog.formular_fuer_produkt(p["Delta"]) is None and katalog.formular_fuer_produkt(p["Epsilon"]) is None
            assert katalog.formular_fuer_produkt(p["Eta"])["title"] == "Eta-Prüfung (Test)"
            assert katalog.formular_fuer_produkt(p["Theta"]) is None
            gruende = [r["after_json"] for r in db.query("SELECT after_json FROM mat_audit WHERE entity = 'formular' "
                                                         "AND action = 'zuweisung_geloest'")]
            assert sum("Kategorie „Schlingen (Test)“ verschoben" in g for g in gruende) == 2, gruende

        # Derselbe Lauf noch einmal: nichts verschoben, nichts gelöst, keine Meldung.
        ber = importieren(kp, zwei, True, name="zwei.json")
        assert not ber["fehler"] and not ber["warnungen"] and ber["kategoriewechsel"] is None, ber
        assert ber["zuweisungen"]["geloest"] == 0, ber["zuweisungen"]
        # Zurück unter „PSA“: Niemand verliert etwas (Delta, Epsilon und Theta bekommen den Standard von „PSA“ zurück,
        # Eta behält seins) – die Zusammenfassung nennt nur die Zahlen, die Warnung der Kategorie, was gilt.
        drei = _datei([(m, alt_schl) for m in modelle], _kategorien_mit_kennung("PSA"))
        ber = importieren(kp, drei, True, name="drei.json")
        assert not ber["fehler"] and ber["zuweisungen"]["geloest"] == 0, ber
        kw = ber["kategoriewechsel"]
        assert kw["verschoben"]["mit_artikeln"] == 4 and kw["davon"] is None, kw
        assert kw["verschiebung"] == ("1 Kategorie wird verschoben – darin 4 Produkte mit Artikeln im Bestand (5 "
                                      "Artikel)."), kw
        assert ber["warnungen"] == [
            "kategorien[0].unterkategorien[0] (Schlingen (Test)): verschoben „Wasser (Test) / Schlingen (Test)“ → „PSA "
            "(Test) / Schlingen (Test)“ – betrifft 5 Artikel im Bestand; für 4 Artikel gilt künftig „PSA-Prüfung (Test)“ "
            "(Standard der Kategorie „PSA (Test)“), bisher keins; für 1 Artikel gilt „Eta-Prüfung (Test)“ weiter (dem "
            "Produkt zugewiesen)."], ber["warnungen"]
    print("Verschobene Kategorie bestanden.")


# Herkunft: test_material_import_kategoriewechsel::test_verschobene_kategorie_grenzfaelle
def test_verschobene_kategorie_grenzfaelle():
    """Nachbesserung r1 (Prüfung Ablauf r1, Befunde 1–3; Prüfung Browser r1, Verbesserung 2):
    - Verlässt ein Produkt mit Artikeln die verschobene Kategorie in derselben Datei, zählt „betrifft n Artikel“ wie
      beim Verschieben und sagt „davon m mit eigener Warnung“; seine eigene Warnung nennt als Herkunft den Pfad vor dem
      Import, nicht den schon verschobenen.
    - Verschiebt die Datei eine Kategorie und zugleich eine zweite unter sie, steht jedes Produkt nur bei der inneren.
    - Auf die oberste Ebene: „→ oberste Ebene“; gehen alle Produkte mit Artikeln selbst, „alle mit eigener Warnung“.
    Nachbesserung r2 (Prüfung Ablauf r2, Befund 1): Wandert „PSA“ unter „Wasser“ und steht „Schlingen“ (bisher unter
    „PSA“) in der Datei danach auf der obersten Ebene, nennen auch die gelösten Zuweisungen den Pfad vor dem Import, nicht
    den Zwischenstand „Wasser / PSA / Schlingen“."""
    pfeil = "verschoben „PSA (Test) / Schlingen (Test)“ → "
    extra = ("1 Artikel hat danach kein Prüfformular mehr (bisher „Extra-Prüfung (Test)“, dem Produkt zugewiesen) und "
             "lässt sich nicht prüfen")
    geloest = ("2 Zuweisungen {}: „Schlingen-Prüfung (Test)“ an Kategorie „PSA (Test) / Schlingen (Test)“, "
               "„Extra-Prüfung (Test)“ an „Testwerk Epsilon“.")
    andere, neu_schl = ("PSA (Test)", "Andere (Test)"), ("Wasser (Test)", "Schlingen (Test)")
    with tempfile.TemporaryDirectory() as tmp:
        app, k, p, _ = verschoben_welt(tmp)
        kp, modelle = k["katalog"], VERSCHOBEN_MODELLE
        # Delta (2 Artikel) wechselt nach „Andere“, „Schlingen“ wandert unter „Wasser“.
        zwei = _datei([("Delta", andere)] + [(m, neu_schl) for m in modelle[1:]], _kategorien_mit_kennung("Wasser"))
        for speichern in (False, True):
            ber = importieren(kp, zwei, not speichern, name="zwei.json")
            assert not ber["fehler"] and ber["gespeichert"] is speichern, ber
            wird = "wurden gelöst" if speichern else "werden gelöst"
            assert ber["warnungen"][0] == (
                f"kategorien[1].unterkategorien[0] (Schlingen (Test)): {pfeil}„Wasser (Test) / Schlingen (Test)“ – betrifft "
                f"4 Artikel im Bestand, davon 2 mit eigener Warnung; {extra}; für 1 Artikel gilt „Eta-Prüfung (Test)“ "
                "weiter (dem Produkt zugewiesen); " + geloest.format(wird)), ber["warnungen"]
            assert ber["warnungen"][1].startswith(
                "produkte[0] (Testwerk Delta): Kategorie „Schlingen (Test)“ → „Andere (Test)“ (unter „PSA (Test)“) – "
                "betrifft 2 Artikel im Bestand; "), ber["warnungen"]
            kw = ber["kategoriewechsel"]
            assert (kw["verschoben"]["mit_artikeln"], kw["verschoben"]["artikel"]) == (2, 2), kw
            gruppe, = [g for g in kw["gruppen"] if g["warnungen"] == [0]]
            assert gruppe["zeile"].startswith(f"Kategorie „Schlingen (Test)“: {pfeil}„Wasser (Test) / Schlingen (Test)“ "
                                              "– betrifft 4 Artikel im Bestand, davon 2 mit eigener Warnung; 1 Artikel "), \
                gruppe
            assert [f["zeile"].split(":")[0] for f in gruppe["folgen"]] == [
                "1 Artikel (Testwerk Epsilon)", "1 Artikel (Testwerk Eta)", f"2 Zuweisungen {wird}"], gruppe

    with tempfile.TemporaryDirectory() as tmp:
        app, k, p, _ = verschoben_welt(tmp)
        kp, w, modelle = k["katalog"], k["wart"], VERSCHOBEN_MODELLE
        # „Wasser“ bekommt Iota (1 Artikel); dann wandert „Wasser“ unter „Seil (Test)“ und „Schlingen“ unter „Wasser“.
        seil = dict(_kat("Seil (Test)"), uid="8" * 32)
        drei = _datei([(m, ("PSA (Test)", "Schlingen (Test)")) for m in modelle[:4]] + [("Theta", andere),
                      ("Iota", ("Wasser (Test)",))], _kategorien_mit_kennung("PSA") + [seil])
        assert importieren(kp, drei, False, name="drei.json")["gespeichert"]
        iota, = _ids(app, "mat_product", "model", ("Iota",))
        gid, _ = gliederung(w, "OG Testdorf 2")
        _artikel(w, iota, gid)
        kategorien = _kategorien_mit_kennung("Wasser")
        kategorien.append(dict(seil, unterkategorien=[kategorien.pop(1)]))
        innen = ("Seil (Test)", "Wasser (Test)", "Schlingen (Test)")
        vier = _datei([(m, innen) for m in modelle[:4]] + [("Theta", andere), ("Iota", innen[:2])], kategorien)
        for speichern in (False, True):
            ber = importieren(kp, vier, not speichern, name="vier.json")
            assert not ber["fehler"] and ber["gespeichert"] is speichern, ber
            assert ber["warnungen"][0] == (
                "kategorien[1].unterkategorien[0] (Wasser (Test)): verschoben „Wasser (Test)“ → „Seil (Test) / Wasser "
                "(Test)“ – betrifft 1 Artikel im Bestand; 1 Artikel hat weiterhin kein Prüfformular."), ber["warnungen"]
            assert ber["warnungen"][1].startswith(
                f"kategorien[1].unterkategorien[0].unterkategorien[0] (Schlingen (Test)): {pfeil}„Seil (Test) / Wasser "
                "(Test) / Schlingen (Test)“ – betrifft 4 Artikel im Bestand; 2 Artikel haben danach kein Prüfformular "
                "mehr"), ber["warnungen"]
            gruppen = ber["kategoriewechsel"]["gruppen"]
            assert [[f["zeile"].split(":")[0] for f in g["folgen"]] for g in gruppen] == [
                ["1 Artikel (Testwerk Iota)"],
                ["2 Artikel (Testwerk Delta)", "1 Artikel (Testwerk Epsilon)", "1 Artikel (Testwerk Eta)",
                 "2 Zuweisungen " + ("wurden gelöst" if speichern else "werden gelöst")]], gruppen
            assert gruppen[0]["zeile"].endswith("– betrifft 1 Artikel im Bestand."), gruppen[0]
            assert ber["kategoriewechsel"]["verschoben"]["artikel"] == 5, ber["kategoriewechsel"]

    with tempfile.TemporaryDirectory() as tmp:
        app, k, p, _ = verschoben_welt(tmp)
        kp, modelle = k["katalog"], VERSCHOBEN_MODELLE
        # „Schlingen“ auf die oberste Ebene, Delta, Epsilon und Eta gehen nach „Andere“.
        zwei = _datei([(m, andere) for m in modelle[:3]] + [("Zeta", ("Schlingen (Test)",)), ("Theta", andere)],
                      _kategorien_mit_kennung("oben"))
        ber = importieren(kp, zwei, True, name="zwei.json")
        assert not ber["fehler"], ber
        assert ber["warnungen"][0] == (
            f"kategorien[2] (Schlingen (Test)): {pfeil}oberste Ebene – betrifft 4 Artikel im Bestand, alle mit eigener "
            "Warnung; " + geloest.format("werden gelöst")), ber["warnungen"]
        kw = ber["kategoriewechsel"]
        assert kw["verschiebung"] is None and kw["verschoben"]["mit_artikeln"] == 0, kw
        assert not any(0 in g["warnungen"] for g in kw["gruppen"]), kw["gruppen"]       # steht im Kasten als Warnung
        assert kw["davon"] == "davon 3 durch Kategoriewechsel und verschobene Kategorien", kw

    with tempfile.TemporaryDirectory() as tmp:
        app, k, p, _ = verschoben_welt(tmp)
        kp, modelle = k["katalog"], VERSCHOBEN_MODELLE
        psa, wasser, schl = _kategorien_mit_kennung("oben")
        wasser["unterkategorien"].append(psa)
        zwei = _datei([(m, ("Schlingen (Test)",)) for m in modelle[:4]]
                      + [("Theta", ("Wasser (Test)", "PSA (Test)", "Andere (Test)"))], [wasser, schl])
        for speichern in (False, True):
            ber = importieren(kp, zwei, not speichern, name="zwei.json")
            assert not ber["fehler"] and ber["gespeichert"] is speichern, ber
            wird = "wurden gelöst" if speichern else "werden gelöst"
            satz = ber["warnungen"][1]
            assert satz.startswith(f"kategorien[1] (Schlingen (Test)): {pfeil}oberste Ebene – betrifft 4 Artikel im "
                                   "Bestand; ") and satz.endswith(geloest.format(wird)), ber["warnungen"]
            gruppe, = [g for g in ber["kategoriewechsel"]["gruppen"] if g["warnungen"] == [1]]
            assert gruppe["folgen"][-1]["zeile"] == geloest.format(wird), gruppe
    print("Verschobene Kategorie, Grenzfälle bestanden.")


# --- 5. Katalogimport im Hintergrund: Auftrag, Übernehmen, abgebrochene Prozesse, Aufräumen -----------------------------


URL = "/api/material/katalog/import"


def auftragsordner(tmp):
    return os.path.join(tmp, "katalog-import")


def dateien_im_auftragsordner(tmp):
    try:
        return sorted(n for n in os.listdir(auftragsordner(tmp)) if n != "sperre")
    except FileNotFoundError:
        return []


def mediendateien(tmp):
    """Alle Dateien unter media/material (Bilder in orig/web/thumb, Dokumente in dok)."""
    wurzel = os.path.join(tmp, "media", "material")
    out = set()
    for d, _, namen in os.walk(wurzel):
        for n in namen:
            out.add(os.path.relpath(os.path.join(d, n), wurzel))
    return out


def zahl(app, sql, args=()):
    from app import db
    with app.app_context():
        return db.query(sql, args, one=True)["n"]


def zustand_schreiben(tmp, z):
    with open(os.path.join(auftragsordner(tmp), z["id"] + ".json"), "w", encoding="utf-8") as fh:
        json.dump(z, fh)


def auftrag_lesen(c, kennung):
    r = c.get(f"{URL}/{kennung}")
    assert r.status_code == 200, r.get_json()
    return r.json["auftrag"]


# Herkunft: test_material_importauftrag::test_ablauf_und_bericht
def test_ablauf_und_bericht():
    from flask import g

    from app import db
    from app.material.services import importer
    roh = katalog_zip(3)
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        # A: synchron wie die Kommandozeile (mit angemeldetem Konto im Kontext) – B: über die Schnittstelle.
        app_a = make_app(tmp_a)
        anmelden(app_a, "admin@example.org", "geheim123")
        with app_a.test_request_context():
            g.user = db.query("SELECT * FROM users WHERE email = ?", ("admin@example.org",), one=True)
            sync_probe = json.loads(json.dumps(importer.datei_importieren(io.BytesIO(roh), trocken=True,
                                                                          quelle="katalog.zip")))
            sync_echt = json.loads(json.dumps(importer.datei_importieren(io.BytesIO(roh), trocken=False,
                                                                         quelle="katalog.zip")))
        app = make_app(tmp_b)
        c = anmelden(app, "admin@example.org", "geheim123")
        r = auftrag_hoch(c, roh)
        assert r.status_code == 202, r.get_json()
        a = r.json["auftrag"]
        assert a["zustand"] in ("wartet", "laeuft", "fertig") and a["trocken"] and a["quelle"] == "katalog.zip", a
        assert len(a["id"]) == 32 and a["eigener"] and a["groesse"] == len(roh) and "von_id" not in a, a
        probe = import_abwarten(c, r)
        assert probe["zustand"] == "fertig" and probe["phase"] == "probe" and probe["beendet"], probe
        assert probe["bericht"] == sync_probe, (probe["bericht"], sync_probe)
        # Die Datei des Probelaufs liegt für „Übernehmen“ bereit (eine Stunde) – Ordner 0700, Dateien 0600.
        assert probe["uebernehmbar"] and probe["datei_bis"], probe
        assert os.stat(auftragsordner(tmp_b)).st_mode & 0o777 == 0o700
        for n in dateien_im_auftragsordner(tmp_b) + ["sperre"]:
            assert os.stat(os.path.join(auftragsordner(tmp_b), n)).st_mode & 0o777 == 0o600, n
        assert f"{probe['id']}.datei" in dateien_im_auftragsordner(tmp_b)
        assert zahl(app, "SELECT COUNT(*) AS n FROM mat_product") == 0 and not mediendateien(tmp_b)

        # Übernehmen: ohne Datei in der Anfrage; die Datei wandert zum neuen Auftrag und ist danach weg.
        r = c.post(f"{URL}/{probe['id']}/uebernehmen", headers=H)
        assert r.status_code == 202, r.get_json()
        echt = import_abwarten(c, r)
        assert echt["zustand"] == "fertig" and not echt["trocken"] and echt["aus"] == probe["id"], echt
        # Ein beendeter Lauf steht nicht mehr unter den Läufern des Prozesses: warten() kehrt sofort mit „fertig“ zurück
        # (Phase 4 des Plans, 10.12.2026 – vorher nur zufällig erreicht, wenn ein Lauf vor dem ersten warten() endete).
        from app.material.services import importauftrag
        assert importauftrag.warten(echt["id"], 0) is True and importauftrag.warten(probe["id"], 0) is True
        assert echt["bericht"] == sync_echt, (echt["bericht"], sync_echt)
        assert echt["bericht"]["gespeichert"] and echt["bericht"]["produkte"]["neu"] == 3
        assert zahl(app, "SELECT COUNT(*) AS n FROM mat_product") == 3
        assert dateien_im_auftragsordner(tmp_b) == sorted(f"{k}.{e}" for k in (probe["id"], echt["id"])
                                                          for e in ("bericht.json", "json")), dateien_im_auftragsordner(tmp_b)
        alt = auftrag_lesen(c, probe["id"])
        assert alt["uebernommen_in"] == echt["id"] and not alt["uebernehmbar"] and alt["bericht"] == sync_probe, alt
        assert c.post(f"{URL}/{probe['id']}/uebernehmen", headers=H).status_code == 409
        # Journal wie beim synchronen Lauf: dasselbe Konto mit Namen und Kennung.
        with app_a.app_context():
            namen_a = {(x["user_name"], x["user_id"]) for x in db.query("SELECT user_name, user_id FROM mat_audit")}
        with app.app_context():
            namen_b = {(x["user_name"], x["user_id"]) for x in db.query("SELECT user_name, user_id FROM mat_audit")}
        assert namen_a == namen_b and len(namen_b) == 1 and None not in next(iter(namen_b)), (namen_a, namen_b)
        # Die Katalogseite zeigt den letzten Auftrag (ohne Bericht).
        r = c.get(f"{URL}/aktuell")
        assert r.status_code == 200 and r.json["auftrag"]["id"] == echt["id"] and "bericht" not in r.json["auftrag"]
    print("Ablauf und Bericht bestanden.")


# Herkunft: test_material_importauftrag::test_probelauf_ohne_aenderung_und_frist
def test_probelauf_ohne_aenderung_und_frist():
    from app.material.services import importauftrag
    roh = katalog_zip(1, mit_dateien=False)
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        import_abwarten(c, auftrag_hoch(c, roh, trocken=False))
        # Nichts zu übernehmen: Die Datei bleibt nicht liegen, „Übernehmen“ gibt es nicht.
        a = import_abwarten(c, auftrag_hoch(c, roh))
        assert a["zustand"] == "fertig" and not a["uebernehmbar"] and not a["bericht"]["aenderungen"], a
        assert f"{a['id']}.datei" not in dateien_im_auftragsordner(tmp)
        assert c.post(f"{URL}/{a['id']}/uebernehmen", headers=H).status_code == 409
        # Ein Probelauf mit Änderungen, dessen Frist abgelaufen ist: 409 und die Datei wird aufgeräumt.
        roh2 = katalog_zip(2, mit_dateien=False)
        a = import_abwarten(c, auftrag_hoch(c, roh2))
        assert a["uebernehmbar"], a
        pfad = os.path.join(auftragsordner(tmp), a["id"] + ".json")
        with open(pfad, encoding="utf-8") as fh:
            z = json.load(fh)
        z["datei_bis"] = "2026-01-01T00:00:00+00:00"
        zustand_schreiben(tmp, z)
        r = c.post(f"{URL}/{a['id']}/uebernehmen", headers=H)
        assert r.status_code == 409 and "Stunde" in r.json["error"], r.get_json()
        with app.app_context():
            importauftrag.aufraeumen()
        assert f"{a['id']}.datei" not in dateien_im_auftragsordner(tmp)
    print("Probelauf ohne Änderung und Frist bestanden.")


# Herkunft: test_material_importauftrag::test_zweiter_import_409
def test_zweiter_import_409():
    from app.material.services import importauftrag, importer
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        c, kp = k["adm"], k["katalog"]
        los, drin = threading.Event(), threading.Event()
        echt = importer.importieren

        def haengt(*a, **kw):
            drin.set()
            assert los.wait(60)
            return echt(*a, **kw)

        warten_alt, importer.importieren, importauftrag.SPERRE_WARTEN = importauftrag.SPERRE_WARTEN, haengt, 0.3
        try:
            erster = auftrag_hoch(c, katalog_zip(2))
            assert erster.status_code == 202 and drin.wait(30), erster.get_json()
            kennung = erster.json["auftrag"]["id"]
            a = auftrag_lesen(c, kennung)
            assert a["zustand"] == "laeuft" and a["phase"] == "pruefen" and a["n"] is None, a
            # Ein zweiter Start – auch von einem anderen Konto der Material-Verwaltung – bekommt 409 mit dem laufenden.
            for wer in (c, kp):
                r = auftrag_hoch(wer, katalog_zip(1))
                assert r.status_code == 409 and r.json["auftrag"]["id"] == kennung, r.get_json()
                assert "läuft schon" in r.json["error"], r.get_json()
            # Den laufenden sieht auch das andere Konto, „eigener“ nur der Starter.
            assert auftrag_lesen(kp, kennung)["eigener"] is False and auftrag_lesen(c, kennung)["eigener"] is True
            assert kp.get(f"{URL}/aktuell").json["auftrag"]["zustand"] == "laeuft"
            # Die hochgeladene Datei des zweiten Versuchs blieb nicht liegen.
            assert [n for n in dateien_im_auftragsordner(tmp) if n.endswith(".datei")] == [f"{kennung}.datei"]
        finally:
            los.set()
            importer.importieren = echt
        a = import_abwarten(c, erster)
        assert a["zustand"] == "fertig", a
        importauftrag.SPERRE_WARTEN = warten_alt
        # Danach geht der nächste.
        assert import_abwarten(kp, auftrag_hoch(kp, katalog_zip(1)))["zustand"] == "fertig"
    print("Zweiter Import (409) bestanden.")


KIND = r"""
import io, os, sys, time
sys.path.insert(0, {tests!r})
from mat_welt import H, anmelden, make_app
from app.material.services import importer
app = make_app({tmp!r})
c = anmelden(app, "admin@example.org", "geheim123")
wo, marke = {wo!r}, {marke!r}
if wo == "ablegen":
    echt, n = importer._ablegen, [0]
    def haken(archiv, eintrag):
        n[0] += 1
        if n[0] == 3:
            open(marke, "w").close()
            time.sleep(600)
        return echt(archiv, eintrag)
    importer._ablegen = haken
else:
    echt = importer._formulare
    def haken(liste, lauf):
        if not lauf.planen:
            open(marke, "w").close()
            time.sleep(600)
        return echt(liste, lauf)
    importer._formulare = haken
with open({zip!r}, "rb") as fh:
    roh = fh.read()
r = c.post("/api/material/katalog/import", data={{"file": (io.BytesIO(roh), "katalog.zip"),
           "trocken": "1" if wo == "uebernehmen" else "0"}}, headers=H, content_type="multipart/form-data")
assert r.status_code == 202, r.get_json()
if wo == "uebernehmen":
    from app.material.services import importauftrag
    assert importauftrag.warten(r.json["auftrag"]["id"], 120)
    print(r.json["auftrag"]["id"], flush=True)
    r = c.post("/api/material/katalog/import/" + r.json["auftrag"]["id"] + "/uebernehmen", headers=H)
    assert r.status_code == 202, r.get_json()
print(r.json["auftrag"]["id"], flush=True)
time.sleep(600)
"""


def _kind_toeten(tmp, wo):
    """Einen Arbeitsprozess nachstellen, der mitten im Import endet (Neustart, Deploy): ein eigener Prozess startet den
    Import über die Schnittstelle, hält an der Stelle wo an und wird mit SIGKILL beendet – ohne jedes Aufräumen.
    „ablegen“: vor der dritten von vier Dateien (zwei liegen und stehen im Protokoll); „schreiben“: mitten in der
    Transaktion des zweiten Durchgangs, nach Kategorien und Produkten (alle vier Dateien liegen); „uebernehmen“ wie
    „schreiben“, aber als „Übernehmen“ nach einem Probelauf. Liefert die Kennung des Laufs – bei „uebernehmen“
    (Probelauf, Lauf)."""
    zip_pfad, marke = os.path.join(tmp, "probe.zip"), os.path.join(tmp, "marke")
    with open(zip_pfad, "wb") as fh:
        fh.write(katalog_zip(2))
    skript = KIND.format(tests=os.path.dirname(os.path.abspath(__file__)), tmp=tmp, wo=wo, marke=marke, zip=zip_pfad)
    protokoll = open(os.path.join(tmp, "kind.log"), "wb")
    # -S lässt site weg: Ohne PYTHONPATH fände das Kind in einer venv (.venv) weder Flask noch Pillow.
    kind = subprocess.Popen([sys.executable, "-S", "-c", skript], stdout=subprocess.PIPE, stderr=protokoll,
                            env=dict(os.environ, PYTHONPATH=os.pathsep.join(sys.path)))
    try:
        probe = ""
        if wo == "uebernehmen":
            bereit = select.select([kind.stdout], [], [], 120)[0]
            probe = kind.stdout.readline().decode().strip() if bereit else ""
        bereit = select.select([kind.stdout], [], [], 90)[0]
        kennung = kind.stdout.readline().decode().strip() if bereit else ""
        ende = time.monotonic() + 60
        while not os.path.exists(marke) and time.monotonic() < ende and kind.poll() is None:
            time.sleep(0.05)
        if not (os.path.exists(marke) and len(kennung) == 32):
            with open(os.path.join(tmp, "kind.log"), "rb") as fh:
                raise AssertionError((wo, kennung, kind.poll(), fh.read()[-3000:]))
    finally:
        os.kill(kind.pid, signal.SIGKILL)
        kind.wait(10)
        kind.stdout.close()
        protokoll.close()
    os.remove(zip_pfad)
    os.remove(os.path.join(tmp, "kind.log"))
    return (probe, kennung) if wo == "uebernehmen" else kennung


# Herkunft: test_material_importauftrag::test_prozess_weg
def test_prozess_weg():
    from app.material.services import importauftrag
    for wo in ("ablegen", "schreiben"):
        with tempfile.TemporaryDirectory() as tmp:
            app = make_app(tmp)
            c = anmelden(app, "admin@example.org", "geheim123")
            vorher = (zahl(app, "SELECT COUNT(*) AS n FROM mat_product"), zahl(app, "SELECT COUNT(*) AS n FROM mat_audit"))
            kennung = _kind_toeten(tmp, wo)
            # Die Dateien lagen schon (2 beim Ablegen, alle 4 vor dem Schreiben), das Protokoll nennt sie.
            assert len([m for m in mediendateien(tmp) if m.startswith("orig/") or m.startswith("dok/")]) == (
                2 if wo == "ablegen" else 4), mediendateien(tmp)
            with open(os.path.join(auftragsordner(tmp), kennung + ".abgelegt"), encoding="utf-8") as fh:
                assert len(fh.read().splitlines()) == (2 if wo == "ablegen" else 4)
            # Gleich danach ist das Lebenszeichen noch frisch: weiter „laeuft“, und ein Start wartet (409).
            alt, importauftrag.TOT_NACH, importauftrag.SPERRE_WARTEN = (importauftrag.TOT_NACH,
                                                                         importauftrag.SPERRE_WARTEN), 4, 0.2
            try:
                a = auftrag_lesen(c, kennung)
                assert a["zustand"] == "laeuft" and a["phase"] == ("ablegen" if wo == "ablegen" else "schreiben"), a
                assert auftrag_hoch(c, katalog_zip(1)).status_code == 409
                time.sleep(4.5)
                a = auftrag_lesen(c, kennung)
            finally:
                importauftrag.TOT_NACH, importauftrag.SPERRE_WARTEN = alt
            assert a["zustand"] == "abgebrochen" and "unterbrochen" in a["fehler"] and a["beendet"], a
            assert "bevor er gespeichert hatte" in a["fehler"] and "neuer Probelauf" in a["fehler"], a
            assert not a["uebernehmbar"], a
            assert "/" not in a["fehler"] and a["bericht"] is None, a
            # Nichts halb geschrieben, keine abgelegte Datei übrig, die hochgeladene Datei weg, Sperre frei.
            assert (zahl(app, "SELECT COUNT(*) AS n FROM mat_product"),
                    zahl(app, "SELECT COUNT(*) AS n FROM mat_audit")) == vorher, wo
            assert not [m for m in mediendateien(tmp) if "/" in m], (wo, mediendateien(tmp))
            assert dateien_im_auftragsordner(tmp) == [f"{kennung}.json"], dateien_im_auftragsordner(tmp)
            neu = import_abwarten(c, auftrag_hoch(c, katalog_zip(2), trocken=False))
            assert neu["zustand"] == "fertig" and neu["bericht"]["produkte"]["neu"] == 2, neu
            assert zahl(app, "SELECT COUNT(*) AS n FROM mat_product") == 2
        print(f"Prozess weg ({wo}) bestanden.")


# Herkunft: test_material_importauftrag::test_abgelegt_aufraeumen_behaelt_genanntes
def test_abgelegt_aufraeumen_behaelt_genanntes():
    """Ein abgebrochener Lauf, der noch committet hatte: Was die Datenbank nennt, bleibt; der Rest geht."""
    from app import db
    from app.material.services import importauftrag
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        import_abwarten(c, auftrag_hoch(c, katalog_zip(1), trocken=False))
        with app.app_context():
            genannt = db.query("SELECT image FROM mat_product", one=True)["image"]
            doknamen = [x["file_path"] for x in db.query("SELECT file_path FROM mat_product_document")]
        from werkzeug.datastructures import FileStorage

        from app.material.services import katalog
        with app.test_request_context():
            frei = katalog.foto_ablegen(FileStorage(jpeg(), filename="x.jpg"), vorschau_ganz=True)
            frei_dok = katalog._datei_ablegen(FileStorage(io.BytesIO(PDF + b"% frei\n"), filename="x.pdf"))[0]
        kennung = "e" * 32
        zustand_schreiben(tmp, {"id": kennung, "zustand": "laeuft", "trocken": False, "quelle": "k.zip",
                                "gestartet": "2026-01-01T00:00:00+00:00", "lebenszeichen": "2026-01-01T00:00:00+00:00",
                                "von_id": 1, "von": "Platzhalter"})
        with open(os.path.join(auftragsordner(tmp), kennung + ".abgelegt"), "w", encoding="utf-8") as fh:
            for zeile in (["bild", genannt], ["bild", frei], ["dokument", doknamen[0]], ["dokument", frei_dok],
                          ["bild", "../../stroemis.db"], ["bild", "kaputt"]):
                fh.write(json.dumps(zeile) + "\n")
            fh.write('["bild", "halb')
        with open(os.path.join(auftragsordner(tmp), kennung + ".datei"), "wb") as fh:
            fh.write(b"PK")
        a = auftrag_lesen(c, kennung)
        assert a["zustand"] == "abgebrochen", a
        m = mediendateien(tmp)
        assert f"orig/{genannt}" in m and f"dok/{doknamen[0]}" in m, m
        assert f"orig/{frei}" not in m and not any(frei.split(".")[0] in x for x in m) and f"dok/{frei_dok}" not in m, m
        assert os.path.exists(os.path.join(tmp, "stroemis.db"))
        assert f"{kennung}.datei" not in dateien_im_auftragsordner(tmp)
        assert f"{kennung}.abgelegt" not in dateien_im_auftragsordner(tmp)
        with app.app_context():
            importauftrag.aufraeumen()
    print("Aufräumen abgelegter Dateien bestanden.")


# Herkunft: test_material_importauftrag::test_rechte
def test_auftrag_rechte():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        a = import_abwarten(k["katalog"], auftrag_hoch(k["katalog"], katalog_zip(1, mit_dateien=False)))
        kennung = a["id"]
        for rolle in ("fuehrung", "wart", "pruefer", "nutzer"):
            c = k[rolle]
            assert auftrag_hoch(c, katalog_zip(1)).status_code == 403, rolle
            assert c.get(f"{URL}/{kennung}").status_code == 403, rolle
            assert c.get(f"{URL}/aktuell").status_code == 403, rolle
            assert c.post(f"{URL}/{kennung}/uebernehmen", headers=H).status_code == 403, rolle
        anonym = app.test_client()
        assert anonym.get(f"{URL}/{kennung}").status_code == 401
        assert anonym.post(f"{URL}/{kennung}/uebernehmen", headers=H).status_code == 401
        # Ohne X-Requested-With kein Übernehmen (CSRF).
        assert k["katalog"].post(f"{URL}/{kennung}/uebernehmen").status_code == 403
        # Fremde oder erfundene Kennung: 404 – auch nichts, was nach einem Pfad aussieht.
        for falsch in ("0" * 32, "A" * 32, "abc", kennung[:-1] + "g", "..%2Fsperre", "sperre"):
            assert k["katalog"].get(f"{URL}/{falsch}").status_code == 404, falsch
            assert k["katalog"].post(f"{URL}/{falsch}/uebernehmen", headers=H).status_code == 404, falsch
        # Ein anderes Konto der Material-Verwaltung sieht den Auftrag, übernehmen darf nur, wer ihn gestartet hat.
        b = auftrag_lesen(k["adm"], kennung)
        assert b["eigener"] is False and b["uebernehmbar"] is False and b["von"] == "katalog", b
        r = k["adm"].post(f"{URL}/{kennung}/uebernehmen", headers=H)
        assert r.status_code == 403 and "gestartet" in r.json["error"], r.get_json()
        assert auftrag_lesen(k["katalog"], kennung)["uebernehmbar"] is True
        # Im Zustand steht vom Konto nur der pseudonyme Kontoverweis (users.mat_ref) – kein Name, keine users.id –,
        # im Bericht keine Person.
        with open(os.path.join(auftragsordner(tmp), kennung + ".json"), encoding="utf-8") as fh:
            roh = fh.read()
        z = json.loads(roh)
        assert "@" not in roh and "von" not in z and "von_id" not in z, z
        assert z["von_ref"] == zahl(app, "SELECT mat_ref AS n FROM users WHERE id = ?", (k["katalog_id"],)), z
        with open(os.path.join(auftragsordner(tmp), kennung + ".bericht.json"), encoding="utf-8") as fh:
            roh = fh.read()
        assert "@" not in roh and '"von' not in roh
    print("Rechte bestanden.")


# Herkunft: test_material_importauftrag::test_fehlerfaelle
def test_fehlerfaelle():
    from app.material.services import importauftrag, importer
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        # Kaputte Datei: Auftrag „fehlgeschlagen“, der Bericht nennt den Grund; die Datei ist weg.
        for roh, name, teil in ((b"PK\x03\x04kaputt", "k.zip", "beschädigt"), (b"{kein json", "k.json", "JSON")):
            a = import_abwarten(c, auftrag_hoch(c, roh, name, trocken=False))
            assert a["zustand"] == "fehlgeschlagen" and teil in a["bericht"]["fehler"][0], a
            assert not a["bericht"]["gespeichert"] and not a["uebernehmbar"], a
        # Fehler im Katalog (Prüfregel): ebenfalls „fehlgeschlagen“ mit dem Bericht wie bisher.
        daten = {"format": "stroemis-material-katalog", "version": 2,
                 "produkte": [{"hersteller": "Platzhalterwerk", "modell": "Ohne Kategorie"}]}
        a = import_abwarten(c, auftrag_hoch(c, json.dumps(daten).encode(), "k.json"))
        assert a["zustand"] == "fehlgeschlagen" and a["bericht"]["fehler"] and a["bericht"]["trocken"], a
        # Unerwarteter Fehler im Import: „fehlgeschlagen“, Text ohne Pfad, nichts gespeichert, Sperre frei.
        echt = importer.importieren

        def kaputt(*a, **kw):
            raise RuntimeError(f"Testfehler in {tmp}/geheim")

        importer.importieren = kaputt
        try:
            a = import_abwarten(c, auftrag_hoch(c, katalog_zip(1), trocken=False))
        finally:
            importer.importieren = echt
        assert a["zustand"] == "fehlgeschlagen" and "unerwarteten Fehler" in a["fehler"], a
        assert tmp not in json.dumps(a) and "Testfehler" not in json.dumps(a), a
        assert a["bericht"]["fehler"] == [a["fehler"]] and not a["bericht"]["gespeichert"], a
        assert "Gespeichert wurde nichts" in a["fehler"], a
        assert zahl(app, "SELECT COUNT(*) AS n FROM mat_product") == 0
        # Unerwarteter Fehler NACH dem Commit: Die Meldung sagt nicht „nichts gespeichert“.
        echt_abschluss = importer._abschluss

        def nach_commit(lauf, basis):
            if lauf.bericht.get("gespeichert"):
                raise RuntimeError("Testfehler nach dem Commit")
            return echt_abschluss(lauf, basis)

        importer._abschluss = nach_commit
        try:
            a = import_abwarten(c, auftrag_hoch(c, katalog_zip(1, farbe=90), trocken=False))
        finally:
            importer._abschluss = echt_abschluss
        assert a["zustand"] == "fehlgeschlagen" and "schon geschrieben" in a["fehler"], a
        assert "Gespeichert wurde nichts" not in a["fehler"], a
        assert zahl(app, "SELECT COUNT(*) AS n FROM mat_product") == 1
        assert not [n for n in dateien_im_auftragsordner(tmp) if n.endswith((".datei", ".abgelegt"))]
        assert import_abwarten(c, auftrag_hoch(c, katalog_zip(1), trocken=False))["zustand"] == "fertig"
        # Ohne Datei weiter 400 (vor dem Speichern); kaputte Sperr- und Zustandsdateien stören nicht.
        assert c.post(URL, data={"trocken": "1"}, headers=H, content_type="multipart/form-data").status_code == 400
        with open(os.path.join(auftragsordner(tmp), "sperre"), "w", encoding="utf-8") as fh:
            fh.write("{kaputt")
        kaputt_id = "d" * 32
        with open(os.path.join(auftragsordner(tmp), kaputt_id + ".json"), "w", encoding="utf-8") as fh:
            fh.write('{"id": "' + kaputt_id + '", "zustand": "irgendwas"')
        assert c.get(f"{URL}/{kaputt_id}").status_code == 404
        assert c.get(f"{URL}/aktuell").status_code == 200
        assert import_abwarten(c, auftrag_hoch(c, katalog_zip(1)))["zustand"] == "fertig"
        # Der unlesbare Zustand verschwindet nach einer Stunde.
        os.utime(os.path.join(auftragsordner(tmp), kaputt_id + ".json"), (time.time() - 7200, time.time() - 7200))
        with app.app_context():
            importauftrag.aufraeumen()
        assert f"{kaputt_id}.json" not in dateien_im_auftragsordner(tmp)
    print("Fehlerfälle bestanden.")


# Herkunft: test_material_importauftrag::test_aufraeumen
def test_aufraeumen():
    from app.material.services import importauftrag
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        a = import_abwarten(c, auftrag_hoch(c, katalog_zip(1, mit_dateien=False), trocken=False))
        assert dateien_im_auftragsordner(tmp) == [f"{a['id']}.bericht.json", f"{a['id']}.json"]
        # Hinweis auf der Katalogseite einen Tag lang, danach nicht mehr; nach 7 Tagen sind Zustand und Bericht weg.
        pfad = os.path.join(auftragsordner(tmp), a["id"] + ".json")
        with open(pfad, encoding="utf-8") as fh:
            z = json.load(fh)
        z["beendet"] = "2026-01-01T00:00:00+00:00"
        zustand_schreiben(tmp, z)
        assert c.get(f"{URL}/aktuell").json["auftrag"] is None
        assert dateien_im_auftragsordner(tmp) == []
        # Waisen: eine Datei ohne Zustand (Start, der vor dem Zustand endete), eine liegengebliebene Zwischendatei.
        for n in ("c" * 32 + ".datei", "c" * 32 + ".json.1234abcd.neu", "fremd.txt"):
            with open(os.path.join(auftragsordner(tmp), n), "wb") as fh:
                fh.write(b"x")
        os.utime(os.path.join(auftragsordner(tmp), "c" * 32 + ".json.1234abcd.neu"), (time.time() - 120, time.time() - 120))
        with app.app_context():
            importauftrag.aufraeumen()
        assert dateien_im_auftragsordner(tmp) == ["fremd.txt"], dateien_im_auftragsordner(tmp)
        os.remove(os.path.join(auftragsordner(tmp), "fremd.txt"))
        # Der Tageslauf räumt mit auf.
        from app.material import tageslauf
        from app.material.services import erinnerung
        alt = erinnerung.tageslauf_versuchen
        erinnerung.tageslauf_versuchen = lambda: None
        try:
            with open(os.path.join(auftragsordner(tmp), "b" * 32 + ".datei"), "wb") as fh:
                fh.write(b"x")
            tageslauf._einmal(app)
        finally:
            erinnerung.tageslauf_versuchen = alt
        assert dateien_im_auftragsordner(tmp) == []
    print("Aufräumen bestanden.")


# Herkunft: test_material_importauftrag::test_fortschritt_und_kommandozeile
def test_fortschritt_und_kommandozeile():
    from flask import g

    from app import db
    from app.material.services import importer
    roh = katalog_zip(2)
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        anmelden(app, "admin@example.org", "geheim123")
        meldungen = []
        with app.test_request_context():
            g.user = None
            ohne = importer.datei_importieren(io.BytesIO(roh), trocken=True, quelle="k.zip")
            mit = importer.datei_importieren(io.BytesIO(roh), trocken=True, quelle="k.zip",
                                             fortschritt=lambda *a, **kw: meldungen.append((a, kw)))
            assert ohne == mit
            assert [m[0][0] for m in meldungen] == ["pruefen"] * 5 + ["probe"], meldungen
            assert meldungen[1][0][1:] == (0, 4) and meldungen[4][0][1:] == (3, 4), meldungen
            meldungen.clear()
            echt = importer.datei_importieren(io.BytesIO(roh), trocken=False, quelle="k.zip",
                                              fortschritt=lambda *a, **kw: meldungen.append((a, kw)))
            assert echt["gespeichert"], echt
            phasen = [m[0][0] for m in meldungen]
            assert phasen == ["pruefen"] * 5 + ["probe"] + ["ablegen"] * 8 + ["schreiben", "gespeichert"], phasen
            abgelegt = [m[1]["abgelegt"] for m in meldungen if m[1].get("abgelegt")]
            assert sorted(a[0] for a in abgelegt) == ["bild", "bild", "dokument", "dokument"], abgelegt
            assert db.query("SELECT COUNT(*) AS n FROM mat_product", one=True)["n"] == 2
        # Die Kommandozeile bleibt synchron und legt keinen Auftrag an.
        pfad = os.path.join(tmp, "cli.zip")
        with open(pfad, "wb") as fh:
            fh.write(katalog_zip(3, farbe=50))
        r = app.test_cli_runner().invoke(args=["material", "import-catalog", pfad, "--trocken"])
        assert r.exit_code == 0 and "Trockenlauf – nichts gespeichert." in r.output, r.output
        r = app.test_cli_runner().invoke(args=["material", "import-catalog", pfad])
        assert r.exit_code == 0 and "Gespeichert." in r.output, r.output
        assert dateien_im_auftragsordner(tmp) == []
    print("Fortschritt und Kommandozeile bestanden.")


# Herkunft: test_material_importauftrag::test_konto_geloescht
def test_konto_geloescht():
    """Befund 1: Der Zustand nennt das Konto nur über users.mat_ref. Nach dem Löschen steht „(gelöschtes Konto)“ da, und
    ein neues Konto, dem SQLite dieselbe Kennung gibt, kann den Probelauf nicht übernehmen."""
    from app.material.services import importauftrag
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        c1, uid = neues_konto(app, "starter@example.org", rechte={"material": 3})
        a = import_abwarten(c1, auftrag_hoch(c1, katalog_zip(1, mit_dateien=False)))
        assert a["uebernehmbar"] and a["eigener"] and a["von"] == "starter", a
        assert auftrag_lesen(k["adm"], a["id"])["von"] == "starter"
        assert k["adm"].delete(f"/api/admin/users/{uid}", headers=H).status_code == 200
        c2, uid2 = neues_konto(app, "nachfolger@example.org", rechte={"material": 3})
        assert uid2 == uid, (uid, uid2)               # ohne AUTOINCREMENT vergibt SQLite die Kennung neu
        b = auftrag_lesen(c2, a["id"])
        assert b["von"] == "(gelöschtes Konto)" and not b["eigener"] and not b["uebernehmbar"], b
        assert c2.get(f"{URL}/aktuell").json["auftrag"]["von"] == "(gelöschtes Konto)"
        r = c2.post(f"{URL}/{a['id']}/uebernehmen", headers=H)
        assert r.status_code == 403 and "gestartet" in r.json["error"], r.get_json()
        assert zahl(app, "SELECT COUNT(*) AS n FROM mat_product") == 0
        with open(os.path.join(auftragsordner(tmp), a["id"] + ".json"), encoding="utf-8") as fh:
            assert "starter" not in fh.read()
        # Ein Zustand der ersten Fassung (Name und users.id): Beim Aufräumen verschwinden beide Felder, übernehmen
        # lässt er sich nicht.
        alt_id = "a" * 32
        zustand_schreiben(tmp, {"id": alt_id, "zustand": "fertig", "trocken": True, "quelle": "k.zip",
                                "gestartet": "2026-10-24T06:00:00+00:00", "beendet": "2099-01-01T00:00:00+00:00",
                                "von_id": uid2, "von": "Platzhalter Alt", "datei_bis": "2099-01-01T00:00:00+00:00"})
        with open(os.path.join(auftragsordner(tmp), alt_id + ".datei"), "wb") as fh:
            fh.write(b"PK")
        assert c2.post(f"{URL}/{alt_id}/uebernehmen", headers=H).status_code == 403
        with app.app_context():
            importauftrag.aufraeumen()
        with open(os.path.join(auftragsordner(tmp), alt_id + ".json"), encoding="utf-8") as fh:
            z = json.load(fh)
        assert "von" not in z and "von_id" not in z and z["zustand"] == "fertig", z
        assert auftrag_lesen(c2, alt_id)["von"] is None
    print("Konto gelöscht bestanden.")


# Herkunft: test_material_importauftrag::test_plattenplatz
def test_plattenplatz():
    """Befund 2: zu wenig Platz → 507 ohne Pfad, nichts liegen geblieben; ein neuer Auftrag löscht die Dateien
    älterer Probeläufe."""
    import shutil
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        p1 = import_abwarten(c, auftrag_hoch(c, katalog_zip(1, mit_dateien=False)))
        p2 = import_abwarten(c, auftrag_hoch(c, katalog_zip(2, mit_dateien=False)))
        # Der zweite Probelauf hat die Datei des ersten gelöscht – dessen „Übernehmen“ ist überholt.
        assert f"{p1['id']}.datei" not in dateien_im_auftragsordner(tmp) and p2["uebernehmbar"], p2
        assert not auftrag_lesen(c, p1["id"])["uebernehmbar"]
        r = c.post(f"{URL}/{p1['id']}/uebernehmen", headers=H)
        assert r.status_code == 409 and "nächsten Import" in r.json["error"], r.get_json()

        from app.material.services import importauftrag
        echt = shutil.disk_usage
        shutil.disk_usage = lambda pfad: echt(pfad)._replace(free=importauftrag.RESERVE + 10)
        try:
            # Übernehmen: 507, der Probelauf bleibt übernehmbar.
            r = c.post(f"{URL}/{p2['id']}/uebernehmen", headers=H)
            assert r.status_code == 507 and "zu wenig Platz" in r.json["error"], r.get_json()
            assert tmp not in r.json["error"] and "/" not in r.json["error"], r.get_json()
            assert auftrag_lesen(c, p2["id"])["uebernehmbar"]
            # Neuer Upload: 507, keine Datei liegen geblieben (die des älteren Probelaufs ist weg).
            r = auftrag_hoch(c, katalog_zip(3, mit_dateien=False))
            assert r.status_code == 507 and "Katalogdatei" in r.json["error"] and tmp not in r.json["error"], r.get_json()
            assert not [n for n in dateien_im_auftragsordner(tmp) if n.endswith(".datei")], dateien_im_auftragsordner(tmp)
        finally:
            shutil.disk_usage = echt
        assert zahl(app, "SELECT COUNT(*) AS n FROM mat_product") == 0
        # Mit Platz geht es wieder; die Sperre ist frei.
        assert import_abwarten(c, auftrag_hoch(c, katalog_zip(1, mit_dateien=False)))["zustand"] == "fertig"
    print("Plattenplatz bestanden.")


# Herkunft: test_material_importauftrag::test_uebernehmen_abgebrochen
def test_uebernehmen_abgebrochen():
    """Ein „Übernehmen“, dessen Prozess mitten in der Schreibtransaktion endet (SIGKILL): Der Probelauf bekommt seine
    Datei zurück, „Übernehmen“ geht noch einmal (auch über die Kennung des abgebrochenen Laufs). Endet er erst nach dem
    Commit (Vermerk „gespeichert“), nicht – und die Meldung sagt, dass die Datenbank geschrieben war."""
    from app.material.services import importauftrag
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        probe, kennung = _kind_toeten(tmp, "uebernehmen")
        alt, importauftrag.TOT_NACH = importauftrag.TOT_NACH, 0
        try:
            a = auftrag_lesen(c, kennung)
        finally:
            importauftrag.TOT_NACH = alt
        assert a["zustand"] == "abgebrochen" and a["aus"] == probe and a["uebernehmbar"] and a["datei_bis"], a
        assert "noch einmal" in a["fehler"] and "bevor er gespeichert hatte" in a["fehler"], a
        p = auftrag_lesen(c, probe)
        assert p["uebernehmbar"] and p["uebernommen_in"] is None, p
        assert zahl(app, "SELECT COUNT(*) AS n FROM mat_product") == 0
        assert not [m for m in mediendateien(tmp) if "/" in m], mediendateien(tmp)
        assert sorted(n for n in dateien_im_auftragsordner(tmp) if n.endswith(".datei")) == [f"{probe}.datei"]
        r = c.post(f"{URL}/{kennung}/uebernehmen", headers=H)
        assert r.status_code == 202, r.get_json()
        echt = import_abwarten(c, r)
        assert echt["zustand"] == "fertig" and echt["aus"] == probe and echt["bericht"]["gespeichert"], echt
        assert zahl(app, "SELECT COUNT(*) AS n FROM mat_product") == 2
        assert auftrag_lesen(c, probe)["uebernommen_in"] == echt["id"] and not auftrag_lesen(c, kennung)["uebernehmbar"]

        # Nach dem Commit abgebrochen (nachgestellt): keine zweite Runde, die Meldung nennt es.
        p2 = import_abwarten(c, auftrag_hoch(c, katalog_zip(3)))
        assert p2["uebernehmbar"], p2
        with open(os.path.join(auftragsordner(tmp), p2["id"] + ".json"), encoding="utf-8") as fh:
            z2 = json.load(fh)
        neu = "b" * 32
        os.replace(os.path.join(auftragsordner(tmp), p2["id"] + ".datei"), os.path.join(auftragsordner(tmp), neu + ".datei"))
        z2.update(uebernommen_in=neu, datei_bis=None)
        zustand_schreiben(tmp, z2)
        zustand_schreiben(tmp, {"id": neu, "zustand": "laeuft", "trocken": False, "quelle": "katalog.zip",
                                "gestartet": "2026-01-01T00:00:00+00:00", "lebenszeichen": "2026-01-01T00:00:00+00:00",
                                "von_ref": z2["von_ref"], "aus": p2["id"], "phase": "schreiben", "gespeichert": True})
        a = auftrag_lesen(c, neu)
        assert a["zustand"] == "abgebrochen" and not a["uebernehmbar"] and "schon geschrieben" in a["fehler"], a
        assert not auftrag_lesen(c, p2["id"])["uebernehmbar"]
        assert not [n for n in dateien_im_auftragsordner(tmp) if n.endswith(".datei")], dateien_im_auftragsordner(tmp)
        r = c.post(f"{URL}/{neu}/uebernehmen", headers=H)
        assert r.status_code == 409 and "schon übernommen" in r.json["error"], r.get_json()
    print("Abgebrochenes Übernehmen bestanden.")


# --- 6. Petzl-Skript: Prüfformulare neutral fassen, danach per Export/Import in die Produktion --------------------------


SKRIPT = os.path.join(REPO, "scripts", "dev-skripte", "petzl_punkte_neutral.py")


PETZL = os.path.join(REPO, "scripts", "beispielbestand_petzl_punkte.json")


AKTEUR = "Skript Petzl-Prüfpunkte neutral"


NAMEN = {"Schlingen": "Textilmaterial"}


FORMULAR_TABELLEN = ("mat_formular", "mat_form", "mat_checklist_item", "mat_formular_zuweisung")


def lade(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def laufen(tmp, *schalter, adresse="http://localhost:8080", name="stroemis-dev"):
    """Das Skript wie von der Kommandozeile gegen die Datenbank in tmp – (Ausgabe, Rückgabewert). adresse: BASE_URL
    (None: nicht gesetzt), name: STROEMIS_NAME (None: nicht gesetzt)."""
    alt = {v: os.environ.get(v) for v in ("BASE_URL", "STROEMIS_NAME", "DATA_DIR")}
    for v, wert in (("BASE_URL", adresse), ("STROEMIS_NAME", name), ("DATA_DIR", tmp)):
        if wert is None:
            os.environ.pop(v, None)
        else:
            os.environ[v] = wert
    puffer, code = io.StringIO(), 0
    try:
        modul = lade("petzl_punkte_neutral_test", SKRIPT)
        with contextlib.redirect_stdout(puffer):
            modul.main(list(schalter))
    except SystemExit as exc:
        code = exc.code
    finally:
        for v, wert in alt.items():
            if wert is None:
                os.environ.pop(v, None)
            else:
                os.environ[v] = wert
    return puffer.getvalue(), code


def petzl_stand(app, mit_journal=True):
    """Alle Zeilen der Formulartabellen, die kopierten Punkte der Prüfungen und die Zahl der Journaleinträge."""
    with app.app_context():
        from app import db
        out = {t: [dict(r) for r in db.query(f"SELECT * FROM {t} ORDER BY id")] for t in FORMULAR_TABELLEN}
        out["mat_inspection_result"] = [dict(r) for r in db.query("SELECT * FROM mat_inspection_result ORDER BY id")]
        if mit_journal:
            out["journal"] = db.query("SELECT COUNT(*) AS n FROM mat_audit", one=True)["n"]
        return out


def punkte_ohne_id(app, fid):
    with app.app_context():
        from app.material.services import katalog
        return [{k: p[k] for k in ("group_name", "untergruppe", "position", "label", "editor", "mandatory",
                                   "expected_value")} for p in katalog.punkte(fid)]


def aktive(app):
    """{Titel ohne „DEMO“: aktive Version} je Formular des Pools."""
    with app.app_context():
        from app import db
        from app.material.services import importer
        return {importer.ohne_demo(r["title"]): dict(r) for r in db.query(
            "SELECT v.*, f.category_id, f.uid FROM mat_form v JOIN mat_formular f ON f.id = v.formular_id "
            "WHERE v.active = 1 ORDER BY v.id")}


def zuweisungen(app):
    """{Titel ohne „DEMO“: [(Kategorie, Produkt), …]} – über Namen, damit sich dev und „prod“ vergleichen lassen."""
    with app.app_context():
        from app import db
        from app.material.services import importer, katalog
        out = {}
        for z in db.query("SELECT z.*, k.name AS kat, p.model FROM mat_formular_zuweisung z "
                          "LEFT JOIN mat_category k ON k.id = z.category_id "
                          "LEFT JOIN mat_product p ON p.id = z.product_id ORDER BY z.id"):
            out.setdefault(importer.ohne_demo(katalog._anzeige_titel(z["formular_id"])), []).append((z["kat"], z["model"]))
        return out


def petzl_export(app):
    with app.app_context():
        from app.material.services import katalog_export
        fh = io.BytesIO()
        katalog_export.zip_bauen(fh)
        return fh.getvalue()


def petzl_import(app, zip_daten, trocken=False):
    with app.app_context():
        from flask import g

        from app.material.services import importer
        g.mat_akteur = "Test"
        bericht = importer.datei_importieren(io.BytesIO(zip_daten), trocken=trocken, quelle="Test-Export")
        assert not bericht["fehler"], bericht["fehler"]
        return bericht


def dev_anlegen(tmp, vorlagen_alt):
    """„dev“: Platzhalter-Katalog mit den 13 Petzl-Kategorien (Schlingen unter „Textilmaterial“) und einer ohne Vorlage,
    darin die DEMO-Formulare des Beispielbestands mit den früheren Texten; dazu Abwandlungen wie nach Handarbeit auf dev.
    Liefert (app, Konten, Kennungen)."""
    app, k = umgebung(tmp)
    bb = lade("material_beispielbestand_p5d_skript", os.path.join(REPO, "scripts", "material_beispielbestand.py"))
    datei = {"format": "stroemis-material-katalog", "version": 1,
             "kategorien": [{"name": NAMEN.get(n, n), "materialart": "sonstiges", "intervall_monate": 12}
                            for n in vorlagen_alt] + [{"name": "Sonderbau (Test)", "materialart": "sonstiges",
                                                       "intervall_monate": 12}],
             "produkte": [{"kategorie": ["Karabiner"], "hersteller": "Testwerk", "modell": "HMS Beta",
                           "artikelnummer": "HB-7", "materialart": "metall_hardware"},
                          {"kategorie": ["Gurte"], "hersteller": "Testwerk", "modell": "Gurt Alpha",
                           "artikelnummer": "GA-100", "materialart": "sonstiges"}]}
    with app.app_context():
        from flask import g

        from app import db
        from app.material.services import importer, katalog
        g.mat_akteur = "Test"
        assert not importer.importieren(datei, quelle="Test")["fehler"]
        petzl, platzhalter = bb.formulare(vorlagen_alt)
        assert len(petzl) == 13 and platzhalter == ["Sonderbau (Test)"], (petzl, platzhalter)
        kid = {r["name"]: r["id"] for r in db.query("SELECT id, name FROM mat_category")}
        pid = {r["model"]: r["id"] for r in db.query("SELECT id, model FROM mat_product")}
        pool = {r["category_id"]: r["id"] for r in db.query("SELECT id, category_id FROM mat_formular")}
        version = {pf: katalog._aktive_version(pf)["id"] for pf in pool.values()}
        # Gurte: von Hand weitergeführt (Version 2) – Untergruppe an einem Petzl-Punkt, ein Petzl-Punkt abgewandelt (bleibt,
        # Hinweis wegen „Sie“), eigene Punkte (einer mit „Sie“ – Hinweis).
        gurte = pool[kid["Gurte"]]
        liste = [katalog.punkt_json(p) for p in katalog.punkte(version[gurte])]
        liste[1]["untergruppe"] = "Kennzeichnung (Test)"
        liste[4]["text"] += " Testergänzung."
        liste += [{"gruppe": "Eigene Gruppe (Test)", "text": "Testpunkt eigener Zusatz", "art": "yesno", "soll": "ja"},
                  {"gruppe": "Eigene Gruppe (Test)", "text": "Testpunkt: Prüfen Sie die Testmarke.", "art": "yesno",
                   "soll": "ja"}]
        v2 = katalog.formular_anlegen({"formular_id": gurte, "vorlage_id": version[gurte]})
        katalog.formular_speichern(v2, {"punkte": liste})
        katalog.formular_aktivieren(v2)
        # Seile: ein liegen gelassener Entwurf (Version 2) – die neue Version kommt aus der aktiven (Version 1).
        katalog.formular_anlegen({"formular_id": pool[kid["Seile"]], "vorlage_id": version[pool[kid["Seile"]]]})
        # Karabiner: auch einem Produkt zugewiesen; daneben ein eigenes Formular ohne Petzl-Bezug (mit „Sie“).
        karabiner = pool[kid["Karabiner"]]
        katalog.zuweisung_setzen(karabiner, {"kategorien": [kid["Karabiner"]], "produkte": [pid["HMS Beta"]]})
        _pf, eigen = katalog.pool_anlegen({"kategorie_id": kid["Karabiner"], "titel": "Karabiner eigene Prüfung (Test)",
                                           "punkte": [{"text": "Testpunkt: Achten Sie auf die Testmarke.",
                                                       "art": "yesno", "soll": "ja"}]})
        katalog.formular_aktivieren(eigen)
    # Eine laufende Prüfung nach dem Karabiner-Formular: Sie hat die Punkte beim Start kopiert und behält sie.
    gid, _ = gliederung(k["wart"])
    a = neuer_artikel(k["wart"], pid["HMS Beta"], gid)
    r = starten(k["pruefer"], a["id"])
    assert r.status_code == 201, r.get_json()
    assert any("Sie" in x["text"] for x in r.json["pruefung"]["punkte"]), r.json["pruefung"]["punkte"]
    return app, k, {"kid": kid, "pid": pid, "pool": pool, "gurte": gurte, "karabiner": karabiner, "eigen": eigen,
                    "pruefung": r.json["pruefung"]["id"]}


def petzl_erwartet(alt_punkte, v):
    """Die Punkte der neuen Version: wie alt_punkte, nur der Text früherer Petzl-Punkte der Vorlage v neu – unabhängig vom
    Skript ausgerechnet (bei mehrdeutigem früherem Text nach der Gruppe)."""
    bb = lade("material_beispielbestand_p5d_erwartet", os.path.join(REPO, "scripts", "material_beispielbestand.py"))
    neu = {}
    for p in v["punkte"]:
        neu.setdefault(p["wortlaut"], {})[bb.petzl_gruppe(p["gruppe"])] = p["text"]
    out = []
    for p in alt_punkte:
        p = dict(p)
        je_gruppe = neu.get(p["label"], {})
        if len(set(je_gruppe.values())) == 1:
            p["label"] = next(iter(je_gruppe.values()))
        elif p["group_name"] in je_gruppe:
            p["label"] = je_gruppe[p["group_name"]]
        out.append(p)
    return out


# Herkunft: test_plan_p5d_petzl_skript::test_neu_fassen
def test_petzl_neu_fassen():
    """Die Zuordnung je Punkt: genau ein früherer Text der Vorlage, beim ABSORBICA nach der Gruppe; ein Punkt in einer
    fremden Gruppe mit mehrdeutigem Text bleibt (Hinweis), ebenso einer mit Anrede ohne bekannten Text."""
    modul = lade("petzl_punkte_neutral_einzeln", SKRIPT)
    vorlagen, fehlt = modul.bb.petzl_vorlagen()
    assert not fehlt and len(vorlagen) == 13
    alt = modul.tabelle(vorlagen)
    v = vorlagen["Selbstsicherungen"]
    zwei = [p for p in v["punkte"] if p["wortlaut"] == v["punkte"][4]["wortlaut"]]
    assert len(zwei) == 2 and zwei[0]["text"] != zwei[1]["text"], zwei

    def zeile(gruppe, text):
        return {"group_name": gruppe, "untergruppe": "", "label": text, "editor": "yesno", "mandatory": 1,
                "expected_value": "ja"}
    punkte = [zeile(modul.bb.petzl_gruppe(p["gruppe"]), p["wortlaut"]) for p in zwei]
    punkte += [zeile("Fremde Gruppe (Test)", zwei[0]["wortlaut"]), zeile("Test", "Testpunkt: Prüfen Sie das."),
               zeile("Test", "Testpunkt ohne Anrede")]
    liste, n, hinweise = modul.neu_fassen(punkte, alt["Selbstsicherungen"])
    assert n == 2 and [x["text"] for x in liste] == [zwei[0]["text"], zwei[1]["text"]] + [p["label"] for p in punkte[2:]]
    assert len(hinweise) == 2 and "Punkt 3" in hinweise[0] and "Gruppe" in hinweise[0] and "Punkt 4" in hinweise[1], \
        hinweise
    # Die unberichtigte Fassung („wortlaut_original“) zählt auch; nur innerhalb der Vorlage.
    p = next(p for p in vorlagen["Karabiner"]["punkte"] if p.get("wortlaut_original"))
    liste, n, _ = modul.neu_fassen([zeile(modul.bb.petzl_gruppe(p["gruppe"]), p["wortlaut_original"])], alt["Karabiner"])
    assert n == 1 and liste[0]["text"] == p["text"]
    assert modul.neu_fassen([zeile("", p["wortlaut"])], alt["Gurte"])[1] == 0
    # Vorlage nach der Kategorie (auch dem früheren Namen), sonst nach dem Titelende.
    assert modul.vorlage_fuer(vorlagen, "Textilmaterial", "") == "Schlingen"
    assert modul.vorlage_fuer(vorlagen, "Umbenannt (Test)", "DEMO – Prüfformular nach Petzl-Prüfbericht für X – "
                              "Abseilachten (nächstliegende Petzl-Vorlage)") == "Abseilachten"
    assert modul.vorlage_fuer(vorlagen, "Umbenannt (Test)", "Eigene Prüfung – Gurte") is None
    print("Zuordnung je Punkt bestanden.")


# Herkunft: test_plan_p5d_petzl_skript::test_skript_und_weg_in_die_produktion
def test_petzl_skript_und_weg_in_die_produktion():
    with open(PETZL, encoding="utf-8") as fh:
        vorlagen = json.load(fh)
    # Der Stand bis 06.12.2026: „text“ war der heutige „wortlaut“ (git log -p der Datei).
    vorlagen_alt = copy.deepcopy(vorlagen)
    for v in vorlagen_alt.values():
        for p in v["punkte"]:
            p["text"] = p["wortlaut"]
    with tempfile.TemporaryDirectory() as tmp_dev, tempfile.TemporaryDirectory() as tmp_prod:
        dev, k, ids = dev_anlegen(tmp_dev, vorlagen_alt)
        vorher = petzl_stand(dev)
        aktiv_vorher = aktive(dev)
        zuw_vorher = zuweisungen(dev)

        # 1. Sperren: ohne dev-Kennung, mit der Adresse der Produktion, mit unbekannter Angabe – Rückgabewert 2.
        for kw in ({"name": None}, {"name": "stroemis"}, {"adresse": "https://strömis.de"}, {"adresse": None}):
            for schalter in ((), ("--ja",)):
                aus, code = laufen(tmp_dev, *schalter, **kw)
                assert code == 2 and "nichts geändert" in aus, (kw, schalter, code, aus)
        aus, code = laufen(tmp_dev, "--jaa")
        assert code == 2 and "unbekannte Angabe" in aus and "Nichts geändert" in aus, aus
        assert petzl_stand(dev) == vorher

        # 2. Probelauf: nennt die 13 Petzl-Formulare, ändert nichts.
        aus, code = laufen(tmp_dev)
        assert code == 0, aus
        assert "Probelauf – nichts geändert." in aus and "Summe: 13 Formulare anzugleichen" in aus, aus
        assert petzl_stand(dev) == vorher
        assert "Karabiner eigene Prüfung" not in aus and "Platzhalter" not in aus, aus
        anzahl = {kat: len(v["punkte"]) for kat, v in vorlagen.items()}
        geaendert = {kat: sum(p["text"] != p["wortlaut"] for p in v["punkte"]) for kat, v in vorlagen.items()}
        assert f"{geaendert['Karabiner']} von {anzahl['Karabiner']} Punkten neu gefasst" in aus, aus
        assert f"{geaendert['Gurte'] - 1} von {anzahl['Gurte'] + 2} Punkten neu gefasst" in aus, aus
        assert "„Testpunkt: Prüfen Sie die Testmarke.“ hat eine Anrede" in aus, aus
        assert "Den Entwurf Version 2 lässt das Skript liegen" in aus and "Version 1 → Version 3" in aus, aus

        # 3. „prod“ vor dem Angleichen: Katalog aus dem dev-Export (alte Texte, ohne „DEMO“).
        prod = make_app(tmp_prod)
        petzl_import(prod, petzl_export(dev))
        prod_vorher = aktive(prod)
        assert set(prod_vorher) == set(aktiv_vorher), (sorted(prod_vorher), sorted(aktiv_vorher))
        assert all(not f["demo"] and not f["title"].startswith("DEMO") for f in prod_vorher.values())
        zuw_prod = zuweisungen(prod)
        assert zuw_prod == zuw_vorher, (zuw_prod, zuw_vorher)

        # 4. --ja: je Petzl-Formular genau eine neue aktive Version mit den erwarteten Texten.
        aus, code = laufen(tmp_dev, "--ja")
        assert code == 0, aus
        assert "Summe: 13 Formulare angeglichen" in aus and "Probelauf" not in aus, aus
        nachher = petzl_stand(dev)
        neu_aktiv = aktive(dev)
        assert set(neu_aktiv) == set(aktiv_vorher)
        assert len(nachher["mat_formular"]) == len(vorher["mat_formular"])
        assert len(nachher["mat_form"]) == len(vorher["mat_form"]) + 13
        assert nachher["mat_formular_zuweisung"] == vorher["mat_formular_zuweisung"]
        assert zuweisungen(dev) == zuw_vorher
        assert nachher["mat_inspection_result"] == vorher["mat_inspection_result"]       # laufende Prüfung unverändert
        alte_versionen = {r["id"]: r for r in vorher["mat_form"]}
        for r in nachher["mat_form"]:                                                    # alte Versionen unverändert
            if r["id"] in alte_versionen:
                assert {x: r[x] for x in r if x not in ("active", "updated_at")} == \
                    {x: alte_versionen[r["id"]][x] for x in r if x not in ("active", "updated_at")}, r
        petzl_titel = set()
        for titel, alt in aktiv_vorher.items():
            jetzt = neu_aktiv[titel]
            kategorie = next(n for n, i in ids["kid"].items() if i == alt["category_id"])
            schluessel = {v: s for s, v in NAMEN.items()}.get(kategorie, kategorie)
            if schluessel not in vorlagen or titel == "Karabiner eigene Prüfung (Test)":
                assert jetzt["id"] == alt["id"], titel                                   # nicht berührt
                continue
            petzl_titel.add(titel)
            assert jetzt["id"] != alt["id"] and jetzt["formular_id"] == alt["formular_id"], titel
            letzte = max(r["version"] for r in vorher["mat_form"] if r["formular_id"] == alt["formular_id"])
            assert jetzt["version"] == letzte + 1, (titel, jetzt["version"], letzte)
            assert jetzt["title"] == alt["title"] and jetzt["demo"] == alt["demo"] == 1, titel
            soll = petzl_erwartet(punkte_ohne_id(dev, alt["id"]), vorlagen[schluessel])
            ist = punkte_ohne_id(dev, jetzt["id"])
            assert ist == soll, (titel, [(a["label"], b["label"]) for a, b in zip(ist, soll) if a != b])
            if titel.endswith("– Gurte"):
                assert [p["label"] for p in ist[-2:]] == ["Testpunkt eigener Zusatz", "Testpunkt: Prüfen Sie die Testmarke."]
                assert any(p["untergruppe"] == "Kennzeichnung (Test)" for p in ist)
                assert sum(p["label"].endswith("Testergänzung.") for p in ist) == 1
            else:
                assert [p["label"] for p in ist] == [p["text"] for p in vorlagen[schluessel]["punkte"]], titel
        assert len(petzl_titel) == 13, sorted(petzl_titel)
        with dev.app_context():
            from app import db
            je_aktion = {a: db.query("SELECT COUNT(*) AS n FROM mat_audit WHERE user_name = ? AND action = ?",
                                     (AKTEUR, a), one=True)["n"] for a in ("angelegt", "geaendert", "aktiviert",
                                                                            "deaktiviert")}
            assert je_aktion == {"angelegt": 13, "geaendert": 13, "aktiviert": 13, "deaktiviert": 13}, je_aktion
        # Die laufende Prüfung zeigt weiter die früheren Texte, eine neue Prüfung die neuen.
        r = k["pruefer"].get(f"/api/material/pruefungen/{ids['pruefung']}")
        assert r.status_code == 200 and any("Sie" in x["text"] for x in r.json["pruefung"]["punkte"]), r.get_json()

        # 5. Zweiter Lauf: nichts zu tun.
        aus, code = laufen(tmp_dev, "--ja")
        assert code == 0 and "Nichts zu tun" in aus, aus
        assert petzl_stand(dev) == nachher

        # 6. Export (dev) → Import („prod“): Probelauf nennt je Formular eine neue Version, dann echt.
        zip_neu = petzl_export(dev)
        probe = petzl_import(prod, zip_neu, trocken=True)
        assert probe["formulare"]["neu"] == 13 and probe["formulare"]["unveraendert"] == len(prod_vorher) - 13, \
            probe["formulare"]
        assert sum("neue Version 2, aktiv" in z for z in probe["aenderungen"]) == 13, probe["aenderungen"]
        assert not probe["zuweisungen"]["neu"] and not probe["zuweisungen"]["geloest"], probe["zuweisungen"]
        assert aktive(prod) == prod_vorher                                               # Probelauf: nichts gespeichert
        petzl_import(prod, zip_neu)
        prod_nachher = aktive(prod)
        with prod.app_context():
            from app import db
            assert db.query("SELECT COUNT(*) AS n FROM mat_formular", one=True)["n"] == len(prod_vorher)
        assert zuweisungen(prod) == zuw_prod
        for titel, alt in prod_vorher.items():
            jetzt = prod_nachher[titel]
            assert jetzt["formular_id"] == alt["formular_id"] and jetzt["uid"] == alt["uid"], titel
            assert not jetzt["demo"] and jetzt["title"] == alt["title"] and not jetzt["title"].startswith("DEMO"), titel
            ist = [{x: p[x] for x in p if x != "position"} for p in punkte_ohne_id(prod, jetzt["id"])]
            dev_punkte = [{x: p[x] for x in p if x != "position"} for p in punkte_ohne_id(dev, neu_aktiv[titel]["id"])]
            assert ist == dev_punkte, titel
            assert (jetzt["version"] == 2) == (titel in petzl_titel), (titel, jetzt["version"])
        # Ein zweiter Import ändert nichts mehr.
        assert petzl_import(prod, zip_neu, trocken=True)["formulare"]["neu"] == 0
    print("Petzl-Skript: Sperre, Probelauf, --ja, zweiter Lauf und Export/Import bestanden.")


if __name__ == "__main__":
    test_rundlauf()
    test_zuordnung_und_nebenwirkungen()
    test_format1_und_json()
    test_import_kommandozeile()
    test_austausch_rechte()
    test_intervall_wandert_von_kategorie_ans_produkt()
    test_dokumentketten_mit_gleichem_titel()
    test_formular_titel_und_kennung()
    test_namenskette()
    test_namenskette_grenze()
    test_bild_an_der_uploadgrenze()
    test_importherkunft_gekuerzt()
    test_import_ohne_kritisch()
    test_zip_sicherheit()
    test_zip_verzeichnis_vor_dem_lesen()
    test_kategorie_umbenennen()
    test_alte_datei_probelauf_und_echter_lauf()
    test_kategoriewechsel_unter()
    test_gilt_weiter_und_ohne_formular()
    test_kategoriewechsel_kommandozeile()
    test_kategoriewechsel_gruppen()
    test_verschobene_kategorie()
    test_verschobene_kategorie_grenzfaelle()
    test_ablauf_und_bericht()
    test_probelauf_ohne_aenderung_und_frist()
    test_zweiter_import_409()
    test_prozess_weg()
    test_abgelegt_aufraeumen_behaelt_genanntes()
    test_auftrag_rechte()
    test_fehlerfaelle()
    test_aufraeumen()
    test_fortschritt_und_kommandozeile()
    test_konto_geloescht()
    test_plattenplatz()
    test_uebernehmen_abgebrochen()
    test_petzl_neu_fassen()
    test_petzl_skript_und_weg_in_die_produktion()
    print("Alle Tests zum Katalogimport (Katalog, Teil B) bestanden.")
