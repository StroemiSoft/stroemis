"""Wiki: hierarchische Seiten als Markdown, Versionen, Bearbeitungsfreigaben, Kommentare
und öffentliche Freigabe."""
import html
import io
import os
import re
import secrets
import tempfile
import unicodedata
import zipfile
from datetime import datetime, timedelta
from urllib.parse import unquote

from flask import Blueprint, current_app, jsonify, request

from . import db
from .auth import (MITGLIED, VERWALTUNG, avatar_url, current_user, eingabefehler_abfangen, json_body, nutzt, schreibt,
                   verwaltet, wiki_lesemodus, wiki_required)
from .images import (EMBED_EXT, crop_wiki_image, fehlerart, rotate_wiki_image, store_wiki_file, wiki_bildmasse,
                     wiki_endung)
from .mailer import send_mail

bp = Blueprint("wiki", __name__, url_prefix="/api/wiki")
eingabefehler_abfangen(bp)
public_bp = Blueprint("wiki_public", __name__, url_prefix="/api/public")

# Seiten sind Markdown. Das Feld "format" steht noch in der Datenbank (auch an jeder Fassung),
# damit alte Zeilen lesbar bleiben – geschrieben wird nur noch "markdown".
FORMAT = "markdown"
# Mehr packt der ZIP-Export nicht ein (die Anhänge eines Abschnitts können Filme sein).
EXPORT_MAX_BYTES = 2 * 1024 ** 3
# Anhänge, die eine Seite einbindet: /media/wiki/<pfad>. Der Pfad endet erst am Trennzeichen –
# Dateinamen mit Umlaut dürfen nicht abgeschnitten werden. Fragment (#w=…) und Abfrage gehören nicht dazu.
_FILE_REF_RE = re.compile(r"/media/wiki/([^\s\"'<>)\]?#]+)")
# Konflikt beim Speichern: zwei Leute an derselben Seite.
CONFLICT = ("Die Seite wurde inzwischen von jemand anderem gespeichert. Bitte die Seite neu laden und die "
            "Änderung noch einmal eintragen – der Verlauf zeigt die zwischenzeitliche Fassung.")


def slugify(title):
    s = title.strip().lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "seite"


def unique_slug(title, exclude_id=None):
    """Freie Adresse für einen Titel – auch frühere Adressen anderer Seiten bleiben gesperrt,
    damit ein alter Link nicht plötzlich auf einer fremden Seite landet."""
    base = slugify(title)
    slug, n = base, 2
    while True:
        row = (db.query("SELECT id FROM wiki_pages WHERE slug = ?", (slug,), one=True)
               or db.query("SELECT page_id AS id FROM wiki_slugs WHERE slug = ?", (slug,), one=True))
        if not row or row["id"] == exclude_id:
            return slug
        slug = f"{base}-{n}"
        n += 1


# --- Rechte ------------------------------------------------------------------

def _ancestor_ids(page):
    ids, cur, seen = [], page["parent_id"], set()
    while cur is not None and cur not in seen:
        ids.append(cur)
        seen.add(cur)
        row = db.query("SELECT parent_id FROM wiki_pages WHERE id = ?", (cur,), one=True)
        cur = row["parent_id"] if row else None
    return ids


# Seiten anlegen und bearbeiten (Stufe Redakteur, 01.11.2026): Ersteller- und Freigaberechte wirken ab Redakteur. Ein
# Mitglied liest und kommentiert; bearbeiten darf es nur Seiten, für die es selbst freigegeben ist – samt Unterseiten
# wie ein Redakteur (Wunsch des Nutzers vom 02.11.2026; vorher genau diese Seite, Entscheidung 2B vom 01.11.2026).
# Eigene Seiten aus der Zeit vor der Stufe bearbeitet es nicht mehr (bestehende Mitglieder bleiben Mitglied).
NUR_REDAKTION = "Seiten anlegen dürfen Redakteure und die Wiki-Verwaltung."
NUR_REDAKTION_DATEIEN = ("Dateien hochladen dürfen Redakteure, die Wiki-Verwaltung und Mitglieder, die eine Seite "
                         "bearbeiten dürfen.")
NUR_REDAKTION_VERSCHIEBEN = "Seiten verschieben dürfen Redakteure und die Wiki-Verwaltung."
# Verschieben (anderer Elternteil oder andere Stelle unter demselben) darf nur, wer die Seite auch in den Papierkorb legen
# dürfte (can_delete: Ersteller ab Redakteur, Wiki-Verwaltung) – Entscheidung des Nutzers vom 01.11.2026 nach der zweiten
# Durchsicht vor dem Merge. Eine Bearbeitungsfreigabe reicht zum Bearbeiten, nicht zum Umhängen: Sonst ließe sich eine
# fremde Seite unter eine eigene lesebeschränkte hängen und wäre für alle anderen verschwunden.
NUR_ERSTELLER_VERSCHIEBEN = ("Verschieben darf nur, wer die Seite auch in den Papierkorb legen darf – ihr Ersteller oder "
                             "die Wiki-Verwaltung.")
# Ersteller und Bearbeiter nur mit Stufe in der Strömipedia – wie die Auswahl in den Dialogen (users_for_sharing); ohne
# Stufe wirken weder die Rechte des Erstellers noch eine Freigabe (Kleinigkeiten 02.11.2026).
OHNE_STUFE_ERSTELLER = ("Dieses Konto hat keine Stufe in der Strömipedia und kann nicht Ersteller werden. Die Stufe "
                        "vergibt die Plattform-Verwaltung in der Leitstelle.")
OHNE_STUFE_BEARBEITER = ("%s keine Stufe in der Strömipedia – ohne sie wirkt die Freigabe nicht. Die Stufe vergibt die "
                         "Plattform-Verwaltung in der Leitstelle.")


def can_edit(page, user=None):
    """Bearbeiten dürfen die Wiki-Verwaltung, der Ersteller ab Redakteur und freigegebene Nutzer – Freigaben vererben
    sich auf Unterseiten, für Mitglieder wie für Redakteure (seit dem 02.11.2026)."""
    user = user or current_user()
    if not user or not nutzt("wiki", user):
        return False
    if verwaltet("wiki", user):
        return True
    if schreibt("wiki", user) and page["created_by"] == user["id"]:
        return True
    ids = [page["id"], *_ancestor_ids(page)]
    marks = ",".join("?" * len(ids))
    return bool(db.query(f"SELECT 1 FROM wiki_editors WHERE user_id = ? AND page_id IN ({marks})",
                         (user["id"], *ids), one=True))


def darf_hochladen(user=None):
    """Artikeldateien ablegen, drehen, zuschneiden: wer Seiten schreibt – ein Mitglied nur, wenn es mindestens eine
    Seite bearbeiten darf (seine Freigabe); sonst bräuchte es keine Dateien."""
    user = user or current_user()
    if not user or not nutzt("wiki", user):
        return False
    if schreibt("wiki", user):
        return True
    return bool(db.query("SELECT 1 FROM wiki_editors WHERE user_id = ? LIMIT 1", (user["id"],), one=True))


def restricted_ids(page):
    """Die beschränkten Seiten in der Ahnenreihe (leer = frei lesbar)."""
    ids = [page["id"], *_ancestor_ids(page)]
    marks = ",".join("?" * len(ids))
    # Auch Seiten im Papierkorb zählen: sonst verlöre eine gelöschte Seite ihre Beschränkung,
    # und ihre Versionen wären für jeden Angemeldeten lesbar.
    rows = db.query(f"SELECT id FROM wiki_pages WHERE id IN ({marks}) AND read_restricted = 1", ids)
    return ids, [r["id"] for r in rows]


def can_read(page, user=None):
    """Lesen darf jeder Angemeldete – außer die Seite (oder ein Abschnitt darüber) ist beschränkt.
    Dann nur die Wiki-Verwaltung, der Ersteller und die zum Bearbeiten freigegebenen Nutzer.
    Wer alles bearbeiten darf, muss alles lesen dürfen – sonst bearbeitete er blind."""
    user = user or current_user()
    if not user:
        return False
    if verwaltet("wiki", user):
        return True
    ids, restricted = restricted_ids(page)
    if not restricted:
        return True
    if page["created_by"] == user["id"]:
        return True
    marks = ",".join("?" * len(ids))
    if db.query(f"SELECT 1 FROM wiki_editors WHERE user_id = ? AND page_id IN ({marks})",
                (user["id"], *ids), one=True):
        return True
    # Wer den beschränkten Abschnitt selbst angelegt hat, darf ihn auch lesen.
    rmarks = ",".join("?" * len(restricted))
    return bool(db.query(f"SELECT 1 FROM wiki_pages WHERE id IN ({rmarks}) AND created_by = ?",
                         (*restricted, user["id"]), one=True))


def readable(rows):
    """Filtert eine Trefferliste auf das, was der angemeldete Nutzer lesen darf.
    Ohne beschränkte Seiten in der Datenbank ist das ein No-Op.

    Bringt eine Zeile schon "parent_id" und "created_by" mit, entfällt die Einzelabfrage je
    Treffer. Das wurde bisher mit "in r" geprüft – und das ging bei jeder Datenbankzeile
    daneben: sqlite3.Row durchsucht damit die WERTE, nicht die Spaltennamen. Der schnelle Weg
    wurde deshalb nie genommen, und jede Trefferliste lief Zeile für Zeile durch _get_page
    samt Ahnenlauf."""
    if not db.query("SELECT 1 FROM wiki_pages WHERE read_restricted = 1 LIMIT 1", one=True):
        return rows
    out = []
    for r in rows:
        spalten = set(r.keys()) if hasattr(r, "keys") else set()
        page = r if {"created_by", "parent_id"} <= spalten else _get_page(int(r["id"]))
        if page and can_read(page):
            out.append(r)
    return out


def can_delete(page, user=None):
    """Papierkorb, Wiederherstellen, endgültig löschen, Lesen einschränken, Bearbeiter freigeben: die Wiki-Verwaltung
    und der Ersteller ab Redakteur."""
    user = user or current_user()
    return bool(user and (verwaltet("wiki", user) or (schreibt("wiki", user) and page["created_by"] == user["id"])))


def is_public(page):
    """Öffentlich, wenn die Seite selbst freigegeben ist oder ein Vorfahre samt Unterseiten.
    Eine lesebeschränkte Seite bleibt in jedem Fall intern: die Beschränkung wiegt schwerer als
    die Freigabe eines Vorfahren, sonst käme sie durch eine spätere Freigabe ungefragt ins Netz."""
    # Die Beschränkung wird hier selbst nachgeschlagen – für die Seite UND ihre Vorfahren.
    # Früher galt nur die eigene Spalte, und auch die nur, wenn der Aufrufer sie mitgeladen
    # hatte: Die öffentliche Suche lud sie nicht und gab beschränkte Seiten preis.
    if restricted_ids(page)[1]:
        return False
    if page["is_public"]:
        return True
    ids = _ancestor_ids(page)
    if not ids:
        return False
    marks = ",".join("?" * len(ids))
    return bool(db.query(f"SELECT 1 FROM wiki_pages WHERE id IN ({marks}) AND is_public = 1 AND public_children = 1 "
                         "AND deleted_at IS NULL", ids, one=True))


def public_root(page):
    """Die Seite, über die die Freigabe läuft (für den öffentlichen Seitenbaum)."""
    if page["is_public"]:
        return page
    for aid in _ancestor_ids(page):
        a = db.query("SELECT * FROM wiki_pages WHERE id = ? AND deleted_at IS NULL", (aid,), one=True)
        if a and a["is_public"] and a["public_children"]:
            return a
    return None


def inherits_public(parent_id):
    """Wäre eine Seite unter parent_id ohne Login sichtbar? Veröffentlichen darf nur ein Administrator –
    das gilt auch für den Umweg „Unterseite in einem freigegebenen Abschnitt anlegen“."""
    if not parent_id:
        return False
    parent = db.query("SELECT * FROM wiki_pages WHERE id = ? AND deleted_at IS NULL", (parent_id,), one=True)
    if not parent:
        return False
    ids = [parent["id"], *_ancestor_ids(parent)]
    marks = ",".join("?" * len(ids))
    return bool(db.query(f"SELECT 1 FROM wiki_pages WHERE id IN ({marks}) AND is_public = 1 AND public_children = 1 "
                         "AND deleted_at IS NULL", ids, one=True))


BESCHRAENKUNG_VERLASSEN = ("Diese Seite liegt in einem lesebeschränkten Abschnitt. Dort herausverschieben darf "
                           "nur, wer die Beschränkung aufheben dürfte – der Ersteller des Abschnitts oder "
                           "die Wiki-Verwaltung.")
FREMDE_UNTERSEITEN = ("Darunter liegen %d Seiten, die andere angelegt haben. Die kann nur ihr Ersteller oder "
                      "die Wiki-Verwaltung löschen – bitte zuerst verschieben lassen.")


def _elternseite(parent_id):
    """Die Seite, unter die etwas gehängt werden soll – nur, wenn es sie gibt und der Aufrufer sie
    lesen darf. Die bloße Existenzprüfung von früher war ein Orakel („gibt es die Kennung 17?“),
    und sie erlaubte, fremde Seiten in beschränkte Abschnitte anderer zu hängen."""
    try:
        parent = _get_page(int(parent_id))
    except (TypeError, ValueError):
        return None
    return parent if parent and can_read(parent) else None


def _beschraenkung_verlassen(page, neuer_parent_id):
    """Verlässt die Seite mit diesem Elternwechsel den lesebeschränkten Abschnitt, in dem sie liegt?
    Danach wäre sie für alle Angemeldeten lesbar. Das darf nur, wer die Beschränkung selbst
    aufheben dürfte (set_restrict: Ersteller der beschränkten Seite oder Admin) – nicht jeder,
    der im Abschnitt zum Bearbeiten freigegeben ist. Die eigene Beschränkung der Seite zieht mit um."""
    _, beschraenkt = restricted_ids(page)
    sperren = [i for i in beschraenkt if i != page["id"]]
    if not sperren:
        return False
    oben_neu = set()
    if neuer_parent_id is not None:
        parent = _get_page(int(neuer_parent_id))
        if parent:
            oben_neu = {parent["id"], *_ancestor_ids(parent)}
    if any(i in oben_neu for i in sperren):
        return False                     # bleibt unter (mindestens) einer der bisherigen Sperren
    for rid in sperren:
        sperre = db.query("SELECT * FROM wiki_pages WHERE id = ?", (rid,), one=True)
        if sperre and not can_delete(sperre):
            return True
    return False


def _fremde_seiten(ids, nur_lebende=False, user=None):
    """Wie viele Seiten dieses Teilbaums der Nutzer nicht löschen dürfte. Die Wiki-Verwaltung:
    keine. Für alle anderen zählt je Seite die Erstellerregel – Papierkorb und endgültiges
    Löschen nähmen sonst mit, was andere geschrieben haben, auch Seiten, die der Löschende
    nicht einmal lesen darf. Für den Papierkorb zählen nur Seiten, die noch nicht darin liegen
    (nur_lebende): Was andere selbst schon hineingelegt haben, bleibt vom Verschieben unberührt."""
    user = user or current_user()
    if not user or verwaltet("wiki", user):
        return 0
    marks = ",".join("?" * len(ids))
    lebend = " AND deleted_at IS NULL" if nur_lebende else ""
    return db.query(f"SELECT COUNT(*) AS n FROM wiki_pages WHERE id IN ({marks}) AND created_by != ?{lebend}",
                    (*ids, user["id"]), one=True)["n"]


def _datei_vermerken(name, original, kind):
    """Eine abgelegte Artikeldatei eintragen – mit Art und Größe, wie die Anhangsliste sie zeigt."""
    try:
        groesse = os.path.getsize(os.path.join(current_app.config["MEDIA_DIR"], "wiki", name))
    except OSError:
        groesse = 0
    db.execute("INSERT INTO wiki_files (file, original_name, user_id, created_at, kind, size) VALUES (?,?,?,?,?,?)",
               (name, original, current_user()["id"], db.now(), kind, groesse))


# --- Hilfen --------------------------------------------------------------------

def _get_page(slug_or_id):
    where = "p.id = ?" if isinstance(slug_or_id, int) else "p.slug = ?"
    row = db.query(
        f"SELECT p.*, c.name AS created_by_name, c.avatar AS created_by_avatar, "
        f"u.name AS updated_by_name FROM wiki_pages p "
        f"LEFT JOIN users c ON c.id = p.created_by LEFT JOIN users u ON u.id = p.updated_by "
        f"WHERE {where} AND p.deleted_at IS NULL",
        (slug_or_id,), one=True)
    if row is None and not isinstance(slug_or_id, int):
        # Frühere Adresse: nach dem Umbenennen bleiben alte Links und Lesezeichen gültig.
        alias = db.query("SELECT page_id FROM wiki_slugs WHERE slug = ?", (slug_or_id,), one=True)
        if alias:
            return _get_page(int(alias["page_id"]))
    return row


def file_refs(content):
    """Alle Anhänge, die ein Seiteninhalt einbindet – als Pfad hinter /media/wiki/."""
    out = set()
    for m in _FILE_REF_RE.finditer(content or ""):
        # Erst dekodieren, dann prüfen – sonst schlüpft ein %2e%2e als Verzeichniswechsel durch.
        ref = unquote(m.group(1)).strip("/")
        if ref and ".." not in ref.split("/"):
            out.add(ref)
    return out


def sync_page_files(pid, content):
    """Verknüpfung Seite ↔ Anhang nachführen (Grundlage für file_is_public)."""
    db.execute("DELETE FROM wiki_page_files WHERE page_id = ?", (pid,))
    for ref in file_refs(content):
        db.execute("INSERT OR IGNORE INTO wiki_page_files (page_id, file) VALUES (?, ?)", (pid, ref))


# Interne Links: /stroemipedia/<slug> und – in Seiten und Fassungen von vor der Umbenennung (26.10.2026), die nicht
# umgeschrieben werden – /wiki/<slug>. Beide zählen gleich (Rückverweise, wiki_page_links).
_LINK_REF_RE = re.compile(r"\]\(\s*/(?:stroemipedia|wiki)/([A-Za-z0-9][A-Za-z0-9\-_]*)")
_ZAUN_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")


def _ohne_code(content):
    """Der Seiteninhalt ohne die Zeilen in Codeblöcken – eine Überschrift oder ":::"-Marke in einem Codebeispiel ist
    Text, kein Abschnitt."""
    raus, zaun = [], None
    for zeile in (content or "").split("\n"):
        m = _ZAUN_RE.match(zeile)
        if m:
            zaun = None if zaun and zeile.strip().startswith(zaun) else (zaun or m.group(1))
            raus.append("")
            continue
        raus.append("" if zaun else zeile)
    return "\n".join(raus)


def link_refs(content):
    """Alle Wiki-Seiten, auf die ein Inhalt verweist – als slug."""
    return {m.group(1).lower() for m in _LINK_REF_RE.finditer(content or "")}


# Synchronisierte Abschnitte sind ausgebaut (Auftrag des Nutzers vom 13.11.2026). Ihre Marken in vorhandenem Text löst
# sync_abschnitte_aufloesen auf: ":::baustein kennung" … ":::" verliert nur das Markenpaar, der Text bleibt, wo er steht;
# ":::einbau seite#kennung" + ":::" wird ein Link auf die Seite (Entscheidung des Nutzers: Link statt Kopie).
_MARKE_AUF_RE = re.compile(r"^:::[ \t]*([A-Za-z]+)[ \t]*(.*?)[ \t]*$")
_MARKE_ZU_RE = re.compile(r"^:::[ \t]*$")
_SYNC_MARKE_RE = re.compile(r"^[ \t]{0,3}:::[ \t]*(?:baustein|einbau)\b", re.MULTILINE | re.IGNORECASE)


def _md_linktext(text):
    return re.sub(r"([\\\[\]])", r"\\\1", text)


def _einbau_link(ziel):
    seite, _, kennung = ziel.partition("#")
    seite, kennung = seite.strip(), kennung.strip()
    row = db.query("SELECT title, slug FROM wiki_pages WHERE slug = ? COLLATE NOCASE AND deleted_at IS NULL",
                   (seite,), one=True) if seite else None
    if row is None and seite:
        row = db.query("SELECT p.title, p.slug FROM wiki_slugs s JOIN wiki_pages p ON p.id = s.page_id "
                       "WHERE s.slug = ? COLLATE NOCASE AND p.deleted_at IS NULL", (seite,), one=True)
    abschnitt = f"Abschnitt „{kennung}“" if kennung else "Abschnitt"
    if row is None:
        return f"→ {abschnitt} auf der Seite „{seite}“" if seite else f"→ {abschnitt}"
    return f"→ {abschnitt} auf der Seite [{_md_linktext(row['title'])}](/stroemipedia/{row['slug']})"


def sync_abschnitte_aufloesen(content):
    """Die Marken synchronisierter Abschnitte aus einem Seiteninhalt entfernen (siehe oben). Codeblöcke bleiben
    unberührt, verschachtelte ":::"-Abschnitte zählen mit wie im Renderer (splitFence). Wo eine Marke zwischen zwei
    Textzeilen wegfällt, bleibt eine Leerzeile – sonst wüchsen die Absätze zusammen; neben einer anderen Marke ("…:::",
    "|||") braucht es keine. Ohne Marken: unverändert."""
    if not content or not _SYNC_MARKE_RE.search(content):
        return content
    zeilen = content.split("\n")
    code = _ohne_code(content).split("\n")
    stapel, raus = [], []

    def text(z):
        return bool(z.strip()) and not re.match(r"^[ \t]{0,3}(?::::|\|\|\|[ \t]*$)", z)

    def luecke(i):
        if raus and text(raus[-1]) and i + 1 < len(zeilen) and text(zeilen[i + 1]):
            raus.append("")

    for i, z in enumerate(zeilen):
        rein = re.sub(r"^[ \t]{0,3}", "", z)
        if code[i] != z or not rein.startswith(":::"):
            raus.append(z)
            continue
        auf = _MARKE_AUF_RE.match(rein)
        if auf and not re.search(r":::[ \t]*$", rein[3:]):
            name = auf.group(1).lower()
            if name == "baustein":
                stapel.append(True)
                luecke(i)
            elif name == "einbau":
                stapel.append(True)
                if raus and text(raus[-1]):
                    raus.append("")
                raus.append(_einbau_link(auf.group(2)))
            else:
                stapel.append(False)
                raus.append(z)
        elif _MARKE_ZU_RE.match(rein) and stapel:
            if stapel.pop():
                luecke(i)
            else:
                raus.append(z)
        else:
            raus.append(z)
    return "\n".join(raus)


def sync_abschnitte_bestand_aufloesen():
    """Einmalig beim Start (mit db.DERIVED_VERSION 6): alle Seiten, auch im Papierkorb, ohne synchronisierte
    Abschnitte. Still – ohne Fassung im Verlauf (Entscheidung des Nutzers); die Versionsnummer zählt hoch, damit ein
    noch offener Editor nicht den alten Stand darüberschreibt. Beliebig oft wiederholbar."""
    with db.transaction():
        for r in db.query("SELECT id, content FROM wiki_pages WHERE content LIKE '%:::%'"):
            neu = sync_abschnitte_aufloesen(r["content"])
            if neu != r["content"]:
                db.execute("UPDATE wiki_pages SET content = ?, version = version + 1 WHERE id = ?", (neu, r["id"]))


def sync_page_links(pid, content):
    """Verknüpfung Seite → Seite nachführen (Grundlage für die Rückverweise)."""
    db.execute("DELETE FROM wiki_page_links WHERE page_id = ?", (pid,))
    for slug in link_refs(content):
        db.execute("INSERT OR IGNORE INTO wiki_page_links (page_id, target_slug) VALUES (?, ?)", (pid, slug))


# Die Verweistabelle hält fest, was im Text steht – also den Slug, der beim Schreiben galt. Nach
# einem Umbenennen ist das ein früherer Name der Seite, der nur noch in wiki_slugs steht. Aufgelöst
# wird deshalb erst beim Lesen, über alle Namen der Seite: genau so, wie auch der Link selbst beim
# Anklicken noch zur Seite führt. Die Tabelle umzuschreiben hielte nicht – sie ist aus den Texten
# abgeleitet, und das nächste Speichern der verweisenden Seite (oder ein Neuaufbau über
# db.DERIVED_VERSION) trüge wieder den alten Namen ein. Eindeutig ist das, weil unique_slug auch
# frühere Namen als vergeben behandelt: ein Name gehört immer genau einer Seite.
_ALLE_NAMEN = "SELECT slug FROM wiki_pages WHERE id = ? UNION SELECT slug FROM wiki_slugs WHERE page_id = ?"


def backfill_page_files():
    """Verknüpfungen aus vorhandenen Seiten aufbauen. Beliebig oft wiederholbar: die Tabelle ist
    vollständig aus den Seiteninhalten ableitbar und wird dabei komplett neu geschrieben.
    Ausgelöst über db.DERIVED_VERSION, sobald sich das Erkennen der Anhänge geändert hat."""
    with db.transaction():
        db.execute("DELETE FROM wiki_page_files")
        db.execute("DELETE FROM wiki_page_links")
        for p in db.query("SELECT id, content FROM wiki_pages"):
            sync_page_files(p["id"], p["content"])
            sync_page_links(p["id"], p["content"])


def _editors(pid):
    return db.query("SELECT u.id, u.name, u.email, u.gliederung FROM wiki_editors e JOIN users u ON u.id = e.user_id "
                    "WHERE e.page_id = ? ORDER BY u.name COLLATE NOCASE", (pid,))


def page_json(p):
    out = {k: p[k] for k in ("id", "title", "slug", "parent_id", "position", "created_by", "updated_by",
                             "created_at", "updated_at", "format", "is_public", "public_children", "version",
                             "icon", "is_template", "read_restricted")}
    for k in ("created_by_name", "updated_by_name"):
        if k in p:
            out[k] = p[k]
    if "created_by_avatar" in p:
        out["created_by_avatar"] = avatar_url(p["created_by_avatar"])
    out["effective_public"] = is_public(p)
    out["content"] = p["content"]
    # Breite und Höhe der eingebundenen Bilder für die Leseansicht (markdown.js, Audit vom 04.12.2026 A3).
    out["bildmasse"] = wiki_bildmasse(current_app.config["MEDIA_DIR"], file_refs(p["content"]))
    out["can_edit"] = can_edit(p)
    out["can_delete"] = can_delete(p)
    out["can_share"] = can_delete(p)      # Freigabe zum Bearbeiten: Ersteller ab Redakteur oder Wiki-Verwaltung
    out["can_publish"] = verwaltet("wiki")       # Veröffentlichen: nur die Wiki-Verwaltung
    # Unterseite anlegen und Duplizieren: ab Redakteur, in einem für alle Angemeldeten freigegebenen Abschnitt nur die
    # Wiki-Verwaltung (wie create_page/duplicate_page) – die Oberfläche rechnet Stufe und Abschnitt nicht selbst nach.
    # Duplizieren legt die Kopie neben die Seite, zählt also der Abschnitt der Elternseite (Rechte-Befund B1).
    verwaltung = verwaltet("wiki")
    out["can_create"] = schreibt("wiki") and (verwaltung or not inherits_public(p["id"]))
    out["can_duplicate"] = schreibt("wiki") and (verwaltung or not inherits_public(p["parent_id"]))
    if out["can_share"]:
        out["editors"] = _editors(p["id"])
    out["comment_count"] = db.query("SELECT COUNT(*) AS n FROM wiki_comments WHERE page_id = ? AND resolved = 0",
                                    (p["id"],), one=True)["n"]
    me = current_user()
    out["favorite"] = bool(me and db.query("SELECT 1 FROM wiki_favorites WHERE user_id = ? AND page_id = ?",
                                           (me["id"], p["id"]), one=True))
    out["watch"] = bool(me and db.query("SELECT 1 FROM wiki_watches WHERE user_id = ? AND page_id = ?",
                                        (me["id"], p["id"]), one=True))
    # Je verweisender Seite einmal: nennt ein Text die Seite unter altem und neuem Namen, zählt
    # sie trotzdem nur einmal – so wie in der Liste der Rückverweise.
    out["backlink_count"] = db.query(
        "SELECT COUNT(DISTINCT q.id) AS n FROM wiki_page_links l JOIN wiki_pages q ON q.id = l.page_id "
        f"WHERE l.target_slug IN ({_ALLE_NAMEN}) AND q.id != ? AND q.deleted_at IS NULL",
        (p["id"], p["id"], p["id"]), one=True)["n"]
    return out


def _is_descendant(page_id, candidate_parent):
    seen = set()
    cur = candidate_parent
    while cur is not None and cur not in seen:
        if cur == page_id:
            return True
        seen.add(cur)
        row = db.query("SELECT parent_id FROM wiki_pages WHERE id = ?", (cur,), one=True)
        cur = row["parent_id"] if row else None
    return False


# Kennzeichen einer Bearbeitung: Der Editor würfelt es beim Öffnen aus (16 Bytes Zufall, hexadezimal
# geschrieben) und schickt es bei jedem Speichern mit. Zeichenvorrat und Länge sind eng gefasst –
# alles andere gilt als kein Kennzeichen und bekommt damit eine eigene Fassung.
SITZUNG_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")

# So lange bleibt es nach einer Änderung still: Wer dieselbe Seite kurz hintereinander mehrfach
# bearbeitet (Editor zu, Editor auf), schreibt zwar jedes Mal eine eigene Fassung, schickt den
# Beobachtern aber nur eine Nachricht. Der Verlauf und die Post folgen also verschiedenen Regeln –
# der Verlauf soll vollständig sein, die Post nicht lästig.
MELDUNG_RUHE_SEK = 10 * 60


def _sekunden_her(frueher, jetzt):
    """Abstand zweier Zeitstempel in Sekunden; bei unlesbaren Werten unendlich."""
    try:
        return abs((datetime.fromisoformat(jetzt) - datetime.fromisoformat(frueher)).total_seconds())
    except (TypeError, ValueError):
        return float("inf")


class _Fassungskonflikt(Exception):
    """Die Seite wurde zwischen Prüfung und Schreiben von jemand anderem gespeichert."""


def _sitzung(d):
    """Das Bearbeitungs-Kennzeichen aus dem Rumpf – oder None, wenn keines taugt."""
    s = d.get("sitzung")
    return s if isinstance(s, str) and SITZUNG_RE.match(s) else None


def _revision(pid, title, content, fmt, uid, ts, sitzung=None, alt_zwischenstand=False):
    """Legt eine Fassung im Verlauf an. Liefert True, wenn wirklich eine neue entstanden ist.

    Speichert der Editor mit Kennzeichen, wird die Fassung DERSELBEN Bearbeitung
    fortgeschrieben: der Verlauf zeigt eine Fassung je Bearbeitung, nicht je Tastendruck.
    Eine neue Bearbeitung bringt ein neues Kennzeichen mit und legt damit immer eine eigene
    Fassung an – der Stand von vorher bleibt also stehen, auch wenn beide kurz aufeinander
    folgen. Ohne Kennzeichen (Wiederherstellen, Anlegen, Zugriffe von außerhalb des Editors)
    entsteht ebenfalls immer eine eigene Fassung.

    alt_zwischenstand ist der Übergangsfall: Ein Browser, der die Anwendung vor der Umstellung
    geladen hat, kennt kein Kennzeichen und schickt stattdessen "still". Er behält die alte
    Regel (dieselbe Person, kurz hintereinander), denn sonst legte jeder seiner Zwischenstände
    eine eigene Fassung an und verdrängte über MAX_REVISIONS den ganzen Verlauf der Seite. Die
    Oberfläche lädt ihre Skripte ohne Versionsstempel und wechselt Seiten ohne Neuladen – ein
    offener Reiter läuft also mit den alten Skripten weiter, bis jemand neu lädt. Der Zweig darf
    weg, sobald es solche Reiter nicht mehr gibt."""
    if sitzung or alt_zwischenstand:
        letzte = db.query("SELECT id, user_id, sitzung, created_at FROM wiki_revisions WHERE page_id = ? "
                          "ORDER BY id DESC LIMIT 1", (pid,), one=True)
        gehoert_dazu = letzte and letzte["user_id"] == uid and (
            letzte["sitzung"] == sitzung if sitzung
            # Der alte Weg schreibt nur Fassungen fort, die selbst ohne Kennzeichen entstanden
            # sind: sonst könnte ein Reiter mit den alten Skripten die Fassung einer laufenden
            # Bearbeitung überschreiben – genau das, was hier abgeschafft werden soll.
            else letzte["sitzung"] is None
            and _sekunden_her(letzte["created_at"], ts) < MELDUNG_RUHE_SEK)
        if gehoert_dazu:
            db.execute("UPDATE wiki_revisions SET title = ?, content = ?, format = ?, created_at = ? WHERE id = ?",
                       (title, content, fmt, ts, letzte["id"]))
            return False
    db.execute("INSERT INTO wiki_revisions (page_id, title, content, format, user_id, created_at, sitzung) "
               "VALUES (?,?,?,?,?,?,?)",
               (pid, title, content, fmt, uid, ts, sitzung))
    # Jede Fassung wird vollständig gespeichert; ohne Obergrenze wächst der Verlauf einer viel
    # bearbeiteten Seite unbegrenzt. 0 in MAX_REVISIONS hebt die Grenze auf.
    keep = current_app.config.get("MAX_REVISIONS") or 0
    if keep > 0:
        db.execute("DELETE FROM wiki_revisions WHERE page_id = ? AND id NOT IN "
                   "(SELECT id FROM wiki_revisions WHERE page_id = ? ORDER BY id DESC LIMIT ?)",
                   (pid, pid, keep))
    return True


# --- Baum, Suche, Seiten --------------------------------------------------------

@bp.get("/tree")
@wiki_required
def tree():
    uid = current_user()["id"]
    rows = db.query(
        "SELECT p.id, p.title, p.slug, p.parent_id, p.position, p.updated_at, p.created_by, p.is_public, "
        "       p.public_children, p.icon, p.is_template, p.read_restricted, "
        "       (f.page_id IS NOT NULL) AS favorite "
        "FROM wiki_pages p LEFT JOIN wiki_favorites f ON f.page_id = p.id AND f.user_id = ? "
        "WHERE p.deleted_at IS NULL ORDER BY p.position, p.title COLLATE NOCASE", (uid,))
    rows = readable(rows)
    _baum_rechte(rows)
    return jsonify(pages=rows)


def _freigegebene_abschnitte(rows):
    """Die Kennungen der Baumzeilen, unter denen eine neue Seite für alle Angemeldeten lesbar wäre – inherits_public für
    den ganzen Baum auf einmal: die Seite selbst oder ein Vorfahr ist samt Unterseiten freigegeben."""
    eltern = {r["id"]: r["parent_id"] for r in rows}
    abschnitte = {r["id"] for r in rows if r["is_public"] and r["public_children"]}
    out = set()
    for r in rows:
        cur, gesehen = r["id"], set()
        while cur is not None and cur not in gesehen:
            if cur in abschnitte:
                out.add(r["id"])
                break
            gesehen.add(cur)
            cur = eltern.get(cur)
    return out


def _baum_rechte(rows):
    """can_edit, can_delete und can_create je Baumzeile – dieselben Regeln wie can_edit/can_delete/page_json, aber für den
    ganzen Baum mit einer Abfrage der eigenen Freigaben statt einer Ahnenkette je Seite. So zeigt das Zeilenmenü nur, was
    geht: can_create (Unterseite anlegen, „+“) nicht in einem für alle Angemeldeten freigegebenen Abschnitt, außer für die
    Wiki-Verwaltung (Rechte-Befund B1); Duplizieren richtet sich nach can_create der Elternzeile (wiki.js)."""
    me = current_user()
    if verwaltet("wiki", me):
        for r in rows:
            r["can_edit"] = r["can_delete"] = r["can_create"] = True
        return
    redaktion = schreibt("wiki", me)
    frei = {f["page_id"] for f in db.query("SELECT page_id FROM wiki_editors WHERE user_id = ?", (me["id"],))}
    eltern = {r["id"]: r["parent_id"] for r in rows}
    abschnitte = _freigegebene_abschnitte(rows) if redaktion else set()
    for r in rows:
        eigen = redaktion and r["created_by"] == me["id"]
        r["can_delete"] = eigen
        r["can_create"] = redaktion and r["id"] not in abschnitte
        if eigen or r["id"] in frei:
            r["can_edit"] = True
            continue
        geerbt, cur, gesehen = False, eltern.get(r["id"]), set()
        while cur is not None and cur not in gesehen:     # Freigaben vererben sich, auch für Mitglieder
            if cur in frei:
                geerbt = True
                break
            gesehen.add(cur)
            cur = eltern.get(cur)
        r["can_edit"] = geerbt


def _like(term):
    r"""LIKE-Muster mit escapten Platzhaltern: „50 %“ soll nicht alles finden."""
    esc = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{esc}%"


# Treffer je Antwort: die Vorschläge unter dem Suchfeld und – mit alle=1 – die Trefferseite im Inhalt (Befund F1 der
# Critique vom 04.12.2026, Entscheidung „Trefferseite im Inhalt“). Gezählt wird bis zur Grenze der Kandidaten (SQL).
SUCHE_VORSCHLAEGE, SUCHE_SEITE, SUCHE_KANDIDATEN = 30, 100, 200


def _suchbegriffe(q):
    return [t for t in re.split(r"\s+", q) if t][:6]


# --- Klartext für die Ausschnitte der Suche ----------------------------------------------------------------------------
# Befund F5 der Critique vom 04.12.2026: Die Ausschnitte zeigten Markdown-Rohtext – „![Alt](/media/wiki/….jpg)“,
# „# Titel“, „**fett**“, Tabellenstriche, „:::“-Marken. klartext() macht aus dem Seiteninhalt den Text, den der Leser im
# Artikel sieht, nach der Schreibweise, die markdown.js liest und der Editor schreibt. Kein Markdown-Parser: Regeln je
# Zeile und je Auszeichnung, vorkompiliert; was keine Regel trifft, bleibt als Text stehen.
_KT_SCHUTZ_RE = re.compile("\ue000(\\d+)\ue001")
_KT_CODE_RE = re.compile(r"(`{1,20})(?!`)([^\n]{1,1000}?)(?<!`)\1(?!`)")
_KT_ESCAPE_RE = re.compile(r"\\([!-/:-@\[-`{-~])")
_KT_MARKE_RE = re.compile(r"^[ \t]{0,3}:::[ \t]*([A-Za-z]*)(.*)$")
_KT_SPALTEN_RE = re.compile(r"^[ \t]*\|\|\|[ \t]*$")
_KT_LINIE_RE = re.compile(r"^[ \t]{0,3}([-*_=])(?:[ \t]*\1){2,}[ \t]*$")          # ---, ***, Setext-Unterstrich ===
_KT_TRENNZEILE_RE = re.compile(r"^[ \t]*\|?(?:[ \t]*:?-+:?[ \t]*\|)+(?:[ \t]*:?-+:?[ \t]*)?$")
_KT_VERWEISZIEL_RE = re.compile(r"^[ \t]{0,3}\[[^\]\n]+\]:[ \t]*\S")
_KT_TITEL_RE = re.compile(r"^[ \t]{0,3}#[ \t]+")
_KT_ZITAT_RE = re.compile(r"^[ \t]{0,3}(?:>[ \t]?)+")
_KT_HINWEIS_RE = re.compile(r"^\[![A-Za-z]+\][+-]?[ \t]*")                          # „> [!NOTE]“ aus fremden Exporten
_KT_UEBERSCHRIFT_RE = re.compile(r"^[ \t]{0,3}#{1,6}(?:[ \t]+|$)")
_KT_RAUTEN_RE = re.compile(r"[ \t]+#+[ \t]*$")
_KT_LISTE_RE = re.compile(r"^[ \t]*(?:[-*+]|\d{1,9}[.)])[ \t]+(?:\[[ xX]\][ \t]+)?")
_KT_ZELLMARKE_RE = re.compile(r"^[ \t]*@(?:cols|rows)=\d+:")                      # verbundene Zellen
_KT_AUTOLINK_RE = re.compile(r"<((?:https?|ftp|mailto):[^\s<>]*)>", re.IGNORECASE)
# Ziel eines Links oder Bildes: Adresse (auch in <…> oder mit einem Klammerpaar darin), dahinter ein Titel.
_KT_ZIEL = r"\(\s*(?:<[^>\n]*>|[^()\s]*(?:\([^()\s]*\)[^()\s]*)*)(?:\s+(?:\"([^\"\n]*)\"|'([^'\n]*)'))?\s*\)"
_KT_BILD_RE = re.compile(r"!\[([^\]\n]{0,500})\]" + _KT_ZIEL)
_KT_LINK_RE = re.compile(r"\[([^\]\n]{0,500})\](?:" + _KT_ZIEL + r"|\[[^\]\n]{0,500}\])")
_KT_INLINE_CALLOUT_RE = re.compile(r":::[ \t]*(\w{1,20})[ \t]+([^\n]{0,500}?)[ \t]*:::")
_KT_TAG_RE = re.compile(r"</?([A-Za-z][A-Za-z0-9-]*)(?:\s[^<>]*)?/?>")
_KT_BLOCKTAGS = {"br", "p", "div", "li", "ul", "ol", "td", "th", "tr", "table", "details", "summary", "hr",
                 "blockquote", "figure", "figcaption", "h1", "h2", "h3", "h4", "h5", "h6", "pre"}
_KT_FARBE_RE = re.compile(r"\{\{(?:rot|blau|gruen|grau|gelb):([^}\n]{1,200})\}\}")
_KT_STATUS_RE = re.compile(r"\{status:([^}\n]{1,40})\}")
# Auszeichnungen wie im Renderer (markdown.js, MARKS): Inhalt ohne weitere Auszeichnung, ohne Leerraum am Rand.
# Spannen, die bis zum Zeilenende suchen könnten, sind begrenzt (500 Zeichen) – sonst kostete eine Zeile voller
# öffnender Zeichen ohne Gegenstück („**“, „[“) quadratisch viel Zeit, und das bei jedem Tastendruck in der Suche.
_KT_INHALT = r"([^\s=+~^*_`\[\]\n](?:[^=+~^*_`\[\]\n]*[^\s=+~^*_`\[\]\n])?)"
_KT_AUSZEICHNUNG_RE = [
    re.compile(r"\*\*(?=\S)([^\n]{1,500}?)(?<=\S)\*\*"),
    re.compile(r"(?<!\w)__(?=\S)([^\n]{1,500}?)(?<=\S)__(?!\w)"),
    re.compile(r"~~(?=\S)([^\n]{1,500}?)(?<=\S)~~"),
    re.compile(r"\+\+" + _KT_INHALT + r"\+\+"),
    re.compile(r"==" + _KT_INHALT + r"=="),
    re.compile(r"\*(?=\S)([^\n*]+?)(?<=\S)\*"),
    re.compile(r"(?<!\w)_(?=\S)([^\n_]+?)(?<=\S)_(?!\w)"),
    re.compile(r"\^([^\s=+~^*_`\[\]\n]+)\^"),
    re.compile(r"(?<!~)~([^\s=+~^*_`\[\]\n]+)~(?!~)"),
]
_KT_CALLOUTS = {"info", "warning", "success", "danger", "note", "tip"}           # wie CALLOUTS in markdown.js


def _ohne_kommentare(text):
    """HTML-Kommentare entfernen – mit find statt Regex, damit viele „<!--“ ohne Ende nicht quadratisch kosten."""
    if "<!--" not in text:
        return text
    teile, i = [], 0
    while True:
        a = text.find("<!--", i)
        e = text.find("-->", a + 4) if a >= 0 else -1
        if a < 0 or e < 0:
            teile.append(text[i:])
            return " ".join(teile)
        teile.append(text[i:a])
        i = e + 3


def klartext(content, bildtext=False):
    """Der lesbare Text eines Seiteninhalts für die Ausschnitte der Suche. Weg fallen die Titelzeile (eine „# …“ als erste
    Zeile – der Treffer nennt den Titel schon), Überschriftenrauten, Zitat- und Listenmarken samt Kästchen, Tabellenstriche
    und Trennzeilen (Zellen und Zeilen trennt „ · “), Trennlinien, alle „:::“-Marken (Callouts samt Emoji und Farbe, Spalten mit „|||“, Inhaltsverzeichnis,
    Unterseiten, Seitenumbruch, Ausrichtung – vom Klappbox-Titel bleibt der Text), Auszeichnungen (** __ * _ ~~ ++ == ^ ~,
    Code, Farbe {{rot:…}}, Status {status:…} – der Text bleibt), HTML-Tags und -Kommentare, Verweisziele. Links werden zu
    ihrem Text, Bilder fallen ganz weg (die Bildunterschrift aus dem Titel bleibt, sie steht auch im Artikel) – mit
    bildtext=True steht ihr Alt-Text an ihrer Stelle. Codeblöcke bleiben Wort für Wort, nur ohne Zaun; ein mit „\\“
    geschütztes Zeichen bleibt als Zeichen. Leerraum wird zu einem Leerzeichen."""
    schutz = []

    def schuetzen(text):
        schutz.append(text)
        return f"\ue000{len(schutz) - 1}\ue001"

    zeilen, zaun, erste, tabelle = [], None, True, False
    for z in re.sub("[\ue000\ue001\r]", "", content or "").split("\n"):
        m = _ZAUN_RE.match(z)
        if zaun:
            if m and m.group(1)[0] == zaun[0] and len(m.group(1)) >= len(zaun) and not z.strip()[len(m.group(1)):].strip():
                zaun = None
            else:
                zeilen.append(schuetzen(z))
            continue
        if m:
            zaun = m.group(1)
            continue
        if erste and z.strip():
            erste = False
            if _KT_TITEL_RE.match(z):
                continue
        z = _KT_CODE_RE.sub(lambda c: schuetzen(c.group(2).strip().replace("\\|", "|")), z)
        z = _KT_ESCAPE_RE.sub(lambda e: schuetzen(e.group(1)), z)
        marke = _KT_MARKE_RE.match(z)
        if marke:
            name, rest = marke.group(1).lower(), marke.group(2).strip()
            if name in _KT_CALLOUTS and rest.endswith(":::") and len(rest) > 3:
                z = rest[:-3]                                     # einzeiliger Callout: „:::info Text :::“
            elif name == "accordion":
                z = rest                                          # Rauten eines Titels fallen unten mit weg
            else:
                continue
        if (_KT_SPALTEN_RE.match(z) or _KT_LINIE_RE.match(z) or _KT_TRENNZEILE_RE.match(z)
                or _KT_VERWEISZIEL_RE.match(z)):
            continue
        z = _KT_ZITAT_RE.sub("", z)
        z = _KT_HINWEIS_RE.sub("", z)
        if _KT_UEBERSCHRIFT_RE.match(z):
            z = _KT_RAUTEN_RE.sub("", _KT_UEBERSCHRIFT_RE.sub("", z))
        z = _KT_LISTE_RE.sub("", z)
        if z.lstrip().startswith("|"):
            zellen = [_KT_ZELLMARKE_RE.sub("", c).strip() for c in z.strip().strip("|").split("|")]
            z = ("· " if tabelle else "") + " · ".join(c for c in zellen if c)
            tabelle = True                                        # die nächste Zeile derselben Tabelle schließt mit „·“ an
        else:
            tabelle = False
        zeilen.append(z.rstrip("\\"))                             # „\“ am Zeilenende: harter Umbruch

    text = _ohne_kommentare("\n".join(zeilen))
    text = _KT_AUTOLINK_RE.sub(r"\1", text)

    def bild(m):
        unterschrift = m.group(2) or m.group(3) or ""
        alt = m.group(1) if bildtext and not ist_schmuckbild(m.group(1)) else ""      # die Marke ist keine Beschreibung
        return " ".join(t for t in (alt, unterschrift) if t) or " "
    text = _KT_BILD_RE.sub(bild, text)
    text = _KT_LINK_RE.sub(r"\1", text)
    text = _KT_INLINE_CALLOUT_RE.sub(lambda m: m.group(2) if m.group(1).lower() in _KT_CALLOUTS else m.group(0), text)
    text = _KT_TAG_RE.sub(lambda m: " " if m.group(1).lower() in _KT_BLOCKTAGS else "", text)
    text = _KT_FARBE_RE.sub(r"\1", text)
    text = _KT_STATUS_RE.sub(r"\1", text)
    for muster in _KT_AUSZEICHNUNG_RE:
        text = muster.sub(r"\1", text)
    text = html.unescape(text)
    text = _KT_SCHUTZ_RE.sub(lambda m: schutz[int(m.group(1))] if int(m.group(1)) < len(schutz) else "", text)
    return re.sub(r"\s+", " ", text).strip()


# Länge eines Ausschnitts: bis zu 60 Zeichen vor dem Suchbegriff, 140 ab ihm – ohne Treffer im Text die ersten 160. Damit
# er nicht mitten im Wort anfängt oder aufhört, rückt er bis zu 20 Zeichen an die nächste Wortgrenze.
AUSSCHNITT_VOR, AUSSCHNITT_AB, AUSSCHNITT_ANFANG, AUSSCHNITT_SPIEL = 60, 140, 160, 20
# Mehr vom Inhalt liest der Ausschnitt nicht: Die Anleitungsartikel haben wenige zehntausend Zeichen; die Grenze hält eine
# übergroße Seite davon ab, jede Suche auszubremsen, die sie trifft (steht das Wort erst dahinter: der Anfang).
AUSSCHNITT_LESEN = 200_000


def _fundstelle(text, terms):
    low = text.lower()
    return min([i for i in (low.find(t.lower()) for t in terms) if i >= 0], default=-1)


def _ausschnitt(content, terms):
    """Kurzer Textausschnitt für Vorschläge und Trefferseite, aus dem Klartext (klartext): um den ersten Suchbegriff, der
    im Text steht. Steht er nur im Alt-Text eines Bildes, zählt dieser mit – sonst wäre nicht zu sehen, warum die Seite
    trifft. Steht er nur im Titel oder in einer Adresse (Bild, Link), der Anfang des Texts (bis zum 04.12.2026 blieb der
    Ausschnitt dann in der Suche des Lesemodus leer). Gelesen werden höchstens AUSSCHNITT_LESEN Zeichen."""
    content = (content or "")[:AUSSCHNITT_LESEN]
    text = klartext(content)
    hit = _fundstelle(text, terms)
    if hit < 0 and "![" in content:
        mit_alt = klartext(content, bildtext=True)
        if _fundstelle(mit_alt, terms) >= 0:
            text = mit_alt
            hit = _fundstelle(text, terms)
    if hit < 0:
        start, ende, mindestens = 0, AUSSCHNITT_ANFANG, 0
    else:
        start, ende = max(0, hit - AUSSCHNITT_VOR), hit + AUSSCHNITT_AB
        mindestens = hit + max(len(t) for t in terms)
        if start and text[start - 1] != " ":
            leer = text.find(" ", start, min(hit, start + AUSSCHNITT_SPIEL))
            if leer >= 0:
                start = leer + 1
    if ende < len(text) and text[ende] != " ":
        leer = text.rfind(" ", max(mindestens, ende - AUSSCHNITT_SPIEL), ende)
        if leer >= 0:
            ende = leer
    return ("…" if start else "") + text[start:ende].strip() + ("…" if len(text) > ende else "")


@bp.get("/search")
@wiki_required
def search():
    """Mehrwortsuche: jedes Wort muss vorkommen (Titel oder Inhalt). Treffer im Titel zuerst,
    danach die mit den meisten Wörtern im Titel. gesamt: alle lesbaren Treffer (mehr: die Kandidaten
    reichten bis an ihre Grenze, es können noch mehr sein); alle=1 liefert bis zu 100 statt 30."""
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify(results=[])
    terms = _suchbegriffe(q)

    where = " AND ".join(["(title LIKE ? ESCAPE '\\' OR content LIKE ? ESCAPE '\\')"] * len(terms))
    order = " + ".join(["(title LIKE ? ESCAPE '\\')"] * len(terms))
    args = []
    for t in terms:
        args += [_like(t), _like(t)]
    args += [_like(t) for t in terms]
    rows = db.query(
        f"SELECT id, title, slug, content, format, updated_at FROM wiki_pages "
        f"WHERE deleted_at IS NULL AND {where} "
        f"ORDER BY ({order}) DESC, updated_at DESC, title COLLATE NOCASE LIMIT {SUCHE_KANDIDATEN}", args)

    results = [{"id": r["id"], "title": r["title"], "slug": r["slug"], "terms": terms} for r in rows]
    # Erst die Rechte, dann die Grenze: Sonst verdrängten beschränkte Treffer die sichtbaren. Den Ausschnitt bekommen nur
    # die Treffer, die hinausgehen – der Klartext kostet je Seite einen Lauf über den ganzen Inhalt.
    lesbar = readable(results)
    grenze = SUCHE_SEITE if request.args.get("alle") == "1" else SUCHE_VORSCHLAEGE
    inhalt = {r["id"]: r["content"] for r in rows}
    for r in lesbar[:grenze]:
        r["snippet"] = _ausschnitt(inhalt[r["id"]], terms)
    return jsonify(results=lesbar[:grenze], terms=terms, gesamt=len(lesbar), mehr=len(rows) >= SUCHE_KANDIDATEN)


@bp.get("/pages/<slug>")
@wiki_required
def get_page(slug):
    p = _get_page(slug)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    # Besuch vermerken – Grundlage für „Zuletzt besucht“ auf der Startseite. Nicht bei leise=1: So holt das
    # Live-Nachziehen die Seite, und das ist kein neuer Besuch.
    if not request.args.get("leise"):
        db.execute("INSERT INTO wiki_views (user_id, page_id, seen_at) VALUES (?,?,?) "
                   "ON CONFLICT(user_id, page_id) DO UPDATE SET seen_at = excluded.seen_at",
                   (current_user()["id"], p["id"], db.now()))
    return jsonify(page=page_json(p))


_UEBERSCHRIFT_RE = re.compile(r"^ {0,3}#{1,6}(?:[ \t]|$)")


@bp.get("/pages/<int:pid>/verzeichnis")
@wiki_required
def verzeichnis(pid):
    """Die Überschriftenzeilen aller lesbaren Unterseiten über alle Ebenen – für das Inhaltsverzeichnis einer Seite ohne
    eigenen Text (Wunsch des Nutzers vom 13.11.2026). Nur die Zeilen: Den Baum kennt der Browser schon, und die Anker der
    Abschnitte bildet er wie beim Lesen der Unterseite selbst (MD.titelzeileHeraus, MD.buildToc: die Überschrift 1 gleich
    dem Titel ist der Seitentitel, jede weitere zählt als h2 – seit Plan Phase 6 unabhängig davon, ob sie vorn steht)."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    kinder = {}
    for r in db.query("SELECT * FROM wiki_pages WHERE deleted_at IS NULL"):
        kinder.setdefault(r["parent_id"], []).append(r)
    unter, stapel, gesehen = [], [pid], {pid}
    while stapel:
        for r in kinder.get(stapel.pop(), []):
            if r["id"] not in gesehen:
                gesehen.add(r["id"])
                unter.append(r)
                stapel.append(r["id"])
    seiten = []
    for r in readable(unter):
        zeilen = _ohne_code(r["content"]).split("\n")
        seiten.append({"id": r["id"], "ueberschriften": [z.strip() for z in zeilen if _UEBERSCHRIFT_RE.match(z)]})
    return jsonify(seiten=seiten)


# --- Bilder ohne Beschreibung (Audit vom 07.12.2026, A17) --------------------------------------------------------------
# 205 von 747 Artikelbildern der Produktion hatten keinen brauchbaren Alternativtext: leer und ohne Bildunterschrift oder
# nur der Dateiname. Entscheidung des Nutzers vom 07.12.2026: Der Editor fragt nach dem Einfügen nach der
# „Bildbeschreibung“ (wiki.js), und eine Liste zeigt je Seite die Bilder, denen sie fehlt.
# Ein Bild, das nichts zeigt, was der Text nicht sagt (Schmuckbild), trägt als Beschreibung genau dieses Wort:
# ![Schmuckbild](bild.jpg). Die Leseansicht gibt es mit leerem alt aus (markdown.js, MD.istSchmuckbild), in der Liste fehlt
# es. Die Marke steht im Alternativtext, weil der alles übersteht, was mit dem Text geschieht – Editor, „Als Markdown
# kopieren“, Markdown- und ZIP-Export, Import; ein Zusatz an der Adresse ginge bei jeder Änderung am Bild (Breite, Drehen,
# Ersetzen) verloren, ein Bildtitel im Editor.
SCHMUCKBILD = "Schmuckbild"
# Bild-Schreibweise wie imageOccurrences in wiki.js, dazu der Titel (= Bildunterschrift) und rohes <img>.
_BILD_MD_RE = re.compile(r'!\[((?:\\.|[^\]\\])*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)')
_BILD_HTML_RE = re.compile(r"<img\b[^<>]*>", re.IGNORECASE)
_BILD_ATTR_RE = re.compile(r"""\b(alt|src)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""", re.IGNORECASE)
# Was als ![…](…) im Text steht, aber kein Bild ist: Video und Ton (NICHT_BILD in wiki.js) und HTML-Bausteine.
_KEIN_BILD_RE = re.compile(r"\.(?:mp4|m4v|mov|webm|mp3|m4a|ogg|oga|wav|html)(?:\?[^#]*)?(?:#.*)?$", re.IGNORECASE)
_BILDENDUNG_RE = re.compile(r"\.(?:jpe?g|png|gif|webp|avif|heic|heif|svg|bmp|tiff?)$", re.IGNORECASE)
# Namen, wie Kameras, Telefone und Bildschirmfotos sie vergeben – oder nur Ziffern und Trennzeichen, eine Prüfsumme.
_KAMERANAME_RE = re.compile(
    r"(?:(?:img|dsc[nf]?|pxl|mvimg|gopr|dji|cimg|sam|p)[-_ ]?\d{3,}[\w.() -]*"
    r"|(?:screenshot|bildschirmfoto|whatsapp image|signal|image|photo|scan)[-_ ]?\d[\w.:() -]*"
    r"|image|unnamed|untitled|unbenannt|[\d\s._-]+|[0-9a-f]{12,})", re.IGNORECASE)
_INLINE_CODE_RE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)")


def ist_schmuckbild(alt):
    return (alt or "").strip().casefold() == SCHMUCKBILD.casefold()


def _code_maskiert(content):
    """Der Inhalt mit Leerzeichen an der Stelle von Codeblöcken und `Code` – gleich lang, Zeile für Zeile. Ein Beispiel
    „![…](…)“ im Code ist kein Bild (wie codeMaske in wiki.js)."""
    raus, zaun = [], None
    for zeile in (content or "").split("\n"):
        m = _ZAUN_RE.match(zeile)
        if m:
            zaun = None if zaun and zeile.strip().startswith(zaun) else (zaun or m.group(1))
            raus.append(" " * len(zeile))
        elif zaun:
            raus.append(" " * len(zeile))
        else:
            raus.append(_INLINE_CODE_RE.sub(lambda c: " " * len(c.group(0)), zeile))
    return "\n".join(raus)


def _kursivzeile(zeile):
    """Besteht die Zeile nur aus einem kursiven Stück („*Text*“, „_Text_“, auch fett-kursiv)? So schreibt man eine
    Bildunterschrift (markdown.js nachbearbeiten: ein kursiver Absatz direkt unter dem Bild)."""
    t = zeile.strip(" \t>")
    if len(t) < 3 or t[0] not in "*_" or t[-1] != t[0]:
        return False
    z, innen = t[0], t[1:-1]
    if innen.startswith(z * 2) and innen.endswith(z * 2) and len(innen) > 4:
        innen = innen[2:-2]
    return bool(innen.strip()) and z not in innen.replace("\\" + z, "") and not innen[0].isspace() and not innen[-1].isspace()


def _hat_unterschrift(text, anfang, ende):
    """Steht direkt unter dem Bild an text[anfang:ende] eine Bildunterschrift? Entweder in der nächsten Zeile desselben
    Absatzes (das Bild beendet seine Zeile) oder – steht das Bild allein in seinem Absatz – als nächster Absatz."""
    zeilenende = text.find("\n", ende)
    if zeilenende < 0 or text[ende:zeilenende].strip():
        return False
    rest = text[zeilenende + 1:].split("\n", 40)
    if rest and rest[0].strip(" \t>"):
        return _kursivzeile(rest[0])
    zeilenanfang = text.rfind("\n", 0, anfang) + 1
    if text[zeilenanfang:anfang].strip(" \t>"):
        return False                                    # vor dem Bild steht Text: kein eigener Absatz
    naechste = next((z for z in rest if z.strip(" \t>")), "")
    return _kursivzeile(naechste)


def _nur_dateiname(alt, url, namen):
    """Ist die Beschreibung nur ein Dateiname? Mit Bildendung, wie der Name der Datei selbst (abgelegt oder beim
    Hochladen – bis zum 07.12.2026 trug der Editor ihn als Alternativtext ein) oder wie Kameras und Bildschirmfotos
    benennen."""
    if _BILDENDUNG_RE.search(alt) or _KAMERANAME_RE.fullmatch(alt):
        return True
    datei = unquote(re.sub(r"[?#].*$", "", url)).rsplit("/", 1)[-1]
    kandidaten = set()
    for name in (datei, (namen or {}).get(datei) or ""):
        name = name.strip().casefold()
        if name:
            kandidaten.update((name, os.path.splitext(name)[0]))
    return alt.casefold() in kandidaten


def _bildstellen(content):
    """Alle Bilder eines Seiteninhalts in der Reihenfolge des Texts: [(Anfang, Alternativtext, Adresse, hat Unterschrift,
    Fundstelle)]. Videos, Ton und HTML-Bausteine sind keine Bilder, Beispiele in Code auch nicht. Die Fundstelle sagt, wo
    der Alternativtext steht: ("md", von, bis) der Text zwischen den eckigen Klammern, ("html", von, bis) das ganze
    <img …> – für _bildtext_setzen."""
    content = content or ""
    if "![" not in content and "<img" not in content.lower():
        return []
    text = _code_maskiert(content)
    stellen = []
    for m in _BILD_MD_RE.finditer(text):
        alt = _KT_ESCAPE_RE.sub(r"\1", content[m.start(1):m.end(1)])
        stellen.append((m.start(), alt, m.group(2), bool(m.group(3)) or _hat_unterschrift(text, m.start(), m.end()),
                        ("md", m.start(1), m.end(1))))
    klein = text.lower()
    for m in _BILD_HTML_RE.finditer(text):
        attr = {a.group(1).lower(): next(w for w in a.groups()[1:] if w is not None) for a in _BILD_ATTR_RE.finditer(m.group(0))}
        if not attr.get("src"):
            continue
        auf, zu = klein.rfind("<figure", 0, m.start()), klein.find("</figure", m.end())
        in_figur = auf >= 0 and zu >= 0 and klein.find("</figure", auf, m.start()) < 0
        stellen.append((m.start(), html.unescape(attr.get("alt", "")), html.unescape(attr["src"]),
                        in_figur and "<figcaption" in klein[auf:zu], ("html", m.start(), m.end())))
    return [st for st in sorted(stellen) if not _KEIN_BILD_RE.search(st[2])]


def bilder_ohne_beschreibung(content, namen=None):
    """Die Bilder eines Seiteninhalts ohne brauchbare Beschreibung, in der Reihenfolge des Texts:
    [{nr, url, art: "leer" | "dateiname", alt}]. „nr“ zählt alle Bilder der Seite ab 1 – die Leseansicht gibt dem n-ten
    Bild die Kennung „bild:n“ (markdown.js), dorthin springt die Liste. Ohne Beschreibung ist ein Bild, dessen
    Alternativtext leer ist und das keine Bildunterschrift hat (Titel in Anführungszeichen, <figcaption> oder ein
    kursiver Absatz direkt darunter – dieselbe Regel wie der Audit), oder dessen Alternativtext nur ein Dateiname ist
    (namen: abgelegter Name → Name beim Hochladen). Schmuckbilder (SCHMUCKBILD) zählen nicht; Videos, Ton und
    HTML-Bausteine sind keine Bilder."""
    out = []
    for nr, (_, alt, url, unterschrift, _stelle) in enumerate(_bildstellen(content), 1):
        alt = re.sub(r"\s+", " ", alt).strip()
        if ist_schmuckbild(alt):
            continue
        if not alt:
            if not unterschrift:
                out.append({"nr": nr, "url": re.sub(r"#.*$", "", url), "art": "leer", "alt": ""})
        elif _nur_dateiname(alt, url, namen):
            out.append({"nr": nr, "url": re.sub(r"#.*$", "", url), "art": "dateiname", "alt": alt})
    return out


def _bildtext_setzen(content, nr, text):
    """Der Inhalt mit „text“ als Alternativtext des nr-ten Bildes (gezählt wie bilder_ohne_beschreibung) – None, wenn es
    dieses Bild nicht gibt. Geschrieben wird wie im Editor (wiki.js bildtexteSetzen) nur der Text zwischen den eckigen
    Klammern, eckige Klammern (mdBeschriftung) und „\\“ darin geschützt; Adresse, Breite und Titel bleiben. Bei rohem
    <img> das Attribut alt."""
    stellen = _bildstellen(content)
    if nr < 1 or nr > len(stellen):
        return None
    art, von, bis = stellen[nr - 1][4]
    if art == "md":
        return content[:von] + re.sub(r"([\[\]\\])", r"\\\1", text) + content[bis:]
    marke, wert = content[von:bis], html.escape(text, quote=True)
    alt = re.search(r"""\balt\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'>]+)""", marke, re.IGNORECASE)
    marke = (marke[:alt.start()] + f'alt="{wert}"' + marke[alt.end():]) if alt else (marke[:4] + f' alt="{wert}"' + marke[4:])
    return content[:von] + marke + content[bis:]


@bp.get("/bilder-ohne-beschreibung")
@wiki_required
def bilder_liste():
    """Je Seite die Bilder ohne Beschreibung (bilder_ohne_beschreibung) – nur Seiten, die das Konto bearbeiten darf: Dort
    kann es die Beschreibung eintragen – im Editor oder gleich in der Liste (bild_beschreiben; dafür nennt jede Seite ihre
    Fassung „version“). Mit zahl=1 nur die Zahlen (Hinweis auf der Übersicht). Gerechnet wird
    bei jedem Abruf aus dem Text der Seiten – wie das Verzeichnis einer Seite ohne eigenen Text, ohne abgeleitete
    Tabelle."""
    namen = {r["file"]: r["original_name"] for r in db.query("SELECT file, original_name FROM wiki_files")}
    seiten = []
    for r in db.query("SELECT * FROM wiki_pages WHERE deleted_at IS NULL AND (content LIKE '%![%' OR content LIKE '%<img%') "
                      "ORDER BY title COLLATE NOCASE, id"):
        bilder = bilder_ohne_beschreibung(r["content"], namen)
        if bilder and can_edit(r) and can_read(r):     # bearbeiten schließt lesen ein – hier ausdrücklich, die Liste nennt Titel
            seiten.append({"id": r["id"], "title": r["title"], "slug": r["slug"], "version": r["version"], "bilder": bilder})
    zahl = sum(len(s["bilder"]) for s in seiten)
    if request.args.get("zahl") == "1":
        return jsonify(bilder=zahl, seiten=len(seiten))
    return jsonify(bilder=zahl, seiten=seiten)


BILDTEXT_MAX = 500
BILD_KONFLIKT = "Die Seite wurde inzwischen geändert – die Liste wird neu geladen."


@bp.put("/pages/<int:pid>/bildbeschreibung")
@wiki_required
def bild_beschreiben(pid):
    """Die Beschreibung des nr-ten Bildes einer Seite eintragen, ohne den Editor zu öffnen – aus der Liste „Bilder ohne
    Beschreibung“ (Plan Phase 6, Zusatz 1; Entscheidung des Nutzers vom 07.12.2026). Rumpf: {nr, base_version, text} oder
    {nr, base_version, schmuck: true} (schreibt SCHMUCKBILD); nr zählt wie bilder_ohne_beschreibung. Rechte wie Bearbeiten. Geschrieben wird nur, wenn der Text noch
    die Fassung hat, mit der die Liste geladen wurde (sonst 409 mit neu_laden – die Zählung der Bilder könnte sich
    verschoben haben), wenn gerade niemand den Schreibplatz der Seite hält (sonst 423 mit dem Namen – dessen Editor
    liefe sonst in einen Konflikt und verlöre seinen Text) und wenn das Bild danach wirklich beschrieben ist (kein
    Dateiname). Jede Änderung steht im Verlauf; mehrere Bilder derselben Seite aus einem Aufruf der Liste (sitzung)
    teilen sich eine Fassung, wie die Zwischenstände des Editors. Benachrichtigt wird niemand."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not (can_edit(p) and can_read(p)):
        return jsonify(error="Diese Seite dürfen ihr Ersteller, freigegebene Konten und die Wiki-Verwaltung "
                             "bearbeiten."), 403
    d = json_body()
    text = SCHMUCKBILD if d.get("schmuck") is True else re.sub(r"\s+", " ", str(d.get("text") or "")).strip()
    if not text:
        return jsonify(error="Bitte beschreib das Bild oder kennzeichne es als Schmuckbild."), 400
    if len(text) > BILDTEXT_MAX:
        return jsonify(error=f"Die Beschreibung ist zu lang (höchstens {BILDTEXT_MAX} Zeichen)."), 400
    base, nr = d.get("base_version"), d.get("nr")
    if not isinstance(base, int) or isinstance(base, bool) or base != p["version"]:
        return jsonify(error=BILD_KONFLIKT, neu_laden=True), 409
    if not isinstance(nr, int) or isinstance(nr, bool):
        return jsonify(error=BILD_KONFLIKT, neu_laden=True), 409
    uid = current_user()["id"]
    ts = db.now()
    _praesenz_aufraeumen(ts)
    schreiber = db.query(
        "SELECT p.user_id, u.name FROM wiki_praesenz p JOIN users u ON u.id = p.user_id "
        "WHERE p.page_id = ? AND p.modus IN (?, ?) ORDER BY p.seit LIMIT 1", (pid, *SCHREIBT), one=True)
    if schreiber:
        wer = "Du bearbeitest" if schreiber["user_id"] == uid else f"{schreiber['name']} bearbeitet"
        wo = " in einem anderen Fenster oder auf einem anderen Gerät" if schreiber["user_id"] == uid else ""
        return jsonify(error=f"{wer} diese Seite gerade{wo} – die Beschreibung lässt sich erst danach eintragen.",
                       schreiber=schreiber["name"]), 423
    inhalt = _bildtext_setzen(p["content"], nr, text)
    namen = {r["file"]: r["original_name"] for r in db.query("SELECT file, original_name FROM wiki_files")}
    if inhalt is None or nr not in {b["nr"] for b in bilder_ohne_beschreibung(p["content"], namen)}:
        return jsonify(error=BILD_KONFLIKT, neu_laden=True), 409
    if nr in {b["nr"] for b in bilder_ohne_beschreibung(inhalt, namen)}:
        return jsonify(error="Das ist nur ein Dateiname – beschreib in einem Satz, was das Bild zeigt."), 400
    # Der Text darf die Schreibweise des Bildes nicht aufbrechen (ein einzelnes „`“ machte den Rest der Zeile zu Code).
    danach = _bildstellen(inhalt)
    if len(danach) != len(_bildstellen(p["content"])) or re.sub(r"\s+", " ", danach[nr - 1][1]).strip() != text:
        return jsonify(error="Diese Beschreibung lässt sich hier nicht eintragen – bitte ohne das Zeichen ` versuchen."), 400
    try:
        with db.transaction(sofort=True):
            # Bedingt schreiben wie update_page: Speichert zwischen Prüfung und Schreiben jemand anderes, gewinnt er.
            if not db.execute_zeilen(
                    "UPDATE wiki_pages SET content = ?, version = ?, updated_by = ?, updated_at = ? WHERE id = ? AND version = ?",
                    (inhalt, base + 1, uid, ts, pid, base)):
                raise _Fassungskonflikt()
            _revision(pid, p["title"], inhalt, p["format"], uid, ts, sitzung=_sitzung(d))
    except _Fassungskonflikt:
        return jsonify(error=BILD_KONFLIKT, neu_laden=True), 409
    return jsonify(ok=True, version=base + 1)


@bp.post("/pages")
@wiki_required
def create_page():
    if not schreibt("wiki"):
        return jsonify(error=NUR_REDAKTION), 403
    d = json_body()
    title = (d.get("title") or "").strip()
    if not title:
        return jsonify(error="Bitte einen Titel angeben."), 400
    parent_id = d.get("parent_id") or None
    if parent_id and not _elternseite(parent_id):
        return jsonify(error="Übergeordnete Seite nicht gefunden."), 400
    if inherits_public(parent_id) and not verwaltet("wiki"):
        return jsonify(error="Dieser Abschnitt ist für alle Angemeldeten freigegeben. Seiten darin darf nur "
                             "die Wiki-Verwaltung anlegen."), 403
    content = d.get("content") or ""
    ts = db.now()
    uid = current_user()["id"]
    # sofort: Die freie Adresse (unique_slug) wird unter der Schreibsperre bestimmt – zwei
    # gleichzeitig angelegte Seiten gleichen Titels liefen sonst in den UNIQUE-Fehler.
    with db.transaction(sofort=True):
        pid = db.execute(
            "INSERT INTO wiki_pages (title, slug, parent_id, content, format, position, created_by, updated_by, "
            "created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (title, unique_slug(title), parent_id, content, FORMAT, int(d.get("position") or 0), uid, uid, ts, ts))
        _revision(pid, title, content, FORMAT, uid, ts)
        sync_page_files(pid, content)
        sync_page_links(pid, content)
    return jsonify(page=page_json(_get_page(pid))), 201


@bp.put("/pages/<int:pid>")
@wiki_required
def update_page(pid):
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_edit(p):
        return jsonify(error="Diese Seite dürfen ihr Ersteller, freigegebene Konten und die Wiki-Verwaltung "
                             "bearbeiten."), 403
    d = json_body()
    # Zwei Leute an derselben Seite: wer die ältere Fassung geladen hat, überschreibt nicht stillschweigend.
    base = d.get("base_version")
    if isinstance(base, str) and base.isdigit():
        base = int(base)
    pruefe_fassung = isinstance(base, int) and ("content" in d or "title" in d)
    if pruefe_fassung and base != p["version"]:
        return jsonify(error=CONFLICT, page=page_json(p)), 409
    vals = {}
    if "title" in d:
        title = (d.get("title") or "").strip()
        if not title:
            return jsonify(error="Der Titel darf nicht leer sein."), 400
        vals["title"] = title
        if title != p["title"]:
            slug = unique_slug(title, exclude_id=pid)
            if slug != p["slug"]:
                vals["slug"] = slug
    if "content" in d:
        inhalt = d.get("content") or ""
        # Leerer Inhalt auf einer Seite, die Text hatte, ist fast immer ein Unfall: ein Strg+Z zu
        # viel im Editor, ein halber Import, ein Browser, der beim Öffnen stolpert. Weil der
        # Editor von allein schreibt, stünde die Seite leer da, bevor jemand hinsehen kann – und
        # zwar auch dann, wenn die Absicherung im Editor selbst einmal nicht greift. Wer wirklich
        # alles löschen will, sagt es mit "leeren" ausdrücklich; ganz weg kommt eine Seite über
        # das Löschen. Ältere Stände holt ohnehin der Verlauf zurück (restore_revision schreibt
        # auf eigenem Weg, eine leere Fassung bleibt also wiederherstellbar).
        if not inhalt.strip() and (p["content"] or "").strip() and not d.get("leeren"):
            return jsonify(error="Die Seite wäre danach leer. Das wird nicht von allein "
                                 "geschrieben – zum Leeren ausdrücklich bestätigen oder die "
                                 "Seite löschen."), 400
        vals["content"] = inhalt
        vals["format"] = FORMAT
    if "parent_id" in d:
        parent_id = d.get("parent_id") or None
        if parent_id is not None:
            parent_id = int(parent_id)
        if parent_id != p["parent_id"] and not schreibt("wiki"):
            # Ein Mitglied mit Freigabe bearbeitet die Seite, es ordnet den Baum nicht um.
            return jsonify(error=NUR_REDAKTION_VERSCHIEBEN), 403
        if parent_id != p["parent_id"] and not can_delete(p):
            return jsonify(error=NUR_ERSTELLER_VERSCHIEBEN), 403
        if parent_id is not None:
            if parent_id == pid or _is_descendant(pid, parent_id):
                return jsonify(error="Eine Seite kann nicht unter sich selbst einsortiert werden."), 400
            if not _elternseite(parent_id):
                return jsonify(error="Übergeordnete Seite nicht gefunden."), 400
        if parent_id != p["parent_id"] and inherits_public(parent_id) and not verwaltet("wiki"):
            return jsonify(error="Dieser Abschnitt ist für alle Angemeldeten freigegeben. Seiten dorthin verschieben "
                                 "darf nur die Wiki-Verwaltung."), 403
        if parent_id != p["parent_id"] and _beschraenkung_verlassen(p, parent_id):
            return jsonify(error=BESCHRAENKUNG_VERLASSEN), 403
        vals["parent_id"] = parent_id
    if "position" in d:
        position = int(d.get("position") or 0)
        # Dieselbe Regel wie /reorder: Die Stelle im Baum ändert nur, wer die Seite verschieben darf (Rechte-Befund B4 –
        # vorher ging das hier auch für ein Mitglied mit Freigabe durch).
        if position != p["position"] and not schreibt("wiki"):
            return jsonify(error=NUR_REDAKTION_VERSCHIEBEN), 403
        if position != p["position"] and not can_delete(p):
            return jsonify(error=NUR_ERSTELLER_VERSCHIEBEN), 403
        vals["position"] = position
    if not vals:
        return jsonify(page=page_json(p))
    uid = current_user()["id"]
    ts = db.now()
    # Das Kennzeichen schickt der Editor bei jedem Speichern derselben Bearbeitung mit:
    # Zwischenstände füllen dadurch weder den Verlauf noch lösen sie eine zweite
    # Benachrichtigung aus.
    sitzung = _sitzung(d)
    # "still" schickt nur ein Browser, der noch vor der Umstellung geladen wurde (siehe _revision).
    alt_zwischenstand = bool(d.get("still")) and not sitzung
    changed = ("content" in vals and (vals["content"] != p["content"] or vals["format"] != p["format"])) \
        or ("title" in vals and vals["title"] != p["title"])
    # Vor dem Schreiben nachsehen, wie lange die letzte Änderung her ist: danach richtet sich,
    # ob die Beobachter noch einmal Post bekommen (siehe MELDUNG_RUHE_SEK).
    vorige = db.query("SELECT user_id, created_at FROM wiki_revisions WHERE page_id = ? "
                      "ORDER BY id DESC LIMIT 1", (pid,), one=True) if changed else None
    schon_gemeldet = bool(vorige and vorige["user_id"] == uid
                          and _sekunden_her(vorige["created_at"], ts) < MELDUNG_RUHE_SEK)
    vals["updated_by"], vals["updated_at"] = uid, ts
    # Die Fassung zählt nur für Titel und Inhalt: Ein bloßes Verschieben im Baum ist keine
    # Änderung am Text, und ein gerade offener Editor bekäme sonst grundlos einen 409.
    if changed:
        vals["version"] = (p["version"] or 0) + 1
    sets = ", ".join(f"{k} = ?" for k in vals)
    try:
        with db.transaction(sofort=True):
            # Noch einmal unter der Schreibsperre: Ein gleichzeitiges Umsortieren kann den Baum seit
            # der Prüfung oben verändert haben – „A unter B“ und „B unter A“ ergäben sonst zwei
            # Seiten, die nirgends mehr auftauchen.
            if vals.get("parent_id") is not None and _is_descendant(pid, vals["parent_id"]):
                return jsonify(error="Eine Seite kann nicht unter sich selbst einsortiert werden."), 400
            # Bedingt schreiben: Zwischen dem Lesen der Fassung weiter oben und diesem Schreibzugriff
            # liegen einige Millisekunden. Trafen zwei Speichervorgänge mit derselben base_version
            # darin zusammen, wurden beide angenommen und der erste still überschrieben – beide
            # Browser meldeten „Gespeichert“. Die Bedingung im UPDATE schließt das Fenster.
            if pruefe_fassung:
                zeilen = db.execute_zeilen(f"UPDATE wiki_pages SET {sets} WHERE id = ? AND version = ?",
                                           (*vals.values(), pid, base))
                if not zeilen:
                    raise _Fassungskonflikt()
            else:
                db.execute(f"UPDATE wiki_pages SET {sets} WHERE id = ?", (*vals.values(), pid))
            if "slug" in vals:
                # Die bisherige Adresse bleibt als Verweis bestehen, damit vorhandene Links weiter tragen.
                db.execute("DELETE FROM wiki_slugs WHERE slug = ?", (vals["slug"],))
                db.execute("INSERT OR REPLACE INTO wiki_slugs (slug, page_id) VALUES (?, ?)", (p["slug"], pid))
            if "content" in vals:
                sync_page_files(pid, vals["content"])
                sync_page_links(pid, vals["content"])
            neue_fassung = changed and _revision(
                pid, vals.get("title", p["title"]), vals.get("content", p["content"]),
                vals.get("format", p["format"]), uid, ts, sitzung=sitzung,
                alt_zwischenstand=alt_zwischenstand)
    except _Fassungskonflikt:
        return jsonify(error=CONFLICT, page=page_json(_get_page(pid))), 409
    fresh = _get_page(pid)
    # Benachrichtigt wird, wenn eine neue Fassung entstanden ist – beim automatischen Speichern
    # also einmal je Bearbeitung statt bei jedem Zwischenstand. Wer gerade eben schon an dieser
    # Seite war, schreibt still weiter: die Fassung entsteht, die Post nicht.
    if neue_fassung and not schon_gemeldet:
        notify_watchers(fresh, "Es gibt eine Änderung")
    return jsonify(page=page_json(fresh))


def _subtree_ids(pid):
    """Seite und alle Unterseiten – auch die bereits im Papierkorb liegenden."""
    out, stack, seen = [pid], [pid], {pid}
    while stack:
        cur = stack.pop()
        for k in db.query("SELECT id FROM wiki_pages WHERE parent_id = ?", (cur,)):
            if k["id"] in seen:
                continue
            seen.add(k["id"])
            out.append(k["id"])
            stack.append(k["id"])
    return out


@bp.delete("/pages/<int:pid>")
@wiki_required
def delete_page(pid):
    """In den Papierkorb legen – mitsamt Unterseiten, damit sich der Abschnitt geschlossen
    wiederherstellen lässt. Endgültig entfernt wird erst über den Papierkorb."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_delete(p):
        return jsonify(error="Nur der Ersteller oder die Wiki-Verwaltung kann diese Seite löschen."), 403
    ids = _subtree_ids(pid)
    fremd = _fremde_seiten(ids, nur_lebende=True)
    if fremd:
        return jsonify(error=FREMDE_UNTERSEITEN % fremd), 403
    marks = ",".join("?" * len(ids))
    ts = db.now()
    # Eine Kennung für diesen Löschvorgang: Sie hält zusammen, was gemeinsam in den Papierkorb
    # gewandert ist, und trennt es von dem, was schon vorher darin lag.
    gruppe = secrets.token_hex(8)
    with db.transaction():
        zahl = db.execute_zeilen(f"UPDATE wiki_pages SET deleted_at = ?, deleted_batch = ? "
                                 f"WHERE id IN ({marks}) AND deleted_at IS NULL", (ts, gruppe, *ids))
    return jsonify(ok=True, trashed=zahl)


@bp.get("/trash")
@wiki_required
def trash():
    """Papierkorb: nur die obersten gelöschten Seiten – Unterseiten hängen daran."""
    rows = db.query(
        "SELECT p.id, p.title, p.slug, p.icon, p.deleted_at, p.parent_id, u.name AS created_by_name, "
        "  (SELECT COUNT(*) FROM wiki_pages k WHERE k.parent_id = p.id AND k.deleted_at IS NOT NULL) AS children "
        "FROM wiki_pages p LEFT JOIN users u ON u.id = p.created_by "
        "WHERE p.deleted_at IS NOT NULL "
        "  AND (p.parent_id IS NULL OR p.parent_id NOT IN (SELECT id FROM wiki_pages WHERE deleted_at IS NOT NULL)) "
        "ORDER BY p.deleted_at DESC")
    me = current_user()
    # Titel beschränkter Seiten gehören nicht in jedermanns Papierkorb.
    rows = [r for r in rows if can_read(_trashed(r["id"]), me)]
    for r in rows:
        r["can_restore"] = bool(verwaltet("wiki", me) or (schreibt("wiki", me) and db.query(
            "SELECT 1 FROM wiki_pages WHERE id = ? AND created_by = ?", (r["id"], me["id"]), one=True)))
    return jsonify(pages=rows)


def _trashed(pid):
    return db.query("SELECT * FROM wiki_pages WHERE id = ? AND deleted_at IS NOT NULL", (pid,), one=True)


@bp.post("/pages/<int:pid>/restore")
@wiki_required
def restore_page(pid):
    p = _trashed(pid)
    if not p:
        return jsonify(error="Diese Seite liegt nicht im Papierkorb."), 404
    if not can_delete(p):
        return jsonify(error="Nur der Ersteller oder die Wiki-Verwaltung kann wiederherstellen."), 403
    # Liegt die frühere Elternseite noch im Papierkorb, kommt die Seite auf die oberste Ebene.
    parent = p["parent_id"]
    if parent and not db.query("SELECT 1 FROM wiki_pages WHERE id = ? AND deleted_at IS NULL", (parent,), one=True):
        parent = None
    # Ist der frühere Ort inzwischen öffentlich, wäre Wiederherstellen ein Veröffentlichen –
    # das dürfen nur Administratoren, genau wie Anlegen und Verschieben dorthin.
    if parent and inherits_public(parent) and not verwaltet("wiki"):
        return jsonify(error="Der frühere Ort dieser Seite ist inzwischen für alle Angemeldeten freigegeben. "
                             "Dorthin wiederherstellen darf nur die Wiki-Verwaltung."), 403
    ids = _subtree_ids(pid)
    marks = ",".join("?" * len(ids))
    with db.transaction():
        # Zurück kommt genau der Löschvorgang, zu dem diese Seite gehört. Eine Unterseite, die
        # schon vorher einzeln im Papierkorb lag, bleibt dort – und steht danach als eigener
        # Eintrag darin, weil ihr Elternteil wieder da ist. Seiten aus der Zeit vor dieser
        # Spalte (deleted_batch IS NULL) kommen wie früher zusammen zurück.
        if p["deleted_batch"]:
            zurueck = db.execute_zeilen(
                f"UPDATE wiki_pages SET deleted_at = NULL, deleted_batch = NULL "
                f"WHERE id IN ({marks}) AND deleted_batch = ?", (*ids, p["deleted_batch"]))
        else:
            zurueck = db.execute_zeilen(
                f"UPDATE wiki_pages SET deleted_at = NULL WHERE id IN ({marks}) AND deleted_batch IS NULL", ids)
        db.execute("UPDATE wiki_pages SET deleted_at = NULL, deleted_batch = NULL, parent_id = ? WHERE id = ?", (parent, pid))
    return jsonify(page=page_json(_get_page(pid)), restored=max(zurueck, 1))


@bp.delete("/trash/<int:pid>")
@wiki_required
def purge_page(pid):
    """Endgültig löschen – samt Unterseiten, Versionen, Kommentaren und Verknüpfungen."""
    p = _trashed(pid)
    if not p:
        return jsonify(error="Diese Seite liegt nicht im Papierkorb."), 404
    if not can_delete(p):
        return jsonify(error="Nur der Ersteller oder die Wiki-Verwaltung kann endgültig löschen."), 403
    ids = _subtree_ids(pid)
    fremd = _fremde_seiten(ids)
    if fremd:
        return jsonify(error=FREMDE_UNTERSEITEN % fremd), 403
    marks = ",".join("?" * len(ids))
    with db.transaction():
        # Unterseiten zuerst, damit kein Fremdschlüssel bricht; der Rest hängt an ON DELETE CASCADE.
        db.execute(f"UPDATE wiki_pages SET parent_id = NULL WHERE id IN ({marks})", ids)
        db.execute(f"DELETE FROM wiki_pages WHERE id IN ({marks})", ids)
    return jsonify(ok=True, deleted=len(ids))


# --- Versionen ---------------------------------------------------------------------

def _revision_page(r):
    """Die Seite zu einer Fassung – ausdrücklich auch aus dem Papierkorb. _get_page blendet
    gelöschte Seiten aus; ohne Seite gäbe es nichts, woran die Rechte hängen."""
    return db.query("SELECT * FROM wiki_pages WHERE id = ?", (int(r["page_id"]),), one=True)


@bp.get("/pages/<int:pid>/revisions")
@wiki_required
def revisions(pid):
    # Auch im Papierkorb nachschlagen: _get_page blendet gelöschte Seiten aus, und ohne Seite
    # fiele die Rechteprüfung sonst einfach weg.
    p = db.query("SELECT * FROM wiki_pages WHERE id = ?", (pid,), one=True)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Keine Berechtigung"), 403
    rows = db.query(
        "SELECT r.id, r.title, r.format, r.created_at, r.user_id, u.name AS user_name, length(r.content) AS size "
        "FROM wiki_revisions r LEFT JOIN users u ON u.id = r.user_id WHERE r.page_id = ? ORDER BY r.id DESC", (pid,))
    return jsonify(revisions=rows)


@bp.get("/revisions/<int:rid>")
@wiki_required
def get_revision(rid):
    # Spalten einzeln: das Kennzeichen der Bearbeitung ist Innenleben des Verlaufs und hat
    # in der Antwort nichts verloren – wer es kennt, könnte damit eine fremde Fassung
    # fortschreiben lassen, statt eine eigene anzulegen.
    r = db.query("SELECT id, page_id, title, content, format, user_id, created_at "
                 "FROM wiki_revisions WHERE id = ?", (rid,), one=True)
    if not r:
        return jsonify(error="Version nicht gefunden"), 404
    page = _revision_page(r)
    if not page or not can_read(page):
        return jsonify(error="Keine Berechtigung"), 403
    return jsonify(revision=r)


@bp.post("/revisions/<int:rid>/restore")
@wiki_required
def restore_revision(rid):
    r = db.query("SELECT * FROM wiki_revisions WHERE id = ?", (rid,), one=True)
    if not r:
        return jsonify(error="Version nicht gefunden"), 404
    p = _revision_page(r)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_edit(p):
        return jsonify(error="Keine Berechtigung"), 403
    # Erst die Rechte, dann der Zustand: sonst verriete die Meldung Fremden, dass es die Seite
    # überhaupt gibt. Zurückrollen in eine gelöschte Seite gibt es nicht – die Fassung landete
    # unsichtbar im Papierkorb, und der Verlauf bekäme einen Eintrag zu einer Seite, die für
    # alle anderen nicht mehr da ist. Der Weg führt über den Papierkorb.
    if p["deleted_at"]:
        return jsonify(error="Diese Seite liegt im Papierkorb. Erst wiederherstellen, dann die Version zurückholen."), 409
    uid = current_user()["id"]
    ts = db.now()
    with db.transaction():
        db.execute("UPDATE wiki_pages SET title = ?, content = ?, format = ?, updated_by = ?, updated_at = ?, "
                   "version = version + 1 WHERE id = ?", (r["title"], r["content"], r["format"], uid, ts, r["page_id"]))
        sync_page_files(r["page_id"], r["content"])
        sync_page_links(r["page_id"], r["content"])
        _revision(r["page_id"], r["title"], r["content"], r["format"], uid, ts)
    return jsonify(page=page_json(_get_page(r["page_id"])))


# --- Seiteneigenschaften, Merkliste, Verlauf der Besuche ---------------------------------

@bp.put("/pages/<int:pid>/icon")
@wiki_required
def set_icon(pid):
    """Emoji vor dem Seitentitel. Leerer Wert entfernt es wieder."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_edit(p):
        return jsonify(error="Keine Berechtigung"), 403
    # Höchstens vier Zeichen: ein Emoji kann aus mehreren Codepoints bestehen (Hautton, ZWJ).
    icon = "".join(list((json_body().get("icon") or "").strip())[:4])
    db.execute("UPDATE wiki_pages SET icon = ? WHERE id = ?", (icon, pid))
    return jsonify(page=page_json(_get_page(pid)))


@bp.put("/pages/<int:pid>/options")
@wiki_required
def set_options(pid):
    """„Als Vorlage anbieten“."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_edit(p):
        return jsonify(error="Keine Berechtigung"), 403
    d = json_body()
    vals = {}
    if "is_template" in d:
        vals["is_template"] = 1 if d.get("is_template") else 0
    if vals:
        sets = ", ".join(f"{k} = ?" for k in vals)
        db.execute(f"UPDATE wiki_pages SET {sets} WHERE id = ?", (*vals.values(), pid))
    return jsonify(page=page_json(_get_page(pid)))


@bp.put("/pages/<int:pid>/favorite")
@wiki_required
def set_favorite(pid):
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):      # wie beim Beobachten: keine Merkliste auf Fremdes
        return jsonify(error="Keine Berechtigung"), 403
    uid = current_user()["id"]
    if json_body().get("favorite"):
        db.execute("INSERT OR IGNORE INTO wiki_favorites (user_id, page_id, created_at) VALUES (?,?,?)",
                   (uid, pid, db.now()))
        return jsonify(favorite=True)
    db.execute("DELETE FROM wiki_favorites WHERE user_id = ? AND page_id = ?", (uid, pid))
    return jsonify(favorite=False)


@bp.get("/favorites")
@wiki_required
def favorites():
    rows = db.query(
        "SELECT p.id, p.title, p.slug, p.icon FROM wiki_favorites f JOIN wiki_pages p ON p.id = f.page_id "
        "WHERE f.user_id = ? AND p.deleted_at IS NULL ORDER BY f.created_at DESC", (current_user()["id"],))
    return jsonify(pages=readable(rows))


@bp.get("/recent")
@wiki_required
def recent():
    """Startseite: zuletzt besuchte und zuletzt geänderte Seiten."""
    uid = current_user()["id"]
    seen = db.query(
        "SELECT p.id, p.title, p.slug, p.icon, v.seen_at FROM wiki_views v JOIN wiki_pages p ON p.id = v.page_id "
        "WHERE v.user_id = ? AND p.deleted_at IS NULL ORDER BY v.seen_at DESC LIMIT 8", (uid,))
    changed = db.query(
        "SELECT p.id, p.title, p.slug, p.icon, p.updated_at, u.name AS updated_by_name FROM wiki_pages p "
        "LEFT JOIN users u ON u.id = p.updated_by WHERE p.deleted_at IS NULL ORDER BY p.updated_at DESC LIMIT 8")
    return jsonify(seen=readable(seen), changed=readable(changed))


@bp.get("/templates")
@wiki_required
def templates():
    rows = db.query("SELECT id, title, slug, icon FROM wiki_pages WHERE is_template = 1 AND deleted_at IS NULL "
                    "ORDER BY title COLLATE NOCASE")
    return jsonify(pages=readable(rows))


# --- Wer ist gerade an der Seite? --------------------------------------------
# Der Editor schreibt selbstständig, deshalb würde gleichzeitiges Bearbeiten still Arbeit
# vernichten: Wer als Zweiter speichert, bekommt eine Absage und steht mit seinem Text allein da.
# Also meldet jeder offene Reiter, woran er gerade ist. Genau einer darf schreiben; die anderen
# sehen, wer es ist, und lesen so lange mit.
# Dieselbe Person auf einem zweiten Gerät (Plan Phase 5d, F59 – vorher sperrte sie sich selbst aus): Sie darf den
# Schreibplatz übernehmen, aber nicht entreißen. „uebernehmen“ setzt den Reiter, der schreibt, auf modus 'abgeben'; er
# hält den Platz, bis er sich das nächste Mal meldet, erfährt dabei „abgeben“, sichert seinen Text, schließt den Editor
# und meldet sich als Leser – erst dann bekommt das neue Gerät den Platz. Meldet er sich nicht mehr (Gerät aus,
# kein Netz), wird der Platz nach PRAESENZ_TTL_SEK frei wie sonst auch. Ein fremder Schreiber bleibt unberührt.
PRAESENZ_TTL_SEK = 45          # doppelter Herzschlag plus Luft für ein langsames Netz
PRAESENZ_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


def _praesenz_aufraeumen(ts):
    """Meldungen, die zu lange her sind, zählen nicht mehr – der Reiter ist zu oder offline."""
    db.execute("DELETE FROM wiki_praesenz WHERE gesehen < ?",
               (_zeit_minus(ts, PRAESENZ_TTL_SEK),))


def _zeit_minus(ts, sekunden):
    try:
        return (datetime.fromisoformat(ts) - timedelta(seconds=sekunden)).isoformat()
    except (TypeError, ValueError):      # pragma: no cover – db.now() liefert immer ISO
        return ts


SCHREIBT = ("schreiben", "abgeben")    # 'abgeben': hält den Platz noch, bis der Reiter seinen Text gesichert hat


def _praesenz_liste(pid, ohne_reiter):
    return db.query(
        "SELECT p.reiter, p.user_id, p.modus, p.seit, u.name AS user_name FROM wiki_praesenz p "
        "JOIN users u ON u.id = p.user_id WHERE p.page_id = ? AND p.reiter != ? ORDER BY p.seit",
        (pid, ohne_reiter))


@bp.post("/praesenz")
@wiki_required
def praesenz():
    """Herzschlag eines offenen Reiters. Liefert zurück, ob er schreiben darf und wer sonst da ist."""
    d = json_body()
    reiter = d.get("reiter")
    if not isinstance(reiter, str) or not PRAESENZ_RE.match(reiter):
        return jsonify(error="Ungültige Reiterkennung"), 400
    ts = db.now()
    _praesenz_aufraeumen(ts)
    if d.get("weg"):                      # Reiter schließt sich oder wechselt die Seite
        db.execute("DELETE FROM wiki_praesenz WHERE reiter = ?", (reiter,))
        return jsonify(ok=True)

    p = _get_page(d.get("page_id"))
    if not p:
        db.execute("DELETE FROM wiki_praesenz WHERE reiter = ?", (reiter,))
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Keine Berechtigung"), 403
    uid = current_user()["id"]
    darf_schreiben = can_edit(p)
    will_schreiben = d.get("modus") == "schreiben" and darf_schreiben
    vorher = db.query("SELECT seit, modus, page_id FROM wiki_praesenz WHERE reiter = ?", (reiter,), one=True)

    modus, uebergabe = "lesen", False
    if will_schreiben and vorher and vorher["modus"] == "abgeben" and vorher["page_id"] == p["id"]:
        # Dieselbe Person macht auf einem anderen Gerät weiter: Dieser Reiter gibt ab, sobald sein Text gesichert ist
        # (wiki.js abgeben) – bis dahin hält er den Platz, damit nichts dazwischenkommt. Hängt das länger als
        # PRAESENZ_TTL_SEK (Sichern bleibt stecken), ist der Platz weg wie bei einem Reiter, der sich nicht mehr meldet.
        modus = "abgeben" if vorher["seit"] >= _zeit_minus(ts, PRAESENZ_TTL_SEK) else "lesen"
    elif will_schreiben:
        # Der Schreibplatz gehört dem, der ihn zuerst hatte, bis er die Seite verlässt oder sich
        # PRAESENZ_TTL_SEK lang nicht mehr meldet. Entreißen kann ihn niemand: Der Editor
        # speichert von allein, und wer den Platz mitten im Satz verliert, merkt vom Verlust
        # seiner Arbeit nichts. Wer warten muss, sieht am Knopf, wer gerade schreibt.
        anderer = db.query(
            "SELECT reiter, user_id, modus FROM wiki_praesenz WHERE page_id = ? AND modus IN (?, ?) AND reiter != ? "
            "ORDER BY seit LIMIT 1", (p["id"], *SCHREIBT, reiter), one=True)
        if not anderer:
            modus = "schreiben"
        elif anderer["user_id"] == uid and (d.get("uebernehmen") is True or anderer["modus"] == "abgeben"):
            # Dieselbe Person auf einem zweiten Gerät: Der andere Reiter soll abgeben (oder tut es schon). Dieser hier
            # liest so lange und fragt wieder (uebergabe).
            uebergabe = True
            if anderer["modus"] == "schreiben":
                db.execute("UPDATE wiki_praesenz SET modus = 'abgeben', seit = ? WHERE reiter = ? AND modus = 'schreiben'",
                           (ts, anderer["reiter"]))

    seit = vorher["seit"] if vorher and vorher["modus"] == modus else ts
    db.execute(
        "INSERT INTO wiki_praesenz (reiter, page_id, user_id, modus, seit, gesehen) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(reiter) DO UPDATE SET page_id = excluded.page_id, user_id = excluded.user_id, "
        "modus = excluded.modus, seit = excluded.seit, gesehen = excluded.gesehen",
        (reiter, p["id"], uid, modus, seit, ts))

    andere = _praesenz_liste(p["id"], reiter)
    schreiber = next((a for a in andere if a["modus"] in SCHREIBT), None)
    # darf_schreiben trennt im Editor die beiden Gründe für „lesen“: Jemand anderes hat den Schreibplatz, oder das Recht
    # zum Bearbeiten ist weg (Stufe entzogen, Freigabe entfernt) – dann meldet der Editor „keine Berechtigung mehr“ wie
    # beim 403 des Speicherns, nicht „… bearbeitet jetzt“ (Kleinigkeiten 02.11.2026). „eigen“: Der Schreiber ist dieselbe
    # Person auf einem anderen Gerät oder in einem anderen Fenster (F59); „uebergabe“: dort wird gerade abgegeben.
    return jsonify(modus=modus, version=p["version"], darf_schreiben=darf_schreiben, uebergabe=uebergabe,
                   schreiber=None if not schreiber else {
                       "user_id": schreiber["user_id"], "name": schreiber["user_name"], "seit": schreiber["seit"],
                       "eigen": schreiber["user_id"] == uid},
                   andere=[{"user_id": a["user_id"], "name": a["user_name"], "modus": a["modus"]}
                           for a in andere if a["user_id"] != uid])


@bp.get("/pages/<int:pid>/backlinks")
@wiki_required
def backlinks(pid):
    """Was verlinkt hierher – aus der beim Speichern gepflegten Verweistabelle."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    rows = db.query(
        "SELECT DISTINCT q.id, q.title, q.slug, q.icon, q.parent_id, q.created_by "
        "FROM wiki_page_links l JOIN wiki_pages q ON q.id = l.page_id "
        f"WHERE l.target_slug IN ({_ALLE_NAMEN}) AND q.id != ? AND q.deleted_at IS NULL "
        "ORDER BY q.title COLLATE NOCASE", (pid, pid, pid))
    herein = [{"id": r["id"], "title": r["title"], "slug": r["slug"], "icon": r["icon"]} for r in readable(rows)]
    # Ausgehende Verweise stehen in derselben Tabelle, nur andersherum gelesen – die Angaben
    # zur Seite zeigen beide Richtungen. Ziel ist die Seite, die den Namen heute trägt oder
    # früher trug (siehe _ALLE_NAMEN).
    out = db.query(
        "SELECT DISTINCT q.id, q.title, q.slug, q.icon FROM wiki_page_links l "
        "LEFT JOIN wiki_slugs s ON s.slug = l.target_slug "
        "JOIN wiki_pages q ON q.slug = l.target_slug OR q.id = s.page_id "
        "WHERE l.page_id = ? AND q.id != ? AND q.deleted_at IS NULL ORDER BY q.title COLLATE NOCASE", (pid, pid))
    return jsonify(pages=herein, outgoing=readable(out))


@bp.get("/pages/<int:pid>/contributors")
@wiki_required
def contributors(pid):
    """Wer an der Seite geschrieben hat: der Ersteller und alle, von denen eine Fassung im
    Verlauf steht – zuletzt Beteiligte zuerst. Mehr weiß die Anwendung nicht: gelöschte
    Fassungen (siehe MAX_REVISIONS) nehmen ihren Namen mit. Ohne E-Mail-Adressen: Die Liste
    sieht jeder, der die Seite lesen darf, und sie braucht nur Name und Bild."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    rows = db.query(
        "SELECT u.id, u.name, u.avatar, MAX(r.created_at) AS zuletzt FROM wiki_revisions r "
        "JOIN users u ON u.id = r.user_id WHERE r.page_id = ? AND r.user_id != ? "
        "GROUP BY u.id ORDER BY zuletzt DESC", (pid, p["created_by"]))
    # Wer zuletzt gespeichert hat, gehört dazu, auch wenn seine Fassung inzwischen weggeräumt ist.
    kennt = {r["id"] for r in rows}
    if p["updated_by"] and p["updated_by"] != p["created_by"] and p["updated_by"] not in kennt:
        u = db.query("SELECT id, name, avatar FROM users WHERE id = ?", (p["updated_by"],), one=True)
        if u:
            rows = [{**dict(u), "zuletzt": p["updated_at"]}, *rows]
    ersteller = db.query("SELECT id, name, avatar FROM users WHERE id = ?", (p["created_by"],), one=True)

    def mit_bild(r):
        d = dict(r)
        d["avatar"] = avatar_url(d.get("avatar"))
        return d

    return jsonify(owner=mit_bild(ersteller) if ersteller else None,
                   contributors=[mit_bild(r) for r in rows])


@bp.put("/pages/<int:pid>/creator")
@wiki_required
def set_creator(pid):
    """Den Ersteller einer Seite auf einen anderen Nutzer umschreiben – nur für Administratoren.

    Gebraucht wird das, wenn eine Seite unter der falschen Kennung entstanden ist: beim Import
    trägt jede Seite den Namen dessen, der die Ausfuhr eingespielt hat, und wer die Gliederung
    verlässt, hinterlässt Seiten, die niemand mehr verwalten kann. Am Ersteller hängen Rechte
    (löschen, Bearbeiter freigeben), deshalb ist es kein bloßes Namensschild und deshalb darf es
    auch nicht jeder ändern."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not verwaltet("wiki"):
        return jsonify(error="Den Ersteller kann nur die Wiki-Verwaltung ändern."), 403
    d = json_body()
    uid = d.get("user_id")
    if not isinstance(uid, int) and not (isinstance(uid, str) and uid.isdigit()):
        return jsonify(error="Kein Konto angegeben."), 400
    # Nur freigeschaltete Konten: Eine offene Kontoanfrage soll keine Seite erben.
    neu_u = db.query("SELECT id, name, recht_wiki, recht_verwaltung FROM users WHERE id = ? AND active = 1 "
                     "AND status = 'active'", (int(uid),), one=True)
    if not neu_u:
        return jsonify(error="Unbekanntes oder nicht freigeschaltetes Konto."), 400
    # Und nur Konten mit Stufe in der Strömipedia – wie die Auswahl im Dialog (users_for_sharing); ohne Stufe wirkten die
    # Rechte des Erstellers nicht (Kleinigkeiten 02.11.2026). Bleibt der Ersteller derselbe, ändert sich nichts.
    if neu_u["id"] != p["created_by"] and not nutzt("wiki", neu_u):
        return jsonify(error=OHNE_STUFE_ERSTELLER), 400
    if neu_u["id"] != p["created_by"]:
        with db.transaction():
            db.execute("UPDATE wiki_pages SET created_by = ? WHERE id = ?", (neu_u["id"], pid))
            # Als Ersteller darf er ohnehin alles; bliebe er daneben in der Bearbeiterliste stehen,
            # führte ein späterer Wechsel ihn dort als Bearbeiter zurück.
            db.execute("DELETE FROM wiki_editors WHERE page_id = ? AND user_id = ?", (pid, neu_u["id"]))
    return jsonify(page=page_json(_get_page(pid)))


@bp.get("/pages/<int:pid>/attachments")
@wiki_required
def attachments(pid):
    """Alle Dateien, die diese Seite einbindet – mit Originalname und Größe, soweit bekannt."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    rows = db.query(
        "SELECT pf.file, f.original_name, f.kind, f.size, f.created_at FROM wiki_page_files pf "
        "LEFT JOIN wiki_files f ON f.file = pf.file WHERE pf.page_id = ? ORDER BY pf.file", (pid,))
    for r in rows:
        r["url"] = "/media/wiki/" + r["file"]
    return jsonify(files=rows)


@bp.post("/pages/<int:pid>/duplicate")
@wiki_required
def duplicate_page(pid):
    """Seite kopieren (ohne Unterseiten, ohne Verlauf, ohne Freigaben)."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    if not schreibt("wiki"):
        return jsonify(error=NUR_REDAKTION), 403
    if inherits_public(p["parent_id"]) and not verwaltet("wiki"):
        return jsonify(error="Dieser Abschnitt ist für alle Angemeldeten freigegeben. Seiten darin darf nur "
                             "die Wiki-Verwaltung anlegen."), 403
    title = f"{p['title']} (Kopie)"
    inhalt = _kopie_inhalt(p["content"], p["title"])
    ts = db.now()
    uid = current_user()["id"]
    with db.transaction(sofort=True):             # freie Adresse unter der Schreibsperre, wie beim Anlegen
        new_id = db.execute(
            "INSERT INTO wiki_pages (title, slug, parent_id, content, format, position, icon, created_by, "
            "updated_by, created_at, updated_at, read_restricted) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (title, unique_slug(title), p["parent_id"], inhalt, p["format"], p["position"], p["icon"],
             uid, uid, ts, ts, p["read_restricted"]))
        _revision(new_id, title, inhalt, p["format"], uid, ts)
        sync_page_files(new_id, inhalt)
        sync_page_links(new_id, inhalt)
    return jsonify(page=page_json(_get_page(new_id))), 201


def _kopie_inhalt(inhalt, titel):
    """Inhalt einer Kopie: Ist die erste Zeile die Titelzeile „# X“ der Seite, heißt sie danach „# X (Kopie)“ wie der
    Titel (Maßnahmenplan, Feinschliff 04.12.2026) – vorher standen zwei Überschriften auf der Kopie, und der Editor
    nannte sie beim ersten Speichern still wieder „X“. Auszeichnungen und schließende Rauten der Zeile bleiben; eine
    erste Zeile, die nicht den Titel trägt, bleibt, wie sie ist. Bestehende Kopien ändert das nicht."""
    from .wiki_import import _TITEL_RE, titel_aus

    inhalt = inhalt or ""
    rest = inhalt.lstrip("\n")                    # wie der Editor: Leerzeilen davor zählen nicht
    zeile, umbruch, danach = rest.partition("\n")
    m = _TITEL_RE.match(zeile)
    if not m or (titel_aus(zeile) or "").casefold() != (titel or "").strip().casefold():
        return inhalt
    vorn = inhalt[:len(inhalt) - len(rest)]
    return f"{vorn}{zeile[:m.end(1)]} (Kopie){zeile[m.end(1):]}{umbruch}{danach}"


@bp.put("/reorder")
@wiki_required
def reorder():
    """Seitenbaum umsortieren: Liste aus {id, parent_id, position}.
    Verschieben darf nur, wer die jeweilige Seite auch in den Papierkorb legen darf (can_delete,
    NUR_ERSTELLER_VERSCHIEBEN). Einträge, die Elternteil und Stelle behalten, bleiben unberührt –
    so lässt sich die eigene Seite neben fremde ziehen, solange deren Stelle gleich bleibt."""
    if not schreibt("wiki"):
        return jsonify(error=NUR_REDAKTION_VERSCHIEBEN), 403
    items = json_body().get("items") or []
    if not isinstance(items, list) or len(items) > 500 or not all(isinstance(it, dict) for it in items):
        return jsonify(error="Ungültige Angaben."), 400
    prepared = []
    for it in items:
        try:
            cid = int(it.get("id"))
            parent_id = int(it["parent_id"]) if it.get("parent_id") else None
            position = int(it.get("position") or 0)
        except (TypeError, ValueError, KeyError):
            return jsonify(error="Ungültige Angaben."), 400
        page = _get_page(cid)
        # Erst Lesen, dann Bearbeiten prüfen – und der Fehlertext nennt keinen Titel: Sonst ließe
        # sich über durchprobierte Kennungen auslesen, wie die beschränkten Seiten heißen.
        if not page or not can_read(page):
            return jsonify(error="Seite nicht gefunden."), 404
        if parent_id == page["parent_id"] and position == page["position"]:
            continue                                    # bleibt, wo sie ist – nichts zu schreiben, nichts zu prüfen
        if not can_delete(page):
            return jsonify(error=NUR_ERSTELLER_VERSCHIEBEN), 403
        if parent_id is not None:
            if parent_id == cid or _is_descendant(cid, parent_id):
                return jsonify(error="Eine Seite kann nicht unter sich selbst einsortiert werden."), 400
            if not _elternseite(parent_id):
                return jsonify(error="Übergeordnete Seite nicht gefunden."), 400
        # Verschieben in einen öffentlichen Abschnitt ist Veröffentlichen – nur für Administratoren.
        if parent_id != page["parent_id"] and inherits_public(parent_id) and not verwaltet("wiki"):
            return jsonify(error="Dieser Abschnitt ist für alle Angemeldeten freigegeben. Dorthin darf nur "
                                 "die Wiki-Verwaltung verschieben."), 403
        if parent_id != page["parent_id"] and _beschraenkung_verlassen(page, parent_id):
            return jsonify(error=BESCHRAENKUNG_VERLASSEN), 403
        prepared.append((parent_id, position, cid))
    # Zyklen gegen den GEPLANTEN Stand prüfen: „A unter B“ und „B unter A“ bestehen einzeln
    # jede Prüfung und ergeben zusammen zwei Seiten, die im Baum nirgends mehr auftauchen.
    # Die Prüfung läuft unter der Schreibsperre (sofort): Zwei gleichzeitige Aufrufe aus zwei
    # Arbeitsprozessen sähen sonst beide den alten Baum und schrieben beide.
    plan = {cid: parent_id for parent_id, _, cid in prepared}
    with db.transaction(sofort=True):
        for cid in plan:
            cur, gesehen = plan[cid], set()
            while cur is not None:
                if cur == cid:
                    return jsonify(error="Eine Seite kann nicht unter sich selbst einsortiert werden."), 400
                if cur in gesehen:
                    break
                gesehen.add(cur)
                if cur in plan:
                    cur = plan[cur]
                else:
                    row = db.query("SELECT parent_id FROM wiki_pages WHERE id = ?", (cur,), one=True)
                    cur = row["parent_id"] if row else None
        for parent_id, position, cid in prepared:
            db.execute("UPDATE wiki_pages SET parent_id = ?, position = ? WHERE id = ?", (parent_id, position, cid))
    return jsonify(ok=True, moved=len(prepared))


@bp.put("/pages/<int:pid>/restrict")
@wiki_required
def set_restrict(pid):
    """Lesebeschränkung setzen. Wer darf lesen, steht dann in „Bearbeiten erlauben“ –
    plus Ersteller und Administratoren. Nur Ersteller oder Admin dürfen das umstellen."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_delete(p):
        return jsonify(error="Nur der Ersteller oder die Wiki-Verwaltung kann das umstellen."), 403
    on = 1 if json_body().get("read_restricted") else 0
    if on and (p["is_public"] or is_public(p)):
        return jsonify(error="Diese Seite ist für alle Angemeldeten freigegeben. Bitte zuerst die "
                             "Veröffentlichung zurücknehmen."), 400
    if on:
        # Eine Beschränkung vererbt sich nach unten – eine öffentliche Unterseite darunter
        # wäre für Angemeldete gesperrt und für jedermann im Netz zu lesen.
        drin = db.query(
            "WITH RECURSIVE teil(id) AS (SELECT id FROM wiki_pages WHERE id = ? "
            "  UNION SELECT k.id FROM wiki_pages k JOIN teil ON k.parent_id = teil.id) "
            "SELECT title FROM wiki_pages WHERE id IN (SELECT id FROM teil) AND id != ? "
            "  AND is_public = 1 AND deleted_at IS NULL ORDER BY title LIMIT 5", (pid, pid))
        if drin:
            namen = ", ".join(f"„{r['title']}“" for r in drin)
            return jsonify(error="Darunter liegen für alle Angemeldeten freigegebene Seiten: " + namen +
                                 ". Bitte erst deren Veröffentlichung zurücknehmen."), 400
    db.execute("UPDATE wiki_pages SET read_restricted = ? WHERE id = ?", (on, pid))
    return jsonify(page=page_json(_get_page(pid)))


# --- Seite beobachten -------------------------------------------------------------------

@bp.put("/pages/<int:pid>/watch")
@wiki_required
def set_watch(pid):
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Keine Berechtigung"), 403
    uid = current_user()["id"]
    if json_body().get("watch"):
        db.execute("INSERT OR IGNORE INTO wiki_watches (user_id, page_id, created_at) VALUES (?,?,?)",
                   (uid, pid, db.now()))
        return jsonify(watch=True)
    db.execute("DELETE FROM wiki_watches WHERE user_id = ? AND page_id = ?", (uid, pid))
    return jsonify(watch=False)


def notify_watchers(page, what):
    """Beobachter einer Seite per E-Mail informieren. Fehler beim Versand dürfen das
    Speichern nie verhindern – deshalb ist alles hier eingepackt."""
    try:
        me = current_user()
        rows = db.query(
            "SELECT u.id, u.email, u.name, u.recht_wiki, u.recht_verwaltung FROM wiki_watches w JOIN users u ON u.id = w.user_id "
            "WHERE w.page_id = ? AND u.active = 1 AND u.id != ?", (page["id"], me["id"] if me else 0))
        if not rows:
            return
        cfg = current_app.config
        link = f"{cfg['BASE_URL'].rstrip('/')}/stroemipedia/{page['slug']}"
        who = (me or {}).get("name") or (me or {}).get("email") or "jemand"
        for r in rows:
            # Wer die Seite inzwischen nicht mehr lesen darf, bekommt auch keine Nachricht. Dazu gehört ein Konto, dem
            # die Stufe im Wiki genommen wurde: can_read prüft nur die Beschränkung, und der Lesemodus zeigt ihm allein
            # die öffentlichen Seiten – Titel und Bearbeiter interner Seiten kämen sonst weiter per Post.
            leser = {"id": r["id"], "recht_wiki": r["recht_wiki"], "recht_verwaltung": r["recht_verwaltung"]}
            if not nutzt("wiki", leser) or not can_read(page, leser):
                continue
            try:
                send_mail(r["email"], f"{cfg['SITE_NAME']} – „{page['title']}“ wurde geändert",
                          f"Hallo {r['name'] or ''},\n\n{what} an der von dir beobachteten Seite "
                          f"„{page['title']}“ – geändert von {who}.\n\n{link}\n\n"
                          "Beobachtung beenden: auf der Seite auf „Beobachten“ tippen.\n")
            except Exception as exc:
                current_app.logger.error("Benachrichtigung an %s fehlgeschlagen: %s", r["email"], exc)
    except Exception as exc:  # pragma: no cover - Benachrichtigung ist Beiwerk
        current_app.logger.error("Benachrichtigung fehlgeschlagen: %s", exc)


# --- Export -------------------------------------------------------------------------------

def _export_name(title):
    """Dateiname aus einem Seitentitel – ohne Pfadtrenner und Sonderzeichen."""
    name = re.sub(r"[^\w .\-]+", "_", title, flags=re.UNICODE).strip(" .") or "seite"
    return name[:120]


def _download_name(title, endung):
    """Name der heruntergeladenen Datei: Titel, Datum und Uhrzeit („DEMO-Start_2026-10-27_1546.md“) – wie die Dateien
    der Materialablage (zeitstempel, designsprache „Dateien auf Abruf“). Ohne Uhrzeit bot Chrome auf Android beim
    zweiten Abruf die alte Datei an (UI/UX vor dem Merge, A12). Seit DP-14 (UI/UX-Audit) mit demselben Helfer für den
    Titel: „Platzhalter – Grundlagenartikel“ wird „Platzhalter-Grundlagenartikel“, Leerzeichen „_“. Die Namen IM ZIP
    bleiben die Seitentitel (_export_name) – der Import liest den Titel daraus."""
    from .material.services import dateiname, zeitstempel

    return f"{dateiname(title, 'seite')}_{zeitstempel()}.{endung}"


def _herunterladen(daten, mimetype, name):
    """Antwort zum Speichern mit der gemeinsamen Kopfzeile der Downloads (filename* und ASCII-Ersatz, DP-14)."""
    from flask import send_file

    from .material.services import mit_dateiname

    return mit_dateiname(send_file(daten, mimetype=mimetype, as_attachment=True, download_name=name), name)


def _export_inhalt(p):
    """Inhalt einer Seite für den Export. Fehlt die Titelzeile „# …“ (nie im Editor gespeicherte Seite, etwa per API
    angelegt), steht sie davor: Der Import nimmt den Titel aus der ersten Zeile, sonst aus dem Dateinamen – und der
    trägt bei gleichnamigen Geschwistern „-<slug>“ (nach_merge_liste Punkt 20)."""
    from .wiki_import import titel_aus

    inhalt = p["content"] or ""
    if titel_aus(inhalt.lstrip("\n")):
        return inhalt
    return f"# {p['title']}\n\n{inhalt}" if inhalt.strip() else f"# {p['title']}\n"


def _descendants(pid):
    out, stack = [], [pid]
    seen = {pid}
    while stack:
        cur = stack.pop()
        for k in db.query("SELECT id, title, slug, content, format, parent_id FROM wiki_pages "
                          "WHERE parent_id = ? AND deleted_at IS NULL "
                          "ORDER BY position, title COLLATE NOCASE", (cur,)):
            if k["id"] in seen:
                continue
            seen.add(k["id"])
            out.append(k)
            stack.append(k["id"])
    return out


@bp.get("/pages/<int:pid>/export")
@wiki_required
def export_page(pid):
    """Seite als Markdown-Datei oder – mit children=1 – als ZIP samt Unterseiten und Anhängen."""
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    with_children = request.args.get("children") == "1"

    if not with_children:
        # Der Name steht RFC-5987-kodiert in der Kopfzeile (mit_dateiname) – eine rohe Kopfzeile mit „α“ oder
        # kyrillischen Buchstaben ließ gunicorn (latin-1) die Antwort abbrechen.
        body = _export_inhalt(p).encode("utf-8")
        # text/markdown ohne eigenes charset: Flask hängt „charset=utf-8“ selbst an (vorher stand es doppelt, DP-14).
        return _herunterladen(io.BytesIO(body), "text/markdown", _download_name(p["title"], "md"))

    # Beschränkte Unterseiten gehören nicht in den Export.
    pages = [p, *[k for k in _descendants(pid) if can_read(_get_page(int(k["id"])) or k)]]
    # realpath auch für die Wurzel: Liegt DATA_DIR hinter einem symbolischen Verweis, fiele sonst
    # jeder Anhang still aus dem Export (commonpath verglich den Verweis mit seinem Ziel).
    media = os.path.realpath(os.path.join(current_app.config["MEDIA_DIR"], "wiki"))
    # Auf Platte statt im Arbeitsspeicher: Ein Abschnitt mit Filmen ist schnell einige Gigabyte,
    # und die lägen sonst je Export vollständig im Arbeitsprozess.
    buf = tempfile.TemporaryFile(dir=current_app.config["TMP_DIR"])
    gepackt, gesamt, zu_gross = set(), 0, False
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        by_id = {q["id"]: q for q in pages}
        vergeben = set()          # zwei Geschwister „Foo“ und „Foo.“ ergäben denselben Pfad
        pfade = {}                # Kennung → Pfad ohne „.md“, je Seite genau einmal festgelegt

        def pfad(q):
            """Pfad einer Seite: Pfad der Elternseite (falls im Export) plus eigener Titel. Ein Geschwister mit
            gleichem Namen bekommt „-<slug>“ angehängt – und seine Unterseiten liegen unter genau DIESEM Pfad. Früher
            setzte jede Seite den Pfad neu aus den Titeln der Vorfahren zusammen; die Unterseiten des zweiten „Foo“
            landeten so im Ordner des ersten, und der Import hängte sie dort ein (ablauf_module Befund 1)."""
            kette, cur = [], q
            while cur is not None and cur["id"] not in pfade and len(kette) < 40:
                kette.append(cur)
                cur = by_id.get(cur["parent_id"])
            for seite in reversed(kette):          # von oben nach unten: die Elternseite steht immer schon fest
                oben = pfade.get(seite["parent_id"]) if seite["parent_id"] in by_id else None
                rel = (oben + "/" if oben else "") + _export_name(seite["title"])
                if rel.lower() in vergeben:
                    # „-<slug>“ kann selbst schon vergeben sein (ein drittes Geschwister heißt „Foo-foo-6“) –
                    # dann weiter zählen, bis der Pfad frei ist (nach_merge_liste Punkt 16, Probe q06).
                    basis = rel = f"{rel}-{seite['slug']}"
                    n = 2
                    while rel.lower() in vergeben:
                        rel, n = f"{basis}-{n}", n + 1
                vergeben.add(rel.lower())
                pfade[seite["id"]] = rel
            return pfade[q["id"]]

        for q in pages:
            rel = pfad(q)
            z.writestr(rel + ".md", _export_inhalt(q))
            for ref in file_refs(q["content"]):
                if ref in gepackt:
                    continue                 # dieselbe Datei auf mehreren Seiten: einmal genügt
                src = os.path.join(media, ref)
                if os.path.isfile(src) and os.path.commonpath([media, os.path.realpath(src)]) == media:
                    gesamt += os.path.getsize(src)
                    if gesamt > EXPORT_MAX_BYTES:
                        zu_gross = True
                        break
                    z.write(src, "media/" + ref)
                    gepackt.add(ref)
            if zu_gross:
                break
    if zu_gross:
        buf.close()
        return jsonify(error=f"Der Export wäre größer als {EXPORT_MAX_BYTES // 1024 ** 3} GB. Bitte "
                             "Unterseiten einzeln exportieren."), 413
    buf.seek(0)
    return _herunterladen(buf, "application/zip", _download_name(p["title"], "zip"))


# --- Import (Wunsch vom 25.10.2026) -------------------------------------------------------

@bp.post("/import")
@wiki_required
def import_pages():
    """Seiten aus einem ZIP (etwa einem Export dieses Wikis) unter eine Seite oder auf die oberste Ebene einlesen – nur
    die Wiki-Verwaltung (wiki_import.py). Geprüft wird VOR dem Lesen des Archivs: Ein Mitglied bekommt 403, ohne dass
    der Server die Datei überhaupt annimmt."""
    from . import wiki_import

    if not verwaltet("wiki"):
        return jsonify(error="Seiten importieren darf nur die Wiki-Verwaltung."), 403
    parent_id = request.form.get("parent_id") or None
    if parent_id is not None:
        ziel = _elternseite(parent_id)
        if not ziel:
            return jsonify(error="Die Seite, unter die importiert werden soll, gibt es nicht."), 400
        parent_id = ziel["id"]
    f = request.files.get("file")
    if not f:
        return jsonify(error="Keine Datei empfangen."), 400
    try:
        ergebnis = wiki_import.importieren(f.stream, parent_id, current_user()["id"])
    except wiki_import.ImportFehler as exc:
        return jsonify(error=str(exc)), exc.status
    return jsonify(**ergebnis), 201


# --- Bearbeitungsfreigabe und Veröffentlichung -----------------------------------------

@bp.get("/users")
@wiki_required
def users_for_sharing():
    """Konten für „Bearbeiten erlauben“: nur aktive mit Stufe in der Strömipedia (Mitglied oder mehr, die
    Plattform-Verwaltung hat sie überall) – ohne Stufe wirkte eine Freigabe nicht (Rechte-Hinweis H1). Wer schon
    freigegeben ist und seine Stufe verloren hat, steht in page_json „editors“ und bleibt im Dialog abwählbar."""
    rows = db.query(f"SELECT id, name, gliederung FROM users WHERE active = 1 AND status = 'active' "
                    f"AND (recht_wiki >= {MITGLIED} OR recht_verwaltung >= {VERWALTUNG}) "
                    "ORDER BY name COLLATE NOCASE")
    return jsonify(users=rows)


@bp.put("/pages/<int:pid>/editors")
@wiki_required
def set_editors(pid):
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_delete(p):
        return jsonify(error="Nur der Ersteller oder die Wiki-Verwaltung kann Bearbeiter freigeben."), 403
    roh = json_body().get("user_ids") or []
    if not isinstance(roh, list):
        return jsonify(error="user_ids muss eine Liste sein."), 400
    ids = {int(x) for x in roh if isinstance(x, int) or (isinstance(x, str) and x.isdigit())}
    ids.discard(p["created_by"])
    # Neu freigegeben wird nur, wer eine Stufe in der Strömipedia hat – wie die Auswahl im Dialog; vorher landete ein Konto
    # ohne Stufe still in der Liste, und die Freigabe wirkte nicht (Kleinigkeiten 02.11.2026). Wer schon freigegeben ist
    # und die Stufe inzwischen verloren hat, bleibt stehen, bis ihn jemand abwählt (der Dialog zeigt ihn mit Vermerk).
    # Die Meldung nennt keine Namen – sonst verriete sie zu jeder Kennung den Namen, auch für Konten, die die Auswahl nicht zeigt.
    bisher = {r["user_id"] for r in db.query("SELECT user_id FROM wiki_editors WHERE page_id = ?", (pid,))}
    ohne_stufe = 0
    for uid in ids - bisher:
        u = db.query("SELECT recht_wiki, recht_verwaltung FROM users WHERE id = ? AND active = 1 AND status = 'active'",
                     (uid,), one=True)
        if u and not nutzt("wiki", u):
            ohne_stufe += 1
    if ohne_stufe:
        return jsonify(error=OHNE_STUFE_BEARBEITER % ("Ein gewähltes Konto hat" if ohne_stufe == 1
                                                      else f"{ohne_stufe} gewählte Konten haben")), 400
    with db.transaction():
        db.execute("DELETE FROM wiki_editors WHERE page_id = ?", (pid,))
        for uid in ids:
            # Nur freigeschaltete Konten – eine offene Kontoanfrage bekommt keine Bearbeitungsrechte.
            if db.query("SELECT 1 FROM users WHERE id = ? AND active = 1 AND status = 'active'", (uid,), one=True):
                db.execute("INSERT OR IGNORE INTO wiki_editors (page_id, user_id) VALUES (?, ?)", (pid, uid))
    return jsonify(editors=_editors(pid))


@bp.put("/pages/<int:pid>/share")
@wiki_required
def set_share(pid):
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not verwaltet("wiki"):
        return jsonify(error="Veröffentlichen darf nur die Wiki-Verwaltung."), 403
    d = json_body()
    if d.get("is_public") and restricted_ids(p)[1]:
        # Auch ein beschränkter Abschnitt darüber zählt: sonst läse jedermann im Netz, was
        # Angemeldete nicht sehen dürfen.
        return jsonify(error="Diese Seite liegt in einem lesebeschränkten Bereich und kann nicht "
                             "für alle Angemeldeten freigegeben werden. Bitte zuerst die Beschränkung aufheben."), 400
    if d.get("is_public") and d.get("public_children"):
        # Sonst geriete eine beschränkte Unterseite durch die Freigabe des Abschnitts ins Netz.
        drin = db.query(
            "WITH RECURSIVE teil(id) AS (SELECT id FROM wiki_pages WHERE id = ? "
            "  UNION SELECT k.id FROM wiki_pages k JOIN teil ON k.parent_id = teil.id) "
            "SELECT title FROM wiki_pages WHERE id IN (SELECT id FROM teil) AND id != ? "
            "  AND read_restricted = 1 AND deleted_at IS NULL ORDER BY title LIMIT 5", (pid, pid))
        if drin:
            namen = ", ".join(f"„{r['title']}“" for r in drin)
            return jsonify(error="In diesem Abschnitt liegen lesebeschränkte Seiten: " + namen +
                                 ". Bitte erst deren Beschränkung aufheben oder sie herausnehmen."), 400
    pub = 1 if d.get("is_public") else 0
    kids = 1 if (pub and d.get("public_children")) else 0
    db.execute("UPDATE wiki_pages SET is_public = ?, public_children = ? WHERE id = ?", (pub, kids, pid))
    return jsonify(page=page_json(_get_page(pid)))


# --- Kommentare ------------------------------------------------------------------------
# Jeder Endpunkt hier prüft das Leserecht an der Seite, zu der der Kommentar gehört – auch die
# schreibenden: ein Kommentar gibt Text aus der Seite wieder (die Fundstelle) und meldet sich
# bei ihren Beobachtern. Wie bei Seiten und Fassungen bedeutet 404 „gibt es nicht“ und 403
# „gibt es, aber nicht für dich“; dass eine Kennung vergeben ist, verrät für sich genommen
# nichts über den Inhalt.

def _comment_json(c, page):
    me = current_user()
    out = dict(c)
    # Erledigen und löschen: der Verfasser seine eigenen, der Seitenersteller fremde an seiner Seite erst ab Redakteur
    # (Entscheidung des Nutzers, 01.11.2026), die Wiki-Verwaltung alle.
    out["can_delete"] = bool(me and (verwaltet("wiki", me) or c["user_id"] == me["id"]
                                     or (schreibt("wiki", me) and page["created_by"] == me["id"])))
    out["can_edit"] = bool(me and (verwaltet("wiki", me) or c["user_id"] == me["id"]))
    return out


def _comment_page(c):
    """Die Seite zu einem Kommentar – ausdrücklich auch aus dem Papierkorb. _get_page blendet
    gelöschte Seiten aus; ohne Seite gäbe es nichts, woran die Rechte hängen."""
    return db.query("SELECT * FROM wiki_pages WHERE id = ?", (int(c["page_id"]),), one=True)


@bp.get("/pages/<int:pid>/comments")
@wiki_required
def list_comments(pid):
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    if not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    rows = db.query("SELECT c.*, u.name AS user_name FROM wiki_comments c LEFT JOIN users u ON u.id = c.user_id "
                    "WHERE c.page_id = ? ORDER BY c.id", (pid,))
    return jsonify(comments=[_comment_json(c, p) for c in rows])


@bp.post("/pages/<int:pid>/comments")
@wiki_required
def add_comment(pid):
    p = _get_page(pid)
    if not p:
        return jsonify(error="Seite nicht gefunden"), 404
    # Noch vor dem Rumpf: eine Antwort bekommt die geerbte Fundstelle zurückgeliefert (siehe
    # unten), und Kommentar-Kennungen sind durchzählbar. Ohne diese Prüfung ließe sich damit
    # Text aus einer beschränkten Seite herausziehen.
    if not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    d = json_body()
    body = (d.get("body") or "").strip()
    if not body:
        return jsonify(error="Der Kommentar ist leer."), 400
    parent_id = d.get("parent_id") or None
    quote = (d.get("quote") or "").strip()[:500]
    if parent_id:
        parent = db.query("SELECT * FROM wiki_comments WHERE id = ? AND page_id = ?", (parent_id, pid), one=True)
        if not parent:
            return jsonify(error="Kommentar nicht gefunden."), 400
        quote = parent["quote"]
    if parent_id:
        # Eine Antwort erbt die Fundstelle des Kommentars, an dem sie hängt.
        before = parent["quote_before"] if "quote_before" in parent else ""
        after = parent["quote_after"] if "quote_after" in parent else ""
    else:
        before = (d.get("quote_before") or "").strip()[:120]
        after = (d.get("quote_after") or "").strip()[:120]
    cid = db.execute(
        "INSERT INTO wiki_comments (page_id, parent_id, user_id, quote, quote_before, quote_after, body, created_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (pid, parent_id, current_user()["id"], quote, before, after, body[:5000], db.now()))
    c = db.query("SELECT c.*, u.name AS user_name FROM wiki_comments c LEFT JOIN users u ON u.id = c.user_id WHERE c.id = ?",
                 (cid,), one=True)
    notify_watchers(p, "Es gibt einen neuen Kommentar")
    return jsonify(comment=_comment_json(c, p)), 201


@bp.put("/comments/<int:cid>")
@wiki_required
def update_comment(cid):
    c = db.query("SELECT * FROM wiki_comments WHERE id = ?", (cid,), one=True)
    if not c:
        return jsonify(error="Kommentar nicht gefunden"), 404
    p = _comment_page(c)
    # Wer die Seite nicht lesen darf, rührt auch ihren Kommentarstrang nicht an: „erledigt“
    # wirkt auf alle Antworten mit und wäre sonst eine Fernsteuerung in einer fremden Seite.
    if not p or not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    if not _comment_json(c, p)["can_delete"]:
        return jsonify(error="Keine Berechtigung"), 403
    d = json_body()
    if "resolved" in d:
        db.execute("UPDATE wiki_comments SET resolved = ? WHERE id = ? OR parent_id = ?",
                   (1 if d["resolved"] else 0, cid, cid))
    if "body" in d:
        # Den Text ändern darf nur, wer ihn geschrieben hat – „erledigt“ dagegen auch der Seitenersteller.
        me = current_user()
        if c["user_id"] != me["id"] and not verwaltet("wiki", me):
            return jsonify(error="Nur der Verfasser kann seinen Kommentar ändern."), 403
        body = (d.get("body") or "").strip()
        if not body:
            return jsonify(error="Der Kommentar ist leer."), 400
        db.execute("UPDATE wiki_comments SET body = ? WHERE id = ?", (body[:5000], cid))
    return jsonify(ok=True)


@bp.delete("/comments/<int:cid>")
@wiki_required
def delete_comment(cid):
    c = db.query("SELECT * FROM wiki_comments WHERE id = ?", (cid,), one=True)
    if not c:
        return jsonify(error="Kommentar nicht gefunden"), 404
    p = _comment_page(c)
    if not p or not can_read(p):
        return jsonify(error="Diese Seite ist nur für freigegebene Konten sichtbar."), 403
    if not _comment_json(c, p)["can_delete"]:
        return jsonify(error="Nur der Kommentator, der Seitenersteller oder die Wiki-Verwaltung darf löschen."), 403
    db.execute("DELETE FROM wiki_comments WHERE id = ?", (cid,))
    return jsonify(ok=True)


# --- Dateien (Bilder, Videos) für Artikel -----------------------------------------------

@bp.post("/files")
@wiki_required
def upload_file():
    if not darf_hochladen():
        return jsonify(error=NUR_REDAKTION_DATEIEN), 403
    f = request.files.get("file") or request.files.get("image")
    if not f:
        return jsonify(error="Keine Datei empfangen."), 400
    # Ein HTML-Baustein bettet sich mit eigenem Skript gesandboxt ein (siehe media() in
    # __init__.py) – sicher für die Leser, aber wer ihn einstellen darf, bleibt trotzdem auf
    # die Wiki-Verwaltung beschränkt: automatisch für jeden Leser ausgeführter Inhalt ist etwas
    # anderes als ein Download, den sich jemand erst selbst öffnen müsste.
    # Dieselbe Endungsregel wie beim Ablegen (wiki_endung): Eine Datei ohne Endung mit erfundenem
    # Inhaltstyp lief sonst an dieser Prüfung vorbei und wurde erst in der Ablage zum .html.
    ext = wiki_endung(f)
    if ext in EMBED_EXT and not verwaltet("wiki"):
        return jsonify(error="HTML-Bausteine darf nur die Wiki-Verwaltung einstellen."), 403
    try:
        name, kind = store_wiki_file(f, current_app.config["MEDIA_DIR"])
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception as exc:
        # Der Grund ins Protokoll, nicht in die Antwort: Pillow und das Dateisystem nennen darin
        # Serverpfade. Die Antwort nennt nur die Art (fehlerart).
        current_app.logger.exception("Wiki-Upload von %s fehlgeschlagen", f.filename)
        return jsonify(error=f"Die Datei konnte nicht verarbeitet werden ({fehlerart(exc)})."), 400
    _datei_vermerken(name, f.filename or "", kind)
    url = f"/media/wiki/{name}"
    return jsonify(url=url, kind=kind, data={"filePath": url})


@bp.post("/files/drehung")
@wiki_required
def rotate_file():
    """Ein Artikelbild um eine Vierteldrehung kippen. Wie beim Zuschnitt entsteht eine neue
    Datei; das Ausgangsbild bleibt liegen."""
    if not darf_hochladen():
        return jsonify(error=NUR_REDAKTION_DATEIEN), 403
    d = request.get_json(silent=True) or {}
    name = str(d.get("file") or "").replace("/media/wiki/", "", 1)
    if not name:
        return jsonify(error="Kein Bild angegeben."), 400
    try:
        neu = rotate_wiki_image(current_app.config["MEDIA_DIR"], name, d.get("grad"))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception as exc:
        current_app.logger.exception("Drehen von %s fehlgeschlagen", name)
        return jsonify(error=f"Das Bild ließ sich nicht drehen ({fehlerart(exc)})."), 400
    _datei_vermerken(neu, name, "image")
    return jsonify(url=f"/media/wiki/{neu}")


@bp.post("/files/zuschnitt")
@wiki_required
def crop_file():
    """Ausschnitt eines Artikelbildes. Das Ergebnis ist eine neue Datei – das Ausgangsbild
    bleibt liegen, damit ein Zuschnitt sich rückgängig machen lässt und ein Bild, das an
    zwei Stellen steht, nicht an beiden seine Ränder verliert."""
    if not darf_hochladen():
        return jsonify(error=NUR_REDAKTION_DATEIEN), 403
    d = request.get_json(silent=True) or {}
    name = str(d.get("file") or "").replace("/media/wiki/", "", 1)
    if not name:
        return jsonify(error="Kein Bild angegeben."), 400
    try:
        neu = crop_wiki_image(current_app.config["MEDIA_DIR"], name,
                              (d.get("x"), d.get("y"), d.get("w"), d.get("h")))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception as exc:
        current_app.logger.exception("Zuschneiden von %s fehlgeschlagen", name)
        return jsonify(error=f"Das Bild ließ sich nicht zuschneiden ({fehlerart(exc)})."), 400
    _datei_vermerken(neu, name, "image")
    return jsonify(url=f"/media/wiki/{neu}")


# --- Für alle Angemeldeten freigegebene Seiten („öffentlich“; seit dem 01.11.2026 nur noch mit Anmeldung) -----------
# Früher las das jeder ohne Anmeldung (wiki.*, /oeffentlich). Heute liest es der Lesemodus: angemeldete Konten ohne
# Stufe in der Strömipedia (auth.wiki_lesemodus, public.js). Ohne Sitzung antworten diese Schnittstellen 401.

@public_bp.before_request
def _nur_angemeldet():
    if not current_user():
        return jsonify(error="Nicht angemeldet"), 401
    return None


def _public_page_json(p):
    out = {k: p[k] for k in ("id", "title", "slug", "parent_id", "content", "format", "updated_at")}
    out["bildmasse"] = wiki_bildmasse(current_app.config["MEDIA_DIR"], file_refs(p["content"]))     # wie page_json
    return out


@public_bp.get("/index")
def public_index():
    """Alle freigegebenen Einstiegsseiten (Seiten, die selbst freigegeben sind) – seit der Startseite über alle Module
    (02.11.2026) als Abschnitte mit der Zahl ihrer Seiten und den ersten Unterseiten (abschnitte), für die Karten der
    Übersicht im Lesemodus. Eine freigegebene Seite, die inzwischen unter einem beschränkten Abschnitt liegt, ist nicht
    mehr erreichbar (is_public) – dann gehört auch ihr Titel nicht in die Liste."""
    return jsonify(pages=abschnitte(sichtbare_seiten(lesemodus=True), lesemodus=True, kinder_max=UEBERSICHT_KINDER))


@public_bp.get("/tree")
def public_tree():
    """Der Seitenbaum des Lesemodus (Wunsch des Nutzers vom 30.11.2026: „Der Baum sollte für Personen ohne
    Mitgliedsrechte trotzdem die Ansicht mit ausklappen etc. haben“): alle Seiten, die für alle Angemeldeten freigegeben
    sind (sichtbare_seiten, dieselben Regeln wie is_public), in der Reihenfolge des Seitenbaums. parent_id nennt die
    Elternseite nur, wenn auch sie freigegeben ist – sonst steht die Seite oben, und ihr interner Platz bleibt verborgen."""
    rows = sichtbare_seiten(lesemodus=True)
    ids = {r["id"] for r in rows}
    return jsonify(pages=[{"id": r["id"], "title": r["title"], "slug": r["slug"], "icon": r["icon"],
                           "parent_id": r["parent_id"] if r["parent_id"] in ids else None} for r in rows])


# --- Abschnitte als Karten (Startseite über alle Module, 02.11.2026) --------------------------------------------------
# Die Startseite (app/start.py) und die Übersicht des Lesemodus zeigen die obersten Abschnitte als Karten: Titel, Zahl der
# Seiten, die ersten Unterseiten. Welche Seiten zählen, entscheiden dieselben Regeln wie Seitenbaum und Lesemodus.
UEBERSICHT_KINDER = 6          # Unterseiten je Karte auf der Übersicht der Strömipedia (wiki.js zeigt ebenso viele)
_ABSCHNITT_SPALTEN = ("id, title, slug, icon, parent_id, created_by, created_at, updated_at, is_public, "
                      "public_children, read_restricted")


def sichtbare_seiten(lesemodus=False):
    """Alle Seiten außerhalb des Papierkorbs, die das angemeldete Konto sieht, in der Reihenfolge des Seitenbaums: mit Stufe,
    was es lesen darf (readable, wie /tree), im Lesemodus, was für alle Angemeldeten freigegeben ist
    (_oeffentlich_laut_karte, wie /api/public)."""
    rows = db.query(f"SELECT {_ABSCHNITT_SPALTEN} FROM wiki_pages WHERE deleted_at IS NULL "
                    "ORDER BY position, title COLLATE NOCASE")
    if not lesemodus:
        return readable(rows)
    karte = _seitenkarte() if rows else {}
    return [r for r in rows if _oeffentlich_laut_karte(r, karte)]


def abschnitte(rows, lesemodus=False, kinder_max=3):
    """Die obersten Abschnitte aus rows (sichtbare_seiten): je Abschnitt Titel, Symbol, die Zahl seiner Seiten (er selbst
    und alles darunter, soweit sichtbar), die Zahl der direkten Unterseiten und die ersten kinder_max davon. Mit Stufe die
    Seiten der obersten Ebene; im Lesemodus die freigegebenen Einstiegsseiten (is_public) – Unterseiten nur, wenn der
    Einstieg samt Unterseiten freigegeben ist, sonst zeigt auch der Leser nur die Seite selbst."""
    kinder = {}
    for r in rows:
        kinder.setdefault(r["parent_id"], []).append(r)

    def darunter(pid):
        n, offen, gesehen = 0, [pid], {pid}
        while offen:
            for k in kinder.get(offen.pop(), []):
                if k["id"] not in gesehen:
                    gesehen.add(k["id"])
                    n += 1
                    offen.append(k["id"])
        return n

    out = []
    for w in ([r for r in rows if r["is_public"]] if lesemodus else kinder.get(None, [])):
        mit = not lesemodus or bool(w["public_children"])
        unter = kinder.get(w["id"], []) if mit else []
        out.append({"id": w["id"], "title": w["title"], "slug": w["slug"], "icon": w["icon"],
                    "public_children": w["public_children"], "updated_at": w["updated_at"],
                    "seiten": 1 + (darunter(w["id"]) if mit else 0), "kinder": len(unter),
                    "unterseiten": [{"title": k["title"], "slug": k["slug"], "icon": k["icon"]} for k in unter[:kinder_max]]})
    return out


def titel_zusaetze(seiten):
    """Gleichnamige Seiten (Befund F17 der Critique vom 04.12.2026, Entscheidung „Abschnitt nur bei Gleichheit“): {id →
    Abschnitt} für jede Seite, deren Titel unter seiten (was das Konto sieht, sichtbare_seiten) mehr als einmal vorkommt –
    ohne Rücksicht auf Groß/klein. Abschnitt ist die Elternseite; heißt die bei einer anderen gleichnamigen Seite genauso,
    die nächste Ebene darüber, die sich von allen anderen unterscheidet (sonst die Elternseite). Vorfahren werden nur unter
    seiten gesucht – den Namen einer Seite, die das Konto nicht sieht, nennt der Zusatz nie. Dieselbe Regel wie
    MD.titelZusaetze (markdown.js) für die Listen der Strömipedia; mit_zusatz macht daraus „Halten (Seiltechnik)“."""
    nach_id = {s["id"]: s for s in seiten}

    def schluessel(titel):
        return (titel or "").strip().lower()

    def kette(s):
        out, gesehen, p = [], {s["id"]}, nach_id.get(s["parent_id"])
        while p is not None and p["id"] not in gesehen:
            gesehen.add(p["id"])
            out.append(p["title"])
            p = nach_id.get(p["parent_id"])
        return out

    gruppen = {}
    for s in nach_id.values():
        gruppen.setdefault(schluessel(s["title"]), []).append(s)
    zusatz = {}
    for gruppe in gruppen.values():
        if len(gruppe) < 2:
            continue
        ketten = [kette(s) for s in gruppe]
        for i, s in enumerate(gruppe):
            meine = ketten[i]
            if not meine:
                continue
            ebene = next((e for e, t in enumerate(meine)
                          if all(j == i or len(k) <= e or schluessel(k[e]) != schluessel(t) for j, k in enumerate(ketten))), 0)
            zusatz[s["id"]] = meine[ebene]
    return zusatz


def mit_zusatz(titel, zusatz):
    return f"{titel} ({zusatz})" if zusatz else titel


def _seitenkarte():
    """Alle Seiten auf einen Griff (auch die im Papierkorb – eine Beschränkung dort zählt weiter):
    Grundlage, um die Freigabe vieler Treffer ohne eine Abfrage je Treffer und Ahnen zu klären.
    Die Suche des Lesemodus läuft über viele Treffer; je Treffer mehrere Abfragen wären eine
    Einladung, den Server zu beschäftigen."""
    return {r["id"]: r for r in db.query(
        "SELECT id, parent_id, is_public, public_children, read_restricted, deleted_at FROM wiki_pages")}


def _oeffentlich_laut_karte(page, karte):
    """is_public(), nur mit der Karte statt mit Datenbankabfragen – dieselben Regeln: Eine
    Beschränkung irgendwo in der Ahnenreihe schlägt jede Freigabe; sonst zählt die eigene Freigabe
    oder die eines Vorfahren samt Unterseiten (der nicht im Papierkorb liegt)."""
    if page["read_restricted"]:
        return False
    erbt, pid, gesehen = False, page["parent_id"], set()
    while pid is not None and pid not in gesehen:
        gesehen.add(pid)
        a = karte.get(pid)
        if not a:
            break
        if a["read_restricted"]:
            return False
        if a["is_public"] and a["public_children"] and not a["deleted_at"]:
            erbt = True
        pid = a["parent_id"]
    return bool(page["is_public"]) or erbt


@public_bp.get("/search")
def public_search():
    """Suche im öffentlichen Wiki – nur über freigegebene Seiten. Wie /api/wiki/search mit gesamt und mehr;
    alle=1 (Trefferseite) liefert bis zu 100 statt 20 Treffer. id: dieselbe Kennung wie im Baum des Lesemodus
    (/api/public/tree), dort steht der Pfad der Seite."""
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify(results=[])
    terms = _suchbegriffe(q)
    where = " AND ".join(["(title LIKE ? ESCAPE '\\' OR content LIKE ? ESCAPE '\\')"] * len(terms))
    args = []
    for t in terms:
        args += [_like(t), _like(t)]
    kandidaten = 500
    rows = db.query(
        f"SELECT id, title, slug, content, format, parent_id, is_public, public_children, read_restricted "
        f"FROM wiki_pages WHERE deleted_at IS NULL AND {where} ORDER BY title COLLATE NOCASE LIMIT {kandidaten}", args)
    karte = _seitenkarte() if rows else {}
    frei = [r for r in rows if _oeffentlich_laut_karte(r, karte)]
    grenze = SUCHE_SEITE if request.args.get("alle") == "1" else 20
    results = [{"id": r["id"], "title": r["title"], "slug": r["slug"], "snippet": _ausschnitt(r["content"], terms)}
               for r in frei[:grenze]]
    return jsonify(results=results, terms=terms, gesamt=len(frei), mehr=len(rows) >= kandidaten)


@public_bp.get("/pages/<slug>")
def public_page(slug):
    p = _get_page(slug)
    if not p or not is_public(p):
        return jsonify(error="Diese Seite ist nicht für alle Angemeldeten freigegeben."), 404
    # Besuch vermerken wie get_page – „Zuletzt besucht“ der Startseite (app/start.py) auch im Lesemodus.
    if wiki_lesemodus():
        db.execute("INSERT INTO wiki_views (user_id, page_id, seen_at) VALUES (?,?,?) "
                   "ON CONFLICT(user_id, page_id) DO UPDATE SET seen_at = excluded.seen_at",
                   (current_user()["id"], p["id"], db.now()))
    root = public_root(p)
    tree_rows = []
    if root and root["public_children"]:
        def collect(pid):
            # Beschränkte Seiten samt allem darunter bleiben draußen – der Baum steht im Lesemodus.
            for k in db.query("SELECT id, title, slug, parent_id FROM wiki_pages "
                              "WHERE parent_id = ? AND deleted_at IS NULL AND read_restricted = 0 "
                              "ORDER BY position, title COLLATE NOCASE", (pid,)):
                tree_rows.append(k)
                collect(k["id"])
        tree_rows.append({"id": root["id"], "title": root["title"], "slug": root["slug"], "parent_id": None})
        collect(root["id"])
    else:
        tree_rows.append({"id": p["id"], "title": p["title"], "slug": p["slug"], "parent_id": None})
    return jsonify(page=_public_page_json(p), tree=tree_rows, root_slug=root["slug"] if root else p["slug"])


def file_is_public(filename):
    """Ein Wiki-Anhang darf ein angemeldetes Konto ohne Wiki-Stufe sehen, wenn ihn eine freigegebene Seite einbindet.
    Die Zuordnung steht indiziert in wiki_page_files – kein LIKE über alle Seiteninhalte."""
    # Genauso normalisiert wie beim Eintragen in file_refs, sonst passt ein kodierter Name nicht.
    ref = unquote(filename or "").strip("/")
    rows = db.query("SELECT p.* FROM wiki_page_files f JOIN wiki_pages p ON p.id = f.page_id "
                    "WHERE f.file = ? AND p.deleted_at IS NULL", (ref,))
    return any(is_public(p) for p in rows)
