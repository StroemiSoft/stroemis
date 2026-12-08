"""Maßnahmenplan Phase 4 nach Critique und Audit vom 04.12.2026, Paket H – Materialablage:
python tests/test_plan_p4_material.py  oder  pytest tests/test_plan_p4_material.py

F18  Telefon „Wischzeile + Mehr“: Die Reiter stehen in einer Zeile, die seitlich rollt (der aktive im Bild, Randhinweis,
     44 px am Finger); die Aktionen des Seitenkopfs stehen bei schmalem Inhalt in EINEM Menü „Mehr“ neben der
     Überschrift – mit allen Aktionen, die die Rolle am Rechner als Knöpfe und Untermenüs hat; die Statusfilter auf
     „Prüfungen“ und Ordner und Titel im Archiv der Prüfdurchgänge stehen zugeklappt hinter „Filter (n)“, im Ordner steht
     „Filter (n)“ neben der Abschnittsüberschrift.
     Die erste Listenzeile auf „Prüfungen“ und „Bestand“ steht damit höher (gemessen, Grenzen unten).
F19  Eine Suchposition: am Rechner rechts in der Reiterzeile (auch die Suche des Katalogs), als Schublade in der
     Suchzeile direkt unter den Reitern.
F20  Katalog: Die Variante steht in der Liste im fetten Link des Namens, auf der Produktseite in der Schrift der
     Überschrift.
A9   Kontrast: Links und Textknöpfe auf hellen Flächen der Materialablage mindestens 4,5 : 1 (gemessen, auch „✕“ der
     Ordnerleiste und der markierte Suchtext in den Vorschlägen).
A11  select.fp-art im Prüfformular-Editor hat einen Namen („Art von Prüfpunkt n“).
     Häkchen der Mehrfachauswahl: mit der Maus 24 × 24 px Trefffläche (unsichtbare Fläche, Layout unverändert).

1. Statisch: Quelltext und CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung): 375 × 812 und 768 × 1024
Touch, 1280 × 900 Maus; je Materialwart, Prüfer und Material-Verwaltung; keine Konsolenfehler, kein waagerechter
Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "/api/material"


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def block(css, kopf):
    """Der Inhalt aller Blöcke, die mit kopf beginnen (etwa „@media not (pointer: coarse) {“)."""
    out, i = [], 0
    while True:
        i = css.find(kopf, i)
        if i < 0:
            return "\n".join(out)
        tiefe, j = 0, css.index("{", i)
        for k in range(j, len(css)):
            tiefe += {"{": 1, "}": -1}.get(css[k], 0)
            if tiefe == 0:
                out.append(css[j + 1:k])
                i = k
                break


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    # F18: Reiter rollen, statt umzubrechen.
    nav = js[js.index("function navAnordnen"):js.index("function navAnordnen") + 1600]
    assert 'matNav.classList.remove("eng", "enger");' in nav and "umbruch" not in nav
    assert ".mat-nav.umbruch" not in css
    assert 'aktiv && reiter.scrollWidth > reiter.clientWidth' in nav and "rollHinweis();" in nav
    # F18: „Mehr“ aus der Knopfzeile des Seitenkopfs, von selbst für jede Ansicht.
    assert 'const KOPF_SAMMELN = "a.btn.secondary[href], button.btn.secondary, details.menue";' in js
    assert "function kopfMehr()" in js and ".observe(inhalt, { childList: true, subtree: true });" in js
    assert 'reihe.classList.toggle("mat-kopf-zu", teile.length >= 2);' in js
    assert '.replace(\'<details class="menue mat-menue">\', \'<details class="menue mat-menue mat-kopf-mehr">\')' in js
    mehr = block(css, "@container mat-seite (max-width: 600px) {")
    assert ".btn-row.mat-kopf-zu > :is(a.btn.secondary, button.btn.secondary, details.menue):not(.mat-kopf-mehr) { display: none; }" in mehr
    assert ".btn-row.mat-kopf-zu > .mat-kopf-mehr { display: inline-block; }" in mehr
    assert ".btn-row > .mat-kopf-mehr { display: none; }" in css
    # F18: Filter auf „Prüfungen“ zugeklappt, im Ordner neben der Überschrift.
    assert 'data-act="filter-klappe"' in js and 'aria-controls="pr-filter"' in js and '${gesetzt ? "Filter (1)" : "Filter"}' in js and "kopfVorn: filterKnopf })}" in js
    assert ".mat-filterklappe:not(.offen) > :is(.mat-filter, .mat-dg-filter) { display: none; }" in mehr
    assert 'data-act="dg-filter-klappe" aria-expanded="false" aria-controls="dg-filter"' in js
    assert '<div class="mat-artikelliste-kopf"><h2 id="mat-artikel-titel" tabindex="-1">' in js and "${zeigeFilter ? filterKnopf : \"\"}</div>" in js
    # F19: eigene Suchzeile von Katalog und Prüfformularen breit in der Reiterzeile.
    assert "function eigeneSucheSetzen(schmal)" in js and "else umhaengen(zeile, matNav, false);" in js
    assert ".mat-nav > .mat-suchzeile-kopf { position: static;" in css
    # F20: Variante im Link bzw. in der Überschrift.
    assert '<strong>${nameHtml(x, true)}${varianteHtml(x)}</strong></a>${artNrKurz(x.article_no)}' in js
    assert '<h1>${nameHtml(p)}${varianteHtml(p)} ${demoMarke(p.demo)}' in js
    assert ".mat-zusatz.mat-variante { font-weight: inherit; color: inherit; }" in css
    # A9: Kontrast in material.css (app.css baut Paket I).
    assert ".mat-vorschlaege mark { background: var(--gelb); color: var(--anthrazit);" in css
    # Seit dem Maßnahmenplan vom 08.12.2026 (Phase 1) sind Links, Textknöpfe und die Inventarnummer Anthrazit – keine
    # dunkelroten Sonderregeln auf Flächen mehr.
    assert ".mat-side .lnk," not in css and ".mv-inv mark" not in css and ".mv-inv { color: var(--anthrazit);" in css
    # A11: Name an der Art (und am Soll) jedes Prüfpunkts.
    assert '<select class="fp-art" aria-label="Art von Prüfpunkt ${nr}">' in js
    assert '<select class="fp-soll" aria-label="Soll von Prüfpunkt ${nr}">' in js and 'placeholder="optional" aria-label="Soll von Prüfpunkt ${nr}">' in js
    # Häkchen: nur mit der Maus eine 24-px-Fläche, am Finger unverändert 44 px.
    maus = block(css, "@media not (pointer: coarse) {")
    assert "td.mat-wahlspalte .mat-wahl-feld::before, th.mat-wahlspalte .mat-wahl-feld::before { content: \"\"; position: absolute;" in maus
    assert "width: 24px; height: 24px; transform: translate(-50%, -50%); }" in maus
    assert "min-width: 44px; min-height: 44px; margin: -8px -4px; }" in css
    # Keine Hover-Regel außerhalb von (hover: hover) and (pointer: fine) im neuen Teil, keine Farbe ohne Token.
    neu = css[css.index("/* Die Suche des Katalogs und der Prüfformulare am Rechner"):css.index("/* Am Telefon steht im Prüfformular keine Suche")]
    assert ":hover" not in neu and not re.search(r"#[0-9a-fA-F]{3,6}\b", neu)
    print("Statisch bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

GERAETE = ((375, 812, True), (768, 1024, True), (1280, 900, False))
ROLLEN = ("materialwart", "pruefer", "matverwaltung")

# Die Aktionen des Seitenkopfs: am Rechner die sichtbaren grauen Knöpfe, Links und die Einträge ihrer Untermenüs; am
# Telefon die Einträge von „Mehr“ (und was daneben sichtbar bleibt).
AKTIONEN = r"""(() => {
  const text = (el) => { if (el.getAttribute('aria-label') && !el.matches('summary')) return el.getAttribute('aria-label');
    const k = el.cloneNode(true); k.querySelectorAll('[aria-hidden="true"], [hidden]').forEach((x) => x.remove());
    k.querySelectorAll('.mat-meldezahl').forEach((x) => { x.textContent = x.textContent.trim() ? ` (${x.textContent.trim()})` : ''; });
    return k.textContent.replace(/\s+/g, ' ').trim(); };
  const ziel = (el) => (el.dataset.act ? `[${el.dataset.act}]` : '') + (el.getAttribute('href') && el.getAttribute('href') !== '#' ? ' → ' + el.getAttribute('href') : '');
  const eintrag = (el) => { const s = el.querySelector(':scope > strong'); return (s ? text(s) : text(el)) + ziel(el); };
  const reihe = document.querySelector('#mat-inhalt .page-head > .btn-row, #mat-inhalt .page-head > .mat-ordnertitel > .btn-row');
  if (!reihe) return { reihe: false };
  const sicht = (e) => e.getClientRects().length > 0;
  const mehr = reihe.querySelector(':scope > .mat-kopf-mehr');
  const knoepfe = [...reihe.children].filter((e) => sicht(e) && e !== mehr);
  const flach = knoepfe.flatMap((e) => (e.matches('details.menue') ? [...e.querySelectorAll(':scope > .menue-liste > :is(a, button)')].map(eintrag) : [eintrag(e)]));
  return { reihe: true, mehrSichtbar: Boolean(mehr && sicht(mehr)),
           mehr: mehr ? [...mehr.querySelectorAll(':scope > .menue-liste > :is(a, button)')].map(eintrag) : [],
           sichtbar: flach, sichtbarKnoepfe: knoepfe.map((e) => e.className) };
})()"""

LAGE = r"""(() => {
  const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return { l: b.left, r: b.right, o: b.top + scrollY, u: b.bottom + scrollY, h: b.height, w: b.width }; };
  const sicht = (e) => e && e.getClientRects().length > 0;
  const nav = document.querySelector('.mat-nav'), reiter = document.querySelector('.mat-reiter');
  const tabs = [...reiter.querySelectorAll('a')].map((a) => { const b = a.getBoundingClientRect(), rr = reiter.getBoundingClientRect();
    const t = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
    return { name: a.dataset.nav, aktiv: a.classList.contains('aktiv'), oben: Math.round(b.top), h: b.height,
             imBild: b.left >= rr.left - 1 && b.right <= rr.right + 1, trifft: Boolean(t && (t === a || a.contains(t))) }; });
  const feld = [...document.querySelectorAll('.mat-nav input[type=search], .mat-suchzeile input[type=search]')].find(sicht);
  const zeile = feld ? feld.closest('.mat-nav, .mat-suchzeile') : null;
  const erste = (sel) => { const e = [...document.querySelectorAll(sel)].find(sicht); return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null; };
  return { nav: r(nav), h1: r(document.querySelector('#mat-inhalt h1')), kopf: r(document.querySelector('#mat-inhalt .page-head')),
           tabs, reiterRollt: reiter.scrollWidth - reiter.clientWidth, maske: getComputedStyle(reiter).maskImage || getComputedStyle(reiter).webkitMaskImage,
           rolltRechts: reiter.classList.contains('rollt-rechts'),
           feld: r(feld), feldIn: zeile ? (feld.closest('.mat-nav') ? 'nav' : 'suchzeile') : null, zeile: r(zeile),
           suche: r(feld ? feld.closest('form, .mat-suchzeile-kopf') : null),
           ersteListe: erste('#mat-inhalt table.list tbody tr, #mat-inhalt ul.mat-baum > li'), zuPruefen: erste('#pr-liste table.list tbody tr'),
           seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth };
})()"""

KONTRAST = r"""(() => {
  const parse = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return [0, 0, 0, 0]; const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const mix = (o, u) => { const a = o[3]; return [o[0] * a + u[0] * (1 - a), o[1] * a + u[1] * (1 - a), o[2] * a + u[2] * (1 - a), 1]; };
  const grund = (el) => { const s = []; for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c[3] > 0) { s.push(c); if (c[3] >= 1) break; } }
    let bg = [255, 255, 255, 1]; for (let i = s.length - 1; i >= 0; i--) bg = mix(s[i], bg); return bg; };
  const out = [];
  for (const e of document.querySelectorAll('a, button, summary, .lnk, [role="menuitem"], mark, a *, button *, summary *')) {
    if (!e.getClientRects().length || e.closest('[hidden], [inert], details:not([open]) > :not(summary), dialog:not([open]), .bauchbinde, header, .einfuehrung-angebot')) continue;
    const eigen = [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join('').trim();
    const t = e.matches('a, button, summary, .lnk, [role="menuitem"]') ? eigen || (e.innerText || '').trim() : eigen;
    const cs = getComputedStyle(e);
    if (!t || cs.visibility === 'hidden' || +cs.opacity === 0) continue;
    const bg = grund(e), fg = mix(parse(cs.color), bg);
    const a = lum(fg), b = lum(bg), q = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const gross = parseFloat(cs.fontSize) >= 24 || (parseFloat(cs.fontSize) >= 18.66 && +cs.fontWeight >= 700);
    if (q < (gross ? 3 : 4.5)) out.push({ text: t.slice(0, 30), klasse: String(e.className).slice(0, 40), q: Math.round(q * 100) / 100,
      fg: cs.color, bg: bg.slice(0, 3).map(Math.round).join(',') });
  }
  return out;
})()"""


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def aufbauen(u):
    """Katalog mit Varianten, Prüfformular, eine Gliederung mit Unterordner und Artikeln; der Prüfer liest und prüft dort."""
    from test_material import katalog_grund, neuer_artikel
    from test_material_formular_pool import pool_neu
    ids = katalog_grund(u.adm)
    for modell, beschr, nr in (("HMS Gamma | Platzhalter-Variante", "", "HG-1"), ("HMS Gamma", "Platzhalter-Bemerkung", "HG-2")):
        r = u.adm.post(f"{API}/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk", "model": modell,
                                               "description": beschr, "article_no": nr, "material_kind": "metall_hardware",
                                               "interval_months": 12})
        assert r.status_code == 201, r.get_json()
        ids[nr] = r.json["produkt"]["id"]
    _, ids["version"] = pool_neu(u.adm, ids["karabiner"], "Platzhalter Formular")
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter-Unterordner", "kind": "standort", "parent_id": gid})
    assert r.status_code == 201, r.get_json()
    unter = r.json["ordner"]["id"]
    for n in range(3):
        neuer_artikel(u.adm, ids["hms"], gid, serial_no=f"PLATZHALTER-{n}")
    neuer_artikel(u.adm, ids["HG-1"], unter, serial_no="PLATZHALTER-U")
    for recht in ("lesen", "pruefen"):
        u.sql("INSERT INTO mat_folder_grant (folder_id, user_id, permission, valid_until, granted_by, created_at) "
              "VALUES (?, ?, ?, NULL, 1, datetime('now'))", (gid, u.ids["pruefer"], recht))
    ids["gid"] = gid
    return ids


def seiten(ids):
    return [("Übersicht", "/materialablage", "document.querySelector('#mat-inhalt h1')"),
            ("Prüfungen", "/materialablage/pruefungen", "document.querySelector('#pr-liste table, #pr-liste .leerzustand')"),
            ("Bestand", "/materialablage/bestand", "document.querySelector('#mat-inhalt .mat-baum, #mat-inhalt .leerzustand')"),
            ("Ordner", f"/materialablage/ordner/{ids['gid']}", "document.querySelector('#mat-artikel-titel')"),
            ("Katalog", "/materialablage/katalog", "document.querySelector('#kat-liste table')")]


# Obergrenzen der ersten Listenzeile am Telefon (375 × 812; die Testdaten haben weder laufende Durchgänge noch offene
# Prüfungen) – mit denselben Daten auf origin/main 7c3d27f gemessen: Prüfungen 827 (Materialwart), 766 (Prüfer), 875
# (Material-Verwaltung), Bestand 283, 283, 385; nachher 594, 542, 594 bzw. 263.
GRENZE = {"Prüfungen": 620, "Bestand": 270}


def je_seite(u, ids, breite, hoehe, touch, rolle, rechner):
    s = u.seite(rolle, breite, hoehe, touch, angebot=False)
    erg = {}
    try:
        for titel, pfad, warten in seiten(ids):
            wo = (rolle, breite, titel)
            s.oeffnen(pfad, warten=0.8)
            assert da(s, warten), wo
            s.b.warten(0.4)
            ohne_angebot(s)
            m = s.js(LAGE)
            erg[titel] = m
            # Reiter: eine Zeile, der aktive im Bild und treffbar; am Finger 44 px hoch.
            assert len({t["oben"] for t in m["tabs"]}) == 1, (wo, m["tabs"])
            aktiv = [t for t in m["tabs"] if t["aktiv"]]
            assert len(aktiv) == 1 and aktiv[0]["imBild"] and aktiv[0]["trifft"], (wo, m["tabs"])
            assert not touch or all(t["h"] >= 44 for t in m["tabs"]), (wo, m["tabs"])
            if m["reiterRollt"] > 1:
                assert m["rolltRechts"] or any(not t["imBild"] for t in m["tabs"][:1]), (wo, "kein Randhinweis")
                assert m["maske"] and m["maske"] != "none", (wo, m["maske"])
            assert m["seitlich"] <= 0, (wo, "waagerecht")
            # F19: eine Stelle für die Suche – breit rechts in der Reiterzeile, schmal in der Zeile direkt darunter.
            assert m["feld"], (wo, "keine Suche")
            if breite >= 1024:
                # rechts bündig mit der Reiterzeile (die Nummernsuche samt Knopf „Suchen“)
                assert m["feldIn"] == "nav" and abs(m["suche"]["r"] - m["nav"]["r"]) <= 2 and m["feld"]["o"] < m["nav"]["u"], (wo, m)
            else:
                assert m["feldIn"] == "suchzeile" and m["nav"]["u"] - 12 <= m["zeile"]["o"] <= m["h1"]["o"], (wo, m)
                assert m["feld"]["w"] >= 200, (wo, m["feld"])
            # F18: Aktionen des Kopfs – schmal alle in „Mehr“ (dieselben wie am Rechner), breit als Knöpfe.
            a = s.js(AKTIONEN)
            if a["reihe"]:
                if breite >= 1024:
                    rechner[(rolle, titel)] = a["sichtbar"]
                    rechner[(rolle, titel, "teile")] = len(a["sichtbarKnoepfe"])
                    assert not a["mehrSichtbar"], (wo, a)
                elif breite <= 600 and rechner.get((rolle, titel, "teile"), 0) >= 2:
                    assert a["mehrSichtbar"] and not a["sichtbar"], (wo, a)
                    assert a["mehr"] == rechner[(rolle, titel)], (wo, a["mehr"], rechner[(rolle, titel)])
                elif breite <= 600:
                    # Ein einzelner Knopf oder ein einzelnes Untermenü bleibt, wie es ist (kein „Mehr“ um ein Menü).
                    assert not a["mehrSichtbar"] and a["sichtbar"] == rechner.get((rolle, titel), []), (wo, a)
            # Kopf in einer Zeile (Überschrift und „Mehr“), wo die Überschrift kurz ist.
            if breite <= 600 and titel in ("Prüfungen", "Bestand", "Katalog", "Übersicht"):
                assert m["kopf"]["h"] <= 62, (wo, m["kopf"])
            if breite <= 600 and titel in GRENZE:
                erste = m["zuPruefen"] if titel == "Prüfungen" else m["ersteListe"]
                assert erste is not None and erste <= GRENZE[titel], (wo, erste)
            print(f"  {rolle} {breite}: {titel} erste Zeile {m['ersteListe']} (zu prüfen {m['zuPruefen']}), Kopf {m['kopf']['h']:.0f}, Reiter {m['nav']['h']:.0f}")
            s.sammeln()
            assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()
    return erg


def mehr_bedienen(u):
    """375 Touch, Material-Verwaltung: „Mehr“ auf „Prüfungen“ öffnen, „Prüfdurchgang anlegen“ öffnet den Dialog, Esc gibt
    den Fokus an „Mehr“ zurück; Statusfilter auf- und zuklappen, Filter wählen und zurücksetzen."""
    s = u.seite("matverwaltung", 375, 812, True, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.8)
        assert da(s, "document.querySelector('#pr-liste table')")
        s.b.warten(0.4)
        ohne_angebot(s)
        groesse = s.js("(() => { const b = document.querySelector('.mat-kopf-mehr > summary').getBoundingClientRect(); return [b.width, b.height]; })()")
        assert groesse[0] >= 44 and groesse[1] >= 44, groesse
        assert s.klick(".mat-kopf-mehr > summary") is None
        assert da(s, "document.querySelector('.mat-kopf-mehr[open]')")
        assert s.klick('.mat-kopf-mehr [data-act="runde"]') is None
        assert da(s, "document.querySelector('#dlg[open] #rd-titel')"), "Dialog Prüfdurchgang"
        s.taste()
        assert da(s, "!document.querySelector('#dlg[open]')")
        assert da(s, "document.activeElement && document.activeElement.matches('.mat-kopf-mehr > summary')"), s.js("document.activeElement.outerHTML.slice(0, 80)")
        # Filter: zugeklappt, „Filter“ ohne Zahl; auf, „neu“ – „Filter (1)“, bleibt offen, Fokus am Filter, ein Satz sagt,
        # was gefiltert ist; „Filter zurücksetzen“.
        zu = s.js("(() => { const k = document.querySelector('[data-act=\"filter-klappe\"]'); return [k.getAttribute('aria-expanded'), k.textContent.trim(), document.querySelector('#pr-filter').getClientRects().length, k.getBoundingClientRect().height]; })()")
        assert zu[:3] == ["false", "Filter", 0] and zu[3] >= 44, zu
        assert s.klick('[data-act="filter-klappe"]') is None
        assert da(s, "document.querySelector('#pr-filter').getClientRects().length && document.querySelector('[data-act=\"filter-klappe\"]').getAttribute('aria-expanded') === 'true'")
        assert s.klick('#pr-filter [data-f="neu"]') is None
        assert da(s, "document.querySelector('[data-act=\"filter-klappe\"]').textContent.trim() === 'Filter (1)'")
        assert s.js("document.querySelector('#pr-filter').getClientRects().length > 0 && document.activeElement.dataset.f === 'neu'")
        assert s.js("document.querySelector('.mat-filterklappe-stand').textContent.replace(/\\s+/g, ' ').trim()") == "Gefiltert: Status „neu (Eingangsprüfung)“ – Filter zurücksetzen"
        # „Filter“ steht in der Zeile von „Sortieren nach“.
        z = s.js("(() => { const f = document.querySelector('.mat-filterklappe-knopf').getBoundingClientRect(), w = document.querySelector('.mat-sortwahl select').getBoundingClientRect(); return [f.top, f.bottom, w.top, w.bottom]; })()")
        assert z[2] < z[1] and z[0] < z[3], z
        assert s.klick('.mat-filterklappe-stand .lnk') is None
        assert da(s, "document.querySelector('[data-act=\"filter-klappe\"]').textContent.trim() === 'Filter' && !document.querySelector('.mat-filterklappe-stand')")
        # Archiv der Prüfdurchgänge: Ordner und Titel zugeklappt hinter „Filter (n)“.
        s.oeffnen("/materialablage/durchgaenge?q=Platzhalter", warten=0.8)
        assert da(s, "document.querySelector('[data-act=\"dg-filter-klappe\"]')")
        assert s.js("[document.querySelector('[data-act=\"dg-filter-klappe\"]').textContent.trim(), document.querySelector('#dg-filter').getClientRects().length]") == ["Filter (1)", 0]
        assert s.klick('[data-act="dg-filter-klappe"]') is None
        assert da(s, "document.querySelector('#dg-filter').getClientRects().length && document.activeElement.id === 'dg-ordner'")
        # Ordner: „Filter“ in der Zeile der Abschnittsüberschrift.
        gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
        s.oeffnen(f"/materialablage/ordner/{gid}", warten=0.8)
        assert da(s, "document.querySelector('#mat-artikel-titel')")
        z = s.js("(() => { const h = document.querySelector('#mat-artikel-titel').getBoundingClientRect(), f = document.querySelector('.mat-filter-auf').getBoundingClientRect(); return [h.top, h.bottom, f.top + f.height / 2, f.height]; })()")
        assert z[0] <= z[2] <= z[1] + 12 and z[3] >= 44, z
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("matverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.8)
        assert da(s, "document.querySelector('#pr-liste table')")
        assert s.js("!document.querySelector('[data-act=\"filter-klappe\"]').getClientRects().length && document.querySelector('#pr-filter').getClientRects().length > 0")
        s.oeffnen("/materialablage/durchgaenge", warten=0.8)
        assert da(s, "document.querySelector('#dg-filter')")
        assert s.js("!document.querySelector('[data-act=\"dg-filter-klappe\"]').getClientRects().length && document.querySelector('#dg-filter').getClientRects().length > 0")
    finally:
        s.schliessen()


def variante(u, ids):
    """F20: In der Katalogliste steht die Variante im fetten Link, auf der Produktseite in der Schrift der Überschrift."""
    s = u.seite("materialwart", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/materialablage/katalog", warten=0.8)
        assert da(s, "document.querySelector('#kat-liste table')")
        for nr, wort in (("HG-1", "Platzhalter-Variante"), ("HG-2", "Platzhalter-Bemerkung")):
            m = s.js(f"""(() => {{ const a = document.querySelector('#kat-liste a[href="/materialablage/katalog/produkt/{ids[nr]}"]');
              const v = a.querySelector('.mat-variante'), n = a.querySelector('strong');
              const cv = getComputedStyle(v), cn = getComputedStyle(n);
              return [a.textContent.replace(/\\s+/g, ' ').trim(), v.textContent, cv.color === cn.color, cv.fontWeight === cn.fontWeight, +cv.fontWeight,
                      cv.fontSize === cn.fontSize, v.classList.contains('muted')]; }})()""")
            assert m[0] == f"HMS Gamma {wort}" and m[1] == wort and m[2] and m[3] and m[4] >= 700 and m[5] and not m[6], m
        s.oeffnen(f"/materialablage/katalog/produkt/{ids['HG-1']}", warten=0.8)
        assert da(s, "document.querySelector('#mat-inhalt h1 .mat-variante')")
        m = s.js("""(() => { const h = document.querySelector('#mat-inhalt h1'), v = h.querySelector('.mat-variante');
          const ch = getComputedStyle(h), cv = getComputedStyle(v); return [v.textContent, cv.color === ch.color, cv.fontWeight === ch.fontWeight, cv.fontSize === ch.fontSize]; })()""")
        assert m == ["Platzhalter-Variante", True, True, True], m
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def kontrast(u, ids):
    """A9: Auf allen geprüften Seiten kein Link oder Textknopf unter 4,5 : 1 (groß: 3 : 1) – mit offener Ordnerleiste
    (Schublade, „✕“), im Kopf einer Kategorie, mit ausgewähltem Häkchen und mit den Vorschlägen der Nummernsuche."""
    for breite, touch in ((1280, False), (375, True)):
        s = u.seite("matverwaltung", breite, 900, touch, angebot=False)
        try:
            for pfad, schritt in (("/materialablage", None), (f"/materialablage/ordner/{ids['gid']}", "wahl"),
                                  (f"/materialablage/katalog?kategorie={ids['karabiner']}", None), ("/materialablage/pruefungen", "suche"),
                                  (f"/materialablage/katalog/produkt/{ids['HG-1']}", None)):
                s.oeffnen(pfad, warten=1.0)
                assert da(s, "document.querySelector('#mat-inhalt h1')"), pfad
                s.b.warten(0.5)
                ohne_angebot(s)
                if touch and s.js("!!document.querySelector('#mat-side-auf') && getComputedStyle(document.querySelector('#mat-side-auf')).display !== 'none'"):
                    s.js("document.querySelector('#mat-side-auf').click(); true")
                    s.b.warten(0.5)
                    zu = s.js("(() => { const z = document.querySelector('#mat-side-zu'); return z.getClientRects().length ? getComputedStyle(z).color : null; })()")
                    assert zu == "rgb(87, 87, 86)", (pfad, zu)          # Anthrazit wie jeder Textknopf (seit 08.12.2026)
                if schritt == "wahl" and not touch:
                    s.js("(() => { const c = document.querySelector('.mat-wahl-art'); c.click(); return true; })()")
                if schritt == "suche":
                    s.js("(() => { const i = [...document.querySelectorAll('.mat-suche input')].find((x) => x.getClientRects().length); i.focus(); i.value = 'PLATZHALTER'; i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()")
                    assert da(s, "document.querySelector('#mat-vorschlaege mark')"), "Vorschläge"
                    s.js("(() => { const i = document.querySelector('.mat-suche input'); i.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true })); return true; })()")
                    s.b.warten(0.3)
                schlecht = s.js(KONTRAST)
                assert not schlecht, (breite, pfad, schlecht)
                s.sammeln()
                assert not s.fehler, (breite, pfad, s.fehler)
        finally:
            s.schliessen()


def editor(u, ids):
    """A11: Jede Auswahl „Art“ im Prüfformular-Editor hat einen eigenen Namen."""
    s = u.seite("matverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/katalog/formular/{ids['version']}", warten=0.8)
        assert da(s, "document.querySelector('select.fp-art')")
        namen = s.js("[...document.querySelectorAll('select.fp-art')].map((e) => e.getAttribute('aria-label'))")
        assert namen and all(n and n.startswith("Art von Prüfpunkt ") for n in namen) and len(set(namen)) == len(namen), namen
        # Der Name im Zugänglichkeitsbaum (Chromium).
        knoten = s.b.rufen("DOM.getDocument")["root"]["nodeId"]
        sel = s.b.rufen("DOM.querySelector", nodeId=knoten, selector="select.fp-art")["nodeId"]
        ax = s.b.rufen("Accessibility.getPartialAXTree", nodeId=sel, fetchRelatives=False)["nodes"][0]
        assert ax["name"]["value"] == namen[0], ax.get("name")
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


HAKEN = r"""(() => [...document.querySelectorAll('td.mat-wahlspalte .mat-wahl-feld, th.mat-wahlspalte .mat-wahl-feld')].filter((e) => e.getClientRects().length).map((l) => {
  const i = l.querySelector('input'), b = i.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2, z = l.closest('tr').getBoundingClientRect();
  const daneben = [[0, 0], [-11, 0], [11, 0], [0, -11], [0, 11], [-11, -11], [11, 11], [-11, 11], [11, -11]].filter(([dx, dy]) => {
    const t = document.elementFromPoint(x + dx, y + dy); return !(t && (t === l || l.contains(t))); });
  return { kasten: [b.left, b.top + scrollY, b.width, b.height].map((v) => Math.round(v * 2) / 2), zeile: [z.top + scrollY, z.height].map((v) => Math.round(v * 2) / 2), daneben };
}))()"""
HAKEN_ALT = """.mat-wahl-feld::before { content: none !important; } .mat-wahl-feld, .mat-wahl-feld input { position: static !important; }"""


def haken(u, ids):
    """Häkchen der Mehrfachauswahl (Ordner, Materialwart): mit der Maus trifft ein Klick auf jede Stelle eines Quadrats von
    22 px um das Kästchen das Häkchen; Kästchen und Zeilen stehen wie ohne die Fläche. Am Finger 44 px."""
    s = u.seite("materialwart", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/ordner/{ids['gid']}", warten=0.8)
        assert da(s, "document.querySelector('.mat-wahl-art')")
        jetzt = s.js(HAKEN)
        assert len(jetzt) >= 4 and all(not h["daneben"] for h in jetzt), jetzt
        s.js(f"(() => {{ const st = document.createElement('style'); st.textContent = {json.dumps(HAKEN_ALT)}; document.head.append(st); return true; }})()")
        vorher = s.js(HAKEN)
        assert [h["kasten"] for h in jetzt] == [h["kasten"] for h in vorher] and [h["zeile"] for h in jetzt] == [h["zeile"] for h in vorher], (jetzt, vorher)
        assert all(h["daneben"] for h in vorher), "ohne Fläche träfe schon die Mitte nicht daneben"
        # Ein Klick neben das Kästchen (8 px rechts unten) wählt den Artikel.
        s.js("document.querySelector('style:last-of-type').remove(); true")
        p = s.js("(() => { const i = document.querySelector('.mat-wahl-art'); i.scrollIntoView({ block: 'center' }); const b = i.getBoundingClientRect(); return [b.left + b.width / 2 + 9, b.top + b.height / 2 + 9]; })()")
        for art in ("mouseMoved", "mousePressed", "mouseReleased"):
            s.b.rufen("Input.dispatchMouseEvent", type=art, x=p[0], y=p[1], button="left", clickCount=1)
        assert da(s, "document.querySelector('.mat-wahl-art').checked"), "Klick neben das Kästchen"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("materialwart", 375, 812, True, angebot=False)
    try:
        s.oeffnen(f"/materialablage/ordner/{ids['gid']}", warten=0.8)
        assert da(s, "document.querySelector('.mat-wahl-art')")
        g = s.js("[...document.querySelectorAll('.mat-wahl-feld')].filter((e) => e.getClientRects().length).map((e) => e.getBoundingClientRect().height)")
        assert g and all(h >= 44 for h in g), g
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        ids = aufbauen(u)
        rechner = {}
        for breite, hoehe, touch in sorted(GERAETE, key=lambda g: -g[0]):     # erst am Rechner: die Aktionen je Rolle
            for rolle in ROLLEN:
                je_seite(u, ids, breite, hoehe, touch, rolle, rechner)
        assert rechner[("matverwaltung", "Prüfungen")] == ["Echtheit prüfen → /materialablage/pruefen", "Prüfdurchgang anlegen[runde]",
                                                         "Abgeschlossene Prüfdurchgänge → /materialablage/durchgaenge"], rechner
        print("F18/F19 Reiter, Suche, Mehr bestanden.")
        mehr_bedienen(u)
        print("F18 Mehr und Filter bedient.")
        variante(u, ids)
        print("F20 Variante bestanden.")
        kontrast(u, ids)
        print("A9 Kontrast bestanden.")
        editor(u, ids)
        print("A11 Name von select.fp-art bestanden.")
        haken(u, ids)
        print("Häkchen 24 px bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
