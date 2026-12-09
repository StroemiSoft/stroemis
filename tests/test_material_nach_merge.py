"""Liste nach dem Merge, Teil A (27.10.2026):  python tests/test_material_nach_merge.py  oder pytest

18 Rückruf „für alle Artikel“ nach einem bestätigten Antrag wieder offen (Antrag sagt es, Journal vermerkt es), 19
Rückruf-Text „keine Mail hinaus“ nach dem Stand beim Versand, dazu die Oberfläche (statisch) und die gekürzte
Importherkunft. 1 (Lebenslauf-Kennung nach dem Zurückspielen), 2 (HEAD auf lebenslauf.pdf), 3 (Abrufbremse), 5/6
(Seite „Echtheit prüfen“) und 15 (Schritt 32) stehen seit dem 09.12.2026 in test_mat_nachweis.py bzw. als Ablauf in
test_mat_pruefung_browser.py. Alles Platzhalter."""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import mails_abfangen, mails_zurueck, neuer_artikel  # noqa: E402
from test_material_a4_n5 import _geprueft  # noqa: E402
from test_material_a4_n5 import aufbau as aufbau_a4  # noqa: E402

API = "/api/material"
WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def test_rueckruf_wieder_offen():
    """Rückruf für alle Artikel, Artikel danach geprüft (erledigt). Ein Antrag nur auf die Seriennummer (Tippfehler):
    Karte und Rückfrage sagen, dass der Rückruf danach wieder offen ist; nach dem Bestätigen ist er offen und das
    Journal vermerkt es. Ein Artikel mit offenem Rückruf und ein gesperrter bekommen den Satz nicht."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau_a4(tmp)
        a = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="TIPPFEHLR")["id"]
        b = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="OFFEN-1")["id"]
        for iid in (a, b):
            _geprueft(t, iid)
        time.sleep(1.1)
        r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe", json={"title": "Platzhalter alle", "mail": False})
        assert r.status_code == 201, r.get_json()
        time.sleep(1.1)
        _geprueft(t, a)
        zustand = lambda iid: [(x["title"], x["zustand"]) for x in t.w.get(f"{API}/artikel/{iid}").json["artikel"]["rueckrufe"]]  # noqa: E731
        assert zustand(a) == [("Platzhalter alle", "erledigt")] and zustand(b) == [("Platzhalter alle", "offen")]
        time.sleep(1.1)
        antraege = {}
        for iid, neu in ((a, "TIPPFEHLER"), (b, "OFFEN-2")):
            r = t.p.post(f"{API}/artikel/{iid}/antrag", json={"serial_no": neu, "begruendung": "Platzhalter Tippfehler"})
            assert r.status_code == 201, r.get_json()
            antraege[iid] = r.json["antrag"]["id"]
        liste = {x["item_id"]: x for x in t.w.get(f"{API}/antraege").json["antraege"]}
        assert liste[a]["rueckruf"]["wieder_offen"] == [{"id": 1, "title": "Platzhalter alle"}], liste[a]["rueckruf"]
        assert liste[a]["rueckruf"]["nicht_mehr"] == liste[a]["rueckruf"]["neu"] == []
        assert liste[b]["rueckruf"]["wieder_offen"] == [], liste[b]["rueckruf"]
        for iid in (a, b):
            r = t.w.post(f"{API}/antraege/{antraege[iid]}/bestaetigen", json={})
            assert r.status_code == 200, r.get_json()
        assert zustand(a) == [("Platzhalter alle", "offen")] and zustand(b) == [("Platzhalter alle", "offen")]
        j = [e for e in t.w.get(f"{API}/artikel/{a}").json["artikel"]["journal"] if e["action"] == "antrag_bestaetigt"]
        assert j[0]["nachher"]["rueckruf_wieder_offen"] == ["Platzhalter alle (Nr. 1)"], j[0]["nachher"]
        j = [e for e in t.w.get(f"{API}/artikel/{b}").json["artikel"]["journal"] if e["action"] == "antrag_bestaetigt"]
        assert "rueckruf_wieder_offen" not in j[0]["nachher"], j[0]["nachher"]
        # Gesperrt bleibt erledigt – kein Satz.
        c = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="GESPERRT-1")["id"]
        _geprueft(t, c)
        assert t.p.post(f"{API}/artikel/{c}/sperren", json={"grund": "rueckruf", "text": "Platzhalter"}).status_code == 200
        r = t.p.post(f"{API}/artikel/{c}/antrag", json={"serial_no": "GESPERRT-2", "begruendung": "Platzhalter"})
        assert r.status_code == 201, r.get_json()
        liste = {x["item_id"]: x for x in t.w.get(f"{API}/antraege").json["antraege"]}
        assert liste[c]["rueckruf"]["wieder_offen"] == [], liste[c]["rueckruf"]
    from app.material.services.beschriftung import FELD
    js = lies("app/material/static/material.js")
    assert FELD["rueckruf_wieder_offen"] == "Rückruf wieder offen (erneut prüfen)"
    assert 'rueckruf_wieder_offen: "Rückruf wieder offen (erneut prüfen)"' in js
    assert "gilt\"} danach wieder als offen – der Artikel muss erneut geprüft werden." in js
    print("Rückruf wieder offen bestanden.")


def test_rueckruf_still_beim_versand():
    """„still“ ist der Stand beim Anlegen: ohne Mailserver angelegt, später mit Mailserver gelesen – weiter „kein
    Mailserver“; mit Mailserver angelegt, später ohne gelesen – kein „still“."""
    from app.material.services import mailprotokoll, rueckruf
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau_a4(tmp)
        a = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="STILL-1")["id"]
        _geprueft(t, a)
        alt = mails_abfangen(rueckruf)
        server = mailprotokoll.MAILSERVER
        try:
            mailprotokoll.MAILSERVER = lambda: False
            r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe",
                          json={"title": "Ohne Server Platzhalter", "serials": "STILL-1", "mail": True})
            assert r.status_code == 201 and r.json["still"] == "kein Mailserver", r.get_json()
            mailprotokoll.MAILSERVER = lambda: True
            r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe",
                          json={"title": "Mit Server Platzhalter", "serials": "STILL-1", "mail": True})
            assert r.status_code == 201 and r.json["still"] is None, r.get_json()
            for konto, server_heute in ((t.mv, True), (t.w, True), (t.mv, False), (t.w, False)):
                mailprotokoll.MAILSERVER = (lambda: True) if server_heute else (lambda: False)
                x = {y["title"]: y["still"] for y in konto.get(f"{API}/produkte/{t.ids['hms']}").json["produkt"]["rueckrufe"]}
                assert x == {"Ohne Server Platzhalter": "kein Mailserver", "Mit Server Platzhalter": None}, (server_heute, x)
        finally:
            mailprotokoll.MAILSERVER = server
            mails_zurueck(alt)
        with t.app.app_context():
            from app import db
            assert [z["mail_still"] for z in db.query("SELECT mail_still FROM mat_recall ORDER BY id")] == ["kein Mailserver", None]
    print("Rückruf „still“ beim Versand bestanden.")


def test_oberflaeche_statisch():
    """7 Journal am Telefon als Karten, 8 Mangeltext im Banner (seit 02.11.2026 über die ganze Breite), 11 Reiter bei 344 px, 14 Verbesserungen
    der Browserberichte (Artikelseite „Mehr“, „Löschen“ der Produktseite im Menü, abgeschlossene Durchgänge zugeklappt,
    Grund am ausgegrauten „Durchgang abschließen“, Inventarnummer ohne Umbruch, Katalogimport lesbar, Meine PSA am
    Finger, Kontrast auf Rot-hell, Tokens, Begriffe)."""
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    # 7
    assert 'data-l="vorher">${seite(j.vorher, f)}</td><td data-l="nachher"' in js
    karte = css[css.index("@container mat-seite (max-width: 600px) {\n  .mat-diff,"):]
    karte = karte[:karte.index("\n}\n")]
    for regel in (".mat-diff, .mat-diff tbody, .mat-diff tr, .mat-diff th, .mat-diff td { display: block; }",
                  ".mat-diff thead { display: none; }", '.mat-diff td[data-l]::before { content: attr(data-l) ": ";',
                  ".mat-diff td.mat-j-vorher.leer { display: none; }", "overflow-wrap: break-word;"):
        assert regel in karte, regel
    # 8 und 11
    # Banner und Liste „Gemeldete Mängel“ seit dem 02.11.2026 über die ganze Breite (Nutzer), umbrechen aber weiter.
    assert ".mat-mangel-banner p { margin: 0 0 6px; overflow-wrap: anywhere; }" in css
    assert ".mat-mangel-liste p { margin: 2px 0; overflow-wrap: anywhere; }" in css
    assert "div.mat-banner.s-gesperrt > p { margin: 0 0 6px; overflow-wrap: break-word; }" in css
    assert "@media (max-width: 350px) { .mat-nav.enger .mat-reiter > a { padding-left: 4px; padding-right: 4px; } }" in css
    # 14: Artikelseite – Verschieben, Lebenslauf, Löschen im Menü „Mehr“, kein Erklärabsatz zwischen den Knopfreihen
    assert "function artikelMehr(a, eintraege) {" in js and '<p class="help mat-nur-touch">Lebenslauf (PDF)' not in js
    assert 'darfPflegen && frei ? "verschieben" : "", darf.grund ? "lebenslauf" : "", darfPflegen && a.darf_loeschen ? "loeschen" : ""' in js
    assert "Prüfen dürfen Prüfer mit Urkundennummer und Prüffreigabe (Häkchen" not in js
    produkt = js[js.index("const produktMenue = "):js.index("] });", js.index("const produktMenue = "))]
    assert 'p.loeschbar && { text: "Löschen", satz: "Nur ohne Artikel dieses Produkts.", attrs: \'data-act="loeschen"\' }' in produkt   # S.menue
    assert """${p.loeschbar ? '<button class="btn secondary small" data-act="loeschen">Löschen</button>' : ""}${produktMenue}""" not in js
    # Prüfungen: laufende oben; die abgeschlossenen seit dem 27.10.2026 auf eigener Seite (Menü „Prüfdurchgänge“,
    # test_material_dg_archiv); ausgegrautes „Durchgang abschließen“ mit Grund
    assert 'rundenKasten($("#pr-runden"), true)' in js and "mat-runden-alt" not in js
    # (seit UI/UX vor dem Merge, B1: aria-disabled, der Grund als Satz direkt über der Knopfzeile)
    assert 'data-act="schliessen"${knopfAus("dg-abschluss", abschlussGrund)}' in js and '${grundSatz("dg-abschluss", abschlussGrund)}' in js
    # Inventarnummer ohne Umbruch, Begriffe, Katalogimport lesbar
    assert '<h1><span class="mat-inv">${esc(a.inventory_no)}</span>' in js
    assert '<h1>Prüfung <span class="mat-inv">${esc(a.inventory_no)}</span>' in js
    assert "<h2>Prüfdurchgang anlegen</h2>" in js and ">Eröffnen</button>" not in js
    assert '(oben ? "Gliederung anlegen" : "Unterordner anlegen")' in js
    assert "function fundstelleLesbar(z) {" in js and "orte.length >= 3 && orte.every(Boolean)" in js
    # Meine PSA am Finger, Kontrast auf Rot-hell, Tokens statt freier Schatten
    touch = css[css.index("/* --- Liste nach dem Merge, Teil A"):]
    assert ".mat-psa-doks .mat-doks > li > a, .mat-psa-titel h2 > a, .mat-psa-knoepfe > a" in touch
    assert "display: inline-flex; align-items: center; min-height: 44px; }" in touch
    # Kontrast auf Rot-hell seit UI/UX A5 als app-weite Regel in app.css („Text auf hellen Flächen“, test_module_uiux_u1b).
    app_css = lies("app/static/css/app.css")
    assert ":is(.muted, .help, .sub, small) { color: var(--anthrazit); }" in app_css
    assert ":is(a:not(.btn), .lnk) { color: var(--rot-auf-flaeche); }" not in app_css   # Links seit 08.12.2026 Anthrazit
    assert "rgba(0, 0, 0, .16)" not in css and "rgba(0, 0, 0, .18)" not in css and "font-size: .85rem" not in css
    print("Oberfläche (statisch) bestanden.")


def test_importherkunft_gekuerzt():
    """Die Herkunft einer Katalogdatei (quelle) höchstens 200 Zeichen – am Wortende mit „…“, nicht mitten im Wort."""
    from app.material.services.importer import _gekuerzt
    assert _gekuerzt("kurz", 200) == "kurz"
    lang = "Karabiner, Selbstsicherungen, Verbindungsmittel " * 10
    k = _gekuerzt(lang, 200)
    assert len(k) <= 200 and k.endswith("\u00a0…") and k[:-2] == lang[:len(k) - 2] and lang[len(k) - 2] == " ", k
    assert _gekuerzt("x" * 300, 200) == "x" * 198 + "\u00a0…"
    print("Importherkunft bestanden.")


if __name__ == "__main__":
    test_rueckruf_wieder_offen()
    test_rueckruf_still_beim_versand()
    test_oberflaeche_statisch()
    test_importherkunft_gekuerzt()
