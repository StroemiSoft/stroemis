"""Lebensdauer nach Nutzung (Schema 41; Konzept des Nutzers „Nutzungserfassung und Lebensdauerrechnung“ vom 30.11.2026,
Bauentwurf und Entscheidungen in planung/lebensdauer).

Jede Prüfung eines Artikels mit Herstellerlebensdauer nennt die Nutzung seit der letzten Prüfung (eine Klasse der
Wertetabelle mat_usage_class – Merkblatt SR-07-20, Zeile Gurte, obere Grenze). Jeder Zeitraum zwischen zwei Prüfungen
verbraucht „Tage ÷ (Jahre der Klasse × 365,25)“, die Summe ab Herstellung ist der Lebensdauerverbrauch; der Rest wird mit
der zuletzt angegebenen Klasse fortgeschrieben. Daraus und aus der Herstellergrenze (Herstellung + Lebensdauer des
Produkts, interval.lebensende) folgt die „Rechnung“, das frühere der beiden Daten:

  Rechnung   = min(Ablegedatum nach Nutzung, Herstellergrenze)
  retire_by  = min(Rechnung, retire_by_manual)            (von Hand vorgezogen bleibt vorgezogen, Entscheidung F1 a)

Status, Fälligkeit, Erinnerungen und Listen lesen weiter nur retire_by – das System legt es beim Schreiben fest
(nachziehen), nicht beim Lesen; zwischen zwei Prüfungen bleibt es fest, nur Prozent und Resttage laufen weiter.

Regeln, wie sie hier umgesetzt sind:
  - Geltungsbereich (Entscheidung 3): jeder Artikel, dessen Produkt eine Herstellerlebensdauer hat – textil und
    „sonstiges“ mit lifetime_years (hat_lebensdauer); Metall nie, „sonstiges“ ohne Lebensdauer wird nicht gerechnet.
  - Reihenfolge der Prüfungen nach Prüftag, Zeitpunkt des Festschreibens und Kennung – bei zwei Prüfungen am selben Tag
    gilt für die Fortschreibung die zuletzt festgeschriebene Angabe (Konzept, Sonderfälle; Festlegung 1 des Entwurfs).
  - Fortschreibung mit int(rest × Jahre × 365,25 + 1e-6): ohne den Zuschlag spränge das Ablegedatum bei einer weiteren
    Prüfung mit derselben Klasse in etwa 1 % der Fälle um einen Tag (eine zweite Erinnerung je due_on, Festlegung 2).
  - Zeit ohne Angabe (alle Prüfungen vor Schritt 41, die Fortschreibung eines Artikels ohne Prüfung oder mit einer
    letzten Prüfung ohne Angabe) rechnet mit der Startklasse der Heimat des Artikels – geerbt über die Ordnerkette wie das
    Prüfintervall –, ohne Startklasse in der ganzen Kette mit der Vorgabe 3–5x jährlich (VORGABE_STARTKLASSE, Wunsch des
    Nutzers vom 30.11.2026; Entscheidungen 2, F3 a, F4 a; Festlegung 3). Die Zeit von der
    Herstellung bis zum Erstgebrauch zählt immer als „ohne Benutzung“, wenn der Erstgebrauch vor der ersten Prüfung liegt.
  - Es zählen abgeschlossene Prüfungen ohne Aussonderungen; eine Prüfung mit abgeschlossener Berichtigung fällt heraus,
    die Berichtigung tritt an ihre Stelle (Festlegung 4).
  - Ohne Herstelldatum gibt es keine Rechnung („Herstelldatum fehlt“); retire_by ist dann nur ein von Hand gesetztes.

Wer nachrechnet (nachziehen, in der Transaktion des Aufrufers): das Festschreiben einer Prüfung (pruefung.abschliessen),
Änderungen an Herstellung, Erstgebrauch und Produkt (direkt und per Antrag), an der Lebensdauer eines Produkts
(katalog.produkt_aendern, auch beim Katalogimport), an der Startklasse eines Ordners, das Verschieben von Artikeln und
Ordnern, die Wertetabelle und „Lebensdauer neu berechnen“ (Plattform-Verwaltung) – und einmal nach Schritt 41 der ganze
Bestand (beim_start, Merker in mat_meta). Ins Journal kommt „lebensende“ nur, wenn sich retire_by ändert; festgeschriebene
Prüfungen behalten ihren Rechenstand von damals."""
import logging
import sqlite3
from datetime import date, timedelta

from flask import g, has_app_context

from ... import db
from . import Abgelehnt, erster_tag, ganzzahl, heute as _heute, wahr
from .interval import plus_jahre, plus_monate

log = logging.getLogger(__name__)

JAHR = 365.25
OHNE, UNBEKANNT = "ohne", "unbekannt"
GRENZE_TEXT = {"nutzung": "die Nutzung", "hersteller": "die Herstellerangabe",
               "hand": "das von Hand vorgezogene Lebensende"}
NUTZUNG_FEHLT = "Bitte die Nutzung seit der letzten Prüfung wählen."
KEIN_FELD = "Für dieses Produkt gibt es keine Lebensdauer nach Nutzung – die Prüfung nennt keine Nutzung."
HERSTELLUNG_FEHLT = "Herstelldatum fehlt"
# Hilfetext am Feld im Prüfformular (im „i“ neben der Überschrift). Seit dem 30.11.2026 nennt die Auswahl die Nutzung
# „seit der letzten Prüfung“ statt „jährlich“ (Wunsch des Nutzers) – der Text zählt deshalb seit der letzten Prüfung; der
# letzte Satz setzt Entscheidung 4 um. Gerechnet wird weiter mit den Jahren der Wertetabelle.
HILFE = ("Als Nutzung zählt jeder Übungs- oder Einsatztag seit der letzten Prüfung, an dem der Artikel getragen oder "
         "belastet wurde. Mehr als 10 Nutzungen: „bis zu 10x seit der letzten Prüfung“ wählen, es in der Bemerkung "
         "vermerken und die Herstellerangaben beachten.")
# Wortlaut der Klassen in der Auswahl des Prüfformulars (Wunsch des Nutzers vom 30.11.2026: „entferne das „jährlich“ aus
# dem Drop down, ersetze es durch seit der letzten Prüfung“). Überall sonst – Startklasse, Verlauf, Wertetabelle,
# Protokoll – bleibt die Bezeichnung der Wertetabelle (label).
FORMULAR_LABEL = {"1-2": "1–2x seit der letzten Prüfung", "3-5": "3–5x seit der letzten Prüfung",
                  "bis10": "bis zu 10x seit der letzten Prüfung"}
# Gründe im Journal „lebensende“.
GRUND_EINFUEHRUNG = "Einführung"
GRUND_STAMMDATEN = "Stammdaten"
GRUND_PRODUKT = "Lebensdauer am Produkt"
GRUND_STARTKLASSE = "Startklasse"
GRUND_VERSCHOBEN = "Verschoben"
GRUND_TABELLE = "Wertetabelle"
GRUND_NEU = "Neuberechnung"
EINFUEHRUNG_AKTEUR = "Einführung Lebensdauer nach Nutzung (Schritt 41)"
MERKER = "lebensdauer_nachgerechnet"
# Stand des einmaligen Nachrechnens: 1 = mit „nicht bekannt“ ohne Startklasse (nur dev), 2 = mit der Vorgabe 3–5x –
# ein Stand darunter rechnet beim nächsten Start einmal nach.
MERKER_STAND = "2"
# Startklasse, wenn kein Ordner der Kette eine eigene hat (Wunsch des Nutzers vom 30.11.2026: „Setze 3-5x als default ein
# bei den Ordnern bei der Nutzung“). „nicht bekannt“ bleibt wählbar – im Prüfformular und als Startklasse am Ordner.
VORGABE_STARTKLASSE = "3-5"
NUR_PLATTFORM = "Die Wertetabelle ändert und die Lebensdauer berechnet nur die Plattform-Verwaltung neu."
_HEIMAT = object()                      # stand(): Startklasse aus der Heimat des Artikels


def _tag(d):
    return d if isinstance(d, date) or d is None else date.fromisoformat(d[:10])


def _fmt(d):
    return _tag(d).strftime("%d.%m.%Y") if d else ""


def hat_lebensdauer(produkt):
    """Rechnet die Lebensdauer für Artikel dieses Produkts (Entscheidung 3)? Textil und „sonstiges“ mit Lebensdauer."""
    return bool(produkt) and produkt["material_kind"] != "metall_hardware" and bool(produkt.get("lifetime_years"))


# --- Wertetabelle ------------------------------------------------------------------------------------------------------

def klassen(nur_aktiv=False):
    """Die Nutzungsklassen in ihrer Reihenfolge: [{code, label, jahre, aktiv}]."""
    rows = db.query("SELECT code, label, lifetime_years, position, active FROM mat_usage_class ORDER BY position")
    return [{"code": r["code"], "label": r["label"], "jahre": r["lifetime_years"], "aktiv": bool(r["active"]),
             "position": r["position"]} for r in rows if r["active"] or not nur_aktiv]


def jahre_tabelle():
    """{Code: Jahre} aller Klassen (auch inaktiver – ältere Prüfungen nennen sie) – je Anfrage einmal gelesen."""
    if has_app_context() and "mat_nutzung_jahre" in g:
        return g.mat_nutzung_jahre
    t = {k["code"]: k["jahre"] for k in klassen()}
    if has_app_context():
        g.mat_nutzung_jahre = t
    return t


def _vergessen():
    if has_app_context():
        g.pop("mat_nutzung_jahre", None)


def label(code):
    if not code:
        return ""
    r = db.query("SELECT label FROM mat_usage_class WHERE code = ?", (code,), one=True)
    return r["label"] if r else code


def _labels():
    return {k["code"]: k["label"] for k in klassen()}


# --- Die reine Rechnung ------------------------------------------------------------------------------------------------

def rechnen(herstellung, erstgebrauch, pruefungen, hersteller_jahre, startklasse=None, heute=None, jahre=None):
    """Die Referenzfunktion des Konzepts mit den vier Festlegungen des Entwurfs (Kopf). herstellung, erstgebrauch: date
    (ein Monat zählt ab seinem Ersten, erster_tag); pruefungen: festgeschriebene Prüfungen als (Prüftag, Klasse | None[,
    Kennung]) in der Reihenfolge des Festschreibens; startklasse: Code für Zeit ohne Angabe (None = „nicht bekannt“);
    jahre: {Code: Jahre} (sonst die Wertetabelle). Liefert verbraucht_heute (höchstens 1, der höhere Wert aus Nutzung und
    Alter ÷ Herstellerlebensdauer), verbraucht_stand und basis_on (Stand der letzten Prüfung), klasse (die für die
    Fortschreibung), klasse_quelle (angabe, startklasse, unbekannt), nach_nutzung, nach_hersteller, rechnung, grenze
    (nutzung oder hersteller), rest_tage (Rechnung − heute, nicht negativ) und verlauf (je Zeitraum eine Zeile wie im
    Rechenbeispiel, mit der automatischen Zeile „ohne Benutzung“ bis zum Erstgebrauch)."""
    jahre = jahre if jahre is not None else jahre_tabelle()
    heute = _tag(heute) or _heute()
    ersatz = startklasse or UNBEKANNT

    def dauer(code):
        return (jahre.get(code) or jahre[UNBEKANNT]) * JAHR

    verlauf, summe, ab, klasse, quelle = [], 0.0, herstellung, ersatz, "startklasse" if startklasse else "unbekannt"

    def zeile(von, bis, code, herkunft, pid=None):
        nonlocal summe
        tage = max(0, (bis - von).days)
        anteil = tage / dauer(code)
        summe += anteil
        verlauf.append({"von": von.isoformat(), "bis": bis.isoformat(), "tage": tage, "klasse": code,
                        "jahre": jahre.get(code) or jahre[UNBEKANNT], "anteil": anteil, "summe": summe,
                        "quelle": herkunft, "pruefung": pid})

    erste = _tag(pruefungen[0][0]) if pruefungen else heute
    if erstgebrauch and herstellung < erstgebrauch <= erste:
        zeile(herstellung, erstgebrauch, OHNE, "erstgebrauch")
        ab = erstgebrauch
    for p in pruefungen:
        tag, angabe = _tag(p[0]), p[1]
        klasse = angabe or ersatz
        quelle = "angabe" if angabe else ("startklasse" if startklasse else "unbekannt")
        bis = max(tag, ab)
        zeile(ab, bis, klasse, quelle, p[2] if len(p) > 2 else None)
        ab = bis
    rest = max(0.0, 1 - summe)
    nach_nutzung = ab + timedelta(days=int(rest * dauer(klasse) + 1e-6))
    nach_hersteller = plus_jahre(herstellung, hersteller_jahre)
    rechnung = min(nach_nutzung, nach_hersteller)
    verbraucht = max(summe + max(0, (heute - ab).days) / dauer(klasse),
                     max(0, (heute - herstellung).days) / (hersteller_jahre * JAHR))
    return {"verbraucht_heute": min(verbraucht, 1.0), "verbraucht_stand": summe, "basis_on": ab.isoformat(),
            "klasse": klasse, "klasse_quelle": quelle, "nach_nutzung": nach_nutzung.isoformat(),
            "nach_hersteller": nach_hersteller.isoformat(), "rechnung": rechnung.isoformat(),
            "grenze": "nutzung" if nach_nutzung <= nach_hersteller else "hersteller",
            "rest_tage": max(0, (rechnung - heute).days), "verlauf": verlauf}


def wirksam(rechnung, manuell):
    """retire_by aus der Rechnung und einem von Hand vorgezogenen Datum (das frühere)."""
    if rechnung and manuell:
        return min(rechnung, manuell)
    return rechnung or manuell


def maszgeblich(r, manuell):
    """Die Grenze, die das wirksame Lebensende bestimmt: nutzung, hersteller oder hand."""
    if manuell and (not r or manuell < r["rechnung"]):
        return "hand"
    return r["grenze"] if r else None


# --- Rechnung am Artikel -----------------------------------------------------------------------------------------------

def _pruefungen(iid, ausser=None):
    """Die Prüfungen, die zählen (Festlegung 4), als (Prüftag, Klasse, Kennung) in der Reihenfolge des Festschreibens."""
    rows = db.query("SELECT x.id, x.inspected_on, x.usage_class FROM mat_inspection x WHERE x.item_id = ? "
                    "AND x.completed_at IS NOT NULL AND x.kind <> 'aussonderung' AND x.id IS NOT ? AND NOT EXISTS "
                    "(SELECT 1 FROM mat_inspection b WHERE b.corrects_inspection_id = x.id AND b.completed_at IS NOT NULL) "
                    "ORDER BY x.inspected_on, x.completed_at, x.id", (iid, ausser))
    return [(date.fromisoformat(r["inspected_on"]), r["usage_class"], r["id"]) for r in rows]


def startklasse(ordner_id, annahme=None):
    """Die Startklasse für die Heimat ordner_id: der nächste Ordner der Kette mit eigenem Wert (wie das Prüfintervall,
    interval.organisationsseite) – {code, label, ordner_id, ordner}; hat keiner einen, die Vorgabe (VORGABE_STARTKLASSE,
    ordner None, vorgabe True). annahme: (Ordner, Code oder None) – so, als stünde am Ordner dieser Wert (Vorschau im
    Ordnerdialog)."""
    gesehen = set()
    while ordner_id and ordner_id not in gesehen:
        gesehen.add(ordner_id)
        o = db.query("SELECT id, parent_id, name, usage_start_class FROM mat_folder WHERE id = ?", (ordner_id,), one=True)
        if not o:
            break
        code = annahme[1] if annahme and annahme[0] == o["id"] else o["usage_start_class"]
        if code:
            return {"code": code, "label": label(code), "ordner_id": o["id"], "ordner": o["name"]}
        ordner_id = o["parent_id"]
    return {"code": VORGABE_STARTKLASSE, "label": label(VORGABE_STARTKLASSE), "ordner_id": None, "ordner": None,
            "vorgabe": True}


def _produkt(item, produkt=None):
    if produkt:
        return produkt
    from . import katalog
    return katalog.produkt(item["product_id"])


def stand(item, produkt=None, extra=None, ersetzt=None, start=_HEIMAT, heute=None, jahre=None, werte=None):
    """Die Rechnung für einen Artikel (rechnen) – None, wenn sein Produkt keine Lebensdauer hat; {"fehlt":
    "herstellung", …} ohne Herstelldatum. extra: eine gedachte weitere Prüfung (Prüftag, Klasse) – die Vorschau im
    Formular und die Rechnung beim Festschreiben; ersetzt: eine Prüfung, die dabei herausfällt (das Original einer
    Berichtigung). start: eine gedachte Startklasse ({code …} oder None) statt der aus der Heimat. werte: abweichende
    Herstellung und Erstgebrauch (ein Antrag, das Anlegen) als {manufactured_on, first_use_on}."""
    produkt = _produkt(item, produkt)
    if not hat_lebensdauer(produkt):
        return None
    if start is _HEIMAT:
        from . import bestand
        start = startklasse(bestand.heimat(item) if item.get("id") or item.get("folder_id") else None)
    w = dict(item, **(werte or {}))
    herst = erster_tag(w.get("manufactured_on"))
    if not herst:
        return {"fehlt": "herstellung", "startklasse": start}
    pruefungen = _pruefungen(item["id"], ersetzt) if item.get("id") else []
    if extra:
        pruefungen.append((_tag(extra[0]), extra[1], None))
    r = rechnen(herst, erster_tag(w.get("first_use_on")), pruefungen, produkt["lifetime_years"],
                start["code"] if start else None, heute, jahre)
    r["startklasse"] = start
    return r


def rechnung_fuer(item, produkt, werte=None, ordner_id=None):
    """Die „Rechnung“ (ISO-Datum oder None) für Dienste, die Stammdaten prüfen – Anlegen (item None, ordner_id der
    Zielordner), Bearbeiten, Antrag, Bestandsimport. Sie ist die Obergrenze, bis zu der ein Lebensende von Hand gesetzt
    werden darf. werte: die neuen Herstellung und Erstgebrauch."""
    if item is None:
        item = {"id": None, "product_id": produkt["id"], "folder_id": ordner_id, "lock_state": "frei",
                "origin_folder_id": None}
    r = stand(item, produkt, werte=werte)
    return r["rechnung"] if r and not r.get("fehlt") else None


# --- Schreiben -------------------------------------------------------------------------------------------------------

def _neu(item, produkt, heute=None, jahre=None, start=_HEIMAT):
    """(retire_by, Zwischenstände) nach der Rechnung – die Zwischenstände leer ohne Lebensdauer oder Herstelldatum."""
    leer = {"lifetime_consumed": None, "lifetime_basis_on": None, "lifetime_class": None, "retire_by_reason": None}
    r = stand(item, produkt, heute=heute, jahre=jahre, start=start)
    if r is None:
        return None, leer, None
    if r.get("fehlt"):
        return item["retire_by_manual"], leer, r
    return wirksam(r["rechnung"], item["retire_by_manual"]), {
        "lifetime_consumed": r["verbraucht_stand"], "lifetime_basis_on": r["basis_on"], "lifetime_class": r["klasse"],
        "retire_by_reason": r["grenze"]}, r


def nachziehen(bedingung="1", args=(), grund="", name=None):
    """retire_by und die Zwischenstände aller nicht ausgesonderten Artikel unter der Bedingung (SQL über mat_item i)
    neu setzen – in der Transaktion des Aufrufers, wie faelligkeit.kappen. Der Trigger mat_item_stammdaten_fest deckt
    retire_by_manual, nicht retire_by: Eine Rechnung braucht keinen Antrag. Journal „lebensende“ nur bei geändertem
    retire_by, mit Grund. Liefert die Zahl der Artikel mit geändertem Lebensende."""
    from . import journal, katalog
    produkte, n = {}, 0
    for i in db.query(f"SELECT i.* FROM mat_item i WHERE i.lock_state <> 'ausgesondert' AND ({bedingung})", args):
        if i["product_id"] not in produkte:
            produkte[i["product_id"]] = katalog.produkt(i["product_id"])
        ende, zwischen, _ = _neu(i, produkte[i["product_id"]])
        geaendert = ende != i["retire_by"]
        if not geaendert and all(i[k] == v for k, v in zwischen.items()):
            continue
        db.execute("UPDATE mat_item SET retire_by = ?, lifetime_consumed = ?, lifetime_basis_on = ?, lifetime_class = ?, "
                   "retire_by_reason = ?" + (", updated_at = ?" if geaendert else "") + " WHERE id = ?",
                   (ende, zwischen["lifetime_consumed"], zwischen["lifetime_basis_on"], zwischen["lifetime_class"],
                    zwischen["retire_by_reason"]) + ((db.now(),) if geaendert else ()) + (i["id"],))
        if geaendert:
            n += 1
            journal.eintragen("item", i["id"], "lebensende", {"retire_by": i["retire_by"]},
                              {"retire_by": ende, "grund": grund}, name=name)
    return n


def alle_nachziehen(grund, name=None):
    """Alle Artikel mit Lebensdauer (und alle, die eins tragen, ohne es noch zu haben) – Einführung, Wertetabelle,
    „Lebensdauer neu berechnen“."""
    return nachziehen("1", (), grund, name)


def beim_start(conn):
    """Einmal nach Schritt 41 (Entscheidung F5 b: die Rechnung gilt sofort): den ganzen Bestand nachrechnen – Journal
    „lebensende“ mit Grund „Einführung“ nur bei geändertem Datum. Merker mat_meta.lebensdauer_nachgerechnet; nur der
    Arbeitsprozess, der die Schreibsperre zuerst bekommt, rechnet (unter der Sperre noch einmal gelesen), ein zweiter
    Lauf tut nichts. Läuft auf der Verbindung des Starts (db.init_db, auch nach dev-zuruecksetzen und dev-bestand-leeren)."""
    if not has_app_context():
        return
    stand_merker = conn.execute("SELECT wert FROM mat_meta WHERE schluessel = ?", (MERKER,)).fetchone()
    if stand_merker and str(stand_merker[0]) >= MERKER_STAND:
        return
    # Erst ab Schritt 41 selbst (ein Test, der einen älteren Stand mit nachgerüsteter Tabelle nachstellt, rechnet nicht).
    stand_schema = conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()
    if not stand_schema or int(stand_schema[0]) < 41:
        return
    alt_db, alt_tiefe, fabrik = g.pop("db", None), g.get("tx_depth", 0), conn.row_factory
    conn.row_factory = sqlite3.Row
    g.db, g.tx_depth = conn, 0
    _vergessen()
    try:
        with db.transaction(sofort=True):
            m = db.query("SELECT wert FROM mat_meta WHERE schluessel = ?", (MERKER,), one=True)
            if m and str(m["wert"]) >= MERKER_STAND:
                return
            n = alle_nachziehen(GRUND_EINFUEHRUNG, EINFUEHRUNG_AKTEUR)
            db.execute("INSERT INTO mat_meta (schluessel, wert) VALUES (?, ?) ON CONFLICT(schluessel) DO UPDATE "
                       "SET wert = excluded.wert", (MERKER, MERKER_STAND))
        if n:
            log.warning("Lebensdauer nach Nutzung (Schritt 41): Lebensende von %d Artikeln neu gerechnet.", n)
    finally:
        _vergessen()
        conn.row_factory = fabrik
        g.pop("db", None)
        if alt_db is not None:
            g.db = alt_db
        g.tx_depth = alt_tiefe


# --- Anzeige ---------------------------------------------------------------------------------------------------------

def _verlauf_json(r, labels):
    return [dict(z, label=labels.get(z["klasse"], z["klasse"])) for z in r["verlauf"]]


def farbe(item):
    """Farbe des Balkens (Konzept): rot = Lebensdauer erreicht, gelb = das Ablegedatum liegt vor der nächsten Fälligkeit
    (der Artikel erreicht die nächste Prüfung nicht mehr), sonst grün."""
    if not item["retire_by"]:
        return None
    if item["retire_by"] <= _heute().isoformat():
        return "rot"
    if item["next_due_on"] and item["retire_by"] < item["next_due_on"]:
        return "gelb"
    return "gruen"


def artikel_json(item, produkt):
    """Das Feld „Lebensdauer“ der Artikelansicht (bestand.artikel_json) – None ohne Lebensdauer. Prozent und Resttage aus
    dem Stand der letzten Prüfung fortgeschrieben, das Ablegedatum aus retire_by."""
    if not hat_lebensdauer(produkt):
        return None
    ende = item["retire_by"]
    h = _heute()
    out = {"ende": ende, "festgeschrieben": bool(ende), "jahre": produkt["lifetime_years"],
           "quelle": produkt["lifetime_source"],
           "rest_tage": (date.fromisoformat(ende) - h).days if ende else None,
           "vorgezogen": bool(item["retire_by_manual"]) and ende == item["retire_by_manual"],
           "naechste": item["next_due_on"], "farbe": farbe(item)}
    if item["lock_state"] == "ausgesondert":
        out["ausgesondert"] = True
        return out
    r = stand(item, produkt)
    if r.get("fehlt"):
        out["fehlt"] = HERSTELLUNG_FEHLT
        out["berechnet"] = None
        return out
    labels = _labels()
    letzte = next((z for z in reversed(r["verlauf"]) if z["pruefung"]), None)
    out.update({"verbraucht": r["verbraucht_heute"], "berechnet": r["rechnung"], "nach_nutzung": r["nach_nutzung"],
                "herstellergrenze": r["nach_hersteller"], "grenze": maszgeblich(r, item["retire_by_manual"]),
                "grenze_text": GRENZE_TEXT[maszgeblich(r, item["retire_by_manual"])],
                "klasse": {"code": r["klasse"], "label": labels.get(r["klasse"], r["klasse"])},
                "klasse_quelle": r["klasse_quelle"], "basis_on": r["basis_on"],
                "stand_pruefung": _tag(letzte["bis"]).isoformat() if letzte else None,
                "startklasse": r["startklasse"], "verlauf": _verlauf_json(r, labels),
                "rest_tage": max(0, (date.fromisoformat(ende) - h).days) if ende else None})
    return out


def prozent(i):
    """Verbrauch heute in ganzen Prozent für Listen – aus den Zwischenständen am Artikel, ohne weitere Abfrage je Zeile
    (product_lifetime_years aus der Listenabfrage, sonst das Produkt). None ohne Lebensdauer oder ausgesondert."""
    if i.get("lifetime_basis_on") is None or i.get("lifetime_consumed") is None or i["lock_state"] == "ausgesondert":
        return None
    jahre = jahre_tabelle()
    hj = i.get("product_lifetime_years")
    if hj is None:
        hj = _produkt(i)["lifetime_years"]
    h = _heute()
    nutzung = i["lifetime_consumed"] + max(0, (h - date.fromisoformat(i["lifetime_basis_on"])).days) / (
        (jahre.get(i["lifetime_class"]) or jahre[UNBEKANNT]) * JAHR)
    herst = erster_tag(i["manufactured_on"])
    alter = max(0, (h - herst).days) / (hj * JAHR) if herst and hj else 0
    return int(round(100 * min(1.0, max(nutzung, alter))))


def sortier_sql(heute_iso):
    """prozent() als SQL-Ausdruck über i = mat_item, p = mat_product (Sortierschlüssel „lebensdauer“; ohne Wert NULL –
    sortierung stellt das ans Ende). heute_iso: ein vom Server berechnetes ISO-Datum (Literal, wie artikel_sortierung)."""
    h = date.fromisoformat(heute_iso).isoformat()
    herst = "(CASE WHEN length(i.manufactured_on) = 7 THEN i.manufactured_on || '-01' ELSE i.manufactured_on END)"
    return (f"(CASE WHEN i.lifetime_basis_on IS NULL OR i.lock_state = 'ausgesondert' THEN NULL ELSE "
            f"MIN(1.0, MAX(i.lifetime_consumed + MAX(0, julianday('{h}') - julianday(i.lifetime_basis_on)) / "
            f"(COALESCE((SELECT u.lifetime_years FROM mat_usage_class u WHERE u.code = i.lifetime_class), "
            f"(SELECT u.lifetime_years FROM mat_usage_class u WHERE u.code = 'unbekannt')) * {JAHR}), "
            f"COALESCE(MAX(0, julianday('{h}') - julianday({herst})) / (p.lifetime_years * {JAHR}), 0))) END)")


LEBENSENDE_12 = "lebensende_12"


def lebensende_12_sql(alias="i"):
    """Filter „Lebensende in 12 Monaten“ (F9 a): Lebensende bis heute + 12 Monate, bereits erreichte eingeschlossen –
    für die Ersatzbeschaffung; ausgesonderte nicht. Benannter Parameter :ld_bis (lebensende_12_parameter)."""
    if not alias.isidentifier():
        raise ValueError(alias)
    return f"({alias}.retire_by IS NOT NULL AND {alias}.retire_by <= :ld_bis AND {alias}.lock_state <> 'ausgesondert')"


def lebensende_12_parameter():
    return {"ld_bis": plus_monate(_heute(), 12).isoformat()}


# --- Prüfformular ----------------------------------------------------------------------------------------------------

def formular_json(p, item, produkt, vorschlag_naechste=None):
    """Das Systemfeld „Nutzung seit der letzten Prüfung“ für pruefung_json – None ohne Lebensdauer. Im Entwurf: Klassen,
    Wahl, Zeitraum, letzte Angabe und die Vorschau je Klasse (eine Antwort, keine eigene Anfrage); an einer
    abgeschlossenen Prüfung der Rechenstand von damals (gespeicherte Spalten)."""
    if p["kind"] == "aussonderung":
        return None
    labels = _labels()
    if p["completed_at"]:
        if not p.get("usage_class"):
            return None
        return {"klasse": p["usage_class"], "label": labels.get(p["usage_class"], p["usage_class"]),
                "von": p.get("usage_from"), "bis": p["inspected_on"], "tage": p.get("usage_days"),
                "jahre": p.get("usage_years"), "anteil": p.get("usage_consumed"),
                "verbraucht": p.get("lifetime_consumed"), "ende": p.get("retire_by_calc"),
                "grenze": p.get("retire_by_reason"),
                "grenze_text": GRENZE_TEXT.get(p.get("retire_by_reason") or "", "")}
    if not hat_lebensdauer(produkt):
        return None
    tag = p["inspected_on"] if p["corrects_inspection_id"] else _heute().isoformat()
    ersetzt = p["corrects_inspection_id"]
    out = {"pflicht": True, "wahl": p.get("usage_class"), "vorbelegt": None, "hilfe": HILFE, "prueftag": tag,
           "klassen": [{"code": k["code"], "label": k["label"], "formular": FORMULAR_LABEL.get(k["code"], k["label"]),
                        "jahre": k["jahre"]} for k in klassen(nur_aktiv=True)],
           "fehlt": None, "zeitraum": None, "letzte": None, "vorschau": {}}
    basis = stand(item, produkt, extra=(tag, UNBEKANNT), ersetzt=ersetzt)
    # Ohne eigene Wahl steht die Startklasse des Ordners da (vorbelegt) – sie gilt beim Festschreiben, bis die
    # Prüfer:in eine andere wählt.
    if not out["wahl"]:
        out["vorbelegt"] = vorbelegung(basis.get("startklasse"))
        out["wahl"] = out["vorbelegt"]["code"] if out["vorbelegt"] else None
    if basis.get("fehlt"):
        out["fehlt"] = HERSTELLUNG_FEHLT
        return out
    z = basis["verlauf"][-1]
    out["zeitraum"] = {"von": z["von"], "bis": z["bis"], "tage": z["tage"],
                       "ab": ("pruefung" if len([v for v in basis["verlauf"] if v["pruefung"]]) else
                              "erstgebrauch" if basis["verlauf"][0]["quelle"] == "erstgebrauch" else "herstellung")}
    vorher = [v for v in basis["verlauf"] if v["pruefung"]]
    sk = basis["startklasse"]
    if vorher and vorher[-1]["quelle"] == "angabe":
        out["letzte"] = {"code": vorher[-1]["klasse"], "label": labels.get(vorher[-1]["klasse"], ""), "startklasse": None}
    else:
        out["letzte"] = {"code": None, "label": None, "pruefung": bool(vorher),
                         "startklasse": ({"code": sk["code"], "label": sk["label"], "ordner": sk["ordner"]}
                                         if sk else None)}
    manuell = item["retire_by_manual"]
    for k in out["klassen"]:
        r = stand(item, produkt, extra=(tag, k["code"]), ersetzt=ersetzt)
        ende = wirksam(r["rechnung"], manuell)
        out["vorschau"][k["code"]] = {
            "verbraucht": r["verbraucht_stand"], "ende": ende, "grenze": maszgeblich(r, manuell),
            "erreicht": bool(ende and ende <= tag),
            "vor_faelligkeit": bool(ende and vorschlag_naechste and ende < vorschlag_naechste)}
    return out


def vorbelegung(start):
    """Die vorausgewählte Nutzung im Prüfformular (Wunsch des Nutzers vom 30.11.2026: „Hier den Wert vom Ordner als
    standard Wert vorauswählen“): die Startklasse der Heimat – geerbt, sonst die Vorgabe –, solange sie wählbar ist.
    start: startklasse(…) bzw. stand()["startklasse"]. Liefert {code, label, ordner} oder None."""
    if not start or start["code"] not in {k["code"] for k in klassen(nur_aktiv=True)}:
        return None
    return {"code": start["code"], "label": start["label"], "ordner": start["ordner"]}


def festschreiben(p, item, produkt, tag):
    """Beim Festschreiben (pruefung.abschliessen): die Angabe (gewählt oder – ohne Wahl – die vorausgewählte Startklasse
    des Ordners; nur wenn keine wählbar ist, fehlt sie) und der Rechenstand, der in die Prüfung geht –
    {spalten: {usage_*…}, ende} oder None ohne Lebensdauer. ende: das neue wirksame Lebensende (für die Sperre von
    „einsatzbereit“). Ohne Herstelldatum wird nur die Angabe gespeichert."""
    if not hat_lebensdauer(produkt):
        return None
    from . import bestand
    start = startklasse(bestand.heimat(item))
    v = vorbelegung(start)
    code = p.get("usage_class") or (v and v["code"])        # ohne eigene Wahl die vorausgewählte Startklasse
    if not code:
        raise Abgelehnt(NUTZUNG_FEHLT)
    r = stand(item, produkt, extra=(tag, code), ersetzt=p["corrects_inspection_id"], start=start)
    spalten = {"usage_class": code, "usage_from": None, "usage_days": None, "usage_years": None,
               "usage_consumed": None, "lifetime_consumed": None, "retire_by_calc": None, "retire_by_reason": None}
    if r.get("fehlt"):
        return {"spalten": spalten, "ende": item["retire_by_manual"]}
    z = r["verlauf"][-1]
    ende = wirksam(r["rechnung"], item["retire_by_manual"])
    spalten.update({"usage_from": z["von"], "usage_days": z["tage"], "usage_years": z["jahre"],
                    "usage_consumed": z["anteil"], "lifetime_consumed": r["verbraucht_stand"], "retire_by_calc": ende,
                    "retire_by_reason": maszgeblich(r, item["retire_by_manual"])})
    return {"spalten": spalten, "ende": ende}


def wahl_pruefen(code, produkt):
    """Eine Angabe im Entwurf: ein aktiver Code oder leer (None)."""
    if code in (None, ""):
        return None
    if not hat_lebensdauer(produkt):
        raise Abgelehnt(KEIN_FELD, 409)
    aktiv = {k["code"] for k in klassen(nur_aktiv=True)}
    if not isinstance(code, str) or code not in aktiv:
        raise Abgelehnt("„Nutzung seit der letzten Prüfung“ ist keine der wählbaren Klassen.")
    return code


def protokoll_text(p):
    """(Nutzung, Lebensdauer) als Zeilen des Prüfprotokolls aus den gespeicherten Spalten der Prüfung – (None, None) für
    eine Prüfung ohne Angabe (vor Schritt 41 oder Metall)."""
    if not p.get("usage_class"):
        return None, None
    nutzung = label(p["usage_class"])
    if p.get("usage_from"):
        nutzung += (f" · {_fmt(p['usage_from'])}–{_fmt(p['inspected_on'])} ({p['usage_days']} Tage) · "
                    f"{_prozent_text(p['usage_consumed'])}")
    if not p.get("retire_by_calc"):
        return nutzung, (f"{HERSTELLUNG_FEHLT} – keine Rechnung" if not p.get("usage_from") else None)
    lebensdauer = (f"{_prozent_text(p['lifetime_consumed'])} verbraucht · voraussichtlich ablegereif am "
                   f"{_fmt(p['retire_by_calc'])} (maßgeblich: {GRENZE_KURZ.get(p.get('retire_by_reason'), '')})")
    return nutzung, lebensdauer


GRENZE_KURZ = {"nutzung": "Nutzung", "hersteller": "Herstellerangabe", "hand": "von Hand vorgezogen"}


def _prozent_text(x):
    return (f"{100 * (x or 0):.1f}".replace(".", ",") + " %") if x is not None else ""


# --- Plattform-Verwaltung: Wertetabelle, Neuberechnung, Vorschau ------------------------------------------------------

def darf_aendern(user=None):
    from ...auth import is_admin
    return bool(is_admin(user))


def tabelle_lesen(d):
    """Jahre und „aktiv“ je Code aus {klassen: [{code, jahre, aktiv}]} – {code: (jahre, aktiv)}; „nicht bekannt“ bleibt
    aktiv."""
    roh = d.get("klassen")
    if not isinstance(roh, list) or len(roh) > 20:
        raise Abgelehnt("„klassen“ muss eine Liste der Nutzungsklassen sein.")
    bekannt = {k["code"]: k for k in klassen()}
    out = {}
    for x in roh:
        if not isinstance(x, dict) or x.get("code") not in bekannt:
            raise Abgelehnt("Unbekannte Nutzungsklasse.")
        jahre = ganzzahl(x.get("jahre"), f"Jahre „{bekannt[x['code']]['label']}“", 1, 50)
        if jahre is None:
            raise Abgelehnt(f"„Jahre {bekannt[x['code']]['label']}“ fehlt.")
        aktiv = wahr(x, "aktiv", "aktiv") if "aktiv" in x else bekannt[x["code"]]["aktiv"]
        if x["code"] == UNBEKANNT and not aktiv:
            raise Abgelehnt("„nicht bekannt“ bleibt immer wählbar – mit ihr rechnet jede Zeit ohne Angabe.")
        out[x["code"]] = (jahre, aktiv)
    return out


def tabelle_aendern(d):
    """Wertetabelle speichern und gleich neu rechnen (in einer Transaktion) – Journal je geänderter Klasse (Entität
    „usage_class“, Kennung = Position). Festgeschriebene Prüfungen behalten ihre Werte. {geaendert, artikel}."""
    from . import journal
    neu = tabelle_lesen(d)
    with db.transaction(sofort=True):
        geaendert = 0
        for k in klassen():
            if k["code"] not in neu:
                continue
            jahre, aktiv = neu[k["code"]]
            if (jahre, aktiv) == (k["jahre"], k["aktiv"]):
                continue
            db.execute("UPDATE mat_usage_class SET lifetime_years = ?, active = ?, updated_at = ? WHERE code = ?",
                       (jahre, int(aktiv), db.now(), k["code"]))
            journal.eintragen("usage_class", k["position"], "geaendert",
                              {"code": k["code"], "lifetime_years": k["jahre"], "active": int(k["aktiv"])},
                              {"code": k["code"], "lifetime_years": jahre, "active": int(aktiv)})
            geaendert += 1
        _vergessen()
        artikel = alle_nachziehen(GRUND_TABELLE) if geaendert else 0
    return {"geaendert": geaendert, "artikel": artikel}


def neu_berechnen():
    """„Lebensdauer neu berechnen“: alle Artikel mit Lebensdauer nach der heutigen Tabelle (Journal am Eintrag „usage_class“
    0). {artikel}."""
    from . import journal
    with db.transaction(sofort=True):
        _vergessen()
        n = alle_nachziehen(GRUND_NEU)
        journal.eintragen("usage_class", 0, "neu_berechnet", None, {"artikel": n})
    return {"artikel": n}


def _zaehlen(items, jahre=None, annahme=None):
    """Zählung für die Vorschauen: {mit_lebensdauer, sonstiges, erreicht_jetzt, erreicht_danach, in_90_tagen_jetzt,
    in_90_tagen_danach, ohne_herstellung, ohne_startklasse} über die Artikel (nicht ausgesondert). „jetzt“ ist das
    gespeicherte retire_by, „danach“ die Rechnung mit der gedachten Tabelle bzw. Startklasse. Gezählt wird wie Status und
    Erinnerung: nur freie Artikel."""
    from . import bestand
    h = _heute().isoformat()
    in90 = (_heute() + timedelta(days=90)).isoformat()
    z = dict.fromkeys(("artikel", "mit_lebensdauer", "sonstiges", "erreicht_jetzt", "erreicht_danach",
                       "in_90_tagen_jetzt", "in_90_tagen_danach", "ohne_herstellung", "ohne_startklasse"), 0)
    produkte = {}
    for i in items:
        if i["lock_state"] == "ausgesondert":
            continue
        z["artikel"] += 1
        if i["product_id"] not in produkte:
            produkte[i["product_id"]] = _produkt(i)
        p = produkte[i["product_id"]]
        if not hat_lebensdauer(p):
            continue
        z["mit_lebensdauer"] += 1
        if p["material_kind"] == "sonstiges":
            z["sonstiges"] += 1
        start = startklasse(bestand.heimat(i), annahme) if annahme else _HEIMAT
        ende, _, r = _neu(i, p, jahre=jahre, start=start)
        if r.get("fehlt"):
            z["ohne_herstellung"] += 1
        elif not r["startklasse"] or r["startklasse"].get("vorgabe"):
            z["ohne_startklasse"] += 1
        if i["lock_state"] != "frei":
            continue
        for wann, wert in (("jetzt", i["retire_by"]), ("danach", ende)):
            if wert and wert <= h:
                z[f"erreicht_{wann}"] += 1
            elif wert and wert <= in90:
                z[f"in_90_tagen_{wann}"] += 1
    return z


def startklasse_vorschau(fid, code):
    """Vorschau im Ordnerdialog: die Artikel mit Heimat im Zweig von fid – jetzt und „mit dieser Startklasse“ (code oder
    None = wie darüber). Die Route prüft „verwalten“ am Ordner."""
    from . import bestand
    if code not in (None, ""):
        if code not in {k["code"] for k in klassen()}:
            raise Abgelehnt("Unbekannte Nutzungsklasse.")
    else:
        code = None
    bedingung, args = bestand.heimat_im_zweig(fid)
    items = db.query(f"SELECT i.* FROM mat_item i WHERE {bedingung}", args)
    out = _zaehlen(items, annahme=(fid, code))
    o = db.query("SELECT parent_id FROM mat_folder WHERE id = ?", (fid,), one=True)
    darueber = startklasse(o["parent_id"] if o else None)
    out["darueber"] = {"code": darueber["code"], "label": darueber["label"], "ordner": darueber["ordner"]}
    return out


def vorschau(d=None):
    """Gesamtvorschau der Seite „Lebensdauer nach Nutzung“: je Gliederung der obersten Ebene (echte und DEMO getrennt)
    und gesamt – mit der heutigen oder einer gedachten Wertetabelle (d: {klassen: …} wie tabelle_aendern)."""
    from . import bestand
    jahre = None
    if d and d.get("klassen") is not None:
        jahre = jahre_tabelle().copy()
        jahre.update({c: j for c, (j, _) in tabelle_lesen(d).items()})
    wurzeln = db.query("SELECT id, name, demo FROM mat_folder WHERE parent_id IS NULL AND system_kind IS NULL "
                       "ORDER BY demo, name COLLATE NOCASE")
    out, gesamt = [], None
    for w in wurzeln:
        bedingung, args = bestand.heimat_im_zweig(w["id"])
        z = _zaehlen(db.query(f"SELECT i.* FROM mat_item i WHERE {bedingung}", args), jahre=jahre)
        out.append(dict(z, id=w["id"], name=w["name"], demo=bool(w["demo"])))
        gesamt = z if gesamt is None else {k: gesamt[k] + z[k] for k in z}
    return {"gliederungen": out, "gesamt": gesamt or _zaehlen([])}


def seite_json(user=None):
    """Die Seite „Lebensdauer nach Nutzung“: Tabelle, Recht und Vorschau."""
    return {"klassen": klassen(), "darf_aendern": darf_aendern(user), "vorschau": vorschau(),
            "hilfe": HILFE}
