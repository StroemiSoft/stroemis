"""Personenzuordnung, Meldungen je Bereich und Löschkonzept (Phase 2 · Lieferung 1, Paket D):
python tests/test_material_zuordnung.py  oder  pytest tests/test_material_zuordnung.py

Nach dem Bauentwurf 8.3: Zuordnen, ändern, lösen und die Sammelaktion (ganz oder gar nicht) – nur, wer den Artikel
verwaltet, an jedes aktive Konto mit Namen; im Journal steht die Person nur als Kontoverweis. Die Personen eines
Ordners (für den Filter) nur mit Grundrecht. Meldungen sieht nur, wer Material-Verwaltung oder Melder ist oder
ihren Ordner sieht (6.x, 2.2). Beim Löschen eines Kontos räumt der Code vorher auf und schreibt das Journal (7.).
Prüfnachweise bleiben unbefristet – auf keinem Weg verschwindet einer (Entscheidung des Betreibers vom 18.10.2026,
test_pruefnachweise_bleiben).

Zuordnen, ändern, lösen, die Sammelaktion, die Personen eines Ordners, Anzeige und Filter (Paket A1R), Lebenslauf ohne
Namen und Lösen beim Aussondern stehen seit dem 09.12.2026 in tests/test_mat_bestand.py (Abschnitt 10, Plan „Tests nach
Funktion“); hier bleiben Meldungen je Bereich, Löschkonzept und Prüfnachweise – die Helfer (aufbau, nur_verweis,
post_der_meldungen …) nutzen nur sie (test_mat_freigaben hat eine eigene post_der_meldungen). Alle Namen, Hersteller
und Nummern hier sind erfunden und nur für den Test da."""
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
from contextlib import contextmanager
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import (PDF, H, _heute, festschreiben, freigeben, gliederung, jpeg,  # noqa: E402
                           katalog_grund, make_app, neuer_artikel, neues_konto, pruef_formulare, punkte_von,
                           starten, umgebung, unterschreiben, mails_abfangen, mails_zurueck)
from test_material_trennung import gleich_wie_unbekannt, sql, zeilen, zwei_gliederungen  # noqa: E402
from test_material_ueberblick import ordner_neu  # noqa: E402

ZU = "/api/material/artikel/{}/zuordnung"
SAMMEL = "/api/material/artikel/zuordnen"


@contextmanager
def post_der_meldungen():
    """Mails der Produktmeldungen direkt statt im Hintergrund und nur in eine Liste."""
    from app.material.services import meldung
    post = []
    alt = mails_abfangen(meldung, lambda an, betreff, inhalt: post.append((an, betreff, inhalt)) or True)
    try:
        yield post
    finally:
        mails_zurueck(alt)


def aufbau(tmp):
    """Umgebung mit Katalog und Formularen, eine Gliederung (Standardfreigaben) mit Lager und drei Karabinern, dazu
    Personen ohne Modulzugang: zwei mit Namen, eine deaktivierte, eine ohne Namen. Liefert (app, k, ids, gid, system,
    lager, art, personen)."""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], ids)
    gid, system = gliederung(k["adm"])
    lager = ordner_neu(k["wart"], gid, "Lager")
    art = [neuer_artikel(k["wart"], ids["hms"], lager, serial_no=f"ZU-{n}")["id"] for n in (1, 2, 3)]
    p = {}
    for name, mail in (("Person Eins", "person1@example.org"), ("Person Zwei", "person2@example.org"),
                       ("Person Inaktiv", "inaktiv@example.org"), ("", "namenlos@example.org")):
        p[mail.split("@")[0]] = neues_konto(app, mail, name=name, stufe=0)[1]
    assert k["adm"].put(f"/api/admin/users/{p['inaktiv']}", json={"active": False}).status_code == 200
    return app, k, ids, gid, system, lager, art, p


def ref_von(app, uid):
    return zeilen(app, "SELECT mat_ref FROM users WHERE id = ?", (uid,))[0]["mat_ref"]


def journal_am(app, iid, *aktionen):
    return zeilen(app, f"SELECT * FROM mat_audit WHERE entity = 'item' AND entity_id = ? AND action IN "
                       f"({','.join('?' * len(aktionen))}) ORDER BY id", (iid, *aktionen))


def zugeordnet(app, iid):
    return zeilen(app, "SELECT assigned_user_id FROM mat_item WHERE id = ?", (iid,))[0]["assigned_user_id"]


def _werte(daten):
    """Alle Werte eines JSON-Gebildes (verschachtelt) – für „keine Kontokennung im Journal“."""
    if isinstance(daten, dict):
        for v in daten.values():
            yield from _werte(v)
    elif isinstance(daten, list):
        for v in daten:
            yield from _werte(v)
    else:
        yield daten


def nur_verweis(eintrag, ref, namen=(), uid=None, **sonst):
    """Ein Journaleintrag am Artikel nennt die Person nur über ihren Verweis: genau {"konto": {"ref"}} (und, wo
    angegeben, die übrigen Felder) – kein Name, keine E-Mail, keine Kontokennung."""
    daten = json.loads(eintrag)
    assert daten == dict({"konto": {"ref": ref}}, **sonst), daten
    assert re.fullmatch(r"[0-9a-f]{32}", ref), ref
    for n in namen:
        assert n not in eintrag, (n, eintrag)
    assert "@" not in eintrag, eintrag
    if uid is not None:
        assert uid not in list(_werte(daten)) and str(uid) not in list(_werte(daten)), daten


# --- Meldungen je Bereich -----------------------------------------------------------------------------------------

def test_meldungen_je_bereich():
    """Meldungen sieht nur, wer Material-Verwaltung ist, sie gemacht hat oder ihren Ordner sieht – in der Liste, in der
    Zahl der offenen und beim Lesen (sonst 404 wie unbekannt). Den Ordnerpfad zeigt eine Meldung nur, wer den Ordner
    sieht (die Material-Verwaltung sieht jeden); sonst nur die Gliederung. Die Mail an die Material-Verwaltung nennt nur
    die Gliederung."""
    with post_der_meldungen() as post, tempfile.TemporaryDirectory() as tmp:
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
    print("Meldungen je Bereich bestanden.")


# --- Löschkonzept -------------------------------------------------------------------------------------------------

def _ohne_kennung(rows):
    """mat_audit-Zeilen ohne user_id – die setzt die Datenbank beim Löschen eines Kontos auf NULL."""
    return [{k_: v for k_, v in r.items() if k_ != "user_id"} for r in rows]


def test_loeschkonzept():
    """Ein Konto mit Freigaben (auch einer abgelaufenen), Zuordnungen, einem Entwurf, einer festgeschriebenen Prüfung,
    Meldungen (gemacht und bearbeitet) und Suchprotokoll wird gelöscht. Danach: Freigaben weg (mit Journal), Zuordnungen
    gelöst (mit Journal), der Entwurf ohne Namen und ohne Urkundennummer, die festgeschriebene Prüfung unverändert,
    Meldungen und Suchprotokoll ohne Namen; das Journal ist nur gewachsen; der Kontoverweis ist unauflösbar.
    material-folgen hat vorher richtig gezählt. Bricht das Löschen ab, bleibt alles stehen."""
    with post_der_meldungen(), tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager, art, p = aufbau(tmp)
        adm, w = k["adm"], k["wart"]
        geht, uid = neues_konto(app, "geht@example.org", name="Person Geht", mat_pruefer=True, rechte={"material": 3},
                                urkundennummer="1012-0999")
        fach = ordner_neu(w, lager, "Fach")
        g_lesen = freigeben(adm, gid, uid, "lesen")
        g_pruefen = freigeben(adm, gid, uid, "pruefen")
        g_verwalten = freigeben(adm, fach, uid, "verwalten")
        g_alt = freigeben(adm, lager, uid, "pruefen", bis=_heute() - timedelta(days=3))   # abgelaufen
        unterschreiben(geht)
        a1, a2, a3 = art
        a4 = neuer_artikel(w, ids["hms"], fach, serial_no="ZU-4")["id"]
        for iid in (a1, a2):
            assert w.put(ZU.format(iid), json={"user_id": uid}).status_code == 200
        assert w.put(ZU.format(a3), json={"user_id": p["person1"]}).status_code == 200      # bleibt
        entwurf = starten(geht, a3).json["pruefung"]["id"]
        fest = starten(geht, a4).json["pruefung"]["id"]
        assert festschreiben(geht, fest, ergebnis="einsatzbereit").status_code == 200
        r = geht.post("/api/material/meldungen", headers=H, json={"manufacturer": "Meldewerk", "model": "Von Geht",
                                                                  "folder_id": fach})
        assert r.status_code == 201, r.get_json()
        m_eigen = r.json["meldung"]["id"]
        m_wart = w.post("/api/material/meldungen", headers=H, json={"manufacturer": "Meldewerk", "model": "Vom Wart"}
                        ).json["meldung"]["id"]
        assert geht.post(f"/api/material/meldungen/{m_wart}/ablehnen", json={"antwort": "Testablehnung"},
                         headers=H).status_code == 200
        with app.test_request_context():
            from flask import g
            from app import db
            from app.material.services import globalprotokoll
            g.user = db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
            such = globalprotokoll.eintragen("suche", "TEST-SERIE-0001", [])

        # Was das Löschen bewirkt – nur für die Verwaltung.
        r = adm.get(f"/api/admin/users/{uid}/material-folgen")
        # Material-Verwaltung: kein Materialwart, also auch nicht der einzige (test_mat_freigaben.test_letzter_materialwart).
        assert r.status_code == 200 and r.json == {"freigaben": 4, "zuordnungen": 2, "entwuerfe": 1, "pruefungen": 1,
                                                   "maengel": 0, "antraege": 0, "letzter_materialwart": []}, r.get_json()
        assert w.get(f"/api/admin/users/{uid}/material-folgen").status_code == 403
        assert adm.get("/api/admin/users/999999/material-folgen").status_code == 404
        # Deaktivieren ändert im Modul nichts.
        assert adm.put(f"/api/admin/users/{uid}", json={"active": False}).status_code == 200
        assert adm.get(f"/api/admin/users/{uid}/material-folgen").json["zuordnungen"] == 2
        assert zugeordnet(app, a1) == uid
        assert adm.put(f"/api/admin/users/{uid}", json={"active": True}).status_code == 200

        ref = ref_von(app, uid)
        vorher = zeilen(app, "SELECT * FROM mat_audit ORDER BY id")
        freigaben = {r_["id"]: r_ for r_ in zeilen(app, "SELECT * FROM mat_folder_grant WHERE user_id = ?", (uid,))}
        assert set(freigaben) == {g_lesen, g_pruefen, g_verwalten, g_alt}
        fest_vorher = zeilen(app, "SELECT * FROM mat_inspection WHERE id = ?", (fest,))[0]
        assert fest_vorher["inspector_name"] == "Person Geht" and fest_vorher["inspector_certificate"] == "1012-0999"
        admin_name = zeilen(app, "SELECT name FROM users WHERE email = 'admin@example.org'")[0]["name"]

        # Bricht das Löschen ab (hier: ein Trigger, der das DELETE verweigert), bleibt alles stehen.
        sql(app, f"CREATE TRIGGER test_nicht_loeschen BEFORE DELETE ON users WHEN OLD.id = {int(uid)} "
                 "BEGIN SELECT RAISE(ABORT, 'Test: nicht löschen'); END")
        try:
            r = adm.delete(f"/api/admin/users/{uid}", headers=H)
            assert r.status_code >= 400, r.status_code
        except sqlite3.IntegrityError:
            pass
        sql(app, "DROP TRIGGER test_nicht_loeschen")
        assert zeilen(app, "SELECT * FROM mat_audit ORDER BY id") == vorher
        assert len(zeilen(app, "SELECT id FROM mat_folder_grant WHERE user_id = ?", (uid,))) == 4
        assert zugeordnet(app, a1) == uid and ref_von(app, uid) == ref

        # Löschen.
        assert adm.delete(f"/api/admin/users/{uid}", headers=H).status_code == 200
        assert not zeilen(app, "SELECT 1 FROM users WHERE id = ?", (uid,))
        assert adm.get(f"/api/admin/users/{uid}/material-folgen").status_code == 404
        # Freigaben weg – je Zeile ein Eintrag am Ordner, vorher die Freigabe (mit Verweis), nachher der Grund.
        assert not zeilen(app, "SELECT 1 FROM mat_folder_grant WHERE user_id = ?", (uid,))
        neu = zeilen(app, "SELECT * FROM mat_audit WHERE id > ? ORDER BY id", (vorher[-1]["id"],))
        entfernt = [e for e in neu if e["action"] == "freigabe_entfernt"]
        assert len(entfernt) == 4, neu
        for e in entfernt:
            v = json.loads(e["before_json"])
            f_ = freigaben[v["freigabe"]]
            assert e["entity"] == "folder" and e["entity_id"] == f_["folder_id"] and e["user_name"] == admin_name, e
            assert v == {"freigabe": f_["id"], "konto": {"ref": ref}, "recht": f_["permission"],
                         "bis": f_["valid_until"]}, v
            assert json.loads(e["after_json"]) == {"grund": "Konto gelöscht"}, e
        # Zuordnungen gelöst – je Artikel ein Eintrag mit Verweis und Grund; die andere bleibt.
        assert [zugeordnet(app, i) for i in (a1, a2, a3)] == [None, None, p["person1"]]
        geloest = [e for e in neu if e["action"] == "zuordnung_geloest"]
        assert sorted(e["entity_id"] for e in geloest) == [a1, a2] and all(e["entity"] == "item" for e in geloest)
        for e in geloest:
            assert e["before_json"] is None
            nur_verweis(e["after_json"], ref, ("Person Geht", "geht"), uid, grund="Konto gelöscht")
        # Dazu seit 26.10.2026 der Grenzstein am Konto (ohne Inhalt): Ein Nachfolger mit derselben Kennung sieht im
        # Verlauf der Leitstelle nichts davor.
        assert {e["action"] for e in neu} == {"freigabe_entfernt", "zuordnung_geloest", "geloescht"}, neu
        grenze = [e for e in neu if e["action"] == "geloescht"]
        assert [(e["entity"], e["entity_id"], e["before_json"], e["after_json"]) for e in grenze] == [("user", uid, None, None)]
        # Der Entwurf: ohne Namen, ohne Urkundennummer, ohne Kennung – eine Reservierung, die der Materialwart freigibt.
        x = zeilen(app, "SELECT * FROM mat_inspection WHERE id = ?", (entwurf,))[0]
        assert (x["inspector_name"], x["inspector_certificate"], x["inspector_user_id"]) == ("(gelöschtes Konto)", "", None)
        r = w.delete(f"/api/material/pruefungen/{entwurf}", headers=H)
        assert r.status_code == 200, r.get_json()
        # Die festgeschriebene Prüfung bleibt, wie sie war (Name, Urkunde – EN 365); nur die Kennung ist weg.
        x = zeilen(app, "SELECT * FROM mat_inspection WHERE id = ?", (fest,))[0]
        assert x["inspector_user_id"] is None and dict(x, inspector_user_id=uid) == fest_vorher, x
        # Meldungen und Suchprotokoll ohne Namen.
        m = {r_["id"]: r_ for r_ in zeilen(app, "SELECT * FROM mat_product_request WHERE id IN (?, ?)", (m_eigen, m_wart))}
        assert (m[m_eigen]["created_by_name"], m[m_eigen]["created_by"]) == ("(gelöschtes Konto)", None), m[m_eigen]
        assert (m[m_wart]["resolved_by_name"], m[m_wart]["resolved_by"]) == ("(gelöschtes Konto)", None), m[m_wart]
        assert m[m_wart]["created_by_name"] == "wart"
        s = zeilen(app, "SELECT * FROM mat_global_search WHERE id = ?", (such,))[0]
        assert (s["user_name"], s["user_id"]) == ("(gelöschtes Konto)", None), s
        # Das Journal ist nur gewachsen: Was vorher stand, steht noch – nur die Kontokennung ist auf NULL.
        nachher = zeilen(app, "SELECT * FROM mat_audit ORDER BY id")
        assert _ohne_kennung(nachher[:len(vorher)]) == _ohne_kennung(vorher)
        assert not any(r_["user_id"] == uid for r_ in nachher)
        assert any(r_["user_name"] == "Person Geht" for r_ in nachher)              # als Handelnder bleibt er
        # Der Verweis führt nirgends mehr hin – und stand nie in einem Eintrag am Konto.
        with app.app_context():
            from app.material.services import journal
            assert journal.konto_name(ref) == "(gelöschtes Konto)"
        assert not zeilen(app, "SELECT 1 FROM users WHERE mat_ref = ?", (ref,))
        assert not [r_ for r_ in nachher if r_["entity"] == "user"
                    and ref in (r_["before_json"] or "") + (r_["after_json"] or "")]
        assert [r_ for r_ in nachher if r_["entity"] == "user" and r_["entity_id"] == uid]   # die Einträge bleiben
    print("Löschkonzept bestanden.")


# --- Prüfnachweise bleiben (Entscheidung vom 18.10.2026) ------------------------------------------------------------

# Spalten mit einer Kontokennung in den Nachweistabellen – die einzigen, die sich beim Löschen eines Kontos ändern.
KONTOSPALTEN = ("inspector_user_id", "uploaded_by", "opened_by", "closed_by", "excluded_by")


def _datei_summe(pfad):
    import hashlib
    with open(pfad, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def test_pruefnachweise_bleiben():
    """Prüfnachweise werden nie gelöscht, auch nicht nach der Aussonderung (Entscheidung des Betreibers vom 18.10.2026).
    Durchgespielt werden die Wege, auf denen einer verschwinden könnte: den Artikel mit festgeschriebener Prüfung
    löschen, den Ordner löschen, aus dem er ausgesondert wurde, das Konto des Prüfers löschen, den Durchgang mit
    Festgeschriebenem entfernen und abbrechen, Anhang, Befundfoto und Prüfung einer festgeschriebenen Prüfung über die
    Schnittstelle entfernen, direktes DELETE per SQL (Trigger und Fremdschlüssel) und ein Neustart (Aufräumen beim
    Start). Danach stehen Prüfungen, Befunde, Anhänge, Aussonderungen, Durchgang und Journal unverändert da – nur die
    Kontokennung des gelöschten Prüfers ist NULL –, und jede Datei (Protokoll-, Aussonderungs- und Sammelprotokoll,
    Anhang, Befundfoto in allen Fassungen) liegt Byte für Byte an ihrem Platz. Offene Entwürfe sind keine Nachweise:
    Sie lassen sich weiter verwerfen."""
    with post_der_meldungen(), tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager, art, p = aufbau(tmp)
        adm, w = k["adm"], k["wart"]
        geht, uid = neues_konto(app, "pruefer-geht@example.org", name="Prüfer Geht", mat_pruefer=True,
                                urkundennummer="1012-0998")
        freigeben(adm, gid, uid, "lesen")
        freigeben(adm, gid, uid, "pruefen")
        unterschreiben(geht)
        fach = ordner_neu(w, lager, "Fach Nachweis")
        a1, a2, _ = art
        a4 = neuer_artikel(w, ids["hms"], fach, serial_no="NW-4")["id"]
        rid = w.post("/api/material/durchgaenge", json={"folder_id": lager, "titel": "Testdurchgang Nachweis"}
                     ).json["durchgang"]["id"]
        # a1 und a4 im Durchgang geprüft – mit Mangel, Befundfoto und Anhang, „instandsetzen“ (gesperrt) –, dann
        # ausgesondert: Prüf- und Aussonderungsprotokoll je Artikel.
        pruefungen = []
        for iid in (a1, a4):
            pr = starten(geht, iid, durchgang_id=rid).json["pruefung"]
            punkt = punkte_von(pr)["Testpunkt Verschleiß"]
            url = f"/api/material/pruefungen/{pr['id']}"
            assert geht.put(f"{url}/punkte/{punkt}", json={"wert": "ja", "notiz": "Kerbe Test"}).status_code == 200
            assert geht.post(f"{url}/punkte/{punkt}/foto", data={"file": (jpeg(), "kerbe.jpg")}, headers=H,
                             content_type="multipart/form-data").status_code == 200
            r = geht.post(f"{url}/anhaenge", data={"file": [(jpeg(), "karte.jpg")], "art": "externes_pruefformular",
                                                   "titel": "Prüfkarte Test", "im_protokoll": "ja"},
                          headers=H, content_type="multipart/form-data")
            assert r.status_code == 201, r.get_json()
            assert festschreiben(geht, pr["id"], ergebnis="instandsetzen").status_code == 200
            r = w.post(f"/api/material/artikel/{iid}/aussondern", json={"grund": "irreparabel", "bemerkung": "Test"})
            assert r.status_code == 200, r.get_json()
            pruefungen.append(pr["id"])
        # Ein offener Entwurf (kein Nachweis) an a2.
        entwurf = starten(k["pruefer"], a2).json["pruefung"]["id"]
        assert entwurf

        def stand():
            """Alle Nachweiszeilen und die Prüfsummen aller ihrer Dateien."""
            with app.app_context():
                from app import db
                from app.material.services import katalog
                medien = katalog.medien_dir()
                x = {t: db.query(f"SELECT * FROM {t} ORDER BY 1") for t in (
                    "mat_inspection", "mat_inspection_result", "mat_inspection_attachment", "mat_round_item")}
                x["mat_round"] = db.query("SELECT * FROM mat_round WHERE id = ?", (rid,))
                x["mat_audit"] = db.query("SELECT * FROM mat_audit ORDER BY id")
                fest = [z for z in x["mat_inspection"] if z["completed_at"]]
                dateien = [os.path.join(tmp, z["pdf_path"]) for z in fest + x["mat_round"] if z["pdf_path"]]
                dateien += [os.path.join(medien, "anhang", z["file_path"]) for z in x["mat_inspection_attachment"]
                            if z["inspection_id"] in {f["id"] for f in fest}]
                for z in x["mat_inspection_result"]:
                    if z["photo"] and z["inspection_id"] in {f["id"] for f in fest}:
                        key = os.path.splitext(z["photo"])[0]
                        dateien += [os.path.join(medien, "orig", z["photo"]), os.path.join(medien, "web", key + ".jpg"),
                                    os.path.join(medien, "thumb", key + ".jpg")]
                x["dateien"] = {d: _datei_summe(d) for d in dateien}
                x["fest"] = fest
            return x

        # Der Durchgang mit Festgeschriebenem lässt sich nicht entfernen – nur abbrechen, dann bekommt er sein
        # Sammelprotokoll.
        r = w.delete(f"/api/material/durchgaenge/{rid}", headers=H)
        assert r.status_code == 409, r.get_json()
        r = w.post(f"/api/material/durchgaenge/{rid}/abbrechen", json={})
        assert r.status_code == 200 and r.json["durchgang"]["abgebrochen"], r.get_json()
        vorher = stand()
        arten = sorted(z["kind"] for z in vorher["fest"])
        assert arten == ["aussonderung", "aussonderung", "eingang", "eingang"], arten
        assert vorher["mat_round"][0]["pdf_path"] and len(vorher["dateien"]) == 4 + 1 + 2 + 6, sorted(vorher["dateien"])
        assert all(os.path.isfile(d) for d in vorher["dateien"])

        # Artikel mit festgeschriebener Prüfung löschen: 409 – ausgesondert wird, nicht gelöscht.
        for iid in (a1, a4):
            r = w.delete(f"/api/material/artikel/{iid}", headers=H)
            assert r.status_code == 409 and "aussondern statt löschen" in r.json["error"], r.get_json()
        # Den Ordner löschen, in dem noch Artikel liegen: 409. Den Ordner, aus dem a4 ausgesondert wurde (leer): geht –
        # a4 verliert nur die Herkunft und gehört zur Gliederung, seine Nachweise bleiben.
        assert w.delete(f"/api/material/ordner/{lager}", headers=H).status_code == 409
        r = w.delete(f"/api/material/ordner/{fach}", headers=H)
        assert r.status_code == 200, r.get_json()
        z = zeilen(app, "SELECT folder_id, origin_folder_id, lock_state FROM mat_item WHERE id = ?", (a4,))[0]
        assert z == {"folder_id": system["ausgesondert"], "origin_folder_id": None, "lock_state": "ausgesondert"}, z
        # Über die Schnittstelle: Anhang, Befundfoto und die Prüfung selbst lassen sich an Festgeschriebenem nicht
        # entfernen.
        for pid in pruefungen:
            pr = geht.get(f"/api/material/pruefungen/{pid}").json["pruefung"]
            mit_foto = [x for x in pr["punkte"] if x["foto"]]
            assert mit_foto and pr["anhaenge"], pr
            for url in (f"/api/material/pruefungen/{pid}/anhaenge/{pr['anhaenge'][0]['id']}",
                        f"/api/material/pruefungen/{pid}/punkte/{mit_foto[0]['id']}/foto",
                        f"/api/material/pruefungen/{pid}"):
                for c in (geht, w, adm):
                    r = c.delete(url, headers=H)
                    assert r.status_code in (403, 409), (url, r.status_code, r.get_json())
        # Das Konto des Prüfers löschen: Seine Prüfungen bleiben mit Name und Urkundennummer.
        assert adm.delete(f"/api/admin/users/{uid}", headers=H).status_code == 200
        # Direkt in der Datenbank: Trigger und Fremdschlüssel lehnen jedes Löschen eines Nachweises ab.
        fest_ids = ",".join(str(z["id"]) for z in vorher["fest"])
        for befehl in (f"DELETE FROM mat_inspection WHERE id IN ({fest_ids})",
                       f"DELETE FROM mat_inspection_result WHERE inspection_id IN ({fest_ids})",
                       f"DELETE FROM mat_inspection_attachment WHERE inspection_id IN ({fest_ids})",
                       f"DELETE FROM mat_round WHERE id = {int(rid)}",
                       f"DELETE FROM mat_round_item WHERE round_id = {int(rid)}",
                       f"DELETE FROM mat_item WHERE id IN ({int(a1)}, {int(a4)})",
                       "DELETE FROM mat_audit"):
            try:
                sql(app, befehl)
                raise AssertionError(f"gelöscht: {befehl}")
            except sqlite3.IntegrityError:
                pass
        # Ein Neustart räumt auf (Suchprotokoll, verwaiste Protokolldateien) – Nachweise rührt er nicht an.
        make_app(tmp)
        nachher = stand()
        assert nachher["dateien"] == vorher["dateien"]

        def ohne_konto(zeilen_):
            """Wie vorher, nur die Kontokennung des gelöschten Prüfers auf NULL (ON DELETE SET NULL)."""
            return [{s_: (None if s_ in KONTOSPALTEN and v == uid else v) for s_, v in z.items()} for z in zeilen_]
        for tabelle in ("mat_inspection_result", "mat_inspection_attachment", "mat_round", "mat_round_item", "fest"):
            assert nachher[tabelle] == ohne_konto(vorher[tabelle]), tabelle
        assert len(nachher["fest"]) == len(vorher["fest"]) == 4
        assert {z["inspector_name"] for z in nachher["fest"] if z["kind"] != "aussonderung"} == {"Prüfer Geht"}
        assert {z["inspector_certificate"] for z in nachher["fest"] if z["kind"] != "aussonderung"} == {"1012-0998"}
        assert _ohne_kennung(nachher["mat_audit"][:len(vorher["mat_audit"])]) == _ohne_kennung(vorher["mat_audit"])
        verwaist = os.path.join(tmp, "pdf", "verwaist")
        assert not os.path.isdir(verwaist) or not os.listdir(verwaist)
        # Protokolle und Lebenslauf sind weiter abrufbar.
        for z in nachher["fest"]:
            r = w.get(f"/materialablage/pruefung/{z['id']}/pdf")
            assert r.status_code == 200 and r.data.startswith(b"%PDF-"), (z["id"], r.status_code)
        # Ein offener Entwurf ist kein Nachweis: Er lässt sich weiter verwerfen.
        assert k["pruefer"].delete(f"/api/material/pruefungen/{entwurf}", headers=H).status_code == 200
        assert not zeilen(app, "SELECT 1 FROM mat_inspection WHERE id = ?", (entwurf,))
    print("Prüfnachweise bleiben bestanden.")


def test_dokument_im_protokoll_bleibt():
    """Ein Prüfprotokoll nennt die am Prüftag gültigen Dokumente mit Prüfsumme – auch die der Kategorie. Zieht das
    Produkt danach in eine andere Kategorie, ist die alte leer; löschen ließ sie sich bisher samt Dokumentdatei. Jetzt:
    409, Dokument und Datei bleiben (Prüfnachweise werden unbefristet aufbewahrt). Eine Kategorie, deren Dokumente in
    keinem Protokoll stehen, lässt sich weiter löschen."""
    with post_der_meldungen(), tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager, art, p = aufbau(tmp)
        adm, kp, w, pr = k["adm"], k["katalog"], k["wart"], k["pruefer"]
        unterschreiben(pr)

        def kategorie(name):
            r = adm.post("/api/material/kategorien", json={"name": name, "parent_id": ids["karabiner"],
                                                           "default_material_kind": "metall_hardware"})
            assert r.status_code == 201, r.get_json()
            kid = r.json["kategorie"]["id"]
            r = kp.post(f"/api/material/kategorien/{kid}/dokumente", data={
                "kind": "gebrauchsanleitung", "title": f"Anleitung {name}", "valid_from": "2024-01-01",
                "file": (io.BytesIO(PDF + name.encode()), "anleitung.pdf")}, headers=H, content_type="multipart/form-data")
            assert r.status_code == 201, r.get_json()
            return kid, r.json["dokument_id"]
        kid, did = kategorie("Testkategorie Nachweis")
        leer_kid, _ = kategorie("Testkategorie ohne Prüfung")
        r = kp.post("/api/material/produkte", json={"category_id": kid, "manufacturer": "Testwerk", "model": "Umzug Test",
                                                    "material_kind": "metall_hardware", "interval_months": 12})
        assert r.status_code == 201, r.get_json()
        pid = r.json["produkt"]["id"]
        iid = neuer_artikel(w, pid, lager, serial_no="DOK-1")["id"]
        r = starten(pr, iid)                      # mit dem Formular der Oberkategorie Karabiner
        assert r.status_code == 201, r.get_json()
        pruefung = r.json["pruefung"]["id"]
        assert festschreiben(pr, pruefung, ergebnis="einsatzbereit").status_code == 200
        doks = json.loads(zeilen(app, "SELECT documents_json FROM mat_inspection WHERE id = ?", (pruefung,))[0]
                          ["documents_json"])
        assert [d["id"] for d in doks] == [did], doks
        datei = zeilen(app, "SELECT file_path FROM mat_product_document WHERE id = ?", (did,))[0]["file_path"]
        with app.app_context():
            from app.material.services import katalog
            pfad = os.path.join(katalog.dok_dir(), datei)
        assert os.path.isfile(pfad)
        # Das Produkt zieht um – die alte Kategorie ist leer, ihr Dokument steht aber im Protokoll.
        r = kp.put(f"/api/material/produkte/{pid}", json={"category_id": ids["karabiner"]})
        assert r.status_code == 200, r.get_json()
        r = adm.delete(f"/api/material/kategorien/{kid}", headers=H)
        assert r.status_code == 409 and r.json["error"] == katalog.DOKUMENT_IM_PROTOKOLL, r.get_json()
        assert zeilen(app, "SELECT id FROM mat_product_document WHERE id = ?", (did,)) and os.path.isfile(pfad)
        # Ohne Protokoll gilt das Übliche: Die leere Kategorie geht samt Dokument.
        assert adm.delete(f"/api/material/kategorien/{leer_kid}", headers=H).status_code == 200
    print("Dokument im Protokoll bleibt bestanden.")


if __name__ == "__main__":
    test_meldungen_je_bereich()
    test_loeschkonzept()
    test_pruefnachweise_bleiben()
    test_dokument_im_protokoll_bleibt()
