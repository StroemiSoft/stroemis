"""Wünsche des Nutzers vom 29.11.2026 zum Prüfdurchgang:
python tests/test_material_durchgang_aufnehmen.py  oder  pytest tests/test_material_durchgang_aufnehmen.py

  1. „Artikel in laufenden Prüfdurchgang aufnehmen können als Funktion“. Entschieden: nur Artikel aus dem Ordner des
     Durchgangs und darunter („Nur aus dem Ordner“), von Hand über einen Knopf im Durchgang mit Auswahlliste, dazu
     „Aufnehmen“ beim QR-Scan („Knopf im Durchgang“). Was im Zweig liegt, aber nicht im Durchgang steht – später
     angelegt, importiert oder hineinverschoben –, kommt mit „Artikel aufnehmen“ dazu: weder ausgesondert noch schon
     darin (ausgenommene holt „Einbeziehen“ zurück) noch in einem anderen offenen Durchgang zu prüfen. Alle oder keiner;
     ein offener Entwurf zählt danach im Durchgang. Dürfen: wer ausnehmen darf (verwalten oder prüfen am Ordner).
  2. „Nach Abschicken eines Prüfformulares zurück in die Prüfdurchgangsübersicht, falls diese aus dieser heraus gestartet
     wurde“. Entschieden „Sofort zurück“: „Prüfen“ und „Weiter prüfen“ der Durchgangsliste tragen ?durchgang=<id> bis in
     die Prüfung; nach dem Festschreiben geht es in die Übersicht, dort meldet ein Hinweis die Protokoll-ID. Ohne
     Herkunft bleibt alles wie bisher.

API-Teil über die Test-Clients, Browser-Teil in der echten App (Server im Faden) in Chromium – ohne Chromium übersprungen.
Alle Namen und Nummern sind Platzhalter."""
import json
import os
import sys
import tempfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from test_material import (H, abschluss, formular_neu, gliederung, katalog_grund, neuer_artikel,  # noqa: E402
                           pruef_formulare, starten, umgebung)
from test_material_ueberblick import ordner_neu  # noqa: E402

MAT = os.path.join(WURZEL, "app/material/static/material.js")


def _sql(app, befehl, args=()):
    with app.app_context():
        from app import db
        return [dict(r) for r in db.query(befehl, args)]


# --- 1. Aufnehmen über die Schnittstelle --------------------------------------------------------------------------------

def test_aufnehmen_api():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1 = k["wart"], k["pruefer"]
        gid, _ = gliederung(w)
        fahrzeug = ordner_neu(w, gid, "Fahrzeug Platzhalter", "fahrzeug")
        lager = ordner_neu(w, gid, "Lager Platzhalter")
        a = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="PH-A")["id"]
        b = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="PH-B")["id"]
        r = w.post("/api/material/durchgaenge", json={"folder_id": fahrzeug, "titel": "Fahrzeugcheck"})
        assert r.status_code == 201, r.get_json()
        rid = r.json["durchgang"]["id"]
        assert r.json["durchgang"]["zaehlung"]["gesamt"] == 2
        url = f"/api/material/durchgaenge/{rid}"

        def aufnehmen(c, item_ids):
            return c.post(f"{url}/aufnehmen", json={"item_ids": item_ids})

        def durchgang(c=w):
            return c.get(url).json["durchgang"]

        # Nach der Eröffnung dazugekommen: neu angelegt und hineinverschoben. Außerhalb bleibt außerhalb.
        neu = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="PH-N")["id"]
        rein = neuer_artikel(w, ids["hms"], lager, serial_no="PH-R")["id"]
        draussen = neuer_artikel(w, ids["hms"], lager, serial_no="PH-D")["id"]
        assert w.post("/api/material/artikel/verschieben", json={"ids": [rein], "folder_id": fahrzeug}).status_code == 200
        # Ein Entwurf, begonnen vor dem Aufnehmen, zählt noch in keinem Durchgang.
        r = starten(p1, neu)
        assert r.status_code == 201 and r.json["pruefung"]["round_id"] is None, r.get_json()
        pid_neu = r.json["pruefung"]["id"]
        d = durchgang()
        assert d["aufnehmbar"] == 2 and d["zaehlung"]["gesamt"] == 2, (d["aufnehmbar"], d["zaehlung"])
        kand = {x["id"]: x for x in w.get(f"{url}/kandidaten").json["artikel"]}
        assert set(kand) == {neu, rein}, sorted(kand)
        assert kand[neu]["entwurf"]["pruefer"] == "pruefer" and kand[rein]["entwurf"] is None
        assert kand[neu]["inventory_no"] and kand[neu]["pfad"]
        # Rechte wie beim Ausnehmen: Führungskraft (nur lesen) und Nutzer ohne Stufe nicht; die Zahl sehen sie als 0.
        for x in (k["fuehrung"], k["nutzer"]):
            assert x.get(f"{url}/kandidaten").status_code in (403, 404)
            assert aufnehmen(x, [neu]).status_code in (403, 404)
        assert durchgang(k["fuehrung"])["aufnehmbar"] == 0
        # Eingaben
        assert aufnehmen(w, []).status_code == 400
        assert w.post(f"{url}/aufnehmen", json={}).status_code == 400
        assert aufnehmen(w, ["x"]).status_code == 400
        assert aufnehmen(w, [10 ** 9]).status_code == 404
        # Alle oder keiner: Ein Artikel von außerhalb lässt nichts aufnehmen.
        r = aufnehmen(w, [neu, draussen])
        assert r.status_code == 409 and "nicht im Bereich dieses Durchgangs" in r.json["error"], r.get_json()
        assert durchgang()["zaehlung"]["gesamt"] == 2
        r = aufnehmen(w, [a])
        assert r.status_code == 409 and "steht schon im Durchgang." in r.json["error"], r.get_json()
        assert w.post(f"{url}/ausnehmen", json={"item_id": b, "grund": "Platzhalter"}).status_code == 200
        r = aufnehmen(w, [b])
        assert r.status_code == 409 and "„Einbeziehen“" in r.json["error"], r.get_json()
        # Der Prüfer nimmt auf; doppelt genannt zählt einmal. Der Entwurf zählt jetzt im Durchgang.
        r = aufnehmen(p1, [neu, rein, neu])
        assert r.status_code == 200 and r.json["aufgenommen"] == 2, r.get_json()
        d = durchgang()
        assert d["aufnehmbar"] == 0 and d["zaehlung"]["gesamt"] == 4 and d["zaehlung"]["in_pruefung"] == 1, d["zaehlung"]
        zeilen = {x["id"]: x for x in d["artikel"]}
        assert zeilen[neu]["zustand"] == "in_pruefung" and zeilen[rein]["zustand"] == "offen"
        assert _sql(app, "SELECT round_id FROM mat_inspection WHERE id = ?", (pid_neu,))[0]["round_id"] == rid
        journal = _sql(app, "SELECT after_json FROM mat_audit WHERE entity = 'round' AND entity_id = ? "
                            "AND action = 'aufgenommen' ORDER BY id", (rid,))
        assert [json.loads(j["after_json"])["item_id"] for j in journal] == [neu, rein], journal
        assert aufnehmen(w, [neu]).status_code == 409
        # Ein Artikel, der in einem anderen offenen Durchgang zu prüfen ist, wird nicht angeboten und nicht aufgenommen.
        fach = ordner_neu(w, fahrzeug, "Fach Platzhalter")
        h = neuer_artikel(w, ids["hms"], fach, serial_no="PH-H")["id"]
        r = p1.post("/api/material/durchgaenge", json={"folder_id": fach, "titel": "Fach"})
        assert r.status_code == 201, r.get_json()
        rid2 = r.json["durchgang"]["id"]
        assert durchgang()["aufnehmbar"] == 0 and w.get(f"{url}/kandidaten").json["artikel"] == []
        r = aufnehmen(w, [h])
        assert r.status_code == 409 and "„Fach“" in r.json["error"], r.get_json()
        assert w.delete(f"/api/material/durchgaenge/{rid2}", headers=H).status_code == 200
        assert durchgang()["aufnehmbar"] == 1
        # Abschließen erst, wenn auch die Aufgenommenen geprüft oder ausgenommen sind.
        assert abschluss(p1, pid_neu, ergebnis="einsatzbereit").status_code == 200
        pa = starten(p1, a, durchgang_id=rid).json["pruefung"]["id"]
        assert abschluss(p1, pa, ergebnis="einsatzbereit").status_code == 200
        assert not durchgang()["abschliessbar"]
        assert w.post(f"{url}/ausnehmen", json={"item_id": rein, "grund": "Platzhalter"}).status_code == 200
        assert durchgang()["abschliessbar"]
        r = w.post(f"{url}/abschliessen", json={})
        assert r.status_code == 200, r.get_json()
        zeilen = {x["id"]: x for x in durchgang()["artikel"]}
        assert zeilen[neu]["zustand"] == "erledigt" and zeilen[rein]["zustand"] == "ausgenommen"
        # Geschlossen: nichts mehr aufnehmen, keine Zahl mehr.
        assert durchgang()["aufnehmbar"] == 0
        assert aufnehmen(w, [h]).status_code == 409 and w.get(f"{url}/kandidaten").status_code == 409
    print("Aufnehmen über die Schnittstelle bestanden.")


# --- 2. Oberfläche statisch ---------------------------------------------------------------------------------------------

def test_statisch():
    with open(MAT, encoding="utf-8") as fh:
        js = fh.read()
    dg = js[js.index("  async function durchgangAnsicht() {"):js.index("  /* --- Produktmeldungen")]
    # „Prüfen“ und „Weiter prüfen“ tragen die Herkunft.
    assert 'href="/materialablage/artikel/${a.id}/pruefung/neu?durchgang=${d.id}">Prüfen</a>' in dg
    assert 'href="/materialablage/pruefung/${a.entwurf.id}?durchgang=${d.id}">Weiter prüfen</a>' in dg
    assert "durchgangMeldung(DATEN.id);" in dg
    # Der Hinweis mit Knopf nur bei offenem Durchgang, mit Recht und mit etwas zum Aufnehmen.
    assert "${d.offen && darf && d.aufnehmbar ? `<p class=\"notice mat-dg-aufnehmen\">" in dg
    neu = js[js.index("  async function pruefungNeu() {"):js.index("  /* --- Prüfung (Entwurf und abgeschlossen)")]
    assert "location.href = S.ziel(`/materialablage/pruefung/${r.pruefung.id}${durchgangQuery(rid)}`)" in neu
    ansicht = js[js.index("  async function pruefungAnsicht() {"):js.index("  async function durchgangAnsicht() {")]
    # Zurück nur in genau den Durchgang, in dem die Prüfung zählt; eine Berichtigung führt weiter zum Original.
    assert "return rid && pr.durchgang && pr.durchgang.id === rid && pr.durchgang.sichtbar ? rid : null;" in ansicht
    # Seit Plan Phase 5c (F2) mit dem geprüften Artikel – die Durchgangsseite bietet dann den nächsten offenen an.
    assert "if (rid) { vergessen(); zumDurchgang(rid, `${pr.artikel.inventory_no}: ${meldung}`, pr.artikel.id); return; }" in ansicht
    assert "const rid = b ? null : zurueckZu();" in ansicht
    print("Oberfläche statisch bestanden.")


# --- 3. Im Browser ------------------------------------------------------------------------------------------------------

def _fehler(s):
    return [f for f in s.b.fehler() if "favicon" not in f]


def _toast(s, teil):
    return s.warte(f"[...document.querySelectorAll('#toast, [role=status], [role=alert]')].some((e) => "
                   f"e.textContent.includes({json.dumps(teil)}))", sek=8)


def _festschreiben(s):
    # Nutzung seit der letzten Prüfung (Schritt 41) – Pflicht bei Produkten mit Lebensdauer; vor dem Abschluss
    # gewählt (die Auswahl steht oben, die Leiste klappt beim Hinunterrollen auf).
    if s.js("!!document.querySelector('#pr-nutzung')"):
        assert s.waehlen("#pr-nutzung", "ohne") is None
    s.js("document.querySelector('.mat-abschluss-ende').scrollIntoView({ block: 'end' })")
    s.ruhe(0.4)
    assert s.klick('.mat-ergebnis [data-e="einsatzbereit"]') is None
    assert s.klick("#pr-ok") is None
    assert s.warte("!!document.querySelector('dialog[open] #fs-ok')", sek=10), (
        "Festschreib-Dialog fehlt", s.js("document.querySelector('#pr-hinweis')?.textContent"),
        s.js("[...document.querySelectorAll('#toast, [role=alert]')].map((e) => e.textContent).join(' | ')"))
    assert s.klick("dialog[open] #fs-ok") is None


def _ablauf(u, ids, gid):
    from test_material import unterschrift_hinterlegen
    unterschrift_hinterlegen(u.app, u.ids["pruefer"])
    erster = neuer_artikel(u.adm, ids["gurt"], gid, serial_no="PH-1", manufactured_on="2025-01")["id"]
    r = u.adm.post("/api/material/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang"})
    assert r.status_code == 201, r.get_json()
    rid = r.json["durchgang"]["id"]
    zwei = neuer_artikel(u.adm, ids["gurt"], gid, serial_no="PH-2", manufactured_on="2025-01")
    drei = neuer_artikel(u.adm, ids["gurt"], gid, serial_no="PH-3", manufactured_on="2025-01")
    # Ohne Übungsangebot: Es erscheint verzögert, und sein „Nicht jetzt“ überschrieb einmal die Meldung „2 Artikel …
    # aufgenommen“ im selben Meldungsfeld (Wackler vom 08.12.2026; vorher klickte der Test „Nicht jetzt“ einmal beim Laden).
    s = u.seite("pruefer", 1280, 900, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgang/{rid}", warten=1.0)
        assert s.warte("!!document.querySelector('.mat-dg-aufnehmen')", sek=15), "Hinweis „Artikel aufnehmen“ fehlt"
        assert s.js("document.querySelector('.mat-dg-aufnehmen span').textContent").startswith("2 Artikel liegen im Ordner")
        # Dialog: beide Artikel, ohne Wahl gesperrt; „alle auswählen“ → „2 aufnehmen“.
        assert s.klick('[data-act="aufnehmen"]') is None
        assert s.warte("document.querySelectorAll('dialog[open] .da-wahl').length === 2", sek=10)
        assert s.js("document.getElementById('da-ok').getAttribute('aria-disabled')") == "true"
        assert s.js("[...document.querySelectorAll('dialog[open] .da-wahl')].map((h) => +h.value).sort()") == sorted([zwei["id"], drei["id"]])
        assert s.klick("#da-alle") is None
        assert s.js("document.getElementById('da-ok').textContent") == "2 aufnehmen"
        assert s.js("document.getElementById('da-ok').hasAttribute('aria-disabled')") is False
        assert s.klick("#da-ok") is None
        assert _toast(s, "2 Artikel in den Prüfdurchgang aufgenommen"), "Toast fehlt"
        assert s.warte("!document.querySelector('dialog[open]') && !document.querySelector('.mat-dg-aufnehmen')", sek=10)
        assert len(u.sql("SELECT item_id FROM mat_round_item WHERE round_id = ?", (rid,))) == 3
        # „Prüfen“ aus der Liste → Prüfung beginnen → Festschreiben → zurück in die Übersicht mit Meldung.
        pruefen = f'a[href="/materialablage/artikel/{zwei["id"]}/pruefung/neu?durchgang={rid}"]'
        assert s.warte(f"!!document.querySelector({json.dumps(pruefen)})", sek=10), "„Prüfen“ fehlt"
        assert s.klick(pruefen) is None
        assert s.warte("!!document.querySelector('[data-act=\"beginnen\"]')", sek=15)
        assert s.js("document.querySelector('.mat-knoepfe a.btn.secondary').getAttribute('href')") == f"/materialablage/durchgang/{rid}"
        assert s.klick('[data-act="beginnen"]') is None
        assert s.warte(f"location.pathname.startsWith('/materialablage/pruefung/') && location.search === '?durchgang={rid}'"
                       " && !!document.querySelector('#pr-ok')", sek=15), s.js("location.href")
        pid = int(s.js("location.pathname.split('/').pop()"))
        _festschreiben(s)
        assert s.warte(f"location.pathname === '/materialablage/durchgang/{rid}' && !!document.querySelector('#dg-liste')",
                       sek=20), s.js("location.href")
        protokoll = u.sql("SELECT protocol_id, round_id, completed_at FROM mat_inspection WHERE id = ?", (pid,))[0]
        assert protokoll["round_id"] == rid and protokoll["completed_at"], protokoll
        assert _toast(s, f"{zwei['inventory_no']}: Festgeschrieben – Protokoll {protokoll['protocol_id']}"), "Meldung fehlt"
        # Der Hinweis kommt nur einmal: neu geladen, ohne Meldung.
        assert s.js("sessionStorage.getItem('stroemis-mat-nach-durchgang')") is None
        # Aus der Artikelansicht begonnen (ohne Herkunft): Nach dem Festschreiben bleibt die Prüfung stehen.
        s.oeffnen(f"/materialablage/artikel/{drei['id']}/pruefung/neu", warten=1.0)
        assert s.warte("!!document.querySelector('[data-act=\"beginnen\"]')", sek=15)
        assert s.klick('[data-act="beginnen"]') is None
        assert s.warte("location.pathname.startsWith('/materialablage/pruefung/') && !location.search && !!document.querySelector('#pr-ok')", sek=15)
        _festschreiben(s)
        assert s.warte("!document.querySelector('#pr-ok') && !!document.querySelector('.mat-protokoll')", sek=20), "nicht festgeschrieben"
        assert s.js("location.pathname").startswith("/materialablage/pruefung/")
        assert not _fehler(s), _fehler(s)
    finally:
        s.schliessen()
    assert erster


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    from test_material import freigeben
    with Umgebung() as u:
        ids = katalog_grund(u.adm)
        formular_neu(u.adm, {"kategorie_id": ids["gurte"]}, "Platzhalter-Formular",
                     [{"text": "Platzhalter Band", "art": "yesno", "soll": "nein"}])
        gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
        freigeben(u.adm, gid, u.ids["pruefer"], "lesen")
        freigeben(u.adm, gid, u.ids["pruefer"], "pruefen")
        _ablauf(u, ids, gid)
    print("Aufnehmen und Rückkehr im Browser bestanden.")


if __name__ == "__main__":
    test_aufnehmen_api()
    test_statisch()
    test_browser()
    print("ok")
