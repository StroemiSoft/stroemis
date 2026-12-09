"""Pflege der Materialablage auf dev (app/material/services/zuruecksetzen.py, bestand_leeren.py, cli.py) und das
Aufräumen von Schritt 37:  python tests/test_mat_pflege.py  oder  pytest tests/test_mat_pflege.py

Funktion „pflege“ des Plans „Tests der Materialablage nach Funktion umbauen“ (der Beispielbestand steht in
test_mat_pflege_beispielbestand.py – die Funktion ist auf zwei Dateien verteilt, damit keine über ~200 s läuft).

  1. dev zurücksetzen (flask material dev-zuruecksetzen, Wunsch vom 23.10.2026): Ohne dev-Kennung (STROEMIS_NAME auf
     „-dev“), mit BASE_URL der Produktion (Umgebung oder Anwendung, alle Schreibweisen) oder ohne --ja-alles-loeschen
     lehnt der Befehl mit 2 ab und ändert nichts; --trocken zeigt nur. Danach sind alle mat_-Tabellen leer, Schema und
     mat_meta gleichen einer neuen Installation, die Sicherung enthält die alte Datenbank Zeile für Zeile und die Medien
     Datei für Datei, alles außerhalb des Moduls ist byteidentisch; Scheitern, SIGTERM/SIGHUP und ein laufender
     Katalogimport lassen alles, wie es war, nach SIGKILL bringt LIESMICH.txt die Medien zurück.
  2. Nur den Bestand leeren (flask material dev-bestand-leeren, Wunsch vom 08.11.2026): Bestand leer; Katalog,
     Formulare, Rückrufe, Meldungen (ohne Ordner), Katalog- und Kontojournal, Konten (bis auf die DEMO-Konten des
     Beispielbestands), übrige Module, Zähler und Schema bleiben; die Medien des Bestands liegen in der Sicherung.
  3. Aufräumen (Schritt 37, Wunsch vom 04.11.2026): elf Spalten und drei Objekte fallen weg, alles andere bleibt Zeile
     für Zeile; SQLite < 3.35; Schnittstelle je Rolle ohne die alten Felder und Wege; Reste im Code.

Bis Dezember 2026 standen diese Prüfungen in test_material_dev_zuruecksetzen.py, test_material_bestand_leeren.py und
test_material_aufraeumen.py; die Herkunft steht an jedem Test. Was test_material_aufraeumen::test_statisch als Quelltext
prüfte, steht als Schnittstelle in test_schritt_37_schnittstelle bzw. als Regel in test_regeln_quelltext.py
(test_kein_rest_von_schritt_37, test_journalfelder_in_beiden_sprachen).

Diese Befehle löschen Daten: Jeder Test arbeitet in einem eigenen temporären Ordner (tempfile.TemporaryDirectory), und
die Hilfen in mat_welt.py, die einen Befehl aufrufen (zuruecksetzen_aufrufen, leeren_aufrufen, beispiel_laufen,
zuruecksetzen_kind_abbrechen), prüfen vorher, dass der Datenordner dort liegt (nur_tmp). Der Bestand mit jeder Art
Modulinhalt wird je Prozess einmal gebaut und kopiert (pflege_bestand_welt). Die Körper rufen einige Hilfen unter ihren
alten Kurznamen (Import mit „as“). Alle Namen und Nummern hier sind Platzhalter."""
import errno
import io
import os
import re
import sqlite3
import subprocess
import sys
import tempfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from mat_welt import (API, DEV, H, PDF, bis_schritt, endversion, festschreiben, gleich_wie_unbekannt,  # noqa: E402
                      gliederung, jpeg, katalog_grund, leeren_aufrufen, leeren_bestand_voll, leeren_sicherungen,
                      leeren_stand, make_app, neuer_artikel, ohne_mails, pflege_bestand_welt,
                      protokoll_zeile, pruef_formulare, schema_modul, starten, startprotokoll, umgebung,
                      zuruecksetzen_aufrufen, zuruecksetzen_kind_abbrechen, zuruecksetzen_sicherungen,
                      zuruecksetzen_stand, zeilen)
from mat_welt import beispiel_laufen  # noqa: E402
from mat_welt import antwort_ok as ok  # noqa: E402
from mat_welt import aufraeumen_altbestand as _altbestand  # noqa: E402
from mat_welt import datei_summen as dateien  # noqa: E402
from mat_welt import datenbank_inhalt as datenbank  # noqa: E402
from mat_welt import dateirechte as rechte  # noqa: E402
from mat_welt import dev_umwelt as umwelt  # noqa: E402
from mat_welt import LEEREN_BEFEHL as BEFEHL  # noqa: E402
from mat_welt import LEEREN_SCHALTER as SCHALTER  # noqa: E402
from mat_welt import MODUL_MEDIEN as MEDIEN  # noqa: E402
from mat_welt import ordner as ordner_neu  # noqa: E402
from mat_welt import schema_alle as _schema  # noqa: E402
from mat_welt import spalten_von as _spalten  # noqa: E402
from mat_welt import tabellen_inhalt as inhalt  # noqa: E402
from mat_welt import tabellen_summen as _bestand  # noqa: E402
from mat_welt import tabellen_von as _tabellen  # noqa: E402
from mat_welt import zeilen_ohne as _ohne  # noqa: E402
from mat_welt import ZURUECKSETZEN_KIND as KIND  # noqa: E402

REPO = WURZEL


# --- 1. dev zurücksetzen (flask material dev-zuruecksetzen) ------------------------------------------------------------

# Herkunft: test_material_dev_zuruecksetzen::test_sperren
def test_zuruecksetzen_sperren():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        gid, _ = gliederung(k["adm"])
        neuer_artikel(k["wart"], ids["hms"], ordner_neu(k["wart"], gid, "Lager Platzhalter"), serial_no="PH-1")
        vorher = zuruecksetzen_stand(app)
        faelle = [
            ({"STROEMIS_NAME": None, "BASE_URL": DEV["BASE_URL"]}, "STROEMIS_NAME ist „nicht gesetzt“"),
            ({"STROEMIS_NAME": "stroemis", "BASE_URL": DEV["BASE_URL"]}, "STROEMIS_NAME ist „stroemis“"),
            ({"STROEMIS_NAME": "stroemis-dev-alt", "BASE_URL": DEV["BASE_URL"]}, "nicht die Entwicklung"),
            ({"STROEMIS_NAME": "stroemis-dev", "BASE_URL": "https://strömis.de"}, "BASE_URL in der Umgebung ist"),
            ({"STROEMIS_NAME": "stroemis-dev", "BASE_URL": "https://www.xn--strmis-yxa.de/"}, "frei ist nur"),
        ]
        for werte, text in faelle:
            for schalter in (("--ja-alles-loeschen",), ("--trocken",), ("--trocken", "--ja-alles-loeschen"), ()):
                with umwelt(app, **werte):
                    aus, code = zuruecksetzen_aufrufen(app, *schalter)
                assert code == 2 and text in aus and "nichts geändert" in aus, (werte, schalter, code, aus)
        # dev, aber ohne Schalter: abgelehnt.
        with umwelt(app, **DEV):
            aus, code = zuruecksetzen_aufrufen(app)
        assert code == 2 and "Ohne --ja-alles-loeschen" in aus and "--trocken" in aus, (code, aus)
        # --trocken zeigt, ändert nichts – auch zusammen mit dem Schalter.
        for schalter in (("--trocken",), ("--trocken", "--ja-alles-loeschen")):
            with umwelt(app, **DEV):
                aus, code = zuruecksetzen_aufrufen(app, *schalter)
            assert code == 0 and aus.startswith("Probelauf – nichts geändert."), (code, aus)
            assert "mat_item " in aus and "Sicherung nach:" in aus and "sicherung-material-" in aus, aus
            assert "media/material" in aus and "pdf" in aus and f"Version {endversion()}" in aus and "Bleibt: Konten" in aus, aus
        # BASE_URL der Anwendung (Leitstelle → Einstellungen) zeigt auf die Produktion, die Umgebung auf dev.
        with app.app_context():
            from app import db
            db.execute("INSERT INTO einstellungen (schluessel, wert, geaendert_am) VALUES ('BASE_URL', "
                       "'https://strömis.de', ?)", (db.now(),))
        with umwelt(app, **DEV):
            aus, code = zuruecksetzen_aufrufen(app, "--ja-alles-loeschen")
        assert code == 2 and "BASE_URL der Anwendung" in aus, (code, aus)
        with app.app_context():
            from app import db
            db.execute("DELETE FROM einstellungen WHERE schluessel = 'BASE_URL'")
            from app import einstellungen
            einstellungen.anwenden()                 # der übernommene Wert geht zurück (wie bei der nächsten Anfrage)
        assert zuruecksetzen_stand(app) == vorher and not zuruecksetzen_sicherungen(app)
    print("Sperren bestanden.")


# Herkunft: test_material_dev_zuruecksetzen::test_sperre_schreibweisen
def test_zuruecksetzen_sperre_schreibweisen():
    """Befund 1: BASE_URL als Positivliste – bereinigt (Leerraum, Schema, NFKC/NFD, ideographischer Punkt, IDNA, groß/
    klein), frei nur „dev.…“, localhost und 127.0.0.1. Die Fälle aus der Probe sperre.py der Prüfung, je einmal in der
    Umgebung (Anwendung auf dev) und in der Anwendung (Umgebung auf dev); dazu sperrgrund() und der Probelauf."""
    import unicodedata
    from app.material.services import zuruecksetzen as z
    nfd = unicodedata.normalize("NFD", "https://strömis.de")
    gesperrt = ["https://strömis.de", "HTTPS://STRÖMIS.DE/", "https://strömis.de:443/x", "https://xn--strmis-yxa.de",
                "https://XN--STRMIS-YXA.DE", "https://strömis.de.", "https://www.strömis.de", "https://user:pw@strömis.de",
                "strömis.de", "//strömis.de", " https://strömis.de", "https://strömis.de ", nfd, "https://strömis。de",
                "https://STRÖMIS.de", "https://strömis.de\t", "https://wiki.strömis.de", "", None, "https://[::1]",
                "http://strömis.de:abc", "https://[", "https://dev", "https://devströmis.de", "https://ｓｔｒöｍｉｓ．ｄｅ",
                "   "]
    frei = ["https://dev.strömis.de", "dev.strömis.de", " https://dev.strömis.de\n", unicodedata.normalize(
        "NFD", "https://dev.strömis.de"), "https://dev.strömis。de", "HTTPS://DEV.XN--STRMIS-YXA.DE/", "https://ｄｅｖ．strömis.de",
        "http://localhost:8080", "http://127.0.0.1:8080", "https://dev.strömis.de."]
    for a in gesperrt:
        assert not z.adresse_frei(a), (a, z.host(a))
    for a in frei:
        assert z.adresse_frei(a), (a, z.host(a))
    assert z.host(nfd) == z.host("https://strömis。de") == z.host("strömis.de ") == "xn--strmis-yxa.de"
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        vorher = zuruecksetzen_stand(app)
        for a in gesperrt + frei:
            for wo in ("umgebung", "anwendung"):
                env = dict(DEV) if wo == "anwendung" else {"STROEMIS_NAME": DEV["STROEMIS_NAME"], "BASE_URL": a}
                alt_env = {k: os.environ.get(k) for k in env}
                os.environ.update({k: v for k, v in env.items() if v is not None})
                if env["BASE_URL"] is None:
                    os.environ.pop("BASE_URL", None)
                app.config["BASE_URL"] = a if wo == "anwendung" else DEV["BASE_URL"]
                try:
                    with app.app_context():
                        grund = z.sperrgrund()
                    aus, code = zuruecksetzen_aufrufen(app, "--trocken")
                finally:
                    for k, v in alt_env.items():
                        if v is None:
                            os.environ.pop(k, None)
                        else:
                            os.environ[k] = v
                ist_frei = a in frei
                assert (grund is None) == ist_frei and code == (0 if ist_frei else 2), (a, wo, grund, code, aus)
                if not ist_frei:
                    teil = "BASE_URL in der Umgebung" if wo == "umgebung" else "BASE_URL der Anwendung"
                    assert teil in grund and ("fehlt" in grund or "ist „" in grund), (a, wo, grund)
        assert zuruecksetzen_stand(app) == vorher and not zuruecksetzen_sicherungen(app)
    print("Sperre Schreibweisen bestanden.")


# Herkunft: test_material_dev_zuruecksetzen::test_zuruecksetzen
def test_zuruecksetzen():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = pflege_bestand_welt(tmp)
        db_pfad = app.config["DB_PATH"]
        vorher = zuruecksetzen_stand(app)
        medien_vorher = {rel: dateien(os.path.join(tmp, rel)) for rel in MEDIEN}
        modul = vorher["modul"]
        for t in ("mat_item", "mat_inspection", "mat_round", "mat_import", "mat_import_row", "mat_audit",
                  "mat_product_document", "mat_folder_grant", "mat_lebenslauf"):
            assert modul[t], t
        assert any(r for r in modul["mat_inspection"]) and medien_vorher["pdf"] and medien_vorher[MEDIEN[0]]
        with umwelt(app, **DEV):
            aus, code = zuruecksetzen_aufrufen(app, "--ja-alles-loeschen")
        assert code == 0, (code, aus)
        assert "Materialablage zurückgesetzt. Sicherung:" in aus and "docker compose restart" in aus, aus
        assert "demo-wart-a@example.invalid (DEMO-Materialwart Flussland)" in aus and "über die Leitstelle löschen" in aus, aus
        (ordner,) = zuruecksetzen_sicherungen(app)
        sicherung = os.path.join(tmp, ordner)
        nachher = zuruecksetzen_stand(app)
        # Alle mat_-Tabellen leer bis auf mat_meta und die Wertetabelle der Nutzungsklassen (Schritt 41, Startwerte); Schema,
        # mat_meta und Wertetabelle wie bei einer neuen Installation.
        assert {t: z for t, z in nachher["modul"].items() if z and t not in ("mat_meta", "mat_usage_class")} == {}, \
            nachher["modul"]
        assert [z[:5] for z in nachher["modul"]["mat_usage_class"]] == [
            ("ohne", "ohne Benutzung", 10, 1, 1), ("1-2", "1–2x jährlich", 8, 2, 1), ("3-5", "3–5x jährlich", 7, 3, 1),
            ("bis10", "bis zu 10x jährlich", 6, 4, 1), ("unbekannt", "nicht bekannt", 6, 5, 1)], nachher["modul"]["mat_usage_class"]
        with tempfile.TemporaryDirectory() as frisch:
            neu = make_app(frisch)
            assert schema_modul(db_pfad) == schema_modul(neu.config["DB_PATH"])
        assert dict(nachher["modul"]["mat_meta"])["schema_version"] == endversion()
        assert not any(k.startswith("lebenslauf_zaehler_") for k in dict(nachher["modul"]["mat_meta"]))
        # Außerhalb des Moduls byteidentisch: jede Zeile, jedes Schema-Objekt, jede Datei (Konten, Wiki, Spots,
        # Prüfungen, Einstellungen – auch die Modulstufe 3 der Material-Verwaltung ohne Plattform-Verwaltung).
        assert nachher["aussen"] == vorher["aussen"]
        with app.app_context():
            from app import db
            assert db.query("SELECT recht_material FROM users WHERE email = 'demo-mv@example.invalid'",
                            one=True)["recht_material"] == 3
        assert {p: s for p, s in nachher["dateien"].items() if not p.startswith(ordner)} == {
            p: s for p, s in vorher["dateien"].items() if not p.startswith(MEDIEN)}
        # Sicherung: die alte Datenbank Zeile für Zeile (gewöhnliches Journal, quick_check), die Medien verschoben.
        kopie = os.path.join(sicherung, "stroemis.db")
        assert inhalt(kopie, True) == vorher["modul"] and inhalt(kopie, False) == vorher["aussen"]
        c = sqlite3.connect(kopie)
        assert c.execute("PRAGMA journal_mode").fetchone()[0] == "delete" and c.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        c.close()
        for rel in MEDIEN:
            assert dateien(os.path.join(sicherung, rel)) == medien_vorher[rel], rel
            assert not dateien(os.path.join(tmp, rel)), rel
        with open(os.path.join(sicherung, "LIESMICH.txt"), encoding="utf-8") as fh:
            liesmich = fh.read()
        assert f"cp data/{ordner}/stroemis.db data/stroemis.db" in liesmich and f"mv data/{ordner}/pdf data/pdf" in liesmich
        assert f"mv data/{ordner}/media/material data/media/material" in liesmich and "docker compose up -d" in liesmich
        assert "LAUF UNVOLLSTÄNDIG" not in liesmich and "BITTE LÖSCHEN" in liesmich and "Passwort-Hash" in liesmich
        assert f"rm -rf data/{ordner}" in liesmich and f"rm -rf data/{ordner}" in aus and "Passwort-Hash" in aus
        # Personendaten: Ordner 0700, Kopie und LIESMICH 0600 (Befund 3 der Sicherheitsprüfung).
        assert rechte(sicherung) == 0o700 and rechte(kopie) == 0o600, (oct(rechte(sicherung)), oct(rechte(kopie)))
        assert rechte(os.path.join(sicherung, "LIESMICH.txt")) == 0o600 and rechte(os.path.join(sicherung, "media")) == 0o700
        assert "Ältere Sicherungen" not in aus

        # Zweiter Lauf auf dem leeren Modul: geht, eigene Sicherung.
        with umwelt(app, **DEV):
            aus, code = zuruecksetzen_aufrufen(app, "--ja-alles-loeschen")
        assert code == 0 and "Geleert:" in aus, (code, aus)
        assert len(zuruecksetzen_sicherungen(app)) == 2 and zuruecksetzen_stand(app)["aussen"] == vorher["aussen"]
        # Der Bericht nennt die ältere Sicherung zum Löschen, der Probelauf beide.
        alt = aus.split("Ältere Sicherungen", 1)[1]
        assert ordner in alt and zuruecksetzen_sicherungen(app)[1] not in alt, aus
        with umwelt(app, **DEV):
            aus, code = zuruecksetzen_aufrufen(app, "--trocken")
        assert code == 0 and all(n in aus.split("Ältere Sicherungen", 1)[1] for n in zuruecksetzen_sicherungen(app)), aus
        # Die App startet danach, das Modul ist leer und benutzbar, und nach einem neuen Katalog läuft der
        # Beispielbestand wieder – die DEMO-Konten sind geblieben und werden übernommen.
        app2 = make_app(tmp)
        c = app2.test_client()
        ok(c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}))
        assert ok(c.get("/api/material/start"))
        katalog_grund(c)
        aus, code = beispiel_laufen("--beispielbestand", "--artikel", "8")
        assert code == 0 and "festgeschrieben mit Protokoll" in aus, (code, aus)
        assert re.search(r"demo-wart-a@example\.invalid .*schon da – Passwort unverändert", aus), aus
        with app2.app_context():
            from app import db
            assert db.query("SELECT COUNT(*) AS n FROM mat_inspection WHERE pdf_path IS NOT NULL", one=True)["n"] > 0
            pfade = {r["pdf_path"] for r in db.query("SELECT pdf_path FROM mat_inspection WHERE pdf_path IS NOT NULL")}
        assert all(os.path.isfile(os.path.join(tmp, p)) for p in pfade), pfade
    print("Zurücksetzen bestanden.")


# Herkunft: test_material_dev_zuruecksetzen::test_scheitern
def test_zuruecksetzen_scheitern():
    """Sicherung, Verschieben oder Anlegen scheitern: nichts geändert, keine Sicherung bleibt liegen."""
    from app.material.services import zuruecksetzen as z
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        ok(k["katalog"].post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")},
                             headers=H, content_type="multipart/form-data"))
        gid, _ = gliederung(k["adm"])
        neuer_artikel(k["wart"], ids["hms"], ordner_neu(k["wart"], gid, "Lager Platzhalter"), serial_no="PH-1")
        os.makedirs(os.path.join(tmp, "pdf", "2026"))
        with open(os.path.join(tmp, "pdf", "2026", "P-platzhalter.pdf"), "wb") as fh:
            fh.write(PDF)
        vorher = zuruecksetzen_stand(app)
        pdf = os.path.join(tmp, "pdf")
        echt_rename, echt_fsync, echt_anlegen = os.rename, os.fsync, z._anlegen

        def fsync_kaputt(_fd):
            raise OSError(errno.EIO, "Platzhalter: Schreibfehler")

        def rename_kaputt(quelle, ziel):
            if quelle == pdf:
                raise OSError(errno.EXDEV, "Platzhalter: anderes Dateisystem")
            return echt_rename(quelle, ziel)

        def anlegen_kaputt(conn, vorlage):
            echt_anlegen(conn, vorlage)
            raise sqlite3.DatabaseError("Platzhalter: Anlegen gescheitert")

        for name, ziel, ersatz, text in (
                ("fsync", os, fsync_kaputt, "Die Sicherung der Datenbank ist gescheitert"),
                ("rename", os, rename_kaputt, "nichts geändert: Datenbank unverändert, Medien zurück"),
                ("_anlegen", z, anlegen_kaputt, "Anlegen gescheitert")):
            alt = getattr(ziel, name)
            setattr(ziel, name, ersatz)
            try:
                with umwelt(app, **DEV):
                    aus, code = zuruecksetzen_aufrufen(app, "--ja-alles-loeschen")
            finally:
                setattr(ziel, name, alt)
            assert code == 1 and text in aus and "FEHLER" in aus, (name, code, aus)
            assert zuruecksetzen_stand(app) == vorher, name
            assert not zuruecksetzen_sicherungen(app), (name, zuruecksetzen_sicherungen(app))
        assert (os.rename, os.fsync, z._anlegen) == (echt_rename, echt_fsync, echt_anlegen)
    print("Scheitern bestanden.")


# Herkunft: test_material_dev_zuruecksetzen::test_abbruch_per_signal
def test_zuruecksetzen_abbruch_per_signal():
    """Befund 2: SIGTERM und SIGHUP mitten im Lauf (Medien schon verschoben) führen in den Rückweg – Exit 1, Datenbank und
    Medien wie vorher, keine Sicherung bleibt liegen, die Signal-Handler sind danach die alten. SIGKILL lässt sich nicht
    abfangen: Die Datenbank bleibt unverändert (SQLite verwirft den offenen Umbau), die Medien liegen in der Sicherung,
    und deren LIESMICH.txt (vor dem ersten Verschieben geschrieben) bringt sie mit ihren mv-Zeilen zurück."""
    import signal
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        ok(k["katalog"].post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")},
                             headers=H, content_type="multipart/form-data"))
        gid, _ = gliederung(k["adm"])
        neuer_artikel(k["wart"], ids["hms"], ordner_neu(k["wart"], gid, "Lager Platzhalter"), serial_no="PH-1")
        os.makedirs(os.path.join(tmp, "pdf", "2026"))
        with open(os.path.join(tmp, "pdf", "2026", "P-platzhalter.pdf"), "wb") as fh:
            fh.write(PDF)
        make_app(tmp)                    # die Startschritte legen die Datei ohne Zeile nach pdf/verwaist – wie im Kind
        vorher = zuruecksetzen_stand(app)
        for signum in (signal.SIGTERM, signal.SIGHUP):
            code, aus = zuruecksetzen_kind_abbrechen(tmp, signum)
            name = signal.Signals(signum).name
            assert code == 1 and f"Signal {name}" in aus and "nichts geändert" in aus, (name, code, aus)
            jetzt = zuruecksetzen_stand(app)
            assert jetzt == vorher and not zuruecksetzen_sicherungen(app), (name, zuruecksetzen_sicherungen(app), {
                (t, x): (vorher[t].get(x), jetzt[t].get(x))
                for t in vorher for x in set(vorher[t]) | set(jetzt[t]) if vorher[t].get(x) != jetzt[t].get(x)})
        # Die Handler sind nach einem Lauf wieder die alten (hier im Testprozess, ohne Signal).
        alt = (signal.getsignal(signal.SIGTERM), signal.getsignal(signal.SIGHUP))
        from app.material.services import zuruecksetzen as z
        with z._signale_abfangen():
            assert signal.getsignal(signal.SIGTERM) not in alt
        assert (signal.getsignal(signal.SIGTERM), signal.getsignal(signal.SIGHUP)) == alt
        # SIGKILL: halber Zustand, aber mit Anleitung.
        code, _ = zuruecksetzen_kind_abbrechen(tmp, signal.SIGKILL)
        assert code == -signal.SIGKILL, code
        (ordner,) = zuruecksetzen_sicherungen(app)
        sicherung = os.path.join(tmp, ordner)
        nachher = zuruecksetzen_stand(app)
        assert nachher["modul"] == vorher["modul"] and nachher["aussen"] == vorher["aussen"]
        assert all(not os.path.exists(os.path.join(tmp, rel)) for rel in MEDIEN)
        with open(os.path.join(sicherung, "LIESMICH.txt"), encoding="utf-8") as fh:
            liesmich = fh.read()
        assert "LAUF UNVOLLSTÄNDIG" in liesmich and "BITTE LÖSCHEN" in liesmich, liesmich
        zeilen = [z_.split()[:3] for z_ in liesmich.splitlines() if z_.strip().startswith("mv ")]
        assert len(zeilen) == 2 and "cp data/" not in liesmich, liesmich
        for _, quelle, ziel in zeilen:                   # der Rückweg aus LIESMICH.txt, data/ = tmp
            os.rename(os.path.join(tmp, quelle[len("data/"):]), os.path.join(tmp, ziel[len("data/"):]))
        for rest in ("stroemis.db", "LIESMICH.txt"):
            os.remove(os.path.join(sicherung, rest))
        os.rmdir(os.path.join(sicherung, "media"))
        os.rmdir(sicherung)
        assert zuruecksetzen_stand(app) == vorher
    print("Abbruch per Signal bestanden.")


# Herkunft: test_material_dev_zuruecksetzen::test_katalogimport
def test_zuruecksetzen_katalogimport():
    """Läuft ein Katalogimport (Sperre gehalten oder frisches Lebenszeichen), bricht der Befehl ab und ändert nichts;
    --trocken warnt. Danach leert er DATA_DIR/katalog-import bis auf die Sperrdatei."""
    import json
    import shutil

    from mat_welt import katalog_hoch as hoch, katalog_zip

    from mat_welt import import_abwarten
    from app.material.services import importauftrag
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        probe = import_abwarten(k["katalog"], hoch(k["katalog"], katalog_zip(1, mit_dateien=False)))
        assert probe["uebernehmbar"], probe
        ordner = os.path.join(tmp, "katalog-import")
        vorher = zuruecksetzen_stand(app)
        with app.app_context():
            sperre = importauftrag._sperre_nehmen()
        try:
            with umwelt(app, **DEV):
                aus, code = zuruecksetzen_aufrufen(app, "--trocken")
                assert code == 0 and "ACHTUNG Gerade läuft ein Katalogimport" in aus and "katalog-import" in aus, aus
                aus, code = zuruecksetzen_aufrufen(app, "--ja-alles-loeschen")
            assert code == 1 and "Gerade läuft ein Katalogimport" in aus and "nichts geändert" in aus, (code, aus)
        finally:
            sperre.close()
        # Ohne Sperre, aber mit frischem Lebenszeichen (Prozess eben erst weg): ebenso.
        frisch = "c" * 32
        with app.app_context():
            jetzt = importauftrag.db.now()
        with open(os.path.join(ordner, frisch + ".json"), "w", encoding="utf-8") as fh:
            json.dump({"id": frisch, "zustand": "laeuft", "trocken": True, "quelle": "k.zip", "gestartet": jetzt,
                       "lebenszeichen": jetzt}, fh)
        with umwelt(app, **DEV):
            aus, code = zuruecksetzen_aufrufen(app, "--ja-alles-loeschen")
        assert code == 1 and "Gerade läuft ein Katalogimport" in aus, (code, aus)
        os.remove(os.path.join(ordner, frisch + ".json"))
        assert zuruecksetzen_stand(app) == vorher and not zuruecksetzen_sicherungen(app)
        # Kein Import: Zurücksetzen geht und leert die Aufträge.
        with umwelt(app, **DEV):
            aus, code = zuruecksetzen_aufrufen(app, "--ja-alles-loeschen")
        assert code == 0 and "Dateien geleert (Aufträge des Katalogimports)" in aus, (code, aus)
        assert os.listdir(ordner) == ["sperre"], os.listdir(ordner)
        assert k["katalog"].get(f"/api/material/katalog/import/{probe['id']}").status_code == 404
        for name in zuruecksetzen_sicherungen(app):
            shutil.rmtree(os.path.join(tmp, name))
    print("Katalogimport bestanden.")


# --- 2. Nur den Bestand leeren (flask material dev-bestand-leeren) -----------------------------------------------------

# Herkunft: test_material_bestand_leeren::test_einordnung
def test_leeren_einordnung():
    """Jede Tabelle des frischen Schemas und jede Entität des Journals (beschriftung.ENTITAET) ist eingeordnet – ein
    neuer Schemaschritt muss hier entscheiden, ob seine Tabelle zum Bestand gehört."""
    from app.material.services import bestand_leeren as bl
    from app.material.services.beschriftung import ENTITAET
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        conn = sqlite3.connect(app.config["DB_PATH"])
        try:
            assert bl.einordnen(conn) == [], bl.einordnen(conn)
            alle = {r[1] for r in conn.execute("PRAGMA main.table_list") if r[1].startswith("mat_") and r[2] != "shadow"}
        finally:
            conn.close()
        bekannt = set(bl.BESTAND) | set(bl.VOLLTEXT_BESTAND) | set(bl.BLEIBT) | set(bl.TEILWEISE)
        assert alle == bekannt, (alle - bekannt, bekannt - alle)
        assert len(set(bl.BESTAND) | set(bl.BLEIBT)) == len(bl.BESTAND) + len(bl.BLEIBT)
        assert set(ENTITAET) == set(bl.JOURNAL_BESTAND) | set(bl.JOURNAL_BLEIBT), set(ENTITAET)
    for mail in ("demo-wart-a@example.invalid", "demo-mv@example.invalid", "demo-einsatzkraft-01@example.invalid",
                 "demo-einsatzkraft-42@example.invalid", "demo-pruefer-2@example.invalid"):
        assert bl.DEMO_KONTEN.fullmatch(mail), mail
    for mail in ("demo-wart-c@example.invalid", "demo-mv@example.org", "x-demo-mv@example.invalid", "demo@example.invalid",
                 "demo-einsatzkraft-1@example.invalid", "demo-mv@example.invalid.de"):
        assert not bl.DEMO_KONTEN.fullmatch(mail), mail
    print("Einordnung bestanden.")


# Herkunft: test_material_bestand_leeren::test_sperren
def test_leeren_sperren():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        from mat_welt import gliederung
        gid, _ = gliederung(k["adm"])
        neuer_artikel(k["wart"], ids["hms"], ordner_neu(k["wart"], gid, "Lager Platzhalter"), serial_no="PH-1")
        vorher = leeren_stand(app)
        faelle = [
            ({"STROEMIS_NAME": None, "BASE_URL": DEV["BASE_URL"]}, "STROEMIS_NAME ist „nicht gesetzt“"),
            ({"STROEMIS_NAME": "stroemis", "BASE_URL": DEV["BASE_URL"]}, "STROEMIS_NAME ist „stroemis“"),
            ({"STROEMIS_NAME": "stroemis-dev", "BASE_URL": "https://strömis.de"}, "BASE_URL in der Umgebung ist"),
            ({"STROEMIS_NAME": "stroemis-dev", "BASE_URL": "https://www.xn--strmis-yxa.de/"}, "frei ist nur"),
        ]
        for werte, text in faelle:
            for schalter in ((SCHALTER,), ("--trocken",), ("--trocken", SCHALTER), ()):
                with umwelt(app, **werte):
                    aus, code = leeren_aufrufen(app, *schalter)
                assert code == 2 and text in aus and "nichts geändert" in aus, (werte, schalter, code, aus)
        with umwelt(app, **DEV):
            aus, code = leeren_aufrufen(app)
        assert code == 2 and f"Ohne {SCHALTER}" in aus and "--trocken" in aus, (code, aus)
        # Der Schalter von dev-zuruecksetzen gilt hier nicht.
        r = app.test_cli_runner().invoke(args=["material", BEFEHL, "--ja-alles-loeschen"])
        assert r.exit_code == 2 and "No such option" in r.output, r.output
        for schalter in (("--trocken",), ("--trocken", SCHALTER)):
            with umwelt(app, **DEV):
                aus, code = leeren_aufrufen(app, *schalter)
            assert code == 0 and aus.startswith("Probelauf – nichts geändert."), (code, aus)
            assert "mat_item " in aus and "Sicherung nach:" in aus and "sicherung-bestand-" in aus, aus
            assert "Bleibt: Katalog" in aus and "Zähler" in aus, aus
        # BASE_URL der Anwendung zeigt auf die Produktion.
        with app.app_context():
            from app import db
            db.execute("INSERT INTO einstellungen (schluessel, wert, geaendert_am) VALUES ('BASE_URL', "
                       "'https://strömis.de', ?)", (db.now(),))
        with umwelt(app, **DEV):
            aus, code = leeren_aufrufen(app, SCHALTER)
        assert code == 2 and "BASE_URL der Anwendung" in aus, (code, aus)
        with app.app_context():
            from app import db, einstellungen
            db.execute("DELETE FROM einstellungen WHERE schluessel = 'BASE_URL'")
            einstellungen.anwenden()
        assert leeren_stand(app) == vorher and not leeren_sicherungen(app)
        # Eine Tabelle des Moduls, die niemand eingeordnet hat: Probelauf und Lauf brechen ab (1), nichts geändert.
        with app.app_context():
            from app import db
            db.execute("CREATE TABLE mat_platzhalter_neu (id INTEGER PRIMARY KEY)")
        vorher = leeren_stand(app)
        for schalter in (("--trocken",), (SCHALTER,)):
            with umwelt(app, **DEV):
                aus, code = leeren_aufrufen(app, *schalter)
            assert code == 1 and "mat_platzhalter_neu" in aus and "nichts geändert" in aus, (schalter, code, aus)
        assert leeren_stand(app) == vorher and not leeren_sicherungen(app)
    print("Sperren bestanden.")


# Herkunft: test_material_bestand_leeren::test_leeren
def test_leeren():
    from app.material.services import bestand_leeren as bl
    with tempfile.TemporaryDirectory() as tmp:
        app, k = leeren_bestand_voll(tmp)
        db_pfad = app.config["DB_PATH"]
        vorher = leeren_stand(app)
        v = vorher["db"]
        for t in ("mat_item", "mat_inspection", "mat_inspection_result", "mat_inspection_attachment", "mat_round",
                  "mat_import", "mat_import_row", "mat_folder_grant", "mat_lebenslauf", "mat_defect_report",
                  "mat_item_change", "mat_round_setprotokoll", "mat_global_search"):
            assert v[t], t
        for t in ("mat_formular", "mat_form", "mat_formular_zuweisung", "mat_recall", "mat_product_request",
                  "mat_product_document"):
            assert v[t], t
        sp = v["#spalten"]
        demo = {z[sp["users"].index("email")]: z[0] for z in v["users"]
                if re.fullmatch(r"demo-.*@example\.invalid", z[sp["users"].index("email")])}
        assert "demo-mv@example.invalid" in demo and "demo-einsatzkraft-01@example.invalid" in demo, demo
        # Die Medien: Fotos des Bestands (Ordner, Befund, Mangel), Anhang, Protokolle; dazu die des Katalogs.
        conn = sqlite3.connect(db_pfad)
        bestand_keys = {os.path.splitext(n)[0] for n, in conn.execute(
            "SELECT photo FROM mat_folder WHERE photo <> '' UNION SELECT photo FROM mat_inspection_result "
            "WHERE photo <> ''")}
        bestand_keys |= {os.path.splitext(n)[0] for (j,) in conn.execute("SELECT photos_json FROM mat_defect_report")
                         for n in __import__("json").loads(j)}
        katalog_keys = {os.path.splitext(n)[0] for n, in conn.execute("SELECT image FROM mat_product WHERE image <> ''")}
        katalog_keys |= {os.path.splitext(n)[0] for (j,) in conn.execute("SELECT photos_json FROM mat_product_request")
                         for n in __import__("json").loads(j)}
        conn.close()
        assert len(bestand_keys) >= 3 and katalog_keys and not bestand_keys & katalog_keys

        def wandert(rel):
            teile = rel.split(os.sep)
            if teile[0] == "pdf":
                return teile[1] != "lebenslauf"
            if teile[:2] != ["media", "material"]:
                return False
            return teile[2] == "anhang" or (teile[2] in bl.FOTO_ARTEN and os.path.splitext(teile[3])[0] in bestand_keys)
        bewegt = {p: s for p, s in vorher["dateien"].items() if wandert(p)}
        assert any(p.startswith("pdf" + os.sep + "20") for p in bewegt) and any("anhang" in p for p in bewegt)
        assert any(p.startswith(os.path.join("pdf", "lebenslauf")) for p in vorher["dateien"]), "Zählerdatei fehlt"

        with umwelt(app, **DEV):
            aus, code = leeren_aufrufen(app, "--trocken")
        assert code == 0 and "demo-wart-a@example.invalid (DEMO-Materialwart Flussland)" in aus, aus
        assert "andere@example.invalid (andere) – nicht aus dem Beispielbestand" in aus, aus
        assert leeren_stand(app) == vorher
        with umwelt(app, **DEV):
            aus, code = leeren_aufrufen(app, SCHALTER)
        assert code == 0, (code, aus)
        assert aus.startswith("Bestand der Materialablage geleert. Sicherung:") and "docker compose restart" in aus, aus
        assert "DEMO-Konten des Beispielbestands gelöscht" in aus and "demo-mv@example.invalid" in aus, aus
        assert f"{len(bewegt)} Dateien" in aus or "Dateien" in aus, aus
        (ordner,) = leeren_sicherungen(app)
        assert ordner.startswith("sicherung-bestand-")
        sicherung = os.path.join(tmp, ordner)
        nachher = leeren_stand(app)
        n = nachher["db"]
        # Bestand leer, Volltext leer.
        assert {t: len(n[t]) for t in bl.BESTAND if n[t]} == {} and n["#volltext"] == 0
        # Schema samt Triggern Zeichen für Zeichen wie vorher, Zähler (sqlite_sequence) unverändert.
        assert n["#schema"] == v["#schema"] and n["#sequenz"] == v["#sequenz"]
        # Katalog und Formulare unverändert; Produktmeldungen nur ohne Ordner.
        for t in bl.BLEIBT:
            if t in n and t != "mat_product_request":
                assert n[t] == v[t], t
        weg = ("folder_id",)
        assert _ohne(n["mat_product_request"], sp["mat_product_request"], weg) == _ohne(
            v["mat_product_request"], sp["mat_product_request"], weg)
        assert all(z[sp["mat_product_request"].index("folder_id")] is None for z in n["mat_product_request"])
        # Journal: nur Katalog und Konten – ohne die Einträge an gelöschten DEMO-Konten.
        a = sp["mat_audit"]
        erwartet = [z for z in v["mat_audit"] if z[a.index("entity")] not in bl.JOURNAL_BESTAND
                    and not (z[a.index("entity")] == "user" and z[a.index("entity_id")] in demo.values())]
        assert n["mat_audit"] == erwartet and erwartet
        # mat_meta: ohne Merker des Beispielbestands, Zähler bleiben, „Zuletzt besucht“ ohne Artikel.
        meta_v, meta_n = dict(v["mat_meta"]), dict(n["mat_meta"])
        assert "beispielbestand_gross" in meta_v and "beispielbestand_gross" not in meta_n
        assert meta_n["inventar_zaehler"] == meta_v["inventar_zaehler"] and int(meta_n["inventar_zaehler"]) > 0
        assert [s for s in meta_v if s.startswith("lebenslauf_zaehler_")] and all(
            meta_n[s] == meta_v[s] for s in meta_v if s.startswith("lebenslauf_zaehler_"))
        ziele = [s for s in meta_n if s.startswith("start:ziele:")]
        assert ziele and all('"material"' not in meta_n[s] for s in ziele) and any('"karte"' in meta_n[s] for s in ziele)
        assert {s: w for s, w in meta_n.items() if not s.startswith("start:ziele:")} == {
            s: w for s, w in meta_v.items() if s not in bl.MERKER and not s.startswith("start:ziele:")
            and not any(s.endswith(f":{u}") for u in demo.values())}
        # Konten: nur die DEMO-Konten des Skripts weg; alle übrigen Zeilen außerhalb des Moduls unverändert.
        e = sp["users"].index("email")
        assert [z for z in n["users"]] == [z for z in v["users"] if z[e] not in demo]
        assert any(z[e] == "andere@example.invalid" for z in n["users"])
        for t in v:
            if not t.startswith(("mat_", "#")) and t != "users":
                assert n[t] == v[t], t
        # Dateien: was wandert, liegt Datei für Datei in der Sicherung; alles andere (Katalog, Wiki, Spots,
        # Zählerdateien) unverändert am Platz.
        assert {p: s for p, s in nachher["dateien"].items() if not p.startswith(ordner)} == {
            p: s for p, s in vorher["dateien"].items() if p not in bewegt}
        assert dateien(sicherung, ohne=("stroemis.db", "LIESMICH.txt")) == bewegt
        kopie = os.path.join(sicherung, "stroemis.db")
        assert datenbank(kopie) == v
        c = sqlite3.connect(kopie)
        assert c.execute("PRAGMA foreign_key_check").fetchall() == [] and c.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        c.close()
        assert rechte(sicherung) == 0o700 and rechte(kopie) == 0o600 and rechte(os.path.join(sicherung, "LIESMICH.txt")) \
            == 0o600
        with open(os.path.join(sicherung, "LIESMICH.txt"), encoding="utf-8") as fh:
            liesmich = fh.read()
        assert f"cp data/{ordner}/stroemis.db data/stroemis.db" in liesmich and "cp -a" in liesmich, liesmich
        assert "LAUF UNVOLLSTÄNDIG" not in liesmich and "BITTE LÖSCHEN" in liesmich and f"rm -rf data/{ordner}" in aus
        # Integrität und Fremdschlüssel; die Unveränderlichkeit greift wieder.
        conn = sqlite3.connect(db_pfad)
        try:
            assert conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
            for sql in ("DELETE FROM mat_audit", "UPDATE mat_audit SET action = 'x'"):
                try:
                    conn.execute(sql)
                    raise AssertionError(sql)
                except sqlite3.IntegrityError as exc:
                    assert "unveränderlich" in str(exc), exc
        finally:
            conn.close()

        # Neustart, Modul benutzbar; der Beispielbestand lässt sich erneut anlegen – neue Inventarnummern.
        app2 = make_app(tmp)
        c = app2.test_client()
        ok(c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}))
        assert ok(c.get("/api/material/start"))
        assert c.get(f"/api/material/meldungen/{v['mat_product_request'][0][0]}").status_code == 200
        aus2, code = beispiel_laufen("--beispielbestand", "--artikel", "8")
        assert code == 0 and "festgeschrieben mit Protokoll" in aus2, (code, aus2)
        neu = datenbank(db_pfad)
        assert len(neu["mat_formular"]) == len(v["mat_formular"]) and neu["mat_form"] == v["mat_form"]
        alt_nr = {z[sp["mat_item"].index("inventory_no")] for z in v["mat_item"]}
        neu_nr = {z[sp["mat_item"].index("inventory_no")] for z in neu["mat_item"]}
        assert neu_nr and not neu_nr & alt_nr and min(neu_nr) > max(alt_nr), (min(neu_nr), max(alt_nr))
        pfade = [z[sp["mat_inspection"].index("pdf_path")] for z in neu["mat_inspection"]]
        assert all(os.path.isfile(os.path.join(tmp, p)) for p in pfade if p)
        # Ein zweiter Lauf geht ebenso und nennt die ältere Sicherung.
        with umwelt(app, **DEV):
            aus, code = leeren_aufrufen(app, SCHALTER)
        assert code == 0 and ordner in aus.split("Ältere Sicherungen", 1)[1], (code, aus)
        assert {t for t in bl.BESTAND if datenbank(db_pfad)[t]} == set()
    print("Leeren bestanden.")


# Herkunft: test_material_bestand_leeren::test_scheitern
def test_leeren_scheitern():
    """Sicherung, Verschieben oder Löschen scheitern: nichts geändert, keine Sicherung bleibt liegen."""
    from app.material.services import bestand_leeren as bl
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        from mat_welt import gliederung
        gid, _ = gliederung(k["adm"])
        lager = ordner_neu(k["wart"], gid, "Lager Platzhalter")
        ok(k["wart"].post(f"/api/material/ordner/{lager}/foto", data={"file": (jpeg(), "lager.jpg")}, headers=H,
                          content_type="multipart/form-data"))
        neuer_artikel(k["wart"], ids["hms"], lager, serial_no="PH-1")
        os.makedirs(os.path.join(tmp, "pdf", "2026"))
        with open(os.path.join(tmp, "pdf", "2026", "P-platzhalter.pdf"), "wb") as fh:
            fh.write(PDF)
        vorher = leeren_stand(app)
        echt_rename, echt_fsync, echt_loeschen = os.rename, os.fsync, bl._loeschen
        pdf = os.path.join(tmp, "pdf", "2026")

        def fsync_kaputt(_fd):
            raise OSError(errno.EIO, "Platzhalter: Schreibfehler")

        def rename_kaputt(quelle, ziel):
            if quelle == pdf:
                raise OSError(errno.EXDEV, "Platzhalter: anderes Dateisystem")
            return echt_rename(quelle, ziel)

        def loeschen_kaputt(conn, b):
            echt_loeschen(conn, b)
            raise sqlite3.DatabaseError("Platzhalter: Löschen gescheitert")

        def trigger_fehlt(conn, b):
            echt_loeschen(conn, b)
            conn.execute("DROP TRIGGER mat_inspection_unloeschbar")

        for name, ziel, ersatz, text in (
                ("fsync", os, fsync_kaputt, "Die Sicherung der Datenbank ist gescheitert"),
                ("rename", os, rename_kaputt, "nichts geändert: Datenbank unverändert, Medien zurück"),
                ("_loeschen", bl, loeschen_kaputt, "Löschen gescheitert"),
                ("_loeschen", bl, trigger_fehlt, "Schema oder Trigger nach dem Leeren anders")):
            alt = getattr(ziel, name)
            setattr(ziel, name, ersatz)
            try:
                with umwelt(app, **DEV):
                    aus, code = leeren_aufrufen(app, SCHALTER)
            finally:
                setattr(ziel, name, alt)
            assert code == 1 and text in aus and "FEHLER" in aus, (name, code, aus)
            assert leeren_stand(app) == vorher, name
            assert not leeren_sicherungen(app), (name, leeren_sicherungen(app))
        assert (os.rename, os.fsync, bl._loeschen) == (echt_rename, echt_fsync, echt_loeschen)
    print("Scheitern bestanden.")


# Herkunft: test_material_bestand_leeren::test_katalogimport
def test_leeren_katalogimport():
    """Läuft ein Katalogimport, bricht der Befehl ab und ändert nichts; --trocken warnt. Die Aufträge des Katalogimports
    bleiben danach (der Katalog bleibt ja)."""
    from mat_welt import katalog_hoch as hoch, katalog_zip

    from mat_welt import import_abwarten
    from app.material.services import importauftrag
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        probe = import_abwarten(k["katalog"], hoch(k["katalog"], katalog_zip(1, mit_dateien=False)))
        assert probe["uebernehmbar"], probe
        vorher = leeren_stand(app)
        with app.app_context():
            sperre = importauftrag._sperre_nehmen()
        try:
            with umwelt(app, **DEV):
                aus, code = leeren_aufrufen(app, "--trocken")
                assert code == 0 and "ACHTUNG Gerade läuft ein Katalogimport" in aus, aus
                aus, code = leeren_aufrufen(app, SCHALTER)
            assert code == 1 and "Gerade läuft ein Katalogimport" in aus and "nichts geändert" in aus, (code, aus)
        finally:
            sperre.close()
        assert leeren_stand(app) == vorher and not leeren_sicherungen(app)
        with umwelt(app, **DEV):
            aus, code = leeren_aufrufen(app, SCHALTER)
        assert code == 0, (code, aus)
        assert k["katalog"].get(f"/api/material/katalog/import/{probe['id']}").status_code == 200
    print("Katalogimport bestanden.")


# Herkunft: test_material_bestand_leeren::test_abbruch_per_signal
def test_leeren_abbruch_per_signal():
    """SIGTERM mitten im Lauf (Medien schon verschoben, in _loeschen angehalten): Rückweg – Exit 1, alles wie vorher."""
    import select
    import signal
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        from mat_welt import gliederung
        gid, _ = gliederung(k["adm"])
        lager = ordner_neu(k["wart"], gid, "Lager Platzhalter")
        ok(k["wart"].post(f"/api/material/ordner/{lager}/foto", data={"file": (jpeg(), "lager.jpg")}, headers=H,
                          content_type="multipart/form-data"))
        neuer_artikel(k["wart"], ids["hms"], lager, serial_no="PH-1")
        make_app(tmp)
        vorher = leeren_stand(app)
        kind = (KIND.replace("zuruecksetzen as z", "bestand_leeren as z").replace("z._leeren", "z._loeschen")
                .replace("def halt(conn):", "def halt(conn, b):").replace("echt(conn)", "echt(conn, b)")
                .replace("dev-zuruecksetzen", BEFEHL).replace("--ja-alles-loeschen", SCHALTER))
        assert "bestand_leeren" in kind and BEFEHL in kind and "echt(conn, b)" in kind
        # -S lässt site weg: Ohne PYTHONPATH fände das Kind in einer venv (.venv) weder Flask noch Pillow.
        env = dict(os.environ, DATA_DIR=tmp, PYTHONPATH=os.pathsep.join(sys.path), **DEV)
        p = subprocess.Popen([sys.executable, "-S", "-c", kind], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             env=env, cwd=REPO)
        try:
            bereit, _, _ = select.select([p.stdout], [], [], 120)
            assert bereit and p.stdout.readline().strip() == b"BEREIT", "Kind meldet sich nicht"
            p.send_signal(signal.SIGTERM)
            aus, _ = p.communicate(timeout=60)
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(timeout=30)
        aus = aus.decode("utf-8", "replace")
        assert p.returncode == 1 and "Signal SIGTERM" in aus and "nichts geändert" in aus, (p.returncode, aus)
        assert leeren_stand(app) == vorher and not leeren_sicherungen(app)
    print("Abbruch per Signal bestanden.")


# --- 3. Aufräumen: Schritt 37 und Reste entfernter Funktionen ----------------------------------------------------------

ENTFERNT = (("mat_form", "wiki_page_id"), ("mat_product", "wiki_page_id"), ("mat_folder", "owner_user_id"),
            ("mat_item", "parent_item_id"), ("mat_item", "lock_cause"), ("mat_item", "set_lock_origin"),
            ("mat_item", "set_pruefen"), ("mat_product_request", "is_set"), ("mat_product_request", "set_teile"),
            ("mat_checklist_item", "is_critical"), ("users", "mat_katalog"))

OBJEKTE_WEG = {("index", "idx_mat_form_wiki"), ("trigger", "mat_item_kein_teil"), ("trigger", "mat_item_kein_teil_aendern")}


# Herkunft: test_material_aufraeumen::test_frisch
def test_schritt_37_frisch():
    """Frisch → Ende: die Spalten und drei Objekte fehlen, alles andere gleicht dem Stand 36."""
    from app.material import models
    assert models.SCHEMA_VERSION >= 37 and models.SPALTEN_WEG_37 == ENTFERNT
    with tempfile.TemporaryDirectory() as t36, tempfile.TemporaryDirectory() as t37:
        bis_schritt(36)(make_app, t36)
        bis_schritt(37)(make_app, t37)                     # seit Schritt 38 ist 37 nicht mehr das Ende
        s36, s37 = _schema(os.path.join(t36, "stroemis.db")), _schema(os.path.join(t37, "stroemis.db"))
        conn36, conn37 = sqlite3.connect(os.path.join(t36, "stroemis.db")), sqlite3.connect(os.path.join(t37, "stroemis.db"))
        try:
            # Stand 36 (frisch) hat mat_katalog nicht mehr (db.MIGRATIONS) – alle übrigen Spalten schon.
            for tabelle, spalte in ENTFERNT:
                assert spalte not in _spalten(conn37, tabelle), (tabelle, spalte)
                assert (spalte in _spalten(conn36, tabelle)) is (tabelle != "users"), (tabelle, spalte)
            assert set(s36) - set(s37) == OBJEKTE_WEG and not set(s37) - set(s36), (set(s36) ^ set(s37))
            geaendert = {k_ for k_ in s37 if s36[k_] != s37[k_]}
            assert geaendert == {("table", t) for t, _ in ENTFERNT if t != "users"}, geaendert
            for _, tabelle in geaendert:
                assert [s for s in _spalten(conn36, tabelle) if (tabelle, s) not in ENTFERNT] == _spalten(conn37, tabelle)
            # Was als Nachweis bzw. mit Schutz-Triggern bleibt.
            assert "is_set" in _spalten(conn37, "mat_product")
            assert {"einzeln", "component_product_id", "austausch"} <= set(_spalten(conn37, "mat_product_component"))
            assert "set_lauf_id" in _spalten(conn37, "mat_inspection")
            assert "is_critical" in _spalten(conn37, "mat_inspection_result")
            for objekt in (("table", "mat_set_lauf"), ("table", "mat_set_protokoll_zeile"),
                           ("index", "idx_mat_inspection_set_lauf"), ("trigger", "mat_result_aendern"),
                           ("trigger", "mat_teilnummer_position"), ("trigger", "mat_product_kein_set"),
                           ("trigger", "mat_inspection_festgeschrieben")):
                assert objekt in s37, objekt
            assert "is_critical" in s37[("trigger", "mat_result_aendern")]
            assert conn37.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert conn37.execute("PRAGMA foreign_key_check").fetchall() == []
        finally:
            conn36.close()
            conn37.close()
    print("Frisch bestanden.")


# Herkunft: test_material_aufraeumen::test_altbestand_36_37
def test_altbestand_36_37():
    """36 → 37 mit Werten in allen elf Spalten: nur die Spalten gehen, alles andere bleibt; Startprotokoll, zweiter Lauf,
    zweiter Start, Schutz."""
    from app.material import models
    with ohne_mails(), tempfile.TemporaryDirectory() as tmp:
        t = bis_schritt(36)(_altbestand, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "36"
        bleibt = {tb: [s for s in _spalten(conn, tb) if (tb, s) not in ENTFERNT] for tb in _tabellen(conn)}
        vorher = _bestand(conn, bleibt)
        seq = conn.execute("SELECT name, seq FROM sqlite_sequence ORDER BY name").fetchall()
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        schema36 = _schema(pfad)
        # Es gibt etwas zu verlieren – in jeder Spalte mindestens eine Zeile.
        werte = {(tb, s): conn.execute(f"SELECT COUNT(*) FROM {tb} WHERE {s} IS NOT NULL AND {s} NOT IN (0, '')"
                                       ).fetchone()[0] for tb, s in ENTFERNT}
        assert all(werte.values()), werte
        assert werte[("mat_checklist_item", "is_critical")] == t.punkte
        conn.close()
        pdf_pfad = protokoll_zeile(t.app, t.pid)["pdf_path"]
        with open(os.path.join(tmp, pdf_pfad), "rb") as fh:
            original = fh.read()

        with startprotokoll() as protokoll:
            app = bis_schritt(37)(make_app, tmp)               # seit Schritt 38 ist 37 nicht mehr das Ende
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == "37"
        for (tb, s), n in werte.items():
            assert f"Schritt 37 (Materialablage): Spalte {tb}.{s} entfernt – {n} Zeile(n) trugen einen Wert." in protokoll, \
                (tb, s, protokoll)
        conn = sqlite3.connect(pfad)
        try:
            for tb, s in ENTFERNT:
                assert s not in _spalten(conn, tb), (tb, s)
            nachher = _bestand(conn, bleibt)
            assert nachher == vorher, {tb: (vorher[tb], nachher[tb]) for tb in vorher if vorher[tb] != nachher[tb]}
            assert conn.execute("SELECT name, seq FROM sqlite_sequence ORDER BY name").fetchall() == seq
            assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
            if conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'volltext'").fetchone()[0] == "1":
                for fts in ("mat_product_fts", "mat_item_fts"):
                    conn.execute(f"INSERT INTO {fts}({fts}) VALUES ('integrity-check')")
            schema37 = _schema(pfad)
            # Der Wächter mat_item_kein_teil_aendern fehlte schon (Altbestand oben), die anderen beiden nimmt der Schritt.
            assert set(schema36) - set(schema37) == OBJEKTE_WEG - {("trigger", "mat_item_kein_teil_aendern")}
            assert not set(schema37) - set(schema36)
            # Zweiter Lauf: nichts ändert sich (auch Schritt 37 für sich nicht).
            assert bis_schritt(37)(models.migrieren, conn) == 37
            conn.execute("BEGIN")
            n = conn.total_changes
            models._schritt_37(conn)
            assert conn.total_changes == n
            conn.rollback()
            assert _schema(pfad) == schema37
        finally:
            conn.close()
        # Zweiter Start: legt mat_katalog nicht neu an, ändert nichts.
        with startprotokoll() as protokoll:
            app = bis_schritt(37)(make_app, tmp)
        assert not [z for z in protokoll if "Schritt 37" in z], protokoll
        conn = sqlite3.connect(pfad)
        try:
            assert "mat_katalog" not in _spalten(conn, "users")
            assert _schema(pfad) == schema37 and _bestand(conn, bleibt) == vorher
        finally:
            conn.close()
        # Protokoll: unverändert auf der Platte und auf der Prüfseite.
        with open(os.path.join(tmp, pdf_pfad), "rb") as fh:
            assert fh.read() == original
        r = app.test_client().post(f"{API}/pruefen", data={"datei": (io.BytesIO(original), "protokoll.pdf")}, headers=H,
                                   content_type="multipart/form-data")
        assert r.status_code == 200 and r.json["ergebnis"] == "unveraendert", r.json
        # Schutz greift weiter: festgeschriebene Prüfung samt Befundzeilen, Stammdaten des geprüften Artikels, Journal,
        # Mangelmeldung.
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_defect_report WHERE item_id = ?", (t.c,))[0]["n"] == 1
        conn = sqlite3.connect(pfad)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA recursive_triggers = ON")
        try:
            for befehl, args in (("UPDATE mat_inspection SET remarks = 'geändert' WHERE id = ?", (t.pid,)),
                                 ("UPDATE mat_inspection_result SET is_critical = 1 WHERE inspection_id = ?", (t.pid,)),
                                 ("DELETE FROM mat_inspection WHERE id = ?", (t.pid,)),
                                 ("UPDATE mat_item SET serial_no = 'AUF-ANDERS' WHERE id = ?", (t.a,)),
                                 ("DELETE FROM mat_audit WHERE id = (SELECT MIN(id) FROM mat_audit)", ()),
                                 ("DELETE FROM mat_defect_report WHERE item_id = ?", (t.c,)),
                                 ("UPDATE mat_audit SET action = 'x' WHERE id = (SELECT MIN(id) FROM mat_audit)", ())):
                try:
                    conn.execute(befehl, args)
                    raise AssertionError(f"nicht abgewiesen: {befehl}")
                except sqlite3.IntegrityError:
                    conn.rollback()
        finally:
            conn.close()
        # Die App arbeitet mit dem Bestand: Artikel, Produkt, Formular, Meldung, Antrag, Prüfung.
        k = t.k
        for iid in (t.a, t.b, t.c):
            r = k["wart"].get(f"{API}/artikel/{iid}")
            assert r.status_code == 200, r.get_json()
        assert k["katalog"].get(f"{API}/produkte/{t.ids['hms']}").status_code == 200
        assert k["katalog"].get(f"{API}/meldungen?status=alle").status_code == 200
        assert k["wart"].get(f"{API}/antraege").status_code == 200
        r = starten(k["pruefer"], t.b)
        assert r.status_code == 201, r.get_json()
        assert festschreiben(k["pruefer"], r.json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
    print("Altbestand 36 → 37 bestanden.")


# Herkunft: test_material_aufraeumen::test_sqlite_alt
def test_schritt_37_sqlite_alt():
    """SQLite < 3.35 kennt kein DROP COLUMN: Schritt 37 läuft durch (Version 37), die Spalten bleiben stehen."""
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        bis_schritt(36)(make_app, tmp)
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        alt = sqlite3.sqlite_version_info
        sqlite3.sqlite_version_info = (3, 34, 1)
        try:
            with startprotokoll() as protokoll:
                assert models.migrieren(conn) == models.SCHEMA_VERSION
        finally:
            sqlite3.sqlite_version_info = alt
        try:
            assert "wiki_page_id" in _spalten(conn, "mat_form") and "is_critical" in _spalten(conn, "mat_checklist_item")
            assert any("kennt kein DROP COLUMN" in z for z in protokoll), protokoll
        finally:
            conn.close()
    print("SQLite vor 3.35 bestanden.")


# Herkunft: test_material_aufraeumen::test_schnittstelle
def test_schritt_37_schnittstelle():
    with ohne_mails(), tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        gid, _ = gliederung(k["wart"])
        # Produkt-JSON je Rolle ohne wiki_page_id (Verwaltung, Material-Verwaltung, Materialwart, Prüfer, Mitglied).
        for rolle in ("adm", "katalog", "wart", "pruefer", "fuehrung"):
            r = k[rolle].get(f"{API}/produkte/{ids['hms']}")
            assert r.status_code == 200 and "wiki_page_id" not in r.json["produkt"], (rolle, r.status_code)
            r = k[rolle].get(f"{API}/produkte", query_string={"kategorie_id": ids["karabiner"]})
            assert r.status_code == 200 and "wiki_page_id" not in r.get_data(as_text=True), rolle
        # Meldung ohne set_teile – auch wenn eine Anfrage es mitschickt.
        r = k["wart"].post(f"{API}/meldungen", json={"manufacturer": "Testwerk", "model": "Platzhalter neu",
                                                     "folder_id": gid, "is_set": True, "set_teile": "x"})
        assert r.status_code == 201 and not {"set_teile", "is_set"} & set(r.json["meldung"]), r.get_json()
        for rolle in ("katalog", "wart"):
            text = k[rolle].get(f"{API}/meldungen?status=alle").get_data(as_text=True)
            assert "set_teile" not in text, rolle
        # Nutzerverwaltung: das Häkchen „Produktkatalogpfleger“ bleibt eine klare Absage.
        r = k["adm"].put(f"/api/admin/users/{k['nutzer_id']}", json={"mat_katalog": True})
        assert r.status_code == 400 and "Verwaltung" in r.json["error"], r.get_json()
        assert "mat_katalog" not in k["adm"].get("/api/admin/users").get_data(as_text=True)
        # Der alte Pfad …/abschliessen ist weg (wie ein unbekannter Weg), …/festschreiben bleibt.
        a = neuer_artikel(k["wart"], ids["hms"], gid)["id"]
        pid = starten(k["pruefer"], a).json["pruefung"]["id"]
        gleich_wie_unbekannt(k["pruefer"].post(f"{API}/pruefungen/{pid}/abschliessen", json={"ergebnis": "einsatzbereit"}),
                             k["pruefer"].post(f"{API}/pruefungen/{pid}/gibtesnicht", json={"ergebnis": "einsatzbereit"}))
        assert festschreiben(k["pruefer"], pid, ergebnis="einsatzbereit").status_code == 200
        assert not [r_.rule for r_ in app.url_map.iter_rules() if r_.rule.endswith("/abschliessen")
                    and "/pruefungen/" in r_.rule]
        # Wiki: die Liste der beobachteten Seiten ist weg, Beobachten selbst bleibt.
        seite = k["adm"].post("/api/wiki/pages", json={"title": "Platzhalter beobachtet", "content": "x"}).json["page"]
        assert k["adm"].put(f"/api/wiki/pages/{seite['id']}/watch", json={"watch": True}).json["watch"] is True
        assert k["adm"].get(f"/api/wiki/pages/{seite['slug']}").json["page"]["watch"] is True
        alt, unbekannt = k["adm"].get("/api/wiki/watches"), k["adm"].get("/api/wiki/gibtesnicht")
        assert alt.status_code == unbekannt.status_code == 404 and alt.get_data() == unbekannt.get_data()
    print("Schnittstelle bestanden.")


# Herkunft: test_material_aufraeumen.py::test_statisch – ohne die Quelltext-Vergleiche: Dass Produkt-JSON ohne
# wiki_page_id, Meldung ohne set_teile, …/abschliessen und GET /api/wiki/watches weg sind, prüft
# test_schritt_37_schnittstelle an der Schnittstelle; die Reste in material.js, der Übung und dem Prüfungen-Modul
# test_regeln_quelltext.py::test_kein_rest_von_schritt_37, die Beschriftungen in material.js
# ::test_journalfelder_in_beiden_sprachen.
def test_schritt_37_reste():
    """Die Hilfe urkunde_fehlt, die Migration der Spalte mat_katalog und die Übungsbilder im Wurzelordner sind weg; die
    Übungsdatei und die Bilder der Karte liegen, wo sie hingehören; die Journal-Beschriftungen alter Einträge bleiben."""
    from app import db
    from app.material.services import rechte
    assert not hasattr(rechte, "urkunde_fehlt")
    assert not [m for m in db.MIGRATIONS if m[1] == "mat_katalog"]
    assert not [m for m in db.OBSOLETE_COLUMNS if m[1] == "mat_katalog"]       # nicht vor Schritt 10 einer Sicherung
    uebung = os.path.join(WURZEL, "app", "static", "uebung")
    assert not [d for d in os.listdir(uebung) if d.endswith(".jpg")], os.listdir(uebung)
    assert os.path.isfile(os.path.join(uebung, "uebungsdatei.pdf"))
    for n in (1, 2, 3):
        assert os.path.isfile(os.path.join(uebung, "karte", f"uebungsbild-{n}.jpg"))
    # Die Journal-Beschriftungen alter Einträge bleiben (in material.js: test_regeln_quelltext).
    from app.material.services import beschriftung
    assert beschriftung.FELD["mat_katalog"] == "Katalogpfleger" and beschriftung.FELD["set_teile"] == "Teile des Sets"
    print("Reste von Schritt 37 bestanden.")


# Herkunft: test_material_aufraeumen::test_uebungsdateien_skript
def test_uebungsdateien_skript():
    """Ohne --ziel nur die Übungsdatei (keine Bilder im Wurzelordner); Bilder nur mit --ziel."""
    skript = os.path.join(WURZEL, "scripts", "uebungsdateien.py")
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([sys.executable, "-S", skript, "--von", "1", "--bis", "1"], capture_output=True, text=True,
                           timeout=60, env=dict(os.environ, PYTHONPATH=os.pathsep.join(sys.path)))
        assert r.returncode == 2 and "--ziel" in r.stderr, (r.returncode, r.stderr)
        r = subprocess.run([sys.executable, "-S", skript, "--ziel", tmp, "--von", "2", "--bis", "2", "--ohne-pdf"],
                           capture_output=True, text=True, timeout=60, env=dict(os.environ, PYTHONPATH=os.pathsep.join(sys.path)))
        assert r.returncode == 0, r.stderr
        assert os.listdir(tmp) == ["uebungsbild-2.jpg"], os.listdir(tmp)
    print("Übungsdateien-Skript bestanden.")


if __name__ == "__main__":
    test_zuruecksetzen_sperren()
    test_zuruecksetzen_sperre_schreibweisen()
    test_zuruecksetzen()
    test_zuruecksetzen_scheitern()
    test_zuruecksetzen_abbruch_per_signal()
    test_zuruecksetzen_katalogimport()
    test_leeren_einordnung()
    test_leeren_sperren()
    test_leeren()
    test_leeren_scheitern()
    test_leeren_katalogimport()
    test_leeren_abbruch_per_signal()
    test_schritt_37_frisch()
    test_altbestand_36_37()
    test_schritt_37_sqlite_alt()
    test_schritt_37_schnittstelle()
    test_schritt_37_reste()
    test_uebungsdateien_skript()
    print("Alle Tests der Pflege (dev zurücksetzen, Bestand leeren, Aufräumen) bestanden.")
