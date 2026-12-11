"""UI/UX-Audit vom 11.12.2026, Abschnitt GL: Großansicht (dialog.lightbox) im Browser.
python tests/test_ux_gl_grossansicht_browser.py  oder  pytest tests/test_ux_gl_grossansicht_browser.py

  L4-13  Eine Gestaltung wie in Materialablage und Strömipedia: ✕ ohne Kreis oben rechts in der Ecke des Fensters,
         Startfokus auf ✕, dunkle Fläche dahinter – in den Ankerplätzen (Album) und den Riegenkarten (Profilbild).
         Vorher ein weißer Kreis am Rand des Kastens und der Fokus auf dem Bild bzw. dem ersten Knopf.
  L4-04  (+AP-13) Die Angabenspalte bleibt; der Platz wird je Gerät genutzt:
         - Telefon quer (740 × 360) und Fold offen (717 × 512): zwei Spalten, Bild links, Angaben rechts (vorher eine
           Spalte, das Bild 55vh hoch – bei 360 px Höhe 198 px – und die Angaben darunter außer Sicht);
         - Tablet hochkant (768 × 1024): Bild oben in voller Breite, die Angaben darunter (vorher zwei Spalten mit einem
           schmalen Bild);
         - Telefon (360 × 740): Bild in voller Breite, so hoch, dass der Anfang der Angaben im Bild bleibt;
         - Rechner: Kasten mit Bild und Angaben nebeneinander.
Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ux_gl_hilfe import (
    PASSWORT,
    Umgebung,
    daten,
    kasten,
    mail,
    rollt_seitwaerts,
    stil,
    uebersprungen,
)

H = {"X-Requested-With": "XMLHttpRequest"}


def _alpha(farbe):
    m = re.match(r"rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)", farbe or "")
    assert m, farbe
    return float(m.group(4)) if m.group(4) is not None else 1.0


def _schliessen_pruefen(s, wo):
    """✕ oben rechts in der Fensterecke, ohne Kreis (keine Fläche, kein Rand), mit dem Fokus; dahinter dunkel."""
    vw = s.js("document.documentElement.clientWidth")
    x = kasten(s, "#lb-close")
    assert x and x["y"] <= 20 and x["rechts"] >= vw - 40, (wo, x, vw)       # 16 px Rand, dazu ggf. die Rollleiste
    assert s.js("document.activeElement && document.activeElement.id") == "lb-close", wo
    assert _alpha(stil(s, "#lb-close", "backgroundColor")) == 0, (wo, stil(s, "#lb-close", "backgroundColor"))
    assert stil(s, "#lb-close", "borderTopStyle") == "none", wo
    if s.touch:
        assert x["h"] >= 44 and x["b"] >= 44, (wo, x)
    assert _alpha(stil(s, "#lightbox", "backgroundColor", "::backdrop")) >= 0.9, wo
    trifft = s.js("(() => { const a = document.querySelector('#lb-close'), r = a.getBoundingClientRect();"
                  " return a.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); })()")
    assert trifft, wo


def _album(u):
    from mat_welt import jpeg
    c = u._anmelden(mail("redakteur"), PASSWORT)
    r = c.post("/api/albums", json={"title": "Platzhalter-Album", "category": "seil"})
    assert r.status_code == 201, r.get_json()
    aid = r.json["album"]["id"]
    for _ in range(2):
        r = c.post(f"/api/albums/{aid}/photos", data={"files": [(jpeg(1600, 1067), "platzhalter.jpg")]}, headers=H,
                   content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        assert c.put(f"/api/photos/{r.json['photos'][0]['id']}", json={"lat": 50.7, "lon": 7.1}).status_code == 200
    # (Breite, Höhe, Touch, Anordnung): „neben“ = Angaben rechts vom Bild, „unter“ = Bild in voller Breite, Angaben darunter
    for breite, hoehe, touch, anordnung in ((1280, 800, False, "neben"), (740, 360, True, "neben"), (717, 512, True, "neben"),
                                            (768, 1024, True, "unter"), (360, 740, True, "unter")):
        wo = f"{breite}×{hoehe}"
        s = u.seite("redakteur", breite, hoehe, touch=touch, angebot=False)
        try:
            s.oeffnen(f"/ankerplaetze#album={aid}", warten=1.5)
            assert s.warte("!!document.querySelector('#panel.open .photo-grid button img')", 10), wo
            s.ruhe(0.5)
            assert s.klick("#panel .photo-grid button") is None, wo
            assert s.warte("document.querySelector('#lightbox').open && document.querySelector('#lb-body .lb-img img').complete", 10), wo
            s.ruhe(0.5)
            _schliessen_pruefen(s, wo)
            bild, seite = kasten(s, "#lb-body .lb-img img"), kasten(s, "#lb-body .lb-side")
            assert bild and seite, (wo, bild, seite)
            if anordnung == "neben":
                assert seite["x"] >= bild["rechts"] - 1 and seite["y"] < bild["unten"], (wo, bild, seite)
                assert bild["unten"] <= hoehe and bild["h"] >= 0.6 * min(hoehe, 800) - 60, (wo, bild)
            else:
                assert bild["b"] >= breite - 2 and seite["y"] >= bild["unten"] - 1, (wo, bild, seite)
                assert seite["y"] < hoehe - 40, (wo, "Angaben außer Sicht", seite)
            assert not rollt_seitwaerts(s), wo
            s.taste()
            assert s.warte("!document.querySelector('#lightbox').open", 5), wo
            s.sammeln()
            assert not s.fehler, (wo, s.fehler)
        finally:
            s.schliessen()
    print("L4-04/L4-13 Ankerplätze bestanden.")


def _riegenkarten(u, d):
    from mat_welt import jpeg
    c = u._anmelden(mail("redakteur"), PASSWORT)
    tid = d["teilnehmer"][0]
    r = c.post(f"/api/pruefungen/teilnehmer/{tid}/bild", data={"file": (jpeg(1200, 1600), "platzhalter.jpg")}, headers=H,
               content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    for breite, hoehe, touch in ((1280, 800, False), (360, 740, True)):
        wo = f"Riegenkarten {breite}×{hoehe}"
        s = u.seite("redakteur", breite, hoehe, touch=touch, angebot=False)
        try:
            s.oeffnen(f"/riegenkarten/{d['lehrgang']}#bewertung", warten=1.0)
            sel = f'#pruef .tn-bild.klick[data-tid="{tid}"]'
            assert s.warte(f"!!document.querySelector('{sel} img')", 10), wo
            s.ruhe(0.5)
            assert s.klick(sel) is None, wo
            assert s.warte("document.querySelector('#lightbox').open && !!document.querySelector('#lightbox .lb-profil img')", 10), wo
            s.ruhe(0.5)
            _schliessen_pruefen(s, wo)
            assert not rollt_seitwaerts(s), wo
            s.taste()
            assert s.warte("!document.querySelector('#lightbox').open", 5), wo
        finally:
            s.schliessen()
    print("L4-13 Riegenkarten bestanden.")


def test_ux_gl_grossansicht_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        d = daten(u)
        _album(u)
        _riegenkarten(u, d)


if __name__ == "__main__":
    test_ux_gl_grossansicht_browser()
    print("ok")
