"""Bildverarbeitung: EXIF-Geotags lesen, Thumbnails erzeugen, Dateien ablegen."""
import errno
import json
import logging
import os
import re
import secrets
import shutil
import struct
import subprocess
import threading
import zlib
from datetime import date, datetime

from PIL import Image, ImageOps, UnidentifiedImageError

try:  # HEIC/HEIF von iPhones – optional
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:  # pragma: no cover
    pass

class BildFehler(ValueError):
    """Fehler, dessen Text dem Nutzer gezeigt werden darf – im Unterschied zu allem, was Pillow
    oder das Dateisystem selbst werfen. Erbt von ValueError, damit vorhandene Aufrufer, die
    ValueError abfangen, unverändert weiterlaufen."""


ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".tif", ".tiff"}
VIDEO_EXT = {".mp4", ".m4v", ".mov", ".webm"}
# Dateiauswahl der Ankerplätze (accept in index.html, Nachtrag vom 01.11.2026): genau die Endungen, die der Server
# annimmt (ALLOWED_EXT, VIDEO_EXT), dazu ihre Medientypen – mit ihnen bietet ein Telefon Kamera und Galerie an.
# Vorher „image/*,video/*“: GIF, BMP und AVIF ließen sich wählen, und der Server lehnte sie ab.
_MEDIENTYPEN = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
                ".heic": "image/heic", ".heif": "image/heif", ".tif": "image/tiff", ".tiff": "image/tiff",
                ".mp4": "video/mp4", ".m4v": "video/x-m4v", ".mov": "video/quicktime", ".webm": "video/webm"}
MEDIEN_ACCEPT = ",".join(sorted({_MEDIENTYPEN[e] for e in ALLOWED_EXT | VIDEO_EXT if e in _MEDIENTYPEN})
                         + sorted(ALLOWED_EXT | VIDEO_EXT))
# Anhänge, die unverändert abgelegt und im Artikel verlinkt werden (Handbücher, Listen, Tracks).
# Bewusst ohne ausführbare Formate.
AUDIO_EXT = {".mp3", ".m4a", ".ogg", ".oga", ".wav"}
DOC_EXT = {".pdf", ".doc", ".docx", ".odt", ".rtf", ".xls", ".xlsx", ".ods", ".csv",
           ".ppt", ".pptx", ".odp", ".txt", ".zip", ".gpx", ".kml", ".kmz"} | AUDIO_EXT
# Die eine bewusste Ausnahme von "ohne ausführbare Formate": ein eigenständiger HTML-Baustein
# zum Einbetten (z. B. eine interaktive Erklärgrafik). Eigene Kategorie statt einfach bei DOC_EXT
# mitzulaufen – wer das hochladen darf, entscheidet api_wiki.py (nur die Wiki-Verwaltung), und
# ausgeliefert wird er über eine eigene, gesandboxte Route (siehe app/__init__.py).
EMBED_EXT = {".html"}
WIKI_EXT = ALLOWED_EXT | VIDEO_EXT | DOC_EXT | EMBED_EXT | {".gif", ".svg"}
THUMB_SIZE = 256      # quadratischer Ausschnitt für Karte und Raster
AVATAR_SIZE = 256     # Profilbild: quadratisch, gezeigt wird es in 24 bis 30 px
# Profilbild der Teilnehmenden in den Riegenkarten zusätzlich groß (Wunsch des Nutzers, 04.12.2026): ganzes Bild ohne
# Zuschnitt, längste Kante höchstens so viel – für den Leuchtkasten und den Block „je TN“. 1600 statt anfangs 1024
# („sehr pixelig“, 05.12.2026): Der Leuchtkasten zeigt ein Hochformat am Rechner gut 800 px hoch, auf einem Bildschirm
# mit doppelter Pixeldichte braucht das rund 1600 Pixel. Der Browser rechnet vor dem Hochladen schon auf dasselbe Maß
# herunter (pruefungen.js BILD_GROSS_KANTE, S.bildVerkleinern).
AVATAR_GROSS = 1600
# Ein Profilbild kommt vom Telefon oder aus einer Kamera; mehr als 8 MB hat keins davon. Die
# allgemeine Obergrenze für Uploads ist wegen der Filme riesig und taugt hier nicht als Bremse;
# size_guard in __init__.py weist alles Größere ab, bevor überhaupt etwas gepuffert wird.
AVATAR_MAX_BYTES = 8 * 1024 * 1024
# Und eine eigene Pixelgrenze: Herauskommen 256×256, ein 60-MP-Bild (die Grenze für Alben) wäre
# hier nur eine Einladung, für ein paar hundert Kilobyte ein halbes Gigabyte Arbeitsspeicher zu
# binden. 4096×4096 deckt jede Kamera ab, deren Bild jemand als Profilbild nimmt.
AVATAR_MAX_PIXEL = 4096 * 4096
WEB_MAX = 1800        # längste Kante der Web-Variante
# Bilder der Anmeldeseite (Gerätetest 01.11.2026, B1): Die Web-Variante (1800 px JPEG, ein paar hundert Kilobyte) war für
# die Slideshow viel zu schwer – wer sich am Gewässer über Mobilfunk anmeldet, wartete auf Bilder hinter einem roten
# Schleier. Die Slideshow bekommt eine eigene, kleine WebP-Fassung; sie entsteht beim ersten Abruf aus der Web-Variante.
SLIDE_MAX = 1000      # längste Kante der Slideshow-Fassung
SLIDE_QUALITAET = 72
# Mittlere Fassung (Audit vom 04.12.2026, A3): Das Produktbild der Materialablage steht 180 × 180 px groß da (am Telefon
# 200 px hoch) und lud bis dahin die Web-Fassung mit 1800 px Kante. 400 px decken es bei doppelter Pixeldichte.
MITTEL_MAX = 400
MITTEL_QUALITAET = 82
# Ein 2,6-MB-JPEG mit 13000×13000 Pixeln belegt beim Drehen und Kopieren rund 1,4 GB – acht davon
# gleichzeitig und der Arbeiter ist tot. Über der Grenze wird gar nicht erst dekodiert. 60 MP
# reicht für jede Kamera, die ein Mitglied in die Hand nimmt.
MAX_PIXEL = 60_000_000


def _pixel_pruefen(img, name, grenze=None):
    grenze = grenze or MAX_PIXEL
    if img.width * img.height > grenze:
        raise BildFehler(f"„{name}“ hat {img.width}×{img.height} Pixel – das ist zu groß. "
                         f"Bitte auf höchstens {grenze // 1_000_000} Megapixel verkleinern.")

GPS_IFD = 0x8825
EXIF_IFD = 0x8769
TAG_DATETIME_ORIGINAL = 0x9003
TAG_DATETIME = 0x0132


def _to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _rm(*paths):
    for p in paths:
        if os.path.exists(p):
            os.remove(p)


def _dms_to_deg(dms, ref):
    try:
        if not dms or len(dms) < 3:
            return None
    except TypeError:  # Pillow liefert statt des Tripels manchmal eine nackte IFDRational
        return None
    d, m, s = (_to_float(x) for x in dms[:3])
    if d is None or m is None or s is None:
        return None
    deg = d + m / 60.0 + s / 3600.0
    if ref in ("S", "W"):
        deg = -deg
    return deg


# Uhr auf null (Audit A10, 04.12.2026): Ein Gerät ohne gestellte Uhr (Kamera nach leerem Akku, Gerät ohne Uhrbaustein)
# oder eine App, die ein fehlendes Aufnahmedatum als 0 weiterreicht, schreibt die Unix-Zeit 0 – 01.01.1970 00:00 UTC
# (in Mitteleuropa 01:00) bzw. 31.12.1969 auf der anderen Seite der Datumsgrenze – ins EXIF-Datum und in den Dateinamen
# („19700101-000000.jpg“). Beides ist kein Datum: Das Aufnahmedatum gilt dann als unbekannt (wie die Position 0/0
# oben), und der Dateiname verliert das Datum vorn (ursprungsname).
_NULLTAGE = (date(1970, 1, 1), date(1969, 12, 31))
_NULLZEIT_VORN = re.compile(r"^(?:19700101|19691231)[-_ T]?\d{6}(?:\d{1,3})?(?=[-_ .(]|$)[-_ ]*")


def ursprungsname(name, taken_at=None):
    """Der Dateiname, unter dem ein Upload in der Liste steht (original_name): wie vom Gerät, nur ohne ein Datum der
    Unix-Zeit 0 vorn („19700101-000000“, auch mit _ oder Millisekunden). Ist das Aufnahmedatum aus dem EXIF bekannt
    (taken_at, ISO), steht es an dessen Stelle im selben Muster; bleibt sonst nur die Endung, heißt die Datei
    „bild“ wie ein Upload ohne Namen."""
    m = _NULLZEIT_VORN.match(name or "")
    if not m:
        return name
    rest = name[m.end():]
    # Was nach dem Datum übrig ist: Name und Endung („.jpg“ allein ist nur die Endung, kein Name).
    stamm, endung = ("", rest) if rest.startswith(".") else os.path.splitext(rest)
    if not stamm.strip(" -_()0123456789"):          # „(1)“, „-2“: nur ein Zähler, kein Name
        stamm = ""
    if taken_at:
        try:
            datum = datetime.fromisoformat(taken_at).strftime("%Y%m%d-%H%M%S")
            return datum + (f"-{stamm}" if stamm else "") + endung
        except ValueError:
            pass
    return (stamm or "bild") + endung


def read_exif(img):
    """Liefert dict(lat, lon, altitude, taken_at) – Werte sind None, wenn nicht vorhanden."""
    out = {"lat": None, "lon": None, "altitude": None, "taken_at": None}
    try:
        exif = img.getexif()
    except Exception:
        return out
    if not exif:
        return out
    try:  # kaputte EXIF-Daten dürfen ein gültiges Bild nie zu Fall bringen
        gps = exif.get_ifd(GPS_IFD)
        if gps:
            lat = _dms_to_deg(gps.get(2), gps.get(1))
            lon = _dms_to_deg(gps.get(4), gps.get(3))
            if lat is not None and lon is not None and (lat, lon) != (0.0, 0.0) \
                    and -90 <= lat <= 90 and -180 <= lon <= 180:
                out["lat"], out["lon"] = lat, lon
            alt = _to_float(gps.get(6))
            if alt is not None:
                ref = gps.get(5)
                if ref in (1, b"\x01"):
                    alt = -alt
                out["altitude"] = alt
    except Exception:
        out["lat"] = out["lon"] = out["altitude"] = None
    try:
        sub = exif.get_ifd(EXIF_IFD)
        raw = sub.get(TAG_DATETIME_ORIGINAL) or exif.get(TAG_DATETIME)
        if raw:
            zeit = datetime.strptime(str(raw)[:19], "%Y:%m:%d %H:%M:%S")
            if zeit.date() not in _NULLTAGE:          # Uhr auf null ist kein Aufnahmedatum (A10)
                out["taken_at"] = zeit.isoformat()
    except Exception:
        out["taken_at"] = None
    return out


def media_paths(media_dir):
    paths = {k: os.path.join(media_dir, k) for k in ("orig", "web", "thumb")}
    for p in paths.values():
        os.makedirs(p, exist_ok=True)
    return paths


# --- Videos ------------------------------------------------------------------
# Aufnahmen vom iPhone kommen als .mov mit HEVC. Safari spielt das, Chrome und Firefox nicht –
# dort blieb der Player stumm bei 0:00 stehen. Deshalb wird beim Hochladen alles, was nicht
# jeder Browser kann, nach H.264/AAC in ein MP4 gewandelt. Fehlt ffmpeg (etwa bei einer
# Entwicklungsumgebung ohne Container), bleibt es beim Original – dann ist die Anzeige wie bisher.
FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
# Was jeder gängige Browser abspielt. Alles andere wird gewandelt.
WEB_VIDEO = {"h264", "vp8", "vp9", "av1"}
WEB_AUDIO = {"aac", "mp3", "opus", "vorbis", None}
VIDEO_MAX_KANTE = 1920                 # größere Aufnahmen werden verkleinert
VIDEO_FRIST_SEK = 30 * 60              # eine hängende Umwandlung darf keinen Arbeiter festhalten
# Höchstens eine Umwandlung je Arbeitsprozess zugleich: libx264 nimmt sich alle Kerne, und ein
# paar gleichzeitige Uploads hielten sonst alle Threads und den ganzen Rechner eine halbe Stunde
# fest. Wer zu zweit hochlädt, wartet kurz – die Datei liegt schon, nur das Wandeln steht an.
_UMWANDLUNG = threading.Semaphore(1)
# ffmpeg erkennt das Format am Inhalt, nicht an der Endung. Eine als .mov getarnte Abspielliste
# (m3u8, ffconcat) dürfte sonst beliebige Adressen nachladen; mit dieser Liste bleiben nur
# lokale Dateien, Daten-URLs und die Entschlüsselung übrig.
_PROTOKOLLE = ["-protocol_whitelist", "file,crypto,data"]


def _ffprobe(pfad):
    """Spuren einer Videodatei lesen. Liefert (videocodec, audiocodec, breite, höhe)."""
    if not FFPROBE:
        return None, None, None, None
    try:
        roh = subprocess.run(
            [FFPROBE, "-v", "error", *_PROTOKOLLE, "-print_format", "json", "-show_streams", pfad],
            capture_output=True, timeout=60, check=True).stdout
        spuren = json.loads(roh).get("streams", [])
    except (subprocess.SubprocessError, ValueError, OSError):
        return None, None, None, None
    video = next((s for s in spuren if s.get("codec_type") == "video"), None)
    ton = next((s for s in spuren if s.get("codec_type") == "audio"), None)
    return ((video or {}).get("codec_name"), (ton or {}).get("codec_name"),
            (video or {}).get("width"), (video or {}).get("height"))


def _video_umwandeln(quelle, ziel):
    """Nach H.264/AAC wandeln. "faststart" schiebt die Sprungtabelle nach vorn, sonst lädt der
    Browser erst die ganze Datei, bevor er das erste Bild zeigt. Begleitangaben kommen nicht mit
    (-map_metadata -1): Ein Telefon schreibt den Aufnahmeort in den Film, und der gehört so wenig
    ins Netz wie das EXIF eines Bildes."""
    if not FFMPEG:
        return False
    befehl = [FFMPEG, "-y", *_PROTOKOLLE, "-i", quelle,
              "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1",
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
              "-vf", f"scale='min({VIDEO_MAX_KANTE},iw)':-2",
              "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", ziel]
    try:
        with _UMWANDLUNG:
            subprocess.run(befehl, capture_output=True, timeout=VIDEO_FRIST_SEK, check=True)
    except (subprocess.SubprocessError, OSError):
        _rm(ziel)
        return False
    return os.path.exists(ziel) and os.path.getsize(ziel) > 0


def _hat_ortsangabe(pfad):
    """Steht ein Aufnahmeort in den Begleitangaben? (iPhone: com.apple.quicktime.location.ISO6709,
    andere: "location".) Nur dann lohnt das Umpacken – sonst würde die Medienpflege bei jedem
    Start jeden Film neu schreiben."""
    if not FFPROBE:
        return False
    try:
        roh = subprocess.run(
            [FFPROBE, "-v", "error", *_PROTOKOLLE, "-print_format", "json", "-show_format", "-show_streams", pfad],
            capture_output=True, timeout=60, check=True).stdout
        angaben = json.loads(roh)
    except (subprocess.SubprocessError, ValueError, OSError):
        return False
    stellen = [angaben.get("format") or {}, *(angaben.get("streams") or [])]
    return any("location" in k.lower() for s in stellen for k in (s.get("tags") or {}))


def _metadaten_entfernen(pfad):
    """Begleitangaben aus einem Video streichen, das sonst unverändert bleibt. Nur Umpacken
    (-c copy), kein Neukodieren – das dauert Sekunden, nicht Minuten. Schlägt es fehl, bleibt die
    Datei, wie sie war; das ist kein Grund, den Upload abzuweisen."""
    if not FFMPEG or not _hat_ortsangabe(pfad):
        return False
    basis, ext = os.path.splitext(pfad)
    ziel = basis + ".umwandlung" + ext
    befehl = [FFMPEG, "-y", *_PROTOKOLLE, "-i", pfad, "-map", "0:v", "-map", "0:a?", "-map_metadata", "-1",
              "-c", "copy", *(["-movflags", "+faststart"] if ext.lower() in (".mp4", ".m4v", ".mov") else []), ziel]
    try:
        subprocess.run(befehl, capture_output=True, timeout=VIDEO_FRIST_SEK, check=True)
        if os.path.getsize(ziel) > 0:
            os.replace(ziel, pfad)
            return True
    except (subprocess.SubprocessError, OSError):
        pass
    _rm(ziel)
    return False


def _video_pruefen(pfad):
    """Muss das Video gewandelt werden, und welche Maße hat es? Ohne ffmpeg wird nie gewandelt –
    dann bleibt die Anzeige wie bisher (Safari spielt HEVC, die anderen nicht)."""
    ext = os.path.splitext(pfad)[1].lower()
    vcodec, acodec, breite, hoehe = _ffprobe(pfad)
    wandeln = bool(FFMPEG and vcodec and (vcodec not in WEB_VIDEO or acodec not in WEB_AUDIO
                                          or ext not in (".mp4", ".m4v", ".webm")))
    return wandeln, breite, hoehe


def video_nachbereiten(pfad):
    """Ein Video an Ort und Stelle web-tauglich machen – beim Hochladen wie für den Bestand.

    Liefert (stand, dateiname, breite, hoehe). stand ist "bleibt" (spielt überall, nichts zu
    tun), "gewandelt" (die Datei heißt jetzt <basis>.mp4, das Original ist weg) oder "fehler".
    Zwei Fassungen aufzuheben wäre bei Aufnahmen in Gigabyte-Größe teuer, und die gewandelte
    lässt sich überall abspielen – auch beim Herunterladen."""
    wandeln, breite, hoehe = _video_pruefen(pfad)
    name = os.path.basename(pfad)
    if not wandeln:
        _metadaten_entfernen(pfad)
        return "bleibt", name, breite, hoehe
    basis = os.path.splitext(pfad)[0]
    ziel = basis + ".umwandlung.mp4"
    if not _video_umwandeln(pfad, ziel):
        return "fehler", name, breite, hoehe
    neu = basis + ".mp4"
    # Erst die gewandelte Datei an ihren Platz, dann das Original weg. Andersherum fehlte nach
    # einem Abbruch dazwischen beides, worauf die Seite zeigt.
    gleich = os.path.abspath(neu) == os.path.abspath(pfad)
    os.replace(ziel, neu)
    if not gleich:
        _rm(pfad)
    _, breite, hoehe = _video_pruefen(neu)
    return "gewandelt", os.path.basename(neu), breite, hoehe


def _video_standbild(quelle, ziel):
    """Ein Bild nach der ersten Sekunde als Vorschau ziehen – das erste Bild ist oft noch schwarz
    oder verwackelt. Ist der Film kürzer als eine Sekunde, gibt es dort nichts; dann eben das
    erste Bild statt des grauen Platzhalters."""
    if not FFMPEG:
        return False
    for ab in ("1", "0"):
        try:
            subprocess.run([FFMPEG, "-y", *_PROTOKOLLE, "-ss", ab, "-i", quelle, "-frames:v", "1", "-q:v", "3", ziel],
                           capture_output=True, timeout=120, check=True)
        except (subprocess.SubprocessError, OSError):
            _rm(ziel)
            continue
        if os.path.exists(ziel) and os.path.getsize(ziel) > 0:
            return True
        _rm(ziel)
    return False


def _placeholder_poster(path_web, path_thumb):
    """Grauer Platzhalter mit Play-Dreieck, wenn der Browser kein Vorschaubild geliefert hat."""
    from PIL import ImageDraw
    img = Image.new("RGB", (640, 480), (87, 87, 86))
    d = ImageDraw.Draw(img)
    d.polygon([(260, 160), (260, 320), (400, 240)], fill=(255, 255, 255))
    img.save(path_web, "JPEG", quality=80)
    ImageOps.fit(img, (THUMB_SIZE, THUMB_SIZE)).save(path_thumb, "JPEG", quality=80)


def _ohne_alpha(img):
    """Für JPEG: Durchsichtige Flächen (freigestellte PNGs, WebP mit Alphakanal) auf Weiß legen. JPEG kennt keine
    Durchsichtigkeit – ein bloßes convert("RGB") ließe sie schwarz werden, ein Produktfoto stünde dann im
    schwarzen Kasten. Andere Farbräume (CMYK, Palette) werden RGB, Graustufen bleiben."""
    if img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        grund = Image.new("RGB", img.size, (255, 255, 255))
        grund.paste(img, mask=img.split()[-1])
        return grund
    if img.mode not in ("RGB", "L"):
        return img.convert("RGB")
    return img


def _varianten_schreiben(img, web_path, thumb_path, vorschau_ganz):
    """Web- und Vorschaufassung (JPEG) aus einem schon gedrehten Bild."""
    img = _ohne_alpha(img)
    web = img.copy()
    web.thumbnail((WEB_MAX, WEB_MAX))
    web.save(web_path, "JPEG", quality=85, optimize=True)
    if vorschau_ganz:
        thumb = img.copy()
        thumb.thumbnail((THUMB_SIZE, THUMB_SIZE), Image.Resampling.LANCZOS)
    else:
        thumb = ImageOps.fit(img, (THUMB_SIZE, THUMB_SIZE), Image.Resampling.LANCZOS)
    thumb.save(thumb_path, "JPEG", quality=82, optimize=True)


def varianten_erneuern(media_dir, orig_name, vorschau_ganz=False):
    """Web- und Vorschaufassung eines abgelegten Bildes aus dem Original neu schreiben, wenn das Original
    durchsichtige Flächen hat (Reparatur: vor dem 17.10.2026 wurden sie schwarz). Die neuen Dateien entstehen
    neben den alten und ersetzen sie in einem Zug. Liefert, ob etwas erneuert wurde."""
    if not orig_name or "/" in orig_name or "\\" in orig_name or orig_name.startswith("."):
        return False
    paths = media_paths(media_dir)
    orig_path = os.path.join(paths["orig"], orig_name)
    key = os.path.splitext(orig_name)[0]
    try:
        with Image.open(orig_path) as img:
            if not (img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info)):
                return False
            _pixel_pruefen(img, orig_name)
            bild = ImageOps.exif_transpose(img)
            web_neu = os.path.join(paths["web"], key + ".neu.jpg")
            thumb_neu = os.path.join(paths["thumb"], key + ".neu.jpg")
            try:
                _varianten_schreiben(bild, web_neu, thumb_neu, vorschau_ganz)
                os.replace(web_neu, os.path.join(paths["web"], key + ".jpg"))
                os.replace(thumb_neu, os.path.join(paths["thumb"], key + ".jpg"))
            finally:
                for rest in (web_neu, thumb_neu):
                    if os.path.exists(rest):
                        os.remove(rest)
    except (OSError, ValueError):
        return False
    return True


def store_upload(file_storage, media_dir, poster=None, vorschau_ganz=False):
    """Speichert Original, erzeugt Web- und Thumb-Variante. Liefert Metadaten oder wirft ValueError.
    Videos werden unverändert abgelegt; als Vorschau dient das vom Browser mitgeschickte Standbild (poster).
    vorschau_ganz: Die Vorschau eines Bildes zeigt alles, auf THUMB_SIZE verkleinert, statt des
    quadratischen Ausschnitts aus der Mitte – für Produktbilder, bei denen nichts fehlen darf."""
    name = file_storage.filename or "bild"
    ext = os.path.splitext(name)[1].lower()
    if ext not in ALLOWED_EXT and ext not in VIDEO_EXT:
        raise ValueError(f"Dateityp {ext or '(ohne Endung)'} wird nicht unterstützt.")
    paths = media_paths(media_dir)
    key = secrets.token_hex(8)
    orig_name = key + ext
    orig_path = os.path.join(paths["orig"], orig_name)
    web_path = os.path.join(paths["web"], key + ".jpg")
    thumb_path = os.path.join(paths["thumb"], key + ".jpg")

    def _cleanup():
        _rm(orig_path, web_path, thumb_path)

    try:  # erst ab hier räumt _cleanup auf, deshalb muss auch das Original hier hinein
        file_storage.save(orig_path)
    except Exception as exc:
        _cleanup()
        # Der Grund (volle Platte, fehlende Rechte) nennt den Pfad auf dem Server – der gehört
        # ins Protokoll, nicht in die Antwort.
        logging.getLogger(__name__).warning("Upload „%s“ konnte nicht abgelegt werden: %s", name, exc)
        raise ValueError(f"Die Datei „{name}“ konnte nicht gespeichert werden. Versuch es später noch einmal.")

    if ext in VIDEO_EXT:
        meta = {"lat": None, "lon": None, "altitude": None, "taken_at": None}
        width = height = None
        # Was nicht jeder Browser abspielt, wird gewandelt; das Ergebnis ersetzt das Original.
        stand, orig_name, vbreite, vhoehe = video_nachbereiten(orig_path)
        orig_path = os.path.join(paths["orig"], orig_name)
        if vbreite and vhoehe:
            width, height = vbreite, vhoehe
        # Ohne Standbild vom Browser (der es bei HEVC gar nicht erzeugen kann) zieht ffmpeg eines.
        if poster is None and FFMPEG:
            aus_film = os.path.join(paths["web"], key + ".ffmpeg.jpg")
            if _video_standbild(orig_path, aus_film):
                try:
                    with Image.open(aus_film) as bild:
                        if bild.mode not in ("RGB", "L"):
                            bild = bild.convert("RGB")
                        netz = bild.copy()
                        netz.thumbnail((WEB_MAX, WEB_MAX))
                        netz.save(web_path, "JPEG", quality=85, optimize=True)
                        ImageOps.fit(bild, (THUMB_SIZE, THUMB_SIZE), Image.Resampling.LANCZOS).save(
                            thumb_path, "JPEG", quality=82, optimize=True)
                    meta.update({"file": orig_name, "width": width, "height": height,
                                 "original_name": ursprungsname(name), "kind": "video"})
                    return meta
                except Exception:
                    pass
                finally:
                    _rm(aus_film)
        try:
            if poster is not None:
                with Image.open(poster.stream) as img:
                    # Dieselbe Pixelgrenze wie für Bilder: Ein riesiges Standbild bindet beim
                    # Drehen und Kopieren sonst hunderte Megabyte je Anfrage.
                    _pixel_pruefen(img, name)
                    img = _ohne_alpha(ImageOps.exif_transpose(img))
                    width, height = width or img.size[0], height or img.size[1]
                    web = img.copy()
                    web.thumbnail((WEB_MAX, WEB_MAX))
                    web.save(web_path, "JPEG", quality=85, optimize=True)
                    ImageOps.fit(img, (THUMB_SIZE, THUMB_SIZE), Image.Resampling.LANCZOS).save(
                        thumb_path, "JPEG", quality=82, optimize=True)
            else:
                _placeholder_poster(web_path, thumb_path)
        except Exception:
            try:
                _placeholder_poster(web_path, thumb_path)
            except Exception as exc:
                _cleanup()
                logging.getLogger(__name__).warning("Vorschau für „%s“ konnte nicht angelegt werden: %s", name, exc)
                raise ValueError(f"Für „{name}“ ließ sich keine Vorschau anlegen.")
        meta.update({"file": orig_name, "width": width, "height": height, "original_name": ursprungsname(name),
                     "kind": "video"})
        return meta

    try:
        with Image.open(orig_path) as img:
            _pixel_pruefen(img, name)
            meta = read_exif(img)
            img = ImageOps.exif_transpose(img)
            width, height = img.size
            _varianten_schreiben(img, web_path, thumb_path, vorschau_ganz)
    except ValueError:
        _cleanup()
        raise
    except Exception:
        # Pillows Meldung nennt den Pfad auf dem Server – der geht niemanden etwas an.
        _cleanup()
        raise ValueError(f"Die Datei „{name}“ konnte nicht als Bild gelesen werden.")

    meta.update({"file": orig_name, "width": width, "height": height,
                 "original_name": ursprungsname(name, meta["taken_at"]), "kind": "image"})
    return meta


def _avatar_rgb(bild):
    """Profilbild als RGB für JPEG: Durchsichtiges auf Weiß (_ohne_alpha – ein freigestelltes PNG bekäme im runden
    Rahmen sonst einen schwarzen Rand), alles andere RGB wie bisher (auch Graustufen)."""
    bild = _ohne_alpha(bild)
    return bild.convert("RGB") if bild.mode != "RGB" else bild


def store_avatar(file_storage, media_dir, gross=False):
    """Profilbild ablegen: quadratisch aus der Mitte, AVATAR_SIZE Kantenlänge, JPEG.

    Ein Profilbild wird klein gezeigt – ein Rundbild von 24 px. Alles, was darüber hinausgeht,
    kostet nur Platz und Ladezeit, deshalb wird es beim Hochladen fest auf Maß gebracht
    statt in Originalgröße gespeichert. Liefert den Dateinamen; ein etwaiger Vorgänger wird vom
    Aufrufer entfernt, nachdem der neue Name in der Datenbank steht.

    gross=True (Teilnehmende der Riegenkarten): zusätzlich das ganze Bild, längste Kante höchstens AVATAR_GROSS, unter
    demselben Namen in <media_dir>/avatar-gross/ – zum Ansehen in groß. delete_avatar räumt beide weg."""
    name = file_storage.filename or "bild"
    ext = os.path.splitext(name)[1].lower()
    if ext not in ALLOWED_EXT and ext not in (".gif",):
        raise BildFehler(f"Dateityp {ext or '(ohne Endung)'} eignet sich nicht als Profilbild.")
    file_storage.stream.seek(0, os.SEEK_END)
    groesse = file_storage.stream.tell()
    file_storage.stream.seek(0)
    if groesse > AVATAR_MAX_BYTES:
        raise BildFehler(f"„{name}“ ist mit {groesse // (1024 * 1024)} MB zu groß – "
                         f"ein Profilbild darf höchstens {AVATAR_MAX_BYTES // (1024 * 1024)} MB haben.")
    d = os.path.join(media_dir, "avatar")
    os.makedirs(d, exist_ok=True)
    key = secrets.token_hex(8)
    ziel = os.path.join(d, key + ".jpg")
    ziel_gross = None
    if gross:
        os.makedirs(os.path.join(media_dir, "avatar-gross"), exist_ok=True)
        ziel_gross = os.path.join(media_dir, "avatar-gross", key + ".jpg")
    gross_bild = None
    # Zwei Schritte, zwei Fehlerbilder: Was beim Lesen schiefgeht, ist ein Fehler der Datei und
    # gehört dem Nutzer gesagt. Was beim Schreiben schiefgeht (volle Platte, fehlende Rechte),
    # ist ein Fehler des Servers – dafür taugt „das ist kein Bild“ nicht als Auskunft.
    try:
        with Image.open(file_storage.stream) as img:
            _pixel_pruefen(img, name, AVATAR_MAX_PIXEL)
            # Bei JPEG verkleinert draft() schon beim Dekodieren – aus 4096 Pixeln werden 512,
            # ohne dass das volle Bild je im Speicher steht. Das Ergebnis ist ohnehin 256 Pixel;
            # die doppelte Kantenlänge lässt genug Spielraum für den Zuschnitt.
            # Für die große Fassung reicht die doppelte Kantenlänge nicht – dann dekodiert draft() bis AVATAR_GROSS.
            rand = AVATAR_GROSS if gross else AVATAR_SIZE * 2
            img.draft("RGB", (rand, rand))
            ganz = ImageOps.exif_transpose(img)      # Hochformat vom Telefon steht sonst quer
            bild = _avatar_rgb(ImageOps.fit(ganz, (AVATAR_SIZE, AVATAR_SIZE), Image.Resampling.LANCZOS))
            bild.load()                              # vollständig im Speicher, bevor img schließt
            if gross:
                gross_bild = ganz.copy()
                gross_bild.thumbnail((AVATAR_GROSS, AVATAR_GROSS), Image.Resampling.LANCZOS)
                gross_bild = _avatar_rgb(gross_bild)
                gross_bild.load()
    except BildFehler:
        raise
    except Exception:
        raise BildFehler(f"Die Datei „{name}“ konnte nicht als Bild gelesen werden.")
    try:
        # Ohne exif= schreibt Pillow keine Aufnahmedaten mit: Ein Profilbild soll nicht den
        # Wohnort verraten, nur weil das Telefon den Aufnahmeort hineingeschrieben hat.
        bild.save(ziel, "JPEG", quality=85, optimize=True)
        if gross_bild is not None:
            gross_bild.save(ziel_gross, "JPEG", quality=85, optimize=True)
    except OSError as exc:
        _rm(ziel, *([ziel_gross] if ziel_gross else []))
        logging.getLogger(__name__).warning("Profilbild konnte nicht abgelegt werden: %s", exc)
        raise BildFehler(f"„{name}“ konnte nicht gespeichert werden. Versuch es später noch einmal.")
    return os.path.basename(ziel)


def delete_avatar(media_dir, datei):
    """Ein abgelegtes Profilbild entfernen. Der Name kommt aus der Datenbank und darf
    keinen Pfad enthalten – sonst zeigte er aus dem Verzeichnis heraus."""
    if not datei or "/" in datei or "\\" in datei or ".." in datei:
        return
    _rm(os.path.join(media_dir, "avatar", datei), os.path.join(media_dir, "avatar-gross", datei))


def wiki_endung(file_storage):
    """Die Endung, unter der eine Artikeldatei abgelegt würde – an EINER Stelle bestimmt, damit die
    Rechteprüfung beim Hochladen (api_wiki.upload_file) und die Ablage dieselbe Antwort geben.
    Fehlt die Endung, hilft der Inhaltstyp des Browsers aus, aber nur zu einer Bildendung: Aus
    einem erfundenen "image/html" wurde sonst ein .html – und damit ein HTML-Baustein, den auch
    ein Nutzer ohne Wiki-Verwaltung einstellen konnte."""
    name = file_storage.filename or "datei"
    ext = os.path.splitext(name)[1].lower()
    if not ext and (file_storage.mimetype or "").startswith("image/"):
        ext = "." + file_storage.mimetype.split("/")[1].replace("jpeg", "jpg")
        if ext not in ALLOWED_EXT | {".gif"}:
            ext = ""
    return ext


def fehlerart(exc):
    """Die Art eines Fehlers beim Ablegen einer Datei, für die Meldung an den Nutzer – aus der Ausnahme abgeleitet, nicht
    aus ihrem Text: Pillow und das Dateisystem nennen darin Serverpfade. Den ganzen Fehler behält das Protokoll."""
    if isinstance(exc, PermissionError) or (isinstance(exc, OSError) and exc.errno == errno.EROFS):
        return "keine Schreibrechte im Ablageordner"
    if isinstance(exc, OSError) and exc.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)):
        return "Speicher voll"
    if isinstance(exc, UnidentifiedImageError):         # vor OSError: Pillow erkennt kein Bildformat
        return "Dateityp nicht lesbar"
    # BildFehler (zu viele Pixel) ist ein ValueError; abgeschnittene oder kaputte Bilder meldet Pillow als OSError ohne
    # errno, als ValueError, SyntaxError, struct- oder zlib-Fehler.
    if (isinstance(exc, (ValueError, Image.DecompressionBombError, MemoryError, EOFError, SyntaxError, struct.error,
                         zlib.error))
            or (isinstance(exc, OSError) and exc.errno is None)):
        return "Bild beschädigt oder zu groß"
    return "unbekannter Fehler – siehe Serverprotokoll"


def store_wiki_file(file_storage, media_dir):
    """Bild, Video, HTML-Baustein oder Anhang für Artikel. Bilder werden als Web-Variante
    gespeichert, alles andere unverändert. Liefert (Dateiname, 'image'|'video'|'embed'|'file')."""
    name = file_storage.filename or "datei"
    ext = wiki_endung(file_storage)
    if ext not in WIKI_EXT:
        raise ValueError(f"Dateityp {ext or '(ohne Endung)'} wird nicht unterstützt.")
    d = os.path.join(media_dir, "wiki")
    os.makedirs(d, exist_ok=True)
    key = secrets.token_hex(8)
    if ext in VIDEO_EXT or ext in DOC_EXT or ext in EMBED_EXT or ext in (".gif", ".svg"):
        out = key + ext
        try:  # ein abgebrochener Schreibvorgang darf keine Waise in media/wiki hinterlassen
            file_storage.save(os.path.join(d, out))
        except Exception:
            _rm(os.path.join(d, out))
            raise
        if ext in VIDEO_EXT:
            # Wie bei den Alben: Was nicht jeder Browser spielt, wird gewandelt. Der Artikel
            # bekommt gleich die Adresse der gewandelten Datei.
            _, out, _, _ = video_nachbereiten(os.path.join(d, out))
        kind = "video" if ext in VIDEO_EXT else "embed" if ext in EMBED_EXT else "file" if ext in DOC_EXT else "image"
        return out, kind
    with Image.open(file_storage.stream) as img:
        _pixel_pruefen(img, name)
        out = _bild_ablegen(ImageOps.exif_transpose(img), d, key)
    return out, "image"


# --- WebP-Fassung großer Artikelbilder ----------------------------------------------------
# Audit vom 04.12.2026, A3: Artikelbilder mit Durchsichtigkeit liegen als PNG (_bild_ablegen), einzelne bis 2,5 MB, und
# sieben Seiten der Strömipedia luden über 3 MB. Die Datei bleibt, wie sie ist – Verweise, ZIP-Export, PDF, Zuschneiden
# und „Original öffnen“ sehen weiter das PNG. Nur wenn der Browser ein Bild für ein <img> holt (Sec-Fetch-Dest: image)
# und WebP annimmt, bekommt er eine WebP-Fassung (media() in __init__). Sie entsteht beim ersten Abruf unter
# media/wiki_webp/<Pfad>.webp, neu, wenn das PNG jünger ist, und fällt mit ihm weg (medienpflege._webp_waisen).
WIKI_WEBP_AB = 150 * 1024        # kleinere PNGs (Symbole, Skizzen) bleiben, wie sie sind
WIKI_WEBP_QUALITAET = 88         # verlustbehaftet; die Durchsichtigkeit bleibt verlustfrei (alpha_quality 100)
WIKI_WEBP_ANTEIL = 0.7           # nur ausliefern, wenn sie höchstens 70 % des PNG wiegt
# Kleinere Fassungen (Audit vom 07.12.2026, A3): Ein Artikelbild steht oft viel kleiner da, als es ist – mit eigener
# Breite (#w=120), in einer Tabelle, am Telefon; Bilder aus der früheren Übernahme liegen zudem unverkleinert unter
# media/wiki (der Audit fand 2511 × 4134 px in 119 px). Der Artikel nennt dem Browser deshalb neben dem Bild schmalere
# Fassungen (srcset in markdown.js, „?b=<Breite>“), und der wählt nach Anzeigebreite und Pixeldichte. Die Breiten sind
# die Größen, die es schon gibt (mittlere Fassung, Slideshow, Web-Variante); abgelegt wird wie die WebP-Fassung, unter
# media/wiki_webp/<Pfad>.<Breite>.webp. GIF (Bewegung) und SVG bleiben außen vor.
WIKI_STUFEN = (MITTEL_MAX, SLIDE_MAX, WEB_MAX)
WIKI_STUFEN_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def wiki_webp(media_dir, name, breite=None):
    """(Ordner, Dateiname) dessen, was für das Artikelbild name (Pfad unter media/wiki) ausgeliefert wird: für ein PNG ab
    WIKI_WEBP_AB die WebP-Fassung, sonst – und wenn das Umwandeln scheitert oder kaum etwas spart – das PNG selbst.
    Mit breite (eine der WIKI_STUFEN) die WebP-Fassung in dieser Breite, wenn das Bild breiter ist – sonst wie ohne.
    Gleichzeitige Abrufe schreiben je eine eigene Zwischendatei und ersetzen das Ergebnis in einem Zug."""
    wurzel = os.path.join(media_dir, "wiki")
    try:
        quelle = _wiki_pfad(media_dir, name)
        endung = os.path.splitext(quelle)[1].lower()
        masse = bildmasse(quelle) if breite in WIKI_STUFEN and endung in WIKI_STUFEN_EXT else None
        if not (masse and masse[0] > breite):
            breite = None
        if not breite and (endung != ".png" or os.path.getsize(quelle) < WIKI_WEBP_AB):
            return wurzel, name
        rel = os.path.relpath(quelle, os.path.realpath(wurzel)) + (f".{breite}.webp" if breite else ".webp")
        ziel_wurzel = os.path.join(media_dir, "wiki_webp")
        ziel = os.path.join(ziel_wurzel, rel)
        if not (os.path.exists(ziel) and os.path.getmtime(ziel) >= os.path.getmtime(quelle)):
            os.makedirs(os.path.dirname(ziel), exist_ok=True)
            neu = f"{ziel}.{secrets.token_hex(4)}.neu"
            try:
                with Image.open(quelle) as img:
                    _pixel_pruefen(img, name)
                    if breite:
                        # JPEG verkleinert schon beim Dekodieren (draft) – ein Foto mit 12 Megapixeln steht so nie ganz
                        # im Speicher. Danach aufrichten wie der Browser (EXIF), dann auf die Breite bringen.
                        faktor = breite / masse[0]
                        img.draft("RGB", (int(img.size[0] * faktor) + 1, int(img.size[1] * faktor) + 1))
                    bild = ImageOps.exif_transpose(img) if breite else img
                    durchsichtig = bild.mode in ("RGBA", "LA", "PA") or "transparency" in bild.info
                    bild = bild.convert("RGBA" if durchsichtig else "RGB")
                    if breite:
                        bild = bild.resize((breite, max(1, round(masse[1] * breite / masse[0]))), Image.Resampling.LANCZOS)
                    bild.save(neu, "WEBP", quality=WIKI_WEBP_QUALITAET, alpha_quality=100, method=4)
                os.replace(neu, ziel)
            finally:
                _rm(neu)
        # Die volle WebP-Fassung muss deutlich sparen; eine schmalere genügt, sobald sie leichter ist als das Bild.
        if os.path.getsize(ziel) > os.path.getsize(quelle) * (1 if breite else WIKI_WEBP_ANTEIL):
            return wurzel, name
        return ziel_wurzel, rel.replace(os.sep, "/")
    except (OSError, ValueError, Image.DecompressionBombError):
        return wurzel, name


# Bildmaße der Artikelbilder (Audit vom 04.12.2026, A3): Die Leseansicht schreibt Breite und Höhe an jedes <img>, damit
# der Platz steht, bevor ein Bild (loading="lazy") geladen ist – sonst rutscht der Text, und ein Sprung über das
# Inhaltsverzeichnis landet daneben. Gelesen wird nur der Dateikopf, je Datei einmal je Prozess und Fassung.
_RASTER_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
_MASSE = {}      # Pfad → (Änderungszeit in ns, Größe, (Breite, Höhe) oder None)


def bildmasse(pfad):
    """(Breite, Höhe) des Rasterbildes pfad aus dem Dateikopf – None, wenn es fehlt, kein Rasterbild ist oder sich nicht
    lesen lässt. So, wie der Browser es zeigt: Liegt ein Foto laut EXIF auf der Seite (nur bei Dateien, die nicht über
    das Hochladen kamen – dort wird aufgerichtet), sind Breite und Höhe getauscht. Je Datei einmal je Prozess gelesen,
    neu bei anderer Größe oder Änderungszeit."""
    if os.path.splitext(pfad)[1].lower() not in _RASTER_EXT:
        return None
    try:
        st = os.stat(pfad)
    except OSError:
        return None
    alt = _MASSE.get(pfad)
    if alt and alt[0] == st.st_mtime_ns and alt[1] == st.st_size:
        return alt[2]
    try:
        with Image.open(pfad) as img:
            masse = img.size
            if img.format in ("JPEG", "WEBP", "PNG") and img.getexif().get(0x0112) in (5, 6, 7, 8):
                masse = (masse[1], masse[0])
    except Exception:                 # kein lesbares Bild (auch DecompressionBombError) – dann ohne Maße
        masse = None
    _MASSE[pfad] = (st.st_mtime_ns, st.st_size, masse)
    return masse


def wiki_bildmasse(media_dir, refs):
    """{ref: [Breite, Höhe]} der Rasterbilder unter refs (Pfade unter media/wiki, wie api_wiki.file_refs sie liefert).
    Was fehlt, kein Bild ist oder sich nicht lesen lässt, fehlt in der Antwort."""
    out = {}
    for ref in refs:
        try:
            masse = bildmasse(_wiki_pfad(media_dir, ref))
        except ValueError:
            continue
        if masse:
            out[ref] = [masse[0], masse[1]]
    return out


# --- Zuschneiden und Drehen -------------------------------------------------------------

# Beides geht nur bei Rasterbildern, die Pillow auch wieder schreiben kann. GIF und SVG
# bleiben außen vor: Beim GIF ginge die Bewegung verloren, das SVG ist gar kein Raster.
CROP_EXT = {".jpg", ".jpeg", ".png", ".webp"}
# Vierteldrehungen. Gezählt wird im Uhrzeigersinn, so wie der Knopf im Menü heißt; Pillows
# Transpose-Namen laufen andersherum, deshalb die Zuordnung hier an einer Stelle.
DREHUNGEN = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180,
             270: Image.Transpose.ROTATE_90}


def _wiki_pfad(media_dir, name):
    """Pfad einer Artikeldatei – und die Prüfung, dass er auch wirklich unter media/wiki liegt.
    Importierte Seiten legen ihre Bilder in Unterordnern ab, ein Name darf also Striche
    enthalten; hinausführen darf er nicht."""
    wurzel = os.path.realpath(os.path.join(media_dir, "wiki"))
    pfad = os.path.realpath(os.path.join(wurzel, name.lstrip("/")))
    if pfad != wurzel and not pfad.startswith(wurzel + os.sep):
        raise ValueError("Ungültiger Dateiname.")
    return pfad


def _bild_ablegen(img, verzeichnis, key):
    """Ein Bild als Web-Variante speichern – JPEG, oder PNG, wenn es durchsichtig ist.
    Liefert den Dateinamen."""
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    if has_alpha:
        img = img.convert("RGBA")
        out, fmt, opts = key + ".png", "PNG", {"optimize": True}
    else:
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        out, fmt, opts = key + ".jpg", "JPEG", {"quality": 85, "optimize": True}
    img.thumbnail((WEB_MAX, WEB_MAX))
    ziel = os.path.join(verzeichnis, out)
    try:
        img.save(ziel, fmt, **opts)
    except Exception:
        _rm(ziel)
        raise
    return out


def crop_wiki_image(media_dir, name, kasten):
    """Ausschnitt eines Artikelbildes als NEUE Datei; das Ausgangsbild bleibt liegen.
    So lässt sich ein Zuschnitt rückgängig machen, indem der Text wieder auf das alte Bild
    zeigt – und ein Bild, das an zwei Stellen steht, verliert nicht an beiden seine Ränder.
    Der Kasten kommt als vier Anteile (links, oben, Breite, Höhe) zwischen 0 und 1: Damit ist
    der Aufruf unabhängig davon, wie groß das Bild im Editor gerade dargestellt war."""
    quelle = _wiki_pfad(media_dir, name)
    if os.path.splitext(quelle)[1].lower() not in CROP_EXT:
        raise ValueError("Dieses Format lässt sich nicht zuschneiden.")
    if not os.path.isfile(quelle):
        raise ValueError("Das Bild ist nicht mehr da.")
    try:
        links, oben, breite, hoehe = (float(v) for v in kasten)
    except (TypeError, ValueError):
        raise ValueError("Der Ausschnitt ist unvollständig.")
    if not (0 <= links and 0 <= oben and breite > 0 and hoehe > 0
            and links + breite <= 1.001 and oben + hoehe <= 1.001):
        raise ValueError("Der Ausschnitt liegt außerhalb des Bildes.")
    d = os.path.join(media_dir, "wiki")
    os.makedirs(d, exist_ok=True)
    with Image.open(quelle) as img:
        _pixel_pruefen(img, name)
        img = ImageOps.exif_transpose(img)
        b, h = img.size
        rand = (round(links * b), round(oben * h),
                min(b, round((links + breite) * b)), min(h, round((oben + hoehe) * h)))
        if rand[2] - rand[0] < 16 or rand[3] - rand[1] < 16:
            raise ValueError("Der Ausschnitt ist zu klein.")
        return _bild_ablegen(img.crop(rand), d, secrets.token_hex(8))


def rotate_wiki_image(media_dir, name, grad):
    """Ein Artikelbild um eine Vierteldrehung im Uhrzeigersinn kippen – als NEUE Datei, aus
    demselben Grund wie beim Zuschneiden: Ein Bild, das an zwei Stellen steht, soll sich nicht
    an beiden mitdrehen, und ein versehentlicher Klick bleibt mit Strg+Z zurücknehmbar.
    Gedreht wird in Vierteln (90, 180, 270); alles andere führte zu schrägen Rändern."""
    quelle = _wiki_pfad(media_dir, name)
    if os.path.splitext(quelle)[1].lower() not in CROP_EXT:
        raise ValueError("Dieses Format lässt sich nicht drehen.")
    if not os.path.isfile(quelle):
        raise ValueError("Das Bild ist nicht mehr da.")
    try:
        schritt = DREHUNGEN[int(grad)]
    except (TypeError, ValueError, KeyError):
        raise ValueError("Gedreht wird in Vierteln: 90, 180 oder 270 Grad.")
    d = os.path.join(media_dir, "wiki")
    os.makedirs(d, exist_ok=True)
    with Image.open(quelle) as img:
        _pixel_pruefen(img, name)
        # exif_transpose zuerst: Sonst drehte die Vierteldrehung ein Bild, das der Browser
        # wegen seiner Aufnahmerichtung ohnehin schon gekippt zeigt, um eine Vierteldrehung
        # zu viel. Nach dem Ablegen steht die Richtung fest im Bild, nicht mehr im EXIF.
        return _bild_ablegen(ImageOps.exif_transpose(img).transpose(schritt), d, secrets.token_hex(8))


def delete_photo_files(media_dir, file):
    key = os.path.splitext(file)[0]
    _rm(*(os.path.join(media_dir, sub, fn)
          for sub, fn in (("orig", file), ("web", key + ".jpg"), ("thumb", key + ".jpg"), ("slide", key + ".webp"),
                          ("mittel", key + ".jpg"))))


def _abgeleitet(media_dir, web_name, unterordner, endung, schreiben):
    """Eine kleinere Fassung der Web-Variante web_name („<key>.jpg“) unter media_dir/unterordner – angelegt beim ersten
    Abruf und neu, wenn die Web-Variante jünger ist (nach einer Reparatur). schreiben(bild, ziel) schreibt sie. Liefert
    (Ordner, Dateiname) der auszuliefernden Datei; geht das Umwandeln nicht, die Web-Variante selbst. Gleichzeitige
    Abrufe schreiben je eine eigene Zwischendatei und ersetzen das Ergebnis in einem Zug."""
    web_dir = os.path.join(media_dir, "web")
    if not web_name or "/" in web_name or "\\" in web_name or web_name.startswith("."):
        return web_dir, web_name
    quelle = os.path.join(web_dir, web_name)
    ziel_dir = os.path.join(media_dir, unterordner)
    name = os.path.splitext(web_name)[0] + endung
    ziel = os.path.join(ziel_dir, name)
    try:
        if os.path.exists(ziel) and os.path.getmtime(ziel) >= os.path.getmtime(quelle):
            return ziel_dir, name
        os.makedirs(ziel_dir, exist_ok=True)
        neu = os.path.join(ziel_dir, f"{name}.{secrets.token_hex(4)}.neu")
        try:
            with Image.open(quelle) as img:
                _pixel_pruefen(img, web_name)
                schreiben(_ohne_alpha(img), neu)
            os.replace(neu, ziel)
        finally:
            _rm(neu)
    except (OSError, ValueError):
        return web_dir, web_name
    return ziel_dir, name


def slide_variante(media_dir, web_name):
    """Die Slideshow-Fassung (WebP, längste Kante SLIDE_MAX) zur Web-Variante web_name (_abgeleitet)."""
    def schreiben(bild, ziel):
        bild.thumbnail((SLIDE_MAX, SLIDE_MAX), Image.Resampling.LANCZOS)
        bild.save(ziel, "WEBP", quality=SLIDE_QUALITAET, method=4)
    return _abgeleitet(media_dir, web_name, "slide", ".webp", schreiben)


def mittel_variante(media_dir, web_name):
    """Die mittlere Fassung (JPEG, längste Kante MITTEL_MAX) zur Web-Variante web_name (_abgeleitet) – für Bilder, die
    um 200 px groß dastehen. Liegt unter media_dir/mittel mit demselben Namen wie die Web-Variante."""
    def schreiben(bild, ziel):
        bild.thumbnail((MITTEL_MAX, MITTEL_MAX), Image.Resampling.LANCZOS)
        bild.save(ziel, "JPEG", quality=MITTEL_QUALITAET, optimize=True)
    return _abgeleitet(media_dir, web_name, "mittel", ".jpg", schreiben)
