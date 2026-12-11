"""Oberfläche der Materialablage, wie der Server sie ausliefert – Bausteine, die mehrere Funktionen kreuzen:
python tests/test_mat_oberflaeche.py  oder  pytest tests/test_mat_oberflaeche.py

Teil des Plans „Tests der Materialablage nach Funktion umbauen“ (Funktion „oberflaeche“, Teil A). Hier steht, was der
Server in die Seite schreibt, bevor material.js läuft: Seitengerüst mit Hauptnavigation und Menü „Mehr“, Modulnavigation
mit Reitern, „☰“, Lupe und Nummernsuche je Ansicht, die leere Suchzeile oben, Seitentitel und das Produktfoto in der
Produktliste. Wie material.js das alles umhängt, misst und bedient, prüft test_mat_oberflaeche_browser.py.

Bis Dezember 2026 standen diese Prüfungen in test_material_l5.py (test_shell_geruest, Serverteil von
test_katalog_ohne_nummernsuche_knopf_in_suchzeile und test_produktfoto_gross_in_der_produktwahl),
test_material_suchzeile.py (test_markup_je_ansicht, Vorlagenteil von test_katalog_unveraendert),
test_material_vor_merge_3.py (Materialteil von test_seitentitel_vom_server, Brotkrumen der Prüfseite) und
test_material_geraetetest4.py (test_t2_ein_platzhalter) sowie test_plan_p5b_material.py (Serverteil); die Herkunft steht
an jedem Test.

Die Welt wird je Prozess einmal gebaut und je Test kopiert (mat_welt.welt_kopie). Alle Namen und Nummern sind Platzhalter.

  1. Seitengerüst: Hauptnavigation mit Profilmenü und „Mehr“; die öffentliche Prüfseite ohne.
  2. Modulnavigation und Suchzeile je Ansicht und Konto.
  3. Seitentitel und „☰ Kategorien“ vom Server; Brotkrumen der Prüfseite.
  4. Produktfoto in der Produktliste (Bild, Vorschau, Original).
  5. Ordnerleiste („Ordner“/„Kategorien“) und Platzhalter „Wird geladen …“ schon im HTML, je Ansicht und Konto.

Seit Teil B (Einführung, Dezember 2026) dazu der Server-Teil der Übung der Materialablage – aus test_einfuehrung.py
(Teil Materialablage von test_angebot_je_rolle und test_uebungsseiten), test_einfuehrung_material.py (Node-Teil von
test_statisch) und test_einfuehrung_katalog.py (ganz). Die Mechanik der Einführung für alle Module (Sperre, Merker,
Profil, Seiten ohne Übungszweig) bleibt in test_einfuehrung.py; die Übung im Browser prüft
test_mat_oberflaeche_uebung_browser.py.

  6. Angebot je Rolle: Teile der Materialablage, kein Angebot ohne Zugang und in der Übung, „Nicht jetzt“, neue Rolle,
     „unterbrochen“ mit Ablauf.
  7. Übungsseiten: nur die Hülle (kein Banner, kein „Zuletzt besucht“, kein Willkommen, keine Suche), data-darf und Stufe
     des Teils, ein Teil, der nicht gilt, wird übergangen.
  8. Übungsdatei uebung/material.js mit Node: Teile und Abläufe wie app/einfuehrung.py, Bestand aus Platzhaltern.
  9. Übung mit Katalog: Auswahl je Rolle, Übungsseite nur mit Katalogfeldern, Bildausnahme und CSP, Zwischenspeicher,
     DEMO-Kategorie, zwei Änderungen in einer Sekunde.

Seit Teil C1 (plattformweite Dateien, Dezember 2026) der Materialteil von test_module_startseite.py und
test_module_pwa_kontakt.py:
 10. Startseite: Kachel der Materialablage je Rolle, „Meine PSA“, „Zuletzt besucht“ mit Artikeln, die Zahlen wie die
     Übersicht samt „Zu erledigen“, die 404 der Materialablage mit Suchfeld und zuletzt besuchten Zielen.
 11. Fuß der Plattform auf den Seiten der Materialablage und der öffentlichen Prüfseite.
"""
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, WURZEL, anmelden, einfuehrung_von, gliederung, jpeg, katalog_grund,  # noqa: E402
                      katalog_platzhalter, mangel_melden, material_anleitung, neuer_artikel, neues_konto, ordner, post_mangel,
                      pruef_formulare, psa_welt, sql, starten, umgebung, welt_kopie, zeilen)

ZEILE = '<div class="mat-suchzeile mat-suchzeile-oben" id="mat-suchzeile" hidden></div>'
PLATZHALTER = 'placeholder="Inventar-, Serien-, Herstellernr."'
NAV = re.compile(r'<nav class="nav" aria-label="Hauptnavigation">(.*?)</nav>', re.S)
MAT_NAV = re.compile(r'<nav class="mat-nav" aria-label="Materialablage">(.*?)</nav>', re.S)


def _welt(tmp):
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    pruef_formulare(k["katalog"], ids)
    r = k["katalog"].post(f"{API}/produkte/{ids['hms']}/bild", data={"file": (jpeg(300, 450), "platzhalter.jpg")}, headers=H,
                          content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    gid, _ = gliederung(k["wart"])
    a = neuer_artikel(k["wart"], ids["hms"], gid, serial_no="PLATZH-0001")
    r = starten(k["pruefer"], a["id"])
    assert r.status_code in (200, 201), r.get_json()
    pruefung = r.json["pruefung"]["id"]
    r = k["wart"].post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang"})
    assert r.status_code == 201, r.get_json()
    return SimpleNamespace(app=app, k=k, ids=ids, gid=gid, artikel=a["id"], pruefung=pruefung, durchgang=r.json["durchgang"]["id"])


def welt(tmp):
    return welt_kopie(_welt, tmp)


def _titel(html):
    t = re.findall(r"<title>(.*?)</title>", html, re.S)
    assert len(t) == 1, t
    return re.sub(r"\s+", " ", t[0]).strip()


# --- 1. Seitengerüst ------------------------------------------------------------------------------------------------------------

def test_geruest():
    """Die Hauptnavigation trägt das Menü „Mehr“ (verborgen, bis common.js Punkte hineinlegt) innerhalb von <nav> und
    hinter „Abmelden“; der Name steht im Knopf des Profilmenüs und endet mit einem Leerzeichen vor „Profil“ (Vorlesen),
    ohne festes Leerzeichen. Die öffentliche Prüfseite hat keine Hauptnavigation, also auch kein „Mehr“."""
    # Herkunft: test_material_l5.py::test_shell_geruest.
    with tempfile.TemporaryDirectory() as tmp:
        w = welt(tmp)
        for konto in ("adm", "pruefer", "nutzer"):
            nav = NAV.search(w.k[konto].get("/profil").get_data(as_text=True))
            assert nav, konto
            nav = nav.group(1)
            assert 'id="logout"' in nav and '<div class="nav-mehr" hidden>' in nav, konto
            assert 'id="nav-mehr-knopf" aria-expanded="false" aria-controls="nav-mehr-liste"' in nav, konto
            assert '<div class="nav-mehr-liste" id="nav-mehr-liste" hidden></div>' in nav, konto
            assert nav.index('id="nav-profil-knopf"') < nav.index('id="nav-profil-liste"') < nav.index('id="logout"') < nav.index("nav-mehr"), konto
            name = re.search(r'<span class="user">([^<]*)</span>Profil</button>', nav)
            assert name and name.group(1).endswith(" ") and name.group(1).strip(), (konto, name)
            assert "&nbsp;Profil" not in nav, konto
        with w.app.test_client() as gast:
            html = gast.get("/materialablage/pruefen").get_data(as_text=True)
            assert "nav-mehr" not in html and not NAV.search(html)
    print("Seitengerüst bestanden.")


# --- 2. Modulnavigation und Suchzeile -------------------------------------------------------------------------------------------

def _seiten(w):
    """(Pfad, mit Suchzeile oben?, mit Nummernsuche in der Navigation?) – der Katalog hat seine eigene Suchzeile und keine
    Nummernsuche; Produkt und Produktmeldungen die Zeile mit „☰“ allein, ebenso die Prüfung (Plan Phase 5d, F21)."""
    g, a = w.gid, w.artikel
    return [("/materialablage", True, True), ("/materialablage/pruefungen", True, True),
            ("/materialablage/pruefungen?status=ueberfaellig", True, True), ("/materialablage/bestand", True, True),
            (f"/materialablage/ordner/{g}", True, True), (f"/materialablage/artikel/{a}", True, True),
            ("/materialablage/suche?q=PLATZH-NICHTS", True, True), (f"/materialablage/artikel/neu?ordner={g}", True, True),
            (f"/materialablage/ordner/{g}/bericht", True, True), (f"/materialablage/ordner/{g}/import", True, True),
            (f"/materialablage/durchgang/{w.durchgang}", True, True), (f"/materialablage/artikel/{a}/pruefung/neu", True, True),
            ("/materialablage/durchgaenge", True, True), ("/materialablage/bestand/antraege", True, True),
            (f"/materialablage/pruefung/{w.pruefung}", True, True),
            ("/materialablage/katalog", False, False), (f"/materialablage/katalog/produkt/{w.ids['gurt']}", True, False),
            ("/materialablage/katalog/meldungen", True, False)]


def test_modulnavigation_je_ansicht():
    """Jede Ansicht liefert die Modulnavigation mit „☰“ (#mat-side-auf, Text „ Ordner“ bzw. „ Kategorien“, der einzige
    Knopf mit „☰“, aria-controls auf die Leiste) und den Reitern
    (vier, für die Material-Verwaltung dazu „Prüfformulare“) aus. Mit Nummernsuche: Lupe (verborgen, aria-controls) und
    genau EIN Formular mit dem einen Platzhalter „Inventar-, Serien-, Herstellernr.“ und dem langen Namen als
    aria-label, in der Folge ☰ – Reiter – Lupe – Suche. Die leere, verborgene Suchzeile steht zwischen Navigation und
    Inhalt überall außer im Katalog (eigene Zeile). Der Katalog, Produkt und Produktmeldungen haben weder Lupe noch
    Nummernsuche; das „✕“ der Leiste heißt dort „Kategorien schließen“, sonst „Ordnerleiste schließen“."""
    # Herkunft: test_material_suchzeile.py::test_markup_je_ansicht, ::test_katalog_unveraendert (Vorlage seite.html);
    # test_material_l5.py::test_shell_geruest (Modulnavigation), ::test_katalog_ohne_nummernsuche_knopf_in_suchzeile;
    # test_material_geraetetest4.py::test_t2_ein_platzhalter; test_material_vor_merge_3.py::test_materialablage_statisch (✕);
    # test_plan_p5c_navi.py::test_statisch (F11, „☰“ öffnet die Ordnerleiste).
    with tempfile.TemporaryDirectory() as tmp:
        w = welt(tmp)
        gesehen = set()
        for konto in ("adm", "katalog", "wart", "pruefer"):
            for pfad, oben, mit_suche in _seiten(w):
                r = w.k[konto].get(pfad)
                if r.status_code != 200:            # die offene Prüfung eines anderen u. Ä.: dort zählt nur das Gerüst
                    assert konto not in ("wart",), (konto, pfad, r.status_code)
                    continue
                gesehen.add(pfad)
                html = r.get_data(as_text=True)
                assert (ZEILE in html) is oben and html.count('id="mat-suchzeile"') == int(oben), (konto, pfad)
                assert html.count('<form class="mat-suche"') == int(mit_suche), (konto, pfad)
                mnav = MAT_NAV.search(html)
                assert mnav, (konto, pfad)
                mnav = mnav.group(1)
                assert ('id="mat-lupe"' in mnav) is mit_suche and ('name="q"' in mnav) is mit_suche, (konto, pfad)
                assert '<div class="mat-reiter rollrand">' in mnav and 'id="mat-side-auf" aria-controls="mat-side"' in mnav, (konto, pfad)
                # „☰“ (seit DS-04 das Zeichen „menue“) steht an genau einem Knopf, und der öffnet die Ordnerleiste
                # (test_plan_p5c_navi.py::test_statisch, F11).
                striche = re.findall(r"<button\b[^>]*>(?:(?!</button>).)*#sym-menue(?:(?!</button>).)*</button>", html, re.S)
                assert len(striche) == 1 and 'aria-controls="mat-side"' in striche[0], (konto, pfad, striche)
                verwaltung = konto in ("adm", "katalog")
                assert mnav.count('data-nav="') == (5 if verwaltung else 4) and ('data-nav="formulare"' in mnav) is verwaltung, (konto, pfad)
                katalog = pfad.startswith("/materialablage/katalog")
                assert f'<span class="mat-side-auf-text"> {"Kategorien" if katalog else "Ordner"}</span>' in mnav, (konto, pfad)
                zu = "Kategorien schließen" if katalog else "Ordnerleiste schließen"
                assert f'id="mat-side-zu" aria-label="{zu}"><svg class="sym" aria-hidden="true" focusable="false"><use href="#sym-schliessen"></use></svg></button>' in html, (konto, pfad)
                if mit_suche:
                    assert 'id="mat-lupe" aria-controls="mat-suche" aria-expanded="false"' in mnav and " hidden>" in mnav, (konto, pfad)
                    assert '<form class="mat-suche" id="mat-suche" action="/materialablage/suche"' in mnav, (konto, pfad)
                    assert mnav.count(PLATZHALTER) == 1 and 'aria-label="Artikel suchen: Inventar-, Serien- oder Herstellernummer"' in mnav, (konto, pfad)
                    assert 'placeholder="Nummer suchen"' not in html, (konto, pfad)
                    assert mnav.index("mat-side-auf") < mnav.index("mat-reiter") < mnav.index("mat-lupe") < mnav.index("mat-suche"), (konto, pfad)
                if oben:
                    assert html.index("</nav>") < html.index(ZEILE) < html.index('<div id="mat-inhalt">'), (konto, pfad)
        assert len(gesehen) == len(_seiten(w)), gesehen
    print("Modulnavigation je Ansicht bestanden.")


# --- 3. Seitentitel und Brotkrumen der Prüfseite --------------------------------------------------------------------------------

def test_seitentitel_und_pruefseite():
    """Jede Ansicht trägt vom Server vorn ein festes Wort, bis material.js den Namen kennt (V2). Die Leiste heißt im
    Katalog schon im HTML „Kategorien“, „☰“ nur zum Ansehen. Die Seite „Echtheit prüfen“ hat Brotkrumen mit „/ “ am
    folgenden Glied."""
    # Herkunft: test_material_vor_merge_3.py::test_seitentitel_vom_server (Teil Materialablage),
    # ::test_materialablage_statisch (pruefen.html, die Wörter je Ansicht in seite.html; den Namen, den material.js danach
    # setzt, prüft test_mat_oberflaeche_browser.py::seitentitel).
    with tempfile.TemporaryDirectory() as tmp:
        w = welt(tmp)
        c = w.k["katalog"]
        for pfad, titel in (("/materialablage", "Übersicht"), ("/materialablage/pruefungen", "Prüfungen"),
                            ("/materialablage/bestand", "Bestand"), ("/materialablage/katalog", "Katalog"),
                            ("/materialablage/katalog/meldungen", "Produktmeldungen"), ("/materialablage/suche?q=PLATZHALTER", "Suche"),
                            (f"/materialablage/ordner/{w.gid}", "Ordner"), (f"/materialablage/artikel/{w.artikel}", "Artikel"),
                            (f"/materialablage/katalog/produkt/{w.ids['gurt']}", "Produkt"), ("/materialablage/katalog/formulare", "Prüfformulare"),
                            (f"/materialablage/pruefung/{w.pruefung}", "Prüfung"), (f"/materialablage/durchgang/{w.durchgang}", "Prüfdurchgang"),
                            (f"/materialablage/ordner/{w.gid}/bericht", "Jahresbericht"), ("/materialablage/bestand/antraege", "Änderungsanträge")):
            r = c.get(pfad)
            assert r.status_code == 200 and _titel(r.text) == f"{titel} – Materialablage – strömis.de", (pfad, r.status_code, _titel(r.text))
        assert '<svg class="sym" aria-hidden="true" focusable="false"><use href="#sym-menue"></use></svg><span class="mat-side-auf-text"> Kategorien</span>' in c.get("/materialablage/katalog").text
        html = w.k["wart"].get("/materialablage/pruefen").text
        pfad = re.search(r'<div class="mat-pfad">(.*?)</div>', html, re.S)
        assert pfad, html[:400]
        glieder = re.findall(r'<span class="mat-pfad-glied">(.*?)</span>', pfad.group(1), re.S)
        assert glieder[0] == '<a href="/materialablage">Materialablage</a>', glieder
        assert '/ <a href="/materialablage/pruefungen">Prüfungen</a>' in glieder, glieder
        assert all(g.startswith("/ ") for g in glieder[1:]) and " / <a" not in pfad.group(1).replace("</span> <span", ""), glieder
    print("Seitentitel und Prüfseite bestanden.")


# --- 4. Produktfoto in der Produktliste -----------------------------------------------------------------------------------------

def test_produktfoto_in_der_liste():
    """Die Produktliste (Produktwahl in „Artikel anlegen“) nennt zu jedem Produkt mit Foto Bild, Vorschau und Original –
    alle drei abrufbar –, ohne Foto dreimal nichts. Wie die Produktwahl das Foto groß zeigt, prüft der Browser."""
    # Herkunft: test_material_l5.py::test_produktfoto_gross_in_der_produktwahl (Serverteil).
    with tempfile.TemporaryDirectory() as tmp:
        w = welt(tmp)
        c = w.k["wart"]
        treffer = {p["id"]: p for p in c.get(f"{API}/produkte?q=Testwerk&pro_seite=50").json["produkte"]}
        hms, gurt = treffer[w.ids["hms"]], treffer[w.ids["gurt"]]
        assert hms["bild"].startswith("/media/material/web/") and hms["vorschau"].startswith("/media/material/thumb/"), hms
        assert hms["original"].startswith("/media/material/orig/"), hms
        assert all(c.get(hms[x]).status_code == 200 for x in ("bild", "vorschau", "original")), hms
        assert gurt["bild"] is None and gurt["vorschau"] is None and gurt["original"] is None, gurt
    print("Produktfoto in der Liste bestanden.")


# --- 5. Ordnerleiste und Ladeplatz im HTML --------------------------------------------------------------------------------------

def _schale(html):
    """(mit-leiste?, Leiste sichtbar?, Beschriftung der Leiste) aus dem HTML einer Seite der Materialablage."""
    m = re.search(r'<div class="mat-shell( mit-leiste)?" id="mat-shell">', html)
    a = re.search(r'<aside class="mat-side" id="mat-side" aria-label="([^"]+)"( hidden)?>', html)
    assert m and a, html[:400]
    return bool(m.group(1)), not a.group(2), a.group(1)


def test_leiste_und_ladeplatz_vom_server():
    """Ob die Ordnerleiste steht, entscheidet der Server (Plan Phase 5b, B3): mit Leserecht im Bestand auf Übersicht,
    Prüfungen, Ordner und Artikel, nicht im Bestand (dort ist der Baum der Inhalt); im Katalog die Leiste „Kategorien“
    (Überschrift als Link, „✕ Kategorien schließen“, „☰ Kategorien“). Jede Seite hat im Inhalt den Platzhalter „Wird geladen …“, bis material.js zeichnet."""
    # Herkunft: test_plan_p5b_material.py::server (Material) und ::test_statisch (_mit_leiste, mat-laedt im HTML); das
    # Mitglied ohne Leserecht und die Übung prüft test_mat_oberflaeche_browser.py::leiste_ohne_leserecht_und_uebung.
    with tempfile.TemporaryDirectory() as tmp:
        w = welt(tmp)
        wart = w.k["wart"]
        for pfad, erwartet in ((f"/materialablage/ordner/{w.gid}", (True, True, "Ordner")), ("/materialablage", (True, True, "Ordner")),
                               ("/materialablage/pruefungen", (True, True, "Ordner")), (f"/materialablage/artikel/{w.artikel}", (True, True, "Ordner")),
                               ("/materialablage/bestand", (False, False, "Ordner")), ("/materialablage/katalog", (True, True, "Kategorien"))):
            html = wart.get(pfad).get_data(as_text=True)
            assert _schale(html) == erwartet, (pfad, _schale(html))
            assert '<p class="help mat-laedt">Wird geladen …</p>' in html, pfad
        kat = wart.get("/materialablage/katalog").get_data(as_text=True)
        assert '<a class="zwischentitel" href="/materialablage/katalog">Kategorien</a>' in kat and 'aria-label="Kategorien schließen"' in kat
        assert '<span class="mat-side-auf-text"> Kategorien</span>' in kat
    print("Leiste und Ladeplatz bestanden.")


# --- 6. Übung der Materialablage: Angebot je Rolle -----------------------------------------------------------------------------
# Seit Teil B (Einführung) hier; die Mechanik der Einführung (Sperre, Merker, Profilabschnitt, Seiten ohne Übungszweig, die
# Angebote der übrigen Module) prüft weiter tests/test_einfuehrung.py.

def _teile_im_angebot(c, pfad):
    e, r, _ = einfuehrung_von(c, pfad)
    assert r.status_code == 200, (pfad, r.status_code)
    return [x["teil"] for x in e["angebot"]], e


def test_uebung_angebot_je_rolle():
    """Die Teile der Übung, die die Materialablage einem Konto anbietet: Mitglied ohne Freigabe den Grundteil, Prüfer dazu
    „Prüfer“, Materialwart „Materialwart“, Material-Verwaltung „Materialwart“ und „Verwaltung“ – auf jeder Seite des
    Moduls, auch der Artikelseite nach einem QR-Scan. Kein Angebot auf 404-Seiten des Moduls, ohne Modulzugang und in der
    Übung. „Nicht jetzt“ für alle Teile beendet das Angebot; eine neue Rolle bietet nur ihren Teil an; „unterbrochen“
    bietet das Fortsetzen mit dem Stand an, ein späterer Ablauf führt mit ablauf=n hin."""
    # Herkunft: test_einfuehrung.py::test_angebot_je_rolle (Teil Materialablage).
    from app import einfuehrung
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        pruefer = t.k["pruefer"]
        assert _teile_im_angebot(t.mitglied, "/materialablage")[0] == ["grund"]
        assert _teile_im_angebot(pruefer, "/materialablage")[0] == ["grund", "pruefer"]
        assert _teile_im_angebot(t.w, "/materialablage")[0] == ["grund", "materialwart"]
        an, e = _teile_im_angebot(t.k["katalog"], "/materialablage/katalog")
        assert an == ["grund", "materialwart", "verwaltung"], an
        assert e["modul"] == "material" and e["name"] == "Materialablage" and e["uebung"] is None
        assert e["zu"] == "zur Materialablage" and e["bleibt"] == "Dein echter Bestand bleibt unverändert."
        assert e["angebot"][0] == {"teil": "grund", "titel": "Grundteil", "minuten": 5, "zustand": "offen", "ablauf": 0,
                                   "ablaeufe": 3, "ablauf_titel": "Zurechtfinden", "am": "",
                                   "adresse": "/materialablage?uebung=grund"}
        assert _teile_im_angebot(t.w, f"/materialablage/artikel/{t.art[0]}")[0] == ["grund", "materialwart"]
        # Kein Angebot: Artikel und Ordner, die es nicht gibt, ein Konto ohne Modulzugang, eine Seite in der Übung.
        for c, pfad in ((t.mitglied, "/materialablage/artikel/987654"), (t.mitglied, "/materialablage/ordner/987654"),
                        (t.person, "/materialablage"), (t.mitglied, "/materialablage?uebung=grund")):
            e, r, html = einfuehrung_von(c, pfad)
            assert e is None or e["angebot"] == [], (pfad, e)
            if e is None:
                assert "js/einfuehrung.js" in html or r.status_code in (302,), pfad
        # „Nicht jetzt“: alle angebotenen Teile abgelehnt – danach kein Angebot.
        for teil in ("grund", "pruefer"):
            assert pruefer.put(f"/api/einfuehrung/material/{teil}", json={"zustand": "abgelehnt"}).status_code == 200
        assert _teile_im_angebot(pruefer, "/materialablage")[0] == []
        # Neue Rolle (Verwalterfreigabe an einem Ordner): nur ihr Teil.
        sql(t.app, "INSERT INTO mat_folder_grant (folder_id, user_id, permission, valid_until, granted_by, created_at) "
                   "VALUES (?, ?, 'verwalten', NULL, 1, '2026-11-03T00:00:00+00:00')", (t.lager, t.k["pruefer_id"]))
        assert _teile_im_angebot(pruefer, "/materialablage")[0] == ["materialwart"]
        # Unterbrochen: Angebot zum Fortsetzen mit dem Stand; ein späterer Ablauf führt mit ablauf=n hin.
        assert t.mitglied.put("/api/einfuehrung/material/grund", json={"zustand": "unterbrochen", "ablauf": 0}).status_code == 200
        an, e = _teile_im_angebot(t.mitglied, "/materialablage/bestand")
        assert an == ["grund"] and e["angebot"][0]["zustand"] == "unterbrochen"
        alt = einfuehrung.TEILE["material"]
        einfuehrung.TEILE["material"] = (dict(alt[0], ablaeufe=("Zurechtfinden", "Artikel finden", "Mangel melden")),) + alt[1:]
        try:
            assert t.mitglied.put("/api/einfuehrung/material/grund", json={"zustand": "unterbrochen", "ablauf": 2}).status_code == 200
            g = _teile_im_angebot(t.mitglied, "/materialablage")[1]["angebot"][0]
            assert (g["ablauf"], g["ablaeufe"], g["ablauf_titel"]) == (2, 3, "Mangel melden"), g
            assert g["adresse"] == "/materialablage?uebung=grund&ablauf=2", g
        finally:
            einfuehrung.TEILE["material"] = alt
    print("Übung: Angebot je Rolle bestanden.")


# --- 7. Übungsseiten der Materialablage ----------------------------------------------------------------------------------------

def _darf(html):
    return json.loads(re.search(r'data-darf="([^"]*)"', html).group(1).replace("&#34;", '"'))


def _rechte(html):
    return json.loads(re.search(r"window\.STROEMIS = \{ user: (\{.*?\}), mapCenter", html).group(1))["rechte"]


def test_uebungsseiten():
    """Eine Seite der Materialablage in der Übung ist nur die Hülle: kein Banner (Mangel), kein „Zuletzt besucht“, kein
    Willkommen (auch nicht gemerkt), keine Datenbanksuche und keine Weiterleitung der Suche; ein fremder Artikel ist die
    Hülle mit der Kennung der Adresse, „Artikel anlegen“ auch ohne Verwalterrecht die Hülle. Titel mit „Übung · “, die
    Skripte der Übung zwischen common.js und material.js, data-darf des Teils mit der eigenen Kennung, Stufe des Teils in
    rechte.material. Ein Teil, der für das Konto nicht gilt, wird übergangen – normale Seite ohne erhöhte Rechte."""
    # Herkunft: test_einfuehrung.py::test_uebungsseiten (Teil Materialablage; Riegenkarten, Strömipedia und Ankerplätze
    # bleiben dort).
    from app import einfuehrung
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        iid = t.art[0]
        with post_mangel():
            assert mangel_melden(t.w, iid).status_code == 201              # gesperrt: Banner schon im HTML
        assert 'class="mat-banner' in t.w.get(f"/materialablage/artikel/{iid}").get_data(as_text=True)
        ziele = f"start:ziele:{t.k['wart_id']}"
        sql(t.app, "DELETE FROM mat_meta WHERE schluessel = ?", (ziele,))
        e, r, html = einfuehrung_von(t.w, f"/materialablage/artikel/{iid}?uebung=grund")
        assert r.status_code == 200 and e["uebung"] == "grund" and e["angebot"] == []
        assert 'class="mat-banner' not in html and "Platzhalter: Mangel" not in html
        assert not zeilen(t.app, "SELECT 1 FROM mat_meta WHERE schluessel = ?", (ziele,)), "kein „Zuletzt besucht“"
        assert "<title>Übung · Artikel – Materialablage – strömis.de</title>" in html
        assert "js/einfuehrung.js" in html and "js/uebung/material.js" in html
        assert html.index("js/common.js") < html.index("js/einfuehrung.js") < html.index("js/uebung/material.js") \
            < html.index("material/material.js")
        assert _darf(html) == dict(einfuehrung.DARF_MATERIAL["grund"], uid=t.k["wart_id"]), _darf(html)
        # Ein fremder Artikel ist in der Übung keine Fehlerseite – nur die Hülle mit der Kennung der Adresse.
        e, r, html = einfuehrung_von(t.mitglied, "/materialablage/artikel/900000011?uebung=grund")
        assert r.status_code == 200 and '"id": 900000011' in re.search(r'data-daten="([^"]*)"', html).group(1).replace("&#34;", '"')
        # Willkommen: in der Übung weder gezeigt noch gemerkt (die Anleitung „Materialablage“ gibt es).
        material_anleitung(t.adm)
        e, r, html = einfuehrung_von(t.mitglied, "/materialablage?uebung=grund")
        assert 'id="mat-willkommen"' not in html and e["anleitung"]
        assert not zeilen(t.app, "SELECT 1 FROM mat_meta WHERE schluessel = ?", (f"willkommen:{t.mitglied_id}",))
        assert 'id="mat-willkommen"' in t.mitglied.get("/materialablage").get_data(as_text=True)
        # Suche: in der Übung ohne Datenbanksuche und ohne Weiterleitung.
        assert t.w.get("/materialablage/suche?q=PSA-2").status_code == 302
        r = t.w.get("/materialablage/suche?q=PSA-2&uebung=grund")
        assert r.status_code == 200 and 'data-ansicht="suche"' in r.get_data(as_text=True)
        # Artikel anlegen: auch ohne Verwalterrecht die Hülle (der Teil „Materialwart“ gilt aber nur für Materialwarte).
        assert t.mitglied.get("/materialablage/artikel/neu").status_code == 403
        assert t.mitglied.get("/materialablage/artikel/neu?uebung=grund").status_code == 200
        r = t.w.get("/materialablage/artikel/neu?ordner=900000002&uebung=materialwart")
        assert r.status_code == 200 and "&#34;ordner&#34;: 900000002" in r.get_data(as_text=True)
        # Stufe des Teils: die Material-Verwaltung im Teil „Verwaltung“ mit Katalog und allem.
        e, r, html = einfuehrung_von(t.k["katalog"], "/materialablage?uebung=verwaltung")
        darf = _darf(html)
        assert darf["katalog"] and darf["alles"] and _rechte(html)["material"] == 3
        # Ein Teil, der nicht gilt (oder den es nicht gibt), wird übergangen – normale Seite, keine erhöhten Rechte.
        for pfad in ("/materialablage?uebung=verwaltung", "/materialablage?uebung=pruefer", "/materialablage?uebung=gibtsnicht"):
            e, r, html = einfuehrung_von(t.mitglied, pfad)
            assert r.status_code == 200 and e["uebung"] is None and "js/uebung/" not in html, pfad
            assert "<title>Übung" not in html and _rechte(html)["material"] == 1, pfad
            darf = _darf(html)
            assert not darf["katalog"] and not darf["verwalten"] and not darf["pruefen"], darf
    print("Übungsseiten bestanden.")


# --- 8. Übungsdatei der Materialablage (mit Node ausgeführt) ---------------------------------------------------------------

def _node():
    for kandidat in ("/home/harness/devtools/node/bin/node", shutil.which("node") or ""):
        if kandidat and os.path.isfile(kandidat):
            return kandidat
    return None


def test_uebungsdatei_teile_und_bestand():
    """Die Übungsdatei app/static/js/uebung/material.js, mit Node ausgeführt (S.einfuehrung.modul abgefangen): Teile und
    Abläufe wie app/einfuehrung.py (Titel, Startadresse), jeder Ablauf beginnt in der Materialablage, hat mindestens vier
    Schritte, und jeder Schritt, der auf eine Aktion wartet, hat eine probe für die Durchläufe. Der Bestand der Übung:
    drei Übungsartikel und -produkte (Hersteller „Übung“, ohne Prüfintervall und Lebensdauer), ohne Katalog nur das
    Übungsformular mit drei Platzhalter-Punkten, Ordner mit „Übung“ (oder Systemordner), Prüfer der früheren Prüfungen
    eine Übungsperson; mindestens 20 Antworten für die Schicht der Übung. Ohne Node übersprungen. (Dass die Datei nur
    Platzhalter nennt, prüft test_regeln_quelltext.py::test_uebungsdatei_material_nur_platzhalter.)"""
    # Herkunft: test_einfuehrung_material.py::test_statisch (Node-Teil und die Platzhalter des Bestands).
    node = _node()
    if not node:
        print("Übungsdatei übersprungen – kein Node")
        return
    from app import einfuehrung
    skript = ("const reg = {}; globalThis.window = globalThis; globalThis.document = { getElementById: () => null };"
              "globalThis.S = { einfuehrung: { modul(n, d) { reg[n] = d; } } };"
              f"require({json.dumps(os.path.join(WURZEL, 'app/static/js/uebung/material.js'))});"
              "const d = reg.material; const out = {};"
              "for (const [k, t] of Object.entries(d.teile)) out[k] = t.ablaeufe.map((a) => [a.titel, a.start, a.schritte.length,"
              " a.schritte.filter((s) => s.warten && !s.probe && !s.warten.klick).length]);"
              "out._bestand = d.bestand(); out._antworten = d.antworten.length;"
              "console.log(JSON.stringify(out));")
    r = subprocess.run([node, "-e", skript], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    teile = json.loads(r.stdout)
    assert set(teile) - {"_bestand", "_antworten"} == {t["teil"] for t in einfuehrung.TEILE["material"]}, teile.keys()
    for t in einfuehrung.TEILE["material"]:
        ablaeufe = teile[t["teil"]]
        assert [a[0] for a in ablaeufe] == list(t["ablaeufe"]), (t["teil"], ablaeufe)
        assert ablaeufe[0][1] == t["start"], (t["teil"], ablaeufe[0])
        for titel, start, schritte, ohne_probe in ablaeufe:
            assert start.startswith("/materialablage") and schritte >= 4 and not ohne_probe, (t["teil"], titel)
    b = teile["_bestand"]
    assert {a["inventory_no"] for a in b["artikel"]} == {"Ü-0001", "Ü-0002", "Ü-0003"}, b
    assert [p["model"] for p in b["produkte"]] == ["Übungsgurt", "Übungshelm", "Übungsseil"]
    assert all(p["manufacturer"] == "Übung" and p["interval_months"] is None and p["lifetime_years"] is None
               for p in b["produkte"]), b["produkte"]
    # Ohne Katalog (STROEMIS.einfuehrung.katalog fehlt): nur das Übungsformular mit drei Platzhalter-Punkten.
    assert [f["titel"] for f in b["formulare"]] == ["Übungsformular"]
    assert [p["art"] for p in b["formulare"][0]["punkte"]] == ["yesno", "text", "number"]
    assert all(p["text"].startswith("Platzhalter") for p in b["formulare"][0]["punkte"])
    assert all("Übung" in o["name"] or o["system_kind"] for o in b["ordner"])
    assert b["pruefungen"] and all(p["pruefer"].startswith("Übungsperson") for p in b["pruefungen"]), b["pruefungen"]
    assert teile["_antworten"] >= 20
    print("Übungsdatei bestanden.")


# --- 9. Übung mit Produkten und Prüfformularen aus dem Katalog (Wunsch vom 04.11.2026) ---------------------------------------
# app/einfuehrung.py katalog_material: je Rolle (Gurt, Seil, Helm – ohne Helm ein Karabiner) das passende Produkt, nicht
# DEMO, ohne laufenden Rückruf, mit geltendem Formular (katalog.formular_fuer_produkt), Bild zuerst, sonst kleinste
# Kennung. Platzhalter-Katalog: mat_welt.katalog_platzhalter. Bis Dezember 2026 in test_einfuehrung_katalog.py.

FELDER = {"hersteller", "modell", "beschreibung", "artikelnummer", "norm", "materialart", "kategorie", "intervall",
          "lebensdauer", "bild", "dokumente", "formular"}
GESPERRT = "In der Übung gesperrt – es wird nichts gespeichert."
MITGLIED_KATALOG = "mitglied-katalog@example.invalid"


def _katalog_welt(tmp):
    """umgebung() mit dem Platzhalter-Katalog, einem Mitglied (Stufe 1) und einem Konto ohne Modulzugang, dazu eine
    Gliederung mit Lager und einem Gurt mit „geheimer“ Seriennummer (darf nie in einer Übungsseite stehen)."""
    app, k = umgebung(tmp)
    ids = katalog_platzhalter(app)
    neues_konto(app, MITGLIED_KATALOG, name="Mitglied Platzhalter", stufe=1)
    neues_konto(app, "ohne-zugang@example.invalid", name="Ohne Zugang", stufe=0)
    gid, _ = gliederung(k["adm"], name="Platzhalter-Gliederung")
    lager = ordner(k["wart"], gid, "Platzhalter-Lager")
    a = neuer_artikel(k["wart"], ids["gurt"], lager, serial_no="GEHEIM-SN-1", manufactured_on="2025-01")
    return SimpleNamespace(app=app, k=k, ids=ids, artikel=a)


def katalog_welt(tmp):
    """_katalog_welt, je Prozess einmal gebaut und kopiert (mat_welt.welt_kopie); w.mitglied und w.ohne_zugang sind
    angemeldet."""
    w = welt_kopie(_katalog_welt, tmp)
    w.mitglied = anmelden(w.app, MITGLIED_KATALOG, "passwort1")
    w.ohne_zugang = anmelden(w.app, "ohne-zugang@example.invalid", "passwort1")
    return w


def _auswahl(app):
    with app.test_request_context():
        from app import einfuehrung
        return einfuehrung.katalog_material()


def _vergessen(app):
    with app.app_context():
        from app import einfuehrung
        einfuehrung.katalog_vergessen()


def _modelle(a):
    return {r: (p["modell"] if p else None) for r, p in a["produkte"].items()}


def _bilder(app):
    return sorted(u for p in _auswahl(app)["produkte"].values() if p and p["bild"] for u in p["bild"].values())


def _pruefsumme(app):
    con = sqlite3.connect(app.config["DB_PATH"])
    try:
        return hashlib.sha256("\n".join(con.iterdump()).encode()).hexdigest()
    finally:
        con.close()


def test_katalog_auswahl():
    """Ohne Katalog der Platzhalter für jede Rolle. Mit Katalog: Gurt mit Bild vor ohne, DEMO und Rückruf nicht,
    Materialart passend; Seil das mit Formular; ohne Helme ein Karabiner – ein Produkt in einer Helm-Kategorie geht vor.
    Dieselbe Auswahl bei jedem Aufruf, je Produkt nur die Katalogfelder; Formulare je Produkt einmal, mit Stelle der
    Kategorie des Standards und der Heimat, Absatz und „optional“ bleiben. Gilt für ein Produkt kein Formular mehr, nimmt
    die Auswahl das nächste (das DEMO-Kennzeichen eines Formulars zählt nicht, wie im Export); ohne aktives Formular nur
    Platzhalter."""
    # Herkunft: test_einfuehrung_katalog.py::test_auswahl.
    from app.material.services import katalog
    with tempfile.TemporaryDirectory() as tmp:
        app, _k = welt_kopie(umgebung, tmp)
        assert _auswahl(app) == {"produkte": {"gurt": None, "seil": None, "helm": None}, "formulare": []}
        ids = katalog_platzhalter(app)
        a = _auswahl(app)
        assert _modelle(a) == {"gurt": "Gurt mit Bild", "seil": "Seil mit Formular", "helm": "Karabiner"}, a
        assert a == _auswahl(app), "dieselbe Auswahl bei jedem Aufruf"
        for p in a["produkte"].values():
            assert set(p) == FELDER, set(p) ^ FELDER
        g, s, h = (a["produkte"][r] for r in ("gurt", "seil", "helm"))
        assert g["kategorie"] == ["Platzhalter-Ausrüstung", "Gurte"] and g["artikelnummer"] == "PH-1"
        assert g["intervall"] == {"monate": 12, "quelle": "Produkt"} and g["lebensdauer"]["jahre"] == 10
        assert g["bild"]["web"].startswith("/media/material/web/") and g["bild"]["vorschau"].startswith("/media/material/thumb/")
        assert s["bild"] is None and s["intervall"] == {"monate": 6, "quelle": "Kategorie „Seile“"}
        assert g["dokumente"] == [{"titel": "Platzhalter-Anleitung", "art": "gebrauchsanleitung", "version": "",
                                   "gueltig_ab": "2026-01-01", "datei": False, "groesse": 0}]
        f = a["formulare"]
        assert [x["titel"] for x in f] == ["Platzhalter Gurte", "Platzhalter Seil", "Platzhalter Karabiner"]
        assert [g["formular"], s["formular"], h["formular"]] == [0, 1, 2]
        assert f[0]["kategorie"] == 1 and f[1]["kategorie"] is None and f[0]["quelle"] == "Standard der Kategorie „Gurte“"
        assert f[0]["heimat"] == 1 and f[1]["heimat"] == 1 and f[1]["quelle"] == "dem Produkt zugewiesen"
        assert f[0]["punkte"][0] == {"gruppe": "Platzhalter A", "untergruppe": "", "text": "Platzhalter Ja/Nein\nmit Absatz",
                                     "art": "yesno", "pflicht": True, "soll": "nein"}   # Untergruppe seit Schritt 39
        assert f[0]["punkte"][1]["pflicht"] is False
        with app.test_request_context():
            helme = katalog.kategorie_anlegen({"name": "Helme", "parent_id": ids["kategorien"]["Gurte"],
                                               "default_interval_months": 6})
            katalog.produkt_anlegen({"category_id": helme, "manufacturer": "Platzhalter", "model": "Helm",
                                     "material_kind": "sonstiges"})
        assert _modelle(_auswahl(app))["helm"] == "Helm"
        # Die eine Stelle für das geltende Formular (am Katalog ändert sich nichts – den Zwischenspeicher leert der Test).
        echt = katalog.formular_fuer_produkt
        for pid, statt in ((ids["gurt"], "Gurt ohne Bild"), (ids["seil"], "Seil DEMO-Formular")):
            try:
                katalog.formular_fuer_produkt = lambda x, pid=pid: None if x == pid else echt(x)
                _vergessen(app)
                rolle = "gurt" if pid == ids["gurt"] else "seil"
                assert _modelle(_auswahl(app))[rolle] == statt, (rolle, _modelle(_auswahl(app)))
            finally:
                katalog.formular_fuer_produkt = echt
                _vergessen(app)
        sql(app, "UPDATE mat_form SET active = 0")
        _vergessen(app)
        assert _modelle(_auswahl(app)) == {"gurt": None, "seil": None, "helm": None}
    print("Katalog: Auswahl bestanden.")


def test_katalog_uebungsseite():
    """STROEMIS.einfuehrung.katalog trägt auf jeder Übungsseite (je Teil) nur Katalogfelder – keine Kennung, kein Artikel,
    keine Bestandszahl, keine Person, kein Journal; Prüfpunkte mit Absatz wie im Formular. Ohne Übung kein Katalog. Die
    Datenbank bleibt unverändert."""
    # Herkunft: test_einfuehrung_katalog.py::test_uebungsseite.
    with tempfile.TemporaryDirectory() as tmp:
        w = katalog_welt(tmp)
        vorher = _pruefsumme(w.app)
        geheim = ("GEHEIM-SN-1", w.artikel["inventory_no"], "Platzhalter-Lager", "Platzhalter-Gliederung", "fuehrung@example.org",
                  "Platzhalter-Rückruf")
        for c, pfad in ((w.mitglied, "/materialablage?uebung=grund"), (w.k["pruefer"], "/materialablage/artikel/900000012?uebung=pruefer"),
                        (w.k["wart"], "/materialablage/artikel/neu?ordner=900000002&uebung=materialwart"),
                        (w.k["katalog"], "/materialablage/katalog?uebung=verwaltung")):
            e, r, html = einfuehrung_von(c, pfad)
            assert r.status_code == 200 and e["uebung"], (pfad, r.status_code)
            kat = e["katalog"]
            assert _modelle(kat) == {"gurt": "Gurt mit Bild", "seil": "Seil mit Formular", "helm": "Karabiner"}, pfad
            text = json.dumps(kat, ensure_ascii=False)
            for wort in ('"id"', "bestand", "artikel_gesamt", "journal", "inventory", "serial", "uploaded", "created",
                         "demo", "rueckruf"):
                assert wort not in text, (pfad, wort)
            assert not any(x in html for x in geheim), pfad
            assert "Platzhalter Ja/Nein\\nmit Absatz" in html
        e, r, html = einfuehrung_von(w.mitglied, "/materialablage")
        assert e and not e.get("uebung") and "katalog" not in e
        assert _pruefsumme(w.app) == vorher
    print("Katalog: Übungsseite bestanden.")


def test_katalog_sperre_und_csp():
    """Aus der Übung (Referer oder Kopfzeile) laden genau die Bilder der Auswahl (Web- und Vorschaufassung, nur GET); ein
    fremdes Bild, DEMO, das Original, ein Herstellerdokument, ein falscher Pfad und jede andere Methode sind gesperrt.
    Ohne Übung genügt der Modulzugang. Die CSP der Übungsseite nennt genau diese Bilder – sonst bleibt es bei /static/;
    die Datenbank bleibt unverändert."""
    # Herkunft: test_einfuehrung_katalog.py::test_sperre_und_csp.
    from app.material.services import katalog
    with tempfile.TemporaryDirectory() as tmp:
        w = katalog_welt(tmp)
        bilder = _bilder(w.app)
        assert len(bilder) == 4, bilder                  # Gurt und Karabiner, je Web- und Vorschaufassung
        with w.app.test_request_context():
            fremd = katalog.bild_url(katalog.produkt(w.ids["seil_ohne_formular"])["image"])
            demo = katalog.bild_url(katalog.produkt(w.ids["gurt_demo"])["image"], "thumb")
            original = katalog.bild_url(katalog.produkt(w.ids["gurt"])["image"], "orig")
        vorher = _pruefsumme(w.app)
        ref = {"Referer": "http://localhost/materialablage/katalog/produkt/900000021?uebung=verwaltung"}
        for kopf in (ref, {"X-Uebung": "1"}):
            for url in bilder:
                r = w.mitglied.get(url, headers=kopf)
                assert r.status_code == 200 and r.mimetype == "image/jpeg", (url, kopf, r.status_code)
                for methode in ("head", "post", "put", "delete"):
                    r = getattr(w.mitglied, methode)(url, headers=kopf)
                    assert r.status_code == 403, (methode, url, r.status_code)
            for url in (fremd, demo, original, "/media/material/dok/x.pdf", bilder[0] + "x", bilder[0].replace("/material/", "/")):
                r = w.mitglied.get(url, headers=kopf)
                assert r.status_code == 403 and GESPERRT in r.get_data(as_text=True), (url, kopf, r.status_code)
        assert w.mitglied.get(fremd).status_code == 200
        csp = w.mitglied.get("/materialablage?uebung=grund").headers["Content-Security-Policy"]
        img = re.search(r"img-src ([^;]*);", csp).group(1).split()
        assert sorted(q for q in img if "/media/" in q) == [f"localhost{u}" for u in bilder], img
        assert "localhost/static/" in img and re.search(r"media-src localhost/static/ blob:;", csp), csp
        assert "/media/" not in csp.replace(re.search(r"img-src [^;]*;", csp).group(0), "")
        assert "/media/" not in w.mitglied.get("/materialablage").headers["Content-Security-Policy"]
        assert _pruefsumme(w.app) == vorher
    print("Katalog: Sperre und CSP bestanden.")


def test_katalog_zwischenspeicher_und_bildausnahme():
    """Sicherheitsprüfung vom 04.11.2026, Befund 1: Ohne Anmeldung, ohne Modulzugang, mit anderer Methode oder an einem
    anderen Pfad rechnet keine Übungsanfrage die Auswahl; mit Anmeldung rechnet sie einmal je Katalog-Stand – nicht je
    Seite und Bild. Eine Änderung über die Dienste rechnet sofort neu, nach Ablauf der Frist die nächste Anfrage."""
    # Herkunft: test_einfuehrung_katalog.py::test_zwischenspeicher_und_bildausnahme.
    import time
    from app import einfuehrung
    with tempfile.TemporaryDirectory() as tmp:
        w = katalog_welt(tmp)
        bilder = _bilder(w.app)
        assert len(bilder) == 4, bilder
        _vergessen(w.app)
        echt, aufrufe = einfuehrung._katalog_rechnen, []

        def zaehlen():
            aufrufe.append(1)
            return echt()

        anon = w.app.test_client()
        ref = {"Referer": "http://localhost/materialablage?uebung=grund"}
        einfuehrung._katalog_rechnen = zaehlen
        try:
            for c in (anon, w.ohne_zugang):
                for kopf in ({"X-Uebung": "1"}, ref):
                    for url in bilder + ["/media/material/web/x.jpg", "/media/material/orig/x.jpg", "/media/web/x.jpg"]:
                        r = c.get(url, headers=kopf)
                        assert r.status_code == 403 and GESPERRT in r.get_data(as_text=True), (url, r.status_code)
            for methode in ("head", "post", "put", "delete"):
                assert getattr(w.mitglied, methode)(bilder[0], headers={"X-Uebung": "1"}).status_code == 403, methode
            for url in ("/media/material/web/x y.jpg", "/media/material/dok/x.pdf", "/media/material/web/"):
                assert w.mitglied.get(url, headers={"X-Uebung": "1"}).status_code == 403, url
            assert aufrufe == [], "Auswahl ohne Anmeldung, Zugang, mit anderer Methode oder an anderem Pfad gerechnet"

            def dauer(**kw):                    # ohne Anmeldung kostet X-Uebung nicht mehr als ohne (großzügige Grenze)
                t = time.perf_counter()
                for _ in range(20):
                    anon.get(bilder[0], **kw)
                return (time.perf_counter() - t) / 20
            assert dauer(headers={"X-Uebung": "1"}) < dauer() * 3 + 0.01
            for _ in range(2):                  # zwei Übungsseiten und alle Bilder – einmal gerechnet
                e, r, _html = einfuehrung_von(w.mitglied, "/materialablage?uebung=grund")
                assert _modelle(e["katalog"])["gurt"] == "Gurt mit Bild"
                for url in bilder:
                    assert w.mitglied.get(url, headers={"X-Uebung": "1"}).status_code == 200, url
            assert len(aufrufe) == 1, aufrufe
            pf = w.k["katalog"].get(f"/api/material/formulare/{w.ids['form_gurte']}").json["formular"]["formular_id"]
            assert w.k["katalog"].put(f"/api/material/formular-pool/{pf}/zuweisung",
                                      json={"kategorien": [], "produkte": []}).status_code == 200
            e, r, _html = einfuehrung_von(w.mitglied, "/materialablage?uebung=grund")
            assert len(aufrufe) == 2 and _modelle(e["katalog"])["gurt"] is None, (aufrufe, _modelle(e["katalog"]))
            assert w.mitglied.get(bilder[0], headers={"X-Uebung": "1"}).status_code in (200, 403)
            assert len(aufrufe) == 2
            frist = einfuehrung.KATALOG_FRIST
            einfuehrung.KATALOG_FRIST = 0
            try:
                einfuehrung_von(w.mitglied, "/materialablage?uebung=grund")
            finally:
                einfuehrung.KATALOG_FRIST = frist
            assert len(aufrufe) == 3
        finally:
            einfuehrung._katalog_rechnen = echt
    print("Katalog: Zwischenspeicher und Bildausnahme bestanden.")


def test_katalog_demo_kategorie():
    """Sicherheitsprüfung vom 04.11.2026, Befund 4: Ein Produkt ohne eigenes Kennzeichen in einer Kategorie unter einer
    DEMO-Kategorie (so legt es die Oberfläche an) mit einem Standardformular ohne Kennzeichen – die Übung nimmt es nicht,
    wie der Export; neben dem Platzhalter-Katalog bleibt sein Formular draußen."""
    # Herkunft: test_einfuehrung_katalog.py::test_demo_kategorie.
    from werkzeug.datastructures import FileStorage
    from app.material.services import katalog
    with tempfile.TemporaryDirectory() as tmp:
        app, _k = welt_kopie(umgebung, tmp)
        with app.test_request_context():
            wurzel = katalog.kategorie_anlegen({"name": "DEMO-Beispiel (Platzhalter)"}, demo=True)
            gurte = katalog.kategorie_anlegen({"name": "Gurte", "parent_id": wurzel, "default_interval_months": 6})
            # Zuerst angelegt (kleinste Kennung) und mit Bild – ohne die DEMO-Regel stünde es vorn.
            pid = katalog.produkt_anlegen({"category_id": gurte, "manufacturer": "Platzhalter", "model": "Gurt in DEMO",
                                           "material_kind": "textil", "lifetime_years": 10})
            katalog.produkt_bild_setzen(pid, FileStorage(stream=jpeg(), filename=f"{pid}.jpg", content_type="image/jpeg"))
            pf, fid = katalog.pool_anlegen({"kategorie_id": gurte, "titel": "Platzhalter DEMO-Kategorie",
                                            "punkte": [{"text": "Platzhalter", "art": "yesno", "soll": "ja"}]})
            katalog.formular_aktivieren(fid)
            katalog.zuweisung_setzen(pf, {"kategorien": [gurte]})
            assert katalog.produkt_ist_demo(katalog.produkt(pid)) and katalog.formular_ist_demo(katalog.formular(fid))
        assert _modelle(_auswahl(app))["gurt"] is None
        katalog_platzhalter(app)
        a = _auswahl(app)
        assert _modelle(a)["gurt"] == "Gurt mit Bild", _modelle(a)
        assert "Platzhalter DEMO-Kategorie" not in [f["titel"] for f in a["formulare"]]
    print("Katalog: DEMO-Kategorie bestanden.")


def test_katalog_zwei_aenderungen_in_einer_sekunde():
    """Nachtrag zum Formular-Pool: Zwei Änderungen in derselben Sekunde – per SQL von Hand, ohne updated_at und ohne den
    Speicher zu leeren – sieht die Auswahl beide (Zähler mat_meta.katalog_stand); Lesen allein zählt nicht hoch."""
    # Herkunft: test_einfuehrung_katalog.py::test_zwei_aenderungen_in_einer_sekunde.
    with tempfile.TemporaryDirectory() as tmp:
        w = katalog_welt(tmp)
        app = w.app
        assert _modelle(_auswahl(app))["gurt"] == "Gurt mit Bild"
        with app.test_request_context():
            from app import db
            stand = db.query("SELECT wert FROM mat_meta WHERE schluessel = 'katalog_stand'", one=True)["wert"]
            _auswahl(app)
            assert db.query("SELECT wert FROM mat_meta WHERE schluessel = 'katalog_stand'", one=True)["wert"] == stand
            pf = db.query("SELECT formular_id FROM mat_form WHERE id = ?", (w.ids["form_gurte"],), one=True)["formular_id"]
            zeile = db.query("SELECT * FROM mat_formular_zuweisung WHERE formular_id = ?", (pf,), one=True)
            with db.transaction():          # erste Änderung: der Standard der Gurte fällt – gleich danach die zweite
                db.execute("DELETE FROM mat_formular_zuweisung WHERE id = ?", (zeile["id"],))
        assert _modelle(_auswahl(app))["gurt"] is None
        with app.test_request_context():
            from app import db
            with db.transaction():
                db.execute("INSERT INTO mat_formular_zuweisung (formular_id, category_id, created_at) VALUES (?, ?, ?)",
                           (pf, zeile["category_id"], zeile["created_at"]))
        assert _modelle(_auswahl(app))["gurt"] == "Gurt mit Bild"
        with app.test_request_context():
            from app import db
            with db.transaction():
                db.execute("UPDATE mat_checklist_item SET label = 'Platzhalter geändert' WHERE form_id = ? AND position = 1",
                           (w.ids["form_gurte"],))
        assert _auswahl(app)["formulare"][0]["punkte"][0]["text"] == "Platzhalter geändert"
    print("Katalog: zwei Änderungen in einer Sekunde bestanden.")


# --- 10. Startseite: die Kachel der Materialablage ---------------------------------------------------------------------------
# Seit Teil C1 des Umbaus (Dezember 2026) aus test_module_startseite.py: dort bleibt die Startseite über alle Module (Route,
# Rechte je Rolle, „Zuletzt besucht“, „Neu seit dem Besuch“, Abschnitte, „Zu erledigen“, Fehlerseite); hier, was die
# Materialablage zur Startseite beiträgt.

def _start(c):
    r = c.get("/api/start")
    assert r.status_code == 200, r.get_json()
    return r.json


def _kachel(d, modul):
    return next((k for k in d["kacheln"] if k["modul"] == modul), None)


def _erledigen(d, modul):
    return [z for z in d["zu_erledigen"] if z["modul"] == modul]


def _zahlen(d, modul):
    """Alle Zahlen eines Moduls: aus der Kachel und aus „Zu erledigen“ (dort stehen sie dann nicht mehr in der Kachel)."""
    k = _kachel(d, modul)
    return dict({z["art"]: z["zahl"] for z in k["zeilen"]}, **{z["art"]: z["zahl"] for z in _erledigen(d, modul)})


def _merker(app, uid):
    return {z["schluessel"] for z in zeilen(app, "SELECT schluessel FROM mat_meta WHERE schluessel IN (?, ?)",
                                            (f"start:besuch:{uid}", f"start:ziele:{uid}"))}


def test_startseite_kachel_je_rolle():
    """Die Kachel „Materialablage“ je Rolle: ein Mitglied ohne Freigabe sieht sie leer (Name, Pfad, Beschreibung, keine
    Zeile, nichts zu erledigen); Materialwart und Prüfer der Gliederung sehen nur sie – die drei neuen Artikel warten auf
    die Eingangsprüfung, verlinkt auf „Prüfungen“, mit dem Fortschritt (3 im Bestand, 0 geprüft). Eine Person ohne
    Modulzugang mit zugeordnetem Artikel bekommt „Meine PSA“ als eigene Kachel. „Zuletzt besucht“ merkt sich einen
    Artikel mit Nummer und Produkt – einen fremden (404) gar nicht – und lässt ihn fallen, sobald die Freigabe weg ist."""
    # Herkunft: test_module_startseite.py::test_rechte_je_rolle (Materialteil: Mitglied, Materialwart und Prüfer, Meine
    # PSA, fremder Artikel), ::test_zuletzt_besucht (Artikel, Wegfall nach entzogener Freigabe).
    from mat_welt import psa_zuordnen
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        d = _start(t.mitglied)
        assert [k["modul"] for k in d["kacheln"]] == ["material"], d["kacheln"]
        assert _kachel(d, "material") == {"modul": "material", "name": "Materialablage", "pfad": "/materialablage",
                                          "beschreibung": "Ausrüstungsbestand und Prüfnachweise", "zeilen": []}
        assert d["zu_erledigen"] == []
        for c in (t.w, t.k["pruefer"]):
            d = _start(c)
            assert [k["modul"] for k in d["kacheln"]] == ["material"] and d["abschnitte"] is not None, d["kacheln"]
            assert _zahlen(d, "material") == {"neu": 3} and _kachel(d, "material")["zeilen"] == []
            neu = _erledigen(d, "material")[0]
            assert neu["href"] == "/materialablage/pruefungen?status=neu#zu-pruefen" and (neu["bestand"], neu["geprueft"]) == (3, 0), neu
        # „Meine PSA“ ohne Modulzugang.
        psa_zuordnen(t, t.art[0], t.person_id)
        d = _start(t.person)
        assert [k["modul"] for k in d["kacheln"]] == ["meine_psa"], d["kacheln"]
        k = _kachel(d, "meine_psa")
        assert (k["name"], k["pfad"]) == ("Meine PSA", "/materialablage/meine-psa"), k
        assert _zahlen(d, "meine_psa") == {"psa": 1, "psa_dringend": 1}       # neu (ohne Prüfung) zählt als nicht einsatzbereit
        assert {z["art"]: z["zahl"] for z in k["zeilen"]} == {"psa": 1} and _erledigen(d, "meine_psa")[0]["modulname"] == "Meine PSA"
        # „Zuletzt besucht“: ein fremder Artikel (404) wird nicht gemerkt, ein sichtbarer mit Nummer und Produkt.
        u, uid = neues_konto(t.app, "besucher@example.org", name="Besucher Platzhalter")
        assert u.get(f"/materialablage/artikel/{t.art[1]}").status_code == 404
        assert _merker(t.app, uid) == set()
        from mat_welt import freigeben
        freigeben(t.adm, t.gid, uid, "lesen")
        assert u.get(f"/materialablage/artikel/{t.art[0]}").status_code == 200
        z = {e["modul"]: e for e in _start(u)["zuletzt"]}
        assert z["material"]["href"] == f"/materialablage/artikel/{t.art[0]}" and z["material"]["titel"].startswith("M-"), z
        assert z["material"]["zusatz"] == "Testwerk HMS Beta" and z["material"]["modulname"], z
        # Was nicht mehr sichtbar ist, fällt beim Zeigen weg.
        sql(t.app, "DELETE FROM mat_folder_grant WHERE user_id = ?", (uid,))
        from app.material.services import rechte as mat_rechte
        with t.app.app_context():
            mat_rechte.sicht_verwerfen()
        assert _start(u)["zuletzt"] == []
    print("Startseite: Kachel je Rolle bestanden.")


def test_startseite_zahlen_wie_uebersicht():
    """Die Zahlen der Kachel sind die der Übersicht (GET /api/material/start) – für Plattform-Verwaltung, Materialwart,
    Prüfer, Führung und Katalogpflege; nur Arten mit Zahl. Was zu tun ist (gesperrt, überfällig, bald fällig, Mängel),
    steht unter „Zu erledigen“ mit Modul „Materialablage“ und Sprung auf „Prüfungen“ bzw. die Übersicht – die Kachel bleibt
    dann leer. Ohne Bestand (Mitglied ohne Freigabe) zeigt sie die eigene PSA; „Meine PSA“ allein steht als dringend unter
    „Zu erledigen“, „zugeordnet“ bleibt in ihrer Kachel."""
    # Herkunft: test_module_startseite.py::test_zahlen_materialablage_wie_uebersicht (ganz; die Quelltext-Stellen
    # „ruft dieselben Dienste“ sind durch den Vergleich der Zahlen ersetzt), ::test_zu_erledigen (Materialteil: Modulname,
    # leere Kachel, Meine PSA).
    from datetime import datetime, timedelta, timezone

    from mat_welt import psa_zuordnen, zustand
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        heute = datetime.now(timezone.utc).date()
        zustand(t.app, t.art[0], last_inspected_on=(heute - timedelta(days=400)).isoformat(),
                next_due_on=(heute - timedelta(days=5)).isoformat())
        zustand(t.app, t.art[1], last_inspected_on=(heute - timedelta(days=350)).isoformat(),
                next_due_on=(heute + timedelta(days=10)).isoformat())
        with post_mangel():
            assert mangel_melden(t.k["fuehrung"], t.art[2]).status_code == 201
        for c in (t.adm, t.w, t.k["pruefer"], t.k["fuehrung"], t.k["katalog"]):
            u = c.get(f"{API}/start").json
            d = _start(c)
            soll = {"gesperrt": u["zaehlung"]["gesperrt"], "ueberfaellig": u["zaehlung"]["ueberfaellig"],
                    "lebensdauer": u["zaehlung"]["lebensdauer"], "neu": u["zaehlung"]["neu"],
                    "bald_faellig": u["zaehlung"]["bald_faellig"], "maengel": u["maengel_gesamt"], "antraege": u["antraege_offen"]}
            z = _zahlen(d, "material")
            assert z == {a: n for a, n in soll.items() if n}, (z, soll)
            # Die Meldung sperrt – der gesperrte Artikel steht vorn (Maßnahmenplan 08.12.2026, Phase 3, F26).
            assert (z["ueberfaellig"], z["bald_faellig"], z["maengel"], z["gesperrt"]) == (1, 1, 1, 1), z
            e = {x["art"]: x for x in _erledigen(d, "material")}
            for art in ("gesperrt", "ueberfaellig", "bald_faellig"):
                assert e[art]["href"] == f"/materialablage/pruefungen?status={art}#zu-pruefen", e[art]
            assert e["bald_faellig"]["tage"] == u["schwelle_tage"] and e["maengel"]["href"] == "/materialablage"
            assert all(x["modulname"] == "Materialablage" for x in e.values()), e
            assert _kachel(d, "material")["zeilen"] == [], _kachel(d, "material")
        # Ohne Bestand (Mitglied ohne Freigabe): die eigene PSA in der Kachel der Materialablage.
        psa_zuordnen(t, t.art[0], t.mitglied_id)
        d = _start(t.mitglied)
        assert _zahlen(d, "material") == {"psa": 1, "psa_dringend": 1}
        assert _kachel(d, "material")["zeilen"][0]["href"] == "/materialablage/meine-psa"
        # „Meine PSA“: „nicht einsatzbereit“ unter „Zu erledigen“, „zugeordnet“ bleibt in der Kachel.
        psa_zuordnen(t, t.art[2], t.person_id)                             # gesperrt durch die Meldung
        d = _start(t.person)
        assert d["zu_erledigen"] == [{"art": "psa_dringend", "zahl": 1, "href": "/materialablage/meine-psa",
                                      "modul": "meine_psa", "modulname": "Meine PSA", "dringend": True}], d["zu_erledigen"]
        assert {z["art"]: z["zahl"] for z in _kachel(d, "meine_psa")["zeilen"]} == {"psa": 1}
    print("Startseite: Zahlen wie die Übersicht bestanden.")


def test_startseite_404_der_materialablage():
    """„Seite nicht gefunden“ der Materialablage (eigene 404) ist dieselbe Vorlage wie die der Plattform: angemeldet mit
    Suchfeld zur Strömipedia und den zuletzt besuchten Zielen – nach den Rechten von jetzt (eine beschränkte Seite fällt
    weg, das Suchfeld bleibt)."""
    # Herkunft: test_module_startseite.py::test_fehlerseite_404 (Materialteil); die Fehlerseite selbst prüft dort weiter.
    with tempfile.TemporaryDirectory() as tmp:
        t = psa_welt(tmp)
        r = t.adm.post("/api/wiki/pages", json={"title": "Platzhalter Intern Fehler", "content": "Platzhalter"})
        assert r.status_code == 201, r.get_json()
        seite = r.json["page"]
        u, _ = neues_konto(t.app, "fehler2@example.org", name="Fehler Zwei", rechte={"wiki": 1, "material": 1})
        assert u.get(f"/api/wiki/pages/{seite['slug']}").status_code == 200

        def teile(html):
            return ('name="suche"' in html, "Zuletzt besucht" in html, re.findall(r'<span class="start-titel" title="([^"]*)">', html))
        r = u.get("/materialablage/artikel/999999")
        assert r.status_code == 404 and teile(r.get_data(as_text=True)) == (True, True, ["Platzhalter Intern Fehler"])
        assert re.search(r'<form class="start-suche fehler-suche" action="/stroemipedia" method="get" role="search">', r.get_data(as_text=True))
        assert t.adm.put(f"/api/wiki/pages/{seite['id']}/restrict", json={"read_restricted": True}).status_code == 200
        assert teile(u.get("/materialablage/artikel/999999").get_data(as_text=True)) == (True, False, [])
    print("Startseite: 404 der Materialablage bestanden.")


# --- 11. Fuß auf den Seiten der Materialablage ---------------------------------------------------------------------------------

FUSS = re.compile(r'<footer class="seitenfuss">(.*?)</footer>', re.S)


def test_fuss_auf_den_seiten():
    """Die Seiten der Materialablage (seite.html) und die öffentliche Prüfseite (pruefen.html) erben von base.html und
    tragen den Fuß der Plattform genau einmal: Fragen und Fehler mit den Adressen aus den Einstellungen."""
    # Herkunft: test_module_pwa_kontakt.py::test_fuss_auf_allen_seiten (Materialteil: /materialablage/pruefen,
    # /materialablage, …/bestand, …/katalog und die Vorlagen pruefen.html, seite.html).
    with tempfile.TemporaryDirectory() as tmp:
        w = welt(tmp)
        fuss = ('<span class="fuss-teil">Fragen: <a href="mailto:verwalter@stroemis.de">verwalter@stroemis.de</a></span>'
                '<span class="fuss-punkt" aria-hidden="true">·</span>'
                '<span class="fuss-teil">Fehler: <a href="mailto:bugs@stroemis.de">bugs@stroemis.de</a></span>')
        with w.app.test_client() as gast:
            html = gast.get("/materialablage/pruefen").get_data(as_text=True)
            assert FUSS.findall(html) == [fuss], html[-600:]
        for pfad in ("/materialablage", "/materialablage/bestand", "/materialablage/katalog", f"/materialablage/ordner/{w.gid}"):
            html = w.k["adm"].get(pfad).get_data(as_text=True)
            assert FUSS.findall(html) == [fuss], pfad
    print("Fuß auf den Seiten bestanden.")


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print("Oberfläche (Server) bestanden.")
