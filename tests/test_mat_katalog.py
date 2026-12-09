"""Katalog – Teil A: Kategorien und Produkte, Bemerkung (Beschreibung), Formulare und Dokumente am Produkt, Absätze im
Prüfpunkt, Bestandteil-Liste, Artikellänge an der Kategorie, Produkt am Artikel ändern, Prüfformulare im Katalogaustausch
und der Rückbau der Set-Funktion (app/material/services/katalog.py, stueckliste.py, katalog_export.py und importer.py für
Formulare, Bestandteile und Länge, routes_katalog.py, die Routen /api/material/kategorien…, /api/material/produkte…,
/api/material/dokumente…; Migrationen 20 → Ende und 25 → 26):
python tests/test_mat_katalog.py  oder  pytest tests/test_mat_katalog.py

Funktion „katalog“ des Plans „Tests der Materialablage nach Funktion umbauen“, Teil A. Bis Dezember 2026 standen diese
Prüfungen in test_material.py (Katalog, Formulare und Dokumente, Listen, Artikelnummer, Variante, Bilder, Katalog-Teile
der Review-Befunde), test_material_beschreibung.py, test_material_pruefpunkt_absatz.py, test_material_bestandteile.py,
test_material_laenge.py, test_material_produktwechsel.py, test_material_formular_transfer.py,
test_material_formular_sicherheit.py und test_material_set_rueckbau.py; die Herkunft steht an jedem Test. Was dort als
Quelltext von material.js, material.css, suche.js und global.js geprüft wurde, steht als Ablauf im Browser in
test_mat_bestand_browser.py (Abschnitt 6, „Katalog“); die Regeln, die der Quelltext selbst ist (kein Set-Rest,
Journalbeschriftungen in beiden Sprachen), in test_regeln_quelltext.py. Katalogaustausch (ZIP, Format 1/2),
Katalogimport im Hintergrund, Kategoriewechsel beim Import und das Petzl-Skript folgen als Teil B.

  1. Kategorien und Produkte: Rechte, Dubletten, Lebensdauer und Intervall, Suche und Seiten, sortierbare Listen,
     Artikelnummer je Hersteller, Variante, Produktbilder, Katalogänderungen ziehen Artikel nach.
  2. Bemerkung (Beschreibung) hinter dem Namen: Länge, Import, Bericht und Journal, Regel für den Namen, Darstellung in
     Listen, PDF und CSV, das Wort „Bemerkung“.
  3. Prüfformulare und Herstellerdokumente am Produkt; Absätze im Prüfpunkt.
  4. Bestandteil-Liste: Katalog, Katalogdatei, Kennung und Bezeichnung.
  5. Artikellänge an der Kategorie: Häkchen mit Vererbung, Katalogformat, CSV und Bestandsimport, Trennung.
  6. Produkt am Artikel ändern: Regeln und Folgen.
  7. Prüfformulare im Katalogaustausch (Format 3, alte Formate) und die Nachbesserung nach der Sicherheitsprüfung.
  8. Rückbau der Set-Funktion: Migration frisch und ab 20, 25 → 26 mit Altbestand, Trigger, Schnittstelle, Rechte.

Alle Namen, Hersteller, Nummern, Längen und Prüfpunkte hier sind Platzhalter und nur für den Test da."""
import csv
import hashlib
import io
import json
import os
import sqlite3
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

from mat_welt import (H, PDF, WURZEL, _flach, _heute, abgewiesen, abschluss, anmelden, beantragen,  # noqa: E402
                      bestaetigen, ablehnen, bis_schritt, endversion, festschreiben, formular_neu, gliederung, jpeg,
                      katalog_grund, mails_abfangen, mails_zurueck, make_app, neuer_artikel, neues_konto, ohne_post,
                      ordner, pdf_layout_seiten, pdf_seiten, pool_neu, produkt_anlegen, produkt_neu, protokoll_zeile,
                      pruef_formulare, schema_objekte, schema_unterschied, sql, starten, umgebung, zeilen,
                      zwei_gliederungen)
from mat_welt import antrag_post as post, roh as roh_verbindung  # noqa: E402
from mat_welt import (bestandsliste_csv as csv_bytes, bestandsimport_probelauf as probelauf,  # noqa: E402
                      bestandsimport_uebernehmen as uebernehmen, csv_lesen, katalog_export as exportieren,
                      katalog_import as importieren, katalogjson, nach_nr)

API = "/api/material"
ART = f"{API}/artikel"
REPO = WURZEL


def ok(r, code=200):
    assert r.status_code == code, (r.status_code, r.get_json(silent=True))
    return r.get_json()


def zugewiesen(c, pf, kategorien=(), produkte=()):
    """Die vollständige Zuweisung eines Formulars aus dem Pool – muss gelingen (mat_welt.zuweisen liefert die Antwort)."""
    r = c.put(f"{API}/formular-pool/{pf}/zuweisung", json={"kategorien": list(kategorien), "produkte": list(produkte)})
    assert r.status_code == 200, r.get_json()


# --- 1. Kategorien und Produkte -----------------------------------------------------------------------------------------

# Herkunft: test_material::test_katalog
def test_katalog():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        gliederung(k["adm"])          # Zugang zum Modul gibt seit Phase 2 erst eine Freigabe (hier: an der Gliederung)
        neu = {"category_id": ids["karabiner"], "manufacturer": "Andere AG", "model": "Delta", "material_kind": "metall_hardware",
               "interval_months": 12}
        # Nur die Material-Verwaltung (hier mit und ohne Plattform-Verwaltung) ändert den Katalog; alle anderen 403.
        for wer in ("wart", "fuehrung", "pruefer", "nutzer"):
            c = k[wer]
            assert c.post("/api/material/produkte", json=neu).status_code == 403, wer
            assert c.put(f"/api/material/produkte/{ids['gurt']}", json={"model": "x"}).status_code == 403, wer
            assert c.post("/api/material/kategorien", json={"name": "X"}).status_code == 403, wer
            assert c.put(f"/api/material/kategorien/{ids['gurte']}", json={"norm": "x"}).status_code == 403, wer
            assert c.delete(f"/api/material/kategorien/{ids['karabiner']}", headers=H).status_code == 403, wer
            assert c.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "x"}).status_code == 403, wer
            assert c.post(f"/api/material/produkte/{ids['gurt']}/dokumente", data={"kind": "datenblatt", "file": (io.BytesIO(PDF), "d.pdf")},
                          headers=H, content_type="multipart/form-data").status_code == 403, wer
            assert c.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "b.jpg")}, headers=H,
                          content_type="multipart/form-data").status_code == 403, wer
        r = k["katalog"].post("/api/material/produkte", json=neu)
        assert r.status_code == 201, r.get_json()
        # Lesen dürfen alle mit Zugang zum Modul, ohne Zugang niemand.
        assert k["fuehrung"].get("/api/material/produkte?q=Delta").json["gesamt"] == 1
        assert k["nutzer"].get("/api/material/produkte").status_code == 403

        # Dublette Hersteller + Modell + Artikelnummer – auch in anderer Schreibweise.
        for variante in ({"manufacturer": "Testwerk", "model": "Gurt Alpha", "article_no": "GA-100"},
                         {"manufacturer": "testwerk ", "model": "GURT-ALPHA", "article_no": "ga 100"}):
            r = k["adm"].post("/api/material/produkte", json=dict(variante, category_id=ids["gurte"], material_kind="textil",
                                                                   lifetime_years=10))
            assert r.status_code == 409 and "schon im Katalog" in r.json["error"], r.get_json()
        # „-“ als Artikelnummer zählt als keine: zweimal „ohne Nummer“ ist eine Dublette.
        assert k["adm"].post("/api/material/produkte", json=dict(neu, model="Ohne", article_no="-")).status_code == 201
        assert k["adm"].post("/api/material/produkte", json=dict(neu, model="ohne", article_no=".")).status_code == 409
        # Auch beim Ändern: Ein Produkt darf nicht zur Dublette eines anderen werden.
        r = k["adm"].put(f"/api/material/produkte/{ids['hms']}", json={"manufacturer": "Testwerk", "model": "Gurt Alpha",
                                                                       "article_no": "GA-100"})
        assert r.status_code == 409

        # Lebensdauer: Pflicht bei textil, verboten bei Metall, bei „sonstiges“ nur mit Herstellerangabe.
        textil = {"category_id": ids["gurte"], "manufacturer": "Testwerk", "model": "Gurt Gamma", "material_kind": "textil"}
        r = k["adm"].post("/api/material/produkte", json=textil)
        assert r.status_code == 400 and "Lebensdauer" in r.json["error"], r.get_json()
        r = k["adm"].post("/api/material/produkte", json=dict(neu, model="Epsilon", lifetime_years=10))
        assert r.status_code == 400 and "Metall" in r.json["error"], r.get_json()
        sonst = dict(neu, model="Helm Zeta", material_kind="sonstiges", lifetime_years=10)
        r = k["adm"].post("/api/material/produkte", json=sonst)
        assert r.status_code == 400 and "Herstellerangabe" in r.json["error"]
        r = k["adm"].post("/api/material/produkte", json=dict(sonst, lifetime_source="Gebrauchsanleitung, Abschnitt 8"))
        assert r.status_code == 201, r.get_json()
        # Auch nachträglich: Ein Metallprodukt bekommt keine Lebensdauer.
        assert k["adm"].put(f"/api/material/produkte/{ids['hms']}", json={"lifetime_years": 5}).status_code == 400
        # Ohne Intervall am Produkt und in der Kategorie gibt es kein Produkt.
        r = k["adm"].post("/api/material/produkte", json=dict(neu, model="Kein Intervall", interval_months=None))
        assert r.status_code == 400 and "Prüfintervall" in r.json["error"]
        # Lebensdauer an einer Kategorie nur bei textil.
        r = k["adm"].post("/api/material/kategorien", json={"name": "Seile", "default_lifetime_years": 10})
        assert r.status_code == 400

        # Katalogsuche serverseitig mit Seiten; „Gurt“ findet auch Teilwörter, die Kategorie filtert mit Unterkategorien.
        r = k["fuehrung"].get("/api/material/produkte?q=urt&pro_seite=1&seite=1")
        assert r.json["gesamt"] == 1 and len(r.json["produkte"]) == 1, r.get_json()
        r = k["fuehrung"].get(f"/api/material/produkte?kategorie={ids['psa']}&pro_seite=2&seite=2")
        assert r.json["gesamt"] == 5 and len(r.json["produkte"]) == 2 and r.json["seite"] == 2, r.get_json()
    print("Katalogtest bestanden.")


# Herkunft: test_material::test_listen_und_formular
def test_listen_und_formular():
    """Wünsche aus der Durchsicht von Lieferung 2: lange Prüfanweisungen, sortierbare Listen."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        adm, kp, w, p1 = k["adm"], k["katalog"], k["wart"], k["pruefer"]
        ids = katalog_grund(adm)
        pruef_formulare(kp, ids)
        # Ein Prüfpunkt darf eine ganze Prüfanweisung sein (bis 1000 Zeichen) – im Editor wie im Import.
        anweisung = "Kontrolle des Zustands der Verriegelungshülse (z. B. Deformierungen, Risse, Korrosion). " * 10
        assert 800 < len(anweisung.strip()) <= 1000
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "Lang", "punkte": [
            {"text": anweisung, "art": "yesno", "soll": "nein"}]})
        assert r.status_code == 201 and r.json["formular"]["punkte"][0]["text"] == anweisung.strip(), r.get_json()
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "Zu lang", "punkte": [
            {"text": "x" * 1001, "art": "yesno", "soll": "nein"}]})
        assert r.status_code == 400 and "1000" in r.json["error"], r.get_json()
        # Das Formular, das einem Produkt zugewiesen ist, nennt seine Heimat (die Leiste links markiert sie).
        spez = kp.get(f"/api/material/produkte/{ids['gurt']}").json["produkt"]["formular"]["id"]
        assert kp.get(f"/api/material/formulare/{spez}").json["formular"]["formular"]["heimat"]["id"] == ids["gurte"]

        # Katalog: sortierbar nach Hersteller, Intervall (auch geerbt), Bestand – auf dem Server, über alle Seiten.
        r = adm.post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Alpenwerk",
                                                     "model": "HMS Zeta", "material_kind": "metall_hardware", "interval_months": 6})
        assert r.status_code == 201, r.get_json()
        zeta = r.json["produkt"]["id"]
        def produkte(**a):
            r = kp.get("/api/material/produkte", query_string=dict(a, pro_seite=2))
            assert r.status_code == 200, r.get_json()
            return [x["id"] for x in r.json["produkte"]], r.json["gesamt"]
        assert produkte(sort="hersteller") == ([zeta, ids["gurt"]], 3)
        assert produkte(sort="hersteller", richtung="ab")[0][0] in (ids["gurt"], ids["hms"])
        assert produkte(sort="intervall", seite=1)[0][0] == zeta                   # 6 Monate vor 12
        assert produkte(sort="intervall", richtung="ab", seite=2)[0] == [zeta]      # absteigend: zuletzt
        gid, _ = gliederung(w)
        neuer_artikel(w, ids["hms"], gid, serial_no="H1")
        neuer_artikel(w, ids["hms"], gid, serial_no="H2")
        assert produkte(sort="bestand", richtung="ab")[0][0] == ids["hms"]
        for falsch in ({"sort": "passwort"}, {"sort": "hersteller", "richtung": "quer"}):
            assert kp.get("/api/material/produkte", query_string=falsch).status_code == 400

        # Artikellisten: Ordner, Fälligkeiten und Suche sortieren nach Spalte, Status nach Dringlichkeit.
        z = neuer_artikel(w, zeta, gid, serial_no="Z1")
        assert abschluss(p1, starten(p1, z["id"]).json["pruefung"]["id"], ergebnis="einsatzbereit").status_code == 200
        def ordner(**a):
            r = w.get(f"/api/material/ordner/{gid}", query_string=a)
            assert r.status_code == 200, r.get_json()
            return [x["serial_no"] for x in r.json["ordner"]["artikel"]]
        assert ordner(sort="hersteller") == ["Z1", "H1", "H2"]
        assert ordner(sort="serie", richtung="ab") == ["Z1", "H2", "H1"]
        assert ordner(sort="status")[-1] == "Z1"                                    # neu vor einsatzbereit
        assert ordner(sort="faellig")[:2] == ["H1", "H2"]                           # Eingangsprüfung zuerst
        r = w.get("/api/material/faellig", query_string={"status": "neu,einsatzbereit", "sort": "hersteller"})
        assert [x["serial_no"] for x in r.json["artikel"]] == ["Z1", "H1", "H2"], r.get_json()
        r = w.get("/api/material/suche", query_string={"q": "M-0", "sort": "serie", "richtung": "ab"})
        assert [x["serial_no"] for x in r.json["treffer"]] == ["Z1", "H2", "H1"], r.get_json()
        assert w.get(f"/api/material/ordner/{gid}", query_string={"sort": "ablage; DROP TABLE mat_item"}).status_code == 400

        # Den Namen eines Herstellerdokuments ändert die Material-Verwaltung nachträglich – nur den Namen.
        r = kp.post(f"/api/material/produkte/{ids['hms']}/dokumente", data={"kind": "gebrauchsanleitung", "title": "scan_0815",
                    "url": "https://example.org/anleitung.pdf"}, headers=H, content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        did = r.json["dokument_id"]
        assert w.put(f"/api/material/dokumente/{did}", json={"title": "x"}).status_code == 403
        assert kp.put(f"/api/material/dokumente/{did}", json={"title": "  "}).status_code == 400
        r = kp.put(f"/api/material/dokumente/{did}", json={"title": "Gebrauchsanleitung HMS Beta"})
        assert r.status_code == 200, r.get_json()
        dok = next(x for x in r.json["dokumente"] if x["id"] == did)
        assert dok["title"] == "Gebrauchsanleitung HMS Beta" and dok["url"] == "https://example.org/anleitung.pdf"
        eintrag = next(e for e in kp.get(f"/api/material/produkte/{ids['hms']}").json["produkt"]["journal"] if e["action"] == "umbenannt")
        assert eintrag["vorher"] == {"title": "scan_0815"} and eintrag["nachher"] == {"title": "Gebrauchsanleitung HMS Beta"}

        # Dokumente an einer Kategorie gelten für alle Produkte darin und in den Unterkategorien.
        kat_url = f"/api/material/kategorien/{ids['psa']}/dokumente"
        assert w.post(kat_url, json={"kind": "pflegehinweis", "url": "https://example.org/pflege.pdf"}).status_code == 403
        r = kp.post(kat_url, data={"kind": "pflegehinweis", "title": "Pflegehinweise PSA", "url": "https://example.org/pflege.pdf"},
                    headers=H, content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        kdid = r.json["dokument_id"]
        assert [d["title"] for d in kp.get(kat_url).json["dokumente"]] == ["Pflegehinweise PSA"]
        geerbt = kp.get(f"/api/material/produkte/{ids['hms']}").json["produkt"]["kategorie_dokumente"]   # HMS: Unterkategorie
        assert [(d["title"], d["herkunft"]["id"]) for d in geerbt] == [("Pflegehinweise PSA", ids["psa"])], geerbt
        h1 = next(x for x in w.get(f"/api/material/ordner/{gid}").json["ordner"]["artikel"] if x["serial_no"] == "H1")
        assert "Pflegehinweise PSA" in [d["title"] for d in w.get(f"/api/material/artikel/{h1['id']}").json["artikel"]["dokumente"]]
        # Umbenennen, neue Version, zurückziehen wie am Produkt; die Prüfung merkt sich, was am Prüftag galt.
        assert kp.put(f"/api/material/dokumente/{kdid}", json={"title": "Pflegehinweise PSA (Hersteller)"}).status_code == 200
        r = kp.post(f"/api/material/dokumente/{kdid}/version", data={"title": "Pflegehinweise PSA 2026", "url": "https://example.org/pflege2.pdf"},
                    headers=H, content_type="multipart/form-data")
        assert r.status_code == 201 and [d["title"] for d in r.json["dokumente"] if d["gilt"]] == ["Pflegehinweise PSA 2026"], r.get_json()
        pr = starten(p1, h1["id"]).json["pruefung"]
        assert abschluss(p1, pr["id"], ergebnis="einsatzbereit").status_code == 200
        doks = p1.get(f"/api/material/pruefungen/{pr['id']}").json["pruefung"]["dokumente"]
        assert any(d["title"] == "Pflegehinweise PSA 2026" and d["kategorie"] == "PSA gegen Absturz" for d in doks), doks
        # Eine leere Kategorie lässt sich samt ihren Dokumenten löschen; das Journal vermerkt es.
        leer_id = adm.post("/api/material/kategorien", json={"name": "Leer"}).json["kategorie"]["id"]
        r = kp.post(f"/api/material/kategorien/{leer_id}/dokumente", data={"kind": "sonstiges", "url": "https://example.org/x.pdf"},
                    headers=H, content_type="multipart/form-data")
        leer_dok = r.json["dokument_id"]
        assert kp.delete(f"/api/material/kategorien/{leer_id}", headers=H).status_code == 200
        with app.app_context():
            from app import db
            assert db.query("SELECT 1 FROM mat_product_document WHERE id = ?", (leer_dok,), one=True) is None
            assert db.query("SELECT 1 FROM mat_audit WHERE entity = 'document' AND entity_id = ? AND action = 'geloescht'",
                            (leer_dok,), one=True)
    print("Listen- und Formulartest bestanden.")


# Herkunft: test_material::test_artikelnummer_eindeutig
def test_artikelnummer_eindeutig():
    """Eine Artikelnummer gibt es je Hersteller nur einmal – Schreibweise egal, leer zählt nicht; bei einem anderen
    Hersteller ist sie ein anderes Produkt (Entscheidung vom 22.10.2026: Petzl und Rock Exotica vergeben beide P53
    und P54). Geprüft beim Anlegen, beim Ändern der Nummer oder des Herstellers, im Katalogimport und bei Meldungen;
    die Oberfläche fragt schon beim Tippen nach – mit dem Hersteller aus dem Formular."""
    from app.material.services import meldung
    alt = mails_abfangen(meldung, lambda an, betreff, inhalt: True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            ids = katalog_grund(k["adm"])
            gliederung(k["adm"])      # Zugang zum Modul gibt seit Phase 2 erst eine Freigabe (hier: an der Gliederung)
            kp = k["katalog"]

            def neu(**f):
                return kp.post("/api/material/produkte", json=dict({"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                                                   "model": "Karabiner X", "material_kind": "metall_hardware",
                                                                   "interval_months": 12}, **f))
            # Anlegen: dieselbe Nummer beim selben Hersteller (anders geschrieben, anderes Modell) wird abgewiesen …
            for nr in ("GA-100", "ga 100", "GA100"):
                r = neu(article_no=nr)
                assert r.status_code == 409 and "bei Testwerk schon vergeben" in r.json["error"] \
                    and "Gurt Alpha" in r.json["error"], r.get_json()
            # … bei einem anderen Hersteller (auch nur anders geschrieben zählt nicht: „Test-Werk“ ist Testwerk) nicht.
            assert neu(manufacturer="Test-Werk", article_no="GA-100").status_code == 409
            r = neu(manufacturer="Anderwerk", article_no="GA-100")
            assert r.status_code == 201, r.get_json()
            fremd = r.json["produkt"]["id"]
            # Ohne Artikelnummer (auch „-“ oder „/“) beliebig oft.
            for i, nr in enumerate(("", "-", "", "/")):
                assert neu(model=f"Ohne Nummer {i}", article_no=nr).status_code == 201, nr
            r = neu(article_no="AX-1")
            assert r.status_code == 201
            ax = r.json["produkt"]["id"]
            # Ändern: auf eine beim Hersteller vergebene Nummer nicht; die eigene (anders geschrieben) behalten schon.
            r = kp.put(f"/api/material/produkte/{ax}", json={"article_no": "HB 7"})
            assert r.status_code == 409 and "HMS Beta" in r.json["error"], r.get_json()
            assert kp.put(f"/api/material/produkte/{ax}", json={"article_no": "ax1", "description": "neu"}).status_code == 200
            # Auch der Hersteller zählt: Das Anderwerk-Produkt mit GA-100 darf nicht zu Testwerk werden …
            r = kp.put(f"/api/material/produkte/{fremd}", json={"manufacturer": "Testwerk"})
            assert r.status_code == 409 and "Gurt Alpha" in r.json["error"], r.get_json()
            # … zu einem dritten Hersteller schon; und die Nummer des anderen Herstellers ist für Anderwerk frei.
            assert kp.put(f"/api/material/produkte/{fremd}", json={"manufacturer": "Drittwerk"}).status_code == 200
            assert kp.put(f"/api/material/produkte/{fremd}", json={"article_no": "HB-7"}).status_code == 200
            # Eine Dopplung aus der Zeit vor der Regel blockiert andere Änderungen nicht – nur eine neue vergebene Nummer.
            with app.app_context():
                from app import db
                from app.material.services import katalog as kat
                ts = "2026-01-01T00:00:00+00:00"
                db.execute("INSERT INTO mat_product (category_id, manufacturer, model, article_no, dedupe_key, material_kind, "
                           "interval_months, created_at, updated_at) VALUES (?, 'Testwerk', 'Altmodell', 'GA-100', ?, "
                           "'metall_hardware', 12, ?, ?)", (ids["karabiner"], kat.dedupe_key("Testwerk", "Altmodell", "GA-100"), ts, ts))
                altid = db.query("SELECT id FROM mat_product WHERE model = 'Altmodell'", one=True)["id"]
            assert kp.put(f"/api/material/produkte/{altid}", json={"description": "geändert"}).status_code == 200
            assert kp.put(f"/api/material/produkte/{altid}", json={"article_no": "AX-1"}).status_code == 409
            # Hinweis beim Tippen: wem die Nummer bei diesem Hersteller gehört (ohne das gerade bearbeitete Produkt);
            # ohne Hersteller oder bei einem anderen kein Treffer.
            r = kp.get("/api/material/produkte/artikelnummer?nr=ga%20100&hersteller=test-werk")
            assert r.status_code == 200 and r.json["produkt"]["name"] == "Testwerk Gurt Alpha", r.get_json()
            # Der Name mit der Beschreibung als Zusatz, ohne Strich (Nachbesserungen vom 18.10.2026).
            assert kp.get(f"/api/material/produkte/artikelnummer?nr=GA-100&hersteller=Testwerk&ausser={ids['gurt']}").json["produkt"]["name"] \
                == "Testwerk Altmodell geändert"
            for q in ("nr=-&hersteller=Testwerk", "nr=ZZ-9&hersteller=Testwerk", "nr=&hersteller=Testwerk", "nr=GA-100",
                      "nr=GA-100&hersteller=Anderwerk"):
                assert kp.get(f"/api/material/produkte/artikelnummer?{q}").json["produkt"] is None, q
            assert k["wart"].get("/api/material/produkte/artikelnummer?nr=GA-100&hersteller=Testwerk").status_code == 200
            assert k["nutzer"].get("/api/material/produkte/artikelnummer?nr=GA-100&hersteller=Testwerk").status_code == 403
            # Meldungen: Gehört die Nummer bei diesem Hersteller schon einem Produkt, gibt es nichts zu melden –
            # bei einem anderen Hersteller ist es ein anderes Produkt.
            r = k["wart"].post("/api/material/meldungen", headers=H, json={"manufacturer": "Testwerk", "model": "Irgendwas",
                                                                          "article_no": "hb-7"})
            assert r.status_code == 409 and "HMS Beta" in r.json["error"], r.get_json()
            r = k["wart"].post("/api/material/meldungen", headers=H, json={"manufacturer": "Fremdwerk", "model": "Irgendwas",
                                                                          "article_no": "hb-7"})
            assert r.status_code == 201, r.get_json()
            mid = r.json["meldung"]["id"]
            # Als Treffer („steht inzwischen im Katalog“) zählt nur das Produkt desselben Herstellers mit der Nummer –
            # nicht Testwerk HMS Beta oder das Drittwerk-Produkt, die sie auch tragen.
            assert kp.get(f"/api/material/meldungen/{mid}").json["meldung"]["treffer"] is None
            r = neu(manufacturer="Fremdwerk", model="Irgendwas Neu", article_no="HB-7")
            assert r.status_code == 201, r.get_json()
            assert kp.get(f"/api/material/meldungen/{mid}").json["meldung"]["treffer"]["id"] == r.json["produkt"]["id"]
            # Katalogimport: dieselbe Regel, mit Fehlerzeile – und nichts gespeichert; bei einem anderen Hersteller
            # geht die Nummer durch (Format 2 wie Format 1).
            with app.app_context():
                from app.material.services import importer
                zeile = {"kategorie": ["PSA gegen Absturz", "Karabiner"], "hersteller": "Testwerk", "modell": "Kopie",
                         "artikelnummer": "GA 100", "materialart": "metall_hardware", "intervall_monate": 12}
                bericht = importer.importieren({"format": "stroemis-material-katalog", "version": 1, "produkte": [zeile]})
                assert not bericht["gespeichert"] and any("schon vergeben" in f for f in bericht["fehler"]), bericht
                bericht = importer.importieren({"format": "stroemis-material-katalog", "version": 2,
                                                "kategorien": [{"uid": "c" * 32, "name": "Importkategorie"}],
                                                "produkte": [dict(zeile, uid="d" * 32, kategorie=["Importkategorie"],
                                                                  hersteller="Importwerk")]})
                assert bericht["gespeichert"] and not bericht["fehler"], bericht
                assert [p["manufacturer"] for p in kat.produkte_mit_artikelnummer("ga100")] == ["Testwerk", "Testwerk", "Importwerk"]
    finally:
        mails_zurueck(alt)
    print("Artikelnummerntest bestanden.")


# Herkunft: test_material::test_produkt_variante
def test_produkt_variante():
    """Ein Produkt als neue Variante kopieren: Stammdaten ja, eine eigene Artikelnummer Pflicht, Dokumente nach
    Wahl (nur aktuelle, Dateien kopiert), Produktbild und spezifische Formulare nie."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)                 # u. a. ein spezifisches Formular für den Gurt Alpha
        kp, gurt = k["katalog"], ids["gurt"]
        assert kp.post(f"/api/material/produkte/{gurt}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H).status_code == 200
        dok = f"/api/material/produkte/{gurt}/dokumente"
        r = kp.post(dok, headers=H, data={"kind": "gebrauchsanleitung", "title": "Anleitung", "valid_from": "2026-01-01",
                                          "file": (io.BytesIO(PDF), "anleitung.pdf")})
        alt_v1 = r.json["dokument_id"]
        r = kp.post(f"/api/material/dokumente/{alt_v1}/version", headers=H, data={"title": "Anleitung", "version": "2026",
                                                                                 "valid_from": "2026-02-01",
                                                                                 "file": (io.BytesIO(PDF + b"%v2"), "anleitung2.pdf")})
        assert r.status_code == 201, r.get_json()
        v2 = r.json["dokument_id"]
        link = kp.post(dok, headers=H, json={"kind": "datenblatt", "title": "Datenblatt", "url": "https://example.org/gurt"}).json["dokument_id"]
        weg = kp.post(dok, headers=H, json={"kind": "sonstiges", "title": "Alt", "url": "https://example.org/alt"}).json["dokument_id"]
        assert kp.post(f"/api/material/dokumente/{weg}/zurueckziehen", headers=H, json={}).status_code == 200
        quelle = kp.get(f"/api/material/produkte/{gurt}").json["produkt"]
        stamm = {f: quelle[f] for f in ("category_id", "manufacturer", "model", "norm", "material_kind", "interval_months",
                                        "lifetime_years", "lifetime_source", "description")}
        url = f"/api/material/produkte/{gurt}/variante"
        assert k["wart"].post(url, json=dict(stamm, article_no="GA-200"), headers=H).status_code == 403
        r = kp.post(url, json=dict(stamm, article_no=" - "), headers=H)
        assert r.status_code == 400 and "eigene Artikelnummer" in r.json["error"], r.get_json()
        r = kp.post(url, json=dict(stamm, article_no="ga 100"), headers=H)            # die alte Nummer: dasselbe Produkt
        assert r.status_code == 409 and "Gurt Alpha" in r.json["error"], r.get_json()
        r = kp.post(url, json=dict(stamm, model="Gurt Alpha L", article_no="HB-7"), headers=H)   # vergeben an HMS Beta
        assert r.status_code == 409 and "schon vergeben" in r.json["error"], r.get_json()
        # Bei einem anderen Hersteller ist dieselbe Nummer frei (seit dem 22.10.2026 nur je Hersteller eindeutig).
        r = kp.post(url, json=dict(stamm, manufacturer="Fremdwerk", article_no="HB-7"), headers=H)
        assert r.status_code == 201 and r.json["produkt"]["manufacturer"] == "Fremdwerk", r.get_json()
        for falsch in ([alt_v1], [weg], [999999], ["x"]):
            r = kp.post(url, json=dict(stamm, article_no="GA-200", dokumente=falsch), headers=H)
            assert r.status_code == 400, (falsch, r.get_json())
        orig = os.path.join(app.config["MEDIA_DIR"], "material", "dok")
        vorher = set(os.listdir(orig))
        r = kp.post(url, json=dict(stamm, article_no="GA-200", model="Gurt Alpha L", dokumente=[v2, link]), headers=H)
        assert r.status_code == 201, r.get_json()
        neu = r.json["produkt"]
        assert neu["article_no"] == "GA-200" and neu["model"] == "Gurt Alpha L" and neu["lifetime_years"] == quelle["lifetime_years"]
        assert neu["bild"] is None, neu["bild"]
        docs = {d["title"]: d for d in neu["dokumente"]}
        assert set(docs) == {"Anleitung", "Datenblatt"} and docs["Anleitung"]["version"] == "2026", docs
        alt_v2 = next(d for d in quelle["dokumente"] if d["id"] == v2)
        # Seit Schritt 18 nennt die Variante dieselbe Datei (eine je Inhalt) – bis dahin wurde sie kopiert.
        assert docs["Anleitung"]["sha256"] == alt_v2["sha256"] and docs["Anleitung"]["datei"] == alt_v2["datei"]
        assert docs["Datenblatt"]["url"] == "https://example.org/gurt" and not docs["Datenblatt"]["datei"]
        assert set(os.listdir(orig)) == vorher                                 # keine Kopie, der Link ohnehin nicht
        # Eine Zuweisung kommt nicht mit (Formular-Pool): Für die Variante gilt der Standard der Kategorie.
        f = kp.get(f"/api/material/produkte/{neu['id']}").json["produkt"]["formular"]
        assert f is None or f["art"] == "standard", f
        journal = kp.get(f"/api/material/produkte/{neu['id']}").json["produkt"]["journal"]
        assert any(e["action"] == "variante" and e["nachher"]["von"] == gurt for e in journal), journal
        # Ohne Dokumente geht es auch; und das Löschen der Variante lässt die gemeinsame Datei beim Original.
        r = kp.post(url, json=dict(stamm, article_no="GA-300", model="Gurt Alpha XL"), headers=H)
        assert r.status_code == 201 and r.json["produkt"]["dokumente"] == [], r.get_json()
        assert kp.delete(f"/api/material/produkte/{neu['id']}", headers=H).status_code == 200
        assert set(os.listdir(orig)) == vorher
        assert kp.get(alt_v2["datei"]).status_code == 200
        assert kp.get(f"/api/material/produkte/{gurt}").json["produkt"]["bild"]
    print("Variantentest bestanden.")


# Herkunft: test_material::test_durchsichtige_bilder
def test_durchsichtige_bilder():
    """Produktbilder mit durchsichtigem Hintergrund (freigestellte PNGs) stehen auf Weiß, nicht auf Schwarz – neu
    hochgeladene sofort, schon vorhandene nach der einmaligen Reparatur beim Start."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        frei = Image.new("RGBA", (600, 400), (0, 0, 0, 0))
        from PIL import ImageDraw
        ImageDraw.Draw(frei).ellipse([150, 80, 450, 320], fill=(220, 120, 20, 255))
        for modus in ("RGBA", "P", "LA"):
            buf = io.BytesIO()
            (frei if modus == "RGBA" else frei.convert(modus)).save(buf, "PNG", **({"transparency": 0} if modus == "P" else {}))
            buf.seek(0)
            r = k["katalog"].post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (buf, "frei.png")}, headers=H,
                                  content_type="multipart/form-data")
            assert r.status_code == 200, r.get_json()
            p = r.json["produkt"]
            for url in (p["bild"], p["vorschau"]):
                bild = Image.open(io.BytesIO(k["katalog"].get(url).data)).convert("RGB")
                assert min(bild.getpixel((1, 1))) > 240, (modus, url, bild.getpixel((1, 1)))
        # Ein Bild aus der Zeit davor (Vorschau schwarz) wird beim nächsten Start aus dem Original neu erzeugt.
        medien = os.path.join(tmp, "media", "material")
        key = os.path.splitext(p["original"].rsplit("/", 1)[1])[0]
        for art in ("web", "thumb"):
            Image.new("RGB", (60, 40), (0, 0, 0)).save(os.path.join(medien, art, key + ".jpg"), "JPEG")
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        conn.execute("DELETE FROM mat_meta WHERE schluessel = 'bilder_weiss'")
        conn.commit()
        conn.close()
        make_app(tmp)
        for art in ("web", "thumb"):
            bild = Image.open(os.path.join(medien, art, key + ".jpg")).convert("RGB")
            assert bild.size != (60, 40) and min(bild.getpixel((1, 1))) > 240, (art, bild.size, bild.getpixel((1, 1)))
    print("Bildtest (durchsichtiger Hintergrund) bestanden.")


# Herkunft: test_material::test_review_befunde – die Katalog-Teile (Befunde 2, 3, 4–6, 10 und 7 der Durchsicht von
# Lieferung 1); die übrigen Befunde stehen in test_mat_bestand.py, test_mat_pruefung.py und (Lebensende) noch dort.
def test_review_befunde_katalog():
    """Eine kürzere Vorgabe im Katalog zieht die Fälligkeit nach; die Lebensdauer am Produkt ändern zieht das Lebensende
    nach – ein vorgezogenes bleibt, ein ausgesonderter Artikel bleibt, wie er ist; eine Kategorie verliert ihr Intervall
    nicht, solange Produkte davon erben (Umhängen geht); jede Dokumentversion hat höchstens einen Nachfolger, auch direkt
    in der Datenbank; der Import vereinheitlicht Namen wie beim Speichern – der zweite Lauf findet alles wieder."""
    from app.material.services.interval import plus_monate
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, adm, kp = k["wart"], k["adm"], k["katalog"]
        gid, system = gliederung(w)
        heute = _heute()
        # 2. … auch eine kürzere Vorgabe im Katalog (Produktintervall).
        d = w.post("/api/material/artikel", json={"product_id": ids["hms"], "folder_id": gid}).json["artikel"]
        assert k["katalog"].put(f"/api/material/produkte/{ids['hms']}", json={"interval_months": 6}).status_code == 200
        assert w.get(f"/api/material/artikel/{d['id']}").json["artikel"]["next_due_on"] == plus_monate(heute, 6).isoformat()

        # 3. Eine Kategorie verliert ihr Intervall nicht, solange Produkte davon erben.
        r = adm.put(f"/api/material/kategorien/{ids['gurte']}", json={"default_interval_months": None})
        assert r.status_code == 409 and "Gurt Alpha" in r.json["error"], r.get_json()
        assert adm.put(f"/api/material/kategorien/{ids['gurte']}", json={"parent_id": None}).status_code == 200  # Umhängen geht

        # 4. + 5. Lebensende: vorgezogen bleibt vorgezogen – Korrekturen an der Lebensdauer hin und zurück ändern nichts.
        g = w.post("/api/material/artikel", json={"product_id": ids["gurt"], "folder_id": gid, "manufactured_on": "2020-03"}).json["artikel"]
        assert w.put(f"/api/material/artikel/{g['id']}", json={"retire_by": "2029-01-01"}).json["artikel"]["retire_by"] == "2029-01-01"
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"lifetime_years": 8}).status_code == 200
        assert w.get(f"/api/material/artikel/{g['id']}").json["artikel"]["retire_by"] == "2028-03-01"
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"lifetime_years": 10}).status_code == 200
        a2 = w.get(f"/api/material/artikel/{g['id']}").json["artikel"]
        assert a2["retire_by"] == "2029-01-01" and a2["lebensdauer"]["vorgezogen"], a2["lebensdauer"]

        # 6. Ausgesonderte Artikel bleiben, wie sie sind – auch wenn sich die Lebensdauer am Produkt ändert.
        with app.app_context():
            from app import db
            db.execute("UPDATE mat_item SET lock_state = 'ausgesondert', folder_id = ? WHERE id = ?", (system["ausgesondert"], g["id"]))
        assert kp.put(f"/api/material/produkte/{ids['gurt']}", json={"lifetime_years": 12}).status_code == 200
        assert w.get(f"/api/material/artikel/{g['id']}").json["artikel"]["retire_by"] == "2029-01-01"

        # 10. Jede Dokumentversion hat höchstens einen Nachfolger – auch direkt in der Datenbank.
        r = kp.post(f"/api/material/produkte/{ids['hms']}/dokumente", json={"kind": "datenblatt", "title": "D", "url": "https://x.example/d"})
        doc = r.json["dokument_id"]
        assert kp.post(f"/api/material/dokumente/{doc}/version", json={"url": "https://x.example/d2"}).status_code == 201
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            abgewiesen(conn, "INSERT INTO mat_product_document (product_id, kind, title, url, valid_from, replaces_id, "
                             "uploaded_at) VALUES (?, 'datenblatt', 'Zweiter', 'https://x.example/d3', '2026-01-01', ?, 'x')",
                       (ids["hms"], doc))
        finally:
            conn.close()

    # 7. Import: Namen werden vereinheitlicht wie beim Speichern – der zweite Lauf findet alles wieder.
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        datei = os.path.join(tmp, "k.json")
        daten = {"format": "stroemis-material-katalog", "version": 1,
                 "kategorien": [{"name": "PSA  gegen   Absturz", "unterkategorien": [{"name": "Gurte", "materialart": "textil", "intervall_monate": 12}]}],
                 "produkte": [{"kategorie": ["PSA gegen  Absturz", " Gurte"], "hersteller": "X", "modell": "Y", "materialart": "textil",
                               "lebensdauer_jahre": 10}],
                 "formulare": [{"kategorie": "PSA gegen Absturz / Gurte", "titel": "Doppelt  Leer", "punkte": [{"text": "P", "art": "yesno", "soll": "ja"}]}]}
        with open(datei, "w", encoding="utf-8") as fh:
            json.dump(daten, fh)
        runner = app.test_cli_runner()
        r1 = runner.invoke(args=["material", "import-catalog", datei])
        assert r1.exit_code == 0, r1.output
        r2 = runner.invoke(args=["material", "import-catalog", datei])
        assert r2.exit_code == 0 and "Kategorien  neu 0" in r2.output and "Formulare   neu 0, unveraendert 1" in r2.output, r2.output
    print("Review-Befunde (Katalog) bestanden.")


# --- 2. Bemerkung (Beschreibung) hinter dem Namen -----------------------------------------------------------------------

# Eine ältere Bemerkung von vor der Grenze: lang und mehrzeilig – ein Platzhalter.
LANG = ("Platzhalter für eine ältere, lange Beschreibung aus der Zeit vor der Grenze von achtzig Zeichen, mit "
        "mehreren Sätzen.\nZweite Zeile des Platzhalters.")


FELDER = ("category_id", "manufacturer", "model", "article_no", "norm", "material_kind", "interval_months",
          "lifetime_years", "lifetime_source", "description")


def _db(app, sql, args=(), one=True):
    with app.app_context():
        from app import db
        return db.query(sql, args, one=one)


# Herkunft: test_material_beschreibung::test_laenge_beim_speichern
def test_laenge_beim_speichern():
    """Anlegen, Bearbeiten, Variante und Produkt aus einer Meldung: höchstens 80 Zeichen, eine Zeile. Eine ältere,
    lange Beschreibung bleibt bei einer Änderung, die sie nicht nennt; schickt der Dialog sie unverändert mit, ist das
    ein Fehler (der Dialog sagt vorher „Bitte kürzen“) – gespeichert wird nichts davon."""
    from app.material.services import meldung
    alt = mails_abfangen(meldung, lambda an, betreff, inhalt: True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            app, k = umgebung(tmp)
            ids = katalog_grund(k["adm"])
            kp = k["katalog"]
            basis = {"category_id": ids["karabiner"], "manufacturer": "Testwerk", "material_kind": "metall_hardware",
                     "interval_months": 12}
            zahl = _db(app, "SELECT COUNT(*) AS n FROM mat_product")["n"]
            r = kp.post("/api/material/produkte", json=dict(basis, model="Karabiner Zeta", article_no="KZ-1",
                                                            description="x" * 81))
            assert r.status_code == 400, r.get_json()
            assert "kurzer Zusatz" in r.json["error"] and "höchstens 80 Zeichen, hier sind es 81" in r.json["error"], r.json
            assert r.json["error"].startswith("Die Bemerkung ist ein kurzer Zusatz") and "Beschreibung" not in r.json["error"]
            assert _db(app, "SELECT COUNT(*) AS n FROM mat_product")["n"] == zahl
            # Genau 80 gehen; Zeilenumbrüche und doppelter Leerraum werden zu einem Leerzeichen (das Feld ist einzeilig).
            r = kp.post("/api/material/produkte", json=dict(basis, model="Karabiner Zeta", article_no="KZ-1",
                                                            description="y" * 80))
            assert r.status_code == 201 and r.json["produkt"]["description"] == "y" * 80, r.get_json()
            r = kp.post("/api/material/produkte", json=dict(basis, model="Karabiner Eta", article_no="KE-1",
                                                            description="  Screwlock\n\t Alu  "))
            assert r.status_code == 201 and r.json["produkt"]["description"] == "Screwlock Alu", r.get_json()
            pid = r.json["produkt"]["id"]
            url = f"/api/material/produkte/{pid}"

            # Eine ältere, lange Beschreibung (von vor der Grenze – hier direkt in die Datenbank geschrieben).
            with app.app_context():
                from app import db
                db.execute("UPDATE mat_product SET description = ? WHERE id = ?", (LANG, pid))
            # Eine Änderung, die sie nicht nennt, lässt sie stehen.
            r = kp.put(url, json={"interval_months": 6})
            assert r.status_code == 200 and r.json["produkt"]["description"] == LANG, r.get_json()
            # Der Dialog schickt alle Felder – mit der unveränderten alten Beschreibung ist das ein Fehler, nichts
            # geändert (auch das Intervall nicht).
            p = kp.get(url).json["produkt"]
            dialog = {f: p[f] for f in FELDER}
            dialog["interval_months"] = 3
            r = kp.put(url, json=dialog)
            assert r.status_code == 400 and f"hier sind es {len(' '.join(LANG.split()))}" in r.json["error"], r.get_json()
            p = kp.get(url).json["produkt"]
            assert p["description"] == LANG and p["interval_months"] == 6, p
            # Gekürzt geht es.
            dialog["description"] = "Screwlock"
            r = kp.put(url, json=dialog)
            assert r.status_code == 200, r.get_json()
            assert r.json["produkt"]["description"] == "Screwlock" and r.json["produkt"]["interval_months"] == 3

            # Variante: dieselbe Grenze.
            r = kp.post(f"{url}/variante", json=dict(dialog, article_no="KE-2", description="z" * 81))
            assert r.status_code == 400 and "höchstens 80" in r.json["error"], r.get_json()
            r = kp.post(f"{url}/variante", json=dict(dialog, article_no="KE-2", description="Twistlock"))
            assert r.status_code == 201 and r.json["produkt"]["description"] == "Twistlock", r.get_json()

            # Produkt aus einer Meldung: ebenso – die Meldung bleibt offen, bis es klappt.
            gliederung(k["wart"])            # melden darf, wer irgendwo verwaltet
            r = k["wart"].post("/api/material/meldungen", json={"manufacturer": "Meldewerk", "model": "Karabiner Theta"},
                               headers=H)
            assert r.status_code == 201, r.get_json()
            mid = r.json["meldung"]["id"]
            d = dict(basis, manufacturer="Meldewerk", model="Karabiner Theta", description="w" * 81)
            r = kp.post(f"/api/material/meldungen/{mid}/produkt", json=d)
            assert r.status_code == 400 and "höchstens 80" in r.json["error"], r.get_json()
            assert kp.get(f"/api/material/meldungen/{mid}").json["meldung"]["status"] == "offen"
            d["description"] = "Ball-Lock"
            r = kp.post(f"/api/material/meldungen/{mid}/produkt", json=d)
            assert r.status_code == 201 and r.json["produkt"]["description"] == "Ball-Lock", r.get_json()
    finally:
        mails_zurueck(alt)
    print("Länge beim Speichern bestanden.")


# Herkunft: test_material_beschreibung::test_import_lange_beschreibung
def test_import_lange_beschreibung():
    """Der Katalogimport scheitert nicht an einer langen, mehrzeiligen Beschreibung: Er übernimmt sie unverändert und
    sagt es im Bericht (ein Hinweis, kein Fehler); ein zweiter Lauf ändert nichts und meldet nichts. Der Austausch
    dev → Produktion (Katalog-Export als ZIP, Probelauf und Import in eine zweite Instanz) trägt sie ebenso unverändert."""
    katalog = {"format": "stroemis-material-katalog", "version": 1,
               "kategorien": [{"name": "Testkategorie", "materialart": "metall_hardware", "intervall_monate": 12}],
               "produkte": [{"kategorie": ["Testkategorie"], "hersteller": "Testwerk", "modell": "Karabiner Lang",
                             "artikelnummer": "KL-1", "materialart": "metall_hardware", "beschreibung": LANG},
                            {"kategorie": ["Testkategorie"], "hersteller": "Testwerk", "modell": "Karabiner Kurz",
                             "artikelnummer": "KK-1", "materialart": "metall_hardware", "beschreibung": "Screwlock"}]}
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app = make_app(tmp_a)
        c = anmelden(app, "admin@example.org", "geheim123")
        ber = importieren(c, json.dumps(katalog).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"] and ber["produkte"]["neu"] == 2, ber
        lang = [h for h in ber["hinweise"] if "Bemerkung" in h]
        assert len(lang) == 1 and "Karabiner Lang" in lang[0] and f"{len(LANG)} Zeichen" in lang[0], ber["hinweise"]
        assert _db(app, "SELECT description FROM mat_product WHERE model = 'Karabiner Lang'")["description"] == LANG
        # Wiederholt: unverändert, kein Hinweis.
        ber = importieren(c, json.dumps(katalog).encode(), False, "katalog.json")
        assert ber["produkte"] == {"neu": 0, "geaendert": 0, "unveraendert": 2}, ber
        assert not [h for h in ber["hinweise"] if "Bemerkung" in h], ber["hinweise"]

        # Austausch in eine zweite Instanz (Format 3 seit Schritt 38): erst der Probelauf, dann der echte Lauf.
        roh = exportieren(c)
        app_b = make_app(tmp_b)
        c_b = anmelden(app_b, "admin@example.org", "geheim123")
        ber = importieren(c_b, roh, True)
        assert not ber["fehler"] and not ber["gespeichert"] and ber["produkte"]["neu"] == 2, ber
        ber = importieren(c_b, roh, False)
        assert ber["gespeichert"] and not ber["fehler"] and ber["version"] == 3, ber
        assert any("Karabiner Lang" in h for h in ber["hinweise"]), ber["hinweise"]
        zeilen = {r["model"]: r["description"] for r in _db(app_b, "SELECT model, description FROM mat_product",
                                                            one=False)}
        assert zeilen == {"Karabiner Lang": LANG, "Karabiner Kurz": "Screwlock"}, zeilen
        # Zurück nach A: nichts zu tun.
        ber = importieren(c, exportieren(c_b), False)
        assert ber["produkte"]["geaendert"] == 0 and not ber["fehler"], ber
    print("Import mit langer Beschreibung bestanden.")


# Herkunft: test_material_beschreibung::test_bericht_und_journal_mit_zusatz
def test_bericht_und_journal_mit_zusatz():
    """Prüfung der Nachbesserung: Importbericht und Journal nennen ein Produkt wie überall „Hersteller Modell
    Beschreibung“ (ohne Strich) – zwei Varianten, die nur die Beschreibung trennt, sind im Bericht zu unterscheiden: neu
    (auch im Probelauf), geändert, als Ziel eines Formulars und in der Meldung „kein Prüfintervall mehr“; der
    Journaleintrag „als Variante angelegt“ nennt die Quelle mit ihrem Zusatz. Vorher stand zweimal „Produkt „Testwerk D
    Test“: neu“ da."""
    def katalog(zweite="Twistlock", intervall=12):
        return json.dumps({
            "format": "stroemis-material-katalog", "version": 1,
            "kategorien": [{"name": "Testkategorie", "materialart": "metall_hardware", "intervall_monate": intervall}],
            "produkte": [{"kategorie": ["Testkategorie"], "hersteller": "Testwerk", "modell": "D Test",
                          "artikelnummer": f"DT-{i}", "materialart": "metall_hardware", "beschreibung": b}
                         for i, b in ((1, "Screwlock"), (2, zweite))],
            "formulare": [{"produkt": {"hersteller": "Testwerk", "modell": "D Test", "artikelnummer": "DT-1"},
                           "titel": "Testformular", "punkte": [{"gruppe": "Testgruppe", "text": "Testpunkt (Platzhalter)",
                                                                "art": "yesno", "soll": "ja", "kritisch": True}]}],
        }).encode()

    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        for trocken in (True, False):
            ber = importieren(c, katalog(), trocken, "katalog.json")
            assert not ber["fehler"] and ber["produkte"]["neu"] == 2, ber
            z = ber["aenderungen"]
            assert "Produkt „Testwerk D Test Screwlock“: neu" in z, z
            assert "Produkt „Testwerk D Test Twistlock“: neu" in z, z
            assert any(a.startswith("Formular „Testformular“ (Produkt „Testwerk D Test Screwlock“)") for a in z), z
            assert not [a for a in z if "|" in a], z
        ber = importieren(c, katalog(zweite="Ball-Lock"), False, "katalog.json")
        assert ber["produkte"]["geaendert"] == 1, ber
        assert [a for a in ber["aenderungen"] if a.startswith("Produkt „Testwerk D Test Ball-Lock“: geändert")], ber
        ber = importieren(c, katalog(zweite="Ball-Lock", intervall=None), True, "katalog.json")
        fehler = ber["fehler"]                             # Fehlerorte und die Meldung an der Kategorie
        assert fehler[0].startswith("produkte[0] (Testwerk D Test Screwlock): "), fehler
        assert fehler[1].startswith("produkte[1] (Testwerk D Test Ball-Lock): "), fehler
        assert ("kategorien[0] (Testkategorie): Danach hätten diese Produkte kein Prüfintervall mehr: Testwerk D Test "
                "Screwlock, Testwerk D Test Ball-Lock.") in fehler[2], fehler
        # Eine Variante über die Oberfläche: Der Journaleintrag nennt die Quelle mit ihrem Zusatz.
        pid = _db(app, "SELECT id FROM mat_product WHERE article_no = 'DT-1'")["id"]
        quelle = c.get(f"/api/material/produkte/{pid}").json["produkt"]
        stamm = {f: quelle[f] for f in FELDER}
        r = c.post(f"/api/material/produkte/{quelle['id']}/variante", headers=H,
                   json=dict(stamm, article_no="DT-3", description="Triact-Lock"))
        assert r.status_code == 201, r.get_json()
        journal = c.get(f"/api/material/produkte/{r.json['produkt']['id']}").json["produkt"]["journal"]
        eintrag = [e for e in journal if e["action"] == "variante"]
        assert len(eintrag) == 1 and eintrag[0]["nachher"]["name"] == "Testwerk D Test Screwlock", journal
    print("Bericht und Journal mit Zusatz bestanden.")


# Herkunft: test_material_beschreibung::test_regel_produktname
def test_regel_produktname():
    """Die Regel für den Namen (katalog.modell_teile, zusatz, produkt_teile, produktname – dieselbe wie modellTeile und
    produktZusatz in material.js): ohne Beschreibung nur der Name; als Text „Modell Beschreibung“ ohne Strich, getrennt
    (produkt_teile) für die graue Ausgabe; ein Zusatz von Hand im Modellnamen („D Test | Screwlock“) gilt als Zusatz –
    angezeigt ohne Strich wie eine Beschreibung, nicht doppelt, mit einer anderen Beschreibung durch Komma getrennt;
    Leerraum und Zeilenumbrüche werden ein Leerzeichen; eine ältere, lange Beschreibung endet in einer Zeile nach
    höchstens 80 Zeichen am Wortende mit „…“."""
    from app.material.services import katalog
    assert katalog.BESCHREIBUNG_MAX == 80

    def p(modell, beschreibung):
        return {"manufacturer": "Testwerk", "model": modell, "description": beschreibung}

    def name(modell, beschreibung):
        return katalog.produktname(p(modell, beschreibung))

    assert name("D Test", "") == name("D Test", None) == "Testwerk D Test"
    assert name("D Test", "Screwlock") == "Testwerk D Test Screwlock"
    assert katalog.produkt_teile(p("D Test", "Screwlock")) == ("Testwerk D Test", "Screwlock")
    assert katalog.produkt_teile(p("D Test", "")) == ("Testwerk D Test", "")
    # Von Hand im Modellnamen: der Teil vor dem Strich ist der Name, der dahinter der Zusatz – wie eine Beschreibung.
    assert katalog.modell_teile("D Test | Screwlock") == ("D Test", ["Screwlock"])
    for modell, beschreibung in (("D Test | Screwlock", ""), ("D Test | Screwlock", " screwlock "),   # nicht doppelt
                                 ("D Test|Screwlock", None), ("D  Test |  Screwlock | ", "")):
        assert katalog.produkt_teile(p(modell, beschreibung)) == ("Testwerk D Test", "Screwlock"), modell
    assert katalog.produkt_teile(p("D Test | Screwlock", "Twistlock")) == ("Testwerk D Test", "Screwlock, Twistlock")
    assert name("D Test | Screwlock", "Twistlock") == "Testwerk D Test Screwlock, Twistlock"
    assert katalog.modell_teile("| Nur Zusatz") == ("Nur Zusatz", []) and katalog.modell_teile(None) == ("", [])
    assert name("D Test", "Screw\n  lock\tAlu") == "Testwerk D Test Screw lock Alu"
    assert katalog.produktname(p("D Test", "x"), "Ball-Lock") == "Testwerk D Test Ball-Lock"   # aus product_description
    assert katalog.produkt_teile(p("D Test", "x"), "") == ("Testwerk D Test", "")
    for modell in ("D Test", "D Test | Screwlock", "A | B | C"):
        for beschreibung in ("", "Twistlock", LANG):
            assert "|" not in name(modell, beschreibung), (modell, beschreibung)
    z = katalog.zusatz("D Test", LANG)
    flach = " ".join(LANG.split())
    assert len(z) <= 80 and z.endswith("…") and "\n" not in z, z
    assert flach.startswith(z[:-1]) and flach[len(z) - 1] == " ", z                  # am Wortende abgeschnitten
    assert katalog.zusatz("D Test", "y" * 80) == "y" * 80 and katalog.zusatz("D Test", "y" * 81) == "y" * 79 + "…"
    assert katalog.zusatz("D Test | Screwlock", LANG) == f"Screwlock, {z}"           # gekürzt wird nur die Beschreibung
    print("Regel für den Produktnamen bestanden.")


# Herkunft: test_material_beschreibung::test_darstellung
def test_darstellung():
    """Wo der Server den Produktnamen liefert oder druckt, steht der Zusatz dabei: Artikellisten (Ordner, Suche,
    offene Prüfungen) tragen die Beschreibung des Produkts, die Prüfung Name und Felder, das neue Prüfprotokoll und der
    Lebenslauf (PDF) „Hersteller Modell“ und dahinter grau die Beschreibung (im Text „Hersteller Modell Beschreibung“,
    kein Strich; das Feld „Modell“ ohne Zusatz), die CSV eine eigene Spalte „Bemerkung (Produkt)“ hinter „Modell“ (voll,
    ungekürzt; die „Bemerkung“ des Artikels weiter hinten bleibt), der Hinweis zur vergebenen Artikelnummer den Namen."""
    from app.material.services import export, pdf
    gesetzt = []                                       # das HTML jedes gesetzten PDFs, vor WeasyPrint
    setzen = pdf._setzen

    def mitschreiben(html):
        gesetzt.append(html)
        return setzen(html)
    pdf._setzen = mitschreiben
    try:
        _darstellung(export, gesetzt)
    finally:
        pdf._setzen = setzen
    print("Darstellung (Server, PDF, CSV) bestanden.")


def _darstellung(export, gesetzt):
    def zuletzt():                                     # das zuletzt gesetzte Dokument mit Artikel (nicht der Stempel)
        return next(h for h in reversed(gesetzt) if '<section class="artikel">' in h)

    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        kp, w, p1 = k["katalog"], k["wart"], k["pruefer"]
        assert kp.put(f"/api/material/produkte/{ids['hms']}", json={"description": "Twistlock"}).status_code == 200
        gid, _ = gliederung(w)
        a = neuer_artikel(w, ids["hms"], gid, notes="Testnotiz am Artikel")
        g = neuer_artikel(w, ids["gurt"], gid, manufactured_on="2025-01")
        liste = {x["id"]: x for x in w.get(f"/api/material/ordner/{gid}").json["ordner"]["artikel"]}
        assert liste[a["id"]]["description"] == "Twistlock" and liste[g["id"]]["description"] == "", liste
        t = w.get("/api/material/suche", query_string={"q": a["inventory_no"]}).json["treffer"]
        assert t[0]["id"] == a["id"] and t[0]["description"] == "Twistlock" and t[0]["model"] == "HMS Beta", t
        pr = starten(p1, a["id"]).json["pruefung"]
        assert pr["produkt"]["name"] == "Testwerk HMS Beta Twistlock", pr["produkt"]
        assert (pr["produkt"]["model"], pr["produkt"]["description"]) == ("HMS Beta", "Twistlock"), pr["produkt"]
        offen = p1.get("/api/material/entwuerfe").json["entwuerfe"]
        assert offen[0]["artikel"]["description"] == "Twistlock", offen
        r = festschreiben(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, protokoll_zeile(app, pr["id"])["pdf_path"]))))
        assert "Testwerk HMS Beta Twistlock" in text and "Beta |" not in text, text[:600]
        # Im HTML des Protokolls: der Zusatz grau hinter dem Namen (Makro produkt_mit_zusatz), das Feld „Modell“ allein.
        html = zuletzt()
        assert '<div class="produkt">Testwerk HMS Beta <span class="zusatz">Twistlock</span></div>' in html, html[:3000]
        assert ".zusatz { color: var(--grau); font-weight: 400; }" in html
        assert '<div class="lbl">Modell</div><div class="wert">HMS Beta</div>' in html
        # Der Lebenslauf (PDF, Stand jetzt) ebenso.
        r = w.get(f"/materialablage/artikel/{a['id']}/lebenslauf.pdf")
        assert r.status_code == 200, r.status_code
        pfad = os.path.join(tmp, "lebenslauf.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        assert "Testwerk HMS Beta Twistlock" in _flach(" ".join(pdf_seiten(pfad)))
        assert 'HMS Beta <span class="zusatz">Twistlock</span> · Status:' in zuletzt()            # Unterzeile im Kopf
        # Das Sammelprotokoll eines Durchgangs nimmt dasselbe Makro für die Artikelliste (aus
        # test_material_beschreibung::test_oberflaeche_statisch, dort als Vergleich der Vorlage).
        from app.material.services import pdf
        zeile = {"nr": 1, "inventarnummer": "M-000001", "seriennummer": "SN-PLATZHALTER-1", "produkt_name": "Testwerk HMS Beta",
                 "produkt_zusatz": "Twistlock", "ordner": "Platzhalter-Gliederung", "zustand": "erledigt",
                 "ergebnis": "einsatzbereit", "ergebnis_text": "einsatzbereit", "datum": "24.10.2026",
                 "pruefer": "Platzhalter-Prüfer", "urkunde": "0000-0000", "protokoll_id": "P-2026-900001",
                 "datei_sha256": "0" * 64, "zwischen": [], "im_set": False}
        daten = {"dokument": {"titel": "Sammelprotokoll", "protokoll_id": "S-2026-900001", "festgeschrieben": "27.10.2026",
                              "demo": False, "plattform": "beispiel.invalid", "pruefseite": "https://beispiel.invalid/pruefen",
                              "art": "Sammelprotokoll"},
                 "durchgang": {"titel": "Platzhalter-Durchgang", "ordner": "Platzhalter-Gliederung",
                               "gliederung": "Platzhalter-Gliederung", "eroeffnet": "01.10.2026 von Platzhalter",
                               "abgeschlossen": "27.10.2026 von Platzhalter", "abgebrochen": False},
                 "set_info": None, "zaehlung": [{"text": "Artikel im Durchgang", "anzahl": 1}],
                 "pruefer": [{"name": "Platzhalter-Prüfer", "urkunde": "0000-0000", "anzahl": 1, "unterschrift": None}],
                 "artikel": [zeile], "ohne_protokoll": 0, "set_protokolle": []}
        with app.app_context():
            html = pdf._vorlagen().get_template("material/pdf/sammelprotokoll.html").render(**daten)
        assert '<div class="wert">Testwerk HMS Beta <span class="zusatz">Twistlock</span></div>' in html, html[-3000:]
        # Ein Zusatz von Hand im Modellnamen (Beschreibung leer): im PDF wie eine Beschreibung, ohne Strich; das Feld
        # „Modell“ nennt den Teil davor. Im Katalog bleibt der Modellname, wie er ist.
        r = kp.put(f"/api/material/produkte/{ids['gurt']}", json={"model": "Gurt Alpha | Platzhalter"})
        assert r.status_code == 200, r.get_json()
        r = w.get(f"/materialablage/artikel/{g['id']}/lebenslauf.pdf")
        assert r.status_code == 200, r.status_code
        html = zuletzt()
        assert '<div class="produkt">Testwerk Gurt Alpha <span class="zusatz">Platzhalter</span></div>' in html
        # Die Änderung selbst nennt das Journal des Produkts im Lebenslauf (Entscheidung E8 vom 24.10.2026) – mit dem
        # Modellnamen, wie er im Katalog steht; Kopf und Stammdaten davor nennen ihn ohne Strich.
        kopf = html.split('<table class="liste ereignisse')[0]          # dazu ggf. „kurz“ (Seitenumbruch)
        assert '<div class="lbl">Modell</div><div class="wert">Gurt Alpha</div>' in html and "Alpha |" not in kopf
        assert "Produkt geändert" in html and "Gurt Alpha | Platzhalter" in html
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        assert "Testwerk Gurt Alpha Platzhalter" in _flach(" ".join(pdf_seiten(pfad)))
        modell = _db(app, "SELECT model FROM mat_product WHERE id = ?", (ids["gurt"],))["model"]
        assert modell == "Gurt Alpha | Platzhalter", modell
        # CSV: eigene Spalte hinter „Modell“; das Modell allein. Seit dem Wunsch vom 18.10.2026 heißt sie „Bemerkung
        # (Produkt)“ – die „Bemerkung“ des Artikels (notes) steht weiter hinten, jeder Spaltenkopf nur einmal.
        r = w.get(f"/materialablage/export/{gid}.csv")
        assert r.status_code == 200, r.status_code
        kopf, zeilen = csv_lesen(r.data)
        assert kopf == list(export.ARTIKEL_SPALTEN) and kopf[kopf.index("Modell") + 1] == "Bemerkung (Produkt)", kopf
        assert len(set(kopf)) == len(kopf) and "Beschreibung" not in kopf, kopf
        assert kopf.index("Bemerkung") > kopf.index("Lebensende"), kopf
        z = {x["Inventarnummer"]: x for x in zeilen}
        assert z[a["inventory_no"]]["Modell"] == "HMS Beta", z
        assert z[a["inventory_no"]]["Bemerkung (Produkt)"] == "Twistlock", z
        assert z[a["inventory_no"]]["Bemerkung"] == "Testnotiz am Artikel" and z[g["inventory_no"]]["Bemerkung"] == "", z
        assert z[g["inventory_no"]]["Bemerkung (Produkt)"] == "", z
        r = kp.get("/api/material/produkte/artikelnummer", query_string={"nr": "HB-7", "hersteller": "Testwerk"})
        assert r.json["produkt"]["name"] == "Testwerk HMS Beta Twistlock", r.get_json()
        # Für den Hinweis „Schon vergeben“ auch die Teile: Die Oberfläche setzt den Zusatz grau hinter den Link
        # (Befund der Prüfung vom 18.10.2026: dort stand er noch im roten Link). Ein Zusatz von Hand kommt, wie er
        # gepflegt ist – zerlegt wird er erst in der Anzeige.
        p = r.json["produkt"]
        assert (p["manufacturer"], p["model"], p["description"]) == ("Testwerk", "HMS Beta", "Twistlock"), p
        p = kp.get("/api/material/produkte/artikelnummer", query_string={"nr": "GA-100", "hersteller": "Testwerk"}).json["produkt"]
        assert (p["name"], p["model"], p["description"]) == ("Testwerk Gurt Alpha Platzhalter",
                                                              "Gurt Alpha | Platzhalter", ""), p


# Herkunft: test_material_beschreibung::test_bemerkung_heisst_so – der Teil des Servers (Fehlermeldungen, Journal,
# Katalogimport und -export). Die Wörter im Produktdialog, auf der Produktseite, in den Platzhaltern und im Journal der
# Oberfläche (feldName in material.js) prüft der Ablauf katalog_bemerkung in test_mat_bestand_browser.py.
def test_bemerkung_heisst_so():
    """Wunsch vom 18.10.2026 („Benenne ‚Beschreibung‘ in Bemerkung um.“): Sichtbar heißt das Produktfeld „Bemerkung“ –
    in den Fehlermeldungen des Servers, im Importbericht und im Journal am Produkt; in der CSV „Bemerkung (Produkt)“
    (test_darstellung). Unverändert bleiben die Beschreibung von Ordnern und Rückrufen im Journal, Spalte, Schnittstelle
    (description) und der Schlüssel „beschreibung“ im Katalogformat; „bemerkung“ nimmt der Import gleichwertig an, beide
    mit verschiedenen Werten sind ein Fehler."""
    import zipfile
    from app.material.services import beschriftung, importer
    # Journal: am Produkt „Bemerkung“, an Ordnern und in Rückrufeinträgen weiter „Beschreibung“ (Server, PDF).
    faelle = [({"entity": "product", "action": "geaendert"}, "Bemerkung"),
              ({"entity": "product", "action": "variante"}, "Bemerkung"),
              ({"entity": "product", "action": "rueckruf"}, "Beschreibung"),
              ({"entity": "product", "action": "rueckruf_beendet"}, "Beschreibung"),
              ({"entity": "folder", "action": "geaendert"}, "Beschreibung"),
              ({"entity": "item", "action": "geaendert"}, "Beschreibung")]
    for eintrag, erwartet in faelle:
        assert beschriftung.feld_name("description", eintrag) == erwartet, eintrag
    assert beschriftung.feld_name("notes", {"entity": "item", "action": "geaendert"}) == "Bemerkung"
    assert beschriftung.feld_name("model", {"entity": "product", "action": "geaendert"}) == "Modell"

    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        kp = k["katalog"]
        # Fehlermeldung des Servers mit dem neuen Wort (auch „muss Text sein“).
        r = kp.put(f"/api/material/produkte/{ids['hms']}", json={"description": "x" * 81})
        assert r.status_code == 400 and r.json["error"].startswith("Die Bemerkung ist ein kurzer Zusatz"), r.get_json()
        r = kp.put(f"/api/material/produkte/{ids['hms']}", json={"description": 5})
        assert r.status_code == 400 and r.json["error"] == "„Bemerkung“ muss Text sein.", r.get_json()
        # Journal am Produkt: die Änderung heißt „Bemerkung“ – in der Schnittstelle bleibt der Schlüssel description.
        assert kp.put(f"/api/material/produkte/{ids['hms']}", json={"description": "Screwlock"}).status_code == 200
        journal = kp.get(f"/api/material/produkte/{ids['hms']}").json["produkt"]["journal"]
        eintrag = next(j for j in journal if j["action"] == "geaendert" and "description" in (j["nachher"] or {}))
        zeilen = beschriftung.journal_zeilen([eintrag])
        assert {"feld": "Bemerkung", "vorher": "–", "nachher": "Screwlock", "nur_nachher": False} \
            in zeilen[0]["felder"], zeilen

    # Katalogimport: „beschreibung“ wie bisher, „bemerkung“ gleichwertig; beide gleich geht, verschieden ist ein Fehler.
    # Bericht (Änderungsliste, Hinweis zur langen) mit dem neuen Wort; der Export schreibt weiter „beschreibung“.
    assert importer._FELDNAMEN["description"] == "Bemerkung"

    def datei(*eintraege):
        return json.dumps({"format": "stroemis-material-katalog", "version": 1,
                           "kategorien": [{"name": "Testkategorie", "materialart": "metall_hardware",
                                           "intervall_monate": 12}],
                           "produkte": [dict({"kategorie": ["Testkategorie"], "hersteller": "Testwerk",
                                              "materialart": "metall_hardware"}, **e) for e in eintraege]}).encode()
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        ber = importieren(c, datei({"modell": "D Neu", "artikelnummer": "DN-1", "bemerkung": "Screwlock"},
                                   {"modell": "D Alt", "artikelnummer": "DA-1", "beschreibung": "Twistlock"},
                                   {"modell": "D Beide", "artikelnummer": "DB-1", "beschreibung": "Ball-Lock",
                                    "bemerkung": "Ball-Lock"}), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"] and ber["produkte"]["neu"] == 3, ber
        zeilen = {r["model"]: r["description"] for r in _db(app, "SELECT model, description FROM mat_product",
                                                            one=False)}
        assert zeilen == {"D Neu": "Screwlock", "D Alt": "Twistlock", "D Beide": "Ball-Lock"}, zeilen
        assert "Produkt „Testwerk D Neu Screwlock“: neu" in ber["aenderungen"], ber["aenderungen"]
        # Verschieden: ein Fehler mit Ort, nichts gespeichert (ganz oder gar nicht).
        ber = importieren(c, datei({"modell": "D Neu", "artikelnummer": "DN-1", "bemerkung": "Twistlock",
                                    "beschreibung": "Screwlock"}), False, "katalog.json")
        assert not ber["gespeichert"] and len(ber["fehler"]) == 1, ber
        assert ber["fehler"][0].startswith("produkte[0] (Testwerk D Neu Screwlock): „beschreibung“ und „bemerkung“ "
                                           "meinen dasselbe Feld"), ber["fehler"]
        assert _db(app, "SELECT description FROM mat_product WHERE model = 'D Neu'")["description"] == "Screwlock"
        # Geändert über „bemerkung“: die Änderungsliste nennt „Bemerkung“; eine lange bekommt den Hinweis.
        ber = importieren(c, datei({"modell": "D Neu", "artikelnummer": "DN-1", "bemerkung": LANG}), False,
                          "katalog.json")
        assert ber["gespeichert"] and ber["produkte"]["geaendert"] == 1, ber
        assert [z for z in ber["aenderungen"] if z.startswith("Produkt „Testwerk D Neu ") and z.endswith(
            ": geändert (Bemerkung)")], ber["aenderungen"]
        assert [h for h in ber["hinweise"] if f"Die Bemerkung hat {len(LANG)} Zeichen" in h], ber["hinweise"]
        # (hinter dem Produktnamen – der Platzhalter LANG selbst enthält das alte Wort)
        assert not [t for t in ber["aenderungen"] + ber["hinweise"] if "Beschreibung" in t.split("“: ", 1)[1]], ber
        # Der Export bleibt beim Schlüssel „beschreibung“ – vorhandene Katalog-ZIPs und ältere Instanzen lesen ihn.
        with zipfile.ZipFile(io.BytesIO(exportieren(c))) as z:
            produkte = json.loads(z.read("katalog.json"))["produkte"]
        neu = next(p for p in produkte if p["modell"] == "D Neu")
        assert neu["beschreibung"] == LANG and "bemerkung" not in neu, neu
    print("Bemerkung statt Beschreibung bestanden.")


# --- 3. Prüfformulare und Herstellerdokumente am Produkt; Absätze im Prüfpunkt ------------------------------------------

# Herkunft: test_material::test_formulare_und_dokumente
def test_formulare_und_dokumente():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        kp = k["katalog"]
        punkte = [{"gruppe": "Kennzeichnung", "text": "Testpunkt A", "art": "yesno", "soll": "ja", "kritisch": True},
                  {"gruppe": "Zustand", "text": "Testpunkt B", "art": "yesno", "soll": "nein"},
                  {"text": "Bemerkung zum Test", "art": "text", "pflicht": False}]
        # Ja/Nein braucht einen Sollwert. („kritisch“ – bis 03.11.2026 nur an Ja/Nein-Punkten – wird übergangen.)
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "x",
                                                          "punkte": [{"text": "x", "art": "yesno"}]})
        assert r.status_code == 400 and "Sollwert" in r.json["error"]
        # Seit dem Formular-Pool (Schritt 38): ein Formular im Pool der Kategorie, Standard der Kategorie per Zuweisung.
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "Gurt generisch",
                                                          "punkte": punkte})
        assert r.status_code == 201, r.get_json()
        generisch = r.json["formular"]
        pool = generisch["formular_id"]
        assert generisch["version"] == 1 and not generisch["aktiv"] and len(generisch["punkte"]) == 3
        assert kp.post(f"/api/material/formulare/{generisch['id']}/aktivieren", json={}).status_code == 200
        assert kp.put(f"/api/material/formular-pool/{pool}/zuweisung", json={"kategorien": [ids["gurte"]], "produkte": []}).status_code == 200
        # Gilt für jedes Produkt der Kategorie – bis dem Produkt ein anderes zugewiesen ist.
        p = kp.get(f"/api/material/produkte/{ids['gurt']}").json["produkt"]
        assert p["formular"]["id"] == generisch["id"] and "Gurte" in p["formular"]["quelle"], p["formular"]
        spezifisch = kp.get(f"/api/material/formulare/{formular_neu(kp, {'produkt_id': ids['gurt']}, 'Gurt Alpha spezifisch', punkte[:1])}").json["formular"]
        p = kp.get(f"/api/material/produkte/{ids['gurt']}").json["produkt"]
        assert p["formular"]["id"] == spezifisch["id"] and p["formular"]["quelle"] == "dem Produkt zugewiesen"
        assert kp.put(f"/api/material/formular-pool/{spezifisch['formular_id']}/zuweisung",
                      json={"kategorien": [], "produkte": []}).status_code == 200
        assert kp.get(f"/api/material/produkte/{ids['gurt']}").json["produkt"]["formular"]["id"] == generisch["id"]
        # Neue Version übernimmt die Punkte; Aktivieren löst die alte ab – höchstens eine aktiv.
        r = kp.post("/api/material/formulare", json={"formular_id": pool})
        v2 = r.json["formular"]
        assert v2["version"] == 2 and [x["text"] for x in v2["punkte"]] == ["Testpunkt A", "Testpunkt B", "Bemerkung zum Test"]
        assert kp.post(f"/api/material/formulare/{v2['id']}/aktivieren", json={}).status_code == 200
        versionen = kp.get(f"/api/material/formulare?formular={pool}").json["formulare"]
        assert [(f["version"], f["aktiv"]) for f in versionen] == [(2, True), (1, False)]
        # Eine benutzte Version bleibt unverändert; geändert wird über eine neue.
        with app.app_context():
            from app import db
            db.execute("INSERT INTO mat_folder (name, kind, created_at, updated_at) VALUES ('G', 'gliederung', 'x', 'x')")
            db.execute("INSERT INTO mat_item (product_id, folder_id, serial_no, inventory_no, qr_token, created_at, updated_at) "
                       "VALUES (?, 1, 'S', 'M-999999', 't', 'x', 'x')", (ids["hms"],))
            db.execute("INSERT INTO mat_inspection (item_id, form_id, form_version, inspected_on, kind, created_at, updated_at) "
                       "VALUES (1, ?, 2, '2026-10-01', 'periodisch', 'x', 'x')", (v2["id"],))
        r = kp.put(f"/api/material/formulare/{v2['id']}", json={"titel": "geändert"})
        assert r.status_code == 409 and "neue Version" in r.json["error"]
        assert kp.delete(f"/api/material/formulare/{v2['id']}", headers=H).status_code == 409
        assert kp.get(f"/api/material/formulare/{v2['id']}").json["formular"]["benutzt"] is True
        assert kp.post("/api/material/formulare", json={"formular_id": pool}).json["formular"]["version"] == 3
        # Unbenutzt und inaktiv: löschbar; die Formularpflege steht im Journal.
        assert kp.delete(f"/api/material/formulare/{generisch['id']}", headers=H).status_code == 200
        journal = kp.get(f"/api/material/formulare/{v2['id']}").json["formular"]["journal"]
        assert [j["action"] for j in journal if j["entity"] == "form" and j["entity_id"] == v2["id"]][-2:] == [
            "aktiviert", "angelegt"], journal

        # Herstellerdokumente: PDF hochladen, neue Version, zurückziehen – am Produkt, für alle Artikel.
        def hoch(url, inhalt, name, **felder):
            return kp.post(url, data=dict(felder, file=(io.BytesIO(inhalt), name)), headers=H, content_type="multipart/form-data")
        r = hoch(f"/api/material/produkte/{ids['gurt']}/dokumente", PDF, "anleitung.pdf", kind="gebrauchsanleitung",
                 version="03/2024", valid_from="2024-03-01")
        assert r.status_code == 201, r.get_json()
        d1 = r.json["dokumente"][0]
        assert d1["gilt"] and d1["sha256"] and d1["datei"].startswith("/media/material/dok/")
        assert hoch(f"/api/material/produkte/{ids['gurt']}/dokumente", b"<html>x</html>", "boese.pdf", kind="datenblatt").status_code == 400
        assert hoch(f"/api/material/produkte/{ids['gurt']}/dokumente", b"MZ", "x.exe", kind="datenblatt").status_code == 400
        r = hoch(f"/api/material/dokumente/{d1['id']}/version", PDF + b"%v2", "anleitung-v2.pdf", version="09/2026")
        assert r.status_code == 201, r.get_json()
        docs = {d["id"]: d for d in r.json["dokumente"]}
        neu_id = r.json["dokument_id"]
        assert docs[neu_id]["gilt"] and not docs[d1["id"]]["gilt"] and docs[d1["id"]]["abgeloest_durch"] == neu_id
        assert docs[neu_id]["kind"] == "gebrauchsanleitung" and docs[neu_id]["title"] == "anleitung"
        assert hoch(f"/api/material/dokumente/{d1['id']}/version", PDF, "x.pdf").status_code == 409   # nur die neueste ersetzen
        r = kp.post(f"/api/material/produkte/{ids['gurt']}/dokumente", json={"kind": "datenblatt", "title": "Online",
                                                                             "url": "https://hersteller.example/blatt"})
        assert r.status_code == 201
        url_doc = [d for d in r.json["dokumente"] if d["url"]][0]
        assert kp.post(f"/api/material/dokumente/{url_doc['id']}/zurueckziehen", json={}).status_code == 200
        assert kp.post(f"/api/material/dokumente/{url_doc['id']}/zurueckziehen", json={}).status_code == 409
        # Das am Prüftag gültige Dokument (für Protokolle): vor der neuen Version die alte.
        with app.app_context():
            from app.material.services import katalog
            alt = katalog.gueltige_dokumente(ids["gurt"], "2025-01-01")
            assert [d["id"] for d in alt] == [d1["id"]], alt
        # Auslieferung nur mit Zugang zum Modul – den gibt der Führungskraft seit Phase 2 erst eine Freigabe.
        gliederung(k["adm"], "OG Zugang")
        assert k["fuehrung"].get(docs[neu_id]["datei"]).status_code == 200
        assert k["fuehrung"].get(docs[neu_id]["datei"]).headers["Content-Security-Policy"].startswith("default-src 'none'")
        assert k["nutzer"].get(docs[neu_id]["datei"]).status_code == 403
        assert app.test_client().get(docs[neu_id]["datei"]).status_code in (302, 401)
        # Produktbild über die vorhandene Pipeline (Web- und Vorschaufassung).
        r = kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H,
                    content_type="multipart/form-data")
        assert r.status_code == 200 and r.json["produkt"]["vorschau"].endswith(".jpg"), r.get_json()
        assert k["fuehrung"].get(r.json["produkt"]["vorschau"]).status_code == 200
        assert kp.post(f"/api/material/produkte/{ids['gurt']}/bild", data={"file": (io.BytesIO(PDF), "x.pdf")}, headers=H,
                       content_type="multipart/form-data").status_code == 400
        # Die Vorschau eines Produktbilds zeigt das ganze Produkt, auch hochkant – kein Ausschnitt aus der
        # Mitte. Ordnerfotos bleiben beim quadratischen Ausschnitt (wie Karte und Alben).
        r = kp.post(f"/api/material/produkte/{ids['hms']}/bild", data={"file": (jpeg(200, 400), "hoch.jpg")}, headers=H,
                    content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        assert Image.open(io.BytesIO(k["fuehrung"].get(r.json["produkt"]["vorschau"]).data)).size == (128, 256)
        gid, _ = gliederung(k["wart"])
        r = k["wart"].post(f"/api/material/ordner/{gid}/foto", data={"file": (jpeg(200, 400), "ordner.jpg")}, headers=H,
                           content_type="multipart/form-data")
        assert r.status_code == 200, r.get_json()
        assert Image.open(io.BytesIO(k["wart"].get(r.json["ordner"]["vorschau"]).data)).size == (256, 256)
    print("Formular- und Dokumenttest bestanden.")


ABSATZ = "Platzhalter Absatz eins\r\nPlatzhalter Zeile zwei  \n\n\n\n  Platzhalter   Absatz drei\n"


ABSATZ_NORM = "Platzhalter Absatz eins\nPlatzhalter Zeile zwei\n\nPlatzhalter Absatz drei"


HTML = "<img src=x onerror=alert(1)>\n<b>Platzhalter fett</b>"


MESSUNG = "Platzhalter Messung\nmit zweiter Zeile"


# Herkunft: test_material_pruefpunkt_absatz::test_punkt_text
def test_pruefpunkt_absatz_text():
    with tempfile.TemporaryDirectory() as tmp:
        from test_material import make_app
        app = make_app(tmp)
        with app.app_context():
            from app.material.services import Abgelehnt, text
            from app.material.services.katalog import punkt_text
            assert punkt_text(ABSATZ, 1) == ABSATZ_NORM
            assert punkt_text("\n\n  A \n\n", 1) == "A"
            assert punkt_text("A\r\rB", 1) == "A\n\nB"
            assert punkt_text("A\tB\x01C", 1) == "A B C"
            assert punkt_text(HTML, 1) == HTML
            # Einzeilig wie vorher.
            for t in ("a  b", "  x\ty ", "a\x01b", "a   b", "a b", "Prüfpunkt (z. B. „x“)"):
                assert punkt_text(t, 1) == text({"text": t}, "text", "x", 1000, pflicht=True), t
            for leer in ("", "  \n\n \r\n", None, "\x01"):
                try:
                    punkt_text(leer, 3)
                    raise AssertionError(repr(leer))
                except Abgelehnt as e:
                    assert "Text von Prüfpunkt 3" in str(e)
            assert punkt_text("x" * 1000, 1) == "x" * 1000
            try:
                punkt_text("x" * 1001, 1)
                raise AssertionError("zu lang")
            except Abgelehnt as e:
                assert "höchstens 1000" in str(e)
            # Zeilen zählen nur einmal: 500 + „\r\n“ + 499 sind 1000 Zeichen.
            assert len(punkt_text("a" * 500 + "\r\n" + "b" * 499, 1)) == 1000
    print("punkt_text bestanden.")


# Herkunft: test_material_pruefpunkt_absatz::test_ablauf
def test_pruefpunkt_absatz_ablauf():
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app, k = umgebung(tmp_a)
        ids = katalog_grund(k["adm"])
        kp, w, p1 = k["katalog"], k["wart"], k["pruefer"]
        r = kp.post("/api/material/formular-pool", json={"kategorie_id": ids["gurte"], "titel": "Platzhalter Absatz", "punkte": [
            {"gruppe": "Platzhalter Gruppe", "text": ABSATZ, "art": "yesno", "soll": "nein"},
            {"gruppe": "Platzhalter Gruppe", "text": HTML, "art": "yesno", "soll": "ja"},
            {"text": "Platzhalter  einzeilig", "art": "text", "pflicht": False},
            {"text": MESSUNG, "art": "text"}]})
        assert r.status_code == 201, r.get_json()
        fid, pf = r.json["formular"]["id"], r.json["formular"]["formular_id"]
        erwartet = [ABSATZ_NORM, HTML, "Platzhalter einzeilig", MESSUNG]
        assert [p["text"] for p in r.json["formular"]["punkte"]] == erwartet
        # Speichern (PUT) wie der Editor: Absätze bleiben, Windows-Umbrüche werden „\n“.
        punkte = r.json["formular"]["punkte"]
        punkte[3]["text"] = MESSUNG.replace("\n", "\r\n")
        r = kp.put(f"/api/material/formulare/{fid}", json={"titel": "Platzhalter Absatz", "punkte": punkte})
        assert r.status_code == 200, r.get_json()
        assert [p["text"] for p in kp.get(f"/api/material/formulare/{fid}").json["formular"]["punkte"]] == erwartet
        # Neue Version übernimmt die Punkte unverändert.
        r = kp.post("/api/material/formulare", json={"formular_id": pf, "vorlage_id": fid})
        assert r.status_code == 201 and [p["text"] for p in r.json["formular"]["punkte"]] == erwartet
        assert kp.post(f"/api/material/formulare/{fid}/aktivieren", json={}).status_code == 200
        assert kp.put(f"/api/material/formular-pool/{pf}/zuweisung", json={"kategorien": [], "produkte": [ids["gurt"]]}).status_code == 200

        # Katalog-Export (Format 3) und Import in eine zweite Anlage: rund.
        roh = exportieren(kp)
        formulare = katalogjson(roh)["formulare"]
        texte = [p["text"] for f in formulare for p in f["punkte"]]
        assert all(t in texte for t in erwartet), texte
        app_b, kb = umgebung(tmp_b)
        ber = importieren(kb["katalog"], roh, False)
        assert ber["gespeichert"], ber
        with app_b.app_context():
            from app import db
            labels = [z["label"] for z in db.query("SELECT label FROM mat_checklist_item ORDER BY form_id, position")]
        assert all(t in labels for t in erwartet), labels

        # Prüfung: kopiert die Absätze; die Meldung nennt den Punkt in einer Zeile; das PDF zeigt eigene Zeilen.
        gid, _ = gliederung(w)
        a = neuer_artikel(w, ids["gurt"], gid, manufactured_on=f"{_heute().year - 1}-01")
        r = starten(p1, a["id"])
        assert r.status_code == 201, r.get_json()
        pr = r.json["pruefung"]
        assert [x["text"] for x in pr["punkte"]] == erwartet
        r = abschluss(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 400 and "Noch ohne Befund: Platzhalter Messung mit zweiter Zeile" in r.json["error"], r.get_json()
        assert "\n" not in r.json["error"]
        messung = next(x for x in pr["punkte"] if x["text"] == MESSUNG)
        r = p1.put(f"/api/material/pruefungen/{pr['id']}/punkte/{messung['id']}", json={"wert": "Platzhalter Wert"})
        assert r.status_code == 200, r.get_json()
        r = abschluss(p1, pr["id"], ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        r = w.get(f"/materialablage/pruefung/{pr['id']}/pdf")
        assert r.status_code == 200 and r.mimetype == "application/pdf"
        pfad = os.path.join(tmp_a, "protokoll.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.get_data())
        zeilen = [z.strip() for z in "\n".join(pdf_layout_seiten(pfad)).splitlines()]
        def zeile_mit(t):
            return next((i for i, z in enumerate(zeilen) if t in z), None)
        eins, zwei, drei = (zeile_mit(t) for t in ("Platzhalter Absatz eins", "Platzhalter Zeile zwei", "Platzhalter Absatz drei"))
        assert None not in (eins, zwei, drei) and eins < zwei < drei, (eins, zwei, drei)
        assert "Platzhalter Zeile zwei" not in zeilen[eins] and drei - zwei >= 2, zeilen[eins:drei + 1]   # Leerzeile dazwischen
        assert zeile_mit("<img src=x onerror=alert(1)>") is not None and zeile_mit("<b>Platzhalter fett</b>") is not None
        assert zeile_mit("<img") < zeile_mit("<b>Platzhalter fett</b>")
    print("Ablauf bestanden.")


# --- 4. Bestandteil-Liste -----------------------------------------------------------------------------------------------

LISTE = [{"bezeichnung": "Platzhalter Bestandteil A", "anzahl": 2}, {"bezeichnung": "Platzhalter Tasche", "anzahl": 1}]


class T:
    pass


def bestandteile_aufbau(tmp):
    """Konten, Katalog (katalog_grund mit Formularen) und ein Produkt „Lieferumfang Alpha“ (Metall, Kategorie Karabiner –
    dort gilt das generische Formular) mit Bestandteil-Liste LISTE; Gliederung mit Lager, darin ein Artikel davon."""
    t = T()
    t.app, t.k = umgebung(tmp)
    t.ids = katalog_grund(t.k["adm"])
    pruef_formulare(t.k["katalog"], t.ids)
    t.w, t.p, t.mv, t.f, t.adm = t.k["wart"], t.k["pruefer"], t.k["katalog"], t.k["fuehrung"], t.k["adm"]
    t.produkt = ok(t.mv.post("/api/material/produkte", json={
        "category_id": t.ids["karabiner"], "manufacturer": "Testwerk", "model": "Lieferumfang Alpha", "article_no": "LA-1",
        "material_kind": "metall_hardware", "interval_months": 12, "bestandteile": LISTE}), 201)["produkt"]
    t.pid = t.produkt["id"]
    t.gid, t.system = gliederung(t.w)
    t.lager = ok(t.w.post("/api/material/ordner", json={"name": "Lager", "kind": "standort", "parent_id": t.gid}),
                 201)["ordner"]["id"]
    t.pos = {z["bezeichnung"]: z["id"] for z in t.produkt["bestandteile"]}
    return t


def nummern(t, **werte):
    """bestandteil_nummern aus {"A1": …, "A2": …, "T": …} (A: Bestandteil A, Stück 1/2; T: Tasche)."""
    a, tasche = t.pos["Platzhalter Bestandteil A"], t.pos["Platzhalter Tasche"]
    ziel = {"A1": (a, 1), "A2": (a, 2), "T": (tasche, 1)}
    return [{"bestandteil_id": ziel[k][0], "stueck": ziel[k][1], "seriennummer": v} for k, v in werte.items()]


def pruefung_von(c, iid):
    r = starten(c, iid)
    assert r.status_code in (200, 201), r.get_json()
    return r.json["pruefung"]


def zeile(pr, text):
    return next(x for x in pr["punkte"] if x["text"] == text)


def _art_nummern(t, iid):
    return [z["nummern"] for z in ok(t.w.get(f"/api/material/artikel/{iid}"))["artikel"]["bestandteile"]]


def _serien_von(t, pid, text):
    return zeile(ok(t.p.get(f"/api/material/pruefungen/{pid}"))["pruefung"], text)["nummern"]


def _setzen(t, pr, text, werte):
    return t.p.put(f"/api/material/pruefungen/{pr['id']}/punkte/{zeile(pr, text)['id']}", json={"seriennummern": werte})


TASCHE = "Platzhalter Tasche vorhanden"


# Herkunft: test_material_bestandteile::test_katalog_liste
def test_bestandteile_katalog():
    """Anlegen mit Liste in einem Zug; Fehler je Position (kein Produkt entsteht); ersetzen, leeren, Journal nur bei
    Änderung; Variante übernimmt bzw. ersetzt; Produktseite lesen alle mit Modulzugang; pflegen nur die
    Material-Verwaltung; Löschen nimmt die Liste mit."""
    with tempfile.TemporaryDirectory() as tmp:
        t = bestandteile_aufbau(tmp)
        p = t.produkt
        assert "is_set" not in p and [(z["bezeichnung"], z["anzahl"]) for z in p["bestandteile"]] == \
            [("Platzhalter Bestandteil A", 2), ("Platzhalter Tasche", 1)]
        neu = {"category_id": t.ids["karabiner"], "manufacturer": "Testwerk", "material_kind": "metall_hardware",
               "interval_months": 12}
        vor = zeilen(t.app, "SELECT COUNT(*) AS n FROM mat_product")[0]["n"]
        for liste, text in (([{"bezeichnung": "X", "einzeln": True}], "Bestandteil-Liste ist nur Text"),
                            ([{"bezeichnung": "X", "produkt_id": t.ids["hms"]}], "Bestandteil-Liste ist nur Text"),
                            ([{"bezeichnung": "X", "austausch": "ja"}], "Bestandteil-Liste ist nur Text"),
                            ([{"bezeichnung": " "}], "Bitte eine Bezeichnung angeben."),
                            ([{"bezeichnung": "X"}, {"bezeichnung": " x "}], "„x“ steht schon in Position 1"),
                            ([{"bezeichnung": "X", "anzahl": 21}], "Anzahl"),
                            ([{"bezeichnung": "X", "anzahl": 0}], "Anzahl"),
                            ([{"bezeichnung": f"X{n}"} for n in range(31)], "Höchstens 30 Positionen"),
                            ("Tasche", "muss eine Liste sein")):
            r = t.mv.post("/api/material/produkte", json=dict(neu, model="Fehlt", article_no="F-1", bestandteile=liste))
            assert r.status_code == 400 and text in r.json["error"], (liste, r.get_json())
        assert zeilen(t.app, "SELECT COUNT(*) AS n FROM mat_product")[0]["n"] == vor
        r = t.mv.post("/api/material/produkte", json=dict(neu, model="Fehlt", article_no="F-1",
                                                          bestandteile=[{"bezeichnung": "X"}, {"bezeichnung": "Y",
                                                                                               "einzeln": True}]))
        assert r.json["error"].startswith("Position 2: "), r.get_json()
        # Ersetzen, gleich, leeren – Journal „bestandteile“ nur bei einer Änderung.
        url = f"/api/material/produkte/{t.pid}/bestandteile"
        assert ok(t.mv.put(url, json={"bestandteile": LISTE}))["geaendert"] is False
        neu_liste = [{"bezeichnung": "Platzhalter Tasche", "anzahl": 1}, {"bezeichnung": "Platzhalter Bestandteil A",
                                                                         "anzahl": 3}]
        r = ok(t.mv.put(url, json={"bestandteile": neu_liste}))
        assert r["geaendert"] is True and [z["bezeichnung"] for z in r["produkt"]["bestandteile"]] == \
            ["Platzhalter Tasche", "Platzhalter Bestandteil A"]
        # Gleiche Bezeichnung = dieselbe Position (an ihr hängen die Seriennummern der Artikel).
        assert {z["bezeichnung"]: z["id"] for z in r["produkt"]["bestandteile"]} == t.pos
        j = zeilen(t.app, "SELECT * FROM mat_audit WHERE entity = 'product' AND entity_id = ? AND action = 'bestandteile' "
                          "ORDER BY id", (t.pid,))
        assert len(j) == 2, j                                 # Anlegen und diese Änderung
        assert json.loads(j[-1]["after_json"])["bestandteile"][1] == {"bezeichnung": "Platzhalter Bestandteil A",
                                                                      "anzahl": 3}
        assert ok(t.mv.put(url, json={"bestandteile": []}))["produkt"]["bestandteile"] == []
        ok(t.mv.put(url, json={"bestandteile": LISTE}))
        # Rechte: pflegen nur die Material-Verwaltung, lesen jeder mit Modulzugang.
        for c in (t.w, t.p, t.f):
            assert c.put(url, json={"bestandteile": []}).status_code == 403
            assert c.post("/api/material/produkte", json=dict(neu, model="Z", article_no="Z-1",
                                                              bestandteile=LISTE)).status_code == 403
            assert len(ok(c.get(f"/api/material/produkte/{t.pid}"))["produkt"]["bestandteile"]) == 2
        assert t.k["nutzer"].get(f"/api/material/produkte/{t.pid}").status_code in (403, 404)
        # Variante: ohne „bestandteile“ die Liste des Vorbilds, mit – die bearbeitete.
        v1 = ok(t.mv.post(f"/api/material/produkte/{t.pid}/variante", json=dict(p, article_no="LA-2")), 201)["produkt"]
        assert "is_set" not in v1 and [z["bezeichnung"] for z in v1["bestandteile"]] == [x["bezeichnung"] for x in LISTE]
        v2 = ok(t.mv.post(f"/api/material/produkte/{t.pid}/variante",
                          json=dict(p, article_no="LA-3", bestandteile=[{"bezeichnung": "Nur eins"}])), 201)["produkt"]
        assert [z["bezeichnung"] for z in v2["bestandteile"]] == ["Nur eins"]
        v3 = ok(t.mv.post(f"/api/material/produkte/{t.pid}/variante", json=dict(p, article_no="LA-4", bestandteile=[])),
                201)["produkt"]
        assert v3["bestandteile"] == []
        # Löschen nimmt die Liste mit.
        ok(t.mv.delete(f"/api/material/produkte/{v1['id']}", headers=H))
        assert not zeilen(t.app, "SELECT 1 FROM mat_product_component WHERE set_product_id = ?", (v1["id"],))
        # „is_set“ (Set-Funktion bis Schritt 26) wird übergangen: ein Produkt mit Liste.
        r = ok(t.mv.post("/api/material/produkte", json=dict(neu, model="S", article_no="S-1", is_set=True,
                                                             bestandteile=[{"bezeichnung": "Tasche"}])), 201)
        assert "is_set" not in r["produkt"] and len(r["produkt"]["bestandteile"]) == 1
    print("Katalog Bestandteil-Liste bestanden.")


def _importieren(app, daten, trocken=False):
    with app.app_context():
        from app.material.services import importer
        return importer.importieren(daten, trocken=trocken, quelle="Test")


def _datei(produkte):
    return {"format": "stroemis-material-katalog", "version": 2, "demo": False, "quelle": "Platzhalter",
            "kategorien": [{"name": "Platzhalter Kategorie", "materialart": "metall_hardware", "intervall_monate": 12}],
            "produkte": produkte}


def _p(**kw):
    return dict({"kategorie": ["Platzhalter Kategorie"], "hersteller": "Platzhalterwerk", "modell": "Lieferumfang Beta",
                 "artikelnummer": "LB-1", "materialart": "metall_hardware", "beschreibung": ""}, **kw)


# Herkunft: test_material_bestandteile::test_katalogdatei
def test_bestandteile_katalogdatei():
    """Format-Beispiel im Probelauf ohne Fehler, echter Lauf neu, zweiter Lauf unverändert, Änderung „geändert“;
    Fehlertexte; Liste aus Texten ist ein Hinweis; [] entfernt; Export → Import rund; die DEMO-Vorlage geht durch."""
    with tempfile.TemporaryDirectory() as tmp:
        t = bestandteile_aufbau(tmp)
        app = t.app
        mit_liste = _p(set=False, bestandteile=LISTE)
        b = _importieren(app, _datei([mit_liste]), trocken=True)
        assert not b["fehler"] and b["bestandteillisten"]["neu"] == 1, b
        b = _importieren(app, _datei([mit_liste]))
        assert not b["fehler"] and b["gespeichert"] and b["bestandteillisten"] == {"neu": 1, "geaendert": 0,
                                                                                    "unveraendert": 0}, b
        pid = zeilen(app, "SELECT id FROM mat_product WHERE model = 'Lieferumfang Beta'")[0]["id"]
        assert [(z["bezeichnung"], z["anzahl"], z["einzeln"]) for z in zeilen(
            app, "SELECT * FROM mat_product_component WHERE set_product_id = ? ORDER BY position", (pid,))] == \
            [("Platzhalter Bestandteil A", 2, 0), ("Platzhalter Tasche", 1, 0)]
        b = _importieren(app, _datei([mit_liste]))
        assert b["bestandteillisten"] == {"neu": 0, "geaendert": 0, "unveraendert": 1} and \
            b["produkte"]["unveraendert"] == 1, b
        # Ohne „set“ ebenso; nur die Liste ändert sich → das Produkt zählt als geändert.
        b = _importieren(app, _datei([_p(bestandteile=LISTE[:1])]))
        assert b["bestandteillisten"]["geaendert"] == 1 and b["produkte"]["geaendert"] == 1, b
        assert any("Bestandteil-Liste ersetzt (1 Position)" in x for x in b["aenderungen"]), b["aenderungen"]
        # Fehler je Position.
        for liste, text in (([{"bezeichnung": "X", "einzeln": True}], "Position 1: Eine Bestandteil-Liste ist nur Text"),
                            ([{"bezeichnung": "X", "produkt": {"hersteller": "Testwerk", "modell": "HMS Beta",
                                                               "artikelnummer": "HB-7"}}], "Bestandteil-Liste ist nur Text"),
                            ([{"bezeichnung": "X", "austausch": "nein"}], "Bestandteil-Liste ist nur Text"),
                            ([{"bezeichnung": "X"}, {"bezeichnung": "X"}], "Position 2: „X“ steht schon in Position 1"),
                            ([{"anzahl": 1}], "Position 1: Bitte eine Bezeichnung angeben.")):
            b = _importieren(app, _datei([_p(set=False, bestandteile=liste)]), trocken=True)
            assert any(text in f for f in b["fehler"]), (liste, b["fehler"])
        # Liste aus Texten: Hinweis, übergangen.
        b = _importieren(app, _datei([_p(bestandteile=["Tasche"])]), trocken=True)
        assert not b["fehler"] and any("Liste aus Texten" in h for h in b["hinweise"]), b
        # [] entfernt die Liste.
        b = _importieren(app, _datei([_p(bestandteile=[])]))
        assert b["bestandteillisten"]["geaendert"] == 1 and \
            not zeilen(app, "SELECT 1 FROM mat_product_component WHERE set_product_id = ?", (pid,))
        # Export → Import rund: die flache Liste ohne „set“.
        with app.test_request_context():
            from flask import g
            from app import db
            from app.material.services import katalog_export
            g.user = db.query("SELECT * FROM users WHERE id = ?", (t.k["katalog_id"],), one=True)
            daten, _, _ = katalog_export.sammeln(mit_dateien=False)
        e = next(x for x in daten["produkte"] if x["modell"] == "Lieferumfang Alpha")
        assert e["bestandteile"] == LISTE and "set" not in e, e
        with tempfile.TemporaryDirectory() as tmp2:
            app2 = make_app(tmp2)
            b = _importieren(app2, daten)
            assert not b["fehler"] and b["bestandteillisten"]["neu"] >= 1, b
        # Die DEMO-Vorlage geht im Probelauf ohne Fehler durch.
        with open(os.path.join(WURZEL, "docs", "material-katalog-bestandteile-vorlage.json"), encoding="utf-8") as fh:
            vorlage = json.load(fh)
        with tempfile.TemporaryDirectory() as tmp3:
            app3 = make_app(tmp3)
            b = _importieren(app3, vorlage, trocken=True)
            assert not b["fehler"] and b["bestandteillisten"]["neu"] == 1 and "stuecklisten" not in b, b
    print("Katalogdatei bestanden.")


# Herkunft: test_material_bestandteile::test_kennung_und_bezeichnung
def test_bestandteile_kennung_und_bezeichnung():
    """B1 (Prüfung Ablauf): Umbenennen schreibt die neue Position vor dem Löschen der alten (neue Kennung); kommt eine
    Kennung über zwei Änderungen doch wieder (Tasche weg, dann Beutel neu), übernimmt weder der offene Prüfentwurf noch
    der offene Antrag die Nummer der Tasche am Beutel – Prüfzeile 409 beim Eintragen, beim Festschreiben nicht übernommen
    (Protokoll ohne „neu“), Antrag passt nicht mehr und lässt sich nur ablehnen (TEIL_WEG vor STAND_ANDERS)."""
    with tempfile.TemporaryDirectory() as tmp, post():
        t = bestandteile_aufbau(tmp)
        tasche = t.pos["Platzhalter Tasche"]
        umbenannt = [LISTE[0], {"bezeichnung": "Platzhalter Beutel", "anzahl": 1}]
        # Offener Entwurf (R1) und offener Antrag (R2) an zwei Artikeln.
        a1 = ok(t.w.post("/api/material/artikel", json={"product_id": t.pid, "folder_id": t.lager, "serial_no": "R1"}),
                201)["artikel"]
        a2 = ok(t.w.post("/api/material/artikel", json={"product_id": t.pid, "folder_id": t.lager, "serial_no": "R2"}),
                201)["artikel"]
        pr0 = pruefung_von(t.p, a2["id"])
        ok(festschreiben(t.p, pr0["id"], ergebnis="einsatzbereit"))
        kid = ok(beantragen(t.w, a2["id"], bestandteil_nummern=nummern(t, T="AR-TASCHE")), 201)["antrag"]["id"]
        pr = pruefung_von(t.p, a1["id"])
        ok(_setzen(t, pr, TASCHE, ["NR-TASCHE"]))
        # Tasche weg, danach Beutel neu: Der Beutel bekommt die Kennung der Tasche wieder (höchste Kennung).
        ok(t.mv.put(f"/api/material/produkte/{t.pid}/bestandteile", json={"bestandteile": [LISTE[0]]}))
        p = ok(t.mv.put(f"/api/material/produkte/{t.pid}/bestandteile", json={"bestandteile": umbenannt}))["produkt"]
        assert {z["bezeichnung"]: z["id"] for z in p["bestandteile"]}["Platzhalter Beutel"] == tasche
        # Prüfung: Eintragen an der Zeile der Tasche 409, Festschreiben übernimmt nichts.
        r = _setzen(t, pr, TASCHE, ["NR-ANDERS"])
        assert r.status_code == 409 and "gibt es so nicht mehr" in r.json["error"], r.get_json()
        ok(festschreiben(t.p, pr["id"], ergebnis="einsatzbereit"))
        assert _art_nummern(t, a1["id"]) == [["", ""], [""]]
        assert [n["neu"] for n in _serien_von(t, pr["id"], TASCHE)] == [None]
        # Antrag: passt nicht, Bestätigen 409 mit dem Satz zur Position, Ablehnen geht.
        x = ok(t.w.get(f"/api/material/artikel/{a2['id']}"))["artikel"]["antraege"][0]
        assert x["passt"] is False and [y["passt"] for y in x["aenderungen"]] == [False], x
        r = bestaetigen(t.w, kid)
        assert r.status_code == 409 and "diese Position gibt es so nicht mehr" in r.json["error"], r.get_json()
        assert _art_nummern(t, a2["id"]) == [["", ""], [""]]
        ok(ablehnen(t.w, kid, antwort="Platzhalter"))
        # Gegenprobe: Dieselbe Position mit anderer Schreibweise und höherer Anzahl passt weiter.
        a3 = ok(t.w.post("/api/material/artikel", json={"product_id": t.pid, "folder_id": t.lager, "serial_no": "R3"}),
                201)["artikel"]
        ok(festschreiben(t.p, pruefung_von(t.p, a3["id"])["id"], ergebnis="einsatzbereit"))
        t.pos = {z["bezeichnung"]: z["id"] for z in p["bestandteile"]}
        a_id = t.pos["Platzhalter Bestandteil A"]
        kid = ok(beantragen(t.w, a3["id"], bestandteil_nummern=[{"bestandteil_id": a_id, "stueck": 2,
                                                                  "seriennummer": "AR-A2"}]), 201)["antrag"]["id"]
        ok(t.mv.put(f"/api/material/produkte/{t.pid}/bestandteile",
                    json={"bestandteile": [{"bezeichnung": "platzhalter  BESTANDTEIL a", "anzahl": 3}, umbenannt[1]]}))
        ok(bestaetigen(t.w, kid))
        assert _art_nummern(t, a3["id"])[0] == ["", "AR-A2", ""]
        # Umbenennen in einem Zug: Die neue Position bekommt eine neue Kennung (erst einfügen, dann löschen).
        beutel = {z["bezeichnung"]: z["id"] for z in ok(t.mv.get(f"/api/material/produkte/{t.pid}"))["produkt"][
            "bestandteile"]}["Platzhalter Beutel"]
        p = ok(t.mv.put(f"/api/material/produkte/{t.pid}/bestandteile",
                        json={"bestandteile": [LISTE[0], {"bezeichnung": "Platzhalter Hülle"}]}))["produkt"]
        assert {z["bezeichnung"]: z["id"] for z in p["bestandteile"]}["Platzhalter Hülle"] > beutel
    print("Kennung und Bezeichnung bestanden.")


# Herkunft: test_material_bestandteile::test_oberflaeche_statisch – der Teil des Servers (Stück-Text der Seriennummern).
# Pfeile, Hinweis bei doppelter Nummer, Menü „Mehr“ und die Texte der Oberfläche prüft der Ablauf katalog_bestandteile in
# test_mat_bestand_browser.py, die Journalbeschriftungen test_regeln_quelltext.py::test_journalfelder_in_beiden_sprachen.
def test_bestandteile_stueck_text():
    """Ein Stück einer Position mit mehreren heißt „Bezeichnung (Stück n von m)“ – trägt die Bezeichnung schon eine
    Klammer, „Bezeichnung – Stück n von m“."""
    from app.material.services.teilnummern import stueck_text
    assert stueck_text("Teil (rot)", 1, 2) == "Teil (rot) – Stück 1 von 2" and stueck_text("Teil", 2, 2) == "Teil (Stück 2 von 2)"
    print("Stück-Text bestanden.")


# --- 5. Artikellänge an der Kategorie -----------------------------------------------------------------------------------

def kategorie_mit(c, **d):
    r = c.post("/api/material/kategorien", json=d)
    assert r.status_code == 201, r.get_json()
    return r.json["kategorie"]


def laenge_aufbau(tmp):
    """Umgebung mit Katalog (katalog_grund: Gurte textil, Karabiner Metall) plus Kategorie „Seile“ (Häkchen „Artikel
    haben eine Länge“) mit Unterkategorie „Statikseile“ (ohne eigenes Häkchen) und dem Produkt „Seil Gamma“ darin;
    generisches Formular der Seile mit einem Längenpunkt und einem Ja/Nein-Punkt; Gliederung mit Lager."""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    kp = k["katalog"]
    seile = kategorie_mit(kp, name="Seile", parent_id=ids["psa"], default_material_kind="textil",
                          default_interval_months=12, items_have_length=True)["id"]
    statik = kategorie_mit(kp, name="Statikseile", parent_id=seile)["id"]
    r = kp.post("/api/material/produkte", json={"category_id": statik, "manufacturer": "Testwerk", "model": "Seil Gamma",
                                                "article_no": "SG-1", "material_kind": "textil", "lifetime_years": 10})
    assert r.status_code == 201, r.get_json()
    seil = r.json["produkt"]["id"]
    form = formular_neu(kp, {"kategorie_id": seile}, "Seilprüfung Platzhalter", [
        {"gruppe": "Maße", "text": "Testpunkt Seillänge", "art": "laenge"},
        {"gruppe": "Mantel", "text": "Testpunkt Mantel", "art": "yesno", "soll": "nein"}])
    f = pruef_formulare(kp, ids)
    gid, system = gliederung(k["adm"])
    lager = ordner(k["wart"], gid, "Lager Platzhalter")
    h = _heute()
    return SimpleNamespace(app=app, k=k, ids=ids, kp=kp, seile=seile, statik=statik, seil=seil, form=form, formulare=f,
                           gid=gid, system=system, lager=lager, w=k["wart"], p=k["pruefer"], adm=k["adm"],
                           herst=f"{h.year - 1}-03")


def laenge_csv(daten):
    text = daten.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    return rows[0], [dict(zip(rows[0], r)) for r in rows[1:]]


# Herkunft: test_material_laenge::test_haekchen_vererbt
def test_laenge_haekchen_vererbt():
    """Das Häkchen steht an der Kategorie und wirkt auf Unterkategorien (laenge_wirksam); die Produkte darin tragen
    laenge_moeglich; nur die Katalogpflege setzt es; es steht im Journal; weg ist weg – auch für die Unterkategorie."""
    with tempfile.TemporaryDirectory() as tmp:
        t = laenge_aufbau(tmp)
        kats = {k["id"]: k for k in t.kp.get("/api/material/kategorien").json["kategorien"]}
        assert kats[t.seile]["items_have_length"] is True and kats[t.seile]["laenge_wirksam"] is True
        assert kats[t.statik]["items_have_length"] is False and kats[t.statik]["laenge_wirksam"] is True
        assert kats[t.ids["gurte"]]["items_have_length"] is False and kats[t.ids["gurte"]]["laenge_wirksam"] is False
        assert t.kp.get(f"/api/material/produkte/{t.seil}").json["produkt"]["laenge_moeglich"] is True
        assert t.kp.get(f"/api/material/produkte/{t.ids['gurt']}").json["produkt"]["laenge_moeglich"] is False
        with t.app.app_context():
            from app.material.services import katalog
            assert katalog.laenge_wirksam(t.statik) and not katalog.laenge_wirksam(t.ids["karabiner"])
        # Nur die Katalogpflege; der Materialwart nicht.
        assert t.w.put(f"/api/material/kategorien/{t.seile}", json={"items_have_length": False}).status_code == 403
        # Journal und Wahrheitswerte („ja“, 1, true).
        j = zeilen(t.app, "SELECT after_json FROM mat_audit WHERE entity = 'category' AND entity_id = ? AND action = 'angelegt'",
                   (t.seile,))
        assert json.loads(j[0]["after_json"])["items_have_length"] == 1
        assert t.kp.put(f"/api/material/kategorien/{t.statik}", json={"items_have_length": "ja"}).json["kategorie"]["items_have_length"] is True
        assert t.kp.put(f"/api/material/kategorien/{t.statik}", json={"items_have_length": "vielleicht"}).status_code == 400
        assert t.kp.put(f"/api/material/kategorien/{t.statik}", json={"items_have_length": 0}).json["kategorie"]["items_have_length"] is False
        j = zeilen(t.app, "SELECT before_json, after_json FROM mat_audit WHERE entity = 'category' AND entity_id = ? "
                          "AND action = 'geaendert' ORDER BY id", (t.statik,))
        assert [json.loads(x["after_json"])["items_have_length"] for x in j] == [1, 0]
        # Häkchen an der Oberkategorie weg: die Unterkategorie verliert es mit.
        r = t.kp.put(f"/api/material/kategorien/{t.seile}", json={"items_have_length": False})
        assert r.status_code == 200 and r.json["kategorie"]["laenge_wirksam"] is False
        kats = {k["id"]: k for k in t.kp.get("/api/material/kategorien").json["kategorien"]}
        assert kats[t.statik]["laenge_wirksam"] is False
        assert t.kp.get(f"/api/material/produkte/{t.seil}").json["produkt"]["laenge_moeglich"] is False
    print("Häkchen mit Vererbung bestanden.")


def _kat(daten, *pfad):
    liste = daten["kategorien"]
    k = None
    for name in pfad:
        k = next(x for x in liste if x["name"] == name)
        liste = k.get("unterkategorien", [])
    return k


# Herkunft: test_material_laenge::test_katalogformat
def test_laenge_katalogformat():
    """Der Export schreibt „artikel_laenge“ an jede Kategorie; der Import liest es: true setzt, false nimmt weg, ein
    fehlender Schlüssel lässt es, wie es war (neu: false). Auch in einer reinen JSON-Datei."""
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        t = laenge_aufbau(tmp_a)
        daten = katalogjson(exportieren(t.kp))
        assert daten["version"] == 3                    # Format 3 seit dem Formular-Pool (Schritt 38)
        assert _kat(daten, "PSA gegen Absturz", "Seile")["artikel_laenge"] is True
        assert _kat(daten, "PSA gegen Absturz", "Seile", "Statikseile")["artikel_laenge"] is False
        assert _kat(daten, "PSA gegen Absturz", "Gurte")["artikel_laenge"] is False
        # Instanz B: der Export von A kommt an – mit dem Häkchen.
        app_b = make_app(tmp_b)
        from test_material import anmelden
        b = anmelden(app_b, "admin@example.org", "geheim123")
        roh = exportieren(t.kp)
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and not ber["fehler"], ber
        kats = {k["name"]: k for k in b.get("/api/material/kategorien").json["kategorien"]}
        assert kats["Seile"]["items_have_length"] is True and kats["Statikseile"]["laenge_wirksam"] is True
        assert kats["Gurte"]["items_have_length"] is False
        # Fehlender Schlüssel: unverändert (Seile behält es), neue Kategorie ohne Schlüssel: false.
        j = {"format": "stroemis-material-katalog", "version": 2, "kategorien": [
            {"name": "PSA gegen Absturz", "unterkategorien": [{"name": "Seile", "norm": "Platzhalter-Norm"},
                                                              {"name": "Bandschlingen Platzhalter"}]}],
             "produkte": [], "formulare": []}
        ber = importieren(b, json.dumps(j).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"], ber
        kats = {k["name"]: k for k in b.get("/api/material/kategorien").json["kategorien"]}
        assert kats["Seile"]["items_have_length"] is True and kats["Seile"]["norm"] == "Platzhalter-Norm"
        assert kats["Bandschlingen Platzhalter"]["items_have_length"] is False
        # false nimmt es weg, true setzt es (auch an der Unterkategorie).
        j["kategorien"][0]["unterkategorien"] = [{"name": "Seile", "artikel_laenge": False,
                                                 "unterkategorien": [{"name": "Statikseile", "artikel_laenge": True}]}]
        ber = importieren(b, json.dumps(j).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"] and ber["kategorien"]["geaendert"] == 2, ber
        kats = {k["name"]: k for k in b.get("/api/material/kategorien").json["kategorien"]}
        assert kats["Seile"]["items_have_length"] is False and kats["Statikseile"]["items_have_length"] is True
        assert kats["Seile"]["laenge_wirksam"] is False and kats["Statikseile"]["laenge_wirksam"] is True
        # null wie ein fehlender Schlüssel (Prüfung der Länge, V8): Statikseile behält das Häkchen.
        j["kategorien"][0]["unterkategorien"] = [{"name": "Seile", "unterkategorien": [
            {"name": "Statikseile", "artikel_laenge": None}]}]
        ber = importieren(b, json.dumps(j).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"], ber
        kats = {k["name"]: k for k in b.get("/api/material/kategorien").json["kategorien"]}
        assert kats["Statikseile"]["items_have_length"] is True
        # Ein Wert, der kein Wahrheitswert ist: Fehlerzeile, nichts gespeichert.
        j["kategorien"][0]["unterkategorien"] = [{"name": "Seile", "artikel_laenge": "lang"}]
        ber = importieren(b, json.dumps(j).encode(), False, "katalog.json")
        assert not ber["gespeichert"] and any("Artikel haben eine Länge" in f for f in ber["fehler"]), ber
    print("Katalogformat bestanden.")


# Herkunft: test_material_laenge::test_csv_und_import
def test_laenge_csv_und_import():
    """CSV: Spalte „Länge (m)“ hinter „Lebensende“ mit „57,5“ (leer ohne Länge). Bestandsimport: Spalte „Länge“ wird
    erkannt (Feld laenge), „60,5“ und „12.0“ kommen an, bei einer Kategorie ohne Länge nur als Hinweis und in der
    Bemerkung, Unlesbares ebenso; die Nacharbeits-CSV führt die Spalte."""
    with tempfile.TemporaryDirectory() as tmp:
        t = laenge_aufbau(tmp)
        from app.material.services import export
        a = neuer_artikel(t.w, t.seil, t.lager, manufactured_on=t.herst, serial_no="SL-1", length_m="57,5")
        hms = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="HB-1")
        r = t.w.get(f"/materialablage/export/{t.lager}.csv")
        assert r.status_code == 200
        kopf, rows = laenge_csv(r.data)
        assert kopf == list(export.ARTIKEL_SPALTEN) and kopf[kopf.index("Lebensende") + 1] == "Länge (m)", kopf
        assert kopf[kopf.index("Länge (m)") + 1] == "Bemerkung"
        z = {x["Inventarnummer"]: x for x in rows}
        assert z[a["inventory_no"]]["Länge (m)"] == "57,5" and z[hms["inventory_no"]]["Länge (m)"] == "", z
        # Bestandsimport.
        kopfzeile = ["Hersteller", "Modell", "Artikelnummer", "Seriennummer", "Herstelldatum", "Länge"]
        daten = csv_bytes([kopfzeile,
                           ["Testwerk", "Seil Gamma", "SG-1", "IM-1", "03/2024", "60,5"],
                           ["Testwerk", "Seil Gamma", "SG-1", "IM-2", "03/2024", "12.0"],
                           ["Testwerk", "Seil Gamma", "SG-1", "IM-3", "03/2024", "lang"],
                           ["Testwerk", "HMS Beta", "HB-7", "IM-4", "", "3"],
                           ["Testwerk", "Seil Gamma", "SG-1", "IM-5", "03/2024", ""]])
        b = ok(probelauf(t.w, t.lager, daten, "laengen.csv"))
        assert [s["zuordnung"] for s in b["spalten"]][-1] == "laenge", b["spalten"]
        assert any(f["feld"] == "laenge" and f["text"] == "Länge (m)" for f in b["felder"])
        z = nach_nr(b)
        assert all(z[n]["status"] == "uebernehmbar" for n in (2, 3, 4, 5, 6)), {n: z[n]["status"] for n in z}
        assert any("unlesbar" in h for h in z[4]["hinweise"]), z[4]
        assert any("keine Länge vorgesehen" in h for h in z[5]["hinweise"]), z[5]
        assert not z[2]["hinweise"] or not any("Länge" in h for h in z[2]["hinweise"]), z[2]
        b = ok(uebernehmen(t.w, t.lager, daten, "laengen.csv"), 201)
        assert b["import"]["angelegt"] == 5 and b["zahlen"]["angelegt"] == 5, b["zahlen"]
        nach_serie = {r["serial_no"]: r for r in zeilen(t.app, "SELECT serial_no, length_m, notes FROM mat_item")}
        assert nach_serie["IM-1"]["length_m"] == 60.5 and nach_serie["IM-2"]["length_m"] == 12.0
        assert nach_serie["IM-3"]["length_m"] is None and "Länge laut Liste: lang" in nach_serie["IM-3"]["notes"]
        assert nach_serie["IM-4"]["length_m"] is None and "Länge laut Liste: 3" in nach_serie["IM-4"]["notes"]
        assert nach_serie["IM-5"]["length_m"] is None and "Länge" not in nach_serie["IM-5"]["notes"]
        # „Länge: …“ landet nicht mehr als Bemerkungstitel; „Seillänge (m)“ wird ebenso erkannt.
        from app.material.services import bestandsimport
        assert bestandsimport.erkennen("Seillänge (m)")[0] == "laenge" and bestandsimport.erkennen("Länge")[0] == "laenge"
        assert bestandsimport.erkennen("Farbe")[0] == "bemerkung"
        assert ("Länge (m)", "laenge") in bestandsimport.NACHARBEIT_SPALTEN
    print("CSV und Bestandsimport bestanden.")


# Herkunft: test_material_laenge::test_import_einheiten
def test_laenge_import_einheiten():
    """B5/V6: „Länge (cm)“ und andere Einheiten werden nicht als Meter gelesen (Hinweis, Bemerkung), „1.200“ ist
    mehrdeutig (Hinweis), „50 m“ und „50m“ sind Meter."""
    with tempfile.TemporaryDirectory() as tmp:
        t = laenge_aufbau(tmp)
        from app.material.services import bestandsimport
        assert bestandsimport.erkennen("Länge (cm)")[0] == "laenge"
        assert [bestandsimport.laenge_einheit(x) for x in ("Länge (cm)", "Länge [mm]", "Länge in ft", "Länge (Fuß)",
                                                             "Länge in m", "Länge (m)", "Seillänge")] == \
            ["cm", "mm", "ft", "Fuß", None, None, None]
        daten = csv_bytes([["Hersteller", "Modell", "Artikelnummer", "Seriennummer", "Herstelldatum", "Länge (cm)"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-1", "03/2024", "3000"]])
        z = nach_nr(ok(probelauf(t.w, t.lager, daten, "cm.csv")))
        assert any("in cm – bitte in Metern" in h for h in z[2]["hinweise"]), z[2]
        daten = csv_bytes([["Hersteller", "Modell", "Artikelnummer", "Seriennummer", "Herstelldatum", "Länge"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-2", "03/2024", "1.200"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-3", "03/2024", "50 m"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-4", "03/2024", "50,5m"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-5", "03/2024", "12 ft"]])
        z = nach_nr(ok(probelauf(t.w, t.lager, daten, "m.csv")))
        assert any("mehrdeutig" in h for h in z[2]["hinweise"]), z[2]
        assert not any("Länge" in h for h in z[3]["hinweise"] + z[4]["hinweise"]), (z[3], z[4])
        assert any("in ft" in h for h in z[5]["hinweise"]), z[5]
        b = ok(uebernehmen(t.w, t.lager, daten, "m.csv"), 201)
        assert b["import"]["angelegt"] == 4, b
        nach_serie = {r["serial_no"]: r for r in zeilen(t.app, "SELECT serial_no, length_m, notes FROM mat_item")}
        assert nach_serie["EH-2"]["length_m"] is None and "Länge laut Liste: 1.200" in nach_serie["EH-2"]["notes"]
        assert nach_serie["EH-3"]["length_m"] == 50.0 and nach_serie["EH-4"]["length_m"] == 50.5
        assert nach_serie["EH-5"]["length_m"] is None and "Länge laut Liste: 12 ft" in nach_serie["EH-5"]["notes"]
    print("Einheiten im Bestandsimport bestanden.")


# Herkunft: test_material_laenge::test_trennung
def test_laenge_trennung():
    """Fremde Artikel antworten wie unbekannte (404), auch beim Setzen einer Länge; die Länge eines fremden Artikels
    steht in keiner Antwort."""
    with tempfile.TemporaryDirectory() as tmp:
        t = laenge_aufbau(tmp)
        fremd_gid, _ = gliederung(t.adm, "OG Nachbarstadt", standard=False)
        fremd = neuer_artikel(t.adm, t.seil, fremd_gid, manufactured_on=t.herst, serial_no="FR-1", length_m="40")
        unbekannt = t.w.put(f"{ART}/999999", json={"length_m": "41"})
        r = t.w.put(f"{ART}/{fremd['id']}", json={"length_m": "41"})
        assert r.status_code == unbekannt.status_code == 404 and r.get_json() == unbekannt.get_json(), r.get_json()
        assert t.w.get(f"{ART}/{fremd['id']}").status_code == 404
        assert zeilen(t.app, "SELECT length_m FROM mat_item WHERE id = ?", (fremd["id"],))[0]["length_m"] == 40.0
        assert "40,0" not in t.w.get(f"/materialablage/export/{t.lager}.csv").get_data(as_text=True)
    print("Trennung bestanden.")


# --- 6. Produkt am Artikel ändern ---------------------------------------------------------------------------------------

def wechsel(c, iid, pid, **d):
    return c.put(f"{ART}/{iid}", json=dict(d, product_id=pid))


def artikel(c, iid):
    return ok(c.get(f"{ART}/{iid}"))["artikel"]


def pruefen(c, iid, ergebnis="einsatzbereit", **d):
    """Eine Prüfung beginnen und festschreiben (gemeldete Mängel abgehakt) – liefert die Prüfung."""
    r = starten(c, iid)
    assert r.status_code in (200, 201), r.get_json()
    pr = r.json["pruefung"]
    if ergebnis == "einsatzbereit":
        d.setdefault("maengel_gesehen", [m["id"] for m in pr["maengel"]])
    else:
        d.setdefault("grund", "Testgrund")
    r = festschreiben(c, pr["id"], ergebnis=ergebnis, **d)
    assert r.status_code == 200, r.get_json()
    return r.json["pruefung"]


def wechsel_aufbau(tmp):
    """zwei_gliederungen, dazu das Metallprodukt „Rolle Gamma“ (Karabiner) und in lager_a ein freier HMS F."""
    t = zwei_gliederungen(tmp)
    rolle = produkt_anlegen(t.k["katalog"], category_id=t.ids["karabiner"], model="Rolle Gamma", article_no="RG-1",
                        material_kind="metall_hardware", interval_months=12)
    t.rolle = rolle
    t.f = neuer_artikel(t.wart_a, t.ids["hms"], t.lager_a, serial_no="FREI-A-1")
    return t


def journal_paare(app, iid, aktion):
    return [(json.loads(r["before_json"] or "null"), json.loads(r["after_json"] or "null")) for r in zeilen(
        app, "SELECT before_json, after_json FROM mat_audit WHERE entity = 'item' AND entity_id = ? AND action = ? "
             "ORDER BY id", (iid, aktion))]


# Herkunft: test_material_produktwechsel::test_regeln
def test_produktwechsel_regeln():
    """Rechte, offener Entwurf, festgeschriebene Prüfung, DEMO-Grenze, Seriennummer je Produkt; produkt_aenderbar in der
    Artikelantwort."""
    from app.material.services import bestand
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = wechsel_aufbau(tmp)
        app, w, p = t.app, t.wart_a, t.k["pruefer"]
        f = t.f["id"]
        assert artikel(w, f)["produkt_aenderbar"] is True
        # Rechte: verwalten an der Heimat – Führungskraft und Prüfer lesen bzw. prüfen nur (403), B sieht A nicht (404).
        assert wechsel(t.k["fuehrung"], f, t.rolle).status_code == 403
        assert wechsel(p, f, t.rolle).status_code == 403
        assert wechsel(t.wart_b, f, t.rolle).status_code == 404
        # Offener Entwurf: erst festschreiben oder verwerfen.
        pr = ok(starten(p, f), 201)["pruefung"]
        r = wechsel(w, f, t.rolle)
        assert r.status_code == 409 and r.json["error"].endswith(bestand.PRODUKT_ENTWURF), r.get_json()
        assert artikel(w, f)["produkt_aenderbar"] is True          # das Feld bleibt, der Dialog sagt es am Feld
        assert p.delete(f"/api/material/pruefungen/{pr['id']}", headers=H).status_code == 200
        # Ungeprüft: der Wechsel geht (Metall → Metall), Journal mit Namen und Artikelnummer.
        ok(wechsel(w, f, t.rolle))
        a = artikel(w, f)
        assert a["product_id"] == t.rolle and a["produkt"]["model"] == "Rolle Gamma", a["produkt"]
        [(vorher, nachher)] = journal_paare(app, f, "produkt_geaendert")
        assert (vorher["product_id"], nachher["product_id"]) == (t.ids["hms"], t.rolle), (vorher, nachher)
        assert vorher["produkt"] == "Testwerk HMS Beta (HB-7)" and nachher["produkt"] == "Testwerk Rolle Gamma (RG-1)"
        assert not journal_paare(app, f, "geaendert")
        # Zurück und andere Felder im selben Speichern: ein Eintrag „produkt_geaendert“ mit allen Feldern.
        ok(wechsel(w, f, t.ids["hms"], notes="Platzhalter-Bemerkung"))
        vorher, nachher = journal_paare(app, f, "produkt_geaendert")[-1]
        assert nachher["notes"] == "Platzhalter-Bemerkung" and nachher["product_id"] == t.ids["hms"], nachher
        # Seriennummer je Produkt: Gibt es sie beim neuen Produkt schon, 409 mit der Inventarnummer.
        andere = neuer_artikel(w, t.rolle, t.lager_a, serial_no="FREI-A-1")
        r = wechsel(w, andere["id"], t.ids["hms"])
        assert r.status_code == 409 and t.f["inventory_no"] in r.json["error"], r.get_json()
        # DEMO-Grenze: ein echter Artikel wechselt nicht auf ein DEMO-Produkt (er würde DEMO).
        demo_p = produkt_anlegen(t.k["katalog"], category_id=t.ids["karabiner"], model="Demo-Rolle Platzhalter",
                             material_kind="metall_hardware", interval_months=12)
        sql(app, "UPDATE mat_product SET demo = 1 WHERE id = ?", (demo_p,))
        r = wechsel(w, f, demo_p)
        assert r.status_code == 409 and r.json["error"] == bestand.PRODUKT_DEMO, r.get_json()
        # Festgeschrieben: das Produkt steht fest – 409 im Dienst, der Trigger fängt den Rest; das Feld ist weg.
        pruefen(p, f)
        assert artikel(w, f)["produkt_aenderbar"] is False
        r = wechsel(w, f, t.rolle)
        assert r.status_code == 409 and r.json["error"] == bestand.PRODUKT_FEST, r.get_json()
        assert artikel(w, f)["product_id"] == t.ids["hms"]
    print("Regeln des Produktwechsels bestanden.")


# Herkunft: test_material_produktwechsel::test_folgen
def test_produktwechsel_folgen():
    """Was der Wechsel nachzieht: Lebensende (aus der Lebensdauer des neuen Produkts bzw. weg), Länge (weg ohne
    vorgesehene Länge – mit Journal), Fälligkeit (kürzeres Intervall rückt sie vor), Rückrufe (produktbezogen, im
    Journal), Durchgang und Meine PSA unverändert, Lebenslauf-PDF und Journalbeschriftung."""
    from app.material.services import beschriftung
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = laenge_aufbau(tmp)
        app, w, kp = t.app, t.w, t.kp
        h = _heute()
        # Platzhalter-Produkte: textil mit kürzerer Lebensdauer, Metall mit kürzerem Intervall.
        gurt_kurz = produkt_anlegen(kp, category_id=t.ids["gurte"], model="Gurt Kurz", article_no="GK-1",
                                material_kind="textil", lifetime_years=5)
        hms_kurz = produkt_anlegen(kp, category_id=t.ids["karabiner"], model="HMS Kurz", article_no="HK-1",
                               material_kind="metall_hardware", interval_months=3)
        # Ein Seil mit Länge (textil, 10 Jahre, Kategorie mit Länge).
        seil = neuer_artikel(w, t.seil, t.lager, serial_no="SEIL-PW-1", manufactured_on=t.herst, length_m="50,0")
        assert seil["length_m"] == 50.0 and seil["retire_by"].startswith(str(int(t.herst[:4]) + 10)), seil
        # Durchgang über das Lager und eine Person, der das Seil zugeordnet ist.
        rid = ok(w.post("/api/material/durchgaenge", json={"folder_id": t.lager, "titel": "Platzhalter-Durchgang"}),
                 201)["durchgang"]["id"]
        person, person_id = neues_konto(app, "person_pw@example.org", name="Person Platzhalter", stufe=0)
        ok(w.put(f"{ART}/{seil['id']}/zuordnung", json={"user_id": person_id}))
        # Rückrufe: einer am Seil-Produkt, einer am neuen Gurt-Produkt (alle Artikel).
        rr_alt = ok(kp.post(f"/api/material/produkte/{t.seil}/rueckrufe", json={"title": "Platzhalter-Rückruf Seil",
                                                                                 "mail": False}), 201)["rueckruf"]["id"]
        rr_neu = ok(kp.post(f"/api/material/produkte/{gurt_kurz}/rueckrufe", json={"title": "Platzhalter-Rückruf Gurt",
                                                                                     "mail": False}), 201)["rueckruf"]["id"]
        assert [r["id"] for r in artikel(w, seil["id"])["rueckrufe"]] == [rr_alt]
        # Seil → Gurt Kurz (textil, 5 Jahre, Kategorie ohne Länge): Lebensende neu, Länge weg, Rückruf gewechselt.
        ok(wechsel(w, seil["id"], gurt_kurz, length_m="50,0"))
        a = artikel(w, seil["id"])
        assert a["retire_by"].startswith(str(int(t.herst[:4]) + 5)) and a["length_m"] is None, a
        assert [r["id"] for r in a["rueckrufe"]] == [rr_neu], a["rueckrufe"]
        [(vorher, nachher)] = journal_paare(app, seil["id"], "produkt_geaendert")
        assert vorher["length_m"] == 50.0 and nachher["length_m"] is None, (vorher, nachher)
        assert vorher["retire_by"] != nachher["retire_by"], (vorher, nachher)
        assert nachher["rueckruf_neu"] == [f"Platzhalter-Rückruf Gurt (Nr. {rr_neu})"], nachher
        assert nachher["rueckruf_nicht_mehr"] == [f"Platzhalter-Rückruf Seil (Nr. {rr_alt})"], nachher
        # Durchgang und Zuordnung bleiben; Meine PSA zeigt das neue Produkt.
        assert a["durchgang"] and a["durchgang"]["id"] == rid and a["zugeordnet"]["name"] == "Person Platzhalter", a
        karten = ok(person.get("/api/material/meine-psa"))["artikel"]
        assert [k["produkt"]["model"] for k in karten if k["id"] == seil["id"]] == ["Gurt Kurz"], karten
        # Gurt Kurz → HMS Kurz (Metall, 3 Monate): Lebensende weg, die Fälligkeit rückt auf heute + 3 Monate vor.
        due_vorher = a["next_due_on"]
        ok(wechsel(w, seil["id"], hms_kurz))
        a = artikel(w, seil["id"])
        assert a["retire_by"] is None and a["intervall"]["monate"] == 3, a
        assert a["next_due_on"] < due_vorher and a["next_due_on"] <= f"{h.year + 1}-{h.month:02d}-31", a["next_due_on"]
        assert journal_paare(app, seil["id"], "faelligkeit"), "Fälligkeit nicht vorgezogen"
        # Beschriftung: „Produkt geändert“, Feld „Produkt“ ohne die technische Kennung – Oberfläche wie PDF.
        e = next(x for x in a["journal"] if x["action"] == "produkt_geaendert")
        zeile = beschriftung.journal_zeilen([e])[0]
        assert zeile["aktion"] == "Produkt geändert", zeile
        felder = {f["feld"]: (f["vorher"], f["nachher"]) for f in zeile["felder"]}
        assert felder["Produkt"] == ("Testwerk Gurt Kurz (GK-1)", "Testwerk HMS Kurz (HK-1)"), felder
        assert "Lebensende" in felder and not any(f.startswith("Produkt") and f != "Produkt" for f in felder), felder
        assert sum(1 for f in zeile["felder"] if f["feld"] == "Produkt") == 1, zeile["felder"]
        # Lebenslauf-PDF nennt den Wechsel.
        r = w.get(f"/materialablage/artikel/{seil['id']}/lebenslauf.pdf")
        assert r.status_code == 200 and r.data.startswith(b"%PDF")
        pfad = os.path.join(tmp, "lebenslauf.pdf")
        with open(pfad, "wb") as fh:
            fh.write(r.data)
        text = " ".join(" ".join(s.split()) for s in pdf_seiten(pfad))
        assert "Produkt geändert" in text and "Testwerk HMS Kurz (HK-1)" in text, text[-1500:]
        # Textil ohne Herstelldatum geht nicht: Ein Metallartikel ohne Herstellung wechselt nicht auf textil (400).
        m = neuer_artikel(w, t.ids["hms"], t.lager, serial_no="HMS-PW-1")
        r = wechsel(w, m["id"], t.ids["gurt"])
        assert r.status_code == 400 and "Herstelldatum" in r.json["error"], r.get_json()
        ok(wechsel(w, m["id"], t.ids["gurt"], manufactured_on=t.herst))
        assert artikel(w, m["id"])["retire_by"].startswith(str(int(t.herst[:4]) + 10))
    print("Folgen des Produktwechsels bestanden.")


# --- 7. Prüfformulare im Katalogaustausch (Format 3, alte Formate, Sicherheit) ------------------------------------------

JA = [{"text": "Platzhalter Ja", "art": "yesno", "soll": "ja"}]


def geltend_alle(c):
    """Je Produkt (Modell) das geltende Formular als (Titel, Art, Prüfpunkte)."""
    out = {}
    for p in c.get(f"{API}/produkte?pro_seite=200").json["produkte"]:
        f = c.get(f"{API}/produkte/{p['id']}").json["produkt"]["formular"]
        punkte = [x["text"] for x in c.get(f"{API}/formulare/{f['id']}").json["formular"]["punkte"]] if f else None
        out[p["model"]] = (f["title"], f["art"], punkte) if f else None
    return out


def transfer_quelle(tmp):
    """Instanz A (dev): Gurte mit Standard „Gurtprüfung“, dem Gurt zugewiesen (Z3); Karabiner mit einem aktiven
    DEMO-Platzhalter als Standard, HMS ausdrücklich zugewiesen; ein Entwurf ohne aktive Version; eine DEMO-Kategorie mit
    eigenem Formular."""
    app, k = umgebung(tmp)
    kp = k["katalog"]
    ids = katalog_grund(k["adm"])
    ids["f1"], ids["f1v"] = pool_neu(kp, ids["gurte"], "Gurtprüfung", [
        {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Gurt", "art": "yesno", "soll": "nein"},
        {"text": "Platzhalter Bemerkung", "art": "text", "pflicht": False}])
    zugewiesen(kp, ids["f1"], kategorien=[ids["gurte"]], produkte=[ids["gurt"]])
    with app.test_request_context():
        from flask import g

        from app.material.services import katalog
        g.mat_akteur = "Test"
        pf, vid = katalog.pool_anlegen({"kategorie_id": ids["karabiner"], "titel": "DEMO – Platzhalter Karabiner",
                                        "punkte": [{"text": "DEMO Ja/Nein-Punkt (Platzhalter)", "art": "yesno",
                                                    "soll": "ja"}]}, demo=True)
        katalog.formular_aktivieren(vid)
        ids["f2"], ids["f2v"] = pf, vid
        demo = katalog.kategorie_anlegen({"name": "DEMO Bereich"}, demo=True)
        pd, vd = katalog.pool_anlegen({"kategorie_id": demo, "titel": "Nur DEMO", "punkte": JA})
        katalog.formular_aktivieren(vd)
        katalog.zuweisung_setzen(pd, {"kategorien": [demo]})
    zugewiesen(kp, ids["f2"], kategorien=[ids["karabiner"]], produkte=[ids["hms"]])
    ids["f3"], _ = pool_neu(kp, ids["karabiner"], "Entwurf Karabiner", aktivieren=False)
    return app, k, ids


# Herkunft: test_material_formular_transfer::test_export
def test_transfer_export():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids = transfer_quelle(tmp)
        kp = k["katalog"]
        roh = exportieren(kp)
        daten = katalogjson(roh)
        assert daten["version"] == 3
        f = {x["titel"]: x for x in daten["formulare"]}
        assert set(f) == {"Gurtprüfung", "DEMO – Platzhalter Karabiner"}, set(f)            # E1, DEMO-Kategorie draußen
        assert f["Gurtprüfung"]["kategorie"] == ["PSA gegen Absturz", "Gurte"] and len(f["Gurtprüfung"]["uid"]) == 32
        assert [x["kategorie"] for x in f["Gurtprüfung"]["standard_fuer"]] == [["PSA gegen Absturz", "Gurte"]]
        assert [x["modell"] for x in f["Gurtprüfung"]["zugewiesen"]] == ["Gurt Alpha"]
        assert [x["modell"] for x in f["DEMO – Platzhalter Karabiner"]["zugewiesen"]] == ["HMS Beta"]
        assert set(f["Gurtprüfung"]) == {"uid", "kategorie", "kategorie_uid", "titel", "punkte", "standard_fuer",
                                         "zugewiesen"}
        # Kein Journal, keine Konten, keine Zeiten der Bearbeitung – weder in katalog.json noch im Bericht.
        import io
        import zipfile
        with zipfile.ZipFile(io.BytesIO(roh)) as z:
            bericht = z.read("bericht.txt").decode()
        for text in (json.dumps(daten, ensure_ascii=False), bericht):
            for wort in ("@example", "created", "updated", "user", "journal", "audit", "angelegt_von", "Migration",
                         "Katalogimport (", "Admin"):
                assert wort not in text, (wort, text[:2000])
        assert "„Gurtprüfung“ – PSA gegen Absturz / Gurte – Standard für 1 Kategorie, 1 Produkt zugewiesen" in bericht, bericht
        assert "„DEMO – Platzhalter Karabiner“" in bericht and "[auf dieser Instanz DEMO, Platzhalter]" in bericht, bericht
        assert "Nicht im Export: 1 Prüfformulare ohne aktive Version." in bericht, bericht
    print("Export bestanden.")


# Herkunft: test_material_formular_transfer::test_import_und_rundlauf
def test_transfer_import_und_rundlauf():
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        app_a, k, ids = transfer_quelle(tmp_a)
        kp = k["katalog"]
        roh = exportieren(kp)
        app_b, kb = umgebung(tmp_b)
        b = kb["katalog"]
        # Frischer Stand: leere Instanz. Probelauf schreibt nichts, der echte Lauf alles.
        ber = importieren(b, roh, True)
        assert not ber["fehler"] and not ber["gespeichert"] and ber["formulare"]["neu"] == 2, ber
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and not ber["fehler"], ber
        assert ber["formulare"] == {"neu": 2, "unveraendert": 0} and ber["zuweisungen"]["neu"] == 4, ber
        # Gleiches Formular je Produkt (Titel, Art, Prüfpunkte) – nur ohne „DEMO“ vorn im Titel.
        from app.material.services.importer import ohne_demo
        a_stand, b_stand = geltend_alle(kp), geltend_alle(b)
        assert b_stand == {m: (ohne_demo(v[0]), v[1], v[2]) if v else None for m, v in a_stand.items()}, (a_stand,
                                                                                                         b_stand)
        with app_b.app_context():
            from app import db
            assert db.query("SELECT COUNT(*) AS n FROM mat_form WHERE demo = 1", one=True)["n"] == 0
            assert db.query("SELECT COUNT(*) AS n FROM mat_formular WHERE demo = 1", one=True)["n"] == 0
            assert db.query("SELECT COUNT(*) AS n FROM mat_category WHERE demo = 1", one=True)["n"] == 0
            assert sorted(r["title"] for r in db.query("SELECT title FROM mat_form WHERE active = 1")) == [
                "Gurtprüfung", "Platzhalter Karabiner"]
            uids_b = {r["uid"] for r in db.query("SELECT uid FROM mat_formular")}
        with app_a.app_context():
            from app import db
            assert uids_b == {r["uid"] for r in db.query("SELECT uid FROM mat_formular WHERE id IN (?, ?)",
                                                         (ids["f1"], ids["f2"]))}
        # Zweiter Import: nichts.
        ber = importieren(b, roh, False)
        assert ber["formulare"] == {"neu": 0, "unveraendert": 2} and ber["zuweisungen"] == {
            "neu": 0, "geloest": 0, "unveraendert": 4}, ber
        assert not ber["aenderungen"], ber["aenderungen"]

        # E2: Die Datei ist maßgeblich. In B: (a) ein eigenes Formular für HMS, (b) „Gurtprüfung“ zusätzlich an ein Produkt
        # nur hier, (c) ein eigenes Formular an einem eigenen Produkt, (d) ein anderer Standard für Gurte.
        bk = {x["name"]: x["id"] for x in b.get(f"{API}/kategorien").json["kategorien"]}
        bp = {x["model"]: x["id"] for x in b.get(f"{API}/produkte?pro_seite=200").json["produkte"]}
        nur_b = produkt_neu(b, bk["Gurte"], "Nur hier", "NH-1")
        nur_b2 = produkt_neu(b, bk["Karabiner"], "Nur hier 2", "NH-2")
        fb, _ = pool_neu(b, bk["Karabiner"], "Eigen Karabiner")
        zugewiesen(b, fb, produkte=[bp["HMS Beta"], nur_b2])                          # (a) und (c)
        f1_b = next(f["id"] for x in b.get(f"{API}/formular-pool").json["kategorien"] for f in x["formulare"]
                    if f["titel"] == "Gurtprüfung")
        zugewiesen(b, f1_b, kategorien=[bk["Gurte"]], produkte=[bp["Gurt Alpha"], nur_b])   # (b)
        fb3, _ = pool_neu(b, bk["Gurte"], "Eigen Gurte")
        zugewiesen(b, fb3, kategorien=[bk["Gurte"]])                                  # (d)
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and not ber["fehler"], ber
        assert ber["zuweisungen"]["geloest"] == 1 and ber["zuweisungen"]["neu"] == 2, ber    # (b) gelöst, (a)+(d) zurück
        jetzt = geltend_alle(b)
        assert jetzt["HMS Beta"][0] == "Platzhalter Karabiner" and jetzt["Nur hier 2"][0] == "Eigen Karabiner"
        assert jetzt["Nur hier"] == ("Gurtprüfung", "standard", jetzt["Nur hier"][2])        # über den Standard
        with app_b.app_context():
            from app import db
            assert not db.query("SELECT 1 FROM mat_formular_zuweisung WHERE product_id = ?", (nur_b,))
        assert any("nicht mehr zugewiesen" in z for z in ber["aenderungen"]), ber["aenderungen"]

        # Eine laufende Prüfung in B behält ihre Version; neuer Titel in A → neue Version in B (gleiches Formular, E3).
        gid, _ = gliederung(kb["wart"])
        art = neuer_artikel(kb["wart"], bp["Gurt Alpha"], gid, manufactured_on="2025-01")
        pr = starten(kb["pruefer"], art["id"])
        assert pr.status_code in (200, 201), pr.get_json()
        alt_v = pr.json["pruefung"]["formular"]["id"]
        r = kp.post(f"{API}/formulare", json={"formular_id": ids["f1"], "vorlage_id": ids["f1v"],
                                              "titel": "Gurtprüfung (neu)"})
        assert r.status_code == 201 and kp.post(f"{API}/formulare/{r.json['formular']['id']}/aktivieren",
                                                json={}).status_code == 200
        ber = importieren(b, exportieren(kp), False)
        assert ber["formulare"] == {"neu": 1, "unveraendert": 1}, ber
        assert geltend_alle(b)["Gurt Alpha"][0] == "Gurtprüfung (neu)"
        assert kb["pruefer"].get(f"{API}/pruefungen/{pr.json['pruefung']['id']}").json["pruefung"]["formular"]["id"] == alt_v
        with app_b.app_context():
            from app import db
            assert db.query("SELECT COUNT(*) AS n FROM mat_formular", one=True)["n"] == 4      # 2 aus A, 2 nur hier
    print("Import und Rundlauf bestanden.")


# Herkunft: test_material_formular_transfer::test_titelabgleich_und_demo_der_datei
def test_transfer_titelabgleich_und_demo_der_datei():
    """E3 ohne uid: ein gleichnamiges Formular in derselben Heimat übernimmt die uid der Datei (Journal); ein Feld
    „demo“ der Datei zählt nicht; „DEMO-“ und „DEMO “ vorn fallen weg."""
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        ids = katalog_grund(c)
        pf, _ = pool_neu(c, ids["gurte"], "Gurtprüfung", JA)
        datei = {"format": "stroemis-material-katalog", "version": 3, "demo": True,
                 "kategorien": [{"name": "PSA gegen Absturz", "unterkategorien": [{"name": "Gurte"}]}],
                 "formulare": [{"uid": "a" * 32, "kategorie": ["PSA gegen Absturz", "Gurte"], "titel": "DEMO-Gurtprüfung",
                                "punkte": JA, "standard_fuer": [{"kategorie": ["PSA gegen Absturz", "Gurte"]}]},
                               {"uid": "b" * 32, "kategorie": ["PSA gegen Absturz", "Karabiner"],
                                "titel": "DEMO Karabiner neu", "demo": True, "punkte": JA}]}
        ber = importieren(c, json.dumps(datei).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"], ber
        assert ber["formulare"] == {"neu": 1, "unveraendert": 1}, ber
        with app.app_context():
            from app import db
            rows = {r["uid"]: r for r in db.query("SELECT * FROM mat_formular")}
            assert rows["a" * 32]["id"] == pf and rows["a" * 32]["demo"] == 0
            assert rows["b" * 32]["demo"] == 0
            assert {r["title"] for r in db.query("SELECT title FROM mat_form")} == {"Gurtprüfung", "Karabiner neu"}
            assert db.query("SELECT COUNT(*) AS n FROM mat_category WHERE demo = 1", one=True)["n"] == 0
            assert db.query("SELECT 1 FROM mat_audit WHERE entity = 'formular' AND entity_id = ? AND action = 'geaendert' "
                            "AND after_json LIKE ?", (pf, f'%{"a" * 32}%'))
        assert c.get(f"{API}/produkte/{ids['gurt']}").json["produkt"]["formular"]["title"] == "Gurtprüfung"
    print("Titelabgleich und DEMO der Datei bestanden.")


# Herkunft: test_material_formular_transfer::test_alte_formate
def test_transfer_alte_formate():
    """Format 1/2: „kategorie“ → Standard, „produkt“ → zugewiesen (Heimat: die Kategorie des Produkts), „aktivieren“:
    false nur als Version, „formular_von“ → Zuweisung an das Formular der Quelle, leerer Titel → „Prüfformular <Ziel>“."""
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = anmelden(app, "admin@example.org", "geheim123")
        ids = katalog_grund(c)
        hms2 = produkt_neu(c, ids["karabiner"], "HMS Zwei", "HZ-2")
        produkt = {"hersteller": "Testwerk", "modell": "HMS Beta", "artikelnummer": "HB-7"}
        datei = {"format": "stroemis-material-katalog", "version": 2,
                 "produkte": [{"kategorie": ["PSA gegen Absturz", "Karabiner"], "hersteller": "Testwerk",
                               "modell": "HMS Zwei", "artikelnummer": "HZ-2", "materialart": "metall_hardware",
                               "intervall_monate": 12, "formular_von": produkt}],
                 "formulare": [{"kategorie": ["PSA gegen Absturz", "Gurte"], "titel": "", "punkte": JA},
                               {"produkt": produkt, "titel": "Spezifisch HMS", "punkte": JA},
                               {"kategorie": ["PSA gegen Absturz", "Karabiner"], "titel": "Nur Entwurf",
                                "aktivieren": False, "punkte": JA}]}
        ber = importieren(c, json.dumps(datei).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"], ber
        gurt = c.get(f"{API}/produkte/{ids['gurt']}").json["produkt"]["formular"]
        assert gurt["title"] == "Prüfformular Gurte" and gurt["art"] == "standard", gurt
        hms = c.get(f"{API}/produkte/{ids['hms']}").json["produkt"]["formular"]
        assert hms["title"] == "Spezifisch HMS" and hms["art"] == "zugewiesen", hms
        assert hms["formular"]["heimat"]["id"] == ids["karabiner"]
        zwei = c.get(f"{API}/produkte/{hms2}").json["produkt"]["formular"]
        assert zwei["id"] == hms["id"] and zwei["art"] == "zugewiesen", zwei
        pool = {f["titel"]: f for x in c.get(f"{API}/formular-pool").json["kategorien"] for f in x["formulare"]}
        assert pool["Nur Entwurf"]["aktive_version"] is None and not pool["Nur Entwurf"]["zugewiesen"]
        # Noch einmal: unverändert.
        ber = importieren(c, json.dumps(datei).encode(), False, "katalog.json")
        assert ber["formulare"] == {"neu": 0, "unveraendert": 3} and not ber["aenderungen"], ber
        # Quelle ohne Formular hier: Hinweis, kein Fehler.
        datei["produkte"][0]["formular_von"] = {"hersteller": "Testwerk", "modell": "Gurt Alpha", "artikelnummer": "GA-100"}
        ber = importieren(c, json.dumps(datei).encode(), False, "katalog.json")
        assert ber["gespeichert"] and any("kein zugewiesenes Prüfformular" in h for h in ber["hinweise"]), ber
    print("Alte Formate bestanden.")


FORMAT = "stroemis-material-katalog"


def punkt(text):
    return [{"text": text, "art": "yesno", "soll": "ja"}]


def pool_aktiv(c, kategorie, titel, punkte):
    r = c.post(f"{API}/formular-pool", json={"kategorie_id": kategorie, "titel": titel, "punkte": punkte})
    assert r.status_code == 201, r.get_json()
    assert c.post(f"{API}/formulare/{r.json['formular']['id']}/aktivieren", json={}).status_code == 200
    return r.json["formular"]["formular_id"]


def geltend_formular(c, pid):
    """(Titel, Art, Prüfpunkte, Formular) des Formulars, das für das Produkt gilt – oder None."""
    f = c.get(f"{API}/produkte/{pid}").json["produkt"]["formular"]
    if not f:
        return None
    punkte = [x["text"] for x in c.get(f"{API}/formulare/{f['id']}").json["formular"]["punkte"]]
    return f["title"], f["art"], punkte, f["formular"]["id"]


def sicherheit_aufbau(tmp):
    """Karabiner mit dem Standard „Karabinerprüfung“ (Punkt „Standardpunkt“), Produkte P1–P3 und HMS Beta."""
    app = make_app(tmp)
    c = anmelden(app, "admin@example.org", "geheim123")
    ids = katalog_grund(c)
    for n in (1, 2, 3):
        ids[f"p{n}"] = produkt_neu(c, ids["karabiner"], f"Platzhalter P{n}", f"P{n}")
    ids["s"] = pool_aktiv(c, ids["karabiner"], "Karabinerprüfung", punkt("Standardpunkt"))
    zugewiesen(c, ids["s"], kategorien=[ids["karabiner"]])
    return app, c, ids


def fdatei(formular, version=2, **mehr):
    return json.dumps(dict({"format": FORMAT, "version": version, "kategorien": [], "produkte": [],
                            "formulare": [formular]}, **mehr)).encode()


def fuer_produkt(n, titel, punkte, **mehr):
    return fdatei(dict({"produkt": {"hersteller": "Testwerk", "modell": f"Platzhalter P{n}", "artikelnummer": f"P{n}"},
                       "titel": titel, "punkte": punkte}, **mehr))


def fuer_kategorie(titel, punkte):
    return fdatei({"kategorie": ["PSA gegen Absturz", "Karabiner"], "titel": titel, "punkte": punkte})


def stand(c, ids):
    return {n: geltend_formular(c, ids[n]) for n in ("p1", "p2", "p3", "hms")}


def versionen(app, pf):
    with app.app_context():
        from app import db
        return db.query("SELECT COUNT(*) AS n FROM mat_form WHERE formular_id = ?", (pf,), one=True)["n"]


def zweimal(c, roh):
    """Import und gleich noch einmal: Der zweite ändert nichts. Liefert den Bericht des ersten."""
    ber = importieren(c, roh, False, "katalog.json")
    assert ber["gespeichert"] and not ber["fehler"], ber
    nochmal = importieren(c, roh, False, "katalog.json")
    assert nochmal["gespeichert"] and not nochmal["fehler"], nochmal
    assert nochmal["formulare"]["neu"] == 0 and not nochmal["aenderungen"], nochmal
    assert nochmal["zuweisungen"]["neu"] == 0 and nochmal["zuweisungen"]["geloest"] == 0, nochmal
    return ber


# Herkunft: test_material_formular_sicherheit::test_fall_1_gleicher_titel_wie_der_standard
def test_sicherheit_fall_1_gleicher_titel_wie_der_standard():
    """Der Titel des spezifischen Formulars gleicht dem Standard: P1 bekommt ein neues, der Standard bleibt."""
    with tempfile.TemporaryDirectory() as tmp:
        app, c, ids = sicherheit_aufbau(tmp)
        vorher = stand(c, ids)
        ber = zweimal(c, fuer_produkt(1, "Karabinerprüfung", punkt("Nur für P1")))
        nachher = stand(c, ids)
        for n in ("p2", "p3", "hms"):
            assert nachher[n] == vorher[n] == ("Karabinerprüfung", "standard", ["Standardpunkt"], ids["s"]), nachher
        assert nachher["p1"][:3] == ("Karabinerprüfung", "zugewiesen", ["Nur für P1"]) and nachher["p1"][3] != ids["s"]
        assert versionen(app, ids["s"]) == 1
        assert any(h.endswith(": Das Prüfformular „Karabinerprüfung“ hier ist Standard für „PSA gegen Absturz / Karabiner“ "
                              "– Produkt „Testwerk Platzhalter P1“ bekommt ein neues im Pool, das bestehende bleibt "
                              "unverändert.") for h in ber["hinweise"]), ber["hinweise"]
        assert "Formular „Karabinerprüfung“ (Produkt „Testwerk Platzhalter P1“): neue Version 1, aktiv – neu im Pool" in \
            ber["aenderungen"], ber["aenderungen"]
    print("Fall 1 bestanden.")


# Herkunft: test_material_formular_sicherheit::test_fall_2_und_3_produkt_hat_den_standard_ausdruecklich
def test_sicherheit_fall_2_und_3_produkt_hat_den_standard_ausdruecklich():
    """P3 hat den Standard ausdrücklich zugewiesen (Z3): Das spezifische Formular kommt neu in den Pool – auch als
    Entwurf („aktivieren“: false) landet es nicht im Standard."""
    with tempfile.TemporaryDirectory() as tmp:
        app, c, ids = sicherheit_aufbau(tmp)
        zugewiesen(c, ids["s"], kategorien=[ids["karabiner"]], produkte=[ids["p3"]])
        vorher = stand(c, ids)
        zweimal(c, fuer_produkt(3, "Spezial P3", punkt("Nur für P3"), aktivieren=False))
        assert stand(c, ids) == vorher and versionen(app, ids["s"]) == 1
        ber = zweimal(c, fuer_produkt(3, "Spezial P3", punkt("Nur für P3")))
        nachher = stand(c, ids)
        for n in ("p1", "p2", "hms"):
            assert nachher[n] == vorher[n], nachher
        assert nachher["p3"][:3] == ("Spezial P3", "zugewiesen", ["Nur für P3"]) and nachher["p3"][3] != ids["s"]
        assert versionen(app, ids["s"]) == 1
        # Der Entwurf aus dem ersten Import ist das Formular, das jetzt gilt (über den Titel, es galt für nichts).
        assert ber["formulare"] == {"neu": 0, "unveraendert": 1}, ber
        assert any("Version 1 aktiviert – bisher nirgends zugewiesen" in z for z in ber["aenderungen"]), ber["aenderungen"]
    print("Fall 2 und 3 bestanden.")


# Herkunft: test_material_formular_sicherheit::test_fall_4_eigenes_formular
def test_sicherheit_fall_4_eigenes_formular():
    """Ein Formular, das nur diesem Produkt gilt, bekommt die neue Version (wie bisher); der Bericht sagt, wofür es gilt."""
    with tempfile.TemporaryDirectory() as tmp:
        app, c, ids = sicherheit_aufbau(tmp)
        eigen = pool_aktiv(c, ids["karabiner"], "Eigen P1", punkt("Eigen"))
        zugewiesen(c, eigen, produkte=[ids["p1"]])
        vorher = stand(c, ids)
        ber = zweimal(c, fuer_produkt(1, "Eigen P1", punkt("Eigen neu")))
        nachher = stand(c, ids)
        assert nachher["p1"] == ("Eigen P1", "zugewiesen", ["Eigen neu"], eigen), nachher
        assert all(nachher[n] == vorher[n] for n in ("p2", "p3", "hms")), nachher
        assert ("Formular „Eigen P1“ (Produkt „Testwerk Platzhalter P1“): neue Version 2, aktiv – gilt bisher: "
                "zugewiesen an „Testwerk Platzhalter P1“") in ber["aenderungen"], ber["aenderungen"]
    print("Fall 4 bestanden.")


# Herkunft: test_material_formular_sicherheit::test_fall_5_kategorie_mit_titel_eines_eigenen_formulars
def test_sicherheit_fall_5_kategorie_mit_titel_eines_eigenen_formulars():
    """Ein „kategorie“-Eintrag mit dem Titel des eigenen Formulars von P1 schreibt es nicht um, sondern den Standard der
    Kategorie (er gilt nur ihr); trägt der Standard auch eine Zuweisung an ein Produkt, kommt ein neuer Standard."""
    with tempfile.TemporaryDirectory() as tmp:
        app, c, ids = sicherheit_aufbau(tmp)
        eigen = pool_aktiv(c, ids["karabiner"], "Sichtprüfung", punkt("Nur P1 eigen"))
        zugewiesen(c, eigen, produkte=[ids["p1"]])
        ber = zweimal(c, fuer_kategorie("Sichtprüfung", punkt("Generisch neu")))
        nachher = stand(c, ids)
        assert nachher["p1"] == ("Sichtprüfung", "zugewiesen", ["Nur P1 eigen"], eigen), nachher
        for n in ("p2", "p3", "hms"):
            assert nachher[n] == ("Sichtprüfung", "standard", ["Generisch neu"], ids["s"]), nachher
        assert versionen(app, eigen) == 1
        assert ("Formular „Sichtprüfung“ (Kategorie „PSA gegen Absturz / Karabiner“): neue Version 2, aktiv – gilt "
                "bisher: Standard für „PSA gegen Absturz / Karabiner“") in ber["aenderungen"], ber["aenderungen"]
        # Der Standard gilt zusätzlich ausdrücklich für P2 (Z3): Er bleibt, die Kategorie bekommt einen neuen.
        zugewiesen(c, ids["s"], kategorien=[ids["karabiner"]], produkte=[ids["p2"]])
        ber = zweimal(c, fuer_kategorie("Sichtprüfung", punkt("Generisch neuer")))
        nachher = stand(c, ids)
        assert nachher["p2"] == ("Sichtprüfung", "zugewiesen", ["Generisch neu"], ids["s"]), nachher
        assert nachher["p3"][:3] == ("Sichtprüfung", "standard", ["Generisch neuer"]) and nachher["p3"][3] not in (
            ids["s"], eigen), nachher
        assert nachher["p1"][3] == eigen and versionen(app, ids["s"]) == 2
        assert any("hier ist Standard für „PSA gegen Absturz / Karabiner“ und zugewiesen an „Testwerk Platzhalter P2“ – "
                   "Kategorie „PSA gegen Absturz / Karabiner“ bekommt ein neues im Pool" in h for h in ber["hinweise"]), \
            ber["hinweise"]
    print("Fall 5 bestanden.")


# Herkunft: test_material_formular_sicherheit::test_zuweisung_kaputter_rumpf
def test_sicherheit_zuweisung_kaputter_rumpf():
    """Befund 2: 400 statt alle Zuweisungen zu lösen."""
    with tempfile.TemporaryDirectory() as tmp:
        app, c, ids = sicherheit_aufbau(tmp)
        zugewiesen(c, ids["s"], kategorien=[ids["karabiner"]], produkte=[ids["p3"]])
        url = f"{API}/formular-pool/{ids['s']}/zuweisung"

        def zuweisungen():
            with app.app_context():
                from app import db
                return [(r["category_id"], r["product_id"]) for r in db.query(
                    "SELECT category_id, product_id FROM mat_formular_zuweisung ORDER BY id")]
        vorher = zuweisungen()
        assert vorher == [(ids["karabiner"], None), (None, ids["p3"])], vorher
        for rumpf in ([1, 2], [], None, "x", {}, {"produkte": [ids["p3"]]}, {"kategorien": [ids["karabiner"]]},
                      {"kategorien": ids["karabiner"], "produkte": []}, {"kategorien": [], "produkte": None},
                      {"kategorien": [], "produkte": ["abc"]}, {"kategorien": [True], "produkte": []}):
            r = c.put(url, data=json.dumps(rumpf), headers=dict(H, **{"Content-Type": "application/json"}))
            assert r.status_code == 400, (rumpf, r.status_code, r.get_json())
            assert r.json["error"], r.json
            assert zuweisungen() == vorher, rumpf
        r = c.put(url, json={"produkte": []})
        assert r.json["error"].startswith("Bitte „kategorien“ und „produkte“ als Listen"), r.json
        r = c.put(url, data="kaputt{", headers=dict(H, **{"Content-Type": "application/json"}))
        assert r.status_code == 400 and zuweisungen() == vorher, (r.status_code, r.get_json())
        # Leere Listen sind eine vollständige Menge: alles gelöst.
        r = c.put(url, json={"kategorien": [], "produkte": []})
        assert r.status_code == 200 and r.json["geaendert"] == 2 and zuweisungen() == [], r.get_json()
    print("Zuweisung mit kaputtem Rumpf bestanden.")


# Herkunft: test_material_formular_sicherheit::test_format_3_hinweise
def test_sicherheit_format_3_hinweise():
    """Hinweis 1: über den Titel zugeordnet – mit bisherigen Zuweisungen und in der Zahl am Ende. Hinweis 2: eine Datei ohne
    Formulare warnt, welche Zuweisungen sie löst."""
    with tempfile.TemporaryDirectory() as tmp:
        app, c, ids = sicherheit_aufbau(tmp)
        eigen = pool_aktiv(c, ids["karabiner"], "Sichtprüfung", punkt("Nur P1 eigen"))
        zugewiesen(c, eigen, produkte=[ids["p1"]])
        kategorien = [{"name": "PSA gegen Absturz", "unterkategorien": [{"name": "Karabiner"}]}]
        roh = fdatei({"uid": "c" * 32, "kategorie": ["PSA gegen Absturz", "Karabiner"], "titel": "Sichtprüfung",
                     "punkte": punkt("Generisch neu"), "standard_fuer": [{"kategorie": ["PSA gegen Absturz", "Karabiner"]}],
                     "zugewiesen": []}, version=3, kategorien=kategorien)
        ber = importieren(c, roh, True, "katalog.json")
        assert not ber["fehler"], ber
        assert any("über den Titel dem Prüfformular hier im Pool von „PSA gegen Absturz / Karabiner“ zugeordnet – es "
                   "übernimmt die Katalogkennung der Datei; bisher zugewiesen an „Testwerk Platzhalter P1“." in h
                   for h in ber["hinweise"]), ber["hinweise"]
        assert any(h.startswith("1 Prüfformular gab es hier schon") for h in ber["hinweise"]), ber["hinweise"]
        # „formulare“: [] – die Datei ist maßgeblich (E2): Standard der Karabiner wird gelöst, das sagt eine Warnung.
        roh = json.dumps({"format": FORMAT, "version": 3, "kategorien": kategorien, "produkte": [],
                          "formulare": []}).encode()
        ber = importieren(c, roh, True, "katalog.json")
        assert not ber["fehler"] and ber["zuweisungen"]["geloest"] == 1, ber
        assert ber["warnungen"] == [
            "Die Datei enthält keine Prüfformulare. Weil sie maßgeblich ist, löst der Import 1 Zuweisung an ihre "
            "Kategorien und Produkte: „Karabinerprüfung“ an Kategorie „PSA gegen Absturz / Karabiner“. Diese Produkte "
            "fallen auf den Standard darüber zurück oder sind danach nicht prüfbar."], ber["warnungen"]
        assert geltend_formular(c, ids["p2"])[3] == ids["s"]                                       # Probelauf: nichts gespeichert
        # Mit Formularen in der Datei keine solche Warnung.
        roh = fdatei({"uid": "c" * 32, "kategorie": ["PSA gegen Absturz", "Karabiner"], "titel": "Anders",
                     "punkte": punkt("Anders"), "standard_fuer": [], "zugewiesen": []}, version=3, kategorien=kategorien)
        ber = importieren(c, roh, True, "katalog.json")
        assert not ber["fehler"] and ber["zuweisungen"]["geloest"] == 1 and not ber["warnungen"], ber
    print("Hinweise Format 3 bestanden.")


# Herkunft: test_material_formular_sicherheit::test_demo_vorn_und_trigger
def test_sicherheit_demo_vorn_und_trigger():
    """Hinweis 4: „DEMO“ vorn in jeder Schreibweise; Hinweis 3: mat_formular nicht ersetzen, Kennung nicht ändern."""
    from app.material.services.importer import ohne_demo
    for roh, titel in (("DEMO – Gurt", "Gurt"), ("demo - klein", "klein"), ("Demo – Karabiner", "Karabiner"),
                       ("DEMO-Gurt", "Gurt"), ("dEmO Seil", "Seil"), ("Demonstration Seil", "Demonstration Seil"),
                       ("Gurt DEMO", "Gurt DEMO")):
        assert ohne_demo(roh) == titel, (roh, ohne_demo(roh))
    with tempfile.TemporaryDirectory() as tmp:
        app, c, ids = sicherheit_aufbau(tmp)
        with app.app_context():
            from app import db
            conn = db.get_db()
            vorher = conn.execute("SELECT * FROM mat_formular").fetchall()
            for fk in (0, 1):
                conn.execute(f"PRAGMA foreign_keys = {fk}")
                for sql, args in (
                        ("INSERT OR REPLACE INTO mat_formular (id, category_id, created_at, updated_at) "
                         "VALUES (?, ?, 'x', 'x')", (ids["s"], ids["gurte"])),
                        ("REPLACE INTO mat_formular (id, category_id, created_at, updated_at) VALUES (?, ?, 'x', 'x')",
                         (ids["s"], ids["karabiner"])),
                        ("UPDATE mat_formular SET id = 999 WHERE id = ?", (ids["s"],))):
                    try:
                        conn.execute(sql, args)
                        raise AssertionError(sql)
                    except sqlite3.IntegrityError as exc:
                        assert "Prüfformulare lassen sich nicht ersetzen" in str(exc), exc
                    conn.rollback()
            assert conn.execute("SELECT * FROM mat_formular").fetchall() == vorher
            assert conn.execute("SELECT COUNT(*) FROM mat_formular_zuweisung").fetchone()[0] == 1
        # Die App legt weiter Formulare an.
        pool_aktiv(c, ids["gurte"], "Neu nach Trigger", punkt("Platzhalter"))
    print("DEMO vorn und Trigger bestanden.")


# --- 8. Rückbau der Set-Funktion (Schritt 26) ---------------------------------------------------------------------------

JETZT = "2026-10-01T08:00:00+00:00"


def _spalten(conn, tabelle):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({tabelle})")]


# Herkunft: test_material_set_rueckbau::test_migration_frisch_und_ab_20
def test_set_rueckbau_migration_frisch_und_ab_20():
    """Frisch: keine Kopie der Stückliste mehr (mat_item_set_slot), die eingefrorenen Nachweis-Tabellen bleiben, die
    Wächter aus Schritt 26 stehen, die entfallenen Trigger nicht. 20 → Ende an einer Datenbank mit Bestand (direkt in
    SQLite): keine Zeile ändert sich, kein Fremdschlüssel bricht, das Schema gleicht dem frischen; ein zweiter Lauf und
    Schritt 37 für sich ändern nichts. Seit Schritt 37 (Aufräumen) fehlen die Set-Spalten am Artikel samt den Wächtern
    mat_item_kein_teil*; Schritt 26 für sich prüft test_migration_25_26_altbestand auf Stand 36."""
    from app.material import models
    with tempfile.TemporaryDirectory() as frisch:
        make_app(frisch)
        schema_frisch = schema_objekte(os.path.join(frisch, "stroemis.db"))
    assert ("table", "mat_item_set_slot") not in schema_frisch
    for name in ("mat_product_component", "mat_set_lauf", "mat_set_protokoll_zeile", "mat_item_component_serial"):
        assert ("table", name) in schema_frisch, name
    for name in ("mat_item_kein_teil", "mat_item_kein_teil_aendern"):             # Schritt 37: mit der Spalte weg
        assert ("trigger", name) not in schema_frisch, name
    for name in ("mat_product_kein_set", "mat_product_kein_set_aendern", "mat_component_neu", "mat_component_aendern", "mat_set_lauf_neu", "mat_inspection_in_set_lauf",
                 "mat_inspection_set_lauf_wechsel", "mat_set_lauf_beendet", "mat_set_zeile_aendern",
                 "mat_teilnummer_position"):
        assert ("trigger", name) in schema_frisch, name
    for name in models.TRIGGER_WEG_26:
        assert ("trigger", name) not in schema_frisch, name
    assert ("index", "idx_mat_item_parent") not in schema_frisch
    assert ("index", "idx_mat_component_teil") not in schema_frisch
    assert "Bestandteil-Liste ist nur Text" in schema_frisch[("trigger", "mat_component_neu")]
    assert "set_lauf_id" in schema_frisch[("trigger", "mat_inspection_festgeschrieben")]

    with tempfile.TemporaryDirectory() as tmp:
        bis_schritt(20, nachruesten=False)(make_app, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        conn.execute("PRAGMA foreign_keys = ON")
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "20"
        with conn:
            conn.execute("INSERT INTO mat_category (id, name, default_material_kind, default_interval_months, created_at, "
                         "updated_at) VALUES (1, 'Migrationstest', 'metall_hardware', 12, ?, ?)", (JETZT, JETZT))
            conn.execute("INSERT INTO mat_product (id, category_id, manufacturer, model, article_no, dedupe_key, "
                         "material_kind, created_at, updated_at) VALUES (1, 1, 'Testwerk', 'Mig', 'M-1', "
                         "'testwerk|mig|m1', 'metall_hardware', ?, ?)", (JETZT, JETZT))
            conn.execute("INSERT INTO mat_folder (id, name, kind, created_at, updated_at) VALUES (1, 'OG Mig', "
                         "'gliederung', ?, ?)", (JETZT, JETZT))
            conn.execute("INSERT INTO mat_item (id, product_id, folder_id, serial_no, inventory_no, qr_token, created_at, "
                         "updated_at, last_inspected_on, next_due_on) VALUES (1, 1, 1, 'MIG-26', 'M-900001', 'tokenmig26', "
                         "?, ?, '2026-10-01', '2027-10-01')", (JETZT, JETZT))
            conn.execute("INSERT INTO mat_inspection (item_id, inspected_on, kind, result, completed_at, created_at, "
                         "updated_at) VALUES (1, '2026-10-01', 'periodisch', 'einsatzbereit', ?, ?, ?)", (JETZT, JETZT, JETZT))
        vorher = {t: (_spalten(conn, t), conn.execute(f"SELECT * FROM {t} ORDER BY rowid").fetchall()) for t in
                  ("mat_item", "mat_product", "mat_inspection", "mat_folder")}
        conn.close()

        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        conn = roh_verbindung(app)
        try:
            # Jede Spalte, die es noch gibt, trägt ihren Wert (Schritt 37 hat die Set-Spalten und wiki_page_id entfernt).
            for t, (spalten, alt) in vorher.items():
                bleibt = [i for i, s in enumerate(spalten) if s in _spalten(conn, t)]
                liste = ", ".join(spalten[i] for i in bleibt)
                assert conn.execute(f"SELECT {liste} FROM {t} ORDER BY rowid").fetchall() == \
                    [tuple(r[i] for i in bleibt) for r in alt], t
            assert conn.execute("SELECT is_set FROM mat_product").fetchall() == [(0,)]
            assert not {"parent_item_id", "lock_cause", "set_lock_origin", "set_pruefen"} & set(_spalten(conn, "mat_item"))
            # Schritt 26 schreibt bei leerem Altbestand kein Journal.
            assert conn.execute("SELECT COUNT(*) FROM mat_audit WHERE user_name = 'Migration Schritt 26'").fetchone()[0] == 0
            assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
            assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            schema = schema_objekte(pfad)
            assert schema == schema_frisch, schema_unterschied(schema, schema_frisch)
            assert models.migrieren(conn) == models.SCHEMA_VERSION
            conn.execute("BEGIN")
            n = conn.total_changes
            models._schritt_37(conn)
            models._schritt_37(conn)
            assert conn.total_changes == n
            conn.rollback()
            assert schema_objekte(pfad) == schema_frisch
        finally:
            conn.close()
    print("Migration frisch und 20 → Ende bestanden.")


def _altbestand_25(tmp):
    """Auf Stand 25 (die Dienste schreiben keine Set-Spalten mehr – den Altbestand legt SQL an, so wie die Set-Funktion
    ihn hinterließ; die Trigger aus 21/22/25 laufen mit):
      Set-Produkt „Altset“ (Gurte) mit „Karabiner“ (2, einzeln, HMS Beta) und „Tasche“ (Text, Austausch ja);
      Set-Artikel S in lager_a mit Kopie der Stückliste; Teile K1 (frei, set_pruefen), K2 (mitgesperrt in „Gesperrt“),
      K3 (ausgesondert); ein abgeschlossener Set-Lauf L1 mit festgeschriebener Prüfung des Set-Artikels und einer Zeile
      der Teiletabelle; ein offener Set-Lauf L2 aus einem Durchgang D über lager_a mit offenem Entwurf an K1; eine
      Set-Meldung."""
    t = zwei_gliederungen(tmp)
    app, wart, pruefer = t.app, t.wart_a, t.k["pruefer"]
    r = t.k["katalog"].post("/api/material/produkte", json={
        "category_id": t.ids["gurte"], "manufacturer": "Testwerk", "model": "Altset", "article_no": "AS-1",
        "material_kind": "textil", "lifetime_years": 10, "bestandteile": [{"bezeichnung": "Tasche", "anzahl": 1}]})
    assert r.status_code == 201, r.get_json()
    set_p = r.json["produkt"]["id"]
    sql(app, "UPDATE mat_product SET is_set = 1 WHERE id = ?", (set_p,))
    sql(app, "UPDATE mat_product_component SET austausch = 'ja', position = 2 WHERE set_product_id = ?", (set_p,))
    sql(app, "INSERT INTO mat_product_component (set_product_id, component_product_id, bezeichnung, anzahl, einzeln, "
             "austausch, position) VALUES (?, ?, 'Karabiner', 2, 1, 'nicht_belegt', 1)", (set_p, t.ids["hms"]))
    s = neuer_artikel(wart, set_p, t.lager_a, serial_no="ALT-SET-1", manufactured_on=f"{_heute().year - 1}-03")["id"]
    sql(app, "INSERT INTO mat_item_set_slot (set_item_id, position, product_id, bezeichnung, anzahl, einzeln, austausch) "
             "VALUES (?, 1, ?, 'Karabiner', 2, 1, 'nicht_belegt')", (s, t.ids["hms"]))
    sql(app, "INSERT INTO mat_item_set_slot (set_item_id, position, product_id, bezeichnung, anzahl, einzeln, austausch) "
             "VALUES (?, 2, NULL, 'Tasche', 1, 0, 'ja')", (s,))
    k1, k2, k3 = (neuer_artikel(wart, t.ids["hms"], t.lager_a, serial_no=f"ALT-K{n}")["id"] for n in (1, 2, 3))
    for k in (k1, k2, k3):
        sql(app, "UPDATE mat_item SET parent_item_id = ? WHERE id = ?", (s, k))
    sql(app, "UPDATE mat_item SET set_pruefen = 1 WHERE id = ?", (k1,))
    sql(app, "UPDATE mat_item SET lock_state = 'gesperrt', lock_cause = 'set', lock_reason = 'mit dem Set gesperrt (Test)', "
             "origin_folder_id = folder_id, folder_id = ? WHERE id = ?", (t.sys_a["gesperrt"], k2))
    sql(app, "UPDATE mat_item SET lock_state = 'ausgesondert', lock_reason = 'Test', origin_folder_id = folder_id, "
             "folder_id = ? WHERE id = ?", (t.sys_a["ausgesondert"], k3))
    sql(app, "UPDATE mat_item SET set_lock_origin = NULL, lock_cause = NULL WHERE id = ?", (s,))
    # L1: abgeschlossener Set-Lauf mit festgeschriebener Prüfung des Set-Artikels und Teiletabelle.
    sql(app, "INSERT INTO mat_set_lauf (set_item_id, opened_at, opened_by_name) VALUES (?, ?, 'Test')", (s, JETZT))
    l1 = zeilen(app, "SELECT MAX(id) AS id FROM mat_set_lauf")[0]["id"]
    r = starten(pruefer, s)
    assert r.status_code == 201, r.get_json()
    p1 = r.json["pruefung"]["id"]
    sql(app, "UPDATE mat_inspection SET set_lauf_id = ? WHERE id = ?", (l1, p1))
    sql(app, "INSERT INTO mat_set_protokoll_zeile (inspection_id, position, art, bezeichnung, inventarnummer, ergebnis) "
             "VALUES (?, 1, 'teil', 'Karabiner', 'M-000002', 'einsatzbereit')", (p1,))
    r = festschreiben(pruefer, p1, ergebnis="einsatzbereit")
    assert r.status_code == 200, r.get_json()
    sql(app, "UPDATE mat_set_lauf SET state = 'abgeschlossen', closed_at = ?, set_inspection_id = ? WHERE id = ?",
        (JETZT, p1, l1))
    # L2: offener Set-Lauf aus einem Durchgang, mit offenem Entwurf an K1.
    r = wart.post("/api/material/durchgaenge", json={"folder_id": t.lager_a, "titel": "Altdurchgang"})
    assert r.status_code == 201, r.get_json()
    d = r.json["durchgang"]["id"]
    sql(app, "INSERT INTO mat_set_lauf (set_item_id, round_id, opened_at, opened_by_name) VALUES (?, ?, ?, 'Test')",
        (s, d, JETZT))
    l2 = zeilen(app, "SELECT MAX(id) AS id FROM mat_set_lauf")[0]["id"]
    r = starten(pruefer, k1, durchgang_id=d)
    assert r.status_code == 201, r.get_json()
    p2 = r.json["pruefung"]["id"]
    sql(app, "UPDATE mat_inspection SET set_lauf_id = ? WHERE id = ?", (l2, p2))
    sql(app, "INSERT INTO mat_product_request (manufacturer, model, dedupe_key, is_set, set_teile, created_at) VALUES "
             "('Testwerk', 'Gemeldetes Set', 'testwerk|gemeldetesset|', 1, ?, ?)", ("Karabiner, 2 Stück\nTasche", JETZT))
    return SimpleNamespace(**vars(t), set_p=set_p, s=s, k1=k1, k2=k2, k3=k3, l1=l1, l2=l2, p1=p1, p2=p2, d=d)


# Herkunft: test_material_set_rueckbau::test_migration_25_26_altbestand
def test_set_rueckbau_migration_25_26_altbestand():
    """25 → 36 an einer Datenbank mit Set-Altbestand: Teile ohne Set im selben Ordner, Sperren und Ordner unverändert,
    Sperrursachen leer; das Set-Produkt ein Produkt nur mit der Text-Position (Austausch „nicht belegt“); die Kopie der
    Stückliste weg; der offene Lauf abgebrochen und vom Durchgang gelöst, sein Entwurf ein normaler Entwurf; der
    abgeschlossene Lauf, seine Teiletabelle und die Protokolldatei unverändert (Prüfseite „unverändert“); Journal je
    geänderter Zeile; die Set-Meldung behält ihre Teile; das Schema gleicht dem frischen auf Stand 36; ein zweiter Lauf
    ändert nichts. Danach 36 → Ende (Schritt 37 entfernt die geleerten Spalten und die Teile der Set-Meldung): die App
    arbeitet mit dem Altbestand (Artikel, Produkt, Prüfung zu Ende, Meldung)."""
    from app.material import models
    with tempfile.TemporaryDirectory() as frisch:
        bis_schritt(36)(make_app, frisch)
        schema_frisch = schema_objekte(os.path.join(frisch, "stroemis.db"))
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = bis_schritt(25)(_altbestand_25, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "25"
        lage = {r[0]: r[1:] for r in conn.execute("SELECT id, folder_id, origin_folder_id, lock_state, lock_reason, "
                                                   "assigned_user_id FROM mat_item")}
        teiletabelle = conn.execute("SELECT * FROM mat_set_protokoll_zeile").fetchall()
        l1 = conn.execute("SELECT * FROM mat_set_lauf WHERE id = ?", (t.l1,)).fetchone()
        p1 = conn.execute("SELECT protocol_id, pdf_path, file_sha256 FROM mat_inspection WHERE id = ?", (t.p1,)).fetchone()
        conn.close()
        with open(os.path.join(tmp, p1[1]), "rb") as fh:
            original = fh.read()
        assert hashlib.sha256(original).hexdigest() == p1[2]

        app = bis_schritt(36)(make_app, tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == "36"
        conn = roh_verbindung(app)
        try:
            # Teile: ohne Set, gleiche Lage, Sperre und Zuordnung; keine Sperrursache, kein set_pruefen.
            assert conn.execute("SELECT COUNT(*) FROM mat_item WHERE parent_item_id IS NOT NULL OR lock_cause IS NOT NULL "
                                "OR set_lock_origin IS NOT NULL OR set_pruefen <> 0").fetchone()[0] == 0
            assert {r[0]: r[1:] for r in conn.execute("SELECT id, folder_id, origin_folder_id, lock_state, lock_reason, "
                                                       "assigned_user_id FROM mat_item")} == lage
            assert conn.execute("SELECT lock_state FROM mat_item WHERE id = ?", (t.k2,)).fetchone()[0] == "gesperrt"
            # Produkt: kein Set, nur die Text-Position.
            assert conn.execute("SELECT is_set FROM mat_product WHERE id = ?", (t.set_p,)).fetchone()[0] == 0
            assert conn.execute("SELECT bezeichnung, anzahl, einzeln, component_product_id, austausch FROM "
                                "mat_product_component WHERE set_product_id = ?", (t.set_p,)).fetchall() == \
                [("Tasche", 1, 0, None, "nicht_belegt")]
            assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_item_set_slot'").fetchone()
            # Läufe: L2 abgebrochen und gelöst, sein Entwurf ohne Lauf; L1 und die Teiletabelle unverändert.
            assert conn.execute("SELECT state, round_id, closed_at IS NOT NULL FROM mat_set_lauf WHERE id = ?",
                                (t.l2,)).fetchone() == ("abgebrochen", None, 1)
            assert conn.execute("SELECT set_lauf_id, completed_at, round_id FROM mat_inspection WHERE id = ?",
                                (t.p2,)).fetchone() == (None, None, t.d)
            assert conn.execute("SELECT * FROM mat_set_lauf WHERE id = ?", (t.l1,)).fetchone() == l1
            assert conn.execute("SELECT * FROM mat_set_protokoll_zeile").fetchall() == teiletabelle
            assert conn.execute("SELECT set_lauf_id FROM mat_inspection WHERE id = ?", (t.p1,)).fetchone()[0] == t.l1
            # Journal (Akteur „Migration Schritt 26“) je geänderter Zeile.
            j = conn.execute("SELECT entity, entity_id, action, after_json FROM mat_audit WHERE user_name = "
                             "'Migration Schritt 26' ORDER BY id").fetchall()
            aktionen = sorted((e, i, a) for e, i, a, _ in j)
            assert aktionen == sorted([("item", t.s, "set_lauf_abgebrochen"), ("item", t.k1, "aus_set_geloest"),
                                       ("item", t.k2, "aus_set_geloest"), ("item", t.k3, "aus_set_geloest"),
                                       ("item", t.s, "set_rueckbau"), ("product", t.set_p, "bestandteile"),
                                       ("product", t.set_p, "geaendert")]), aktionen
            rueckbau = next(json.loads(x) for e, i, a, x in j if a == "set_rueckbau")
            assert len(rueckbau["teile"]) == 3 and "Schritt 26" in rueckbau["grund"], rueckbau
            liste = next(json.loads(x) for e, i, a, x in j if a == "bestandteile")
            assert liste["bestandteile"] == [{"bezeichnung": "Tasche", "anzahl": 1}], liste
            assert conn.execute("SELECT is_set, set_teile FROM mat_product_request WHERE model = 'Gemeldetes Set'"
                                ).fetchone() == (1, "Karabiner, 2 Stück\nTasche")
            assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
            schema = schema_objekte(pfad)
            assert schema == schema_frisch, schema_unterschied(schema, schema_frisch)
            # Zweiter Lauf: nichts ändert sich.
            assert bis_schritt(36)(models.migrieren, conn) == 36
            conn.execute("BEGIN")
            n = conn.total_changes
            models._schritt_26(conn)
            assert conn.total_changes == n
            conn.rollback()
        finally:
            conn.close()
        # Die Protokolldatei: unverändert auf der Platte und auf der Prüfseite.
        with open(os.path.join(tmp, p1[1]), "rb") as fh:
            assert fh.read() == original
        anon = app.test_client()
        r = anon.post("/api/material/pruefen", data={"datei": (io.BytesIO(original), "protokoll.pdf")}, headers=H,
                      content_type="multipart/form-data")
        assert r.status_code == 200 and r.json["ergebnis"] == "unveraendert" and r.json["protokoll_id"] == p1[0], r.json
        # 36 → Ende: Schritt 37 entfernt die geleerten Spalten samt den Teilen der Set-Meldung.
        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        conn = roh_verbindung(app)
        try:
            assert not {"parent_item_id", "lock_cause", "set_lock_origin", "set_pruefen"} & set(_spalten(conn, "mat_item"))
            assert not {"is_set", "set_teile"} & set(_spalten(conn, "mat_product_request"))
            assert conn.execute("SELECT COUNT(*) FROM mat_product_request WHERE model = 'Gemeldetes Set'").fetchone()[0] == 1
            assert conn.execute("SELECT set_lauf_id FROM mat_inspection WHERE id = ?", (t.p1,)).fetchone()[0] == t.l1
            assert conn.execute("SELECT * FROM mat_set_protokoll_zeile").fetchall() == teiletabelle
        finally:
            conn.close()
        # Die App mit dem Altbestand: Artikel und Produkt lesen, den Entwurf zu Ende prüfen, die Meldung lesen.
        wart, pruefer, mv = t.wart_a, t.k["pruefer"], t.k["katalog"]
        for iid in (t.s, t.k1, t.k2, t.k3):
            r = wart.get(f"/api/material/artikel/{iid}")
            assert r.status_code == 200, r.get_json()
            assert not {"set", "teil_von", "ist_set", "lock_cause"} & set(r.json["artikel"]), iid
        p = mv.get(f"/api/material/produkte/{t.set_p}").json["produkt"]
        assert "is_set" not in p and p["bestandteile"] == [{"id": p["bestandteile"][0]["id"], "position": 2,
                                                            "bezeichnung": "Tasche", "anzahl": 1}], p
        r = festschreiben(pruefer, t.p2, ergebnis="einsatzbereit")
        assert r.status_code == 200, r.get_json()
        m = mv.get("/api/material/meldungen?status=alle").json["meldungen"]
        alt = next(x for x in m if x["model"] == "Gemeldetes Set")
        assert "set_teile" not in alt and "is_set" not in alt, alt
        # Der Gesperrte bleibt gesperrt, bis ein Prüfer frei prüft (Entwurf 3.6 Nr. 2).
        r = starten(pruefer, t.k2)
        assert r.status_code == 201 and r.json["pruefung"]["freipruefung"] is True, r.get_json()
    print("Migration 25 → 26 mit Altbestand bestanden.")


# Herkunft: test_material_set_rueckbau::test_trigger_26
def test_set_rueckbau_trigger_26():
    """Die Wächter aus Schritt 26 direkt in SQLite: kein Set-Produkt, kein Teil, kein Set-Prüflauf, keine Prüfung in
    einem, Bestandteile nur als Text; Seriennummern der Bestandteile (Schritt 25) weiter möglich."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        gid, _ = gliederung(k["wart"])
        r = k["katalog"].post("/api/material/produkte", json={
            "category_id": ids["karabiner"], "manufacturer": "Testwerk", "model": "Mit Liste", "article_no": "ML-1",
            "material_kind": "metall_hardware", "interval_months": 12,
            "bestandteile": [{"bezeichnung": "Beutel", "anzahl": 2}]})
        assert r.status_code == 201, r.get_json()
        pl = r.json["produkt"]
        a = neuer_artikel(k["wart"], ids["hms"], gid)["id"]
        b = neuer_artikel(k["wart"], pl["id"], gid)["id"]
        entwurf = starten(k["pruefer"], a).json["pruefung"]["id"]
        conn = roh_verbindung(app)
        try:
            text = "Sets gibt es nicht mehr"
            abgewiesen(conn, "INSERT INTO mat_product (category_id, manufacturer, model, dedupe_key, material_kind, is_set, "
                       "created_at, updated_at) VALUES (?, 'Testwerk', 'S', 'testwerk|s|', 'metall_hardware', 1, 'x', 'x')",
                       (ids["karabiner"],), text)
            abgewiesen(conn, "UPDATE mat_product SET is_set = 1 WHERE id = ?", (ids["hms"],), text)
            # Ein Teil eines Sets: Die Spalte parent_item_id gibt es seit Schritt 37 nicht mehr (samt ihren Wächtern).
            assert "parent_item_id" not in _spalten(conn, "mat_item")
            abgewiesen(conn, "INSERT INTO mat_set_lauf (set_item_id, opened_at) VALUES (?, 'x')", (a,), "Set-Prüfungen")
            abgewiesen(conn, "INSERT INTO mat_inspection (item_id, inspected_on, kind, set_lauf_id, created_at, updated_at) "
                       "VALUES (?, '2026-10-01', 'periodisch', 1, 'x', 'x')", (b,), "Set-Prüfungen")
            abgewiesen(conn, "UPDATE mat_inspection SET set_lauf_id = 1 WHERE id = ?", (entwurf,), "Set-Prüfungen")
            nur_text = "nur Text"
            abgewiesen(conn, "INSERT INTO mat_product_component (set_product_id, component_product_id, bezeichnung, anzahl, "
                       "einzeln) VALUES (?, ?, 'Teil', 1, 1)", (pl["id"], ids["hms"]), nur_text)
            abgewiesen(conn, "INSERT INTO mat_product_component (set_product_id, bezeichnung, anzahl, austausch) "
                       "VALUES (?, 'Tasche', 1, 'ja')", (pl["id"],), nur_text)
            abgewiesen(conn, "UPDATE mat_product_component SET austausch = 'nein' WHERE set_product_id = ?", (pl["id"],),
                       nur_text)
            conn.execute("INSERT INTO mat_product_component (set_product_id, bezeichnung, anzahl, position) "
                         "VALUES (?, 'Riemen', 1, 5)", (pl["id"],))
            conn.rollback()
            pos = pl["bestandteile"][0]["id"]
            conn.execute("INSERT INTO mat_item_component_serial (item_id, component_id, stueck, serial_no, updated_at) "
                         "VALUES (?, ?, 1, 'B-1', 'x')", (b, pos))
            conn.commit()
        finally:
            conn.close()
    print("Trigger aus Schritt 26 bestanden.")


# Herkunft: test_material_set_rueckbau::test_schnittstelle
def test_set_rueckbau_schnittstelle():
    """Entfallene Routen 404; POST /produkte mit „is_set“ legt ein Produkt an, Positionen mit „einzeln“, Produkt oder
    Austausch 400; POST /artikel mit „teile“ legt einen Artikel an; Meldung ohne Wahl Set; Katalogdatei: „set“: true ist
    ein Fehler dieses Produkts, „set“: false geht, Bericht ohne „stuecklisten“; die Vorlage geht fehlerfrei durch; der
    Export schreibt nie „set“; die Artikel-CSV hat keine Set-Spalten, der Bestandsimport ignoriert eine alte."""
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        mv, wart = k["katalog"], k["wart"]
        ids = katalog_grund(k["adm"])
        gid, _ = gliederung(wart)
        a = neuer_artikel(wart, ids["hms"], gid)["id"]
        for methode, url in (("get", f"/materialablage/artikel/{a}/set-pruefung"), ("get", f"/api/material/artikel/{a}/set-lauf"),
                             ("post", f"/api/material/artikel/{a}/set-lauf"), ("post", f"/api/material/artikel/{a}/aufloesen"),
                             ("post", f"/api/material/artikel/{a}/teil-entnehmen"),
                             ("get", f"/api/material/produkte/{ids['hms']}/stueckliste-uebertragen"),
                             ("post", f"/api/material/produkte/{ids['hms']}/stueckliste-uebertragen")):
            assert getattr(mv, methode)(url, json={}).status_code == 404, url
        r = mv.post("/api/material/produkte", json={
            "category_id": ids["karabiner"], "manufacturer": "Testwerk", "model": "Kein Set", "article_no": "KS-1",
            "material_kind": "metall_hardware", "interval_months": 12, "is_set": True,
            "bestandteile": [{"bezeichnung": "Tasche", "anzahl": 1}]})
        assert r.status_code == 201, r.get_json()
        assert "is_set" not in r.json["produkt"] and len(r.json["produkt"]["bestandteile"]) == 1
        assert zeilen(app, "SELECT is_set FROM mat_product WHERE id = ?", (r.json["produkt"]["id"],))[0]["is_set"] == 0
        for falsch in ({"bezeichnung": "Karabiner", "anzahl": 2, "einzeln": True, "produkt_id": ids["hms"]},
                       {"bezeichnung": "Karabiner", "produkt_id": ids["hms"]}, {"bezeichnung": "Tasche", "austausch": "ja"}):
            r = mv.put(f"/api/material/produkte/{ids['hms']}/bestandteile", json={"bestandteile": [falsch]})
            assert r.status_code == 400 and r.json["error"].startswith("Position 1: "), (falsch, r.get_json())
        r = wart.post("/api/material/artikel", json={"product_id": ids["hms"], "folder_id": gid, "serial_no": "T-1",
                                                     "teile": [{"bestandteil_id": 1}]})
        assert r.status_code == 201 and "hinweise" not in r.json, r.get_json()
        # Meldung: nur Produkt – „is_set“ und „set_teile“ werden übergangen.
        r = wart.post("/api/material/meldungen", json={"manufacturer": "Testwerk", "model": "Neu gemeldet",
                                                       "folder_id": gid, "is_set": True, "set_teile": "x"})
        assert r.status_code == 201 and not {"set_teile", "is_set"} & set(r.json["meldung"]), r.json
        assert not {"is_set", "set_teile"} & set(zeilen(app, "SELECT * FROM mat_product_request WHERE model = 'Neu gemeldet'")[0])
        # Katalogdatei.
        kopf = {"format": "stroemis-material-katalog", "version": 1,
                "kategorien": [{"name": "Rückbau", "materialart": "metall_hardware", "intervall_monate": 12}]}
        b = _importieren(app, dict(kopf, produkte=[
            {"kategorie": ["Rückbau"], "hersteller": "Testwerk", "modell": "Altset", "artikelnummer": "R-1", "set": True,
             "materialart": "metall_hardware", "bestandteile": [{"bezeichnung": "Tasche", "anzahl": 1}]},
            {"kategorie": ["Rückbau"], "hersteller": "Testwerk", "modell": "Normal", "artikelnummer": "R-2", "set": False,
             "materialart": "metall_hardware", "bestandteile": [{"bezeichnung": "Tasche", "anzahl": 1}]}]), trocken=True)
        assert len(b["fehler"]) == 1 and b["fehler"][0].startswith("produkte[0] (") and "Sets gibt es nicht mehr" in \
            b["fehler"][0] and "Ordner der Art „Set“" in b["fehler"][0], b["fehler"]
        assert "stuecklisten" not in b
        b = _importieren(app, dict(kopf, produkte=[
            {"kategorie": ["Rückbau"], "hersteller": "Testwerk", "modell": "Normal", "artikelnummer": "R-2", "set": False,
             "materialart": "metall_hardware", "bestandteile": [{"bezeichnung": "Tasche", "anzahl": 1}]}]))
        assert not b["fehler"] and b["bestandteillisten"]["neu"] == 1, b
        with open(os.path.join(REPO, "docs", "material-katalog-bestandteile-vorlage.json"), encoding="utf-8") as fh:
            vorlage = json.load(fh)
        assert not any("set" in p for p in vorlage["produkte"])
        b = _importieren(app, vorlage, trocken=True)
        assert not b["fehler"], b["fehler"]
        assert not os.path.exists(os.path.join(REPO, "docs", "material-katalog-set-vorlage.json"))
        with app.app_context():
            from app.material.services import katalog_export
            daten, _, bericht = katalog_export.sammeln()
        assert all("set" not in p for p in daten["produkte"]) and "set_verstoesse" not in bericht
        assert any(p.get("bestandteile") == [{"bezeichnung": "Tasche", "anzahl": 1}] for p in daten["produkte"])
        # Artikel-CSV ohne Set-Spalten; eine Spalte „Set (Inventarnummer)“ aus einem älteren Export ignoriert der
        # Bestandsimport.
        r = wart.get(f"/materialablage/export/{gid}.csv")
        assert r.status_code == 200, r.status_code
        kopfzeile = r.data.decode("utf-8-sig").splitlines()[0]
        assert "Set" not in kopfzeile, kopfzeile
        p = probelauf(wart, gid, csv_bytes([["Hersteller", "Modell", "Seriennummer", "Set (Inventarnummer)"],
                                            ["Testwerk", "HMS Beta", "CSV-1", "M-000001"]])).json
        spalte = next(s for s in p["spalten"] if s["titel"] == "Set (Inventarnummer)")
        assert spalte["zuordnung"] == "ignorieren", spalte
    print("Schnittstelle nach dem Rückbau bestanden.")


# Herkunft: test_material_set_rueckbau::test_rechte_bestandteile
def test_set_rueckbau_rechte_bestandteile():
    """Reiter „Bestandteile“: PUT …/bestandteile und POST /produkte mit Liste nur für die Material-Verwaltung (sonst 403);
    lesen jeder mit Modulzugang."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        gliederung(k["wart"])
        url = f"/api/material/produkte/{ids['hms']}/bestandteile"
        liste = {"bestandteile": [{"bezeichnung": "Beutel", "anzahl": 1}]}
        for rolle in ("wart", "fuehrung", "pruefer", "nutzer"):
            assert k[rolle].put(url, json=liste).status_code == 403, rolle
            assert k[rolle].post("/api/material/produkte", json=dict(liste, category_id=ids["karabiner"],
                                 manufacturer="X", model="Y", material_kind="metall_hardware")).status_code == 403, rolle
        r = k["katalog"].put(url, json=liste)
        assert r.status_code == 200 and r.json["geaendert"] is True, r.get_json()
        for rolle in ("wart", "fuehrung", "pruefer"):
            p = k[rolle].get(f"/api/material/produkte/{ids['hms']}").json["produkt"]
            assert [x["bezeichnung"] for x in p["bestandteile"]] == ["Beutel"], rolle
        assert k["nutzer"].get(f"/api/material/produkte/{ids['hms']}").status_code == 403
    print("Rechte am Reiter „Bestandteile“ bestanden.")


if __name__ == "__main__":
    test_katalog()
    test_listen_und_formular()
    test_artikelnummer_eindeutig()
    test_produkt_variante()
    test_durchsichtige_bilder()
    test_review_befunde_katalog()
    test_laenge_beim_speichern()
    test_import_lange_beschreibung()
    test_bericht_und_journal_mit_zusatz()
    test_regel_produktname()
    test_darstellung()
    test_bemerkung_heisst_so()
    test_formulare_und_dokumente()
    test_pruefpunkt_absatz_text()
    test_pruefpunkt_absatz_ablauf()
    test_bestandteile_katalog()
    test_bestandteile_katalogdatei()
    test_bestandteile_kennung_und_bezeichnung()
    test_bestandteile_stueck_text()
    test_laenge_haekchen_vererbt()
    test_laenge_katalogformat()
    test_laenge_csv_und_import()
    test_laenge_import_einheiten()
    test_laenge_trennung()
    test_produktwechsel_regeln()
    test_produktwechsel_folgen()
    test_transfer_export()
    test_transfer_import_und_rundlauf()
    test_transfer_titelabgleich_und_demo_der_datei()
    test_transfer_alte_formate()
    test_sicherheit_fall_1_gleicher_titel_wie_der_standard()
    test_sicherheit_fall_2_und_3_produkt_hat_den_standard_ausdruecklich()
    test_sicherheit_fall_4_eigenes_formular()
    test_sicherheit_fall_5_kategorie_mit_titel_eines_eigenen_formulars()
    test_sicherheit_zuweisung_kaputter_rumpf()
    test_sicherheit_format_3_hinweise()
    test_sicherheit_demo_vorn_und_trigger()
    test_set_rueckbau_migration_frisch_und_ab_20()
    test_set_rueckbau_migration_25_26_altbestand()
    test_set_rueckbau_trigger_26()
    test_set_rueckbau_schnittstelle()
    test_set_rueckbau_rechte_bestandteile()
    print("Alle Katalog-Tests (Teil A) bestanden.")
