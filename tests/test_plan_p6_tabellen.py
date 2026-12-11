"""Phase 6 (Neubewertung vom 07.12.2026), Paket „tabellen“:  python tests/test_plan_p6_tabellen.py  oder  pytest tests/test_plan_p6_tabellen.py

C1 = B5   Tastaturfokus: Zehn Bausteine trugen einen eigenen Ring nur in Gelb (1,21 : 1 auf Weiß) – Sortierkopf, „Ja/Nein/
          n. z.“ der Prüfung, Prüfsumme, Klappknopf der Übersicht, Dateiwahl (Materialablage, Strömipedia), Personen- und
          Rollenwahl der Freigaben, Personenwahl im Lehrgang. Jetzt überall der Ring der App (2 px Anthrazit, gelber Hof),
          wo nötig nach innen gelegt. Statisch über ALLE CSS-Dateien: kein outline in Gelb außerhalb dunkler Flächen.

Hier bleiben die Regel über alle CSS-Dateien und die Bausteine außerhalb der Materialablage (Riegenkarten, Strömipedia).
Der Materialteil (C1 an Sortierkopf, Klappknopf, Prüfsumme, „Ja/Nein/n. z.“, Dateiwahl und Freigaben; C4 Sortieren per
Tastatur, F1 Tabellen mit „Ablage“, B6 Zahlmarken, C12 Kopfzellen, C15 Rollrahmen, B12 Jahresbericht, F29 Leerzustand,
B13, B16) steht seit Dezember 2026 in test_mat_oberflaeche_listen_browser.py, F17 (Reihenfolge der Kacheln) in
test_mat_oberflaeche_browser.py.

1. Statisch: alle CSS-Dateien, Vorlagen und Skripte. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung) bei
1280 × 900 Maus; keine Konsolenfehler. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANTHRAZIT = "rgb(87, 87, 86)"


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def css_regeln(css):
    """(Selektor, Deklarationen) jeder Regel – auch in @media/@container/@supports; Kommentare vorher entfernt."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, i = [], 0
    while (auf := css.find("{", i)) >= 0:
        kopf = css[i:auf].strip()
        if kopf.startswith("@") and not kopf.startswith(("@font-face", "@page")):
            i = auf + 1                      # in den Block hinein – seine Regeln kommen als nächste
            continue
        zu = css.find("}", auf)
        out.append((" ".join(kopf.lstrip("}").split()), css[auf + 1:zu]))
        i = zu + 1
    return out


# Gelbes outline ist nur hier erlaubt. DUNKEL: Flächen, auf denen Gelb trägt (Großansicht auf Schwarz). MARKE: kein
# Fokuszeichen, sondern eine Hervorhebung, die zusätzlich zu Fläche, Text oder Rahmen steht – wer hier etwas ergänzt,
# begründet es.
GELB_DUNKEL = (".mat-lightbox .mat-lb-original:focus-visible, .mat-lightbox button:focus-visible",
               # ✕ der Großansicht (dialog.lightbox) in der Fensterecke auf der dunklen Fläche – wie die Materialablage
               # (UI/UX-Audit 11.12.2026, L4-04/L4-13); wo es über der hellen Angabenspalte steht, ist der Ring Anthrazit.
               ".lb .lb-side .close:focus-visible")
# Das Bild zur gewählten Kartenmarke (.photo-grid button.hi) stand hier bis zur Folgerunde zu Phase 6 – jetzt Anthrazit.
GELB_MARKE = (".comment.flash, mark.cq.flash, .cbadge.flash",            # kurzes Aufblinken nach dem Sprung zu einem Kommentar
              ".toastui-editor-contents a.ed-selected",                  # markierter Link im Editor (zusätzlich zur Auswahl)
              ".wiki-editor .ProseMirror-selectednode")                  # markierter Knoten im Editor
GELB = re.compile(r"var\(--gelb\)|#ffed00|#fff466|rgb\(255,\s*237,\s*0\)|\byellow\b", re.I)


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_kein_gelber_ring():
    """C1: über alle CSS-Dateien der App – kein outline in Gelb außerhalb der genannten Flächen; die zehn Bausteine tragen
    den Ring der App."""
    dateien = sorted(glob.glob(os.path.join(WURZEL, "app", "**", "*.css"), recursive=True))
    assert len(dateien) >= 5, dateien
    funde = []
    for datei in dateien:
        with open(datei, encoding="utf-8") as fh:
            for sel, dekl in css_regeln(fh.read()):
                for d in dekl.split(";"):
                    if d.strip().startswith("outline") and GELB.search(d) and sel not in GELB_DUNKEL + GELB_MARKE:
                        funde.append((os.path.relpath(datei, WURZEL), sel, d.strip()))
    assert not funde, funde
    # Die erlaubten Stellen gibt es noch – sonst gehört die Liste oben gekürzt.
    alle = "\n".join(" ".join(re.sub(r"/\*.*?\*/", "", lies(os.path.relpath(d, WURZEL)), flags=re.S).split()) for d in dateien)
    for sel in GELB_DUNKEL + GELB_MARKE:
        assert sel + " {" in alle, sel
    # Auch keine Vorlage und kein Skript setzt einen gelben Rahmen von Hand.
    for datei in glob.glob(os.path.join(WURZEL, "app", "**", "*.html"), recursive=True) + glob.glob(os.path.join(WURZEL, "app", "**", "static", "**", "*.js"), recursive=True):
        if os.sep + "vendor" + os.sep in datei:
            continue
        with open(datei, encoding="utf-8") as fh:
            for zeile in fh:
                assert not (re.search(r"outline\s*[:=]", zeile) and GELB.search(zeile)), (datei, zeile.strip()[:120])
    pr, app = lies("app/static/css/pruefungen.css"), lies("app/static/css/app.css")
    # Der Ring der App, an den alles anschließt; im Lehrgang einmal nach innen gelegt, einmal an einem Element, das den
    # Fokus vom Skript bekommt, dazu die Dateiwahl am Label. Die Bausteine der Materialablage und der Freigaben (Sortierkopf,
    # Klappknopf, Prüfsumme, „Ja/Nein/n. z.“, Dateiwahl, Personen- und Rollenwahl) misst seit Dezember 2026
    # test_mat_oberflaeche_listen_browser.py::fokusring im Browser.
    # Seit dem UI/UX-Audit (DS-06) als Tokens: --fokus-linie (2px Anthrazit), --fokus-ring (Hof).
    assert ":focus-visible { outline: var(--fokus-linie); outline-offset: 2px; box-shadow: var(--fokus-ring); }" in app
    assert ".ausb-konto:focus-visible { outline-offset: -3px; box-shadow: inset 0 0 0 5px var(--fokus-hof); }" in pr
    ring = "outline: 2px solid var(--anthrazit); outline-offset: 2px; box-shadow: 0 0 0 5px var(--fokus-hof); }"
    assert ".dateiwahl > label:has(> .dateiwahl-feld:focus-visible) { " + ring in app
    assert ".ausb-gewaehlt:focus { outline: var(--fokus-linie); outline-offset: 1px; box-shadow: var(--fokus-ring); }" in pr


# --- 2. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); "
         "document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def taste(s, key, code, vk, text=None):
    """Eine Taste wie von der Tastatur (Enter braucht text, damit ein Knopf auslöst)."""
    unten = dict(type="keyDown", key=key, code=code, windowsVirtualKeyCode=vk)
    if text:
        unten["text"] = text
    s.b.rufen("Input.dispatchKeyEvent", **unten)
    s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key=key, code=code, windowsVirtualKeyCode=vk)


def tastatur(s):
    """Einmal Tab: Danach gilt die Tastatur als Eingabegerät – ein per Skript gesetzter Fokus zeigt den Ring."""
    taste(s, "Tab", "Tab", 9)


# Der Ring am Element sel (bzw. an dem, das ihn trägt: traeger), nachdem fokus den Fokus bekommen hat.
RING = r"""((fokus, traeger) => { const f = document.querySelector(fokus); if (!f) return null;
  f.focus(); const t = traeger ? f.closest(traeger) : f, st = getComputedStyle(t);
  return { aktiv: document.activeElement === f, stil: st.outlineStyle, breite: parseFloat(st.outlineWidth), farbe: st.outlineColor,
           versatz: parseFloat(st.outlineOffset), schatten: st.boxShadow }; })(%s, %s)"""


def ring(s, fokus, traeger=None, versatz=None, hof=True, ort=""):
    r = s.js(RING % (json.dumps(fokus), json.dumps(traeger)))
    assert r and r["aktiv"], (ort, fokus, r)
    assert r["stil"] == "solid" and r["breite"] >= 2 and r["farbe"] == ANTHRAZIT, (ort, fokus, r)
    if versatz is not None:
        assert r["versatz"] == versatz, (ort, fokus, r)
    if hof:
        assert "rgba(255, 237, 0, 0.6)" in r["schatten"], (ort, fokus, r)
    return r


def fokusring(u):
    """C1 außerhalb der Materialablage: Personenwahl im Lehrgang (gewählt und Treffer) und Dateiwahl des Imports der
    Strömipedia tragen mit der Tastatur den Ring der App – an Markup wie aus dem Skript."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/riegenkarten", warten=0.5)
        assert da(s, "document.querySelector('main')")
        ohne_angebot(s)
        tastatur(s)
        s.js("""document.querySelector('main').insertAdjacentHTML('beforeend', `<div id="p6-probe">
          <div class="ausb-gewaehlt" tabindex="-1" id="p6-gewaehlt">Platzhalter Eins</div>
          <ul class="ausb-treffer"><li><button type="button" class="ausb-konto" id="p6-konto">Platzhalter Zwei</button></li></ul></div>`); true""")
        ring(s, "#p6-gewaehlt", versatz=1, ort="lehrgang gewählt")
        r = ring(s, "#p6-konto", versatz=-3, ort="lehrgang treffer")
        assert "inset" in r["schatten"], r
        s.oeffnen("/stroemipedia", warten=0.5)
        assert da(s, "document.querySelector('main')")
        ohne_angebot(s)
        tastatur(s)
        s.js("""document.querySelector('main').insertAdjacentHTML('beforeend', `<div class="dateiwahl" id="p6-probe">
          <label class="btn secondary"><input type="file" class="dateiwahl-feld" id="p6-datei">ZIP wählen</label></div>`); true""")
        ring(s, "#p6-datei", traeger="label", versatz=2, ort="import dateiwahl")
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        fokusring(u)


if __name__ == "__main__":
    test_kein_gelber_ring()
    test_browser()
    print("ok")
