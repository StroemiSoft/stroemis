"""Maßnahmenplan nach Critique und Audit vom 04.12.2026, Schlussphase „Feinschliff“:
python tests/test_plan_p5_polish.py  oder  pytest tests/test_plan_p5_polish.py

1  Strömipedia „Duplizieren“: Ist die erste Zeile die Titelzeile „# X“, heißt sie in der Kopie „# X (Kopie)“ wie der Titel
   (vorher zwei Überschriften, und der Editor nannte die Kopie beim ersten Speichern still wieder „X“). Auszeichnungen und
   schließende Rauten bleiben; eine andere erste Zeile bleibt, wie sie ist.
2  Riegenkarten: Alternativtext und Titel der Bilder eines Versuchs „Bild n von m“ bzw. „Video n von m“ – nie der
   Dateiname (wie bildAlt der Ankerplätze); ebenso der Name des ✕ und die Großansicht.
3  Materialablage: Fließtext ohne Kasten (.help, p.small, p.muted, Fußsätze des Jahresberichts, Grund eines ausgegrauten
   Knopfs, Zeile der Recherche) höchstens etwa 70 Zeichen je Zeile (--zeilenbreite) – gemessen bei 1280 px, „vorher“ mit
   der alten Regel (100ch) als Stilblatt darübergelegt. Hinweiskästen bleiben über die ganze Breite.
4  Ordner am Telefon: „alle auswählen“ und „Sortieren nach“ in EINER Zeile über den Karten (wie „Filter“ auf „Prüfungen“);
   die Auswahl bleibt dabei lesbar breit – auch auf „Prüfungen“ nach einer Sortierung (vorher 24 px).
5  Führung (einfuehrung.js, leisteBei): Eine klebende Tabellenzelle (erste Spalte) zählt nicht als Leiste; eine echte
   klebende Leiste weiter.
6  Übung Materialablage: Am Telefon nennt der Schritt „Prüfdurchgang anlegen“ das Menü „Mehr“ statt „Prüfdurchgänge“.
Aus dem Durchgang: Startseite „Zu erledigen“ mit rechtsbündiger Zahlenspalte wie die Kacheln (--ziffern); im Prüfdurchgang am
   Telefon trennt ein zu langes Wort der Zahlenkacheln (hyphens); im Panel der Karte steht kein „·“ allein am Zeilenende.

Browser: Chromium über tests/einfuehrung_browser.Umgebung (1280 × 900 Maus, 360 × 780 Touch); keine Konsolenfehler, kein
waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"X-Requested-With": "XMLHttpRequest"}
API = "/api/material"
GRENZE = 78                      # wie tests/test_plan_p4_rest.py: 55ch ergeben gemessen höchstens rund 70–75 Zeichen


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    # 2: ein Name für Alternativtext, Titel, ✕ und Großansicht – nie original_name.
    rk = lies("app/static/js/pruefungen.js")
    assert 'const medienName = (m, i, n) => `${m.kind === "video" ? "Video" : "Bild"} ${i + 1} von ${n}`;' in rk
    kacheln = rk[rk.index("function medienGridHtml("):rk.index("function openLightbox(")]
    # Titel und Alternativtext; das ✕ auf der Kachel ist seit Plan Phase 5d (F26) entfallen – gelöscht wird im Leuchtkasten.
    assert "original_name" not in kacheln and kacheln.count("medienName(m, i, medien.length)") == 2, kacheln
    gross = rk[rk.index("function renderLightbox("):]
    gross = gross[:gross.index("lb.tabIndex")]
    assert 'alt="${esc(medienName(m, i, medien.length))}"' in gross and 'alt="${esc(m.original_name' not in gross
    assert not re.search(r'(alt|title)="\$\{esc\(m\.original_name', rk)
    # 3: eine Breite für Fließtext in der Materialablage; das Journal (Liste mit Tabelle) bleibt.
    css = lies("app/material/static/material.css")
    ohne = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for regel in (":where(#mat-inhalt, #mat-side) :is(.help, p.small, p.muted, .mat-bericht-fuss):not(.notice, .notice *) { max-width: var(--zeilenbreite); }",
                  ".mat-knopfgrund { margin: 0 0 6px; font-size: var(--fs-klein); color: var(--anthrazit); max-width: var(--zeilenbreite); }",
                  ".mat-recherche-zeile > span { max-width: var(--zeilenbreite); }",
                  ".mat-journal > li { max-width: 90ch; }"):
        assert regel in ohne, regel
    assert "100ch" not in ohne
    # 4: „Sortieren nach“ und Auswahl als Gruppe; die Regeln für die Zeile über den Karten gelten für Ordner und Prüfungen.
    js = lies("app/material/static/material.js")
    assert ('<div class="mat-sortwahl"><span class="mat-sortwahl-feld"><label for="mat-sortwahl">Sortieren nach</label>' in js
            and "</select></span>${richtung}</div>" in js)
    for regel in (".mat-kartenkopf { align-items: flex-start; column-gap: 10px; }",
                  ".mat-kartenkopf > :is(.mat-filterklappe-knopf, .mat-alle-feld) { flex: none; }",
                  ".mat-kartenkopf .mat-sortwahl select { flex: 1 1 auto; min-width: 6.5em; }",
                  ".mat-kartenkopf:has(> .mat-alle-feld):has(.mat-sortrichtung) .mat-sortwahl { flex-basis: auto; }"):
        assert regel in css, regel
    assert ".mat-kartenkopf:has(> .mat-filterklappe-knopf) .mat-sortwahl select { flex: 0 1 auto; min-width: 0; }" not in css
    # 5: Tabellenzellen sind keine Leisten.
    ef = lies("app/static/js/einfuehrung.js")
    assert 'if (klebt(n) && !n.matches("th, td")) return n.getBoundingClientRect().height <= window.innerHeight / 2 ? n : null;' in ef
    # 6: die Übung nennt das Menü, das dasteht.
    ue = lies("app/static/js/uebung/material.js")
    assert 'steht dasselbe im Menü ${sichtbar(".page-head .mat-kopf-mehr") ? "„Mehr“" : "„Prüfdurchgänge“"}.' in ue
    # Durchgang: „Zu erledigen“ mit derselben Zahlenspalte wie die Kacheln. Die Zahlkacheln im Prüfdurchgang (hier
    # getrennt) gibt es seit Plan Phase 5c (F3) nicht mehr – die Zahlen stehen nur an den Filtern.
    st = lies("app/static/js/start.js")
    assert st.count("${ziffernStil(") == 2 and '<ul class="start-zeilen">' not in st, "Zahlenspalte"
    assert ".mat-rundenzahlen" not in css
    app_css = lies("app/static/css/app.css")
    assert ".seitenfuss.im-panel .fuss-punkt { display: none; }" in app_css
    print("Statisch bestanden.")


# --- 2. Dienst: Duplizieren ---------------------------------------------------------------------------------------------

def test_kopie_inhalt():
    from app.api_wiki import _kopie_inhalt
    from app.wiki_import import titel_aus
    faelle = [
        ("# Platzhalter\n\nText", "Platzhalter", "# Platzhalter (Kopie)\n\nText"),
        ("\n\n# Platzhalter\nText", "Platzhalter", "\n\n# Platzhalter (Kopie)\nText"),
        ("# **Platzhalter** ##\n\nText", "Platzhalter", "# **Platzhalter** (Kopie) ##\n\nText"),
        ("# Platzhalter", "Platzhalter", "# Platzhalter (Kopie)"),
        ("#  platzhalter  \nText", "Platzhalter", "#  platzhalter (Kopie)  \nText"),
        # Bleibt: erste Zeile ist eine andere Überschrift, keine Überschrift, eine tiefere Überschrift, leer.
        ("# Anderer Titel\n\nText", "Platzhalter", "# Anderer Titel\n\nText"),
        ("Text ohne Titelzeile\n# Platzhalter", "Platzhalter", "Text ohne Titelzeile\n# Platzhalter"),
        ("## Platzhalter\n\nText", "Platzhalter", "## Platzhalter\n\nText"),
        ("", "Platzhalter", ""),
        (None, "Platzhalter", ""),
    ]
    for inhalt, titel, soll in faelle:
        assert _kopie_inhalt(inhalt, titel) == soll, (inhalt, _kopie_inhalt(inhalt, titel))
    # Die neue Titelzeile ergibt genau den Titel der Kopie – der Editor benennt sie nicht mehr um.
    for inhalt, titel, _ in faelle[:5]:
        assert titel_aus(_kopie_inhalt(inhalt, titel).lstrip("\n")).casefold() == f"{titel} (Kopie)".casefold()
    print("Inhalt der Kopie bestanden.")


def test_duplizieren():
    from test_material import make_app
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = app.test_client()
        assert c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        r = c.post("/api/wiki/pages", json={"title": "Platzhalter-Seite", "content": "# Platzhalter-Seite\n\nPlatzhaltertext."})
        assert r.status_code == 201, r.get_json()
        orig = r.json["page"]
        r = c.post(f"/api/wiki/pages/{orig['id']}/duplicate", json={})
        assert r.status_code == 201, r.get_json()
        kopie = c.get(f"/api/wiki/pages/{r.json['page']['slug']}").json["page"]
        assert kopie["title"] == "Platzhalter-Seite (Kopie)", kopie["title"]
        assert kopie["content"] == "# Platzhalter-Seite (Kopie)\n\nPlatzhaltertext.", kopie["content"]
        # Auch die erste Fassung im Verlauf trägt die neue Titelzeile; das Original bleibt unverändert.
        fassungen = c.get(f"/api/wiki/pages/{kopie['id']}/revisions").json["revisions"]
        assert len(fassungen) == 1, fassungen
        f = c.get(f"/api/wiki/revisions/{fassungen[0]['id']}").json["revision"]
        assert f["content"].startswith("# Platzhalter-Seite (Kopie)\n") and f["title"] == "Platzhalter-Seite (Kopie)", f
        assert c.get(f"/api/wiki/pages/{orig['slug']}").json["page"]["content"] == "# Platzhalter-Seite\n\nPlatzhaltertext."
        # Eine Kopie der Kopie: „(Kopie) (Kopie)“ in Titel und Titelzeile.
        r = c.post(f"/api/wiki/pages/{kopie['id']}/duplicate", json={})
        assert r.status_code == 201, r.get_json()
        k2 = c.get(f"/api/wiki/pages/{r.json['page']['slug']}").json["page"]
        assert k2["title"] == "Platzhalter-Seite (Kopie) (Kopie)" and k2["content"].startswith("# Platzhalter-Seite (Kopie) (Kopie)\n"), k2
    print("Duplizieren bestanden.")


# --- 3. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth")


def riegen_medien(u):
    """Ein Versuch mit zwei Bildern; im Bewertungsdialog und in der Großansicht „Bild n von 2“, nie der Dateiname."""
    from test_material import jpeg
    lid = u.sql("SELECT id FROM pruef_lehrgaenge WHERE titel = 'Übung Platzhalter'")[0]["id"]
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"name": "Platzhalter", "vorname": "Person"})
    assert r.status_code == 201, r.get_json()
    tid = r.json["teilnehmer"]["id"]
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": "Platzhalter-Leistung"})
    assert r.status_code == 201, r.get_json()
    leid = r.json["leistung"]["id"]
    r = u.adm.post(f"/api/pruefungen/teilnehmer/{tid}/leistungen/{leid}/versuche", json={"ergebnis": "bestanden", "kommentar": ""})
    assert r.status_code == 201, r.get_json()
    vid = r.json["versuch"]["id"]
    r = u.adm.post(f"/api/pruefungen/versuche/{vid}/medien", data={"files": [(jpeg(), "IMG_Platzhalter_1.jpg"), (jpeg(), "Platzhalter-2.jpg")]},
                   headers=H, content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    s = u.seite("leitung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=1.0)
        s.ruhe(1.0)
        ohne_angebot(s)
        zelle = f'[data-act=zelle][data-tid="{tid}"][data-lid="{leid}"]'
        assert da(s, f"document.querySelector('{zelle}')"), "Zelle"
        assert s.klick(zelle) is None
        assert da(s, "document.querySelectorAll('dialog[open] .medium img').length === 2"), "Medien im Dialog"
        kacheln = s.js("[...document.querySelectorAll('dialog[open] .medium')].map((b) => [b.title, b.querySelector('img').alt])")
        assert kacheln == [["Bild 1 von 2", "Bild 1 von 2"], ["Bild 2 von 2", "Bild 2 von 2"]], kacheln
        weg = s.js("[...document.querySelectorAll('dialog[open] .medium-weg')].map((b) => b.getAttribute('aria-label'))")
        assert weg in ([], ["Bild 1 von 2 löschen", "Bild 2 von 2 löschen"]), weg
        assert s.klick('dialog[open] .medium[data-i="1"]') is None
        assert da(s, "document.querySelector('#lightbox[open] .lb-img img')"), "Großansicht"
        gross = s.js("[document.querySelector('#lightbox .lb-img img').alt, document.querySelector('#lightbox .lb-side h2').textContent]")
        assert gross == ["Bild 2 von 2", "Bild 2 von 2"], gross
        alle = s.js("[...document.querySelectorAll('[alt], [title], [aria-label]')].map((e) => [e.getAttribute('alt'), e.getAttribute('title'), e.getAttribute('aria-label')].join('|')).join(' ')")
        assert "Platzhalter_1.jpg" not in alle and "Platzhalter-2.jpg" not in alle, alle
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


# Zeichen je Zeile (wie tests/test_plan_p4_rest.py) und die alten Regeln der Materialablage als Stilblatt.
ALT = """:where(#mat-inhalt, #mat-side) :is(.help, p.small, p.muted, .mat-bericht-fuss):not(.notice, .notice *), .mat-knopfgrund,
.mat-recherche-zeile > span { max-width: 100ch !important; }"""
TEXTE = ["#mat-inhalt .help", "#mat-inhalt p.small", "#mat-inhalt p.muted", "#mat-inhalt .mat-knopfgrund"]


def zeilenbreite(u, ids):
    from test_plan_p4_rest import ZEILEN
    seiten = [("materialwart", "/materialablage/pruefungen", "document.querySelector('#pr-liste table, #pr-liste .leerzustand')"),
              ("materialwart", "/materialablage/meine-psa", "document.querySelector('#mat-inhalt h1')"),
              ("matverwaltung", "/materialablage/lebensdauer", "document.querySelector('#mat-inhalt h1')"),
              ("matverwaltung", "/materialablage/katalog/formulare", "document.querySelector('#mat-inhalt h1')")]
    bericht = []
    for rolle, pfad, warten in seiten:
        s = u.seite(rolle, 1280, 900, False, angebot=False)
        try:
            s.oeffnen(pfad, warten=1.0)
            s.ruhe(1.0)
            ohne_angebot(s)
            assert da(s, warten), pfad
            s.b.warten(0.4)
            nachher = s.js(f"({ZEILEN})({json.dumps(TEXTE)})")
            s.js(f"(() => {{ const st = document.createElement('style'); st.textContent = {json.dumps(ALT)}; document.head.append(st); return true; }})()")
            vorher = s.js(f"({ZEILEN})({json.dumps(TEXTE)})")
            assert nachher, (pfad, "nichts gemessen")
            for sel, n in nachher.items():
                bericht.append((pfad, sel, vorher.get(sel), n))
                assert n <= GRENZE, (pfad, sel, n)
            assert not waagerecht(s), pfad
            s.sammeln()
            assert not s.fehler, (pfad, s.fehler)
        finally:
            s.schliessen()
    for pfad, sel, v, n in bericht:
        print(f"  {pfad}: {sel} vorher {v}, nachher {n} Zeichen")
    # Wenigstens ein langer Hilfetext stand vorher über 100 Zeichen breit.
    assert max(v or 0 for _p, _s, v, _n in bericht) > 100, bericht
    return bericht


KOPF = r"""(() => { const k = document.querySelector('#mat-inhalt .mat-kartenkopf');
  if (!k || !k.getClientRects().length) return null;
  k.scrollIntoView({ block: 'center' });
  const r = (sel) => { const e = k.querySelector(sel); if (!e || !e.getClientRects().length) return null;
    const q = e.getBoundingClientRect(); return { o: q.top, u: q.bottom, l: q.left, r: q.right, w: q.width, h: q.height }; };
  return { vorn: r(':scope > .mat-alle-feld') || r(':scope > .mat-filterklappe-knopf'), wahl: r('.mat-sortwahl select'),
           richtung: r('.mat-sortrichtung'), kopf: r(':scope > .mat-sortwahl'), wert: k.querySelector('select').value,
           breite: k.getBoundingClientRect().right }; })()"""


def kartenkopf(u, ids):
    """360 × 780 Touch: Ordner – „alle auswählen“ und „Sortieren nach“ in einer Zeile, Auswahl ≥ 100 px; sortiert rücken
    Auswahl und Richtung darunter. Prüfungen – „Filter“ und Auswahl in einer Zeile, auch sortiert (Auswahl lesbar breit,
    vorher 24 px), die Richtung darunter. Tippflächen 44 px."""
    s = u.seite("materialwart", 360, 780, True, angebot=False)
    try:
        s.oeffnen(f"/materialablage/ordner/{ids['gid']}", warten=1.0)
        s.ruhe(1.0)
        ohne_angebot(s)
        assert da(s, "document.querySelector('#mat-inhalt .mat-kartenkopf .mat-alle-feld')"), "Ordner"
        k = s.js(KOPF)
        assert k and k["vorn"] and k["wahl"], k
        # eine Zeile: Auswahl und „alle auswählen“ überlappen senkrecht; die Auswahl rechts daneben
        assert k["wahl"]["o"] < k["vorn"]["u"] and k["vorn"]["o"] < k["wahl"]["u"] and k["wahl"]["l"] >= k["vorn"]["r"], k
        assert k["wahl"]["w"] >= 100 and k["wahl"]["h"] >= 44 and k["vorn"]["h"] >= 44 and k["wahl"]["r"] <= k["breite"] + 0.5, k
        assert s.waehlen("#mat-sortwahl", "faellig") is None
        assert da(s, "document.querySelector('#mat-sortwahl') && document.querySelector('#mat-sortwahl').value === 'faellig' && document.querySelector('.mat-kartenkopf .mat-sortrichtung')"), "sortiert"
        k = s.js(KOPF)
        assert k["kopf"]["o"] >= k["vorn"]["u"] - 0.5 and k["wahl"]["w"] >= 140 and k["richtung"]["h"] >= 44, k
        assert not waagerecht(s)
        s.oeffnen("/materialablage/pruefungen", warten=1.0)
        s.ruhe(1.0)
        ohne_angebot(s)
        assert da(s, "document.querySelector('#mat-inhalt .mat-kartenkopf .mat-filterklappe-knopf')"), "Prüfungen"
        for wert in ("", "faellig"):
            if wert:
                assert s.waehlen("#mat-sortwahl", wert) is None
                assert da(s, "document.querySelector('#mat-sortwahl').value === 'faellig' && document.querySelector('.mat-kartenkopf .mat-sortrichtung')"), "sortiert"
            k = s.js(KOPF)
            assert k["wahl"]["o"] < k["vorn"]["u"] and k["vorn"]["o"] < k["wahl"]["u"], (wert, k)
            assert k["wahl"]["w"] >= 140 and k["wahl"]["r"] <= k["breite"] + 0.5, (wert, k)
            if wert:
                assert k["richtung"]["o"] >= k["wahl"]["u"] - 0.5 and k["richtung"]["h"] >= 44, k
        assert not waagerecht(s)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Am Rechner steht „alle auswählen“ im Tabellenkopf, nicht über der Tabelle.
    s = u.seite("materialwart", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/ordner/{ids['gid']}", warten=1.0)
        assert da(s, "document.querySelector('#mat-inhalt table.mat-artikel')"), "Ordner 1280"
        k = s.js(KOPF)
        assert k is None or k["vorn"] is None, k
    finally:
        s.schliessen()


# Ein Rahmen mit Tabelle, deren erste Spalte klebt (wie die Riegenkarten), darüber eine klebende Leiste; das Ziel steht in
# der ersten Spalte einer Zeile weiter unten.
AUFBAU = r"""(() => {
  document.querySelector('#p5-probe')?.remove();
  const d = document.createElement('div'); d.id = 'p5-probe';
  d.innerHTML = `<div id="p5-leiste" style="position: sticky; top: 0; height: 40px; background: #fff; z-index: 5">Leiste</div>
    <div style="overflow-x: auto"><table style="border-collapse: separate; width: 2000px"><tbody>${Array.from({ length: 40 }, (_, i) =>
      `<tr style="height: 40px"><th scope="row" style="position: sticky; left: 0; background: #fff; width: 200px">
        <button type="button" id="p5-z${i}" style="width: 180px">Platzhalter ${i}</button></th><td>Zelle</td></tr>`).join('')}</tbody></table></div>`;
  document.body.prepend(d);
  window.scrollTo(0, 0);
  document.querySelector('#p5-z20').scrollIntoView({ block: 'end' });
  return true; })()"""


def leiste(u):
    ef = lies("app/static/js/einfuehrung.js")
    quelle = ef[ef.index("  const klebt = (n) =>"):ef.index("  function freieFlaeche(el) {")]
    alt = quelle.replace('if (klebt(n) && !n.matches("th, td")) return', "if (klebt(n)) return")
    assert alt != quelle
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/", warten=0.5)
        assert s.js(AUFBAU)
        probe = r"""((quelle) => { const leisteBei = new Function(quelle + '; return leisteBei;')();
          const ziel = document.querySelector('#p5-z20'), r = ziel.getBoundingClientRect(), x = r.left + r.width / 2;
          const oben = leisteBei(ziel, x, 1), mitte = leisteBei(ziel, x, 60);
          return [oben ? oben.id || oben.tagName : null, mitte ? mitte.id || mitte.tagName : null, r.top > 100]; })"""
        neu = s.js(f"({probe})({json.dumps(quelle)})")
        vorher = s.js(f"({probe})({json.dumps(alt)})")
        # Oben im Fenster liegt die klebende Leiste (eine Leiste), darunter klebende Zellen anderer Zeilen (keine Leiste).
        assert neu == ["p5-leiste", None, True], neu
        assert vorher == ["p5-leiste", "TH", True], vorher           # Gegenprobe: so fand das Ziel nie Platz
    finally:
        s.schliessen()


def uebung_text(u):
    """Übung Materialwart, Ablauf „Prüfdurchgang“: am Telefon „Mehr“, am Rechner „Prüfdurchgänge“."""
    for breite, hoehe, touch, menue in ((360, 780, True, "„Mehr“"), (1280, 900, False, "„Prüfdurchgänge“")):
        s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(u.adresse("material", "materialwart", 0), warten=1.0)
            ablauf = s.warte("window.S && S.einfuehrung && S.einfuehrung.teile('material').materialwart"
                             " && S.einfuehrung.teile('material').materialwart.ablaeufe.findIndex((a) => a.titel === 'Prüfdurchgang') + 1", 15)
            assert ablauf, "Ablauf „Prüfdurchgang“"
            s.oeffnen(u.adresse("material", "materialwart", ablauf - 1), warten=1.0)
            text = s.warte("document.querySelector('.fuehrung-blase:not([hidden])') && /Prüfdurchgang/.test(document.querySelector('.fuehrung-blase').textContent) && document.querySelector('.fuehrung-blase').textContent", 15)
            assert text and f"steht dasselbe im Menü {menue}." in text, (breite, text)
        finally:
            s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    from mat_welt import plan_aufbau as aufbauen
    with Umgebung() as u:
        riegen_medien(u)
        print("2 Riegenkarten-Medien bestanden.")
        ids = aufbauen(u)
        zeilenbreite(u, ids)
        print("3 Zeilenbreite bestanden.")
        kartenkopf(u, ids)
        print("4 Zeile über den Karten bestanden.")
        leiste(u)
        print("5 Leiste der Führung bestanden.")
        uebung_text(u)
        print("6 Übungstext bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_kopie_inhalt()
    test_duplizieren()
    test_browser()
    print(json.dumps({"ok": True}))
