"""Phase 6, zweite Folgerunde (Freigabe des Nutzers vom 08.12.2026):  python tests/test_plan_p6_folge2.py  oder
pytest tests/test_plan_p6_folge2.py

1. Weitere Pflichtfelder mit „(Pflicht)“ – die fünf aus der ersten Folgerunde (Album, Einwurf, „Konto anlegen“,
   Prüfformular-Editor, „Neue Version“) und die beim gründlichen Suchen gefundenen (Felder, die der Server als Pflicht
   prüft). Jedes Feld mit `required` trägt „(Pflicht)“ – außer in den Formularen der Anmeldung, in denen jedes Feld
   Pflicht ist und das eine freiwillige „(optional)“ heißt.
2. „angemeldete Nutzer“ neutral: Anmeldeseite und Profil; „Nutzer“ steht in keinem sichtbaren Text der Vorlagen mehr.
3. Seitenkopf des Editors: Lange Speicherstände brechen ab 641 px um, statt die Knöpfe über die Kopfzeile zu schieben –
   im Browser alle langen Stände bei 1024/1280/1440/1920 px mit der Maus und 1024/1180 px am Finger: kein Knopf rechts
   über der Kopfzeile, Stand ganz zu sehen (nicht abgeschnitten), Knopfreihe in einer Zeile.
4. Tablet quer (1180 × 820, Finger): (a) Seitenbaum der Strömipedia ab 1024 px mit 44 px hohen Zeilen, Klappzeichen und
   „⋯“; in der Schublade am Telefon (360 × 780) weiter 36 px, mit der Maus unverändert niedrig; (b) Leitstelle ohne waagerechten Bildlauf – beim eigenen Konto „Mehr“ statt „Reset-Mail“,
   „Bearbeiten“ und „Mehr“ stehen in ihrer Spalte.
5. Menüs über der Leiste der Einführung: Steht unten das Angebot oder die Sprechblase einer Übung als Leiste, endet ein
   langes Menü („⋯“ der Suchzeile, 14 Einträge für die Verwaltung) über ihr und rollt in sich; jeder Eintrag ist zu
   tippen, die Leiste bleibt sichtbar und liegt nicht unter dem Menü – bei 360 × 780 und 390 × 844, mit Angebot und mit
   laufender Übung; dazu der ganze Teil „Verwaltung“ der Übung bei 360 × 780.

Alles Platzhalter. Ohne Chromium wird der Browserteil übersprungen (rc 0)."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


# --- 1. „(Pflicht)“ ------------------------------------------------------------------------------------------------------

PFLICHT = {
    "app/static/js/map.js": ('<label for="al-title">Titel (Pflicht)</label>', '<label for="ew-title">Titel (Pflicht)</label>'),
    "app/static/js/admin.js": ('<label for="u-email">E-Mail-Adresse (Pflicht)</label>',),
    "app/static/js/pruefungen.js": ('<label for="lk-url">Adresse (Pflicht)</label>',),
    "app/material/static/freigaben.js": ('<label for="mf-person">Person (Pflicht)</label>',),
    "app/templates/profil.html": ('<label for="name">Name (Pflicht)</label>',),
    "app/material/static/material.js": (
        '<label for="fp-titel">Titel (Pflicht)</label>', '<label for="nv-titel">Titel (Pflicht)</label>',
        '<label for="rd-titel">Titel (Pflicht)</label>', '<label for="od-name">Name (Pflicht)</label>',
        '<label for="kd-name">Name (Pflicht)</label>', '<label for="pd-her">Hersteller (Pflicht)</label>',
        '<label for="pd-mod">Modell (Pflicht)</label>', '<label for="bt-${i}-bez">Bezeichnung (Pflicht)</label>',
        '<label for="fa-kat">Kategorie (Pool, Pflicht)</label>', '<label for="fa-titel">Titel (Pflicht)</label>',
        '<label for="me-her">Hersteller (Pflicht)</label>', '<label for="me-mod">Modell (Pflicht)</label>',
        '<label for="rr-titel">Titel (Pflicht)</label>'),
}


def test_pflicht_beschriftungen():
    for datei, zeilen in PFLICHT.items():
        text = lies(datei)
        for zeile in zeilen:
            assert zeile in text, (datei, zeile)


def test_required_hat_kennzeichen():
    """Jedes Feld mit `required` (mit Kennung und <label for>) heißt „… (Pflicht)“ – außer auf der Anmeldeseite und bei
    den Passwörtern im Profil: Dort ist jedes Feld Pflicht, das eine freiwillige heißt „(optional)“."""
    ausnahmen = {"app/templates/login.html", "app/templates/profil.html"}
    fehlt = []
    for wurzel, _, dateien in os.walk(os.path.join(WURZEL, "app")):
        if "vendor" in wurzel:
            continue
        for name in dateien:
            if not name.endswith((".js", ".html")):
                continue
            rel = os.path.relpath(os.path.join(wurzel, name), WURZEL)
            if rel in ausnahmen:
                continue
            text = lies(rel)
            for m in re.finditer(r"<(?:input|select|textarea)\b[^>]*?(?<![-\w])required\b[^>]*>", text, re.S):
                kennung = re.search(r'\bid="([^"]+)"', m.group(0))
                if not kennung:
                    continue
                label = re.search(r'<label[^>]*for="%s"[^>]*>(.*?)</label>' % re.escape(kennung.group(1)), text, re.S)
                if label and not re.search(r"\(Pflicht|Pflicht\)", label.group(1)):
                    fehlt.append(f"{rel}: {kennung.group(1)} – {label.group(1)[:60]}")
    assert not fehlt, fehlt
    # Die Anmeldeformulare: Das einzige freiwillige Feld ist als solches gekennzeichnet.
    assert '<label for="reason">Begründung <span class="muted">(optional)</span></label>' in lies("app/templates/login.html")


# --- 2. „angemeldete Nutzer“ ------------------------------------------------------------------------------------------

def test_angemeldete_neutral():
    assert '<p class="small">Die Inhalte sind nur nach der Anmeldung sichtbar.</p>' in lies("app/templates/login.html")
    assert ("Name und Kontaktdaten sind für alle anderen Angemeldeten sichtbar, wenn du als Ansprechpartner eingetragen bist."
            in lies("app/templates/profil.html"))
    # In keiner Vorlage steht „Nutzer“ noch außerhalb eines Jinja-Kommentars.
    vorlagen = os.path.join(WURZEL, "app", "templates")
    for wurzel, _, dateien in os.walk(vorlagen):
        for name in dateien:
            if name.endswith(".html"):
                rel = os.path.relpath(os.path.join(wurzel, name), WURZEL)
                ohne = re.sub(r"\{#.*?#\}", "", lies(rel), flags=re.S)
                assert "Nutzer" not in ohne, rel


# --- 3. Seitenkopf mit langem Speicherstand -------------------------------------------------------------------------

def test_kopf_statisch():
    css = lies("app/static/css/app.css")
    block = css[css.index("@media (min-width: 641px) {\n  .wiki-head.editing-head .btn-row"):]
    block = block[:block.index("\n}")]
    assert ".wiki-head.editing-head .btn-row { flex: 0 1 auto; min-width: 0; flex-wrap: nowrap; }" in block
    assert "white-space: normal;" in block and "flex: 0 1 auto; min-width: 0;" in block


LANGE_STAENDE = ("Nicht gespeichert – keine Berechtigung mehr", "Nicht gespeichert – die Seite wurde zwischenzeitlich geändert",
                 "Nicht gespeichert – der Artikel wäre leer", "Platzhalter Konto Eins bearbeitet jetzt – nicht mehr gespeichert",
                 "Lade Platzhalter-Datei-mit-sehr-langem-Dateinamen-0000.jpg hoch (1/3) …")

KOPF = """JSON.stringify((() => { const h = document.querySelector('.wiki-head'), hr = h.getBoundingClientRect(), st = document.querySelector('#ed-status');
  const kinder = [...h.querySelectorAll('.btn-row > *')].filter((e) => e.getClientRects().length && getComputedStyle(e).display !== 'none');
  const tops = new Set(kinder.filter((e) => e !== st).map((e) => Math.round(e.getBoundingClientRect().top / 10)));
  return { rechts: Math.round(Math.max(...kinder.map((e) => e.getBoundingClientRect().right))), linie: Math.round(hr.right),
    abgeschnitten: st.scrollWidth > st.clientWidth + 1 || st.scrollHeight > st.clientHeight + 1, zeilen: tops.size,
    stand: Math.round(st.getBoundingClientRect().height), kopf: Math.round(hr.height) }; })())"""


def kopf(u, seiten):
    """Je Größe eine eigene Seite: Den Schreibplatz einer Seite hält das Konto nach dem Verlassen noch kurz."""
    for (breite, hoehe, touch), seite in zip(((1024, 768, False), (1280, 800, False), (1440, 900, False),
                                              (1920, 1080, False), (1024, 768, True), (1180, 820, True)), seiten):
        s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelector('#pg-edit')", 15)
            s.js("document.querySelector('#pg-edit').click(); true")
            assert da(s, "document.querySelector('.wiki-head.editing-head #ed-status') && document.querySelector('#editor .ProseMirror')", 20)
            for text in LANGE_STAENDE:
                s.js("(() => { const st = document.querySelector('#ed-status'); st.textContent = %s; st.classList.add('warn'); return true; })()"
                     % json.dumps(text))
                assert da(s, "document.querySelector('#ed-status').textContent === %s" % json.dumps(text), 5)
                m = json.loads(s.js(KOPF))
                wo = (breite, touch, text)
                assert m["rechts"] <= m["linie"], (wo, m)
                assert not m["abgeschnitten"] and m["zeilen"] == 1, (wo, m)
                assert m["stand"] <= 40 and m["kopf"] <= (62 if touch else 48), (wo, m)
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


# --- 4. Tablet quer ----------------------------------------------------------------------------------------------------

def test_tablet_statisch():
    css = lies("app/static/css/app.css")
    # Ab 1024 px am Finger 44 px (ein Block im Finger-Block, nur die Höhen); die Schublade behält 36 px.
    block = css[css.index("  @media (min-width: 1024px) {\n    .tree .row, .tree > ul a { min-height: 44px; }"):]
    block = block[:block.index("\n  }\n")]
    assert ".tree .tg, .tree .row-add, .tree .row-menu { height: 44px; }" in block
    assert css.rindex("@media (pointer: coarse) {", 0, css.index(block)) > css.rindex("\n}\n", 0, css.index(block))
    for regel in (".tree .tg { width: 44px; height: 36px;", ".tree .row-add, .tree .row-menu { width: 44px; height: 36px;",
                  ".tree .row { min-height: 36px; }", ".tree > ul a { min-height: 36px;"):
        assert css.count(regel) == 1 and css.index(regel) < css.index(block), regel
    admin = lies("app/static/js/admin.js")
    assert 'S.menue({ art: "zeilenmenue", alsMenue: true, eintraege: [{ text: "Reset-Mail senden", attrs: \'data-act="reset"\' },' in admin
    assert "kurz" not in lies("app/static/js/common.js")[lies("app/static/js/common.js").index("function menue(opt) {"):][:1500]
    assert "#users .col-aktionen { width: 18%; }" in css
    assert "main.leitstelle #users td.tabelle-aktionen { padding-right: 0; }" in css
    # Die Spalten der Tabelle ergeben mit den Aktionen 100 %.
    cols = re.search(r"<colgroup>(.*?)</colgroup>", lies("app/templates/admin.html")).group(1)
    assert abs(sum(float(x) for x in re.findall(r"width:([\d.]+)%", cols)) + 18 - 100) < 0.01, cols


BAUM = """JSON.stringify([...document.querySelectorAll('#wiki-side .tree .row')].filter((r) => r.getClientRects().length).map((r) => {
  const a = r.querySelector(':scope > a'), tg = r.querySelector(':scope > .tg'), h = (e) => e && e.getClientRects().length ? Math.round(e.getBoundingClientRect().height) : null;
  return { zeile: h(r), titel: h(a), klapp: h(tg) }; }))"""


def baum(u, seite):
    # Telefon: in der Schublade bleibt der Baum kompakt (36 px, Wunsch vom 02.11.2026).
    s = u.seite("redakteur", 360, 780, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.wiki-menu-btn') && document.querySelector('.wiki-menu-btn').getClientRects().length", 15)
        s.js("document.querySelector('.wiki-menu-btn').click(); true")
        assert da(s, "document.querySelector('#wiki-side.open') && document.querySelectorAll('#wiki-side .tree .row').length >= 2", 10)
        s.warte("getComputedStyle(document.querySelector('#wiki-side')).transform === 'none' || document.querySelector('#wiki-side').getBoundingClientRect().left >= 0", 3)
        zeilen = json.loads(s.js(BAUM))
        assert zeilen and all(36 <= z["zeile"] < 44 and (z["klapp"] is None or z["klapp"] == 36) for z in zeilen), zeilen
    finally:
        s.schliessen()
    s = u.seite("redakteur", 1180, 820, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelectorAll('#wiki-side .tree .row').length >= 2", 15)
        zeilen = json.loads(s.js(BAUM))
        assert zeilen and all(z["zeile"] >= 44 and z["titel"] >= 44 and (z["klapp"] is None or z["klapp"] >= 44) for z in zeilen), zeilen
        # Tipp auf die Mitte einer Zeile trifft ihren Titel.
        assert s.js("""(() => { const a = document.querySelector('#wiki-side .tree .row > a'), r = a.getBoundingClientRect();
          return document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2).closest('a') === a; })()""")
        assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Mit der Maus bleiben die Zeilen niedrig (unter 44 px).
    s = u.seite("redakteur", 1280, 800, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelectorAll('#wiki-side .tree .row').length >= 2", 15)
        zeilen = json.loads(s.js(BAUM))
        assert zeilen and all(z["zeile"] < 44 for z in zeilen), zeilen
    finally:
        s.schliessen()


LEITSTELLE = """JSON.stringify((() => { const t = document.querySelector('#users').getBoundingClientRect();
  return { seite: document.documentElement.scrollWidth - document.documentElement.clientWidth, rechts: Math.round(t.right),
    zeilen: [...document.querySelectorAll('#users tbody tr')].map((tr) => { const td = tr.querySelector('td.tabelle-aktionen').getBoundingClientRect();
      const k = [...tr.querySelectorAll('td.tabelle-aktionen .btn-row > *')].map((e) => e.getBoundingClientRect());
      return { texte: [...tr.querySelectorAll('td.tabelle-aktionen .btn-row > *')].map((e) => (e.querySelector('summary') || e).textContent.trim()),
        ueber: Math.round(Math.max(...k.map((r) => r.right)) - td.right), oben: new Set(k.map((r) => Math.round(r.top))).size,
        hoehe: Math.min(...k.map((r) => Math.round(r.height))) }; }) }; })())"""


def leitstelle(u):
    for breite, hoehe, touch in ((1180, 820, True), (1280, 800, False), (1024, 768, True)):
        s = u.seite_admin(breite, hoehe, touch)
        try:
            s.oeffnen("/leitstelle", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelectorAll('#users tbody tr td.tabelle-aktionen').length >= 3", 15)
            m = json.loads(s.js(LEITSTELLE))
            assert m["seite"] <= 0, (breite, m)
            for z in m["zeilen"]:
                assert z["texte"] == ["Bearbeiten", "Mehr"] and z["ueber"] <= 0 and z["oben"] == 1, (breite, z)
                assert z["hoehe"] >= (44 if touch else 24), (breite, z)
            # Das Menü der eigenen Zeile hat den einen Eintrag „Reset-Mail senden“.
            eigene = "[...document.querySelectorAll('#users tbody tr')].find((tr) => tr.querySelector('td.mail').textContent.startsWith('admin@'))"
            s.js(f"{eigene}.querySelector('details.zeilenmenue > summary').click(); true")
            assert da(s, f"{eigene}.querySelector('details[open] .zeilenmenue-liste button')", 5)
            assert s.js(f"[...{eigene}.querySelectorAll('details[open] .zeilenmenue-liste button')].map((b) => b.textContent).join('|')") == "Reset-Mail senden"
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


# --- 5. Menüs über der Leiste der Einführung ------------------------------------------------------------------------

def test_menue_statisch():
    co = lies("app/static/js/common.js")
    rahmen = co[co.index("  function menueRahmen(knopf, el) {"):co.index("  function menueAusrichten(m) {")]
    assert 'if (wurzel.classList.contains("fuehrung-leiste")) {' in rahmen
    assert 'unten -= parseFloat(getComputedStyle(wurzel).getPropertyValue("--fuehrung-hoehe")) || 0;' in rahmen
    # Beide Arten von Menüs fragen menueRahmen (schwebend und details.menue).
    assert co.count("menueRahmen(") == 3


MENUE_LEISTE = """JSON.stringify((() => { const m = document.querySelector('.menue-schwebend'), l = document.querySelector('.einfuehrung-angebot.als-leiste, .fuehrung-blase.als-leiste');
  const mr = m.getBoundingClientRect(), lr = l.getBoundingClientRect(), e = [...m.querySelectorAll(':scope > button, :scope > a')];
  const tippbar = (x) => { x.scrollIntoView({ block: 'nearest' }); const r = x.getBoundingClientRect(), t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return !!(t && x.contains(t)); };
  const alle = e.map(tippbar).every(Boolean);
  const z = (x) => parseInt(getComputedStyle(x).zIndex, 10) || 0;
  return { eintraege: e.length, unten: Math.round(mr.bottom), leiste: Math.round(lr.top), alle, seite: Math.round(scrollY),
    leisteSichtbar: getComputedStyle(l).visibility === 'visible' && lr.height > 20, unterMenue: l.classList.contains('unter-menue'),
    leisteOben: z(l) > z(m), text: (l.querySelector('.fuehrung-text, p') || l).textContent.trim().slice(0, 40) }; })())"""


def menue_ueber_leiste(s, mindestens):
    assert da(s, "document.querySelector('#wiki-mehr') && document.querySelector('#wiki-mehr').getClientRects().length", 15)
    s.js("document.querySelector('#wiki-mehr').click(); true")
    assert da(s, "document.querySelector('.menue-schwebend > button')", 5)
    s.warte("document.querySelector('.menue-schwebend').getAnimations().every((a) => a.playState !== 'running')", 2)
    m = json.loads(s.js(MENUE_LEISTE))
    assert m["eintraege"] >= mindestens and m["unten"] <= m["leiste"], m
    assert m["alle"] and m["seite"] == 0, m              # jeder Eintrag zu tippen – das Menü rollt, nicht die Seite
    assert m["leisteSichtbar"] and not m["unterMenue"] and m["text"], m
    s.js("document.querySelector('#wiki-mehr').click(); true")
    s.warte("!document.querySelector('.menue-schwebend')", 3)


def menues(u, seite):
    for breite, hoehe in ((360, 780), (390, 844)):
        # Mit dem Angebot: ein neues Konto der Verwaltung (14 Einträge im „⋯“).
        u.merker_leeren("wikiverwaltung")
        s = u.seite("wikiverwaltung", breite, hoehe, True)  # mit Angebot: geprüft wird das Menü über seiner Leiste
        try:
            s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
            assert da(s, "document.querySelector('.einfuehrung-angebot.als-leiste') && document.documentElement.classList.contains('fuehrung-leiste')", 15)
            menue_ueber_leiste(s, 12)
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()
        # Mit laufender Übung (Teil „Verwaltung“): die Sprechblase steht als Leiste unten.
        s = u.seite("wikiverwaltung", breite, hoehe, True, angebot=False)
        try:
            s.oeffnen(u.adresse("wiki", "verwaltung"))
            if s.warte("document.querySelector('#dev-hinweis')?.open", 1):
                s.klick("#dev-hinweis-ok")
            assert da(s, "S.einfuehrung.zustand().bereit && document.querySelector('.fuehrung-blase.als-leiste')", 20)
            menue_ueber_leiste(s, 8)
        finally:
            s.schliessen()
    befunde = u.durchlauf("wiki", "verwaltung", 360, 780, touch=True)
    assert not befunde, befunde


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def angebot_weg(s):
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
        s.warte("!document.querySelector('#einf-nicht-jetzt') && !document.documentElement.classList.contains('fuehrung-leiste')", 5)


def test_browser():
    from einfuehrung_browser import Seite, Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return

    class Admin(Seite):
        """Die Leitstelle braucht die Plattform-Verwaltung (admin@example.org aus make_app)."""
        def __init__(self, u, breite, hoehe, touch):
            import einfuehrung_browser as eb
            alt = eb.mail, eb.PASSWORT
            eb.mail, eb.PASSWORT = (lambda _r: "admin@example.org"), "geheim123"
            try:
                super().__init__(u, "admin", breite, hoehe, touch)
            finally:
                eb.mail, eb.PASSWORT = alt

    with Umgebung() as u:
        def seite_admin(breite, hoehe, touch=False):
            s = Admin(u, breite, hoehe, touch)
            u.seiten.append(s)
            return s
        u.seite_admin = seite_admin
        c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
        seiten = []
        for n in range(6):
            r = c.post("/api/wiki/pages", json={"title": f"Platzhalter Folgerunde Zwei {n}", "parent_id": None,
                                                "content": f"# Platzhalter Folgerunde Zwei {n}\n\nPlatzhaltertext."})
            assert r.status_code == 201, r.get_json()
            seiten.append(r.json["page"])
        kopf(u, seiten)
        print("Seitenkopf mit langem Speicherstand bestanden.")
        # Eine Unterseite, damit der Baum ein Klappzeichen hat.
        r = c.post("/api/wiki/pages", json={"title": "Platzhalter Unterseite", "parent_id": seiten[0]["id"],
                                            "content": "# Platzhalter Unterseite\n\nPlatzhaltertext."})
        assert r.status_code == 201, r.get_json()
        baum(u, seiten[0])
        print("Seitenbaum am Tablet quer bestanden.")
        leitstelle(u)
        print("Leitstelle am Tablet quer bestanden.")
        menues(u, seiten[1])
        print("Menüs über der Leiste der Einführung bestanden.")


if __name__ == "__main__":
    test_pflicht_beschriftungen()
    test_required_hat_kennzeichen()
    test_angemeldete_neutral()
    test_kopf_statisch()
    test_tablet_statisch()
    test_menue_statisch()
    test_browser()
    print("Alle Prüfungen bestanden.")
