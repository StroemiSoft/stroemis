"""Phase 6, Folgerunde (Freigabe des Nutzers vom 07.12.2026):  python tests/test_plan_p6_folge.py  oder
pytest tests/test_plan_p6_folge.py

1. „(Pflicht)“ einheitlich: „Mangel melden“ ohne Sternchen; in den Riegenkarten „Titel (Pflicht)“ (Katalog),
   „Bezeichnung (Pflicht)“ (Prüfungsleistung im Katalog und im Lehrgang), „Nachname (Pflicht)“. Kein Sternchen mehr als
   Pflichtzeichen in Vorlagen und Skripten.
2. F15: Die Knopfzeile klebt in jedem Dialog, dessen Inhalt rollt, auch mit der Maus – eine Regel in app.css; die
   Sonderregeln (Riegenkarten, Reiter „Recherche“, Rechercheergebnis am Telefon) sind weg. Im Browser bei 1280 × 720 mit
   der Maus je Modul ein langer Dialog: Knopfzeile klebt, steht ganz im Dialog und im Fenster, der Inhalt rollt, der
   Dialog selbst nicht (ein Rollbalken); das letzte Feld vor der Knopfzeile ist nach Tab nicht von ihr verdeckt.
3. Bild zur Kartenmarke (.photo-grid button.hi): Rahmen innen, Anthrazit mit gelbem Band (≥ 3 : 1 auf Weiß), statt 4 px
   Gelb außen; der Tastaturfokus (außen) bleibt davon unterscheidbar.
4. Die Schreibfläche des Editors ist für Vorlesehilfen ein mehrzeiliges Textfeld „Seitentext“ (Bearbeiten und neue
   Seite; aria-describedby bleibt); in den Riegenkarten „Beschreibung – Ablauf“.
5. F16 an zwei weiteren Stellen: Rollenkarten der Freigaben (Rand Anthrazit, „✓“, fett); Werkzeugleisten des Editors,
   Emoji-Raster, Farbfelder, „Angaben zur Seite“ geöffnet: Rand Anthrazit ohne „✓“, Zustand für Vorlesehilfen.
6. F12: „Konto“ statt „Nutzer“ in den Meldungen der Leitstelle und der Strömipedia.

Alles Platzhalter. Ohne Chromium wird der Browserteil übersprungen (rc 0)."""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEISS, ANTHRAZIT, GELB = "rgb(255, 255, 255)", "rgb(87, 87, 86)", "rgb(255, 237, 0)"


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def ohne_kommentare(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def kontrast(farbe, grund=WEISS):
    def lum(t):
        r, g, b = [int(x) / 255 for x in re.findall(r"\d+", t)[:3]]
        k = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in (r, g, b)]
        return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]
    a, b = sorted((lum(farbe), lum(grund)), reverse=True)
    return (a + 0.05) / (b + 0.05)


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_pflicht():
    rk, mat = lies("app/static/js/pruefungen.js"), lies("app/material/static/material.js")
    for zeile in ('<label for="kat-titel">Titel (Pflicht)</label>', '<label for="kl-bez">Bezeichnung (Pflicht)</label>',
                  '<label for="pl-bez">Bezeichnung (Pflicht)</label>', '<label for="tn-name">Nachname (Pflicht)</label>',
                  '<label for="lg-titel">Titel / Lehrgangsbezeichnung (Pflicht)</label>'):
        assert zeile in rk, zeile
    assert '<label for="mg-text">Was ist dir aufgefallen? (Pflicht)</label>' in mat
    # Kein Sternchen als Pflichtzeichen mehr – weder in einer Beschriftung noch als eigene Marke.
    for datei in glob.glob(os.path.join(WURZEL, "app", "**", "*.html"), recursive=True) + \
            glob.glob(os.path.join(WURZEL, "app", "**", "static", "**", "*.js"), recursive=True):
        if os.sep + "vendor" + os.sep in datei:
            continue
        text = open(datei, encoding="utf-8").read()
        assert not re.search(r"<label[^>]*>[^<]*\*\s*(<|$)|aria-hidden=\"true\">\*</span>", text), datei
    # Die Regel für das Sternchen ist mit ihm gegangen; die für „Foto ist Pflicht“ und „Bemerkung ist Pflicht“ bleibt.
    css = ohne_kommentare(lies("app/material/static/material.css"))
    assert css.count(".mat-pflicht {") == 1 and ".mat-pflicht { color: var(--rot); font-weight: 700;" in css


def test_knopfzeile_statisch():
    app = ohne_kommentare(lies("app/static/css/app.css"))
    regel = "\ndialog .dlg-body > .dlg-actions:last-child { position: sticky; bottom: 0; z-index: 2; background: var(--weiss); padding: 10px 0 20px; }"
    assert regel in app and ("\ndialog .dlg-body:has(> .dlg-actions:last-child) { padding-bottom: 0; container-type: scroll-state; "
                             "scroll-padding-bottom: 80px; }") in app
    assert "@media (pointer: coarse), (max-height: 500px) {" not in app
    # Die Regel steht auf oberster Ebene, nicht in einer Medienabfrage.
    vor = app[:app.index(regel)]
    assert vor.count("{") == vor.count("}"), "klebende Knopfzeile in einem Block"
    # Bei wenig Höhe weniger Polster darunter (bleibt).
    assert "@media (max-height: 500px) { dialog .dlg-body > .dlg-actions:last-child { padding-bottom: 14px; } }" in app
    # Keine Leichen: die Sonderregeln der Riegenkarten und der Materialablage.
    assert ":where(#dlg)" not in lies("app/static/css/pruefungen.css")
    mat = lies("app/material/static/material.css")
    assert "#pd-teil-recherche:not([hidden])) > .dlg-actions" not in mat and ".mat-vorschlag) > .dlg-actions" not in mat
    for datei in glob.glob(os.path.join(WURZEL, "app", "**", "*.css"), recursive=True):
        if os.path.basename(datei) == "app.css":
            continue
        assert not re.search(r"\.dlg-actions[^{]*\{[^}]*position: sticky", ohne_kommentare(open(datei, encoding="utf-8").read())), datei


def test_kartenmarke_statisch():
    app = ohne_kommentare(lies("app/static/css/app.css"))
    assert ".photo-grid button.hi { outline" not in app
    m = re.search(r"\.photo-grid button\.hi::after \{([^}]*)\}", app)
    assert m, "Rahmen der Kartenmarke"
    regel = m.group(1)
    assert "border: 4px solid var(--anthrazit);" in regel and "box-shadow: inset 0 0 0 3px var(--gelb);" in regel
    assert "pointer-events: none;" in regel and "position: absolute; inset: 0;" in regel


def test_schreibflaeche_statisch():
    wiki, rk = lies("app/static/js/wiki.js"), lies("app/static/js/pruefungen.js")
    teil = wiki[wiki.index('content.querySelectorAll("#editor .ProseMirror").forEach((el) => {'):]
    teil = teil[:teil.index("});")]
    for zeile in ('el.setAttribute("role", "textbox");', 'el.setAttribute("aria-multiline", "true");',
                  'el.setAttribute("aria-label", "Seitentext");', 'el.setAttribute("aria-describedby", "ed-tastenhinweis");'):
        assert zeile in teil, zeile
    for zeile in ('pm.setAttribute("role", "textbox");', 'pm.setAttribute("aria-multiline", "true");',
                  'pm.setAttribute("aria-label", "Beschreibung – Ablauf");'):
        assert zeile in rk, zeile


def test_auswahl_statisch():
    app, frei = ohne_kommentare(lies("app/static/css/app.css")), ohne_kommentare(lies("app/material/static/freigaben.css"))
    # Rollenkarten: über die gemeinsame Liste, „✓“ vor dem Namen der Rolle; kein roter Rand mehr.
    assert ':is(.mat-nz-knopf, .erg-knopf)[aria-pressed="true"], .mf-vorlage:has(> input:checked) {' in app
    assert '.mf-vorlage:has(> input:checked) strong::before { content: "✓ "; content: "✓ " / ""; }' in frei
    assert ".mf-vorlage:has(input:checked) { border-color: var(--rot)" not in frei
    # Editor: „an“ als Rand in Anthrazit, kein Rot und keine Tönung mehr; der Hof des Fokus bleibt.
    for regel in (".ed-bubble button.on, .ed-ctx button.on { color: var(--schwarz); box-shadow: inset 0 0 0 2px var(--anthrazit); }",
                  ".em-grid .em.sel { border-color: var(--anthrazit); box-shadow: inset 0 0 0 1px var(--anthrazit); }",
                  ".ed-farben .farbe.on { border: 2px solid var(--anthrazit); }",
                  ".rundknopf.on { border-color: var(--anthrazit); box-shadow: inset 0 0 0 1px var(--anthrazit); color: var(--anthrazit); }"):
        assert regel in app, regel
    for sel in (".ed-bubble button.on:focus-visible", ".em-grid .em.sel:focus-visible", ".rundknopf.on:focus-visible"):
        assert re.search(re.escape(sel) + r"[^{]*\{[^}]*0 0 0 5px var\(--fokus-hof\)", app), sel
    for sel in (".em-grid .em.sel", ".ed-bubble button.on", ".rundknopf.on", ".ed-farben .farbe.on"):
        for m in re.finditer(re.escape(sel) + r"[^{]*\{([^}]*)\}", app):
            assert "--rot" not in m.group(1), (sel, m.group(1))
    # Zustand für Vorlesehilfen.
    wiki, rk = lies("app/static/js/wiki.js"), lies("app/static/js/pruefungen.js")
    assert 'if (q) b.setAttribute("aria-pressed", String(!!has(q)));' in wiki
    assert 'b.setAttribute("aria-pressed", String(has(`.tui-widget ${tag}`)));' in wiki
    assert 'aria-pressed="${name === aktuell}"' in wiki and 'aria-pressed="${!aktuell}"' in wiki
    assert 'tabindex="${i ? -1 : 0}" aria-pressed="false">' in wiki and 'b.setAttribute("aria-pressed", "true");' in wiki
    assert 'aria-label="Angaben zur Seite" aria-expanded="false">' in wiki
    assert 'knopf.setAttribute("aria-expanded", String(infoOffen));' in wiki
    assert 'b.setAttribute("aria-pressed", String(an));' in rk


def test_konto_statisch():
    # Sichtbare Meldungen und Beschriftungen, die ein Konto meinen (Kommentare und Docstrings zählen nicht).
    for rel in ("app/api_admin.py", "app/api_wiki.py"):
        for m in re.finditer(r"jsonify\(error=((?:f?\"[^\"]*\"\s*)+)", lies(rel)):
            assert "Nutzer" not in m.group(1), (rel, m.group(1))
    wiki = lies("app/static/js/wiki.js")
    for alt in ("Nutzer suchen", "Keine Nutzer gefunden", "einen Nutzer wählen", "freigegebene Nutzer", "Keine weiteren Nutzer"):
        assert alt not in wiki, alt
    assert 'placeholder="Konto suchen …" aria-label="Konto suchen"' in wiki
    assert "freigegebene Nutzer" not in lies("app/static/js/uebung/wiki.js")


def test_konto_meldungen():
    """Die Leitstelle meldet ein fehlendes Konto als „Konto nicht gefunden“."""
    import tempfile
    from test_material import make_app
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = app.test_client()
        assert c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        h = {"X-Requested-With": "XMLHttpRequest"}
        r = c.put("/api/admin/users/999999", json={"name": "Platzhalter"}, headers=h)
        assert r.status_code == 404 and r.get_json()["error"] == "Konto nicht gefunden", r.get_json()
        r = c.post("/api/admin/users/999999/reject", headers=h)
        assert r.status_code == 404 and r.get_json()["error"] == "Keine offene Anfrage zu diesem Konto.", r.get_json()


# --- 2. Browser ----------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def angebot_weg(s):
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
        s.warte("!document.querySelector('#einf-nicht-jetzt') && !document.documentElement.classList.contains('fuehrung-leiste')", 5)


# Die Knopfzeile des obersten offenen Dialogs: klebt sie, liegt sie ganz im Dialog und im Fenster, rollt der Inhalt –
# und nur der Inhalt, nicht der Dialog?
KNOPFZEILE = """JSON.stringify((() => { const ds = [...document.querySelectorAll('dialog[open]')], d = ds[ds.length - 1];
  const bd = d.querySelector('.dlg-body'), a = bd.lastElementChild, dr = d.getBoundingClientRect(), ar = a.getBoundingClientRect();
  return { zeile: a.classList.contains('dlg-actions'), klebt: getComputedStyle(a).position, rollt: bd.scrollHeight - bd.clientHeight,
    imDialog: ar.top >= dr.top - 1 && ar.bottom <= dr.bottom + 1, imFenster: ar.bottom <= innerHeight && ar.top >= 0,
    dialogRollt: d.scrollHeight - d.clientHeight, grund: getComputedStyle(a).backgroundColor,
    knoepfe: [...a.querySelectorAll('button')].filter((b) => b.getClientRects().length).map((b) => b.textContent.trim()) }; })())"""

# Das Element mit dem Tastaturfokus: liegt es über der Knopfzeile (nicht halb dahinter)? Gehört es zur Knopfzeile, ist der
# Weg durch den Inhalt zu Ende.
FOKUS = """JSON.stringify((() => { const ds = [...document.querySelectorAll('dialog[open]')], d = ds[ds.length - 1];
  const a = d.querySelector('.dlg-body').lastElementChild, f = document.activeElement, r = f.getBoundingClientRect();
  return { feld: f.id || f.tagName, unten: Math.round(r.bottom), knopfzeile: Math.round(a.getBoundingClientRect().top),
    ende: a.contains(f) || !d.contains(f) }; })())"""


def knopfzeile_pruefen(s, wo, knoepfe):
    k = json.loads(s.js(KNOPFZEILE))
    assert k["zeile"] and k["klebt"] == "sticky" and k["rollt"] > 20, (wo, k)
    assert k["imDialog"] and k["imFenster"] and k["dialogRollt"] <= 0 and k["grund"] == WEISS, (wo, k)
    assert k["knoepfe"] == knoepfe, (wo, k)
    # Ganz nach unten gerollt: die Zeile steht weiter im Dialog (sie rollt nicht mit hinaus).
    s.js("(() => { const ds = [...document.querySelectorAll('dialog[open]')]; const bd = ds[ds.length - 1].querySelector('.dlg-body'); bd.scrollTop = bd.scrollHeight; return true; })()")
    k = json.loads(s.js(KNOPFZEILE))
    assert k["klebt"] == "sticky" and k["imDialog"] and k["imFenster"], (wo, "unten", k)
    # Mit Tab vom Anfang durch den Inhalt: kein Feld steht halb hinter der Knopfzeile (scroll-padding-bottom).
    s.js("(() => { const ds = [...document.querySelectorAll('dialog[open]')], d = ds[ds.length - 1]; d.querySelector('.dlg-body').scrollTop = 0; d.focus(); return true; })()")
    for _ in range(60):
        s.taste("Tab", "Tab", 9)
        f = json.loads(s.js(FOKUS))
        if f["ende"]:
            break
        assert f["unten"] <= f["knopfzeile"] + 1, (wo, f)
    assert f["ende"], (wo, "Tab erreicht die Knopfzeile nicht", f)


def dialoge_mit_maus(u, ids, lid, seite):
    """F15: je Modul ein langer Dialog bei 1280 × 720 mit der Maus."""
    s = u.seite_admin(1280, 720)
    try:
        # Leitstelle: „Konto anlegen“
        s.oeffnen("/leitstelle", warten=0.5)
        angebot_weg(s)
        assert s.js("matchMedia('(pointer: fine)').matches && !matchMedia('(pointer: coarse)').matches")
        assert da(s, "document.querySelector('#btn-new-user') && document.querySelector('#users tbody tr')", 15)
        s.js("document.querySelector('#btn-new-user').click(); true")
        assert da(s, "document.querySelector('dialog[open] .dlg-actions .btn:not(.secondary)')", 10)
        knopfzeile_pruefen(s, "Konto anlegen", ["Abbrechen", "Anlegen"])
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')", 5)
        # Riegenkarten: „Lehrgang anlegen“
        s.oeffnen("/riegenkarten", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('[data-act=lg-neu]') && document.querySelector('#lg-tabelle')", 15)
        s.js("document.querySelector('[data-act=lg-neu]').click(); true")
        assert da(s, "document.querySelector('dialog[open] #lg-save')", 10)
        knopfzeile_pruefen(s, "Lehrgang anlegen", ["Abbrechen", "Lehrgang anlegen"])
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')", 5)
        # Materialablage: „Ordner bearbeiten“, Reiter „Freigaben“ (Rollenkarten – Punkt 5)
        # (?freigaben öffnet „Ordner bearbeiten“ im Reiter „Freigaben“ – wie „Dort öffnen“ aus der Leitstelle.)
        s.oeffnen(f"/materialablage/ordner/{ids['gid']}?freigaben", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('dialog[open] #od-reiter-freigaben[aria-selected=true]') && document.querySelector('dialog[open] .mf-vorlage input')", 20), \
            s.js("location.href + ' | ' + [...document.querySelectorAll('dialog[open]')].map((d) => d.id + ': ' + d.innerText.slice(0, 200)).join(' / ')")
        rollenkarte(s)
        knopfzeile_pruefen(s, "Ordner – Freigaben", ["Schließen"])
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')", 5)
        # Strömipedia: „Teilen“
        s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pg-share')", 15)
        s.js("document.querySelector('#pg-share').click(); true")
        assert da(s, "document.querySelector('dialog[open] #sh-filter')", 10)
        assert s.js("document.querySelector('#sh-filter').placeholder") == "Konto suchen …"
        knopfzeile_pruefen(s, "Teilen", s.js("[...document.querySelectorAll('dialog[open] .dlg-actions button')].filter((b) => b.getClientRects().length).map((b) => b.textContent.trim())"))
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')", 5)
        # Ankerplätze: „Album anlegen“
        s.oeffnen("/ankerplaetze", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#btn-new-album')", 15)
        s.js("document.querySelector('#btn-new-album').click(); true")
        assert da(s, "document.querySelector('dialog[open] .dlg-actions .btn:not(.secondary)')", 10)
        knopfzeile_pruefen(s, "Album anlegen", s.js("[...document.querySelectorAll('dialog[open] .dlg-actions button')].filter((b) => b.getClientRects().length).map((b) => b.textContent.trim())"))
        s.taste()
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


ROLLENKARTEN = """JSON.stringify([...document.querySelectorAll('dialog[open] .mf-vorlage')].map((k) => {
  const st = getComputedStyle(k), titel = k.querySelector('strong'), vor = getComputedStyle(titel, '::before');
  return { an: k.querySelector('input').checked, rand: st.borderTopColor, schatten: st.boxShadow, fett: +st.fontWeight,
    flaeche: st.backgroundColor, vor: vor.content, klein: +getComputedStyle(k.querySelector('.small') || titel).fontWeight }; }))"""


def rollenkarte(s):
    """Punkt 5a: gewählte Rollenkarte mit Rand in Anthrazit, „✓“ vor dem Namen, fett; die übrigen ohne."""
    s.js("document.querySelector('dialog[open] .mf-vorlage input:not(:disabled)').click(); true")
    assert da(s, "document.querySelector('dialog[open] .mf-vorlage input:checked')", 5)
    karten = json.loads(s.js(ROLLENKARTEN))
    an = [k for k in karten if k["an"]]
    assert len(an) == 1, karten
    k = an[0]
    assert k["rand"] == ANTHRAZIT and ANTHRAZIT in k["schatten"] and k["fett"] == 700 and k["flaeche"] == WEISS, k
    assert "✓" in k["vor"] and k["klein"] == 400, k
    for k in karten:
        if not k["an"]:
            assert "✓" not in k["vor"] and k["rand"] != ANTHRAZIT, k


def kartenmarke(u, alben):
    """Punkt 3: Rahmen innen, Anthrazit mit gelbem Band; mit Fokus kommt der Ring außen dazu."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/ankerplaetze#album={alben[0]}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#panel .photo-grid button')", 15)
        # Die Marke setzt der Klick auf die Kartenmarke (openAlbum mit highlightId) – hier direkt, gemessen wird das Aussehen.
        s.js("document.querySelector('#panel .photo-grid button').classList.add('hi'); true")
        m = json.loads(s.js("""JSON.stringify((() => { const b = document.querySelector('#panel .photo-grid button.hi'), a = getComputedStyle(b, '::after');
          const r = b.getBoundingClientRect(), mitte = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          return { inhalt: a.content, rand: a.borderTopColor, breite: a.borderTopWidth, hof: a.boxShadow, klickt: a.pointerEvents,
            aussen: getComputedStyle(b).outlineStyle, trifft: b.contains(mitte) }; })())"""))
        assert m["inhalt"] == '""' and m["rand"] == ANTHRAZIT and m["breite"] == "4px" and GELB in m["hof"], m
        assert m["klickt"] == "none" and m["aussen"] == "none" and m["trifft"], m
        assert kontrast(m["rand"]) >= 3, m
        # Tastaturfokus: Ring außen (2 px Anthrazit) mit Hof – der Rahmen innen bleibt; beides zusammen unterscheidbar.
        s.js("document.querySelector('#panel .photo-grid button.hi').blur(); true")
        s.taste("Tab", "Tab", 9)
        s.js("document.querySelector('#panel .photo-grid button.hi').focus(); true")
        f = json.loads(s.js("""JSON.stringify((() => { const b = document.querySelector('#panel .photo-grid button.hi'), st = getComputedStyle(b);
          return { fokus: b.matches(':focus-visible'), ring: st.outlineStyle + ' ' + st.outlineWidth + ' ' + st.outlineColor,
            versatz: st.outlineOffset, innen: getComputedStyle(b, '::after').borderTopColor }; })())"""))
        assert f["fokus"] and f["ring"] == f"solid 2px {ANTHRAZIT}" and f["versatz"] == "2px" and f["innen"] == ANTHRAZIT, f
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


SCHREIBFLAECHE = """JSON.stringify([...document.querySelectorAll('#editor .ProseMirror')].map((e) => ({
  rolle: e.getAttribute('role'), mehrzeilig: e.getAttribute('aria-multiline'), name: e.getAttribute('aria-label'),
  hinweis: e.getAttribute('aria-describedby'), sichtbar: e.getClientRects().length > 0 })))"""


def editor(u, seite):
    """Punkt 4 und 5b: Name und Rolle der Schreibfläche (Bearbeiten und neue Seite), „an“ in der Textleiste,
    „Angaben zur Seite“ geöffnet."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pg-edit')", 15)
        s.js("document.querySelector('#pg-edit').click(); true")
        assert da(s, "document.body.classList.contains('editing') && document.querySelector('#editor .toastui-editor-ww-container .ProseMirror[role=textbox]')", 20)
        flaechen = json.loads(s.js(SCHREIBFLAECHE))
        sichtbar = [f for f in flaechen if f["sichtbar"]]
        assert len(sichtbar) == 1 and all(f["rolle"] == "textbox" and f["mehrzeilig"] == "true" and f["name"] == "Seitentext"
                                          and f["hinweis"] == "ed-tastenhinweis" for f in flaechen), flaechen
        # Tippen lässt die Merkmale stehen (ProseMirror setzt nur seine eigenen neu).
        s.js("(() => { const pm = document.querySelector('#editor .toastui-editor-ww-container .ProseMirror'); pm.focus(); return true; })()")
        s.js("document.execCommand('insertText', false, 'Probetext'); true")
        assert da(s, "document.querySelector('#editor .toastui-editor-ww-container .ProseMirror').textContent.includes('Probetext')", 5)
        assert s.js("document.querySelector('#editor .toastui-editor-ww-container .ProseMirror').getAttribute('aria-label')") == "Seitentext"
        # Textleiste: Text fett markieren – „Fett“ ist an (Rand in Anthrazit, aria-pressed), „Kursiv“ nicht.
        s.js("""(() => { const p = [...document.querySelectorAll('#editor .ProseMirror p')].find((x) => x.textContent.includes('Platzhaltertext'));
          const r = document.createRange(); r.selectNodeContents(p); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); return true; })()""")
        assert da(s, "document.querySelector('.ed-bubble:not(.hidden) [data-cmd=bold]')", 5)
        s.js("document.querySelector('.ed-bubble [data-cmd=bold]').dispatchEvent(new MouseEvent('mousedown', { bubbles: true })); document.querySelector('.ed-bubble [data-cmd=bold]').click(); true")
        assert da(s, "document.querySelector('#editor .ProseMirror strong')", 5)
        s.js("""(() => { const p = document.querySelector('#editor .ProseMirror strong'); const r = document.createRange(); r.selectNodeContents(p);
          const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); document.dispatchEvent(new Event('selectionchange')); return true; })()""")
        assert da(s, "document.querySelector('.ed-bubble [data-cmd=bold]').getAttribute('aria-pressed') === 'true'", 5)
        b = json.loads(s.js("""JSON.stringify((() => { const st = (x) => getComputedStyle(document.querySelector('.ed-bubble ' + x));
          return { an: st('[data-cmd=bold]').boxShadow, anFlaeche: st('[data-cmd=bold]').backgroundColor,
            kursiv: document.querySelector('.ed-bubble [data-cmd=italic]').getAttribute('aria-pressed'), aus: st('[data-cmd=italic]').boxShadow }; })())"""))
        assert ANTHRAZIT in b["an"] and "2px" in b["an"] and b["anFlaeche"] in ("rgba(0, 0, 0, 0)", WEISS), b
        assert b["kursiv"] == "false" and b["aus"] == "none", b
        # „Angaben zur Seite“ geöffnet: Rand in Anthrazit, aria-expanded.
        s.js("document.querySelector('#editor .autorzeile .rundknopf').click(); true")
        assert da(s, "document.querySelector('#editor .autorzeile .rundknopf.on')", 5)
        r = json.loads(s.js("""JSON.stringify((() => { const k = document.querySelector('#editor .autorzeile .rundknopf'), st = getComputedStyle(k);
          return { rand: st.borderTopColor, schatten: st.boxShadow, offen: k.getAttribute('aria-expanded') }; })())"""))
        assert r["rand"] == ANTHRAZIT and ANTHRAZIT in r["schatten"] and r["offen"] == "true", r
        s.js("document.querySelector('#editor .autorzeile .rundknopf').click(); true")
        assert da(s, "document.querySelector('#editor .autorzeile .rundknopf').getAttribute('aria-expanded') === 'false'", 5)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Neue Seite: dieselbe Schreibfläche.
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#btn-new-page')", 15)
        s.js("document.querySelector('#btn-new-page').click(); true")
        # Gibt es Vorlagen, fragt erst ein Dialog „Leer oder Vorlage“ – „Weiter“ mit „Leer“.
        assert da(s, "document.querySelector('dialog[open] #nv-los') || document.querySelector('#editor .toastui-editor-ww-container .ProseMirror')", 15)
        s.js("(() => { const w = document.querySelector('dialog[open] #nv-los'); if (w) w.click(); return true; })()")
        assert da(s, "document.querySelector('#editor .toastui-editor-ww-container .ProseMirror') && document.querySelector('#ed-save')", 20), "neue Seite"
        flaechen = json.loads(s.js(SCHREIBFLAECHE))
        assert flaechen and all(f["rolle"] == "textbox" and f["name"] == "Seitentext" and f["mehrzeilig"] == "true" for f in flaechen), flaechen
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Seite, Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    from test_plan_p5d_seiten import aufbauen
    from test_plan_p6_navi import aufbauen as alben_aufbauen
    from test_plan_p6_riegen import lehrgang

    class Admin(Seite):
        """Die Leitstelle braucht die Plattform-Verwaltung (admin@example.org aus make_app)."""
        def __init__(self, u, breite, hoehe, touch):
            import einfuehrung_browser as eb
            alt = eb.mail, eb.PASSWORT
            eb.mail, eb.PASSWORT = (lambda _r: "admin@example.org"), "geheim123"
            try:
                super().__init__(u, "admin", breite, hoehe, touch)
            finally:
                eb.mail, eb.PASSWORT = alt

    with Umgebung() as u:
        def seite_admin(breite, hoehe, touch=False):
            s = Admin(u, breite, hoehe, touch)
            u.seiten.append(s)
            return s
        u.seite_admin = seite_admin
        ids = aufbauen(u)
        alben = alben_aufbauen(u)["alben"]
        c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
        lid = lehrgang(u, c, "Platzhalter Folgerunde", 3, 2)[0]
        r = c.post("/api/wiki/pages", json={"title": "Platzhalter Folgerunde", "parent_id": None,
                                            "content": "# Platzhalter Folgerunde\n\nPlatzhaltertext."})
        assert r.status_code == 201, r.get_json()
        seite = r.json["page"]
        dialoge_mit_maus(u, ids, lid, seite)
        print("F15 Knopfzeile mit der Maus und Rollenkarte bestanden.")
        kartenmarke(u, alben)
        print("Bild zur Kartenmarke bestanden.")
        editor(u, seite)
        print("Schreibfläche und Editor-Leisten bestanden.")


if __name__ == "__main__":
    test_pflicht()
    test_knopfzeile_statisch()
    test_kartenmarke_statisch()
    test_schreibflaeche_statisch()
    test_auswahl_statisch()
    test_konto_statisch()
    test_konto_meldungen()
    test_browser()
    print(json.dumps({"ok": True}))
