"""Nachbesserung vor dem Merge (26.10.2026, Teil A):  python tests/test_material_vor_merge.py  oder pytest

R1: Ein Artikel kommt per bestätigtem Änderungsantrag (Seriennummer oder Produkt) in einen laufenden Rückruf – als
Prüfung zum Rückruf zählt nur eine nach dem Antrag (Banner, Marke, Übersicht, Lebenslauf). Rückruf ohne Mailserver sagt
ehrlich, dass keine Mail hinausging (still). DEMO-Konten zählen nicht als Material-Verwaltung. („Bald fällig ab … Tagen“
steht seit Dezember 2026 in tests/test_mat_pruefung.py und …_browser.py; Schritt 30 – Kennungen und Kontoverweise
festgeschriebener Nachweise gegen SQL von Hand, frisch und 29 → 30 – seit dem 09.12.2026 in test_mat_nachweis.py.)
Alles Platzhalter."""
import os
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import (make_app, mails_abfangen, mails_zurueck, neuer_artikel, neues_konto,  # noqa: E402
                           pdf_seiten)
from test_material_a4_n5 import _geprueft, aufbau  # noqa: E402
from test_material_produktwechsel import produkt_neu  # noqa: E402

API = "/api/material"


def _rueckruf_am_artikel(c, iid):
    return [(r["title"], r["zustand"], r["grund"]) for r in c.get(f"{API}/artikel/{iid}").json["artikel"]["rueckrufe"]]


def _antrag_bestaetigt(t, iid, **wuensche):
    r = t.p.post(f"{API}/artikel/{iid}/antrag", json=dict(wuensche, begruendung="Platzhalter Tippfehler"))
    assert r.status_code == 201, r.get_json()
    r = t.w.post(f"{API}/antraege/{r.json['antrag']['id']}/bestaetigen", json={})
    assert r.status_code == 200, r.get_json()


def _lebenslauf(t, tmp, iid):
    r = t.w.get(f"/materialablage/artikel/{iid}/lebenslauf.pdf")
    assert r.status_code == 200 and r.data[:4] == b"%PDF", r.status_code
    pfad = os.path.join(tmp, f"ll_{iid}.pdf")
    with open(pfad, "wb") as fh:
        fh.write(r.data)
    return " ".join(" ".join(pdf_seiten(pfad)).split())


def test_r1_rueckruf_nach_antrag():
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        mit = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="R1-ALT")["id"]          # Prüfung zwischen Rückruf und Antrag
        ohne = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="R1-KONTROLLE")["id"]   # keine Prüfung dazwischen
        rolle = produkt_neu(t.mv, category_id=t.ids["karabiner"], model="Rolle Platzhalter", article_no="RP-1",
                            material_kind="metall_hardware", interval_months=12)
        anders = neuer_artikel(t.w, rolle, t.ga, serial_no="R1-NEU3")["id"]             # kommt per Produktwechsel hinein
        for iid in (mit, ohne, anders):
            _geprueft(t, iid)
        time.sleep(1.1)                                      # gleiche Sekunde zählt als „vorher“
        r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe",
                      json={"title": "Rückruf Platzhalter", "description": "Platzhalter",
                            "serials": "R1-NEU\nR1-NEU2\nR1-NEU3", "mail": False})
        assert r.status_code == 201, r.get_json()
        time.sleep(1.1)
        _geprueft(t, mit)                                    # damals nicht betroffen – kein Hinweis in der Prüfung
        _geprueft(t, anders)
        time.sleep(1.1)
        _antrag_bestaetigt(t, mit, serial_no="R1-NEU")
        _antrag_bestaetigt(t, ohne, serial_no="R1-NEU2")
        _antrag_bestaetigt(t, anders, product_id=t.ids["hms"])
        for iid in (mit, ohne, anders):
            assert _rueckruf_am_artikel(t.w, iid) == [("Rückruf Platzhalter", "offen", None)], (iid, _rueckruf_am_artikel(t.w, iid))
        # Marke in der Ordnerliste, Zahlen der Übersicht und der Produktseite, Lebenslauf.
        marke = {a["id"]: a["rueckruf"] for a in t.w.get(f"{API}/ordner/{t.ga}").json["ordner"]["artikel"]}
        assert marke[mit] == marke[ohne] == marke[anders] == "Rückruf Platzhalter", marke
        uebersicht = [(x["title"], x["betroffen"], x["offen"]) for x in t.w.get(f"{API}/start").json["rueckrufe"]]
        assert uebersicht == [("Rückruf Platzhalter", 3, 3)], uebersicht
        text = _lebenslauf(t, tmp, mit)
        assert "für diesen Artikel offen" in text and "nach dem Rückruf geprüft" not in text, text[:3000]
        # Erst eine Prüfung nach dem Antrag erledigt den Rückruf für den Artikel.
        time.sleep(1.1)
        _geprueft(t, mit)
        assert _rueckruf_am_artikel(t.w, mit) == [("Rückruf Platzhalter", "erledigt", "geprueft")]
        assert _rueckruf_am_artikel(t.w, ohne) == [("Rückruf Platzhalter", "offen", None)]
        uebersicht = [(x["title"], x["betroffen"], x["offen"]) for x in t.w.get(f"{API}/start").json["rueckrufe"]]
        assert uebersicht == [("Rückruf Platzhalter", 3, 2)], uebersicht
        assert "erledigt – nach dem Rückruf geprüft" in _lebenslauf(t, tmp, mit)
        # Ein abgelehnter Antrag verschiebt nichts: Die Prüfung nach dem Rückruf zählt weiter.
        r = t.p.post(f"{API}/artikel/{mit}/antrag", json={"serial_no": "R1-ANDERS", "begruendung": "Platzhalter"})
        assert r.status_code == 201, r.get_json()
        r = t.w.post(f"{API}/antraege/{r.json['antrag']['id']}/ablehnen", json={"antwort": "Platzhalter"})
        assert r.status_code == 200, r.get_json()
        assert _rueckruf_am_artikel(t.w, mit) == [("Rückruf Platzhalter", "erledigt", "geprueft")]
    print("R1 bestanden.")


def test_rueckruf_ohne_mailserver():
    """Verbesserung 1: Ohne Mailserver (bzw. unter der Umgebungssperre) sagt die Antwort „still“ – die Zählung bleibt."""
    from app.material.services import erinnerung, mailprotokoll, rueckruf
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        a = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="STILL-1")["id"]
        _geprueft(t, a)
        alt = mails_abfangen(rueckruf)
        try:
            mailprotokoll.MAILSERVER = lambda: False                  # wie der lokale Server ohne SMTP_HOST
            r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe",
                          json={"title": "Still Platzhalter", "serials": "STILL-1", "mail": True})
            assert r.status_code == 201 and r.json["mail"] is True and r.json["still"] == "kein Mailserver", r.get_json()
            assert r.json["empfaenger"] > 0
            x = [y for y in t.mv.get(f"{API}/produkte/{t.ids['hms']}").json["produkt"]["rueckrufe"]
                 if y["title"] == "Still Platzhalter"][0]
            assert x["still"] == "kein Mailserver" and x["mail_failed"] == x["mail_count"] + x["mail_failed"] > 0, x
            r = t.w.get(f"{API}/produkte/{t.ids['hms']}").json["produkt"]["rueckrufe"]
            assert [y["still"] for y in r if y["title"] == "Still Platzhalter"] == ["kein Mailserver"]
            mailprotokoll.MAILSERVER = lambda: True
            gesperrt = erinnerung.gesperrt
            erinnerung.gesperrt = lambda: True
            try:
                r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe",
                              json={"title": "Sperre Platzhalter", "serials": "STILL-1", "mail": True})
                assert r.status_code == 201 and r.json["still"] == "Umgebungssperre", r.get_json()
            finally:
                erinnerung.gesperrt = gesperrt
            r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe",
                          json={"title": "Laut Platzhalter", "serials": "STILL-1", "mail": True})
            assert r.status_code == 201 and r.json["still"] is None, r.get_json()
            r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe",
                          json={"title": "Ohne Platzhalter", "serials": "STILL-1", "mail": False})
            assert r.status_code == 201 and r.json["mail"] is False and r.json["still"] is None, r.get_json()
        finally:
            mails_zurueck(alt)
    js = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "app/material/static/material.js"), encoding="utf-8").read()
    assert ': r.still ? `Es ging keine Mail hinaus – ${rrStill(r.still)}.`' in js
    assert "if (r.still && r.mail_failed === n)" in js and "if (r.still) return `Mail an" in js
    assert '"kein Mailserver": "kein Mailserver eingerichtet", Umgebungssperre:' in js
    print("Rückruf ohne Mailserver bestanden.")


def test_demo_konto_keine_material_verwaltung():
    """Verbesserung 2: Ein DEMO-Konto mit Stufe Verwaltung verschluckt den Rückfall auf die Plattform-Verwaltung nicht."""
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        from test_material import _KONTEN, _konten, anmelden
        _KONTEN.pop(app, None)
        _konten(app)["adm"] = anmelden(app, "admin@example.org", "geheim123")
        _, demo_id = neues_konto(app, "demo-mv@example.invalid", rechte={"material": 3})
        from app import db
        from app.material.services import rechte
        with app.app_context():
            adm_id = db.query("SELECT id FROM users WHERE email = 'admin@example.org'", one=True)["id"]
            assert [u["id"] for u in rechte.material_verwaltung_konten()] == [adm_id]
        _, echt_id = neues_konto(app, "mv@example.org", rechte={"material": 3})
        with app.app_context():
            assert [u["id"] for u in rechte.material_verwaltung_konten()] == [echt_id]
            assert demo_id != echt_id
    print("DEMO-Konto der Material-Verwaltung bestanden.")


def _lies(rel):
    return open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), rel), encoding="utf-8").read()


def _coarse_bloecke(css):
    """Inhalt aller @media (pointer: coarse)-Blöcke (Klammern gezählt)."""
    out = []
    for m in re.finditer(r"@media \(pointer: coarse\)\s*\{", css):
        i, tiefe = m.end(), 1
        while tiefe:
            tiefe += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        out.append(css[m.end():i - 1])
    return "\n".join(out)


def test_oberflaeche_statisch():
    """B1 Jahresbericht als Karte bis 760 px, B2 Fokus zentral in dialog()/confirm(), B3 Tippflächen und B4 Toast nur
    unter pointer: coarse (Messungen im Browser: Bericht der Nachbesserung)."""
    js = _lies("app/material/static/material.js")
    css = _lies("app/material/static/material.css")
    app_css = _lies("app/static/css/app.css")
    fg_css = _lies("app/material/static/freigaben.css")
    # B1: beide breiten Tabellen tragen die Klasse, die Containerabfrage macht sie bis 760 px zur Karte.
    assert '"mat-bericht-ordner mat-bericht-breit")' in js and '"mat-bericht-breit") : leer("Im Jahr kein Prüfdurchgang' in js
    assert "@container mat-seite (max-width: 760px) {\n  #mat-inhalt table.list.mat-bericht-breit," in css
    # B2: dialog/confirm sind eigene Hüllen, die den Auslöser merken; der alte Einzelfall ist weg.
    assert "const { esc, api, toast } = S;" in js and "function dialog(html, onOpen) {" in js
    assert "if (dlgEl && !dlgEl.open && !dlgZiel) dlgZiel = fokusZiel();" in js
    assert "return S.confirm(text, okLabel, neinLabel, opt).then((ja) => {" in js
    assert 'dlg.addEventListener("close", () => { if (knopf.isConnected) knopf.focus(); }, { once: true });' not in js
    # B3/B4: nur unter pointer: coarse; die Notiz-Regel steht hinter der Grundregel (gleiche Spezifität).
    assert ".mf-notiz > summary { padding: 11px 0; }" in _coarse_bloecke(fg_css)
    assert fg_css.index("@media (pointer: coarse) { .mf-notiz > summary") > fg_css.index(".mf-notiz > summary { cursor")
    assert ".mat-pruefen-form .btn { min-height: 44px; }" in _coarse_bloecke(css)
    touch = _coarse_bloecke(app_css)
    assert ".us-aktionen .btn { min-height: 44px; }" in touch
    # Seit Plan Phase 5d (F57) unten über den klebenden Leisten (--toast-unten), oben nur bei offener Tastatur.
    assert "#toast, #toast[popover] { bottom: calc(12px + var(--sicher-unten) + var(--toast-unten, 0px));" in touch
    assert "html.tastatur #toast:not(.bei-dialog) { bottom: auto; top: calc(var(--topbar) + 12px" in touch
    assert "#toast[popover].bei-dialog { left: var(--toast-x, 50%); bottom: auto;" in app_css     # Dialog geht vor
    # Nachtrag 1: kein grauer GESPERRT-Banner, wenn eine offene Mangelmeldung sperrt und ihr roter Banner steht.
    assert 'const sperreDurchMangel = /^Mangel gemeldet am /.test(a.lock_reason || "") && offeneMaengel.length > 0;' in js
    # Seit dem Nachtrag V7 (Runde 3) auch nicht, wenn der Sperrgrund als Zeile im Mangel-Banner steht (sperreImMangel).
    # (Seit UI/UX vor dem Merge, B7: der Banner ist ein div mit der Zeile „Empfohlen von …“, gesperrtBanner fasst die
    # Bedingung zusammen.)
    assert 'const gesperrtBanner = a.status === "gesperrt" && !sperreDurchMangel && !sperreImMangel;' in js
    assert '${gesperrtBanner ? `<div class="mat-banner s-gesperrt" role="note"><p>GESPERRT' in js
    assert 'offeneMaengel.map((m, i) => mangelBanner(m, sperreImMangel && i === 0 ? sperrText || "" : null, darf.verwalten, sperreImMangel && i === 0 ? empfZeile : "")).join("")' in js
    # Nachtrag 2: der Sperr-Banner ist rot wie der Mangel-Banner. Seit dem Maßnahmenplan vom 08.12.2026 (Phase 1) sind
    # auch Marke, Kachel und Zahl „gesperrt“ rot (--status-gesperrt; die Zahl hell mit Kante) statt Schwarz.
    assert ".mat-banner:is(.s-gesperrt, .s-lebensdauer, .s-neu) { background: var(--status-gesperrt);" in css
    assert ":is(.s-ueberfaellig, .s-lebensdauer, .s-gesperrt).mat-status { background: var(--status-gesperrt);" in css
    assert ".mat-zahl.s-gesperrt { background: var(--status-gesperrt-fl); color: var(--status-gesperrt-text);" in css
    assert "--mat-gesperrt" not in css and "--mat-lebensdauer" not in css
    print("Oberfläche (statisch) bestanden.")


if __name__ == "__main__":
    test_r1_rueckruf_nach_antrag()
    test_rueckruf_ohne_mailserver()
    test_demo_konto_keine_material_verwaltung()
    test_oberflaeche_statisch()
    print("Alle Tests der Nachbesserung vor dem Merge bestanden.")
