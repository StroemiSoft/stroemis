"""Gemeinsame Welt der Materialtests – selbst kein Test (kein „test_“ im Namen, scripts/tests.py startet sie nicht).

Kleine Bausteine statt eines eigenen Aufbaus je Testdatei (Plan „Tests der Materialablage nach Funktion umbauen“,
Grundsatz 2). Die Grundbausteine standen bis Dezember 2026 in test_material.py, test_material_trennung.py,
test_material_ueberblick.py, test_material_set_rueckbau.py und test_material_bericht.py; die noch vorhandenen importieren
sie von hier und reichen sie weiter, damit ältere Testdateien unverändert laufen.

    app, k = umgebung(tmp)              # Admin plus je Rolle ein Konto (k["wart"], k["pruefer"], k["fuehrung"] …)
    t = welt(tmp)                       # dazu Katalog, Prüfformulare und eine Gliederung mit den Standardfreigaben
    fid = ordner(t.w, t.gid, "Lager")   # Ordner, Artikel, Durchgang, Prüfung – je ein Aufruf
    iid = neuer_artikel(t.w, t.ids["hms"], fid)["id"]
    rid = durchgang(t.w, fid, "Platzhalter")
    pid = pruefung_festschreiben(t.p, iid, rid)

Alle Namen, Hersteller, Nummern und Prüfpunkte sind erfunden und nur für den Test da."""
import contextlib
import hashlib
import importlib.util
import io
import json
import logging
import os
import re
import sqlite3
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (WURZEL, os.path.join(WURZEL, "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from PIL import Image  # noqa: E402

H = {"X-Requested-With": "XMLHttpRequest"}
API = "/api/material"


def _heute():
    """Der Kalendertag, mit dem der Server rechnet (deutsche Zeit) – nicht der des Testrechners."""
    from app.material.services import heute
    return heute()


heute = _heute


def make_app(tmp):
    os.environ.update({
        "DATA_DIR": tmp, "COOKIE_SECURE": "false", "BASE_URL": "https://strömis.de",
        "ADMIN_EMAIL": "admin@example.org", "ADMIN_PASSWORD": "geheim123", "VIDEOPFLEGE": "0",
    })
    from app import create_app
    app = create_app()
    app.config["TESTING"] = True
    return app


def anmelden(app, mail, pw):
    c = app.test_client()
    r = c.post("/api/auth/login", json={"email": mail, "password": pw})
    assert r.status_code == 200, (mail, r.get_json())
    return c


def unterschrift_daten(text="T", breite=420, hoehe=160):
    """Eine gezeichnete Unterschrift als data:-URL, wie sie das Signatur-Pad liefert (PNG mit Alpha)."""
    import base64
    from PIL import ImageDraw
    bild = Image.new("RGBA", (breite, hoehe), (0, 0, 0, 0))
    zeichnen = ImageDraw.Draw(bild)
    zeichnen.line([(20, 120), (80, 40), (140, 110), (200, 50), (260, 115), (330, 60)], fill=(10, 20, 90, 255), width=6)
    zeichnen.text((30, 130), text, fill=(10, 20, 90, 255))
    buf = io.BytesIO()
    bild.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def unterschreiben(c):
    """Eigene Unterschrift im Profil hinterlegen – ohne sie lässt sich nichts festschreiben (Lieferung 3)."""
    r = c.put("/api/material/unterschrift", json={"bild": unterschrift_daten()})
    assert r.status_code == 200 and r.json["unterschrift"].startswith("data:image/png;base64,"), r.get_json()


# --- Mails ------------------------------------------------------------------------------------------------------------

def mails_abfangen(dienst, f=None):
    """Mails eines Dienstes (Modul mit HINTERGRUND) direkt statt im Hintergrund und über den Ersatz der Nahtstelle des
    Versand-Wrappers (mailprotokoll.versand): f(an, betreff, text) -> bool sagt, ob der „Mailserver“ die Mail annimmt
    (ohne f: jede). Echte Mails gehen nie hinaus; ein Mailserver gilt als eingerichtet (mailprotokoll.MAILSERVER).
    Liefert den alten Stand für mails_zurueck."""
    from app.material.services import mailprotokoll
    alt = (dienst, dienst.HINTERGRUND, mailprotokoll.versand, mailprotokoll.MAILSERVER)
    dienst.HINTERGRUND = lambda fn, *a: fn(*a)
    mailprotokoll.versand = lambda an, betreff, text: ((True, "angenommen (Test)") if f is None or f(an, betreff, text)
                                                      else (False, "abgewiesen (Test)"))
    mailprotokoll.MAILSERVER = lambda: True
    return alt


def mails_zurueck(alt):
    from app.material.services import mailprotokoll
    dienst, dienst.HINTERGRUND, mailprotokoll.versand, mailprotokoll.MAILSERVER = alt


@contextmanager
def mails(dienst):
    """Mails des Dienstes direkt und nur in eine Liste [(an, betreff, text), …] – ein Mailserver gilt als eingerichtet."""
    liste = []
    alt = mails_abfangen(dienst, lambda an, betreff, inhalt: liste.append((an, betreff, inhalt)) or True)
    try:
        yield liste
    finally:
        mails_zurueck(alt)


@contextmanager
def ohne_post():
    """Mails der Produktmeldungen nicht verschicken, sondern verwerfen (wie in test_material.test_produktmeldung)."""
    from app.material.services import meldung
    alt = mails_abfangen(meldung, lambda an, betreff, inhalt: True)
    try:
        yield
    finally:
        mails_zurueck(alt)


# --- Konten und Freigaben ---------------------------------------------------------------------------------------------

# Je App (umgebung): der Client der Verwaltung, die Kennungen der Testkonten und das Grundrecht, das jedes von ihnen
# an jeder neuen Gliederung bekommt (gliederung) – so, wie Schritt 8 der Migration die Stufen aus Phase 1 in Freigaben
# umgesetzt hat. Seit Phase 2 gibt es Bestand nur über Freigaben je Ordner.
_KONTEN = {}


def _konten(app):
    return _KONTEN.setdefault(app, {"adm": None, "ids": {}, "grund": {}})


def neues_konto(app, mail, grund=None, stufe=None, **felder):
    """Ein Konto über die Nutzerverwaltung anlegen und anmelden – mit Namen (ohne Namen kein Modulzugang), wenn felder
    nichts anderes sagt. grund: „lesen“ oder „verwalten“ – das Konto bekommt es an jeder Gliederung, die gliederung()
    danach anlegt. stufe: Stufe in der Materialablage – Vorgabe 1 (Mitglied, wie neue Konten) mit Namen, 0 ohne; ein
    „material“ in felder["rechte"] geht vor. Liefert (Client, Kennung)."""
    adm = _konten(app)["adm"]
    daten = dict({"email": mail, "password": "passwort1", "name": mail.split("@")[0]}, **felder)
    rechte = dict(daten.get("rechte") or {})
    rechte.setdefault("material", (1 if (daten.get("name") or "").strip() else 0) if stufe is None else stufe)
    daten["rechte"] = rechte
    r = adm.post("/api/admin/users", json=daten)
    assert r.status_code == 201, (mail, r.get_json())
    uid = r.json["user"]["id"]
    _konten(app)["ids"][mail.split("@")[0]] = uid
    if grund:
        _konten(app)["grund"][uid] = grund
    return anmelden(app, mail, "passwort1"), uid


def umgebung(tmp):
    """Admin plus je ein Konto für jede Rolle des Moduls. Stufen und Häkchen werden über die Nutzerverwaltung vergeben –
    so ist dieser Weg mitgeprüft; die Rechte am Bestand vergibt gliederung() als Freigaben. katalog ist die
    Material-Verwaltung (Stufe 2, keine Plattform-Verwaltung); der Materialwart hat Stufe 1 – mit 2 wäre er
    Material-Verwaltung und sähe alles, die Trennungstests prüften dann nichts mehr. nutzer hat keine Stufe."""
    app = make_app(tmp)
    adm = anmelden(app, "admin@example.org", "geheim123")
    _KONTEN.pop(app, None)
    _konten(app)["adm"] = adm
    k = {"adm": adm}
    k["katalog"], k["katalog_id"] = neues_konto(app, "katalog@example.org", "lesen", rechte={"material": 3})
    k["wart"], k["wart_id"] = neues_konto(app, "wart@example.org", "verwalten", rechte={"material": 1})
    k["fuehrung"], k["fuehrung_id"] = neues_konto(app, "fuehrung@example.org", "lesen", rechte={"material": 1})
    k["pruefer"], k["pruefer_id"] = neues_konto(app, "pruefer@example.org", "lesen", mat_pruefer=True,
                                                urkundennummer="1012-4711")
    k["nutzer"], k["nutzer_id"] = neues_konto(app, "nutzer@example.org", stufe=0)
    # Prüfer und Materialwart hinterlegen ihre Unterschrift: Festschreiben und Aussondern brauchen sie. Der Materialwart
    # verwaltet vor der ersten Gliederung noch nichts und darf deshalb noch nicht unterschreiben (darf_unterschreiben) –
    # seine kommt über den Dienst.
    unterschreiben(k["pruefer"])
    unterschrift_hinterlegen(app, k["wart_id"])
    return app, k


def unterschrift_hinterlegen(app, uid):
    """Wie PUT /api/material/unterschrift (mit Journal unter dem Namen des Kontos), aber ohne Modulzugang."""
    from flask import g
    with app.test_request_context():
        from app import db
        from app.material.services import unterschrift
        g.user = db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
        unterschrift.setzen(g.user, unterschrift_daten())


def freigeben(adm, fid, uid, recht, bis=None):
    """Eine Freigabe direkt in die Datenbank schreiben (Vergeben über die Oberfläche ist Sache des Reiters „Freigaben“
    in „Ordner bearbeiten“). Ein Grundrecht (lesen, verwalten) ersetzt ein vorhandenes am selben Ordner, eine
    Prüffreigabe die vorhandene; ohne bis läuft eine Prüffreigabe bis heute + 365 Tage, ein Grundrecht unbefristet.
    bis: date oder 'JJJJ-MM-TT'. Liefert die Kennung der Zeile."""
    if recht == "pruefen" and bis is None:
        bis = _heute() + timedelta(days=365)
    bis = bis.isoformat() if hasattr(bis, "isoformat") else bis
    with adm.application.app_context():
        from app import db
        von = db.query("SELECT id FROM users WHERE recht_verwaltung = 3 ORDER BY id LIMIT 1", one=True)
        arten = ("lesen", "verwalten") if recht in ("lesen", "verwalten") else (recht,)
        with db.transaction():
            db.execute(f"DELETE FROM mat_folder_grant WHERE folder_id = ? AND user_id = ? "
                       f"AND permission IN ({','.join('?' * len(arten))})", (fid, uid, *arten))
            return db.execute("INSERT INTO mat_folder_grant (folder_id, user_id, permission, valid_until, granted_by, "
                              "created_at) VALUES (?,?,?,?,?,?)", (fid, uid, recht, bis, von["id"] if von else None,
                                                                   db.now()))


def standardfreigaben(adm, fid):
    """Die Freigaben der Testkonten an einer Gliederung: ihr Grundrecht (umgebung, neues_konto) und für jedes Konto mit
    Häkchen „Prüfer“ – auch Admin und Materialwart, falls ein Test es setzt – eine Prüffreigabe."""
    k = _konten(adm.application)
    for uid, recht in k["grund"].items():
        freigeben(adm, fid, uid, recht)
    with adm.application.app_context():
        from app import db
        haekchen = [r["id"] for r in db.query("SELECT id FROM users WHERE mat_pruefer = 1 ORDER BY id")]
    for uid in haekchen:
        freigeben(adm, fid, uid, "pruefen")


def konto(app, adresse, freigaben=(), **felder):
    """Ein weiteres Konto „<adresse>@example.org“ mit Freigaben [(Ordner, Recht), …]; felder wie bei neues_konto
    (mat_pruefer, urkundennummer, name …). Liefert (Client, Kennung)."""
    c, uid = neues_konto(app, f"{adresse}@example.org", **felder)
    adm = _konten(app)["adm"]
    for fid, recht in freigaben:
        freigeben(adm, fid, uid, recht)
    return c, uid


def zweiter_pruefer(app, adm):
    """Eine zweite Prüferin mit denselben Freigaben wie „pruefer“: lesen und pruefen an jeder Gliederung – an den
    schon vorhandenen gleich, an späteren über gliederung()."""
    c, uid = neues_konto(app, "pruefer2@example.org", "lesen", name="Prüferin Zwei", mat_pruefer=True,
                         urkundennummer="1012-4712")
    with app.app_context():
        from app import db
        vorhanden = [r["id"] for r in db.query("SELECT id FROM mat_folder WHERE parent_id IS NULL AND kind = 'gliederung' "
                                               "AND system_kind IS NULL")]
    for gid in vorhanden:
        freigeben(adm, gid, uid, "lesen")
        freigeben(adm, gid, uid, "pruefen")
    unterschreiben(c)
    return c


# --- Katalog, Ordner, Artikel -----------------------------------------------------------------------------------------

def katalog_grund(adm):
    """Zwei Kategorien und drei Produkte (textil, Metall, sonstiges) für die Tests."""
    r = adm.post("/api/material/kategorien", json={"name": "PSA gegen Absturz"})
    assert r.status_code == 201, r.get_json()
    psa = r.json["kategorie"]["id"]
    r = adm.post("/api/material/kategorien", json={"name": "Gurte", "parent_id": psa, "norm": "EN 361",
                                                   "default_material_kind": "textil", "default_interval_months": 12})
    assert r.status_code == 201, r.get_json()
    gurte = r.json["kategorie"]["id"]
    r = adm.post("/api/material/kategorien", json={"name": "Karabiner", "parent_id": psa, "norm": "EN 362",
                                                   "default_material_kind": "metall_hardware"})
    karabiner = r.json["kategorie"]["id"]
    r = adm.post("/api/material/produkte", json={"category_id": gurte, "manufacturer": "Testwerk", "model": "Gurt Alpha",
                                                 "article_no": "GA-100", "material_kind": "textil", "lifetime_years": 10})
    assert r.status_code == 201, r.get_json()
    gurt = r.json["produkt"]["id"]
    r = adm.post("/api/material/produkte", json={"category_id": karabiner, "manufacturer": "Testwerk",
                                                 "model": "HMS Beta", "article_no": "HB-7", "material_kind": "metall_hardware",
                                                 "interval_months": 12})
    assert r.status_code == 201, r.get_json()
    hms = r.json["produkt"]["id"]
    return {"psa": psa, "gurte": gurte, "karabiner": karabiner, "gurt": gurt, "hms": hms}


def formular_neu(c, ziel, titel, punkte, aktivieren=True):
    """Ein Prüfformular wie bis Schema 37 „generisch“ ({"kategorie_id"}) bzw. „spezifisch“ ({"produkt_id"}): seit dem
    Formular-Pool (Schritt 38) ein neues Formular im Pool der Kategorie (bzw. der Kategorie des Produkts), aktiviert und
    als Standard der Kategorie bzw. dem Produkt zugewiesen; aktivieren=False lässt es als Entwurf ohne Zuweisung.
    Liefert die Kennung der Version."""
    if "kategorie_id" in ziel:
        kid, wem = ziel["kategorie_id"], {"kategorien": [ziel["kategorie_id"]], "produkte": []}
    else:
        r = c.get(f"/api/material/produkte/{ziel['produkt_id']}")
        assert r.status_code == 200, r.get_json()
        kid, wem = r.json["produkt"]["category_id"], {"kategorien": [], "produkte": [ziel["produkt_id"]]}
    r = c.post("/api/material/formular-pool", json={"kategorie_id": kid, "titel": titel, "punkte": punkte})
    assert r.status_code == 201, r.get_json()
    fid = r.json["formular"]["id"]
    if aktivieren:
        assert c.post(f"/api/material/formulare/{fid}/aktivieren", json={}).status_code == 200
        r = c.put(f"/api/material/formular-pool/{r.json['formular']['formular_id']}/zuweisung", json=wem)
        assert r.status_code == 200, r.get_json()
    return fid


PUNKT_JA = [{"text": "Platzhalter Ja", "art": "yesno", "soll": "ja"}]


def kategorie_neu(c, name, parent=None, **felder):
    """Eine Kategorie (unter parent) über die Schnittstelle – liefert die Kennung. (Bis Dezember 2026 in
    test_material_formular_pool.)"""
    r = c.post(f"{API}/kategorien", json=dict({"name": name, "parent_id": parent}, **felder))
    assert r.status_code == 201, r.get_json()
    return r.json["kategorie"]["id"]


def produkt_neu(c, kategorie, modell, nr, **felder):
    """Ein Metallprodukt von „Testwerk“ mit zwölf Monaten Prüfintervall – liefert die Kennung. (Bis Dezember 2026 in
    test_material_formular_pool.)"""
    r = c.post(f"{API}/produkte", json=dict({"category_id": kategorie, "manufacturer": "Testwerk", "model": modell,
                                             "article_no": nr, "material_kind": "metall_hardware",
                                             "interval_months": 12}, **felder))
    assert r.status_code == 201, r.get_json()
    return r.json["produkt"]["id"]


def pool_neu(c, kategorie, titel, punkte=PUNKT_JA, aktivieren=True, **d):
    """Ein Formular im Pool der Kategorie (Schritt 38), auf Wunsch aktiviert, ohne Zuweisung – liefert (Formular,
    Version). (Bis Dezember 2026 in test_material_formular_pool und test_material_untergruppen.)"""
    r = c.post(f"{API}/formular-pool", json=dict({"kategorie_id": kategorie, "titel": titel, "punkte": punkte}, **d))
    assert r.status_code == 201, r.get_json()
    f = r.json["formular"]
    if aktivieren:
        assert c.post(f"{API}/formulare/{f['id']}/aktivieren", json={}).status_code == 200
    return f["formular_id"], f["id"]


def zuweisen(c, pf, kategorien=(), produkte=()):
    """Die vollständige Zuweisung eines Formulars aus dem Pool (PUT …/zuweisung) – liefert die Antwort."""
    return c.put(f"{API}/formular-pool/{pf}/zuweisung", json={"kategorien": list(kategorien), "produkte": list(produkte)})


def geltend(c, pid):
    """Das Formular, das für das Produkt gilt (produkt.formular), oder None."""
    r = c.get(f"{API}/produkte/{pid}")
    assert r.status_code == 200, r.get_json()
    return r.json["produkt"]["formular"]


def pruef_formulare(kp, ids):
    """Aktive Formulare: Standard für Gurte, dem Gurt Alpha zugewiesen (geht dem Standard vor), Standard für
    Karabiner. Inhalte erfunden, nur für den Test."""
    def form(ziel, titel, punkte):
        return formular_neu(kp, ziel, titel, punkte)
    # „kritisch“ an einigen Punkten: so sendeten Formular-Editor und Katalogdateien bis zum 03.11.2026 – seitdem übergangen.
    return {
        "generisch": form({"kategorie_id": ids["gurte"]}, "Gurt generisch", [
            {"gruppe": "Band", "text": "Testpunkt generisch", "art": "yesno", "soll": "nein", "kritisch": True}]),
        "spezifisch": form({"produkt_id": ids["gurt"]}, "Gurt spezifisch", [
            {"gruppe": "Band", "text": "Testpunkt Schnitt", "art": "yesno", "soll": "nein", "kritisch": True},
            {"gruppe": "Band", "text": "Testpunkt Kennzeichnung", "art": "yesno", "soll": "ja"},
            {"text": "Testpunkt Messwert", "art": "number"},
            {"text": "Testpunkt Bemerkung", "art": "text", "pflicht": False}]),
        "karabiner": form({"kategorie_id": ids["karabiner"]}, "Karabiner generisch", [
            {"text": "Testpunkt Verschluss", "art": "yesno", "soll": "ja", "kritisch": True},
            {"text": "Testpunkt Verschleiß", "art": "yesno", "soll": "nein"}]),
    }


# Lebensdauer nach Nutzung (Schritt 41): Die Tests aus der Zeit davor rechnen mit „ohne Benutzung“ – als Startklasse
# jeder Gliederung aus gliederung() und als Nutzung jeder Prüfung über abschluss()/festschreiben() (nutzung=… überschreibt,
# nutzung=None setzt keine) –, und gliederung() stellt „ohne Benutzung“ in der Wertetabelle auf NUTZUNG_TEST_JAHRE: Die
# Nutzung reicht dann über jede Herstellerangabe hinaus, und das Lebensende ist wie vorher genau Herstellung +
# Lebensdauer (Grenze „hersteller“). Die Rechnung mit den Startwerten prüft test_mat_lebensdauer.py.
NUTZUNG_TEST = "ohne"
NUTZUNG_TEST_JAHRE = 50


def nutzung_setzen(c, pid, nutzung=NUTZUNG_TEST):
    """Die Nutzung am Entwurf, wenn sein Formular sie verlangt und noch keine gewählt ist – auch, wenn nur die Startklasse
    des Ordners vorausgewählt ist (vorbelegt, seit 30.11.2026) – still: ein fremder oder festgeschriebener Entwurf
    antwortet ohnehin mit seinem Fehler beim Festschreiben."""
    if nutzung is None:
        return
    r = c.get(f"/api/material/pruefungen/{pid}")
    n = r.get_json().get("pruefung", {}).get("nutzung") if r.status_code == 200 else None
    if n and n.get("pflicht") and (not n.get("wahl") or n.get("vorbelegt")):
        c.put(f"/api/material/pruefungen/{pid}", json={"nutzung": nutzung})


def gliederung(c, name="OG Musterstadt", standard=True):
    """Eine Gliederung auf oberster Ebene mit ihren Systemordnern – angelegt von der Verwaltung, denn nur sie darf das
    seit Phase 2. c: irgendein Client der App (er bestimmt nur die App). standard: die Testkonten bekommen dort ihre
    Freigaben (standardfreigaben); ohne sie hat die Gliederung keinen Verwalter außer der Verwaltung – so entsteht eine
    fremde Gliederung. Liefert (Kennung, {"gesperrt": …, "ausgesondert": …})."""
    adm = _konten(c.application)["adm"] or c
    r = adm.post("/api/material/ordner", json={"name": name, "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    gid = r.json["ordner"]["id"]
    if standard:
        standardfreigaben(adm, gid)
    with adm.application.app_context():
        from app import db
        system = {o["system_kind"]: o["id"] for o in db.query(
            "SELECT id, system_kind FROM mat_folder WHERE parent_id = ? AND system_kind IS NOT NULL", (gid,))}
        # Startklasse NUTZUNG_TEST und ihre Jahre (oben) direkt, ohne Journal – die Gliederung ist eben angelegt, es gibt
        # nichts nachzurechnen.
        db.execute("UPDATE mat_folder SET usage_start_class = ? WHERE id = ?", (NUTZUNG_TEST, gid))
        db.execute("UPDATE mat_usage_class SET lifetime_years = ? WHERE code = ?", (NUTZUNG_TEST_JAHRE, NUTZUNG_TEST))
    return gid, system


def ordner(c, parent_id, name, kind="standort"):
    """Ein Ordner unter parent_id (kind: standort, fahrzeug, set, sonstiges …) – liefert die Kennung."""
    r = c.post("/api/material/ordner", json={"name": name, "kind": kind, "parent_id": parent_id})
    assert r.status_code == 201, r.get_json()
    return r.json["ordner"]["id"]


def neuer_artikel(c, produkt_id, ordner_id, **felder):
    r = c.post("/api/material/artikel", json=dict(felder, product_id=produkt_id, folder_id=ordner_id))
    assert r.status_code == 201, r.get_json()
    return r.json["artikel"]


def sperren(p, iid, grund="rueckruf"):
    """Einen Artikel sperren (Prüfer; „verlust“ geht auch ohne Prüfung) – liefert den Artikel. Kopie aus
    test_material_ueberblick – die Datei ist seit dem Umbau export_bericht fort, ihre Importierer holen ihn von hier)."""
    r = p.post(f"/api/material/artikel/{iid}/sperren", json={"grund": grund, "text": "Testsperre"})
    assert r.status_code == 200, r.get_json()
    return r.json["artikel"]


def global_suchen(c, q, **mehr):
    """Die globale Seriennummernsuche – bestätigt (POST /api/material/globalsuche)."""
    return c.post("/api/material/globalsuche", json=dict({"q": q, "bestaetigt": True}, **mehr), headers=H)


def such_protokoll(app):
    """Das Protokoll der globalen Suchen (mat_global_search), älteste Zeile zuerst."""
    return zeilen(app, "SELECT * FROM mat_global_search ORDER BY id")


def jpeg(breite=320, hoehe=240):
    """Ein rotes JPEG als Datei-Objekt (Fotos von Ordnern, Produkten, Mängeln)."""
    buf = io.BytesIO()
    Image.new("RGB", (breite, hoehe), (200, 30, 30)).save(buf, "JPEG")
    buf.seek(0)
    return buf


def artikel_lesen(c, iid):
    """GET /api/material/artikel/<iid> mit 200 – liefert den Artikel als JSON."""
    r = c.get(f"{API}/artikel/{iid}")
    assert r.status_code == 200, r.get_json()
    return r.json["artikel"]


def item(app, iid):
    """Die Zeile des Artikels in mat_item (als dict)."""
    return dict(zeilen(app, "SELECT * FROM mat_item WHERE id = ?", (iid,))[0])


def journal(app, iid, aktion):
    """Journaleinträge des Artikels mit dieser Aktion, älteste zuerst; vorher/nachher als JSON gelesen."""
    import json
    out = [dict(r) for r in zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'item' AND entity_id = ? AND action = ? "
                                        "ORDER BY id", (iid, aktion))]
    for j in out:
        j["vorher"] = json.loads(j["before_json"]) if j["before_json"] else None
        j["nachher"] = json.loads(j["after_json"]) if j["after_json"] else None
    return out


def beantragen(c, iid, **d):
    """Einen Änderungsantrag am Artikel stellen (mit Platzhalter-Begründung)."""
    d.setdefault("begruendung", "Platzhalter: Etikett beim Prüfen anders abgelesen")
    return c.post(f"{API}/artikel/{iid}/antrag", headers=H, json=d)


def bestaetigen(c, aid, **d):
    return c.post(f"{API}/antraege/{aid}/bestaetigen", headers=H, json=d)


def welt(tmp, name="OG Musterstadt"):
    """umgebung mit Katalog (katalog_grund), aktiven Prüfformularen und einer Gliederung mit den Standardfreigaben.
    Liefert ein SimpleNamespace: app, k (Konten aus umgebung), adm, w (Materialwart), p (Prüfer), f (Führungskraft),
    ids (Katalog), gid und system (Systemordner der Gliederung)."""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], ids)
    gid, system = gliederung(k["adm"], name)
    return SimpleNamespace(app=app, k=k, adm=k["adm"], w=k["wart"], p=k["pruefer"], f=k["fuehrung"], ids=ids, gid=gid,
                           system=system)


def zwei_gliederungen(tmp):
    """Zwei Gliederungen nebeneinander. A („OG Musterstadt“) mit den Konten aus umgebung und ihren Standardfreigaben
    (wart verwaltet, fuehrung und katalog lesen, pruefer liest und prüft); B („OG Nachbarstadt“) mit eigenem Verwalter
    wart_b und eigener Prüferin pruefer_b – niemand aus A hat dort eine Freigabe. Je Gliederung ein Lager mit einem
    Karabiner (aktives Formular); in B dazu ein Prüfdurchgang über das Lager und ein Entwurf der Prüferin darin.

    Liefert ein SimpleNamespace: app, k (Konten aus umgebung), adm, ids (Katalog), a/b (Gliederungen), sys_a/sys_b
    (Systemordner), lager_a/lager_b, art_a/art_b (Artikel als JSON), wart_a (= k["wart"]), wart_b, wart_b_id,
    pruefer_b, pruefer_b_id, durchgang_b, entwurf_b."""
    app, k = umgebung(tmp)
    adm = k["adm"]
    ids = katalog_grund(adm)
    pruef_formulare(k["katalog"], ids)
    a, sys_a = gliederung(adm, "OG Musterstadt")
    b, sys_b = gliederung(adm, "OG Nachbarstadt", standard=False)
    wart_b, wart_b_id = neues_konto(app, "wart_b@example.org", name="Wart Nachbarstadt")
    pruefer_b, pruefer_b_id = neues_konto(app, "pruefer_b@example.org", name="Prüferin Nachbarstadt", mat_pruefer=True,
                                          urkundennummer="1012-9001")
    freigeben(adm, b, wart_b_id, "verwalten")
    freigeben(adm, b, pruefer_b_id, "lesen")
    freigeben(adm, b, pruefer_b_id, "pruefen")
    lager_a = ordner(k["wart"], a, "Lager Musterstadt")
    lager_b = ordner(wart_b, b, "Lager Nachbarstadt")
    art_a = neuer_artikel(k["wart"], ids["hms"], lager_a, serial_no="TEST-A-0001")
    art_b = neuer_artikel(wart_b, ids["hms"], lager_b, serial_no="TEST-B-0001")
    r = wart_b.post("/api/material/durchgaenge", json={"folder_id": lager_b, "titel": "Testdurchgang Nachbarstadt"})
    assert r.status_code == 201, r.get_json()
    durchgang_b = r.json["durchgang"]["id"]
    r = starten(pruefer_b, art_b["id"], durchgang_id=durchgang_b)
    assert r.status_code == 201, r.get_json()
    return SimpleNamespace(app=app, k=k, adm=adm, ids=ids, a=a, sys_a=sys_a, b=b, sys_b=sys_b, lager_a=lager_a,
                           lager_b=lager_b, art_a=art_a, art_b=art_b, wart_a=k["wart"], wart_b=wart_b,
                           wart_b_id=wart_b_id, pruefer_b=pruefer_b, pruefer_b_id=pruefer_b_id,
                           durchgang_b=durchgang_b, entwurf_b=r.json["pruefung"]["id"])


# --- Prüfungen und Durchgänge -----------------------------------------------------------------------------------------

def starten(c, iid, **d):
    return c.post(f"/api/material/artikel/{iid}/pruefungen", json=d)


def abschluss(c, pid, **d):
    nutzung_setzen(c, pid, d.pop("nutzung", NUTZUNG_TEST))
    return c.post(f"/api/material/pruefungen/{pid}/festschreiben", json=d)


def festschreiben(c, pid, **d):
    nutzung_setzen(c, pid, d.pop("nutzung", NUTZUNG_TEST))
    return c.post(f"/api/material/pruefungen/{pid}/festschreiben", json=d)


def pruefung_festschreiben(c, iid, rid=None, ergebnis="einsatzbereit", **d):
    """Eine Prüfung beginnen (im Durchgang rid, sonst wie das System zuordnet) und mit ergebnis festschreiben – gemeldete
    Mängel gelten als gesehen. Liefert die Kennung der Prüfung."""
    r = starten(c, iid, **({"durchgang_id": rid} if rid else {}))
    assert r.status_code in (200, 201), r.get_json()
    pr = r.json["pruefung"]
    r = festschreiben(c, pr["id"], ergebnis=ergebnis, maengel_gesehen=[m["id"] for m in pr["maengel"]], **d)
    assert r.status_code == 200, r.get_json()
    return pr["id"]


def durchgang(c, fid, titel="Platzhalter-Durchgang"):
    """Einen Prüfdurchgang über den Ordner eröffnen – liefert seine Kennung."""
    r = c.post(f"{API}/durchgaenge", json={"folder_id": fid, "titel": titel})
    assert r.status_code == 201, r.get_json()
    return r.json["durchgang"]["id"]


def ausnehmen(c, rid, iid, grund="Platzhalter nicht auffindbar"):
    r = c.post(f"{API}/durchgaenge/{rid}/ausnehmen", json={"item_id": iid, "grund": grund})
    assert r.status_code == 200, r.get_json()


def sets_aufbau(tmp):
    """Eine Gliederung G („OG Setstadt“) mit Fahrzeug › Set A (darin „Tasche“ und das innere Set B), Set C, Lager › Set D
    und Set E (leer); dazu „OG Nachbarort“ (g2). Artikel a1 (A), a2 (Tasche), b1 (B), c1 (C), l1 (Lager), d1 (D), a3 und
    a4 (A; a4 vor dem Durchgang gesperrt – liegt in „Gesperrt“, Heimat bleibt A). Liefert ein SimpleNamespace."""
    app, k = umgebung(tmp)
    adm, w, p = k["adm"], k["wart"], k["pruefer"]
    ids = katalog_grund(adm)
    pruef_formulare(k["katalog"], ids)
    g, sys_g = gliederung(adm, "OG Setstadt")
    g2, _ = gliederung(adm, "OG Nachbarort")
    fz = ordner(w, g, "Fahrzeug", "fahrzeug")
    a = ordner(w, fz, "Rucksack A", "set")
    tasche = ordner(w, a, "Tasche", "sonstiges")
    b = ordner(w, a, "Beutel B", "set")
    c = ordner(w, g, "Kiste C", "set")
    lager = ordner(w, g, "Lager", "standort")
    d = ordner(w, lager, "Kiste D", "set")
    e = ordner(w, g, "Kiste E", "set")
    n = iter(range(1, 100))

    def art(fid):
        return neuer_artikel(w, ids["hms"], fid, serial_no=f"SP-{next(n):03d}")
    t = SimpleNamespace(app=app, k=k, adm=adm, w=w, p=p, ids=ids, g=g, sys_g=sys_g, g2=g2, fz=fz, a=a, tasche=tasche,
                        b=b, c=c, lager=lager, d=d, e=e)
    t.a1, t.a2, t.b1, t.c1, t.l1, t.d1, t.a3, t.a4 = (art(x) for x in (a, tasche, b, c, lager, d, a, a))
    r = p.post(f"{API}/artikel/{t.a4['id']}/sperren", json={"grund": "rueckruf", "text": "Platzhalter"})
    assert r.status_code == 200, r.get_json()
    return t


def sets_abgeschlossen(tmp):
    """sets_aufbau und ein Durchgang über G, regulär abgeschlossen: a1, a2, b1, c1, l1 geprüft, d1 und a4 ausgenommen, a3
    vorher in die andere Gliederung verschoben (nach_verschieben nimmt ihn heraus). t.rid, t.antwort (Antwort des
    Abschlusses)."""
    t = sets_aufbau(tmp)
    rid = durchgang(t.w, t.g)
    for x in (t.a1, t.a2, t.b1, t.c1, t.l1):
        pruefung_festschreiben(t.p, x["id"], rid)
    ausnehmen(t.w, rid, t.d1["id"])
    ausnehmen(t.w, rid, t.a4["id"], "beim Hersteller (Platzhalter)")
    r = t.w.post(f"{API}/artikel/verschieben", json={"ids": [t.a3["id"]], "folder_id": t.g2})
    assert r.status_code == 200, r.get_json()
    d = t.w.get(f"{API}/durchgaenge/{rid}").json["durchgang"]
    assert d["set_ordner"] == {"anzahl": 4, "mit_pruefung": 3}, d["set_ordner"]
    r = t.w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={})
    assert r.status_code == 200, r.get_json()
    t.rid, t.antwort = rid, r.json["durchgang"]
    return t


# --- Datenbank, Uhr, PDF ----------------------------------------------------------------------------------------------

def sql(app, befehl, args=()):
    """Direkt in die Datenbank schreiben (Altfälle, Ablauf) – mit Commit."""
    with app.app_context():
        from app import db
        db.execute(befehl, args)


def zeilen(app, abfrage, args=()):
    with app.app_context():
        from app import db
        return db.query(abfrage, args)


def roh(app):
    """Eine rohe Verbindung zur Datenbank der App mit ihren Pragmas (Fremdschlüssel, rekursive Trigger)."""
    conn = sqlite3.connect(app.config["DB_PATH"])
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA recursive_triggers = ON")
    return conn


def abgewiesen(conn, befehl, args=(), text=None):
    """befehl muss an einem Trigger oder CHECK scheitern (IntegrityError, bei text mit diesem Satz) – rollt zurück und
    liefert die Meldung."""
    try:
        conn.execute(befehl, args)
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        assert text is None or text in str(exc), (befehl, exc)
        return str(exc)
    conn.rollback()
    raise AssertionError(f"nicht abgewiesen: {befehl} {args}")


def gleich_wie_unbekannt(r, unbekannt):
    """Fremdes antwortet wie Unbekanntes: gleicher Status, gleicher Text."""
    assert r.status_code == unbekannt.status_code == 404, (r.status_code, r.get_json(), unbekannt.get_json())
    assert r.get_json() == unbekannt.get_json(), (r.get_json(), unbekannt.get_json())


ZONE = ZoneInfo("Europe/Berlin")


class Uhr(datetime):
    """Ersetzt services.datetime: heute() und jetzt() rechnen dann mit dieser Uhr (Muster aus test_mat_erinnerung, dort
    uhr_um). db.now() (UTC-Zeitstempel der Zeilen) bleibt die echte Uhr – Zeitstempel des Vorjahrs setzt der Aufbau direkt."""
    jetzt = None

    @classmethod
    def now(cls, tz=None):
        return cls.jetzt.astimezone(tz) if tz else cls.jetzt


@contextmanager
def uhr(tag):
    from app.material import services
    alt = services.datetime
    Uhr.jetzt = datetime(tag.year, tag.month, tag.day, 9, 0, tzinfo=ZONE)
    services.datetime = Uhr
    try:
        yield
    finally:
        services.datetime = alt


def pdf_seiten(pfad):
    """Text je Seite – mit pdftotext (poppler-utils), wie im Auftrag; fehlt es, mit pypdf."""
    import shutil
    import subprocess
    if shutil.which("pdftotext"):
        return [subprocess.run(["pdftotext", "-q", "-f", str(i), "-l", str(i), pfad, "-"], capture_output=True,
                               check=True).stdout.decode("utf-8", "replace") for i in range(1, _seitenzahl(pfad) + 1)]
    from pypdf import PdfReader
    return [s.extract_text() or "" for s in PdfReader(pfad).pages]


def _seitenzahl(pfad):
    from pypdf import PdfReader
    return len(PdfReader(pfad).pages)


def _flach(text):
    return " ".join(text.split())


def pdf_text(daten):
    """Der Text eines PDFs (Bytes) mit pypdf, Leerraum zu einem Leerzeichen zusammengefasst."""
    from pypdf import PdfReader
    return _flach(" ".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(daten)).pages))


def pdf_layout_seiten(pfad):
    """Text je Seite in der Anordnung der Seite (pdftotext -layout; fehlt es, pypdf im Layout-Modus): Die Zellen
    einer Tabellenzeile stehen in einer Textzeile, in der Reihenfolge der Spalten. (Bis Dezember 2026 in test_material.)"""
    import shutil
    import subprocess
    if shutil.which("pdftotext"):
        return [subprocess.run(["pdftotext", "-q", "-layout", "-f", str(i), "-l", str(i), pfad, "-"], capture_output=True,
                               check=True).stdout.decode("utf-8", "replace") for i in range(1, _seitenzahl(pfad) + 1)]
    from pypdf import PdfReader
    return [s.extract_text(extraction_mode="layout") or "" for s in PdfReader(pfad).pages]


def befund_zeile(seiten, punkt):
    """Die Textzeile der Befundtabelle, die mit dem Prüfpunkt „punkt“ beginnt (nach der laufenden Nummer)."""
    import re
    muster = re.compile(r"^\s*\d+\s+" + re.escape(punkt) + r"(\s|$)")
    treffer = [z for s in seiten for z in s.splitlines() if muster.search(z)]
    assert len(treffer) == 1, (punkt, treffer)
    return treffer[0]


def punkte_von(pr):
    """Die Prüfpunkte einer Prüfung (JSON) als {Text: Kennung der Befundzeile}. (Bis Dezember 2026 in test_material.)"""
    return {x["text"]: x["id"] for x in pr["punkte"]}


def protokoll_zeile(app, pid=None, rid=None):
    with app.app_context():
        from app import db
        if rid:
            return db.query("SELECT * FROM mat_round WHERE id = ?", (rid,), one=True)
        return db.query("SELECT * FROM mat_inspection WHERE id = ?", (pid,), one=True)


# --- Ältere Datenbank-Stände (Migrationstests) --------------------------------------------------------------------------
# Bis Dezember 2026 in test_material_trennung.py (Freigaben Teil B); viele Migrationstests anderer Dateien importieren
# sie von hier.

def endversion():
    """Die Schemaversion, auf die jeder Start migriert – als Text wie in mat_meta."""
    from app.material import models
    return str(models.SCHEMA_VERSION)


PRUEF_CHECK = re.compile(r"permission\s*<>\s*'pruefen'\s+or\s+valid_until\s+is\s+not\s+null", re.IGNORECASE)


def bis_schritt(version, nachruesten=True):
    """Eine Funktion, die f(*a) aufruft, während die Migration des Moduls nur bis zu dieser Version läuft – so lässt
    sich ein früherer Stand nachstellen (Schritt 8 liest recht_material als Stufe aus Phase 1, nur bis Schritt 10 sie
    umdeutet).

    nachruesten: Seit Schritt 20 schreibt der Dienst zwei Spalten, die ältere Stände nicht haben
    (mat_category.items_have_length, mat_item.length_m) – über die Schnittstelle ließe sich auf einem älteren Stand sonst
    keine Kategorie und kein Artikel mehr anlegen. Deshalb bekommt die Datenbank während des Laufs direkt nach jeder
    Migration nur diese beiden Spalten, wenn sie fehlen (auch wenn f die App selbst baut und gleich benutzt);
    Schemaversion und der CHECK der Prüfpunktarten bleiben auf dem alten Stand, Schritt 20 findet die Spalten vor und
    lässt sie (Spalten nur, wenn sie fehlen). Seit Schritt 21 ebenso dessen Spalten (models.SPALTEN_21: is_set,
    parent_item_id, lock_cause, set_lock_origin, set_pruefen, set_lauf_id) und Tabellen (models.TABELLEN_21, ohne
    Trigger) – die Dienste lesen und schreiben sie (Kritik S26); seit Schritt 22 dessen Spalten (models.SPALTEN_22);
    seit Schritt 23 mat_item_change.group_id (SPALTEN_23 – Schritt 23 baut die Tabelle danach trotzdem um, der CHECK
    kennt die neuen Felder erst dann); seit Schritt 25 die Tabelle der Seriennummern der Bestandteile (models.TABELLEN_25,
    ohne Trigger) und die beiden Spalten an mat_inspection_result (models.SPALTEN_25) – Artikelansicht und Prüfung lesen
    sie; seit Schritt 35 die Spalte mat_product.formular_von (models.SPALTEN_35); seit Schritt 38 die (leeren) Tabellen
    des Formular-Pools (models.FORMULAR_38) – jede Produkt- und Artikelansicht fragt nach Zuweisungen; seit Schritt 39 die
    Spalten untergruppe (models.SPALTEN_39) – die Dienste schreiben sie mit jedem Prüfpunkt und jeder Befundzeile; seit
    Schritt 40 mat_folder.overview_off (models.SPALTEN_40) – jeder neue Ordner und die Übersicht; seit Schritt 41 die
    Wertetabelle der Nutzungsklassen mit Startwerten und die Spalten der Lebensdauer (models.SCHRITT_41_TABELLE,
    NUTZUNGSKLASSEN, SPALTEN_41, ohne Trigger) – jeder Ordner, jeder Artikel und jede Prüfung rechnet damit; das einmalige
    Nachrechnen (lebensdauer.beim_start) wartet bis zu Schritt 41 selbst; seit Schritt 42 die Entwurfsspalten der Prüfung
    (models.SPALTEN_42, ohne Trigger) – jede Prüfung liest sie. nachruesten=False lässt den Stand ganz, wie er war (für Tests, die genau das prüfen); nachruesten="schritt_25" rüstet
    nur Tabelle und Spalten aus Schritt 25 nach (für Tests, die einen älteren Stand ohne die übrigen Nachrüstungen prüfen,
    aber Artikel anlegen)."""
    def lauf(f, *a):
        from app import db
        from app.material import models
        alt = models.SCHEMA_VERSION
        models.SCHEMA_VERSION = version
        # Die Startschritte der Module stehen in db.SCHEMA_MODULE (init_db ruft sie der Reihe nach mit der Verbindung):
        # hinten angehängt, läuft das Nachrüsten nach der Modulmigration jedes Starts in f.
        mit = nachruesten and version < 42
        schritt = schritt_25_nachruesten if nachruesten == "schritt_25" else spalten_20_nachruesten
        if mit:
            from app.material import schema_anmelden
            schema_anmelden()                    # die Schritte des Moduls zuerst – auch vor der ersten App im Prozess
            db.SCHEMA_MODULE.append(schritt)
        try:
            return f(*a)
        finally:
            models.SCHEMA_VERSION = alt
            if mit:
                db.SCHEMA_MODULE.remove(schritt)
    return lauf


def objekte_weg_37():
    """Namen der Objekte, die Schritt 37 entfernt (idx_mat_form_wiki, mat_item_kein_teil*) – für Tests, die Trigger und
    Indizes eines älteren Stands mit dem Endstand vergleichen."""
    from app.material import models
    return {befehl.split()[-1] for befehl in models.OBJEKTE_WEG_37}


def trigger_38():
    """(neu, weg): die Trigger, die Schritt 38 anlegt (Teilbaum der Zuweisungen, Zähler katalog_stand, uid des
    Formulars), und die aus Schritt 35/36, die er entfernt – für Tests, die Trigger eines älteren Stands mit dem Endstand
    vergleichen."""
    from app.material import models
    neu = {models._trigger_name(x) for x in models.TRIGGER_38 + models.STAND_TRIGGER_38} | {"trg_mat_formular_uid"}
    return neu, set(models.TRIGGER_WEG_38)


def trigger_39():
    """Die Trigger, die Schritt 39 anlegt (mat_result_untergruppe) – für Tests, die Trigger eines älteren Stands mit dem
    Endstand vergleichen."""
    from app.material import models
    return {models._trigger_name(x) for x in models.TRIGGER_39}


def trigger_41():
    """Die Trigger, die Schritt 41 anlegt (mat_inspection_nutzung_fest, mat_usage_class_fest, mat_usage_class_bleibt) – für
    Tests, die Trigger eines älteren Stands mit dem Endstand vergleichen."""
    from app.material import models
    return {models._trigger_name(x) for x in models.TRIGGER_41}


def trigger_42():
    """Der Trigger, den Schritt 42 anlegt (mat_inspection_entwurf_fest) – für Tests, die Trigger eines älteren Stands mit
    dem Endstand vergleichen."""
    from app.material import models
    return {models._trigger_name(x) for x in models.TRIGGER_42}


def spalten_vor_37(conn):
    """Die Set-Spalten, die Schritt 37 entfernt, leer wieder anlegen (ohne Commit) – für Tests, die Schritt 26 auf dem
    Endstand noch einmal laufen lassen (er liest sie); models._schritt_37 räumt sie danach wieder ab, wie in der Kette."""
    from app.material import models
    models.spalten_nachruesten(conn, models.SPALTEN_21)
    models.spalten_nachruesten(conn, models.SPALTEN_22)


# Schritt 23: die Kopfspalte der Sammelanträge – die Dienste lesen sie (Artikelansicht) und schreiben sie (Antrag).
SPALTEN_23 = (("mat_item_change", "group_id", "INTEGER REFERENCES mat_item_change(id)"),)


def schritt_25_nachruesten(conn):
    """Nur Tabelle und Spalten aus Schritt 25 (ohne Trigger) – siehe bis_schritt(…, nachruesten="schritt_25")."""
    from app.material import models
    for befehl in models.TABELLEN_25:
        conn.execute(befehl)
    models.spalten_nachruesten(conn, models.SPALTEN_25)
    models.spalten_nachruesten(conn, models.SPALTEN_35)
    formular_pool_nachruesten(conn)
    models.spalten_nachruesten(conn, models.SPALTEN_39)
    models.spalten_nachruesten(conn, models.SPALTEN_40)
    nutzung_41_nachruesten(conn)
    conn.commit()


def spalten_20_nachruesten(conn):
    """Nur die Spalten aus Schritt 20 bis 25 und 35 und die Tabellen aus Schritt 21, 25 und 38 (ohne Trigger) an eine Datenbank
    älteren Stands (siehe bis_schritt) – mit Commit. Schritt 22: is_set und set_teile an mat_product_request (die Meldung
    schreibt sie); Schritt 23: group_id an mat_item_change; Schritt 25: mat_item_component_serial und component_id,
    component_serials an mat_inspection_result."""
    from app.material import models
    version = int((conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone() or [0])[0])
    if version < 20:
        models.spalten_nachruesten(conn, models.SPALTEN_20)
    if version < 21:
        for befehl in models.TABELLEN_21:
            conn.execute(befehl)
        models.spalten_nachruesten(conn, models.SPALTEN_21)
    if version < 22:
        models.spalten_nachruesten(conn, models.SPALTEN_22)
    if version < 23:
        models.spalten_nachruesten(conn, SPALTEN_23)
    if version < 25:
        for befehl in models.TABELLEN_25:
            conn.execute(befehl)
        models.spalten_nachruesten(conn, models.SPALTEN_25)
    if version < 35:
        models.spalten_nachruesten(conn, models.SPALTEN_35)
    if version < 38:
        formular_pool_nachruesten(conn)
    if version < 39:
        models.spalten_nachruesten(conn, models.SPALTEN_39)
    if version < 40:
        models.spalten_nachruesten(conn, models.SPALTEN_40)
    if version < 41:
        nutzung_41_nachruesten(conn)
    if version < 42:
        models.spalten_nachruesten(conn, models.SPALTEN_42)
    conn.commit()


def nutzung_41_nachruesten(conn):
    """Wertetabelle der Nutzungsklassen mit Startwerten und die Spalten aus Schritt 41 (ohne Trigger) – siehe bis_schritt.
    Schritt 41 findet sie später vor (INSERT OR IGNORE, Spalten nur, wenn sie fehlen) und legt nur die Trigger an."""
    from app.material import models
    for befehl in models.SCHRITT_41_TABELLE:
        conn.execute(befehl)
    for code, label, jahre, position in models.NUTZUNGSKLASSEN:
        conn.execute("INSERT OR IGNORE INTO mat_usage_class (code, label, lifetime_years, position, active, updated_at) "
                     "VALUES (?,?,?,?,1,'2026-11-30T00:00:00+00:00')", (code, label, jahre, position))
    models.spalten_nachruesten(conn, models.SPALTEN_41)


_FORM_38_SPALTEN = ("id", "formular_id", "version", "title", "valid_from", "active", "demo", "created_by", "created_at",
                    "updated_at")


def formular_pool_nachruesten(conn):
    """Die Tabellen des Formular-Pools (Schritt 38, models.FORMULAR_38) und – solange sie leer ist – mat_form in seiner
    Form (Version eines Formulars, ohne Ziel): Die Dienste schreiben seit Schritt 38 nur noch so, und ein Test auf einem
    älteren Stand legt seine Formulare über sie an. Der spätere Schritt 38 findet dann nichts zu übertragen (mat_form hat
    kein category_id mehr) und legt nur Trigger und Indizes an. Die Trigger aus Schritt 35/36 (TRIGGER_WEG_38) gehen
    dabei weg – sie nennen das Ziel an mat_form, und Schritt 38 entfernt sie ohnehin. Ohne Commit."""
    from app.material import models
    for befehl in models.FORMULAR_38:
        conn.execute(befehl)
    # Immer (auch wenn ein späterer Lauf von Schritt 35/36 sie wieder angelegt hat): Ihre Fassung nennt das Ziel an mat_form.
    for name in models.TRIGGER_WEG_38:
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    if "category_id" in models._spalten(conn, "mat_form") and not conn.execute("SELECT 1 FROM mat_form").fetchone():
        # Spalten und Indizes späterer Schritte bleiben (mat_form.wiki_page_id aus Schritt 12 bis Schritt 37).
        weitere = [(r[1], r[2]) for r in conn.execute("PRAGMA table_info(mat_form)")
                   if r[1] not in _FORM_38_SPALTEN and r[1] not in ("category_id", "product_id")]
        indizes = [r[0] for r in conn.execute("SELECT sql FROM sqlite_master WHERE type = 'index' AND tbl_name = "
                                              "'mat_form' AND sql IS NOT NULL")
                   if "category_id" not in r[0] and "product_id" not in r[0]]
        # Wie in Schritt 38 über mat_form_neu und Umbenennen – so steht dieselbe Fassung im Schema wie nach dem Schritt.
        conn.execute(models.FORM_38.format(name="mat_form_neu"))
        conn.execute("DROP TABLE mat_form")
        conn.execute("ALTER TABLE mat_form_neu RENAME TO mat_form")
        for spalte, art in weitere:
            conn.execute(f"ALTER TABLE mat_form ADD COLUMN {spalte} {art}")
        for befehl in models.FORM_INDIZES_38 + indizes:
            conn.execute(befehl)


def grant_tabelle_wie_schritt_8(pfad):
    """mat_folder_grant so, wie sie eine Datenbank bis Schritt 8 hat: das CREATE TABLE aus Schritt 1 (mit dem CHECK
    „Prüfrechte nur befristet“), note und updated_at per ALTER TABLE wie Schritt 8, dazu die Indizes und Trigger aus
    Schritt 1 und 8. Die Zeilen bleiben (eine dauerhafte Prüffreigabe darf es dafür nicht geben)."""
    from app.material import models
    conn = sqlite3.connect(pfad)
    conn.execute("PRAGMA foreign_keys = OFF")
    with conn:
        conn.execute("CREATE TABLE grant_rette AS SELECT * FROM mat_folder_grant")
        conn.execute("DROP TABLE mat_folder_grant")
        for befehl in models.SCHRITT_1:
            if "mat_folder_grant" in befehl:
                conn.execute(befehl)
        conn.execute("ALTER TABLE mat_folder_grant ADD COLUMN note TEXT NOT NULL DEFAULT ''")
        conn.execute("ALTER TABLE mat_folder_grant ADD COLUMN updated_at TEXT")
        for befehl in models.GRANT_8:
            conn.execute(befehl)
        conn.execute("INSERT INTO mat_folder_grant SELECT * FROM grant_rette")
        conn.execute("DROP TABLE grant_rette")
    assert PRUEF_CHECK.search(conn.execute("SELECT sql FROM sqlite_master WHERE name = 'mat_folder_grant'").fetchone()[0])
    conn.close()


def erinnerungslog_wie_schritt_1(pfad, ohne_schalter=True):
    """mat_reminder_log so, wie Schritt 1 sie anlegt (Adresse sent_to, due_on nullbar, vier Stufen, kein UNIQUE) – wie in
    jeder Datenbank vor Schritt 11; ohne_schalter: dazu mat_folder.reminders_off wieder weg."""
    from app.material import models
    conn = sqlite3.connect(pfad)
    with conn:
        conn.execute("DROP TABLE mat_reminder_log")
        for befehl in models.SCHRITT_1:
            if "mat_reminder_log" in befehl:
                conn.execute(befehl)
        if ohne_schalter:
            conn.execute("ALTER TABLE mat_folder DROP COLUMN reminders_off")
    conn.close()


def erinnerungslog_wie_schritt_11(app):
    """Hat das Log die Form aus Schritt 11 (Kontoverweis, Artikel oder Freigabe, UNIQUE) und mat_folder den Schalter?"""
    spalten = [r["name"] for r in zeilen(app, "SELECT name FROM pragma_table_info('mat_reminder_log')")]
    indizes = {r["name"] for r in zeilen(app, "SELECT name FROM sqlite_master WHERE type = 'index' "
                                              "AND tbl_name = 'mat_reminder_log'")}
    ordner = [r["name"] for r in zeilen(app, "SELECT name FROM pragma_table_info('mat_folder')")]
    return (spalten == ["id", "item_id", "grant_id", "kind", "due_on", "konto_ref", "sent_at"]
            and {"ux_mat_reminder_artikel", "ux_mat_reminder_freigabe"} <= indizes and "reminders_off" in ordner)


def ohne_check_noch_da(app):
    """Steht das CHECK „Prüfrechte nur befristet“ noch an mat_folder_grant? (Name: „ohne“ ist das Ziel.)"""
    return bool(PRUEF_CHECK.search(zeilen(app, "SELECT sql FROM sqlite_master WHERE name = 'mat_folder_grant'")[0]["sql"]))


# --- Gliederungstrennung: B mit allem, was durchsickern könnte ----------------------------------------------------------
# Bis Dezember 2026 in test_material_trennung.py; test_mat_trennung.py und test_mat_freigaben.py (test_ohne_stufe_rundum)
# bauen damit auf.

def foto_hochladen(c, url, name="test.jpg"):
    """Ein Foto (JPEG) per Formular an url hochladen (Ordner-, Befund-, Produktfoto) – liefert die Antwort als JSON."""
    r = c.post(url, data={"file": (jpeg(), name)}, headers=H, content_type="multipart/form-data")
    assert r.status_code in (200, 201), (url, r.get_json())
    return r.json


def trennung_aufbau(tmp):
    """zwei_gliederungen und dazu in B: ein Ordnerfoto, die Prüfung der Prüferin im Durchgang – mit Befundfoto und
    Anhang festgeschrieben –, der abgeschlossene Durchgang mit Sammelprotokoll, ein gesperrter und ein ausgesonderter
    Artikel, eine Meldung mit Foto und eine Zuordnung an eine Person aus B (direkt in der Tabelle – die Route baut Paket
    D). In A ein abgeschlossener Durchgang mit festgeschriebener Prüfung (CSV und ZIP von A haben Inhalt), im Katalog
    ein Produktbild. Mails der Meldung verwirft der Aufrufer (ohne_post).

    Liefert (t, b): t aus zwei_gliederungen, b mit den Kennungen und Adressen aus B und b.merkmale – Zeichenketten, die in
    keiner Antwort an wart_a stehen dürfen (Inventar- und Seriennummern, Ordner- und Kontonamen, Protokoll-IDs,
    Dateinamen, Urkundennummer, Meldungstext)."""
    t = zwei_gliederungen(tmp)
    app, ids = t.app, t.ids
    b = SimpleNamespace()
    o = foto_hochladen(t.wart_b, f"/api/material/ordner/{t.lager_b}/foto", "lager.jpg")["ordner"]
    b.ordnerfoto = [o["foto"], o["vorschau"], o["original"]]
    pr = t.pruefer_b.get(f"/api/material/pruefungen/{t.entwurf_b}").json["pruefung"]
    b.punkt = pr["punkte"][0]["id"]
    f = foto_hochladen(t.pruefer_b, f"/api/material/pruefungen/{t.entwurf_b}/punkte/{b.punkt}/foto",
                       "befund.jpg")["punkt"]["foto"]
    b.befundfoto = [f["web"], f["vorschau"], f["original"]]
    r = t.pruefer_b.post(f"/api/material/pruefungen/{t.entwurf_b}/anhaenge", headers=H, content_type="multipart/form-data",
                         data={"file": [(jpeg(), "scan.jpg")], "art": "foto", "titel": "Testscan", "im_protokoll": "nein"})
    assert r.status_code == 201, r.get_json()
    b.anhang_id, b.anhang = r.json["anhang"]["id"], r.json["anhang"]["datei"]
    unterschreiben(t.pruefer_b)
    r = festschreiben(t.pruefer_b, t.entwurf_b, ergebnis="einsatzbereit")
    assert r.status_code == 200, r.get_json()
    r = t.wart_b.post(f"/api/material/durchgaenge/{t.durchgang_b}/abschliessen", json={})
    assert r.status_code == 200, r.get_json()
    b.gesperrt = neuer_artikel(t.wart_b, ids["hms"], t.lager_b, serial_no="TEST-B-0002")
    sperren(t.pruefer_b, b.gesperrt["id"])
    b.weg = neuer_artikel(t.wart_b, ids["hms"], t.lager_b, serial_no="TEST-B-0003")
    sperren(t.pruefer_b, b.weg["id"], "verlust")  # seit Schritt 28: ohne Prüfung nur nach Verlust aussondern
    unterschrift_hinterlegen(app, t.wart_b_id)
    r = t.wart_b.post(f"/api/material/artikel/{b.weg['id']}/aussondern", json={"grund": "irreparabel"})
    assert r.status_code == 200, r.get_json()
    b.aussonderung = r.json["aussonderung"]
    r = t.wart_b.post("/api/material/meldungen", headers=H, content_type="multipart/form-data",
                      data={"manufacturer": "Meldewerk", "model": "Meldemodell Nachbarstadt", "note": "Notiz Nachbarstadt",
                            "folder_id": str(t.lager_b), "fotos": (jpeg(), "etikett.jpg")})
    assert r.status_code == 201, r.get_json()
    b.meldung = r.json["meldung"]["id"]
    m = r.json["meldung"]["fotos"][0]
    b.meldungsfoto = [m["web"], m["vorschau"], m["original"]]
    _, b.person_id = neues_konto(app, "person_b@example.org", name="Person Nachbarstadt")
    sql(app, "UPDATE mat_item SET assigned_user_id = ? WHERE id = ?", (b.person_id, t.art_b["id"]))
    r = t.wart_a.post("/api/material/durchgaenge", json={"folder_id": t.lager_a, "titel": "Testdurchgang Musterstadt"})
    assert r.status_code == 201, r.get_json()
    b.durchgang_a = r.json["durchgang"]["id"]
    pid = starten(t.k["pruefer"], t.art_a["id"], durchgang_id=b.durchgang_a).json["pruefung"]["id"]
    assert festschreiben(t.k["pruefer"], pid, ergebnis="einsatzbereit").status_code == 200
    assert t.wart_a.post(f"/api/material/durchgaenge/{b.durchgang_a}/abschliessen", json={}).status_code == 200
    b.produktbild = foto_hochladen(t.k["katalog"], f"/api/material/produkte/{ids['hms']}/bild", "hms.jpg")["produkt"]["bild"]
    b.freigabe = zeilen(app, "SELECT id FROM mat_folder_grant WHERE user_id = ? AND folder_id = ?",
                        (t.wart_b_id, t.b))[0]["id"]
    # Phase 4 · L1: eine Mailfehler-Zeile der Gliederung B (an wart_b) – wart_a darf sie nicht abhaken (404).
    with app.app_context():
        from app.material.services import journal
        from app import db
        b.mailfehler = db.execute(
            "INSERT INTO mat_mail_fehler (art, klasse, bezug_art, bezug_id, folder_id, konto_ref, rolle, betreff, meldung, "
            "created_at) VALUES ('mangel', 'verbindung', 'report', 1, ?, ?, 'verwalter', 'Testbetreff Nachbarstadt', "
            "'[Mailserver] nicht erreichbar', ?)", (t.b, journal.konto_ref(t.wart_b_id)["ref"], db.now()))
    b.artikel = [t.art_b["id"], b.gesperrt["id"], b.weg["id"]]
    artikel = {r["id"]: r for r in zeilen(app, "SELECT id, inventory_no, qr_token FROM mat_item")}
    b.token = artikel[t.art_b["id"]]["qr_token"]
    protokolle = [r["protocol_id"] for r in zeilen(
        app, "SELECT protocol_id FROM mat_inspection WHERE protocol_id IS NOT NULL AND item_id IN (?, ?, ?)", b.artikel)]
    protokolle.append(zeilen(app, "SELECT protocol_id FROM mat_round WHERE id = ?", (t.durchgang_b,))[0]["protocol_id"])
    assert len(protokolle) == 3 and all(protokolle), protokolle
    dateien = [os.path.splitext(u.rsplit("/", 1)[1])[0] for u in b.ordnerfoto + b.befundfoto + b.meldungsfoto + [b.anhang]]
    b.merkmale = {"Nachbarstadt", "TEST-B-", "1012-9001", "wart_b@", "pruefer_b@", "person_b@", *protokolle, *dateien,
                  *(artikel[i]["inventory_no"] for i in b.artikel)}
    b.ordner = {r["id"] for r in zeilen(app, "WITH RECURSIVE z(id) AS (SELECT ? UNION SELECT f.id FROM mat_folder f "
                                             "JOIN z ON f.parent_id = z.id) SELECT id FROM z", (t.b,))}
    return t, b


def _text(daten):
    return daten if isinstance(daten, str) else daten.decode("utf-8", "replace")


def ohne_merkmale(b, wo, daten):
    """Kein Merkmal aus B in dieser Antwort (Text, JSON, CSV)."""
    text = _text(daten)
    for m in b.merkmale:
        assert m not in text, (wo, m, text[max(0, text.find(m) - 200):text.find(m) + 200])


# --- Rundumtests über alle Routen des Moduls (app.url_map) ---------------------------------------------------------------
# Bis Dezember 2026 in test_material_ueberblick.py (jetzt test_mat_export_bericht.py); test_mat_trennung.test_nichts_aus_b und
# test_mat_freigaben.test_ohne_stufe_rundum rufen damit jede Route mit fremden Kennungen auf.

SCHREIBEN = {"POST", "PUT", "PATCH", "DELETE"}
# Routen, die Dateien als Formular annehmen – sie bekommen eine Multipart-Anfrage wie aus dem Browser.
MULTIPART = {"material_api.produkt_bild", "material_api.ordner_foto", "material_api.dokument_neu",
             "material_api.dokument_version", "material_api.kategorie_dokument_neu", "material_api.punkt_foto",
             "material_api.anhang_neu", "material_api.meldung_anlegen", "material_api.pruefen",
             # Phase 2 · L3: Bestandsimport (Datei) und „Produkt melden“ aus der Nacharbeit (Fotos)
             "material_api.import_probelauf", "material_api.import_uebernehmen", "material_api.nacharbeit_melden",
             # Phase 3 · L1: Mangelmeldung mit Fotos
             "material_api.artikel_mangel"}
# pid, fid und rid heißen in verschiedenen Routen verschiedene Dinge (Produkt/Prüfung, Ordner/Formular,
# Durchgang/Prüfpunkt) – für sie entscheidet der Pfadabschnitt davor.
MEHRDEUTIG = {"pid", "fid", "rid"}
_PARAM = re.compile(r"<(?:[^<>:]+:)?(\w+)>")


def _url(regel, kennungen):
    """Pfad der Regel mit Kennungen aus der vorher aufgebauten Umgebung. Fehlt eine, scheitert der Test laut –
    eine neue Route braucht hier ihre Kennung."""
    teile = regel.rule.split("/")
    for n, teil in enumerate(teile):
        def ersetzen(m, davor=teile[n - 1]):
            name = m.group(1)
            if (davor, name) in kennungen:
                return str(kennungen[(davor, name)])
            if name in kennungen and name not in MEHRDEUTIG:
                return str(kennungen[name])
            raise AssertionError(f"Keine Kennung für <{name}> nach „{davor}“ in {regel.rule} ({regel.endpoint}) – "
                                 "bitte im aufrufenden Test ergänzen.")
        teile[n] = _PARAM.sub(ersetzen, teil)
    return "/".join(teile)


def _stand(app):
    """Alle Zeilen der Modultabellen und die Unterschrift der Führungskraft – vorher und nachher gleich. Ausgenommen das
    Verzeichnis ausgegebener Lebensläufe samt Zähler (Schritt 31): Jeder Abruf – auch ein lesender – verzeichnet Kennung,
    Inventarnummer, Stand und Prüfsummen, ohne Konto (test_material_lebenslauf_summe). Ebenso die Merker der Startseite
    in mat_meta („start:…“, app/start.py): Das Öffnen einer Artikelseite merkt sie für „Zuletzt besucht“ des Kontos –
    das ist kein Eingriff in die Materialablage."""
    with app.app_context():
        from app import db
        tabellen = [r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'mat\\_%' "
                                                 "ESCAPE '\\' AND name NOT LIKE '%fts%' AND name <> 'mat_lebenslauf' "
                                                 "ORDER BY name")]
        out = {t: db.query(f"SELECT * FROM {t} ORDER BY rowid") for t in tabellen}
        out["mat_meta"] = [z for z in out["mat_meta"] if not z["schluessel"].startswith(("lebenslauf_zaehler_", "start:"))]
        out["users"] = db.query("SELECT id, recht_material, mat_pruefer, urkundennummer, signature_png "
                                "FROM users ORDER BY id")
        return out




# --- Änderungsanträge -----------------------------------------------------------------------------------------------------
# Bis Dezember 2026 in test_material_antrag.py (Funktion „antrag“); test_mat_antrag.py baut damit auf, dazu einige ältere
# Dateien (Bestandteile, Systemnummer, Aussondern, Set-Protokolle, Mailprotokoll).

def zeilen_dict(app, abfrage, args=()):
    """Wie zeilen, aber jede Zeile als dict – zum Vergleich mit dict-Listen und zum Durchgehen der Spaltennamen."""
    return [dict(r) for r in zeilen(app, abfrage, args)]


def pdf_rohtext(daten):
    """Der Text eines PDFs (Bytes) mit pypdf, Seiten mit Zeilenumbruch verbunden – ohne den Leerraum zusammenzufassen
    (pdf_text fasst ihn zusammen). (Bis Dezember 2026 test_material_antrag._pdf_text.)"""
    from pypdf import PdfReader
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(daten)).pages)


@contextmanager
def logzeilen(app):
    """Die Warnungen des App-Loggers im Block als Liste von Sätzen (etwa „Mail nicht verschickt (…)“)."""
    import logging
    liste = []

    class Sammler(logging.Handler):
        def emit(self, rec):
            liste.append(rec.getMessage())
    h = Sammler(level=logging.WARNING)
    app.logger.addHandler(h)
    try:
        yield liste
    finally:
        app.logger.removeHandler(h)


@contextmanager
def antrag_post():
    """Mails der Änderungsanträge direkt statt im Hintergrund und nur in eine Liste [(an, betreff, text), …]; ein
    Mailserver gilt als eingerichtet. (Bis Dezember 2026 test_material_antrag.post.)"""
    from app.material.services import antrag
    with mails(antrag) as liste:
        yield liste


def antrag_pruefen(c, iid, gurt=False):
    """Eine Prüfung „einsatzbereit“ – beim Gurt mit dem Messwert, den das spezifische Formular verlangt."""
    r = starten(c, iid)
    assert r.status_code in (200, 201), r.get_json()
    pr = r.json["pruefung"]
    if gurt:
        url = f"{API}/pruefungen/{pr['id']}/punkte/{punkte_von(pr)['Testpunkt Messwert']}"
        assert c.put(url, json={"wert": "1"}).status_code == 200
    r = abschluss(c, pr["id"], ergebnis="einsatzbereit")
    assert r.status_code == 200, r.get_json()


def antraege(app, iid):
    """Die Zeilen der Änderungsanträge des Artikels (mat_item_change, als dicts), älteste zuerst."""
    return zeilen_dict(app, "SELECT * FROM mat_item_change WHERE item_id = ? ORDER BY id", (iid,))


def ablehnen(c, aid, **d):
    return c.post(f"{API}/antraege/{aid}/ablehnen", headers=H, json=d)


def zurueckziehen(c, aid):
    return c.post(f"{API}/antraege/{aid}/zurueckziehen", headers=H, json={})


def ohne_trigger(app, befehl, args):
    """Einen Wert an Dienst und Trigger vorbei ändern (nur für Tests): Trigger weg, ändern, Trigger wieder an."""
    from app.material import models
    conn = sqlite3.connect(os.path.join(app.config["DATA_DIR"], "stroemis.db"))
    try:
        conn.execute("DROP TRIGGER mat_item_stammdaten_fest")
        conn.execute(befehl, args)
        conn.execute(models.TRIGGER_23_ARTIKEL[0])
        conn.commit()
    finally:
        conn.close()


def antrag_aufbau(tmp):
    """Gliederung A („OG Musterstadt“) mit Lager: Karabiner k1 (SN AN-100, 03/2024, Kauf 05/2024), Karabiner k2
    (STR-Nummer, ohne Herstelldatum), Gurt g1 (textil, 01/2024), Sonderteil s1 („sonstiges“, ohne Herstelldatum) – alle
    geprüft –, Karabiner neu1 (SN AN-NEU, ungeprüft). Dazu eine fremde Gliederung B („OG Nachbarort“) mit Karabiner fb
    (SN AN-B1, ungeprüft). Konten aus umgebung: w (Materialwart), p (Prüfer), f (Führungskraft), mv (Material-Verwaltung),
    adm (Plattform-Verwaltung), k["nutzer"] (ohne Stufe). Liefert ein SimpleNamespace (app, k, ids, sonst, gid, system,
    lager, k1, k2, g1, s1, neu1, str_nr, gid_b, fb und die Clients). (Bis Dezember 2026 test_material_antrag.aufbau.)"""
    t = SimpleNamespace()
    t.app, t.k = umgebung(tmp)
    t.ids = katalog_grund(t.k["adm"])
    pruef_formulare(t.k["katalog"], t.ids)
    r = t.k["katalog"].post(f"{API}/produkte", json={
        "category_id": t.ids["karabiner"], "manufacturer": "Testwerk", "model": "Sonderteil Gamma", "article_no": "SG-1",
        "material_kind": "sonstiges", "interval_months": 12})
    assert r.status_code == 201, r.get_json()
    t.sonst = r.json["produkt"]["id"]
    t.w, t.p, t.f, t.mv, t.adm = t.k["wart"], t.k["pruefer"], t.k["fuehrung"], t.k["katalog"], t.k["adm"]
    t.gid, t.system = gliederung(t.w)
    t.lager = t.w.post(f"{API}/ordner", json={"name": "Lager", "kind": "standort", "parent_id": t.gid}).json["ordner"]["id"]
    t.k1 = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="AN-100", manufactured_on="2024-03", purchased_on="2024-05")["id"]
    t.k2 = neuer_artikel(t.w, t.ids["hms"], t.lager)["id"]
    t.g1 = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="AN-G1", manufactured_on="2024-01")["id"]
    t.s1 = neuer_artikel(t.w, t.sonst, t.lager, serial_no="AN-S1")["id"]
    t.neu1 = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="AN-NEU")["id"]
    for iid in (t.k1, t.k2, t.s1):
        antrag_pruefen(t.p, iid)
    antrag_pruefen(t.p, t.g1, gurt=True)
    t.str_nr = item(t.app, t.k2)["serial_no"]
    assert t.str_nr.startswith("STR-")
    t.gid_b, _ = gliederung(t.adm, "OG Nachbarort", standard=False)
    lager_b = t.adm.post(f"{API}/ordner", json={"name": "Lager B", "kind": "standort",
                                                "parent_id": t.gid_b}).json["ordner"]["id"]
    t.fb = neuer_artikel(t.adm, t.ids["hms"], lager_b, serial_no="AN-B1", manufactured_on="2024-01")["id"]
    return t


def schema_objekte(pfad):
    """{(Art, Name): SQL ohne überzähligen Leerraum} aller Objekte der Datenbank (ohne sqlite_* und Volltext) – zum
    Vergleich eines migrierten Stands mit einem frischen. (Wie test_material_set_rueckbau._schema.)"""
    conn = sqlite3.connect(pfad)
    try:
        return {(r[0], r[1]): " ".join((r[2] or "").split()) for r in conn.execute(
            "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' AND name NOT LIKE '%_fts%'")}
    finally:
        conn.close()


def schema_unterschied(a, b):
    return {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}


@contextmanager
def umwelt(**werte):
    """Umgebungsvariablen für die Dauer des Blocks (None entfernt sie). (Bis Dezember 2026 auch als test_material_erinnerung.umwelt.)"""
    alt = {k: os.environ.get(k) for k in werte}
    for k, v in werte.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    try:
        yield
    finally:
        for k, v in alt.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


_ANTRAG_VORLAGE = {}


def antrag_welt(tmp):
    """Dieselbe Welt wie antrag_aufbau(tmp), aber schnell: Der Aufbau läuft je Prozess einmal in einen eigenen Ordner;
    jeder Aufruf kopiert dessen Datenordner nach tmp (die Datenbank per SQLite-Backup), startet darauf eine App und meldet
    die Konten neu an – die Kennungen sind dieselben. Nur für Tests auf dem neuesten Stand, nicht unter bis_schritt
    (dort antrag_aufbau)."""
    import atexit
    import shutil
    import tempfile
    if "t" not in _ANTRAG_VORLAGE:
        ordner = tempfile.mkdtemp(prefix="antrag-welt-")
        atexit.register(shutil.rmtree, ordner, True)
        _ANTRAG_VORLAGE["t"] = antrag_aufbau(ordner)
        _ANTRAG_VORLAGE["konten"] = {k: dict(v) for k, v in _konten(_ANTRAG_VORLAGE["t"].app).items() if k != "adm"}
    v = _ANTRAG_VORLAGE["t"]
    shutil.copytree(v.app.config["DATA_DIR"], tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns("stroemis.db*"))
    quelle, ziel = sqlite3.connect(v.app.config["DB_PATH"]), sqlite3.connect(os.path.join(tmp, "stroemis.db"))
    try:
        quelle.backup(ziel)
    finally:
        ziel.close()
        quelle.close()
    app = make_app(tmp)
    adm = anmelden(app, "admin@example.org", "geheim123")
    _KONTEN.pop(app, None)
    _konten(app).update(adm=adm, **{k: dict(w) for k, w in _ANTRAG_VORLAGE["konten"].items()})
    k = {"adm": adm}
    for rolle in ("katalog", "wart", "fuehrung", "pruefer", "nutzer"):
        k[rolle], k[f"{rolle}_id"] = anmelden(app, f"{rolle}@example.org", "passwort1"), v.k[f"{rolle}_id"]
    t = SimpleNamespace(**{n: w for n, w in vars(v).items() if n not in ("app", "k", "w", "p", "f", "mv", "adm")})
    t.app, t.k = app, k
    t.w, t.p, t.f, t.mv, t.adm = k["wart"], k["pruefer"], k["fuehrung"], k["katalog"], adm
    return t


# --- Mängel, Meine PSA, Produktmeldungen ----------------------------------------------------------------------------------
# Bis Dezember 2026 in test_material_meine_psa.py und test_material_mangel.py (Funktion „mangel_psa“); test_mat_mangel_psa.py
# baut damit auf, dazu einige ältere Dateien (Einführung, Startseite, Aussondern, Vor dem Merge 3).

PSA_LISTE = f"{API}/meine-psa"
ZUORDNUNG = API + "/artikel/{}/zuordnung"


def zustand(app, iid, **felder):
    """Spalten des Artikels direkt setzen (letzte Prüfung, Fälligkeit …) – so entstehen Zustände ohne eine Prüfung je
    Artikel. (Wie test_material_ueberblick.zustand.)"""
    with app.app_context():
        from app import db
        db.execute(f"UPDATE mat_item SET {', '.join(f'{k} = ?' for k in felder)} WHERE id = ?", (*felder.values(), iid))


def psa_aufbau(tmp):
    """Umgebung mit Katalog, Formularen und der Gliederung „OG Musterstadt“ (Standardfreigaben: wart verwaltet,
    fuehrung und katalog lesen, pruefer liest und prüft) samt „Lager Platzhalter“ mit drei Karabinern (PSA-1 … PSA-3).
    Dazu person (aktiv, mit Namen „Person Platzhalter“, ohne Modulstufe), person2 („Person Zwei“, ebenso) und mitglied
    (Stufe Mitglied, keine Freigabe). Liefert ein SimpleNamespace (app, k, adm, ids, gid, system, lager, art, w, person,
    person_id, person2, person2_id, mitglied, mitglied_id). (Bis Dezember 2026 test_material_meine_psa.aufbau.)"""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], ids)
    gid, system = gliederung(k["adm"])
    lager = ordner(k["wart"], gid, "Lager Platzhalter")
    art = [neuer_artikel(k["wart"], ids["hms"], lager, serial_no=f"PSA-{n}")["id"] for n in (1, 2, 3)]
    person, person_id = neues_konto(app, "person@example.org", name="Person Platzhalter", stufe=0)
    person2, person2_id = neues_konto(app, "person2@example.org", name="Person Zwei", stufe=0)
    mitglied, mitglied_id = neues_konto(app, "mitglied@example.org", name="Mitglied Platzhalter", stufe=1)
    return SimpleNamespace(app=app, k=k, adm=k["adm"], ids=ids, gid=gid, system=system, lager=lager, art=art,
                           w=k["wart"], person=person, person_id=person_id, person2=person2, person2_id=person2_id,
                           mitglied=mitglied, mitglied_id=mitglied_id)


_PSA_VORLAGE = {}
_PSA_KONTEN = {"person": "person@example.org", "person2": "person2@example.org", "mitglied": "mitglied@example.org"}


def psa_welt(tmp):
    """Dieselbe Welt wie psa_aufbau(tmp), aber schnell (wie antrag_welt): Der Aufbau läuft je Prozess einmal in einen
    eigenen Ordner; jeder Aufruf kopiert dessen Datenordner nach tmp (die Datenbank per SQLite-Backup), startet darauf eine
    App und meldet die Konten neu an – die Kennungen sind dieselben. Nur für Tests auf dem neuesten Stand."""
    import atexit
    import shutil
    import tempfile
    if "t" not in _PSA_VORLAGE:
        vorlage = tempfile.mkdtemp(prefix="psa-welt-")
        atexit.register(shutil.rmtree, vorlage, True)
        _PSA_VORLAGE["t"] = psa_aufbau(vorlage)
        _PSA_VORLAGE["konten"] = {k: dict(v) for k, v in _konten(_PSA_VORLAGE["t"].app).items() if k != "adm"}
    v = _PSA_VORLAGE["t"]
    shutil.copytree(v.app.config["DATA_DIR"], tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns("stroemis.db*"))
    quelle, ziel = sqlite3.connect(v.app.config["DB_PATH"]), sqlite3.connect(os.path.join(tmp, "stroemis.db"))
    try:
        quelle.backup(ziel)
    finally:
        ziel.close()
        quelle.close()
    app = make_app(tmp)
    adm = anmelden(app, "admin@example.org", "geheim123")
    _KONTEN.pop(app, None)
    _konten(app).update(adm=adm, **{k: dict(w) for k, w in _PSA_VORLAGE["konten"].items()})
    k = {"adm": adm}
    for rolle in ("katalog", "wart", "fuehrung", "pruefer", "nutzer"):
        k[rolle], k[f"{rolle}_id"] = anmelden(app, f"{rolle}@example.org", "passwort1"), v.k[f"{rolle}_id"]
    t = SimpleNamespace(**{n: w for n, w in vars(v).items() if n not in ("app", "k", "adm", "w", *_PSA_KONTEN)})
    t.app, t.k, t.adm, t.w = app, k, adm, k["wart"]
    for name, adresse in _PSA_KONTEN.items():
        setattr(t, name, anmelden(app, adresse, "passwort1"))
    return t


def psa_zuordnen(t, iid, uid):
    """Den Artikel einer Person zuordnen (als Materialwart t.w)."""
    r = t.w.put(ZUORDNUNG.format(iid), json={"user_id": uid})
    assert r.status_code == 200, r.get_json()


@contextmanager
def post_mangel():
    """Mangel-Mails direkt statt im Hintergrund und nur in eine Liste [(an, betreff, text), …] – nie hinaus. Die Liste
    spielt den Mailserver (ohne ihn gingen die Mails nur ins Log, mailprotokoll.MAILSERVER). (Bis Dezember 2026
    test_material_meine_psa.post_mangel.)"""
    from app.material.services import mangel
    with mails(mangel) as liste:
        yield liste


def mangel_melden(c, iid, text="Platzhalter: Mangel am Testartikel", fotos=0, namen=None):
    """POST …/mangel – mit Fotos als Formular (jpeg), sonst als JSON. (Bis Dezember 2026 test_material_meine_psa.melden.)"""
    url = f"{API}/artikel/{iid}/mangel"
    if fotos or namen:
        dateien = [(jpeg(), n) for n in (namen or [f"foto{i}.jpg" for i in range(fotos)])]
        return c.post(url, headers=H, content_type="multipart/form-data", data={"beschreibung": text, "fotos": dateien})
    return c.post(url, headers=H, json={"beschreibung": text})


def geprueft(app, iid):
    """Als „einsatzbereit, zuletzt geprüft“ setzen – ohne Prüfung (dann ist die Eingangsprüfung vorbei)."""
    zustand(app, iid, last_inspected_on="2025-01-15", next_due_on="2099-01-01")


def pruefung_offen(c, iid, **d):
    """Eine Prüfung starten (201, oder 200 für den schon offenen Entwurf) – liefert den Entwurf.
    (Bis Dezember 2026 test_material_mangel.pruefung.)"""
    r = starten(c, iid, **d)
    assert r.status_code in (200, 201), r.get_json()
    return r.json["pruefung"]


def neue_sekunde():
    """Zeitstempel haben ganze Sekunden; „seit der Meldung geprüft“ verlangt einen späteren (gleiche Sekunde zählt als
    vorher)."""
    import time
    time.sleep(1.05)


PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"      # ein kleinstes PDF (wie test_material.PDF)
ST_VERA = "/home/harness/devtools/bin/st-vera"


def pdfa_pruefer():
    """Der Aufruf, mit dem die Tests ein PDF als PDF/A prüfen (Datei als letztes Argument; bestanden: Rückgabewert 0 und
    „PASS“ in der Ausgabe) – st-vera auf dem Entwicklungsrechner, sonst veraPDF selbst, wenn VERAPDF den Aufruf nennt;
    sonst None. (Wie test_material.pdfa_pruefer.)"""
    import shlex
    if os.path.exists(ST_VERA):
        return [ST_VERA]
    if os.environ.get("VERAPDF"):
        return shlex.split(os.environ["VERAPDF"]) + ["--format", "text"]
    return None


def jahresbericht(c, fid, **args):
    """GET …/ordner/<fid>/bericht (200, nicht zwischengespeichert) – liefert den Bericht. (Wie test_material_bericht.bericht.)"""
    r = c.get(f"{API}/ordner/{fid}/bericht", query_string=args)
    assert r.status_code == 200, (r.status_code, r.get_json())
    assert "no-store" in r.headers["Cache-Control"], r.headers["Cache-Control"]
    return r.json["bericht"]


# --- Nachweise: Protokolle, Lebenslauf, Echtheit prüfen ----------------------------------------------------------------
# Bis Dezember 2026 in test_material_export.py (aufbau), test_material_vor_merge.py (_versuch, _zeilen_je_tabelle) und
# test_material_mailprotokoll.py (einfuegen); test_mat_nachweis.py baut damit auf.

def export_aufbau(tmp):
    """Eine Gliederung mit Fahrzeug (darin ein Fach), Lager und fünf Artikeln:
      formel    im Fach, Seriennummer und Bemerkung wie Formeln; im Durchgang geprüft, danach berichtigt
      textil    im Fahrzeug, Monatsangaben, noch ohne Prüfung („neu“)
      gesperrt  im Fahrzeug geprüft, dann gesperrt – liegt in „Gesperrt“, Herkunft Fahrzeug
      lager     im Lager
      weg       im Fahrzeug, verloren gemeldet und ausgesondert – liegt in „Ausgesondert“, Herkunft Fahrzeug (Phase 2)
    Liefert (app, k, o, a). (Bis Dezember 2026 test_material_export.aufbau.)"""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], ids)
    w, p1 = k["wart"], k["pruefer"]
    gid, system = gliederung(w, "OG Übungsstadt")
    fz = ordner(w, gid, "Fahrzeug GW-Wasserrettung", "fahrzeug")
    fach = ordner(w, fz, "Fach 1 – Gurte")
    lager = ordner(w, gid, "Lager Süd")
    a = {"formel": neuer_artikel(w, ids["hms"], fach, serial_no="=1+2", notes="@SUMME(A1:A2)\nzweite Zeile äöüß"),
         "textil": neuer_artikel(w, ids["gurt"], fz, manufactured_on="2021-03", purchased_on="2021-04",
                                 first_use_on="2021-05-17"),
         "gesperrt": neuer_artikel(w, ids["hms"], fz, serial_no="-7"),
         "lager": neuer_artikel(w, ids["hms"], lager),
         "weg": neuer_artikel(w, ids["hms"], fz, serial_no="WEG-1")}
    # Durchgang im Fach: eine Prüfung, dann das Sammelprotokoll.
    rid = w.post(f"{API}/durchgaenge", json={"folder_id": fach, "titel": "Jahresprüfung Fach 1"}).json["durchgang"]["id"]
    pid = starten(p1, a["formel"]["id"], durchgang_id=rid).json["pruefung"]["id"]
    assert festschreiben(p1, pid, ergebnis="einsatzbereit").status_code == 200
    assert w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={}).status_code == 200
    # Berichtigung: Original und Berichtigung gehören beide in ZIP und Lebenslauf.
    r = p1.post(f"{API}/pruefungen/{pid}/berichtigen", json={"grund": "Bemerkung vergessen"})
    assert r.status_code == 201, r.get_json()
    ber = r.json["pruefung"]["id"]
    assert festschreiben(p1, ber, ergebnis="einsatzbereit", bemerkung="Nachgetragen").status_code == 200
    # Geprüft, dann gesperrt: wandert nach „Gesperrt“, der Herkunftsordner bleibt das Fahrzeug.
    pid_g = starten(p1, a["gesperrt"]["id"]).json["pruefung"]["id"]
    assert festschreiben(p1, pid_g, ergebnis="einsatzbereit").status_code == 200
    r = p1.post(f"{API}/artikel/{a['gesperrt']['id']}/sperren", json={"grund": "rueckruf", "text": "Riss am Schnapper"})
    assert r.status_code == 200, r.get_json()
    # Verloren und ausgesondert: liegt danach in „Ausgesondert“ der Gliederung; die Herkunft (Fahrzeug) bleibt.
    assert p1.post(f"{API}/artikel/{a['weg']['id']}/sperren", json={"grund": "verlust"}).status_code == 200
    r = w.post(f"{API}/artikel/{a['weg']['id']}/aussondern", json={"grund": "verlust", "bemerkung": "Bei Übung weg"})
    assert r.status_code == 200, r.get_json()
    o = {"gid": gid, "gesperrt": system["gesperrt"], "ausgesondert": system["ausgesondert"], "fz": fz, "fach": fach,
         "lager": lager, "rid": rid, "pid": pid, "ber": ber, "pid_g": pid_g, "aus": r.json["aussonderung"]}
    return app, k, o, a


_WELT_VORLAGEN = {}


def welt_kopie(aufbau, tmp):
    """Dieselbe Welt wie aufbau(tmp), aber schnell (Entscheidung 12 des Plans, wie antrag_welt und psa_welt – hier für jeden
    Aufbau auf umgebung()): aufbau läuft je Prozess einmal in einen eigenen Ordner; jeder Aufruf kopiert dessen
    Datenordner nach tmp (die Datenbank per SQLite-Backup), startet darauf eine App, meldet die Konten aus umgebung() neu
    an und liefert das Ergebnis von aufbau mit der neuen App und den neuen Clients (Listen, Wörterbücher und
    SimpleNamespace kopiert, alles andere wie in der Vorlage). Nur für Tests auf dem neuesten Stand, nicht unter
    bis_schritt."""
    import atexit
    import shutil
    import tempfile
    from flask.testing import FlaskClient
    if aufbau not in _WELT_VORLAGEN:
        vorlage = tempfile.mkdtemp(prefix=f"{aufbau.__name__}-welt-")
        atexit.register(shutil.rmtree, vorlage, True)
        ergebnis = aufbau(vorlage)
        v_app = ergebnis.app if isinstance(ergebnis, SimpleNamespace) else ergebnis[0]
        v_k = ergebnis.k if isinstance(ergebnis, SimpleNamespace) else ergebnis[1]
        konten = {k: dict(w) for k, w in _konten(v_app).items() if k != "adm"}
        _WELT_VORLAGEN[aufbau] = (ergebnis, v_app, v_k, konten)
    ergebnis, v_app, v_k, konten = _WELT_VORLAGEN[aufbau]
    shutil.copytree(v_app.config["DATA_DIR"], tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns("stroemis.db*"))
    quelle, ziel = sqlite3.connect(v_app.config["DB_PATH"]), sqlite3.connect(os.path.join(tmp, "stroemis.db"))
    try:
        quelle.backup(ziel)
    finally:
        ziel.close()
        quelle.close()
    app = make_app(tmp)
    _KONTEN.pop(app, None)
    neu = {id(v_app): app}
    for rolle, c in v_k.items():
        if isinstance(c, FlaskClient):
            adresse, pw = ("admin@example.org", "geheim123") if rolle == "adm" else (f"{rolle}@example.org", "passwort1")
            neu[id(c)] = anmelden(app, adresse, pw)
    _konten(app).update(adm=neu[id(v_k["adm"])], **{k: dict(w) for k, w in konten.items()})

    def tauschen(x):
        if id(x) in neu:
            return neu[id(x)]
        if isinstance(x, FlaskClient):
            raise AssertionError("welt_kopie: ein Client außerhalb von umgebung() – Konto in aufbau nicht vorgesehen")
        if isinstance(x, SimpleNamespace):
            return SimpleNamespace(**{n: tauschen(w) for n, w in vars(x).items()})
        if isinstance(x, dict):
            return {n: tauschen(w) for n, w in x.items()}
        if isinstance(x, (list, tuple)):
            return type(x)(tauschen(w) for w in x)
        return x
    return tauschen(ergebnis)


def nachweis_welt(tmp):
    """export_aufbau(tmp), schnell kopiert (welt_kopie) – liefert (app, k, o, a)."""
    return welt_kopie(export_aufbau, tmp)


def sets_welt(tmp):
    """sets_abgeschlossen(tmp), schnell kopiert (welt_kopie) – liefert das SimpleNamespace mit t.rid und t.antwort."""
    return welt_kopie(sets_abgeschlossen, tmp)


def versuch(pfad, befehl, args=(), fk=True, rekursiv=True):
    """Eine Anweisung an einer eigenen Verbindung, immer zurückgerollt: None, wenn sie durchging (und etwas änderte),
    sonst die Meldung der Datenbank. (Bis Dezember 2026 test_material_vor_merge._versuch – dort weitergereicht.)"""
    c = sqlite3.connect(pfad, isolation_level=None)
    c.execute(f"PRAGMA foreign_keys = {'ON' if fk else 'OFF'}")
    c.execute(f"PRAGMA recursive_triggers = {'ON' if rekursiv else 'OFF'}")
    c.execute("BEGIN")
    try:
        c.execute(befehl, args)
        return None if c.execute("SELECT changes()").fetchone()[0] else "nichts geändert"
    except sqlite3.Error as exc:
        return str(exc)
    finally:
        c.execute("ROLLBACK")
        c.close()


def zeilen_je_tabelle(pfad, ohne_leere=()):
    """Zeilen je mat_-Tabelle; Tabellen aus ohne_leere fehlen, wenn sie leer sind (seit Schritt 31: mat_lebenslauf, die
    ein Stand 29 noch nicht hat). Ohne die Spalten, die Schritt 37 entfernt (models.SPALTEN_WEG_37) – so gleicht ein
    älterer Stand dem Endstand. Ebenso ohne mat_product.formular_von (Schritt 35 bis 38). (Bis Dezember 2026
    test_material_vor_merge._zeilen_je_tabelle – dort weitergereicht.)"""
    from app.material import models
    c = sqlite3.connect(pfad)
    out = {}
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'mat_%' AND name NOT LIKE "
                          "'%fts%' AND name <> 'mat_meta' ORDER BY name").fetchall():
        spalten = ", ".join(f'"{r[1]}"' for r in c.execute(f"PRAGMA table_info({t})")
                            if (t, r[1]) not in models.SPALTEN_WEG_37 + (("mat_product", "formular_von"),))
        out[t] = c.execute(f"SELECT {spalten} FROM {t} ORDER BY rowid").fetchall()
        if t in ohne_leere and not out[t]:
            del out[t]
    c.close()
    return out


def mailfehler_einfuegen(app, konto_ref, folder_id=None, art="mangel", rolle="verwalter", klasse="verbindung",
                         bezug=("report", 1), betreff="Testbetreff", created_at=None, erledigt=None):
    """Eine Zeile in mat_mail_fehler (gescheiterte Modul-Mail) direkt. (Bis Dezember 2026 auch als
    test_material_mailprotokoll.einfuegen.)"""
    with app.app_context():
        from app import db
        return db.execute(
            "INSERT INTO mat_mail_fehler (art, klasse, bezug_art, bezug_id, folder_id, konto_ref, rolle, betreff, meldung, "
            "created_at, erledigt_at, erledigt_von_name) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (art, klasse, bezug[0], bezug[1], folder_id, konto_ref, rolle, betreff, "[Mailserver] nicht erreichbar",
             created_at or db.now(), erledigt, "Test" if erledigt else None))


# --- Katalog: Austausch, Bestandsliste, Produkt mit allen Feldern ---------------------------------------------------------
# Kopien für tests/test_mat_katalog.py (Plan „Tests nach Funktion“, katalog Teil A). Das Original
# test_material_export.csv_lesen ist mit dem Umbau export_bericht fort, csv_lesen gilt nur noch hier. Seit katalog Teil B
# (test_mat_katalogimport.py) sind test_material_katalog.py und test_material_importauftrag.py fort; test_material.py reicht
# import_abwarten von hier weiter. Seit bestandsimport (test_mat_bestandsimport.py) ist test_material_import.py fort – die
# Bestandsliste-Hilfen hier und im Abschnitt „Bestandsimport“ unten sind die einzigen Fassungen.

def import_abwarten(c, r, sekunden=120):
    """Katalogimport im Hintergrund (seit 24.10.2026): r ist die Antwort auf POST …/katalog/import (202 mit dem
    Auftrag). Wartet auf den Thread des Laufs und liefert den Auftrag samt Bericht. (test_material.py reicht es weiter.)"""
    from app.material.services import importauftrag
    assert r.status_code == 202, (r.status_code, r.get_json())
    kennung = r.json["auftrag"]["id"]
    assert importauftrag.warten(kennung, sekunden), "Der Import ist nicht fertig geworden."
    s = c.get(f"/api/material/katalog/import/{kennung}")
    assert s.status_code == 200, s.get_json()
    assert s.json["auftrag"]["zustand"] in ("fertig", "fehlgeschlagen"), s.json
    return s.json["auftrag"]


def katalog_import(c, inhalt, trocken, name="katalog.zip"):
    """Katalogdatei über die Oberfläche einlesen (Auftrag im Hintergrund, abgewartet) – liefert den Bericht. (Bis
    Dezember 2026 test_material_katalog.importieren.)"""
    r = c.post("/api/material/katalog/import", data={"trocken": "1" if trocken else "0", "file": (io.BytesIO(inhalt), name)},
               headers=H, content_type="multipart/form-data")
    return import_abwarten(c, r)["bericht"]


def katalog_umschreiben(roh, aendern):
    """Derselbe Export mit geänderter katalog.json: aendern(daten) ändert sie an Ort und Stelle, die Dateien bleiben. (Bis
    Dezember 2026 test_material_katalog.umschreiben.)"""
    import json
    import zipfile
    aus = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(roh)) as z, zipfile.ZipFile(aus, "w", zipfile.ZIP_DEFLATED) as neu:
        for info in z.infolist():
            inhalt = z.read(info)
            if info.filename == "katalog.json":
                daten = json.loads(inhalt)
                aendern(daten)
                inhalt = json.dumps(daten, ensure_ascii=False).encode()
            neu.writestr(info.filename, inhalt, compress_type=info.compress_type)
    return aus.getvalue()


def katalog_hoch(c, inhalt, name="katalog.zip", trocken=True, url="/api/material/katalog/import"):
    """Eine Katalogdatei hochladen (Probelauf, wenn trocken) – liefert die Antwort (202 mit dem Auftrag). (Bis Dezember
    2026 test_material_importauftrag.hoch.)"""
    return c.post(url, data={"file": (io.BytesIO(inhalt), name), "trocken": "1" if trocken else "0"}, headers=H,
                  content_type="multipart/form-data")


def katalog_zip(n=2, mit_dateien=True, farbe=0):
    """Ein Katalog (Format 2) mit n Platzhalter-Produkten, je mit Bild und Dokument. (Bis Dezember 2026
    test_material_importauftrag.katalog_zip.)"""
    import json
    import zipfile
    eintraege, produkte = {}, []
    for i in range(n):
        p = {"uid": f"{i + 1:032x}", "kategorie": ["Platzhalterkategorie"], "hersteller": "Platzhalterwerk",
             "modell": f"Probe {i + 1}", "artikelnummer": f"PH-{i + 1}", "materialart": "metall_hardware",
             "intervall_monate": 12}
        if mit_dateien:
            buf = io.BytesIO()
            Image.new("RGB", (40 + i, 30), (10 * i + farbe, 80, 160)).save(buf, "JPEG")
            eintraege[f"dateien/bilder/b{i}.jpg"] = buf.getvalue()
            eintraege[f"dateien/dokumente/d{i}.pdf"] = PDF + f"% {i} {farbe}\n".encode()
            p["bild"] = f"dateien/bilder/b{i}.jpg"
            p["dokumente"] = [{"art": "datenblatt", "titel": f"Blatt {i + 1}", "datei": f"dateien/dokumente/d{i}.pdf"}]
        produkte.append(p)
    daten = {"format": "stroemis-material-katalog", "version": 2,
             "kategorien": [{"uid": "f" * 32, "name": "Platzhalterkategorie"}], "produkte": produkte}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("katalog.json", json.dumps(daten))
        for name, inhalt in eintraege.items():
            z.writestr(name, inhalt)
    return buf.getvalue()


def katalog_export(c):
    """Der Katalog-Export als ZIP (Bytes). (Bis Dezember 2026 test_material_katalog.exportieren.)"""
    r = c.get("/api/material/katalog/export")
    assert r.status_code == 200, r.get_data()[:300]
    assert r.mimetype == "application/zip"
    return r.get_data()


def katalogjson(roh):
    """katalog.json aus einem Katalog-Export (ZIP). (Bis Dezember 2026 test_material_katalog.katalogjson.)"""
    import json
    import zipfile
    with zipfile.ZipFile(io.BytesIO(roh)) as z:
        return json.loads(z.read("katalog.json"))


def csv_lesen(daten):
    """CSV aus dem Export: BOM, „;“, CRLF – als Kopfzeile und Liste von dicts. (Wie test_material_export.csv_lesen.)"""
    import csv
    assert daten.startswith(b"\xef\xbb\xbf"), daten[:10]
    text = daten.decode("utf-8-sig")
    assert text.endswith("\r\n") and text.split("\r\n", 1)[0].count(";") > 3, text[:200]
    zeilen_ = list(csv.reader(io.StringIO(text, newline=""), delimiter=";"))
    kopf = zeilen_[0]
    return kopf, [dict(zip(kopf, z)) for z in zeilen_[1:]]


def bestandsliste_csv(zeilen_, kodierung="utf-8-sig", trenn=";"):
    """Eine Bestandsliste als CSV-Bytes. (Bis Dezember 2026 test_material_import.csv_bytes.)"""
    import csv
    buf = io.StringIO()
    csv.writer(buf, delimiter=trenn, lineterminator="\r\n").writerows(zeilen_)
    return buf.getvalue().encode(kodierung)


def _bestandsimport_senden(c, url, daten, name, felder):
    import json
    data = {"file": (io.BytesIO(daten), name)}
    for k, v in felder.items():
        data[k] = json.dumps(v) if isinstance(v, dict) else str(v)
    return c.post(url, headers=H, content_type="multipart/form-data", data=data)


def bestandsimport_probelauf(c, fid, daten, name="liste.csv", **felder):
    """Probelauf des Bestandsimports in den Ordner – liefert die Antwort. (Bis Dezember 2026 test_material_import.probelauf.)"""
    return _bestandsimport_senden(c, f"/api/material/ordner/{fid}/import/probelauf", daten, name, felder)


def bestandsimport_uebernehmen(c, fid, daten, name="liste.csv", **felder):
    """Bestandsimport in den Ordner übernehmen – liefert die Antwort. (Bis Dezember 2026 test_material_import.uebernehmen.)"""
    return _bestandsimport_senden(c, f"/api/material/ordner/{fid}/import", daten, name, felder)


def nach_nr(bericht):
    """Die Zeilen eines Importberichts nach ihrer Nummer. (Bis Dezember 2026 test_material_import.nach_nr.)"""
    return {z["nr"]: z for z in bericht["zeilen"]}


def produkt_anlegen(c, **d):
    """Ein Produkt von „Testwerk“ mit genau diesen Feldern – liefert die Kennung. (Bis Dezember 2026
    test_material_produktwechsel.produkt_neu.)"""
    r = c.post("/api/material/produkte", json=dict({"manufacturer": "Testwerk"}, **d))
    assert r.status_code == 201, r.get_json()
    return r.json["produkt"]["id"]


# --- Recherche per Claude API: lokaler HTTPS-Server, Attrappe der Antworten, Aufbau -----------------------------------------
# Bis Dezember 2026 in test_material_recherche.py (pdf, zertifikat, Server, netz_einsetzen, netz_zurueck, routen,
# netz_server, _beleg, ergebnis_probe, pruefung_antwort, abruf, antworter) und test_material_recherche_reiter.py
# (_umgebung); test_mat_recherche.py und test_mat_recherche_browser.py bauen damit auf. Keine echten Downloads: alle
# Testnamen lösen auf 127.0.0.1 auf (ausgewählte auf private Adressen), das Zertifikat ist selbst signiert.

RECHERCHE_HOSTS = ("hersteller.test", "cdn.hersteller.test", "web.archive.org", "haendler.test", "intern.hersteller.test",
                   "privat.hersteller.test", "linklocal.hersteller.test")


def recherche_pdf(titel, seiten=1):
    """Ein leeres PDF mit Titel und Seitenzahl."""
    from pypdf import PdfWriter
    w = PdfWriter()
    for _ in range(seiten):
        w.add_blank_page(width=200, height=200)
    w.add_metadata({"/Title": titel})
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


_RECHERCHE_PDF = {}


def recherche_pdfs():
    """Die Dateien des Testservers (je Prozess einmal gebaut): a Gebrauchsanleitung (auch als Datenblatt), b
    Konformitätserklärung, c Prüfanweisung im Webarchiv, lang 45 Seiten."""
    if not _RECHERCHE_PDF:
        _RECHERCHE_PDF.update(a=recherche_pdf("Gebrauchsanleitung"), b=recherche_pdf("Konformitaetserklaerung"),
                              c=recherche_pdf("Pruefanweisung alt"), lang=recherche_pdf("Lange Anleitung", seiten=45))
    return SimpleNamespace(**_RECHERCHE_PDF)


def recherche_zertifikat(ordner):
    """Ein selbst signiertes Zertifikat für die Testnamen – geschrieben nach ordner/{cert,key}.pem."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Testserver")])
    jetzt = datetime.now(ZoneInfo("UTC"))
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(jetzt - timedelta(days=1))
            .not_valid_after(jetzt + timedelta(days=2))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(h) for h in RECHERCHE_HOSTS]), critical=False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .sign(key, hashes.SHA256()))
    pfade = os.path.join(ordner, "cert.pem"), os.path.join(ordner, "key.pem")
    with open(pfade[0], "wb") as fh:
        fh.write(cert.public_bytes(serialization.Encoding.PEM))
    with open(pfade[1], "wb") as fh:
        fh.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                   serialization.NoEncryption()))
    return pfade


class RechercheServer:
    """HTTPS auf 127.0.0.1 (freier Port). routen: Pfad → (Status, Kopfzeilen, Inhalt | Funktion(handler)); jeder Abruf
    steht in abrufe (Host, Pfad, Kopfzeilen)."""

    def __init__(self, ordner, routen):
        import ssl
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        cert, key = recherche_zertifikat(ordner)
        self.cert = cert
        self.routen = routen
        self.abrufe = []
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                server.abrufe.append((self.headers.get("Host"), self.path, dict(self.headers)))
                ziel = server.routen.get(self.path)
                if ziel is None and self.path.startswith("/web/"):
                    ziel = server.routen.get("/web/*")
                if ziel is None:
                    self.send_response(404)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if callable(ziel):
                    return ziel(self)
                status, kopf, inhalt = ziel
                self.send_response(status)
                for k, v in kopf.items():
                    self.send_header(k, v.replace("PORT", str(server.port)))
                if "Content-Length" not in kopf:
                    self.send_header("Content-Length", str(len(inhalt)))
                self.end_headers()
                self.wfile.write(inhalt)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        self.httpd.socket = ctx.wrap_socket(self.httpd.socket, server_side=True)
        self.port = self.httpd.server_address[1]
        self.faden = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.faden.start()

    def url(self, host, pfad):
        return f"https://{host}:{self.port}{pfad}"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def netz_einsetzen(server, privat=None):
    """Auflöser (alle Testnamen → 127.0.0.1, ausgewählte auf private Adressen), Zulassung nur für 127.0.0.1 (sonst die
    echte Regel), ein TLS-Kontext, der dem Testzertifikat traut, und der Port des Servers neben 443. Liefert den alten
    Stand."""
    import socket
    import ssl
    from app.material.services import recherche_netz as netz
    alt = (netz.AUFLOESER, netz.ADRESSE_ERLAUBT, netz.KONTEXT, netz.PORTE)
    netz.PORTE = (443, server.port)
    privat = privat or {"intern.hersteller.test": "10.0.0.5", "privat.hersteller.test": "192.168.1.2",
                        "linklocal.hersteller.test": "169.254.169.254"}

    def aufloeser(host, port, type=0):
        ip = privat.get(host, "127.0.0.1")
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]
    netz.AUFLOESER = aufloeser
    netz.ADRESSE_ERLAUBT = lambda ip: ip == "127.0.0.1" or netz.oeffentlich(ip)
    netz.KONTEXT = lambda: ssl.create_default_context(cafile=server.cert)
    return alt


def netz_zurueck(alt):
    from app.material.services import recherche_netz as netz
    netz.AUFLOESER, netz.ADRESSE_ERLAUBT, netz.KONTEXT, netz.PORTE = alt


def _rs_langsam(h):
    import time
    h.send_response(200)
    h.send_header("Content-Length", "100000")
    h.end_headers()
    h.wfile.write(b"%PDF-1.4\n")
    h.wfile.flush()
    time.sleep(3)


def _rs_gross_ohne_laenge(h):
    h.send_response(200)
    h.send_header("Connection", "close")
    h.end_headers()
    h.wfile.write(b"%PDF-1.4\n" + b"0" * 6000)


def _rs_routen(bild):
    p = recherche_pdfs()
    return {
        "/anleitung.pdf": (200, {"Content-Type": "application/pdf"}, p.a),
        "/erklaerung.pdf": (200, {"Content-Type": "application/pdf"}, p.b),
        "/datenblatt.pdf": (200, {"Content-Type": "application/pdf"}, p.a),      # gleicher Inhalt wie die Anleitung
        "/lang.pdf": (200, {"Content-Type": "application/pdf"}, p.lang),
        "/seite.pdf": (200, {"Content-Type": "application/pdf"}, b"<!doctype html><html><body>Bitte anmelden</body>"),
        "/kaputt.pdf": (200, {}, b"%PDF-1.4\nkeine Objekte, kein Ende"),
        "/falsch.png": (200, {"Content-Type": "image/png"}, b"GIF89a" + b"\0" * 40),
        "/bild.jpg": (200, {"Content-Type": "image/jpeg"}, bild),
        "/gross.pdf": (200, {}, b"%PDF-1.4\n" + b"0" * 6000),
        "/gross-ohne-laenge.pdf": _rs_gross_ohne_laenge,
        "/langsam.pdf": _rs_langsam,
        "/weiter": (302, {"Location": "/anleitung.pdf"}, b""),
        "/weiter-fremd": (302, {"Location": "https://haendler.test:PORT/anleitung.pdf"}, b""),
        "/weiter-privat": (302, {"Location": "https://intern.hersteller.test:PORT/anleitung.pdf"}, b""),
        "/weiter-http": (302, {"Location": "http://hersteller.test/anleitung.pdf"}, b""),
        "/schleife": (302, {"Location": "/schleife"}, b""),
        "/fehlt.pdf": (404, {}, b"weg"),
    }


def netz_server(tmp):
    """Der Testserver mit allen Routen (Downloads, Weiterleitungen, Fehlerfälle) und dem Webarchiv – liefert (Server,
    Bild als JPEG-Bytes)."""
    bild = jpeg(60, 40).getvalue()
    r = _rs_routen(bild)
    pdf_c = recherche_pdfs().c

    def archiv(h):
        """Webarchiv: nur die Roh-Fassung (…id_/…) liefert die Datei, die Ansicht mit Leiste nicht."""
        roh = re.match(r"^/web/(\d+)id_/(https?://.+)$", h.path)
        inhalt = pdf_c if roh and roh.group(2) == "https://hersteller.test/alt.pdf" else None
        h.send_response(200 if inhalt else 404)
        h.send_header("Content-Length", str(len(inhalt or b"")))
        h.end_headers()
        h.wfile.write(inhalt or b"")
    r["/web/*"] = archiv
    return RechercheServer(tmp, r), bild


def recherche_beleg(wert, url="", art="hersteller", fundstelle="Produktseite", zitat="Zitat"):
    """Ein Feld von ergebnis_abgeben mit Beleg."""
    return {"wert": wert, "quelle_url": url, "fundstelle": fundstelle, "zitat": zitat, "beleg": art}


def ergebnis_probe(server, kategorie_id):
    """Das Ergebnis der Recherche (ergebnis_abgeben): drei Ausführungen PR-1, PR-2, PR-9; Dokumente vom Hersteller, aus
    dem Webarchiv und von einem Händler, ein Bild."""
    _beleg = recherche_beleg
    seite = server.url("hersteller.test", "/produkt")
    return {
        "gemeinsam": {
            "hersteller": _beleg("hersteller", seite), "modell": _beleg("Rettungsgurt Probe", seite),
            "kategorie_id": _beleg(kategorie_id, seite, "hersteller"), "materialart": _beleg("textil", seite),
            "normen_seite": _beleg(["CE", "EN 813", "UIAA", "UKCA"], seite),
            "lebensdauer_jahre": _beleg(None, "", "nicht_belegt"),
            "pruefintervall_monate": _beleg(None, "", "nicht_belegt"),
            "dokumente": [
                {"art": "gebrauchsanleitung", "url": server.url("hersteller.test", "/anleitung.pdf"),
                 "titel": "Gebrauchsanleitung Probe", "sprache": "de", "quelle_url": seite},
                {"art": "konformitaetserklaerung", "url": server.url("hersteller.test", "/erklaerung.pdf"),
                 "titel": "EU-Konformitätserklärung Probe", "sprache": "de", "quelle_url": seite},
                {"art": "pruefanweisung",
                 "url": server.url("web.archive.org", "/web/20240501123000/https://hersteller.test/alt.pdf"),
                 "titel": "Prüfanweisung (alt)", "sprache": "de", "quelle_url": seite},
                {"art": "datenblatt", "url": server.url("haendler.test", "/blatt.pdf"), "titel": "Händlerblatt",
                 "sprache": "de", "quelle_url": server.url("haendler.test", "/angebot")}],
            "nicht_mehr_im_angebot": False, "nachfolger": ""},
        "ausfuehrungen": [
            {"artikelnummer": _beleg("PR-1", seite), "bemerkung": _beleg("Gr. M/L", seite),
             "dokumente": [], "bild": {"url": server.url("cdn.hersteller.test", "/bild.jpg"), "quelle_url": seite,
                                       "beleg": "hersteller"}},
            {"artikelnummer": _beleg("PR-2", seite),
             "bemerkung": _beleg("Gr. XL laut Händler", server.url("haendler.test", "/angebot")),
             "dokumente": [{"art": "datenblatt", "url": server.url("hersteller.test", "/datenblatt.pdf"),
                            "titel": "Datenblatt PR-2", "sprache": "de", "quelle_url": seite},
                           {"art": "sonstiges", "url": server.url("hersteller.test", "/seite.pdf"),
                            "titel": "Prüfbericht", "sprache": "de", "quelle_url": seite}],
             "bild": None},
            {"artikelnummer": _beleg("PR-9", seite), "bemerkung": _beleg(None, "", "nicht_belegt"),
             "dokumente": [], "bild": None}],
        "hinweise": ["Größe S nicht gefunden."], "rueckfragen": ["Gibt es eine deutsche Prüfanweisung?"],
    }


def pruefung_antwort(url, server):
    """Die Antwort der Dokumentprüfung je Datei (Structured Output als Text)."""
    import json
    leer = {"seite": None, "zitat": ""}
    basis = {"passt": "ja", "gehoert_zu": ["PR-1", "PR-2", "PR-9"], "beleg": {"seite": 1, "zitat": "PR-1, PR-2, PR-9"},
             "begruendung": "Artikelnummern auf dem Titelblatt", "art": "gebrauchsanleitung", "sprache": "de",
             "version": "A-2024", "datum": None, "normen": [],
             "lebensdauer": {"jahre": None, "seite": None, "zitat": ""},
             "pruefintervall": {"monate": None, "seite": None, "zitat": ""},
             "ukca": {"genannt": False, **leer}, "hinweise": []}
    if url.endswith("/anleitung.pdf"):
        basis.update(lebensdauer={"jahre": 12, "seite": 4, "zitat": "Lebensdauer: 12 Jahre ab Herstellung"},
                     pruefintervall={"monate": 12, "seite": 5, "zitat": "mindestens alle 12 Monate prüfen"})
    elif url.endswith("/erklaerung.pdf"):
        basis.update(art="konformitaetserklaerung", gehoert_zu=["PR-1"], version="DoC 7", datum="2024-03-01",
                     normen=[{"norm": "EN 813:2008", "einschraenkung": ""},
                             {"norm": "EN 12277:2015", "einschraenkung": "außer Typ D"}])
    elif "alt.pdf" in url:
        basis.update(passt="nein", gehoert_zu=[], begruendung="anderes Modell", art="pruefanweisung")
    return json.dumps(basis)


def web_fetch_abruf(server, kennung, pfad, host="hersteller.test"):
    """Ein web_fetch mit Ergebnis (Server-Werkzeug) – die Seite gilt danach als abgerufen."""
    url = server.url(host, pfad)
    return [{"type": "server_tool_use", "id": kennung, "name": "web_fetch", "input": {"url": url}},
            {"type": "web_fetch_tool_result", "tool_use_id": kennung, "content": {
                "type": "web_fetch_result", "url": url, "retrieved_at": "2026-11-21T10:00:00Z",
                "content": {"type": "document", "source": {"type": "text", "media_type": "text/plain",
                                                           "data": "Produktseite (Platzhalter)"}}}}]


def antworter(server, kategorie_id, stand, nummern=None):
    """Die Antworten der Attrappe (test_ki.Attrappe): Aufruf 1 erst ein Schemaverstoß (mit Websuche und Abruf der
    Produktseite davor), dann das Ergebnis; Aufruf 2 je PDF nach Adresse (stand["geprueft"] sammelt sie). nummern:
    andere Artikelnummern statt PR-1, PR-2, PR-9 (z. B. {"PR-1": "RS-1"}) – in Ergebnis und Dokumentprüfung."""
    import json
    from test_ki import nachricht, text, werkzeug

    def umbenannt(x):
        roh = json.dumps(x)
        for alt, neu in (nummern or {}).items():
            roh = roh.replace(f'"{alt}"', f'"{neu}"').replace(f"{alt},", f"{neu},").replace(f", {alt}\"", f", {neu}\"")
        return json.loads(roh)

    def antwort(anfrage, nr):
        if (anfrage.get("output_config") or {}).get("format"):
            frage = anfrage["messages"][0]["content"][-1]["text"]
            url = re.search(r"geladen von (\S+?)\.\n", frage).group(1)
            stand["geprueft"].append(url)
            return nachricht([text(json.dumps(umbenannt(json.loads(pruefung_antwort(url, server)))))],
                             usage={"input_tokens": 3000, "output_tokens": 500})
        if nr == 0:
            return nachricht([
                {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search", "input": {"query": "Probe"}},
                {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1",
                 "content": {"type": "web_search_tool_result_error", "error_code": "unavailable"}},
                *web_fetch_abruf(server, "srvtoolu_2", "/produkt"),
                werkzeug("ergebnis_abgeben", {"gemeinsam": {}, "ausfuehrungen": []}, "toolu_1")], stop="tool_use",
                usage={"input_tokens": 20000, "output_tokens": 3000,
                       "server_tool_use": {"web_search_requests": 1, "web_fetch_requests": 0}})
        return nachricht([werkzeug("ergebnis_abgeben", umbenannt(ergebnis_probe(server, kategorie_id)), "toolu_2")],
                         stop="tool_use", usage={"input_tokens": 5000, "output_tokens": 4000,
                                                 "cache_read_input_tokens": 18000})
    return antwort


def recherche_aufbau(tmp):
    """umgebung() mit Grundkatalog und der Gliederung des Materialwarts – liefert (app, k, ids, gid)."""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    gid, _ = gliederung(k["wart"])
    return app, k, ids, gid


def recherche_welt(tmp):
    """recherche_aufbau(tmp), schnell kopiert (welt_kopie) – liefert (app, k, ids, gid)."""
    return welt_kopie(recherche_aufbau, tmp)


# --- Erinnerungen, Tageslauf und Mailprotokoll ------------------------------------------------------------------------
# Bis Dezember 2026 in test_material_erinnerung.py (Uhr, Versand, Aufbau, „Deine PSA“), test_material_mailprotokoll.py
# (Ersatz des Versand-Wrappers, Mailfehler) und test_material_rueckruf.py (konto, post_abfangen, anlegen);
# test_mat_erinnerung.py und test_mat_rueckruf.py bauen damit auf. Echte Mails gehen nie hinaus: Die Nahtstelle des
# Versand-Wrappers (mailprotokoll.versand) ist ersetzt, der Mailserver heißt smtp.example.invalid.

SMTP_TEST = "smtp.example.invalid"


def _t0():
    from datetime import date
    return date(2026, 11, 2)              # ein Montag; jeder Test stellt die Uhr selbst


ERINNERUNG_T0 = _t0()


def um(tag, stunde=8, minute=0):
    """Ein Zeitpunkt in deutscher Zeit."""
    return datetime(tag.year, tag.month, tag.day, stunde, minute, tzinfo=ZONE)


@contextmanager
def uhr_um(jetzt):
    """services.datetime für die Dauer des Blocks durch Uhr ersetzen und auf jetzt stellen (datetime mit Zone) – heute()
    und jetzt() rechnen dann mit dieser Uhr; Uhr.jetzt lässt sich im Block weiterstellen (uhr_tag)."""
    from app.material import services
    alt = services.datetime
    Uhr.jetzt = jetzt
    services.datetime = Uhr
    try:
        yield Uhr
    finally:
        services.datetime = alt


def uhr_tag(n, stunde=8):
    """Die Uhr auf ERINNERUNG_T0 + n Tage stellen (deutsche Zeit)."""
    Uhr.jetzt = um(ERINNERUNG_T0 + timedelta(days=n), stunde)


@contextmanager
def post_liste(scheitert=(), wirft=(), bei=None, schlaf=0):
    """mailprotokoll.versand (die Nahtstelle des Versand-Wrappers) durch eine Liste [(an, betreff, text), …] ersetzen: an
    Adressen aus scheitert geht nichts hinaus (abgewiesen), an Adressen aus wirft gibt es eine Ausnahme; bei(an) läuft vor
    jeder Mail (etwa: etwas löschen, die Uhr stellen); schlaf verzögert jede Mail (Wettläufe)."""
    import time
    from app.material.services import mailprotokoll
    liste = []
    alt = mailprotokoll.versand

    def senden(an, betreff, text):
        liste.append((an, betreff, text))
        if bei:
            bei(an)
        if schlaf:
            time.sleep(schlaf)
        if an in wirft:
            raise RuntimeError("Testausnahme beim Senden")
        if an in scheitert:
            return False, f"Der Mailserver hat den Empfänger abgewiesen – {an}: 550 Testablehnung"
        return True, "angenommen (Test)"
    mailprotokoll.versand = senden
    try:
        yield liste
    finally:
        mailprotokoll.versand = alt


@contextmanager
def versand_an(app, an=True, smtp=SMTP_TEST):
    """Schalter „Erinnerungsmails verschicken“ und Mailserver nur für die Dauer des Blocks (der Mailserver ist erfunden,
    gesendet wird nie)."""
    alt = {k: app.config.get(k) for k in ("MATERIAL_ERINNERUNGEN", "SMTP_HOST")}
    app.config.update(MATERIAL_ERINNERUNGEN=an, SMTP_HOST=smtp)
    try:
        yield
    finally:
        app.config.update(alt)


def erinnerung_modul():
    from app.material.services import erinnerung
    return erinnerung


def tageslauf(app, **kw):
    """erinnerung.tageslauf im App-Kontext – liefert sein Ergebnis."""
    with app.app_context():
        return erinnerung_modul().tageslauf(**kw)


def erinnerung_planen(app, stichtag=None):
    """Der Plan der Erinnerungsmails für den Stichtag (ohne: heute nach der Uhr des Moduls)."""
    from app.material import services
    with app.app_context():
        return erinnerung_modul().planen(stichtag or services.heute())


def im_app(app, f, *a, **kw):
    """f(*a, **kw) im App-Kontext."""
    with app.app_context():
        return f(*a, **kw)


def erinnerungslog(app, ab=0):
    """Die Zeilen von mat_reminder_log nach der Kennung ab."""
    return zeilen(app, "SELECT * FROM mat_reminder_log WHERE id > ? ORDER BY id", (ab,))


def letzte_log_id(app):
    return zeilen(app, "SELECT COALESCE(MAX(id), 0) AS m FROM mat_reminder_log")[0]["m"]


def mat_ref(app, uid):
    """Der Kontoverweis users.mat_ref, wie er dasteht (None, solange das Konto keinen hat)."""
    return zeilen(app, "SELECT mat_ref FROM users WHERE id = ?", (uid,))[0]["mat_ref"]


def mails_an(liste, adresse):
    """Die Mails aus post_liste an eine Adresse."""
    return [m for m in liste if m[0] == adresse]


def remind_cli(app, *args):
    """flask material remind … – Rückgabe (Exit-Code, Ausgabe samt Fehlerausgabe)."""
    r = app.test_cli_runner().invoke(args=["material", "remind", *args])
    if r.exception and not isinstance(r.exception, SystemExit):
        raise r.exception
    text = r.output
    try:
        text += r.stderr
    except (ValueError, AttributeError):
        pass
    return r.exit_code, text


def erinnerung_artikel(app, c, produkt, ordner_id, serie, faellig=None, lebensende=None, neu=False):
    """Ein Artikel über die Schnittstelle, danach Fälligkeit, Lebensende und letzte Prüfung direkt gesetzt."""
    a = neuer_artikel(c, produkt, ordner_id, serial_no=serie, manufactured_on="2024-03")   # textil: Herstellung Pflicht
    zustand(app, a["id"], next_due_on=faellig.isoformat() if faellig else None,
            retire_by=lebensende.isoformat() if lebensende else None,
            last_inspected_on=None if neu else "2025-01-15")
    return a


def viele_artikel(app, produkt, ordner_id, n, faellig, vorsatz):
    """n Artikel direkt in der Datenbank (schneller als über die Schnittstelle) – alle mit derselben Fälligkeit."""
    with app.app_context():
        from app import db
        jetzt = db.now()
        with db.transaction():
            for i in range(n):
                db.execute("INSERT INTO mat_item (product_id, folder_id, serial_no, inventory_no, next_due_on, "
                           "last_inspected_on, qr_token, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                           (produkt, ordner_id, f"{vorsatz}-{i}", f"{vorsatz}-{i:05d}", faellig.isoformat(), "2025-01-15",
                            f"tok-{vorsatz}-{i}", jetzt, jetzt))


def konto_mit_namen(app, adm, mail, **felder):
    """Ein Konto mit Namen (Teil der Adresse vor dem „@“, wenn felder keinen nennen) – ohne Angabe mit Stufe Mitglied in
    der Materialablage (wie neue Konten). Liefert (Client, Kennung). (Bis Dezember 2026 test_material_rueckruf.konto.)"""
    felder = dict(felder, rechte=dict({"material": 1}, **felder.get("rechte", {})))
    r = adm.post("/api/admin/users", json=dict({"email": mail, "password": "passwort1", "name": mail.split("@")[0]},
                                               **felder))
    assert r.status_code == 201, (mail, r.get_json())
    return anmelden(app, mail, "passwort1"), r.json["user"]["id"]


def erinnerung_aufbau(tmp):
    """Umgebung mit Katalog und der Gliederung „OG Musterstadt“ samt „Lager“ – wart verwaltet sie (Standardfreigaben),
    katalog ist die Material-Verwaltung, adm die Plattform-Verwaltung („Administrator“). Liefert (app, k, ids, gid,
    system, lager); k["adm_id"] ist die Kennung des Admins."""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    gid, system = gliederung(k["wart"])
    lager = ordner(k["wart"], gid, "Lager")
    k["adm_id"] = zeilen(app, "SELECT id FROM users WHERE email = 'admin@example.org'")[0]["id"]
    return app, k, ids, gid, system, lager


def erinnerung_welt(tmp):
    """erinnerung_aufbau(tmp), schnell kopiert (welt_kopie) – liefert (app, k, ids, gid, system, lager)."""
    return welt_kopie(erinnerung_aufbau, tmp)


def psa_person(app, adm, mail="person@example.org", name="Person Platzhalter", stufe=0):
    """Eine Person, der PSA zugeordnet wird – ohne Angabe ohne Modulstufe."""
    return konto_mit_namen(app, adm, mail, name=name, rechte={"material": stufe})


def zuordnen_sql(app, iid, uid):
    sql(app, "UPDATE mat_item SET assigned_user_id = ? WHERE id = ?", (uid, iid))


def psa_mail(p, adresse="person@example.org"):
    """Die Mail eines Plans an eine Adresse (oder None)."""
    return next((m for m in p.mails if m.adresse.casefold() == adresse), None)


def psa_log(app, uid):
    """(Artikel, Stufe) der Log-Zeilen unter dem Kontoverweis des Kontos."""
    return [(z["item_id"], z["kind"]) for z in erinnerungslog(app) if z["konto_ref"] == mat_ref(app, uid)]


def mailprotokoll_modul():
    from app.material.services import mailprotokoll
    return mailprotokoll


def mailfehler_zeilen(app, wo="", args=()):
    """Zeilen von mat_mail_fehler (wo: etwa „WHERE erledigt_at IS NULL“)."""
    return zeilen(app, f"SELECT * FROM mat_mail_fehler {wo} ORDER BY id", args)


def konto_ref(app, uid):
    """Der Kontoverweis des Kontos über journal.konto_ref (legt ihn an, wenn er fehlt)."""
    with app.app_context():
        from app.material.services import journal
        return journal.konto_ref(uid)["ref"]


class MailErsatz:
    """mailprotokoll.versand und MAILSERVER für die Dauer des Blocks ersetzen: antwort(an, betreff, text) liefert
    (ok, meldung) oder wirft; alle Aufrufe stehen in der Liste, die der Block bekommt."""

    def __init__(self, antwort=None, mailserver=True):
        self.antwort = antwort or (lambda an, b, t: (True, "angenommen (Test)"))
        self.mailserver = mailserver
        self.liste = []

    def __enter__(self):
        m = mailprotokoll_modul()
        self.alt = (m.versand, m.MAILSERVER)

        def versand(an, betreff, text):
            self.liste.append((an, betreff, text))
            return self.antwort(an, betreff, text)
        m.versand = versand
        m.MAILSERVER = lambda: self.mailserver
        return self.liste

    def __exit__(self, *a):
        m = mailprotokoll_modul()
        m.versand, m.MAILSERVER = self.alt


def mail_senden(app, an, betreff="Testbetreff", text="Testtext", **kw):
    """mailprotokoll.senden im App-Kontext."""
    with app.app_context():
        return mailprotokoll_modul().senden(an, betreff, text, **kw)


def mailprotokoll_aufbau(tmp):
    """zwei_gliederungen (A mit wart, fuehrung, katalog = Material-Verwaltung, pruefer; B mit wart_b und pruefer_b); die
    Konten von B stehen zusätzlich in k, damit welt_kopie sie neu anmeldet."""
    t = zwei_gliederungen(tmp)
    t.k["wart_b"], t.k["pruefer_b"] = t.wart_b, t.pruefer_b
    return t


def mailprotokoll_welt(tmp):
    """mailprotokoll_aufbau(tmp), schnell kopiert (welt_kopie), mit einem Mailserver in der Konfiguration (erfunden,
    gesendet wird nie)."""
    t = welt_kopie(mailprotokoll_aufbau, tmp)
    t.app.config["SMTP_HOST"] = SMTP_TEST
    t.app.config["SMTP_PORT"] = 587
    return t


def mailfehler_start(c):
    """Der Block „mailfehler“ aus /start (None heißt: kein Kasten „Mailversand“)."""
    r = c.get("/api/material/start")
    assert r.status_code == 200, r.get_json()
    return r.json["mailfehler"]


def rueckruf_post_abfangen(scheitert=()):
    """Rückruf-Mails direkt statt im Hintergrund und nur in eine Liste – an Adressen aus „scheitert“ geht nichts hinaus.
    Liefert (liste, alt) für rueckruf_post_zurueck. (Bis Dezember 2026 test_material_rueckruf.post_abfangen.)"""
    from app.material.services import rueckruf
    post = []
    alt = mails_abfangen(rueckruf, lambda an, betreff, inhalt: post.append((an, betreff, inhalt)) or an not in scheitert)
    return post, alt


def rueckruf_post_zurueck(alt):
    mails_zurueck(alt)


def rueckruf_anlegen(c, pid, **d):
    """Ein Rückruf zum Produkt pid (POST …/produkte/<pid>/rueckrufe). (Bis Dezember 2026 test_material_rueckruf.anlegen.)"""
    return c.post(f"{API}/produkte/{pid}/rueckrufe", json=dict({"title": "Testrückruf"}, **d))


# --- Export, Jahresbericht und Überblick ----------------------------------------------------------------------------------
# Bis Dezember 2026 in test_material_export.py (CSP_PDF, csv_lesen, zip_lesen, _Mitschrift, uhrzeit, _tag),
# test_material_bericht.py (aufbau, sql, ordner_neu, sperren, pruefung, journal_zahl, pdf_text) und
# test_material_uebersicht_aus.py (_start, _aus, _journal); test_mat_export_bericht.py baut damit auf.

CSP_PDF = "default-src 'none'; object-src 'self'; img-src 'self' data:"      # Antwortkopf jedes PDFs auf Abruf


def datum_de(d):
    """Ein Tag als TT.MM.JJJJ (wie in den CSV-Dateien des Exports). (Bis Dezember 2026 test_material_export._tag.)"""
    return d.strftime("%d.%m.%Y")


def zip_lesen(daten):
    """Das Protokoll-ZIP eines Ordners: (ZipFile, Kopfzeile des Verzeichnisses, {Protokoll-ID: Zeile}) – das ZIP ist
    unversehrt. (Bis Dezember 2026 test_material_export.zip_lesen.)"""
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(daten))
    assert z.testzip() is None
    kopf, zeilen_ = csv_lesen(z.read("Verzeichnis.csv"))
    return z, kopf, {x["Protokoll-ID"]: x for x in zeilen_}


def _log_mitschrift():
    import logging

    class LogMitschrift(logging.Handler):
        """Warnungen des App-Loggers als Text in self.zeilen (app.logger.addHandler(...)). (Bis Dezember 2026
        test_material_export._Mitschrift.)"""

        def __init__(self):
            super().__init__(logging.WARNING)
            self.zeilen = []

        def emit(self, record):
            self.zeilen.append(record.getMessage())
    return LogMitschrift


LogMitschrift = _log_mitschrift()


@contextmanager
def uhrzeit(stunde, minute):
    """Stellt jetzt() (services.datetime) auf heute, stunde:minute deutscher Zeit – für die Uhrzeit im Dateinamen.
    db.now() bleibt die echte Uhr. (Bis Dezember 2026 test_material_export.uhrzeit.)"""
    from app.material import services
    tag = _heute()
    fest = datetime(tag.year, tag.month, tag.day, stunde, minute, tzinfo=ZONE)

    class FesteUhr(datetime):
        @classmethod
        def now(cls, tz=None):
            return fest.astimezone(tz) if tz else fest
    alt = services.datetime
    services.datetime = FesteUhr
    try:
        yield
    finally:
        services.datetime = alt


def export_welt(tmp):
    """export_aufbau(tmp), schnell kopiert (welt_kopie, dieselbe Vorlage wie nachweis_welt) – liefert (app, k, o, a)."""
    return welt_kopie(export_aufbau, tmp)


def sql_datei(tmp, befehl, args=()):
    """Eine Anweisung direkt an der Datenbankdatei unter tmp (eigene Verbindung, mit Commit). (Bis Dezember 2026
    test_material_bericht.sql.)"""
    conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
    try:
        with conn:
            conn.execute(befehl, args)
    finally:
        conn.close()


def bericht_ordner(c, name, parent, art="standort"):
    """Ein Ordner „name“ unter parent – liefert die Kennung (Name vor dem Oberordner, anders als ordner()). (Bis Dezember
    2026 test_material_bericht.ordner_neu.)"""
    r = c.post("/api/material/ordner", json={"name": name, "kind": art, "parent_id": parent})
    assert r.status_code == 201, r.get_json()
    return r.json["ordner"]["id"]


def bericht_sperren(c, iid, grund, text=None):
    """Einen Artikel sperren – mit eigenem Text oder ohne. (Bis Dezember 2026 test_material_bericht.sperren.)"""
    r = c.post(f"/api/material/artikel/{iid}/sperren", json={"grund": grund, **({"text": text} if text else {})})
    assert r.status_code == 200, r.get_json()


def bericht_pruefung(c, iid, ergebnis, durchgang_id=None, art=None, **d):
    """Eine Prüfung mit Ergebnis (Karabiner: Sollwerte vorbelegt). Liefert die Kennung. (Bis Dezember 2026
    test_material_bericht.pruefung.)"""
    r = starten(c, iid, **({"durchgang_id": durchgang_id} if durchgang_id else {}), **({"art": art} if art else {}))
    assert r.status_code in (200, 201), r.get_json()
    pid = r.json["pruefung"]["id"]
    r = festschreiben(c, pid, ergebnis=ergebnis, **d)
    assert r.status_code == 200, r.get_json()
    return pid


def journal_zahl(app):
    """Zeilen im Journal des Moduls (mat_audit)."""
    with app.app_context():
        from app import db
        return db.query("SELECT COUNT(*) AS n FROM mat_audit", one=True)["n"]


def pdf_abruf(c, url, pfad):
    """GET url – ein PDF (200, application/pdf), gespeichert unter pfad. Liefert (Antwort, Text je Seite). (Bis Dezember
    2026 test_material_bericht.pdf_text.)"""
    r = c.get(url)
    assert r.status_code == 200 and r.mimetype == "application/pdf" and r.data.startswith(b"%PDF"), r.status_code
    with open(pfad, "wb") as fh:
        fh.write(r.data)
    return r, pdf_seiten(pfad)


def bericht_aufbau(tmp):
    """Eine Gliederung „OG Berichtstadt“ mit Fahrzeug (darin Fach 1), Lager und der Untergliederung „OG Unterstadt“;
    ein DEMO-Produkt; Artikel über zwei Jahre (J-1 = Vorjahr, J = laufendes Jahr):
      alt       Fahrzeug; Eingangsprüfung in J-1, in J im Durchgang geprüft, danach (nach Durchgangsende) berichtigt
      grenze    Lager, angelegt 1.1. J-1 (Zeitstempel direkt gesetzt); zwei Journal-Sperren von Hand: 31.12. J-1
                22:30 UTC (zählt J-1) und 23:30 UTC (zählt J, Ortszeit 1.1.), mit fremdem Pfadtext im Journal
      fach_a    Fach 1; im Durchgang ausgenommen („nicht auffindbar“), nie geprüft
      krit      Fahrzeug; Eingangsprüfung mit Mangel (am Punkt, der bis 03.11.2026 „kritisch“ hieß) → instandsetzen →
                gesperrt (aus Prüfung)
      aus       Fahrzeug; Eingangsprüfung mit „aussondern empfohlen“ → gesperrt (aus Prüfung), nach dem Durchgang vom
                Materialwart ausgesondert („irreparabel“; seit Schritt 28 – vorher sonderte die Prüfung selbst aus)
      unter     Fach 1; vom Prüfer gesperrt (Rückruf), im Durchgang ausgenommen – Heimat bleibt das Fach
      verlust   Lager; Verlust gemeldet, vom Materialwart ausgesondert
      verloren  Lager; Verlust gemeldet (bleibt gesperrt/verloren)
      mangel_a  Lager; Mangel gemeldet von der Führungskraft (sperrt), zweite Meldung vom Materialwart (keine Sperre)
      frei      Lager; Eingangsprüfung, Sperre (Rückruf), Freiprüfung (außerplanmäßig) → einsatzbereit; Fälligkeit im
                Ausblick in drei Monaten
      ug_a      Untergliederung, neu
      demo_a    Lager, DEMO-Produkt, offener Entwurf
      gurt_a    Lager, textil, Lebensende am Monatsersten in zwei Monaten (Ausblick)
      weg       Lager, gelöscht
    Dazu ein laufender Rückruf zum HMS-Produkt (alle Artikel), eine fremde Gliederung und ein externer Prüfer
    (o["ext"], zugleich k["extern"], damit welt_kopie ihn neu anmeldet). Liefert (app, k, o, a). (Bis Dezember 2026
    test_material_bericht.aufbau.)"""
    import json
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], ids)
    from app.material.services import mangel
    mangel.HINTERGRUND = lambda f, *a: f(*a)          # keine Threads im Test; ohne Mailserver geht ohnehin nichts hinaus
    adm, w, p1, f = k["adm"], k["wart"], k["pruefer"], k["fuehrung"]
    h = _heute()
    J = h.year
    gid, system = gliederung(w, "OG Berichtstadt")
    fz = bericht_ordner(w, "Fahrzeug GW", gid, "fahrzeug")
    fach = bericht_ordner(w, "Fach 1", fz)
    lager = bericht_ordner(w, "Lager", gid)
    ug = bericht_ordner(adm, "OG Unterstadt", gid, "gliederung")
    r = k["katalog"].post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                                          "model": "HMS Demo", "article_no": "HD-1",
                                                          "material_kind": "metall_hardware", "interval_months": 12})
    assert r.status_code == 201, r.get_json()
    demo_pid = r.json["produkt"]["id"]
    sql_datei(tmp, "UPDATE mat_product SET demo = 1 WHERE id = ?", (demo_pid,))
    a = {}
    # Vorjahr: Uhr des Moduls auf den 15.6. J-1.
    with uhr(datetime(J - 1, 6, 15).date()):
        a["alt"] = neuer_artikel(w, ids["hms"], fz, serial_no="=1+2")
        pid_alt0 = bericht_pruefung(p1, a["alt"]["id"], "einsatzbereit")
        a["grenze"] = neuer_artikel(w, ids["hms"], lager, serial_no="GRENZE-1")
    sql_datei(tmp, "UPDATE mat_item SET created_at = ? WHERE id = ?", (f"{J - 1}-06-15T08:00:00+00:00", a["alt"]["id"]))
    sql_datei(tmp, "UPDATE mat_item SET created_at = ? WHERE id = ?", (f"{J - 1}-01-01T00:00:00+00:00", a["grenze"]["id"]))
    for zeit, grund in ((f"{J - 1}-12-31T22:30:00+00:00", "Platzhalter Grenze früh"),
                        (f"{J - 1}-12-31T23:30:00+00:00", "Platzhalter Grenze spät")):
        sql_datei(tmp, "INSERT INTO mat_audit (entity, entity_id, user_id, user_name, action, before_json, after_json, "
                       "created_at) VALUES ('item', ?, NULL, 'Platzhalter', 'gesperrt', ?, ?, ?)",
                  (a["grenze"]["id"], json.dumps({"lock_state": "frei", "ordner": "FREMDPFAD / alt"}),
                   json.dumps({"lock_state": "gesperrt", "lock_reason": grund, "ordner": "FREMDPFAD / Gesperrt",
                               "herkunft": "FREMDPFAD / Lager"}), zeit))
    # Laufendes Jahr.
    a["fach_a"] = neuer_artikel(w, ids["hms"], fach, serial_no="FACH-1")
    a["krit"] = neuer_artikel(w, ids["hms"], fz, serial_no="KRIT-1")
    a["aus"] = neuer_artikel(w, ids["hms"], fz, serial_no="AUS-1")
    a["unter"] = neuer_artikel(w, ids["hms"], fach, serial_no="UNTER-1")
    r = w.post("/api/material/durchgaenge", json={"folder_id": fz, "titel": "Jahresprüfung Fahrzeug"})
    assert r.status_code == 201, r.get_json()
    rid = r.json["durchgang"]["id"]
    pid_alt = bericht_pruefung(p1, a["alt"]["id"], "einsatzbereit", durchgang_id=rid)
    r = starten(p1, a["krit"]["id"], durchgang_id=rid)
    assert r.status_code == 201, r.get_json()
    pr = r.json["pruefung"]
    pk, url = punkte_von(pr), f"/api/material/pruefungen/{pr['id']}/punkte"
    r = p1.put(f"{url}/{pk['Testpunkt Verschluss']}", json={"wert": "nein", "notiz": "Platzhalter Mangel"})
    assert r.status_code == 200 and r.json["punkt"]["befund"] == "mangel", r.get_json()
    r = p1.post(f"{url}/{pk['Testpunkt Verschluss']}/foto", data={"file": (jpeg(), "m.jpg")}, headers=H,
                content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    assert festschreiben(p1, pr["id"], ergebnis="instandsetzen").status_code == 200
    pid_aus = bericht_pruefung(p1, a["aus"]["id"], "aussondern_empfohlen", durchgang_id=rid, grund="Platzhalter kaputt")
    r = w.post(f"/api/material/durchgaenge/{rid}/ausnehmen", json={"item_id": a["fach_a"]["id"], "grund": "nicht auffindbar"})
    assert r.status_code == 200, r.get_json()
    bericht_sperren(p1, a["unter"]["id"], "rueckruf", "Platzhalter Riss")
    r = w.post(f"/api/material/durchgaenge/{rid}/ausnehmen", json={"item_id": a["unter"]["id"], "grund": "gesperrt – Platzhalter"})
    assert r.status_code == 200, r.get_json()
    assert w.post(f"/api/material/durchgaenge/{rid}/abschliessen", json={}).status_code == 200
    # Berichtigung nach Durchgangsende (round_id leer): Das Original zählt nicht mehr, die Berichtigung einmal.
    r = p1.post(f"/api/material/pruefungen/{pid_alt}/berichtigen", json={"grund": "Platzhalter Bemerkung"})
    assert r.status_code == 201, r.get_json()
    ber = r.json["pruefung"]["id"]
    assert festschreiben(p1, ber, ergebnis="einsatzbereit", bemerkung="Platzhalter nachgetragen").status_code == 200
    a["verlust"] = neuer_artikel(w, ids["hms"], lager, serial_no="VERLUST-1")
    bericht_sperren(p1, a["verlust"]["id"], "verlust")
    r = w.post(f"/api/material/artikel/{a['aus']['id']}/aussondern", json={"grund": "irreparabel"})
    assert r.status_code == 200, r.get_json()
    r = w.post(f"/api/material/artikel/{a['verlust']['id']}/aussondern", json={"grund": "verlust", "bemerkung": "Platzhalter weg"})
    assert r.status_code == 200, r.get_json()
    a["verloren"] = neuer_artikel(w, ids["hms"], lager, serial_no="VERLOREN-1")
    bericht_sperren(p1, a["verloren"]["id"], "verlust")
    a["mangel_a"] = neuer_artikel(w, ids["hms"], lager, serial_no="MANGEL-1")
    r = f.post(f"/api/material/artikel/{a['mangel_a']['id']}/mangel", headers=H, json={"beschreibung": "Platzhalter Mangel eins"})
    assert r.status_code == 201, r.get_json()
    r = w.post(f"/api/material/artikel/{a['mangel_a']['id']}/mangel", headers=H, json={"beschreibung": "Platzhalter Mangel zwei"})
    assert r.status_code == 201, r.get_json()
    a["frei"] = neuer_artikel(w, ids["hms"], lager, serial_no="FREI-1")
    bericht_pruefung(p1, a["frei"]["id"], "einsatzbereit")
    bericht_sperren(p1, a["frei"]["id"], "rueckruf")
    bericht_pruefung(p1, a["frei"]["id"], "einsatzbereit", art="ausserplanmaessig")
    in_drei = (h.replace(day=1) + timedelta(days=95)).replace(day=1)            # der Monatserste in drei Monaten
    sql_datei(tmp, "UPDATE mat_item SET next_due_on = ? WHERE id = ?", (in_drei.isoformat(), a["frei"]["id"]))
    a["ug_a"] = neuer_artikel(w, ids["hms"], ug, serial_no="UG-1")
    a["demo_a"] = neuer_artikel(w, demo_pid, lager, serial_no="DEMO-1")
    assert starten(p1, a["demo_a"]["id"]).status_code == 201
    # Lebensende am Monatsersten in zwei Monaten – immer nach heute und im Ausblick. Fest der 1.12. des laufenden Jahres
    # (bis 02.12.2026) machte den Test ab dem 1. Dezember rot: Der Gurt galt dann schon als „Lebensdauer erreicht“.
    lebensende = (h.replace(day=1) + timedelta(days=62)).replace(day=1)
    a["gurt_a"] = neuer_artikel(w, ids["gurt"], lager, manufactured_on=f"{lebensende.year - 10}-{lebensende.month:02d}")
    weg = neuer_artikel(w, ids["hms"], lager, serial_no="WEG-1")
    assert w.delete(f"/api/material/artikel/{weg['id']}", headers=H).status_code == 200
    r = adm.post(f"/api/material/produkte/{ids['hms']}/rueckrufe", json={"title": "Platzhalter Rückruf", "mail": False,
                                                                          "url": "https://www.example.org/rueckruf"})
    assert r.status_code == 201, r.get_json()
    gfremd, _ = gliederung(adm, "OG Fremd", standard=False)
    ext, ext_id = neues_konto(app, "extern@example.org", mat_pruefer=True, urkundennummer="EXT-4711")
    k["extern"] = ext
    freigeben(adm, gid, ext_id, "pruefen")
    o = {"gid": gid, "system": system, "fz": fz, "fach": fach, "lager": lager, "ug": ug, "rid": rid, "pid_alt0": pid_alt0,
         "pid_alt": pid_alt, "ber": ber, "pid_aus": pid_aus, "gfremd": gfremd, "ext": ext, "J": J, "in_drei": in_drei,
         "demo_pid": demo_pid, "lebensende": lebensende}
    return app, k, o, a


def bericht_welt(tmp):
    """bericht_aufbau(tmp), schnell kopiert (welt_kopie) – liefert (app, k, o, a)."""
    return welt_kopie(bericht_aufbau, tmp)


def start_daten(c):
    """GET /api/material/start (200) als JSON – die Übersicht. (Bis Dezember 2026 test_material_uebersicht_aus._start.)"""
    r = c.get(f"{API}/start")
    assert r.status_code == 200, r.get_json()
    return r.json


def uebersicht_schalten(c, fid, wert):
    """Den Schalter „Nicht in „Fälligkeiten je Ordner“ zeigen“ (overview_off) eines Ordners setzen – liefert die Antwort.
    (Bis Dezember 2026 test_material_uebersicht_aus._aus.)"""
    return c.put(f"{API}/ordner/{fid}", json={"overview_off": wert})


def ordner_journal(app, fid):
    """Die Änderungen eines Ordners im Journal als [(vorher, nachher)]. (Bis Dezember 2026
    test_material_uebersicht_aus._journal.)"""
    import json
    return [(json.loads(z["before_json"] or "null"), json.loads(z["after_json"] or "null"))
            for z in zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'folder' AND entity_id = ? AND action = 'geaendert' "
                                 "ORDER BY id", (fid,))]


# --- Herstellerdokumente, Anleitung in der Strömipedia, entfernte Prüfanleitung ----------------------------------------
# Für tests/test_mat_dokumente.py (Plan „Tests nach Funktion“, Funktion dokumente). Bis Dezember 2026 standen diese Hilfen
# in test_material_dokumente.py, test_material_anleitung.py, test_material_wiki.py und test_module_uiux_u3.py.

DOK_PDF_A = PDF + b"%inhalt-a"          # drei Inhalte für die Ablage nach Inhalt (Schritt 18)
DOK_PDF_B = PDF + b"%inhalt-b"
DOK_PDF_C = PDF + b"%inhalt-c"


def dok_sha(daten):
    """SHA-256 als Hex – der Name einer Dokumentdatei ist <dok_sha(inhalt)><Endung>. (Bis Dezember 2026
    test_material_dokumente.sha.)"""
    import hashlib
    return hashlib.sha256(daten).hexdigest()


def dok_hoch(c, url, inhalt, name, **felder):
    """Eine Datei als multipart „file“ samt Feldern an url schicken – liefert die Antwort. (Bis Dezember 2026
    test_material_dokumente.hoch.)"""
    return c.post(url, data=dict(felder, file=(io.BytesIO(inhalt), name)), headers=H, content_type="multipart/form-data")


def dok_ordner(tmp):
    """Der Ordner der Herstellerdokumente im Datenordner (media/material/dok)."""
    return os.path.join(tmp, "media", "material", "dok")


def dok_dateien(tmp):
    """Die Dokumentdateien auf der Platte – ohne Zwischendateien (die dürfen nach keinem Aufruf übrig sein). (Bis
    Dezember 2026 test_material_dokumente.dateien.)"""
    try:
        namen = sorted(os.listdir(dok_ordner(tmp)))
    except FileNotFoundError:
        return set()
    assert not [n for n in namen if n.startswith(".")], namen
    return set(namen)


def dokument_anlegen(c, pid, inhalt, name="anleitung.pdf", **felder):
    """Ein Herstellerdokument an Produkt pid hochladen (Vorgabe: Gebrauchsanleitung, gültig ab 01.01.2024) – liefert
    (Kennung, Dokument aus der Antwort). (Bis Dezember 2026 test_material_dokumente.dokument_anlegen.)"""
    r = dok_hoch(c, f"/api/material/produkte/{pid}/dokumente", inhalt, name,
                 **dict({"kind": "gebrauchsanleitung", "valid_from": "2024-01-01"}, **felder))
    assert r.status_code == 201, r.get_json()
    return r.json["dokument_id"], next(d for d in r.json["dokumente"] if d["id"] == r.json["dokument_id"])


def dok_produkt_neu(kp, ids, nr="NP-1"):
    """Ein weiteres Produkt in der Kategorie ids["karabiner"] – liefert seine Kennung. (Bis Dezember 2026
    test_material_dokumente._neues_produkt.)"""
    r = kp.post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                                "model": f"Neu {nr}", "article_no": nr, "material_kind": "metall_hardware",
                                                "interval_months": 12})
    assert r.status_code == 201, r.get_json()
    return r.json["produkt"]["id"]


def dok_import_produkt(n, datei):
    """Ein Produkt der Katalogdatei (Format 2) mit einer Gebrauchsanleitung aus dem Archiv. (Bis Dezember 2026
    test_material_dokumente._produkt.)"""
    return {"uid": f"{n:032x}", "kategorie": ["Importkategorie"], "hersteller": "Importwerk", "modell": f"Modell {n}",
            "artikelnummer": f"IW-{n}", "materialart": "metall_hardware", "intervall_monate": 12,
            "dokumente": [{"art": "gebrauchsanleitung", "titel": "Anleitung", "datei": datei}]}


def dok_katalog_zip(produkte, dateien_im_archiv, formulare=None, komprimiert=True):
    """Eine Katalogdatei (Format 2, Kategorie „Importkategorie“) mit den Produkten und Dateien. (Bis Dezember 2026
    test_material_dokumente._zip; komprimiert=False wie _import_zip.)"""
    import json
    import zipfile
    buf = io.BytesIO()
    daten = {"format": "stroemis-material-katalog", "version": 2,
             "kategorien": [{"uid": "b" * 32, "name": "Importkategorie", "materialart": "metall_hardware",
                             "intervall_monate": 12}],
             "produkte": produkte}
    if formulare is not None:
        daten["formulare"] = formulare
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED if komprimiert else zipfile.ZIP_STORED) as z:
        z.writestr("katalog.json", json.dumps(daten))
        for name, inhalt in dateien_im_archiv.items():
            z.writestr(name, inhalt)
    return buf.getvalue()


def _log_stufen():
    import logging

    class LogStufen(logging.Handler):
        """Alle Meldungen eines Loggers als (Stufe, Text) in self.zeilen. (Bis Dezember 2026
        test_material_dokumente._Log.)"""

        def __init__(self):
            super().__init__()
            self.zeilen = []

        def emit(self, record):
            self.zeilen.append((record.levelno, record.getMessage()))
    return LogStufen


LogStufen = _log_stufen()


def dok_altbestand(tmp, app, pid):
    """Dateien und Zeilen, wie sie bis Schritt 17 entstanden: fünf Zeilen mit Zufallsnamen – drei Kopien von DOK_PDF_A
    (Prüfsumme leer, falsch, richtig), DOK_PDF_B mit der Prüfsumme von A, eine Zeile ohne Datei – und ein Link; das
    Kennzeichen „dok_inhalt“ fehlt wie vor Schritt 18. Liefert die fünf Namen. (Bis Dezember 2026
    test_material_dokumente._altbestand.)"""
    import secrets
    ordner_ = dok_ordner(tmp)
    os.makedirs(ordner_, exist_ok=True)
    namen = [secrets.token_hex(10) + ".pdf" for _ in range(5)]
    for n in namen[:3]:
        with open(os.path.join(ordner_, n), "wb") as fh:
            fh.write(DOK_PDF_A)
    with open(os.path.join(ordner_, namen[3]), "wb") as fh:
        fh.write(DOK_PDF_B)
    # namen[4]: Zeile ohne Datei.
    with app.app_context():
        from app import db
        for n, s, g in ((namen[0], "", 0), (namen[1], "f" * 64, 1), (namen[2], dok_sha(DOK_PDF_A), len(DOK_PDF_A)),
                        (namen[3], dok_sha(DOK_PDF_A), len(DOK_PDF_B)), (namen[4], "", 0)):
            db.execute("INSERT INTO mat_product_document (product_id, kind, title, file_path, mime, size, sha256, valid_from, "
                       "uploaded_at) VALUES (?, 'gebrauchsanleitung', ?, ?, 'application/pdf', ?, ?, '2024-01-01', 'x')",
                       (pid, "Alt " + n[:4], n, g, s))
        db.execute("INSERT INTO mat_product_document (product_id, kind, title, url, valid_from, uploaded_at) "
                   "VALUES (?, 'datenblatt', 'Link', 'https://hersteller.example/x', '2024-01-01', 'x')", (pid,))
        db.execute("DELETE FROM mat_meta WHERE schluessel = 'dok_inhalt'")     # wie eine Datenbank vor Schritt 18
    return namen


def meta_wert(tmp, schluessel):
    """Ein Wert aus mat_meta, an einer eigenen Verbindung gelesen (None, wenn es ihn nicht gibt). (Bis Dezember 2026
    test_material_dokumente._meta.)"""
    conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
    try:
        r = conn.execute("SELECT wert FROM mat_meta WHERE schluessel = ?", (schluessel,)).fetchone()
        return r[0] if r else None
    finally:
        conn.close()


def datei_aelter(pfad, tage):
    """Die Änderungszeit einer Datei um tage zurücksetzen. (Bis Dezember 2026 test_material_dokumente._alt_machen.)"""
    alt = os.path.getmtime(pfad) - tage * 86400
    os.utime(pfad, (alt, alt))


def dok_aufbau(tmp):
    """umgebung(tmp) und der Grundkatalog (katalog_grund) – liefert (app, k, ids)."""
    app, k = umgebung(tmp)
    return app, k, katalog_grund(k["adm"])


def dok_welt(tmp):
    """dok_aufbau(tmp), schnell kopiert (welt_kopie) – liefert (app, k, ids)."""
    return welt_kopie(dok_aufbau, tmp)


def antwort_ok(r, code=200):
    """Der Statuscode ist code – liefert das JSON. (Bis Dezember 2026 test_material_anleitung.ok, test_material_wiki.ok.)"""
    assert r.status_code == code, (r.status_code, r.get_json(silent=True))
    return r.get_json()


def anleitung_verweise(c, pfad="/materialablage/pruefungen"):
    """Die Adressen der Anleitung, die eine Seite dem Browser mitgibt (data-anleitung am <main>) – {Thema: Adresse}.
    (Bis Dezember 2026 test_material_anleitung.verweise.)"""
    import html
    import json
    seite = c.get(pfad)
    assert seite.status_code == 200, (pfad, seite.status_code)
    m = re.search(r'data-anleitung="([^"]*)"', seite.get_data(as_text=True))
    assert m, pfad
    return json.loads(html.unescape(m.group(1)))


def wiki_seite(adm, titel, inhalt, eltern=None):
    """Eine Seite der Strömipedia anlegen – liefert sie (id, slug …)."""
    d = {"title": titel, "content": inhalt}
    if eltern:
        d["parent_id"] = eltern
    return antwort_ok(adm.post("/api/wiki/pages", json=d), 201)["page"]


def wiki_freigeben(adm, seite, unterseiten=True):
    """Eine Seite der Strömipedia für alle Angemeldeten freigeben (samt Unterseiten oder nur sie selbst). (Bis Dezember
    2026 test_material_anleitung.freigeben.)"""
    antwort_ok(adm.put(f"/api/wiki/pages/{seite['id']}/share", json={"is_public": True, "public_children": unterseiten}))


def anleitung_artikel_freigeben(adm, p):
    """Wurzel und Unterseiten einzeln freigeben – „Rechtesystem“ bleibt lesebeschränkt (beides zugleich geht nicht, und
    eine Freigabe samt Unterseiten lehnt die Strömipedia ab, solange darunter eine beschränkte Seite liegt). (Bis Dezember
    2026 test_material_anleitung.artikel_freigeben.)"""
    for n in ("wurzel", "pruefung", "bestand", "import"):
        wiki_freigeben(adm, p[n], unterseiten=False)


def anleitung_artikel(adm, frei=True):
    """Der Teilbaum wie nach dem ZIP-Import: „Materialablage“ mit Unterseiten; „Bestand“ ohne die Überschrift
    „Artikelliste des Ordners“, „Rechtesystem“ lesebeschränkt, „Katalog“ fehlt. Dazu ein gleichnamiger Einzelartikel
    ohne Unterseiten, der nicht gemeint ist. frei: „Materialablage“ samt Unterseiten für alle Angemeldeten freigegeben –
    seit dem 01.11.2026 zählen nur solche Seiten (Entscheidung nach der Sicherheitsprüfung). Liefert {Name: Seite}. (Bis
    Dezember 2026 test_material_anleitung.artikel.)"""
    einzel = wiki_seite(adm, "Materialablage", "# Materialablage\n\nPlatzhalter ohne Unterseiten\n")
    wurzel = wiki_seite(adm, "Materialablage", "# Materialablage\n\nPlatzhalter\n")
    p = {"wurzel": wurzel, "einzel": einzel,
         "pruefung": wiki_seite(adm, "Prüfung", "# Prüfung\n\n## Prüfung starten\n\nPlatzhalter\n\n```\n"
                                                "## Speichern und Reservierung\n```\n", wurzel["id"]),
         "bestand": wiki_seite(adm, "Bestand", "# Bestand\n\n## Nummern\n\nPlatzhalter\n", wurzel["id"]),
         "rechte": wiki_seite(adm, "Rechtesystem", "# Rechtesystem\n\n## Freigaben je Ordner\n", wurzel["id"])}
    p["import"] = wiki_seite(adm, "Bestandsimport", "# Bestandsimport\n\n## Wie Werte gelesen werden\n", p["bestand"]["id"])
    antwort_ok(adm.put(f"/api/wiki/pages/{p['rechte']['id']}/restrict", json={"read_restricted": True}))
    if frei:
        anleitung_artikel_freigeben(adm, p)
    return p


def willkommen_zahl(c):
    """Wie oft die Übersicht der Materialablage das Willkommen mitbringt (0 oder 1). (Bis Dezember 2026
    test_material_anleitung.willkommen.)"""
    return c.get("/materialablage").get_data(as_text=True).count('id="mat-willkommen"')


@contextmanager
def stroemis_name(wert):
    """STROEMIS_NAME für die Dauer eines Blocks setzen (None: entfernen) – danach wie vorher; „stroemis-dev“ macht den
    Server zur Entwicklung (Hinweis „Entwicklungsserver“). (Wie test_module_uiux_u3.Umgebung.)"""
    alt = os.environ.get("STROEMIS_NAME")
    if wert is None:
        os.environ.pop("STROEMIS_NAME", None)
    else:
        os.environ["STROEMIS_NAME"] = wert
    try:
        yield
    finally:
        if alt is None:
            os.environ.pop("STROEMIS_NAME", None)
        else:
            os.environ["STROEMIS_NAME"] = alt


PRUEFANLEITUNG_TITEL = "Platzhalter Anleitung Alt"


def pruefanleitung_aufbau(tmp):
    """Für die entfernte Prüfanleitung aus der Strömipedia: Material-Verwaltung mit Wiki-Stufe (mvw, hätte früher
    verknüpfen dürfen), Material-Verwaltung ohne (mv), Materialwart, Prüfer mit Wiki-Stufe (pw); eine öffentliche
    Wiki-Seite mit Abschnitt „Prüfung“; ein Lager mit zwei Karabinern. Eine Verknüpfung aus der Zeit vor dem 04.11.2026
    lässt sich nicht mehr anlegen – die Spalte gibt es seit Schritt 37 nicht mehr. (Bis Dezember 2026
    test_material_wiki.aufbau.)"""
    app, k = umgebung(tmp)
    adm = k["adm"]
    mvw, _ = neues_konto(app, "mvwiki@example.org", name="MV Wiki", rechte={"material": 3, "wiki": 1})
    pw, _ = neues_konto(app, "pruefer3@example.org", "lesen", name="Prüfer Drei", mat_pruefer=True,
                        urkundennummer="1012-4720", rechte={"material": 1, "wiki": 1})
    ids = katalog_grund(adm)
    formulare = pruef_formulare(k["katalog"], ids)
    gid, _ = gliederung(adm)
    lager = ordner(k["wart"], gid, "Lager Musterstadt")
    art = [neuer_artikel(k["wart"], ids["hms"], lager, serial_no=f"WK-000{n}")["id"] for n in range(1, 3)]
    unterschreiben(pw)
    seite = antwort_ok(adm.post("/api/wiki/pages", json={"title": PRUEFANLEITUNG_TITEL,
                                                         "content": "## Prüfung\n\nSchritt eins\n"}), 201)["page"]
    antwort_ok(adm.put(f"/api/wiki/pages/{seite['id']}/share", json={"is_public": True, "public_children": False}))
    return SimpleNamespace(app=app, k=k, adm=adm, mv=k["katalog"], mvw=mvw, pw=pw, ids=ids, fid=formulare["karabiner"],
                           art=art, seite=seite)


# --- Bestandsimport (Excel/CSV-Bestandslisten, Nacharbeit) --------------------------------------------------------------
# Für tests/test_mat_bestandsimport.py und test_mat_bestand_browser.py (Abschnitt 8). Bis Dezember 2026 standen diese
# Hilfen in test_material_import.py; bestandsliste_csv, bestandsimport_probelauf, bestandsimport_uebernehmen und nach_nr
# (oben, Abschnitt Katalog) sind seitdem die einzigen Fassungen.

BESTANDSLISTE_KOPF = ["Hersteller", "Modell", "Seriennummer"]


def bestandsliste_xlsx(zeilen_, blaetter=None, formate=None):
    """Eine Arbeitsmappe; blaetter: weitere Blätter davor (Liste von Zeilenlisten); formate: {(zeile, spalte): Format}
    (1-basiert). (Bis Dezember 2026 test_material_import.xlsx_bytes.)"""
    import openpyxl
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for n, inhalt in enumerate((blaetter or []) + [zeilen_]):
        ws = wb.create_sheet(f"Blatt {n + 1}")
        for z in inhalt:
            ws.append(z)
    for (r, c), fmt in (formate or {}).items():
        ws.cell(row=r, column=c).number_format = fmt
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def grund_codes(z):
    """Die Codes der Gründe einer Zeile des Importberichts. (Bis Dezember 2026 test_material_import.codes.)"""
    return [g["code"] for g in z["gruende"]]


def mat_tabellen_stand(app):
    """Zeilenzahlen aller mat_-Tabellen und mat_meta (samt Inventarzähler) – vor und nach einem Probelauf gleich. (Bis
    Dezember 2026 test_material_import.stand_aller_tabellen.)"""
    with app.app_context():
        from app import db
        namen = [r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE "
                                              "'mat\\_%' ESCAPE '\\' AND name NOT LIKE '%fts%' ORDER BY name")]
        out = {t: db.query(f"SELECT COUNT(*) AS n FROM {t}", one=True)["n"] for t in namen}
        out["mat_meta"] = db.query("SELECT * FROM mat_meta ORDER BY schluessel")
        return out


def mat_texte(app):
    """Alles, was in den mat_-Tabellen steht, als ein Text (für „steht nirgends“). (Bis Dezember 2026
    test_material_import.alle_texte.)"""
    import json
    with app.app_context():
        from app import db
        namen = [r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE "
                                              "'mat\\_%' ESCAPE '\\' ORDER BY name")]
        return json.dumps({t: db.query(f"SELECT * FROM {t}") for t in namen}, ensure_ascii=False, default=str)


def plus_monate(d, monate):
    """d plus monate Kalendermonate wie der Server (interval.plus_monate). (Bis Dezember 2026 test_material_import.plus.)"""
    from app.material.services.interval import plus_monate as plus
    return plus(d, monate)


def import_produkt(mv, kategorie, hersteller, modell, nr, **felder):
    """Ein Metallprodukt mit 12 Monaten Intervall (felder ändern es) – liefert die Kennung. (Bis Dezember 2026
    test_material_import.produkt.)"""
    d = dict({"category_id": kategorie, "manufacturer": hersteller, "model": modell, "article_no": nr,
              "material_kind": "metall_hardware", "interval_months": 12}, **felder)
    return antwort_ok(mv.post("/api/material/produkte", json=d), 201)["produkt"]["id"]


def nacharbeit_offen(app, fid):
    """Die offenen Zeilen der Nacharbeit im Zielordner fid. (Bis Dezember 2026 test_material_import.offene_zeilen.)"""
    return zeilen(app, "SELECT r.* FROM mat_import_row r JOIN mat_import i ON i.id = r.import_id WHERE i.folder_id = ? "
                       "AND r.status = 'offen' ORDER BY r.id", (fid,))


def nacharbeit_csv_lesen(daten):
    """Die Nacharbeits-CSV (BOM, „;“) als Liste von Zeilen. (Bis Dezember 2026 test_material_import._csv_lesen.)"""
    import csv
    return list(csv.reader(io.StringIO(daten.decode("utf-8-sig")), delimiter=";"))


def dienst_abgelehnt(f, *a, code=400):
    """f(*a) lehnt mit Abgelehnt(code) ab – liefert den Text. (Bis Dezember 2026 test_material_import._abgelehnt.)"""
    from app.material.services import Abgelehnt
    try:
        f(*a)
    except Abgelehnt as exc:
        assert exc.code == code, (exc.code, str(exc))
        return str(exc)
    raise AssertionError(f"keine Ablehnung: {a!r}"[:200])


def vereinsliste(p, T):
    """Eine typische Vereinsliste: Titelzeilen, Personenspalte, Bezeichnung links vom Typ, Größe und Standort,
    Baujahr nur als Jahr (Platzhalterwerte). p: Vorsatz der Seriennummern, T: heute. (Bis Dezember 2026
    test_material_import.vereinsliste.)"""
    letzte = datum_de(plus_monate(T, -7))
    naechste = datum_de(plus_monate(T, 3))
    return [["Bestandsliste OG Musterstadt (Platzhalter)"], ["Stand: 01.09.2026"], [],
            ["Lfd. Nr.", "Bezeichnung", "Hersteller", "Typ", "Größe", "Seriennummer", "Baujahr", "Kaufdatum",
             "letzte Prüfung", "nächste Prüfung", "Standort", "Ausgegeben an", "Anzahl", "Bemerkung"],
            [1, "Karabiner", "Testwerk", "HMS Beta", "", f"{p}-0001", "2019", "05/2019", letzte, "", "MTW",
             "Platzhalter Person A", 1, "Platzhalter-Bemerkung"],
            [2, "Gurt", "Testwerk", "Gurt Alpha", "M", f"{p}-0002", "03/2019", "", letzte, "", "MTW", "", 1, ""],
            [3, "Gurt", "Testwerk", "Gurt Alpha", "L", f"{p}-0003", "2019", "", "", "", "Lager", "", 1, ""],
            [4, "Karabiner", "Testwerk", "HMS Beta", "", f"{p}-0004", "", "", "", naechste, "Lager", "", "", ""],
            [5, "Helm", "Kopfwerk", "Platzhalterhelm", "", f"{p}-0005", "", "", "", "", "MTW", "", 1, ""],
            [6, "Karabiner", "Testwerk", "HMS Beta", "", f"{p}-0006", "", "", "", "", "MTW", "Platzhalter Person B", 1,
             "Größe egal"],
            [7, "Karabiner", "Testwerk", "HMS Beta", "", "", "", "", "", "", "", "", 1, ""]]


def bestandsimport_aufbau(tmp):
    """Umgebung, Katalog (Gurt Alpha textil, HMS Beta Metall), Gliederung „OG Musterstadt“ mit „Lager Musterstadt“.
    Liefert ein SimpleNamespace: app, k, ids, gid, system, lager, w (Materialwart), adm, mv (Material-Verwaltung). (Bis
    Dezember 2026 test_material_import.aufbau.)"""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    gid, system = gliederung(k["adm"])
    lager = ordner(k["wart"], gid, "Lager Musterstadt")
    return SimpleNamespace(app=app, k=k, ids=ids, gid=gid, system=system, lager=lager, w=k["wart"], adm=k["adm"],
                           mv=k["katalog"])


def bestandsimport_welt(tmp):
    """bestandsimport_aufbau(tmp), schnell kopiert (welt_kopie)."""
    return welt_kopie(bestandsimport_aufbau, tmp)


def _zwei_gliederungen_ohne_b(tmp):
    """zwei_gliederungen ohne die Clients aus B (welt_kopie meldet nur die Konten aus umgebung() neu an)."""
    t = zwei_gliederungen(tmp)
    return SimpleNamespace(**{n: w for n, w in vars(t).items() if n not in ("wart_b", "pruefer_b")})


def zwei_gliederungen_welt(tmp):
    """zwei_gliederungen(tmp), schnell kopiert (welt_kopie); wart_b und pruefer_b melden sich in der Kopie neu an."""
    t = welt_kopie(_zwei_gliederungen_ohne_b, tmp)
    t.wart_b = anmelden(t.app, "wart_b@example.org", "passwort1")
    t.pruefer_b = anmelden(t.app, "pruefer_b@example.org", "passwort1")
    return t


# --- Rückrufe (Herstellerwarnungen) --------------------------------------------------------------------------------------
# Bis Dezember 2026 in test_material_rueckruf.py (aufbau, produkt_anlegen, pruefen, zeile, zwei_bereiche),
# test_material_vor_merge.py (_rueckruf_am_artikel, _antrag_bestaetigt, _lebenslauf), test_material_vor_merge_2.py
# (_festschreiben) und test_material_a4_n5.py (aufbau, mit dem Umbau „lebensdauer“ entfernt); test_mat_rueckruf.py und
# test_mat_lebensdauer.py bauen damit auf. Konto, Mails und Anlegen stehen oben bei den Erinnerungen (konto_mit_namen, rueckruf_post_abfangen,
# rueckruf_post_zurueck, rueckruf_anlegen).

def rueckruf_aufbau(tmp):
    """Umgebung mit Katalog, Formularen, der Gliederung „OG Musterstadt“ mit Lager und drei Karabinern (HMS Beta,
    Seriennummern RR-1, rr-2, RR-3). Liefert (app, k, ids, system, lager, art) – art: Seriennummer → Kennung. (Bis Dezember
    2026 test_material_rueckruf.aufbau.)"""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], ids)
    w = k["wart"]
    gid, system = gliederung(w)
    lager = w.post("/api/material/ordner", json={"name": "Lager", "kind": "standort", "parent_id": gid}).json["ordner"]["id"]
    art = {s: neuer_artikel(w, ids["hms"], lager, serial_no=s)["id"] for s in ("RR-1", "rr-2", "RR-3")}
    return app, k, ids, system, lager, art


def rueckruf_welt(tmp):
    """rueckruf_aufbau(tmp), schnell kopiert (welt_kopie) – liefert (app, k, ids, system, lager, art)."""
    return welt_kopie(rueckruf_aufbau, tmp)


def rueckruf_zwei_bereiche(tmp):
    """rueckruf_welt und dazu eine zweite Gliederung „OG Nachbarstadt“ mit eigenem Verwalter und zwei Karabinern
    (TEST-NS-…) – niemand aus rueckruf_aufbau hat dort eine Freigabe. Liefert (app, k, ids, lager, art, wart_ns, ns_art).
    (Bis Dezember 2026 test_material_rueckruf.zwei_bereiche.)"""
    app, k, ids, system, lager, art = rueckruf_welt(tmp)
    ns, _ = gliederung(k["adm"], "OG Nachbarstadt", standard=False)
    wart_ns, wart_ns_id = neues_konto(app, "wart_ns@example.org", name="Wart Nachbarstadt")
    freigeben(k["adm"], ns, wart_ns_id, "verwalten")
    lager_ns = ordner(wart_ns, ns, "Lager Nachbarstadt")
    ns_art = {s: neuer_artikel(wart_ns, ids["hms"], lager_ns, serial_no=s)["id"] for s in ("TEST-NS-1", "TEST-NS-2")}
    return app, k, ids, lager, art, wart_ns, ns_art


def rueckruf_produkt(kp, ids, modell, artikelnummer):
    """Ein weiteres erfundenes Metallprodukt in der Kategorie Karabiner (generisches Formular) – liefert die Kennung.
    (Bis Dezember 2026 test_material_rueckruf.produkt_anlegen.)"""
    r = kp.post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk", "model": modell,
                                                "article_no": artikelnummer, "material_kind": "metall_hardware",
                                                "interval_months": 12})
    assert r.status_code == 201, r.get_json()
    return r.json["produkt"]["id"]


def rueckruf_pruefen(c, iid):
    """Eine Prüfung mit dem Ergebnis „einsatzbereit“ abschließen (Karabiner: die Sollwerte sind vorbelegt) – liefert die
    Kennung der Prüfung. (Bis Dezember 2026 test_material_rueckruf.pruefen.)"""
    r = starten(c, iid)
    assert r.status_code in (200, 201), r.get_json()
    r = abschluss(c, r.json["pruefung"]["id"], ergebnis="einsatzbereit")
    assert r.status_code == 200, r.get_json()
    return r.json["pruefung"]["id"]


def zeile_datei(tmp, befehl, args=()):
    """Eine Zeile direkt aus der Datenbankdatei unter tmp als dict (oder None). (Bis Dezember 2026
    test_material_rueckruf.zeile; schreiben dort = sql_datei.)"""
    conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
    conn.row_factory = sqlite3.Row
    try:
        r = conn.execute(befehl, args).fetchone()
        return dict(r) if r else None
    finally:
        conn.close()


def nordsued_aufbau(tmp):
    """Umgebung mit Katalog und Formularen, „OG Nordstadt“ (ga, Standardfreigaben) und „OG Südstadt“ (gb) mit eigenem
    Materialwart wart_b; der Prüfer liest und prüft auch dort. Liefert ein SimpleNamespace: app, k, adm, w, p, mv
    (Material-Verwaltung), ids, ga, sys_a, gb, sys_b, wart_b, wart_b_id. (Bis Dezember 2026 test_material_a4_n5.aufbau.)"""
    app, k = umgebung(tmp)
    t = SimpleNamespace(app=app, k=k, adm=k["adm"], w=k["wart"], p=k["pruefer"], mv=k["katalog"])
    t.ids = katalog_grund(t.adm)
    pruef_formulare(k["katalog"], t.ids)
    t.ga, t.sys_a = gliederung(t.adm, "OG Nordstadt")
    t.gb, t.sys_b = gliederung(t.adm, "OG Südstadt", standard=False)
    t.wart_b, t.wart_b_id = neues_konto(app, "wart_b@example.org")
    freigeben(t.adm, t.gb, t.wart_b_id, "verwalten")
    freigeben(t.adm, t.gb, k["pruefer_id"], "lesen")
    freigeben(t.adm, t.gb, k["pruefer_id"], "pruefen")
    return t


def _nordsued_ohne_b(tmp):
    t = nordsued_aufbau(tmp)
    del t.wart_b
    return t


def nordsued_welt(tmp):
    """nordsued_aufbau(tmp), schnell kopiert (welt_kopie); wart_b meldet sich in der Kopie neu an."""
    t = welt_kopie(_nordsued_ohne_b, tmp)
    t.wart_b = anmelden(t.app, "wart_b@example.org", "passwort1")
    return t


def rueckruf_am_artikel(c, iid):
    """Die Rückrufe am Artikel als [(Titel, Zustand, Grund)]. (Bis Dezember 2026 test_material_vor_merge._rueckruf_am_artikel.)"""
    return [(r["title"], r["zustand"], r["grund"]) for r in c.get(f"{API}/artikel/{iid}").json["artikel"]["rueckrufe"]]


def antrag_bestaetigt(t, iid, **wuensche):
    """Der Prüfer t.p beantragt (Begründung „Platzhalter Tippfehler“), der Materialwart t.w bestätigt. (Bis Dezember 2026
    test_material_vor_merge._antrag_bestaetigt.)"""
    r = t.p.post(f"{API}/artikel/{iid}/antrag", json=dict(wuensche, begruendung="Platzhalter Tippfehler"))
    assert r.status_code == 201, r.get_json()
    r = t.w.post(f"{API}/antraege/{r.json['antrag']['id']}/bestaetigen", json={})
    assert r.status_code == 200, r.get_json()


def lebenslauf_text(c, tmp, iid):
    """Der Text des Lebenslaufs (PDF) eines Artikels, Leerraum zusammengezogen. (Bis Dezember 2026
    test_material_vor_merge._lebenslauf.)"""
    r = c.get(f"/materialablage/artikel/{iid}/lebenslauf.pdf")
    assert r.status_code == 200 and r.data[:4] == b"%PDF", r.status_code
    pfad = os.path.join(tmp, f"ll_{iid}.pdf")
    with open(pfad, "wb") as fh:
        fh.write(r.data)
    return " ".join(" ".join(pdf_seiten(pfad)).split())


def entwurf_festschreiben(c, pid):
    """Einen offenen Entwurf mit „einsatzbereit“ festschreiben. (Bis Dezember 2026 test_material_vor_merge_2._festschreiben.)"""
    r = festschreiben(c, pid, ergebnis="einsatzbereit")
    assert r.status_code == 200, r.get_json()


# --- Lebensdauer, Aussonderung, Löschkonzept -----------------------------------------------------------------------------
# Bis Dezember 2026 in test_material_lebensdauer.py (aufbau, messwert, lebensende_journal, _r), test_material_aussondern.py
# (aussondern, artikel = artikel_lesen) und test_material_zuordnung.py (aufbau, post_der_meldungen, ref_von, zugeordnet,
# nur_verweis, _ohne_kennung, _datei_summe, KONTOSPALTEN); der Aufbau aus test_material_a4_n5.py ist nordsued_aufbau
# (oben, bei den Rückrufen). test_mat_lebensdauer.py baut damit auf.

def lebensdauer_rechnen(**k):
    """Die reine Rechnung services/lebensdauer.rechnen (ohne App). (Bis Dezember 2026 test_material_lebensdauer._r.)"""
    from app.material.services.lebensdauer import rechnen
    return rechnen(**k)


def lebensdauer_aufbau(tmp):
    """Umgebung mit Katalog und Formularen für alle Kategorien; Gliederung „OG Musterstadt“ (Startklasse aus gliederung():
    „ohne“, in der Wertetabelle auf den Startwert 10 Jahre zurückgesetzt) mit Lager; „Fremde OG“ ohne Freigaben. Gurt
    textil 10 Jahre, Karabiner Metall, „Sonder helm“ („sonstiges“ mit 10 Jahren, Fundstelle Platzhalter) und „Sonder weste“
    („sonstiges“ ohne Lebensdauer). Liefert ein SimpleNamespace: app, k, ids (mit helm, weste), w, p, mv, adm, gid,
    system, fremd, lager. (Bis Dezember 2026 test_material_lebensdauer.aufbau.)"""
    app, k = umgebung(tmp)
    t = SimpleNamespace(app=app, k=k)
    t.ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], t.ids)
    t.w, t.p, t.mv, t.adm = k["wart"], k["pruefer"], k["katalog"], k["adm"]
    for name, felder in (("helm", {"lifetime_years": 10, "lifetime_source": "Platzhalter: Anleitung"}), ("weste", {})):
        r = t.mv.post(f"{API}/produkte", json=dict({
            "category_id": t.ids["karabiner"], "manufacturer": "Testwerk", "model": f"Sonder {name}", "article_no": f"SO-{name}",
            "material_kind": "sonstiges", "interval_months": 12}, **felder))
        assert r.status_code == 201, r.get_json()
        t.ids[name] = r.json["produkt"]["id"]
    t.gid, t.system = gliederung(t.w)
    t.fremd, _ = gliederung(t.adm, "Fremde OG", standard=False)
    sql(app, "UPDATE mat_usage_class SET lifetime_years = 10 WHERE code = 'ohne'")   # Startwert (gliederung() setzt 50)
    t.lager = antwort_ok(t.w.post(f"{API}/ordner", json={"name": "Lager", "kind": "standort", "parent_id": t.gid}),
                         201)["ordner"]["id"]
    return t


def lebensdauer_welt(tmp):
    """lebensdauer_aufbau(tmp), schnell kopiert (welt_kopie) – liefert dasselbe SimpleNamespace."""
    return welt_kopie(lebensdauer_aufbau, tmp)


def ld_messwert(c, pr):
    """Den Pflicht-Zahlpunkt „Testpunkt Messwert“ des Gurt-Formulars beantworten (gibt es ihn nicht, nichts).
    (Bis Dezember 2026 test_material_lebensdauer.messwert.)"""
    nr = punkte_von(pr).get("Testpunkt Messwert")
    if nr:
        antwort_ok(c.put(f"{API}/pruefungen/{pr['id']}/punkte/{nr}", json={"wert": "1"}))


def lebensende_journal(app, iid):
    """Die Journaleinträge „lebensende“ des Artikels (after_json), älteste zuerst."""
    return zeilen(app, "SELECT after_json FROM mat_audit WHERE entity = 'item' AND entity_id = ? AND action = 'lebensende' "
                       "ORDER BY id", (iid,))


def aussondern(c, iid, grund="irreparabel"):
    """POST …/artikel/<iid>/aussondern mit dem Grund (ohne Datum: heute). (Bis Dezember 2026 test_material_aussondern.)"""
    return c.post(f"{API}/artikel/{iid}/aussondern", json={"grund": grund})


@contextmanager
def post_der_meldungen():
    """Mails der Produktmeldungen direkt statt im Hintergrund und nur in eine Liste – nie hinaus. (Bis Dezember 2026
    test_material_zuordnung.post_der_meldungen.)"""
    from app.material.services import meldung
    with mails(meldung) as liste:
        yield liste


def loeschkonzept_aufbau(tmp):
    """Umgebung mit Katalog und Formularen, eine Gliederung (Standardfreigaben) mit Lager und drei Karabinern (ZU-1 …
    ZU-3), dazu Personen ohne Modulzugang: zwei mit Namen, eine deaktivierte, eine ohne Namen. Liefert (app, k, ids, gid,
    system, lager, art, personen). (Bis Dezember 2026 test_material_zuordnung.aufbau.)"""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], ids)
    gid, system = gliederung(k["adm"])
    lager = ordner(k["wart"], gid, "Lager")
    art = [neuer_artikel(k["wart"], ids["hms"], lager, serial_no=f"ZU-{n}")["id"] for n in (1, 2, 3)]
    p = {}
    for name, mail in (("Person Eins", "person1@example.org"), ("Person Zwei", "person2@example.org"),
                       ("Person Inaktiv", "inaktiv@example.org"), ("", "namenlos@example.org")):
        p[mail.split("@")[0]] = neues_konto(app, mail, name=name, stufe=0)[1]
    assert k["adm"].put(f"/api/admin/users/{p['inaktiv']}", json={"active": False}).status_code == 200
    return app, k, ids, gid, system, lager, art, p


def loeschkonzept_welt(tmp):
    """loeschkonzept_aufbau(tmp), schnell kopiert (welt_kopie) – liefert dasselbe Tupel."""
    return welt_kopie(loeschkonzept_aufbau, tmp)


def ref_von(app, uid):
    """Der Kontoverweis (users.mat_ref) des Kontos."""
    return zeilen(app, "SELECT mat_ref FROM users WHERE id = ?", (uid,))[0]["mat_ref"]


def zugeordnet(app, iid):
    """Die Kennung des Kontos, dem der Artikel zugeordnet ist (oder None)."""
    return zeilen(app, "SELECT assigned_user_id FROM mat_item WHERE id = ?", (iid,))[0]["assigned_user_id"]


def _alle_werte(daten):
    """Alle Werte eines JSON-Gebildes (verschachtelt) – für „keine Kontokennung im Journal“."""
    if isinstance(daten, dict):
        for v in daten.values():
            yield from _alle_werte(v)
    elif isinstance(daten, list):
        for v in daten:
            yield from _alle_werte(v)
    else:
        yield daten


def nur_verweis(eintrag, ref, namen=(), uid=None, **sonst):
    """Ein Journaleintrag am Artikel nennt die Person nur über ihren Verweis: genau {"konto": {"ref"}} (und, wo
    angegeben, die übrigen Felder) – kein Name, keine E-Mail, keine Kontokennung. (Bis Dezember 2026
    test_material_zuordnung.nur_verweis; test_mat_bestand.py hat eine eigene Kopie.)"""
    import json
    daten = json.loads(eintrag)
    assert daten == dict({"konto": {"ref": ref}}, **sonst), daten
    assert re.fullmatch(r"[0-9a-f]{32}", ref), ref
    for n in namen:
        assert n not in eintrag, (n, eintrag)
    assert "@" not in eintrag, eintrag
    if uid is not None:
        assert uid not in list(_alle_werte(daten)) and str(uid) not in list(_alle_werte(daten)), daten


def ohne_kennung(rows):
    """mat_audit-Zeilen ohne user_id – die setzt die Datenbank beim Löschen eines Kontos auf NULL."""
    return [{k_: v for k_, v in r.items() if k_ != "user_id"} for r in rows]


# Spalten mit einer Kontokennung in den Nachweistabellen – die einzigen, die sich beim Löschen eines Kontos ändern.
KONTOSPALTEN = ("inspector_user_id", "uploaded_by", "opened_by", "closed_by", "excluded_by")


def datei_summe(pfad):
    """SHA-256 einer Datei (hex)."""
    import hashlib
    with open(pfad, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# --- Pflege: dev zurücksetzen, Bestand leeren, Beispielbestand, Aufräumen (Schritt 37) -------------------------------
# Diese Befehle löschen und überschreiben Daten. Die Hilfen, die sie aufrufen, prüfen vorher, dass der Datenordner in
# einem temporären Verzeichnis liegt (nur_tmp) – nie ./data eines Klons. (Bis Dezember 2026 in
# test_material_dev_zuruecksetzen.py, test_material_bestand_leeren.py, test_material_beispielbestand.py und
# test_material_aufraeumen.py.)


def nur_tmp(pfad):
    """Schutz der Pflege-Tests: dev-zuruecksetzen, dev-bestand-leeren und der Beispielbestand laufen nur auf einem
    Datenordner unter dem temporären Verzeichnis (tempfile.gettempdir()), nie auf ./data oder einem echten Bestand."""
    import tempfile
    wurzel = os.path.realpath(tempfile.gettempdir())
    echt = os.path.realpath(pfad or "")
    assert pfad and echt != wurzel and os.path.commonpath([wurzel, echt]) == wurzel, \
        f"Pflege-Test ohne temporären Datenordner: {pfad!r}"
    return pfad


# Bis Dezember 2026 test_material_dev_zuruecksetzen.DEV.
DEV = {"STROEMIS_NAME": "stroemis-dev", "BASE_URL": "https://dev.strömis.de"}


# Bis Dezember 2026 test_material_dev_zuruecksetzen.MODUL.
MODUL_SQL = "(tbl_name LIKE 'mat\\_%' ESCAPE '\\' OR name LIKE 'mat\\_%' ESCAPE '\\')"


# Bis Dezember 2026 test_material_dev_zuruecksetzen.MEDIEN.
MODUL_MEDIEN = (os.path.join("media", "material"), "pdf")


# Bis Dezember 2026 test_material_dev_zuruecksetzen.umwelt.
@contextmanager
def dev_umwelt(app=None, **werte):
    """Umgebungsvariablen (None entfernt) und – mit app – BASE_URL der Anwendung für die Dauer des Blocks (umwelt ohne
    app)."""
    alt = {k: os.environ.get(k) for k in werte}
    alt_cfg = app.config.get("BASE_URL") if app else None
    try:
        for k, v in werte.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        if app and werte.get("BASE_URL"):
            app.config["BASE_URL"] = werte["BASE_URL"]
        yield
    finally:
        for k, v in alt.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        if app:
            app.config["BASE_URL"] = alt_cfg


# Bis Dezember 2026 test_material_dev_zuruecksetzen.aufrufen.
def zuruecksetzen_aufrufen(app, *schalter):
    """Der Befehl wie auf der Kommandozeile – (Ausgabe samt Fehlerausgabe, Rückgabewert)."""
    nur_tmp(app.config["DATA_DIR"])
    r = app.test_cli_runner().invoke(args=["material", "dev-zuruecksetzen", *schalter])
    if r.exception and not isinstance(r.exception, SystemExit):
        raise r.exception
    return r.output, r.exit_code


# Bis Dezember 2026 test_material_dev_zuruecksetzen.dateien.
def datei_summen(wurzel, ohne=()):
    """{relativer Pfad: SHA-256} aller Dateien unter wurzel – ohne die Pfade, die mit einem aus ohne beginnen."""
    out = {}
    for w, _, namen in os.walk(wurzel):
        for n in namen:
            rel = os.path.relpath(os.path.join(w, n), wurzel)
            if not rel.startswith(ohne):
                out[rel] = datei_summe(os.path.join(w, n))
    return out


# Bis Dezember 2026 test_material_dev_zuruecksetzen.tabellen.
def modul_tabellen(conn, modul):
    """Die Tabellen des Moduls (modul=True) oder alle übrigen – ohne Volltext-Schattentabellen und sqlite_*."""
    return sorted(r[1] for r in conn.execute("PRAGMA main.table_list")
                  if r[2] == "table" and not r[1].startswith("sqlite_") and r[1].startswith("mat_") == modul)


# Bis Dezember 2026 test_material_dev_zuruecksetzen.inhalt.
def tabellen_inhalt(db_pfad, modul):
    """Jede Zeile jeder Tabelle (des Moduls oder der übrigen) und – für die übrigen – ihr Schema samt sqlite_sequence."""
    conn = sqlite3.connect(db_pfad)
    try:
        out = {t: conn.execute(f'SELECT * FROM "{t}" ORDER BY rowid').fetchall() for t in modul_tabellen(conn, modul)}
        if not modul:
            out["#schema"] = conn.execute(f"SELECT type, name, tbl_name, sql FROM sqlite_master WHERE NOT {MODUL_SQL} "
                                          "ORDER BY type, name").fetchall()
            out["#sequenz"] = conn.execute("SELECT * FROM sqlite_sequence WHERE name NOT LIKE 'mat\\_%' ESCAPE '\\' "
                                           "ORDER BY name").fetchall()
        return out
    finally:
        conn.close()


# Bis Dezember 2026 test_material_dev_zuruecksetzen.schema_modul.
def schema_modul(db_pfad):
    conn = sqlite3.connect(db_pfad)
    try:
        return (sorted(conn.execute(f"SELECT type, name, tbl_name, sql FROM sqlite_master WHERE {MODUL_SQL}")
                       .fetchall()),
                conn.execute("SELECT * FROM mat_meta ORDER BY schluessel").fetchall())
    finally:
        conn.close()


# Bis Dezember 2026 test_material_dev_zuruecksetzen.stand.
def zuruecksetzen_stand(app):
    """Alles: jede Zeile der ganzen Datenbank und jede Datei im Datenordner außer der Datenbank selbst und der (leeren)
    Sperrdatei des Katalogimports – die legt der Befehl an, um während des Laufs jeden Import fernzuhalten."""
    db = app.config["DB_PATH"]
    return {"modul": tabellen_inhalt(db, True), "aussen": tabellen_inhalt(db, False),
            "dateien": datei_summen(app.config["DATA_DIR"],
                                    ohne=("stroemis.db", os.path.join("katalog-import", "sperre")))}


# Bis Dezember 2026 test_material_dev_zuruecksetzen.rechte.
def dateirechte(pfad):
    return os.stat(pfad).st_mode & 0o777


# Bis Dezember 2026 test_material_dev_zuruecksetzen.sicherungen.
def zuruecksetzen_sicherungen(app):
    return sorted(n for n in os.listdir(app.config["DATA_DIR"]) if n.startswith("sicherung-material-"))


# Bis Dezember 2026 test_material_dev_zuruecksetzen.bestand_aufbauen.
def pflege_bestand_aufbauen(tmp):
    """Ein Bestand, der jede Art Modulinhalt hat, und daneben Konten, Wiki, Spots und Prüfungen-Modul."""
    app, k = umgebung(tmp)
    adm, kp, w = k["adm"], k["katalog"], k["wart"]
    ids = katalog_grund(adm)
    pruef_formulare(kp, ids)
    antwort_ok(kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H,
                       content_type="multipart/form-data"))
    antwort_ok(kp.post(f"/api/material/produkte/{ids['hms']}/dokumente", headers=H, content_type="multipart/form-data",
                       data={"file": (io.BytesIO(PDF + b"%platzhalter"), "anleitung.pdf"), "kind": "gebrauchsanleitung",
                             "title": "Anleitung (Platzhalter)", "valid_from": "2024-01-01"}), 201)
    gid, _ = gliederung(adm)
    lager = ordner(w, gid, "Lager Platzhalter")
    for n in range(1, 3):
        artikel = neuer_artikel(w, ids["hms"], lager, serial_no=f"PH-000{n}")
    # Ein ausgegebener Lebenslauf (Schritt 31): Zeile in mat_lebenslauf, Zähler in mat_meta.
    r = w.get(f"/materialablage/artikel/{artikel['id']}/lebenslauf.pdf")
    assert r.status_code == 200 and r.data[:4] == b"%PDF", r.status_code
    antwort_ok(w.post("/api/material/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang"}), 201)
    kopf = ["Hersteller", "Modell", "Seriennummer"]
    antwort_ok(bestandsimport_uebernehmen(w, lager, bestandsliste_csv([kopf, ["Testwerk", "HMS Beta", "PH-IMP-1"],
                                                                     ["Testwerk", "Unbekannt", "PH-IMP-2"]])), 201)
    aus, code = beispiel_laufen("--beispielbestand", "--artikel", "8")
    assert code == 0 and "festgeschrieben mit Protokoll" in aus, (code, aus)
    # Daneben: Wiki-Seite (mit Datei), Spot mit Bild, Lehrgang im Prüfungen-Modul.
    antwort_ok(adm.post("/api/wiki/pages", json={"title": "Platzhalter-Seite", "content": "Platzhaltertext"}), 201)
    antwort_ok(adm.post("/api/wiki/files", data={"file": (jpeg(), "wiki.jpg")}, headers=H,
                        content_type="multipart/form-data"))
    album = antwort_ok(adm.post("/api/albums", json={"title": "Platzhalter-Spot", "category": "wasser"}),
                       201)["album"]["id"]
    antwort_ok(adm.post(f"/api/albums/{album}/photos", data={"files": [(jpeg(), "spot.jpg")]}, headers=H,
                        content_type="multipart/form-data"), 201)
    antwort_ok(adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Platzhalter-Lehrgang"}), 201)
    return app, k


def pflege_bestand_welt(tmp):
    """pflege_bestand_aufbauen(tmp), schnell kopiert (welt_kopie) – liefert (app, k)."""
    return welt_kopie(pflege_bestand_aufbauen, tmp)


# Bis Dezember 2026 test_material_dev_zuruecksetzen.KIND.
ZURUECKSETZEN_KIND = r"""
import os, sys, time
from app import create_app
app = create_app()
from app.material.services import zuruecksetzen as z
echt = z._leeren
def halt(conn):
    os.write(1, b"BEREIT\n")
    time.sleep(120)
    return echt(conn)
z._leeren = halt
r = app.test_cli_runner().invoke(args=["material", "dev-zuruecksetzen", "--ja-alles-loeschen"])
sys.stdout.write(r.output)
sys.stdout.flush()
sys.exit(r.exit_code)
"""


# Bis Dezember 2026 test_material_dev_zuruecksetzen._kind_abbrechen.
def zuruecksetzen_kind_abbrechen(tmp, signum):
    """Den Befehl in einem eigenen Prozess starten, ihn nach dem Verschieben der Medien (in _leeren) anhalten und ihm
    signum schicken – wie docker compose restart/stop oder ein Deploy während des Laufs (Probe kill.py der Prüfung).
    Liefert (Rückgabewert, Ausgabe)."""
    import select
    import subprocess
    nur_tmp(tmp)
    # -S lässt site weg: Ohne PYTHONPATH fände das Kind in einer venv (.venv) weder Flask noch Pillow.
    env = dict(os.environ, DATA_DIR=tmp, PYTHONPATH=os.pathsep.join(sys.path), **DEV)
    kind = subprocess.Popen([sys.executable, "-S", "-c", ZURUECKSETZEN_KIND], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env=env, cwd=WURZEL)
    try:
        bereit, _, _ = select.select([kind.stdout], [], [], 120)
        assert bereit and kind.stdout.readline().strip() == b"BEREIT", "Kind meldet sich nicht"
        kind.send_signal(signum)
        aus, _ = kind.communicate(timeout=60)
    finally:
        if kind.poll() is None:
            kind.kill()
            kind.wait(timeout=30)
    return kind.returncode, aus.decode("utf-8", "replace")


# Bis Dezember 2026 test_material_bestand_leeren.BEFEHL.
LEEREN_BEFEHL = "dev-bestand-leeren"


# Bis Dezember 2026 test_material_bestand_leeren.SCHALTER.
LEEREN_SCHALTER = "--ja-bestand-loeschen"


# Bis Dezember 2026 test_material_bestand_leeren.aufrufen.
def leeren_aufrufen(app, *schalter):
    nur_tmp(app.config["DATA_DIR"])
    r = app.test_cli_runner().invoke(args=["material", LEEREN_BEFEHL, *schalter])
    if r.exception and not isinstance(r.exception, SystemExit):
        raise r.exception
    return r.output, r.exit_code


# Bis Dezember 2026 test_material_bestand_leeren.sicherungen.
def leeren_sicherungen(app):
    return sorted(n for n in os.listdir(app.config["DATA_DIR"]) if n.startswith("sicherung-"))


# Bis Dezember 2026 test_material_bestand_leeren.datenbank.
def datenbank_inhalt(db_pfad):
    """Jede Zeile jeder Tabelle (ohne Schattentabellen des Volltexts), das ganze Schema und sqlite_sequence."""
    conn = sqlite3.connect(db_pfad)
    try:
        namen = sorted(r[1] for r in conn.execute("PRAGMA main.table_list")
                       if r[2] == "table" and not r[1].startswith("sqlite_"))
        out = {t: conn.execute(f'SELECT * FROM "{t}" ORDER BY rowid').fetchall() for t in namen}
        out["#schema"] = conn.execute("SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY type, name").fetchall()
        out["#sequenz"] = conn.execute("SELECT * FROM sqlite_sequence ORDER BY name").fetchall()
        out["#spalten"] = {t: [r[1] for r in conn.execute(f'PRAGMA table_info("{t}")')] for t in namen}
        out["#volltext"] = conn.execute("SELECT COUNT(*) FROM mat_item_fts").fetchone()[0]
        return out
    finally:
        conn.close()


# Bis Dezember 2026 test_material_bestand_leeren.stand.
def leeren_stand(app):
    return {"db": datenbank_inhalt(app.config["DB_PATH"]),
            "dateien": datei_summen(app.config["DATA_DIR"],
                                    ohne=("stroemis.db", os.path.join("katalog-import", "sperre")))}


# Bis Dezember 2026 test_material_bestand_leeren.bestand_voll.
def leeren_bestand_voll(tmp):
    """pflege_bestand_aufbauen (Katalog mit Bild und Dokument, Gliederung, Artikel, Lebenslauf, Durchgang,
    Bestandsimport, Beispielbestand mit 8 Artikeln, Wiki, Spot, Lehrgang) und dazu: Ordnerfoto, Befundfoto, Prüfanhang,
    Mangelfoto, Produktmeldung mit Ordner und Foto, Rückruf, „Zuletzt besucht“ mit Artikel und Album, ein fremdes Konto
    mit @example.invalid und ein Probelauf-Verzeichnis des Katalogimports. Der Grundbestand ist kopiert
    (pflege_bestand_welt)."""
    app, k = pflege_bestand_welt(tmp)
    w, p = k["wart"], k["pruefer"]
    with app.app_context():
        from app import db
        gid = db.query("SELECT id FROM mat_folder WHERE parent_id IS NULL AND demo = 0", one=True)["id"]
        hms = db.query("SELECT id FROM mat_product WHERE model = 'HMS Beta' AND manufacturer = 'Testwerk'", one=True)["id"]
    lager = ordner(w, gid, "Lager Foto Platzhalter")
    antwort_ok(w.post(f"/api/material/ordner/{lager}/foto", data={"file": (jpeg(), "lager.jpg")}, headers=H,
                      content_type="multipart/form-data"))
    a = neuer_artikel(w, hms, lager, serial_no="PH-FOTO-1")
    pr = antwort_ok(starten(p, a["id"]), 201)["pruefung"]
    antwort_ok(p.post(f"/api/material/pruefungen/{pr['id']}/punkte/{pr['punkte'][0]['id']}/foto", headers=H,
                      content_type="multipart/form-data", data={"file": (jpeg(), "befund.jpg")}))
    antwort_ok(p.post(f"/api/material/pruefungen/{pr['id']}/anhaenge", headers=H, content_type="multipart/form-data",
                      data={"file": [(jpeg(), "scan.jpg")], "art": "foto", "titel": "Platzhalter-Scan"}), 201)
    antwort_ok(k["fuehrung"].post(f"/api/material/artikel/{a['id']}/mangel", headers=H,
                                  content_type="multipart/form-data",
                                  data={"beschreibung": "Platzhalter-Mangel", "fotos": [(jpeg(), "m.jpg")]}), 201)
    antwort_ok(w.post("/api/material/meldungen", headers=H, content_type="multipart/form-data",
                      data={"manufacturer": "Meldewerk", "model": "Platzhalter", "folder_id": str(lager),
                            "fotos": (jpeg(), "etikett.jpg")}), 201)
    antwort_ok(k["katalog"].post(f"/api/material/produkte/{hms}/rueckrufe", headers=H,
                                 json={"title": "Platzhalter-Rückruf", "serials": "", "mail": False}), 201)
    # Eine globale Suche (Protokoll in mat_global_search) – der Materialwart sucht eine Seriennummer außerhalb seines Bereichs.
    antwort_ok(w.post("/api/material/globalsuche", json={"q": "DEMO-NS-4711", "bestaetigt": True}))
    neues_konto(app, "andere@example.invalid", stufe=0)
    with app.app_context():
        from app import db, start
        uid = db.query("SELECT id FROM users WHERE email = 'admin@example.org'", one=True)["id"]
        db.execute("INSERT INTO mat_meta (schluessel, wert) VALUES (?, ?)",
                   (start.ZIELE.format(uid=uid), f'[["material", {a["id"]}, "2026-11-08 10:00:00"], '
                                                 '["karte", 1, "2026-11-08 09:00:00"]]'))
    return app, k


# Bis Dezember 2026 test_material_bestand_leeren._ohne.
def zeilen_ohne(zeilen, spalten, weg):
    """Zeilen ohne die Spalten in weg (Vergleich der Produktmeldungen ohne folder_id)."""
    idx = [i for i, s in enumerate(spalten) if s not in weg]
    return [tuple(z[i] for i in idx) for z in zeilen]


# Bis Dezember 2026 test_material_beispielbestand.KATALOG_TABELLEN.
BEISPIEL_KATALOG_TABELLEN = ("mat_category", "mat_product", "mat_product_document", "mat_form", "mat_checklist_item",
                             "mat_recall", "mat_product_request", "mat_formular", "mat_formular_zuweisung")


# Bis Dezember 2026 test_material_beispielbestand.DEMO_TITEL.
BEISPIEL_DEMO_TITEL = ("DEMO-Prüfformular (Platzhalter) – ", "DEMO – Prüfformular nach Petzl-Prüfbericht")


# Bis Dezember 2026 test_material_beispielbestand.BESTAND_TABELLEN.
BEISPIEL_BESTAND_TABELLEN = ("mat_folder", "mat_item", "mat_inspection", "mat_inspection_result", "mat_round",
                             "mat_round_item", "mat_folder_grant", "mat_audit", "users")


# Bis Dezember 2026 test_material_beispielbestand.EIGENE_DATEIEN.
BEISPIEL_EIGENE_DATEIEN = ("stroemis.db", "media/material/", "pdf/")


# Bis Dezember 2026 test_material_beispielbestand.laufen.
def beispiel_laufen(*schalter, adresse="https://dev.strömis.de", name="stroemis-dev", anpassen=None):
    """Das Skript wie von der Kommandozeile – (Ausgabe, Rückgabewert). adresse: BASE_URL für den Lauf (make_app setzt die
    der Produktion, dort legt das Skript nichts an; None: nicht gesetzt), name: STROEMIS_NAME (die dev-Kennung; None:
    nicht gesetzt). anpassen(modul) darf das Skript vorher ändern – vor dem Laden der Umgebung (es belegt dabei nur
    DATA_DIR vor, das make_app schon gesetzt hat); ein Lauf, der mit KeyboardInterrupt endet, liefert den Rückgabewert
    „unterbrochen“."""
    nur_tmp(os.environ.get("DATA_DIR"))
    alt = {v: os.environ.get(v) for v in ("BASE_URL", "STROEMIS_NAME")}
    for v, wert in (("BASE_URL", adresse), ("STROEMIS_NAME", name)):
        if wert is None:
            os.environ.pop(v, None)
        else:
            os.environ[v] = wert
    puffer, code = io.StringIO(), 0
    try:
        spec = importlib.util.spec_from_file_location("material_beispielbestand_test",
                                                      os.path.join(WURZEL, "scripts", "material_beispielbestand.py"))
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        if anpassen:
            anpassen(modul)
        with contextlib.redirect_stdout(puffer):
            modul.main(list(schalter))
    except SystemExit as exc:
        code = exc.code
    except KeyboardInterrupt:
        code = "unterbrochen"
    finally:
        for v, wert in alt.items():
            if wert is None:
                os.environ.pop(v, None)
            else:
                os.environ[v] = wert
    return puffer.getvalue(), code


# Bis Dezember 2026 test_material_beispielbestand.lauf_merken.
def beispiel_lauf_merken(ablage):
    """Für laufen(anpassen=…): legt die Instanz des Laufs (Beispielbestand) unter ablage["lauf"] ab – für Prüfungen, die
    den Plan brauchen (wer wann ausschied)."""
    def anpassen(modul):
        init = modul.Beispielbestand.__init__

        def merken(self, *a, **kw):
            init(self, *a, **kw)
            ablage["lauf"] = self
        modul.Beispielbestand.__init__ = merken
    return anpassen


# Bis Dezember 2026 test_material_beispielbestand.skript.
def beispiel_skript():
    spec = importlib.util.spec_from_file_location("material_beispielbestand_einzeln",
                                                  os.path.join(WURZEL, "scripts", "material_beispielbestand.py"))
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


# Bis Dezember 2026 test_material_beispielbestand.katalog_stand.
def katalog_stand(app, ohne_demo_formulare=False):
    """Alles, was zum Katalog gehört: jede Zeile jeder Katalogtabelle, der Export im Format 3 (katalog.json ohne
    Zeitstempel, Prüfsummen der Dateien im Archiv) und die Dateien hinter Produktbildern und Dokumenten.
    ohne_demo_formulare: die DEMO-Formulare des Beispielbestands samt Prüfpunkten, Formular im Pool und Zuweisung nicht
    mitzählen – auch nicht im Export (er nimmt aktive Formulare seit dem 04.11.2026 mit, auch DEMO)."""
    with app.app_context():
        from app import db
        from app.material.services import katalog, katalog_export
        tabellen = {t: db.query(f"SELECT * FROM {t} ORDER BY id") for t in BEISPIEL_KATALOG_TABELLEN}
        daten, dateien, _ = katalog_export.sammeln()
        daten.pop("erstellt")
        if ohne_demo_formulare:
            demo = {f["id"] for f in tabellen["mat_form"] if f["demo"] and f["title"].startswith(BEISPIEL_DEMO_TITEL)}
            pool = {f["formular_id"] for f in tabellen["mat_form"] if f["id"] in demo}
            tabellen["mat_form"] = [f for f in tabellen["mat_form"] if f["id"] not in demo]
            tabellen["mat_checklist_item"] = [c for c in tabellen["mat_checklist_item"] if c["form_id"] not in demo]
            tabellen["mat_formular"] = [f for f in tabellen["mat_formular"] if f["id"] not in pool]
            tabellen["mat_formular_zuweisung"] = [z for z in tabellen["mat_formular_zuweisung"]
                                                  if z["formular_id"] not in pool]
            daten["formulare"] = [f for f in daten["formulare"] if not f["titel"].startswith(BEISPIEL_DEMO_TITEL)]
        medien = katalog.medien_dir()
        files = {}
        for p in tabellen["mat_product"]:
            if p["image"]:
                stamm = os.path.splitext(p["image"])[0]
                for art, name in (("orig", p["image"]), ("web", stamm + ".jpg"), ("thumb", stamm + ".jpg")):
                    files[f"{art}/{name}"] = datei_summe(os.path.join(medien, art, name))
        for d in tabellen["mat_product_document"]:
            if d["file_path"]:
                files[f"dok/{d['file_path']}"] = datei_summe(os.path.join(medien, "dok", d["file_path"]))
        return {"tabellen": tabellen, "export": json.dumps(daten, ensure_ascii=False, sort_keys=True),
                "export_dateien": {k: datei_summe(v) for k, v in dateien.items()}, "dateien": files}


# Bis Dezember 2026 test_material_beispielbestand.bestand_stand.
def bestand_stand(app):
    with app.app_context():
        from app import db
        return {t: db.query(f"SELECT * FROM {t} ORDER BY rowid") for t in BEISPIEL_BESTAND_TABELLEN}


# Bis Dezember 2026 test_material_beispielbestand.fremd_stand.
def fremd_stand(app):
    """Alles außerhalb der Materialablage: jede Zeile jeder Tabelle, die nicht mat_* heißt (die Konten extra, ohne
    sqlite_sequence – die zählt auch die Tabellen des Moduls), und jede Datei im Datenordner außer Datenbank, Medien
    und Protokollen des Moduls (mit Prüfsumme)."""
    with app.app_context():
        from flask import current_app

        from app import db
        tabellen = [r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
                    if not r["name"].startswith(("mat_", "sqlite_")) and r["name"] != "users"]
        daten = current_app.config["DATA_DIR"]
        stand = {t: db.query(f"SELECT * FROM {t} ORDER BY rowid") for t in tabellen}
    dateien = {}
    for wurzel, _, namen in os.walk(daten):
        for name in namen:
            rel = os.path.relpath(os.path.join(wurzel, name), daten).replace(os.sep, "/")
            if not rel.startswith(BEISPIEL_EIGENE_DATEIEN):
                dateien[rel] = datei_summe(os.path.join(wurzel, name))
    return {"tabellen": stand, "dateien": dateien}


# Bis Dezember 2026 test_material_beispielbestand.platzhalterkatalog.
def platzhalterkatalog(k):
    """Echte Produkte (ohne DEMO-Kennzeichen, Platzhalter): Gurt Alpha (textil, 10 Jahre, zugewiesenes Formular mit
    Ja/Nein, Zahl ohne Soll und freiem Text), HMS Beta (Metall, Standard der Kategorie), Helm Gamma (ohne Formular). Dazu
    ein Produktbild, ein Dokument als Datei und eins als Link, ein inaktiver Formularentwurf und ein DEMO-Teil."""
    kp = k["katalog"]
    ids = katalog_grund(k["adm"])
    ids["formulare"] = pruef_formulare(kp, ids)
    r = kp.post("/api/material/kategorien", json={"name": "Helme (Test)", "parent_id": ids["psa"],
                                                  "default_material_kind": "sonstiges", "default_interval_months": 12})
    assert r.status_code == 201, r.get_json()
    r = kp.post("/api/material/produkte", json={"category_id": r.json["kategorie"]["id"], "manufacturer": "Testwerk",
                                                "model": "Helm Gamma", "article_no": "HG-3", "material_kind": "sonstiges"})
    assert r.status_code == 201, r.get_json()
    ids["helm"] = r.json["produkt"]["id"]
    r = kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H,
                content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    r = kp.post(f"/api/material/produkte/{ids['hms']}/dokumente", headers=H, content_type="multipart/form-data",
                data={"file": (io.BytesIO(PDF + b"%test"), "anleitung.pdf"), "kind": "gebrauchsanleitung",
                      "title": "Anleitung HMS Beta (Test)", "valid_from": "2024-01-01"})
    assert r.status_code == 201, r.get_json()
    r = kp.post(f"/api/material/kategorien/{ids['gurte']}/dokumente",
                json={"kind": "pflegehinweis", "title": "Pflege (Test)", "url": "https://hersteller.example/pflege"})
    assert r.status_code == 201, r.get_json()
    r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["karabiner"], "titel": "HMS Beta (Entwurf)",
                                                      "punkte": [{"text": "Testpunkt Entwurf", "art": "yesno", "soll": "ja"}]})
    assert r.status_code == 201, r.get_json()
    # DEMO-Teil über die Dienste (der Katalogimport übernimmt seit dem 04.11.2026 kein DEMO-Kennzeichen mehr).
    with k["adm"].application.test_request_context():
        from flask import g

        from app.material.services import katalog
        g.mat_akteur = "Test"
        baum = katalog.kategorie_anlegen({"name": "DEMO Testbaum", "default_material_kind": "metall_hardware",
                                          "default_interval_months": 12}, demo=True)
        ids["demo"] = katalog.produkt_anlegen({"category_id": baum, "manufacturer": "DEMO-Testwerk", "model": "DEMO Teil",
                                               "article_no": "DEMO-T-1", "material_kind": "metall_hardware"}, demo=True)
        pf, vid = katalog.pool_anlegen({"kategorie_id": baum, "titel": "DEMO-Formular", "punkte": [
            {"text": "DEMO-Prüfpunkt", "art": "yesno", "soll": "ja"}]}, demo=True)
        katalog.formular_aktivieren(vid)
        katalog.zuweisung_setzen(pf, {"kategorien": [baum]})
    return ids


# Bis Dezember 2026 test_material_beispielbestand.protokoll_text.
def protokoll_text(app, rel):
    with app.app_context():
        from flask import current_app
        return _flach(" ".join(pdf_seiten(os.path.join(current_app.config["DATA_DIR"], rel))))


# Bis Dezember 2026 test_material_beispielbestand.antworten.
def beispiel_antworten(*liste):
    """Ersatz für input() im Skript: liefert die Antworten der Reihe nach (eine Ausnahmeklasse wird geworfen) und merkt
    sich die Fragen."""
    fragen, rest = [], list(liste)

    def eingabe(frage=""):
        fragen.append(frage)
        a = rest.pop(0)
        if isinstance(a, type) and issubclass(a, BaseException):
            raise a
        return a
    return eingabe, fragen


# Bis Dezember 2026 test_material_beispielbestand.am_terminal.
def beispiel_am_terminal(*liste, vorgabe=None, ablage=None):
    """Für laufen(anpassen=…): als säße jemand am Terminal und tippte liste (ohne liste: kein Terminal); vorgabe ersetzt
    die Vorgabe der Artikelzahl, ablage merkt sich den Lauf (lauf_merken) und die Fragen (ablage["fragen"])."""
    ablage = {} if ablage is None else ablage
    merken = beispiel_lauf_merken(ablage)

    def anpassen(modul):
        merken(modul)
        if vorgabe:
            modul.VORGABE_ARTIKEL = vorgabe
        if liste:
            modul.interaktiv = lambda: True
            modul.input, ablage["fragen"] = beispiel_antworten(*liste)
        else:
            modul.interaktiv = lambda: False
            modul.input, ablage["fragen"] = beispiel_antworten()
    return anpassen


# Bis Dezember 2026 test_material_beispielbestand.erstbestand.
def beispiel_erstbestand(app):
    """Zahl der Artikel des Beispielbestands ohne Nachkäufe (Seriennummer „DEMO-…“ ohne -E/-N am Ende)."""
    with app.app_context():
        from app import db
        return len([i for i in db.query("SELECT serial_no FROM mat_item WHERE serial_no LIKE 'DEMO-%'")
                    if not re.search(r"-[EN]$", i["serial_no"])])


# Bis Dezember 2026 test_material_aufraeumen._spalten.
def spalten_von(conn, tabelle):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({tabelle})")]


# Bis Dezember 2026 test_material_aufraeumen._schema.
def schema_alle(pfad):
    conn = sqlite3.connect(pfad)
    try:
        return {(r[0], r[1]): " ".join((r[2] or "").split()) for r in conn.execute(
            "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
    finally:
        conn.close()


# Bis Dezember 2026 test_material_aufraeumen._tabellen.
def tabellen_von(conn):
    return [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
                                       "ORDER BY name")]


# Bis Dezember 2026 test_material_aufraeumen._hash.
def tabelle_summe(conn, tabelle, spalten):
    """Prüfsumme über alle Zeilen einer Tabelle (Kennung und die genannten Spalten)."""
    liste = ", ".join(f'"{s}"' for s in spalten)
    try:
        zeilen_ = conn.execute(f"SELECT rowid, {liste} FROM {tabelle} ORDER BY rowid").fetchall()
    except sqlite3.OperationalError:                     # ohne rowid (WITHOUT ROWID, manche virtuellen Tabellen)
        zeilen_ = sorted(conn.execute(f"SELECT {liste} FROM {tabelle}").fetchall(), key=repr)
    return hashlib.sha256(repr(zeilen_).encode()).hexdigest(), len(zeilen_)


# Bis Dezember 2026 test_material_aufraeumen._bestand.
def tabellen_summen(conn, spalten_je_tabelle):
    """Prüfsumme und Zeilenzahl je Tabelle; mat_meta ohne die Schemaversion (sie zählt der Schritt hoch)."""
    out = {t: tabelle_summe(conn, t, s) for t, s in spalten_je_tabelle.items() if t != "mat_meta"}
    out["mat_meta"] = conn.execute("SELECT schluessel, wert FROM mat_meta WHERE schluessel <> 'schema_version' "
                                   "ORDER BY schluessel").fetchall()
    return out


# Bis Dezember 2026 test_material_aufraeumen.ohne_mails.
@contextmanager
def ohne_mails():
    """Mails von Antrag, Mangel und Meldung abfangen (verworfen) – echte Mails gehen ohnehin nie hinaus."""
    from app.material.services import antrag, mangel, meldung
    alt = [mails_abfangen(d, lambda an, betreff, text: True) for d in (antrag, mangel, meldung)]
    try:
        yield
    finally:
        for a in reversed(alt):
            mails_zurueck(a)


# Bis Dezember 2026 test_material_aufraeumen.startprotokoll.
@contextmanager
def startprotokoll():
    """Die Warnungen der Migration (models._NACH_DEM_FESTSCHREIBEN) mitschreiben."""
    out = []
    h = logging.Handler()
    h.emit = lambda r: out.append(r.getMessage())
    log = logging.getLogger("app.material.models")
    log.addHandler(h)
    try:
        yield out
    finally:
        log.removeHandler(h)


# Bis Dezember 2026 test_material_aufraeumen._altbestand.
def aufraeumen_altbestand(tmp):
    """Auf Stand 36: Katalog, Gliederung mit Lager, Artikel A (festgeschrieben geprüft, mit Protokoll), B und C, eine
    Wiki-Seite, eine Produktmeldung, ein offener Antrag an A, eine Mangelmeldung an C. Danach Werte in allen elf
    Spalten, die Schritt 37 entfernt – an B (nicht geprüft) und am Formular, wie sie ein älterer Stand hinterließ;
    parent_item_id unter Umgehung des Wächters aus Schritt 26 (sonst gäbe es keinen Wert zu verlieren), mat_katalog wie
    die Zeile, die db.MIGRATIONS bis Schritt 37 anlegte."""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    formulare = pruef_formulare(k["katalog"], ids)
    gid, _ = gliederung(k["wart"])
    a = neuer_artikel(k["wart"], ids["hms"], gid, serial_no="AUF-0001")["id"]
    b = neuer_artikel(k["wart"], ids["hms"], gid, serial_no="AUF-0002")["id"]
    c = neuer_artikel(k["wart"], ids["hms"], gid, serial_no="AUF-0003")["id"]
    r = starten(k["pruefer"], a)
    assert r.status_code == 201, r.get_json()
    pid = r.json["pruefung"]["id"]
    r = festschreiben(k["pruefer"], pid, ergebnis="einsatzbereit")
    assert r.status_code == 200, r.get_json()
    seite = k["adm"].post("/api/wiki/pages", json={"title": "Platzhalter Seite", "content": "Platzhalter"})
    assert seite.status_code == 201, seite.get_json()
    seite = seite.json["page"]["id"]
    r = k["wart"].post(f"{API}/meldungen", json={"manufacturer": "Testwerk", "model": "Platzhalter gemeldet",
                                                  "folder_id": gid})
    assert r.status_code == 201, r.get_json()
    mid = r.json["meldung"]["id"]
    r = k["wart"].post(f"{API}/artikel/{a}/antrag", headers=H, json={"serial_no": "AUF-0001-NEU",
                                                                      "begruendung": "Platzhalter Begründung"})
    assert r.status_code == 201, r.get_json()
    r = k["fuehrung"].post(f"{API}/artikel/{c}/mangel", headers=H, content_type="multipart/form-data",
                           data={"beschreibung": "Platzhalter Mangel", "fotos": [(jpeg(), "m.jpg")]})
    assert r.status_code == 201, r.get_json()
    # Werte in den Spalten, die Schritt 37 entfernt.
    sql(app, "UPDATE mat_form SET wiki_page_id = ? WHERE id = ?", (seite, formulare["karabiner"]))
    sql(app, "UPDATE mat_product SET wiki_page_id = ? WHERE id = ?", (seite, ids["hms"]))
    sql(app, "UPDATE mat_folder SET owner_user_id = ? WHERE id = ?", (k["wart_id"], gid))
    sql(app, "DROP TRIGGER mat_item_kein_teil_aendern")
    sql(app, "UPDATE mat_item SET parent_item_id = ?, lock_cause = 'eigen', set_lock_origin = 'teil', set_pruefen = 1 "
             "WHERE id = ?", (c, b))
    sql(app, "UPDATE mat_product_request SET is_set = 1, set_teile = 'Platzhalter Teil 1' WHERE id = ?", (mid,))
    sql(app, "UPDATE mat_checklist_item SET is_critical = 1 WHERE form_id = ?", (formulare["karabiner"],))
    sql(app, "ALTER TABLE users ADD COLUMN mat_katalog INTEGER NOT NULL DEFAULT 0")
    sql(app, "UPDATE users SET mat_katalog = 1 WHERE id = ?", (k["katalog_id"],))
    punkte = zeilen(app, "SELECT COUNT(*) AS n FROM mat_checklist_item WHERE form_id = ?", (formulare["karabiner"],))[0]["n"]
    return SimpleNamespace(app=app, k=k, ids=ids, gid=gid, a=a, b=b, c=c, pid=pid, seite=seite, mid=mid, punkte=punkte)


# --- Welten der Browserprüfungen anderer Module über die Übungsumgebung (einfuehrung_browser.Umgebung) ------------------------
# Bis Dezember 2026 in test_material_plan_p2.py (grundbestand) und test_plan_p4_material.py (aufbauen); die Dateien sind mit
# dem Umbau „oberflaeche“ (Teil A2) fort, test_plan_p3_ziele.py und test_plan_p5_polish.py bauen ihre Welt von hier.

def plan_grundbestand(u):
    """Drei Artikel (neu, Eingangsprüfung) in der Übungsgliederung, ein Unterordner mit langem Namen. Liefert die
    Kennung der Gliederung."""
    ids = katalog_grund(u.adm)
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter-Strömungsrettungsgruppe Nord", "kind": "standort", "parent_id": gid})
    assert r.status_code == 201, r.get_json()
    for n in range(3):
        neuer_artikel(u.adm, ids["hms"], gid, serial_no=f"PLATZHALTER-{n}")
    return gid


def plan_aufbau(u):
    """Katalog mit Varianten, Prüfformular, die Übungsgliederung mit Unterordner und Artikeln; der Prüfer liest und prüft
    dort. Liefert die Kennungen des Katalogs, dazu HG-1, HG-2, version und gid."""
    ids = katalog_grund(u.adm)
    for modell, beschr, nr in (("HMS Gamma | Platzhalter-Variante", "", "HG-1"), ("HMS Gamma", "Platzhalter-Bemerkung", "HG-2")):
        r = u.adm.post(f"{API}/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk", "model": modell,
                                               "description": beschr, "article_no": nr, "material_kind": "metall_hardware",
                                               "interval_months": 12})
        assert r.status_code == 201, r.get_json()
        ids[nr] = r.json["produkt"]["id"]
    _, ids["version"] = pool_neu(u.adm, ids["karabiner"], "Platzhalter Formular")
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter-Unterordner", "kind": "standort", "parent_id": gid})
    assert r.status_code == 201, r.get_json()
    unter = r.json["ordner"]["id"]
    for n in range(3):
        neuer_artikel(u.adm, ids["hms"], gid, serial_no=f"PLATZHALTER-{n}")
    neuer_artikel(u.adm, ids["HG-1"], unter, serial_no="PLATZHALTER-U")
    for recht in ("lesen", "pruefen"):
        u.sql("INSERT INTO mat_folder_grant (folder_id, user_id, permission, valid_until, granted_by, created_at) "
              "VALUES (?, ?, ?, NULL, 1, datetime('now'))", (gid, u.ids["pruefer"], recht))
    ids["gid"] = gid
    return ids


# --- Rollenwechsel im Browser (Entscheidung 16) ---------------------------------------------------------------------------
# Aus test_mat_antrag_browser.py und test_mat_bestand_browser.py hierher (beide führen es unter dem alten Namen weiter).

def _schreibende_fertig(b, frist=5):
    """Warten, bis keine schreibende Anfrage (POST, PUT, …) der vorigen Seite mehr unterwegs ist – ihre Antwort setzte
    unter Last das alte Sitzungs-Cookie erst nach dem neuen (rot am 09.12.2026: Ordner als Mitglied statt als
    Materialwart, 404). sendBeacon zeigt CDP nicht an; das schaltet als() vorher ab."""
    ende = time.monotonic() + frist
    while True:
        b._lesen(0.05)
        offen = set()
        for e in b.ereignisse[-3000:]:
            m, p = e["method"], e["params"]
            if m == "Network.requestWillBeSent" and p.get("request", {}).get("method", "GET") != "GET":
                offen.add(p.get("requestId"))
            elif m in ("Network.loadingFinished", "Network.loadingFailed"):
                offen.discard(p.get("requestId"))
        if not offen or time.monotonic() > ende:
            return not offen


def als(u, s, rolle):
    """Dieselbe Seite unter einem anderen Konto (Cookie) – kein zweites Chromium. rolle: eine Rolle der Umgebung oder die
    Adresse eines Kontos mit dem Passwort der Umgebung (konto_mit_namen)."""
    from einfuehrung_browser import PASSWORT, mail, treiber
    # Erst eine leere Seite: Flask erneuert das Sitzungs-Cookie mit jeder Antwort (PERMANENT_SESSION_LIFETIME) – eine späte
    # Antwort der vorigen Seite setzte sonst das alte Konto zurück (unter Last rot am 09.12.2026: Prüfseite als
    # Material-Verwaltung statt als Prüfer).
    # Die Strömipedia meldet beim Verlassen die Anwesenheit per sendBeacon ab; dessen Antwort kam unter Last nach dem neuen
    # Cookie und setzte das alte Konto zurück. Die Abmeldung braucht der Wechsel nicht (sie verfällt von selbst) – aus.
    try:
        s.b.js("(() => { try { Object.defineProperty(navigator, 'sendBeacon', { value: () => true, configurable: true }); }"
               " catch (e) {} return true; })()")
    except RuntimeError:
        pass
    s.b.oeffnen("about:blank", warten=0)
    _schreibende_fertig(s.b)
    if rolle == "admin":
        s.b.cookie("session", treiber().anmelden(u.basis, "admin@example.org", "geheim123"))
    else:                                       # eine Rolle der Umgebung oder die Adresse eines eigenen Kontos
        s.b.cookie("session", treiber().anmelden(u.basis, rolle if "@" in rolle else mail(rolle), PASSWORT))


# --- Übung der Materialablage (Einführung): Katalog mit Platzhaltern, Durchlauf, Seitenzustand ----------------------------
# Bis Dezember 2026 in test_einfuehrung_katalog.py (katalog_platzhalter, einf) und test_einfuehrung_material.py
# (pruefsumme, durchlauf); die Dateien sind mit dem Umbau „oberflaeche“ (Teil B) fort. Genutzt von test_mat_oberflaeche.py,
# test_mat_oberflaeche_uebung_browser.py und test_mat_formular_gruppen_browser.py.

def katalog_platzhalter(app):
    """Ein kleiner Katalog mit Platzhaltern für die Auswahl der Übung (app/einfuehrung.py katalog_material): Kategorien
    „Platzhalter-Ausrüstung“ mit „Gurte“, „Seile“, „Karabiner“ (kein „Helme“; Prüfintervall 6 Monate als Vorgabe); je
    Rolle Produkte, die gewählt werden sollen bzw. nicht (DEMO, Rückruf, ohne Formular, mit DEMO-Formular, ohne Bild).
    Formulare (Pool, Schritt 38): Standard für Gurte (mit Absatz, optionalem Punkt, Zahl- und Fotopunkt), einem Seil
    zugewiesen, einem anderen ein DEMO-Formular, Standard für Karabiner. Liefert die Kennungen."""
    from werkzeug.datastructures import FileStorage
    with app.test_request_context():
        from app import db
        from app.material.services import katalog
        k = {}
        wurzel = katalog.kategorie_anlegen({"name": "Platzhalter-Ausrüstung"})
        for name in ("Gurte", "Seile", "Karabiner"):
            k[name] = katalog.kategorie_anlegen({"name": name, "parent_id": wurzel, "default_interval_months": 6})

        def produkt(name, kat, art, bild=False, demo=False, **mehr):
            d = dict({"category_id": k[kat], "manufacturer": "Platzhalter", "model": name, "material_kind": art,
                      "norm": "Platzhalter-Norm"}, **mehr)
            if art == "textil":
                d.setdefault("lifetime_years", 10)
            pid = katalog.produkt_anlegen(d, demo=demo)
            if bild:
                katalog.produkt_bild_setzen(pid, FileStorage(stream=jpeg(), filename=f"{pid}.jpg", content_type="image/jpeg"))
            return pid

        def formular(ziel, titel, punkte, demo=False):
            if "kategorie_id" in ziel:
                kid, wem = ziel["kategorie_id"], {"kategorien": [ziel["kategorie_id"]]}
            else:
                kid, wem = katalog.produkt(ziel["produkt_id"])["category_id"], {"produkte": [ziel["produkt_id"]]}
            pf, fid = katalog.pool_anlegen({"kategorie_id": kid, "titel": titel, "punkte": punkte}, demo=demo)
            katalog.formular_aktivieren(fid)
            katalog.zuweisung_setzen(pf, wem)
            return fid

        ids = {
            "gurt_ohne_bild": produkt("Gurt ohne Bild", "Gurte", "textil"),
            "gurt_demo": produkt("Gurt DEMO", "Gurte", "textil", bild=True, demo=True),
            "gurt_rueckruf": produkt("Gurt Rückruf", "Gurte", "textil", bild=True),
            "gurt": produkt("Gurt mit Bild", "Gurte", "textil", bild=True, article_no="PH-1", description="Platzhalter",
                            interval_months=12),
            "gurt_metall": produkt("Gurt Metall", "Gurte", "metall_hardware", bild=True),
            "seil_ohne_formular": produkt("Seil ohne Formular", "Seile", "textil", bild=True),
            "seil": produkt("Seil mit Formular", "Seile", "textil"),
            # Ohne Bild und nach „Seil mit Formular“ angelegt: gewählt nur, wenn jenes kein Formular mehr hat – sein
            # DEMO-Formular zählt seit dem Formular-Pool wie ein echtes.
            "seil_demo_formular": produkt("Seil DEMO-Formular", "Seile", "textil"),
            "karabiner": produkt("Karabiner", "Karabiner", "metall_hardware", bild=True),
        }
        db.execute("INSERT INTO mat_recall (product_id, title, created_at) VALUES (?, 'Platzhalter-Rückruf', ?)",
                   (ids["gurt_rueckruf"], db.now()))
        db.execute("INSERT INTO mat_product_document (product_id, kind, title, url, valid_from, uploaded_at) "
                   "VALUES (?, 'gebrauchsanleitung', 'Platzhalter-Anleitung', 'https://example.invalid/a', '2026-01-01', ?)",
                   (ids["gurt"], db.now()))
        ids["form_gurte"] = formular({"kategorie_id": k["Gurte"]}, "Platzhalter Gurte", [
            {"gruppe": "Platzhalter A", "text": "Platzhalter Ja/Nein\nmit Absatz", "art": "yesno", "soll": "nein"},
            {"gruppe": "Platzhalter A", "text": "Platzhalter optional", "art": "text", "pflicht": False},
            {"gruppe": "Platzhalter B", "text": "Platzhalter Zahl", "art": "number"},
            {"gruppe": "Platzhalter B", "text": "Platzhalter Foto", "art": "photo"}])
        ids["form_seil"] = formular({"produkt_id": ids["seil"]}, "Platzhalter Seil", [
            {"text": "Platzhalter Text", "art": "text"}, {"text": "Platzhalter Datum", "art": "date"},
            {"text": "Platzhalter Unterschrift", "art": "signature"}])
        formular({"produkt_id": ids["seil_demo_formular"]}, "Platzhalter DEMO", [{"text": "x", "art": "yesno", "soll": "ja"}],
                 demo=True)
        ids["form_karabiner"] = formular({"kategorie_id": k["Karabiner"]}, "Platzhalter Karabiner", [
            {"text": "Platzhalter Verschluss", "art": "yesno", "soll": "ja"}])
        ids["kategorien"] = k
    return ids


def einfuehrung_von(c, pfad, **kw):
    """STROEMIS.einfuehrung einer Seite (None, wenn die Seite keine Einführung kennt), dazu Antwort und HTML."""
    r = c.get(pfad, **kw)
    html = r.get_data(as_text=True)
    m = re.search(r"einfuehrung: (.*?), kontakt: ", html)
    assert m, (pfad, r.status_code, html[:300])
    return json.loads(m.group(1)), r, html


def material_anleitung(adm):
    """Die Anleitung „Materialablage“ in der Strömipedia, für alle Angemeldeten freigegeben – ohne sie gibt es kein
    Willkommen der Materialablage (und im Abschluss der Übung keinen Anleitungslink). Inhalt: Platzhalter."""
    r = adm.post("/api/wiki/pages", json={"title": "Materialablage", "content": "Platzhalter für die Übung."})
    assert r.status_code == 201, r.get_json()
    assert adm.put(f"/api/wiki/pages/{r.json['page']['id']}/share", json={"is_public": True}).status_code == 200
    return r.json["page"]["id"]


def uebung_pruefsumme(u):
    """Prüfsumme der Datenbank einer einfuehrung_browser.Umgebung ohne die Merker der Einführung (die schreibt die Übung
    mit Absicht)."""
    with u.app.app_context():
        from app import db
        zeilen_ = [z for z in db.get_db().iterdump() if "einfuehrung:" not in z]
    return hashlib.sha256("\n".join(zeilen_).encode()).hexdigest()


def uebung_durchlauf(u, teil, breite, hoehe, touch, probe=None):
    """Ein Teil der Übung der Materialablage bis „Geschafft“ (einfuehrung_browser.Seite.durchlauf) in einem eigenen
    Chromium, mit leerem Merker. Befunde als Sätze, dazu: Die Datenbank hat sich verändert. Liefert (Befunde, Sekunden).
    probe(seite, zustand) läuft an jedem Schritt (Bilder, Texte der Seite)."""
    from einfuehrung_browser import KONTO_JE_TEIL, Seite
    rolle = KONTO_JE_TEIL[("material", teil)]
    u.merker_leeren(rolle)
    s = Seite(u, rolle, breite, hoehe, touch)
    u.seiten.append(s)
    try:
        vorher = uebung_pruefsumme(u)
        los = time.time()
        befunde = s.durchlauf("material", teil, foto=probe)
        dauer = time.time() - los
        if uebung_pruefsumme(u) != vorher:
            befunde.append("Die Datenbank hat sich in der Übung verändert.")
        return befunde, dauer
    finally:
        s.schliessen()
