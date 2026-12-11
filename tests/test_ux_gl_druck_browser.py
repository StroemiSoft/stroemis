"""UI/UX-Audit vom 11.12.2026, Abschnitt GL: Druck-Grundbaustein im Browser (Druck-Emulation, 794 px wie A4 bei 96 dpi).
python tests/test_ux_gl_druck_browser.py  oder  pytest tests/test_ux_gl_druck_browser.py

  V-06/DP-12  Startseite, Ankerplätze (Album), Leitstelle und Materialablage drucken ohne Bedienung: keine Knöpfe, kein
              Suchfeld, keine Reiter, keine Kopfleiste, keine Kartensteuerung. Das Album druckt seine Angaben einspaltig
              über den Bildern (vorher die Karte mit der Seitenleiste daneben). Die Tabelle der Leitstelle passt auf die
              Seite (vorher 1 100 px breit, rechts abgeschnitten) – auch bei den rund 700 px, die auf A4 nach dem
              Seitenrand bleiben, als Tabelle ohne Aufklapp-Pfeil (GL-B01; vorher Karten unter 760 px).
              Materialablage ohne Auswahlspalte, „Sortieren nach“ und Jahreswahl des Jahresberichts (GL-A02).
  DP-03       Status-Marken ohne Hintergrundgrafik lesbar: Fläche weg, Umriss in der Statusfarbe (vorher weiße Schrift
              auf einer Fläche, die der Browser ohne „Hintergrundgrafiken“ nicht druckt) – auch „Mangel“, „Rückruf“ und
              die Zahl „überfällig“ der Materialablage (GL-A01). Das Verbotszeichen im Banner entfällt auf Papier (sein
              Schrägstrich ist Hintergrund, es bliebe ein leerer Ring; GL-B02).
  DP-06       Auf Papier eine schmale Kopfzeile „strömis.de · Modul“ mit Datum und roter Linie; am Bildschirm unsichtbar.
  S14         Aufklapper (details) öffnen vor dem Druck (beforeprint) und schließen danach wieder (afterprint) – außer
              denen, die ihren Inhalt erst beim Aufklappen laden (data-nachladen): sie bleiben zu, der Druck fragt
              nichts ab (GL-A03; vorher „Wird geladen …“ auf Papier).
Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ux_gl_hilfe import PASSWORT, Umgebung, daten, kasten, mail, uebersprungen

# Sichtbare Formularfelder im Inhalt (Auswahl, Kästchen) – auf Papier Bedienung (GL-A02).
FELDER = """[...document.querySelectorAll('main :is(select, input[type=checkbox], input[type=radio])')]
  .filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
  .map((e) => e.id || e.className || e.tagName)"""

# Text in Weiß – ohne Hintergrundgrafik stünde er weiß auf weißem Papier (GL-A01).
WEISS = """[...document.querySelectorAll('main *')].filter((e) => e.getClientRects().length
  && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())
  && getComputedStyle(e).color === 'rgb(255, 255, 255)').map((e) => e.className + ': ' + e.textContent.trim().slice(0, 20))"""

MAT_MARKEN = """[...document.querySelectorAll('.mat-mangel-marke, .mat-rr-marke, .mat-zahl.s-ueberfaellig')]
  .filter((m) => m.getClientRects().length).map((m) => { const c = getComputedStyle(m); return { klasse: m.className,
    flaeche: c.backgroundColor, schrift: c.color, rand: c.borderTopColor, breite: parseFloat(c.borderTopWidth),
    stil: c.borderTopStyle }; })"""

# Was auf Papier nicht stehen darf – je Auswahl die Zahl sichtbarer Elemente.
BEDIENUNG = """(() => { const sel = ['.btn', 'input[type=search]', '.c-tabs', '.bauchbinde', 'details.menue', '.info-knopf',
  '.map-tools', '.leaflet-control-container', '.mat-nav', '.mat-side', '.nutzer-filter', '.sprunglink'];
  const sichtbar = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const aus = {}; for (const q of sel) { const n = [...document.querySelectorAll(q)].filter(sichtbar).length; if (n) aus[q] = n; }
  return aus; })()"""

MARKEN = """(() => [...document.querySelectorAll('#pruef .badge')].filter((m) => m.getClientRects().length).map((m) => {
  const c = getComputedStyle(m); return { text: m.textContent.trim(), flaeche: c.backgroundColor, schrift: c.color,
    rand: c.borderTopColor, breite: parseFloat(c.borderTopWidth), stil: c.borderTopStyle }; }))()"""


def drucken(s, an=True):
    s.b.rufen("Emulation.setEmulatedMedia", media="print" if an else "")
    s.js(f"window.dispatchEvent(new Event('{'beforeprint' if an else 'afterprint'}')); true")
    s.b.warten(0.3)


def kopfzeile(s):
    k = kasten(s, ".druck-kopfzeile")
    if not k:
        return None
    return {"text": s.js("document.querySelector('.druck-kopfzeile').innerText.replace(/\\s+/g, ' ').trim()"),
            "linie": s.js("getComputedStyle(document.querySelector('.druck-kopfzeile')).borderBottomColor"), **k}


def _seite_pruefen(s, pfad, modul, warte):
    s.oeffnen(pfad, warten=1.0)
    assert s.warte(warte, 10), pfad
    s.ruhe(0.8)
    assert kopfzeile(s) is None, pfad                            # am Bildschirm keine Kopfzeile
    drucken(s)
    try:
        k = kopfzeile(s)
        assert k and k["y"] < 40, (pfad, k)
        assert re.fullmatch(r"strömis\.de" + (f" · {modul}" if modul else "") + r" \d\d\.\d\d\.\d{4}", k["text"]), (pfad, k)
        assert k["linie"] == "rgb(227, 6, 19)", (pfad, k)        # Rot der Marke
        bedienung = s.js(BEDIENUNG)
        assert not bedienung, (pfad, bedienung)
        assert not s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth"), (pfad, "zu breit")
    finally:
        drucken(s, False)


def _module(u, d):
    """Startseite, Riegenkarten, Strömipedia, Profil als Redakteur; Leitstelle als Verwaltung; Materialablage."""
    s = u.seite("redakteur", 794, 1123, touch=False, angebot=False)
    try:
        _seite_pruefen(s, "/", None, "!!document.querySelector('.start-erledigen, .start-erledigt')")
        _seite_pruefen(s, f"/riegenkarten/{d['lehrgang']}#maengel", "Riegenkarten", "!!document.querySelector('#pruef .badge')")
        _seite_pruefen(s, f"/riegenkarten/{d['lehrgang']}/druck", "Riegenkarten", "!!document.querySelector('#pruef .badge')")
        _seite_pruefen(s, f"/stroemipedia/{d['unter']}", "Strömipedia", "!!document.querySelector('h1.seitentitel')")
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("gl-leitstelle", 794, 1123, touch=False, angebot=False)
    try:
        _seite_pruefen(s, "/leitstelle", "Leitstelle", "!!document.querySelector('#users tbody tr')")
        drucken(s)
        t, seite = kasten(s, "#users"), s.js("document.documentElement.clientWidth")
        assert t["rechts"] <= seite, (t, seite)                   # die ganze Tabelle auf dem Papier
        drucken(s, False)
    finally:
        s.schliessen()
    # GL-B01: A4 mit dem @page-Rand lässt rund 700 px – auch dort eine Tabelle, keine Karten mit Aufklapp-Pfeil.
    s = u.seite("gl-leitstelle", 703, 1000, touch=False, angebot=False)
    try:
        s.oeffnen("/leitstelle", warten=1.0)
        assert s.warte("!!document.querySelector('#users tbody tr')", 10)
        s.ruhe(0.5)
        zeile = "getComputedStyle(document.querySelector('#users tbody tr')).display"
        assert s.js(zeile) != "table-row"                         # am Bildschirm Karten
        drucken(s)
        assert s.js(zeile) == "table-row", s.js(zeile)
        assert kasten(s, "#users .u-auf") is None
        t, seite = kasten(s, "#users"), s.js("document.documentElement.clientWidth")
        assert t["rechts"] <= seite, (t, seite)
        assert not s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        drucken(s, False)
    finally:
        s.schliessen()
    s = u.seite("materialwart", 794, 1123, touch=False, angebot=False)
    try:
        _seite_pruefen(s, f"/materialablage/ordner/{d['standort']}", "Materialablage", "!!document.querySelector('#mat-inhalt h1')")
    finally:
        s.schliessen()
    print("V-06/DP-06 Druck der Module bestanden.")


def _marken(u, d):
    """DP-03: Marken der Mängelübersicht am Bildschirm gefüllt, auf Papier ohne Fläche mit Umriss."""
    s = u.seite("redakteur", 794, 1123, touch=False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{d['lehrgang']}/druck", warten=1.0)
        assert s.warte("!!document.querySelector('#pruef .badge')", 10)
        s.ruhe(0.5)
        schirm = s.js(MARKEN)
        assert any(m["flaeche"] != "rgba(0, 0, 0, 0)" for m in schirm), schirm
        drucken(s)
        papier = s.js(MARKEN)
        assert papier and len(papier) == len(schirm), (schirm, papier)
        for m in papier:
            assert m["flaeche"] == "rgba(0, 0, 0, 0)" and m["breite"] >= 1 and m["stil"] == "solid", m
            assert m["rand"] != "rgba(0, 0, 0, 0)" and m["schrift"] != "rgb(255, 255, 255)", m
        drucken(s, False)
    finally:
        s.schliessen()
    print("DP-03 Marken bestanden.")


def _aufklapper(u, d):
    """S14: Vor dem Druck sind alle Aufklapper offen, danach wieder zu (die Menüs bleiben zu)."""
    s = u.seite("gl-leitstelle", 794, 1123, touch=False, angebot=False)
    try:
        s.oeffnen("/leitstelle", warten=1.0)
        assert s.warte("!!document.querySelector('#users tbody tr')", 10)
        s.ruhe(0.5)
        zu = "[...document.querySelectorAll('details:not(.menue)')].filter((e) => !e.open && e.getClientRects().length).length"
        vorher = s.js(zu)
        assert vorher >= 1, vorher
        anfragen = len(u.protokoll)
        drucken(s)
        assert s.js("[...document.querySelectorAll('details:not(.menue, [data-nachladen])')].filter((e) => !e.open && e.getClientRects().length && !e.closest('.no-print, .leitstelle-hilfe')).length") == 0
        assert s.js("[...document.querySelectorAll('details.menue')].every((e) => !e.open)")
        # GL-A03: „Globale Suchen“ lädt erst beim Aufklappen – bleibt zu, der Druck fragt nichts ab.
        assert s.js("document.querySelector('#mat-globalsuche').open") is False
        s.ruhe(0.5)
        assert not [p for _, p, _ in u.protokoll[anfragen:] if "globalsuche" in p], u.protokoll[anfragen:]
        drucken(s, False)
        assert s.js(zu) == vorher
    finally:
        s.schliessen()
    print("S14 Aufklapper bestanden.")


def _material(u, d):
    """GL-A01, GL-A02, GL-B02: Materialablage mit einem gemeldeten Mangel, einem Rückruf und einem überfälligen Artikel
    (Platzhalter) – Übersicht, Ordner, Artikel und Jahresbericht auf Papier."""
    from mat_welt import (
        katalog_grund,
        mangel_melden,
        neuer_artikel,
        post_mangel,
        rueckruf_anlegen,
        zustand,
    )
    k = katalog_grund(u.adm)
    a = neuer_artikel(u.adm, k["hms"], d["standort"], serial_no="PH-GL-0001")["id"]
    b = neuer_artikel(u.adm, k["hms"], d["standort"], serial_no="PH-GL-0002")["id"]
    zustand(u.app, b, last_inspected_on="2024-01-15", next_due_on="2025-01-15")     # überfällig
    with post_mangel():
        r = mangel_melden(u.adm, a, text="Platzhalter-Mangel")
    assert r.status_code in (200, 201), r.get_json()
    r = rueckruf_anlegen(u.adm, k["hms"], title="Platzhalter-Rückruf", mail=False)
    assert r.status_code == 201, r.get_json()
    s = u.seite("materialwart", 794, 1123, touch=False, angebot=False)
    try:
        for pfad, warte, marken in (
                ("/materialablage", ".mat-mangel-marke", {"mat-mangel-marke", "mat-rr-marke"}),
                (f"/materialablage/ordner/{d['standort']}", "td.mat-wahlspalte", {"mat-rr-marke", "mat-zahl"}),
                (f"/materialablage/artikel/{a}", ".mat-banner", set()),
                (f"/materialablage/ordner/{d['gliederung']}/bericht", "#be-jahr", set())):
            s.oeffnen(pfad, warten=1.0)
            assert s.warte(f"!!document.querySelector({warte!r})", 10), pfad
            s.ruhe(0.8)
            if "/ordner/" in pfad:
                assert s.js(FELDER), pfad                         # am Bildschirm Kästchen bzw. Jahreswahl
            drucken(s)
            try:
                assert s.js(FELDER) == [], (pfad, s.js(FELDER))
                assert s.js(WEISS) == [], (pfad, s.js(WEISS))
                gefunden = s.js(MAT_MARKEN)
                assert {m["klasse"].split()[0] for m in gefunden} >= marken, (pfad, gefunden)
                for m in gefunden:
                    assert m["flaeche"] == "rgba(0, 0, 0, 0)" and m["breite"] >= 1 and m["stil"] == "solid", (pfad, m)
                    assert m["rand"] != "rgba(0, 0, 0, 0)", (pfad, m)
                if "/artikel/" in pfad:
                    assert s.js("getComputedStyle(document.querySelector('.mat-banner'), '::before').content") == "none"
            finally:
                drucken(s, False)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("GL-A01/A02/B02 Materialablage bestanden.")


def _album(u):
    """V-06: Album der Ankerplätze – Angaben über den Bildern in voller Breite, keine Karte."""
    from mat_welt import jpeg
    c = u._anmelden(mail("redakteur"), PASSWORT)
    r = c.post("/api/albums", json={"title": "Platzhalter-Album", "category": "seil"})
    assert r.status_code == 201, r.get_json()
    aid = r.json["album"]["id"]
    for _ in range(2):
        r = c.post(f"/api/albums/{aid}/photos", data={"files": [(jpeg(), "platzhalter.jpg")]},
                   headers={"X-Requested-With": "XMLHttpRequest"}, content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        assert c.put(f"/api/photos/{r.json['photos'][0]['id']}", json={"lat": 50.7, "lon": 7.1}).status_code == 200
    s = u.seite("redakteur", 794, 1123, touch=False, angebot=False)
    try:
        s.oeffnen(f"/ankerplaetze#album={aid}", warten=1.5)
        assert s.warte("!!document.querySelector('#panel.open .photo-grid img')", 10)
        s.ruhe(0.8)
        drucken(s)
        assert kasten(s, "#map") is None
        p, titel, bilder = kasten(s, "#panel"), kasten(s, "#panel-title"), kasten(s, "#panel .photo-grid")
        breite = s.js("document.body.clientWidth")
        assert p["b"] >= breite - 2 and p["x"] <= 1, (p, breite)
        assert titel["unten"] <= bilder["y"], (titel, bilder)
        assert s.js(BEDIENUNG) == {}, s.js(BEDIENUNG)
        k = kopfzeile(s)
        assert k and k["text"].startswith("strömis.de · Ankerplätze"), k
        drucken(s, False)
    finally:
        s.schliessen()
    print("V-06 Album bestanden.")


def test_ux_gl_druck_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        d = daten(u)
        r = u.adm.post("/api/admin/users", json={"email": mail("gl-leitstelle"), "password": PASSWORT,
                                                 "name": "Platzhalter Leitstelle", "rechte": {"verwaltung": 3}})
        assert r.status_code == 201, r.get_json()
        _module(u, d)
        _marken(u, d)
        _aufklapper(u, d)
        _material(u, d)
        _album(u)


if __name__ == "__main__":
    test_ux_gl_druck_browser()
    print("ok")
