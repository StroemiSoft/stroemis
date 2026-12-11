"""Maßnahmenplan Phase 5b, Paket „Strömipedia und gemeinsame Oberfläche“ (Audit vom 04.12.2026):
python tests/test_plan_p5b_wiki.py  oder  pytest tests/test_plan_p5b_wiki.py

B4  Lange Artikel ohne erzwungene Layouts: Die Tabellen werden erst alle umgebaut, gemessen wird nur im ResizeObserver
    (gebündelt: erst lesen, dann schreiben); das Inhaltsverzeichnis folgt einem IntersectionObserver statt beim Start
    und bei jedem Rollen jede Überschrift zu messen. Randhinweis (A12) und markierter Abschnitt bleiben, wie sie waren.
    Geprüft wird nicht in Millisekunden, sondern ob das Zeichnen synchron Maße liest (null Leseaufrufe) und wie viele
    Layouts es erzwingt (LayoutCount des Browsers).
B5  Farbe statt Deckkraft: Seitensymbol „＋“, „#“ am Finger (auch im Hinweiskasten), „⇅“ mit der Maus, Name in der
    Kopfleiste und der Zusatz unter „Strömungsrettung“ – Kontrast mit eingerechneter Deckkraft ≥ 4,5 : 1.
B6  Sortierknöpfe der Tabellen: Name „Nach „Stufe“ sortieren“, Zeichen aria-hidden, aria-sort an der Kopfzelle,
    Statuszeile nach dem Sortieren – angemeldet und im Lesemodus (public.js, dasselbe markdown.js).
B9  Seitenbaum ohne waagerechten Rollbalken bei 1024/1280/1920 mit langen Titeln, Entwürfen und geerbter Freigabe.

1. Statisch: Skript und CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung): 1280 × 900 Maus,
1024/1920 Maus für den Baum, 360 × 780 Touch, Lesemodus (Konto ohne Stufe im Wiki). Keine Konsolenfehler, kein
waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def abschnitt(text, anfang, ende):
    i = text.index(anfang)
    return text[i:text.index(ende, i + len(anfang))]


def regel(css, selektor):
    """Der Rumpf der ersten Regel, die genau mit dem Selektor beginnt (Zeilenanfang)."""
    m = re.search(r"(?m)^\s*" + re.escape(selektor) + r"\s*\{([^}]*)\}", css)
    assert m, selektor
    return m.group(1)


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    md = lies("app/static/js/markdown.js")
    # B4: Die Schleife über die Tabellen baut nur um; gemessen wird einmal für alle Rahmen.
    nach = abschnitt(md, "  function nachbearbeiten(wurzel) {", "\n  /* Randhinweis einer rollenden Tabelle")
    schleife = abschnitt(nach, "    const rahmen = [];", "    randhinweis(rahmen);")
    assert "rahmen.push(box);" in schleife and "randhinweis(box)" not in schleife
    for lesen in ("clientWidth", "scrollWidth", "scrollLeft", "getBoundingClientRect", "getClientRects", "offsetWidth"):
        assert lesen not in nach, f"nachbearbeiten liest {lesen}"
    rand = abschnitt(md, "  /* Randhinweis einer rollenden Tabelle", "  function enhance(root, opts) {")
    hinweis = abschnitt(rand, "  function randhinweis(boxen) {", "\n  }\n")
    assert "if (!randBeobachter) randMessen(" in hinweis, "gemessen wird nur ohne ResizeObserver sofort"
    assert "randSetzen(box);" not in hinweis.replace("() => randSetzen(box)", "")
    assert "randMessen([...boxen]);" in rand and "function breiteWaehlen" not in md
    # B4: Inhaltsverzeichnis über einen IntersectionObserver, kein Messen beim Start, kein Rollhorcher.
    spy = abschnitt(md, "  function tocScrollspy(root, tocEl) {", "  /* Beim Laden mit #anker:")
    for teil in ("new IntersectionObserver(melden,", "threshold: [0, 1]", "rootMargin: `-${grenze}px",
                 'root.addEventListener("toggle", geklappt, true);', "beobachter.disconnect();"):
        assert teil in spy, teil
    assert '"scroll"' not in spy and "getBoundingClientRect" not in spy and "getClientRects" not in spy
    # B6: Name, verstecktes Zeichen, aria-sort, Statuszeile.
    for teil in ('btn.title = spalte ? `Nach „${spalte}“ sortieren` : "Nach dieser Spalte sortieren";',
                 'btn.setAttribute("aria-label", btn.title);', 'if (spalte) th.setAttribute("aria-label", spalte);', "btn.innerHTML = '<span aria-hidden=\"true\">⇅</span>';",
                 'th.setAttribute("aria-sort", dir === 1 ? "ascending" : "descending");',
                 'if (c !== th) c.removeAttribute("aria-sort");', 'status.className = "th-sort-status nur-vorlesen";',
                 'status.setAttribute("role", "status");', '"aufsteigend" : "absteigend"} sortiert`'):
        assert teil in md, teil
    assert 'btn.textContent = "⇅"' not in md
    # Die Statuszeile zählt nicht als Text der Seite (Wörter in der Seiteninfo).
    assert '".code-copy, .h-anchor, .th-sort, .th-sort-status, .cbadge, .ed-nichtinhalt"' in lies("app/static/js/wiki.js")
    css = lies("app/static/css/app.css")
    # B5: keine Deckkraft mehr an den Bedienelementen, Farbe aus Tokens.
    for sel in (".page-icon", ".th-sort", ".nav .user", ".funktion small", ".login-side .login-marke .funktion small"):
        assert "opacity" not in regel(css, sel), sel
    assert "color: var(--grau);" in regel(css, ".page-icon") and "color: var(--grau);" in regel(css, ".th-sort")
    assert "@media (hover: none), (pointer: coarse) {\n  .h-anchor { opacity: 1; }\n}" in css
    assert ".h-anchor { opacity: .5; }" not in css and ".th-sort { opacity: 1; }" not in css
    assert ".wiki-content th:hover .th-sort" not in css, "Regel ohne Wirkung entfernt"
    # B9: Bezug der Vorlesetexte im gekürzten Titel.
    assert "position: relative;" in regel(css, ".tree .baum-titel")
    print("Statisch bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def fehlerfrei(s, wo):
    s.sammeln()
    assert not s.fehler, (wo, s.fehler)
    assert not s.js("document.documentElement.scrollWidth > innerWidth"), (wo, "waagerechter Bildlauf")


FUELLE = "\n\n".join(["Platzhaltertext für die Länge der Seite. " * 6] * 6)
LANG_WORT = "Platzhalterzusammensetzungswort"
INHALT = f"""# Platzhalter Tabellen

## Abschnitt Eins

{FUELLE}

| Stufe | Anzeige |
|---|---|
| 3 | Platzhalter C |
| 1 | Platzhalter A |
| 20 | Platzhalter B |

## Abschnitt Zwei

{FUELLE}

| {" | ".join(f"Spalte {i}" for i in range(1, 10))} |
|{"---|" * 9}
| {" | ".join(f"{LANG_WORT}{i}" for i in range(1, 10))} |
| {" | ".join("x" for _ in range(1, 10))} |

## Abschnitt Drei

{FUELLE}

| Begriff | Erklärung |
|---|---|
| {LANG_WORT} | kurz |
| Kurz | auch kurz |

:::info
### Überschrift im Kasten

Platzhaltertext im Kasten.
:::

## Abschnitt Vier

{FUELLE}

## Abschnitt Fünf

{FUELLE}

{FUELLE}

{FUELLE}

{FUELLE}
"""

LANG_TITEL = "mit einem sehr langen Titel, der in der Seitenleiste gekürzt werden muss"


def aufbauen(u):
    """Verwaltung: „Tabellen“ (selbst freigegeben – auch für den Lesemodus), ein freigegebener Abschnitt mit langem Titel
    und einer Unterseite, die die Freigabe erbt, ein Entwurf mit langem Titel; je ein langer Artikel mit vielen Tabellen
    nur im Browser (siehe zeichnen_zaehlen)."""
    def seite(titel, eltern=None, inhalt=None):
        r = u.adm.post("/api/wiki/pages", json={"title": titel, "content": inhalt or f"# {titel}\n\nPlatzhaltertext.",
                                                 "parent_id": eltern})
        assert r.status_code == 201, r.get_json()
        return r.json["page"]
    p = {"tab": seite("Platzhalter Tabellen", inhalt=INHALT)}
    p["abschnitt"] = seite(f"Platzhalter Abschnitt {LANG_TITEL}")
    p["kind"] = seite(f"Platzhalter Unterseite {LANG_TITEL}", p["abschnitt"]["id"])
    p["entwurf"] = seite(f"Platzhalter Entwurf {LANG_TITEL}")
    for k, kinder in (("tab", False), ("abschnitt", True)):
        r = u.adm.put(f"/api/wiki/pages/{p[k]['id']}/share", json={"is_public": True, "public_children": kinder})
        assert r.status_code == 200, r.get_json()
    return p


def ax(s, sel):
    """Rolle, Name und Eigenschaften aus dem Accessibility-Baum des Browsers."""
    doc = s.b.rufen("DOM.getDocument", depth=0)["root"]["nodeId"]
    n = s.b.rufen("DOM.querySelector", nodeId=doc, selector=sel)["nodeId"]
    assert n, sel
    k = s.b.rufen("Accessibility.getPartialAXTree", nodeId=n, fetchRelatives=False)["nodes"][0]
    return (k.get("role", {}).get("value"), (k.get("name") or {}).get("value"),
            {e["name"]: (e.get("value") or {}).get("value") for e in k.get("properties", [])})


KONTRAST = """window.__kontrast = (el) => {
  const farbe = (t) => { const z = (t.match(/[\\d.]+/g) || []).map(Number); return [z[0], z[1], z[2], z.length > 3 ? z[3] : 1]; };
  const ueber = (o, u) => [0, 1, 2].map((i) => o[i] * o[3] + u[i] * (1 - o[3]));
  const kette = [];
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) kette.push(e);
  let grund = [255, 255, 255];
  kette.slice().reverse().forEach((e) => { grund = ueber(farbe(getComputedStyle(e).backgroundColor), grund); });
  // Deckkraft des Elements und aller Vorfahren eingerechnet.
  const deck = kette.reduce((d, e) => d * parseFloat(getComputedStyle(e).opacity), 1);
  const f = farbe(getComputedStyle(el).color);
  const text = ueber([f[0], f[1], f[2], f[3] * deck], grund);
  const lum = (c) => { const [r, g, b] = c.map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
                       return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const [a, b] = [lum(text), lum(grund)].sort((x, y) => y - x);
  return { k: Math.round((a + 0.05) / (b + 0.05) * 100) / 100, deck, grund: grund.map(Math.round) };
}; true"""


def kontrast(s, sel):
    s.js(KONTRAST)
    return s.js(f"window.__kontrast(document.querySelector({json.dumps(sel)}))")


def oeffnen(s, pfad, warten="document.querySelector('#article .tabelle-rand.mehr-rechts')"):
    s.oeffnen(pfad, warten=0.5)
    assert da(s, warten, 15), pfad
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def sortieren_pruefen(s, wo):
    """B6: Name, Rolle und Zustand der Sortierknöpfe der ersten Tabelle vor und nach dem Sortieren."""
    s.js("document.querySelector('#article .tabelle-rand').id = 'erste-tabelle'; true")
    erste = "#erste-tabelle"
    knoepfe = s.js(f"[...document.querySelectorAll('{erste} th .th-sort')].map((k) => [k.getAttribute('aria-label'),"
                   " k.title, k.firstElementChild.getAttribute('aria-hidden'), k.textContent])")
    assert knoepfe == [["Nach „Stufe“ sortieren", "Nach „Stufe“ sortieren", "true", "⇅"],
                       ["Nach „Anzeige“ sortieren", "Nach „Anzeige“ sortieren", "true", "⇅"]], (wo, knoepfe)
    # Accessibility-Baum: Kopfzelle heißt „Stufe“ (ohne Pfeil), der Knopf nach seiner Aufgabe.
    rolle, name, _ = ax(s, f"{erste} th:first-child")
    assert (rolle, name) == ("columnheader", "Stufe"), (wo, rolle, name)
    rolle, name, _ = ax(s, f"{erste} th:first-child .th-sort")
    assert (rolle, name) == ("button", "Nach „Stufe“ sortieren"), (wo, rolle, name)
    assert s.js(f"[...document.querySelectorAll('{erste} th')].map((t) => t.getAttribute('aria-sort'))") == [None, None]
    status = f"document.querySelector('{erste} > .th-sort-status')"
    assert s.js(f"[{status}.getAttribute('role'), {status}.textContent, {status}.classList.contains('nur-vorlesen')]") \
        == ["status", "", True], wo
    zellen = f"[...document.querySelectorAll('{erste} tbody tr')].map((r) => r.cells[0].textContent.trim())"

    def klick(i):
        s.js(f"document.querySelectorAll('{erste} th .th-sort')[{i}].click(); true")
    klick(0)
    assert da(s, f"{status}.textContent === 'Nach „Stufe“ aufsteigend sortiert'"), (wo, s.js(f"{status}.textContent"))
    assert s.js(zellen) == ["1", "3", "20"], wo
    assert s.js(f"[...document.querySelectorAll('{erste} th')].map((t) => t.getAttribute('aria-sort'))") == ["ascending", None]
    assert s.js(f"document.querySelector('{erste} th .th-sort').textContent") == "↑"
    _, _, eig = ax(s, f"{erste} th:first-child")
    assert eig.get("sort") in (None, "ascending"), (wo, eig)       # wo Chromium es meldet, stimmt es
    klick(0)
    assert da(s, f"{status}.textContent === 'Nach „Stufe“ absteigend sortiert'"), wo
    assert s.js(zellen) == ["20", "3", "1"], wo
    assert s.js(f"document.querySelector('{erste} th').getAttribute('aria-sort')") == "descending"
    klick(1)
    assert da(s, f"{status}.textContent === 'Nach „Anzeige“ aufsteigend sortiert'"), wo
    assert s.js(f"[...document.querySelectorAll('{erste} th')].map((t) => t.getAttribute('aria-sort'))") == [None, "ascending"]
    assert s.js(f"[...document.querySelectorAll('{erste} th .th-sort')].map((k) => k.textContent)") == ["⇅", "↑"]
    # Der Name des Knopfs bleibt beim Sortieren derselbe.
    assert ax(s, f"{erste} th:first-child .th-sort")[1] == "Nach „Stufe“ sortieren"


def rand_pruefen(s, wo, breite_rollt=True):
    """A12 wie vorher: Die breite Tabelle rollt mit Randhinweis rechts, ihre Wörter bleiben ganz; die schmale passt
    (langes Wort bricht um); nach dem Rollen ans Ende links statt rechts."""
    # Der Schatten blendet in .15 s ein: erst messen, wenn er steht – unter Last las der Test sonst 0,74 statt 1.
    assert da(s, "[...document.querySelectorAll('#article .tabelle-rand')].every((r) => getComputedStyle(r, '::after').opacity "
                 "=== (r.classList.contains('mehr-rechts') ? '1' : '0'))", 5)
    t = s.js("""[...document.querySelectorAll('#article .tabelle-rand')].map((r) => {
      const b = r.querySelector('.table-scroll');
      return [r.className, b.scrollWidth > b.clientWidth + 1, getComputedStyle(r, '::after').opacity]; })""")
    assert len(t) == 3, (wo, t)
    stufe, breit, schmal = t
    assert stufe == ["tabelle-rand", False, "0"], (wo, stufe)
    if breite_rollt:
        assert breit == ["tabelle-rand ganz mehr-rechts", True, "1"], (wo, breit)
        s.js("const b = document.querySelectorAll('#article .table-scroll')[1]; b.scrollLeft = b.scrollWidth; true")
        assert da(s, "document.querySelectorAll('#article .tabelle-rand')[1].className === 'tabelle-rand ganz mehr-links'", 3), \
            (wo, s.js("document.querySelectorAll('#article .tabelle-rand')[1].className"))
        s.js("document.querySelectorAll('#article .table-scroll')[1].scrollLeft = 0; true")
        assert da(s, "document.querySelectorAll('#article .tabelle-rand')[1].className === 'tabelle-rand ganz mehr-rechts'", 3)
    assert schmal[0] == "tabelle-rand" and not schmal[1], (wo, schmal)


TOC_AKTIV = "(document.querySelector('#toc a.active') || {}).textContent"
# Ob ein Sprung aus dem Inhaltsverzeichnis angekommen ist: Die Seite rollt seit drei Abfragen (0,3 s) nicht mehr. (Wo die
# Überschrift dann steht, hängt von der Ansicht ab – im Lesemodus rückt der Kopf nach dem Sprung noch nach.)
RUHT = """(() => {
  const w = window.__ruht || (window.__ruht = { y: -1, n: 0 });
  w.n = w.y === scrollY ? w.n + 1 : 0;
  w.y = scrollY;
  return w.n >= 3;
})()"""
RUHT_WO = """(() => {
  const a = [...document.querySelectorAll('#toc a')].find((x) => x.textContent === ZIEL);
  const roh = a.getAttribute('href').slice(1);
  const t = document.getElementById(roh) || document.getElementById(decodeURIComponent(roh));
  return { roh, gefunden: !!t, top: t && t.getBoundingClientRect().top, rand: t && getComputedStyle(t).scrollMarginTop,
           y: scrollY, hoehe: document.documentElement.scrollHeight, fenster: innerHeight, hash: location.hash };
})()"""


def toc_pruefen(s, wo):
    """Markierter Abschnitt wie vorher: oben der erste; nach einem Sprung der angesprungene (auch wenn die Überschrift
    124 px unter dem Rand liegt); beim Rollen der zuletzt erreichte; zurück oben wieder der erste."""
    s.js("window.scrollTo(0, 0); true")
    assert da(s, f"{TOC_AKTIV} === 'Abschnitt Eins'"), (wo, s.js(TOC_AKTIV))
    for ziel in ("Abschnitt Drei", "Überschrift im Kasten", "Abschnitt Zwei"):
        s.js(f"window.__ruht = null; [...document.querySelectorAll('#toc a')].find((a) => a.textContent === {json.dumps(ziel)}).click(); true")
        # Der Sprung rollt weich (S.rollen). Erst wenn er am Ziel steht, geht es weiter – sonst überholt die nächste
        # Rollbewegung die noch laufende, und die Markierung folgt der falschen (wackelte, CI und lokal, 06.12.2026).
        assert da(s, RUHT.replace("ZIEL", json.dumps(ziel))), (wo, ziel, "Sprung kam nicht an",
                                                              s.js(RUHT_WO.replace("ZIEL", json.dumps(ziel))))
        assert da(s, f"{TOC_AKTIV} === {json.dumps(ziel)}"), (wo, ziel, s.js(TOC_AKTIV))
    # Von Hand gerollt: die Überschrift „Abschnitt Vier“ knapp unter der Grenze – noch „Abschnitt Drei“ bzw. der
    # Kasten; knapp darüber „Abschnitt Vier“.
    lage = "(() => { const h = [...document.querySelectorAll('#article h2')].find((x) => x.textContent.startsWith('Abschnitt Vier'));" \
           " return h.getBoundingClientRect().top + scrollY; })()"
    grenze = s.js("Math.max(120, parseFloat(getComputedStyle(document.querySelector('#article h2')).scrollMarginTop) + 8)")
    s.js(f"window.scrollTo(0, {lage} - {grenze} - 20); true")
    assert da(s, f"{TOC_AKTIV} === 'Überschrift im Kasten'"), (wo, s.js(TOC_AKTIV))
    s.js(f"window.scrollTo(0, {lage} - {grenze} + 2); true")
    assert da(s, f"{TOC_AKTIV} === 'Abschnitt Vier'"), (wo, s.js(TOC_AKTIV))
    s.js("window.scrollTo(0, 0); true")
    assert da(s, f"{TOC_AKTIV} === 'Abschnitt Eins'"), (wo, s.js(TOC_AKTIV))
    assert s.js("document.querySelectorAll('#toc a.active').length") == 1


ZEICHNEN = """(() => {
  // Ein langer Artikel aus Platzhaltern: 40 Abschnitte mit je einer Tabelle (eine Spalte mit langem Wort).
  const md = [...Array(40)].map((_, i) => `## Platzhalter Abschnitt ${i}\\n\\nPlatzhaltertext ${i}.\\n\\n` +
    `| Stufe | Begriff | Wert |\\n|---|---|---|\\n| ${i} | Platzhalterzusammensetzungswort${i} | a |\\n| ${i + 1} | b | c |\\n`).join('\\n');
  const leser = { n: 0, wer: {} };
  const zaehlen = (name) => { leser.n += 1; leser.wer[name] = (leser.wer[name] || 0) + 1; };
  const zurueck = [];
  const fallen = (proto, namen) => namen.forEach((name) => {
    const d = Object.getOwnPropertyDescriptor(proto, name);
    if (!d) return;
    const neu = d.get ? { get() { zaehlen(name); return d.get.call(this); } }
                      : { value(...a) { zaehlen(name); return d.value.apply(this, a); } };
    Object.defineProperty(proto, name, Object.assign({}, d, neu));
    zurueck.push(() => Object.defineProperty(proto, name, d));
  });
  fallen(Element.prototype, ['clientWidth', 'clientHeight', 'scrollWidth', 'scrollHeight', 'scrollLeft', 'scrollTop',
                             'getBoundingClientRect', 'getClientRects']);
  fallen(HTMLElement.prototype, ['offsetWidth', 'offsetHeight', 'offsetTop', 'offsetLeft', 'innerText']);
  fallen(window, ['getComputedStyle']);
  const box = document.createElement('div');
  box.className = 'wiki-content';
  box.id = 'zeichnen-probe';
  const toc = document.createElement('div');
  try {
    document.getElementById('article').after(box);
    box.innerHTML = MD.render(md);
    toc.innerHTML = MD.tocHtml(MD.buildToc(box));
    MD.enhance(box, {});
    window.__probeStop = MD.tocScrollspy(box, toc);
  } finally {
    zurueck.forEach((f) => f());
  }
  return { leser: leser.n, wer: leser.wer, tabellen: box.querySelectorAll('.tabelle-rand').length };
})()"""


def layouts(s):
    return {m["name"]: m["value"] for m in s.b.rufen("Performance.getMetrics")["metrics"]}["LayoutCount"]


def zeichnen_zaehlen(s, wo):
    """B4: Ein langer Artikel (40 Tabellen, 40 Überschriften) wird gezeichnet, ohne synchron ein Maß zu lesen; der Browser
    zählt höchstens fünf Layouts (zwischen den Abfragen kann der Browser schon ein Bild zeichnen; gemessen 1–2) –
    vorher eins je Tabelle (41 bei 40 Tabellen, dazu 322 synchrone Leseaufrufe). Danach sind
    alle Randhinweise gesetzt (ResizeObserver) und der erste Abschnitt markiert."""
    s.b.rufen("Performance.enable")
    vorher = layouts(s)
    erg = s.js(ZEICHNEN)
    nachher = layouts(s)
    assert erg["tabellen"] == 40, (wo, erg)
    assert erg["leser"] == 0, (wo, "synchron gelesen", erg["wer"])
    assert nachher - vorher <= 5, (wo, "erzwungene Layouts", nachher - vorher)
    # Danach misst der ResizeObserver jede Tabelle (data-breite bei Tabellen mit langem Wort).
    assert da(s, "[...document.querySelectorAll('#zeichnen-probe .tabelle-rand')].every((r) => r.dataset.breite)", 5), wo
    s.js("window.__probeStop(); document.getElementById('zeichnen-probe').remove(); true")
    s.b.rufen("Performance.disable")


def baum_pruefen(s, wo, gekuerzt=True):
    """B9: Leiste ohne waagerechten Rollbalken; die Vorlesetexte haben ihren Bezug im Titel (bei der geerbten Freigabe
    ist es die Marke selbst: filter macht sie zum Bezug), nicht weiter außen."""
    assert da(s, "document.querySelector('#tree .pub.geerbt .nur-vorlesen') && document.querySelector('#tree .baum-titel.entwurf')"), wo
    m = s.js("""(() => { const l = document.getElementById('wiki-side');
      const titel = [...document.querySelectorAll('#tree .baum-titel')].filter((t) => t.textContent.includes('sehr langen Titel'));
      return { sw: l.scrollWidth, cw: l.clientWidth, lang: titel.length,
               gekuerzt: titel.every((t) => t.scrollWidth > t.clientWidth),
               drin: [...document.querySelectorAll('#tree .baum-titel .nur-vorlesen')].filter((v) =>
                 !(v.offsetParent && v.offsetParent.closest('.baum-titel'))).map((v) => v.textContent) }; })()""")
    # Am Finger brechen die Titel um (Ausnahme Seitenbaum), mit der Maus werden sie gekürzt.
    assert m["lang"] == 3 and m["gekuerzt"] == gekuerzt, (wo, m)
    assert m["sw"] <= m["cw"], (wo, "Leiste rollt seitwärts", m)
    assert m["drin"] == [], (wo, m)


def rechner(u, p):
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        oeffnen(s, f"/stroemipedia/{p['tab']['slug']}")
        rand_pruefen(s, "1280")
        sortieren_pruefen(s, "1280")
        toc_pruefen(s, "1280")
        # B5 mit der Maus (nichts überfahren): „⇅“ auf dem Hellgrau der Kopfzelle, Kopfleiste. Das „＋“ vor einem Titel ohne
        # Symbol gibt es seit Plan Phase 5d (F19) nicht mehr.
        s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=5, y=890)
        werte = {sel: kontrast(s, sel) for sel in ("#article th .th-sort", ".nav .user", ".funktion small")}
        assert all(w["k"] >= 4.5 and w["deck"] == 1 for w in werte.values()), werte
        assert werte["#article th .th-sort"]["grund"] == [243, 243, 243], werte
        assert werte[".nav .user"]["grund"] == [227, 6, 19], werte
        assert s.js("document.getElementById('pg-icon')") is None
        zeichnen_zaehlen(s, "1280")
        fehlerfrei(s, "1280")
        for breite in (1280, 1024, 1920):
            s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=900, deviceScaleFactor=1, mobile=False)
            oeffnen(s, f"/stroemipedia/{p['kind']['slug']}", "document.querySelector('#tree li')")
            baum_pruefen(s, f"Baum {breite}")
            fehlerfrei(s, f"Baum {breite}")
    finally:
        s.schliessen()


def telefon(u, p):
    s = u.seite("wikiverwaltung", 360, 780, True, angebot=False)
    try:
        oeffnen(s, f"/stroemipedia/{p['tab']['slug']}")
        rand_pruefen(s, "360")
        # B5 am Finger: „#“ sichtbar in Grau, im Hinweiskasten in Anthrazit wie die Links (seit 08.12.2026, vorher dunkles Rot);
        # „⇅“ (das „＋“ entfiel mit F19).
        werte = {sel: kontrast(s, sel) for sel in ("#article > h2 .h-anchor", "#article .callout .h-anchor",
                                                   "#article th .th-sort")}
        assert all(w["k"] >= 4.5 and w["deck"] == 1 for w in werte.values()), werte
        assert s.js("getComputedStyle(document.querySelector('#article .callout .h-anchor')).color") == "rgb(87, 87, 86)"
        # Tippfläche des Sortierknopfs gemessen, ein Tipp auf die Mitte trifft ihn.
        k = s.js("(() => { const k = document.querySelector('#article th .th-sort'); k.scrollIntoView({ block: 'center' });"
                 " const b = k.getBoundingClientRect();"
                 " const t = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);"
                 " return [b.width, b.height, !!t && !!t.closest('.th-sort')]; })()")
        assert k[0] >= 44 and k[1] >= 44 and k[2], k
        sortieren_pruefen(s, "360")
        zeichnen_zaehlen(s, "360")
        fehlerfrei(s, "360")
        # Der Baum in der Schublade rollt auch nicht seitwärts.
        s.js("window.scrollTo(0, 0); true")
        knopf = s.js("[...document.querySelectorAll('[aria-controls=wiki-side]')].find((b) => b.getClientRects().length).id")
        # Die Suchzeile rollt nach dem Sprung nach oben erst wieder herein (Übergang) – bis der Knopf zu treffen ist.
        assert da(s, f"(() => {{ const r = document.getElementById('{knopf}').getBoundingClientRect();"
                     f" const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);"
                     f" return t && t.closest('#{knopf}'); }})()"), knopf
        r = s.klick(f"#{knopf}")
        assert r is None, r
        assert da(s, "document.getElementById('wiki-side').classList.contains('open')")
        baum_pruefen(s, "Schublade 360", gekuerzt=False)
    finally:
        s.schliessen()


def lesemodus(u, p):
    """Konto ohne Stufe im Wiki: public.js mit demselben markdown.js – Sortierknöpfe, Randhinweis, Inhaltsverzeichnis."""
    s = u.seite("pruefer", 1280, 900, False, angebot=False)
    try:
        oeffnen(s, f"/stroemipedia/{p['tab']['slug']}")
        assert s.js("document.querySelector('.wiki-shell').dataset.modus === 'lesemodus'"), "kein Lesemodus"
        rand_pruefen(s, "Lesemodus")
        sortieren_pruefen(s, "Lesemodus")
        toc_pruefen(s, "Lesemodus")
        fehlerfrei(s, "Lesemodus")
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        p = aufbauen(u)
        rechner(u, p)
        print("Rechner bestanden.")
        telefon(u, p)
        print("Telefon bestanden.")
        lesemodus(u, p)
        print("Lesemodus bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
