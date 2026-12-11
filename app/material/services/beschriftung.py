"""Lesbare Beschriftungen des Journals für PDF und Export – das Python-Gegenstück zu FELD, AKTION, ENTITAET und
wert() in static/material.js. Wer dort eine Beschriftung ergänzt, ergänzt sie hier auch: Oberfläche und
Lebenslauf-PDF sollen dasselbe Wort für dasselbe Feld benutzen.

Was hier nicht steht, erscheint mit seinem technischen Namen – wie in der Oberfläche.

Betroffene stehen im Journal nur als Kontoverweis („konto“, Phase 2); das PDF nennt sie nie – nicht einmal den Namen,
den journal.lesen beim Lesen auflöst: Dort steht „(Person)“. Der Lebenslauf geht weiter, an wen er auch geht.

Bei „Mangel gemeldet“ nennt der Lebenslauf seit dem 26.10.2026 (Wunsch des Nutzers) den Melder und die Beschreibung der
Meldung – nach derselben Regel wie die Oberfläche: für Prüfer und Materialwart des Artikels (mangel.darf_inhalt) und für
den Melder bei seiner eigenen Meldung (journal_zeilen, maengel). Für alle anderen bleibt es bei „(Person)“ ohne Text –
der Melder kann die zugeordnete Person sein (Phase 3 · L1). Fotos stehen nie im PDF."""
import json
import re

from ..models import ANHANGARTEN, ERGEBNISSE, MATERIALARTEN, NUTZUNGSKLASSEN, ORDNERARTEN, PRUEFARTEN
from . import laenge_text
from .protokoll import PRUEFART_TEXT, datum_text, zeit_text

FELD = {
    "manufacturer": "Hersteller", "model": "Modell", "article_no": "Artikelnummer", "norm": "Norm",
    "material_kind": "Materialart", "interval_months": "Prüfintervall (Monate)", "lifetime_years": "Lebensdauer (Jahre)",
    "lifetime_source": "Fundstelle Lebensdauer", "description": "Beschreibung", "category_id": "Kategorie", "image": "Bild",
    "serial_no": "Seriennummer", "serial_generated": "Seriennummer vom System", "inventory_no": "Inventarnummer",
    "manufactured_on": "Herstellung", "purchased_on": "Kauf", "first_use_on": "Erstgebrauch", "retire_by": "Lebensende",
    "next_due_on": "Nächste Prüfung", "notes": "Bemerkung", "folder_id": "Ordner", "ordner": "Ordner",
    "product_id": "Produkt", "name": "Name", "kind": "Art", "parent_id": "Oberordner", "pfad": "Ablage", "photo": "Foto",
    "title": "Titel", "version": "Version", "valid_from": "Gültig ab", "withdrawn_on": "Zurückgezogen ab",
    "active": "Aktiv", "punkte": "Prüfpunkte", "default_material_kind": "Materialart (Vorgabe)",
    "default_interval_months": "Prüfintervall (Vorgabe)", "default_lifetime_years": "Lebensdauer (Vorgabe)",
    "recht_material": "Stufe Materialablage", "mat_pruefer": "Prüfer", "mat_katalog": "Katalogpfleger",
    "urkundennummer": "Urkundennummer", "system_kind": "Systemordner", "url": "Adresse", "file_path": "Datei",
    "sha256": "SHA-256", "size": "Größe", "lock_state": "Sperrzustand", "lock_reason": "Grund der Sperre",
    "origin_folder_id": "Herkunftsordner", "herkunft": "Herkunftsordner", "last_inspected_on": "Zuletzt geprüft",
    "pruefung": "Prüfung", "ergebnis": "Ergebnis", "art": "Art", "grund": "Grund", "datum": "Datum",
    "aussonderung": "Aussonderung", "pruefer": "Prüfer", "result": "Ergebnis", "inspected_on": "Prüftag",
    "reason": "Grund", "maengel": "Mängel", "item_id": "Artikel Nr.", "round_id": "Durchgang Nr.",
    "form_id": "Formular Nr.", "form_version": "Formularversion", "inspector_name": "Prüfer", "begonnen": "begonnen",
    "seiten": "Seiten", "dateien": "Dateien", "basis": "aus Prüfung", "empfehlung": "empfohlen in Prüfung", "erledigt": "erledigt",
    "ausgenommen": "ausgenommen", "links": "Links", "fotos": "Fotos", "note": "Bemerkung", "answer": "Antwort",
    "status": "Status", "von": "Kopie von Produkt Nr.", "kopie_von": "Kopie von Dokument Nr.",
    "dokumente": "Dokumente übernommen", "protocol_id": "Protokoll-ID", "pdf_sha256": "Prüfsumme",
    "pdf_hashed_bytes": "Bytes", "file_sha256": "Prüfsumme der Datei", "anhaenge_angefuegt": "Anhänge angefügt",
    "login": "Anmeldung", "berichtigung": "Berichtigung", "berichtigt": "berichtigt", "unterschrift": "Unterschrift",
    "nicht_geprueft": "nicht geprüft", "uid": "Katalogkennung", "rueckruf": "Rückruf Nr.", "serials": "Seriennummern",
    "mail": "Mail an Materialwarte und Prüfer", "close_note": "Vermerk",
    # Phase 2: Freigaben je Ordner und Personenzuordnung
    "freigabe": "Freigabe Nr.", "konto": "Person", "recht": "Recht", "bis": "bis", "notiz_geaendert": "Notiz geändert",
    # Phase 2 · Lieferung 2: Erinnerungen
    "reminders_off": "Erinnerungsmails aus",
    # Schritt 40: Gliederung aus „Fälligkeiten je Ordner“ ausblenden
    "overview_off": "In „Fälligkeiten je Ordner“ ausgeblendet",
    # Phase 2 · Lieferung 3: Bestandsimport und Prüfanleitung aus dem Wiki
    "bestandsimport": "Bestandsimport Nr.", "datei": "Datei", "zeile": "Zeile", "zeilen": "Zeilen",
    "artikel_angelegt": "Artikel angelegt", "schon_im_bestand": "schon im Bestand", "nacharbeit": "Nacharbeit (Zeilen)",
    "ersetzt": "neu eingelesen (Zeilen)", "aus_nacharbeit": "aus der Nacharbeit",
    "liste_inventarnummer": "bisherige Inventarnummer", "liste_zuletzt_geprueft": "zuletzt geprüft laut Liste",
    "liste_naechste_pruefung": "nächste Prüfung laut Liste", "seite": "Seite der Strömipedia Nr.",
    # Phase 3 · Lieferung 1: Mangelmeldung
    "mangel": "Mangelmeldung Nr.",
    "mangelbeschreibung": "Mangelbeschreibung",
    # Änderungsanträge an festen Stammdaten (Entscheidungen vom 21.10.2026)
    "antrag": "Änderungsantrag Nr.", "begruendung": "Begründung", "beantragt_von": "beantragt von",
    "anmerkung": "Anmerkung", "ablehnung": "Begründung der Ablehnung", "feld": "Feld",
    "rueckruf_nicht_mehr": "Rückruf trifft ihn nicht mehr", "rueckruf_neu": "Rückruf trifft ihn jetzt",
    "rueckruf_wieder_offen": "Rückruf wieder offen (erneut prüfen)",
    # Artikellänge (Schritt 20)
    "length_m": "Länge (m)", "items_have_length": "Artikel haben eine Länge",
    # Änderungsanträge an alle Stammdaten (Schritt 23): das von Hand vorgezogene Lebensende
    "retire_by_manual": "Lebensende (von Hand vorgezogen)",
    # Sets (Schritt 21 bis zum Rückbau in Schritt 26) – nur noch zum Lesen alter Einträge (Altbestand vor Schritt 26)
    "is_set": "Set", "bestandteile": "Bestandteile", "teile": "Teile", "set": "Set Nr.",
    "set_inventar": "Set", "stueckliste": "Stückliste übernommen",
    # Sets anlegen und Stückliste übertragen (Schritt 22, Wunsch vom 24.10.2026); Set-Meldung (S8)
    "fehlt": "fehlt", "nicht_in_stueckliste": "nicht mehr in der Stückliste", "set_teile": "Teile des Sets",
    # Sperren, Set prüfen und Austausch im Set (Schritt 21, Paket K2)
    "lock_cause": "Sperrursache", "teil": "Teil", "verbleib": "Verbleib", "gesamtergebnis": "Gesamtergebnis",
    "freigegeben": "freigegeben", "gruende": "Gründe", "lauf": "Set-Prüfung Nr.", "set_lauf_id": "Set-Prüfung Nr.",
    "set_grund": "Anlass der Set-Sperre", "bestandteil": "Bestandteil", "bestaetigt": "Austausch bestätigt",
    "ersetzt_teil": "ersetzt Teil", "austausch": "Austausch laut Hersteller möglich", "hinweis": "Hinweis",
    "geprueft": "abgeschlossene Prüfungen",
    # Sets, Teil 2 (L2b): vorhandenen Artikel einsetzen, „Bestandteil ersetzt“
    "vorhanden": "vorhandener Artikel", "bemerkung": "Bemerkung",
    # „position“: Nummer der Position in der Stückliste; „slot“ (die interne Kennung) schrieb nur der Stand vor der
    # Nachbesserung (Browser B1) – solche Einträge sagen ehrlich, was die Zahl ist.
    "position": "Position", "slot": "Kennung der Position",
    # Produkt am Artikel ändern (Feintuning, L2b Nr. 29): der lesbare Name neben der Kennung
    "produkt": "Produkt",
    # Bestandteil-Liste an normalen Produkten und Seriennummern der Bestandteile (Schritt 25)
    "bestandteil_nummern": "Seriennummern der Bestandteile",
    # Set-Protokolle im Prüfdurchgang (Schritt 27): am Durchgang beim Festschreiben
    "set_protokolle": "Set-Protokolle",
    # Prüfformular eines anderen Produkts übernehmen (Schritt 35) – nur noch zum Lesen alter Einträge
    "formular_von": "Prüfformular von Produkt Nr.",
    # Formular-Pool (Schritt 38): Formular, Heimat, Zuweisungen
    "formular": "Prüfformular", "formular_id": "Prüfformular Nr.", "heimat": "im Pool von", "entstanden": "entstanden aus",
    "versionen": "Versionen", "titel": "Titel", "kategorie": "Kategorie", "bisher": "bisher", "vorlage": "Vorlage Nr.",
    # Recherche per Claude API an einer Produktmeldung (21.11.2026, entity „recherche“)
    "domains": "Herstellerseiten", "bemerkung_mit": "Bemerkung mitgeschickt", "ki_modell": "Modell (Claude API)",
    "effort": "Aufwand", "ki_lauf": "Recherche Nr.", "belegt": "vorbelegte Felder", "produkte": "Produkte",
    # Recherche im Produktdialog (22.11.2026, „Recherche übernommen“ nach „Anlegen“)
    "ausfuehrung": "Ausführung", "felder": "übernommene Felder",
    # Lebensdauer nach Nutzung (Schritt 41): Angabe an der Prüfung, Startklasse am Ordner, Wertetabelle
    "usage_class": "Nutzung", "usage_start_class": "Startklasse", "retire_by_calc": "Ablegedatum (Rechnung)",
    "lifetime_consumed": "Lebensdauer verbraucht", "code": "Nutzungsklasse", "artikel": "Artikel",
}
AKTION = {
    "angelegt": "angelegt", "geaendert": "geändert", "geloescht": "gelöscht", "verschoben": "verschoben",
    "bild": "Bild geändert", "foto": "Foto geändert", "neue_version": "neue Version", "zurueckgezogen": "zurückgezogen",
    "aktiviert": "aktiviert", "deaktiviert": "deaktiviert", "lebensende": "Lebensende nachgezogen", "rollen": "Rollen",
    "begonnen": "Prüfung begonnen", "abgeschlossen": "Prüfung abgeschlossen", "verworfen": "Prüfung verworfen",
    "reservierung_freigegeben": "Reservierung aufgehoben", "geprueft": "geprüft", "freigeprueft": "freigeprüft",
    "gesperrt": "gesperrt", "ausgesondert": "ausgesondert", "anhang": "Anhang", "anhang_entfernt": "Anhang entfernt",
    "eroeffnet": "Durchgang eröffnet", "ausgenommen": "ausgenommen", "einbezogen": "wieder einbezogen",
    "aufgenommen": "in den Durchgang aufgenommen",
    "geschlossen": "Durchgang abgeschlossen", "faelligkeit": "Fälligkeit vorgezogen", "umbenannt": "umbenannt",
    "eingepflegt": "eingepflegt", "abgelehnt": "abgelehnt", "variante": "als Variante angelegt",
    "festgeschrieben": "festgeschrieben", "berichtigt": "berichtigt", "berichtigung_begonnen": "Berichtigung begonnen",
    "unterschrift": "Unterschrift geändert", "urkundennummer": "Urkundennummer geändert",
    "abgebrochen": "Durchgang abgebrochen",
    "rueckruf": "Rückruf angelegt", "rueckruf_beendet": "Rückruf beendet",
    "freigabe_erteilt": "Freigabe erteilt", "freigabe_geaendert": "Freigabe geändert",
    "freigabe_entzogen": "Freigabe entzogen", "freigabe_entfernt": "Freigabe entfernt",
    "freigabe_abgelaufen": "Freigabe abgelaufen",
    # Im Lebenslauf ohne Namen: Wem der Artikel zugeordnet war, gehört nicht in ein Dokument zur Weitergabe.
    "zugeordnet": "Zuordnung geändert", "zuordnung_geloest": "Zuordnung geändert",
    # „wiki“: Altbestand der Prüfanleitung aus dem Wiki (entfernt am 04.11.2026), nur zum Lesen.
    "bestandsimport": "Bestandsimport", "nacharbeit_uebernommen": "Nacharbeit übernommen",
    "nacharbeit_verworfen": "Nacharbeit verworfen", "wiki": "Prüfanleitung (Strömipedia) geändert",
    "mangel_gemeldet": "Mangel gemeldet",
    "antrag_gestellt": "Änderung beantragt", "antrag_bestaetigt": "Änderung bestätigt (Antrag)",
    "antrag_abgelehnt": "Änderungsantrag abgelehnt", "antrag_zurueckgezogen": "Änderungsantrag zurückgezogen",
    "laenge_geaendert": "Länge geändert",
    # Sets (Schritt 21 bis 26) – nur noch zum Lesen alter Einträge (Altbestand vor Schritt 26)
    "set_angelegt": "Set mit Teilen angelegt", "stueckliste": "Stückliste geändert",
    "set_gesperrt": "mit dem Set gesperrt", "set_frei": "mit dem Set freigegeben", "teil_gesperrt": "Teil gesperrt",
    "teil_entnommen": "Teil entnommen", "teil_eingesetzt": "Teil eingesetzt", "teil_geloescht": "Teil gelöscht",
    "entnommen": "aus dem Set entnommen", "set_lauf_eroeffnet": "Set-Prüfung begonnen",
    "set_lauf_abgebrochen": "Set-Prüfung abgebrochen", "set_geprueft": "Set geprüft",
    "set_lauf_geaendert": "Set-Prüfung aus dem Durchgang gelöst",
    "eingesetzt": "in ein Set eingesetzt", "aus_set_geloest": "aus dem Set gelöst (Set aufgelöst)",
    "bestandteil_ersetzt": "Bestandteil ersetzt", "produkt_geaendert": "Produkt geändert",
    "stueckliste_uebertragen": "Stückliste übertragen",
    "nicht_in_stueckliste": "steht nicht mehr in der Stückliste des Sets",
    # Nachbesserung Sets (25.10.2026): Position gibt es noch, nur weniger Stück – welches herauskommt, wählt der Wart.
    "anzahl_verringert": "Anzahl in der Stückliste des Sets verringert – ein Stück zu entnehmen",
    # Schritt 25: Bestandteil-Liste eines Produkts und Seriennummern der Bestandteile am Artikel
    "bestandteile": "Bestandteile geändert", "bestandteil_nummern": "Seriennummern der Bestandteile geändert",
    # Schritt 26: Rückbau der Set-Funktion (Migration) – am früheren Set-Artikel
    "set_rueckbau": "Set aufgelöst – die Teile sind eigene Artikel (Schritt 26)",
    # Schritt 35: Prüfformular eines anderen Produkts übernehmen – am übernehmenden Produkt (nur noch alte Einträge)
    "formular_uebernommen": "Prüfformular übernommen", "formular_geloest": "Übernahme des Prüfformulars gelöst",
    # Schritt 38: Formular-Pool – am Formular, am Produkt und an der Kategorie
    "zugewiesen": "zugewiesen", "zuweisung_geloest": "Zuweisung gelöst",
    "formular_zugewiesen": "Prüfformular zugewiesen", "formular_zuweisung_geloest": "Zuweisung des Prüfformulars gelöst",
    "standard_gesetzt": "Standard-Prüfformular gesetzt", "standard_geloest": "Standard-Prüfformular gelöst",
    # Recherche per Claude API an einer Produktmeldung (21.11.2026)
    "recherche_gestartet": "Recherche gestartet", "recherche_beendet": "Recherche beendet",
    "recherche_uebernommen": "Recherche übernommen", "recherche_nachgeladen": "Recherche nachgeladen",
    # Lebensdauer nach Nutzung (Schritt 41): „Lebensdauer neu berechnen“ an der Wertetabelle
    "neu_berechnet": "Lebensdauer neu berechnet",
}
ENTITAET = {"item": "Artikel", "product": "Produkt", "document": "Dokument", "form": "Formular", "folder": "Ordner",
            "category": "Kategorie", "user": "Konto", "inspection": "Prüfung", "round": "Durchgang",
            "request": "Produktmeldung", "formular": "Prüfformular", "recherche": "Recherche (Claude API)",
            # Läufe ohne Meldung (Reiter „Recherche“ im Produktdialog, 22.11.2026) – Kennung des Laufs
            "ki_lauf": "Recherche (Claude API)",
            # Wertetabelle der Nutzungsklassen (Schritt 41) – Kennung = Position, 0 = die ganze Tabelle
            "usage_class": "Nutzungsklasse"}
# Wie PRUEFART_KURZ in material.js: im Journal kurz („periodisch“ statt „periodische Prüfung“).
PRUEFART_KURZ = PRUEFARTEN
SPERRZUSTAND = {"frei": "frei", "gesperrt": "gesperrt", "verloren": "verloren (gesperrt)", "ausgesondert": "ausgesondert"}
RECHT = {"lesen": "lesen", "pruefen": "prüfen", "verwalten": "verwalten"}
PERSON = "(Person)"
# „mat_katalog“ bleibt für alte Einträge stehen (das Häkchen gibt es seit Schritt 10 nicht mehr).
_JA_NEIN = ("serial_generated", "active", "mat_pruefer", "mat_katalog", "notiz_geaendert", "reminders_off", "overview_off",
            "items_have_length", "aus_nacharbeit", "is_set", "freigegeben", "bemerkung_mit")
# Werte der Set-Felder (Schritt 21, K2; Altbestand vor Schritt 26) – wie wert() in material.js.
SET_WERTE = {"lock_cause": {"eigen": "eigener Grund", "set": "mit dem Set"},
             "verbleib": {"aussondern": "mit aussondern", "weiterfuehren": "entnommen und weitergeführt"},
             "gesamtergebnis": {"einsatzbereit": "einsatzbereit", "gesperrt": "nicht einsatzbereit – Set gesperrt",
                                "ausgesondert": "Set ausgesondert"},
             "set_grund": {"unvollstaendig": "unvollständig", "tausch": "Teil getauscht oder eingesetzt",
                           "ausgesondert": "Set ausgesondert", "bestandteil": "Bestandteil ersetzt – Set prüfen",
                           "stueckliste": "Stückliste übertragen"},
             "austausch": {"ja": "ja", "nein": "nein", "nicht_belegt": "nicht belegt"}}
# Stufe in der Materialablage – mit der Zahl dahinter: Einträge vor „Migration Schritt 10“ meinten die Stufen aus Phase 1
# (1 Führungskraft, 2 Materialwart), die Zahl hält das eindeutig. Vor Schritt 33 (Stufe Redakteur) stand die Verwaltung
# als 2 im Journal, seitdem als 3 – beides heißt Verwaltung (einen Redakteur gibt es in der Materialablage nicht). Das
# Journal bleibt, wie es ist; nur die Beschriftung kennt beide Zahlen (ebenso material.js).
STUFE_MATERIAL = {0: "kein Zugriff", 1: "Mitglied", 2: "Verwaltung", 3: "Verwaltung"}
_VERWEISE = ("pruefung", "aussonderung", "basis", "empfehlung", "berichtigung", "berichtigt")
# Im Lebenslauf-PDF (journal_zeilen mit pdf=True, UI/UX-Audit DP-10): Kennungen in Monospace wie überall im PDF, Namen
# und Pfade ohne Silbentrennung (DP-11), Bild und Foto ohne den internen Dateinamen – die Aktion sagt „Bild geändert“.
_KENNUNG_FELDER = _VERWEISE + ("protocol_id",)
_KENNUNG = re.compile(r"[A-Z]-\d{4}-\d{6,}")
_NAMEN_FELDER = ("ordner", "herkunft", "pfad", "produkt", "name", "kategorie", "heimat", "manufacturer", "model",
                 "inspector_name", "pruefer")
_DATEI_FELDER = ("image", "photo")
# Nutzungsklassen (Schritt 41): Codes und Bezeichnungen stehen fest (Trigger mat_usage_class_fest) – wie NUTZUNG in
# material.js.
NUTZUNG = {code: label for code, label, _, _ in NUTZUNGSKLASSEN}
_NUTZUNG_FELDER = ("usage_class", "usage_start_class", "code")


def feld_name(feld, eintrag):
    """Die Beschriftung eines Feldes in einem Journaleintrag – wie feldName() in material.js. „description“ ist am
    Produkt der kurze Zusatz hinter dem Namen und heißt dort seit dem Wunsch vom 18.10.2026 „Bemerkung“; an Ordnern und
    in den Einträgen eines Rückrufs (auch sie stehen am Produkt) bleibt es die Beschreibung."""
    if (feld == "description" and eintrag.get("entity") == "product"
            and not str(eintrag.get("action")).startswith("rueckruf")):
        return "Bemerkung"
    return FELD.get(feld, feld)


def _ist_datumsfeld(feld):
    return feld.endswith("_on") or feld in ("valid_from", "retire_by", "retire_by_manual", "retire_by_calc", "datum",
                                            "begonnen", "bis")


def _listen_wert(x):
    """Ein Listeneintrag im Journal als Text – wie listenWert() in material.js: Text bleibt Text; Sets
    schreiben Objekte – die Teile beim Anlegen eines Sets ({inventory_no, serial_no, bestandteil}) und die Positionen
    einer Stückliste ({bezeichnung, anzahl, einzeln, austausch}); seit Schritt 25 die Seriennummern der Bestandteile
    ({bestandteil, seriennummer}). Sie erscheinen als Satz statt als Python-Darstellung.
    Ein eingesetzter vorhandener Artikel (L2b, „vorhanden“) sagt es dazu."""
    if not isinstance(x, dict):
        return str(x)
    if x.get("inventory_no"):
        return (x["inventory_no"] + (f" (SN {x['serial_no']})" if x.get("serial_no") else "")
                + (f" – {x['bestandteil']}" if x.get("bestandteil") else "")
                + (", vorhandener Artikel" if x.get("vorhanden") else ""))
    if "seriennummer" in x and "bestandteil" in x:
        # Seriennummer eines Bestandteils (Schritt 25): „Tasche (Stück 1 von 2): A1“ – ohne Nummer „–“.
        return f"{x['bestandteil']}: {x['seriennummer'] or '–'}"
    if "bezeichnung" in x:
        return (f"{x.get('anzahl') or 1} × {x['bezeichnung']}" + (", einzeln geführt" if x.get("einzeln") else "")
                + (f", Austausch: {SET_WERTE['austausch'].get(x['austausch'], x['austausch'])}" if x.get("austausch") else ""))
    return json.dumps(x, ensure_ascii=False)


def wert_text(v, feld, verweise=None, pruefarten=PRUEFART_KURZ):
    """Ein Wert aus dem Journal als Text – wie wert() in material.js, nur ohne HTML. verweise: Kennung einer Prüfung →
    Protokoll-ID; im PDF gibt es keinen Link, die Protokoll-ID findet man dafür im Verzeichnis wieder. pruefarten: die
    Wörter der Prüfarten – kurz wie in der Oberfläche, im Lebenslauf voll (PRUEFART_TEXT)."""
    if feld == "konto":
        return PERSON if v else "–"
    if v is None or v == "":
        return "–" if feld != "bis" else "unbefristet"
    if isinstance(v, list):
        return ", ".join(_listen_wert(x) for x in v) if v else "–"
    if isinstance(v, bool) or (feld in _JA_NEIN and v in (0, 1)):
        return "ja" if v else "nein"
    if feld in ("material_kind", "default_material_kind"):
        return MATERIALARTEN.get(v, str(v))
    if feld in ("kind", "art"):
        return pruefarten.get(v) or ORDNERARTEN.get(v) or ANHANGARTEN.get(v) or str(v)
    if feld in ("result", "ergebnis"):
        return ERGEBNISSE.get(v, str(v))
    if feld in _VERWEISE and isinstance(v, int):
        return (verweise or {}).get(v) or f"Nr. {v}"
    if feld == "lock_state":
        return SPERRZUSTAND.get(v, str(v))
    if feld in SET_WERTE:
        return SET_WERTE[feld].get(v, str(v))
    if feld == "recht_material" and isinstance(v, int) and not isinstance(v, bool):
        return f"{STUFE_MATERIAL.get(v, '?')} ({v})"
    if feld == "recht":
        return RECHT.get(v, str(v))
    if feld == "length_m" and isinstance(v, (int, float)) and not isinstance(v, bool):
        return laenge_text(v)
    if feld in _NUTZUNG_FELDER:
        return NUTZUNG.get(v, str(v))
    if feld == "lifetime_consumed" and isinstance(v, (int, float)) and not isinstance(v, bool):
        return f"{100 * v:.1f}".replace(".", ",") + " %"
    if _ist_datumsfeld(feld) and isinstance(v, str):
        return datum_text(v)
    if isinstance(v, dict):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def journal_zeilen(eintraege, verweise=None, mit_entitaet=False, maengel=None, pdf=False):
    """Journaleinträge (journal.lesen) als fertige Zeilen fürs PDF: {zeit, aktion, von, felder: [(Feld, vorher,
    nachher)]}. Wie journalHtml(): Bei „angelegt“ und „gelöscht“ keine Felder – nur die Ablage, wenn bekannt –, und
    die technische Ordner- bzw. Produktkennung fällt weg, wo der Pfad bzw. der Produktname dabeisteht. mit_entitaet:
    True – vor jeder Aktion steht, woran sie geschah („Produkt geändert“); eine Menge von Entitäten – nur bei diesen
    (der Lebenslauf: nur bei den Einträgen des Produkts). maengel: {Kennung der Meldung: (Name des Melders,
    Beschreibung)} – nur die Meldungen, deren Inhalt der Leser sehen darf (lebenslauf._maengel); bei „Mangel gemeldet“
    stehen dann der Name als Handelnder und die Beschreibung als Feld „Mangelbeschreibung“, sonst „(Person)“.
    pdf: für den Lebenslauf (UI/UX-Audit DP-10) – Prüfarten mit vollem Wort wie in seiner Prüfungstabelle, Bild und Foto
    ohne Dateinamen, je Feld „mono“ (Kennungen) und „name“ (Namen und Pfade) für die Vorlage."""
    out = []
    for j in eintraege:
        vorher, nachher = j.get("vorher") or {}, j.get("nachher") or {}
        alle = dict(vorher, **nachher)
        if j["action"] in ("angelegt", "geloescht"):
            felder = ["ordner"] if alle.get("ordner") else []
        else:
            felder = [f for f in alle if not (f == "folder_id" and "ordner" in alle)
                      and not (f == "origin_folder_id" and "herkunft" in alle) and not (f == "parent_id" and "pfad" in alle)
                      and not (f == "product_id" and "produkt" in alle)]
        aktion = AKTION.get(j["action"], j["action"])
        if mit_entitaet is True or (mit_entitaet and j["entity"] in mit_entitaet):
            aktion = f"{ENTITAET.get(j['entity'], j['entity'])} {aktion}"
        if pdf:
            felder = [f for f in felder if f not in _DATEI_FELDER]
        arten = PRUEFART_TEXT if pdf else PRUEFART_KURZ
        zeilen = [{"feld": feld_name(f, j), "vorher": wert_text(vorher.get(f), f, verweise, arten),
                   "nachher": wert_text(nachher.get(f), f, verweise, arten),
                   "nur_nachher": j["action"] in ("angelegt",) or f not in vorher} for f in felder]
        if pdf:
            for z, f in zip(zeilen, felder):
                z["mono"] = f in _KENNUNG_FELDER and all(w == "–" or _KENNUNG.fullmatch(w) for w in (z["vorher"], z["nachher"]))
                z["name"] = f in _NAMEN_FELDER
        von = j.get("user_name") or "–"
        if j["action"] == "mangel_gemeldet":
            # Wer einen Mangel meldet, kann die zugeordnete Person sein – Name und Text nur, wo der Leser sie sehen darf.
            meldung = (maengel or {}).get(nachher.get("mangel"))
            von = meldung[0] if meldung else PERSON
            if meldung:
                zeilen.append({"feld": "Mangelbeschreibung", "vorher": "", "nachher": meldung[1], "nur_nachher": True})
        out.append({"zeit": zeit_text(j["created_at"]), "aktion": aktion, "von": von, "felder": zeilen})
    return out
