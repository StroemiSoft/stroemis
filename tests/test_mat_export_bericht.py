"""Export, Jahresbericht und Überblick (app/material/services/export.py, bericht.py, ueberblick.py, routes_export.py,
routes_bericht.py):  python tests/test_mat_export_bericht.py  oder  pytest tests/test_mat_export_bericht.py

Funktion „export_bericht“ des Plans „Tests der Materialablage nach Funktion umbauen“. Wer einen Ordner lesen darf,
lädt seine Artikel als CSV (Status wie überall, Formelschutz, Heimat statt Systemordner), alle Protokolle als ZIP (mit
Verzeichnis und Prüfsummen; Verändertes und Fehlendes nur im Verzeichnis) und den Lebenslauf eines Artikels – jeder
Abruf frisch, mit Datum und Uhrzeit im Namen. Der Jahresbericht eines Zweigs (Seite, PDF/A, CSV der Prüfungen) zählt
Bestand, Bewegungen, Prüfungen, Durchgänge, Sperren, Aussonderungen, Mängel, Rückrufe und einen Ausblick; Prüfer nur mit
Haken. Die Übersicht „Fälligkeiten je Ordner“ zählt je Ordner wie der abgeleitete Status; eine Gliederung der obersten
Ebene lässt sich dort ausblenden (Schritt 40). Die Führungskraft liest alles und ändert nichts.
Bis Dezember 2026 standen diese Prüfungen in test_material_export.py (Lieferung 4), test_material_bericht.py (Phase 4 ·
L1), test_material_ueberblick.py (Lieferung 4), test_material_uebersicht_aus.py (Schritt 40),
test_material_uebersicht_zu.py, test_material_ohne_kritisch.py (Jahresbericht ohne „kritisch“) und
test_material_setprotokolle.py (ASCII-Ersatzname); die Herkunft steht an jedem Test. Was diese Dateien als Quelltext von
material.js prüften (Knöpfe mit data-frisch und ?stand= beim Antippen, Seite des Jahresberichts mit Titel, Sprungmarken,
Rückruf-Artikeln und Meldung samt Jahr-Auswahl, Datumsfehler am Feld, Häkchen und Zeile „Nicht gezeigt“ der
ausgeblendeten Gliederung, der zugeklappte Baum), steht als Ablauf in test_mat_antrag_browser.py (Abschnitt „Export,
Jahresbericht und Fälligkeiten je Ordner“).

Die Welten aus Export und Jahresbericht werden je Prozess einmal gebaut und je Test kopiert (mat_welt.export_welt,
bericht_welt); die Hilfen stehen in mat_welt.py.

  1. Artikelliste (CSV) und Rechte des Exports.
  2. Protokolle (ZIP) und Dateinamen.
  3. Dateien auf Abruf: jeder Abruf frisch.
  4. Jahresbericht: Zahlen, Rechte und Eingaben, PDF und CSV, Kappung, Rückrufe und Ausblick, ohne „kritisch“,
     Fehlerseite.
  5. Überblick: Zählung je Ordner, Führungskraft nur lesend.
  6. Gliederung aus „Fälligkeiten je Ordner“ ausblenden (Schritt 40): Migration, Schalter, Wettlauf.
Alle Namen, Hersteller, Nummern, Prüfpunkte und Gründe sind Platzhalter."""
import hashlib
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (API, CSP_PDF, H, MULTIPART, PDF, SCHREIBEN, LogMitschrift, _flach, _heute, _stand,  # noqa: E402
                      _url, bericht_ordner, bericht_welt, csv_lesen, datum_de, endversion, export_welt, festschreiben,
                      freigeben, gliederung, journal_zahl, jpeg, katalog_grund, konto_mit_namen, make_app, neuer_artikel,
                      ohne_post, ordner_journal, pdf_abruf, pdf_seiten, pdfa_pruefer, protokoll_zeile, pruef_formulare,
                      punkte_von, sperren, sql, sql_datei, start_daten, starten, uebersicht_schalten, uhrzeit, umgebung,
                      zeilen, zip_lesen, zustand)
from mat_welt import jahresbericht  # noqa: E402
from mat_welt import ordner as ordner_neu  # noqa: E402


# --- 1. Artikelliste (CSV) und Rechte des Exports -----------------------------------------------------------------------


# Herkunft: test_material_export::test_csv
def test_csv():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = export_welt(tmp)
        f = k["fuehrung"]
        from app.material.services import export
        r = f.get(f"/materialablage/export/{o['fz']}.csv")
        assert r.status_code == 200 and r.mimetype == "text/csv", (r.status_code, r.mimetype)
        heute = _heute()
        cd = r.headers["Content-Disposition"]
        assert cd.startswith("attachment") and re.search(rf"Artikel_Fahrzeug GW-Wasserrettung_{heute.isoformat()}_\d{{4}}\.csv", cd), cd
        assert "no-store" in r.headers["Cache-Control"], r.headers["Cache-Control"]
        kopf, zeilen = csv_lesen(r.data)
        assert kopf == list(export.ARTIKEL_SPALTEN), kopf
        # Im Fahrzeug und darunter – dazu der gesperrte und der ausgesonderte, die von hier stammen (ihre Heimat ist das
        # Fahrzeug); nicht das Lager. Reihenfolge wie im Baum: Fahrzeug, darin das Fach, dann „Gesperrt“ und
        # „Ausgesondert“ (Systemordner zuletzt).
        nummern = [z["Inventarnummer"] for z in zeilen]
        assert nummern == [a["textil"]["inventory_no"], a["formel"]["inventory_no"], a["gesperrt"]["inventory_no"],
                           a["weg"]["inventory_no"]], nummern
        z = {x["Inventarnummer"]: x for x in zeilen}
        # Der Status ist derselbe wie überall (status.status) und wie in der Artikelansicht.
        with app.app_context():
            from app.material.services import bestand
            from app.material.services import status as st
            for nr, x in z.items():
                iid = [v["id"] for v in a.values() if v["inventory_no"] == nr][0]
                assert x["Status"] == st.LABEL[st.status(bestand.artikel(iid))], (nr, x["Status"])
                assert x["Status"] == f.get(f"/api/material/artikel/{iid}").json["artikel"]["status_text"]
        g = z[a["gesperrt"]["inventory_no"]]
        assert g["Status"] == "gesperrt" and g["Sperrzustand"] == "gesperrt", g
        assert g["Sperr-/Aussonderungsgrund"] == "Rückruf: Riss am Schnapper", g
        assert g["Ordner"] == "OG Übungsstadt / Gesperrt" and g["Gliederung"] == "OG Übungsstadt", g
        assert g["Herkunftsordner"] == "OG Übungsstadt / Fahrzeug GW-Wasserrettung", g
        assert g["Seriennummer"] == "'-7" and g["zuletzt geprüft"] == datum_de(heute), g
        # Formel-Schutz: Was mit = + - @ beginnt, bekommt ein ' davor – auch in mehrzeiligen Bemerkungen.
        x = z[a["formel"]["inventory_no"]]
        assert x["Seriennummer"] == "'=1+2" and x["Bemerkung"] == "'@SUMME(A1:A2)\nzweite Zeile äöüß", x
        assert x["Ordner"] == "OG Übungsstadt / Fahrzeug GW-Wasserrettung / Fach 1 – Gurte", x
        assert x["Status"] == "einsatzbereit" and x["Prüfintervall wirksam (Monate)"] == "12", x
        assert x["Hersteller"] == "Testwerk" and x["Modell"] == "HMS Beta" and x["Artikelnummer"] == "HB-7", x
        assert x["Kategorie"] == "PSA gegen Absturz / Karabiner" and x["Materialart"] == "Metall", x
        naechste = f.get(f"/api/material/artikel/{a['formel']['id']}").json["artikel"]["next_due_on"]
        assert x["nächste Prüfung"] == "{2}.{1}.{0}".format(*naechste.split("-")), (x["nächste Prüfung"], naechste)
        # Monatsangaben als MM/JJJJ, Tage als TT.MM.JJJJ; das Lebensende nur bei textil.
        t = z[a["textil"]["inventory_no"]]
        assert (t["hergestellt"], t["gekauft"], t["Erstgebrauch"], t["Lebensende"]) == ("03/2021", "04/2021", "17.05.2021",
                                                                                        "01.03.2031"), t
        assert t["Status"] == "neu" and t["Materialart"] == "textil" and t["DEMO"] == "nein" and t["Sperrzustand"] == "frei"
        # Eine laufende Prüfung steht als „in Prüfung bei“.
        assert starten(k["pruefer"], a["textil"]["id"]).status_code == 201
        _, zeilen = csv_lesen(f.get(f"/materialablage/export/{o['fz']}.csv").data)
        assert {x["Inventarnummer"]: x["in Prüfung bei"] for x in zeilen}[a["textil"]["inventory_no"]] == "pruefer"
        # Die Gliederung: alle fünf, auch der ausgesonderte (in „Ausgesondert“) und das Lager; Umlaute im Dateinamen.
        r = f.get(f"/materialablage/export/{o['gid']}.csv")
        assert r.status_code == 200 and "filename*=UTF-8''Artikel_OG%20%C3%9Cbungsstadt_" in r.headers["Content-Disposition"]
        _, zeilen = csv_lesen(r.data)
        assert {x["Inventarnummer"] for x in zeilen} == {v["inventory_no"] for v in a.values()}
        w = {x["Inventarnummer"]: x for x in zeilen}[a["weg"]["inventory_no"]]
        assert w["Status"] == "ausgesondert" and w["Ordner"] == "OG Übungsstadt / Ausgesondert", w
        assert w["Herkunftsordner"] == "OG Übungsstadt / Fahrzeug GW-Wasserrettung", w
        assert w["Sperr-/Aussonderungsgrund"] == "Verlust", w
        # Ein leerer Ordner: nur die Kopfzeile.
        leer = k["wart"].post("/api/material/ordner", json={"name": "Leer", "kind": "set", "parent_id": o["lager"]}).json["ordner"]["id"]
        kopf, zeilen = csv_lesen(f.get(f"/materialablage/export/{leer}.csv").data)
        assert kopf == list(export.ARTIKEL_SPALTEN) and zeilen == []
        # Formel-Schutz und Dateiname auch einzeln.
        assert [export._zelle(v) for v in ("=A1", "+1", "-1", "@x", "\tx", "\rx", "a=b", "", None, 12)] == \
            ["'=A1", "'+1", "'-1", "'@x", "'\tx", "'\rx", "a=b", "", "", "12"]
        assert export.dateiname("OG › Wache/Süd 🚒") == "OG _ Wache_Süd _" and export.dateiname("...") == "Export"
    print("CSV-Exporttest bestanden.")


# Herkunft: test_material_export::test_rechte
def test_export_rechte():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        gid, _ = gliederung(k["wart"])
        art = neuer_artikel(k["wart"], ids["hms"], gid)
        adressen = [f"/materialablage/export/{gid}.csv", f"/materialablage/export/{gid}-protokolle.zip",
                    f"/materialablage/artikel/{art['id']}/lebenslauf.pdf"]
        for url in adressen:
            # Anonym: zur Anmeldung, danach zurück hierher.
            r = app.test_client().get(url)
            assert r.status_code == 302 and "/login" in r.headers["Location"], (url, r.status_code)
            # Konto ohne Recht im Modul: 403 – auch für Kennungen, die es nicht gibt (verrät nichts).
            assert k["nutzer"].get(url).status_code == 403, url
            # Führungskraft (lesend), Prüfer, Materialwart, Material-Verwaltung: dürfen.
            for wer in ("fuehrung", "pruefer", "wart", "katalog", "adm"):
                assert k[wer].get(url).status_code == 200, (wer, url)
        for url in ("/materialablage/export/99999.csv", "/materialablage/export/99999-protokolle.zip",
                    "/materialablage/artikel/99999/lebenslauf.pdf"):
            assert k["nutzer"].get(url).status_code == 403, url
            r = k["fuehrung"].get(url)
            assert r.status_code == 404 and r.mimetype == "text/html", (url, r.status_code, r.mimetype)
        # Die Oberfläche bietet die drei Knöpfe an (Ordner: CSV und Protokolle, Artikel: Lebenslauf) – Ablauf in
        # test_mat_antrag_browser.py::test_browser (export_bericht).
    print("Rechtetest (Export) bestanden.")


# --- 2. Protokolle (ZIP) und Dateinamen ---------------------------------------------------------------------------------


# Herkunft: test_material_export::test_zip
def test_zip():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = export_welt(tmp)
        f = k["fuehrung"]
        from app.material.services import export
        jahr = _heute().year
        p, b, g, s, aus = (protokoll_zeile(app, o["pid"]), protokoll_zeile(app, o["ber"]), protokoll_zeile(app, o["pid_g"]),
                           protokoll_zeile(app, rid=o["rid"]), protokoll_zeile(app, o["aus"]))
        r = f.get(f"/materialablage/export/{o['fz']}-protokolle.zip")
        assert r.status_code == 200 and r.mimetype == "application/zip", r.status_code
        assert re.search(rf"Protokolle_Fahrzeug GW-Wasserrettung_{_heute().isoformat()}_\d{{4}}\.zip", r.headers["Content-Disposition"])
        assert "no-store" in r.headers["Cache-Control"]
        z, kopf, verz = zip_lesen(r.data)
        assert kopf == list(export.VERZEICHNIS_SPALTEN), kopf
        # Einzelprotokolle (auch das berichtigte Original samt Berichtigung), das Sammelprotokoll des Fachs und seit
        # Phase 2 die Aussonderung: Der ausgesonderte Artikel gehört über seine Heimat weiter zum Fahrzeug.
        erwartet = {
            p["protocol_id"]: f"Protokolle/{jahr}/{p['protocol_id']}_{a['formel']['inventory_no']}.pdf",
            b["protocol_id"]: f"Protokolle/{jahr}/{b['protocol_id']}_{a['formel']['inventory_no']}.pdf",
            g["protocol_id"]: f"Protokolle/{jahr}/{g['protocol_id']}_{a['gesperrt']['inventory_no']}.pdf",
            aus["protocol_id"]: f"Protokolle/{jahr}/{aus['protocol_id']}_{a['weg']['inventory_no']}.pdf",
            s["protocol_id"]: f"Sammelprotokolle/{jahr}/{s['protocol_id']}.pdf"}
        assert set(verz) == set(erwartet), set(verz)
        assert sorted(z.namelist()) == sorted(["Verzeichnis.csv", *erwartet.values()]), z.namelist()
        assert all(i.compress_type == zipfile.ZIP_STORED for i in z.infolist())
        for zeile in (p, b, g, s):
            v = verz[zeile["protocol_id"]]
            daten = z.read(erwartet[zeile["protocol_id"]])
            assert hashlib.sha256(daten).hexdigest() == zeile["file_sha256"] == v["SHA-256 der Datei"], zeile["protocol_id"]
            assert hashlib.sha256(daten[:zeile["pdf_hashed_bytes"]]).hexdigest() == v["SHA-256 der ersten N Bytes"]
            assert v["N (Bytes)"] == str(zeile["pdf_hashed_bytes"]) and v["Zustand"] == "unverändert", v
            assert v["Datei im ZIP"] == erwartet[zeile["protocol_id"]]
        assert verz[p["protocol_id"]]["berichtigt durch"] == b["protocol_id"]
        assert verz[b["protocol_id"]]["Berichtigung von"] == p["protocol_id"]
        assert verz[p["protocol_id"]]["Prüfdurchgang"] == "Jahresprüfung Fach 1"
        assert verz[p["protocol_id"]]["Prüfer"] == "pruefer" and verz[p["protocol_id"]]["Urkundennummer"] == "1012-4711"
        assert verz[p["protocol_id"]]["Seriennummer"] == "'=1+2"            # Formel-Schutz auch im Verzeichnis
        assert verz[s["protocol_id"]]["Art"] == "Sammelprotokoll" and verz[s["protocol_id"]]["Ergebnis"] == "abgeschlossen"
        # Die Gliederung: dieselben – alles darin gehört auch zu ihr.
        z, _, verz = zip_lesen(f.get(f"/materialablage/export/{o['gid']}-protokolle.zip").data)
        assert set(verz) == set(erwartet), set(verz)
        v = verz[aus["protocol_id"]]
        assert v["Art"] == "Aussonderungsprotokoll" and v["Grund"] == "Verlust" and v["Prüfer"] == "wart", v
        assert v["Ergebnis"] == "ausgesondert", v              # nicht das Etikett alter Prüfungen (Ablaufprüfung A1)
        assert hashlib.sha256(z.read(v["Datei im ZIP"])).hexdigest() == aus["file_sha256"]
        # Ein leerer Ordner: ein ZIP, in dem nur das Verzeichnis liegt.
        z, _, verz = zip_lesen(f.get(f"/materialablage/export/{o['lager']}-protokolle.zip").data)
        assert z.namelist() == ["Verzeichnis.csv"] and verz == {}

        # Eine nachträglich veränderte Datei und eine fehlende brechen den Export nicht ab: Sie stehen im Verzeichnis
        # als „verändert“ bzw. „fehlt“, kommen nicht ins ZIP, und das Protokoll der App nennt sie.
        pfad = os.path.join(tmp, g["pdf_path"])
        os.chmod(pfad, 0o644)
        with open(pfad, "r+b") as fh:
            fh.seek(100)
            x = fh.read(1)
            fh.seek(100)
            fh.write(bytes([x[0] ^ 1]))
        os.chmod(os.path.join(tmp, s["pdf_path"]), 0o644)
        os.remove(os.path.join(tmp, s["pdf_path"]))
        mitschrift = LogMitschrift()
        app.logger.addHandler(mitschrift)
        try:
            r = f.get(f"/materialablage/export/{o['fz']}-protokolle.zip")
        finally:
            app.logger.removeHandler(mitschrift)
        assert r.status_code == 200, r.status_code
        z, _, verz = zip_lesen(r.data)
        assert verz[g["protocol_id"]]["Zustand"] == "verändert" and verz[g["protocol_id"]]["Datei im ZIP"] == ""
        assert verz[s["protocol_id"]]["Zustand"] == "fehlt" and verz[s["protocol_id"]]["Datei im ZIP"] == ""
        assert verz[g["protocol_id"]]["SHA-256 der Datei"] == g["file_sha256"]           # der festgeschriebene Wert
        assert sorted(z.namelist()) == sorted(["Verzeichnis.csv", erwartet[p["protocol_id"]], erwartet[b["protocol_id"]],
                                               erwartet[aus["protocol_id"]]])
        assert any(g["pdf_path"] in m and "verändert" in m for m in mitschrift.zeilen), mitschrift.zeilen
        assert any(s["pdf_path"] in m and "fehlt" in m for m in mitschrift.zeilen), mitschrift.zeilen
        assert any("Protokoll-Export" in m for m in mitschrift.zeilen), mitschrift.zeilen
        # Obergrenze: zu groß ist 413 mit Klartext, als Seite.
        alt = export.ZIP_MAX_BYTES
        export.ZIP_MAX_BYTES = 1000
        try:
            r = f.get(f"/materialablage/export/{o['gid']}-protokolle.zip")
        finally:
            export.ZIP_MAX_BYTES = alt
        assert r.status_code == 413 and r.mimetype == "text/html" and "größer als" in r.get_data(as_text=True)
    print("ZIP-Exporttest bestanden.")


# Herkunft: test_material_setprotokolle::test_dateiname_ascii
def test_dateiname_ascii():
    """Der ASCII-Ersatzname eines Downloads schreibt „ue“ statt das „ü“ zu verlieren; filename* trägt den echten Namen."""
    from app.material.services import export
    kopf = export.anhang_kopf("Protokolle_Jahresprüfung 2026_S-2026-000001.zip")
    assert kopf == ('attachment; filename="Protokolle_Jahrespruefung 2026_S-2026-000001.zip"; '
                    "filename*=UTF-8''Protokolle_Jahrespr%C3%BCfung%202026_S-2026-000001.zip"), kopf
    assert 'filename="Grosse_Oefen_Uebung.csv"' in export.anhang_kopf("Große_Öfen_Übung.csv")
    print("Dateiname bestanden.")


# --- 3. Dateien auf Abruf: jeder Abruf frisch ---------------------------------------------------------------------------


# Herkunft: test_material_export::test_lebenslauf_jeder_abruf_frisch
def test_lebenslauf_jeder_abruf_frisch():
    """Meldung vom 26.10.2026: Chrome auf Android zeigte einen alten Lebenslauf (gleiche Adresse, gleicher Tagesname).
    Jeder Abruf setzt neu – zwei Abrufe mit einer Änderung dazwischen liefern den neuen Stand unter anderem Namen
    (Datum und Uhrzeit, deutsche Zeit); der Zeitstempel ?stand=… vom Knopf ändert nichts; no-store bleibt. Die übrigen
    auf Abruf gesetzten Dateien tragen die Uhrzeit ebenso."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = export_welt(tmp)
        w, iid, tag = k["wart"], a["lager"]["id"], _heute().isoformat()
        url = f"/materialablage/artikel/{iid}/lebenslauf.pdf"
        pfad = os.path.join(tmp, "lebenslauf.pdf")

        def abruf(adresse):
            r = w.get(adresse)
            assert r.status_code == 200 and r.mimetype == "application/pdf", r.status_code
            assert "no-store" in r.headers["Cache-Control"] and r.headers["Content-Security-Policy"] == CSP_PDF
            with open(pfad, "wb") as fh:
                fh.write(r.data)
            return r.headers["Content-Disposition"], _flach(" ".join(pdf_seiten(pfad)))
        with uhrzeit(15, 46):
            cd1, text1 = abruf(f"{url}?stand=1761486360000")
        assert w.put(f"/api/material/artikel/{iid}", json={"notes": "Platzhalter nach dem ersten Abruf"}).status_code == 200
        with uhrzeit(18, 18):
            cd2, text2 = abruf(f"{url}?stand=1761495480000")
            cd3, text3 = abruf(url)
        assert cd1.startswith("inline") and f"_{tag}_1546_L-" in cd1, cd1
        assert f"_{tag}_1818_L-" in cd2 and f"_{tag}_1818_L-" in cd3 and cd3 != cd2, (cd2, cd3)     # je Abruf eine Kennung
        assert "Platzhalter nach dem ersten Abruf" not in text1
        assert "Platzhalter nach dem ersten Abruf" in text2 and "Platzhalter nach dem ersten Abruf" in text3, text2[:1500]
        # Die übrigen Dateien auf Abruf: CSV und ZIP des Ordners mit Uhrzeit (Jahresbericht: test_bericht_pdf_und_csv).
        with uhrzeit(7, 5):
            for adresse in (f"/materialablage/export/{o['fz']}.csv?stand=1", f"/materialablage/export/{o['fz']}-protokolle.zip"):
                r = w.get(adresse)
                assert r.status_code == 200 and f"_{tag}_0705." in r.headers["Content-Disposition"], r.headers
                assert "no-store" in r.headers["Cache-Control"]
        # Die Knöpfe tragen data-frisch; erst das Antippen (Klick, mittlere Taste, Kontextmenü) hängt ?stand=<ms>
        # an – Ablauf in test_mat_antrag_browser.py::test_browser (export_bericht).
    print("Lebenslauf frisch bestanden.")


# --- 4. Jahresbericht (Phase 4 · L1) ------------------------------------------------------------------------------------


# Herkunft: test_material_bericht::test_zahlen
def test_bericht_zahlen():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = bericht_welt(tmp)
        f, J = k["fuehrung"], o["J"]
        from app.material.services import bericht as dienst
        from app.material.services import status as st
        b = jahresbericht(f, o["gid"])                       # ohne jahr: das laufende, ohne pruefer
        kopf = b["kopf"]
        assert kopf["jahr"] == J and kopf["jahre"] == [J - 1, J] and kopf["pruefer_nennen"] is False, kopf
        assert kopf["ordner"] == "OG Berichtstadt" and kopf["gliederung"] == "OG Berichtstadt" and kopf["artikel"] == 13
        assert kopf["demo"] == 1 and b["dokument"]["demo"] and kopf["ersteller"] == "fuehrung" and kopf["empfaenger"] == "Gliederung intern"
        # Bestand zum Stichtag: Zeilen genau nach status.STATUS, dazu verloren und die Summe ohne ausgesonderte.
        assert [z["status"] for z in b["bestand"]["zeilen"]] == list(st.STATUS)
        assert b["bestand"]["zaehlung"] == {"einsatzbereit": 2, "bald_faellig": 0, "ueberfaellig": 0, "neu": 5, "gesperrt": 4,
                                            "lebensdauer": 0, "ausgesondert": 2}, b["bestand"]["zaehlung"]
        assert b["bestand"]["verloren"] == 1 and b["bestand"]["bestand"] == 11
        kat = {x["name"]: x for x in b["bestand"]["kategorien"]}
        assert kat == {"PSA gegen Absturz": {"name": "PSA gegen Absturz", "bestand": 11, "faellig": 5, "gesperrt": 4}}, kat
        # Aufschlüsselung nach Heimat: der gesperrte „unter“ zählt im Fahrzeug (Fach 1 liegt darunter), nicht in
        # „Gesperrt“; die Untergliederung ist eine Zeile mit Kennzeichen; Systemordner haben keine Zeile.
        u = {x["name"]: x for x in b["bestand"]["unterordner"]}
        assert list(u) == ["Fahrzeug GW", "Lager", "OG Unterstadt"], list(u)
        assert (u["Fahrzeug GW"]["bestand"], u["Fahrzeug GW"]["gesperrt"], u["Fahrzeug GW"]["ausgesondert"]) == (4, 2, 1)
        assert u["Fahrzeug GW"]["zaehlung"]["einsatzbereit"] == 1 and u["Fahrzeug GW"]["zaehlung"]["neu"] == 1
        assert (u["Lager"]["bestand"], u["Lager"]["gesperrt"], u["Lager"]["ausgesondert"], u["Lager"]["demo"]) == (6, 2, 1, False)
        assert u["OG Unterstadt"]["kennzeichen"] == "Gliederung" and u["OG Unterstadt"]["bestand"] == 1
        assert not any(x["kennzeichen"] for x in b["bestand"]["unterordner"] if x["name"] != "OG Unterstadt")
        # Bewegungen: Zugänge im Jahr (alt und grenze stammen aus J-1), gelöscht, Aussonderungen.
        assert b["bewegungen"] == {"zugaenge": 11, "geloescht": 1, "aussonderungen": 2}, b["bewegungen"]
        # Prüfungen: Berichtigung nach Durchgangsende zählt einmal; die Aussonderung aus der Prüfung nicht als Prüfung.
        p = b["pruefungen"]
        assert p["gesamt"] == 5 and p["entwuerfe"] == 1 and p["mit_mangel"] == 1 and "kritisch" not in p, p
        assert {x["art"]: x["n"] for x in p["arten"]} == {"eingang": 3, "periodisch": 1, "ausserplanmaessig": 1, "reparatur": 0}
        assert {x["ergebnis"]: x["n"] for x in p["ergebnisse"]} == {"einsatzbereit": 3, "instandsetzen": 1, "aussondern_empfohlen": 1}
        assert p["abdeckung"] == {"bestand": 11, "geprueft": 3, "nicht_geprueft": 8}, p["abdeckung"]
        nicht = {x["inventarnummer"]: x for x in p["nicht_geprueft"]}
        assert set(nicht) == {a[n]["inventory_no"] for n in ("grenze", "fach_a", "unter", "verloren", "mangel_a", "ug_a", "demo_a", "gurt_a")}
        assert nicht[a["demo_a"]["inventory_no"]]["demo"] and not nicht[a["ug_a"]["inventory_no"]]["demo"]
        assert nicht[a["grenze"]["inventory_no"]]["letzte"] == "noch nie"
        # Durchgang: Zahlen über round_id, Ausnahmen mit Grund, Sammelprotokoll-ID als Text, keine Namen.
        assert len(b["durchgaenge"]) == 1
        d = b["durchgaenge"][0]
        s = protokoll_zeile(app, rid=o["rid"])
        assert (d["titel"], d["stand"], d["gesamt"], d["erledigt"], d["ausgenommen"], d["nicht_geprueft"]) == \
            ("Jahresprüfung Fahrzeug", "abgeschlossen", 5, 3, 2, 0), d
        assert d["protokoll_id"] == s["protocol_id"] and "wart" not in json.dumps(d) and not d["demo"]
        assert {x["inventarnummer"]: x["grund"] for x in d["ausnahmen"]} == {a["fach_a"]["inventory_no"]: "nicht auffindbar",
                                                                              a["unter"]["inventory_no"]: "gesperrt – Platzhalter"}
        # Prüfer nur mit Haken.
        assert b["pruefer"] is None
        # Sperren aus dem Journal: die zweite Meldung am gesperrten Artikel zählt nicht; Verlust ist eine eigene Art; der
        # Eintrag vom 31.12. 23:30 UTC gehört zu diesem Jahr; Grund nur aus lock_reason, nie ein Pfadtext.
        sp = b["sperren"]
        assert sp["gesamt"] == 8 and sp["freigegeben"] == 1, sp
        assert {x["art"]: x["n"] for x in sp["arten"]} == {"pruefung": 2, "mangel": 1, "verlust": 2, "ohne_pruefung": 3}
        gruende = {(x["inventarnummer"], x["art"]): x["grund"] for x in sp["liste"]}
        assert gruende[(a["grenze"]["inventory_no"], "ohne_pruefung")] == "Platzhalter Grenze spät"
        assert gruende[(a["unter"]["inventory_no"], "ohne_pruefung")] == "Rückruf: Platzhalter Riss"
        assert gruende[(a["mangel_a"]["inventory_no"], "mangel")].startswith("Mangel gemeldet am")
        assert "instandsetzen" in gruende[(a["krit"]["inventory_no"], "pruefung")]
        assert (a["verloren"]["inventory_no"], "verlust") in gruende and (a["verlust"]["inventory_no"], "verlust") in gruende
        assert "FREMDPFAD" not in json.dumps(b, ensure_ascii=False)
        # Aussonderungen mit Grundart aus dem Präfix; ohne Haken niemand „durch“.
        au = b["aussonderungen"]
        assert au["gesamt"] == 2 and {x["art"]: x["n"] for x in au["arten"]} == {"pruefung": 0, "lebensdauer": 0, "verlust": 1, "irreparabel": 1, "sonstiges": 0}
        assert all(x["durch"] == "" for x in au["liste"]) and {x["inventarnummer"] for x in au["liste"]} == {a["aus"]["inventory_no"], a["verlust"]["inventory_no"]}
        aus = protokoll_zeile(app, o["pid_aus"])
        assert any(x["protokoll_id"] and x["grund"] == "irreparabel" for x in au["liste"]), au["liste"]
        assert aus["kind"] == "eingang"                 # die Prüfung selbst; die Aussonderung ist die zweite Zeile
        # Mangelmeldungen über mangel.stand – zwei gemeldet, beide offen; keine Meldernamen.
        m = b["maengel"]
        assert (m["gemeldet"], m["offen"], m["freipruefung"], m["aussonderung"], m["offen_stichtag"]) == (2, 2, 0, 0, 2), m
        assert all(x["inventarnummer"] == a["mangel_a"]["inventory_no"] for x in m["offen_liste"])
        assert "fuehrung" not in json.dumps(m) and "wart" not in json.dumps(m)
        # Rückruf: laufend, betroffene Artikel im Zweig (ohne ausgesonderte, ohne das DEMO-Produkt), URL als Text.
        assert len(b["rueckrufe"]) == 1
        rr = b["rueckrufe"][0]
        assert (rr["titel"], rr["laeuft"], rr["betroffen"], rr["offen"], rr["url"]) == ("Platzhalter Rückruf", True, 9, 5,
                                                                                       "https://www.example.org/rueckruf"), rr
        assert {x["inventarnummer"] for x in rr["artikel"] if x["zustand"] == "offen"} == \
            {a[n]["inventory_no"] for n in ("alt", "grenze", "fach_a", "frei", "ug_a")}
        # Ausblick: zwölf Monate ab heute, nur Status nach Datum; Lebensende textil; die Zeile „jetzt“.
        ab = b["ausblick"]
        assert ab["jetzt"] == {"ueberfaellig": 0, "neu": 5, "gesperrt": 4} and len(ab["monate"]) == 12
        monate = {x["monat"]: x for x in ab["monate"]}
        assert monate[o["in_drei"].strftime("%Y-%m")]["faellig"] == 1 and sum(x["faellig"] for x in ab["monate"]) == 1
        assert monate[o["lebensende"].strftime("%Y-%m")]["lebensende"] == 1 and sum(x["lebensende"] for x in ab["monate"]) == 1
        assert ab["monate"][0]["monat"] == _heute().strftime("%Y-%m")
        assert b["fuss"] == list(dienst.FUSS) and "kein Prüfnachweis" in b["fuss"][0]
        # Vorjahr: nur die Eingangsprüfung, zwei Zugänge, die Sperre von 22:30 UTC – der Bestand bleibt der von heute.
        v = jahresbericht(f, o["gid"], jahr=J - 1)
        assert v["pruefungen"]["gesamt"] == 1 and v["pruefungen"]["abdeckung"]["geprueft"] == 1
        assert v["bewegungen"] == {"zugaenge": 2, "geloescht": 0, "aussonderungen": 0}, v["bewegungen"]
        assert v["sperren"]["gesamt"] == 1 and v["sperren"]["liste"][0]["grund"] == "Platzhalter Grenze früh"
        assert v["bestand"]["zaehlung"] == b["bestand"]["zaehlung"] and not v["durchgaenge"] and v["maengel"]["gemeldet"] == 0
        assert v["rueckrufe"] == []          # heute laufend, aber erst in J angelegt – nicht im Vorjahr (Ablaufprüfung V1)
        # Mit Haken: Prüferliste je (Name, Urkundennummer), Aussonderungen durch getrennt (Materialwart ohne Urkunde).
        bh = jahresbericht(f, o["gid"], pruefer=1)
        assert bh["kopf"]["pruefer_nennen"] is True
        assert bh["pruefer"]["pruefer"] == [{"name": "pruefer", "urkunde": "1012-4711", "n": 5}], bh["pruefer"]
        assert bh["pruefer"]["aussonderungen_durch"] == [{"name": "wart", "n": 2}]
        assert {x["durch"] for x in bh["aussonderungen"]["liste"]} == {"wart"}
        # Die Zweigmenge gilt nach Heimat: Der Bericht über das Fahrzeug nimmt den gesperrten „unter“ und die
        # Aussonderung „aus“ mit, nicht das Lager.
        bf = jahresbericht(f, o["fz"])
        assert bf["kopf"]["artikel"] == 5 and bf["bestand"]["zaehlung"]["gesperrt"] == 2 and bf["bestand"]["zaehlung"]["ausgesondert"] == 1
        assert [x["name"] for x in bf["bestand"]["unterordner"]] == ["Fahrzeug GW (direkt)", "Fach 1"], bf["bestand"]["unterordner"]
        assert bf["kopf"]["gliederung"] == "OG Berichtstadt" and bf["kopf"]["pfad"] == "OG Berichtstadt / Fahrzeug GW"
    print("Zahlen bestanden.")


# Herkunft: test_material_bericht::test_rechte_und_eingaben
def test_bericht_rechte_und_eingaben():
    from app import db as db_mod
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = bericht_welt(tmp)
        f, w, ext, J = k["fuehrung"], k["wart"], o["ext"], o["J"]
        gid = o["gid"]
        wege = [f"/api/material/ordner/{gid}/bericht", f"/materialablage/ordner/{gid}/bericht",
                f"/materialablage/ordner/{gid}/bericht-{J}.pdf", f"/materialablage/ordner/{gid}/bericht-{J}-mit-pruefern.pdf",
                f"/materialablage/export/{gid}-pruefungen-{J}.csv", f"/materialablage/export/{gid}-pruefungen-{J}-mit-pruefern.csv"]
        # Führungskraft (lesen) und Materialwart (verwalten): alles 200; die Seite ist der Rahmen mit der Ansicht „bericht“.
        for c in (f, w, k["adm"], k["katalog"]):
            for url in wege:
                r = c.get(url)
                assert r.status_code == 200, (url, r.status_code)
                if url != wege[1]:                      # die Seite ist nur der Rahmen; Daten, PDF und CSV nie zwischenspeichern
                    assert "no-store" in r.headers["Cache-Control"], url
        r = f.get(f"/materialablage/ordner/{gid}/bericht")
        assert 'data-ansicht="bericht"' in r.get_data(as_text=True)
        # Externer Prüfer (nur pruefen): 403 – er sieht den Ordner, bekommt aber keinen Bericht (wie beim Export).
        r = ext.get(wege[0])
        assert r.status_code == 403 and "Prüffreigabe allein" in r.json["error"], r.get_json()
        for url in wege[1:]:
            assert ext.get(url).status_code == 403, url
        # Fremde Gliederung und Systemordner: 404 wie Unbekanntes; ohne Modulzugang 403; ohne Anmeldung 401 bzw. Anmeldung.
        for fid in (o["gfremd"], o["system"]["gesperrt"], 999999):
            assert w.get(f"/api/material/ordner/{fid}/bericht").status_code == 404, fid
            assert w.get(f"/materialablage/ordner/{fid}/bericht-{J}.pdf").status_code == 404, fid
            assert w.get(f"/materialablage/export/{fid}-pruefungen-{J}.csv").status_code == 404, fid
            assert w.get(f"/materialablage/ordner/{fid}/bericht").status_code == 404, fid
        assert k["adm"].get(f"/api/material/ordner/{o['system']['gesperrt']}/bericht").status_code == 404
        assert k["nutzer"].get(wege[0]).status_code == 403 and k["nutzer"].get(wege[2]).status_code == 403
        fremd = app.test_client()
        assert fremd.get(wege[0]).status_code == 401
        r = fremd.get(wege[2])
        assert r.status_code == 302 and "/login" in r.headers["Location"], r.headers.get("Location")
        # Eingaben: jahr als ganze Zahl 1990…2100, pruefer ja/nein.
        for jahr in ("abc", "1800", "2101", "-5", "2026.5"):
            r = f.get(wege[0], query_string={"jahr": jahr})
            assert r.status_code == 400 and "Jahr" in r.json["error"], (jahr, r.get_json())
        assert f.get(wege[0], query_string={"pruefer": "vielleicht"}).status_code == 400
        assert f.get(wege[0], query_string={"jahr": str(J - 1), "pruefer": "nein"}).status_code == 200
        assert f.get(f"/materialablage/ordner/{gid}/bericht-1800.pdf").status_code == 400
        assert f.get(f"/materialablage/export/{gid}-pruefungen-2101.csv").status_code == 400
        # Eine Sichtberechnung je Anfrage (Muster test_mat_trennung.test_abfragezahl).
        abfragen = []
        alt = db_mod.get_db

        def mit_zaehler():
            conn = alt()
            conn.set_trace_callback(abfragen.append)
            return conn
        for url in (wege[0], wege[4]):
            del abfragen[:]
            db_mod.get_db = mit_zaehler
            try:
                r = f.get(url)
            finally:
                db_mod.get_db = alt
            assert r.status_code == 200 and abfragen, url
            freigaben = [q for q in abfragen if "mat_folder_grant" in q and "ORDER BY id" in q]
            assert len(freigaben) == 1, (url, freigaben)
            # Die rekursive Ordner-CTE läuft einmal (Zweigmenge), dazu einmal die Ordnerzeilen des Zweigs – nicht je Block.
            assert len([q for q in abfragen if "WITH RECURSIVE baum" in q]) <= 2, [q[:80] for q in abfragen if "RECURSIVE" in q]
        # Ordnername mit Markup: wörtlich im PDF-Text, keine Links aus Daten.
        gx, _ = gliederung(k["adm"], "OG <img src=x onerror=alert(1)>")
        r, seiten = pdf_abruf(k["adm"], f"/materialablage/ordner/{gx}/bericht-{J}.pdf", os.path.join(tmp, "x.pdf"))
        text = _flach(" ".join(seiten))
        assert "<img src=x onerror=alert(1)>" in text, text[:600]
        cd = r.headers["Content-Disposition"]
        assert cd.startswith("inline") and re.search(rf"Jahresbericht_OG _img src_x onerror_alert_1__{J}_\d{{4}}-\d{{2}}-\d{{2}}_\d{{4}}\.pdf", cd), cd
        # Protokollzeile ohne Namen: Ordner, Jahr, Konto, Haken.
        import logging
        aufgezeichnet = []
        h = logging.Handler()
        h.emit = lambda rec: aufgezeichnet.append(rec.getMessage())
        stufe = app.logger.level
        app.logger.setLevel(logging.INFO)
        app.logger.addHandler(h)
        try:
            assert f.get(wege[3]).status_code == 200
        finally:
            app.logger.removeHandler(h)
            app.logger.setLevel(stufe)
        zeile = [z for z in aufgezeichnet if z.startswith("Bericht Ordner")]
        assert zeile == [f"Bericht Ordner {gid} Jahr {J} Konto {k['fuehrung_id']} pruefer=1 (PDF)"], zeile
    print("Rechte und Eingaben bestanden.")


# Herkunft: test_material_bericht::test_pdf_und_csv
def test_bericht_pdf_und_csv():
    from pypdf import PdfReader
    with tempfile.TemporaryDirectory() as tmp:
        app, k, o, a = bericht_welt(tmp)
        f, J, gid = k["fuehrung"], o["J"], o["gid"]
        pfad = os.path.join(tmp, "bericht.pdf")
        vorher = set(os.listdir(os.path.join(tmp, "pdf"))) if os.path.isdir(os.path.join(tmp, "pdf")) else set()
        journal_vorher = journal_zahl(app)
        r, seiten = pdf_abruf(f, f"/materialablage/ordner/{gid}/bericht-{J}.pdf", pfad)
        cd = r.headers["Content-Disposition"]
        # DEMO enthalten: Präfix im Dateinamen, [DEMO] im Kopf, Zahl im Bericht; sonst Titel, Fuß, Blöcke.
        assert cd.startswith("inline") and re.search(rf"DEMO-Jahresbericht_OG Berichtstadt_{J}_\d{{4}}-\d{{2}}-\d{{2}}_\d{{4}}\.pdf", cd), cd
        assert r.headers["Content-Security-Policy"] == CSP_PDF and "no-store" in r.headers["Cache-Control"]
        text = _flach(" ".join(seiten))
        for wert in (f"[DEMO] Jahresbericht OG Berichtstadt {J}", "kein Prüfnachweis", "nicht festgeschrieben",
                     "Bestand zum Stichtag", "Bewegungen im Jahr", "Prüfabdeckung", "Prüfdurchgänge", "Jahresprüfung Fahrzeug",
                     "Sperren und Freiprüfungen", "Aussonderungen im Jahr", "Mangelmeldungen", "Rückrufe", "Platzhalter Rückruf",
                     "https://www.example.org/rueckruf", "Ausblick", "Enthält 1 DEMO-Artikel", "OG Unterstadt Gliederung",
                     "Platzhalter Grenze spät", "nicht auffindbar", "Gliederung intern", "fuehrung",
                     a["demo_a"]["inventory_no"], "Testwerk HMS Demo", "noch nie"):
            assert wert in text, (wert, text[:3000])
        assert all("kein Prüfnachweis" in _flach(s) and "Stand" in _flach(s) for s in seiten)
        # Ohne Haken: kein Personenname und keine Urkundennummer außer dem Ersteller (S2) – weder Prüfer noch
        # Materialwart (Aussonderung, Durchgang) noch Melder; kein Block „Prüfer im Jahr“; kein Pfadtext aus dem Journal.
        assert "1012-4711" not in text and not re.search(r"\bpruefer\b", text) and not re.search(r"\bwart\b", text), text
        assert "Prüfer im Jahr" not in text and "FREMDPFAD" not in text and "Platzhalter Grenze früh" not in text
        assert text.count("fuehrung") == 1, text.count("fuehrung")
        leser = PdfReader(pfad)
        assert leser.metadata.get("/Keywords", "").startswith("strömis-bericht"), leser.metadata
        xmp = leser.trailer["/Root"]["/Metadata"].get_object().get_data()
        assert b'pdfaid:part="3"' in xmp and b'pdfaid:conformance="B"' in xmp, xmp[:600]
        # Nicht festgeschrieben: keine Datei unter DATA_DIR/pdf, keine Journalzeile.
        nachher = set(os.listdir(os.path.join(tmp, "pdf"))) if os.path.isdir(os.path.join(tmp, "pdf")) else set()
        assert nachher == vorher
        assert journal_zahl(app) == journal_vorher
        # PDF/A-3b mit veraPDF (st-vera oder VERAPDF, siehe test_material.pdfa_pruefer), wenn es da ist.
        if pruefer := pdfa_pruefer():
            lauf = subprocess.run(pruefer + [pfad], capture_output=True, text=True, timeout=300)
            assert lauf.returncode == 0 and "PASS" in lauf.stdout, (lauf.returncode, lauf.stdout[-800:], lauf.stderr[-800:])
        # Mit Haken: Prüferliste und Aussonderer, eigener Dateiname.
        r, seiten = pdf_abruf(f, f"/materialablage/ordner/{gid}/bericht-{J}-mit-pruefern.pdf", pfad)
        assert re.search(rf"DEMO-Jahresbericht_OG Berichtstadt_{J}-mit-pruefern_\d{{4}}-\d{{2}}-\d{{2}}_\d{{4}}\.pdf", r.headers["Content-Disposition"])
        text = _flach(" ".join(seiten))
        assert "Prüfer im Jahr" in text and re.search(r"\bpruefer\b", text) and "1012-4711" in text and "durch wart" in text, text[-2500:]
        # Vorjahr als PDF: ein anderes Jahr im Titel.
        r, seiten = pdf_abruf(f, f"/materialablage/ordner/{gid}/bericht-{J - 1}.pdf", pfad)
        assert f"OG Berichtstadt {J - 1}" in _flach(seiten[0])
        # CSV: Spalten laut bericht.CSV_SPALTEN, eine Zeile je Prüfung und Aussonderung des Jahres (berichtigte Originale
        # nicht), Formelschutz, Mängel (ohne Spalte „kritischer Mangel“), Berichtigung von, Prüfer nur mit Haken.
        from app.material.services import bericht as dienst
        r = f.get(f"/materialablage/export/{gid}-pruefungen-{J}.csv")
        assert r.status_code == 200 and r.mimetype == "text/csv", r.status_code
        cd = r.headers["Content-Disposition"]
        assert cd.startswith("attachment") and re.search(rf"Pruefungen_OG Berichtstadt_{J}_\d{{4}}-\d{{2}}-\d{{2}}_\d{{4}}\.csv", cd), cd
        kopf, zeilen = csv_lesen(r.data)
        assert kopf == list(dienst.CSV_SPALTEN) and "kritischer Mangel" not in kopf, kopf
        assert len(zeilen) == 7 and sum(1 for z in zeilen if z["Art"] == "Aussonderungsprotokoll") == 2, [z["Art"] for z in zeilen]
        assert all(z["Prüfer"] == "" and z["Urkundennummer"] == "" for z in zeilen)
        ber = protokoll_zeile(app, o["ber"])
        orig = protokoll_zeile(app, o["pid_alt"])
        z_ber = [z for z in zeilen if z["Protokoll-ID"] == ber["protocol_id"]]
        assert len(z_ber) == 1 and z_ber[0]["Berichtigung von"] == orig["protocol_id"] and z_ber[0]["Seriennummer"] == "'=1+2", z_ber
        assert z_ber[0]["Bemerkung"] == "Platzhalter nachgetragen" and z_ber[0]["Prüfdurchgang"] == ""
        assert not any(z["Protokoll-ID"] == orig["protocol_id"] for z in zeilen)
        z_krit = [z for z in zeilen if z["Inventarnummer"] == a["krit"]["inventory_no"]][0]
        assert (z_krit["Ergebnis"], z_krit["Mängel"], z_krit["Prüfdurchgang"]) == \
            ("instandsetzen", "1", "Jahresprüfung Fahrzeug"), z_krit
        assert z_krit["Ordner"] == "OG Berichtstadt / Fahrzeug GW" and z_krit["Gliederung"] == "OG Berichtstadt"
        assert z_krit["Kategorie"] == "PSA gegen Absturz / Karabiner" and z_krit["DEMO"] == "nein"
        z_aus = [z for z in zeilen if z["Art"] == "Aussonderungsprotokoll" and z["Inventarnummer"] == a["verlust"]["inventory_no"]][0]
        assert z_aus["Ergebnis"] == "ausgesondert", z_aus
        assert z_aus["Grund"] == "Verlust" and z_aus["Mängel"] == "" and z_aus["Bemerkung"] == "Platzhalter weg"
        roh = r.data.decode("utf-8-sig")
        assert "1012-4711" not in roh and "pruefer" not in roh and ";wart;" not in roh
        # Mit Haken: beide Spalten gefüllt.
        r = f.get(f"/materialablage/export/{gid}-pruefungen-{J}-mit-pruefern.csv")
        assert re.search(rf"Pruefungen_OG Berichtstadt_{J}-mit-pruefern_\d{{4}}-\d{{2}}-\d{{2}}_\d{{4}}\.csv", r.headers["Content-Disposition"])
        kopf, zeilen = csv_lesen(r.data)
        assert {(z["Prüfer"], z["Urkundennummer"]) for z in zeilen} == {("pruefer", "1012-4711"), ("wart", "")}, zeilen
        # Vorjahr: nur die Eingangsprüfung.
        kopf, zeilen = csv_lesen(f.get(f"/materialablage/export/{gid}-pruefungen-{J - 1}.csv").data)
        assert len(zeilen) == 1 and zeilen[0]["Prüfart"] == "Eingangsprüfung" and zeilen[0]["Datum"] == f"15.06.{J - 1}"
    print("PDF und CSV bestanden.")


# Herkunft: test_material_bericht::test_kappung
def test_bericht_kappung():
    """Listen im PDF auf bericht.KAPPUNG Zeilen gekürzt – Seite (JSON) und CSV nicht."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, J = k["wart"], _heute().year
        gid, _ = gliederung(w, "OG Viel")
        lager = bericht_ordner(w, "Lager", gid)
        from app.material.services import bericht as dienst
        n = dienst.KAPPUNG + 100
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            with conn:
                conn.executemany(
                    "INSERT INTO mat_item (product_id, folder_id, serial_no, inventory_no, qr_token, created_at, updated_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    [(ids["hms"], lager, f"K-{i:04d}", f"M-9{i:06d}", f"tok{i:08d}x", f"{J}-01-02T00:00:00+00:00",
                      f"{J}-01-02T00:00:00+00:00") for i in range(n)])
        finally:
            conn.close()
        b = jahresbericht(w, gid)
        assert len(b["pruefungen"]["nicht_geprueft"]) == n and "gekappt" not in b["pruefungen"]
        pfad = os.path.join(tmp, "viel.pdf")
        r, seiten = pdf_abruf(w, f"/materialablage/ordner/{gid}/bericht-{J}.pdf", pfad)
        text = _flach(" ".join(seiten))
        assert "und 100 weitere Artikel" in text and f"höchstens {dienst.KAPPUNG} Zeilen je Liste" in text, text[-600:]
        assert text.count("M-9") == dienst.KAPPUNG, text.count("M-9")

        # Gesamtgrenze und Rückrufe (Sicherheitsprüfung B3): 30 laufende Rückrufe über alle 600 Artikel. Je Rückruf
        # höchstens KAPPUNG_RUECKRUF Inventarnummern, alle Listen zusammen höchstens KAPPUNG_GESAMT; die Zahlen bleiben
        # vollständig, die Seite (JSON) kürzt nicht. Laufzeit: früher ≈ 20 s und 63 Seiten bei 23 Rückrufen.
        rueckrufe = 30
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            with conn:
                conn.executemany("INSERT INTO mat_recall (product_id, title, created_at) VALUES (?,?,?)",
                                 [(ids["hms"], f"Platzhalter-Rückruf {i:02d}", f"{J}-01-03T00:00:00+00:00")
                                  for i in range(rueckrufe)])
        finally:
            conn.close()
        b = jahresbericht(w, gid)
        assert len(b["rueckrufe"]) == rueckrufe and all(len(r["artikel"]) == n and r["betroffen"] == n
                                                         for r in b["rueckrufe"]), [r["betroffen"] for r in b["rueckrufe"]]
        import time
        t0 = time.monotonic()
        r, seiten = pdf_abruf(w, f"/materialablage/ordner/{gid}/bericht-{J}.pdf", pfad)
        dauer = time.monotonic() - t0
        text = _flach(" ".join(seiten))
        assert text.count("M-9") <= dienst.KAPPUNG_GESAMT, text.count("M-9")
        assert text.count("M-9") == dienst.KAPPUNG_GESAMT, text.count("M-9")   # 500 + 20 Rückrufe × 50
        assert text.count("siehe Berichtsseite") >= rueckrufe, text.count("siehe Berichtsseite")
        assert f"{n} Artikel – Liste siehe Berichtsseite" in text, text[-800:]   # Rückrufe nach erschöpfter Grenze
        assert len(seiten) <= 60 and dauer < 60, (len(seiten), dauer)
        print(f"PDF mit {rueckrufe} Rückrufen: {len(seiten)} Seiten, {dauer:.1f} s")
    print("Kappung bestanden.")


# Herkunft: test_material_bericht::test_rueckruf_ausblick_kategorien
def test_bericht_rueckruf_ausblick_kategorien():
    """Ablaufprüfung V1, V3, V4: Ein laufender Rückruf, der erst nach dem Jahr angelegt wurde, steht nicht im Bericht des
    Jahres; ein Rückruf zu einem Produkt, das im Zweig nur ausgesonderte Artikel hat, und eine Kategorie nur mit
    Ausgesonderten fehlen; im Ausblick zählt eine überfällige Fälligkeit nur unter „jetzt“, nicht im laufenden Monat."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, heute = k["wart"], _heute()
        J = heute.year
        gid, _ = gliederung(w, "OG Ausblick")
        lager = bericht_ordner(w, "Lager", gid)
        a = neuer_artikel(w, ids["hms"], lager, serial_no="AB-0001")
        # Rückruf angelegt im laufenden Jahr: steht im Bericht J, nicht im Bericht J-1.
        sql_datei(tmp, "INSERT INTO mat_recall (product_id, title, created_at) VALUES (?,?,?)",
            (ids["hms"], "Platzhalter-Rückruf", f"{J}-02-01T00:00:00+00:00"))
        assert [r["titel"] for r in jahresbericht(w, gid, jahr=J)["rueckrufe"]] == ["Platzhalter-Rückruf"]
        assert jahresbericht(w, gid, jahr=J - 1)["rueckrufe"] == []
        # Überfällig seit dem Monatsersten bzw. seit 40 Tagen: nur „jetzt“, kein Monat zählt sie.
        for tage in (max(1, heute.day - 1), 40):
            faellig = (heute - timedelta(days=tage)).isoformat()
            sql_datei(tmp, "UPDATE mat_item SET next_due_on = ?, last_inspected_on = ? WHERE id = ?",
                (faellig, (heute - timedelta(days=400)).isoformat(), a["id"]))
            aus = jahresbericht(w, gid)["ausblick"]
            assert aus["jetzt"]["ueberfaellig"] == 1 and sum(m["faellig"] for m in aus["monate"]) == 0, (tage, aus)
        # Fällig später im laufenden Monat (oder im nächsten): genau einmal in den Monaten.
        spaeter = heute + timedelta(days=3)
        sql_datei(tmp, "UPDATE mat_item SET next_due_on = ? WHERE id = ?", (spaeter.isoformat(), a["id"]))
        aus = jahresbericht(w, gid)["ausblick"]
        assert sum(m["faellig"] for m in aus["monate"]) == 1 and aus["jetzt"]["ueberfaellig"] == 0, aus
        # Nur Ausgesonderte: Rückruf und Kategorie verschwinden.
        sql_datei(tmp, "UPDATE mat_item SET lock_state = 'ausgesondert' WHERE id = ?", (a["id"],))
        b = jahresbericht(w, gid)
        assert b["rueckrufe"] == [], b["rueckrufe"]
        kats = {x["name"]: x for x in b["bestand"]["kategorien"]}
        assert kats == {} and b["bestand"]["zaehlung"]["ausgesondert"] == 1, kats
    print("Rückrufe, Ausblick und Kategorien bestanden.")


# Herkunft: test_material_ohne_kritisch::test_jahresbericht_und_csv
def test_bericht_ohne_kritisch():
    """Jahresbericht (Schnittstelle, PDF) und CSV-Prüfungsliste ohne „kritisch“ – auch mit Mangel an einem Punkt, der die
    alte Markierung trägt."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        gid, _ = gliederung(w)
        a = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{_heute().year - 2}-01")
        pr = starten(p1, a["id"]).json["pruefung"]
        pk = punkte_von(pr)
        sql(app, "UPDATE mat_inspection_result SET is_critical = 1 WHERE inspection_id = ?", (pr["id"],))
        url = f"{API}/pruefungen/{pr['id']}/punkte"
        assert p1.put(f"{url}/{pk['Testpunkt Schnitt']}", json={"wert": "ja", "notiz": "Platzhalter"}).status_code == 200
        assert p1.post(f"{url}/{pk['Testpunkt Schnitt']}/foto", data={"file": (jpeg(), "m.jpg")}, headers=H,
                       content_type="multipart/form-data").status_code == 200
        assert p1.put(f"{url}/{pk['Testpunkt Messwert']}", json={"wert": "3"}).status_code == 200
        assert festschreiben(p1, pr["id"], ergebnis="instandsetzen").status_code == 200
        jahr = int(protokoll_zeile(app, pr["id"])["inspected_on"][:4])
        r = w.get(f"{API}/ordner/{gid}/bericht", query_string={"jahr": jahr})
        assert r.status_code == 200, r.get_json()
        p = r.json["bericht"]["pruefungen"]
        assert p["gesamt"] == 1 and p["mit_mangel"] == 1 and "kritisch" not in p, p
        r = w.get(f"/materialablage/ordner/{gid}/bericht-{jahr}.pdf")
        assert r.status_code == 200 and r.data.startswith(b"%PDF"), r.status_code
        pfad = os.path.join(tmp, "bericht.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        text = _flach(" ".join(pdf_seiten(pfad)))
        assert "mit Mangel" in text and "kritisch" not in text.lower(), text[:1500]
        r = w.get(f"/materialablage/export/{gid}-pruefungen-{jahr}.csv")
        assert r.status_code == 200 and r.mimetype == "text/csv", r.status_code
        kopf, zeilen = csv_lesen(r.data)
        assert "Mängel" in kopf and not any("kritisch" in s for s in kopf), kopf
        assert len(zeilen) == 1 and zeilen[0]["Mängel"] == "1", zeilen
        assert "kritisch" not in r.data.decode("utf-8-sig").lower()
    print("Jahresbericht und CSV ohne „kritisch“ bestanden.")


# Herkunft: test_material_bericht::test_oberflaeche
def test_bericht_fehlerseite():
    """Fehlerseite unter /materialablage (Browserprüfung P4-L1): Sie führt zur Material-Übersicht, nicht zur
    Strömipedia. Die Seite des Berichts selbst (Tab-Titel beim ersten Laden, Meldung mit Jahr-Auswahl nach einem
    gescheiterten ersten Aufruf, Sprungmarken mit festen ids, aufklappbare Rückruf-Artikel) und der Datumsfehler am
    Feld (Format oder ungültiger Tag, aria-invalid) laufen in test_mat_antrag_browser.py::test_browser (export_bericht)."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        r = k["wart"].get("/materialablage/ordner/999999/bericht")
        text = r.get_data(as_text=True)
        assert r.status_code == 404 and '<a href="/materialablage">Zur Übersicht der Materialablage</a>' in text and "Zur Strömipedia" not in text, text[-500:]
        r = k["wart"].get("/materialablage/gibt-es-nicht")
        assert r.status_code == 404 and "Zur Übersicht der Materialablage" in r.get_data(as_text=True)
    print("Fehlerseite bestanden.")


# --- 5. Überblick: Zählung je Ordner, Führungskraft nur lesend (Lieferung 4) --------------------------------------------


# Herkunft: test_material_ueberblick::test_zaehlung_je_ordner
def test_zaehlung_je_ordner():
    """Für jeden Ordner: Zahlen aus /ordner (Ordnerleiste) und /start (Übersicht) gegen eine Neuberechnung mit
    status.status je Artikel; Systemordner zählen bei ihrer Gliederung; jede Zahl führt zu genau so vielen Artikeln."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, p1, f = k["wart"], k["pruefer"], k["fuehrung"]
        h = _heute()

        def tag(n):
            return (h + timedelta(days=n)).isoformat()

        # Gliederung → Lager → Fahrzeug → Satz (drei Ebenen), daneben eine Halle und eine Gliederung in der
        # Gliederung (mit eigenen Systemordnern); dazu eine zweite, leere Gliederung.
        gid, system = gliederung(w, "OG Prüfstadt")
        lager = ordner_neu(w, gid, "Lager")
        fahrzeug = ordner_neu(w, lager, "Fahrzeug Eins", "fahrzeug")
        satz = ordner_neu(w, fahrzeug, "Satz Eins", "set")
        halle = ordner_neu(w, gid, "Halle")
        nord = ordner_neu(w, gid, "Ortsgruppe Nord", "gliederung")
        leer_gid, _ = gliederung(w, "OG Leerstadt")

        # Artikel in allen Zuständen.
        neuer_artikel(w, ids["hms"], satz)                                              # neu (Eingangsprüfung offen)
        bereit = neuer_artikel(w, ids["hms"], fahrzeug)
        zustand(app, bereit["id"], last_inspected_on=tag(-30), next_due_on=tag(200))     # einsatzbereit
        bald = neuer_artikel(w, ids["hms"], lager)
        zustand(app, bald["id"], last_inspected_on=tag(-300), next_due_on=tag(10))       # bald fällig
        ueber = neuer_artikel(w, ids["hms"], halle)
        zustand(app, ueber["id"], last_inspected_on=tag(-400), next_due_on=tag(-5))      # überfällig
        ohne_datum = neuer_artikel(w, ids["hms"], nord)
        zustand(app, ohne_datum["id"], last_inspected_on=tag(-400), next_due_on=None)    # überfällig, ohne Fälligkeit
        bereit_nord = neuer_artikel(w, ids["hms"], nord)
        zustand(app, bereit_nord["id"], last_inspected_on=tag(-20), next_due_on=tag(100))
        gesperrt = neuer_artikel(w, ids["hms"], satz)
        a = sperren(p1, gesperrt["id"])                                                   # gesperrt, Herkunft Satz
        assert a["folder_id"] == system["gesperrt"] and a["origin_folder_id"] == satz, a
        verloren = neuer_artikel(w, ids["hms"], nord)
        assert sperren(p1, verloren["id"], "verlust")["lock_state"] == "verloren"        # verloren → gesperrt
        alt = neuer_artikel(w, ids["gurt"], halle, manufactured_on=f"{h.year - 11}-01")
        assert alt["status"] == "lebensdauer", alt                                        # textil, Lebensende vorbei
        weg = neuer_artikel(w, ids["hms"], lager)
        sperren(p1, weg["id"], "verlust")  # seit Schritt 28: ohne Prüfung nur nach Verlust aussondern
        r = w.post(f"/api/material/artikel/{weg['id']}/aussondern", json={"grund": "irreparabel"})
        assert r.status_code == 200 and r.json["artikel"]["folder_id"] == system["ausgesondert"], r.get_json()

        with app.app_context():
            from app import db
            from app.material.services import status as st
            artikel = db.query("SELECT * FROM mat_item")
            stati = {i["id"]: st.status(i) for i in artikel}
        assert set(stati.values()) == set(st.STATUS), Counter(stati.values())

        baum = {o["id"]: o for o in f.get("/api/material/ordner").json["ordner"]}

        def zweig(fid):
            out, offen = set(), [fid]
            while offen:
                x = offen.pop()
                out.add(x)
                offen.extend(o["id"] for o in baum.values() if o["parent_id"] == x)
            return out

        def zaehlen(ordner_ids):
            z = Counter(stati[i["id"]] for i in artikel if i["folder_id"] in ordner_ids)
            return {s: z.get(s, 0) for s in st.STATUS}

        def naechste(ordner_ids):
            tage = [i["next_due_on"] for i in artikel if i["folder_id"] in ordner_ids and i["next_due_on"]
                    and stati[i["id"]] in ("einsatzbereit", "bald_faellig", "ueberfaellig")]
            return min(tage) if tage else None

        # Ordnerleiste und Bestand (/ordner): direkt, ganzer Zweig, Bestand ohne ausgesonderte.
        for fid, o in baum.items():
            assert o["direkt"] == zaehlen({fid}), (o["name"], o["direkt"])
            assert o["zaehlung"] == zaehlen(zweig(fid)), (o["name"], o["zaehlung"], zaehlen(zweig(fid)))
            assert o["bestand"] == sum(n for s, n in o["zaehlung"].items() if s != "ausgesondert"), o["name"]

        # Übersicht (/start): eine Zeile je Ordner außer den Systemordnern, dieselben Zahlen.
        start = f.get("/api/material/start").json
        zeilen = start["ordner_uebersicht"]
        assert {z["id"] for z in zeilen} == {fid for fid, o in baum.items() if not o["system_kind"]}
        for z in zeilen:
            assert z["zaehlung"] == baum[z["id"]]["zaehlung"] and z["bestand"] == baum[z["id"]]["bestand"], z["name"]
            assert z["naechste"] == naechste(zweig(z["id"])), (z["name"], z["naechste"])
            assert z["unterordner"] == sum(1 for o in baum.values() if o["parent_id"] == z["id"] and not o["system_kind"])
        # Baumreihenfolge: Oberordner zuerst, jeder Zweig am Stück und eine Ebene tiefer eingerückt.
        for n, z in enumerate(zeilen):
            if z["parent_id"] is None:
                assert z["tiefe"] == 0, z
            else:
                eltern = [x for x in zeilen[:n] if x["id"] == z["parent_id"]]
                assert eltern and eltern[0]["tiefe"] + 1 == z["tiefe"], z
            ende = n + 1
            while ende < len(zeilen) and zeilen[ende]["tiefe"] > z["tiefe"]:
                ende += 1
            assert {x["id"] for x in zeilen[n + 1:ende]} == {x for x in zweig(z["id"]) - {z["id"]}
                                                            if not baum[x]["system_kind"]}, z["name"]
        zeile = {z["id"]: z for z in zeilen}

        # Von Hand nachgezählt: Gesperrte und ausgesonderte zählen bei ihrer Gliederung, nicht im Herkunftsordner;
        # die Gliederung in der Gliederung zählt im Oberordner mit – einmal.
        g = zeile[gid]["zaehlung"]
        assert g == {"einsatzbereit": 2, "bald_faellig": 1, "ueberfaellig": 2, "neu": 1, "gesperrt": 2, "lebensdauer": 1,
                     "ausgesondert": 1}, g
        assert zeile[gid]["bestand"] == 9 and zeile[gid]["naechste"] == tag(-5)
        assert zeile[gid]["naechste_status"] == "ueberfaellig"
        assert zeile[satz]["zaehlung"]["gesperrt"] == 0 and zeile[satz]["bestand"] == 1 and zeile[satz]["naechste"] is None
        assert zeile[lager]["bestand"] == 3 and zeile[lager]["zaehlung"]["ausgesondert"] == 0
        assert zeile[lager]["naechste"] == tag(10) and zeile[lager]["naechste_status"] == "bald_faellig"
        assert zeile[fahrzeug]["naechste"] == tag(200) and zeile[fahrzeug]["naechste_status"] == "einsatzbereit"
        assert zeile[halle]["zaehlung"]["lebensdauer"] == 1 and zeile[halle]["naechste"] == tag(-5)
        assert zeile[nord]["zaehlung"] == {"einsatzbereit": 1, "bald_faellig": 0, "ueberfaellig": 1, "neu": 0, "gesperrt": 1,
                                           "lebensdauer": 0, "ausgesondert": 0}, zeile[nord]
        assert zeile[nord]["tiefe"] == 1 and zeile[nord]["naechste"] == tag(100)     # ohne Datum zählt nicht mit
        assert zeile[leer_gid]["bestand"] == 0 and zeile[leer_gid]["naechste"] is None
        assert [zeile[x]["tiefe"] for x in (gid, lager, fahrzeug, satz, halle, nord, leer_gid)] == [0, 1, 2, 3, 1, 1, 0]

        # Gesamtzahl = Summe der obersten Zeilen (nichts doppelt) = Zählung über alle Artikel.
        oben = [z for z in zeilen if z["parent_id"] is None]
        assert sum(z["bestand"] for z in oben) == start["bestand"] == 9
        assert {s: sum(z["zaehlung"][s] for z in oben) for s in st.STATUS} == start["zaehlung"] == zaehlen(set(baum))
        # Die alte Liste der Gliederungen bleibt (auch die innere) – die Übersicht nutzt sie nicht mehr.
        assert {o["id"] for o in start["gliederungen"]} == {gid, nord, leer_gid}

        # Jede Zahl führt zu genau diesen Artikeln (Prüfungen, nach Ordner und Status gefiltert).
        for z in zeilen:
            for s in ("ueberfaellig", "neu", "bald_faellig", "gesperrt", "lebensdauer"):
                r = f.get("/api/material/faellig", query_string={"ordner": z["id"], "status": s, "pro_seite": 1})
                assert r.status_code == 200 and r.json["gesamt"] == z["zaehlung"][s], (z["name"], s, r.get_json())
            r = f.get("/api/material/faellig", query_string={"ordner": z["id"]})
            assert r.json["gesamt"] == sum(z["zaehlung"][s] for s in ("ueberfaellig", "lebensdauer", "neu", "bald_faellig"))
            assert r.json["ordner"]["id"] == z["id"] and r.json["ordner"]["pfad"][-1]["name"] == z["name"]
        # „Fällig“ umfasst Lebensdauer erreicht – wie das rote Abzeichen der Ordnerleiste. „Als Nächstes zu prüfen“ zeigt
        # dazu die gesperrten, nach Dringlichkeit: gesperrt, überfällig (ohne Fälligkeit zuerst), Lebensdauer erreicht,
        # bald fällig, neu (Maßnahmenplan 08.12.2026, Phase 3, F25 – vorher ohne gesperrte, neu vor bald fällig).
        assert start["faellig_gesamt"] == 2 + 2 + 1 + 1 + 1
        assert [x["status"] for x in start["naechste"]] == ["gesperrt", "gesperrt", "ueberfaellig", "ueberfaellig",
                                                          "lebensdauer", "bald_faellig", "neu"], start["naechste"]
        assert [x["id"] for x in start["naechste"]][2:4] == [ohne_datum["id"], ueber["id"]], start["naechste"]
    print("Zählung je Ordner bestanden.")


# Herkunft der Konstanten: test_material_ueberblick (zu test_fuehrungskraft_nur_lesen).
# Ausdrücklich erlaubt – mit Begründung und der Antwort, die die Führungskraft dort bekommt.
AUSNAHMEN_SCHREIBEN = {
    # Die Prüfseite ist für jeden, auch ohne Anmeldung; sie speichert nichts (ohne Datei: 400).
    ("POST", "material_api.pruefen"): 400,
    # Die eigene Unterschrift entfernen darf jeder – es sind seine Daten (hier ist keine da).
    ("DELETE", "material_api.unterschrift_entfernen"): 200,
    # Eine Meldung löscht nur ihr Melder; die des Materialwarts bleibt (403 aus dem Dienst, nicht aus der Rolle).
    ("DELETE", "material_api.meldung_loeschen"): 403,
    # Phase 3 · L1: Einen Mangel melden darf jeder mit Leserecht (das sperrt) – ohne Beschreibung 400, nichts geändert.
    ("POST", "material_api.artikel_mangel"): 400,
    # Die eigene Einstellung „Erinnerungen zu meiner PSA“ – ohne „an“ 400.
    ("PUT", "material_api.psa_mails"): 400,
    # Den eigenen offenen Änderungsantrag zieht jeder mit Modulzugang zurück (Entscheidung vom 21.10.2026) – ein fremder
    # oder unbekannter ist 404, nichts geändert.
    ("POST", "material_api.antrag_zurueckziehen"): 404,
    # Seit dem 24.10.2026 entscheiden die Materialwarte des Ordners (Prüfung im Dienst): ein unbekannter Antrag ist für
    # jedes Konto mit Modulzugang 404 wie unbekannt, nichts geändert.
    ("POST", "material_api.antrag_bestaetigen"): 404,
    ("POST", "material_api.antrag_ablehnen"): 404,
    # Phase 4 · L1: Eine Mailfehler-Zeile außerhalb der eigenen Sicht (hier: keine Sicht) ist 404 wie unbekannt.
    ("POST", "material_api.mailfehler_erledigt"): 404,
}
# Ebenso nach dem Pfad (Phase 2, für die Routen der Pakete B, C, D): Die globale Suche und der QR-Steckbrief stehen
# jedem mit Modulzugang offen – ohne Bestätigung antworten sie 400 und schreiben nichts.
AUSNAHMEN_SCHREIBEN_PFAD = {
    ("POST", "/api/material/globalsuche"): 400,
    ("POST", "/api/material/globalsuche/qr"): 400,
}
# Lesen: was nicht 200 liefert, und warum.
AUSNAHMEN_LESEN = {
    "material.qr_ziel": 302,                       # /m/<token> leitet zum Artikel weiter
    "material.artikel_neu": 403,                   # Artikel anlegen nur, wer irgendwo verwaltet (Phase 2)
    "material.bestandsimport": 403,                # Bestandsimport nur, wer den Zielordner verwaltet (Phase 2 · L3)
    "material.nacharbeit_csv": 403,                # ebenso die Nacharbeit als CSV
    "material.meine_psa_artikel": 404,             # „Meine PSA“: der Führungskraft ist nichts zugeordnet (Phase 3 · L1)
    "material.setprotokoll": 404,                  # Set-Protokoll (Schritt 27): die Kennung 999999 gibt es nicht
    # Formular-Pool (Schritt 38): Die Seite „Prüfformulare“, ihr Baum, der Dialog „Zuweisen“ und die Folgen eines
    # Verschiebens sind nur für die Material-Verwaltung (Entscheidung O6); Formularseiten liest jeder.
    "material.formulare_seite": 403,
    # Lebensdauer nach Nutzung (Schritt 41): Seite und Wertetabelle nur für die Material-Verwaltung, die Vorschau der
    # Startklasse nur, wer den Ordner verwaltet.
    "material.lebensdauer_seite": 403,
    "material_api.lebensdauer_lesen": 403,
    "material_api.startklasse_vorschau": 403,
    "material_api.formular_pool": 403,
    "material_api.formular_pool_kandidaten": 403,
    "material_api.formular_pool_folgen": 403,
}
# Werkzeuge der Katalogpflege (Katalogaustausch, Lieferung 4) sind nur für die Material-Verwaltung; den Katalog selbst
# liest die Führungskraft über /kategorien und /produkte. Ebenso der Probelauf der Erinnerungsmails (Phase 2 · L2); die
# Seitenwahl für die Prüfanleitung aus dem Wiki (Phase 2 · L3) gibt es seit dem 04.11.2026 nicht mehr.
NUR_KATALOGPFLEGE = ("/api/material/katalog/", "/api/material/erinnerungen/")
# Phase 2: Freigaben eines Ordners oder Kontos, die Nutzersuche und das Protokoll der globalen Suche liest nur, wer
# verwaltet (bzw. die Verwaltung) – die Führungskraft bekommt 403. „Meine Freigaben“ liest jeder Angemeldete. Ebenso
# die Nacharbeit eines Bestandsimports (Phase 2 · L3).
NUR_VERWALTER_LESEN = re.compile(r"^/api/material/(ordner/<int:fid>/freigaben|ordner/<int:fid>/nacharbeit|freigaben|nutzer"
                                 r"|globalsuche/protokoll|mailfehler"         # mailfehler: „Weitere anzeigen“ (P4-L1)
                                 r"|artikel/<int:iid>/kandidaten|ordner/<int:fid>/kandidaten"  # Auswahl (P4-L2b)
                                 r"|durchgaenge/<int:rid>/kandidaten"  # „Artikel aufnehmen“ (29.11.2026): wer ausnehmen darf
                                 # Recherche per Claude API (21.11.2026): nur die Material-Verwaltung
                                 r"|meldungen/<int:mid>/recherche|meldungen/<int:mid>/recherche/dateien/<int:n>"
                                 # … und im Produktdialog (22.11.2026)
                                 r"|recherche|recherche/<int:lid>|recherche/<int:lid>/dateien/<int:n>)$")
# Abfrageparameter, ohne die eine Route nichts zu lesen hätte (400).
ABFRAGE = {
    "material_api.formulare": lambda e: {"formular": e["pf"]},
    "material_api.artikel_vorschlag": lambda e: {"product_id": e[("produkte", "pid")], "folder_id": e[("ordner", "fid")]},
    "material_api.artikelnummer_pruefen": lambda e: {"nr": "GA-100"},
}


# Herkunft: test_material_ueberblick::test_fuehrungskraft_nur_lesen
def test_fuehrungskraft_nur_lesen():
    """Alle schreibenden Routen der Material-Blueprints liefern der Führungskraft 403 (nicht von der CSRF-Wache),
    alle lesenden 200 – und am Ende hat sich in keiner Tabelle des Moduls etwas geändert."""
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        formulare = pruef_formulare(k["katalog"], ids)
        pool = k["katalog"].get(f"/api/material/formulare/{formulare['spezifisch']}").json["formular"]["formular_id"]
        kp, w, p1, f = k["katalog"], k["wart"], k["pruefer"], k["fuehrung"]
        h = _heute()
        # Katalog: Produkt mit Bild und Herstellerdokument.
        r = kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H,
                    content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        bild = r.json["produkt"]["bild"]
        r = kp.post(f"/api/material/produkte/{ids['gurt']}/dokumente", headers=H, content_type="multipart/form-data",
                    data={"kind": "gebrauchsanleitung", "file": (io.BytesIO(PDF), "anleitung.pdf")})
        assert r.status_code == 201, r.get_json()
        did = r.json["dokument_id"]
        # Bestand: Gliederung mit Lager, zwei Artikel.
        gid, _ = gliederung(w)
        lager = ordner_neu(w, gid, "Lager")
        a1 = neuer_artikel(w, ids["hms"], lager)
        a2 = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{h.year - 1}-01")
        # Ein Durchgang über das Lager mit einer festgeschriebenen Prüfung samt Anhang – abgeschlossen, mit Sammelprotokoll.
        rid = w.post("/api/material/durchgaenge", json={"folder_id": lager, "titel": "Jahresprüfung Test"}).json["durchgang"]["id"]
        fest = starten(p1, a1["id"], durchgang_id=rid).json["pruefung"]["id"]
        r = p1.post(f"/api/material/pruefungen/{fest}/anhaenge", headers=H, content_type="multipart/form-data",
                    data={"file": [(jpeg(), "foto.jpg")], "art": "foto", "titel": "Testfoto", "im_protokoll": "nein"})
        assert r.status_code == 201, r.get_json()
        aid = r.json["anhang"]["id"]
        assert festschreiben(p1, fest, ergebnis="einsatzbereit").status_code == 200
        assert w.post(f"/api/material/durchgaenge/{rid}/abschliessen", json={}).status_code == 200
        # Ein Entwurf des Prüfers (reserviert den zweiten Artikel) mit seinen Prüfpunkten.
        pr = starten(p1, a2["id"]).json["pruefung"]
        entwurf, punkt = pr["id"], pr["punkte"][0]["id"]
        # Eine Meldung des Materialwarts und ein Rückruf am Produkt (direkt in die Tabelle aus Schemaschritt 7). Die
        # Meldung nennt das Lager – seit Phase 2 liest sie nur, wer ihren Ordner sieht (rechte.darf_meldung).
        r = w.post("/api/material/meldungen", json={"manufacturer": "Meldewerk", "model": "Gurt Omega", "folder_id": lager},
                   headers=H)
        assert r.status_code == 201, r.get_json()
        mid = r.json["meldung"]["id"]
        with app.app_context():
            from app import db
            ruid = db.execute("INSERT INTO mat_recall (product_id, title, created_at) VALUES (?, ?, ?)",
                              (ids["hms"], "Testrückruf", db.now()))
        token = a1["qr_adresse"].rsplit("/", 1)[1]
        with app.app_context():
            from app import db
            # Eine Freigabe (Phase 2) – die des Materialwarts an der Gliederung, nicht die eigene der Führungskraft.
            freigabe = db.query("SELECT id FROM mat_folder_grant WHERE folder_id = ? AND user_id = ? AND permission = "
                                "'verwalten'", (gid, k["wart_id"]), one=True)["id"]
        kennungen = {
            "kid": ids["gurte"], "did": did, "iid": a1["id"], "mid": mid, "aid": aid, "ruid": ruid, "anid": 999999, "token": token,
            "jahr": h.year,                                 # Jahresbericht (P4-L1): bericht-<jahr>.pdf, -pruefungen-<jahr>.csv
            "n": 1,                                         # Datei einer Recherche (21.11.2026)
            "lid": 999999,                                  # Lauf der Recherche im Produktdialog (22.11.2026)
            "gid": freigabe, "mfid": 999999, "sid": 999999,      # Set-Protokoll (Schritt 27)
            "uid": k["wart_id"],                            # „Rechte ändern“ je Person (02.11.2026)
            "art": "web", "dateiname": bild.rsplit("/", 1)[1], "filename": "material.js",
            ("produkte", "pid"): ids["gurt"], ("produkt", "pid"): ids["gurt"],
            ("pruefungen", "pid"): entwurf, ("pruefung", "pid"): fest, ("punkte", "rid"): punkt,
            ("ordner", "fid"): gid, ("formulare", "fid"): formulare["spezifisch"], ("formular", "fid"): formulare["spezifisch"],
            "pf": pool,                                     # Formular im Pool (Schritt 38)
            ("durchgaenge", "rid"): rid, ("durchgang", "rid"): rid,
            ("export", "fid"): gid,                         # CSV und Protokoll-ZIP je Ordner
            ("import", "kennung"): "0" * 32,                # Katalogimport im Hintergrund (24.10.2026)
        }

        darf = f.get("/api/material/start").json["darf"]
        assert darf["lesen"] and not (darf["verwalten"] or darf["pruefen"] or darf["katalog"]), darf
        regeln = [r for r in app.url_map.iter_rules() if r.endpoint.split(".")[0] in ("material", "material_api")]
        vorher = _stand(app)

        # a) Schreiben: 403 – mit der Meldung der Rechteprüfung, nicht der CSRF-Wache (X-Requested-With, JSON).
        geprueft = 0
        for regel in regeln:
            for methode in sorted(regel.methods & SCHREIBEN):
                url = _url(regel, kennungen)
                if regel.endpoint in MULTIPART:
                    r = f.open(url, method=methode, headers=H, content_type="multipart/form-data",
                               data={"file": (jpeg(), "x.jpg"), "titel": "x"})
                else:
                    r = f.open(url, method=methode, headers=H, json={})
                fehler = (r.get_json(silent=True) or {}).get("error", "")
                soll = AUSNAHMEN_SCHREIBEN.get((methode, regel.endpoint),
                                               AUSNAHMEN_SCHREIBEN_PFAD.get((methode, regel.rule), 403))
                assert r.status_code == soll, (methode, url, r.status_code, fehler)
                if r.status_code == 403:
                    assert fehler and "X-Requested-With" not in fehler and "fremder Seite" not in fehler, (methode, url, fehler)
                geprueft += 1
        assert geprueft >= 56, geprueft                    # so viele waren es in Lieferung 4
        # Auch die eigene Unterschrift hinterlegen darf sie nicht – sie schreibt nichts fest und sondert nichts aus.
        r = f.put("/api/material/unterschrift", json={"bild": "data:image/png;base64,AAAA"})
        assert r.status_code == 403 and "Materialwarte und Prüfer" in r.json["error"], r.get_json()
        # Eine Urkundennummer eintragen auch nicht – das geht nur mit dem Häkchen „Prüfer“ (Lieferung 5).
        assert any(x.rule == "/api/material/urkundennummer" and "PUT" in x.methods for x in regeln)
        r = f.put("/api/material/urkundennummer", json={"urkundennummer": "1012-0001"})
        assert r.status_code == 403 and "Häkchen" in r.json["error"], r.get_json()
        assert _stand(app) == vorher, "Die Führungskraft hat etwas verändert."

        # b) Lesen: jede Seite und jede Schnittstelle des Moduls.
        gelesen = 0
        for regel in regeln:
            if "GET" not in regel.methods:
                continue
            url = _url(regel, kennungen)
            r = f.get(url, query_string=ABFRAGE[regel.endpoint](kennungen) if regel.endpoint in ABFRAGE else None)
            soll = (403 if url.startswith(NUR_KATALOGPFLEGE) or NUR_VERWALTER_LESEN.match(regel.rule)
                    else AUSNAHMEN_LESEN.get(regel.endpoint, 200))
            assert r.status_code == soll, (url, r.status_code, r.get_json(silent=True) or r.data[:200])
            gelesen += 1
        assert gelesen >= 42, gelesen                      # so viele waren es in Lieferung 4
        r = f.get(f"/m/{token}")
        assert r.headers["Location"].endswith(f"/materialablage/artikel/{a1['id']}"), r.headers["Location"]
        # Die Produktmeldungen liest sie – alle, aber ohne Knöpfe zum Abarbeiten.
        r = f.get("/api/material/meldungen")
        assert r.json["alle"] and not r.json["bearbeiten"] and [m["id"] for m in r.json["meldungen"]] == [mid], r.get_json()
        assert f.get(f"/api/material/meldungen/{mid}").json["meldung"]["model"] == "Gurt Omega"
        # Fremde Entwürfe, festgeschriebene Protokolle und Sammelprotokolle sieht sie auch.
        assert f.get(f"/api/material/pruefungen/{entwurf}").json["pruefung"]["entwurf"]
        assert f.get(f"/materialablage/pruefung/{fest}/pdf").mimetype == "application/pdf"
        assert f.get(f"/materialablage/durchgang/{rid}/sammelprotokoll").mimetype == "application/pdf"
        assert _stand(app) == vorher
    print("Führungskraft nur lesend bestanden.")


# --- 6. Gliederung aus „Fälligkeiten je Ordner“ ausblenden (Schritt 40) -------------------------------------------------


# Herkunft: test_material_uebersicht_aus::test_migration_frisch
def test_migration_frisch():
    with tempfile.TemporaryDirectory() as tmp:
        make_app(tmp)
        from app.material import models
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == endversion()
        spalte = [r for r in conn.execute("PRAGMA table_info(mat_folder)") if r[1] == "overview_off"]
        assert spalte and spalte[0][2] == "INTEGER" and spalte[0][3] == 1 and spalte[0][4] == "0", spalte
        conn.execute("INSERT INTO mat_folder (name, kind, created_at, updated_at) VALUES ('Platzhalter', 'gliederung', "
                     "'2026-11-10', '2026-11-10')")
        assert conn.execute("SELECT overview_off FROM mat_folder").fetchone()[0] == 0
        try:
            conn.execute("UPDATE mat_folder SET overview_off = 2")
            raise AssertionError("CHECK fehlt")
        except sqlite3.IntegrityError:
            pass
        conn.rollback()
        schema = conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
        models._schritt_40(conn)                                                    # zweiter Lauf ändert nichts
        conn.commit()
        assert conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall() == schema
        conn.close()
    print("Migration frisch bestanden.")


# Herkunft: test_material_uebersicht_aus::test_migration_39_40
def test_migration_39_40():
    if sqlite3.sqlite_version_info < (3, 35):
        print("Migration 39 → 40 übersprungen – SQLite ohne DROP COLUMN.")
        return
    with tempfile.TemporaryDirectory() as tmp:
        # Altbestand: zwei Gliederungen, Unterordner mit „Erinnerungsmails aus“, ein Artikel.
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w = k["wart"]
        gid, _ = gliederung(w, "OG Platzhalter")
        gliederung(w, "Platzhalter Zwei")
        lager = ordner_neu(w, gid, "Lager")
        assert w.put(f"{API}/ordner/{lager}", json={"reminders_off": True}).status_code == 200
        neuer_artikel(w, ids["hms"], lager)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        conn.execute("ALTER TABLE mat_folder DROP COLUMN overview_off")
        conn.execute("UPDATE mat_meta SET wert = '39' WHERE schluessel = 'schema_version'")
        conn.commit()
        tabellen = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'mat_%' "
                                               "ORDER BY name")]
        spalten = {t: [r[1] for r in conn.execute(f"PRAGMA table_info({t})")] for t in tabellen}
        vorher = {t: conn.execute(f"SELECT * FROM {t} ORDER BY 1").fetchall() for t in tabellen}
        conn.close()

        make_app(tmp)                                                               # Start: Schritt 40
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == endversion()
        for t in tabellen:
            nachher = conn.execute(f"SELECT {', '.join(spalten[t])} FROM {t} ORDER BY 1").fetchall()
            if t == "mat_meta":
                nachher = [z for z in nachher if z[0] != "schema_version"]
                vorher[t] = [z for z in vorher[t] if z[0] != "schema_version"]
            assert nachher == vorher[t], t
        assert conn.execute("SELECT COUNT(*), SUM(overview_off) FROM mat_folder").fetchone() == (len(vorher["mat_folder"]), 0)
        schema = conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
        conn.close()
        make_app(tmp)                                                               # zweiter Start: nichts zu tun
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall() == schema
        conn.close()
    print("Migration 39 → 40 bestanden.")


# Herkunft: test_material_uebersicht_aus::test_ausblenden
def test_ausblenden():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        adm, w = k["adm"], k["wart"]
        echt, _ = gliederung(w, "OG Platzhalter")
        nord = ordner_neu(w, echt, "Ortsgruppe Nord", "gliederung")
        privat, system = gliederung(w, "Platzhalter Privat")
        lager = ordner_neu(w, privat, "Lager")
        regal = ordner_neu(w, lager, "Regal")
        neuer_artikel(w, ids["hms"], echt)
        neuer_artikel(w, ids["hms"], regal)
        neuer_artikel(w, ids["hms"], lager)

        vorher = start_daten(w)
        assert {privat, lager, regal} <= {z["id"] for z in vorher["ordner_uebersicht"]}
        assert vorher["ordner_ausgeblendet"] == []
        baum_vorher = w.get(f"{API}/ordner").json["ordner"]

        # Rechte und Eingaben: lesen 403, unter der obersten Ebene 400, Systemordner 409, Unsinn 400.
        assert uebersicht_schalten(k["fuehrung"], privat, True).status_code == 403
        for fid in (lager, nord):
            r = uebersicht_schalten(w, fid, True)
            assert r.status_code == 400 and "nur an Gliederungen der obersten Ebene" in r.json["error"], r.get_json()
        assert uebersicht_schalten(w, system["gesperrt"], True).status_code == 409
        r = uebersicht_schalten(w, privat, "vielleicht")
        assert r.status_code == 400 and "Nicht in „Fälligkeiten je Ordner“ zeigen" in r.json["error"], r.get_json()
        r = w.post(f"{API}/ordner", json={"name": "Keller", "kind": "standort", "parent_id": privat, "overview_off": True})
        assert r.status_code == 400, r.get_json()
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_folder WHERE overview_off = 1")[0]["n"] == 0

        # Ausblenden durch den Materialwart der Gliederung: Journal mit Beschriftung.
        r = uebersicht_schalten(w, privat, True)
        assert r.status_code == 200 and r.json["ordner"]["overview_off"] is True, r.get_json()
        assert w.get(f"{API}/ordner/{privat}").json["ordner"]["overview_off"] is True
        assert w.get(f"{API}/ordner/{lager}").json["ordner"]["overview_off"] is False
        assert ordner_journal(app, privat)[-1] == ({"overview_off": 0}, {"overview_off": 1})
        with app.app_context():
            from app.material.services import beschriftung
            assert beschriftung.FELD["overview_off"] == "In „Fälligkeiten je Ordner“ ausgeblendet"
            assert beschriftung.wert_text(1, "overview_off") == "ja"

        # Übersicht ohne den Zweig, die Gliederung unter der Tabelle; alle übrigen Zahlen gleich.
        nachher = start_daten(w)
        assert [z["id"] for z in nachher["ordner_uebersicht"]] == [z["id"] for z in vorher["ordner_uebersicht"]
                                                                    if z["id"] not in (privat, lager, regal)]
        assert nachher["ordner_ausgeblendet"] == [{"id": privat, "name": "Platzhalter Privat", "nur_pfad": False}]
        for feld in ("zaehlung", "bestand", "naechste", "faellig_gesamt"):
            assert nachher[feld] == vorher[feld], feld
        assert [o["id"] for o in nachher["gliederungen"]] == [o["id"] for o in vorher["gliederungen"]]
        baum = w.get(f"{API}/ordner").json["ordner"]
        assert [{x: o.get(x) for x in ("id", "zaehlung", "bestand")} for o in baum] == \
               [{x: o.get(x) for x in ("id", "zaehlung", "bestand")} for o in baum_vorher]
        assert w.get(f"{API}/ordner/{privat}").status_code == 200

        # Wer nur „Lager“ sieht, hat die Gliederung als Pfad-Knoten: ebenfalls nicht in der Tabelle, ohne Link darunter.
        sub, sub_id = konto_mit_namen(app, adm, "lager@example.org")
        freigeben(adm, lager, sub_id, "lesen")
        d = start_daten(sub)
        assert d["ordner_uebersicht"] == [] and d["bestand"] == 2, d
        assert d["ordner_ausgeblendet"] == [{"id": privat, "name": "Platzhalter Privat", "nur_pfad": True}]

        # Wieder zeigen, wieder ausblenden; „null“ gilt wie „nein“.
        assert uebersicht_schalten(w, privat, None).status_code == 200
        assert privat in {z["id"] for z in start_daten(w)["ordner_uebersicht"]}
        assert uebersicht_schalten(w, privat, "ja").status_code == 200

        # Andere Felder ändern lässt den Schalter stehen.
        assert w.put(f"{API}/ordner/{privat}", json={"name": "Platzhalter Privat neu"}).status_code == 200
        assert w.get(f"{API}/ordner/{privat}").json["ordner"]["overview_off"] is True

        # Verschieben unter eine andere Gliederung setzt ihn zurück (mit Journal), zurück nach oben bleibt er aus.
        r = adm.post(f"{API}/ordner/{privat}/verschieben", json={"parent_id": echt})
        assert r.status_code == 200 and r.json["ordner"]["overview_off"] is False, r.get_json()
        assert ordner_journal(app, privat)[-1] == ({"overview_off": 1}, {"overview_off": 0})
        d = start_daten(w)
        assert privat in {z["id"] for z in d["ordner_uebersicht"]} and d["ordner_ausgeblendet"] == []
        assert adm.post(f"{API}/ordner/{privat}/verschieben", json={"parent_id": None}).status_code == 200
        assert w.get(f"{API}/ordner/{privat}").json["ordner"]["overview_off"] is False

        # Eine neue Gliederung der obersten Ebene darf gleich ausgeblendet angelegt werden (nur die Verwaltung legt sie an).
        r = adm.post(f"{API}/ordner", json={"name": "Platzhalter Drei", "kind": "gliederung", "overview_off": True})
        assert r.status_code == 201 and r.json["ordner"]["overview_off"] is True, r.get_json()
        assert start_daten(adm)["ordner_ausgeblendet"] == [{"id": r.json["ordner"]["id"], "name": "Platzhalter Drei",
                                                       "nur_pfad": False}]
    print("Schalter, Übersicht und Verschieben bestanden.")


# Herkunft: test_material_uebersicht_aus::test_wettlauf_bearbeiten_verschieben
def test_wettlauf_bearbeiten_verschieben():
    """Prüfung Ablauf R1, Befund 1: Zwischen der Prüfung „nur oberste Ebene“ und dem UPDATE darf kein anderes Konto
    die Gliederung unter eine andere schieben – sonst stünde dort overview_off = 1 und jedes weitere Bearbeiten
    scheiterte. Einschub genau in diesem Fenster: ein Schreibversuch über eine zweite Verbindung findet die Sperre."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        katalog_grund(k["adm"])
        adm, w = k["adm"], k["wart"]
        echt, _ = gliederung(w, "OG Platzhalter")
        privat, _ = gliederung(w, "Platzhalter Privat")
        from app.material.services import bestand
        orig, erlebt = bestand._uebersicht_pruefen, []

        def einschub(werte, parent_id):
            orig(werte, parent_id)
            fremd = sqlite3.connect(os.path.join(tmp, "stroemis.db"), timeout=0)
            try:
                fremd.execute("UPDATE mat_folder SET parent_id = ? WHERE id = ?", (echt, privat))
                fremd.commit()
                erlebt.append("verschoben")
            except sqlite3.OperationalError as e:
                erlebt.append(str(e))
            finally:
                fremd.close()

        bestand._uebersicht_pruefen = einschub
        try:
            r = uebersicht_schalten(w, privat, True)
        finally:
            bestand._uebersicht_pruefen = orig
        assert r.status_code == 200, r.get_json()
        assert erlebt == ["database is locked"], erlebt
        assert [dict(z) for z in zeilen(app, "SELECT parent_id, overview_off FROM mat_folder WHERE id = ?", (privat,))] == \
               [{"parent_id": None, "overview_off": 1}]
        # Das Verschieben danach setzt zurück, Bearbeiten geht weiter.
        assert adm.post(f"{API}/ordner/{privat}/verschieben", json={"parent_id": echt}).status_code == 200
        r = w.put(f"{API}/ordner/{privat}", json={"name": "Platzhalter Privat neu"})
        assert r.status_code == 200 and r.json["ordner"]["overview_off"] is False, r.get_json()
    print("Wettlauf Bearbeiten gegen Verschieben bestanden.")


if __name__ == "__main__":
    test_csv()
    test_export_rechte()
    test_zip()
    test_dateiname_ascii()
    test_lebenslauf_jeder_abruf_frisch()
    test_bericht_zahlen()
    test_bericht_rechte_und_eingaben()
    test_bericht_pdf_und_csv()
    test_bericht_kappung()
    test_bericht_rueckruf_ausblick_kategorien()
    test_bericht_ohne_kritisch()
    test_bericht_fehlerseite()
    test_zaehlung_je_ordner()
    test_fuehrungskraft_nur_lesen()
    test_migration_frisch()
    test_migration_39_40()
    test_ausblenden()
    test_wettlauf_bearbeiten_verschieben()
    print("Alle Tests von Export, Jahresbericht und Überblick bestanden.")
