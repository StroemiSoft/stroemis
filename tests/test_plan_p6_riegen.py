"""Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „Riegenkarten“.

1. C3 = B4: Eine mit der Tastatur fokussierte Zelle der Matrix steht neben der klebenden Namensspalte, nie darunter –
   vorwärts und rückwärts durch eine Matrix, die in ihrem Rahmen rollt (zwölf Leistungen); der Rahmen kennt die Breite
   der Namensspalte (scroll-padding-left).
2. F2: Die Matrix zeigt dichte Zellen, sobald die Leistungsspalten in voller Form nicht alle in den Rahmen passen – bei
   1024, 1280 und 1920 px stehen alle fünf Leistungen im Bild (vorher zwei, drei, vier); den Platz, der bleibt, bekommen
   die Leistungsspalten, nicht die Namensspalte. Passen sie in voller Form (zwei Leistungen), bleiben die Zellen voll;
   wird das Fenster schmaler, schaltet die Matrix um.
3. F3: „je Leistung“ und „je Teilnehmende“ ab 700 px Inhaltsbreite mit einzeiliger Zelle direkt neben dem Namen (Zeile
   rund 60 px statt 153 px).
4. F4: Die Nebenzeile der Zelle („wer · wann · Zeit“) in 14 px; am Telefon nur Tag mit Uhrzeit und die Zeit, ohne
   Namen; dazu B13: kein Trennpunkt am Zeilenanfang.
5. F15: In den Dialogen der Riegenkarten klebt die Knopfzeile auch mit der Maus am unteren Rand („Lehrgang anlegen“,
   Bewertungsdialog – dort ist sie das letzte Kind des Dialogs).
6. C12 (deckt F14 „Lehrgang anlegen“): „Titel / Lehrgangsbezeichnung (Pflicht)“, aria-required; leer abgeschickt steht
   der Satz am Feld. F29: Der Leerzustand der Lehrgangssuche nennt den nächsten Schritt, „Suche leeren“ setzt zurück.
7. F20: Lehrgänge als Karten am Telefon ohne Feld-Etiketten – Titel mit „Mehr“ daneben, Datum, Status und „n
   Teilnehmende“ in einer Zeile.
8. F30: Im Kopf je Person (Mängel, Druckansicht) stehen Name und Gliederung auf einer Linie – auch mit Profilbild.
   F32: Unter einer zurückgenommenen Voraussetzung steht „zurückgenommen“ (vorher „zurück“), in seiner Zelle.
9. C9: Die Großansicht hat einen Namen (aria-labelledby auf ihren Titel). B8: Platzhalter des Beschreibungsfelds in
   --grau. B13: „je Teilnehmende“ einzeilig, die Auswahl „Teilnehmende“ passt in ihr Feld, der Name ragt nicht aus der
   klebenden Spalte, die Überschrift der Kataloge trennt an den Wortfugen, der Stempel der Karten bricht ohne Trennpunkt
   am Zeilenanfang um.

Alles Platzhalter. Aufruf: python tests/test_plan_p6_riegen.py
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAU = "rgb(109, 109, 108)"


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as f:
        return f.read()


def test_statisch():
    js, css = lies("app/static/js/pruefungen.js"), lies("app/static/css/pruefungen.css")
    # C3/B4
    assert "scroll-padding-left: var(--kleb-breite, 0px); }" in css
    assert 'rahmen.style.setProperty("--kleb-breite",' in js and 'root.addEventListener("focusin", (e) => {' in js
    assert '!e.target.matches(":focus-visible")' in js           # nur Tastatur – ein Mausklick ginge sonst daneben
    # F2: nach Messung statt nach 900 px Inhaltsbreite
    assert "function rahmenSetzen() {" in js and 't.classList.toggle("dicht", dicht);' in js
    assert "@container liste (max-width: 899px)" not in css
    assert ".bew-matrix:where(.dicht) .zelle :is(.sub, .anhang, .krit-stand) { display: none; }" in css
    assert ".bew-matrix:where(.dicht) .zelle { min-width: 100px; position: relative; }" in css      # C2/B3 bleibt
    assert ".pruef .bew-matrix:where(.dicht) th + th { min-width: 0; max-width: none; width: var(--spalte, 100px); }" in css
    for zeile in ("vorKoepfeSetzen(); rahmenSetzen(); }", "bewertungBinden(); rahmenSetzen(); }",
                  "window.addEventListener(\"resize\", () => { reiterRollen(true); vorKoepfeSetzen(); rahmenSetzen(); });"):
        assert zeile in js, zeile
    # F3
    assert "@container liste (min-width: 700px) {\n  .zelle-zeile { grid-template-columns: minmax(0, min(24rem, 40%)) minmax(0, 1fr);" in css
    assert ".zelle-zeile .sub:empty { display: none; }" in css
    # F4 + B13
    assert ".zelle .sub { font-size: var(--fs-klein); color: var(--grau); white-space: nowrap; }" in css
    assert ".zelle .sub { font-size: var(--fs-marke);" not in css
    assert ".zelle-zeile .sub :is(.sub-wer, .sub-jahr) { display: none; }" in css
    assert '.punkt-zeile > span + span::before { content: " · "; }' in css
    assert '<span class="sub punkt-zeile">${sub}</span>' in js and '<span class="sub-wer">' in js
    # F15: Knopfzeile klebt in allen Dialogen, im Bewertungsdialog als letztes Kind des Dialogs. Seit der Folgerunde
    # zu Phase 6 gilt die allgemeine Regel in app.css auch mit der Maus – der eigene Block der Riegenkarten ist weg.
    assert ":where(#dlg)" not in css
    assert "\ndialog .dlg-body > .dlg-actions:last-child { position: sticky; bottom: 0; z-index: calc(var(--z-inhalt) + 1);" in lies("app/static/css/app.css")   # 2 (DS-11)
    assert ".pruef-dlg .abschluss .dlg-actions" not in css and "const formularFussHtml = (modus) =>" in js
    assert "padding-top: 12px; position: relative; }" in css and ".kriterien-ergebnis li { position: relative; }" in css
    # C12, F29
    assert '<label for="lg-titel">Titel / Lehrgangsbezeichnung (Pflicht)</label>' in js and 'required aria-required="true">' in js
    assert 'data-act="lg-suche-leeren">Suche leeren</button>' in js and 'case "lg-suche-leeren":' in js
    # F20, F30, F32
    assert "@container liste (max-width: 759px) {\n  #lg-tabelle tr { display: flex; flex-wrap: wrap;" in css
    assert "#lg-tabelle td[data-l]::before { content: none; }" in css
    assert "margin: 0 0 8px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }" in css
    assert """'<span class="vk-wort">zurück&shy;genommen</span>'""" in js and ".vk-stempel .vk-wort { display: block; max-width: 5em;" in css
    # C9, B8, B13
    assert '<dialog id="lightbox" class="lightbox" aria-labelledby="lb-titel">' in lies("app/templates/pruefungen.html")
    assert js.count('<h2 id="lb-titel">') == 2
    assert ".md-editor .ProseMirror .placeholder { color: var(--grau); }" in css
    assert "<h1>Prüfungs&shy;leistungs&shy;kataloge${info(" in js and 'S.titel("Prüfungsleistungskataloge", "pruefungen");' in js
    assert ".bew-matrix .linkbtn { display: inline-block; hyphens: auto; }" in css
    assert ".punkt-zeile.umbruch { display: flex; flex-wrap: wrap; margin-left: -1em; clip-path: inset(0 0 0 1em); }" in css
    assert '<span class="punkt-zeile umbruch">' in js
    print("Statisch bestanden.")


# --- Daten -----------------------------------------------------------------------------------------------------------

def lehrgang(u, c, titel, n_tn, n_leistungen):
    """Laufender Lehrgang mit dem Redakteur als Leitung; Person i bekommt in Leistung j ein Ergebnis, außer (i + j) % 4 == 3.
    Leistung 1 hat zwei Kriterien und einen Zeitansatz, die Versuche darin eine gebrauchte Zeit."""
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": titel, "status": "laufend", "ausbilder": [
        {"user_id": u.ids["redakteur"], "funktion": "Leitung", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    tids = []
    for i in range(n_tn):
        r = c.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"vorname": "Platzhalter", "name": f"Person {i + 1}",
                                                                         "gliederung": "OG Musterstadt"})
        assert r.status_code == 201, r.get_json()
        tids.append(r.json["teilnehmer"]["id"])
    lls = []
    for k in range(1, n_leistungen + 1):
        r = c.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": f"Platzhalter-Leistung {k}",
                                                                         "zeitansatz_sekunden": 90 if k == 1 else None})
        assert r.status_code == 201, r.get_json()
        lls.append(r.json["leistung"]["id"])
    kids = [c.post(f"/api/pruefungen/leistungen/{lls[0]}/kriterien", json={"bezeichnung": f"Platzhalter-Kriterium {k}"}).json["kriterium"]["id"]
            for k in "AB"]
    for i, tid in enumerate(tids):
        for j, ll in enumerate(lls):
            if (i + j) % 4 == 3:
                continue
            gut = bool((i + j) % 3)
            daten = {"ergebnis": "bestanden" if gut else "mangelhaft", "kommentar": "" if gut else "Platzhalter"}
            if j == 0:
                daten.update(zeit_sekunden=75, kriterien={str(kids[0]): True, str(kids[1]): gut})
            r = c.post(f"/api/pruefungen/teilnehmer/{tid}/leistungen/{ll}/versuche", json=daten)
            assert r.status_code == 201, r.get_json()
    return lid, tids, lls


def jpeg():
    buf = io.BytesIO()
    Image.new("RGB", (300, 300), (30, 120, 200)).save(buf, "JPEG")
    buf.seek(0)
    return buf


def daten(u):
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    d = {"fuenf": lehrgang(u, c, "Platzhalter fünf Leistungen", 8, 5), "breit": lehrgang(u, c, "Platzhalter zwölf Leistungen", 4, 12),
         "zwei": lehrgang(u, c, "Platzhalter zwei Leistungen", 3, 2)}
    # Lehrgang „fünf“: drei Voraussetzungen – Person 1 erfüllt die erste und hat die zweite gesetzt und zurückgenommen –,
    # dazu ein Profilbild für Person 1 (F30: die Zeile mit Bild).
    lid, tids, _ = d["fuenf"]
    vids = [c.post(f"/api/pruefungen/lehrgaenge/{lid}/voraussetzungen", json={"bezeichnung": f"Platzhalter-Voraussetzung {k}"}).json["voraussetzung"]["id"]
            for k in (1, 2, 3)]
    for vid, werte in ((vids[0], (True,)), (vids[1], (True, False))):
        for wert in werte:
            assert c.put(f"/api/pruefungen/teilnehmer/{tids[0]}/voraussetzungen/{vid}", json={"erfuellt": wert}).status_code == 200
    r = c.post(f"/api/pruefungen/teilnehmer/{tids[0]}/bild", data={"file": (jpeg(), "platzhalter.jpg")},
               headers={"X-Requested-With": "XMLHttpRequest"}, content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    return d


def uebersprungen():
    from einfuehrung_browser import uebersprungen as u
    if u():
        print("übersprungen – kein Chromium")
        return True
    return False


def angebot_weg(s):
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
        s.warte("!document.querySelector('.einfuehrung-angebot')", 5)


def bewertung(s, lid, a, erst=False):
    """Reiter „Bewertung“ des Lehrgangs in der Ansicht a (matrix, leistung, tn) – über den Umschalter, wie ein Mensch."""
    s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
    if erst:
        angebot_weg(s)
    assert s.warte("!!document.querySelector('#bew-inhalt')", 10), lid
    if not s.js(f"!!document.querySelector('#bew-ansicht-{a}[aria-selected=true]')"):
        s.js(f"document.querySelector('#bew-ansicht-{a}').click(); true")
    assert s.warte(f"!!document.querySelector('#bew-ansicht-{a}[aria-selected=true]') && !!document.querySelector('#bew-inhalt')", 5), a


def groesse(s, breite, hoehe):
    s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=hoehe, deviceScaleFactor=1, mobile=False)
    assert s.warte(f"window.innerWidth === {breite}", 5), breite


def tab(s, zurueck=False):
    for art in ("keyDown", "keyUp"):
        s.b.rufen("Input.dispatchKeyEvent", type=art, key="Tab", code="Tab", windowsVirtualKeyCode=9, modifiers=8 if zurueck else 0)


# --- C3 = B4 ---------------------------------------------------------------------------------------------------------
RAHMEN = """JSON.stringify((() => { const f = document.querySelector('#bew-inhalt .table-scroll'), t = f.querySelector('table');
  return { rahmen: f.clientWidth, tabelle: Math.round(t.getBoundingClientRect().width), dicht: t.classList.contains('dicht'),
    polster: parseFloat(getComputedStyle(f).scrollPaddingLeft) || 0, name: Math.round(t.querySelector('th').getBoundingClientRect().width),
    rollLinks: f.scrollLeft, mehr: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })())"""
# Der Stopp der Tastatur: null außerhalb der Matrix; sonst die sichtbare Breite der fokussierten Zelle zwischen der
# klebenden Namensspalte und dem rechten Rand des Rahmens.
STOPP = """JSON.stringify((() => { const a = document.activeElement, f = document.querySelector('#bew-inhalt .table-scroll');
  if (!a || !f || !f.contains(a)) return null;
  if (!a.classList.contains('zelle')) return { art: 'name' };
  const k = a.closest('tr').cells[0].getBoundingClientRect(), r = a.getBoundingClientRect(), fr = f.getBoundingClientRect();
  return { art: 'zelle', sichtbar: Math.max(0, Math.round(Math.min(r.right, fr.right) - Math.max(r.left, k.right))), breite: Math.round(r.width),
           spalte: a.closest('td').cellIndex, zeile: a.closest('tr').rowIndex }; })())"""


def test_c3_fokus(u, d):
    if uebersprungen():
        return
    lid = d["breit"][0]
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        bewertung(s, lid, "matrix", erst=True)
        r = json.loads(s.js(RAHMEN))
        # Zwölf Leistungen passen auch dicht nicht: Die Matrix rollt in ihrem Rahmen, die Seite nicht.
        assert r["dicht"] and r["tabelle"] > r["rahmen"] + 100 and r["mehr"] <= 0, r
        assert r["name"] <= r["polster"] <= r["name"] + 12, r                  # Polster = Namensspalte (+ Platz für den Ring)
        for zurueck in (False, True):
            s.js("(() => { const f = document.querySelector('#bew-inhalt .table-scroll'); f.scrollLeft = 0;"
                 " const z = [...f.querySelectorAll('.linkbtn, .zelle')]; z[%s].focus(); return true; })()" % ("z.length - 1" if zurueck else "0"))
            zellen, gerollt = 0, False
            for _ in range(70):
                tab(s, zurueck)
                st = json.loads(s.js(STOPP))
                if st is None:
                    break
                if st["art"] == "zelle":
                    zellen += 1
                    assert st["sichtbar"] >= st["breite"] - 1, (zurueck, st)          # ganz zu sehen, nicht unter der Namensspalte
                    gerollt = gerollt or json.loads(s.js(RAHMEN))["rollLinks"] > 0
            assert zellen >= 40 and gerollt, (zurueck, zellen, gerollt)
        # Rahmen am rechten Ende, Fokus in die erste Leistungsspalte der zweiten Zeile (der Fall aus dem Audit).
        z = json.loads(s.js("""JSON.stringify((() => { const f = document.querySelector('#bew-inhalt .table-scroll'); f.scrollLeft = f.scrollWidth;
          const z = f.querySelector('tbody tr:nth-child(2) td:nth-child(2) .zelle'); z.focus();
          const k = z.closest('tr').cells[0].getBoundingClientRect(), r = z.getBoundingClientRect();
          return { links: Math.round(r.left), klebtBis: Math.round(k.right) }; })())"""))
        assert z["links"] >= z["klebtBis"], z
        # Ein Mausklick auf eine angeschnittene Zelle rollt nicht (sonst rutschte sie unter dem Zeiger weg).
        s.js("(() => { document.activeElement.blur(); const f = document.querySelector('#bew-inhalt .table-scroll'); f.scrollLeft = 40; return true; })()")
        vor = json.loads(s.js(RAHMEN))["rollLinks"]
        p = json.loads(s.js("""JSON.stringify((() => { const f = document.querySelector('#bew-inhalt .table-scroll'), fr = f.getBoundingClientRect();
          const z = [...f.querySelectorAll('tbody tr:first-child .zelle')].find((x) => { const r = x.getBoundingClientRect(); return r.left < fr.right - 20 && r.right > fr.right + 10; });
          if (!z) return null; const r = z.getBoundingClientRect(); return { x: Math.round((r.left + fr.right) / 2), y: Math.round(r.top + r.height / 2) }; })())"""))
        assert p, "keine angeschnittene Zelle am rechten Rand"
        s.b.rufen("Input.dispatchMouseEvent", type="mousePressed", x=p["x"], y=p["y"], button="left", clickCount=1)
        assert json.loads(s.js(RAHMEN))["rollLinks"] == vor, "Mausklick hat den Rahmen gerollt"
        s.b.rufen("Input.dispatchMouseEvent", type="mouseReleased", x=p["x"], y=p["y"], button="left", clickCount=1)
        assert s.warte("!!document.querySelector('#dlg[open]')", 10), "der Klick auf die angeschnittene Zelle öffnet den Dialog"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("C3/B4 bestanden.")


# --- F2 --------------------------------------------------------------------------------------------------------------
MATRIX = """JSON.stringify((() => { const t = document.querySelector('.bew-matrix'), f = t.closest('.table-scroll'), fr = f.getBoundingClientRect();
  const koepfe = [...t.querySelectorAll('thead th')].slice(1);
  const sichtbar = (sel) => [...t.querySelectorAll('.zelle ' + sel)].some((e) => e.getClientRects().length);
  const sub = [...t.querySelectorAll('.zelle .sub')].find((e) => e.getClientRects().length);
  return { rahmen: f.clientWidth, tabelle: Math.round(t.getBoundingClientRect().width), dicht: t.classList.contains('dicht'),
    spalten: koepfe.length, ganz: koepfe.filter((k) => { const r = k.getBoundingClientRect(); return r.left >= fr.left - 1 && r.right <= fr.right + 1; }).length,
    name: Math.round(t.querySelector('th').getBoundingClientRect().width), spalte: Math.round(koepfe[0].getBoundingClientRect().width),
    sub: sichtbar('.sub'), krit: sichtbar('.krit-stand'), subGroesse: sub ? getComputedStyle(sub).fontSize : null,
    subZeilen: sub ? new Set([...sub.querySelectorAll('span')].flatMap((x) => [...x.getClientRects()].map((q) => Math.round(q.top)))).size : 0,
    mehr: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })())"""


def test_f2_matrix(u, d):
    if uebersprungen():
        return
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        erst = True
        for breite, hoehe in ((1024, 768), (1280, 900), (1920, 1080)):
            groesse(s, breite, hoehe)
            bewertung(s, d["fuenf"][0], "matrix", erst=erst)
            erst = False
            m = json.loads(s.js(MATRIX))
            # Alle fünf Leistungen stehen ganz im Bild (vorher 2, 3 bzw. 4 von 5). Bei 1024 und 1280 px passen sie in voller
            # Form nicht: dichte Zellen. Bei 1920 px hängt es an der Schrift des Rechners – dicht oder voll, aber alle im Bild.
            assert m["spalten"] == 5 and m["ganz"] == 5 and m["tabelle"] <= m["rahmen"] + 1 and m["mehr"] <= 0, (breite, m)
            assert m["dicht"] or breite == 1920, (breite, m)
            assert m["sub"] == m["krit"] == (not m["dicht"]), (breite, m)
            # Den Platz, der bleibt, bekommen die Leistungsspalten – die Namensspalte bleibt schmal.
            assert m["name"] <= 240 and m["spalte"] >= (m["rahmen"] - m["name"]) / 5 - 3, (breite, m)
        # Zwei Leistungen passen bei 1280 px in voller Form: volle Zellen, Nebenzeile in 14 px und einer Zeile (F4).
        groesse(s, 1280, 900)
        bewertung(s, d["zwei"][0], "matrix")
        m = json.loads(s.js(MATRIX))
        assert not m["dicht"] and m["sub"] and m["krit"] and m["ganz"] == 2 and m["mehr"] <= 0, m
        assert m["subGroesse"] == "14px" and m["subZeilen"] == 1, m
        # Das Fenster wird schmaler, die volle Form passt nicht mehr: Die Matrix schaltet um – und zurück.
        groesse(s, 560, 900)
        assert s.warte("document.querySelector('.bew-matrix').classList.contains('dicht')", 5)
        m = json.loads(s.js(MATRIX))
        assert not m["sub"] and m["ganz"] == 2 and m["mehr"] <= 0, m
        groesse(s, 1280, 900)
        assert s.warte("!document.querySelector('.bew-matrix').classList.contains('dicht')", 5)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("F2 bestanden.")


# --- F3, F4, B13 (Nebenzeile) ------------------------------------------------------------------------------------------
# Zeilen der Liste: Höhe, Zelle, Abstand zwischen Name und Zelle; Nebenzeile: Schriftgröße, Zeilenzahl, sichtbarer Text
# und ob ein Trennpunkt (aus ::before) am Anfang einer Zeile steht.
LISTE = """JSON.stringify((() => { const zs = [...document.querySelectorAll('.zellen-liste .zelle-zeile')];
  return { mehr: document.documentElement.scrollWidth - document.documentElement.clientWidth, zeilen: zs.map((z) => {
    const c = z.querySelector('.zelle'), s = c.querySelector('.sub'), n = z.querySelector('.name'), cr = c.getBoundingClientRect();
    const st = [...s.children].filter((x) => x.getClientRects().length);
    const tops = st.map((x) => Math.round(x.getBoundingClientRect().top));
    // Beschnitten (clip-path) ist der linke Rand der Nebenzeile: Ein Stück, das dort beginnt, zeigt seinen Punkt nicht.
    const beschnitten = getComputedStyle(s).clipPath !== 'none', sl = s.getBoundingClientRect().left;
    return { offen: c.classList.contains('st-offen'), hoehe: Math.round(z.getBoundingClientRect().height), zelle: [Math.round(cr.width), Math.round(cr.height)],
      luecke: Math.round(cr.left - n.getBoundingClientRect().left), rechts: Math.round(z.getBoundingClientRect().right - cr.right),
      subGroesse: getComputedStyle(s).fontSize, subZeilen: new Set(tops).size, stuecke: st.map((x) => x.innerText.trim()),
      wer: !!s.querySelector('.sub-wer') && !!s.querySelector('.sub-wer').getClientRects().length,
      punktVorn: st.filter((x, i) => i > 0 && tops[i] > tops[i - 1] + 4 && getComputedStyle(x, '::before').content.includes('·')
        && !(beschnitten && x.getBoundingClientRect().left <= sl + 1)).length }; }) }; })())"""


def test_f3_f4_listen(u, d):
    if uebersprungen():
        return
    lid = d["fuenf"][0]
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        for a in ("leistung", "tn"):
            bewertung(s, lid, a, erst=a == "leistung")
            li = json.loads(s.js(LISTE))
            bewertet = [z for z in li["zeilen"] if not z["offen"]]
            assert len(bewertet) >= 3 and li["mehr"] <= 0, (a, li)
            for z in bewertet:
                # Zeile rund 60 px (vorher 136–153 px), Zelle einzeilig neben dem Namen statt 128 px schmal am rechten Rand.
                assert z["hoehe"] <= 80 and z["zelle"][1] <= 44 and z["zelle"][0] >= 250, (a, z)
                assert z["luecke"] <= 420 and z["rechts"] >= 100, (a, z)
                assert z["subGroesse"] == "14px" and z["subZeilen"] == 1 and z["wer"] and z["punktVorn"] == 0, (a, z)
            # Ohne Bewertung („offen“): Zeichen und Wort nebeneinander – die leere Nebenzeile zählt nicht als Stück.
            offen = [z for z in li["zeilen"] if z["offen"]]
            assert offen and all(z["zelle"][1] <= 44 and z["hoehe"] <= 80 for z in offen), (a, offen)
        # Leistung 1 trägt die gebrauchte Zeit: drei Stücke – wer, wann (mit Jahr), Zeit.
        bewertung(s, lid, "leistung")
        z = next(z for z in json.loads(s.js(LISTE))["zeilen"] if not z["offen"])
        assert len(z["stuecke"]) == 3 and z["stuecke"][0].endswith("redakteur") and z["stuecke"][2] == "01:15", z
        assert len(z["stuecke"][1].split(".")[2]) >= 4, z
        # Große Schrift (Text 200 %): Die Nebenzeile passt nicht mehr in eine Zeile und bricht zwischen den Stücken um –
        # ohne Trennpunkt am Zeilenanfang, und die Seite rollt nicht seitwärts.
        groesse(s, 800, 768)
        s.js("document.documentElement.style.fontSize = '200%'; true")
        assert s.warte("parseFloat(getComputedStyle(document.querySelector('.zelle-zeile .sub')).fontSize) > 20", 5)
        li = json.loads(s.js(LISTE))
        bewertet = [z for z in li["zeilen"] if not z["offen"]]
        assert li["mehr"] <= 0 and any(z["subZeilen"] >= 2 for z in bewertet), li
        assert all(z["punktVorn"] == 0 for z in bewertet), li
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Telefon: nur Tag mit Uhrzeit und die Zeit, untereinander und ohne Namen; die Seite rollt nicht seitwärts.
    s = u.seite("redakteur", 360, 780, True, angebot=False)
    try:
        for a in ("leistung", "tn"):
            bewertung(s, lid, a, erst=a == "leistung")
            li = json.loads(s.js(LISTE))
            bewertet = [z for z in li["zeilen"] if not z["offen"]]
            assert len(bewertet) >= 3 and li["mehr"] <= 0, (a, li)
            for z in bewertet:
                assert z["subGroesse"] == "14px" and not z["wer"] and z["subZeilen"] <= 2 and z["punktVorn"] == 0, (a, z)
                assert all("·" not in st for st in z["stuecke"]), (a, z)
                assert z["zelle"][0] <= 130, (a, z)                    # die Statusspalte bleibt schmal, der Name behält seinen Platz
        bewertung(s, lid, "leistung")
        z = next(z for z in json.loads(s.js(LISTE))["zeilen"] if not z["offen"])
        assert len(z["stuecke"]) == 2 and z["stuecke"][1] == "01:15", z
        tag = z["stuecke"][0].split(" ")[0]
        assert len(tag) == 6 and tag.endswith("."), z                   # „07.12.“ – ohne Jahr
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("F3 und F4 bestanden.")


# --- F15, C12, F29 ---------------------------------------------------------------------------------------------------
# Die Knopfzeile des offenen Dialogs: klebt sie, liegt sie ganz im Dialog, rollt der Inhalt darüber?
KNOPFZEILE = """JSON.stringify((() => { const d = document.querySelector('#dlg'), bd = d.querySelector('.dlg-body'), a = bd.lastElementChild;
  const dr = d.getBoundingClientRect(), ar = a.getBoundingClientRect();
  return { zeile: a.classList.contains('dlg-actions'), klebt: getComputedStyle(a).position, rollt: bd.scrollHeight - bd.clientHeight, oben: bd.scrollTop,
    imDialog: ar.top >= dr.top - 1 && ar.bottom <= dr.bottom + 1, dialogRollt: d.scrollHeight - d.clientHeight,
    knoepfe: [...a.querySelectorAll('button')].map((b) => b.textContent.trim()) }; })())"""


def test_dialoge(u, d):
    if uebersprungen():
        return
    lid, tids, lls = d["fuenf"]
    # 1280 × 640 px mit der Maus: Die Dialoge sind höher als das Fenster hergibt, ihr Inhalt rollt.
    s = u.seite("redakteur", 1280, 640, False, angebot=False)
    try:
        s.oeffnen("/riegenkarten", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('[data-act=lg-neu]') && !!document.querySelector('#lg-tabelle')", 10)
        s.js("document.querySelector('[data-act=lg-neu]').click(); true")
        assert s.warte("!!document.querySelector('#dlg[open] #lg-save')", 10)
        k = json.loads(s.js(KNOPFZEILE))
        assert k["zeile"] and k["klebt"] == "sticky" and k["rollt"] > 20 and k["oben"] == 0 and k["imDialog"], k        # F15
        assert k["knoepfe"] == ["Abbrechen", "Lehrgang anlegen"], k
        f = json.loads(s.js("""JSON.stringify((() => { const f = document.querySelector('#lg-titel');
          return { label: document.querySelector('label[for=lg-titel]').textContent, pflicht: f.required, aria: f.getAttribute('aria-required') }; })())"""))
        assert f == {"label": "Titel / Lehrgangsbezeichnung (Pflicht)", "pflicht": True, "aria": "true"}, f              # C12
        # Leer abgeschickt: der Satz am Feld, Fokus im Feld – keine Sprechblase des Browsers, kein Toast.
        s.js("document.querySelector('#lg-save').click(); true")
        assert s.warte("document.querySelector('#lg-titel').getAttribute('aria-invalid') === 'true'", 5)
        f = json.loads(s.js("""JSON.stringify((() => { const p = document.getElementById('lg-titel-fehler');
          return { satz: p && !p.hidden ? p.textContent : null, rolle: p && p.getAttribute('role'), fokus: document.activeElement.id }; })())"""))
        assert f == {"satz": "Bitte einen Titel angeben.", "rolle": "alert", "fokus": "lg-titel"}, f
        s.js("document.querySelector('#dlg [data-close]').click(); true")
        assert s.warte("!document.querySelector('#dlg[open]')", 5)
        # F29: Suche ohne Treffer nennt den nächsten Schritt; „Suche leeren“ bringt die Liste zurück.
        s.js("(() => { const f = document.querySelector('#lg-suche'); f.value = 'gibtesnicht'; f.dispatchEvent(new Event('input', { bubbles: true })); return true; })()")
        assert s.warte("!!document.querySelector('#lg-liste .leerzustand [data-act=lg-suche-leeren]')", 10)
        text = s.js("document.querySelector('#lg-liste .leerzustand').innerText")
        assert "Kein Lehrgang passt zur Suche." in text and "Prüf die Schreibweise" in text and "Titel, Ort und Nummer" in text, text
        s.js("document.querySelector('[data-act=lg-suche-leeren]').click(); true")
        assert s.warte("document.querySelectorAll('#lg-tabelle tbody tr').length >= 3 && document.querySelector('#lg-suche').value === ''", 10)
        assert s.js("document.activeElement.id") == "lg-suche"
        # Bewertungsdialog einer mangelhaften Zelle (Person 1, Leistung 1): Übersicht – die Knopfzeile ist das letzte Kind
        # des Dialogs, mit „Nachprüfung durchführen“; im Formular („Bearbeiten“) klebt sie über dem rollenden Inhalt.
        bewertung(s, lid, "matrix")
        s.js(f"document.querySelector('.zelle[data-tid=\"{tids[0]}\"][data-lid=\"{lls[0]}\"]').click(); true")
        assert s.warte("!!document.querySelector('#dlg[open] #bw-np')", 10)
        k = json.loads(s.js(KNOPFZEILE))
        assert k["zeile"] and k["klebt"] == "sticky" and k["imDialog"] and k["knoepfe"] == ["Schließen", "Nachprüfung durchführen"], k
        s.js("document.querySelector('#dlg[open] [data-v-edit]').click(); true")
        assert s.warte("!!document.querySelector('#dlg[open] #bw-schliessen') && !!document.querySelector('#dlg[open] #bw-wahl')", 10)
        # Der Dialog rollt beim Öffnen zum Formular – am Anfang wie am Ende des Inhalts steht die Knopfzeile im Dialog.
        for wohin in ("0", "document.querySelector('#dlg .dlg-body').scrollHeight"):
            s.js(f"document.querySelector('#dlg .dlg-body').scrollTop = {wohin}; true")
            k = json.loads(s.js(KNOPFZEILE))
            assert k["zeile"] and k["klebt"] == "sticky" and k["rollt"] > 20 and k["imDialog"] and k["knoepfe"] == ["Schließen"], (wohin, k)
            # Nur der Inhalt rollt, nicht der Dialog selbst (vorher ein zweiter Rollbalken: die unsichtbare Ansage der
            # Kriterien hing am Dialog) – sonst rollte die klebende Knopfzeile mit dem Dialog aus dem Bild.
            assert k["dialogRollt"] <= 0, (wohin, k)
        assert s.js("!!document.querySelector('#dlg .dlg-body > .dlg-actions.bw-fuss #bw-stand')")
        s.js("document.querySelector('#bw-schliessen').click(); true")
        assert s.warte("!document.querySelector('#dlg[open]')", 5)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("F15, C12 und F29 bestanden.")


# --- F30, F32, C9, B8 (Rechner) -------------------------------------------------------------------------------------
# Kopf je Person: Oberkante der Schrift von Name und Gliederung, und ob ein Profilbild davorsteht.
KOEPFE = """JSON.stringify([...document.querySelectorAll('.tn-gruppe > :is(h2, h3)')].map((h) => {
  const oben = (x) => { const r = document.createRange(); r.selectNodeContents(x); return Math.round(r.getClientRects()[0].top * 10) / 10; };
  return { bild: !!h.querySelector('.tn-bild img'), name: oben(h.querySelector('.tn-name')), gliederung: oben(h.querySelector('.muted')) }; }))"""


def test_teilnehmende_maengel(u, d):
    if uebersprungen():
        return
    lid, tids, _ = d["fuenf"]
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        # F32: „zurückgenommen“ über dem Tag, grau, in seiner Zelle; der volle Stempel bleibt in Name und title.
        s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('.tn-matrix button.vk-stempel.nein')", 10)
        z = json.loads(s.js("""JSON.stringify((() => { const b = document.querySelector('.tn-matrix button.vk-stempel.nein'), td = b.closest('td');
          const r = b.getBoundingClientRect(), tr = td.getBoundingClientRect(), w = b.querySelector('.vk-wort');
          return { wort: w.textContent.replace(/\u00ad/g, ''), tag: b.textContent.replace(w.textContent, '').trim(), farbe: getComputedStyle(b).color,
            inZelle: r.left >= tr.left - 0.5 && r.right <= tr.right + 0.5, name: b.getAttribute('aria-label'), titel: b.title,
            polster: parseFloat(getComputedStyle(td.closest('.table-scroll')).scrollPaddingLeft) || 0 }; })())"""))
        assert z["wort"] == "zurückgenommen" and len(z["tag"]) == 6 and z["farbe"] == GRAU and z["inZelle"], z
        assert z["name"].startswith("Verlauf: zurückgenommen,") and "zurückgenommen" in z["titel"], z
        assert z["polster"] > 100, z                                       # C3: auch der Rahmen der Voraussetzungen kennt seine Namensspalte
        # C9: Die Großansicht des Profilbilds heißt nach ihrem Titel.
        s.js("document.querySelector('.tn-matrix .tn-bild.klick').click(); true")
        assert s.warte("!!document.querySelector('dialog#lightbox[open] #lb-titel')", 10)
        g = json.loads(s.js("""JSON.stringify((() => { const l = document.querySelector('dialog#lightbox');
          return { verweis: l.getAttribute('aria-labelledby'), titel: document.getElementById('lb-titel').textContent.trim() }; })())"""))
        assert g["verweis"] == "lb-titel" and g["titel"].startswith("Platzhalter Person 1"), g
        s.js("document.querySelector('#lb-close').click(); true")
        assert s.warte("!document.querySelector('dialog#lightbox[open]')", 5)
        # F30: Mängel – Name und Gliederung auf einer Linie, mit und ohne Profilbild; ebenso in der Druckansicht.
        s.js("document.querySelector('[data-reiter=maengel]').click(); true")
        assert s.warte("document.querySelectorAll('.tn-gruppe > h3').length >= 3", 10)
        k = json.loads(s.js(KOEPFE))
        assert any(x["bild"] for x in k) and any(not x["bild"] for x in k), k
        assert all(abs(x["name"] - x["gliederung"]) <= 1 for x in k), k           # vorher 8 px Versatz in der Zeile mit Bild
        s.oeffnen(f"/riegenkarten/{lid}/druck", warten=0.5)
        assert s.warte("document.querySelectorAll('.tn-gruppe > h2').length >= 3", 10)
        k = json.loads(s.js(KOEPFE))
        assert any(x["bild"] for x in k) and all(abs(x["name"] - x["gliederung"]) <= 1 for x in k), k
        # B8: Platzhalter des Beschreibungsfelds („Prüfungsleistung anlegen“) in --grau statt #999.
        s.oeffnen(f"/riegenkarten/{lid}#leistungen", warten=0.5)
        assert s.warte("!!document.querySelector('[data-act=pl-neu]')", 10)
        s.js("document.querySelector('[data-act=pl-neu]').click(); true")
        assert s.warte("!!document.querySelector('#dlg[open] .ProseMirror .placeholder')", 30), "Editor der Beschreibung lädt nicht"
        assert s.js("getComputedStyle(document.querySelector('#dlg .ProseMirror .placeholder')).color") == GRAU
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("F30, F32, C9 und B8 bestanden.")


# --- F20, B13 (Telefon) ----------------------------------------------------------------------------------------------
KARTEN = """JSON.stringify([...document.querySelectorAll('#lg-tabelle tbody tr')].map((tr) => {
  const td = (l) => tr.querySelector('td[data-l=' + l + ']'), r = (e) => e.getBoundingClientRect(), mitte = (e) => Math.round(r(e).top + r(e).height / 2);
  const mehr = tr.querySelector('td.tabelle-aktionen summary, td.tabelle-aktionen button'), titel = tr.querySelector('a.titel');
  return { hoehe: Math.round(r(tr).height), etiketten: [...tr.querySelectorAll('td[data-l]')].map((x) => getComputedStyle(x, '::before').content).filter((c) => c !== 'none' && c !== 'normal'),
    eineZeile: new Set(['Datum', 'Status', 'Teilnehmende'].map((l) => mitte(td(l)))).size === 1 || Math.max(...['Datum', 'Status', 'Teilnehmende'].map((l) => mitte(td(l)))) - Math.min(...['Datum', 'Status', 'Teilnehmende'].map((l) => mitte(td(l)))) <= 4,
    tn: getComputedStyle(td('Teilnehmende'), '::after').content, mehrNebenTitel: !!mehr && r(mehr).left >= r(titel).right && r(mehr).top < r(titel).bottom && r(mehr).bottom > r(titel).top,
    mehrHoehe: mehr ? Math.round(r(mehr).height) : 0, unterTitel: r(td('Datum')).top >= r(titel).bottom }; }))"""
# Stempel der Karten: Stücke, die eine neue Zeile beginnen, stehen am abgeschnittenen linken Rand (ihr Punkt ist nicht zu sehen).
STEMPEL = """JSON.stringify([...document.querySelectorAll('.tn-mobil small.vk-stand .punkt-zeile')].filter((p) => p.getClientRects().length).map((p) => {
  const st = [...p.children], pl = p.getBoundingClientRect().left, tops = st.map((x) => Math.round(x.getBoundingClientRect().top));
  return { text: st.map((x) => x.textContent), beschnitten: getComputedStyle(p).clipPath !== 'none',
    punktVorn: st.filter((x, i) => i > 0 && tops[i] > tops[i - 1] + 4 && x.getBoundingClientRect().left > pl + 1).length,
    umbrueche: st.filter((x, i) => i > 0 && tops[i] > tops[i - 1] + 4).length }; }))"""


def test_telefon(u, d):
    if uebersprungen():
        return
    lid, tids, _ = d["fuenf"]
    s = u.seite("redakteur", 360, 780, True, angebot=False)
    try:
        # F20: Karten der Lehrgangsliste.
        s.oeffnen("/riegenkarten", warten=0.5)
        angebot_weg(s)
        assert s.warte("document.querySelectorAll('#lg-tabelle tbody tr').length >= 3", 10)
        karten = json.loads(s.js(KARTEN))
        for k in karten:
            assert k["etiketten"] == [] and k["hoehe"] <= 240, k                    # vorher 301–344 px mit fünf Etiketten
            assert k["eineZeile"] and k["unterTitel"] and "Teilnehmende" in k["tn"], k
            assert k["mehrNebenTitel"] and k["mehrHoehe"] >= 44, k
        assert s.js("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
        # B13: Überschrift der Kataloge trennt an den Wortfugen (weiche Trennstellen), der Seitentitel bleibt ohne.
        s.oeffnen("/riegenkarten/kataloge", warten=0.5)
        assert s.warte("!!document.querySelector('.page-head h1')", 10)
        h = json.loads(s.js("JSON.stringify({ h1: document.querySelector('.page-head h1').firstChild.data, titel: document.title })"))
        assert h["h1"] == "Prüfungs\u00adleistungs\u00adkataloge" and "\u00ad" not in h["titel"] and "Prüfungsleistungskataloge" in h["titel"], h
        # B13: Umschalter einzeilig, Auswahl „Teilnehmende“ passt in ihr Feld (ohne Gliederung in Klammern).
        bewertung(s, lid, "tn")
        b = json.loads(s.js("""JSON.stringify((() => { const s = document.querySelector('#bew-sel-tn'), c = getComputedStyle(s);
          const m = document.createElement('span'); m.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap;font:' + c.font;
          m.textContent = s.selectedOptions[0].text; document.body.append(m); const breite = m.getBoundingClientRect().width; m.remove();
          const tabs = [...document.querySelectorAll('.bew-umschalter [role=tab]')].map((t) => t.getBoundingClientRect());
          return { text: s.selectedOptions[0].text, breite: Math.round(breite), platz: Math.round(s.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight) - 24),
            hoehen: tabs.map((r) => Math.round(r.height)), zeilen: new Set(tabs.map((r) => Math.round(r.top))).size,
            mehr: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })())"""))
        assert b["text"] == "Platzhalter Person 1" and b["breite"] <= b["platz"], b
        assert b["zeilen"] == 1 and all(44 <= h <= 48 for h in b["hoehen"]) and b["mehr"] <= 0, b      # vorher 62 px („je / Teilnehmende“)
        # B13: Matrix – der Name bleibt in der klebenden Spalte.
        s.js("document.querySelector('#bew-ansicht-matrix').click(); true")
        assert s.warte("!!document.querySelector('.table-scroll .bew-matrix')", 5)
        raus = json.loads(s.js("""JSON.stringify([...document.querySelectorAll('.bew-matrix tbody td:first-child')].map((td) => { const r = document.createRange();
          r.selectNodeContents(td.querySelector('.linkbtn')); return Math.round(Math.max(...[...r.getClientRects()].map((q) => q.right)) - td.getBoundingClientRect().right); }))"""))
        assert raus and all(x <= 0 for x in raus), raus
        # B13: Stempel in den Karten der Teilnehmenden – Umbruch ohne Trennpunkt am Zeilenanfang; „zurückgenommen“ steht da.
        s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=0.5)
        assert s.warte("!!document.querySelector('.tn-mobil .tn-karte')", 10)
        s.js("document.querySelectorAll('.tn-karte details').forEach((x) => { x.open = true; }); true")
        assert s.warte("document.querySelectorAll('.tn-mobil small.vk-stand .punkt-zeile').length >= 2", 5)
        st = json.loads(s.js(STEMPEL))
        assert len(st) >= 2 and all(x["beschnitten"] and x["punktVorn"] == 0 for x in st), st
        assert any(x["umbrueche"] for x in st), st                                    # bei 360 px bricht der Stempel um
        assert any(x["text"][0] == "✗ zurückgenommen" for x in st) and all(len(x["text"]) >= 2 for x in st), st
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("F20 und B13 bestanden.")


if __name__ == "__main__":
    test_statisch()
    from einfuehrung_browser import Umgebung
    with Umgebung() as u:
        d = daten(u)
        test_c3_fokus(u, d)
        test_f2_matrix(u, d)
        test_f3_f4_listen(u, d)
        test_dialoge(u, d)
        test_teilnehmende_maengel(u, d)
        test_telefon(u, d)
