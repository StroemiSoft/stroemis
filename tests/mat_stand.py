"""Hilfen für ältere Datenbankstände der Materialablage – selbst kein Test (kein „test_“ im Namen).

Migrationstests stellen einen früheren Stand nach (bis_schritt, *_nachruesten, *_wie_schritt_*), vergleichen Trigger und
Objekte eines älteren Stands mit dem Endstand (objekte_weg_37, trigger_38 … trigger_42) und das Schema eines migrierten
Stands mit einem frischen (schema_objekte, schema_unterschied). Bis Dezember 2026 standen sie in
test_material_trennung.py (Freigaben Teil B), danach in mat_welt.py; seit Phase 4 des Plans „Tests der Materialablage
nach Funktion umbauen“ (Entscheidungen 11 und 22) hier. mat_welt reicht alles weiter – Tests importieren wie bisher
„from mat_welt import bis_schritt“.

Diese Datei hängt nur an der Standardbibliothek und an app.material.models (nicht an mat_welt beim Laden), damit
mat_welt sie oben ohne Kreis weiterreichen kann; zwei Hilfen holen sich zeilen() erst beim Aufruf."""
import os
import re
import sqlite3
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (WURZEL, os.path.join(WURZEL, "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


# --- Stände nachstellen und vergleichen (Migrationstests) ------------------------------------------------------------------

def endversion():
    """Die Schemaversion, auf die jeder Start migriert – als Text wie in mat_meta."""
    from app.material import models
    return str(models.SCHEMA_VERSION)


PRUEF_CHECK = re.compile(r"permission\s*<>\s*'pruefen'\s+or\s+valid_until\s+is\s+not\s+null", re.IGNORECASE)


def bis_schritt(version, nachruesten=True):
    """Eine Funktion, die f(*a) aufruft, während die Migration des Moduls nur bis zu dieser Version läuft – so lässt
    sich ein früherer Stand nachstellen (Schritt 8 liest recht_material als Stufe aus Phase 1, nur bis Schritt 10 sie
    umdeutet).

    nachruesten: Seit Schritt 20 schreibt der Dienst zwei Spalten, die ältere Stände nicht haben
    (mat_category.items_have_length, mat_item.length_m) – über die Schnittstelle ließe sich auf einem älteren Stand sonst
    keine Kategorie und kein Artikel mehr anlegen. Deshalb bekommt die Datenbank während des Laufs direkt nach jeder
    Migration nur diese beiden Spalten, wenn sie fehlen (auch wenn f die App selbst baut und gleich benutzt);
    Schemaversion und der CHECK der Prüfpunktarten bleiben auf dem alten Stand, Schritt 20 findet die Spalten vor und
    lässt sie (Spalten nur, wenn sie fehlen). Seit Schritt 21 ebenso dessen Spalten (models.SPALTEN_21: is_set,
    parent_item_id, lock_cause, set_lock_origin, set_pruefen, set_lauf_id) und Tabellen (models.TABELLEN_21, ohne
    Trigger) – die Dienste lesen und schreiben sie (Kritik S26); seit Schritt 22 dessen Spalten (models.SPALTEN_22);
    seit Schritt 23 mat_item_change.group_id (SPALTEN_23 – Schritt 23 baut die Tabelle danach trotzdem um, der CHECK
    kennt die neuen Felder erst dann); seit Schritt 25 die Tabelle der Seriennummern der Bestandteile (models.TABELLEN_25,
    ohne Trigger) und die beiden Spalten an mat_inspection_result (models.SPALTEN_25) – Artikelansicht und Prüfung lesen
    sie; seit Schritt 35 die Spalte mat_product.formular_von (models.SPALTEN_35); seit Schritt 38 die (leeren) Tabellen
    des Formular-Pools (models.FORMULAR_38) – jede Produkt- und Artikelansicht fragt nach Zuweisungen; seit Schritt 39 die
    Spalten untergruppe (models.SPALTEN_39) – die Dienste schreiben sie mit jedem Prüfpunkt und jeder Befundzeile; seit
    Schritt 40 mat_folder.overview_off (models.SPALTEN_40) – jeder neue Ordner und die Übersicht; seit Schritt 41 die
    Wertetabelle der Nutzungsklassen mit Startwerten und die Spalten der Lebensdauer (models.SCHRITT_41_TABELLE,
    NUTZUNGSKLASSEN, SPALTEN_41, ohne Trigger) – jeder Ordner, jeder Artikel und jede Prüfung rechnet damit; das einmalige
    Nachrechnen (lebensdauer.beim_start) wartet bis zu Schritt 41 selbst; seit Schritt 42 die Entwurfsspalten der Prüfung
    (models.SPALTEN_42, ohne Trigger) – jede Prüfung liest sie. nachruesten=False lässt den Stand ganz, wie er war (für Tests, die genau das prüfen); nachruesten="schritt_25" rüstet
    nur Tabelle und Spalten aus Schritt 25 nach (für Tests, die einen älteren Stand ohne die übrigen Nachrüstungen prüfen,
    aber Artikel anlegen)."""
    def lauf(f, *a):
        from app import db
        from app.material import models
        alt = models.SCHEMA_VERSION
        models.SCHEMA_VERSION = version
        # Die Startschritte der Module stehen in db.SCHEMA_MODULE (init_db ruft sie der Reihe nach mit der Verbindung):
        # hinten angehängt, läuft das Nachrüsten nach der Modulmigration jedes Starts in f.
        mit = nachruesten and version < 42
        schritt = schritt_25_nachruesten if nachruesten == "schritt_25" else spalten_20_nachruesten
        if mit:
            from app.material import schema_anmelden
            schema_anmelden()                    # die Schritte des Moduls zuerst – auch vor der ersten App im Prozess
            db.SCHEMA_MODULE.append(schritt)
        try:
            return f(*a)
        finally:
            models.SCHEMA_VERSION = alt
            if mit:
                db.SCHEMA_MODULE.remove(schritt)
    return lauf


def objekte_weg_37():
    """Namen der Objekte, die Schritt 37 entfernt (idx_mat_form_wiki, mat_item_kein_teil*) – für Tests, die Trigger und
    Indizes eines älteren Stands mit dem Endstand vergleichen."""
    from app.material import models
    return {befehl.split()[-1] for befehl in models.OBJEKTE_WEG_37}


def trigger_38():
    """(neu, weg): die Trigger, die Schritt 38 anlegt (Teilbaum der Zuweisungen, Zähler katalog_stand, uid des
    Formulars), und die aus Schritt 35/36, die er entfernt – für Tests, die Trigger eines älteren Stands mit dem Endstand
    vergleichen."""
    from app.material import models
    neu = {models._trigger_name(x) for x in models.TRIGGER_38 + models.STAND_TRIGGER_38} | {"trg_mat_formular_uid"}
    return neu, set(models.TRIGGER_WEG_38)


def trigger_39():
    """Die Trigger, die Schritt 39 anlegt (mat_result_untergruppe) – für Tests, die Trigger eines älteren Stands mit dem
    Endstand vergleichen."""
    from app.material import models
    return {models._trigger_name(x) for x in models.TRIGGER_39}


def trigger_41():
    """Die Trigger, die Schritt 41 anlegt (mat_inspection_nutzung_fest, mat_usage_class_fest, mat_usage_class_bleibt) – für
    Tests, die Trigger eines älteren Stands mit dem Endstand vergleichen."""
    from app.material import models
    return {models._trigger_name(x) for x in models.TRIGGER_41}


def trigger_42():
    """Der Trigger, den Schritt 42 anlegt (mat_inspection_entwurf_fest) – für Tests, die Trigger eines älteren Stands mit
    dem Endstand vergleichen."""
    from app.material import models
    return {models._trigger_name(x) for x in models.TRIGGER_42}


def spalten_vor_37(conn):
    """Die Set-Spalten, die Schritt 37 entfernt, leer wieder anlegen (ohne Commit) – für Tests, die Schritt 26 auf dem
    Endstand noch einmal laufen lassen (er liest sie); models._schritt_37 räumt sie danach wieder ab, wie in der Kette."""
    from app.material import models
    models.spalten_nachruesten(conn, models.SPALTEN_21)
    models.spalten_nachruesten(conn, models.SPALTEN_22)


# Schritt 23: die Kopfspalte der Sammelanträge – die Dienste lesen sie (Artikelansicht) und schreiben sie (Antrag).
SPALTEN_23 = (("mat_item_change", "group_id", "INTEGER REFERENCES mat_item_change(id)"),)


def schritt_25_nachruesten(conn):
    """Nur Tabelle und Spalten aus Schritt 25 (ohne Trigger) – siehe bis_schritt(…, nachruesten="schritt_25")."""
    from app.material import models
    for befehl in models.TABELLEN_25:
        conn.execute(befehl)
    models.spalten_nachruesten(conn, models.SPALTEN_25)
    models.spalten_nachruesten(conn, models.SPALTEN_35)
    formular_pool_nachruesten(conn)
    models.spalten_nachruesten(conn, models.SPALTEN_39)
    models.spalten_nachruesten(conn, models.SPALTEN_40)
    nutzung_41_nachruesten(conn)
    conn.commit()


def spalten_20_nachruesten(conn):
    """Nur die Spalten aus Schritt 20 bis 25 und 35 und die Tabellen aus Schritt 21, 25 und 38 (ohne Trigger) an eine Datenbank
    älteren Stands (siehe bis_schritt) – mit Commit. Schritt 22: is_set und set_teile an mat_product_request (die Meldung
    schreibt sie); Schritt 23: group_id an mat_item_change; Schritt 25: mat_item_component_serial und component_id,
    component_serials an mat_inspection_result."""
    from app.material import models
    version = int((conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone() or [0])[0])
    if version < 20:
        models.spalten_nachruesten(conn, models.SPALTEN_20)
    if version < 21:
        for befehl in models.TABELLEN_21:
            conn.execute(befehl)
        models.spalten_nachruesten(conn, models.SPALTEN_21)
    if version < 22:
        models.spalten_nachruesten(conn, models.SPALTEN_22)
    if version < 23:
        models.spalten_nachruesten(conn, SPALTEN_23)
    if version < 25:
        for befehl in models.TABELLEN_25:
            conn.execute(befehl)
        models.spalten_nachruesten(conn, models.SPALTEN_25)
    if version < 35:
        models.spalten_nachruesten(conn, models.SPALTEN_35)
    if version < 38:
        formular_pool_nachruesten(conn)
    if version < 39:
        models.spalten_nachruesten(conn, models.SPALTEN_39)
    if version < 40:
        models.spalten_nachruesten(conn, models.SPALTEN_40)
    if version < 41:
        nutzung_41_nachruesten(conn)
    if version < 42:
        models.spalten_nachruesten(conn, models.SPALTEN_42)
    conn.commit()


def nutzung_41_nachruesten(conn):
    """Wertetabelle der Nutzungsklassen mit Startwerten und die Spalten aus Schritt 41 (ohne Trigger) – siehe bis_schritt.
    Schritt 41 findet sie später vor (INSERT OR IGNORE, Spalten nur, wenn sie fehlen) und legt nur die Trigger an."""
    from app.material import models
    for befehl in models.SCHRITT_41_TABELLE:
        conn.execute(befehl)
    for code, label, jahre, position in models.NUTZUNGSKLASSEN:
        conn.execute("INSERT OR IGNORE INTO mat_usage_class (code, label, lifetime_years, position, active, updated_at) "
                     "VALUES (?,?,?,?,1,'2026-11-30T00:00:00+00:00')", (code, label, jahre, position))
    models.spalten_nachruesten(conn, models.SPALTEN_41)


_FORM_38_SPALTEN = ("id", "formular_id", "version", "title", "valid_from", "active", "demo", "created_by", "created_at",
                    "updated_at")


def formular_pool_nachruesten(conn):
    """Die Tabellen des Formular-Pools (Schritt 38, models.FORMULAR_38) und – solange sie leer ist – mat_form in seiner
    Form (Version eines Formulars, ohne Ziel): Die Dienste schreiben seit Schritt 38 nur noch so, und ein Test auf einem
    älteren Stand legt seine Formulare über sie an. Der spätere Schritt 38 findet dann nichts zu übertragen (mat_form hat
    kein category_id mehr) und legt nur Trigger und Indizes an. Die Trigger aus Schritt 35/36 (TRIGGER_WEG_38) gehen
    dabei weg – sie nennen das Ziel an mat_form, und Schritt 38 entfernt sie ohnehin. Ohne Commit."""
    from app.material import models
    for befehl in models.FORMULAR_38:
        conn.execute(befehl)
    # Immer (auch wenn ein späterer Lauf von Schritt 35/36 sie wieder angelegt hat): Ihre Fassung nennt das Ziel an mat_form.
    for name in models.TRIGGER_WEG_38:
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    if "category_id" in models._spalten(conn, "mat_form") and not conn.execute("SELECT 1 FROM mat_form").fetchone():
        # Spalten und Indizes späterer Schritte bleiben (mat_form.wiki_page_id aus Schritt 12 bis Schritt 37).
        weitere = [(r[1], r[2]) for r in conn.execute("PRAGMA table_info(mat_form)")
                   if r[1] not in _FORM_38_SPALTEN and r[1] not in ("category_id", "product_id")]
        indizes = [r[0] for r in conn.execute("SELECT sql FROM sqlite_master WHERE type = 'index' AND tbl_name = "
                                              "'mat_form' AND sql IS NOT NULL")
                   if "category_id" not in r[0] and "product_id" not in r[0]]
        # Wie in Schritt 38 über mat_form_neu und Umbenennen – so steht dieselbe Fassung im Schema wie nach dem Schritt.
        conn.execute(models.FORM_38.format(name="mat_form_neu"))
        conn.execute("DROP TABLE mat_form")
        conn.execute("ALTER TABLE mat_form_neu RENAME TO mat_form")
        for spalte, art in weitere:
            conn.execute(f"ALTER TABLE mat_form ADD COLUMN {spalte} {art}")
        for befehl in models.FORM_INDIZES_38 + indizes:
            conn.execute(befehl)


def grant_tabelle_wie_schritt_8(pfad):
    """mat_folder_grant so, wie sie eine Datenbank bis Schritt 8 hat: das CREATE TABLE aus Schritt 1 (mit dem CHECK
    „Prüfrechte nur befristet“), note und updated_at per ALTER TABLE wie Schritt 8, dazu die Indizes und Trigger aus
    Schritt 1 und 8. Die Zeilen bleiben (eine dauerhafte Prüffreigabe darf es dafür nicht geben)."""
    from app.material import models
    conn = sqlite3.connect(pfad)
    conn.execute("PRAGMA foreign_keys = OFF")
    with conn:
        conn.execute("CREATE TABLE grant_rette AS SELECT * FROM mat_folder_grant")
        conn.execute("DROP TABLE mat_folder_grant")
        for befehl in models.SCHRITT_1:
            if "mat_folder_grant" in befehl:
                conn.execute(befehl)
        conn.execute("ALTER TABLE mat_folder_grant ADD COLUMN note TEXT NOT NULL DEFAULT ''")
        conn.execute("ALTER TABLE mat_folder_grant ADD COLUMN updated_at TEXT")
        for befehl in models.GRANT_8:
            conn.execute(befehl)
        conn.execute("INSERT INTO mat_folder_grant SELECT * FROM grant_rette")
        conn.execute("DROP TABLE grant_rette")
    assert PRUEF_CHECK.search(conn.execute("SELECT sql FROM sqlite_master WHERE name = 'mat_folder_grant'").fetchone()[0])
    conn.close()


def erinnerungslog_wie_schritt_1(pfad, ohne_schalter=True):
    """mat_reminder_log so, wie Schritt 1 sie anlegt (Adresse sent_to, due_on nullbar, vier Stufen, kein UNIQUE) – wie in
    jeder Datenbank vor Schritt 11; ohne_schalter: dazu mat_folder.reminders_off wieder weg."""
    from app.material import models
    conn = sqlite3.connect(pfad)
    with conn:
        conn.execute("DROP TABLE mat_reminder_log")
        for befehl in models.SCHRITT_1:
            if "mat_reminder_log" in befehl:
                conn.execute(befehl)
        if ohne_schalter:
            conn.execute("ALTER TABLE mat_folder DROP COLUMN reminders_off")
    conn.close()


def erinnerungslog_wie_schritt_11(app):
    """Hat das Log die Form aus Schritt 11 (Kontoverweis, Artikel oder Freigabe, UNIQUE) und mat_folder den Schalter?"""
    from mat_welt import zeilen
    spalten = [r["name"] for r in zeilen(app, "SELECT name FROM pragma_table_info('mat_reminder_log')")]
    indizes = {r["name"] for r in zeilen(app, "SELECT name FROM sqlite_master WHERE type = 'index' "
                                              "AND tbl_name = 'mat_reminder_log'")}
    ordner = [r["name"] for r in zeilen(app, "SELECT name FROM pragma_table_info('mat_folder')")]
    return (spalten == ["id", "item_id", "grant_id", "kind", "due_on", "konto_ref", "sent_at"]
            and {"ux_mat_reminder_artikel", "ux_mat_reminder_freigabe"} <= indizes and "reminders_off" in ordner)


def ohne_check_noch_da(app):
    """Steht das CHECK „Prüfrechte nur befristet“ noch an mat_folder_grant? (Name: „ohne“ ist das Ziel.)"""
    from mat_welt import zeilen
    return bool(PRUEF_CHECK.search(zeilen(app, "SELECT sql FROM sqlite_master WHERE name = 'mat_folder_grant'")[0]["sql"]))


# --- Schema eines migrierten Stands gegen einen frischen -----------------------------------------------------------------

def schema_objekte(pfad):
    """{(Art, Name): SQL ohne überzähligen Leerraum} aller Objekte der Datenbank (ohne sqlite_* und Volltext) – zum
    Vergleich eines migrierten Stands mit einem frischen."""
    conn = sqlite3.connect(pfad)
    try:
        return {(r[0], r[1]): " ".join((r[2] or "").split()) for r in conn.execute(
            "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' AND name NOT LIKE '%_fts%'")}
    finally:
        conn.close()


def schema_unterschied(a, b):
    """Die Objekte, die in a und b verschieden sind: {(Art, Name): (SQL in a, SQL in b)}."""
    return {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}
