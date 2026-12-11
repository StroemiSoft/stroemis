"""Übung der Materialablage im Browser:  python tests/test_mat_oberflaeche_uebung_browser.py  oder  pytest …

Die interaktive Einführung der Materialablage (Bauvorlage planung/tutorial/entwurf.md 3.1, 5.2 und 5.3) in der echten App
(Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium – ohne Chromium „übersprungen“ mit rc 0. Teil B des
Umbaus „oberflaeche“ (Plan „Tests der Materialablage nach Funktion umbauen“, Dezember 2026): Hier steht, was bis dahin in
test_einfuehrung_material.py (ganz) und test_einfuehrung_browser.py (Willkommen und Angebot der Materialablage, Seiten
ohne Übungszweig, die Durchläufe der Materialablage) stand. Die Mechanik der Einführung für alle Module (Esc, Dialog,
„Bewegung reduzieren“, Ablage, Referer, Abmelden, Zurück, Strg-Klick, die Übungen der übrigen Module) prüft weiter
tests/test_einfuehrung_browser.py; was der Server ausliefert, test_mat_oberflaeche.py (Abschnitte 6–9).

Größen nur, wo sie etwas Eigenes zeigen: Ein Durchlauf prüft je Schritt Lage, Verdeckung und Netz (Seite.durchlauf) –
mit Katalog jeder Teil bei 1280 × 900 (Maus) und 360 × 740 (Touch), der Grundteil dazu quer bei 844 × 390 (Touch); ohne
Katalog (Platzhalter der Übungsdatei, mit Anleitung und Hinweis „Entwicklungsserver“) jeder Teil einmal am Telefon. Bis
Dezember 2026 lief der Grundteil ohne Katalog fünfmal (1280 und 360 in beiden alten Dateien, dazu 844) und jeder Teil
ohne Katalog auch bei 1280 – dieselben Schritte mit denselben Daten.

test_uebung (ohne Katalog, Server als Entwicklungsumgebung, Anleitung „Materialablage“ in der Strömipedia):
  1. Willkommen und Angebot (1280 Maus, 360 Touch): nach dem Hinweis „Entwicklungsserver“ EIN Willkommen mit „Später ·
     Anleitung lesen · Übung starten“ (Plan Phase 5d, F58), „Später“ → Merker „abgelehnt“, keine Karte, kein Toast;
     danach das Angebot als Karte (Telefon: Leiste unten), nicht modal, am Ende der Tab-Reihenfolge, ohne den Fokus zu
     nehmen; „Nicht jetzt“ → Toast und Merker; „Starten“ im Profil führt in die Übung, Fokus auf „Weiter“.
  2. Seiten ohne Übungszweig (360 Touch): Link auf Meine PSA, Seitenwechsel per Code und „Echtheit prüfen“ (am Telefon
     im Menü „Mehr“) → Toast „In der Übung nicht verfügbar.“, die Übung bleibt, keine Anfrage; „Meine PSA“ der Kopfleiste
     führt hinaus.
  3. Durchlauf jedes Teils bis „Geschafft“ (360 Touch) – ohne fehlendes oder verdecktes Ziel, ohne Anfrage ans Netz,
     ohne Konsolenfehler, Bestand der Datenbank unverändert.
  4. Systemnummer der Übungsartikel in der Schicht der Übung (Nachzug 10.11.2026).
test_mat_oberflaeche_uebung_katalog_browser.py::test_uebung_mit_katalog (eigene Datei, eigener Server – zusammen gut
200 s, Entscheidung 9 des Plans; die Hilfen stehen hier):
  5. Durchläufe aller Teile mit Produkten und Formularen aus dem Katalog: die Seiten zeigen sie, ihre Bilder laden (und
     nur sie), kein Bild bleibt kaputt.
  6. Lebensdauer nach Nutzung in der Schicht der Übung (Nachzug 30.11.2026), gegen lebensdauer.rechnen; mit Lebensdauer
     des neuen Artikels ist die Herstellung Pflicht.
Alle Inhalte sind Platzhalter."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import material_anleitung, uebung_durchlauf, uebung_pruefsumme  # noqa: E402

TEILE = ("grund", "pruefer", "materialwart", "verwaltung")
BEREIT = "(() => { const z = window.S && S.einfuehrung && S.einfuehrung.zustand(); return z && z.bereit ? z : null; })()"
NICHT_HIER = "In der Übung nicht verfügbar."
SATZ_ANGEBOT = "Probier die wichtigsten Abläufe an Übungsdaten aus. Dein echter Bestand bleibt unverändert. Etwa 5 Minuten, jederzeit unterbrechbar."


# --- Hilfen -------------------------------------------------------------------------------------------------------------

def warte_merker(u, rolle, schluessel, zustand, sek=5):
    ende = time.time() + sek
    while time.time() < ende:
        if u.merker(rolle).get(schluessel, {}).get("zustand") == zustand:
            return True
        time.sleep(0.1)
    return False


def toast_leeren(s):
    s.js("(() => { const t = document.getElementById('toast'); t.textContent = ''; t.className = ''; })()")


def bereit(s):
    """Bis die Führung bereit ist – auf dem Entwicklungsserver erst nach dem Hinweis „Entwicklungsserver“."""
    z = s.warte("document.querySelector('#dev-hinweis')?.open || (" + BEREIT + ")", 15)
    if z is True:                           # der Hinweis ist offen (sonst kommt der Zustand der Führung)
        assert s.klick("#dev-hinweis-ok") is None
        z = s.warte(BEREIT, 15)
    return z


# --- 1. Willkommen und Angebot ------------------------------------------------------------------------------------------

def angebot_und_profil(u, breite, hoehe, touch):
    """Willkommen, Angebot und „Starten“ im Profil für das Mitglied (Grundteil)."""
    # Herkunft: test_einfuehrung_browser.py::_angebot_und_profil.
    wo = f"{breite}×{hoehe}"
    u.merker_leeren("mitglied")
    u.sql("DELETE FROM mat_meta WHERE schluessel = ?", (f"willkommen:{u.ids['mitglied']}",))
    s = u.seite("mitglied", breite, hoehe, touch)
    try:
        s.oeffnen("/materialablage", warten=0.5)
        # Hinweis „Entwicklungsserver“ zuerst, dann das Willkommen – das Angebot erst danach (feste Pausen: hier wird
        # geprüft, dass etwas NICHT erscheint).
        assert s.warte("document.querySelector('#dev-hinweis')?.open", 5), wo
        s.b.warten(0.8)
        assert not s.js("Boolean(document.querySelector('.einfuehrung-angebot'))"), wo
        assert s.klick("#dev-hinweis-ok") is None
        assert s.warte("document.querySelector('#mat-willkommen')?.open", 5), wo
        s.b.warten(0.8)
        assert not s.js("Boolean(document.querySelector('.einfuehrung-angebot'))"), wo
        # Plan Phase 5d, F58: Das Willkommen nimmt das Angebot auf – drei Knöpfe, „Übung starten“ rot mit dem Fokus.
        w = s.js("""(() => { const d = document.querySelector('#mat-willkommen');
          return { knoepfe: [...d.querySelectorAll('.dlg-actions > *')].filter((e) => !e.hidden).map((e) => [e.textContent, e.className]),
                   satz: d.querySelector('#mat-willkommen-uebung').textContent, satzDa: !d.querySelector('#mat-willkommen-uebung').hidden,
                   wieder: d.querySelector('#mat-willkommen-wieder').textContent, fokus: document.activeElement.id,
                   hoehen: [...d.querySelectorAll('.dlg-actions > *')].filter((e) => !e.hidden).map((e) => e.getBoundingClientRect().height) }; })()""")
        assert w["knoepfe"] == [["Später", "btn secondary"], ["Anleitung lesen", "btn secondary"], ["Übung starten", "btn"]], w
        assert w["satzDa"] and w["satz"] == SATZ_ANGEBOT, w
        assert w["wieder"].startswith("Beides findest du jederzeit wieder: die Übung im Profil unter „Einführungen“"), w
        # Seit dem UI/UX-Audit (11.12.2026, SN-06): am Finger hat der Titel den Fokus (der Dialog beginnt oben), mit der
        # Maus „Übung starten“.
        assert w["fokus"] == ("mat-willkommen-titel" if touch else "mat-willkommen-uebung-los"), w
        if touch:
            assert min(w["hoehen"]) >= 44, w
        # „Später“: abgelehnt wie „Nicht jetzt“ – danach weder Karte noch Toast.
        assert s.klick("#mat-willkommen-spaeter") is None
        assert warte_merker(u, "mitglied", "material:grund", "abgelehnt"), u.merker("mitglied")
        s.b.warten(1.5)
        assert not s.js("Boolean(document.querySelector('.einfuehrung-angebot'))"), wo
        assert not s.js("(document.getElementById('toast') || {}).textContent"), wo
        # Wer das Willkommen schon gesehen hat, bekommt das Angebot als Karte (andere Module, spätere Besuche).
        u.merker_leeren("mitglied")
        s.oeffnen("/materialablage", warten=0.5)
        assert s.warte("document.querySelector('.einfuehrung-angebot')", 5), wo
        assert not s.js("Boolean(document.querySelector('#mat-willkommen'))"), wo
        info = s.js("""(() => { const k = document.querySelector('.einfuehrung-angebot');
          const sichtbar = (e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && !e.closest('[inert], [hidden]');
          const alle = [...document.querySelectorAll('a[href], button:not([disabled]), input, select, textarea')].filter(sichtbar);
          const r = k.getBoundingClientRect();
          return { titel: k.querySelector('h2').textContent, text: k.querySelector('p').textContent, rolle: k.getAttribute('role'),
                   fokusDrin: k.contains(document.activeElement), letzterDrin: k.contains(alle[alle.length - 1]),
                   leiste: k.classList.contains('als-leiste'), unten: Math.round(innerHeight - r.bottom), breite: Math.round(r.width),
                   polster: parseInt(getComputedStyle(document.body).paddingBottom, 10), hoehe: Math.round(r.height),
                   modal: Boolean(document.querySelector('dialog[open]')),
                   rollt: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
                   knoepfe: [...k.querySelectorAll('button')].map((b) => [b.textContent, b.className]),
                   hoehen: [...k.querySelectorAll('button')].map((b) => b.getBoundingClientRect().height) }; })()""")
        assert info["titel"] == "Kurze Übung zur Materialablage" and info["text"] == SATZ_ANGEBOT, info
        assert info["rolle"] == "region" and not info["fokusDrin"] and info["letzterDrin"] and not info["modal"], info
        assert info["knoepfe"] == [["Nicht jetzt", "btn secondary"], ["Übung starten", "btn"]], info
        assert not info["rollt"], info
        if breite < 600:
            assert info["leiste"] and info["unten"] == 0 and info["breite"] == breite and info["polster"] == info["hoehe"], info
        else:
            assert not info["leiste"] and info["unten"] == 16 and info["breite"] <= 380, info
        if touch:
            assert min(info["hoehen"]) >= 44, info
        # „Nicht jetzt“: Toast, Merker „abgelehnt“, kein Angebot mehr.
        assert s.klick("#einf-nicht-jetzt") is None
        assert s.warte("document.getElementById('toast').textContent === "
                       "'Die Übung findest du jederzeit im Profil unter „Einführungen“.'", 5), wo
        assert s.warte("!document.querySelector('.einfuehrung-angebot')", 5)
        assert u.merker("mitglied")["material:grund"]["zustand"] == "abgelehnt"
        s.oeffnen("/materialablage/bestand", warten=1.2)
        assert not s.js("Boolean(document.querySelector('.einfuehrung-angebot'))"), wo
        # Profil: „Starten“ führt in die Übung (und setzt den Stand auf „unterbrochen“).
        s.oeffnen("/profil", warten=0.3)
        knopf = "#einfuehrungen .einf-teil[data-modul=material][data-teil=grund]"
        assert s.js(f"document.querySelector('{knopf}').getAttribute('aria-label')").endswith(": Starten")
        s.sammeln()
        von = len(s.anfragen)
        assert s.klick(knopf) is None
        z = s.warte(BEREIT, 10)
        assert z and z["teil"] == "grund" and z["modul"] == "material", z
        assert "uebung=grund" in s.js("location.search") and s.js("document.title").startswith("Übung · ")
        assert warte_merker(u, "mitglied", "material:grund", "unterbrochen"), u.merker("mitglied")
        # Fokus auf „Weiter“ (der Schritt verlangt keine Aktion).
        assert s.js("document.activeElement && document.activeElement.classList.contains('fuehrung-weiter')"), wo
        s.sammeln()
        befunde = s.netz_befunde(von=von) + s.fehler
        assert not befunde, befunde
    finally:
        s.schliessen()


# --- 2. Seiten ohne Übungszweig -----------------------------------------------------------------------------------------

def seiten_ohne_uebungszweig(u, breite, hoehe, touch):
    """Wege der Materialablage auf Seiten ohne Übungszweig (Meine PSA, Bericht, Echtheit prüfen) halten die Übung nicht an:
    Toast statt Seitenwechsel, keine Anfrage. Die Kopfleiste führt hinaus."""
    # Herkunft: test_einfuehrung_browser.py::_seiten_ohne_uebung (Nachbesserung nach der Sicherheitsprüfung vom 04.11.2026).
    wo = f"{breite}×{hoehe}"
    s = u.seite("mitglied", breite, hoehe, touch)
    try:
        s.oeffnen("/profil", warten=0.3)
        s.oeffnen("/materialablage?uebung=grund", warten=0.3)
        assert s.warte(BEREIT, 10), wo
        s.sammeln()
        von, server_von = len(s.anfragen), len(u.protokoll)
        # Link wie „Meine PSA ansehen →“ der Übersicht (material.js): Toast, die Übung bleibt auf der Seite.
        s.js("document.querySelector('main').insertAdjacentHTML('afterbegin', "
             "'<p><a id=\"probe-psa\" href=\"/materialablage/meine-psa\">Meine PSA ansehen</a></p>')")
        toast_leeren(s)
        assert s.klick("#probe-psa") is None, wo
        assert s.warte(f"document.getElementById('toast').textContent === {json.dumps(NICHT_HIER)}", 5), wo
        s.b.warten(0.8)                     # angehalten heißt: auch etwas später noch hier
        assert s.js("location.pathname + location.search") == "/materialablage?uebung=grund", wo
        assert s.js(BEREIT), wo
        # Seitenwechsel per Code – mit S.ziel und ohne (vergessen): angehalten (Navigation API), Toast.
        for befehl in ("location.href = S.ziel('/materialablage/ordner/900000001/bericht')",
                       "location.assign('/materialablage/pruefen')", "location.replace('/materialablage/meine-psa/900000001')"):
            toast_leeren(s)
            s.js(befehl)
            assert s.warte(f"document.getElementById('toast').textContent === {json.dumps(NICHT_HIER)}", 5), (wo, befehl)
            s.b.warten(0.5)
            assert s.js("location.pathname + location.search") == "/materialablage?uebung=grund", (wo, befehl)
        assert s.js("S.ziel('/materialablage/meine-psa')") == "/materialablage/meine-psa"
        assert s.js("S.ziel('/materialablage/bestand')") == "/materialablage/bestand?uebung=grund"
        # Knopf „Echtheit prüfen“ im Reiter „Prüfungen“ (material.js).
        s.js("location.href = S.ziel('/materialablage/pruefungen')")
        assert s.warte("location.pathname === '/materialablage/pruefungen' && document.readyState === 'complete'", 10), wo
        assert s.warte(BEREIT, 10), wo
        assert s.warte("document.querySelector('a[href=\"/materialablage/pruefen\"]')", 10), wo
        s.b.warten(0.5)                     # die Ansicht zeichnet nach dem Laden noch einmal (schließt sonst „Mehr“)
        toast_leeren(s)
        # Am Telefon steht er im Menü „Mehr“ des Seitenkopfs (Plan Phase 4, F18) – erst öffnen. (Zeichnet die Ansicht in
        # dem Moment neu, ist das Menü wieder zu – dann noch einmal tippen.) Seit Seite.warte ein gefundenes Element als
        # gefunden wertet, wartet die Schleife nicht mehr je Versuch die ganze Frist.
        if s.js("Boolean(document.querySelector('.mat-kopf-mehr') && document.querySelector('.mat-kopf-mehr').getClientRects().length)"):
            for _ in range(3):
                assert s.klick(".mat-kopf-mehr > summary") is None, wo
                if s.warte("document.querySelector('.mat-kopf-mehr[open]')", 2):
                    break
            assert s.js("Boolean(document.querySelector('.mat-kopf-mehr[open]'))"), wo
            assert s.warte("(() => { const a = document.querySelector('.mat-kopf-mehr[open] a[href=\"/materialablage/pruefen\"]');"
                           " return a && a.getClientRects().length > 0; })()", 2), wo
        assert s.klick("a[href='/materialablage/pruefen']") is None, wo
        assert s.warte(f"document.getElementById('toast').textContent === {json.dumps(NICHT_HIER)}", 5), wo
        s.b.warten(0.8)
        assert s.js("location.pathname + location.search") == "/materialablage/pruefungen?uebung=grund", wo
        assert s.js(BEREIT), wo
        s.sammeln()
        befunde = s.netz_befunde(von=von)
        assert not befunde, befunde
        erreicht = [x for x in u.protokoll[server_von:] if x[1].startswith(("/materialablage/meine-psa", "/materialablage/pruefen",
                                                                            "/materialablage/ordner/"))]
        assert not erreicht, erreicht
        # „Meine PSA“ der Kopfleiste (für Konten mit Zuordnung) führt hinaus – ohne Übungs-Referer, also die echte Seite.
        s.js("document.querySelector('header.bauchbinde').insertAdjacentHTML('beforeend', "
             "'<a id=\"probe-kopf\" href=\"/materialablage/meine-psa\">Meine PSA</a>')")
        server_von = len(u.protokoll)
        assert s.klick("#probe-kopf") is None, wo
        assert s.warte("location.pathname === '/materialablage/meine-psa' && document.readyState === 'complete'", 10), wo
        assert s.js("document.title").startswith("Meine PSA") and not s.js("document.title").startswith("Übung")
        assert s.js("sessionStorage.getItem('stroemis-uebung')") is None
        seite = [x for x in u.protokoll[server_von:] if x[1] == "/materialablage/meine-psa"]
        assert seite and seite[0][2] == "", seite
    finally:
        s.schliessen()


# --- 4. Systemnummer ----------------------------------------------------------------------------------------------------

def systemnummer(u):
    """Die Übungsartikel tragen `systemnummer` „STR-“ mit der Zahl ihrer Inventarnummer (wie bestand.artikel_json); ein
    neuer Artikel ohne Herstellernummer bekommt sie als Seriennummer (vom System, `systemnummer` dann null), einer mit
    Herstellernummer behält sie. Ohne Katalog haben die Platzhalter keine Lebensdauer. Alles in der Schicht der Übung –
    keine Anfrage erreicht den Server, die Datenbank bleibt gleich."""
    # Herkunft: test_einfuehrung_material.py::test_systemnummer.
    s = u.seite("materialwart", 1280, 900, False)
    try:
        s.oeffnen(u.adresse("material", "materialwart"))
        assert bereit(s), s.zustand()
        vorher = uebung_pruefsumme(u)
        r = s.js("""(async () => {
          const post = (sn) => fetch('/api/material/artikel', { method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ product_id: 900000023, folder_id: 900000002, serial_no: sn }) }).then((x) => x.json());
          const alt = (await fetch('/api/material/artikel/900000011').then((x) => x.json())).artikel;
          const ohne = (await post('')).artikel;
          const mit = (await post('Ü-SN-9')).artikel;
          return { ld: [alt.lebensdauer, alt.lebensdauer_proz], alt: [alt.serial_no, alt.serial_generated, alt.systemnummer],
                   ohne: [ohne.inventory_no, ohne.serial_no, ohne.serial_generated, ohne.systemnummer],
                   mit: [mit.serial_no, mit.serial_generated, mit.systemnummer] };
        })()""")
        assert r["alt"] == ["Ü-SN-0001", False, "STR-0001"], r
        assert r["ohne"] == ["Ü-0004", "STR-0004", True, None], r
        assert r["mit"] == ["Ü-SN-9", False, "STR-0005"], r
        assert r["ld"] == [None, None], r
        assert uebung_pruefsumme(u) == vorher
        s.sammeln()
        assert not s.netz_befunde() and not s.fehler, (s.netz_befunde(), s.fehler)
    finally:
        s.schliessen()


# --- 6. Lebensdauer nach Nutzung ----------------------------------------------------------------------------------------

# Startwerte der Wertetabelle (README „Lebensdauer nach Nutzung“), mit denen auch die Übung rechnet.
JAHRE = {"ohne": 10, "1-2": 8, "3-5": 7, "bis10": 6, "unbekannt": 6}
LEBENSDAUER_JS = """(async () => {
  const hol = (pfad, art, body) => fetch(pfad, { method: art || 'GET', headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined }).then(async (x) => ({ status: x.status, json: await x.json() }));
  const gurt = (await hol('/api/material/artikel/900000011')).json.artikel;
  const liste = (await hol('/api/material/ordner/900000002')).json.ordner.artikel;
  const entwurf = (await hol('/api/material/artikel/900000012/pruefungen', 'POST', { art: 'periodisch' })).json.pruefung;
  const fest = (await hol(`/api/material/pruefungen/${entwurf.id}/festschreiben`, 'POST', { ergebnis: 'einsatzbereit' })).json.pruefung;
  const seil = (await hol('/api/material/artikel/900000012')).json.artikel;
  return { gurt, proz: liste.find((a) => a.id === 900000011).lebensdauer_proz, nutzung: entwurf.nutzung, fest: fest.nutzung, seil };
})()"""


def gegen_server(a, angaben, heute):
    """Die Rechnung des Servers (lebensdauer.rechnen) für einen Übungsartikel: Herstellung, festgeschriebene Prüfungen als
    (Tag, Klasse), Herstellerlebensdauer 10 Jahre (mat_welt.katalog_platzhalter), Vorgabe 3–5x als Startklasse. heute
    ist der Tag des Browsers: Die Übung rechnet in der Ortszeit des Geräts, der Server in deutscher Zeit – in GitHub
    läuft Chromium in UTC, zwischen Mitternacht und 1 bzw. 2 Uhr lägen beide sonst einen Tag auseinander."""
    # Herkunft: test_einfuehrung_material.py::_gegen_server.
    from datetime import date
    from app.material.services import erster_tag, lebensdauer
    r = lebensdauer.rechnen(erster_tag(a["manufactured_on"]), None, [(date.fromisoformat(t), k) for t, k in angaben], 10,
                            "3-5", heute=date.fromisoformat(heute), jahre=JAHRE)
    ld = a["lebensdauer"]
    assert ld["berechnet"] == r["rechnung"] == a["retire_by"] and ld["herstellergrenze"] == r["nach_hersteller"], (ld, r)
    assert abs(ld["verbraucht"] - r["verbraucht_heute"]) < 1e-9 and ld["grenze"] == r["grenze"], (ld, r)
    assert [(z["von"], z["bis"], z["tage"], z["klasse"]) for z in ld["verlauf"]] == \
        [(z["von"], z["bis"], z["tage"], z["klasse"]) for z in r["verlauf"]], (ld["verlauf"], r["verlauf"])
    return r


def lebensdauer_der_uebung(u):
    """Mit dem Testkatalog haben Gurt und Seil (textil, 10 Jahre) eine Lebensdauer. Die Übung rechnet sie wie
    lebensdauer.rechnen – Herstellmonat der Übungsartikel, ihre früheren Prüfungen mit „1–2x jährlich“, die Vorgabe 3–5x
    als Startklasse –, zeigt das Feld „Lebensdauer“ und die Prozente der Listen, belegt im Prüfformular die Vorgabe vor
    und schreibt sie beim Festschreiben fest. Hat der neue Artikel eine Lebensdauer (Karabiner hier als „sonstiges“ mit
    10 Jahren), ist die Herstellung Pflicht: Der Ablauf „Artikel anlegen“ fragt sie ab. Ändert den Katalog – darum zuletzt."""
    # Herkunft: test_einfuehrung_material.py::test_lebensdauer (Nachzug 30.11.2026, Schritt 41).
    u.merker_leeren("pruefer")
    s = u.seite("pruefer", 1280, 900, False)
    try:
        s.oeffnen(u.adresse("material", "pruefer"))
        assert bereit(s), s.zustand()
        vorher = uebung_pruefsumme(u)
        r = s.js(LEBENSDAUER_JS)
        assert uebung_pruefsumme(u) == vorher
        s.sammeln()
        assert not s.netz_befunde() and not s.fehler, (s.netz_befunde(), s.fehler)
    finally:
        s.schliessen()
    with u.app.app_context():
        g = r["gurt"]
        alt = g["pruefungen"][0]["datum"]
        heute = r["seil"]["last_inspected_on"]      # in der Übung heute festgeschrieben – der Tag des Browsers
        rg = gegen_server(g, [(alt, "1-2")], heute)
        assert g["lebensdauer"]["klasse"]["code"] == "1-2" and g["lebensdauer"]["klasse_quelle"] == "angabe", g["lebensdauer"]
        assert g["lebensdauer"]["stand_pruefung"] == alt and r["proz"] == round(100 * rg["verbraucht_heute"]), r["proz"]
        n = r["nutzung"]
        assert n["wahl"] == "3-5" and n["vorbelegt"]["code"] == "3-5" and n["letzte"]["code"] == "1-2", n
        assert n["zeitraum"]["ab"] == "pruefung" and set(n["vorschau"]) == set(JAHRE), n
        se = r["seil"]
        rs = gegen_server(se, [(se["pruefungen"][1]["datum"], "1-2"), (heute, "3-5")], heute)
        assert n["vorschau"]["3-5"]["ende"] == rs["rechnung"], (n["vorschau"], rs)
        assert r["fest"]["klasse"] == "3-5" and r["fest"]["ende"] == rs["rechnung"], r["fest"]
    # Der neue Artikel mit Lebensdauer: Herstellung Pflicht (bestand.HERSTELLUNG_PFLICHT) und ein Schritt dafür.
    u.sql("UPDATE mat_product SET material_kind = 'sonstiges', lifetime_years = 10, lifetime_source = 'Platzhalter' "
          "WHERE model = 'Karabiner'")
    with u.app.test_request_context():
        from app import einfuehrung
        einfuehrung.katalog_vergessen()
        assert einfuehrung.katalog_material()["produkte"]["helm"]["modell"] == "Karabiner"
        u.medien_frei = einfuehrung.katalog_bilder()
    texte = []
    befunde, _ = uebung_durchlauf(u, "materialwart", 1280, 900, False,
                                  lambda seite, _z: texte.append(seite.js("(document.querySelector('.fuehrung-blase') || {}).innerText || ''")))
    assert not befunde, befunde
    assert any("Herstellung Pflicht" in t for t in texte), texte


# --- Abläufe ------------------------------------------------------------------------------------------------------------

def test_uebung():
    """Ohne Katalog: Willkommen und Angebot, Seiten ohne Übungszweig, die Durchläufe aller Teile, Systemnummer."""
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung(dev=True) as u:
        material_anleitung(u.adm)
        for breite, hoehe, touch in ((1280, 900, False), (360, 740, True)):
            los = time.time()
            angebot_und_profil(u, breite, hoehe, touch)
            print(f"1. Willkommen und Angebot {breite}×{hoehe}: bestanden ({time.time() - los:.1f} s)")
        los = time.time()
        seiten_ohne_uebungszweig(u, 360, 740, True)
        print(f"2. Seiten ohne Übungszweig 360×740: bestanden ({time.time() - los:.1f} s)")
        # Nach „Geschafft“ geht es auf die echte Startseite – dort merkte sich die Materialablage sonst das erste Willkommen
        # (die Anleitung gibt es hier), und die Prüfsumme der Durchläufe sähe das. Die Konten kennen es schon.
        for rolle in ("mitglied", "pruefer", "materialwart", "matverwaltung"):
            u.sql("INSERT OR REPLACE INTO mat_meta (schluessel, wert) VALUES (?, '2026-11-04T00:00:00+00:00')",
                  (f"willkommen:{u.ids[rolle]}",))
        for teil in TEILE:
            befunde, dauer = uebung_durchlauf(u, teil, 360, 740, True)
            assert not befunde, (teil, befunde)
            print(f"3. material/{teil} 360×740 Touch: bestanden ({dauer:.1f} s)")
        los = time.time()
        systemnummer(u)
        print(f"4. Systemnummer: bestanden ({time.time() - los:.1f} s)")
    print("Übung bestanden.")


if __name__ == "__main__":
    test_uebung()
    print(json.dumps({"ok": True}))
