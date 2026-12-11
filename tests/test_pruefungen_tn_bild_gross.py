"""Profilbild der Teilnehmenden groß (Wunsch des Nutzers, 04.12.2026) und scharf (05.12.2026, „sehr pixelig“).

Neben dem runden 256-px-Bild legt der Upload das ganze Bild (längste Kante höchstens 1600 px, anfangs 1024) unter
pruefungen/avatar-gross/<gleicher Name> ab. Der Leuchtkasten zeigt es bis 720 px breit, der Block „je TN“ 200 px
(Telefon 140 px), die Druckansicht behält 104 px. Ältere Bilder ohne große Fassung fallen auf das kleine zurück – im
Leuchtkasten in eigener Größe (256 px) mit dem Grund, im TN-Dialog mit „Noch einmal hochgeladen …“.

Vor dem Hochladen verkleinert der Browser in Stufen mit imageSmoothingQuality „high“ (S.bildVerkleinern); ein einziges
drawImage mit „low“ machte aus feinen Mustern Treppen und Moiré. Geprüft mit 1-px-Streifen: Sauber verkleinert werden
sie gleichmäßig grau.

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
    # Scharf (05.12.2026): Browser und Server rechnen auf dasselbe Maß, sauber in Stufen.
    from app import images
    assert images.AVATAR_GROSS == 1600
    assert f"const BILD_GROSS_KANTE = {images.AVATAR_GROSS};" in js
    assert 'S.bildVerkleinern(f, BILD_GROSS_KANTE, "profilbild.jpg")' in js
    assert 'S.bildVerkleinern(f, VOR_KANTE, "profilbild.jpg")' in lies("app/static/js/profile.js")
    common = lies("app/static/js/common.js")
    assert 'g.imageSmoothingQuality = "high";' in common and "while (b > zielB * 2) {" in common
    assert "reihenfolgeKnoepfe, ziel, bildVerkleinern, symbol, rollrand };" in common
    for datei in ("app/static/js/pruefungen.js", "app/static/js/profile.js"):
        assert ".getContext(\"2d\").drawImage(bild, 0, 0, c.width, c.height)" not in lies(datei), datei
    assert ".lb-profil.klein img { width: auto; max-width: min(100%, 256px); }" in css
    assert "Quadratisch zugeschnitten, 256 Pixel." not in js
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
    # Hochformat 1800 × 2400: klein quadratisch 256, groß ganz mit längster Kante 1600.
    r = c.post(f"/api/pruefungen/teilnehmer/{tids[0]}/bild", data={"file": (jpeg(1800, 2400), "anna.jpg")}, headers=H,
               content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    tn = r.json["teilnehmer"]
    name = tn["bild"].rsplit("/", 1)[1]
    assert tn["bild"] == f"/media/pruefung/avatar/{name}", tn
    assert tn["bild_gross"] == f"/media/pruefung/avatar-gross/{name}", tn
    with Image.open(os.path.join(medien, "avatar", name)) as b:
        assert b.size == (256, 256), b.size
    with Image.open(os.path.join(medien, "avatar-gross", name)) as b:
        assert b.size == (1200, 1600), b.size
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
        assert b.size == (400, 300), b.size              # kleiner als 1600: nicht hochgerechnet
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
    # Für den Browser: Anna wieder mit großer Fassung, Bernd mit einem älteren Bild (nur klein).
    r = c.post(f"/api/pruefungen/teilnehmer/{tids[0]}/bild", data={"file": (jpeg(1800, 2400), "anna.jpg")}, headers=H,
               content_type="multipart/form-data")
    assert r.status_code == 200 and r.json["teilnehmer"]["bild_gross"], r.get_json()
    r = c.post(f"/api/pruefungen/teilnehmer/{tids[1]}/bild", data={"file": (jpeg(1200, 900), "bernd.jpg")}, headers=H,
               content_type="multipart/form-data")
    os.remove(os.path.join(medien, "avatar-gross", r.json["teilnehmer"]["bild"].rsplit("/", 1)[1]))
    print("Dienst bestanden.")


LEUCHTKASTEN = """JSON.stringify((() => { const d = document.getElementById('lightbox'); const i = d && d.querySelector('.lb-profil img');
  if (!d || !d.open || !i) return null; const r = i.getBoundingClientRect();
  return {w: Math.round(r.width), h: Math.round(r.height), nat: i.naturalWidth, src: i.getAttribute('src')}; })())"""


# Feine Streifen (1 px schwarz, 1 px weiß) 4000 × 3000 als JPEG durch S.bildVerkleinern auf 1600: sauber verkleinert
# wird daraus ein gleichmäßiges Grau. Liefert Maß, Typ und die mittlere Abweichung von 128 in der Bildmitte.
STREIFEN = """(async () => {
  const q = document.createElement('canvas'); q.width = 4000; q.height = 3000;
  const g = q.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 4000, 3000); g.fillStyle = '#000';
  for (let x = 0; x < 4000; x += 2) g.fillRect(x, 0, 1, 3000);
  const roh = await new Promise((r) => q.toBlob(r, 'image/jpeg', 1));
  const f = new File([roh], 'streifen.jpg', { type: 'image/jpeg' });
  const aus = await S.bildVerkleinern(f, 1600, 'profilbild.jpg');
  const b = await createImageBitmap(aus);
  const c = document.createElement('canvas'); c.width = b.width; c.height = b.height;
  c.getContext('2d').drawImage(b, 0, 0);
  const d = c.getContext('2d').getImageData(700, 500, 200, 200).data;
  let summe = 0; for (let i = 0; i < d.length; i += 4) summe += Math.abs(d[i] - 128);
  return JSON.stringify({ w: b.width, h: b.height, typ: aus.type, name: aus.name, kleiner: aus.size < f.size,
                          abw: summe / (d.length / 4) });
})()"""


def test_browser(u, lid, tids):
    from einfuehrung_browser import uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    for breite, hoehe, touch, block in ((1280, 900, False, 200), (360, 780, True, 140)):
        s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=1.0)
            s.ruhe(1.0)
            if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
                s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
                s.warte("!document.querySelector('.einfuehrung-angebot')", 5)
            # Matrix: kleines Bild (256), Tipp öffnet den Leuchtkasten mit der großen Fassung.
            anna = f'#pruef .tn-bild.klick[data-tid="{tids[0]}"]'
            klein = s.js(f"(() => {{ const i = document.querySelector('{anna} img'); return i ? i.getAttribute('src') : null; }})()")
            assert klein and "/avatar/" in klein, klein
            assert s.klick(anna) is None
            assert s.warte("!!document.querySelector('#lightbox[open] .lb-profil img') && document.querySelector('#lightbox .lb-profil img').complete", 5)
            lb = json.loads(s.js(LEUCHTKASTEN))
            assert lb and "/avatar-gross/" in lb["src"] and lb["nat"] == 1200, lb
            assert not s.js("!!document.querySelector('#lightbox .lb-profil.klein, #lightbox .lb-hinweis')"), "kein Hinweis bei großer Fassung"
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
            # Bernd hat nur das kleine Bild: im Leuchtkasten in eigener Größe (≤ 256 px) samt Grund.
            assert s.klick("[data-act=bew-ansicht][data-a=matrix]") is None
            assert s.warte(f"!!document.querySelector('#pruef [data-act=tn-bild][data-tid=\"{tids[1]}\"]')", 5)
            assert s.klick(f'#pruef [data-act=tn-bild][data-tid="{tids[1]}"]') is None
            assert s.warte("!!document.querySelector('#lightbox[open] .lb-profil.klein img') && document.querySelector('#lightbox .lb-profil img').complete", 5)
            lb = json.loads(s.js(LEUCHTKASTEN))
            assert lb and "/avatar/" in lb["src"] and lb["nat"] == 256 and lb["w"] <= 256, lb
            hinweis = s.js("(() => { const p = document.querySelector('#lightbox .lb-hinweis'); return p && p.getBoundingClientRect().height > 0 ? p.textContent : null; })()")
            assert hinweis and "Nur klein gespeichert" in hinweis, hinweis
            s.taste()
            assert s.warte("!document.getElementById('lightbox').open", 5)
            # TN-Dialog: der Grund statt „256 Pixel“, bei Anna der Normalfall.
            # Erst weg und dann neu laden: Dieselbe Adresse mit anderem „#…“ lädt nicht neu, und stand schon
            # „#teilnehmer“ in der Adresse, geschah gar nichts – die Seite blieb in der Matrix (Wackler vom 08.12.2026).
            s.oeffnen("/profil", warten=0.3)
            s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=1.0)
            for tid, text in ((tids[1], "Nur klein gespeichert"), (tids[0], "groß unter „je TN“")):
                assert s.warte(f"!!document.querySelector('[data-act=tn-edit][data-tid=\"{tid}\"]')", 5)
                assert s.klick(f'[data-act=tn-edit][data-tid="{tid}"]') is None
                assert s.warte("!!document.querySelector('dialog[open] #tn-pb-hilfe')", 5)
                t = s.js("document.querySelector('dialog[open] #tn-pb-hilfe').textContent")
                assert text in t, (tid, t)
                s.taste()
                assert s.warte("!document.querySelector('dialog[open] #tn-pb-hilfe')", 5)
            s.sammeln()
            assert not s.fehler, (breite, s.fehler)
        finally:
            s.schliessen()
    # Verkleinern vor dem Hochladen: feine Streifen werden grau statt treppig.
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}", warten=1.0)
        v = json.loads(s.js(STREIFEN))
        assert v["w"] == 1600 and v["h"] == 1200 and v["typ"] == "image/jpeg" and v["name"] == "profilbild.jpg", v
        assert v["kleiner"], v
        assert v["abw"] < 16, v
    finally:
        s.schliessen()
    # Druckansicht „je TN“ behält 104 px.
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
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
        test_browser(u, lid, tids)
