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
send_from_directory überall, auch unter /media/."""
import hashlib
import mimetypes
import os

from flask import current_app, request
from werkzeug.security import safe_join

JAHR = 365 * 24 * 3600
# Endpunkt der App für statische Dateien; ein Blueprint mit eigenem static-Ordner (Materialablage) hat „<name>.static“.
_ENDPUNKT = "static"

_stempel = {}   # Pfad → (Änderungszeit in ns, Größe, Stempel)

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
    """Stempel an url_for und lange Haltbarkeit für Anfragen mit dem aktuellen Stempel. Vor security_headers aufrufen:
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
        v = request.args.get("v")
        if not v or not request.endpoint or resp.status_code not in (200, 304):
            return resp
        ordner = _ordner(request.endpoint)
        if not ordner or "no-store" in (resp.headers.get("Cache-Control") or ""):
            return resp
        if v == stempel(ordner, (request.view_args or {}).get("filename")):
            resp.headers["Cache-Control"] = f"public, max-age={JAHR}, immutable"
        return resp
