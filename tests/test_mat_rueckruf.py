"""Rückrufe – Herstellerwarnungen am Produkt (app/material/services/rueckruf.py, routes_rueckruf.py):
python tests/test_mat_rueckruf.py  oder  pytest tests/test_mat_rueckruf.py

Funktion „rueckruf“ des Plans „Tests der Materialablage nach Funktion umbauen“. Die Material-Verwaltung legt am Produkt
einen Rückruf an (alle Artikel des Produkts oder eine Liste von Seriennummern). Der Hinweis steht am Produkt, als Banner an
jedem betroffenen Artikel, als Marke in Artikellisten, auf der Übersicht, in der Prüfung, im Lebenslauf und im
Jahresbericht – je Konto nur für den eigenen Bereich. Gesperrt wird nicht automatisch: Prüfer sperren mit dem Grund
„Rückruf“; je Artikel ist ein Rückruf „offen“ oder „erledigt“ (gesperrt oder nach dem Rückruf geprüft – gezählt ab dem
Beginn des Entwurfs und ab dem letzten bestätigten Antrag auf Produkt oder Seriennummer). Eine Mail geht je betroffenem
Artikel an die Verwalter seiner Heimat und an die Prüfer, die ihn geprüft haben (ohne Verwalter: die Material-Verwaltung,
gibt es keine, die Plattform-Verwaltung); ohne Mailserver oder unter der Umgebungssperre sagt die Antwort „still“.

Bis Dezember 2026 standen diese Prüfungen in test_material_rueckruf.py (Lieferung 4 und Phase 2, Bauentwurf 2.6),
test_material_vor_merge.py (R1, Verbesserungen 1 und 2), test_material_vor_merge_2.py (N-A1) und
test_material_nach_merge.py (Punkte 18 und 19); die Herkunft steht an jedem Test. Was diese Dateien als Quelltext von
material.js prüften (Rückmeldung und Mailzeile „Es ging keine Mail hinaus – …“, der Satz „gilt danach wieder als offen“ am
Antrag, „Rückruf wieder offen (erneut prüfen)“ im Journal), steht als Ablauf in test_mat_antrag_browser.py (Abschnitt
„Rückrufe“); den Sperrdialog „wegen Rückruf sperren“ (test_module_kleinigkeiten, Punkt 10) prüft
test_mat_pruefung_browser.py (verlust_und_rueckruf).

Echte Mails gehen nie hinaus: Die Nahtstelle des Versand-Wrappers ist ersetzt (mat_welt.rueckruf_post_abfangen,
mails_abfangen), die Mails stehen in einer Liste. Die Welten werden je Prozess einmal gebaut und je Test kopiert
(mat_welt.rueckruf_welt, rueckruf_zwei_bereiche, nordsued_welt). Die Hilfen stehen in mat_welt.py; die Körper rufen einige
unter ihren alten Kurznamen (Import mit „as“): anlegen, konto, post_abfangen, post_zurueck, ordner_neu.

  1. Rechte und Eingaben: anlegen und beenden nur die Material-Verwaltung, Eingaben, volle Zahlen nur für sie.
  2. Betroffene Artikel, Banner, Übersicht und Listen – je Bereich.
  3. Mail: Empfänger, Hintergrund, DEMO-Konten, „still“ ohne Mailserver und unter der Sperre.
  4. Zustand je Artikel: Sperre, Prüfung nach dem Rückruf, Antrag (R1, wieder offen), Entwurf (N-A1).
  5. Beenden und Löschen, Lebenslauf und Prüfung.
Alle Namen, Hersteller, Titel, Nummern und Adressen sind Platzhalter."""
import json
import os
import sys
import tempfile
import time
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import (API, H, _heute, abschluss, antrag_bestaetigt, entwurf_festschreiben, freigeben,  # noqa: E402
                      gliederung, lebenslauf_text, mails_abfangen, mails_zurueck, make_app, neuer_artikel, neues_konto,
                      nordsued_welt, pdf_seiten, produkt_anlegen, pruefung_festschreiben, pruefung_offen,
                      rueckruf_am_artikel, rueckruf_produkt, rueckruf_pruefen, rueckruf_welt, rueckruf_zwei_bereiche,
                      sql_datei, starten, unterschreiben, zeile_datei, zweiter_pruefer)
from mat_welt import konto_mit_namen as konto  # noqa: E402
from mat_welt import ordner as ordner_neu  # noqa: E402
from mat_welt import rueckruf_anlegen as anlegen  # noqa: E402
from mat_welt import rueckruf_post_abfangen as post_abfangen  # noqa: E402
from mat_welt import rueckruf_post_zurueck as post_zurueck  # noqa: E402

RR = "/api/material/produkte/{}/rueckrufe"
TITEL = "Rückruf Platzhalter N-A1"            # test_waehrend_entwurf


# --- 1. Rechte und Eingaben  --------------------------------------------------------------------------------------------


# Herkunft: test_material_rueckruf::test_rechte_und_eingaben
def test_rechte_und_eingaben():
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, system, lager, art = rueckruf_welt(tmp)
            hms = ids["hms"]
            # Anlegen nur die Material-Verwaltung – nicht Materialwart, Führungskraft, Prüfer, Nutzer.
            for c in (k["wart"], k["fuehrung"], k["pruefer"], k["nutzer"]):
                r = anlegen(c, hms)
                assert r.status_code == 403, r.get_json()
            assert app.test_client().post(RR.format(hms), json={"title": "x"}, headers=H).status_code == 401
            r = anlegen(k["katalog"], hms, title="Rückruf der Material-Verwaltung", mail=False)
            assert r.status_code == 201, r.get_json()
            ruid = r.json["rueckruf"]["id"]
            assert r.json["rueckruf"]["created_by_name"] == "katalog" and r.json["rueckruf"]["aktiv"]
            assert anlegen(k["adm"], hms, title="Rückruf der Verwaltung", mail=False).status_code == 201
            # Lesen: alle mit Zugang zum Modul; ein Konto ohne Modulrecht nicht, ohne Anmeldung niemand.
            for c in (k["fuehrung"], k["wart"], k["pruefer"], k["katalog"], k["adm"]):
                assert c.get(RR.format(hms)).status_code == 200
                assert c.get("/api/material/rueckrufe").status_code == 200
                assert len(c.get(f"/api/material/produkte/{hms}").json["produkt"]["rueckrufe"]) == 2
            assert k["nutzer"].get(RR.format(hms)).status_code == 403
            assert k["nutzer"].get("/api/material/rueckrufe").status_code == 403
            assert app.test_client().get(RR.format(hms)).status_code == 401
            assert k["fuehrung"].get(RR.format(99999)).status_code == 404
            # Beenden: ebenso nur die Material-Verwaltung – und nur mit Vermerk.
            url = f"/api/material/rueckrufe/{ruid}/beenden"
            for c in (k["wart"], k["fuehrung"], k["pruefer"], k["nutzer"]):
                assert c.post(url, json={"vermerk": "x"}).status_code == 403
            r = k["katalog"].post(url, json={"vermerk": "  "})
            assert r.status_code == 400 and "Vermerk" in r.json["error"], r.get_json()
            r = k["katalog"].post(url, json={"vermerk": "Hersteller hat Entwarnung gegeben"})
            assert r.status_code == 200 and not r.json["rueckruf"]["aktiv"], r.get_json()
            assert r.json["rueckruf"]["close_note"] == "Hersteller hat Entwarnung gegeben"
            assert r.json["rueckruf"]["closed_by_name"] == "katalog"
            r = k["adm"].post(url, json={"vermerk": "noch einmal"})
            assert r.status_code == 409 and "schon beendet" in r.json["error"], r.get_json()
            assert k["adm"].post("/api/material/rueckrufe/99999/beenden", json={"vermerk": "x"}).status_code == 404

            # Eingaben: Titel Pflicht, Link nur http(s), Seriennummern als Text, Mail ja/nein, Produkt muss es geben.
            kp = k["katalog"]
            for falsch, teil in (({"title": " "}, "Titel"), ({"title": "x" * 201}, "Titel"),
                                 ({"url": "javascript:alert(1)"}, "http"), ({"url": "ftp://example.org/x"}, "http"),
                                 ({"url": "https://example.org/" + "x" * 500}, "zu lang"),
                                 ({"description": "x" * 4001}, "Beschreibung"), ({"serials": ["RR-1", 3]}, "Text"),
                                 ({"serials": "A" * 81}, "zu lang"), ({"serials": 17}, "Text"),
                                 ({"mail": "vielleicht"}, "ja oder nein")):
                r = anlegen(kp, hms, **falsch)
                assert r.status_code == 400 and teil in r.json["error"], (falsch, r.get_json())
            assert anlegen(kp, 99999).status_code == 404
            # „www.…“ bekommt https://; Leerzeilen, Leerraum und doppelte Seriennummern (Groß/klein) fallen weg.
            r = anlegen(kp, hms, url="www.example.org/rueckruf", serials=" RR-1 \n\nrr-1\nRR-2\n", mail=False,
                        description="Zeile eins\nZeile zwei")
            assert r.status_code == 201, r.get_json()
            x = r.json["rueckruf"]
            assert x["url"] == "https://www.example.org/rueckruf" and x["serien"] == ["RR-1", "RR-2"], x
            assert x["description"] == "Zeile eins\nZeile zwei" and not x["alle"]
            # Ohne „mail“ gilt ja; mit mail=false geht nichts hinaus. Die Zahl der Empfänger und nicht gefundene
            # Seriennummern erfährt die Material-Verwaltung (sie sieht alle Bestände) – mit und ohne Plattform-Verwaltung.
            assert post == []
            for c in (kp, k["adm"]):
                r = anlegen(c, hms)
                assert r.status_code == 201 and r.json["mail"] is True and r.json["empfaenger"] > 0 and post, r.get_json()
                assert r.json["nicht_gefunden"] == [] and "benachrichtigt" not in r.json, r.get_json()
    finally:
        post_zurueck(alt)
    print("Rückrufe: Rechte und Eingaben bestanden.")


# Herkunft: test_material_rueckruf::test_anlegen_nur_material_verwaltung
def test_anlegen_nur_material_verwaltung():
    """Einen Rückruf legt nur die Material-Verwaltung an – und die sieht alle Bestände: Sie bekommt die vollen Zahlen
    (betroffen, nicht gefundene Nummern, Empfänger). Wer nur einen Teil sieht – ein Mitglied ohne Bestand, ein
    Materialwart –, kann keinen anlegen (403), ein Rückruf taugt also nicht als Abfrage fremder Bestände. Den
    „Katalogpfleger ohne Bestand“ gibt es seit Schritt 10 nicht mehr."""
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, lager, art, wart_ns, ns_art = rueckruf_zwei_bereiche(tmp)
            mg, _ = neues_konto(app, "mitglied_ohne@example.org", name="Mitglied ohne Bestand")
            daten = {"title": "Testrückruf", "serials": "TEST-NS-1\nTEST-X-0404", "mail": False}
            for c in (mg, k["wart"]):
                r = c.post(RR.format(ids["hms"]), json=daten)
                assert r.status_code == 403 and "Material-Verwaltung" in r.json["error"], r.get_json()
            assert zeile_datei(tmp, "SELECT COUNT(*) AS n FROM mat_recall")["n"] == 0
            kp = k["katalog"]
            r = kp.post(RR.format(ids["hms"]), json=daten)
            assert r.status_code == 201, r.get_json()
            j = r.get_json()
            assert (j["betroffen"], j["nicht_gefunden"], j["empfaenger"], j["mail"]) == (1, ["TEST-X-0404"], 0, False), j
            assert j["rueckruf"]["nicht_gefunden"] == ["TEST-X-0404"] and "mail_count" in j["rueckruf"], j["rueckruf"]
            # Lesen dürfen alle mit Zugang – das Mitglied ohne Bestand sieht den Rückruf, aber keine Zahl über fremde.
            x = mg.get(RR.format(ids["hms"])).json["rueckrufe"][0]
            assert x["betroffen"] == 0 and not x["artikel"] and "nicht_gefunden" not in x and "mail_count" not in x, x
            r = kp.post(f"/api/material/rueckrufe/{j['rueckruf']['id']}/beenden", json={"vermerk": "Testvermerk"})
            assert r.status_code == 200, r.get_json()
            # Mit Mail: Der Verwalter der Nachbarstadt wird benachrichtigt, die Material-Verwaltung erfährt die Zahl.
            r = kp.post(RR.format(ids["hms"]), json=dict(daten, mail=True))
            assert (r.json["betroffen"], r.json["empfaenger"]) == (1, 1), r.get_json()
            assert [an for an, _, _ in post] == ["wart_ns@example.org"], post
    finally:
        post_zurueck(alt)
    print("Rückrufe: anlegen nur die Material-Verwaltung bestanden.")


# --- 2. Betroffene Artikel, Banner, Übersicht und Listen je Bereich  ----------------------------------------------------


# Herkunft: test_material_rueckruf::test_betroffene_und_hinweise
def test_betroffene_und_hinweise():
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, system, lager, art = rueckruf_welt(tmp)
            w, p1, kp, f = k["wart"], k["pruefer"], k["katalog"], k["fuehrung"]
            hms = ids["hms"]
            # Ein ausgesonderter Artikel ist außer Dienst und nie betroffen.
            weg = neuer_artikel(w, hms, lager, serial_no="RR-4")["id"]
            assert p1.post(f"/api/material/artikel/{weg}/sperren", json={"grund": "verlust"}).status_code == 200
            assert w.post(f"/api/material/artikel/{weg}/aussondern", json={"grund": "irreparabel"}).status_code == 200
            # Ein Artikel eines anderen Produkts ist nie betroffen.
            gurt = neuer_artikel(w, ids["gurt"], lager, serial_no="RR-1", manufactured_on="2024-01")["id"]

            # Ohne Seriennummern: alle Artikel des Produkts im Bestand.
            r = anlegen(kp, hms, title="Alle Karabiner HMS Beta", description="Testbeschreibung: nicht verwenden.",
                        url="https://example.org/rr-alle", mail=False)
            assert r.status_code == 201, r.get_json()
            alle = r.json
            # Die Material-Verwaltung bekommt die Zahlen über alles und die Zahl der Empfänger.
            assert (alle["betroffen"], alle["offen"], alle["mail"], alle["empfaenger"]) == (3, 3, False, 0), alle
            assert alle["rueckruf"]["alle"] and alle["rueckruf"]["mail"] is False and not alle["rueckruf"]["mail_count"]
            assert "mail_count" not in f.get(RR.format(hms)).json["rueckrufe"][0]           # andere nur „mail“
            assert {a["id"] for a in alle["rueckruf"]["artikel"]} == set(art.values())
            # Mit Seriennummern: Vergleich ohne Groß/klein und ohne Leerraum außen; unbekannte kommen als Hinweis zurück –
            # an die Material-Verwaltung (für alle anderen hieße „nicht gefunden“ auch „nicht in fremden Gliederungen“).
            r = anlegen(k["adm"], hms, title="Nur zwei Seriennummern", serials=" rr-1 \nRR-2\nXY-9\nrr-4", mail=False)
            assert r.status_code == 201, r.get_json()
            teil = r.json
            assert teil["betroffen"] == 2 and teil["offen"] == 2 and teil["empfaenger"] == 0, teil
            assert teil["nicht_gefunden"] == ["XY-9", "rr-4"], teil["nicht_gefunden"]       # RR-4 ist ausgesondert
            assert {a["serial_no"] for a in teil["rueckruf"]["artikel"]} == {"RR-1", "rr-2"}
            assert teil["rueckruf"]["nicht_gefunden"] == ["XY-9", "rr-4"]
            x = f.get(RR.format(hms)).json["rueckrufe"][0]
            assert x["title"] == "Nur zwei Seriennummern" and "nicht_gefunden" not in x and x["betroffen"] == 2, x
            assert kp.get(RR.format(hms)).json["rueckrufe"][0]["nicht_gefunden"] == ["XY-9", "rr-4"]

            # Banner-Daten am Artikel: die laufenden Rückrufe, die ihn betreffen – für alle mit Lesezugang.
            a1 = f.get(f"/api/material/artikel/{art['RR-1']}").json["artikel"]
            assert [x["title"] for x in a1["rueckrufe"]] == ["Nur zwei Seriennummern", "Alle Karabiner HMS Beta"], a1["rueckrufe"]
            x = a1["rueckrufe"][1]
            assert x["zustand"] == "offen" and x["grund"] is None and x["alle"], x
            assert x["description"] == "Testbeschreibung: nicht verwenden." and x["url"] == "https://example.org/rr-alle"
            a3 = f.get(f"/api/material/artikel/{art['RR-3']}").json["artikel"]
            assert [x["title"] for x in a3["rueckrufe"]] == ["Alle Karabiner HMS Beta"], a3["rueckrufe"]
            assert f.get(f"/api/material/artikel/{gurt}").json["artikel"]["rueckrufe"] == []
            assert f.get(f"/api/material/artikel/{weg}").json["artikel"]["rueckrufe"] == []
            assert k["nutzer"].get(f"/api/material/artikel/{art['RR-1']}").status_code == 403

            # Produkt: laufende Rückrufe mit ihren Artikeln (neueste zuerst).
            p = f.get(f"/api/material/produkte/{hms}").json["produkt"]
            assert [x["title"] for x in p["rueckrufe"]] == ["Nur zwei Seriennummern", "Alle Karabiner HMS Beta"]
            assert all(x["aktiv"] and x["artikel"] for x in p["rueckrufe"])
            assert p["rueckrufe"][1]["artikel"][0]["pfad"] == "OG Musterstadt / Lager", p["rueckrufe"][1]["artikel"][0]
            assert f.get(f"/api/material/produkte/{ids['gurt']}").json["produkt"]["rueckrufe"] == []

            # Übersicht (/start): laufende Rückrufe mit Produkt und Zahlen – nur, was Artikel im Bestand betrifft.
            leer = rueckruf_produkt(kp, ids, "HMS Leer", "HL-1")
            r = anlegen(kp, leer, title="Ohne Bestand", mail=False)
            assert r.status_code == 201 and r.json["betroffen"] == 0, r.get_json()
            s = f.get("/api/material/start").json["rueckrufe"]
            assert [x["title"] for x in s] == ["Nur zwei Seriennummern", "Alle Karabiner HMS Beta"], s
            assert s[1]["produkt"] == {"id": hms, "manufacturer": "Testwerk", "model": "HMS Beta", "description": "",
                                       "article_no": "HB-7"}
            assert (s[1]["betroffen"], s[1]["offen"]) == (3, 3) and (s[0]["betroffen"], s[0]["offen"]) == (2, 2)
            # GET /rueckrufe zeigt alle laufenden, auch ohne Bestand.
            liste = f.get("/api/material/rueckrufe").json["rueckrufe"]
            assert {x["title"] for x in liste} == {"Nur zwei Seriennummern", "Alle Karabiner HMS Beta", "Ohne Bestand"}
            # Artikellisten tragen die Marke „Rückruf“ (Titel des offenen Rückrufs), solange er offen ist.
            zeilen = {x["id"]: x for x in w.get(f"/api/material/ordner/{lager}").json["ordner"]["artikel"]}
            assert zeilen[art["RR-3"]]["rueckruf"] == "Alle Karabiner HMS Beta", zeilen[art["RR-3"]]
            assert zeilen[art["RR-1"]]["rueckruf"] and zeilen[gurt]["rueckruf"] is None
            # Das Journal des Produkts (und damit jedes Artikels) führt den Rückruf.
            j = [e for e in p["journal"] if e["action"] == "rueckruf"]
            assert len(j) == 2 and j[0]["entity"] == "product" and j[0]["nachher"]["serials"] == ["rr-1", "RR-2", "XY-9", "rr-4"], j
            assert j[1]["nachher"]["serials"] == "alle" and j[1]["nachher"]["mail"] is False
            assert any(e["action"] == "rueckruf" for e in a1["journal"])
            assert post == []
    finally:
        post_zurueck(alt)
    print("Rückrufe: betroffene Artikel, Banner und Übersicht bestanden.")


# Herkunft: test_material_rueckruf::test_listen_je_bereich
def test_listen_je_bereich():
    """Übersicht (/start), Rückrufliste, Produkt und Rückrufe am Produkt zählen und zeigen je Konto nur den eigenen
    Bereich: der Materialwart von Musterstadt seine drei Karabiner, der der Nachbarstadt seine zwei, die Verwaltung alle
    fünf. Wer keinen betroffenen Artikel sieht, hat auf der Übersicht keinen Kasten – in der Liste steht der Rückruf
    trotzdem (der Katalog ist global)."""
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, lager, art, wart_ns, ns_art = rueckruf_zwei_bereiche(tmp)
            hms, w = ids["hms"], k["wart"]

            def inventar(iid):
                return zeile_datei(tmp, "SELECT inventory_no FROM mat_item WHERE id = ?", (iid,))["inventory_no"]
            # Die Material-Verwaltung legt an und sieht alle Bestände – ihre Zahlen zählen alles.
            r = anlegen(k["katalog"], hms, title="Alle Karabiner", mail=False)
            assert r.status_code == 201 and r.json["betroffen"] == 5, r.get_json()
            r = anlegen(k["katalog"], hms, title="Nur Nachbarstadt", serials="TEST-NS-2", mail=False)
            assert r.status_code == 201 and r.json["betroffen"] == 1, r.get_json()
            for c, eigene, fremde in ((w, set(art.values()), set(ns_art.values())),
                                      (wart_ns, set(ns_art.values()), set(art.values()))):
                start = c.get("/api/material/start").json["rueckrufe"]
                liste = {x["title"]: x for x in c.get("/api/material/rueckrufe").json["rueckrufe"]}
                rr = {x["title"]: x for x in c.get(RR.format(hms)).json["rueckrufe"]}
                produkt = {x["title"]: x for x in c.get(f"/api/material/produkte/{hms}").json["produkt"]["rueckrufe"]}
                assert set(liste) == set(rr) == set(produkt) == {"Alle Karabiner", "Nur Nachbarstadt"}, liste
                for quelle in (liste, rr, produkt):
                    assert quelle["Alle Karabiner"]["betroffen"] == len(eigene), quelle
                for quelle in (rr, produkt):
                    ids_ = {a["id"] for x in quelle.values() for a in x["artikel"]}
                    assert ids_ <= eigene and not ids_ & fremde, (quelle, eigene)
                    assert {a["id"] for a in quelle["Alle Karabiner"]["artikel"]} == eigene
                if c is w:
                    assert [x["title"] for x in start] == ["Alle Karabiner"], start
                    assert liste["Nur Nachbarstadt"]["betroffen"] == 0
                else:
                    assert [x["title"] for x in start] == ["Nur Nachbarstadt", "Alle Karabiner"], start
                    assert (liste["Nur Nachbarstadt"]["betroffen"], liste["Nur Nachbarstadt"]["offen"]) == (1, 1)
                # Inventarnummern fremder Artikel stehen nirgends (die Seriennummern des Rückrufs selbst schon – sie
                # gehören zur Meldung des Herstellers, nicht zum Bestand).
                text = "".join(c.get(u).get_data(as_text=True) for u in ("/api/material/rueckrufe", RR.format(hms)))
                text += json.dumps([start, c.get(f"/api/material/produkte/{hms}").json["produkt"]["rueckrufe"]])
                for i in fremde:
                    assert inventar(i) not in text, (i, text)
                for i in eigene:
                    assert inventar(i) in text, i
            # Die Verwaltung: alles.
            liste = {x["title"]: x for x in k["adm"].get("/api/material/rueckrufe").json["rueckrufe"]}
            assert (liste["Alle Karabiner"]["betroffen"], liste["Nur Nachbarstadt"]["betroffen"]) == (5, 1), liste
            # Die Marke „Rückruf“ in der Ordnerliste und das Banner am eigenen Artikel bleiben.
            zeilen = {x["id"]: x["rueckruf"] for x in w.get(f"/api/material/ordner/{lager}").json["ordner"]["artikel"]}
            assert zeilen[art["RR-1"]] == "Alle Karabiner", zeilen
            a = w.get(f"/api/material/artikel/{art['RR-1']}").json["artikel"]
            assert [x["title"] for x in a["rueckrufe"]] == ["Alle Karabiner"], a["rueckrufe"]
    finally:
        post_zurueck(alt)
    print("Rückrufe: Listen je Bereich bestanden.")


# Herkunft: test_material_rueckruf::test_review_lieferung4
def test_review_lieferung4():
    """Befunde aus dem Review: Seriennummern mit innerem Leerraum (auch geschützten Leerzeichen) treffen den Artikel,
    ein Zeilentrenner im Titel landet nicht im Betreff, mehrere offene Rückrufe stehen alle in der Prüfung."""
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, _, lager, art = rueckruf_welt(tmp)
            kp, w, p1 = k["katalog"], k["wart"], k["pruefer"]
            # Am Artikel zieht die Speicherung Leerraum zusammen („AB  12“ → „AB 12“); der Rückruf vergleicht genauso.
            ab = neuer_artikel(w, ids["hms"], lager, serial_no="AB  12")["id"]
            r = anlegen(k["adm"], ids["hms"], title="Leerraum", serials="ab  12\nRR\u00a01X", mail=False)
            assert r.status_code == 201 and r.json["betroffen"] == 1 and r.json["nicht_gefunden"] == ["RR\u00a01X"], r.get_json()
            assert [x["title"] for x in w.get(f"/api/material/artikel/{ab}").json["artikel"]["rueckrufe"]] == ["Leerraum"]
            # Ein Zeilentrenner (U+2028) im Titel: Der Betreff bleibt eine Zeile, die Mail geht hinaus.
            post.clear()
            r = anlegen(kp, ids["hms"], title="Schnapper\u2028prüfen", serials="RR-3")
            assert r.status_code == 201, r.get_json()
            assert post and all(len(b.splitlines()) == 1 and "\u2028" not in b for _, b, _ in post), post
            assert "Schnapper prüfen" in post[0][1], post[0][1]
            # Zwei offene Rückrufe an RR-3 („alle“ gibt es noch nicht – „Leerraum“ betrifft nur AB 12): beide in der Prüfung.
            assert anlegen(kp, ids["hms"], title="Für alle", mail=False).status_code == 201
            pr = starten(p1, art["RR-3"]).json["pruefung"]
            assert pr["artikel"]["rueckruf"] == "Schnapper\u2028prüfen · Für alle", pr["artikel"]
    finally:
        post_zurueck(alt)
    print("Rückrufe: Review-Befunde Lieferung 4 bestanden.")


# --- 3. Mail: Empfänger, Hintergrund, DEMO-Konten, „still“  -------------------------------------------------------------


# Herkunft: test_material_rueckruf::test_mail_empfaenger
def test_mail_empfaenger():
    """Empfänger je betroffenem Artikel (Phase 2, Bauentwurf 2.6): die Verwalter seiner Heimat und die Prüfer, die ihn
    geprüft haben und dort heute prüfen dürfen; hat er keinen Verwalter, die Material-Verwaltung (gibt es keine, die
    Plattform-Verwaltung). Jeder Empfänger
    bekommt eine Mail mit genau den betroffenen Artikeln, die er sehen darf – aus einer fremden Gliederung steht darin
    nichts, auch keine Zahl."""
    post, alt = post_abfangen(scheitert={"wart2@example.org"})
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, system, lager, art = rueckruf_welt(tmp)
            adm, w, kp = k["adm"], k["wart"], k["katalog"]
            hms = ids["hms"]
            gid = zeile_datei(tmp, "SELECT parent_id FROM mat_folder WHERE id = ?", (lager,))["parent_id"]
            # Verwalter der Gliederung: wart (aus aufbau), wart2 (an ihn scheitert die Mail), wart3 (danach deaktiviert);
            # wart_fz verwaltet nur ein Fahrzeug, in dem kein betroffener Artikel liegt.
            _, wart2 = konto(app, adm, "wart2@example.org")
            _, wart3 = konto(app, adm, "wart3@example.org")
            _, wart_fz = konto(app, adm, "wart_fz@example.org")
            fahrzeug = ordner_neu(adm, gid, "Testfahrzeug", "fahrzeug")
            for uid in (wart2, wart3):
                freigeben(adm, gid, uid, "verwalten")
            freigeben(adm, fahrzeug, wart_fz, "verwalten")
            # Prüfer: pruefer (lesen und prüfen an der Gliederung), p2 prüft nur ein anderes Produkt; p3 bis p6 prüfen nur
            # im Lager – p4 verliert danach die Urkundennummer, p5 wird deaktiviert, p6s Prüffreigabe läuft ab.
            p2 = zweiter_pruefer(app, adm)
            p = {}
            for n in (3, 4, 5, 6):
                p[n] = konto(app, adm, f"pruefer{n}@example.org", mat_pruefer=True, urkundennummer=f"1012-471{n}")
                freigeben(adm, lager, p[n][1], "pruefen")
                unterschreiben(p[n][0])
            anderes = rueckruf_produkt(kp, ids, "HMS Gamma", "HG-1")
            fremd = neuer_artikel(w, anderes, lager, serial_no="RR-1")["id"]
            rueckruf_pruefen(k["pruefer"], art["RR-1"])                                     # betroffen (beide Rückrufe)
            rueckruf_pruefen(p2, fremd)                                                     # anderes Produkt
            rueckruf_pruefen(p[3][0], art["RR-3"])                                          # nur im Rückruf „alle“ betroffen
            for n in (4, 5, 6):
                rueckruf_pruefen(p[n][0], art["rr-2"])                                      # betroffen – danach ohne P(A)
            # Eine zweite Gliederung mit eigenem Verwalter und eigener Prüferin; eine dritte ganz ohne Verwalter.
            ns, _ = gliederung(adm, "OG Nachbarstadt", standard=False)
            _, wart_ns = konto(app, adm, "wart_ns@example.org")
            freigeben(adm, ns, wart_ns, "verwalten")
            pruefer_ns, pruefer_ns_id = konto(app, adm, "pruefer_ns@example.org", mat_pruefer=True,
                                              urkundennummer="1012-4719")
            freigeben(adm, ns, pruefer_ns_id, "pruefen")
            unterschreiben(pruefer_ns)
            ns_art = neuer_artikel(adm, hms, ordner_neu(adm, ns, "Lager Nachbarstadt"), serial_no="RR-NS")["id"]
            rueckruf_pruefen(pruefer_ns, ns_art)
            ow, _ = gliederung(adm, "OG Ohnewart", standard=False)
            ow_art = neuer_artikel(adm, hms, ordner_neu(adm, ow, "Lager Ohnewart"), serial_no="RR-OW")["id"]
            assert adm.put(f"/api/admin/users/{wart3}", json={"active": False}).status_code == 200
            assert adm.put(f"/api/admin/users/{p[5][1]}", json={"active": False}).status_code == 200
            sql_datei(tmp, "UPDATE users SET urkundennummer = ' - ' WHERE id = ?", (p[4][1],))
            sql_datei(tmp, "UPDATE mat_folder_grant SET valid_until = ? WHERE user_id = ? AND permission = 'pruefen'",
                      ((_heute() - timedelta(days=1)).isoformat(), p[6][1]))
            inv = {r["id"]: r["inventory_no"] for r in [zeile_datei(tmp, "SELECT id, inventory_no FROM mat_item WHERE id = ?",
                                                             (i,)) for i in (*art.values(), ns_art, ow_art)]}

            def mails():
                return {an: inhalt for an, _, inhalt in post}

            r = anlegen(adm, hms, title="Schnapper prüfen", description="Testbeschreibung des Herstellers.",
                        url="https://example.org/rr-1", serials="RR-1\nrr-2\nRR-NS")
            assert r.status_code == 201, r.get_json()
            ruid = r.json["rueckruf"]["id"]
            an = mails()
            assert sorted(an) == ["pruefer@example.org", "pruefer_ns@example.org", "wart2@example.org",
                                  "wart@example.org", "wart_ns@example.org"], sorted(an)
            assert r.json["empfaenger"] == 5 and r.json["betroffen"] == 3, r.get_json()
            betreff = post[0][1]
            assert betreff == "Rückruf: Testwerk HMS Beta – Schnapper prüfen", betreff
            # Musterstadt: die beiden eigenen Artikel, nichts aus der Nachbarstadt – auch nicht in der Zahl.
            for adr in ("wart@example.org", "wart2@example.org", "pruefer@example.org"):
                inhalt = an[adr]
                for teil in ("Testbeschreibung des Herstellers.", "https://example.org/rr-1", "  RR-1\n", "  rr-2\n",
                             "Dein Bereich: 2 betroffene Artikel", "Grund „Rückruf“", inv[art["RR-1"]], inv[art["rr-2"]],
                             f"https://strömis.de/materialablage/katalog/produkt/{hms}", "https://strömis.de/materialablage\n",
                             "OG Musterstadt / Lager"):
                    assert teil in inhalt, (adr, teil, inhalt)
                assert inv[ns_art] not in inhalt and "Nachbarstadt" not in inhalt, (adr, inhalt)
            # Nachbarstadt: nur ihr Artikel.
            for adr in ("wart_ns@example.org", "pruefer_ns@example.org"):
                inhalt = an[adr]
                assert "Dein Bereich: 1 betroffener Artikel" in inhalt and inv[ns_art] in inhalt, (adr, inhalt)
                assert "OG Nachbarstadt / Lager Nachbarstadt" in inhalt, inhalt
                assert "Musterstadt" not in inhalt and inv[art["RR-1"]] not in inhalt and inv[art["rr-2"]] not in inhalt
            # Ergebnis gespeichert: vier angenommen, eine gescheitert (wart2) – sehen kann das nur die Verwaltung.
            z = zeile_datei(tmp, "SELECT mailed_at, mail_count, mail_failed FROM mat_recall WHERE id = ?", (ruid,))
            assert z["mailed_at"] and (z["mail_count"], z["mail_failed"]) == (4, 1), z
            x = adm.get(RR.format(hms)).json["rueckrufe"][0]
            assert (x["mail_count"], x["mail_failed"]) == (4, 1) and x["mailed_at"] == z["mailed_at"] and x["mail"], x
            x = k["fuehrung"].get(RR.format(hms)).json["rueckrufe"][0]
            assert x["mail"] is True and not {"mailed_at", "mail_count", "mail_failed", "nicht_gefunden"} & set(x), x
            assert (x["betroffen"], x["offen"]) == (2, 2), x

            # Ohne Seriennummern ist auch RR-3 betroffen – und damit p3 (er sieht nur das Lager) – und RR-OW: Ohne
            # Verwalter geht er an die Material-Verwaltung (katalog, ohne Plattform-Verwaltung), die alles sieht – nicht an
            # die Plattform-Verwaltung, solange es eine Material-Verwaltung gibt.
            del post[:]
            r = anlegen(adm, hms, title="Alle HMS Beta")
            an = mails()
            assert sorted(an) == ["katalog@example.org", "pruefer3@example.org", "pruefer@example.org",
                                  "pruefer_ns@example.org", "wart2@example.org", "wart@example.org",
                                  "wart_ns@example.org"], sorted(an)
            assert "alle Artikel dieses Produkts" in an["wart@example.org"]
            assert "Dein Bereich: 3 betroffene Artikel" in an["wart@example.org"]
            assert "Dein Bereich: 3 betroffene Artikel" in an["pruefer3@example.org"]
            assert "Dein Bereich: 5 betroffene Artikel" in an["katalog@example.org"] and inv[ow_art] in an["katalog@example.org"]
            assert inv[ow_art] not in an["wart@example.org"] and inv[ow_art] not in an["wart_ns@example.org"]
            # Die Material-Verwaltung ohne Plattform-Verwaltung bekommt beim Anlegen die vollen Zahlen.
            del post[:]
            r = anlegen(kp, hms, title="Von der Material-Verwaltung", serials="RR-1\nRR-NS")
            assert r.status_code == 201 and (r.json["betroffen"], r.json["empfaenger"]) == (2, 5), r.get_json()
            assert r.json["nicht_gefunden"] == [] and "benachrichtigt" not in r.json, r.get_json()
            assert sorted(mails()) == ["pruefer@example.org", "pruefer_ns@example.org", "wart2@example.org",
                                       "wart@example.org", "wart_ns@example.org"], post
            # Nur in der Nachbarstadt betroffen: Die Mail geht an deren Verwalter und Prüferin.
            del post[:]
            r = anlegen(kp, hms, title="Nur Nachbarstadt", serials="RR-NS")
            assert (r.json["betroffen"], r.json["offen"], r.json["empfaenger"]) == (1, 1, 2), r.get_json()
            assert sorted(mails()) == ["pruefer_ns@example.org", "wart_ns@example.org"], post

            # Solange der Versand läuft: mail_count ist die Zahl der Empfänger, mailed_at noch leer („wird verschickt“).
            from app.material.services import rueckruf
            wartend = []
            rueckruf.HINTERGRUND = lambda fn, *a: wartend.append((fn, a))
            r = anlegen(adm, hms, title="Versand läuft", serials="RR-1")
            x = r.json["rueckruf"]
            assert r.json["empfaenger"] == 3 and x["mailed_at"] is None and (x["mail_count"], x["mail_failed"]) == (3, 0), x
            rueckruf.HINTERGRUND = lambda fn, *a: fn(*a)
            with app.app_context():
                for fn, a in wartend:
                    fn(*a)
            x = adm.get(RR.format(hms)).json["rueckrufe"][0]
            assert x["title"] == "Versand läuft" and x["mailed_at"] and (x["mail_count"], x["mail_failed"]) == (2, 1), x
            # Hat der Artikel keinen Verwalter mehr, bekommt die Material-Verwaltung die Mail (der Prüfer weiter).
            sql_datei(tmp, "DELETE FROM mat_folder_grant WHERE folder_id = ? AND permission = 'verwalten'", (gid,))
            del post[:]
            r = anlegen(adm, hms, title="Ohne Materialwart", serials="RR-1")
            assert sorted(mails()) == ["katalog@example.org", "pruefer@example.org"], post
            # Gibt es keine Material-Verwaltung außer der Plattform-Verwaltung, bekommt diese sie.
            sql_datei(tmp, "UPDATE users SET recht_material = 1 WHERE email = 'katalog@example.org'")
            del post[:]
            r = anlegen(adm, hms, title="Ohne Materialwart, ohne Material-Verwaltung", serials="RR-1")
            assert sorted(mails()) == ["admin@example.org", "pruefer@example.org"], post
            sql_datei(tmp, "UPDATE users SET recht_material = 3 WHERE email = 'katalog@example.org'")
            # Ohne Empfänger (Produkt ohne Artikel im Bestand) ist der Versand gleich fertig.
            del post[:]
            leer = rueckruf_produkt(kp, ids, "HMS Leer", "HL-2")
            r = anlegen(adm, leer, title="Niemand da")
            assert r.status_code == 201 and r.json["empfaenger"] == 0 and post == [], r.get_json()
            x = r.json["rueckruf"]
            assert x["mailed_at"] and x["mail_count"] == 0 and x["mail_failed"] == 0 and x["mail"] is True, x
            # Ohne Material-Verwaltung, Plattform-Verwaltung und Verwalter erreicht die Mail niemanden – auch das ist
            # schnell fertig. Im Dienst gerufen: Über die Schnittstelle legt nur die Material-Verwaltung an, und die
            # bekäme die Mail.
            sql_datei(tmp, "UPDATE users SET recht_verwaltung = 0, recht_material = 1 WHERE email IN "
                           "('admin@example.org', 'katalog@example.org')")
            del post[:]
            from flask import g
            with app.test_request_context():
                from app import db
                g.user = db.query("SELECT * FROM users WHERE email = 'katalog@example.org'", one=True)
                ruid, info = rueckruf.anlegen(hms, {"title": "Niemand erreichbar", "serials": "rr-2"}, g.user)
            assert post == [] and info["benachrichtigt"] is False, info
            z = zeile_datei(tmp, "SELECT mailed_at, mail_count, mail_failed FROM mat_recall WHERE id = ?", (ruid,))
            assert z["mailed_at"] and (z["mail_count"], z["mail_failed"]) == (0, 0), z
    finally:
        post_zurueck(alt)
    print("Rückrufe: Mail-Empfänger bestanden.")


# Herkunft: test_material_rueckruf::test_mail_im_hintergrund
def test_mail_im_hintergrund():
    """Mit dem echten Hintergrund-Thread: Er schreibt das Ergebnis in seinem eigenen App-Kontext."""
    import threading
    from app.material.services import mailprotokoll
    alt = (mailprotokoll.versand, mailprotokoll.MAILSERVER)
    post = []
    mailprotokoll.versand = lambda an, betreff, inhalt: post.append((an, threading.current_thread().name)) or (True, "")
    mailprotokoll.MAILSERVER = lambda: True
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, system, lager, art = rueckruf_welt(tmp)
            r = anlegen(k["katalog"], ids["hms"], title="Im Hintergrund")
            assert r.status_code == 201 and r.json["empfaenger"] == 1, r.get_json()
            ruid = r.json["rueckruf"]["id"]
            for _ in range(100):
                z = zeile_datei(tmp, "SELECT mailed_at, mail_count, mail_failed FROM mat_recall WHERE id = ?", (ruid,))
                if z["mailed_at"]:
                    break
                time.sleep(0.05)
            # Der Verwalter der Gliederung – die Material-Verwaltung nicht: Die Artikel haben einen Verwalter.
            assert z["mailed_at"] and (z["mail_count"], z["mail_failed"]) == (1, 0), z
            assert post == [("wart@example.org", "mail")], post
    finally:
        mailprotokoll.versand, mailprotokoll.MAILSERVER = alt
    print("Rückrufe: Mail im Hintergrund bestanden.")


# Herkunft: test_material_vor_merge::test_demo_konto_keine_material_verwaltung
def test_demo_konto_keine_material_verwaltung():
    """Verbesserung 2: Ein DEMO-Konto mit Stufe Verwaltung verschluckt den Rückfall auf die Plattform-Verwaltung nicht."""
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        from mat_welt import _KONTEN, _konten, anmelden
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


# Herkunft: test_material_vor_merge::test_rueckruf_ohne_mailserver
def test_still_ohne_mailserver():
    """Verbesserung 1: Ohne Mailserver (bzw. unter der Umgebungssperre) sagt die Antwort „still“ – die Zählung bleibt."""
    from app.material.services import erinnerung, mailprotokoll, rueckruf
    with tempfile.TemporaryDirectory() as tmp:
        t = nordsued_welt(tmp)
        a = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="STILL-1")["id"]
        pruefung_festschreiben(t.p, a)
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
    # Wie die Oberfläche „still“ ausspricht (Rückmeldung nach dem Anlegen, Mailzeile der Karte – mit und ohne
    # Zahl der Empfänger, vor und nach dem Versand, beide Gründe), prüft test_mat_antrag_browser.py::test_browser
    # (rueckrufe).
    print("Rückruf ohne Mailserver bestanden.")


# Herkunft: test_material_nach_merge::test_rueckruf_still_beim_versand
def test_still_beim_versand():
    """„still“ ist der Stand beim Anlegen: ohne Mailserver angelegt, später mit Mailserver gelesen – weiter „kein
    Mailserver“; mit Mailserver angelegt, später ohne gelesen – kein „still“."""
    from app.material.services import mailprotokoll, rueckruf
    with tempfile.TemporaryDirectory() as tmp:
        t = nordsued_welt(tmp)
        a = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="STILL-1")["id"]
        pruefung_festschreiben(t.p, a)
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


# --- 4. Zustand je Artikel: Sperre, Prüfung, Antrag, Entwurf  -----------------------------------------------------------


# Herkunft: test_material_rueckruf::test_sperre_und_zustand
def test_sperre_und_zustand():
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, system, lager, art = rueckruf_welt(tmp)
            w, p1, kp, f = k["wart"], k["pruefer"], k["katalog"], k["fuehrung"]
            hms = ids["hms"]
            # Geprüft vor dem Rückruf: zählt nicht.
            vorher = rueckruf_pruefen(p1, art["rr-2"])
            rueckruf_pruefen(p1, art["RR-3"])
            r = anlegen(kp, hms, title="Gelenk prüfen", mail=False)
            ruid = r.json["rueckruf"]["id"]
            assert (r.json["betroffen"], r.json["offen"]) == (3, 3), r.get_json()
            # Gesperrt wird nicht automatisch.
            for iid in art.values():
                assert f.get(f"/api/material/artikel/{iid}").json["artikel"]["lock_state"] == "frei"

            # Sperren mit Grund „Rückruf“: nur Prüfer.
            url = f"/api/material/artikel/{art['RR-1']}/sperren"
            assert w.post(url, json={"grund": "rueckruf"}).status_code == 403
            assert kp.post(url, json={"grund": "rueckruf"}).status_code == 403
            r = p1.post(url, json={"grund": "rueckruf", "text": "Gelenk prüfen"})
            assert r.status_code == 200, r.get_json()
            a = r.json["artikel"]
            assert a["lock_state"] == "gesperrt" and a["status"] == "gesperrt" and a["folder_id"] == system["gesperrt"], a
            assert a["lock_reason"] == "Rückruf: Gelenk prüfen", a["lock_reason"]
            assert [(x["zustand"], x["grund"]) for x in a["rueckrufe"]] == [("erledigt", "gesperrt")], a["rueckrufe"]

            # Eine Prüfung nach dem Rückruf erledigt ihn; eine Berichtigung einer Prüfung von vorher nicht.
            time.sleep(1.1)                                  # Zeitstempel zählen in ganzen Sekunden
            rueckruf_pruefen(p1, art["RR-3"])
            r = p1.post(f"/api/material/pruefungen/{vorher}/berichtigen", json={"grund": "Tippfehler im Befund"})
            assert r.status_code == 201, r.get_json()
            assert abschluss(p1, r.json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
            zust = {iid: f.get(f"/api/material/artikel/{iid}").json["artikel"]["rueckrufe"][0] for iid in art.values()}
            assert (zust[art["RR-3"]]["zustand"], zust[art["RR-3"]]["grund"]) == ("erledigt", "geprueft"), zust
            assert zust[art["rr-2"]]["zustand"] == "offen", zust
            x = f.get(RR.format(hms)).json["rueckrufe"][0]
            assert (x["betroffen"], x["offen"]) == (3, 1), x
            assert {a["id"]: a["zustand"] for a in x["artikel"]} == {art["RR-1"]: "erledigt", art["rr-2"]: "offen",
                                                                       art["RR-3"]: "erledigt"}
            s = f.get("/api/material/start").json["rueckrufe"]
            assert [(y["id"], y["betroffen"], y["offen"]) for y in s] == [(ruid, 3, 1)], s
            # Die Marke in Listen bleibt nur am offenen Artikel.
            zeilen = {y["id"]: y["rueckruf"] for y in w.get(f"/api/material/ordner/{lager}").json["ordner"]["artikel"]}
            assert zeilen == {art["rr-2"]: "Gelenk prüfen", art["RR-3"]: None}, zeilen
            # Ein offener Rückruf blockiert die Freiprüfung nicht – sie macht ihn für den Artikel erledigt.
            time.sleep(1.1)
            rueckruf_pruefen(p1, art["RR-1"])
            a = f.get(f"/api/material/artikel/{art['RR-1']}").json["artikel"]
            assert a["lock_state"] == "frei" and a["rueckrufe"][0]["zustand"] == "erledigt", a["rueckrufe"]
            assert a["rueckrufe"][0]["grund"] == "geprueft"
    finally:
        post_zurueck(alt)
    print("Rückrufe: Sperre und Zustand bestanden.")


# Herkunft: test_material_vor_merge::test_r1_rueckruf_nach_antrag
def test_nach_antrag():
    with tempfile.TemporaryDirectory() as tmp:
        t = nordsued_welt(tmp)
        mit = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="R1-ALT")["id"]          # Prüfung zwischen Rückruf und Antrag
        ohne = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="R1-KONTROLLE")["id"]   # keine Prüfung dazwischen
        rolle = produkt_anlegen(t.mv, category_id=t.ids["karabiner"], model="Rolle Platzhalter", article_no="RP-1",
                            material_kind="metall_hardware", interval_months=12)
        anders = neuer_artikel(t.w, rolle, t.ga, serial_no="R1-NEU3")["id"]             # kommt per Produktwechsel hinein
        for iid in (mit, ohne, anders):
            pruefung_festschreiben(t.p, iid)
        time.sleep(1.1)                                      # gleiche Sekunde zählt als „vorher“
        r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe",
                      json={"title": "Rückruf Platzhalter", "description": "Platzhalter",
                            "serials": "R1-NEU\nR1-NEU2\nR1-NEU3", "mail": False})
        assert r.status_code == 201, r.get_json()
        time.sleep(1.1)
        pruefung_festschreiben(t.p, mit)                                    # damals nicht betroffen – kein Hinweis in der Prüfung
        pruefung_festschreiben(t.p, anders)
        time.sleep(1.1)
        antrag_bestaetigt(t, mit, serial_no="R1-NEU")
        antrag_bestaetigt(t, ohne, serial_no="R1-NEU2")
        antrag_bestaetigt(t, anders, product_id=t.ids["hms"])
        for iid in (mit, ohne, anders):
            assert rueckruf_am_artikel(t.w, iid) == [("Rückruf Platzhalter", "offen", None)], (iid, rueckruf_am_artikel(t.w, iid))
        # Marke in der Ordnerliste, Zahlen der Übersicht und der Produktseite, Lebenslauf.
        marke = {a["id"]: a["rueckruf"] for a in t.w.get(f"{API}/ordner/{t.ga}").json["ordner"]["artikel"]}
        assert marke[mit] == marke[ohne] == marke[anders] == "Rückruf Platzhalter", marke
        uebersicht = [(x["title"], x["betroffen"], x["offen"]) for x in t.w.get(f"{API}/start").json["rueckrufe"]]
        assert uebersicht == [("Rückruf Platzhalter", 3, 3)], uebersicht
        text = lebenslauf_text(t.w, tmp, mit)
        assert "für diesen Artikel offen" in text and "nach dem Rückruf geprüft" not in text, text[:3000]
        # Erst eine Prüfung nach dem Antrag erledigt den Rückruf für den Artikel.
        time.sleep(1.1)
        pruefung_festschreiben(t.p, mit)
        assert rueckruf_am_artikel(t.w, mit) == [("Rückruf Platzhalter", "erledigt", "geprueft")]
        assert rueckruf_am_artikel(t.w, ohne) == [("Rückruf Platzhalter", "offen", None)]
        uebersicht = [(x["title"], x["betroffen"], x["offen"]) for x in t.w.get(f"{API}/start").json["rueckrufe"]]
        assert uebersicht == [("Rückruf Platzhalter", 3, 2)], uebersicht
        assert "erledigt – nach dem Rückruf geprüft" in lebenslauf_text(t.w, tmp, mit)
        # Ein abgelehnter Antrag verschiebt nichts: Die Prüfung nach dem Rückruf zählt weiter.
        r = t.p.post(f"{API}/artikel/{mit}/antrag", json={"serial_no": "R1-ANDERS", "begruendung": "Platzhalter"})
        assert r.status_code == 201, r.get_json()
        r = t.w.post(f"{API}/antraege/{r.json['antrag']['id']}/ablehnen", json={"antwort": "Platzhalter"})
        assert r.status_code == 200, r.get_json()
        assert rueckruf_am_artikel(t.w, mit) == [("Rückruf Platzhalter", "erledigt", "geprueft")]
    print("R1 bestanden.")


# Herkunft: test_material_nach_merge::test_rueckruf_wieder_offen
def test_wieder_offen_nach_antrag():
    """Rückruf für alle Artikel, Artikel danach geprüft (erledigt). Ein Antrag nur auf die Seriennummer (Tippfehler):
    Karte und Rückfrage sagen, dass der Rückruf danach wieder offen ist; nach dem Bestätigen ist er offen und das
    Journal vermerkt es. Ein Artikel mit offenem Rückruf und ein gesperrter bekommen den Satz nicht."""
    with tempfile.TemporaryDirectory() as tmp:
        t = nordsued_welt(tmp)
        a = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="TIPPFEHLR")["id"]
        b = neuer_artikel(t.w, t.ids["hms"], t.ga, serial_no="OFFEN-1")["id"]
        for iid in (a, b):
            pruefung_festschreiben(t.p, iid)
        time.sleep(1.1)
        r = t.mv.post(f"{API}/produkte/{t.ids['hms']}/rueckrufe", json={"title": "Platzhalter alle", "mail": False})
        assert r.status_code == 201, r.get_json()
        time.sleep(1.1)
        pruefung_festschreiben(t.p, a)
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
        pruefung_festschreiben(t.p, c)
        assert t.p.post(f"{API}/artikel/{c}/sperren", json={"grund": "rueckruf", "text": "Platzhalter"}).status_code == 200
        r = t.p.post(f"{API}/artikel/{c}/antrag", json={"serial_no": "GESPERRT-2", "begruendung": "Platzhalter"})
        assert r.status_code == 201, r.get_json()
        liste = {x["item_id"]: x for x in t.w.get(f"{API}/antraege").json["antraege"]}
        assert liste[c]["rueckruf"]["wieder_offen"] == [], liste[c]["rueckruf"]
    from app.material.services.beschriftung import FELD
    assert FELD["rueckruf_wieder_offen"] == "Rückruf wieder offen (erneut prüfen)"
    # Der Satz an Antragskarte und Rückfrage und die Beschriftung im Journal stehen als Ablauf in
    # test_mat_antrag_browser.py::test_browser (rueckrufe).
    print("Rückruf wieder offen bestanden.")


# Herkunft: test_material_vor_merge_2::test_n_a1_rueckruf_waehrend_entwurf
def test_waehrend_entwurf():
    with tempfile.TemporaryDirectory() as tmp:
        t = nordsued_welt(tmp)
        hms = t.ids["hms"]
        rueckruf_x = neuer_artikel(t.w, hms, t.ga, serial_no="NA1-RR")["id"]       # Rückruf kommt während des Entwurfs
        antrag_x = neuer_artikel(t.w, hms, t.ga, serial_no="NA1-ALT")["id"]        # Antrag kommt während des Entwurfs
        kontrolle = neuer_artikel(t.w, hms, t.ga, serial_no="NA1-KONTROLLE")["id"]  # Entwurf erst nach dem Rückruf
        for iid in (rueckruf_x, antrag_x, kontrolle):
            pruefung_festschreiben(t.p, iid)
        time.sleep(1.1)                                      # gleiche Sekunde zählt als „vorher“
        e_rr, e_antrag = pruefung_offen(t.p, rueckruf_x)["id"], pruefung_offen(t.p, antrag_x)["id"]
        # Beim Öffnen der Entwürfe sah der Prüfer keinen Rückruf.
        assert rueckruf_am_artikel(t.p, rueckruf_x) == rueckruf_am_artikel(t.p, antrag_x) == []
        time.sleep(1.1)
        r = t.mv.post(f"{API}/produkte/{hms}/rueckrufe",
                      json={"title": TITEL, "serials": "NA1-RR\nNA1-NEU\nNA1-KONTROLLE", "mail": False})
        assert r.status_code == 201, r.get_json()
        time.sleep(1.1)
        antrag_bestaetigt(t, antrag_x, serial_no="NA1-NEU")              # bei offenem Entwurf erlaubt (200)
        e_kontrolle = pruefung_offen(t.p, kontrolle)["id"]
        time.sleep(1.1)
        for pid in (e_rr, e_antrag, e_kontrolle):
            entwurf_festschreiben(t.p, pid)

        # Banner am Artikel (jede Rolle bekommt denselben Zustand).
        for c in (t.w, t.p, t.mv):
            assert rueckruf_am_artikel(c, rueckruf_x) == [(TITEL, "offen", None)], rueckruf_am_artikel(c, rueckruf_x)
            assert rueckruf_am_artikel(c, antrag_x) == [(TITEL, "offen", None)], rueckruf_am_artikel(c, antrag_x)
            assert rueckruf_am_artikel(c, kontrolle) == [(TITEL, "erledigt", "geprueft")]
        # Marke in der Ordnerliste, Übersicht, Produktseite.
        marke = {a["id"]: a["rueckruf"] for a in t.w.get(f"{API}/ordner/{t.ga}").json["ordner"]["artikel"]}
        assert (marke[rueckruf_x], marke[antrag_x], marke[kontrolle]) == (TITEL, TITEL, None), marke
        uebersicht = [(x["title"], x["betroffen"], x["offen"]) for x in t.w.get(f"{API}/start").json["rueckrufe"]]
        assert uebersicht == [(TITEL, 3, 2)], uebersicht
        produkt = t.w.get(f"{API}/produkte/{hms}").json["produkt"]["rueckrufe"]
        assert [(x["betroffen"], x["offen"]) for x in produkt if x["title"] == TITEL] == [(3, 2)], produkt
        # Jahresbericht des Zweigs.
        r = t.w.get(f"{API}/ordner/{t.ga}/bericht")
        assert r.status_code == 200, r.get_json()
        rr = [x for x in r.json["bericht"]["rueckrufe"] if x["titel"] == TITEL]
        assert [(x["betroffen"], x["offen"]) for x in rr] == [(3, 2)], rr
        assert sorted(a["zustand"] for a in rr[0]["artikel"]) == ["erledigt", "offen", "offen"], rr
        # Meine PSA: Karte trägt den Rückruf nur, solange er für den Artikel offen ist.
        person, person_id = neues_konto(t.app, "person_na1@example.org", name="Person Platzhalter", stufe=0)
        for iid in (rueckruf_x, kontrolle):
            r = t.w.put(f"{API}/artikel/{iid}/zuordnung", json={"user_id": person_id})
            assert r.status_code == 200, r.get_json()
        karten = {k["id"]: k["rueckruf"] for k in person.get(f"{API}/meine-psa").json["artikel"]}
        assert karten[rueckruf_x] and not karten[kontrolle], karten
        # Lebenslauf.
        text = lebenslauf_text(t.w, tmp, rueckruf_x)
        assert "für diesen Artikel offen" in text and "nach dem Rückruf geprüft" not in text, text[:3000]
        assert "für diesen Artikel offen" in lebenslauf_text(t.w, tmp, antrag_x)
        assert "erledigt – nach dem Rückruf geprüft" in lebenslauf_text(t.w, tmp, kontrolle)

        # Eine Prüfung, die nach Rückruf bzw. Antrag beginnt, erledigt ihn.
        for iid in (rueckruf_x, antrag_x):
            pruefung_festschreiben(t.p, iid)
            assert rueckruf_am_artikel(t.w, iid) == [(TITEL, "erledigt", "geprueft")], iid
        uebersicht = [(x["title"], x["betroffen"], x["offen"]) for x in t.w.get(f"{API}/start").json["rueckrufe"]]
        assert uebersicht == [(TITEL, 3, 0)], uebersicht
        karten = {k["id"]: k["rueckruf"] for k in person.get(f"{API}/meine-psa").json["artikel"]}
        assert not karten[rueckruf_x], karten
        assert "erledigt – nach dem Rückruf geprüft" in lebenslauf_text(t.w, tmp, rueckruf_x)
    print("N-A1 bestanden.")


# --- 5. Beenden und Löschen, Lebenslauf und Prüfung  --------------------------------------------------------------------


# Herkunft: test_material_rueckruf::test_beenden_und_loeschen
def test_beenden_und_loeschen():
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, system, lager, art = rueckruf_welt(tmp)
            w, kp, f = k["wart"], k["katalog"], k["fuehrung"]
            hms = ids["hms"]
            ruid = anlegen(kp, hms, title="Wird beendet", mail=False).json["rueckruf"]["id"]
            assert f.get(f"/api/material/artikel/{art['RR-1']}").json["artikel"]["rueckrufe"]
            r = kp.post(f"/api/material/rueckrufe/{ruid}/beenden", json={"vermerk": "Alle Artikel geprüft\nTestvermerk"})
            assert r.status_code == 200, r.get_json()
            # Kein Banner, kein Kasten, keine Marke mehr – am Produkt bleibt er sichtbar, mit Vermerk.
            a = f.get(f"/api/material/artikel/{art['RR-1']}").json["artikel"]
            assert a["rueckrufe"] == [], a["rueckrufe"]
            assert f.get("/api/material/start").json["rueckrufe"] == []
            assert f.get("/api/material/rueckrufe").json["rueckrufe"] == []
            assert all(y["rueckruf"] is None for y in w.get(f"/api/material/ordner/{lager}").json["ordner"]["artikel"])
            p = f.get(f"/api/material/produkte/{hms}").json["produkt"]
            assert len(p["rueckrufe"]) == 1 and not p["rueckrufe"][0]["aktiv"], p["rueckrufe"]
            assert p["rueckrufe"][0]["close_note"] == "Alle Artikel geprüft\nTestvermerk"
            assert "artikel" not in p["rueckrufe"][0]
            aktionen = [e["action"] for e in p["journal"]]
            assert aktionen[:2] == ["rueckruf_beendet", "rueckruf"], aktionen
            assert [e["action"] for e in a["journal"] if e["entity"] == "product"][:2] == ["rueckruf_beendet", "rueckruf"]
            # Ein neuer Rückruf steht wieder oben, der beendete darunter.
            anlegen(kp, hms, title="Neuer Rückruf", mail=False)
            assert [(x["title"], x["aktiv"]) for x in f.get(RR.format(hms)).json["rueckrufe"]] == [
                ("Neuer Rückruf", True), ("Wird beendet", False)]

            # Ein Produkt ohne Artikel lässt sich mitsamt seinen Rückrufen löschen.
            leer = rueckruf_produkt(kp, ids, "HMS Weg", "HW-1")
            r1 = anlegen(kp, leer, title="Weg damit", mail=False).json["rueckruf"]["id"]
            r2 = anlegen(kp, leer, title="Auch weg", mail=False).json["rueckruf"]["id"]
            kp.post(f"/api/material/rueckrufe/{r2}/beenden", json={"vermerk": "erledigt"})
            r = kp.delete(f"/api/material/produkte/{leer}", headers=H)
            assert r.status_code == 200, r.get_json()
            assert zeile_datei(tmp, "SELECT COUNT(*) AS n FROM mat_recall WHERE id IN (?, ?)", (r1, r2))["n"] == 0
            assert f.get(RR.format(leer)).status_code == 404
            assert kp.post(f"/api/material/rueckrufe/{r1}/beenden", json={"vermerk": "x"}).status_code == 404
            # Ein Produkt mit Artikeln bleibt (wie bisher) – samt Rückrufen.
            assert kp.delete(f"/api/material/produkte/{hms}", headers=H).status_code == 409
            assert len(f.get(RR.format(hms)).json["rueckrufe"]) == 2
    finally:
        post_zurueck(alt)
    print("Rückrufe: Beenden und Löschen bestanden.")


# Herkunft: test_material_rueckruf::test_lebenslauf_und_pruefung
def test_lebenslauf_und_pruefung():
    """Der Lebenslauf eines betroffenen Artikels nennt seine Rückrufe (laufende mit Zustand, beendete mit Vermerk),
    die Prüfung eines betroffenen Artikels zeigt den laufenden Rückruf – und ihr Abschluss erledigt ihn."""
    post, alt = post_abfangen()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k, ids, _, _, art = rueckruf_welt(tmp)
            kp, p1 = k["katalog"], k["pruefer"]
            r = anlegen(kp, ids["hms"], title="Schnapper klemmt", serials="RR-1", description="Nicht mehr verwenden.",
                        url="https://hersteller.example/rr")
            assert r.status_code == 201, r.get_json()
            r = anlegen(kp, ids["hms"], title="Etikett fehlerhaft")
            assert r.status_code == 201, r.get_json()
            alt_id = r.json["rueckruf"]["id"]
            assert kp.post(f"/api/material/rueckrufe/{alt_id}/beenden", json={"vermerk": "Hersteller hat zurückgezogen"},
                           headers=H).status_code == 200

            def lebenslauf(iid):
                r = p1.get(f"/materialablage/artikel/{iid}/lebenslauf.pdf")
                assert r.status_code == 200 and r.data[:4] == b"%PDF", r.status_code
                pfad = os.path.join(tmp, f"ll_{iid}.pdf")
                with open(pfad, "wb") as fh:
                    fh.write(r.data)
                return " ".join(" ".join(pdf_seiten(pfad)).split())

            text = lebenslauf(art["RR-1"])
            for wert in ("Rückrufe", "Schnapper klemmt", "betrifft diese Seriennummer", "Nicht mehr verwenden.",
                         "für diesen Artikel offen", "Etikett fehlerhaft", "alle Artikel des Produkts", "beendet am",
                         "Hersteller hat zurückgezogen"):
                assert wert in text, (wert, text[:2000])
            text = lebenslauf(art["rr-2"])
            assert "Etikett fehlerhaft" in text and "Schnapper klemmt" not in text, text[:2000]
            # Die Prüfung zeigt den laufenden Rückruf; nach dem Abschluss ist er für den Artikel erledigt. Gemessen wird seit
            # Runde 2 vor dem Merge der Beginn des Entwurfs (N-A1) – die Pause gehört deshalb VOR das Starten: Begann der
            # Entwurf in derselben Sekunde wie der Rückruf, zählt er als „vorher“ (gelegentlich rot, Runde 3).
            time.sleep(1.1)                          # gleiche Sekunde zählt als „vorher“
            r = starten(p1, art["RR-1"])
            assert r.status_code in (200, 201) and r.json["pruefung"]["artikel"]["rueckruf"] == "Schnapper klemmt", r.get_json()
            assert abschluss(p1, r.json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
            assert "erledigt – nach dem Rückruf geprüft" in lebenslauf(art["RR-1"])
    finally:
        post_zurueck(alt)
    print("Rückrufe: Lebenslauf und Prüfung bestanden.")


if __name__ == "__main__":
    test_rechte_und_eingaben()
    test_anlegen_nur_material_verwaltung()
    test_betroffene_und_hinweise()
    test_listen_je_bereich()
    test_review_lieferung4()
    test_mail_empfaenger()
    test_mail_im_hintergrund()
    test_demo_konto_keine_material_verwaltung()
    test_still_ohne_mailserver()
    test_still_beim_versand()
    test_sperre_und_zustand()
    test_nach_antrag()
    test_wieder_offen_nach_antrag()
    test_waehrend_entwurf()
    test_beenden_und_loeschen()
    test_lebenslauf_und_pruefung()
    print("Alle Tests der Rückrufe bestanden.")
