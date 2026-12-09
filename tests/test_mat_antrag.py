"""Änderungsanträge der Materialablage:  python tests/test_mat_antrag.py  oder  pytest …

Nach Funktion statt nach Lieferung (Plan „Tests der Materialablage nach Funktion umbauen“, Funktion „antrag“). Die Tests
standen bis Dezember 2026 in test_material_antrag.py (Entscheidungen vom 21.10.2026, Prüfung vom 21.10.2026),
test_material_antrag_zustaendig.py (Wunsch vom 24.10.2026, E1–E8), test_material_antrag_nachbesserung.py (Prüfungen vom
25.10.2026), test_material_antrag_vor_pruefung.py (Wunsch vom 29.11.2026), test_material_a4_n5.py (N5, 25.10.2026) und
test_material_systemnummer.py (Wunsch vom 08.11.2026), dazu Schritt 25 aus test_material_bestandteile.py; die Herkunft
steht am einzelnen Test. Die Oberfläche (Dialoge, Antragsseite, Blase) prüft test_mat_antrag_browser.py.

Seit der ersten Prüfung stehen die Stammdaten fest. Jede Änderung beantragen Materialwart oder Prüfer mit Begründung –
vor der ersten Prüfung nur der Prüfer –, alle Felder in EINEM Antrag; die Materialwarte des Ordners (Freigabe
„verwalten“ an der Heimat oder darüber) bestätigen oder lehnen ab, den eigenen Antrag eingeschlossen (E5), die
Material-Verwaltung nur mit eigener Verwalterfreigabe (E6). Bestätigt steht die Änderung sofort am Artikel (Journal mit
alt/neu, Antragsteller, Bestätiger, Begründung). Den offenen Antrag zieht der Antragsteller selbst zurück.

  1. Beantragen: wer, an welchem Artikel, mit welchen Eingaben; Zuständigkeit je Rolle; vor der ersten Prüfung.
  2. Entscheiden: bestätigen, ablehnen, Sammelantrag, zurückziehen, Bescheid nur mit Recht.
  3. Die Felder: Herstellung (nachtragen nur per Antrag, nicht entfernen), Kauf, Erstgebrauch, Intervall, Lebensende,
     Produkt, Systemnummer; Bearbeiten nach der ersten Prüfung.
  4. Mails: an die zuständigen Materialwarte, Rückfall Material-Verwaltung und Plattform-Verwaltung, still ohne
     Mailserver; N5 – Ordner mit offenen Anträgen ohne Materialwart.
  5. Artikel, Liste, Journal und Lebenslauf: Zahlen, Seiten, Löschkonzept, Leser ohne Inhalt, Produktänderungen am
     Artikel, Beschriftungen.
  6. Rückruf und Protokolle: Hinweis auf laufende Rückrufe, „vormals …“ im Sammelprotokoll.
  7. Trigger: An der Schnittstelle vorbei ändert sich ein geprüfter Artikel nur mit einem bestätigten, nicht
     angewendeten Antrag mit genau diesem alten und neuen Wert (Schritte 15, 16, 23, 24); Anträge selbst sind fest.
  8. Migration: Schritte 15, 16, 17 (mit Altbestand aus Stand 16), 23 (Stand 22), 24, 25 (Stand 24) und 29 – Daten und
     Kennungsfolge unverändert, Trigger ersetzt, zweiter Lauf ohne Änderung. Mit MATERIAL_KOPIE_STAND_7 dazu 7 → Ende an
     einer Kopie echter Daten.

Gemeinsamer Aufbau aus tests/mat_welt.py: antrag_aufbau() (Gliederung A mit Lager und fünf Artikeln, eine fremde
Gliederung B) – als antrag_welt() je Prozess einmal gebaut und für jeden Test kopiert, unter bis_schritt frisch –,
antrag_post() fängt die Mails ab. Echte Mails gehen nie hinaus (die Nahtstelle mailprotokoll.versand ist
ersetzt). Alle Namen, Nummern und Texte sind Platzhalter."""
import os
import shutil
import sqlite3
import sys
import tempfile
from datetime import date, timedelta
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (API, H, _heute, ablehnen, antraege, antrag_aufbau, antrag_post, antrag_pruefen,  # noqa: E402
                      antrag_welt, artikel_lesen, bestaetigen, beantragen, bis_schritt, endversion, festschreiben,
                      freigeben, gliederung, item, journal, katalog_grund, kategorie_neu, logzeilen, mails_abfangen,
                      mails_zurueck, make_app, neuer_artikel, neues_konto, objekte_weg_37, ohne_trigger, pdf_rohtext,
                      pruef_formulare, roh, schema_objekte, schema_unterschied, spalten_vor_37, sql, starten,
                      trigger_38, trigger_39, trigger_41, trigger_42, umgebung, umwelt, zeilen_dict, zurueckziehen)

# Eine KOPIE einer Datenbank auf Stand 7 für den Pfad 7 → Ende – nur, wenn angegeben; die Quelle bleibt unberührt.
KOPIE_STAND_7 = os.environ.get("MATERIAL_KOPIE_STAND_7") or ""

FEST = ("Seit der ersten Prüfung stehen die Stammdaten fest – sie sind Teil des Prüfnachweises. Eine Änderung beantragst "
        "du mit Begründung; entscheiden die Materialwarte des Ordners.")
NUR_ZUSTAENDIG = "Entscheiden dürfen die Materialwarte dieses Ordners"
NUR_DIREKT = "Als Prüfer änderst du hier Bemerkung, Länge und die nächste Prüfung"
HERST_BLEIBT = "nicht entfernen"
ANTRAG_FEST = "Ein Änderungsantrag lässt sich nur einmal entscheiden"
PRODUKT_FELDER = ("category_id", "manufacturer", "model", "article_no", "material_kind", "interval_months")
SCHON = "schon eine Seriennummer vom System"
ODER = "nicht beides"


# --- Hilfen ---------------------------------------------------------------------------------------------------------------

# Herkunft: test_material_antrag_zustaendig.py::konten.
def konten(t):
    """Weitere Konten an Gliederung A: wart2 verwaltet nur das Lager, fremd (Konto einer anderen Gliederung) verwaltet das
    Lager auch, nachbar verwaltet nur die Halle daneben, alt liest die Gliederung und hatte eine Verwalterfreigabe am
    Lager, die gestern endete."""
    t.halle = t.w.post("/api/material/ordner", json={"name": "Halle", "kind": "standort",
                                                    "parent_id": t.gid}).json["ordner"]["id"]
    t.wart2, t.wart2_id = neues_konto(t.app, "wart2@example.org", name="Wart Zwei")
    freigeben(t.adm, t.lager, t.wart2_id, "verwalten")
    t.fremd, t.fremd_id = neues_konto(t.app, "fremd@example.org", name="Fremd Wart")
    freigeben(t.adm, t.gid_b, t.fremd_id, "verwalten")
    freigeben(t.adm, t.lager, t.fremd_id, "verwalten")
    t.nachbar, t.nachbar_id = neues_konto(t.app, "nachbar@example.org", name="Nachbar Wart")
    freigeben(t.adm, t.halle, t.nachbar_id, "verwalten")
    t.alt, t.alt_id = neues_konto(t.app, "alt@example.org", name="Alt Wart")
    freigeben(t.adm, t.gid, t.alt_id, "lesen")
    freigeben(t.adm, t.lager, t.alt_id, "verwalten", bis=_heute() - timedelta(days=1))


# Herkunft: test_material_antrag_zustaendig.py::liste.
def liste(c, status="offen"):
    r = c.get(f"/api/material/antraege?status={status}")
    assert r.status_code == 200, r.get_json()
    return r.json


# Herkunft: test_material_antrag_nachbesserung.py::_produkt_aendern.
def _produkt_aendern(mv, pid, **neu):
    p = mv.get(f"/api/material/produkte/{pid}").json["produkt"]
    r = mv.put(f"/api/material/produkte/{pid}", json=dict({k: p[k] for k in PRODUKT_FELDER}, **neu))
    assert r.status_code == 200, r.get_json()


# Herkunft: test_material_systemnummer.py::systemnummer.
def systemnummer(app, iid):
    """Die erwartete Systemnummer: STR- mit der Zahl der Inventarnummer."""
    return "STR-" + item(app, iid)["inventory_no"][2:]


# Herkunft: test_material_a4_n5.py::aufbau (für N5; die Tests zu A4 bleiben dort).
def n5_aufbau(tmp):
    """Gliederung A („OG Nordstadt“, Standardfreigaben) und B („OG Südstadt“) mit eigenem Materialwart wart_b; der Prüfer
    liest und prüft auch in B."""
    t = SimpleNamespace()
    t.app, k = umgebung(tmp)
    t.k, t.adm, t.w, t.p, t.mv = k, k["adm"], k["wart"], k["pruefer"], k["katalog"]
    t.ids = katalog_grund(t.adm)
    pruef_formulare(k["katalog"], t.ids)
    t.ga, t.sys_a = gliederung(t.adm, "OG Nordstadt")
    # Eine zweite Gliederung mit eigenem Materialwart (die Testkonten haben dort keine Freigaben).
    t.gb, t.sys_b = gliederung(t.adm, "OG Südstadt", standard=False)
    t.wart_b, t.wart_b_id = neues_konto(t.app, "wart_b@example.org")
    freigeben(t.adm, t.gb, t.wart_b_id, "verwalten")
    freigeben(t.adm, t.gb, k["pruefer_id"], "lesen")
    freigeben(t.adm, t.gb, k["pruefer_id"], "pruefen")
    return t


def _geprueft(t, iid, ergebnis="einsatzbereit", grund=""):
    r = starten(t.p, iid)
    assert r.status_code in (200, 201), r.get_json()
    d = {"ergebnis": ergebnis}
    if grund:
        d["grund"] = grund
    r = festschreiben(t.p, r.json["pruefung"]["id"], **d)
    assert r.status_code == 200, r.get_json()


# Herkunft: test_material_a4_n5.py::_antrag.
def _antrag(t, iid, c=None):
    r = (c or t.p).post(f"{API}/artikel/{iid}/antrag", json={"serial_no": f"NEU-{iid}", "begruendung": "Geheimgrund Platzhalter"})
    assert r.status_code == 201, r.get_json()
    return r.json


# Herkunft: test_material_a4_n5.py::_grant.
def _grant(t, fid, uid, recht="verwalten"):
    return zeilen_dict(t.app, "SELECT id FROM mat_folder_grant WHERE folder_id = ? AND user_id = ? AND permission = ?",
                  (fid, uid, recht))[0]["id"]


# --- 1. Beantragen: wer, woran, womit ------------------------------------------------------------------------------------

# Herkunft: test_material_antrag.py::test_rechte (Entscheidungen vom 21.10.2026; seit dem 24.10.2026 E5–E7).
def test_rechte():
    """Beantragen: Materialwart und Prüfer (201), Führungskraft (nur lesen) 403, ohne Stufe 403, fremde Gliederung 404 wie
    unbekannt, ungeprüft und ausgesondert 409. Liste: der Materialwart die eigenen und die, die er entscheidet, der Prüfer
    die eigenen, Führungskraft und Material-Verwaltung (ohne eigene Verwalterfreigabe) keine, ohne Stufe 403. Entscheiden
    nur die Materialwarte des Ordners – auch den eigenen Antrag (E5); sonst 403, unbekannt 404."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        r = beantragen(t.w, t.k1, serial_no="AN-101")
        assert r.status_code == 201 and len(r.json["antrag"]["aenderungen"]) == 1, r.get_json()
        a_w = r.json["antrag"]
        x = a_w["aenderungen"][0]
        assert (x["feld"], x["alt"], x["neu"], a_w["status"], a_w["eigen"]) == ("serial_no", "AN-100", "AN-101", "offen",
                                                                              True), a_w
        assert r.json["artikel"]["antraege"][0]["id"] == a_w["id"]
        r = beantragen(t.p, t.g1, manufactured_on="2023-12")
        assert r.status_code == 201, r.get_json()
        a_p = r.json["antrag"]["id"]
        r = beantragen(t.f, t.k1, manufactured_on="2024-02")
        assert r.status_code == 403, r.get_json()
        r = beantragen(t.k["nutzer"], t.k1, manufactured_on="2024-02")
        assert r.status_code == 403 and "nicht freigeschaltet" in r.json["error"], r.get_json()
        fremd, unbekannt = beantragen(t.w, t.fb, serial_no="AN-B2"), beantragen(t.w, 999999, serial_no="AN-B2")
        assert fremd.status_code == unbekannt.status_code == 404 and fremd.get_json() == unbekannt.get_json()
        assert t.app.test_client().post(f"/api/material/artikel/{t.k1}/antrag", headers=H, json={}).status_code == 401
        r = beantragen(t.w, t.neu1, serial_no="AN-NEU2")
        assert r.status_code == 409 and "noch nicht geprüft" in r.json["error"], r.get_json()
        assert artikel_lesen(t.w, t.neu1)["darf_antrag"] is False
        # Ausgesondert: kein Antrag mehr.
        sql(t.app, "UPDATE mat_item SET lock_state = 'ausgesondert' WHERE id = ?", (t.s1,))
        r = beantragen(t.w, t.s1, serial_no="AN-S2")
        assert r.status_code == 409 and "ausgesondert" in r.json["error"], r.get_json()
        assert artikel_lesen(t.w, t.s1)["darf_antrag"] is False
        # Liste und Zahlen.
        d = t.w.get("/api/material/antraege").json
        assert d["filter"] == "offen" and d["zu_entscheiden"] == 2 and {x["id"] for x in d["antraege"]} == {a_w["id"], a_p}
        assert d["antraege"][0]["artikel"]["inventory_no"] and d["antraege"][0]["artikel"]["gliederung"] == "OG Musterstadt"
        assert all(x["entscheiden"] for x in d["antraege"])
        d = t.p.get("/api/material/antraege").json
        assert [x["id"] for x in d["antraege"]] == [a_p] and d["zu_entscheiden"] == 0 and not d["antraege"][0]["entscheiden"]
        for c in (t.f, t.mv, t.adm):
            d = c.get("/api/material/antraege").json
            assert d["antraege"] == [] and d["zu_entscheiden"] == 0, d
        assert t.k["nutzer"].get("/api/material/antraege").status_code == 403
        # Entscheiden: nur der Materialwart des Ordners.
        for c in (t.p, t.f, t.mv, t.adm):
            for f in (bestaetigen, ablehnen):
                r = f(c, a_w["id"], antwort="x")
                assert r.status_code == 403 and NUR_ZUSTAENDIG in r.json["error"], r.get_json()
        assert bestaetigen(t.k["nutzer"], a_w["id"]).status_code == 403
        assert bestaetigen(t.w, 999999).status_code == 404 and ablehnen(t.w, 999999, antwort="x").status_code == 404
        assert bestaetigen(t.w, a_w["id"]).status_code == 200
        assert ablehnen(t.w, a_p, antwort="Platzhalter: Datum stimmt").status_code == 200
        assert item(t.app, t.k1)["serial_no"] == "AN-101" and item(t.app, t.g1)["manufactured_on"] == "2024-01"
        # Erledigte: „erledigt“ zeigt beide, „offen“ keinen mehr.
        d = t.w.get("/api/material/antraege?status=erledigt").json
        assert {x["status"] for x in d["antraege"]} == {"bestaetigt", "abgelehnt"} and d["zu_entscheiden"] == 0, d
        assert t.w.get("/api/material/antraege").json["antraege"] == []
        assert [x["status"] for x in t.p.get("/api/material/antraege?status=alle").json["antraege"]] == ["abgelehnt"]
    print("Rechte bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_zustaendig (Wunsch vom 24.10.2026, E5–E7).
def test_zustaendig():
    with antrag_post() as mails, tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        konten(t)
        r = beantragen(t.w, t.k1, serial_no="AN-101", purchased_on="2024-06", begruendung="Platzhalter zuständig")
        assert r.status_code == 201, r.get_json()
        a = r.json["antrag"]
        kid = a["id"]
        assert [x["feld"] for x in a["aenderungen"]] == ["serial_no", "purchased_on"], a
        assert a["eigen"] and a["entscheiden"] and a["felder_text"] == "Seriennummer, Kauf", a
        # Mail an die zuständigen Materialwarte ohne den Antragsteller.
        assert sorted(m[0] for m in mails) == ["fremd@example.org", "wart2@example.org"], mails
        # Liste, Zahl und Übersicht: nur eigene und zu entscheidende (E7).
        for c, sieht, zahl in ((t.w, True, 1), (t.wart2, True, 1), (t.fremd, True, 1), (t.nachbar, False, 0),
                               (t.alt, False, 0), (t.p, False, 0), (t.f, False, 0), (t.mv, False, 0), (t.adm, False, 0)):
            d = liste(c)
            assert ([x["id"] for x in d["antraege"]] == [kid]) is sieht and d["zu_entscheiden"] == zahl, (c, d)
            assert c.get("/api/material/start").json["antraege_offen"] == zahl
        assert t.k["nutzer"].get("/api/material/antraege").status_code == 403
        # Artikelseite und Journal wie bisher: jeder Leser sieht den offenen Antrag; entscheiden nur Zuständige.
        for c, inhalt, entscheiden in ((t.f, False, False), (t.p, True, False), (t.mv, True, False),
                                       (t.wart2, True, True)):
            x = artikel_lesen(c, t.k1)
            assert x["antrag_offen"] and x["antraege"][0]["inhalt"] is inhalt and x["darf_entscheiden"] is entscheiden, c
            assert x["darf_antrag"] is False
        # Entscheiden: nicht lesbar 404, lesbar ohne Zuständigkeit 403.
        unbekannt = bestaetigen(t.wart2, 999999)
        for c in (t.nachbar,):
            r = bestaetigen(c, kid)
            assert r.status_code == 404 and r.get_json() == unbekannt.get_json(), r.get_json()
        for c in (t.alt, t.p, t.f, t.mv, t.adm):
            for f in (bestaetigen, ablehnen):
                r = f(c, kid, antwort="Platzhalter")
                assert r.status_code == 403 and NUR_ZUSTAENDIG in r.json["error"], (c, r.get_json())
        assert bestaetigen(t.k["nutzer"], kid).status_code == 403
        assert t.app.test_client().post(f"/api/material/antraege/{kid}/bestaetigen", json={}).status_code == 401
        # E5: Der Antragsteller ist zuständig und bestätigt selbst – kein Vier-Augen, kein Bescheid an sich selbst.
        mails.clear()
        r = bestaetigen(t.w, kid)
        assert r.status_code == 200 and r.json["antrag"]["status"] == "bestaetigt", r.get_json()
        assert mails == [] and (item(t.app, t.k1)["serial_no"], item(t.app, t.k1)["purchased_on"]) == ("AN-101", "2024-06")
        # Materialwart aus einer fremden Gliederung entscheidet einen Antrag des Prüfers.
        kid2 = beantragen(t.p, t.k1, first_use_on="2024-07").json["antrag"]["id"]
        assert bestaetigen(t.fremd, kid2).status_code == 200 and item(t.app, t.k1)["first_use_on"] == "2024-07"
        # E6: Die Material-Verwaltung gibt sich die Verwalterfreigabe selbst und entscheidet dann.
        kid3 = beantragen(t.p, t.k1, serial_no="AN-102").json["antrag"]["id"]
        r = t.mv.post(f"/api/material/ordner/{t.gid}/freigaben", headers=H,
                      json={"user_id": t.k["katalog_id"], "grundrecht": "verwalten"})
        assert r.status_code == 201, r.get_json()
        # Sie hatte schon „lesen“ an der Gliederung – die Zeile wird zu „verwalten“ (Journal am Ordner).
        assert any(e["action"] in ("freigabe_erteilt", "freigabe_geaendert") for e in zeilen_dict(
            t.app, "SELECT action FROM mat_audit WHERE entity = 'folder' AND entity_id = ?", (t.gid,)))
        d = liste(t.mv)
        assert [x["id"] for x in d["antraege"]] == [kid3] and d["zu_entscheiden"] == 1 and d["antraege"][0]["entscheiden"]
        assert ablehnen(t.mv, kid3, antwort="Platzhalter MV").status_code == 200
        # Die fremde Gliederung B: dort entscheidet sie ohne Freigabe nicht (adm beantragt, B hat keinen Materialwart).
        fb_geprueft = t.fb
        sql(t.app, "INSERT INTO mat_inspection (item_id, kind, inspector_name, inspected_on, result, created_at, "
                   "updated_at, completed_at) VALUES (?, 'eingang', 'Prüfer', '2026-10-01', 'einsatzbereit', "
                   "'2026-10-01T08:00:00+00:00', '2026-10-01T08:00:00+00:00', '2026-10-01T08:00:00+00:00')",
            (fb_geprueft,))
        kid4 = beantragen(t.mv, fb_geprueft, serial_no="AN-B2").json["antrag"]["id"]
        assert bestaetigen(t.mv, kid4).status_code == 403     # ihre Freigabe gilt an A, nicht an B
        assert bestaetigen(t.fremd, kid4).status_code == 200  # fremd verwaltet B
    print("Zuständig bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_ohne_zustaendige (Wunsch vom 24.10.2026).
def test_ohne_zustaendige():
    """Gliederung B hat nur fremd als Materialwart. Ohne jedes zuständige Konto geht die Mail an die Material-Verwaltung
    (mit dem Hinweis auf die Verwalterfreigabe), der Antrag trägt „ohne_zustaendige“; ist der Antragsteller der einzige
    zuständige, geht keine Mail; fehlt nur die Adresse, kein Rückfall."""
    with antrag_post() as mails, tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        sql(t.app, "INSERT INTO mat_inspection (item_id, kind, inspector_name, inspected_on, result, created_at, "
                   "updated_at, completed_at) VALUES (?, 'eingang', 'Prüfer', '2026-10-01', 'einsatzbereit', "
                   "'2026-10-01T08:00:00+00:00', '2026-10-01T08:00:00+00:00', '2026-10-01T08:00:00+00:00')", (t.fb,))
        r = beantragen(t.adm, t.fb, serial_no="AN-B3")
        assert r.status_code == 201 and r.json["antrag"]["ohne_zustaendige"] is True, r.get_json()
        assert [m[0] for m in mails] == ["katalog@example.org"], mails
        assert "keinen Materialwart mit Freigabe „verwalten“" in mails[0][2] and "/materialablage/bestand/antraege" in mails[0][2]
        assert zeilen_dict(t.app, "SELECT COUNT(*) AS n FROM mat_audit WHERE action = 'antrag_gestellt'")[0]["n"] == 1
        assert zurueckziehen(t.adm, r.json["antrag"]["id"]).status_code == 200
        # Der Antragsteller ist der einzige Zuständige: keine Mail, er entscheidet selbst.
        einzig, einzig_id = neues_konto(t.app, "einzig@example.org", name="Einzig Wart")
        freigeben(t.adm, t.gid_b, einzig_id, "verwalten")
        mails.clear()
        r = beantragen(einzig, t.fb, serial_no="AN-B4")
        assert r.status_code == 201 and r.json["mail"] is False and mails == [], (r.get_json(), mails)
        assert r.json["antrag"]["ohne_zustaendige"] is False and r.json["antrag"]["entscheiden"] is True
        assert bestaetigen(einzig, r.json["antrag"]["id"]).status_code == 200
        # Zuständig ohne Adresse: kein Rückfall an die Material-Verwaltung.
        sql(t.app, "UPDATE users SET email = '' WHERE id = ?", (einzig_id,))
        mails.clear()
        r = beantragen(t.adm, t.fb, serial_no="AN-B5")
        assert r.status_code == 201 and r.json["mail"] is False and mails == [], (r.get_json(), mails)
    print("Ohne Zuständige bestanden.")


# Herkunft: test_material_antrag_vor_pruefung.py::test_vor_der_ersten_pruefung (Wunsch vom 29.11.2026).
def test_vor_der_ersten_pruefung():
    with antrag_post() as mails, tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        neu = t.neu1                                   # Karabiner, ungeprüft, SN AN-NEU, ohne Herstelldatum
        assert not artikel_lesen(t.p, neu)["stammdaten_fest"]
        # Wer darf: der Prüfer ja; der Materialwart nicht (er ändert direkt); die Führungskraft nicht.
        assert artikel_lesen(t.p, neu)["darf_antrag"] is True
        assert artikel_lesen(t.w, neu)["darf_antrag"] is False and artikel_lesen(t.f, neu)["darf_antrag"] is False
        r = beantragen(t.w, neu, serial_no="AN-NEU-W")
        assert r.status_code == 409 and "noch nicht geprüft" in r.json["error"], r.get_json()
        assert beantragen(t.f, neu, serial_no="AN-NEU-F").status_code == 403
        # Der Prüfer beantragt Seriennummer und Herstelldatum; die Mail sagt, dass der Artikel ungeprüft ist.
        r = beantragen(t.p, neu, serial_no="AN-NEU-2", manufactured_on="2024-02", begruendung="Platzhalter: Etikett")
        assert r.status_code == 201, r.get_json()
        kid = r.json["antrag"]["id"]
        assert [m[0] for m in mails] == ["wart@example.org"], mails
        assert "beantragt eine Änderung an den Stammdaten (der Artikel ist noch nicht geprüft):" in mails[0][2], mails[0][2]
        assert "seit der ersten Prüfung" not in mails[0][2]
        a = artikel_lesen(t.p, neu)
        assert a["antrag_offen"] and a["darf_antrag"] is False and a["antraege"][0]["inhalt"]
        # Bestätigt: Die Werte stehen am Artikel, jede Zeile ist angewendet, das Journal nennt den Antrag.
        assert bestaetigen(t.w, kid).status_code == 200
        x = item(t.app, neu)
        assert (x["serial_no"], x["manufactured_on"]) == ("AN-NEU-2", "2024-02"), x
        assert all(z["applied_at"] for z in zeilen_dict(t.app, "SELECT applied_at FROM mat_item_change WHERE id = ? OR group_id = ?",
                                                    (kid, kid)))
        assert journal(t.app, neu, "antrag_bestaetigt")[-1]["nachher"]["antrag"] == kid
        assert artikel_lesen(t.p, neu)["darf_antrag"] is True and not artikel_lesen(t.p, neu)["stammdaten_fest"]
        # Auch das Produkt (vor der ersten Prüfung im Antragsdialog wie danach).
        r = beantragen(t.p, neu, product_id=t.sonst)
        assert r.status_code == 201, r.get_json()
        assert bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        assert item(t.app, neu)["product_id"] == t.sonst
        # Ändert der Materialwart inzwischen direkt, lässt sich der Antrag nur noch ablehnen.
        kid = beantragen(t.p, neu, serial_no="AN-NEU-3").json["antrag"]["id"]
        r = t.w.put(f"/api/material/artikel/{neu}", json={"serial_no": "AN-NEU-4"})
        assert r.status_code == 200, r.get_json()
        r = bestaetigen(t.w, kid)
        assert r.status_code == 409, r.get_json()
        assert ablehnen(t.w, kid, antwort="Platzhalter: schon geändert").status_code == 200
        assert item(t.app, neu)["serial_no"] == "AN-NEU-4"
        # Nach der ersten Prüfung beantragt auch der Materialwart (wie bisher).
        antrag_pruefen(t.p, neu)
        assert artikel_lesen(t.w, neu)["darf_antrag"] is True and artikel_lesen(t.p, neu)["darf_antrag"] is True
    print("Antrag vor der ersten Prüfung bestanden.")


# Herkunft: test_material_antrag.py::test_eingaben (Entscheidungen vom 21.10.2026).
def test_eingaben():
    """Begründung Pflicht, etwas muss sich ändern; Seriennummer nicht STR-…, je Produkt eindeutig (sichtbar: 409 mit
    Inventarnummer; fremd: 409 ohne, protokolliert); Herstelldatum Format, nicht in der Zukunft, nicht nach dem Kauf,
    nicht entfernen; ein offener Antrag je Artikel (409, auch für ein anderes Feld); beide Felder in einem Antrag: ein
    Sammelantrag (Kopf und Folgezeile), ein Journaleintrag."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        k1 = item(t.app, t.k1)
        faelle = [
            ({"serial_no": "AN-101", "begruendung": ""}, 400, "Begründung"),
            ({"serial_no": "AN-101", "begruendung": "   "}, 400, "Begründung"),
            ({}, 400, "mindestens ein Feld"),
            ({"serial_no": "  "}, 400, "mindestens ein Feld"),
            ({"serial_no": "AN-100"}, 400, "mindestens ein Feld"),
            ({"serial_no": "STR-000123"}, 400, "STR-"),
            ({"serial_no": "x" * 81}, 400, "zu lang"),
            ({"serial_no": "AN-NEU"}, 409, k1["inventory_no"][:2]),               # gibt es bei neu1 (sichtbar)
            ({"manufactured_on": "2024-03"}, 400, "mindestens ein Feld"),
            ({"manufactured_on": "03/2024"}, 400, "Monat (JJJJ-MM)"),
            ({"manufactured_on": "2099-01"}, 400, "Zukunft"),
            ({"manufactured_on": "2024-06"}, 400, "Kaufdatum"),
            ({"manufactured_on": "2024-02", "herstellung_entfernen": True}, 400, HERST_BLEIBT),
            ({"herstellung_entfernen": True}, 400, HERST_BLEIBT),
            ({"manufactured_on": ""}, 400, HERST_BLEIBT),
            ({"serial_no": "AN-101", "begruendung": "x" * 1001}, 400, "zu lang"),
        ]
        for d, code, text in faelle:
            r = beantragen(t.w, t.k1, **d)
            assert r.status_code == code and text in r.json["error"], (d, r.status_code, r.get_json())
        r = beantragen(t.w, t.k1, serial_no="AN-NEU")
        assert "M-" in r.json["error"], r.get_json()
        # Fremde Dublette: dieselbe Nummer bei demselben Produkt in B – 409 ohne Inventarnummer, protokolliert.
        r = beantragen(t.w, t.k1, serial_no="an-b1")
        assert r.status_code == 409 and "Bereich, den du nicht siehst" in r.json["error"], r.get_json()
        assert zeilen_dict(t.app, "SELECT art FROM mat_global_search ORDER BY id DESC LIMIT 1")[0]["art"] == "dublette"
        r = beantragen(t.w, t.g1, herstellung_entfernen=True)
        assert r.status_code == 400 and HERST_BLEIBT in r.json["error"], r.get_json()
        assert antraege(t.app, t.k1) == [] and antraege(t.app, t.g1) == []
        # Beide Felder auf einmal: ein Sammelantrag – Kopf und Folgezeile mit derselben Begründung, ein Journaleintrag.
        r = beantragen(t.w, t.k1, serial_no="AN-101", manufactured_on="2024-02", begruendung="Platzhalter beide")
        assert r.status_code == 201 and [x["feld"] for x in r.json["antrag"]["aenderungen"]] == ["serial_no",
                                                                                                "manufactured_on"]
        z = antraege(t.app, t.k1)
        assert [(x["field"], x["old_value"], x["new_value"], x["reason"], x["created_by_name"], x["group_id"]) for x in z] == [
            ("serial_no", "AN-100", "AN-101", "Platzhalter beide", "wart", None),
            ("manufactured_on", "2024-03", "2024-02", "Platzhalter beide", "wart", z[0]["id"])], z
        j = journal(t.app, t.k1, "antrag_gestellt")
        assert len(j) == 1 and j[0]["vorher"] == {"serial_no": "AN-100", "manufactured_on": "2024-03"}, j
        assert j[0]["nachher"]["antrag"] == z[0]["id"] and j[0]["user_name"] == "wart"
        assert j[0]["nachher"]["begruendung"] == "Platzhalter beide"
        # Ein offener Antrag je Artikel – auch für ein anderes Feld und einen anderen Antragsteller.
        for d in ({"serial_no": "AN-102"}, {"purchased_on": "2024-06"}):
            r = beantragen(t.p, t.k1, **d)
            assert r.status_code == 409 and "läuft schon ein Änderungsantrag" in r.json["error"], r.get_json()
        r = beantragen(t.w, t.fb, herstellung_entfernen=True)
        assert r.status_code == 404
        r = beantragen(t.adm, t.fb, serial_no="AN-B9")
        assert r.status_code == 409 and "noch nicht geprüft" in r.json["error"], r.get_json()
        assert item(t.app, t.k1)["serial_no"] == "AN-100"
    print("Eingaben bestanden.")


# --- 2. Entscheiden: bestätigen, ablehnen, Sammelantrag, zurückziehen ----------------------------------------------------

# Herkunft: test_material_antrag.py::test_entscheiden (Entscheidungen vom 21.10.2026).
def test_entscheiden():
    """STR → Herstellernummer bestätigt (vom Materialwart des Ordners): Nummer am Artikel, serial_generated 0, applied_at,
    Journal mit alt/neu, Antragsteller, Bestätiger, Begründung; zweites Entscheiden 409. Textil: Lebensende rechnet neu.
    Eindeutigkeit beim Bestätigen (anderer Antrag hat die Nummer inzwischen bekommen) 409; Stand geändert 409;
    ausgesondert nur ablehnen. Ablehnen nur mit Begründung, Artikel unverändert, Journal. Danach ist ein neuer Antrag
    möglich. Die Material-Verwaltung beantragt (sie verwaltet alles) – entscheiden darf sie ohne eigene
    Verwalterfreigabe nicht, der Materialwart schon."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        r = beantragen(t.p, t.k2, serial_no="HN-777", begruendung="Platzhalter: Herstellernummer gefunden")
        aid = r.json["antrag"]["id"]
        r = bestaetigen(t.w, aid, antwort="Platzhalter Anmerkung")
        assert r.status_code == 200 and r.json["antrag"]["status"] == "bestaetigt", r.get_json()
        z = item(t.app, t.k2)
        assert (z["serial_no"], z["serial_generated"]) == ("HN-777", 0), z
        a = antraege(t.app, t.k2)[0]
        assert a["applied_at"] and a["resolved_by_name"] == "wart" and a["answer"] == "Platzhalter Anmerkung", a
        j = journal(t.app, t.k2, "antrag_bestaetigt")
        assert len(j) == 1 and j[0]["user_name"] == "wart", j
        assert j[0]["vorher"] == {"serial_no": t.str_nr, "serial_generated": True}, j
        assert j[0]["nachher"] == {"serial_no": "HN-777", "serial_generated": False, "antrag": aid, "beantragt_von": "pruefer",
                                   "begruendung": "Platzhalter: Herstellernummer gefunden",
                                   "anmerkung": "Platzhalter Anmerkung"}, j
        for f in (bestaetigen, ablehnen):
            r = f(t.w, aid, antwort="noch einmal")
            assert r.status_code == 409 and "schon entschieden" in r.json["error"], r.get_json()
        a = artikel_lesen(t.w, t.k2)
        assert a["antraege"] == [] and a["serial_no"] == "HN-777"
        assert any(e["action"] == "antrag_bestaetigt" for e in a["journal"])
        # Festgeschriebene Protokolle bleiben, wie sie sind: Prüfsumme der Datei unverändert und gültig.
        x = zeilen_dict(t.app, "SELECT id FROM mat_inspection WHERE item_id = ? AND completed_at IS NOT NULL", (t.k2,))[0]
        assert t.w.get(f"/materialablage/pruefung/{x['id']}/pdf").status_code == 200

        # Textil: neues Herstelldatum → Lebensende neu (10 Jahre).
        aid = beantragen(t.p, t.g1, manufactured_on="2023-07").json["antrag"]["id"]
        assert item(t.app, t.g1)["retire_by"] == "2034-01-01"
        assert bestaetigen(t.w, aid).status_code == 200
        z = item(t.app, t.g1)
        assert (z["manufactured_on"], z["retire_by"]) == ("2023-07", "2033-07-01"), z
        j = journal(t.app, t.g1, "antrag_bestaetigt")[0]
        assert j["vorher"] == {"manufactured_on": "2024-01", "retire_by": "2034-01-01"}, j
        assert "anmerkung" not in j["nachher"] and j["nachher"]["beantragt_von"] == "pruefer"

        # Eindeutigkeit beim Bestätigen: zwei Anträge auf dieselbe neue Nummer – der zweite scheitert erst jetzt.
        a1 = beantragen(t.p, t.k1, serial_no="HN-900").json["antrag"]["id"]
        k3 = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="AN-300")["id"]
        antrag_pruefen(t.p, k3)
        a2 = beantragen(t.p, k3, serial_no="hn-900").json["antrag"]["id"]
        assert bestaetigen(t.w, a1).status_code == 200
        r = bestaetigen(t.w, a2)
        assert r.status_code == 409 and "gibt es bei diesem Produkt schon" in r.json["error"], r.get_json()
        assert antraege(t.app, k3)[0]["status"] == "offen" and item(t.app, k3)["serial_no"] == "AN-300"
        d = {x["id"]: x for x in t.w.get("/api/material/antraege").json["antraege"]}
        assert d[a2]["passt"] is True
        # Ablehnen: Begründung Pflicht, Artikel unverändert, Journal.
        assert ablehnen(t.w, a2).status_code == 400 and ablehnen(t.w, a2, antwort=" ").status_code == 400
        r = ablehnen(t.w, a2, antwort="Platzhalter: Nummer vergeben")
        assert r.status_code == 200 and r.json["antrag"]["status"] == "abgelehnt", r.get_json()
        assert item(t.app, k3)["serial_no"] == "AN-300" and antraege(t.app, k3)[0]["applied_at"] is None
        j = journal(t.app, k3, "antrag_abgelehnt")
        assert j[0]["nachher"] == {"antrag": a2, "feld": "Seriennummer", "ablehnung": "Platzhalter: Nummer vergeben"}, j
        # Danach ist ein neuer Antrag möglich.
        assert beantragen(t.w, k3, serial_no="HN-901").status_code == 201

        # Stand geändert (an Dienst und Trigger vorbei nachgestellt): bestätigen 409, ablehnen geht.
        a3 = beantragen(t.p, t.s1, serial_no="AN-S9").json["antrag"]["id"]
        ohne_trigger(t.app, "UPDATE mat_item SET serial_no = 'AN-S8' WHERE id = ?", (t.s1,))
        assert [x["passt"] for x in t.w.get("/api/material/antraege").json["antraege"] if x["id"] == a3] == [False]
        r = bestaetigen(t.w, a3)
        assert r.status_code == 409 and "nicht mehr den Wert" in r.json["error"], r.get_json()
        assert ablehnen(t.w, a3, antwort="Platzhalter: Stand geändert").status_code == 200
        # Ausgesondert nach dem Antrag: nur noch ablehnen.
        a4 = beantragen(t.p, t.s1, manufactured_on="2022-05").json["antrag"]["id"]
        sql(t.app, "UPDATE mat_item SET lock_state = 'ausgesondert' WHERE id = ?", (t.s1,))
        r = bestaetigen(t.w, a4)
        assert r.status_code == 409 and "nur noch ablehnen" in r.json["error"], r.get_json()
        assert ablehnen(t.w, a4, antwort="Platzhalter: ausgesondert").status_code == 200

        # Die Material-Verwaltung beantragt (sie verwaltet alles), entscheiden darf sie ohne eigene Verwalterfreigabe nicht.
        r = beantragen(t.mv, t.fb, serial_no="AN-B9")
        assert r.status_code == 409 and "noch nicht geprüft" in r.json["error"]
        aid = beantragen(t.mv, t.k1, manufactured_on="2024-01").json["antrag"]["id"]
        assert t.mv.get("/api/material/antraege").json["antraege"][0]["eigen"] is True
        assert bestaetigen(t.mv, aid).status_code == 403
        assert bestaetigen(t.w, aid).status_code == 200
        j = journal(t.app, t.k1, "antrag_bestaetigt")[-1]
        assert j["user_name"] == "wart" and j["nachher"]["beantragt_von"] == "katalog", j
        assert item(t.app, t.k1)["manufactured_on"] == "2024-01"
    print("Entscheiden bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_sammelantrag (Wunsch vom 24.10.2026).
def test_sammelantrag():
    with antrag_post() as mails, tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        r = t.mv.post("/api/material/produkte", json={"category_id": t.ids["karabiner"], "manufacturer": "Testwerk",
                                                      "model": "HMS Gamma", "article_no": "HG-1",
                                                      "material_kind": "metall_hardware", "interval_months": 12})
        hms2 = r.json["produkt"]["id"]
        vorher = item(t.app, t.k1)
        # Ganz oder gar nicht: Kauf vor der Herstellung → 400, nichts gespeichert.
        r = beantragen(t.p, t.k1, manufactured_on="2024-06", purchased_on="2024-05")
        assert r.status_code == 400 and "Kaufdatum liegt vor dem Herstelldatum" in r.json["error"], r.get_json()
        assert antraege(t.app, t.k1) == []
        mails.clear()
        r = beantragen(t.p, t.k1, product_id=hms2, serial_no="AN-SAMMEL", manufactured_on="2024-02",
                       purchased_on="2024-04", first_use_on="2024-05", interval_months=6,
                       notes="wird nicht beantragt", begruendung="Platzhalter Sammelantrag")
        assert r.status_code == 201, r.get_json()
        a = r.json["antrag"]
        kid = a["id"]
        felder = ["product_id", "serial_no", "manufactured_on", "purchased_on", "first_use_on", "interval_months"]
        assert [x["feld"] for x in a["aenderungen"]] == felder, a
        assert a["aenderungen"][0]["neu_text"] == "Testwerk HMS Gamma (HG-1)" and a["aenderungen"][5]["neu_text"] == "6 Monate"
        z = antraege(t.app, t.k1)
        assert z[0]["group_id"] is None and all(x["group_id"] == kid for x in z[1:]) and len(z) == 6, z
        assert {x["reason"] for x in z} == {"Platzhalter Sammelantrag"} and len({x["created_at"] for x in z}) == 1
        j = journal(t.app, t.k1, "antrag_gestellt")
        assert len(j) == 1 and j[0]["nachher"]["antrag"] == kid and j[0]["nachher"]["produkt"] == "Testwerk HMS Gamma (HG-1)"
        assert j[0]["vorher"]["serial_no"] == "AN-100" and j[0]["nachher"]["interval_months"] == 6, j
        assert len(mails) == 1 and "Produkt:" in mails[0][2] and "Prüfintervall: (leer) → 6 Monate" in mails[0][2], mails
        assert "(Produkt, Seriennummer, Herstellung, Kauf, Erstgebrauch, Prüfintervall)" in mails[0][1]
        # Höchstens ein offener Antrag je Artikel – auch für ein anderes Feld und ein anderes Konto.
        r = beantragen(t.w, t.k1, notes="x", purchased_on="2024-03")
        assert r.status_code == 409 and "läuft schon ein Änderungsantrag" in r.json["error"], r.get_json()
        # Listen zeigen EINE Karte, die Folgezeilen sind keine eigenen Anträge.
        assert [x["id"] for x in liste(t.w)["antraege"]] == [kid]
        assert bestaetigen(t.w, z[2]["id"]).status_code == 200            # die Nummer einer Folgezeile meint den Kopf
        n = item(t.app, t.k1)
        assert (n["product_id"], n["serial_no"], n["manufactured_on"], n["purchased_on"], n["first_use_on"],
                n["interval_months"]) == (hms2, "AN-SAMMEL", "2024-02", "2024-04", "2024-05", 6), n
        assert n["notes"] == vorher["notes"]
        assert all(x["status"] == "bestaetigt" and x["applied_at"] for x in antraege(t.app, t.k1))
        j = journal(t.app, t.k1, "antrag_bestaetigt")
        assert len(j) == 1 and j[0]["nachher"]["produkt"] == "Testwerk HMS Gamma (HG-1)" and j[0]["nachher"]["antrag"] == kid
        assert set(felder) <= set(j[0]["nachher"]), j
        # Kürzeres Intervall: Die nächste Prüfung rückt vor (höchstens heute + 6 Monate).
        assert n["next_due_on"] <= (_heute() + timedelta(days=186)).isoformat(), n
        # Wert inzwischen anders → nur ablehnen.
        kid2 = beantragen(t.w, t.k1, purchased_on="2024-03", first_use_on="2024-06").json["antrag"]["id"]
        ohne_trigger(t.app, "UPDATE mat_item SET first_use_on = '2024-08' WHERE id = ?", (t.k1,))
        x = liste(t.w)["antraege"][0]
        assert x["passt"] is False and [y["passt"] for y in x["aenderungen"]] == [True, False], x
        r = bestaetigen(t.w, kid2)
        assert r.status_code == 409 and "nicht mehr den Wert" in r.json["error"], r.get_json()
        assert item(t.app, t.k1)["purchased_on"] == "2024-04"
        assert ablehnen(t.w, kid2, antwort="Platzhalter Stand").status_code == 200
        assert {x["status"] for x in antraege(t.app, t.k1) if x["id"] >= kid2} == {"abgelehnt"}
        j = journal(t.app, t.k1, "antrag_abgelehnt")[-1]
        assert j["nachher"] == {"antrag": kid2, "feld": "Kauf, Erstgebrauch", "ablehnung": "Platzhalter Stand"}, j
        # Zurückziehen: die ganze Gruppe.
        kid3 = beantragen(t.p, t.k1, purchased_on="2024-03", interval_months="").json["antrag"]["id"]
        assert zurueckziehen(t.p, kid3).status_code == 200
        assert {x["status"] for x in antraege(t.app, t.k1) if x["id"] >= kid3} == {"zurueckgezogen"}
        assert journal(t.app, t.k1, "antrag_zurueckgezogen")[-1]["nachher"]["feld"] == "Kauf, Prüfintervall"
        # Nichts geändert, nur gleiche Werte: 400.
        r = beantragen(t.w, t.k1, purchased_on="2024-04", serial_no="AN-SAMMEL")
        assert r.status_code == 400 and "mindestens ein Feld" in r.json["error"], r.get_json()
    print("Sammelantrag bestanden.")


# Herkunft: test_material_antrag.py::test_zurueckziehen (Entscheidungen vom 21.10.2026 zur Prüfung).
def test_zurueckziehen():
    """GEÄNDERT am 21.10.2026: Den offenen Antrag zieht der Antragsteller selbst zurück – nur seinen eigenen (sonst 404,
    auch für Materialwart und Material-Verwaltung), nur offen (sonst 409), nur solange er den Artikel liest (sonst 404).
    Stand „zurückgezogen“ mit ihm als Handelndem, keine Antwort, keine Mail; Journal „Änderungsantrag zurückgezogen“ (für
    Leser ohne Namen), auch im Lebenslauf; danach weder bestätigen noch ablehnen; die Zahl der zu entscheidenden sinkt,
    unter „erledigt“ steht er; neu beantragen geht. Der Trigger lässt das Zurückziehen nur dem Antragsteller."""
    with antrag_post() as liste, tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        aid = beantragen(t.p, t.k1, serial_no="AN-150").json["antrag"]["id"]
        aid2 = beantragen(t.w, t.g1, manufactured_on="2023-12").json["antrag"]["id"]
        assert t.w.get("/api/material/antraege").json["zu_entscheiden"] == 2
        mails = len(liste)
        for c in (t.w, t.mv, t.adm, t.f):
            r = zurueckziehen(c, aid)
            assert r.status_code == 404 and r.json["error"] == "Änderungsantrag nicht gefunden.", r.get_json()
        assert zurueckziehen(t.k["nutzer"], aid).status_code in (403, 404)
        assert zurueckziehen(t.p, 999999).status_code == 404
        assert antraege(t.app, t.k1)[0]["status"] == "offen"
        r = zurueckziehen(t.p, aid)
        assert r.status_code == 200 and (r.json["antrag"]["status"], r.json["antrag"]["status_text"]) == (
            "zurueckgezogen", "zurückgezogen"), r.get_json()
        z = antraege(t.app, t.k1)[0]
        assert (z["status"], z["resolved_by"], z["resolved_by_name"], z["answer"], z["applied_at"]) == (
            "zurueckgezogen", t.k["pruefer_id"], "pruefer", "", None) and z["resolved_at"], z
        assert item(t.app, t.k1)["serial_no"] == "AN-100" and len(liste) == mails
        j = journal(t.app, t.k1, "antrag_zurueckgezogen")
        assert len(j) == 1 and j[0]["user_name"] == "pruefer" and j[0]["vorher"] is None, j
        assert j[0]["nachher"] == {"antrag": aid, "feld": "Seriennummer"}, j
        # Endzustand: kein zweites Mal, weder bestätigen noch ablehnen.
        r = zurueckziehen(t.p, aid)
        assert r.status_code == 409 and "schon entschieden" in r.json["error"], r.get_json()
        for f in (bestaetigen, ablehnen):
            assert f(t.w, aid, antwort="Platzhalter").status_code == 409
        # Zähler, Listen, Artikel.
        d = t.w.get("/api/material/antraege").json
        assert d["zu_entscheiden"] == 1 and [x["id"] for x in d["antraege"]] == [aid2]
        erl = t.w.get("/api/material/antraege?status=erledigt").json["antraege"]
        assert [(x["id"], x["status"]) for x in erl] == [(aid, "zurueckgezogen")], erl
        assert [(x["id"], x["status"]) for x in t.p.get("/api/material/antraege?status=alle").json["antraege"]] == [
            (aid, "zurueckgezogen")]
        assert artikel_lesen(t.p, t.k1)["antraege"] == [] and [(x["id"], x["eigen"]) for x in artikel_lesen(t.p, t.g1)["antraege"]] == [
            (aid2, False)]
        assert [(x["id"], x["eigen"]) for x in artikel_lesen(t.w, t.g1)["antraege"]] == [(aid2, True)]
        assert beantragen(t.p, t.k1, serial_no="AN-151").status_code == 201
        # Leser: ohne Namen; Lebenslauf nennt den Eintrag.
        e = [x for x in artikel_lesen(t.f, t.k1)["journal"] if x["action"] == "antrag_zurueckgezogen"]
        assert len(e) == 1 and e[0]["user_name"] == "(Person)", e
        text = pdf_rohtext(t.w.get(f"/materialablage/artikel/{t.k1}/lebenslauf.pdf").data)
        assert "Änderungsantrag zurückgezogen" in " ".join(text.split()), text
        # Materialwart und Material-Verwaltung ziehen ihre eigenen zurück.
        assert zurueckziehen(t.w, aid2).status_code == 200
        aid3 = beantragen(t.mv, t.g1, manufactured_on="2023-12").json["antrag"]["id"]
        assert zurueckziehen(t.mv, aid3).status_code == 200 and item(t.app, t.g1)["manufactured_on"] == "2024-01"
        # Wer den Artikel nicht mehr liest (in eine fremde Gliederung verschoben): 404 – wie in seiner Liste.
        aid4 = beantragen(t.p, t.s1, serial_no="AN-S7").json["antrag"]["id"]
        heimat = item(t.app, t.s1)["folder_id"]
        sql(t.app, "UPDATE mat_item SET folder_id = ? WHERE id = ?", (item(t.app, t.fb)["folder_id"], t.s1))
        assert zurueckziehen(t.p, aid4).status_code == 404
        sql(t.app, "UPDATE mat_item SET folder_id = ? WHERE id = ?", (heimat, t.s1))
        assert zurueckziehen(t.p, aid4).status_code == 200
        # Trigger: zurückziehen nur mit der Kennung des Antragstellers, ohne Antwort; Kontolöschen danach geht.
        aid5 = beantragen(t.p, t.s1, serial_no="AN-S8").json["antrag"]["id"]
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            for wer, antwort in ((t.k["wart_id"], ""), (None, ""), (t.k["pruefer_id"], "Platzhalter")):
                try:
                    conn.execute("UPDATE mat_item_change SET status = 'zurueckgezogen', resolved_by = ?, answer = ?, "
                                 "resolved_by_name = 'x', resolved_at = 'x' WHERE id = ?", (wer, antwort, aid5))
                    raise AssertionError((wer, antwort))
                except sqlite3.IntegrityError as e:
                    assert "nur der Antragsteller" in str(e), e
            conn.execute("UPDATE mat_item_change SET created_by = NULL, resolved_by = NULL WHERE id = ?", (aid,))
            try:
                conn.execute("UPDATE mat_item_change SET status = 'offen', resolved_at = NULL WHERE id = ?", (aid,))
                raise AssertionError("wieder offen")
            except sqlite3.IntegrityError as e:
                assert ANTRAG_FEST in str(e), e
            conn.commit()
        finally:
            conn.close()
    print("Zurückziehen bestanden.")


# Herkunft: test_material_antrag.py::test_bescheid_nur_mit_recht (Prüfung vom 21.10.2026, Befund 2).
def test_bescheid_nur_mit_recht():
    """Befund 2: Den Bescheid bekommt der Antragsteller nur, solange er den Artikel liest (Grund- oder Prüfrecht) – nach
    abgelaufener befristeter Prüffreigabe oder nach dem Verschieben in eine fremde Gliederung gar keinen; liest er ihn
    noch, wie bisher. Entscheiden die Materialwarte des Ordners, in dem der Artikel gerade liegt."""
    from datetime import date, timedelta
    with antrag_post() as liste, tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        ext, ext_id = neues_konto(t.app, "extern@example.org", None, mat_pruefer=True, urkundennummer="1012-9999")
        freigeben(t.adm, t.lager, ext_id, "pruefen", bis=(date.today() + timedelta(days=30)).isoformat())
        r = beantragen(ext, t.k1, serial_no="AN-EXT1")
        assert r.status_code == 201, r.get_json()
        aid = r.json["antrag"]["id"]
        # Mit Recht: Bescheid wie bisher.
        liste.clear()
        assert ablehnen(t.w, aid, antwort="Platzhalter Grund 1").status_code == 200
        assert [m[0] for m in liste] == ["extern@example.org"], liste
        aid = beantragen(ext, t.k1, serial_no="AN-EXT2").json["antrag"]["id"]
        sql(t.app, "UPDATE mat_folder_grant SET valid_until = ? WHERE user_id = ?",
            ((date.today() - timedelta(days=1)).isoformat(), ext_id))
        assert ext.get(f"/api/material/artikel/{t.k1}").status_code == 404
        liste.clear()
        with logzeilen(t.app):
            assert ablehnen(t.w, aid, antwort="Platzhalter Grund 2").status_code == 200
        assert liste == [], liste
        # Materialwart beantragt, der Artikel wandert in eine fremde Gliederung: Dort entscheidet deren Materialwart (hier
        # die Material-Verwaltung mit eigener Verwalterfreigabe an B); keine Mail mit deren Namen an den Antragsteller.
        freigeben(t.adm, t.gid_b, t.k["katalog_id"], "verwalten")
        aid = beantragen(t.w, t.s1, serial_no="AN-S1B").json["antrag"]["id"]
        lager_b = zeilen_dict(t.app, "SELECT id FROM mat_folder WHERE name = 'Lager B'")[0]["id"]
        r = t.adm.post("/api/material/artikel/verschieben", headers=H, json={"ids": [t.s1], "folder_id": lager_b})
        assert r.status_code == 200, r.get_json()
        assert t.w.get(f"/api/material/artikel/{t.s1}").status_code == 404
        assert bestaetigen(t.w, aid).status_code == 404                     # liest ihn nicht mehr
        liste.clear()
        assert bestaetigen(t.mv, aid).status_code == 200
        assert liste == [] and item(t.app, t.s1)["serial_no"] == "AN-S1B", liste
        # Zurück im eigenen Bereich: wieder mit Bescheid.
        r = t.adm.post("/api/material/artikel/verschieben", headers=H, json={"ids": [t.s1], "folder_id": t.lager})
        assert r.status_code == 200, r.get_json()
        aid = beantragen(t.mv, t.s1, serial_no="AN-S1C").json["antrag"]["id"]
        liste.clear()
        assert bestaetigen(t.w, aid).status_code == 200
        assert [m[0] for m in liste] == ["katalog@example.org"] and "OG Musterstadt" in liste[0][2], liste
    print("Bescheid nur mit Recht bestanden.")


# --- 3. Die Felder -------------------------------------------------------------------------------------------------------

# Herkunft: test_material_antrag.py::test_nachtragen (E3 vom 24.10.2026).
def test_nachtragen():
    """GEÄNDERT am 24.10.2026 (Entscheidung E3): Ein leeres Herstelldatum trägt nach der ersten Prüfung niemand mehr
    direkt nach – auch bei Metall nicht (PUT 409); per Antrag geht es bei jeder Materialart. Seriennummer bleibt fest,
    auch im selben PUT. Bemerkung ändern Materialwart UND Prüfer direkt (E2), die Führungskraft nicht."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        a = artikel_lesen(t.w, t.k2)
        assert a["stammdaten_fest"] and a["darf_antrag"] and "herstellung_nachtragbar" not in a, a
        for d in ({"serial_no": "AN-200", "manufactured_on": "2023-11"}, {"stand": a["stand"], "manufactured_on": "2023-11"}):
            r = t.w.put(f"/api/material/artikel/{t.k2}", json=d)
            assert r.status_code == 409 and r.json["error"] == FEST, (d, r.get_json())
        assert item(t.app, t.k2)["manufactured_on"] is None
        r = beantragen(t.w, t.k2, manufactured_on="2023-11")
        assert r.status_code == 201, r.get_json()
        assert bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        assert item(t.app, t.k2)["manufactured_on"] == "2023-11"
        for wert in ("2023-10", "2023-11-05", "", None):
            r = t.w.put(f"/api/material/artikel/{t.k2}", json={"manufactured_on": wert})
            assert r.status_code == 409 and r.json["error"] == FEST, (wert, r.get_json())
        # „sonstiges“ und textil: ebenso nur per Antrag.
        r = t.w.put(f"/api/material/artikel/{t.s1}", json={"manufactured_on": "2023-11"})
        assert r.status_code == 409 and r.json["error"] == FEST, r.get_json()
        assert beantragen(t.w, t.s1, manufactured_on="2023-11").status_code == 201
        g2 = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="AN-G2", manufactured_on="2024-02")["id"]
        sql(t.app, "UPDATE mat_item SET manufactured_on = NULL, retire_by = NULL WHERE id = ?", (g2,))
        antrag_pruefen(t.p, g2, gurt=True)
        r = t.w.put(f"/api/material/artikel/{g2}", json={"manufactured_on": "2024-02"})
        assert r.status_code == 409, r.get_json()
        # Bemerkung: Prüfer direkt (E2), Führungskraft nicht.
        assert t.p.put(f"/api/material/artikel/{t.k1}", json={"notes": "x"}).status_code == 200
        assert t.f.put(f"/api/material/artikel/{t.k1}", json={"notes": "y"}).status_code == 403
    print("Nachtragen bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_bearbeiten (Wunsch vom 24.10.2026, E2).
def test_bearbeiten():
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        url = f"/api/material/artikel/{t.k1}"
        for d in ({"serial_no": "AN-X"}, {"manufactured_on": "2024-01"}, {"purchased_on": "2024-06"},
                  {"purchased_on": None}, {"first_use_on": "2024-06"}, {"interval_months": 6},
                  {"product_id": t.ids["gurt"]}):
            r = t.w.put(url, headers=H, json=d)
            assert r.status_code == 409, (d, r.get_json())
        r = t.w.put(f"/api/material/artikel/{t.g1}", headers=H, json={"retire_by": "2030-01-01"})
        assert r.status_code == 409 and r.json["error"] == FEST, r.get_json()
        # Gleiche Werte gehen durch (der Dialog schickt sie mit), die direkten Felder auch.
        a = artikel_lesen(t.w, t.k1)
        r = t.w.put(url, headers=H, json={"stand": a["stand"], "serial_no": "an-100", "manufactured_on": "2024-03",
                                         "purchased_on": "2024-05", "notes": "Platzhalter Bemerkung",
                                         "next_due_on": (_heute() + timedelta(days=30)).isoformat()})
        assert r.status_code == 200 and r.json["artikel"]["notes"] == "Platzhalter Bemerkung", r.get_json()
        assert item(t.app, t.k1)["serial_no"] == "AN-100"
        # Prüfer (E2): Bemerkung, Länge, nächste Prüfung – sonst 403; Führungskraft gar nicht.
        r = t.p.put(url, headers=H, json={"notes": "Platzhalter Prüfer",
                                         "next_due_on": (_heute() + timedelta(days=20)).isoformat()})
        assert r.status_code == 200 and item(t.app, t.k1)["notes"] == "Platzhalter Prüfer", r.get_json()
        j = journal(t.app, t.k1, "geaendert")[-1]
        assert j["user_name"] == "pruefer" and j["nachher"]["notes"] == "Platzhalter Prüfer", j
        for d in ({"purchased_on": "2024-06"}, {"serial_no": "AN-Y"}, {"interval_months": 6}, {"retire_by": "2030-01-01"}):
            r = t.p.put(url, headers=H, json=d)
            assert r.status_code == 403 and NUR_DIREKT in r.json["error"], (d, r.get_json())
        r = t.p.put(f"/api/material/artikel/{t.neu1}", headers=H, json={"serial_no": "AN-NEU-P"})
        assert r.status_code == 403, r.get_json()                       # auch vor der ersten Prüfung nur die drei
        r = t.p.put(f"/api/material/artikel/{t.neu1}", headers=H, json={"notes": "vor der Prüfung"})
        assert r.status_code == 200, r.get_json()
        assert t.f.put(url, headers=H, json={"notes": "x"}).status_code == 403
        # Länge: direkt und weiter über den Prüfpunkt (test_material_laenge).
        seile = kategorie_neu(t.mv, "Seile", t.ids["gurte"], default_material_kind="textil",
                              default_interval_months=12, items_have_length=True)
        seil = t.mv.post("/api/material/produkte", json={"category_id": seile, "manufacturer": "Testwerk", "model": "Seil",
                                                         "article_no": "S-1", "material_kind": "textil",
                                                         "lifetime_years": 10}).json["produkt"]["id"]
        s1 = neuer_artikel(t.w, seil, t.lager, serial_no="AN-SEIL", manufactured_on="2024-01", length_m="50")["id"]
        antrag_pruefen(t.p, s1)
        r = t.p.put(f"/api/material/artikel/{s1}", headers=H, json={"length_m": "48,5"})
        assert r.status_code == 200 and item(t.app, s1)["length_m"] == 48.5, r.get_json()
        # Vor der ersten Prüfung bleibt alles direkt für den Materialwart.
        r = t.w.put(f"/api/material/artikel/{t.neu1}", headers=H, json={"purchased_on": "2024-02", "interval_months": 6})
        assert r.status_code == 200 and item(t.app, t.neu1)["interval_months"] == 6, r.get_json()
        # Antrag am ungeprüften Artikel: 409.
        r = beantragen(t.w, t.neu1, purchased_on="2024-03")
        assert r.status_code == 409 and "noch nicht geprüft" in r.json["error"], r.get_json()
    print("Bearbeiten bestanden.")


# Herkunft: test_material_antrag.py::test_herstellung_nicht_entfernen (Entscheidungen vom 21.10.2026 zur Prüfung).
def test_herstellung_nicht_entfernen():
    """GEÄNDERT am 21.10.2026: Das Herstelldatum lässt sich nach der ersten Prüfung nicht entfernen, auch nicht per Antrag
    – bei jeder Materialart; ändern per Antrag geht weiter. Der Dienst weist herstellung_entfernen und ein leeres Datum
    ab (beim Bearbeiten und im Antrag), die Datenbank einen Antrag mit leerem neuem Herstelldatum und das Leeren des
    Feldes. Vor der ersten Prüfung bleibt das Feld frei (entfernen geht); danach nachtragen nur per Antrag (E3)."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        for iid in (t.k1, t.g1):
            r = beantragen(t.w, iid, herstellung_entfernen=True)
            assert r.status_code == 400 and r.json["error"].startswith("Das Herstelldatum lässt sich nicht entfernen"), (
                r.get_json())
            r = t.w.put(f"/api/material/artikel/{iid}", headers=H, json={"manufactured_on": None})
            assert r.status_code in (400, 409), r.get_json()
            assert item(t.app, iid)["manufactured_on"] is not None
        assert antraege(t.app, t.k1) == [] and antraege(t.app, t.g1) == []
        r = beantragen(t.w, t.k1, manufactured_on="")
        assert r.status_code == 400 and HERST_BLEIBT in r.json["error"], r.get_json()
        # Ändern geht.
        r = beantragen(t.p, t.k1, manufactured_on="2024-01")
        assert r.status_code == 201 and bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        assert item(t.app, t.k1)["manufactured_on"] == "2024-01"
        # Vor der ersten Prüfung frei: entfernen; danach nachtragen nur per Antrag.
        r = t.w.put(f"/api/material/artikel/{t.neu1}", headers=H, json={"manufactured_on": "2024-04"})
        assert r.status_code == 200, r.get_json()
        r = t.w.put(f"/api/material/artikel/{t.neu1}", headers=H, json={"manufactured_on": None})
        assert r.status_code == 200 and item(t.app, t.neu1)["manufactured_on"] is None, r.get_json()
        antrag_pruefen(t.p, t.neu1)
        r = t.w.put(f"/api/material/artikel/{t.neu1}", headers=H, json={"manufactured_on": "2024-04"})
        assert r.status_code == 409 and item(t.app, t.neu1)["manufactured_on"] is None, r.get_json()
        r = beantragen(t.w, t.neu1, manufactured_on="2024-04")
        assert r.status_code == 201 and bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        assert item(t.app, t.neu1)["manufactured_on"] == "2024-04"
    print("Herstelldatum nicht entfernen bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_felder (Wunsch vom 24.10.2026, E3).
def test_felder():
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        # Lebensende: nur textil, höchstens bis zur Rechnung (Wunsch vom 25.10.2026), nicht entfernen.
        g = item(t.app, t.g1)
        assert g["retire_by"] == "2034-01-01"
        for d, text in (({"retire_by": "2034-06-01"}, "höchstens bis zur Rechnung"), ({"retire_by": "2034-01-01"}, "mindestens ein Feld"),
                        ({"retire_by": ""}, "nicht entfernen")):
            r = beantragen(t.w, t.g1, **d)
            assert r.status_code == 400 and text in r.json["error"], (d, r.get_json())
        r = beantragen(t.w, t.k1, retire_by="2030-01-01")
        assert r.status_code == 400 and "nur bei Produkten mit Lebensdauer" in r.json["error"], r.get_json()
        kid = beantragen(t.w, t.g1, retire_by="2031-05-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        g = item(t.app, t.g1)
        assert (g["retire_by"], g["retire_by_manual"]) == ("2031-05-01", "2031-05-01"), g
        a = artikel_lesen(t.w, t.g1)
        assert a["lebensdauer"]["vorgezogen"] is True
        # Herstellung bei textil ändern: Lebensende bleibt das vorgezogene, solange es früher liegt.
        kid = beantragen(t.p, t.g1, manufactured_on="2023-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        assert item(t.app, t.g1)["retire_by"] == "2031-05-01"
        # E3: Herstellung bei Metall nachtragen – nur per Antrag.
        assert item(t.app, t.k2)["manufactured_on"] is None
        r = t.w.put(f"/api/material/artikel/{t.k2}", headers=H, json={"manufactured_on": "2023-11"})
        assert r.status_code == 409 and r.json["error"] == FEST, r.get_json()
        kid = beantragen(t.w, t.k2, manufactured_on="2023-11").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200 and item(t.app, t.k2)["manufactured_on"] == "2023-11"
        # Kauf und Intervall leeren per Antrag; Intervall über der Herstellervorgabe 400.
        r = beantragen(t.w, t.k1, interval_months=24)
        assert r.status_code == 400 and "Herstellervorgabe" in r.json["error"], r.get_json()
        kid = beantragen(t.w, t.k1, purchased_on="").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200 and item(t.app, t.k1)["purchased_on"] is None
        # Produkt: textil → textil mit anderer Lebensdauer rechnet das Lebensende neu.
        gurt2 = t.mv.post("/api/material/produkte", json={"category_id": t.ids["gurte"], "manufacturer": "Testwerk",
                                                          "model": "Gurt Beta", "article_no": "GB-1", "material_kind": "textil",
                                                          "lifetime_years": 6}).json["produkt"]["id"]
        g2 = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="AN-G2", manufactured_on="2024-01")["id"]
        antrag_pruefen(t.p, g2, gurt=True)
        kid = beantragen(t.w, g2, product_id=gurt2).json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        assert (item(t.app, g2)["product_id"], item(t.app, g2)["retire_by"]) == (gurt2, "2030-01-01")
        # textil → Metall: Lebensende fällt weg.
        kid = beantragen(t.w, g2, product_id=t.ids["hms"]).json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        assert (item(t.app, g2)["retire_by"], item(t.app, g2)["retire_by_manual"]) == (None, None)
        # Länge fällt weg, wenn die Kategorie des neuen Produkts keine vorsieht.
        seile = kategorie_neu(t.mv, "Seile", t.ids["gurte"], default_material_kind="textil",
                              default_interval_months=12, items_have_length=True)
        seil = t.mv.post("/api/material/produkte", json={"category_id": seile, "manufacturer": "Testwerk", "model": "Seil",
                                                         "article_no": "S-1", "material_kind": "textil",
                                                         "lifetime_years": 10}).json["produkt"]["id"]
        s1 = neuer_artikel(t.w, seil, t.lager, serial_no="AN-SEIL", manufactured_on="2024-01", length_m="50")["id"]
        antrag_pruefen(t.p, s1)
        kid = beantragen(t.w, s1, product_id=gurt2).json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        assert item(t.app, s1)["length_m"] is None
        assert journal(t.app, s1, "antrag_bestaetigt")[-1]["vorher"]["length_m"] == 50.0
        # Rückruf nach dem neuen Produkt: im Antrag angekündigt, im Journal vermerkt.
        rr = t.mv.post(f"/api/material/produkte/{gurt2}/rueckrufe", headers=H,
                       json={"title": "Platzhalter-Rückruf Gurt Beta", "serials": "", "mail": False}).json["rueckruf"]["id"]
        g3 = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="AN-G3", manufactured_on="2024-01")["id"]
        antrag_pruefen(t.p, g3, gurt=True)
        r = beantragen(t.w, g3, product_id=gurt2)
        assert r.json["antrag"]["rueckruf"]["neu"] == [{"id": rr, "title": "Platzhalter-Rückruf Gurt Beta"}], r.get_json()
        assert bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        assert journal(t.app, g3, "antrag_bestaetigt")[-1]["nachher"]["rueckruf_neu"] == [
            f"Platzhalter-Rückruf Gurt Beta (Nr. {rr})"]
        # Serie beim neuen Produkt muss frei sein.
        k4 = neuer_artikel(t.w, gurt2, t.lager, serial_no="AN-100", manufactured_on="2024-01")["id"]
        assert k4
        r = beantragen(t.w, t.k1, product_id=gurt2, manufactured_on="2024-02")
        assert r.status_code == 409 and "gibt es bei diesem Produkt schon" in r.json["error"], r.get_json()
        # DEMO-Grenze: ein echter Artikel wird kein DEMO-Artikel.
        sql(t.app, "UPDATE mat_product SET demo = 1 WHERE id = ?", (gurt2,))
        r = beantragen(t.w, t.g1, product_id=gurt2)
        assert r.status_code == 409 and "DEMO" in r.json["error"], r.get_json()
    print("Felder bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_lebensende_nach_hinten (Wunsch vom 25.10.2026, Schritt 24).
def test_lebensende_nach_hinten():
    """Ein vorgezogenes Lebensende lässt sich per Antrag wieder nach hinten setzen – höchstens bis zur Rechnung aus
    Herstellung und Lebensdauer. Genau die Rechnung: retire_by_manual wird leer, das Lebensende folgt danach wieder
    Herstellung und Katalog. Über die Rechnung hinaus 400 (auch beim Bestätigen, wenn der Katalog die Lebensdauer
    inzwischen verkürzt hat)."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        # g1: textil, Herstellung 01/2024, Lebensdauer 10 Jahre → Rechnung 01.01.2034.
        assert artikel_lesen(t.w, t.g1)["lebensdauer"]["berechnet"] == "2034-01-01"
        kid = beantragen(t.w, t.g1, retire_by="2030-05-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        # Nach hinten, aber vor die Rechnung: bleibt von Hand gesetzt.
        r = beantragen(t.p, t.g1, retire_by="2032-02-01")
        assert r.status_code == 201, r.get_json()
        a = r.json["antrag"]["aenderungen"][0]
        assert (a["feld"], a["alt"], a["neu"]) == ("retire_by", "2030-05-01", "2032-02-01"), a
        assert bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        g = item(t.app, t.g1)
        assert (g["retire_by"], g["retire_by_manual"]) == ("2032-02-01", "2032-02-01"), g
        j = journal(t.app, t.g1, "antrag_bestaetigt")[-1]
        assert j["vorher"]["retire_by"] == "2030-05-01" and j["nachher"]["retire_by"] == "2032-02-01", j
        # Über die Rechnung hinaus nicht – der Satz nennt sie.
        r = beantragen(t.w, t.g1, retire_by="2034-01-02")
        assert r.status_code == 400 and "höchstens bis zur Rechnung" in r.json["error"] and "01.01.2034" in r.json["error"]
        # Genau auf die Rechnung: nicht mehr von Hand gesetzt.
        kid = beantragen(t.w, t.g1, retire_by="2034-01-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        g = item(t.app, t.g1)
        assert (g["retire_by"], g["retire_by_manual"]) == ("2034-01-01", None), g
        x = artikel_lesen(t.w, t.g1)["lebensdauer"]
        assert x["vorgezogen"] is False and x["ende"] == "2034-01-01", x
        assert zeilen_dict(t.app, "SELECT applied_at FROM mat_item_change WHERE id = ?", (kid,))[0]["applied_at"]
        j = journal(t.app, t.g1, "antrag_bestaetigt")[-1]
        assert j["vorher"] == {"retire_by": "2032-02-01", "retire_by_manual": "2032-02-01"} and \
            j["nachher"]["retire_by_manual"] is None, j
        # Danach folgt es wieder der Herstellung (per Antrag).
        kid = beantragen(t.w, t.g1, manufactured_on="2024-06").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        assert (item(t.app, t.g1)["retire_by"], item(t.app, t.g1)["retire_by_manual"]) == ("2034-06-01", None)
        # Herstellung und Lebensende in einem Antrag: die Grenze ist die neue Rechnung.
        kid = beantragen(t.w, t.g1, retire_by="2031-01-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        r = beantragen(t.w, t.g1, manufactured_on="2024-03", retire_by="2034-06-01")
        assert r.status_code == 400 and "01.03.2034" in r.json["error"], r.get_json()
        # Dasselbe Datum, das die neue Herstellung ohnehin ergäbe, ohne von Hand gesetztes: kein Lebensende-Antrag.
        kid = beantragen(t.w, t.g1, retire_by="2034-06-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200 and item(t.app, t.g1)["retire_by_manual"] is None
        r = beantragen(t.w, t.g1, manufactured_on="2024-03", retire_by="2034-03-01")
        assert r.status_code == 400 and "ergibt sich schon" in r.json["error"], r.get_json()
        kid = beantragen(t.w, t.g1, manufactured_on="2024-03", retire_by="2033-03-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        assert (item(t.app, t.g1)["retire_by"], item(t.app, t.g1)["retire_by_manual"]) == ("2033-03-01", "2033-03-01")
        # Beim Bestätigen gilt die Rechnung von dann: Der Katalog verkürzt die Lebensdauer, der Antrag geht nicht mehr.
        r = beantragen(t.w, t.g1, retire_by="2034-01-01")
        assert r.status_code == 201, r.get_json()
        kid = r.json["antrag"]["id"]
        sql(t.app, "UPDATE mat_product SET lifetime_years = 9 WHERE id = ?", (t.ids["gurt"],))
        r = bestaetigen(t.w, kid)
        assert r.status_code == 400 and "01.03.2033" in r.json["error"], r.get_json()
        assert ablehnen(t.w, kid, antwort="Platzhalter").status_code == 200
    print("Lebensende nach hinten bestanden.")


# Herkunft: test_material_antrag_nachbesserung.py::test_intervall_obergrenze_nur_bei_aenderung (Prüfung Ablauf 2 = Sicherheit 1, 25.10.2026).
def test_intervall_obergrenze_nur_bei_aenderung():
    """Ablauf 2 = Sicherheit 1 (Proben intervall_katalog_gesenkt, probe9): Intervall 12 am Artikel, offener Antrag auf
    die Seriennummer, dann senkt der Katalog die Vorgabe auf 6. Bemerkung (Materialwart und Prüfer) 200, neuer Antrag
    ohne Intervall 201, der offene lässt sich bestätigen; ein Intervall über 6 beantragen bleibt 400, 6 geht."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        kid = beantragen(t.w, t.k1, interval_months=12).json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        offen = beantragen(t.p, t.k1, serial_no="AN-701").json["antrag"]["id"]
        _produkt_aendern(t.mv, t.ids["hms"], interval_months=6)
        assert item(t.app, t.k1)["interval_months"] == 12
        for c, text in ((t.w, "Platzhalter Bemerkung"), (t.p, "Platzhalter Bemerkung P")):
            a = artikel_lesen(c, t.k1)
            r = c.put(f"/api/material/artikel/{t.k1}", json={"stand": a["stand"], "notes": text})
            assert r.status_code == 200, r.get_json()
        assert bestaetigen(t.w, offen).status_code == 200 and item(t.app, t.k1)["serial_no"] == "AN-701"
        r = beantragen(t.w, t.k1, purchased_on="2024-06")
        assert r.status_code == 201, r.get_json()
        assert bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        r = beantragen(t.w, t.k1, interval_months=10)
        assert r.status_code == 400 and "Herstellervorgabe (6 Monate)" in r.json["error"], r.get_json()
        r = beantragen(t.w, t.k1, interval_months=6)
        assert r.status_code == 201 and bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        # Vor der ersten Prüfung direkt: ein höheres Intervall weiter 400, dasselbe gespeicherte bleibt.
        neu = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="AN-702", interval_months=6)["id"]
        r = t.w.put(f"/api/material/artikel/{neu}", json={"interval_months": 9})
        assert r.status_code == 400 and "Herstellervorgabe" in r.json["error"], r.get_json()
    print("Intervall-Obergrenze nur bei Änderung bestanden.")


# Herkunft: test_material_antrag_nachbesserung.py::test_produkt_und_lebensende_klartext (Prüfung Sicherheit 3, 25.10.2026).
def test_produkt_und_lebensende_klartext():
    """Sicherheit 3 (probe10): Lebensende von Hand 01.06.2032, Herstellung früher (Rechnung 01.01.2031 davor); Antrag
    „anderes textiles Produkt + Lebensende 01.06.2032“ → 400 mit Satz statt 201 und 500 beim Bestätigen. Ein Antrag, der
    beim Bestätigen nicht ganz anwendbar ist, endet mit 409 (nachgestellt mit einer falschen Antragszeile)."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        kid = beantragen(t.w, t.g1, retire_by="2032-06-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        kid = beantragen(t.w, t.g1, manufactured_on="2021-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        g = item(t.app, t.g1)
        assert (g["retire_by"], g["retire_by_manual"]) == ("2031-01-01", "2032-06-01"), g
        lang = t.mv.post("/api/material/produkte", json={"category_id": t.ids["gurte"], "manufacturer": "Testwerk",
                                                          "model": "Gurt Lang", "article_no": "GL-1",
                                                          "material_kind": "textil", "lifetime_years": 15}).json["produkt"]["id"]
        r = beantragen(t.w, t.g1, product_id=lang, retire_by="2032-06-01")
        assert r.status_code == 400 and "schon von Hand gesetzt" in r.json["error"], r.get_json()
        # 409 statt 500: ein Antrag, dessen Zeile nach dem Schreiben nicht angewendet ist (nachgestellt: _plan liefert
        # statt des Kaufs nur eine Bemerkung – der Trigger lässt das zu, die Zeile bleibt offen).
        from app.material.services import antrag
        kid = beantragen(t.w, t.k1, purchased_on="2024-07").json["antrag"]["id"]
        echt = antrag._plan

        def falsch(item_, wuensche):
            echt(item_, wuensche)
            return {"notes": "Platzhalter nicht angewendet"}
        antrag._plan = falsch
        try:
            t.app.testing = False
            r = bestaetigen(t.w, kid)
        finally:
            antrag._plan = echt
            t.app.testing = True
        assert r.status_code == 409 and "nicht vollständig anwenden" in r.json["error"], (r.status_code, r.get_json())
        assert item(t.app, t.k1)["purchased_on"] == "2024-05"
        assert zeilen_dict(t.app, "SELECT status FROM mat_item_change WHERE id = ?", (kid,))[0]["status"] == "offen"
    print("Produkt + Lebensende mit Klartext, 409 statt 500 bestanden.")


# Herkunft: test_material_systemnummer.py::test_antrag (Wunsch vom 08.11.2026).
def test_systemnummer():
    """Prüfer beantragt „systemnummer“ an k1 (AN-100): die Zeile nennt alt AN-100 und neu STR-<Inventarnummer> (Text
    „… (vom System)“), der Artikel bleibt bis zur Bestätigung, wie er ist; Journal „antrag_gestellt“ mit beiden
    Nummern. Bestätigt: Nummer und serial_generated 1, applied_at, Journal „antrag_bestaetigt“. Danach (und an k2 mit
    STR-Nummer) 409. Abgelehnt: nichts ändert sich. Zugleich eine andere Nummer 400, eine getippte STR-Nummer 400,
    Führungskraft 403."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        sn = systemnummer(t.app, t.k1)
        assert artikel_lesen(t.w, t.k1)["systemnummer"] == sn
        for d, code, text in (({"systemnummer": True, "serial_no": "AN-ANDERS"}, 400, ODER),
                              ({"serial_no": sn}, 400, "STR-"),
                              ({"systemnummer": "vielleicht"}, 400, "ja oder nein")):
            r = beantragen(t.p, t.k1, **d)
            assert r.status_code == code and text in r.json["error"], (d, r.get_json())
        assert beantragen(t.f, t.k1, systemnummer=True).status_code == 403
        r = beantragen(t.p, t.k2, systemnummer=True)
        assert r.status_code == 409 and SCHON in r.json["error"], r.get_json()
        r = beantragen(t.p, t.k1, systemnummer=True, serial_no="AN-100", begruendung="Platzhalter: Etikett unleserlich")
        assert r.status_code == 201, r.get_json()
        x = r.json["antrag"]
        aid = x["id"]
        assert [(y["feld"], y["alt"], y["neu"], y["neu_text"]) for y in x["aenderungen"]] == [
            ("serial_no", "AN-100", sn, f"{sn} (vom System)")], x
        assert (item(t.app, t.k1)["serial_no"], item(t.app, t.k1)["serial_generated"]) == ("AN-100", 0)
        j = journal(t.app, t.k1, "antrag_gestellt")[-1]
        assert j["vorher"] == {"serial_no": "AN-100", "serial_generated": False}, j
        assert {k: j["nachher"][k] for k in ("serial_no", "serial_generated", "antrag")} == {
            "serial_no": sn, "serial_generated": True, "antrag": aid}, j
        r = bestaetigen(t.w, aid)
        assert r.status_code == 200, r.get_json()
        z = item(t.app, t.k1)
        assert (z["serial_no"], z["serial_generated"]) == (sn, 1), z
        assert all(a["applied_at"] and a["status"] == "bestaetigt" for a in antraege(t.app, t.k1))
        j = journal(t.app, t.k1, "antrag_bestaetigt")[-1]
        assert j["vorher"] == {"serial_no": "AN-100", "serial_generated": False}, j
        assert j["nachher"] == {"serial_no": sn, "serial_generated": True, "antrag": aid, "beantragt_von": "pruefer",
                                "begruendung": "Platzhalter: Etikett unleserlich"}, j
        assert artikel_lesen(t.w, t.k1)["systemnummer"] is None
        r = beantragen(t.p, t.k1, systemnummer=True)
        assert r.status_code == 409 and SCHON in r.json["error"], r.get_json()
        # Wieder eine Herstellernummer per Antrag: serial_generated 0 (wie bisher).
        aid2 = beantragen(t.p, t.k1, serial_no="AN-100-B").json["antrag"]["id"]
        assert bestaetigen(t.w, aid2).status_code == 200
        assert (item(t.app, t.k1)["serial_no"], item(t.app, t.k1)["serial_generated"]) == ("AN-100-B", 0)
        # Abgelehnt: nichts ändert sich.
        aid3 = beantragen(t.w, t.s1, systemnummer=True).json["antrag"]["id"]
        assert ablehnen(t.w, aid3, antwort="Platzhalter: Nummer ist lesbar").status_code == 200
        assert (item(t.app, t.s1)["serial_no"], item(t.app, t.s1)["serial_generated"]) == ("AN-S1", 0)
        assert artikel_lesen(t.w, t.s1)["systemnummer"] == systemnummer(t.app, t.s1)
    print("Antrag bestanden.")


# Herkunft: test_material_systemnummer.py::test_bestaetigen_eindeutig (Wunsch vom 08.11.2026).
def test_systemnummer_eindeutig():
    """Liegt die Nummer beim Bestätigen (an der Schnittstelle vorbei) schon bei einem anderen Artikel desselben
    Produkts, 409 – der Antrag bleibt offen und lässt sich ablehnen; der Artikel bleibt, wie er ist."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        sn = systemnummer(t.app, t.k1)
        aid = beantragen(t.w, t.k1, systemnummer=True).json["antrag"]["id"]
        sql(t.app, "UPDATE mat_item SET serial_no = ? WHERE id = ?", (sn, t.neu1))       # ungeprüft, kein Trigger
        r = bestaetigen(t.w, aid)
        assert r.status_code == 409 and "gibt es bei diesem Produkt schon" in r.json["error"], r.get_json()
        assert item(t.app, t.k1)["serial_no"] == "AN-100" and antraege(t.app, t.k1)[0]["status"] == "offen"
        assert ablehnen(t.w, aid, antwort="Platzhalter").status_code == 200
    print("Bestätigen eindeutig bestanden.")


# --- 4. Mails und Ordner ohne Materialwart (N5) --------------------------------------------------------------------------

# Herkunft: test_material_antrag.py::test_mails (Entscheidungen vom 21.10.2026; Zuständige seit dem 24.10.2026).
def test_mails():
    """Neuer Antrag: an die zuständigen Materialwarte (nicht an den Antragsteller), mit Inventarnummer, alt → neu,
    Begründung, Link auf die Liste im Bestand; ohne jedes zuständige Konto an die Material-Verwaltung, ohne sie an die
    Plattform-Verwaltung. Entscheidung: an den Antragsteller (bestätigt mit Anmerkung, abgelehnt mit Begründung), nicht
    bei eigener Entscheidung. Umgebungssperre, ohne Mailserver, DEMO: nichts verschickt, je Mail ein Logeintrag, mail
    false."""
    with antrag_post() as liste, tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        r = beantragen(t.p, t.s1, serial_no="HN-1", manufactured_on="2023-01", begruendung="Platzhalter Mailtext")
        assert r.status_code == 201 and r.json["mail"] is True, r.get_json()
        assert [m[0] for m in liste] == ["wart@example.org"], liste
        an, betreff, text = liste[0]
        inv = item(t.app, t.s1)["inventory_no"]
        assert betreff == f"strömis.de – Änderungsantrag: {inv} (Seriennummer, Herstellung)", betreff
        for teil in (f"{inv} – Testwerk Sonderteil Gamma", "Gliederung:    OG Musterstadt", "Seriennummer:  AN-S1 → HN-1",
                     "Herstellung:   (leer) → 01/2023", "Platzhalter Mailtext", "pruefer beantragt",
                     "https://strömis.de/materialablage/bestand/antraege", "weil du den Ordner „OG Musterstadt / Lager“ verwaltest"):
            assert teil in text, (teil, text)
        kid = r.json["antrag"]["id"]
        liste.clear()
        assert bestaetigen(t.w, kid, antwort="Platzhalter Anmerkung").status_code == 200
        assert [m[0] for m in liste] == ["pruefer@example.org"], liste
        assert "Änderungsantrag bestätigt" in liste[0][1] and "Platzhalter Anmerkung" in liste[0][2]
        assert "Seriennummer:  AN-S1 → HN-1" in liste[0][2] and "Protokolle nennen weiter den alten Wert" in liste[0][2]
        kid2 = beantragen(t.p, t.s1, first_use_on="2024-01").json["antrag"]["id"]
        liste.clear()
        assert ablehnen(t.w, kid2, antwort="Platzhalter Ablehnung").status_code == 200
        assert [m[0] for m in liste] == ["pruefer@example.org"], liste
        assert "Änderungsantrag abgelehnt" in liste[0][1] and "Platzhalter Ablehnung" in liste[0][2]
        assert f"https://strömis.de/materialablage/artikel/{t.s1}" in liste[0][2]
        # Der Materialwart beantragt selbst: keine Mail an sich (er ist der einzige zuständige) und entscheidet selbst.
        liste.clear()
        r = beantragen(t.w, t.k1, serial_no="AN-111")
        assert r.json["mail"] is False and liste == [], (r.get_json(), liste)
        assert bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200 and liste == []
        # Die Material-Verwaltung beantragt: Mail an den Materialwart, Bescheid an sie.
        r = beantragen(t.mv, t.k1, serial_no="AN-112")
        assert [m[0] for m in liste] == ["wart@example.org"], liste
        liste.clear()
        assert bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        assert [m[0] for m in liste] == ["katalog@example.org"] and "Änderungsantrag bestätigt" in liste[0][1], liste
        # Ohne zuständiges Konto (die Verwalterfreigabe ist weg): an die Material-Verwaltung, ohne sie an die
        # Plattform-Verwaltung.
        sql(t.app, "UPDATE mat_folder_grant SET permission = 'lesen' WHERE user_id = ? AND permission = 'verwalten'",
            (t.k["wart_id"],))
        liste.clear()
        r = beantragen(t.p, t.s1, purchased_on="2024-02")
        assert [m[0] for m in liste] == ["katalog@example.org"] and "Freigabe „verwalten“ gibst" in liste[0][2], liste
        assert zurueckziehen(t.p, r.json["antrag"]["id"]).status_code == 200
        sql(t.app, "UPDATE users SET recht_material = 1 WHERE id = ?", (t.k["katalog_id"],))
        liste.clear()
        r = beantragen(t.p, t.s1, purchased_on="2024-02")
        assert [m[0] for m in liste] == ["admin@example.org"], liste
        assert zurueckziehen(t.p, r.json["antrag"]["id"]).status_code == 200
        sql(t.app, "UPDATE users SET recht_material = 3 WHERE id = ?", (t.k["katalog_id"],))
        sql(t.app, "UPDATE mat_folder_grant SET permission = 'verwalten' WHERE user_id = ? AND permission = 'lesen'",
            (t.k["wart_id"],))
        # Still: Umgebungssperre und ohne Mailserver.
        from app.material.services import mailprotokoll
        for umg, grund in (({"MATERIAL_ERINNERUNGEN_SPERRE": "1"}, "Umgebungssperre"),
                           ({"STROEMIS_NAME": "stroemis-dev"}, "Umgebungssperre"), ({}, "kein Mailserver")):
            liste.clear()
            alt = mailprotokoll.MAILSERVER
            if not umg:
                mailprotokoll.MAILSERVER = lambda: False
            try:
                with umwelt(**umg), logzeilen(t.app) as log:
                    r = beantragen(t.p, t.g1, manufactured_on="2023-06", begruendung="Platzhalter still")
                    assert r.status_code == 201 and r.json["mail"] is False, r.get_json()
                    assert ablehnen(t.w, r.json["antrag"]["id"], antwort="Platzhalter still zurück").status_code == 200
            finally:
                mailprotokoll.MAILSERVER = alt
            assert liste == [], liste
            still = [z for z in log if f"Mail nicht verschickt ({grund})" in z]
            assert len(still) == 2 and "wart@example.org" in still[0] and "Platzhalter still" in still[0], log
            assert "pruefer@example.org" in still[1] and "Platzhalter still zurück" in still[1], log
        # DEMO-Artikel: nur ins Log, mit [DEMO].
        g2, _ = gliederung(t.adm, "DEMO-OG Platzhalter", standard=False)
        sql(t.app, "UPDATE mat_folder SET demo = 1 WHERE id = ?", (g2,))
        d1 = neuer_artikel(t.adm, t.ids["hms"], g2, serial_no="DEMO-A1", manufactured_on="2024-01")["id"]
        sql(t.app, "INSERT INTO mat_inspection (item_id, kind, inspector_name, inspected_on, result, created_at, "
                   "updated_at, completed_at) VALUES (?, 'eingang', 'DEMO-Prüfer', '2026-10-01', 'einsatzbereit', "
                   "'2026-10-01T08:00:00+00:00', '2026-10-01T08:00:00+00:00', '2026-10-01T08:00:00+00:00')", (d1,))
        liste.clear()
        with logzeilen(t.app) as log:
            r = beantragen(t.adm, d1, serial_no="DEMO-A2")
            assert r.status_code == 201 and r.json["mail"] is False, r.get_json()
        assert liste == [] and any("DEMO-Artikel" in z and "[DEMO]" in z for z in log), log
    print("Mails bestanden.")


# Herkunft: test_material_a4_n5.py::test_n5_ausloeser_und_einmaligkeit (Wunsch N5 vom 25.10.2026).
def test_n5_ausloeser_und_einmaligkeit():
    from app.material.services import antrag, erinnerung
    post = []
    alt = mails_abfangen(antrag, lambda an, betreff, text: post.append((an, betreff, text)) or True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            t = n5_aufbau(tmp)
            mv_mail = "katalog@example.org"
            fach = t.w.post(f"{API}/ordner", json={"name": "Fach Platzhalter", "kind": "standort", "parent_id": t.ga})
            fach = fach.json["ordner"]["id"]
            a1 = neuer_artikel(t.w, t.ids["hms"], fach, serial_no="N5-1")["id"]
            a2 = neuer_artikel(t.w, t.ids["hms"], fach, serial_no="N5-2")["id"]
            _geprueft(t, a1)
            _geprueft(t, a2)
            # Ein zweiter Materialwart nur am Fach – er ist der letzte, wenn die Gliederung keinen mehr hat.
            fw, fw_id = neues_konto(t.app, "fachwart@example.org")
            freigeben(t.adm, fach, fw_id, "verwalten")
            _antrag(t, a1)
            _antrag(t, a2)
            post.clear()
            # Entziehen: die Gliederungsfreigabe des Materialwarts – das Fach hat noch einen, keine Mail.
            r = t.adm.delete(f"{API}/freigaben/{_grant(t, t.ga, t.k['wart_id'])}", headers=H)
            assert r.status_code == 200 and r.json["mail"] is False and post == [], (r.get_json(), post)
            # Die letzte (am Fach): Mail an die Material-Verwaltung – einmal, mit Ordner und Zahl, ohne Inhalte.
            r = t.adm.delete(f"{API}/freigaben/{_grant(t, fach, fw_id)}", headers=H)
            assert r.status_code == 200 and r.json["mail"] is True, r.get_json()
            assert [x[0] for x in post] == [mv_mail], post
            betreff, text = post[0][1], post[0][2]
            assert "ohne Materialwart" in betreff and "OG Nordstadt / Fach Platzhalter" in text
            assert "2 offene Änderungsanträge" in text and "NEU-" not in text and "Geheimgrund" not in text
            assert "pruefer" not in text and "fachwart" not in text
            # Einmaligkeit: ein weiterer Vorgang meldet nichts neu.
            post.clear()
            r = t.adm.delete(f"{API}/freigaben/{_grant(t, t.ga, t.k['fuehrung_id'], 'lesen')}", headers=H)
            assert r.json["mail"] is False and post == []
            # Wieder ein Verwalter, dann deaktiviert: erneut eine Mail.
            freigeben(t.adm, fach, fw_id, "verwalten")
            r = t.adm.post(f"{API}/ordner/{fach}/freigaben", json={"user_id": fw_id, "grundrecht": "verwalten"})
            assert r.status_code == 201 and r.json["mail"] is False, r.get_json()   # meldet nichts, räumt die Zeile ab
            assert not zeilen_dict(t.app, "SELECT 1 FROM mat_antrag_ohne_verwalter")
            r = t.adm.put(f"/api/admin/users/{fw_id}", json={"active": False})
            assert r.status_code == 200 and r.json["mail"] is True and len(post) == 1, (r.get_json(), post)
            # Wieder aktiv, dann gelöscht: erneut.
            post.clear()
            r = t.adm.put(f"/api/admin/users/{fw_id}", json={"active": True})
            assert r.json["mail"] is False
            assert not zeilen_dict(t.app, "SELECT 1 FROM mat_antrag_ohne_verwalter")
            r = t.adm.delete(f"/api/admin/users/{fw_id}", headers=H)
            assert r.status_code == 200 and r.json["mail"] is True and len(post) == 1, (r.get_json(), post)
            # Ablauf einer befristeten Freigabe: über den Tageslauf.
            post.clear()
            neu, neu_id = neues_konto(t.app, "fachwart2@example.org")
            gestern = (_heute() - timedelta(days=1)).isoformat()
            r = t.adm.post(f"{API}/ordner/{fach}/freigaben", json={"user_id": neu_id, "grundrecht": "verwalten",
                                                                   "grund_bis": (_heute() + timedelta(days=5)).isoformat()})
            assert r.status_code == 201 and r.json["mail"] is False, r.get_json()
            sql = sqlite3.connect(t.app.config["DB_PATH"])
            with sql:
                sql.execute("UPDATE mat_folder_grant SET valid_until = ? WHERE user_id = ?", (gestern, neu_id))
            sql.close()
            with t.app.app_context():
                out = erinnerung.tageslauf(ausloeser="Test")
            assert out["pflege"]["ohne_verwalter"] is True and len(post) == 1, (out, post)
            with t.app.app_context():
                assert antrag.ohne_verwalter_melden() is False                 # zweiter Lauf: nichts
            assert len(post) == 1
            # Kein Versand ohne offenen Antrag: in Gliederung B ohne Antrag die einzige Verwalterfreigabe entziehen.
            post.clear()
            r = t.adm.delete(f"{API}/freigaben/{_grant(t, t.gb, t.wart_b_id)}", headers=H)
            assert r.json["mail"] is False and post == []
    finally:
        mails_zurueck(alt)
    print("N5 bestanden.")


# Herkunft: test_material_a4_n5.py::test_n5_wettlauf (Sicherheitsprüfung vom 26.10.2026, Befund 1).
def test_n5_wettlauf():
    """Sicherheitsprüfung vom 26.10.2026, Befund 1 (wie p30 Teil 3): Vorgang A entzieht eine von zwei
    Verwalterfreigaben und rechnet langsam; währenddessen entzieht B die letzte. A darf mit seinem Stand B's Vermerk
    nicht löschen – sonst meldete der nächste Lauf denselben Wegfall ein zweites Mal. Erwartet: genau eine Mail, der
    Vermerk bleibt, ein weiterer Lauf (wie der Tageslauf) meldet nichts."""
    import threading
    import time
    from app.material.services import antrag
    post = []
    alt = mails_abfangen(antrag, lambda an, betreff, text: post.append(an) or True)
    echt = antrag.zustaendige_ordner
    try:
        with tempfile.TemporaryDirectory() as tmp:
            t = n5_aufbau(tmp)
            fach = t.w.post(f"{API}/ordner", json={"name": "Fach Wettlauf", "kind": "standort", "parent_id": t.ga})
            fach = fach.json["ordner"]["id"]
            a1 = neuer_artikel(t.w, t.ids["hms"], fach, serial_no="WL-1")["id"]
            _geprueft(t, a1)
            w1, w1_id = neues_konto(t.app, "wl1@example.org")
            w2, w2_id = neues_konto(t.app, "wl2@example.org")
            freigeben(t.adm, fach, w1_id, "verwalten")
            freigeben(t.adm, fach, w2_id, "verwalten")
            t.adm.delete(f"{API}/freigaben/{_grant(t, t.ga, t.k['wart_id'])}", headers=H)
            _antrag(t, a1)
            post.clear()
            langsam = threading.Event()

            def zustaendige_langsam(fid):
                ergebnis = echt(fid)
                if threading.current_thread().name == "A":
                    langsam.set()
                    time.sleep(1.0)              # das Fenster, in dem B entzieht
                return ergebnis
            antrag.zustaendige_ordner = zustaendige_langsam

            def entziehen(uid):
                conn = sqlite3.connect(t.app.config["DB_PATH"], timeout=30)
                with conn:
                    conn.execute("DELETE FROM mat_folder_grant WHERE folder_id = ? AND user_id = ?", (fach, uid))
                conn.close()
                with t.app.app_context():
                    antrag.ohne_verwalter_melden()

            def vorgang_b():
                langsam.wait(10)
                entziehen(w2_id)
            fa = threading.Thread(target=entziehen, args=(w1_id,), name="A")
            fb = threading.Thread(target=vorgang_b, name="B")
            fa.start()
            fb.start()
            fa.join(60)
            fb.join(60)
            antrag.zustaendige_ordner = echt
            assert post == ["katalog@example.org"], post
            assert [r["folder_id"] for r in zeilen_dict(t.app, "SELECT folder_id FROM mat_antrag_ohne_verwalter")] == [fach]
            with t.app.app_context():
                assert antrag.ohne_verwalter_melden() is False
            assert len(post) == 1, post
    finally:
        antrag.zustaendige_ordner = echt
        mails_zurueck(alt)
    print("Wettlauf bestanden.")


# Herkunft: test_material_a4_n5.py::test_n5_verschieben (Ablaufprüfung vom 26.10.2026, N5-1).
def test_n5_verschieben():
    """Ablaufprüfung vom 26.10.2026, N5-1 (Probe n5_grenzfaelle Fall 2b): Ein gemeldeter Ordner bekommt durch Verschieben
    wieder einen Materialwart – die Meldung verschwindet, der nächste Wegfall meldet neu. Umgekehrt: Verliert ein Ordner
    beim Verschieben seinen letzten (geerbten) Materialwart, meldet das Verschieben selbst."""
    from app.material.services import antrag
    post = []
    alt = mails_abfangen(antrag, lambda an, betreff, text: post.append(an) or True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            t = n5_aufbau(tmp)

            def fach_mit_antrag(name, serie):
                fid = t.w.post(f"{API}/ordner", json={"name": name, "kind": "standort", "parent_id": t.ga}).json["ordner"]["id"]
                iid = neuer_artikel(t.w, t.ids["hms"], fid, serial_no=serie)["id"]
                _geprueft(t, iid)
                _antrag(t, iid)
                return fid
            f1 = fach_mit_antrag("Lager Eins", "VS-1")
            f2 = fach_mit_antrag("Lager Zwei", "VS-2")
            # Umgekehrt: Gliederung B ohne Verwalter; Lager Zwei verliert beim Verschieben den geerbten Materialwart.
            assert t.adm.delete(f"{API}/freigaben/{_grant(t, t.gb, t.wart_b_id)}", headers=H).json["mail"] is False
            post.clear()
            r = t.adm.post(f"{API}/ordner/{f2}/verschieben", json={"parent_id": t.gb})
            assert r.status_code == 200 and r.json["mail"] is True and post == ["katalog@example.org"], (r.get_json(), post)
            assert [z["folder_id"] for z in zeilen_dict(t.app, "SELECT folder_id FROM mat_antrag_ohne_verwalter")] == [f2]
            # Fall 2b: Lager Eins ohne Verwalter (gemeldet), dann in eine Gliederung mit Materialwart verschoben.
            freigeben(t.adm, t.gb, t.wart_b_id, "verwalten")
            post.clear()
            r = t.adm.delete(f"{API}/freigaben/{_grant(t, t.ga, t.k['wart_id'])}", headers=H)
            assert r.json["mail"] is True and post == ["katalog@example.org"], (r.get_json(), post)   # nur Lager Eins
            post.clear()
            r = t.adm.post(f"{API}/ordner/{f1}/verschieben", json={"parent_id": t.gb})
            assert r.status_code == 200 and r.json["mail"] is False and post == [], (r.get_json(), post)
            assert not zeilen_dict(t.app, "SELECT folder_id FROM mat_antrag_ohne_verwalter")      # beide haben wart_b
            r = t.adm.delete(f"{API}/freigaben/{_grant(t, t.gb, t.wart_b_id)}", headers=H)
            assert r.json["mail"] is True and len(post) == 2, (r.get_json(), post)          # je Ordner eine Mail
    finally:
        mails_zurueck(alt)
    print("Verschieben bestanden.")


# Herkunft: test_material_a4_n5.py::test_n5_antrag_ohne_zustaendige_einmal (Wunsch N5 vom 25.10.2026).
def test_n5_antrag_ohne_zustaendige_einmal():
    """Ein Antrag, für den es schon beim Stellen keinen Materialwart gibt, geht mit seiner Mail an die
    Material-Verwaltung – das zählt als Meldung: Ein späterer Vorgang meldet den Ordner nicht ein zweites Mal."""
    from app.material.services import antrag
    post = []
    alt = mails_abfangen(antrag, lambda an, betreff, text: post.append((an, betreff)) or True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            t = n5_aufbau(tmp)
            b1 = neuer_artikel(t.wart_b, t.ids["hms"], t.gb, serial_no="N5-B1")["id"]
            _geprueft(t, b1)
            assert t.adm.delete(f"{API}/freigaben/{_grant(t, t.gb, t.wart_b_id)}", headers=H).json["mail"] is False
            post.clear()
            _antrag(t, b1)
            assert [x[0] for x in post] == ["katalog@example.org"] and "Änderungsantrag" in post[0][1], post
            post.clear()
            r = t.adm.delete(f"{API}/freigaben/{_grant(t, t.gb, t.k['pruefer_id'], 'lesen')}", headers=H)
            assert r.json["mail"] is False and post == []
    finally:
        mails_zurueck(alt)
    print("Antrag ohne Zuständige bestanden.")


# --- 5. Artikel, Liste, Journal und Lebenslauf ---------------------------------------------------------------------------

# Herkunft: test_material_antrag.py::test_artikel_und_zahlen (Entscheidungen vom 21.10.2026; Zahlen seit dem 24.10.2026).
def test_artikel_und_zahlen():
    """Artikel: offene Anträge mit Inhalt für Materialwart, Prüfer und Material-Verwaltung, für die Führungskraft nur
    Felder und Zeitpunkt; darf_antrag nur ohne offenen Antrag. Zahlen für die Blase (/antraege) und die Übersicht (/start)
    für jeden, der entscheiden darf; die Produktmeldungen zählen sie nicht mehr. Alte Adresse leitet weiter. Rückruf trifft
    die neue Seriennummer, nicht mehr die alte."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        aid = beantragen(t.p, t.k2, serial_no="HN-555", begruendung="Platzhalter sichtbar").json["antrag"]["id"]
        for c, inhalt in ((t.w, True), (t.p, True), (t.mv, True), (t.f, False)):
            a = artikel_lesen(c, t.k2)
            x = a["antraege"][0]
            assert (x["id"], x["aenderungen"][0]["feld"], x["inhalt"]) == (aid, "serial_no", inhalt), x
            assert (x["begruendung"], x["antragsteller"]) == (("Platzhalter sichtbar", "pruefer") if inhalt else (None, None))
            assert a["darf_antrag"] is False and a["antrag_offen"] is True, (c, a["darf_antrag"])
        assert artikel_lesen(t.w, t.k1)["darf_antrag"] is True and artikel_lesen(t.f, t.k1)["darf_antrag"] is False
        assert "antraege_offen" not in t.mv.get("/api/material/meldungen?status=offen").json
        assert t.w.get("/api/material/start").json["antraege_offen"] == 1
        for c in (t.mv, t.p, t.f):
            assert c.get("/api/material/start").json["antraege_offen"] == 0
        assert t.w.get("/api/material/antraege").json["zu_entscheiden"] == 1
        r = t.w.get("/materialablage/katalog/meldungen?bereich=antraege")
        assert r.status_code == 302 and r.headers["Location"].endswith("/materialablage/bestand/antraege")
        import html as html_mod
        seite = html_mod.unescape(t.w.get("/materialablage/katalog/meldungen").get_data(as_text=True))
        assert '"bereich"' not in seite and "meldungen" in seite
        # Rückruf mit der neuen Nummer – vor der Bestätigung trifft er nicht, danach schon; die alte trifft nicht mehr.
        assert bestaetigen(t.w, aid).status_code == 200
        r = t.mv.post(f"/api/material/produkte/{t.ids['hms']}/rueckrufe", headers=H,
                      json={"title": "Platzhalter-Rückruf", "serials": f"HN-555\n{t.str_nr}", "mail": False})
        assert r.status_code == 201, r.get_json()
        assert r.json["betroffen"] == 1 and r.json["nicht_gefunden"] == [t.str_nr], r.get_json()
        assert [x["title"] for x in artikel_lesen(t.w, t.k2)["rueckrufe"]] == ["Platzhalter-Rückruf"]
    print("Artikel und Zahlen bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_seiten (Wunsch vom 24.10.2026).
def test_seiten():
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        r = t.w.get("/materialablage/katalog/meldungen?bereich=antraege&status=erledigt")
        assert r.status_code == 302 and r.headers["Location"].endswith("/materialablage/bestand/antraege?status=erledigt"), r
        r = t.w.get("/materialablage/katalog/meldungen?bereich=antraege")
        assert r.headers["Location"].endswith("/materialablage/bestand/antraege")
        r = t.w.get("/materialablage/bestand/antraege")
        assert r.status_code == 200 and "antraege" in r.get_data(as_text=True)
        assert "antraege_offen" not in t.mv.get("/api/material/meldungen?status=offen").json
        from app.material.services import mailprotokoll
        assert mailprotokoll.BEZUG_PFAD["change"] == "/materialablage/bestand/antraege"
    print("Seiten bestanden.")


# Herkunft: test_material_antrag_nachbesserung.py::test_loeschdialog_zaehler_begruendung (Prüfung Sicherheit 5 und Verbesserungen, 25.10.2026).
def test_loeschdialog_zaehler_begruendung():
    """Sicherheit 5: Ein Sammelantrag mit drei Feldern zählt im Dialog „Konto löschen“ einmal. Zähl-Aufruf ?nur_zahl=1
    liefert nur zu_entscheiden. Begründung nur aus U+200B und Leerzeichen 400."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        r = beantragen(t.p, t.k1, serial_no="AN-703", purchased_on="2024-03", interval_months=6,
                       begruendung="Platzhalter drei Felder")
        assert r.status_code == 201, r.get_json()
        f = t.adm.get(f"/api/admin/users/{t.k['pruefer_id']}/material-folgen").json
        assert f["antraege"] == 1, f
        z = t.w.get("/api/material/antraege?nur_zahl=1").json
        assert z == {"zu_entscheiden": 1}, z
        assert t.w.get("/api/material/antraege").json["zu_entscheiden"] == 1
        assert t.f.get("/api/material/antraege?nur_zahl=1").json == {"zu_entscheiden": 0}
        assert t.k["nutzer"].get("/api/material/antraege?nur_zahl=1").status_code == 403
        assert zurueckziehen(t.p, r.json["antrag"]["id"]).status_code == 200
        for leer in ("​", " ​​ ", "​\n⁠"):
            r = beantragen(t.w, t.k1, serial_no="AN-704", begruendung=leer)
            assert r.status_code == 400 and "Begründung" in r.json["error"], (leer, r.get_json())
        assert beantragen(t.w, t.k1, serial_no="AN-704", begruendung="​Platzhalter").status_code == 201
    print("Löschdialog, Zähl-Aufruf und Begründung bestanden.")


# Herkunft: test_material_antrag.py::test_loeschkonzept (Entscheidungen vom 21.10.2026).
def test_loeschkonzept():
    """Kontolöschen: material-folgen nennt die Anträge (gestellt oder entschieden); nach dem Löschen bleiben Namen, die
    Kennungen sind NULL, Journal mit Namen und Inhalten unverändert."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        a1 = beantragen(t.p, t.k1, serial_no="AN-150").json["antrag"]["id"]
        beantragen(t.p, t.g1, manufactured_on="2023-08")
        assert bestaetigen(t.w, a1).status_code == 200
        f = t.adm.get(f"/api/admin/users/{t.k['pruefer_id']}/material-folgen").json
        assert f["antraege"] == 2, f
        assert t.adm.get(f"/api/admin/users/{t.k['wart_id']}/material-folgen").json["antraege"] == 1
        assert t.adm.get(f"/api/admin/users/{t.k['fuehrung_id']}/material-folgen").json["antraege"] == 0
        journal_sql = "SELECT id, entity, entity_id, user_name, action, before_json, after_json FROM mat_audit ORDER BY id"
        vorher = zeilen_dict(t.app, journal_sql)
        assert t.adm.delete(f"/api/admin/users/{t.k['pruefer_id']}", headers=H).status_code == 200
        z = zeilen_dict(t.app, "SELECT * FROM mat_item_change ORDER BY id")
        assert [(x["created_by"], x["created_by_name"], x["resolved_by"], x["resolved_by_name"]) for x in z] == [
            (None, "pruefer", t.k["wart_id"], "wart"), (None, "pruefer", None, "")], z
        nachher = zeilen_dict(t.app, journal_sql)
        assert nachher[:len(vorher)] == vorher             # Namen und Inhalte bleiben (die Kontokennung geht auf NULL)
    print("Löschkonzept bestanden.")


# Herkunft: test_material_antrag.py::test_leser_ohne_inhalt (Prüfung vom 21.10.2026, Befund 1).
def test_leser_ohne_inhalt():
    """Befund 1: Wer den Artikel nur liest (Führungskraft), sieht in Verlauf und Lebenslauf bei „Änderung beantragt“,
    „… bestätigt“ und „… abgelehnt“ weder Begründung, Antragsteller, Anmerkung noch Ablehnungsgrund, als Handelnden
    „(Person)“ – wie die Antragsansicht (inhalt false). Feld, alter und neuer Wert bleiben. Materialwart und Prüfer sehen
    alles."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        aid = beantragen(t.p, t.k1, serial_no="AN-L1", begruendung="Platzhalter Begründung L").json["antrag"]["id"]
        assert bestaetigen(t.w, aid, antwort="Platzhalter Anmerkung L").status_code == 200
        aid = beantragen(t.p, t.s1, serial_no="AN-L2", begruendung="Platzhalter Begründung M").json["antrag"]["id"]
        assert ablehnen(t.w, aid, antwort="Platzhalter Ablehnung M").status_code == 200
        geheim = ("Platzhalter Begründung", "Platzhalter Anmerkung", "Platzhalter Ablehnung")
        for iid in (t.k1, t.s1):
            f = artikel_lesen(t.f, iid)
            assert f["antraege"] == [] and not f["darf_antrag"]
            eintraege = [e for e in f["journal"] if e["action"].startswith("antrag_")]
            assert len(eintraege) == 2, eintraege
            for e in eintraege:
                assert e["user_name"] == "(Person)", e
                assert not {"begruendung", "beantragt_von", "anmerkung", "ablehnung"} & set(e["nachher"]), e
                assert not any(g in str(e) for g in geheim), e
            # Wer beantragen darf, sieht alles.
            for c in (t.w, t.p):
                voll = [e for e in artikel_lesen(c, iid)["journal"] if e["action"].startswith("antrag_")]
                assert {e["user_name"] for e in voll} == {"pruefer", "wart"}, voll
                assert any("begruendung" in e["nachher"] for e in voll)
        f = [e for e in artikel_lesen(t.f, t.k1)["journal"] if e["action"] == "antrag_bestaetigt"][0]
        assert (f["vorher"], f["nachher"]) == ({"serial_no": "AN-100"}, {"serial_no": "AN-L1", "antrag": f["nachher"]["antrag"]}), f
        abgelehnt = [e for e in artikel_lesen(t.f, t.s1)["journal"] if e["action"] == "antrag_abgelehnt"][0]
        assert abgelehnt["nachher"] == {"antrag": aid, "feld": "Seriennummer"}, abgelehnt
        # Lebenslauf: für die Führungskraft ohne, für den Materialwart mit Begründung und Namen.
        r = t.f.get(f"/materialablage/artikel/{t.k1}/lebenslauf.pdf")
        assert r.status_code == 200 and r.mimetype == "application/pdf"
        text = pdf_rohtext(r.data)
        assert "AN-L1" in text, text
        assert not any(g in text for g in geheim) and "beantragt von" not in text, text
        text = pdf_rohtext(t.w.get(f"/materialablage/artikel/{t.k1}/lebenslauf.pdf").data)
        assert "Platzhalter Begründung L" in text and "Platzhalter Anmerkung L" in text and "beantragt von" in text
        text = pdf_rohtext(t.f.get(f"/materialablage/artikel/{t.s1}/lebenslauf.pdf").data)
        assert "Platzhalter Ablehnung M" not in text
    print("Leser ohne Inhalt bestanden.")


# Herkunft: test_material_antrag_nachbesserung.py::test_faelligkeit_ohne_namen_fuer_leser (Prüfung Sicherheit 2, 25.10.2026).
def test_faelligkeit_ohne_namen_fuer_leser():
    """Sicherheit 2 (probe2b): Intervall-Antrag bestätigt → „faelligkeit“ trägt die Antrag-Nr.; der Leser sieht als
    Handelnden „(Person)“ – im Journal und im Lebenslauf –, der Materialwart den Namen."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        konten(t)
        kid = beantragen(t.p, t.k1, interval_months=6, begruendung="Platzhalter Intervall").json["antrag"]["id"]
        assert t.wart2.post(f"/api/material/antraege/{kid}/bestaetigen", headers=H, json={}).status_code == 200
        f = [e for e in artikel_lesen(t.f, t.k1)["journal"] if e["action"] == "faelligkeit"]
        assert f and f[0]["nachher"]["antrag"] == kid and f[0]["user_name"] == "(Person)", f
        w = [e for e in artikel_lesen(t.w, t.k1)["journal"] if e["action"] == "faelligkeit"]
        assert w[0]["user_name"] == "Wart Zwei", w
        assert "Wart Zwei" not in pdf_rohtext(t.f.get(f"/materialablage/artikel/{t.k1}/lebenslauf.pdf").data)
    print("Fälligkeit ohne Namen für Leser bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_produktaenderung_am_artikel (E8 vom 24.10.2026).
def test_produktaenderung_am_artikel():
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        r = t.mv.put(f"/api/material/produkte/{t.ids['hms']}", headers=H, json={"norm": "EN 362:Platzhalter"})
        assert r.status_code == 200, r.get_json()
        j = [e for e in artikel_lesen(t.w, t.k1)["journal"] if e["entity"] == "product" and e["action"] == "geaendert"]
        assert j and j[0]["nachher"]["norm"] == "EN 362:Platzhalter", j
        text = " ".join(pdf_rohtext(t.w.get(f"/materialablage/artikel/{t.k1}/lebenslauf.pdf").data).split())
        assert "Produkt geändert" in text and "EN 362:Platzhalter" in text, text
        # Rückrufe stehen im eigenen Abschnitt, nicht als Journalzeile des Produkts.
        t.mv.post(f"/api/material/produkte/{t.ids['hms']}/rueckrufe", headers=H,
                  json={"title": "Platzhalter-Rückruf E8", "serials": "AN-100\nAN-B1", "mail": False})
        text = " ".join(pdf_rohtext(t.w.get(f"/materialablage/artikel/{t.k1}/lebenslauf.pdf").data).split())
        assert "Rückruf angelegt" not in text and "AN-B1" not in text, text
        # Materialart mit Artikeln bleibt 409, Löschen eines Produkts mit Artikeln auch.
        assert t.mv.put(f"/api/material/produkte/{t.ids['hms']}", headers=H,
                        json={"material_kind": "textil", "lifetime_years": 10}).status_code == 409
        assert t.mv.delete(f"/api/material/produkte/{t.ids['hms']}", headers=H).status_code == 409
    print("Produktänderung am Artikel bestanden.")


# Herkunft: test_material_antrag_nachbesserung.py::test_produktwechsel_journal_lebenslauf (Prüfung Ablauf 1, 25.10.2026).
def test_produktwechsel_journal_lebenslauf():
    """Ablauf 1 (Probe lebenslauf_produktwechsel): Änderung an A während der Artikel A ist, Änderung an B vorher;
    Wechsel A → B per Antrag; danach eine Änderung an B. Journal und Lebenslauf: A-Änderung ja, B-vorher nein,
    B-nachher ja. Rückruf an A (vor dem Wechsel angelegt) im Lebenslauf als früheres Produkt; einer an A nach dem
    Wechsel nicht."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        b = t.mv.post("/api/material/produkte", json={"category_id": t.ids["karabiner"], "manufacturer": "Testwerk",
                                                       "model": "HMS Delta", "article_no": "HD-9",
                                                       "material_kind": "metall_hardware", "interval_months": 12}).json["produkt"]["id"]
        _produkt_aendern(t.mv, b, norm="EN Platzhalter-B-vorher")
        _produkt_aendern(t.mv, t.ids["hms"], norm="EN Platzhalter-A-waehrend")
        r = t.mv.post(f"/api/material/produkte/{t.ids['hms']}/rueckrufe", headers=H,
                      json={"title": "Platzhalter-Rückruf A vorher", "serials": "", "mail": False})
        assert r.status_code == 201, r.get_json()
        assert any("Platzhalter-A-waehrend" in str(e) for e in artikel_lesen(t.w, t.k1)["journal"])
        kid = beantragen(t.w, t.k1, product_id=b).json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        _produkt_aendern(t.mv, b, norm="EN Platzhalter-B-nachher")
        _produkt_aendern(t.mv, t.ids["hms"], norm="EN Platzhalter-A-spaeter")
        r = t.mv.post(f"/api/material/produkte/{t.ids['hms']}/rueckrufe", headers=H,
                      json={"title": "Platzhalter-Rückruf A spaeter", "serials": "", "mail": False})
        assert r.status_code == 201, r.get_json()
        # Je Produkteintrag der neue Wert (der Eintrag „B-nachher“ nennt „B-vorher“ als alten Wert – das ist richtig).
        neu = {(e["entity_id"], (e.get("nachher") or {}).get("norm")) for e in artikel_lesen(t.w, t.k1)["journal"]
               if e["entity"] == "product"}
        assert (t.ids["hms"], "EN Platzhalter-A-waehrend") in neu and (b, "EN Platzhalter-B-nachher") in neu, neu
        assert (b, "EN Platzhalter-B-vorher") not in neu and (t.ids["hms"], "EN Platzhalter-A-spaeter") not in neu, neu
        assert not any(e["entity"] == "product" and e["entity_id"] == b and e["action"] == "angelegt"
                       for e in artikel_lesen(t.w, t.k1)["journal"])
        text = " ".join(pdf_rohtext(t.w.get(f"/materialablage/artikel/{t.k1}/lebenslauf.pdf").data).split())
        assert "Platzhalter-A-waehrend" in text and "Platzhalter-B-nachher" in text, text[:600]
        assert text.count("Platzhalter-B-vorher") == 1 and "Platzhalter-A-spaeter" not in text
        assert "Platzhalter-Rückruf A vorher" in text and "früheren Produkt" in text
        assert "Platzhalter-Rückruf A spaeter" not in text
        # Zeiträume selbst: zwei, der erste bis zum Eintrag des bestätigten Antrags.
        with t.app.app_context():
            from app.material.services import bestand, journal
            z = journal.produkt_zeitraeume(bestand.artikel(t.k1))
        assert [x["product_id"] for x in z] == [t.ids["hms"], b] and z[0]["ab"] is None and z[1]["bis"] is None
        assert z[0]["bis"] == z[1]["ab"] and zeilen_dict(t.app, "SELECT action FROM mat_audit WHERE id = ?",
                                                    (z[0]["bis"],))[0]["action"] == "antrag_bestaetigt"
        # Ein Artikel ohne Wechsel: ein Zeitraum, Journal wie bisher mit der Geschichte des Produkts.
        with t.app.app_context():
            assert [x["product_id"] for x in journal.produkt_zeitraeume(bestand.artikel(t.k2))] == [t.ids["hms"]]
        assert "Platzhalter-A-spaeter" in str(artikel_lesen(t.w, t.k2)["journal"])
    print("Produktwechsel: Journal und Lebenslauf bestanden.")


# Herkunft: test_material_antrag.py::test_oberflaeche_statisch und ::test_oberflaeche_17 (die Beschriftungen des Journals
# im Dienst; die Oberfläche steht in test_mat_antrag_browser.py).
def test_beschriftungen():
    """Journal und Lebenslauf benennen die Aktionen und Felder der Anträge (services/beschriftung)."""
    from app.material.services import beschriftung
    assert beschriftung.AKTION["antrag_bestaetigt"] == "Änderung bestätigt (Antrag)" and beschriftung.FELD["antrag"]
    assert beschriftung.AKTION["antrag_zurueckgezogen"] == "Änderungsantrag zurückgezogen"
    print("Beschriftungen bestanden.")


# --- 6. Rückruf und Protokolle -------------------------------------------------------------------------------------------

# Herkunft: test_material_antrag.py::test_rueckruf_hinweis (Prüfung vom 21.10.2026, Befund 4).
def test_rueckruf_hinweis():
    """Befund 4: Trifft ein laufender Rückruf den Artikel über seine Seriennummer, nennen Antrag (Liste, Artikel) ihn
    unter „rueckruf.nicht_mehr“, ein Rückruf, der erst die neue Nummer träfe, unter „neu“; einer für alle Artikel des
    Produkts gar nicht. Beim Bestätigen vermerkt das Journal beide; danach trägt der Antrag keinen Hinweis mehr."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        rueckrufe = {}
        for titel, serien in (("Platzhalter-Rückruf alt", "AN-100\nAN-999"), ("Platzhalter-Rückruf neu", "AN-100-K"),
                              ("Platzhalter-Rückruf alle", "")):
            r = t.mv.post(f"/api/material/produkte/{t.ids['hms']}/rueckrufe", headers=H,
                          json={"title": titel, "serials": serien, "mail": False})
            assert r.status_code == 201, r.get_json()
            rueckrufe[titel] = r.json["rueckruf"]["id"]
        vorher = {x["title"]: x["alle"] for x in artikel_lesen(t.w, t.k1)["rueckrufe"]}
        assert vorher == {"Platzhalter-Rückruf alt": False, "Platzhalter-Rückruf alle": True}, vorher
        aid = beantragen(t.p, t.k1, serial_no="AN-100-K").json["antrag"]["id"]
        erwartet = {"nicht_mehr": [{"id": rueckrufe["Platzhalter-Rückruf alt"], "title": "Platzhalter-Rückruf alt"}],
                    "neu": [{"id": rueckrufe["Platzhalter-Rückruf neu"], "title": "Platzhalter-Rückruf neu"}],
                    "wieder_offen": []}
        karte = [x for x in t.w.get("/api/material/antraege").json["antraege"] if x["id"] == aid][0]
        assert karte["rueckruf"] == erwartet, karte["rueckruf"]
        assert artikel_lesen(t.w, t.k1)["antraege"][0]["rueckruf"] == erwartet
        # Herstelldatum und ein Artikel ohne passende Rückrufe: leer.
        a2 = beantragen(t.p, t.s1, serial_no="AN-S1X").json["antrag"]["id"]
        x = [y for y in t.w.get("/api/material/antraege").json["antraege"] if y["id"] == a2][0]
        assert x["rueckruf"] == {"nicht_mehr": [], "neu": [], "wieder_offen": []}, x
        assert bestaetigen(t.w, aid).status_code == 200
        j = journal(t.app, t.k1, "antrag_bestaetigt")[-1]["nachher"]
        assert j["rueckruf_nicht_mehr"] == [f"Platzhalter-Rückruf alt (Nr. {rueckrufe['Platzhalter-Rückruf alt']})"], j
        assert j["rueckruf_neu"] == [f"Platzhalter-Rückruf neu (Nr. {rueckrufe['Platzhalter-Rückruf neu']})"], j
        nachher = sorted(x["title"] for x in artikel_lesen(t.w, t.k1)["rueckrufe"])
        assert nachher == ["Platzhalter-Rückruf alle", "Platzhalter-Rückruf neu"], nachher
        erledigt = [y for y in t.w.get("/api/material/antraege?status=alle").json["antraege"] if y["id"] == aid][0]
        assert erledigt["rueckruf"] is None
        # Ohne Rückruf an der Nummer: kein Vermerk.
        assert bestaetigen(t.w, a2).status_code == 200
        j = journal(t.app, t.s1, "antrag_bestaetigt")[-1]["nachher"]
        assert "rueckruf_nicht_mehr" not in j and "rueckruf_neu" not in j, j
        from app.material.services import beschriftung
        assert beschriftung.FELD["rueckruf_nicht_mehr"] == "Rückruf trifft ihn nicht mehr"
    print("Rückruf-Hinweis bestanden.")


# Herkunft: test_material_systemnummer.py::test_rueckruf_und_vormals (Wunsch vom 08.11.2026).
def test_systemnummer_rueckruf_und_vormals():
    """Ein laufender Rückruf mit AN-100 in seiner Liste trifft k1 nach der Systemnummer nicht mehr: Antrag (Karte) unter
    „nicht_mehr“, Journal der Bestätigung „rueckruf_nicht_mehr“. Das Einzelprotokoll der Prüfung vor dem Antrag nennt
    weiter AN-100 – „vormals AN-100 (Änderungsantrag Nr. …)“ für ein späteres Sammelprotokoll (protokoll._vormals)."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        sn = systemnummer(t.app, t.k1)
        r = t.mv.post(f"/api/material/produkte/{t.ids['hms']}/rueckrufe", headers=H,
                      json={"title": "Platzhalter-Rückruf", "serials": "AN-100\nAN-999", "mail": False})
        assert r.status_code == 201, r.get_json()
        rid = r.json["rueckruf"]["id"]
        aid = beantragen(t.p, t.k1, systemnummer=True).json["antrag"]["id"]
        karte = [x for x in t.w.get("/api/material/antraege").json["antraege"] if x["id"] == aid][0]
        assert karte["rueckruf"] == {"nicht_mehr": [{"id": rid, "title": "Platzhalter-Rückruf"}], "neu": [],
                                     "wieder_offen": []}, karte["rueckruf"]
        assert bestaetigen(t.w, aid).status_code == 200
        j = journal(t.app, t.k1, "antrag_bestaetigt")[-1]["nachher"]
        assert j["rueckruf_nicht_mehr"] == [f"Platzhalter-Rückruf (Nr. {rid})"], j
        assert [x["title"] for x in artikel_lesen(t.w, t.k1)["rueckrufe"]] == []
        pruefung = zeilen_dict(t.app, "SELECT id FROM mat_inspection WHERE item_id = ? AND completed_at IS NOT NULL",
                          (t.k1,))[0]["id"]
        from app.material.services import protokoll
        with t.app.app_context():
            assert protokoll._vormals(t.k1, pruefung, sn) == ("AN-100", aid)
    print("Rückruf und „vormals“ bestanden.")


# Herkunft: test_material_antrag.py::test_sammelprotokoll_vormals (Prüfung vom 21.10.2026, Befund 6; Produkt seit dem 24.10.2026).
def test_sammelprotokoll_vormals():
    """Befund 6: Hat ein bestätigter Antrag die Seriennummer nach dem Einzelprotokoll ersetzt, nennt die Zeile des
    Sammelprotokolls „vormals <alte Nummer> (Änderungsantrag Nr. …)“ – nicht bei einer Änderung vor der Prüfung im
    Durchgang und nicht bei unverändertem Artikel; beim Produkt ebenso „vormals <Produkt> …“ (seit dem 24.10.2026).
    Einzelprotokoll und ein schon festgeschriebenes Sammelprotokoll bleiben Byte für Byte, wie sie sind."""
    import hashlib
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        hms2 = t.mv.post("/api/material/produkte", json={"category_id": t.ids["karabiner"], "manufacturer": "Testwerk",
                                                         "model": "HMS Epsilon", "article_no": "HE-1",
                                                         "material_kind": "metall_hardware", "interval_months": 12}).json["produkt"]["id"]
        kiste = t.w.post("/api/material/ordner", json={"name": "Kiste", "kind": "standort", "parent_id": t.gid}).json["ordner"]["id"]
        a = neuer_artikel(t.w, t.ids["hms"], kiste, serial_no="AN-ALT-1", manufactured_on="2024-01")["id"]
        b = neuer_artikel(t.w, t.ids["hms"], kiste, serial_no="AN-ALT-2", manufactured_on="2024-01")["id"]
        c = neuer_artikel(t.w, t.ids["hms"], kiste, serial_no="AN-ALT-3", manufactured_on="2024-01")["id"]
        # b: vor dem Durchgang geprüft und umbenannt – sein Protokoll im Durchgang nennt schon die neue Nummer.
        antrag_pruefen(t.p, b)
        ab = beantragen(t.p, b, serial_no="AN-NEU-2").json["antrag"]["id"]
        assert bestaetigen(t.w, ab).status_code == 200
        rid = t.p.post("/api/material/durchgaenge", json={"folder_id": kiste, "titel": "Platzhalter-Durchgang"}).json["durchgang"]["id"]
        for iid in (a, b, c):
            antrag_pruefen(t.p, iid)
        pa = zeilen_dict(t.app, "SELECT id FROM mat_inspection WHERE item_id = ? AND round_id = ?", (a, rid))[0]["id"]
        pdf1 = t.w.get(f"/materialablage/pruefung/{pa}/pdf").data
        aa = beantragen(t.p, a, serial_no="AN-NEU-1", product_id=hms2).json["antrag"]["id"]
        assert bestaetigen(t.w, aa).status_code == 200
        assert t.w.get(f"/materialablage/pruefung/{pa}/pdf").data == pdf1 and "AN-ALT-1" in pdf_rohtext(pdf1)
        assert t.p.post(f"/api/material/durchgaenge/{rid}/abschliessen", json={}).status_code == 200
        r = t.w.get(f"/materialablage/durchgang/{rid}/sammelprotokoll")
        assert r.status_code == 200 and r.mimetype == "application/pdf"
        text = " ".join(pdf_rohtext(r.data).split())
        assert "AN-NEU-1" in text and f"vormals AN-ALT-1 (Änderungsantrag Nr. {aa})" in text, text
        assert f"vormals Testwerk HMS Beta (Änderungsantrag Nr. {aa})" in text and "HMS Epsilon" in text, text
        assert "AN-NEU-2" in text and "vormals AN-ALT-2" not in text and "AN-ALT-3" in text
        assert text.count("vormals") == 2, text
        # Festgeschrieben: Ein späterer Antrag ändert das Sammelprotokoll nicht mehr.
        summe = hashlib.sha256(r.data).hexdigest()
        a3 = beantragen(t.p, c, serial_no="AN-NEU-3").json["antrag"]["id"]
        assert bestaetigen(t.w, a3).status_code == 200
        r = t.w.get(f"/materialablage/durchgang/{rid}/sammelprotokoll")
        assert hashlib.sha256(r.data).hexdigest() == summe and "vormals AN-ALT-3" not in pdf_rohtext(r.data)
        from app.material.services import protokoll
        with t.app.app_context():
            assert protokoll._vormals(c, zeilen_dict(t.app, "SELECT id FROM mat_inspection WHERE item_id = ? AND round_id = ?",
                                                (c, rid))[0]["id"], "AN-NEU-3") == ("AN-ALT-3", a3)
        ziel = os.environ.get("SAMMELPROTOKOLL_ABLAGE")       # für bin/st-vera (PDF/A) – nur, wenn angegeben
        if ziel:
            with open(ziel, "wb") as fh:
                fh.write(r.data)
    print("Sammelprotokoll „vormals“ bestanden.")


# --- Hilfen für Trigger und Migration ----------------------------------------------------------------------------------

TRIGGER_NEU = {"mat_item_stammdaten_fest", "mat_item_antrag_angewendet", "mat_item_change_inhalt",
               "mat_item_change_antragsteller", "mat_item_change_entscheider", "mat_item_change_entschieden",
               "mat_item_change_angewendet", "mat_item_change_loeschen", "mat_item_change_ersetzen", "mat_item_change_neu"}
TRIGGER_16 = {"mat_item_ersetzen", "mat_item_kennung", "mat_item_geprueft_loeschen", "mat_item_produkt_fest",
              "mat_product_materialart_fest", "mat_product_ersetzen", "mat_product_kennung"}
TRIGGER_17 = {"mat_item_change_herstellung_leer", "mat_item_change_entfernen_bestaetigen", "mat_item_change_zurueckziehen"}
TRIGGER_19 = {"mat_mail_fehler_fest", "mat_mail_fehler_ordner"}
TRIGGER_23 = {"mat_item_change_gruppe"}


def trigger_21():
    """Die Trigger aus Schritt 21 (Sets) – zwei davon ersetzen gleichnamige aus Schritt 6."""
    from app.material import models
    return {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in models.TRIGGER_21}


def trigger_26():
    """Die Trigger seit Schritt 26 (Rückbau der Set-Funktion): (neu bzw. ersetzt, entfernt)."""
    from app.material import models
    neu = {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in models.TRIGGER_26}
    return neu, set(models.TRIGGER_WEG_26)


def trigger_27():
    """Die Trigger aus Schritt 27 (Set-Protokolle im Prüfdurchgang)."""
    from app.material import models
    return {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in models.TRIGGER_27}


def trigger_30():
    """Die Trigger aus Schritt 30 (Kennungen und Kontoverweise gegen SQL von Hand, Nachbesserung vor dem Merge)."""
    from app.material import models
    return {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in models.SCHRITT_30}


def trigger_31():
    """Die Trigger aus Schritt 31 (Verzeichnis ausgegebener Lebensläufe, unveränderlich)."""
    from app.material import models
    return {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in models.SCHRITT_31 if "CREATE TRIGGER" in x}


def trigger_32():
    """Die Trigger aus Schritt 32 (REPLACE ohne recursive_triggers): fünf ersetzen gleichnamige aus Schritt 30, zwei sind
    neu am Artikel."""
    from app.material import models
    return {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0]
            for x in models.TRIGGER_32_ZEILE + models.TRIGGER_32_ARTIKEL}


def trigger_35():
    """Die Trigger aus Schritt 35 (Prüfformular eines anderen Produkts übernehmen): gegen Ketten, Selbstverweis und
    DEMO-Mischung an mat_product."""
    from app.material import models
    return {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in models.TRIGGER_35}


def trigger_36():
    """Die Trigger aus Schritt 36 (Nachbesserung nach der Sicherheitsprüfung vom 04.11.2026): die drei aus Schritt 35
    unter demselben Namen neu gefasst, dazu Umhängen einer Kategorie und „Verweis oder eigenes Formular“."""
    from app.material import models
    return {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in models.TRIGGER_36}


def trigger_25(nur_antrag=False):
    """Die Trigger aus Schritt 25 (Bestandteil-Liste, Seriennummern der Bestandteile) – zwei ersetzen gleichnamige aus
    Schritt 21. nur_antrag: nur die, die mat_item_change lesen (wer die Tabelle entfernt, entfernt sie mit)."""
    from app.material import models
    return {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in models.TRIGGER_25
            if not nur_antrag or "mat_item_change" in x}


def _schema(pfad):
    conn = sqlite3.connect(pfad)
    try:
        version = conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0]
        trigger = {r[0]: r[1] for r in conn.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'")}
        tabellen = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        return version, trigger, tabellen
    finally:
        conn.close()


def _zahlen(pfad):
    """Zeilen je mat_-Tabelle – ohne mat_item_set_slot (entfällt mit Schritt 26), mat_round_setprotokoll (kommt mit
    Schritt 27), mat_antrag_ohne_verwalter (kommt mit Schritt 29) und mat_lebenslauf (kommt mit Schritt 31); in den
    Altständen hier alle leer."""
    conn = sqlite3.connect(pfad)
    try:
        return {n: conn.execute(f"SELECT COUNT(*) FROM {n}").fetchone()[0] for (n,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'mat%' AND name NOT LIKE '%fts%' "
            "AND name NOT IN ('mat_item_set_slot', 'mat_round_setprotokoll', 'mat_antrag_ohne_verwalter', "
            "'mat_lebenslauf')")}
    finally:
        conn.close()


def _schema_in(conn):
    return {r[0]: r[1] for r in conn.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'")}


def _tabelle_sql(pfad):
    conn = sqlite3.connect(pfad)
    try:
        return conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'mat_item_change'").fetchone()[0]
    finally:
        conn.close()


# Herkunft: test_material_antrag.py::_altbestand_16.
def _altbestand_16(tmp):
    """Ein Stand 16 mit Anträgen, wie es ihn auf dev geben kann: aufbau unter Schemaversion 16, dazu Karabiner k3
    (AN-300, 05/2023, geprüft). k1 (Metall) hat sein Herstelldatum per bestätigtem Antrag verloren (bis Schritt 16
    möglich), k3 hat einen offenen Antrag aufs Entfernen, k2 einen offenen auf eine Herstellernummer. Die Antragszeilen
    entstehen per SQL so, wie die Dienste von damals sie schrieben – die Trigger aus Schritt 16 sind dabei aktiv."""
    def bau():
        t = antrag_aufbau(tmp)
        t.k3 = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="AN-300", manufactured_on="2023-05")["id"]
        antrag_pruefen(t.p, t.k3)
        return t
    t = bis_schritt(16)(bau)
    conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
    try:
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "16"

        def neu(iid, feld, alt, wert):
            return conn.execute(
                "INSERT INTO mat_item_change (item_id, field, old_value, new_value, reason, created_by, created_by_name, "
                "created_at) VALUES (?,?,?,?,'Platzhalter alt',?,'wart','2026-10-21T08:00:00+00:00')",
                (iid, feld, alt, wert, t.k["wart_id"])).lastrowid
        t.a_weg = neu(t.k1, "manufactured_on", "2024-03", None)
        conn.execute("UPDATE mat_item_change SET status = 'bestaetigt', resolved_by = ?, resolved_by_name = 'katalog', "
                     "resolved_at = '2026-10-21T09:00:00+00:00' WHERE id = ?", (t.k["katalog_id"], t.a_weg))
        conn.execute("UPDATE mat_item SET manufactured_on = NULL WHERE id = ?", (t.k1,))
        assert conn.execute("SELECT applied_at FROM mat_item_change WHERE id = ?", (t.a_weg,)).fetchone()[0]
        t.a_offen = neu(t.k3, "manufactured_on", "2023-05", None)
        t.a_sn = neu(t.k2, "serial_no", t.str_nr, "HN-ALT")
        conn.commit()
    finally:
        conn.close()
    return t


# Herkunft: test_material_antrag_zustaendig.py::_altbestand_22.
def _altbestand_22(tmp):
    """Ein Stand 22 mit Anträgen aus der Zeit davor: offene (Seriennummer und Herstellung am selben Artikel, gemeinsam
    gestellt – damals zwei Zeilen), bestätigte und abgelehnte; die Kennungsfolge liegt über den Zeilen (ein Antrag, den
    es nicht mehr gibt, ließ eine Lücke – hier nachgestellt über sqlite_sequence)."""
    t = bis_schritt(22)(antrag_aufbau, tmp)
    conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
    try:
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "22"

        def neu(iid, feld, alt, wert):
            return conn.execute(
                "INSERT INTO mat_item_change (item_id, field, old_value, new_value, reason, created_by, created_by_name, "
                "created_at) VALUES (?,?,?,?,'Platzhalter alt',?,'wart','2026-10-23T08:00:00+00:00')",
                (iid, feld, alt, wert, t.k["wart_id"])).lastrowid
        t.a_sn = neu(t.k1, "serial_no", "AN-100", "AN-ALT")
        t.a_hd = neu(t.k1, "manufactured_on", "2024-03", "2024-02")
        t.a_erl = neu(t.s1, "serial_no", "AN-S1", "AN-S1-ALT")
        conn.execute("UPDATE mat_item_change SET status = 'abgelehnt', answer = 'Platzhalter', resolved_by_name = 'katalog', "
                     "resolved_at = '2026-10-23T09:00:00+00:00' WHERE id = ?", (t.a_erl,))
        conn.execute("UPDATE sqlite_sequence SET seq = 40 WHERE name = 'mat_item_change'")
        conn.commit()
    finally:
        conn.close()
    return t


# Herkunft: test_material_bestandteile.py::ok.
def ok(r, code=200):
    assert r.status_code == code, (r.status_code, r.get_json())
    return r.json


# --- 7. Trigger ----------------------------------------------------------------------------------------------------------

# Herkunft: test_material_antrag.py::test_trigger (Entscheidungen vom 21.10.2026, Schritt 15).
def test_trigger():
    """An der Schnittstelle vorbei: Eine Änderung nach der ersten Prüfung geht nur mit einem bestätigten, nicht
    angewendeten Antrag mit genau diesem alten und neuen Wert – und nur einmal; seit Schritt 23 auch kein Nachtragen bei
    Metall mehr. Anträge: nur offen einfügen, Inhalt fest, einmal entscheiden, nicht löschen, nicht ersetzen, applied_at
    einmal und nur nach der Bestätigung, Kontokennung nur auf NULL; höchstens ein offener je Artikel."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        wart = t.k["wart_id"]

        def geht_nicht(befehl, args=(), text="seit seiner ersten Prüfung fest"):
            try:
                conn.execute(befehl, args)
            except sqlite3.IntegrityError as e:
                assert text in str(e), (befehl, e)
                return
            raise AssertionError(befehl)

        def neu(iid, feld, alt, wert):
            cur = conn.execute("INSERT INTO mat_item_change (item_id, field, old_value, new_value, reason, created_by, "
                               "created_by_name, created_at) VALUES (?,?,?,?,'Platzhalter',?,'wart','2026-10-21T08:00:00+00:00')",
                               (iid, feld, alt, wert, wart))
            return cur.lastrowid

        def entscheiden(aid, status="bestaetigt", antwort=""):
            conn.execute("UPDATE mat_item_change SET status = ?, answer = ?, resolved_by = ?, resolved_by_name = 'wart', "
                         "resolved_at = '2026-10-21T09:00:00+00:00' WHERE id = ?", (status, antwort, wart, aid))

        try:
            geht_nicht("UPDATE mat_item SET serial_no = 'AN-T1' WHERE id = ?", (t.k1,))
            # Offener Antrag reicht nicht.
            aid = neu(t.k1, "serial_no", "AN-100", "AN-T1")
            geht_nicht("UPDATE mat_item SET serial_no = 'AN-T1' WHERE id = ?", (t.k1,))
            # Nur offen einfügbar; je Artikel nur ein offener.
            geht_nicht("INSERT INTO mat_item_change (item_id, field, old_value, new_value, reason, status, created_by_name, "
                       "created_at, resolved_at, resolved_by_name) VALUES (?, 'manufactured_on', '2024-01', '2023-01', 'x', "
                       "'bestaetigt', 'x', 'x', 'x', 'x')", (t.g1,), ANTRAG_FEST)
            try:
                neu(t.k1, "serial_no", "AN-100", "AN-T2")
                raise AssertionError("zweiter offener Antrag")
            except sqlite3.IntegrityError as e:
                assert "höchstens ein offener" in str(e) or "UNIQUE" in str(e), e
            entscheiden(aid)
            # Bestätigt: nur genau dieser Wert …
            geht_nicht("UPDATE mat_item SET serial_no = 'AN-T9' WHERE id = ?", (t.k1,))
            geht_nicht("UPDATE mat_item SET serial_no = 'an-t1' WHERE id = ?", (t.k1,))
            # … und nicht zusammen mit einer ungedeckten Änderung des anderen Feldes.
            geht_nicht("UPDATE mat_item SET serial_no = 'AN-T1', manufactured_on = '2024-01' WHERE id = ?", (t.k1,))
            conn.execute("UPDATE mat_item SET serial_no = 'AN-T1' WHERE id = ?", (t.k1,))
            assert conn.execute("SELECT applied_at FROM mat_item_change WHERE id = ?", (aid,)).fetchone()[0]
            # Verbraucht: zurück geht es nicht, noch einmal anwenden auch nicht.
            geht_nicht("UPDATE mat_item SET serial_no = 'AN-100' WHERE id = ?", (t.k1,))
            geht_nicht("UPDATE mat_item_change SET applied_at = NULL WHERE id = ?", (aid,), ANTRAG_FEST)
            geht_nicht("UPDATE mat_item_change SET applied_at = 'x' WHERE id = ?", (aid,), ANTRAG_FEST)
            # Falscher alter Wert deckt nichts.
            aid2 = neu(t.k1, "manufactured_on", "2024-02", "2024-01")
            entscheiden(aid2)
            geht_nicht("UPDATE mat_item SET manufactured_on = '2024-01' WHERE id = ?", (t.k1,))
            # applied_at nicht in derselben Anweisung wie die Entscheidung, nicht an einem offenen Antrag.
            aid3 = neu(t.s1, "serial_no", "AN-S1", "AN-S5")
            geht_nicht("UPDATE mat_item_change SET applied_at = 'x' WHERE id = ?", (aid3,), ANTRAG_FEST)
            geht_nicht("UPDATE mat_item_change SET status = 'bestaetigt', resolved_at = 'x', applied_at = 'x' WHERE id = ?",
                       (aid3,), ANTRAG_FEST)
            # Inhalt fest, einmal entscheiden, nicht löschen, nicht ersetzen.
            for befehl in ("UPDATE mat_item_change SET reason = 'anders' WHERE id = ?",
                           "UPDATE mat_item_change SET new_value = 'AN-S6' WHERE id = ?",
                           "UPDATE mat_item_change SET created_by_name = 'jemand' WHERE id = ?",
                           "UPDATE mat_item_change SET group_id = 1 WHERE id = ?",
                           "DELETE FROM mat_item_change WHERE id = ?"):
                geht_nicht(befehl, (aid3,), ANTRAG_FEST)
            for befehl in ("UPDATE mat_item_change SET status = 'abgelehnt', answer = 'x' WHERE id = ?",
                           "UPDATE mat_item_change SET answer = 'anders' WHERE id = ?",
                           "UPDATE mat_item_change SET resolved_by_name = 'jemand' WHERE id = ?",
                           f"UPDATE mat_item_change SET resolved_by = {t.k['pruefer_id']} WHERE id = ?",
                           "DELETE FROM mat_item_change WHERE id = ?"):
                geht_nicht(befehl, (aid,), ANTRAG_FEST)
            geht_nicht("INSERT OR REPLACE INTO mat_item_change (id, item_id, field, old_value, new_value, reason, "
                       "created_by_name, created_at) VALUES (?, ?, 'serial_no', 'AN-T1', 'AN-T7', 'x', 'x', 'x')",
                       (aid, t.k1), ANTRAG_FEST)
            # Kontokennungen nur auf NULL.
            geht_nicht("UPDATE mat_item_change SET created_by = ? WHERE id = ?", (t.k["pruefer_id"], aid3), ANTRAG_FEST)
            conn.execute("UPDATE mat_item_change SET created_by = NULL, resolved_by = NULL WHERE id = ?", (aid,))
            # Ablehnen braucht eine Begründung (CHECK).
            try:
                entscheiden(aid3, "abgelehnt", "")
                raise AssertionError("abgelehnt ohne Begründung")
            except sqlite3.IntegrityError as e:
                assert "CHECK" in str(e), e
            # Nachtragen: seit Schritt 23 bei keiner Materialart ohne Antrag (E3); entfernen gar nicht – auch kein Antrag
            # darauf (Schritt 17).
            geht_nicht("UPDATE mat_item SET manufactured_on = '2023-10' WHERE id = ?", (t.k2,))
            geht_nicht("UPDATE mat_item SET manufactured_on = '2023-10' WHERE id = ?", (t.s1,))
            for leer in (None, "", "  "):
                geht_nicht("INSERT INTO mat_item_change (item_id, field, old_value, new_value, reason, created_by, "
                           "created_by_name, created_at) VALUES (?, 'manufactured_on', '2023-10', ?, 'x', ?, 'wart', 'x')",
                           (t.k2, leer, wart), HERST_BLEIBT)
            aid4 = neu(t.k2, "manufactured_on", None, "2023-10")
            entscheiden(aid4)
            conn.execute("UPDATE mat_item SET manufactured_on = '2023-10' WHERE id = ?", (t.k2,))
            geht_nicht("UPDATE mat_item SET manufactured_on = NULL WHERE id = ?", (t.k2,))
            # Ungeprüft: frei wie bisher.
            conn.execute("UPDATE mat_item SET serial_no = 'AN-NEU9', manufactured_on = NULL, purchased_on = '2024-01', "
                         "interval_months = 6 WHERE id = ?", (t.neu1,))
            conn.commit()
        finally:
            conn.close()
        assert (item(t.app, t.k1)["serial_no"], item(t.app, t.k2)["manufactured_on"]) == ("AN-T1", "2023-10")
    print("Trigger bestanden.")


# Herkunft: test_material_antrag.py::test_trigger_16 (Prüfung vom 21.10.2026, Befund 3).
def test_trigger_16():
    """Befund 3: An der Schnittstelle vorbei lässt sich ein geprüfter Artikel weder per INSERT OR REPLACE ersetzen (mit
    und ohne Fremdschlüssel), noch umnummerieren, löschen oder auf ein anderes Produkt umhängen; die Materialart eines
    Produkts mit geprüften Artikeln bleibt, Produkte lassen sich nicht ersetzen. Ungeprüftes und derselbe Wert gehen;
    die App arbeitet wie bisher (Bearbeiten, Löschen eines ungeprüften Artikels, Anlegen)."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        # Ein Produkt nur mit einem ungeprüften Artikel – seine Materialart sperrt erst der Dienst, nicht die Datenbank.
        r = t.mv.post("/api/material/produkte", json={"category_id": t.ids["karabiner"], "manufacturer": "Testwerk",
                                                      "model": "Sonderteil Delta", "article_no": "SD-1",
                                                      "material_kind": "metall_hardware", "interval_months": 12})
        assert r.status_code == 201, r.get_json()
        ungeprueft = r.json["produkt"]["id"]
        neuer_artikel(t.w, ungeprueft, t.lager, serial_no="AN-D1")

        def geht_nicht(conn, befehl, args, text):
            try:
                conn.execute(befehl, args)
            except sqlite3.IntegrityError as e:
                assert text in str(e), (befehl, e)
                return
            raise AssertionError(befehl)

        def zeile(conn, tabelle, kennung):
            spalten = [r[1] for r in conn.execute(f"PRAGMA table_info({tabelle})")]
            return spalten, dict(zip(spalten, conn.execute(f"SELECT * FROM {tabelle} WHERE id = ?", (kennung,)).fetchone()))

        for fk in (1, 0):
            conn = sqlite3.connect(pfad)
            conn.execute(f"PRAGMA foreign_keys = {fk}")
            try:
                spalten, alt = zeile(conn, "mat_item", t.k1)
                neu = dict(alt, serial_no="AN-REPLACE", manufactured_on="2001-01")
                for art in ("INSERT OR REPLACE", "REPLACE", "INSERT"):
                    geht_nicht(conn, f"{art} INTO mat_item ({','.join(spalten)}) VALUES ({','.join('?' * len(spalten))})",
                               [neu[s] for s in spalten], "nicht ersetzen")
                geht_nicht(conn, "UPDATE mat_item SET id = 99999 WHERE id = ?", (t.k1,), "Kennung nicht ändern")
                geht_nicht(conn, "DELETE FROM mat_item WHERE id = ?", (t.k1,), "aussondern statt löschen")
                geht_nicht(conn, "UPDATE mat_item SET product_id = ? WHERE id = ?", (t.ids["gurt"], t.k1), "Produkt eines")
                geht_nicht(conn, "UPDATE mat_item SET product_id = ? WHERE id = ?", (t.ids["hms"], t.s1), "Produkt eines")
                geht_nicht(conn, "UPDATE mat_product SET material_kind = 'metall_hardware' WHERE id = ?", (t.sonst,),
                           "Materialart")
                pspalten, palt = zeile(conn, "mat_product", t.sonst)
                geht_nicht(conn, f"INSERT OR REPLACE INTO mat_product ({','.join(pspalten)}) VALUES "
                           f"({','.join('?' * len(pspalten))})", [dict(palt, material_kind="metall_hardware")[s]
                                                                  for s in pspalten], "nicht ersetzen")
                geht_nicht(conn, "UPDATE mat_product SET id = 99999 WHERE id = ?", (t.sonst,), "Kennung nicht ändern")
                # Erlaubt: derselbe Wert, ein ungeprüfter Artikel, ein Produkt ohne geprüfte Artikel.
                conn.execute("UPDATE mat_item SET product_id = product_id, notes = 'Platzhalter' WHERE id = ?", (t.k1,))
                conn.execute("UPDATE mat_item SET product_id = ? WHERE id = ?", (t.ids["gurt"], t.neu1))
                conn.execute("UPDATE mat_product SET material_kind = 'sonstiges' WHERE id = ?", (ungeprueft,))
                conn.execute("UPDATE mat_product SET material_kind = material_kind WHERE id = ?", (t.sonst,))
            finally:
                conn.rollback()
                conn.close()
        assert (item(t.app, t.k1)["serial_no"], item(t.app, t.s1)["product_id"]) == ("AN-100", t.sonst)
        # Die App wie bisher: bearbeiten (schreibt product_id neu), Produktwechsel vor der Prüfung, löschen, anlegen.
        r = t.w.put(f"/api/material/artikel/{t.k1}", headers=H, json={"notes": "Platzhalter Bemerkung"})
        assert r.status_code == 200, r.get_json()
        r = t.w.put(f"/api/material/artikel/{t.k1}", headers=H, json={"product_id": t.ids["gurt"]})
        # Seit dem Feintuning (L2b Nr. 29): eigener Satz – das Produkt steht im Prüfprotokoll.
        assert r.status_code == 409 and "steht seit der ersten Prüfung fest" in r.json["error"], r.get_json()
        neu = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="AN-T16")["id"]
        r = t.w.put(f"/api/material/artikel/{neu}", headers=H, json={"product_id": t.sonst})
        assert r.status_code == 200 and item(t.app, neu)["product_id"] == t.sonst, r.get_json()
        assert t.w.delete(f"/api/material/artikel/{neu}", headers=H).status_code == 200
        assert not zeilen_dict(t.app, "SELECT id FROM mat_item WHERE id = ?", (neu,))
        r = t.mv.put(f"/api/material/produkte/{t.sonst}", headers=H, json={"material_kind": "metall_hardware"})
        assert r.status_code == 409 and "Materialart" in r.json["error"], r.get_json()
    print("Trigger 16 bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_trigger_23 (Wunsch vom 24.10.2026, Schritt 23).
def test_trigger_23():
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        wart = t.k["wart_id"]

        def geht_nicht(befehl, args=(), text="seit seiner ersten Prüfung fest"):
            try:
                conn.execute(befehl, args)
            except sqlite3.IntegrityError as e:
                assert text in str(e), (befehl, e)
                return
            raise AssertionError(befehl)

        def neu(iid, feld, alt, wert, gruppe=None, ts="2026-10-24T08:00:00+00:00", grund="Platzhalter"):
            return conn.execute("INSERT INTO mat_item_change (item_id, field, old_value, new_value, reason, created_by, "
                                "created_by_name, created_at, group_id) VALUES (?,?,?,?,?,?,'wart',?,?)",
                                (iid, feld, alt, wert, grund, wart, ts, gruppe)).lastrowid

        def bestaetigt(kid):
            conn.execute("UPDATE mat_item_change SET status = 'bestaetigt', resolved_by = ?, resolved_by_name = 'wart', "
                         "resolved_at = '2026-10-24T09:00:00+00:00' WHERE id = ? OR group_id = ?", (wart, kid, kid))

        try:
            for befehl in ("UPDATE mat_item SET purchased_on = '2024-06' WHERE id = ?",
                           "UPDATE mat_item SET first_use_on = '2024-06' WHERE id = ?",
                           "UPDATE mat_item SET interval_months = 6 WHERE id = ?",
                           "UPDATE mat_item SET manufactured_on = '2024-01' WHERE id = ?"):
                geht_nicht(befehl, (t.k1,))
            geht_nicht("UPDATE mat_item SET retire_by_manual = '2030-01-01', retire_by = '2030-01-01' WHERE id = ?", (t.g1,))
            geht_nicht("UPDATE mat_item SET product_id = ? WHERE id = ?", (t.ids["gurt"], t.k1), "Produkt eines Artikels")
            geht_nicht("UPDATE mat_item SET manufactured_on = '2023-10' WHERE id = ?", (t.k2,))   # kein Nachtragen (E3)
            # Erlaubt: Länge, Bemerkung, nächste Prüfung, derselbe Wert, ein abgeleitetes Lebensende.
            conn.execute("UPDATE mat_item SET notes = 'x', next_due_on = '2026-11-01', purchased_on = purchased_on, "
                         "interval_months = interval_months WHERE id = ?", (t.k1,))
            conn.execute("UPDATE mat_item SET retire_by = '2033-01-01' WHERE id = ?", (t.g1,))
            # Gruppe: Kopf nur ohne offenen Antrag am Artikel, Folgezeile nur passend zum offenen Kopf.
            kid = neu(t.k1, "purchased_on", "2024-05", "2024-06")
            geht_nicht("INSERT INTO mat_item_change (item_id, field, old_value, new_value, reason, created_by, "
                       "created_by_name, created_at) VALUES (?, 'first_use_on', NULL, '2024-06', 'x', ?, 'wart', 'x')",
                       (t.k1, wart), "höchstens ein offener Änderungsantrag")
            for falsch in ({"ts": "2026-10-24T08:00:01+00:00"}, {"grund": "anders"}):
                try:
                    neu(t.k1, "first_use_on", None, "2024-06", gruppe=kid, **falsch)
                    raise AssertionError(falsch)
                except sqlite3.IntegrityError as e:
                    assert "höchstens ein offener" in str(e), e
            try:
                neu(t.k2, "first_use_on", None, "2024-06", gruppe=kid)
                raise AssertionError("fremder Artikel")
            except sqlite3.IntegrityError as e:
                assert "höchstens ein offener" in str(e) or "CHECK" in str(e), e
            folge = neu(t.k1, "interval_months", None, "6", gruppe=kid)
            geht_nicht("UPDATE mat_item_change SET group_id = NULL WHERE id = ?", (folge,), "nur einmal entscheiden")
            # Produkt und Lebensende nie leer (CHECK).
            for feld in ("product_id", "retire_by"):
                try:
                    neu(t.g1, feld, "x", None)
                    raise AssertionError(feld)
                except sqlite3.IntegrityError as e:
                    assert "CHECK" in str(e), e
            # Kein Vier-Augen: der Antragsteller selbst bestätigt.
            bestaetigt(kid)
            # Je Zeile genau ihre Änderung: erst der Kauf (nur seine Zeile ist danach verbraucht), dann das Intervall.
            geht_nicht("UPDATE mat_item SET purchased_on = '2024-07' WHERE id = ?", (t.k1,))
            conn.execute("UPDATE mat_item SET purchased_on = '2024-06' WHERE id = ?", (t.k1,))
            assert [r[0] for r in conn.execute("SELECT applied_at IS NOT NULL FROM mat_item_change WHERE id IN (?, ?) "
                                               "ORDER BY id", (kid, folge))] == [1, 0]
            conn.execute("UPDATE mat_item SET interval_months = 6 WHERE id = ?", (t.k1,))
            assert [r[0] for r in conn.execute("SELECT applied_at IS NOT NULL FROM mat_item_change WHERE id IN (?, ?) "
                                               "ORDER BY id", (kid, folge))] == [1, 1]
            geht_nicht("UPDATE mat_item SET purchased_on = '2024-05' WHERE id = ?", (t.k1,))       # verbraucht
            # Lebensende: genau der vorgezogene Wert; Produkt: genau dieses.
            kl = neu(t.g1, "retire_by", "2033-01-01", "2031-01-01")
            bestaetigt(kl)
            geht_nicht("UPDATE mat_item SET retire_by_manual = '2031-02-01', retire_by = '2031-02-01' WHERE id = ?", (t.g1,))
            conn.execute("UPDATE mat_item SET retire_by_manual = '2031-01-01', retire_by = '2031-01-01' WHERE id = ?", (t.g1,))
            kp = neu(t.k1, "product_id", str(t.ids["hms"]), str(t.sonst))
            bestaetigt(kp)
            geht_nicht("UPDATE mat_item SET product_id = ? WHERE id = ?", (t.ids["gurt"], t.k1), "Produkt eines Artikels")
            conn.execute("UPDATE mat_item SET product_id = ? WHERE id = ?", (t.sonst, t.k1))
            assert conn.execute("SELECT applied_at FROM mat_item_change WHERE id = ?", (kp,)).fetchone()[0]
            conn.rollback()
        finally:
            conn.close()
    print("Trigger 23 bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_trigger_24 (Wunsch vom 25.10.2026, Schritt 24).
def test_trigger_24():
    """Schritt 24: retire_by_manual wird nur mit einem bestätigten Antrag leer, dessen neuer Wert das wirksame Lebensende
    derselben Anweisung ist; die Zeile ist danach angewendet. Alles andere wie Schritt 23."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = antrag_welt(tmp)
        kid = beantragen(t.w, t.g1, retire_by="2030-05-01").json["antrag"]["id"]
        assert bestaetigen(t.w, kid).status_code == 200
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        wart = t.k["wart_id"]

        def geht_nicht(befehl, args=()):
            try:
                conn.execute(befehl, args)
            except sqlite3.IntegrityError as e:
                assert "seit seiner ersten Prüfung fest" in str(e), (befehl, e)
                return
            raise AssertionError(befehl)

        try:
            leeren = "UPDATE mat_item SET retire_by_manual = NULL, retire_by = ? WHERE id = ?"
            geht_nicht(leeren, ("2034-01-01", t.g1))                      # ohne Antrag
            kz = conn.execute("INSERT INTO mat_item_change (item_id, field, old_value, new_value, reason, created_by, "
                              "created_by_name, created_at) VALUES (?, 'retire_by', '2030-05-01', '2034-01-01', "
                              "'Platzhalter', ?, 'wart', '2026-10-25T08:00:00+00:00')", (t.g1, wart)).lastrowid
            geht_nicht(leeren, ("2034-01-01", t.g1))                      # offen, nicht bestätigt
            conn.execute("UPDATE mat_item_change SET status = 'bestaetigt', resolved_by = ?, resolved_by_name = 'wart', "
                         "resolved_at = '2026-10-25T09:00:00+00:00' WHERE id = ?", (wart, kz))
            geht_nicht(leeren, ("2033-01-01", t.g1))                      # anderes wirksames Lebensende
            geht_nicht("UPDATE mat_item SET retire_by_manual = '2032-01-01', retire_by = '2032-01-01' WHERE id = ?",
                       (t.g1,))                                           # anderer von Hand gesetzter Wert
            conn.execute(leeren, ("2034-01-01", t.g1))
            assert conn.execute("SELECT applied_at FROM mat_item_change WHERE id = ?", (kz,)).fetchone()[0]
            geht_nicht("UPDATE mat_item SET retire_by_manual = '2030-05-01', retire_by = '2030-05-01' WHERE id = ?",
                       (t.g1,))                                           # verbraucht, nicht zurück
            conn.rollback()
        finally:
            conn.close()
    print("Trigger 24 bestanden.")


# --- 8. Migration --------------------------------------------------------------------------------------------------------

# Herkunft: test_material_antrag.py::test_migration_15 (Schritt 15).
def test_migration_15():
    """Frisch: Version 15 (heute die Endversion), Tabelle, alle Trigger, der Artikeltrigger in der neuen Fassung. 14 →
    Ende (Tabelle und Trigger entfernt, Trigger aus Schritt 14 wieder angelegt): Daten unverändert, Trigger ersetzt,
    wirkt; zweiter Lauf ohne Änderung. 7 → 15 an einer Kopie (wenn angegeben): Zahlen wie 7 → 14, die Tabelle leer."""
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        make_app(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        version, trigger, tabellen = _schema(pfad)
        assert version == endversion() and "mat_item_change" in tabellen, (version, tabellen)
        assert TRIGGER_NEU <= set(trigger) and "mat_item_change" in trigger["mat_item_stammdaten_fest"], trigger
        # Stand 14 nachstellen – samt den Triggern späterer Schritte, die mat_item_change lesen (Schritt 23).
        conn = sqlite3.connect(pfad)
        conn.execute("DROP TABLE mat_item_change")
        for n in TRIGGER_NEU | TRIGGER_23 | {"mat_item_produkt_fest"} | trigger_25(nur_antrag=True):
            conn.execute(f"DROP TRIGGER IF EXISTS {n}")
        for befehl in models.TRIGGER_14:
            conn.execute(befehl)
        conn.execute("UPDATE mat_meta SET wert = '14' WHERE schluessel = 'schema_version'")
        conn.commit()
        conn.close()
        assert "mat_item_change" not in _schema(pfad)[1]["mat_item_stammdaten_fest"]
        vorher = _zahlen(pfad)
        make_app(tmp)
        version, trigger, tabellen = _schema(pfad)
        assert version == endversion() and TRIGGER_NEU <= set(trigger), (version, trigger)
        assert "mat_item_change" in trigger["mat_item_stammdaten_fest"]
        nachher = _zahlen(pfad)
        assert nachher.pop("mat_item_change") == 0 and nachher == vorher
        conn = sqlite3.connect(pfad)
        assert models.migrieren(conn) == models.SCHEMA_VERSION >= 15
        conn.execute("BEGIN")
        n = conn.total_changes
        spalten_vor_37(conn)                       # Schritt 26 liest die Set-Spalten, die Schritt 37 entfernt hat
        models._schritt_15(conn)
        models._schritt_16(conn)
        models._schritt_17(conn)
        models._schritt_23(conn)                   # ersetzt die Artikeltrigger wieder durch die Fassung aus 23
        models._schritt_24(conn)                   # und die zwei des Lebensendes durch die aus 24
        models._schritt_25(conn)                   # und die Antragstrigger durch die aus 25 (Seriennummern der Bestandteile)
        models._schritt_26(conn)                   # und die Stücklisten-Trigger durch die aus 26 (nur Text)
        assert conn.total_changes == n
        models._schritt_37(conn)                   # und räumt Spalten und die Wächter aus 26 wieder ab
        assert _schema_in(conn) == trigger
        conn.rollback()
        conn.close()
    if KOPIE_STAND_7 and os.path.exists(KOPIE_STAND_7):
        with tempfile.TemporaryDirectory() as tmp14, tempfile.TemporaryDirectory() as tmp15:
            for d in (tmp14, tmp15):
                shutil.copyfile(KOPIE_STAND_7, os.path.join(d, "stroemis.db"))
            bis_schritt(14)(make_app, tmp14)
            make_app(tmp15)
            v14, t14, _ = _schema(os.path.join(tmp14, "stroemis.db"))
            v15, t15, tab15 = _schema(os.path.join(tmp15, "stroemis.db"))
            assert v14 == "14" and v15 == endversion() and TRIGGER_NEU | TRIGGER_16 | TRIGGER_17 | TRIGGER_23 <= set(t15)
            z14, z15 = _zahlen(os.path.join(tmp14, "stroemis.db")), _zahlen(os.path.join(tmp15, "stroemis.db"))
            assert z15.pop("mat_item_change") == 0, (z14, z15)
            # Auf den echten Daten: ein geprüfter Artikel bleibt fest.
            conn = sqlite3.connect(os.path.join(tmp15, "stroemis.db"))
            try:
                geprueft = conn.execute("SELECT item_id FROM mat_inspection WHERE completed_at IS NOT NULL LIMIT 1").fetchone()
                if geprueft:
                    try:
                        conn.execute("UPDATE mat_item SET serial_no = serial_no || '-x' WHERE id = ?", geprueft)
                        raise AssertionError("Trigger fehlt")
                    except sqlite3.IntegrityError:
                        pass
            finally:
                conn.close()
        print("Migration 7 → Ende aus der Kopie bestanden.")
    else:
        print("Migration 7 → 15 übersprungen (MATERIAL_KOPIE_STAND_7 nicht gesetzt).")
    print("Migration 15 bestanden.")


# Herkunft: test_material_antrag.py::test_migration_16 (Prüfung vom 21.10.2026, Befund 3, Schritt 16).
def test_migration_16():
    """Schritt 16: frisch Version 16 mit allen Triggern; 15 → 16 (neue Trigger entfernt, mat_item_stammdaten_fest in der
    Fassung aus 15): Daten unverändert, Trigger da und ersetzt, zweiter Lauf ohne Änderung. 7 → 16 an einer Kopie (wenn angegeben): Zahlen wie 7 → 15, Trigger greifen an einem
    geprüften Artikel der Kopie."""
    from app.material import models
    bis16 = bis_schritt(16)                       # seit Schritt 17 läuft eine frische Datenbank weiter – hier bis 16
    with tempfile.TemporaryDirectory() as tmp:
        bis16(make_app, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        version, trigger, _ = _schema(pfad)
        assert version == "16" and TRIGGER_16 <= set(trigger), (version, trigger)
        assert "c.old_value IS NOT NULL" in trigger["mat_item_stammdaten_fest"]
        conn = sqlite3.connect(pfad)
        for n in TRIGGER_16 | {"mat_item_stammdaten_fest"}:
            conn.execute(f"DROP TRIGGER {n}")
        conn.execute(models.TRIGGER_15_ARTIKEL[0])          # die Fassung aus Schritt 15
        conn.execute("UPDATE mat_meta SET wert = '15' WHERE schluessel = 'schema_version'")
        conn.commit()
        conn.close()
        vorher = _zahlen(pfad)
        bis16(make_app, tmp)
        version, trigger2, _ = _schema(pfad)
        assert version == "16" and trigger2 == trigger and _zahlen(pfad) == vorher
        conn = sqlite3.connect(pfad)
        assert bis16(models.migrieren, conn) == 16
        conn.execute("BEGIN")
        n = conn.total_changes
        models._schritt_16(conn)
        assert conn.total_changes == n and _schema_in(conn) == trigger
        conn.rollback()
        conn.close()
    if KOPIE_STAND_7 and os.path.exists(KOPIE_STAND_7):
        with tempfile.TemporaryDirectory() as tmp15, tempfile.TemporaryDirectory() as tmp16:
            for d in (tmp15, tmp16):
                shutil.copyfile(KOPIE_STAND_7, os.path.join(d, "stroemis.db"))
            bis_schritt(15)(make_app, tmp15)
            bis16(make_app, tmp16)
            v15, t15, _ = _schema(os.path.join(tmp15, "stroemis.db"))
            v16, t16, _ = _schema(os.path.join(tmp16, "stroemis.db"))
            assert (v15, v16) == ("15", "16") and set(t16) == set(t15) | TRIGGER_16, (v15, v16)
            assert _zahlen(os.path.join(tmp15, "stroemis.db")) == _zahlen(os.path.join(tmp16, "stroemis.db"))
            conn = sqlite3.connect(os.path.join(tmp16, "stroemis.db"))
            conn.execute("PRAGMA foreign_keys = 0")
            try:
                geprueft = conn.execute("SELECT item_id FROM mat_inspection WHERE completed_at IS NOT NULL LIMIT 1").fetchone()
                if geprueft:
                    for befehl in ("DELETE FROM mat_item WHERE id = ?", "UPDATE mat_item SET id = -5 WHERE id = ?",
                                   "UPDATE mat_item SET product_id = -5 WHERE id = ?"):
                        try:
                            conn.execute(befehl, geprueft)
                            raise AssertionError(f"Trigger fehlt: {befehl}")
                        except sqlite3.IntegrityError:
                            pass
            finally:
                conn.rollback()
                conn.close()
        print("Migration 7 → 16 aus der Kopie bestanden.")
    else:
        print("Migration 7 → 16 übersprungen (MATERIAL_KOPIE_STAND_7 nicht gesetzt).")
    print("Migration 16 bestanden.")


# Herkunft: test_material_antrag.py::test_migration_17 (Entscheidungen vom 21.10.2026 zur Prüfung, Schritt 17).
def test_migration_17():
    """Schritt 17: frisch (heute die Endversion), CHECK mit „zurückgezogen“, alle Trigger. 16 → Ende an einem Stand 16 mit
    Anträgen (_altbestand_16): alle Zeilen und Kennungen gleich, AUTOINCREMENT-Stand gleich (die nächste Kennung liegt
    darüber), Zahlen aller Tabellen gleich, Trigger = Stand 16 + die der späteren Schritte, mat_item_stammdaten_fest
    ersetzt; zweiter Lauf ohne Änderung. Danach: der alte offene Antrag aufs Entfernen lässt sich nicht bestätigen
    (Dienst 409, Trigger), nur ablehnen oder zurückziehen; der offene auf die Herstellernummer wird bestätigt. 7 → Ende an
    einer Kopie (wenn angegeben): Tabelle leer und umgebaut, Trigger greifen."""
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        make_app(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        version, trigger, _ = _schema(pfad)
        assert version == endversion() and TRIGGER_17 | TRIGGER_NEU | TRIGGER_16 | TRIGGER_23 <= set(trigger), trigger
        assert "'zurueckgezogen'" in _tabelle_sql(pfad)
        assert "NEW.manufactured_on IS NOT OLD.manufactured_on AND NEW.manufactured_on IS NULL" in trigger["mat_item_stammdaten_fest"]
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = _altbestand_16(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        v16, t16, _ = _schema(pfad)
        assert v16 == "16" and "'zurueckgezogen'" not in _tabelle_sql(pfad)
        alt = zeilen_dict(t.app, "SELECT * FROM mat_item_change ORDER BY id")
        seq = zeilen_dict(t.app, "SELECT seq FROM sqlite_sequence WHERE name = 'mat_item_change'")
        vorher = _zahlen(pfad)
        make_app(tmp)
        v17, t17, _ = _schema(pfad)
        # Schritt 18: keine Trigger; 19: die zwei des Mailfehler-Protokolls; 21: die der Sets; 23: die Gruppe; 25: die der
        # Seriennummern der Bestandteile.
        # 26: die Wächter des Rückbaus statt der entfallenen Set-Trigger; 30: Kennungen und Kontoverweise; 31: Lebensläufe;
        # 35: Prüfformular übernehmen; 36: dessen Nachbesserung (DEMO über die Kategorie, Verweis oder eigenes Formular);
        # 37: ohne die Wächter mat_item_kein_teil* (mit der Spalte parent_item_id entfernt); 38: Formular-Pool (Teilbaum,
        # Zähler), ohne die aus 35/36; 39: Untergruppe der Befundzeilen; 41: Nutzung; 42: Entwurfsspalten der Prüfung.
        neu_26, weg_26 = trigger_26()
        erwartet = ((set(t16) | TRIGGER_17 | TRIGGER_19 | trigger_21() | TRIGGER_23 | trigger_25() | neu_26 | trigger_27()
                     | trigger_30() | trigger_31() | trigger_32() | trigger_35() | trigger_36() | trigger_38()[0] | trigger_39() | trigger_41() | trigger_42()) - weg_26
                    - objekte_weg_37() - trigger_38()[1])
        assert v17 == endversion() and set(t17) == erwartet, set(t17) ^ erwartet
        assert t17["mat_item_stammdaten_fest"] != t16["mat_item_stammdaten_fest"]
        assert t17["mat_item_antrag_angewendet"] != t16["mat_item_antrag_angewendet"]          # seit Schritt 23 alle Felder
        assert "'zurueckgezogen'" in _tabelle_sql(pfad) and "'purchased_on'" in _tabelle_sql(pfad)
        # Seit Schritt 25 dazu component_id, stueck und component_label (leer) – die alten Spalten unverändert.
        assert [{k: r[k] for k in alt[0]} for r in zeilen_dict(t.app, "SELECT * FROM mat_item_change ORDER BY id")] == alt \
            and len(alt) == 3
        assert zeilen_dict(t.app, "SELECT seq FROM sqlite_sequence WHERE name = 'mat_item_change'") == seq
        # Schritt 19 legt mat_mail_fehler (leer) an, Schritt 38 den Zähler katalog_stand in mat_meta, Schritt 41 den Merker
        # lebensdauer_nachgerechnet – sonst keine Zeile anders.
        n = _zahlen(pfad)
        assert n == dict(vorher, mat_mail_fehler=0, mat_meta=vorher["mat_meta"] + 2), {x: (vorher.get(x), n.get(x)) for x in set(n) | set(vorher)
                                                      if vorher.get(x) != n.get(x)}
        indizes = {r["name"] for r in zeilen_dict(t.app, "SELECT name FROM sqlite_master WHERE type = 'index' "
                                                    "AND tbl_name = 'mat_item_change' AND sql IS NOT NULL")}
        assert indizes == {"ux_mat_item_change_offen", "idx_mat_item_change_item", "idx_mat_item_change_status",
                           "idx_mat_item_change_antragsteller", "idx_mat_item_change_entscheider",
                           "idx_mat_item_change_gruppe"}, indizes
        conn = sqlite3.connect(pfad)
        assert models.migrieren(conn) == models.SCHEMA_VERSION
        conn.execute("BEGIN")
        n = conn.total_changes
        spalten_vor_37(conn)                       # Schritt 26 liest die Set-Spalten, die Schritt 37 entfernt hat
        models._schritt_17(conn)
        models._schritt_23(conn)
        models._schritt_24(conn)
        models._schritt_25(conn)
        models._schritt_26(conn)
        assert conn.total_changes == n
        models._schritt_37(conn)
        assert _schema_in(conn) == t17
        conn.rollback()
        # Der alte offene Antrag aufs Entfernen: auch an der Schnittstelle vorbei nicht zu bestätigen.
        try:
            conn.execute("UPDATE mat_item_change SET status = 'bestaetigt', resolved_by_name = 'x', resolved_at = 'x' "
                         "WHERE id = ?", (t.a_offen,))
            raise AssertionError("Entfernen bestätigt")
        except sqlite3.IntegrityError as e:
            assert HERST_BLEIBT in str(e), e
        finally:
            conn.rollback()
            conn.close()
        lst = {x["id"]: x for x in t.w.get("/api/material/antraege").json["antraege"]}
        assert (lst[t.a_offen]["entfernen"], lst[t.a_offen]["aenderungen"][0]["neu"], lst[t.a_sn]["entfernen"]) == (
            True, None, False)
        r = bestaetigen(t.w, t.a_offen)
        assert r.status_code == 409 and "nur noch ablehnen" in r.json["error"], r.get_json()
        assert item(t.app, t.k3)["manufactured_on"] == "2023-05"
        assert zurueckziehen(t.w, t.a_offen).status_code == 200
        assert bestaetigen(t.w, t.a_sn).status_code == 200 and item(t.app, t.k2)["serial_no"] == "HN-ALT"
        neu = beantragen(t.p, t.k3, serial_no="AN-301").json["antrag"]["id"]
        assert neu > max(x["id"] for x in alt)
    if KOPIE_STAND_7 and os.path.exists(KOPIE_STAND_7):
        with tempfile.TemporaryDirectory() as tmp17:
            shutil.copyfile(KOPIE_STAND_7, os.path.join(tmp17, "stroemis.db"))
            make_app(tmp17)
            v17, t17, _ = _schema(os.path.join(tmp17, "stroemis.db"))
            assert v17 == endversion() and TRIGGER_17 | TRIGGER_23 <= set(t17), v17
            assert _zahlen(os.path.join(tmp17, "stroemis.db"))["mat_item_change"] == 0
            assert "'zurueckgezogen'" in _tabelle_sql(os.path.join(tmp17, "stroemis.db"))
            conn = sqlite3.connect(os.path.join(tmp17, "stroemis.db"))
            try:
                geprueft = conn.execute("SELECT i.id FROM mat_item i JOIN mat_inspection x ON x.item_id = i.id "
                                        "WHERE x.completed_at IS NOT NULL AND i.manufactured_on IS NOT NULL LIMIT 1").fetchone()
                if geprueft:
                    try:
                        conn.execute("UPDATE mat_item SET manufactured_on = NULL WHERE id = ?", geprueft)
                        raise AssertionError("Trigger fehlt")
                    except sqlite3.IntegrityError:
                        pass
            finally:
                conn.rollback()
                conn.close()
        print("Migration 7 → Ende aus der Kopie bestanden.")
    else:
        print("Migration 7 → 17 übersprungen (MATERIAL_KOPIE_STAND_7 nicht gesetzt).")
    print("Migration 17 bestanden.")


# Herkunft: test_material_antrag.py::test_nachtragen_nach_entfernen (Prüfung vom 21.10.2026, Befund 5; E3 vom 24.10.2026).
def test_nachtragen_nach_entfernen():
    """Befund 5, entschieden am 21.10.2026; seit dem 24.10.2026 (E3) für alle: Ein leeres Herstelldatum trägt nach der
    ersten Prüfung niemand direkt nach – auch die Altfälle (Stand 16, _altbestand_16: per Antrag entfernt) nicht; PUT 409,
    ein Antrag auf einen neuen Wert geht und wird bestätigt. Der Trigger hält dasselbe an der Schnittstelle vorbei; ein
    Artikel ohne je ein Herstelldatum ebenso."""
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = _altbestand_16(tmp)
        make_app(tmp)                                                  # 16 → Ende
        assert item(t.app, t.k1)["manufactured_on"] is None
        a = artikel_lesen(t.w, t.k1)
        assert a["stammdaten_fest"] and "herstellung_nachtragbar" not in a
        for iid in (t.k1, t.k2):
            r = t.w.put(f"/api/material/artikel/{iid}", headers=H, json={"manufactured_on": "2010-01"})
            assert r.status_code == 409 and r.json["error"] == FEST, r.get_json()
            assert item(t.app, iid)["manufactured_on"] is None
        # An der Schnittstelle vorbei: ebenso abgewiesen.
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            for iid in (t.k1, t.k2):
                try:
                    conn.execute("UPDATE mat_item SET manufactured_on = '2010-01' WHERE id = ?", (iid,))
                    raise AssertionError("Trigger lässt Nachtragen zu")
                except sqlite3.IntegrityError as e:
                    assert "seit seiner ersten Prüfung fest" in str(e), e
        finally:
            conn.rollback()
            conn.close()
        # Per Antrag geht es.
        r = beantragen(t.w, t.k1, manufactured_on="2023-06", begruendung="Platzhalter Etikett gefunden")
        assert r.status_code == 201, r.get_json()
        assert bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        assert item(t.app, t.k1)["manufactured_on"] == "2023-06"
    print("Nachtragen nach Entfernen bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_migration_23 (Wunsch vom 24.10.2026, Schritt 23).
def test_migration_23():
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        make_app(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        version, trigger, _ = _schema(pfad)
        assert version == endversion(), version
        assert set(models.ANTRAG_TRIGGER_23) <= set(trigger) and "mat_item_change_gruppe" in trigger
        assert "'purchased_on'" in _tabelle_sql(pfad) and "group_id" in _tabelle_sql(pfad)
        assert "retire_by_manual" in trigger["mat_item_stammdaten_fest"]
        assert "mat_item_change" in trigger["mat_item_produkt_fest"]
        assert not any("vier" in n for n in trigger), trigger
        # Schritt 15 bleibt, wie er ausgeliefert wurde.
        assert models.ANTRAGSFELDER_15 == ("serial_no", "manufactured_on")
        assert "('serial_no', 'manufactured_on')" in models.SCHRITT_15[0]
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = _altbestand_22(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        alt = zeilen_dict(t.app, "SELECT * FROM mat_item_change ORDER BY id")
        vorher = _zahlen(pfad)
        v22, t22, _ = _schema(pfad)
        assert v22 == "22" and "'purchased_on'" not in _tabelle_sql(pfad)
        make_app(tmp)
        v23, t23, _ = _schema(pfad)
        # Seit Schritt 25 dazu dessen Trigger (Seriennummern der Bestandteile), seit Schritt 26 die Wächter des Rückbaus
        # der Set-Funktion statt der entfallenen Set-Trigger, seit Schritt 30 dessen Trigger (Kennungen, Kontoverweise),
        # seit Schritt 31 die des Lebenslauf-Verzeichnisses, seit Schritt 32 die gegen REPLACE ohne recursive_triggers,
        # seit Schritt 35 die der Prüfformular-Übernahme, seit Schritt 36 die ihrer Nachbesserung; Schritt 37 nimmt die
        # beiden Wächter mat_item_kein_teil* wieder weg; Schritt 38 bringt die des Formular-Pools und nimmt die aus 35/36;
        # Schritt 39 bringt mat_result_untergruppe.
        neu_26 = {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in models.TRIGGER_26}
        erwartet = ((set(t22) | {"mat_item_change_gruppe"} | trigger_25() | neu_26 | trigger_27() | trigger_30()
                     | trigger_31() | trigger_32() | trigger_35() | trigger_36() | trigger_38()[0] | trigger_39() | trigger_41() | trigger_42())
                    - set(models.TRIGGER_WEG_26) - objekte_weg_37() - trigger_38()[1])
        assert v23 == endversion() and set(t23) == erwartet, set(t23) ^ erwartet
        for n in ("mat_item_stammdaten_fest", "mat_item_produkt_fest", "mat_item_antrag_angewendet",
                  "mat_item_change_inhalt"):
            assert t23[n] != t22[n], n
        # Seit Schritt 25 dazu component_id, stueck und component_label (leer) – die alten Spalten unverändert.
        assert [{k: r[k] for k in alt[0]} for r in zeilen_dict(t.app, "SELECT * FROM mat_item_change ORDER BY id")] == alt \
            and len(alt) == 3
        assert all(x["group_id"] is None for x in alt)
        assert zeilen_dict(t.app, "SELECT seq FROM sqlite_sequence WHERE name = 'mat_item_change'")[0]["seq"] == 40
        # Schritt 38: katalog_stand, Schritt 41: der Merker lebensdauer_nachgerechnet
        assert _zahlen(pfad) == dict(vorher, mat_meta=vorher["mat_meta"] + 2)
        indizes = {r["name"] for r in zeilen_dict(t.app, "SELECT name FROM sqlite_master WHERE type = 'index' "
                                                    "AND tbl_name = 'mat_item_change' AND sql IS NOT NULL")}
        assert "idx_mat_item_change_gruppe" in indizes and "ux_mat_item_change_offen" in indizes, indizes
        # Zweiter Lauf: nichts.
        conn = sqlite3.connect(pfad)
        conn.execute("BEGIN")
        n = conn.total_changes
        spalten_vor_37(conn)                       # Schritt 26 liest die Set-Spalten, die Schritt 37 entfernt hat
        models._schritt_23(conn)
        models._schritt_24(conn)                   # seit Schritt 24 die Artikeltrigger in seiner Fassung
        models._schritt_25(conn)                   # seit Schritt 25 die Antragstrigger in seiner Fassung
        models._schritt_26(conn)                   # seit Schritt 26 die Stücklisten-Trigger in seiner Fassung
        assert conn.total_changes == n
        models._schritt_37(conn)                   # seit Schritt 37 ohne Set-Spalten und Wächter mat_item_kein_teil*
        assert _schema_in(conn) == t23
        conn.rollback()
        conn.close()
        # Altanträge: zwei Einzelanträge am selben Artikel, beide sichtbar und entscheidbar (Materialwart, E5/E6).
        d = liste(t.w)
        assert [x["id"] for x in d["antraege"]] == [t.a_sn, t.a_hd] and d["zu_entscheiden"] == 2, d
        assert liste(t.mv)["antraege"] == []                    # die Material-Verwaltung ohne Verwalterfreigabe nicht
        assert bestaetigen(t.w, t.a_sn).status_code == 200 and item(t.app, t.k1)["serial_no"] == "AN-ALT"
        assert ablehnen(t.w, t.a_hd, antwort="Platzhalter").status_code == 200
        # Neue Kennungen liegen über der Folge.
        neu = beantragen(t.w, t.k1, purchased_on="2024-06").json["antrag"]["id"]
        assert neu == 41, neu
    print("Migration 22 → 23 bestanden.")


# Herkunft: test_material_antrag_zustaendig.py::test_migration_24 (Wunsch vom 25.10.2026, Schritt 24).
def test_migration_24():
    """23 → 24: nur die zwei Artikeltrigger ändern sich (gleiche Namen), keine Tabelle, keine Zeile; zweiter Lauf
    nichts; ein frischer Stand 24 hat dieselben Trigger. Seit Schritt 25 läuft die Migration dafür nur bis 24
    (bis_schritt); 24 → 25 prüft test_material_bestandteile.test_migration_25."""
    from app.material import models
    with tempfile.TemporaryDirectory() as frisch:
        bis_schritt(24)(make_app, frisch)
        v, t_frisch, _ = _schema(os.path.join(frisch, "stroemis.db"))
        assert v == "24" and int(endversion()) >= 25, v
    with antrag_post(), tempfile.TemporaryDirectory() as tmp:
        t = bis_schritt(23)(antrag_aufbau, tmp)
        kid = beantragen(t.w, t.g1, retire_by="2030-05-01").json["antrag"]["id"]
        pfad = os.path.join(tmp, "stroemis.db")
        alt = zeilen_dict(t.app, "SELECT * FROM mat_item_change ORDER BY id")
        vorher = _zahlen(pfad)
        v23, t23, _ = _schema(pfad)
        assert v23 == "23", v23
        bis_schritt(24)(make_app, tmp)
        v24, t24, _ = _schema(pfad)
        assert v24 == "24" and set(t24) == set(t23), set(t24) ^ set(t23)
        assert {n for n in t24 if t24[n] != t23[n]} == {"mat_item_stammdaten_fest", "mat_item_antrag_angewendet"}
        assert t24 == t_frisch
        assert zeilen_dict(t.app, "SELECT * FROM mat_item_change ORDER BY id") == alt and _zahlen(pfad) == vorher
        conn = sqlite3.connect(pfad)
        conn.execute("BEGIN")
        n = conn.total_changes
        models._schritt_24(conn)
        assert conn.total_changes == n and _schema_in(conn) == t24
        conn.rollback()
        conn.close()
        # Der offene Antrag aus Stand 23 wirkt nach dem Umstieg wie zuvor.
        assert bestaetigen(t.w, kid).status_code == 200 and item(t.app, t.g1)["retire_by_manual"] == "2030-05-01"
    print("Migration 23 → 24 bestanden.")


# Herkunft: test_material_bestandteile.py::test_migration_25 (Wunsch vom 25.10.2026, Schritt 25).
def test_migration_25():
    """Frisch: Tabelle, Spalten, Trigger. 24 → Ende an einer Datenbank mit Bestand (Artikel, Prüfung,
    Änderungsanträge): keine Zeile ändert sich, die Kennungen und der AUTOINCREMENT-Stand der Anträge bleiben, das Schema
    gleicht dem frischen; zweiter Lauf und Schritt 25 für sich ändern nichts."""
    from app.material import models
    with tempfile.TemporaryDirectory() as frisch:
        make_app(frisch)
        schema_frisch = schema_objekte(os.path.join(frisch, "stroemis.db"))
    assert ("table", "mat_item_component_serial") in schema_frisch
    for name in ("mat_component_neu", "mat_component_aendern", "mat_result_bestandteil", "mat_teilnummer_position",
                 "mat_teilnummer_neu", "mat_teilnummer_aendern", "mat_teilnummer_loeschen", "mat_teilnummer_antrag_neu"):
        assert ("trigger", name) in schema_frisch, name
    assert "'component_serial'" in schema_frisch[("table", "mat_item_change")]
    assert "COALESCE(component_id, 0)" in schema_frisch[("index", "ux_mat_item_change_offen")]
    # Schritt 23 bleibt, wie er ausgeliefert wurde.
    assert "'component_serial'" not in models.ANTRAG_TABELLE_23 and "component_id" not in models.ANTRAG_TABELLE_23

    with tempfile.TemporaryDirectory() as tmp, antrag_post():
        def bestand(tmp):
            t = antrag_aufbau(tmp)
            kid = ok(beantragen(t.w, t.k1, serial_no="AN-101"), 201)["antrag"]["id"]
            return t, kid
        t, kid = bis_schritt(24)(bestand, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "24"
        # bis_schritt hat Tabelle und Spalten aus Schritt 25 vorab angelegt (die Dienste lesen sie) – für den echten
        # Stand 24 wieder weg.
        conn.execute("DROP TABLE mat_item_component_serial")
        for spalte in ("component_serials", "component_id"):
            conn.execute(f"ALTER TABLE mat_inspection_result DROP COLUMN {spalte}")
        # Ebenso die Spalten aus Schritt 39 (Untergruppe) – sonst stünden sie vor denen aus Schritt 25.
        for tabelle, spalte, _art in models.SPALTEN_39:
            conn.execute(f"ALTER TABLE {tabelle} DROP COLUMN {spalte}")
        conn.commit()
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_item_component_serial'").fetchone()
        tabellen = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'mat_%' "
                                               "AND name NOT LIKE '%fts%' AND name <> 'mat_meta' ORDER BY name")]
        # Die Kopie der Stückliste je Set entfällt mit Schritt 26 (hier leer).
        vorher = {n: (models._spalten(conn, n), conn.execute(f"SELECT * FROM {n} ORDER BY rowid").fetchall())
                  for n in tabellen if n != "mat_item_set_slot"}
        seq = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'mat_item_change'").fetchone()[0]
        conn.close()
        app = make_app(tmp)
        assert zeilen_dict(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        conn = roh(app)
        try:
            # Je Spalte, die es noch gibt (Schritt 37 entfernt u. a. mat_checklist_item.is_critical).
            for n, (spalten, alt) in vorher.items():
                bleibt = [i for i, s in enumerate(spalten) if s in models._spalten(conn, n)]
                liste = ", ".join(spalten[i] for i in bleibt)
                assert conn.execute(f"SELECT {liste} FROM {n} ORDER BY rowid").fetchall() == \
                    [tuple(r[i] for i in bleibt) for r in alt], n
            assert conn.execute("SELECT component_id, stueck, component_label FROM mat_item_change").fetchall() == \
                [(None, None, "")] * len(vorher["mat_item_change"][1])
            assert conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'mat_item_change'").fetchone()[0] == seq
            assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
            assert schema_objekte(pfad) == schema_frisch, {k: (schema_objekte(pfad).get(k), schema_frisch.get(k))
                                                    for k in set(schema_objekte(pfad)) | set(schema_frisch)
                                                    if schema_objekte(pfad).get(k) != schema_frisch.get(k)}
            assert models.migrieren(conn) == models.SCHEMA_VERSION
            conn.execute("BEGIN")
            n = conn.total_changes
            models._schritt_25(conn)
            assert conn.total_changes == n
            conn.rollback()
            assert schema_objekte(pfad) == schema_frisch
        finally:
            conn.close()
        # Der offene Antrag aus Stand 24 lässt sich weiter bestätigen.
        ok(bestaetigen(t.w, kid))
        assert zeilen_dict(app, "SELECT serial_no FROM mat_item WHERE id = ?", (t.k1,))[0]["serial_no"] == "AN-101"
    print("Migration 24 → 25 bestanden.")


# Herkunft: test_material_a4_n5.py::test_schritt_29 (Wunsch N5 vom 25.10.2026, Schritt 29).
def test_migration_29():
    with tempfile.TemporaryDirectory() as frisch:
        make_app(frisch)
        schema_frisch = schema_objekte(os.path.join(frisch, "stroemis.db"))
    assert ("table", "mat_antrag_ohne_verwalter") in schema_frisch
    with tempfile.TemporaryDirectory() as tmp:
        bis_schritt(28)(make_app, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_antrag_ohne_verwalter'").fetchone()
        conn.close()
        app = make_app(tmp)
        assert zeilen_dict(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        schema = schema_objekte(pfad)
        assert schema == schema_frisch, schema_unterschied(schema, schema_frisch)
        from app.material import models
        conn = sqlite3.connect(pfad)
        n = conn.total_changes
        for sql in models.SCHRITT_29:
            conn.execute(sql)
        assert conn.total_changes == n
        conn.close()
    print("Schritt 29 bestanden.")


if __name__ == "__main__":
    test_rechte()
    test_zustaendig()
    test_ohne_zustaendige()
    test_vor_der_ersten_pruefung()
    test_eingaben()
    test_entscheiden()
    test_sammelantrag()
    test_zurueckziehen()
    test_bescheid_nur_mit_recht()
    test_nachtragen()
    test_bearbeiten()
    test_herstellung_nicht_entfernen()
    test_felder()
    test_lebensende_nach_hinten()
    test_intervall_obergrenze_nur_bei_aenderung()
    test_produkt_und_lebensende_klartext()
    test_systemnummer()
    test_systemnummer_eindeutig()
    test_mails()
    test_n5_ausloeser_und_einmaligkeit()
    test_n5_wettlauf()
    test_n5_verschieben()
    test_n5_antrag_ohne_zustaendige_einmal()
    test_artikel_und_zahlen()
    test_seiten()
    test_loeschdialog_zaehler_begruendung()
    test_loeschkonzept()
    test_leser_ohne_inhalt()
    test_faelligkeit_ohne_namen_fuer_leser()
    test_produktaenderung_am_artikel()
    test_produktwechsel_journal_lebenslauf()
    test_beschriftungen()
    test_rueckruf_hinweis()
    test_systemnummer_rueckruf_und_vormals()
    test_sammelprotokoll_vormals()
    test_trigger()
    test_trigger_16()
    test_trigger_23()
    test_trigger_24()
    test_migration_15()
    test_migration_16()
    test_migration_17()
    test_nachtragen_nach_entfernen()
    test_migration_23()
    test_migration_24()
    test_migration_25()
    test_migration_29()
