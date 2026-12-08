"""Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „stil“:  python tests/test_plan_p6_stil.py  oder
pytest tests/test_plan_p6_stil.py

F16  Ein Auswahlstil für Umschalter und Filter-Kästen in allen Modulen (designsprache.md: „Auswahlzustand = Rand + ✓ +
     fett“): weiße Fläche, kräftiger Rand in Anthrazit – wo die Wahl einen Status trägt, in dessen Farbe –, „✓“ und fette
     Schrift. EINE Regel in app.css, gebunden an aria-pressed / aria-checked / aria-selected; nicht gewählt ohne „✓“ und
     in normaler Schrift. Gemessen an: Filter der Ankerplätze, Ansicht der Bewertung, Ergebnisknöpfe und
     Bewertungsdialog der Riegenkarten, Filter der Prüfungen, Antworten und Ergebnis der Prüfung in der Materialablage,
     Umschalter „Bearbeiten / Lesen“ und Kommentarfilter der Strömipedia – bei 1280 px (Maus) und 360 px (Touch, Fläche
     ≥ 44 px). Auswahl und Tastaturfokus bleiben unterscheidbar (Ring der App kommt zum Rand der Auswahl dazu).
     Ausnahme: Ergebnisknöpfe der Riegenkarten tragen schon ✓ bzw. ✗ als Zeichen ihres Ergebnisses – kein zweites „✓“.

1. Statisch: CSS, Vorlage, Skripte. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung). Gewartet wird auf
Zustände, nicht auf feste Zeiten. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEISS, ANTHRAZIT, OK, ROT_DUNKEL = "rgb(255, 255, 255)", "rgb(87, 87, 86)", "rgb(43, 122, 61)", "rgb(179, 0, 14)"
HOF = "rgba(255, 237, 0, 0.6)"
LISTE = (":is(.karten-filter, .c-tabs:not(.reiter-linie), .mode-toggle, .callout-art, .mat-wahl3, .mat-ergebnis, .bew-wahl) "
         ':is([aria-pressed="true"], [aria-checked="true"], [aria-selected="true"])')


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def ohne_kommentare(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    css = ohne_kommentare(lies("app/static/css/app.css"))
    mat = ohne_kommentare(lies("app/material/static/material.css"))
    rk = ohne_kommentare(lies("app/static/css/pruefungen.css"))
    # Eine Regel: Aussehen, „✓“ und Fokus – je einmal, mit derselben Liste.
    assert css.count(LISTE + ",\n") == 1 and css.count(LISTE + "::before,\n") == 1 and css.count(LISTE + ":focus-visible,\n") == 1
    # Seit der Folgerunde zu Phase 6 tragen auch die Rollenkarten der Freigaben das Aussehen (ihr „✓“ in freigaben.css).
    m = re.search(re.escape(LISTE) + r',\n:is\(\.mat-nz-knopf, \.erg-knopf\)\[aria-pressed="true"\], \.mf-vorlage:has\(> input:checked\) \{([^}]*)\}', css)
    assert m, "gemeinsame Auswahlregel"
    regel = m.group(1)
    assert "background: var(--weiss);" in regel and "font-weight: 700;" in regel and "--rot" not in regel
    assert "border-color: var(--auswahl-farbe, var(--anthrazit));" in regel
    assert "box-shadow: inset 0 0 0 var(--auswahl-breite, 1px) var(--auswahl-farbe, var(--anthrazit))" in regel
    assert ':is(.mat-nz-knopf, .erg-knopf)[aria-pressed="true"]::before { content: "✓ "; content: "✓ " / ""; }' in css
    assert "var(--auswahl-hof, 0 0 0 5px var(--fokus-hof))" in css
    # Die alten Einzelregeln sind weg – keine zweite Stelle, die „gewählt“ malt.
    for alt in (".chip.active", ".c-tabs button.sel {", ".mode-toggle button.on", '.callout-art .btn[aria-pressed="true"]'):
        assert alt not in css, alt
    for alt in ('.mat-wahl3 button[aria-checked="true"] {', '.mat-ergebnis button[aria-checked="true"]', '.mat-nz-knopf[aria-pressed="true"]',
                "--co-success-fl", "--co-warning-fl"):
        assert alt not in mat[mat.index(".mat-wahl3 {"):mat.index(".mat-abschluss-zeile {")] + "".join(
            z for z in mat.splitlines() if "mat-nz-knopf" in z), alt
    for alt in (".erg-knopf.sel", ".erg-knopf.ja.sel", ".erg-knopf.nein.sel", ".bew-wahl button.sel", "].sel {"):
        assert alt not in rk, alt
    # Seitenreiter bleiben Linien.
    assert ".c-tabs.reiter-linie button.sel { background: none; border-bottom-color: var(--rot); color: var(--schwarz); }" in css   # Schrift seit 08.12.2026 nicht rot
    # Nicht gewählt: grau umrandet, Schrift Anthrazit.
    assert ".c-tabs:not(.reiter-linie) > button { background: var(--weiss); border-color: var(--grau); color: var(--anthrazit); }" in css
    assert re.search(r"\.mat-wahl3 button \{[^}]*border: 1px solid var\(--grau\);", mat) and re.search(r"\.mat-ergebnis button \{[^}]*border: 2px solid var\(--grau\);", mat)
    # Statusfarben nur als Rand (und Schrift), über die Stellschrauben.
    assert ".mat-wahl3 button.soll { --auswahl-farbe: var(--status-ok); --auswahl-schrift: var(--status-ok-text); }" in mat
    assert ".mat-ergebnis button.e-einsatzbereit { --auswahl-farbe: var(--status-ok); }" in mat
    assert ".mat-ergebnis button.e-instandsetzen { --auswahl-grund: inset 0 0 0 4px var(--status-warnung); }" in mat
    assert ".erg-knopf.ja, .bew-wahl button[data-erg=bestanden] { --auswahl-farbe: var(--status-ok); }" in rk
    # Ankerplätze: Farbe der Art als Punkt; der Zustand steht von Anfang an in der Vorlage.
    assert ".chip.seil .chip-punkt { background: var(--co-flieder-ka); }" in css and ".chip.wasser .chip-punkt { background: var(--wasser); }" in css
    index = lies("app/templates/index.html")
    assert '<button class="chip active" type="button" data-cat="" aria-pressed="true">Alle</button>' in index
    assert index.count('aria-pressed="false">') == 3
    assert """${b.dataset.cat ? '<span class="chip-punkt" aria-hidden="true"></span>' : ""}${esc(b.dataset.name)}""" in lies("app/static/js/map.js")
    # Zustand für Vorlesehilfen an jedem Umschalter, den die Regel zeichnet.
    wiki = lies("app/static/js/wiki.js")
    assert '<div class="c-tabs" role="group" aria-label="Kommentare nach Stand">' in wiki
    assert 'data-tab="open" aria-pressed="${state.commentFilter !== "done"}"' in wiki and 'data-tab="done" aria-pressed="${state.commentFilter === "done"}"' in wiki
    for datei in ("app/static/js/wiki.js", "app/static/js/pruefungen.js", "app/material/static/material.js"):
        js = lies(datei)
        for m in re.finditer(r'<div class="c-tabs(?! reiter)[^"]*"[^>]*>(.{0,600})', js, flags=re.S):
            if m.group(1).startswith("${filter}</div>"):      # Nacharbeit: die Knöpfe stehen in der Zeile davor
                assert 'class="${g === naGruppe ? "sel" : ""}" aria-pressed="${g === naGruppe}"' in js
                continue
            assert "aria-pressed=" in m.group(1) or "aria-selected=" in m.group(1), (datei, m.group(0)[:120])
    print("F16 statisch bestanden.")


# --- 2. Browser ----------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def angebot_weg(s):
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
        s.warte("!document.querySelector('#einf-nicht-jetzt') && !document.documentElement.classList.contains('fuehrung-leiste')", 5)


# Alle sichtbaren Knöpfe eines Umschalters: Zustand und Aussehen.
MESSEN = """((sel) => JSON.stringify([...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length).map((e) => {
  const s = getComputedStyle(e), v = getComputedStyle(e, '::before'), r = e.getBoundingClientRect();
  const an = ['aria-pressed', 'aria-checked', 'aria-selected'].some((a) => e.getAttribute(a) === 'true');
  return { text: e.innerText.replace(/\\s+/g, ' ').trim(), an: an, flaeche: s.backgroundColor, schrift: s.color, fett: +s.fontWeight,
    rand: s.borderTopColor, schatten: s.boxShadow, vor: v.content, h: Math.round(r.height), b: Math.round(r.width) }; })))"""


def kontrast(farbe, grund=WEISS):
    def lum(t):
        r, g, b = [int(x) / 255 for x in re.findall(r"\d+", t)[:3]]
        k = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in (r, g, b)]
        return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]
    a, b = sorted((lum(farbe), lum(grund)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def pruefe(s, wo, sel, farbe=ANTHRAZIT, haken=True, hoehe=44):
    """Der gewählte Knopf unter sel: weiß, fett, Rand in farbe (Schatten nach innen), „✓“ davor (haken) – die übrigen
    ohne „✓“, nicht fett, ohne den Rand der Auswahl. Unter Touch ist die Fläche mindestens hoehe px hoch."""
    k = json.loads(s.js(f"{MESSEN}({json.dumps(sel)})"))
    an = [x for x in k if x["an"]]
    assert len(an) == 1 and len(k) >= 2, (wo, k)
    g = an[0]
    assert g["flaeche"] == WEISS and g["fett"] >= 700, (wo, g)
    assert "inset" in g["schatten"] and g["schatten"].startswith(farbe), (wo, g)
    assert kontrast(farbe) >= 3 and kontrast(g["schrift"]) >= 4.5, (wo, g, kontrast(farbe), kontrast(g["schrift"]))
    assert ("✓" in g["vor"]) if haken else (g["vor"] in ("none", "normal")), (wo, g)
    for x in k:
        if x["an"]:
            continue
        assert x["fett"] < 700 and x["vor"] in ("none", "normal") and "inset" not in x["schatten"], (wo, x)
    if s.touch:
        assert all(x["h"] >= hoehe for x in k), (wo, [(x["text"], x["h"]) for x in k])
    return g


def fokus(s, wo, sel, innen=False):
    """Tastaturfokus auf dem gewählten Knopf: Der Ring der App (2 px Anthrazit) und der gelbe Hof kommen zum Rand der
    Auswahl dazu – gewählt und fokussiert sieht anders aus als nur gewählt."""
    s.taste("Shift", "ShiftLeft", 16)      # Tastatur als letzte Eingabe – :focus-visible gilt auch nach einem Klick davor
    f = json.loads(s.js(f"""JSON.stringify((() => {{ const e = [...document.querySelectorAll({json.dumps(sel)})].find((x) => x.getClientRects().length);
      const vor = getComputedStyle(e).boxShadow; e.focus();
      const st = getComputedStyle(e); return {{ sichtbar: e.matches(':focus-visible'), vor: vor, nach: st.boxShadow, ring: st.outlineStyle + ' ' + st.outlineWidth + ' ' + st.outlineColor }}; }})())"""))
    assert f["sichtbar"] and f["ring"] == f"solid 2px {ANTHRAZIT}", (wo, f)
    assert HOF not in f["vor"] and HOF in f["nach"] and f["nach"].count("inset") == (2 if innen else 1), (wo, f)


def karte(u, breite, hoehe, touch):
    s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen("/ankerplaetze", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.chip .chip-zahl')", 15)
        g = pruefe(s, ("Alle", breite), ".karten-filter .chip")
        assert g["text"].startswith("Alle"), g
        fokus(s, ("Alle", breite), ".karten-filter .chip[aria-pressed=true]")
        s.js("document.querySelector('.chip.seil').click(); true")
        assert da(s, "document.querySelector('.chip.seil').getAttribute('aria-pressed') === 'true'")
        g = pruefe(s, ("Seiltechnik", breite), ".karten-filter .chip")
        assert g["text"].startswith("Seiltechnik") and g["rand"] == ANTHRAZIT, g
        # Die Farbe der Art bleibt als Punkt – an allen drei Arten, gewählt wie nicht gewählt; „Alle“ hat keinen.
        punkte = s.js("[...document.querySelectorAll('.chip')].map((c) => { const p = c.querySelector('.chip-punkt'); return p ? getComputedStyle(p).backgroundColor : null; })")
        assert punkte[0] is None and len(set(punkte[1:])) == 3 and all(kontrast(p) >= 3 for p in punkte[1:]), punkte
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def riegen(u, lid, breite, hoehe, touch):
    s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.bew-umschalter .c-tabs [aria-selected=true]')", 15)
        g = pruefe(s, ("Ansicht", breite), ".bew-umschalter .c-tabs button")
        assert g["text"] == ("je Leistung" if touch else "Matrix") and g["rand"] == ANTHRAZIT, g      # am Telefon beginnt die Bewertung je Leistung
        # Die drei Ansichten stehen weiter in einer Zeile (F3 aus Paket „riegen“) – das „✓“ bricht sie nicht um.
        oben = s.js("[...document.querySelectorAll('.bew-umschalter .c-tabs button')].map((b) => Math.round(b.getBoundingClientRect().top))")
        assert len(set(oben)) == 1, oben
        fokus(s, ("Ansicht", breite), ".bew-umschalter .c-tabs [aria-selected=true]")
        s.js("document.querySelector('#bew-ansicht-tn').click(); true")
        assert da(s, "document.querySelector('#bew-ansicht-tn[aria-selected=true]') && document.querySelector('.erg-knopf')")
        assert pruefe(s, ("Ansicht tn", breite), ".bew-umschalter .c-tabs button")["text"] == "je Teilnehmende"
        # Ergebnis des Lehrgangs: Rand in der Farbe des Ergebnisses, fett, weiß – ohne zweites Häkchen (der Knopf trägt ✓/✗).
        def vermerken(sel, dann):
            """Ergebnisknopf drücken und die Rückfrage bestätigen (S.confirm)."""
            s.js(f"document.querySelector({json.dumps(sel)}).click(); true")
            assert da(s, "document.querySelector('dialog[open] #c-ok')", 5), sel
            s.js("document.querySelector('dialog[open] #c-ok').click(); true")
            assert da(s, f"!document.querySelector('dialog[open] #c-ok') && ({dann})", 10), sel
        tid = s.js("document.querySelector('.erg-knopf').dataset.tid")
        knoepfe = f".erg-knopf[data-tid='{tid}']"
        vermerken(f"{knoepfe}.nein", f"document.querySelector(\"{knoepfe}.nein[aria-pressed=true]\")")
        pruefe(s, ("Ergebnis nein", breite), knoepfe, ROT_DUNKEL, haken=False, hoehe=36)
        vermerken(f"{knoepfe}.nein", f"!document.querySelector(\"{knoepfe}[aria-pressed=true]\")")          # aufheben
        vermerken(f"{knoepfe}.ja", f"document.querySelector(\"{knoepfe}.ja[aria-pressed=true]\")")
        pruefe(s, ("Ergebnis ja", breite), knoepfe, OK, haken=False, hoehe=36)
        fokus(s, ("Ergebnis", breite), f"{knoepfe}[aria-pressed=true]")
        vermerken(f"{knoepfe}.ja", f"!document.querySelector(\"{knoepfe}[aria-pressed=true]\")")            # aufheben
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def material(u, ids, breite, hoehe, touch):
    from einfuehrung_browser import PASSWORT, mail
    from test_material import neuer_artikel, starten
    a = neuer_artikel(u.adm, ids["hms"], ids["lager"], serial_no=f"PLATZH-STIL-{breite}")
    r = starten(u._anmelden(mail("pruefer"), PASSWORT), a["id"])
    assert r.status_code == 201, r.get_json()
    pid = r.json["pruefung"]["id"]
    s = u.seite("pruefer", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pr-filter [aria-pressed=true]')", 15)
        # Am Telefon stehen die Filter zugeklappt hinter „Filter (n)“.
        if s.js("(() => { const k = document.querySelector('.mat-filterklappe-knopf[aria-expanded=false]'); return !!k && k.getClientRects().length > 0; })()"):
            s.js("document.querySelector('.mat-filterklappe-knopf').click(); true")
        assert da(s, "document.querySelector('#pr-filter button').getClientRects().length > 0", 5), "Filter der Prüfungen nicht sichtbar"
        g = pruefe(s, ("Filter Prüfungen", breite), "#pr-filter button")
        assert g["rand"] == ANTHRAZIT, g
        s.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.5)
        assert da(s, "document.querySelector('.mat-wahl3 [role=radio]')", 15)
        # Antwort wie das Soll: Rand und Schrift grün; Abweichung: rot; je mit „✓“.
        rid = s.js("document.querySelector('.mat-wahl3 button.abw').dataset.rid")
        gruppe = f".mat-wahl3:has(button[data-rid='{rid}'])"
        for klasse, farbe in (("abw", ROT_DUNKEL), ("soll", OK)):
            s.js(f"document.querySelector(\"{gruppe} button.{klasse}\").click(); true")
            assert da(s, f"document.querySelector(\"{gruppe} button.{klasse}[aria-checked=true]\") && !document.querySelector('.mat-punkt.laedt')", 10), klasse
            g = pruefe(s, ("Antwort", klasse, breite), f"{gruppe} button", farbe)
            assert g["schrift"] == farbe, g
        fokus(s, ("Antwort", breite), f"{gruppe} button[aria-checked=true]", innen=True)
        # Ergebnis: einsatzbereit grün, „aussondern empfohlen“ rot; „instand setzen“ Rand Anthrazit mit gelbem Band innen.
        ergebnisse = s.js("[...document.querySelectorAll('.mat-ergebnis button')].map((b) => [b.dataset.e, b.disabled])")
        assert ergebnisse == [["einsatzbereit", False], ["instandsetzen", False], ["aussondern_empfohlen", False]], ergebnisse
        for e, farbe in (("einsatzbereit", OK), ("instandsetzen", ANTHRAZIT), ("aussondern_empfohlen", ROT_DUNKEL)):
            s.js(f"document.querySelector('.mat-ergebnis button.e-{e}').click(); true")
            assert da(s, f"document.querySelector('.mat-ergebnis button.e-{e}[aria-checked=true]')", 10), e
            g = pruefe(s, ("Ergebnis", e, breite), ".mat-ergebnis button", farbe)
            assert g["rand"] == farbe and ("255, 237, 0" in g["schatten"]) == (e == "instandsetzen"), g
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def wiki(u, seite, breite, hoehe, touch):
    s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.wiki-head .mode-toggle [aria-pressed=true]')", 15)
        sichtbar = s.js("(() => { const e = document.querySelector('.wiki-head .mode-toggle'); return !!e && e.getClientRects().length > 0; })()")
        if sichtbar:
            g = pruefe(s, ("Umschalter", breite), ".wiki-head .mode-toggle button")
            assert g["text"] == "Lesen", g
            fokus(s, ("Umschalter", breite), ".wiki-head .mode-toggle [aria-pressed=true]", innen=True)
            # Die Artikel-Leiste bleibt eine Zeile, die Seite rollt nicht waagerecht.
            mitten = s.js("[...document.querySelectorAll('.wiki-head .btn-row > *')].filter((e) => e.getClientRects().length)"
                          ".map((e) => Math.round(e.getBoundingClientRect().top + e.getBoundingClientRect().height / 2))")
            assert max(mitten) - min(mitten) <= 2 and not s.js("document.documentElement.scrollWidth > innerWidth"), mitten
        else:
            # Seit F24 (Nachtrag zu Phase 6) steht die Artikel-Leiste bis 640 px nicht in der Leseansicht – „Bearbeiten“
            # steht dort im Menü „⋯“ der Suchzeile (tests/test_plan_p6_kopf.py); den Umschalter prüft der Lauf bei 1280 px.
            assert breite <= 640 and not s.js("document.documentElement.scrollWidth > innerWidth"), breite
        # Kommentarfilter „Offen / Erledigt“
        if not s.js("(() => { const e = document.querySelector('.c-tabs [data-tab]'); return !!e && e.getClientRects().length > 0; })()"):
            s.js("(document.querySelector('.cbadge') || document.querySelector('#pg-comment')).click(); true")
        assert da(s, "(() => { const e = document.querySelector('.c-tabs [data-tab]'); return !!e && e.getClientRects().length > 0; })()", 10)
        g = pruefe(s, ("Kommentare", breite), ".c-tabs [data-tab]")
        assert g["text"].startswith("Offen"), g
        s.js("document.querySelector('.c-tabs [data-tab=done]').click(); true")
        assert da(s, "document.querySelector('.c-tabs [data-tab=done][aria-pressed=true]')")
        assert pruefe(s, ("Kommentare erledigt", breite), ".c-tabs [data-tab]")["text"].startswith("Erledigt")
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    from test_material import formular_neu
    from test_plan_p5d_seiten import aufbauen
    from test_plan_p6_riegen import lehrgang
    with Umgebung() as u:
        ids = aufbauen(u)
        formular_neu(u.adm, {"kategorie_id": ids["karabiner"]}, "Platzhalter-Formular", [
            {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 1", "art": "yesno", "soll": "ja"},
            {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 2", "art": "yesno", "soll": "ja"}])
        c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
        lid = lehrgang(u, c, "Platzhalter Auswahl", 3, 2)[0]
        # Die Seite gehört dem Redakteur – nur wer bearbeiten darf, hat den Umschalter „Bearbeiten / Lesen“.
        r = c.post("/api/wiki/pages", json={"title": "Platzhalter Auswahl", "parent_id": None, "content": "# Platzhalter Auswahl\n\nPlatzhaltertext."})
        assert r.status_code == 201, r.get_json()
        seite = r.json["page"]
        r = c.post(f"/api/wiki/pages/{seite['id']}/comments", json={"body": "Platzhalter-Kommentar"})
        assert r.status_code in (200, 201), r.get_json()
        for breite, hoehe, touch in ((1280, 900, False), (360, 740, True)):
            karte(u, breite, hoehe, touch)
            riegen(u, lid, breite, hoehe, touch)
            material(u, ids, breite, hoehe, touch)
            wiki(u, seite, breite, hoehe, touch)
            print(f"F16 Auswahlstil bei {breite} px bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
