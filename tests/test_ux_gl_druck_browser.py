"""UI/UX-Audit vom 11.12.2026, Abschnitt GL: Druck-Grundbaustein im Browser (Druck-Emulation, 794 px wie A4 bei 96 dpi).
python tests/test_ux_gl_druck_browser.py  oder  pytest tests/test_ux_gl_druck_browser.py

  V-06/DP-12  Startseite, Ankerplätze (Album), Leitstelle und Materialablage drucken ohne Bedienung: keine Knöpfe, kein
              Suchfeld, keine Reiter, keine Kopfleiste, keine Kartensteuerung. Das Album druckt seine Angaben einspaltig
              über den Bildern (vorher die Karte mit der Seitenleiste daneben). Die Tabelle der Leitstelle passt auf die
              Seite (vorher 1 100 px breit, rechts abgeschnitten).
  DP-03       Status-Marken ohne Hintergrundgrafik lesbar: Fläche weg, Umriss in der Statusfarbe (vorher weiße Schrift
              auf einer Fläche, die der Browser ohne „Hintergrundgrafiken“ nicht druckt).
  DP-06       Auf Papier eine schmale Kopfzeile „strömis.de · Modul“ mit Datum und roter Linie; am Bildschirm unsichtbar.
  S14         Aufklapper (details) öffnen vor dem Druck (beforeprint) und schließen danach wieder (afterprint).
Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ux_gl_hilfe import PASSWORT, Umgebung, daten, kasten, mail, uebersprungen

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
        drucken(s)
        assert s.js("[...document.querySelectorAll('details:not(.menue)')].filter((e) => !e.open && e.getClientRects().length && !e.closest('.no-print, .leitstelle-hilfe')).length") == 0
        assert s.js("[...document.querySelectorAll('details.menue')].every((e) => !e.open)")
        drucken(s, False)
        assert s.js(zu) == vorher
    finally:
        s.schliessen()
    print("S14 Aufklapper bestanden.")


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
        _album(u)


if __name__ == "__main__":
    test_ux_gl_druck_browser()
    print("ok")
