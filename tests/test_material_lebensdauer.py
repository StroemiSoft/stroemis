"""Nutzungserfassung und Lebensdauerrechnung (Schema 41; Konzept des Nutzers vom 30.11.2026, Bauentwurf und Entscheidungen
in planung/lebensdauer). python tests/test_material_lebensdauer.py  oder  pytest tests/test_material_lebensdauer.py

Jede Prüfung eines Artikels mit Herstellerlebensdauer (textil und „sonstiges“ mit Lebensdauer) nennt die Nutzung seit der
letzten Prüfung; die reine Rechnung (services/lebensdauer.rechnen) setzt daraus retire_by = min(Nutzung, Herstellergrenze,
von Hand vorgezogen). Geprüft werden die Rechnung (Rechenbeispiel des Konzepts als Testfall 1, die untere Grenze als 2,
Sonderfälle), das Pflichtfeld im Prüfformular samt Vorschau und Sperre „einsatzbereit“, das Nachrechnen bei jeder
Änderung, Listen und Filter, Startklasse, Wertetabelle und Rechte, Protokoll und Lebenslauf, die Migration (frisch,
40 → 41 mit Altbestand, zweiter Lauf) und kurz die Oberfläche in Chromium (echte App, Server im Faden; ohne Chromium
übersprungen). Alle Namen, Nummern und Daten sind Platzhalter – die Jahre der Klassen sind die Startwerte der
Wertetabelle aus dem Konzept."""
import os
import random
import sqlite3
import sys
import tempfile
from datetime import date, timedelta

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from test_material import (H, _heute, abschluss, gliederung, katalog_grund, neuer_artikel, pdf_seiten,  # noqa: E402
                           pruef_formulare, punkte_von, starten, umgebung)

MAT = os.path.join(WURZEL, "app/material/static/material.js")
JAHRE = {"ohne": 10, "1-2": 8, "3-5": 7, "bis10": 6, "unbekannt": 6}
UNTEN = {"ohne": 10, "1-2": 6, "3-5": 6, "bis10": 6, "unbekannt": 6}       # untere Grenze der Spannen (Konzept)
# Das Rechenbeispiel des Konzepts: Herstellung 01.03.2022, Erstgebrauch 01.06.2022, 10 Jahre laut Hersteller.
BEISPIEL = [(date(2023, 5, 15), "1-2"), (date(2024, 5, 10), "bis10"), (date(2025, 5, 5), "3-5"), (date(2026, 5, 12), "1-2")]
STICHTAG = date(2026, 11, 30)


def _r(**k):
    from app.material.services.lebensdauer import rechnen
    return rechnen(**k)


# --- 1. Die reine Rechnung --------------------------------------------------------------------------------------------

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


# --- 2. Prüfformular, Festschreiben, Nachrechnen ---------------------------------------------------------------------

class T:
    pass


def aufbau(tmp):
    """Gliederung mit Lager (Startklasse aus gliederung(): „ohne“); Gurt textil 10 Jahre, Karabiner Metall, Helm „sonstiges“
    mit 10 Jahren (Fundstelle Platzhalter), Weste „sonstiges“ ohne Lebensdauer. Formulare für alle Kategorien."""
    t = T()
    t.app, t.k = umgebung(tmp)
    t.ids = katalog_grund(t.k["adm"])
    pruef_formulare(t.k["katalog"], t.ids)
    t.w, t.p, t.mv, t.adm = t.k["wart"], t.k["pruefer"], t.k["katalog"], t.k["adm"]
    for name, felder in (("helm", {"lifetime_years": 10, "lifetime_source": "Platzhalter: Anleitung"}), ("weste", {})):
        r = t.mv.post("/api/material/produkte", json=dict({
            "category_id": t.ids["karabiner"], "manufacturer": "Testwerk", "model": f"Sonder {name}", "article_no": f"SO-{name}",
            "material_kind": "sonstiges", "interval_months": 12}, **felder))
        assert r.status_code == 201, r.get_json()
        t.ids[name] = r.json["produkt"]["id"]
    t.gid, t.system = gliederung(t.w)
    t.fremd, _ = gliederung(t.adm, "Fremde OG", standard=False)
    with t.app.app_context():
        from app import db
        db.execute("UPDATE mat_usage_class SET lifetime_years = 10 WHERE code = 'ohne'")   # Startwert (gliederung() setzt 50)
    t.lager = ok(t.w.post("/api/material/ordner", json={"name": "Lager", "kind": "standort", "parent_id": t.gid}), 201)["ordner"]["id"]
    return t


def ok(r, code=200):
    assert r.status_code == code, (r.status_code, r.get_json())
    return r.get_json()


def zeilen(app, abfrage, args=()):
    with app.app_context():
        from app import db
        return [dict(r) for r in db.query(abfrage, args)]


def item(app, iid):
    return zeilen(app, "SELECT * FROM mat_item WHERE id = ?", (iid,))[0]


def entwurf(c, iid, **d):
    r = starten(c, iid, **d)
    assert r.status_code in (200, 201), r.get_json()
    return r.json["pruefung"]


def messwert(c, pr):
    """Der Pflicht-Zahlpunkt des Gurt-Formulars."""
    nr = punkte_von(pr).get("Testpunkt Messwert")
    if nr:
        ok(c.put(f"/api/material/pruefungen/{pr['id']}/punkte/{nr}", json={"wert": "1"}))


def lebensende_journal(app, iid):
    return zeilen(app, "SELECT after_json FROM mat_audit WHERE entity = 'item' AND entity_id = ? AND action = 'lebensende' "
                       "ORDER BY id", (iid,))


def test_pruefformular():
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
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


def test_einsatzbereit_gesperrt():
    """Regel 3: Liegt das NEUE Ablegedatum am Prüftag oder davor, ist „einsatzbereit“ gesperrt – auch wenn das alte noch
    reichte; eine Klasse, die das Ende hinter den Prüftag schiebt, gibt frei. Regel 4: vor der nächsten Fälligkeit."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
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


def test_von_hand_vorgezogen():
    """Entscheidung F1 a: Ein von Hand vorgezogenes Lebensende bleibt neben der Rechnung bestehen – retire_by = min(Nutzung,
    Herstellergrenze, von Hand); auch nach dem Festschreiben einer Prüfung, und Prüfung wie Artikel nennen „hand“."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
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


def test_vorgabe_startklasse():
    """Wunsch des Nutzers vom 30.11.2026 („Setze 3-5x als default ein bei den Ordnern bei der Nutzung“): Hat kein Ordner
    der Kette eine Startklasse, rechnet die Zeit ohne Angabe mit 3–5x jährlich (7 Jahre), nicht mit „nicht bekannt“."""
    vorgabe = {"code": "3-5", "label": "3–5x jährlich", "ordner": None}
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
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


def test_nachziehen():
    """Herstellung, Erstgebrauch, Produkt (direkt und per Antrag), Lebensdauer am Produkt (textil und „sonstiges“ leer ↔
    Wert), Startklasse, Verschieben von Artikeln und Ordnern, Wertetabelle und Neuberechnung – Journal nur bei geändertem
    retire_by, ausgesonderte bleiben."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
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


def test_listen():
    """Spalte „Lebensdauer“ (Prozent), Sortierung, Filter „Lebensende in 12 Monaten“ (bereits erreichte eingeschlossen)."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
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


# --- 3. Migration ---------------------------------------------------------------------------------------------------

def test_migration():
    """Frisch: Tabelle mit Startwerten, Spalten, Trigger; 40 → 41 mit Altbestand (an einer Kopie im Testordner):
    retire_by einmal nachgerechnet (Journal „Einführung“ nur bei geändertem Datum), alte Prüfungen ohne Angabe; zweiter
    Lauf ändert nichts; bestand_leeren kennt die neue Tabelle."""
    from test_material import make_app
    from test_material_trennung import bis_schritt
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


# --- 4. Oberfläche ------------------------------------------------------------------------------------------------

def test_statisch():
    with open(MAT, encoding="utf-8") as fh:
        js = fh.read()
    for stelle in ("function lebensdauerFeld(", "function nutzungHtml(", "function nutzungStand(", "async function lebensdauerSeite(",
                   'id="pr-nutzung"', "startklasse-vorschau", "LEBENSENDE_12", 'mehrDazu("startklasse")', '"Lebensende in 12 Monaten"'):
        assert stelle in js, stelle
    # Beschriftungen der neuen Journal-Felder und -Aktionen in beiden Dateien (wie beschriftung.py es verlangt).
    from app.material.services import beschriftung
    for feld in ("usage_class", "usage_start_class", "retire_by_calc", "lifetime_consumed"):
        assert feld in beschriftung.FELD and f"{feld}: " in js, feld
    assert beschriftung.AKTION["neu_berechnet"] == "Lebensdauer neu berechnet" and 'neu_berechnet: "Lebensdauer neu berechnet"' in js
    assert beschriftung.ENTITAET["usage_class"] == "Nutzungsklasse" and 'usage_class: "Nutzungsklasse"' in js
    assert beschriftung.wert_text("1-2", "usage_class") == "1–2x jährlich"
    # Touch-Regeln nur unter (pointer: coarse).
    with open(os.path.join(WURZEL, "app/material/static/material.css"), encoding="utf-8") as fh:
        css = fh.read()
    teil = css[css.index("/* Lebensdauer nach Nutzung (Schritt 41"):]
    assert "min-height: 44px" not in teil.split("@media (pointer: coarse)")[0]
    print("Statisch bestanden.")


def test_browser():
    from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    from test_material import freigeben, unterschreiben
    with Umgebung() as u:
        ids = katalog_grund(u.adm)
        pruef_formulare(u.adm, ids)
        gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
        freigeben(u.adm, gid, u.ids["pruefer"], "lesen")
        freigeben(u.adm, gid, u.ids["pruefer"], "pruefen")
        h = _heute()
        g = neuer_artikel(u.adm, ids["gurt"], gid, serial_no="LD-B1", manufactured_on=f"{h.year - 3}-{h.month:02d}")["id"]
        p = u._anmelden(mail("pruefer"), PASSWORT)
        unterschreiben(p)
        pr = entwurf(p, g)
        messwert(p, pr)
        ok(abschluss(p, pr["id"], ergebnis="einsatzbereit", nutzung="3-5"))
        pr = entwurf(p, g)
        messwert(p, pr)
        for breite in (1280, 360):
            s = u.seite("pruefer", breite, 900, touch=breite < 400, angebot=False)
            try:
                s.oeffnen(f"/materialablage/artikel/{g}", warten=1.0)
                s.js("[...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Nicht jetzt')?.click()")
                assert s.warte("!!document.querySelector('.mat-ld .mat-ld-balken')", sek=15), "Lebensdauerfeld fehlt"
                text = s.js("document.querySelector('.mat-ld').innerText")
                assert "verbraucht" in text and "noch etwa" not in text and "ablegereif" in text and "Verlauf der Berechnung" in text, text
                assert s.js("document.documentElement.scrollWidth <= innerWidth + 1"), "waagerechter Bildlauf (Artikel)"
                ok(p.put(f"/api/material/pruefungen/{pr['id']}", json={"nutzung": None}))      # je Breite von vorn
                s.oeffnen(f"/materialablage/pruefung/{pr['id']}", warten=1.0)
                assert s.warte("!!document.querySelector('#pr-nutzung')", sek=15), "Nutzungsfeld fehlt"
                # Vorausgewählt mit der Startklasse des Ordners (Wunsch vom 30.11.2026): kein „bitte wählen“, kein „Nutzung
                # fehlt“, die Vorschau steht schon da.
                assert s.js("document.querySelector('#pr-nutzung').value") != ""
                assert not s.js("[...document.querySelectorAll('#pr-nutzung option')].some((o) => o.value === '')")
                assert s.js("document.querySelector('#pr-nutzung-vorbelegt').textContent").startswith("Vorausgewählt: ")
                assert not s.js("document.querySelector('#pr-hinweis').textContent").startswith("Nutzung fehlt")
                assert s.warte("document.querySelector('#pr-nutzung-vorschau').textContent.includes('ablegereif')", sek=10)
                assert s.waehlen("#pr-nutzung", "1-2") is None
                assert s.warte("document.querySelector('#pr-nutzung-vorschau').textContent.includes('ablegereif')", sek=10)
                assert s.js("document.documentElement.scrollWidth <= innerWidth + 1"), "waagerechter Bildlauf (Prüfung)"
                if breite < 400:
                    hoehe = s.js("document.querySelector('#pr-nutzung').getBoundingClientRect().height")
                    assert hoehe >= 44, hoehe
                fehler = [f for f in s.b.fehler() if "favicon" not in f]
                assert not fehler, fehler
            finally:
                s.schliessen()
        assert zeilen(u.app, "SELECT usage_class FROM mat_inspection WHERE id = ?", (pr["id"],))[0]["usage_class"] == "1-2"
    print("Oberfläche im Browser bestanden.")


if __name__ == "__main__":
    test_rechnung()
    test_pruefformular()
    test_einsatzbereit_gesperrt()
    test_von_hand_vorgezogen()
    test_vorgabe_startklasse()
    test_nachziehen()
    test_listen()
    test_migration()
    test_statisch()
    test_browser()
    print("ok")
