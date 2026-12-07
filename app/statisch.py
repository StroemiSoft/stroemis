"""Statische Dateien mit Stempel: der Browser behält sie, bis sie sich ändern (Optimierung vom 02.12.2026).

Bis dahin kamen /static/… mit „Cache-Control: no-cache“: Der Browser fragte bei jedem Seitenwechsel jede Datei neu an
(Antwort 304) – rund 15 Anfragen je Seite der Materialablage, jede eine Runde übers Netz. Jetzt hängt url_for an jede
statische Adresse einen Stempel aus der Prüfsumme der Datei (?v=…, auch für die Dateien der Materialablage unter
/static/material/). Trägt eine Anfrage den aktuellen Stempel, darf der Browser die Datei ein Jahr lang behalten, ohne
nachzufragen. Ändert ein Deploy die Datei, ändert sich ihr Stempel und damit die Adresse – die nächste Seite lädt die
neue Fassung.

Ohne Stempel oder mit einem anderen bleibt es beim Nachfragen wie bisher: Adressen, die nicht über url_for entstehen
(url() im CSS, /static/uebung/… aus den Skripten, die Symbole im Manifest), und eine ältere Seite, die noch einen
früheren Stempel trägt – sie bekommt die aktuelle Datei, aber nie für ein Jahr unter der alten Adresse. Eine Übungsseite
der Einführung (Cache-Control „no-store“, app/__init__.py security_headers) behält ihr „no-store“.

Der Stempel richtet sich nach Inhalt, nicht nach Uhrzeit: Ein neuer Build mit unveränderter Datei behält ihn, der Browser
lädt nichts neu. Gerechnet wird je Datei einmal je Prozess und neu, sobald sich Größe oder Änderungszeit ändern – so
stimmt er auch beim Entwickeln mit run.py, wenn eine Datei ohne Neustart geändert wird.

Medientypen (Audit vom 04.12.2026, A8): Das Image python:3.12-slim bringt keine mime.types mit, Python kennt dort nur
seine eingebaute Liste – .webp, .woff2, .m4a, .docx und einige mehr gingen als „application/octet-stream“ hinaus, mit
„nosniff“ also ohne Typ. MEDIENTYPEN ergänzt, was die App ausliefert (static, Strömipedia-Anhänge, Alben); es gilt für
send_from_directory überall, auch unter /media/.

Packen und Kommentare (Audit vom 07.12.2026, A1 und A19; Entscheidung des Nutzers: die App packt selbst): Textdateien
unter /static/ und /static/material/ (PACKEN) gehen mit gzip hinaus, wenn die Anfrage es annimmt – vorher lud eine Seite
der Materialablage rund 1,7 MB Text ungepackt, weil der Proxy nur HTML packt. Die eigenen CSS-Dateien (nicht vendor/)
gehen dazu ohne Kommentare und Leerzeilen hinaus (css_ohne_kommentare), die Quelle im Repository bleibt, wie sie ist.
Gepackt und gekürzt wird je Datei einmal je Prozess und im Speicher gehalten, neu bei anderer Größe oder Änderungszeit
(wie der Stempel). Nicht gepackt: schon gepackte Formate (Bilder, Schriften, PDF, ZIP), Dateien unter KLEIN Byte,
Anfragen mit Range. Kein Brotli, keine neue Abhängigkeit. Packt der Proxy später selbst (gzip_types), fasst er Antworten
mit Content-Encoding nicht mehr an – doppelt gepackt wird nichts. Der Stempel ?v= bleibt die Prüfsumme der Quelle."""
import gzip
import hashlib
import mimetypes
import os
import re

from flask import current_app, request
from werkzeug.security import safe_join

JAHR = 365 * 24 * 3600
# Endpunkt der App für statische Dateien; ein Blueprint mit eigenem static-Ordner (Materialablage) hat „<name>.static“.
_ENDPUNKT = "static"

_stempel = {}   # Pfad → (Änderungszeit in ns, Größe, Stempel)

# Endungen, die gepackt hinausgehen – Text. Alles andere (Bilder, Schriften, Filme, PDF, ZIP) ist schon gepackt.
PACKEN = {".css", ".js", ".svg", ".json", ".webmanifest", ".txt", ".html", ".map"}
KLEIN = 1024    # darunter lohnt das Packen nicht (wie gzip_min_length im Proxy)
_fassung = {}   # Pfad → (Änderungszeit in ns, Größe, Inhalt ohne Kommentare oder None, gepackter Inhalt oder None)

# Endungen, die python:3.12-slim ohne mime.types nicht kennt (geprüft am 04.12.2026) – Bilder, Schriften, Ton,
# Video und die Anhänge der Strömipedia (images.AUDIO_EXT, DOC_EXT).
MEDIENTYPEN = {
    ".webp": "image/webp", ".woff2": "font/woff2", ".woff": "font/woff",
    ".m4a": "audio/mp4", ".ogg": "audio/ogg", ".oga": "audio/ogg", ".m4v": "video/mp4",
    ".odt": "application/vnd.oasis.opendocument.text", ".ods": "application/vnd.oasis.opendocument.spreadsheet",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".odp": "application/vnd.oasis.opendocument.presentation",
    ".rtf": "application/rtf", ".gpx": "application/gpx+xml",
    ".kml": "application/vnd.google-earth.kml+xml", ".kmz": "application/vnd.google-earth.kmz",
}


def medientypen():
    """MEDIENTYPEN beim Modul mimetypes eintragen – prozessweit, wiederholbar."""
    for endung, typ in MEDIENTYPEN.items():
        mimetypes.add_type(typ, endung)


def stempel(ordner, dateiname):
    """Die ersten 10 Zeichen der SHA-256 der Datei ordner/dateiname – oder None, wenn es sie nicht gibt (oder der Name
    aus dem Ordner hinausführt)."""
    pfad = safe_join(ordner, dateiname) if ordner and dateiname else None
    if not pfad:
        return None
    try:
        st = os.stat(pfad)
    except OSError:
        return None
    alt = _stempel.get(pfad)
    if alt and alt[0] == st.st_mtime_ns and alt[1] == st.st_size:
        return alt[2]
    try:
        with open(pfad, "rb") as fh:
            wert = hashlib.sha256(fh.read()).hexdigest()[:10]
    except OSError:
        return None
    _stempel[pfad] = (st.st_mtime_ns, st.st_size, wert)
    return wert


_ZEILENENDE = re.compile(r"[ \t]+\n")
_LEERZEILEN = re.compile(r"\n{2,}")


def css_ohne_kommentare(text):
    """CSS ohne Kommentare und ohne Leerzeilen – sonst Zeichen für Zeichen wie vorher, keine Regel wird umgeschrieben.
    Zeichenketten und url(…) bleiben unangetastet (ein „/*“ darin ist kein Kommentar). Wo ein Kommentar zwei Zeichen
    trennte, bleibt ein Leerzeichen stehen, damit keine zwei Wörter zusammenwachsen."""
    aus = []
    i, n = 0, len(text)
    mehrzeilig = False                      # eine Zeichenkette über ein Zeilenende – dann bleiben die Zeilen, wie sie sind
    while i < n:
        z = text[i]
        if z in "\"'":                      # Zeichenkette bis zum selben Anführungszeichen, Rückstrich maskiert
            j = i + 1
            while j < n and text[j] != z:
                if text[j] == "\n":
                    mehrzeilig = True
                j += 2 if text[j] == "\\" else 1
            aus.append(text[i:j + 1])
            i = j + 1
        elif z == "/" and text.startswith("/*", i):
            ende = text.find("*/", i + 2)
            ende = n if ende < 0 else ende + 2
            davor = aus[-1][-1:] if aus else ""
            if davor and not davor.isspace() and ende < n and not text[ende].isspace():
                aus.append(" ")
            i = ende
        elif z in "uU" and text[i:i + 4].lower() == "url(":
            j = i + 4
            while j < n and text[j] in " \t\r\n":
                j += 1
            if j < n and text[j] in "\"'":     # url("…"): die Zeichenkette nimmt der Zweig oben
                aus.append(text[i:j])
                i = j
            else:                               # url(…) ohne Anführungszeichen: bis zur Klammer, Rückstrich maskiert
                while j < n and text[j] != ")":
                    j += 2 if text[j] == "\\" else 1
                aus.append(text[i:j + 1])
                i = j + 1
        else:
            j = i + 1
            while j < n and text[j] not in "\"'/uU":
                j += 1
            aus.append(text[i:j])
            i = j
    ohne = "".join(aus)
    return ohne if mehrzeilig else _LEERZEILEN.sub("\n", _ZEILENENDE.sub("\n", ohne)).lstrip("\n")


def _eigenes_css(dateiname):
    """Eine CSS-Datei der Anwendung – nicht die Bibliotheken unter vendor/ (die kommen schon gekürzt)."""
    return dateiname.lower().endswith(".css") and "vendor" not in dateiname.replace("\\", "/").split("/")


def fassung(ordner, dateiname):
    """(Inhalt ohne Kommentare oder None, gepackter Inhalt oder None) der Datei ordner/dateiname: Ohne Kommentare gibt es
    nur eigenes CSS, gepackt nur Text ab KLEIN Byte (gepackt wird, was hinausgeht – beim CSS die Fassung ohne
    Kommentare). (None, None), wenn es die Datei nicht gibt oder nichts zu tun ist."""
    pfad = safe_join(ordner, dateiname) if ordner and dateiname else None
    endung = os.path.splitext(dateiname or "")[1].lower()
    if not pfad or endung not in PACKEN:
        return None, None
    try:
        st = os.stat(pfad)
    except OSError:
        return None, None
    alt = _fassung.get(pfad)
    if alt and alt[0] == st.st_mtime_ns and alt[1] == st.st_size:
        return alt[2], alt[3]
    try:
        with open(pfad, "rb") as fh:
            roh = fh.read()
    except OSError:
        return None, None
    ohne = None
    if _eigenes_css(dateiname):
        try:
            ohne = css_ohne_kommentare(roh.decode("utf-8")).encode("utf-8")
        except UnicodeDecodeError:
            ohne = None                     # kein UTF-8: bleibt, wie es ist
    inhalt = roh if ohne is None else ohne
    # mtime=0: dieselbe Datei ergibt in jedem Prozess dieselben Bytes.
    gepackt = gzip.compress(inhalt, compresslevel=9, mtime=0) if len(inhalt) >= KLEIN else None
    if gepackt is not None and len(gepackt) >= len(inhalt):
        gepackt = None
    _fassung[pfad] = (st.st_mtime_ns, st.st_size, ohne, gepackt)
    return ohne, gepackt


def _etag_mit(resp, zusatz):
    """Der ETag der Antwort mit Zusatz – die Fassungen einer Datei (gekürzt, gepackt) haben je einen eigenen."""
    wert, schwach = resp.get_etag()
    if wert:
        resp.set_etag(f"{wert}-{zusatz}", weak=schwach)


def _ausliefern(resp, ordner, dateiname):
    """Setzt in die Antwort auf eine statische Datei die gekürzte bzw. gepackte Fassung ein. Vary steht an jeder Antwort
    auf eine packbare Datei – auch an der ungepackten und an 304 –, damit ein Zwischenspeicher beide auseinanderhält."""
    if os.path.splitext(dateiname or "")[1].lower() not in PACKEN:
        return
    resp.vary.add("Accept-Encoding")
    # Teilabrufe (Range) und alles, was nicht die ganze Datei ist, bleiben unangetastet; ebenso eine Antwort, die schon
    # jemand gepackt hat. Bei 304 hat der Browser die Fassung, nach der er fragte.
    if (resp.status_code != 200 or request.method not in ("GET", "HEAD") or request.headers.get("Range")
            or resp.headers.get("Content-Encoding")):
        return
    ohne, gepackt = fassung(ordner, dateiname)
    packen = gepackt is not None and request.accept_encodings.quality("gzip") > 0
    if ohne is None and not packen:
        return
    alt = resp.response
    resp.direct_passthrough = False
    resp.set_data(gepackt if packen else ohne)           # setzt auch Content-Length
    if hasattr(alt, "close"):
        alt.close()                                       # die geöffnete Datei wird nicht mehr gelesen
    if packen:
        resp.headers["Content-Encoding"] = "gzip"
    resp.headers["Accept-Ranges"] = "none"               # Teilabrufe gäbe es nur von der Datei selbst
    _etag_mit(resp, "-".join(z for z in ("ohne" if ohne is not None else "", "gzip" if packen else "") if z))
    # Nachfrage mit dem ETag dieser Fassung: 304 wie bei der Datei selbst (send_file verglich mit deren ETag).
    resp.make_conditional(request)


def _ordner(endpoint):
    """Der static-Ordner zum Endpunkt „static“ (App) bzw. „<blueprint>.static“ – sonst None."""
    if endpoint == _ENDPUNKT:
        return current_app.static_folder
    name, _, rest = endpoint.rpartition(".")
    if rest != _ENDPUNKT or not name:
        return None
    bp = current_app.blueprints.get(name)
    return bp.static_folder if bp is not None and bp.has_static_folder else None


def einrichten(app):
    """Stempel an url_for, lange Haltbarkeit für Anfragen mit dem aktuellen Stempel, Packen und CSS ohne Kommentare
    (_ausliefern). Vor security_headers aufrufen:
    Flask ruft after_request-Haken in umgekehrter Reihenfolge – so sieht dieser Haken das „no-store“ einer Übungsseite
    und lässt es stehen. Trägt außerdem die fehlenden Medientypen ein (medientypen)."""
    medientypen()

    @app.url_defaults
    def _stempeln(endpoint, values):
        if "filename" not in values or "v" in values:
            return
        ordner = _ordner(endpoint)
        wert = stempel(ordner, values["filename"]) if ordner else None
        if wert:
            values["v"] = wert

    @app.after_request
    def _behalten(resp):
        if not request.endpoint or resp.status_code not in (200, 304):
            return resp
        ordner = _ordner(request.endpoint)
        if not ordner:
            return resp
        dateiname = (request.view_args or {}).get("filename")
        _ausliefern(resp, ordner, dateiname)
        v = request.args.get("v")
        if not v or "no-store" in (resp.headers.get("Cache-Control") or ""):
            return resp
        if v == stempel(ordner, dateiname):
            resp.headers["Cache-Control"] = f"public, max-age={JAHR}, immutable"
        return resp
