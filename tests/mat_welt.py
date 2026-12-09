"""Gemeinsame Welt der Materialtests – selbst kein Test (kein „test_“ im Namen, scripts/tests.py startet sie nicht).

Kleine Bausteine statt eines eigenen Aufbaus je Testdatei (Plan „Tests der Materialablage nach Funktion umbauen“,
Grundsatz 2). Die Grundbausteine standen bis Dezember 2026 in test_material.py, test_material_trennung.py,
test_material_ueberblick.py, test_material_set_rueckbau.py und test_material_bericht.py; die importieren sie von hier und
reichen sie weiter, damit ältere Testdateien unverändert laufen.

    app, k = umgebung(tmp)              # Admin plus je Rolle ein Konto (k["wart"], k["pruefer"], k["fuehrung"] …)
    t = welt(tmp)                       # dazu Katalog, Prüfformulare und eine Gliederung mit den Standardfreigaben
    fid = ordner(t.w, t.gid, "Lager")   # Ordner, Artikel, Durchgang, Prüfung – je ein Aufruf
    iid = neuer_artikel(t.w, t.ids["hms"], fid)["id"]
    rid = durchgang(t.w, fid, "Platzhalter")
    pid = pruefung_festschreiben(t.p, iid, rid)

Alle Namen, Hersteller, Nummern und Prüfpunkte sind erfunden und nur für den Test da."""
import io
import os
import sqlite3
import sys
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
# Lebensdauer (Grenze „hersteller“). Die Rechnung mit den Startwerten prüft test_material_lebensdauer.py.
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
    test_material_ueberblick, das Original bleibt (dort importieren ihn andere Dateien)."""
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
    """Ersetzt services.datetime: heute() und jetzt() rechnen dann mit dieser Uhr (Muster aus test_material_erinnerung).
    db.now() (UTC-Zeitstempel der Zeilen) bleibt die echte Uhr – Zeitstempel des Vorjahrs setzt der Aufbau direkt."""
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
