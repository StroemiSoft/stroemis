"""Maßnahmenplan Phase 5c (Telefon-Dichte), Paket „Materialablage“:
python tests/test_plan_p5c_material.py  oder  pytest tests/test_plan_p5c_material.py

F2  Prüfdurchgang am Telefon: Die erste Artikelkarte beginnt im ersten Bild (390 × 844, vorher y ≈ 1119 px). Unter der
    Überschrift eine Zustandszeile (Balken + „n von m fertig“), der Erklärabsatz steht im „i“ an der Überschrift,
    „Durchgang abbrechen/abschließen“ stehen am Ende der Seite, solange noch etwas offen oder in Prüfung ist (lässt sich
    der Durchgang abschließen, im Kopf). Nach dem Festschreiben einer Prüfung aus dem Durchgang bietet die Seite
    „Nächsten offenen Artikel prüfen“ an – der nächste offene hinter dem geprüften in der Reihenfolge der Liste, hinter
    dem letzten wieder vorn.
F3  Dieselben Zahlen nur noch einmal (alle Größen): die Filter mit Zahl, dazu der Balken – keine Zahlkacheln, keine
    Rechnung „4 erledigt + 1 ausgenommen = …“, kein Satz „Noch … offen“ oben; der Grund über dem ausgegrauten
    „Durchgang abschließen“ bleibt.
F4  Übersicht am Telefon (Kachelrahmen < 570 px): statt der Kacheln eine Liste „Zahl + Wort“ in zwei Spalten, nur Werte
    über 0, das Dringende zuerst (überfällig, gesperrt, Lebensdauer erreicht, neu, bald fällig, einsatzbereit), der
    Bestand zuletzt; dieselben Links wie die Kacheln. Ab Tablet bleiben die Kacheln.
B11 (Rest aus 5b) 390 px mit 32 px Grundschrift: auf den Seiten der Materialablage kein seitlicher Überlauf; Tippflächen
    bleiben 44 px. Der Seitenfuß ist app-weit und nicht Teil dieses Pakets (Paket „Navigation“) – ausgeblendet.
F2/F3 im Browser (Durchgang in drei Größen, „Nächsten offenen Artikel prüfen“) stehen seit Dezember 2026 in
    test_mat_durchgang_browser.py (durchgang_ansicht, naechster).

1. Statisch: Quelltext und CSS. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung): Übersicht bei 390 × 844
Touch, 768 × 1024 Touch und 1280 × 900 Maus; CLS ≤ 0,1 auf Übersicht und Durchgang (wie Phase 5b, am Telefon mit gedrosselter CPU und
150 ms Latenz); keine Konsolenfehler. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "/api/material"
TELEFON = (390, 844)
DRINGEND = ["ueberfaellig", "gesperrt", "lebensdauer", "neu", "bald_faellig", "einsatzbereit"]


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    dg = js[js.index("  async function durchgangAnsicht() {"):js.index("  /* --- Produktmeldungen")]
    # F3: keine Kacheln und keine Rechnung im Durchgang; der Balken mit „n von m fertig“, die Zahlen an den Filtern.
    assert "mat-rundenzahlen" not in js and "mat-rundenzahlen" not in css and "mat-kachel" not in dg
    assert "fortschritt(z, lang)" not in js and "[rechnung, ...rest]" not in js
    assert '<span class="mat-dg-fortschritt">${fortschritt(z, true)}</span></p>' in dg
    assert 'aria-pressed="${f === filter}">${esc(t)} (${z[f || "gesamt"]})</button>' in dg
    f = js[js.index("  function fortschritt(z, kopf) {"):js.index("  // Was einen laufenden Durchgang")]
    assert '<span class="small">${fertig} von ${z.gesamt} fertig${!kopf && z.in_pruefung ? ` · ${z.in_pruefung} in Prüfung` : ""}</span>' in f
    # F2: Erklärung im „i“, kein Absatz mehr; die Knöpfe am Ende, solange der Durchgang nicht abschließbar ist.
    assert '<p class="help">Jeder öffnet' not in js
    assert 'const ablauf = d.offen ? infoKnopf("Prüfdurchgang", `Jeder öffnet seinen Artikel mit „Prüfen“' in dg
    assert '${beenden && d.abschliessbar ? `<div class="mat-kopfaktion">${beenden}</div>` : ""}' in dg
    assert '${beenden && !d.abschliessbar ? `<section class="section mat-dg-ende"><h2>Durchgang beenden</h2>${beenden}</section>` : ""}`;' in dg
    assert dg.index('<div id="dg-liste"></div>') < dg.index('class="section mat-dg-ende"')
    # Der Grund über dem ausgegrauten Knopf bleibt (F3).
    assert 'data-act="schliessen"${knopfAus("dg-abschluss", abschlussGrund)}>Durchgang abschließen' in dg and "`Noch ${rest}.`" in dg
    # F2: „Nächsten offenen Artikel prüfen“ nach dem Festschreiben.
    assert "zumDurchgang(rid, `${pr.artikel.inventory_no}: ${meldung}`, pr.artikel.id); return; }" in js
    assert "if (zurueck && zurueck.artikel) nachFest = zurueck;" in dg and 'if (zurueck && !$("#dg-weiter", inhalt)) toast(zurueck.meldung);' in dg
    assert '<a class="btn secondary" href="/materialablage/artikel/${n.id}/pruefung/neu?durchgang=${d.id}">Nächsten offenen Artikel prüfen</a>' in dg
    # F4: Liste am Telefon in der Reihenfolge der Dringlichkeit. Seit Phase 6 (Neubewertung 07.12.2026, F17) stehen die
    # Kacheln in derselben Reihenfolge – eine Liste für beide, keine eigene Konstante mehr.
    ue = js[js.index("  async function dashboard() {"):js.index("  /* Erinnerungsmails")]
    assert "const DRINGEND" not in ue and [s for s in re.findall(r'\["(\w+)", ', ue[ue.index("const kacheln = ["):ue.index("const mitZahl")])] == DRINGEND
    assert '<ul class="mat-statuszeilen">${mitZahl.map(' in ue
    assert '<ul class="mat-statuszeilen">' in ue and '<li class="gesamt"><strong>${d.bestand}</strong> <span>Artikel im Bestand</span></li></ul>' in ue
    assert '<a class="s-${s}" href="/materialablage/pruefungen?status=${s}#zu-pruefen">' in ue
    assert 'href="/materialablage/pruefungen?status=${s}#zu-pruefen"><strong>${z[s]}</strong><span>${esc(titel)}</span></a>' in ue
    assert ".mat-statuszeilen { display: none; }" in css and "@container (width < 570px) {" in css
    assert "  .mat-kachelrahmen > :is(.mat-statuskacheln, .mat-nullzeile) { display: none; }" in css
    print("Statisch bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def aufbauen(u):
    """Gliederung „Übung Gliederung“ mit zehn Gurten in einem Prüfdurchgang: einer erledigt, einer ausgenommen, einer in
    Prüfung beim Prüfer, die übrigen offen; Status für die Übersicht: einer überfällig, einer gesperrt, einer bald
    fällig. Dazu eine zweite Gliederung mit einem abschließbaren Durchgang."""
    from test_material import (abschluss, formular_neu, freigeben, katalog_grund, neuer_artikel, starten,
                               unterschrift_hinterlegen)
    ids = katalog_grund(u.adm)
    formular_neu(u.adm, {"kategorie_id": ids["gurte"]}, "Platzhalter-Formular",
                 [{"text": "Platzhalter Band", "art": "yesno", "soll": "nein"}])
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, gid, u.ids["pruefer"], recht)
    unterschrift_hinterlegen(u.app, u.ids["pruefer"])
    artikel = [neuer_artikel(u.adm, ids["gurt"], gid, serial_no=f"PLATZHALTER-{n}", manufactured_on="2025-01") for n in range(10)]
    r = u.adm.post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang"})
    assert r.status_code == 201, r.get_json()
    rid = r.json["durchgang"]["id"]
    from einfuehrung_browser import PASSWORT, mail
    p = u._anmelden(mail("pruefer"), PASSWORT)
    pid = starten(p, artikel[0]["id"], durchgang_id=rid).json["pruefung"]["id"]
    assert abschluss(p, pid, ergebnis="einsatzbereit").status_code == 200
    assert u.adm.post(f"{API}/durchgaenge/{rid}/ausnehmen", json={"item_id": artikel[1]["id"], "grund": "Platzhalter"}).status_code == 200
    assert starten(p, artikel[2]["id"], durchgang_id=rid).status_code == 201
    heute = datetime.date.today()
    u.sql("UPDATE mat_item SET last_inspected_on = ?, next_due_on = ? WHERE id = ?",
          ((heute - datetime.timedelta(days=400)).isoformat(), (heute - datetime.timedelta(days=30)).isoformat(), artikel[3]["id"]))
    u.sql("UPDATE mat_item SET lock_state = 'gesperrt', lock_reason = 'Platzhalter' WHERE id = ?", (artikel[4]["id"],))
    u.sql("UPDATE mat_item SET last_inspected_on = ?, next_due_on = ? WHERE id = ?",
          ((heute - datetime.timedelta(days=300)).isoformat(), (heute + datetime.timedelta(days=5)).isoformat(), artikel[5]["id"]))
    # Zweite Gliederung: ein Artikel, ausgenommen – der Durchgang lässt sich abschließen.
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter Zwei", "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    zwei = r.json["ordner"]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, zwei, u.ids["pruefer"], recht)
    a = neuer_artikel(u.adm, ids["gurt"], zwei, serial_no="PLATZHALTER-Z", manufactured_on="2025-01")
    r = u.adm.post(f"{API}/durchgaenge", json={"folder_id": zwei, "titel": "Platzhalter-Fertig"})
    assert r.status_code == 201, r.get_json()
    fertig = r.json["durchgang"]["id"]
    assert u.adm.post(f"{API}/durchgaenge/{fertig}/ausnehmen", json={"item_id": a["id"], "grund": "Platzhalter"}).status_code == 200
    return {"gid": gid, "rid": rid, "fertig": fertig, "artikel": [x["id"] for x in artikel]}


UE_LAGE = r"""(() => {
  const sicht = (e) => e && e.getClientRects().length > 0;
  const h2 = [...document.querySelectorAll('#mat-inhalt h2')].find((x) => x.textContent.startsWith('Als Nächstes'));
  const zeilen = [...document.querySelectorAll('.mat-statuszeilen > li')].filter(sicht);
  return { kacheln: [...document.querySelectorAll('.mat-statuskacheln .mat-kachel')].filter(sicht).map((k) => [k.querySelector('strong').textContent, k.getAttribute('href')]),
           nullzeile: sicht(document.querySelector('.mat-nullzeile')),
           zeilen: zeilen.map((li) => { const a = li.querySelector('a'), r = (a || li).getBoundingClientRect();
             return { text: li.textContent.replace(/\u00ad/g, '').replace(/\s+/g, ' ').trim(), href: a ? a.getAttribute('href') : null, h: r.height, w: r.width, l: Math.round(r.left), o: Math.round(r.top) }; }),
           breit: document.querySelector('.mat-kachelrahmen').getBoundingClientRect().width,
           naechste: h2 ? Math.round(h2.getBoundingClientRect().top + scrollY) : null,
           seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth };
})()"""

TITEL = {"ueberfaellig": "überfällig", "gesperrt": "gesperrt", "lebensdauer": "Lebensdauer erreicht",
         "neu": "neu (Eingangsprüfung)", "einsatzbereit": "einsatzbereit"}


def uebersicht(u, ids):
    from einfuehrung_browser import PASSWORT, mail
    w = u._anmelden(mail("materialwart"), PASSWORT)
    start = w.get(f"{API}/start").json
    z = start["zaehlung"]
    erwartet = [(s, z[s]) for s in DRINGEND if z[s]]
    assert [s for s, _ in erwartet][:2] == ["ueberfaellig", "gesperrt"], erwartet      # die Testdaten decken die Reihenfolge ab
    werte = {}
    for breite, hoehe, touch in ((*TELEFON, True), (768, 1024, True), (1280, 900, False)):
        s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
        wo = ("Übersicht", breite)
        try:
            s.oeffnen("/materialablage", warten=0.5)
            assert da(s, "document.querySelector('.mat-kachelrahmen')", 15), wo
            ohne_angebot(s)
            m = s.js(UE_LAGE)
            assert m["seitlich"] <= 0, (wo, "waagerecht")
            if breite <= 400:
                assert not m["kacheln"] and not m["nullzeile"], (wo, m)
                texte = [x["text"] for x in m["zeilen"]]
                assert texte == [f"{n} {TITEL.get(st, '')}".strip() if st != "bald_faellig" else f"{n} bald fällig ({start['schwelle_tage']} Tage)"
                                 for st, n in erwartet] + [f"{start['bestand']} Artikel im Bestand"], (wo, texte)
                assert [x["href"] for x in m["zeilen"]] == [f"/materialablage/pruefungen?status={st}#zu-pruefen" for st, _ in erwartet] + [None], (wo, m)
                # Zwei Spalten, der Bestand nicht über die volle Breite; am Finger 44 px hoch.
                assert all(x["w"] < m["breit"] * 0.6 for x in m["zeilen"]), (wo, m["zeilen"])
                assert all(x["h"] >= 44 for x in m["zeilen"]), (wo, m["zeilen"])
                # Tipp auf die Mitte trifft den Link; der Filter „überfällig“ greift auf „Prüfungen“ wie bei der Kachel.
                assert s.klick('.mat-statuszeilen a.s-ueberfaellig') is None
                assert s.warte("location.pathname === '/materialablage/pruefungen' && location.search === '?status=ueberfaellig'", 15), s.js("location.href")
            else:
                assert m["kacheln"] and not m["zeilen"], (wo, m)
                # Seit Phase 6 (F17) wie die Liste am Telefon: das Dringende zuerst, der Bestand zuletzt.
                assert [h for _, h in m["kacheln"]] == [f"/materialablage/pruefungen?status={st}#zu-pruefen" for st, _ in erwartet] + [None], (wo, m["kacheln"])
            werte[breite] = m["naechste"]
            s.sammeln()
            assert not s.fehler, (wo, s.fehler)
        finally:
            s.schliessen()
    print(f"  Übersicht: „Als Nächstes zu prüfen“ bei {werte}")


# Überlauf bei großer Schrift: die Seite und jedes Element, das über den Rand reicht (außer in Rahmen, die selbst rollen).
UEBERLAUF = r"""JSON.stringify((() => { const W = document.documentElement.clientWidth, zu = [];
  const rollt = (el) => { for (let e = el.parentElement; e && e !== document.body; e = e.parentElement) { const o = getComputedStyle(e).overflowX; if (o !== 'visible') return true; } return false; };
  for (const el of document.querySelectorAll('body *')) {
    // Zugeklappte Schublade (inert, außerhalb des Bildes), der Inhalt zugeklappter Menüs (details ohne open – Chromium
    // gibt ihm Rechtecke, zeichnet ihn aber nicht) und Rahmen, die selbst rollen, zählen nicht.
    const klapp = el.closest('details:not([open])');
    if (!el.getClientRects().length || el.closest('[inert]') || (klapp && !el.closest('summary')) || rollt(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.right > W + 0.5 || r.left < -0.5) zu.push(`${el.tagName}.${typeof el.className === 'string' ? el.className : ''} ${Math.round(r.left)}..${Math.round(r.right)}`);
  }
  return { mehr: document.documentElement.scrollWidth - W, zu: zu.slice(0, 6), schrift: parseFloat(getComputedStyle(document.documentElement).fontSize) }; })())"""

LAGE_NORMAL = r"""JSON.stringify((() => { const r = (e) => { const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top + scrollY), Math.round(b.width), Math.round(b.height)]; };
  return { info: [...document.querySelectorAll('#mat-inhalt .info-knopf')].filter((e) => e.getClientRects().length).map(r),
           reiter: [...document.querySelectorAll('.mat-nav .mat-reiter > a')].map(r), nav: r(document.querySelector('.mat-nav')) }; })())"""


def text_200(u, ids):
    """390 px mit 32 px Grundschrift: kein seitlicher Überlauf; bei 16 px dieselbe Lage wie ohne Regel (Vergleich der
    Ausmaße von „i“ und Reitern mit 32 px ist nicht sinnvoll – gemessen wird, dass sie am Finger 44 px bleiben)."""
    seiten = ["/materialablage", "/materialablage/pruefungen", "/materialablage/bestand", f"/materialablage/ordner/{ids['gid']}",
              "/materialablage/katalog", f"/materialablage/artikel/{ids['artikel'][3]}", f"/materialablage/durchgang/{ids['rid']}"]
    for schrift in (32, 16):
        s = u.seite("materialwart", *TELEFON, True, angebot=False)
        try:
            s.b.rufen("Page.setFontSizes", fontSizes={"standard": schrift, "fixed": schrift})
            for pfad in seiten:
                s.oeffnen(pfad, warten=0.5)
                assert da(s, "document.getElementById('mat-inhalt') && !document.querySelector('#mat-inhalt .mat-laedt')", 15), pfad
                ohne_angebot(s)
                # Der Seitenfuß ist app-weit (Paket „Navigation“ bricht die Adressen um) – hier ausgeblendet.
                s.js("(() => { const st = document.createElement('style'); st.textContent = '.seitenfuss { display: none !important; }'; document.head.append(st); return true; })()")
                s.b.warten(0.2)
                m = json.loads(s.js(UEBERLAUF))
                assert m["schrift"] >= schrift * 0.85, (pfad, m)
                assert m["mehr"] <= 0 and not m["zu"], (schrift, pfad, m)
                # Tippflächen bleiben am Finger 44 px: das „i“ und die Reiter.
                lage = json.loads(s.js(LAGE_NORMAL))
                assert all(w >= 44 and h >= 44 for _, _, w, h in lage["info"]), (schrift, pfad, lage["info"])
                assert all(h >= 44 for _, _, _, h in lage["reiter"]), (schrift, pfad, lage["reiter"])
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()
    print("  Text 200 %: kein Überlauf auf", len(seiten), "Seiten")


def cls(u, ids):
    from test_plan_p5b_material import BEOBACHTER, CLS_GRENZE, GERAETE, laden_messen
    werte = {}
    for name, breite, hoehe, touch, mobil, drossel, latenz in GERAETE:
        s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
        try:
            s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=hoehe, deviceScaleFactor=1, mobile=mobil)
            s.b.rufen("Page.addScriptToEvaluateOnNewDocument", source=BEOBACHTER)
            seiten = [("Übersicht", "/materialablage"), ("Durchgang", f"/materialablage/durchgang/{ids['rid']}")]
            for _, pfad in seiten:
                s.oeffnen(pfad, warten=0.3)
                assert da(s, "document.getElementById('mat-inhalt') && !document.querySelector('#mat-inhalt .mat-laedt')", 20), (name, pfad)
                ohne_angebot(s)
                s.js("const n = document.querySelector('#einf-nicht-jetzt'); if (n) n.click(); true")
            if latenz:
                s.b.rufen("Network.emulateNetworkConditions", offline=False, latency=latenz, downloadThroughput=-1, uploadThroughput=-1)
            s.b.rufen("Emulation.setCPUThrottlingRate", rate=drossel)
            try:
                for titel, pfad in seiten:
                    wert, quellen = laden_messen(s, pfad)
                    werte[(name, titel)] = wert
                    assert wert <= CLS_GRENZE, (name, titel, round(wert, 3), quellen)
            finally:
                s.b.rufen("Emulation.setCPUThrottlingRate", rate=1)
            s.sammeln()
            assert not s.fehler, (name, s.fehler)
        finally:
            s.schliessen()
    for (name, titel), wert in sorted(werte.items()):
        print(f"  CLS {name:12} {titel:10} {wert:.4f}")


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        ids = aufbauen(u)
        uebersicht(u, ids)
        print("F4 Übersicht bestanden.")
        text_200(u, ids)
        print("B11 Text 200 % bestanden.")
        cls(u, ids)
        print("CLS bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
