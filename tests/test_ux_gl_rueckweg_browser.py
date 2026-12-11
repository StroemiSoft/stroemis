"""UI/UX-Audit vom 11.12.2026, Abschnitt GL: Rückweg (V-01) und „Schließen“ der Druckansicht (DP-06/DP-12) im Browser.
python tests/test_ux_gl_rueckweg_browser.py  oder  pytest tests/test_ux_gl_rueckweg_browser.py

  V-01   Ein Rückweg in allen Modulen (Baustein .pfad, S.pfad in common.js):
         - Riegenkarten ab 601 px: der ganze Pfad „Riegenkarten / Lehrgang“ ohne Unterstrich (Navigation, F55), die
           aktuelle Seite ohne Link; bis 600 px statt des Pfads eine Zeile „← Alle Lehrgänge“ mit 44 px Trefferfläche
           unter Touch. Kataloge: „Riegenkarten / Prüfungsleistungskataloge / Katalog“ bzw. „← Alle Kataloge“.
           Vorher nur „← Alle Lehrgänge“ als unterstrichener Link, am Rechner 21 px hoch.
         - Strömipedia am Telefon: über dem Titel einer Unterseite „← Oberseite“ (44 px unter Touch) – vorher gab es dort
           keinen Weg nach oben (Pfad ausgeblendet); auf einer Seite ohne Oberseite keine Zeile, ab 641 px der Pfad.
         - Materialablage: der Pfad ohne Unterstrich (vorher unterstrichen).
  DP-12  Die Druckansicht der Riegenkarten hat am Bildschirm „Schließen“ (grau) neben „Drucken“ (rot) – im selben Tab
         geöffnet führt es zurück in den Lehrgang auf den Reiter „Mängel“; auf Papier fehlen beide.
Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ux_gl_hilfe import Umgebung, daten, kasten, rollt_seitwaerts, stil, uebersprungen

PFAD = """(() => {{ const p = document.querySelector({sel!r}); if (!p) return null;
  const sichtbar = (e) => e.getClientRects().length > 0;
  return {{ glieder: [...p.querySelectorAll('.pfad-glied')].filter(sichtbar).map((g) => g.textContent.replace(/^\\s*\\/|\\s+/g, ' ').trim()),
           links: [...p.querySelectorAll('.pfad-glied a')].filter(sichtbar).map((a) => [a.getAttribute('href'),
                    getComputedStyle(a).textDecorationLine]),
           aktuell: (p.querySelector('[aria-current="page"]') || {{}}).textContent || null,
           zurueck: [...p.querySelectorAll('.pfad-zurueck a')].filter(sichtbar).map((a) => [a.getAttribute('href'),
                    a.textContent.replace(/\\s+/g, ' ').trim()]) }}; }})()"""


def pfad(s, sel="#pruef .pfad"):
    return s.js(PFAD.format(sel=sel))


def _riegenkarten(u, d):
    lid = d["lehrgang"]
    # Rechner: ganzer Pfad, ohne Unterstrich, die aktuelle Seite ohne Link; kein „←“.
    s = u.seite("redakteur", 1280, 900, touch=False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}", warten=1.0)
        assert s.warte("!!document.querySelector('#pruef .pfad')", 10)
        p = pfad(s)
        assert p["glieder"] == ["Riegenkarten", "Platzhalter-Lehrgang GL"], p          # ohne die Trenner „/“
        assert p["links"] == [["/riegenkarten", "none"]] and p["aktuell"] == "Platzhalter-Lehrgang GL", p
        assert p["zurueck"] == [], p
        # Der Link führt zur Liste.
        assert s.klick("#pruef .pfad-glied a") is None
        assert s.warte("location.pathname === '/riegenkarten' && !!document.querySelector('#pruef table, #pruef .lg-liste, #pruef .page-head')", 10)
        s.oeffnen("/riegenkarten/kataloge", warten=1.0)
        assert s.warte("!!document.querySelector('#pruef .pfad')", 10)
        p = pfad(s)
        assert p["links"] == [["/riegenkarten", "none"]] and p["aktuell"] == "Prüfungsleistungskataloge", p
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Telefon: nur „← Alle Lehrgänge“, 44 px hoch, der Tipp auf die Mitte trifft den Link.
    s = u.seite("redakteur", 360, 740, touch=True, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}", warten=1.0)
        assert s.warte("!!document.querySelector('#pruef .pfad')", 10)
        s.ruhe(0.5)
        p = pfad(s)
        assert p["glieder"] == [] and p["zurueck"] == [["/riegenkarten", "← Alle Lehrgänge"]], p
        k = kasten(s, "#pruef .pfad-zurueck a")
        assert k["h"] >= 44 and k["x"] == 20, k
        trifft = s.js("(() => { const a = document.querySelector('#pruef .pfad-zurueck a'), r = a.getBoundingClientRect();"
                      " const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return a.contains(t); })()")
        assert trifft
        assert not rollt_seitwaerts(s)
        assert s.klick("#pruef .pfad-zurueck a") is None
        assert s.warte("location.pathname === '/riegenkarten'", 10)
        s.oeffnen("/riegenkarten/kataloge", warten=1.0)
        assert s.warte("!!document.querySelector('#pruef .pfad')", 10)
        assert pfad(s)["zurueck"] == [["/riegenkarten", "← Alle Lehrgänge"]]
    finally:
        s.schliessen()
    print("V-01 Riegenkarten bestanden.")


def _stroemipedia(u, d):
    s = u.seite("redakteur", 360, 740, touch=True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{d['unter']}", warten=1.0)
        assert s.warte("!!document.querySelector('h1.seitentitel')", 10)
        s.ruhe(0.5)
        z, h1 = kasten(s, ".pfad-zurueck-zeile a"), kasten(s, "h1.seitentitel")
        assert z and z["h"] >= 44 and z["unten"] <= h1["y"] and z["x"] == 20, (z, h1)
        assert s.js("document.querySelector('.pfad-zurueck-zeile a').textContent.replace(/\\s+/g, ' ').trim()") == \
            "← Platzhalter-Oberseite"
        assert s.js("document.querySelector('.pfad-zurueck-zeile a').getAttribute('href')") == f"/stroemipedia/{d['ober']}"
        assert stil(s, ".pfad-zurueck-zeile a", "textDecorationLine") == "none"
        assert not rollt_seitwaerts(s)
        assert s.klick(".pfad-zurueck-zeile a") is None
        assert s.warte(f"location.pathname === '/stroemipedia/{d['ober']}'", 10)
        assert s.warte("document.querySelector('h1.seitentitel') && document.querySelector('h1.seitentitel').textContent.includes('Platzhalter-Oberseite')", 10)
        s.ruhe(0.5)
        assert kasten(s, ".pfad-zurueck-zeile a") is None          # ohne Oberseite keine Zeile
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("redakteur", 1280, 900, touch=False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{d['unter']}", warten=1.0)
        assert s.warte("!!document.querySelector('h1.seitentitel')", 10)
        assert kasten(s, ".pfad-zurueck-zeile a") is None          # am Rechner steht der Pfad
    finally:
        s.schliessen()
    print("V-01 Strömipedia bestanden.")


def _materialablage(u, d):
    s = u.seite("materialwart", 1280, 900, touch=False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/ordner/{d['standort']}", warten=1.0)
        assert s.warte("!!document.querySelector('.mat-pfad a')", 10)
        deko = s.js("[...document.querySelectorAll('.mat-pfad a')].filter((a) => a.getClientRects().length)"
                    ".map((a) => getComputedStyle(a).textDecorationLine)")
        assert deko and set(deko) == {"none"}, deko
    finally:
        s.schliessen()
    print("V-01 Materialablage bestanden.")


def _druckansicht(u, d):
    lid = d["lehrgang"]
    for breite, touch in ((1280, False), (360, True)):
        s = u.seite("redakteur", breite, 800, touch=touch, angebot=False)
        try:
            s.oeffnen(f"/riegenkarten/{lid}#maengel", warten=1.0)
            assert s.warte("!!document.querySelector('#pruef')", 10)
            s.oeffnen(f"/riegenkarten/{lid}/druck", warten=1.0)
            assert s.warte("!!document.querySelector('#druck-zu')", 10)
            s.ruhe(0.5)
            zu, los = kasten(s, "#druck-zu"), kasten(s, "#druck-los")
            assert zu and los and zu["y"] == los["y"] and zu["rechts"] < los["x"], (zu, los)
            assert s.js("document.querySelector('#druck-zu').textContent.trim()") == "Schließen"
            assert s.js("[document.querySelector('#druck-zu').className, document.querySelector('#druck-los').className]") == \
                ["btn secondary", "btn"]
            if touch:
                assert zu["h"] >= 44 and los["h"] >= 44, (zu, los)
            assert not rollt_seitwaerts(s)
            # Auf Papier: keine Knöpfe.
            s.b.rufen("Emulation.setEmulatedMedia", media="print")
            assert kasten(s, "#druck-zu") is None and kasten(s, "#druck-los") is None
            s.b.rufen("Emulation.setEmulatedMedia", media="")
            # Im selben Tab geöffnet: zurück in den Lehrgang, Reiter „Mängel“.
            assert s.klick("#druck-zu") is None
            assert s.warte(f"location.pathname === '/riegenkarten/{lid}' && location.hash === '#maengel'", 10)
            s.sammeln()
            assert not s.fehler, (breite, s.fehler)
        finally:
            s.schliessen()
    print("DP-12 Schließen der Druckansicht bestanden.")


def test_ux_gl_rueckweg_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        d = daten(u)
        _riegenkarten(u, d)
        _stroemipedia(u, d)
        _materialablage(u, d)
        _druckansicht(u, d)


if __name__ == "__main__":
    test_ux_gl_rueckweg_browser()
    print("ok")
