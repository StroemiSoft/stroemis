"""Herstellerdokumente, Anleitung in der Strömipedia und die entfernte Prüfanleitung (app/material/services/dokablage.py,
anleitung.py, app/anleitung.py; Ablage über katalog.py und importer.py):  python tests/test_mat_dokumente.py  oder
pytest tests/test_mat_dokumente.py

Funktion „dokumente“ des Plans „Tests der Materialablage nach Funktion umbauen“. Eine Dokumentdatei heißt nach ihrem
Inhalt (<SHA-256><Endung> unter media/material/dok) und gehört allen Dokumenten mit diesem Inhalt; entfernt wird sie erst,
wenn kein Dokument sie mehr nennt (Schritt 18, Entscheidung vom 22.10.2026) – beim Hochladen, als Variante, beim Löschen,
mit neuen Versionen, im Katalogimport, beim Zusammenführen des Altbestands, im Wettlauf mit dem Löschen und beim Aufräumen.
Die Materialablage verlinkt ihre Anleitung in der Strömipedia nur für Konten, die die Zielseite lesen dürfen, und nur
freigegebene Seiten (Wunsch vom 28.10.2026, Entscheidung vom 01.11.2026); das Willkommen kommt je Konto genau einmal. Die
Prüfanleitung aus der Strömipedia am Prüfformular gibt es seit dem 04.11.2026 nicht mehr (Route 404, kein Feld, keine
Spalte).
Bis Dezember 2026 standen diese Prüfungen in test_material_dokumente.py (Schritt 18), test_material_anleitung.py
(Verweise, Willkommen), test_material_wiki.py (Prüfanleitung entfernt) und test_module_anleitung.py
(test_materialablage_wie_vorher); die Herkunft steht an jedem Test. Was diese Dateien als Quelltext prüften, steht als
Verhalten in test_mat_antrag_browser.py (Abschnitt „Anleitung in der Strömipedia“: Willkommen, „i“ an den Überschriften,
„Mehr dazu“) bzw. als echte Quelltext-Regel in test_regeln_quelltext.py (Themen in beiden Sprachen, kein Rest der
Prüfanleitung und des Hinweiskastens, Journal-Beschriftung „wiki“). Die Hilfen stehen in mat_welt.py; die Welt der
Dokumenttests (Konten und Grundkatalog) wird je Prozess einmal gebaut und je Test kopiert (mat_welt.dok_welt).

  1. Eine Datei für alle Dokumente gleichen Inhalts.
  2. Neue Version und die Protokollregel.
  3. Katalogimport: eine Datei für mehrere Produkte, Probelauf, Rollback.
  4. Schritt 18: Altbestand zusammenführen (Start, Kommandozeile, Medien nicht erreichbar).
  5. Wettlauf Löschen gegen Ablegen (Befund 1 der Prüfung vom 22.10.2026).
  6. Aufräumen: Dateien ohne Zeile, alte Zwischendateien (Befunde 2 und 3).
  7. Anleitung: Kennungen der Überschriften, Tabelle gegen den Artikel.
  8. Anleitung: Auflösung mit den Rechten der Strömipedia, kein Umlenken, „Echtheit prüfen“.
  9. Willkommen genau einmal je Konto, nach dem Hinweis „Entwicklungsserver“.
  10. Prüfanleitung aus der Strömipedia entfernt: Routen, Formular, Prüfung, Katalog, Spalte.
Alle Namen, Inhalte, Seiten und Konten sind Platzhalter."""
import io
import json
import logging
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (DOK_PDF_A, DOK_PDF_B, DOK_PDF_C, H, PDF, PRUEFANLEITUNG_TITEL, LogStufen, _konten,  # noqa: E402
                      abschluss, anleitung_artikel, anleitung_artikel_freigeben, anleitung_verweise, anmelden,
                      antwort_ok, bis_schritt, datei_aelter, dok_altbestand, dok_dateien, dok_hoch, dok_import_produkt,
                      dok_katalog_zip, dok_ordner, dok_produkt_neu, dok_sha, dok_welt, dokument_anlegen, endversion,
                      festschreiben, gliederung, import_abwarten, katalog_grund, make_app, meta_wert, neuer_artikel,
                      neues_konto, pdf_seiten, protokoll_zeile, pruef_formulare, pruefanleitung_aufbau, starten,
                      stroemis_name, umgebung, wiki_freigeben, wiki_seite, willkommen_zahl, zeilen)

# Eine KOPIE einer Datenbank auf Stand 7 für den Pfad 7 → 18 – nur, wenn angegeben; die Quelle bleibt unberührt.
KOPIE_STAND_7 = os.environ.get("MATERIAL_KOPIE_STAND_7") or ""

PDF_A, PDF_B, PDF_C = DOK_PDF_A, DOK_PDF_B, DOK_PDF_C


# --- 1. Eine Datei für alle Dokumente gleichen Inhalts ------------------------------------------------------------------

# Herkunft: test_material_dokumente::test_gemeinsame_datei
def test_gemeinsame_datei():
    """Dasselbe PDF an zwei Produkten: zwei Zeilen, eine Datei mit Inhaltsnamen. Eine Variante nennt dieselbe Datei
    (keine Kopie mehr). Löschen eines Produkts lässt die Datei stehen, solange ein anderes sie nennt; mit der letzten
    Zeile verschwindet sie. Ein zweites Hochladen desselben Inhalts lässt keine Zwischendatei zurück."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = dok_welt(tmp)
        kp = k["katalog"]
        name_a = dok_sha(PDF_A) + ".pdf"
        d1, j1 = dokument_anlegen(kp, ids["gurt"], PDF_A)
        assert j1["datei"] == f"/media/material/dok/{name_a}" and j1["sha256"] == dok_sha(PDF_A) and j1["size"] == len(PDF_A)
        assert dok_dateien(tmp) == {name_a}
        d2, j2 = dokument_anlegen(kp, ids["hms"], PDF_A, name="Anleitung Kopie.PDF", kind="datenblatt")
        assert j2["datei"] == j1["datei"] and d2 != d1
        assert dok_dateien(tmp) == {name_a}
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_product_document WHERE file_path = ?", (name_a,))[0]["n"] == 2
        # Ein zweiter Inhalt: zweite Datei.
        d3, j3 = dokument_anlegen(kp, ids["gurt"], PDF_B, name="konf.pdf", kind="konformitaetserklaerung")
        assert dok_dateien(tmp) == {name_a, dok_sha(PDF_B) + ".pdf"}
        # Variante mit Dokumenten: dieselbe Datei, keine Kopie.
        r = kp.post(f"/api/material/produkte/{ids['gurt']}/variante",
                    json={"category_id": ids["gurte"], "manufacturer": "Testwerk", "model": "Gurt Alpha", "article_no": "GA-101",
                          "material_kind": "textil", "lifetime_years": 10, "description": "Variante", "dokumente": [d1, d3]})
        assert r.status_code == 201, r.get_json()
        variante = r.json["produkt"]["id"]
        assert dok_dateien(tmp) == {name_a, dok_sha(PDF_B) + ".pdf"}
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_product_document WHERE file_path = ?", (name_a,))[0]["n"] == 3
        # Auslieferung unter dem neuen Namen – mit Zugang zum Modul.
        gliederung(k["adm"], "OG Zugang")
        assert k["fuehrung"].get(j1["datei"]).status_code == 200
        assert k["fuehrung"].get("/media/material/dok/" + "0" * 64 + ".pdf").status_code == 404
        # Produkt hms weg: seine Zeile weg, die Datei bleibt (Gurt und Variante nennen sie).
        assert kp.delete(f"/api/material/produkte/{ids['hms']}", headers=H).status_code == 200
        assert dok_dateien(tmp) == {name_a, dok_sha(PDF_B) + ".pdf"}
        assert kp.delete(f"/api/material/produkte/{variante}", headers=H).status_code == 200
        assert dok_dateien(tmp) == {name_a, dok_sha(PDF_B) + ".pdf"}
        # Mit dem letzten Produkt verschwinden beide Dateien.
        assert kp.delete(f"/api/material/produkte/{ids['gurt']}", headers=H).status_code == 200
        assert dok_dateien(tmp) == set()
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_product_document")[0]["n"] == 0
        # Ein Dokument, dessen Datenbankzeile scheitert, lässt eine schon vorhandene Datei stehen: Hochladen an ein
        # Produkt, das es nicht mehr gibt (404 nach der Prüfung des Ziels – vor dem Ablegen), und an ein
        # vorhandenes mit einem Inhalt, der schon da ist.
        dokument_anlegen(kp, dok_produkt_neu(kp, ids), PDF_C)
        assert dok_dateien(tmp) == {dok_sha(PDF_C) + ".pdf"}
        r = dok_hoch(kp, "/api/material/produkte/999999/dokumente", PDF_C, "x.pdf", kind="datenblatt")
        assert r.status_code == 404
        assert dok_dateien(tmp) == {dok_sha(PDF_C) + ".pdf"}
    print("Gemeinsame-Datei-Test bestanden.")


# --- 2. Neue Version und die Protokollregel -----------------------------------------------------------------------------

# Herkunft: test_material_dokumente::test_version_und_protokoll
def test_version_und_protokoll():
    """Eine neue Version an Produkt A lässt die alte Datei liegen – auch Produkt B nennt sie. Ein Dokument, das ein
    festgeschriebenes Protokoll nennt, verliert seine Zeile nicht (Kategorie nicht löschbar, 409) und damit auch nicht
    seine Datei; ein anderes Produkt mit derselben Datei darf trotzdem weg, die Datei bleibt."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = dok_welt(tmp)
        kp, w, p1 = k["katalog"], k["wart"], k["pruefer"]
        pruef_formulare(kp, ids)
        name_a, name_b, name_c = (dok_sha(x) + ".pdf" for x in (PDF_A, PDF_B, PDF_C))
        d1, _ = dokument_anlegen(kp, ids["gurt"], PDF_A)
        dokument_anlegen(kp, ids["hms"], PDF_A)
        r = dok_hoch(kp, f"/api/material/dokumente/{d1}/version", PDF_B, "anleitung-2.pdf", version="2", valid_from="2025-01-01")
        assert r.status_code == 201, r.get_json()
        assert dok_dateien(tmp) == {name_a, name_b}
        # hms weg: name_a bleibt (die alte Version am Gurt nennt sie), name_b auch.
        assert kp.delete(f"/api/material/produkte/{ids['hms']}", headers=H).status_code == 200
        assert dok_dateien(tmp) == {name_a, name_b}

        # Protokollregel: Pflegehinweis (Datei C) an einer eigenen Kategorie ohne Formular; ihrem Produkt ist ein
        # Formular zugewiesen und es wird geprüft – das Protokoll nennt das geerbte Dokument. Ein zweites Produkt (Gurt)
        # hat dieselbe Datei als Datenblatt.
        r = kp.post("/api/material/kategorien", json={"name": "Pflegekategorie", "parent_id": ids["psa"],
                                                     "default_material_kind": "metall_hardware"})
        assert r.status_code == 201, r.get_json()
        pflege = r.json["kategorie"]["id"]
        r = dok_hoch(kp, f"/api/material/kategorien/{pflege}/dokumente", PDF_C, "pflege.pdf", kind="pflegehinweis",
                 title="Pflegehinweis", valid_from="2024-01-01")
        assert r.status_code == 201, r.get_json()
        kdok = r.json["dokument_id"]
        dokument_anlegen(kp, ids["gurt"], PDF_C, name="blatt.pdf", kind="datenblatt")
        assert dok_dateien(tmp) == {name_a, name_b, name_c}
        hms2 = dok_produkt_neu(kp, dict(ids, karabiner=pflege), "HB-8")
        # Das Formular steht im Pool der Oberkategorie (seit Schritt 38) – sonst hielte es die Pflegekategorie selbst.
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["psa"], "titel": "Spezifisch", "punkte": [
            {"text": "Testpunkt Verschluss", "art": "yesno", "soll": "ja"}]})
        assert r.status_code == 201, r.get_json()
        assert kp.post(f"/api/material/formulare/{r.json['formular']['id']}/aktivieren", json={}).status_code == 200
        assert kp.put(f"/api/material/formular-pool/{r.json['formular']['formular_id']}/zuweisung",
                      json={"kategorien": [], "produkte": [hms2]}).status_code == 200
        gid, _ = gliederung(w)
        a = neuer_artikel(w, hms2, gid, serial_no="K-1")
        r = starten(p1, a["id"])
        assert r.status_code in (200, 201), r.get_json()
        pr = r.json["pruefung"]
        assert abschluss(p1, pr["id"], ergebnis="einsatzbereit").status_code == 200
        fest = p1.get(f"/api/material/pruefungen/{pr['id']}").json["pruefung"]
        assert kdok in [d["id"] for d in fest["dokumente"]], fest["dokumente"]     # das Protokoll nennt das Dokument
        # Das Produkt aus der Kategorie ziehen – dann hätte sie keine Produkte mehr und wäre löschbar, wenn nicht das
        # Protokoll wäre.
        r = kp.put(f"/api/material/produkte/{hms2}", json={"category_id": ids["karabiner"]})
        assert r.status_code == 200, r.get_json()
        r = kp.delete(f"/api/material/kategorien/{pflege}", headers=H)
        assert r.status_code == 409 and "Prüfprotokollen" in r.json["error"], r.get_json()
        assert dok_dateien(tmp) == {name_a, name_b, name_c}
        # Der Gurt mit dem Datenblatt gleicher Datei darf weg – die Datei bleibt beim Pflegehinweis.
        assert kp.delete(f"/api/material/produkte/{ids['gurt']}", headers=H).status_code == 200
        assert dok_dateien(tmp) == {name_c}
        assert zeilen(app, "SELECT id FROM mat_product_document WHERE file_path = ?", (name_c,)) == [{"id": kdok}]
        assert k["fuehrung"].get(f"/media/material/dok/{name_c}").status_code == 200
    print("Versions- und Protokolltest bestanden.")


# --- 3. Katalogimport ---------------------------------------------------------------------------------------------------

# Herkunft: test_material_dokumente::test_import
def test_katalogimport():
    """Format 2: ein PDF für drei Produkte → eine Datei, drei Zeilen; ein Verweis auf einen Inhalt, der hier schon liegt,
    legt nichts Neues ab. Der Probelauf lässt keine Datei zurück. Ein später Fehler im zweiten Durchgang (Rollback) lässt
    keine neue Datei zurück und keine vorhandene verschwinden – auch nicht die, deren Inhalt der Import noch einmal
    brachte."""
    from app.material.services import importer
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = dok_welt(tmp)
        kp = k["katalog"]
        name_a, name_b, name_c = (dok_sha(x) + ".pdf" for x in (PDF_A, PDF_B, PDF_C))
        dokument_anlegen(kp, ids["gurt"], PDF_A)                       # vorhanden vor dem Import
        assert dok_dateien(tmp) == {name_a}
        pfad_b, pfad_a = f"dateien/dokumente/{name_b}", f"dateien/dokumente/{name_a}"
        roh = dok_katalog_zip([dok_import_produkt(1, pfad_b), dok_import_produkt(2, pfad_b),
                               dok_import_produkt(3, pfad_b), dok_import_produkt(4, pfad_a)],
                              {pfad_b: PDF_B, pfad_a: PDF_A})

        def importieren(roh, trocken):
            r = dok_hoch(kp, "/api/material/katalog/import", roh, "katalog.zip", trocken="1" if trocken else "0")
            return import_abwarten(kp, r)["bericht"]

        ber = importieren(roh, True)
        assert ber["trocken"] and not ber["fehler"] and ber["dokumente"]["neu"] == 4, ber
        assert dok_dateien(tmp) == {name_a}
        ber = importieren(roh, False)
        assert ber["gespeichert"] and not ber["fehler"] and ber["dokumente"]["neu"] == 4, ber
        assert dok_dateien(tmp) == {name_a, name_b}
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_product_document WHERE file_path = ?", (name_b,))[0]["n"] == 3
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_product_document WHERE file_path = ?", (name_a,))[0]["n"] == 2
        # Noch einmal derselbe Import: nichts Neues, keine Datei mehr.
        ber = importieren(roh, False)
        assert not ber["fehler"] and ber["dokumente"]["neu"] == 0, ber
        assert dok_dateien(tmp) == {name_a, name_b}

        # Rollback: Drei weitere Produkte mit Datei C und eines mit Datei A (liegt schon da); im zweiten Durchgang
        # (nicht beim Planen) scheitert der Formularteil. Danach: keine Datei C, A und B unverändert, Zeilen wie vorher.
        vorher = zeilen(app, "SELECT id, product_id, file_path FROM mat_product_document ORDER BY id")
        pfad_c = f"dateien/dokumente/{name_c}"
        roh2 = dok_katalog_zip([dok_import_produkt(5, pfad_c), dok_import_produkt(6, pfad_c),
                                dok_import_produkt(7, pfad_c), dok_import_produkt(8, pfad_a)],
                               {pfad_c: PDF_C, pfad_a: PDF_A})
        echt = importer._formulare

        def kaputt(liste, lauf):
            if not lauf.planen:
                raise RuntimeError("Testfehler nach dem Ablegen")
            return echt(liste, lauf)

        importer._formulare = kaputt
        try:
            with app.test_request_context():
                try:
                    importer.datei_importieren(io.BytesIO(roh2), trocken=False, quelle="test")
                    raise AssertionError("Der Testfehler kam nicht durch")
                except RuntimeError as exc:
                    assert "Testfehler" in str(exc)
        finally:
            importer._formulare = echt
        assert dok_dateien(tmp) == {name_a, name_b}
        assert zeilen(app, "SELECT id, product_id, file_path FROM mat_product_document ORDER BY id") == vorher
        # Ohne den Fehler geht derselbe Import durch – C kommt genau einmal dazu.
        ber = importieren(roh2, False)
        assert ber["gespeichert"] and ber["dokumente"]["neu"] == 4, ber
        assert dok_dateien(tmp) == {name_a, name_b, name_c}
    print("Importtest bestanden.")


# --- 4. Schritt 18: Altbestand zusammenführen ---------------------------------------------------------------------------

# Herkunft: test_material_dokumente::test_migration_18
def test_migration_18():
    """17 → 18 auf einem Datenordner mit Altbestand: drei Kopien eines PDF unter Zufallsnamen (Prüfsumme leer, falsch,
    richtig), ein zweites PDF mit falscher Prüfsumme, eine Zeile ohne Datei. Danach: eine Datei je Inhalt, alle Zeilen
    umgeschrieben (Prüfsumme und Größe aus der Datei), die Zeile ohne Datei unverändert und im Log; zweiter Lauf ohne
    Änderung. Medien beim Start nicht erreichbar: nichts geändert, Kennzeichen bleibt offen, der nächste Start holt es
    nach; Kommandozeile mit --probe und echt."""
    from app.material.services import dokablage
    log = LogStufen()
    logging.getLogger("app.material.services.dokablage").addHandler(log)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app17 = bis_schritt(17)(make_app, tmp)
            adm = anmelden(app17, "admin@example.org", "geheim123")
            ids = katalog_grund(adm)
            namen = dok_altbestand(tmp, app17, ids["gurt"])
            assert meta_wert(tmp, "schema_version") == "17" and meta_wert(tmp, "dok_inhalt") is None
            assert dok_dateien(tmp) == set(namen[:4])
            name_a, name_b = dok_sha(PDF_A) + ".pdf", dok_sha(PDF_B) + ".pdf"

            app = make_app(tmp)
            assert meta_wert(tmp, "schema_version") == endversion() and meta_wert(tmp, "dok_inhalt") == "1"
            assert dok_dateien(tmp) == {name_a, name_b}
            docs = zeilen(app, "SELECT title, file_path, sha256, size, url FROM mat_product_document ORDER BY id")
            assert [(d["file_path"], d["sha256"], d["size"]) for d in docs[:3]] == [(name_a, dok_sha(PDF_A), len(PDF_A))] * 3, docs
            assert (docs[3]["file_path"], docs[3]["sha256"], docs[3]["size"]) == (name_b, dok_sha(PDF_B), len(PDF_B)), docs
            assert (docs[4]["file_path"], docs[4]["sha256"], docs[4]["size"]) == (namen[4], "", 0), docs
            assert docs[5]["url"] and docs[5]["file_path"] is None
            warnungen = [m for lvl, m in log.zeilen if lvl >= logging.WARNING]
            assert any(namen[4] in m and "fehlt" in m for m in warnungen), log.zeilen
            assert any("Schritt 18" in m and "4 Dateien → 2" in m for lvl, m in log.zeilen if lvl == logging.INFO), log.zeilen
            index = zeilen(app, "SELECT name FROM sqlite_master WHERE type = 'index' AND name = 'idx_mat_document_file'")
            assert index, "Index aus Schritt 18 fehlt"
            # Zweiter Lauf: nichts zu tun – weder beim Start noch von Hand.
            log.zeilen.clear()
            make_app(tmp)
            assert dok_dateien(tmp) == {name_a, name_b} and not log.zeilen, log.zeilen
            assert zeilen(app, "SELECT title, file_path, sha256, size, url FROM mat_product_document ORDER BY id") == docs
            conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
            try:
                b = dokablage.zusammenfuehren(conn, dok_ordner(tmp))
                assert (b["umbenannt"], b["zusammengefuehrt"], b["berichtigt"], b["umgeschrieben"]) == (0, 0, 0, 0), b
                assert [f["name"] for f in b["fehlend"]] == [namen[4]] and b["dateien_vorher"] == b["dateien_nachher"] == 2
                b = dokablage.zusammenfuehren(conn, dok_ordner(tmp), nur_wenn_offen=True)
                assert b["erledigt"]
            finally:
                conn.close()
            # Die neuen Dateien werden ausgeliefert und mit derselben Prüfsumme exportiert.
            kp = anmelden(app, "admin@example.org", "geheim123")
            assert kp.get(f"/media/material/dok/{name_a}").status_code == 200
            r = kp.get("/api/material/katalog/export")
            with zipfile.ZipFile(io.BytesIO(r.get_data())) as z:
                assert f"dateien/dokumente/{name_a}" in z.namelist() and f"dateien/dokumente/{name_b}" in z.namelist()
            print("Migration 17 → 18 bestanden.")

        # Medien beim Start nicht erreichbar: nichts Destruktives, Kennzeichen bleibt „0“, Warnung; später nachgeholt.
        with tempfile.TemporaryDirectory() as tmp:
            app17 = bis_schritt(17)(make_app, tmp)
            adm = anmelden(app17, "admin@example.org", "geheim123")
            ids = katalog_grund(adm)
            namen = dok_altbestand(tmp, app17, ids["gurt"])
            beiseite = os.path.join(tmp, "dok-beiseite")
            os.rename(dok_ordner(tmp), beiseite)
            log.zeilen.clear()
            app = make_app(tmp)
            assert meta_wert(tmp, "schema_version") == endversion() and meta_wert(tmp, "dok_inhalt") == "0"
            assert any("nicht erreichbar" in m for lvl, m in log.zeilen if lvl == logging.WARNING), log.zeilen
            assert not os.path.exists(dok_ordner(tmp))
            docs = zeilen(app, "SELECT file_path FROM mat_product_document WHERE file_path IS NOT NULL ORDER BY id")
            assert [d["file_path"] for d in docs] == namen
            # Kommandozeile ohne Medien: Bericht und Exit 2, nichts angelegt.
            r = app.test_cli_runner().invoke(args=["material", "dok-zusammenfuehren", "--probe"])
            assert r.exit_code == 2 and "nicht erreichbar" in r.output, r.output
            assert not os.path.exists(dok_ordner(tmp))
            os.rename(beiseite, dok_ordner(tmp))
            # --probe: rechnet, ändert nichts.
            r = app.test_cli_runner().invoke(args=["material", "dok-zusammenfuehren", "--probe"])
            assert r.exit_code == 1 and "Probelauf" in r.output and "Dateien vorher: 4" in r.output, r.output
            assert "Dateien nachher: 2" in r.output and "Umbenannt: 2, Dubletten zusammengeführt: 2" in r.output, r.output
            assert "ACHTUNG Datei fehlt: " + namen[4] in r.output, r.output
            assert dok_dateien(tmp) == set(namen[:4]) and meta_wert(tmp, "dok_inhalt") == "0"
            # Echt: zusammengeführt, Kennzeichen gesetzt; der nächste Start tut nichts mehr.
            r = app.test_cli_runner().invoke(args=["material", "dok-zusammenfuehren"])
            assert r.exit_code == 1 and "Zusammengeführt." in r.output and "Zeilen umgeschrieben: 4" in r.output, r.output
            assert dok_dateien(tmp) == {dok_sha(PDF_A) + ".pdf", dok_sha(PDF_B) + ".pdf"} and meta_wert(tmp, "dok_inhalt") == "1"
            log.zeilen.clear()
            make_app(tmp)
            assert not log.zeilen, log.zeilen
            print("Migration 18 ohne erreichbare Medien bestanden.")

        if KOPIE_STAND_7:
            with tempfile.TemporaryDirectory() as tmp:
                shutil.copyfile(KOPIE_STAND_7, os.path.join(tmp, "stroemis.db"))
                log.zeilen.clear()
                make_app(tmp)
                assert meta_wert(tmp, "schema_version") == endversion()
                mit_datei = zeilen(make_app(tmp), "SELECT COUNT(*) AS n FROM mat_product_document WHERE file_path IS NOT NULL")
                # Die Kopie bringt keine Medien mit: Mit Dokumentdateien bleibt das Kennzeichen offen (Warnung), ohne ist
                # es gesetzt.
                assert meta_wert(tmp, "dok_inhalt") == ("0" if mit_datei[0]["n"] else "1"), (mit_datei, log.zeilen)
            print("Migration 7 → 18 aus der Kopie bestanden.")
        else:
            print("Migration 7 → 18 übersprungen (MATERIAL_KOPIE_STAND_7 nicht gesetzt).")
    finally:
        logging.getLogger("app.material.services.dokablage").removeHandler(log)
    print("Migration 18 bestanden.")


# --- 5. Wettlauf Löschen gegen Ablegen (Befund 1 der Prüfung vom 22.10.2026) --------------------------------------------

# Herkunft: test_material_dokumente::test_wettlauf_loeschen_ablegen
def test_wettlauf_loeschen_ablegen():
    """Produkt Gurt hat Datei F. Während jemand denselben Inhalt an ein anderes Produkt bringt – Datei geschrieben,
    Zeile noch nicht –, löscht ein anderer Arbeitsprozess das letzte Produkt mit F (_datei_freigeben). Nachher muss
    jede Zeile mit file_path ihre Datei haben. Der „andere Prozess“ ist ein Haken an der Stelle außerhalb der
    Schreibsperre: beim Hochladen nach _datei_schreiben (die Zwischendatei liegt, eingeordnet wird erst in der
    Transaktion), beim Import nach dem Ablegen der Dateien vor dem zweiten Durchgang (dort legt _Lauf.ablegen unter
    der Sperre aus dem Archiv nach). Variante: Fehlt die Datei des Quelldokuments beim Kopieren, 409 und kein neues
    Produkt (_datei_sichern) – vorher wäre eine Zeile ohne Datei entstanden."""
    from app.material.services import importer, katalog
    pdf_x, pdf_y = PDF + b"%wettlauf-x", PDF + b"%wettlauf-y"
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = dok_welt(tmp)
        kp = k["katalog"]
        name_x = dok_sha(pdf_x) + ".pdf"
        dokument_anlegen(kp, ids["gurt"], pdf_x)
        echt = katalog._datei_schreiben
        zustand = {"n": 0}

        def haken(file_storage):
            out = echt(file_storage)
            zustand["n"] += 1
            if zustand["n"] == 1:
                katalog.produkt_loeschen(ids["gurt"])          # „gleichzeitig“: der andere Arbeitsprozess
                assert not os.path.isfile(os.path.join(dok_ordner(tmp), name_x)), "Freigeben hat F nicht entfernt"
            return out

        katalog._datei_schreiben = haken
        try:
            did, _ = dokument_anlegen(kp, ids["hms"], pdf_x)
        finally:
            katalog._datei_schreiben = echt
        z = zeilen(app, "SELECT id FROM mat_product_document WHERE file_path = ?", (name_x,))
        assert [r["id"] for r in z] == [did] and dok_dateien(tmp) == {name_x}, (z, dok_dateien(tmp))
        assert kp.get(f"/media/material/dok/{name_x}").status_code == 200
        print("Wettlauf Hochladen gegen Löschen bestanden.")

        # Import: Inhalt Y liegt schon (Produkt HMS); die Lieferung nennt ihn für zwei Produkte. Nach dem Ablegen
        # (zweiter Aufruf – eine Ablage je Fundstelle) löscht jemand HMS, die Datei ist weg; der zweite Durchgang
        # legt sie nach.
        name_y = dok_sha(pdf_y) + ".pdf"
        dokument_anlegen(kp, ids["hms"], pdf_y)
        echt = importer._ablegen
        zustand = {"n": 0}

        def haken_import(archiv, eintrag):
            out = echt(archiv, eintrag)
            zustand["n"] += 1
            if zustand["n"] == 2:
                katalog.produkt_loeschen(ids["hms"])
                assert not os.path.isfile(os.path.join(dok_ordner(tmp), name_y))
            return out

        importer._ablegen = haken_import
        try:
            roh = dok_katalog_zip([dok_import_produkt(n, f"dateien/dokumente/{name_y}") for n in (1, 2)],
                                  {f"dateien/dokumente/{name_y}": pdf_y}, komprimiert=False)
            r = dok_hoch(kp, "/api/material/katalog/import", roh, "katalog.zip", trocken="0")
            b = import_abwarten(kp, r)["bericht"]          # der Lauf (im Hintergrund) braucht den Haken noch
        finally:
            importer._ablegen = echt
        assert b["gespeichert"] and not b["fehler"], b
        assert b["dokumente"] == {"neu": 2, "neue_version": 0, "unveraendert": 0}, b
        z = zeilen(app, "SELECT id FROM mat_product_document WHERE file_path = ?", (name_y,))
        # Mit HMS ging auch sein Dokument X (das letzte mit dieser Datei) – richtig so; Y hat der Import nachgelegt.
        assert len(z) == 2 and zustand["n"] == 3 and dok_dateien(tmp) == {name_y}, (z, zustand, dok_dateien(tmp))
        print("Wettlauf Import gegen Löschen bestanden.")

        # Variante: Produkt IW-1 hat die Zeile mit Y; die Datei ist weg (wie nach einem Freigeben zwischen dem Lesen
        # der Dokumente und der Transaktion, oder ein Altbestand ohne Datei) → 409, kein neues Produkt.
        iw1 = zeilen(app, "SELECT id FROM mat_product WHERE article_no = 'IW-1'")[0]["id"]
        dok = zeilen(app, "SELECT id FROM mat_product_document WHERE product_id = ?", (iw1,))[0]["id"]
        os.rename(os.path.join(dok_ordner(tmp), name_y), os.path.join(tmp, "beiseite.pdf"))
        r = kp.post(f"/api/material/produkte/{iw1}/variante", json={
            "category_id": ids["karabiner"], "manufacturer": "Importwerk", "model": "Modell 1", "article_no": "IW-1V",
            "material_kind": "metall_hardware", "interval_months": 12, "dokumente": [dok]}, headers=H)
        assert r.status_code == 409 and "liegt nicht mehr" in r.json["error"], r.get_json()
        assert not zeilen(app, "SELECT id FROM mat_product WHERE article_no = 'IW-1V'")
        os.rename(os.path.join(tmp, "beiseite.pdf"), os.path.join(dok_ordner(tmp), name_y))
        r = kp.post(f"/api/material/produkte/{iw1}/variante", json={
            "category_id": ids["karabiner"], "manufacturer": "Importwerk", "model": "Modell 1", "article_no": "IW-1V",
            "material_kind": "metall_hardware", "interval_months": 12, "dokumente": [dok]}, headers=H)
        assert r.status_code == 201, r.get_json()
        assert len(zeilen(app, "SELECT id FROM mat_product_document WHERE file_path = ?", (name_y,))) == 3
        # Am Ende: jede Zeile mit Datei hat ihre Datei, keine Zwischendatei.
        for d in zeilen(app, "SELECT file_path FROM mat_product_document WHERE file_path IS NOT NULL"):
            assert os.path.isfile(os.path.join(dok_ordner(tmp), d["file_path"])), d
        assert dok_dateien(tmp) == {name_y}
    print("Wettlauf-Test bestanden.")


# --- 6. Aufräumen: Dateien ohne Zeile, alte Zwischendateien (Befunde 2 und 3) -------------------------------------------

# Herkunft: test_material_dokumente::test_aufraeumen
def test_aufraeumen():
    """Nach der Zusammenführung bricht der Prozess zwischen Commit und Entfernen der alten Namen ab (nachgestellt:
    die alten Namen liegen wieder als Dubletten da). Dazu eine fremde Datei ohne Zeile, eine alte und eine junge
    Zwischendatei vom Hochladen und ein alter Kopierrest. Der nächste Start (Kennzeichen schon „1“) entfernt die
    Dubletten und die alten Zwischendateien, lässt die fremde Datei und die junge Zwischendatei liegen und sagt es im
    Log; die Kommandozeile zählt es im Bericht (--probe rechnet nur). Der Kopier-Rückfall in _verweisen lässt keine
    Zwischendatei zurück."""
    from app.material.services import dokablage
    log = LogStufen()
    logging.getLogger("app.material.services.dokablage").addHandler(log)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app17 = bis_schritt(17)(make_app, tmp)
            adm = anmelden(app17, "admin@example.org", "geheim123")
            ids = katalog_grund(adm)
            namen = dok_altbestand(tmp, app17, ids["gurt"])
            ordner = dok_ordner(tmp)
            app = make_app(tmp)
            name_a, name_b = dok_sha(PDF_A) + ".pdf", dok_sha(PDF_B) + ".pdf"
            assert meta_wert(tmp, "dok_inhalt") == "1" and dok_dateien(tmp) == {name_a, name_b}
            # Abbruch nach dem Commit: die alten Namen liegen noch (harte Verweise wie vor dem Entfernen).
            for n in namen[:3]:
                os.link(os.path.join(ordner, name_a), os.path.join(ordner, n))
            os.link(os.path.join(ordner, name_b), os.path.join(ordner, namen[3]))
            fremd = os.path.join(ordner, "fremd.pdf")              # kein Inhalt einer Zeile – bleibt
            with open(fremd, "wb") as fh:
                fh.write(PDF_C)
            reste = {".neu-" + "a" * 20 + ".pdf": 2, "." + name_a + ".teil": 3, ".neu-" + "b" * 20 + ".pdf": 0}
            for n, tage in reste.items():
                with open(os.path.join(ordner, n), "wb") as fh:
                    fh.write(b"%PDF-rest")
                datei_aelter(os.path.join(ordner, n), tage)
            log.zeilen.clear()
            make_app(tmp)
            rest = sorted(os.listdir(ordner))
            assert rest == sorted([".neu-" + "b" * 20 + ".pdf", name_a, name_b, "fremd.pdf"]), rest
            info = [m for lvl, m in log.zeilen if lvl == logging.INFO]
            warn = [m for lvl, m in log.zeilen if lvl == logging.WARNING]
            assert any("4 Dateien ohne Zeile entfernt" in m and "2 Zwischendateien" in m for m in info), log.zeilen
            assert any("1 Dateien ohne Zeile" in m and "bleiben liegen" in m for m in warn), log.zeilen
            assert not any("Schritt 18" in m for m in info), "die Zusammenführung selbst darf nicht noch einmal laufen"
            # Noch ein Start: nichts mehr zu melden außer der fremden Datei.
            log.zeilen.clear()
            make_app(tmp)
            assert [lvl for lvl, m in log.zeilen] == [logging.WARNING] and "1 Dateien ohne Zeile" in log.zeilen[0][1]
            # Kommandozeile: dieselbe Lage noch einmal hergestellt, --probe zählt, echt räumt.
            os.link(os.path.join(ordner, name_a), os.path.join(ordner, namen[0]))
            with open(os.path.join(ordner, ".neu-" + "c" * 20 + ".pdf"), "wb") as fh:
                fh.write(b"%PDF-rest")
            datei_aelter(os.path.join(ordner, ".neu-" + "c" * 20 + ".pdf"), 2)
            r = app.test_cli_runner().invoke(args=["material", "dok-zusammenfuehren", "--probe"])
            assert r.exit_code == 1 and "Dateien vorher: 4 (" in r.output, r.output   # Zwischendateien zählen nicht
            assert "Dateien ohne Zeile: 1 (0.0 MB) – bleiben liegen; zu entfernen, weil der Inhalt unter seinem " \
                   "Inhaltsnamen liegt: 1" in r.output and "Zwischendateien älter als ein Tag zu entfernen: 1" in r.output, r.output
            assert "Dateien nachher: 3 (" in r.output, r.output
            assert os.path.isfile(os.path.join(ordner, namen[0]))
            r = app.test_cli_runner().invoke(args=["material", "dok-zusammenfuehren"])
            assert r.exit_code == 1 and "entfernt, weil der Inhalt unter seinem Inhaltsnamen liegt: 1" in r.output, r.output
            assert "Zwischendateien älter als ein Tag entfernt: 1" in r.output and "Dateien nachher: 3 (" in r.output, r.output
            assert sorted(os.listdir(ordner)) == sorted([".neu-" + "b" * 20 + ".pdf", name_a, name_b, "fremd.pdf"])
            # Kopier-Rückfall ohne harte Verweise: Zwischendatei mit Punkt davor, nachher weg.
            echt = os.link

            def kein_link(*a, **kw):
                raise OSError("keine harten Verweise (Probe)")

            os.link = kein_link
            try:
                dokablage._verweisen(os.path.join(ordner, name_a), os.path.join(ordner, "kopie.pdf"))
            finally:
                os.link = echt
            with open(os.path.join(ordner, "kopie.pdf"), "rb") as fh:
                assert fh.read() == PDF_A
            assert not [n for n in os.listdir(ordner) if n.endswith(".teil")]
            os.remove(os.path.join(ordner, "kopie.pdf"))
    finally:
        logging.getLogger("app.material.services.dokablage").removeHandler(log)
    print("Aufräumen-Test bestanden.")


# --- 7. Anleitung: Kennungen der Überschriften, Tabelle gegen den Artikel -----------------------------------------------

# Herkunft: test_material_anleitung::test_kennungen_wie_buildtoc
def test_kennungen_wie_buildtoc():
    from app.material.services.anleitung import kennungen
    k = kennungen("# Titel\n\n## Seite „Echtheit prüfen“\n\n### Größe & Maß\n\n## Status\n\n## Status\n\n"
                  "## [Verlinkt](/x) und **fett**\n\n## Bild ![alt](/b.png) davor\n\n## Toc\n\n## snake_case _kursiv_\n\n"
                  "```\n## Im Code\n```\n\n~~~\n## Auch im Code\n~~~\n\n###### Sechs\n\n## Schluss ##\n")
    assert k == {"titel", "seite-echtheit-pruefen", "groesse-mass", "status", "status-2", "verlinkt-und-fett",
                 "bild-davor", "toc-abschnitt", "snake-case-kursiv", "schluss"}, k
    assert kennungen("") == set()     # Codeblöcke und h6 zählen nicht (buildToc: h1–h5)


# Herkunft: test_material_anleitung::test_themen_stehen_im_artikel
def test_themen_stehen_im_artikel():
    """Alle Anker der Tabelle gibt es im Artikel, wenn er neben dem Repository liegt (Arbeitsrechner); sonst nur die
    Form der Tabelle."""
    from app.material.services import anleitung
    for thema, (titel, anker) in anleitung.THEMEN.items():
        assert re.fullmatch(r"[a-z_]+", thema) and titel and (not anker or re.fullmatch(r"[a-z0-9-]+", anker)), thema
    # Herkunft: test_material_ohne_kritisch.py::test_oberflaeche_statisch – „kritisch“ ist entfernt (03.11.2026), die
    # Prüfpunkte haben ein Thema.
    assert "kritisch" not in anleitung.THEMEN and "pruefpunkte" in anleitung.THEMEN
    quelle = "/home/harness/wiki-material/artikel"
    if not os.path.isdir(quelle):
        return
    seiten = {}
    for ordner, _, dateien in os.walk(quelle):
        for d in dateien:
            if d.endswith(".md"):
                with open(os.path.join(ordner, d), encoding="utf-8") as fh:
                    text = fh.read()
                seiten[text.splitlines()[0].lstrip("# ").strip()] = anleitung.kennungen(text)
    for thema, (titel, anker) in anleitung.THEMEN.items():
        assert titel in seiten, (thema, titel)
        assert not anker or anker in seiten[titel], (thema, titel, anker)


# --- 8. Anleitung: Auflösung mit den Rechten der Strömipedia ------------------------------------------------------------

# Herkunft: test_material_anleitung::test_aufloesung_mit_und_ohne_leserecht
def test_aufloesung_mit_und_ohne_leserecht():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, k = umgebung(tmp)
        adm = k["adm"]
        leser, _ = neues_konto(app, "leser@example.org", "lesen", rechte={"material": 1, "wiki": 1})
        ohne, _ = neues_konto(app, "ohne@example.org", "lesen", rechte={"material": 1, "wiki": 0})
        # Ohne Artikel: nichts – kein Link, keine Meldung.
        assert anleitung_verweise(leser) == {} and anleitung_verweise(adm) == {}
        p = anleitung_artikel(adm, frei=False)
        slug = {n: s["slug"] for n, s in p.items()}
        # Nicht freigegeben: keine Links – für niemanden, auch nicht für die Wiki-Verwaltung (01.11.2026).
        assert anleitung_verweise(leser) == {} and anleitung_verweise(adm) == {} and anleitung_verweise(ohne) == {}
        # Nur eine Unterseite freigegeben, die Wurzel nicht: weiter nichts.
        wiki_freigeben(adm, p["pruefung"], unterseiten=False)
        assert anleitung_verweise(leser) == {} and anleitung_verweise(ohne) == {}
        anleitung_artikel_freigeben(adm, p)
        v = anleitung_verweise(leser)
        assert v["uebersicht"] == f"/stroemipedia/{slug['wurzel']}"          # die Wurzel mit Unterseiten
        assert v["pruefungen"] == f"/stroemipedia/{slug['pruefung']}"
        assert v["pruefung_neu"] == f"/stroemipedia/{slug['pruefung']}#pruefung-starten"
        # Die Überschrift steht nur im Codeblock: kein Anker, Link an den Anfang der Seite.
        assert v["offene_pruefungen"] == f"/stroemipedia/{slug['pruefung']}"
        assert v["ordner"] == f"/stroemipedia/{slug['bestand']}"              # Anker fehlt im Artikel
        assert v["nummern"] == f"/stroemipedia/{slug['bestand']}#nummern"
        assert v["import_spalten"] == f"/stroemipedia/{slug['import']}#wie-werte-gelesen-werden"   # zwei Ebenen tief
        assert "katalog" not in v and "produkt" not in v                        # Seite fehlt
        assert "freigaben" not in v                                             # lesebeschränkt = nie freigegeben
        assert "Rechtesystem" not in json.dumps(v, ensure_ascii=False)
        assert anleitung_verweise(adm) == v                                               # auch für die Wiki-Verwaltung
        # Ohne Stufe in der Strömipedia (Lesemodus): dasselbe – es zählen ohnehin nur freigegebene Seiten.
        assert anleitung_verweise(ohne) == v
        antwort_ok(adm.put(f"/api/wiki/pages/{p['rechte']['id']}/restrict", json={"read_restricted": False}))
        assert "freigaben" not in anleitung_verweise(leser)                              # lesbar, aber nicht freigegeben
        wiki_freigeben(adm, p["rechte"], unterseiten=False)
        v = anleitung_verweise(leser)
        assert v["freigaben"] == f"/stroemipedia/{slug['rechte']}#freigaben-je-ordner" and anleitung_verweise(ohne) == v
        # Auf jeder Seite der Materialablage dasselbe, auch auf „Meine PSA“.
        for pfad in ("/materialablage", "/materialablage/bestand", "/materialablage/katalog", "/materialablage/meine-psa"):
            assert anleitung_verweise(leser, pfad) == v, pfad
        # Wurzel im Papierkorb: keine Links mehr; der Einzelartikel ohne Unterseiten zählt erst, wenn auch er freigegeben ist.
        antwort_ok(adm.delete(f"/api/wiki/pages/{p['wurzel']['id']}", headers=H))
        assert anleitung_verweise(leser) == {}
        wiki_freigeben(adm, p["einzel"])
        assert anleitung_verweise(leser) == {"uebersicht": f"/stroemipedia/{slug['einzel']}"}


# Herkunft: test_module_anleitung::test_materialablage_wie_vorher
def test_materialablage_wie_vorher():
    """Die Materialablage findet ihren Artikel wie vorher – auch wenn daneben die Artikel der anderen Module liegen."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = make_app(tmp)
        adm = anmelden(app, "admin@example.org", "geheim123")
        _konten(app)["adm"] = adm
        leser, _ = neues_konto(app, "leser@example.org", rechte={"material": 1, "wiki": 1})
        m = wiki_seite(adm, "Materialablage", "# Materialablage\n\nPlatzhalter\n")
        pr = wiki_seite(adm, "Prüfung", "# Prüfung\n\n## Prüfung starten\n", m["id"])
        wiki_seite(adm, "Strömipedia", "# Strömipedia\n")
        aussen = wiki_seite(adm, "Prüfung", "# Prüfung\n\n## Prüfung starten\n")      # gleichnamig, außerhalb
        assert anleitung_verweise(leser, "/materialablage/pruefungen") == {}
        wiki_freigeben(adm, m)
        wiki_freigeben(adm, aussen)
        v = anleitung_verweise(leser, "/materialablage/pruefungen")
        assert v["uebersicht"] == f"/stroemipedia/{m['slug']}"
        assert v["pruefung_neu"] == f"/stroemipedia/{pr['slug']}#pruefung-starten"
        assert set(v) == {"uebersicht", "pruefungen", "pruefung_neu", "pruefung", "offene_pruefungen", "eingangspruefung"}, v
        # Herkunft: test_module_anleitung.py::test_oberflaeche_fragt_nur_nach_themen_der_tabelle – die Materialablage behält
        # Wurzel, Tabelle und Kennungen; ihre Verweise sind die der allgemeinen Suche (app/anleitung.py) mit ihrer Tabelle.
        from app import anleitung as allgemein
        from app.material.services import anleitung as mat
        assert mat.WURZEL == "Materialablage" and "uebersicht" in mat.THEMEN and mat.kennungen is allgemein.kennungen
        with app.test_request_context():
            from app import db
            konto = db.query("SELECT * FROM users WHERE email = ?", ("leser@example.org",), one=True)
            assert mat.verweise(konto) == allgemein.aufloesen(mat.WURZEL, mat.THEMEN, konto) == v


# Herkunft: test_material_anleitung::test_umlenken_durch_redakteure_geht_nicht
def test_umlenken_durch_redakteure_geht_nicht():
    """Befund 2 der Sicherheitsprüfung (Probe p18_anleitung): Ein Redakteur kann die Verweise nicht mehr auf eigene Seiten
    umlenken – weder mit einer eigenen, neueren Seite „Materialablage“ samt Unterseite noch mit einer Unterseite „Prüfung“
    mit position -5 unter dem echten Artikel. Gezählt werden nur freigegebene Seiten (freigeben darf nur die Verwaltung)."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, k = umgebung(tmp)
        adm = k["adm"]
        mit, _ = neues_konto(app, "mit@example.org", "lesen", rechte={"material": 1, "wiki": 1})
        red, _ = neues_konto(app, "red@example.org", rechte={"material": 1, "wiki": 2})
        p = anleitung_artikel(adm)
        echt = f"/stroemipedia/{p['wurzel']['slug']}"
        assert anleitung_verweise(mit)["uebersicht"] == echt
        # a) eigene Seite „Materialablage“ mit Unterseite (die neueste gewann früher)
        fremd = antwort_ok(red.post("/api/wiki/pages", json={"title": "Materialablage", "content": "# Materialablage\n\nFALSCH\n"}), 201)["page"]
        antwort_ok(red.post("/api/wiki/pages", json={"title": "Prüfung", "content": "# Prüfung\n\n## Prüfung starten\n",
                                             "parent_id": fremd["id"]}), 201)
        v = anleitung_verweise(mit)
        assert v["uebersicht"] == echt and v["pruefung"] == f"/stroemipedia/{p['pruefung']['slug']}", v
        neu, _ = neues_konto(app, "neu@example.org", "lesen", rechte={"material": 1, "wiki": 1})
        seite = neu.get("/materialablage").get_data(as_text=True)
        assert f'id="mat-willkommen-los" href="{echt}"' in seite
        # b) Unterseite mit kleiner position unter dem echten Artikel: im freigegebenen Abschnitt darf das nur die
        # Verwaltung – und unter einer nur selbst freigegebenen Wurzel zählt die Seite nicht.
        antwort_ok(adm.put(f"/api/wiki/pages/{p['rechte']['id']}/restrict", json={"read_restricted": False}))
        wiki_freigeben(adm, p["wurzel"])                                             # samt Unterseiten
        r = red.post("/api/wiki/pages", json={"title": "Prüfung", "content": "# Prüfung\n\nFALSCH\n",
                                              "parent_id": p["wurzel"]["id"], "position": -5})
        assert r.status_code == 403, (r.status_code, r.get_json())
        wiki_freigeben(adm, p["wurzel"], unterseiten=False)                          # nur die Wurzel selbst
        r = red.post("/api/wiki/pages", json={"title": "Prüfung", "content": "# Prüfung\n\nFALSCH\n",
                                              "parent_id": p["wurzel"]["id"], "position": -5})
        assert r.status_code == 201, r.get_json()
        assert anleitung_verweise(mit)["pruefung"] == f"/stroemipedia/{p['pruefung']['slug']}"
        # c) Mehrere freigegebene Wurzeln gleichen Titels: die neueste mit Unterseiten gewinnt (wie bisher).
        wiki_freigeben(adm, fremd)
        assert anleitung_verweise(mit)["uebersicht"] == f"/stroemipedia/{fremd['slug']}"


# Herkunft: test_material_anleitung::test_echtheit_pruefen_nur_mit_leserecht
def test_echtheit_pruefen_nur_mit_leserecht():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, k = umgebung(tmp)
        adm = k["adm"]
        p = anleitung_artikel(adm)
        nachweise = antwort_ok(adm.post("/api/wiki/pages", json={"title": "Nachweise und Protokolle", "parent_id": p["wurzel"]["id"],
                                                          "content": "# Nachweise\n\n## Seite „Echtheit prüfen“\n"}), 201)["page"]
        wiki_freigeben(adm, nachweise, unterseiten=False)
        link = f'href="/stroemipedia/{nachweise["slug"]}#seite-echtheit-pruefen"'
        assert link in adm.get("/materialablage/pruefen").get_data(as_text=True)
        assert "Mehr dazu in der Strömipedia" not in app.test_client().get("/materialablage/pruefen").get_data(as_text=True)
        # Ohne Stufe in der Strömipedia: der freigegebene Artikel ist lesbar – nicht freigegeben, gibt es keinen Link.
        ohne, _ = neues_konto(app, "ohne@example.org", "lesen", rechte={"material": 1, "wiki": 0})
        assert link in ohne.get("/materialablage/pruefen").get_data(as_text=True)
        antwort_ok(adm.put(f"/api/wiki/pages/{p['wurzel']['id']}/share", json={"is_public": False, "public_children": False}))
        for c in (ohne, adm):
            assert "Mehr dazu in der Strömipedia" not in c.get("/materialablage/pruefen").get_data(as_text=True)


# --- 9. Willkommen ------------------------------------------------------------------------------------------------------

# Herkunft: test_material_anleitung::test_willkommen_genau_einmal_je_konto
def test_willkommen_genau_einmal_je_konto():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app, k = umgebung(tmp)
        adm = k["adm"]
        leser, leser_id = neues_konto(app, "leser@example.org", "lesen", rechte={"material": 1, "wiki": 1})
        ohne, ohne_id = neues_konto(app, "ohne@example.org", "lesen", rechte={"material": 1, "wiki": 0})
        # Ohne Artikel: kein Willkommen – und nichts gemerkt.
        assert willkommen_zahl(leser) == 0
        # Artikel da, aber nicht freigegeben (01.11.2026): ebenfalls nicht – und nichts gemerkt.
        p = anleitung_artikel(adm, frei=False)
        assert willkommen_zahl(leser) == 0 and willkommen_zahl(ohne) == 0
        from app import db
        with app.app_context():
            assert not db.query("SELECT 1 FROM mat_meta WHERE schluessel LIKE 'willkommen:%'")
        anleitung_artikel_freigeben(adm, p)
        seite = leser.get("/materialablage").get_data(as_text=True)
        assert seite.count('id="mat-willkommen"') == 1
        for teil in ('<h2 id="mat-willkommen-titel">Willkommen in der Materialablage</h2>',
                     f'<a class="btn" id="mat-willkommen-los" href="/stroemipedia/{p["wurzel"]["slug"]}" target="_blank" '
                     'rel="noopener">Anleitung lesen</a>',
                     '<button class="btn secondary" type="button" id="mat-willkommen-spaeter">Später</button>',
                     # Plan Phase 5d, F58: Platz für die Übung – material.js füllt Satz und Knopf, wenn sie angeboten wird.
                     '<p id="mat-willkommen-uebung" hidden></p>',
                     '<button class="btn" type="button" id="mat-willkommen-uebung-los" hidden>Übung starten</button>'):
            assert teil in seite, teil
        # Danach nie wieder – auch nicht in einer neuen Sitzung; andere Seiten zeigen es nie.
        assert willkommen_zahl(leser) == 0
        assert 'id="mat-willkommen"' not in leser.get("/materialablage/pruefungen").get_data(as_text=True)
        leser.post("/api/auth/logout", json={})
        assert leser.post("/api/auth/login", json={"email": "leser@example.org", "password": "passwort1"}).status_code == 200
        assert willkommen_zahl(leser) == 0
        # Der Hinweis bleibt (dauerhaft): Die Übersicht bekommt die Adresse bei jedem Besuch.
        for _ in range(3):
            assert anleitung_verweise(leser, "/materialablage")["uebersicht"] == f"/stroemipedia/{p['wurzel']['slug']}"
        # Ohne Stufe in der Strömipedia liest das Konto den freigegebenen Artikel im Lesemodus: Willkommen genau einmal.
        with app.app_context():
            assert db.query("SELECT 1 FROM mat_meta WHERE schluessel = ?", (f"willkommen:{leser_id}",), one=True)
        assert willkommen_zahl(ohne) == 1 and willkommen_zahl(ohne) == 0
        with app.app_context():
            assert db.query("SELECT 1 FROM mat_meta WHERE schluessel = ?", (f"willkommen:{ohne_id}",), one=True)
        # Konto gelöscht: der Merker geht mit.
        antwort_ok(adm.delete(f"/api/admin/users/{leser_id}", headers=H))
        with app.app_context():
            assert not db.query("SELECT 1 FROM mat_meta WHERE schluessel = ?", (f"willkommen:{leser_id}",), one=True)


# Herkunft: test_material_anleitung::test_willkommen_nach_dem_hinweis_entwicklungsserver
def test_willkommen_nach_dem_hinweis_entwicklungsserver():
    """Erste Anmeldung auf dev, erste Seite = Übersicht: beide Dialoge im HTML, je einmal."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        with stroemis_name("stroemis-dev"):
            app, k = umgebung(tmp)
            adm = k["adm"]
            anleitung_artikel(adm)
            leser, _ = neues_konto(app, "leser@example.org", "lesen", rechte={"material": 1, "wiki": 1})
            leser.post("/api/auth/logout", json={})
            assert leser.post("/api/auth/login", json={"email": "leser@example.org", "password": "passwort1"}).status_code == 200
            seite = leser.get("/materialablage").get_data(as_text=True)
            assert seite.count('id="dev-hinweis"') == 1 and seite.count('id="mat-willkommen"') == 1
    # Dass material.js das Willkommen erst nach dem Schließen des Hinweises öffnet (nie zwei übereinander), und der
    # Fokus (auf „Übung starten“, sonst auf „Anleitung lesen“) laufen als Ablauf im Browser: test_einfuehrung_browser.py
    # (_angebot_und_profil, mit Übung) und test_mat_antrag_browser.py::test_browser (anleitung) (ohne Übung, Zurück schließt).


# --- 10. Prüfanleitung aus der Strömipedia entfernt (04.11.2026) --------------------------------------------------------

# Herkunft: test_material_wiki::test_routen_und_formular
def test_pruefanleitung_routen_und_formular():
    with tempfile.TemporaryDirectory() as tmp:
        t = pruefanleitung_aufbau(tmp)
        # Beide Routen antworten wie unbekannte Wege – für jedes Konto, auch die Plattform-Verwaltung.
        for c in (t.adm, t.mvw, t.mv, t.k["wart"], t.pw):
            assert c.get("/api/material/wiki/seiten").status_code == 404
            assert c.get("/api/material/wiki/seiten?q=anleitung").status_code == 404
            assert c.put(f"/api/material/formulare/{t.fid}/wiki", json={"seite": None}).status_code == 404
            assert c.put(f"/api/material/formulare/{t.fid}/wiki", json={"seite": t.seite["id"]}).status_code == 404
        regeln = {r.rule for r in t.app.url_map.iter_rules()}
        assert not any(r.startswith("/api/material/wiki") or (r.endswith("/wiki") and "/formulare/" in r)
                       for r in regeln)
        # formular_json ohne wiki und wiki_aendern.
        for c in (t.adm, t.mvw, t.mv, t.k["wart"]):
            text = c.get(f"/api/material/formulare/{t.fid}").get_data(as_text=True)
            f = json.loads(text)["formular"]
            assert "wiki" not in f and "wiki_aendern" not in f and PRUEFANLEITUNG_TITEL not in text, sorted(f)
        # Neue Version (mit und ohne Vorlage): nichts von einer Verknüpfung.
        pf = antwort_ok(t.mvw.get(f"/api/material/formulare/{t.fid}"))["formular"]["formular_id"]
        f2 = antwort_ok(t.mvw.post("/api/material/formulare", json={"formular_id": pf}), 201)["formular"]
        f3 = antwort_ok(t.mvw.post("/api/material/formulare", json={"formular_id": pf, "vorlage_id": t.fid}), 201)["formular"]
        assert "wiki" not in f2 and "wiki" not in f3
        # Alte Journal-Einträge „wiki“ bleiben lesbar (beschriftung.py; material.js siehe unten).
        from app.material.services import beschriftung
        assert beschriftung.AKTION["wiki"] == "Prüfanleitung (Strömipedia) geändert"
        # Dieselbe Beschriftung in material.js: test_regeln_quelltext.py::test_journalfelder_in_beiden_sprachen.
    print("Routen und Formular bestanden.")


# Herkunft: test_material_wiki::test_pruefung_ohne_anleitung
def test_pruefung_ohne_anleitung():
    with tempfile.TemporaryDirectory() as tmp:
        t = pruefanleitung_aufbau(tmp)
        pid = antwort_ok(starten(t.pw, t.art[0]), 201)["pruefung"]["id"]
        for c in (t.pw, t.adm):
            text = c.get(f"/api/material/pruefungen/{pid}").get_data(as_text=True)
            pr = json.loads(text)["pruefung"]
            assert pr["entwurf"] and "anleitung" not in pr and PRUEFANLEITUNG_TITEL not in text and t.seite["slug"] not in text
        assert antwort_ok(festschreiben(t.pw, pid, ergebnis="einsatzbereit"))
        text = t.pw.get(f"/api/material/pruefungen/{pid}").get_data(as_text=True)
        assert "anleitung" not in json.loads(text)["pruefung"] and PRUEFANLEITUNG_TITEL not in text
        # Festgeschriebenes Protokoll: nichts von der Anleitung (wie vorher).
        zeile = protokoll_zeile(t.app, pid)
        assert "wiki" not in zeile["documents_json"].lower()
        pdf = " ".join(pdf_seiten(os.path.join(tmp, zeile["pdf_path"])))
        for wort in (PRUEFANLEITUNG_TITEL, "Prüfanleitung", "Wiki", "wiki", t.seite["slug"]):
            assert wort not in pdf, wort
    print("Prüfung ohne Anleitung bestanden.")


# Herkunft: test_material_wiki::test_katalog_ignoriert_altes_feld
def test_katalog_ignoriert_altes_feld():
    """Der Export schrieb die Verknüpfung nie; ein Feld „wiki“ oder „wiki_page_id“ in einer älteren oder fremden Datei
    übergeht der Import ohne Fehler, und eine neue Formularversion aus dem Import erbt nichts mehr."""
    with tempfile.TemporaryDirectory() as tmp:
        t = pruefanleitung_aufbau(tmp)
        r = t.mv.get("/api/material/katalog/export")
        assert r.status_code == 200
        with zipfile.ZipFile(io.BytesIO(r.data)) as z:
            daten = json.loads(z.read("katalog.json"))
            assert "wiki" not in json.dumps(daten), daten.keys()
            for e in daten["formulare"]:
                if e.get("kategorie") and e["punkte"]:
                    e["punkte"][0]["text"] += " (geändert)"
                    e["wiki"] = t.seite["id"]
                    e["wiki_page_id"] = t.seite["id"]
            aus = io.BytesIO()
            with zipfile.ZipFile(aus, "w") as neu:
                for info in z.infolist():
                    neu.writestr(info.filename, json.dumps(daten).encode() if info.filename == "katalog.json"
                                 else z.read(info))
        vorher = {f["id"] for f in zeilen(t.app, "SELECT id FROM mat_form")}
        r = t.mv.post("/api/material/katalog/import", headers=H, content_type="multipart/form-data",
                      data={"file": (io.BytesIO(aus.getvalue()), "katalog.zip"), "trocken": "0"})
        assert import_abwarten(t.mv, r)["bericht"]["gespeichert"]
        neue = zeilen(t.app, "SELECT f.*, p.category_id FROM mat_form f JOIN mat_formular p ON p.id = f.formular_id "
                             "WHERE f.id NOT IN (SELECT value FROM json_each(?)) ORDER BY f.id", (json.dumps(sorted(vorher)),))
        assert any(f["category_id"] == t.ids["karabiner"] for f in neue), neue
        assert all("wiki_page_id" not in f for f in neue), neue
    print("Katalog ignoriert das alte Feld bestanden.")


# Herkunft: test_material_wiki::test_spalte_entfernt
def test_pruefanleitung_spalte_entfernt():
    """Seit Schritt 37 (Aufräumen): Spalte und Index sind weg."""
    with tempfile.TemporaryDirectory() as tmp:
        t = pruefanleitung_aufbau(tmp)
        assert "wiki_page_id" not in [s["name"] for s in zeilen(t.app, "PRAGMA table_info(mat_form)")]
        assert not zeilen(t.app, "SELECT 1 FROM sqlite_master WHERE type = 'index' AND name = 'idx_mat_form_wiki'")
        from app.material import models
        assert models.SCHEMA_VERSION >= 37 and ("mat_form", "wiki_page_id") in models.SPALTEN_WEG_37
    print("Spalte entfernt bestanden.")


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
            print("ok", _name)
    print("Alle Tests der Dokumente und der Anleitung bestanden.")
