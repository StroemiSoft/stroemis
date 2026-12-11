"""UI/UX-Audit, Abschnitt GT „Texte und Begriffe“ (11.12.2026):  python tests/test_ux_gt_texte.py  oder
pytest tests/test_ux_gt_texte.py

Was die Oberfläche sagt, in allen Modulen gleich (Entscheidungen des Nutzers vom 11.12.2026, „für alles a“):

  TX-03  Zahlen und Dateigrößen mit Dezimalkomma (S.zahl, S.groesse, S.groesseMb in common.js) – Verlauf der Strömipedia
         „2,7 kB“ statt „2.8 kB“, „leer“ statt „0.0 kB“.
  TX-04  Prüfformular-Version nie aktiviert: in Liste und Detail „Entwurf“; im Reiter „Version n“ wie in der h1 (TX-20).
  TX-09  Filter wie Reiter: Wort groß, Zahl ohne Klammer als graue Marke („Offen 17“).
  TX-10  Prüfart groß in h1 und Reiter („Periodische Prüfung …“); TX-11 Auswahlwerte groß („Persönlich“), Statusmarken
         klein.
  TX-12  „Prüfdurchgang beenden“; TX-15 „Kopie anlegen“; TX-16 „‹ Zurück“ / „Weiter ›“; TX-19 „anzeigen“.
  TX-20  Titel = h1 (Passwort zurücksetzen, Profil); TX-21 Meldungen ohne Text vom Server sagen, was zu tun ist (404,
         502), Bitte-Formeln in du-Form; TX-22 „Ansprechperson“; TX-26 „Protokoll der globalen Suche“, Riegenkarten „Importieren“.
  RK-11  Anlege-Knöpfe nach der Knopfregel („Seite anlegen“, am Telefon „+ Seite“), Dialogfuß beim Anlegen „Anlegen“.

Nachbesserung Runde 1 (Prüfberichte GT): Grenzen von S.groesse ohne „1.022 kB“ und mit „1,0 GB“ (GT-B04, GT-A06),
Platzhalter der Riegenkarten-Personensuche passt am Telefon (GT-B02), Satz „Gefiltert: Status …“ im Ordner wie der Filter
(GT-B01, GT-A03), Grund der Aussonderung im Detail wie im Dialog (GT-B03), abgelöste, nie benutzte Formularversion
„inaktiv“ (GT-A02).

Schnittstelle und HTML über den Testclient, alles Übrige im Browser (tests/einfuehrung_browser.Umgebung, Chromium; ohne
Chromium „übersprungen“ mit rc 0). Alles Platzhalter."""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (
    durchgang,
    festschreiben,
    formular_neu,
    freigeben,
    katalog_grund,
    neuer_artikel,
    ordner,
    pool_neu,
    pruefung_festschreiben,
    sperren,
    starten,
    unterschrift_hinterlegen,
)

H = {"X-Requested-With": "XMLHttpRequest"}


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def wert(s, ausdruck):
    return json.loads(s.js(f"JSON.stringify({ausdruck})"))


def angebot_weg(s):
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
        s.warte("!document.querySelector('#einf-nicht-jetzt')", 5)


def ohne_fehler(s):
    s.sammeln()
    fehler = [f for f in s.fehler if "favicon" not in f and "/gibt-es-nicht" not in f and "404" not in f]
    assert not fehler, fehler


# --- 1. Ohne Browser ----------------------------------------------------------------------------------------------------

def test_titel_und_meldungen():
    """TX-20, TX-21, TX-26: Titel = h1, Bitte-Formel in du-Form, Abschnitt der Leitstelle."""
    from mat_welt import make_app
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = app.test_client()
        html = c.get("/forgot").get_data(as_text=True)
        assert "<title>Passwort zurücksetzen – strömis.de</title>" in html and "<h1>Passwort zurücksetzen</h1>" in html
        assert c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        html = c.get("/profil").get_data(as_text=True)
        assert "<title>Profil – strömis.de</title>" in html and "<h1>Profil</h1>" in html, re.findall(r"<h1>.*?</h1>", html)
        html = c.get("/leitstelle").get_data(as_text=True)
        assert "<summary>Protokoll der globalen Suche</summary>" in html and "Globale Suchen" not in html
        # Zu viele Fehlversuche: ein Satz in du-Form mit dem nächsten Schritt.
        f = app.test_client()
        for _ in range(12):
            r = f.post("/api/auth/login", json={"email": "platzhalter@example.org", "password": "falsch"}, headers=H)
        assert r.status_code == 429, r.get_json()
        assert r.get_json()["error"] == ("Zu viele Fehlversuche. Versuch es in einer Viertelstunde noch einmal oder setz "
                                         "das Passwort zurück."), r.get_json()


# --- 2. Browser ---------------------------------------------------------------------------------------------------------

def aufbauen(u):
    """Strömipedia: eine Seite mit drei Fassungen. Riegenkarten: ein Lehrgang des Redakteurs. Ankerplätze: ein Album mit
    Ansprechperson. Materialablage in „Übung Gliederung“: 54 neue Gurte (zwei Seiten „Prüfungen“), einer zweimal geprüft
    (Eingangsprüfung, dann periodisch), einer verloren und ausgesondert, ein persönlicher Ordner mit einem Gurt im offenen
    Prüfdurchgang; dazu ein nie aktiviertes Prüfformular und ein aktiviertes, wieder abgelöstes."""
    from einfuehrung_browser import PASSWORT, mail
    x = {}
    # Strömipedia
    red = u._anmelden(mail("redakteur"), PASSWORT)
    r = red.post("/api/wiki/pages", json={"title": "Platzhalter Größen", "content": "# Platzhalter Größen\n\nKurz."}, headers=H)
    assert r.status_code == 201, r.get_json()
    x["seite"] = r.json["page"]
    for n in (1, 2):
        r = red.put(f"/api/wiki/pages/{x['seite']['id']}", headers=H, json={
            "title": "Platzhalter Größen", "content": "# Platzhalter Größen\n\n" + "Platzhaltertext. " * (120 * n)})
        assert r.status_code == 200, r.get_json()
    # Riegenkarten
    r = red.post("/api/pruefungen/lehrgaenge", headers=H, json={"titel": "Platzhalter Lehrgang GT", "status": "laufend",
                                                                "ausbilder": [{"user_id": u.ids["redakteur"],
                                                                               "funktion": "Platzhalter", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    # Ankerplätze
    r = red.post("/api/albums", headers=H, json={"title": "Platzhalter Album GT", "category": "seil",
                                                 "contact_name": "Platzhalter Person"})
    assert r.status_code == 201, r.get_json()
    x["album"] = r.json["album"]["id"]
    # Materialablage
    ids = katalog_grund(u.adm)
    formular_neu(u.adm, {"kategorie_id": ids["gurte"]}, "Platzhalter-Formular", [{"text": "Platzhalter Band", "art": "yesno", "soll": "ja"}])
    _, x["entwurf"] = pool_neu(u.adm, ids["karabiner"], "Platzhalter-Entwurf", aktivieren=False)
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    x["gid"] = gid
    # Aktiviert, dann abgelöst, nie benutzt: „inaktiv“, nicht „Entwurf“ (GT-A02).
    _, x["abgeloest"] = pool_neu(u.adm, ids["karabiner"], "Platzhalter-Abgelöst")
    r = u.adm.post(f"/api/material/formulare/{x['abgeloest']}/deaktivieren", json={})
    assert r.status_code == 200, r.get_json()
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, gid, u.ids["pruefer"], recht)
    unterschrift_hinterlegen(u.app, u.ids["pruefer"])
    p = u._anmelden(mail("pruefer"), PASSWORT)
    gurte = [neuer_artikel(u.adm, ids["gurt"], gid, serial_no=f"PH-GT-{n:02d}", manufactured_on="2025-01")["id"] for n in range(54)]
    pruefung_festschreiben(p, gurte[0])
    # Ein verlorener Gurt, vom Materialwart als „irreparabel“ ausgesondert (GT-B03).
    sperren(p, gurte[1], "verlust")
    unterschrift_hinterlegen(u.app, u.ids["materialwart"])
    w = u._anmelden(mail("materialwart"), PASSWORT)
    r = w.post(f"/api/material/artikel/{gurte[1]}/aussondern", json={"grund": "irreparabel"})
    assert r.status_code == 200, r.get_json()
    x["aussonderung"] = r.json["aussonderung"]
    r = starten(p, gurte[0], art="periodisch")
    assert r.status_code in (200, 201), r.get_json()
    pr = r.json["pruefung"]
    x["pruefung"] = pr["id"]
    r = festschreiben(p, pr["id"], ergebnis="einsatzbereit", maengel_gesehen=[m["id"] for m in pr["maengel"]])
    assert r.status_code == 200, r.get_json()
    art = u.sql("SELECT kind FROM mat_inspection WHERE id = ?", (x["pruefung"],))[0]["kind"]
    assert art == "periodisch", art
    # Der Prüfdurchgang läuft über den persönlichen Ordner mit einem Gurt – die übrigen bleiben fällig auf „Prüfungen“.
    x["persoenlich"] = ordner(u.adm, gid, "Platzhalter Person GT", kind="persoenlich")
    neuer_artikel(u.adm, ids["gurt"], x["persoenlich"], serial_no="PH-GT-P", manufactured_on="2025-01")
    x["durchgang"] = durchgang(u.adm, x["persoenlich"], "Platzhalter-Durchgang GT")
    return x


def hilfen(u):
    """TX-03 und TX-21: die gemeinsamen Formatierer und der Ersatztext von S.api."""
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/", warten=0.5)
        assert da(s, "window.S && S.groesse", 15)
        g = wert(s, """[S.groesse(0), S.groesse(100), S.groesse(2867), S.groesse(10240), S.groesse(499712),
          S.groesse(3 * 1048576 + 104858), S.groesse(2.5 * 1073741824), S.zahl(1234.5, 1), S.zahl(1234.5, 1, { gruppen: false }),
          S.zahl(57.5, 1), S.groesseMb(500), S.groesseMb(2048), S.groesseMb(1536)]""")
        assert g == ["leer", "0,1 kB", "2,8 kB", "10 kB", "488 kB", "3,1 MB", "2,5 GB", "1.234,5", "1234,5", "57,5",
                     "500 MB", "2 GB", "1,5 GB"], g
        # Grenzen (GT-B04, GT-A06): nie vierstellig mit Tausenderpunkt („1.022 kB“, „1.024,0 MB“), die Grenze rundet wie
        # die Anzeige.
        g = wert(s, """[S.groesse(1022976), S.groesse(1023488), S.groesse(1047000), S.groesse(1048000), S.groesse(1048575),
          S.groesse(1048576), S.groesse(999.94 * 1048576), S.groesse(1073741823), S.groesse(1073741824), S.groesseMb(1000)]""")
        assert g == ["999 kB", "1,0 MB", "1,0 MB", "1,0 MB", "1,0 MB", "1,0 MB", "999,9 MB", "1,0 GB", "1,0 GB", "1000 MB"], g
        s.js("S.api('/gibt-es-nicht').catch((e) => { window.__fehler = e.message; }); true")
        assert da(s, "window.__fehler", 10)
        assert s.js("window.__fehler") == "Das hat nicht geklappt (Fehler 404). Lade die Seite neu und versuch es noch einmal."
        # Ein Proxy antwortet mit 502 und HTML (Server neu gestartet) – fetch für diesen Aufruf ersetzt.
        s.js("""(() => { const echt = window.fetch; window.fetch = () => Promise.resolve(new Response('<html></html>', { status: 502,
          headers: { 'Content-Type': 'text/html' } })); window.__fehler = null;
          S.api('/api/gibt-es-nicht').catch((e) => { window.__fehler = e.message; }).finally(() => { window.fetch = echt; }); return true; })()""")
        assert da(s, "window.__fehler", 10)
        assert s.js("window.__fehler") == "Der Server ist gerade nicht erreichbar (Fehler 502). Versuch es gleich noch einmal."
        ohne_fehler(s)
    finally:
        s.schliessen()


def stroemipedia(u, x):
    """RK-11, TX-15, TX-03, TX-09 in der Strömipedia."""
    slug = x["seite"]["slug"]
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{slug}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#btn-new-page') && document.querySelector('#pg-more')", 15)
        assert s.js("document.querySelector('#btn-new-page').innerText.trim()") == "Seite anlegen"
        s.js("document.querySelector('#pg-more').click(); true")
        assert da(s, "document.querySelector('[data-a=dup]')", 5)
        assert s.js("document.querySelector('[data-a=dup]').textContent.trim()") == "Kopie anlegen"
        s.js("document.querySelector('[data-a=history]').click(); true")
        assert da(s, "document.querySelectorAll('dialog[open] .rev-list li').length >= 3", 10)
        groessen = wert(s, "[...document.querySelectorAll('dialog[open] .rev-list li .muted')].map((e) => e.textContent.split(' · ')[1])")
        assert all(re.fullmatch(r"\d+(,\d)? kB", g) for g in groessen) and any("," in g for g in groessen), groessen
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')", 5)
        # Kommentare: Filter wie Reiter – „Offen“ und die Zahl als Marke, ohne Klammer.
        filt = wert(s, "[...document.querySelectorAll('[data-tab=open], [data-tab=done]')].map((b) => [b.firstChild.textContent.trim(), (b.querySelector('.reiter-zahl') || {}).textContent, b.textContent.includes('(')])")
        assert filt == [["Offen", "0", False], ["Erledigt", "0", False]], filt
        ohne_fehler(s)
    finally:
        s.schliessen()
    # Am Telefon: „+ Seite“ in der Schublade, „anlegen“ nur für Vorlesehilfen.
    s = u.seite("redakteur", 390, 844, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{slug}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#wiki-menu')", 15)
        s.js("document.querySelector('#wiki-menu').click(); true")
        assert da(s, "document.querySelector('#btn-new-page').getClientRects().length", 5)
        k = wert(s, """(() => { const k = document.querySelector('#btn-new-page'), r = k.getBoundingClientRect();
          return { plus: getComputedStyle(k.querySelector('.k-plus')).display, rest: k.querySelector('.k-anlegen').getBoundingClientRect().width,
            hoehe: r.height, name: k.textContent.replace(/\\s+/g, ' ').trim() }; })()""")
        assert k["plus"] == "inline" and k["rest"] <= 1 and k["name"] == "+ Seite anlegen" and k["hoehe"] >= 44, k
        ohne_fehler(s)
    finally:
        s.schliessen()


def riegenkarten(u):
    """TX-26, TX-15, RK-11 in den Riegenkarten."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/riegenkarten", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('[data-act=lg-import]') && document.querySelector('[data-act=lg-kopie]')", 15)
        assert s.js("document.querySelector('[data-act=lg-import]').textContent.trim()") == "Importieren"
        assert s.js("document.querySelector('[data-act=lg-kopie]').textContent.trim()") == "Kopie anlegen"
        s.js("document.querySelector('[data-act=lg-neu]').click(); true")
        assert da(s, "document.querySelector('dialog[open] #lg-save')", 10)
        assert wert(s, "[...document.querySelectorAll('dialog[open] .dlg-actions button')].map((b) => b.textContent.trim())") == ["Abbrechen", "Anlegen"]
        assert s.js("document.querySelector('dialog[open] h2').textContent.trim()") == "Lehrgang anlegen"
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')", 5)
        s.js("document.querySelector('[data-act=lg-kopie]').click(); true")
        assert da(s, "document.querySelector('dialog[open] #kp-go')", 10)
        assert s.js("document.querySelector('dialog[open] h2').textContent.trim()") == "Kopie des Lehrgangs anlegen"
        assert s.js("document.querySelector('dialog[open] #kp-go').textContent.trim()") == "Anlegen"
        s.taste()
        ohne_fehler(s)
    finally:
        s.schliessen()


def riegen_platzhalter(u):
    """GT-B02: Der Platzhalter der Personensuche im Dialog „Lehrgang anlegen“ passt am Telefon (360 px, Touch) ganz ins
    Feld; die Mindestlänge steht im Hilfetext darüber und im aria-label."""
    s = u.seite("redakteur", 360, 740, True, angebot=False)
    try:
        s.oeffnen("/riegenkarten", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('[data-act=lg-neu]')", 15)
        s.js("document.querySelector('[data-act=lg-neu]').click(); true")
        assert da(s, "document.querySelector('dialog[open] #ausb-plus')", 10)
        s.js("document.querySelector('dialog[open] #ausb-plus').click(); true")
        assert da(s, "document.querySelector('dialog[open] .ausb-suche')", 5)
        m = wert(s, """(() => { const e = document.querySelector('dialog[open] .ausb-suche'), cs = getComputedStyle(e);
          const c = document.createElement('canvas').getContext('2d');
          c.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
          const hilfe = [...document.querySelectorAll('dialog[open] p.help')].map((p) => p.textContent.replace(/\\s+/g, ' '));
          return { ph: e.placeholder, aria: e.getAttribute('aria-label'), text: c.measureText(e.placeholder).width,
            platz: e.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight),
            hilfe: hilfe.find((t) => t.includes('E-Mail-Adresse')) || '' }; })()""")
        assert m["ph"] == "Name oder E-Mail" and m["text"] <= m["platz"], m
        assert "(ab 2 Zeichen)" in m["hilfe"] and "ab 2 Zeichen" in m["aria"], m
        ohne_fehler(s)
    finally:
        s.schliessen()


def ankerplaetze(u, x):
    """TX-22: „Ansprechperson“ im Album."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/ankerplaetze#album={x['album']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "[...document.querySelectorAll('#panel h3')].length", 15)
        h3 = wert(s, "[...document.querySelectorAll('#panel h3')].map((e) => e.textContent.trim())")
        assert "Ansprechperson" in h3 and "Ansprechpartner" not in h3, h3
        ohne_fehler(s)
    finally:
        s.schliessen()


def materialablage(u, x, breite, hoehe, touch):
    """TX-10, TX-11, TX-09, TX-12, TX-16 (Materialwart) und TX-04 (Material-Verwaltung)."""
    s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen(f"/materialablage/pruefung/{x['pruefung']}", warten=0.5)
        assert da(s, "document.querySelector('main h1')", 15)
        assert s.js("document.querySelector('main h1').textContent.trim()").startswith("Periodische Prüfung PH-") or \
            s.js("document.querySelector('main h1').textContent.trim()").startswith("Periodische Prüfung M-"), s.js("document.querySelector('main h1').textContent")
        assert s.js("document.title").startswith("Periodische Prüfung "), s.js("document.title")
        s.oeffnen(f"/materialablage/ordner/{x['persoenlich']}", warten=0.5)
        assert da(s, "document.querySelector('main h1 .mat-art')", 15)
        assert s.js("document.querySelector('main h1 .mat-art').textContent") == "Persönlich"
        s.oeffnen(f"/materialablage/durchgang/{x['durchgang']}", warten=0.5)
        assert da(s, "document.querySelectorAll('.mat-dg-filter button').length >= 3", 15)
        chips = wert(s, "[...document.querySelectorAll('.mat-dg-filter button')].map((b) => [b.firstChild.textContent.replace('✓', '').trim(), (b.querySelector('.reiter-zahl') || {}).textContent || null, b.textContent.includes('(')])")
        assert chips[0] == ["Alle", "1", False] and ["Offen", "1", False] in chips, chips
        assert all(c[0][0].isupper() and c[1] is not None and not c[2] for c in chips), chips
        assert "Prüfdurchgang beenden" in wert(s, "[...document.querySelectorAll('main h2')].map((e) => e.textContent.trim())")
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        assert da(s, "document.querySelectorAll('.mat-seiten button').length === 2", 15)
        assert wert(s, "[...document.querySelectorAll('.mat-seiten button')].map((b) => b.textContent.trim())") == ["‹ Zurück", "Weiter ›"]
        filter_ = wert(s, "[...document.querySelectorAll('#pr-filter button')].map((b) => b.textContent.trim())")
        assert filter_ and all(f[0].isupper() for f in filter_), filter_
        # Satz „Gefiltert“ im Ordner schreibt den Status wie der Filter (GT-B01, GT-A03).
        s.oeffnen(f"/materialablage/ordner/{x['gid']}", warten=0.5)
        assert da(s, "document.querySelector('[data-act=filter][data-f=neu]')", 15)
        knopf = s.js("document.querySelector('[data-act=filter][data-f=neu] span').textContent.trim()")
        s.js("document.querySelector('[data-act=filter][data-f=neu]').click(); true")
        assert da(s, "document.querySelector('.mat-gefiltert')", 10)
        satz = s.js("document.querySelector('.mat-gefiltert').textContent.replace(/\\s+/g, ' ')")
        assert knopf[0].isupper() and f"Gefiltert: Status „{knopf}“" in satz, (knopf, satz)
        # Grund der Aussonderung im Detail wie im Dialog „Aussondern“ (GT-B03).
        s.oeffnen(f"/materialablage/pruefung/{x['aussonderung']}", warten=0.5)
        assert da(s, "document.querySelector('.mat-daten dt')", 15)
        grund = wert(s, "[...document.querySelectorAll('.mat-daten dt')].filter((d) => d.textContent.trim() === 'Grund').map((d) => d.nextElementSibling.textContent.trim())")
        assert grund == ["Irreparabel"], grund
        ohne_fehler(s)
    finally:
        s.schliessen()
    s = u.seite("matverwaltung", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen(f"/materialablage/katalog/formular/{x['entwurf']}", warten=0.5)
        assert da(s, "document.querySelector('main h1 .badge.grey + .badge.grey, main h1 .badge.grey')", 15)
        marken = wert(s, "[...document.querySelectorAll('main h1 .badge')].map((e) => e.textContent.trim())")
        assert marken[:2] == ["Version 1", "Entwurf"], marken
        assert " Version 1 – " in s.js("document.title"), s.js("document.title")
        s.oeffnen("/materialablage/katalog/formulare", warten=0.5)
        zeile = f"a[href='/materialablage/katalog/formular/{x['entwurf']}']"
        assert da(s, f"document.querySelector(\"{zeile}\")", 15)
        text = s.js(f"(document.querySelector(\"{zeile}\").closest('tr, li') || document.body).textContent")
        assert "Entwurf" in text and "inaktiv" not in text, text
        # Aktiviert, abgelöst, nie benutzt: in Liste und Detail „inaktiv“ (GT-A02).
        zeile = f"a[href='/materialablage/katalog/formular/{x['abgeloest']}']"
        assert da(s, f"document.querySelector(\"{zeile}\")", 15)
        text = s.js(f"(document.querySelector(\"{zeile}\").closest('tr, li') || document.body).textContent")
        assert "inaktiv" in text and "Entwurf" not in text, text
        s.oeffnen(f"/materialablage/katalog/formular/{x['abgeloest']}", warten=0.5)
        assert da(s, "document.querySelectorAll('main h1 .badge').length >= 2", 15)
        marken = wert(s, "[...document.querySelectorAll('main h1 .badge')].map((e) => e.textContent.trim())")
        assert marken[:2] == ["Version 1", "inaktiv"], marken
        hilfe = wert(s, "[...document.querySelectorAll('main p.help')].map((e) => e.textContent.replace(/\\s+/g, ' '))")
        assert any("Gültig ab" in t for t in hilfe), hilfe
        ohne_fehler(s)
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        x = aufbauen(u)
        hilfen(u)
        print("Zahlen, Größen und Ersatztext bestanden.")
        stroemipedia(u, x)
        print("Strömipedia bestanden.")
        riegenkarten(u)
        riegen_platzhalter(u)
        print("Riegenkarten bestanden.")
        ankerplaetze(u, x)
        print("Ankerplätze bestanden.")
        for breite, hoehe, touch in ((390, 844, True), (1280, 900, False)):
            materialablage(u, x, breite, hoehe, touch)
        print("Materialablage bestanden.")


if __name__ == "__main__":
    test_titel_und_meldungen()
    test_browser()
    print(json.dumps({"ok": True}))
