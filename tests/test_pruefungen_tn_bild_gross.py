"""Profilbild der Teilnehmenden groß (Wunsch des Nutzers, 04.12.2026).

Neben dem runden 256-px-Bild legt der Upload das ganze Bild (längste Kante höchstens 1024 px) unter
pruefungen/avatar-gross/<gleicher Name> ab. Der Leuchtkasten zeigt es bis 720 px breit, der Block „je TN“ 200 px
(Telefon 140 px), die Druckansicht behält 104 px. Ältere Bilder ohne große Fassung fallen auf das kleine zurück.

Aufruf: python tests/test_pruefungen_tn_bild_gross.py
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"X-Requested-With": "XMLHttpRequest"}


def jpeg(breite, hoehe):
    buf = io.BytesIO()
    Image.new("RGB", (breite, hoehe), (200, 30, 30)).save(buf, "JPEG")
    buf.seek(0)
    return buf


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as f:
        return f.read()


def test_statisch():
    js = lies("app/static/js/pruefungen.js")
    assert 'a.startsWith("/media/pruefung/avatar-gross/") ? a : bildAdresse(tn)' in js
    assert 'klasse && klasse.includes("gross") ? bildGrossAdresse(tn) : bildAdresse(tn)' in js
    assert "const a = tn ? bildGrossAdresse(tn) : \"\";" in js
    css = lies("app/static/css/pruefungen.css")
    assert ".lb-profil img { width: min(100%, 720px); height: auto; object-fit: contain;" in css
    assert ".pruef:not(.druck) .tn-block-kopf .tn-bild.gross { width: 200px; height: 200px;" in css
    assert ".pruef:not(.druck) .tn-block-kopf .tn-bild.gross { width: 140px; height: 140px;" in css
    assert ".tn-block-kopf .tn-bild.gross { width: 104px; height: 104px;" in css
    assert '"avatar", "avatar-gross"' in lies("app/__init__.py")
    print("Statisch bestanden.")


def daten(u):
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Platzhalter-Lehrgang", "status": "laufend",
                                                       "ausbilder": [{"user_id": u.ids["redakteur"], "funktion": "Leitung", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    tids = []
    for v, n in (("Anna", "Platzhalter"), ("Bernd", "Beispiel")):
        r = c.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"vorname": v, "name": n, "gliederung": "OG Musterstadt"})
        assert r.status_code == 201, r.get_json()
        tids.append(r.json["teilnehmer"]["id"])
    assert c.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": "Platzhalter-Leistung"}).status_code == 201
    return c, lid, tids


def test_dienst(u, c, lid, tids):
    medien = os.path.join(u.app.config["MEDIA_DIR"], "pruefungen")
    # Hochformat 900 × 1200: klein quadratisch 256, groß ganz mit längster Kante 1024.
    r = c.post(f"/api/pruefungen/teilnehmer/{tids[0]}/bild", data={"file": (jpeg(900, 1200), "anna.jpg")}, headers=H,
               content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    tn = r.json["teilnehmer"]
    name = tn["bild"].rsplit("/", 1)[1]
    assert tn["bild"] == f"/media/pruefung/avatar/{name}", tn
    assert tn["bild_gross"] == f"/media/pruefung/avatar-gross/{name}", tn
    with Image.open(os.path.join(medien, "avatar", name)) as b:
        assert b.size == (256, 256), b.size
    with Image.open(os.path.join(medien, "avatar-gross", name)) as b:
        assert b.size == (768, 1024), b.size
    # Ausgeliefert an die Leitung, nicht ohne Anmeldung, nicht an eine unbekannte Datei.
    assert c.get(tn["bild_gross"]).status_code == 200
    anonym = u.app.test_client()
    assert anonym.get(tn["bild_gross"]).status_code in (302, 401), anonym.get(tn["bild_gross"]).status_code
    assert c.get("/media/pruefung/avatar-gross/0000000000000000.jpg").status_code == 404
    assert c.get("/media/pruefung/avatar-riesig/" + name).status_code == 404
    # Ein neues Bild räumt beide Fassungen des alten weg.
    r = c.post(f"/api/pruefungen/teilnehmer/{tids[0]}/bild", data={"file": (jpeg(400, 300), "anna2.jpg")}, headers=H,
               content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    neu = r.json["teilnehmer"]["bild"].rsplit("/", 1)[1]
    assert not os.path.exists(os.path.join(medien, "avatar", name))
    assert not os.path.exists(os.path.join(medien, "avatar-gross", name))
    with Image.open(os.path.join(medien, "avatar-gross", neu)) as b:
        assert b.size == (400, 300), b.size              # kleiner als 1024: nicht hochgerechnet
    # Älteres Bild ohne große Fassung: bild_gross fehlt, die Oberfläche nimmt das kleine.
    os.remove(os.path.join(medien, "avatar-gross", neu))
    tn = c.get(f"/api/pruefungen/lehrgaenge/{lid}").json["lehrgang"]["teilnehmer"][0]
    assert tn["bild"] and tn["bild_gross"] is None, tn
    # Bild entfernen löscht beide.
    r = c.post(f"/api/pruefungen/teilnehmer/{tids[1]}/bild", data={"file": (jpeg(1200, 900), "bernd.jpg")}, headers=H,
               content_type="multipart/form-data")
    bernd = r.json["teilnehmer"]["bild"].rsplit("/", 1)[1]
    assert c.delete(f"/api/pruefungen/teilnehmer/{tids[1]}/bild", headers=H).status_code == 200
    assert not os.path.exists(os.path.join(medien, "avatar", bernd))
    assert not os.path.exists(os.path.join(medien, "avatar-gross", bernd))
    # Für den Browser: Anna wieder mit großer Fassung.
    r = c.post(f"/api/pruefungen/teilnehmer/{tids[0]}/bild", data={"file": (jpeg(900, 1200), "anna.jpg")}, headers=H,
               content_type="multipart/form-data")
    assert r.status_code == 200 and r.json["teilnehmer"]["bild_gross"], r.get_json()
    print("Dienst bestanden.")


LEUCHTKASTEN = """JSON.stringify((() => { const d = document.getElementById('lightbox'); const i = d && d.querySelector('.lb-profil img');
  if (!d || !d.open || !i) return null; const r = i.getBoundingClientRect();
  return {w: Math.round(r.width), h: Math.round(r.height), nat: i.naturalWidth, src: i.getAttribute('src')}; })())"""


def test_browser(u, lid):
    from einfuehrung_browser import uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    for breite, hoehe, touch, block in ((1280, 900, False, 200), (360, 780, True, 140)):
        s = u.seite("redakteur", breite, hoehe, touch)
        try:
            s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=1.0)
            s.ruhe(1.0)
            if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
                s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
                s.warte("!document.querySelector('.einfuehrung-angebot')", 5)
            # Matrix: kleines Bild (256), Tipp öffnet den Leuchtkasten mit der großen Fassung.
            klein = s.js("(() => { const i = document.querySelector('#pruef .tn-bild.klick img'); return i ? i.getAttribute('src') : null; })()")
            assert klein and "/avatar/" in klein, klein
            assert s.klick("#pruef .tn-bild.klick") is None
            assert s.warte("!!document.querySelector('#lightbox[open] .lb-profil img') && document.querySelector('#lightbox .lb-profil img').complete", 5)
            lb = json.loads(s.js(LEUCHTKASTEN))
            assert lb and "/avatar-gross/" in lb["src"] and lb["nat"] == 768, lb
            # Hochformat: am Rechner so hoch, wie der Leuchtkasten erlaubt (92vh), am Telefon die volle Breite bis 55vh.
            if touch:
                assert lb["h"] >= 0.5 * hoehe or lb["w"] >= breite - 2, lb
            else:
                assert lb["h"] >= 0.8 * hoehe, lb
            s.taste()
            assert s.warte("!document.getElementById('lightbox').open", 5)
            # „je TN“: Block-Bild groß und aus der großen Fassung.
            assert s.klick("[data-act=bew-ansicht][data-a=tn]") is None
            assert s.warte("!!document.querySelector('.tn-block-kopf .tn-bild.gross img')", 5)
            g = json.loads(s.js("""JSON.stringify((() => { const e = document.querySelector('.tn-block-kopf .tn-bild.gross');
              const r = e.getBoundingClientRect(); return {w: Math.round(r.width), h: Math.round(r.height), src: e.querySelector('img').getAttribute('src')}; })())"""))
            assert g["w"] == block and g["h"] == block and "/avatar-gross/" in g["src"], (breite, g)
            assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (breite, "waagerecht")
            s.sammeln()
            assert not s.fehler, (breite, s.fehler)
        finally:
            s.schliessen()
    # Druckansicht „je TN“ behält 104 px.
    s = u.seite("redakteur", 1280, 900, False)
    try:
        tid = u.adm.get(f"/api/pruefungen/lehrgaenge/{lid}").json["lehrgang"]["teilnehmer"][0]["id"]
        s.oeffnen(f"/riegenkarten/{lid}/druck?ansicht=tn&teilnehmer={tid}", warten=1.0)
        assert s.warte("!!document.querySelector('.tn-block-kopf .tn-bild.gross')", 5)
        w = s.js("Math.round(document.querySelector('.tn-block-kopf .tn-bild.gross').getBoundingClientRect().width)")
        assert w == 104, w
    finally:
        s.schliessen()
    print("Browser (1280 Maus, 360 Touch, Druckansicht) bestanden.")


if __name__ == "__main__":
    test_statisch()
    from einfuehrung_browser import Umgebung
    with Umgebung() as u:
        c, lid, tids = daten(u)
        test_dienst(u, c, lid, tids)
        test_browser(u, lid)
