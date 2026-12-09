"""A4 „Aussonderung empfohlen“ als Statusfilter und Übersichtszahl (Wunsch des Nutzers vom 25.10.2026):
python tests/test_material_a4_n5.py  oder pytest

A4: Zählung je Recht und Gliederung (Materialwart je Gliederung, Prüfer und Leser ohne, Material-Verwaltung alles), der
Filter im „Gesperrt“-Ordner samt Zahlen und Kategorien. N5 (Mail an die Material-Verwaltung bei Anträgen ohne
Materialwart) und Schritt 29 stehen seit dem 09.12.2026 in tests/test_mat_antrag.py (Plan „Tests nach Funktion“); der
Aufbau hier bleibt, weil test_material_vor_merge*.py und test_material_nach_merge.py ihn nutzen. Alles Platzhalter."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import (festschreiben, freigeben, gliederung, katalog_grund, neuer_artikel,  # noqa: E402
                           neues_konto, pruef_formulare, starten, umgebung)

API = "/api/material"


def _geprueft(t, iid, ergebnis="einsatzbereit", grund=""):
    r = starten(t.p, iid)
    assert r.status_code in (200, 201), r.get_json()
    d = {"ergebnis": ergebnis}
    if grund:
        d["grund"] = grund
    r = festschreiben(t.p, r.json["pruefung"]["id"], **d)
    assert r.status_code == 200, r.get_json()


class T:
    pass


def aufbau(tmp):
    t = T()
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


def test_a4_zaehlung_und_filter():
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        a1 = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="A4-1")["id"]
        a2 = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="A4-2")["id"]
        a3 = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="A4-3")["id"]
        b1 = neuer_artikel(t.wart_b, t.ids["hms"], t.gb, serial_no="A4-B1")["id"]
        _geprueft(t, a1, "aussondern_empfohlen", "Platzhalter")
        _geprueft(t, a2, "instandsetzen", "Platzhalter")              # gesperrt, aber keine Empfehlung
        _geprueft(t, a3, "aussondern_empfohlen", "Platzhalter")
        _geprueft(t, b1, "aussondern_empfohlen", "Platzhalter")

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


def test_oberflaeche_statisch():
    wurzel = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    js = open(os.path.join(wurzel, "app/material/static/material.js"), encoding="utf-8").read()
    assert 'const EMPFOHLEN = "aussonderung_empfohlen";' in js
    assert ".concat(d.empfohlen || filter === EMPFOHLEN ? [EMPFOHLEN] : [])" in js
    assert "${empfohlenHinweis(d.aussonderung_empfohlen)}" in js and "function empfohlenHinweis(liste)" in js
    assert '`<a href="/materialablage/ordner/${Number(x.ordner_id)}?status=${EMPFOHLEN}">${text}</a>`' in js
    assert "vorgabeStatus === EMPFOHLEN" in js
    print("Oberfläche (statisch) bestanden.")


if __name__ == "__main__":
    test_a4_zaehlung_und_filter()
    test_oberflaeche_statisch()
    print("Alle Tests zu A4 bestanden.")
