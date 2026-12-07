"""Prüfungen: Entwurf (zugleich Reservierung), Befunde je Prüfpunkt, Anhänge, Abschluss; Sperre ohne
Prüfung, Freiprüfung und Aussonderung.

Ablauf: Ein Prüfer startet die Prüfung eines Artikels – jederzeit, nicht erst wenn sie fällig ist. Es
entsteht ein Entwurf mit einer Kopie der Prüfpunkte des passenden Formulars (aktives spezifisches des
Produkts, sonst aktives generisches der Kategorie), jeder mit seinem Sollwert vorbelegt: Der Prüfer
ändert nur Abweichungen. Der Entwurf ist die Reservierung – höchstens einer je Artikel (eindeutiger
Index), die anderen sehen „in Prüfung bei …“. Eine liegen gebliebene Reservierung hebt der
Materialwart auf. Die erste Prüfung eines Artikels ist immer die Eingangsprüfung; bis sie
abgeschlossen ist, steht er auf „neu“.

Abschließen heißt Festschreiben (Lieferung 3): Es setzt Ergebnis, Sperrzustand und Fälligkeit und erzeugt in
derselben Transaktion das Prüfprotokoll als PDF mit Unterschrift, Anmeldung, Zeitpunkt und Prüfsumme
(protokoll.py). Danach ist die Prüfung unveränderlich – auch die Datenbank weist jede Änderung ab
(Trigger, models.py). Eine Korrektur ist eine Berichtigung: ein neuer Entwurf mit allen Befunden, Fotos und
Anhängen, demselben Prüftag und Verweis auf das Original, das unverändert bleibt. Regeln beim Abschluss:
  - Jeder Pflichtpunkt hat einen Wert oder ist „nicht zutreffend“; jeder Mangel hat ein Foto und eine Bemerkung.
  - Nutzung seit der letzten Prüfung (Schritt 41, lebensdauer.py): Pflicht bei jedem Artikel, dessen Produkt eine
    Lebensdauer hat (textil und „sonstiges“ mit Lebensdauer), in jeder Prüfart außer der Aussonderung – auch in der
    Eingangsprüfung und im Durchgang; sie steht als Systemfeld im Kopf (kopf_setzen), nicht als Prüfpunkt. Das
    Festschreiben speichert Angabe und Rechenstand an der Prüfung und rechnet das Lebensende neu (lebensdauer.nachziehen).
  - Ein erreichtes Lebensende schließt „einsatzbereit“ aus – gemessen am NEUEN Lebensende mit der gewählten Nutzung
    (liegt es am Prüftag oder davor); bei Metall entscheidet allein der Befund.
    Bei einem Mangel wählt der Prüfer das Ergebnis selbst – die Marke „kritisch“ an Prüfpunkten mit ihrer Sperre ist
    am 03.11.2026 entfallen (Entscheidung des Nutzers); die Spalte is_critical am Prüfpunkt fiel mit Schritt 37, die
    Befundzeilen festgeschriebener Prüfungen behalten ihre Kopie (gelesen wird sie nicht mehr).
  - „instandsetzen“ und „aussondern empfohlen“ ohne Mangel brauchen einen Grund.
  - Die nächste Fälligkeit (nur bei „einsatzbereit“) ist Prüftag + wirksames Intervall und lässt sich
    nur vorziehen.
  - „instandsetzen“ sperrt: Der Artikel wandert in „Gesperrt“ seiner Gliederung, der Herkunftsordner
    bleibt gemerkt. „einsatzbereit“ an einem gesperrten Artikel ist die Freiprüfung – sie bringt ihn
    zurück in den Herkunftsordner.
  - Prüfer sondern nicht aus (Wunsch vom 25.10.2026, Schritt 28): „aussondern empfohlen“ sperrt wie „instandsetzen“;
    die Empfehlung steht im Prüfprotokoll und am Artikel (aussonderung_empfohlen). Aussondern (eigener Vorgang mit
    eigenem Aussonderungsprotokoll) darf nur der Materialwart (Recht „verwalten“) – und nur, wenn die letzte Prüfung
    „instandsetzen“ oder „aussondern empfohlen“ ergab (aussondern_moeglich; Bedingung E2). Allein ein verloren
    gemeldeter Artikel lässt sich ohne Prüfung aussondern. Bis Schritt 28 war „aussondern“ ein Prüfergebnis, das
    zugleich aussonderte – solche Prüfungen bleiben, wie sie sind („aussondern (ausgesondert)“).
  - Festschreiben verlangt eine Urkundennummer und eine im Profil hinterlegte Unterschrift; Unterschrifts-
    felder des Formulars sind wie andere Pflichtpunkte zu füllen.
  - Gemeldete Mängel (Phase 3 · L1, mangel.py): „einsatzbereit“ geht bei offenen Meldungen nur, wenn der Prüfer jede
    einzeln als geprüft abgehakt hat (maengel_gesehen) – dann erledigt die Freiprüfung sie; eine Berichtigung gibt bei
    offener Meldung nie frei. Die Aussonderung erledigt sie ebenso, „instandsetzen“ nicht.
  - Bestandteil-Liste des Produkts (Schritt 25): je Position eine Zeile „… vorhanden“ (stueckliste.pruefzeilen) – was
    fehlt, ist ein Mangel; Seriennummern der Bestandteile trägt der Prüfer dort ein (teilnummern).
  - Optionale Punkte der Arten Ja/Nein, Text, Zahl und Datum (pflicht = false, Wünsche vom 05.11.2026) nehmen nur ihre
    Antwort auf: Befund immer „in Ordnung“ (auch „Nein“ gegen das Soll ist kein Mangel), kein „nicht zutreffend“, keine
    neue Bemerkung, kein Foto (nur_antwort); das Protokoll nennt als Befund „optional“. Was ein älterer Entwurf (oder die
    Berichtigung einer älteren Prüfung) dort noch als Mangel oder „nicht zutreffend“ trägt, wird beim Festschreiben
    „in Ordnung“ (_nur_antwort_angleichen); festgeschriebene Prüfungen bleiben, wie sie sind. Foto, Unterschrift und
    Länge sind ihr Feld selbst und bleiben wie Pflichtpunkte.

Wer handelt, kommt als „pruefer“-dict herein ({id, name, urkunde, unterschrift, login}) – aus dem
angemeldeten Konto (pruefer_aus) oder, für die Demodaten auf der Kommandozeile, von Hand."""
import json
from datetime import date

from flask import has_request_context

from ... import db
from ...images import delete_photo_files
from ..models import (ANHANGARTEN, AUSSONDERUNGSGRUENDE, BEFUNDE, ERGEBNISSE, PRUEFARTEN, SERIE_MAX, SPERRGRUENDE,
                      SPERRGRUENDE_ALT, WAEHLBARE_ERGEBNISSE)
from . import OHNE_NAMEN, Abgelehnt, auswahl, datum, erster_tag, heute, laenge, laenge_text, text, wahr
from . import anhang as anh
from . import bestand, journal, katalog, lebensdauer, protokoll, rechte
from . import status as st
from . import unterschrift as us
from .interval import plus_monate, wirksam

BEFUND_TEXT = {"ok": "in Ordnung", "mangel": "Mangel", "nicht_zutreffend": "nicht zutreffend"}
NUR_ANTWORT = "Ein optionaler Prüfpunkt nimmt nur seine Antwort auf – ohne Mangel, „nicht zutreffend“, Bemerkung und Foto."
NUR_ANTWORT_ARTEN = ("yesno", "text", "number", "date")
ABGESCHLOSSEN = ("Die Prüfung ist festgeschrieben und lässt sich nicht mehr ändern – eine Korrektur geht nur als "
                 "Berichtigung.")
# Sperre ohne Prüfung mit einem Grund, den es seit 01.11.2026 nur noch über „Mangel melden“ gibt.
SPERRE_ALT_GRUND = ("Beschädigung und Sturzbelastung meldest du über „Mangel melden“ – mit Beschreibung und Fotos. "
                    "Ohne Prüfung sperrt ein Prüfer nur noch bei Verlust („Verlust melden“) oder Rückruf.")
URKUNDE_FEHLT = ("Prüfen dürfen nur Prüfer mit Urkundennummer – das Häkchen „Prüfer“ setzt die Plattform-Verwaltung "
                 "in der Leitstelle, die Urkundennummer trägt der Prüfer selbst im Profil ein.")
# Aussondern nur durch den Materialwart (Schritt 28, Wunsch vom 25.10.2026).
NICHT_AUSSONDERN = ("Prüfer sondern nicht mehr aus – bitte „aussondern empfohlen“ wählen: Das sperrt den Artikel, "
                    "aussondern kann danach der Materialwart.")
AUSSONDERN_OHNE_PRUEFUNG = ("Aussondern geht erst, wenn ein Prüfer den Artikel seit der Sperre geprüft hat – mit "
                            "„instandsetzen“ oder „aussondern empfohlen“. Ohne Prüfung lässt sich nur ein verloren "
                            "gemeldeter Artikel aussondern.")
AUSSONDERN_NUR_GESPERRT = ("Aussondern lassen sich nur gesperrte Artikel – zuerst prüft ein Prüfer (Ergebnis "
                           "„instandsetzen“ oder „aussondern empfohlen“) oder meldet ihn verloren.")
# Artikellänge (Schritt 20, nach der Prüfung vom 22.10.2026): Längenpunkt ohne vorgesehene Länge; Länge während der
# Prüfung geändert.
KEINE_LAENGE_PUNKT = ("Für Artikel dieser Kategorie ist keine Länge vorgesehen – der Prüfpunkt ist „nicht zutreffend“ "
                      "(das Häkchen „Artikel haben eine Länge“ setzt die Material-Verwaltung an der Kategorie).")
LAENGE_GEAENDERT = ("Die Länge am Artikel wurde während der Prüfung auf {laenge} geändert – bitte den Messwert "
                    "bestätigen (der Prüfpunkt zeigt jetzt die neue Länge).")
UNTERSCHRIFT_FEHLT = ("Zum Festschreiben fehlt deine Unterschrift – bitte im Profil hinterlegen "
                      "oder direkt hier unterschreiben.")
# Seriennummern der Bestandteile (Schritt 25, Nachbesserung nach den Prüfungen vom 25.10.2026).
TEIL_POSITION_WEG = ("Die Bestandteil-Liste des Produkts hat sich seit Beginn der Prüfung geändert – diese Position gibt es "
                     "so nicht mehr; ihre Seriennummer lässt sich hier nicht mehr eintragen.")
TEILNUMMER_GEAENDERT = ("Die Seriennummer am Artikel wurde während der Prüfung geändert ({stellen}) – bitte deine Eingabe "
                        "prüfen (das Feld zeigt jetzt „bisher“ mit dem neuen Stand) und erneut abschließen.")


def pruefer_aus(user):
    """Der Prüfer aus dem angemeldeten Konto – mit Unterschrift und Anmeldung fürs Festschreiben. Er steht mit Namen da,
    nie mit der E-Mail (ohne Namen gibt es keinen Modulzugang; für den theoretischen Rest der Platzhalter)."""
    from .rechte import ist_pruefer, urkunde_saeubern
    return {"id": user["id"], "name": (user["name"] or "").strip() or OHNE_NAMEN,
            "urkunde": urkunde_saeubern(user["urkundennummer"] or "") if ist_pruefer(user) else "",
            "unterschrift": user.get("signature_png") or None, "login": user["email"]}


def _tag(d):
    return d.isoformat() if isinstance(d, date) else d


def _fmt(iso):
    """'2026-10-17' → '17.10.2026' für Meldungen."""
    try:
        return date.fromisoformat(iso[:10]).strftime("%d.%m.%Y")
    except (TypeError, ValueError):
        return iso or ""


# --- Lesen --------------------------------------------------------------------------------------------

def pruefung(pid):
    p = db.query("SELECT * FROM mat_inspection WHERE id = ?", (pid,), one=True)
    if not p:
        raise Abgelehnt("Prüfung nicht gefunden.", 404)
    return p


def offener_entwurf(iid):
    return db.query("SELECT * FROM mat_inspection WHERE item_id = ? AND completed_at IS NULL", (iid,), one=True)


def befunde(pid):
    return db.query("SELECT * FROM mat_inspection_result WHERE inspection_id = ? ORDER BY position, id", (pid,))


def anhaenge(pid):
    return db.query("SELECT * FROM mat_inspection_attachment WHERE inspection_id = ? ORDER BY id", (pid,))


def reserviert_text(entwurf):
    return f"In Prüfung bei {entwurf['inspector_name'] or 'unbekannt'} seit {_fmt(entwurf['created_at'])}."


def arten_fuer(item):
    """(wählbare Prüfarten, Vorschlag). Ohne abgeschlossene Prüfung gibt es nur die Eingangsprüfung."""
    if not item.get("last_inspected_on"):
        return ["eingang"], "eingang"
    arten = ["periodisch", "ausserplanmaessig", "reparatur"]
    if item["lock_state"] in ("gesperrt", "verloren"):
        # Nach einer Mangelmeldung, die noch kein Prüfer angesehen hat, ist die Freiprüfung außerplanmäßig – erst nach
        # „instandsetzen“ wieder eine Prüfung nach Reparatur.
        from . import mangel
        return arten, ("ausserplanmaessig" if mangel.ungeprueft(item["id"]) else "reparatur")
    from . import durchgang
    if st.status(item) in ("ueberfaellig", "bald_faellig") or durchgang.offene_runde_fuer(item["id"]):
        return arten, "periodisch"
    return arten, "ausserplanmaessig"


def _lebensdauer(item, produkt, tag):
    """Das Lebensende vor dieser Prüfung (Hinweis im Formular) – nur mit Lebensdauer am Produkt."""
    if not lebensdauer.hat_lebensdauer(produkt) or not item["retire_by"]:
        return None
    rest = (date.fromisoformat(item["retire_by"]) - date.fromisoformat(tag)).days
    return {"ende": item["retire_by"], "rest_tage": rest, "erreicht": rest <= 0}


def _serien(r):
    """Die Seriennummern einer Prüfzeile „… vorhanden“ einer Bestandteil-Liste (Schritt 25): je Stück {alt, neu} – leer
    an allen anderen Zeilen (auch an Datenbanken vor Schritt 25, deren Zeilen die Spalte nicht haben)."""
    roh = r.get("component_serials")
    return json.loads(roh) if r.get("component_id") and roh else []


def punktname(r):
    """Der Prüfpunkt in Meldungen („Noch ohne Befund: …“, „„…“ ist kein Datum“): in einer Zeile – seit dem 04.11.2026
    darf sein Text Absätze haben (katalog.punkt_text)."""
    return " ".join((r["checklist_text"] or "").split())


def befund_json(r):
    from .stueckliste import BESTANDTEIL_GRUPPE, SET_GRUPPE
    foto = None
    if r["photo"]:
        foto = {"web": katalog.bild_url(r["photo"]), "vorschau": katalog.bild_url(r["photo"], "thumb"),
                "original": katalog.bild_url(r["photo"], "orig")}
    return {"id": r["id"], "position": r["position"], "gruppe": r["group_name"], "untergruppe": r["untergruppe"],
            "text": r["checklist_text"],
            "art": r["editor"], "pflicht": bool(r["mandatory"]), "soll": r["expected_value"],
            "befund": r["finding"], "wert": r["value"], "notiz": r["note"],
            "foto": foto, "unterschrift": us.daten_uri(r.get("signature_png")),
            # Zeile „… vorhanden“ eines Bestandteils (Bestandteil-Liste; SET_GRUPPE: Set-Prüfung vor Schritt 26) – die
            # Oberfläche zeigt „vorhanden/fehlt“; ein Formular darf selbst eine Gruppe „Bestandteile“ haben, deshalb ohne
            # Formularpunkt.
            "bestandteil": r["checklist_item_id"] is None and r["group_name"] in (SET_GRUPPE, BESTANDTEIL_GRUPPE),
            "nummern": [{"stueck": n, "alt": x.get("alt") or "", "neu": x.get("neu"),
                         "wert": x["neu"] if x.get("neu") is not None else (x.get("alt") or "")}
                        for n, x in enumerate(_serien(r), start=1)]}


def anhang_json(a):
    return {"id": a["id"], "art": a["kind"], "art_text": ANHANGARTEN.get(a["kind"], a["kind"]), "titel": a["title"],
            "datei": f"/media/material/anhang/{a['file_path']}", "seiten": a["pages"], "sha256": a["sha256"],
            "im_protokoll": bool(a["in_pdf"]), "von": a["uploaded_by_name"], "am": a["uploaded_at"]}


def kurz_json(p):
    """Eine Zeile für Listen (Lebenslauf, offene Prüfungen)."""
    return {"id": p["id"], "item_id": p["item_id"], "round_id": p["round_id"], "art": p["kind"],
            "art_text": PRUEFARTEN.get(p["kind"], p["kind"]), "datum": p["inspected_on"],
            "pruefer": p["inspector_name"], "pruefer_id": p["inspector_user_id"], "urkunde": p["inspector_certificate"],
            "ergebnis": p["result"], "ergebnis_text": ERGEBNISSE.get(p["result"], "") if p["result"] else "",
            "grund": p["reason"], "bemerkung": p["remarks"], "naechste": p["next_due_on"],
            "entwurf": p["completed_at"] is None, "abgeschlossen_am": p["completed_at"], "begonnen_am": p["created_at"],
            "basis_id": p["basis_inspection_id"],
            "protokoll": protokoll.protokoll_json(p, f"/materialablage/pruefung/{p['id']}/pdf"),
            "berichtigt": _verweis(p["corrects_inspection_id"]),
            "berichtigt_durch": _berichtigung_von(p["id"]) if p["completed_at"] else None}


def _verweis(pid):
    """Kurzangaben zu einer anderen Prüfung (Original einer Berichtigung)."""
    if not pid:
        return None
    r = db.query("SELECT id, protocol_id, inspected_on FROM mat_inspection WHERE id = ?", (pid,), one=True)
    return {"id": r["id"], "protokoll_id": r["protocol_id"], "datum": r["inspected_on"]} if r else None


def _berichtigung_von(pid):
    r = db.query("SELECT id, protocol_id, completed_at, inspector_name FROM mat_inspection WHERE corrects_inspection_id = ?",
                 (pid,), one=True)
    if not r:
        return None
    return {"id": r["id"], "protokoll_id": r["protocol_id"], "entwurf": r["completed_at"] is None,
            "pruefer": r["inspector_name"]}


def pruefung_json(p, pruefer_id=None):
    """Eine Prüfung mit „darf“ an der Heimat ihres Artikels; der Durchgang einheitlich wie am Artikel."""
    item = bestand.artikel(p["item_id"])
    produkt = katalog.produkt(item["product_id"])
    out = kurz_json(p)
    out["darf"] = rechte.rechte_artikel(item)
    out["eigen"] = bool(pruefer_id) and p["inspector_user_id"] == pruefer_id
    out["artikel"] = bestand.artikel_kurz(item)
    out["artikel"]["pfad"] = bestand.pfad(item["folder_id"])
    out["artikel"]["origin_folder_id"] = item["origin_folder_id"]
    out["produkt"] = {"id": produkt["id"], "name": katalog.produktname(produkt), "manufacturer": produkt["manufacturer"],
                      "model": produkt["model"], "description": produkt["description"],
                      "article_no": produkt["article_no"], "norm": produkt["norm"],
                      "material_kind": produkt["material_kind"], "demo": bool(produkt["demo"])}
    out["formular"] = None
    if p["form_id"]:
        f = db.query("SELECT id, version, title FROM mat_form WHERE id = ?", (p["form_id"],), one=True)
        out["formular"] = {"id": p["form_id"], "version": p["form_version"], "titel": f["title"] if f else ""}
    punkte = befunde(p["id"])
    out["punkte"] = [befund_json(r) for r in punkte]
    if out["entwurf"]:
        # Seriennummern der Bestandteile: im Entwurf einer Prüfung „alt“ wie am Artikel heute (ein Antrag kann sie
        # inzwischen geändert haben) – beim Festschreiben gilt ohnehin der Stand dann (_teilnummern_uebernehmen; hat sich
        # eine Nummer seit dem Eintrag geändert, fragt abschliessen nach). Eine Berichtigung zeigt die Werte des
        # Originals und dazu „artikel“, den Stand am Artikel heute.
        from . import teilnummern
        jetzt = teilnummern.nummern(item["id"])
        for x, r in zip(out["punkte"], punkte):
            for n in x["nummern"]:
                heute_ = jetzt.get((r["component_id"], n["stueck"]), "")
                if p["corrects_inspection_id"]:
                    n["artikel"] = heute_
                    continue
                n["alt"] = heute_
                n["wert"] = n["neu"] if n["neu"] is not None else n["alt"]
    out["anhaenge"] = [anhang_json(a) for a in anhaenge(p["id"])]
    from . import durchgang
    out["durchgang"] = durchgang.verweis(p["round_id"]) if p["round_id"] else None
    out["dokumente"] = json.loads(p["documents_json"] or "[]")
    out["unterschrift"] = us.daten_uri(p["signature_png"])
    out["grund_berichtigung"] = p["correction_reason"]
    # Länge des Artikels (Schritt 20): die gespeicherte und ob die Kategorie eine vorsieht – für den Längenpunkt.
    out["laenge"] = {"wert": item["length_m"], "text": laenge_text(item["length_m"]),
                     "moeglich": katalog.laenge_wirksam(produkt["category_id"])}
    if not out["entwurf"]:
        out["berichtigbar"] = berichtigbar(p, item)
    tag = p["inspected_on"] if out["entwurf"] and p["corrects_inspection_id"] else (
        heute().isoformat() if out["entwurf"] else p["inspected_on"])
    if out["entwurf"]:
        out["prueftag"] = tag            # der Tag, den Festschreiben jetzt setzen würde (deutsche Zeit)
        # Das gewählte Ergebnis und die „Nächste Prüfung“ (Schritt 42); der Grund steht in „grund“.
        out["entwurf_ergebnis"] = p["draft_result"]
        out["entwurf_naechste"] = p["draft_next_due_on"]
    out["lebensdauer"] = _lebensdauer(item, produkt, tag)
    if not out["entwurf"]:
        out["nutzung"] = lebensdauer.formular_json(p, item, produkt)
    if out["entwurf"]:
        # Gesperrte liegen in „Gesperrt“; ihr Intervall kommt aus der Heimat, in die die Freiprüfung sie zurückbringt.
        iv = wirksam(produkt, bestand.heimat(item), item["interval_months"])
        out["intervall"] = iv
        out["vorschlag_naechste"] = plus_monate(date.fromisoformat(tag), iv["monate"]).isoformat() if iv["monate"] else None
        # Nutzung seit der letzten Prüfung (Schritt 41): Feld, Zeitraum und Vorschau je Klasse. Gesperrt ist
        # „einsatzbereit“, wenn das Lebensende mit der gewählten Nutzung am Prüftag erreicht ist – ohne Wahl, wenn es das
        # mit jeder Klasse wäre (etwa ein von Hand vorgezogenes); die Oberfläche rechnet es bei jeder Wahl aus der Vorschau.
        out["nutzung"] = lebensdauer.formular_json(p, item, produkt, out["vorschlag_naechste"])
        gruende = []
        vorschau = (out["nutzung"] or {}).get("vorschau") or {}
        wahl = vorschau.get((out["nutzung"] or {}).get("wahl"))
        if wahl and wahl["erreicht"] or (not wahl and vorschau and all(v["erreicht"] for v in vorschau.values())):
            gruende.append(f"Lebensende erreicht am {_fmt((wahl or next(iter(vorschau.values())))['ende'])}")
        elif not vorschau and out["lebensdauer"] and out["lebensdauer"]["erreicht"]:
            gruende.append(f"Lebensende erreicht am {_fmt(out['lebensdauer']['ende'])}")
        out["einsatzbereit_gesperrt"] = gruende
        out["freipruefung"] = item["lock_state"] in ("gesperrt", "verloren")
        out["arten"] = arten_fuer(item)[0]
        # Offene Mangelmeldungen – die Grundlage der Häkchen im Festschreib-Dialog; Text, Fotos und Melder nur für Prüfer
        # und Materialwart (mangel.darf_inhalt) und die eigene Meldung.
        from . import mangel
        out["maengel"] = mangel.offene_json(item, mangel.darf_inhalt(item))
    return out


def fuer_artikel(iid):
    """Alle Prüfungen und Aussonderungen eines Artikels, neueste zuerst – der Prüfteil des Lebenslaufs."""
    rows = db.query("SELECT * FROM mat_inspection WHERE item_id = ? "
                    "ORDER BY completed_at IS NOT NULL, inspected_on DESC, id DESC", (iid,))
    return [kurz_json(r) for r in rows]


def entwuerfe(pruefer_id=None):
    """Offene Prüfungen (Reservierungen) mit Artikel – die eigenen zuerst, dann die ältesten; nur zu Artikeln, die das
    Konto sieht."""
    offen = db.query(f"SELECT x.* FROM mat_inspection x JOIN mat_item i ON i.id = x.item_id WHERE x.completed_at IS NULL "
                     f"AND {rechte.artikel_filter('i')} ORDER BY (x.inspector_user_id IS ?) DESC, x.created_at",
                     (pruefer_id or -1,))
    if not offen:
        return []
    ids = [x["item_id"] for x in offen]
    artikel = {r["id"]: r for r in db.query(bestand.ARTIKEL_LISTE_SQL + f"WHERE i.id IN ({','.join('?' * len(ids))})",
                                            ids)}
    out = []
    for x in offen:
        k = kurz_json(x)
        k["eigen"] = bool(pruefer_id) and x["inspector_user_id"] == pruefer_id
        k["artikel"] = bestand.artikel_kurz(artikel[x["item_id"]])
        k["artikel"]["pfad"] = bestand._pfad_text(artikel[x["item_id"]]["folder_id"])
        out.append(k)
    return out


# --- Entwurf ------------------------------------------------------------------------------------------

def _vorbelegung(punkt, item=None, laenge_moeglich=False):
    """(Befund, Wert, Soll) eines frischen Prüfpunkts: Befund „in Ordnung“ und der Sollwert, denn das ist der
    Normalfall. Bei Text und Zahl ist das Soll seit Lieferung 1 ein Hinweis („max. 22 mm“) – den
    übernimmt kein Wert, er steht nur als Platzhalter im Feld. Einzig ein Soll, das selbst eine Zahl ist,
    gilt bei Zahlpunkten als Sollwert. Ein Längenpunkt (Schritt 20) bekommt als Soll und Wert die Länge des Artikels
    („57,5“; leer, wenn er keine hat); sieht die Kategorie keine Länge vor, ist er „nicht zutreffend“."""
    soll = punkt["expected_value"]
    if punkt["editor"] == "yesno":
        return "ok", soll, soll
    if punkt["editor"] == "number" and _ist_zahl(soll):
        return "ok", soll.strip(), soll
    if punkt["editor"] == "laenge":
        if not laenge_moeglich:
            return "nicht_zutreffend", "", ""
        jetzt = laenge_text(item["length_m"] if item else None, einheit=False)
        return "ok", jetzt, jetzt
    return "ok", "", soll


def _ist_zahl(s):
    s = (s or "").strip().replace(" ", "").replace(",", ".")
    try:
        float(s)
        return bool(s)
    except ValueError:
        return False


def starten(iid, pruefer, art=None, durchgang_id=None):
    """Entwurf anlegen – oder den eigenen offenen zurückgeben. Liefert (Prüfungs-ID, neu angelegt?)."""
    from . import durchgang
    if not pruefer.get("urkunde"):
        raise Abgelehnt(URKUNDE_FEHLT, 403)
    with db.transaction(sofort=True):
        item = bestand.artikel(iid)
        if item["lock_state"] == "ausgesondert":
            raise Abgelehnt("Ein ausgesonderter Artikel wird nicht mehr geprüft.", 409)
        if durchgang_id:
            # Ein fremder oder unbekannter Durchgang antwortet 404 – auch wenn es schon einen eigenen Entwurf gibt.
            durchgang.runde_des_artikels(durchgang_id, iid)
        offen = offener_entwurf(iid)
        if offen:
            if _eigen(offen, pruefer):
                return offen["id"], False
            raise Abgelehnt(reserviert_text(offen) + " Eine liegen gebliebene Reservierung hebt der Materialwart auf.",
                            409)
        arten, vorschlag = arten_fuer(item)
        art = art or vorschlag
        if art not in arten:
            if arten == ["eingang"]:
                raise Abgelehnt("Die erste Prüfung eines Artikels ist die Eingangsprüfung.")
            raise Abgelehnt(f"Prüfart „{art}“ ist hier nicht wählbar ({', '.join(PRUEFARTEN[a] for a in arten)}).")
        formular = katalog.formular_fuer_produkt(item["product_id"])
        if not formular:
            raise Abgelehnt("Für dieses Produkt gilt kein Prüfformular – weder ihm zugewiesen noch als Standard seiner "
                            "Kategorie. Die Material-Verwaltung legt es unter „Prüfformulare“ fest.", 409)
        punkte = katalog.punkte(formular["id"])
        # Die erste Prüfung friert die Version ein: Was ihr Bearbeiter zuletzt gespeichert hat und das Journal noch nicht
        # nennt (automatisches Speichern, ein Eintrag je zehn Minuten), trägt es jetzt in seinem Namen nach.
        if not katalog.ist_benutzt(formular["id"]):
            katalog.journal_nachziehen(formular["id"])
        if durchgang_id:
            runde = durchgang.runde_fuer_start(durchgang_id, iid)
        else:
            runde = durchgang.offene_runde_fuer(iid)
        ts = db.now()
        pid = db.execute(
            "INSERT INTO mat_inspection (item_id, round_id, inspector_user_id, inspector_name, inspector_certificate, "
            "form_id, form_version, inspected_on, kind, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (iid, runde, pruefer.get("id"), pruefer["name"], pruefer["urkunde"], formular["id"], formular["version"],
             heute().isoformat(), art, ts, ts))
        laenge_moeglich = katalog.laenge_wirksam(katalog.produkt(item["product_id"])["category_id"])
        for p in punkte:
            befund, wert, soll = _vorbelegung(p, item, laenge_moeglich)
            db.execute("INSERT INTO mat_inspection_result (inspection_id, checklist_item_id, position, group_name, "
                       "untergruppe, checklist_text, editor, mandatory, expected_value, finding, value) "
                       "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       (pid, p["id"], p["position"], p["group_name"], p["untergruppe"], p["label"], p["editor"],
                        p["mandatory"], soll, befund, wert))
        # Bestandteil-Liste des Produkts (Schritt 25): je Position „… vorhanden“ – auch im Durchgang.
        from . import stueckliste
        stueckliste.pruefzeilen(pid, item)
        journal.eintragen("inspection", pid, "begonnen", None,
                          {"item_id": iid, "kind": art, "form_id": formular["id"], "form_version": formular["version"],
                           "round_id": runde})
    return pid, True


def _eigen(p, pruefer):
    """Gehört der Entwurf diesem Prüfer? Über die Schnittstelle zählt allein die Kontokennung. Ohne Anfrage
    (Demodaten auf der Kommandozeile) gibt es kein Konto – dort gehört ein Entwurf ohne Konto dem Lauf."""
    if pruefer.get("id"):
        return p["inspector_user_id"] == pruefer["id"]
    return not has_request_context() and p["inspector_user_id"] is None


def _entwurf_des(pid, pruefer):
    """Der Entwurf, an dem dieser Prüfer arbeiten darf – sonst eine klare Absage."""
    p = pruefung(pid)
    if p["completed_at"]:
        raise Abgelehnt(ABGESCHLOSSEN, 409)
    if not _eigen(p, pruefer):
        raise Abgelehnt(f"Diese Prüfung gehört {p['inspector_name'] or 'jemand anderem'} – nur der Prüfer selbst "
                        "arbeitet daran weiter.", 403)
    return p


def _beruehrt(pid):
    db.execute("UPDATE mat_inspection SET updated_at = ? WHERE id = ?", (db.now(), pid))


def _befund(pid, rid):
    r = db.query("SELECT * FROM mat_inspection_result WHERE id = ? AND inspection_id = ?", (rid, pid), one=True)
    if not r:
        raise Abgelehnt("Prüfpunkt nicht gefunden.", 404)
    return r


def nur_antwort(r):
    """Optionaler Ja/Nein-, Text-, Zahl- oder Datumspunkt: Er nimmt nur seine Antwort auf (Wünsche vom 05.11.2026)."""
    return r["editor"] in NUR_ANTWORT_ARTEN and not r["mandatory"]


def _zahl(wert, name):
    s = (wert or "").strip().replace(" ", "")
    if not s:
        return ""
    try:
        float(s.replace(",", "."))
    except ValueError:
        raise Abgelehnt(f"„{name}“ ist keine Zahl.")
    if len(s) > 30:
        raise Abgelehnt(f"„{name}“ ist zu lang.")
    return s


def punkt_setzen(pid, rid, d, pruefer):
    """Befund eines Prüfpunkts ändern. Ja/Nein: Wert „ja“/„nein“ – weicht er vom Soll ab, ist das ein Mangel;
    befund „nicht_zutreffend“ nimmt den Punkt heraus. Andere Arten: Wert und Befund (ok, mangel,
    nicht_zutreffend) getrennt. Was die Anfrage nicht nennt, bleibt. Ein optionaler Ja/Nein-, Text-, Zahl- oder
    Datumspunkt nimmt nur den Wert (nur_antwort): Befund „in Ordnung“; „mangel“, „nicht_zutreffend“ und eine neue
    Bemerkung lehnt er ab – eine alte leeren geht."""
    with db.transaction(sofort=True):
        p = _entwurf_des(pid, pruefer)
        r = _befund(pid, rid)
        art = r["editor"]
        befund, wert, notiz = r["finding"], r["value"], r["note"]
        if "notiz" in d:
            notiz = text(d, "notiz", "Bemerkung zum Prüfpunkt", 1000, einzeilig=False)
        if nur_antwort(r):
            if d.get("befund", "ok") != "ok" or (notiz and notiz != (r["note"] or "")):
                raise Abgelehnt(NUR_ANTWORT)
            d = {k: v for k, v in d.items() if k != "befund"}
            befund = "ok"
        if art == "signature":
            # Unterschriftsfeld des Formulars: gezeichnet auf dem Signatur-Pad; leer = noch nicht unterschrieben.
            bild = r["signature_png"]
            if d.get("befund") == "nicht_zutreffend":
                befund, bild = "nicht_zutreffend", None
            elif "unterschrift" in d:
                bild = us.lesen(d["unterschrift"], punktname(r)) if d["unterschrift"] else None
                befund = "ok"
            elif d.get("befund") == "ok":
                befund = "ok"
            elif "befund" in d or "wert" in d:
                raise Abgelehnt("Ein Unterschriftsfeld nimmt eine Unterschrift auf (oder „nicht zutreffend“).")
            db.execute("UPDATE mat_inspection_result SET finding = ?, value = '', note = ?, signature_png = ? WHERE id = ?",
                       (befund, notiz, bild, rid))
            _beruehrt(pid)
            return befund_json(_befund(pid, rid))
        if art == "yesno":
            # Der Befund folgt aus dem Wert: Weicht er vom Soll ab, ist das ein Mangel.
            if d.get("befund") == "nicht_zutreffend":
                befund, wert = "nicht_zutreffend", ""
            elif "wert" in d:
                wert = auswahl(d.get("wert"), ("ja", "nein"), "Wert")
                befund = "ok" if wert == r["expected_value"] or nur_antwort(r) else "mangel"
            elif "befund" in d:
                befund = auswahl(d.get("befund"), ("ok", "mangel"), "Befund")
                gegenteil = "nein" if r["expected_value"] == "ja" else "ja"
                wert = r["expected_value"] if befund == "ok" else gegenteil
        elif "befund" in d:
            befund = auswahl(d.get("befund"), BEFUNDE, "Befund")
            # Sieht die Kategorie keine Länge vor, ist der Längenpunkt nur „nicht zutreffend“ (Prüfung der Länge, B4):
            # „in Ordnung“ führte in die Sackgasse (Pflichtpunkt ohne Wert), „Mangel“ zählte und verschwand dann.
            if art == "laenge" and befund != "nicht_zutreffend" and not _laenge_moeglich(p):
                raise Abgelehnt(KEINE_LAENGE_PUNKT, 409)
        if art != "yesno" and "wert" in d:
            if art == "date":
                wert = datum(d.get("wert"), punktname(r)) or ""
            elif art == "number":
                roh = d.get("wert")
                wert = _zahl(roh if isinstance(roh, str) else "" if roh is None else str(roh), punktname(r))
            elif art == "text":
                wert = text(d, "wert", punktname(r), 1000, einzeilig=False)
            elif art == "laenge":
                # Die gemessene Länge in Metern („55“, „55,0“, „55.0“) – gespeichert als „55,0“; beim Festschreiben
                # wird ein anderer Wert als die Artikellänge in den Artikel übernommen (abschliessen). Sieht die
                # Kategorie keine Länge vor, bleibt der Punkt „nicht zutreffend“.
                if not _laenge_moeglich(p):
                    raise Abgelehnt(katalog.KEINE_LAENGE, 409)
                roh = d.get("wert")
                roh = "" if roh is None else roh if isinstance(roh, (str, bool)) else str(roh)   # 0 ist 0, nicht leer
                wert = laenge_text(laenge(roh, punktname(r)), einheit=False)
            else:
                raise Abgelehnt("Dieser Prüfpunkt nimmt ein Foto auf, keinen Wert.")
        db.execute("UPDATE mat_inspection_result SET finding = ?, value = ?, note = ? WHERE id = ?",
                   (befund, wert, notiz, rid))
        if "seriennummern" in d:
            _serien_setzen(p, r, d["seriennummern"])
        _beruehrt(pid)
    return befund_json(_befund(pid, rid))


def _position_passt(r, z, serien):
    """Ist z (eine Position der heutigen Bestandteil-Liste, kurzliste) noch die Position der Prüfzeile r? Die Kennung
    allein reicht nicht – eine entfallene Position kann ihre Kennung an eine neue abgeben (Prüfung Ablauf, B1); deshalb
    auch die Bezeichnung: der Text der Zeile gegen den, den die heutige Position mit der Anzahl beim Start hätte (ohne
    Groß und klein und Leerraum, wie beim Ersetzen der Liste)."""
    from .stueckliste import _schluessel, zeile_text
    return bool(z) and _schluessel(r["checklist_text"]) == _schluessel(zeile_text(z["bezeichnung"], len(serien)))


def _original_serien(p, r):
    """Bei einer Berichtigung: die Seriennummern derselben Zeile im Original (je Stück {alt, neu}) – leer sonst."""
    if not p["corrects_inspection_id"]:
        return []
    o = db.query("SELECT component_id, component_serials FROM mat_inspection_result WHERE inspection_id = ? "
                 "AND component_id = ? AND checklist_text = ?",
                 (p["corrects_inspection_id"], r["component_id"], r["checklist_text"]), one=True)
    return _serien(o) if o else []


def _wirksam(x):
    """Die Nummer, die ein Stück nach seiner Prüfung trug: die eingetragene, sonst die bisherige ("" für keine)."""
    return (x.get("neu") if x.get("neu") is not None else x.get("alt")) or ""


def _serien_setzen(p, r, roh):
    """Seriennummern der Bestandteile an einer Zeile „… vorhanden“ (Schritt 25): je Stück der Text („“ heißt keine
    Nummer). Was der Prüfer nicht ändert, bleibt unberührt (neu null) – gleich ist es dem Stand am Artikel, den der
    Eintrag als „alt“ mitmerkt (beim Festschreiben verglichen, _teilnummern_konflikte). Bei einer Berichtigung ist
    „unverändert“ der wirksame Wert des Originals – dann gilt wieder dessen Eintrag (Prüfung Ablauf B2). Übernommen wird
    beim Festschreiben (_teilnummern_uebernehmen). Gibt es die Position so nicht mehr, 409."""
    from . import stueckliste, teilnummern
    serien = _serien(r)
    if not serien:
        raise Abgelehnt("Dieser Prüfpunkt nimmt keine Seriennummern auf.")
    if not isinstance(roh, list) or len(roh) != len(serien):
        raise Abgelehnt(f"„seriennummern“: je Stück ein Text ({len(serien)}).")
    item = bestand.artikel(p["item_id"])
    z = next((z for z in stueckliste.kurzliste(item["product_id"]) if z["id"] == r["component_id"]), None)
    if not _position_passt(r, z, serien):
        raise Abgelehnt(TEIL_POSITION_WEG, 409)
    jetzt = teilnummern.nummern(p["item_id"])
    original = _original_serien(p, r)
    for n, (x, wert) in enumerate(zip(serien, roh), start=1):
        wert = text({"w": wert}, "w", "Seriennummer" + (f" (Stück {n})" if len(serien) > 1 else ""), SERIE_MAX)
        if p["corrects_inspection_id"]:
            o = original[n - 1] if n <= len(original) else {"alt": x.get("alt"), "neu": None}
            if wert == _wirksam(o):
                x["alt"], x["neu"] = o.get("alt"), o.get("neu")      # wie im Original
            else:
                x["neu"] = wert
            continue
        bisher = jetzt.get((r["component_id"], n), "")
        x["alt"] = bisher
        x["neu"] = None if wert == bisher else wert
    db.execute("UPDATE mat_inspection_result SET component_serials = ? WHERE id = ?",
               (json.dumps(serien, ensure_ascii=False), r["id"]))


def _teilnummern_konflikte(p, item, punkte):
    """Stück, an denen der Prüfer eine Nummer eingetragen hat, während die Nummer am Artikel seither eine andere wurde
    (ein bestätigter Antrag, vor der ersten Prüfung das Bearbeiten): [(Zeile, Stück, Nummer jetzt)] – wie bei der Länge
    (_laenge_konflikte) schriebe sonst der Eintrag still über die neuere Nummer (Prüfung Ablauf, B4). Nicht für eine
    Berichtigung (ihr „alt“ ist ohnehin der Stand am Artikel) und nicht, wo nichts übernommen würde."""
    if p["corrects_inspection_id"]:
        return []
    from . import stueckliste, teilnummern
    zeilen = [r for r in punkte if _serien(r) and r["finding"] != "nicht_zutreffend"]
    if not zeilen:
        return []
    jetzt = teilnummern.nummern(item["id"])
    positionen = {z["id"]: z for z in stueckliste.kurzliste(item["product_id"])}
    out = []
    for r in zeilen:
        serien = _serien(r)
        z = positionen.get(r["component_id"])
        if not _position_passt(r, z, serien):
            continue
        for nr, x in enumerate(serien, start=1):
            aktuell = jetzt.get((r["component_id"], nr), "")
            if nr <= z["anzahl"] and x.get("neu") is not None and x["neu"] != aktuell and (x.get("alt") or "") != aktuell:
                out.append((r, nr, aktuell))
    return out


def _teilnummern_vormerken(pid, pruefer):
    """Vor dem Festschreiben, in eigener Transaktion (wie _laenge_vormerken): Hat sich eine Nummer am Artikel geändert,
    seit der Prüfer an ihrem Stück etwas eingetragen hat, merkt die Zeile den neuen Stand als „alt“ – die Eingabe des
    Prüfers bleibt. Liefert die Stellen als Text (dann bricht abschliessen mit 409 ab, der Prüfer sieht „bisher“ mit dem
    neuen Stand und schließt erneut ab) oder None."""
    with db.transaction(sofort=True):
        p = _entwurf_des(pid, pruefer)
        item = bestand.artikel(p["item_id"])
        konflikte = _teilnummern_konflikte(p, item, befunde(pid))
        if not konflikte:
            return None
        je = {}
        for r, nr, aktuell in konflikte:
            je.setdefault(r["id"], _serien(r))[nr - 1]["alt"] = aktuell
        for rid, serien in je.items():
            db.execute("UPDATE mat_inspection_result SET component_serials = ? WHERE id = ?",
                       (json.dumps(serien, ensure_ascii=False), rid))
        _beruehrt(pid)
        return _konflikt_text(item, konflikte)


def _konflikt_text(item, konflikte):
    """„Tasche: jetzt AN; …“ – die Stellen aus _teilnummern_konflikte für die Meldung."""
    from . import teilnummern
    positionen = teilnummern._beschriftungen(item["product_id"])
    return "; ".join(f"{teilnummern.journal_form(positionen, r['component_id'], nr, aktuell)['bestandteil']}: "
                     f"jetzt {aktuell or 'keine'}" for r, nr, aktuell in konflikte)


def _teilnummern_uebernehmen(p, item, punkte):
    """Beim Festschreiben, vor dem Abschluss (Schritt 25): An jeder Zeile „… vorhanden“ wird „alt“ der Stand am Artikel,
    und was der Prüfer eingetragen hat („neu“), geht in den Artikel, wenn es sich vom Stand unterscheidet. Bei einer
    Berichtigung bleibt ein Stück, das sie nicht anfasst, wie im Original (alt und neu jenes Prüftags, der Artikel
    behält seine Nummer); ein angefasstes vergleicht sie mit dem Stand am Artikel – „alt“ ist dann er, auch wenn ein
    Antrag ihn nach dem Original geändert hat (Prüfung Ablauf B2, Sicherheit S3). Nicht übernommen – „neu“ geleert,
    damit das Protokoll nur festhält, was am Artikel geschah (Prüfung Ablauf, B3) – wird bei „nicht zutreffend“, an einer
    Position, die es so nicht mehr gibt (Kennung und Bezeichnung, _position_passt), und an einem Stück über einer
    gesunkenen Anzahl. Hat sich eine Nummer seit dem Eintrag geändert, hat _teilnummern_vormerken schon abgebrochen
    (hier nur noch der Wettlauf: 409). Der Trigger lässt die Änderung zu, weil der offene Entwurf genau diese Nummer
    trägt; Journal „bestandteil_nummern“ mit der Prüfung."""
    from . import stueckliste, teilnummern
    zeilen = [r for r in punkte if _serien(r)]
    if not zeilen:
        return
    konflikte = _teilnummern_konflikte(p, item, zeilen)
    if konflikte:
        raise Abgelehnt(TEILNUMMER_GEAENDERT.format(stellen=_konflikt_text(item, konflikte)), 409)
    jetzt = teilnummern.nummern(item["id"])
    positionen = {z["id"]: z for z in stueckliste.kurzliste(item["product_id"])}
    aenderungen = []
    for r in zeilen:
        serien = _serien(r)
        z = positionen.get(r["component_id"])
        passt = _position_passt(r, z, serien)
        original = _original_serien(p, r)
        for nr, x in enumerate(serien, start=1):
            aktuell = jetzt.get((r["component_id"], nr), "")
            o = original[nr - 1] if nr <= len(original) else None
            if o is not None and x.get("neu") == o.get("neu") and (x.get("alt") or "") == (o.get("alt") or ""):
                continue                   # die Berichtigung lässt das Stück wie im Original
            if not passt or nr > z["anzahl"] or r["finding"] == "nicht_zutreffend":
                x["neu"] = None
                if passt and nr <= z["anzahl"]:
                    x["alt"] = aktuell
                continue
            x["alt"] = aktuell
            if x.get("neu") is None or x["neu"] == aktuell:
                x["neu"] = None
                continue
            aenderungen.append((r["component_id"], nr, aktuell, x["neu"]))
        db.execute("UPDATE mat_inspection_result SET component_serials = ? WHERE id = ?",
                   (json.dumps(serien, ensure_ascii=False), r["id"]))
    teilnummern.schreiben(item, aenderungen, zusatz={"pruefung": p["id"], "art": p["kind"]})


def _laenge_moeglich(p):
    """Sieht die Kategorie des Artikels dieser Prüfung eine Länge vor (katalog.laenge_wirksam)?"""
    item = bestand.artikel(p["item_id"])
    return katalog.laenge_wirksam(katalog.produkt(item["product_id"])["category_id"])


def _laenge_zahl(text):
    """Der Text eines Längenpunkts („57,5“) als Zahl – leer → None."""
    t = (text or "").strip()
    return laenge(t) if t else None


def _nur_antwort_angleichen(punkte):
    """Optionale Ja/Nein-, Text-, Zahl- und Datumspunkte sind „in Ordnung“ (nur_antwort): Was ein älterer Entwurf oder
    die Berichtigung einer älteren Prüfung dort noch als Mangel oder „nicht zutreffend“ trägt, wird es vor den Prüfungen
    des Abschlusses; Antwort, Bemerkung und Foto bleiben. Festgeschriebene Prüfungen berührt das nicht. Liefert, ob etwas
    gesetzt wurde."""
    zeilen = [r["id"] for r in punkte if nur_antwort(r) and r["finding"] != "ok"]
    for rid in zeilen:
        db.execute("UPDATE mat_inspection_result SET finding = 'ok' WHERE id = ?", (rid,))
    return bool(zeilen)


def _laenge_ohne_vorgabe(item, punkte):
    """Sieht die Kategorie (inzwischen) keine Länge vor, ist jeder Längenpunkt „nicht zutreffend“ – gesetzt vor den
    Pflicht-, Mangel- und Grundprüfungen des Abschlusses (Prüfung der Länge, B4). Ein gemessener Wert, der vom Soll
    abweicht, verfällt nicht still: Er steht danach in der Bemerkung des Punkts (V5). Liefert, ob etwas gesetzt wurde."""
    zeilen = [r for r in punkte if r["editor"] == "laenge"
              and (r["finding"] != "nicht_zutreffend" or r["value"] or r["expected_value"])]
    if not zeilen or katalog.laenge_wirksam(katalog.produkt(item["product_id"])["category_id"]):
        return False
    for r in zeilen:
        notiz = r["note"] or ""
        wert = (r["value"] or "").strip()
        if wert and wert != (r["expected_value"] or "").strip():
            zusatz = f"Gemessen: {wert} m – die Kategorie sieht keine Länge mehr vor, nicht übernommen."
            notiz = (f"{notiz}\n{zusatz}" if notiz.strip() else zusatz)[:1000]
        db.execute("UPDATE mat_inspection_result SET finding = 'nicht_zutreffend', value = '', expected_value = '', "
                   "note = ? WHERE id = ?", (notiz, r["id"]))
    return True


def _laenge_konflikte(p, item, punkte):
    """Längenpunkte einer Prüfung (keiner Berichtigung), deren Vorbelegung (Soll) nicht mehr die Länge des Artikels ist,
    während der Messwert davon abweicht: Jemand hat die Länge geändert, seit die Prüfung begann (Prüfung der Länge, B1).
    Ohne diese Prüfung schriebe der alte, vorbelegte Wert die neuere Länge zurück."""
    if p["corrects_inspection_id"]:
        return []
    aktuell = item["length_m"]
    return [r for r in punkte if r["editor"] == "laenge" and r["finding"] != "nicht_zutreffend"
            and (r["value"] or "").strip() and _laenge_zahl(r["expected_value"]) != aktuell
            and _laenge_zahl(r["value"]) != aktuell]


def _laenge_vormerken(pid, pruefer):
    """Vor dem Festschreiben, in eigener Transaktion: Hat sich die Länge des Artikels seit der Vorbelegung geändert
    (_laenge_konflikte), bekommt der Längenpunkt die neue Länge als Soll – und als Wert, wenn der Prüfer den
    vorbelegten Wert nicht angefasst hat; ein eigener Messwert bleibt. Liefert die neue Länge als Text (dann bricht
    abschliessen mit 409 ab und der Prüfer bestätigt den Messwert) oder None."""
    with db.transaction(sofort=True):
        p = _entwurf_des(pid, pruefer)
        item = bestand.artikel(p["item_id"])
        if not katalog.laenge_wirksam(katalog.produkt(item["product_id"])["category_id"]):
            return None
        konflikte = _laenge_konflikte(p, item, befunde(pid))
        neu = laenge_text(item["length_m"], einheit=False)
        for r in konflikte:
            wert = neu if (r["value"] or "").strip() == (r["expected_value"] or "").strip() else r["value"]
            db.execute("UPDATE mat_inspection_result SET expected_value = ?, value = ? WHERE id = ?", (neu, wert, r["id"]))
        if konflikte:
            _beruehrt(pid)
            return laenge_text(item["length_m"]) or "keine Angabe"
    return None


def _laenge_uebernehmen(p, item, punkte):
    """Beim Festschreiben (Schritt 20): Ein Längenpunkt mit Befund und Wert trägt die gemessene Länge in den Artikel,
    wenn sie von der gespeicherten abweicht – mit eigenem Journaleintrag „laenge_geaendert“ (vorher/nachher, Verweis
    auf die Prüfung). Bei einer Prüfung ist das Soll die Vorbelegung, also die Länge zu Beginn; hat sie sich seitdem
    geändert, hat _laenge_vormerken schon abgebrochen (hier nur noch der Wettlauf: 409). Bei einer Berichtigung bleibt
    das Soll das des Originals – die Länge vor der berichtigten Prüfung –, damit ihr Protokoll „alt → neu“ jenes
    Prüftags zeigt (B3); in den Artikel geht der Messwert nur, wenn die Berichtigung ihn gegenüber dem Original
    ändert, abgeglichen mit der aktuellen Länge. Punkte ohne vorgesehene Länge hat _laenge_ohne_vorgabe schon auf
    „nicht zutreffend“ gesetzt. Liefert die Länge nach dem Festschreiben."""
    laengenpunkte = [r for r in punkte if r["editor"] == "laenge"]
    aktuell = item["length_m"]
    if not laengenpunkte or not katalog.laenge_wirksam(katalog.produkt(item["product_id"])["category_id"]):
        return aktuell
    if _laenge_konflikte(p, item, laengenpunkte):
        raise Abgelehnt(LAENGE_GEAENDERT.format(laenge=laenge_text(aktuell) or "keine Angabe"), 409)
    original = {}
    if p["corrects_inspection_id"]:
        original = {(o["checklist_item_id"], o["position"]): o["value"] for o in db.query(
            "SELECT checklist_item_id, position, value FROM mat_inspection_result WHERE inspection_id = ?",
            (p["corrects_inspection_id"],))}
    for r in laengenpunkte:
        if not p["corrects_inspection_id"]:
            db.execute("UPDATE mat_inspection_result SET expected_value = ? WHERE id = ?",
                       (laenge_text(aktuell, einheit=False), r["id"]))
        if r["finding"] == "nicht_zutreffend" or not (r["value"] or "").strip():
            continue
        neu = laenge(r["value"], punktname(r))
        vorher = original.get((r["checklist_item_id"], r["position"]))
        if p["corrects_inspection_id"] and vorher is not None and _laenge_zahl(vorher) == neu:
            continue                           # die Berichtigung lässt den Messwert des Originals stehen
        if neu != aktuell:
            db.execute("UPDATE mat_item SET length_m = ?, updated_at = ? WHERE id = ?", (neu, db.now(), item["id"]))
            journal.eintragen("item", item["id"], "laenge_geaendert", {"length_m": aktuell},
                              {"length_m": neu, "pruefung": p["id"], "art": p["kind"]})
            aktuell = neu
    return aktuell


def punkt_foto_setzen(pid, rid, file_storage, pruefer):
    _entwurf_des(pid, pruefer)
    alt = _befund(pid, rid)
    if alt["editor"] == "signature":
        raise Abgelehnt("Ein Unterschriftsfeld nimmt eine Unterschrift auf, kein Foto.")
    if nur_antwort(alt):
        raise Abgelehnt(NUR_ANTWORT)
    neu = katalog.foto_ablegen(file_storage, vorschau_ganz=True)
    try:
        with db.transaction(sofort=True):
            _entwurf_des(pid, pruefer)            # unter der Sperre noch einmal: inzwischen abgeschlossen?
            if not db.execute_zeilen("UPDATE mat_inspection_result SET photo = ? WHERE id = ? AND photo = ?",
                                     (neu, rid, alt["photo"])):
                raise Abgelehnt("Das Foto wurde zwischenzeitlich geändert. Bitte neu laden.", 409)
            _beruehrt(pid)
    except BaseException:
        delete_photo_files(katalog.medien_dir(), neu)       # auch bei Sperrzeitüberschreitung kein Waisenfoto
        raise
    if alt["photo"]:
        delete_photo_files(katalog.medien_dir(), alt["photo"])
    return befund_json(_befund(pid, rid))


def punkt_foto_entfernen(pid, rid, pruefer):
    with db.transaction(sofort=True):
        _entwurf_des(pid, pruefer)
        alt = _befund(pid, rid)
        if not alt["photo"]:
            return befund_json(alt)
        db.execute("UPDATE mat_inspection_result SET photo = '' WHERE id = ?", (rid,))
        _beruehrt(pid)
    delete_photo_files(katalog.medien_dir(), alt["photo"])
    return befund_json(_befund(pid, rid))


def kopf_setzen(pid, d, pruefer):
    """Prüfart, Bemerkung, Grund, die Nutzung seit der letzten Prüfung (Schritt 41: ein aktiver Code oder leer) und – seit
    Schritt 42 – das gewählte Ergebnis und die „Nächste Prüfung“ (ISO-Datum oder leer) am Entwurf. Sie wirken erst mit
    dem Festschreiben; ob das Datum in den Grenzen liegt und das Ergebnis noch wählbar ist, prüft erst der Abschluss."""
    with db.transaction(sofort=True):
        p = _entwurf_des(pid, pruefer)
        nutzung = p["usage_class"]
        if "nutzung" in d:
            item = bestand.artikel(p["item_id"])
            nutzung = lebensdauer.wahl_pruefen(d.get("nutzung"), katalog.produkt(item["product_id"]))
        art = p["kind"]
        if "art" in d and p["corrects_inspection_id"]:
            if d.get("art") != art:
                raise Abgelehnt("Die Prüfart einer Berichtigung ist die des Originals.", 409)
        elif "art" in d:
            arten = arten_fuer(bestand.artikel(p["item_id"]))[0]
            art = auswahl(d.get("art"), arten, "Prüfart")
        bemerkung = text(d, "bemerkung", "Bemerkung", 4000, einzeilig=False) if "bemerkung" in d else p["remarks"]
        grund = text(d, "grund", "Grund", 300) if "grund" in d else p["reason"]
        ergebnis = (auswahl(d.get("ergebnis"), {k: ERGEBNISSE[k] for k in WAEHLBARE_ERGEBNISSE}, "Ergebnis",
                            leer_erlaubt=True) if "ergebnis" in d else p["draft_result"])
        naechste = datum(d.get("next_due_on"), "Nächste Prüfung") if "next_due_on" in d else p["draft_next_due_on"]
        db.execute("UPDATE mat_inspection SET kind = ?, remarks = ?, reason = ?, usage_class = ?, draft_result = ?, "
                   "draft_next_due_on = ?, updated_at = ? WHERE id = ?",
                   (art, bemerkung, grund, nutzung, ergebnis, naechste, db.now(), pid))


def anhang_hinzufuegen(pid, d, dateien, pruefer):
    """Ein Anhang aus einer oder mehreren Dateien (Fotos eines Scans und/oder PDFs) – immer ein PDF."""
    _entwurf_des(pid, pruefer)
    art = auswahl(d.get("art") or "externes_pruefformular", ANHANGARTEN, "Art des Anhangs")
    titel = text(d, "titel", "Titel", 160) or ANHANGARTEN[art]
    im_protokoll = wahr(d, "im_protokoll", "ans Protokoll anhängen")
    roh, gesamt = [], 0
    for f in dateien:
        if not f or not f.filename:
            continue
        daten = f.read(anh.MAX_BYTES + 1)
        gesamt += len(daten)
        if gesamt > anh.MAX_BYTES:
            raise Abgelehnt(f"Zusammen höchstens {anh.MAX_BYTES // (1024 * 1024)} MB je Anhang.")
        roh.append((f.filename, daten))
    pdf, seiten = anh.zusammenfassen(roh)
    name, summe = anh.ablegen(katalog.medien_dir(), pdf)
    uid, uname = pruefer.get("id"), pruefer["name"]
    try:
        with db.transaction(sofort=True):
            _entwurf_des(pid, pruefer)
            aid = db.execute("INSERT INTO mat_inspection_attachment (inspection_id, kind, title, file_path, mime, pages, "
                             "sha256, uploaded_by, uploaded_by_name, uploaded_at, in_pdf) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                             (pid, art, titel, name, "application/pdf", seiten, summe, uid, uname, db.now(),
                              int(im_protokoll)))
            journal.eintragen("inspection", pid, "anhang", None,
                              {"title": titel, "kind": art, "seiten": seiten, "sha256": summe, "dateien": len(roh)})
            _beruehrt(pid)
    except BaseException:
        anh.entfernen(katalog.medien_dir(), name)
        raise
    return anhang_json(db.query("SELECT * FROM mat_inspection_attachment WHERE id = ?", (aid,), one=True))


def anhang_entfernen(pid, aid, pruefer):
    with db.transaction(sofort=True):
        _entwurf_des(pid, pruefer)
        a = db.query("SELECT * FROM mat_inspection_attachment WHERE id = ? AND inspection_id = ?", (aid, pid), one=True)
        if not a:
            raise Abgelehnt("Anhang nicht gefunden.", 404)
        db.execute("DELETE FROM mat_inspection_attachment WHERE id = ?", (aid,))
        journal.eintragen("inspection", pid, "anhang_entfernt", {"title": a["title"], "sha256": a["sha256"]}, None)
        _beruehrt(pid)
    anh.entfernen(katalog.medien_dir(), a["file_path"])


def verwerfen(pid, akteur, darf_freigeben=False):
    """Entwurf löschen: der eigene (verwerfen) oder – als Materialwart – eine fremde Reservierung aufheben."""
    with db.transaction(sofort=True):
        p = pruefung(pid)
        if p["completed_at"]:
            raise Abgelehnt(ABGESCHLOSSEN, 409)
        eigen = _eigen(p, akteur)
        if not eigen and not darf_freigeben:
            raise Abgelehnt("Eine fremde Reservierung hebt nur der Materialwart auf.", 403)
        fotos = [r["photo"] for r in befunde(pid) if r["photo"]]
        dateien = [a["file_path"] for a in anhaenge(pid)]
        db.execute("DELETE FROM mat_inspection_result WHERE inspection_id = ?", (pid,))
        db.execute("DELETE FROM mat_inspection_attachment WHERE inspection_id = ?", (pid,))
        db.execute("DELETE FROM mat_inspection WHERE id = ?", (pid,))
        journal.eintragen("inspection", pid, "verworfen" if eigen else "reservierung_freigegeben",
                          {"item_id": p["item_id"], "kind": p["kind"], "inspector_name": p["inspector_name"],
                           "begonnen": p["created_at"]}, None)
        journal.eintragen("item", p["item_id"], "verworfen" if eigen else "reservierung_freigegeben",
                          {"pruefung": pid, "pruefer": p["inspector_name"]}, None)
    for f in fotos:
        delete_photo_files(katalog.medien_dir(), f)
    for f in dateien:
        anh.entfernen(katalog.medien_dir(), f)


# --- Abschluss -----------------------------------------------------------------------------------------

def _beantwortet(r):
    if r["finding"] == "nicht_zutreffend":
        return True
    if r["editor"] == "photo":
        return bool(r["photo"])
    if r["editor"] == "signature":
        return bool(r["signature_png"])
    return bool((r["value"] or "").strip())


def abschliessen(pid, d, pruefer, pruefdatum=None):
    """Ergebnis festlegen und festschreiben (Protokoll mit Unterschrift und Prüfsumme). pruefdatum nur für
    Demodaten und Tests – über die Schnittstelle gilt heute, bei einer Berichtigung der Prüftag des Originals.
    Ergebnis, Grund und „Nächste Prüfung“ gelten aus dem Entwurf (Schritt 42; kopf_setzen), wenn d sie nicht nennt – die
    Oberfläche speichert sie vorher und schickt sie nicht mit: Es gilt der Stand am Server."""
    if not pruefer.get("urkunde"):
        raise Abgelehnt(URKUNDE_FEHLT, 403)
    if not pruefer.get("unterschrift"):
        raise Abgelehnt(UNTERSCHRIFT_FEHLT, 403)
    if d.get("ergebnis") == "aussondern":
        raise Abgelehnt(NICHT_AUSSONDERN)
    waehlbar = {k: ERGEBNISSE[k] for k in WAEHLBARE_ERGEBNISSE}
    ergebnis = auswahl(d.get("ergebnis"), waehlbar, "Ergebnis") if "ergebnis" in d else None
    gesehen = _maengel_gesehen(d)
    geaendert = _laenge_vormerken(pid, pruefer)
    if geaendert:
        raise Abgelehnt(LAENGE_GEAENDERT.format(laenge=geaendert), 409)
    geaendert = _teilnummern_vormerken(pid, pruefer)
    if geaendert:
        raise Abgelehnt(TEILNUMMER_GEAENDERT.format(stellen=geaendert), 409)
    with protokoll.dateien_sichern(), db.transaction(sofort=True):
        p = _entwurf_des(pid, pruefer)
        if ergebnis is None:
            ergebnis = auswahl(p["draft_result"], waehlbar, "Ergebnis")
        item = bestand.artikel(p["item_id"])
        if item["lock_state"] == "ausgesondert":
            raise Abgelehnt("Der Artikel wurde inzwischen ausgesondert.", 409)
        if ergebnis == "einsatzbereit":
            # Gemeldete Mängel: frisch gelesen – auch eine Meldung, die während der Prüfung kam. Jede offene muss der
            # Prüfer einzeln abgehakt haben; eine Berichtigung gibt bei offener Meldung nie frei.
            from . import mangel
            offen = mangel.offene_ids(item["id"])
            if offen and p["corrects_inspection_id"]:
                raise Abgelehnt(mangel.NUR_NEUE_PRUEFUNG, 409)
            if offen - gesehen:
                raise Abgelehnt(mangel.MANGEL_NEU, 409)
        produkt = katalog.produkt(item["product_id"])
        tag = _tag(pruefdatum or (p["inspected_on"] if p["corrects_inspection_id"] else heute()))
        heimat = bestand.heimat(item)
        _laenge_ohne_vorgabe(item, befunde(pid))      # vor den Prüfungen unten: Längenpunkte „nicht zutreffend“ (B4)
        _nur_antwort_angleichen(befunde(pid))         # … und optionale Antwortpunkte „in Ordnung“
        punkte = befunde(pid)
        offen = [punktname(r) for r in punkte if r["mandatory"] and not _beantwortet(r)]
        if offen:
            raise Abgelehnt("Noch ohne Befund: " + "; ".join(offen[:5]) + (" …" if len(offen) > 5 else ""))
        ohne_foto = [punktname(r) for r in punkte if r["finding"] == "mangel" and not r["photo"]]
        if ohne_foto:
            raise Abgelehnt("Jeder Mangel braucht ein Foto – es fehlt bei: " + "; ".join(ohne_foto[:5]))
        # Was wo zu sehen ist, sagt das Foto allein nicht – jeder Mangel braucht dazu eine Bemerkung (Wunsch aus dem Pilot).
        ohne_notiz = [punktname(r) for r in punkte if r["finding"] == "mangel" and not (r["note"] or "").strip()]
        if ohne_notiz:
            raise Abgelehnt("Jeder Mangel braucht eine Bemerkung – sie fehlt bei: " + "; ".join(ohne_notiz[:5]))
        maengel = [r for r in punkte if r["finding"] == "mangel"]
        # Nutzung (Schritt 41): Pflicht, wo eine Lebensdauer gerechnet wird; das neue Lebensende entscheidet über
        # „einsatzbereit“ (Regel 3 des Konzepts) – ohne Lebensdauer am Produkt keine Angabe und keine Sperre.
        nutzung = lebensdauer.festschreiben(p, item, produkt, tag)
        grund = text(d, "grund", "Grund", 300) if "grund" in d else p["reason"]
        bemerkung = text(d, "bemerkung", "Bemerkung", 4000, einzeilig=False) if "bemerkung" in d else p["remarks"]
        naechste = None
        if ergebnis == "einsatzbereit":
            grund = ""                          # ein Grund gehört zu Sperre und Aussonderung, nicht zur Freigabe
            if nutzung and nutzung["ende"] and nutzung["ende"] <= tag:
                raise Abgelehnt(f"Das Lebensende ist erreicht ({_fmt(nutzung['ende'])}) – „einsatzbereit“ ist "
                                "nicht mehr wählbar.")
            iv = wirksam(produkt, bestand.heimat(item), item["interval_months"])
            if not iv["monate"]:
                raise Abgelehnt(katalog.KEIN_INTERVALL)
            spaetestens = plus_monate(date.fromisoformat(tag), iv["monate"]).isoformat()
            naechste = datum(d.get("next_due_on") if "next_due_on" in d else p["draft_next_due_on"],
                             "Nächste Prüfung") or spaetestens
            if naechste > spaetestens:
                raise Abgelehnt(f"Die nächste Prüfung lässt sich nur vorziehen, nicht verschieben (spätestens "
                                f"{_fmt(spaetestens)}, {iv['monate']} Monate ab Prüftag).")
            if naechste <= tag:
                raise Abgelehnt("Die nächste Prüfung muss nach dem Prüftag liegen.")
        elif not maengel and not grund:
            raise Abgelehnt(f"Ohne Mangel braucht „{ERGEBNISSE[ergebnis]}“ einen Grund.")
        dokumente = [{"id": x["id"], "title": x["title"], "kind": x["kind"], "version": x["version"],
                      "valid_from": x["valid_from"], "sha256": x["sha256"],
                      "kategorie": x["herkunft"]["name"] if x.get("herkunft") else None}
                     for x in katalog.gueltige_dokumente(produkt["id"], tag)]
        ts = db.now()
        # Die gemessene Länge in den Artikel – vor dem Abschluss, solange die Ergebniszeile ihr Soll noch annimmt
        # (Trigger mat_result_aendern); das Protokoll liest „alt → neu“ aus ihr.
        _laenge_uebernehmen(p, item, punkte)
        _teilnummern_uebernehmen(p, item, punkte)
        # Angabe und Rechenstand der Nutzung in derselben Anweisung, die completed_at setzt – danach schützt sie
        # mat_inspection_nutzung_fest (Schritt 41). Die Entwurfsspalten aus Schritt 42 leert sie (das Ergebnis steht
        # jetzt in result, die Fälligkeit in next_due_on); danach schützt sie mat_inspection_entwurf_fest.
        n = nutzung["spalten"] if nutzung else {}
        db.execute("UPDATE mat_inspection SET result = ?, inspected_on = ?, next_due_on = ?, reason = ?, remarks = ?, "
                   "inspector_name = ?, inspector_certificate = ?, documents_json = ?, usage_class = ?, usage_from = ?, "
                   "usage_days = ?, usage_years = ?, usage_consumed = ?, lifetime_consumed = ?, retire_by_calc = ?, "
                   "retire_by_reason = ?, draft_result = NULL, draft_next_due_on = NULL, completed_at = ?, updated_at = ? "
                   "WHERE id = ?",
                   (ergebnis, tag, naechste, grund, bemerkung, pruefer["name"], pruefer["urkunde"],
                    json.dumps(dokumente, ensure_ascii=False), n.get("usage_class"), n.get("usage_from"),
                    n.get("usage_days"), n.get("usage_years"), n.get("usage_consumed"), n.get("lifetime_consumed"),
                    n.get("retire_by_calc"), n.get("retire_by_reason"), ts, ts, pid))
        journal.eintragen("inspection", pid, "abgeschlossen", None,
                          dict({"result": ergebnis, "inspected_on": tag, "next_due_on": naechste, "kind": p["kind"],
                                "maengel": len(maengel), "reason": grund},
                               **({"usage_class": n["usage_class"], "retire_by_calc": n["retire_by_calc"],
                                   "lifetime_consumed": n["lifetime_consumed"]} if n else {})))
        _wirkung(item, p, ergebnis, tag, naechste, grund, pruefer, ts)
        lebensdauer.nachziehen("i.id = ?", (item["id"],), grund=f"Prüfung vom {_fmt(tag)}")
        nr = protokoll.pruefung_festschreiben(pid, ts, pruefer["unterschrift"], pruefer.get("login"), heimat)
        if p["corrects_inspection_id"]:
            journal.eintragen("inspection", p["corrects_inspection_id"], "berichtigt", None,
                              {"berichtigung": pid, "protocol_id": nr, "grund": p["correction_reason"]})
    return pid


def _maengel_gesehen(d):
    """„maengel_gesehen“: die Kennungen der gemeldeten Mängel, die der Prüfer im Festschreib-Dialog einzeln als geprüft
    abgehakt hat (fehlt es, keine). Liefert eine Menge."""
    from . import kennung
    werte = d.get("maengel_gesehen")
    if werte is None:
        return set()
    if not isinstance(werte, list) or len(werte) > 1000:
        raise Abgelehnt("„maengel_gesehen“ muss eine Liste von Kennungen sein.")
    return {kennung(x, "Mangelmeldung") for x in werte}


def _wirkung(item, p, ergebnis, tag, naechste, grund, pruefer, ts=None):
    """Was das Ergebnis am Artikel bewirkt – in der Transaktion des Abschlusses."""
    iid = item["id"]
    gesperrt = item["lock_state"] in ("gesperrt", "verloren")
    vorher = {"lock_state": item["lock_state"], "next_due_on": item["next_due_on"],
              "last_inspected_on": item["last_inspected_on"], "folder_id": item["folder_id"],
              "ordner": bestand._pfad_text(item["folder_id"])}
    if ergebnis == "einsatzbereit":
        ziel = item["folder_id"]
        if gesperrt:
            ziel = _rueckweg(item)
        db.execute("UPDATE mat_item SET lock_state = 'frei', lock_reason = '', origin_folder_id = NULL, "
                   "folder_id = ?, next_due_on = ?, last_inspected_on = ?, updated_at = ? WHERE id = ?",
                   (ziel, naechste, tag, db.now(), iid))
        nachher = {"lock_state": "frei", "next_due_on": naechste, "last_inspected_on": tag, "folder_id": ziel,
                   "ordner": bestand._pfad_text(ziel)}
        alt, neu = journal.unterschied(vorher, nachher)
        journal.eintragen("item", iid, "freigeprueft" if gesperrt else "geprueft",
                          alt, dict(neu, pruefung=p["id"], ergebnis=ergebnis, art=p["kind"]))
        if not p["corrects_inspection_id"]:
            # Die Freiprüfung erledigt gemeldete Mängel (abgehakt hat sie der Prüfer, abschliessen prüft das).
            from . import mangel
            mangel.erledigen(iid, p["id"])
    else:                                     # instandsetzen, aussondern empfohlen: sperren (Schritt 28)
        db.execute("UPDATE mat_item SET last_inspected_on = ?, updated_at = ? WHERE id = ?", (tag, db.now(), iid))
        if gesperrt:
            journal.eintragen("item", iid, "geprueft", {"last_inspected_on": item["last_inspected_on"]},
                              {"last_inspected_on": tag, "pruefung": p["id"], "ergebnis": ergebnis, "art": p["kind"]})
        else:
            sperrgrund = f"Prüfung vom {_fmt(tag)}: {ERGEBNISSE[ergebnis]}" + (f" – {grund}" if grund else "")
            _sperren(dict(item, last_inspected_on=tag), "gesperrt", sperrgrund, pruefung_id=p["id"])


def _rueckweg(item):
    """Wohin die Freiprüfung einen gesperrten Artikel bringt: in seinen Herkunftsordner – gibt es den nicht
    mehr oder ist er kein Ablageordner, in seine Gliederung."""
    herkunft = item["origin_folder_id"]
    if herkunft:
        o = db.query("SELECT * FROM mat_folder WHERE id = ?", (herkunft,), one=True)
        if o and not o["system_kind"] and bestand.gliederung_von(herkunft):
            return herkunft
    gl = bestand.gliederung_von(item["folder_id"])
    if not gl:
        raise Abgelehnt("Der Artikel hängt unter keiner Gliederung – bitte den Ordnerbaum prüfen.", 409)
    return gl["id"]


def _systemziel(item, art):
    gl = bestand.gliederung_von(item["folder_id"])
    ziel = bestand.systemordner(gl["id"], art) if gl else None
    if not ziel:
        raise Abgelehnt(f"Der Systemordner „{art}“ der Gliederung fehlt – bitte den Ordnerbaum prüfen.", 409)
    return ziel["id"]


def _sperren(item, zustand, grund, pruefung_id=None, aktion="gesperrt", zusatz=None):
    """Sperre wirken lassen: in „Gesperrt“ der Gliederung, Herkunft merken – ein Journaleintrag (aktion; die
    Mangelmeldung schreibt „mangel_gemeldet“ mit zusatz {"mangel": Kennung})."""
    ziel = _systemziel(item, "gesperrt")
    db.execute("UPDATE mat_item SET lock_state = ?, lock_reason = ?, origin_folder_id = ?, folder_id = ?, "
               "last_inspected_on = ?, updated_at = ? WHERE id = ?",
               (zustand, grund, item["folder_id"], ziel, item["last_inspected_on"], db.now(), item["id"]))
    nachher = {"lock_state": zustand, "lock_reason": grund, "folder_id": ziel, "ordner": bestand._pfad_text(ziel),
               "origin_folder_id": item["folder_id"], "herkunft": bestand._pfad_text(item["folder_id"])}
    if pruefung_id:
        nachher["pruefung"] = pruefung_id
    if zusatz:
        nachher.update(zusatz)
    journal.eintragen("item", item["id"], aktion,
                      {"lock_state": item["lock_state"], "folder_id": item["folder_id"],
                       "ordner": bestand._pfad_text(item["folder_id"])}, nachher)


def sperren(iid, d, pruefer):
    """Sperre ohne Prüfung – nur Prüfer, seit 01.11.2026 nur bei Verlust („Verlust melden“, Zustand „verloren“) oder
    Rückruf. Sturzbelastung und Beschädigung lehnt der Server mit SPERRE_ALT_GRUND ab: Sie gehen über „Mangel melden“."""
    if not pruefer.get("urkunde"):
        raise Abgelehnt(URKUNDE_FEHLT, 403)
    if d.get("grund") in SPERRGRUENDE_ALT:
        raise Abgelehnt(SPERRE_ALT_GRUND)
    art = auswahl(d.get("grund"), SPERRGRUENDE, "Grund der Sperre")
    zusatz = text(d, "text", "Erläuterung", 300)
    with db.transaction(sofort=True):
        item = bestand.artikel(iid)
        if item["lock_state"] == "ausgesondert":
            raise Abgelehnt("Der Artikel ist ausgesondert.", 409)
        if item["lock_state"] != "frei":
            raise Abgelehnt("Der Artikel ist schon gesperrt.", 409)
        offen = offener_entwurf(iid)
        if offen:
            raise Abgelehnt(reserviert_text(offen) + " Über die Sperre entscheidet diese Prüfung (Ergebnis "
                            "„instandsetzen“); eine liegen gebliebene Reservierung hebt der Materialwart auf.", 409)
        grund = SPERRGRUENDE[art] + (f": {zusatz}" if zusatz else "")
        _sperren(item, "verloren" if art == "verlust" else "gesperrt", grund)


def _aussondern(item, grund, bemerkung, tag, akteur, basis_id=None, ts=None, empfehlung=None):
    """Aussonderung als eigener Vorgang (mat_inspection, Art „aussonderung“, ohne Formular) mit eigenem,
    festgeschriebenem Aussonderungsprotokoll; der Artikel wandert in „Ausgesondert“ und zählt nirgends mehr
    als Bestand. Seit Phase 2 behält er seine Heimat (origin_folder_id): Wer nur den Herkunftsordner verwaltet,
    sieht ihn und sein Protokoll weiter. Eine Zuordnung an eine Person löst sich (Journal mit Grund). Läuft in der
    Transaktion des Aufrufers, innerhalb von protokoll.dateien_sichern()."""
    from . import durchgang
    ziel = _systemziel(item, "ausgesondert")
    ts = ts or db.now()
    heimat = bestand.heimat(item)
    sperre = ""
    if item["lock_state"] in ("gesperrt", "verloren"):
        sperre = ("verloren gemeldet" if item["lock_state"] == "verloren" else "gesperrt") + (
            f" – {item['lock_reason']}" if item["lock_reason"] else "")
    aid = db.execute(
        "INSERT INTO mat_inspection (item_id, inspector_user_id, inspector_name, inspector_certificate, inspected_on, "
        "kind, result, reason, remarks, basis_inspection_id, completed_at, created_at, updated_at) "
        "VALUES (?,?,?,?,?,'aussonderung','aussondern',?,?,?,?,?,?)",
        (item["id"], akteur.get("id"), akteur["name"], akteur.get("urkunde") or "", tag, grund, bemerkung, basis_id,
         ts, ts, ts))
    db.execute("UPDATE mat_item SET lock_state = 'ausgesondert', lock_reason = ?, origin_folder_id = ?, folder_id = ?, "
               "assigned_user_id = NULL, updated_at = ? WHERE id = ?", (grund, heimat, ziel, ts, item["id"]))
    journal.eintragen("inspection", aid, "ausgesondert", None,
                      dict({"item_id": item["id"], "reason": grund, "inspected_on": tag, "basis": basis_id},
                           **({"empfehlung": empfehlung["pruefung"]} if empfehlung else {})))
    journal.eintragen("item", item["id"], "ausgesondert",
                      {"lock_state": item["lock_state"], "folder_id": item["folder_id"],
                       "ordner": bestand._pfad_text(item["folder_id"])},
                      {"lock_state": "ausgesondert", "folder_id": ziel, "ordner": bestand._pfad_text(ziel),
                       "grund": grund, "datum": tag, "aussonderung": aid})
    if item.get("assigned_user_id"):
        # Betroffene stehen nur pseudonym im Journal (Kontoverweis, 6.2).
        journal.eintragen("item", item["id"], "zuordnung_geloest", None,
                          {"konto": journal.konto_ref(item["assigned_user_id"]), "grund": "ausgesondert"})
    from . import mangel
    mangel.erledigen(item["id"], aid)              # die Aussonderung erledigt gemeldete Mängel
    durchgang.nach_aussonderung(item["id"], tag, basis_id)
    protokoll.pruefung_festschreiben(aid, ts, akteur.get("unterschrift"), akteur.get("login"), heimat, sperre)
    return aid


def sperrtag(item):
    """Der Kalendertag (deutsche Ortszeit) der aktuellen Sperre: der jüngste Journaleintrag des Artikels mit dem Übergang
    frei → gesperrt/verloren (wie die Sperren im Jahresbericht) – oder None (Altbestand ohne Journal)."""
    r = db.query("SELECT MAX(created_at) AS ts FROM mat_audit WHERE entity = 'item' AND entity_id = ? "
                 "AND created_at >= ? AND json_extract(before_json, '$.lock_state') = 'frei' "
                 "AND json_extract(after_json, '$.lock_state') IN ('gesperrt', 'verloren')",
                 (item["id"], item["created_at"]), one=True)
    return protokoll.ortszeit(r["ts"]).date().isoformat() if r and r["ts"] else None


def aussondern_grenzen(item, tag, wer=""):
    """Die Datumsgrenzen einer Aussonderung (wer: Vorsatz der Meldung, etwa die Inventarnummer eines Teils): nicht vor der
    Erfassung, der letzten abgeschlossenen Prüfung, dem Herstelldatum und dem Tag der Sperre."""
    if tag < item["created_at"][:10]:
        raise Abgelehnt(f"{wer}Das Datum liegt vor der Erfassung des Artikels.")
    # Nicht vor der letzten abgeschlossenen Prüfung und nicht vor dem Herstelldatum (C2 in P4-L1, S20): „01.03.2016“
    # statt 2026 ging vorher durch – 409 mit Klartext, die Oberfläche nennt dieselben Grenzen als Hilfetext.
    letzte = db.query("SELECT MAX(inspected_on) AS tag FROM mat_inspection WHERE item_id = ? AND completed_at IS NOT NULL",
                      (item["id"],), one=True)["tag"]
    if letzte and tag < letzte:
        raise Abgelehnt(f"{wer}Das Datum der Aussonderung ({_fmt(tag)}) liegt vor der letzten Prüfung ({_fmt(letzte)}).", 409)
    hergestellt = erster_tag(item["manufactured_on"])
    if hergestellt and tag < hergestellt.isoformat():
        raise Abgelehnt(f"{wer}Das Datum der Aussonderung ({_fmt(tag)}) liegt vor dem Herstelldatum "
                        f"({_fmt(hergestellt.isoformat())}).", 409)
    # Nicht vor dem Tag der Sperre (Ablaufprüfung V2): Ausgesondert wird, was gesperrt ist – sonst wäre ein Artikel
    # laut Datum ausgesondert, bevor er verloren ging, und der Jahresbericht zählte beides in verschiedenen Jahren.
    gesperrt = sperrtag(item)
    if gesperrt and tag < gesperrt:
        raise Abgelehnt(f"{wer}Das Datum der Aussonderung ({_fmt(tag)}) liegt vor der Sperre ({_fmt(gesperrt)}) – "
                        "ausgesondert wird, was gesperrt ist.", 409)


def letzte_pruefung(iid):
    """Die letzte abgeschlossene Prüfung des Artikels (ohne Aussonderungen; eine abgeschlossene Berichtigung ist jünger als
    ihr Original) – oder None."""
    return db.query("SELECT * FROM mat_inspection WHERE item_id = ? AND completed_at IS NOT NULL AND kind <> 'aussonderung' "
                    "ORDER BY completed_at DESC, id DESC LIMIT 1", (iid,), one=True)


def aussonderung_empfohlen(item, letzte=None):
    """Die Empfehlung eines Prüfers am gesperrten Artikel (Schritt 28): die letzte Prüfung mit „aussondern empfohlen“ –
    {pruefung, protokoll_id, datum, pruefer, grund} oder None. Freigeben kann nur eine Freiprüfung; ist die letzte Prüfung
    eine Empfehlung, gilt sie also seit der Sperre."""
    if item["lock_state"] not in ("gesperrt", "verloren"):
        return None
    letzte = letzte or letzte_pruefung(item["id"])
    if not letzte or letzte["result"] != "aussondern_empfohlen":
        return None
    return {"pruefung": letzte["id"], "protokoll_id": letzte["protocol_id"] or "", "datum": letzte["inspected_on"],
            "pruefer": letzte["inspector_name"], "grund": letzte["reason"] or ""}


def aussondern_moeglich(item):
    """Darf der Materialwart jetzt aussondern (Bedingung E2 vom 25.10.2026)? {ok, grund}: nur einen gesperrten Artikel,
    dessen letzte Prüfung „instandsetzen“ oder „aussondern empfohlen“ ergab – sie liegt dann seit der Sperre, denn
    zurück in den Bestand bringt nur eine Freiprüfung; die sperrende Prüfung selbst zählt. Eine direkte Sperre nach
    Rückruf (bis 01.11.2026 auch nach Sturz oder Beschädigung) und eine Mangelmeldung brauchen so erst eine Prüfung;
    allein ein verloren gemeldeter Artikel geht ohne. So hat, was der Materialwart aussondert, vorher ein Sachkundiger
    gesehen."""
    from . import mangel

    def nein(grund):
        return {"ok": False, "grund": grund}
    if item["lock_state"] == "ausgesondert":
        return nein("Der Artikel ist schon ausgesondert.")
    if item["lock_state"] not in ("gesperrt", "verloren"):
        return nein(AUSSONDERN_NUR_GESPERRT)
    if mangel.nur_gemeldet(item["id"]):
        return nein(mangel.NUR_GEMELDET)
    if item["lock_state"] == "verloren":
        return {"ok": True, "grund": ""}
    letzte = letzte_pruefung(item["id"])
    if not letzte or letzte["result"] not in ("instandsetzen", "aussondern_empfohlen"):
        return nein(AUSSONDERN_OHNE_PRUEFUNG)
    return {"ok": True, "grund": ""}


def aussondern(iid, d, akteur):
    """Aussonderung durch den Materialwart (Recht „verwalten“, die Route prüft es) – nur, wenn aussondern_moeglich. Sie
    wird festgeschrieben und braucht daher die Unterschrift dessen, der aussondert. Gibt es eine Empfehlung des Prüfers,
    nennt das Journal sie; der Grund kommt aus der Auswahl (die Prüfung ist keine „Grundlage“ im Sinne von
    basis_inspection_id – die tragen nur Aussonderungen aus einer Prüfung vor Schritt 28)."""
    if not akteur.get("unterschrift"):
        raise Abgelehnt("Zum Aussondern fehlt deine Unterschrift – das Aussonderungsprotokoll wird damit "
                        "festgeschrieben. Bitte im Profil hinterlegen.", 403)
    art = auswahl(d.get("grund"), AUSSONDERUNGSGRUENDE, "Grund der Aussonderung")
    bemerkung = text(d, "bemerkung", "Bemerkung", 2000, einzeilig=False)
    tag = datum(d.get("datum"), "Datum") or heute().isoformat()
    if tag > heute().isoformat():
        raise Abgelehnt("Das Datum der Aussonderung liegt in der Zukunft.")
    with protokoll.dateien_sichern(), db.transaction(sofort=True):
        item = bestand.artikel(iid)
        if item["lock_state"] == "ausgesondert":
            raise Abgelehnt("Der Artikel ist schon ausgesondert.", 409)
        moeglich = aussondern_moeglich(item)
        if not moeglich["ok"]:
            raise Abgelehnt(moeglich["grund"], 409)
        aussondern_grenzen(item, tag)
        offen = offener_entwurf(iid)
        if offen:
            raise Abgelehnt(reserviert_text(offen) + " Erst die Reservierung aufheben.", 409)
        return _aussondern(item, AUSSONDERUNGSGRUENDE[art], bemerkung, tag, akteur,
                           empfehlung=aussonderung_empfohlen(item))


# --- Berichtigung ---------------------------------------------------------------------------------------

def berichtigbar(p, item=None):
    """Lässt sich diese abgeschlossene Prüfung berichtigen? {ok, grund} – grund erklärt ein Nein."""
    def nein(grund):
        return {"ok": False, "grund": grund}
    if not p["completed_at"]:
        return nein("Ein Entwurf wird weiter bearbeitet, nicht berichtigt.")
    if p["kind"] == "aussonderung" or p["result"] == "aussondern":
        return nein("Eine Aussonderung lässt sich nicht berichtigen – der Artikel bleibt ausgesondert.")
    item = item or bestand.artikel(p["item_id"])
    if item["lock_state"] == "ausgesondert":
        return nein("Der Artikel ist ausgesondert.")
    from . import mangel
    if mangel.offene_ids(item["id"]):
        return nein(mangel.NUR_NEUE_PRUEFUNG)
    # Gesperrt, ohne dass diese Prüfung gesperrt hat („instandsetzen“ bzw. seit Schritt 28 „aussondern empfohlen“): Dann
    # kam die Sperre danach (Sturz, Beschädigung, Verlust). Eine Berichtigung mit dem alten Prüftag gäbe den Artikel
    # sonst als Freiprüfung frei.
    if item["lock_state"] in ("gesperrt", "verloren") and p["result"] not in ("instandsetzen", "aussondern_empfohlen"):
        return nein("Nach dieser Prüfung wurde der Artikel gesperrt – freigeben kann ihn nur eine neue Prüfung.")
    schon = _berichtigung_von(p["id"])
    if schon:
        return nein(f"Die Berichtigung ist schon in Arbeit ({schon['pruefer']})." if schon["entwurf"] else
                    f"Schon berichtigt durch {schon['protokoll_id'] or 'eine spätere Prüfung'} – berichtigt wird "
                    "dann diese.")
    # Zeitstempel haben ganze Sekunden: Bei Gleichstand entscheidet die Kennung (AUTOINCREMENT, wächst nur).
    spaeter = db.query("SELECT 1 FROM mat_inspection WHERE item_id = ? AND id <> ? AND completed_at IS NOT NULL "
                       "AND kind <> 'aussonderung' AND (completed_at > ? OR (completed_at = ? AND id > ?)) LIMIT 1",
                       (p["item_id"], p["id"], p["completed_at"], p["completed_at"], p["id"]), one=True)
    if spaeter:
        return nein("Berichtigen lässt sich nur die letzte Prüfung des Artikels – danach wurde er erneut geprüft.")
    offen = offener_entwurf(p["item_id"])
    if offen:
        return nein(reserviert_text(offen))
    return {"ok": True, "grund": ""}


def _foto_kopieren(name):
    """Mangelfoto für die Berichtigung kopieren (Original-, Web- und Vorschaufassung) – die Berichtigung hat
    eigene Dateien, damit ihr Verwerfen die des Originals nicht mitnimmt. Liefert den neuen Namen oder ''."""
    import os
    import secrets
    import shutil
    if not name:
        return ""
    d = katalog.medien_dir()
    alt_key, ext = os.path.splitext(name)
    neu_key = secrets.token_hex(8)
    paare = [(os.path.join(d, "orig", name), os.path.join(d, "orig", neu_key + ext)),
             (os.path.join(d, "web", alt_key + ".jpg"), os.path.join(d, "web", neu_key + ".jpg")),
             (os.path.join(d, "thumb", alt_key + ".jpg"), os.path.join(d, "thumb", neu_key + ".jpg"))]
    if not os.path.isfile(paare[1][0]):
        return ""
    try:
        for quelle, ziel in paare:
            if os.path.isfile(quelle):
                shutil.copyfile(quelle, ziel)
    except OSError:
        delete_photo_files(d, neu_key + ext)
        raise Abgelehnt("Ein Foto des Originals ließ sich nicht kopieren.", 500)
    return neu_key + ext


def berichtigen(pid, d, pruefer):
    """Berichtigung einer abgeschlossenen Prüfung beginnen: ein neuer Entwurf mit allen Befunden, Fotos und
    Anhängen des Originals, demselben Prüftag und derselben Prüfart, Verweis und Grund. Das Original bleibt
    unverändert (mit seinem Protokoll) und zeigt künftig „berichtigt durch …“; die Berichtigung wird wie jede
    Prüfung festgeschrieben und wirkt dann am Artikel. Berichtigen darf nur, wer die Prüfung gemacht hat, und
    nur die letzte Prüfung eines Artikels. Liefert die Kennung des neuen Entwurfs."""
    from . import durchgang
    if not pruefer.get("urkunde"):
        raise Abgelehnt(URKUNDE_FEHLT, 403)
    grund = text(d, "grund", "Grund der Berichtigung", 300, pflicht=True)
    fotos, dateien = [], []
    try:
        with db.transaction(sofort=True):
            p = pruefung(pid)
            if p["completed_at"] and not _eigen(p, pruefer):
                raise Abgelehnt(f"Berichtigen darf nur, wer die Prüfung gemacht hat ({p['inspector_name']}). Wer "
                                "selbst prüft, macht eine neue Prüfung.", 403)
            ok = berichtigbar(p)
            if not ok["ok"]:
                raise Abgelehnt(ok["grund"], 409)
            runde = None
            if p["round_id"] and durchgang.runde(p["round_id"])["closed_on"] is None:
                runde = p["round_id"]
            ts = db.now()
            neu = db.execute(
                "INSERT INTO mat_inspection (item_id, round_id, inspector_user_id, inspector_name, inspector_certificate, "
                "form_id, form_version, inspected_on, kind, reason, remarks, usage_class, corrects_inspection_id, "
                "correction_reason, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (p["item_id"], runde, pruefer.get("id"), pruefer["name"], pruefer["urkunde"], p["form_id"],
                 p["form_version"], p["inspected_on"], p["kind"], p["reason"], p["remarks"], p["usage_class"], pid,
                 grund, ts, ts))
            for r in befunde(pid):
                foto = _foto_kopieren(r["photo"])
                if foto:
                    fotos.append(foto)
                db.execute("INSERT INTO mat_inspection_result (inspection_id, checklist_item_id, position, group_name, "
                           "untergruppe, checklist_text, editor, mandatory, expected_value, finding, value, note, photo, "
                           "signature_png, component_id, component_serials) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (neu, r["checklist_item_id"], r["position"], r["group_name"], r["untergruppe"],
                            r["checklist_text"], r["editor"], r["mandatory"], r["expected_value"], r["finding"],
                            r["value"], r["note"], foto, r["signature_png"], r.get("component_id"),
                            r.get("component_serials")))
            for a in anhaenge(pid):
                try:
                    with open(f"{anh.anhang_dir(katalog.medien_dir())}/{a['file_path']}", "rb") as fh:
                        name, summe = anh.ablegen(katalog.medien_dir(), fh.read())
                except OSError:
                    raise Abgelehnt(f"Der Anhang „{a['title']}“ des Originals fehlt im Datenverzeichnis.", 409)
                dateien.append(name)
                db.execute("INSERT INTO mat_inspection_attachment (inspection_id, kind, title, file_path, mime, pages, "
                           "sha256, uploaded_by, uploaded_by_name, uploaded_at, in_pdf) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                           (neu, a["kind"], a["title"], name, a["mime"], a["pages"], summe, a["uploaded_by"],
                            a["uploaded_by_name"], a["uploaded_at"], a["in_pdf"]))
            journal.eintragen("inspection", neu, "berichtigung_begonnen", None,
                              {"item_id": p["item_id"], "kind": p["kind"], "berichtigt": pid,
                               "protocol_id": p["protocol_id"], "grund": grund, "round_id": runde})
    except BaseException:
        for f in fotos:
            delete_photo_files(katalog.medien_dir(), f)
        for f in dateien:
            anh.entfernen(katalog.medien_dir(), f)
        raise
    return neu
