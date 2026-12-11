"""Maßnahmenplan Phase 5c (Riegenkarten-Sprache und Telefon/Tablet), Paket „Riegenkarten“ (Critique 04.12.2026, a).

1. F8: Rot nur für Handlungsbedarf im laufenden Lehrgang – Hinweiszeilen der Lehrgangsliste, Mängel-/Voraussetzungszeile im
   Kopf, Mängelzahl am Reiter und die Plaketten „n offen“ sind im geplanten und abgeschlossenen Lehrgang grau.
2. F9: Teilnehmende mit offener Voraussetzung tragen die Plakette „n offen“, die Zeile bzw. Karte ist nicht mehr rosa.
3. F12: Die vier Reiter des Lehrgangs stehen am Telefon (360 px) in EINER Zeile, die seitlich rollt; der gewählte Reiter
   steht im Bild, ein ausgeblendeter Rand zeigt, dass noch einer kommt; tablist/tab/aria-selected aus Phase 5a bleiben.
4. F13: Kompakter Kopf („Angaben zum Lehrgang“ zugeklappt) bis 800 px Fensterhöhe; im Reiter „Bewertung“ rollt die Seite
   bis zu den klebenden Reitern – am Tablet quer (1024 × 768) beginnt die Matrix im oberen Drittel (vorher y ≈ 453–534).
5. F14: Am Tablet hochkant (768 px) dichte Zellen (Zeichen und Ergebniswort, der Rest im Dialog): alle fünf
   Leistungsspalten im Bild (vorher eine ganz). Die Vorgabe bleibt „Matrix“; eine gemerkte Ansicht hat Vorrang.
6. F10: kein 👍/👎, 📎, ⬜/✅/❌, ✎ oder ⚠ mehr als Bedien- oder Zustandszeichen – ✓/✗ mit Wort in Zellen, Bewertungswahl
   und Lehrgangsergebnis (Entscheidung des Nutzers vom 06.12.2026), Wort „1 Anhang“, gezeichnetes Kästchen mit ✓/✗ und Wort
   bei den Kriterien, gezeichneter Kreis für „in Arbeit“. Gewählt heißt helle Fläche, kräftiger Rand, fett – nicht rot
   gefüllt mit weißer Schrift (Kontrast gemessen).
9. F25: Die Spaltenköpfe der Voraussetzungen stehen waagerecht, solange die Spalten passen (drei bei 1280 px), und erst
   senkrecht, wenn nicht (zwölf bei 1024 px).
7. F22/F23/F24: Lehrgangstitel im Linkstil (rot, unterstrichen), kein „Öffnen“ daneben; Namen durchgezogen statt gepunktet
   unterstrichen; ein zurückgenommener Haken heißt „zurück“ und ist grau statt rot.
8. Rest aus Phase 5b: Initialen im Kreis bleiben bei 32 px Grundschrift im Kreis (der kleine Kreis wächst mit, bei 16 px
   28 px; in den großen Kreisen wird die Schrift nicht größer, als der Kreis fasst).

Alles Platzhalter. Aufruf: python tests/test_plan_p5c_riegen.py
"""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"X-Requested-With": "XMLHttpRequest"}
ROT, GRAU = "rgb(227, 6, 19)", "rgb(109, 109, 108)"
# Seit dem Maßnahmenplan vom 08.12.2026 (Phase 1): Links Anthrazit, Handlungsbedarf im dunklen Rot (--status-gesperrt-text).
ANTHRAZIT, DUNKELROT = "rgb(87, 87, 86)", "rgb(179, 0, 14)"


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as f:
        return f.read()


def ohne_kommentare(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(z for z in text.splitlines() if not z.lstrip().startswith("//"))


def test_statisch():
    js, css, app = lies("app/static/js/pruefungen.js"), lies("app/static/css/pruefungen.css"), lies("app/static/css/app.css")
    code = ohne_kommentare(js)
    # F8
    assert 'const handeln = (lg) => !!lg && lg.status === "laufend";' in js
    assert '<div class="lg-hinweis${handeln(lg) ? " handeln" : ""}">' in js
    # Seit dem Maßnahmenplan vom 08.12.2026 (Phase 1) über das Status-Token (dunkles Rot).
    assert ".pruef .lg-hinweis { color: var(--grau);" in css and ".pruef .lg-hinweis.handeln { color: var(--status-gesperrt-text); font-weight: 700; }" in css
    assert ".fortschritt .maengel.handeln { color: var(--status-gesperrt-text); font-weight: 700; }" in css
    assert '<span class="reiter-zahl${handeln(lg) ? " offen" : ""}" title="offene Mängel">' in js
    # F9: keine rosa Zeilen und Karten mehr, auch nicht in app.css.
    assert '<tr class="${tn.eingefroren ? "gesperrt" : ""}" data-tid="${tn.id}">' in js
    assert '<div class="tn-karte${tn.eingefroren ? " gesperrt" : ""}">' in js
    for alt in ("tr.offen td { background", ".tn-karte.offen {", "tr.gesperrt.offen"):
        assert alt not in css, alt
    assert ".tn-karte.offen" not in app and "tr.offen td" not in app
    # F12
    assert ".pruef .c-tabs.reiter { flex-wrap: nowrap; overflow-x: auto;" in css
    # Randhinweis seit dem UI/UX-Audit (DS-15) über den gemeinsamen Baustein .rollrand (app.css, S.rollrand).
    assert '<div class="c-tabs reiter reiter-linie rollrand"' in js and "function reiterRollen(aktivZeigen) {" in js
    assert ".rollrand.rollt-rechts {" in app and "S.rollrand(leiste);" in js
    assert ".pruef .c-tabs.reiter button { padding: 10px 2px; font-size: var(--fs-klein); }" not in css
    # F13
    assert 'const kompaktMq = window.matchMedia("(max-width: 760px), (max-height: 800px)");' in js
    assert "@media (min-width: 761px) and (min-height: 801px) {\n  .pruef details.lg-kopf > summary { display: none; }\n}" in css
    assert "function bewertungNachOben() {" in js and "else bewertungNachOben();" in js
    # F14 – seit Phase 6 (Neubewertung 07.12.2026, F2) nach Messung statt fest bis 900 px Inhaltsbreite: Klasse „dicht“.
    assert ".bew-matrix:where(.dicht) .zelle :is(.sub, .anhang, .krit-stand) { display: none; }" in css
    assert "function rahmenSetzen() {" in js
    # F10 (Teil)
    for zeichen in ("👍", "👎", "📎", "✅", "❌", "⬜", "✎", "⚠"):
        assert zeichen not in code and zeichen not in ohne_kommentare(css), zeichen
    assert 'const KRIT_SYM = { leer: "", ja: "✓", nein: "✗" };' in js
    assert 'bestanden: { sym: "✓", txt: "bestanden" },' in js and 'mangelhaft: { sym: "✗", txt: "mangelhaft" },' in js
    assert 'knopf("bestanden", "✓", "bestanden", "ja")}${knopf("nicht_bestanden", "✗", "nicht bestanden", "nein")}' in js
    # Seit Phase 6 (F16): gewählt über die gemeinsame Auswahlregel in app.css – weiße Fläche, Rand in der Farbe des Ergebnisses.
    assert (".erg-knopf.nein, .bew-wahl button[data-erg=mangelhaft] { --auswahl-farbe: var(--status-gesperrt-text); --auswahl-schrift: var(--status-gesperrt-text); }"
            in css)
    for alt in ("background: var(--rot); border-color: var(--rot); color: var(--weiss)", ".erg-knopf.nein.sel { background: var(--rot);"):
        assert alt not in css, alt
    # F25
    assert "function vorKoepfeSetzen() {" in js and 'ziel.innerHTML = teilnehmerHtml(lg); vorKoepfeSetzen();' in js
    assert ".tn-matrix.waagerecht .tn-vor-titel {" in css
    # Seit dem UI/UX-Audit (DS-04) das Zeichen „in-arbeit“ aus dem gemeinsamen Satz statt der CSS-Form.
    assert 'in_arbeit: { sym: S.symbol("in-arbeit"), form: "form-arbeit", txt: "in Arbeit" },' in js
    assert '`<span class="anhang">${plural(z.medien_anzahl, "Anhang", "Anhänge")}</span>`' in js
    # F22/F23/F24
    assert ">Öffnen</a>" not in js
    assert ".pruef table.list td .titel { font-weight: 700; font-size: var(--fs-betont); overflow-wrap: anywhere; }" in css
    assert "underline dotted" not in css and "text-decoration: underline; text-underline-offset: 3px; }" in css
    # Seit Phase 6 (Neubewertung 07.12.2026, F32) ausgeschrieben wie in den Karten: „zurückgenommen“ mit weicher Trennstelle.
    assert """const stempelKurzHtml = (st) => `${st.erfuellt ? "" : '<span class="vk-wort">zurück&shy;genommen</span>'}${esc(stempelKurz(st))}`;""" in js
    assert ".vk-stempel.nein { color: var(--grau); }" in css and ".vk-stempel.nein { color: var(--rot); }" not in css
    # Initialen
    assert "width: max(28px, 1.75rem); height: max(28px, 1.75rem);" in css
    assert ".pruef:not(.druck) .tn-block-kopf .tn-bild.gross { width: 140px; height: 140px; font-size: min(3rem, 56px); }" in css
    print("Statisch bestanden.")


def jpeg():
    buf = io.BytesIO()
    Image.new("RGB", (200, 200), (30, 120, 200)).save(buf, "JPEG")
    buf.seek(0)
    return buf


def lehrgang(u, c, titel, status, n_tn=3, n_leistungen=5, bewerten=True, n_vor=3):
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": titel, "status": status, "ausbilder": [
        {"user_id": u.ids["redakteur"], "funktion": "Leitung", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    tids = []
    for i in range(n_tn):
        r = c.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"vorname": "Platzhalter", "name": f"Person {i + 1}",
                                                                         "gliederung": "OG Musterstadt"})
        assert r.status_code == 201, r.get_json()
        tids.append(r.json["teilnehmer"]["id"])
    vids = [c.post(f"/api/pruefungen/lehrgaenge/{lid}/voraussetzungen", json={"bezeichnung": f"Platzhalter-Voraussetzung {k}"}).json["voraussetzung"]["id"]
            for k in range(1, n_vor + 1)]
    # Person 1: Voraussetzung 1 erfüllt, Voraussetzung 2 gesetzt und zurückgenommen; die übrigen offen.
    assert c.put(f"/api/pruefungen/teilnehmer/{tids[0]}/voraussetzungen/{vids[0]}", json={"erfuellt": True}).status_code == 200
    assert c.put(f"/api/pruefungen/teilnehmer/{tids[0]}/voraussetzungen/{vids[1]}", json={"erfuellt": True}).status_code == 200
    assert c.put(f"/api/pruefungen/teilnehmer/{tids[0]}/voraussetzungen/{vids[1]}", json={"erfuellt": False}).status_code == 200
    lls = [c.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": f"Platzhalter-Leistung {k}"}).json["leistung"]["id"]
           for k in range(1, n_leistungen + 1)]
    kids = [c.post(f"/api/pruefungen/leistungen/{lls[0]}/kriterien", json={"bezeichnung": f"Platzhalter-Kriterium {k}"}).json["kriterium"]["id"]
            for k in "AB"]
    # Leistung 5 hat Kriterien und noch keinen Versuch (neue Bewertung im Dialog).
    for k in "AB":
        assert c.post(f"/api/pruefungen/leistungen/{lls[4]}/kriterien", json={"bezeichnung": f"Platzhalter-Kriterium {k}"}).status_code == 201
    if bewerten:
        r = c.post(f"/api/pruefungen/teilnehmer/{tids[0]}/leistungen/{lls[0]}/versuche",
                   json={"ergebnis": "mangelhaft", "kommentar": "Platzhalter", "kriterien": {str(kids[0]): True, str(kids[1]): False}})
        assert r.status_code == 201, r.get_json()
        vid = r.json["versuch"]["id"]
        r = c.post(f"/api/pruefungen/versuche/{vid}/medien", data={"files": (jpeg(), "platzhalter.jpg")}, headers=H,
                   content_type="multipart/form-data")
        assert r.status_code in (200, 201), r.get_json()
        for tid in tids[1:]:
            for lll in lls[:3]:
                assert c.post(f"/api/pruefungen/teilnehmer/{tid}/leistungen/{lll}/versuche",
                              json={"ergebnis": "bestanden", "zeit_sekunden": 75}).status_code == 201
        # in Arbeit: nur ein Kommentar
        assert c.post(f"/api/pruefungen/teilnehmer/{tids[1]}/leistungen/{lls[3]}/versuche", json={"kommentar": "Platzhalter"}).status_code == 201
    return lid, tids, vids, lls


def daten(u):
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    # Acht Personen im laufenden Lehrgang: Erst eine Matrix, die länger ist als das Fenster, lässt die Seite bis zu den
    # Reitern rollen (F13) – mit drei Zeilen steht ohnehin alles im Bild.
    laufend = lehrgang(u, c, "Platzhalter laufend", "laufend", n_tn=8)
    # Zwölf Voraussetzungen: zu viele für waagerechte Köpfe (F25).
    geplant = lehrgang(u, c, "Platzhalter geplant", "geplant", bewerten=False, n_vor=12)
    fertig = lehrgang(u, c, "Platzhalter abgeschlossen", "abgeschlossen")
    return laufend, geplant, fertig


def angebot_weg(s):
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
        s.warte("!document.querySelector('.einfuehrung-angebot')", 5)


def ansicht(s, a):
    s.js(f"document.querySelector('[data-act=bew-ansicht][data-a={a}]').click(); true")
    assert s.warte(f"!!document.querySelector('#bew-ansicht-{a}[aria-selected=true]') && !!document.querySelector('#bew-inhalt')", 5), a


def neu_laden(s, ausdruck):
    """Die Seite neu laden (dieselbe Adresse mit Anker wäre nur ein Sprung im Dokument) und auf den Ausdruck warten."""
    s.b.rufen("Page.reload")
    s.b.warten(0.5)
    assert s.warte(ausdruck, 10), ausdruck


def uebersprungen():
    from einfuehrung_browser import uebersprungen as u
    if u():
        print("übersprungen – kein Chromium")
        return True
    return False


# Emoji und Bildzeichen in sichtbarem Text, Namen und title der Seite und offener Dialoge – ohne das Schloss 🔒
# eingefrorener Personen (Zustandsbild mit Namen, nicht Teil von F10) und ohne ✓ ✗ ✕ (Bedienzeichen der App).
EMOJI = r"""(() => { const re = /[\u{1F300}-\u{1F511}\u{1F513}-\u{1FAFF}☀-⛿✀-✒✔✖✘-➿⬛-⬜]/u;
  const funde = [];
  for (const wurzel of document.querySelectorAll('#pruef, dialog[open]')) {
    const w = document.createTreeWalker(wurzel, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) if (re.test(n.textContent)) funde.push(n.textContent.trim().slice(0, 40));
    for (const el of wurzel.querySelectorAll('[aria-label], [title]')) for (const a of ['aria-label', 'title']) { const v = el.getAttribute(a); if (v && re.test(v)) funde.push(a + ': ' + v.slice(0, 40)); }
  }
  return JSON.stringify(funde); })()"""


def test_liste_und_teilnehmende(u, laufend, geplant, fertig):
    if uebersprungen():
        return
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/riegenkarten", warten=0.5)
        angebot_weg(s)
        assert s.warte("document.querySelectorAll('#lg-tabelle tbody tr').length >= 3", 10)
        zeilen = json.loads(s.js("""JSON.stringify([...document.querySelectorAll('#lg-tabelle tbody tr')].map((tr) => {
          const a = tr.querySelector('a.titel'), h = tr.querySelector('.lg-hinweis'), st = getComputedStyle(a);
          return { titel: a.textContent, farbe: st.color, linie: st.textDecorationLine,
                   oeffnen: [...tr.querySelectorAll('a, button')].filter((x) => x.textContent.trim() === 'Öffnen').length,
                   hinweis: h ? { text: h.textContent, farbe: getComputedStyle(h).color, fett: +getComputedStyle(h).fontWeight } : null }; }))"""))
        je = {z["titel"]: z for z in zeilen}
        for titel in ("Platzhalter laufend", "Platzhalter geplant", "Platzhalter abgeschlossen"):
            z = je[titel]
            assert z["farbe"] == ANTHRAZIT and z["linie"] == "underline" and z["oeffnen"] == 0, z      # F22
            assert z["hinweis"] and "offenen Voraussetzungen" in z["hinweis"]["text"], z
            if titel.endswith("laufend"):
                assert z["hinweis"]["farbe"] == DUNKELROT and z["hinweis"]["fett"] >= 700, z
            else:
                assert z["hinweis"]["farbe"] == GRAU and z["hinweis"]["fett"] <= 400, z     # F8
        assert "offener Mangel" in je["Platzhalter abgeschlossen"]["hinweis"]["text"]
        # Teilnehmende: Plakette statt Fläche (F9), Plakette nur im laufenden Lehrgang rot (F8), Namen unterstrichen (F23),
        # zurückgenommen mit Wort und grau (F24).
        for (lid, _, _, _), rot in ((laufend, True), (geplant, False), (fertig, False)):
            s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=0.5)
            assert s.warte("!!document.querySelector('.tn-matrix tbody tr')", 10), lid
            t = json.loads(s.js("""JSON.stringify((() => { const rows = [...document.querySelectorAll('.tn-matrix tbody tr')];
              const n = document.querySelector('.tn-matrix .linkbtn'), ns = getComputedStyle(n);
              const z = document.querySelector('.tn-matrix button.vk-stempel.nein');
              return { flaechen: [...new Set(rows.map((r) => getComputedStyle(r.querySelector('td')).backgroundColor))],
                plaketten: rows.map((r) => { const b = r.querySelector('td .badge'); return b ? [b.textContent, getComputedStyle(b).backgroundColor] : null; }),
                name: [ns.textDecorationLine, ns.textDecorationStyle],
                zurueck: z ? { text: z.innerText, farbe: getComputedStyle(z).color, name: z.getAttribute('aria-label'), titel: z.title } : null,
                mangelZahl: (() => { const m = document.querySelector('#reiter-maengel .reiter-zahl'); return m ? getComputedStyle(m).backgroundColor : null; })(),
                kopf: [...document.querySelectorAll('.lg-kopf .fortschritt .maengel')].map((e) => getComputedStyle(e).color) }; })())"""))
            assert t["flaechen"] == ["rgb(255, 255, 255)"], (lid, t)
            offen = [p for p in t["plaketten"] if p and p[0].endswith("offen")]
            assert len(offen) == len(t["plaketten"]) >= 3, (lid, t)
            assert all((p[1] == ROT) == rot for p in offen), (lid, t)
            assert t["name"] == ["underline", "solid"], t
            z = t["zurueck"]
            wort = "".join(z["text"].split("\n")[:-1]).replace("\u00ad", "").replace("-", "") if z else ""
            assert wort == "zurückgenommen" and z["farbe"] == GRAU, z            # F32: ausgeschrieben, über dem Tag
            assert z["name"].startswith("Verlauf: zurückgenommen,") and "zurückgenommen" in z["titel"], z
            assert all(f == (DUNKELROT if rot else GRAU) for f in t["kopf"]) and t["kopf"], (lid, t)
            if t["mangelZahl"]:
                assert (t["mangelZahl"] == ROT) == rot, (lid, t)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Telefon: Karten ohne rosa Fläche, Plakette bleibt.
    s = u.seite("redakteur", 360, 780, True, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{laufend[0]}#teilnehmer", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('.tn-karte')", 10)
        k = json.loads(s.js("""JSON.stringify([...document.querySelectorAll('.tn-karte')].map((k) => [getComputedStyle(k).backgroundColor,
          getComputedStyle(k).borderLeftWidth, (k.querySelector('.tn-kopf .badge') || {}).textContent]))"""))
        assert all(x[0] in ("rgba(0, 0, 0, 0)", "rgb(255, 255, 255)") and x[1] == "1px" and x[2].endswith("offen") for x in k), k
    finally:
        s.schliessen()
    print("Liste und Teilnehmende bestanden.")


REITER = """JSON.stringify((() => { const l = document.querySelector('.c-tabs.reiter'), lr = l.getBoundingClientRect();
  const tabs = [...l.querySelectorAll('[role=tab]')];
  const sel = tabs.filter((t) => t.getAttribute('aria-selected') === 'true');
  const a = sel[0] ? sel[0].getBoundingClientRect() : null;
  return { rolle: l.getAttribute('role'), zeilen: new Set(tabs.map((t) => Math.round(t.getBoundingClientRect().top))).size,
    hoehen: tabs.map((t) => Math.round(t.getBoundingClientRect().height)), rollt: l.scrollWidth > l.clientWidth + 1,
    gewaehlt: sel.map((t) => t.dataset.reiter), panel: document.getElementById('reiter-inhalt').getAttribute('aria-labelledby'),
    imBild: !!a && a.left >= lr.left - 0.5 && a.right <= lr.right + 0.5, rechts: l.classList.contains('rollt-rechts'),
    links: l.classList.contains('rollt-links'), mehr: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })())"""


def test_reiter_telefon(u, laufend):
    if uebersprungen():
        return
    s = u.seite("redakteur", 360, 780, True, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{laufend[0]}#teilnehmer", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('.c-tabs.reiter [aria-selected=true]')", 10)
        z = json.loads(s.js(REITER))
        assert z["rolle"] == "tablist" and z["zeilen"] == 1 and z["rollt"] and min(z["hoehen"]) >= 44, z
        assert z["gewaehlt"] == ["teilnehmer"] and z["imBild"] and z["rechts"] and not z["links"] and z["mehr"] <= 0, z
        for name in ("maengel", "bewertung", "leistungen", "teilnehmer"):
            s.js(f"document.querySelector('[data-reiter={name}]').click(); true")
            assert s.warte(f"document.querySelector('.c-tabs.reiter [aria-selected=true]').dataset.reiter === '{name}'", 5), name
            z = json.loads(s.js(REITER))
            assert z["zeilen"] == 1 and z["gewaehlt"] == [name] and z["panel"] == f"reiter-{name}" and z["imBild"], (name, z)
            if name == "maengel":
                assert z["links"] and not z["rechts"], z
        # Wischen: von Hand ans Ende gerollt, zeigt der Rand links, dass vorne noch etwas steht.
        s.js("(() => { const l = document.querySelector('.c-tabs.reiter'); l.scrollLeft = l.scrollWidth; return true; })()")
        assert s.warte("document.querySelector('.c-tabs.reiter').classList.contains('rollt-links')", 5)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("Reiter am Telefon bestanden.")


MATRIX = """JSON.stringify((() => { const t = document.querySelector('.bew-matrix'), sc = document.querySelector('#bew-inhalt .table-scroll');
  const r = sc.getBoundingClientRect();
  const zellen = [...document.querySelectorAll('.bew-matrix tbody tr:first-child td + td')];
  const sichtbar = (sel) => [...document.querySelectorAll('.bew-matrix .zelle ' + sel)].some((e) => e.getClientRects().length);
  return { oben: Math.round(t.getBoundingClientRect().top), kopfOffen: document.querySelector('details.lg-kopf').open,
    zeile: !!document.querySelector('details.lg-kopf > summary').getClientRects().length,
    ansicht: document.querySelector('[data-act=bew-ansicht][aria-selected=true]').dataset.a,
    spalten: zellen.length, ganz: zellen.filter((z) => z.getBoundingClientRect().right <= r.right + 0.5).length,
    breite: Math.max(...zellen.map((z) => Math.round(z.getBoundingClientRect().width))),
    sub: sichtbar('.sub'), krit: sichtbar('.krit-stand'), anhang: sichtbar('.anhang'),
    mehr: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })())"""


def test_tablet(u, laufend):
    if uebersprungen():
        return
    lid = laufend[0]
    # Quer (1024 × 768): kompakter Kopf, die Seite rollt zu den Reitern, die Matrix beginnt im oberen Drittel – geöffnet
    # über die Adresse und über den Reiter.
    s = u.seite("redakteur", 1024, 768, True, angebot=False)
    try:
        for weg in ("adresse", "reiter"):
            if weg == "reiter":
                s.oeffnen("/riegenkarten", warten=0.5)
            s.oeffnen(f"/riegenkarten/{lid}#{'bewertung' if weg == 'adresse' else 'teilnehmer'}", warten=0.5)
            angebot_weg(s)
            if weg == "reiter":
                assert s.warte("!!document.querySelector('.tn-matrix')", 10)
                assert s.js("window.scrollY") == 0
                s.js("document.querySelector('[data-reiter=bewertung]').click(); true")
            assert s.warte("!!document.querySelector('.bew-matrix') && window.scrollY > 0", 10), weg
            m = json.loads(s.js(MATRIX))
            assert m["ansicht"] == "matrix" and not m["kopfOffen"] and m["zeile"], (weg, m)
            assert 0 < m["oben"] <= 768 / 3, (weg, m)
            # Seit Phase 6 (F2) dichte Zellen, sobald die fünf Spalten in voller Form nicht passen (hier 5 × rund 270 px in
            # 984 px) – vorher volle Zellen, von denen zwei ganz im Bild standen.
            assert m["spalten"] == 5 and m["ganz"] == 5 and not m["sub"] and not m["krit"] and not m["anhang"] and m["mehr"] <= 0, m
            # Hochrollen zeigt Titel und Angaben wieder.
            s.js("window.scrollTo(0, 0); true")
            assert s.warte("document.querySelector('#pruef h1').getBoundingClientRect().top > 0", 5)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Hochkant (768 × 1024): Vorgabe Matrix mit dichten Zellen – alle fünf Leistungsspalten ganz im Bild.
    s = u.seite("redakteur", 768, 1024, True, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
        angebot_weg(s)
        s.js("localStorage.clear(); true")
        neu_laden(s, "!!document.querySelector('.bew-matrix')")
        m = json.loads(s.js(MATRIX))
        assert m["ansicht"] == "matrix" and m["kopfOffen"], m           # 1024 px hoch: Kopf offen, keine Vorgabeänderung
        assert m["spalten"] == 5 and m["ganz"] == 5 and m["breite"] <= 120, m
        assert not m["sub"] and not m["krit"] and not m["anhang"] and m["mehr"] <= 0, m
        # Eine selbst gewählte Ansicht hat Vorrang.
        ansicht(s, "leistung")
        neu_laden(s, "!!document.querySelector('#bew-ansicht-leistung[aria-selected=true]')")
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Rechner (1280 × 900): kein kompakter Kopf, nichts rollt von selbst.
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('.bew-matrix')", 10)
        m = json.loads(s.js(MATRIX))
        assert m["kopfOffen"] and not m["zeile"] and s.js("window.scrollY") == 0, m
    finally:
        s.schliessen()
    print("Tablet quer und hochkant bestanden.")


def test_zeichen(u, laufend):
    if uebersprungen():
        return
    lid, tids, _, lls = laufend
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('#bew-inhalt')", 10)
        for a in ("matrix", "leistung", "tn"):
            ansicht(s, a)
            assert json.loads(s.js(EMOJI)) == [], (a, s.js(EMOJI))
        ansicht(s, "matrix")
        z = json.loads(s.js(f"""JSON.stringify({{ anhang: document.querySelector('.zelle[data-tid="{tids[0]}"][data-lid="{lls[0]}"] .anhang').textContent,
          arbeit: (() => {{ const f = document.querySelector('.zelle[data-tid="{tids[1]}"][data-lid="{lls[3]}"] .sym.form-arbeit'); const r = f.getBoundingClientRect();
                         return [f.textContent, Math.round(r.width), Math.round(r.height), !!f.querySelector('svg.sym use[href="#sym-in-arbeit"]')]; }})() }})"""))
        assert z["anhang"] == "1 Anhang" and z["arbeit"][0] == "" and z["arbeit"][1] >= 12 and z["arbeit"][3], z   # gezeichnet: Zeichen „in-arbeit“ (DS-04)
        # Bewertungsdialog einer offenen Zelle: Kriterien als Kästchen mit ✓/✗ und Wort.
        s.js(f"document.querySelector('.zelle[data-tid=\"{tids[0]}\"][data-lid=\"{lls[1]}\"]').click(); true")
        assert s.warte("!!document.querySelector('#bw-wahl')", 10)
        assert json.loads(s.js(EMOJI)) == [], s.js(EMOJI)
        # Versuch mit Kriterien (Person 1, Leistung 1): in der Leseansicht ✓/✗ statt ✅/❌.
        s.taste()
        assert s.warte("!document.querySelector('dialog[open]')", 5)
        s.js(f"document.querySelector('.zelle[data-tid=\"{tids[0]}\"][data-lid=\"{lls[0]}\"]').click(); true")
        assert s.warte("!!document.querySelector('dialog[open] .kriterien-ergebnis li')", 10)
        li = json.loads(s.js("JSON.stringify([...document.querySelectorAll('dialog[open] .kriterien-ergebnis li')].map((l) => l.textContent))"))
        assert li == ["✓ Platzhalter-Kriterium A: erfüllt", "✗ Platzhalter-Kriterium B: nicht erfüllt"], li
        assert json.loads(s.js(EMOJI)) == [], s.js(EMOJI)
        s.taste()
        assert s.warte("!document.querySelector('dialog[open]')", 5)
        # Neue Bewertung für Person 3, Leistung 5 (mit Kriterien): durchschalten.
        s.js(f"document.querySelector('.zelle[data-tid=\"{tids[2]}\"][data-lid=\"{lls[4]}\"]').click(); true")
        assert s.warte("!!document.querySelector('#bw-kriterien .krit-zeile')", 10)
        stand = """JSON.stringify([...document.querySelectorAll('#bw-kriterien .krit-zeile')].map((b) => ({ stand: b.dataset.stand,
          sym: b.querySelector('.krit-sym').textContent, wort: b.querySelector('.krit-wort').textContent, name: b.getAttribute('aria-label'),
          rand: getComputedStyle(b.querySelector('.krit-sym')).borderTopWidth, flaeche: getComputedStyle(b.querySelector('.krit-sym')).backgroundColor })))"""
        k = json.loads(s.js(stand))
        assert [x["sym"] for x in k] == ["", ""] and [x["wort"] for x in k] == ["", ""] and k[0]["rand"] == "2px", k
        s.js("document.querySelectorAll('#bw-kriterien .krit-zeile')[0].click(); true")
        s.js("(() => { const b = document.querySelectorAll('#bw-kriterien .krit-zeile')[1]; b.click(); b.click(); return true; })()")
        assert s.warte("document.querySelectorAll('#bw-kriterien .krit-zeile')[1].dataset.stand === 'nein'", 5)
        k = json.loads(s.js(stand))
        assert (k[0]["sym"], k[0]["wort"], k[0]["name"]) == ("✓", "erfüllt", "Platzhalter-Kriterium A: erfüllt"), k
        assert k[0]["flaeche"] != "rgb(255, 255, 255)" and k[1]["flaeche"] == "rgb(255, 255, 255)", k
        assert (k[1]["sym"], k[1]["wort"], k[1]["name"]) == ("✗", "nicht erfüllt", "Platzhalter-Kriterium B: nicht erfüllt"), k
        assert json.loads(s.js(EMOJI)) == [], s.js(EMOJI)
        assert s.warte("/Gespeichert/.test(document.getElementById('bw-stand').textContent)", 10)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("Zeichen bestanden.")


UEBERLAUF = """JSON.stringify((() => { const W = document.documentElement.clientWidth, zu = [];
  for (const el of document.querySelectorAll('#pruef *')) {
    if (!el.getClientRects().length || el.closest('.table-scroll, .c-tabs.reiter')) continue;
    const r = el.getBoundingClientRect();
    if (r.right > W + 0.5) zu.push(`${el.tagName}.${el.className} +${Math.round(r.right - W)}`);
  }
  return { mehr: document.documentElement.scrollWidth - W, zu: zu.slice(0, 5) }; })())"""
INITIALEN = """JSON.stringify([...document.querySelectorAll('#pruef .tn-bild:not(.mit)')].filter((b) => b.getClientRects().length).map((b) => {
  const r = b.getBoundingClientRect(), rg = document.createRange(); rg.selectNodeContents(b); const t = rg.getBoundingClientRect();
  return { gross: b.classList.contains('gross'), breite: Math.round(r.width), hoehe: Math.round(r.height), drin: t.left >= r.left - 0.5 && t.right <= r.right + 0.5
    && t.top >= r.top - 0.5 && t.bottom <= r.bottom + 0.5, text: b.textContent }; }))"""


def test_initialen_und_text_200(u, laufend):
    if uebersprungen():
        return
    lid = laufend[0]
    for schrift in (16, 32):
        s = u.seite("redakteur", 390, 844, True, angebot=False)
        try:
            s.b.rufen("Page.setFontSizes", fontSizes={"standard": schrift, "fixed": schrift})
            gesehen = 0
            s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=0.5)
            angebot_weg(s)
            # Der Seitenfuß ist app-weit (bei 32 px 1 px zu breit, Plan Phase 5b) – nicht Teil dieses Pakets.
            s.js("(() => { const st = document.createElement('style'); st.textContent = '.seitenfuss { display: none !important; }'; document.head.append(st); return true; })()")
            for teil, ansichten in (("teilnehmer", [None]), ("bewertung", ["matrix", "leistung", "tn"]), ("maengel", [None])):
                s.js(f"document.querySelector('[data-reiter={teil}]').click(); true")
                assert s.warte(f"!!document.querySelector('#reiter-{teil}[aria-selected=true]') && !!document.querySelector('#reiter-inhalt .abschnittskopf')", 10), teil
                for a in ansichten:
                    if a:
                        ansicht(s, a)
                    if teil == "maengel":
                        assert s.warte("!!document.querySelector('.tn-gruppe .tn-bild')", 10)
                    for b in json.loads(s.js(INITIALEN)):
                        gesehen += 1
                        assert b["drin"], (schrift, teil, a, b)
                        # Der kleine Kreis wächst mit; der große unter „je Teilnehmende“ (ein Foto) bleibt 140 px am Telefon.
                        groesse = 140 if b["gross"] else (28 if schrift == 16 else 56)
                        assert b["breite"] == b["hoehe"] == groesse, (schrift, teil, a, b)
                    m = json.loads(s.js(UEBERLAUF))
                    assert m["mehr"] <= 0 and not m["zu"], (schrift, teil, a, m)
            assert gesehen >= 6, gesehen
        finally:
            s.schliessen()
    print("Initialen und Text 200 % bestanden.")


KOEPFE = """JSON.stringify((() => { const t = document.querySelector('.tn-matrix'), sc = t.closest('.table-scroll');
  const k = t.querySelector('thead th + th .tn-vor-titel');
  return { waagerecht: t.classList.contains('waagerecht'), modus: getComputedStyle(k).writingMode,
           rollt: sc.scrollWidth > sc.clientWidth + 1, kopf: Math.round(t.querySelector('thead tr').getBoundingClientRect().height) }; })())"""
AUSWAHL = """(sel) => JSON.stringify([...document.querySelectorAll(sel)].map((b) => { const c = getComputedStyle(b);
  return { an: b.classList.contains('sel'), gedrueckt: b.getAttribute('aria-pressed'), zeichen: b.querySelector('.sym').textContent,
           flaeche: c.backgroundColor, farbe: c.color, fett: +c.fontWeight, schatten: c.boxShadow }; }))"""


def test_f25_und_auswahl(u, laufend, geplant):
    if uebersprungen():
        return
    from test_plan_p5b_riegen import KONTRAST
    lid, tids, _, lls = laufend
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        # F25: drei Voraussetzungen bei 1280 px waagerecht, ohne Rollen; ein schmales Fenster dreht sie (Messung bei resize).
        s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=0.5)
        angebot_weg(s)
        assert s.warte("!!document.querySelector('.tn-matrix')", 10)
        k = json.loads(s.js(KOEPFE))
        assert k["waagerecht"] and k["modus"] == "horizontal-tb" and not k["rollt"] and k["kopf"] < 100, k
        s.b.rufen("Emulation.setDeviceMetricsOverride", width=600, height=900, deviceScaleFactor=1, mobile=False)
        assert s.warte("!document.querySelector('.tn-matrix').classList.contains('waagerecht') || !document.querySelector('.tn-desktop').clientWidth", 5)
        s.b.rufen("Emulation.setDeviceMetricsOverride", width=1280, height=900, deviceScaleFactor=1, mobile=False)
        assert s.warte("document.querySelector('.tn-matrix').classList.contains('waagerecht')", 5)
        # Zwölf Voraussetzungen: senkrecht.
        s.oeffnen(f"/riegenkarten/{geplant[0]}#teilnehmer", warten=0.5)
        assert s.warte("!!document.querySelector('.tn-matrix')", 10)
        k = json.loads(s.js(KOEPFE))
        assert not k["waagerecht"] and k["modus"] == "vertical-rl", k
        # Lehrgangsergebnis: Person 7 bestanden, Person 8 nicht bestanden – gesetzt hell mit kräftigem Rand, Kontrast ≥ 4,5.
        c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
        for tid, erg in ((tids[6], "bestanden"), (tids[7], "nicht_bestanden")):
            assert c.put(f"/api/pruefungen/teilnehmer/{tid}/ergebnis", json={"ergebnis": erg}).status_code == 200
        s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
        assert s.warte("!!document.querySelector('#bew-inhalt')", 10)
        ansicht(s, "tn")
        for tid, gesetzt in ((tids[6], "ja"), (tids[7], "nein"), (tids[0], None)):
            s.waehlen("#bew-sel-tn", str(tid))
            assert s.warte(f"!!document.querySelector('.erg-knopf[data-tid=\"{tid}\"]')", 5), tid
            assert s.js(f"({KONTRAST})('.erg-knopf, .erg-knopf *')") >= 4.5, tid
            for b, kl in zip(json.loads(s.js(f"({AUSWAHL})('.erg-knopf')")), ("ja", "nein")):
                assert b["zeichen"] == ("✓" if kl == "ja" else "✗") and b["an"] == (kl == gesetzt), (tid, b)
                assert b["flaeche"] not in (ROT, "rgb(46, 125, 50)") and b["farbe"] != "rgb(255, 255, 255)", (tid, b)
                assert (b["fett"] >= 700 and "inset" in b["schatten"]) if b["an"] else (b["fett"] <= 400 and b["flaeche"] == "rgb(255, 255, 255)"), (tid, b)
        # Bewertungswahl im Dialog: Versuch 1 von Person 1 (mangelhaft) bearbeiten.
        s.js("document.querySelector('[data-act=bew-ansicht][data-a=matrix]').click(); true")
        assert s.warte(f"!!document.querySelector('.zelle[data-tid=\"{tids[0]}\"][data-lid=\"{lls[0]}\"]')", 5)
        s.js(f"document.querySelector('.zelle[data-tid=\"{tids[0]}\"][data-lid=\"{lls[0]}\"]').click(); true")
        assert s.warte("!!document.querySelector('dialog[open] [data-v-edit]')", 10)
        s.js("document.querySelector('dialog[open] [data-v-edit]').click(); true")
        assert s.warte("!!document.querySelector('#bw-wahl button.sel')", 10)
        w = json.loads(s.js(f"({AUSWAHL})('#bw-wahl button')"))
        assert [x["zeichen"] for x in w] == ["✓", "✗"] and [x["an"] for x in w] == [False, True], w
        assert w[1]["flaeche"] != ROT and w[1]["farbe"] != "rgb(255, 255, 255)" and w[1]["fett"] >= 700 and "inset" in w[1]["schatten"], w
        assert w[0]["fett"] <= 400 and w[0]["flaeche"] == "rgb(255, 255, 255)", w
        assert s.js(f"({KONTRAST})('#bw-wahl button, #bw-wahl button *')") >= 4.5
        assert json.loads(s.js(EMOJI)) == [], s.js(EMOJI)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("F25 und Auswahlzustand bestanden.")


if __name__ == "__main__":
    test_statisch()
    from einfuehrung_browser import Umgebung
    with Umgebung() as u:
        laufend, geplant, fertig = daten(u)
        test_liste_und_teilnehmende(u, laufend, geplant, fertig)
        test_reiter_telefon(u, laufend)
        test_tablet(u, laufend)
        test_zeichen(u, laufend)
        test_initialen_und_text_200(u, laufend)
        test_f25_und_auswahl(u, laufend, geplant)
