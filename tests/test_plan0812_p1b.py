"""Maßnahmenplan vom 08.12.2026, Phase 1b „Dunkelmodus“ (Entscheidung des Nutzers vom 08.12.2026):
python tests/test_plan0812_p1b.py  oder  pytest tests/test_plan0812_p1b.py

- Ein dunkles Schema, das der Einstellung des Geräts folgt; im Profil „Darstellung: System / Hell / Dunkel“, gespeichert je
  Gerät (localStorage „stroemis-farbschema“), nicht im Konto – kein Schemaschritt.
- base.html setzt die Wahl vor dem ersten Zeichnen als data-farbschema="hell|dunkel" an <html> (Skript mit CSP-Nonce vor
  dem Stylesheet); „System“ setzt nichts.
- app.css: jedes Token, das sich ändert, EINMAL als light-dark(<Wert wie in :root>, <dunkler Wert>) in einem
  @supports-Block; color-scheme am Wurzelelement nach Gerät bzw. Wahl, gedruckt immer hell. Was hell bleiben muss
  (Karte, Unterschrift auf Papier), setzt color-scheme: light. Schrift auf Rot und Fotos über --weiss-fest, auf Gelb über
  --anthrazit-fest, Rot als Schrift über --rot-text.
- Kontrast der Paare in beiden Schemata (Text ≥ 4,5 : 1, Kanten und Flächen ≥ 3 : 1).
- Browser (Chromium, sonst übersprungen): Umschalten im Profil wirkt sofort, bleibt über Seitenwechsel, folgt bei
  „System“ dem Gerät, Druck bleibt hell; keine Kontrastverstöße auf Profil, Start- und Fehlerseite in beiden Schemata.
Alle Inhalte sind Platzhalter."""
import os
import re
import sys
import time

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

APP_CSS = "app/static/css/app.css"
CSS = (APP_CSS, "app/static/css/pruefungen.css", "app/material/static/material.css", "app/material/static/freigaben.css",
       "app/material/static/global.css")


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def ohne_kommentare(css):
    return re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), css, flags=re.S)


def norm(s):
    return " ".join(s.split())


def wurzel_tokens():
    """Die Tokens aus :root (das helle Schema) als Rohtext."""
    css = ohne_kommentare(lies(APP_CSS))
    root = css[css.index(":root {"):css.index("\n}\n", css.index(":root {"))]
    return {k: norm(v) for k, v in re.findall(r"(--[\w-]+):\s*([^;]+);", root)}


def dunkel_block():
    css = ohne_kommentare(lies(APP_CSS))
    start = css.index("@supports (color: light-dark(#fff, #000)) {")
    tiefe, i = 0, css.index("{", start)
    for j in range(i, len(css)):
        tiefe += {"{": 1, "}": -1}.get(css[j], 0)
        if tiefe == 0:
            return css[start:j + 1]
    raise AssertionError("Block ohne Ende")


def light_dark(wert):
    """light-dark(a, b) → (a, b); Kommas in rgba() und var() bleiben heil."""
    m = re.search(r"light-dark\((.*)\)", wert)
    innen, tiefe = m.group(1), 0
    for i, z in enumerate(innen):
        tiefe += {"(": 1, ")": -1}.get(z, 0)
        if z == "," and tiefe == 0:
            return wert[:m.start()] + innen[:i].strip() + wert[m.end():], wert[:m.start()] + innen[i + 1:].strip() + wert[m.end():]
    raise AssertionError(wert)


def dunkle_tokens():
    block = dunkel_block()
    rumpf = re.search(r":root \{([^{}]*--[^{}]*)\}", block).group(1)
    return {k: norm(v) for k, v in re.findall(r"(--[\w-]+):\s*([^;]+);", rumpf)}


def aufgeloest(schema):
    """Alle Tokens als Farbe im hellen bzw. dunklen Schema (var() aufgelöst)."""
    hell = wurzel_tokens()
    werte = dict(hell)
    for k, v in dunkle_tokens().items():
        werte[k] = light_dark(v)[0 if schema == "hell" else 1]

    def aufloesen(w):
        for _ in range(10):
            m = re.fullmatch(r"var\((--[\w-]+)\)", w)
            if not m:
                break
            w = werte[m.group(1)]
            if w.startswith("light-dark("):
                w = light_dark(w)[0 if schema == "hell" else 1]
        return w
    return {k: aufloesen(v) for k, v in werte.items()}


def kontrast(a, b):
    def lum(h):
        h = h.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        f = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def test_block_und_umschalter():
    block = dunkel_block()
    # color-scheme am Wurzelelement: Gerät, Wahl „hell“ bzw. „dunkel“, Druck immer hell
    for zeile in (':root { color-scheme: light dark; }', ':root[data-farbschema="hell"] { color-scheme: light; }',
                  ':root[data-farbschema="dunkel"] { color-scheme: dark; }',
                  "@media print { :root, :root[data-farbschema] { color-scheme: light; } }"):
        assert zeile in block, zeile
    # Keine einzelnen prefers-color-scheme-Regeln in den Blättern der App – alles über die Tokens.
    for f in CSS:
        assert "prefers-color-scheme" not in ohne_kommentare(lies(f)), f
    # Jedes Token im Block hat den hellen Wert aus :root als ersten Wert von light-dark().
    hell, dunkel = wurzel_tokens(), dunkle_tokens()
    assert len(dunkel) >= 30, dunkel
    for k, v in dunkel.items():
        assert "light-dark(" in v, (k, v)
        assert norm(light_dark(v)[0]) == hell[k], (k, light_dark(v)[0], hell[k])
    # Fest in beiden Schemata – und nicht im Block
    for k, v in (("--weiss-fest", "#ffffff"), ("--anthrazit-fest", "#575756"), ("--schwarz-fest", "#3c3c3b"), ("--rot", "#e30613"),
                 ("--gelb", "#ffed00")):
        assert hell[k] == v and k not in dunkel, k
    assert hell["--status-gesperrt-auf"] == "var(--weiss-fest)" and hell["--status-warnung-auf"] == "var(--anthrazit-fest)"
    assert hell["--rot-text"] == "var(--rot)"


def test_kontrast_beide_schemata():
    paare = [  # (Art, Vordergrund, Hintergrund)
        ("Text", "--anthrazit", "--weiss"), ("Text", "--anthrazit", "--grau-hell"), ("Text", "--schwarz", "--weiss"),
        ("Text", "--grau", "--weiss"), ("Text", "--grau", "--grau-hell"),
        ("Text", "--rot-text", "--weiss"), ("Text", "--rot-auf-flaeche", "--rot-hell"), ("Text", "--rot-auf-flaeche", "--grau-hell"),
        ("Text", "--weiss-fest", "--rot"), ("Text", "--weiss-fest", "--rot-dunkel"),
        ("Text", "--status-gesperrt-auf", "--status-gesperrt"), ("Text", "--status-gesperrt-text", "--weiss"),
        ("Text", "--status-gesperrt-text", "--status-gesperrt-fl"),
        ("Text", "--status-warnung-auf", "--status-warnung"), ("Text", "--anthrazit", "--status-warnung-fl"),
        ("Text", "--status-ok-auf", "--status-ok"), ("Text", "--status-ok-text", "--weiss"), ("Text", "--status-ok-text", "--status-ok-fl"),
        ("Text", "--status-info-auf", "--status-info"), ("Text", "--status-info-text", "--weiss"),
        ("Text", "--status-info-text", "--status-info-fl"),
        ("Text", "--anthrazit", "--markierung"), ("Text", "--anthrazit", "--ok-hell"),
        ("Text", "--ok", "--ok-hell"), ("Text", "--rot-auf-flaeche", "--rot-hell"),     # Versionsvergleich: hinzugekommen, entfernt ("Text", "--anthrazit", "--co-info-fl"),
        ("Text", "--anthrazit", "--co-rosa-fl"), ("Text", "--anthrazit", "--co-flieder-fl"), ("Text", "--anthrazit", "--co-stein-fl"),
        ("Text", "--weiss", "--anthrazit"),            # Toast: im Dunkeln hell mit dunkler Schrift
        ("Fläche", "--status-gesperrt", "--weiss"), ("Fläche", "--status-ok", "--weiss"), ("Fläche", "--status-info", "--weiss"),
        ("Fläche", "--anthrazit", "--grau-hell"),       # Fortschritts- und Lebensdauerbalken
    ]
    for schema in ("hell", "dunkel"):
        t = aufgeloest(schema)
        for art, vorn, grund in paare:
            k = kontrast(t[vorn], t[grund])
            assert k >= (4.5 if art == "Text" else 3), (schema, vorn, grund, t[vorn], t[grund], round(k, 2))
    # Im Dunkeln: Flächen dunkelgrau statt schwarz, Text hell
    d = aufgeloest("dunkel")
    assert d["--weiss"] != "#000000" and kontrast(d["--weiss"], "#000000") > 1.15
    assert kontrast(d["--anthrazit"], "#ffffff") < 1.5


def test_feste_farben_an_den_richtigen_stellen():
    for f in CSS:
        css = ohne_kommentare(lies(f))
        # Rot als Schrift nur über --rot-text (im Dunkeln heller); Rot als Fläche bleibt --rot.
        assert not re.search(r"(?<![-\w])color:\s*var\(--rot\)", css), f
        assert not re.search(r"(?<![-\w])color:\s*var\(--rot-dunkel\)", css) or f == APP_CSS, f
        for m in re.finditer(r"([^{};]*)\{([^{}]*)\}", css):
            rumpf = m.group(2)
            farbe = re.findall(r"(?:^|;)\s*color:\s*([^;]+)", rumpf)
            # Auf Rot nie --weiss (im Dunkeln die Grundfläche) – sondern --weiss-fest bzw. --status-gesperrt-auf.
            if re.search(r"background(-color)?:\s*var\(--(rot|rot-dunkel|status-gesperrt)\)", rumpf):
                assert "var(--weiss)" not in farbe, (f, m.group(1).strip(), farbe)
            # Auf Gelb nie --anthrazit (im Dunkeln hell) – sondern --anthrazit-fest bzw. --status-warnung-auf.
            if re.search(r"background(-color)?:\s*var\(--(gelb|status-warnung)\)", rumpf):
                assert "var(--anthrazit)" not in farbe, (f, m.group(1).strip(), farbe)
    app = ohne_kommentare(lies(APP_CSS))
    # Karte und Unterschrift bleiben hell; Fotos und Videos auf festem Schwarz
    assert ".leaflet-container { font-family: var(--font); color-scheme: light; }" in app
    assert ".us-flaeche, .us-vorschau { color-scheme: light; }" in app
    assert ".lb-img { background: var(--schwarz-fest);" in app
    assert "dialog.lightbox { width: min(1200px, 97vw); border-top: 0; background: var(--anthrazit-fest); color: var(--weiss-fest); }" in app
    # Toast UI: Fläche und Schrift nur für die Beschreibungen der Riegenkarten – der Editor der Strömipedia färbt sich selbst
    # (Gleichstand von Leseansicht und Editor, tests/gleichstand.html); das Kontextmenü gilt für beide.
    block = app[app.index("@supports", app.index(".leaflet-container {")):]
    block = block[:block.index("\n}\n")]
    regeln = [z.strip() for z in block.split("\n") if "toastui-editor" in z and "{" in z and not z.strip().startswith("@")]
    assert len(regeln) >= 15, regeln
    for z in regeln:
        assert z.startswith(".md-editor ") or "context-menu" in z, z
    mat = ohne_kommentare(lies("app/material/static/material.css"))
    assert ".mat-lightbox img { max-width: calc(100vw - 120px); max-height: calc(100vh - 110px); background: var(--weiss-fest); }" in mat
    assert ".mat-banner { padding: 12px 16px; font-weight: 700; margin: 0 0 14px; color: var(--weiss-fest);" in mat
    assert ".mat-banner.s-ausgesondert { background: var(--grau); color: var(--weiss); }" in mat


def test_meldungen_und_fortschritt():
    """In Phase 1b mitgeprüft (Entscheidung des Nutzers zu Phase 1, Frage 4): Status der Produktmeldungen und
    Fortschritt des Prüfdurchgangs über die Status-Tokens."""
    mat = ohne_kommentare(lies("app/material/static/material.css"))
    assert ".mat-mstatus.m-offen { background: var(--status-info-fl); color: var(--status-info-text); box-shadow: inset 0 0 0 1px var(--status-info); }" in mat
    assert ".mat-mstatus.m-eingepflegt { background: var(--status-ok-fl); color: var(--status-ok-text); box-shadow: inset 0 0 0 1px var(--status-ok); }" in mat
    assert ".mat-mstatus.m-abgelehnt { background: var(--grau-hell); color: var(--grau); box-shadow: inset 0 0 0 1px var(--linie); }" in mat
    assert ".mat-fortschritt > span { display: block; height: 100%; background: var(--anthrazit); }" in mat
    assert ".mat-fortschritt > span.voll { background: var(--status-ok); }" in mat
    assert """<span${z.gesamt && fertig >= z.gesamt ? ' class="voll"' : ""} style="width:${proz}%"></span>""" in lies("app/material/static/material.js")


def test_kopfskript_profil_offline():
    base = lies("app/templates/base.html")
    skript = re.search(r'<script nonce="\{\{ csp_nonce \}\}">(try \{ var farbschema[^<]*)</script>', base)
    assert skript, "Kopfskript fehlt"
    # vor dem Stylesheet, liest nur „hell“ oder „dunkel“, ohne Speicher wie System
    assert base.index(skript.group(0)) < base.index('<link rel="stylesheet"')
    s = skript.group(1)
    assert 'localStorage.getItem("stroemis-farbschema")' in s and 'farbschema === "hell" || farbschema === "dunkel"' in s
    assert 'setAttribute("data-farbschema", farbschema)' in s and "catch (e)" in s
    common = lies("app/static/js/common.js")
    assert 'const SCHLUESSEL = "stroemis-farbschema";' in common and "window.S.farbschema = (function () {" in common
    assert 'window.addEventListener("storage"' in common
    # Profil: Abschnitt „Darstellung“ mit drei Umschaltern (aria-pressed), Hilfesatz darüber, kein Speichern-Knopf
    profil = lies("app/templates/profil.html")
    abschnitt = profil[profil.index('<section class="section" id="darstellung"'):]
    abschnitt = abschnitt[:abschnitt.index("</section>")]
    assert '<h2 id="darstellung-titel">Darstellung</h2>' in abschnitt
    assert [b for b in re.findall(r'data-schema="(\w+)" aria-pressed="\w+">(\w+)<', abschnitt)] == [
        ("system", "System"), ("hell", "Hell"), ("dunkel", "Dunkel")]
    assert abschnitt.index('id="darstellung-hilfe"') < abschnitt.index('class="c-tabs farbschema-wahl"')
    assert "btn" not in abschnitt and "Speichern" not in abschnitt
    js = lies("app/static/js/profile.js")
    assert "S.farbschema.setzen(b.dataset.schema)" in js and "`Darstellung: ${NAMEN[b.dataset.schema]}`" in js
    # Offline-Seite: ohne Skript, folgt dem Gerät; dieselben dunklen Werte wie app.css
    off = lies("app/templates/offline.html")
    dunkel = off[off.index("@media (prefers-color-scheme: dark)"):]
    dunkel = dunkel[:dunkel.index("}")]
    d = dunkle_tokens()
    werte = dict(re.findall(r"(--[\w-]+):\s*([^;]+);", dunkel))
    assert len(werte) >= 3
    for k, v in werte.items():
        assert light_dark(d[k])[1] == v, (k, v, d[k])
    assert "<script" not in off


# --- Browser ---------------------------------------------------------------------------------------------------------
KONTRAST = r"""(() => {
  const farbe = (s) => { const m = /rgba?\(([^)]+)\)/.exec(s || ''); if (!m) return null; const t = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [t[0], t[1], t[2], t.length > 3 ? t[3] : 1]; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const grund = (el) => { const s = []; for (let a = el; a; a = a.parentElement) { const cs = getComputedStyle(a);
      if (cs.backgroundImage && cs.backgroundImage !== 'none') return null; const c = farbe(cs.backgroundColor);
      if (c && c[3] > 0) { s.push(c); if (c[3] >= 1) break; } }
    let e = [255, 255, 255]; for (const c of s.reverse()) e = e.map((v, i) => c[i] * c[3] + v * (1 - c[3])); return e; };
  const aus = [];
  for (const el of document.body.querySelectorAll('*')) {
    if (![...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1 || !el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const cs = getComputedStyle(el), fg = farbe(cs.color), bg = grund(el); if (!fg || !bg) continue;
    const f = fg.map((v, i) => i < 3 ? v * fg[3] + bg[i] * (1 - fg[3]) : 1);
    const k = (Math.max(lum(f), lum(bg)) + 0.05) / (Math.min(lum(f), lum(bg)) + 0.05);
    const px = parseFloat(cs.fontSize), soll = (px >= 24 || (parseInt(cs.fontWeight, 10) >= 700 && px >= 18.66)) ? 3 : 4.5;
    if (k < soll - 0.005) aus.push([el.tagName + '.' + el.className, el.textContent.trim().slice(0, 20), Math.round(k * 100) / 100]);
  }
  return aus; })()"""
ZUSTAND = ("(() => [document.documentElement.getAttribute('data-farbschema'), getComputedStyle(document.body).backgroundColor, "
           "(() => { try { return localStorage.getItem('stroemis-farbschema'); } catch (e) { return 'kein Speicher'; } })(), "
           "[...document.querySelectorAll('.farbschema-wahl button')].map((b) => b.dataset.schema + ':' + b.getAttribute('aria-pressed'))])()")
WEISS, DUNKEL = "rgb(255, 255, 255)", "rgb(30, 30, 29)"


def _geraet(s, schema, medium=""):
    s.b.rufen("Emulation.setEmulatedMedia", media=medium, features=[{"name": "prefers-color-scheme", "value": schema}])


def _lauf(u):
    s = u.seite("redakteur", 1280, 900)
    try:
        _geraet(s, "dark")
        s.oeffnen("/profil", warten=1.0)
        s.ruhe(0.5)
        z = s.js(ZUSTAND)
        assert z == [None, DUNKEL, None, ["system:true", "hell:false", "dunkel:false"]], z
        assert s.js(KONTRAST) == [], ("Profil dunkel", s.js(KONTRAST))
        # „Hell“ wirkt sofort, auch gegen das dunkle Gerät; Toast mit Gegenstand
        s.klick('.farbschema-wahl button[data-schema="hell"]')
        assert s.warte("document.querySelector('#toast').textContent === 'Darstellung: Hell'"), s.js("document.querySelector('#toast').textContent")
        z = s.js(ZUSTAND)
        assert z == ["hell", WEISS, "hell", ["system:false", "hell:true", "dunkel:false"]], z
        # … und bleibt über den Seitenwechsel (Kopfskript in base.html)
        s.oeffnen("/", warten=1.0)
        assert s.js(ZUSTAND)[:3] == ["hell", WEISS, "hell"]
        assert s.js(KONTRAST) == [], ("Start hell", s.js(KONTRAST))
        # „Dunkel“ gegen ein helles Gerät
        _geraet(s, "light")
        s.oeffnen("/profil", warten=1.0)
        s.klick('.farbschema-wahl button[data-schema="dunkel"]')
        assert s.warte("document.querySelector('#toast').textContent === 'Darstellung: Dunkel'")
        assert s.js(ZUSTAND) == ["dunkel", DUNKEL, "dunkel", ["system:false", "hell:false", "dunkel:true"]]
        for pfad in ("/", "/gibt-es-nicht"):
            s.oeffnen(pfad, warten=1.0)
            assert s.js(ZUSTAND)[:2] == ["dunkel", DUNKEL], pfad
            assert s.js(KONTRAST) == [], (pfad, s.js(KONTRAST))
        # Kopfleiste und Hauptknopf bleiben rot mit weißer Schrift
        k = s.js("[getComputedStyle(document.querySelector('.bauchbinde')).backgroundColor, getComputedStyle(document.querySelector('.bauchbinde .brand')).color]")
        assert k == ["rgb(227, 6, 19)", WEISS], k
        # Gedruckt wird hell
        _geraet(s, "dark", "print")
        assert s.js("getComputedStyle(document.body).backgroundColor") == WEISS
        _geraet(s, "light")
        # „System“ löscht den Eintrag und folgt wieder dem Gerät
        s.oeffnen("/profil", warten=1.0)
        s.klick('.farbschema-wahl button[data-schema="system"]')
        assert s.warte("document.querySelector('#toast').textContent === 'Darstellung: System'")
        assert s.js(ZUSTAND) == [None, WEISS, None, ["system:true", "hell:false", "dunkel:false"]]
        _geraet(s, "dark")
        s.b.warten(0.3)
        assert s.js(ZUSTAND)[:2] == [None, DUNKEL]
        s.sammeln()
        fehler = [f for f in s.fehler if "/gibt-es-nicht" not in f]   # die Fehlerseite selbst antwortet 404
        assert not fehler, fehler
    finally:
        s.schliessen()


def test_browser_umschalten():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        _lauf(u)
        time.sleep(0)


if __name__ == "__main__":
    test_block_und_umschalter()
    test_kontrast_beide_schemata()
    test_feste_farben_an_den_richtigen_stellen()
    test_meldungen_und_fortschritt()
    test_kopfskript_profil_offline()
    test_browser_umschalten()
    print("ok")
