"""Bestand: Ordnerbaum je Gliederung und die Artikel darin.

Regeln aus dem Konzept, wie sie hier umgesetzt sind:
  - Auf oberster Ebene stehen nur Gliederungen. Darunter ist der Baum frei verschachtelbar (Standort,
    Fahrzeug, Set, persönlich, sonstiges). So hat jeder Artikel eine Gliederung – und damit die beiden
    Systemordner, in die ihn Sperre und Aussonderung verschieben.
  - Legt jemand eine Gliederung an, entstehen darunter „Gesperrt“ und „Ausgesondert“. Sie lassen sich
    weder umbenennen noch verschieben noch löschen, und niemand legt etwas von Hand hinein.
  - Inventarnummer und – falls der Hersteller keine vergibt – Seriennummer kommen vom System
    (nummern.py), beide eineindeutig. Das Bild kommt vom Produkt, nie vom Artikel.
  - Die Stammdaten stehen fest, sobald der Artikel eine abgeschlossene Prüfung hat (Entwürfe zählen nicht): Produkt,
    Seriennummer, Herstellung, Kauf, Erstgebrauch, Lebensende und Prüfintervall am Artikel (FREIGABEPFLICHTIG,
    Wunsch vom 24.10.2026, Entscheidungen E1–E4 – vorher nur Seriennummer und Herstellung). Das gilt auch für eine vom
    System vergebene STR-Nummer und für leere Felder (nachtragen nur per Antrag, E3). Der Dienst lehnt mit Klartext ab
    (STAMMDATEN_FEST, PRODUKT_FEST), die Trigger mat_item_stammdaten_fest und mat_item_produkt_fest
    (models.TRIGGER_23_ARTIKEL) fangen, was an ihm vorbeiginge. Jede Änderung geht über einen Antrag, den die
    Materialwarte des Ordners entscheiden (antrag.py). Direkt bleiben Bemerkung, Länge und das Vorziehen der nächsten
    Prüfung – durch Materialwart UND Prüfer (DIREKT, E2); ein Prüfer ändert hier nichts anderes.
  - retire_by (Lebensende) gibt es bei jedem Artikel, dessen Produkt eine Herstellerlebensdauer hat (textil und
    „sonstiges“ mit Lebensdauer, seit Schritt 41; Metall nie): die Rechnung aus Nutzung und Herstellergrenze
    (lebensdauer.py), dort ist die Herstellung Pflicht. Es lässt sich vorziehen, nicht verschieben. Ebenso die nächste Fälligkeit: Ein neuer Artikel bekommt einen
    Vorschlag aus dem Intervall (interval.py); höher als „heute + ein Intervall“ geht es ohne Prüfung
    nicht, und danach wird sie nur noch vorgezogen – später setzt sie allein eine Prüfung.
  - Seit Phase 2 sieht jedes Konto nur, was seine Freigaben zeigen (rechte.sicht): Baum, Listen und Zählungen
    filtern über die Heimat der Artikel (heimat, rechte.artikel_filter), jedes Objekt trägt „darf“. Die Zuordnung
    an eine Person und das Journal stehen nur mit Grundrecht in den Antworten.
"""
import hashlib
import json

from ... import db
from ...images import delete_photo_files
from ..models import ORDNERARTEN, SYSTEMORDNER
from . import (Abgelehnt, akteur, auswahl, datum, erster_tag, ganzzahl, heute, kennung, laenge, laenge_text,
               monat_oder_datum, text, wahr)
from . import faelligkeit, journal, katalog, lebensdauer, nummern, qr, rechte, stueckliste
from . import status as st
from .interval import faelligkeit_vorschlag, herstellerseite, spaetestens, wirksam

SYSTEMORDNER_FEST = "„Gesperrt“ und „Ausgesondert“ gehören dem System: Sie lassen sich weder umbenennen, verschieben noch löschen."
NUR_SYSTEM = ("In „Gesperrt“ und „Ausgesondert“ kommen Artikel nur durch eine Sperre oder Aussonderung – "
              "nicht von Hand.")
GESPERRT_BLEIBT = ("Gesperrte und ausgesonderte Artikel bleiben in ihrem Systemordner. Zurück bringt einen "
                   "gesperrten Artikel nur eine Freiprüfung mit dem Ergebnis „einsatzbereit“.")
NUR_GLIEDERUNG_OBEN = "Auf oberster Ebene stehen nur Gliederungen – lege den Ordner in einer Gliederung an."
UEBERSICHT_AUS = "Nicht in „Fälligkeiten je Ordner“ anzeigen"
NUR_OBEN_AUS = f"„{UEBERSICHT_AUS}“ gibt es nur an Gliederungen der obersten Ebene."
VORZIEHEN = ("Die nächste Prüfung lässt sich nur vorziehen, nicht verschieben – auf einen späteren Tag setzt "
             "sie nur eine Prüfung.")
# Grund im Journal, wenn gesperrte und ausgesonderte Artikel mit ihrem Ordner die Gliederung wechseln (1.7 Nr. 3).
GRUND_GLIEDERUNG = "Ordner in andere Gliederung verschoben"
GRUND_UMWANDLUNG = "Ordner zur Gliederung gemacht"
NACHARBEIT_OFFEN = "Im Ordner wartet Nacharbeit aus einem Bestandsimport – erst übernehmen oder verwerfen."
STAMMDATEN_FEST = ("Seit der ersten Prüfung stehen die Stammdaten fest – sie sind Teil des Prüfnachweises. Eine "
                   "Änderung beantragst du mit Begründung; entscheiden die Materialwarte des Ordners.")
# Produkt am Artikel (Entscheidung zu L2b Nr. 29, 23.10.2026): direkt änderbar bis zur ersten abgeschlossenen Prüfung,
# danach per Antrag (E4).
PRODUKT_FEST = ("Das Produkt steht seit der ersten Prüfung fest – es steht im Prüfprotokoll. Einen Wechsel beantragst du "
                "mit Begründung („Änderung beantragen“).")
# Freigabepflichtig nach der ersten Prüfung (E1) und direkt änderbar – auch durch Prüfer (E2). Zusammen ARTIKEL_FELDER.
FREIGABEPFLICHTIG = ("product_id", "serial_no", "manufactured_on", "purchased_on", "first_use_on", "retire_by",
                     "interval_months")
DIREKT = ("notes", "length_m", "next_due_on")
# „Durch Systemnummer ersetzen“ (Wunsch vom 08.11.2026) – im Dialog „Bearbeiten“ und im Änderungsantrag.
SYSTEMNUMMER_SCHON = "Der Artikel hat schon eine Seriennummer vom System."
SYSTEMNUMMER_ODER = "Entweder eine neue Seriennummer eintragen oder durch die Systemnummer ersetzen – nicht beides."
NUR_DIREKT = ("Als Prüfer änderst du hier Bemerkung, Länge und die nächste Prüfung (vorziehen) – alles andere ändert der "
              "Materialwart, nach der ersten Prüfung per Änderungsantrag.")
PRODUKT_ENTWURF = "Das Produkt lässt sich erst ändern, wenn die Prüfung festgeschrieben oder verworfen ist."
PRODUKT_DEMO = ("Zwischen einem DEMO-Produkt und einem echten Produkt wechselt ein Artikel außerhalb der DEMO-Gliederungen "
                "nicht – er würde sonst zu Demodaten oder zu echtem Bestand. Lege ihn mit dem richtigen Produkt neu an.")
# Lebensdauer nach Nutzung (Schritt 41, Entscheidungen 3 und F6 a).
HERSTELLUNG_PFLICHT = ("Bei Produkten mit Lebensdauer (Herstellerangabe) ist das Herstelldatum Pflicht – an ihm hängt die "
                       "Lebensdauer.")
NUR_MIT_LEBENSDAUER = "Ein Lebensende gibt es nur bei Produkten mit Lebensdauer (Herstellerangabe)."
DEMO_GRENZE = ("Zwischen den Demodaten (DEMO-Gliederungen) und echtem Bestand lässt sich nichts verschieben – ob ein "
               "Artikel DEMO ist, hängt an seinem Ordner, und Lebenslauf, CSV und Verzeichnis passten sonst nicht mehr "
               "zu seinen Protokollen.")


class FremdeDublette(Abgelehnt):
    """Seriennummer und Produkt gibt es schon – bei einem Artikel, den das Konto nicht sieht (Bauentwurf 3.7). Die
    Transaktion rollt zurück; der Fehlerbehandler in routes.py protokolliert das wie eine globale Suche
    (globalprotokoll). Der Text nennt weder Gliederung noch Inventarnummer."""
    TEXT = ("Diese Seriennummer gibt es bei diesem Produkt schon – in einem Bereich, den du nicht siehst. Wo der Artikel "
            "geführt wird, zeigt die Nummernsuche oben („Außerhalb deines Bereichs … suchen“).")

    def __init__(self, item_id, serie):
        super().__init__(self.TEXT, 409)
        self.item_id, self.serie = item_id, serie


# --- Ordner -------------------------------------------------------------------------------------------

def ordner(fid):
    o = db.query("SELECT * FROM mat_folder WHERE id = ?", (fid,), one=True)
    if not o:
        raise Abgelehnt("Ordner nicht gefunden.", 404)
    return o


def pfad(fid):
    """Ordner von der Gliederung bis hierher."""
    kette, gesehen = [], set()
    while fid and fid not in gesehen:
        gesehen.add(fid)
        o = db.query("SELECT id, parent_id, name, kind, system_kind FROM mat_folder WHERE id = ?", (fid,), one=True)
        if not o:
            break
        kette.insert(0, {"id": o["id"], "name": o["name"], "kind": o["kind"], "system_kind": o["system_kind"]})
        fid = o["parent_id"]
    return kette


def gliederung_von(fid):
    """Die nächste Gliederung über dem Ordner (oder er selbst)."""
    for o in reversed(pfad(fid)):
        if o["kind"] == "gliederung" and not o["system_kind"]:
            return o
    return None


def heimat(item):
    """Der Ordner, zu dem ein Artikel gehört – genau einer je Artikel (Phase 2). Gesperrte, verlorene und ausgesonderte
    liegen nur in einem Systemordner; sie gehören zu ihrem Herkunftsordner, solange es ihn gibt. Ohne Herkunft (vor
    Schritt 8 ausgesondert, Herkunftsordner gelöscht) zählt der Systemordner – also die Gliederung. Dieselbe Regel für
    Rechte, Filter, Export und Durchgänge."""
    if item["lock_state"] != "frei" and item["origin_folder_id"]:
        return item["origin_folder_id"]
    return item["folder_id"]


def heimat_sql(alias="i"):
    """heimat() als SQL-Ausdruck über mat_item mit diesem Kürzel – für Ausgaben und Sortierung. Filter nehmen die
    indexfreundliche Form aus rechte.artikel_filter."""
    if not alias.isidentifier():
        raise ValueError(alias)
    return (f"(CASE WHEN {alias}.lock_state <> 'frei' AND {alias}.origin_folder_id IS NOT NULL "
            f"THEN {alias}.origin_folder_id ELSE {alias}.folder_id END)")


def heimat_im_zweig(fid, alias="i"):
    """(Bedingung, Parameter): Die Heimat des Artikels liegt in fid oder darunter – welche Artikel zu einem Ordner
    gehören, für Durchgänge, Export und Fälligkeiten. Der Unterbaum steht in der Abfrage selbst."""
    return (f"{heimat_sql(alias)} IN (WITH RECURSIVE baum(id) AS (SELECT ? UNION SELECT f.id FROM mat_folder f "
            f"JOIN baum b ON f.parent_id = b.id) SELECT id FROM baum)", (fid,))


def demo_ordner_sql(ordner):
    """SQL-Ausdruck (0/1): Der Ordner ordner (SQL-Ausdruck einer Ordnerkennung) oder einer darüber trägt das
    DEMO-Kennzeichen. Unter einer DEMO-Gliederung ist damit alles DEMO – auch ein Ordner, den jemand dort über die
    Oberfläche (ohne Kennzeichen) angelegt hat."""
    return (f"EXISTS (WITH RECURSIVE demo_kette(id) AS (SELECT {ordner} UNION SELECT demo_f.parent_id FROM mat_folder "
            f"demo_f JOIN demo_kette ON demo_f.id = demo_kette.id WHERE demo_f.parent_id IS NOT NULL) "
            f"SELECT 1 FROM demo_kette JOIN mat_folder demo_o ON demo_o.id = demo_kette.id WHERE demo_o.demo = 1)")


def demo_sql(alias="i", produkt="p"):
    """Ist ein Artikel DEMO? Die eine Regel für Oberfläche, Protokolle, Lebenslauf, CSV und Steckbrief, als SQL-Ausdruck
    über mat_item (alias) und sein mat_product (produkt): Das Produkt trägt das DEMO-Kennzeichen – oder die Heimat des
    Artikels (heimat) liegt in einem DEMO-Ordner. So ist auch ein echtes Katalogprodukt im Beispielbestand
    (scripts/material_beispielbestand.py) überall als DEMO zu erkennen, ohne dass am Katalog etwas geändert wird.
    Über die Grenze zwischen DEMO-Ordnern und echtem Bestand verschieben artikel_verschieben und ordner_verschieben
    nicht (DEMO_GRENZE): Das Kennzeichen wechselte sonst, während die festgeschriebenen Protokolle bleiben, wie sie
    sind."""
    if not produkt.isidentifier():
        raise ValueError(produkt)
    return f"({produkt}.demo = 1 OR {demo_ordner_sql(heimat_sql(alias))})"


def ist_demo(iid):
    """demo_sql für einen einzelnen Artikel."""
    r = db.query(f"SELECT {demo_sql('i', 'p')} AS demo FROM mat_item i JOIN mat_product p ON p.id = i.product_id "
                 f"WHERE i.id = ?", (iid,), one=True)
    return bool(r and r["demo"])


def ordner_ist_demo(fid):
    """demo_ordner_sql für einen einzelnen Ordner (Sammelprotokoll eines Durchgangs)."""
    return bool(db.query(f"SELECT {demo_ordner_sql('?')} AS demo", (fid,), one=True)["demo"])


def kette(fid):
    """Kennungen von fid und allen Oberordnern – eine Heimat liegt im Zweig von R, wenn R darin ist."""
    return {o["id"] for o in pfad(fid)}


def systemordner(gliederung_id, art):
    return db.query("SELECT * FROM mat_folder WHERE parent_id = ? AND system_kind = ?", (gliederung_id, art), one=True)


def unterbaum(fid):
    return {r["id"] for r in db.query(
        "WITH RECURSIVE baum(id) AS (SELECT ? UNION SELECT f.id FROM mat_folder f JOIN baum b ON f.parent_id = b.id) "
        "SELECT id FROM baum", (fid,))}


# reminders_off (Phase 2 · L2): „Erinnerungsmails aus“ für diesen Ordner und alle darunter (services/erinnerung.py).
# overview_off (Schritt 40): „Nicht in „Fälligkeiten je Ordner“ anzeigen“ – nur an Gliederungen der obersten Ebene
# (_uebersicht_pruefen), die Übersicht lässt den ganzen Zweig weg (ueberblick.ordner_uebersicht).
# usage_start_class (Schritt 41): die Startklasse – Nutzung für Zeit ohne Angabe, geerbt wie das Prüfintervall
# (lebensdauer.startklasse); leer heißt „wie darüber“.
ORDNER_FELDER = ("name", "description", "kind", "interval_months", "reminders_off", "overview_off", "usage_start_class")


def ordner_werte(d, alt=None):
    e = {f: (alt or {}).get(f) for f in ORDNER_FELDER} if alt else {}
    e.update({f: d[f] for f in ORDNER_FELDER if f in d})
    return {"name": text(e, "name", "Name", 120, pflicht=True),
            "description": text(e, "description", "Beschreibung", 2000, einzeilig=False),
            "kind": auswahl(e.get("kind") or "sonstiges", ORDNERARTEN, "Ordnertyp"),
            "interval_months": ganzzahl(e.get("interval_months"), "Prüfintervall (Monate)", 1, 120),
            "reminders_off": int(wahr(e, "reminders_off", "Erinnerungsmails aus")),
            "overview_off": int(wahr(e, "overview_off", UEBERSICHT_AUS)),
            "usage_start_class": (auswahl(e["usage_start_class"], {k["code"]: k["label"] for k in lebensdauer.klassen()},
                                          "Startklasse") if e.get("usage_start_class") else None)}


def _uebersicht_pruefen(w, parent_id):
    """Ausblenden aus der Übersicht nur an einer Gliederung der obersten Ebene – darunter enthielten die Zahlen der
    Gliederung darüber sonst Ausgeblendetes."""
    if w["overview_off"] and (parent_id is not None or w["kind"] != "gliederung"):
        raise Abgelehnt(NUR_OBEN_AUS)


def _systemordner_anlegen(gid, demo):
    ts = db.now()
    for art, name in SYSTEMORDNER.items():
        if not systemordner(gid, art):
            sid = db.execute("INSERT INTO mat_folder (parent_id, name, kind, system_kind, position, demo, created_at, "
                             "updated_at) VALUES (?,?,'sonstiges',?,?,?,?,?)",
                             (gid, name, art, 100000 + (1 if art == "ausgesondert" else 0), int(bool(demo)), ts, ts))
            journal.eintragen("folder", sid, "angelegt", None, {"name": name, "parent_id": gid, "system_kind": art})


def ordner_anlegen(d, demo=False):
    parent_id = kennung(d.get("parent_id"), "Oberordner", leer_erlaubt=True)
    w = ordner_werte(d)
    if parent_id is None and w["kind"] != "gliederung":
        raise Abgelehnt(NUR_GLIEDERUNG_OBEN)
    if parent_id is not None and ordner(parent_id)["system_kind"]:
        raise Abgelehnt(NUR_SYSTEM, 409)
    _uebersicht_pruefen(w, parent_id)
    ts = db.now()
    with db.transaction(sofort=True):
        fid = db.execute("INSERT INTO mat_folder (parent_id, name, description, kind, interval_months, reminders_off, "
                         "overview_off, usage_start_class, demo, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         (parent_id, w["name"], w["description"], w["kind"], w["interval_months"], w["reminders_off"],
                          w["overview_off"], w["usage_start_class"], int(bool(demo)), ts, ts))
        journal.eintragen("folder", fid, "angelegt", None, dict(w, parent_id=parent_id))
        if w["kind"] == "gliederung":
            _systemordner_anlegen(fid, demo)
    return fid


def ordner_aendern(fid, d):
    """Name, Beschreibung, Ordnertyp, Prüfintervall, „Erinnerungsmails aus“ und (nur an einer Gliederung der obersten
    Ebene) „Nicht in „Fälligkeiten je Ordner“ anzeigen“. Wird ein Ordner zur Gliederung, bekommt er „Gesperrt“ und
    „Ausgesondert“, und gesperrte, verlorene und ausgesonderte Artikel mit Heimat darin ziehen aus den Systemordnern der
    bisherigen Gliederung in seine (wie beim Verschieben, 1.3). Wer das darf, prüft die Route (1.7 Nr. 2)."""
    # Lesen, Prüfen und Schreiben unter einer Schreibsperre (wie ordner_verschieben): Verschöbe jemand die Gliederung
    # zwischen Prüfung und UPDATE unter eine andere, stünde dort sonst overview_off = 1 – und jedes weitere Bearbeiten
    # scheiterte an _uebersicht_pruefen, weil ordner_werte den alten Wert übernimmt.
    with db.transaction(sofort=True):
        alt = ordner(fid)
        if alt["system_kind"]:
            raise Abgelehnt(SYSTEMORDNER_FEST, 409)
        w = ordner_werte(d, alt)
        if alt["kind"] == "gliederung" and w["kind"] != "gliederung":
            raise Abgelehnt("Eine Gliederung bleibt eine Gliederung – an ihr hängen „Gesperrt“ und „Ausgesondert“. "
                            "Lege einen neuen Ordner an und verschiebe den Inhalt.", 409)
        _uebersicht_pruefen(w, alt["parent_id"])
        db.execute("UPDATE mat_folder SET name = ?, description = ?, kind = ?, interval_months = ?, reminders_off = ?, "
                   "overview_off = ?, usage_start_class = ?, updated_at = ? WHERE id = ?",
                   (w["name"], w["description"], w["kind"], w["interval_months"], w["reminders_off"], w["overview_off"],
                    w["usage_start_class"], db.now(), fid))
        umgewandelt = w["kind"] == "gliederung" and alt["kind"] != "gliederung"
        if umgewandelt:
            _systemordner_anlegen(fid, alt["demo"])
        journal.aenderung("folder", fid, alt, w)
        if umgewandelt:
            _systemordner_nachziehen(fid, GRUND_UMWANDLUNG)
        if w["interval_months"] != alt["interval_months"]:
            faelligkeit.kappen(*faelligkeit.im_unterbaum(fid))
        # Eine andere Startklasse rechnet die Lebensdauer im Zweig neu (Heimat im Zweig – auch gesperrte).
        if w["usage_start_class"] != alt["usage_start_class"]:
            lebensdauer.nachziehen(*heimat_im_zweig(fid), grund=lebensdauer.GRUND_STARTKLASSE)
    if umgewandelt:
        rechte.sicht_verwerfen()                    # neue Systemordner, neue Gliederungsgrenze


def ordner_verschieben(fid, ziel_id):
    # Prüfen und Schreiben unter einer Schreibsperre: Zwei gleichzeitige Verschiebungen A→B und B→A
    # bestünden einzeln jede Prüfung und ergäben zusammen einen Zyklus, der aus dem Baum fällt.
    with db.transaction(sofort=True):
        alt = ordner(fid)
        if alt["system_kind"]:
            raise Abgelehnt(SYSTEMORDNER_FEST, 409)
        if ziel_id is None:
            if alt["kind"] != "gliederung":
                raise Abgelehnt(NUR_GLIEDERUNG_OBEN)
        else:
            if ordner(ziel_id)["system_kind"]:
                raise Abgelehnt(NUR_SYSTEM, 409)
            if ziel_id in unterbaum(fid):
                raise Abgelehnt("Ein Ordner kann nicht in sich selbst liegen.")
        if ziel_id == alt["parent_id"]:
            return
        # Die Grenze der Demodaten (demo_sql): Was in einem DEMO-Ordner liegt, bleibt dort, echter Bestand kommt nicht
        # hinein. Auf oberster Ebene zählt das eigene Kennzeichen.
        if ordner_ist_demo(fid) != (ordner_ist_demo(ziel_id) if ziel_id is not None else bool(alt["demo"])):
            raise Abgelehnt(DEMO_GRENZE, 409)
        db.execute("UPDATE mat_folder SET parent_id = ?, updated_at = ? WHERE id = ?", (ziel_id, db.now(), fid))
        journal.eintragen("folder", fid, "verschoben",
                          {"parent_id": alt["parent_id"], "pfad": _pfad_text(alt["parent_id"])},
                          {"parent_id": ziel_id, "pfad": _pfad_text(ziel_id)})
        # Unter einer anderen Gliederung gilt „Nicht in „Fälligkeiten je Ordner“ anzeigen“ nicht mehr (_uebersicht_pruefen) –
        # zurück auf 0, sonst bliebe ein Wert stehen, den niemand mehr sieht und der beim Zurückschieben wieder wirkte.
        if alt["overview_off"] and ziel_id is not None:
            db.execute("UPDATE mat_folder SET overview_off = 0 WHERE id = ?", (fid,))
            journal.aenderung("folder", fid, {"overview_off": 1}, {"overview_off": 0})
        _systemordner_nachziehen(fid)
        from . import durchgang
        bedingung, args = heimat_im_zweig(fid)
        durchgang.nach_verschieben([r["id"] for r in db.query(f"SELECT i.id FROM mat_item i WHERE {bedingung}", args)],
                                   heute())
        faelligkeit.kappen(*heimat_im_zweig(fid))
        # Unter einem anderen Oberordner kann eine andere Startklasse gelten (lebensdauer.startklasse).
        lebensdauer.nachziehen(*heimat_im_zweig(fid), grund=lebensdauer.GRUND_VERSCHOBEN)
    # Freigaben am Ordner wandern mit, geerbte von oben gelten am neuen Ort nicht mehr – die Sicht neu rechnen.
    rechte.sicht_verwerfen()


def _systemordner_nachziehen(fid, grund=GRUND_GLIEDERUNG):
    """Gesperrte, verlorene und ausgesonderte Artikel mit Heimat im eben verschobenen (oder zur Gliederung gemachten)
    Zweig, die im Systemordner einer anderen Gliederung liegen als ihre Heimat, wandern in den gleichartigen
    Systemordner der neuen Gliederung (1.7 Nr. 3) – so liegt die Heimat immer in derselben Gliederung wie der
    Systemordner. Eine verschachtelte Gliederung, die selbst verschoben wird, behält ihre eigenen Systemordner. In der
    Transaktion des Aufrufers."""
    bedingung, args = heimat_im_zweig(fid)
    for z in db.query(f"SELECT i.* FROM mat_item i WHERE i.lock_state <> 'frei' AND {bedingung} ORDER BY i.id", args):
        gl = gliederung_von(heimat(z))
        jetzt = gliederung_von(z["folder_id"])
        if not gl or (jetzt and jetzt["id"] == gl["id"]):
            continue
        art = "ausgesondert" if z["lock_state"] == "ausgesondert" else "gesperrt"
        ziel = systemordner(gl["id"], art)
        if not ziel:
            raise Abgelehnt(f"Der Systemordner „{SYSTEMORDNER[art]}“ der Gliederung „{gl['name']}“ fehlt – bitte den "
                            "Ordnerbaum prüfen.", 409)
        db.execute("UPDATE mat_item SET folder_id = ?, updated_at = ? WHERE id = ?", (ziel["id"], db.now(), z["id"]))
        journal.eintragen("item", z["id"], "verschoben",
                          {"folder_id": z["folder_id"], "ordner": _pfad_text(z["folder_id"])},
                          {"folder_id": ziel["id"], "ordner": _pfad_text(ziel["id"]), "grund": grund})


def _pfad_text(fid):
    return " / ".join(o["name"] for o in pfad(fid)) if fid else "(oberste Ebene)"


def ordner_loeschen(fid):
    alt = ordner(fid)
    if alt["system_kind"]:
        raise Abgelehnt(SYSTEMORDNER_FEST, 409)
    kinder = db.query("SELECT * FROM mat_folder WHERE parent_id = ?", (fid,))
    if any(not k["system_kind"] for k in kinder):
        raise Abgelehnt("Der Ordner hat Unterordner – erst diese verschieben oder löschen.", 409)
    betroffen = [fid] + [k["id"] for k in kinder]
    marken = ",".join("?" * len(betroffen))
    if db.query(f"SELECT 1 FROM mat_item WHERE folder_id IN ({marken}) LIMIT 1", betroffen, one=True):
        raise Abgelehnt("Im Ordner liegen noch Artikel (auch gesperrte oder ausgesonderte zählen).", 409)
    if db.query(f"SELECT 1 FROM mat_round WHERE folder_id IN ({marken}) LIMIT 1", betroffen, one=True):
        raise Abgelehnt("Für diesen Ordner gibt es Prüfdurchgänge – er bleibt.", 409)
    if db.query(f"SELECT 1 FROM mat_round_setprotokoll WHERE folder_id IN ({marken}) LIMIT 1", betroffen, one=True):
        raise Abgelehnt("Für diesen Ordner gibt es Set-Protokolle aus Prüfdurchgängen – er bleibt.", 409)
    # Offene Nacharbeit eines Bestandsimports in diesen Ordner verschwände sonst samt Produktwahl und Meldungsbezug ohne
    # Journal (mat_import hängt mit ON DELETE CASCADE am Ordner); Erledigtes geht mit, der Nachweis steht im Journal.
    if db.query("SELECT 1 FROM mat_import_row r JOIN mat_import i ON i.id = r.import_id WHERE i.folder_id = ? "
                "AND r.status = 'offen' LIMIT 1", (fid,), one=True):
        raise Abgelehnt(NACHARBEIT_OFFEN, 409)
    # Gesperrte kehren zurück; Ausgesonderte nicht – sie verlieren ihre Herkunft (Fremdschlüssel) und gehören danach
    # zur Gliederung.
    if db.query(f"SELECT 1 FROM mat_item WHERE origin_folder_id IN ({marken}) AND lock_state IN ('gesperrt', 'verloren') "
                f"LIMIT 1", betroffen, one=True):
        raise Abgelehnt("Gesperrte Artikel kehren nach ihrer Freiprüfung hierher zurück – der Ordner bleibt.", 409)
    with db.transaction():
        # Die Freigaben gehen mit dem Ordner (Fremdschlüssel) – vorher je Zeile ein Eintrag, wer welches Recht hatte
        # (Kontoverweis statt Name, 2.5).
        for f in db.query(f"SELECT * FROM mat_folder_grant WHERE folder_id IN ({marken}) ORDER BY id", betroffen):
            journal.eintragen("folder", f["folder_id"], "freigabe_entfernt", freigabe_journal(f),
                              {"grund": "Ordner gelöscht"})
        for k in kinder:
            db.execute("DELETE FROM mat_folder WHERE id = ?", (k["id"],))
            journal.eintragen("folder", k["id"], "geloescht", k, None)
        db.execute("DELETE FROM mat_folder WHERE id = ?", (fid,))
        journal.eintragen("folder", fid, "geloescht", alt, None)
    rechte.sicht_verwerfen()
    if alt["photo"]:
        delete_photo_files(katalog.medien_dir(), alt["photo"])


def freigabe_journal(f):
    """Eine Freigabe, wie sie ins Journal kommt (2.5): Kennung, Kontoverweis, Recht, Ende – keine Notiz, kein Name."""
    return {"freigabe": f["id"], "konto": journal.konto_ref(f["user_id"]), "recht": f["permission"],
            "bis": f["valid_until"]}


def ordner_foto_setzen(fid, file_storage):
    alt = ordner(fid)
    if alt["system_kind"]:
        raise Abgelehnt(SYSTEMORDNER_FEST, 409)
    neu = katalog.foto_ablegen(file_storage)
    with db.transaction():
        if not db.execute_zeilen("UPDATE mat_folder SET photo = ?, updated_at = ? WHERE id = ? AND photo = ?",
                                 (neu, db.now(), fid, alt["photo"])):
            delete_photo_files(katalog.medien_dir(), neu)
            raise Abgelehnt("Das Foto wurde zwischenzeitlich anderswo geändert. Bitte neu laden.", 409)
        journal.eintragen("folder", fid, "foto", {"photo": alt["photo"]}, {"photo": neu})
    if alt["photo"]:
        delete_photo_files(katalog.medien_dir(), alt["photo"])


def ordner_foto_entfernen(fid):
    alt = ordner(fid)
    if not alt["photo"]:
        return
    with db.transaction():
        if not db.execute_zeilen("UPDATE mat_folder SET photo = '', updated_at = ? WHERE id = ? AND photo = ?",
                                 (db.now(), fid, alt["photo"])):
            return
        journal.eintragen("folder", fid, "foto", {"photo": alt["photo"]}, {"photo": ""})
    delete_photo_files(katalog.medien_dir(), alt["photo"])


def _zaehlungen():
    """Status je Ordner (nur direkt darin liegende Artikel, die das Konto sieht) – eine Abfrage für den ganzen Baum."""
    out = {}
    for r in db.query(f"SELECT folder_id, {st.status_sql('i')} AS s, COUNT(*) AS n FROM mat_item i "
                      f"WHERE {rechte.artikel_filter('i')} GROUP BY folder_id, s", st.parameter()):
        out.setdefault(r["folder_id"], st.leere_zaehlung())[r["s"]] = r["n"]
    return out


def ordner_json(o, direkt=None, gesamt=None):
    """Ein Ordner mit „darf“ – was das Konto genau hier darf. Ein teilweise sichtbarer Systemordner (die eigenen
    gesperrten oder ausgesonderten Artikel in einer fremden Gliederung) trägt „teilweise“."""
    out = {f: o[f] for f in ("id", "parent_id", "name", "description", "kind", "system_kind", "interval_months",
                             "position", "created_at", "updated_at")}
    out["demo"] = bool(o["demo"])
    out["reminders_off"] = bool(o.get("reminders_off"))         # der eigene Wert; geerbt: ordner_inhalt → erinnerungen
    out["overview_off"] = bool(o.get("overview_off"))
    out["usage_start_class"] = o.get("usage_start_class")       # der eigene Wert; geerbt: ordner_inhalt → startklasse
    out["foto"] = katalog.bild_url(o["photo"])
    out["vorschau"] = katalog.bild_url(o["photo"], "thumb")
    out["original"] = katalog.bild_url(o["photo"], "orig")      # „Original“ in der Großansicht (wie beim Produktbild)
    out["darf"] = rechte.rechte_ordner(o["id"])
    if o["id"] in rechte.sicht().teil_system:
        out["teilweise"] = True
    if direkt is not None:
        out["direkt"] = direkt
    if gesamt is not None:
        out["zaehlung"] = gesamt
        out["bestand"] = sum(gesamt[s] for s in st.BESTAND)
    return out


def pfad_knoten_json(o):
    """Oberordner eines sichtbaren Ordners ohne eigenes Recht: nur Name und Lage im Baum – keine Zahlen, kein Foto,
    keine Beschreibung, kein Intervall; nicht zu öffnen (GET /ordner/<id> antwortet 404)."""
    return {"id": o["id"], "parent_id": o["parent_id"], "name": o["name"], "kind": o["kind"],
            "system_kind": o["system_kind"], "nur_pfad": True}


def baum():
    """Der Ordnerbaum, wie ihn das angemeldete Konto sieht (Bauentwurf 1.3), flach mit Zählungen – direkt darin und im
    ganzen Unterbaum, beide nur über die Artikel, die das Konto sieht. Es fehlt, was es nicht sehen darf; über
    sichtbaren Ordnern stehen Pfad-Knoten (pfad_knoten_json), teilweise sichtbare Systemordner zählen nur die eigenen
    Artikel. Den Baum zeichnet die Oberfläche aus parent_id."""
    s = rechte.sicht()
    ordner_alle = db.query("SELECT * FROM mat_folder ORDER BY position, name COLLATE NOCASE")
    if not s.alles:
        ordner_alle = [o for o in ordner_alle if s.sichtbar(o["id"]) or o["id"] in s.pfad_knoten]
    pfad_ids = set() if s.alles else {o["id"] for o in ordner_alle if o["id"] in s.pfad_knoten}
    direkt = _zaehlungen()
    gesamt = {o["id"]: dict(direkt.get(o["id"], st.leere_zaehlung())) for o in ordner_alle if o["id"] not in pfad_ids}
    eltern = {o["id"]: o["parent_id"] for o in ordner_alle}
    for fid, z in direkt.items():
        if fid not in gesamt:
            continue
        # Hochrechnen nur in sichtbare Oberordner – ein Pfad-Knoten hat keine Zahlen, darüber liegen nur Pfad-Knoten.
        p, gesehen = eltern.get(fid), set()
        while p and p not in gesehen and p in gesamt:
            gesehen.add(p)
            for k, n in z.items():
                gesamt[p][k] += n
            p = eltern.get(p)
    return [pfad_knoten_json(o) if o["id"] in pfad_ids
            else ordner_json(o, direkt.get(o["id"], st.leere_zaehlung()), gesamt[o["id"]])
            for o in ordner_alle]


# --- Artikel ---------------------------------------------------------------------------------------

ARTIKEL_FELDER = ("product_id", "serial_no", "manufactured_on", "purchased_on", "first_use_on", "next_due_on",
                  "retire_by", "interval_months", "notes", "length_m")


def artikel(iid):
    i = db.query("SELECT * FROM mat_item WHERE id = ?", (iid,), one=True)
    if not i:
        raise Abgelehnt("Artikel nicht gefunden.", 404)
    return i


def ablageordner_pruefen(fid):
    """Wohin ein Artikel von Hand darf: in jeden Ordner einer Gliederung außer den Systemordnern."""
    o = ordner(fid)
    if o["system_kind"]:
        raise Abgelehnt(NUR_SYSTEM, 409)
    if not gliederung_von(fid):
        raise Abgelehnt("Artikel liegen immer unterhalb einer Gliederung.")
    return o


def _vor(a, b):
    """Liegt a vor b? Beide 'YYYY-MM' oder 'YYYY-MM-DD'; ist eins nur ein Monat, zählt der Monat – ein Erstgebrauch
    „05/2025“ liegt nicht vor einer Herstellung am 20.05.2025, und der laufende Monat liegt nicht in der Zukunft."""
    if len(a) == 7 or len(b) == 7:
        return a[:7] < b[:7]
    return a < b


def stammdaten_fest(iid):
    """Hat der Artikel eine abgeschlossene Prüfung (auch Aussonderung, auch Berichtigung; kein Entwurf)? Dann stehen
    seine Stammdaten fest (FREIGABEPFLICHTIG) – sie stehen im Protokoll."""
    return bool(db.query("SELECT 1 FROM mat_inspection WHERE item_id = ? AND completed_at IS NOT NULL LIMIT 1",
                         (iid,), one=True))


def abweichungen(alt, w, d, felder=FREIGABEPFLICHTIG):
    """Die Felder unter felder, in denen die gelesenen Werte w (artikel_werte) vom Artikel alt abweichen: Seriennummer ohne
    Groß und klein und leer heißt „bleibt“, leer gleich NULL, das Lebensende nur, wenn ein Wert geschickt wurde (leer
    heißt „bleibt“ – wie im Dialog)."""
    out = []
    for f in felder:
        if f == "serial_no":
            if w[f] and w[f].casefold() != (alt[f] or "").casefold():
                out.append(f)
        elif f == "retire_by":
            if d.get("retire_by") not in (None, "") and w[f] != alt[f]:
                out.append(f)
        elif (w[f] if w[f] != "" else None) != (alt[f] if alt[f] != "" else None):
            out.append(f)
    return out


def artikel_werte(d, alt=None):
    e = {f: alt.get(f) for f in ARTIKEL_FELDER} if alt else {}
    e.update({f: d[f] for f in ARTIKEL_FELDER if f in d})
    w = {"product_id": kennung(e.get("product_id"), "Produkt"),
         "serial_no": text(e, "serial_no", "Seriennummer", 80),
         "manufactured_on": monat_oder_datum(e.get("manufactured_on"), "Herstelldatum"),
         # Kauf und Erstgebrauch wie die Herstellung: Monat genügt (so steht es auf Rechnung und Prüfkarte).
         "purchased_on": monat_oder_datum(e.get("purchased_on"), "Kaufdatum"),
         "first_use_on": monat_oder_datum(e.get("first_use_on"), "Erstgebrauch"),
         "next_due_on": datum(e.get("next_due_on"), "Nächste Prüfung"),
         "retire_by": datum(e.get("retire_by"), "Lebensende"),
         "interval_months": ganzzahl(e.get("interval_months"), "Prüfintervall (Monate)", 1, 120),
         "notes": text(e, "notes", "Bemerkung", 4000, einzeilig=False),
         # Die Länge in Metern (Schritt 20): „57,5“ oder „57.5“, eine Nachkommastelle.
         "length_m": laenge(e.get("length_m"))}
    p = katalog.produkt(w["product_id"])
    # Eine Länge gibt es nur, wenn die Kategorie des Produkts (oder eine Oberkategorie) sie vorsieht. Ein Artikel, der
    # eine hat, seit das Häkchen weg ist, behält sie – nur ein anderer Wert wäre eine Änderung (409 mit Klartext).
    # Wechselt ein Artikel auf ein Produkt ohne vorgesehene Länge, fällt sie weg (das Journal nennt den alten Wert).
    if w["length_m"] is not None and not katalog.laenge_wirksam(p["category_id"]):
        if alt and w["product_id"] != alt.get("product_id"):
            w["length_m"] = None
        elif not alt or w["length_m"] != alt.get("length_m"):
            raise Abgelehnt(katalog.KEINE_LAENGE, 409)
    h = heute()
    hergestellt = erster_tag(w["manufactured_on"])
    if hergestellt and hergestellt > h:
        raise Abgelehnt("Das Herstelldatum liegt in der Zukunft.")
    for feld, name in (("purchased_on", "Kaufdatum"), ("first_use_on", "Erstgebrauch")):
        if w[feld] and w["manufactured_on"] and _vor(w[feld], w["manufactured_on"]):
            raise Abgelehnt(f"{name} liegt vor dem Herstelldatum.")
        # Ein Datum in der Zukunft verschöbe die errechnete erste Fälligkeit über „heute + Intervall“
        # hinaus – ein Artikel stünde ohne Prüfung jahrelang als einsatzbereit da.
        if w[feld] and _vor(h.isoformat(), w[feld]):
            raise Abgelehnt(f"{name} liegt in der Zukunft.")
    # Herstellung Pflicht, wo eine Lebensdauer gerechnet wird (textil; „sonstiges“ mit Lebensdauer seit Schritt 41, F6 a) –
    # beim Anlegen, beim Produktwechsel und wenn das Feld selbst geändert wird: Ein „sonstiges“-Artikel aus der Zeit davor
    # ohne Herstelldatum bleibt bearbeitbar (Bemerkung, Länge, Fälligkeit) und zeigt „Herstelldatum fehlt“.
    if lebensdauer.hat_lebensdauer(p) and not w["manufactured_on"] and (
            not alt or p["material_kind"] == "textil" or w["product_id"] != alt.get("product_id")
            or alt.get("manufactured_on")):
        raise Abgelehnt(HERSTELLUNG_PFLICHT)
    if w["serial_no"] and nummern.sieht_generiert_aus(w["serial_no"]) and (
            not alt or w["serial_no"].casefold() != alt["serial_no"].casefold()):
        raise Abgelehnt("Seriennummern der Form „STR-…“ vergibt nur das System – bitte die Herstellernummer "
                        "eintragen oder das Feld leer lassen.")
    # Die Obergrenze gilt, wenn das Intervall (oder das Produkt) sich ändert. Senkt der Katalog die Herstellervorgabe unter
    # ein gespeichertes Intervall, rechnet wirksam ohnehin mit dem kürzeren – die übrigen Felder bleiben bearbeitbar, ein
    # Antrag ohne Intervall bleibt stellbar und bestätigbar (Prüfung der Anträge, Ablauf 2 = Sicherheit 1, 25.10.2026).
    hm = herstellerseite(p)[0]
    geaendert = not alt or w["interval_months"] != alt.get("interval_months") or w["product_id"] != alt.get("product_id")
    if w["interval_months"] and hm and w["interval_months"] > hm and geaendert:
        raise Abgelehnt(f"Das Intervall am Artikel darf die Herstellervorgabe ({hm} Monate) nicht überschreiten.")
    return w, p


def _lebensende_wirksam(rechnung, manuell):
    """Wirksames Lebensende: die Rechnung, außer ein vorgezogenes Datum liegt früher."""
    return lebensdauer.wirksam(rechnung, manuell)


def systemnummer_wahl(item, eingabe):
    """„Durch Systemnummer ersetzen“ (Wunsch vom 08.11.2026): die STR-Nummer, die das System dem Artikel gibt
    (nummern.systemnummer, wie beim Anlegen ohne Herstellernummer) – nicht, wenn er schon eine vom System hat oder
    zugleich eine andere Nummer eingetragen ist (eingabe: die Seriennummer der Anfrage, leer heißt „bleibt“). Ob sie
    direkt geht oder nur per Antrag, entscheiden die Regeln jeder Seriennummernänderung."""
    if item["serial_generated"]:
        raise Abgelehnt(SYSTEMNUMMER_SCHON, 409)
    if eingabe and eingabe.casefold() != (item["serial_no"] or "").casefold():
        raise Abgelehnt(SYSTEMNUMMER_ODER)
    return nummern.systemnummer(item)


def serie_konflikt(produkt_id, serie, ausser=None):
    """Gibt es diese Seriennummer bei diesem Produkt schon? {"item": Zeile, "sichtbar": bool} oder None – die Abfrage aus
    _serie_frei, ohne zu werfen und ohne Protokoll (für den Bestandsimport, der Sichtbares und Fremdes selbst
    unterscheidet)."""
    andere = db.query("SELECT * FROM mat_item WHERE product_id = ? AND serial_no = ? COLLATE NOCASE AND id IS NOT ? "
                      "ORDER BY id LIMIT 1", (produkt_id, serie, ausser), one=True)
    if not andere:
        return None
    return {"item": andere, "sichtbar": rechte.darf_artikel("lesen", andere)}


def _serie_frei(produkt_id, serie, ausser=None):
    """Seriennummer bei diesem Produkt noch frei? Ein sichtbarer Artikel mit derselben Nummer: 409 mit seiner
    Inventarnummer; ein fremder: FremdeDublette (3.7) – ohne Inventarnummer, protokolliert."""
    k = serie_konflikt(produkt_id, serie, ausser)
    if not k:
        return
    if k["sichtbar"]:
        raise Abgelehnt(f"Diese Seriennummer gibt es bei diesem Produkt schon (Inventarnummer {k['item']['inventory_no']}).",
                        409)
    raise FremdeDublette(k["item"]["id"], serie)


def vorschlag(d):
    """Was das System einem neuen Artikel vorschlägt – für das Formular, bevor gespeichert wird."""
    p = katalog.produkt(kennung(d.get("product_id"), "Produkt"))
    fid = kennung(d.get("folder_id"), "Ordner", leer_erlaubt=True)
    monate = ganzzahl(d.get("interval_months"), "Prüfintervall (Monate)", 1, 120)
    iv = wirksam(p, fid, monate)
    erst = monat_oder_datum(d.get("first_use_on"), "Erstgebrauch")
    kauf = monat_oder_datum(d.get("purchased_on"), "Kaufdatum")
    herst = monat_oder_datum(d.get("manufactured_on"), "Herstelldatum")
    h = heute().isoformat()
    for wert, name in ((erst, "Erstgebrauch"), (kauf, "Kaufdatum")):
        if wert and _vor(h, wert):
            raise Abgelehnt(f"{name} liegt in der Zukunft.")
    grenze = spaetestens(iv["monate"])
    vorschlag_due = faelligkeit_vorschlag(iv["monate"], erst, kauf)
    return {"intervall": iv,
            "next_due_on": min(vorschlag_due, grenze) if vorschlag_due and grenze else vorschlag_due,
            "spaetestens": grenze,
            "retire_by": (lebensdauer.rechnung_fuer(None, p, {"manufactured_on": herst, "first_use_on": erst}, fid)
                          if lebensdauer.hat_lebensdauer(p) else None),
            "material_kind": p["material_kind"], "lifetime_years": p["lifetime_years"],
            "lifetime_source": p["lifetime_source"],
            # Bestandteil-Liste (Schritt 25): je Position und Stück ein freiwilliges Feld „Seriennummer“ im Dialog.
            "bestandteile": stueckliste.kurzliste(p["id"])}


def artikel_plan(d):
    """Alles aus artikel_anlegen bis vor die Schreibsperre: artikel_werte, Ablageordner, wirksames Intervall, Lebensende
    (nur vorziehen), Fälligkeit (Vorschlag bzw. höchstens heute + Intervall). Liest nur – der Bestandsimport prüft damit
    jede Zeile nach denselben Regeln wie das Anlegen von Hand. Liefert {"w": w, "p": p, "fid": fid, "manuell": manuell};
    wirft Abgelehnt wie bisher."""
    w, p = artikel_werte(d)
    fid = kennung(d.get("folder_id"), "Ordner")
    ablageordner_pruefen(fid)
    iv = wirksam(p, fid, w["interval_months"])
    if not iv["monate"]:
        raise Abgelehnt(katalog.KEIN_INTERVALL)
    manuell = None
    if lebensdauer.hat_lebensdauer(p):
        # Die Rechnung für einen Artikel ohne Prüfung: Herstellung bis Erstgebrauch „ohne Benutzung“, danach die
        # Startklasse des Zielordners (sonst „nicht bekannt“), begrenzt durch die Herstellergrenze (F4 a).
        rechnung = lebensdauer.rechnung_fuer(None, p, w, fid)
        if w["retire_by"] and w["retire_by"] > rechnung:
            raise Abgelehnt(f"Das Lebensende lässt sich nur vorziehen (spätestens {rechnung}).")
        manuell = w["retire_by"] if w["retire_by"] and w["retire_by"] < rechnung else None
        w["retire_by"] = _lebensende_wirksam(rechnung, manuell)
    elif w["retire_by"]:
        raise Abgelehnt(NUR_MIT_LEBENSDAUER)
    grenze = spaetestens(iv["monate"])
    if not w["next_due_on"]:
        w["next_due_on"] = min(faelligkeit_vorschlag(iv["monate"], w["first_use_on"], w["purchased_on"]), grenze)
    elif w["next_due_on"] > grenze:
        raise Abgelehnt(f"Ohne Prüfung liegt die nächste Fälligkeit höchstens ein Intervall in der Zukunft "
                        f"(spätestens {grenze}).")
    return {"w": w, "p": p, "fid": fid, "manuell": manuell}


def artikel_schreiben(plan, journal_zusatz=None, teilnr=None):
    """Unter BEGIN IMMEDIATE (in einer äußeren Transaktion läuft sie flach mit): Inventarnummer, ggf. STR-Nummer,
    _serie_frei, INSERT, Journal „angelegt“ – journal_zusatz wird ins Nachher gemischt (Bestandsimport: Import und
    Zeile). teilnr: Seriennummern der Bestandteile (teilnummern.lesen, Schritt 25) – stehen im selben Journaleintrag.
    Liefert die Kennung des Artikels."""
    w, p, fid, manuell = plan["w"], plan["p"], plan["fid"], plan["manuell"]
    uid, _ = akteur()
    ts = db.now()
    with db.transaction(sofort=True):
        inventar = nummern.naechste_inventarnummer()
        serie, generiert = (w["serial_no"], 0) if w["serial_no"] else (nummern.seriennummer_fuer(inventar), 1)
        _serie_frei(p["id"], serie)
        iid = db.execute(
            "INSERT INTO mat_item (product_id, folder_id, serial_no, serial_generated, inventory_no, manufactured_on, "
            "purchased_on, first_use_on, retire_by, retire_by_manual, lock_state, next_due_on, interval_months, qr_token, "
            "notes, length_m, created_by, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,'frei',?,?,?,?,?,?,?,?)",
            (p["id"], fid, serie, generiert, inventar, w["manufactured_on"], w["purchased_on"], w["first_use_on"],
             w["retire_by"], manuell, w["next_due_on"], w["interval_months"], qr.neues_token(), w["notes"], w["length_m"],
             uid, ts, ts))
        zusatz = dict(journal_zusatz or {})
        if teilnr:
            from . import teilnummern
            _, eingetragen = teilnummern.schreiben({"id": iid, "product_id": p["id"]},
                                                   teilnummern.aenderungen(iid, teilnr), journal_an=False)
            if eingetragen:
                zusatz["bestandteil_nummern"] = eingetragen
        journal.eintragen("item", iid, "angelegt", None,
                          dict(w, folder_id=fid, serial_no=serie, serial_generated=generiert, inventory_no=inventar,
                               retire_by_manual=manuell, ordner=_pfad_text(fid), **zusatz))
        lebensdauer.nachziehen("i.id = ?", (iid,), grund=lebensdauer.GRUND_STAMMDATEN)   # die Zwischenstände
    return iid


def artikel_anlegen(d):
    """POST /artikel: ein Artikel mit den Seriennummern seiner Bestandteile („bestandteil_nummern“, Schritt 25). „teile“
    (Set-Funktion bis Schritt 26) wird übergangen. Liefert die Kennung."""
    from . import teilnummern
    plan = artikel_plan(d)
    return artikel_schreiben(plan, teilnr=teilnummern.lesen(d.get("bestandteil_nummern"), plan["p"]["id"]))


def stand_von(i):
    """Fingerabdruck einer Artikelzeile: ändert sich mit jedem Feld – genauer als updated_at, das nur
    sekundengenau ist."""
    return hashlib.sha256(json.dumps(dict(i), sort_keys=True, default=str).encode()).hexdigest()[:20]


def artikel_aendern(iid, d):
    alt = artikel(iid)
    # Der Dialog schickt den Stand mit, den er geladen hat. Hat sich der Artikel seitdem geändert (eine
    # Prüfung, eine Sperre), überschriebe er sonst still deren Ergebnis – etwa die neue Fälligkeit.
    if d.get("stand") and d.get("stand") != stand_von(alt):
        raise Abgelehnt("Der Artikel wurde inzwischen geändert (etwa durch eine Prüfung). Bitte neu laden.", 409)
    if alt["lock_state"] == "ausgesondert":
        raise Abgelehnt("Ein ausgesonderter Artikel bleibt, wie er ist.", 409)
    if "folder_id" in d and d.get("folder_id") != alt["folder_id"]:
        raise Abgelehnt("Den Ordner wechselt „Verschieben“.")
    for fest in ("inventory_no", "qr_token", "lock_state"):
        if fest in d and d.get(fest) != alt[fest]:
            raise Abgelehnt("Inventarnummer, QR-Kennung und Sperrzustand lassen sich nicht bearbeiten.")
    w, p = artikel_werte(d, alt)
    # Durch die Systemnummer ersetzen: danach eine Seriennummernänderung wie jede andere – nur der Materialwart, nur bis zur
    # ersten Prüfung (abweichungen unten), danach per Antrag.
    system = wahr(d, "systemnummer", "Durch Systemnummer ersetzen")
    if system:
        w["serial_no"] = systemnummer_wahl(alt, w["serial_no"])
    # Seriennummern der Bestandteile (Schritt 25): wie die freigabepflichtigen Stammdaten – direkt nur der Materialwart und
    # nur bis zur ersten Prüfung; danach in der Prüfung oder per Antrag. Gelesen gegen die Liste des (neuen) Produkts.
    from . import teilnummern
    teilnr = teilnummern.lesen(d.get("bestandteil_nummern"), w["product_id"]) if "bestandteil_nummern" in d else {}
    if w["product_id"] == alt["product_id"] and not teilnummern.aenderungen(iid, teilnr):
        teilnr = {}
    if teilnr and not rechte.darf_artikel("verwalten", alt):
        raise Abgelehnt(NUR_DIREKT, 403)
    if teilnr and stammdaten_fest(iid):
        raise Abgelehnt(teilnummern.FEST, 409)
    # Prüfer (E2): Bemerkung, Länge und nächste Prüfung – sonst nichts. Materialwart nach der ersten Prüfung: alles außer
    # den freigabepflichtigen Feldern (die gehen per Antrag); vorab gefragt, damit die Meldung nicht von einer Regel weiter
    # unten (Lebensende nur vorziehen …) kommt – unter der Sperre noch einmal.
    if not rechte.darf_artikel("verwalten", alt) and abweichungen(alt, w, d):
        raise Abgelehnt(NUR_DIREKT, 403)
    fest = stammdaten_fest(iid)
    if fest and abweichungen(alt, w, d):
        raise Abgelehnt(PRODUKT_FEST if w["product_id"] != alt["product_id"] else STAMMDATEN_FEST, 409)
    wechsel = w["product_id"] != alt["product_id"]
    if wechsel:
        produktwechsel_pruefen(alt, p)
    # Seriennummer: leer heißt „bleibt“. Eine echte Herstellernummer ersetzt die vergebene, die Systemnummer eine echte.
    if system:
        generiert = 1
    elif not w["serial_no"]:
        w["serial_no"], generiert = alt["serial_no"], alt["serial_generated"]
    else:
        generiert = alt["serial_generated"] if w["serial_no"].casefold() == alt["serial_no"].casefold() else 0
    # Lebensende: nur mit Lebensdauer am Produkt (lebensdauer.hat_lebensdauer). Es ist die Rechnung aus Nutzung,
    # Herstellung und Lebensdauer – oder ein von Hand vorgezogenes Datum, solange das früher liegt. Ein neues Datum muss
    # vor dem bisherigen liegen (nur vorziehen, auch ein schon vorgezogenes nicht wieder nach hinten); ein leeres Feld
    # lässt es, wie es ist. Das vorgezogene Datum bleibt gespeichert, auch wenn eine Korrektur der Lebensdauer es
    # zeitweise überholt. Ohne Herstelldatum (ein „sonstiges“-Artikel von vor Schritt 41) gibt es keine Rechnung.
    manuell = alt["retire_by_manual"]
    if lebensdauer.hat_lebensdauer(p):
        rechnung = lebensdauer.rechnung_fuer(alt, p, w)
        if "retire_by" in d and d.get("retire_by") not in (None, "") and w["retire_by"] != alt["retire_by"]:
            grenze_ende = min(x for x in (rechnung, alt["retire_by"]) if x) if (rechnung or alt["retire_by"]) else None
            if grenze_ende and w["retire_by"] > grenze_ende:
                raise Abgelehnt(f"Das Lebensende lässt sich nur vorziehen (spätestens {grenze_ende}).")
            manuell = w["retire_by"]
        w["retire_by"] = _lebensende_wirksam(rechnung, manuell)
    else:
        if "retire_by" in d and d.get("retire_by") not in (None, ""):
            raise Abgelehnt(NUR_MIT_LEBENSDAUER)
        w["retire_by"], manuell = None, None
    # Fälligkeit: nur vorziehen – und nie über „heute + wirksames Intervall“ hinaus, wie beim Anlegen. Das Intervall
    # kommt aus der Heimat (ein gesperrter liegt nur vorübergehend in „Gesperrt“).
    iv = wirksam(p, heimat(alt), w["interval_months"])
    if not iv["monate"]:
        raise Abgelehnt(katalog.KEIN_INTERVALL)
    grenze = spaetestens(iv["monate"])
    if w["next_due_on"] != alt["next_due_on"]:
        if not w["next_due_on"]:
            raise Abgelehnt("Die nächste Prüfung lässt sich nicht löschen.")
        if alt["next_due_on"] and w["next_due_on"] > alt["next_due_on"]:
            raise Abgelehnt(VORZIEHEN)
        if alt.get("last_inspected_on") and w["next_due_on"] <= alt["last_inspected_on"]:
            raise Abgelehnt(f"Die nächste Prüfung muss nach der letzten Prüfung ({alt['last_inspected_on']}) liegen.")
        if w["next_due_on"] > grenze:
            raise Abgelehnt(f"Ohne Prüfung liegt die nächste Fälligkeit höchstens ein Intervall in der Zukunft "
                            f"(spätestens {grenze}).")
    with db.transaction(sofort=True):
        # Seit der ersten abgeschlossenen Prüfung stehen die Stammdaten fest – frisch unter der Sperre gelesen, eine eben
        # abgeschlossene Prüfung zählt schon. Derselbe Wert in anderer Schreibweise (Groß und klein wie beim Vergleich
        # der Seriennummer, ein leeres Feld) ist keine Änderung: Es bleibt der gespeicherte.
        if wechsel:
            produktwechsel_pruefen(alt, p)          # frisch unter der Sperre: eben festgeschrieben oder begonnen
        if stammdaten_fest(iid):
            if abweichungen(alt, w, d):
                raise Abgelehnt(STAMMDATEN_FEST, 409)
            if teilnr:
                raise Abgelehnt(teilnummern.FEST, 409)
            if w["serial_no"].casefold() == alt["serial_no"].casefold():
                w["serial_no"], generiert = alt["serial_no"], alt["serial_generated"]
            for f in ("manufactured_on", "purchased_on", "first_use_on"):
                w[f] = alt[f]
        neu = dict(w, serial_generated=generiert, retire_by_manual=manuell)
        _serie_frei(w["product_id"], w["serial_no"], ausser=iid)
        db.execute("UPDATE mat_item SET product_id = ?, serial_no = ?, serial_generated = ?, manufactured_on = ?, "
                   "purchased_on = ?, first_use_on = ?, retire_by = ?, retire_by_manual = ?, next_due_on = ?, "
                   "interval_months = ?, notes = ?, length_m = ?, updated_at = ? WHERE id = ?",
                   (w["product_id"], w["serial_no"], generiert, w["manufactured_on"], w["purchased_on"],
                    w["first_use_on"], w["retire_by"], manuell, w["next_due_on"], w["interval_months"], w["notes"],
                    w["length_m"], db.now(), iid))
        if wechsel:
            produktwechsel_eintragen(alt, neu, p)
            teilnummern.aufraeumen(dict(alt, product_id=w["product_id"]), alt["product_id"])
        else:
            journal.aenderung("item", iid, alt, neu)
        if teilnr:
            teilnummern.schreiben(dict(alt, product_id=w["product_id"]), teilnummern.aenderungen(iid, teilnr))
        # Ein anderes Produkt oder ein kürzeres Intervall am Artikel zieht die Fälligkeit nach, Herstellung, Erstgebrauch
        # und Produkt die Lebensdauer.
        faelligkeit.kappen("i.id = ?", (iid,))
        lebensdauer.nachziehen("i.id = ?", (iid,), grund=lebensdauer.GRUND_STAMMDATEN)


def produkt_aenderbar(i):
    """Zeigt „Bearbeiten“ das Produktfeld? Solange der Artikel keine abgeschlossene Prüfung hat und nicht ausgesondert
    ist (Entscheidung zu L2b Nr. 29, 23.10.2026) – danach zeigt der Antragsdialog es (produkt_beantragbar). Ein offener
    Entwurf sperrt erst beim Speichern (produktwechsel_pruefen) – die Oberfläche sagt es am Feld."""
    return i["lock_state"] != "ausgesondert" and not stammdaten_fest(i["id"])


def produkt_beantragbar(i):
    """Bietet der Antragsdialog „anderes Produkt“ an (E4)? Nicht an ausgesonderten Artikeln."""
    return i["lock_state"] != "ausgesondert"


def produktwechsel_pruefen(alt, neu_produkt, antrag=False):
    """Darf der Artikel alt auf das Produkt neu_produkt wechseln (Entscheidung zu L2b Nr. 29, 23.10.2026)? Direkt nur,
    solange er keine abgeschlossene Prüfung hat – dann steht das Produkt im Protokoll (Trigger mat_item_produkt_fest) und
    wechselt nur per Antrag (antrag=True: beim Beantragen und Bestätigen, E4) – und immer ohne offenen Entwurf (der
    Entwurf hat das Formular des alten Produkts). Ob er DEMO ist, hängt auch am Produkt (demo_sql): Ein Wechsel darf
    ihn nicht über die DEMO-Grenze tragen. Wirft Abgelehnt (409)."""
    if not antrag and stammdaten_fest(alt["id"]):
        raise Abgelehnt(PRODUKT_FEST, 409)
    from . import pruefung
    offen = pruefung.offener_entwurf(alt["id"])
    if offen:
        raise Abgelehnt(pruefung.reserviert_text(offen) + " " + PRODUKT_ENTWURF, 409)
    if not ordner_ist_demo(heimat(alt)) and bool(katalog.produkt(alt["product_id"])["demo"]) != bool(neu_produkt["demo"]):
        raise Abgelehnt(PRODUKT_DEMO, 409)


def _produkt_text(p):
    """Das Produkt im Journal: Name wie im Protokoll, dazu die Artikelnummer (Varianten unterscheiden sich oft nur in ihr)."""
    return katalog.produktname(p) + (f" ({p['article_no']})" if p["article_no"] else "")


def produktwechsel_eintragen(alt, neu, p):
    """Journal „produkt_geaendert“: alle geänderten Felder (mit Lebensende und Länge, die der Wechsel nachzieht) und das
    Produkt als lesbarer Name; dazu laufende Rückrufe, die den Artikel mit dem alten Produkt trafen und jetzt nicht mehr
    bzw. umgekehrt (wie beim bestätigten Antrag auf eine neue Seriennummer). Die Fälligkeit zieht faelligkeit.kappen mit
    eigenem Eintrag nach."""
    from . import rueckruf
    vorher, nachher = journal.unterschied(alt, neu)
    vorher["produkt"] = _produkt_text(katalog.produkt(alt["product_id"]))
    nachher["produkt"] = _produkt_text(p)
    alte = {r["id"]: r for r in rueckruf.betrifft(alt["product_id"], alt["serial_no"])}
    neue = {r["id"]: r for r in rueckruf.betrifft(p["id"], neu["serial_no"])}
    for schluessel, liste in (("rueckruf_nicht_mehr", [r for i, r in alte.items() if i not in neue]),
                              ("rueckruf_neu", [r for i, r in neue.items() if i not in alte])):
        if liste:
            nachher[schluessel] = [f"{r['title']} (Nr. {r['id']})" for r in liste]
    journal.eintragen("item", alt["id"], "produkt_geaendert", vorher, nachher)


def artikel_verschieben(ids, ziel_id):
    """Mehrere Artikel auf einmal in einen Ordner – ganz oder gar nicht."""
    if not isinstance(ids, list) or not ids or len(ids) > 500:
        raise Abgelehnt("Bitte 1 bis 500 Artikel auswählen.")
    ids = [kennung(x, "Artikel") for x in ids]
    # Prüfen und Schreiben unter einer Sperre: Eine Sperre, die dazwischen fertig wird, holte den Artikel
    # sonst wieder aus „Gesperrt“ heraus.
    with db.transaction(sofort=True):
        ablageordner_pruefen(ziel_id)
        zeilen = db.query(f"SELECT * FROM mat_item WHERE id IN ({','.join('?' * len(ids))})", ids)
        if len(zeilen) != len(set(ids)):
            raise Abgelehnt("Mindestens ein Artikel wurde nicht gefunden.", 404)
        if any(z["lock_state"] != "frei" for z in zeilen):
            raise Abgelehnt(GESPERRT_BLEIBT, 409)
        # Die Grenze der Demodaten (demo_sql) – frei heißt: Heimat ist der Ordner, in dem der Artikel liegt.
        ziel_demo = ordner_ist_demo(ziel_id)
        if any(ordner_ist_demo(f) != ziel_demo for f in {z["folder_id"] for z in zeilen if z["folder_id"] != ziel_id}):
            raise Abgelehnt(DEMO_GRENZE, 409)
        ziel_text = _pfad_text(ziel_id)
        for z in zeilen:
            if z["folder_id"] == ziel_id:
                continue
            if not db.execute_zeilen("UPDATE mat_item SET folder_id = ?, updated_at = ? WHERE id = ? AND lock_state = 'frei'",
                                     (ziel_id, db.now(), z["id"])):
                raise Abgelehnt(GESPERRT_BLEIBT, 409)
            journal.eintragen("item", z["id"], "verschoben",
                              {"folder_id": z["folder_id"], "ordner": _pfad_text(z["folder_id"])},
                              {"folder_id": ziel_id, "ordner": ziel_text})
        from . import durchgang
        durchgang.nach_verschieben(ids, heute())
        faelligkeit.kappen(f"i.id IN ({','.join('?' * len(ids))})", ids)
        lebensdauer.nachziehen(f"i.id IN ({','.join('?' * len(ids))})", ids, grund=lebensdauer.GRUND_VERSCHOBEN)
    return len(zeilen)


def artikel_loeschen(iid):
    """Nur ein falsch angelegter Artikel ohne Prüfung lässt sich löschen; seine Inventarnummer wird nie
    wieder vergeben. Alles andere wird ausgesondert, nicht gelöscht."""
    with db.transaction(sofort=True):
        alt = artikel(iid)
        if db.query("SELECT 1 FROM mat_inspection WHERE item_id = ? LIMIT 1", (iid,), one=True):
            raise Abgelehnt("Der Artikel hat Prüfungen und bleibt mit seinem Lebenslauf – aussondern statt löschen.", 409)
        if db.query("SELECT 1 FROM mat_round_item WHERE item_id = ? LIMIT 1", (iid,), one=True):
            raise Abgelehnt("Der Artikel steht in einem Prüfdurchgang und bleibt.", 409)
        if db.query("SELECT 1 FROM mat_defect_report WHERE item_id = ? LIMIT 1", (iid,), one=True):
            raise Abgelehnt("Am Artikel ist ein Mangel gemeldet – er bleibt mit seinem Lebenslauf; aussondern statt "
                            "löschen.", 409)
        db.execute("DELETE FROM mat_item WHERE id = ?", (iid,))
        journal.eintragen("item", iid, "geloescht", dict(alt, ordner=_pfad_text(alt["folder_id"])), None)


# Mit dem offenen Entwurf (höchstens einer je Artikel): Listen zeigen „in Prüfung bei …“.
# Dazu der Name der zugeordneten Person (artikel_kurz gibt ihn nur mit Grundrecht heraus) und die Beschreibung des
# Produkts – der Zusatz hinter dem Modell (grau hinter dem Namen, katalog.BESCHREIBUNG_MAX). Die Kategorie des Produkts
# als Unterabfrage (kein weiterer JOIN – die Abfrage steht auch in Durchgang, Protokoll und Prüfung; Wunsch vom 25.10.2026).
ARTIKEL_LISTE_SQL = ("SELECT i.*, p.manufacturer, p.model, p.article_no, p.material_kind, p.image AS product_image, "
                     "p.description AS product_description, p.lifetime_years AS product_lifetime_years, "
                     "p.category_id AS product_category_id, "
                     "(SELECT c.name FROM mat_category c WHERE c.id = p.category_id) AS kategorie_name, "
                     f"{demo_sql('i', 'p')} AS artikel_demo, e.id AS entwurf_id, e.inspector_name AS entwurf_pruefer, "
                     "e.inspector_user_id AS entwurf_pruefer_id, zu.name AS zugeordnet_name, "
                     # Das Ergebnis der letzten Prüfung – für die Marke „Aussonderung empfohlen“ (Schritt 28).
                     "(SELECT x.result FROM mat_inspection x WHERE x.item_id = i.id AND x.completed_at IS NOT NULL "
                     "AND x.kind <> 'aussonderung' ORDER BY x.completed_at DESC, x.id DESC LIMIT 1) AS letztes_ergebnis "
                     "FROM mat_item i "
                     "JOIN mat_product p ON p.id = i.product_id "
                     "LEFT JOIN mat_inspection e ON e.item_id = i.id AND e.completed_at IS NULL "
                     "LEFT JOIN users zu ON zu.id = i.assigned_user_id ")


def _zugeordnet_name(i):
    if not i.get("assigned_user_id"):
        return None
    if "zugeordnet_name" in i:
        name = i["zugeordnet_name"]
    else:
        u = db.query("SELECT name FROM users WHERE id = ?", (i["assigned_user_id"],), one=True)
        name = u["name"] if u else None
    return (name or "").strip() or "(ohne Namen)"


def zugeordnet_json(i):
    """Die Person, der der Artikel zugeordnet ist (6.3) – nur für Antworten an Konten mit Grundrecht."""
    if not i.get("assigned_user_id"):
        return None
    u = db.query("SELECT id, name, gliederung, active, status FROM users WHERE id = ?", (i["assigned_user_id"],),
                 one=True)
    if not u:
        return None
    return {"id": u["id"], "name": (u["name"] or "").strip() or "(ohne Namen)", "gliederung": u["gliederung"] or "",
            "aktiv": bool(u["active"]) and u["status"] == "active"}


def artikel_kurz(i, stichtag=None):
    """Eine Zeile für Listen: Nummern, Produkt, Ordner, Fälligkeiten, Status – und ein offener Rückruf (Titel) und ob ein
    Mangel gemeldet ist (offene Meldung, Phase 3 · L1); dazu „darf“ an der Heimat und – nur mit Grundrecht – der Name
    der zugeordneten Person."""
    from . import mangel, rueckruf
    s = st.status(i, stichtag)
    darf = rechte.rechte_artikel(i)
    ld_proz = lebensdauer.prozent(i)
    return {"id": i["id"], "inventory_no": i["inventory_no"], "serial_no": i["serial_no"],
            "serial_generated": bool(i["serial_generated"]), "folder_id": i["folder_id"],
            "product_id": i["product_id"], "manufacturer": i.get("manufacturer"), "model": i.get("model"),
            "description": i.get("product_description") or "",
            "article_no": i.get("article_no"), "material_kind": i.get("material_kind"),
            "vorschau": katalog.bild_url(i.get("product_image"), "thumb"),
            "demo": bool(i["artikel_demo"]) if "artikel_demo" in i else ist_demo(i["id"]),
            "next_due_on": i["next_due_on"], "retire_by": i["retire_by"], "lock_state": i["lock_state"],
            "last_inspected_on": i.get("last_inspected_on"), "status": s, "status_text": st.LABEL[s],
            "length_m": i.get("length_m"), "laenge_text": laenge_text(i.get("length_m")),
            "kategorie": ({"id": i["product_category_id"], "name": i.get("kategorie_name") or ""}
                          if i.get("product_category_id") else None),
            "entwurf": ({"id": i["entwurf_id"], "pruefer": i.get("entwurf_pruefer"),
                         "pruefer_id": i.get("entwurf_pruefer_id")} if i.get("entwurf_id") else None),
            "rueckruf": rueckruf.offene_artikel().get(i["id"]),
            "mangel": i["id"] in mangel.offene_artikel(),
            "aussonderung_empfohlen": _empfohlen(i),
            # Lebensdauer nach Nutzung (Schritt 41): Verbrauch heute in ganzen Prozent, ohne Lebensdauer None; dazu die Farbe
            # des Balkens wie in der Artikelansicht (lebensdauer.farbe – Maßnahmenplan 08.12.2026, Phase 3, F6).
            "lebensdauer_proz": ld_proz,
            "lebensdauer_farbe": lebensdauer.farbe(i) if ld_proz is not None else None,
            "darf": darf, "zugeordnet_name": _zugeordnet_name(i) if darf["grund"] else None}


def _empfohlen(i):
    """Hat ein Prüfer die Aussonderung des gesperrten Artikels empfohlen (letzte Prüfung „aussondern empfohlen“)? Dieselbe
    Regel als SQL: empfohlen_sql."""
    if i["lock_state"] not in ("gesperrt", "verloren"):
        return False
    if "letztes_ergebnis" in i:
        return i["letztes_ergebnis"] == "aussondern_empfohlen"
    from . import pruefung
    return pruefung.aussonderung_empfohlen(i) is not None


def artikel_json(i, voll=False):
    """Ein Artikel mit „darf“ an seiner Heimat. Journal und zugeordnete Person nur mit Grundrecht (sonst null) – die
    Prüfsicht zeigt Stammdaten, Zustand, Bemerkung und Prüfungen. Der offene Durchgang steht einheitlich als
    {id, titel, ordner, sichtbar} da (durchgang.verweis)."""
    p = katalog.produkt(i["product_id"])
    s = st.status(i)
    darf = rechte.rechte_artikel(i)
    iv = wirksam(p, heimat(i), i["interval_months"])
    gl = gliederung_von(i["folder_id"])
    out = {f: i[f] for f in ("id", "product_id", "folder_id", "origin_folder_id", "serial_no", "inventory_no",
                             "manufactured_on", "purchased_on", "first_use_on", "retire_by", "lock_state",
                             "lock_reason", "next_due_on", "interval_months", "notes", "created_at", "updated_at",
                             "last_inspected_on", "length_m")}
    out["serial_generated"] = bool(i["serial_generated"])
    # Die Nummer für „Durch Systemnummer ersetzen“ (Dialog „Bearbeiten“, Antrag) – nur, wenn er noch keine vom System hat.
    out["systemnummer"] = None if i["serial_generated"] else nummern.systemnummer(i)
    out["demo"] = ist_demo(i["id"])
    # Länge (Schritt 20): als Text „57,5 m“ und ob die Kategorie des Produkts sie vorsieht (Feld im Dialog).
    out["laenge_text"] = laenge_text(i["length_m"])
    out["laenge_moeglich"] = katalog.laenge_wirksam(p["category_id"])
    out["stand"] = stand_von(i)
    out["stammdaten_fest"] = stammdaten_fest(i["id"])
    out["bestandteile_direkt"] = (not out["stammdaten_fest"] and i["lock_state"] != "ausgesondert"
                                  and darf["verwalten"])
    # Produkt ändern unter „Bearbeiten“ (Feintuning, L2b Nr. 29): bis zur ersten abgeschlossenen Prüfung.
    out["produkt_aenderbar"] = produkt_aenderbar(i)
    out["produkt_beantragbar"] = produkt_beantragbar(i)
    out["status"], out["status_text"] = s, st.LABEL[s]
    out["produkt"] = katalog.produkt_json(p)
    # Bestandteil-Liste des Produkts (Schritt 25): am Produkt nur Bezeichnung und Anzahl, am Artikel mit seinen
    # Seriennummern je Stück – direkt änderbar bis zur ersten Prüfung durch den Materialwart (bestandteile_direkt).
    out["produkt"]["bestandteile"] = [stueckliste.kurz_form(z) for z in stueckliste.kurzliste(p["id"])]
    from . import teilnummern
    out["bestandteile"] = teilnummern.liste_json(i)
    out["pfad"] = pfad(i["folder_id"])
    out["gliederung"] = gl
    out["intervall"] = iv
    out["qr_adresse"] = qr.adresse(i["qr_token"])
    out["darf"] = darf
    out["zugeordnet"] = zugeordnet_json(i) if darf["grund"] else None
    # Lebensdauer nach Nutzung (Schritt 41): Verbrauch, Resttage, Ablegedatum mit Grenze, Verlauf; „berechnet“ ist die
    # Rechnung – bis dahin geht ein Antrag nach hinten. None ohne Lebensdauer am Produkt.
    out["lebensdauer"] = lebensdauer.artikel_json(i, p)
    if voll:
        out["journal"] = journal.fuer_artikel(i) if darf["grund"] else None
        out["dokumente"] = katalog.gueltige_dokumente(p["id"], heute().isoformat())   # samt denen der Kategorien
        f = katalog.formular_fuer_produkt(p["id"])
        out["formular"] = ({"id": f["id"], "version": f["version"], "title": f["title"], "quelle": f["quelle"],
                            "punkte": f["punkte_anzahl"]} if f else None)
        from . import durchgang, pruefung
        out["pruefungen"] = pruefung.fuer_artikel(i["id"])
        e = pruefung.offener_entwurf(i["id"])
        out["entwurf"] = ({"id": e["id"], "pruefer": e["inspector_name"], "pruefer_id": e["inspector_user_id"],
                           "seit": e["created_at"], "art": e["kind"]} if e else None)
        if i["lock_state"] != "ausgesondert":
            arten, vorschlag = pruefung.arten_fuer(i)
            out["pruefarten"] = {"arten": arten, "vorschlag": vorschlag}
        rid = durchgang.offene_runde_fuer(i["id"])
        out["durchgang"] = durchgang.verweis(rid) if rid else None
        from . import mangel, rueckruf
        out["rueckrufe"] = rueckruf.aktive_fuer_artikel(i)          # laufende, die ihn betreffen – fürs Banner
        # Gemeldete Mängel (Phase 3 · L1): offene zuerst; Text, Fotos und Melder nur für Prüfer und Materialwart
        # (mangel.darf_inhalt – dasselbe wie verwalten oder pruefen in „darf“) und die eigene Meldung; ob die Sperre
        # allein aus einer Meldung stammt, die noch kein Prüfer angesehen hat (dann sondert der Materialwart nicht aus).
        inhalt = darf["verwalten"] or darf["pruefen"]
        out["maengel"] = mangel.fuer_artikel(i, inhalt)
        if out["journal"] and not inhalt:
            _melder_verbergen(out["journal"], i["id"])
        if out["journal"]:
            _mangel_beschreiben(out["journal"], i)
        out["mangel_nur_gemeldet"] = mangel.nur_gemeldet(i["id"])
        # Aussondern nur durch den Materialwart nach einer Prüfung (Schritt 28): die Empfehlung des Prüfers (für alle, die
        # den Artikel sehen) und – für den Materialwart – ob er jetzt aussondern darf und sonst warum nicht.
        out["aussonderung_empfohlen"] = pruefung.aussonderung_empfohlen(i)
        out["aussondern"] = pruefung.aussondern_moeglich(i) if darf["verwalten"] else None
        # Die eigene offene Meldung (Tag) – dann ist „Mangel melden“ ausgegraut statt erst nach dem Absenden 409.
        eigen = mangel.eigene_offene(i["id"])
        out["mangel_eigen_offen"] = eigen["created_at"] if eigen else None
        out["darf_loeschen"] = not out["pruefungen"] and not out["maengel"]
        # Änderungsanträge (seit dem 24.10.2026 an allen Stammdaten): offene am Artikel – Begründung und Namen nur für
        # die, die beantragen dürfen (Materialwart, Prüfer); beantragen nach der ersten Prüfung – davor nur, wer nicht
        # verwaltet (Prüfer, Wunsch vom 29.11.2026; antrag.nur_per_antrag) –, nicht ausgesondert und nur, solange kein
        # Antrag offen ist (einer je Artikel). Im Verlauf ebenso: Wer nur liest, sieht bei den
        # Anträgen weder Begründung noch Namen (Prüfung vom 21.10.2026). darf_entscheiden: die Materialwarte des Ordners
        # (rechte „freigeben“) – die Artikelseite verweist sie auf die Liste „Änderungsanträge“.
        from . import antrag
        if out["journal"] and not inhalt:
            antrag.journal_verbergen(out["journal"])
        out["antraege"] = antrag.fuer_artikel(i, inhalt)
        out["antrag_offen"] = bool(out["antraege"])
        out["darf_antrag"] = bool(inhalt and antrag.nur_per_antrag(i) and i["lock_state"] != "ausgesondert"
                                  and not out["antrag_offen"])
        out["darf_entscheiden"] = antrag.darf_entscheiden(i)
    return out


def _melder_verbergen(eintraege, iid):
    """Wer den Artikel nur liest, sieht im Verlauf bei „Mangel gemeldet“ nicht, wer gemeldet hat (wie der Lebenslauf:
    „(Person)“) – außer bei seiner eigenen Meldung (zusatz „mangel“ im Eintrag, mangel.darf_inhalt)."""
    from ...auth import current_user
    from .beschriftung import PERSON
    u = current_user()
    eigene = {r["id"] for r in db.query("SELECT id FROM mat_defect_report WHERE item_id = ? AND reporter_id = ?",
                                        (iid, u["id"]))} if u else set()
    for e in eintraege:
        if e["action"] == "mangel_gemeldet" and (e.get("nachher") or {}).get("mangel") not in eigene:
            e["user_name"] = PERSON


def _mangel_beschreiben(eintraege, item):
    """Bei „Mangel gemeldet“ im Verlauf die Beschreibung der Meldung als Feld „mangelbeschreibung“ – wie im Lebenslauf
    nur, wo das Konto den Inhalt sehen darf (mangel.sichtbare_inhalte: Prüfer, Materialwart, Verwaltung, eigene
    Meldung). Gelesen aus der unveränderlichen Meldung; nur die Antwort bekommt das Feld, das Journal bleibt, wie es ist
    (Wunsch vom 27.10.2026)."""
    from . import mangel
    sichtbar = None
    for e in eintraege:
        if e["action"] != "mangel_gemeldet" or e["entity"] != "item":
            continue
        if sichtbar is None:
            sichtbar = mangel.sichtbare_inhalte(item)
        meldung = sichtbar.get((e.get("nachher") or {}).get("mangel"))
        if meldung:
            e["nachher"] = dict(e.get("nachher") or {}, mangelbeschreibung=meldung[1])


def _literale(ausdruck):
    par = st.parameter()
    return ausdruck.replace(":st_heute", f"'{par['st_heute']}'").replace(":st_bald", f"'{par['st_bald']}'")


def artikel_sortierung():
    """Sortierbare Spalten der Artikellisten: Name in der Anfrage → SQL über i = mat_item, p = mat_product.
    „faellig“ stellt neue Artikel (Eingangsprüfung) nach vorn und gesperrte und ausgesonderte nach hinten,
    „status“ sortiert nach Dringlichkeit. Die Stichtage stehen als Literale im Ausdruck (vom Server
    berechnete ISO-Daten), damit er auch in Abfragen mit ?-Parametern taugt (Suche)."""
    status = _literale(st.status_sql("i"))
    return {
        "inventar": "i.inventory_no",
        "hersteller": "p.manufacturer COLLATE NOCASE",
        "produkt": "p.model COLLATE NOCASE",
        "serie": "i.serial_no COLLATE NOCASE",
        "kategorie": "(SELECT c.name FROM mat_category c WHERE c.id = p.category_id) COLLATE NOCASE",
        "faellig": ("CASE WHEN i.lock_state <> 'frei' THEN NULL WHEN i.last_inspected_on IS NULL THEN '' "
                    "ELSE i.next_due_on END"),
        "status": (f"CASE {status} WHEN 'ueberfaellig' THEN 0 WHEN 'lebensdauer' THEN 1 WHEN 'neu' THEN 2 "
                   f"WHEN 'gesperrt' THEN 3 WHEN 'bald_faellig' THEN 4 WHEN 'einsatzbereit' THEN 5 ELSE 6 END"),
        # Verbrauch heute wie lebensdauer.prozent (Schritt 41); ohne Lebensdauer am Ende.
        "lebensdauer": lebensdauer.sortier_sql(st.parameter()["st_heute"]),
    }


# Statusfilter „Aussonderung empfohlen“ (Wunsch vom 25.10.2026, A4): kein Status, sondern gesperrte Artikel, deren letzte
# Prüfung „aussondern empfohlen“ ergab (wie die Marke, _empfohlen).
EMPFOHLEN = "aussonderung_empfohlen"


def empfohlen_sql(a="i"):
    """SQL-Bedingung über mat_item (Kürzel a): die Aussonderung ist empfohlen."""
    return (f"({a}.lock_state IN ('gesperrt', 'verloren') AND (SELECT x.result FROM mat_inspection x WHERE "
            f"x.item_id = {a}.id AND x.completed_at IS NOT NULL AND x.kind <> 'aussonderung' "
            f"ORDER BY x.completed_at DESC, x.id DESC LIMIT 1) = 'aussondern_empfohlen')")


def empfohlen_uebersicht():
    """Übersicht (A4): je Ordner, in dem gesperrte Artikel mit Aussonderungsempfehlung liegen (der „Gesperrt“-Ordner
    ihrer Gliederung), deren Zahl – nur Artikel, die das Konto aussondern darf („verwalten“ an ihrer Heimat; die
    Material-Verwaltung alle). [{ordner_id, gliederung, anzahl}], nach Gliederung; leer, wenn es keine gibt."""
    recht = rechte.artikel_filter("i", "verwalten")
    if recht == "0":
        return []
    out = []
    for r in db.query(f"SELECT i.folder_id AS fid, COUNT(*) AS n FROM mat_item i WHERE {recht} AND {empfohlen_sql('i')} "
                      "GROUP BY i.folder_id"):
        gl = gliederung_von(r["fid"])
        out.append({"ordner_id": r["fid"], "gliederung": gl["name"] if gl else "", "anzahl": r["n"]})
    return sorted(out, key=lambda x: (x["gliederung"].casefold(), x["ordner_id"]))


# Ordnerseite (Wunsch vom 05.11.2026): je Gruppe – direkt im Ordner und je Unterordner – zuerst so viele Artikel, „weitere
# anzeigen“ holt den Rest gruppenweise nach (zweig_gruppe).
GRUPPE_MAX = 50


def _zweig_ordner(alle, fid):
    """Der sichtbare Zweig unter fid in Baumreihenfolge (wie die Seitenleiste: Systemordner zuletzt, sonst Position und
    Name) als [(Ordner, Pfad relativ zu fid)] – fid selbst zuerst mit leerem Pfad. Was das Konto nicht sieht (fehlt im
    Baum, Pfad-Knoten), fehlt samt seinem Zweig."""
    kinder = {}
    for x in alle.values():
        if not x.get("nur_pfad"):
            kinder.setdefault(x["parent_id"], []).append(x)
    for liste in kinder.values():
        liste.sort(key=lambda x: (x["system_kind"] is not None, x["position"], x["name"].casefold()))
    out, gesehen = [], set()

    def besuch(o, weg):
        if o["id"] in gesehen:
            return
        gesehen.add(o["id"])
        out.append((o, weg))
        for k in kinder.get(o["id"], []):
            besuch(k, weg + [k["name"]])
    besuch(alle[fid], [])
    return out


def _zweig_bedingung(ids, status_filter, zugeordnet, kategorie, ausgesondert_mit):
    """(WHERE …, Parameter) für die Artikel im Zweig (ids: die sichtbaren Ordner), die das Konto sieht, mit den Filtern.
    Ohne Statusfilter fehlen ausgesonderte Artikel – außer ausgesondert_mit (die Seite des Systemordners „Ausgesondert“
    selbst): Den Ordner „Ausgesondert“ zeigt ein Oberordner nur mit dem Filter „ausgesondert“ (Entscheidung 4)."""
    params = st.parameter()
    bedingung = f"WHERE i.folder_id IN {rechte._liste(ids)} AND {rechte.artikel_filter('i')}"
    if zugeordnet is not None:
        bedingung += f" AND i.assigned_user_id = :zugeordnet AND {rechte.artikel_filter('i', 'grund')}"
        params["zugeordnet"] = zugeordnet
    if kategorie is not None:
        bedingung += " AND i.product_id IN (SELECT id FROM mat_product WHERE category_id = :kat)"
        params["kat"] = kategorie
    if status_filter == EMPFOHLEN:
        bedingung += f" AND {empfohlen_sql('i')}"
    elif status_filter == lebensdauer.LEBENSENDE_12:
        bedingung += f" AND {lebensdauer.lebensende_12_sql('i')}"
        params.update(lebensdauer.lebensende_12_parameter())
    elif status_filter:
        if status_filter not in st.STATUS:
            raise Abgelehnt("Unbekannter Status.")
        bedingung += f" AND {st.status_sql('i')} = :sf"
        params["sf"] = status_filter
    elif not ausgesondert_mit:
        bedingung += " AND i.lock_state <> 'ausgesondert'"
    return bedingung, params


def _artikel_zeilen(ids):
    """Die Listenzeilen (ARTIKEL_LISTE_SQL) dieser Artikel, nach Kennung."""
    if not ids:
        return {}
    return {r["id"]: r for r in db.query(ARTIKEL_LISTE_SQL + f"WHERE i.id IN {rechte._liste(ids)}")}


def _zweig_sicht(fid):
    """(Ordner fid aus dem Baum, alle sichtbaren Ordner, Zweig in Baumreihenfolge) – 404, wenn das Konto fid nicht öffnen darf."""
    alle = {x["id"]: x for x in baum()}
    if fid not in alle or alle[fid].get("nur_pfad"):
        raise Abgelehnt(rechte.ORDNER_FEHLT, 404)
    return alle[fid], alle, _zweig_ordner(alle, fid)


def ordner_inhalt(fid, status_filter=None, gruppe_max=GRUPPE_MAX, sort=None, richtung="auf", zugeordnet=None,
                  kategorie=None):
    """Ein Ordner mit Pfad, Unterordnern (mit Zählung) und den Artikeln seines ganzen Zweigs, die das Konto sieht
    (Wunsch vom 05.11.2026, Entscheidungen 1–7) – in einem teilweise sichtbaren Systemordner also nur die eigenen. Das
    Journal nur mit Grundrecht, die Einträge zu Freigaben darin nur für Verwalter des Ordners.

    „gruppen“: in Baumreihenfolge zuerst der Ordner selbst (Pfad leer), dann jeder sichtbare Unterordner mit Treffern
    ({id, name, kind, system_kind, pfad: Namen relativ zum Ordner, gesamt}); Gruppen ohne Treffer fehlen. „artikel“: je
    Gruppe die ersten gruppe_max Artikel in der gewählten Sortierung, gruppenweise hintereinander (folder_id sagt die
    Gruppe); den Rest holt zweig_gruppe. „artikel_gesamt“: alle Treffer im Zweig. Liste und Gruppenzahlen kommen aus
    EINER Abfrage (Fensterfunktionen), die Zeilen dann über ihre Kennungen – kein Abruf je Gruppe.
    Filter: zugeordnet – nur Artikel dieser Person (und nur, wo das Grundrecht gilt); kategorie – nur Zeilen, deren
    Produkt in dieser Kategorie steht (eine unbekannte Kennung ergibt eine leere Liste); status_filter – ein Status oder
    „aussonderung_empfohlen“. Ohne Statusfilter fehlen ausgesonderte Artikel (außer auf der Seite von „Ausgesondert“).
    Die Zahlen zählen im ganzen Zweig wie Filter in einer Leiste: „zahlen“ (je Status, mit allen ausgesonderten) und
    „empfohlen“ mit dem Kategoriefilter, „kategorien“ (nach Name) mit dem Statusfilter – je Gruppe alle übrigen Filter
    außer dem eigenen; der Personenfilter zählt bei keiner mit. „direkt“ zählt wie im Baum nur, was direkt hier liegt.
    „nacharbeit“: offene Zeilen aus Bestandsimporten in diesen Ordner – nur für Verwalter, sonst null."""
    from .search import sortierung
    ordnung = sortierung(artikel_sortierung(), sort, richtung, "i.inventory_no")
    o = ordner(fid)
    out, alle, zweig = _zweig_sicht(fid)
    ids = [x["id"] for x, _ in zweig]
    ausgesondert_mit = o["system_kind"] == "ausgesondert"
    bedingung, params = _zweig_bedingung(ids, status_filter, zugeordnet, kategorie, ausgesondert_mit)
    # Je Gruppe die Nummer in der Sortierung und die Zahl der Treffer – eine Abfrage über den ganzen Zweig.
    treffer = db.query(
        "SELECT id, folder_id, nr, n FROM (SELECT i.id, i.folder_id, "
        f"ROW_NUMBER() OVER (PARTITION BY i.folder_id ORDER BY {ordnung}) AS nr, "
        "COUNT(*) OVER (PARTITION BY i.folder_id) AS n "
        f"FROM mat_item i JOIN mat_product p ON p.id = i.product_id {bedingung}) WHERE nr <= :lim",
        dict(params, lim=gruppe_max))
    je_gruppe = {}
    for t in treffer:
        je_gruppe.setdefault(t["folder_id"], []).append(t)
    zeilen = _artikel_zeilen([t["id"] for t in treffer])
    gruppen, artikel = [], []
    for x, weg in zweig:
        liste = sorted(je_gruppe.get(x["id"], []), key=lambda t: t["nr"])
        if not liste:
            continue
        gruppen.append({"id": x["id"], "name": x["name"], "kind": x["kind"], "system_kind": x["system_kind"],
                        "pfad": weg, "gesamt": liste[0]["n"]})
        artikel += [artikel_kurz(zeilen[t["id"]]) for t in liste if t["id"] in zeilen]
    kinder = [x for x, weg in zweig if len(weg) == 1]
    out["pfad"] = pfad(fid)
    out["gliederung"] = gliederung_von(fid)
    out["unterordner"] = kinder
    out["gruppen"] = gruppen
    out["artikel"] = artikel
    out["artikel_gesamt"] = sum(g["gesamt"] for g in gruppen)
    out["pro_gruppe"] = gruppe_max
    # Die Zahlen an den Filtern zählen im Zweig wie die Liste (Oberfläche O2) – je Status alle, auch die ausgesonderten.
    sicht = f"i.folder_id IN {rechte._liste(ids)} AND {rechte.artikel_filter('i')}"
    nach_kat = " AND i.product_id IN (SELECT id FROM mat_product WHERE category_id = :kat)" if kategorie is not None else ""
    zahlen = st.leere_zaehlung()
    for r in db.query(f"SELECT {st.status_sql('i')} AS s, COUNT(*) AS n FROM mat_item i WHERE {sicht}{nach_kat} "
                      f"GROUP BY s", dict(st.parameter(), kat=kategorie)):
        zahlen[r["s"]] = r["n"]
    out["zahlen"] = zahlen
    out["empfohlen"] = db.query(f"SELECT COUNT(*) AS n FROM mat_item i WHERE {sicht}{nach_kat} AND {empfohlen_sql('i')}",
                                dict(kat=kategorie), one=True)["n"]
    # Filter „Lebensende in 12 Monaten“ (Schritt 41, F9 a) – gezählt wie „Aussonderung empfohlen“.
    out["lebensende_12"] = db.query(f"SELECT COUNT(*) AS n FROM mat_item i WHERE {sicht}{nach_kat} AND "
                                    f"{lebensdauer.lebensende_12_sql('i')}",
                                    dict(lebensdauer.lebensende_12_parameter(), kat=kategorie), one=True)["n"]
    nach_status = (f" AND {empfohlen_sql('i')}" if status_filter == EMPFOHLEN
                   else f" AND {lebensdauer.lebensende_12_sql('i')}" if status_filter == lebensdauer.LEBENSENDE_12
                   else f" AND {st.status_sql('i')} = :sf" if status_filter
                   else "" if ausgesondert_mit else " AND i.lock_state <> 'ausgesondert'")
    kats = db.query(f"SELECT p.category_id AS id, COUNT(*) AS n FROM mat_item i JOIN mat_product p ON p.id = i.product_id "
                    f"WHERE {sicht}{nach_status} GROUP BY p.category_id",
                    dict(st.parameter(), sf=status_filter, **lebensdauer.lebensende_12_parameter()))
    out["kategorien"] = sorted(({"id": k["id"], "n": k["n"], "name": pf[-1]["name"] if pf else "",
                                 "pfad": " / ".join(x["name"] for x in pf)}
                                for k in kats for pf in (katalog.kategorie_pfad(k["id"]),)),
                               key=lambda x: (x["name"].casefold(), x["pfad"].casefold()))
    darf = out["darf"]
    out["journal"] = (journal.lesen([("folder", fid)], grenze=50,
                                    ohne=() if darf["verwalten"] else rechte.FREIGABE_AKTIONEN)
                      if darf["grund"] else None)
    out["intervall"] = {"monate": o["interval_months"]}
    # Startklasse (Schritt 41): der eigene Wert und, was ohne ihn gälte (von oben geerbt) – für den Ordnerdialog.
    darueber = lebensdauer.startklasse(o["parent_id"])          # an einer Gliederung: die Vorgabe (3–5x)
    out["startklasse"] = {"eigen": o.get("usage_start_class"),
                          "darueber": {"code": darueber["code"], "label": darueber["label"], "ordner": darueber["ordner"]}}
    from .erinnerung import ordner_stand
    out["erinnerungen"] = ordner_stand(fid)
    # Offene Zeilen der Nacharbeit aus Bestandsimporten mit genau diesem Zielordner – nur für Verwalter (sonst null).
    from .bestandsimport import offen_im_ordner
    out["nacharbeit"] = offen_im_ordner(fid) if darf["verwalten"] else None
    if o["kind"] == "set" and not o["system_kind"]:
        out["sammelprotokolle"] = sammelprotokolle_set(fid)
    return out


def zweig_gruppe(fid, gruppe, ab=0, anzahl=GRUPPE_MAX, status_filter=None, sort=None, richtung="auf", zugeordnet=None,
                 kategorie=None):
    """„weitere anzeigen“ auf der Ordnerseite: die nächsten Artikel einer Gruppe (gruppe = fid selbst oder ein sichtbarer
    Unterordner) ab dieser Stelle – mit denselben Filtern und derselben Sortierung wie ordner_inhalt. Eine Gruppe
    außerhalb des sichtbaren Zweigs antwortet 404 wie Unbekanntes. {artikel, gesamt, ab}."""
    from .search import sortierung
    ordnung = sortierung(artikel_sortierung(), sort, richtung, "i.inventory_no")
    o = ordner(fid)
    _, _, zweig = _zweig_sicht(fid)
    if gruppe not in {x["id"] for x, _ in zweig}:
        raise Abgelehnt(rechte.ORDNER_FEHLT, 404)
    bedingung, params = _zweig_bedingung([gruppe], status_filter, zugeordnet, kategorie,
                                         o["system_kind"] == "ausgesondert")
    ab = max(0, int(ab or 0))
    gesamt = db.query(f"SELECT COUNT(*) AS n FROM mat_item i {bedingung}", params, one=True)["n"]
    rows = db.query(ARTIKEL_LISTE_SQL + bedingung + f" ORDER BY {ordnung} LIMIT :lim OFFSET :off",
                    dict(params, lim=anzahl, off=ab))
    return {"artikel": [artikel_kurz(r) for r in rows], "gesamt": gesamt, "ab": ab}


SAMMELPROTOKOLLE_MAX = 20


def sammelprotokolle_set(fid):
    """Ordnerseite eines Sets (Schritt 27): seine Set-Protokolle und die Sammelprotokolle der Durchgänge, die für ihn
    eröffnet wurden, neueste zuerst, höchstens SAMMELPROTOKOLLE_MAX. Öffnen darf beide, wer den Ordner liest
    (Entscheidung F4 a); der Durchgang als Link nur, wenn das Konto seinen Ordner sieht."""
    from . import protokoll
    rows = db.query(
        "SELECT 'set' AS art, s.id, s.round_id, s.protocol_id, s.locked_at, s.pdf_path, s.pdf_sha256, s.pdf_hashed_bytes, "
        "s.file_sha256, r.title, r.folder_id AS runde_ordner, r.closed_on FROM mat_round_setprotokoll s "
        "JOIN mat_round r ON r.id = s.round_id WHERE s.folder_id = :fid "
        "UNION ALL SELECT 'sammel', r.id, r.id, r.protocol_id, r.locked_at, r.pdf_path, r.pdf_sha256, r.pdf_hashed_bytes, "
        "r.file_sha256, r.title, r.folder_id, r.closed_on FROM mat_round r WHERE r.folder_id = :fid "
        "AND r.locked_at IS NOT NULL ORDER BY locked_at DESC, art LIMIT :n", {"fid": fid, "n": SAMMELPROTOKOLLE_MAX})
    s = rechte.sicht()
    return [{"art": x["art"], "geschlossen_am": x["closed_on"],
             "protokoll": protokoll.protokoll_json(x, f"/materialablage/durchgang/{x['round_id']}/set/{x['id']}.pdf"
                                                   if x["art"] == "set" else
                                                   f"/materialablage/durchgang/{x['round_id']}/sammelprotokoll"),
             "durchgang": {"id": x["round_id"], "titel": x["title"], "sichtbar": s.sichtbar(x["runde_ordner"])}}
            for x in rows]


# Fällig ist, was vor dem nächsten Einsatz ein Prüfer in die Hand nehmen muss: überfällig, Lebensdauer erreicht
# (die Prüfung endet mit „aussondern empfohlen“ oder „instandsetzen“), neu (Eingangsprüfung) und bald fällig. Dieselbe
# Regel wie das rote Abzeichen der Ordnerleiste, das überfällig und Lebensdauer erreicht zusammen zählt.
FAELLIG = ("ueberfaellig", "lebensdauer", "neu", "bald_faellig")
# „Als Nächstes zu prüfen“ auf der Übersicht (Maßnahmenplan 08.12.2026, Phase 3, F25): das Fällige und davor die
# gesperrten Artikel – sie warten auf eine Freiprüfung oder die Aussonderung.
NAECHSTE = ("gesperrt",) + FAELLIG
# Reihenfolge nach Dringlichkeit (F25): gesperrt, überfällig, Lebensdauer erreicht, bald fällig, neu – vorher standen die
# neuen vor „bald fällig“, und viele Eingangsprüfungen schoben alles Übrige aus den ersten Zeilen.
DRINGLICHKEIT = ("gesperrt", "ueberfaellig", "lebensdauer", "bald_faellig", "neu")


def faellige(ordner_id=None, nur=FAELLIG, seite=1, pro_seite=100, sort=None, richtung="auf", zugeordnet=None):
    """Artikel, die geprüft werden müssen – nach Dringlichkeit (DRINGLICHKEIT), in jeder Gruppe nach Fälligkeit (ohne
    Datum zuerst), dann Inventarnummer; oder nach einer gewählten Spalte. Nur, was das Konto sieht; zugeordnet: nur
    Artikel dieser Person, soweit das Grundrecht gilt."""
    from .search import sortierung
    params = st.parameter()
    bedingungen = [f"{st.status_sql('i')} IN ({','.join(':n' + str(k) for k in range(len(nur)))})",
                   rechte.artikel_filter("i")]
    params.update({f"n{k}": s for k, s in enumerate(nur)})
    if zugeordnet is not None:
        bedingungen += ["i.assigned_user_id = :zugeordnet", rechte.artikel_filter("i", "grund")]
        params["zugeordnet"] = zugeordnet
    if ordner_id:
        # Der Unterbaum in der Abfrage selbst – nicht ein Parameter je Ordner.
        bedingungen.append("i.folder_id IN (WITH RECURSIVE baum(id) AS (SELECT :ordner UNION SELECT f.id FROM mat_folder f "
                           "JOIN baum b ON f.parent_id = b.id) SELECT id FROM baum)")
        params["ordner"] = ordner_id
    where = "WHERE " + " AND ".join(bedingungen)
    gesamt = db.query(f"SELECT COUNT(*) AS n FROM mat_item i {where}", params, one=True)["n"]
    reihe = (f"CASE {st.status_sql('i')} "
             + " ".join(f"WHEN '{x}' THEN {n}" for n, x in enumerate(DRINGLICHKEIT)) + f" ELSE {len(DRINGLICHKEIT)} END")
    ordnung = sortierung(artikel_sortierung(), sort, richtung,
                         f"{reihe}, i.next_due_on IS NOT NULL, i.next_due_on, i.inventory_no")
    rows = db.query(ARTIKEL_LISTE_SQL + where + f" ORDER BY {ordnung} LIMIT :lim OFFSET :off",
                    dict(params, lim=pro_seite, off=(max(1, seite) - 1) * pro_seite))
    liste = []
    for r in rows:
        k = artikel_kurz(r)
        k["pfad"] = _pfad_text(r["folder_id"])
        liste.append(k)
    return liste, gesamt


def zaehlung(ordner_ids=None):
    """Status über alle Artikel, die das Konto sieht (oder nur über die in diesen Ordnern)."""
    params = st.parameter()
    where = f"WHERE {rechte.artikel_filter('i')}"
    if ordner_ids is not None:
        ordner_ids = list(ordner_ids) or [0]
        where += f" AND i.folder_id IN ({','.join(':f' + str(k) for k in range(len(ordner_ids)))})"
        params.update({f"f{k}": fid for k, fid in enumerate(ordner_ids)})
    z = st.leere_zaehlung()
    for r in db.query(f"SELECT {st.status_sql('i')} AS s, COUNT(*) AS n FROM mat_item i {where} GROUP BY s", params):
        z[r["s"]] = r["n"]
    return z


def geprueft_im_bestand():
    """Artikel im Bestand (nicht ausgesondert), die das Konto sieht und die schon eine abgeschlossene Prüfung haben – der
    Fortschritt der Eingangsprüfungen auf der Startseite („n von m geprüft“; Maßnahmenplan 08.12.2026, Phase 3, F26)."""
    return db.query("SELECT COUNT(*) AS n FROM mat_item i WHERE i.lock_state <> 'ausgesondert' "
                    f"AND i.last_inspected_on IS NOT NULL AND {rechte.artikel_filter('i')}", one=True)["n"]

