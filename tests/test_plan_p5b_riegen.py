"""Maßnahmenplan Phase 5b (Robustheit), Paket „Riegenkarten und Ankerplätze“ (Audit 04.12.2026, Critique a/b).

1. B-Z2/B10 Profilbild der Teilnehmenden: am Finger 44 × 44 px Trefferfläche (vorher 28 × 28), unsichtbar und ohne den
   Namen daneben zu überdecken (gemessen mit elementFromPoint); der Knopf heißt „Profilbild von <Name> vergrößern“.
2. B10: Ohne Stempel steht unter dem Häkchen ein leeres span statt eines deaktivierten Knopfs ohne Namen; die
   Mängelübersicht der Druckansicht hat unter der h1 h2 (vorher h3), im selben Aussehen.
3. B11: 390 px mit 32 px Grundschrift (Text 200 %): Teilnehmende, alle drei Ansichten der Bewertung und Mängel ohne
   waagerechten Bildlauf (Knöpfe brechen um, der Ansichtsumschalter wird zweizeilig, die Statusspalte wächst mit „mangelhaft“). Der
   Seitenfuß („Fragen: verwalter@…“) ragt dabei app-weit 1 px hinaus – er ist nicht Teil dieses Pakets und für die
   Messung ausgeblendet.
4. B5: Ergebnisknöpfe „bestanden / nicht bestanden“ ohne Deckkraft und Graustufen (vorher 3,12 : 1), gesetzt mit ✓,
   Fläche und fett; eingefrorene Zellen gedämpft über Graustufen statt Deckkraft – Kontrast mit eingerechneter Deckkraft.
5. F45 Ankerplätze: Die Leiste ist keine Live-Region mehr; #panel-ansage sagt nur „Liste der Alben“ bzw. „Album „X“
   geöffnet“, der Fokus springt auf die Überschrift und beim Schließen zurück auf „Alben“ bzw. den Marker.

Aufruf: python tests/test_plan_p5b_riegen.py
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


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as f:
        return f.read()


def test_statisch():
    js = lies("app/static/js/pruefungen.js")
    css = lies("app/static/css/pruefungen.css")
    # 1. Profilbild: Name mit Handlung, Bild ohne eigenen Namen; Fläche am Finger.
    assert 'title="Profilbild vergrößern" aria-label="Profilbild von ${esc(tnName(tn))} vergrößern' in js
    assert '<img src="${esc(a)}" alt="" width="256" height="256" loading="lazy">' in js      # Maße seit Audit 07.12.2026 (A3)
    assert ('.tn-bild.klick:not(.gross)::after { content: ""; position: absolute; left: -10px; top: 50%; width: 44px; '
            'height: 44px; transform: translateY(-50%); }') in css
    assert ".zelle-zeile .tn-bild.klick:not(.gross)::after { top: -6px; transform: none; }" in css
    assert ".pruef .table-scroll :is(th, td):first-child { padding-left: 10px; }" in css
    finger = css[css.index("/* Fingerbedienung: mindestens 44 px Höhe"):]
    assert finger.index(".tn-bild.klick:not(.gross)::after") < finger.index("\n}\n")   # nur unter pointer: coarse
    # 2. Stempel und Druck.
    assert '`<span class="vk-stempel vk-stand" data-tid="${tn.id}" data-vid="${v.id}"></span>`' in js and 'aria-label="${esc(stempelName(st))}"` : "disabled"' not in js
    assert "span.vk-stempel { cursor: default; text-decoration: none; }" in css and ".vk-stempel:disabled" not in css
    assert 'const h = opts.druck ? "h2" : "h3";' in js
    assert ".tn-gruppe h2 { font-size: var(--fs-titel); }" in css   # 1.05rem als Token (DS-12)
    # 4. Ergebnisknöpfe und eingefrorene Zellen ohne Deckkraft.
    assert "opacity: .65" not in css and "opacity: .55" not in css and ".zelle.gesperrt { filter: grayscale(1); }" in css
    # Seit Plan Phase 5c (F10): Zeichen ✓/✗ statt 👍/👎, gesetzt helle Fläche, kräftiger Rand, fett – ohne eigenen Haken
    # davor (er wäre neben dem ✓ doppelt) und nicht mehr weiß auf Grün bzw. Rot.
    assert '<span class="haken" aria-hidden="true">✓</span>' not in js
    # Seit Phase 6 (F16) fett über die gemeinsame Auswahlregel in app.css; weiterhin ohne zweites Häkchen.
    assert '.erg-knopf[aria-pressed="true"]::before, .bew-wahl button[data-erg][aria-pressed="true"]::before { content: none; }' in css
    assert ".erg-knopf.sel { font-weight: 700; color: var(--weiss); }" not in css
    # 5. Ankerplätze.
    idx = lies("app/templates/index.html")
    assert '<aside class="panel" id="panel" inert aria-hidden="true">' in idx and 'aria-live="polite">\n    <div class="panel-head">' not in idx
    assert '<p class="nur-vorlesen" id="panel-ansage" role="status" aria-live="polite"></p>' in idx
    assert '<h2 id="panel-title" tabindex="-1"></h2>' in idx
    m = lies("app/static/js/map.js")
    assert 'satz: "Liste der Alben"' in m and "satz: `Album „${a.title}“ geöffnet`" in m
    assert "panelTitle.focus({ preventScroll: true });" in m
    print("Statisch bestanden.")


def jpeg(farbe):
    buf = io.BytesIO()
    Image.new("RGB", (400, 400), farbe).save(buf, "JPEG")
    buf.seek(0)
    return buf


def daten(u):
    """Lehrgang (Leitung: Redakteur) mit drei Teilnehmenden – Anna und Bernd mit Bild, Carla ohne und mit vermerktem
    Ergebnis (eingefroren) –, drei Voraussetzungen, zwei Leistungen (eine mit Kriterien), Mängel; dazu zwei Alben, eins
    mit einem Bild auf der Karte. Alles Platzhalter."""
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Platzhalter-Lehrgang", "status": "laufend",
                                                       "ausbilder": [{"user_id": u.ids["redakteur"], "funktion": "Leitung", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    tids = []
    for i, (v, n) in enumerate((("Anna", "Platzhalter"), ("Bernd", "Beispiel-Langername"), ("Carla", "Muster"))):
        r = c.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"vorname": v, "name": n, "gliederung": "OG Musterstadt"})
        assert r.status_code == 201, r.get_json()
        tids.append(r.json["teilnehmer"]["id"])
        if i < 2:
            r = c.post(f"/api/pruefungen/teilnehmer/{tids[-1]}/bild", data={"file": (jpeg((30 * i, 120, 200)), "b.jpg")},
                       headers=H, content_type="multipart/form-data")
            assert r.status_code == 200, r.get_json()
    vids = []
    for k in (1, 2, 3):
        r = c.post(f"/api/pruefungen/lehrgaenge/{lid}/voraussetzungen", json={"bezeichnung": f"Platzhalter-Voraussetzung {k}"})
        assert r.status_code == 201, r.get_json()
        vids.append(r.json["voraussetzung"]["id"])
    assert c.put(f"/api/pruefungen/teilnehmer/{tids[0]}/voraussetzungen/{vids[0]}", json={"erfuellt": True}).status_code == 200
    assert c.put(f"/api/pruefungen/teilnehmer/{tids[1]}/voraussetzungen/{vids[1]}", json={"erfuellt": False}).status_code == 200
    lls = []
    for k in (1, 2):
        r = c.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": f"Platzhalter-Leistung {k}"})
        assert r.status_code == 201, r.get_json()
        lls.append(r.json["leistung"]["id"])
    kids = [c.post(f"/api/pruefungen/leistungen/{lls[1]}/kriterien", json={"bezeichnung": f"Platzhalter-Kriterium {k}"}).json["kriterium"]["id"]
            for k in "ABC"]
    for tid, lid_, body in ((tids[0], lls[0], {"ergebnis": "mangelhaft", "kommentar": "Platzhalter"}),
                            (tids[1], lls[0], {"ergebnis": "bestanden"}),
                            (tids[0], lls[1], {"ergebnis": "mangelhaft", "kommentar": "Platzhalter",
                                               "kriterien": {str(kids[0]): True, str(kids[1]): False}}),
                            (tids[1], lls[1], {"ergebnis": "bestanden", "zeit_sekunden": 95,
                                               "kriterien": {str(k): True for k in kids}})):
        r = c.post(f"/api/pruefungen/teilnehmer/{tid}/leistungen/{lid_}/versuche", json=body)
        assert r.status_code == 201, r.get_json()
    assert c.put(f"/api/pruefungen/teilnehmer/{tids[2]}/ergebnis", json={"ergebnis": "bestanden"}).status_code == 200
    # Ankerplätze
    alben = []
    for k in (1, 2):
        r = c.post("/api/albums", json={"title": f"Platzhalter-Album {k}", "category": "wasser"})
        assert r.status_code == 201, r.get_json()
        alben.append(r.json["album"]["id"])
    with open(os.path.join(WURZEL, "app/static/uebung/karte/uebungsbild-1.jpg"), "rb") as fh:
        bild = fh.read()
    r = c.post(f"/api/albums/{alben[0]}/photos", data={"files": (io.BytesIO(bild), "platzhalter.jpg")},
               content_type="multipart/form-data", headers=H)
    assert r.status_code == 201, r.get_json()
    assert c.put(f"/api/photos/{r.json['photos'][0]['id']}", json={"lat": 50.0, "lon": 7.0}).status_code == 200
    return lid, tids, vids


def angebot_weg(s):
    """Das Angebot der Einführung („Nicht jetzt“) schließen, falls es kommt."""
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
        s.warte("!document.querySelector('.einfuehrung-angebot')", 5)


def ansicht(s, a):
    s.js(f"document.querySelector('[data-act=bew-ansicht][data-a={a}]').click(); true")
    assert s.warte(f"!!document.querySelector('#bew-ansicht-{a}[aria-selected=true]') && !!document.querySelector('#bew-inhalt')", 5), a


# Je Profilbild (nicht die großen): wie weit ein Tipp von der Mitte aus waagerecht und senkrecht noch das Bild trifft
# (elementFromPoint), ob die vier Ecken dieser Fläche es treffen, welche anderen Bedienelemente in der Fläche liegen, Name.
TIPP = """JSON.stringify([...document.querySelectorAll('#pruef .tn-bild.klick:not(.gross)')].filter((b) => b.getClientRects().length).map((b) => {
  b.scrollIntoView({ block: 'center' });
  const r = b.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  const trifft = (x, y) => { const t = document.elementFromPoint(x, y); return !!t && (t === b || b.contains(t)); };
  let links = 0, rechts = 0, oben = 0, unten = 0;
  while (links < 40 && trifft(cx - links - 1, cy)) links++;
  while (rechts < 40 && trifft(cx + rechts + 1, cy)) rechts++;
  while (oben < 40 && trifft(cx, cy - oben - 1)) oben++;
  while (unten < 40 && trifft(cx, cy + unten + 1)) unten++;
  const ecken = [[-links, -oben], [rechts, -oben], [-links, unten], [rechts, unten]].every(([dx, dy]) => trifft(cx + dx, cy + dy));
  const BED = 'a[href], button, input, select, textarea, summary, [role=button], [tabindex]:not([tabindex="-1"])';
  const box = { l: cx - links, r: cx + rechts, t: cy - oben, b: cy + unten };
  const ueber = [...document.querySelectorAll(BED)].filter((n) => n !== b && !n.contains(b) && !b.contains(n) && n.getClientRects().length)
    .filter((n) => { const q = n.getBoundingClientRect(); return q.left < box.r && q.right > box.l && q.top < box.b && q.bottom > box.t; })
    .map((n) => `${n.tagName}.${n.className}`);
  return { name: b.getAttribute('aria-label'), alt: b.querySelector('img').getAttribute('alt'), rolle: b.getAttribute('role'),
           breite: links + rechts + 1, hoehe: oben + unten + 1, ecken, ueber, x: cx - links + 1, y: cy };
}))"""


def test_profilbild_am_finger(u, lid, tids):
    from einfuehrung_browser import uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    namen = {"Profilbild von Anna Platzhalter vergrößern", "Profilbild von Bernd Beispiel-Langername vergrößern"}
    # Telefon, Tablet (Tabelle), Telefon quer (Matrix bei wenig Höhe).
    for breite, hoehe in ((360, 780), (1024, 768), (844, 390)):
        s = u.seite("redakteur", breite, hoehe, True, angebot=False)
        try:
            gesehen = 0
            for pfad, ansichten in ((f"/riegenkarten/{lid}#teilnehmer", [None]), (f"/riegenkarten/{lid}#bewertung", ["matrix", "leistung"]),
                                    (f"/riegenkarten/{lid}#maengel", [None]), (f"/riegenkarten/{lid}/druck", [None])):
                s.oeffnen(pfad, warten=0.5)
                angebot_weg(s)
                # Die Größe steht fest (28 px), auch wenn ein Bild (loading=lazy) noch lädt.
                assert s.warte("[...document.querySelectorAll('#pruef .tn-bild.klick')].some((b) => b.getClientRects().length)", 10), pfad
                for a in ansichten:
                    if a:
                        ansicht(s, a)
                        assert s.warte("!!document.querySelector('#bew-inhalt .tn-bild.klick')", 5), a
                    wo = f"{breite}×{hoehe} {pfad} {a or ''}"
                    for b in json.loads(s.js(TIPP)):
                        gesehen += 1
                        assert b["rolle"] == "button" and b["name"] in namen and b["alt"] == "", (wo, b)
                        assert b["breite"] >= 44 and b["hoehe"] >= 44 and b["ecken"], (wo, b)
                        assert not b["ueber"], (wo, "Fläche überdeckt", b)
            assert gesehen >= 8, (breite, gesehen)
            # Ein Tipp an den linken Rand der Fläche (neben das sichtbare Bild) öffnet den Leuchtkasten.
            s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=0.5)
            angebot_weg(s)
            assert s.warte("!!document.querySelector('#pruef .tn-bild.klick')", 10)
            # Nur das erste Bild messen: TIPP holt jedes Bild in die Mitte, die Lage des ersten wäre danach veraltet (seit
            # html scroll-padding-top unter der Kopfleiste trägt – UI/UX-Audit 11.12.2026, SN-04 – rollt die Seite dabei).
            b = json.loads(s.js(TIPP.replace(".filter((b) => b.getClientRects().length).map(", ".filter((b) => b.getClientRects().length).slice(0, 1).map(")))[0]
            links = s.js("[...document.querySelectorAll('#pruef .tn-bild.klick')].find((e) => e.getClientRects().length).getBoundingClientRect().left")
            assert b["x"] < links - 5, (b, links)
            s.b.rufen("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": b["x"], "y": b["y"]}])
            s.b.rufen("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
            assert s.warte("!!document.querySelector('#lightbox[open] .lb-profil img')", 5), breite
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()
    # Mit der Maus bleibt das Bild 28 px groß, ohne Fläche darüber hinaus.
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('#pruef .tn-bild.klick img')", 10)
        b = json.loads(s.js(TIPP))[0]
        assert b["breite"] <= 30 and b["hoehe"] <= 30, b
    finally:
        s.schliessen()
    print("Profilbild am Finger bestanden.")


# Knöpfe mit leerem Namen im Accessibility-Baum (Chromium berechnet den Namen wie eine Vorlesehilfe).
def leere_knoepfe(s):
    s.b.rufen("Accessibility.enable")
    baum = s.b.rufen("Accessibility.getFullAXTree")["nodes"]
    return [n.get("backendDOMNodeId") for n in baum if not n.get("ignored") and (n.get("role") or {}).get("value") == "button"
            and not ((n.get("name") or {}).get("value") or "").strip()]


def test_semantik(u, lid, tids, vids):
    from einfuehrung_browser import uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    s = u.seite("redakteur", 1024, 768, True, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('.tn-matrix input[data-vk]')", 10)
        # 9 Zellen, 2 mit Stempel: 7 leere spans, kein deaktivierter Knopf, kein Knopf ohne Namen auf der Seite.
        z = json.loads(s.js("""JSON.stringify({ leer: document.querySelectorAll('.tn-matrix span.vk-stempel').length,
          knopf: document.querySelectorAll('.tn-matrix button.vk-stempel').length,
          aus: document.querySelectorAll('.tn-matrix button.vk-stempel:disabled').length,
          span44: [...document.querySelectorAll('.tn-matrix span.vk-stempel')].map((e) => Math.round(e.getBoundingClientRect().height)) })"""))
        assert z["leer"] == 7 and z["knopf"] == 2 and z["aus"] == 0, z
        assert set(z["span44"]) == {44}, z            # die Zeile bleibt so hoch wie mit Knopf (keine Verschiebung)
        assert not leere_knoepfe(s), "Knopf ohne Namen"
        # Häkchen setzen: Aus dem span wird der Knopf mit Stempel.
        sel = f'.tn-matrix input[data-vk][data-tid="{tids[1]}"][data-vid="{vids[2]}"]'
        assert s.klick(sel) is None
        assert s.warte(f"!!document.querySelector('.tn-matrix button.vk-stempel[data-tid=\"{tids[1]}\"][data-vid=\"{vids[2]}\"][aria-label^=\"Verlauf: erfüllt\"]')", 10)
        assert s.js("document.querySelectorAll('.tn-matrix span.vk-stempel').length") == 6
        # Druckansicht: h1, dann h2 je Person – so groß wie die h3 im Reiter.
        s.oeffnen(f"/riegenkarten/{lid}/druck", warten=0.5)
        assert s.warte("!!document.querySelector('.tn-gruppe')", 10)
        d = json.loads(s.js("""JSON.stringify({ folge: [...document.querySelectorAll('#pruef h1, #pruef h2, #pruef h3')].map((h) => h.tagName),
          groesse: getComputedStyle(document.querySelector('.tn-gruppe h2')).fontSize })"""))
        assert d["folge"][0] == "H1" and "H3" not in d["folge"] and d["folge"].count("H2") >= 1, d
        s.oeffnen(f"/riegenkarten/{lid}#maengel", warten=0.5)
        assert s.warte("!!document.querySelector('.tn-gruppe h3')", 10)
        assert s.js("getComputedStyle(document.querySelector('.tn-gruppe h3')).fontSize") == d["groesse"], d
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("Semantik (Stempel, Druck) bestanden.")


UEBERLAUF = """JSON.stringify((() => { const W = document.documentElement.clientWidth, zu = [];
  for (const el of document.querySelectorAll('#pruef *')) {
    // Tabellen rollen in ihrem Rahmen, die Reiter seit Plan Phase 5c (F12) als Wischzeile.
    if (!el.getClientRects().length || el.closest('.table-scroll, .c-tabs.reiter')) continue;
    const r = el.getBoundingClientRect();
    if (r.right > W + 0.5) zu.push(`${el.tagName}.${el.className} +${Math.round(r.right - W)}`);
  }
  return { mehr: document.documentElement.scrollWidth - W, zu: zu.slice(0, 5),
           schrift: parseFloat(getComputedStyle(document.documentElement).fontSize) }; })())"""


def test_text_200(u, lid):
    from einfuehrung_browser import uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    for schrift in (32, 16):
        s = u.seite("redakteur", 390, 844, True, angebot=False)
        try:
            s.b.rufen("Page.setFontSizes", fontSizes={"standard": schrift, "fixed": schrift})
            for teil, ansichten in (("teilnehmer", [None]), ("bewertung", ["matrix", "leistung", "tn"]), ("maengel", [None])):
                s.oeffnen(f"/riegenkarten/{lid}#{teil}", warten=0.5)
                angebot_weg(s)
                assert s.warte("!!document.querySelector('#reiter-inhalt .abschnittskopf')", 10), teil
                # Der Seitenfuß ist app-weit und nicht Teil dieses Pakets (bei 32 px 1 px zu breit) – ausgeblendet.
                s.js("(() => { const st = document.createElement('style'); st.textContent = '.seitenfuss { display: none !important; }'; document.head.append(st); return true; })()")
                for a in ansichten:
                    if a:
                        ansicht(s, a)
                    m = json.loads(s.js(UEBERLAUF))
                    assert m["schrift"] >= schrift * 0.85, m
                    assert m["mehr"] <= 0 and not m["zu"], (schrift, teil, a, m)
        finally:
            s.schliessen()
    print("Text 200 % bestanden.")


# Kontrast mit eingerechneter Deckkraft: die nächste Gruppe mit opacity < 1 wird mit ihrem Hintergrund verrechnet.
KONTRAST = """(sel) => {
  const rgb = (s) => { const m = s.match(/[\\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1 }; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const mix = (o, a, b) => ({ r: o * a.r + (1 - o) * b.r, g: o * a.g + (1 - o) * b.g, b: o * a.b + (1 - o) * b.b });
  const bgVon = (el, bis) => { for (let e = el; e && e !== bis; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c.a > 0.5) return c; } return null; };
  const k = (el) => {
    let gruppe = null, o = 1;
    for (let e = el; e; e = e.parentElement) { const op = +getComputedStyle(e).opacity; if (op < 1) { o *= op; gruppe = gruppe || e; } }
    const G = gruppe ? bgVon(el, gruppe.parentElement) : null;
    const O = bgVon(gruppe ? gruppe.parentElement : el, null) || { r: 255, g: 255, b: 255 };
    const innen = G || O;
    let T = rgb(getComputedStyle(el).color); T = mix(T.a, T, innen);
    const t = gruppe ? mix(o, T, O) : T, b = gruppe ? mix(o, innen, O) : innen;
    const [l1, l2] = [lum(t), lum(b)].sort((x, y) => y - x);
    return (l1 + 0.05) / (l2 + 0.05);
  };
  const els = [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()));
  return els.length ? Math.min(...els.map(k)) : null; }"""


def test_kontrast(u, lid, tids):
    from einfuehrung_browser import uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('#bew-inhalt')", 10)
        ansicht(s, "matrix")
        k = s.js(f"({KONTRAST})('.bew-matrix .zelle.gesperrt, .bew-matrix .zelle.gesperrt *')")
        assert k is not None and k >= 4.5, ("eingefrorene Zelle", k)
        ansicht(s, "tn")
        for tid, gesetzt in ((tids[0], None), (tids[2], "bestanden")):
            s.waehlen("#bew-sel-tn", str(tid))
            assert s.warte(f"!!document.querySelector('.erg-knopf[data-tid=\"{tid}\"]')", 5), tid
            k = s.js(f"({KONTRAST})('.erg-knopf, .erg-knopf *')")
            assert k is not None and k >= 4.5, ("Ergebnisknopf", tid, k)
            knoepfe = json.loads(s.js("""JSON.stringify([...document.querySelectorAll('.erg-knopf')].map((b) => ({ erg: b.dataset.erg,
              gedrueckt: b.getAttribute('aria-pressed'), zeichen: b.querySelector('.sym').textContent, fett: +getComputedStyle(b).fontWeight,
              deck: getComputedStyle(b).opacity, filter: getComputedStyle(b).filter })))"""))
            for b in knoepfe:
                an = b["erg"] == gesetzt
                assert b["deck"] == "1" and b["filter"] == "none", b
                assert b["gedrueckt"] == ("true" if an else "false") and b["zeichen"] == ("✓" if b["erg"] == "bestanden" else "✗"), b
                assert (b["fett"] >= 700) if an else (b["fett"] <= 400), b
            if gesetzt:
                k = s.js(f"({KONTRAST})('.komm-zelle.gesperrt, .komm-zelle.gesperrt *')")
                assert k is not None and k >= 4.5, ("eingefrorener Kommentar", k)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Telefon: Karten eingefrorener Personen und die Liste „je Leistung“.
    s = u.seite("redakteur", 390, 844, True, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('.tn-karte.gesperrt .vk-text')", 10)
        k = s.js(f"({KONTRAST})('.tn-karte.gesperrt .vk-zeile *')")
        assert k is not None and k >= 4.5, ("eingefrorene Karte", k)
        s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
        ansicht(s, "leistung")
        k = s.js(f"({KONTRAST})('.zelle-zeile.gesperrt .zelle, .zelle-zeile.gesperrt .zelle *')")
        assert k is not None and k >= 4.5, ("je Leistung eingefroren", k)
    finally:
        s.schliessen()
    print("Kontrast bestanden.")


ANKER = """JSON.stringify({ fokus: document.activeElement && (document.activeElement.id || document.activeElement.className),
  ansage: document.getElementById('panel-ansage').textContent, offen: document.getElementById('panel').classList.contains('open'),
  live: document.getElementById('panel').getAttribute('aria-live'),
  liveDrin: [...document.querySelectorAll('#panel [aria-live]')].filter((e) => e.getAttribute('aria-live') !== 'off').map((e) => e.id) })"""


def test_ankerplaetze(u):
    from einfuehrung_browser import uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    s = u.seite("redakteur", 1280, 900, False, angebot=False)

    def zustand():
        return json.loads(s.js(ANKER))

    try:
        s.oeffnen("/ankerplaetze", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('.leaflet-marker-icon.thumb-marker')", 10)
        z = zustand()
        assert z["live"] is None and not z["liveDrin"] and z["ansage"] == "" and not z["offen"], z
        # „Alben“ mit der Tastatur: Liste auf, kurzer Satz, Fokus auf der Überschrift.
        s.js("(() => { const k = document.getElementById('btn-albums'); k.focus(); k.click(); return true; })()")
        assert s.warte("document.getElementById('panel-ansage').textContent === 'Liste der Alben'", 5), zustand()
        assert s.warte("document.activeElement === document.getElementById('panel-title')", 5), zustand()
        assert s.warte("document.querySelectorAll('#al-liste .album-wahl').length === 2", 5)
        z = zustand()
        assert z["live"] is None and z["liveDrin"] == [], z        # nur #al-zahl (role=status) zählt beim Suchen
        # Ein Album aus der Liste – mit der Maus, erst wenn die Leiste ganz hereingeglitten ist (transform .2s): Sonst
        # landet der Klick, während sie noch gleitet, neben dem Eintrag (CI 06.12.2026).
        assert s.warte("new DOMMatrix(getComputedStyle(document.getElementById('panel')).transform).m41 === 0", 5)
        befund = s.klick("#al-liste .album-wahl")
        assert befund is None, befund
        assert s.warte("/^Album „Platzhalter-Album \\d“ geöffnet$/.test(document.getElementById('panel-ansage').textContent)", 5), zustand()
        assert s.warte("document.activeElement === document.getElementById('panel-title')", 5), zustand()
        # Schließen: zurück auf „Alben“ (von dort kam die Leiste), der Satz ist weg.
        s.js("(() => { const k = document.getElementById('panel-close'); k.focus(); k.click(); return true; })()")
        assert s.warte("!document.getElementById('panel').classList.contains('open')", 5)
        z = zustand()
        assert z["fokus"] == "btn-albums" and z["ansage"] == "", z
        # Vom Marker aus: Album mit Großansicht; nach der Großansicht steht der Fokus in der Leiste, beim Schließen am Marker.
        s.js("(() => { const m = document.querySelector('.leaflet-marker-icon.thumb-marker'); m.focus(); m.click(); return true; })()")
        assert s.warte("!!document.querySelector('#lightbox[open]')", 5)
        # Der Satz kommt 60 ms nach dem Öffnen (map.js, ansageTakt) – darauf warten statt sofort lesen (CI 07.12.2026).
        assert s.warte("document.getElementById('panel-ansage').textContent === 'Album „Platzhalter-Album 1“ geöffnet'", 5), zustand()
        # Nach der Großansicht zeichnet die Leiste das Album neu (Abruf) – erst danach schließen.
        s.js("document.querySelector('#panel .photo-grid').dataset.alt = '1'; true")
        s.taste()
        assert s.warte("!document.querySelector('#lightbox[open]')", 5)
        assert s.warte("!!document.querySelector('#panel .photo-grid') && !document.querySelector('#panel .photo-grid[data-alt]')", 5)
        assert s.warte("document.getElementById('panel').contains(document.activeElement)", 5), zustand()
        s.js("(() => { const k = document.getElementById('panel-close'); k.focus(); k.click(); return true; })()")
        assert s.warte("document.activeElement && document.activeElement.classList.contains('thumb-marker')", 5), zustand()
        # Suchen: Die Liste geht auf, der Fokus bleibt im Feld.
        assert s.tippen("#alben-suche", "Platzhalter") is None
        assert s.warte("document.getElementById('panel').classList.contains('open') && document.getElementById('panel-ansage').textContent === 'Liste der Alben'", 5), zustand()
        assert s.js("document.activeElement.id") == "alben-suche"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("Ankerplätze bestanden.")


if __name__ == "__main__":
    test_statisch()
    from einfuehrung_browser import Umgebung
    with Umgebung() as u:
        lid, tids, vids = daten(u)
        test_profilbild_am_finger(u, lid, tids)
        test_semantik(u, lid, tids, vids)
        test_text_200(u, lid)
        test_kontrast(u, lid, tids)
        test_ankerplaetze(u)
