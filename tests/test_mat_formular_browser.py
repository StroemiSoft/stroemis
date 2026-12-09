"""Prüfformulare im Browser:  python tests/test_mat_formular_browser.py  oder  pytest tests/test_mat_formular_browser.py

Der Prüfformular-Editor, das automatische Speichern, Untergruppen, der Reiter „Prüfformulare“ und „n. z.“ je Gruppe in der
Prüfung – in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium, ohne Chromium
„übersprungen“ mit rc 0. Ein Server für alle Abläufe (Plan „Tests der Materialablage nach Funktion umbauen“,
Entscheidung 3: test_material_formular_editor, …_formular_autosave, …_formular_titel, …_reiter_formulare,
…_untergruppen und …_gruppe_nz fallen dafür weg). Was diese Dateien als Quelltext von material.js, material.css und
common.js prüften, steht hier als Verhalten, je Baustein einmal gemessen; die Schnittstelle prüft test_mat_formular.py.

  1. Editor bei 1280 × 900 (Maus) und 360 × 740 (Touch): Gruppen als Zwischenzeile, Ziehen (Punkte und Gruppen, echte
     Maus- bzw. Touch-Ereignisse, Bildlauf am Rand, Esc), Menü „⋯“, „In Gruppe verschieben“, Gruppe entfernen,
     Absätze, „optional“, Getipptes überlebt jedes Neuzeichnen, Speichern in der Datenbank, Nur-Lese-Ansicht, 44 px am
     Finger; eine Gruppe ohne Griff; Absatz und HTML in der Prüfung (Wünsche vom 03. bis 04.11.2026).
  2. Automatisches Speichern (Wunsch vom 06.11.2026) und „Zuweisen“ ohne aktive Version (08.11.2026).
  3. Untergruppen im Editor, in der Nur-Lese-Ansicht und in der Prüfung (Schritt 39); die Übung mit Untergruppen.
  4. Reiter „Prüfformulare“ (Wunsch vom 05.11.2026) bei 1280 bis 344 px für Material-Verwaltung und Materialwart.
  5. „n. z.“ je Gruppe und Untergruppe und optionale Punkte in der Prüfung (Wünsche vom 05.11.2026).
Alle Inhalte sind Platzhalter."""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, freigeben, katalog_grund, pool_neu, produkt_neu, unterschrift_hinterlegen,  # noqa: E402
                      zuweisen)

GROESSEN = ((1280, 900, False), (360, 740, True))


# --- Hilfen (bis Dezember 2026 in test_material_formular_editor) --------------------------------------------------------

STRUKTUR = """JSON.stringify([...document.querySelectorAll('#fp-tabelle tbody')].map((tb) => [
  (tb.querySelector('.fp-gruppenname') || {}).value, [...tb.querySelectorAll('tr.fp-punkt .fp-text')].map((t) => t.value),
  Boolean(tb.querySelector('tr.fp-leer'))]))"""


def struktur(s):
    return json.loads(s.js(STRUKTUR))


def zeile(gi, pi):
    return f'#fp-tabelle tr.fp-punkt[data-g="{gi}"][data-i="{pi}"]'


def kopf(gi):
    return f'#fp-tabelle tr.fp-gruppenzeile[data-g="{gi}"]'


def klick(s, sel):
    befund = s.klick(sel)
    assert not befund, befund
    s.b.warten(0.25)


def tippen(s, sel, text):
    """Text am Ende eines Felds tippen (echte Eingabe; focus() setzt die Marke in einem Textfeld an den Anfang)."""
    ok = s.js(f"""(() => {{ const el = document.querySelector({json.dumps(sel)}); if (!el) return false; el.focus();
      el.setSelectionRange(el.value.length, el.value.length); return true; }})()""")
    assert ok, f"Feld „{sel}“ nicht gefunden"
    s.b.rufen("Input.insertText", text=text)


def enter(s):
    s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13, text="\r")
    s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)


def menue(s, zeilen_sel, act):
    """„⋯“ einer Zeile öffnen und einen Eintrag wählen – beides als echter Klick bzw. Tipp."""
    klick(s, f"{zeilen_sel} .fp-menue summary")
    assert s.js("Boolean(document.querySelector('#fp-tabelle details.menue[open]'))"), "Menü nicht offen"
    klick(s, f'#fp-tabelle details.menue[open] [data-act="{act}"]')


def gespeichert(s, sek=15):
    """Warten, bis der Speicherstand „Gespeichert HH:MM“ zeigt und eine Weile so bleibt (nichts mehr unterwegs)."""
    ende = time.time() + sek
    ruhig = 0
    while time.time() < ende and ruhig < 3:
        ruhig = ruhig + 1 if re.fullmatch(r"Gespeichert \d\d:\d\d", s.js("document.querySelector('#fp-stand').textContent")) else 0
        s.b.warten(0.25)
    assert ruhig >= 3, ("nicht gespeichert", s.js("document.querySelector('#fp-stand').textContent"))


def lage(s, sel, anteil=0.5):
    return s.js(f"""(() => {{ const r = document.querySelector({json.dumps(sel)}).getBoundingClientRect();
      return [r.left + r.width / 2, r.top + r.height * {anteil}]; }})()""")


def ziehen(s, von, nach, anteil=0.75, halten=0.0, esc=False, waehrend=None):
    """Am Griff der Zeile von bis auf die Stelle anteil (0 oben, 1 unten) der Zeile nach ziehen – echte Maus- bzw.
    Touch-Ereignisse. Liegt das Ziel unter dem Bild (Karten am Telefon), bleibt der Finger am unteren Rand, bis der
    Bildlauf es heraufholt. nach als (x, y): dorthin, ohne Ziel. waehrend(s) prüft vor dem Loslassen (Finger liegt noch)."""
    s.js(f"""(() => {{ const a = document.querySelector({json.dumps(von)}).getBoundingClientRect();
      const z = {json.dumps(nach)}; const b = typeof z === 'string' ? document.querySelector(z).getBoundingClientRect() : a;
      const oben = Math.min(a.top, b.top), unten = Math.max(a.bottom, b.bottom);
      window.scrollBy(0, unten - oben < innerHeight - 160 ? (oben + unten) / 2 - innerHeight / 2
        : b.top < a.top ? a.top - innerHeight * 0.7 : a.top - innerHeight * 0.25); }})()""")
    x0, y0 = lage(s, f"{von} .fp-griff")
    stand = [x0, y0]

    def hin(x, y, schritte=12):
        xa, ya = stand
        for k in range(1, schritte + 1):
            xk, yk = xa + (x - xa) * k / schritte, ya + (y - ya) * k / schritte
            if s.touch:
                s.b.rufen("Input.dispatchTouchEvent", type="touchMove", touchPoints=[{"x": xk, "y": yk}])
            else:
                s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=xk, y=yk, button="left", buttons=1)
            s.b.warten(0.02)
        stand[:] = [x, y]

    if s.touch:
        s.b.rufen("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x0, "y": y0}])
    else:
        s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=x0, y=y0)
        s.b.rufen("Input.dispatchMouseEvent", type="mousePressed", x=x0, y=y0, button="left", buttons=1, clickCount=1)
    if isinstance(nach, str):
        x1, y1 = lage(s, nach, anteil)
        oben = s.js("Math.max(0, document.querySelector('header.bauchbinde').getBoundingClientRect().bottom)")
        if y1 > s.hoehe - 80 or y1 < oben + 80:
            runter = y1 > s.hoehe - 80
            hin(x0, s.hoehe - 8 if runter else oben + 8)
            ende = time.time() + 10
            # Band im Bild: 20–75 % der Höhe – am Telefon springt das Ziel um die Höhe einer Karte, sobald die gezogene
            # Zeile davor rückt.
            im_bild = lambda y: s.hoehe * 0.2 <= y <= s.hoehe * 0.75   # noqa: E731
            while time.time() < ende and not im_bild(lage(s, nach, anteil)[1]):
                s.b.warten(0.03)
            assert im_bild(lage(s, nach, anteil)[1]), ("Bildlauf am Rand holt das Ziel nicht ins Bild", nach)
            hin(x0, lage(s, nach, anteil)[1], 2)
            x1, y1 = lage(s, nach, anteil)
        assert 60 < y1 < s.hoehe - 60, ("Ziel nicht im Bild", nach, y1)
        hin(x1, y1)
        x1, y1 = lage(s, nach, anteil)           # die gezogene Zeile hat die Lage verschoben – einmal nachfassen
        hin(x1, y1, 3)
    else:
        hin(*nach)
    if halten:
        s.b.warten(halten)
    if waehrend:
        waehrend(s)
    if esc:
        s.taste()
    if s.touch:
        # Vor dem Loslassen kurz stillhalten wie ein Finger, der ablegt (sonst schluckt Chromium den nächsten Tipp).
        s.b.warten(0.15)
        s.b.rufen("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
    else:
        s.b.rufen("Input.dispatchMouseEvent", type="mouseReleased", x=stand[0], y=stand[1], button="left", buttons=0, clickCount=1)
    s.b.warten(0.3)


def flaeche(s, sel):
    """Breite, Höhe und ob ein Tipp auf die Mitte das Element trifft – für alle sichtbaren Treffer, das kleinste zuerst."""
    return s.js(f"""(() => [...document.querySelectorAll({json.dumps(sel)})].filter((e) => e.getClientRects().length).map((e) => {{
      e.scrollIntoView({{ block: 'nearest' }}); const r = e.getBoundingClientRect();
      const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
      return [Math.round(r.width), Math.round(r.height), Boolean(t && (t === e || e.contains(t)))]; }})
      .sort((a, b) => Math.min(a[0], a[1]) - Math.min(b[0], b[1])))()""")


def tippflaechen(s, sel):
    werte = flaeche(s, sel)
    assert werte, f"„{sel}“ nicht gefunden"
    b, h, trifft = werte[0]
    assert b >= 44 and h >= 44 and trifft, (sel, werte[0])


def oeffnen(s, fid):
    s.oeffnen(f"/materialablage/katalog/formular/{fid}", warten=0.6)
    s.warte("!!document.querySelector('#fp-tabelle')")
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close())")
    s.b.warten(0.3)


def farbe(s, token):
    """Die berechnete Farbe eines Tokens (var(--…)) als rgb(…)."""
    return s.js(f"""(() => {{ const p = document.createElement('div'); p.style.color = 'var({token})'; document.body.append(p);
      const f = getComputedStyle(p).color; p.remove(); return f; }})()""")


def groesse(s, token):
    return s.js(f"""(() => {{ const p = document.createElement('div'); p.style.fontSize = 'var({token})'; document.body.append(p);
      const f = getComputedStyle(p).fontSize; p.remove(); return f; }})()""")


def ohne_fehler(s, muster=None):
    s.sammeln()
    fehler = [f for f in s.fehler if not (muster and re.search(muster, f))]
    assert not fehler, fehler


def breit_genug(s):
    assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), "waagerechter Bildlauf"


# --- 1. Editor ---------------------------------------------------------------------------------------------------------

LANG = ("Platzhalter-Gruppe mit einem sehr langen Namen, der in der Zwischenzeile ganz zu lesen ist" + "x" * 80)[:80]


def gruppe_ziehen(s, touch):
    """Gruppen per Griff am Kopf ziehen (Wunsch vom 04.11.2026): Beim Ziehen bleibt jede Zeile stehen, der Block ist
    markiert, die Einfügemarke (blau, nimmt keine Zeigerereignisse) steht an einer Grenze zwischen Gruppen; Esc bricht
    ab; der Block kommt an den Anfang und wieder ans Ende – mit seinen Punkten und dem eben getippten Namen."""
    # Herkunft: test_material_formular_editor.py::gruppe_ziehen und ::test_statisch (.fp-einfuegemarke: pointer-events
    # none, var(--wasser)).
    tippen(s, f"{kopf(2)} .fp-gruppenname", " gezogen")
    vorher = struktur(s)
    assert [g[0] for g in vorher] == ["Gruppe C", "Gruppe A neu", "Gruppe B gezogen"], vorher
    assert s.js("[...document.querySelectorAll('#fp-tabelle tr.fp-gruppenzeile')].map((tr) => tr.querySelectorAll('.fp-griff').length)") == [1, 1, 1]
    assert s.js("[...document.querySelectorAll('#fp-tabelle tr.fp-gruppenzeile .fp-griff')].every((g) => g.getAttribute('aria-hidden') === 'true')")
    lage_kopf = s.js("""(() => { const tr = document.querySelector('#fp-tabelle tr.fp-gruppenzeile'); const g = tr.querySelector('.fp-griff').getBoundingClientRect();
      const n = tr.querySelector('.fp-gruppenname').getBoundingClientRect(), m = tr.querySelector('.fp-menue').getBoundingClientRect();
      const p = document.querySelector('#fp-tabelle tr.fp-punkt .fp-griff').getBoundingClientRect();
      return [g.left - p.left, n.left - g.right, m.left - n.right, n.width / tr.getBoundingClientRect().width, m.top - n.bottom,
              Math.abs(m.right - n.right)]; })()""")
    daneben = 0 <= lage_kopf[2] <= 12
    darunter = touch and lage_kopf[4] >= -1 and lage_kopf[5] <= 2
    assert abs(lage_kopf[0]) <= 10 and 0 <= lage_kopf[1] <= 12 and (daneben or darunter) and lage_kopf[3] > 0.6, lage_kopf
    assert daneben is not touch, lage_kopf          # 1280: daneben; 360: darunter
    wasser = farbe(s, "--wasser")

    def mitten(s):
        assert struktur(s) == vorher, struktur(s)
        assert s.js("document.querySelector('#fp-tabelle tbody.fp-zieht') === document.querySelectorAll('#fp-tabelle tbody')[2]")
        marke = s.js("""(() => { const m = document.querySelector('.fp-einfuegemarke'); if (!m || m.hidden) return null;
          const r = m.getBoundingClientRect(); const c = getComputedStyle(m);
          return [r.top + r.height / 2, r.width, r.height, c.backgroundColor, c.pointerEvents]; })()""")
        assert marke and marke[1] > 200 and marke[2] >= 3, ("keine Einfügemarke", marke)
        assert marke[3] == wasser and marke[4] == "none", (marke, wasser)
        grenzen = s.js("""(() => { const r = [...document.querySelectorAll('#fp-tabelle tbody')].map((tb) => tb.getBoundingClientRect());
          return r.map((x, i) => (i ? (r[i - 1].bottom + x.top) / 2 : x.top)).concat(r[r.length - 1].bottom); })()""")
        assert abs(marke[0] - grenzen[1]) <= 2, (marke, grenzen)

    ziehen(s, kopf(2), zeile(1, 0), anteil=0.5, esc=True, waehrend=mitten)
    assert struktur(s) == vorher
    assert not s.js("document.querySelector('.fp-einfuegemarke, #fp-tabelle .fp-zieht, #fp-tabelle.fp-ziehen')")
    ziehen(s, kopf(2), kopf(0), anteil=0.1)
    assert struktur(s) == [vorher[2], vorher[0], vorher[1]], struktur(s)
    assert not s.js("document.querySelector('.fp-einfuegemarke')")
    assert s.js("document.querySelector('#fp-titel').value") == "Platzhalter Editor getippt"
    ziehen(s, kopf(0), "#fp-tabelle tbody:last-of-type tr.fp-fuss", anteil=0.9)
    assert struktur(s) == vorher, struktur(s)
    # An der Gruppe kein Menü „⋯“ und kein „Gruppe nach oben/unten“, nur der Knopf „Gruppe entfernen“.
    assert s.js(f"[...document.querySelectorAll({json.dumps(kopf(1) + ' .fp-menue > *')})].map((b) => [b.tagName, b.className, b.textContent.trim()])") == [
        ["BUTTON", "btn secondary small", "Gruppe entfernen"]]
    if touch:
        tippflaechen(s, "#fp-tabelle tr.fp-gruppenzeile .fp-menue .btn")


def eine_gruppe(u, kategorie, breite, hoehe, touch):
    """Bei nur einer Gruppe kein Griff am Kopf (die Punkte behalten ihren); mit „+ Gruppe“ haben beide Köpfe einen."""
    # Herkunft: test_material_formular_editor.py::eine_gruppe.
    _, fid = pool_neu(u.adm, kategorie, "Platzhalter eine Gruppe", [
        {"gruppe": "Gruppe A", "text": "Platzhalter 1", "art": "yesno", "soll": "nein"},
        {"gruppe": "Gruppe A", "text": "Platzhalter 2", "art": "yesno", "soll": "ja"}], aktivieren=False)
    s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
    try:
        oeffnen(s, fid)
        assert s.js("document.querySelectorAll('#fp-tabelle tr.fp-gruppenzeile').length") == 1
        assert not s.js("document.querySelector('#fp-tabelle tr.fp-gruppenzeile .fp-griff')")
        assert s.js("document.querySelectorAll('#fp-tabelle tr.fp-punkt .fp-griff').length") == 2
        klick(s, '[data-act="gruppe-neu"]')
        assert s.js("document.querySelectorAll('#fp-tabelle tr.fp-gruppenzeile .fp-griff').length") == 2
        if touch:
            tippflaechen(s, "#fp-tabelle tr.fp-gruppenzeile .fp-griff")
        ohne_fehler(s)
    finally:
        s.schliessen()


def editor(u, kategorie, breite, hoehe, touch):
    """Der Editor im Ablauf; liefert die Kennung der Version."""
    # Herkunft: test_material_formular_editor.py::ablauf, ::formular_anlegen und ::test_statisch (Menü über S.menue,
    # Einträge ohne „…“, Feld des Gruppennamens, „optional“ statt „Pflicht“, neue Punkte Ja/Nein mit Soll „ja“, Griff mit
    # touch-action nur am Griff, 44 px nur am Finger); test_material_formular_titel.py (der getippte Titel überlebt jedes
    # Neuzeichnen und geht so mit dem Speichern hinaus); test_material_ohne_kritisch.py::test_formular_editor (kein
    # „kritisch“ im Editor).
    _, fid = pool_neu(u.adm, kategorie, "Platzhalter Editor", [
        {"gruppe": "Gruppe A", "text": "Platzhalter 1", "art": "yesno", "soll": "nein"},
        {"gruppe": "Gruppe A", "text": "Platzhalter 2", "art": "yesno", "soll": "ja"},
        {"gruppe": "Gruppe B", "text": "Platzhalter 3", "art": "text"},
        {"gruppe": "Gruppe B", "text": "Platzhalter 4", "art": "number", "pflicht": False},
        {"gruppe": "", "text": "Platzhalter 5", "art": "date"}], aktivieren=False)
    s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
    try:
        oeffnen(s, fid)
        assert struktur(s) == [["Gruppe A", ["Platzhalter 1", "Platzhalter 2"], False],
                               ["Gruppe B", ["Platzhalter 3", "Platzhalter 4"], False], ["", ["Platzhalter 5"], False]]
        assert not s.js("document.querySelector('#fp-tabelle .zeichenknopf, #fp-tabelle [data-act=hoch], #fp-tabelle [data-bt]')")
        assert s.js("[...document.querySelectorAll('#fp-tabelle tr.fp-punkt .fp-optional')].map((x) => x.checked)") == [
            False, False, False, True, False]
        assert s.js("[...document.querySelectorAll('#fp-tabelle .fp-z-pflicht label')].every((l) => l.textContent.trim() === 'optional')")
        text = s.js("document.querySelector('#mat-inhalt').innerText")
        assert "Pflicht" not in s.js("document.querySelector('#fp-tabelle').innerText") and "kritisch" not in text.lower()
        assert not s.js("document.querySelector('.fp-kritisch, .fp-pflicht')")
        # Der Gruppenname: einzeiliges Textfeld mit 80 Zeichen und Namen für Bildschirmleser.
        assert s.js(f"""(() => {{ const t = document.querySelector({json.dumps(kopf(2) + ' .fp-gruppenname')});
          return [t.tagName, t.rows, t.maxLength, t.getAttribute('aria-label'), t.placeholder]; }})()""") == [
            "TEXTAREA", 1, 80, "Gruppe", "ohne Gruppe – Name eintragen"]

        tippen(s, "#fp-titel", " getippt")
        tippen(s, f"{kopf(0)} .fp-gruppenname", " neu")
        tippen(s, f"{zeile(1, 0)} .fp-text", " getippt")

        menue(s, zeile(0, 1), "punkt-runter")
        assert struktur(s)[:2] == [["Gruppe A neu", ["Platzhalter 1"], False],
                                   ["Gruppe B", ["Platzhalter 2", "Platzhalter 3 getippt", "Platzhalter 4"], False]]
        assert s.js("document.querySelector('#fp-titel').value") == "Platzhalter Editor getippt"
        if not touch:   # Der Fokus folgt dem Punkt (am Finger ebenso, dort ohne sichtbaren Ring).
            assert s.js("document.activeElement.matches(" + json.dumps(f"{zeile(1, 0)} .fp-menue summary") + ")")
        menue(s, zeile(1, 0), "punkt-hoch")
        assert struktur(s)[0][1] == ["Platzhalter 1", "Platzhalter 2"]
        menue(s, zeile(0, 1), "punkt-hoch")
        assert struktur(s)[0][1] == ["Platzhalter 2", "Platzhalter 1"]
        # Der erste Punkt hat kein „Nach oben“; die Einträge ohne Auslassungspunkte; das Menü heißt „⋯“.
        klick(s, f"{zeile(0, 0)} .fp-menue summary")
        assert not s.js("document.querySelector('#fp-tabelle details.menue[open] [data-act=punkt-hoch]')")
        eintraege = s.js("""(() => { const m = document.querySelector('#fp-tabelle details.menue[open]');
          return [m.querySelector('summary').textContent.trim(), [...m.querySelectorAll('[data-act]')].map((b) => b.textContent.trim())]; })()""")
        assert eintraege[0] == "⋯" and eintraege[1][:2] == ["Nach unten", "In Gruppe verschieben"], eintraege
        assert "Entfernen" in eintraege[1] and not any("…" in e for e in eintraege[1]), eintraege
        if touch:
            tippflaechen(s, "#fp-tabelle details.menue[open] .menue-liste button")
        s.taste()
        s.b.warten(0.2)

        ziehen(s, zeile(0, 1), zeile(0, 0), anteil=0.2)
        assert struktur(s)[0][1] == ["Platzhalter 1", "Platzhalter 2"], struktur(s)
        ziehen(s, zeile(0, 0), zeile(1, 1), anteil=0.8)
        assert struktur(s)[:2] == [["Gruppe A neu", ["Platzhalter 2"], False],
                                   ["Gruppe B", ["Platzhalter 3 getippt", "Platzhalter 4", "Platzhalter 1"], False]]
        ziehen(s, zeile(1, 2), kopf(1), anteil=0.8)
        assert struktur(s)[1][1] == ["Platzhalter 1", "Platzhalter 3 getippt", "Platzhalter 4"]
        vorher = struktur(s)
        ziehen(s, zeile(1, 0), zeile(2, 0), anteil=0.8, esc=True)
        assert struktur(s) == vorher
        assert s.js("document.querySelector('#fp-titel').value") == "Platzhalter Editor getippt"
        s.js("window.scrollTo(0, 0)")
        s.js("document.querySelector(" + json.dumps(f"{zeile(0, 0)}") + ").scrollIntoView({ block: 'start' })")
        s.js("window.scrollBy(0, -120)")
        y_vorher = s.js("scrollY")
        ziehen(s, zeile(0, 0), (breite / 2, hoehe - 6), halten=0.6, esc=True)
        assert s.js("scrollY") > y_vorher + 20, ("kein Bildlauf am Rand", y_vorher, s.js("scrollY"))
        assert struktur(s) == vorher

        menue(s, zeile(2, 0), "punkt-gruppe")
        assert s.warte("!!document.querySelector('#dlg[open] .fp-gruppenwahl')")
        if touch:
            tippflaechen(s, "#dlg[open] .fp-wahl:not(.fp-wahl-weg)")
        assert s.js("document.querySelector('#dlg[open] input[name=fp-ziel][value=\"2\"]').disabled")
        klick(s, '#dlg[open] .fp-wahl:has(input[value="0"])')
        klick(s, "#fp-gruppe-ok")
        assert struktur(s) == [["Gruppe A neu", ["Platzhalter 2", "Platzhalter 5"], False],
                               ["Gruppe B", ["Platzhalter 1", "Platzhalter 3 getippt", "Platzhalter 4"], False],
                               ["", [], True]]
        menue(s, zeile(1, 2), "punkt-gruppe")
        assert s.warte("!!document.querySelector('#dlg[open] .fp-gruppenwahl')")
        tippen(s, "#fp-neue-gruppe", "Gruppe C")
        assert s.js("document.querySelector('#dlg[open] input[name=fp-ziel][value=neu]').checked")
        klick(s, "#fp-gruppe-ok")
        st = struktur(s)
        assert st[3] == ["Gruppe C", ["Platzhalter 4"], False] and st[2] == ["", [], True], st
        assert s.js("document.querySelector('#fp-tabelle tr.fp-leer').textContent").strip().startswith("Die Gruppe ist leer")

        assert not s.js(f"document.querySelector({json.dumps(kopf(2) + ' .fp-menue summary')})")
        klick(s, f'{kopf(2)} .fp-menue [data-act="gruppe-weg"]')
        assert not s.js("document.querySelector('dialog[open]')")
        assert [g[0] for g in struktur(s)] == ["Gruppe A neu", "Gruppe B", "Gruppe C"]
        ziehen(s, kopf(2), kopf(0), anteil=0.1)
        assert [g[0] for g in struktur(s)] == ["Gruppe C", "Gruppe A neu", "Gruppe B"], struktur(s)
        klick(s, f'{kopf(1)} .fp-menue [data-act="gruppe-weg"]')
        assert s.warte("!!document.querySelector('dialog[open] #c-titel')")
        assert s.js("document.querySelector('dialog[open] #c-titel').textContent") == "Gruppe „Gruppe A neu“ mit 2 Prüfpunkten entfernen?"
        klick(s, "dialog[open] #c-no")
        assert [g[0] for g in struktur(s)] == ["Gruppe C", "Gruppe A neu", "Gruppe B"]

        gruppe_ziehen(s, touch)

        menue(s, zeile(2, 0), "punkt-weg")
        assert struktur(s)[2][1] == ["Platzhalter 3 getippt"]
        if touch:
            tippflaechen(s, "#fp-tabelle tr.fp-fuss .btn")
        klick(s, '#fp-tabelle tr.fp-fuss [data-act="punkt-neu"][data-g="0"]')
        assert struktur(s)[0][1] == ["Platzhalter 4", ""]
        # Ein neuer Punkt: Ja/Nein mit Soll „ja“, Pflicht (Häkchen „optional“ leer).
        assert s.js(f"""(() => {{ const tr = document.querySelector({json.dumps(zeile(0, 1))});
          return [tr.querySelector('.fp-art').value, (tr.querySelector('.fp-soll') || {{}}).value, tr.querySelector('.fp-optional').checked]; }})()""") == [
            "yesno", "ja", False]
        tippen(s, f"{zeile(0, 1)} .fp-text", "Platzhalter neu")
        hoehe_vorher = s.js("document.querySelector(" + json.dumps(f"{zeile(0, 1)} .fp-text") + ").offsetHeight")
        enter(s)
        s.b.rufen("Input.insertText", text="Absatz zwei")
        feld = s.js("(() => { const t = document.querySelector(" + json.dumps(f"{zeile(0, 1)} .fp-text") + ");"
                    " return [t.value, t.offsetHeight]; })()")
        assert feld[0] == "Platzhalter neu\nAbsatz zwei" and feld[1] > hoehe_vorher, (feld, hoehe_vorher)
        klick(s, f"{zeile(0, 1)} .fp-z-pflicht label")
        assert s.js("document.querySelector(" + json.dumps(f"{zeile(0, 1)} .fp-optional") + ").checked")
        tippen(s, f"{kopf(0)} .fp-gruppenname", "")
        enter(s)
        assert "\n" not in s.js("document.querySelector(" + json.dumps(f"{kopf(0)} .fp-gruppenname") + ").value")
        klick(s, '[data-act="gruppe-neu"]')
        st = struktur(s)
        assert st[3] == ["", [""], False], st
        if not touch:
            assert s.js("document.activeElement.matches(" + json.dumps(f"{kopf(3)} .fp-gruppenname") + ")")
        tippen(s, f"{kopf(3)} .fp-gruppenname", LANG)
        tippen(s, f"{zeile(3, 0)} .fp-text", "Platzhalter lang")
        ziehen(s, kopf(3), kopf(0), anteil=0.1)
        assert struktur(s) == [[LANG, ["Platzhalter lang"], False], ["Gruppe C", ["Platzhalter 4", "Platzhalter neu\nAbsatz zwei"], False],
                               ["Gruppe A neu", ["Platzhalter 2", "Platzhalter 5"], False],
                               ["Gruppe B gezogen", ["Platzhalter 3 getippt"], False]], struktur(s)
        assert s.js("document.querySelector(" + json.dumps(f"{zeile(1, 1)} .fp-optional") + ").checked")
        s.js("(() => { const a = document.querySelector(" + json.dumps(f"{zeile(0, 0)} .fp-art") + "); a.value = 'text';"
             " a.dispatchEvent(new Event('change', { bubbles: true })); })()")
        s.b.warten(0.2)
        lang = s.js("(() => { const t = document.querySelector(" + json.dumps(f"{kopf(0)} .fp-gruppenname") + ");"
                    " return [t.value, t.scrollHeight - t.clientHeight, t.scrollWidth - t.clientWidth]; })()")
        assert lang[0] == LANG and len(LANG) == 80 and lang[1] <= 1 and lang[2] <= 1, lang
        assert s.js("document.querySelector('#fp-titel').value") == "Platzhalter Editor getippt"
        # Der gespeicherte Titel steht weiter in der Überschrift, bis gespeichert ist; das Feld zeigt das Getippte.

        griff = "#fp-tabelle .fp-griff"
        if touch:
            for sel in (griff, "#fp-tabelle tr.fp-gruppenzeile .fp-griff", "#fp-tabelle tr.fp-punkt .fp-menue summary",
                        '#fp-tabelle tr.fp-gruppenzeile .fp-menue [data-act="gruppe-weg"]',
                        "#fp-tabelle .fp-z-pflicht label"):
                tippflaechen(s, sel)
            assert s.js(f"getComputedStyle(document.querySelector('{griff}')).touchAction") == "none"
            assert s.js("getComputedStyle(document.querySelector('#fp-tabelle tr.fp-punkt')).touchAction") == "auto"
        else:
            # 44 px nur am Finger: mit der Maus bleiben Griff und „⋯“ klein.
            klein = s.js(f"""[...document.querySelectorAll('{griff}, #fp-tabelle tr.fp-punkt .fp-menue summary')].filter((e) => e.getClientRects().length)
              .map((e) => Math.round(e.getBoundingClientRect().height))""")
            assert klein and max(klein) < 44, klein
        breit_genug(s)

        gespeichert(s)
        zeilen = u.sql("SELECT group_name, label, editor, mandatory FROM mat_checklist_item WHERE form_id = ? ORDER BY position", (fid,))
        assert [(z["group_name"], z["label"]) for z in zeilen] == [
            (LANG, "Platzhalter lang"), ("Gruppe C", "Platzhalter 4"), ("Gruppe C", "Platzhalter neu\nAbsatz zwei"),
            ("Gruppe A neu", "Platzhalter 2"), ("Gruppe A neu", "Platzhalter 5"),
            ("Gruppe B gezogen", "Platzhalter 3 getippt")], zeilen
        assert zeilen[0]["editor"] == "text"
        assert [z["mandatory"] for z in zeilen] == [1, 0, 0, 1, 1, 1], zeilen
        assert u.sql("SELECT title FROM mat_form WHERE id = ?", (fid,))[0]["title"] == "Platzhalter Editor getippt"
        assert s.js("document.querySelector('#fp-kopftitel').textContent") == "Platzhalter Editor getippt"
        assert struktur(s)[0][0] == LANG
        ohne_fehler(s)
    finally:
        s.schliessen()

    # Nur lesen (Mitglied): dieselben Zwischenzeilen, ohne Griff, Menü und Felder; „optional“ nur als Marke.
    m = u.seite("mitglied", breite, hoehe, touch, angebot=False)
    try:
        oeffnen(m, fid)
        koepfe = m.js("[...document.querySelectorAll('#fp-tabelle tr.fp-gruppenzeile th')].map((t) => t.textContent.trim())")
        assert koepfe == [LANG, "Gruppe C", "Gruppe A neu", "Gruppe B gezogen"], koepfe
        assert not m.js("document.querySelector('#fp-tabelle .fp-griff, #fp-tabelle .fp-menue, #fp-tabelle textarea, #fp-stand')")
        assert m.js("document.querySelectorAll('#fp-tabelle tbody tr:not(.fp-gruppenzeile)').length") == 6
        assert m.js("(() => { const t = document.querySelector('#fp-tabelle tr.fp-gruppenzeile th'); return t.scrollWidth <= t.clientWidth; })()"), \
            "langer Gruppenname abgeschnitten"
        absatz = m.js("""(() => { const t = [...document.querySelectorAll('#fp-tabelle .mat-mehrzeilig')].find((x) => x.textContent.includes('Absatz zwei'));
          return t && [t.innerText, getComputedStyle(t).whiteSpace, t.getClientRects().length]; })()""")
        assert absatz and absatz[0] == "Platzhalter neu\nAbsatz zwei" and absatz[1] == "pre-line", absatz
        marken = m.js("""[...document.querySelectorAll('#fp-tabelle tbody tr:not(.fp-gruppenzeile)')].map((tr) =>
          [tr.querySelector('.mat-mehrzeilig').textContent, tr.lastElementChild.innerText.trim()])""")
        assert marken == [["Platzhalter lang", ""], ["Platzhalter 4", "optional"], ["Platzhalter neu\nAbsatz zwei", "optional"],
                          ["Platzhalter 2", ""], ["Platzhalter 5", ""], ["Platzhalter 3 getippt", ""]], marken
        assert m.js("document.querySelectorAll('#fp-tabelle .badge').length") == 2
        assert "Pflicht" not in m.js("document.querySelector('#fp-tabelle').innerText")
        breit_genug(m)
        ohne_fehler(m)
    finally:
        m.schliessen()
    return fid


def pruefer_freigeben(u):
    """Die Prüferin der Übungsumgebung liest und prüft in der „Übung Gliederung“; liefert deren Kennung."""
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    freigeben(u.adm, gid, u.ids["pruefer"], "lesen")
    freigeben(u.adm, gid, u.ids["pruefer"], "pruefen")
    return gid


def entwurf(u, fid, kategorie, produkt):
    """Das Formular (Version fid) aktiv und Standard der Kategorie, ein neuer Artikel des Produkts in der „Übung
    Gliederung“ und ein Prüfentwurf der Prüferin dafür – liefert die Antwort zum Entwurf."""
    from einfuehrung_browser import PASSWORT, mail
    if not u.sql("SELECT active FROM mat_form WHERE id = ?", (fid,))[0]["active"]:
        assert u.adm.post(f"{API}/formulare/{fid}/aktivieren", json={}).status_code == 200
    pf = u.sql("SELECT formular_id FROM mat_form WHERE id = ?", (fid,))[0]["formular_id"]
    r = zuweisen(u.adm, pf, kategorien=[kategorie])
    assert r.status_code == 200, r.get_json()
    gid = pruefer_freigeben(u)
    r = u.adm.post(f"{API}/artikel", json={"product_id": produkt, "folder_id": gid, "manufactured_on": "2025-01"})
    assert r.status_code == 201, r.get_json()
    p = u._anmelden(mail("pruefer"), PASSWORT)
    r = p.post(f"{API}/artikel/{r.json['artikel']['id']}/pruefungen", json={})
    assert r.status_code == 201, r.get_json()
    return r.json["pruefung"]


def pruefung_und_xss(u, ids, fid):
    """Prüfungsansicht (offener Entwurf) zeigt den Absatz; HTML im Punkttext bleibt Text – im Formular wie in der Prüfung."""
    # Herkunft: test_material_formular_editor.py::pruefung_und_xss.
    r = u.adm.get(f"{API}/formulare/{fid}")
    punkte = r.json["formular"]["punkte"] + [{"gruppe": "", "text": "<img src=x onerror=\"window.__xss=1\">\n<b>fett</b>",
                                              "art": "yesno", "soll": "nein"}]
    assert u.adm.put(f"{API}/formulare/{fid}", json={"punkte": punkte}).status_code == 200
    pr = entwurf(u, fid, ids["gurte"], ids["gurt"])
    assert "Platzhalter neu\nAbsatz zwei" in [x["text"] for x in pr["punkte"]]
    for breite, hoehe, touch in GROESSEN:
        s = u.seite("pruefer", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/materialablage/pruefung/{pr['id']}", warten=0.6)
            assert s.warte("!!document.querySelector('.mat-punkt-text')")
            texte = s.js("[...document.querySelectorAll('.mat-punkt-text')].map((t) => [t.innerText, getComputedStyle(t).whiteSpace])")
            assert ["Platzhalter neu\nAbsatz zwei", "pre-line"] in texte, texte
            assert ['<img src=x onerror="window.__xss=1">\n<b>fett</b>', "pre-line"] in texte, texte
            assert not s.js("window.__xss || document.querySelector('.mat-punkt-text img, .mat-punkt-text b')")
            s.oeffnen(f"/materialablage/katalog/formular/{fid}", warten=0.6)
            assert s.warte("!!document.querySelector('#fp-tabelle')")
            assert not s.js("window.__xss || document.querySelector('#fp-tabelle img, #fp-tabelle b')")
            breit_genug(s)
            ohne_fehler(s)
        finally:
            s.schliessen()


# --- 2. Automatisches Speichern ------------------------------------------------------------------------------------------

PUNKTE_AUTOSAVE = [{"gruppe": "Gruppe A", "text": "Platzhalter 1", "art": "yesno", "soll": "ja"},
                   {"gruppe": "Gruppe A", "text": "Platzhalter 2", "art": "text"},
                   {"gruppe": "Gruppe B", "untergruppe": "Untergruppe B1", "text": "Platzhalter 3", "art": "yesno",
                    "soll": "nein"},
                   {"gruppe": "Gruppe B", "text": "Platzhalter 4", "art": "number"}]
# Mitschnitt der Anfragen der Seite (Methode, Pfad, keepalive) – über einen Umschlag um window.fetch.
MITSCHNITT = """(() => { if (window.__anfragen) return true; window.__anfragen = []; const f = window.fetch;
  window.fetch = (u, i) => { i = i || {}; window.__anfragen.push({ m: i.method || 'GET', u: String(u), k: !!i.keepalive });
    return f(u, i); }; return true; })()"""


def stand(s):
    return s.js("document.querySelector('#fp-stand').textContent")


def titel_db(u, fid):
    return u.sql("SELECT title FROM mat_form WHERE id = ?", (fid,))[0]["title"]


def punkte_db(u, fid):
    return [(z["group_name"], z["untergruppe"], z["label"], z["editor"], z["mandatory"], z["expected_value"])
            for z in u.sql("SELECT * FROM mat_checklist_item WHERE form_id = ? ORDER BY position", (fid,))]


def bis(bedingung, sek=5, schritt=0.05):
    """Bis bedingung() wahr ist – liefert die vergangene Zeit, sonst None."""
    los = time.time()
    while time.time() - los < sek:
        if bedingung():
            return time.time() - los
        time.sleep(schritt)
    return None


def puts(u, fid):
    return sum(1 for m, p, _r in u.protokoll if m == "PUT" and p == f"{API}/formulare/{fid}")


def angehalten(s, sek=5):
    """Die nächste angehaltene Anfrage (Fetch.requestPaused) – oder None."""
    ende = time.time() + sek
    while time.time() < ende:
        for e in list(s.b.ereignisse):
            if e.get("method") == "Fetch.requestPaused":
                s.b.ereignisse.remove(e)
                return e["params"]
        s.b.warten(0.1)
    return None


def erwartete_fehler(s, muster):
    """Konsolenfehler sammeln; die erwarteten (Ablehnungen, abgebrochene Anfragen) fallen heraus."""
    s.sammeln()
    s.fehler = [f for f in s.fehler if not re.search(muster, f)]


def form_journal(u, fid):
    return [(z["user_name"], z["action"], json.loads(z["before_json"]) if z["before_json"] else None,
             json.loads(z["after_json"]) if z["after_json"] else None)
            for z in u.sql("SELECT user_name, action, before_json, after_json FROM mat_audit WHERE entity = 'form' "
                           "AND entity_id = ? ORDER BY id", (fid,))]


def journal_stand(eintraege):
    stand_ = {}
    for _w, _a, _v, nachher in eintraege:
        stand_.update({k: nachher[k] for k in ("title", "punkte") if nachher and k in nachher})
    return stand_


def db_stand(app, fid):
    with app.app_context():
        from app.material.services import katalog
        return katalog._form_stand(fid)


def autosave(u, kategorie, breite, hoehe, touch):
    """Kein „Speichern“: Tippen → „Ungespeichert“, nach einer Sekunde Ruhe gespeichert; Strukturänderungen sofort, ein
    leerer neuer Punkt erst mit Text; Titel leer und Untergruppe ohne Namen am Feld, ohne den Fokus zu nehmen; eine
    Ablehnung des Servers am Feld des Punkts; Reihenfolge bei schnellen Änderungen; 10 s ohne Antwort und kein Netz
    (nur 1280); Verlassen gleich nach dem Tippen speichert noch (keepalive); mit einem Fehler fragt der Browser vor dem
    Verlassen; „Aktivieren“ wartet auf das Speichern; Journal mit einem Eintrag statt vieler; 44 px am Finger."""
    # Herkunft: test_material_formular_autosave.py::ablauf und ::test_statisch (Knopfsprache, Live-Region, Texte des
    # Stands, eine Anfrage zur Zeit, keepalive, feldFehler ohne Fokus, Stand klein und grau, Fehler rot).
    _, fid = pool_neu(u.adm, kategorie, "Platzhalter Autosave", PUNKTE_AUTOSAVE, aktivieren=False)
    s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
    try:
        oeffnen(s, fid)
        assert not s.js("document.querySelector('[data-act=speichern]')")
        assert s.js("document.querySelector('[data-act=gruppe-neu]').className") == "btn secondary"
        assert s.js("""(() => { const e = document.querySelector('.page-head .btn-row > #fp-stand');
          return e && [e.getAttribute('role'), e.getAttribute('aria-live'), e.textContent]; })()""") == ["status", "polite", ""]
        assert not s.js("[...document.querySelectorAll('#mat-inhalt .btn:not(.secondary)')].filter((b) => b.getClientRects().length).length")
        # Der Stand: klein und grau.
        assert s.js("[getComputedStyle(document.querySelector('#fp-stand')).color, getComputedStyle(document.querySelector('#fp-stand')).fontSize]") == [
            farbe(s, "--grau"), groesse(s, "--fs-klein")]

        knopf = "(() => { const r = document.querySelector('.page-head [data-act=aktivieren]').getBoundingClientRect(); return [r.left, r.top + scrollY]; })()"
        lage0 = s.js(knopf)
        s.js(MITSCHNITT)
        tippen(s, "#fp-titel", " getippt")
        assert stand(s) == "Ungespeichert"
        assert s.js(knopf) == lage0
        assert titel_db(u, fid) == "Platzhalter Autosave"
        gespeichert(s)
        assert s.js(knopf) == lage0
        assert titel_db(u, fid) == "Platzhalter Autosave getippt"
        assert s.js("document.activeElement.id") == "fp-titel"
        assert s.js("document.querySelector('#fp-kopftitel').textContent") == "Platzhalter Autosave getippt"
        assert "Platzhalter Autosave getippt" in s.js("document.querySelector('.mat-versionen').textContent")
        # Getipptes geht mit keepalive hinaus (überlebt das Verlassen der Seite).
        assert s.js(f"window.__anfragen.filter((a) => a.m === 'PUT' && a.u.endsWith('/formulare/{fid}')).map((a) => a.k)") == [True]
        tippen(s, f"{zeile(0, 1)} .fp-text", " getippt")
        gespeichert(s)
        assert punkte_db(u, fid)[1][2] == "Platzhalter 2 getippt"

        menue(s, zeile(0, 0), "punkt-runter")
        assert bis(lambda: [p[2] for p in punkte_db(u, fid)][:2] == ["Platzhalter 2 getippt", "Platzhalter 1"], 0.9), punkte_db(u, fid)
        klick(s, f"{zeile(0, 0)} .fp-z-pflicht label")
        assert bis(lambda: punkte_db(u, fid)[0][4] == 0, 0.9), punkte_db(u, fid)
        s.js(f"""(() => {{ const a = document.querySelector({json.dumps(zeile(0, 0) + ' .fp-art')}); a.value = 'date';
          a.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()""")
        assert bis(lambda: punkte_db(u, fid)[0][3] == "date", 0.9), punkte_db(u, fid)
        ziehen(s, zeile(0, 1), zeile(0, 0), anteil=0.2)
        assert bis(lambda: [p[2] for p in punkte_db(u, fid)][:2] == ["Platzhalter 1", "Platzhalter 2 getippt"], 0.9), punkte_db(u, fid)
        gespeichert(s)
        vorher = puts(u, fid)
        klick(s, '#fp-tabelle tr.fp-fuss [data-act="punkt-neu"][data-g="0"]')
        s.b.warten(1.4)
        assert puts(u, fid) == vorher and len(punkte_db(u, fid)) == 4 and not stand(s).startswith("Nicht"), stand(s)
        tippen(s, f"{zeile(0, 2)} .fp-text", "Platzhalter neu")
        gespeichert(s)
        assert [p[2] for p in punkte_db(u, fid)][:3] == ["Platzhalter 1", "Platzhalter 2 getippt", "Platzhalter neu"]
        menue(s, zeile(0, 2), "punkt-weg")
        assert bis(lambda: len(punkte_db(u, fid)) == 4, 0.9), punkte_db(u, fid)
        gespeichert(s)

        geschrieben = puts(u, fid)
        s.js("(() => { const t = document.querySelector('#fp-titel'); t.focus(); t.select(); })()")
        s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="Backspace", code="Backspace", windowsVirtualKeyCode=8)
        s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="Backspace", code="Backspace", windowsVirtualKeyCode=8)
        tippen(s, f"{zeile(1, 0)} .fp-text", " ohne Titel")
        assert s.warte("document.querySelector('#fp-stand').textContent === 'Nicht gespeichert – Titel fehlt'", 4)
        assert s.js("""(() => { const t = document.querySelector('#fp-titel'); const p = document.getElementById(t.id + '-fehler');
          return [t.getAttribute('aria-invalid'), p && p.textContent, p && p.getAttribute('role')]; })()""") == [
            "true", "Ein Prüfformular braucht einen Titel.", "alert"]
        assert s.js(f"document.activeElement.matches({json.dumps(zeile(1, 0) + ' .fp-text')})")
        assert s.js("document.querySelector('#fp-stand').classList.contains('mat-warn')")
        # Der Fehler im Stand: rot.
        assert s.js("getComputedStyle(document.querySelector('#fp-stand')).color") == farbe(s, "--rot")
        assert s.js(knopf) == lage0
        assert puts(u, fid) == geschrieben and titel_db(u, fid) == "Platzhalter Autosave getippt"
        tippen(s, "#fp-titel", "Platzhalter neuer Titel")
        gespeichert(s)
        assert titel_db(u, fid) == "Platzhalter neuer Titel" and "Platzhalter 4 ohne Titel" in [p[2] for p in punkte_db(u, fid)]
        assert s.js("document.querySelector('#fp-titel').getAttribute('aria-invalid')") is None

        punkt_b = '#fp-tabelle tr.fp-punkt[data-g="1"][data-u="0"][data-i="0"]'
        s.js(f"""(() => {{ const a = document.querySelector({json.dumps(punkt_b + ' .fp-soll')}); a.value = '';
          a.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()""")
        assert s.warte("document.querySelector('#fp-stand').textContent.startsWith('Nicht gespeichert – Prüfpunkt 4 (Ja/Nein)')", 4), stand(s)
        assert s.js(f"""(() => {{ const t = document.querySelector({json.dumps(punkt_b + ' .fp-soll')}); const p = document.getElementById(t.id + '-fehler');
          return [t.getAttribute('aria-invalid'), p && p.textContent]; }})()""") == [
            "true", "Prüfpunkt 4 (Ja/Nein) braucht den Sollwert „ja“ oder „nein“."]
        assert punkte_db(u, fid)[3][5] == "nein"
        s.js(f"""(() => {{ const a = document.querySelector({json.dumps(punkt_b + ' .fp-soll')}); a.value = 'ja';
          a.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()""")
        gespeichert(s)
        assert punkte_db(u, fid)[3][5] == "ja"
        erwartete_fehler(s, r"status of 400")

        ug = '#fp-tabelle tr.fp-ug-zeile[data-g="1"][data-u="0"] .fp-ug-name'
        s.js(f"""(() => {{ const t = document.querySelector({json.dumps(ug)}); t.value = '';
          t.dispatchEvent(new Event('input', {{ bubbles: true }})); }})()""")
        assert s.warte("document.querySelector('#fp-stand').textContent === 'Nicht gespeichert – Untergruppe ohne Namen'", 4)
        tippen(s, ug, "Untergruppe neu")
        gespeichert(s)
        assert punkte_db(u, fid)[3][1] == "Untergruppe neu"

        s.sammeln()
        s.b.rufen("Fetch.enable", patterns=[{"urlPattern": f"*{API}/formulare/{fid}", "requestStage": "Request"}])
        try:
            tippen(s, "#fp-titel", " A")
            p1 = angehalten(s)
            assert p1 and p1["request"]["method"] == "PUT" and json.loads(p1["request"]["postData"])["titel"] == "Platzhalter neuer Titel A"
            assert stand(s) == "Speichert …"
            tippen(s, "#fp-titel", " B")
            menue(s, zeile(0, 0), "punkt-runter")
            assert angehalten(s, 1.6) is None, "zweite Anfrage, während die erste läuft"
            assert stand(s) == "Speichert …"
            s.b.rufen("Fetch.continueRequest", requestId=p1["requestId"])
            p2 = angehalten(s)
            koerper = json.loads(p2["request"]["postData"])
            assert koerper["titel"] == "Platzhalter neuer Titel A B" and [p["text"] for p in koerper["punkte"]][:2] == [
                "Platzhalter 2 getippt", "Platzhalter 1"], koerper
            s.b.rufen("Fetch.continueRequest", requestId=p2["requestId"])
            gespeichert(s)
            assert titel_db(u, fid) == "Platzhalter neuer Titel A B"
            assert [p[2] for p in punkte_db(u, fid)][:2] == ["Platzhalter 2 getippt", "Platzhalter 1"]
            if not touch:
                tippen(s, "#fp-titel", " C")
                p3 = angehalten(s)
                assert p3
                s.b.warten(10.4)
                assert stand(s) == "Noch nicht gespeichert – keine Antwort vom Server"
                s.b.rufen("Fetch.failRequest", requestId=p3["requestId"], errorReason="InternetDisconnected")
                assert s.warte("document.querySelector('#fp-stand').textContent === 'Nicht gespeichert – keine Verbindung'", 3)
                assert s.warte("[...document.querySelectorAll('#toast')].some((t) => t.textContent.includes('keine Verbindung'))", 2)
                assert s.js("document.querySelector('#fp-titel').value") == "Platzhalter neuer Titel A B C"
                assert titel_db(u, fid) == "Platzhalter neuer Titel A B"
        finally:
            s.b.rufen("Fetch.disable")
        if not touch:
            tippen(s, "#fp-titel", " D")
            gespeichert(s)
            assert titel_db(u, fid) == "Platzhalter neuer Titel A B C D"
            erwartete_fehler(s, r"ERR_INTERNET_DISCONNECTED")
        titel = titel_db(u, fid)

        if touch:
            for sel in ('[data-act="gruppe-neu"]', '.page-head [data-act="aktivieren"]', ".page-head details.mat-menue > summary"):
                tippflaechen(s, sel)
            s.js("document.querySelector('#fp-stand').textContent = 'Nicht gespeichert – Prüfpunkt 4 (Ja/Nein) braucht den Sollwert „ja“ oder „nein“'")
            breit_genug(s)
            s.js("document.querySelector('#fp-stand').textContent = ''")
        breit_genug(s)

        eintraege = [x for x in u.sql("SELECT action FROM mat_audit WHERE entity = 'form' AND entity_id = ?", (fid,))]
        assert [x["action"] for x in eintraege] == ["angelegt", "geaendert"], eintraege
        assert puts(u, fid) > 10
        s.sammeln()
        assert not s.fehler, s.fehler

        tippen(s, "#fp-titel", " weg")
        s.b.oeffnen(f"{u.basis}/materialablage/katalog", warten=0.2)
        assert bis(lambda: titel_db(u, fid) == titel + " weg", 4), titel_db(u, fid)
        oeffnen(s, fid)
        tippen(s, "#fp-titel", " Link")
        klick(s, ".mat-pfad a")
        assert bis(lambda: titel_db(u, fid) == titel + " weg Link", 4), titel_db(u, fid)
        oeffnen(s, fid)
        klick(s, "#fp-titel")
        s.js("(() => { const t = document.querySelector('#fp-titel'); t.select(); })()")
        s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="Backspace", code="Backspace", windowsVirtualKeyCode=8)
        s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="Backspace", code="Backspace", windowsVirtualKeyCode=8)
        assert s.warte("document.querySelector('#fp-stand').textContent === 'Nicht gespeichert – Titel fehlt'", 4)
        s.b.ereignisse = []
        s.b.rufen("Runtime.evaluate", expression="setTimeout(() => { location.href = '/materialablage/katalog'; }, 0)")
        frage = None
        ende = time.time() + 5
        while time.time() < ende and not frage:
            s.b.warten(0.1)
            frage = next((e["params"] for e in s.b.ereignisse if e.get("method") == "Page.javascriptDialogOpening"), None)
        assert frage and frage["type"] == "beforeunload", frage
        s.b.rufen("Page.handleJavaScriptDialog", accept=False)
        s.b.warten(0.3)
        assert s.js("location.pathname") == f"/materialablage/katalog/formular/{fid}"
        tippen(s, "#fp-titel", "Platzhalter vor dem Aktivieren")
        gespeichert(s)

        tippen(s, "#fp-titel", " akt")
        n = len(u.protokoll)
        klick(s, '.page-head [data-act="aktivieren"]')
        assert s.warte("!!document.querySelector('.page-head .s-einsatzbereit')", 6)
        folge = [(m, p) for m, p, _r in u.protokoll[n:] if m in ("PUT", "POST") and p.startswith(f"{API}/formulare/{fid}")]
        assert folge[:2] == [("PUT", f"{API}/formulare/{fid}"), ("POST", f"{API}/formulare/{fid}/aktivieren")], folge
        assert titel_db(u, fid) == "Platzhalter vor dem Aktivieren akt"
        alle = form_journal(u, fid)
        assert [e[1] for e in alle][-1] == "aktiviert" and journal_stand(alle) == db_stand(u.app, fid), alle
        assert s.js("document.querySelector('#fp-stand').textContent") == ""
        ohne_fehler(s)
    finally:
        s.schliessen()
    return fid


def ohne_aktive(u, kategorie, breite, hoehe, touch):
    """Ohne aktive Version ist „Zuweisen“ ausgegraut – der Grund steht sichtbar darüber, daneben „Aktivieren“ (grau);
    ein Klick auf „Zuweisen“ öffnet nichts und hebt den Grund hervor. Auf der Formularseite wartet „Aktivieren“ auf das
    letzte Speichern; danach – wie in der Zeile der Seite „Prüfformulare“ – ist „Zuweisen“ frei. Der Dialog „Zuweisen“:
    die eine Hauptaktion ist rot und erst nach einer Wahl frei, die Zeilen am Finger 44 px hoch."""
    # Herkunft: test_material_formular_autosave.py::ohne_aktive (Zusatz vom 08.11.2026),
    # test_material_formular_pool.py::test_oberflaeche_statisch (Knöpfe „Zuweisen“, „Aktivieren“, „Zuweisung
    # speichern“; .mat-zw-zeile 44 px nur am Finger).
    pf, fid = pool_neu(u.adm, kategorie, f"Platzhalter ohne aktive {breite}", PUNKTE_AUTOSAVE, aktivieren=False)
    s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
    try:
        oeffnen(s, fid)
        zw, akt = ".mat-gilt-fuer [data-act=zuweisen]", ".mat-gilt-fuer [data-act=aktivieren]"
        assert s.js(f"""(() => {{ const z = document.querySelector('{zw}'), g = document.getElementById('fp-zw-grund');
          return [z.getAttribute('aria-disabled'), z.getAttribute('aria-describedby'), g.hidden, g.textContent,
                  document.querySelector('{akt}').className, z.className]; }})()""") == [
            "true", "fp-zw-grund", False, "Erst aktivieren – dann zuweisen.", "btn secondary small", "btn secondary small"]
        if touch:
            tippflaechen(s, zw)
            tippflaechen(s, akt)
        klick(s, zw)
        assert not s.js("document.querySelector('dialog[open]')")
        assert s.js("document.getElementById('fp-zw-grund').classList.contains('betont')")
        tippen(s, "#fp-titel", " getippt")
        n = len(u.protokoll)
        klick(s, akt)
        assert s.warte("!!document.querySelector('.page-head .s-einsatzbereit')", 6)
        folge = [(m, p) for m, p, _r in u.protokoll[n:] if m in ("PUT", "POST") and p.startswith(f"{API}/formulare/{fid}")]
        assert folge[:2] == [("PUT", f"{API}/formulare/{fid}"), ("POST", f"{API}/formulare/{fid}/aktivieren")], folge
        assert titel_db(u, fid) == f"Platzhalter ohne aktive {breite} getippt"
        assert s.js(f"""(() => {{ const z = document.querySelector('{zw}');
          return [z.hasAttribute('aria-disabled'), !!document.getElementById('fp-zw-grund'), !!document.querySelector('{akt}')]; }})()""") == [False, False, False]
        klick(s, zw)
        assert s.warte("!!document.querySelector('dialog.mat-zuweisen[open]')")
        # Der Dialog: „Zuweisung speichern“ ist die eine rote Hauptaktion, frei erst nach einer Änderung.
        assert s.js("(() => { const b = document.getElementById('zw-ok'); return [b.className, b.getAttribute('aria-disabled'), b.textContent.trim()]; })()") == [
            "btn", "true", "Zuweisung speichern"]
        hoehen = s.js("[...document.querySelectorAll('dialog.mat-zuweisen[open] .mat-zw-zeile')].filter((z) => z.getClientRects().length).map((z) => z.getBoundingClientRect().height)")
        assert hoehen and (min(hoehen) >= 44 if touch else max(hoehen) < 44), (touch, hoehen)
        s.taste()
        s.b.warten(0.3)

        pf2, fid2 = pool_neu(u.adm, kategorie, f"Platzhalter Zeile ohne aktive {breite}", PUNKTE_AUTOSAVE, aktivieren=False)
        s.oeffnen("/materialablage/katalog/formulare", warten=0.6)
        s.warte(f"!!document.querySelector('[data-act=zuweisen][data-id=\"{pf2}\"]')")
        zw2, akt2 = f'[data-act=zuweisen][data-id="{pf2}"]', f'[data-act=aktivieren][data-id="{pf2}"]'
        assert s.js(f"""(() => {{ const z = document.querySelector({json.dumps(zw2)}), a = document.querySelector({json.dumps(akt2)}),
          g = document.getElementById('pool-zw-grund-{pf2}');
          return [z.getAttribute('aria-disabled'), g && !g.hidden && g.textContent, a.className, a.dataset.version, a.getAttribute('aria-label')]; }})()""") == [
            "true", "Erst aktivieren – dann zuweisen.", "btn secondary small", str(fid2), f"„Platzhalter Zeile ohne aktive {breite}“ Version 1 aktivieren"]
        assert s.js(f"""(() => {{ const z = document.querySelector('[data-act=zuweisen][data-id="{pf}"]');
          return [z.hasAttribute('aria-disabled'), !!document.querySelector('[data-act=aktivieren][data-id="{pf}"]')]; }})()""") == [False, False]
        if touch:
            tippflaechen(s, zw2)
            tippflaechen(s, akt2)
        klick(s, zw2)
        assert not s.js("document.querySelector('dialog[open]')")
        klick(s, akt2)
        assert s.warte(f"!document.querySelector({json.dumps(zw2)} + '[aria-disabled]') && !document.getElementById('pool-zw-grund-{pf2}')", 6)
        assert u.sql("SELECT active FROM mat_form WHERE id = ?", (fid2,))[0]["active"] == 1
        if not touch:
            assert s.js(f"document.activeElement.matches({json.dumps(zw2)})")
        breit_genug(s)
        klick(s, zw2)
        assert s.warte("!!document.querySelector('dialog.mat-zuweisen[open]')")
        s.taste()
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- 3. Untergruppen ----------------------------------------------------------------------------------------------------

GA, GB = "Platzhalter Gruppe A", "Platzhalter Gruppe B"
UK, UN = "Platzhalter UG Körper", "Platzhalter UG Nase"
LANG_UG = ("Platzhalter-Untergruppe mit einem langen Namen, der in der Zwischenzeile ganz zu lesen ist" + "x" * 80)[:80]
# Je Gruppe: Name, Punkte ohne Untergruppe, [(Untergruppe, Punkte)].
UG_STRUKTUR = """JSON.stringify([...document.querySelectorAll('#fp-tabelle tbody')].map((tb) => {
  const text = (tr) => tr.querySelector('.fp-text').value;
  const direkt = [...tb.querySelectorAll('tr.fp-punkt:not([data-u])')].map(text);
  const unter = [...tb.querySelectorAll('tr.fp-ug-zeile')].map((k) => [k.querySelector('.fp-ug-name').value,
    [...tb.querySelectorAll(`tr.fp-punkt[data-u="${k.dataset.u}"]`)].map(text)]);
  return [(tb.querySelector('.fp-gruppenname') || {}).value, direkt, unter];
}))"""


def ug_struktur(s):
    return json.loads(s.js(UG_STRUKTUR))


def ug_punkt(gi, pi, ui=None):
    return f'#fp-tabelle tr.fp-punkt[data-g="{gi}"][data-i="{pi}"]' + (":not([data-u])" if ui is None else f'[data-u="{ui}"]')


def ug_kopf(gi, ui):
    return f'#fp-tabelle tr.fp-ug-zeile[data-g="{gi}"][data-u="{ui}"]'


def untergruppen(u, kategorie, breite, hoehe, touch):
    """Untergruppe anlegen, umbenennen, Punkte hinein und heraus ziehen, Untergruppe in der Gruppe und in eine andere
    ziehen, entfernen (Rückfrage mit Anzahl), „+ Prüfpunkt“ je Untergruppe, Menü und „In Gruppe verschieben“ über
    Untergruppen, Pflicht eines Namens beim Speichern (am Feld, ohne Fokuswechsel), Datenbank, Nur-Lese-Ansicht."""
    # Herkunft: test_material_untergruppen.py::editor_ablauf, ::browser_formular und ::test_statisch („+ Untergruppe
    # anlegen“, „Untergruppe entfernen“, Platzhalter, 80 Zeichen, keine Knöpfe „ghost“/„danger“ im Editor, Einzug und
    # 44 px nur am Finger).
    _, fid = pool_neu(u.adm, kategorie, "Platzhalter Untergruppen", [
        {"gruppe": GA, "text": "Platzhalter D1", "art": "yesno", "soll": "ja"},
        {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K1", "art": "yesno", "soll": "ja"},
        {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K2", "art": "text"},
        {"gruppe": GB, "text": "Platzhalter B1", "art": "yesno", "soll": "nein"},
        {"gruppe": GB, "text": "Platzhalter B2", "art": "yesno", "soll": "ja"}], aktivieren=False)
    s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
    try:
        oeffnen(s, fid)
        assert ug_struktur(s) == [[GA, ["Platzhalter D1"], [[UK, ["Platzhalter K1", "Platzhalter K2"]]]],
                                  [GB, ["Platzhalter B1", "Platzhalter B2"], []]], ug_struktur(s)
        knoepfe = s.js("""[...document.querySelectorAll('#fp-tabelle tbody')].map((tb) => [...tb.querySelectorAll(':scope > tr')]
          .filter((tr) => tr.querySelector('[data-act=punkt-neu], [data-act=ug-neu]'))
          .map((tr) => [tr.className, [...tr.querySelectorAll('[data-act]')].map((b) => b.dataset.act + ':' + b.textContent.trim())]))""")
        assert knoepfe == [
            [["fp-fuss", ["punkt-neu:+ Prüfpunkt anlegen"]], ["fp-fuss fp-in-ug", ["punkt-neu:+ Prüfpunkt anlegen"]],
             ["fp-ug-neu", ["ug-neu:+ Untergruppe anlegen"]]],
            [["fp-fuss", ["punkt-neu:+ Prüfpunkt anlegen", "ug-neu:+ Untergruppe anlegen"]]]], knoepfe
        # Kopf der Untergruppe: Feld mit Platzhalter und 80 Zeichen, Knopf „Untergruppe entfernen“ (grau, kein „ghost“
        # und kein „danger“ im Editor).
        assert s.js(f"""(() => {{ const k = document.querySelector({json.dumps(ug_kopf(0, 0))}); const t = k.querySelector('.fp-ug-name');
          const b = k.querySelector('[data-act=ug-weg]');
          return [t.tagName, t.rows, t.maxLength, t.placeholder, b.textContent.trim(), b.className]; }})()""") == [
            "TEXTAREA", 1, 80, "Name der Untergruppe", "Untergruppe entfernen", "btn secondary small"]
        assert not s.js("document.querySelector('#fp-tabelle .btn.ghost, #fp-tabelle .btn.danger, .page-head .btn.ghost, .page-head .btn.danger')")
        lagen = s.js(f"""(() => {{ const l = (sel) => document.querySelector(sel).getBoundingClientRect().left;
          return [l({json.dumps(ug_punkt(0, 0) + ' .fp-text')}), l({json.dumps(ug_punkt(0, 0, 0) + ' .fp-text')}),
                  l({json.dumps(ug_punkt(0, 0) + ' .fp-griff')}), l({json.dumps(ug_kopf(0, 0) + ' .fp-griff')})]; }})()""")
        assert lagen[1] >= lagen[0] + 12 and lagen[3] >= lagen[2] + 12, lagen
        tippen(s, f"{ug_kopf(0, 0)} .fp-ug-name", " neu")
        tippen(s, f"{ug_punkt(0, 1, 0)} .fp-text", " getippt")
        tippen(s, "#fp-titel", " getippt")

        klick(s, '#fp-tabelle [data-act="ug-neu"][data-g="1"]')
        if not touch:
            assert s.js(f"document.activeElement.matches({json.dumps(ug_kopf(1, 0) + ' .fp-ug-name')})")
        assert s.js("document.querySelector('#fp-tabelle tr.fp-leer[data-g=\"1\"][data-u=\"0\"]').textContent").strip() == (
            "Die Untergruppe ist leer – leer wird sie nicht gespeichert.")
        tippen(s, f"{ug_kopf(1, 0)} .fp-ug-name", UN)
        ziehen(s, ug_punkt(1, 1), ug_kopf(1, 0), anteil=0.8)
        st = ug_struktur(s)
        assert st[1] == [GB, ["Platzhalter B1"], [[UN, ["Platzhalter B2"]]]], st
        assert st[0] == [GA, ["Platzhalter D1"], [[UK + " neu", ["Platzhalter K1", "Platzhalter K2 getippt"]]]], st
        ziehen(s, ug_punkt(0, 0), '#fp-tabelle tr.fp-fuss[data-g="0"][data-u="0"]', anteil=0.5)
        assert ug_struktur(s)[0] == [GA, [], [[UK + " neu", ["Platzhalter K1", "Platzhalter K2 getippt", "Platzhalter D1"]]]], ug_struktur(s)
        ziehen(s, ug_punkt(0, 0, 0), ug_kopf(0, 0), anteil=0.15)
        assert ug_struktur(s)[0] == [GA, ["Platzhalter K1"], [[UK + " neu", ["Platzhalter K2 getippt", "Platzhalter D1"]]]], ug_struktur(s)
        menue(s, ug_punkt(0, 0), "punkt-runter")
        assert ug_struktur(s)[0][1:] == [[], [[UK + " neu", ["Platzhalter K1", "Platzhalter K2 getippt", "Platzhalter D1"]]]], ug_struktur(s)
        menue(s, ug_punkt(0, 0, 0), "punkt-hoch")
        assert ug_struktur(s)[0][1] == ["Platzhalter K1"], ug_struktur(s)
        menue(s, ug_punkt(1, 0), "punkt-gruppe")
        assert s.warte("!!document.querySelector('#dlg[open] .fp-gruppenwahl')")
        wahl = s.js("[...document.querySelectorAll('#dlg[open] .fp-wahl')].map((l) => [l.querySelector('input').value, l.classList.contains('fp-wahl-ug'), l.querySelector('input').disabled])")
        assert wahl == [["0", False, False], ["0:0", True, False], ["1", False, True], ["1:0", True, False], ["neu", False, False]], wahl
        if touch:
            tippflaechen(s, "#dlg[open] .fp-wahl.fp-wahl-ug")
        klick(s, '#dlg[open] .fp-wahl:has(input[value="0:0"])')
        klick(s, "#fp-gruppe-ok")
        assert ug_struktur(s)[0][2][0][1][-1] == "Platzhalter B1" and ug_struktur(s)[1][1] == [], ug_struktur(s)
        ziehen(s, ug_kopf(1, 0), ug_kopf(0, 0), anteil=0.1)
        st = ug_struktur(s)
        assert [x[0] for x in st[0][2]] == [UN, UK + " neu"] and st[1][2] == [], st
        assert st[0][2][0][1] == ["Platzhalter B2"], st
        assert not s.js("document.querySelector('.fp-einfuegemarke, #fp-tabelle .fp-zieht-block, #fp-tabelle.fp-ziehen')")
        vorher = ug_struktur(s)
        ziehen(s, ug_kopf(0, 0), '#fp-tabelle tr.fp-ug-neu[data-g="0"]', anteil=0.3, esc=True)
        assert ug_struktur(s) == vorher
        ziehen(s, ug_kopf(0, 0), '#fp-tabelle tr.fp-ug-neu[data-g="0"]', anteil=0.3)
        assert [x[0] for x in ug_struktur(s)[0][2]] == [UK + " neu", UN], ug_struktur(s)
        assert s.js("document.querySelector('#fp-titel').value") == "Platzhalter Untergruppen getippt"
        klick(s, '#fp-tabelle tr.fp-fuss [data-act="punkt-neu"][data-g="0"][data-u="1"]')
        tippen(s, f"{ug_punkt(0, 1, 1)} .fp-text", "Platzhalter N2")
        s.js(f"""(() => {{ const t = document.querySelector({json.dumps(ug_kopf(0, 1) + ' .fp-ug-name')}); t.value = '';
          t.dispatchEvent(new Event('input', {{ bubbles: true }})); }})()""")
        tippen(s, f"{ug_kopf(0, 1)} .fp-ug-name", LANG_UG)
        s.js(f"""(() => {{ const a = document.querySelector({json.dumps(ug_punkt(0, 0) + ' .fp-art')}); a.value = 'text';
          a.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()""")
        s.b.warten(0.2)
        lang = s.js(f"""(() => {{ const t = document.querySelector({json.dumps(ug_kopf(0, 1) + ' .fp-ug-name')});
          return [t.value, t.scrollHeight - t.clientHeight, t.scrollWidth - t.clientWidth]; }})()""")
        assert lang[0] == LANG_UG and lang[1] <= 1 and lang[2] <= 1, lang
        gespeichert(s)
        klick(s, '#fp-tabelle [data-act="ug-neu"][data-g="1"]')
        klick(s, '#fp-tabelle tr.fp-fuss [data-act="punkt-neu"][data-g="1"][data-u="0"]')
        tippen(s, f"{ug_punkt(1, 0, 0)} .fp-text", "Platzhalter ohne Namen")
        assert s.warte("document.querySelector('#fp-stand').textContent === 'Nicht gespeichert – Untergruppe ohne Namen'")
        fehler = s.js(f"""(() => {{ const t = document.querySelector({json.dumps(ug_kopf(1, 0) + ' .fp-ug-name')});
          const p = document.getElementById(t.id + '-fehler'); return [t.getAttribute('aria-invalid'), p && p.textContent]; }})()""")
        assert fehler == ["true", "Eine Untergruppe mit Prüfpunkten braucht einen Namen."], fehler
        if not touch:
            assert s.js(f"document.activeElement.matches({json.dumps(ug_punkt(1, 0, 0) + ' .fp-text')})")
        assert "Platzhalter ohne Namen" not in [z["label"] for z in u.sql("SELECT label FROM mat_checklist_item WHERE form_id = ?", (fid,))]
        klick(s, f'{ug_kopf(1, 0)} [data-act="ug-weg"]')
        assert s.warte("!!document.querySelector('dialog[open] #c-titel')")
        assert s.js("document.querySelector('dialog[open] #c-titel').textContent") == "Untergruppe 1 (ohne Namen) mit 1 Prüfpunkt entfernen?"
        assert s.js("document.querySelector('dialog[open] #c-ok').className") == "btn danger"
        klick(s, "dialog[open] #c-ok")
        assert ug_struktur(s)[1] == [GB, [], []], ug_struktur(s)
        if touch:
            for sel in (f"{ug_kopf(0, 0)} .fp-griff", f'{ug_kopf(0, 0)} [data-act="ug-weg"]', "#fp-tabelle tr.fp-fuss.fp-in-ug .btn",
                        "#fp-tabelle tr.fp-ug-neu .btn", '#fp-tabelle tr.fp-fuss [data-act="ug-neu"]',
                        "#fp-tabelle tr.fp-in-ug .fp-griff", "#fp-tabelle tr.fp-in-ug .fp-menue summary"):
                tippflaechen(s, sel)
            assert s.js(f"getComputedStyle(document.querySelector({json.dumps(ug_kopf(0, 0) + ' .fp-griff')})).touchAction") == "none"
        breit_genug(s)
        gespeichert(s)
        zeilen = u.sql("SELECT group_name, untergruppe, label FROM mat_checklist_item WHERE form_id = ? ORDER BY position", (fid,))
        assert [(z["group_name"], z["untergruppe"], z["label"]) for z in zeilen] == [
            (GA, "", "Platzhalter K1"), (GA, UK + " neu", "Platzhalter K2 getippt"), (GA, UK + " neu", "Platzhalter D1"),
            (GA, UK + " neu", "Platzhalter B1"), (GA, LANG_UG, "Platzhalter B2"), (GA, LANG_UG, "Platzhalter N2")], zeilen
        assert u.sql("SELECT title FROM mat_form WHERE id = ?", (fid,))[0]["title"] == "Platzhalter Untergruppen getippt"
        assert ug_struktur(s)[0][2][1][0] == LANG_UG
        ohne_fehler(s)
    finally:
        s.schliessen()

    m = u.seite("mitglied", breite, hoehe, touch, angebot=False)
    try:
        oeffnen(m, fid)
        zeilen = m.js("""[...document.querySelectorAll('#fp-tabelle tbody tr')].map((tr) => [tr.className,
          (tr.querySelector('th') || tr.querySelector('.mat-mehrzeilig')).textContent.trim()])""")
        assert zeilen == [["fp-gruppenzeile", GA], ["", "Platzhalter K1"], ["fp-ug-zeile", UK + " neu"],
                          ["fp-in-ug", "Platzhalter K2 getippt"], ["fp-in-ug", "Platzhalter D1"], ["fp-in-ug", "Platzhalter B1"],
                          ["fp-ug-zeile", LANG_UG], ["fp-in-ug", "Platzhalter B2"], ["fp-in-ug", "Platzhalter N2"]], zeilen
        einzug = m.js("""(() => { const x = (sel) => { const e = document.querySelector(sel); const r = document.createRange();
          r.selectNodeContents(e); return r.getBoundingClientRect().left; };
          return [x('#fp-tabelle tbody tr:not([class]) .mat-mehrzeilig'), x('#fp-tabelle tr.fp-in-ug .mat-mehrzeilig'),
                  x('#fp-tabelle tr.fp-gruppenzeile th'), x('#fp-tabelle tr.fp-ug-zeile th'),
                  document.querySelector('#fp-tabelle tr.fp-gruppenzeile').getBoundingClientRect().left,
                  document.querySelector('#fp-tabelle tr.fp-ug-zeile').getBoundingClientRect().left]; })()""")
        assert einzug[1] >= einzug[0] + 12 and max(einzug[3] - einzug[2], einzug[5] - einzug[4]) >= 12, einzug
        assert m.js("(() => { const t = [...document.querySelectorAll('#fp-tabelle tr.fp-ug-zeile th')].pop(); return t.scrollWidth <= t.clientWidth; })()"), \
            "langer Untergruppenname abgeschnitten"
        assert not m.js("document.querySelector('#fp-tabelle .fp-griff, #fp-tabelle textarea, [data-act=ug-neu]')")
        breit_genug(m)
        ohne_fehler(m)
    finally:
        m.schliessen()
    return fid


def untergruppen_pruefung(u, ids, fid):
    """Prüfungsansicht (offener Entwurf): Untergruppe als kleinere Zwischenüberschrift unter der Gruppe, Karten eingezogen."""
    # Herkunft: test_material_untergruppen.py::pruefung_ansicht.
    pr = entwurf(u, fid, ids["gurte"], ids["gurt"])
    for breite, hoehe, touch in GROESSEN:
        s = u.seite("pruefer", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/materialablage/pruefung/{pr['id']}", warten=0.6)
            assert s.warte("!!document.querySelector('.mat-punkt-text')")
            folge = s.js("""[...document.querySelectorAll('.mat-pliste :is(h3.mat-gruppe, h4.mat-untergruppe, .mat-punkt-text)')]
              .map((e) => [e.tagName, e.textContent.trim()])""")
            assert folge[:4] == [["H3", GA], ["SPAN", "Platzhalter K1"], ["H4", UK + " neu"], ["SPAN", "Platzhalter K2 getippt"]], folge
            lagen = s.js("""(() => { const l = (sel) => document.querySelector(sel).getBoundingClientRect();
              const a = l('.mat-pliste > .mat-punkt'), b = l('.mat-in-ug > .mat-punkt'), g = l('.mat-pliste h3.mat-gruppe'), h = l('h4.mat-untergruppe');
              const fs = (sel) => parseFloat(getComputedStyle(document.querySelector(sel)).fontSize);
              return [a.left, b.left, b.right <= document.documentElement.clientWidth, g.left, h.left, fs('.mat-pliste h3.mat-gruppe'), fs('h4.mat-untergruppe')]; })()""")
            assert lagen[1] >= lagen[0] + 12 and lagen[2] and lagen[4] > lagen[3] and lagen[6] <= lagen[5], lagen
            breit_genug(s)
            ohne_fehler(s)
        finally:
            s.schliessen()


# --- 4. Reiter „Prüfformulare“ -------------------------------------------------------------------------------------------

MESSEN = """(() => {
  const nav = document.querySelector('.mat-nav'), r = document.querySelector('.mat-reiter');
  const tabs = [...r.querySelectorAll('a')].map((a) => { const b = a.getBoundingClientRect();
    const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
    return { name: a.dataset.nav, aktiv: a.classList.contains('aktiv'), links: b.left, rechts: b.right, hoehe: b.height, oben: b.top,
             trifft: Boolean(e && (e === a || a.contains(e))) }; });
  const rr = r.getBoundingClientRect();
  tabs.forEach((t) => { t.imBild = t.links >= rr.left - 1 && t.rechts <= rr.right + 1; });
  const such = document.querySelector('.mat-suchzeile-kopf');
  return { tabs, umbruch: nav.classList.contains('umbruch'), reiterRollt: r.scrollWidth - r.clientWidth,
           zeilen: new Set(tabs.map((t) => Math.round(t.oben))).size,
           seiteRollt: document.documentElement.scrollWidth - document.documentElement.clientWidth, breite: innerWidth,
           knopf: [...document.querySelectorAll('#mat-inhalt .page-head a, #mat-inhalt .page-head button')]
             .some((x) => x.textContent.trim() === 'Prüfformulare'),
           menue: [...document.querySelectorAll('#mat-inhalt .page-head summary')].map((x) => x.textContent.trim()),
           suche: such && such.getClientRects().length ? (such.closest('.mat-nav') ? 'nav' : 'inhalt') : null,
           pfad: [...document.querySelectorAll('#mat-inhalt .mat-pfad .mat-pfad-glied')].map((g) => g.textContent.replace(/^\\/\\s*/, '').trim()) };
})()"""
REITER_GROESSEN = ((1280, 900, False), (820, 1180, True), (375, 667, True), (360, 740, True), (344, 882, True))


def reiter(u):
    """Den Reiter „Prüfformulare“ rechts neben „Katalog“ sieht nur die Material-Verwaltung; markiert auf der Seite
    „Prüfformulare“ und den Formularseiten (ohne ihn: „Katalog“); fünf Reiter rollen am Telefon in ihrer Zeile; kein Knopf
    „Prüfformulare“ im Katalogkopf; Zurück und Vor markieren richtig; der Baum zeigt die Formulare einer Ebene."""
    # Herkunft: test_material_reiter_formulare.py::test_browser und ::test_skript_und_stil (NAV, kein Knopf im
    # Katalogkopf, „Export / Import“ nur für die Verwaltung, „Prüfformulare (n)“ und „Standard-Prüfformular“ in der
    # Kategoriezeile, Kategorienbaum der Seite, Brotkrumen „Prüfformulare / …“, Suchzeile mit „☰“, Rollen statt
    # Umbruch); test_material_formular_pool.py::test_oberflaeche_statisch (Knopf „+ Prüfformular anlegen“).
    r = u.adm.post(f"{API}/kategorien", json={"name": "Platzhalter Kategorie"})
    assert r.status_code == 201, r.get_json()
    kat = r.json["kategorie"]["id"]
    produkt = produkt_neu(u.adm, kat, "Platzhalter Produkt", "PP-1")
    pf, version = pool_neu(u.adm, kat, "Platzhalter Formular")
    assert zuweisen(u.adm, pf, kategorien=[kat]).status_code == 200
    markiert = {"/materialablage": "dashboard", "/materialablage/katalog": "katalog",
                f"/materialablage/katalog?kategorie={kat}": "katalog",
                f"/materialablage/katalog/produkt/{produkt}": "katalog", "/materialablage/katalog/formulare": "formulare",
                f"/materialablage/katalog/formular/{version}": "formulare"}
    for rolle, anzahl in (("matverwaltung", 5), ("materialwart", 4)):
        for breite, hoehe, touch in REITER_GROESSEN:
            s = u.seite(rolle, breite, hoehe, touch, angebot=False)
            try:
                for pfad, soll in markiert.items():
                    if rolle == "materialwart":
                        if pfad == "/materialablage/katalog/formulare":
                            continue                       # 403 – die Seite sieht nur die Material-Verwaltung
                        soll = "katalog" if soll == "formulare" else soll
                    s.oeffnen(pfad, warten=0.8)
                    assert s.warte("Boolean(document.querySelector('#mat-inhalt h1'))", 10), (rolle, breite, pfad)
                    m = s.js(MESSEN)
                    wo = (rolle, breite, pfad)
                    rollt = anzahl == 5 and breite <= 375
                    assert len(m["tabs"]) == anzahl and m["seiteRollt"] <= 0 and m["zeilen"] == 1 and not m["umbruch"], (wo, m)
                    assert (m["reiterRollt"] > 1) is rollt, (wo, m)
                    assert [t["name"] for t in m["tabs"] if t["aktiv"]] == [soll], (wo, m["tabs"])
                    for t in m["tabs"]:
                        if t["aktiv"] or not rollt:
                            assert t["imBild"] and t["trifft"] and t["links"] >= 0 and t["rechts"] <= m["breite"], (wo, t)
                        assert not touch or t["hoehe"] >= 44, (wo, t)
                    if rollt:
                        s.js("(() => { const r = document.querySelector('.mat-reiter'); r.scrollLeft = r.scrollWidth; return true; })()")
                        s.b.warten(0.2)
                        letzter = s.js(MESSEN)["tabs"][-1]
                        assert letzter["imBild"] and letzter["trifft"], (wo, letzter)
                    assert not m["knopf"], wo
                    if pfad.startswith("/materialablage/katalog?"):
                        # „Export / Import“ im Kopf nur für die Verwaltung; die Kategoriezeile nennt ihr Standard-
                        # Prüfformular und – für die Verwaltung – „Prüfformulare (n)“.
                        assert ("Export / Import" in m["menue"]) is (rolle == "matverwaltung"), (wo, m["menue"])
                        links = s.js("[...document.querySelectorAll('#mat-inhalt a')].map((a) => [a.textContent.trim(), a.getAttribute('href')])")
                        assert ["„Platzhalter Formular“", f"/materialablage/katalog/formular/{version}"] in links, (wo, links)
                        assert (["Prüfformulare (1)", f"/materialablage/katalog/formulare?kategorie={kat}"] in links) is (
                            rolle == "matverwaltung"), (wo, links)
                    if pfad.startswith("/materialablage/katalog/formular") and rolle == "matverwaltung":
                        # Suchzeile mit „☰“ (am Rechner in der Reiterzeile, sonst unter ihr) auf der Seite „Prüfformulare“;
                        # Brotkrumen „Prüfformulare / …“ auf der Formularseite.
                        if pfad.endswith("/formulare"):
                            assert m["suche"] == ("nav" if breite >= 1024 else "inhalt"), (wo, m["suche"])
                            anlegen = s.js("""(() => { const b = document.querySelector('[data-act=anlegen]');
                              return [b.className, b.textContent.trim(), b.querySelector('.k-plus').getAttribute('aria-hidden')]; })()""")
                            assert anlegen == ["btn secondary", "+ Prüfformular anlegen", "true"], (wo, anlegen)
                        else:
                            assert m["pfad"][:1] == ["Prüfformulare"], (wo, m["pfad"])
                if rolle == "matverwaltung":
                    s.oeffnen("/materialablage/katalog", warten=0.8)
                    s.js("(() => { document.querySelector('.mat-nav a[data-nav=\"formulare\"]').scrollIntoView({ block: 'nearest', inline: 'nearest' }); return true; })()")
                    s.b.warten(0.2)
                    assert s.klick('.mat-nav a[data-nav="formulare"]') is None
                    assert s.warte("location.pathname === '/materialablage/katalog/formulare' && document.querySelector('.mat-nav a.aktiv')?.dataset.nav === 'formulare'", 10), breite
                    s.js("history.back()")
                    assert s.warte("location.pathname === '/materialablage/katalog' && document.querySelector('.mat-nav a.aktiv')?.dataset.nav === 'katalog'", 10), breite
                    s.js("history.forward()")
                    assert s.warte("location.pathname === '/materialablage/katalog/formulare' && document.querySelector('.mat-nav a.aktiv')?.dataset.nav === 'formulare'", 10), breite
                    if breite >= 1024:
                        assert s.warte(f"Boolean(document.querySelector('a[data-kat=\"{kat}\"]')?.getClientRects().length)", 10), breite
                        s.b.warten(0.3)
                        befund = s.klick(f'a[data-kat="{kat}"]')
                        assert befund is None, (breite, befund)
                        assert s.warte(f"location.pathname === '/materialablage/katalog/formulare' && location.search === '?kategorie={kat}' && Boolean(document.querySelector('.mat-pool-nur'))", 10), breite
                        pfad = s.js(MESSEN)["pfad"]
                        assert pfad == ["Prüfformulare", "Platzhalter Kategorie"], (breite, pfad)
                        assert s.klick('a[data-kat=""]') is None
                        assert s.warte("location.pathname === '/materialablage/katalog/formulare' && location.search === '' && !document.querySelector('.mat-pool-nur')", 10), breite
                ohne_fehler(s)
            finally:
                s.schliessen()


# --- 5. „n. z.“ je Gruppe und optionale Punkte in der Prüfung ------------------------------------------------------------

GV, US = "Platzhalter Gruppe Viele", "Platzhalter UG Schnapper"
PUNKTE_NZ = [
    {"gruppe": GA, "text": "Platzhalter A1", "art": "yesno", "soll": "ja"},
    {"gruppe": GA, "text": "Platzhalter A2 optional", "art": "yesno", "soll": "ja", "pflicht": False},
    {"gruppe": GA, "text": "Platzhalter A3 optional", "art": "text", "soll": "Platzhalter Hinweis", "pflicht": False},
    {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K1", "art": "yesno", "soll": "ja"},
    {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K2", "art": "text"},
    {"gruppe": GA, "untergruppe": UK, "text": "Platzhalter K3", "art": "number"},
    {"gruppe": GA, "untergruppe": US, "text": "Platzhalter S1", "art": "yesno", "soll": "nein"},
    {"gruppe": GA, "untergruppe": US, "text": "Platzhalter S2 optional", "art": "number", "pflicht": False},
    {"gruppe": GB, "text": "Platzhalter B1", "art": "yesno", "soll": "ja"},
    {"gruppe": GB, "text": "Platzhalter B2 optional", "art": "date", "pflicht": False},
    {"gruppe": GB, "text": "Platzhalter B3 Foto optional", "art": "photo", "pflicht": False},
] + [{"gruppe": GV, "text": f"Platzhalter V{n}", "art": "yesno", "soll": "ja"} for n in range(1, 31)]
# Der sichtbare Text eines Knopfs (ohne das, was nur Bildschirmleser hören – „n. z.“ bzw. „nicht zutreffend“, F27).
SICHTBAR = ("((b) => [...b.querySelectorAll('span')].filter((x) => x.getBoundingClientRect().width > 1)"
            ".map((x) => x.textContent).join('') || b.textContent.trim())(")


def nz_db(u, pid):
    return {z["checklist_text"]: z for z in u.sql("SELECT checklist_text, finding, value, note FROM mat_inspection_result "
                                                  "WHERE inspection_id = ?", (pid,))}


def nz_toast(s, teil):
    return s.warte(f"[...document.querySelectorAll('.toast, [role=status], [role=alert]')].some((e) => "
                   f"e.textContent.includes({json.dumps(teil)}))", sek=6)


def nz_mitte(s, sel):
    """Das Element mitten ins Bild – sonst liegt es womöglich unter der klebenden Abschlussleiste."""
    s.js(f"document.querySelector({json.dumps(sel)}).scrollIntoView({{ block: 'center' }})")
    s.b.warten(0.15)


def nz_klick(s, sel):
    if not sel.startswith("dialog") and not sel.startswith("#einf"):
        nz_mitte(s, sel)
    return s.klick(sel)


def nz_mitte_trifft(s, sel):
    nz_mitte(s, sel)
    p = s.punkt(sel)
    assert p and p["trifft"], (sel, p)


# Je Kopf: Zustand, versteckt, Text der Marke, Beschreibung der Überschrift für Bildschirmleser, Zahl der Knöpfe, Art der
# Marke, „n. z.“ vorhanden.
NZ_KOPF = """(() => {{ const k = document.querySelector('.mat-gruppenkopf[data-g="{g}"][data-u="{u}"]');
  const t = k.querySelector(':scope > h3, :scope > h4');
  const besch = (t.getAttribute('aria-describedby') || '').split(' ').filter(Boolean).map((i) => document.getElementById(i).textContent).join(' ');
  return [k.dataset.zustand, k.hidden, k.querySelector('.mat-befund') ? k.querySelector('.mat-befund').textContent : '',
          besch, k.querySelectorAll('button').length,
          k.querySelector('.mat-nz-auf') ? 'alter Knopf' : k.querySelector('.mat-befund') ? k.querySelector('.mat-befund').tagName + ' '
            + (k.querySelector('.mat-befund').dataset.act || '') : '', !!k.querySelector('.mat-alle-nz')]; }})()"""


def nz_kopf(s, g, u=-1):
    return s.js(NZ_KOPF.format(g=g, u=u))


def fokus_wo(s):
    """Wo der Fokus steht: [Element, Text, sichtbarer Rahmen (:focus-visible), „g:u“ seines Kopfs]."""
    return s.js("""(() => { const a = document.activeElement; const k = a.closest('.mat-gruppenkopf');
      return [a.tagName, a.textContent.trim(), a.matches(':focus-visible'), k ? k.dataset.g + ':' + k.dataset.u : '']; })()""")


def marke_rechts(s, g, u):
    """Die Marke eines zugeklappten Kopfs steht allein rechts: ihr rechter Rand ±1 px am rechten Rand der Liste."""
    return s.js(f"""(() => {{ const b = document.querySelector('.mat-gruppenkopf[data-g="{g}"][data-u="{u}"] .mat-nz-pille');
      return Math.abs(b.getBoundingClientRect().right - document.querySelector('.mat-pliste').getBoundingClientRect().right) <= 1; }})()""")


def taste(s, name):
    code = {"Enter": 13, "Tab": 9}[name]
    s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key=name, code=name, windowsVirtualKeyCode=code, **({"text": "\r"} if name == "Enter" else {}))
    s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key=name, code=name, windowsVirtualKeyCode=code)
    s.b.warten(0.1)


def sichtbar(s, rid):
    return s.js(f"(() => {{ const k = document.querySelector('#pp-{rid}'); return !!k && k.getClientRects().length > 0; }})()")


RECHTS = """(() => {
  const koepfe = [...document.querySelectorAll('.mat-gruppenkopf')].filter((k) => k.getClientRects().length);
  const text = (t) => { const r = document.createRange(); r.selectNodeContents(t); return Math.max(...[...r.getClientRects()].map((x) => x.right)); };
  const liste = document.querySelector('.mat-pliste').getBoundingClientRect();
  return { liste: [liste.left, liste.right], koepfe: koepfe.map((k) => { const t = k.querySelector('h3, h4'); const tr = t.getBoundingClientRect();
    const b = k.querySelector('.mat-kopf-knoepfe'); const br = b && b.getBoundingClientRect();
    return [t.textContent.trim(), text(t), tr.right, tr.bottom, br ? [br.left, br.right, br.top] : null]; }) }; })()"""


def rechts(s, breite):
    """Die Knöpfe aller sichtbaren Köpfe rechtsbündig (±1 px am rechten Rand der Liste); neben dem Namen reicht der Name
    bis 12 px davor, sonst stehen die Knöpfe in einer eigenen Zeile darunter. Am Rechner alle neben dem Namen."""
    m = s.js(RECHTS)
    _l, r = m["liste"]
    mit = [k for k in m["koepfe"] if k[4] is not None]
    assert mit and all(abs(k[4][1] - r) <= 1 for k in mit), m
    for name, text_rechts, t_rechts, t_unten, (kl, _, ko) in mit:
        if ko < t_unten - 1:   # in einer Zeile mit dem Namen
            assert text_rechts <= kl - 12 + 1 and abs(t_rechts - (kl - 12)) <= 1, (name, m)
        else:
            assert breite < 1000, (name, m)
    assert all(k[1] <= r + 1 for k in m["koepfe"]), m
    assert s.js("[...document.querySelectorAll('.mat-kopf-knoepfe')].every((k) => k.scrollWidth <= k.clientWidth)"), m
    return len(mit)


def trenner(s):
    """Je sichtbarem Kopf [Ebene, Trenner]: Trenner = 1 px oben in der Farbe von --linie."""
    return s.js("""(() => { const p = document.createElement('div'); p.style.color = 'var(--linie)'; document.body.append(p);
      const linie = getComputedStyle(p).color; p.remove();
      return [...document.querySelectorAll('.mat-gruppenkopf')].filter((k) => k.getClientRects().length).map((k) => {
        const c = getComputedStyle(k); const t = c.borderTopWidth !== '0px';
        if (t && (c.borderTopWidth !== '1px' || c.borderTopColor !== linie || c.borderTopStyle !== 'solid')) return ['falsch', c.borderTopWidth, c.borderTopColor, linie];
        return [k.querySelector('h3, h4').tagName, t]; }); })()""")


def gruppe_nz(u, ids, fid, breite, hoehe, touch):
    """Optionale Punkte ohne Befundknöpfe, Bemerkung und Foto; „n. z.“ an Gruppe und Untergruppe (Name für
    Bildschirmleser, 44 px am Finger, Tipp auf die Mitte trifft), ohne Rückfrage mit Toast, mit Rückfrage bei einem
    Mangel; zugeklappt, wenn alles „n. z.“ ist (allein die Marke, rechtsbündig, Fokus auf der Überschrift); die Marke ist
    ein Knopf, der aufhebt (Tastatur, sichtbarer Fokus, 44 px Tippfläche, sichtbar nicht höher); Trenner vor Gruppen;
    30 Punkte in der Zeit; Neuladen; Festschreiben über die Oberfläche."""
    # Herkunft: test_material_gruppe_nz.py::ablauf und ::test_statisch (Knopfsprache, Namen für Bildschirmleser, Marke
    # als Knopf, 44 px nur am Finger, rechtsbündig statt Teilraster, Trenner --linie nur vor Gruppen).
    pr = entwurf(u, fid, ids["gurte"], ids["gurt"])
    pid, n = pr["id"], {x["text"]: x["id"] for x in pr["punkte"]}
    karte = lambda t: f"#pp-{n[t]}"   # noqa: E731
    s = u.seite("pruefer", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.6)
        assert s.warte("!!document.querySelector('.mat-punkt-text')")
        knoepfe = s.js("""[...document.querySelectorAll('.mat-gruppenkopf')].map((k) => [k.querySelector('h3, h4').tagName,
          k.querySelector('h3, h4').textContent.trim(), (k.querySelector('.mat-alle-nz') || {}).className || '',
          k.querySelector('.mat-alle-nz') ? [k.querySelector('.mat-alle-nz').getAttribute('aria-label'),
          sichtbarerText(k.querySelector('.mat-alle-nz')), k.querySelector('.mat-alle-nz').tabIndex] : null])""".replace(
            "sichtbarerText(", SICHTBAR))
        assert [x[:2] for x in knoepfe] == [["H3", GA], ["H4", UK], ["H4", US], ["H3", GB], ["H3", GV]], knoepfe
        wort = "n. z." if s.js("document.getElementById('mat-inhalt').getBoundingClientRect().width") <= 600 else "nicht zutreffend"
        for _, name, klasse, knopf in knoepfe:
            assert klasse == "btn secondary small mat-alle-nz" and knopf == [f"{name}: alle Punkte nicht zutreffend", wort, 0], knoepfe
        rechts(s, breite)
        assert trenner(s) == [["H3", False], ["H4", False], ["H4", False], ["H3", True], ["H3", True]], trenner(s)

        def nur_antwort(t, art):
            return s.js(f"""(() => {{ const k = document.querySelector({json.dumps(karte(t))});
              return [k.querySelectorAll('[data-act=pbefund]').length, k.querySelectorAll('[data-act=pwert]').length,
                      k.querySelectorAll('.mat-pwert').length, !!k.querySelector('[data-act=pnotiz-auf], .mat-punkt-foto, input[type=file]'),
                      !!k.querySelector('.mat-pnotiz:not([hidden])'), k.classList.contains('mangel'), !!k.querySelector('.mat-pflicht'),
                      k.textContent.includes('optional')]; }})()""") == ([0, 2, 0, False, False, False, False, True] if art == "yesno"
                                                                       else [0, 0, 1, False, False, False, False, True])
        for t, art in (("Platzhalter A2 optional", "yesno"), ("Platzhalter A3 optional", "text"),
                       ("Platzhalter S2 optional", "number"), ("Platzhalter B2 optional", "date")):
            assert nur_antwort(t, art), t
        for w in ("nein", "ja", "nein"):
            assert nz_klick(s, f'{karte("Platzhalter A2 optional")} [data-wert="{w}"]') is None
            assert s.warte(f"document.querySelector('{karte('Platzhalter A2 optional')} [data-wert=\"{w}\"]').getAttribute('aria-checked') === 'true'")
        assert nur_antwort("Platzhalter A2 optional", "yesno")
        assert (nz_db(u, pid)["Platzhalter A2 optional"]["finding"], nz_db(u, pid)["Platzhalter A2 optional"]["value"]) == ("ok", "nein")
        assert "Optionale Punkte nehmen nur ihre Antwort auf." in s.js("document.querySelector('.mat-punkte > .help').textContent")
        hoehen = s.js("[...document.querySelectorAll('.mat-alle-nz')].map((b) => b.getBoundingClientRect().height)")
        if touch:
            assert min(hoehen) >= 44, hoehen
            for sel in ('.mat-alle-nz[data-g="0"][data-u="-1"]', '.mat-alle-nz[data-g="0"][data-u="0"]',
                        '.mat-alle-nz[data-g="0"][data-u="1"]', '.mat-alle-nz[data-g="1"]', '.mat-alle-nz[data-g="2"]'):
                nz_mitte_trifft(s, sel)
        else:
            assert max(hoehen) < 44, hoehen                # 44 px nur am Finger
        assert nz_klick(s, '.mat-alle-nz[data-g="0"][data-u="0"]') is None
        assert nz_toast(s, f"„{UK}“: 3 Punkte nicht zutreffend"), "Toast fehlt"
        assert not s.js("!!document.querySelector('dialog[open]')")
        d = nz_db(u, pid)
        assert [d[t]["finding"] for t in ("Platzhalter K1", "Platzhalter K2", "Platzhalter K3")] == ["nicht_zutreffend"] * 3, d
        assert d["Platzhalter A1"]["finding"] == "ok" and d["Platzhalter S1"]["finding"] == "ok"
        assert s.warte("document.querySelector('.mat-gruppenkopf[data-g=\"0\"][data-u=\"0\"]').dataset.zustand === 'zu'")
        assert nz_kopf(s, 0, 0) == ["zu", False, "nicht zutreffend", "nicht zutreffend, 3 Punkte ausgeblendet", 1, "BUTTON nz-aufheben", False], nz_kopf(s, 0, 0)
        assert not s.js("!!document.querySelector('.mat-nz-zeigen, [data-act=\"nz-zeigen\"], .mat-gruppenkopf [aria-expanded]')")
        assert not any(sichtbar(s, n[t]) for t in ("Platzhalter K1", "Platzhalter K2", "Platzhalter K3"))
        assert sichtbar(s, n["Platzhalter A1"]) and sichtbar(s, n["Platzhalter S1"])
        assert rechts(s, breite) == 5
        assert marke_rechts(s, 0, 0)
        assert fokus_wo(s) == ["H4", "Platzhalter UG Körper", False, "0:0"], fokus_wo(s)
        pille = '.mat-gruppenkopf[data-g="0"][data-u="0"] .mat-nz-pille'
        assert s.js(f"""(() => {{ const b = document.querySelector({json.dumps(pille)}); const c = getComputedStyle(b);
          return [b.className, b.type, b.getAttribute('aria-label'), b.title, b.tabIndex, c.cursor, c.borderTopWidth === '0px' || c.borderTopColor === 'rgba(0, 0, 0, 0)',
                  (() => {{ const p = document.createElement('div'); p.style.color = 'var(--grau-hell)'; document.body.append(p);
                            const f = getComputedStyle(p).color; p.remove(); return c.backgroundColor === f; }})()]; }})()""") == [
            "mat-befund b-nicht_zutreffend mat-nz-pille", "button", f"{UK}: nicht zutreffend – aufheben", "„nicht zutreffend“ aufheben", 0,
            "pointer", True, True]
        assert not s.js("!!document.querySelector('.mat-nz-auf')")
        assert s.js(f"(() => {{ const b = document.querySelector({json.dumps(pille)}); return document.getElementById(b.getAttribute('aria-describedby')).textContent; }})()") == "3 Punkte ausgeblendet"
        if touch:
            nz_mitte_trifft(s, pille)
            flaeche_ = s.js(f"""(() => {{ const b = document.querySelector({json.dumps(pille)}); const r = b.getBoundingClientRect(); const c = getComputedStyle(b);
              const y = r.top + r.height / 2; const trifft = (x, yy) => {{ const t = document.elementFromPoint(x, yy); return !!t && (t === b || b.contains(t)); }};
              return [r.height, b.clientHeight, c.borderTopColor, c.backgroundClip,
                      ...[r.left + r.height / 2, r.left + r.width / 2, r.right - r.height / 2].flatMap((x) => [trifft(x, y - 21.5), trifft(x, y + 21.5)])]; }})()""")
            assert flaeche_[0] >= 44 and flaeche_[1] < 30 and flaeche_[2:4] == ["rgba(0, 0, 0, 0)", "padding-box"] and flaeche_[4:] == [True] * 6, flaeche_
        assert nz_klick(s, '.mat-gruppenkopf[data-g="0"][data-u="0"] > h4') is None
        s.b.warten(0.3)
        assert nz_kopf(s, 0, 0)[0] == "zu" and not sichtbar(s, n["Platzhalter K1"])
        assert nz_db(u, pid)["Platzhalter K1"]["finding"] == "nicht_zutreffend"
        assert nz_klick(s, f'{karte("Platzhalter A1")} [data-wert="nein"]') is None
        assert s.warte(f"document.querySelector('{karte('Platzhalter A1')}').classList.contains('mangel')")
        assert nz_klick(s, '.mat-alle-nz[data-g="0"][data-u="-1"]') is None
        assert s.warte("!!document.querySelector('dialog[open] #c-titel')")
        frage = s.js("[document.querySelector('dialog[open] #c-titel').textContent, document.querySelector('dialog[open] .dlg-body p').textContent,"
                     " document.querySelector('dialog[open] #c-ok').className, document.querySelector('dialog[open] #c-ok').textContent]")
        assert frage[0] == f"„{GA}“: alle Punkte nicht zutreffend?" and frage[2:] == ["btn", "Alle nicht zutreffend"], frage
        assert frage[1].startswith("Bei 1 von 2 Punkten ist schon etwas eingetragen: 1 Mangel."), frage
        if touch:
            for sel in ("dialog[open] #c-ok", "dialog[open] #c-no"):
                nz_mitte_trifft(s, sel)
        assert nz_klick(s, "dialog[open] #c-no") is None
        assert s.warte("!document.querySelector('dialog[open]')")
        assert nz_db(u, pid)["Platzhalter A1"]["finding"] == "mangel"
        assert nz_klick(s, '.mat-alle-nz[data-g="0"][data-u="-1"]') is None
        assert s.warte("!!document.querySelector('dialog[open] #c-ok')")
        assert nz_klick(s, "dialog[open] #c-ok") is None
        assert nz_toast(s, f"„{GA}“: 2 Punkte nicht zutreffend"), "Toast fehlt"
        d = nz_db(u, pid)
        assert [d[t]["finding"] for t in ("Platzhalter A1", "Platzhalter K1", "Platzhalter S1")] == ["nicht_zutreffend"] * 3, d
        assert (d["Platzhalter A2 optional"]["finding"], d["Platzhalter A2 optional"]["value"]) == ("ok", "nein")
        assert d["Platzhalter S2 optional"]["finding"] == "ok" and d["Platzhalter B1"]["finding"] == "ok"
        assert s.warte("document.querySelector('.mat-gruppenkopf[data-g=\"0\"][data-u=\"-1\"]').dataset.zustand === 'zu'")
        assert nz_kopf(s, 0) == ["zu", False, "nicht zutreffend", "nicht zutreffend, 8 Punkte ausgeblendet", 1, "BUTTON nz-aufheben", False], nz_kopf(s, 0)
        assert nz_kopf(s, 0, 0)[:2] == ["schlicht", True] and nz_kopf(s, 0, 1)[:2] == ["schlicht", True]
        assert not any(sichtbar(s, n[t]) for t in ("Platzhalter A1", "Platzhalter A2 optional", "Platzhalter K1", "Platzhalter S2 optional"))
        assert marke_rechts(s, 0, -1) and fokus_wo(s)[:2] == ["H3", GA], fokus_wo(s)
        assert nz_klick(s, '.mat-gruppenkopf[data-g="0"][data-u="-1"] .mat-nz-pille') is None
        assert nz_toast(s, f"„{GA}“: 5 Punkte wieder offen"), "Toast fehlt"
        assert s.warte(f"!!document.querySelector('{karte('Platzhalter A1')}').getClientRects().length")
        assert [nz_kopf(s, 0)[0], nz_kopf(s, 0, 0)[0], nz_kopf(s, 0, 1)[0]] == ["normal"] * 3 and sichtbar(s, n["Platzhalter K1"])
        assert not s.js(f"document.querySelector('{karte('Platzhalter A1')}').classList.contains('mangel')")
        d = nz_db(u, pid)
        assert [(d[t]["finding"], d[t]["value"]) for t in ("Platzhalter A1", "Platzhalter S1")] == [("ok", "ja"), ("ok", "nein")], d
        if not touch:
            assert s.js("document.activeElement.matches('.mat-gruppenkopf[data-g=\"0\"][data-u=\"-1\"] .mat-alle-nz')")
        for _ in range(2):
            assert nz_klick(s, f'{karte("Platzhalter A1")} [data-befund="nicht_zutreffend"]') is None
            s.b.warten(0.3)
        assert s.warte(f"document.querySelector('{karte('Platzhalter A1')} [data-wert=\"ja\"]').getAttribute('aria-checked') === 'true'")
        assert (nz_db(u, pid)["Platzhalter A1"]["finding"], nz_db(u, pid)["Platzhalter A1"]["value"]) == ("ok", "ja")
        for t in ("Platzhalter K1", "Platzhalter K2", "Platzhalter K3", "Platzhalter S1"):
            assert nz_klick(s, f'{karte(t)} [data-befund="nicht_zutreffend"]') is None
            assert s.warte(f"(() => {{ const k = document.querySelector('{karte(t)}'); return k.classList.contains('nz') || !k.getClientRects().length; }})()")
            if t == "Platzhalter K3":
                assert s.warte("document.querySelector('.mat-gruppenkopf[data-g=\"0\"][data-u=\"0\"]').dataset.zustand === 'zu'")
                if not touch:
                    assert fokus_wo(s) == ["H4", UK, False, "0:0"], fokus_wo(s)
        assert s.warte("document.querySelector('.mat-gruppenkopf[data-g=\"0\"][data-u=\"1\"]').dataset.zustand === 'zu'")
        assert nz_kopf(s, 0)[6] and nz_kopf(s, 0, 0)[0] == "zu" and nz_kopf(s, 0, 1)[0] == "zu", (nz_kopf(s, 0), nz_kopf(s, 0, 0), nz_kopf(s, 0, 1))
        assert nz_kopf(s, 0, 1)[3] == "nicht zutreffend, 2 Punkte ausgeblendet", nz_kopf(s, 0, 1)
        assert not sichtbar(s, n["Platzhalter K1"]) and not sichtbar(s, n["Platzhalter S1"])
        pille = '.mat-gruppenkopf[data-g="0"][data-u="1"] .mat-nz-pille'
        if touch:
            assert nz_klick(s, pille) is None
        else:
            nz_mitte(s, pille)
            s.js("document.querySelector('.mat-gruppenkopf[data-g=\"0\"][data-u=\"1\"] > h4').focus()")
            for art in ("keyDown", "keyUp"):
                s.b.rufen("Input.dispatchKeyEvent", type=art, key="Tab", code="Tab", windowsVirtualKeyCode=9)
            fokus = s.js(f"""(() => {{ const b = document.activeElement; const c = getComputedStyle(b);
              return [b.matches({json.dumps(pille)}), b.matches(':focus-visible'), c.outlineStyle, parseFloat(c.outlineWidth) > 0]; }})()""")
            assert fokus == [True, True, "solid", True], fokus
            s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13, text="\r")
            s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
        assert nz_toast(s, f"„{US}“: 1 Punkt wieder offen"), "Toast fehlt"
        assert s.warte("document.querySelector('.mat-gruppenkopf[data-g=\"0\"][data-u=\"1\"]').dataset.zustand === 'normal'")
        assert (nz_db(u, pid)["Platzhalter S1"]["finding"], nz_db(u, pid)["Platzhalter S1"]["value"]) == ("ok", "nein")
        assert sichtbar(s, n["Platzhalter S1"]) and sichtbar(s, n["Platzhalter S2 optional"])
        if not touch:
            s.js("document.querySelector('.mat-alle-nz[data-g=\"1\"]').scrollIntoView({ block: 'center' })")
            s.js("document.querySelector('.mat-alle-nz[data-g=\"1\"]').focus()")
            taste(s, "Enter")
            assert nz_toast(s, f"„{GB}“: 2 Punkte nicht zutreffend"), "Toast fehlt"
            assert s.warte("document.querySelector('.mat-gruppenkopf[data-g=\"1\"]').dataset.zustand === 'zu'")
            assert fokus_wo(s) == ["H3", GB, True, "1:-1"], fokus_wo(s)
            assert s.js("(() => { const c = getComputedStyle(document.activeElement); return c.outlineStyle === 'solid' && parseFloat(c.outlineWidth) > 0; })()")
            taste(s, "Enter")
            s.b.warten(0.4)
            assert nz_kopf(s, 1)[0] == "zu" and nz_db(u, pid)["Platzhalter B1"]["finding"] == "nicht_zutreffend"
            taste(s, "Tab")
            assert s.js("document.activeElement.matches('.mat-gruppenkopf[data-g=\"1\"] .mat-nz-pille:focus-visible')")
            taste(s, "Enter")
            assert nz_toast(s, f"„{GB}“: 2 Punkte wieder offen"), "Toast fehlt"
            assert s.warte("document.querySelector('.mat-gruppenkopf[data-g=\"1\"]').dataset.zustand === 'normal'")
            assert s.js("document.activeElement.matches('.mat-alle-nz[data-g=\"1\"]')")
            assert nz_db(u, pid)["Platzhalter B1"]["finding"] == "ok"
        los = time.time()
        assert nz_klick(s, '.mat-alle-nz[data-g="2"]') is None
        assert nz_toast(s, f"„{GV}“: 30 Punkte nicht zutreffend"), "Toast fehlt"
        dauer = time.time() - los
        assert dauer < 2.5, dauer
        assert {d["finding"] for t, d in nz_db(u, pid).items() if t.startswith("Platzhalter V")} == {"nicht_zutreffend"}
        s.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.6)
        assert s.warte("!!document.querySelector('.mat-gruppenkopf')")
        assert [nz_kopf(s, 2)[0], nz_kopf(s, 0, 0)[0], nz_kopf(s, 0, 1)[0], nz_kopf(s, 0)[0]] == ["zu", "zu", "normal", "normal"]
        assert nz_kopf(s, 2)[3] == "nicht zutreffend, 30 Punkte ausgeblendet" and nz_kopf(s, 2)[4] == 1
        assert not sichtbar(s, n["Platzhalter V1"]) and not sichtbar(s, n["Platzhalter K2"])
        assert rechts(s, breite) == 5 and marke_rechts(s, 2, -1) and marke_rechts(s, 0, 0)
        assert trenner(s) == [["H3", False], ["H4", False], ["H4", False], ["H3", True], ["H3", True]], trenner(s)
        breit_genug(s)
        if s.js("!!document.querySelector('#pr-nutzung')"):
            assert s.waehlen("#pr-nutzung", "ohne") is None
        s.js("document.querySelector('.mat-abschluss-ende').scrollIntoView({ block: 'end' })")
        s.b.warten(0.4)
        assert nz_klick(s, '.mat-ergebnis [data-e="einsatzbereit"]') is None
        assert nz_klick(s, "#pr-ok") is None
        assert s.warte("!!document.querySelector('dialog[open] #fs-ok')"), "Festschreib-Dialog fehlt"
        assert nz_klick(s, "dialog[open] #fs-ok") is None
        assert s.warte("!document.querySelector('#pr-ok') && !!document.querySelector('.mat-protokoll')", sek=20), "nicht festgeschrieben"
        z = u.sql("SELECT completed_at, result FROM mat_inspection WHERE id = ?", (pid,))[0]
        assert z["completed_at"] and z["result"] == "einsatzbereit", z
        lesen = s.js("""[...document.querySelectorAll('.mat-befunde tbody tr')].filter((tr) => tr.textContent.includes('optional') && !tr.textContent.includes('Foto optional'))
          .map((tr) => tr.querySelector('[data-l=Befund]').textContent.trim())""")
        assert lesen and set(lesen) == {"optional"}, lesen
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- Ablauf -------------------------------------------------------------------------------------------------------------

def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        ids = katalog_grund(u.adm)
        unterschrift_hinterlegen(u.app, u.ids["pruefer"])
        for breite, hoehe, touch in GROESSEN:
            los = time.time()
            fid = editor(u, ids["gurte"], breite, hoehe, touch)
            eine_gruppe(u, ids["gurte"], breite, hoehe, touch)
            print(f"Editor {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({time.time() - los:.1f} s)")
        pruefung_und_xss(u, ids, fid)
        print("Absatz in der Prüfung, HTML bleibt Text: bestanden")
        for breite, hoehe, touch in GROESSEN:
            los = time.time()
            autosave(u, ids["gurte"], breite, hoehe, touch)
            ohne_aktive(u, ids["gurte"], breite, hoehe, touch)
            print(f"Automatisches Speichern {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({time.time() - los:.1f} s)")
        for breite, hoehe, touch in GROESSEN:
            los = time.time()
            fid = untergruppen(u, ids["gurte"], breite, hoehe, touch)
            print(f"Untergruppen {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({time.time() - los:.1f} s)")
        untergruppen_pruefung(u, ids, fid)
        print("Untergruppen in der Prüfung: bestanden")
        _, fid = pool_neu(u.adm, ids["gurte"], "Platzhalter Gruppe n. z.", PUNKTE_NZ)
        for breite, hoehe, touch in GROESSEN:
            los = time.time()
            gruppe_nz(u, ids, fid, breite, hoehe, touch)
            print(f"„n. z.“ je Gruppe {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({time.time() - los:.1f} s)")
        los = time.time()
        reiter(u)
        print(f"Reiter „Prüfformulare“: bestanden ({time.time() - los:.1f} s)")
    print("Browser bestanden.")


def test_uebung_mit_untergruppen():
    """Übung der Materialablage mit Katalog: Hat das Katalogformular Untergruppen, zeigen der Editor (Teil
    „Material-Verwaltung“) und die Prüfung (Teil „Prüfer“) sie; jede Übung kommt bis „Geschafft“, die Datenbank bleibt
    unverändert. Ein eigener Server – der Katalog der Übung braucht den Testkatalog allein."""
    # Herkunft: test_material_untergruppen.py::test_uebung.
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    from test_einfuehrung_katalog import katalog_platzhalter
    from test_einfuehrung_material import durchlauf
    with Umgebung() as u:
        kat = katalog_platzhalter(u.app)
        with u.app.test_request_context():
            from flask import g
            from app.material.services import katalog
            g.mat_akteur = "Test"
            for fid in (kat["form_gurte"], kat["form_seil"]):
                punkte = [dict(katalog.punkt_json(p)) for p in katalog.punkte(fid)]
                for p in punkte[1:]:
                    p["untergruppe"] = "Platzhalter Untergruppe"
                katalog.formular_speichern(fid, {"punkte": punkte})
            from app import einfuehrung
            einfuehrung.katalog_vergessen()
            auswahl = einfuehrung.katalog_material()
            u.medien_frei = einfuehrung.katalog_bilder()
        assert {p["untergruppe"] for f in auswahl["formulare"][:2] for p in f["punkte"]} == {"", "Platzhalter Untergruppe"}
        for breite, hoehe, touch in GROESSEN:
            for teil, sel in (("verwaltung", "#fp-tabelle tr.fp-ug-zeile .fp-ug-name"), ("pruefer", "h4.mat-untergruppe")):
                gesehen = []

                def probe(seite, _z, sel=sel, gesehen=gesehen):
                    gesehen.append(seite.js(f"[...document.querySelectorAll({json.dumps(sel)})].map((e) => e.value || e.textContent)"))
                befunde, dauer = durchlauf(u, teil, breite, hoehe, touch, probe)
                assert not befunde, (teil, breite, befunde)
                assert any("Platzhalter Untergruppe" in x for x in gesehen), (teil, breite, gesehen)
                print(f"Übung material/{teil} mit Untergruppen {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({dauer:.1f} s)")


if __name__ == "__main__":
    test_browser()
    test_uebung_mit_untergruppen()
    print(json.dumps({"ok": True}))
