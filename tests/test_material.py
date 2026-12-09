"""Rauchtest für das Modul „Material“ (ohne Browser):  python tests/test_material.py  oder  pytest tests/test_material.py

Lieferung 1 – Fundament: Migration, Rollen, Katalog mit Dokumenten und Formularen, Ordnerbaum mit
Systemordnern, Artikel mit vergebenen Nummern, Suche, Journal und Katalogimport. Der Katalog steht seit dem
09.12.2026 in tests/test_mat_katalog.py, der Katalogimport in tests/test_mat_katalogimport.py, Ordner, Artikel und Monatsangaben in tests/test_mat_bestand.py, Prüfen, Festschreiben, Berichtigung und Unterschrift in
tests/test_mat_pruefung.py, die Rollen in tests/test_mat_freigaben.py,
Produktmeldungen in tests/test_mat_mangel_psa.py, Journal, Prüfseite und Befundtabelle des Prüfprotokolls in
tests/test_mat_nachweis.py, Sperre, Aussonderung, Aussonderungsprotokoll und vorgezogenes Lebensende in
tests/test_mat_lebensdauer.py. Alle Namen, Hersteller und Prüfpunkte hier sind erfunden und
nur für den Test da."""
import os
import sqlite3
import sys
import tempfile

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
# Seit dem Umbau des Katalogimports (Dezember 2026, test_mat_katalogimport.py) ebenfalls in mat_welt.py.
from mat_welt import import_abwarten  # noqa: E402,F401


PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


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

# --- 11. Befunde aus dem Review vom 16.10.2026: seit dem 09.12.2026 in test_mat_bestand.py, test_mat_pruefung.py,
# test_mat_katalog.py und test_mat_lebensdauer.py::test_vorgezogen_bleibt (Plan „Tests nach Funktion“)

# --- Lieferung 2: Prüfung (Sperre und Aussonderung seit dem 09.12.2026 in test_mat_lebensdauer.py) -------------------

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


if __name__ == "__main__":
    test_migration()
    test_migration_lieferung2()
