"""UI/UX-Audit vom 11.12.2026, Abschnitt GL (Grundlage Layout) im Browser: Seitenrand, Skala, 280 px, wenig Höhe und
Kopfleiste ohne Navigation.
python tests/test_ux_gl_layout_browser.py  oder  pytest tests/test_ux_gl_layout_browser.py

  V-02   Ein Seitenrand (--seitenrand, 20 px) am Telefon (bis 600 px) in allen Modulen – vorher 12 (Riegenkarten), 16
         (Strömipedia), 20 und 24 px; der Text beginnt überall an derselben Kante. Ab Tablet behält die Strömipedia ihr
         Lesepolster (24 px).
  V-03   Kopfknöpfe nur bis 600 px Inhaltsbreite gestreckt: Bei 700 px (Fold, Tablet schmal) stehen „Mehr“ & Co. wieder
         rechts neben dem Titel statt über die volle Breite (vorher bis 760 px gestreckt).
  DS-13  Strömipedia bei 1100 px (zwischen 1024 und 1180): Seitenbaum höchstens 260 px wie bei 1024 – vorher galt die
         Regel nur bei genau 1024 px, und bei 1100 px stand der Baum wieder 340 px breit.
  S8     Eine Grenze für wenig Höhe (max-height: 560px): Beim offenen Fold quer (717 × 512) rollt die Kopfleiste mit
         (vorher erst ab 500 px – das Fold fiel durch und behielt die klebende Leiste).
  S4     280 px (Fold zu): keine Seite rollt seitwärts – Startseite mit langen Titeln (vorher 295 px), Lehrgang, Strömipedia,
         Leitstelle, Materialablage.
  SN-17  Ohne Navigation (abgemeldet: Anmeldung, Seite nicht gefunden) steht auf jeder Breite die volle Marke mit
         „Strömungsrettung“; mit Navigation weicht der Schriftzug am Telefon wie bisher.
Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ux_gl_hilfe import (
    Umgebung,
    abmelden,
    daten,
    kasten,
    rollt_seitwaerts,
    stil,
    uebersprungen,
)

LANG = "Platzhalter mit einem sehr langen Titel, der in keiner Zeile der Startseite Platz findet und umbrechen müsste"


def _seitenrand(u, d):
    """V-02: linke Kante des ersten Titels bei 360 px (Touch) in jedem Modul = 20 px."""
    s = u.seite("redakteur", 360, 740, touch=True, angebot=False)
    try:
        for pfad, sel in (("/", "main h1"), (f"/riegenkarten/{d['lehrgang']}", "#pruef h1"),
                          (f"/stroemipedia/{d['ober']}", "h1.seitentitel"), ("/profil", "main h1")):
            s.oeffnen(pfad, warten=0.8)
            assert s.warte(f"!!document.querySelector({sel!r})", 10), pfad
            s.ruhe(0.5)
            k = kasten(s, sel)
            assert k and k["x"] == 20, (pfad, k)
            assert not rollt_seitwaerts(s), pfad
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("materialwart", 360, 740, touch=True, angebot=False)
    try:
        s.oeffnen(f"/materialablage/ordner/{d['standort']}", warten=1.0)
        assert s.warte("!!document.querySelector('#mat-inhalt h1')", 10)
        s.ruhe(0.5)
        k = kasten(s, "#mat-inhalt h1")
        assert k and k["x"] == 20, k
    finally:
        s.schliessen()
    # GL-A04: Telefon heißt bis 600 px – auch bei 560 und 600 px steht die Strömipedia an derselben Kante wie die übrigen
    # Module (vorher 24 px ab 481 px); ab Tablet (700 px) behält sie ihr Lesepolster.
    for breite, rand in ((560, 20), (600, 20), (700, 24)):
        s = u.seite("redakteur", breite, 900, touch=True, angebot=False)
        try:
            for pfad, sel in (("/", "main h1"), (f"/stroemipedia/{d['ober']}", "h1.seitentitel")):
                if breite == 700 and pfad == "/":
                    continue
                s.oeffnen(pfad, warten=0.8)
                assert s.warte(f"!!document.querySelector({sel!r})", 10), pfad
                s.ruhe(0.5)
                k = kasten(s, sel)
                assert k and k["x"] == rand, (breite, pfad, k)
        finally:
            s.schliessen()
    print("V-02 Seitenrand bestanden.")


def _kopfknoepfe(u, d):
    """V-03: Kopfknöpfe der Riegenkarten („Lehrgang anlegen“ über der Liste, „+ Teilnehmende“ im Abschnittskopf) bei
    360 px über die volle Breite gestreckt, bei 700 px nicht mehr (rechts neben dem Titel)."""
    for breite, gestreckt in ((360, True), (700, False)):
        s = u.seite("redakteur", breite, 900, touch=True, angebot=False)
        try:
            for pfad, kopf_sel in (("/riegenkarten", "#pruef .page-head"),
                                   (f"/riegenkarten/{d['lehrgang']}#teilnehmer", "#pruef .abschnittskopf")):
                s.oeffnen(pfad, warten=1.0)
                assert s.warte(f"!!document.querySelector('{kopf_sel} .btn-row .btn')", 10), pfad
                s.ruhe(0.5)
                zeile, kopf = kasten(s, f"{kopf_sel} .btn-row"), kasten(s, kopf_sel)
                voll = zeile["b"] >= kopf["b"] - 1
                assert voll == gestreckt, (breite, pfad, zeile, kopf)
                if not gestreckt:                  # rechts bündig in der Zeile des Titels
                    titel = kasten(s, f"{kopf_sel} > :is(h1, h2)")
                    assert zeile["rechts"] == kopf["rechts"] and zeile["y"] < titel["unten"], (breite, pfad, zeile, titel)
                assert not rollt_seitwaerts(s), (breite, pfad)
        finally:
            s.schliessen()
    print("V-03 Kopfknöpfe bestanden.")


def _baum_1100(u, d):
    """DS-13: Seitenbaum der Strömipedia bei 1024 und 1100 px höchstens 260 px, bei 1280 px 340 px."""
    for breite, hoechstens in ((1024, 260), (1100, 260), (1280, 340)):
        s = u.seite("redakteur", breite, 800, touch=False, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{d['unter']}", warten=1.0)
            assert s.warte("!!document.querySelector('.wiki-side')", 10)
            s.ruhe(0.5)
            k = kasten(s, ".wiki-side")
            assert k and k["b"] <= hoechstens and k["b"] >= hoechstens - 2, (breite, k)
        finally:
            s.schliessen()
    print("DS-13 Strömipedia 1024–1180 bestanden.")


def _flach(u, d):
    """S8: Bei 717 × 512 (Fold offen, quer) und 740 × 360 rollt die Kopfleiste mit; bei 1024 × 768 klebt sie."""
    for breite, hoehe, klebt in ((717, 512, False), (740, 360, False), (1024, 768, True)):
        s = u.seite("redakteur", breite, hoehe, touch=True, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{d['ober']}", warten=1.0)
            assert s.warte("!!document.querySelector('.bauchbinde')", 10)
            assert (stil(s, ".bauchbinde", "position") == "sticky") == klebt, (breite, hoehe)
            s.js("window.scrollTo(0, 300); true")
            s.ruhe(0.3)
            k = kasten(s, ".bauchbinde")
            sichtbar = bool(k and k["unten"] > 0)
            assert sichtbar == klebt, (breite, hoehe, k)
        finally:
            s.schliessen()
    print("S8 wenig Höhe bestanden.")


def _schmal_280(u, d):
    """S4: 280 px (Touch) – keine Seite rollt seitwärts."""
    r = u.adm.post("/api/wiki/pages", json={"title": LANG, "content": "Platzhalter", "parent_id": None})
    assert r.status_code == 201, r.get_json()
    red = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    assert red.get(f"/api/wiki/pages/{r.json['page']['slug']}").status_code == 200     # „Zuletzt besucht“
    s = u.seite("redakteur", 280, 653, touch=True, angebot=False)
    try:
        for pfad in ("/", f"/riegenkarten/{d['lehrgang']}", "/riegenkarten/kataloge", f"/stroemipedia/{d['unter']}",
                     f"/stroemipedia/{r.json['page']['slug']}", "/profil"):
            s.oeffnen(pfad, warten=1.0)
            s.ruhe(0.8)
            assert not rollt_seitwaerts(s), (pfad, s.js("document.documentElement.scrollWidth"))
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("materialwart", 280, 653, touch=True, angebot=False)
    try:
        for pfad in ("/materialablage", f"/materialablage/ordner/{d['standort']}"):
            s.oeffnen(pfad, warten=1.0)
            s.ruhe(0.8)
            assert not rollt_seitwaerts(s), (pfad, s.js("document.documentElement.scrollWidth"))
    finally:
        s.schliessen()
    print("S4 280 px bestanden.")


def _marke_ohne_navigation(u):
    """SN-17: abgemeldet volle Marke bei 280 und 360 px; angemeldet weicht der Schriftzug."""
    for breite in (280, 360):
        s = u.seite("mitglied", breite, 700, touch=True, angebot=False)
        try:
            s.oeffnen("/", warten=0.8)
            assert s.warte("!!document.querySelector('.bauchbinde .nav')", 10)
            k = kasten(s, ".bauchbinde .brand .funktion")
            assert k is None, ("angemeldet", breite, k)               # neben der Navigation weicht der Schriftzug
            abmelden(s)
            for pfad in ("/login", "/gibt-es-nicht"):
                s.oeffnen(pfad, warten=0.8)
                assert s.warte("!!document.querySelector('.bauchbinde')", 10), pfad
                assert not s.js("!!document.querySelector('.bauchbinde .nav')"), pfad
                f, t = kasten(s, ".bauchbinde .brand .funktion"), kasten(s, ".bauchbinde .brand .trenner")
                assert f and t, (pfad, breite, f, t)
                assert s.js("document.querySelector('.bauchbinde .funktion').innerText.includes('Strömungsrettung')"), pfad
                assert f["rechts"] <= breite, (pfad, breite, f)
                assert not rollt_seitwaerts(s), (pfad, breite)
        finally:
            s.schliessen()
    print("SN-17 Kopfleiste ohne Navigation bestanden.")


def test_ux_gl_layout_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        d = daten(u)
        _seitenrand(u, d)
        _kopfknoepfe(u, d)
        _baum_1100(u, d)
        _flach(u, d)
        _schmal_280(u, d)
        _marke_ohne_navigation(u)


if __name__ == "__main__":
    test_ux_gl_layout_browser()
    print("ok")
