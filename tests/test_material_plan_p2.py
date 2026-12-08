"""Maßnahmenplan Phase 2 nach Critique und Audit vom 04.12.2026, Paket D – Materialablage und Ankerplätze:
python tests/test_material_plan_p2.py  oder  pytest tests/test_material_plan_p2.py

F5  Übersicht: nach den Statuskacheln (und den laufenden Prüfdurchgängen) „Als Nächstes zu prüfen“, danach „Fälligkeiten
    je Ordner“; Kacheln nur für Status mit Artikeln, die Nullen als eine ruhige Zeile „0 Artikel: …“ ohne Links.
F6  Ein Sortierknopf je Spaltenkopf: In der engen Tabelle (601–820 px Inhaltsbreite) stehen die Köpfe zusammengelegter
    Spalten als Text; nach ihnen sortiert „Sortieren nach“ über der Tabelle (dort ohne „alle auswählen“).
F7  Leerzustand „Gerade läuft kein Prüfdurchgang.“ mit „Prüfdurchgang anlegen“ (grau umrandet) – nur für Konten, die
    einen Durchgang anlegen dürfen; derselbe Dialog wie im Menü „Prüfdurchgänge“.
F3  Ordnerleiste zwischen 1024 und 1199 px 260 px breit (vorher 240); lange Namen brechen um, auch am Finger kein „…“.
F11 Ankerplätze: Jeder Filter-Chip nennt die Zahl der Alben, die er auf der Karte zeigt (vorlesbar „Seiltechnik,
    1 Album“), aria-pressed am gewählten; eine Suche zieht die Zahlen nach.

1. Statisch: Quelltext und CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung, 1280 Maus, 1100 Maus und
Touch, 760 Maus, 360 Touch): Reihenfolge, Nullzeile, Sortierknöpfe, Leerzustand je Recht, Leistenbreite, Chip-Zahlen,
kein waagerechter Bildlauf, keine Konsolenfehler. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "/api/material"
H = {"X-Requested-With": "XMLHttpRequest"}


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def funktion(js, kopf):
    """Der Rumpf einer Funktion von ihrem Kopf bis zur nächsten Funktion auf derselben Ebene."""
    anfang = js.index(kopf)
    ende = js.find("\n  function ", anfang + len(kopf))
    return js[anfang:ende if ende > 0 else None]


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    karte, app_css = lies("app/static/js/map.js"), lies("app/static/css/app.css")
    # F5: Reihenfolge im Dokument und eine Nullzeile statt Nullkacheln.
    ue = funktion(js, "async function dashboard()")
    folge = [ue.index(x) for x in ('<div class="mat-kacheln mat-statuskacheln"', '<p class="mat-nullzeile">', '<div id="mat-runden">',
                                   "<h2>Als Nächstes zu prüfen</h2>", "<h2>Fälligkeiten je Ordner")]
    assert folge == sorted(folge), folge
    assert '" null"' not in ue and "mat-kachel.null" not in css and 'data-n="${mitZahl.length + 1}"' in ue
    # Plan Phase 5d, F56: die Nullen als Satz („Nichts überfällig, neu, bald fällig oder gesperrt.“).
    assert "${nullen.length && d.bestand ? `<p class=\"mat-nullzeile\">${esc(nullSatz(nullen.map(([s]) => s)))}</p>`" in ue
    assert ".mat-nullzeile { margin: 8px 0 0; font-size: var(--fs-klein); color: var(--grau); }" in css
    assert ".mat-nebeneinander { display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);" in css
    # F6: Zusatzköpfe nur als Text; „Sortieren nach“ auch in der engen Tabelle.
    assert "const kopfZusatz = (titel, art) => `<span class=\"mat-${art}-zusatz mat-kopf-zusatz\">${esc(titel)}</span>`;" in js
    assert not re.search(r"kopfZusatz\([^)]*, s,", js)
    eng = css[css.index("@container mat-seite (min-width: 601px) and (max-width: 820px) {"):]
    eng = eng[:eng.index("\n}\n")]
    # Plan Phase 5d, F35: nur, solange die Auswahl etwas bietet, das kein Spaltenkopf sortiert.
    assert ".mat-kartenkopf:has(.mat-sortwahl:not([hidden])) { display: flex; margin: 6px 0 4px; }" in eng
    assert ".mat-kartenkopf .mat-alle-feld { display: none; }" in eng
    assert ".mat-kartenkopf:has(.mat-sortwahl:not([hidden])):has(+ table.mat-mit-kategorie) { display: flex;" in css
    # F7: Knopf im Leerzustand nur mit Recht, Anlegen-Markup, grau umrandet.
    rk = js[js.index("async function rundenKasten(ziel, mitLeer, vorab)"):js.index("const sammelPdf = ")]
    assert 'leer("Gerade läuft kein Prüfdurchgang.") + (DARF.verwalten || DARF.pruefen' in rk
    assert ('<button type="button" class="btn secondary" data-act="runde"><span class="k-text"><span class="k-plus" '
            'aria-hidden="true">+ </span>Prüfdurchgang<span class="k-anlegen"> anlegen</span></span></button>') in rk
    assert "runde: () => rundeDialog(DATEN.ordner || null)," in js
    # F3: 260 px zwischen 1024 und 1199 px, Namen ohne „…“.
    assert "@media (min-width: 1024px) and (max-width: 1199px) {\n  .mat-shell.mit-leiste { grid-template-columns: 260px minmax(0, 1fr); }" in css
    assert "grid-template-columns: 240px" not in css
    pfad = css[css.index(".mat-tree .row > .mat-pfadknoten { flex: 1 1 auto;"):]
    assert "white-space: normal; overflow-wrap: break-word;" in pfad[:pfad.index("}")] and "ellipsis" not in pfad[:pfad.index("}")]
    finger = css[css.index("/* Ordnerleiste am Finger bei tiefen Bäumen"):]
    assert "ellipsis" not in finger[:finger.index("\n}\n")]
    # F11: Zahlen an den Chips, vorlesbar, aria-pressed.
    assert "function chipZahlen(treffer)" in karte and "chipZahlen(treffer);" in karte
    assert '<span class="nur-vorlesen">,</span> <span class="chip-zahl">${n}</span><span class="nur-vorlesen"> ${n === 1 ? "Album" : "Alben"} auf der Karte</span>' in karte
    assert 'b.setAttribute("aria-pressed", "true");' in karte
    assert ".chip-zahl { font-weight: 400; font-variant-numeric: tabular-nums; }" in app_css
    print("Statisch bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

SICHTBAR = "const sicht = (e) => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';"


def da(s, ausdruck, sek=10):
    """Bis der Ausdruck wahr ist (Elemente kommen als {} zurück und zählten sonst als falsch)."""
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    """Das Angebot der Einführung (schwebende Karte) nimmt hier keinen Tipp weg."""
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def grundbestand(u):
    """Drei Artikel (neu, Eingangsprüfung) in der Übungsgliederung, ein Unterordner mit langem Namen."""
    from test_material import katalog_grund, neuer_artikel
    ids = katalog_grund(u.adm)
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter-Strömungsrettungsgruppe Nord", "kind": "standort", "parent_id": gid})
    assert r.status_code == 201, r.get_json()
    for n in range(3):
        neuer_artikel(u.adm, ids["hms"], gid, serial_no=f"PLATZHALTER-{n}")
    return gid


def uebersicht(u, breite, hoehe, touch):
    wo = f"{breite}×{hoehe}{' Touch' if touch else ''}"
    s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen("/materialablage", warten=0.3)
        assert da(s, "document.querySelector('.mat-statuskacheln')"), wo
        lage = s.js(f"""(() => {{ {SICHTBAR}
          const h2 = [...document.querySelectorAll('#mat-inhalt h2')].map((h) => h.firstChild.textContent.trim());
          const kacheln = [...document.querySelectorAll('.mat-statuskacheln .mat-kachel')].filter(sicht).map((k) => k.innerText.replace(/\\s+/g, ' '));
          const zeilen = [...document.querySelectorAll('.mat-statuszeilen > li')].filter(sicht).map((k) => k.innerText.replace(/\\s+/g, ' '));
          const null_ = document.querySelector('.mat-nullzeile');
          const runden = document.querySelector('#mat-runden'), naechste = [...document.querySelectorAll('#mat-inhalt h2')].find((h) => h.textContent.startsWith('Als Nächstes'));
          return {{ h2, kacheln, zeilen, nullSicht: sicht(null_), n: document.querySelector('.mat-statuskacheln').dataset.n, nullzeile: null_ && null_.textContent,
                   nullLinks: null_ ? null_.querySelectorAll('a').length : -1, alteNull: document.querySelectorAll('.mat-kachel.null').length,
                   rundenVorher: Boolean(runden.compareDocumentPosition(naechste) & Node.DOCUMENT_POSITION_FOLLOWING),
                   seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth }}; }})()""")
        assert lage["h2"].index("Als Nächstes zu prüfen") < lage["h2"].index("Fälligkeiten je Ordner"), (wo, lage)
        assert lage["rundenVorher"], (wo, lage)
        # Am Telefon (Plan Phase 5c, F4) statt der Kacheln die Liste: nur Werte über 0, der Bestand zuletzt, ohne Nullzeile.
        if breite <= 400:
            assert lage["kacheln"] == [] and lage["zeilen"] == ["3 neu (Eingangs­prüfung)", "3 Artikel im Bestand"], (wo, lage)
            assert not lage["nullSicht"] and lage["n"] == "2", (wo, lage)
        else:
            # Seit Phase 6 (Neubewertung 07.12.2026, F17) der Bestand auch hier zuletzt – eine Reihenfolge in jeder Breite.
            assert lage["kacheln"] == ["3 neu (Eingangs­prüfung)", "3 Artikel im Bestand"] and lage["n"] == "2", (wo, lage)
            assert lage["nullSicht"] and not lage["zeilen"], (wo, lage)
        # Plan Phase 5d, F56: ein Satz statt „0 Artikel: …“.
        assert lage["nullzeile"] == "Nichts überfällig, gesperrt, am Ende der Lebensdauer, bald fällig oder einsatzbereit.", (wo, lage)
        assert lage["nullLinks"] == 0 and lage["alteNull"] == 0, (wo, lage)
        assert lage["seitlich"] <= 0, (wo, lage)
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def pruefungen_eng(u, breite, hoehe, touch, schmal):
    """Prüfungen: je sichtbarem Spaltenkopf höchstens ein Sortierknopf; in der engen Tabelle „Sortieren nach“ sichtbar
    (ohne „alle auswählen“) und wirksam, in der vollen nicht."""
    wo = f"{breite}×{hoehe}{' Touch' if touch else ''}"
    s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.3)
        assert da(s, "document.querySelector('#pr-liste table.mat-artikel')"), wo
        mess = f"""(() => {{ {SICHTBAR}
          const t = document.querySelector('#pr-liste table.mat-artikel');
          const koepfe = [...t.querySelectorAll('thead th')].filter(sicht).map((th) => [th.innerText.replace(/\\s+/g, ' ').trim(),
            [...th.querySelectorAll('.mat-sort')].filter(sicht).length]);
          const sw = document.querySelector('.mat-sortwahl'), alle = document.querySelector('.mat-kartenkopf .mat-alle-feld');
          return {{ koepfe, sortwahl: Boolean(sw && sicht(sw)), alle: Boolean(alle && sicht(alle)), wert: sw ? sw.querySelector('select').value : null,
                   inhalt: document.querySelector('#mat-inhalt').getBoundingClientRect().width,
                   seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth }}; }})()"""
        m = s.js(mess)
        assert all(n <= 1 for _, n in m["koepfe"]), (wo, m)
        assert m["seitlich"] <= 0, (wo, m)
        if schmal:
            # Seit Phase 6 (Neubewertung 07.12.2026, F1) ist die Liste mit Spalte „Ablage“ bis 1099 px Inhaltsbreite eng.
            assert 600 < m["inhalt"] <= 1099, (wo, m)
            assert any(t.startswith("Inventar-Nr.") and "Seriennummer" in t and n == 1 for t, n in m["koepfe"]), (wo, m)
            assert any(t.startswith("Status") and "Nächste Prüfung" in t and n == 1 for t, n in m["koepfe"]), (wo, m)
            assert m["sortwahl"] and not m["alle"], (wo, m)
            # Nach der zusammengelegten Spalte sortieren: über „Sortieren nach“.
            assert s.waehlen("#mat-sortwahl", "faellig") is None
            assert da(s, "document.querySelector('#mat-sortwahl') && document.querySelector('#mat-sortwahl').value === 'faellig'"
                           " && document.querySelector('th[aria-sort=\"ascending\"] [data-feld=\"faellig\"]')"), wo
            m = s.js(mess)
            assert m["sortwahl"] and all(n <= 1 for _, n in m["koepfe"]), (wo, m)
        else:
            assert m["inhalt"] > 1099 and not m["sortwahl"], (wo, m)
            assert sum(n for _, n in m["koepfe"]) == 7 and all(n == 1 for t, n in m["koepfe"] if t != "Ablage"), (wo, m)
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def leerzustand(u, rolle, knopf, breite=1280, hoehe=900, touch=False):
    wo = f"{rolle} {breite}×{hoehe}{' Touch' if touch else ''}"
    s = u.seite(rolle, breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.3)
        assert da(s, "document.querySelector('#pr-runden .leerzustand')"), wo
        assert s.js("document.querySelector('#pr-runden .leerzustand').textContent") == "Gerade läuft kein Prüfdurchgang."
        b = s.js("""(() => { const b = document.querySelector('#pr-runden [data-act="runde"]'); if (!b) return null;
          const r = b.getBoundingClientRect();
          return { klasse: b.className, text: b.textContent, hoehe: r.height, sichtbar: b.getClientRects().length > 0,
                   rot: document.querySelectorAll('#mat-inhalt .btn:not(.secondary):not(.danger)').length }; })()""")
        if not knopf:
            assert b is None, (wo, b)
        else:
            assert b and b["klasse"] == "btn secondary" and b["text"] == "+ Prüfdurchgang anlegen" and b["sichtbar"], (wo, b)
            assert b["rot"] == 0, (wo, b)                      # kein zweiter roter Knopf auf der Seite
            if touch:
                assert b["hoehe"] >= 44, (wo, b)
            ohne_angebot(s)
            assert s.klick('#pr-runden [data-act="runde"]') is None, wo
            assert da(s, "document.querySelector('dialog[open] h2') && document.querySelector('dialog[open] h2').textContent"
                           " === 'Prüfdurchgang anlegen'"), wo
            s.taste()
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def leiste(u, breite, hoehe, touch, soll):
    wo = f"{breite}×{hoehe}{' Touch' if touch else ''}"
    s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen("/materialablage", warten=0.3)
        assert da(s, "document.querySelector('#mat-side .mat-tree a')"), wo
        # Den Baum aufklappen, bis der Unterordner mit dem langen Namen zu sehen ist.
        for _ in range(4):
            s.js("""document.querySelectorAll('#mat-side .mat-tree [aria-expanded="false"]').forEach((b) => b.click()); true""")
            if da(s, "[...document.querySelectorAll('#mat-side .mat-tree a')].some((a) => a.textContent.includes('Strömungsrettungsgruppe Nord') && a.getClientRects().length)", 2):
                break
        m = s.js("""(() => { const a = [...document.querySelectorAll('#mat-side .mat-tree a')].find((x) => x.textContent.includes('Strömungsrettungsgruppe Nord'));
          const c = getComputedStyle(a);
          return { breite: document.querySelector('#mat-side').getBoundingClientRect().width, abgeschnitten: a.scrollWidth > a.clientWidth + 1,
                   ueberlauf: c.textOverflow, umbruch: c.whiteSpace,
                   seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })()""")
        assert round(m["breite"]) == soll, (wo, m)
        assert not m["abgeschnitten"] and m["ueberlauf"] != "ellipsis" and m["umbruch"] == "normal", (wo, m)
        assert m["seitlich"] <= 0, (wo, m)
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def alben(u):
    """Als Redakteur: zwei Alben „Seiltechnik“ (eins mit zwei Bildern mit Position), eins „Gewässer“ mit Position, eins
    „Gewässer“ ohne Position (zählt nicht – es steht nicht auf der Karte)."""
    from test_material import jpeg
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")

    def album(titel, art, orte):
        r = c.post("/api/albums", json={"title": titel, "category": art})
        assert r.status_code == 201, r.get_json()
        aid = r.json["album"]["id"]
        for lat, lon in orte:
            r = c.post(f"/api/albums/{aid}/photos", data={"files": [(jpeg(), "platzhalter.jpg")]}, headers=H,
                       content_type="multipart/form-data")
            assert r.status_code == 201, r.get_json()
            pid = r.json["photos"][0]["id"]
            if lat is not None:
                assert c.put(f"/api/photos/{pid}", json={"lat": lat, "lon": lon}).status_code == 200
    album("Platzhalter-Wehr Nord", "seil", [(50.70, 7.10), (50.701, 7.101)])
    album("Platzhalter-Steg Süd", "seil", [(50.72, 7.12)])
    album("Platzhalter-Kiesbank", "wasser", [(50.74, 7.14)])
    album("Platzhalter-Ohne Ort", "wasser", [(None, None)])


def chips(u, breite, hoehe, touch):
    wo = f"{breite}×{hoehe}{' Touch' if touch else ''}"
    s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
    lesen = """[...document.querySelectorAll('.map-tools .chip')].map((c) => [c.textContent.replace(/\\s+/g, ' ').trim(),
      c.querySelector('.chip-zahl') && c.querySelector('.chip-zahl').innerText, c.getAttribute('aria-pressed'),
      Math.round(c.getBoundingClientRect().height)])"""
    try:
        s.oeffnen("/ankerplaetze", warten=0.3)
        assert da(s, "document.querySelector('.map-tools .chip .chip-zahl')"), wo
        z = s.js(lesen)
        # Seit Plan Phase 5d (F7): vier Filter, „Übungsgewässer“ wie die Marke, vorgelesen „… auf der Karte“.
        assert [x[:3] for x in z] == [["Alle, 3 Alben auf der Karte", "3", "true"], ["Seiltechnik, 2 Alben auf der Karte", "2", "false"],
                                      ["Übungsgewässer, 1 Album auf der Karte", "1", "false"],
                                      ["Sonstiges, 0 Alben auf der Karte", "0", "false"]], (wo, z)
        if touch:
            assert all(x[3] >= 44 for x in z), (wo, z)
        ohne_angebot(s)
        assert s.klick('.map-tools .chip[data-cat="wasser"]') is None, wo
        assert da(s, "document.querySelector('.chip[data-cat=\"wasser\"]').getAttribute('aria-pressed') === 'true'"), wo
        z = s.js(lesen)
        assert [x[2] for x in z] == ["false", "false", "true", "false"] and z[2][1] == "1", (wo, z)
        # Eine Suche zieht die Zahlen nach (je Art, unabhängig vom gewählten Filter).
        assert s.tippen("#alben-suche", "Wehr") is None
        s.js("document.querySelector('#alben-suche').dispatchEvent(new Event('input', { bubbles: true })); true")
        assert da(s, "document.querySelector('.chip[data-cat=\"\"] .chip-zahl').innerText === '1'"), (wo, s.js(lesen))
        z = s.js(lesen)
        assert [x[1] for x in z] == ["1", "1", "0", "0"] and z[2][0] == "Übungsgewässer, 0 Alben auf der Karte", (wo, z)
        assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), wo
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        gid = grundbestand(u)
        for breite, hoehe, touch in ((1280, 900, False), (360, 780, True)):
            uebersicht(u, breite, hoehe, touch)
        print("F5 Übersicht bestanden.")
        pruefungen_eng(u, 1920, 1080, False, schmal=False)
        pruefungen_eng(u, 1280, 900, False, schmal=True)        # 945 px neben der Ordnerleiste (Phase 6, F1)
        pruefungen_eng(u, 1100, 800, False, schmal=True)
        pruefungen_eng(u, 760, 900, True, schmal=True)
        print("F6 Sortierknöpfe bestanden.")
        leerzustand(u, "materialwart", True)
        leerzustand(u, "materialwart", True, 360, 780, True)
        leerzustand(u, "mitglied", False)
        print("F7 Leerzustand bestanden.")
        leiste(u, 1100, 800, False, 260)
        leiste(u, 1100, 800, True, 260)
        leiste(u, 1024, 768, True, 260)
        leiste(u, 1280, 900, False, 280)
        print("F3 Ordnerleiste bestanden.")
        # Mit laufendem Durchgang steht er auf der Übersicht zwischen Kacheln und „Als Nächstes zu prüfen“.
        r = u.adm.post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang"})
        assert r.status_code == 201, r.get_json()
        s = u.seite("materialwart", 1280, 900, False, angebot=False)
        try:
            s.oeffnen("/materialablage", warten=0.3)
            assert da(s, "document.querySelector('#mat-runden .mat-runden')")
            h2 = s.js("[...document.querySelectorAll('#mat-inhalt h2')].map((h) => h.firstChild.textContent.trim())")
            assert h2.index("Laufende Prüfdurchgänge") < h2.index("Als Nächstes zu prüfen") < h2.index("Fälligkeiten je Ordner"), h2
            s.oeffnen("/materialablage/pruefungen", warten=0.3)
            assert da(s, "document.querySelector('#pr-runden .mat-runden')")
            assert not s.js("document.querySelector('#pr-runden [data-act=\"runde\"]')")
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()
        print("F5/F7 mit laufendem Durchgang bestanden.")
        alben(u)
        chips(u, 1280, 900, False)
        chips(u, 360, 740, True)
        print("F11 Chip-Zahlen bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
