"""Reste vor dem finalen Test (27.10.2026) – fünf kleine Punkte aus der Liste nach dem Merge, Teil A:
python tests/test_material_reste.py  oder  pytest tests/test_material_reste.py

  1  Langer Mangeltext im Banner der Artikelseite: ab 600 Zeichen eingeklappt, „Weiterlesen“ zeigt den Rest.
  2  Brotkrumen am Telefon in einer Zeile: lange Glieder mit „…“, ab vier Gliedern „…“ für den Mittelteil.
  3  Knopf „Produktmeldungen“ im Katalog (vorher „Meldungen“), Seitentitel ebenso.
  4  Ergebnisseite einer Prüfung ohne doppeltes „Ergebnis / Ergebnis“.
  5  Unterschrift-Dialog: Fokus beim Öffnen auf der Zeichenfläche (Rechner) bzw. dem Titel (Touch), nicht auf „Abbrechen“.

Gemessen wird im Browser (Bericht); hier die Server-Seite und die Stellen im Code, an denen die Lösungen hängen. Alle
Namen und Texte sind Platzhalter."""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import umgebung  # noqa: E402
from test_material_meine_psa import aufbau, melden, post_mangel  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def _block(text, anfang, ende="\n  }\n"):
    i = text.index(anfang)
    return text[i:text.index(ende, i) + len(ende)]


def test_mangeltext_weiterlesen():
    """1: Der Server liefert die Beschreibung ganz (auch über 600 Zeichen); eingeklappt wird nur im Banner der Artikelseite."""
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    kurz = _block(js, "  function mangelTextKurz(m, klasse) {")
    assert "const MANGEL_LANG = 600, MANGEL_ANFANG = 400;" in js
    assert "if (t.length < MANGEL_LANG) return mangelText(m, klasse);" in kurz           # kürzere Texte unverändert
    assert "m.inhalt ?" in kurz                                                          # verborgener Inhalt bleibt verborgen
    for teil in ('<span class="mat-mangel-punkte" aria-hidden="true"> …</span>', '<span class="mat-mangel-rest" hidden>${esc(t.slice(schnitt))}</span>',
                 '${esc(t.slice(0, schnitt))}', 'class="btn secondary small" data-act="mangel-weiterlesen" aria-expanded="false" aria-controls="${id}">Weiterlesen</button>'):
        assert teil in kurz, teil
    umschalten = _block(js, "  function mangelWeiterlesen(b) {")
    assert 'b.textContent = auf ? "Weniger anzeigen" : "Weiterlesen";' in umschalten and 'b.setAttribute("aria-expanded", String(auf));' in umschalten
    # Nur der Banner der Artikelseite kürzt; Hinweis in der Prüfung und erledigte Meldungen zeigen den Text ganz.
    assert '${mangelTextKurz(m, "mat-text mat-mangel-text")}' in _block(js, "  function mangelBanner(m, sperre, verwaltet, zusatz) {")
    assert "mangelTextKurz" not in _block(js, "  function mangelHinweis(liste, berichtigung) {")
    assert "mangelTextKurz" not in _block(js, "  function mangelErledigt(liste) {")
    assert '"mangel-weiterlesen": (b) => mangelWeiterlesen(b),' in js
    assert ".mat-mangel-banner .mat-mangel-mehr { margin: 2px 0 10px; }" in css
    # Unter Touch 44 px hoch wie jeder Knopf in #mat-inhalt (gemessen 99 × 44 bei 344/390 px).
    assert ":where(#mat-inhalt, #dlg, dialog .dlg-actions) .btn" in css

    lang = "Platzhalter " * 160                                                          # 1 920 Zeichen
    with tempfile.TemporaryDirectory() as tmp, post_mangel():
        t = aufbau(tmp)
        r = melden(t.w, t.art[0], lang)
        assert r.status_code == 201, r.get_data(as_text=True)
        a = t.w.get(f"/api/material/artikel/{t.art[0]}").json["artikel"]
        m = [x for x in a["maengel"] if x["offen"]][0]
        assert m["inhalt"] and m["description"].strip() == lang.strip(), len(m["description"])
        assert isinstance(m["id"], int)                                                  # für id="mangel-text-<id>"
    print("Weiterlesen bestanden.")


def test_brotkrumen_eine_zeile():
    """2: Jedes Glied in .mat-pfad-glied. Am Telefon seit Plan Phase 5d (F38) statt des gekürzten Pfads mit Lücke „…“
    nur „← Elternordner“ (das letzte verlinkte Glied) – die Lücke, ihr Knopf und ihre Regeln sind ausgebaut."""
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    pfad = _block(js, "  function pfadHtml(glieder) {")
    assert 'return liste.map((g, i) => `<span class="mat-pfad-glied">${i ? "/ " : ""}${g}</span>`).join(" ") + zurueck;' in pfad
    assert "const eltern = [...liste].reverse().find((g) => /^<a\\s/.test(g));" in pfad
    assert '<span class="mat-pfad-zurueck">${eltern.replace(/^(<a\\b[^>]*>)/, \'$1<span aria-hidden="true">← </span>\')}</span>' in pfad
    for weg in ("mat-pfad-luecke", "mat-pfad-mehr", 'pfad.classList.add("offen")'):
        assert weg not in js and weg not in css, weg
    assert ".mat-pfad:not(.offen)" not in css
    assert "\n.mat-pfad-zurueck { display: none; }\n" in css
    block = css[css.index("/* Brotkrumen am Telefon (Plan Phase 5d, F38)"):]
    block = block[:block.index("/* Zweite Nachbesserung")]
    for regel in (".mat-pfad:has(> .mat-pfad-zurueck) > .mat-pfad-glied { display: none; }",
                  ".mat-pfad > .mat-pfad-zurueck { display: block; flex: 1 1 auto; min-width: 0; }",
                  "white-space: nowrap; text-overflow: ellipsis;", ".mat-pfad-zurueck > a { display: block; min-height: 44px; line-height: 44px; }"):
        assert regel in block, regel
    # Die Prüfseite (Vorlage) hat ihre zwei Glieder ebenfalls je in einem .mat-pfad-glied.
    pruefen = lies("app/material/templates/material/pruefen.html")
    assert ('<div class="mat-pfad"><span class="mat-pfad-glied"><a href="/materialablage">Materialablage</a></span> '
            '<span class="mat-pfad-glied">/ <a href="/materialablage/pruefungen">Prüfungen</a></span></div>') in pruefen
    print("Brotkrumen bestanden.")


def test_produktmeldungen():
    """3: Knopf und Seitentitel heißen wie die Seite."""
    js = lies("app/material/static/material.js")
    assert 'href="/materialablage/katalog/meldungen">Produktmeldungen<span class="mat-meldezahl" id="kat-meldungen" hidden></span></a>' in js
    assert 'href="/materialablage/katalog/meldungen">Meldungen<' not in js
    assert '"meldungen": "Produktmeldungen"' in lies("app/material/templates/material/seite.html")
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        r = k["katalog"].get("/materialablage/katalog/meldungen")
        assert r.status_code == 200
        titel = re.sub(r"\s+", " ", re.findall(r"<title>(.*?)</title>", r.text, re.S)[0]).strip()
        assert titel == "Produktmeldungen – Materialablage – strömis.de", titel
    print("Produktmeldungen bestanden.")


def test_ergebnis_einmal():
    """4: Unter „Ergebnis“ steht die Marke, keine Zeile „Ergebnis“ mehr."""
    js = lies("app/material/static/material.js")
    box = js[js.index("      const ergebnisBox = pr.entwurf ?"):]
    box = box[:box.index("</dl></section>${protokollHtml()}</div>`;")]
    assert '<h2>Ergebnis</h2><p class="mat-ergebnis-zeile">${ergebnisMarke(pr.ergebnis)}</p><dl class="mat-daten">' in box
    assert "<dt>Ergebnis</dt>" not in box
    assert ".mat-ergebnis-zeile { margin: 0 0 10px; }" in lies("app/material/static/material.css")
    print("Ergebnis bestanden.")


def test_unterschrift_fokus():
    """5: autofocus auf Zeichenfläche bzw. Titel, gesetzt vor showModal() (sonst nähme der Dialog „Abbrechen“)."""
    js = lies("app/material/static/unterschrift.js")
    teil = js[js.index("      const start = "):js.index("      dlg.showModal();") + len("      dlg.showModal();")]
    assert 'const start = window.matchMedia("(pointer: coarse)").matches ? dlg.querySelector("h2") : canvas;' in teil
    assert "start.tabIndex = -1;" in teil and "start.autofocus = true;" in teil
    # Die Knöpfe bleiben in ihrer Reihenfolge; „Abbrechen“ trägt kein autofocus.
    assert 'data-us="ab">Abbrechen</button>' in js and "autofocus" not in js[js.index("dlg.innerHTML"):js.index("document.body.appendChild(dlg);")]
    print("Unterschrift bestanden.")


if __name__ == "__main__":
    test_mangeltext_weiterlesen()
    test_brotkrumen_eine_zeile()
    test_produktmeldungen()
    test_ergebnis_einmal()
    test_unterschrift_fokus()
