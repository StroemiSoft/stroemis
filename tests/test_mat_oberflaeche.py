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
"""
import os
import re
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, gliederung, jpeg, katalog_grund, neuer_artikel, pruef_formulare, starten,  # noqa: E402
                      umgebung, welt_kopie)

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
    """Jede Ansicht liefert die Modulnavigation mit „☰“ (#mat-side-auf, Text „ Ordner“ bzw. „ Kategorien“) und den Reitern
    (vier, für die Material-Verwaltung dazu „Prüfformulare“) aus. Mit Nummernsuche: Lupe (verborgen, aria-controls) und
    genau EIN Formular mit dem einen Platzhalter „Inventar-, Serien-, Herstellernr.“ und dem langen Namen als
    aria-label, in der Folge ☰ – Reiter – Lupe – Suche. Die leere, verborgene Suchzeile steht zwischen Navigation und
    Inhalt überall außer im Katalog (eigene Zeile). Der Katalog, Produkt und Produktmeldungen haben weder Lupe noch
    Nummernsuche; das „✕“ der Leiste heißt dort „Kategorien schließen“, sonst „Ordnerleiste schließen“."""
    # Herkunft: test_material_suchzeile.py::test_markup_je_ansicht, ::test_katalog_unveraendert (Vorlage seite.html);
    # test_material_l5.py::test_shell_geruest (Modulnavigation), ::test_katalog_ohne_nummernsuche_knopf_in_suchzeile;
    # test_material_geraetetest4.py::test_t2_ein_platzhalter; test_material_vor_merge_3.py::test_materialablage_statisch (✕).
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
                assert '<div class="mat-reiter">' in mnav and 'id="mat-side-auf"' in mnav, (konto, pfad)
                verwaltung = konto in ("adm", "katalog")
                assert mnav.count('data-nav="') == (5 if verwaltung else 4) and ('data-nav="formulare"' in mnav) is verwaltung, (konto, pfad)
                katalog = pfad.startswith("/materialablage/katalog")
                assert f'<span class="mat-side-auf-text"> {"Kategorien" if katalog else "Ordner"}</span>' in mnav, (konto, pfad)
                zu = "Kategorien schließen" if katalog else "Ordnerleiste schließen"
                assert f'id="mat-side-zu" aria-label="{zu}">✕</button>' in html, (konto, pfad)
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
        assert '<span aria-hidden="true">☰</span><span class="mat-side-auf-text"> Kategorien</span>' in c.get("/materialablage/katalog").text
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
        assert '<a href="/materialablage/katalog">Kategorien</a>' in kat and 'aria-label="Kategorien schließen"' in kat
        assert '<span class="mat-side-auf-text"> Kategorien</span>' in kat
    print("Leiste und Ladeplatz bestanden.")


if __name__ == "__main__":
    for _name, _f in list(globals().items()):
        if _name.startswith("test_") and callable(_f):
            _f()
    print("Oberfläche (Server) bestanden.")
