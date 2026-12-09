"""Maßnahmenplan Phase 3 nach Critique und Audit vom 04.12.2026, Paket E – Ziele und Tabellen:
python tests/test_plan_p3_ziele.py  oder  pytest tests/test_plan_p3_ziele.py

A4  Mit der Maus ist jede Tippfläche dieser Art mindestens 24 × 24 px groß (WCAG 2.2, 2.5.8): Klappzeichen, „+“ und „⋯“
    im Seitenbaum der Strömipedia und im Ordnerbaum der Materialablage, Klappzeichen der Übersicht, Sortierknöpfe der
    Materialablage und der Wiki-Tabellen, das Info-„i“, „Angaben zur Seite“ und das Datum unter den Häkchen der
    Riegenkarten. Gemessen mit getBoundingClientRect und per elementFromPoint (ein Klick auf jede Stelle eines
    Quadrats von 24 px um die Mitte trifft den Knopf); das Layout steht wie vorher (Fingerabdruck mit den alten Maßen
    verglichen), am Finger gelten die 44-px-Regeln unverändert.
A5  Ankerplätze: Der Knopf eines Bilderstapels (Cluster) heißt „12 Bilder in 3 Alben – heranzoomen“ (bzw.
    „auffächern“, wenn alle Bilder auf einem Punkt liegen); Enter und Leertaste lösen ihn aus.
A6  Jede Kopfzelle hat scope: Spaltenköpfe „col“, Zeilenköpfe „row“ (bzw. colgroup/rowgroup) – in den Quellen (kein <th
    ohne scope) und gerendert in Chromium auf einer Wiki-Seite mit Tabelle (auch rohem HTML ohne <thead>), in Listen der
    Materialablage, in der Leitstelle und in den Tabellen der Riegenkarten.

1. Statisch: Quelltext und CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung): 1280 × 900 Maus, 1024 × 768
und 360 × 780 Touch; keine Konsolenfehler, kein waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle
Inhalte sind Platzhalter."""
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


def maus_bloecke(css):
    """Der Inhalt aller Blöcke „@media not (pointer: coarse) { … }“ (die Maus-Regeln von A4)."""
    out, i = [], 0
    while True:
        i = css.find("@media not (pointer: coarse) {", i)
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

# Quellen, in denen Tabellen entstehen (Vorlagen, Skripte, Python); vendor/ (Toast UI, marked) ist fremder Code – die
# Kopfzellen aus Markdown bekommen ihr scope beim Reinigen (markdown.js, Hook afterSanitizeAttributes).
ENDUNGEN = (".html", ".js", ".py", ".txt")
# Begründete Ausnahmen: (Datei, Stelle) – derzeit keine.
AUSNAHMEN = set()
TH = re.compile(r"<th(?=[\s>]|\$\{)")


def kopfzellen_ohne_scope():
    fehlt = []
    for wurzel, ordner, dateien in os.walk(os.path.join(WURZEL, "app")):
        ordner[:] = [o for o in ordner if o not in ("vendor", "__pycache__")]
        for name in dateien:
            if not name.endswith(ENDUNGEN):
                continue
            pfad = os.path.join(wurzel, name)
            rel = os.path.relpath(pfad, WURZEL)
            with open(pfad, encoding="utf-8") as fh:
                text = fh.read()
            for m in TH.finditer(text):
                tag = text[m.start():text.find(">", m.end()) + 1]
                zeile = text.count("\n", 0, m.start()) + 1
                if not re.search(r'\sscope="(col|row|colgroup|rowgroup)"', tag) and (rel, zeile) not in AUSNAHMEN:
                    fehlt.append(f"{rel}:{zeile}: {tag[:80]}")
    return fehlt


def test_statisch():
    app_css, mat_css, rk_css = lies("app/static/css/app.css"), lies("app/material/static/material.css"), lies("app/static/css/pruefungen.css")
    karte, md, mat = lies("app/static/js/map.js"), lies("app/static/js/markdown.js"), lies("app/material/static/material.js")
    # A6: keine Kopfzelle ohne scope in den Quellen; Zeilenköpfe als „row“; Markdown-Tabellen über den Hook.
    fehlt = kopfzellen_ohne_scope()
    assert not fehlt, "\n".join(fehlt)
    assert 'felder.map((f) => `<tr><th scope="row">${esc(feldName(f, j))}</th>' in mat
    assert '<th scope="row">${t}</th><td>${n}</td>' in mat and '<th colspan="4" scope="rowgroup">' in mat
    assert 'const SCOPE = ["col", "row", "colgroup", "rowgroup"];' in md
    assert 'DOMPurify.addHook("afterSanitizeAttributes", (node) => {' in md
    assert 'node.setAttribute("scope", kopf ? "col" : "row");' in md
    # A4: Maus-Regeln stehen nur außerhalb von pointer: coarse, die Touch-Regeln unverändert.
    maus = maus_bloecke(app_css)
    assert ".tree .tg { width: calc(var(--baum-spalte) + 4px); margin: 0 -2px; position: relative; z-index: 1; }" in maus
    assert ".tree .row-add, .tree .row-menu { width: 24px; height: 24px; margin: -2px 0; }" in maus
    assert ".tree .row-add + .row-menu { margin-left: -2px; }" in maus and ".tree .row:has(> .row-menu) { margin-right: -2px; }" in maus
    assert ".th-sort { display: inline-flex; align-items: center; justify-content: flex-end; width: 24px; height: 24px; }" in maus
    assert ".info-knopf { position: relative; width: 24px; height: 24px; margin: -3px -1px -1px 3px; }" in maus
    assert '.info-knopf::before { content: ""; position: absolute; inset: 0; }' in maus
    assert '.rundknopf::before { content: ""; position: absolute; inset: -2px; }' in maus
    assert ".mat-sort { padding: 2px 0; margin: -2px 0; }" in maus_bloecke(mat_css)
    assert ".mat-ue-klapp { width: 24px; height: 24px; margin: -1px 1px -1px -1px; }" in maus_bloecke(mat_css)
    assert "  .mat-ue-klapp { width: 32px; height: 32px; margin: 0 2px 0 0; }" in mat_css
    assert ".vk .vk-stempel:not(:empty) { display: inline-flex; align-items: flex-start; justify-content: center; min-width: 24px; min-height: 24px;\n    padding-top: 2px; margin: -2px 0 -4.5px; }" in maus_bloecke(rk_css)
    for regel in (".tree .tg { width: 44px; height: 36px; margin: 0 -10px; position: relative; z-index: 1; }",
                  ".tree .row-add, .tree .row-menu { width: 44px; height: 36px; margin-left: 0; }",
                  ".info-knopf { width: 44px; height: 44px; margin: -11px -8px -11px -6px; }",
                  ".th-sort { right: 0; width: 44px; height: 44px; padding: 0; display: inline-flex; align-items: center; justify-content: center; }",
                  ".rundknopf { width: 44px; height: 44px; }"):
        assert regel in app_css, regel
    assert "#mat-inhalt table.list th[aria-sort] .mat-sort { display: flex; width: 100%; min-height: 44px; }" in mat_css
    assert ".mat-ue-klapp { width: 44px; height: 44px; margin: -6px 0 -6px -6px; }" in mat_css
    assert ".vk .vk-stempel { min-width: 44px; justify-content: center; }" in rk_css
    # A5: Name am Knopf des Stapels, Leertaste wie Enter.
    assert "const StapelSymbol = L.DivIcon.extend({" in karte and 'div.setAttribute("aria-label", this.options.name);' in karte
    assert 'const name = `${S.plural(n, "Bild", "Bilder")} in ${S.plural(alben, "Album", "Alben")} – ${tut}`;' in karte
    assert 'return new StapelSymbol({ className: "cluster-marker", html, iconSize: [71, 71], iconAnchor: [33, 33], name });' in karte
    assert 'state.cluster.on("clusterkeypress", (e) => {' in karte
    assert 'state.cluster.fire("click", { layer: e.layer, propagatedFrom: e.layer, originalEvent: e.originalEvent });' in karte
    print("Statisch bestanden.")


def test_leitstelle_scope():
    """Die Nutzerverwaltung (Vorlage admin.html) liefert ihre Spaltenköpfe mit scope."""
    from test_material import make_app
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = app.test_client()
        assert c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        html = c.get("/leitstelle").get_data(as_text=True)
        koepfe = re.findall(r"<th\b[^>]*>", html)
        assert koepfe and all('scope="col"' in k for k in koepfe), koepfe
    print("Leitstelle bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

ZIELE = [".tree .tg", ".tree .row-add", ".tree .row-menu", ".th-sort", ".info-knopf", ".rundknopf", ".mat-sort",
         ".mat-ue-klapp", "button.vk-stempel"]
# Nur der Stempel als Knopf: ohne Stempel steht seit Plan Phase 5b (B10) ein leeres span da – kein Ziel.
# Nur mit unsichtbar vergrößerter Fläche (::before) – gemessen über elementFromPoint, nicht über das Rechteck.
NUR_FLAECHE = {".rundknopf"}

MESSEN = r"""((sels, min, quadrat) => {
  // Unsichtbar klein (1 × 1 px wie „⋯“ an nicht geöffneten Seiten im Seitenbaum am Finger) zählt nicht als Fläche.
  const sicht = (e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && !e.disabled
    && e.getBoundingClientRect().width > 2 && e.getBoundingClientRect().height > 2
    && !e.closest('[inert], [hidden], details:not([open]) > :not(summary)');
  const out = {};
  for (const sel of sels) {
    const els = [...document.querySelectorAll(sel)].filter(sicht);
    if (!els.length) continue;
    out[sel] = els.slice(0, 30).map((e) => {
      let r = e.getBoundingClientRect();
      if (r.top < 70 || r.bottom > innerHeight - 10) { e.scrollIntoView({ block: 'center' }); r = e.getBoundingClientRect(); }
      const x = r.left + r.width / 2, y = r.top + r.height / 2;
      const was = (dx, dy) => { const t = document.elementFromPoint(x + dx, y + dy); return t && (t === e || e.contains(t)) ? '' : `${dx},${dy}→${t ? t.tagName + '.' + String(t.className).slice(0, 30) : '–'}`; };
      const h = quadrat / 2;
      const daneben = [[0, 0], [-h, 0], [h, 0], [0, -h], [0, h], [-h, -h], [h, h], [-h, h], [h, -h]].map(([a, b]) => was(a, b)).filter(Boolean);
      return { w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10, daneben,
               name: (e.getAttribute('aria-label') || e.textContent || '').trim().slice(0, 40) };
    });
  }
  return out;
})"""

# Der Fingerabdruck des Layouts: Lage der Titel, Kopf- und Tabellenzeilen, Zeichen in den Knöpfen. Er muss mit den alten
# Maßen (ALT, als Stilblatt darübergelegt) gleich bleiben – die größeren Flächen verschieben nichts.
FINGERABDRUCK = r"""(() => {
  const r = (x) => { const b = x.getBoundingClientRect(); return [b.left, b.top + scrollY, b.width, b.height].map((v) => Math.round(v * 2) / 2); };
  const text = (e) => { const t = [...e.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim()); if (!t) return null;
    const g = document.createRange(); g.selectNodeContents(t); const b = g.getBoundingClientRect(); return [Math.round(b.left * 2) / 2, Math.round((b.top + scrollY) * 2) / 2]; };
  const alle = (sel, f) => [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length).slice(0, 25).map(f);
  return { titel: alle('.tree .baum-titel, .mat-tree .row > a, .mat-ue-name a', r), koepfe: alle('thead th', r), zeilen: alle('tbody tr', r),
           info: alle('.info', r), ueberschrift: alle('h1, h2', r), kasten: alle('.vk input', r),
           zeichen: alle('.tree .tg svg, .info-knopf svg, .th-sort, .tree .row-add, .tree .row-menu, .vk-stempel, .mat-sort', (e) => e.tagName === 'svg' ? r(e) : text(e)) };
})()"""
ALT = """.tree .tg { width: var(--baum-spalte) !important; margin: 0 !important; position: static !important; }
.tree .row-add, .tree .row-menu { width: 20px !important; height: 20px !important; margin: 0 0 0 2px !important; }
.tree .row { margin-right: 0 !important; }
.th-sort { display: inline-block !important; width: auto !important; height: auto !important; }
.info-knopf { width: 22px !important; height: 22px !important; margin: -2px 0 0 4px !important; }
.mat-sort { padding: 0 !important; margin: 0 !important; }
.mat-ue-klapp { width: 22px !important; height: 22px !important; margin: 0 2px 0 0 !important; }
.vk .vk-stempel { display: inline-block !important; min-width: 0 !important; min-height: 0 !important; padding: 0 !important; margin: 0 !important; }"""

SCOPE = r"""(() => [...document.querySelectorAll('th')].map((th) => {
  const teil = th.parentElement && th.parentElement.parentElement;
  const k = th.cloneNode(true);
  k.querySelectorAll('.th-sort').forEach((b) => b.remove());
  return [teil ? teil.tagName : '', th.getAttribute('scope') || '', k.textContent.trim().slice(0, 30)];
}))()"""


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def wiki(u):
    """Abschnitt › Seite mit Tabelle (sortierbar) › Unterseite; auf der Seite dazu eine rohe HTML-Tabelle ohne <thead>
    (Kopfzeile und Zeilenköpfe)."""
    c = u.adm
    oben = c.post("/api/wiki/pages", json={"title": "Platzhalter Abschnitt", "content": "# Platzhalter\n\nText."}).json["page"]
    tabelle = ("# Tabelle\n\n| Spalte A | Spalte B | Spalte C |\n| --- | --- | --- |\n| 1 | b | x |\n| 2 | a | y |\n| 3 | c | z |\n\n"
               "<table><tr><th>Kopf 1</th><th>Kopf 2</th></tr><tr><th>Zeile 1</th><td>1</td></tr>"
               "<tr><th>Zeile 2</th><td>2</td></tr></table>\n")
    r = c.post("/api/wiki/pages", json={"title": "Platzhalter Tabelle", "content": tabelle, "parent_id": oben["id"]})
    assert r.status_code == 201, r.get_json()
    seite = r.json["page"]
    assert c.post("/api/wiki/pages", json={"title": "Platzhalter Unterseite", "content": "Text", "parent_id": seite["id"]}).status_code == 201
    return seite


def seiten(u):
    """Alle Seiten der Probe: (Rolle, Adresse, Bezeichnung, worauf warten, Reiter/Ansicht anklicken)."""
    import test_pruefungen_matrix as mx
    from mat_welt import plan_grundbestand
    seite = wiki(u)
    gid = plan_grundbestand(u)
    lid, _vids, tids = mx._aufbauen(u)
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": "Platzhalter-Leistung"})
    assert r.status_code == 201, r.get_json()
    pl = r.json["leistung"]["id"]
    for tid, erg in ((tids[0], "bestanden"), (tids[1], "mangelhaft")):
        r = u.adm.post(f"/api/pruefungen/teilnehmer/{tid}/leistungen/{pl}/versuche", json={"ergebnis": erg, "kommentar": "Platzhalter." if erg == "mangelhaft" else "", "nachpruefung": False})
        assert r.status_code == 201, r.get_json()
    return [
        ("wikiverwaltung", f"/stroemipedia/{seite['slug']}", "Strömipedia", "document.querySelector('.wiki-content table .th-sort')", None),
        ("matverwaltung", "/materialablage", "Übersicht", "document.querySelector('#mat-ue .mat-ue-klapp')", None),
        ("matverwaltung", "/materialablage/pruefungen", "Prüfungen", "document.querySelector('#pr-liste .mat-sort')", None),
        ("matverwaltung", f"/materialablage/ordner/{gid}", "Ordner", "document.querySelector('#mat-inhalt .mat-sort')", None),
        ("redakteur", f"/riegenkarten/{lid}#teilnehmer", "Riegenkarten", "document.querySelector('.tn-matrix .vk-stempel.ja')", None),
        ("redakteur", f"/riegenkarten/{lid}#bewertung", "Bewertung", "document.querySelector('[data-act=\"bew-ansicht\"]')", "matrix"),
    ]


def oeffnen(s, pfad, warten, ansicht):
    s.oeffnen(pfad, warten=1.0)
    s.ruhe(1.0)
    ohne_angebot(s)
    assert da(s, warten), pfad
    if ansicht and s.js(f"!!document.querySelector('[data-act=\"bew-ansicht\"][data-a=\"{ansicht}\"]:not(.sel)')"):
        assert s.klick(f'[data-act="bew-ansicht"][data-a="{ansicht}"]') is None
        assert da(s, f"document.querySelector('[data-act=\"bew-ansicht\"][data-a=\"{ansicht}\"].sel')"), ansicht


def maus(u, liste):
    """1280 × 900 Maus: jedes Ziel ≥ 24 × 24 px, ein Klick auf jede Stelle des 24-px-Quadrats trifft es; das Layout steht wie
    mit den alten Maßen; jedes th mit passendem scope."""
    gesehen = set()
    for rolle, pfad, titel, warten, ansicht in liste:
        s = u.seite(rolle, 1280, 900, False, angebot=False)
        try:
            oeffnen(s, pfad, warten, ansicht)
            m = s.js(f"({MESSEN})({json.dumps(ZIELE)}, 24, 22)")
            for sel, ziele in m.items():
                gesehen.add(sel)
                for z in ziele:
                    if sel not in NUR_FLAECHE:
                        assert z["w"] >= 24 and z["h"] >= 24, (titel, sel, z)
                    assert not z["daneben"], (titel, sel, z)
            print(f"  {titel}: " + ", ".join(f"{k} {min(z['w'] for z in v)}×{min(z['h'] for z in v)}" for k, v in m.items()))
            s.js("scrollTo(0, 0); true")
            jetzt = s.js(FINGERABDRUCK)
            s.js(f"(() => {{ const st = document.createElement('style'); st.id = 'alt-masse'; st.textContent = {json.dumps(ALT)}; document.head.append(st); return true; }})()")
            vorher = s.js(FINGERABDRUCK)
            s.js("document.querySelector('#alt-masse').remove(); true")
            for teil in jetzt:
                assert len(jetzt[teil]) == len(vorher[teil]), (titel, teil)
                for a, b in zip(jetzt[teil], vorher[teil]):
                    if a is None or b is None:
                        assert a == b, (titel, teil, a, b)
                        continue
                    # Das Zeichen im Info-Knopf und im Klappzeichen steht höchstens 1 px anders, sonst alles gleich.
                    assert all(abs(x - y) <= 1 for x, y in zip(a, b)), (titel, teil, a, b)
            # A6: jede Kopfzelle mit scope – im Kopf Spalte, im Rumpf Zeile.
            koepfe = s.js(SCOPE)
            assert koepfe, (titel, "keine Kopfzellen")
            for teil, scope, text in koepfe:
                erlaubt = ("col", "colgroup") if teil == "THEAD" else ("row", "rowgroup", "col")
                assert scope in erlaubt, (titel, teil, scope, text)
            if titel == "Strömipedia":
                roh = [k for k in koepfe if k[2] in ("Kopf 1", "Kopf 2", "Zeile 1", "Zeile 2", "Spalte A")]
                assert sorted(roh) == sorted([["THEAD", "col", "Spalte A"], ["TBODY", "col", "Kopf 1"], ["TBODY", "col", "Kopf 2"],
                                              ["TBODY", "row", "Zeile 1"], ["TBODY", "row", "Zeile 2"]]), roh
            assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (titel, "waagerecht")
            # Kein Knopf ragt aus seiner Zeile im Baum, keine Leiste rollt seitwärts (Geräteprüfung, Befund U).
            assert s.js("[...document.querySelectorAll('.tree .row')].every((r) => r.scrollWidth <= r.clientWidth + 1)"), titel
            assert s.js("[...document.querySelectorAll('.wiki-side, .mat-side')].every((r) => r.scrollWidth <= r.clientWidth + 1)"), titel
            s.sammeln()
            assert not s.fehler, (titel, s.fehler)
        finally:
            s.schliessen()
    assert gesehen == set(ZIELE), set(ZIELE) - gesehen


# Am Finger: (Selektor, Mindestbreite, Mindesthöhe) – der Seitenbaum der Strömipedia hat 36 px hohe Zeilen (Ausnahme der
# Designsprache), sonst 44 × 44 px.
FINGER = {".tree .tg": (44, 36), ".tree .row-add": (44, 36), ".tree .row-menu": (44, 36), ".th-sort": (44, 44),
          ".info-knopf": (44, 44), ".rundknopf": (44, 44), ".mat-sort": (44, 44), ".mat-ue-klapp": (44, 44), "button.vk-stempel": (44, 44),
          ".vk-verlauf": (44, 44)}


def finger(u, liste, breite, hoehe):
    for rolle, pfad, titel, warten, ansicht in liste:
        if breite < 760 and titel in ("Riegenkarten", "Bewertung", "Ordner"):
            warten = "document.body"
        s = u.seite(rolle, breite, hoehe, True, angebot=False)
        try:
            oeffnen(s, pfad, warten, ansicht if breite >= 760 else None)
            m = s.js(f"({MESSEN})({json.dumps(list(FINGER))}, 44, 0)")
            for sel, ziele in m.items():
                bmin, hmin = FINGER[sel]
                if sel == ".tree .tg" and "/materialablage" in pfad:
                    hmin = 44
                # Ab 1024 px steht der Seitenbaum fest in der Leiste: 44 px (zweite Folgerunde zu Phase 6).
                if sel.startswith(".tree") and breite >= 1024:
                    hmin = 44
                for z in ziele:
                    assert z["w"] >= bmin and z["h"] >= hmin, (titel, breite, sel, z)
                    assert not z["daneben"], (titel, breite, sel, z)
            print(f"  {titel} {breite} Touch: " + ", ".join(f"{k} {min(z['w'] for z in v)}×{min(z['h'] for z in v)}" for k, v in m.items()))
            # Die Maus-Ränder gelten am Finger nicht.
            st = s.js("(() => { const i = document.querySelector('.info-knopf'); return i ? getComputedStyle(i).margin : null; })()")
            assert st in (None, "-11px -8px -11px -6px"), (titel, st)
            assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (titel, breite, "waagerecht")
            s.sammeln()
            assert not s.fehler, (titel, s.fehler)
        finally:
            s.schliessen()


def ankerplatz_alben(u):
    """Als Redakteur: zwei Alben „Seiltechnik“ (eins mit zwei Bildern mit Position), eins „Gewässer“ mit Position, eins
    „Gewässer“ ohne Position (zählt nicht – es steht nicht auf der Karte)."""
    # Herkunft: test_material_plan_p2.py::alben (bis Dezember 2026; die Datei ist mit dem Umbau „oberflaeche“ fort).
    from test_material import jpeg
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")

    def album(titel, art, orte):
        r = c.post("/api/albums", json={"title": titel, "category": art})
        assert r.status_code == 201, r.get_json()
        aid = r.json["album"]["id"]
        for lat, lon in orte:
            r = c.post(f"/api/albums/{aid}/photos", data={"files": [(jpeg(), "platzhalter.jpg")]},
                       headers={"X-Requested-With": "XMLHttpRequest"}, content_type="multipart/form-data")
            assert r.status_code == 201, r.get_json()
            pid = r.json["photos"][0]["id"]
            if lat is not None:
                assert c.put(f"/api/photos/{pid}", json={"lat": lat, "lon": lon}).status_code == 200
    album("Platzhalter-Wehr Nord", "seil", [(50.70, 7.10), (50.701, 7.101)])
    album("Platzhalter-Steg Süd", "seil", [(50.72, 7.12)])
    album("Platzhalter-Kiesbank", "wasser", [(50.74, 7.14)])
    album("Platzhalter-Ohne Ort", "wasser", [(None, None)])


def chips(u, breite, hoehe, touch):
    """Ankerplätze (Plan Phase 2, F11): Jeder Filter nennt seine Zahl der Alben auf der Karte (normal, Ziffern gleich
    breit; vorgelesen „…, n Alben auf der Karte“), der gewählte ist gedrückt (aria-pressed), eine Suche zieht die Zahlen
    nach; am Finger 44 px hoch."""
    # Herkunft: test_material_plan_p2.py::chips und ::test_statisch (F11 chipZahlen, .chip-zahl) – nicht Materialablage.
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
        f = s.js("(() => { const c = getComputedStyle(document.querySelector('.map-tools .chip .chip-zahl')); return [c.fontWeight, c.fontVariantNumeric]; })()")
        assert f == ["400", "tabular-nums"], (wo, f)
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


def alben(u):
    """Zu den Alben aus ankerplatz_alben (drei mit Position um Bonn) zwei Bilder eines weiteren Albums auf genau einem
    Punkt weit weg – das ergibt einen Stapel zum Heranzoomen und einen zum Auffächern."""
    from test_material import jpeg
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    r = c.post("/api/albums", json={"title": "Platzhalter-Ein Punkt", "category": "seil"})
    assert r.status_code == 201, r.get_json()
    aid = r.json["album"]["id"]
    for _ in range(2):
        r = c.post(f"/api/albums/{aid}/photos", data={"files": [(jpeg(), "platzhalter.jpg")]}, headers={"X-Requested-With": "XMLHttpRequest"},
                   content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        assert c.put(f"/api/photos/{r.json['photos'][0]['id']}", json={"lat": 52.5, "lon": 13.4}).status_code == 200


STAPEL = r"""[...document.querySelectorAll('.cluster-marker')].map((e) => ({ name: e.getAttribute('aria-label'), rolle: e.getAttribute('role'),
  tab: e.tabIndex, zahl: e.querySelector('.count').textContent.trim() }))"""


def taste(s, art):
    """Enter bzw. Leertaste mit Zeichen (keypress) – Leaflet und markercluster hören auf keypress."""
    key, code, kc, text = ("Enter", "Enter", 13, "\r") if art == "Enter" else (" ", "Space", 32, " ")
    s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key=key, code=code, windowsVirtualKeyCode=kc, text=text)
    s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key=key, code=code, windowsVirtualKeyCode=kc)


def stapel(u, touch=False):
    breite, hoehe = (360, 740) if touch else (1280, 900)
    for art in ("Enter", "Leertaste"):
        s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen("/ankerplaetze", warten=1.0)
            assert da(s, "document.querySelectorAll('.cluster-marker').length >= 2"), s.js(STAPEL)
            s.ruhe(1.0)
            ohne_angebot(s)
            st = sorted(s.js(STAPEL), key=lambda x: x["name"])
            assert st == [{"name": "2 Bilder in 1 Album – auffächern", "rolle": "button", "tab": 0, "zahl": "2"},
                          {"name": "4 Bilder in 3 Alben – heranzoomen", "rolle": "button", "tab": 0, "zahl": "4"}], st
            if touch:
                break
            # Heranzoomen: Fokus auf den Stapel um Bonn, Taste – die Karte zoomt hinein (der Stapel zerfällt), der Fokus
            # liegt danach auf der Karte, die Seite rollt nicht.
            assert s.js("(() => { const e = [...document.querySelectorAll('.cluster-marker')].find((x) => x.getAttribute('aria-label').startsWith('4 ')); e.focus(); return document.activeElement === e; })()")
            y = s.js("scrollY")
            taste(s, art)
            assert da(s, "![...document.querySelectorAll('.cluster-marker')].some((x) => (x.getAttribute('aria-label') || '').startsWith('4 '))"), (art, "Stapel bleibt")
            assert s.js("document.activeElement === document.querySelector('#map')"), (art, "Fokus", s.js("document.activeElement.outerHTML.slice(0, 80)"))
            assert s.js("scrollY") == y, (art, "Seite gerollt")
            s.sammeln()
            assert not s.fehler, (art, s.fehler)
        finally:
            s.schliessen()
    if touch:
        return
    # Auffächern: zwei Bilder auf einem Punkt – nach der Taste stehen beide einzeln da.
    for art in ("Enter", "Leertaste"):
        s = u.seite("redakteur", 1280, 900, False, angebot=False)
        try:
            s.oeffnen("/ankerplaetze", warten=1.0)
            assert da(s, "document.querySelectorAll('.cluster-marker').length >= 2")
            s.ruhe(1.0)
            ohne_angebot(s)
            einzeln = s.js("document.querySelectorAll('.thumb-marker').length")
            assert s.js("(() => { const e = [...document.querySelectorAll('.cluster-marker')].find((x) => x.getAttribute('aria-label').startsWith('2 ')); e.focus(); return document.activeElement === e; })()")
            taste(s, art)
            assert da(s, f"document.querySelectorAll('.thumb-marker').length === {einzeln + 2}"), (art, s.js("document.querySelectorAll('.thumb-marker').length"))
            s.sammeln()
            assert not s.fehler, (art, s.fehler)
        finally:
            s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        liste = seiten(u)
        maus(u, liste)
        print("A4/A6 Maus 1280 bestanden.")
        finger(u, liste, 1024, 768)
        finger(u, liste, 360, 780)
        print("A4 Finger 1024 und 360 bestanden.")
        ankerplatz_alben(u)
        chips(u, 1280, 900, False)                  # vor dem Album „Ein Punkt“ (alben): es änderte die Zahlen
        chips(u, 360, 740, True)
        print("F11 Zahlen an den Filtern der Ankerplätze bestanden.")
        alben(u)
        stapel(u)
        stapel(u, touch=True)
        print("A5 Stapel bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_leitstelle_scope()
    test_browser()
    print(json.dumps({"ok": True}))
