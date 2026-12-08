"""Phase 6 (Neubewertung vom 07.12.2026), Paket „tabellen“:  python tests/test_plan_p6_tabellen.py  oder  pytest tests/test_plan_p6_tabellen.py

C1 = B5   Tastaturfokus: Zehn Bausteine trugen einen eigenen Ring nur in Gelb (1,21 : 1 auf Weiß) – Sortierkopf, „Ja/Nein/
          n. z.“ der Prüfung, Prüfsumme, Klappknopf der Übersicht, Dateiwahl (Materialablage, Strömipedia), Personen- und
          Rollenwahl der Freigaben, Personenwahl im Lehrgang. Jetzt überall der Ring der App (2 px Anthrazit, gelber Hof),
          wo nötig nach innen gelegt. Statisch über ALLE CSS-Dateien: kein outline in Gelb außerhalb dunkler Flächen.
C4        Sortieren per Tastatur: Nach dem Neuzeichnen steht der Fokus wieder auf dem Spaltenkopf (bzw. auf „Sortieren
          nach“ / dem Richtungsknopf), eine Statuszeile sagt, wonach sortiert ist.
F1        Artikeltabellen mit Spalte „Ablage“ (Zu prüfen, Suche, „Als Nächstes zu prüfen“) bei 1280 px: enge Tabelle bis
          1099 px Inhaltsbreite, Bild und Name nebeneinander, „Ablage“ auf die letzten zwei Ebenen gekürzt.
B6        Zahlen in den Statusmarken der Übersicht bleiben beim Überfahren der Zeile lesbar.
C12       Keine leere Kopfzelle mehr in den Tabellen der Materialablage („Aktionen“, „optional“, „Reihenfolge“, „Inhalt“ nur
          zum Vorlesen).
C15       Vorschau „Lebensdauer nach Nutzung“ am Tablet hochkant: Schatten am Rand, solange seitlich Spalten kommen, und
          Tastaturfokus am Rahmen. „Zu prüfen“ mit den Textabständen nach WCAG 1.4.12 ohne waagerechten Bildlauf.
B12       Jahresbericht: Die Bezeichnung jeder Zahl ist Kopfzelle ihrer Zeile.
F17       Statuskacheln (Rechner) und Statusliste (Telefon) in einer Reihenfolge: Dringendes zuerst, Bestand zuletzt.
F29       Leerzustand der Suche mit dem nächsten Schritt.
B13       „Sortieren nach“ bei 360 px zeigt „Inventar-Nr.“ ganz; Namen in der Spalte „Person“ brechen nicht im Wort.
B16       Sätze ohne Kasten vor einer Prüfung und am Produkt höchstens rund 70 Zeichen je Zeile.

1. Statisch: Quelltext und CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung) bei 1280 × 900 und
1920 × 1080 Maus, 673 × 841, 768 × 1024 und 360 × 740 Touch; keine Konsolenfehler, kein waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit
rc 0. Alle Inhalte sind Platzhalter."""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "/api/material"
ANTHRAZIT = "rgb(87, 87, 86)"
PFAD_GANZ = "Übung Gliederung / Platzhalter Lager / Platzhalter Regal"
PFAD_KURZ = "Platzhalter Lager / Platzhalter Regal"
DRINGEND = ["ueberfaellig", "gesperrt", "lebensdauer", "neu", "bald_faellig", "einsatzbereit"]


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


def maus_bloecke(css):
    """Alles, was in @media (hover: hover) and (pointer: fine) steht (einzeilig oder als Block)."""
    out, i = [], 0
    marke = "@media (hover: hover) and (pointer: fine) {"
    while (i := css.find(marke, i)) >= 0:
        tiefe, j = 1, i + len(marke)
        while tiefe and j < len(css):
            tiefe += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        out.append(css[i:j])
        i = j
    return "\n".join(out)


# Gelbes outline ist nur hier erlaubt. DUNKEL: Flächen, auf denen Gelb trägt (Großansicht auf Schwarz). MARKE: kein
# Fokuszeichen, sondern eine Hervorhebung, die zusätzlich zu Fläche, Text oder Rahmen steht – wer hier etwas ergänzt,
# begründet es.
GELB_DUNKEL = (".mat-lightbox .mat-lb-original:focus-visible, .mat-lightbox button:focus-visible",)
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
    mat, frei, pr, app = (lies("app/material/static/material.css"), lies("app/material/static/freigaben.css"),
                          lies("app/static/css/pruefungen.css"), lies("app/static/css/app.css"))
    # Der Ring der App, an den alles anschließt.
    assert ":focus-visible { outline: 2px solid var(--anthrazit); outline-offset: 2px; box-shadow: 0 0 0 5px var(--fokus-hof); }" in app
    # Drei Sonderregeln sind weg (der Ring der App greift), …
    for weg in (".mat-sort:focus-visible", ".mat-summe:focus-visible", "button.mat-ue-klapp:focus-visible"):
        assert weg not in mat, weg
    # … drei legen ihn nach innen, …
    assert ".mat-wahl3 button:focus-visible { outline-offset: -3px; box-shadow: inset 0 0 0 5px var(--fokus-hof); position: relative; }" in mat
    assert '.mat-wahl3 button[aria-checked="true"]:focus-visible { outline-offset: -6px; }' in mat
    assert ".mf-person:focus-visible { outline-offset: -3px; box-shadow: inset 0 0 0 5px var(--fokus-hof); }" in frei
    assert ".ausb-konto:focus-visible { outline-offset: -3px; box-shadow: inset 0 0 0 5px var(--fokus-hof); }" in pr
    # … vier zeichnen ihn an einem Element, das den Fokus nicht selbst hat (Label um ein unsichtbares Feld, Karte um
    # ein Auswahlfeld) oder ihn vom Skript bekommt.
    ring = "outline: 2px solid var(--anthrazit); outline-offset: 2px; box-shadow: 0 0 0 5px var(--fokus-hof); }"
    assert "label:has(> .mat-datei:focus-visible) { " + ring in mat
    assert ".dateiwahl > label:has(> .dateiwahl-feld:focus-visible) { " + ring in app
    assert ".mf-vorlage:has(input:focus-visible) { outline: 2px solid var(--anthrazit); outline-offset: 2px; }" in frei
    assert ".ausb-gewaehlt:focus { outline: 2px solid var(--anthrazit); outline-offset: 1px; box-shadow: 0 0 0 5px var(--fokus-hof); }" in pr


def test_statisch():
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    # C4: Jede Aktion „sortieren“, die neu lädt, gibt ihr Versprechen zurück; der Verteiler und die Auswahl „Sortieren
    # nach“ geben den Fokus danach zurück.
    aktionen = re.findall(r"sortieren: \(b\) => \{[^\n]*\},", js)
    assert len(aktionen) == 5, aktionen
    assert sum("return zeigen" in a for a in aktionen) == 4 and sum("listeZeichnen(); }" in a for a in aktionen) == 1, aktionen
    assert 'if (b.dataset.act === "sortieren") sortFokus(b, lauf);' in js
    assert "if (s && aktionen.sortieren) sortFokus(s, aktionen.sortieren({ dataset: { feld: s.value } }, e));" in js
    assert 'sortStatus.setAttribute("role", "status");' in js and 'sortStatus.className = "nur-vorlesen";' in js
    assert "\u00ad" not in js                        # weiche Trennzeichen im Skript nur als Escape, nie unsichtbar im Quelltext
    # F1: Klasse an Listen mit „Ablage“, Bild und Text nebeneinander, gekürzter Pfad.
    assert '${opts.pfad ? " mat-mit-ablage" : ""}' in js
    assert '${opts.pfad ? `<td data-l="Ablage">${ablageZelle(a.pfad)}</td>` : ""}' in js
    assert '<span class="mat-produkt-bild"><img class="mat-mini" src="${esc(a.vorschau)}" alt="" width="40" height="40" loading="lazy"><span class="mat-produkt-text">' in js
    assert "@container mat-seite (min-width: 821px) and (max-width: 1099px) {\n  table.list.mat-mit-ablage th.mat-schmal-weg, table.list.mat-mit-ablage td.mat-schmal-weg { display: none; }" in css
    assert "  .mat-nebeneinander table.list.mat-mit-ablage th.mat-schmal-weg, .mat-nebeneinander table.list.mat-mit-ablage td.mat-schmal-weg { display: none; }" in css
    assert ".mat-produkt-bild { display: flex; align-items: flex-start; gap: 8px; }" in css
    assert ".mat-pfad-ganz { display: none; }" in css
    # B6: nur mit der Maus; die Marke behält ihre Schrift – seit Phase 1 (08.12.2026) ohne eigene Regel für die
    # überfahrene Zeile (app.css färbt deren Links nicht mehr; festes Weiß machte „neu“/„gesperrt“ unlesbar).
    maus = maus_bloecke(css)
    assert "tr:hover td a.mat-zahl {" not in css and "tr:hover td a.mat-zahl." not in css
    assert ".mat-ue td.mat-ue-zahl a.mat-zahl:hover { text-decoration: underline; }" in maus


def test_statisch_p3():
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    # C12: keine leere Kopfzelle; die Namen stehen nur zum Vorlesen da.
    assert '<th scope="col"></th>' not in js and "<th></th>" not in js
    assert js.count('<th scope="col"><span class="nur-vorlesen">Aktionen</span></th>') == 7
    assert js.count('<th scope="col"><span class="nur-vorlesen">optional</span></th>') == 2        # die Spalte zeigt nur „optional“ (04.11.2026) – so heißt sie auch
    assert js.count('<th scope="col"><span class="nur-vorlesen">Inhalt</span></th>') == 2
    assert js.count('<th scope="col"><span class="nur-vorlesen">Reihenfolge</span></th>') == 1
    # B12: Zeilenkopf im Jahresbericht, sieht aus wie vorher die Zelle.
    assert '<tr><td class="mat-zahl-wert">${esc(String(n))}</td><th scope="row" class="mat-zahl-text">${text}</th></tr>' in js
    assert ".mat-zahlen th.mat-zahl-text { color: var(--anthrazit); font-weight: 400; text-align: left; }" in css
    # F17: eine Liste für Kacheln und Statusliste, der Bestand in beiden zuletzt.
    ue = js[js.index("  async function dashboard() {"):js.index("  /* Erinnerungsmails")]
    assert re.findall(r'\["(\w+)", ', ue[ue.index("const kacheln = ["):ue.index("const mitZahl")]) == ["ueberfaellig", "gesperrt", "lebensdauer", "neu", "bald_faellig", "einsatzbereit"]
    assert ue.index('${mitZahl.map(kachel).join("")}') < ue.index('<div class="mat-kachel gesamt">') < ue.index('<ul class="mat-statuszeilen">${mitZahl.map(')
    # F29: Fettzeile + Satz.
    assert "'<div class=\"leerzustand\"><strong>Kein Artikel in deinem Bereich gefunden.</strong>Prüfe die Nummer – es genügt auch ein Teil der Inventar-, Serien- oder Herstellernummer.</div>'" in js
    # C15: Rahmen der Lebensdauer-Vorschau mit Randhinweis; gemessen wird nach jedem Zeichnen.
    assert '<div class="tabelle-rand mat-ld-rand"><div class="mat-ld-tabelle" data-name="Vorschau je Gliederung">' in js
    assert "kopfMehr(); sortwahlAbgleichen(); platzhalterSuchen(); rollRahmen(); trennpunkte(); pfadOben(); });" in js
    assert ".tabelle-rand.mat-ld-rand { margin: 0; }" in css
    # B13, B16.
    assert "    .mat-kartenkopf:has(> .mat-alle-feld) .mat-sortwahl select { padding-left: 4px; padding-right: 2px; }" in css
    assert "@container mat-seite (min-width: 601px) { table.list.mat-tabelle td .mat-name { overflow-wrap: break-word; } }" in css
    assert "#mat-inhalt :is(.mat-formular, .mat-spalten .section) > p:not([class]) { max-width: var(--zeilenbreite); }" in css
    # F1-Folge: Der Sortierknopf liegt über dem Zusatzkopf der engen Tabelle (24-px-Ziel mit der Maus).
    assert "@media not (pointer: coarse) { .mat-sort { position: relative; } }" in css


# --- 2. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); "
         "document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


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


def enter(s):
    taste(s, "Enter", "Enter", 13, "\r")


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


def aufbauen(u):
    """Katalog mit Standard für „Gurte“ (zwei Ja/Nein-Punkte) und einem Produktbild; „Übung Gliederung“ → „Platzhalter
    Lager“ → „Platzhalter Regal“ mit sechs neuen Gurten (stehen als „neu“ in „Zu prüfen“). Der Prüfer liest und prüft
    dort; der Materialwart verwaltet die Gliederung (Umgebung). Zwei Gurte sind dem Mitglied zugeordnet (Spalte „Person“)."""
    from test_material import formular_neu, freigeben, jpeg, katalog_grund, neuer_artikel
    ids = katalog_grund(u.adm)
    ids["formular"] = formular_neu(u.adm, {"kategorie_id": ids["gurte"]}, "Platzhalter-Formular Gurte",
                                   [{"text": "Platzhalter Band ohne Schäden?", "art": "yesno", "soll": "ja"},
                                    {"text": "Platzhalter Naht ohne Schäden?", "art": "yesno", "soll": "ja"}])
    r = u.adm.post(f"{API}/produkte/{ids['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")},
                   headers={"X-Requested-With": "XMLHttpRequest"}, content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    eltern = gid
    for name in ("Platzhalter Lager", "Platzhalter Regal"):
        r = u.adm.post(f"{API}/ordner", json={"name": name, "kind": "standort", "parent_id": eltern})
        assert r.status_code == 201, r.get_json()
        eltern = r.json["ordner"]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, gid, u.ids["pruefer"], recht)
    artikel = [neuer_artikel(u.adm, ids["gurt"], eltern, serial_no=f"PLATZH-NR-{n:04d}", manufactured_on="2025-01")["id"] for n in range(1, 7)]
    r = u.adm.post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang"})
    assert r.status_code == 201, r.get_json()
    for aid in artikel[4:]:
        r = u.adm.put(f"{API}/artikel/{aid}/zuordnung", json={"user_id": u.ids["mitglied"]})
        assert r.status_code == 200, r.get_json()
    return {"gid": gid, "regal": eltern, "artikel": artikel, **ids,
            "durchgang": u.sql("SELECT id FROM mat_round WHERE title = 'Platzhalter-Durchgang'")[0]["id"]}


def fokusring(u, ids):
    """C1: An jedem der zehn Bausteine steht mit der Tastatur der Ring der App – 2 px Anthrazit (7,2 : 1 auf Weiß), nie
    Gelb. Sortierkopf, Klappknopf und „Ja/Nein/n. z.“ an der echten Seite; die übrigen an Markup wie aus dem Skript
    (Dialoge und Importe bräuchten sonst je einen eigenen Aufbau)."""
    s = u.seite("materialwart", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt thead button.mat-sort')")
        ohne_angebot(s)
        tastatur(s)
        ring(s, "#mat-inhalt thead button.mat-sort[data-feld='inventar']", versatz=2, ort="sortierkopf")
        s.oeffnen("/materialablage", warten=0.5)
        assert da(s, "document.querySelector('#mat-ue button.mat-ue-klapp')")
        ohne_angebot(s)
        tastatur(s)
        ring(s, "#mat-ue button.mat-ue-klapp", versatz=2, ort="klappknopf")
        # Markup wie in material.js und freigaben.js: Prüfsumme, Dateiwahl, Trefferliste der Personenwahl, Rollenkarte.
        s.js("""document.querySelector('#mat-inhalt').insertAdjacentHTML('beforeend', `<div id="p6-probe">
          <button type="button" class="mat-summe"><span class="mat-summe-text">platzhalter</span></button>
          <label class="btn secondary"><input type="file" class="mat-datei">Datei wählen</label>
          <ul class="mf-treffer"><li><button type="button" class="mf-person">Platzhalter Eins</button></li><li><button type="button" class="mf-person" id="p6-person">Platzhalter Zwei</button></li></ul>
          <label class="mf-vorlage"><input type="radio" name="p6" id="p6-rolle"><span><strong>Platzhalter</strong></span></label></div>`); true""")
        ring(s, "#p6-probe .mat-summe", versatz=2, ort="pruefsumme")
        ring(s, "#p6-probe .mat-datei", traeger="label", versatz=2, ort="dateiwahl")
        r = ring(s, "#p6-person", versatz=-3, ort="personenwahl")
        assert "inset" in r["schatten"], r           # Hof innen – die Liste schneidet außen ab
        ring(s, "#p6-rolle", traeger=".mf-vorlage", versatz=2, hof=False, ort="rollenkarte")
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # „Ja / Nein / nicht zutreffend“ in einer begonnenen Prüfung: frei mit Hof innen, gewählt innerhalb des farbigen Rands.
    s = u.seite("pruefer", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/artikel/{ids['artikel'][0]}/pruefung/neu", warten=0.5)
        assert da(s, "[...document.querySelectorAll('#mat-inhalt button')].some((b) => b.textContent.trim() === 'Prüfung beginnen')")
        ohne_angebot(s)
        s.js("[...document.querySelectorAll('#mat-inhalt button')].find((b) => b.textContent.trim() === 'Prüfung beginnen').click(); true")
        assert da(s, "document.querySelector('#mat-inhalt .mat-wahl3 button')")
        ohne_angebot(s)
        tastatur(s)
        s.js("document.querySelector('#mat-inhalt .mat-wahl3 button:not([aria-checked=\"true\"])').id = 'p6-frei'; true")
        r = ring(s, "#p6-frei", versatz=-3, ort="wahl3 frei")
        assert "inset" in r["schatten"], r
        # Nach dem Klick zeichnet die Prüfung den Punkt neu – der Knopf an derselben Stelle ist dann gewählt.
        nr = s.js("(() => { const k = document.querySelector('#p6-frei'), n = [...document.querySelectorAll('#mat-inhalt .mat-wahl3 button')].indexOf(k); k.click(); return n; })()")
        assert da(s, f"(() => {{ const k = document.querySelectorAll('#mat-inhalt .mat-wahl3 button')[{nr}]; if (!k || k.getAttribute('aria-checked') !== 'true') return false; k.id = 'p6-gewaehlt'; return true; }})()")
        r = ring(s, "#p6-gewaehlt", versatz=-6, hof=False, ort="wahl3 gewählt")
        # Der farbige Rand der Auswahl bleibt (3 px innen); seit F16 (Nachtrag zu Phase 6) liegt der gelbe Hof des Fokusrings
        # innen daneben – wie an jedem Knopf mit dem Ring der App (Anthrazit mit gelbem Hof).
        assert "0px 0px 0px 3px inset" in r["schatten"], r
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Riegenkarten (pruefungen.css) und Strömipedia (app.css): Personenwahl im Lehrgang, Dateiwahl des Imports.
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


SORT_STAND = """(() => { const a = document.activeElement, k = document.querySelector('#mat-inhalt thead th[aria-sort="ascending"], #mat-inhalt thead th[aria-sort="descending"]');
  return { aktiv: a ? a.tagName + (a.className ? '.' + a.className.split(' ')[0] : '') : '', feld: a && a.dataset ? a.dataset.feld || '' : '', im_inhalt: Boolean(a && a.closest('#mat-inhalt')),
           richtung: k ? k.getAttribute('aria-sort') : '', status: (document.querySelector('#mat-sort-status') || {}).textContent || '',
           rolle: (document.querySelector('#mat-sort-status') || { getAttribute: () => '' }).getAttribute('role') }; })()"""


def sortieren(u, ids):
    """C4: Enter auf dem Sortierkopf – danach steht der Fokus wieder auf dem Kopf derselben Spalte (nicht auf body), ein
    zweites Enter kehrt die Richtung um, und die Statuszeile nennt Spalte und Richtung. Ebenso im Ordner, im Katalog und
    über den Karten (360 px): Auswahl „Sortieren nach“ und Richtungsknopf."""
    s = u.seite("materialwart", 1280, 900, False, angebot=False)
    try:
        for pfad, feld, titel in (("/materialablage/pruefungen", "inventar", "Inventar-Nr."),
                                  (f"/materialablage/ordner/{ids['regal']}", "inventar", "Inventar-Nr."),
                                  ("/materialablage/katalog", "hersteller", "Hersteller")):
            s.oeffnen(pfad, warten=0.5)
            kopf = f"#mat-inhalt thead button.mat-sort[data-feld='{feld}']"
            assert da(s, f"document.querySelector({json.dumps(kopf)})"), pfad
            ohne_angebot(s)
            tastatur(s)
            vorher = s.js(f"(() => {{ const k = document.querySelector({json.dumps(kopf)}); k.focus(); return k.closest('th').getAttribute('aria-sort'); }})()")
            erwartet = "descending" if vorher == "ascending" else "ascending"
            for richtung, wort in ((erwartet, "absteigend" if erwartet == "descending" else "aufsteigend"),
                                   ("ascending" if erwartet == "descending" else "descending", "aufsteigend" if erwartet == "descending" else "absteigend")):
                s.js("document.activeElement.dataset.alt = '1'; true")       # der alte Knopf – nach dem Zeichnen ist er weg
                enter(s)
                assert da(s, f"(() => {{ const k = document.querySelector({json.dumps(kopf)}); return k && !k.dataset.alt && k.closest('th').getAttribute('aria-sort') === '{richtung}' && document.activeElement === k; }})()"), (pfad, richtung, s.js(SORT_STAND))
                stand = s.js(SORT_STAND)
                assert stand["aktiv"] == "BUTTON.mat-sort" and stand["feld"] == feld and stand["im_inhalt"], (pfad, stand)
                assert stand["status"] == f"Nach „{titel}“ {wort} sortiert" and stand["rolle"] == "status", (pfad, stand)
            assert not waagerecht(s), pfad
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("materialwart", 360, 740, True, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt select[data-sortwahl]')")
        ohne_angebot(s)
        s.js("""(() => { const w = document.querySelector('#mat-inhalt select[data-sortwahl]'); w.dataset.alt = '1'; w.focus(); w.value = 'produkt';
          w.dispatchEvent(new Event('change', { bubbles: true })); return true; })()""")
        assert da(s, "(() => { const w = document.querySelector('#mat-inhalt select[data-sortwahl]'); return w && !w.dataset.alt && document.activeElement === w && w.value === 'produkt'; })()"), s.js(SORT_STAND)
        assert s.js(SORT_STAND)["status"] == "Nach „Produkt“ aufsteigend sortiert"
        assert da(s, "document.querySelector('#mat-inhalt .mat-sortrichtung')")
        s.js("(() => { const k = document.querySelector('#mat-inhalt .mat-sortrichtung'); k.dataset.alt = '1'; k.focus(); k.click(); return true; })()")
        assert da(s, "(() => { const k = document.querySelector('#mat-inhalt .mat-sortrichtung'); return k && !k.dataset.alt && document.activeElement === k; })()"), s.js(SORT_STAND)
        assert s.js(SORT_STAND)["status"] == "Nach „Produkt“ absteigend sortiert"
        # Zurück zur Vorgabe: keine Spalte ist sortiert – die Zeile nennt die gewählte Ordnung, der Fokus bleibt an der Auswahl.
        s.js("""(() => { const w = document.querySelector('#mat-inhalt select[data-sortwahl]'); w.dataset.alt = '1'; w.focus(); w.value = '';
          w.dispatchEvent(new Event('change', { bubbles: true })); return true; })()""")
        assert da(s, "(() => { const w = document.querySelector('#mat-inhalt select[data-sortwahl]'); return w && !w.dataset.alt && document.activeElement === w && w.value === ''; })()"), s.js(SORT_STAND)
        assert s.js(SORT_STAND)["status"] == "Nach „Dringlichkeit“ sortiert"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


# Die Liste mit Spalte „Ablage“: sichtbare Köpfe mit Breite, Zeilenhöhen, Lage von Bild und Name, Text der Ablage.
TABELLE = r"""(() => { const t = document.querySelector('#mat-inhalt table.mat-mit-ablage'); if (!t) return null;
  const sichtbar = (e) => e.getClientRects().length > 0, runde = (v) => Math.round(v);
  const zeilen = [...t.querySelectorAll('tbody tr[data-id]')];
  const kopf = (th) => { const k = th.cloneNode(true); k.querySelectorAll('.mat-kopf-zusatz, .mat-sort-pfeil').forEach((x) => x.remove());
    return k.textContent.replace(/\u00ad/g, '').replace(/\s+/g, ' ').trim(); };
  return { koepfe: [...t.querySelectorAll('thead th')].filter(sichtbar).map(kopf),
    produkt: runde((t.querySelector('tbody td[data-l="Produkt"]') || t).getBoundingClientRect().width),
    hoehe: zeilen.map((z) => runde(z.getBoundingClientRect().height)),
    rechts: [runde(t.getBoundingClientRect().right), runde(document.querySelector('#mat-inhalt').getBoundingClientRect().right)],
    namen: zeilen.map((z) => { const a = z.querySelector('a.mat-produktname'), b = z.querySelector('img.mat-mini');
      return { teile: a.getClientRects().length, neben: !b || a.getBoundingClientRect().left >= b.getBoundingClientRect().right,
               auf_hoehe: !b || a.getBoundingClientRect().top < b.getBoundingClientRect().bottom }; }),
    ablage: zeilen.map((z) => { const k = z.querySelector('.mat-pfad-kurz'), g = z.querySelector('.mat-pfad-ganz');
      return { kurz: k && sichtbar(k) ? k.textContent : '', ganz: g && sichtbar(g) ? g.textContent : '', title: k ? k.title : '' }; }),
    zusatz: sichtbar(t.querySelector('tbody .mat-schmal-zusatz')) }; })()"""


def tabellen(u, ids):
    """F1: „Zu prüfen“ bei 1280 px (945 px Inhalt neben der Ordnerleiste) als enge Tabelle – ohne die Spalten „Hersteller“,
    „Seriennummer“, „Nächste Prüfung“, „Lebensdauer“, die Angaben stehen klein in den Nachbarzellen; „Produkt“ ist breit
    genug, der Name steht in einem Stück neben dem Bild, „Ablage“ zeigt die letzten zwei Ebenen mit dem ganzen Pfad im
    title. Bei 1920 px die volle Tabelle; in der Übersicht bei 1920 px (neben „Fälligkeiten je Ordner“) wieder die enge;
    als Karte (360 px) der ganze Pfad."""
    eng = ["Inventar-Nr.", "Produkt", "Ablage", "Status"]
    s = u.seite("pruefer", 1280, 900, False, angebot=False)
    try:
        for pfad in ("/materialablage/pruefungen", "/materialablage/suche?q=PLATZH", "/materialablage"):
            s.oeffnen(pfad, warten=0.5)
            assert da(s, "document.querySelector('#mat-inhalt table.mat-mit-ablage tbody tr[data-id]')"), pfad
            ohne_angebot(s)
            t = s.js(TABELLE)
            assert [k for k in t["koepfe"] if k != "Aktionen"] == eng and t["zusatz"], (pfad, t["koepfe"])
            assert t["produkt"] >= 180, (pfad, t["produkt"])        # vorher 102–128 px bei dieser Breite
            assert len(t["hoehe"]) == 6 and max(t["hoehe"]) <= 100, (pfad, t["hoehe"])
            assert t["rechts"][0] <= t["rechts"][1] + 1, (pfad, t["rechts"])
            assert all(n["teile"] == 1 and n["neben"] and n["auf_hoehe"] for n in t["namen"]), (pfad, t["namen"])
            assert all(a == {"kurz": PFAD_KURZ, "ganz": "", "title": PFAD_GANZ} for a in t["ablage"]), (pfad, t["ablage"])
            assert not waagerecht(s), pfad
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("pruefer", 1920, 1080, False, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt table.mat-mit-ablage tbody tr[data-id]')")
        ohne_angebot(s)
        t = s.js(TABELLE)
        assert [k for k in t["koepfe"] if k != "Aktionen"] == ["Inventar-Nr.", "Hersteller", "Produkt", "Seriennummer", "Ablage", "Nächste Prüfung", "Lebensdauer", "Status"], t["koepfe"]
        assert not t["zusatz"] and all(n["teile"] == 1 and n["neben"] for n in t["namen"]), t
        assert all(a["kurz"] == PFAD_KURZ and not a["ganz"] for a in t["ablage"]), t["ablage"]
        # Übersicht: Ab 1500 px Inhalt steht die Liste neben „Fälligkeiten je Ordner“ – dort wieder die enge Tabelle.
        s.oeffnen("/materialablage", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt table.mat-mit-ablage tbody tr[data-id]')")
        ohne_angebot(s)
        assert s.js("getComputedStyle(document.querySelector('.mat-nebeneinander')).display") == "grid"
        t = s.js(TABELLE)
        assert [k for k in t["koepfe"] if k != "Aktionen"] == eng and t["zusatz"], t["koepfe"]
        assert max(t["hoehe"]) <= 100 and all(n["teile"] == 1 for n in t["namen"]), t
        assert not waagerecht(s)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("pruefer", 360, 740, True, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt table.mat-mit-ablage tbody tr[data-id]')")
        ohne_angebot(s)
        t = s.js(TABELLE)
        assert all(a["kurz"] == "" and a["ganz"] == PFAD_GANZ for a in t["ablage"]), t["ablage"]
        assert all(n["neben"] for n in t["namen"]), t["namen"]
        assert not waagerecht(s)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


# Kontrast der Zahlmarken in der überfahrenen Zeile (WCAG-Formel), dazu die Unterstreichung der Marke unter dem Zeiger.
MARKEN = r"""(() => { const lum = (c) => { const [r, g, b] = c.match(/[\d.]+/g).slice(0, 3).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  return [...document.querySelectorAll('#mat-ue tr:hover a.mat-zahl')].map((a) => { const st = getComputedStyle(a), x = lum(st.color), y = lum(st.backgroundColor);
    return { klasse: a.className, farbe: st.color, kontrast: Math.round(100 * (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)) / 100,
             unterstrichen: st.textDecorationLine.includes('underline'), zeiger: a.matches(':hover') }; }); })()"""


def zahlmarken(u, ids):
    """B6: Liegt der Zeiger auf einer Zeile von „Fälligkeiten je Ordner“, behält die Zahl in der Marke ihre Schrift mit
    mindestens 4,5 : 1 (vorher Dunkelrot auf der farbigen Fläche, 1,0–1,5 : 1; seit Phase 1 vom 08.12.2026 sind die Marken
    „neu“/„gesperrt“ hell mit dunkler Schrift – darum kein festes Weiß mehr); auf der Marke selbst ist sie unterstrichen."""
    s = u.seite("materialwart", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/materialablage", warten=0.5)
        assert da(s, "document.querySelector('#mat-ue a.mat-zahl')")
        ohne_angebot(s)
        p = s.js("""(() => { const a = document.querySelector('#mat-ue a.mat-zahl'); a.scrollIntoView({ block: 'center' });
          const n = a.closest('tr').querySelector('.mat-ue-name').getBoundingClientRect(), m = a.getBoundingClientRect();
          return { name: [n.left + 8, n.top + n.height / 2], marke: [m.left + m.width / 2, m.top + m.height / 2] }; })()""")
        s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=p["name"][0], y=p["name"][1])
        marken = s.warte(f"(() => {{ const m = {MARKEN}; return m.length ? m : null; }})()", 5)
        assert marken and all(m["kontrast"] >= 4.5 and not m["unterstrichen"] for m in marken), marken
        s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=p["marke"][0], y=p["marke"][1])
        marken = s.warte(f"(() => {{ const m = {MARKEN}; return m.some((x) => x.zeiger) ? m : null; }})()", 5)
        assert marken and all(m["kontrast"] >= 4.5 for m in marken) and [m for m in marken if m["zeiger"]][0]["unterstrichen"], marken
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


# Sichtbare Kopfzellen ohne Text und ohne Namen (ein Kästchen „alle auswählen“ darin zählt als Name).
LEERE_KOEPFE = """[...document.querySelectorAll('#mat-inhalt thead th')].filter((th) => th.getClientRects().length && !th.textContent.trim()
  && !th.getAttribute('aria-label') && !th.querySelector('input, [aria-label]')).length"""
# Je Absatz: Breite und die meisten Zeichen in einer Zeile.
ZEICHEN = r"""((sel) => [...document.querySelectorAll(sel)].filter((p) => p.getClientRects().length).map((p) => { const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), z = {}; let n;
  while ((n = w.nextNode())) { for (let i = 0; i < n.length; i++) { const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1); const b = r.getClientRects()[0];
    if (b) z[Math.round(b.top)] = (z[Math.round(b.top)] || 0) + 1; } }
  return { text: p.textContent.trim().slice(0, 30), gesamt: p.textContent.trim().length, max: Math.max(...Object.values(z)), grenze: getComputedStyle(p).maxWidth }; }))"""
# Namen in Tabellen: Wörter, die über zwei Zeilen gehen.
WORT = r"""[...document.querySelectorAll('#mat-inhalt table .mat-name')].filter((e) => e.getClientRects().length).map((e) => { const t = e.firstChild, text = t.textContent, out = [];
  let i = 0; for (const w of text.split(/(?<=[ -])/)) { const r = document.createRange(); r.setStart(t, i); r.setEnd(t, i + w.trimEnd().length);
    if (new Set([...r.getClientRects()].map((b) => Math.round(b.top))).size > 1) out.push(w); i += w.length; }
  return { name: text, umbruch: getComputedStyle(e).overflowWrap, zerrissen: out }; })"""
ABSTAND = "* { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; } p { margin-bottom: 2em !important; }"
ROLLRAHMEN = """(() => { const k = document.querySelector('#mat-inhalt .mat-ld-tabelle'), r = k.parentElement;
  return { rest: k.scrollWidth - k.clientWidth, tabindex: k.getAttribute('tabindex'), rolle: k.getAttribute('role'), name: k.getAttribute('aria-label'),
           links: r.classList.contains('mehr-links'), rechts: r.classList.contains('mehr-rechts'), schatten: getComputedStyle(r, '::after').opacity }; })()"""


def kleinigkeiten_rechner(u, ids):
    """C12, B12, F17, F29, B13 (Name), B16 und C15 (Textabstände) bei 1280 px."""
    s = u.seite("matverwaltung", 1280, 900, False, angebot=False)
    try:
        # C12: Prüfungen (Zu prüfen, offene Prüfungen), Ordner, Prüfformular, Prüfdurchgang – nirgends eine leere Kopfzelle.
        for pfad, da_ist in (("/materialablage/pruefungen", "#mat-inhalt table.mat-artikel thead th"),
                             (f"/materialablage/ordner/{ids['regal']}", "#mat-inhalt table.mat-artikel thead th"),
                             (f"/materialablage/durchgang/{ids['durchgang']}", "#mat-inhalt table thead th"),
                             (f"/materialablage/katalog/formular/{ids['formular']}", "#mat-inhalt #fp-tabelle thead th")):
            s.oeffnen(pfad, warten=0.5)
            assert da(s, f"document.querySelector({json.dumps(da_ist)})"), pfad
            ohne_angebot(s)
            assert s.js(LEERE_KOEPFE) == 0, pfad
            assert s.js("[...document.querySelectorAll('#mat-inhalt thead th .nur-vorlesen')].every((x) => x.getBoundingClientRect().width <= 1)"), pfad
            assert not waagerecht(s), pfad
        # C15: „Zu prüfen“ mit den Textabständen nach WCAG 1.4.12 – auch mit langen Statusmarken kein Bildlauf.
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt table.mat-mit-ablage tbody tr[data-id]')")
        ohne_angebot(s)
        s.js("""document.querySelectorAll('#mat-inhalt table.mat-artikel td[data-l=Status]').forEach((td) => { const m = td.querySelector('.mat-status'); if (!m) return;
          m.textContent = 'Lebensdauer erreicht'; const e = m.cloneNode(true); e.textContent = 'Aussonderung empfohlen'; m.after(' ', e); }); true""")
        s.js(f"(() => {{ const st = document.createElement('style'); st.textContent = {json.dumps(ABSTAND)}; document.head.append(st); return true; }})()")
        s.b.warten(0.3)
        assert not waagerecht(s), s.js("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        # B13: Namen in der Spalte „Person“ – kein Wort über zwei Zeilen; die Tabelle bleibt in ihrer Spalte.
        s.oeffnen(f"/materialablage/ordner/{ids['regal']}", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt table.mat-artikel td[data-l=\"Person\"] .mat-name')")
        ohne_angebot(s)
        namen = s.js(WORT)
        assert len(namen) == 2 and all(n["umbruch"] == "break-word" and not n["zerrissen"] for n in namen), namen
        assert not waagerecht(s)
        # B12: Jahresbericht – jede Zahlentabelle mit Zeilenköpfen, die aussehen wie vorher die Zelle.
        s.oeffnen(f"/materialablage/ordner/{ids['gid']}/bericht", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt table.mat-zahlen')"), "Jahresbericht"
        ohne_angebot(s)
        b = s.js("""(() => { const t = [...document.querySelectorAll('#mat-inhalt table.mat-zahlen')], z = t.flatMap((x) => [...x.rows]);
          const st = getComputedStyle(document.querySelector('#mat-inhalt table.mat-zahlen th'));
          return { tabellen: t.length, zeilen: z.length, mit_kopf: z.filter((r) => r.querySelector('th[scope="row"]') && r.querySelector('td.mat-zahl-wert')).length,
                   stil: [st.fontWeight, st.textAlign] }; })()""")
        assert b["tabellen"] >= 5 and b["zeilen"] == b["mit_kopf"] and b["stil"] == ["400", "left"], b
        # F29: Leerzustand der Suche mit dem nächsten Schritt.
        s.oeffnen("/materialablage/suche?q=gibtesnicht", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .leerzustand')")
        leer = s.js("(() => { const l = document.querySelector('#mat-inhalt .leerzustand'); return [l.querySelector('strong').textContent, l.lastChild.textContent, getComputedStyle(l.querySelector('strong')).display]; })()")
        assert leer == ["Kein Artikel in deinem Bereich gefunden.", "Prüfe die Nummer – es genügt auch ein Teil der Inventar-, Serien- oder Herstellernummer.", "block"], leer
        # F17: Kacheln – Status in der Reihenfolge der Dringlichkeit, der Bestand zuletzt.
        s.oeffnen("/materialablage", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .mat-statuskacheln .mat-kachel')")
        ohne_angebot(s)
        kacheln = s.js("[...document.querySelectorAll('#mat-inhalt .mat-statuskacheln .mat-kachel')].map((k) => k.getAttribute('href') ? new URL(k.href).searchParams.get('status') : 'bestand')")
        assert kacheln and kacheln[-1] == "bestand" and kacheln == [x for x in DRINGEND + ["bestand"] if x in kacheln], kacheln
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # B16: der Satz „Formular: …“ vor einer Prüfung – vorher eine Zeile über die ganze Spalte (720 px).
    s = u.seite("pruefer", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/artikel/{ids['artikel'][1]}/pruefung/neu", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .mat-formular > p:not([class])')")
        ohne_angebot(s)
        saetze = s.js(ZEICHEN + "('#mat-inhalt .mat-formular > p:not([class])')")
        assert saetze and saetze[0]["text"].startswith("Formular: Platzhalter-Formular") and saetze[0]["gesamt"] > 80, saetze
        assert all(x["max"] <= 80 and x["grenze"] != "none" for x in saetze), saetze
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    return kacheln


def kleinigkeiten_schmal(u, ids, kacheln):
    """F17 und B13 (Auswahl) am Telefon, B16 und C15 am Tablet hochkant."""
    s = u.seite("matverwaltung", 360, 740, True, angebot=False)
    try:
        s.oeffnen("/materialablage", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .mat-statuszeilen > li')")
        ohne_angebot(s)
        zeilen = s.js("""[...document.querySelectorAll('#mat-inhalt .mat-statuszeilen > li')].filter((l) => l.getClientRects().length)
          .map((l) => l.querySelector('a') ? new URL(l.querySelector('a').href).searchParams.get('status') : 'bestand')""")
        assert zeilen == kacheln, (zeilen, kacheln)                # dieselbe Reihenfolge wie am Rechner
        # B13: „Sortieren nach“ neben „alle auswählen“ – der gewählte Wert passt in die Auswahl, die Zeile bleibt eine Zeile.
        s.oeffnen(f"/materialablage/ordner/{ids['regal']}", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .mat-kartenkopf .mat-alle-feld') && document.querySelector('#mat-sortwahl')")
        ohne_angebot(s)
        w = s.js("""(() => { const s = document.querySelector('#mat-sortwahl'), st = getComputedStyle(s), c = document.createElement('canvas').getContext('2d');
          c.font = `${st.fontWeight} ${st.fontSize} ${st.fontFamily}`; const kk = s.closest('.mat-kartenkopf');
          return { wert: s.selectedOptions[0].text, text: c.measureText(s.selectedOptions[0].text).width,
                   platz: s.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight) - 20, hoehe: s.getBoundingClientRect().height,
                   eine_zeile: Math.abs(kk.querySelector('.mat-alle-feld').getBoundingClientRect().top - kk.querySelector('.mat-sortwahl').getBoundingClientRect().top) < 30 }; })()""")
        # 20 px: der Pfeil der Auswahl. Vorher blieben dem Text 67 px („Inventar-N“).
        assert w["wert"] == "Inventar-Nr." and w["platz"] >= w["text"] and w["eine_zeile"] and w["hoehe"] >= 44, w
        assert not waagerecht(s)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    s = u.seite("matverwaltung", 768, 1024, True, angebot=False)
    try:
        # B16: „Geprüft wird nach …“ am Produkt.
        s.oeffnen(f"/materialablage/katalog/produkt/{ids['gurt']}", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .mat-spalten .section > p:not([class])')")
        ohne_angebot(s)
        saetze = s.js(ZEICHEN + "('#mat-inhalt .mat-spalten .section > p:not([class])')")
        assert saetze and any(x["text"].startswith("Geprüft wird nach") for x in saetze) and all(x["max"] <= 80 and x["grenze"] != "none" for x in saetze), saetze
        # C15: Vorschau der Lebensdauer – rollt seitwärts: Schatten rechts, Rahmen mit Tastaturfokus und Namen; am Ende
        # der Tabelle wechselt der Schatten nach links.
        for breite, hoehe in ((673, 841), (768, 1024)):
            s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=hoehe, deviceScaleFactor=1, mobile=True)
            s.oeffnen("/materialablage/lebensdauer", warten=0.5)
            assert da(s, "document.querySelector('#mat-inhalt .tabelle-rand > .mat-ld-tabelle')"), breite
            ohne_angebot(s)
            r = s.warte(f"(() => {{ const r = {ROLLRAHMEN}; return r.tabindex === '0' && r.schatten === '1' ? r : null; }})()", 5)
            assert r and r["rest"] > 1 and r["rolle"] == "region" and r["name"] == "Vorschau je Gliederung" and r["rechts"] and not r["links"], (breite, s.js(ROLLRAHMEN))
            s.js("(() => { const k = document.querySelector('#mat-inhalt .mat-ld-tabelle'); k.scrollLeft = k.scrollWidth; return true; })()")
            r = s.warte(f"(() => {{ const r = {ROLLRAHMEN}; return r.links && !r.rechts ? r : null; }})()", 5)
            assert r, (breite, s.js(ROLLRAHMEN))
            assert not waagerecht(s), breite
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Passt die Tabelle (1280 px), gibt es weder Schatten noch einen zusätzlichen Tab-Stopp.
    s = u.seite("matverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/materialablage/lebensdauer", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt .tabelle-rand > .mat-ld-tabelle')")
        ohne_angebot(s)
        s.b.warten(0.3)
        r = s.js(ROLLRAHMEN)
        assert r["rest"] <= 1 and r["tabindex"] is None and r["rolle"] is None and not r["rechts"] and not r["links"], r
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
        ids = aufbauen(u)
        fokusring(u, ids)
        sortieren(u, ids)
        tabellen(u, ids)
        zahlmarken(u, ids)
        kacheln = kleinigkeiten_rechner(u, ids)
        kleinigkeiten_schmal(u, ids, kacheln)


if __name__ == "__main__":
    test_kein_gelber_ring()
    test_statisch()
    test_statisch_p3()
    test_browser()
    print("ok")
