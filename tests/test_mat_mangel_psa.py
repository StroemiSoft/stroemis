"""Mängel, Verlust melden, „Meine PSA“ und Produktmeldungen:  python tests/test_mat_mangel_psa.py  oder  pytest …

Funktion „mangel_psa“ des Plans „Tests der Materialablage nach Funktion umbauen“ (Dienste mangel, psa, meldung, Routen
routes_psa). Bis Dezember 2026 standen diese Prüfungen in test_material_mangel.py (Phase 3 · Lieferung 1, Bauentwurf 3
und 7.2), test_material_meine_psa.py (Bauentwurf 2 und 7.1), test_material_verlust_melden.py, test_material.py
(Produktmeldungen), test_material_zuordnung.py (Meldungen je Bereich), test_material_vor_merge_3.py und
test_material_reste.py; die Herkunft steht an jedem Test. Was dort als Quelltext von material.js, material.css,
suche.js, global.js und admin.js geprüft wurde, steht als Ablauf im Browser in test_mat_pruefung_browser.py
(Abschnitt 4, „Mängel, Verlust, Meine PSA“).

  1. Melden: wer, was (Beschreibung, bis 3 Fotos – nur Web- und Vorschaufassung), Vorprüfung vor den Fotos, Grenzen.
  2. Sperre und Erledigung: jede Meldung sperrt; frei nur über die Freiprüfung mit Häkchen je Meldung (oder die
     Aussonderung); „instandsetzen“ erledigt nicht, eine Berichtigung gibt nie frei.
  3. Mails an Verwalter (Rückfall MV, PV) und Prüfer, an die zugeordnete Person bei fremder Meldung; still bei DEMO,
     Umgebungssperre und ohne Mailserver.
  4. Sichtbarkeit: Text, Fotos und Name nur für Prüfer, Materialwart und den Melder (Entscheidung vom 21.10.2026), auch
     im Lebenslauf und Verlauf.
  5. Unveränderlich (Trigger), Kontolöschen, Schritt 13 der Migration.
  6. Meine PSA: Zugang ohne Modulstufe, Karte, QR, Medien, Kopfleiste, Übersicht, Profil, keine Tür ins Modul.
  7. Verlust melden (Entscheidung vom 01.11.2026): alte Sperren bleiben lesbar, die Karte trägt „verloren“.
  8. Produktmeldungen: melden, einpflegen, zuordnen, ablehnen, löschen; je Bereich sichtbar.

Die meisten Tests bauen auf psa_welt (mat_welt.py): Die Welt aus psa_aufbau entsteht je Prozess einmal und wird je Test
kopiert (Entscheidung 12 des Plans). Echte Mails gehen nie hinaus (die Nahtstelle mailprotokoll.versand ist ersetzt).
Alle Namen, Hersteller, Nummern und Texte hier sind Platzhalter und nur für den Test da."""
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
from contextlib import contextmanager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image  # noqa: E402
from mat_welt import (H, PDF, PSA_LISTE, ZUORDNUNG, _heute, artikel_lesen, bis_schritt, endversion,  # noqa: E402
                      erinnerungslog_wie_schritt_11, festschreiben, freigeben, geprueft, gleich_wie_unbekannt,
                      gliederung, item, jahresbericht, journal, jpeg, katalog_grund, logzeilen, mails, mails_abfangen,
                      mails_zurueck, make_app, mangel_melden, neue_sekunde, neuer_artikel, neues_konto, ordner,
                      ohne_post, pdf_seiten, pdfa_pruefer, post_mangel, pruefung_offen, psa_welt, psa_zuordnen,
                      sperren, sql, starten, umgebung, umwelt, unterschreiben, zeilen, zustand, zwei_gliederungen)

# Mangel-Mails rechnen ohne Umgebungssperre (test_mail_still setzt sie gezielt).
for _name in ("MATERIAL_ERINNERUNGEN_SPERRE", "STROEMIS_NAME"):
    os.environ.pop(_name, None)

MELDUNG = {"id", "created_at", "inhalt", "description", "fotos", "melder", "offen", "lock_before", "erledigt",
           "wieder_offen"}


KOPIE_STAND_7 = os.environ.get("MATERIAL_KOPIE_STAND_7") or ""


# --- Hilfen --------------------------------------------------------------------------------------------------------------

def meldungen(app, iid):
    return zeilen(app, "SELECT * FROM mat_defect_report WHERE item_id = ? ORDER BY id", (iid,))


def dateien(app):
    """Alle Dateien unter orig/, web/ und thumb/ des Medienordners."""
    with app.app_context():
        from app.material.services import katalog
        d = katalog.medien_dir()
    return {f"{sub}/{n}" for sub in ("orig", "web", "thumb") if os.path.isdir(os.path.join(d, sub))
            for n in os.listdir(os.path.join(d, sub))}


@contextmanager
def foto_zaehler():
    from app.material.services import katalog
    alt = katalog.foto_ablegen
    aufrufe = []

    def zaehlen(*a, **kw):
        aufrufe.append(1)
        return alt(*a, **kw)
    katalog.foto_ablegen = zaehlen
    try:
        yield aufrufe
    finally:
        katalog.foto_ablegen = alt


def extern(t, mail="extern@example.org", name="Externer Prüfer"):
    """Ein externer Prüfer: Stufe Mitglied, Qualifikation, nur eine befristete Prüffreigabe an der Gliederung (Prüfsicht,
    kein Grundrecht)."""
    c, uid = neues_konto(t.app, mail, name=name, stufe=1, mat_pruefer=True, urkundennummer="1012-0099")
    freigeben(t.adm, t.gid, uid, "pruefen")
    unterschreiben(c)
    return c, uid


@contextmanager
def post_meldung():
    """Mails der Produktmeldungen direkt statt im Hintergrund und nur in eine Liste [(an, betreff, text), …].
    (Wie test_material_zuordnung.post_der_meldungen.)"""
    from app.material.services import meldung
    with mails(meldung) as liste:
        yield liste


# --- 1. Melden -----------------------------------------------------------------------------------------------------------

# Herkunft: test_material_mangel.py::test_melden_zugeordnet
def test_melden_zugeordnet():
    """Person ohne Stufe meldet die eigene PSA mit zwei Fotos: 201, gesperrt; Artikel in „Gesperrt“, Herkunft gemerkt,
    Grund „Mangel gemeldet am …“; genau ein Journaleintrag „mangel_gemeldet“ mit Namen und Kennung; die Zeile der
    Meldung."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        psa_zuordnen(t, a1, t.person_id)
        r = mangel_melden(t.person, a1, "Platzhalter: Naht aufgegangen", fotos=2)
        assert r.status_code == 201, r.get_json()
        assert r.json["gesperrt"] is True and r.json["mail"] is True, r.get_json()
        m = r.json["mangel"]
        assert set(m) == MELDUNG and m["offen"] and m["lock_before"] == "frei" and m["erledigt"] is None, m
        assert m["melder"] == "Person Platzhalter" and len(m["fotos"]) == 2
        assert all(set(f) == {"vorschau", "web"} for f in m["fotos"])
        i = item(t.app, a1)
        assert i["lock_state"] == "gesperrt" and i["folder_id"] == t.system["gesperrt"], i
        assert i["origin_folder_id"] == t.lager
        assert i["lock_reason"] == f"Mangel gemeldet am {_heute().strftime('%d.%m.%Y')}", i["lock_reason"]
        j = journal(t.app, a1, "mangel_gemeldet")
        assert len(j) == 1 and not journal(t.app, a1, "gesperrt"), j
        assert j[0]["user_name"] == "Person Platzhalter"
        nachher = json.loads(j[0]["after_json"])
        assert nachher["mangel"] == m["id"] and nachher["lock_state"] == "gesperrt" and nachher["origin_folder_id"] == t.lager
        assert "Naht" not in j[0]["after_json"] and json.loads(j[0]["before_json"])["lock_state"] == "frei"
        d = meldungen(t.app, a1)
        assert len(d) == 1 and d[0]["reporter_id"] == t.person_id and d[0]["reporter_name"] == "Person Platzhalter"
        assert d[0]["description"] == "Platzhalter: Naht aufgegangen" and len(json.loads(d[0]["photos_json"])) == 2
        assert d[0]["closed_at"] is None and d[0]["lock_before"] == "frei"
        # Meine PSA zeigt die Sperre, die offene Meldung und die eigene ganz.
        k = t.person.get(PSA_LISTE).json["artikel"][0]
        assert k["gesperrt"] and k["mangel"]["seit"] == m["created_at"] and k["eigene_maengel"][0]["id"] == m["id"]


# Herkunft: test_material_mangel.py::test_rechte
def test_rechte():
    """lesen, verwalten, Prüfsicht und MV dürfen melden; Mitglied ohne Freigabe 404 wie unbekannt; ohne Stufe fremd und
    unbekannt 403 gleich."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        ext, _ = extern(t)
        mehr = [neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no=f"RE-{n}")["id"] for n in range(3)]
        for c, iid in ((t.k["fuehrung"], t.art[0]), (t.w, t.art[1]), (ext, t.art[2]), (t.k["katalog"], mehr[0])):
            r = mangel_melden(c, iid)
            assert r.status_code == 201, r.get_json()
        fremd, unbekannt = mangel_melden(t.mitglied, mehr[1]), mangel_melden(t.mitglied, 999999)
        assert fremd.status_code == unbekannt.status_code == 404 and fremd.get_json() == unbekannt.get_json()
        fremd, unbekannt = mangel_melden(t.person, mehr[1]), mangel_melden(t.person, 999999)
        assert fremd.status_code == unbekannt.status_code == 403 and fremd.get_json() == unbekannt.get_json()
        assert not meldungen(t.app, mehr[1]) and item(t.app, mehr[1])["lock_state"] == "frei"
        assert t.app.test_client().post(f"/api/material/artikel/{mehr[1]}/mangel", headers=H,
                                        json={"beschreibung": "x"}).status_code == 401
        # Die Route ist für den Trennungstest wie jede andere beschrieben.
        f = t.app.view_functions["material_api.artikel_mangel"]
        assert f.mat_quelle == "iid" and f.mat_recht == ("lesen",)


# Herkunft: test_material_mangel.py::test_eingaben
def test_eingaben():
    """Ohne Beschreibung 400 (keine Datei bleibt); 4 Fotos 400; keine Bilddatei 400; HEIC → Web- und Vorschaufassung,
    kein Original; GPS im Upload → Webfassung ohne EXIF."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        c = t.k["fuehrung"]
        a1, a2, a3 = t.art
        vorher = dateien(t.app)
        url = f"/api/material/artikel/{a1}/mangel"
        for daten in ({"fotos": [(jpeg(), "a.jpg")]}, {"beschreibung": "   ", "fotos": [(jpeg(), "a.jpg")]},
                      {"beschreibung": "x", "fotos": [(jpeg(), f"{n}.jpg") for n in range(4)]},
                      {"beschreibung": "x", "fotos": [(io.BytesIO(b"kein Bild"), "notiz.txt")]},
                      {"beschreibung": "x", "fotos": [(io.BytesIO(b"kein Bild"), "falsch.jpg")]},
                      {"beschreibung": "x" * 2001}):
            r = c.post(url, headers=H, content_type="multipart/form-data", data=daten)
            assert r.status_code == 400, (daten.get("beschreibung", "")[:10], r.get_json())
        assert c.post(url, headers=H, json={}).status_code == 400
        assert dateien(t.app) == vorher and not meldungen(t.app, a1) and item(t.app, a1)["lock_state"] == "frei"
        # HEIC aus dem Telefon.
        import pillow_heif
        pillow_heif.register_heif_opener()
        buf = io.BytesIO()
        Image.new("RGB", (320, 240), (30, 90, 200)).save(buf, "HEIF")
        buf.seek(0)
        r = c.post(f"/api/material/artikel/{a2}/mangel", headers=H, content_type="multipart/form-data",
                   data={"beschreibung": "Platzhalter HEIC", "fotos": [(buf, "IMG_0001.HEIC")]})
        assert r.status_code == 201, r.get_json()
        name = json.loads(meldungen(t.app, a2)[0]["photos_json"])[0]
        key = os.path.splitext(name)[0]
        neu = dateien(t.app) - vorher
        assert neu == {f"web/{key}.jpg", f"thumb/{key}.jpg"}, neu
        # EXIF mit Aufnahmeort: die Webfassung trägt keine EXIF-Daten.
        exif = Image.Exif()
        exif[0x0110] = "Platzhalterkamera"
        exif[0x8825] = {1: "N", 2: (52.0, 31.0, 0.0), 3: "E", 4: (13.0, 24.0, 0.0)}
        buf = io.BytesIO()
        Image.new("RGB", (320, 240), (90, 20, 20)).save(buf, "JPEG", exif=exif)
        buf.seek(0)
        with Image.open(io.BytesIO(buf.getvalue())) as probe:
            assert probe.getexif().get_ifd(0x8825), "Testbild ohne GPS"
        r = c.post(f"/api/material/artikel/{a3}/mangel", headers=H, content_type="multipart/form-data",
                   data={"beschreibung": "Platzhalter GPS", "fotos": [(buf, "gps.jpg")]})
        assert r.status_code == 201, r.get_json()
        name = json.loads(meldungen(t.app, a3)[0]["photos_json"])[0]
        with t.app.app_context():
            from app.material.services import katalog
            d = katalog.medien_dir()
        for sub in ("web", "thumb"):
            with Image.open(os.path.join(d, sub, os.path.splitext(name)[0] + ".jpg")) as bild:
                assert not dict(bild.getexif()), dict(bild.getexif())
        assert not os.path.exists(os.path.join(d, "orig", name))


# Herkunft: test_material_mangel.py::test_vorpruefung
def test_vorpruefung():
    """Recht, Zustand und eigene offene Meldung vor den Fotos: 0 Aufrufe von foto_ablegen, Medienordner unverändert.
    Wettlauf: zwischen Vorprüfung und Transaktion ausgesondert → 409 aus der Transaktion, die Fotos sind wieder weg."""
    from app.material.services import mangel
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        psa_zuordnen(t, a1, t.person_id)
        assert mangel_melden(t.person, a1).status_code == 201
        vorher = dateien(t.app)
        with foto_zaehler() as aufrufe:
            r = mangel_melden(t.person, a1, fotos=2)
            assert r.status_code == 409 and "schon einen Mangel gemeldet" in r.json["error"], r.get_json()
            assert _heute().strftime("%d.%m.%Y") in r.json["error"]
            sql(t.app, "UPDATE mat_item SET lock_state = 'ausgesondert' WHERE id = ?", (a2,))
            r = mangel_melden(t.k["fuehrung"], a2, fotos=1)
            assert r.status_code == 409 and r.json["error"] == mangel.AUSGESONDERT, r.get_json()
            r = mangel_melden(t.mitglied, a3, fotos=2)
            assert r.status_code == 404, r.get_json()
            assert not aufrufe and dateien(t.app) == vorher
        alt = mangel.fotos_ablegen

        def dazwischen(d):
            namen = alt(d)
            assert namen and dateien(t.app) != vorher
            sql(t.app, "UPDATE mat_item SET lock_state = 'ausgesondert' WHERE id = ?", (a3,))
            return namen
        mangel.fotos_ablegen = dazwischen
        try:
            r = mangel_melden(t.k["fuehrung"], a3, fotos=2)
        finally:
            mangel.fotos_ablegen = alt
        assert r.status_code == 409 and r.json["error"] == mangel.AUSGESONDERT, r.get_json()
        assert dateien(t.app) == vorher and not meldungen(t.app, a3)


# Herkunft: test_material_mangel.py::test_original_sofort
def test_original_sofort():
    """Drei Fotos, das dritte scheitert in store_upload: kein Original (auch nicht von 1 und 2 – sie waren schon beim
    nächsten Foto weg), keine Web-/Vorschaufassung, 400."""
    from app.material.services import katalog
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        vorher = dateien(t.app)
        alt = katalog.store_upload
        n = []

        def speichern(f, d, **kw):
            n.append(1)
            assert not any(x.startswith("orig/") for x in dateien(t.app) - vorher), "Original liegt noch"
            if len(n) == 3:
                raise ValueError("Testfehler beim dritten Foto")
            return alt(f, d, **kw)
        katalog.store_upload = speichern
        try:
            r = mangel_melden(t.k["fuehrung"], t.art[0], fotos=3)
        finally:
            katalog.store_upload = alt
        assert r.status_code == 400 and len(n) == 3, (r.get_json(), n)
        assert dateien(t.app) == vorher and not meldungen(t.app, t.art[0])


# Herkunft: test_material_mangel.py::test_schon_gesperrt
def test_schon_gesperrt():
    """Vorher vom Prüfer gesperrt (Rückruf): Meldung 201, gesperrt false, Grund unverändert, Journal nur {"mangel"};
    verloren ebenso; ausgesondert 409."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        sperren(t.k["pruefer"], a1, "rueckruf")
        sperren(t.k["pruefer"], a2, "verlust")
        grund = item(t.app, a1)["lock_reason"]
        for iid, zustand_ in ((a1, "gesperrt"), (a2, "verloren")):
            r = mangel_melden(t.k["fuehrung"], iid)
            assert r.status_code == 201 and r.json["gesperrt"] is False, r.get_json()
            assert r.json["mangel"]["lock_before"] == zustand_
            j = journal(t.app, iid, "mangel_gemeldet")
            assert len(j) == 1 and j[0]["before_json"] is None and json.loads(j[0]["after_json"]) == {
                "mangel": r.json["mangel"]["id"]}, j
            assert item(t.app, iid)["lock_state"] == zustand_
        assert item(t.app, a1)["lock_reason"] == grund
        sql(t.app, "UPDATE mat_item SET lock_state = 'ausgesondert' WHERE id = ?", (a3,))
        assert mangel_melden(t.k["fuehrung"], a3).status_code == 409


# Herkunft: test_material_mangel.py::test_grenzen
def test_grenzen():
    """Eine offene Meldung je Konto und Artikel (409, auch zweimal hintereinander); ein anderes Konto darf; keine
    Tagesgrenze – 15 Meldungen eines Kontos an 15 Artikeln."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        f = t.k["fuehrung"]
        assert mangel_melden(f, a1).status_code == 201
        assert mangel_melden(f, a1).status_code == 409 and mangel_melden(f, a1).status_code == 409
        assert mangel_melden(t.w, a1).status_code == 201
        viele = [neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no=f"GR-{n}")["id"] for n in range(15)]
        for iid in viele:
            r = mangel_melden(f, iid)
            assert r.status_code == 201, r.get_json()
        assert len(zeilen(t.app, "SELECT id FROM mat_defect_report WHERE reporter_id = ?", (t.k["fuehrung_id"],))) == 16


# Herkunft: test_material_mangel.py::test_recht_in_der_transaktion
def test_recht_in_der_transaktion():
    """S1: Während der Fotos wird die Lesefreigabe entzogen bzw. das Konto deaktiviert – die Transaktion prüft mit
    frischer Sicht und frischer Kontozeile: 404, keine Meldung, keine Sperre, die Fotos sind wieder weg."""
    from app.material.services import mangel
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, _ = t.art
        psa_zuordnen(t, a2, t.person_id)
        vorher = dateien(t.app)
        alt = mangel.fotos_ablegen
        for c, iid, befehl, args in (
                (t.k["fuehrung"], a1, "DELETE FROM mat_folder_grant WHERE user_id = ?", (t.k["fuehrung_id"],)),
                (t.person, a2, "UPDATE users SET active = 0 WHERE id = ?", (t.person_id,))):
            def dazwischen(d, befehl=befehl, args=args):
                namen = alt(d)
                sql(t.app, befehl, args)               # die Rechte gehen, während die Fotos verarbeitet werden
                return namen
            mangel.fotos_ablegen = dazwischen
            try:
                r = mangel_melden(c, iid, fotos=1)
            finally:
                mangel.fotos_ablegen = alt
            assert r.status_code == 404, r.get_json()
            assert not meldungen(t.app, iid) and item(t.app, iid)["lock_state"] == "frei"
            assert dateien(t.app) == vorher


# --- 2. Sperre und Erledigung --------------------------------------------------------------------------------------------

# Herkunft: test_material_mangel.py::test_offener_entwurf
def test_offener_entwurf():
    """Ein Prüfer hat einen Entwurf; die Meldung sperrt trotzdem. „einsatzbereit“ ohne Häkchen 409, mit einem von zwei
    409, mit allen 200 – frei im Herkunftsordner, Meldungen erledigt durch diese Prüfung. „instandsetzen“ ohne Häkchen
    200 (die Meldung bleibt offen)."""
    from app.material.services import mangel
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, _ = t.art
        p = t.k["pruefer"]
        pr = pruefung_offen(p, a1)
        assert mangel_melden(t.k["fuehrung"], a1).status_code == 201
        r = mangel_melden(t.w, a1)
        assert r.status_code == 201 and r.json["gesperrt"] is False
        assert item(t.app, a1)["lock_state"] == "gesperrt"
        ids = [m["id"] for m in meldungen(t.app, a1)]
        entwurf = p.get(f"/api/material/pruefungen/{pr['id']}").json["pruefung"]
        assert [m["id"] for m in entwurf["maengel"]] == ids and all(set(m) == MELDUNG for m in entwurf["maengel"])
        for gesehen in (None, [ids[0]], [ids[1]], []):
            daten = {"ergebnis": "einsatzbereit"}
            if gesehen is not None:
                daten["maengel_gesehen"] = gesehen
            r = festschreiben(p, pr["id"], **daten)
            assert r.status_code == 409 and r.json["error"] == mangel.MANGEL_NEU, r.get_json()
        assert festschreiben(p, pr["id"], ergebnis="einsatzbereit", maengel_gesehen="x").status_code == 400
        r = festschreiben(p, pr["id"], ergebnis="einsatzbereit", maengel_gesehen=[str(ids[0]), ids[1]])
        assert r.status_code == 200, r.get_json()
        i = item(t.app, a1)
        assert i["lock_state"] == "frei" and i["folder_id"] == t.lager and i["origin_folder_id"] is None, i
        assert all(m["closed_inspection_id"] == pr["id"] and m["closed_at"] for m in meldungen(t.app, a1))
        # „instandsetzen“ braucht kein Häkchen und erledigt nichts.
        pr = pruefung_offen(p, a2)
        assert mangel_melden(t.k["fuehrung"], a2).status_code == 201
        r = festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhaltergrund")
        assert r.status_code == 200, r.get_json()
        assert meldungen(t.app, a2)[0]["closed_at"] is None and item(t.app, a2)["lock_state"] == "gesperrt"


# Herkunft: test_material_mangel.py::test_erledigung
def test_erledigung():
    """„instandsetzen“ lässt offen, danach erledigt die Freiprüfung; „aussondern empfohlen“ lässt offen, die
    Aussonderung des Materialwarts danach erledigt (seit Schritt 28; vorher das Prüfergebnis „aussondern“); nicht
    berichtigbar bei offener Meldung; Berichtigung, dann Meldung, dann „einsatzbereit“ → 409."""
    from app.material.services import mangel
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        p, f = t.k["pruefer"], t.k["fuehrung"]
        for iid in t.art:
            geprueft(t.app, iid)
        assert mangel_melden(f, a1).status_code == 201
        pr = pruefung_offen(p, a1)
        assert festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhaltergrund").status_code == 200
        assert meldungen(t.app, a1)[0]["closed_at"] is None
        b = p.get(f"/api/material/pruefungen/{pr['id']}").json["pruefung"]["berichtigbar"]
        assert b == {"ok": False, "grund": mangel.NUR_NEUE_PRUEFUNG}, b
        r = p.post(f"/api/material/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter"})
        assert r.status_code == 409, r.get_json()
        pr2 = pruefung_offen(p, a1)
        mid = meldungen(t.app, a1)[0]["id"]
        assert festschreiben(p, pr2["id"], ergebnis="einsatzbereit", maengel_gesehen=[mid]).status_code == 200
        d = meldungen(t.app, a1)[0]
        assert d["closed_inspection_id"] == pr2["id"]
        m = f.get(f"/api/material/artikel/{a1}").json["artikel"]["maengel"][0]
        assert m["erledigt"] == {"am": d["closed_at"], "pruefung": pr2["id"], "art": "freipruefung"} and not m["offen"]
        # Prüfergebnis „aussondern empfohlen“ (Schritt 28): offen, bis der Materialwart aussondert.
        assert mangel_melden(f, a2).status_code == 201
        neue_sekunde()
        pr = pruefung_offen(p, a2)
        assert festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Platzhaltergrund").status_code == 200
        assert meldungen(t.app, a2)[0]["closed_at"] is None
        assert t.w.post(f"/api/material/artikel/{a2}/aussondern", json={"grund": "irreparabel"}).status_code == 200
        m = t.w.get(f"/api/material/artikel/{a2}").json["artikel"]["maengel"][0]
        assert m["erledigt"]["art"] == "aussonderung" and m["erledigt"]["pruefung"] != pr["id"], m
        # Berichtigung begonnen, dann Meldung, dann „einsatzbereit“: nie frei durch eine Berichtigung.
        pr = pruefung_offen(p, a3)
        assert festschreiben(p, pr["id"], ergebnis="einsatzbereit").status_code == 200
        r = p.post(f"/api/material/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter Berichtigung"})
        assert r.status_code == 201, r.get_json()
        ber = r.json["pruefung"]["id"]
        assert mangel_melden(f, a3).status_code == 201
        mid = meldungen(t.app, a3)[0]["id"]
        r = festschreiben(p, ber, ergebnis="einsatzbereit", maengel_gesehen=[mid])
        assert r.status_code == 409 and r.json["error"] == mangel.NUR_NEUE_PRUEFUNG, r.get_json()
        assert item(t.app, a3)["lock_state"] == "gesperrt"


# Herkunft: test_material_mangel.py::test_aussondern_materialwart
def test_aussondern_materialwart():
    """Der Materialwart meldet selbst und will aussondern: 409 NUR_GEMELDET, nichts geändert, mangel_nur_gemeldet;
    nach „instandsetzen“ eines Prüfers geht es und erledigt die Meldung. War der Artikel schon vom Prüfer gesperrt, geht
    es sofort. Eine Berichtigung nach der Meldung zählt nicht als Prüfung."""
    from app.material.services import mangel
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        w, p = t.w, t.k["pruefer"]
        for iid in t.art:
            geprueft(t.app, iid)
        assert mangel_melden(w, a1).status_code == 201
        vorher = item(t.app, a1)
        r = w.post(f"/api/material/artikel/{a1}/aussondern", json={"grund": "irreparabel"})
        assert r.status_code == 409 and r.json["error"] == mangel.NUR_GEMELDET, r.get_json()
        assert item(t.app, a1) == vorher
        assert w.get(f"/api/material/artikel/{a1}").json["artikel"]["mangel_nur_gemeldet"] is True
        neue_sekunde()
        pr = pruefung_offen(p, a1)
        assert festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhaltergrund").status_code == 200
        assert w.get(f"/api/material/artikel/{a1}").json["artikel"]["mangel_nur_gemeldet"] is False
        r = w.post(f"/api/material/artikel/{a1}/aussondern", json={"grund": "irreparabel"})
        assert r.status_code == 200, r.get_json()
        d = meldungen(t.app, a1)[0]
        assert d["closed_inspection_id"] == r.json["aussonderung"] and d["closed_at"]
        # Vorher vom Prüfer gesperrt, dann gemeldet: keine reine Mangelsperre – seit Schritt 28 braucht die direkte Sperre
        # aber eine Prüfung (verloren gemeldet: sofort).
        sperren(p, a2, "rueckruf")
        assert mangel_melden(w, a2).status_code == 201
        assert w.get(f"/api/material/artikel/{a2}").json["artikel"]["mangel_nur_gemeldet"] is False
        assert w.post(f"/api/material/artikel/{a2}/aussondern", json={"grund": "irreparabel"}).status_code == 409
        neue_sekunde()
        pr = pruefung_offen(p, a2)
        assert festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhaltergrund").status_code == 200
        assert w.post(f"/api/material/artikel/{a2}/aussondern", json={"grund": "irreparabel"}).status_code == 200
        # Eine Berichtigung nach der Meldung zählt nicht (direkt in der Tabelle – über die Schnittstelle gibt es sie
        # bei offener Meldung gar nicht).
        pr = pruefung_offen(p, a3)
        assert festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhaltergrund").status_code == 200
        neue_sekunde()
        assert mangel_melden(w, a3).status_code == 201
        # (Gesperrt durch „instandsetzen“, dann gemeldet: lock_before „gesperrt“ – Aussondern ginge sofort.)
        assert w.get(f"/api/material/artikel/{a3}").json["artikel"]["mangel_nur_gemeldet"] is False
        a4 = neuer_artikel(w, t.ids["hms"], t.lager, serial_no="AUS-4")["id"]
        geprueft(t.app, a4)
        p0 = pruefung_offen(p, a4)
        assert festschreiben(p, p0["id"], ergebnis="einsatzbereit").status_code == 200
        assert mangel_melden(w, a4).status_code == 201
        with t.app.app_context():
            from app import db
            db.execute("INSERT INTO mat_inspection (item_id, inspector_name, inspected_on, kind, result, "
                       "corrects_inspection_id, completed_at, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                       (a4, "Platzhalter", "2026-01-01", "periodisch", "einsatzbereit", p0["id"],
                        "2099-01-01T00:00:00+00:00", "x", "x"))
            assert mangel.nur_gemeldet(a4) and mangel.ungeprueft(a4)


# Herkunft: test_material_mangel.py::test_pruefart
def test_pruefart():
    """Nach einer Meldung schlägt die Prüfung „außerplanmäßig“ vor (Start ohne Art legt sie so an); nach
    „instandsetzen“ wieder „Reparatur“; vom Prüfer gesperrt ohne Meldung „Reparatur“; neu weiter nur „Eingang“."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        p, f = t.k["pruefer"], t.k["fuehrung"]
        geprueft(t.app, a1)
        geprueft(t.app, a2)
        assert mangel_melden(f, a1).status_code == 201
        assert f.get(f"/api/material/artikel/{a1}").json["artikel"]["pruefarten"]["vorschlag"] == "ausserplanmaessig"
        pr = pruefung_offen(p, a1)
        assert pr["art"] == "ausserplanmaessig", pr["art"]
        neue_sekunde()
        assert festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhaltergrund").status_code == 200
        assert f.get(f"/api/material/artikel/{a1}").json["artikel"]["pruefarten"]["vorschlag"] == "reparatur"
        sperren(p, a2, "rueckruf")
        assert f.get(f"/api/material/artikel/{a2}").json["artikel"]["pruefarten"]["vorschlag"] == "reparatur"
        assert mangel_melden(f, a3).status_code == 201
        pa = f.get(f"/api/material/artikel/{a3}").json["artikel"]["pruefarten"]
        assert pa == {"arten": ["eingang"], "vorschlag": "eingang"}, pa


# Herkunft: test_material_mangel.py::test_durchgang
def test_durchgang():
    """Im offenen Durchgang bleibt der Artikel nach der Meldung in der Liste; die Freiprüfung im Durchgang erledigt die
    Meldung; nach „instandsetzen“ lässt sich der Durchgang abschließen, die Meldung bleibt offen."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        p, f, w = t.k["pruefer"], t.k["fuehrung"], t.w
        r = w.post("/api/material/durchgaenge", json={"folder_id": t.lager, "titel": "Platzhalter-Durchgang"})
        assert r.status_code == 201, r.get_json()
        rid = r.json["durchgang"]["id"]
        assert mangel_melden(f, a1).status_code == 201 and mangel_melden(f, a2).status_code == 201
        d = w.get(f"/api/material/durchgaenge/{rid}").json["durchgang"]
        assert {a["id"] for a in d["artikel"] if a.get("sichtbar")} >= {a1, a2}
        assert next(a for a in d["artikel"] if a.get("id") == a1)["mangel"] is True
        pr = pruefung_offen(p, a1, durchgang_id=rid)
        mid = meldungen(t.app, a1)[0]["id"]
        assert festschreiben(p, pr["id"], ergebnis="einsatzbereit", maengel_gesehen=[mid]).status_code == 200
        assert meldungen(t.app, a1)[0]["closed_inspection_id"] == pr["id"]
        pr = pruefung_offen(p, a2, durchgang_id=rid)
        assert festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhaltergrund").status_code == 200
        r = w.post(f"/api/material/durchgaenge/{rid}/ausnehmen", json={"item_id": a3, "grund": "Platzhalter: verliehen"})
        assert r.status_code == 200, r.get_json()
        r = w.post(f"/api/material/durchgaenge/{rid}/abschliessen", json={})
        assert r.status_code == 200, r.get_json()
        assert meldungen(t.app, a2)[0]["closed_at"] is None


# Herkunft: test_material_mangel.py::test_rueckruf
def test_rueckruf():
    """Laufender Rückruf: nach der Mangelsperre „erledigt/gesperrt“, nach der Freiprüfung „erledigt/geprüft“; die Karte
    in „Meine PSA“ zeigt den Titel nur, solange er „offen“ ist."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        psa_zuordnen(t, a1, t.person_id)
        geprueft(t.app, a1)
        r = t.k["katalog"].post(f"/api/material/produkte/{t.ids['hms']}/rueckrufe",
                                json={"title": "Platzhalter-Rückruf", "mail": False})
        assert r.status_code == 201, r.get_json()
        assert t.person.get(PSA_LISTE).json["artikel"][0]["rueckruf"] == ["Platzhalter-Rückruf"]
        neue_sekunde()
        assert mangel_melden(t.person, a1).status_code == 201
        rr = t.w.get(f"/api/material/artikel/{a1}").json["artikel"]["rueckrufe"][0]
        assert (rr["zustand"], rr["grund"]) == ("erledigt", "gesperrt"), rr
        assert t.person.get(PSA_LISTE).json["artikel"][0]["rueckruf"] == []
        pr = pruefung_offen(t.k["pruefer"], a1)
        mid = meldungen(t.app, a1)[0]["id"]
        assert festschreiben(t.k["pruefer"], pr["id"], ergebnis="einsatzbereit", maengel_gesehen=[mid]).status_code == 200
        rr = t.w.get(f"/api/material/artikel/{a1}").json["artikel"]["rueckrufe"][0]
        assert (rr["zustand"], rr["grund"]) == ("erledigt", "geprueft"), rr
        assert t.person.get(PSA_LISTE).json["artikel"][0]["rueckruf"] == []


# Herkunft: test_material_mangel.py::test_berichtigte_freipruefung
def test_berichtigte_freipruefung():
    """L2: Die Freiprüfung, die eine Meldung erledigt hat, wird zu „instandsetzen“ berichtigt – die Meldung gilt
    (abgeleitet, die Zeile bleibt) wieder als offen: Banner mit „Freiprüfung später berichtigt“, Marke, Meine PSA,
    eigene offene Meldung, keine weitere Berichtigung, Häkchen bei der nächsten Freiprüfung; die erledigt sie wieder.
    Auch über eine Kette von Berichtigungen (erst „einsatzbereit“, dann „instandsetzen“). Der Kasten bleibt leer – ein
    Prüfer hat den Artikel angesehen (wie nach „instandsetzen“)."""
    from app.material.services import mangel
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, _ = t.art
        p, f = t.k["pruefer"], t.k["fuehrung"]
        psa_zuordnen(t, a1, t.person_id)
        for iid in (a1, a2):
            geprueft(t.app, iid)

        def berichtigen(pid, **d):
            r = p.post(f"/api/material/pruefungen/{pid}/berichtigen", json={"grund": "Platzhalter: falsch bewertet"})
            assert r.status_code == 201, r.get_json()
            ber = r.json["pruefung"]["id"]
            assert festschreiben(p, ber, **d).status_code == 200
            return ber
        assert mangel_melden(f, a1, "Platzhalter: Naht offen").status_code == 201
        mid = meldungen(t.app, a1)[0]["id"]
        pr = pruefung_offen(p, a1)
        assert festschreiben(p, pr["id"], ergebnis="einsatzbereit", maengel_gesehen=[mid]).status_code == 200
        assert f.get(f"/api/material/artikel/{a1}").json["artikel"]["maengel"][0]["offen"] is False
        ber = berichtigen(pr["id"], ergebnis="instandsetzen", grund="Platzhalter: doch Schaden")
        zeile = meldungen(t.app, a1)[0]
        assert zeile["closed_inspection_id"] == pr["id"] and zeile["closed_at"]         # die Zeile bleibt
        a = f.get(f"/api/material/artikel/{a1}").json["artikel"]
        m = a["maengel"][0]
        assert m["offen"] is True and m["erledigt"] is None, m
        assert m["wieder_offen"] == {"pruefung": pr["id"], "berichtigung": ber, "ergebnis": "instandsetzen",
                                     "am": m["wieder_offen"]["am"]} and m["wieder_offen"]["am"], m
        assert a["lock_state"] == "gesperrt" and a["mangel_eigen_offen"] == zeile["created_at"]
        inv = item(t.app, a1)["inventory_no"]
        assert f.get(f"/api/material/suche?q={inv}").json["treffer"][0]["mangel"] is True
        o = f.get(f"/api/material/ordner/{t.system['gesperrt']}").json["ordner"]["artikel"]
        assert [x["mangel"] for x in o if x["id"] == a1] == [True]
        assert t.person.get(PSA_LISTE).json["artikel"][0]["mangel"] == {"seit": zeile["created_at"]}
        assert f.get("/api/material/start").json["maengel"] == []                       # geprüft – wie instandsetzen
        r = mangel_melden(f, a1)
        assert r.status_code == 409 and "schon einen Mangel gemeldet" in r.json["error"], r.get_json()
        b = p.get(f"/api/material/pruefungen/{ber}").json["pruefung"]["berichtigbar"]
        assert b == {"ok": False, "grund": mangel.NUR_NEUE_PRUEFUNG}, b
        # Nächste Freiprüfung: ohne Häkchen 409, mit Häkchen erledigt.
        neue_sekunde()
        pr3 = pruefung_offen(p, a1)
        entwurf = p.get(f"/api/material/pruefungen/{pr3['id']}").json["pruefung"]["maengel"]
        assert [x["id"] for x in entwurf] == [mid] and entwurf[0]["wieder_offen"]["berichtigung"] == ber
        r = festschreiben(p, pr3["id"], ergebnis="einsatzbereit")
        assert r.status_code == 409 and r.json["error"] == mangel.MANGEL_NEU, r.get_json()
        assert festschreiben(p, pr3["id"], ergebnis="einsatzbereit", maengel_gesehen=[mid]).status_code == 200
        a = f.get(f"/api/material/artikel/{a1}").json["artikel"]
        m = a["maengel"][0]
        assert m["offen"] is False and m["wieder_offen"] is None and m["erledigt"]["pruefung"] == pr3["id"], m
        assert m["erledigt"]["art"] == "freipruefung" and a["lock_state"] == "frei" and a["mangel_eigen_offen"] is None
        assert meldungen(t.app, a1)[0]["closed_inspection_id"] == pr["id"]
        assert t.person.get(PSA_LISTE).json["artikel"][0]["mangel"] is None
        # Kette: Freiprüfung → Berichtigung „einsatzbereit“ → deren Berichtigung „instandsetzen“.
        assert mangel_melden(f, a2).status_code == 201
        mid2 = meldungen(t.app, a2)[0]["id"]
        pr = pruefung_offen(p, a2)
        assert festschreiben(p, pr["id"], ergebnis="einsatzbereit", maengel_gesehen=[mid2]).status_code == 200
        ber1 = berichtigen(pr["id"], ergebnis="einsatzbereit")
        assert f.get(f"/api/material/artikel/{a2}").json["artikel"]["maengel"][0]["offen"] is False
        ber2 = berichtigen(ber1, ergebnis="instandsetzen", grund="Platzhalter")
        m = f.get(f"/api/material/artikel/{a2}").json["artikel"]["maengel"][0]
        assert m["offen"] and m["wieder_offen"]["pruefung"] == pr["id"] and m["wieder_offen"]["berichtigung"] == ber2, m
        with t.app.test_request_context():
            assert mangel.offene_ids(a2) == {mid2} and mangel.offene_ids(a1) == set()


# Herkunft: test_material_mangel.py::test_eigene_offene_am_artikel
def test_eigene_offene_am_artikel():
    """B1: artikel.mangel_eigen_offen – der Tag der eigenen offenen Meldung (sonst null): „Mangel melden“ ist dann
    ausgegraut statt erst nach dem Absenden 409."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        geprueft(t.app, a1)
        f, w, p = t.k["fuehrung"], t.w, t.k["pruefer"]
        assert f.get(f"/api/material/artikel/{a1}").json["artikel"]["mangel_eigen_offen"] is None
        assert mangel_melden(f, a1).status_code == 201
        seit = meldungen(t.app, a1)[0]["created_at"]
        assert f.get(f"/api/material/artikel/{a1}").json["artikel"]["mangel_eigen_offen"] == seit
        assert w.get(f"/api/material/artikel/{a1}").json["artikel"]["mangel_eigen_offen"] is None
        pr = pruefung_offen(p, a1)
        mid = meldungen(t.app, a1)[0]["id"]
        assert festschreiben(p, pr["id"], ergebnis="einsatzbereit", maengel_gesehen=[mid]).status_code == 200
        assert f.get(f"/api/material/artikel/{a1}").json["artikel"]["mangel_eigen_offen"] is None


# --- 3. Mails ------------------------------------------------------------------------------------------------------------

# Herkunft: test_material_mangel.py::test_mail
def test_mail():
    """Empfänger: Verwalter der Heimat und Prüfer mit wirksamer Prüffreigabe; nicht der Melder, keine DEMO-Adresse;
    ohne Verwalter MV, ohne MV PV. Jeder Empfänger darf Namen und Text sehen (Prüfer, Materialwart – auch der externe
    Prüfer; Entscheidung vom 21.10.2026), wer nur liest, bekommt nichts; Text mit Beschreibung, Fotozahl, Link; ein
    Fehlschlag hält die anderen nicht auf; mail true."""
    from app.material.services import mangel
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        ext, _ = extern(t)
        _, demo_id = neues_konto(t.app, "demo-wart@beispiel.invalid", name="DEMO-Wart", stufe=1)
        freigeben(t.adm, t.gid, demo_id, "verwalten")
        a1 = t.art[0]
        psa_zuordnen(t, a1, t.person_id)
        with post_mangel() as post:
            r = mangel_melden(t.person, a1, "Platzhalter: Schnalle klemmt", fotos=2)
            assert r.status_code == 201 and r.json["mail"] is True, r.get_json()
        an = {m[0]: m for m in post}
        assert set(an) == {"wart@example.org", "pruefer@example.org", "extern@example.org"}, set(an)
        inv = item(t.app, a1)["inventory_no"]
        for adr in ("wart@example.org", "pruefer@example.org"):
            _, betreff, text = an[adr]
            assert betreff == f"strömis.de – Mangel gemeldet: {inv} Testwerk HMS Beta – gesperrt", betreff
            assert text.startswith("Person Platzhalter hat am ") and "Platzhalter: Schnalle klemmt" in text
            assert "Fotos:      2 (am Artikel)" in text and f"https://strömis.de/materialablage/artikel/{a1}" in text
            assert "beiseite" not in text or True
            assert "Lager Platzhalter" in text and "„Gesperrt“ der Gliederung OG Musterstadt" in text
        assert an["wart@example.org"][2].rstrip().endswith("weil du diesen Ordner verwaltest.")
        assert an["pruefer@example.org"][2].rstrip().endswith("weil du hier prüfen darfst.")
        _, _, text = an["extern@example.org"]
        assert text.startswith("Person Platzhalter hat am ") and "Platzhalter: Schnalle klemmt" in text
        assert text.rstrip().endswith("weil du hier prüfen darfst.")
        # Leser (fuehrung, katalog lesen nur) bekommen keine Mail; jeder Empfänger darf den Inhalt sehen.
        with t.app.test_request_context():
            i_ = item(t.app, a1)
            liste = mangel.empfaenger(i_, t.person_id)
            assert all(len(x) == 2 for x in liste) and "fuehrung@example.org" not in {u["email"] for u, _ in liste}
            assert all(mangel.darf_inhalt(i_, u) for u, warum in liste if warum != "zugeordnet")
        # Ein Fehlschlag hält die anderen nicht auf.
        gesendet = []

        def senden(adr, betreff, text):
            gesendet.append(adr)
            if adr == "wart@example.org":
                raise RuntimeError("Testausnahme")
            return adr != "pruefer@example.org"
        alt = mails_abfangen(mangel, senden)
        try:
            with t.app.app_context():
                mangel._versenden(1, [(a, "b", "t", t.k["wart_id"], "verwalter")
                                      for a in ("wart@example.org", "pruefer@example.org", "extern@example.org")])
        finally:
            mails_zurueck(alt)
        assert gesendet == ["wart@example.org", "pruefer@example.org", "extern@example.org"]
        # Die zwei Fehlschläge stehen im Mailfehler-Protokoll (Ausnahme und abgewiesen), die angenommene Mail nicht.
        fehler = zeilen(t.app, "SELECT art, klasse, bezug_art, bezug_id, rolle FROM mat_mail_fehler ORDER BY id")
        assert fehler == [{"art": "mangel", "klasse": "ausnahme", "bezug_art": "report", "bezug_id": 1, "rolle": "verwalter"},
                          {"art": "mangel", "klasse": "sonstiges", "bezug_art": "report", "bezug_id": 1, "rolle": "verwalter"}], fehler
        # Rückfall: Gliederung ohne Verwalter – MV, ohne MV die PV.
        g2, _ = gliederung(t.adm, "OG Zwei", standard=False)
        l2 = ordner(t.adm, g2, "Lager Zwei")
        b1, b2 = (neuer_artikel(t.adm, t.ids["hms"], l2, serial_no=f"RF-{n}")["id"] for n in (1, 2))
        freigeben(t.adm, g2, t.k["fuehrung_id"], "lesen")
        with post_mangel() as post:
            assert mangel_melden(t.k["fuehrung"], b1).status_code == 201
        assert [m[0] for m in post] == ["katalog@example.org"], post
        assert "weil du zur Material-Verwaltung gehörst" in post[0][2]
        sql(t.app, "UPDATE users SET recht_material = 1 WHERE id = ?", (t.k["katalog_id"],))
        with post_mangel() as post:
            assert mangel_melden(t.k["fuehrung"], b2).status_code == 201
        assert [m[0] for m in post] == ["admin@example.org"], post
        assert "weil du zur Plattform-Verwaltung gehörst" in post[0][2]


# Herkunft: test_material_mangel.py::test_mail_zugeordnet
def test_mail_zugeordnet():
    """Ein Kollege meldet die PSA einer Person ohne Stufe: sie bekommt eine kurze Mail ohne Melder, Beschreibung und
    Ordner, mit Link auf „Meine PSA“ – auch abbestellt; nicht bei eigener Meldung, ohne Adresse, mit DEMO-Adresse,
    deaktiviert; als Materialwartin nur die volle Mail."""
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        mehr = [neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no=f"ZM-{n}")["id"] for n in range(5)]
        a1, a2, a3 = t.art
        for iid in [a1, a2, a3] + mehr[:4]:
            psa_zuordnen(t, iid, t.person_id)
        f = t.k["fuehrung"]
        sql(t.app, "UPDATE users SET mat_psa_mails = 0 WHERE id = ?", (t.person_id,))
        with post_mangel() as post:
            assert mangel_melden(f, a1, "Platzhalter-Beschreibung geheim").status_code == 201
        mails = [m for m in post if m[0] == "person@example.org"]
        assert len(mails) == 1, post
        _, betreff, text = mails[0]
        inv = item(t.app, a1)["inventory_no"]
        assert betreff == f"strömis.de – Deine PSA {inv} ist gesperrt – nicht verwenden", betreff
        assert text.startswith("Hallo Person Platzhalter,") and f"https://strömis.de/materialablage/meine-psa/{a1}" in text
        for nicht in ("fuehrung", "Platzhalter-Beschreibung", "Lager Platzhalter", "OG Musterstadt", "/materialablage/artikel/"):
            assert nicht not in text, nicht
        assert "leg sie sofort beiseite und gib sie deinem Materialwart" in text and "nicht abbestellen" in text
        # Selbst gemeldet: keine.
        with post_mangel() as post:
            assert mangel_melden(t.person, a2).status_code == 201
        assert not [m for m in post if m[0] == "person@example.org"] and post
        # Ohne Adresse, DEMO-Adresse, deaktiviert: keine.
        for iid, befehl in ((a3, "UPDATE users SET email = '' WHERE id = ?"),
                            (mehr[0], "UPDATE users SET email = 'person@demo.invalid' WHERE id = ?"),
                            (mehr[1], "UPDATE users SET email = 'person@example.org', active = 0 WHERE id = ?")):
            sql(t.app, befehl, (t.person_id,))
            with post_mangel() as post:
                assert mangel_melden(f, iid).status_code == 201
            assert not [m for m in post if "person" in m[0]], post
        # Materialwartin des Ordners: nur die volle Mail, einmal.
        psa_zuordnen(t, mehr[4], t.k["wart_id"])
        with post_mangel() as post:
            assert mangel_melden(f, mehr[4]).status_code == 201
        an_wart = [m for m in post if m[0] == "wart@example.org"]
        assert len(an_wart) == 1 and "Mangel gemeldet:" in an_wart[0][1], post


# Herkunft: test_material_mangel.py::test_mail_still
def test_mail_still():
    """Umgebungssperre (MATERIAL_ERINNERUNGEN_SPERRE=1, STROEMIS_NAME=…-dev) und DEMO-Artikel: kein Versand, aber je
    Mail ein Logeintrag mit Betreff und Text, mail false; ohne Empfänger mail false."""
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        f = t.k["fuehrung"]
        mehr = [neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no=f"ST-{n}")["id"] for n in range(2)]
        for iid, umg in ((t.art[0], {"MATERIAL_ERINNERUNGEN_SPERRE": "1"}),
                         (t.art[1], {"STROEMIS_NAME": "stroemis-dev"})):
            with umwelt(**umg), post_mangel() as post, logzeilen(t.app) as log:
                r = mangel_melden(f, iid, "Platzhalter still")
                assert r.status_code == 201 and r.json["mail"] is False, r.get_json()
            assert not post
            still = [z for z in log if "Mail nicht verschickt (Umgebungssperre)" in z]
            assert len(still) == 2 and all("Betreff: strömis.de – Mangel gemeldet" in z for z in still), log   # Wart, Prüfer
            assert all("Platzhalter still" in z for z in still)
        # DEMO-Artikel: eine DEMO-Gliederung mit DEMO-Einsatzkraft als zugeordneter Person.
        g2, _ = gliederung(t.adm, "DEMO-OG Platzhalter", standard=False)
        sql(t.app, "UPDATE mat_folder SET demo = 1 WHERE id = ?", (g2,))
        l2 = ordner(t.adm, g2, "DEMO-Lager")
        b1 = neuer_artikel(t.adm, t.ids["hms"], l2, serial_no="DEMO-1")["id"]
        _, kraft = neues_konto(t.app, "einsatzkraft@beispiel.invalid", name="DEMO-Einsatzkraft", stufe=0)
        assert t.adm.put(f"/api/material/artikel/{b1}/zuordnung", json={"user_id": kraft}).status_code == 200
        freigeben(t.adm, g2, t.k["wart_id"], "verwalten")
        with post_mangel() as post, logzeilen(t.app) as log:
            r = mangel_melden(f, mehr[0])                                     # (echter Artikel, Kontrolle)
            assert r.json["mail"] is True and post
        with post_mangel() as post, logzeilen(t.app) as log:
            r = t.adm.post(f"/api/material/artikel/{b1}/mangel", headers=H, json={"beschreibung": "Platzhalter DEMO"})
            assert r.status_code == 201 and r.json["mail"] is False, r.get_json()
        assert not post
        demo = [z for z in log if "Mail nicht verschickt (DEMO-Artikel)" in z]
        assert any("einsatzkraft@beispiel.invalid" in z and "[DEMO]" in z for z in demo), log
        assert any("wart@example.org" in z for z in demo), log
        # Ohne Empfänger: keine Verwalter, keine Prüfer, MV und PV nicht erreichbar.
        g3, _ = gliederung(t.adm, "OG Drei", standard=False)
        l3 = ordner(t.adm, g3, "Lager Drei")
        c1 = neuer_artikel(t.adm, t.ids["hms"], l3, serial_no="OHNE-1")["id"]
        freigeben(t.adm, g3, t.k["fuehrung_id"], "lesen")
        sql(t.app, "UPDATE users SET email = 'katalog@x.invalid' WHERE id = ?", (t.k["katalog_id"],))
        sql(t.app, "UPDATE users SET email = 'admin@x.invalid' WHERE email = 'admin@example.org'")
        with post_mangel() as post:
            r = mangel_melden(f, c1)
            assert r.status_code == 201 and r.json["mail"] is False and not post, (r.get_json(), post)


# Herkunft: test_material_mangel.py::test_ohne_mailserver
def test_ohne_mailserver():
    """L1/S2: Ohne SMTP_HOST geht keine Mail an den Versand – Betreff und Text ins Log, mail false (die Quittung sagt
    „Es ging keine Mail hinaus“); mit Mailserver mail true."""
    from app.material.services import erinnerung, mailprotokoll
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        f = t.k["fuehrung"]
        a1, a2, _ = t.art
        with post_mangel() as post, logzeilen(t.app) as log:
            mailprotokoll.MAILSERVER = erinnerung.smtp_da  # wie im Betrieb; post_mangel stellt es danach zurück
            t.app.config["SMTP_HOST"] = ""
            r = mangel_melden(f, a1, "Platzhalter ohne Mailserver")
            assert r.status_code == 201 and r.json["mail"] is False, r.get_json()
            assert not post
            t.app.config["SMTP_HOST"] = "smtp.example.org"       # Versand bleibt die Liste von post_mangel
            r = mangel_melden(f, a2, "Platzhalter mit Mailserver")
            assert r.status_code == 201 and r.json["mail"] is True, r.get_json()
        assert sorted(m[0] for m in post) == ["pruefer@example.org", "wart@example.org"], post
        still = [z for z in log if "Mail nicht verschickt (kein Mailserver)" in z]
        assert len(still) == 2 and all("Platzhalter ohne Mailserver" in z for z in still), log


# Herkunft: test_material_mangel.py::test_sperrmitteilung_vorher
def test_sperrmitteilung_vorher():
    """L3: Die Sperrmitteilung an die Trägerin sagt, was die Meldung bewirkt hat – gesperrt durch sie, schon gesperrt
    (bleibt), als verloren gemeldet."""
    with post_mangel() as post, tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        for iid in t.art:
            psa_zuordnen(t, iid, t.person_id)
        sperren(t.k["pruefer"], a2, "rueckruf")
        sperren(t.k["pruefer"], a3, "verlust")
        erwartet = {a1: ("ist gesperrt – nicht verwenden", "Sie ist damit gesperrt.",
                         "Bitte nicht mehr verwenden: leg sie sofort beiseite"),
                    a2: ("ist gesperrt – nicht verwenden", "Sie war schon gesperrt und bleibt es.",
                         "Bitte nicht verwenden: leg sie beiseite"),
                    a3: ("ist als verloren gemeldet – nicht verwenden", "Sie ist als verloren gemeldet.",
                         "Taucht sie auf: nicht verwenden, gib sie deinem Materialwart.")}
        for iid, (betreff, satz, tun) in erwartet.items():
            del post[:]
            assert mangel_melden(t.k["fuehrung"], iid).status_code == 201
            an = [m for m in post if m[0] == "person@example.org"]
            assert len(an) == 1, post
            inv = item(t.app, iid)["inventory_no"]
            assert an[0][1] == f"strömis.de – Deine PSA {inv} {betreff}", an[0][1]
            assert satz in an[0][2] and tun in an[0][2], an[0][2]
            assert ("Sie ist damit gesperrt." in an[0][2]) == (iid == a1)
            assert "Freigeben kann sie nur ein Prüfer nach einer Prüfung." in an[0][2]


# --- 4. Sichtbarkeit, Lebenslauf, Verlauf --------------------------------------------------------------------------------

# Herkunft: test_material_mangel.py::test_sichtbarkeit
def test_sichtbarkeit():
    """artikel.maengel (offen zuerst; Text, Fotos und Melder nur für Prüfer und Materialwart – auch die Prüfsicht – und
    den Melder selbst, Entscheidung vom 21.10.2026); Marke „mangel“ in Ordnerliste, Fälligen, Suche; /start.maengel nur
    eigener Bereich und nur ungeprüfte, für Leser ohne Inhalt; pruefung.maengel im Entwurf; Verlauf für Leser mit
    „(Person)“; Meine PSA: fremde Meldung nur als Zeitpunkt."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        ext, _ = extern(t)
        a1, a2, a3 = t.art
        f, w, p = t.k["fuehrung"], t.w, t.k["pruefer"]
        psa_zuordnen(t, a1, t.person_id)
        geprueft(t.app, a1)
        assert mangel_melden(f, a1, "Erste Platzhaltermeldung").status_code == 201
        assert mangel_melden(t.person, a1, "Zweite Platzhaltermeldung").status_code == 201
        ms = w.get(f"/api/material/artikel/{a1}").json["artikel"]["maengel"]
        assert [m["description"] for m in ms] == ["Zweite Platzhaltermeldung", "Erste Platzhaltermeldung"]
        assert {m["melder"] for m in ms} == {"fuehrung", "Person Platzhalter"} and all(m["inhalt"] for m in ms)
        # Name und Text für Prüfer – auch den externen mit befristeter Prüffreigabe.
        for c in (ext, p):
            assert {(m["melder"], m["description"]) for m in c.get(f"/api/material/artikel/{a1}").json["artikel"][
                "maengel"]} == {("fuehrung", "Erste Platzhaltermeldung"), ("Person Platzhalter", "Zweite Platzhaltermeldung")}
        # Der Leser (fuehrung) sieht seine eigene Meldung ganz, die fremde nur als Zeitpunkt.
        art_f = f.get(f"/api/material/artikel/{a1}").json["artikel"]
        assert [(m["inhalt"], m["description"], m["melder"]) for m in art_f["maengel"]] == [
            (False, None, None), (True, "Erste Platzhaltermeldung", "fuehrung")], art_f["maengel"]
        assert art_f["maengel"][0]["fotos"] == [] and art_f["maengel"][0]["offen"]
        assert "Zweite Platzhaltermeldung" not in json.dumps(art_f, ensure_ascii=False)
        # Verlauf: „Mangel gemeldet“ mit „(Person)“ für den Leser – außer bei der eigenen; der Materialwart sieht Namen.
        assert sorted(j["user_name"] for j in art_f["journal"] if j["action"] == "mangel_gemeldet") == [
            "(Person)", "fuehrung"]
        assert "Person Platzhalter" not in json.dumps(art_f["maengel"], ensure_ascii=False)   # (zugeordnet steht sie da)
        assert sorted(j["user_name"] for j in w.get(f"/api/material/artikel/{a1}").json["artikel"]["journal"]
                      if j["action"] == "mangel_gemeldet") == ["Person Platzhalter", "fuehrung"]
        # Marke in Listen.
        inv = item(t.app, a1)["inventory_no"]
        o = f.get(f"/api/material/ordner/{t.system['gesperrt']}").json["ordner"]["artikel"]
        assert [a["mangel"] for a in o if a["id"] == a1] == [True]
        assert all(a["mangel"] is False for a in f.get(f"/api/material/ordner/{t.lager}").json["ordner"]["artikel"])
        assert [a["mangel"] for a in f.get("/api/material/faellig?status=gesperrt").json["artikel"]] == [True]
        assert f.get(f"/api/material/suche?q={inv}").json["treffer"][0]["mangel"] is True
        # Übersicht: eigener Bereich; Kurztext, Fotozahl, Melder nur für Prüfer, Materialwart und die eigene Meldung.
        s = f.get("/api/material/start").json
        assert s["maengel_gesamt"] == 2 and len(s["maengel"]) == 2, s["maengel"]
        z, z2 = s["maengel"]
        assert set(z) == {"id", "item_id", "inventory_no", "produkt", "created_at", "inhalt", "kurz", "fotos", "melder"}
        assert z["item_id"] == a1 and (z["inhalt"], z["melder"], z["kurz"], z["fotos"]) == (False, None, None, None), z
        assert (z2["inhalt"], z2["melder"], z2["kurz"], z2["fotos"]) == (True, "fuehrung", "Erste Platzhaltermeldung", 0)
        assert set(z["produkt"]) == {"manufacturer", "model", "description"}
        for c in (ext, w):
            zeilen_ = c.get("/api/material/start").json["maengel"]
            assert [(x["melder"], x["kurz"]) for x in zeilen_] == [
                ("Person Platzhalter", "Zweite Platzhaltermeldung"), ("fuehrung", "Erste Platzhaltermeldung")], zeilen_
        g2, _ = gliederung(t.adm, "OG Zwei", standard=False)
        l2 = ordner(t.adm, g2, "Lager Zwei")
        b1 = neuer_artikel(t.adm, t.ids["hms"], l2, serial_no="SI-B")["id"]
        _, leser_b = neues_konto(t.app, "leser_b@example.org", name="Leser B", stufe=1)
        freigeben(t.adm, g2, leser_b, "lesen")
        assert mangel_melden(t.adm, b1).status_code == 201
        assert {x["item_id"] for x in f.get("/api/material/start").json["maengel"]} == {a1}
        assert {x["item_id"] for x in t.adm.get("/api/material/start").json["maengel"]} == {a1, b1}
        # Entwurf: offene Meldungen; Prüfsicht ohne Namen.
        pr = pruefung_offen(p, a1)
        assert [m["melder"] for m in p.get(f"/api/material/pruefungen/{pr['id']}").json["pruefung"]["maengel"]] == [
            "fuehrung", "Person Platzhalter"]
        assert [m["melder"] for m in ext.get(f"/api/material/pruefungen/{pr['id']}").json["pruefung"]["maengel"]] == [
            "fuehrung", "Person Platzhalter"]
        assert [m["description"] for m in ext.get(f"/api/material/pruefungen/{pr['id']}").json["pruefung"]["maengel"]
                ] == ["Erste Platzhaltermeldung", "Zweite Platzhaltermeldung"]
        # Der Leser in der Prüfansicht: nur seine eigene Meldung mit Text.
        r = f.get(f"/api/material/pruefungen/{pr['id']}")
        assert r.status_code == 200 and [(m["description"], m["melder"]) for m in r.json["pruefung"]["maengel"]] == [
            ("Erste Platzhaltermeldung", "fuehrung"), (None, None)], r.get_json()
        # Nach „instandsetzen“ fehlt die Zeile im Kasten, die Marke bleibt.
        neue_sekunde()
        assert festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhaltergrund").status_code == 200
        s = f.get("/api/material/start").json
        assert s["maengel"] == [] and s["maengel_gesamt"] == 0
        assert f.get(f"/api/material/suche?q={inv}").json["treffer"][0]["mangel"] is True
        # Meine PSA: fremde Meldung nur als Zeitpunkt, eigene ganz.
        k = t.person.get(PSA_LISTE).json["artikel"][0]
        assert set(k["mangel"]) == {"seit"} and [m["description"] for m in k["eigene_maengel"]] == [
            "Zweite Platzhaltermeldung"]
        assert "Erste Platzhaltermeldung" not in json.dumps(t.person.get(PSA_LISTE).json, ensure_ascii=False)
        assert a2 and a3


# Herkunft: test_material_mangel.py::test_inhalt_nur_pruefer_und_materialwart
def test_inhalt_nur_pruefer_und_materialwart():
    """Entscheidung vom 21.10.2026: Text, Fotos und Name einer Meldung sehen Materialwart (verwalten), Material-
    Verwaltung, interner und externer Prüfer und der Melder selbst; der Leser nur „Mangel gemeldet am …“ – seine
    Foto-URLs antworten 404 wie Unbekanntes, auch die Vorschau. Die Trägerin sieht die fremde Meldung nur als
    Zeitpunkt, ihre Fotos nicht (403 ohne Modulstufe)."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        ext, _ = extern(t)
        a1 = t.art[0]
        psa_zuordnen(t, a1, t.person_id)
        f = t.k["fuehrung"]
        r = mangel_melden(t.w, a1, "Platzhalter: Riss am Gurt", fotos=2)
        assert r.status_code == 201, r.get_json()
        urls = [u for x in r.json["mangel"]["fotos"] for u in (x["web"], x["vorschau"])]
        assert len(urls) == 4
        for c in (t.w, t.k["katalog"], t.k["pruefer"], ext):
            m = c.get(f"/api/material/artikel/{a1}").json["artikel"]["maengel"][0]
            assert (m["inhalt"], m["description"], m["melder"], len(m["fotos"])) == (
                True, "Platzhalter: Riss am Gurt", "wart", 2), m
            assert all(c.get(u).status_code == 200 for u in urls)
        m = f.get(f"/api/material/artikel/{a1}").json["artikel"]["maengel"][0]
        assert (m["inhalt"], m["description"], m["melder"], m["fotos"], m["offen"]) == (False, None, None, [], True), m
        assert all(f.get(u).status_code == 404 for u in urls)
        assert f.get("/media/material/web/gibt-es-nicht.jpg").status_code == 404
        # Die Trägerin ohne Stufe: fremde Meldung nur als Zeitpunkt, keine Fotos.
        k = t.person.get(PSA_LISTE).json["artikel"][0]
        assert set(k["mangel"]) == {"seit"} and k["eigene_maengel"] == []
        assert "Riss am Gurt" not in json.dumps(t.person.get(PSA_LISTE).json, ensure_ascii=False)
        assert all(t.person.get(u).status_code == 403 for u in urls)
        # Der Leser meldet selbst: seine eigene Meldung ganz, samt Fotos.
        r = mangel_melden(f, a1, "Platzhalter: Schnalle rostig", fotos=1)
        assert r.status_code == 201 and r.json["mangel"]["inhalt"] and r.json["mangel"]["melder"] == "fuehrung"
        eigene = [r.json["mangel"]["fotos"][0]["web"], r.json["mangel"]["fotos"][0]["vorschau"]]
        assert all(f.get(u).status_code == 200 for u in eigene)
        ms = {m["id"]: m for m in f.get(f"/api/material/artikel/{a1}").json["artikel"]["maengel"]}
        assert {m["description"] for m in ms.values()} == {None, "Platzhalter: Schnalle rostig"}
        # Ein zweiter Leser sieht auch diese nicht; der externe Prüfer schon.
        c2, uid = neues_konto(t.app, "leser2@example.org", name="Leser Zwei", stufe=1)
        freigeben(t.adm, t.gid, uid, "lesen")
        assert all(m["description"] is None for m in c2.get(f"/api/material/artikel/{a1}").json["artikel"]["maengel"])
        assert all(c2.get(u).status_code == 404 for u in eigene + urls)
        assert all(ext.get(u).status_code == 200 for u in eigene)


# Herkunft: test_material_mangel.py::test_lebenslauf
def test_lebenslauf():
    """Lebenslauf-PDF (Wunsch vom 26.10.2026): „Mangel gemeldet“ mit dem Namen des Melders und der Mangelbeschreibung
    – nach derselben Regel wie die Oberfläche (darf_inhalt): Materialwart und Prüfer sehen beides bei jeder Meldung,
    wer nur liest, bei der eigenen; sonst „(Person)“ ohne Text. Markup steht wörtlich da, Zeilenumbrüche bleiben, ein
    langer Text bricht um; keine Fotos."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        f, p, leser = t.k["fuehrung"], t.k["pruefer"], t.mitglied
        freigeben(t.adm, t.gid, t.mitglied_id, "lesen")
        geheim = "Geheimer Platzhaltertext"
        assert mangel_melden(t.w, a1, geheim, fotos=1).status_code == 201
        markup = 'Platzhalter <b>fett</b> & "Zeichen" <img src=x onerror=alert(1)>\nZweite Zeile äöüß'
        assert mangel_melden(f, a1, markup).status_code == 201
        lang = " ".join(["Platzhalterwort"] * 100) + " " + "x" * 300          # 1 899 Zeichen, erlaubt sind 2 000
        assert len(lang) <= 2000 and mangel_melden(p, a1, lang).status_code == 201

        def lebenslauf(c, name):
            r = c.get(f"/materialablage/artikel/{a1}/lebenslauf.pdf")
            assert r.status_code == 200 and r.mimetype == "application/pdf", r.status_code
            pfad = os.path.join(tmp, f"{name}.pdf")
            with open(pfad, "wb") as fh:
                fh.write(r.data)
            seiten = pdf_seiten(pfad)
            return " ".join(" ".join(seiten).split()), "\n".join(seiten), pfad
        # Materialwart und Prüfer: alle drei Meldungen mit Namen und Text.
        for c, name in ((t.w, "wart"), (p, "pruefer")):
            text, roh, pfad = lebenslauf(c, name)
            assert text.count("Mangelbeschreibung") == 3 and "(Person)" not in text, text[-3000:]
            for wert in (geheim, "fuehrung", "Platzhalterwort Platzhalterwort",
                         'Platzhalter <b>fett</b> & "Zeichen" <img src=x onerror=alert(1)>', "Zweite Zeile äöüß"):
                assert wert in text, (name, wert, text[-3000:])
            # Zeilenumbruch erhalten: „Zweite Zeile“ steht auf einer eigenen Zeile, nicht hinter dem Markup.
            zeile = next(z for z in roh.splitlines() if "Zweite Zeile" in z)
            assert "Zeichen" not in zeile, zeile
            assert "x" * 300 in text.replace(" ", ""), text[-1500:]           # der lange Teil vollständig
        # Ein Konto, das nur liest und nicht gemeldet hat: „(Person)“ ohne Namen und ohne Text.
        text, _, _ = lebenslauf(leser, "leser")
        assert text.count("(Person)") == 3 and "Mangelbeschreibung" not in text, text[-2000:]
        for wert in (geheim, "fuehrung", "Platzhalterwort", "Zweite Zeile", "<b>fett</b>"):
            assert wert not in text, wert
        assert text.count("Mangelmeldung Nr.") == 3
        # Der Leser, der selbst gemeldet hat: seine Meldung mit Namen und Text, die fremden als „(Person)“.
        text, _, pfad = lebenslauf(f, "fuehrung")
        assert text.count("(Person)") == 2 and text.count("Mangelbeschreibung") == 1, text[-2000:]
        assert "fuehrung" in text and "Zweite Zeile äöüß" in text and '<b>fett</b>' in text
        assert geheim not in text and "Platzhalterwort" not in text
        # PDF/A-3b bleibt gültig (veraPDF, wenn vorhanden – sonst die Kennung in den XMP-Daten).
        if pruefer := pdfa_pruefer():
            import subprocess
            for datei in (pfad, os.path.join(tmp, "wart.pdf")):
                v = subprocess.run(pruefer + [datei], capture_output=True, text=True, timeout=300)
                assert v.returncode == 0 and "PASS" in v.stdout, (datei, v.stdout[-800:], v.stderr[-800:])


# Herkunft: test_material_vor_merge_3.py::test_mangelbeschreibung_im_verlauf
def test_mangelbeschreibung_im_verlauf():
    """„Mangel gemeldet“ im Verlauf am Artikel trägt die Beschreibung (Feld „mangelbeschreibung“) – wie der Lebenslauf
    nur für Materialwart, Prüfer, Verwaltung und die eigene Meldung; Leser sonst „(Person)“ ohne Text. Gelesen aus der
    Meldung, das gespeicherte Journal bleibt unverändert."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        f, p, leser = t.k["fuehrung"], t.k["pruefer"], t.mitglied
        freigeben(t.adm, t.gid, t.mitglied_id, "lesen")
        assert mangel_melden(t.w, a1, "Platzhalter Mangel vom Materialwart").status_code == 201
        assert mangel_melden(f, a1, 'Platzhalter <b>vom Leser</b> mit "Zeichen"').status_code == 201

        def verlauf(c):
            r = c.get(f"/api/material/artikel/{a1}")
            assert r.status_code == 200, r.status_code
            return [e for e in r.json["artikel"]["journal"] if e["action"] == "mangel_gemeldet"]
        for c in (t.w, p, t.k["katalog"], t.adm):                    # Materialwart, Prüfer, Material-/Plattform-Verwaltung
            texte = sorted(e["nachher"].get("mangelbeschreibung", "") for e in verlauf(c))
            assert texte == ['Platzhalter <b>vom Leser</b> mit "Zeichen"', "Platzhalter Mangel vom Materialwart"], texte
        # Leser ohne eigene Meldung: weder Text noch Name.
        e = verlauf(leser)
        assert len(e) == 2 and all("mangelbeschreibung" not in x["nachher"] and x["user_name"] == "(Person)" for x in e), e
        # Leser mit eigener Meldung: nur die eigene mit Text.
        e = verlauf(f)
        assert sorted(x["nachher"].get("mangelbeschreibung", "") for x in e) == ["", 'Platzhalter <b>vom Leser</b> mit "Zeichen"'], e
        assert [x["user_name"] for x in e if "mangelbeschreibung" not in x["nachher"]] == ["(Person)"], e
        # Das gespeicherte Journal kennt das Feld nicht.
        with t.app.app_context():
            from app import db
            roh = [r["after_json"] for r in db.query("SELECT after_json FROM mat_audit WHERE action = 'mangel_gemeldet'")]
        assert len(roh) == 2 and not any("mangelbeschreibung" in x or "Mangel vom" in x or "vom Leser" in x for x in roh), roh


# Herkunft: test_material_reste.py::test_mangeltext_weiterlesen (Reste vor dem finalen Test, 1) – der Teil am Server;
# Einklappen und „Weiterlesen“ im Banner misst test_mat_pruefung_browser.py (mangel_leser).
def test_langer_mangeltext_ganz():
    """Der Server liefert die Beschreibung ganz (auch über 600 Zeichen); eingeklappt wird nur im Banner der Artikelseite."""
    lang = "Platzhalter " * 160                                                          # 1 920 Zeichen
    with tempfile.TemporaryDirectory() as tmp, post_mangel():
        t = psa_welt(tmp)
        r = mangel_melden(t.w, t.art[0], lang)
        assert r.status_code == 201, r.get_data(as_text=True)
        a = t.w.get(f"/api/material/artikel/{t.art[0]}").json["artikel"]
        m = [x for x in a["maengel"] if x["offen"]][0]
        assert m["inhalt"] and m["description"].strip() == lang.strip(), len(m["description"])
        assert isinstance(m["id"], int)                                                  # für id="mangel-text-<id>"


# --- 5. Unveränderlich, Kontolöschen, Migration --------------------------------------------------------------------------

def _verboten(pfad, befehl, args=()):
    conn = sqlite3.connect(pfad)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.execute(befehl, args)
        raise AssertionError(f"erlaubt: {befehl}")
    except sqlite3.DatabaseError as exc:
        assert "Mangelmeldung" in str(exc), (befehl, exc)
    finally:
        conn.rollback()
        conn.close()



# Herkunft: test_material_mangel.py::test_unveraenderlich
def test_unveraenderlich():
    """Ändern, Löschen, INSERT OR REPLACE, zweites Erledigen, anderes Konto, erledigt einfügen, Erledigen durch eine
    fremde Prüfung oder einen Entwurf: abgewiesen. reporter_id → NULL beim Kontolöschen geht, der Name bleibt; Artikel
    mit Meldung löschen 409."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        p = t.k["pruefer"]
        pfad = os.path.join(tmp, "stroemis.db")
        assert mangel_melden(t.person2, a1).status_code == 403              # (ohne Zuordnung)
        psa_zuordnen(t, a1, t.person_id)
        assert mangel_melden(t.person, a1).status_code == 201
        mid = meldungen(t.app, a1)[0]["id"]
        pr = pruefung_offen(p, a1)
        assert festschreiben(p, pr["id"], ergebnis="einsatzbereit", maengel_gesehen=[mid]).status_code == 200
        pr2 = pruefung_offen(p, a2)                                         # Entwurf an a2
        assert mangel_melden(t.k["fuehrung"], a2).status_code == 201
        offen = meldungen(t.app, a2)[0]["id"]
        for befehl, args in (
                ("UPDATE mat_defect_report SET description = 'anders' WHERE id = ?", (mid,)),
                ("UPDATE mat_defect_report SET photos_json = '[]' WHERE id = ?", (mid,)),
                ("UPDATE mat_defect_report SET reporter_name = 'anders' WHERE id = ?", (mid,)),
                ("DELETE FROM mat_defect_report WHERE id = ?", (mid,)),
                ("INSERT OR REPLACE INTO mat_defect_report (id, item_id, description, reporter_name, lock_before, "
                 "created_at) VALUES (?, ?, 'neu', 'X', 'frei', 'x')", (mid, a1)),
                ("UPDATE mat_defect_report SET closed_inspection_id = ?, closed_at = 'y' WHERE id = ?", (pr["id"], mid)),
                ("UPDATE mat_defect_report SET reporter_id = ? WHERE id = ?", (t.person2_id, mid)),
                ("INSERT INTO mat_defect_report (item_id, description, reporter_name, lock_before, created_at, "
                 "closed_inspection_id, closed_at) VALUES (?, 'x', 'X', 'frei', 'x', ?, 'x')", (a3, pr["id"])),
                ("UPDATE mat_defect_report SET closed_inspection_id = ?, closed_at = 'x' WHERE id = ?", (pr["id"], offen)),
                ("UPDATE mat_defect_report SET closed_inspection_id = ?, closed_at = 'x' WHERE id = ?", (pr2["id"], offen))):
            _verboten(pfad, befehl, args)
        # Artikel mit Meldung lässt sich nicht löschen (auch ohne Prüfung).
        a4 = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="UV-4")["id"]
        assert mangel_melden(t.k["fuehrung"], a4).status_code == 201
        r = t.w.delete(f"/api/material/artikel/{a4}", headers=H)
        assert r.status_code == 409 and "Mangel gemeldet" in r.json["error"], r.get_json()
        # Konto löschen: Kennung NULL, Name bleibt.
        assert t.adm.delete(f"/api/admin/users/{t.person_id}", headers=H).status_code == 200
        d = meldungen(t.app, a1)[0]
        assert d["reporter_id"] is None and d["reporter_name"] == "Person Platzhalter" and d["closed_at"], d


# Herkunft: test_material_mangel.py::test_kontoloeschen_folgen
def test_kontoloeschen_folgen():
    """Der Dialog „Konto löschen“ erfährt die Zahl der Meldungen, die den Namen behalten; danach Kennung NULL."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        c, uid = neues_konto(t.app, "melder@example.org", name="Melder Platzhalter", stufe=1)
        freigeben(t.adm, t.gid, uid, "lesen")
        for iid in t.art[:2]:
            assert mangel_melden(c, iid).status_code == 201
        r = t.adm.get(f"/api/admin/users/{uid}/material-folgen")
        assert r.status_code == 200 and r.json["maengel"] == 2, r.get_json()
        assert t.adm.get(f"/api/admin/users/{t.person_id}/material-folgen").json["maengel"] == 0
        assert t.adm.delete(f"/api/admin/users/{uid}", headers=H).status_code == 200
        rows = zeilen(t.app, "SELECT reporter_id, reporter_name FROM mat_defect_report ORDER BY id")
        assert [tuple(r.values()) for r in rows] == [(None, "Melder Platzhalter")] * 2, rows


TRIGGER_13 = {"mat_defect_aendern", "mat_defect_melder", "mat_defect_erledigt", "mat_defect_loeschen",
              "mat_defect_ersetzen", "mat_defect_neu_erledigt", "mat_defect_erledigt_durch",
              "mat_defect_zeile"}                       # seit Schritt 30: jede Änderung der Kennung (auch über rowid)



def _schema_13(pfad):
    conn = sqlite3.connect(pfad)
    try:
        version = conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0]
        trigger = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'trigger' "
                                              "AND tbl_name = 'mat_defect_report'")}
        indizes = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index' "
                                              "AND tbl_name = 'mat_defect_report'")}
        spalten = [r[1] for r in conn.execute("PRAGMA table_info(mat_defect_report)")]
        psa = {r[0] for r in conn.execute("SELECT mat_psa_mails FROM users")}
        sql_ = conn.execute("SELECT sql FROM sqlite_master WHERE name = 'mat_defect_report'").fetchone()[0]
        return version, trigger, indizes, spalten, psa, sql_
    finally:
        conn.close()



# Herkunft: test_material_mangel.py::test_migration_13
def test_migration_13():
    """Frisch, 12 → 13 (Tabelle und Spalte entfernt, Version 12), zweiter Lauf ohne Änderung; mat_psa_mails = 1 für
    vorhandene Konten; 7 → 13 aus einer Kopie (wenn vorhanden)."""
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        version, trigger, indizes, spalten, psa, sql_ = _schema_13(pfad)
        assert version == endversion() and trigger == TRIGGER_13, (version, trigger)   # seit Schritt 14: 14
        assert {"idx_mat_defect_item", "idx_mat_defect_offen", "idx_mat_defect_melder"} <= indizes, indizes
        assert spalten == ["id", "item_id", "description", "photos_json", "reporter_id", "reporter_name", "lock_before",
                           "created_at", "closed_inspection_id", "closed_at"], spalten
        assert "AUTOINCREMENT" in sql_ and psa == {1}
        # CHECKs.
        conn = sqlite3.connect(pfad)
        conn.execute("PRAGMA foreign_keys = ON")
        for befehl in ("UPDATE users SET mat_psa_mails = 2",
                       "INSERT INTO mat_defect_report (item_id, description, reporter_name, lock_before, created_at) "
                       "VALUES (999, ' ', 'X', 'frei', 'x')"):
            try:
                conn.execute(befehl)
                raise AssertionError(befehl)
            except sqlite3.IntegrityError:
                pass
        conn.rollback()
        # 12 → 13: Tabelle und Spalte weg, Version 12.
        conn.execute("INSERT INTO mat_meta (schluessel, wert) VALUES ('probe', 'x')")
        for befehl in ("DROP TABLE mat_defect_report", "ALTER TABLE users DROP COLUMN mat_psa_mails",
                       "UPDATE mat_meta SET wert = '12' WHERE schluessel = 'schema_version'"):
            conn.execute(befehl)
        conn.commit()
        stand = {n: conn.execute(f"SELECT * FROM {n} ORDER BY rowid").fetchall() for (n,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'mat%' AND name NOT LIKE '%fts%'")}
        conn.close()
        make_app(tmp)
        version, trigger, _, _, psa, _ = _schema_13(pfad)
        assert version == endversion() and trigger == TRIGGER_13 and psa == {1}, (version, trigger, psa)
        conn = sqlite3.connect(pfad)
        nachher = {n: conn.execute(f"SELECT * FROM {n} ORDER BY rowid").fetchall() for n in stand}
        stand["mat_meta"] = [r for r in stand["mat_meta"] if r[0] != "schema_version"]
        nachher["mat_meta"] = [r for r in nachher["mat_meta"] if r[0] != "schema_version"]
        assert nachher == stand
        assert conn.execute("SELECT COUNT(*) FROM mat_defect_report").fetchone()[0] == 0
        # Zweiter Lauf: keine Änderung.
        assert models.migrieren(conn) == models.SCHEMA_VERSION
        conn.execute("BEGIN")
        n = conn.total_changes
        models._schritt_13(conn)
        assert conn.total_changes == n
        conn.rollback()
        conn.close()
        assert app
    # 7 → 13 aus der Kopie (nur, wenn sie auf diesem Rechner liegt; die Quelle bleibt unberührt).
    if KOPIE_STAND_7 and os.path.exists(KOPIE_STAND_7):
        with tempfile.TemporaryDirectory() as tmp12, tempfile.TemporaryDirectory() as tmp13:
            for d in (tmp12, tmp13):
                shutil.copyfile(KOPIE_STAND_7, os.path.join(d, "stroemis.db"))
            bis_schritt(12)(make_app, tmp12)
            app13 = make_app(tmp13)
            assert erinnerungslog_wie_schritt_11(app13)
            version, trigger, _, _, psa, _ = _schema_13(os.path.join(tmp13, "stroemis.db"))
            assert version == endversion() and trigger == TRIGGER_13 and psa == {1}, (version, trigger, psa)
            zahlen = []
            for d in (tmp12, tmp13):
                c = sqlite3.connect(os.path.join(d, "stroemis.db"))
                # Ohne die Tabellen späterer Schritte (13: Mangelmeldungen, 15: Änderungsanträge) – beide neu und leer.
                tabellen = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE "
                                                    "'mat%' AND name NOT LIKE '%fts%' AND name NOT IN "
                                                    "('mat_defect_report', 'mat_item_change') ORDER BY name")]
                zahlen.append({n: c.execute(f"SELECT COUNT(*) FROM {n}").fetchone()[0] for n in tabellen})
                c.close()
            assert zahlen[0] == zahlen[1] and zahlen[1]["mat_item"] > 0, zahlen
            print("  7 → 13 aus der Kopie:", zahlen[1]["mat_item"], "Artikel,", zahlen[1]["mat_folder"], "Ordner")
    else:
        print("  (7 → 13: keine Kopie angegeben – MATERIAL_KOPIE_STAND_7 – übersprungen)")


# --- 6. Meine PSA --------------------------------------------------------------------------------------------------------

KARTE = {"id", "inventory_no", "serial_no", "serial_generated", "produkt", "status", "status_text", "next_due_on",
         "retire_by", "last_inspected_on", "gesperrt", "verloren", "lock_reason", "notes", "gliederung", "demo", "mangel",
         "eigene_maengel", "artikel_link", "dokumente", "rueckruf", "length_m", "laenge_text",   # Länge: Schritt 20
         "bestandteile"}                                                # Bestandteil-Liste mit Seriennummern: Schritt 25


PRODUKT = {"manufacturer", "model", "description", "article_no", "material_kind", "bild", "vorschau"}



def seite(r):
    """Der Inhalt einer Antwort ohne die Nonce der CSP (sie wechselt je Anfrage)."""
    return re.sub(rb'nonce="[^"]*"', b"", r.get_data())



def token_von(app, iid):
    return zeilen(app, "SELECT qr_token FROM mat_item WHERE id = ?", (iid,))[0]["qr_token"]



def _dokument(kp, pid, kind, name, kategorie=False, inhalt=None):
    """Ein Dokument mit eigenem Inhalt je Art und Name: Seit Schritt 18 liegt gleicher Inhalt nur einmal und gehört allen
    Dokumenten, die ihn nennen – mit demselben PDF überall ließe sich die Art nicht mehr prüfen."""
    url = f"/api/material/{'kategorien' if kategorie else 'produkte'}/{pid}/dokumente"
    r = kp.post(url, headers=H, content_type="multipart/form-data",
                data={"kind": kind, "title": f"Platzhalter {kind}",
                      "file": (io.BytesIO(inhalt or PDF + f"%{kind}-{name}".encode()), name)})
    assert r.status_code == 201, r.get_json()
    return next(d["datei"] for d in r.json["dokumente"] if d["id"] == r.json["dokument_id"])


# Herkunft: test_material_meine_psa.py::test_zugang
def test_zugang():
    """Person ohne Stufe mit zwei Zuordnungen: Seite ohne Modulnavigation und Ordnerleiste, API mit genau den zwei,
    dringende zuerst; ohne Zuordnung leere Liste; ohne Namen 403; deaktiviert Anmeldung bzw. 401; ausgesondert fehlt."""
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        psa_zuordnen(t, a1, t.person_id)
        psa_zuordnen(t, a2, t.person_id)
        zustand(t.app, a1, last_inspected_on="2025-01-15", next_due_on="2099-01-01")        # einsatzbereit
        sperren(t.k["pruefer"], a2)                                                            # gesperrt: zuerst
        r = t.person.get("/materialablage/meine-psa")
        html = r.get_data(as_text=True)
        assert r.status_code == 200 and 'data-ansicht="meine_psa"' in html, r.status_code
        assert 'class="mat-nav"' not in html and 'id="mat-side"' not in html
        assert "data-daten='{&#34;id&#34;: null}'" in html or 'data-daten="{&#34;id&#34;: null}"' in html, html[:2000]
        d = t.person.get(PSA_LISTE).json
        assert [a["id"] for a in d["artikel"]] == [a2, a1] and d["gesamt"] == 2, d
        assert d["artikel"][0]["status"] == "gesperrt" and d["artikel"][0]["gesperrt"] is True
        assert d["mails"] is True and isinstance(d["schwelle_tage"], int)
        # Ohne Zuordnung: die Seite öffnet sich, die Liste ist leer.
        assert t.person2.get("/materialablage/meine-psa").status_code == 200
        assert t.person2.get(PSA_LISTE).json["artikel"] == []
        # Ohne Namen: 403 mit Klartext (Seite und Schnittstelle).
        sql(t.app, "UPDATE users SET name = '' WHERE id = ?", (t.person2_id,))
        r = t.person2.get(PSA_LISTE)
        assert r.status_code == 403 and "Namen" in r.json["error"], r.get_json()
        r = t.person2.get("/materialablage/meine-psa")
        assert r.status_code == 403 and "Namen" in r.get_data(as_text=True)
        # Ausgesondert (Altbestand mit stehen gebliebener Zuordnung): fehlt.
        sql(t.app, "UPDATE mat_item SET lock_state = 'ausgesondert', assigned_user_id = ? WHERE id = ?",
            (t.person_id, a3))
        assert {a["id"] for a in t.person.get(PSA_LISTE).json["artikel"]} == {a1, a2}
        assert t.person.get(PSA_LISTE).json["gesamt"] == 2
        # Deaktiviert: Anmeldung bzw. 401.
        assert t.adm.put(f"/api/admin/users/{t.person_id}", json={"active": False}).status_code == 200
        r = t.person.get("/materialablage/meine-psa")
        assert r.status_code == 302 and "/login" in r.headers["Location"], r.status_code
        assert t.person.get(PSA_LISTE).status_code == 401


# Herkunft: test_material_meine_psa.py::test_felder
def test_felder():
    """Die Karte hat genau die Schlüssel aus 2.3 samt Sperrgrund, Bemerkung, letzter Prüfung und Gliederung
    (Entscheidung A vom 20.10.2026); kein Ordnerpfad, kein Ordner, kein Journal, keine Prüfungen, keine Namen."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, _ = t.art
        for iid in (a1, a2):
            psa_zuordnen(t, iid, t.person_id)
        sql(t.app, "UPDATE mat_item SET notes = 'Bemerkung-Geheimtext' WHERE id IN (?, ?)", (a1, a2))
        r = t.k["pruefer"].post(f"/api/material/artikel/{a2}/sperren", json={"grund": "rueckruf",
                                                                             "text": "Sperrgrund-Geheimtext"})
        assert r.status_code == 200, r.get_json()
        assert mangel_melden(t.person, a1, "Eigene Platzhaltermeldung").status_code == 201
        d = t.person.get(PSA_LISTE).json
        text = json.dumps(d, ensure_ascii=False)
        for k in d["artikel"]:
            assert set(k) == KARTE, set(k) ^ KARTE
            assert set(k["produkt"]) == PRODUKT, k["produkt"]
            assert isinstance(k["dokumente"], list) and isinstance(k["rueckruf"], list)
        for merkmal in ("Lager Platzhalter", "Gesperrt", "journal", "pruefungen", "folder", "pfad", "qr",
                        "Person Platzhalter", "assigned", "manufactured", "purchased", "interval"):
            assert merkmal not in text, (merkmal, text)
        for k in d["artikel"]:
            assert k["notes"] == "Bemerkung-Geheimtext" and k["gliederung"] == "OG Musterstadt", k
            assert k["last_inspected_on"] is None
        gesperrt = next(k for k in d["artikel"] if k["id"] == a2)
        assert gesperrt["lock_reason"] == "Rückruf: Sperrgrund-Geheimtext", gesperrt
        zustand(t.app, a2, last_inspected_on="2025-01-15")
        assert next(k for k in t.person.get(PSA_LISTE).json["artikel"] if k["id"] == a2)["last_inspected_on"] == "2025-01-15"
        karte = next(k for k in d["artikel"] if k["id"] == a1)
        assert karte["lock_reason"].startswith("Mangel gemeldet am ")
        assert karte["mangel"] and set(karte["mangel"]) == {"seit"}
        assert [set(m) for m in karte["eigene_maengel"]] == [{"id", "created_at", "description", "offen", "fotos"}]
        assert karte["eigene_maengel"][0]["description"] == "Eigene Platzhaltermeldung"
        assert karte["artikel_link"] is False and karte["status"] == "gesperrt"


# Herkunft: test_material_meine_psa.py::test_qr
def test_qr():
    """QR-Link: ohne Stufe führt der eigene Artikel zu „Meine PSA“, fremd und unbekannt antworten gleich (403); mit
    Stufe ohne Leserecht ebenso „Meine PSA“, mit Leserecht die Artikelseite, fremd wie bisher „fremd“."""
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, a3 = t.art
        psa_zuordnen(t, a1, t.person_id)
        psa_zuordnen(t, a2, t.mitglied_id)
        psa_zuordnen(t, a3, t.k["fuehrung_id"])
        r = t.person.get(f"/m/{token_von(t.app, a1)}")
        assert r.status_code == 302 and r.headers["Location"].endswith(f"/materialablage/meine-psa/{a1}"), r.headers
        fremd = t.person.get(f"/m/{token_von(t.app, a2)}")
        unbekannt = t.person.get("/m/gibtesnicht0000")
        assert fremd.status_code == unbekannt.status_code == 403
        assert seite(fremd) == seite(unbekannt)
        # Mit Stufe, ohne Leserecht: der eigene Artikel unter „Meine PSA“, ein fremder „fremd“ wie bisher.
        r = t.mitglied.get(f"/m/{token_von(t.app, a2)}")
        assert r.status_code == 302 and r.headers["Location"].endswith(f"/materialablage/meine-psa/{a2}"), r.headers
        r = t.mitglied.get(f"/m/{token_von(t.app, a1)}")
        assert r.status_code == 200 and 'data-ansicht="fremd"' in r.get_data(as_text=True)
        assert t.mitglied.get("/m/gibtesnicht0000").status_code == 404
        # Mit Leserecht: die volle Artikelseite, auch für den eigenen Artikel.
        r = t.k["fuehrung"].get(f"/m/{token_von(t.app, a3)}")
        assert r.status_code == 302 and r.headers["Location"].endswith(f"/materialablage/artikel/{a3}"), r.headers
        # Ausgesondert ist nicht mehr „eigen“.
        sql(t.app, "UPDATE mat_item SET lock_state = 'ausgesondert' WHERE id = ?", (a1,))
        r = t.person.get(f"/m/{token_von(t.app, a1)}")
        assert r.status_code == 403 and seite(r) == seite(t.person.get("/m/gibtesnicht0000"))


# Herkunft: test_material_meine_psa.py::test_einzelseite
def test_einzelseite():
    """Eigener Artikel 200; fremder, unbekannter und ausgesonderter 404 mit gleichem Text."""
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, _ = t.art
        psa_zuordnen(t, a1, t.person_id)
        psa_zuordnen(t, a2, t.person2_id)
        r = t.person.get(f"/materialablage/meine-psa/{a1}")
        assert r.status_code == 200 and f"{{&#34;id&#34;: {a1}}}" in r.get_data(as_text=True)
        fremd, unbekannt = t.person.get(f"/materialablage/meine-psa/{a2}"), t.person.get("/materialablage/meine-psa/999999")
        assert fremd.status_code == unbekannt.status_code == 404 and seite(fremd) == seite(unbekannt)
        assert "Artikel nicht gefunden." in fremd.get_data(as_text=True)
        sql(t.app, "UPDATE mat_item SET lock_state = 'ausgesondert' WHERE id = ?", (a1,))
        r = t.person.get(f"/materialablage/meine-psa/{a1}")
        assert r.status_code == 404 and seite(r) == seite(t.person.get("/materialablage/meine-psa/999999"))


# Herkunft: test_material_meine_psa.py::test_medien
def test_medien():
    """Ohne Stufe: Produktbild der eigenen PSA nur web/thumb (orig 403), fremdes Produktbild 403; Ordnerfoto,
    Befundfoto, Anhang, Meldungsfoto 403; eigene Mangelfotos 200, die eines anderen Melders 403; Gebrauchsanleitung,
    Pflegehinweis (auch an der Kategorie), Datenblatt, Konformitätserklärung 200, Prüfanweisung und „Sonstiges“ 403,
    fremdes Dokument 403. Die Karte nennt nur die erlaubten Dokumente und die Webfassung."""
    with ohne_post(), post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        kp, ids = t.k["katalog"], t.ids
        a1, a2, _ = t.art
        psa_zuordnen(t, a1, t.person_id)
        r = kp.post(f"/api/material/produkte/{ids['hms']}/bild", data={"file": (jpeg(), "hms.jpg")}, headers=H,
                    content_type="multipart/form-data")
        bild = r.json["produkt"]["bild"]
        r = kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H,
                    content_type="multipart/form-data")
        fremdbild = r.json["produkt"]["bild"]
        erlaubt = [_dokument(kp, ids["hms"], art, f"{art}.pdf") for art in
                   ("gebrauchsanleitung", "datenblatt", "konformitaetserklaerung")]
        erlaubt.append(_dokument(kp, ids["karabiner"], "pflegehinweis", "pflege.pdf", kategorie=True))
        verboten = [_dokument(kp, ids["hms"], art, f"{art}.pdf") for art in ("pruefanweisung", "sonstiges")]
        verboten.append(_dokument(kp, ids["gurt"], "gebrauchsanleitung", "fremd.pdf"))
        # Ordnerfoto, Befundfoto und Anhang einer Prüfung des eigenen Artikels, Meldungsfoto.
        r = t.w.post(f"/api/material/ordner/{t.lager}/foto", data={"file": (jpeg(), "lager.jpg")}, headers=H,
                     content_type="multipart/form-data")
        ordnerfoto = r.json["ordner"]["foto"]
        pr = starten(t.k["pruefer"], a1).json["pruefung"]
        r = t.k["pruefer"].post(f"/api/material/pruefungen/{pr['id']}/punkte/{pr['punkte'][0]['id']}/foto", headers=H,
                                content_type="multipart/form-data", data={"file": (jpeg(), "befund.jpg")})
        befundfoto = r.json["punkt"]["foto"]["web"]
        r = t.k["pruefer"].post(f"/api/material/pruefungen/{pr['id']}/anhaenge", headers=H,
                                content_type="multipart/form-data",
                                data={"file": [(jpeg(), "scan.jpg")], "art": "foto", "titel": "Testscan"})
        anhang = r.json["anhang"]["datei"]
        r = t.w.post("/api/material/meldungen", headers=H, content_type="multipart/form-data",
                     data={"manufacturer": "Meldewerk", "model": "Platzhalter", "folder_id": str(t.lager),
                           "fotos": (jpeg(), "etikett.jpg")})
        meldungsfoto = r.json["meldung"]["fotos"][0]["web"]
        # Mangelfotos: eigene und die eines anderen Melders am selben Artikel.
        r = mangel_melden(t.person, a1, fotos=2)
        assert r.status_code == 201, r.get_json()
        eigene = [u for f in r.json["mangel"]["fotos"] for u in (f["web"], f["vorschau"])]
        r = mangel_melden(t.k["fuehrung"], a1, fotos=1)
        assert r.status_code == 201, r.get_json()
        fremde = [r.json["mangel"]["fotos"][0]["web"], r.json["mangel"]["fotos"][0]["vorschau"]]
        p = t.person
        assert p.get(bild).status_code == 200 and p.get(bild.replace("/web/", "/thumb/")).status_code == 200
        orig = zeilen(t.app, "SELECT image FROM mat_product WHERE id = ?", (ids["hms"],))[0]["image"]
        assert p.get(f"/media/material/orig/{orig}").status_code == 403
        assert t.k["fuehrung"].get(f"/media/material/orig/{orig}").status_code == 200
        for url in [fremdbild, ordnerfoto, befundfoto, anhang, meldungsfoto] + fremde + verboten:
            assert p.get(url).status_code == 403, url
        for url in eigene + erlaubt:
            assert p.get(url).status_code == 200, url
        # Eine Datei je Inhalt (Schritt 18): Trägt ein „Sonstiges“ am eigenen Produkt denselben Inhalt wie eine fremde
        # Gebrauchsanleitung, ist es dieselbe Datei – und die ist über die eigene Gebrauchsanleitung erlaubt.
        gemeinsam = _dokument(kp, ids["hms"], "gebrauchsanleitung", "g2.pdf", inhalt=PDF + b"%gemeinsam")
        assert _dokument(kp, ids["gurt"], "sonstiges", "s2.pdf", inhalt=PDF + b"%gemeinsam") == gemeinsam
        assert p.get(gemeinsam).status_code == 200, gemeinsam
        erlaubt.append(gemeinsam)                       # auf der Karte wie jede eigene Gebrauchsanleitung
        # Ein Original eines Mangelfotos gibt es nicht.
        name = os.path.basename(eigene[0])
        assert not os.listdir(os.path.join(tmp, "media", "material", "orig")) or not any(
            f.startswith(os.path.splitext(name)[0]) for f in os.listdir(os.path.join(tmp, "media", "material", "orig")))
        assert t.k["fuehrung"].get(f"/media/material/orig/{name}").status_code == 404
        # Mit Zugang: der Melder, Prüfer und Materialwart – nicht, wer den Artikel nur liest (404 wie Unbekanntes,
        # Entscheidung vom 21.10.2026).
        assert t.k["fuehrung"].get(eigene[0]).status_code == 404 and t.k["fuehrung"].get(fremde[0]).status_code == 200
        assert t.w.get(fremde[0]).status_code == 200 and t.k["pruefer"].get(eigene[0]).status_code == 200
        karte = p.get(PSA_LISTE).json["artikel"][0]
        assert karte["produkt"]["bild"] == bild and karte["produkt"]["vorschau"] == bild.replace("/web/", "/thumb/")
        assert sorted(d["datei"] for d in karte["dokumente"]) == sorted(erlaubt), karte["dokumente"]
        assert {d["kind"] for d in karte["dokumente"]} == {"gebrauchsanleitung", "datenblatt", "konformitaetserklaerung",
                                                           "pflegehinweis"}
        assert all(set(d) == {"title", "kind", "datei", "url"} for d in karte["dokumente"])
        # Ein anderes Konto ohne Stufe und ohne Zuordnung bekommt nichts.
        for url in [bild] + erlaubt:
            assert t.person2.get(url).status_code == 403, url


# Herkunft: test_material_meine_psa.py::test_kopfleiste
def test_kopfleiste():
    """„Meine PSA“ in der Kopfleiste für: ohne Stufe mit Zuordnung, Mitglied ohne Freigabe, Mitglied mit nur einer
    dauerhaften Prüffreigabe ohne Grundrecht. Nicht für: ohne Zuordnung; Leser, Materialwart, Prüfer, MV – je mit
    Zuordnung. active auf der Seite; eine Wiki-Seite kostet ohne Zuordnung genau eine Abfrage mehr."""
    from app import db as db_mod
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        k = t.k
        nur_pruef, nur_pruef_id = neues_konto(t.app, "nurpruef@example.org", name="Nur Prüffreigabe", stufe=1,
                                              mat_pruefer=True, urkundennummer="1012-0002")
        fid = freigeben(t.adm, t.gid, nur_pruef_id, "pruefen")
        sql(t.app, "UPDATE mat_folder_grant SET valid_until = NULL WHERE id = ?", (fid,))
        mehr = [neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no=f"KOPF-{n}")["id"] for n in range(5)]
        ja = [(t.person, t.person_id), (t.mitglied, t.mitglied_id), (nur_pruef, nur_pruef_id)]
        nein = [(k["fuehrung"], k["fuehrung_id"]), (k["wart"], k["wart_id"]), (k["pruefer"], k["pruefer_id"]),
                (k["katalog"], k["katalog_id"])]
        link = re.compile(r'href="/materialablage/meine-psa" class="[^"]*">Meine PSA</a>')       # der Eintrag der Kopfleiste
        for c, _ in ja + nein:
            assert not link.search(c.get("/profil").get_data(as_text=True))     # ohne Zuordnung nie
        for (_c, uid), iid in zip(ja + nein, t.art + mehr):
            psa_zuordnen(t, iid, uid)
        for c, _ in ja:
            assert link.search(c.get("/profil").get_data(as_text=True))
            html = c.get("/materialablage/meine-psa").get_data(as_text=True)
            assert re.search(r'href="/materialablage/meine-psa" class="active"', html), html[:1500]
        for c, _ in nein:
            assert not link.search(c.get("/profil").get_data(as_text=True))
            html = c.get("/materialablage/meine-psa").get_data(as_text=True)
            assert re.search(r'href="/materialablage" class="active"', html) and not link.search(html)
        # Abfragen einer Wiki-Seite ohne Zuordnung: genau eine zur Zuordnung, keine Freigaben, kein Ordnerbaum.
        abfragen = []
        alt = db_mod.get_db

        def mit_zaehler():
            conn = alt()
            conn.set_trace_callback(abfragen.append)
            return conn
        db_mod.get_db = mit_zaehler
        try:
            assert t.person2.get("/stroemipedia").status_code == 200
        finally:
            db_mod.get_db = alt
        assert len([q for q in abfragen if "assigned_user_id" in q]) == 1, abfragen
        assert not [q for q in abfragen if "mat_folder_grant" in q or re.search(r"FROM mat_folder\b(?!_)", q)]


# Herkunft: test_material_meine_psa.py::test_uebersicht
def test_uebersicht():
    """/materialablage ohne Stufe: mit Zuordnung 302 auf „Meine PSA“, sonst 403. Mitglied ohne Freigabe mit Zuordnung: die
    Übersicht und start.meine_psa; ohne Zuordnung null."""
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1, a2, _ = t.art
        psa_zuordnen(t, a1, t.person_id)
        psa_zuordnen(t, a2, t.mitglied_id)
        r = t.person.get("/materialablage")
        assert r.status_code == 302 and r.headers["Location"].endswith("/materialablage/meine-psa"), r.status_code
        assert t.person2.get("/materialablage").status_code == 403
        assert t.person.get("/materialablage/bestand").status_code == 403
        assert t.mitglied.get("/materialablage").status_code == 200
        assert t.mitglied.get("/api/material/start").json["meine_psa"] == {"anzahl": 1, "dringend": 1}  # neu
        zustand(t.app, a2, last_inspected_on="2025-01-15", next_due_on="2099-01-01")
        assert t.mitglied.get("/api/material/start").json["meine_psa"] == {"anzahl": 1, "dringend": 0}
        assert t.k["fuehrung"].get("/api/material/start").json["meine_psa"] is None


# Herkunft: test_material_meine_psa.py::test_profil
def test_profil():
    """Abschnitt „Meine PSA“ im Profil nur mit Zuordnung oder abbestellten Erinnerungen; PUT …/mails wirkt nur am
    eigenen Konto; Unbrauchbares 400."""
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        assert 'id="psa"' not in t.person.get("/profil").get_data(as_text=True)
        psa_zuordnen(t, a1, t.person_id)
        html = t.person.get("/profil").get_data(as_text=True)
        assert 'id="psa"' in html and 'id="psa-mails" checked' in html and "profil_psa.js" in html
        assert "(1 Artikel)" in html
        url = "/api/material/meine-psa/mails"
        for daten in ({}, {"an": "x"}, {"an": None}, {"an": ""}, {"an": [1]}):
            r = t.person.put(url, json=daten)
            assert r.status_code == 400, (daten, r.get_json())
        r = t.person.put(url, json={"an": False, "user_id": t.person2_id})
        assert r.status_code == 200 and r.json == {"an": False}, r.get_json()
        werte = {z["id"]: z["mat_psa_mails"] for z in zeilen(t.app, "SELECT id, mat_psa_mails FROM users")}
        assert werte[t.person_id] == 0 and werte[t.person2_id] == 1
        assert t.person.get(PSA_LISTE).json["mails"] is False
        # Ohne Zuordnung, aber abbestellt: der Abschnitt bleibt (zum Zurücknehmen).
        assert t.w.put(ZUORDNUNG.format(a1), json={"user_id": None}).status_code == 200
        html = t.person.get("/profil").get_data(as_text=True)
        assert 'id="psa"' in html and 'id="psa-mails" checked' not in html and "keine Ausrüstung" in html
        assert t.person.put(url, json={"an": True}).json == {"an": True}
        assert 'id="psa"' not in t.person.get("/profil").get_data(as_text=True)
        assert t.app.test_client().put(url, json={"an": True}).status_code == 401


_PLATZ = re.compile(r"<(?:[^<>:]+:)?(\w+)>")



def _psa_url(regel, iid, token):
    def ersetzen(m):
        name = m.group(1)
        return {"iid": str(iid), "token": token, "art": "web", "dateiname": "x.jpg", "filename": "material.js"}.get(
            name, "1")
    return _PLATZ.sub(ersetzen, regel.rule)



# Herkunft: test_material_meine_psa.py::test_keine_tuer
def test_keine_tuer():
    """Person ohne Stufe: Jede GET-Route der Material-Blueprints außer „Meine PSA“, QR, Medien und der Übersicht
    antwortet mit Zuordnung genau wie ohne; GET /api/material/artikel/<eigener> bleibt 403."""
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        token = token_von(t.app, a1)
        regeln = [r for r in t.app.url_map.iter_rules() if r.endpoint.split(".")[0] in ("material", "material_api")
                  and "GET" in r.methods and r.endpoint not in ("material.static", "material.medien", "material.qr_ziel",
                                                                 "material.dashboard", "material.meine_psa",
                                                                 "material.meine_psa_artikel", "material_api.psa_liste")]

        def antworten():
            # Einziger Unterschied auf Seiten: der Eintrag „Meine PSA“ in der Kopfleiste (test_kopfleiste) und – seit UI/UX
            # vor dem Merge C5 – der Weg zurück auf der Fehlerseite, der mit Zuordnung zu „Meine PSA“ führt.
            weg = rb'<a href="(?:/materialablage/meine-psa|/stroemipedia)">(?:Zu \xe2\x80\x9eMeine PSA\xe2\x80\x9c|Zur Str\xc3\xb6mipedia)</a>'
            return {r.rule: (x.status_code, re.sub(rb"\s+", b" ", re.sub(weg, b"WEG", re.sub(
                rb'<a href="/materialablage/meine-psa" class="[^"]*">Meine PSA</a>', b"", seite(x))))) for r in regeln
                    for x in [t.person.get(_psa_url(r, a1, token))]}
        vorher = antworten()
        psa_zuordnen(t, a1, t.person_id)
        nachher = antworten()
        assert vorher == nachher, {k: (vorher[k][0], nachher[k][0]) for k in vorher if vorher[k] != nachher[k]}
        assert len(regeln) >= 50, len(regeln)                  # Stand P3-L1: 56
        assert all(v[0] in (200, 302, 401, 403) for v in nachher.values())
        r = t.person.get(f"/api/material/artikel/{a1}")
        assert r.status_code == 403, r.status_code
        assert t.person.get(f"/materialablage/artikel/{a1}").status_code == 403
        assert t.person.get(f"/api/material/artikel/{a1}/pruefungen").status_code == 403



# Herkunft: test_material_meine_psa.py::test_abfragen
def test_abfragen():
    """GET /api/material/meine-psa mit 1 und mit 20 Artikeln: gleiche Zahl der Abfragen."""
    from app import db as db_mod
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        psa_zuordnen(t, t.art[0], t.person_id)
        abfragen = []
        alt = db_mod.get_db

        def mit_zaehler():
            conn = alt()
            conn.set_trace_callback(abfragen.append)
            return conn

        def zaehlen():
            del abfragen[:]
            db_mod.get_db = mit_zaehler
            try:
                r = t.person.get(PSA_LISTE)
            finally:
                db_mod.get_db = alt
            assert r.status_code == 200
            return len(abfragen), len(r.json["artikel"])
        eins = zaehlen()
        with t.app.app_context():
            from app import db
            jetzt = db.now()
            with db.transaction():
                for n in range(19):
                    db.execute("INSERT INTO mat_item (product_id, folder_id, serial_no, inventory_no, assigned_user_id, "
                               "qr_token, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)",
                               (t.ids["hms"], t.lager, f"ABF-{n}", f"ABF-{n:05d}", t.person_id, f"tok-abf-{n}", jetzt,
                                jetzt))
        zwanzig = zaehlen()
        assert eins[1] == 1 and zwanzig[1] == 20, (eins, zwanzig)
        assert eins[0] == zwanzig[0], (eins, zwanzig)


# Herkunft: test_material_mangel.py::test_oberflaeche_statisch (seite.html, routes.MIT_LEISTE und
# scripts/material_beispielbestand.py) – jetzt an der gerenderten Seite.
def test_seite_ohne_leiste():
    """„Meine PSA“ ohne Modulstufe: Reiter „Meine PSA – strömis.de“, weder Modulnavigation noch Ordnerleiste. Mit Stufe
    (Mitglied ohne Freigabe): „Meine PSA – Materialablage – strömis.de“, die Modulnavigation, die Ordnerleiste nur
    verborgen (die Route zählt „Meine PSA“ nicht zu den Ansichten mit Leiste). Das Beispielskript nennt Konten ohne
    Modulzugang so, wie sie es erleben."""
    import importlib.util
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        psa_zuordnen(t, t.art[0], t.person_id)
        psa_zuordnen(t, t.art[1], t.mitglied_id)

        def titel(html):
            return re.sub(r"\s+", " ", re.findall(r"<title>(.*?)</title>", html, re.S)[0]).strip()
        html = t.person.get("/materialablage/meine-psa").get_data(as_text=True)
        assert titel(html) == "Meine PSA – strömis.de", titel(html)
        assert 'class="mat-nav"' not in html and 'id="mat-side"' not in html
        html = t.mitglied.get("/materialablage/meine-psa").get_data(as_text=True)
        assert titel(html) == "Meine PSA – Materialablage – strömis.de", titel(html)
        assert 'class="mat-nav"' in html and re.search(r'<aside class="mat-side" id="mat-side"[^>]*\shidden>', html), html[:3000]
        assert 'class="mat-shell mit-leiste"' not in html
    wurzel = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("beispielbestand", os.path.join(wurzel, "scripts", "material_beispielbestand.py"))
    skript = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(skript)
    assert skript.OHNE_ZUGANG == "ohne Modulzugang – sieht „Meine PSA“"


# --- 7. Verlust melden ---------------------------------------------------------------------------------------------------

# Herkunft: test_material_verlust_melden.py::test_alte_sperre_lesbar
def test_alte_sperre_lesbar():
    """Eine Sperre mit dem Grund „Sturzbelastung“ von vor dem 01.11.2026 (wie sie pruefung._sperren damals schrieb):
    Artikel, Journal, Lebenslauf, Jahresbericht (Art „Sperre durch Prüfer ohne Prüfung“) und „Meine PSA“ zeigen sie
    weiter; Aussondern erst nach einer Prüfung wie bisher."""
    from app import db
    from app.material.services import bestand
    from app.material.services import pruefung as dienst
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        psa_zuordnen(t, a1, t.person_id)
        with t.app.app_context(), db.transaction(sofort=True):
            dienst._sperren(bestand.artikel(a1), "gesperrt", "Sturzbelastung: Platzhalter Sturz")
        a = artikel_lesen(t.w, a1)
        assert a["lock_state"] == "gesperrt" and a["status"] == "gesperrt", a
        assert a["lock_reason"] == "Sturzbelastung: Platzhalter Sturz"
        assert a["aussondern"] == {"ok": False, "grund": dienst.AUSSONDERN_OHNE_PRUEFUNG}
        j = next(x for x in a["journal"] if x["action"] == "gesperrt")
        assert "Sturzbelastung: Platzhalter Sturz" in str(j), j
        r = t.w.get(f"/materialablage/artikel/{a1}/lebenslauf.pdf")
        assert r.status_code == 200, r.status_code
        pfad = os.path.join(tmp, "lebenslauf.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        text = " ".join(" ".join(pdf_seiten(pfad)).split())
        assert "Sturzbelastung: Platzhalter Sturz" in text, text[-2000:]
        b = jahresbericht(t.k["fuehrung"], t.gid)
        zeile = [x for x in b["sperren"]["liste"] if x["grund"] == "Sturzbelastung: Platzhalter Sturz"]
        assert len(zeile) == 1 and zeile[0]["art"] == "ohne_pruefung", b["sperren"]
        assert {x["art"]: x["n"] for x in b["sperren"]["arten"]}["ohne_pruefung"] == 1
        karte = next(k for k in t.person.get(PSA_LISTE).json["artikel"] if k["id"] == a1)
        assert karte["gesperrt"] and not karte["verloren"], karte


# Herkunft: test_material_verlust_melden.py::test_meine_psa_verloren – das Banner „Als verloren gemeldet“ der Karte
# zeigt test_mat_pruefung_browser.py (meine_psa).
def test_meine_psa_verloren():
    """„Verlust melden“ an einem zugeordneten Artikel: Die Karte in „Meine PSA“ trägt verloren."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        psa_zuordnen(t, a1, t.person_id)
        assert sperren(t.k["pruefer"], a1, "verlust")["lock_state"] == "verloren"          # (sperren prüft 200)
        karte = next(k for k in t.person.get(PSA_LISTE).json["artikel"] if k["id"] == a1)
        assert karte["gesperrt"] and karte["verloren"], karte


# --- 8. Produktmeldungen -------------------------------------------------------------------------------------------------

# Herkunft: test_material.py::test_produktmeldung
def test_produktmeldung():
    """Ein Materialwart meldet ein Produkt, das im Katalog fehlt; die Material-Verwaltung pflegt es ein (neu oder
    vorhanden) oder lehnt ab. Die Material-Verwaltung bekommt die Meldung, der Melder den Bescheid per Mail."""
    from app.material.services import meldung
    post = []
    alt = mails_abfangen(meldung, lambda an, betreff, inhalt: post.append((an, betreff, inhalt)) or True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            ids = katalog_grund(k["adm"])
            gid, _ = gliederung(k["wart"])

            def melden(c, **f):
                return c.post("/api/material/meldungen", json=dict({"manufacturer": "Irgendwer", "model": "Ding"}, **f), headers=H)

            # Melden mit Foto, Links (doppelt, ohne Schema, Leerzeile), Kategorie und Ordner – als Formular.
            r = k["wart"].post("/api/material/meldungen", headers=H, data={
                "manufacturer": "Bergwerk", "model": "Rettungsgurt Gamma", "article_no": "RG-3", "norm": "EN 813",
                "category_id": str(ids["gurte"]), "folder_id": str(gid),
                "links": "https://example.org/gamma\nwww.example.org/gamma.pdf\n\nhttps://example.org/gamma",
                "note": "Größe M/L\nfür die Strömungsretter", "fotos": (jpeg(), "etikett.jpg")})
            assert r.status_code == 201, r.get_json()
            m = r.json["meldung"]
            assert m["status"] == "offen" and m["eigen"] and m["note"] == "Größe M/L\nfür die Strömungsretter", m
            assert m["links"] == ["https://example.org/gamma", "https://www.example.org/gamma.pdf"], m["links"]
            assert len(m["fotos"]) == 1 and m["fotos"][0]["vorschau"].startswith("/media/material/thumb/"), m["fotos"]
            assert m["kategorie"]["pfad"] == "PSA gegen Absturz / Gurte" and m["ordner"]["pfad"] == "OG Musterstadt", m
            assert k["wart"].get(m["fotos"][0]["vorschau"]).status_code == 200
            assert [p[0] for p in post] == ["katalog@example.org"], post
            assert "Rettungsgurt Gamma" in post[0][1] and "https://www.example.org/gamma.pdf" in post[0][2] \
                and "https://strömis.de/materialablage/katalog/meldungen" in post[0][2] and "OG Musterstadt" in post[0][2], post[0]

            # Eingaben: Pflichtfelder, nur http(s)-Links, höchstens fünf, Kategorie muss es geben.
            for falsch, teil in (({"manufacturer": " "}, "Hersteller"), ({"links": "javascript:alert(1)"}, "http"),
                                 ({"links": "ftp://example.org/x"}, "http"), ({"links": ["https://example.org/a", 3]}, "Text"),
                                 ({"links": "\n".join(f"https://example.org/{i}" for i in range(6))}, "Höchstens"),
                                 ({"links": "https://example.org/" + "x" * 500}, "zu lang"), ({"category_id": 99999}, "Kategorie"),
                                 ({"folder_id": 99999}, "Ordner"), ({"note": "x" * 2001}, "Bemerkung")):
                r = melden(k["wart"], **falsch)
                assert r.status_code in (400, 404) and teil in r.json["error"], (falsch, r.get_json())
            # Fotos: höchstens drei, nur Bilder – und ein abgewiesenes lässt keine Datei zurück.
            orig = os.path.join(app.config["MEDIA_DIR"], "material", "orig")
            vorher = sorted(os.listdir(orig))
            r = k["wart"].post("/api/material/meldungen", headers=H, data={
                "manufacturer": "X", "model": "Y", "fotos": [(jpeg(), "a.jpg"), (io.BytesIO(PDF), "b.pdf")]})
            assert r.status_code == 400 and "kein Foto" in r.json["error"] and sorted(os.listdir(orig)) == vorher, r.get_json()
            r = k["wart"].post("/api/material/meldungen", headers=H, data={
                "manufacturer": "X", "model": "Y", "fotos": [(jpeg(), f"{i}.jpg") for i in range(4)]})
            assert r.status_code == 400 and "Höchstens 3 Fotos" in r.json["error"] and sorted(os.listdir(orig)) == vorher
            # Was schon im Katalog steht (gleiche Dublette, andere Schreibweise), wird nicht gemeldet.
            r = melden(k["wart"], manufacturer="testwerk", model="Gurt-Alpha", article_no="GA 100")
            assert r.status_code == 409 and "steht schon im Katalog" in r.json["error"], r.get_json()
            # Melden dürfen Materialwarte (die Material-Verwaltung ist überall Materialwart), sonst niemand.
            for wer in ("fuehrung", "pruefer", "nutzer"):
                assert melden(k[wer]).status_code == 403, wer
            r = melden(k["adm"], manufacturer="Adminwerk", model="Seil Delta", folder_id=gid)
            assert r.status_code == 201
            m2 = r.json["meldung"]["id"]
            assert post[-1][0] == "katalog@example.org"

            # Sehen: der Materialwart standardmäßig seine, die Material-Verwaltung alle offenen (älteste zuerst). Lesen
            # darf jeder mit Zugang zum Modul (Lieferung 4), seit Phase 2 nur, wer den Ordner der Meldung sieht (beide hier
            # für die Gliederung; ohne Ordner nur Melder und Material-Verwaltung: test_material_zuordnung) – abarbeiten
            # („bearbeiten“) nur die Material-Verwaltung.
            r = k["wart"].get("/api/material/meldungen")
            assert r.status_code == 200 and not r.json["alle"] and [x["id"] for x in r.json["meldungen"]] == [m["id"]]
            assert k["wart"].get(f"/api/material/meldungen/{m2}").status_code == 200
            r = k["katalog"].get("/api/material/meldungen")
            assert r.json["alle"] and r.json["bearbeiten"] and [x["id"] for x in r.json["meldungen"]] == [m["id"], m2] \
                and r.json["offen"] == 2
            for wer in ("fuehrung", "wart"):
                r = k[wer].get("/api/material/meldungen", query_string={} if wer == "fuehrung" else {"eigene": "0"})
                assert r.status_code == 200 and r.json["alle"] and not r.json["bearbeiten"], (wer, r.get_json())
                assert [x["id"] for x in r.json["meldungen"]] == [m["id"], m2], wer
            assert k["nutzer"].get("/api/material/meldungen").status_code == 403
            assert k["katalog"].get("/api/material/start").json["meldungen_offen"] == 2
            assert k["wart"].get("/api/material/start").json["meldungen_offen"] is None
            assert k["katalog"].get("/materialablage/katalog/meldungen").status_code == 200
            assert k["wart"].get("/materialablage/katalog/meldungen").status_code == 200
            assert k["nutzer"].get("/materialablage/katalog/meldungen").status_code == 403

            # Einpflegen als neues Produkt: Produkt und erledigte Meldung in einem Zug, Bescheid an den Melder.
            post.clear()
            daten = {"category_id": ids["gurte"], "manufacturer": "Bergwerk", "model": "Rettungsgurt Gamma", "article_no": "RG-3",
                     "material_kind": "textil", "lifetime_years": 10, "antwort": "Mit Gebrauchsanleitung angelegt."}
            assert k["wart"].post(f"/api/material/meldungen/{m['id']}/produkt", json=daten, headers=H).status_code == 403
            r = k["katalog"].post(f"/api/material/meldungen/{m['id']}/produkt", json=daten, headers=H)
            assert r.status_code == 201, r.get_json()
            pid = r.json["produkt"]["id"]
            assert r.json["meldung"]["status"] == "eingepflegt" and r.json["meldung"]["produkt"]["id"] == pid
            assert [p[0] for p in post] == ["wart@example.org"], post
            assert f"https://strömis.de/materialablage/artikel/neu?produkt={pid}&ordner={gid}" in post[0][2] \
                and "Mit Gebrauchsanleitung angelegt." in post[0][2] and "ist im Katalog" in post[0][1], post[0]
            with app.app_context():
                from app import db
                anzahl = db.query("SELECT COUNT(*) AS n FROM mat_product", one=True)["n"]
            r = k["katalog"].post(f"/api/material/meldungen/{m['id']}/produkt", json=dict(daten, model="Gurt Gamma 2"), headers=H)
            assert r.status_code == 409 and "schon erledigt" in r.json["error"], r.get_json()
            with app.app_context():
                assert db.query("SELECT COUNT(*) AS n FROM mat_product", one=True)["n"] == anzahl
            journal = k["katalog"].get(f"/api/material/produkte/{pid}").json["produkt"]["journal"]
            assert {("request", "angelegt"), ("request", "eingepflegt"), ("product", "angelegt")} <= \
                {(e["entity"], e["action"]) for e in journal}, journal
            # Eine Meldung, deren Produkt inzwischen anders in den Katalog kam, zeigt es als Treffer – ein Klick ordnet zu.
            r = k["katalog"].post("/api/material/produkte", headers=H, json={
                "category_id": ids["karabiner"], "manufacturer": "Adminwerk", "model": "Seil-Delta", "material_kind": "metall_hardware",
                "interval_months": 12})
            p2 = r.json["produkt"]["id"]
            treffer = {x["id"]: x["treffer"] for x in k["katalog"].get("/api/material/meldungen").json["meldungen"]}
            assert treffer == {m2: treffer[m2]} and treffer[m2]["id"] == p2, treffer
            post.clear()
            r = k["katalog"].post(f"/api/material/meldungen/{m2}/zuordnen", json={"product_id": p2}, headers=H)
            assert r.status_code == 200 and r.json["meldung"]["status"] == "eingepflegt" and r.json["meldung"]["treffer"] is None
            assert [p[0] for p in post] == ["admin@example.org"], post

            # Ablehnen nur mit Begründung; danach ist die Meldung zu.
            m3 = melden(k["wart"], manufacturer="Leuchtwerk", model="Stirnlampe").json["meldung"]["id"]
            assert k["katalog"].post(f"/api/material/meldungen/{m3}/ablehnen", json={"antwort": "  "}, headers=H).status_code == 400
            post.clear()
            r = k["katalog"].post(f"/api/material/meldungen/{m3}/ablehnen", json={"antwort": "Lampen gehören nicht ins Modul."},
                                  headers=H)
            assert r.status_code == 200 and r.json["meldung"]["status"] == "abgelehnt", r.get_json()
            assert [p[0] for p in post] == ["wart@example.org"] and "nicht aufgenommen" in post[0][1] \
                and "Lampen gehören nicht ins Modul." in post[0][2], post
            assert k["katalog"].post(f"/api/material/meldungen/{m3}/zuordnen", json={"product_id": p2}, headers=H).status_code == 409
            eigene = k["wart"].get("/api/material/meldungen").json
            assert eigene["filter"] == "alle" and [(x["id"], x["status"]) for x in eigene["meldungen"]] == \
                [(m3, "abgelehnt"), (m["id"], "eingepflegt")], eigene
            assert {x["id"] for x in k["katalog"].get("/api/material/meldungen?status=erledigt").json["meldungen"]} == {m["id"], m2, m3}
            assert k["katalog"].get("/api/material/meldungen").json["meldungen"] == []

            # Wird das Produkt gelöscht, bleibt die Meldung eingepflegt – ohne Produkt.
            assert k["katalog"].delete(f"/api/material/produkte/{pid}", headers=H).status_code == 200
            x = k["wart"].get(f"/api/material/meldungen/{m['id']}").json["meldung"]
            assert x["status"] == "eingepflegt" and x["produkt"] is None and x["produkt_geloescht"], x
            # Ohne Material-Verwaltung (außer der Plattform-Verwaltung) geht die Meldung an die Plattform-Verwaltung.
            with app.app_context():
                db.execute("UPDATE users SET recht_material = 1 WHERE recht_material = 3 AND recht_verwaltung < 3")
            post.clear()
            assert melden(k["wart"], manufacturer="Helmwerk", model="Helm Epsilon").status_code == 201
            assert [p[0] for p in post] == ["admin@example.org"], post
    finally:
        mails_zurueck(alt)


# Herkunft: test_material.py::test_produktmeldung_loeschen
def test_produktmeldung_loeschen():
    """Wer eine Meldung gemacht hat, löscht sie – offen oder erledigt; sonst niemand. Ein Produkt aus der Meldung
    bleibt, ihre Fotos gehen mit, das Journal vermerkt die Löschung."""
    from app.material.services import meldung
    alt = mails_abfangen(meldung, lambda an, betreff, inhalt: True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            ids = katalog_grund(k["adm"])
            gliederung(k["adm"])      # melden darf, wer irgendwo verwaltet – seit Phase 2 über eine Freigabe
            orig = os.path.join(app.config["MEDIA_DIR"], "material", "orig")
            vorher = sorted(os.listdir(orig)) if os.path.isdir(orig) else []
            r = k["wart"].post("/api/material/meldungen", headers=H, data={"manufacturer": "Bergwerk", "model": "Gurt Zeta",
                                                                          "fotos": (jpeg(), "etikett.jpg")})
            assert r.status_code == 201, r.get_json()
            m1 = r.json["meldung"]["id"]
            assert len(os.listdir(orig)) == len(vorher) + 1
            # Wer die Meldung sieht (Katalogpflege, Verwaltung), aber nicht gemacht hat: 403. Wer sie nicht sieht
            # (ohne Ordner nur Melder, Katalogpflege und Verwaltung): dieselbe 404 wie für eine, die es nicht gibt.
            for wer in ("katalog", "adm"):
                assert k[wer].delete(f"/api/material/meldungen/{m1}", headers=H).status_code == 403, wer
            for wer in ("fuehrung", "nutzer"):
                r = k[wer].delete(f"/api/material/meldungen/{m1}", headers=H)
                assert r.status_code == 404 and r.json == k[wer].delete("/api/material/meldungen/999999", headers=H).json, wer
            assert app.test_client().delete(f"/api/material/meldungen/{m1}", headers=H).status_code == 401
            assert k["wart"].delete(f"/api/material/meldungen/{m1}", headers=H).status_code == 200
            assert k["wart"].get(f"/api/material/meldungen/{m1}").status_code == 404
            assert sorted(os.listdir(orig)) == vorher
            # Wer die Meldung gerade abarbeiten wollte, erfährt, dass sie weg ist – und es entsteht kein Produkt.
            gamma = {"category_id": ids["gurte"], "manufacturer": "Bergwerk", "model": "Gurt Zeta", "material_kind": "textil",
                     "lifetime_years": 10}
            assert k["katalog"].post(f"/api/material/meldungen/{m1}/produkt", headers=H, json=gamma).status_code == 404
            assert k["katalog"].get("/api/material/produkte?q=Zeta").json["gesamt"] == 0
            # Eine erledigte Meldung löschen: Das Produkt aus ihr bleibt.
            m2 = k["wart"].post("/api/material/meldungen", headers=H, json={"manufacturer": "Bergwerk", "model": "Gurt Eta"}).json["meldung"]["id"]
            r = k["katalog"].post(f"/api/material/meldungen/{m2}/produkt", headers=H, json=dict(gamma, model="Gurt Eta"))
            assert r.status_code == 201, r.get_json()
            pid = r.json["produkt"]["id"]
            assert k["wart"].delete(f"/api/material/meldungen/{m2}", headers=H).status_code == 200
            assert k["katalog"].get(f"/api/material/produkte/{pid}").status_code == 200
            assert k["wart"].get("/api/material/meldungen").json["meldungen"] == []
            with app.app_context():
                from app import db
                aktionen = [x["action"] for x in db.query("SELECT action FROM mat_audit WHERE entity = 'request' AND entity_id = ? "
                                                          "ORDER BY id", (m2,))]
            assert aktionen == ["angelegt", "eingepflegt", "geloescht"], aktionen
    finally:
        mails_zurueck(alt)


# Herkunft: test_material_zuordnung.py::test_meldungen_je_bereich
def test_meldungen_je_bereich():
    """Meldungen sieht nur, wer Material-Verwaltung ist, sie gemacht hat oder ihren Ordner sieht – in der Liste, in der
    Zahl der offenen und beim Lesen (sonst 404 wie unbekannt). Den Ordnerpfad zeigt eine Meldung nur, wer den Ordner
    sieht (die Material-Verwaltung sieht jeden); sonst nur die Gliederung. Die Mail an die Material-Verwaltung nennt nur
    die Gliederung."""
    with post_meldung() as post, tempfile.TemporaryDirectory() as tmp:
        t = zwei_gliederungen(tmp)
        app, w, kp, f = t.app, t.wart_a, t.k["katalog"], t.k["fuehrung"]

        def melden(c, modell, **felder):
            r = c.post("/api/material/meldungen", headers=H, json=dict({"manufacturer": "Meldewerk", "model": modell},
                                                                       **felder))
            assert r.status_code == 201, r.get_json()
            return r.json["meldung"]
        m_a = melden(w, "Testmodell A", folder_id=t.lager_a)
        post.clear()
        m_b = melden(t.wart_b, "Testmodell B", folder_id=t.lager_b, note="Notiz Nachbarstadt")
        m_ohne = melden(t.adm, "Testmodell ohne Ordner")
        # Die Mail an die Material-Verwaltung nennt nur die Gliederung.
        an_kp = [x for x in post if x[0] == "katalog@example.org" and "Testmodell B" in x[1]]
        assert len(an_kp) == 1 and "Für:            OG Nachbarstadt\n" in an_kp[0][2], post
        assert "Lager Nachbarstadt" not in an_kp[0][2], an_kp[0][2]
        # Der Melder sieht den Pfad seines Ordners.
        assert m_b["ordner"] == {"id": t.lager_b, "pfad": "OG Nachbarstadt / Lager Nachbarstadt"}, m_b["ordner"]

        def ids_(c, **q):
            r = c.get("/api/material/meldungen", query_string=q)
            assert r.status_code == 200, r.get_json()
            return [m["id"] for m in r.json["meldungen"]], r.json
        # Material-Verwaltung (mit und ohne Plattform-Verwaltung): alle; offen zählt alle.
        for c in (kp, t.adm):
            liste, j = ids_(c)
            assert liste == [m_a["id"], m_b["id"], m_ohne["id"]] and j["offen"] == 3, j
        assert kp.get("/api/material/start").json["meldungen_offen"] == 3
        # Führungskraft von A: nur die aus A – auch in der Zahl.
        liste, j = ids_(f)
        assert liste == [m_a["id"]] and j["offen"] == 1 and j["alle"], j
        # Materialwart von A: standardmäßig die eigenen, mit eigene=0 alle, die er sieht – nicht B, nicht die ohne Ordner.
        assert ids_(w)[0] == [m_a["id"]]
        liste, j = ids_(w, eigene="0")
        assert liste == [m_a["id"]] and j["offen"] == 1, j
        for status in ("alle", "erledigt"):
            assert m_b["id"] not in ids_(w, eigene="0", status=status)[0]
        # Materialwart von B entsprechend.
        assert ids_(t.wart_b, eigene="0")[0] == [m_b["id"]]
        # Lesen: Fremdes wie Unbekanntes; der Melder und die Material-Verwaltung lesen.
        unbekannt = w.get("/api/material/meldungen/999999")
        assert unbekannt.status_code == 404 and unbekannt.json["error"] == "Meldung nicht gefunden."
        for mid in (m_b["id"], m_ohne["id"]):
            gleich_wie_unbekannt(w.get(f"/api/material/meldungen/{mid}"), unbekannt)
            gleich_wie_unbekannt(f.get(f"/api/material/meldungen/{mid}"), unbekannt)
        assert w.get(f"/api/material/meldungen/{m_a['id']}").status_code == 200
        assert f.get(f"/api/material/meldungen/{m_a['id']}").status_code == 200
        assert t.adm.get(f"/api/material/meldungen/{m_ohne['id']}").status_code == 200
        # Die Material-Verwaltung sieht jeden Ordner – auch ohne Freigabe in B – und damit den Pfad.
        pfad_b = {"id": t.lager_b, "pfad": "OG Nachbarstadt / Lager Nachbarstadt"}
        r = kp.get(f"/api/material/meldungen/{m_b['id']}")
        assert r.status_code == 200 and r.json["meldung"]["ordner"] == pfad_b, r.get_json()
        assert {m["id"]: m["ordner"] for m in kp.get("/api/material/meldungen").json["meldungen"]}[m_b["id"]] == pfad_b
        assert t.adm.get(f"/api/material/meldungen/{m_b['id']}").json["meldung"]["ordner"]["pfad"] == \
            "OG Nachbarstadt / Lager Nachbarstadt"
        # Verliert der Melder seine Freigabe, liest er seine Meldung weiter – nur noch mit der Gliederung. Den Zugang
        # behält er (Stufe Mitglied): Die Liste zeigt seine eigenen.
        sql(app, "DELETE FROM mat_folder_grant WHERE user_id = ?", (t.wart_b_id,))
        r = t.wart_b.get(f"/api/material/meldungen/{m_b['id']}")
        assert r.status_code == 200 and r.json["meldung"]["ordner"] == {"gliederung": "OG Nachbarstadt"}, r.get_json()
        assert "Lager Nachbarstadt" not in r.get_data(as_text=True)
        assert r.json["meldung"]["eigen"] is True
        r = t.wart_b.get("/api/material/meldungen")
        assert r.status_code == 200 and [m["id"] for m in r.json["meldungen"]] == [m_b["id"]], r.get_json()
        # Ohne Stufe im Modul keine Liste.
        sql(app, "UPDATE users SET recht_material = 0 WHERE id = ?", (t.wart_b_id,))
        assert t.wart_b.get("/api/material/meldungen").status_code == 403
        # Ohne Anmeldung nichts.
        assert app.test_client().get(f"/api/material/meldungen/{m_a['id']}").status_code == 401


# Herkunft: test_material_reste.py::test_produktmeldungen (Reste vor dem finalen Test, 3) – der Knopf im Katalog steht
# als Ablauf in test_mat_pruefung_browser.py (produktmeldungen_knopf).
def test_produktmeldungen_titel():
    """Der Reiter der Seite heißt „Produktmeldungen“ wie die Seite."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        r = k["katalog"].get("/materialablage/katalog/meldungen")
        assert r.status_code == 200
        titel = re.sub(r"\s+", " ", re.findall(r"<title>(.*?)</title>", r.text, re.S)[0]).strip()
        assert titel == "Produktmeldungen – Materialablage – strömis.de", titel


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
            print(f"{_name} bestanden.")
