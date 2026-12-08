"""Maßnahmenplan Phase 4 nach Critique und Audit vom 04.12.2026, Paket I – Rest außerhalb Strömipedia und Materialablage:
python tests/test_plan_p4_rest.py  oder  pytest tests/test_plan_p4_rest.py

F15  Fließtext höchstens etwa 70 Zeichen je Zeile (--zeilenbreite in app.css): Beschreibungen der Prüfungsleistungen, eines
     Lehrgangs und eines Katalogs, Hilfetexte der Riegenkarten und der Leitstelle, Leerzustände. Gemessen in Chromium je
     Zeile (Zeichen mit Breite, Zeilen nach ihrer Mitte gruppiert) – „vorher“ mit den alten Regeln als Stilblatt
     darübergelegt, „nachher“ wie ausgeliefert. Tabellen, Formulare, Kacheln und Hinweiskästen bleiben unberührt.
F16  Riegenkarten: „Löschen“ einer Prüfungsleistung steht im „Mehr“ (S.menue mit alsMenue), nicht als eigener Knopf; die
     Rückfrage bleibt (Abbrechen lässt die Leistung stehen, „Löschen“ löscht).
A10  Ankerplätze: Alternativtext jedes Albumfotos aus der Bildunterschrift (Titel), sonst „Bild n von m“ – im Album, in der
     Großansicht und in der Liste „Bilder ohne Geotag“; nie der Dateiname. Neue Uploads: Ein Datum der Unix-Zeit 0 vorn im
     Dateinamen („19700101-000000“) fällt weg bzw. wird durch das Aufnahmedatum ersetzt, ein EXIF-Datum am 01.01.1970
     gilt als unbekannt (images.ursprungsname, read_exif).
A14  Ankerplätze: Kartenknöpfe deutsch – „Vergrößern“, „Verkleinern“, „Kartenebene wählen“, „Meinen Standort anzeigen“,
     der Titel des Leaflet-Links in der Quellenangabe; die Karte hat einen Namen und einen Tastaturhinweis.

1. Statisch und Dienst (ohne Browser). 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung): 1280 × 900 Maus und
360 × 780 Touch; keine Konsolenfehler, kein waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte
sind Platzhalter."""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"X-Requested-With": "XMLHttpRequest"}
# Höchstens etwa 70 Zeichen: Mit 55ch stehen in Univers/Arial gemessen 66–75 Zeichen in der längsten Zeile.
GRENZE = 78
LANG = ("Platzhaltertext für eine lange Beschreibung: Dieser Satz steht nur hier, um die Zeilenlänge zu messen, und "
        "sagt fachlich nichts aus. Er wird so oft wiederholt, bis der Absatz mehrere Zeilen füllt. ")


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def jpeg_mit_datum(datum=None):
    """Ein kleines JPEG, auf Wunsch mit EXIF-Aufnahmedatum (DateTimeOriginal)."""
    from PIL import Image
    buf = io.BytesIO()
    exif = Image.Exif()
    if datum:
        exif.get_ifd(0x8769)[0x9003] = datum
    Image.new("RGB", (64, 48), (30, 90, 160)).save(buf, "JPEG", exif=exif.tobytes())
    buf.seek(0)
    return buf


# --- 1. Statisch und Dienst --------------------------------------------------------------------------------------------

def test_statisch():
    app_css, rk_css = lies("app/static/css/app.css"), lies("app/static/css/pruefungen.css")
    # F15: ein Token, angewandt auf Fließtext – nicht auf Hinweiskästen.
    assert "  --zeilenbreite: 55ch;" in app_css
    assert ".leerzustand { color: var(--grau); padding: 14px 0; max-width: var(--zeilenbreite); }" in app_css
    assert ".leitstelle-hilfe .accordion-body, #bereich-nutzer > p.help, #bereich-einstellungen > p.help { max-width: var(--zeilenbreite); }" in app_css
    assert "#mat-globalsuche .accordion-body > p.help { max-width: var(--zeilenbreite); }" in app_css
    assert (".pruef .help:not(.notice, .notice *), .pruef .beschreibung-kopf .md, .leistung-karte .md-vorschau, .pruef-dlg details.beschreibung .md,\n"
            "#dlg .pl-fest > * { max-width: var(--zeilenbreite); }") in rk_css
    for css in (app_css, rk_css):
        for sel, block in re.findall(r"([^{}]+)\{([^{}]*zeilenbreite\)[^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
            assert "--zeilenbreite:" in block or not re.search(r"(^|[\s,>])\.notice\b(?![^()]*\))", sel), sel
    # Die Strömipedia behält ihre Lesebreite.
    assert "--lesebreite: 690px;" in app_css
    # F16: „Löschen“ der Prüfungsleistung bleibt im Menü – auch als einziger Eintrag.
    co, rk = lies("app/static/js/common.js"), lies("app/static/js/pruefungen.js")
    assert "if (eintraege.length === 1 && !opt.alsMenue) {" in co
    assert 'const zeilenMenue = (eintraege, alsMenue) => S.menue({ art: "zeilenmenue", alsMenue,' in rk
    karte = rk[rk.index("function leistungKarteHtml("):rk.index("function leistungenHtml(")]
    assert '${zeilenMenue([["Löschen", `data-act="${praefix}-del" data-lid="${l.id}"`]], true)}' in karte
    assert 'class="btn secondary small" data-act="${praefix}-del"' not in karte
    assert "if (!(await S.confirm(text))) return;" in rk[rk.index("async function leistungLoeschen("):]
    # A10: Alternativtext aus Titel oder „Bild n von m“, nie aus dem Dateinamen.
    m = lies("app/static/js/map.js")
    alt = m[m.index("function bildAlt(p, i, n) {"):]
    alt = alt[:alt.index("\n  }\n")]
    assert "original_name" not in alt and "p.title" in alt and "von ${n}" in alt
    assert m.count('alt="${esc(bildAlt(') == 3 and 'alt="${esc(bildName(' not in m and 'alt="${esc(name)}"' not in m
    assert '<img src="${esc(p.thumb)}" alt=""></button>' not in m
    # A14: deutsche Namen der Kartenknöpfe, Name und Tastaturhinweis der Karte.
    assert 'L.control.zoom({ position: "bottomright", zoomInTitle: "Vergrößern", zoomOutTitle: "Verkleinern" })' in m
    assert 'knopf.title = "Kartenebene wählen"; knopf.setAttribute("aria-label", "Kartenebene wählen");' in m
    assert "title=\"Eine JavaScript-Bibliothek für interaktive Karten\"" in m
    vorlage = lies("app/templates/index.html")
    assert ('<div id="map" role="region" aria-roledescription="Karte" aria-label="Karte der {{ modul.name.karte }}" '
            'aria-describedby="map-tasten"></div>') in vorlage
    assert '<p class="nur-vorlesen" id="map-tasten">Mit den Pfeiltasten verschiebst du die Karte' in vorlage
    print("Statisch bestanden.")


def test_ursprungsname():
    from app.images import ursprungsname
    faelle = [
        ("19700101-000000.jpg", None, "bild.jpg"),
        ("19700101-000000.jpg", "2026-05-01T10:00:00", "20260501-100000.jpg"),
        ("19700101_000000123-Platzhalter.jpg", None, "Platzhalter.jpg"),
        ("19700101-010203 (1).jpg", None, "bild.jpg"),
        ("19691231-230000.heic", None, "bild.heic"),
        ("19700101-000000-Platzhalter Nord.JPG", "2026-05-01T10:00:00", "20260501-100000-Platzhalter Nord.JPG"),
        ("19700101000000.mp4", None, "bild.mp4"),
        # Unverändert: andere Daten, „1970“ mitten im Namen, kein Datum mit Uhrzeit.
        ("20260501-100000.jpg", None, "20260501-100000.jpg"),
        ("IMG_19700101.jpg", None, "IMG_19700101.jpg"),
        ("197001011.jpg", None, "197001011.jpg"),
        ("48698.jpg", None, "48698.jpg"),
        ("", None, ""),
    ]
    for name, datum, soll in faelle:
        assert ursprungsname(name, datum) == soll, (name, datum, ursprungsname(name, datum))
    print("Dateiname bestanden.")


def test_upload_ohne_1970():
    """Hochladen ins Album: Dateiname ohne 1970-Präfix, ein EXIF-Datum am 01.01.1970 gilt als unbekannt."""
    import tempfile
    from test_material import make_app
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = app.test_client()
        assert c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        r = c.post("/api/albums", json={"title": "Platzhalter-Album", "category": "seil"})
        assert r.status_code == 201, r.get_json()
        aid = r.json["album"]["id"]
        dateien = [(jpeg_mit_datum(), "19700101-000000.jpg"), (jpeg_mit_datum("1970:01:01 00:00:00"), "19700101-000000-Platzhalter.jpg"),
                   (jpeg_mit_datum("2026:05:01 10:00:00"), "19700101-000000.jpg"), (jpeg_mit_datum(), "Platzhalter.jpg")]
        r = c.post(f"/api/albums/{aid}/photos", data={"files": dateien}, headers=H, content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        fotos = r.json["photos"]
        assert [(p["original_name"], p["taken_at"]) for p in fotos] == [
            ("bild.jpg", None), ("Platzhalter.jpg", None), ("20260501-100000.jpg", "2026-05-01T10:00:00"), ("Platzhalter.jpg", None)], fotos
        assert not any(p["original_name"].startswith("1970") for p in fotos)
    print("Upload bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

# Zeichen je Zeile: für jedes Element zu sel die längste Zeile (Zeichen mit Breite; Zeilen nach ihrer Mitte gruppiert).
ZEILEN = r"""((sels) => {
  const out = {};
  for (const sel of sels) {
    const els = [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length);
    if (!els.length) continue;
    out[sel] = Math.max(...els.map((el) => {
      const zeilen = [];
      const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      let t;
      while ((t = w.nextNode())) {
        for (let i = 0; i < t.textContent.length; i++) {
          const r = document.createRange(); r.setStart(t, i); r.setEnd(t, i + 1);
          const q = r.getClientRects()[0];
          if (!q || q.width === 0) continue;
          const mitte = q.top + q.height / 2;
          let z = zeilen.find((x) => Math.abs(x.m - mitte) < 6);
          if (!z) { z = { m: mitte, n: 0 }; zeilen.push(z); }
          z.n++;
        }
      }
      return zeilen.length ? Math.max(...zeilen.map((z) => z.n)) : 0;
    }));
  }
  return out;
})"""
# Die alten Regeln (vor F15) als Stilblatt darübergelegt: Beschreibungen ohne Grenze, Hilfetexte 100ch.
ALT = """.leistung-karte .md-vorschau, .pruef .beschreibung-kopf .md, .leerzustand, .pruef-dlg details.beschreibung .md,
#dlg .pl-fest > * { max-width: none !important; }
.pruef .help, .leitstelle-hilfe .accordion-body, #bereich-nutzer > p.help, #bereich-einstellungen > p.help,
#mat-globalsuche .accordion-body > p.help { max-width: 100ch !important; }"""


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def daten(u):
    """Lehrgang (Leitung: redakteur) mit Beschreibung und zwei Leistungen mit langer Beschreibung, ein zweiter ohne
    Teilnehmende, ein Katalog mit Beschreibung und Leistung, ein Album mit zwei Bildern (eins mit Titel), ein Konto mit
    Zugang zur Leitstelle."""
    from test_material import jpeg
    r = u.adm.post("/api/admin/users", json={"email": "uebung-admin@example.invalid", "password": "passwort1", "name": "Übungskonto admin",
                                              "rechte": {"verwaltung": 3, "material": 3, "wiki": 3, "karte": 3, "pruefungen": 3}})
    assert r.status_code == 201, r.get_json()
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Platzhalter-Lehrgang", "status": "laufend", "beschreibung": LANG * 3,
                                                       "ausbilder": [{"user_id": u.ids["redakteur"], "funktion": "Leitung", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    for i in range(2):
        r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={
            "bezeichnung": f"Platzhalter-Leistung {i + 1}", "beschreibung_md": LANG * 3 + "\n\n- " + LANG + "\n- kurz"})
        assert r.status_code == 201, r.get_json()
    r = u.adm.post("/api/pruefungen/kataloge", json={"titel": "Platzhalter-Katalog", "beschreibung": LANG * 2})
    assert r.status_code == 201, r.get_json()
    kid = r.json["katalog"]["id"]
    r = u.adm.post(f"/api/pruefungen/kataloge/{kid}/leistungen", json={"bezeichnung": "Platzhalter-Katalogleistung", "beschreibung_md": LANG * 3})
    assert r.status_code == 201, r.get_json()
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    r = c.post("/api/albums", json={"title": "Platzhalter-Album", "category": "seil", "description": LANG * 2})
    assert r.status_code == 201, r.get_json()
    aid = r.json["album"]["id"]
    r = c.post(f"/api/albums/{aid}/photos", data={"files": [(jpeg(), "Platzhalter-Datei.jpg"), (jpeg(), "19700101-000000.jpg")]},
               headers=H, content_type="multipart/form-data")
    assert r.status_code == 201, r.get_json()
    p1, p2 = r.json["photos"]
    assert p2["original_name"] == "bild.jpg", p2
    assert c.put(f"/api/photos/{p1['id']}", json={"lat": 50.7, "lon": 7.1, "title": "Platzhalter-Unterschrift", "note": LANG}).status_code == 200
    assert c.put(f"/api/photos/{p2['id']}", json={"lat": 50.7, "lon": 7.1}).status_code == 200
    return lid, kid, aid


def zeilen_seiten(lid, kid, aid):
    """(Rolle, Adresse, Bezeichnung, worauf warten, gemessene Selektoren)."""
    beschreibung = [".leistung-karte .md-vorschau p", ".leistung-karte .md-vorschau li", ".pruef .beschreibung-kopf .md"]
    return [
        ("redakteur", f"/riegenkarten/{lid}#leistungen", "Leistungen", "document.querySelector('.leistung-karte .md-vorschau p')", beschreibung),
        ("redakteur", f"/riegenkarten/kataloge/{kid}", "Katalog", "document.querySelector('.leistung-karte .md-vorschau p')", beschreibung),
        ("redakteur", f"/riegenkarten/{lid}#teilnehmer", "Teilnehmende (leer)", "document.querySelector('#reiter-inhalt .leerzustand')",
         ["#reiter-inhalt .leerzustand"]),
        ("admin", "/leitstelle", "Leitstelle", "document.querySelector('.leitstelle-hilfe')",
         [".leitstelle-hilfe .accordion-body p", ".leitstelle-hilfe .accordion-body li", "#bereich-nutzer > p.help",
          "#mat-globalsuche .accordion-body > p.help"]),
        ("mitglied", "/profil", "Profil", "document.querySelector('#f-profile')", ["main .help"]),
        ("redakteur", f"/ankerplaetze#album={aid}", "Ankerplätze (Album)", "document.querySelector('#panel-body .photo-grid')",
         ["#panel-body .text-zeilen", "#panel-body .help"]),
    ]


def zeilenlaenge(u, liste, breite, hoehe, touch):
    bericht = []
    for rolle, pfad, titel, warten, sels in liste:
        s = u.seite(rolle, breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(pfad, warten=1.0)
            s.ruhe(1.0)
            ohne_angebot(s)
            assert da(s, warten), (titel, breite)
            s.js("document.querySelectorAll('details.beschreibung-kopf, details.lg-kopf, details.accordion').forEach((d) => { d.open = true; }); true")
            s.b.warten(0.3)
            nachher = s.js(f"({ZEILEN})({json.dumps(sels)})")
            s.js(f"(() => {{ const st = document.createElement('style'); st.id = 'alt-zeilen'; st.textContent = {json.dumps(ALT)}; document.head.append(st); return true; }})()")
            vorher = s.js(f"({ZEILEN})({json.dumps(sels)})")
            s.js("document.querySelector('#alt-zeilen').remove(); true")
            assert nachher, (titel, breite, "nichts gemessen")
            for sel, n in nachher.items():
                bericht.append((titel, breite, sel, vorher.get(sel), n))
                assert n <= GRENZE, (titel, breite, sel, n)
            assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (titel, breite, "waagerecht")
            s.sammeln()
            assert not s.fehler, (titel, breite, s.fehler)
        finally:
            s.schliessen()
    for titel, breite, sel, v, n in bericht:
        print(f"  {titel} {breite}: {sel} vorher {v}, nachher {n} Zeichen")
    if breite >= 1280:
        # Am deutlichsten: Die Beschreibungen der Leistungen liefen bis über 160 Zeichen.
        leistungen = [v for t, _b, sel, v, _n in bericht if t == "Leistungen" and "md-vorschau p" in sel]
        assert leistungen and leistungen[0] >= 150, leistungen
        assert all(v > n for t, _b, sel, v, n in bericht if t in ("Leistungen", "Katalog", "Leitstelle")), bericht
    return bericht


MENUE = r"""(() => [...document.querySelectorAll('.leistung-karte')].map((k) => ({
  name: k.querySelector('.titel').firstChild.textContent.trim(),
  knoepfe: [...k.querySelectorAll('button, summary')].filter((b) => b.getClientRects().length && !b.closest('.menue-liste'))
    .map((b) => b.getAttribute('aria-label') || b.textContent.trim()),
  mehr: [...k.querySelectorAll('details.menue > .menue-liste [role=menuitem]')].map((b) => [b.textContent.trim(), b.dataset.act]),
})))()"""


def loeschen(u, lid, breite, hoehe, touch):
    """„Löschen“ steht im „Mehr“ jeder Leistungskarte; Abbrechen in der Rückfrage lässt die Leistung stehen, „Löschen“
    löscht sie. Am Finger sind „Mehr“ und der Eintrag mindestens 44 px hoch, mit der Maus mindestens 24 px."""
    s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#leistungen", warten=1.0)
        s.ruhe(1.0)
        ohne_angebot(s)
        assert da(s, "document.querySelector('.leistung-karte details.menue')"), breite
        karten = s.js(MENUE)
        assert len(karten) == 2, karten
        for k in karten:
            assert "Löschen" not in k["knoepfe"] and "Mehr" in k["knoepfe"] and "Bearbeiten" in k["knoepfe"], k
            assert [t for t, _a in k["mehr"]] == ["Löschen"] and k["mehr"][0][1] == "pl-del", k
        mindest = 44 if touch else 24

        def menue_auf():
            assert s.klick(".leistung-karte details.menue > summary") is None
            assert da(s, "document.querySelector('.leistung-karte details.menue[open]')"), "Menü offen"
            # Erst nach dem „toggle“ steht die Liste an ihrem Platz (menueAusrichten setzt right: auto) – ein Tipp davor
            # traf am Telefon die alte Lage, also die Seite daneben, und schloss das Menü (beim ersten Lauf oft).
            assert da(s, "document.querySelector('.leistung-karte details.menue[open] > .menue-liste').style.right === 'auto'"), "Menü ausgerichtet"
            masse = s.js("""(() => { const d = document.querySelector('.leistung-karte details.menue[open]');
              const a = d.querySelector('summary').getBoundingClientRect(), b = d.querySelector('[role=menuitem]').getBoundingClientRect();
              return [a.height, b.height, b.width]; })()""")
            assert all(x >= mindest for x in masse), (breite, masse)
            assert s.klick(".leistung-karte details.menue[open] [role=menuitem]") is None
            assert da(s, "document.querySelector('dialog[open] #c-titel')"), "Rückfrage"
            return s.js("document.querySelector('dialog[open] #c-titel').textContent")

        titel = menue_auf()
        assert titel == "Prüfungsleistung „Platzhalter-Leistung 1“ löschen?", titel
        assert s.js("document.querySelector('dialog[open] #c-ok').className") == "btn danger"
        assert s.klick("dialog[open] #c-no") is None
        assert da(s, "!document.querySelector('dialog[open]')"), "Rückfrage zu"
        assert s.js("document.querySelectorAll('.leistung-karte').length") == 2
        menue_auf()
        assert s.klick("dialog[open] #c-ok") is None
        assert da(s, "document.querySelectorAll('.leistung-karte').length === 1"), "gelöscht"
        assert s.js(MENUE)[0]["name"] == "Platzhalter-Leistung 2"
        assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (breite, "waagerecht")
        s.sammeln()
        assert not s.fehler, (breite, s.fehler)
    finally:
        s.schliessen()
    # Für den nächsten Durchgang wieder zwei Leistungen.
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": "Platzhalter-Leistung 1", "beschreibung_md": LANG})
    assert r.status_code == 201, r.get_json()
    r = u.adm.put(f"/api/pruefungen/lehrgaenge/{lid}/leistungen/reihenfolge", json={"ids": sorted(
        [x["id"] for x in u.adm.get(f"/api/pruefungen/lehrgaenge/{lid}").json["lehrgang"]["leistungen"]], reverse=True)})
    assert r.status_code == 200, r.get_json()


ENGLISCH = re.compile(r"\b(Zoom in|Zoom out|Layers|Close popup|Marker|A JavaScript library)\b")


def karte_und_album(u, aid, breite, hoehe, touch):
    s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
    try:
        # Erst die Karte ohne offenes Album (am Telefon deckt das Album sie zu): Tippflächen der Kartenknöpfe.
        s.oeffnen("/ankerplaetze", warten=1.0)
        s.ruhe(1.0)
        ohne_angebot(s)
        assert da(s, "document.querySelector('.leaflet-control-zoom-in')"), breite
        masse = s.js("[...document.querySelectorAll('.leaflet-control-zoom a, .leaflet-control-layers-toggle, .locate-me')]"
                     ".filter((e) => e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return [r.width, r.height]; })")
        assert len(masse) == 4 and all(w >= (44 if touch else 24) and h >= (44 if touch else 24) for w, h in masse), masse
        s.oeffnen(f"/ankerplaetze?album=1#album={aid}", warten=1.0)    # die Anfrage lädt die Seite neu (nur die Raute nicht)
        s.ruhe(1.0)
        ohne_angebot(s)
        assert da(s, "document.querySelector('#panel-body .photo-grid img')"), breite
        # A14: Namen und Titel aller Kartenknöpfe deutsch, die Karte mit Namen und Tastaturhinweis.
        k = s.js(r"""(() => { const t = (sel, a) => { const e = document.querySelector(sel); return e ? e.getAttribute(a) : null; };
          return { rein: [t('.leaflet-control-zoom-in', 'title'), t('.leaflet-control-zoom-in', 'aria-label')],
                   raus: [t('.leaflet-control-zoom-out', 'title'), t('.leaflet-control-zoom-out', 'aria-label')],
                   ebenen: [t('.leaflet-control-layers-toggle', 'title'), t('.leaflet-control-layers-toggle', 'aria-label')],
                   ebenenListe: [t('.leaflet-control-layers-base', 'role'), t('.leaflet-control-layers-base', 'aria-label')],
                   standort: [t('.locate-me', 'title'), t('.locate-me', 'aria-label')],
                   leaflet: t('.leaflet-control-attribution a[href="https://leafletjs.com"]', 'title'),
                   karte: [t('#map', 'role'), t('#map', 'aria-roledescription'), t('#map', 'aria-label'), t('#map', 'tabindex')],
                   hinweis: (document.getElementById(document.querySelector('#map').getAttribute('aria-describedby')) || {}).textContent,
                   alle: [...document.querySelectorAll('.leaflet-container [title], .leaflet-container [aria-label], .leaflet-container [alt]')]
                     .map((e) => [e.getAttribute('title'), e.getAttribute('aria-label'), e.getAttribute('alt')].filter(Boolean).join(' | ')) }; })()""")
        assert k["rein"] == ["Vergrößern", "Vergrößern"] and k["raus"] == ["Verkleinern", "Verkleinern"], k
        assert k["ebenen"] == ["Kartenebene wählen", "Kartenebene wählen"] and k["ebenenListe"] == ["radiogroup", "Kartenebene"], k
        assert k["standort"] == ["Meinen Standort anzeigen", "Meinen Standort anzeigen"], k
        assert k["leaflet"] == "Eine JavaScript-Bibliothek für interaktive Karten", k
        assert k["karte"] == ["region", "Karte", "Karte der Ankerplätze", "0"], k
        assert k["hinweis"].startswith("Mit den Pfeiltasten verschiebst du die Karte"), k
        assert not [x for x in k["alle"] if ENGLISCH.search(x)], k["alle"]
        # Die Quellenangabe selbst bleibt inhaltlich, wie sie ist (OpenStreetMap usw.).
        assert "Leaflet" in s.js("document.querySelector('.leaflet-control-attribution').textContent")
        # A10: im Album Titel bzw. „Bild n von m“ – nicht „bild.jpg“ und kein Dateiname.
        alts = s.js("[...document.querySelectorAll('#panel-body .photo-grid img')].map((i) => i.alt)")
        assert alts == ["Platzhalter-Unterschrift", "Bild 2 von 2"], alts
        assert s.klick('#panel-body .photo-grid button[data-i="1"]') is None
        assert da(s, "document.querySelector('#lightbox[open] .lb-img img')"), "Großansicht"
        gross = s.js("[document.querySelector('#lightbox .lb-img img').alt, document.querySelector('#lightbox .lb-side h2').textContent]")
        assert gross == ["Bild 2 von 2", "Bild 2 von 2"], gross
        s.taste()
        assert da(s, "!document.querySelector('#lightbox[open]')"), "Großansicht zu"
        s.b.warten(0.5)            # Das Schließen geht über den Verlauf (S.dialogVerlauf) – erst danach der nächste Tipp.
        s.ruhe(1.0)
        assert s.klick('#panel-body .photo-grid button[data-i="0"]') is None
        assert da(s, "document.querySelector('#lightbox[open] .lb-img img')"), "Großansicht"
        assert s.js("document.querySelector('#lightbox .lb-img img').alt") == "Platzhalter-Unterschrift"
        s.taste()
        assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (breite, "waagerecht")
        s.sammeln()
        assert not s.fehler, (breite, s.fehler)
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        lid, kid, aid = daten(u)
        liste = zeilen_seiten(lid, kid, aid)
        zeilenlaenge(u, liste, 1280, 900, False)
        zeilenlaenge(u, liste, 360, 780, True)
        print("F15 Zeilenlänge 1280 und 360 bestanden.")
        loeschen(u, lid, 1280, 900, False)
        loeschen(u, lid, 360, 780, True)
        print("F16 Löschen im Mehr bestanden.")
        karte_und_album(u, aid, 1280, 900, False)
        karte_und_album(u, aid, 360, 780, True)
        print("A10/A14 Album und Karte bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_ursprungsname()
    test_upload_ohne_1970()
    test_browser()
    print(json.dumps({"ok": True}))
