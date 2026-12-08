"""Audit vom 07.12.2026, Paket „material“:  python tests/test_audit0712_material.py  oder  pytest tests/test_audit0712_material.py

A15       Lange Seriennummern (über 16 Zeichen, bis zu 80) brechen um – an ihren Trennstellen und, wo keine ist, an jeder
          Stelle; kurze bleiben in einer Zeile (F40). Die Ordnertabelle ragt bei 1280 und 1440 px nicht mehr über die Seite,
          auch mit mehreren langen Nummern und mit der Spalte „Prüfen“; dieselbe Regel an allen Stellen mit .mat-nr
          (Ordner, enge Tabelle, Karten, Artikelseite, Meine PSA) und im Dialog „Artikel aufnehmen“ des Prüfdurchgangs.
A4 Rest   Brotkrumen mit der Maus mindestens 24 px hoch: Ordnerpfad der Materialablage (Polster mit negativem Rand, die
          Seite steht, wie sie stand) und Pfadzeile der Strömipedia (min-height); am Finger unverändert 44 px. Die Häkchen
          der Mehrfachauswahl und der Rundknopf haben ihre 24-px-Fläche seit Plan Phase 3/4 (test_plan_p4_material,
          test_plan_p3_ziele) – hier nur noch einmal über elementFromPoint nachgemessen.

1. Statisch: Quelltext und CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung) bei 1280 × 900 und
1440 × 900 Maus, 560 × 800 Maus, 768 × 1024 Touch und 360 × 740 Touch; keine Konsolenfehler, kein waagerechter Bildlauf.
Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "/api/material"
# Seriennummern der Probe: 23 Ziffern ohne Trennstelle (wie im Audit), 80 Zeichen (Höchstlänge), lang mit Bindestrichen,
# 24 breite Buchstaben, dazu kurze – 14 Zeichen und genau an der Grenze (16) –, beide mit Bindestrich.
LANG_23 = "00000000000000000000023"
LANG_80 = "PLATZHALTER" + "9" * 69
LANG_STRICH = "PLATZHALTER-NR-LANG-0001-A"
LANG_BREIT = "WMWMWMWMWMWMWMWMWMWMWM24"
KURZ_14 = "PLATZH-NR-0014"
KURZ_16 = "PLATZHALTER-0016"
NUMMERN = (LANG_23, LANG_80, LANG_STRICH, LANG_BREIT, KURZ_14, KURZ_16)


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def maus_bloecke(css):
    """Alles, was in @media not (pointer: coarse) steht (einzeilig oder als Block)."""
    out, i = [], 0
    marke = "@media not (pointer: coarse) {"
    while (i := css.find(marke, i)) >= 0:
        tiefe, j = 1, i + len(marke)
        while tiefe and j < len(css):
            tiefe += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        out.append(css[i:j])
        i = j
    return "\n".join(out)


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    js, css, app_css = lies("app/material/static/material.js"), lies("app/material/static/material.css"), lies("app/static/css/app.css")
    # A15: eine Grenze, eine Funktion; kurze Nummern ohne Umbruch, lange dürfen überall umbrechen.
    assert "const NR_KURZ = 16;" in js
    assert 'const nrHtml = (nr) => `<span class="mat-nr${String(nr || "").length > NR_KURZ ? " mat-nr-lang" : ""}">${esc(nr)}</span>`;' in js
    assert ".mat-nr { white-space: nowrap; }" in css
    assert ".mat-nr.mat-nr-lang { white-space: normal; overflow-wrap: anywhere; }" in css
    # Alle Stellen der Oberfläche gehen über nrHtml – auch der Dialog „Artikel aufnehmen“ (vorher „SN …“ ganz ohne Umbruch).
    assert js.count("SN&nbsp;${nrHtml(a.serial_no)}") == 3 and 'mat-nowrap">SN' not in js
    assert js.count("nrHtml(") == 9
    # A4: Brotkrumen nur mit der Maus gepolstert; die Regeln für den Finger stehen, wie sie standen.
    assert ".mat-pfad a { padding: 5px 4px; margin: -5px -4px; }" in maus_bloecke(css)
    assert ".krumen a.krume { min-height: 24px; min-width: 24px; }" in maus_bloecke(app_css)
    assert "  .mat-pfad a { display: inline-flex; align-items: center; justify-content: center; min-height: 44px; min-width: 44px; padding: 0 2px; }" in css
    assert "  .krumen a.krume { min-height: 44px; min-width: 44px; }" in app_css
    # Häkchen und Rundknopf: die Flächen aus Plan Phase 3/4 sind unverändert da.
    assert 'td.mat-wahlspalte .mat-wahl-feld::before, th.mat-wahlspalte .mat-wahl-feld::before { content: ""; position: absolute;' in maus_bloecke(css)
    assert '.rundknopf::before { content: ""; position: absolute; inset: -2px; }' in maus_bloecke(app_css)


# --- 2. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); "
         "document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


# Jede sichtbare Nummer: Länge, lang?, Zeilen, ragt sie aus dem Fenster oder aus ihrer Zelle/ihrem Kasten?
NUMMERN_JS = r"""(() => { const de = document.documentElement;
  return [...document.querySelectorAll(%s)].filter((e) => e.getClientRects().length).map((e) => {
    const r = e.getBoundingClientRect(), k = (e.closest('td, .dlg-body, .mat-artikeltitel, .mat-psa-karte') || document.body).getBoundingClientRect();
    return { text: e.textContent, lang: e.classList.contains('mat-nr-lang'), zeilen: new Set([...e.getClientRects()].map((x) => Math.round(x.top))).size,
             raus: r.right > de.clientWidth + 0.5 || r.right > k.right + 0.5 }; }); })()"""


def nummern(s, sel="#mat-inhalt .mat-nr"):
    return s.js(NUMMERN_JS % json.dumps(sel))


def nummern_pruefen(liste, ort):
    """Lange Nummern tragen .mat-nr-lang, kurze nicht und stehen in einer Zeile; keine ragt hinaus."""
    assert liste, ort
    for n in liste:
        assert n["lang"] == (len(n["text"]) > 16), (ort, n)
        assert n["lang"] or n["zeilen"] == 1, (ort, n)
        assert not n["raus"], (ort, n)


def aufbauen(u):
    """Katalog mit Standard für „Gurte“; „Übung Gliederung“ mit „Platzhalter Lager“ und einem kurzen Gurt; ein offener
    Prüfdurchgang darüber; danach sechs weitere Gurte mit den Nummern der Probe (stehen so im Ordner, aber nicht im
    Durchgang – der Dialog „Artikel aufnehmen“ bietet sie an). Der Prüfer liest und prüft dort (Spalte „Prüfen“); die
    80-stellige Nummer ist dem Mitglied zugeordnet (Meine PSA). Dazu drei Seiten der Strömipedia untereinander."""
    from test_material import formular_neu, freigeben, katalog_grund, neuer_artikel
    ids = katalog_grund(u.adm)
    formular_neu(u.adm, {"kategorie_id": ids["gurte"]}, "Platzhalter-Formular Gurte", [{"text": "Platzhalter Band", "art": "yesno", "soll": "nein"}])
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter Lager", "kind": "standort", "parent_id": gid})
    assert r.status_code == 201, r.get_json()
    lager = r.json["ordner"]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, gid, u.ids["pruefer"], recht)
    neuer_artikel(u.adm, ids["gurt"], lager, serial_no="PLATZH-NR-0001", manufactured_on="2025-01")
    r = u.adm.post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang"})
    assert r.status_code == 201, r.get_json()
    artikel = {nr: neuer_artikel(u.adm, ids["gurt"], lager, serial_no=nr, manufactured_on="2025-01")["id"] for nr in NUMMERN}
    r = u.adm.put(f"{API}/artikel/{artikel[LANG_80]}/zuordnung", json={"user_id": u.ids["mitglied"]})
    assert r.status_code == 200, r.get_json()
    eltern, seiten = None, []
    for titel in ("Platzhalter Start", "Platzhalter Mitte", "Platzhalter Blatt"):
        r = u.adm.post("/api/wiki/pages", json={"title": titel, "parent_id": eltern, "content": "Platzhaltertext.\n"})
        assert r.status_code == 201, r.get_json()
        eltern = r.json["page"]["id"]
        seiten.append(r.json["page"]["slug"])
    return {"gid": gid, "lager": lager, "artikel": artikel, "seiten": seiten, **ids,
            "durchgang": u.sql("SELECT id FROM mat_round WHERE title = 'Platzhalter-Durchgang'")[0]["id"]}


def ordner_breit(u, ids):
    """A15: Ordnerseite bei 1280 und 1440 px (Maus), mit und ohne die Spalte „Prüfen“ – kein waagerechter Bildlauf, die
    Tabelle endet in ihrer Spalte; lange Nummern dürfen umbrechen, kurze stehen in einer Zeile."""
    for rolle in ("matverwaltung", "pruefer"):
        for breite in (1280, 1440):
            s = u.seite(rolle, breite, 900, False, angebot=False)
            try:
                for fid in (ids["lager"], ids["gid"]):
                    s.oeffnen(f"/materialablage/ordner/{fid}", warten=0.5)
                    assert da(s, "document.querySelector('#mat-inhalt table.mat-artikel .mat-nr')"), (rolle, breite, fid)
                    ohne_angebot(s)
                    ort = (rolle, breite, fid)
                    liste = nummern(s, "#mat-inhalt td[data-l='Seriennummer'] .mat-nr")
                    assert sorted(n["text"] for n in liste) == sorted(NUMMERN + ("PLATZH-NR-0001",)), (ort, liste)
                    nummern_pruefen(liste, ort)
                    assert next(n for n in liste if n["text"] == LANG_80)["zeilen"] >= 2, (ort, liste)
                    t = s.js("""(() => { const t = document.querySelector('#mat-inhalt table.mat-artikel').getBoundingClientRect();
                      return [Math.round(t.right), Math.round(document.querySelector('#mat-inhalt').getBoundingClientRect().right)]; })()""")
                    assert t[0] <= t[1] + 1, (ort, t)
                    assert not waagerecht(s), ort
                    # Die Regel selbst: lang = normaler Umbruch an jeder Stelle, kurz = ohne Umbruch.
                    stil = s.js("""(() => { const st = (sel) => { const c = getComputedStyle(document.querySelector(sel)); return [c.whiteSpaceCollapse + '/' + c.textWrapMode, c.overflowWrap]; };
                      return { lang: st('#mat-inhalt .mat-nr.mat-nr-lang'), kurz: st('#mat-inhalt .mat-nr:not(.mat-nr-lang)') }; })()""")
                    assert stil["lang"] == ["collapse/wrap", "anywhere"] and stil["kurz"][0] == "collapse/nowrap", (ort, stil)
                s.sammeln()
                assert not s.fehler, s.fehler
            finally:
                s.schliessen()


def ordner_schmal(u, ids):
    """A15 an den übrigen Gestalten der Liste: enge Tabelle (768 Touch, „SN …“ unter der Inventarnummer) und Karten (360
    Touch) – kein Bildlauf, kurze Nummern in einer Zeile."""
    for breite, hoehe in ((768, 1024), (360, 740)):
        s = u.seite("matverwaltung", breite, hoehe, True, angebot=False)
        try:
            s.oeffnen(f"/materialablage/ordner/{ids['lager']}", warten=0.5)
            assert da(s, "document.querySelector('#mat-inhalt table.mat-artikel .mat-nr')"), breite
            ohne_angebot(s)
            liste = nummern(s)
            assert {n["text"] for n in liste} == set(NUMMERN + ("PLATZH-NR-0001",)), (breite, liste)
            nummern_pruefen(liste, breite)
            assert not waagerecht(s), breite
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


def artikel_psa_dialog(u, ids):
    """A15: Artikelseite der 80-stelligen Nummer (360 Touch, 1280 Maus), Meine PSA des Mitglieds (360 Touch) und der Dialog
    „Artikel aufnehmen“ im Prüfdurchgang (360 Touch, 1280 Maus) – nichts ragt hinaus, der Dialog rollt nicht seitlich."""
    for breite, hoehe, touch in ((360, 740, True), (1280, 900, False)):
        s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/materialablage/artikel/{ids['artikel'][LANG_80]}", warten=0.5)
            assert da(s, "document.querySelector('.mat-artikeltitel .mat-nr')"), breite
            ohne_angebot(s)
            liste = nummern(s, ".mat-artikeltitel .mat-nr")
            # Am Telefon bricht die 80-stellige Nummer um; bei 1280 px hat sie in einer Zeile Platz.
            assert [n["text"] for n in liste] == [LANG_80] and (breite > 600 or liste[0]["zeilen"] >= 2), (breite, liste)
            nummern_pruefen(liste, ("artikel", breite))
            assert not waagerecht(s), breite
            # Prüfdurchgang: die sechs später angelegten Artikel stehen im Dialog.
            s.oeffnen(f"/materialablage/durchgang/{ids['durchgang']}", warten=0.5)
            assert da(s, "document.querySelector('#mat-inhalt [data-act=\"aufnehmen\"]')"), breite
            ohne_angebot(s)
            s.js("document.querySelector('#mat-inhalt [data-act=\"aufnehmen\"]').click(); true")
            assert da(s, "document.querySelectorAll('dialog[open] .mat-zw-zeile .mat-nr').length >= 6"), breite
            liste = nummern(s, "dialog[open] .mat-zw-zeile .mat-nr")
            assert {n["text"] for n in liste} == set(NUMMERN), (breite, liste)
            nummern_pruefen(liste, ("dialog", breite))
            k = s.js("(() => { const k = document.querySelector('dialog[open] .dlg-body'); return [k.scrollWidth, k.clientWidth]; })()")
            assert k[0] <= k[1] + 1, (breite, k)
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()
    s = u.seite("mitglied", 360, 740, True, angebot=False)
    try:
        s.oeffnen("/materialablage/meine-psa", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .mat-nr')")
        ohne_angebot(s)
        liste = nummern(s)
        assert [n["text"] for n in liste] == [LANG_80] and liste[0]["zeilen"] >= 2, liste
        nummern_pruefen(liste, "meine-psa")
        assert not waagerecht(s)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


# Brotkrumen: je Link Maße, Treffer 11,5 px über und unter der Mitte (elementFromPoint), Lage des Textes (Range) – dazu die
# Lage von Überschrift und Pfadzeile. OHNE schaltet die neuen Regeln ab: Damit steht die Seite, wie sie vorher stand.
KRUMEN = r"""((sel, fest) => { const r = (e) => { const b = e.getBoundingClientRect(); return [b.left, b.top + scrollY, b.width, b.height].map((v) => Math.round(v * 10) / 10); };
  const links = [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length);
  return { links: links.map((e) => { const b = e.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2;
      const g = document.createRange(); g.selectNodeContents(e);
      return { text: e.textContent.trim(), b: b.width, h: b.height, text_lage: r(g),
               trifft: [-11.5, 0, 11.5].every((dy) => { const t = document.elementFromPoint(x, y + dy); return Boolean(t && (t === e || e.contains(t))); }) }; }),
    fest: [...document.querySelectorAll(fest)].filter((e) => e.getClientRects().length).map(r) }; })(%s, %s)"""
OHNE = ".mat-pfad a { padding: 0 !important; margin: 0 !important; } .krumen a.krume { min-height: auto !important; min-width: auto !important; }"


def krumen_messen(s, sel, fest):
    """(mit, ohne): die Messung mit den neuen Regeln und – per eingefügtem Stil – ohne sie."""
    mit = s.js(KRUMEN % (json.dumps(sel), json.dumps(fest)))
    s.js(f"(() => {{ const st = document.createElement('style'); st.id = 'a4-ohne'; st.textContent = {json.dumps(OHNE)}; document.head.append(st); return true; }})()")
    ohne = s.js(KRUMEN % (json.dumps(sel), json.dumps(fest)))
    s.js("document.getElementById('a4-ohne').remove(); true")
    return mit, ohne


def brotkrumen_material(u, ids):
    """A4: Ordnerpfad mit der Maus – jeder Link mindestens 24 px hoch, ein Klick 11,5 px über oder unter der Mitte trifft
    ihn; Text, Überschrift und Knöpfe stehen wie ohne das Polster. Im schmalen Fenster (560 px, Maus) gilt dasselbe für
    „← Elternordner“; am Finger bleibt es bei 44 px."""
    aid = ids["artikel"][KURZ_14]
    fest = "#mat-inhalt h1, #mat-inhalt .mat-artikeltitel, #mat-inhalt .btn, #mat-inhalt table"
    for breite, pfad, erwartet in ((1280, f"/materialablage/ordner/{ids['lager']}", ["Bestand", "Übung Gliederung"]),
                                   (1280, f"/materialablage/artikel/{aid}", ["Übung Gliederung", "Platzhalter Lager"]),
                                   (560, f"/materialablage/artikel/{aid}", ["← Platzhalter Lager"])):
        s = u.seite("matverwaltung", breite, 900 if breite > 600 else 800, False, angebot=False)
        try:
            s.oeffnen(pfad, warten=0.5)
            assert da(s, "document.querySelector('#mat-inhalt .mat-pfad a') && document.querySelector('#mat-inhalt h1')"), pfad
            s.ruhe(1.0)
            ohne_angebot(s)
            mit, ohne = krumen_messen(s, "#mat-inhalt .mat-pfad a", fest)
            assert [k["text"] for k in mit["links"]] == erwartet, (breite, mit)
            assert all(k["h"] >= 24 and k["b"] >= 24 and k["trifft"] for k in mit["links"]), (breite, mit)
            assert all(k["h"] < 24 and not k["trifft"] for k in ohne["links"]), ("ohne das Polster wäre der Link schon 24 px hoch", ohne)
            assert mit["fest"] and mit["fest"] == ohne["fest"], (breite, mit["fest"], ohne["fest"])
            assert [k["text_lage"] for k in mit["links"]] == [k["text_lage"] for k in ohne["links"]], (breite, mit, ohne)
            assert not waagerecht(s), breite
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()
    s = u.seite("matverwaltung", 360, 740, True, angebot=False)
    try:
        s.oeffnen(f"/materialablage/artikel/{aid}", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .mat-pfad-zurueck a')")
        ohne_angebot(s)
        h = s.js("document.querySelector('#mat-inhalt .mat-pfad-zurueck a').getBoundingClientRect().height")
        assert h >= 44, h
    finally:
        s.schliessen()


def brotkrumen_wiki(u, ids):
    """A4: Pfadzeile der Strömipedia mit der Maus – jede verlinkte Krume mindestens 24 × 24 px und so zu treffen; die
    Pfadzeile ist so hoch wie ohne die Regel, der Text steht, wo er stand. Am Finger (Tablet) 44 px wie bisher."""
    blatt = ids["seiten"][2]
    for breite in (1280, 1440):
        s = u.seite("mitglied", breite, 900, False, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{blatt}", warten=0.5)
            assert da(s, "document.querySelector('.wiki-head .krumen a.krume')"), breite
            s.ruhe(1.0)
            mit, ohne = krumen_messen(s, ".wiki-head .krumen a.krume", ".wiki-head, .wiki-head .krume-text, .wiki-head .btn-row, h1")
            assert mit["links"] and mit["links"][0]["text"] == "Platzhalter Start", (breite, mit)
            assert all(k["h"] >= 24 and k["b"] >= 24 and k["trifft"] for k in mit["links"]), (breite, mit)
            assert all(k["h"] < 24 for k in ohne["links"]), ("ohne die Regel wäre die Krume schon 24 px hoch", ohne)
            assert mit["fest"] and mit["fest"] == ohne["fest"], (breite, mit["fest"], ohne["fest"])
            assert [k["text_lage"] for k in mit["links"]] == [k["text_lage"] for k in ohne["links"]], (breite, mit, ohne)
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()
    s = u.seite("mitglied", 1024, 768, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{blatt}", warten=0.5)
        assert da(s, "document.querySelector('.wiki-head .krumen a.krume')")
        g = s.js("[...document.querySelectorAll('.wiki-head .krumen a.krume')].filter((e) => e.getClientRects().length).map((e) => { const b = e.getBoundingClientRect(); return [b.width, b.height]; })")
        assert g and all(b >= 44 and h >= 44 for b, h in g), g
    finally:
        s.schliessen()


# Häkchen und Rundknopf: Trefffläche um die Mitte des Ziels (beim Häkchen das Label), gemessen über elementFromPoint – der
# Kasten bleibt 20 × 16 bzw. 22 × 22 px.
FLAECHE = r"""((sel) => [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length).map((e) => {
  e.scrollIntoView({ block: 'center' });
  const k = e.getBoundingClientRect(), x = k.left + k.width / 2, y = k.top + k.height / 2;
  return { kasten: [Math.round(k.width), Math.round(k.height)],
           trifft: [[0, 0], [-11.5, 0], [11.5, 0], [0, -11.5], [0, 11.5], [-11.5, -11.5], [11.5, 11.5]].every(([dx, dy]) => {
             const t = document.elementFromPoint(x + dx, y + dy); return Boolean(t && (t === e || e.contains(t))); }) }; }))(%s)"""


def haken_rundknopf(u, ids):
    """A4: Die Zeilen-Häkchen im Ordner (Label 20 × 16 px) und der Rundknopf (22 × 22 px) sind mit der Maus auf 24 × 24 px
    zu treffen – die Fläche liegt in ::before (Plan Phase 3/4), deshalb misst ein Audit über das Rechteck sie nicht."""
    s = u.seite("matverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/ordner/{ids['gid']}", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .mat-wahl-art')")
        ohne_angebot(s)
        h = s.js(FLAECHE % json.dumps("#mat-inhalt td.mat-wahlspalte .mat-wahl-feld, #mat-inhalt th.mat-wahlspalte .mat-wahl-feld"))
        assert len(h) >= 8 and all(x["trifft"] for x in h), h
        assert all(x["kasten"][0] < 24 and x["kasten"][1] < 24 for x in h), ("das Label ist jetzt selbst 24 px groß – Test und Bericht anpassen", h)
    finally:
        s.schliessen()
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{ids['seiten'][2]}", warten=0.5)
        assert da(s, "document.querySelector('.rundknopf')")
        s.ruhe(1.0)
        r = s.js(FLAECHE % json.dumps(".rundknopf"))
        assert r and all(x["trifft"] and x["kasten"] == [22, 22] for x in r), r
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        ids = aufbauen(u)
        ordner_breit(u, ids)
        print("A15 Ordnertabelle 1280/1440 bestanden.")
        ordner_schmal(u, ids)
        print("A15 enge Tabelle und Karten bestanden.")
        artikel_psa_dialog(u, ids)
        print("A15 Artikelseite, Meine PSA, Dialog bestanden.")
        brotkrumen_material(u, ids)
        print("A4 Ordnerpfad bestanden.")
        brotkrumen_wiki(u, ids)
        print("A4 Pfadzeile der Strömipedia bestanden.")
        haken_rundknopf(u, ids)
        print("A4 Häkchen und Rundknopf bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
