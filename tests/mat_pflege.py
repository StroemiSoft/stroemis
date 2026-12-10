"""Pflege-Welt der Materialtests – selbst kein Test (kein „test_“ im Namen): dev zurücksetzen, Bestand leeren,
Beispielbestand, Aufräumen (Schritt 37) – Funktion „pflege“ (test_mat_pflege.py, test_mat_pflege_beispielbestand.py).

Bis Dezember 2026 als Abschnitt in mat_welt.py; seit Phase 4 des Plans „Tests der Materialablage nach Funktion umbauen“
(Entscheidung 22) eine eigene Datei. Sie baut auf mat_welt auf (Konten, Katalog, Artikel); mat_welt reicht ihre Namen
beim ersten Zugriff weiter (mat_welt.__getattr__) – Tests importieren wie bisher „from mat_welt import nur_tmp“.

Diese Befehle löschen und überschreiben Daten: Jede Hilfe, die einen aufruft, prüft vorher mit nur_tmp, dass der
Datenordner unter dem temporären Verzeichnis liegt. Neue Pflege-Hilfen gehören hierher und immer mit nur_tmp."""
import contextlib
import hashlib
import importlib.util
import io
import json
import logging
import os
import re
import sqlite3
import sys
from contextlib import contextmanager
from types import SimpleNamespace

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (WURZEL, os.path.join(WURZEL, "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mat_welt import (API, H, PDF, _flach, antwort_ok, bestandsimport_uebernehmen, bestandsliste_csv,  # noqa: E402
                      datei_summe, festschreiben, gliederung, jpeg, katalog_grund, mails_abfangen,
                      mails_zurueck, neuer_artikel, neues_konto, ordner, pdf_seiten, pruef_formulare, sql, starten,
                      umgebung, welt_kopie, zeilen)


# --- Pflege: dev zurücksetzen, Bestand leeren, Beispielbestand, Aufräumen (Schritt 37) -------------------------------
# Diese Befehle löschen und überschreiben Daten. Die Hilfen, die sie aufrufen, prüfen vorher, dass der Datenordner in
# einem temporären Verzeichnis liegt (nur_tmp) – nie ./data eines Klons. (Bis Dezember 2026 in
# test_material_dev_zuruecksetzen.py, test_material_bestand_leeren.py, test_material_beispielbestand.py und
# test_material_aufraeumen.py.)


def nur_tmp(pfad):
    """Schutz der Pflege-Tests: dev-zuruecksetzen, dev-bestand-leeren und der Beispielbestand laufen nur auf einem
    Datenordner unter dem temporären Verzeichnis (tempfile.gettempdir()), nie auf ./data oder einem echten Bestand."""
    import tempfile
    wurzel = os.path.realpath(tempfile.gettempdir())
    echt = os.path.realpath(pfad or "")
    assert pfad and echt != wurzel and os.path.commonpath([wurzel, echt]) == wurzel, \
        f"Pflege-Test ohne temporären Datenordner: {pfad!r}"
    return pfad


# Bis Dezember 2026 test_material_dev_zuruecksetzen.DEV.
DEV = {"STROEMIS_NAME": "stroemis-dev", "BASE_URL": "https://dev.strömis.de"}


# Bis Dezember 2026 test_material_dev_zuruecksetzen.MODUL.
MODUL_SQL = "(tbl_name LIKE 'mat\\_%' ESCAPE '\\' OR name LIKE 'mat\\_%' ESCAPE '\\')"


# Bis Dezember 2026 test_material_dev_zuruecksetzen.MEDIEN.
MODUL_MEDIEN = (os.path.join("media", "material"), "pdf")


# Bis Dezember 2026 test_material_dev_zuruecksetzen.umwelt.
@contextmanager
def dev_umwelt(app=None, **werte):
    """Umgebungsvariablen (None entfernt) und – mit app – BASE_URL der Anwendung für die Dauer des Blocks (umwelt ohne
    app)."""
    alt = {k: os.environ.get(k) for k in werte}
    alt_cfg = app.config.get("BASE_URL") if app else None
    try:
        for k, v in werte.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        if app and werte.get("BASE_URL"):
            app.config["BASE_URL"] = werte["BASE_URL"]
        yield
    finally:
        for k, v in alt.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        if app:
            app.config["BASE_URL"] = alt_cfg


# Bis Dezember 2026 test_material_dev_zuruecksetzen.aufrufen.
def zuruecksetzen_aufrufen(app, *schalter):
    """Der Befehl wie auf der Kommandozeile – (Ausgabe samt Fehlerausgabe, Rückgabewert)."""
    nur_tmp(app.config["DATA_DIR"])
    r = app.test_cli_runner().invoke(args=["material", "dev-zuruecksetzen", *schalter])
    if r.exception and not isinstance(r.exception, SystemExit):
        raise r.exception
    return r.output, r.exit_code


# Bis Dezember 2026 test_material_dev_zuruecksetzen.dateien.
def datei_summen(wurzel, ohne=()):
    """{relativer Pfad: SHA-256} aller Dateien unter wurzel – ohne die Pfade, die mit einem aus ohne beginnen."""
    out = {}
    for w, _, namen in os.walk(wurzel):
        for n in namen:
            rel = os.path.relpath(os.path.join(w, n), wurzel)
            if not rel.startswith(ohne):
                out[rel] = datei_summe(os.path.join(w, n))
    return out


# Bis Dezember 2026 test_material_dev_zuruecksetzen.tabellen.
def modul_tabellen(conn, modul):
    """Die Tabellen des Moduls (modul=True) oder alle übrigen – ohne Volltext-Schattentabellen und sqlite_*."""
    return sorted(r[1] for r in conn.execute("PRAGMA main.table_list")
                  if r[2] == "table" and not r[1].startswith("sqlite_") and r[1].startswith("mat_") == modul)


# Bis Dezember 2026 test_material_dev_zuruecksetzen.inhalt.
def tabellen_inhalt(db_pfad, modul):
    """Jede Zeile jeder Tabelle (des Moduls oder der übrigen) und – für die übrigen – ihr Schema samt sqlite_sequence."""
    conn = sqlite3.connect(db_pfad)
    try:
        out = {t: conn.execute(f'SELECT * FROM "{t}" ORDER BY rowid').fetchall() for t in modul_tabellen(conn, modul)}
        if not modul:
            out["#schema"] = conn.execute(f"SELECT type, name, tbl_name, sql FROM sqlite_master WHERE NOT {MODUL_SQL} "
                                          "ORDER BY type, name").fetchall()
            out["#sequenz"] = conn.execute("SELECT * FROM sqlite_sequence WHERE name NOT LIKE 'mat\\_%' ESCAPE '\\' "
                                           "ORDER BY name").fetchall()
        return out
    finally:
        conn.close()


# Bis Dezember 2026 test_material_dev_zuruecksetzen.schema_modul.
def schema_modul(db_pfad):
    conn = sqlite3.connect(db_pfad)
    try:
        return (sorted(conn.execute(f"SELECT type, name, tbl_name, sql FROM sqlite_master WHERE {MODUL_SQL}")
                       .fetchall()),
                conn.execute("SELECT * FROM mat_meta ORDER BY schluessel").fetchall())
    finally:
        conn.close()


# Bis Dezember 2026 test_material_dev_zuruecksetzen.stand.
def zuruecksetzen_stand(app):
    """Alles: jede Zeile der ganzen Datenbank und jede Datei im Datenordner außer der Datenbank selbst und der (leeren)
    Sperrdatei des Katalogimports – die legt der Befehl an, um während des Laufs jeden Import fernzuhalten."""
    db = app.config["DB_PATH"]
    return {"modul": tabellen_inhalt(db, True), "aussen": tabellen_inhalt(db, False),
            "dateien": datei_summen(app.config["DATA_DIR"],
                                    ohne=("stroemis.db", os.path.join("katalog-import", "sperre")))}


# Bis Dezember 2026 test_material_dev_zuruecksetzen.rechte.
def dateirechte(pfad):
    return os.stat(pfad).st_mode & 0o777


# Bis Dezember 2026 test_material_dev_zuruecksetzen.sicherungen.
def zuruecksetzen_sicherungen(app):
    return sorted(n for n in os.listdir(app.config["DATA_DIR"]) if n.startswith("sicherung-material-"))


# Bis Dezember 2026 test_material_dev_zuruecksetzen.bestand_aufbauen.
def pflege_bestand_aufbauen(tmp):
    """Ein Bestand, der jede Art Modulinhalt hat, und daneben Konten, Wiki, Spots und Prüfungen-Modul."""
    app, k = umgebung(tmp)
    adm, kp, w = k["adm"], k["katalog"], k["wart"]
    ids = katalog_grund(adm)
    pruef_formulare(kp, ids)
    antwort_ok(kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H,
                       content_type="multipart/form-data"))
    antwort_ok(kp.post(f"/api/material/produkte/{ids['hms']}/dokumente", headers=H, content_type="multipart/form-data",
                       data={"file": (io.BytesIO(PDF + b"%platzhalter"), "anleitung.pdf"), "kind": "gebrauchsanleitung",
                             "title": "Anleitung (Platzhalter)", "valid_from": "2024-01-01"}), 201)
    gid, _ = gliederung(adm)
    lager = ordner(w, gid, "Lager Platzhalter")
    for n in range(1, 3):
        artikel = neuer_artikel(w, ids["hms"], lager, serial_no=f"PH-000{n}")
    # Ein ausgegebener Lebenslauf (Schritt 31): Zeile in mat_lebenslauf, Zähler in mat_meta.
    r = w.get(f"/materialablage/artikel/{artikel['id']}/lebenslauf.pdf")
    assert r.status_code == 200 and r.data[:4] == b"%PDF", r.status_code
    antwort_ok(w.post("/api/material/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang"}), 201)
    kopf = ["Hersteller", "Modell", "Seriennummer"]
    antwort_ok(bestandsimport_uebernehmen(w, lager, bestandsliste_csv([kopf, ["Testwerk", "HMS Beta", "PH-IMP-1"],
                                                                     ["Testwerk", "Unbekannt", "PH-IMP-2"]])), 201)
    aus, code = beispiel_laufen("--beispielbestand", "--artikel", "8")
    assert code == 0 and "festgeschrieben mit Protokoll" in aus, (code, aus)
    # Daneben: Wiki-Seite (mit Datei), Spot mit Bild, Lehrgang im Prüfungen-Modul.
    antwort_ok(adm.post("/api/wiki/pages", json={"title": "Platzhalter-Seite", "content": "Platzhaltertext"}), 201)
    antwort_ok(adm.post("/api/wiki/files", data={"file": (jpeg(), "wiki.jpg")}, headers=H,
                        content_type="multipart/form-data"))
    album = antwort_ok(adm.post("/api/albums", json={"title": "Platzhalter-Spot", "category": "wasser"}),
                       201)["album"]["id"]
    antwort_ok(adm.post(f"/api/albums/{album}/photos", data={"files": [(jpeg(), "spot.jpg")]}, headers=H,
                        content_type="multipart/form-data"), 201)
    antwort_ok(adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Platzhalter-Lehrgang"}), 201)
    return app, k


def pflege_bestand_welt(tmp):
    """pflege_bestand_aufbauen(tmp), schnell kopiert (welt_kopie) – liefert (app, k)."""
    return welt_kopie(pflege_bestand_aufbauen, tmp)


# Bis Dezember 2026 test_material_dev_zuruecksetzen.KIND.
ZURUECKSETZEN_KIND = r"""
import os, sys, time
from app import create_app
app = create_app()
from app.material.services import zuruecksetzen as z
echt = z._leeren
def halt(conn):
    os.write(1, b"BEREIT\n")
    time.sleep(120)
    return echt(conn)
z._leeren = halt
r = app.test_cli_runner().invoke(args=["material", "dev-zuruecksetzen", "--ja-alles-loeschen"])
sys.stdout.write(r.output)
sys.stdout.flush()
sys.exit(r.exit_code)
"""


# Bis Dezember 2026 test_material_dev_zuruecksetzen._kind_abbrechen.
def zuruecksetzen_kind_abbrechen(tmp, signum):
    """Den Befehl in einem eigenen Prozess starten, ihn nach dem Verschieben der Medien (in _leeren) anhalten und ihm
    signum schicken – wie docker compose restart/stop oder ein Deploy während des Laufs (Probe kill.py der Prüfung).
    Liefert (Rückgabewert, Ausgabe)."""
    import select
    import subprocess
    nur_tmp(tmp)
    # -S lässt site weg: Ohne PYTHONPATH fände das Kind in einer venv (.venv) weder Flask noch Pillow.
    env = dict(os.environ, DATA_DIR=tmp, PYTHONPATH=os.pathsep.join(sys.path), **DEV)
    kind = subprocess.Popen([sys.executable, "-S", "-c", ZURUECKSETZEN_KIND], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env=env, cwd=WURZEL)
    try:
        bereit, _, _ = select.select([kind.stdout], [], [], 120)
        assert bereit and kind.stdout.readline().strip() == b"BEREIT", "Kind meldet sich nicht"
        kind.send_signal(signum)
        aus, _ = kind.communicate(timeout=60)
    finally:
        if kind.poll() is None:
            kind.kill()
            kind.wait(timeout=30)
    return kind.returncode, aus.decode("utf-8", "replace")


# Bis Dezember 2026 test_material_bestand_leeren.BEFEHL.
LEEREN_BEFEHL = "dev-bestand-leeren"


# Bis Dezember 2026 test_material_bestand_leeren.SCHALTER.
LEEREN_SCHALTER = "--ja-bestand-loeschen"


# Bis Dezember 2026 test_material_bestand_leeren.aufrufen.
def leeren_aufrufen(app, *schalter):
    nur_tmp(app.config["DATA_DIR"])
    r = app.test_cli_runner().invoke(args=["material", LEEREN_BEFEHL, *schalter])
    if r.exception and not isinstance(r.exception, SystemExit):
        raise r.exception
    return r.output, r.exit_code


# Bis Dezember 2026 test_material_bestand_leeren.sicherungen.
def leeren_sicherungen(app):
    return sorted(n for n in os.listdir(app.config["DATA_DIR"]) if n.startswith("sicherung-"))


# Bis Dezember 2026 test_material_bestand_leeren.datenbank.
def datenbank_inhalt(db_pfad):
    """Jede Zeile jeder Tabelle (ohne Schattentabellen des Volltexts), das ganze Schema und sqlite_sequence."""
    conn = sqlite3.connect(db_pfad)
    try:
        namen = sorted(r[1] for r in conn.execute("PRAGMA main.table_list")
                       if r[2] == "table" and not r[1].startswith("sqlite_"))
        out = {t: conn.execute(f'SELECT * FROM "{t}" ORDER BY rowid').fetchall() for t in namen}
        out["#schema"] = conn.execute("SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY type, name").fetchall()
        out["#sequenz"] = conn.execute("SELECT * FROM sqlite_sequence ORDER BY name").fetchall()
        out["#spalten"] = {t: [r[1] for r in conn.execute(f'PRAGMA table_info("{t}")')] for t in namen}
        out["#volltext"] = conn.execute("SELECT COUNT(*) FROM mat_item_fts").fetchone()[0]
        return out
    finally:
        conn.close()


# Bis Dezember 2026 test_material_bestand_leeren.stand.
def leeren_stand(app):
    return {"db": datenbank_inhalt(app.config["DB_PATH"]),
            "dateien": datei_summen(app.config["DATA_DIR"],
                                    ohne=("stroemis.db", os.path.join("katalog-import", "sperre")))}


# Bis Dezember 2026 test_material_bestand_leeren.bestand_voll.
def leeren_bestand_voll(tmp):
    """pflege_bestand_aufbauen (Katalog mit Bild und Dokument, Gliederung, Artikel, Lebenslauf, Durchgang,
    Bestandsimport, Beispielbestand mit 8 Artikeln, Wiki, Spot, Lehrgang) und dazu: Ordnerfoto, Befundfoto, Prüfanhang,
    Mangelfoto, Produktmeldung mit Ordner und Foto, Rückruf, „Zuletzt besucht“ mit Artikel und Album, ein fremdes Konto
    mit @example.invalid und ein Probelauf-Verzeichnis des Katalogimports. Der Grundbestand ist kopiert
    (pflege_bestand_welt)."""
    app, k = pflege_bestand_welt(tmp)
    w, p = k["wart"], k["pruefer"]
    with app.app_context():
        from app import db
        gid = db.query("SELECT id FROM mat_folder WHERE parent_id IS NULL AND demo = 0", one=True)["id"]
        hms = db.query("SELECT id FROM mat_product WHERE model = 'HMS Beta' AND manufacturer = 'Testwerk'", one=True)["id"]
    lager = ordner(w, gid, "Lager Foto Platzhalter")
    antwort_ok(w.post(f"/api/material/ordner/{lager}/foto", data={"file": (jpeg(), "lager.jpg")}, headers=H,
                      content_type="multipart/form-data"))
    a = neuer_artikel(w, hms, lager, serial_no="PH-FOTO-1")
    pr = antwort_ok(starten(p, a["id"]), 201)["pruefung"]
    antwort_ok(p.post(f"/api/material/pruefungen/{pr['id']}/punkte/{pr['punkte'][0]['id']}/foto", headers=H,
                      content_type="multipart/form-data", data={"file": (jpeg(), "befund.jpg")}))
    antwort_ok(p.post(f"/api/material/pruefungen/{pr['id']}/anhaenge", headers=H, content_type="multipart/form-data",
                      data={"file": [(jpeg(), "scan.jpg")], "art": "foto", "titel": "Platzhalter-Scan"}), 201)
    antwort_ok(k["fuehrung"].post(f"/api/material/artikel/{a['id']}/mangel", headers=H,
                                  content_type="multipart/form-data",
                                  data={"beschreibung": "Platzhalter-Mangel", "fotos": [(jpeg(), "m.jpg")]}), 201)
    antwort_ok(w.post("/api/material/meldungen", headers=H, content_type="multipart/form-data",
                      data={"manufacturer": "Meldewerk", "model": "Platzhalter", "folder_id": str(lager),
                            "fotos": (jpeg(), "etikett.jpg")}), 201)
    antwort_ok(k["katalog"].post(f"/api/material/produkte/{hms}/rueckrufe", headers=H,
                                 json={"title": "Platzhalter-Rückruf", "serials": "", "mail": False}), 201)
    # Eine globale Suche (Protokoll in mat_global_search) – der Materialwart sucht eine Seriennummer außerhalb seines Bereichs.
    antwort_ok(w.post("/api/material/globalsuche", json={"q": "DEMO-NS-4711", "bestaetigt": True}))
    neues_konto(app, "andere@example.invalid", stufe=0)
    with app.app_context():
        from app import db, start
        uid = db.query("SELECT id FROM users WHERE email = 'admin@example.org'", one=True)["id"]
        db.execute("INSERT INTO mat_meta (schluessel, wert) VALUES (?, ?)",
                   (start.ZIELE.format(uid=uid), f'[["material", {a["id"]}, "2026-11-08 10:00:00"], '
                                                 '["karte", 1, "2026-11-08 09:00:00"]]'))
    return app, k


# Bis Dezember 2026 test_material_bestand_leeren._ohne.
def zeilen_ohne(zeilen, spalten, weg):
    """Zeilen ohne die Spalten in weg (Vergleich der Produktmeldungen ohne folder_id)."""
    idx = [i for i, s in enumerate(spalten) if s not in weg]
    return [tuple(z[i] for i in idx) for z in zeilen]


# Bis Dezember 2026 test_material_beispielbestand.KATALOG_TABELLEN.
BEISPIEL_KATALOG_TABELLEN = ("mat_category", "mat_product", "mat_product_document", "mat_form", "mat_checklist_item",
                             "mat_recall", "mat_product_request", "mat_formular", "mat_formular_zuweisung")


# Bis Dezember 2026 test_material_beispielbestand.DEMO_TITEL.
BEISPIEL_DEMO_TITEL = ("DEMO-Prüfformular (Platzhalter) – ", "DEMO – Prüfformular nach Petzl-Prüfbericht")


# Bis Dezember 2026 test_material_beispielbestand.BESTAND_TABELLEN.
BEISPIEL_BESTAND_TABELLEN = ("mat_folder", "mat_item", "mat_inspection", "mat_inspection_result", "mat_round",
                             "mat_round_item", "mat_folder_grant", "mat_audit", "users")


# Bis Dezember 2026 test_material_beispielbestand.EIGENE_DATEIEN.
BEISPIEL_EIGENE_DATEIEN = ("stroemis.db", "media/material/", "pdf/")


# Bis Dezember 2026 test_material_beispielbestand.laufen.
def beispiel_laufen(*schalter, adresse="https://dev.strömis.de", name="stroemis-dev", anpassen=None):
    """Das Skript wie von der Kommandozeile – (Ausgabe, Rückgabewert). adresse: BASE_URL für den Lauf (make_app setzt die
    der Produktion, dort legt das Skript nichts an; None: nicht gesetzt), name: STROEMIS_NAME (die dev-Kennung; None:
    nicht gesetzt). anpassen(modul) darf das Skript vorher ändern – vor dem Laden der Umgebung (es belegt dabei nur
    DATA_DIR vor, das make_app schon gesetzt hat); ein Lauf, der mit KeyboardInterrupt endet, liefert den Rückgabewert
    „unterbrochen“."""
    nur_tmp(os.environ.get("DATA_DIR"))
    alt = {v: os.environ.get(v) for v in ("BASE_URL", "STROEMIS_NAME")}
    for v, wert in (("BASE_URL", adresse), ("STROEMIS_NAME", name)):
        if wert is None:
            os.environ.pop(v, None)
        else:
            os.environ[v] = wert
    puffer, code = io.StringIO(), 0
    try:
        spec = importlib.util.spec_from_file_location("material_beispielbestand_test",
                                                      os.path.join(WURZEL, "scripts", "material_beispielbestand.py"))
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        if anpassen:
            anpassen(modul)
        with contextlib.redirect_stdout(puffer):
            modul.main(list(schalter))
    except SystemExit as exc:
        code = exc.code
    except KeyboardInterrupt:
        code = "unterbrochen"
    finally:
        for v, wert in alt.items():
            if wert is None:
                os.environ.pop(v, None)
            else:
                os.environ[v] = wert
    return puffer.getvalue(), code


# Bis Dezember 2026 test_material_beispielbestand.lauf_merken.
def beispiel_lauf_merken(ablage):
    """Für laufen(anpassen=…): legt die Instanz des Laufs (Beispielbestand) unter ablage["lauf"] ab – für Prüfungen, die
    den Plan brauchen (wer wann ausschied)."""
    def anpassen(modul):
        init = modul.Beispielbestand.__init__

        def merken(self, *a, **kw):
            init(self, *a, **kw)
            ablage["lauf"] = self
        modul.Beispielbestand.__init__ = merken
    return anpassen


# Bis Dezember 2026 test_material_beispielbestand.skript.
def beispiel_skript():
    spec = importlib.util.spec_from_file_location("material_beispielbestand_einzeln",
                                                  os.path.join(WURZEL, "scripts", "material_beispielbestand.py"))
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


# Bis Dezember 2026 test_material_beispielbestand.katalog_stand.
def katalog_stand(app, ohne_demo_formulare=False):
    """Alles, was zum Katalog gehört: jede Zeile jeder Katalogtabelle, der Export im Format 3 (katalog.json ohne
    Zeitstempel, Prüfsummen der Dateien im Archiv) und die Dateien hinter Produktbildern und Dokumenten.
    ohne_demo_formulare: die DEMO-Formulare des Beispielbestands samt Prüfpunkten, Formular im Pool und Zuweisung nicht
    mitzählen – auch nicht im Export (er nimmt aktive Formulare seit dem 04.11.2026 mit, auch DEMO)."""
    with app.app_context():
        from app import db
        from app.material.services import katalog, katalog_export
        tabellen = {t: db.query(f"SELECT * FROM {t} ORDER BY id") for t in BEISPIEL_KATALOG_TABELLEN}
        daten, dateien, _ = katalog_export.sammeln()
        daten.pop("erstellt")
        if ohne_demo_formulare:
            demo = {f["id"] for f in tabellen["mat_form"] if f["demo"] and f["title"].startswith(BEISPIEL_DEMO_TITEL)}
            pool = {f["formular_id"] for f in tabellen["mat_form"] if f["id"] in demo}
            tabellen["mat_form"] = [f for f in tabellen["mat_form"] if f["id"] not in demo]
            tabellen["mat_checklist_item"] = [c for c in tabellen["mat_checklist_item"] if c["form_id"] not in demo]
            tabellen["mat_formular"] = [f for f in tabellen["mat_formular"] if f["id"] not in pool]
            tabellen["mat_formular_zuweisung"] = [z for z in tabellen["mat_formular_zuweisung"]
                                                  if z["formular_id"] not in pool]
            daten["formulare"] = [f for f in daten["formulare"] if not f["titel"].startswith(BEISPIEL_DEMO_TITEL)]
        medien = katalog.medien_dir()
        files = {}
        for p in tabellen["mat_product"]:
            if p["image"]:
                stamm = os.path.splitext(p["image"])[0]
                for art, name in (("orig", p["image"]), ("web", stamm + ".jpg"), ("thumb", stamm + ".jpg")):
                    files[f"{art}/{name}"] = datei_summe(os.path.join(medien, art, name))
        for d in tabellen["mat_product_document"]:
            if d["file_path"]:
                files[f"dok/{d['file_path']}"] = datei_summe(os.path.join(medien, "dok", d["file_path"]))
        return {"tabellen": tabellen, "export": json.dumps(daten, ensure_ascii=False, sort_keys=True),
                "export_dateien": {k: datei_summe(v) for k, v in dateien.items()}, "dateien": files}


# Bis Dezember 2026 test_material_beispielbestand.bestand_stand.
def bestand_stand(app):
    with app.app_context():
        from app import db
        return {t: db.query(f"SELECT * FROM {t} ORDER BY rowid") for t in BEISPIEL_BESTAND_TABELLEN}


# Bis Dezember 2026 test_material_beispielbestand.fremd_stand.
def fremd_stand(app):
    """Alles außerhalb der Materialablage: jede Zeile jeder Tabelle, die nicht mat_* heißt (die Konten extra, ohne
    sqlite_sequence – die zählt auch die Tabellen des Moduls), und jede Datei im Datenordner außer Datenbank, Medien
    und Protokollen des Moduls (mit Prüfsumme)."""
    with app.app_context():
        from flask import current_app

        from app import db
        tabellen = [r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
                    if not r["name"].startswith(("mat_", "sqlite_")) and r["name"] != "users"]
        daten = current_app.config["DATA_DIR"]
        stand = {t: db.query(f"SELECT * FROM {t} ORDER BY rowid") for t in tabellen}
    dateien = {}
    for wurzel, _, namen in os.walk(daten):
        for name in namen:
            rel = os.path.relpath(os.path.join(wurzel, name), daten).replace(os.sep, "/")
            if not rel.startswith(BEISPIEL_EIGENE_DATEIEN):
                dateien[rel] = datei_summe(os.path.join(wurzel, name))
    return {"tabellen": stand, "dateien": dateien}


# Bis Dezember 2026 test_material_beispielbestand.platzhalterkatalog.
def platzhalterkatalog(k):
    """Echte Produkte (ohne DEMO-Kennzeichen, Platzhalter): Gurt Alpha (textil, 10 Jahre, zugewiesenes Formular mit
    Ja/Nein, Zahl ohne Soll und freiem Text), HMS Beta (Metall, Standard der Kategorie), Helm Gamma (ohne Formular). Dazu
    ein Produktbild, ein Dokument als Datei und eins als Link, ein inaktiver Formularentwurf und ein DEMO-Teil."""
    kp = k["katalog"]
    ids = katalog_grund(k["adm"])
    ids["formulare"] = pruef_formulare(kp, ids)
    r = kp.post("/api/material/kategorien", json={"name": "Helme (Test)", "parent_id": ids["psa"],
                                                  "default_material_kind": "sonstiges", "default_interval_months": 12})
    assert r.status_code == 201, r.get_json()
    r = kp.post("/api/material/produkte", json={"category_id": r.json["kategorie"]["id"], "manufacturer": "Testwerk",
                                                "model": "Helm Gamma", "article_no": "HG-3", "material_kind": "sonstiges"})
    assert r.status_code == 201, r.get_json()
    ids["helm"] = r.json["produkt"]["id"]
    r = kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H,
                content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    r = kp.post(f"/api/material/produkte/{ids['hms']}/dokumente", headers=H, content_type="multipart/form-data",
                data={"file": (io.BytesIO(PDF + b"%test"), "anleitung.pdf"), "kind": "gebrauchsanleitung",
                      "title": "Anleitung HMS Beta (Test)", "valid_from": "2024-01-01"})
    assert r.status_code == 201, r.get_json()
    r = kp.post(f"/api/material/kategorien/{ids['gurte']}/dokumente",
                json={"kind": "pflegehinweis", "title": "Pflege (Test)", "url": "https://hersteller.example/pflege"})
    assert r.status_code == 201, r.get_json()
    r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["karabiner"], "titel": "HMS Beta (Entwurf)",
                                                      "punkte": [{"text": "Testpunkt Entwurf", "art": "yesno", "soll": "ja"}]})
    assert r.status_code == 201, r.get_json()
    # DEMO-Teil über die Dienste (der Katalogimport übernimmt seit dem 04.11.2026 kein DEMO-Kennzeichen mehr).
    with k["adm"].application.test_request_context():
        from flask import g

        from app.material.services import katalog
        g.mat_akteur = "Test"
        baum = katalog.kategorie_anlegen({"name": "DEMO Testbaum", "default_material_kind": "metall_hardware",
                                          "default_interval_months": 12}, demo=True)
        ids["demo"] = katalog.produkt_anlegen({"category_id": baum, "manufacturer": "DEMO-Testwerk", "model": "DEMO Teil",
                                               "article_no": "DEMO-T-1", "material_kind": "metall_hardware"}, demo=True)
        pf, vid = katalog.pool_anlegen({"kategorie_id": baum, "titel": "DEMO-Formular", "punkte": [
            {"text": "DEMO-Prüfpunkt", "art": "yesno", "soll": "ja"}]}, demo=True)
        katalog.formular_aktivieren(vid)
        katalog.zuweisung_setzen(pf, {"kategorien": [baum]})
    return ids


# Bis Dezember 2026 test_material_beispielbestand.protokoll_text.
def protokoll_text(app, rel):
    with app.app_context():
        from flask import current_app
        return _flach(" ".join(pdf_seiten(os.path.join(current_app.config["DATA_DIR"], rel))))


# Bis Dezember 2026 test_material_beispielbestand.antworten.
def beispiel_antworten(*liste):
    """Ersatz für input() im Skript: liefert die Antworten der Reihe nach (eine Ausnahmeklasse wird geworfen) und merkt
    sich die Fragen."""
    fragen, rest = [], list(liste)

    def eingabe(frage=""):
        fragen.append(frage)
        a = rest.pop(0)
        if isinstance(a, type) and issubclass(a, BaseException):
            raise a
        return a
    return eingabe, fragen


# Bis Dezember 2026 test_material_beispielbestand.am_terminal.
def beispiel_am_terminal(*liste, vorgabe=None, ablage=None):
    """Für laufen(anpassen=…): als säße jemand am Terminal und tippte liste (ohne liste: kein Terminal); vorgabe ersetzt
    die Vorgabe der Artikelzahl, ablage merkt sich den Lauf (lauf_merken) und die Fragen (ablage["fragen"])."""
    ablage = {} if ablage is None else ablage
    merken = beispiel_lauf_merken(ablage)

    def anpassen(modul):
        merken(modul)
        if vorgabe:
            modul.VORGABE_ARTIKEL = vorgabe
        if liste:
            modul.interaktiv = lambda: True
            modul.input, ablage["fragen"] = beispiel_antworten(*liste)
        else:
            modul.interaktiv = lambda: False
            modul.input, ablage["fragen"] = beispiel_antworten()
    return anpassen


# Bis Dezember 2026 test_material_beispielbestand.erstbestand.
def beispiel_erstbestand(app):
    """Zahl der Artikel des Beispielbestands ohne Nachkäufe (Seriennummer „DEMO-…“ ohne -E/-N am Ende)."""
    with app.app_context():
        from app import db
        return len([i for i in db.query("SELECT serial_no FROM mat_item WHERE serial_no LIKE 'DEMO-%'")
                    if not re.search(r"-[EN]$", i["serial_no"])])


# Bis Dezember 2026 test_material_aufraeumen._spalten.
def spalten_von(conn, tabelle):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({tabelle})")]


# Bis Dezember 2026 test_material_aufraeumen._schema.
def schema_alle(pfad):
    conn = sqlite3.connect(pfad)
    try:
        return {(r[0], r[1]): " ".join((r[2] or "").split()) for r in conn.execute(
            "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
    finally:
        conn.close()


# Bis Dezember 2026 test_material_aufraeumen._tabellen.
def tabellen_von(conn):
    return [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
                                       "ORDER BY name")]


# Bis Dezember 2026 test_material_aufraeumen._hash.
def tabelle_summe(conn, tabelle, spalten):
    """Prüfsumme über alle Zeilen einer Tabelle (Kennung und die genannten Spalten)."""
    liste = ", ".join(f'"{s}"' for s in spalten)
    try:
        zeilen_ = conn.execute(f"SELECT rowid, {liste} FROM {tabelle} ORDER BY rowid").fetchall()
    except sqlite3.OperationalError:                     # ohne rowid (WITHOUT ROWID, manche virtuellen Tabellen)
        zeilen_ = sorted(conn.execute(f"SELECT {liste} FROM {tabelle}").fetchall(), key=repr)
    return hashlib.sha256(repr(zeilen_).encode()).hexdigest(), len(zeilen_)


# Bis Dezember 2026 test_material_aufraeumen._bestand.
def tabellen_summen(conn, spalten_je_tabelle):
    """Prüfsumme und Zeilenzahl je Tabelle; mat_meta ohne die Schemaversion (sie zählt der Schritt hoch)."""
    out = {t: tabelle_summe(conn, t, s) for t, s in spalten_je_tabelle.items() if t != "mat_meta"}
    out["mat_meta"] = conn.execute("SELECT schluessel, wert FROM mat_meta WHERE schluessel <> 'schema_version' "
                                   "ORDER BY schluessel").fetchall()
    return out


# Bis Dezember 2026 test_material_aufraeumen.ohne_mails.
@contextmanager
def ohne_mails():
    """Mails von Antrag, Mangel und Meldung abfangen (verworfen) – echte Mails gehen ohnehin nie hinaus."""
    from app.material.services import antrag, mangel, meldung
    alt = [mails_abfangen(d, lambda an, betreff, text: True) for d in (antrag, mangel, meldung)]
    try:
        yield
    finally:
        for a in reversed(alt):
            mails_zurueck(a)


# Bis Dezember 2026 test_material_aufraeumen.startprotokoll.
@contextmanager
def startprotokoll():
    """Die Warnungen der Migration (models._NACH_DEM_FESTSCHREIBEN) mitschreiben."""
    out = []
    h = logging.Handler()
    h.emit = lambda r: out.append(r.getMessage())
    log = logging.getLogger("app.material.models")
    log.addHandler(h)
    try:
        yield out
    finally:
        log.removeHandler(h)


# Bis Dezember 2026 test_material_aufraeumen._altbestand.
def aufraeumen_altbestand(tmp):
    """Auf Stand 36: Katalog, Gliederung mit Lager, Artikel A (festgeschrieben geprüft, mit Protokoll), B und C, eine
    Wiki-Seite, eine Produktmeldung, ein offener Antrag an A, eine Mangelmeldung an C. Danach Werte in allen elf
    Spalten, die Schritt 37 entfernt – an B (nicht geprüft) und am Formular, wie sie ein älterer Stand hinterließ;
    parent_item_id unter Umgehung des Wächters aus Schritt 26 (sonst gäbe es keinen Wert zu verlieren), mat_katalog wie
    die Zeile, die db.MIGRATIONS bis Schritt 37 anlegte."""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    formulare = pruef_formulare(k["katalog"], ids)
    gid, _ = gliederung(k["wart"])
    a = neuer_artikel(k["wart"], ids["hms"], gid, serial_no="AUF-0001")["id"]
    b = neuer_artikel(k["wart"], ids["hms"], gid, serial_no="AUF-0002")["id"]
    c = neuer_artikel(k["wart"], ids["hms"], gid, serial_no="AUF-0003")["id"]
    r = starten(k["pruefer"], a)
    assert r.status_code == 201, r.get_json()
    pid = r.json["pruefung"]["id"]
    r = festschreiben(k["pruefer"], pid, ergebnis="einsatzbereit")
    assert r.status_code == 200, r.get_json()
    seite = k["adm"].post("/api/wiki/pages", json={"title": "Platzhalter Seite", "content": "Platzhalter"})
    assert seite.status_code == 201, seite.get_json()
    seite = seite.json["page"]["id"]
    r = k["wart"].post(f"{API}/meldungen", json={"manufacturer": "Testwerk", "model": "Platzhalter gemeldet",
                                                  "folder_id": gid})
    assert r.status_code == 201, r.get_json()
    mid = r.json["meldung"]["id"]
    r = k["wart"].post(f"{API}/artikel/{a}/antrag", headers=H, json={"serial_no": "AUF-0001-NEU",
                                                                      "begruendung": "Platzhalter Begründung"})
    assert r.status_code == 201, r.get_json()
    r = k["fuehrung"].post(f"{API}/artikel/{c}/mangel", headers=H, content_type="multipart/form-data",
                           data={"beschreibung": "Platzhalter Mangel", "fotos": [(jpeg(), "m.jpg")]})
    assert r.status_code == 201, r.get_json()
    # Werte in den Spalten, die Schritt 37 entfernt.
    sql(app, "UPDATE mat_form SET wiki_page_id = ? WHERE id = ?", (seite, formulare["karabiner"]))
    sql(app, "UPDATE mat_product SET wiki_page_id = ? WHERE id = ?", (seite, ids["hms"]))
    sql(app, "UPDATE mat_folder SET owner_user_id = ? WHERE id = ?", (k["wart_id"], gid))
    sql(app, "DROP TRIGGER mat_item_kein_teil_aendern")
    sql(app, "UPDATE mat_item SET parent_item_id = ?, lock_cause = 'eigen', set_lock_origin = 'teil', set_pruefen = 1 "
             "WHERE id = ?", (c, b))
    sql(app, "UPDATE mat_product_request SET is_set = 1, set_teile = 'Platzhalter Teil 1' WHERE id = ?", (mid,))
    sql(app, "UPDATE mat_checklist_item SET is_critical = 1 WHERE form_id = ?", (formulare["karabiner"],))
    sql(app, "ALTER TABLE users ADD COLUMN mat_katalog INTEGER NOT NULL DEFAULT 0")
    sql(app, "UPDATE users SET mat_katalog = 1 WHERE id = ?", (k["katalog_id"],))
    punkte = zeilen(app, "SELECT COUNT(*) AS n FROM mat_checklist_item WHERE form_id = ?", (formulare["karabiner"],))[0]["n"]
    return SimpleNamespace(app=app, k=k, ids=ids, gid=gid, a=a, b=b, c=c, pid=pid, seite=seite, mid=mid, punkte=punkte)
