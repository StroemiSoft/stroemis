"""Lebensdauer und Aussonderung (app/material/services/lebensdauer.py, loeschung.py, routes_lebensdauer.py):
python tests/test_mat_lebensdauer.py  oder  pytest tests/test_mat_lebensdauer.py

Funktion „lebensdauer“ des Plans „Tests der Materialablage nach Funktion umbauen“. Jede Prüfung eines Artikels mit
Herstellerlebensdauer (textil und „sonstiges“ mit Lebensdauer) nennt die Nutzung seit der letzten Prüfung; die reine
Rechnung (lebensdauer.rechnen) setzt daraus retire_by = min(Nutzung, Herstellergrenze, von Hand vorgezogen). Ist das
Lebensende erreicht, ist „einsatzbereit“ gesperrt; der Prüfer empfiehlt die Aussonderung („aussondern empfohlen“ sperrt
nur), der Materialwart sondert aus – mit Datum in Grenzen und eigenem Aussonderungsprotokoll. Prüfnachweise bleiben
unbefristet, auch wenn ein Konto, ein Ordner oder ein Artikel gelöscht werden soll (Löschkonzept, loeschung.py).

Bis Dezember 2026 standen diese Prüfungen in test_material_lebensdauer.py (Schritt 41, Konzept vom 30.11.2026),
test_material_aussondern.py (Schritt 28, Wunsch vom 25.10.2026), test_material_aussonderung_datum.py (C2 in Phase 4),
test_material_a4_n5.py (A4), test_material_zuordnung.py (Löschkonzept, Prüfnachweise) und test_material.py
(Sperre und Aussonderung, Aussonderungsprotokoll, Punkte 4–6 der Review-Befunde); die Herkunft steht an jedem Test. Was
diese Dateien als Quelltext von material.js und material.css prüften (Lebensdauerfeld, Nutzung im Prüfformular, Seite
„Lebensdauer nach Nutzung“, Startklasse im Ordnerdialog, Filter „Lebensende in 12 Monaten“ und „Aussonderung empfohlen“,
Hinweis auf der Übersicht, Marke, Banner, Aussonderdialog, Ergebnisse der Prüfung, Sätze über den Knopfzeilen), steht
als Ablauf in test_mat_pruefung_browser.py (Abschnitt „Lebensdauer und Aussonderung“); die Beschriftungen der neuen
Journalfelder in test_regeln_quelltext.py.

Die Welten werden je Prozess einmal gebaut und je Test kopiert (mat_welt.lebensdauer_welt, psa_welt, nordsued_welt,
loeschkonzept_welt); die Migrationstests bauen ihre eigene. Mails gehen nie hinaus (post_mangel, post_der_meldungen).
Die Hilfen stehen in mat_welt.py; die Körper rufen einige unter ihren alten Kurznamen (Import mit „as“): ok, entwurf,
messwert, artikel, ordner_neu, _r, _pdf_text, _schema, _unterschied, melden, pruefung.

  1. Die reine Rechnung.
  2. Prüfformular: Nutzung, Vorschau, Sperre „einsatzbereit“, von Hand vorgezogen, Vorgabe der Startklasse.
  3. Nachziehen bei Änderungen, Wertetabelle und Rechte, Listen und Filter.
  4. Sperre und Aussonderung: Empfehlung, Bedingungen des Materialwarts, Datum, Protokoll, Zahl und Filter (A4).
  5. Löschkonzept: Konto löschen, Prüfnachweise und Dokumente im Protokoll bleiben.
  6. Migration: Schritt 41 (Lebensdauer) und Schritt 28 (aussondern empfohlen).
Alle Namen, Nummern und Daten sind Platzhalter – die Jahre der Klassen sind die Startwerte der Wertetabelle aus dem
Konzept."""
import io
import json
import os
import random
import sqlite3
import sys
import tempfile
from datetime import date, timedelta

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from mat_welt import (API, KONTOSPALTEN, PDF, H, _flach, _heute, abschluss, aussondern, bis_schritt,  # noqa: E402
                      datei_summe, endversion, festschreiben, freigeben, geprueft, gliederung, item, jpeg, katalog_grund,
                      lebensdauer_welt, lebensende_journal, loeschkonzept_welt, make_app, neue_sekunde, neuer_artikel,
                      neues_konto, nordsued_welt, nur_verweis, objekte_weg_37, ohne_kennung, pdf_seiten, post_der_meldungen,
                      post_mangel, protokoll_zeile, pruef_formulare, pruefung_festschreiben, psa_aufbau, psa_welt, punkte_von,
                      ref_von, roh, sperren, sql, starten, trigger_38, trigger_39, trigger_41, trigger_42, umgebung,
                      unterschreiben, zeilen, zugeordnet)
from mat_welt import ZUORDNUNG as ZU  # noqa: E402
from mat_welt import antwort_ok as ok  # noqa: E402
from mat_welt import artikel_lesen as artikel  # noqa: E402
from mat_welt import ld_messwert as messwert  # noqa: E402
from mat_welt import lebensdauer_rechnen as _r  # noqa: E402
from mat_welt import mangel_melden as melden  # noqa: E402
from mat_welt import ordner as ordner_neu  # noqa: E402
from mat_welt import pdf_rohtext as _pdf_text  # noqa: E402
from mat_welt import pruefung_offen as entwurf  # noqa: E402
from mat_welt import pruefung_offen as pruefung  # noqa: E402
from mat_welt import schema_objekte as _schema  # noqa: E402
from mat_welt import schema_unterschied as _unterschied  # noqa: E402

JAHRE = {"ohne": 10, "1-2": 8, "3-5": 7, "bis10": 6, "unbekannt": 6}
UNTEN = {"ohne": 10, "1-2": 6, "3-5": 6, "bis10": 6, "unbekannt": 6}       # untere Grenze der Spannen (Konzept)
# Das Rechenbeispiel des Konzepts: Herstellung 01.03.2022, Erstgebrauch 01.06.2022, 10 Jahre laut Hersteller.
BEISPIEL = [(date(2023, 5, 15), "1-2"), (date(2024, 5, 10), "bis10"), (date(2025, 5, 5), "3-5"), (date(2026, 5, 12), "1-2")]
STICHTAG = date(2026, 11, 30)


# --- 1. Die reine Rechnung  ---------------------------------------------------------------------------------------------


# Herkunft: test_material_lebensdauer::test_rechnung
def test_rechnung():
    # Testfall 1: das Rechenbeispiel (64,6 % / 1.033 Tage / 28.09.2029, Grenze „nutzung“).
    r = _r(herstellung=date(2022, 3, 1), erstgebrauch=date(2022, 6, 1), pruefungen=BEISPIEL, hersteller_jahre=10,
           heute=STICHTAG, jahre=JAHRE)
    assert (round(100 * r["verbraucht_heute"], 1), r["rest_tage"], r["rechnung"], r["grenze"]) == \
        (64.6, 1033, "2029-09-28", "nutzung"), r
    assert r["nach_hersteller"] == "2032-03-01" and round(100 * r["verbraucht_stand"], 1) == 57.7
    assert [(z["tage"], z["klasse"], round(100 * z["summe"], 1)) for z in r["verlauf"]] == [
        (92, "ohne", 2.5), (348, "1-2", 14.4), (361, "bis10", 30.9), (360, "3-5", 45.0), (372, "1-2", 57.7)], r["verlauf"]
    assert r["verlauf"][0]["quelle"] == "erstgebrauch" and r["klasse"] == "1-2" and r["basis_on"] == "2026-05-12"
    # Testfall 2: dieselben Prüfungen mit der unteren Grenze der Spannen (77,5 % / 493 Tage / 06.04.2028).
    r = _r(herstellung=date(2022, 3, 1), erstgebrauch=date(2022, 6, 1), pruefungen=BEISPIEL, hersteller_jahre=10,
           heute=STICHTAG, jahre=UNTEN)
    assert (round(100 * r["verbraucht_heute"], 1), r["rest_tage"], r["rechnung"]) == (77.5, 493, "2028-04-06"), r
    # Ohne Prüfung: ab Herstellung „nicht bekannt“ (6 Jahre) – mit Startklasse deren Jahre; bis zum Erstgebrauch „ohne“.
    r = _r(herstellung=date(2020, 1, 1), erstgebrauch=None, pruefungen=[], hersteller_jahre=10, heute=STICHTAG, jahre=JAHRE)
    assert r["rechnung"] == (date(2020, 1, 1) + timedelta(days=int(6 * 365.25))).isoformat() and r["klasse_quelle"] == "unbekannt"
    r = _r(herstellung=date(2020, 1, 1), erstgebrauch=None, pruefungen=[], hersteller_jahre=10, startklasse="1-2",
           heute=STICHTAG, jahre=JAHRE)
    assert r["rechnung"] == "2028-01-01" and r["klasse"] == "1-2" and r["klasse_quelle"] == "startklasse", r
    r = _r(herstellung=date(2020, 1, 1), erstgebrauch=date(2021, 1, 1), pruefungen=[], hersteller_jahre=10,
           heute=STICHTAG, jahre=JAHRE)
    assert r["verlauf"][0]["klasse"] == "ohne" and r["verlauf"][0]["tage"] == 366
    # Eine Prüfung ohne Angabe (vor Schritt 41) zählt mit der Startklasse bzw. „nicht bekannt“.
    a = _r(herstellung=date(2022, 3, 1), erstgebrauch=None, pruefungen=[(date(2024, 3, 1), None)], hersteller_jahre=10,
           heute=STICHTAG, jahre=JAHRE, startklasse="3-5")
    b = _r(herstellung=date(2022, 3, 1), erstgebrauch=None, pruefungen=[(date(2024, 3, 1), "3-5")], hersteller_jahre=10,
           heute=STICHTAG, jahre=JAHRE)
    assert a["rechnung"] == b["rechnung"] and a["klasse_quelle"] == "startklasse" and b["klasse_quelle"] == "angabe"
    # Die Herstellergrenze greift: kurze Herstellerlebensdauer, sparsame Nutzung.
    r = _r(herstellung=date(2022, 3, 1), erstgebrauch=None, pruefungen=[(date(2023, 3, 1), "ohne")], hersteller_jahre=5,
           heute=STICHTAG, jahre=JAHRE)
    assert (r["rechnung"], r["grenze"]) == ("2027-03-01", "hersteller"), r
    # Angezeigt wird der höhere Verbrauch: Alter ÷ Herstellerlebensdauer, wenn er über der Nutzung liegt.
    assert round(r["verbraucht_heute"], 3) == round(((STICHTAG - date(2022, 3, 1)).days) / (5 * 365.25), 3)
    # Zwei Prüfungen am selben Tag: 0 Tage, für die Fortschreibung gilt die zuletzt festgeschriebene Angabe.
    r = _r(herstellung=date(2022, 3, 1), erstgebrauch=None, pruefungen=[(date(2024, 3, 1), "ohne"), (date(2024, 3, 1), "bis10")],
           hersteller_jahre=10, heute=STICHTAG, jahre=JAHRE)
    assert r["klasse"] == "bis10" and r["verlauf"][-1]["tage"] == 0
    # Herstellung im Februar eines Schaltjahrs: die Herstellergrenze kürzt den 29.02. auf den 28.02.
    r = _r(herstellung=date(2024, 2, 29), erstgebrauch=None, pruefungen=[], hersteller_jahre=1, heute=STICHTAG, jahre=JAHRE)
    assert r["nach_hersteller"] == "2025-02-28"
    # Kein Ein-Tages-Sprung: eine weitere Prüfung mit derselben Klasse lässt das Ablegedatum stehen (Festlegung 2).
    rnd = random.Random(41)
    for _ in range(3000):
        herst = date(2015, 1, 1) + timedelta(days=rnd.randint(0, 3000))
        k = rnd.choice(list(JAHRE))
        t1 = herst + timedelta(days=rnd.randint(1, 1500))
        t2 = t1 + timedelta(days=rnd.randint(0, 800))
        eins = _r(herstellung=herst, erstgebrauch=None, pruefungen=[(t1, k)], hersteller_jahre=12, heute=t2, jahre=JAHRE)
        zwei = _r(herstellung=herst, erstgebrauch=None, pruefungen=[(t1, k), (t2, k)], hersteller_jahre=12, heute=t2,
                  jahre=JAHRE)
        if eins["nach_nutzung"] > t2.isoformat():
            assert eins["nach_nutzung"] == zwei["nach_nutzung"], (herst, k, t1, t2, eins["nach_nutzung"], zwei["nach_nutzung"])
    print("Rechnung bestanden.")


# --- 2. Prüfformular: Nutzung, Vorschau, Sperre „einsatzbereit“, von Hand vorgezogen, Startklasse  ----------------------


# Herkunft: test_material_lebensdauer::test_pruefformular
def test_pruefformular():
    with tempfile.TemporaryDirectory() as tmp:
        t = lebensdauer_welt(tmp)
        h = _heute()
        herst = f"{h.year - 3}-{h.month:02d}"
        g = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="LD-G1", manufactured_on=herst)
        # Vor der ersten Prüfung: Rechnung mit der Startklasse der Gliederung („ohne“, 10 Jahre) – Lebensdauer im JSON.
        ld = ok(t.w.get(f"/api/material/artikel/{g['id']}"))["artikel"]["lebensdauer"]
        assert ld["klasse"]["code"] == "ohne" and ld["klasse_quelle"] == "startklasse" and ld["farbe"] in ("gruen", "gelb"), ld
        assert item(t.app, g["id"])["lifetime_basis_on"] == f"{herst}-01"
        # Das Feld steht in der Eingangsprüfung (F7 a): Pflicht, vorausgewählt mit der Startklasse des Ordners (Wunsch vom
        # 30.11.2026; hier „ohne“ von der Gliederung), Klassen, Zeitraum ab Herstellung.
        pr = entwurf(t.p, g["id"])
        n = pr["nutzung"]
        assert pr["art"] == "eingang" and n["pflicht"] and n["wahl"] == "ohne" and n["fehlt"] is None, n
        assert n["vorbelegt"]["code"] == "ohne" and n["vorbelegt"]["ordner"], n["vorbelegt"]
        assert zeilen(t.app, "SELECT usage_class FROM mat_inspection WHERE id = ?", (pr["id"],))[0]["usage_class"] is None
        assert [k["code"] for k in n["klassen"]] == ["ohne", "1-2", "3-5", "bis10", "unbekannt"]
        assert n["zeitraum"]["von"] == f"{herst}-01" and n["zeitraum"]["bis"] == h.isoformat() and n["zeitraum"]["ab"] == "herstellung"
        assert n["letzte"]["startklasse"]["code"] == "ohne" and set(n["vorschau"]) == set(JAHRE)
        messwert(t.p, pr)
        # Ohne Auswahl und ohne wählbare Startklasse lässt sich nicht festschreiben (Regel 1) – auch nicht „instandsetzen“:
        # „ohne Benutzung“ in der Wertetabelle abgeschaltet, dann ist nichts vorausgewählt.
        ok(t.adm.put("/api/material/lebensdauer/klassen", json={"klassen": [{"code": "ohne", "jahre": 10, "aktiv": False}]}))
        n = ok(t.p.get(f"/api/material/pruefungen/{pr['id']}"))["pruefung"]["nutzung"]
        assert n["wahl"] is None and n["vorbelegt"] is None, n
        r = abschluss(t.p, pr["id"], ergebnis="einsatzbereit", nutzung=None)
        assert r.status_code == 400 and r.json["error"] == "Bitte die Nutzung seit der letzten Prüfung wählen.", r.get_json()
        r = abschluss(t.p, pr["id"], ergebnis="instandsetzen", grund="Platzhalter", nutzung=None)
        assert r.status_code == 400
        ok(t.adm.put("/api/material/lebensdauer/klassen", json={"klassen": [{"code": "ohne", "jahre": 10, "aktiv": True}]}))
        # Nur aktive Codes; nur der eigene Entwurf.
        assert t.p.put(f"/api/material/pruefungen/{pr['id']}", json={"nutzung": "viel"}).status_code == 400
        assert t.w.put(f"/api/material/pruefungen/{pr['id']}", json={"nutzung": "1-2"}).status_code == 403
        n = ok(t.p.put(f"/api/material/pruefungen/{pr['id']}", json={"nutzung": "1-2"}))["pruefung"]["nutzung"]
        assert n["wahl"] == "1-2"
        vorschau = n["vorschau"]["1-2"]
        pr = ok(abschluss(t.p, pr["id"], ergebnis="einsatzbereit", nutzung=None))["pruefung"]
        # Vorschau gleich Ergebnis; die Prüfung trägt Angabe und Rechenstand, der Artikel das neue Lebensende.
        x = zeilen(t.app, "SELECT * FROM mat_inspection WHERE id = ?", (pr["id"],))[0]
        assert x["usage_class"] == "1-2" and x["usage_from"] == f"{herst}-01" and x["usage_years"] == 8
        assert x["retire_by_calc"] == vorschau["ende"] == item(t.app, g["id"])["retire_by"]
        assert abs(x["lifetime_consumed"] - vorschau["verbraucht"]) < 1e-9 and x["retire_by_reason"] == "nutzung"
        assert pr["nutzung"]["klasse"] == "1-2" and pr["nutzung"]["ende"] == vorschau["ende"]
        assert item(t.app, g["id"])["lifetime_class"] == "1-2"
        # Unveränderlich: auch die neuen Spalten (eigener Trigger mat_inspection_nutzung_fest).
        with t.app.app_context():
            from app import db
            try:
                db.execute("UPDATE mat_inspection SET usage_class = 'ohne' WHERE id = ?", (pr["id"],))
                raise AssertionError("Trigger fehlt")
            except sqlite3.IntegrityError as e:
                assert "unveränderlich" in str(e)
        # Journal: „abgeschlossen“ nennt die Angabe, „lebensende“ steht nur bei geändertem Datum.
        ab = zeilen(t.app, "SELECT after_json FROM mat_audit WHERE entity = 'inspection' AND entity_id = ? AND action = "
                           "'abgeschlossen'", (pr["id"],))[0]["after_json"]
        assert '"usage_class": "1-2"' in ab
        assert len(lebensende_journal(t.app, g["id"])) == 1
        # Protokoll: Nutzung, Zeitraum, Verbrauch und Ablegedatum (PDF).
        text = " ".join(" ".join(pdf_seiten(os.path.join(tmp, x["pdf_path"]))).split())
        assert "Nutzung seit der letzten Prüfung" in text and "1–2x jährlich" in text and "ablegereif" in text, text[-1500:]
        # Die nächste Prüfung: Zeitraum ab der letzten, letzte Angabe als Hinweis; Berichtigung übernimmt die Klasse.
        pr2 = entwurf(t.p, g["id"])
        assert pr2["nutzung"]["letzte"] == {"code": "1-2", "label": "1–2x jährlich", "startklasse": None}
        assert pr2["nutzung"]["zeitraum"]["ab"] == "pruefung"
        ok(t.p.delete(f"/api/material/pruefungen/{pr2['id']}", headers=H))
        r = t.p.post(f"/api/material/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter: Nutzung falsch"})
        assert r.status_code in (200, 201), r.get_json()
        b = r.json["pruefung"]
        assert b["nutzung"]["wahl"] == "1-2" and b["nutzung"]["zeitraum"]["von"] == f"{herst}-01"
        ok(t.p.put(f"/api/material/pruefungen/{b['id']}", json={"nutzung": "bis10"}))
        ende_b = ok(t.p.get(f"/api/material/pruefungen/{b['id']}"))["pruefung"]["nutzung"]["vorschau"]["bis10"]["ende"]
        ok(abschluss(t.p, b["id"], ergebnis="einsatzbereit", nutzung=None))
        # Die Berichtigung ersetzt das Original in der Rechnung.
        assert item(t.app, g["id"])["retire_by"] == ende_b and item(t.app, g["id"])["lifetime_class"] == "bis10"
        verlauf = ok(t.w.get(f"/api/material/artikel/{g['id']}"))["artikel"]["lebensdauer"]["verlauf"]
        assert [z["klasse"] for z in verlauf] == ["bis10"], verlauf
        # Metall: kein Feld, keine Angabe; „sonstiges“ ohne Lebensdauer ebenso; „sonstiges“ mit Lebensdauer hat es.
        k = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="LD-K1")
        pk = entwurf(t.p, k["id"])
        assert pk["nutzung"] is None
        assert t.p.put(f"/api/material/pruefungen/{pk['id']}", json={"nutzung": "1-2"}).status_code == 409
        ok(abschluss(t.p, pk["id"], ergebnis="einsatzbereit"))
        assert item(t.app, k["id"])["retire_by"] is None
        we = neuer_artikel(t.w, t.ids["weste"], t.lager, serial_no="LD-W1")
        assert entwurf(t.p, we["id"])["nutzung"] is None and item(t.app, we["id"])["retire_by"] is None
        # Herstelldatum Pflicht bei „sonstiges“ mit Lebensdauer (F6 a).
        r = t.w.post("/api/material/artikel", json={"product_id": t.ids["helm"], "folder_id": t.lager, "serial_no": "LD-H0"})
        assert r.status_code == 400 and "Herstelldatum Pflicht" in r.json["error"], r.get_json()
        he = neuer_artikel(t.w, t.ids["helm"], t.lager, serial_no="LD-H1", manufactured_on=herst)
        assert item(t.app, he["id"])["retire_by"] and entwurf(t.p, he["id"])["nutzung"]["pflicht"]
        # Ohne eigene Wahl schreibt das Festschreiben die vorausgewählte Startklasse fest (Wunsch vom 30.11.2026).
        pv = entwurf(t.p, he["id"])
        assert pv["nutzung"]["wahl"] == "ohne" and pv["nutzung"]["vorbelegt"]
        ende_v = pv["nutzung"]["vorschau"]["ohne"]["ende"]
        ok(abschluss(t.p, pv["id"], ergebnis="einsatzbereit", nutzung=None))
        x = zeilen(t.app, "SELECT usage_class, retire_by_calc FROM mat_inspection WHERE id = ?", (pv["id"],))[0]
        assert x == {"usage_class": "ohne", "retire_by_calc": ende_v}, x
        # Im Prüfdurchgang ist das Feld da.
        rid = ok(t.w.post("/api/material/durchgaenge", json={"folder_id": t.lager, "titel": "Platzhalter-Durchgang"}),
                 201)["durchgang"]["id"]
        g2 = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="LD-G2", manufactured_on=herst)
        ok(t.w.post(f"/api/material/durchgaenge/{rid}/aufnehmen", json={"item_ids": [g2["id"]]}))
        r = starten(t.p, g2["id"], durchgang_id=rid)
        assert r.status_code in (200, 201), r.get_json()
        assert r.json["pruefung"]["nutzung"]["pflicht"] and r.json["pruefung"]["durchgang"]
    print("Prüfformular bestanden.")


# Herkunft: test_material_lebensdauer::test_einsatzbereit_gesperrt
def test_einsatzbereit_gesperrt():
    """Regel 3: Liegt das NEUE Ablegedatum am Prüftag oder davor, ist „einsatzbereit“ gesperrt – auch wenn das alte noch
    reichte; eine Klasse, die das Ende hinter den Prüftag schiebt, gibt frei. Regel 4: vor der nächsten Fälligkeit."""
    with tempfile.TemporaryDirectory() as tmp:
        t = lebensdauer_welt(tmp)
        h = _heute()
        alt = f"{h.year - 8}-{h.month:02d}"                    # mit „ohne“ (Startklasse) reicht es noch, mit 6 Jahren nicht
        g = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="LD-S1", manufactured_on=alt)
        assert item(t.app, g["id"])["retire_by"] > h.isoformat()
        pr = entwurf(t.p, g["id"])
        messwert(t.p, pr)
        v = pr["nutzung"]["vorschau"]
        assert v["bis10"]["erreicht"] and v["unbekannt"]["erreicht"] and not v["ohne"]["erreicht"], v
        # 8 Jahre alt, mit „ohne“ noch gut 2 Jahre – die nächste Fälligkeit (12 Monate) liegt davor: kein Hinweis.
        assert not v["ohne"]["vor_faelligkeit"]
        ok(t.p.put(f"/api/material/pruefungen/{pr['id']}", json={"nutzung": "bis10"}))
        assert ok(t.p.get(f"/api/material/pruefungen/{pr['id']}"))["pruefung"]["einsatzbereit_gesperrt"]
        r = abschluss(t.p, pr["id"], ergebnis="einsatzbereit", nutzung=None)
        assert r.status_code == 400 and "Lebensende ist erreicht" in r.json["error"], r.get_json()
        ok(t.p.put(f"/api/material/pruefungen/{pr['id']}", json={"nutzung": "ohne"}))
        assert not ok(t.p.get(f"/api/material/pruefungen/{pr['id']}"))["pruefung"]["einsatzbereit_gesperrt"]
        ok(abschluss(t.p, pr["id"], ergebnis="einsatzbereit", nutzung=None))
        # Regel 4: knapp 10 Jahre alt – mit „ohne“ endet sie vor der nächsten Fälligkeit.
        g2 = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="LD-S2",
                           manufactured_on=(h.replace(day=1) - timedelta(days=int(9.6 * 365))).strftime("%Y-%m"))
        v = entwurf(t.p, g2["id"])["nutzung"]["vorschau"]["ohne"]
        assert v["vor_faelligkeit"] and not v["erreicht"], v
        # Das Artikelfeld ist gelb, wenn das Ablegedatum vor der nächsten Fälligkeit liegt.
        assert ok(t.w.get(f"/api/material/artikel/{g2['id']}"))["artikel"]["lebensdauer"]["farbe"] in ("gelb", "rot")
    print("Sperre „einsatzbereit“ bestanden.")


# Herkunft: test_material_lebensdauer::test_von_hand_vorgezogen
def test_von_hand_vorgezogen():
    """Entscheidung F1 a: Ein von Hand vorgezogenes Lebensende bleibt neben der Rechnung bestehen – retire_by = min(Nutzung,
    Herstellergrenze, von Hand); auch nach dem Festschreiben einer Prüfung, und Prüfung wie Artikel nennen „hand“."""
    with tempfile.TemporaryDirectory() as tmp:
        t = lebensdauer_welt(tmp)
        h = _heute()
        g = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="LD-H1", manufactured_on=f"{h.year - 2}-01")
        rechnung = item(t.app, g["id"])["retire_by"]
        frueher = (h + timedelta(days=200)).isoformat()
        assert frueher < rechnung
        ok(t.w.put(f"/api/material/artikel/{g['id']}", json={"retire_by": frueher}))
        x = item(t.app, g["id"])
        assert (x["retire_by"], x["retire_by_manual"]) == (frueher, frueher), x
        pr = entwurf(t.p, g["id"])
        messwert(t.p, pr)
        assert all(v["ende"] == frueher and v["grenze"] == "hand" for v in pr["nutzung"]["vorschau"].values()), pr["nutzung"]
        ok(abschluss(t.p, pr["id"], ergebnis="einsatzbereit", nutzung="ohne"))
        assert item(t.app, g["id"])["retire_by"] == frueher
        p = zeilen(t.app, "SELECT retire_by_calc, retire_by_reason FROM mat_inspection WHERE id = ?", (pr["id"],))[0]
        assert p == {"retire_by_calc": frueher, "retire_by_reason": "hand"}, p
        ld = ok(t.w.get(f"/api/material/artikel/{g['id']}"))["artikel"]["lebensdauer"]
        assert ld["ende"] == frueher and ld["grenze"] == "hand" and ld["vorgezogen"], ld
    print("Von Hand vorgezogen bestanden.")


# Herkunft: test_material_lebensdauer::test_vorgabe_startklasse
def test_vorgabe_startklasse():
    """Wunsch des Nutzers vom 30.11.2026 („Setze 3-5x als default ein bei den Ordnern bei der Nutzung“): Hat kein Ordner
    der Kette eine Startklasse, rechnet die Zeit ohne Angabe mit 3–5x jährlich (7 Jahre), nicht mit „nicht bekannt“."""
    vorgabe = {"code": "3-5", "label": "3–5x jährlich", "ordner": None}
    with tempfile.TemporaryDirectory() as tmp:
        t = lebensdauer_welt(tmp)
        h = _heute()
        with t.app.app_context():
            from app import db
            db.execute("UPDATE mat_folder SET usage_start_class = NULL WHERE id = ?", (t.gid,))   # gliederung() setzt „ohne“
        herst = date(h.year - 2, 1, 1)
        g = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="LD-V1", manufactured_on=herst.strftime("%Y-%m"))
        assert item(t.app, g["id"])["retire_by"] == (herst + timedelta(days=int(7 * 365.25))).isoformat()
        assert item(t.app, g["id"])["lifetime_class"] == "3-5"
        ld = ok(t.w.get(f"/api/material/artikel/{g['id']}"))["artikel"]["lebensdauer"]
        assert ld["klasse"]["code"] == "3-5" and ld["startklasse"]["vorgabe"] and ld["startklasse"]["ordner"] is None, ld
        # Ordnerdialog und Vorschau: „wie darüber“ ist an der Gliederung die Vorgabe; der Artikel zählt als ohne Startklasse.
        v = ok(t.w.get(f"/api/material/ordner/{t.gid}/startklasse-vorschau?klasse="))
        assert v["darueber"] == vorgabe and v["ohne_startklasse"] == 1, v
        v = ok(t.w.get(f"/api/material/ordner/{t.lager}/startklasse-vorschau?klasse="))
        assert v["darueber"] == vorgabe, v
        # Prüfformular: ohne Angabe gerechnet mit der Vorgabe.
        pr = entwurf(t.p, g["id"])
        assert pr["nutzung"]["letzte"]["startklasse"] == vorgabe, pr["nutzung"]["letzte"]
        assert pr["nutzung"]["vorbelegt"] == vorgabe and pr["nutzung"]["wahl"] == "3-5", pr["nutzung"]
        # Eine eigene Startklasse geht der Vorgabe vor, „nicht bekannt“ bleibt als Startklasse wählbar.
        ok(t.w.put(f"/api/material/ordner/{t.lager}", json={"name": "Lager", "kind": "standort", "usage_start_class": "unbekannt"}))
        assert item(t.app, g["id"])["retire_by"] == (herst + timedelta(days=int(6 * 365.25))).isoformat()
    print("Vorgabe der Startklasse bestanden.")


# --- 3. Nachziehen, Wertetabelle und Rechte, Listen  --------------------------------------------------------------------


# Herkunft: test_material_lebensdauer::test_nachziehen
def test_nachziehen():
    """Herstellung, Erstgebrauch, Produkt (direkt und per Antrag), Lebensdauer am Produkt (textil und „sonstiges“ leer ↔
    Wert), Startklasse, Verschieben von Artikeln und Ordnern, Wertetabelle und Neuberechnung – Journal nur bei geändertem
    retire_by, ausgesonderte bleiben."""
    with tempfile.TemporaryDirectory() as tmp:
        t = lebensdauer_welt(tmp)
        h = _heute()
        herst = f"{h.year - 2}-01"
        g = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="LD-N1", manufactured_on=herst)
        vorher = item(t.app, g["id"])["retire_by"]
        # Erstgebrauch direkt (vor der ersten Prüfung): die Zeit bis dahin „ohne“ – gleiche Startklasse, gleiches Datum.
        ok(t.w.put(f"/api/material/artikel/{g['id']}", json={"first_use_on": f"{h.year - 1}-01"}))
        assert item(t.app, g["id"])["retire_by"] == vorher
        # Startklasse am Lager „bis10“: kürzer, Journal mit Grund „Startklasse“; Vorschau vorher zählt den Artikel.
        v = ok(t.w.get(f"/api/material/ordner/{t.lager}/startklasse-vorschau?klasse=bis10"))
        assert v["mit_lebensdauer"] == 1 and v["darueber"]["code"] == "ohne", v
        ok(t.w.put(f"/api/material/ordner/{t.lager}", json={"name": "Lager", "kind": "standort", "usage_start_class": "bis10"}))
        kurz = item(t.app, g["id"])["retire_by"]
        assert kurz < vorher and lebensende_journal(t.app, g["id"])[-1]["after_json"].count("Startklasse") == 1
        assert zeilen(t.app, "SELECT usage_start_class FROM mat_folder WHERE id = ?", (t.lager,))[0]["usage_start_class"] == "bis10"
        assert "usage_start_class" in zeilen(t.app, "SELECT after_json FROM mat_audit WHERE entity = 'folder' AND entity_id = ? "
                                                    "ORDER BY id DESC LIMIT 1", (t.lager,))[0]["after_json"]
        # Unbekannter Code abgelehnt; ein fremder Ordner antwortet 404 (Gliederungstrennung).
        assert t.w.put(f"/api/material/ordner/{t.lager}", json={"name": "Lager", "usage_start_class": "x"}).status_code == 400
        assert t.w.get(f"/api/material/ordner/{t.fremd}/startklasse-vorschau?klasse=ohne").status_code == 404
        assert t.p.get(f"/api/material/ordner/{t.lager}/startklasse-vorschau?klasse=ohne").status_code == 403
        # Verschieben in einen Ordner ohne eigene Startklasse (erbt „ohne“ von der Gliederung) – wieder das alte Datum.
        fach = ok(t.w.post("/api/material/ordner", json={"name": "Fach", "kind": "sonstiges", "parent_id": t.gid}), 201)["ordner"]["id"]
        ok(t.w.post("/api/material/artikel/verschieben", json={"ids": [g["id"]], "folder_id": fach}))
        assert item(t.app, g["id"])["retire_by"] == vorher
        # Ordner verschieben: das Fach unter das Lager – erbt „bis10“.
        ok(t.w.post(f"/api/material/ordner/{fach}/verschieben", json={"parent_id": t.lager}))
        assert item(t.app, g["id"])["retire_by"] == kurz
        # Lebensdauer am Produkt ändern (Katalog): zieht nach, Grund „Lebensdauer am Produkt“.
        ok(t.mv.put(f"/api/material/produkte/{t.ids['gurt']}", json={"lifetime_years": 5}))
        assert item(t.app, g["id"])["retire_by_reason"] == "hersteller"
        assert "Lebensdauer am Produkt" in lebensende_journal(t.app, g["id"])[-1]["after_json"]
        ok(t.mv.put(f"/api/material/produkte/{t.ids['gurt']}", json={"lifetime_years": 10}))
        # „sonstiges“: Lebensdauer leer ↔ Wert setzt bzw. leert retire_by.
        we = neuer_artikel(t.w, t.ids["weste"], t.lager, serial_no="LD-N2", manufactured_on=herst)
        assert item(t.app, we["id"])["retire_by"] is None
        ok(t.mv.put(f"/api/material/produkte/{t.ids['weste']}", json={"lifetime_years": 8, "lifetime_source": "Platzhalter"}))
        assert item(t.app, we["id"])["retire_by"]
        ok(t.mv.put(f"/api/material/produkte/{t.ids['weste']}", json={"lifetime_years": None, "lifetime_source": ""}))
        assert item(t.app, we["id"])["retire_by"] is None
        # Nach der ersten Prüfung: Herstellung per Antrag – der Trigger lässt es zu, retire_by und Zwischenstände folgen.
        pr = entwurf(t.p, g["id"])
        messwert(t.p, pr)
        ok(abschluss(t.p, pr["id"], ergebnis="einsatzbereit", nutzung="3-5"))
        vor_antrag = item(t.app, g["id"])
        r = t.p.post(f"/api/material/artikel/{g['id']}/antrag", headers=H,
                     json={"manufactured_on": f"{h.year - 3}-01", "begruendung": "Platzhalter: Etikett"})
        assert r.status_code == 201, r.get_json()
        ok(t.w.post(f"/api/material/antraege/{r.json['antrag']['id']}/bestaetigen", headers=H, json={}))
        nach = item(t.app, g["id"])
        assert nach["manufactured_on"] == f"{h.year - 3}-01" and nach["retire_by"] < vor_antrag["retire_by"]
        # Wertetabelle: nur die Plattform-Verwaltung ändert; die Material-Verwaltung liest, ein Mitglied nicht.
        assert ok(t.mv.get("/api/material/lebensdauer"))["darf_aendern"] is False
        assert t.mv.put("/api/material/lebensdauer/klassen", json={"klassen": [{"code": "3-5", "jahre": 5}]}).status_code == 403
        assert t.mv.post("/api/material/lebensdauer/berechnen", json={}).status_code == 403
        assert t.w.get("/api/material/lebensdauer").status_code == 403
        assert t.adm.put("/api/material/lebensdauer/klassen",
                         json={"klassen": [{"code": "unbekannt", "jahre": 6, "aktiv": False}]}).status_code == 400
        vs = ok(t.adm.post("/api/material/lebensdauer/vorschau", json={"klassen": [{"code": "3-5", "jahre": 5}]}))["vorschau"]
        assert vs["gesamt"]["mit_lebensdauer"] >= 1
        d = ok(t.adm.put("/api/material/lebensdauer/klassen", json={"klassen": [{"code": "3-5", "jahre": 5}]}))
        assert d["ergebnis"]["geaendert"] == 1 and d["ergebnis"]["artikel"] >= 1, d
        assert item(t.app, g["id"])["retire_by"] < nach["retire_by"]
        # Die Prüfung behält ihren Stand von damals.
        assert zeilen(t.app, "SELECT usage_years FROM mat_inspection WHERE id = ?", (pr["id"],))[0]["usage_years"] == 7
        n_journal = len(lebensende_journal(t.app, g["id"]))
        assert ok(t.adm.post("/api/material/lebensdauer/berechnen", json={}))["ergebnis"]["artikel"] == 0
        assert len(lebensende_journal(t.app, g["id"])) == n_journal                 # nichts geändert, kein Eintrag
        # Eine inaktive Klasse fehlt im Dropdown.
        ok(t.adm.put("/api/material/lebensdauer/klassen", json={"klassen": [{"code": "ohne", "jahre": 10, "aktiv": False}]}))
        pr = entwurf(t.p, g["id"])
        assert "ohne" not in [k["code"] for k in pr["nutzung"]["klassen"]]
        assert t.p.put(f"/api/material/pruefungen/{pr['id']}", json={"nutzung": "ohne"}).status_code == 400
        # Seite: Material-Verwaltung 200, Mitglied 403.
        assert t.mv.get("/materialablage/lebensdauer").status_code == 200
        assert t.k["fuehrung"].get("/materialablage/lebensdauer").status_code == 403
    print("Nachziehen bestanden.")


# Herkunft: test_material.py::test_review_befunde, Punkte 4 bis 6 (Lebensende; die übrigen Punkte stehen seit dem
# 09.12.2026 in test_mat_bestand.py, test_mat_pruefung.py und test_mat_katalog.py).
def test_vorgezogen_bleibt():
    """Vorgezogen bleibt vorgezogen – nicht zurückschiebbar, leer behält, Korrekturen an der Lebensdauer am Produkt und am
    Herstelldatum hin und zurück ändern nichts daran; ausgesonderte Artikel bleiben, wie sie sind."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w = k["wart"]
        gid, system = gliederung(w)
        # 4. + 5. Lebensende: vorgezogen bleibt vorgezogen – nicht zurückschiebbar, leer behält, Korrekturen
        # an der Lebensdauer hin und zurück ändern nichts daran.
        g = w.post("/api/material/artikel", json={"product_id": ids["gurt"], "folder_id": gid, "manufactured_on": "2020-03"}).json["artikel"]
        assert g["retire_by"] == "2030-03-01"
        assert w.put(f"/api/material/artikel/{g['id']}", json={"retire_by": "2029-01-01"}).json["artikel"]["retire_by"] == "2029-01-01"
        r = w.put(f"/api/material/artikel/{g['id']}", json={"retire_by": "2030-03-01"})
        assert r.status_code == 400 and "vorziehen" in r.json["error"]
        assert w.put(f"/api/material/artikel/{g['id']}", json={"retire_by": ""}).json["artikel"]["retire_by"] == "2029-01-01"
        kp = k["katalog"]
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"lifetime_years": 8}).status_code == 200
        assert w.get(f"/api/material/artikel/{g['id']}").json["artikel"]["retire_by"] == "2028-03-01"
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"lifetime_years": 10}).status_code == 200
        a2 = w.get(f"/api/material/artikel/{g['id']}").json["artikel"]
        assert a2["retire_by"] == "2029-01-01" and a2["lebensdauer"]["vorgezogen"], a2["lebensdauer"]
        # Herstelldatum hin und zurück: dasselbe.
        assert w.put(f"/api/material/artikel/{g['id']}", json={"manufactured_on": "2018-03"}).json["artikel"]["retire_by"] == "2028-03-01"
        assert w.put(f"/api/material/artikel/{g['id']}", json={"manufactured_on": "2020-03"}).json["artikel"]["retire_by"] == "2029-01-01"

        # 6. Ausgesonderte Artikel bleiben, wie sie sind – auch wenn sich die Lebensdauer am Produkt ändert.
        sql(app, "UPDATE mat_item SET lock_state = 'ausgesondert', folder_id = ? WHERE id = ?", (system["ausgesondert"], g["id"]))
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"lifetime_years": 12}).status_code == 200
        assert w.get(f"/api/material/artikel/{g['id']}").json["artikel"]["retire_by"] == "2029-01-01"
    print("Vorgezogenes Lebensende bestanden.")


# Herkunft: test_material_lebensdauer::test_listen
def test_listen():
    """Spalte „Lebensdauer“ (Prozent), Sortierung, Filter „Lebensende in 12 Monaten“ (bereits erreichte eingeschlossen)."""
    with tempfile.TemporaryDirectory() as tmp:
        t = lebensdauer_welt(tmp)
        h = _heute()
        jung = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="LD-L1", manufactured_on=f"{h.year - 1}-{h.month:02d}")
        alt = neuer_artikel(t.w, t.ids["gurt"], t.lager, serial_no="LD-L2",
                            manufactured_on=(h.replace(day=1) - timedelta(days=int(9.5 * 365))).strftime("%Y-%m"))
        k = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="LD-L3")
        d = ok(t.w.get(f"/api/material/ordner/{t.lager}?sort=lebensdauer&richtung=ab"))["ordner"]
        reihe = [a["id"] for a in d["artikel"]]
        assert reihe == [alt["id"], jung["id"], k["id"]], reihe                        # ohne Wert ans Ende
        proz = {a["id"]: a["lebensdauer_proz"] for a in d["artikel"]}
        assert proz[k["id"]] is None and 90 <= proz[alt["id"]] <= 100 and 5 <= proz[jung["id"]] <= 15, proz
        with t.app.app_context():
            from app.material.services import lebensdauer
            assert proz[jung["id"]] == lebensdauer.prozent(item(t.app, jung["id"]))
        assert d["lebensende_12"] == 1
        d = ok(t.w.get(f"/api/material/ordner/{t.lager}?status=lebensende_12"))["ordner"]
        assert [a["id"] for a in d["artikel"]] == [alt["id"]]
        # Zu prüfen und Suche liefern den Wert auch.
        z = ok(t.w.get("/api/material/faellig?sort=lebensdauer"))["artikel"]
        assert z and all("lebensdauer_proz" in a for a in z), z
    print("Listen bestanden.")


# Herkunft: test_material_lebensdauer.py::test_statisch (der Teil in Python; dass material.js dieselben Beschriftungen
# trägt, prüft test_regeln_quelltext.py::test_journalfelder_in_beiden_sprachen).
def test_beschriftung():
    """Journal und PDF beschriften die neuen Felder, die Aktion „neu_berechnet“ und die Wertetabelle; eine Nutzungsklasse
    steht als Klartext da."""
    from app.material.services import beschriftung
    for feld in ("usage_class", "usage_start_class", "retire_by_calc", "lifetime_consumed"):
        assert feld in beschriftung.FELD, feld
    assert beschriftung.AKTION["neu_berechnet"] == "Lebensdauer neu berechnet"
    assert beschriftung.ENTITAET["usage_class"] == "Nutzungsklasse"
    assert beschriftung.wert_text("1-2", "usage_class") == "1–2x jährlich"
    print("Beschriftung bestanden.")


# --- 4. Sperre und Aussonderung  ----------------------------------------------------------------------------------------


# Herkunft: test_material::test_sperre_und_aussonderung
def test_sperre_und_aussonderung():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        gid, system = gliederung(w)
        lager = w.post("/api/material/ordner", json={"name": "Lager", "kind": "standort", "parent_id": gid}).json["ordner"]["id"]
        h = _heute()
        bestand_vorher = w.get("/api/material/start").json["bestand"]
        # Textil nach Ablauf der Lebensdauer: „einsatzbereit“ ist nicht mehr wählbar.
        alt = neuer_artikel(w, ids["gurt"], lager, manufactured_on=f"{h.year - 11}-01")
        assert alt["status"] == "lebensdauer"
        # Der Materialwart sondert nur aus, was ein Prüfer vorher gesperrt hat.
        r = w.post(f"/api/material/artikel/{alt['id']}/aussondern", json={"grund": "lebensdauer"})
        assert r.status_code == 409 and "gesperrte" in r.json["error"], r.get_json()
        pr = starten(p1, alt["id"]).json["pruefung"]
        assert pr["lebensdauer"]["erreicht"] and pr["einsatzbereit_gesperrt"], pr
        p1.put(f"/api/material/pruefungen/{pr['id']}/punkte/{punkte_von(pr)['Testpunkt Messwert']}", json={"wert": "1"})
        r = abschluss(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 400 and "Lebensende" in r.json["error"], r.get_json()
        # Prüfer sondern seit Schritt 28 nicht aus; „aussondern empfohlen“ braucht ohne Mangel einen Grund und sperrt.
        r = abschluss(p1, pr["id"], ergebnis="aussondern", grund="Lebensdauer überschritten")
        assert r.status_code == 400 and "aussondern empfohlen" in r.json["error"], r.get_json()
        r = abschluss(p1, pr["id"], ergebnis="aussondern_empfohlen")
        assert r.status_code == 400 and "Grund" in r.json["error"], r.get_json()
        r = abschluss(p1, pr["id"], ergebnis="aussondern_empfohlen", grund="Lebensdauer überschritten")
        assert r.status_code == 200, r.get_json()
        assert w.get(f"/api/material/artikel/{alt['id']}").json["artikel"]["lock_state"] == "gesperrt"
        assert w.post(f"/api/material/artikel/{alt['id']}/aussondern", json={"grund": "lebensdauer"}).status_code == 200
        a = w.get(f"/api/material/artikel/{alt['id']}").json["artikel"]
        assert a["status"] == "ausgesondert" and a["folder_id"] == system["ausgesondert"], a
        # Die Aussonderung ist ein eigener Vorgang (durch den Materialwart, ohne „Grundlage“).
        assert [x["art"] for x in a["pruefungen"]] == ["aussonderung", "eingang"], a["pruefungen"]
        assert a["pruefungen"][0]["basis_id"] is None and a["pruefungen"][0]["ergebnis"] == "aussondern"
        # Ausgesondert: zählt nicht mehr als Bestand, wird nicht mehr geprüft, gesperrt oder bearbeitet.
        assert w.get("/api/material/start").json["bestand"] == bestand_vorher
        assert starten(p1, alt["id"]).status_code == 409
        assert p1.post(f"/api/material/artikel/{alt['id']}/sperren", json={"grund": "verlust"}).status_code == 409
        assert w.put(f"/api/material/artikel/{alt['id']}", json={"notes": "x"}).status_code == 409

        # Metall: Sperre ohne Prüfung nur durch Prüfer, Aussonderung danach durch den Materialwart. Seit 01.11.2026 nur
        # noch mit „verlust“ und „rueckruf“ – Beschädigung und Sturzbelastung gehen über „Mangel melden“.
        b = neuer_artikel(w, ids["hms"], lager)
        assert w.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "rueckruf"}).status_code == 403
        assert p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "unfug"}).status_code == 400
        for alt_grund in ("sturz", "beschaedigung"):
            r = p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": alt_grund, "text": "Platzhalter"})
            assert r.status_code == 400 and "„Mangel melden“" in r.json["error"], r.get_json()
        r = p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "rueckruf", "text": "Platzhalter Rückruf"})
        assert r.status_code == 200, r.get_json()
        a = r.json["artikel"]
        assert a["status"] == "gesperrt" and a["folder_id"] == system["gesperrt"] and a["origin_folder_id"] == lager, a
        assert a["lock_state"] == "gesperrt" and a["lock_reason"] == "Rückruf: Platzhalter Rückruf"
        assert p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "verlust"}).status_code == 409
        # Aussondern darf der Prüfer ohne Prüfung nicht – das ist Sache des Materialwarts.
        assert p1.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "irreparabel"}).status_code == 403
        morgen = (h + timedelta(days=1)).isoformat()
        assert w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "irreparabel", "datum": morgen}).status_code == 400
        # Nach einer direkten Sperre erst nach einer Prüfung (Schritt 28).
        assert w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "irreparabel"}).status_code == 409
        pr = starten(p1, b["id"]).json["pruefung"]
        assert abschluss(p1, pr["id"], ergebnis="instandsetzen", grund="Riss").status_code == 200
        r = w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "irreparabel", "bemerkung": "Bruch"})
        assert r.status_code == 200, r.get_json()
        a = r.json["artikel"]
        # Seit Phase 2 behält ein ausgesonderter Artikel seine Herkunft – sie ist seine Heimat (Rechte, Export).
        assert a["status"] == "ausgesondert" and a["folder_id"] == system["ausgesondert"] and a["origin_folder_id"] == lager
        assert a["pruefungen"][0]["art"] == "aussonderung" and a["pruefungen"][0]["grund"] == "irreparabel"
        assert a["pruefungen"][0]["pruefer"] == "wart"
        # Verlust: Der Prüfer sperrt ohne Prüfung mit Grund „Verlust“, der Materialwart sondert aus.
        c = neuer_artikel(w, ids["hms"], lager, serial_no="V-1")
        a = p1.post(f"/api/material/artikel/{c['id']}/sperren", json={"grund": "verlust"}).json["artikel"]
        assert a["lock_state"] == "verloren" and a["status"] == "gesperrt", a
        a = w.post(f"/api/material/artikel/{c['id']}/aussondern", json={"grund": "verlust"}).json["artikel"]
        assert a["status"] == "ausgesondert"
        # Im Ordner „Ausgesondert“ liegen beide samt Lebenslauf; im Bestand zählen sie nicht.
        inhalt = w.get(f"/api/material/ordner/{system['ausgesondert']}").json["ordner"]
        assert {x["id"] for x in inhalt["artikel"]} == {alt["id"], b["id"], c["id"]}
        assert w.get("/api/material/start").json["bestand"] == bestand_vorher
        # Ein Entwurf blockiert Sperre und Aussonderung: Darüber entscheidet die laufende Prüfung.
        d = neuer_artikel(w, ids["hms"], lager, serial_no="E-1")
        starten(p1, d["id"])
        r = p1.post(f"/api/material/artikel/{d['id']}/sperren", json={"grund": "verlust"})
        assert r.status_code == 409 and "In Prüfung bei" in r.json["error"], r.get_json()
    print("Sperr- und Aussonderungstest bestanden.")


# Herkunft: test_material_aussondern::test_ergebnis_sperrt_nur
def test_ergebnis_sperrt_nur():
    """„aussondern empfohlen“ sperrt (Gesperrt, Herkunft gemerkt, Sperrgrund), sondert nicht aus, steht im Protokoll und
    am Artikel (Marke in der Liste „Gesperrt“); „aussondern“ ist kein Prüfergebnis mehr (400); der Prüfer sondert auch
    über die Route nicht aus (403). Danach sondert der Materialwart aus – das Journal nennt die Empfehlung."""
    from app.material.services import pruefung as dienst
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        a1 = t.art[0]
        w, p = t.w, t.k["pruefer"]
        geprueft(t.app, a1)
        pr = pruefung(p, a1)
        r = festschreiben(p, pr["id"], ergebnis="aussondern", grund="Platzhalter")
        assert r.status_code == 400 and r.json["error"] == dienst.NICHT_AUSSONDERN, r.get_json()
        r = festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen")
        assert r.status_code == 400 and "Grund" in r.json["error"], r.get_json()
        r = festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Platzhalter verformt")
        assert r.status_code == 200 and r.json["pruefung"]["ergebnis"] == "aussondern_empfohlen", r.get_json()
        assert r.json["pruefung"]["ergebnis_text"] == "aussondern empfohlen"
        a = artikel(w, a1)
        assert a["lock_state"] == "gesperrt" and a["folder_id"] == t.system["gesperrt"] and a["origin_folder_id"] == t.lager
        assert a["lock_reason"].endswith("aussondern empfohlen – Platzhalter verformt"), a["lock_reason"]
        assert not [x for x in a["pruefungen"] if x["art"] == "aussonderung"]
        assert a["aussonderung_empfohlen"]["pruefung"] == pr["id"] and a["aussonderung_empfohlen"]["grund"] == \
            "Platzhalter verformt" and a["aussonderung_empfohlen"]["pruefer"] == "pruefer"
        assert a["aussondern"] == {"ok": True, "grund": ""}
        assert artikel(p, a1)["aussondern"] is None                 # Prüfer ohne „verwalten“
        liste = w.get(f"{API}/ordner/{t.system['gesperrt']}").json["ordner"]["artikel"]
        assert [x["aussonderung_empfohlen"] for x in liste if x["id"] == a1] == [True]
        text = " ".join(_pdf_text(w.get(f"/materialablage/pruefung/{pr['id']}/pdf").data).split())
        assert "aussondern empfohlen" in text and "Der Prüfer empfiehlt, den Artikel auszusondern" in text, text[:800]
        # Der Prüfer sondert nicht aus – auch nicht über die Route.
        assert aussondern(p, a1).status_code == 403
        r = aussondern(w, a1)
        assert r.status_code == 200, r.get_json()
        aid = r.json["aussonderung"]
        j = zeilen(t.app, "SELECT after_json FROM mat_audit WHERE entity = 'inspection' AND entity_id = ? "
                          "AND action = 'ausgesondert'", (aid,))
        assert f'"empfehlung": {pr["id"]}' in j[0]["after_json"], j
        x = zeilen(t.app, "SELECT basis_inspection_id, result, kind FROM mat_inspection WHERE id = ?", (aid,))[0]
        assert x == {"basis_inspection_id": None, "result": "aussondern", "kind": "aussonderung"}
        assert artikel(w, a1)["status"] == "ausgesondert"
    print("Ergebnis sperrt nur bestanden.")


# Herkunft: test_material_aussondern::test_bedingungen_materialwart
def test_bedingungen_materialwart():
    """E2 je Sperrart: frei 409; direkte Sperre (Rückruf, früher auch Sturz und Beschädigung) 409 bis zu einer Prüfung
    mit „instandsetzen“ oder „aussondern empfohlen“; Verlust sofort; Mangelmeldung 409 NUR_GEMELDET bis zu einer Prüfung; nach einer
    Freiprüfung und neuer Sperre wieder 409; nichts ändert sich bei einer Ablehnung."""
    from app.material.services import mangel
    from app.material.services import pruefung as dienst
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        w, p = t.w, t.k["pruefer"]
        a1, a2, a3 = t.art
        a4 = neuer_artikel(w, t.ids["hms"], t.lager, serial_no="AUS-4")["id"]
        a5 = neuer_artikel(w, t.ids["hms"], t.lager, serial_no="AUS-5")["id"]
        for iid in (a1, a2, a3, a4, a5):
            geprueft(t.app, iid)
        # Frei: nichts auszusondern.
        r = aussondern(w, a1)
        assert r.status_code == 409 and r.json["error"] == dienst.AUSSONDERN_NUR_GESPERRT, r.get_json()
        # Direkte Sperre ohne Prüfung.
        sperren(p, a1, "rueckruf")
        vorher = item(t.app, a1)
        r = aussondern(w, a1)
        assert r.status_code == 409 and r.json["error"] == dienst.AUSSONDERN_OHNE_PRUEFUNG, r.get_json()
        assert item(t.app, a1) == vorher
        assert artikel(w, a1)["aussondern"] == {"ok": False, "grund": dienst.AUSSONDERN_OHNE_PRUEFUNG}
        pr = pruefung(p, a1)
        assert festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhalter").status_code == 200
        assert artikel(w, a1)["aussonderung_empfohlen"] is None
        assert aussondern(w, a1).status_code == 200
        # Verlust: sofort.
        sperren(p, a2, "verlust")
        assert aussondern(w, a2, "verlust").status_code == 200
        # Mangelmeldung: erst nach einer Prüfung.
        assert melden(w, a3).status_code == 201
        r = aussondern(w, a3)
        assert r.status_code == 409 and r.json["error"] == mangel.NUR_GEMELDET, r.get_json()
        neue_sekunde()
        pr = pruefung(p, a3)
        assert festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Platzhalter").status_code == 200
        assert aussondern(w, a3).status_code == 200
        assert zeilen(t.app, "SELECT closed_at FROM mat_defect_report WHERE item_id = ?", (a3,))[0]["closed_at"]
        # Freiprüfung, danach eine neue Sperre: die alte Prüfung zählt nicht mehr.
        pr = pruefung(p, a4)
        assert festschreiben(p, pr["id"], ergebnis="instandsetzen", grund="Platzhalter").status_code == 200
        pr = pruefung(p, a4)
        assert festschreiben(p, pr["id"], ergebnis="einsatzbereit").status_code == 200
        sperren(p, a4, "rueckruf")
        r = aussondern(w, a4)
        assert r.status_code == 409 and r.json["error"] == dienst.AUSSONDERN_OHNE_PRUEFUNG, r.get_json()
        # Eine Prüfung am schon gesperrten Artikel mit „aussondern empfohlen“ hält die Sperre und macht den Weg frei.
        pr = pruefung(p, a4)
        assert festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Platzhalter").status_code == 200
        a = artikel(w, a4)
        assert a["lock_reason"].startswith("Rückruf") and a["aussonderung_empfohlen"]["pruefung"] == pr["id"]
        assert aussondern(w, a4).status_code == 200
        # Rückruf-Sperre (wie früher Sturz).
        sperren(p, a5, "rueckruf")
        assert aussondern(w, a5).status_code == 409
    print("Bedingungen des Materialwarts bestanden.")


# Herkunft: test_material_aussondern::test_mangel_lebensende_berichtigung
def test_mangel_lebensende_berichtigung():
    """Mangel an einem Punkt, den das Formular als „kritisch“ übergab: „einsatzbereit“ bleibt wählbar (die Sperre ist am
    03.11.2026 entfallen), „aussondern empfohlen“ geht. Lebensende erreicht: „einsatzbereit“ aus. Berichtigung einer
    Empfehlung zu „einsatzbereit“ gibt frei (Freiprüfung); die Empfehlung ist danach weg."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        w, p = t.w, t.k["pruefer"]
        a1 = t.art[0]
        geprueft(t.app, a1)
        pr = pruefung(p, a1)
        url = f"{API}/pruefungen/{pr['id']}/punkte"
        pk = punkte_von(pr)
        assert p.put(f"{url}/{pk['Testpunkt Verschluss']}", json={"wert": "nein", "notiz": "Platzhalter klemmt"}).status_code == 200
        assert p.post(f"{url}/{pk['Testpunkt Verschluss']}/foto", data={"file": (jpeg(), "m.jpg")}, headers=H,
                      content_type="multipart/form-data").status_code == 200
        assert p.get(f"{API}/pruefungen/{pr['id']}").json["pruefung"]["einsatzbereit_gesperrt"] == []
        assert festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen").status_code == 200   # Mangel: ohne Grund
        # Lebensende erreicht (textil).
        h = _heute()
        alt = neuer_artikel(w, t.ids["gurt"], t.lager, manufactured_on=f"{h.year - 11}-01")["id"]
        pr = pruefung(p, alt)
        pk = punkte_von(pr)
        p.put(f"{API}/pruefungen/{pr['id']}/punkte/{pk['Testpunkt Messwert']}", json={"wert": "1"})
        assert festschreiben(p, pr["id"], ergebnis="einsatzbereit").status_code == 400
        r = festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Lebensdauer überschritten")
        assert r.status_code == 200 and artikel(w, alt)["lock_state"] == "gesperrt", r.get_json()
        # Berichtigung einer Empfehlung.
        b = neuer_artikel(w, t.ids["hms"], t.lager, serial_no="BER-1")["id"]
        geprueft(t.app, b)
        pr = pruefung(p, b)
        assert festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Platzhalter").status_code == 200
        r = p.post(f"{API}/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter verwechselt"})
        assert r.status_code in (200, 201), r.get_json()
        neu = r.json["pruefung"]
        assert festschreiben(p, neu["id"], ergebnis="einsatzbereit").status_code == 200
        a = artikel(w, b)
        assert a["lock_state"] == "frei" and a["aussonderung_empfohlen"] is None and a["folder_id"] == t.lager
    print("Mangel, Lebensende und Berichtigung bestanden.")


# Herkunft: test_material_aussondern::test_durchgang_und_altbestand
def test_durchgang_und_altbestand():
    """Im Durchgang zählt „aussondern empfohlen“ als erledigt; das Sammelprotokoll nennt „davon aussondern empfohlen“.
    Altbestand: eine Prüfung mit „aussondern“ (vor Schritt 28) heißt „aussondern (ausgesondert)“, lässt sich nicht
    berichtigen, und das Sammelprotokoll zählt sie als „davon ausgesondert“."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        w, p = t.w, t.k["pruefer"]
        for iid in t.art:
            geprueft(t.app, iid)
        rid = w.post(f"{API}/durchgaenge", json={"folder_id": t.lager, "titel": "Platzhalter"}).json["durchgang"]["id"]
        pr = pruefung(p, t.art[0], durchgang_id=rid)
        assert festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Platzhalter").status_code == 200
        for iid in t.art[1:]:
            pr = pruefung(p, iid, durchgang_id=rid)
            assert festschreiben(p, pr["id"], ergebnis="einsatzbereit").status_code == 200
        assert w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={}).status_code == 200
        haupt = " ".join(_pdf_text(w.get(f"/materialablage/durchgang/{rid}/sammelprotokoll").data).split())
        assert "davon aussondern empfohlen 1" in haupt and "davon ausgesondert" not in haupt, haupt[:900]
        # Altbestand: eine Prüfung mit „aussondern“, wie sie vor Schritt 28 entstand (direkt in der Tabelle).
        alt = neuer_artikel(w, t.ids["hms"], t.lager, serial_no="ALT-1")["id"]
        conn = roh(t.app)
        with conn:
            jetzt = "2026-01-02T10:00:00+00:00"
            xid = conn.execute("INSERT INTO mat_inspection (item_id, inspector_name, inspected_on, kind, result, reason, "
                               "completed_at, created_at, updated_at) VALUES (?, 'Altprüfer', '2026-01-02', 'eingang', "
                               "'aussondern', 'Platzhalter alt', ?, ?, ?)", (alt, jetzt, jetzt, jetzt)).lastrowid
        conn.close()
        x = w.get(f"{API}/pruefungen/{xid}").json["pruefung"]
        assert x["ergebnis"] == "aussondern" and x["ergebnis_text"] == "aussondern (ausgesondert)", x
        with t.app.app_context():
            from app.material.services import pruefung as dienst
            p_alt = zeilen(t.app, "SELECT * FROM mat_inspection WHERE id = ?", (xid,))[0]
            assert dienst.berichtigbar(p_alt)["ok"] is False
    print("Durchgang und Altbestand bestanden.")


# Herkunft: test_material_aussonderung_datum::test_grenzen
def test_aussonderungsdatum():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        gid, _ = gliederung(w)
        lager = w.post("/api/material/ordner", json={"name": "Lager", "kind": "standort", "parent_id": gid}).json["ordner"]["id"]
        h = _heute()
        heute, gestern = h.isoformat(), (h - timedelta(days=1)).isoformat()
        # Metall, nach einer Prüfung gesperrt: die letzte Prüfung (heute) ist die Grenze.
        a = neuer_artikel(w, ids["hms"], lager, manufactured_on=f"{h.year - 2}-06")
        with app.app_context():
            from app import db
            db.execute("UPDATE mat_item SET created_at = ? WHERE id = ?", (f"{h.year - 2}-01-01T00:00:00+00:00", a["id"]))
        pruefung_festschreiben(p1, a["id"], ergebnis="instandsetzen", grund="Platzhalter: Riss")
        aus = lambda datum: w.post(f"/api/material/artikel/{a['id']}/aussondern", json={"grund": "irreparabel", "datum": datum})  # noqa: E731
        # Zukunft und vor der Erfassung: wie bisher 400.
        assert aus((h + timedelta(days=1)).isoformat()).status_code == 400
        r = aus(f"{h.year - 3}-12-31")
        assert r.status_code == 400 and "Erfassung" in r.json["error"], r.get_json()
        # Vor der letzten abgeschlossenen Prüfung (heute): 409 mit beiden Daten im Klartext.
        r = aus(gestern)
        assert r.status_code == 409 and "letzten Prüfung" in r.json["error"], r.get_json()
        assert gestern[8:10] + "." in r.json["error"] and heute[8:10] + "." in r.json["error"], r.get_json()
        # Nichts davon hat ausgesondert.
        assert w.get(f"/api/material/artikel/{a['id']}").json["artikel"]["status"] == "gesperrt"
        # Am Tag der letzten Prüfung geht es.
        r = aus(heute)
        assert r.status_code == 200, r.get_json()
        assert r.json["artikel"]["status"] == "ausgesondert" and r.json["artikel"]["pruefungen"][0]["datum"] == heute, r.json["artikel"]["pruefungen"][0]
        # Metall ohne Prüfung, Herstelldatum als Monat (der erste Tag zählt): Verlust gemeldet, Aussonderung am Vortag 409.
        c = neuer_artikel(w, ids["hms"], lager, manufactured_on=f"{h.year - 2}-06", serial_no="C-1")
        with app.app_context():
            from app import db
            db.execute("UPDATE mat_item SET created_at = ? WHERE id = ?", (f"{h.year - 2}-01-01T00:00:00+00:00", c["id"]))
        assert p1.post(f"/api/material/artikel/{c['id']}/sperren", json={"grund": "verlust"}).status_code == 200
        r = w.post(f"/api/material/artikel/{c['id']}/aussondern", json={"grund": "verlust", "datum": f"{h.year - 2}-05-31"})
        assert r.status_code == 409 and "Herstelldatum" in r.json["error"] and f"01.06.{h.year - 2}" in r.json["error"], r.get_json()
        # Am Herstelltag selbst hält erst die Sperre (heute gemeldet) – das Herstelldatum ist durch; heute geht es.
        r = w.post(f"/api/material/artikel/{c['id']}/aussondern", json={"grund": "verlust", "datum": f"{h.year - 2}-06-01"})
        assert r.status_code == 409 and "vor der Sperre" in r.json["error"] and "Herstelldatum" not in r.json["error"], r.get_json()
        assert h.strftime("%d.%m.%Y") in r.json["error"], r.get_json()
        r = w.post(f"/api/material/artikel/{c['id']}/aussondern", json={"grund": "verlust", "datum": gestern})
        assert r.status_code == 409 and "vor der Sperre" in r.json["error"], r.get_json()
        assert w.post(f"/api/material/artikel/{c['id']}/aussondern", json={"grund": "verlust", "datum": heute}).status_code == 200
        # Textil ohne Prüfung, Herstelldatum als Tag: Verlust gemeldet, Aussonderung am Vortag der Herstellung 409, am Tag 200.
        b = neuer_artikel(w, ids["gurt"], lager, manufactured_on=f"{h.year - 1}-03-15")
        with app.app_context():
            from app import db
            db.execute("UPDATE mat_item SET created_at = ? WHERE id = ?", (f"{h.year - 1}-01-01T00:00:00+00:00", b["id"]))
        assert p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "verlust"}).status_code == 200
        r = w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "verlust", "datum": f"{h.year - 1}-03-14"})
        assert r.status_code == 409 and "Herstelldatum" in r.json["error"], r.get_json()
        r = w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "verlust", "datum": f"{h.year - 1}-03-15"})
        assert r.status_code == 409 and "vor der Sperre" in r.json["error"], r.get_json()
        # Altbestand ohne Journaleintrag der Sperre (vor dem Journal gesperrt): dann hält nur das Herstelldatum.
        d = neuer_artikel(w, ids["gurt"], lager, manufactured_on=f"{h.year - 1}-03-15", serial_no="D-1")
        with app.app_context():
            from app import db
            db.execute("UPDATE mat_item SET created_at = ?, lock_state = 'verloren', lock_reason = 'Platzhalter' "
                       "WHERE id = ?", (f"{h.year - 1}-01-01T00:00:00+00:00", d["id"]))
        r = w.post(f"/api/material/artikel/{d['id']}/aussondern", json={"grund": "verlust", "datum": f"{h.year - 1}-03-15"})
        assert r.status_code == 200, r.get_json()
        assert w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "verlust", "datum": heute}).status_code == 200
    print("Aussonderungsdatum: Grenzen bestanden.")


# Herkunft: test_material::test_aussonderungsprotokoll
def test_aussonderungsprotokoll():
    """Jede Aussonderung hat ihr eigenes festgeschriebenes Protokoll – aus der Prüfung und durch den Materialwart."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        gid, system = gliederung(w)
        h = _heute()
        alt = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{h.year - 11}-01")
        pr = starten(p1, alt["id"]).json["pruefung"]
        p1.put(f"/api/material/pruefungen/{pr['id']}/punkte/{punkte_von(pr)['Testpunkt Messwert']}", json={"wert": "1"})
        r = festschreiben(p1, pr["id"], ergebnis="aussondern_empfohlen", grund="Lebensdauer überschritten")
        assert r.status_code == 200, r.get_json()
        # Seit Schritt 28 sondert der Materialwart nach der Empfehlung aus.
        assert w.post(f"/api/material/artikel/{alt['id']}/aussondern", json={"grund": "lebensdauer"}).status_code == 200
        lauf = w.get(f"/api/material/artikel/{alt['id']}").json["artikel"]["pruefungen"]
        aus, pruef = lauf[0], lauf[1]
        jahr = h.year
        assert aus["art"] == "aussonderung" and aus["protokoll"]["id"] == f"A-{jahr}-{aus['id']:06d}", aus
        assert pruef["protokoll"]["id"] == f"P-{jahr}-{pr['id']:06d}"
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, aus["id"])["pdf_path"]))))
        assert "Aussonderungsprotokoll" in text and pruef["protokoll"]["id"] in text and "Lebensdauer überschritten" in text
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, pr["id"])["pdf_path"]))))
        assert "aussondern empfohlen" in text and "Der Prüfer empfiehlt" in text, text[:800]
        # Ein ausgesonderter Artikel lässt sich nicht berichtigen.
        assert p1.post(f"/api/material/pruefungen/{pr['id']}/berichtigen", json={"grund": "x"}).status_code == 409
        # Durch den Materialwart: nur mit hinterlegter Unterschrift.
        b = neuer_artikel(w, ids["hms"], gid)
        assert p1.post(f"/api/material/artikel/{b['id']}/sperren", json={"grund": "verlust"}).status_code == 200
        assert w.delete("/api/material/unterschrift", headers=H).status_code == 200
        r = w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "verlust", "bemerkung": "Seit Übung weg"})
        assert r.status_code == 403 and "Unterschrift" in r.json["error"], r.get_json()
        unterschreiben(w)
        r = w.post(f"/api/material/artikel/{b['id']}/aussondern", json={"grund": "verlust", "bemerkung": "Seit Übung weg"})
        assert r.status_code == 200, r.get_json()
        aid = r.json["aussonderung"]
        zeile = protokoll_zeile(app, aid)
        assert zeile["protocol_id"] == f"A-{jahr}-{aid:06d}" and zeile["locked_login"] == "wart@example.org"
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, zeile["pdf_path"]))))
        assert "Verlust" in text and "Seit Übung weg" in text and "Materialwart" in text and b["inventory_no"] in text
        assert "verloren" in text, text[:900]
        r = k["fuehrung"].get(f"/materialablage/pruefung/{aid}/pdf")
        assert r.status_code == 200 and r.mimetype == "application/pdf"
    print("Aussonderungsprotokolltest bestanden.")


# Herkunft: test_material_a4_n5::test_a4_zaehlung_und_filter
def test_empfohlen_zaehlung_und_filter():
    with tempfile.TemporaryDirectory() as tmp:
        t = nordsued_welt(tmp)
        a1 = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="A4-1")["id"]
        a2 = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="A4-2")["id"]
        a3 = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="A4-3")["id"]
        b1 = neuer_artikel(t.wart_b, t.ids["hms"], t.gb, serial_no="A4-B1")["id"]
        pruefung_festschreiben(t.p, a1, ergebnis="aussondern_empfohlen", grund="Platzhalter")
        pruefung_festschreiben(t.p, a2, ergebnis="instandsetzen", grund="Platzhalter")              # gesperrt, aber keine Empfehlung
        pruefung_festschreiben(t.p, a3, ergebnis="aussondern_empfohlen", grund="Platzhalter")
        pruefung_festschreiben(t.p, b1, ergebnis="aussondern_empfohlen", grund="Platzhalter")

        def zahl(c):
            return [(x["ordner_id"], x["gliederung"], x["anzahl"]) for x in c.get(f"{API}/start").json["aussonderung_empfohlen"]]
        assert zahl(t.w) == [(t.sys_a["gesperrt"], "OG Nordstadt", 2)]
        assert zahl(t.wart_b) == [(t.sys_b["gesperrt"], "OG Südstadt", 1)]
        assert zahl(t.mv) == [(t.sys_a["gesperrt"], "OG Nordstadt", 2), (t.sys_b["gesperrt"], "OG Südstadt", 1)]
        assert zahl(t.p) == [] and zahl(t.k["fuehrung"]) == []            # prüfen bzw. lesen: kein Aussondern
        # Filter im „Gesperrt“-Ordner: nur die Empfehlungen, mit Zahl und Kategorien unter dem Filter.
        url = f"{API}/ordner/{t.sys_a['gesperrt']}"
        o = t.w.get(url).json["ordner"]
        assert o["empfohlen"] == 2 and o["artikel_gesamt"] == 3, o["artikel_gesamt"]
        o = t.w.get(f"{url}?status=aussonderung_empfohlen").json["ordner"]
        assert sorted(x["id"] for x in o["artikel"]) == [a1, a3] and o["artikel_gesamt"] == 2
        assert all(x["aussonderung_empfohlen"] for x in o["artikel"])
        assert sum(k["n"] for k in o["kategorien"]) == 2
        (kat_hms,) = [k["id"] for k in t.w.get(url).json["ordner"]["kategorien"]]               # alle Karabiner
        o = t.w.get(f"{url}?status=aussonderung_empfohlen&kategorie={kat_hms}").json["ordner"]
        assert sorted(x["id"] for x in o["artikel"]) == [a1, a3] and o["empfohlen"] == 2
        o = t.w.get(f"{url}?status=aussonderung_empfohlen&kategorie={kat_hms + 999}").json["ordner"]
        assert o["artikel"] == [] and o["empfohlen"] == 0
        assert t.w.get(f"{url}?status=unsinn").status_code == 400
        # Der Leser sieht den Filter auch (Zahl wie die Liste), aussondern darf er nicht – auf der Übersicht nichts.
        assert t.k["fuehrung"].get(url).json["ordner"]["empfohlen"] == 2
        # Nach dem Aussondern fällt der Artikel heraus.
        assert t.w.post(f"{API}/artikel/{a1}/aussondern", json={"grund": "irreparabel"}).status_code == 200
        assert zahl(t.w) == [(t.sys_a["gesperrt"], "OG Nordstadt", 1)]
    print("A4 bestanden.")


# --- 5. Löschkonzept: Konto löschen, Prüfnachweise und Dokumente bleiben  -----------------------------------------------


# Herkunft: test_material_zuordnung::test_loeschkonzept
def test_loeschkonzept():
    """Ein Konto mit Freigaben (auch einer abgelaufenen), Zuordnungen, einem Entwurf, einer festgeschriebenen Prüfung,
    Meldungen (gemacht und bearbeitet) und Suchprotokoll wird gelöscht. Danach: Freigaben weg (mit Journal), Zuordnungen
    gelöst (mit Journal), der Entwurf ohne Namen und ohne Urkundennummer, die festgeschriebene Prüfung unverändert,
    Meldungen und Suchprotokoll ohne Namen; das Journal ist nur gewachsen; der Kontoverweis ist unauflösbar.
    material-folgen hat vorher richtig gezählt. Bricht das Löschen ab, bleibt alles stehen."""
    with post_der_meldungen(), tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager, art, p = loeschkonzept_welt(tmp)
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
        assert ohne_kennung(nachher[:len(vorher)]) == ohne_kennung(vorher)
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


# Herkunft: test_material_zuordnung::test_pruefnachweise_bleiben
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
        app, k, ids, gid, system, lager, art, p = loeschkonzept_welt(tmp)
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
                x["dateien"] = {d: datei_summe(d) for d in dateien}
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
        assert ohne_kennung(nachher["mat_audit"][:len(vorher["mat_audit"])]) == ohne_kennung(vorher["mat_audit"])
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


# Herkunft: test_material_zuordnung::test_dokument_im_protokoll_bleibt
def test_dokument_im_protokoll_bleibt():
    """Ein Prüfprotokoll nennt die am Prüftag gültigen Dokumente mit Prüfsumme – auch die der Kategorie. Zieht das
    Produkt danach in eine andere Kategorie, ist die alte leer; löschen ließ sie sich bisher samt Dokumentdatei. Jetzt:
    409, Dokument und Datei bleiben (Prüfnachweise werden unbefristet aufbewahrt). Eine Kategorie, deren Dokumente in
    keinem Protokoll stehen, lässt sich weiter löschen."""
    with post_der_meldungen(), tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager, art, p = loeschkonzept_welt(tmp)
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


# --- 6. Migration: Schritt 41 und Schritt 28  ---------------------------------------------------------------------------


# Herkunft: test_material_lebensdauer::test_migration
def test_migration_41():
    """Frisch: Tabelle mit Startwerten, Spalten, Trigger; 40 → 41 mit Altbestand (an einer Kopie im Testordner):
    retire_by einmal nachgerechnet (Journal „Einführung“ nur bei geändertem Datum), alte Prüfungen ohne Angabe; zweiter
    Lauf ändert nichts; bestand_leeren kennt die neue Tabelle."""
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        with app.app_context():
            from app import db
            from app.material import models
            assert db.query("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'", one=True)["wert"] \
                == str(models.SCHEMA_VERSION)                                   # seit Schritt 42 nicht mehr das Ende
            assert [(r["code"], r["lifetime_years"], r["active"]) for r in db.query(
                "SELECT * FROM mat_usage_class ORDER BY position")] == [
                ("ohne", 10, 1), ("1-2", 8, 1), ("3-5", 7, 1), ("bis10", 6, 1), ("unbekannt", 6, 1)]
            namen = {r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type = 'trigger'")}
            assert {"mat_inspection_nutzung_fest", "mat_usage_class_fest", "mat_usage_class_bleibt"} <= namen
            assert db.query("SELECT wert FROM mat_meta WHERE schluessel = 'lebensdauer_nachgerechnet'", one=True)
            for tab, spalte, _ in models.SPALTEN_41:
                assert spalte in [r["name"] for r in db.query(f"PRAGMA table_info({tab})")], (tab, spalte)
            try:
                db.execute("DELETE FROM mat_usage_class WHERE code = 'ohne'")
                raise AssertionError("Löschen müsste scheitern")
            except sqlite3.IntegrityError:
                pass
            from app.material.services import bestand_leeren
            assert bestand_leeren.einordnen(db.get_db()) == []
    with tempfile.TemporaryDirectory() as tmp:
        # Stand 40 mit Altbestand: ein alter Gurt (Herstellergrenze in der Zukunft, mit der Vorgabe 3–5x – 7 Jahre –
        # erreicht; die „Alte OG“ hat keine Startklasse), eine Prüfung ohne Angabe, ein Karabiner.
        alt = _heute().replace(day=1) - timedelta(days=int(8 * 365.25))

        def altbestand():
            app, k = umgebung(tmp)
            ids = katalog_grund(k["adm"])
            pruef_formulare(k["katalog"], ids)
            with app.app_context():
                from app import db
                gid = db.execute("INSERT INTO mat_folder (parent_id, name, kind, created_at, updated_at) VALUES "
                                 "(NULL, 'Alte OG', 'gliederung', datetime('now'), datetime('now'))")
                for art, name in (("gesperrt", "Gesperrt"), ("ausgesondert", "Ausgesondert")):
                    db.execute("INSERT INTO mat_folder (parent_id, name, kind, system_kind, position, created_at, updated_at) "
                               "VALUES (?, ?, 'sonstiges', ?, 100000, datetime('now'), datetime('now'))", (gid, name, art))
                rb = alt.replace(year=alt.year + 10).isoformat()
                g = db.execute("INSERT INTO mat_item (product_id, folder_id, serial_no, inventory_no, manufactured_on, "
                               "retire_by, lock_state, next_due_on, qr_token, created_at, updated_at) VALUES "
                               "(?, ?, 'ALT-G', 'M-900001', ?, ?, 'frei', ?, 'alt-g', datetime('now'), datetime('now'))",
                               (ids["gurt"], gid, alt.strftime("%Y-%m"), rb, (_heute() + timedelta(days=200)).isoformat()))
                db.execute("INSERT INTO mat_item (product_id, folder_id, serial_no, inventory_no, lock_state, next_due_on, "
                           "qr_token, created_at, updated_at) VALUES (?, ?, 'ALT-K', 'M-900002', 'frei', ?, 'alt-k', "
                           "datetime('now'), datetime('now'))", (ids["hms"], gid, (_heute() + timedelta(days=200)).isoformat()))
                db.execute("INSERT INTO mat_inspection (item_id, inspector_name, inspector_certificate, inspected_on, kind, "
                           "result, completed_at, created_at, updated_at) VALUES (?, 'Alt', '1', ?, 'eingang', 'einsatzbereit', "
                           "datetime('now'), datetime('now'), datetime('now'))", (g, (alt + timedelta(days=400)).isoformat()))
                db.execute("UPDATE mat_item SET last_inspected_on = ? WHERE id = ?", ((alt + timedelta(days=400)).isoformat(), g))
                return g
        g = bis_schritt(40)(altbestand)
        pfad = os.path.join(tmp, "stroemis.db")
        con = sqlite3.connect(pfad)
        assert con.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "40"
        assert not con.execute("SELECT 1 FROM mat_meta WHERE schluessel = 'lebensdauer_nachgerechnet'").fetchone()
        vorher = con.execute("SELECT retire_by FROM mat_item WHERE id = ?", (g,)).fetchone()[0]
        con.close()
        app = make_app(tmp)                                  # 40 → 41, danach das einmalige Nachrechnen
        neu = item(app, g)
        assert neu["retire_by"] < vorher and neu["retire_by"] <= _heute().isoformat(), (vorher, neu)
        assert neu["lifetime_class"] == "3-5" and neu["retire_by_reason"] == "nutzung"
        j = lebensende_journal(app, g)
        assert len(j) == 1 and '"grund": "Einführung"' in j[0]["after_json"], j
        assert zeilen(app, "SELECT user_name FROM mat_audit WHERE action = 'lebensende'")[0]["user_name"].startswith("Einführung")
        assert zeilen(app, "SELECT usage_class FROM mat_inspection WHERE item_id = ?", (g,))[0]["usage_class"] is None
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_audit WHERE action = 'lebensende'")[0]["n"] == 1   # Karabiner nicht
        # Zweiter Lauf: nichts ändert sich.
        make_app(tmp)
        assert item(make_app(tmp), g) == neu
        assert len(lebensende_journal(app, g)) == 1
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'lebensdauer_nachgerechnet'")[0]["wert"] == "2"
        # Ein Bestand, der noch mit Stand 1 nachgerechnet wurde (dev vor der Vorgabe 3–5x), rechnet beim nächsten Start
        # einmal nach – danach Stand 2, ein weiterer Start tut nichts.
        con = sqlite3.connect(pfad)
        con.execute("UPDATE mat_meta SET wert = '1' WHERE schluessel = 'lebensdauer_nachgerechnet'")
        con.execute("UPDATE mat_item SET retire_by = ? WHERE id = ?", (vorher, g))
        con.commit()
        con.close()
        app = make_app(tmp)
        assert item(app, g)["retire_by"] == neu["retire_by"]
        assert len(lebensende_journal(app, g)) == 2
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'lebensdauer_nachgerechnet'")[0]["wert"] == "2"
        make_app(tmp)
        assert len(lebensende_journal(app, g)) == 2
    print("Migration bestanden.")


# Herkunft: test_material_aussondern::test_schritt_28
def test_schritt_28():
    """Frisch = migriert (27 → 28), Trigger und Indizes in genau ihrer Fassung zurück, Zeilen und Zähler bleiben, zweiter
    Lauf ändert nichts; der Schutz festgeschriebener Prüfungen wirkt danach weiter; der neue Wert geht, ein unbekannter
    nicht."""
    from app.material import models
    with tempfile.TemporaryDirectory() as frisch:
        make_app(frisch)
        schema_frisch = _schema(os.path.join(frisch, "stroemis.db"))
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        bis_schritt(27)(make_app, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        sql_27 = conn.execute("SELECT sql FROM sqlite_master WHERE name = 'mat_inspection'").fetchone()[0]
        assert "'aussondern_empfohlen'" not in sql_27
        trigger_27 = sorted(conn.execute("SELECT name, sql FROM sqlite_master WHERE type IN ('trigger', 'index')"))
        conn.close()
        t = psa_aufbau(tmp)                     # startet die App: 27 → 28
        assert zeilen(t.app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        schema = _schema(pfad)
        assert schema == schema_frisch, _unterschied(schema, schema_frisch)
        conn = sqlite3.connect(pfad)
        # Schritt 28 legt jeden Trigger und Index in seiner genauen Fassung wieder an; Schritt 30, 31, 32, 35 und 36 kommen
        # nur dazu (32 ersetzt fünf Trigger aus 30 unter demselben Namen; 35: Trigger und Index der Prüfformular-Übernahme,
        # 36 fasst drei davon neu und bringt vier dazu).
        neu_30 = {x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0]
                  for x in models.SCHRITT_30 + models.TRIGGER_32_ZEILE + models.TRIGGER_32_ARTIKEL + models.TRIGGER_35
                  + models.TRIGGER_36}
        neu_30.add("idx_mat_product_formular_von")
        # Schritt 38: Trigger und Indizes des Formular-Pools (mat_form neu aufgebaut, dazu mat_formular und Zuweisungen).
        neu_30 |= trigger_38()[0] | trigger_39() | trigger_41() | trigger_42() | {"ux_mat_form_aktiv", "ux_mat_formular_uid", "idx_mat_formular_kategorie",
                                     "ux_mat_zuweisung_kategorie", "ux_mat_zuweisung_produkt", "idx_mat_zuweisung_formular"}
        nachher = sorted(r for r in conn.execute("SELECT name, sql FROM sqlite_master WHERE type IN ('trigger', 'index')")
                         if r[0] not in neu_30 and "mat_lebenslauf" not in r[0])
        # Schritt 37 entfernt idx_mat_form_wiki und die Wächter mat_item_kein_teil*; Schritt 38 die Indizes von mat_form
        # in der alten Form (Ziel und Version, aktiv je Ziel).
        assert nachher == [r for r in trigger_27 if r[0] not in objekte_weg_37() | neu_30 | {
            "ux_mat_form_cat_version", "ux_mat_form_prod_version", "ux_mat_form_cat_aktiv", "ux_mat_form_prod_aktiv"}]
        conn.close()
        # Eine festgeschriebene Prüfung (nach dem Umbau entstanden) bleibt geschützt; der Zähler wächst weiter.
        p = t.k["pruefer"]
        a1 = t.art[0]
        geprueft(t.app, a1)
        pr = pruefung(p, a1)
        assert festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Platzhalter").status_code == 200
        conn = roh(t.app)
        try:
            for befehl in ("UPDATE mat_inspection SET result = 'einsatzbereit' WHERE id = ?",
                           "DELETE FROM mat_inspection WHERE id = ?"):
                try:
                    conn.execute(befehl, (pr["id"],))
                except sqlite3.IntegrityError:
                    conn.rollback()
                else:
                    raise AssertionError(f"nicht abgewiesen: {befehl}")
            try:
                conn.execute("INSERT INTO mat_inspection (item_id, inspected_on, kind, result, created_at, updated_at) "
                             "VALUES (?, '2026-01-01', 'eingang', 'weg', 'x', 'x')", (a1,))
            except sqlite3.IntegrityError as exc:
                assert "CHECK" in str(exc), exc
                conn.rollback()
            else:
                raise AssertionError("unbekanntes Ergebnis nicht abgewiesen")
        finally:
            conn.close()
        # Zweiter Lauf ändert nichts.
        conn = sqlite3.connect(pfad)
        conn.execute("BEGIN")
        n = conn.total_changes
        models._schritt_28(conn)
        assert conn.total_changes == n
        conn.rollback()
        conn.close()
    print("Schritt 28 bestanden.")


if __name__ == "__main__":
    test_rechnung()
    test_pruefformular()
    test_einsatzbereit_gesperrt()
    test_von_hand_vorgezogen()
    test_vorgabe_startklasse()
    test_nachziehen()
    test_vorgezogen_bleibt()
    test_listen()
    test_beschriftung()
    test_sperre_und_aussonderung()
    test_ergebnis_sperrt_nur()
    test_bedingungen_materialwart()
    test_mangel_lebensende_berichtigung()
    test_durchgang_und_altbestand()
    test_aussonderungsdatum()
    test_aussonderungsprotokoll()
    test_empfohlen_zaehlung_und_filter()
    test_loeschkonzept()
    test_pruefnachweise_bleiben()
    test_dokument_im_protokoll_bleibt()
    test_migration_41()
    test_schritt_28()
    print("Alle Tests der Lebensdauer und Aussonderung bestanden.")
