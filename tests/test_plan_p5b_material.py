"""Maßnahmenplan Phase 5b (Audit vom 04.12.2026), Paket „Materialablage und Leitstelle“:
python tests/test_plan_p5b_material.py  oder  pytest tests/test_plan_p5b_material.py

B3  Keine Layoutsprünge beim Laden (CLS ≤ 0,1): Raster und Leiste der Materialablage setzt die Route schon im HTML
    (routes.MIT_LEISTE, Klasse mit-leiste, Leiste sichtbar, im Katalog „Kategorien“) – der Baum lädt darin nach;
    „Wird geladen …“ hält eine Fensterhöhe frei (mat-laedt); die Übersicht lädt laufende Durchgänge und „Meine
    Freigaben“ zusammen mit /start, „Prüfungen“ zeigt Durchgänge, offene Prüfungen und Liste in einem Zug. Leitstelle:
    offene Kontoanfragen und die Kontenzahl stehen schon im HTML (oben, wie bisher), der Rahmen der Nutzerliste hält
    bis zum Laden eine Fensterhöhe frei.
B7  Frei stehende Links am Finger 44 px hoch (echte Höhe, keine überlappende Trefferfläche): Bestandsbaum, „Nr. …“ im
    Journal, Stammdaten-Werte, „Gilt für“, Herstellerdokumente, Produkt im Artikelkopf, „Alle n anzeigen →“, auf der
    Fehlerseite der Weg zurück.

1. Statisch: Quelltext, Vorlagen, CSS. 2. Server: HTML der Seiten je Rolle, Leitstelle mit offener Anfrage.
3. Browser (Chromium über tests/einfuehrung_browser.Umgebung): Layout-Instability-API auf Übersicht, Prüfungen, Bestand,
Ordner, Katalog, Artikel und Leitstelle (1280 × 900 Maus, 1024 × 768 Touch, 390 × 844 Touch mit vierfach gedrosselter CPU
und 150 ms Netzlatenz), Tippflächen am Finger (gemessen, mit elementFromPoint), kein waagerechter Bildlauf, keine
Konsolenfehler. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "/api/material"
CLS_GRENZE = 0.1


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    routen, seite = lies("app/material/routes.py"), lies("app/material/templates/material/seite.html")
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    # B3: Die Route entscheidet über die Leiste; das Skript fügt mit-leiste nicht mehr nachträglich hinzu.
    assert "def _mit_leiste(ansicht, darf):" in routen
    assert routen.count("mit_leiste=_mit_leiste(ansicht, d), leiste_katalog=ansicht in KATALOG_ANSICHTEN,") == 2
    assert '<div class="mat-shell{% if mit_leiste %} mit-leiste{% endif %}" id="mat-shell">' in seite
    assert "{% if not mit_leiste %} hidden{% endif %}>" in seite
    assert '<p class="help mat-laedt">Wird geladen …</p></div>' in seite
    assert 'classList.add("mit-leiste")' not in js and "leiste.hidden = false" not in js and "const MIT_LEISTE" not in js
    assert 'const leisteDa = () => Boolean(leiste) && !leiste.hidden && document.getElementById("mat-shell").classList.contains("mit-leiste");' in js
    # Übersicht: zweite Welle zusammen mit /start; „Prüfungen“: alles in einem Zug.
    dash = js[js.index("  async function dashboard() {"):js.index("const z = d.zaehlung;")]
    assert "await Promise.all([api(`${API}/start`)," in dash and "api(`${API}/durchgaenge?offen=1`)" in dash
    assert 'api(`${API}/freigaben/meine`).catch(() => null), baustein("MatFreigaben")]);' in dash
    assert 'rundenKasten($("#mat-runden"), false, runden);' in js and "if (f && el && freigaben) f.hinweis(el, freigaben);" in js
    assert "const liste = vorab || (await api(`${API}/durchgaenge?offen=1`)).durchgaenge;" in js
    assert "async function hinweis(el, vorab) {" in lies("app/material/static/freigaben.js")
    assert '<p class="help mat-laedt" id="pr-laedt">Wird geladen …</p>' in js and '<div id="pr-teile" hidden>' in js
    assert "if (teile) teile.hidden = false;" in js
    assert "#mat-inhalt .mat-laedt { min-height: 100vh; margin: 0; }" in css
    # B7: eine Regel für frei stehende Links, nur am Finger.
    regel = css[css.index("/* Plan Phase 5b (B7)"):]
    assert regel.startswith("/* Plan Phase 5b (B7)") and "@media (pointer: coarse) {" in regel
    assert "  #mat-inhalt .mat-baum li { padding: 0; }" in regel
    assert ("  #mat-inhalt :is(.mat-baum .mat-knoten-name, table.mat-diff td, dl.mat-daten > dd, ul.mat-doks > li, p.mat-alle,\n"
            "    p.mat-produktzeile) > a:not(.btn) { display: inline-flex; align-items: center; min-height: 44px; min-width: 44px; }") in regel
    # Seit dem Maßnahmenplan vom 08.12.2026 (Phase 3, F25) mit den gesperrten, wenn es welche gibt.
    assert '<p class="mat-alle"><a href="/materialablage/pruefungen${z.gesperrt ? `?status=${NAECHSTE}` : ""}">Alle ${d.faellig_gesamt} anzeigen →</a></p>' in js
    app_css = lies("app/static/css/app.css")
    assert "@media (pointer: coarse) { .fehler-weg > a { display: inline-flex; align-items: center; min-height: 44px; } }" in app_css
    assert '<p class="fehler-weg">{% if zurueck %}' in lies("app/templates/error.html")
    # Leitstelle: Anfragen und Kontenzahl im HTML, admin.js zeichnet sie gleich; Name auch vor dem Laden der Liste.
    admin = lies("app/templates/admin.html")
    assert '<section id="pending" class="section">{% if anfragen %}<h2>Offene Kontoanfragen <span class="badge">{{ anfragen|length }}</span></h2>' in admin
    assert '<div class="btn-row"><button class="btn secondary small" data-act="approve">Freigeben</button><button class="btn secondary small" data-act="reject">Ablehnen</button></div>' in admin
    assert '<p class="meta" id="u-zahl" role="status">{{ konten }} {{ "Konto" if konten == 1 else "Konten" }}</p>' in admin
    assert "main.leitstelle .nutzer-rahmen:has(> table > tbody:empty) { min-height: 100vh; }" in app_css
    a_js = lies("app/static/js/admin.js")
    assert 'const u = users.find((x) => x.id === id) || { name: b.closest(".request").querySelector("strong").textContent };' in a_js
    # Dasselbe Markup wie load() in admin.js (bis auf Jinja statt Template-Literal).
    assert '<div class="btn-row"><button class="btn secondary small" data-act="approve">Freigeben</button><button class="btn secondary small" data-act="reject">Ablehnen</button></div>' in a_js
    assert '<div class="c-quote" style="margin-top:6px">' in a_js and '<div class="c-quote" style="margin-top:6px">{{ u.reason }}</div>' in admin
    print("Statisch bestanden.")


def test_zeit_de():
    from app import _zeit_de
    assert _zeit_de("2026-11-01T10:00:00+00:00") == "01.11.2026, 11:00"
    assert _zeit_de("2026-07-01T10:00:00+00:00") == "01.07.2026, 12:00"
    assert _zeit_de("2026-07-01T10:00:00") == "01.07.2026, 12:00"
    assert _zeit_de("kaputt") == "kaputt" and _zeit_de(None) == ""
    print("Zeit der Kontoanfrage bestanden.")


# --- 2. Server ---------------------------------------------------------------------------------------------------------

def schale(html):
    """(mit-leiste?, Leiste sichtbar?, Beschriftung der Leiste) aus dem HTML einer Seite der Materialablage."""
    m = re.search(r'<div class="mat-shell( mit-leiste)?" id="mat-shell">', html)
    a = re.search(r'<aside class="mat-side" id="mat-side" aria-label="([^"]+)"( hidden)?>', html)
    return bool(m.group(1)), not a.group(2), a.group(1)


def aufbauen(u):
    from test_plan_p4_material import aufbauen as p4
    ids = p4(u)
    ids["artikel"] = u.sql("SELECT id FROM mat_item ORDER BY id LIMIT 1")[0]["id"]
    ids["formular"] = u.sql("SELECT id FROM mat_formular ORDER BY id LIMIT 1")[0]["id"]
    # „Gilt für“ mit Links: Standard für „Karabiner“, einem Produkt zugewiesen.
    from test_material_formular_pool import zuweisen
    r = zuweisen(u.adm, ids["formular"], kategorien=[ids["karabiner"]], produkte=[ids["HG-1"]])
    assert r.status_code == 200, r.get_json()
    # Eine offene Kontoanfrage (Name mit Zeichen, die escapt werden müssen) für die Leitstelle.
    with u.app.test_client() as gast:
        r = gast.post("/api/auth/register", json={"email": "anfrage-platzhalter@example.invalid", "password": "Platzhalter-2026",
                                                  "name": "Platzhalter <b>Anfrage</b>", "gliederung": "Platzhalter-Gliederung",
                                                  "reason": "Platzhalter-Grund"})
        assert r.status_code == 201 and r.json["pending"], r.get_json()
    return ids


def server(u, ids):
    k = {rolle: u._anmelden(f"uebung-{rolle}@example.invalid", "passwort1") for rolle in ("materialwart", "mitglied")}
    w = k["materialwart"]
    for pfad, erwartet in ((f"/materialablage/ordner/{ids['gid']}", (True, True, "Ordner")),
                           ("/materialablage", (True, True, "Ordner")),
                           ("/materialablage/pruefungen", (True, True, "Ordner")),
                           (f"/materialablage/artikel/{ids['artikel']}", (True, True, "Ordner")),
                           ("/materialablage/bestand", (False, False, "Ordner")),
                           ("/materialablage/katalog", (True, True, "Kategorien"))):
        html = w.get(pfad).get_data(as_text=True)
        assert schale(html) == erwartet, (pfad, schale(html))
        assert '<p class="help mat-laedt">Wird geladen …</p>' in html, pfad
    kat = w.get("/materialablage/katalog").get_data(as_text=True)
    assert '<a href="/materialablage/katalog">Kategorien</a>' in kat and 'aria-label="Kategorien schließen"' in kat
    assert '<span class="mat-side-auf-text"> Kategorien</span>' in kat
    # Ohne Leserecht im Bestand: keine Leiste auf der Übersicht, im Katalog schon.
    m = k["mitglied"]
    assert schale(m.get("/materialablage").get_data(as_text=True)) == (False, False, "Ordner")
    assert schale(m.get("/materialablage/katalog").get_data(as_text=True)) == (True, True, "Kategorien")
    # Übung: Rechte des Teils (lesen) – Leiste auf der Übersicht.
    ueb = m.get(u.adresse("material", "grund")).get_data(as_text=True)
    assert schale(ueb) == (True, True, "Ordner"), schale(ueb)
    # Leitstelle: die Anfrage schon im HTML, escapt, mit Zeit; die Zahl der Konten ohne Anfragen.
    html = u.adm.get("/leitstelle").get_data(as_text=True)
    assert '<h2>Offene Kontoanfragen <span class="badge">1</span></h2>' in html
    assert "<strong>Platzhalter &lt;b&gt;Anfrage&lt;/b&gt;</strong> · anfrage-platzhalter@example.invalid" in html
    assert re.search(r"Platzhalter-Gliederung · angefragt \d\d\.\d\d\.\d{4}, \d\d:\d\d</span>", html)
    assert '<div class="c-quote" style="margin-top:6px">Platzhalter-Grund</div>' in html
    n = u.sql("SELECT COUNT(*) AS n FROM users WHERE status IS NOT 'pending'")[0]["n"]
    assert f'<p class="meta" id="u-zahl" role="status">{n} Konten</p>' in html, n
    print("Server bestanden.")


# --- 3. Browser --------------------------------------------------------------------------------------------------------

# Layout-Instability-API ab dem ersten Byte: jede Verschiebung ohne Eingabe davor, mit den Knoten, die sich bewegten.
BEOBACHTER = """window.__ls = [];
new PerformanceObserver((l) => { for (const e of l.getEntries()) { if (e.hadRecentInput) continue;
  window.__ls.push({ t: e.startTime, v: e.value, q: (e.sources || []).map((s) => { const n = s.node;
    return (n && n.nodeType === 1 ? n.tagName.toLowerCase() + (n.id ? '#' + n.id : '') + (typeof n.className === 'string' && n.className ? '.' + n.className.trim().split(/\\s+/).join('.') : '') : '#text')
      + ' ' + Math.round(s.previousRect.y) + '→' + Math.round(s.currentRect.y); }) }); } }).observe({ type: 'layout-shift', buffered: true });"""

BEREIT = """(() => { const m = document.getElementById('mat-inhalt');
  if (m) return !m.querySelector('.mat-laedt') && !document.querySelector('#mat-side:not([hidden]) #mat-baumnav > p.help');
  const t = document.querySelector('#users tbody'); return Boolean(t && t.children.length); })()"""

GERAETE = (("1280 Maus", 1280, 900, False, False, 1, 0), ("1024 Touch", 1024, 768, True, False, 1, 0),
           ("390 Telefon", 390, 844, True, True, 4, 150))


def cls_wert(eintraege):
    """Größtes Sitzungsfenster wie Web Vitals (Lücke < 1 s, Fenster ≤ 5 s)."""
    best = fenster = 0.0
    start = letzt = None
    for e in sorted(eintraege, key=lambda x: x["t"]):
        if start is None or e["t"] - letzt > 1000 or e["t"] - start > 5000:
            fenster, start = 0.0, e["t"]
        fenster += e["v"]
        letzt = e["t"]
        best = max(best, fenster)
    return best


def cls_seiten(ids):
    return [("Übersicht", "/materialablage"), ("Prüfungen", "/materialablage/pruefungen"), ("Bestand", "/materialablage/bestand"),
            ("Ordner", f"/materialablage/ordner/{ids['gid']}"), ("Katalog", "/materialablage/katalog"),
            ("Artikel", f"/materialablage/artikel/{ids['artikel']}")]


def laden_messen(s, pfad):
    """Seite frisch laden (erst about:blank), warten, bis sie steht und 1 s lang nichts mehr rückt – CLS und Quellen."""
    s.b.oeffnen("about:blank", warten=0.1)
    s.b.oeffnen(s.u.basis + pfad, warten=0.1)
    assert s.warte(BEREIT, 20), (pfad, "lädt nicht fertig")
    n, ruhig, ende = -1, time.time(), time.time() + 15
    while time.time() < ende:
        k = s.js("window.__ls.length")
        if k != n:
            n, ruhig = k, time.time()
        elif time.time() - ruhig > 1.0:
            break
        s.b.warten(0.1)
    ls = s.js("window.__ls")
    return cls_wert(ls), sorted(ls, key=lambda e: -e["v"])[:3]


def cls_browser(u, ids):
    from einfuehrung_browser import treiber
    werte = {}
    for name, breite, hoehe, touch, mobil, drossel, latenz in GERAETE:
        s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
        try:
            s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=hoehe, deviceScaleFactor=1, mobile=mobil)
            s.b.rufen("Page.addScriptToEvaluateOnNewDocument", source=BEOBACHTER)
            # Einmal vorab: Willkommen, Angebot der Übung und Zwischenspeicher – gemessen wird der zweite Aufruf.
            for _, pfad in cls_seiten(ids):
                s.oeffnen(pfad, warten=0.3)
                assert s.warte(BEREIT, 20), (name, pfad)
                s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); const n = document.querySelector('#einf-nicht-jetzt'); if (n) n.click(); true")
            if latenz:
                s.b.rufen("Network.emulateNetworkConditions", offline=False, latency=latenz, downloadThroughput=-1, uploadThroughput=-1)
            s.b.rufen("Emulation.setCPUThrottlingRate", rate=drossel)
            seiten = cls_seiten(ids)
            try:
                for titel, pfad in seiten:
                    wert, quellen = laden_messen(s, pfad)
                    werte[(name, titel)] = wert
                    assert wert <= CLS_GRENZE, (name, titel, round(wert, 3), quellen)
                    assert s.js("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0, (name, titel, "waagerecht")
                # Leitstelle mit offener Kontoanfrage – als Plattform-Verwaltung.
                s.b.rufen("Network.deleteCookies", name="session", domain="127.0.0.1")
                s.b.cookie("session", treiber().anmelden(u.basis, "admin@example.org", "geheim123"))
                wert, quellen = laden_messen(s, "/leitstelle")
                werte[(name, "Leitstelle")] = wert
                assert wert <= CLS_GRENZE, (name, "Leitstelle", round(wert, 3), quellen)
                assert s.js("document.querySelector('#pending .request strong').textContent") == "Platzhalter <b>Anfrage</b>"
            finally:
                s.b.rufen("Emulation.setCPUThrottlingRate", rate=1)
            s.sammeln()
            assert not s.fehler, (name, s.fehler)
        finally:
            s.schliessen()
    for (name, titel), wert in sorted(werte.items()):
        print(f"  CLS {name:12} {titel:10} {wert:.4f}")
    return werte


# Wirksame Trefferfläche eines Links am Finger: senkrecht von seiner Mitte aus, solange elementFromPoint ihn trifft.
FLAECHEN = r"""((sel) => [...document.querySelectorAll(sel)].filter((a) => a.getClientRects().length).map((a) => {
  a.scrollIntoView({ block: 'center' });
  const r = a.getBoundingClientRect(), x = r.left + Math.min(r.width / 2, 20), y = r.top + r.height / 2;
  const trifft = (py) => { const t = document.elementFromPoint(x, py); return Boolean(t && (t === a || a.contains(t))); };
  let o = 0, n = 0;
  while (o < 60 && trifft(y - o - 1)) o++;
  while (n < 60 && trifft(y + n + 1)) n++;
  return { text: a.textContent.trim().slice(0, 40), h: o + n + 1, w: Math.round(r.width), oben: Math.round(y - o + scrollY), unten: Math.round(y + n + scrollY),
           mitte: trifft(y) };
}))"""


def tippflaechen(u, ids):
    s = u.seite("materialwart", 390, 844, True, angebot=False)
    try:
        assert s.js("matchMedia('(pointer: coarse)').matches")
        for pfad, sel, mindestens in (
                ("/materialablage/bestand", "#mat-inhalt .mat-baum .mat-knoten-name > a", 3),
                (f"/materialablage/artikel/{ids['artikel']}", "#mat-inhalt :is(dl.mat-daten > dd, p.mat-produktzeile, ul.mat-doks > li, table.mat-diff td) > a:not(.btn)", 2),
                (f"/materialablage/katalog/formular/{ids['formular']}", "#mat-inhalt dl.mat-daten > dd > a", 2),
                ("/materialablage/gibt-es-nicht", "main .fehler-weg > a", 1),
                ("/gibt-es-nicht", "main .fehler-weg > a", 1)):
            s.oeffnen(pfad, warten=0.3)
            if pfad.startswith("/materialablage/") and "gibt-es-nicht" not in pfad:
                assert s.warte(BEREIT, 20), pfad
            s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); document.querySelectorAll('dialog[open]').forEach((d) => d.close()); true")
            flaechen = s.js(f"({FLAECHEN})({json.dumps(sel)})")
            assert len(flaechen) >= mindestens, (pfad, flaechen)
            for f in flaechen:
                assert f["mitte"] and f["h"] >= 44 and f["w"] >= 44, (pfad, f)
            # Keine Trefferfläche reicht in die des Nachbarn (Baum: untereinander).
            lagen = sorted((f["oben"], f["unten"], f["text"]) for f in flaechen)
            for a, b in zip(lagen, lagen[1:]):
                assert a[1] < b[0] or a[0] == b[0], (pfad, a, b)
            assert s.js("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0, (pfad, "waagerecht")
            print(f"  Tippflächen {pfad}: {len(flaechen)} Links, kleinste {min(f['h'] for f in flaechen)} px")
        s.sammeln()
        # Die beiden Fehlerseiten antworten mit 404 – das meldet Chromium als Fehler der Ressource, sonst nichts.
        rest = [f for f in s.fehler if "404" not in f]
        assert not rest, rest
    finally:
        s.schliessen()


def test_server_und_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    with Umgebung() as u:
        ids = aufbauen(u)
        server(u, ids)
        if uebersprungen():
            print("Browser übersprungen – kein Chromium")
            return
        cls_browser(u, ids)
        print("B3 Layoutsprünge bestanden.")
        tippflaechen(u, ids)
        print("B7 Tippflächen bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_zeit_de()
    test_server_und_browser()
    print(json.dumps({"ok": True}))
