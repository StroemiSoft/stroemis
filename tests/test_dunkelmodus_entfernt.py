"""Dunkelmodus entfernt (Wunsch des Nutzers vom 08.12.2026) – strömis.de hat nur noch das helle Schema:
python tests/test_dunkelmodus_entfernt.py  oder  pytest tests/test_dunkelmodus_entfernt.py

- Kein light-dark(), kein color-scheme, kein prefers-color-scheme in den Blättern der App und der Offline-Seite.
- Kein Skript „stroemis-farbschema“ im Kopf von base.html, kein S.farbschema in common.js, kein Abschnitt „Darstellung“
  im Profil.
- Die hellen Werte und Entscheidungen aus Phase 1b bleiben: Kontraste der Token-Paare im hellen Schema, Status der
  Produktmeldungen und Fortschritt des Prüfdurchgangs über die Status-Tokens.
Alle Inhalte sind Platzhalter."""
import os
import re

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_CSS = "app/static/css/app.css"
CSS = (APP_CSS, "app/static/css/pruefungen.css", "app/material/static/material.css", "app/material/static/freigaben.css",
       "app/material/static/global.css")


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def ohne_kommentare(text):
    return re.sub(r"/\*.*?\*/|\{#.*?#\}", "", text, flags=re.S)


def tokens():
    """Die Tokens aus :root, var() aufgelöst."""
    css = ohne_kommentare(lies(APP_CSS))
    root = css[css.index(":root {"):css.index("\n}\n", css.index(":root {"))]
    werte = {k: " ".join(v.split()) for k, v in re.findall(r"(--[\w-]+):\s*([^;]+);", root)}

    def aufloesen(w):
        for _ in range(10):
            m = re.fullmatch(r"var\((--[\w-]+)\)", w)
            if not m:
                break
            w = werte[m.group(1)]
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


def test_kein_dunkles_schema():
    for f in CSS + ("app/templates/offline.html",):
        text = ohne_kommentare(lies(f))
        for wort in ("light-dark(", "color-scheme", "prefers-color-scheme", "data-farbschema"):
            assert wort not in text, (f, wort)
    for f in ("app/templates/base.html", "app/templates/profil.html", "app/static/js/common.js", "app/static/js/profile.js"):
        text = lies(f)
        for wort in ("farbschema", "data-schema", "Darstellung"):
            assert wort not in text, (f, wort)
    # Die Hilfstokens des dunklen Schemas sind wieder in den Grund-Tokens aufgegangen.
    for f in CSS + ("app/templates/offline.html",):
        assert not re.search(r"--(weiss|anthrazit|schwarz)-fest|--rot-text", lies(f)), f


def test_kontrast_hell():
    t = tokens()
    paare = [  # (Art, Vordergrund, Hintergrund)
        ("Text", "--anthrazit", "--weiss"), ("Text", "--anthrazit", "--grau-hell"), ("Text", "--schwarz", "--weiss"),
        ("Text", "--grau", "--weiss"), ("Text", "--grau", "--grau-hell"),
        ("Text", "--rot-auf-flaeche", "--rot-hell"), ("Text", "--rot-auf-flaeche", "--grau-hell"),
        ("Text", "--weiss", "--rot"), ("Text", "--weiss", "--rot-dunkel"),
        ("Text", "--status-gesperrt-auf", "--status-gesperrt"), ("Text", "--status-gesperrt-text", "--weiss"),
        ("Text", "--status-gesperrt-text", "--status-gesperrt-fl"),
        ("Text", "--status-warnung-auf", "--status-warnung"), ("Text", "--anthrazit", "--status-warnung-fl"),
        ("Text", "--status-ok-auf", "--status-ok"), ("Text", "--status-ok-text", "--weiss"), ("Text", "--status-ok-text", "--status-ok-fl"),
        ("Text", "--status-info-auf", "--status-info"), ("Text", "--status-info-text", "--weiss"),
        ("Text", "--status-info-text", "--status-info-fl"),
        ("Text", "--anthrazit", "--markierung"), ("Text", "--anthrazit", "--ok-hell"), ("Text", "--ok", "--ok-hell"),
        ("Text", "--anthrazit", "--co-rosa-fl"), ("Text", "--anthrazit", "--co-flieder-fl"), ("Text", "--anthrazit", "--co-stein-fl"),
        ("Fläche", "--status-gesperrt", "--weiss"), ("Fläche", "--status-ok", "--weiss"), ("Fläche", "--status-info", "--weiss"),
        ("Fläche", "--anthrazit", "--grau-hell"),       # Fortschritts- und Lebensdauerbalken
    ]
    for art, vorn, grund in paare:
        k = kontrast(t[vorn], t[grund])
        assert k >= (4.5 if art == "Text" else 3), (vorn, grund, t[vorn], t[grund], round(k, 2))


def test_meldungen_und_fortschritt():
    """Aus Phase 1b geblieben (Entscheidung des Nutzers zu Phase 1, Frage 4): Status der Produktmeldungen und
    Fortschritt des Prüfdurchgangs über die Status-Tokens."""
    mat = ohne_kommentare(lies("app/material/static/material.css"))
    assert ".mat-mstatus.m-offen { background: var(--status-info-fl); color: var(--status-info-text); box-shadow: inset 0 0 0 1px var(--status-info); }" in mat
    assert ".mat-mstatus.m-eingepflegt { background: var(--status-ok-fl); color: var(--status-ok-text); box-shadow: inset 0 0 0 1px var(--status-ok); }" in mat
    assert ".mat-mstatus.m-abgelehnt { background: var(--grau-hell); color: var(--grau); box-shadow: inset 0 0 0 1px var(--linie); }" in mat
    assert ".mat-fortschritt > span { display: block; height: 100%; background: var(--anthrazit); }" in mat
    assert ".mat-fortschritt > span.voll { background: var(--status-ok); }" in mat
    assert """<span${z.gesamt && fertig >= z.gesamt ? ' class="voll"' : ""} style="width:${proz}%"></span>""" in lies("app/material/static/material.js")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
