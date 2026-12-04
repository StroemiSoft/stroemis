"""Zeilenlänge der Hinweis- und Hilfetexte: python tests/test_material_textbreite.py  oder  pytest

Hilfe- und Erklärtexte ohne Kasten (.help, p.small, p.muted) und die Fußsätze des Jahresberichts in der Materialablage
haben genau eine Höchstbreite: --zeilenbreite (55ch, höchstens etwa 70 Zeichen je Zeile; seit dem Feinschliff des
Maßnahmenplans am 04.12.2026, vorher 100ch = rund 120 Zeichen nach V10 vom 27.10.2026) – keine andere Regel setzt eine
eigene. Ebenso der Grund eines ausgegrauten Knopfs (.mat-knopfgrund) und die Zeile der Recherche. Die Hilfetexte der
Leitstelle und der Riegenkarten seit dem Maßnahmenplan F15 (04.12.2026) ebenso (tests/test_plan_p4_rest.py, gemessen in
der Materialablage: tests/test_plan_p5_polish.py). Das Journal (Listenzeilen mit Tabelle) bleibt bei 90ch. Der lange
Fließtext im Wiki behält seine Lesebreite (app.css, --lesebreite).

Hinweiskästen (.notice; bis zum 04.11.2026 auch die Zeile zur Prüfanleitung .mat-wikizeile) laufen seit dem 01.11.2026
über die ganze Breite ihrer Spalte (Entscheidung des Nutzers, ersetzt „der Kasten darf schmaler sein als Felder und Tabellen“ aus V10), seit
dem 02.11.2026 auch ihr Text (Nutzer: „Text soll über die Breite vom Bildschirm gehen“; vorher Inhalt höchstens 100ch):
Kein Kasten und kein Hilfetext darin hat eine Höchstbreite – EINE Regel in app.css setzt nur den eigenen Abstand rechts.
Damit sie wirkt, setzt keine spätere Regel den Innenabstand rechts eines Kastens selbst (eigener Abstand über
--kasten-rand)."""
import os
import re

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXTKLASSEN = re.compile(r"\.(notice|help|muted|mat-text)\b|p\.small\b|\.mat-bericht-fuss\b")
REGEL_TEXT = ":where(#mat-inhalt, #mat-side) :is(.help, p.small, p.muted, .mat-bericht-fuss):not(.notice, .notice *) { max-width: var(--zeilenbreite); }"
REGEL_KASTEN = ".notice:not(dialog *) { padding-right: var(--kasten-rand, 12px); }"
KASTEN = re.compile(r"\.(notice|mat-anleitung-hinweis)\b")
# Alle Stylesheets, die auf Seiten mit Hinweiskästen geladen werden (app.css zuerst, dann die der Module).
BLAETTER = ("app/static/css/app.css", "app/static/css/pruefungen.css", "app/material/static/material.css",
            "app/material/static/freigaben.css", "app/material/static/global.css")


def lesen(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def _regeln(css):
    """(Selektor, Block) je Regel – auch in @media/@container (eine Ebene tief genügt hier)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return re.findall(r"([^{}]+)\{([^{}]*)\}", css)


def _oben(text, zeichen):
    """text an zeichen zerlegen, aber nicht innerhalb von Klammern (:is(a, b), :not(x y))."""
    teile, tiefe, puffer = [], 0, ""
    for c in text:
        tiefe += (c == "(") - (c == ")")
        if tiefe == 0 and c in zeichen:
            teile.append(puffer)
            puffer = ""
        else:
            puffer += c
    return [t for t in teile + [puffer] if t.strip()]


def _trifft_kasten(selektor):
    """Wählt der Selektor (ein Teil der Liste) den Kasten SELBST – nicht ein Element darin? Maßgeblich ist der letzte
    Teil nach dem letzten Kombinator; was in :not(…) steht, schließt aus und zählt nicht."""
    letzter = _oben(selektor.strip(), " >+~")[-1]
    return bool(KASTEN.search(re.sub(r":not\((?:[^()]|\([^()]*\))*\)", "", letzter)))


def test_texte_hoechstens_70_zeichen():
    for datei in ("app/material/static/material.css", "app/material/static/global.css"):
        css = lesen(datei)
        for selektor, block in _regeln(css):
            if TEXTKLASSEN.search(selektor) and re.search(r"(^|;|\s)max-width\s*:", block):
                regel = f"{selektor.strip()} {{ {block.strip()} }}"
                assert regel == REGEL_TEXT, f"{datei}: {regel}"
        assert "--mat-kastenmass" not in css
    mat_css = lesen("app/material/static/material.css")
    assert mat_css.count(REGEL_TEXT) == 1
    # Weitere Sätze der Materialablage mit derselben Breite; keine Regel dort setzt noch 100ch.
    assert ".mat-knopfgrund { margin: 0 0 6px; font-size: var(--fs-klein); color: var(--anthrazit); max-width: var(--zeilenbreite); }" in mat_css
    assert ".mat-recherche-zeile > span { max-width: var(--zeilenbreite); }" in mat_css
    assert ".mat-journal > li { max-width: 90ch; }" in mat_css
    assert not re.search(r"max-width:\s*100ch", re.sub(r"/\*.*?\*/", "", mat_css, flags=re.S))
    app_css = lesen("app/static/css/app.css")
    assert ".leitstelle-hilfe .accordion-body, #bereich-nutzer > p.help, #bereich-einstellungen > p.help { max-width: var(--zeilenbreite); }" in app_css
    # Riegenkarten: die Hilfetexte (auch div.help) und Beschreibungen – der Hinweiskasten nicht (F15).
    assert '.pruef .help:not(.notice, .notice *), .pruef .beschreibung-kopf .md, .leistung-karte .md-vorschau, .pruef-dlg details.beschreibung .md,\n#dlg .pl-fest > * { max-width: var(--zeilenbreite); }' in lesen("app/static/css/pruefungen.css")
    # Der Wiki-Fließtext behält seine Lesebreite.
    assert "--lesebreite: 690px;" in app_css and "max-width: calc(var(--lesebreite) + 2 * var(--lesepad));" in app_css
    print("Texte höchstens 70 Zeichen bestanden.")


def test_kaesten_und_ihr_text_ganze_breite():
    """Ein Kasten hat keine Höchstbreite (und keine feste Breite), sein Text auch nicht – über die eine Regel."""
    assert "100% - 100ch" not in lesen("app/static/css/app.css")
    app_css = lesen("app/static/css/app.css")
    assert app_css.count(REGEL_KASTEN) == 1
    # Die Regel steht direkt hinter der Grundregel des Kastens; nur die setzt den Innenabstand als Kurzform.
    grund = ".notice { background: var(--grau-hell); border-left: 4px solid var(--gelb); padding: 10px 12px; margin: 12px 0; }"
    assert app_css.index(grund) < app_css.index(REGEL_KASTEN)
    for datei in BLAETTER:
        for selektor, block in _regeln(lesen(datei)):
            regel = f"{selektor.strip()} {{ {block.strip()} }}"
            if regel in (REGEL_KASTEN, grund) or not any(_trifft_kasten(s) for s in _oben(selektor, ",")):
                continue
            eigenschaften = [e.split(":", 1)[0].strip() for e in block.split(";") if ":" in e]
            for verboten in ("max-width", "width", "max-inline-size", "inline-size"):
                assert verboten not in eigenschaften, f"{datei}: {regel}"
            # Kein späterer Innenabstand rechts – er überstimmte die Regel (die Kurzform „padding“ setzt ihn mit).
            for verboten in ("padding", "padding-right", "padding-inline", "padding-inline-end"):
                assert verboten not in eigenschaften, f"{datei}: {regel}"
    # Den Anleitungshinweis (eigener Rahmen) gibt es seit dem 02.11.2026 nicht mehr – die Anleitung steht als „i“ an der
    # Überschrift (test_module_kleinigkeiten.py).
    assert "mat-anleitung-hinweis {" not in lesen("app/material/static/material.css")
    # Gegenprobe der Prüfung selbst: Diese Regeln wären Verstöße bzw. keine.
    assert _trifft_kasten(".notice.mat-anleitung-hinweis") and _trifft_kasten("#mat-inhalt p.notice")
    assert not _trifft_kasten("#mat-inhalt .notice :is(a:not(.btn), .lnk)")
    # Die Zeile zur Prüfanleitung (.mat-wikizeile) entfiel am 04.11.2026 mit der Funktion.
    assert not any("mat-wikizeile" in lesen(b) for b in BLAETTER)
    assert not _trifft_kasten(":where(#mat-inhalt, #mat-side) :is(.help, p.small, p.muted, .mat-bericht-fuss):not(.notice)")
    print("Kästen über die ganze Breite bestanden.")


if __name__ == "__main__":
    test_texte_hoechstens_70_zeichen()
    test_kaesten_und_ihr_text_ganze_breite()
