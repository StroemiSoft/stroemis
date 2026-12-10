"""Migration der Materialablage (app/material/models.py, migrieren):  python tests/test_mat_migration.py  oder
pytest tests/test_mat_migration.py

Eigene Datei nach Entscheidung 22 des Plans „Tests der Materialablage nach Funktion umbauen“ (Phase 4, 10.12.2026):

  1. Neue Installation und Wiederanlauf: Jeder Start migriert auf die Endversion, ein zweiter Start und ein zweiter
     Aufruf von migrieren ändern nichts; alle Tabellen des Moduls sind da, die Spalten an users ebenso; eine Datenbank
     ohne mat_*-Tabellen (aus der Zeit vor dem Modul) wird beim Start ergänzt.
  2. Stand der Lieferung 1 (Schemaversion 1) mit Zeilen: Alles kommt auf die Endversion; Dokumente, Prüfungen, Befunde
     und Anhänge bleiben; die Regeln der späteren Schritte (Dokument an genau einem Ziel, Ablehnung mit Begründung,
     ein Entwurf je Artikel, abgeschlossene Prüfung unveränderlich) gelten auch für die übernommenen Zeilen.

Bis Dezember 2026 standen beide Prüfungen in test_material.py (test_migration, test_migration_lieferung2); die Migration
einzelner späterer Schritte prüft jede Funktion in ihrer eigenen Datei (z. B. test_mat_antrag.py, Abschnitt 8;
test_mat_bestand.py, Migration 14; test_mat_pflege.py, Schritt 37), die Hilfen für ältere Stände stehen in
tests/mat_stand.py. Alle Namen, Hersteller und Prüfpunkte hier sind Platzhalter."""
import os
import sqlite3
import sys
import tempfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from mat_welt import make_app  # noqa: E402

# Die Tabellen des Moduls, die jede Datenbank nach der Migration mindestens hat.
TABELLEN = {"mat_meta", "mat_category", "mat_product", "mat_product_document", "mat_form", "mat_checklist_item",
            "mat_folder", "mat_item", "mat_inspection", "mat_inspection_result", "mat_inspection_attachment",
            "mat_round", "mat_round_item", "mat_folder_grant", "mat_reminder_log", "mat_audit",
            "mat_product_request", "mat_recall"}


def _modul_tabellen_weg(conn):
    """Alle mat_*-Tabellen samt mat_meta entfernen (die Hilfstabellen der Volltextsuche räumt SQLite selbst ab) – wie
    eine Datenbank aus der Zeit vor dem Modul."""
    for t in sorted(r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")):
        if t.startswith("mat_") and not t.endswith(("_data", "_idx", "_config", "_docsize", "_content")):
            conn.execute(f"DROP TABLE IF EXISTS {t}")
    conn.execute("DROP TABLE IF EXISTS mat_meta")


def _abgewiesen(conn, sql, args=(), text=None):
    """sql muss an einem Trigger oder CHECK scheitern (IntegrityError, bei text mit diesem Satz)."""
    try:
        conn.execute(sql, args)
    except sqlite3.IntegrityError as exc:
        assert text is None or text in str(exc), (sql, exc)
        return
    raise AssertionError("angenommen: " + sql)


# --- 1. Neue Installation, Wiederanlauf, Datenbank vor dem Modul --------------------------------------------------------

def test_migration():
    # Herkunft: test_material.py::test_migration (Lieferung 1, Abschnitt 1).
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
        assert TABELLEN <= tabellen, TABELLEN - tabellen
        # Schritt 7: Kategorien und Produkte tragen eine dauerhafte Kennung für den Katalogaustausch.
        for tabelle in ("mat_category", "mat_product"):
            assert "uid" in {r[1] for r in conn.execute(f"PRAGMA table_info({tabelle})")}, tabelle
        spalten = {r[1] for r in conn.execute("PRAGMA table_info(users)")}
        assert {"recht_material", "mat_pruefer", "urkundennummer", "signature_png"} <= spalten
        assert "mat_katalog" not in spalten                              # seit Schritt 37 (Aufräumen) weg
        # Eine Datenbank aus der Zeit vor dem Modul (ohne mat_*-Tabellen) wird beim Start ergänzt.
        _modul_tabellen_weg(conn)
        conn.commit()
        assert not {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE name LIKE 'mat_%' AND type = 'table' "
                                                "AND name NOT LIKE '%fts%'")}
        conn.close()
        make_app(tmp)
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        assert TABELLEN <= {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == \
            str(models.SCHEMA_VERSION)
        conn.close()
    print("Migration (neue Installation, Wiederanlauf, Datenbank vor dem Modul) bestanden.")


# --- 2. Stand der Lieferung 1 mit Zeilen --------------------------------------------------------------------------------

def _stand_lieferung1(pfad, ts):
    """Die Datenbank in pfad auf den Stand der Lieferung 1 (Schemaversion 1, models.SCHRITT_1) zurückbauen und mit
    Platzhalterzeilen füllen: eine Kategorie, ein Produkt, ein Ordner, zwei Artikel; eine abgeschlossene Prüfung und ein
    Entwurf mit je einem Befund, ein Anhang, ein Herstellerdokument am Produkt."""
    from app.material import models
    conn = sqlite3.connect(pfad)
    _modul_tabellen_weg(conn)
    conn.execute("CREATE TABLE mat_meta (schluessel TEXT PRIMARY KEY, wert TEXT NOT NULL)")
    for befehl in models.SCHRITT_1:
        conn.execute(befehl)
    conn.executemany("INSERT INTO mat_meta VALUES (?, ?)", [("schema_version", "1"), ("inventar_zaehler", "2"),
                                                           ("volltext", "0")])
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


def test_migration_lieferung2():
    """Eine Datenbank aus Lieferung 1 (Schemaversion 1) kommt mit allen Zeilen auf die Endversion."""
    # Herkunft: test_material.py::test_migration_lieferung2 (Lieferung 2).
    from app.material import models
    ts = "2026-10-16T08:00:00+00:00"
    with tempfile.TemporaryDirectory() as tmp:
        pfad = os.path.join(tmp, "stroemis.db")
        make_app(tmp)
        _stand_lieferung1(pfad, ts)
        app = make_app(tmp)
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == \
            str(models.SCHEMA_VERSION)
        # Schritt 3: Dokumente bleiben; eins hängt jetzt an Produkt oder Kategorie, nie an beidem oder keinem.
        assert conn.execute("SELECT id, product_id, category_id, title FROM mat_product_document").fetchall() == \
            [(7, 1, None, "Anleitung")]
        conn.execute("INSERT INTO mat_product_document (category_id, kind, title, url, valid_from, uploaded_at) "
                     "VALUES (1, 'pflegehinweis', 'Pflege', 'https://example.org/p.pdf', '2026-01-01', ?)", (ts,))
        for falsch in ("NULL, NULL", "1, 1"):
            _abgewiesen(conn, f"INSERT INTO mat_product_document (product_id, category_id, kind, title, url, valid_from, "
                              f"uploaded_at) VALUES ({falsch}, 'sonstiges', 'x', 'https://example.org/x', '2026-01-01', ?)",
                        (ts,))
        conn.rollback()
        assert conn.execute("SELECT id, item_id, kind, result FROM mat_inspection ORDER BY id").fetchall() == \
            [(1, 1, "periodisch", "einsatzbereit"), (2, 2, "periodisch", None)]
        assert conn.execute("SELECT COUNT(*) FROM mat_inspection_result").fetchone()[0] == 2
        assert conn.execute("SELECT COUNT(*) FROM mat_inspection_attachment").fetchone()[0] == 1
        # Wer schon geprüft wurde, ist nicht „neu“; wer nur einen Entwurf hat, schon.
        assert conn.execute("SELECT id, last_inspected_on FROM mat_item ORDER BY id").fetchall() == \
            [(1, "2026-05-01"), (2, None)]
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        # Schritt 4: die Tabelle für Produktmeldungen; eine Ablehnung braucht eine Begründung.
        assert conn.execute("SELECT COUNT(*) FROM mat_product_request").fetchone()[0] == 0
        # Schritt 5: Durchgänge lassen sich abbrechen.
        assert "aborted" in {r[1] for r in conn.execute("PRAGMA table_info(mat_round)")}
        _abgewiesen(conn, "INSERT INTO mat_product_request (manufacturer, model, dedupe_key, status, created_at, "
                          "resolved_at) VALUES ('H', 'M', 'h|m|', 'abgelehnt', ?, ?)", (ts, ts))
        conn.rollback()              # sonst bliebe die Transaktion offen, und das Pragma unten wirkte nicht
        # Die Eingangsprüfung ist jetzt eine erlaubte Art; der Entwurf je Artikel bleibt einzig.
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("INSERT INTO mat_inspection (item_id, inspected_on, kind, created_at, updated_at) "
                     "VALUES (1, '2026-10-17', 'eingang', ?, ?)", (ts, ts))
        _abgewiesen(conn, "INSERT INTO mat_inspection (item_id, inspected_on, kind, created_at, updated_at) "
                          "VALUES (1, '2026-10-17', 'periodisch', ?, ?)", (ts, ts))
        # Seit Schritt 6 (Lieferung 3) ist eine abgeschlossene Prüfung unlöschbar – auch per SQL; ihre Befunde und
        # Anhänge ebenso. Ein Entwurf nimmt beim Löschen seine Befunde mit.
        for sql in ("DELETE FROM mat_inspection WHERE id = 1", "DELETE FROM mat_inspection_result WHERE inspection_id = 1",
                    "DELETE FROM mat_inspection_attachment WHERE inspection_id = 1",
                    "UPDATE mat_inspection SET remarks = 'nachträglich' WHERE id = 1"):
            _abgewiesen(conn, sql, text="unveränderlich")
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
    print("Migration aus Lieferung 1 (Schemaversion 1, mit Zeilen) bestanden.")


if __name__ == "__main__":
    test_migration()
    test_migration_lieferung2()
    print("Alle Tests der Migration bestanden.")
