"""Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „pruefung“ – Materialablage: Prüfdurchgang, Artikelseite,
Prüfung, Dialoge:  python tests/test_plan_p6_pruefung.py  oder  pytest tests/test_plan_p6_pruefung.py

F5        Prüfdurchgang am Telefon: „Angaben zum Durchgang“ zugeklappt (Ordner, „eröffnet …“, Fortschritt), die Filter als
          eine Wischzeile – die erste Artikelkarte beginnt bei 360 × 780 px deutlich höher (vorher y = 684 px).
N1        Artikelseite, fremde offene Prüfung: „ansehen · Reservierung aufheben“ bricht nur als Ganzes um – ein Tipp auf
          „ansehen“ trifft nicht mehr „Reservierung aufheben“ (Audit, Nachtrag).
F19/B13   Kein Trennpunkt am Zeilenanfang: Ein Stück mit Punkt davor („· Art.-Nr. …“, „· Seriennummer …“, „· ansehen …“)
          steht nach einem Umbruch ohne den Punkt vorn in der Zeile.
F9        Prüfung: kurzer Speicherstand in der klebenden Abschlussleiste („Wird gespeichert …“, „Gespeichert HH:MM“).
F14       „Artikel anlegen“: das Produkt als Pflicht gekennzeichnet.
F18       „☰“ steht nicht mehr allein in einer Zeile: Der Pfad bzw. „← zurück“ steht daneben (Prüfung, Produkt …).
F22       Lebensdauer: „Nutzung: ohne Benutzung“ statt „Nutzung ohne Benutzung“.
F26       Prüfdurchgang: „Ausnehmen“ allein in der Zeile ist ein grauer Knopf, kein roter Textknopf.
F33       „Festschreiben“ ist auch ausgegraut, solange ein Mangel ohne Foto oder Bemerkung ist; ein Klick führt weiter hin.
B-N1      Foto am Prüfpunkt mit sprechendem Alternativtext statt „Foto“.
B8        Platzhalter „–“ leerer Lesefelder in „Artikel bearbeiten“ mit Kontrast ≥ 4,5 : 1.

1. Statisch: Quelltext und CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung) bei 320–430 px Touch und
1280 × 900 Maus; keine Konsolenfehler, kein waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte
sind Platzhalter. Benutzt nur, was beide Browser-Treiber können (tests/cdp_treiber.py)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    # F5: Angaben zugeklappt (Muster „Angaben zur Prüfung“), Filter als Wischzeile nur im schmalen Inhalt.
    dg = js[js.index("  async function durchgangAnsicht() {"):js.index("  /* --- Produktmeldungen")]
    assert '<details class="mat-pr-angaben mat-dg-angaben"${angabenOffen() ? " open" : ""}>' in dg
    assert '<span class="mat-pr-angaben-kurz">${z.erledigt + z.ausgenommen} von ${z.gesamt} fertig</span>' in dg
    assert "function filterRollen(zeigen) {" in dg and 'addEventListener("scroll", () => filterRollen(false), { passive: true })' in dg
    schmal = css[css.index("/* Prüfdurchgang am Telefon (Phase 6, F5)"):css.index("/* Artikel aufnehmen (Wunsch vom 29.11.2026)")]
    regel = schmal[schmal.index("@container mat-seite (max-width: 600px) {"):]
    assert ".c-tabs.mat-dg-filter { flex-wrap: nowrap; overflow-x: auto;" in regel
    assert css.index(".mat-dg-suche { display: flex;") < css.index("/* Prüfdurchgang am Telefon (Phase 6, F5)")   # sonst gewinnt die Grundregel
    # N1 und F19/B13: ein Stück für beide Textknöpfe; der Trennpunkt als eigenes Element, das am Zeilenanfang verschwindet.
    assert ('<span class="mat-nowrap mat-tp">${TP}<a class="lnk" href="/materialablage/pruefung/${a.entwurf.id}">ansehen</a>${\n'
            "              darf.verwalten ? ' · <button class=\"lnk\" type=\"button\" data-act=\"freigeben\">Reservierung aufheben</button>' : \"\"}</span>") in js
    assert "const TP = '<span class=\"mat-tp-punkt\">· </span>';" in js and "function trennpunkte() {" in js
    assert 'nummerHtml("Art.-Nr.", nr, html, true)' in js and '"· Art.-Nr."' not in js
    assert js.count('${nummerHtml("Seriennummer", a.serial_no, nrHtml(a.serial_no), true)}') == 2
    assert 'mat-nowrap">· ' not in js and "} · ${nummerHtml(" not in js
    assert ".mat-tp-vorn { position: relative; left: -.6em; }" in css and ".mat-tp-vorn > .mat-tp-punkt { visibility: hidden; }" in css
    # F9
    assert '<span class="mat-abschluss-gespeichert" id="pr-stand-leiste" role="status" aria-live="polite"></span>' in js
    assert 'gespeichert: `Gespeichert ${standUhr}`' in js and ".mat-abschluss-gespeichert:empty { display: none; }" in css
    # F14
    assert '<label for="an-q">Produkt aus dem Katalog (Pflicht)</label>' in js and '<input type="search" id="an-q" aria-required="true"' in js
    # F18
    assert "function pfadOben() {" in js and 'root.classList.toggle("mat-pfad-oben",' in js
    assert "#mat.mat-pfad-oben .mat-suchzeile.ohne-feld { position: relative; top: auto;" in css
    # F22
    assert "· Nutzung: ${esc(ld.klasse.label)}${quelle} ·" in js and "· Nutzung ${esc(ld.klasse.label)}" not in js
    # F26: neben „Prüfen“ weiter der Textknopf (Phase 5d, F33), allein ein grauer Knopf.
    assert 'knopf += knopf ? `<button type="button" class="lnk mat-dg-ausnehmen" data-act="ausnehmen"' in dg
    assert ': `<button type="button" class="btn secondary small" data-act="ausnehmen" data-id="${a.id}"' in dg
    # F33
    assert 'if (!k || k.hasAttribute("data-trotzdem")) return;' in js
    assert '$("#pr-ok", box).toggleAttribute("data-trotzdem", Boolean(ergebnis && !h.nutzungFehlt && fehlt));' in js
    # B-N1, B8
    assert 'alt="Foto"' not in js and 'alt="${esc(fotoAlt(x))}"' in js and "`Foto zum ${x.befund === \"mangel\" ? \"Mangel\" : \"Prüfpunkt\"}: " in js
    assert ".mat-fest input[readonly]::placeholder { color: var(--anthrazit); opacity: 1; }" in css
    print("Statisch bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); "
         "document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


def ruhig(s, sel, sek=5):
    """Wartet, bis das Element an seinem Platz steht (zweimal nacheinander dasselbe Rechteck) – die Abschlussleiste klappt
    nach einer Wahl mit einem Bild Verzögerung um, ein Klick dazwischen ginge daneben."""
    import time
    ende, vorher = time.monotonic() + sek, None
    while time.monotonic() < ende:
        jetzt = s.js(f"JSON.stringify((() => {{ const b = document.querySelector({json.dumps(sel)}).getBoundingClientRect(); "
                     "return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; })())")
        if jetzt == vorher:
            return True
        vorher = jetzt
        s.b.warten(0.2)
    return False


DURCHGANG = r"""(() => { const q = (sel) => document.querySelector(sel);
  const r = (e) => { if (!e || !e.getClientRects().length) return null; const b = e.getBoundingClientRect();
    return { o: Math.round(b.top), u: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right), h: Math.round(b.height) }; };
  const a = q('details.mat-dg-angaben'), f = q('.c-tabs.mat-dg-filter'), an = f.querySelector('button.sel');
  return { angaben: r(a), offen: a.open, kopf: r(a.querySelector('summary')), kopfText: a.querySelector('summary').innerText.replace(/\s+/g, ' ').trim(),
           ordner: a.open ? r(a.querySelector('p a')) : null, balken: a.open ? r(a.querySelector('.mat-fortschritt')) : null,   // zugeklappt liefert Chromium trotzdem Rechtecke
           filter: r(f), rollt: f.scrollWidth > f.clientWidth + 1, links: f.classList.contains('rollt-links'), rechts: f.classList.contains('rollt-rechts'),
           knoepfe: [...f.querySelectorAll('button')].map(r), gewaehlt: an ? [an.dataset.f, r(an)] : null,
           suche: r(q('.mat-dg-suche')), karte: r(q('#dg-liste tbody tr')), hoehe: innerHeight }; })()"""


def durchgang_telefon(u, ids):
    """F5: 360 × 780 Touch – die Angaben zugeklappt in einer Zeile (44 px), die Filter in einer Zeile, die rollt; die erste
    Karte beginnt höchstens bei y = 590 px (vorher 684 px). Aufklappen zeigt Ordner und Balken und bleibt nach einer Aktion
    offen; der letzte Filter rollt ins Bild."""
    for breite, hoehe in ((360, 780), (390, 844)):
        s = u.seite("pruefer", breite, hoehe, True)
        try:
            s.oeffnen(f"/materialablage/durchgang/{ids['rid']}", warten=0.5)
            s.ruhe(1.0)
            ohne_angebot(s)
            assert da(s, "document.querySelector('#dg-liste tbody tr')"), "Liste"
            d = s.js(DURCHGANG)
            assert not d["offen"] and d["ordner"] is None and d["balken"] is None, d
            assert 44 <= d["kopf"]["h"] <= 48 and d["kopfText"].endswith("Durchgang 0 von 3 fertig"), d
            assert d["kopfText"].startswith("Angaben zum") == (breite > 360), d
            assert d["rollt"] and d["rechts"] and not d["links"] and 44 <= d["filter"]["h"] <= 56, d
            assert len({k["o"] for k in d["knoepfe"]}) == 1 and all(k["h"] >= 44 for k in d["knoepfe"]), d
            assert d["gewaehlt"][0] == "offen" and d["gewaehlt"][1]["l"] >= d["filter"]["l"] and d["gewaehlt"][1]["r"] <= d["filter"]["r"], d
            assert d["karte"]["o"] <= 590 and d["karte"]["o"] < d["hoehe"] - 150, d
            assert not waagerecht(s), breite
            # Der letzte Filter liegt außerhalb des Bilds – die Zeile dorthin gerollt (wie mit dem Finger), ein Tipp wählt ihn.
            assert d["knoepfe"][-1]["l"] > d["filter"]["r"], d
            s.js("(() => { const f = document.querySelector('.c-tabs.mat-dg-filter'); f.scrollLeft = f.scrollWidth; return true; })()")
            assert da(s, "document.querySelector('.c-tabs.mat-dg-filter').classList.contains('rollt-links')"), "links ausgeblendet"
            assert s.klick('.c-tabs.mat-dg-filter [data-f="ausgenommen"]') is None
            assert da(s, "document.querySelector('.c-tabs.mat-dg-filter [data-f=\"ausgenommen\"].sel')"), "ausgenommen gewählt"
            d = s.js(DURCHGANG)
            assert d["links"] and not d["rechts"], d
            assert d["gewaehlt"][1]["l"] >= d["filter"]["l"] and d["gewaehlt"][1]["r"] <= d["filter"]["r"] + 1, d
            # Aufklappen: Ordner und Balken; nach „alle“ und einer Suche steht die Klappe weiter offen.
            assert s.klick("details.mat-dg-angaben > summary") is None
            assert da(s, "document.querySelector('details.mat-dg-angaben').open"), "Angaben offen"
            d = s.js(DURCHGANG)
            assert d["ordner"] and d["balken"] and d["suche"]["o"] >= d["angaben"]["u"], d
            s.js("(() => { document.querySelector('.c-tabs.mat-dg-filter').scrollLeft = 0; return true; })()")
            assert da(s, "!document.querySelector('.c-tabs.mat-dg-filter').classList.contains('rollt-links')"), "wieder am Anfang"
            assert s.klick('.c-tabs.mat-dg-filter [data-f=""]') is None
            assert da(s, "document.querySelectorAll('#dg-liste tbody tr').length === 3"), "alle"
            assert s.js("document.querySelector('details.mat-dg-angaben').open")
            assert not waagerecht(s), breite
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


def durchgang_rechner(u, ids):
    """F5 am Rechner unverändert: Ordner und Fortschritt stehen offen da (ohne die Zeile „Angaben …“), die Filter rollen nicht."""
    s = u.seite("pruefer", 1280, 900, False)
    try:
        s.oeffnen(f"/materialablage/durchgang/{ids['rid']}", warten=0.5)
        ohne_angebot(s)
        assert da(s, "document.querySelector('#dg-liste tbody tr')"), "Liste"
        d = s.js(DURCHGANG)
        assert d["offen"] and d["kopf"] is None and d["ordner"] and d["balken"], d
        assert not d["rollt"] and not d["links"] and not d["rechts"], d
        assert d["ordner"]["o"] < d["suche"]["o"] < d["filter"]["o"] < d["karte"]["o"], d
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


ARTIKELKOPF = r"""(() => { const out = { knoepfe: [], stuecke: [] };
  for (const e of document.querySelectorAll('.mat-artikeltitel p.small :is(a, button).lnk')) {
    const t = e.getClientRects()[0]; const x = t.left + t.width / 2, y = t.top + t.height / 2; const z = document.elementFromPoint(x, y);
    out.knoepfe.push({ text: e.textContent.trim(), oben: Math.round(e.getBoundingClientRect().top), h: Math.round(e.getBoundingClientRect().height),
                       trifft: Boolean(z && (z === e || e.contains(z))), was: z ? z.textContent.trim().slice(0, 30) : '' }); }
  for (const e of document.querySelectorAll('#mat-inhalt .mat-tp')) { if (!e.getClientRects().length) continue;
    const p = e.parentElement, st = getComputedStyle(p), punkt = e.querySelector('.mat-tp-punkt');
    const kante = p.getBoundingClientRect().left + parseFloat(st.paddingLeft) + parseFloat(st.borderLeftWidth);
    const links = e.getBoundingClientRect().left, pr = punkt.getBoundingClientRect();
    out.stuecke.push({ text: e.textContent.trim().slice(0, 24), vorn: e.classList.contains('mat-tp-vorn'), sichtbar: getComputedStyle(punkt).visibility === 'visible',
                       amRand: links <= kante + 1, punktLinks: Math.round(pr.left - kante), zeilen: e.getClientRects().length }); }
  return out; })()"""


def artikel_fremder_entwurf(u, ids):
    """N1: Bei jeder Breite von 320 bis 430 px (Touch) stehen „ansehen“ und „Reservierung aufheben“ in einer Zeile, je 44 px
    hoch, und ein Tipp auf die Mitte trifft den Knopf selbst. F19/B13: Kein Stück beginnt eine Zeile mit sichtbarem Punkt;
    mitten in der Zeile steht er da."""
    aid = ids["artikel"][0]
    s = u.seite("matverwaltung", 360, 780, True)
    try:
        vorn = mitten = 0
        for breite in range(320, 431, 10):
            s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=780, deviceScaleFactor=1, mobile=True)
            s.oeffnen(f"/materialablage/artikel/{aid}", warten=0.5)
            ohne_angebot(s)
            assert da(s, "document.querySelector('.mat-artikeltitel p.small .lnk')"), breite
            s.ruhe(0.5)
            s.js("document.querySelector('.mat-artikeltitel p.small').scrollIntoView({ block: 'center' }); true")
            a = s.js(ARTIKELKOPF)
            assert [k["text"] for k in a["knoepfe"]] == ["ansehen", "Reservierung aufheben"], (breite, a)
            assert a["knoepfe"][0]["oben"] == a["knoepfe"][1]["oben"] or abs(a["knoepfe"][0]["oben"] - a["knoepfe"][1]["oben"]) <= 2, (breite, a)
            assert all(k["trifft"] and k["h"] >= 44 for k in a["knoepfe"]), (breite, a)
            assert len(a["stuecke"]) >= 2, (breite, a)
            for st in a["stuecke"]:
                assert st["vorn"] != st["sichtbar"], (breite, st)
                # Vorn: der Punkt unsichtbar links außerhalb, das Stück am Rand. Mitten in der Zeile: Punkt sichtbar.
                assert st["vorn"] == (st["punktLinks"] < 0), (breite, st)
                assert st["zeilen"] == 1, (breite, st)
                vorn += st["vorn"]
                mitten += not st["vorn"]
            assert not waagerecht(s), breite
        assert vorn and mitten, (vorn, mitten)       # beide Fälle kamen vor
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # Rechner: dieselben Regeln; Fenster schmaler ziehen rechnet neu (ResizeObserver am Inhalt).
    s = u.seite("matverwaltung", 1280, 900, False)
    try:
        s.oeffnen(f"/materialablage/artikel/{aid}", warten=0.5)
        ohne_angebot(s)
        assert da(s, "document.querySelector('.mat-artikeltitel p.small .lnk')"), "Rechner"
        for breite in (1280, 700, 1280):
            s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=900, deviceScaleFactor=1, mobile=False)
            s.ruhe(0.6)
            a = s.js(ARTIKELKOPF)
            assert all(st["vorn"] != st["sichtbar"] and st["vorn"] == (st["punktLinks"] < 0) for st in a["stuecke"]), (breite, a)
            assert all(k["trifft"] for k in a["knoepfe"]), (breite, a)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def durchgang_ausnehmen(u, ids):
    """F26: Der Materialwart (verwaltet, prüft nicht) sieht „Ausnehmen“ als grauen Knopf – am Rechner und in der Karte
    (44 px am Finger); kein roter Textknopf in der Liste. Der Knopf öffnet weiter den Dialog mit dem Pflichtgrund."""
    for breite, hoehe, touch in ((1280, 900, False), (390, 844, True)):
        s = u.seite("materialwart", breite, hoehe, touch)
        try:
            s.oeffnen(f"/materialablage/durchgang/{ids['rid']}", warten=0.5)
            s.ruhe(1.0)
            ohne_angebot(s)
            assert da(s, "document.querySelector('#dg-liste [data-act=\"ausnehmen\"]')"), breite
            k = s.js("""(() => { const b = [...document.querySelectorAll('#dg-liste [data-act="ausnehmen"]')];
              const st = getComputedStyle(b[0]), r = b[0].getBoundingClientRect();
              return { n: b.length, klassen: [...new Set(b.map((e) => e.className))], farbe: st.color, rand: st.borderTopWidth, h: Math.round(r.height),
                       pruefen: document.querySelectorAll('#dg-liste .mat-dg-pruefen').length, lnk: document.querySelectorAll('#dg-liste .lnk').length }; })()""")
            assert k["n"] >= 2 and k["klassen"] == ["btn secondary small"] and k["pruefen"] == 0 and k["lnk"] == 0, (breite, k)
            assert k["farbe"] == "rgb(87, 87, 86)" and k["rand"] != "0px", (breite, k)
            if touch:
                assert k["h"] >= 44, (breite, k)
            assert s.klick('#dg-liste [data-act="ausnehmen"]') is None
            assert da(s, "document.querySelector('dialog[open] #dn-grund')"), "Dialog „ausnehmen“"
            assert not waagerecht(s), breite
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


PFADZEILE = r"""(() => { const r = (e) => { if (!e || !e.getClientRects().length) return null; const b = e.getBoundingClientRect();
    return { l: Math.round(b.left), r: Math.round(b.right), o: Math.round(b.top), u: Math.round(b.bottom) }; };
  const mitte = (e) => { const b = e.getBoundingClientRect(); const t = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
    return Boolean(t && (t === e || e.contains(t))); };
  const k = document.querySelector('#mat-side-auf'), p = document.querySelector('#mat-inhalt .mat-pfad');
  const a = [...p.querySelectorAll('a')].find((e) => e.getClientRects().length);
  return { oben: document.getElementById('mat').classList.contains('mat-pfad-oben'), knopf: r(k), link: r(a),
           knopfTrifft: k.getClientRects().length ? mitte(k) : null, linkTrifft: mitte(a),
           h1: r(document.querySelector('#mat-inhalt h1')) }; })()"""
LEISTE = r"""(() => { const e = document.getElementById('pr-stand-leiste'), b = e.getBoundingClientRect(), l = document.getElementById('pr-abschluss').getBoundingClientRect();
  return { text: e.textContent, imBild: b.height > 0 && b.top >= 0 && b.bottom <= innerHeight, inLeiste: b.top >= l.top - 1 && b.bottom <= l.bottom + 1,
           ende: document.getElementById('pr-stand').getBoundingClientRect().top > innerHeight }; })()"""
OK_KNOPF = r"""(() => { const k = document.getElementById('pr-ok'); return { aus: k.getAttribute('aria-disabled'), trotzdem: k.hasAttribute('data-trotzdem'),
  deckkraft: getComputedStyle(k).opacity, hinweis: document.getElementById('pr-hinweis').textContent }; })()"""


def pruefung(u, ids, breite, hoehe, touch):
    """F18: „☰“ und der Zurück-Link in einer Zeile (Schublade, also unter 1024 px); F9: nach einer Antwort steht „Gespeichert
    HH:MM“ in der klebenden Leiste im Bild, während der Satz am Formularende außerhalb liegt; F33: mit Ergebnis und einem
    Mangel ohne Foto ist „Festschreiben“ ausgegraut – ein Klick führt wie bisher zum Foto des Punkts; ist der Mangel
    weg, ist der Knopf frei."""
    from einfuehrung_browser import PASSWORT, mail
    from test_material import neuer_artikel, starten
    wo = (breite, touch)
    a = neuer_artikel(u.adm, ids["hms"], ids["lager"], serial_no=f"PLATZH-P6-{breite}")
    r = starten(u._anmelden(mail("pruefer"), PASSWORT), a["id"])
    assert r.status_code == 201, r.get_json()
    pid = r.json["pruefung"]["id"]
    punkt = f"#pp-{r.json['pruefung']['punkte'][0]['id']}"
    s = u.seite("pruefer", breite, hoehe, touch)
    try:
        s.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.5)
        assert da(s, "document.querySelector('.mat-punkt')", 15), wo
        ohne_angebot(s)
        s.ruhe(0.6)
        z = s.js(PFADZEILE)
        if breite < 1024:
            assert z["oben"] and z["knopfTrifft"] and z["linkTrifft"], (wo, z)
            assert abs(z["knopf"]["o"] - z["link"]["o"]) <= 2 and z["link"]["l"] >= z["knopf"]["r"] + 6, (wo, z)
            assert z["knopf"]["u"] - z["knopf"]["o"] >= 44 and z["h1"]["o"] >= z["knopf"]["u"], (wo, z)
        else:
            assert not z["oben"] and z["knopf"] is None and z["linkTrifft"], (wo, z)
        # F9: erst nichts, nach der Antwort der kurze Stand in der Leiste.
        st = s.js(LEISTE)
        assert st["text"] == "" and st["ende"], (wo, st)
        assert (befund := s.klick(f'{punkt} [data-wert="nein"]')) is None, (wo, befund)
        assert da(s, f"document.querySelector('{punkt}.mangel')"), wo
        assert s.warte("/^Gespeichert \\d\\d:\\d\\d$/.test(document.getElementById('pr-stand-leiste').textContent)", 10), (wo, s.js(LEISTE))
        st = s.js(LEISTE)
        assert st["imBild"] and st["inLeiste"] and st["ende"], (wo, st)
        assert s.js("document.getElementById('pr-stand').textContent").startswith("Alles ist gespeichert"), wo
        # F33: ohne Ergebnis ausgegraut (wie bisher), mit Ergebnis und offenem Pflichtfoto ebenfalls – der Klick führt hin.
        k = s.js(OK_KNOPF)
        assert k["aus"] == "true" and not k["trotzdem"] and "Wähle ein Ergebnis." in k["hinweis"], (wo, k)
        s.js("document.querySelector('.mat-abschluss-ende').scrollIntoView({ block: 'end' }); true")
        s.ruhe(1.0)
        assert ruhig(s, '.mat-ergebnis [data-e="instandsetzen"]'), wo
        assert (befund := s.klick('.mat-ergebnis [data-e="instandsetzen"]')) is None, (wo, befund)
        assert da(s, "document.getElementById('pr-ok').hasAttribute('data-trotzdem')"), (wo, s.js(OK_KNOPF))
        k = s.js(OK_KNOPF)
        assert k["aus"] == "true" and k["deckkraft"] == "0.55" and k["hinweis"] == "1 Mangel ohne Foto · 1 Mangel ohne Bemerkung", (wo, k)
        assert ruhig(s, "#pr-ok"), wo
        assert (befund := s.klick("#pr-ok")) is None, (wo, befund)
        assert s.warte(f"document.activeElement === document.querySelector('{punkt} input[data-foto][capture]')", 10), (wo, s.js(
            "[document.activeElement.tagName, document.activeElement.className, (document.getElementById('toast') || {}).textContent]"), s.js(OK_KNOPF))
        assert not s.js("Boolean(document.querySelector('dialog[open]'))"), wo
        s.js(f"document.querySelector('{punkt}').scrollIntoView({{ block: 'center' }}); true")
        s.ruhe(0.8)
        assert (befund := s.klick(f'{punkt} [data-wert="ja"]')) is None, (wo, befund)
        assert da(s, "!document.getElementById('pr-ok').hasAttribute('aria-disabled') && !document.getElementById('pr-ok').hasAttribute('data-trotzdem')"), (wo, s.js(OK_KNOPF))
        assert not waagerecht(s), wo
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def artikel_anlegen(u, ids):
    """F14: Das Produkt ist als Pflicht gekennzeichnet; leer anlegen zeigt die Meldung am Feld (wie bisher)."""
    s = u.seite("matverwaltung", 1280, 900, False)
    try:
        s.oeffnen(f"/materialablage/artikel/neu?ordner={ids['lager']}", warten=0.5)
        ohne_angebot(s)
        assert da(s, "document.querySelector('#an-q')"), "Formular"
        f = s.js("""(() => { const q = document.getElementById('an-q');
          return { label: document.querySelector('label[for="an-q"]').textContent, pflicht: q.getAttribute('aria-required') }; })()""")
        assert f == {"label": "Produkt aus dem Katalog (Pflicht)", "pflicht": "true"}, f
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    from test_plan_p5d_seiten import aufbauen
    with Umgebung() as u:
        ids = aufbauen(u)
        durchgang_telefon(u, ids)
        durchgang_rechner(u, ids)
        print("F5 Prüfdurchgang bestanden.")
        artikel_fremder_entwurf(u, ids)
        print("N1, F19/B13 Artikelseite bestanden.")
        durchgang_ausnehmen(u, ids)
        print("F26 Ausnehmen bestanden.")
        from test_material import formular_neu
        formular_neu(u.adm, {"kategorie_id": ids["karabiner"]}, "Platzhalter-Formular", [
            {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 1", "art": "yesno", "soll": "ja"},
            {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 2", "art": "yesno", "soll": "ja"}])
        for breite, hoehe, touch in ((390, 844, True), (1280, 900, False)):
            pruefung(u, ids, breite, hoehe, touch)
        print("F9, F18, F33 Prüfung bestanden.")
        artikel_anlegen(u, ids)
        print("F14 Artikel anlegen bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
