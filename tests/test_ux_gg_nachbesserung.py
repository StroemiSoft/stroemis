"""UI/UX-Audit vom 11.12.2026, Abschnitt GG – Nachbesserung Runde 1, gemessen im Browser (Chromium).

  GG-B01, GG-A04  DS-06 auch auf der Karte: „Alben“, „Album anlegen“, die Filter-Chips und das Suchfeld der Ankerplätze
                  tragen per Tastatur den Ring aller Module (gelber Hof, auf Knöpfen der weiße Innenring) – der Schatten
                  der Kartenwerkzeuge bleibt darunter, statt den Ring zu ersetzen.
  GG-A01          DS-04: das gezeichnete Schloss der lesebeschränkten Seite hat einen Namen im Barrierefreiheitsbaum
                  (vorher las die Vorlesehilfe „🔒“, nach dem Tausch gegen das SVG nichts mehr); der Kommentarhinweis
                  .cbadge ebenso.
  GG-A02          S15: in einer umbrechenden Editor-Leiste trifft ein Tipp an den Rand eines Knopfs diesen Knopf, nicht
                  die Trefferfläche des Knopfs darunter; in der Polsterung einer einzeiligen Leiste greift die Fläche.
  GG-A03          S15: der Baustein .listenkarte (noch an keiner Stelle gesetzt, für Welle 2) – die Fläche um einen Link
                  greift neben dem Link, ein Tipp auf einen Link trifft nie den Nachbarn.

Nur Platzhalter-Daten (Konten der Einführung, Seiten „Platzhalter …“)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from einfuehrung_browser import Umgebung, uebersprungen

# Ein Element zum Messen einhängen, Messwert, wieder weg (Regeln aus app.css, die für alle Module gelten).
EINHAENGEN = """((html, sel, fn) => { const d = document.createElement('div'); d.innerHTML = html; document.body.append(d);
  const e = d.querySelector(sel); const r = fn(e); d.remove(); return r; })"""
# Ring eines Elements per Tastatur: fokussieren, ob :focus-visible gilt, Schatten.
RING = """((e) => { e.focus(); return [e.matches(':focus-visible'), getComputedStyle(e).boxShadow]; })"""


def einhaengen(s, html, sel, fn):
    return s.js(f"{EINHAENGEN}({html!r}, {sel!r}, {fn})")


def ohne_fehler(s):
    s.sammeln()
    fehler = [f for f in s.fehler if "favicon" not in f]
    assert not fehler, fehler


def karte_fokus(u):
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/ankerplaetze", warten=1.0)
        assert s.warte("!!document.querySelector('#btn-new-album') && !!document.querySelector('.karten-filter .chip[aria-pressed=\"false\"]')")
        s.taste("Tab", "Tab", 9)                      # Tastatur zuerst: danach gilt auch der Fokus per Skript als Tastaturfokus
        # Vergleich: ein Knopf außerhalb der Karte (Ring aller Module) und der Schatten der Kartenwerkzeuge.
        knopf = einhaengen(s, '<button class="btn secondary" type="button">Platzhalter</button>', "button", RING)
        assert knopf[0] and "inset" in knopf[1], knopf
        schatten = s.js("(() => { const p = document.createElement('span'); p.style.boxShadow = 'var(--schatten-karte)'; document.body.append(p); const c = getComputedStyle(p).boxShadow; p.remove(); return c; })()")
        for sel in ("#btn-albums", "#btn-new-album"):
            r = s.js(f"{RING}(document.querySelector({sel!r}))")
            assert r[0], (sel, r)
            # Erst der Ring wie überall (weißer Innenring, gelber Hof), dahinter der Kartenschatten.
            assert r[1].startswith(knopf[1]) and r[1].endswith(schatten), (sel, r, knopf, schatten)
        for sel in ('.karten-filter .chip[aria-pressed="false"]', '.karten-filter .chip[aria-pressed="true"]'):
            r = s.js(f"{RING}(document.querySelector({sel!r}))")
            assert r[0] and "0px 0px 0px 5px" in r[1] and r[1].endswith(schatten), (sel, r)
        r = s.js(f"{RING}(document.querySelector('#alben-suche'))")
        assert "0px 0px 0px 4px" in r[1] and r[1].endswith(schatten), r
        ohne_fehler(s)
    finally:
        s.schliessen()
    print("Fokusring auf der Karte bestanden.")


def ax_knoten(s):
    """Alle Knoten des Barrierefreiheitsbaums: (Rolle, Name)."""
    s.b.rufen("Accessibility.enable")
    baum = s.b.rufen("Accessibility.getFullAXTree")["nodes"]
    return [((n.get("role") or {}).get("value"), (n.get("name") or {}).get("value")) for n in baum if not n.get("ignored")]


def vorlesen(u):
    c = u.adm
    r = c.post("/api/wiki/pages", json={"title": "Platzhalter beschränkt", "content": "# Platzhalter beschränkt\n\nPlatzhalter Anfang **fett** Ende."})
    assert r.status_code == 201, r.get_json()
    p = r.json["page"]
    assert c.put(f"/api/wiki/pages/{p['id']}/restrict", json={"read_restricted": True}).status_code == 200
    # Ein Kommentar über die Grenze des fetten Worts: dort setzt die Seite den Hinweis .cbadge statt einer Markierung.
    r = c.post(f"/api/wiki/pages/{p['id']}/comments", json={"body": "Platzhalter", "quote": "Anfang fett",
                                                            "quote_before": "Platzhalter", "quote_after": "Ende"})
    assert r.status_code == 201, r.get_json()
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['slug']}", warten=1.0)
        assert s.warte("!!document.querySelector('.autorzeile .rundknopf.still svg.sym') && !!document.querySelector('.cbadge svg.sym')"), \
            s.js("document.querySelector('.autorzeile') && document.querySelector('.autorzeile').outerHTML")
        knoten = ax_knoten(s)
        assert ("image", "Nur für freigegebene Konten lesbar") in knoten, [k for k in knoten if k[1]]   # role="img"
        assert any(rolle == "button" and (name or "").startswith("Kommentar zu „Anfang fett“") for rolle, name in knoten), \
            [k for k in knoten if k[1]]
        ohne_fehler(s)
    finally:
        s.schliessen()
    print("Namen für Schloss und Kommentarhinweis bestanden.")


# Zehn Knöpfe in einer Leiste von 200 px: zwei Zeilen. Je Knopf der ersten Zeile: was trifft ein Tipp 1 px über der
# Unterkante, was 1 px unter der Oberkante – und was 3 px über der Oberkante (Polsterung der Leiste)?
LEISTE = """(art) => { const leiste = document.createElement('div'); leiste.className = art;
  leiste.style.cssText = 'left: 20px; top: 300px; max-width: 200px;';
  for (let i = 0; i < 10; i++) { const k = document.createElement('button'); k.type = 'button'; k.id = 'k' + i; k.textContent = i; leiste.append(k); }
  document.body.append(leiste);
  const ks = [...leiste.children], oben = ks[0].getBoundingClientRect().top;
  const zeile1 = ks.filter((k) => k.getBoundingClientRect().top === oben), zeile2 = ks.filter((k) => !zeile1.includes(k));
  const trifft = (x, y) => { const e = document.elementFromPoint(x, y); return e && e.closest('button') ? e.closest('button').id : null; };
  const r = { zeilen: zeile2.length ? 2 : 1, hoehe: ks[0].getBoundingClientRect().height,
    unten: zeile1.map((k) => { const b = k.getBoundingClientRect(); return [k.id, trifft(b.left + b.width / 2, b.bottom - 1)]; }),
    oben: zeile2.map((k) => { const b = k.getBoundingClientRect(); return [k.id, trifft(b.left + b.width / 2, b.top + 1)]; }),
    rand: zeile1.map((k) => { const b = k.getBoundingClientRect(); return [k.id, trifft(b.left + b.width / 2, b.top - 3)]; }),
    flaeche: parseFloat(getComputedStyle(ks[0], '::after').height) };
  leiste.remove(); return r; }"""


def trefferflaechen(u):
    s = u.seite("redakteur", 360, 780, True, angebot=False)
    try:
        s.oeffnen("/stroemipedia", warten=0.8)
        for art in ("ed-ctx", "ed-bubble"):
            r = s.js(f"({LEISTE})({art!r})")
            assert r["zeilen"] == 2 and r["hoehe"] == 36, (art, r)
            assert r["flaeche"] >= 44, (art, r)                  # die Fläche gibt es weiter (S15)
            for kid, ziel in r["unten"] + r["oben"]:
                assert kid == ziel, (art, r)                     # Rand eines Knopfs trifft ihn selbst (vorher k0 → k5)
            for kid, ziel in r["rand"]:
                assert kid == ziel, (art, r)                     # in der Polsterung der Leiste greift die Fläche
        # .listenkarte: zwei Links in aufeinanderfolgenden Zeilen; ein Tipp auf einen Link trifft ihn, neben dem Link
        # (bis 22 px um die Mitte) greift die Fläche.
        r = einhaengen(s, '<div class="listenkarte" style="position: fixed; left: 20px; top: 120px; z-index: var(--z-lightbox); background: #fff;'
                          ' padding: 30px 10px; font-size: 15px; line-height: 1.2">'
                          '<a href="#a" id="l1">Platzhalter eins</a><br><a href="#b" id="l2">Platzhalter zwei</a></div>', "div",
                       """(d) => { const t = (x, y) => { const e = document.elementFromPoint(x, y); return e && e.closest('a') ? e.closest('a').id : null; };
                         const [a, b] = [...d.querySelectorAll('a')].map((e) => e.getBoundingClientRect());
                         return [t(a.left + 5, a.bottom - 1), t(b.left + 5, b.top + 1), t(a.left + 5, a.top - 8), t(b.left + 5, b.bottom + 8),
                                 a.height]; }""")
        assert r[:4] == ["l1", "l2", "l1", "l2"], r
        assert r[4] < 44, r                                      # die Zeile selbst wird nicht höher (D9)
        ohne_fehler(s)
    finally:
        s.schliessen()
    print("Trefferflächen der Editor-Leisten und Listenkarten bestanden.")


def test_nachbesserung():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        karte_fokus(u)
        vorlesen(u)
        trefferflaechen(u)


if __name__ == "__main__":
    test_nachbesserung()
    print("test_ux_gg_nachbesserung bestanden.")
