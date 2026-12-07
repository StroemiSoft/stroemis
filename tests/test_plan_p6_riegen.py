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

Alles Platzhalter. Aufruf: python tests/test_plan_p6_riegen.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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
    # F4 + B13
    assert ".zelle .sub { font-size: var(--fs-klein); color: var(--grau); white-space: nowrap; }" in css
    assert ".zelle .sub { font-size: var(--fs-marke);" not in css
    assert ".zelle-zeile .sub :is(.sub-wer, .sub-jahr) { display: none; }" in css
    assert '.punkt-zeile > span + span::before { content: " · "; }' in css
    assert '<span class="sub punkt-zeile">${sub}</span>' in js and '<span class="sub-wer">' in js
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


def daten(u):
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    return {"fuenf": lehrgang(u, c, "Platzhalter fünf Leistungen", 8, 5), "breit": lehrgang(u, c, "Platzhalter zwölf Leistungen", 4, 12),
            "zwei": lehrgang(u, c, "Platzhalter zwei Leistungen", 3, 2)}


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
    s = u.seite("redakteur", 1280, 900, False)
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
    s = u.seite("redakteur", 1280, 900, False)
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
    s = u.seite("redakteur", 1280, 900, False)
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
    s = u.seite("redakteur", 360, 780, True)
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


if __name__ == "__main__":
    test_statisch()
    from einfuehrung_browser import Umgebung
    with Umgebung() as u:
        d = daten(u)
        test_c3_fokus(u, d)
        test_f2_matrix(u, d)
        test_f3_f4_listen(u, d)
