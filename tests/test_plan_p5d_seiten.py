"""Maßnahmenplan Phase 5d (Klartext, Begriffe und Kleinigkeiten), Paket „seiten“ – Materialablage außer dem Inneren der
Prüfseite:  python tests/test_plan_p5d_seiten.py  oder  pytest tests/test_plan_p5d_seiten.py

Befund 1  Platzhalter am Telefon nicht abgeschnitten: Felder mit data-kurz zeigen die längste Fassung, die in ihre Breite
          passt (Prüfformulare, Katalog, Produktwahl, Seriennummer, Nummernsuche am Fold).
F16/F36   Prüfformulare: „Standard für alle Produkte der Kategorie ohne eigenes Formular (n)“ in der Zeile des Formulars,
          der Titel nicht noch einmal im Kopf; „gilt für“ nur bei Formularen, die Produkten zugewiesen sind.
F21       „☰“ an festem Platz: links in der Zeile unter den Reitern – auch auf Produkt- und Prüfseite (dort allein).
F32       Prüfungen ohne Prüfrecht, mit Verwaltung: Link „Freigaben vergeben“ statt „… unter Ordner → Bearbeiten → …“.
F33       Prüfdurchgang: „Prüfen“ vorn und breit, „Ausnehmen“ als Textknopf; das Wort des Stands nur unter „alle“.
F34       „Als Nächstes zu prüfen“: die eigene offene Prüfung als Link „in Prüfung bei dir – weiter“.
F35       „Sortieren nach“ nennt die echte Ordnung statt „Vorgabe“; über einer Tabelle nur, was kein Spaltenkopf sortiert.
F37       Artikelseite am Telefon: Inventarnummer, Status und Hauptaktion zuerst, das Bild klein daneben.
F38       Brotkrumen am Telefon: nur „← Elternordner“.
F40       Seriennummern brechen nicht am Bindestrich um.
F46       Ordnerseite: die erste Überschrift ist die H1 (Filtertitel ohne Überschriftenrolle).
F53       Artikelkopf: „ansehen“ und „Reservierung aufheben“ in einem Stil.
F54/F55   Lebensdauer und Meine PSA ohne markierten Reiter, Brotkrume „Übersicht / …“; Rechenregel als Satz, Formel im „i“.
F56       Übersicht: „Nichts überfällig, …“ statt „0 Artikel: …“.
F58       Ein Willkommen mit „Übung starten · Anleitung lesen · Später“ (Ablauf im Browser: test_einfuehrung_browser).

1. Statisch: Quelltext, Vorlage und CSS. 2. Server: standard_n der Formularliste. 3. Browser (Chromium über
tests/einfuehrung_browser.Umgebung) bei 360 × 740 / 390 × 844 Touch, 768 × 1024 Touch und 1280 × 900 Maus; keine
Konsolenfehler, kein waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "/api/material"


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    seite = lies("app/material/templates/material/seite.html")
    einf = lies("app/static/js/einfuehrung.js")
    # Befund 1
    assert "function platzhalterAnpassen(f) {" in js and "KAT_SCHMAL" not in js and "katPlatzhalter" not in js
    assert 'data-kurz="Formular, Kategorie, Produkt|Formular oder Produkt"' in js
    assert 'data-kurz="Inventar-, Seriennr. …"' in seite
    # F16/F36
    pool = js[js.index("  async function formulare() {"):js.index("  const PRUEFPUNKTE_INFO")]
    assert "Standard für alle Produkte der Kategorie ohne eigenes Formular (${k.standard_n || 0})" in pool
    assert "'<div class=\"muted\">gilt für kein Produkt</div>'" not in pool and "${eigenerStandard(k) ? \"\" :" in pool
    assert "const gilt = x.zugewiesen.length && x.wirksam_n && x.link ?" in pool
    # F21
    assert '{% if ansicht not in ("katalog", "formulare") %}<div class="mat-suchzeile mat-suchzeile-oben" id="mat-suchzeile" hidden></div>' in seite
    assert ".mat-suchzeile.ohne-feld { position: static; }" in css
    # F32
    assert "Ordner → Bearbeiten → Freigaben.</p>" not in js and '<a href="${esc(ziel)}">Freigaben vergeben</a>' in js
    assert "?freigaben=pruefer`" in js
    # F33
    assert 'class="lnk mat-dg-ausnehmen" data-act="ausnehmen"' in js and 'class="btn secondary small mat-dg-pruefen"' in js
    assert "const mitStand = liste.some((a) => standHtml(a));" in js
    # F34
    assert '<a href="/materialablage/pruefung/${a.entwurf.id}">in Prüfung bei dir – weiter</a>' in js
    # F35
    kk = js[js.index("  function kartenKopf(felder, sort, auswahl, vorn, vorgabe) {"):js.index("  const ARTIKEL_SORT = [")]
    assert "Vorgabe" not in kk and "function sortwahlAbgleichen() {" in js
    for vorgabe in ('sortVorgabe: "inventar"', 'sortVorgabe: "Dringlichkeit"', 'sortVorgabe: "beste Treffer"',
                    '"Stand und Ablage")', '${kartenKopf(KATALOG_SORT, s, false, "", "hersteller")}'):
        assert vorgabe in js, vorgabe
    assert ".mat-sortwahl[hidden] { display: none; }" in css
    # F37, F38, F40, F46, F53
    assert '<div class="mat-artikelkopf mat-kopf-artikel">' in js and ".mat-kopf-artikel .mat-produktbild { width: 64px; height: 64px; }" in css
    assert '<span class="mat-pfad-zurueck">' in js and "mat-pfad-luecke" not in js + css
    assert ".mat-nr { white-space: nowrap; }" in css and "SN&nbsp;${nrHtml(a.serial_no)}" in js
    assert '<h2 id="mat-filter-titel"' not in seite and '<p class="mat-side-titel" id="mat-filter-titel" tabindex="-1">Filter</p>' in seite
    assert '<a class="lnk" href="/materialablage/pruefung/${a.entwurf.id}">ansehen</a>' in js and "\na.lnk { text-decoration: none; }" not in css   # seit 08.12.2026 unterstrichen wie jeder Link
    # F54, F55, F56
    assert 'antraege: "bestand", lebensdauer: "" };' in js and 'uebersichtPfad("Lebensdauer")' in js and 'uebersichtPfad("Meine PSA")' in js
    ld = js[js.index("  async function lebensdauerSeite() {"):js.index("  async function bericht() {")]
    satz = ld[ld.index('<p class="help">Jede Prüfung nennt'):]
    satz = satz[:satz.index("</p>")]
    assert '${infoKnopf("Rechenweg", "Jeder Zeitraum zwischen zwei Prüfungen verbraucht Tage ÷ (Jahre der Klasse × 365,25)' in satz
    assert "÷" not in satz.replace(satz[satz.index("${infoKnopf("):satz.index(")} Seit")], "")
    assert "0 Artikel: ${" not in js and "return `Nichts ${w.length > 1 ?" in js
    # F58
    assert "angebotUebernehmen() {" in einf and "if (gezeigt || angebotWeg) return;" in einf
    assert '<button class="btn" type="button" id="mat-willkommen-uebung-los" hidden>Übung starten</button>' in seite
    assert 'rel="noopener">Anleitung lesen</a>' in seite and "Zur Anleitung" not in seite
    assert "S.einfuehrung.angebotUebernehmen ? S.einfuehrung.angebotUebernehmen() : null;" in js
    print("Statisch bestanden.")


# --- 2. Server ---------------------------------------------------------------------------------------------------------

def test_standard_n():
    """katalog.pool zählt je Kategorie die Produkte, für die ihr eigener Standard gilt – ein produkteigenes Formular
    nimmt sein Produkt heraus; die Übung liefert dieselbe Angabe."""
    import tempfile
    from test_material import formular_neu, katalog_grund, umgebung
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        r = k["adm"].post(f"{API}/produkte", json={"category_id": ids["gurte"], "manufacturer": "Testwerk", "model": "Gurt Gamma",
                                                   "article_no": "GG-1", "material_kind": "textil",
                                                   "lifetime_years": 10})
        assert r.status_code == 201, r.get_json()
        formular_neu(k["adm"], {"kategorie_id": ids["gurte"]}, "Platzhalter Standard", [{"text": "Platzhalter", "art": "yesno", "soll": "ja"}])
        d = k["adm"].get(f"{API}/formular-pool").get_json()
        gurte = next(x for x in d["kategorien"] if x["id"] == ids["gurte"])
        assert gurte["standard_n"] == 2 and all(x["standard_n"] == 0 for x in d["kategorien"] if x["id"] != ids["gurte"]), d
        formular_neu(k["adm"], {"produkt_id": ids["gurt"]}, "Platzhalter eigen", [{"text": "Platzhalter", "art": "yesno", "soll": "ja"}])
        d = k["adm"].get(f"{API}/formular-pool").get_json()
        gurte = next(x for x in d["kategorien"] if x["id"] == ids["gurte"])
        assert gurte["standard_n"] == 1, gurte
    assert "standard_n: standardN, formulare:" in lies("app/static/js/uebung/material.js")
    print("standard_n bestanden.")


# --- 3. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); "
         "document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


PLATZHALTER = r"""(() => { const c = document.createElement('canvas').getContext('2d'); const out = [];
  document.querySelectorAll('input[placeholder]').forEach((f) => { if (!f.getClientRects().length || !f.placeholder) return;
    const st = getComputedStyle(f); c.font = `${st.fontStyle} ${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
    const platz = f.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight);
    if (c.measureText(f.placeholder).width > platz + 0.5) out.push([f.id || f.name, f.placeholder]); });
  return out; })()"""


def aufbauen(u):
    """Katalog mit Standard für „Gurte“; Gliederung „Übung Gliederung“ mit Unterordner und drei Gurten (Seriennummern mit
    Bindestrichen); Prüfer liest und prüft dort; ein Prüfdurchgang; eine offene Prüfung des Prüfers."""
    from test_material import formular_neu, freigeben, katalog_grund, neuer_artikel, starten
    ids = katalog_grund(u.adm)
    formular_neu(u.adm, {"kategorie_id": ids["gurte"]}, "Platzhalter-Formular Gurte", [{"text": "Platzhalter Band", "art": "yesno", "soll": "nein"}])
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter Lager", "kind": "standort", "parent_id": gid})
    assert r.status_code == 201, r.get_json()
    lager = r.json["ordner"]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, gid, u.ids["pruefer"], recht)
    # Kurze Nummern (14 Zeichen): Seit dem Audit vom 07.12.2026 (A15) dürfen Nummern über 16 Zeichen umbrechen – F40 gilt für
    # die kurzen (vorher „PLATZHALTER-NR-0000“, 19 Zeichen; lange Nummern prüft test_audit0712_material.py).
    artikel = [neuer_artikel(u.adm, ids["gurt"], lager, serial_no=f"PLATZH-NR-{n:04d}", manufactured_on="2025-01") for n in range(3)]
    r = u.adm.post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang"})
    assert r.status_code == 201, r.get_json()
    from einfuehrung_browser import PASSWORT, mail
    p = u._anmelden(mail("pruefer"), PASSWORT)
    pid = starten(p, artikel[0]["id"]).json["pruefung"]["id"]
    return {"gid": gid, "lager": lager, "artikel": [a["id"] for a in artikel], "rid": r.json["durchgang"]["id"], "pid": pid, **ids}


def formulare_liste(u, ids):
    s = u.seite("matverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/materialablage/katalog/formulare", warten=0.5)
        ohne_angebot(s)
        assert da(s, "document.querySelector('.mat-pool-gruppe')"), "Prüfformulare"
        z = s.js("""(() => { const g = [...document.querySelectorAll('.mat-pool-gruppe')].find((x) => x.querySelector('h2').textContent.includes('Gurte'));
          return { kopf: g.querySelector('.mat-pool-standard') ? g.querySelector('.mat-pool-standard').textContent : null,
                   gilt: g.querySelector('.mat-pool-gilt').textContent.trim(), titel: g.querySelectorAll('.mat-pool-titel').length,
                   alles: document.querySelector('#pool-liste').textContent }; })()""")
        assert z["kopf"] is None and z["titel"] == 1, z
        assert z["gilt"] == "Standard für alle Produkte der Kategorie ohne eigenes Formular (1)", z
        assert "gilt für kein Produkt" not in z["alles"], z
        assert s.js("document.querySelector('#pool-q').placeholder") == "Formular, Kategorie oder Produkt suchen"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def platzhalter(u, ids):
    for breite, hoehe in ((344, 740), (360, 740), (390, 844)):
        s = u.seite("matverwaltung", breite, hoehe, True, angebot=False)
        try:
            for pfad in ("/materialablage", "/materialablage/katalog", "/materialablage/katalog/formulare",
                         f"/materialablage/artikel/neu?ordner={ids['gid']}"):
                s.oeffnen(pfad, warten=0.5)
                s.ruhe(1.0)
                ohne_angebot(s)
                assert not s.js(PLATZHALTER), (breite, pfad, s.js(PLATZHALTER))
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


SUCHZEILE = r"""(() => { const k = document.querySelector('#mat-side-auf'); const nav = document.querySelector('.mat-nav');
  if (!k || !k.getClientRects().length) return null; const r = k.getBoundingClientRect();
  return { inZeile: Boolean(k.closest('#mat-suchzeile, .mat-suchzeile-kopf')), oben: Math.round(r.top), links: Math.round(r.left),
           unterNav: r.top >= nav.getBoundingClientRect().bottom - 1, hoehe: Math.round(r.height) }; })()"""


def burger_platz(u, ids):
    """F21: „☰“ überall links in der Zeile unter den Reitern – Übersicht, Produkt, Prüfung (Prüfer), Katalog."""
    for rolle, pfade in (("matverwaltung", ("/materialablage", f"/materialablage/katalog/produkt/{ids['gurt']}", "/materialablage/katalog")),
                         ("pruefer", (f"/materialablage/pruefung/{ids['pid']}",))):
        s = u.seite(rolle, 390, 844, True, angebot=False)
        try:
            lagen = []
            for pfad in pfade:
                s.oeffnen(pfad, warten=0.5)
                s.ruhe(1.0)
                ohne_angebot(s)
                lage = s.js(SUCHZEILE)
                assert lage and lage["inZeile"] and lage["unterNav"] and lage["hoehe"] >= 44, (pfad, lage)
                lagen.append(lage["links"])
            assert max(lagen) - min(lagen) <= 1, lagen
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


def pruefungen_link(u, ids):
    """F32: Der Materialwart (verwaltet, prüft nicht) bekommt den Link „Freigaben vergeben“ – er öffnet den Ordner im
    Reiter „Freigaben“."""
    s = u.seite("materialwart", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        ohne_angebot(s)
        assert da(s, "document.querySelector('.mat-freigaben-weg a')"), "Link"
        href = s.js("document.querySelector('.mat-freigaben-weg a').getAttribute('href')")
        assert href == f"/materialablage/ordner/{ids['gid']}?freigaben=pruefer", href
        assert "Ordner → Bearbeiten" not in s.js("document.querySelector('#mat-inhalt').textContent")
        s.oeffnen(href, warten=0.5)
        assert da(s, "document.querySelector('#od-reiter-freigaben[aria-selected=\"true\"]')", 10), "Reiter Freigaben"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def durchgang(u, ids):
    """F33: Karten am Telefon (Filter „offen“): kein „Stand“, „Prüfen“ breit vorn, „Ausnehmen“ als Textknopf daneben
    (44 px am Finger); unter „alle“ steht der Stand wieder da."""
    s = u.seite("pruefer", 390, 844, True, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgang/{ids['rid']}", warten=0.5)
        s.ruhe(1.0)
        ohne_angebot(s)
        assert da(s, "document.querySelector('.mat-runde .mat-dg-ausnehmen')"), "Liste"
        k = s.js("""(() => { const z = document.querySelector('.mat-runde tbody tr:has(.mat-dg-ausnehmen)');
          const r = (e) => { const q = e.getBoundingClientRect(); return { l: q.left, r: q.right, w: q.width, h: q.height, o: q.top }; };
          return { stand: Boolean(z.querySelector('td[data-l="Stand"]')), pruefen: r(z.querySelector('.mat-dg-pruefen')),
                   aus: r(z.querySelector('.mat-dg-ausnehmen')), ausKlasse: z.querySelector('.mat-dg-ausnehmen').className,
                   optionen: [...document.querySelector('#mat-sortwahl').options].map((o) => o.text) }; })()""")
        assert not k["stand"] and k["ausKlasse"] == "lnk mat-dg-ausnehmen", k
        assert k["pruefen"]["l"] < k["aus"]["l"] and k["pruefen"]["w"] > 2 * k["aus"]["w"] and k["aus"]["h"] >= 44 and k["pruefen"]["h"] >= 44, k
        assert k["optionen"][0] == "Stand und Ablage" and "Stand" not in k["optionen"], k
        assert s.klick('[data-act="filter"][data-f=""]') is None
        assert da(s, "document.querySelector('.mat-runde td[data-l=\"Stand\"]')"), "Stand unter „alle“"
        assert not waagerecht(s)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def uebersicht_weiter(u, ids):
    """F34: Die eigene offene Prüfung führt aus „Als Nächstes zu prüfen“ hinein; F56: die Nullen als Satz."""
    s = u.seite("pruefer", 390, 844, True, angebot=False)
    try:
        s.oeffnen("/materialablage", warten=0.5)
        s.ruhe(1.0)
        ohne_angebot(s)
        assert da(s, "document.querySelector('.mat-weiter a')"), "weiter"
        w = s.js("""(() => { const a = document.querySelector('.mat-weiter a'); a.scrollIntoView({ block: 'center' });
          return { text: a.textContent, href: a.getAttribute('href'), h: a.getBoundingClientRect().height,
                   fremd: [...document.querySelectorAll('#mat-inhalt .mat-k-marke')].some((m) => m.textContent.includes('Übungskonto pruefer')) }; })()""")
        assert w["text"] == "in Prüfung bei dir – weiter" and w["href"] == f"/materialablage/pruefung/{ids['pid']}" and w["h"] >= 44, w
        assert not w["fremd"], w
        null = s.js("(document.querySelector('.mat-nullzeile') || {}).textContent || ''")
        assert "0 Artikel" not in null, null
        assert s.klick(".mat-weiter a") is None
        assert da(s, f"location.pathname === '/materialablage/pruefung/{ids['pid']}'"), "in die Prüfung"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


SORTWAHL = r"""(() => { const s = document.querySelector('#mat-sortwahl'); if (!s) return null; const k = s.closest('.mat-kartenkopf');
  const koepfe = [...document.querySelectorAll('thead button.mat-sort')].filter((b) => b.getClientRects().length).map((b) => b.dataset.feld);
  return { sichtbar: k.getClientRects().length > 0 && !s.closest('.mat-sortwahl').hidden, wert: s.value,
           optionen: [...s.options].map((o) => [o.value, o.text]), koepfe }; })()"""


def sortierung(u, ids):
    """F35: echte Ordnung statt „Vorgabe“; über einer Tabelle nur Felder ohne eigenen Kopf (dazu die gewählte)."""
    for breite, hoehe, touch in ((390, 844, True), (768, 1024, True), (1280, 900, False)):
        s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/materialablage/ordner/{ids['gid']}", warten=0.5)
            s.ruhe(1.0)
            ohne_angebot(s)
            o = s.js(SORTWAHL)
            assert o and o["wert"] == "inventar" and "Vorgabe" not in json.dumps(o, ensure_ascii=False), (breite, o)
            freie = [f for f, _ in o["optionen"] if f not in o["koepfe"]]
            if o["koepfe"]:
                assert all(f == o["wert"] or f not in o["koepfe"] for f, _ in o["optionen"]), (breite, o)
            else:
                assert len(o["optionen"]) >= 7, (breite, o)
            assert o["sichtbar"] == bool(freie) or not o["koepfe"], (breite, o)
            s.oeffnen("/materialablage/pruefungen", warten=0.5)
            s.ruhe(1.0)
            ohne_angebot(s)
            o = s.js(SORTWAHL)
            assert o and o["optionen"][0] == ["", "Dringlichkeit"], (breite, o)
            assert not waagerecht(s), breite
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


def artikel_telefon(u, ids):
    """F37, F38, F40, F53: Artikelseite – am Telefon „← Platzhalter Lager“ statt des Pfads, Inventarnummer oben, Nummer
    ohne Umbruch; „ansehen“ und „Reservierung aufheben“ (fremde offene Prüfung, Material-Verwaltung) in einem Stil."""
    aid = ids["artikel"][0]
    for breite, hoehe, touch in ((360, 740, True), (1280, 900, False)):
        s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/materialablage/artikel/{aid}", warten=0.5)
            s.ruhe(1.0)
            ohne_angebot(s)
            assert da(s, "document.querySelector('.mat-artikeltitel h1')"), breite
            a = s.js("""(() => { const p = document.querySelector('#mat-inhalt .mat-pfad'); const z = p.querySelector('.mat-pfad-zurueck');
              const sichtbar = (e) => Boolean(e && e.getClientRects().length);
              const an = [...document.querySelectorAll('.mat-artikeltitel p.small :is(a, button).lnk')];
              const bild = document.querySelector('.mat-kopf-artikel img.mat-produktbild');
              const stil = (e) => { const c = getComputedStyle(e); return [c.color, c.textDecorationLine, c.fontSize]; };
              const nr = document.querySelector('.mat-artikeltitel .mat-nr');
              return { zurueck: sichtbar(z) ? z.textContent : null, glieder: [...p.querySelectorAll('.mat-pfad-glied')].filter(sichtbar).length,
                       zurueckH: sichtbar(z) ? z.querySelector('a').getBoundingClientRect().height : 0,
                       h1: Math.round(document.querySelector('.mat-artikeltitel h1').getBoundingClientRect().top + scrollY),
                       bild: bild ? [Math.round(bild.getBoundingClientRect().width), Math.round(bild.getBoundingClientRect().top + scrollY)] : null,
                       stile: an.map(stil), texte: an.map((e) => e.textContent.trim()), nrZeilen: nr ? nr.getClientRects().length : 0 }; })()""")
            if breite < 600:
                assert a["zurueck"] == "← Platzhalter Lager" and a["glieder"] == 0 and a["zurueckH"] >= 44, a
                # F37: Ein Produktbild steht klein neben dem Titel, nicht darüber (die Testprodukte haben keins – dann
                # entfällt auch der Platzhalter „kein Produktbild“; mit Bild geprüft in der Browserprobe).
                assert a["bild"] is None or (a["bild"][0] <= 64 and a["bild"][1] <= a["h1"] + 4), a
                assert not s.js("Boolean(document.querySelector('.mat-produktbild.leer')?.getClientRects().length)"), a
            else:
                assert a["zurueck"] is None and a["glieder"] == 2, a
            assert a["texte"] == ["ansehen", "Reservierung aufheben"] and a["stile"][0] == a["stile"][1], a
            assert a["nrZeilen"] == 1, a
            assert not waagerecht(s), breite
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


def ordner_ansicht(u, ids):
    """F46: Die erste Überschrift ist die H1 (nicht „Filter“). F40: Seriennummern in der engen Tabelle in einer Zeile."""
    for breite, hoehe, touch in ((768, 1024, True), (1280, 900, False)):
        s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/materialablage/ordner/{ids['gid']}", warten=0.5)
            s.ruhe(1.0)
            ohne_angebot(s)
            assert da(s, "document.querySelector('#mat-inhalt table.mat-artikel')"), breite
            o = s.js("""(() => ({ erste: document.querySelector('h1, h2, h3, h4').tagName,
              filterTitel: document.querySelector('#mat-filter-titel').tagName,
              nummern: [...document.querySelectorAll('#mat-inhalt .mat-nr')].filter((e) => e.getClientRects().length).map((e) => e.getClientRects().length) }))()""")
            assert o["erste"] == "H1" and o["filterTitel"] == "P", o
            assert o["nummern"] and all(n == 1 for n in o["nummern"]), o
            assert not waagerecht(s), breite
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


def lebensdauer_psa(u):
    """F54, F55: Lebensdauer (Material-Verwaltung) und Meine PSA (Mitglied mit Modulzugang) ohne markierten Reiter, mit
    Brotkrume „Übersicht / …“; die Rechenregel als Satz, die Formel im „i“."""
    for rolle, pfad, name in (("matverwaltung", "/materialablage/lebensdauer", "Lebensdauer"), ("mitglied", "/materialablage/meine-psa", "Meine PSA")):
        s = u.seite(rolle, 1280, 900, False, angebot=False)
        try:
            s.oeffnen(pfad, warten=0.5)
            ohne_angebot(s)
            assert da(s, "document.querySelector('#mat-inhalt h1')"), pfad
            z = s.js("""(() => ({ aktiv: document.querySelectorAll('.mat-nav a.aktiv').length,
              pfad: (document.querySelector('#mat-inhalt .mat-pfad') || {}).textContent || '',
              satz: (() => { const p = document.querySelector('.mat-ld-seite > p.help'); if (!p) return '';
                const k = p.cloneNode(true); k.querySelectorAll('.info').forEach((e) => e.remove()); return k.textContent; })(),
              info: (document.querySelector('.mat-ld-seite > p.help .info') || {}).textContent || '' }))()""")
            assert z["aktiv"] == 0 and z["pfad"].replace("\n", " ").split("←")[0].split() == ["Übersicht", "/", *name.split()], z
            if rolle == "matverwaltung":
                assert z["satz"].startswith("Jede Prüfung nennt, wie oft") and "÷" not in z["satz"] and "÷" in z["info"], z
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        ids = aufbauen(u)
        formulare_liste(u, ids)
        print("F16/F36 Prüfformulare bestanden.")
        platzhalter(u, ids)
        print("Befund 1 Platzhalter bestanden.")
        burger_platz(u, ids)
        print("F21 „☰“ bestanden.")
        pruefungen_link(u, ids)
        print("F32 Freigaben vergeben bestanden.")
        durchgang(u, ids)
        print("F33 Durchgang bestanden.")
        sortierung(u, ids)
        print("F35 Sortierung bestanden.")
        artikel_telefon(u, ids)
        print("F37/F38/F40/F53 Artikel bestanden.")
        ordner_ansicht(u, ids)
        print("F40/F46 Ordner bestanden.")
        lebensdauer_psa(u)
        print("F54/F55 Lebensdauer und Meine PSA bestanden.")
        uebersicht_weiter(u, ids)
        print("F34/F56 Übersicht bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_standard_n()
    test_browser()
    print(json.dumps({"ok": True}))
