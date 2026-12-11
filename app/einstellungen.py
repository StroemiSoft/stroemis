"""Einstellungen, die sich im Browser ändern lassen – statt nur in der .env.

Die .env bleibt gültig und ist weiterhin der Weg, eine frische Anlage einzurichten. Was hier
gespeichert wird, liegt aber DARÜBER: Sonst ließe sich ein Wert im Browser ändern, ohne dass er
wirkt, und niemand käme darauf, dass eine Zeile in einer Datei auf dem Server der Grund ist.

Gunicorn startet die Anwendung in jedem Arbeitsprozess getrennt; ein Wert, der nur im Speicher
stünde, gälte deshalb nur für den Prozess, der ihn entgegengenommen hat – und die Seite verhielte
sich bei jedem zweiten Aufruf anders. Die Werte stehen deshalb in der Datenbank und werden zu
Beginn jeder Anfrage über die Konfiguration gelegt.
"""
import os
import re

from flask import current_app, request

from . import db

# Was die Anwendung beim Start aus Umgebung und Vorgaben gelesen hat. Ohne diese Kopie wäre
# „zurück auf die Vorgabe“ nicht möglich: Die Konfiguration trägt nach dem ersten Überlegen
# bereits den gespeicherten Wert, der ursprüngliche wäre verloren.
_grundstand = {}


class Feld:
    """Eine Einstellung: wie sie heißt, was sie bedeutet und wohin ihr Wert gehört.

    "schluessel" ist der Name in der .env, "config" der Schlüssel in der Flask-Konfiguration –
    meist derselbe, aber nicht immer: MAX_UPLOAD_MB steht als MAX_CONTENT_LENGTH in Bytes darin.
    """

    def __init__(self, schluessel, gruppe, titel, art="text", hilfe="", config=None,
                 wandeln=None, geheim=False, platzhalter="", bereich=None, pruefen=None):
        self.schluessel = schluessel
        self.gruppe = gruppe
        self.titel = titel
        self.art = art                 # text | mehrzeilig | zahl | schalter | passwort | email
        self.hilfe = hilfe
        self.config = config or schluessel
        self._wandeln = wandeln
        self.geheim = geheim           # wird nie an den Browser zurückgegeben
        self.platzhalter = platzhalter
        self.bereich = bereich         # bei Zahlen: (kleinster, größter) erlaubter Wert, sonst None
        self.pruefen = pruefen         # Text → Fehlermeldung oder "" (speichern lehnt dann mit 400 ab)

    def wert(self, roh):
        """Den gespeicherten Text in das umrechnen, was die Konfiguration erwartet."""
        if self._wandeln:
            return self._wandeln(roh)
        if self.art == "schalter":
            return str(roh).strip().lower() in ("1", "true", "yes", "on")
        if self.art == "zahl":
            try:
                zahl = int(str(roh).strip())
            except ValueError:
                return None
            if self.bereich and not self.bereich[0] <= zahl <= self.bereich[1]:
                return None            # außerhalb gilt nichts davon – speichern lässt es gar nicht erst zu
            return zahl
        if self.art == "email":
            return _adresse(roh)
        return roh


# Eine Mailadresse, wie sie im Fuß jeder Seite und im Hinweis „Entwicklungsserver“ als mailto-Link steht: ein „@“,
# davor und danach nichts, was einen Link oder eine Kopfzeile aufbräche (Leerraum, Spitzklammern, Anführungszeichen,
# „?“, „&“, „#“, „%“, Komma, Semikolon), hinten ein Punkt in der Domain. Umlaute in der Domain sind erlaubt
# (verwalter@strömis.de). Steuerzeichen (NUL, DEL, C1) zählen wie Leerraum – \s allein ließ „a@b.de\x00“ durch
# (Sicherheitshinweis der zweiten Durchsicht vor dem Merge).
_ADRESSE_RE = re.compile(r"^[^@\s\x00-\x1f\x7f-\x9f<>\"'(),;:?&#%\\]+@[^@\s\x00-\x1f\x7f-\x9f<>\"'(),;:?&#%\\/]+"
                         r"\.[^@\s\x00-\x1f\x7f-\x9f<>\"'(),;:?&#%\\/.]{2,}$")


def _adresse(roh):
    """Leer heißt: die Zeile bzw. der Satz mit dieser Adresse entfällt. Sonst eine gültige Adresse – oder None (gilt
    nicht, siehe Feld.wert)."""
    text = str(roh or "").strip()
    if not text:
        return ""
    return text if len(text) <= 254 and _ADRESSE_RE.match(text) else None


def _mb(roh):
    try:
        return max(1, int(str(roh).strip())) * 1024 * 1024
    except ValueError:
        return None


def _idna(host):
    """Wie in __init__: Der Host-Header kommt in Punycode an, getippt wird mit Umlaut."""
    host = (host or "").strip().lower().split(":")[0]
    try:
        return host.encode("idna").decode()
    except UnicodeError:
        return host


def _api_schluessel_pruefen(text):
    """Der Schlüssel der Claude API: ein einziges Wort aus druckbaren Zeichen, wie ihn die Anthropic-Console ausgibt
    (sk-ant-…). Ein Admin-Schlüssel (sk-ant-admin…) verwaltet die ganze Organisation – der gehört nie in die App."""
    titel = "„Schlüssel für die Claude API“"
    if len(text) > 400 or re.search(r"[\s\x00-\x1f\x7f-\x9f]", text):
        return f"{titel} ist so nicht gültig – ohne Leerzeichen und Zeilenumbrüche einfügen."
    if text.startswith("sk-ant-admin"):
        return f"{titel}: Das ist ein Admin-Schlüssel. Hierher gehört ein gewöhnlicher API-Schlüssel eines Arbeitsbereichs."
    if not text.startswith("sk-ant-"):
        return f"{titel} beginnt mit „sk-ant-“."
    return ""


FELDER = [
    # --- Seite ------------------------------------------------------------------------------
    Feld("SITE_NAME", "Seite", "Name der Seite",
         hilfe="Steht im Betreff jeder Mail und in der Kopfzeile."),
    Feld("BASE_URL", "Seite", "Adresse der Anwendung",
         hilfe="Damit werden die Links in E-Mails gebaut – etwa der zum Zurücksetzen des "
               "Passworts. Ohne Schrägstrich am Ende.",
         platzhalter="https://strömis.de"),
    Feld("PUBLIC_URL", "Seite", "Adresse des Strömipedia-Einstiegs (früher öffentlich)",
         platzhalter="https://wiki.strömis.de"),
    Feld("PUBLIC_HOST", "Seite", "Hostname des Strömipedia-Einstiegs (früher öffentlich)",
         wandeln=_idna,
         hilfe="Anfragen an diesen Namen führen zur Anmeldung und danach zur Seite – ohne Anmeldung "
               "gibt es seit dem 01.11.2026 keine Strömipedia-Seiten mehr."),
    Feld("ALLOW_REGISTRATION", "Seite", "Kontoanfragen erlauben", art="schalter",
         hilfe="Aus heißt: Konten legt nur die Plattform-Verwaltung an."),
    Feld("LOGIN_SLIDESHOW", "Seite", "Bilder auf der Anmeldeseite", art="schalter",
         hilfe="Zeigt zufällige Bilder aus den Ankerplätzen hinter dem Anmeldeformular."),
    # Kontaktadressen (Wunsch vom 28.10.2026, Punkt 4): Fuß jeder Seite, Hinweis „Entwicklungsserver“, Bestandsimport.
    Feld("KONTAKT_EMAIL", "Seite", "Kontaktadresse", art="email",
         hilfe="Für Fragen und Anliegen, etwa vor der Übernahme eines bestehenden Bestands. Steht im Fuß jeder Seite und "
               "beim Bestandsimport der Materialablage. Leer: Die Angabe entfällt.",
         platzhalter="verwalter@stroemis.de"),
    Feld("FEHLER_EMAIL", "Seite", "Adresse für Fehlermeldungen", art="email",
         hilfe="Für Fehler und Verbesserungsvorschläge. Steht im Fuß jeder Seite und im Hinweis auf dem "
               "Entwicklungsserver. Leer: Die Angabe entfällt.",
         platzhalter="bugs@stroemis.de"),

    # --- Riegenkarten (Modul pruefungen) ----------------------------------------------------
    Feld("SPRACHEINGABE", "Riegenkarten", "Diktieren per Mikrofon", art="schalter",
         hilfe="Mikrofon-Knopf an den Kommentarfeldern der Riegenkarten – für draußen, mit Handschuhen. "
               "Die Erkennung übernimmt der Browser; Chrome und Safari können das Audio dafür an "
               "Google bzw. Apple senden. Aus, wenn der Datenschutz das nicht zulässt."),

    # --- Materialablage (Modul material) ----------------------------------------------------
    Feld("MATERIAL_BALD_FAELLIG_TAGE", "Materialablage", "„Bald fällig“ ab … Tagen vor der Prüfung", art="zahl",
         bereich=(0, 365),
         hilfe="So viele Tage vor der nächsten Prüfung steht ein Artikel im Dashboard und in den Listen als "
               "„bald fällig“. 0 bis 365, Vorgabe 30.", platzhalter="30"),
    Feld("MATERIAL_ERINNERUNGEN", "Materialablage", "Erinnerungsmails verschicken", art="schalter",
         hilfe="Jeden Morgen ab 6 Uhr bekommen die Materialwarte eine Sammelmail zu Fälligkeiten, Lebensende und "
               "ablaufenden Freigaben; wessen Freigabe abläuft, bekommt sie auch selbst. Aus: keine Mails – Journal "
               "und Aufräumen laufen trotzdem. Jede Fälligkeit wird je Stufe einmal gemeldet: 30 und 7 Tage vorher und "
               "einmal, wenn sie überschritten ist; das Lebensende 90 Tage vorher, eine Freigabe 30 Tage vor ihrem "
               "Ende. Stand und Probelauf: Materialablage → Übersicht (unten). Nur hier einschalten, nicht in der "
               "Grundeinstellung auf dem Server – die Entwicklungsumgebung übernimmt sie von der Produktion und "
               "verschickte sonst ebenfalls Mails."),

    # Schlüssel der Claude API (Wunsch des Nutzers vom 21.11.2026): wie das Mailkennwort geheim – gespeichert, nie
    # zurückgegeben. app/ki.py liest ihn selbst je Aufruf (ki.schluessel), nicht aus der Konfiguration.
    Feld("ANTHROPIC_API_KEY", "Materialablage", "Schlüssel für die Claude API", art="passwort", geheim=True,
         pruefen=_api_schluessel_pruefen, platzhalter="sk-ant-…",
         hilfe="Für „Recherchieren lassen“ an Produktmeldungen. Wird nie zurückgegeben; leer lassen behält den "
               "gespeicherten, „Zurücksetzen“ löscht ihn – dann gilt die Grundeinstellung auf dem Server, falls dort "
               "einer steht. Gilt sofort, ohne Neustart. Je Umgebung ein eigener Schlüssel aus einem eigenen "
               "Arbeitsbereich der Anthropic-Console mit Monatslimit – das Limit ist die harte Grenze in Geld."),

    # --- E-Mail -----------------------------------------------------------------------------
    Feld("MAIL_FROM", "E-Mail", "Absender",
         hilfe="Name und Adresse, wie sie beim Empfänger stehen. Die Adresse sollte zur Domain der Seite gehören, "
               "sonst landen Mails eher im Spam (Stichworte SPF, DKIM, DMARC).",
         platzhalter="strömis.de <noreply@xn--strmis-yxa.de>"),
    Feld("SMTP_HOST", "E-Mail", "Mailserver",
         hilfe="Leer heißt: Es wird nichts verschickt, Mails stehen nur im Protokoll."),
    Feld("SMTP_PORT", "E-Mail", "Port",
         hilfe="Leer nimmt 465, wenn die Verbindung von Anfang an verschlüsselt ist, sonst 587.", platzhalter="587"),
    Feld("SMTP_USER", "E-Mail", "Benutzername"),
    Feld("SMTP_PASSWORD", "E-Mail", "Kennwort", art="passwort", geheim=True,
         hilfe="Wird nie zurückgegeben. Leer lassen behält das gespeicherte Kennwort."),
    Feld("SMTP_SSL", "E-Mail", "Verbindung von Anfang an verschlüsselt", art="schalter",
         hilfe="Für Port 465. Aus: Die Verbindung wird nach dem Aufbau verschlüsselt (nächster Schalter)."),
    Feld("SMTP_STARTTLS", "E-Mail", "Verbindung nach dem Aufbau verschlüsseln", art="schalter",
         hilfe="Für Port 587 (STARTTLS). Vorgabe an – aus nur, wenn der Mailserver keine Verschlüsselung kann."),
    Feld("SMTP_ENVELOPE_FROM", "E-Mail", "Absender des Umschlags",
         hilfe="An diese Adresse gehen Rückläufer (unzustellbare Mails). Leer heißt: dieselbe wie oben – so ist es "
               "meist richtig."),
    Feld("ADMIN_NOTIFY_EMAIL", "E-Mail", "Benachrichtigungen an",
         hilfe="Zusätzliche Adresse für Kontoanfragen. Leer heißt: nur an die Plattform-Verwaltung."),

    # --- Ankerplätze (Modul karte; Gruppe heißt nach dem Modul wie die übrigen, UI/UX vor dem Merge C5) -------------
    Feld("MAP_CENTER", "Ankerplätze", "Mittelpunkt beim Öffnen",
         hilfe="Breite und Länge, durch Komma getrennt.", platzhalter="51.0,10.4"),
    Feld("MAP_ZOOM", "Ankerplätze", "Zoomstufe beim Öffnen", art="zahl", platzhalter="6"),
    Feld("TILE_URL", "Ankerplätze", "Straßenkarte"),
    Feld("TILE_ATTRIBUTION", "Ankerplätze", "Rechtehinweis Straßenkarte", art="mehrzeilig",
         hilfe="OpenStreetMap verlangt die Namensnennung. Leer setzt die Vorgabe wieder ein."),
    Feld("SAT_URL", "Ankerplätze", "Luftbild",
         hilfe="Adresse der Kacheln mit den Platzhaltern {z}, {x} und {y} – bei Esri steht {y} vor {x}."),
    Feld("SAT_LABELS_URL", "Ankerplätze", "Beschriftung über dem Luftbild", art="mehrzeilig",
         hilfe="Mehrere Ebenen durch Komma getrennt, von unten nach oben. Leer schaltet sie ab."),
    Feld("SAT_ATTRIBUTION", "Ankerplätze", "Rechtehinweis Luftbild", art="mehrzeilig"),
    Feld("TOPO_URL", "Ankerplätze", "Geländekarte"),
    Feld("TOPO_ATTRIBUTION", "Ankerplätze", "Rechtehinweis Geländekarte", art="mehrzeilig"),
    Feld("GEOCODE_URL", "Ankerplätze", "Adresssuche",
         hilfe="Leer schaltet die Suche ab. Die öffentliche Nominatim-Adresse erlaubt eine "
               "Anfrage je Sekunde und keine Massenabfragen."),

    # --- Grenzen ----------------------------------------------------------------------------
    Feld("MAX_UPLOAD_MB", "Grenzen", "Größte Datei (MB)", art="zahl",
         config="MAX_CONTENT_LENGTH", wandeln=_mb,
         hilfe="Gilt für Bilder, Filme, Anhänge der Strömipedia und die Medien der Riegenkarten – Videos vom "
               "Telefon sind schnell einige hundert Megabyte groß."),
    Feld("MAX_REQUEST_MB", "Grenzen", "Größte gewöhnliche Anfrage (MB)", art="zahl",
         config="MAX_REQUEST_LENGTH", wandeln=_mb,
         hilfe="Alles außer Dateiuploads – eine Seite der Strömipedia etwa."),
    Feld("WIKI_MAX_REVISIONS", "Grenzen", "Aufbewahrte Fassungen je Seite der Strömipedia", art="zahl",
         config="MAX_REVISIONS"),

    # --- Sicherheit -------------------------------------------------------------------------
    Feld("COOKIE_SECURE", "Sicherheit", "Sitzungscookie nur über HTTPS", art="schalter",
         config="SESSION_COOKIE_SECURE",
         hilfe="Im Betrieb an. Aus nur für den Zugriff über einfaches HTTP – sonst wirft der "
               "Browser das Cookie weg und die Anmeldung wirkt wirkungslos."),
]

NACH_SCHLUESSEL = {f.schluessel: f for f in FELDER}
_angewendet = set()      # Schlüssel, deren gespeicherten Wert dieser Prozess übernommen hat (siehe anwenden)
GRUPPEN = []
for _f in FELDER:
    if _f.gruppe not in GRUPPEN:
        GRUPPEN.append(_f.gruppe)


def grundstand_merken(app):
    """Den Stand aus Umgebung und Vorgaben festhalten, bevor etwas überlegt wird."""
    _grundstand.clear()
    for f in FELDER:
        _grundstand[f.schluessel] = app.config.get(f.config)


def gespeichert():
    """Alle gespeicherten Werte – Schlüssel auf Text."""
    return {r["schluessel"]: r["wert"]
            for r in db.query("SELECT schluessel, wert FROM einstellungen")}


def abgeschaltet():
    """Notausgang: Mit EINSTELLUNGEN_AUS=1 gilt wieder ausschließlich die .env.

    Gebraucht, wenn eine Einstellung die Anwendung unbedienbar gemacht hat – etwa das
    Sitzungscookie nur über HTTPS, während der Zugriff über einfaches HTTP läuft. Dann käme
    niemand mehr an die Oberfläche, um den Wert zurückzunehmen. Steht in der .env.example."""
    return str(os.environ.get("EINSTELLUNGEN_AUS", "")).strip().lower() in ("1", "true", "yes", "on")


def anwenden():
    """Die gespeicherten Werte über die Konfiguration legen. Läuft zu Beginn jeder Anfrage.

    Eine Abfrage je Anfrage – dieselbe Größenordnung wie die Abfrage des angemeldeten Nutzers.
    Ein Zwischenspeicher im Prozess wäre billiger, brächte aber genau das zurück, was hier
    vermieden werden soll: zwei Arbeitsprozesse mit verschiedenen Werten."""
    if abgeschaltet():
        return
    try:
        werte = gespeichert()
    except Exception:
        return                         # Beim allerersten Start gibt es die Tabelle noch nicht.
    for schluessel, roh in werte.items():
        f = NACH_SCHLUESSEL.get(schluessel)
        if not f:
            continue
        wert = f.wert(roh)
        if wert is not None:
            current_app.config[f.config] = wert
        elif schluessel in _grundstand:
            # Ein unbrauchbarer gespeicherter Wert (aus der Zeit vor der Prüfung in speichern) gilt nicht – und zwar in
            # jedem Arbeitsprozess gleich: Grundstand statt des Werts, den dieser Prozess zuletzt hatte.
            current_app.config[f.config] = _grundstand[schluessel]
        _angewendet.add(schluessel)
    # Was dieser Prozess einmal aus der Datenbank übernommen hat und was dort nicht mehr steht,
    # geht zurück auf den Grundstand. Ohne das erführe der andere Arbeitsprozess vom Zurücksetzen
    # nichts: Die Zeile ist weg, also setzt die Schleife oben nichts mehr – und der zuletzt
    # übernommene Wert bliebe dort bis zum Neustart stehen. Nur die übernommenen Schlüssel, nicht
    # alle: Was nie aus der Datenbank kam, hat vielleicht jemand bewusst direkt in der Konfiguration
    # gesetzt (Tests tun das), und das soll die nächste Anfrage nicht stillschweigend zurückdrehen.
    for schluessel in list(_angewendet - werte.keys()):
        f = NACH_SCHLUESSEL.get(schluessel)
        if f and schluessel in _grundstand:
            current_app.config[f.config] = _grundstand[schluessel]
        _angewendet.discard(schluessel)


def beim_start_anwenden(app):
    """Dasselbe einmal beim Hochfahren.

    Gebraucht für die allererste Anfrage eines frisch gestarteten Arbeitsprozesses: Die Weiche
    für den öffentlichen Hostnamen läuft VOR dem Anfragehaken, sie sähe sonst einmal den Wert
    aus der .env."""
    if abgeschaltet():
        return
    with app.app_context():
        try:
            werte = gespeichert()
        except Exception:
            return
        for schluessel, roh in werte.items():
            f = NACH_SCHLUESSEL.get(schluessel)
            if not f:
                continue
            wert = f.wert(roh)
            if wert is not None:
                app.config[f.config] = wert


def _gueltige(werte):
    """Die gespeicherten Werte, die auch gelten – ein unbrauchbarer (Feld.wert liefert None) wird weder als
    „gespeichert“ angezeigt noch angewendet; es gilt, was ohne ihn gälte."""
    return {k: v for k, v in werte.items() if k not in NACH_SCHLUESSEL or NACH_SCHLUESSEL[k].wert(v) is not None}


def _aus_umgebung(f):
    """Der Wert aus der .env, wenn er gilt – sonst None. Einen unbrauchbaren (Feld.wert liefert None, etwa „abc“ oder
    1000 für „bald fällig“) ersetzt create_app beim Start durch die Vorgabe; die Oberfläche zeigt dann auch sie."""
    roh = os.environ.get(f.schluessel)
    if roh is None or f.wert(roh) is None:
        return None
    return roh


def _quelle(schluessel, werte):
    """Woher der Wert kommt, der gerade gilt – das gehört in die Oberfläche.

    Ohne diese Auskunft sieht man einem Feld nicht an, ob es hier gesetzt wurde, aus der .env
    stammt oder die eingebaute Vorgabe ist. Wer dann etwas ändert und nichts geschieht, sucht
    an der falschen Stelle."""
    if schluessel in _gueltige(werte):
        return "gespeichert"
    if _aus_umgebung(NACH_SCHLUESSEL[schluessel]) is not None:
        return "umgebung"
    return "vorgabe"


def _anzeigewert(f, werte):
    """Der Wert, den die Oberfläche zeigt. Geheimes nie."""
    if f.geheim:
        return ""
    if f.schluessel in _gueltige(werte):
        return werte[f.schluessel]
    roh = _aus_umgebung(f)
    if roh is not None:
        return roh
    grund = _grundstand.get(f.schluessel)
    if isinstance(grund, bool):
        return "true" if grund else "false"
    if f.config == "MAX_CONTENT_LENGTH" or f.config == "MAX_REQUEST_LENGTH":
        return str((grund or 0) // (1024 * 1024))
    return "" if grund is None else str(grund)


def als_json():
    """Alle Felder mit ihrem geltenden Wert – für die Oberfläche."""
    werte = gespeichert()
    raus = []
    for f in FELDER:
        raus.append({
            "schluessel": f.schluessel,
            "gruppe": f.gruppe,
            "titel": f.titel,
            "art": f.art,
            "hilfe": f.hilfe,
            "platzhalter": f.platzhalter,
            "geheim": f.geheim,
            "bereich": list(f.bereich) if f.bereich else None,
            "quelle": _quelle(f.schluessel, werte),
            "wert": _anzeigewert(f, werte),
            # Nur beim Kennwort: ob überhaupt eines hinterlegt ist. Der Wert selbst nie.
            "gesetzt": bool(werte.get(f.schluessel)) if f.geheim else None,
        })
    return {"gruppen": GRUPPEN, "felder": raus}


class Feldfehler(ValueError):
    """Ein unbrauchbarer Wert; feld ist sein Schlüssel – die Antwort nennt ihn, die Leitstelle zeigt den Fehler am Feld
    (UI/UX-Audit 11.12.2026, LS-04)."""

    def __init__(self, meldung, feld):
        super().__init__(meldung)
        self.feld = feld


def _genannt(f):
    """Der Titel eines Felds in Anführungszeichen – ohne doppelte, wenn er schon mit einem Zitat beginnt
    („„Bald fällig“ ab … Tagen …“ stand vorher mit drei öffnenden Zeichen in der Meldung)."""
    return f.titel if f.titel.startswith("„") else f"„{f.titel}“"


def speichern(eingaben, uid):
    """Werte schreiben. Liefert die Zahl der geänderten Felder.

    Ein leeres Kennwortfeld heißt „unverändert“, nicht „löschen“ – sonst räumte jedes Speichern
    des Formulars das Kennwort weg, weil es ja nie zurückgegeben wird. Zum Löschen wird der
    Schlüssel ausdrücklich zurückgesetzt (siehe zuruecksetzen)."""
    geschrieben = 0
    jetzt = db.now()
    with db.transaction():
        for schluessel, roh in (eingaben or {}).items():
            f = NACH_SCHLUESSEL.get(schluessel)
            if not f:
                continue               # Unbekanntes wird stillschweigend übergangen
            text = "" if roh is None else str(roh)
            if f.art == "schalter":
                text = "true" if roh in (True, "true", "1", 1, "on", "yes") else "false"
            text = text.strip()
            if f.geheim and not text:
                continue
            if f.art == "zahl" and text:
                try:
                    zahl = int(text)
                except ValueError:
                    raise Feldfehler(f"{_genannt(f)} braucht eine Zahl.", schluessel)
                if f.bereich and not f.bereich[0] <= zahl <= f.bereich[1]:
                    raise Feldfehler(f"{_genannt(f)} braucht eine Zahl zwischen {f.bereich[0]} und {f.bereich[1]}.", schluessel)
                text = str(zahl)       # gespeichert wie angezeigt wie wirksam: „007“ wird „7“
            if f.art == "email" and _adresse(text) is None:
                raise Feldfehler(f"{_genannt(f)} braucht eine gültige E-Mail-Adresse (oder bleibt leer).", schluessel)
            if f.pruefen and text:
                fehler = f.pruefen(text)
                if fehler:
                    raise Feldfehler(fehler, schluessel)
            db.execute(
                "INSERT INTO einstellungen (schluessel, wert, geaendert_am, geaendert_von) "
                "VALUES (?,?,?,?) ON CONFLICT(schluessel) DO UPDATE SET "
                "wert = excluded.wert, geaendert_am = excluded.geaendert_am, "
                "geaendert_von = excluded.geaendert_von",
                (schluessel, text, jetzt, uid))
            geschrieben += 1
    return geschrieben


def zuruecksetzen(schluessel):
    """Einen Wert wieder aus Umgebung und Vorgabe holen.

    Die Zeile fällt weg, und in der Konfiguration steht sofort wieder der Stand vom Start –
    sonst bliebe der gelöschte Wert bis zur nächsten Anfrage stehen."""
    f = NACH_SCHLUESSEL.get(schluessel)
    if not f:
        return False
    db.execute("DELETE FROM einstellungen WHERE schluessel = ?", (schluessel,))
    if f.schluessel in _grundstand:
        current_app.config[f.config] = _grundstand[f.schluessel]
    return True


def gespeicherter_wert(schluessel):
    """Ein einzelner gespeicherter Wert als Text – für einen Baustein, der ihn selbst liest statt aus der Konfiguration
    (der Schlüssel der Claude API, app/ki.py: so sehen alle Arbeitsprozesse und der Thread eines Laufs denselben Stand,
    nicht den der letzten Anfrage). Leer ohne gespeicherten Wert, mit EINSTELLUNGEN_AUS und ohne App-Kontext."""
    if abgeschaltet():
        return ""
    try:
        r = db.query("SELECT wert FROM einstellungen WHERE schluessel = ?", (schluessel,), one=True)
    except Exception:                  # kein App-Kontext oder die Tabelle gibt es noch nicht
        return ""
    return (r["wert"] if r else "") or ""


def ist_statisch(pfad=None):
    """Statische Dateien und Medien brauchen die Einstellungen nicht – und jede Bilddatei
    sollte keine Datenbankabfrage kosten."""
    p = pfad if pfad is not None else request.path
    # Manifest und Service Worker (app/pwa.py) lesen keine Einstellung – der Browser fragt den Worker bei jedem
    # Seitenwechsel ab, das soll nichts kosten.
    return p.startswith(("/static/", "/media/", "/favicon")) or p in ("/manifest.webmanifest", "/sw.js")
