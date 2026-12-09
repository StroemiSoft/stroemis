"""Nachbesserung vor dem Merge (26.10.2026, Teil A):  python tests/test_material_vor_merge.py  oder pytest

Übrig ist die Oberfläche (statisch): B1 Jahresbericht als Karte, B2 Fokus in dialog()/confirm(), B3/B4 Tippflächen und
Toast unter pointer: coarse, Banner „gesperrt“. R1 (Rückruf nach einem bestätigten Antrag), Verbesserung 1 (Rückruf ohne
Mailserver „still“) und Verbesserung 2 (DEMO-Konto zählt nicht als Material-Verwaltung) stehen seit dem 09.12.2026 in
tests/test_mat_rueckruf.py, die Texte der Oberfläche dazu als Ablauf in tests/test_mat_antrag_browser.py („Rückrufe“);
„Bald fällig ab … Tagen“ seit Dezember 2026 in tests/test_mat_pruefung.py und …_browser.py; Schritt 30 – Kennungen und
Kontoverweise festgeschriebener Nachweise gegen SQL von Hand, frisch und 29 → 30 – seit dem 09.12.2026 in
test_mat_nachweis.py. Alles Platzhalter."""
import os
import re


def _lies(rel):
    return open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), rel), encoding="utf-8").read()


def _coarse_bloecke(css):
    """Inhalt aller @media (pointer: coarse)-Blöcke (Klammern gezählt)."""
    out = []
    for m in re.finditer(r"@media \(pointer: coarse\)\s*\{", css):
        i, tiefe = m.end(), 1
        while tiefe:
            tiefe += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        out.append(css[m.end():i - 1])
    return "\n".join(out)


def test_oberflaeche_statisch():
    """B1 Jahresbericht als Karte bis 760 px, B2 Fokus zentral in dialog()/confirm(), B3 Tippflächen und B4 Toast nur
    unter pointer: coarse (Messungen im Browser: Bericht der Nachbesserung)."""
    js = _lies("app/material/static/material.js")
    css = _lies("app/material/static/material.css")
    app_css = _lies("app/static/css/app.css")
    fg_css = _lies("app/material/static/freigaben.css")
    # B1: beide breiten Tabellen tragen die Klasse, die Containerabfrage macht sie bis 760 px zur Karte.
    assert '"mat-bericht-ordner mat-bericht-breit")' in js and '"mat-bericht-breit") : leer("Im Jahr kein Prüfdurchgang' in js
    assert "@container mat-seite (max-width: 760px) {\n  #mat-inhalt table.list.mat-bericht-breit," in css
    # B2: dialog/confirm sind eigene Hüllen, die den Auslöser merken; der alte Einzelfall ist weg.
    assert "const { esc, api, toast } = S;" in js and "function dialog(html, onOpen) {" in js
    assert "if (dlgEl && !dlgEl.open && !dlgZiel) dlgZiel = fokusZiel();" in js
    assert "return S.confirm(text, okLabel, neinLabel, opt).then((ja) => {" in js
    assert 'dlg.addEventListener("close", () => { if (knopf.isConnected) knopf.focus(); }, { once: true });' not in js
    # B3/B4: nur unter pointer: coarse; die Notiz-Regel steht hinter der Grundregel (gleiche Spezifität).
    assert ".mf-notiz > summary { padding: 11px 0; }" in _coarse_bloecke(fg_css)
    assert fg_css.index("@media (pointer: coarse) { .mf-notiz > summary") > fg_css.index(".mf-notiz > summary { cursor")
    assert ".mat-pruefen-form .btn { min-height: 44px; }" in _coarse_bloecke(css)
    touch = _coarse_bloecke(app_css)
    assert ".us-aktionen .btn { min-height: 44px; }" in touch
    # Seit Plan Phase 5d (F57) unten über den klebenden Leisten (--toast-unten), oben nur bei offener Tastatur.
    assert "#toast, #toast[popover] { bottom: calc(12px + var(--sicher-unten) + var(--toast-unten, 0px));" in touch
    assert "html.tastatur #toast:not(.bei-dialog) { bottom: auto; top: calc(var(--topbar) + 12px" in touch
    assert "#toast[popover].bei-dialog { left: var(--toast-x, 50%); bottom: auto;" in app_css     # Dialog geht vor
    # Nachtrag 1: kein grauer GESPERRT-Banner, wenn eine offene Mangelmeldung sperrt und ihr roter Banner steht.
    assert 'const sperreDurchMangel = /^Mangel gemeldet am /.test(a.lock_reason || "") && offeneMaengel.length > 0;' in js
    # Seit dem Nachtrag V7 (Runde 3) auch nicht, wenn der Sperrgrund als Zeile im Mangel-Banner steht (sperreImMangel).
    # (Seit UI/UX vor dem Merge, B7: der Banner ist ein div mit der Zeile „Empfohlen von …“, gesperrtBanner fasst die
    # Bedingung zusammen.)
    assert 'const gesperrtBanner = a.status === "gesperrt" && !sperreDurchMangel && !sperreImMangel;' in js
    assert '${gesperrtBanner ? `<div class="mat-banner s-gesperrt" role="note"><p>GESPERRT' in js
    assert 'offeneMaengel.map((m, i) => mangelBanner(m, sperreImMangel && i === 0 ? sperrText || "" : null, darf.verwalten, sperreImMangel && i === 0 ? empfZeile : "")).join("")' in js
    # Nachtrag 2: der Sperr-Banner ist rot wie der Mangel-Banner. Seit dem Maßnahmenplan vom 08.12.2026 (Phase 1) sind
    # auch Marke, Kachel und Zahl „gesperrt“ rot (--status-gesperrt; die Zahl hell mit Kante) statt Schwarz.
    assert ".mat-banner:is(.s-gesperrt, .s-lebensdauer, .s-neu) { background: var(--status-gesperrt);" in css
    assert ":is(.s-ueberfaellig, .s-lebensdauer, .s-gesperrt).mat-status { background: var(--status-gesperrt);" in css
    assert ".mat-zahl.s-gesperrt { background: var(--status-gesperrt-fl); color: var(--status-gesperrt-text);" in css
    assert "--mat-gesperrt" not in css and "--mat-lebensdauer" not in css
    print("Oberfläche (statisch) bestanden.")


if __name__ == "__main__":
    test_oberflaeche_statisch()
    print("Alle Tests der Nachbesserung vor dem Merge bestanden.")
