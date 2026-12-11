"""Lebenslauf eines Artikels als PDF (Lieferung 4; Konzept: „Stammdaten plus alle Prüfungen chronologisch, für
Weitergabe oder Aussonderungsnachweis“).

Auf Abruf gesetzt, nie festgeschrieben (auch nicht bei der Aussonderung): kein PDF unter DATA_DIR/pdf, kein Eintrag in
mat_inspection oder im Journal. Seit Schritt 31 (Wunsch vom 27.10.2026) bekommt jeder Abruf eine Kennung L-<jahr>-<nr>
(fortlaufend je Jahr, Zähler in mat_meta und – gegen Doppelte nach dem Zurückspielen einer Sicherung – als
Datei unter DATA_DIR/pdf/lebenslauf) und einen Prüfsummen-Stempel wie ein Protokoll (stempel.py); mat_lebenslauf
verzeichnet Kennung, Inventarnummer, Stand und die Prüfsummen – nicht, wer abgerufen hat, nicht den Inhalt, keine Datei.
So erkennt die Prüfseite (protokoll.pruefen) einen ausgegebenen Lebenslauf Byte für Byte wieder. Die Kennung wird in
einer eigenen kurzen Schreibtransaktion vergeben, gesetzt wird ohne Schreibsperre, verzeichnet in einer zweiten kurzen
Transaktion; scheitert das Setzen dazwischen, bleibt eine Lücke in den Nummern (wie bei den T-Nummern). Der Lebenslauf
nennt außerdem jedes Protokoll mit Protokoll-ID und der Prüfsumme der Datei, so lässt es sich zuordnen und ebenfalls auf
der Prüfseite prüfen. Gesetzt wird über services/pdf.py als PDF/A-3b wie die Protokolle (Vorlage
templates/material/pdf/lebenslauf.html). Gelesen wird ohne Transaktion – das Setzen hält keine Schreibsperre.

Inhalt: Stammdaten (wie im Protokoll), Zustand (Status, Sperre, Fälligkeit, wirksames Intervall, Lebensdauer,
Bemerkung), alle abgeschlossenen Prüfungen und die Aussonderung in zeitlicher Reihenfolge, die Prüfdurchgänge, in
denen der Artikel stand, und die Ereignisse aus seinem Journal mit lesbaren Beschriftungen – bei Änderungsanträgen für
Konten, die nur lesen, ohne Begründung und Namen (antrag.journal_verbergen); bei „Mangel gemeldet“ mit dem Namen des
Melders und der Mangelbeschreibung für Prüfer und Materialwart und für den Melder bei seiner eigenen Meldung, sonst
„(Person)“ ohne Text wie in der Oberfläche (_maengel, Wunsch vom 26.10.2026; Fotos nie). Dazu die Änderungen an den
Daten seines Produkts seit dem Anlegen des Artikels (PRODUKT_AKTIONEN, als „Produkt …“ – Entscheidung E8 vom 24.10.2026: Die
Material-Verwaltung pflegt Katalogprodukte weiter, jede Änderung steht im Produktjournal und im Lebenslauf der Artikel);
Rückrufe stehen in ihrem eigenen Abschnitt, Meldungen gehören zum Katalog."""
import logging
import os
import re
from datetime import date

from ... import db
from ..models import ERGEBNISSE, MATERIALARTEN
from . import bestand, heute, journal, katalog, lebensdauer, protokoll, qr, stempel, teilnummern
from . import status as st
from .beschriftung import SPERRZUSTAND, journal_zeilen
from .interval import wirksam
from .protokoll import PRUEFART_TEXT, datum_text, ortszeit, zeit_text

VORSATZ = "L"
ZAEHLER = "lebenslauf_zaehler_{jahr}"         # Schlüssel in mat_meta, je Jahr ein Zähler
ART = "Lebenslauf"                            # so nennt ihn die Prüfseite

# So viele Journaleinträge nimmt der Lebenslauf höchstens auf (journal.lesen liest die neuesten zuerst).
JOURNAL_MAX = 2000
# Einträge im Journal des Produkts, die der Lebenslauf zeigt: Stammdaten, Bild, Bestandteil-Liste (Schritt 25; „stueckliste“
# aus der Set-Funktion bis Schritt 26) – keine Rückrufe (eigener Abschnitt; ihre Seriennummernlisten nennen Artikel aller Gliederungen).
PRODUKT_AKTIONEN = ("geaendert", "bild", "stueckliste", "bestandteile")
OHNE_PROTOKOLL = "kein Protokoll – abgeschlossen vor Einführung der PDF-Protokolle"


def _tage(n):
    return f"{n} Tag" if n == 1 else f"{n} Tage"


def _intervall_text(iv):
    """Wie in der Artikelansicht: Monate, Herkunft und – wenn die Organisation länger wollte – der Hinweis darauf."""
    if not iv["monate"]:
        return "kein Intervall"
    text = f"{iv['monate']} Monate ({iv['quelle'] or ''})"
    om, hm = iv["organisation"][0], iv["hersteller"][0]
    if om and hm and om > hm:
        text += f" – {iv['organisation'][1]} wollte {om}, die Herstellervorgabe ist kürzer"
    return text


def _lebensdauer_text(item, produkt, tag):
    # Seit Schritt 41: textil und „sonstiges“ mit Lebensdauer, gerechnet aus der Nutzung (lebensdauer.py) – Verbrauch,
    # voraussichtliches Ablegedatum und maßgebliche Grenze.
    if lebensdauer.hat_lebensdauer(produkt) and item["retire_by"]:
        rest = (date.fromisoformat(item["retire_by"]) - tag).days
        if rest <= 0:
            return f"erreicht am {datum_text(item['retire_by'])}"
        ld = lebensdauer.artikel_json(item, produkt) if item["lock_state"] != "ausgesondert" else None
        if ld and ld.get("verbraucht") is not None:
            return (f"{lebensdauer._prozent_text(ld['verbraucht'])} verbraucht, ablegereif voraussichtlich "
                    f"{datum_text(item['retire_by'])} (noch {_tage(rest)}; maßgeblich: "
                    f"{lebensdauer.GRENZE_KURZ[ld['grenze']]})")
        vorgezogen = bool(item["retire_by_manual"]) and item["retire_by"] == item["retire_by_manual"]
        herkunft = "von Hand vorgezogen" if vorgezogen else f"{produkt['lifetime_years']} Jahre ab Herstellung"
        return f"{datum_text(item['retire_by'])} (noch {_tage(rest)}; {herkunft})"
    if lebensdauer.hat_lebensdauer(produkt) and not item["manufactured_on"]:
        return f"{lebensdauer.HERSTELLUNG_FEHLT} – Herstellerangabe {produkt['lifetime_years']} Jahre"
    if produkt["lifetime_years"]:
        quelle = f" ({produkt['lifetime_source']})" if produkt["lifetime_source"] else ""
        art = MATERIALARTEN.get(produkt["material_kind"], produkt["material_kind"])
        return f"Herstellerangabe {produkt['lifetime_years']} Jahre{quelle} – bei „{art}“ kein festgeschriebenes Lebensende"
    return "keine festgeschriebene Lebensdauer"


def _naechste_text(item, s):
    if s == "ausgesondert":
        return "–"
    if s == "gesperrt":
        return "setzt die Freiprüfung"
    if s == "neu":
        return "Eingangsprüfung ausstehend"
    return datum_text(item["next_due_on"]) or "keine"


# Die Kästen oben auf Seite 1 – dieselben Titel und Sätze wie die Banner der Artikelansicht (material.js: Artikelseite,
# mangelBanner, rueckrufBanner; UI/UX-Audit DP-08). Wer dort einen Satz ändert, ändert ihn hier auch –
# tests/test_ux_pdf_lebenslauf_browser.py legt beide nebeneinander.
AUSSER_DIENST = "Dieser Artikel ist außer Dienst und darf nicht mehr verwendet werden."
BIS_FREIPRUEFUNG = "bis eine Freiprüfung ihn freigibt."
LEBENSDAUER_ERREICHT = "Nicht mehr verwenden, prüfen lassen und aussondern."
NEU_EINGANG = "Die Eingangsprüfung steht aus. Bis dahin nicht einsetzen."
# Der Handlungssatz unter einer Mangelmeldung – je nachdem, ob das Konto den Artikel verwaltet (wie mangelBanner).
MANGEL_TUN = {
    True: "Nicht verwenden – beiseitelegen. Freigeben kann ihn nur ein Prüfer mit einer Prüfung („einsatzbereit“).",
    False: ("Nicht verwenden – beiseitelegen und beim Materialwart abgeben. Freigeben kann ihn nur ein Prüfer mit einer "
            "Prüfung („einsatzbereit“)."),
}
RUECKRUF_GRUND = {"gesperrt": "gesperrt", "geprueft": "nach dem Rückruf geprüft", "ausgesondert": "ausgesondert"}


def _sperr_text(item, empf):
    """Der Sperrgrund wie im Banner: „Aussonderung empfohlen“, „als verloren gemeldet (…)“ oder der gespeicherte Grund."""
    grund = item["lock_reason"] or ""
    if empf and "aussondern empfohlen" in grund:
        return "Aussonderung empfohlen"
    if item["lock_state"] == "verloren":
        m = re.fullmatch(r"Verlust(?:: ([\s\S]*))?", grund or "Verlust")
        return f"als verloren gemeldet{f' ({m.group(1)})' if m.group(1) else ''}" if m else grund
    return grund


def _hinweise(item, s, aussonderung):
    """Die Kästen oben – je Banner der Artikelansicht einer, in derselben Reihenfolge: ausgesondert, gesperrt bzw.
    Aussonderung empfohlen, je offene Mangelmeldung (Melder und Text nur, wenn das Konto sie sehen darf – wie im
    Verlauf), Lebensdauer erreicht, neu und je laufender Rückruf, der den Artikel betrifft. rot: wie die roten Banner."""
    from . import mangel, pruefung, rechte, rueckruf
    out = []
    if s == "ausgesondert":
        text = AUSSER_DIENST
        if aussonderung:
            text = (f"Ausgesondert am {datum_text(aussonderung['inspected_on'])} – {aussonderung['reason']}"
                    + (f" (Aussonderungsprotokoll {aussonderung['protocol_id']})" if aussonderung["protocol_id"] else "")
                    + ". " + text)
        return [{"titel": "AUSGESONDERT", "text": text, "rot": False}]
    empf = pruefung.aussonderung_empfohlen(item)
    empf_zeile = ""
    if empf:
        empf_zeile = (f"Empfohlen von {empf['pruefer'] or 'Prüfer'} am {datum_text(empf['datum'])}"
                      + (f" (Protokoll {empf['protokoll_id']})" if empf["protokoll_id"] else "")
                      + (f": {empf['grund']}" if empf["grund"] else "") + ". Aussondern kann der Materialwart.")
    offene = mangel.offene_json(item, mangel.darf_inhalt(item))
    verwaltet = bool(offene) and bool(rechte.rechte_artikel(item)["verwalten"])
    offene.sort(key=lambda m: m["created_at"], reverse=True)          # wie am Artikel: die neueste zuerst
    sperr_text = _sperr_text(item, empf)
    gesperrt = s == "gesperrt"
    durch_mangel = (item["lock_reason"] or "").startswith("Mangel gemeldet am ") and bool(offene)
    im_mangel = gesperrt and not durch_mangel and bool(offene)
    if gesperrt and not durch_mangel and not im_mangel:
        tun = "Taucht er wieder auf: nicht verwenden" if item["lock_state"] == "verloren" else "Nicht verwenden"
        out.append({"titel": "GESPERRT", "rot": True,
                    "text": (f"{sperr_text}. " if sperr_text else "") + f"{tun}, {BIS_FREIPRUEFUNG}"
                    + (f" {empf_zeile}" if empf_zeile else "")})
    elif empf and not im_mangel:
        out.append({"titel": "AUSSONDERUNG EMPFOHLEN", "text": empf_zeile, "rot": True})
    for i, m in enumerate(offene):
        zeilen = []
        if im_mangel and i == 0:
            zeilen.append(f"Außerdem gesperrt{f': {sperr_text}' if sperr_text else ''}." + (f" {empf_zeile}" if empf_zeile else ""))
        if m["description"]:
            zeilen.append(m["description"])
        if m["wieder_offen"]:
            jetzt = ERGEBNISSE.get(m["wieder_offen"]["ergebnis"], m["wieder_offen"]["ergebnis"])
            zeilen.append(f"Freiprüfung später berichtigt (jetzt: {jetzt}) – die Meldung ist wieder offen, die nächste "
                          "Freiprüfung hakt sie ab.")
        zeilen.append(MANGEL_TUN[verwaltet])
        out.append({"titel": f"MANGEL GEMELDET am {zeit_text(m['created_at'])}" + (f" · von {m['melder']}" if m["melder"] else ""),
                    "text": "\n".join(zeilen), "rot": True})
    if s == "lebensdauer":
        out.append({"titel": "LEBENSDAUER ERREICHT", "text": LEBENSDAUER_ERREICHT, "rot": True})
    if s == "neu":
        # „NEU – … Bis dahin nicht einsetzen.“ rot wie gesperrt (Maßnahmenplan 08.12.2026, Phase 1, F8; vorher grau).
        out.append({"titel": "NEU", "text": NEU_EINGANG, "rot": True})
    for r in rueckruf.aktive_fuer_artikel(item):
        offen = r["zustand"] != "erledigt"
        zustand = "offen – noch nicht gesperrt und nicht mit dem Rückruf geprüft" if offen else (
            "erledigt" + (f" – {RUECKRUF_GRUND[r['grund']]}" if r["grund"] in RUECKRUF_GRUND else ""))
        out.append({"titel": f"RÜCKRUF: {r['title']}", "rot": offen,
                    "text": f"Seit {ortszeit(r['created_at']).strftime('%d.%m.%Y')} · "
                            + ("alle Artikel des Produkts" if r["alle"] else "betrifft diese Seriennummer")
                            + f" · für diesen Artikel {zustand}. Beschreibung und Meldung des Herstellers unter „Rückrufe“."})
    return out


def _zustand(item, produkt, s, tag, baum_pfad):
    # Gesperrte liegen in „Gesperrt“; ihr Intervall kommt aus der Heimat (wie bei der Freiprüfung).
    heimat = bestand.heimat(item)
    return {"status": s, "status_text": st.LABEL[s],
            "sperrzustand": SPERRZUSTAND.get(item["lock_state"], item["lock_state"]) if item["lock_state"] != "frei" else "",
            "grund": item["lock_reason"] or "",
            "herkunft": baum_pfad(item["origin_folder_id"]) if item["origin_folder_id"] else "",
            "zuletzt": datum_text(item["last_inspected_on"]) or "noch nie",
            "naechste": _naechste_text(item, s),
            "intervall": "" if s == "ausgesondert" else _intervall_text(wirksam(produkt, heimat, item["interval_months"])),
            "lebensdauer": _lebensdauer_text(item, produkt, tag), "bemerkung": item["notes"] or ""}


def _pruefungen(iid):
    """Alle abgeschlossenen Prüfungen und Aussonderungen, älteste zuerst; eine Berichtigung steht hinter ihrem Original
    (gleicher Prüftag, höhere Kennung)."""
    rows = db.query("SELECT id, round_id, protocol_id, inspector_name, inspector_certificate, inspected_on, kind, result, "
                    "reason, remarks, next_due_on, corrects_inspection_id, basis_inspection_id, correction_reason, "
                    "locked_at, pdf_path, file_sha256, usage_class FROM mat_inspection WHERE item_id = ? "
                    "AND completed_at IS NOT NULL ORDER BY inspected_on, id", (iid,))
    klassen = {k["code"]: k["label"] for k in lebensdauer.klassen()}
    maengel = {r["inspection_id"]: r["n"] for r in db.query(
        "SELECT inspection_id, COUNT(*) AS n FROM mat_inspection_result WHERE finding = 'mangel' AND inspection_id IN "
        "(SELECT id FROM mat_inspection WHERE item_id = ?) GROUP BY inspection_id", (iid,))}
    runden = {r["id"]: r["title"] for r in db.query(
        "SELECT id, title FROM mat_round WHERE id IN (SELECT round_id FROM mat_inspection WHERE item_id = ?)", (iid,))}
    nach_id = {r["id"]: r for r in rows}
    durch = {r["corrects_inspection_id"]: r for r in rows if r["corrects_inspection_id"]}
    out = []
    for nr, r in enumerate(rows, start=1):
        aus = r["kind"] == "aussonderung"
        protokoll_da = bool(r["locked_at"] and r["pdf_path"])
        original = nach_id.get(r["corrects_inspection_id"])
        nachfolger = durch.get(r["id"])
        basis = nach_id.get(r["basis_inspection_id"])
        out.append({
            "nr": nr, "datum": datum_text(r["inspected_on"]), "art": PRUEFART_TEXT.get(r["kind"], r["kind"]),
            "aussonderung": aus, "pruefer": r["inspector_name"], "urkunde": r["inspector_certificate"] or "",
            "ergebnis": r["result"] or "",
            "ergebnis_text": "ausgesondert" if aus else ERGEBNISSE.get(r["result"], r["result"] or ""),
            "maengel": None if aus else maengel.get(r["id"], 0),
            "naechste": datum_text(r["next_due_on"]) or ("entfällt" if r["result"] in ("instandsetzen", "aussondern_empfohlen", "aussondern") else "–"),
            "grund": r["reason"] or "", "bemerkung": r["remarks"] or "", "durchgang": runden.get(r["round_id"], ""),
            "nutzung": klassen.get(r["usage_class"], "") if r["usage_class"] else "",
            "protokoll_id": r["protocol_id"] if protokoll_da else "", "datei_sha256": r["file_sha256"] if protokoll_da else "",
            "ohne_protokoll": OHNE_PROTOKOLL if not protokoll_da else "",
            "berichtigung_von": ({"protokoll_id": original["protocol_id"] or "(ohne Protokoll)",
                                  "datum": datum_text(original["inspected_on"]), "grund": r["correction_reason"] or ""}
                                 if original else None),
            "berichtigt_durch": (nachfolger["protocol_id"] or "(ohne Protokoll)") if nachfolger else "",
            "basis": (basis["protocol_id"] or f"Prüfung vom {datum_text(basis['inspected_on'])}") if basis else ""})
    return out, rows


def _durchgaenge(iid, baum_pfad):
    """Die Prüfdurchgänge, in denen der Artikel stand – mit dem, was darin aus ihm wurde."""
    runden = db.query("SELECT r.id, r.title, r.folder_id, r.opened_on, r.closed_on, r.aborted, r.protocol_id, r.locked_at, "
                      "r.pdf_path, r.file_sha256, ri.excluded_reason, ri.excluded_by_name, ri.excluded_at "
                      "FROM mat_round_item ri JOIN mat_round r ON r.id = ri.round_id WHERE ri.item_id = ? "
                      "ORDER BY r.opened_on, r.id", (iid,))
    geprueft = {}
    for x in db.query("SELECT round_id, result, inspected_on FROM mat_inspection WHERE item_id = ? AND round_id IS NOT NULL "
                      "AND completed_at IS NOT NULL ORDER BY completed_at, id", (iid,)):
        geprueft[x["round_id"]] = x                      # die letzte zählt (auch eine Berichtigung)
    out = []
    for r in runden:
        x = geprueft.get(r["id"])
        if x:
            darin = f"geprüft am {datum_text(x['inspected_on'])} – {ERGEBNISSE.get(x['result'], x['result'])}"
        elif r["excluded_reason"]:
            darin = (f"ausgenommen: {r['excluded_reason']} ({r['excluded_by_name']}, "
                     f"{ortszeit(r['excluded_at']).strftime('%d.%m.%Y') if r['excluded_at'] else ''})")
        elif r["closed_on"]:
            darin = "nicht geprüft"
        else:
            darin = "noch offen"
        if not r["closed_on"]:
            zeitraum = f"seit {datum_text(r['opened_on'])}, läuft"
        else:
            zeitraum = (f"{datum_text(r['opened_on'])} bis {datum_text(r['closed_on'])}"
                        + (" (abgebrochen)" if r["aborted"] else ""))
        da = bool(r["locked_at"] and r["pdf_path"])
        out.append({"titel": r["title"], "ordner": baum_pfad(r["folder_id"]), "zeitraum": zeitraum, "darin": darin,
                    "protokoll_id": r["protocol_id"] if da else "", "datei_sha256": r["file_sha256"] if da else "",
                    "ohne_protokoll": "" if da or not r["closed_on"] else OHNE_PROTOKOLL})
    return out


def _rueckrufe(item):
    """Rückrufe zum Produkt, die den Artikel betreffen (services/rueckruf.py) – mit dem Zustand für ihn, solange sie
    laufen, und dem Vermerk, wenn sie beendet sind."""
    from . import rueckruf
    zustaende = {"gesperrt": "erledigt – gesperrt", "ausgesondert": "erledigt – ausgesondert",
                 "geprueft": "erledigt – nach dem Rückruf geprüft"}
    out = []
    for r in rueckruf.fuer_lebenslauf(item):
        if r.get("frueheres_produkt"):
            stand = (f"betraf den Artikel mit dem früheren Produkt {r['frueheres_produkt']} (bis "
                     f"{zeit_text(r['bis'])})" + (f"; beendet am {zeit_text(r['closed_at'])}" if r["closed_at"] else ""))
        elif r["closed_at"]:
            stand = f"beendet am {zeit_text(r['closed_at'])}" + (f" von {r['closed_by_name']}" if r["closed_by_name"] else "")
        elif r["zustand"] == "offen":
            stand = "läuft – für diesen Artikel offen (seit er betroffen ist weder geprüft noch gesperrt)"
        else:
            stand = "läuft – für diesen Artikel " + zustaende.get(r["grund"], "erledigt")
        out.append({"titel": r["title"], "angelegt": zeit_text(r["created_at"]), "von": r["created_by_name"] or "–",
                    "betrifft": "alle Artikel des Produkts" if r["alle"] else "betrifft diese Seriennummer",
                    "beschreibung": r["description"], "link": r["url"], "stand": stand, "vermerk": r["close_note"]})
    return out


def _maengel(item):
    """Meldungen, deren Inhalt das Konto sehen darf – wie in der Oberfläche (mangel.sichtbare_inhalte)."""
    from . import mangel
    return mangel.sichtbare_inhalte(item)


def daten(iid, stand=None):
    """Alle Werte für die Vorlage, fertig formatiert. stand: Zeitpunkt (UTC, wie db.now()), Vorgabe jetzt; die Kennung
    trägt rendern() nach (dokument.kennung)."""
    item = bestand.artikel(iid)
    produkt = katalog.produkt(item["product_id"])
    tag = heute()
    s = st.status(item, tag)
    pfade = {}

    def baum_pfad(fid):
        if fid not in pfade:
            pfade[fid] = protokoll._pfad_text(fid)
        return pfade[fid]

    pruefungen, rows = _pruefungen(iid)
    aussonderung = next((r for r in reversed(rows) if r["kind"] == "aussonderung"), None)
    verweise = {r["id"]: r["protocol_id"] for r in db.query(
        "SELECT id, protocol_id FROM mat_inspection WHERE item_id = ? AND protocol_id IS NOT NULL", (iid,))}
    eintraege = journal.lesen([("item", iid)], grenze=JOURNAL_MAX + 1)     # einer mehr: Wurde gekürzt?
    # Produktänderungen je Produkt nur aus der Zeit, in der der Artikel es hatte (journal.produkt_zeitraeume).
    for z in journal.produkt_zeitraeume(item):
        eintraege += [e for e in journal.lesen([("product", z["product_id"])], grenze=JOURNAL_MAX + 1)
                      if e["action"] in PRODUKT_AKTIONEN and e["created_at"] >= item["created_at"]
                      and journal.im_zeitraum(e, z)]
    eintraege.sort(key=lambda e: e["id"], reverse=True)
    gekuerzt = len(eintraege) > JOURNAL_MAX
    eintraege = eintraege[:JOURNAL_MAX]                                      # die neuesten zuerst – der älteste fällt weg
    # Änderungsanträge: Begründung, Namen, Anmerkung und Ablehnungsgrund nur für Materialwart und Prüfer – wie die
    # Antragsansicht und der Verlauf am Artikel (Prüfung vom 21.10.2026).
    from . import antrag
    if not antrag.darf_beantragen(item):
        antrag.journal_verbergen(eintraege)
    return {
        "dokument": {"art": "lebenslauf", "titel": "Lebenslauf", "stand": zeit_text(stand or db.now()), "kennung": "",
                     "plattform": qr.anzeige(qr.basis()).split("://", 1)[-1], "pruefseite": protokoll.pruefseite(),
                     "demo": bestand.ist_demo(iid)},
        "artikel": protokoll._artikel(item, produkt, item["folder_id"]),
        # Bestandteil-Liste des Produkts (Schritt 25, F3 a) mit den Seriennummern dieses Artikels – der heutige Stand; was
        # am Prüftag galt, steht im jeweiligen Protokoll. Nicht in protokoll._artikel: sonst stünde es im Prüfprotokoll.
        "bestandteile": teilnummern.pdf_zeilen(item),
        "zustand": _zustand(item, produkt, s, tag, baum_pfad),
        "hinweise": _hinweise(item, s, aussonderung),
        "pruefungen": pruefungen,
        "durchgaenge": _durchgaenge(iid, baum_pfad),
        "rueckrufe": _rueckrufe(item),
        "ereignisse": journal_zeilen(list(reversed(eintraege)), verweise, mit_entitaet={"product"},
                                     maengel=_maengel(item), pdf=True),
        "ereignisse_gekuerzt": gekuerzt,
    }


def _zaehler_ordner():
    """DATA_DIR/pdf/lebenslauf – neben den Protokollen: Beim Zurückspielen einer Sicherung wird pdf/ nur ergänzt, nie
    überschrieben oder geleert (README „Zurückspielen“), und dev-zuruecksetzen räumt es mit den Protokollen weg."""
    return os.path.join(protokoll.ablage(), "lebenslauf")


def _zaehler_datei(jahr):
    """Die höchste Nummer des Jahres laut Zählerdatei (0, wenn keine da ist). Die Datei ist leer, ihr Name ist die
    zuletzt vergebene Kennung – nach dem Zurückspielen liegen dort auch die Namen aus der Sicherung, es zählt die höchste."""
    muster = re.compile(rf"{VORSATZ}-{jahr}-(\d{{6,}})")
    try:
        namen = os.listdir(_zaehler_ordner())
    except OSError:
        return 0
    return max((int(m.group(1)) for m in map(muster.fullmatch, namen) if m), default=0)


def _zaehler_schreiben(jahr, kennung):
    """Die eben vergebene Kennung als leere Datei ablegen und die älteren desselben Jahres löschen. Scheitert das (etwa
    ein schreibgeschütztes Volume), geht der Abruf trotzdem – dann schützt nur noch die Datenbank vor Doppelten."""
    ordner = _zaehler_ordner()
    try:
        os.makedirs(ordner, exist_ok=True)
        with open(os.path.join(ordner, kennung), "a"):
            pass
        for name in os.listdir(ordner):
            if name != kennung and name.startswith(f"{VORSATZ}-{jahr}-"):
                os.remove(os.path.join(ordner, name))
    except OSError as exc:
        logging.getLogger(__name__).warning("Zählerdatei für Lebensläufe nicht geschrieben (%s): %s", kennung, exc)


def kennung_vergeben(stand):
    """Die nächste Kennung L-<jahr>-<nr> (Jahr des Stands in deutscher Zeit) – in einer eigenen, kurzen
    Schreibtransaktion. Der Zähler steht in mat_meta; die höchste verzeichnete Nummer des Jahres zählt mit, falls er
    fehlt oder zurückliegt, und ebenso die Zählerdatei unter DATA_DIR/pdf/lebenslauf: Nach dem Zurückspielen einer
    Sicherung kennt die Datenbank die seither ausgegebenen Kennungen nicht mehr – die Datei schon (Prüfung nach dem
    Merge, Befund 1). Geschrieben wird sie unter der Schreibsperre, also nie von zwei Prozessen zugleich."""
    jahr = ortszeit(stand).year
    schluessel = ZAEHLER.format(jahr=jahr)
    vorsatz = f"{VORSATZ}-{jahr}-"
    with db.transaction(sofort=True):
        zeile = db.query("SELECT wert FROM mat_meta WHERE schluessel = ?", (schluessel,), one=True)
        hoechste = db.query("SELECT MAX(CAST(substr(kennung, ?) AS INTEGER)) AS n FROM mat_lebenslauf WHERE kennung LIKE ?",
                            (len(vorsatz) + 1, vorsatz + "%"), one=True)["n"] or 0
        n = max(int(zeile["wert"]) if zeile else 0, hoechste, _zaehler_datei(jahr)) + 1
        db.execute("INSERT INTO mat_meta (schluessel, wert) VALUES (?, ?) "
                   "ON CONFLICT(schluessel) DO UPDATE SET wert = excluded.wert", (schluessel, str(n)))
        _zaehler_schreiben(jahr, f"{vorsatz}{n:06d}")
    return f"{vorsatz}{n:06d}"


def stempel_zeilen(kennung, n, summe):
    """Zwei Zeilen wie beim Protokoll (protokoll.stempel_zeilen), die Kennung vorn – jede bleibt unter
    pdf.STEMPEL_ZEICHEN."""
    return [f"{ART} {kennung} · {stempel.stempel_text(n, summe)}",
            f"nachrechnen: head -c {n} datei.pdf | sha256sum · prüfen: {protokoll.pruefseite()}"]


def rendern(iid):
    """(PDF als bytes, Inventarnummer, Kennung): setzen, Kennung vergeben, stempeln und in mat_lebenslauf verzeichnen.
    Die Datei selbst wird nicht gespeichert."""
    from . import pdf
    stand = db.now()
    d = daten(iid, stand)
    kennung = kennung_vergeben(stand)
    d["dokument"]["kennung"] = kennung
    basis = pdf.rendern("lebenslauf", d)
    n, summe = len(basis), stempel.sha256(basis)
    fertig = stempel.stempeln(basis, pdf.stempelvorlage(stempel_zeilen(kennung, n, summe)), kennung, art=ART)
    inventarnummer = d["artikel"]["inventarnummer"]
    with db.transaction(sofort=True):
        db.execute("INSERT INTO mat_lebenslauf (kennung, inventory_no, stand, pdf_sha256, pdf_hashed_bytes, file_sha256) "
                   "VALUES (?,?,?,?,?,?)", (kennung, inventarnummer, stand, summe, n, stempel.sha256(fertig)))
    return fertig, inventarnummer, kennung
