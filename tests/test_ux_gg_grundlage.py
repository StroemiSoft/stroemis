"""UI/UX-Audit vom 11.12.2026, Abschnitt GG „Grundlage Gestaltung“ – gemessen im Browser (Chromium, Maus und Finger).

  DS-06  Fokusring: ein Knopf trägt per Tastatur in jedem Modul denselben Ring (--fokus-ring-knopf aus app.css).
  LS-13  Kästchen: am Finger 24 × 24 px in allen Modulen (--kaestchen), mit der Maus die Vorgabe des Browsers.
  S15    --ziel-min: [role=button] am Finger mit einer Trefferfläche von mindestens 44 × 44 px (::after).
  DS-11  z-Skala: die Tokens steigen in der beschriebenen Folge, die Kopfleiste liegt auf --z-kopf.
  DS-05  Radius: das Panel der Ankerplätze 2 px (am Telefon oben 2 px, unten 0).
  DS-04  Symbole: „Seiten“, „Mehr“, „Ordner“ und „Schließen“ zeigen ein Zeichen aus dem gemeinsamen Satz – kein
         Zeichen aus der Ersatzschrift; der Satz steht einmal auf der Seite.
  DS-15  Randhinweis: die Filterzeile der Ankerplätze trägt am Telefon .rollrand und blendet den Rand aus.
  DS-08, MB-09, MP-06  Personenkreise grau; Treffer der Nummernsuche in der Markierungsfarbe; „Pflicht“ im dunklen Rot.
  OK-13  „hierher ziehen“ nur mit der Maus (Echtheit prüfen).
  MK-04  gesperrte und nur lesbare Felder grau.
  DS-03  Zwischentitel: Leiste der Materialablage und der Strömipedia gleich (Größe, Farbe, Sperrung, Versalien).
  OK-12  Info-Text in einer Überschrift im Systemschnitt.
  OK-05  Anmeldeseite am Telefon: der Verlauf oben mindestens 60 % deckend.
  L2-03, L2-G01  „wirkt nicht – kein Zugang“ in der Leitstelle rot umrandet ohne Fläche – auch auf der eingeklappten Karte.

Nur Platzhalter-Daten (Konten der Einführung, ein Konto „Platzhalter ohne Zugang“)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen

GRAU_HELL = "rgb(243, 243, 243)"
GRAU = "rgb(109, 109, 108)"
ANTHRAZIT = "rgb(87, 87, 86)"
ROT_DUNKEL = "rgb(179, 0, 14)"

# Der Knopf mit dem Tastaturfokus: Ring und Linie.
FOKUS = """((sel) => { const b = [...document.querySelectorAll(sel)].find((e) => e.offsetParent); if (!b) return null; b.focus();
  const c = getComputedStyle(b); return [b.matches(':focus-visible'), c.boxShadow, c.outlineStyle, c.outlineWidth]; })"""
# Ein Element zum Messen einhängen (Regeln aus app.css, die für alle Module gelten), Messwert, wieder weg.
EINHAENGEN = """((html, sel, fn) => { const d = document.createElement('div'); d.innerHTML = html; document.body.append(d);
  const e = d.querySelector(sel); const r = fn(e); d.remove(); return r; })"""


def einhaengen(s, html, sel, fn):
    return s.js(f"{EINHAENGEN}({html!r}, {sel!r}, {fn})")


def ohne_fehler(s):
    s.sammeln()
    fehler = [f for f in s.fehler if "favicon" not in f]
    assert not fehler, fehler


def fokus_und_kaestchen(u):
    ringe = {}
    for rolle, pfad, sel in (("redakteur", "/stroemipedia", "button.btn"), ("redakteur", "/riegenkarten", "button.btn"),
                             ("matverwaltung", "/materialablage", "button.btn")):
        s = u.seite(rolle, 1280, 900, False, angebot=False)
        try:
            s.oeffnen(pfad, warten=0.6)
            assert s.warte(f"[...document.querySelectorAll({sel!r})].some((e) => e.offsetParent)"), pfad
            s.taste("Tab", "Tab", 9)                  # Tastatur zuerst: danach gilt auch der Fokus per Skript als Tastaturfokus
            r = s.js(f"{FOKUS}({sel!r})")
            assert r and r[0], (pfad, r)
            ringe[pfad] = r[1:]
            # Mit der Maus: Kästchen in der Größe des Browsers (13 px), keine Trefferfläche aus --ziel-min.
            k = einhaengen(s, '<input type="checkbox">', "input", "(e) => Math.round(e.getBoundingClientRect().width)")
            assert k < 24, (pfad, k)
            ohne_fehler(s)
        finally:
            s.schliessen()
    assert len(set(map(tuple, ringe.values()))) == 1, ringe
    schatten, stil, breite = next(iter(ringe.values()))
    assert "inset" in schatten and stil == "solid" and breite == "2px", ringe
    # Am Finger: Kästchen 24 × 24 in allen Modulen; [role=button] mit 44 × 44 px Trefferfläche.
    for pfad in ("/stroemipedia", "/riegenkarten", "/materialablage", "/profil"):
        s = u.seite("mitglied", 360, 780, True, angebot=False)
        try:
            s.oeffnen(pfad, warten=0.6)
            k = einhaengen(s, '<label class="inline"><input type="checkbox"> Platzhalter</label>', "input",
                           "(e) => { const r = e.getBoundingClientRect(); return [r.width, r.height, Math.round(e.parentElement.getBoundingClientRect().height)]; }")
            assert k[0] == 24 and k[1] == 24 and k[2] >= 44, (pfad, k)
            z = einhaengen(s, '<span role="button" tabindex="0">x</span>', "span",
                           "(e) => { const c = getComputedStyle(e, '::after'); return [parseFloat(c.width), parseFloat(c.height)]; }")
            assert z[0] >= 44 and z[1] >= 44, (pfad, z)
            # Echte Kästchen der Seite: keines kleiner als 24 px (außer unsichtbaren).
            klein = s.js("""[...document.querySelectorAll('input[type=checkbox], input[type=radio]')].filter((e) => e.offsetParent)
              .map((e) => Math.round(e.getBoundingClientRect().width)).filter((w) => w < 24)""")
            assert not klein, (pfad, klein)
        finally:
            s.schliessen()
    print("Fokusring, Kästchen und Trefferflächen bestanden.")


def tokens_formen_symbole(u):
    for breite, hoehe, touch in ((1280, 900, False), (360, 780, True)):
        s = u.seite("mitglied", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen("/ankerplaetze", warten=1.0)
            assert s.warte("!!document.querySelector('.panel')")
            z = s.js("""(() => { const c = getComputedStyle(document.documentElement), w = (n) => parseInt(c.getPropertyValue(n), 10);
              return [['--z-unter', '--z-grund', '--z-inhalt', '--z-fuss', '--z-leiste', '--z-menue', '--z-banner', '--z-panel',
                       '--z-schublade', '--z-kopf', '--z-editor', '--z-schwebend', '--z-toast', '--z-lightbox'].map(w),
                      getComputedStyle(document.querySelector('.bauchbinde')).zIndex, w('--z-kopf')]; })()""")
            assert z[0] == sorted(z[0]) and len(set(z[0])) == len(z[0]), z
            r = s.js("(() => { const c = getComputedStyle(document.querySelector('.panel')); return [c.borderTopLeftRadius, c.borderBottomLeftRadius]; })()")
            assert r == (["2px", "0px"] if touch else ["2px", "2px"]), r
            # Symbole: „Schließen“ des Panels und „Ortung“ aus dem Satz; der Satz einmal auf der Seite.
            sym = s.js("""(() => { const satz = document.querySelectorAll('svg.symbole');
              const zu = document.querySelector('#panel-close'), ort = document.querySelector('.locate-me');
              return [satz.length, !!document.querySelector('svg.symbole symbol#sym-schliessen'),
                      !!zu.querySelector('use[href="#sym-schliessen"]'), zu.textContent.trim(),
                      ort ? !!ort.querySelector('use[href="#sym-ortung"]') : null, ort ? ort.textContent.trim() : null]; })()""")
            assert sym[:4] == [1, True, True, ""], sym
            assert s.warte("!!document.querySelector('.locate-me use[href=\"#sym-ortung\"]')"), sym
            # DS-15: die Filterzeile ist ein .rollrand; rollt sie (Telefon), blendet der Rand aus.
            f = s.js("""(() => { const z = document.querySelector('#karten-filter'); if (!z) return null;
              const zuViel = z.scrollWidth > z.clientWidth + 2;
              return [z.classList.contains('rollrand'), zuViel, z.classList.contains('rollt-rechts'),
                      getComputedStyle(z).maskImage || getComputedStyle(z).webkitMaskImage]; })()""")
            if f:
                assert f[0] and f[2] == f[1], f
                assert (f[3] != "none") == f[1], f
            ohne_fehler(s)
        finally:
            s.schliessen()
    for pfad, knopf, name in (("/stroemipedia", "#wiki-menu", "menue"), ("/stroemipedia", "#wiki-mehr", "mehr"),
                              ("/materialablage", "#mat-side-auf", "menue"), ("/materialablage", "#mat-side-zu", "schliessen")):
        s = u.seite("mitglied", 360, 780, True, angebot=False)
        try:
            s.oeffnen(pfad, warten=0.6)
            r = s.js(f"""(() => {{ const k = document.querySelector({knopf!r}); if (!k) return null;
              const svg = k.querySelector('svg.sym'), use = svg && svg.querySelector('use');
              return [use && use.getAttribute('href'), svg && svg.getAttribute('aria-hidden'), /[☰⋯✕◎]/.test(k.textContent),
                      (k.getAttribute('aria-label') || k.textContent).trim().length > 0]; }})()""")
            assert r == [f"#sym-{name}", "true", False, True], (pfad, knopf, r)
        finally:
            s.schliessen()
    print("z-Skala, Radius, Symbole und Randhinweis bestanden.")


def farben_und_bausteine(u):
    s = u.seite("matverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/materialablage", warten=0.8)
        # DS-08: Personenkreis der Strömipedia grau statt hellrot (Regel in app.css).
        a = einhaengen(s, '<div class="autorzeile"><span class="avatar">PH</span></div>', ".avatar",
                       "(e) => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color]")
        assert a == [GRAU_HELL, ANTHRAZIT], a
        # MB-09 und MP-06.
        m = einhaengen(s, '<div class="mat-vorschlaege"><mark>12</mark></div>', "mark", "(e) => getComputedStyle(e).backgroundColor")
        soll = s.js("(() => { const p = document.createElement('span'); p.style.background = 'var(--markierung)'; document.body.append(p); const c = getComputedStyle(p).backgroundColor; p.remove(); return c; })()")
        assert m == soll and m != "rgb(255, 237, 0)", (m, soll)
        p = einhaengen(s, '<span class="mat-pflicht">Pflicht</span>', "span", "(e) => getComputedStyle(e).color")
        assert p == ROT_DUNKEL, p
        # MK-04: gesperrt und nur lesbar grau, gesperrt mit grauer Schrift; ein offenes Feld bleibt weiß.
        f = einhaengen(s, '<div><input type="text" disabled value="1"><input type="number" readonly value="2"><input type="text" value="3"></div>',
                       "div", "(d) => [...d.querySelectorAll('input')].map((e) => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color])")
        assert f[0] == [GRAU_HELL, GRAU] and f[1] == [GRAU_HELL, ANTHRAZIT] and f[2][0] == "rgb(255, 255, 255)", f
        # OK-12: Info-Text in einer Überschrift nicht in der Markenschrift.
        i = einhaengen(s, '<h3>Titel <span class="info-text">Platzhalter</span></h3>', "h3",
                       "(h) => [getComputedStyle(h).fontFamily, getComputedStyle(h.querySelector('.info-text')).fontFamily, getComputedStyle(document.body).fontFamily]")
        assert i[1] == i[2] and i[1] != i[0], i
        # DS-03: Zwischentitel der Ordnerleiste wie der Leiste der Strömipedia.
        t = s.js("""(() => { const z = (e) => { const c = getComputedStyle(e); return [c.fontSize, c.color, c.letterSpacing, c.textTransform, c.fontWeight]; };
          const d = document.createElement('div'); d.innerHTML = '<div class="side-title">Merkliste</div>'; document.body.append(d);
          const r = [z(document.querySelector('.mat-side-kopf .zwischentitel')), z(d.firstChild)]; d.remove(); return r; })()""")
        assert t[0] == t[1] and t[0][1] == GRAU and t[0][3] == "uppercase", t
        ohne_fehler(s)
    finally:
        s.schliessen()
    # Riegenkarten: Personenkreis grau (pruefungen.css).
    s = u.seite("leitung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/riegenkarten", warten=0.6)
        b = einhaengen(s, '<span class="tn-bild">PH</span>', "span", "(e) => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color]")
        assert b == [GRAU_HELL, ANTHRAZIT], b
    finally:
        s.schliessen()
    print("Farben, gesperrte Felder, Info-Text und Zwischentitel bestanden.")


def nur_maus(u):
    for touch, soll in ((False, "PDF-Datei hierher ziehen oder auswählen"), (True, "PDF-Datei auswählen")):
        s = u.seite("mitglied", 1280 if not touch else 360, 900 if not touch else 780, touch, angebot=False)
        try:
            s.oeffnen("/materialablage/pruefen", warten=0.6)
            assert s.warte("!!document.querySelector('#pr-name')")
            text = s.js("document.querySelector('#pr-name').innerText.replace(/\\s+/g, ' ').trim()")
            assert text == soll, (touch, text)
        finally:
            s.schliessen()
    print("„hierher ziehen“ nur mit der Maus bestanden.")


def anmeldung_telefon(u):
    s = u.seite("mitglied", 360, 780, True, angebot=False)
    try:
        s.b.rufen("Network.clearBrowserCookies")
        s.oeffnen("/login", warten=0.6)
        assert s.warte("!!document.querySelector('.slideshow')")
        verlauf = s.js("getComputedStyle(document.querySelector('.slideshow'), '::after').backgroundImage")
        # Oben das dunkle Rot zu 75 % (OK-05) – vorher rgba(227, 6, 19, 0.25).
        assert "0.75" in verlauf and "0.25" not in verlauf, verlauf
    finally:
        s.schliessen()
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
    try:
        s.b.rufen("Network.clearBrowserCookies")
        s.oeffnen("/login", warten=0.6)
        verlauf = s.js("getComputedStyle(document.querySelector('.slideshow'), '::after').backgroundImage")
        assert "0.25" in verlauf, verlauf             # am Rechner wie bisher
    finally:
        s.schliessen()
    print("Anmeldeseite am Telefon bestanden.")


def leitstelle(u):
    r = u.adm.post("/api/admin/users", json={"email": mail("leitstelle"), "password": PASSWORT, "name": "Übungskonto Leitstelle",
                                             "rechte": {"verwaltung": 3}})
    assert r.status_code == 201, r.get_json()
    r = u.adm.post("/api/admin/users", json={"email": "platzhalter-ohne-zugang@example.invalid", "password": PASSWORT,
                                             "name": "Platzhalter ohne Zugang", "rechte": {"material": 0}, "mat_pruefer": True})
    assert r.status_code == 201, r.get_json()
    for breite, hoehe, touch in ((1280, 900, False), (360, 780, True)):
        s = u.seite("leitstelle", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen("/leitstelle", warten=0.8)
            assert s.warte("[...document.querySelectorAll('.marke-gesperrt')].some((e) => e.offsetParent)"), breite
            m = s.js("""[...document.querySelectorAll('.marke-gesperrt')].filter((e) => e.offsetParent).map((e) => {
              const c = getComputedStyle(e); return [e.textContent.trim(), c.color, c.borderTopColor, c.borderTopWidth, c.backgroundColor, c.borderTopLeftRadius]; })""")
            assert any(x[0] == "wirkt nicht – kein Zugang" for x in m), (breite, m)
            for x in m:
                assert x[1] == ROT_DUNKEL and x[3] == "1px" and x[4] in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)") and x[5] == "2px", (breite, x)
            # Gelb bleibt nur „läuft ab“ und „Urkundennummer fehlt“: keine gelbe Marke mit „wirkt nicht“.
            gelb = s.js("""[...document.querySelectorAll('.badge')].filter((e) => /wirkt nicht/.test(e.textContent)
              && getComputedStyle(e).backgroundColor === 'rgb(255, 237, 0)').length""")
            assert gelb == 0, (breite, gelb)
            ohne_fehler(s)
        finally:
            s.schliessen()
    print("Leitstelle: „wirkt nicht“ bestanden.")


def test_grundlage():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        fokus_und_kaestchen(u)
        tokens_formen_symbole(u)
        farben_und_bausteine(u)
        nur_maus(u)
        anmeldung_telefon(u)
        leitstelle(u)


if __name__ == "__main__":
    test_grundlage()
    print("test_ux_gg_grundlage bestanden.")
