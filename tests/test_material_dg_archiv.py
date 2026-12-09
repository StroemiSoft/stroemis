"""Nachträge zum Wunsch vom 27.10.2026 (Abgeschlossene Prüfdurchgänge), die app-weit gelten:
python tests/test_material_dg_archiv.py  oder  pytest tests/test_material_dg_archiv.py

„i“ statt Erklärsatz und Namen als Einheit (Nachträge 1 und 2), Knopftexte ohne „…“ (Nachträge 3–5). Die
Prüfdurchgänge selbst (Schnittstelle, Rechte, Seite, Oberfläche) stehen seit Dezember 2026 in test_mat_durchgang.py und
test_mat_durchgang_browser.py."""
import os
import re

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def test_info_symbol_und_namen():
    """Nachtrag 1: „i“ hinter „Prüfsumme“ statt des Erklärsatzes (Knopf mit aria-label/-expanded/-describedby, Info mit
    role=tooltip und Link zur Prüfseite, 44 px am Finger). Nachtrag 2: Namen hinter „von“ und in Personenfeldern als
    Einheit (person, .mat-name)."""
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    # Seit 27.10.2026 app-weit: S.info in common.js, Aussehen in app.css (.info) – material.js nimmt sie als infoKnopf.
    common, app_css = lies("app/static/js/common.js"), lies("app/static/css/app.css")
    assert "const infoKnopf = S.info;" in js and "function infoKnopf" not in js and "mat-info" not in js + css
    info = common[common.index("function info(thema, html) {"):common.index("/* Verhalten der Info-Symbole")]
    for stelle in ('class="info-knopf" aria-label="Info zu ${esc(thema)}" aria-expanded="false"',
                   'aria-controls="${id}" aria-describedby="${id}"', '<svg viewBox="0 0 20 20"', 'aria-hidden="true" focusable="false"',
                   '<span class="info-text" role="tooltip" id="${id}" hidden>${html}</span>'):
        assert stelle in info, stelle
    assert ("const PRUEFSUMME_INFO = 'Die Prüfsumme steht im Fuß jeder Seite des PDFs. Ob eine Datei unverändert ist, "
            "zeigt die Seite <a href=\"/materialablage/pruefen\">„Echtheit prüfen“</a>.';") in js   # Name seit UI/UX B10
    assert '<dt>Prüfsumme${infoKnopf("Prüfsumme", PRUEFSUMME_INFO + mehrDazu("pruefsumme"))}</dt>' in js
    assert '<p class="help">Die Prüfsumme steht im Fuß jeder Seite des PDFs.' not in js
    assert "auf der Prüfseite prüfen</a>" not in js
    assert '· Prüfsumme${infoKnopf("Prüfsumme", (d.set_protokolle || []).length' in js
    verhalten = common[common.index("function infoZeigen(w, an, fest) {"):common.index("/* Seitentitel im Reiter")]
    for stelle in ('k.setAttribute("aria-expanded", String(an));', "t.hidden = !an;", 'e.pointerType !== "mouse"',
                   '"focusin"', '"focusout"', 'e.key !== "Escape"', "k.focus();"):
        assert stelle in verhalten, stelle
    for regel in (".info-text { position: absolute;", ".info-text[hidden] { display: none; }",
                  "@media (pointer: coarse) {\n  .info-knopf { width: 44px; height: 44px;"):
        assert regel in app_css, regel
    # Seit UI/UX D10 app-weit (app.css, .name-einheit).
    assert ".name-einheit, .mat-name { display: inline-block; max-width: 100%; overflow-wrap: anywhere; }" in app_css
    assert 'const person = (n) => `<span class="mat-name">${esc(n)}</span>`;' in js
    for stelle in ('${p.anmeldung ? ` von ${person(p.anmeldung)}` : ""}', '<dd>${person(pr.pruefer || "–")}',
                   'von ${person(d.eroeffnet_von || "–")}', 'von ${person(d.geschlossen_von || "–")}',
                   '<span class="muted">von ${person(j.user_name || "–")}</span>', 'Gemeldet von ${person(m.created_by_name || "–")}',
                   'const wer = (name) => (name ? ` von ${person(name)}` : "");',
                   "In Prüfung bei <strong>${person(a.entwurf.pruefer)}</strong>"):
        assert stelle in js, stelle
    assert js.count("person(") >= 30
    # Nie in einem Attribut (data-wer, alt, title) – dort bleibt esc().
    assert not re.search(r'="[^"<>]*\$\{person\(', js)
    print("Info-Symbol und Namen als Einheit bestanden.")


def test_knopftexte_ohne_auslassung():
    """Nachtrag 4: kein nachgestelltes „…“ in Knopf- und Menütexten aller Module (reine „…“-Knöpfe, Platzhalter,
    Ladeanzeigen und gekürzte Werte ausgenommen). Nachtrag 3: Katalog-Export ohne „von dev in die Produktion“. Nachtrag 5:
    „Änderung beantragen“ und „Bestandteile bearbeiten“ neben der Überschrift."""
    dateien = []
    for wurzel in ("app/static/js", "app/material/static", "app/templates", "app/material/templates"):
        for ordner, _, namen in os.walk(os.path.join(WURZEL, wurzel)):
            dateien += [os.path.join(ordner, n) for n in namen if n.endswith((".js", ".html")) and "vendor" not in ordner]
    funde = []
    muster = re.compile(r"[^\s>…⋯] ?(…|\.\.\.)\s*(</(button|strong|summary|a)>|<input)")
    for d in dateien:
        with open(d, encoding="utf-8") as fh:
            for nr, zeile in enumerate(fh, 1):
                for m in muster.finditer(zeile):
                    if not re.search(r"(Wird|wird|Lade|Hochladen|Prüfen, ob)[^<>]*$", zeile[:m.start() + 1]):
                        funde.append(f"{os.path.relpath(d, WURZEL)}:{nr}: {zeile.strip()[:120]}")
    assert not funde, "\n".join(funde)
    js = lies("app/material/static/material.js")
    for alt in ("Mangel melden …", "Zuordnen …", "Änderung beantragen …", "Verschieben nach …</button>", "Zuordnen an …</button>",
                "Prüfdurchgang anlegen …", "Löschen …</strong>", "Übernehmen …</button>"):
        assert alt not in js, alt
    assert '<label class="btn secondary mat-bildwahl-knopf">${esc(wort)} wählen<input' in js
    assert '{ text: "Reset-Mail senden", attrs: \'data-act="reset"\' }' in lies("app/static/js/admin.js")   # S.menue (A3)
    assert ">Seiten aus ZIP importieren</button>" in lies("app/static/js/wiki.js")
    assert "von dev in die Produktion" not in js and "Zum Sichern oder für eine andere Installation" in js
    assert ("<div class=\"abschnittskopf\"><h2>Bestandteile${infoKnopf(\"Bestandteile\", BESTANDTEILE_INFO + mehrDazu(\"bestandteile\"))}</h2>${k ? '<button class=\"btn secondary small\" "
            "data-act=\"stueckliste\">") in js
    assert ".section .abschnittskopf:has(> :not(h2, h3)) { border-bottom: 1px solid var(--linie);" in lies("app/static/css/app.css")
    print("Knopftexte ohne „…“ bestanden.")


if __name__ == "__main__":
    test_info_symbol_und_namen()
    test_knopftexte_ohne_auslassung()
