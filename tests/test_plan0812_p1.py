"""Maßnahmenplan vom 08.12.2026, Phase 1 „Sicherheitszustände“ (Critique 29/40 und Audit 16/20 vom 08.12.2026):
python tests/test_plan0812_p1.py  oder  pytest tests/test_plan0812_p1.py

F55  Vier Status-Tokens in app.css (:root) – --status-gesperrt (Rot), --status-warnung (Gelb, dunkle Schrift),
     --status-ok (Grün, nur „bestanden / in Ordnung“), --status-info (Blau, nur reine Information), je mit Schrift
     darauf (-auf), heller Fläche (-fl) und Schrift in der Zustandsfarbe (-text); Gelb mit dunklerer Kante (-ka). Text
     auf ihnen ≥ 4,5 : 1. Rot entlastet (Entscheidung des Nutzers): Links und h1 in Anthrazit, Links und Textknöpfe
     unterstrichen, Überfahren nicht rot; keine dunkelroten Sonderregeln für Links auf Flächen mehr.
F8   Banner „NEU – … Bis dahin nicht einsetzen.“ in --status-gesperrt mit gezeichnetem Verbotszeichen (wie gesperrt,
     Lebensdauer erreicht, Mangel, Rückruf); im Lebenslauf-PDF der rote Kasten. Marke, Kachel und Zahl „neu“ gelb.
F7   Lebensdauerbalken: Füllung Anthrazit statt Grün; Gelb und Rot über die Status-Tokens, Schwellen unverändert.
F11  Lehrgangsergebnis am Namen: Zeichen „✓“/„✗“ davor (aria-hidden), das Wort für Vorleseprogramme bleibt; Farbe aus
     den Status-Tokens (Browser: test_pruefungen_ergebnis_name.py).
F12  Bewertungsmatrix: „bestanden“ ohne grüne Fläche und ohne grünen Rand, graues „✓“; „mangelhaft“ als rote Zelle.
Schritt 7: Status-Klassen der Materialablage nur über die Status-Tokens; --mat-gesperrt/--mat-lebensdauer entfallen.

Nur statisch – die Browserprobe steht im Bericht planung/plan-0812/phase1.md. Alle Inhalte sind Platzhalter."""
import os
import re

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_CSS = "app/static/css/app.css"
MAT_CSS = "app/material/static/material.css"
RK_CSS = "app/static/css/pruefungen.css"
ZUSTAENDE = ("gesperrt", "warnung", "ok", "info")


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def ohne_kommentare(css):
    return re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), css, flags=re.S)


def tokens():
    root = lies(APP_CSS)
    root = root[root.index(":root {"):root.index("\n}\n", root.index(":root {"))]
    werte = dict(re.findall(r"(--[\w-]+):\s*([^;]+);", ohne_kommentare(root)))

    def aufloesen(w):
        while w.startswith("var("):
            w = werte[w[4:-1]].strip()
        return w
    return {k: aufloesen(v.strip()) for k, v in werte.items()}


def kontrast(a, b):
    def lum(h):
        h = h.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        f = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def test_f55_tokens_und_kontrast():
    t = tokens()
    # Auf vorhandenen Farben aufgebaut – keine neuen Farbtöne.
    roh = lies(APP_CSS)
    for name, wert in (("--status-gesperrt", "var(--rot)"), ("--status-gesperrt-text", "var(--rot-dunkel)"),
                       ("--status-gesperrt-fl", "var(--rot-hell)"), ("--status-warnung", "var(--gelb)"),
                       ("--status-warnung-auf", "var(--anthrazit)"), ("--status-warnung-ka", "var(--gelb-dunkel)"),
                       ("--status-ok", "var(--ok)"), ("--status-info", "var(--wasser)"), ("--status-info-fl", "var(--co-info-fl)")):
        assert f"{name}: {wert};" in roh, name
    for z in ZUSTAENDE:
        assert f"--status-{z}" in t and f"--status-{z}-auf" in t and f"--status-{z}-fl" in t, z
    # Text auf der Signalfarbe und in der Signalfarbe (auf Weiß und der hellen Fläche) ≥ 4,5 : 1.
    for z in ZUSTAENDE:
        assert kontrast(t[f"--status-{z}-auf"], t[f"--status-{z}"]) >= 4.5, z
        assert kontrast(t[f"--status-{z}-auf" if z == "warnung" else f"--status-{z}-text"], t[f"--status-{z}-fl"]) >= 4.5, z
        if z != "warnung":
            assert kontrast(t[f"--status-{z}-text"], t["--weiss"]) >= 4.5, z
            assert kontrast(t[f"--status-{z}"], t["--weiss"]) >= 3, z          # Kante und Marke gegen Weiß
    # Links und h1 in Anthrazit, unterstrichen; Überfahren nicht rot.
    css = ohne_kommentare(roh)
    assert "a { color: var(--anthrazit); text-decoration: underline; text-underline-offset: .15em; }" in css
    assert "a:hover { color: var(--schwarz); text-decoration-thickness: 2px; }" in css
    assert "h1 { font-size: 1.7rem; font-weight: 700; color: var(--anthrazit);" in css
    assert ".wiki-editor .toastui-editor-contents h1 { font-size: 1.7rem; color: var(--anthrazit);" in css
    assert "h1.seitentitel,\n.wiki-editor .toastui-editor-contents h1:first-child {\n  font-size: 1.7rem; line-height: 1.2; font-weight: 700; color: var(--anthrazit);" in css
    assert ".lnk { background: none; border: 0; color: var(--anthrazit);" in css and "text-decoration: underline; text-underline-offset: .15em; }" in css
    for f in (APP_CSS, MAT_CSS, RK_CSS, "app/material/static/global.css", "app/material/static/freigaben.css"):
        c = ohne_kommentare(lies(f))
        # Kein Überfahren mehr in Rot (Ausnahmen: rote Knöpfe und die Kopfleiste).
        for m in re.finditer(r"([^{}\n]*:hover[^{}]*)\{([^}]*)\}", c):
            sel, regel = m.group(1), m.group(2)
            if re.search(r"color:\s*var\(--rot(-auf-flaeche)?\)", regel):
                assert re.search(r"\.btn|\.nav|danger|mat-rr-banner", sel), (f, sel, regel)
        # Keine Links und Textknöpfe mehr im dunklen Rot.
        assert ":is(a:not(.btn), .lnk) { color: var(--rot-auf-flaeche); }" not in c, f
    assert "a.lnk { text-decoration: none; }" not in lies(MAT_CSS)
    assert "color: var(--rot)" not in lies("app/templates/offline.html").split("h1 {")[1].split("}")[0]


def test_f8_banner_neu():
    css = ohne_kommentare(lies(MAT_CSS))
    assert ".mat-banner:is(.s-gesperrt, .s-lebensdauer, .s-neu) { background: var(--status-gesperrt); color: var(--status-gesperrt-auf); }" in css
    assert ".mat-banner.s-neu { background: var(--wasser); }" not in css
    # Verbotszeichen: gezeichnet, nur Schmuck (content leer), vor jedem „nicht verwenden“-Banner.
    zeichen = re.search(r"\.mat-banner:is\(([^)]*\)[^)]*)\)::before \{([^}]*)\}", css)
    assert zeichen and all(k in zeichen.group(1) for k in (".s-neu", ".s-gesperrt", ".s-lebensdauer", ".mat-mangel-banner")), zeichen
    assert 'content: "";' in zeichen.group(2) and "border-radius: 50%;" in zeichen.group(2) and "currentColor" in zeichen.group(2)
    js = lies("app/material/static/material.js")
    assert '<p class="mat-banner s-neu">NEU – die Eingangsprüfung steht aus. Bis dahin nicht einsetzen.</p>' in js
    # Lebenslauf-PDF: Kasten „NEU“ rot wie gesperrt (seit dem UI/UX-Audit DP-08 je Banner ein Kasten aus
    # lebenslauf._hinweise; den Wortlaut neben dem Banner prüft test_ux_pdf_lebenslauf_browser).
    assert '"titel": "NEU", "text": NEU_EINGANG, "rot": True' in lies("app/material/services/lebenslauf.py")
    assert "<div class=\"kasten{{ ' rot' if hinweis.rot }}\">" in lies("app/material/templates/material/pdf/lebenslauf.html")
    # Marke, Kachel und Zahl „neu“: gelb (hell mit Kante), nicht mehr Info-Blau.
    assert ".s-neu.mat-status { background: var(--status-warnung-fl); color: var(--anthrazit); box-shadow: inset 0 0 0 1px var(--status-warnung-ka); }" in css
    assert ".mat-kachel:is(.s-bald_faellig, .s-neu) { border-top-color: var(--status-warnung-ka); }" in css
    assert ".mat-zahl.s-neu { background: var(--status-warnung-fl);" in css


def test_f7_lebensdauerbalken():
    css = ohne_kommentare(lies(MAT_CSS))
    assert ".mat-ld .mat-ld-balken > span { background: var(--anthrazit); }" in css
    assert ".mat-ld-gelb .mat-ld-balken > span { background: var(--status-warnung-ka); box-shadow: inset 0 0 0 1px var(--anthrazit); }" in css
    assert ".mat-ld-rot .mat-ld-balken > span { background: var(--status-gesperrt); }" in css
    assert ".mat-ld-verlauf > summary { cursor: pointer; color: var(--anthrazit);" in css
    # Schwellen unverändert: Die Farbe kommt weiter aus lebensdauer.artikel_json („gruen“, „gelb“, „rot“).
    assert '<div class="mat-ld mat-ld-${farbe}">' in lies("app/material/static/material.js")


def test_f11_zeichen_am_namen():
    js = lies("app/static/js/pruefungen.js")
    assert ('const ergZeichen = (tn) => (ERGEBNIS[tn.ergebnis] ? `<span class="erg-zeichen" aria-hidden="true">'
            '${tn.ergebnis === "bestanden" ? "✓" : "✗"}</span>` : "");') in js
    assert "const ergName = (tn) => `${ergZeichen(tn)}${esc(tnName(tn))}${ergVorlesen(tn)}`;" in js
    # Jeder Name mit Ergebnis läuft über ergName – kein Name mehr nur mit dem gesprochenen Wort.
    assert js.count("${ergName(tn)}") == 4 and "${esc(tnName(tn))}${ergVorlesen(tn)}" not in js.replace(
        "const ergName = (tn) => `${ergZeichen(tn)}${esc(tnName(tn))}${ergVorlesen(tn)}`;", "")
    css = ohne_kommentare(lies(RK_CSS))
    assert ":is(.tn-name, .erg-wort).erg-bestanden, .tn-kopfzeile.erg-bestanden :is(.tn-name, .linkbtn) { color: var(--status-ok-text); }" in css
    assert ":is(.tn-name, .erg-wort).erg-nicht_bestanden, .tn-kopfzeile.erg-nicht_bestanden :is(.tn-name, .linkbtn) { color: var(--status-gesperrt-text); }" in css
    assert ".erg-zeichen { font-weight: 700; text-decoration: none; display: inline-block;" in css


def test_f12_matrix():
    css = ohne_kommentare(lies(RK_CSS))
    # „bestanden“: keine eigene Fläche und kein eigener Rand mehr, graues ✓, Wort in der Schrift der Zelle.
    assert not re.search(r"\.zelle\.st-(nachpruefung_)?bestanden[^{]*\{[^}]*(background|border-color)", css)
    assert ".zelle:is(.st-bestanden, .st-nachpruefung_bestanden) .sym { color: var(--grau); font-weight: 700; }" in css
    assert not re.search(r"\.zelle\.st-bestanden \.txt", css)
    # „mangelhaft“: rote Zelle mit Wort.
    assert ".zelle.st-mangelhaft, .zelle.st-nachpruefung_mangelhaft { background: var(--status-gesperrt-fl); border-color: var(--status-gesperrt); }" in css
    assert ".zelle.st-mangelhaft .txt, .zelle.st-nachpruefung_mangelhaft .txt { color: var(--status-gesperrt-text); }" in css
    # Grün nur „bestanden“, Rot nur „mangelhaft / nicht bestanden“ – alles über die Status-Tokens.
    for regel in (".leist-titel.st-bestanden, .leist-titel.st-nachpruefung_bestanden { color: var(--status-ok-text); }",
                  ".leist-titel.st-mangelhaft, .leist-titel.st-nachpruefung_mangelhaft { color: var(--status-gesperrt-text); }",
                  ".versuch-karte.bestanden { border-left-color: var(--status-ok); }",
                  ".versuch-karte.mangelhaft { border-left-color: var(--status-gesperrt); }",
                  ".erg-zaehler .ja { color: var(--status-ok-text); }", ".erg-zaehler .nein { color: var(--status-gesperrt-text); }"):
        assert regel in css, regel


def test_schritt7_statusklassen():
    css = ohne_kommentare(lies(MAT_CSS))
    assert "--mat-gesperrt" not in css and "--mat-lebensdauer" not in css
    for regel in (".s-einsatzbereit.mat-status { background: var(--status-ok); color: var(--status-ok-auf); }",
                  ".s-bald_faellig.mat-status { background: var(--status-warnung); color: var(--status-warnung-auf); }",
                  ":is(.s-ueberfaellig, .s-lebensdauer, .s-gesperrt).mat-status { background: var(--status-gesperrt); color: var(--status-gesperrt-auf); }",
                  ".mat-kachel:is(.s-ueberfaellig, .s-lebensdauer, .s-gesperrt) { border-top-color: var(--status-gesperrt); }",
                  ".mat-zahl:is(.s-ueberfaellig, .s-lebensdauer) { background: var(--status-gesperrt); color: var(--status-gesperrt-auf); }",
                  ".mat-psa-karte:is(.s-ueberfaellig, .s-lebensdauer, .s-gesperrt, .mit-mangel) { border-left-color: var(--status-gesperrt); }",
                  ".mat-banner.mat-mangel-banner { background: var(--status-gesperrt); color: var(--status-gesperrt-auf); }"):
        assert regel in css, regel
    # Ausgesondert bleibt grau.
    assert ".s-ausgesondert.mat-status { background: var(--grau-hell); color: var(--grau);" in css
    # Die Statusklassen färben nur noch über die Status-Tokens (kein --ok, --rot, --wasser, --gelb direkt).
    for m in re.finditer(r"([^{}\n]*\.s-(einsatzbereit|bald_faellig|ueberfaellig|neu|lebensdauer|gesperrt)\b[^{}]*)\{([^}]*)\}", css):
        assert not re.search(r"var\(--(ok|rot|rot-dunkel|wasser|gelb|gelb-dunkel)\)", m.group(3)), (m.group(1), m.group(3))


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print(name, "bestanden")
