"""Nutzerverwaltung für Administratoren."""
import secrets

from flask import Blueprint, current_app, jsonify

from . import db, einfuehrung, einstellungen, ki, medienpflege, module, start
from .auth import (EMAIL_RE, MIN_PW, MODULE, STUFEN_JE_MODUL, VERWALTUNG, VORGABE_NEU, admin_required, can_reset,
                   clear_attempts, current_user, eingabefehler_abfangen, json_body, public_user, send_reset_mail)
from .images import delete_avatar
from .mailer import send_mail, versand
from .material.services import Abgelehnt
from .material.services import beschriftung as mat_beschriftung
from .material.services import antrag as mat_antrag
from .material.services import freigaben as mat_freigaben
from .material.services import journal as mat_journal
from .material.services import loeschung as mat_loeschung
from .material.services import recherche as mat_recherche
from .material.services.rechte import rollen_lesen
from werkzeug.security import generate_password_hash

bp = Blueprint("admin", __name__, url_prefix="/api/admin")
eingabefehler_abfangen(bp)


# Vorgabe für neue Konten: Mitglied in der Materialablage, sonst nichts (auth.VORGABE_NEU, gilt auch für Kontoanfragen).
VORGABE = dict(VORGABE_NEU)
# Was am Konto zum Modul Material gehört – Änderungen daran stehen im Journal des Moduls. Das Häkchen mat_katalog gibt
# es seit Schritt 10 nicht mehr (die Spalte seit Schritt 37).
MATERIAL_SPALTEN = ("recht_material", "mat_pruefer", "urkundennummer")
OHNE_NAMEN = ("Erst einen Namen eintragen – in der Materialablage steht jeder mit Namen in Journal und Protokollen. Ohne "
              "Namen geht nur Materialablage „–“.")


def _rechte_lesen(d, basis):
    """Stufen aus der Anfrage über den Bestand legen. Nur bekannte Module, nur die Stufen, die es im Modul gibt
    (auth.STUFEN_JE_MODUL) – ein Tippfehler verteilt keine Rechte. Redakteur (2) gibt es nur in Strömipedia,
    Ankerplätzen und Riegenkarten; die Leitstelle kennt nur „kein Zugriff“ und Verwaltung, und Verwaltung dort zieht
    alle anderen Module auf Verwaltung: So steht in der Matrix, was gilt. Die Materialablage ist seit Schritt 10 wieder
    ein Modul wie die anderen (Mitglied: Modulzugang, Bestand über Freigaben; Verwaltung: Material-Verwaltung)."""
    neu = dict(basis)
    angaben = d.get("rechte")
    if not isinstance(angaben, dict):
        raise ValueError("„rechte“ muss ein Objekt mit den Modulen sein.")
    for modul, wert in angaben.items():
        if modul not in MODULE:
            raise ValueError(f"Unbekanntes Modul „{modul}“.")
        if isinstance(wert, bool) or not isinstance(wert, int) or wert not in STUFEN_JE_MODUL[modul]:
            if modul == "verwaltung":
                raise ValueError("In der Leitstelle gibt es nur „kein Zugriff“ (0) oder „Verwaltung“ (3).")
            if modul == "material":
                raise ValueError("In der Materialablage gibt es „kein Zugriff“ (0), „Mitglied“ (1) und "
                                 "„Verwaltung“ (3).")
            raise ValueError("Eine Stufe ist 0 (kein Zugriff), 1 (Mitglied), 2 (Redakteur) oder 3 (Verwaltung).")
        neu[modul] = wert
    if neu["verwaltung"] == VERWALTUNG:
        neu = {m: VERWALTUNG for m in MODULE}
    return neu


def _braucht_namen(rechte, mat):
    """Braucht das Konto einen Namen? Mit Stufe Mitglied oder Verwaltung in der Materialablage (die Plattform-Verwaltung
    ausgenommen – sie hat die Stufe von selbst, ihr Konto bleibt auch ohne Namen bearbeitbar) oder mit dem Häkchen
    Prüfer. Ohne Namen gäbe es im Modul ohnehin keinen Zugang – wer handelt, steht namentlich im Journal."""
    return bool((int(rechte.get("material") or 0) >= 1 and int(rechte.get("verwaltung") or 0) < VERWALTUNG)
                or mat.get("mat_pruefer"))


@bp.post("/testmail")
@admin_required
def testmail():
    """Eine Probemail verschicken und wörtlich berichten, was der Mailserver dazu sagt.

    Gedacht zum Nachsehen, wenn Mails nicht ankommen: Ob es an der Verbindung liegt, an der
    Anmeldung oder daran, dass die Gegenseite den Empfänger abweist, steht in der Antwort.
    Inhalt und Betreff sind fest – der Knopf verschickt nichts, was jemand hineinschreiben
    könnte. Ohne Angabe geht die Mail an die eigene Adresse."""
    cfg = current_app.config
    ich = current_user()
    ziel = (json_body().get("to") or "").strip() or ich["email"]
    if not EMAIL_RE.match(ziel):
        return jsonify(error="Bitte eine gültige E-Mail-Adresse angeben."), 400
    if not cfg.get("SMTP_HOST"):
        return jsonify(ok=False, meldung="SMTP ist nicht eingerichtet (SMTP_HOST fehlt). "
                                         "Ohne Mailserver schreibt die Anwendung Mails nur ins Log.",
                       an=ziel, absender=cfg.get("MAIL_FROM", ""))
    ok, meldung = versand(
        ziel, f"{cfg['SITE_NAME']} – Probemail",
        f"Diese Mail hat {ich['name'] or ich['email']} in der Leitstelle von {cfg['SITE_NAME']} "
        "ausgelöst, um den Versand zu prüfen.\n\n"
        "Kommt sie an, funktioniert der Weg vom Server bis zu diesem Postfach. Landet sie im "
        "Spam oder gar nicht, liegt es meist an SPF, DKIM oder DMARC der Absenderdomain – die "
        "Unzustellbarkeitsmeldung nennt den Grund.\n")
    current_app.logger.info("Probemail an %s von %s: %s", ziel, ich["email"], meldung)
    return jsonify(ok=ok, meldung=meldung, an=ziel, absender=cfg.get("MAIL_FROM", ""),
                   umschlag=(cfg.get("SMTP_ENVELOPE_FROM") or "").strip() or None)


@bp.get("/einstellungen")
@admin_required
def einstellungen_lesen():
    """Alle einstellbaren Werte samt Herkunft. Das Mailkennwort ist nie dabei."""
    return jsonify(**einstellungen.als_json(), aus=einstellungen.abgeschaltet())


@bp.put("/einstellungen")
@admin_required
def einstellungen_schreiben():
    """Werte speichern. Sie gelten ab der nächsten Anfrage, auch in den anderen Arbeitsprozessen.

    Unbekannte Schlüssel werden übergangen – so kann kein Aufruf von außen beliebige Werte in
    die Konfiguration schreiben."""
    d = json_body()
    try:
        anzahl = einstellungen.speichern(d.get("werte") or {}, current_user()["id"])
    except ValueError as exc:
        # „feld“: der Schlüssel des unbrauchbaren Werts – die Leitstelle zeigt den Fehler dort (UI/UX-Audit LS-04).
        feld = getattr(exc, "feld", None)
        return (jsonify(error=str(exc), feld=feld) if feld else jsonify(error=str(exc))), 400
    einstellungen.anwenden()
    current_app.logger.info("Einstellungen geändert von %s: %s Felder", current_user()["email"], anzahl)
    return jsonify(**einstellungen.als_json(), gespeichert=anzahl)


@bp.delete("/einstellungen/<schluessel>")
@admin_required
def einstellungen_zuruecksetzen(schluessel):
    """Einen Wert wieder aus .env und Vorgabe holen."""
    if not einstellungen.zuruecksetzen(schluessel):
        return jsonify(error="Diese Einstellung gibt es nicht."), 404
    current_app.logger.info("Einstellung %s von %s zurückgesetzt", schluessel, current_user()["email"])
    return jsonify(**einstellungen.als_json())


@bp.get("/videos")
@admin_required
def videos():
    """Stand der Videopflege – ob im Hintergrund noch Bestandsvideos gewandelt werden."""
    return jsonify(medienpflege.stand(current_app))


@bp.get("/users")
@admin_required
def list_users():
    """Alle Konten mit ihren Inhalten. In der Materialablage zusätzlich die Zahl gültiger Freigaben (mat_freigaben, für die
    Marken „n Freigaben“ und „wirkt nicht – kein Zugang“) – für alle Konten aus einer gruppierten Abfrage, nicht je
    Konto eine."""
    rows = db.query(
        "SELECT u.*, (SELECT COUNT(*) FROM albums a WHERE a.owner_id = u.id) AS album_count, "
        "(SELECT COUNT(*) FROM photos p WHERE p.owner_id = u.id) AS photo_count, "
        # Artikel, die der Nutzer angelegt hat – ohne den Papierkorb, der zählt nicht als Inhalt.
        "(SELECT COUNT(*) FROM wiki_pages w WHERE w.created_by = u.id AND w.deleted_at IS NULL) AS page_count, "
        # Riegenkarten (Rechte-Hinweis H5, für Schritt 7 der Inbetriebnahme): angelegte Lehrgänge und eigene Kataloge.
        "(SELECT COUNT(*) FROM pruef_lehrgaenge l WHERE l.created_by = u.id) AS lehrgang_count, "
        "(SELECT COUNT(*) FROM pruef_kataloge k WHERE k.created_by = u.id) AS katalog_count "
        "FROM users u ORDER BY (u.status = 'pending') DESC, u.created_at")
    zahlen = mat_freigaben.zahlen_je_konto()
    out = []
    for r in rows:
        u = public_user(r)
        for k in ("album_count", "photo_count", "page_count", "lehrgang_count", "katalog_count"):
            u[k] = r[k]
        u["last_login"] = r["last_login"]
        u["mat_freigaben"] = zahlen.get(r["id"], (0,))[0]
        out.append(u)
    return jsonify(users=out)


@bp.post("/users")
@admin_required
def create_user():
    """Ein Konto anlegen – ohne Angabe mit der Vorgabe (Mitglied in der Materialablage). Stufe Mitglied oder Verwaltung im
    Modul Material und das Häkchen Prüfer gibt es nur mit Namen. Der Rolleneintrag im Journal des Moduls trägt keine
    E-Mail – er bleibt auch nach dem Löschen des Kontos stehen."""
    d = json_body()
    email = (d.get("email") or "").strip().lower()
    if not EMAIL_RE.match(email):
        return jsonify(error="Bitte eine gültige E-Mail-Adresse angeben."), 400
    if db.query("SELECT 1 FROM users WHERE email = ?", (email,), one=True):
        return jsonify(error="Für diese E-Mail-Adresse gibt es bereits ein Konto."), 409
    pw = d.get("password") or secrets.token_urlsafe(12)
    if len(pw) < MIN_PW:
        return jsonify(error=f"Das Passwort muss mindestens {MIN_PW} Zeichen lang sein."), 400
    try:
        rechte = _rechte_lesen(d, VORGABE) if "rechte" in d else dict(VORGABE)
        mat = rollen_lesen(d, {}, rechte)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Abgelehnt as exc:
        return jsonify(error=str(exc)), exc.code
    name = (d.get("name") or "").strip()
    if _braucht_namen(rechte, mat) and not name:
        return jsonify(error=OHNE_NAMEN), 400
    spalten = [f"recht_{m}" for m in MODULE] + list(mat)
    with db.transaction():
        uid = db.execute(
            f"INSERT INTO users (email, password_hash, name, gliederung, phone, {', '.join(spalten)}, created_at) "
            f"VALUES ({','.join('?' * (6 + len(spalten)))})",
            (email, generate_password_hash(pw), name, (d.get("gliederung") or "").strip(),
             (d.get("phone") or "").strip(), *(rechte[m] for m in MODULE), *mat.values(), db.now()))
        neu = dict(mat, recht_material=rechte["material"])
        if neu["recht_material"] or neu["mat_pruefer"]:
            mat_journal.eintragen("user", uid, "rollen", None, neu)
    u = db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
    mailed = False
    if d.get("send_invite"):
        try:
            mailed = bool(send_reset_mail(u))
        except Exception as exc:
            current_app.logger.error("Einladung an %s fehlgeschlagen: %s", email, exc)
    out = public_user(u)
    return jsonify(user=out, initial_password=None if d.get("password") else pw, invite_sent=mailed), 201


@bp.put("/users/<int:uid>")
@admin_required
def update_user(uid):
    u = db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
    if not u:
        return jsonify(error="Konto nicht gefunden"), 404
    d = json_body()
    vals = {}
    for f in ("name", "gliederung", "phone"):
        if f in d:
            vals[f] = (d.get(f) or "").strip()
    if "email" in d:
        email = (d.get("email") or "").strip().lower()
        if not EMAIL_RE.match(email):
            return jsonify(error="Bitte eine gültige E-Mail-Adresse angeben."), 400
        other = db.query("SELECT id FROM users WHERE email = ?", (email,), one=True)
        if other and other["id"] != uid:
            return jsonify(error="Diese E-Mail-Adresse wird bereits verwendet."), 409
        vals["email"] = email
    if "rechte" in d or any(k in d for k in ("mat_pruefer", "mat_katalog", "urkundennummer")):
        # mat_katalog: rollen_lesen antwortet 400 – das Häkchen gibt es nicht mehr.
        rechte = {m: u[f"recht_{m}"] for m in MODULE}
        try:
            if "rechte" in d:
                rechte = _rechte_lesen(d, rechte)
            mat = rollen_lesen(d, u, rechte)
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        except Abgelehnt as exc:
            return jsonify(error=str(exc)), exc.code
        # Wer sich selbst die Verwaltung nähme, käme an diese Seite nicht mehr heran – und wäre das
        # letzte Verwaltungskonto, stünde die Anwendung ohne da.
        if uid == current_user()["id"] and rechte["verwaltung"] < VERWALTUNG:
            return jsonify(error="Du kannst dir nicht selbst die Verwaltungsrechte entziehen."), 400
        for m in MODULE:
            vals[f"recht_{m}"] = rechte[m]
        vals.update(mat)
    # Stufe in der Materialablage und Häkchen Prüfer nur mit Namen – geprüft, wenn eines neu dazukommt (die Stufe steigt,
    # das Häkchen kommt) oder der Name verschwindet: So lässt sich ein namenloses Konto aus der Zeit davor weiter
    # bearbeiten (etwa um die Stufe zu senken oder das Häkchen zu nehmen).
    name = vals.get("name", u["name"] or "")
    if not name:
        stufen = {"material": vals.get("recht_material", u["recht_material"] or 0),
                  "verwaltung": vals.get("recht_verwaltung", u["recht_verwaltung"] or 0)}
        pruefer = vals.get("mat_pruefer", u["mat_pruefer"])
        neu_dazu = (stufen["material"] > (u["recht_material"] or 0) and _braucht_namen(stufen, {})) or (
            pruefer and not u["mat_pruefer"])
        if _braucht_namen(stufen, {"mat_pruefer": pruefer}) and (name != (u["name"] or "") or neu_dazu):
            return jsonify(error=OHNE_NAMEN), 400
    if "active" in d:
        active = 1 if d.get("active") else 0
        if uid == current_user()["id"] and not active:
            return jsonify(error="Du kannst dein eigenes Konto nicht deaktivieren."), 400
        vals["active"] = active
    if d.get("password"):
        if len(d["password"]) < MIN_PW:
            return jsonify(error=f"Das Passwort muss mindestens {MIN_PW} Zeichen lang sein."), 400
        vals["password_hash"] = generate_password_hash(d["password"])
    if vals:
        sets = ", ".join(f"{k} = ?" for k in vals)
        with db.transaction():
            db.execute(f"UPDATE users SET {sets} WHERE id = ?", (*vals.values(), uid))
            # Wer Prüfer ist und mit welcher Urkundennummer, gehört zur Nachvollziehbarkeit der Prüfungen.
            mat_journal.aenderung("user", uid, {k: u[k] for k in MATERIAL_SPALTEN},
                                  {k: vals.get(k, u[k]) for k in MATERIAL_SPALTEN}, action="rollen")
    if "password_hash" in vals:
        # Ein Admin setzt das Passwort meist genau dann neu, wenn sich jemand ausgesperrt hat –
        # ohne das Löschen der Fehlversuche bliebe die Anmeldung trotzdem gesperrt.
        clear_attempts(sorted({f"mail:{u['email']}", f"mail:{vals.get('email', u['email'])}"}))
    # Deaktiviert, Stufe gesenkt oder ohne Namen: Fiel damit der letzte Materialwart eines Ordners mit offenem
    # Änderungsantrag weg, bekommt die Material-Verwaltung eine Mail (Modul Material, N5). „mail“: ob eine ging.
    mail = (mat_antrag.ohne_verwalter_nach_vorgang()
            if {"active", "recht_material", "recht_verwaltung", "name"} & set(vals) else False)
    return jsonify(user=public_user(db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)), mail=mail)


@bp.post("/users/<int:uid>/reset-mail")
@admin_required
def reset_mail(uid):
    u = db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
    if not u:
        return jsonify(error="Konto nicht gefunden"), 404
    # /api/auth/reset weist den Token für gesperrte Konten ab – dann wäre der verschickte Link wertlos.
    if not can_reset(u):
        return jsonify(error="Für dieses Konto lässt sich kein Passwort-Link erzeugen. "
                             "Bitte das Konto zuerst freigeben bzw. wieder aktivieren."), 400
    try:
        sent = send_reset_mail(u)
    except Exception as exc:
        return jsonify(error=f"Versand fehlgeschlagen: {exc}"), 500
    return jsonify(ok=True, sent=bool(sent),
                   message="E-Mail verschickt." if sent else "Kein Mailserver eingerichtet – der Link steht im Protokoll des Servers.")


@bp.delete("/users/<int:uid>")
@admin_required
def delete_user(uid):
    u = db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
    if not u:
        return jsonify(error="Konto nicht gefunden"), 404
    me = current_user()["id"]
    if uid == me:
        return jsonify(error="Du kannst dein eigenes Konto nicht löschen."), 400
    bild = u.get("avatar") or ""
    # Inhalte bleiben erhalten und gehen an den ausführenden Administrator über –
    # entweder vollständig oder gar nicht, sonst stünde der Bestand halb umgeschrieben da.
    # Die Schreibsperre von Anfang an: Zwischen dem Aufräumen in der Materialablage und dem Löschen
    # soll keine neue Freigabe oder Zuordnung an das Konto dazukommen.
    with db.transaction(sofort=True):
        # Modul Material (Löschkonzept): Journal je Freigabe und Zuordnung, Zuordnungen lösen,
        # Entwürfe, Meldungen und Suchprotokoll ohne Namen – vor dem Löschen, solange der
        # Kontoverweis noch auflösbar ist.
        mat_loeschung.konto_loeschen_vorbereiten(uid)
        # KI-Läufe (app/ki.py): der Name dessen, der gestartet hat, wird „(gelöschtes Konto)“; ein laufender Lauf ohne
        # Meldung aus dem Produktdialog bekommt das Abbruch-Kennzeichen, seine Dateien gehen nach dem COMMIT (C5/C6 A).
        ki_ohne_meldung = mat_recherche.konto_geloescht(uid)
        ki.konto_loeschen(uid)
        # Grenzstein im Journal am Konto: users.id wird nach dem Löschen der höchsten Kennung neu vergeben – der
        # Verlauf eines Nachfolgers mit derselben Kennung beginnt nach diesem Eintrag (journal.lesen schneidet an der
        # letzten Löschung, unabhängig von der Uhrzeit). Ohne Inhalt, nur Aktion und Handelnder.
        mat_journal.eintragen("user", uid, "geloescht")
        db.execute("UPDATE albums SET owner_id = ? WHERE owner_id = ?", (me, uid))
        db.execute("UPDATE photos SET owner_id = ? WHERE owner_id = ?", (me, uid))
        db.execute("UPDATE wiki_pages SET created_by = ? WHERE created_by = ?", (me, uid))
        db.execute("UPDATE wiki_pages SET updated_by = ? WHERE updated_by = ?", (me, uid))
        db.execute("UPDATE wiki_revisions SET user_id = ? WHERE user_id = ?", (me, uid))
        db.execute("UPDATE wiki_files SET user_id = ? WHERE user_id = ?", (me, uid))
        # Riegenkarten: Kataloge gehören ihrem Ersteller (Redakteur pflegt nur eigene) – ohne die Übernahme fiele der
        # Katalog still an die Verwaltung (created_by NULL), wie Seiten und Alben gehen auch sie an dich.
        db.execute("UPDATE pruef_kataloge SET created_by = ? WHERE created_by = ?", (me, uid))
        # Ausbilder ist nur ein Konto (01.11.2026): Mit dem Konto gehen seine Einträge als Ausbilder – sonst blieben sie
        # über ON DELETE SET NULL als Freitext-Ausbilder stehen, die es nicht mehr gibt. Was es geprüft hat, steht mit
        # Namen an den Bewertungen und bleibt.
        db.execute("DELETE FROM pruef_ausbilder WHERE user_id = ?", (uid,))
        # Startseite: letzter Besuch und „Zuletzt besucht“ (Merker in mat_meta, app/start.py) gehen mit dem Konto.
        start.konto_vergessen(uid)
        # Einführung: der Stand der Übungen (Merker in mat_meta, app/einfuehrung.py) geht ebenso mit.
        einfuehrung.konto_vergessen(uid)
        db.execute("DELETE FROM users WHERE id = ?", (uid,))
    # Erst nach dem Festschreiben: Bricht die Umschreibung ab, bleibt das Konto samt Bild (und den Dateien seiner
    # Recherchen ohne Meldung) stehen.
    delete_avatar(current_app.config["MEDIA_DIR"], bild)
    mat_recherche.konto_geloescht_nachher(ki_ohne_meldung)
    return jsonify(ok=True, mail=mat_antrag.ohne_verwalter_nach_vorgang())


@bp.get("/users/<int:uid>/material-folgen")
@admin_required
def material_folgen(uid):
    """Was das Löschen des Kontos in der Materialablage bewirkt – Zahlen für den Dialog „Löschen“: Freigaben, Zuordnungen,
    offene Entwürfe und abgeschlossene Prüfungen (material.services.loeschung.folgen). Dazu „letzter_materialwart“: die
    Gliederungen, deren einziger Materialwart heute dieses Konto ist (freigaben.einziger_materialwart) – Löschen,
    Deaktivieren und Material „–“ ließen sie ohne Materialwart, Dialog und Tabelle fragen dann nach. Nur eine Warnung:
    update_user und delete_user speichern trotzdem."""
    if not db.query("SELECT 1 FROM users WHERE id = ?", (uid,), one=True):
        return jsonify(error="Konto nicht gefunden"), 404
    return jsonify(dict(mat_loeschung.folgen(uid), letzter_materialwart=mat_freigaben.einziger_materialwart(uid)))


# Verlauf des Kontos in der Materialablage (E3 A): so viele Einträge, neueste zuerst.
KONTO_JOURNAL_MAX = 50


@bp.get("/users/<int:uid>/journal")
@admin_required
def konto_journal(uid):
    """Verlauf des Kontos in der Materialablage für die Leitstelle (Entscheidung E3 A, 26.10.2026): die letzten
    KONTO_JOURNAL_MAX Einträge des Journals am Konto (entity „user“) – Stufe und Häkchen „Prüfer“ (rollen),
    Urkundennummer, Unterschrift –, je mit Zeit und Handelndem (Name, nie die E-Mail), als fertige Zeilen
    (beschriftung.journal_zeilen). Die Unterschrift steht nur als „hinterlegt“ bzw. „–“ da, ohne Bild und ohne den
    Fingerabdruck, den das Journal trägt. Einträge eines gelöschten Kontos, das dieselbe Kennung hatte (users.id wird
    nach dem Löschen der höchsten neu vergeben), bleiben draußen: Seit dem 26.10.2026 schreibt delete_user einen
    Eintrag „geloescht“, an dem journal.lesen schneidet (nach der Journalkennung, nicht nach der Uhr); für ältere
    Löschungen ohne ihn bleibt der Vergleich mit dem Anlagezeitpunkt (sekundengenau)."""
    u = db.query("SELECT id, created_at FROM users WHERE id = ?", (uid,), one=True)
    if not u:
        return jsonify(error="Konto nicht gefunden"), 404
    eintraege = [e for e in mat_journal.lesen([("user", uid)], grenze=KONTO_JOURNAL_MAX)
                 if (e["created_at"] or "") >= (u["created_at"] or "")]
    for e in eintraege:
        for seite in ("vorher", "nachher"):
            if e[seite] and "unterschrift" in e[seite]:
                e[seite] = dict(e[seite], unterschrift="hinterlegt" if e[seite]["unterschrift"] else None)
    return jsonify(eintraege=mat_beschriftung.journal_zeilen(eintraege), max=KONTO_JOURNAL_MAX)


@bp.post("/users/<int:uid>/approve")
@admin_required
def approve_user(uid):
    u = db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
    if not u:
        return jsonify(error="Konto nicht gefunden"), 404
    # Nur offene Anfragen freigeben: sonst würde dieser Endpunkt ein bewusst deaktiviertes Konto
    # wieder scharf schalten und dazu eine Freigabe-Mail verschicken.
    if (u.get("status") or "active") != "pending":
        return jsonify(error="Zu diesem Konto gibt es keine offene Anfrage. Ein deaktiviertes Konto "
                             "wird in der Leitstelle über „Bearbeiten“ wieder aktiviert."), 400
    with db.transaction():
        db.execute("UPDATE users SET status = 'active', active = 1 WHERE id = ?", (uid,))
        # Mit der Freischaltung wirkt die Stufe aus der Kontoanfrage (Vorgabe: Mitglied in der Materialablage) – sie steht
        # wie beim Anlegen in der Nutzerverwaltung im Journal des Moduls, mit der freischaltenden Verwaltung als
        # Handelnder. Abgelehnte Anfragen hinterlassen dort nichts.
        neu = {"recht_material": u["recht_material"] or 0, "mat_pruefer": int(bool(u["mat_pruefer"]))}
        if neu["recht_material"] or neu["mat_pruefer"]:
            mat_journal.eintragen("user", uid, "rollen", None, dict(neu, grund="Kontoanfrage freigegeben"))
    cfg = current_app.config
    mailed = False
    try:
        mailed = send_mail(u["email"], f"{cfg['SITE_NAME']} – dein Konto ist freigegeben",
                           f"Hallo {u['name'] or u['email']},\n\ndein Konto bei {cfg['SITE_NAME']} wurde freigegeben. "
                           f"Du kannst dich jetzt anmelden:\n\n{cfg['BASE_URL'].rstrip('/')}/login\n"
                           + (_dev_hinweis_mail(cfg) if module.dev_umgebung() else ""))
    except Exception as exc:
        current_app.logger.error("Freigabe-Mail an %s fehlgeschlagen: %s", u["email"], exc)
    # mailserver: ob überhaupt einer eingerichtet ist – die Leitstelle unterscheidet so „keine E-Mail: kein Mailserver“
    # von „Versand gescheitert“ (Rechte-Hinweis H6; mailed ist in beiden Fällen false).
    return jsonify(user=public_user(db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)), mailed=bool(mailed),
                   mailserver=bool(cfg.get("SMTP_HOST")))


def _dev_hinweis_mail(cfg):
    """Auf dev (module.dev_umgebung) der Hinweis „Entwicklungsserver“ auch in der Freigabe-Mail – derselbe Wortlaut wie im
    Dialog nach jeder Anmeldung (base.html), Wunsch vom 15.11.2026."""
    text = ("\nWichtig: Dies ist der Entwicklungsserver von strömis.de, nicht die eigentliche Plattform. Hier werden neue "
            "Funktionen erprobt, bevor sie auf die eigentliche Plattform kommen.\n\n"
            "- Daten können sich jederzeit ändern, verschwinden oder neu auftauchen.\n"
            "- Es kann und wird zu Fehlern und Problemen kommen.\n")
    if cfg.get("FEHLER_EMAIL"):
        text += (f"\nFehler und Verbesserungsvorschläge bitte mit Screenshot und/oder Beschreibung an "
                 f"{cfg['FEHLER_EMAIL']} schicken.\n")
    return text


@bp.post("/users/<int:uid>/reject")
@admin_required
def reject_user(uid):
    u = db.query("SELECT * FROM users WHERE id = ? AND status = 'pending'", (uid,), one=True)
    if not u:
        return jsonify(error="Keine offene Anfrage zu diesem Konto."), 404
    with db.transaction():
        # Auch eine Anfrage kann schon Einträge am Konto haben (Stufe vor der Freigabe geändert) – Grenzstein wie in
        # delete_user, damit ein Nachfolger mit derselben Kennung sie nicht in seinem Verlauf sieht.
        mat_journal.eintragen("user", uid, "geloescht")
        db.execute("DELETE FROM users WHERE id = ?", (uid,))
    return jsonify(ok=True)
