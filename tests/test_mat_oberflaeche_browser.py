"""Oberfläche der Materialablage im Browser – Bausteine, die mehrere Funktionen kreuzen:  python tests/test_mat_oberflaeche_browser.py  oder  pytest …

Navigation, Suchzeile, Ordnerleiste, Brotkrumen, lange Nummern, Info-Symbole, Dialoge, Banner der Artikelseite,
Abschlussleiste der Prüfung, Katalog und Textbreiten in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung)
in Chromium – ohne Chromium „übersprungen“ mit rc 0. Ein Server, ein Chromium mit Maus und eines mit Touch; die Größe
wechselt per Emulation, die Rollen per Cookie (nach about:blank, Entscheidung 16 des Plans). Je Baustein einmal gemessen
(Grundsatz 3 des Plans „Tests der Materialablage nach Funktion umbauen“): Was früher als Quelltext von material.js,
material.css, app.css, common.js und den Vorlagen geprüft wurde (Oberfläche Teil A: test_material_l5, …_uiux_u2,
…_vor_merge_3, …_suchzeile, …_geraetetest4, …_nachtrag_sammel, …_nach_merge, …_dg_archiv, …_vor_merge, …_textbreite,
…_reste, …_ohne_kritisch, …_wuensche_2510, …_feinschliff), steht hier als Verhalten; dazu die Messungen aus
test_audit0712_material (A15 lange Nummern, A4 Brotkrumen und Treffflächen). Was der Server ausliefert (Gerüst, Markup je
Ansicht, Seitentitel), prüft test_mat_oberflaeche.py.

  1. Lange Seriennummern (Audit A15): Ordner bei 1280/1440 (Maus, mit und ohne Spalte „Prüfen“), enge Tabelle (768 Touch),
     Karten (360 Touch), Artikelseite, Dialog „Artikel aufnehmen“, Meine PSA.
  2. Brotkrumen (Reste 2, Runde 3 B-1, Audit A4): Glieder mit „/ “ am folgenden Glied, als umbrechende Reihe; mit der Maus
     24 px Trefffläche ohne Verschieben, am Finger 44 px und „← Elternordner“ in einer Zeile; die Pfadzeile der
     Strömipedia; Häkchen und Rundknopf mit 24 px Trefffläche.
  3. Navigation und Suchzeile am Telefon (Wünsche vom 26./28.10.2026, Gerätetest T2, Runde 3 V4/V8/V9/V11, Liste nach dem
     Merge 11, A10 Ultrawide): „☰“ und die Nummernsuche in der klebenden Zeile, dasselbe Formular, Lupe aus, Esc klappt
     nichts ein, Drehen hängt zurück (die Katalogsuche behält dabei den Fokus); Schublade schließt bei Tippen daneben ohne, bei Esc und „✕“ mit
     Fokus-Rückkehr; Katalog mit eigener Zeile, Prüfung und Produkt mit „☰“ allein; Reiter in eigener Zeile, bei 344 px
     enger; Reiter im Dialog kleben (quer nicht); Ultrawide als zentrierte Gruppe.
  4. Ordnerleiste und Bestandsbaum (Nachtrag Sammelstand 1, UI/UX B3/B14, Geräte-Nachbesserungen, Gerätetest B13).
  5. Übersicht und Prüfungen (Geräte-Nachbesserung: Nullzeile, nebeneinander ab 1600 px; Gerätetest FT9; UI/UX B9).
  6. Artikelseite und angesehene Prüfung (Nachbesserung vor dem Merge: Banner; Liste nach dem Merge 7/8/14; UI/UX B7/B8,
     W1 Norm, Namen als Einheit, Prüfsumme mit „i“, Inventarnummer ohne Umbruch, Ergebnis einmal).
  7. Prüfung (Gerätetest M1/M2/FT10, UI/UX B1/B2/B11, Reste 4): Abschlussleiste eingeklappt, Radiogruppen mit Pfeiltasten,
     Auswahl fett mit Rand, „Festschreiben“ ausgegraut mit Sprung; das Ergebnis einmal (unter 6). Den Festschreib-Dialog
     (Grund, nächste Prüfung) prüft test_mat_pruefung_browser.py.
  8. Katalog (Wunsch 18.10.2026 Produktfoto, UI/UX B4/B6, Runde 3 V1/V3, Liste nach dem Merge 14).
  9. Dialoge, Fehlerkasten, Toast (Nachbesserung B2/B4, UI/UX B12); das Info-Symbol unter 6.
 10. Jahresbericht und Textbreiten (Nachbesserung B1, Zeilenlänge der Hinweis- und Hilfetexte, Feinschliff K-Texte).
Alle Namen und Nummern sind Platzhalter."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, formular_neu, freigeben, jpeg, katalog_grund, mangel_melden, neuer_artikel,  # noqa: E402
                      ordner, produkt_neu, sperren, starten)
from test_mat_antrag_browser import als  # noqa: E402
from test_mat_bestand_browser import alle_zu, da, ohne_fehler, stil, tippe  # noqa: E402


# --- Hilfen -------------------------------------------------------------------------------------------------------------

def groesse(s, breite, hoehe):
    """Dasselbe Chromium in einer anderen Fenstergröße (Drehen, Fold, Ultrawide) – Maus bzw. Touch bleiben."""
    s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=hoehe, deviceScaleFactor=1, mobile=s.touch,
              screenWidth=breite, screenHeight=hoehe)
    s.breite, s.hoehe = breite, hoehe
    # Am Telefon (mobile) ist innerWidth erst mit dem viewport der Seite die Breite – screen gilt immer.
    assert da(s, f"screen.width === {breite} && screen.height === {hoehe}", 5), (breite, hoehe)
    s.js("new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(() => ok(true))))")


def laden(s, pfad, warten_auf="#mat-inhalt h1", zu=True):
    """Seite öffnen und warten, bis warten_auf da ist; offene Hinweise (Dialoge, Übungsangebot) beiseite, außer zu=False."""
    s.oeffnen(pfad, warten=0.2)
    assert da(s, f"document.querySelector({json.dumps(warten_auf)})"), (pfad, warten_auf)
    if zu:
        s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); "
             "document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


def wert_von(s, ausdruck):
    return s.js(f"(() => {{ {ausdruck} }})()")


# --- Aufbau ---------------------------------------------------------------------------------------------------------------

# Seriennummern der Probe (Audit A15): 23 Ziffern ohne Trennstelle, 80 Zeichen (Höchstlänge), lang mit Bindestrichen,
# 24 breite Buchstaben, dazu kurze – 14 Zeichen und genau an der Grenze (16) –, beide mit Bindestrich.
LANG_23 = "00000000000000000000023"
LANG_80 = "PLATZHALTER" + "9" * 69
LANG_STRICH = "PLATZHALTER-NR-LANG-0001-A"
LANG_BREIT = "WMWMWMWMWMWMWMWMWMWMWM24"
KURZ_14 = "PLATZH-NR-0014"
KURZ_16 = "PLATZHALTER-0016"
NUMMERN = (LANG_23, LANG_80, LANG_STRICH, LANG_BREIT, KURZ_14, KURZ_16)


def aufbauen(u):
    """Katalog (zwei Kategorien unter „PSA gegen Absturz“, Gurt und Karabiner mit Formular, Foto am Karabiner).
    „Übung Gliederung“ (Materialwart verwaltet, Prüfer liest und prüft): Lager › Regal mit langem Namen › Fach und ein
    Fahrzeug; im Fach ein Gurt mit acht Journaleinträgen, ein Gurt in Prüfung beim Prüfer und ein geprüfter Karabiner;
    im Fahrzeug ein Karabiner mit Mangel (gesperrt durch die Meldung), ein Gurt gesperrt (Rückruf) mit Mangel dazu und
    ein Gurt nur gesperrt (Verlust); ein offener Prüfdurchgang. „Platzhalter Nummern“ (eigene Gliederung für A15):
    Nummernlager mit einem kurzen Gurt, offener Durchgang, danach die sechs Nummern der Probe (die 80-stellige dem
    Mitglied zugeordnet). Dazu drei Seiten der Strömipedia untereinander."""
    from einfuehrung_browser import PASSWORT, mail
    from mat_welt import unterschrift_hinterlegen
    adm = u.adm
    ids = katalog_grund(adm)
    formular_neu(adm, {"kategorie_id": ids["gurte"]}, "Platzhalter-Formular Gurte",
                 [{"text": "Platzhalter Band", "art": "yesno", "soll": "nein"},
                  {"text": "Platzhalter Naht", "art": "yesno", "soll": "nein"}])
    formular_neu(adm, {"kategorie_id": ids["karabiner"]}, "Platzhalter-Formular Karabiner",
                 [{"text": "Platzhalter Verschluss", "art": "yesno", "soll": "ja"}])
    for n in range(12):                  # genug Produkte, dass die Liste nach der Wahl einer Kategorie oben stehen kann
        produkt_neu(adm, ids["gurte"], f"Platzhalter-Gurt {n:02d}", f"PG-{n:02d}")
    r = adm.post(f"{API}/produkte/{ids['hms']}/bild", data={"file": (jpeg(300, 450), "hms.jpg")}, headers=H,
                 content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    unterschrift_hinterlegen(u.app, u.ids["pruefer"])
    p = u._anmelden(mail("pruefer"), PASSWORT)
    w = u._anmelden(mail("materialwart"), PASSWORT)
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(adm, gid, u.ids["pruefer"], recht)
    lager = ordner(adm, gid, "Platzhalter Lager")
    regal = ordner(adm, lager, "Platzhalter Regal mit einem recht langen Namen für den Umbruch")
    fach = ordner(adm, regal, "Platzhalter Fach")
    ordner(adm, fach, "Platzhalter Kiste")       # vierte Ebene unter der Gliederung (Einrückung gedeckelt)
    fahrzeug = ordner(adm, gid, "Platzhalter Fahrzeug", "fahrzeug")
    d = dict(ids, gid=gid, lager=lager, regal=regal, fach=fach, fahrzeug=fahrzeug)
    # Gurt mit Journal: acht Einträge (Anlegen und sieben Änderungen) – die Artikelseite zeigt die letzten fünf.
    a = neuer_artikel(w, ids["gurt"], fach, serial_no="PLATZH-SN-0001", manufactured_on="2025-01")
    for n in range(7):
        r = w.put(f"{API}/artikel/{a['id']}", json={"notes": f"Platzhalter-Bemerkung {n}"})
        assert r.status_code == 200, r.get_json()
    d["journal"] = a["id"]
    d["pruef"] = neuer_artikel(w, ids["gurt"], fach, serial_no="PLATZH-SN-0002", manufactured_on="2025-01")["id"]
    r = starten(p, d["pruef"])
    assert r.status_code in (200, 201), r.get_json()
    d["pruefung"] = r.json["pruefung"]["id"]
    d["fertig"] = neuer_artikel(w, ids["hms"], fach, serial_no="PLATZH-SN-0003")["id"]
    from mat_welt import pruefung_festschreiben
    d["fertig_pruefung"] = pruefung_festschreiben(p, d["fertig"])
    # Überfällig: geprüft, die nächste Prüfung vor einem Monat (der Status folgt aus next_due_on).
    d["ueber"] = neuer_artikel(w, ids["hms"], lager, serial_no="PLATZH-SN-0007")["id"]
    pruefung_festschreiben(p, d["ueber"])
    u.sql("UPDATE mat_item SET next_due_on = date('now', '-30 days') WHERE id = ?", (d["ueber"],))
    d["mangel"] = neuer_artikel(w, ids["hms"], fahrzeug, serial_no="PLATZH-SN-0004")["id"]
    r = mangel_melden(w, d["mangel"], text="Platzhalter: Schnapper klemmt " + "lang " * 30)
    assert r.status_code in (200, 201), r.get_json()
    d["sperre_mangel"] = neuer_artikel(w, ids["gurt"], fahrzeug, serial_no="PLATZH-SN-0005", manufactured_on="2025-01")["id"]
    sperren(p, d["sperre_mangel"], "rueckruf")
    r = mangel_melden(w, d["sperre_mangel"], text="Platzhalter: Naht offen")
    assert r.status_code in (200, 201), r.get_json()
    d["gesperrt"] = neuer_artikel(w, ids["gurt"], fahrzeug, serial_no="PLATZH-SN-0006", manufactured_on="2025-01")["id"]
    sperren(p, d["gesperrt"], "rueckruf")
    r = adm.post(f"{API}/durchgaenge", json={"folder_id": gid, "titel": "Platzhalter-Durchgang Übung"})
    assert r.status_code == 201, r.get_json()
    d["dg_uebung"] = r.json["durchgang"]["id"]
    # A15: eigene Gliederung, damit die Nummern dort unter sich sind.
    r = adm.post(f"{API}/ordner", json={"name": "Platzhalter Nummern", "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    ng = r.json["ordner"]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(adm, ng, u.ids["pruefer"], recht)
    nlager = ordner(adm, ng, "Platzhalter Nummernlager")
    neuer_artikel(adm, ids["gurt"], nlager, serial_no="PLATZH-NR-0001", manufactured_on="2025-01")
    r = adm.post(f"{API}/durchgaenge", json={"folder_id": ng, "titel": "Platzhalter-Durchgang"})
    assert r.status_code == 201, r.get_json()
    d["durchgang"] = r.json["durchgang"]["id"]
    d["nummern"] = {nr: neuer_artikel(adm, ids["gurt"], nlager, serial_no=nr, manufactured_on="2025-01")["id"]
                    for nr in NUMMERN}
    r = adm.put(f"{API}/artikel/{d['nummern'][LANG_80]}/zuordnung", json={"user_id": u.ids["mitglied"]})
    assert r.status_code == 200, r.get_json()
    d.update(ng=ng, nlager=nlager)
    # Ein DEMO-Bestand (Gliederung und Lager als DEMO markiert, wie der Beispielbestand), den der Materialwart verwaltet.
    r = adm.post(f"{API}/ordner", json={"name": "DEMO-Platzhalter", "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    d["demo"] = r.json["ordner"]["id"]
    d["demo_lager"] = ordner(adm, d["demo"], "DEMO-Platzhalter Lager")
    u.sql("UPDATE mat_folder SET demo = 1 WHERE id IN (?, ?)", (d["demo"], d["demo_lager"]))
    freigeben(adm, d["demo"], u.ids["materialwart"], "verwalten")
    eltern, seiten = None, []
    for titel in ("Platzhalter Start", "Platzhalter Mitte", "Platzhalter Blatt"):
        r = adm.post("/api/wiki/pages", json={"title": titel, "parent_id": eltern, "content": "Platzhaltertext.\n"})
        assert r.status_code == 201, r.get_json()
        eltern = r.json["page"]["id"]
        seiten.append(r.json["page"]["slug"])
    d["seiten"] = seiten
    return d


# --- 1. Lange Seriennummern (Audit A15) -------------------------------------------------------------------------------------

# Jede sichtbare Nummer: Länge, lang?, Zeilen, ragt sie aus dem Fenster oder aus ihrer Zelle/ihrem Kasten?
NUMMERN_JS = r"""(() => { const de = document.documentElement;
  return [...document.querySelectorAll(%s)].filter((e) => e.getClientRects().length).map((e) => {
    const r = e.getBoundingClientRect(), k = (e.closest('td, .dlg-body, .mat-artikeltitel, .mat-psa-karte') || document.body).getBoundingClientRect();
    return { text: e.textContent, lang: e.classList.contains('mat-nr-lang'), zeilen: new Set([...e.getClientRects()].map((x) => Math.round(x.top))).size,
             raus: r.right > de.clientWidth + 0.5 || r.right > k.right + 0.5 }; }); })()"""


def nummern(s, sel="#mat-inhalt .mat-nr"):
    return s.js(NUMMERN_JS % json.dumps(sel))


def nummern_pruefen(liste, ort):
    """Lange Nummern tragen .mat-nr-lang, kurze nicht und stehen in einer Zeile; keine ragt hinaus."""
    assert liste, ort
    for n in liste:
        assert n["lang"] == (len(n["text"]) > 16), (ort, n)
        assert n["lang"] or n["zeilen"] == 1, (ort, n)
        assert not n["raus"], (ort, n)


def nummern_ordner_breit(u, d, s):
    """Ordnerseite bei 1280 und 1440 px (Maus), mit und ohne die Spalte „Prüfen“ – kein waagerechter Bildlauf, die
    Tabelle endet in ihrer Spalte; lange Nummern dürfen umbrechen, kurze stehen in einer Zeile."""
    # Herkunft: test_audit0712_material.py::ordner_breit (Audit vom 07.12.2026, A15).
    for rolle in ("matverwaltung", "pruefer"):
        als(u, s, rolle)
        for breite in (1280, 1440):
            groesse(s, breite, 900)
            for fid in (d["nlager"], d["ng"]):
                laden(s, f"/materialablage/ordner/{fid}", "#mat-inhalt table.mat-artikel .mat-nr")
                ort = (rolle, breite, fid)
                liste = nummern(s, "#mat-inhalt td[data-l='Seriennummer'] .mat-nr")
                assert sorted(n["text"] for n in liste) == sorted(NUMMERN + ("PLATZH-NR-0001",)), (ort, liste)
                nummern_pruefen(liste, ort)
                assert next(n for n in liste if n["text"] == LANG_80)["zeilen"] >= 2, (ort, liste)
                t = s.js("""(() => { const t = document.querySelector('#mat-inhalt table.mat-artikel').getBoundingClientRect();
                  return [Math.round(t.right), Math.round(document.querySelector('#mat-inhalt').getBoundingClientRect().right)]; })()""")
                assert t[0] <= t[1] + 1, (ort, t)
                assert not waagerecht(s), ort
                # Die Regel selbst: lang = normaler Umbruch an jeder Stelle, kurz = ohne Umbruch.
                st = s.js("""(() => { const st = (sel) => { const c = getComputedStyle(document.querySelector(sel)); return [c.whiteSpaceCollapse + '/' + c.textWrapMode, c.overflowWrap]; };
                  return { lang: st('#mat-inhalt .mat-nr.mat-nr-lang'), kurz: st('#mat-inhalt .mat-nr:not(.mat-nr-lang)') }; })()""")
                assert st["lang"] == ["collapse/wrap", "anywhere"] and st["kurz"][0] == "collapse/nowrap", (ort, st)
    groesse(s, 1280, 900)


def nummern_schmal(u, d, t):
    """Die übrigen Gestalten der Liste: enge Tabelle (768 Touch, „SN …“ unter der Inventarnummer) und Karten (360 Touch) –
    kein Bildlauf, kurze Nummern in einer Zeile; die Artikelseite der 80-stelligen Nummer (360 Touch) bricht um."""
    # Herkunft: test_audit0712_material.py::ordner_schmal und ::artikel_psa_dialog.
    als(u, t, "matverwaltung")
    for breite, hoehe in ((768, 1024), (360, 740)):
        groesse(t, breite, hoehe)
        laden(t, f"/materialablage/ordner/{d['nlager']}", "#mat-inhalt table.mat-artikel .mat-nr")
        liste = nummern(t)
        assert {n["text"] for n in liste} == set(NUMMERN + ("PLATZH-NR-0001",)), (breite, liste)
        nummern_pruefen(liste, breite)
        assert not waagerecht(t), breite
    laden(t, f"/materialablage/artikel/{d['nummern'][LANG_80]}", ".mat-artikeltitel .mat-nr")
    liste = nummern(t, ".mat-artikeltitel .mat-nr")
    assert [n["text"] for n in liste] == [LANG_80] and liste[0]["zeilen"] >= 2, liste
    nummern_pruefen(liste, "artikel 360")
    assert not waagerecht(t)


def nummern_artikel_dialog(u, d, s, t):
    """Artikelseite (1280 Maus: die 80 Zeichen passen in eine Zeile), Dialog „Artikel aufnehmen“ im Prüfdurchgang (360
    Touch, 1280 Maus; der Dialog rollt nicht seitlich), Meine PSA des Mitglieds (360 Touch)."""
    # Herkunft: test_audit0712_material.py::artikel_psa_dialog.
    als(u, s, "matverwaltung")
    laden(s, f"/materialablage/artikel/{d['nummern'][LANG_80]}", ".mat-artikeltitel .mat-nr")
    liste = nummern(s, ".mat-artikeltitel .mat-nr")
    assert [n["text"] for n in liste] == [LANG_80], liste
    nummern_pruefen(liste, "artikel 1280")
    for seite in (t, s):
        laden(seite, f"/materialablage/durchgang/{d['durchgang']}", "#mat-inhalt [data-act=\"aufnehmen\"]")
        seite.js("document.querySelector('#mat-inhalt [data-act=\"aufnehmen\"]').click(); true")
        assert da(seite, "document.querySelectorAll('dialog[open] .mat-zw-zeile .mat-nr').length >= 6"), seite.breite
        liste = nummern(seite, "dialog[open] .mat-zw-zeile .mat-nr")
        assert {n["text"] for n in liste} == set(NUMMERN), (seite.breite, liste)
        nummern_pruefen(liste, ("dialog", seite.breite))
        k = seite.js("(() => { const k = document.querySelector('dialog[open] .dlg-body'); return [k.scrollWidth, k.clientWidth]; })()")
        assert k[0] <= k[1] + 1, (seite.breite, k)
        alle_zu(seite)
    als(u, t, "mitglied")
    laden(t, "/materialablage/meine-psa", "#mat-inhalt .mat-nr")
    liste = nummern(t)
    assert [n["text"] for n in liste] == [LANG_80] and liste[0]["zeilen"] >= 2, liste
    nummern_pruefen(liste, "meine-psa")
    assert not waagerecht(t)


# --- 2. Brotkrumen, Häkchen und Rundknopf ------------------------------------------------------------------------------------

# Brotkrumen: je Link Maße, Treffer 11,5 px über und unter der Mitte (elementFromPoint), Lage des Textes (Range) – dazu die
# Lage von Überschrift und Pfadzeile. OHNE schaltet die Regeln für die Maus ab: Damit steht die Seite, wie sie vorher stand.
KRUMEN = r"""((sel, fest) => { const r = (e) => { const b = e.getBoundingClientRect(); return [b.left, b.top + scrollY, b.width, b.height].map((v) => Math.round(v * 10) / 10); };
  const links = [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length);
  return { links: links.map((e) => { const b = e.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2;
      const g = document.createRange(); g.selectNodeContents(e);
      return { text: e.textContent.trim(), b: b.width, h: b.height, text_lage: r(g),
               trifft: [-11.5, 0, 11.5].every((dy) => { const t = document.elementFromPoint(x, y + dy); return Boolean(t && (t === e || e.contains(t))); }) }; }),
    fest: [...document.querySelectorAll(fest)].filter((e) => e.getClientRects().length).map(r) }; })(%s, %s)"""
OHNE = ".mat-pfad a { padding: 0 !important; margin: 0 !important; } .krumen a.krume { min-height: auto !important; min-width: auto !important; }"


def krumen_messen(s, sel, fest):
    """(mit, ohne): die Messung mit den Regeln und – per eingefügtem Stil – ohne sie."""
    mit = s.js(KRUMEN % (json.dumps(sel), json.dumps(fest)))
    s.js(f"(() => {{ const st = document.createElement('style'); st.id = 'a4-ohne'; st.textContent = {json.dumps(OHNE)}; document.head.append(st); return true; }})()")
    ohne = s.js(KRUMEN % (json.dumps(sel), json.dumps(fest)))
    s.js("document.getElementById('a4-ohne').remove(); true")
    return mit, ohne


# Glieder des Pfads: Text, Schrägstrich vorn?, Link-Maße und ob „/ “ in derselben Zeile wie sein Link steht.
GLIEDER = r"""[...document.querySelectorAll('#mat-inhalt .mat-pfad > .mat-pfad-glied')].map((g) => {
  const a = g.querySelector('a'), b = a.getBoundingClientRect(), t = g.firstChild;
  let mitLink = true;
  if (t.nodeType === 3 && t.textContent.trim()) { const r = document.createRange(); r.selectNodeContents(t); const s = r.getBoundingClientRect();
    mitLink = s.top < b.bottom && s.bottom > b.top; }
  return { text: g.textContent, sichtbar: g.getClientRects().length > 0, b: Math.round(b.width), h: Math.round(b.height), mitLink }; })"""


def brotkrumen_glieder(u, d, s, t):
    """Jedes Glied steht in .mat-pfad-glied, der Schrägstrich vorn am folgenden Glied (nie allein am Zeilenende); am
    Rechner kein „← zurück“. Am Finger (768 px) eine umbrechende Reihe mit 44 × 44 px je Link; bis 600 px Inhaltsbreite
    nur „← Elternordner“ in einer Zeile, 44 px hoch, ein langer Name endet mit „…“."""
    # Herkunft: test_material_reste.py::test_brotkrumen_eine_zeile (Reste 2, Plan Phase 5d F38),
    # test_material_vor_merge_3.py::test_materialablage_statisch (B-1), test_material_l5.py::test_geraete_nachbesserung_zwei (V8).
    als(u, s, "materialwart")
    laden(s, f"/materialablage/artikel/{d['journal']}", "#mat-inhalt .mat-pfad a")
    g = s.js(GLIEDER)
    assert [x["text"] for x in g] == ["Übung Gliederung", "/ Platzhalter Lager", "/ Platzhalter Regal mit einem recht langen Namen für den Umbruch",
                                      "/ Platzhalter Fach"], g
    assert all(x["sichtbar"] for x in g), g
    assert stil(s, "#mat-inhalt .mat-pfad-zurueck", "display") == ["none"]
    assert stil(s, "#mat-inhalt .mat-pfad", "lineHeight")[0] != "44px"
    als(u, t, "materialwart")
    groesse(t, 768, 1024)
    laden(t, f"/materialablage/artikel/{d['journal']}", "#mat-inhalt .mat-pfad a")
    assert stil(t, "#mat-inhalt .mat-pfad", "display", "flexWrap", "alignItems", "columnGap", "rowGap") == \
        ["flex", "wrap", "center", "6px", "0px"]
    g = t.js(GLIEDER)
    assert len(g) == 4 and all(x["sichtbar"] and x["b"] >= 44 and x["h"] >= 44 and x["mitLink"] for x in g), g
    assert stil(t, "#mat-inhalt .mat-pfad-zurueck", "display") == ["none"]
    groesse(t, 360, 740)
    for pfad, eltern in ((f"/materialablage/artikel/{d['journal']}", "Platzhalter Fach"),
                         (f"/materialablage/ordner/{d['fach']}", "Platzhalter Regal mit einem recht langen Namen für den Umbruch")):
        laden(t, pfad, "#mat-inhalt .mat-pfad-zurueck a")
        z = t.js("""(() => { const a = document.querySelector('#mat-inhalt .mat-pfad-zurueck a'), c = getComputedStyle(a), r = a.getBoundingClientRect();
          return { text: a.textContent, href: a.getAttribute('href'), versteckt: a.querySelector('[aria-hidden="true"]').textContent,
                   glieder: [...document.querySelectorAll('#mat-inhalt .mat-pfad > .mat-pfad-glied')].filter((g) => g.getClientRects().length).length,
                   h: Math.round(r.height), zeilen: a.getClientRects().length, stil: [c.display, c.whiteSpace, c.textOverflow, c.overflow, c.lineHeight],
                   gekuerzt: a.scrollWidth > a.clientWidth }; })()""")
        assert z["text"] == f"← {eltern}" and z["versteckt"] == "← " and z["glieder"] == 0, z
        assert z["href"].startswith("/materialablage/ordner/"), z
        assert z["h"] >= 44 and z["zeilen"] == 1 and z["stil"] == ["block", "nowrap", "ellipsis", "hidden", "44px"], z
        assert z["gekuerzt"] == (len(eltern) > 30), z


def brotkrumen_maus(u, d, s):
    """Ordnerpfad mit der Maus – jeder Link mindestens 24 px hoch, ein Klick 11,5 px über oder unter der Mitte trifft
    ihn; Text, Überschrift und Knöpfe stehen wie ohne das Polster. Im schmalen Fenster (560 px, Maus) gilt dasselbe für
    „← Elternordner“; am Finger bleibt es bei 44 px (brotkrumen_glieder)."""
    # Herkunft: test_audit0712_material.py::brotkrumen_material (Audit A4 Rest).
    aid = d["nummern"][KURZ_14]
    fest = "#mat-inhalt h1, #mat-inhalt .mat-artikeltitel, #mat-inhalt .btn, #mat-inhalt table"
    als(u, s, "matverwaltung")
    for breite, pfad, erwartet in ((1280, f"/materialablage/ordner/{d['nlager']}", ["Bestand", "Platzhalter Nummern"]),
                                   (1280, f"/materialablage/artikel/{aid}", ["Platzhalter Nummern", "Platzhalter Nummernlager"]),
                                   (560, f"/materialablage/artikel/{aid}", ["← Platzhalter Nummernlager"])):
        groesse(s, breite, 900 if breite > 600 else 800)
        laden(s, pfad, "#mat-inhalt .mat-pfad a")
        s.ruhe(1.0)
        mit, ohne = krumen_messen(s, "#mat-inhalt .mat-pfad a", fest)
        assert [k["text"] for k in mit["links"]] == erwartet, (breite, mit)
        assert all(k["h"] >= 24 and k["b"] >= 24 and k["trifft"] for k in mit["links"]), (breite, mit)
        assert all(k["h"] < 24 and not k["trifft"] for k in ohne["links"]), ("ohne das Polster wäre der Link schon 24 px hoch", ohne)
        assert mit["fest"] and mit["fest"] == ohne["fest"], (breite, mit["fest"], ohne["fest"])
        assert [k["text_lage"] for k in mit["links"]] == [k["text_lage"] for k in ohne["links"]], (breite, mit, ohne)
        assert not waagerecht(s), breite
    groesse(s, 1280, 900)


def brotkrumen_wiki(u, d, s, t):
    """Pfadzeile der Strömipedia mit der Maus – jede verlinkte Krume mindestens 24 × 24 px und so zu treffen; die
    Pfadzeile ist so hoch wie ohne die Regel, der Text steht, wo er stand. Am Finger (Tablet) 44 px wie bisher."""
    # Herkunft: test_audit0712_material.py::brotkrumen_wiki (Audit A4 Rest – dieselbe Regel wie der Ordnerpfad).
    blatt = d["seiten"][2]
    als(u, s, "mitglied")
    for breite in (1280, 1440):
        groesse(s, breite, 900)
        s.oeffnen(f"/stroemipedia/{blatt}", warten=0.3)
        assert da(s, "document.querySelector('.wiki-head .krumen a.krume')"), breite
        s.ruhe(1.0)
        mit, ohne = krumen_messen(s, ".wiki-head .krumen a.krume", ".wiki-head, .wiki-head .krume-text, .wiki-head .btn-row, h1")
        assert mit["links"] and mit["links"][0]["text"] == "Platzhalter Start", (breite, mit)
        assert all(k["h"] >= 24 and k["b"] >= 24 and k["trifft"] for k in mit["links"]), (breite, mit)
        assert all(k["h"] < 24 for k in ohne["links"]), ("ohne die Regel wäre die Krume schon 24 px hoch", ohne)
        assert mit["fest"] and mit["fest"] == ohne["fest"], (breite, mit["fest"], ohne["fest"])
        assert [k["text_lage"] for k in mit["links"]] == [k["text_lage"] for k in ohne["links"]], (breite, mit, ohne)
    groesse(s, 1280, 900)
    als(u, t, "mitglied")
    groesse(t, 1024, 768)
    t.oeffnen(f"/stroemipedia/{blatt}", warten=0.3)
    assert da(t, "document.querySelector('.wiki-head .krumen a.krume')")
    g = t.js("[...document.querySelectorAll('.wiki-head .krumen a.krume')].filter((e) => e.getClientRects().length).map((e) => { const b = e.getBoundingClientRect(); return [b.width, b.height]; })")
    assert g and all(b >= 44 and h >= 44 for b, h in g), g
    groesse(t, 360, 740)


# Häkchen und Rundknopf: Trefffläche um die Mitte des Ziels (beim Häkchen das Label), gemessen über elementFromPoint – der
# Kasten bleibt 20 × 16 bzw. 22 × 22 px.
FLAECHE = r"""((sel) => [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length).map((e) => {
  e.scrollIntoView({ block: 'center' });
  const k = e.getBoundingClientRect(), x = k.left + k.width / 2, y = k.top + k.height / 2;
  return { kasten: [Math.round(k.width), Math.round(k.height)],
           trifft: [[0, 0], [-11.5, 0], [11.5, 0], [0, -11.5], [0, 11.5], [-11.5, -11.5], [11.5, 11.5]].every(([dx, dy]) => {
             const t = document.elementFromPoint(x + dx, y + dy); return Boolean(t && (t === e || e.contains(t))); }) }; }))(%s)"""


def haken_rundknopf(u, d, s):
    """Die Zeilen-Häkchen im Ordner (Label 20 × 16 px) und der Rundknopf der Strömipedia (22 × 22 px) sind mit der Maus
    auf 24 × 24 px zu treffen – die Fläche liegt in ::before (Plan Phase 3/4)."""
    # Herkunft: test_audit0712_material.py::haken_rundknopf (Audit A4 Rest).
    als(u, s, "matverwaltung")
    laden(s, f"/materialablage/ordner/{d['ng']}", "#mat-inhalt .mat-wahl-art")
    h = s.js(FLAECHE % json.dumps("#mat-inhalt td.mat-wahlspalte .mat-wahl-feld, #mat-inhalt th.mat-wahlspalte .mat-wahl-feld"))
    assert len(h) >= 8 and all(x["trifft"] for x in h), h
    assert all(x["kasten"][0] < 24 and x["kasten"][1] < 24 for x in h), ("das Label ist jetzt selbst 24 px groß – Test anpassen", h)
    als(u, s, "mitglied")
    s.oeffnen(f"/stroemipedia/{d['seiten'][2]}", warten=0.3)
    assert da(s, "document.querySelector('.rundknopf')")
    s.ruhe(1.0)
    r = s.js(FLAECHE % json.dumps(".rundknopf"))
    assert r and all(x["trifft"] and x["kasten"] == [22, 22] for x in r), r


# --- 3. Navigation und Suchzeile -----------------------------------------------------------------------------------------------

ZEILE_JS = r"""(() => { const z = document.querySelector('#mat-suchzeile'), nav = document.querySelector('.mat-nav'),
  auf = document.querySelector('#mat-side-auf'), f = document.querySelector('form.mat-suche'), lupe = document.querySelector('#mat-lupe');
  const c = z && getComputedStyle(z), sicht = (e) => Boolean(e && e.getClientRects().length);
  return { zeile: z ? { hidden: z.hidden, ohneFeld: z.classList.contains('ohne-feld'), display: c.display, position: c.position, top: c.top,
                        kinder: [...z.children].map((k) => k.id) } : null,
           formen: document.querySelectorAll('form.mat-suche').length, felder: document.querySelectorAll('input[name="q"]').length,
           formIn: f ? (f.closest('.mat-suchzeile') ? 'zeile' : f.closest('.mat-nav') ? 'nav' : '?') : null,
           aufIn: auf ? (auf.closest('.mat-suchzeile') ? 'zeile' : auf.closest('.mat-nav') ? 'nav' : '?') : null,
           auf: auf ? { text: auf.textContent, h: Math.round(auf.getBoundingClientRect().height), w: Math.round(auf.getBoundingClientRect().width),
                        textPos: getComputedStyle(auf.querySelector('.mat-side-auf-text')).position,
                        textB: Math.round(auf.querySelector('.mat-side-auf-text').getBoundingClientRect().width) } : null,
           lupe: lupe ? { hidden: lupe.hidden, sicht: sicht(lupe), expanded: lupe.getAttribute('aria-expanded') } : null,
           suche: f ? { sicht: sicht(f), submit: getComputedStyle(f.querySelector('button[type="submit"]')).display,
                        ph: f.querySelector('input').placeholder, kurz: f.querySelector('input').dataset.kurz,
                        aria: f.querySelector('input').getAttribute('aria-label'), titel: f.querySelector('input').title } : null,
           nav: nav.className, scrollPadding: getComputedStyle(document.documentElement).scrollPaddingTop,
           aktiv: document.activeElement && (document.activeElement.id || document.activeElement.name || document.activeElement.tagName),
           offen: document.querySelector('#mat-side').classList.contains('open') }; })()"""
VOLL = "Inventar-, Serien-, Herstellernr."
ARIA = "Artikel suchen: Inventar-, Serien- oder Herstellernummer"


def zeile(s):
    return s.js(ZEILE_JS)


def suchzeile_telefon(u, d, t):
    """Übersicht am Telefon: „☰ Ordner“ und die Nummernsuche stehen in der klebenden Zeile oben im Inhalt – dasselbe
    Formular (eines im Dokument, keines mehr in der Navigation), die Lupe aus, „Suchen“ verborgen, „☰“ 44 px mit „Ordner“
    nur zum Vorlesen; ein Wortlaut in Zeile und Navigation; der Bildlauf hält die Zeile frei (quer weniger). Esc im Feld
    klappt nichts ein. Die Schublade schließt beim Tippen daneben ohne Fokus-Rückkehr, bei Esc und „✕“ mit; Drehen hängt
    Knopf und Formular zurück in die Navigation und schließt die Schublade."""
    # Herkunft: test_material_suchzeile.py::test_skript_haengt_um, ::test_stil (Wünsche vom 28.10.2026),
    # test_material_geraetetest4.py::test_t2_ein_platzhalter, test_material_nachtrag_sammel.py::
    # test_changelog_fokus_und_readme_csv (Fokus nach Zurück, Esc, „✕“), test_material_l5.py::test_geraete_nachbesserung_zwei
    # (V9 Platzhalter), test_material_vor_merge_3.py::test_materialablage_statisch (V8 „☰“ nicht im Namen).
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    for pfad in ("/materialablage", "/materialablage/pruefungen"):
        laden(t, pfad)
        z = zeile(t)
        assert z["zeile"] == {"hidden": False, "ohneFeld": False, "display": "flex", "position": "sticky", "top": "52px",
                              "kinder": ["mat-side-auf", "mat-suche"]}, (pfad, z)
        assert z["formen"] == 1 and z["felder"] == 1 and z["formIn"] == "zeile" and z["aufIn"] == "zeile", (pfad, z)
        assert z["lupe"]["hidden"] and not z["lupe"]["sicht"] and z["suche"]["submit"] == "none", (pfad, z)
        assert z["auf"]["h"] >= 44 and z["auf"]["w"] >= 44 and z["auf"]["text"] == "☰ Ordner", (pfad, z)
        assert z["auf"]["textPos"] == "absolute" and z["auf"]["textB"] <= 1, (pfad, z)
        assert z["suche"]["ph"] == VOLL and z["suche"]["aria"] == ARIA, (pfad, z)
        assert z["scrollPadding"] == "126px", (pfad, z)          # Kopfleiste 52 + 74
    # Esc im Feld der Zeile: nichts klappt ein.
    t.js("document.querySelector('#mat-suche input').focus(); true")
    t.taste()
    z = zeile(t)
    assert z["formIn"] == "zeile" and z["suche"]["sicht"] and "suche-offen" not in z["nav"] and z["aktiv"] == "q", z
    # Schublade: Tippen daneben schließt ohne, Esc und „✕“ mit Fokus-Rückkehr auf „☰“.
    tippe(t, "#mat-side-auf")
    assert da(t, "document.querySelector('#mat-side').classList.contains('open') && document.querySelector('#mat-side-auf').getAttribute('aria-expanded') === 'true'", 5)
    t.b.warten(0.4)
    t.js("document.querySelector('#mat-inhalt h2').click(); true")
    assert da(t, "!document.querySelector('#mat-side').classList.contains('open')", 5)
    assert t.js("document.activeElement.id") != "mat-side-auf"
    for zu in ("esc", "x"):
        tippe(t, "#mat-side-auf")
        assert da(t, "document.querySelector('#mat-side').classList.contains('open')", 5), zu
        t.b.warten(0.4)
        if zu == "esc":
            t.taste()
        else:
            tippe(t, "#mat-side-zu")
        assert da(t, "!document.querySelector('#mat-side').classList.contains('open') && document.activeElement.id === 'mat-side-auf'", 5), zu
    # Drehen: offene Schublade zu, Knopf und Formular in die Navigation (Leiste daneben), der Fokus bleibt im Feld.
    tippe(t, "#mat-side-auf")
    assert da(t, "document.querySelector('#mat-side').classList.contains('open')", 5)
    t.b.warten(0.4)
    groesse(t, 1280, 900)
    assert da(t, "document.querySelector('form.mat-suche').closest('.mat-nav') && document.querySelector('#mat-suchzeile').hidden", 5)
    z = zeile(t)
    assert z["formIn"] == "nav" and z["aufIn"] == "nav" and not z["offen"], z
    groesse(t, 360, 740)
    assert da(t, "document.querySelector('form.mat-suche').closest('.mat-suchzeile')", 5)
    assert not zeile(t)["offen"]                                               # zurück am Telefon: weiter zu
    # (Den Fokus behält beim Drehen das Suchfeld des Katalogs – suchzeile_katalog_pruefung. Die Nummernsuche verliert ihn:
    # beim Umhängen ist ihr Ziel noch verborgen – App-Befund im Bericht oberflaeche_a.)
    groesse(t, 1280, 900)
    assert da(t, "document.querySelector('form.mat-suche').closest('.mat-nav')", 5)
    z = zeile(t)
    assert z["suche"]["ph"] == VOLL and z["suche"]["sicht"], z               # ein Wortlaut in Zeile und Navigation (T2)
    groesse(t, 740, 360)                                                      # quer: Zeile oben am Rand, weniger Abstand
    assert da(t, "document.querySelector('form.mat-suche').closest('.mat-suchzeile')", 5)
    z = zeile(t)
    assert z["zeile"]["top"] == "0px" and z["scrollPadding"] == "68px", z
    groesse(t, 344, 882)                                                      # Fold zugeklappt: die kurze Fassung
    assert da(t, f"document.querySelector('#mat-suche input').placeholder !== {json.dumps(VOLL)}", 5)
    z = zeile(t)
    assert z["suche"]["ph"] in z["suche"]["kurz"].split("|") and z["suche"]["aria"] == ARIA, z
    # Reiter am Telefon in eigener Zeile (V4); bis 350 px rücken sie enger (Liste nach dem Merge 11).
    r = t.js("""(() => { const c = (sel) => getComputedStyle(document.querySelector(sel));
      return [c('.mat-nav .mat-reiter').order, c('.mat-nav .mat-reiter').flexBasis, c('.mat-reiter > a').paddingLeft,
              Math.round(document.querySelector('.mat-reiter > a').getBoundingClientRect().height)]; })()""")
    assert r == ["3", "100%", "4px", 44] or r[:3] == ["3", "100%", "4px"] and r[3] >= 44, r
    groesse(t, 360, 740)
    assert t.js("getComputedStyle(document.querySelector('.mat-reiter > a')).paddingLeft") == "6px"


def suchzeile_katalog_pruefung(u, d, t):
    """Katalog am Telefon: keine Nummernsuche und keine #mat-suchzeile – die eigene Zeile (Suchfeld 44 px, kurzer
    Platzhalter, voller Name) steht über der Überschrift, „☰ Kategorien“ ist dort hineingewandert (derselbe Knopf, „Kategorien“
    nur zum Vorlesen); die Wahl einer Kategorie aus der Schublade schließt sie, der Fokus kehrt auf „☰“ zurück und die Liste
    steht oben. Produktseite und Prüfung: die Zeile mit „☰“ allein (klebt nicht), die Prüfung ohne Suche und Lupe; auf dem
    Tablet in der Prüfung wartet die Suche hinter der Lupe, Esc klappt sie ein (V4)."""
    # Herkunft: test_material_l5.py::test_katalog_ohne_nummernsuche_knopf_in_suchzeile (Oberfläche),
    # test_material_suchzeile.py::test_katalog_unveraendert, test_material_vor_merge_3.py::test_materialablage_statisch (V1
    # Liste oben, V4 Nummernsuche zu, V8), test_material_l5.py::test_geraete_nachbesserung (#kat-q 44 px),
    # test_material_l5.py::test_geraete_nachbesserung_zwei (V9 Katalogsuche nach der Feldbreite).
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    laden(t, "/materialablage/katalog", "#kat-liste table")
    k = t.js("""(() => { const k = document.querySelector('.mat-suchzeile-kopf'), q = document.querySelector('#kat-q'), auf = document.querySelectorAll('#mat-side-auf');
      return { zeile: Boolean(document.querySelector('#mat-suchzeile')), imInhalt: k.parentElement.id, vorH1: Boolean(k.compareDocumentPosition(document.querySelector('#mat-inhalt h1')) & 4),
               auf: auf.length, aufIn: auf[0].parentElement === k, aufText: auf[0].textContent, aufH: Math.round(auf[0].getBoundingClientRect().height),
               textPos: getComputedStyle(auf[0].querySelector('.mat-side-auf-text')).position,
               formen: document.querySelectorAll('form.mat-suche').length, lupe: Boolean(document.querySelector('#mat-lupe')),
               qh: Math.round(q.getBoundingClientRect().height), ph: q.placeholder, kurz: q.dataset.kurz, aria: q.getAttribute('aria-label'), lang: q.dataset.lang }; })()""")
    assert not k["zeile"] and k["imInhalt"] == "mat-inhalt" and k["vorH1"] and k["auf"] == 1 and k["aufIn"], k
    assert k["aufText"] == "☰ Kategorien" and k["aufH"] >= 44 and k["textPos"] == "absolute", k
    assert k["formen"] == 0 and not k["lupe"] and k["qh"] >= 44, k
    assert k["aria"] == k["lang"] == "Produkte suchen: Hersteller, Modell, Bemerkung, Artikelnummer, Norm", k
    assert k["ph"] in [k["lang"]] + k["kurz"].split("|") and k["ph"] != k["lang"], k
    t.js("scrollTo(0, 600); true")
    tippe(t, "#mat-side-auf")
    assert da(t, "document.querySelector('#mat-side').classList.contains('open')", 5)
    t.b.warten(0.4)
    tippe(t, "#mat-side .mat-tree a[href*='kategorie=']")
    assert da(t, "!document.querySelector('#mat-side').classList.contains('open') && document.activeElement.id === 'mat-side-auf'", 5)
    assert da(t, "document.querySelector('#kat-liste table')", 5)
    # Die Liste steht oben direkt unter der klebenden Zeile (der Katalog hat dafür genug Produkte).
    lage = t.js("""(() => { const z = document.querySelector('.mat-suchzeile-kopf').getBoundingClientRect(), l = document.querySelector('#kat-liste').getBoundingClientRect();
      return [Math.round(z.bottom), Math.round(l.top), Math.round(scrollY)]; })()""")
    assert abs(lage[0] - lage[1]) <= 2 and lage[2] > 0, lage
    # Drehen: die Suchzeile des Katalogs steht breit rechts in der Reiterzeile, schmal wieder über der Überschrift – der
    # Fokus bleibt im Feld (umhaengen).
    t.js("document.querySelector('#kat-q').focus({ preventScroll: true }); true")
    groesse(t, 1280, 900)
    assert da(t, "document.querySelector('.mat-nav > .mat-suchzeile-kopf') && document.activeElement.id === 'kat-q'", 5)
    groesse(t, 360, 740)
    assert da(t, "document.querySelector('#mat-inhalt > .mat-suchzeile-kopf') && document.activeElement.id === 'kat-q'", 5)
    # Produkt und Prüfung: „☰“ allein in der Zeile.
    for rolle, pfad, warten in (("materialwart", f"/materialablage/katalog/produkt/{d['hms']}", "#mat-inhalt h1"),
                                ("pruefer", f"/materialablage/pruefung/{d['pruefung']}", "#mat-inhalt h1")):
        als(u, t, rolle)
        laden(t, pfad, warten)
        z = zeile(t)
        assert z["zeile"]["kinder"] == ["mat-side-auf"] and z["zeile"]["ohneFeld"] and not z["zeile"]["hidden"], (pfad, z)
        assert z["zeile"]["position"] != "sticky", (pfad, z)
        if "pruefung" in pfad:
            assert z["formIn"] == "nav" and not z["suche"]["sicht"] and z["lupe"] and not z["lupe"]["sicht"], z
        else:
            assert z["formen"] == 0, z
    groesse(t, 660, 1000)
    laden(t, f"/materialablage/pruefung/{d['pruefung']}")
    assert da(t, "document.querySelector('.mat-nav').classList.contains('eng') && !document.querySelector('#mat-lupe').hidden", 5)
    z = zeile(t)
    assert not z["suche"]["sicht"] and z["lupe"]["sicht"] and z["lupe"]["expanded"] == "false", z
    tippe(t, "#mat-lupe")
    assert da(t, "document.querySelector('.mat-nav').classList.contains('suche-offen') && document.activeElement.name === 'q'", 5)
    z = zeile(t)
    assert z["suche"]["sicht"] and z["lupe"]["expanded"] == "true", z
    t.taste()
    assert da(t, "!document.querySelector('.mat-nav').classList.contains('suche-offen') && document.activeElement.id === 'mat-lupe'", 5)
    groesse(t, 360, 740)


def reiter_im_dialog_und_ultrawide(u, d, s, t):
    """Die Reiter im Dialog „Ordner bearbeiten“ (Freigaben als Reiter, mit Pfeiltasten) kleben oben (V9), Telefon quer
    nicht (V11); auf dem Ultrawide stehen
    Ordnerleiste und Inhalt als zentrierte Gruppe von 2100 px, der Inhalt beginnt direkt neben der Leiste, ab 2101 px mit
    Linie links an der Leiste (A10)."""
    # Herkunft: test_material_vor_merge_3.py::test_materialablage_statisch (V9/V11), test_material_uiux_u2.py::test_a10_ultrawide,
    # test_material_l5.py::test_oberflaeche_rechte_je_ordner (Freigaben-Reiter statt Dialog).
    als(u, s, "materialwart")
    laden(s, f"/materialablage/ordner/{d['gid']}?freigaben", "dialog[open] .c-tabs.mat-reiter", zu=False)
    assert stil(s, "dialog[open] .c-tabs.mat-reiter", "position", "top") == ["sticky", "-18px"]
    # Die Reiter sind zugänglich (Freigaben als Reiter in „Ordner bearbeiten“, kein eigener Dialog): tablist/tab/tabpanel,
    # aria-selected, Pfeiltasten wechseln den Reiter.
    REITER = """(() => { const l = document.querySelector('dialog[open] [role=tablist]'), r = [...l.querySelectorAll('[role=tab]')];
      return { reiter: r.map((x) => [x.textContent.trim(), x.getAttribute('aria-selected')]), fokus: document.activeElement && document.activeElement.textContent.trim(),
               panel: [...document.querySelectorAll('dialog[open] [role=tabpanel]')].filter((p) => !p.hidden).length, dialoge: document.querySelectorAll('dialog[open]').length }; })()"""
    r = s.js(REITER)
    gewaehlt = [n for n, a in r["reiter"] if a == "true"]
    assert len(r["reiter"]) >= 2 and len(gewaehlt) == 1 and gewaehlt[0].startswith("Freigaben") and r["panel"] == 1 and r["dialoge"] == 1, r
    s.js("document.querySelector('dialog[open] [role=tab][aria-selected=true]').focus(); true")
    s.taste("ArrowLeft")
    assert da(s, "document.activeElement.getAttribute('role') === 'tab' && document.activeElement.getAttribute('aria-selected') === 'true' && !document.activeElement.textContent.trim().startsWith('Freigaben')", 5), s.js(REITER)
    s.taste("ArrowRight")
    assert da(s, "document.activeElement.getAttribute('aria-selected') === 'true' && document.activeElement.textContent.trim().startsWith('Freigaben')", 5), s.js(REITER)
    alle_zu(s)
    als(u, t, "materialwart")
    groesse(t, 740, 360)
    laden(t, f"/materialablage/ordner/{d['gid']}?freigaben", "dialog[open] .c-tabs.mat-reiter", zu=False)
    assert stil(t, "dialog[open] .c-tabs.mat-reiter", "position") == ["static"]
    alle_zu(t)
    groesse(t, 360, 740)
    for breite, linie in ((2400, "1px"), (2000, "0px")):
        groesse(s, breite, 1000)
        laden(s, f"/materialablage/ordner/{d['gid']}")
        m = s.js("""(() => { const sh = document.querySelector('.mat-shell.mit-leiste').getBoundingClientRect(), side = document.querySelector('.mat-shell > .mat-side'),
          page = document.querySelector('.mat-shell > .page');
          return { b: Math.round(sh.width), l: Math.round(sh.left), r: Math.round(document.documentElement.clientWidth - sh.right), seite: Math.round(side.getBoundingClientRect().right),
                   inhalt: Math.round(page.getBoundingClientRect().left), rand: getComputedStyle(page).marginLeft, linie: getComputedStyle(side).borderLeftWidth }; })()""")
        if breite > 2100:
            assert m["b"] == 2100 and abs(m["l"] - m["r"]) <= 1, m
        assert m["rand"] == "0px" and m["inhalt"] - m["seite"] <= 1 and m["linie"] == linie, (breite, m)
    groesse(s, 1280, 900)


# --- 4. Ordnerleiste und Bestandsbaum -------------------------------------------------------------------------------------------

KLAPP_JS = r"""((wurzel) => [...document.querySelectorAll(wurzel + ' .tg')].map((b) => {
  const svg = b.querySelector('svg'), c = svg && getComputedStyle(svg), r = svg && svg.getBoundingClientRect(), a = b.parentElement.querySelector('a');
  return { name: a ? a.textContent.trim() : '', svg: svg ? svg.outerHTML : b.innerHTML, expanded: b.getAttribute('aria-expanded'), label: b.getAttribute('aria-label'),
           tab: b.getAttribute('tabindex'), versteckt: b.getAttribute('aria-hidden'),
           mass: svg ? [Math.round(r.width), Math.round(r.height), c.display, c.fill, c.stroke === getComputedStyle(b).color, c.strokeWidth, c.transform, c.visibility, c.opacity] : null }; }))(%s)"""
KLAPPZEICHEN = '<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M6 3.5L10.5 8 6 12.5"></path></svg>'


def ordnerleiste(u, d, s, t):
    """Ordnerleiste am Rechner: Klappknöpfe mit dem gezeichneten Klappzeichen des Seitenbaums (14 px, Strich in der
    Schriftfarbe, offen um 90° gedreht), Bezug im Namen und aria-expanded, das beim Klappen wechselt; Blätter mit leerem,
    unsichtbarem Platzhalter. Einzug mit Führungslinie ab der zweiten Ebene, ab der dritten wenig Einzug; lange Namen
    brechen um (Block, kein „…“). Kategorien im Katalog ebenso, „alle Kategorien“ mit leerem Platzhalter. Am Finger: Namen
    und Klappknöpfe 44 px, der Knopf in der Einrückung (nicht über dem Namen), kein Überstand in den Innenrand. Die
    Pfadzeile der Strömipedia behält ihre Regeln."""
    # Herkunft: test_material_nachtrag_sammel.py::test_klappzeichen_wie_im_seitenbaum, ::test_klappzeichen_sichtbar_gerendert
    # (vorher mit Node.js), ::test_folgen_der_seitenbaum_regeln_auf_den_materialbaum; test_material_uiux_u2.py::
    # test_b3_b4_leiste_und_katalog (B3), ::test_b5_b14_mangel (B14); test_material_l5.py::test_geraete_nachbesserung,
    # ::test_geraete_nachbesserung_zwei (B4, Tippflächen); test_material_plan_p2-Regel „kein … am Finger“ (F3).
    als(u, s, "materialwart")
    laden(s, f"/materialablage/ordner/{d['fach']}")
    k = s.js(KLAPP_JS % json.dumps("#mat-side .mat-tree"))
    mit = [x for x in k if x["versteckt"] != "true"]
    assert [x["name"] for x in mit] == ["Übung Gliederung", "Platzhalter Lager", "Platzhalter Regal mit einem recht langen Namen für den Umbruch"] \
        or [x["name"] for x in mit][:3] == ["DEMO-Platzhalter", "Übung Gliederung", "Platzhalter Lager"], k
    for x in mit:
        assert x["svg"] == KLAPPZEICHEN and x["label"] == f"Unterordner von {x['name']}", x
        assert x["mass"][:6] == [14, 14, "block", "none", True, "2px"] and x["mass"][7:] == ["visible", "1"], x
        # Offen gedreht (90°), zu nicht.
        assert (x["mass"][6] == "matrix(0, 1, -1, 0, 0, 0)") == (x["expanded"] == "true"), x
    blaetter = [x for x in k if x["versteckt"] == "true"]
    assert blaetter and all(x["svg"] == "" and x["tab"] == "-1" and x["expanded"] is None for x in blaetter), blaetter
    lager = next(x for x in mit if x["name"] == "Platzhalter Lager")
    assert lager["expanded"] == "true", lager
    s.js("""[...document.querySelectorAll('#mat-side .mat-tree .tg')].find((b) => b.getAttribute('aria-label') === 'Unterordner von Platzhalter Lager').click(); true""")
    # (Das Drehen ist ein Übergang – auf sein Ende warten.)
    assert da(s, """getComputedStyle([...document.querySelectorAll('#mat-side .mat-tree .tg')].find((b) => b.getAttribute('aria-label')
      === 'Unterordner von Platzhalter Lager').querySelector('svg')).transform === 'none'""", 5)
    zu = s.js(KLAPP_JS % json.dumps("#mat-side .mat-tree"))
    lager = next(x for x in zu if x["name"] == "Platzhalter Lager")
    assert lager["expanded"] == "false" and lager["mass"][6] == "none", lager
    assert s.js("""[...document.querySelectorAll('#mat-side .mat-tree .tg')].find((b) => b.getAttribute('aria-label') === 'Unterordner von Platzhalter Lager').closest('li').classList.contains('collapsed')""")
    s.js("""[...document.querySelectorAll('#mat-side .mat-tree .tg')].find((b) => b.getAttribute('aria-label') === 'Unterordner von Platzhalter Lager').click(); true""")
    e = s.js("""(() => { const uls = [...document.querySelectorAll('#mat-side .mat-tree ul')], c = (e) => getComputedStyle(e);
      const tief = (e) => { let n = 0; for (let x = e.parentElement; x && !x.classList.contains('mat-tree'); x = x.parentElement) if (x.tagName === 'UL') n++; return n; };
      const lang = [...document.querySelectorAll('#mat-side .mat-tree a')].find((a) => a.textContent.includes('langen Namen'));
      return { ebenen: uls.map((u) => [tief(u), c(u).borderLeftWidth, c(u).marginLeft, c(u).paddingLeft]),
               lang: [c(lang).display, c(lang).whiteSpace, c(lang).overflowWrap, c(lang).textOverflow, c(lang).hyphens, lang.getClientRects().length && Math.round(lang.getBoundingClientRect().height)],
               zeile: Math.round(parseFloat(c(lang).lineHeight)) }; })()""")
    assert e["ebenen"] and all(linie == "1px" and rand != "0px" for _, linie, rand, _ in e["ebenen"]), e   # Linie ab Ebene 2
    assert e["lang"][:5] == ["block", "normal", "break-word", "clip", "auto"] and e["lang"][5] > e["zeile"] * 1.5, e
    # Kategorien im Katalog.
    laden(s, "/materialablage/katalog", "#mat-side .mat-tree .tg")
    k = s.js(KLAPP_JS % json.dumps("#mat-side .mat-tree"))
    assert k[0]["svg"] == "" and k[0]["versteckt"] == "true", k[0]                     # „alle Kategorien“
    psa = next(x for x in k if x["name"] == "PSA gegen Absturz")
    assert psa["svg"] == KLAPPZEICHEN and psa["label"] == "Unterkategorien von PSA gegen Absturz", psa
    # Am Finger, in der Schublade.
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    laden(t, f"/materialablage/ordner/{d['fach']}")
    tippe(t, "#mat-side-auf")
    assert da(t, "document.querySelector('#mat-side').classList.contains('open')", 5)
    t.b.warten(0.4)
    f = t.js("""(() => { const c = (e) => getComputedStyle(e), baum = document.querySelector('#mat-side .mat-tree');
      const zeilen = [...baum.querySelectorAll('.row')].filter((r) => r.getClientRects().length).map((r) => {
        const b = r.querySelector('.tg').getBoundingClientRect(), a = r.querySelector('a').getBoundingClientRect();
        const z = r.querySelector('.tg svg'), zr = z ? Math.round(b.right - z.getBoundingClientRect().right) : 3;
        return [Math.round(b.width), Math.round(b.height), Math.round(a.height), b.right <= a.left + 0.5, c(r).alignItems,
                c(r.querySelector('a')).paddingLeft, zr, parseFloat(c(r.querySelector('.tg')).marginLeft)]; });
      const lang = [...baum.querySelectorAll('a')].find((a) => a.textContent.includes('langen Namen'));
      const tief = (e) => { let n = 0; for (let x = e.parentElement; x && x !== baum; x = x.parentElement) if (x.tagName === 'UL') n++; return n; };
      return { zeilen, rand: c(baum).marginRight, lang: [c(lang).textOverflow, c(lang).whiteSpace, lang.scrollWidth <= lang.clientWidth + 1],
               ebenen: [...baum.querySelectorAll('ul')].map((u) => [tief(u), c(u).marginLeft, c(u).paddingLeft]) }; })()""")
    assert f["rand"] == "0px" and f["lang"] == ["clip", "normal", True], f
    # Ab der dritten Ebene rückt jede nur noch wenig ein.
    assert any(tiefe >= 2 for tiefe, _, _ in f["ebenen"]), f
    assert all((rand, innen) == ("0px", "7px") for tiefe, rand, innen in f["ebenen"] if tiefe >= 2), f
    assert all(rand != "0px" for tiefe, rand, _ in f["ebenen"] if tiefe < 2), f
    # Knopf und Name je 44 px, der Knopf links in der Einrückung (negativer Rand) und nicht über dem Namen, sein Zeichen
    # rechts darin (3 px Innenabstand), Zähler und Knopf mittig in der Zeile.
    assert all(b >= 44 and h >= 44 and a >= 44 and frei and zeile == "center" and pl == "6px" and zr == 3 and ml < 0
               for b, h, a, frei, zeile, pl, zr, ml in f["zeilen"]), f
    # Zurück (Verlauf) schließt die Schublade, der Fokus kehrt zu „☰“ zurück (Esc und „✕“: suchzeile_telefon).
    t.js("history.back(); true")
    assert da(t, "!document.querySelector('#mat-side').classList.contains('open') && document.activeElement && document.activeElement.id === 'mat-side-auf'", 5), \
        t.js("[location.href, document.activeElement && document.activeElement.outerHTML.slice(0, 80)]")
    assert t.js("location.pathname") == f"/materialablage/ordner/{d['fach']}"
    # Der Seitenbaum der Strömipedia (app.css) bleibt, wie er war: Überstand rechts, Zeilen oben bündig, Gliederung fett.
    als(u, t, "mitglied")
    groesse(t, 1024, 768)
    t.oeffnen(f"/stroemipedia/{d['seiten'][2]}", warten=0.3)
    assert da(t, "document.querySelector('.tree:not(.mat-tree) .row')")
    w = t.js("""(() => { const b = document.querySelector('.tree:not(.mat-tree)'), c = (e) => getComputedStyle(e);
      return [c(b).marginRight, c(b.querySelector('.row')).alignItems, c(b.querySelector(':scope > ul > li > .row > a')).fontWeight]; })()""")
    assert [x.replace("flow-", "flex-") for x in w] == ["-12px", "flex-start", "600"], w      # (manche Chromium: „flow-start“)
    groesse(t, 360, 740)


def bestandsbaum(u, d, s, t):
    """Bestand (Baum als Inhalt): hinter jedem Ordner die Zahl und nur die vorkommenden Zähler in der Reihenfolge der
    Legende (überfällig, neu, Lebensdauer, gesperrt, bald fällig), jede mit ihrer Bedeutung als title; am Telefon im Baum
    nur „überfällig“ (ohne Umbruch am Namen), keine Art unter dem Namen, DEMO nur an der Gliederung – die Legende sagt das."""
    # Herkunft: test_material_geraetetest4.py::test_b13_bestandsbaum_am_telefon, test_material_l5.py::
    # test_geraete_nachbesserung (Legende in der Reihenfolge von zahlen()), test_material_uiux_u2.py::test_b13_kleinigkeiten
    # (.mat-knoten-zahlen ohne Umbruch).
    als(u, s, "materialwart")
    laden(s, "/materialablage/bestand", "#mat-inhalt .mat-baum")
    b = s.js("""(() => { const leg = document.querySelector('.mat-legende');
      return { legende: [...leg.querySelectorAll('.mat-zahl')].map((z) => z.className.replace('mat-zahl ', '')), text: leg.textContent.replace(/\\s+/g, ' '),
               knoten: [...document.querySelectorAll('#mat-inhalt .mat-baum .mat-knoten')].map((k) => [k.querySelector('a').textContent,
                 [...k.querySelectorAll('.mat-knoten-zahlen > .mat-zahl')].map((z) => [z.className.replace('mat-zahl ', ''), z.title]),
                 getComputedStyle(k.querySelector('.mat-knoten-zahlen')).whiteSpace, getComputedStyle(k.querySelector('.mat-knoten-zahlen')).flexShrink]) }; })()""")
    assert b["legende"] == ["s-ueberfaellig", "s-neu", "s-lebensdauer", "s-gesperrt", "s-bald_faellig", "s-ueberfaellig"], b
    assert "Am Telefon steht im Baum nur überfällig; alle Zahlen zeigt der Ordner selbst." in b["text"], b
    folge = ["s-ueberfaellig", "s-neu", "s-lebensdauer", "s-gesperrt", "s-bald_faellig"]
    uebung = next(k for k in b["knoten"] if k[0] == "Übung Gliederung")
    assert [z for z, _ in uebung[1]] == ["s-ueberfaellig", "s-neu", "s-gesperrt"], uebung
    for name, zahlen, umbruch, schrumpf in b["knoten"]:
        klassen = [z for z, _ in zahlen]
        assert klassen == sorted(klassen, key=folge.index), (name, zahlen)
        assert all(titel for _, titel in zahlen), (name, zahlen)
    assert ["s-ueberfaellig", "überfällig"] in uebung[1], uebung
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    laden(t, "/materialablage/bestand", "#mat-inhalt .mat-baum")
    m = t.js("""(() => { const sicht = (e) => e.getClientRects().length > 0, baum = document.querySelector('#mat-inhalt .mat-baum');
      return { zahlen: [...baum.querySelectorAll('.mat-knoten-zahlen > .mat-zahl')].filter(sicht).map((z) => z.className.replace('mat-zahl ', '')),
               alle: baum.querySelectorAll('.mat-knoten-zahlen > .mat-zahl').length, arten: [...baum.querySelectorAll('.mat-art')].filter(sicht).length,
               zeile: [...new Set([...baum.querySelectorAll('.mat-knoten-zahlen')].map((k) => getComputedStyle(k).whiteSpace + '/' + getComputedStyle(k).flexShrink))],
               demo: [...baum.querySelectorAll('.mat-demo')].map((x) => [x.closest('li').parentElement === baum, sicht(x)]) }; })()""")
    assert m["alle"] > len(m["zahlen"]) and set(m["zahlen"]) == {"s-ueberfaellig"} and m["arten"] == 0, m
    assert m["zeile"] == ["nowrap/0"], m                     # die Zähler bleiben am Namen, statt umzubrechen
    assert [True, True] in m["demo"] and [False, False] in m["demo"] and all(oben == sicht for oben, sicht in m["demo"]), m


# --- 5. Übersicht und Prüfungen -------------------------------------------------------------------------------------------------

def uebersicht(u, d, s, t):
    """Übersicht: Kacheln nur für Status mit Artikeln (vor den Nullen im Dokument, keine Nullkachel), die Nullen als ein
    Satz ohne Links; „neu (Eingangs­prüfung)“ mit weicher Trennstelle; jede Kachel und jede Zahl in „Fälligkeiten je
    Ordner“ führt zur Liste auf „Prüfungen“ (#zu-pruefen), dort ist der Filter gewählt (aria-pressed) und „Zu prüfen“ oben;
    die Filterknöpfe wachsen nicht und brechen nicht um. Fälligkeiten je Ordner: Einrückung bis zur dritten Ebene 22 px je
    Ebene, darunter 8 px; am Finger Zahlen und Klappknopf 44 px (die Fläche des Zählers ohne höhere Zeile), ohne ::after.
    Ab 1600 px wächst die Seite bis 1800 px, „Als Nächstes zu prüfen“ und „Fälligkeiten je Ordner“ stehen nebeneinander."""
    # Herkunft: test_material_l5.py::test_geraete_nachbesserung (Nullkacheln, Trennstelle, nebeneinander, Filter),
    # ::test_geraete_nachbesserung_zwei (V1 Nullen hinten, B1 Klappknopf, B3 Einrückung, V3 Filterknöpfe, V5 Breiten),
    # test_material_geraetetest4.py::test_ft9_filter_und_sprung.
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, "/materialablage", ".mat-statuskacheln")
    k = s.js("""(() => { const box = document.querySelector('.mat-statuskacheln'), null_ = document.querySelector('.mat-nullzeile');
      return { kacheln: [...box.querySelectorAll('a.mat-kachel')].map((a) => [a.className.replace('mat-kachel ', ''), a.textContent, a.getAttribute('href')]),
               nullen: null_.textContent, nullLinks: null_.querySelectorAll('a').length, alt: document.querySelectorAll('.mat-kachel.null').length,
               vorNull: Boolean(box.compareDocumentPosition(null_) & 4) }; })()""")
    assert [x[0] for x in k["kacheln"]] == ["s-ueberfaellig", "s-gesperrt", "s-neu", "s-einsatzbereit"], k
    assert ["s-neu", "2neu (Eingangs­prüfung)", "/materialablage/pruefungen?status=neu#zu-pruefen"] in k["kacheln"], k
    assert all(href == f"/materialablage/pruefungen?status={c[2:]}#zu-pruefen" for c, _, href in k["kacheln"]), k
    assert k["nullen"] == "Nichts am Ende der Lebensdauer oder bald fällig." and k["nullLinks"] == 0 and k["alt"] == 0 and k["vorNull"], k
    ue = s.js("""[...document.querySelectorAll('#mat-ue a[href*="zu-pruefen"]')].map((a) => a.getAttribute('href'))""")
    assert "/materialablage/pruefungen?ordner=%d&status=ueberfaellig#zu-pruefen" % d["gid"] in ue, ue
    assert all(h.startswith("/materialablage/pruefungen?ordner=") and h.endswith("#zu-pruefen") for h in ue), ue
    # Einrückung der Fälligkeiten je Ordner: alles aufklappen, dann je Tiefe der linke Rand des Namens.
    for _ in range(5):
        s.js("document.querySelectorAll('#mat-ue button.mat-ue-klapp[aria-expanded=\"false\"]').forEach((b) => b.click()); true")
    e = s.js("""(() => { const z = [...document.querySelectorAll('#mat-ue tbody tr:not([hidden])')].map((tr) => [tr.querySelector('.mat-ue-name a').textContent,
        +tr.style.getPropertyValue('--tiefe'), getComputedStyle(tr.querySelector('td.mat-ue-name')).paddingLeft]);
      const k = document.querySelector('#mat-ue button.mat-ue-klapp');
      return { z, klapp: [Math.round(k.getBoundingClientRect().width), Math.round(k.getBoundingClientRect().height), getComputedStyle(k, '::after').content] }; })()""")
    einzug = {n: (tiefe, pl) for n, tiefe, pl in e["z"]}
    for name, tiefe, soll in (("Übung Gliederung", 0, 6), ("Platzhalter Lager", 1, 28),
                              ("Platzhalter Regal mit einem recht langen Namen für den Umbruch", 2, 50), ("Platzhalter Fach", 3, 72),
                              ("Platzhalter Kiste", 4, 80)):
        assert einzug[name] == (tiefe, f"{soll}px"), (name, e)
    assert e["klapp"] == [24, 24, "none"], e                    # mit der Maus 24 px (Audit A4), am Finger 44 (unten)
    # Links der Übersicht: Kachel „überfällig“ – Liste mit gewähltem Filter, „Zu prüfen“ oben im Bild.
    tippe(s, ".mat-statuskacheln a.s-ueberfaellig")
    assert da(s, "location.pathname === '/materialablage/pruefungen' && document.querySelector('#pr-filter [aria-pressed=\"true\"]')", 10)
    f = s.js("""(() => { const g = document.querySelector('#pr-filter'), t = document.querySelector('#pr-zu-titel');
      return { rolle: g.getAttribute('role'), name: g.getAttribute('aria-label'), klasse: g.className, gewaehlt: g.querySelector('[aria-pressed="true"]').textContent,
               knoepfe: [...g.querySelectorAll('button')].map((b) => [b.getAttribute('aria-pressed'), getComputedStyle(b).flexGrow, getComputedStyle(b).whiteSpace]),
               titelOben: Math.round(t.getBoundingClientRect().top), tab: t.getAttribute('tabindex'), abschnitt: t.closest('section').id,
               hash: location.hash, fokus: document.activeElement.id,
               gerollt: scrollY > 0 && (scrollY >= document.scrollingElement.scrollHeight - innerHeight - 1 || t.getBoundingClientRect().top < 150) }; })()""")
    assert f["rolle"] == "group" and f["name"] == "Status" and "c-tabs" in f["klasse"] and "mat-filter" in f["klasse"], f
    assert f["gewaehlt"].startswith("überfällig") and all(p in ("true", "false") and g == "0" and w == "nowrap" for p, g, w in f["knoepfe"]), f
    # Die Marke rollt zu „Zu prüfen“ (so weit die Seite rollt), setzt den Fokus darauf und verschwindet aus der Adresse.
    assert f["tab"] == "-1" and f["abschnitt"] == "zu-pruefen" and f["hash"] == "" and f["fokus"] == "pr-zu-titel" and f["gerollt"], f
    # Am Finger: Zahlen der Fälligkeiten 44 px ohne höhere Zeile (Farbfläche bleibt: background-clip).
    als(u, t, "materialwart")
    groesse(t, 768, 1024)
    laden(t, "/materialablage", "#mat-ue a.mat-zahl")
    z = t.js("""(() => { const a = document.querySelector('#mat-ue a.mat-zahl'), r = a.getBoundingClientRect(), c = getComputedStyle(a),
        k = document.querySelector('#mat-ue button.mat-ue-klapp');
      return [Math.round(r.width), Math.round(r.height), c.backgroundClip, getComputedStyle(a, '::after').content,
              Math.round(k.getBoundingClientRect().width), Math.round(k.getBoundingClientRect().height)]; })()""")
    assert z[0] >= 44 and z[1] >= 44 and z[2] == "padding-box" and z[3] == "none" and z[4:] == [44, 44], z
    # Sortierköpfe am Finger: je Knopf ein eigener 44-px-Streifen über die Spaltenbreite, ohne ::after.
    laden(t, f"/materialablage/ordner/{d['gid']}", "#mat-inhalt table.list th[aria-sort] .mat-sort")
    k = t.js("""[...document.querySelectorAll('#mat-inhalt table.list th[aria-sort] .mat-sort')].filter((b) => b.getClientRects().length).map((b) => {
      const r = b.getBoundingClientRect(), th = b.closest('th'), c = getComputedStyle(th);
      return [Math.round(r.height), Math.round(r.width) >= Math.round(th.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight)) - 1,
              getComputedStyle(b).display, getComputedStyle(b, '::after').content]; })""")
    assert k and all(h >= 44 and breit and anz == "flex" and nach == "none" for h, breit, anz, nach in k), k
    groesse(t, 360, 740)
    # Sehr breit: bis 1800 px, die beiden Listen nebeneinander; Formularseiten bleiben schmaler.
    groesse(s, 1920, 1080)
    laden(s, "/materialablage", ".mat-nebeneinander")
    n = s.js("""(() => { const g = document.querySelector('.mat-nebeneinander'), [a, b] = g.children;
      return { display: getComputedStyle(g).display, spalten: getComputedStyle(g).gridTemplateColumns.split(' ').length,
               nebeneinander: Math.abs(a.getBoundingClientRect().top - b.getBoundingClientRect().top) < 2 && a.getBoundingClientRect().right < b.getBoundingClientRect().left,
               breite: getComputedStyle(document.querySelector('.page.breit.mat')).maxWidth }; })()""")
    assert n == {"display": "grid", "spalten": 2, "nebeneinander": True, "breite": "1800px"}, n
    als(u, s, "pruefer")
    laden(s, f"/materialablage/pruefung/{d['pruefung']}")
    assert s.js("getComputedStyle(document.querySelector('.page.breit.mat')).maxWidth") != "1800px"
    groesse(s, 1280, 900)


def pruefungen_hinweis(u, d, s):
    """Der Hinweis auf „Prüfungen“ nur für, wer handeln kann: Der Materialwart ohne Prüffreigabe bekommt „Freigaben
    vergeben“ (zu seiner obersten verwalteten Gliederung, Rolle Prüfer), der Prüfer mit Freigabe und das Mitglied nichts.
    Ohne Leserecht fehlen die Reiter „Prüfungen“ und „Bestand“, die Nummernsuche bleibt."""
    # Herkunft: test_material_uiux_u2.py::test_b7_b8_b9_artikel_und_pruefungen (B9), test_material_l5.py::
    # test_oberflaeche_rechte_je_ordner (ohne Leserecht).
    for rolle, soll in (("materialwart", f"/materialablage/ordner/{d['demo']}?freigaben=pruefer"), ("pruefer", None), ("mitglied", None)):
        als(u, s, rolle)
        laden(s, "/materialablage/pruefungen", "#pr-zu-titel")
        h = s.js("""(() => { const p = document.querySelector('#mat-inhalt .mat-freigaben-weg, #mat-inhalt > p.notice');
          return p ? [p.className, p.textContent.trim(), p.querySelector('a') && p.querySelector('a').getAttribute('href')] : null; })()""")
        if soll:
            assert h and h[1] == "Freigaben vergeben – wer in deinen Ordnern prüfen darf." and h[2] in (soll, soll.replace(str(d["demo"]), str(d["gid"]))), (rolle, h)
        else:
            assert h is None, (rolle, h)
    # Ohne Leserecht (Mitglied ohne Freigabe) entfallen nur die Reiter „Prüfungen“ und „Bestand“ – die Nummernsuche bleibt.
    als(u, s, "mitglied")
    laden(s, "/materialablage/meine-psa")
    r = s.js("""[[...document.querySelectorAll('.mat-nav .mat-reiter a')].map((a) => a.dataset.nav), Boolean(document.querySelector('#mat-suche input[name=q]'))]""")
    assert r == [["dashboard", "katalog"], True], r


# --- 6. Artikelseite und angesehene Prüfung -------------------------------------------------------------------------------------

TOKEN_JS = """((name, eig) => { const p = document.createElement('i'); p.style[eig || 'color'] = `var(${name})`; document.body.append(p);
  const w = getComputedStyle(p)[eig || 'color']; p.remove(); return w; })"""


def banner(s):
    return s.js("""[...document.querySelectorAll('#mat-inhalt .mat-banner')].map((b) => ({ klasse: b.className, text: b.textContent.replace(/\\s+/g, ' ').trim(),
      hinter: getComputedStyle(b).backgroundColor, umbruch: [...b.querySelectorAll(':scope > p')].map((p) => getComputedStyle(p).overflowWrap),
      sperre: (b.querySelector('.mat-mangel-sperre') || {}).textContent || null }))""")


def artikelseite(u, d, s, t):
    """Artikelseite: Eine Sperre steht EINMAL – gesperrt ohne Mangel als graues Banner „GESPERRT – Grund“ (Farbe des
    Status gesperrt, Text bricht an Wortgrenzen), gesperrt mit offenem Mangel im roten Mangelbanner als „Außerdem gesperrt:
    Grund.“; die Mangelbeschreibung bricht notfalls im Wort. Titel: Inventarnummer ohne Umbruch, Status daneben. Stammdaten:
    Produkt und Norm je eine Zeile, Werte im Lesemaß und notfalls im Wort umbrochen. Menü „Mehr“ nur mit dem, was geht (Verschieben, Lebenslauf (PDF), Löschen nur ohne
    Prüfung). Journal: die letzten fünf, „Alle n Einträge anzeigen“ (aria-expanded) klappt den
    Rest auf und zu. Namen stehen als Einheit (.mat-name) und nie in einem Attribut."""
    # Herkunft: test_material_vor_merge_3.py::test_materialablage_statisch (Sperre einmal), test_material_vor_merge.py::
    # test_oberflaeche_statisch (Bannerfarben, Sperre), test_material_nach_merge.py::test_oberflaeche_statisch (Umbruch der
    # Banner, artikelMehr, h1 mit .mat-inv), test_material_uiux_u2.py::test_b7_b8_b9_artikel_und_pruefungen (B7 Titel, B8
    # Journal), test_material_wuensche_2510.py::test_norm_eigene_zeile, test_material_dg_archiv.py::test_info_symbol_und_namen
    # (Namen als Einheit).
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/artikel/{d['gesperrt']}")
    farbe = s.js(f"{TOKEN_JS}('--status-gesperrt', 'backgroundColor')")
    b = banner(s)
    assert len(b) == 1 and b[0]["klasse"] == "mat-banner s-gesperrt" and b[0]["text"].startswith("GESPERRT – Rückruf: "), b
    assert b[0]["hinter"] == farbe and b[0]["umbruch"] == ["break-word"], b
    h = s.js("""(() => { const h = document.querySelector('#mat-inhalt h1'), i = h.querySelector('.mat-inv'), st = h.querySelector('.mat-status');
      return [i.textContent, getComputedStyle(i).whiteSpace, st.textContent, getComputedStyle(st).backgroundColor]; })()""")
    assert h[1:] == ["nowrap", "gesperrt", farbe], h
    laden(s, f"/materialablage/artikel/{d['sperre_mangel']}")
    b = banner(s)
    assert len(b) == 1 and "mat-mangel-banner" in b[0]["klasse"] and b[0]["sperre"] == "Außerdem gesperrt: Rückruf: Testsperre.", b
    laden(s, f"/materialablage/artikel/{d['mangel']}")
    b = banner(s)
    assert len(b) == 1 and "mat-mangel-banner" in b[0]["klasse"] and b[0]["sperre"] is None and "anywhere" in b[0]["umbruch"], b
    # Menü „Mehr“ und Stammdaten.
    mehr = "[...document.querySelectorAll('#mat-inhalt details.mat-menue [role=menuitem]')].map((e) => e.querySelector('strong').textContent)"
    laden(s, f"/materialablage/artikel/{d['fertig']}")
    assert s.js(mehr) == ["Verschieben", "Lebenslauf (PDF)"], s.js(mehr)
    dt = s.js("""[...document.querySelectorAll('#mat-inhalt .mat-daten dt')].map((e) => [e.textContent.trim(), e.nextElementSibling.textContent.trim()])""")
    namen = [x for x, _ in dt]
    assert "Produkt" in namen and "Norm" in namen and namen.index("Norm") == namen.index("Produkt") + 1, dt
    # Stammdatenwerte brechen notfalls im Wort und bleiben am breiten Bildschirm beim Lesemaß (38em).
    dd = s.js("""(() => { const e = document.querySelector('#mat-inhalt .mat-daten dd'), p = document.createElement('span'); p.style.display = 'block';
      p.style.width = '38em'; e.append(p); const soll = getComputedStyle(p).width; p.remove(); return [getComputedStyle(e).overflowWrap, getComputedStyle(e).maxWidth, soll]; })()""")
    assert dd[0] == "anywhere" and abs(float(dd[1][:-2]) - float(dd[2][:-2])) < 0.5, dd
    laden(s, f"/materialablage/artikel/{d['journal']}")
    assert s.js(mehr) == ["Verschieben", "Lebenslauf (PDF)", "Löschen"], s.js(mehr)
    # Journal: fünf sichtbar, der Rest hinter dem Knopf.
    j = "[document.querySelectorAll('#mat-journal > li').length, document.querySelectorAll('#mat-journal > li:not([hidden])').length]"
    n, sichtbar = s.js(j)
    assert n > 5 and sichtbar == 5, (n, sichtbar)
    knopf = "(() => { const b = document.querySelector('[data-act=\"journal-alle\"]'); return [b.textContent, b.getAttribute('aria-expanded'), b.getAttribute('aria-controls')]; })()"
    assert s.js(knopf) == [f"Alle {n} Einträge anzeigen", "false", "mat-journal"], s.js(knopf)
    tippe(s, "[data-act='journal-alle']")
    assert s.js(j) == [n, n] and s.js(knopf) == ["Nur die letzten 5 anzeigen", "true", "mat-journal"], s.js(knopf)
    tippe(s, "[data-act='journal-alle']")
    assert s.js(j) == [n, 5] and s.js(knopf)[1] == "false"
    p = s.js("""(() => { const n = [...document.querySelectorAll('#mat-inhalt .mat-name')], c = n.length && getComputedStyle(n[0]);
      const attr = [...document.querySelectorAll('#mat-inhalt *')].flatMap((e) => [...e.attributes].filter((a) => a.name !== 'class').map((a) => a.value)).filter((v) => v.includes('mat-name') || v.includes('<span'));
      return [n.length, c && c.display, c && c.overflowWrap, c && c.maxWidth, attr]; })()""")
    assert p[0] >= 2 and p[1:] == ["inline-block", "anywhere", "100%", []], p
    # Am Telefon: nichts ragt hinaus (Banner, Journal als Karten).
    als(u, t, "materialwart")
    for k in ("mangel", "journal"):
        laden(t, f"/materialablage/artikel/{d[k]}")
        assert not waagerecht(t), k


def pruefung_angesehen(u, d, s, t):
    """Abgeschlossene Prüfung: das Ergebnis EINMAL als Marke unter „Ergebnis“ (keine Zeile „Ergebnis“ in den Daten),
    Prüfer als Name mit „· Urkundennummer …“ als Einheit (rutscht ganz in die nächste Zeile), „Protokoll (PDF)“ als Knopf. Die Prüfsumme erklärt ein
    Info-Symbol statt eines Satzes: Knopf mit aria-label/-expanded/-controls/-describedby, Text als Tooltip mit Link zu
    „Echtheit prüfen“; Klick öffnet, Esc schließt mit Fokus auf dem Knopf, ein zweiter Klick schließt; am Finger 44 px. „SHA-256“
    bricht nicht um."""
    # Herkunft: test_material_reste.py::test_ergebnis_einmal, test_material_dg_archiv.py::test_info_symbol_und_namen,
    # test_material_uiux_u2.py::test_b13_kleinigkeiten (Urkundennummer, SHA-256, Protokoll (PDF)).
    als(u, s, "materialwart")
    laden(s, f"/materialablage/pruefung/{d['fertig_pruefung']}")
    e = s.js("""(() => { const h = [...document.querySelectorAll('#mat-inhalt h2')].find((x) => x.textContent === 'Ergebnis'), z = h.nextElementSibling;
      const sec = h.closest('section'), pdf = [...document.querySelectorAll('#mat-inhalt a.btn')].find((a) => a.textContent === 'Protokoll (PDF)');
      const urk = [...sec.querySelectorAll('.mat-ganz')].map((x) => [x.textContent, getComputedStyle(x).display]);
      const sha = [...document.querySelectorAll('#mat-inhalt .mat-nowrap')].filter((x) => x.textContent === 'SHA-256').map((x) => getComputedStyle(x).whiteSpace);
      return { zeile: [z.className, z.querySelectorAll('.mat-ergebnis-marke').length, getComputedStyle(z).marginBottom],
               dt: [...document.querySelectorAll('#mat-inhalt dt')].map((x) => x.textContent.trim()).filter((x) => x === 'Ergebnis').length,
               marken: document.querySelectorAll('#mat-inhalt .mat-spalten .mat-ergebnis-marke').length, urk, sha, pdf: Boolean(pdf),
               pruefer: sec.querySelector('dd .mat-name') && sec.querySelector('dd .mat-name').parentElement.textContent.replace(/\\s+/g, ' ').trim() }; })()""")
    assert e["zeile"] == ["mat-ergebnis-zeile", 1, "10px"] and e["dt"] == 0 and e["marken"] == 1 and e["pdf"], e
    assert e["urk"] == [["Urkundennummer UEBUNG-1", "inline-block"]] and e["pruefer"] == "Übungskonto pruefer · Urkundennummer UEBUNG-1", e
    assert e["sha"] == ["nowrap"], e
    INFO = """(() => { const k = [...document.querySelectorAll('#mat-inhalt dt .info-knopf')].find((x) => x.getAttribute('aria-label') === 'Info zu Prüfsumme');
      const t = document.getElementById(k.getAttribute('aria-controls')), r = k.getBoundingClientRect();
      return { attr: [k.getAttribute('aria-expanded'), k.getAttribute('aria-describedby') === t.id, t.getAttribute('role'), Boolean(k.querySelector('svg[aria-hidden="true"][focusable="false"]'))],
               offen: !t.hidden && t.getClientRects().length > 0, text: t.textContent, link: (t.querySelector('a') || {}).pathname || null,
               lage: getComputedStyle(t).position, fokus: document.activeElement === k, mass: [Math.round(r.width), Math.round(r.height)] }; })()"""
    i = s.js(INFO)
    assert i["attr"] == ["false", True, "tooltip", True] and not i["offen"], i
    assert i["text"].startswith("Die Prüfsumme steht im Fuß jeder Seite des PDFs. Ob eine Datei unverändert ist, zeigt die Seite „Echtheit prüfen“"), i
    assert i["link"] == "/materialablage/pruefen", i
    sel = "#mat-inhalt dt .info-knopf[aria-label='Info zu Prüfsumme']"
    tippe(s, sel)
    assert da(s, "document.querySelector(\"" + sel + "\").getAttribute('aria-expanded') === 'true'", 5)
    i = s.js(INFO)
    assert i["offen"] and i["lage"] == "absolute", i
    s.taste("Escape")
    i = s.js(INFO)
    assert i["attr"][0] == "false" and not i["offen"] and i["fokus"], i
    offen = "document.querySelector(\"" + sel + "\").getAttribute('aria-expanded') === "
    tippe(s, sel)
    assert da(s, offen + "'true'", 5)
    tippe(s, sel)                                                          # ein zweiter Klick schließt
    assert da(s, offen + "'false'", 5)
    als(u, t, "materialwart")
    laden(t, f"/materialablage/pruefung/{d['fertig_pruefung']}")
    i = t.js(INFO)
    assert i["mass"] == [44, 44], i


# --- 7. Prüfung ausfüllen -------------------------------------------------------------------------------------------------------

LEISTE_JS = """(() => { const l = document.getElementById('pr-abschluss'), c = getComputedStyle(l), sicht = (e) => e.getClientRects().length > 0;
  return { kompakt: l.classList.contains('kompakt'), unten: Math.round(parseFloat(c.bottom)), weg: parseFloat(l.style.getPropertyValue('--mat-leiste-weg') || '0'),
           auf: sicht(l.querySelector('.mat-abschluss-auf')), stand: sicht(l.querySelector('.mat-abschluss-stand')),
           fokus: document.activeElement && (document.activeElement.closest('.mat-ergebnis') ? 'ergebnis' : document.activeElement.className || document.activeElement.tagName),
           ende: (() => { const r = document.querySelector('.mat-abschluss-ende').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight + 1; })() }; })()"""


def pruefung_ausfuellen(u, d, s, t):
    """Prüfung ausfüllen: Die Abschlussleiste klebt unten und ist eingeklappt (nur Hinweis, Stand und „Zum Abschluss“ –
    um --mat-leiste-weg nach unten verschoben), solange das Ende des Formulars nicht im Bild ist; am Ende steht sie ganz
    und ohne „Zum Abschluss“. „Zum Abschluss“ (Knopf und Sprunglink, der nur mit Fokus sichtbar ist) rollt ans Ende und
    setzt den Fokus auf die Ergebniswahl. Befunde und Ergebnis sind Radiogruppen (role=radiogroup/radio, aria-checked, ein
    Tab-Stopp) mit Pfeiltasten, Pos1 und Ende; gewählt heißt fett mit 3-px-Rand in der Statusfarbe, nicht gewählt normal.
    „Festschreiben“ ohne Ergebnis ist nur ausgegraut (aria-disabled): Der Klick springt zur Ergebniswahl."""
    # Herkunft: test_material_geraetetest4.py::test_m1_leiste_eingeklappt, ::test_m2_radiogruppen,
    # ::test_ft10_sprung_zum_fehlenden_schritt; test_material_uiux_u2.py::test_b11_radiogruppe, ::test_b2_abschlussleiste
    # (Auswahl fett mit Rand, instand­setzen), ::test_b1_ausgegraute_hauptknoepfe (Festschreiben).
    als(u, s, "pruefer")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/pruefung/{d['pruefung']}", "#pr-abschluss")
    s.js("scrollTo(0, 0); true")
    assert da(s, "document.getElementById('pr-abschluss').classList.contains('kompakt')", 5)
    l = s.js(LEISTE_JS)
    assert l["weg"] > 0 and l["unten"] == -round(l["weg"]) and l["auf"], l
    s.js("scrollTo(0, document.scrollingElement.scrollHeight); true")
    assert da(s, "!document.getElementById('pr-abschluss').classList.contains('kompakt')", 5)
    l = s.js(LEISTE_JS)
    assert l["unten"] == 0 and not l["auf"] and not l["stand"], l
    s.js("scrollTo(0, 0); true")
    assert da(s, "document.getElementById('pr-abschluss').classList.contains('kompakt')", 5)
    tippe(s, "#pr-abschluss .mat-abschluss-auf")
    assert da(s, "document.activeElement && document.activeElement.closest('.mat-ergebnis') && !document.getElementById('pr-abschluss').classList.contains('kompakt')", 5)
    assert da(s, LEISTE_JS + ".ende", 5), s.js(LEISTE_JS)             # das Ende des Formulars im Bild
    # Der Sprunglink: unsichtbar oben außerhalb, mit Fokus sichtbar; er führt ebenso zur Ergebniswahl.
    s.js("scrollTo(0, 0); true")
    sp = "(() => { const a = document.querySelector('.mat-sprung'), r = a.getBoundingClientRect(); return [getComputedStyle(a).position, Math.round(r.top), a.getAttribute('href')]; })()"
    assert s.js(sp) == ["fixed", -100, "#pr-abschluss"], s.js(sp)
    s.js("document.querySelector('.mat-sprung').focus(); true")
    assert s.js(sp)[1] >= 0, s.js(sp)
    s.taste("Enter")
    assert da(s, "document.activeElement && document.activeElement.closest('.mat-ergebnis')", 5)
    # Radiogruppen.
    g = s.js("""[...document.querySelectorAll('#mat-inhalt [role=radiogroup]')].map((g) => [g.className, g.getAttribute('aria-label'),
      [...g.querySelectorAll('[role=radio]')].map((b) => [b.textContent, b.getAttribute('aria-checked'), b.tabIndex, b.hasAttribute('aria-pressed')])])""")
    befunde = [x for x in g if x[0] == "mat-wahl3"]
    ergebnis = [x for x in g if x[0] == "mat-ergebnis"]
    assert len(befunde) == 2 and all(x[1].startswith("Befund zu ") for x in befunde), g
    assert ergebnis and ergebnis[0][1] == "Ergebnis" and [k[0] for k in ergebnis[0][2]] == ["einsatz­bereit", "instand­setzen", "aussondern empfohlen"], g
    for _, _, knoepfe in g:
        assert sum(k[2] == 0 for k in knoepfe) == 1 and not any(k[3] for k in knoepfe), knoepfe     # ein Tab-Stopp, kein aria-pressed
    gruppe = "document.querySelector('#mat-inhalt .mat-wahl3')"
    stand = f"[...{gruppe}.querySelectorAll('[role=radio]')].map((b) => b.getAttribute('aria-checked') === 'true' && document.activeElement === b)"
    s.js(f"{gruppe}.querySelector('[tabindex=\"0\"]').focus(); true")
    anfang = s.js(stand)
    i = anfang.index(True) if True in anfang else 0
    s.taste("End")
    assert da(s, f"{stand}[2] === true", 5), s.js(stand)
    s.taste("Home")
    assert da(s, f"{stand}[0] === true", 5), s.js(stand)
    s.taste("ArrowRight")
    assert da(s, f"{stand}[1] === true", 5), s.js(stand)
    s.taste("ArrowLeft")
    assert da(s, f"{stand}[0] === true", 5), s.js(stand)
    # Gewählt: fett, 3 px Rand in der Statusfarbe; nicht gewählt: normal.
    w = s.js(f"""(() => {{ const b = [...{gruppe}.querySelectorAll('[role=radio]')], c = (e) => getComputedStyle(e);
      return [c(b[0]).fontWeight, c(b[0]).boxShadow, c(b[1]).fontWeight, b[0].className]; }})()""")
    assert w[0] == "700" and "3px" in w[1] and w[2] == "400", w
    knopf = s.js(f"{gruppe}.querySelectorAll('[role=radio]')[{i}].click(); true")      # wie vorher
    assert knopf
    # Festschreiben ohne Ergebnis: ausgegraut, der Klick springt zur Ergebniswahl.
    s.js("document.activeElement.blur(); scrollTo(0, 0); true")
    k = s.js("(() => { const k = document.getElementById('pr-ok'); return [k.getAttribute('aria-disabled'), k.hasAttribute('disabled'), k.dataset.sprung, getComputedStyle(k).opacity]; })()")
    assert k == ["true", False, ".mat-ergebnis button:not(:disabled)", "0.55"], k
    s.js("document.getElementById('pr-ok').click(); true")
    assert da(s, "document.activeElement && document.activeElement.closest('.mat-ergebnis')", 5)


# --- 8. Katalog und Produktwahl -------------------------------------------------------------------------------------------------

LIGHTBOX_JS = """(() => { const d = document.querySelector('dialog.mat-lightbox[open]'); if (!d) return null;
  const img = d.querySelector('img'), x = d.querySelector('button.mat-lb-zu, button[data-act=zu], .dlg-close, button[aria-label*="chließen"]'), r = img.getBoundingClientRect(), k = x && x.getBoundingClientRect();
  return { bild: img.getAttribute('src'), rechts: Math.round(r.right), links: Math.round(r.left), unten: Math.round(r.bottom), oben: Math.round(r.top),
           zu: k ? [Math.round(k.top), Math.round(k.bottom), Math.round(k.right), !(k.bottom > r.top && k.top < r.bottom && k.right > r.left && k.left < r.right)] : null }; })()"""


def produktwahl_foto(u, d, s, t):
    """Produktwahl in „Artikel anlegen“: Hat das Produkt ein Foto, steht im Treffer die Miniatur mit Lupe als eigener Link
    („Produktfoto groß anzeigen: …“, Zeiger zoom-in) neben dem Knopf, der das Produkt wählt – der Link öffnet das große
    Bild in der Lightbox (Klick oder Leertaste) statt zu wählen; nach der Wahl steht das Foto ebenso über dem gewählten
    Produkt. Am Telefon passt das Bild ins Fenster, der ✕-Streifen bleibt frei."""
    # Herkunft: test_material_l5.py::test_produktfoto_gross_in_der_produktwahl.
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    suchen = """(() => { const q = document.querySelector('#an-q'); q.focus(); q.value = 'HMS'; q.dispatchEvent(new Event('input', { bubbles: true })); return true; })()"""
    laden(s, f"/materialablage/artikel/neu?ordner={d['fach']}", "#an-q")
    s.js(suchen)
    assert da(s, "document.querySelector('.mat-treffer-produkt > a.mat-bildlink')", 10)
    f = s.js("""(() => { const z = document.querySelector('.mat-treffer-produkt'), a = z.querySelector(':scope > a.mat-bildlink'), b = z.querySelector(':scope > button.mat-treffer-wahl');
      return [a.getAttribute('aria-label'), getComputedStyle(a).cursor, a.querySelector('.mat-lupe-marke').getAttribute('aria-hidden'), Boolean(b), b && b.contains(a),
              a.pathname.startsWith('/media/material/orig/'), a.dataset.web.startsWith('/media/material/web/'), a.querySelector('img').getAttribute('src').startsWith('/media/material/thumb/')]; })()""")
    assert f == ["Produktfoto groß anzeigen: Testwerk HMS Beta", "zoom-in", "true", True, False, True, True, True], f
    tippe(s, ".mat-treffer-produkt > a.mat-bildlink")
    assert da(s, "document.querySelector('dialog.mat-lightbox[open] img')", 5)
    assert s.js(LIGHTBOX_JS)["bild"].startswith("/media/material/web/") and s.js("document.getElementById('an-produkt').hidden")   # nicht gewählt
    s.taste("Escape")
    assert da(s, "!document.querySelector('dialog.mat-lightbox[open]')", 5)
    s.js("document.querySelector('.mat-treffer-produkt > a.mat-bildlink').focus(); true")
    s.taste(" ")
    assert da(s, "document.querySelector('dialog.mat-lightbox[open] img')", 5)
    s.taste("Escape")
    assert da(s, "!document.querySelector('dialog.mat-lightbox[open]')", 5)
    tippe(s, ".mat-treffer-produkt > button.mat-treffer-wahl")
    assert da(s, "!document.getElementById('an-produkt').hidden && document.querySelector('#an-produkt > a.mat-bildlink')", 5)
    assert s.js("getComputedStyle(document.querySelector('#an-produkt > a.mat-bildlink')).cursor") == "zoom-in"
    # Am Telefon.
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    laden(t, f"/materialablage/artikel/neu?ordner={d['fach']}", "#an-q")
    t.js(suchen)
    assert da(t, "document.querySelector('.mat-treffer-produkt > a.mat-bildlink')", 10)
    tippe(t, ".mat-treffer-produkt > a.mat-bildlink")
    assert da(t, "document.querySelector('dialog.mat-lightbox[open] img') && document.querySelector('dialog.mat-lightbox[open] img').complete", 5)
    lb = t.js(LIGHTBOX_JS)
    assert lb["links"] >= 0 and lb["rechts"] <= 360 and lb["unten"] <= 740, lb
    assert lb["zu"] and lb["zu"][0] >= 0 and lb["zu"][2] <= 360 and lb["zu"][3], lb          # ✕ im Bild und nicht über dem Foto
    t.taste("Escape")
    assert da(t, "!document.querySelector('dialog.mat-lightbox[open]')", 5)


def katalog(u, d, s, t):
    """Katalog: In der engen Tabelle fällt die Spalte „Kategorie“ weg, die Kategorie steht unter dem Produkt; kurze Wörter
    mit Bindestrich brechen nicht am Strich (.mat-wort), die Artikelnummer bleibt ganz. Die Kategorie hat ihr Menü mit
    „Kategorie bearbeiten“ und „Löschen“ (mit Satz), ihre Dokumente stehen am Rechner offen und schmal zugeklappt. Ein
    Produkt ohne Artikel hat „Löschen“ im Menü. Zurück von einem Produkt steht die Liste wieder da, wo sie war."""
    # Herkunft: test_material_uiux_u2.py::test_b3_b4_leiste_und_katalog (B4); test_material_vor_merge_3.py::
    # test_materialablage_statisch (Kategorie-Menü, Dokumente als Schublade, Zurück an die Stelle); test_material_nach_merge.py::
    # test_oberflaeche_statisch (Produkt löschen im Menü); test_material_l5.py::test_geraete_nachbesserung (mat-wort),
    # ::test_geraete_nachbesserung_zwei (artNrKurz).
    als(u, s, "matverwaltung")
    groesse(s, 700, 900)
    laden(s, "/materialablage/katalog", "#kat-liste table")
    k = s.js("""(() => { const z = [...document.querySelectorAll('#kat-liste tbody tr')].find((r) => r.textContent.includes('Gurt Alpha')), c = (e) => getComputedStyle(e).display;
      const w = document.querySelector('#kat-liste .mat-wort'), nr = z.querySelector('.mat-ganz');
      return [c(z.querySelector('td.mat-eng-weg')), c(z.querySelector('.mat-eng-zusatz')), z.querySelector('.mat-eng-zusatz').textContent,
              w.textContent, getComputedStyle(w).whiteSpace, nr.textContent, getComputedStyle(nr).display]; })()""")
    assert k == ["none", "block", "Gurte", "Platzhalter-Gurt", "nowrap", "GA-100", "inline-block"], k
    laden(s, "/materialablage/katalog?kategorie=1", "#kat-liste table")
    assert s.js("document.querySelector('details.mat-katdoks').open") is False                    # schmal: zugeklappt
    groesse(s, 1280, 900)
    laden(s, "/materialablage/katalog?kategorie=1", "#kat-liste table")
    m = s.js("""[...document.querySelectorAll('#mat-inhalt details.mat-menue [role=menuitem]')].filter((e) => /^kat-(bearbeiten|loeschen)$/.test(e.dataset.act))
      .map((e) => [e.dataset.act, e.querySelector('strong').textContent, (e.querySelector('span') || {}).textContent])""")
    assert m == [["kat-bearbeiten", "Kategorie bearbeiten", "Name, Norm und Vorgaben."], ["kat-loeschen", "Löschen", "Nur ohne Unterkategorien und Produkte."]], m
    assert s.js("document.querySelectorAll('#mat-inhalt button[data-act=\"kat-loeschen\"]').length") == 0
    assert s.js("document.querySelector('details.mat-katdoks').open") is True
    # Zurück an die Stelle: weiterrollen, ein Produkt öffnen, zurück.
    s.js("scrollTo(0, 400); true")
    y = s.js("scrollY")
    assert y > 0
    s.js("[...document.querySelectorAll('#kat-liste a')].filter((a) => a.textContent.includes('Platzhalter-Gurt')).pop().click(); true")
    assert da(s, "location.pathname.startsWith('/materialablage/katalog/produkt/') && document.querySelector('#mat-inhalt h1')", 10)
    produkt = s.js("+location.pathname.split('/').pop()")
    mehr = s.js("[...document.querySelectorAll('#mat-inhalt details.mat-menue [role=menuitem]')].map((e) => [e.dataset.act, e.textContent])")
    assert ["loeschen", "LöschenNur ohne Artikel dieses Produkts."] in mehr, mehr
    assert s.js("document.querySelectorAll('#mat-inhalt .page-head button[data-act=\"loeschen\"]').length") == 0
    s.js("history.back(); true")
    assert da(s, "location.search === '?kategorie=1' && document.querySelector('#kat-liste table')", 10)
    assert da(s, f"Math.abs(scrollY - {y}) <= 2", 5), (s.js("scrollY"), y)
    assert produkt


# --- 9. Dialoge, Toast und Fehlerzustand ----------------------------------------------------------------------------------------

FEHLER_500 = """(() => { const f = window.fetch; window.fetch = (u, o) => (String(u).includes('/api/material/bestand') || String(u).includes('/api/material/ordner')
  ? Promise.resolve(new Response('{"error": "Platzhalter-Fehler"}', { status: 500, headers: { 'Content-Type': 'application/json' } })) : f(u, o)); })();"""


def dialoge_toast_fehler(u, d, s, t):
    """Nach einem Dialog und einer Rückfrage kehrt der Fokus zu dem Knopf zurück, der sie geöffnet hat (Esc). Die Meldung
    (Toast) steht am Finger 12 px über dem unteren Rand; bei offenem Dialog schwebt sie über dem Dialog. Antwortet der
    Server nicht oder mit 500, steht statt „Wird geladen …“ ein Fehlerkasten (role=alert) mit „Neu laden“."""
    # Herkunft: test_material_vor_merge.py::test_oberflaeche_statisch (Fokus nach Dialog und confirm, Toast am Finger),
    # test_material_uiux_u2.py::test_b12_fehlerzustand.
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/artikel/{d['journal']}")
    tippe(s, "#mat-inhalt [data-act='bearbeiten']")
    assert da(s, "document.querySelector('dialog[open]')", 5)
    s.taste("Escape")
    assert da(s, "!document.querySelector('dialog[open]') && document.activeElement && document.activeElement.dataset.act === 'bearbeiten'", 5), \
        s.js("document.activeElement.outerHTML.slice(0, 120)")
    # Rückfrage (S.confirm über „Mehr → Löschen“): abbrechen, der Fokus steht wieder am Menü.
    tippe(s, "#mat-inhalt details.mat-menue > summary")
    assert da(s, "document.querySelector('#mat-inhalt details.mat-menue').open", 5)
    eintrag = "document.querySelector(\"#mat-inhalt details.mat-menue [data-act='loeschen']\")"
    assert da(s, f"{eintrag} && {eintrag}.getClientRects().length > 0", 5)
    s.js(f"{eintrag}.click(); true")                 # (unter Last traf der Tipp das schwebende Menü nicht immer)
    assert da(s, "document.querySelector('dialog[open]')", 5)
    s.taste("Escape")
    assert da(s, "!document.querySelector('dialog[open]') && document.activeElement && document.activeElement.closest('details.mat-menue')", 5), \
        s.js("document.activeElement.outerHTML.slice(0, 120)")
    assert s.js("document.querySelector('#mat-inhalt h1') !== null")             # nicht gelöscht
    # Toast am Finger.
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    laden(t, f"/materialablage/artikel/{d['journal']}")
    t.js("S.toast('Platzhalter-Meldung'); true")
    assert da(t, "document.getElementById('toast').classList.contains('show')", 5)
    abstand = t.js("innerHeight - document.getElementById('toast').getBoundingClientRect().bottom")
    assert abs(abstand - 12) <= 1, abstand
    tippe(t, "#mat-inhalt [data-act='bearbeiten']")
    assert da(t, "document.querySelector('dialog[open]')", 5)
    t.js("S.toast('Platzhalter-Meldung'); true")
    assert da(t, "document.getElementById('toast').classList.contains('bei-dialog')", 5)
    m = t.js("""(() => { const r = document.getElementById('toast').getBoundingClientRect(), dl = document.querySelector('dialog[open]').getBoundingClientRect();
      return [getComputedStyle(document.getElementById('toast')).bottom, Math.round(r.top) >= 0, Math.round(r.left + r.width / 2), Math.round(dl.left + dl.width / 2)]; })()""")
    assert m[0] != "12px" and m[1] and abs(m[2] - m[3]) <= 2, m
    alle_zu(t)
    # Fehlerzustand.
    kennung = s.b.rufen("Page.addScriptToEvaluateOnNewDocument", source=FEHLER_500)["identifier"]
    try:
        s.oeffnen("/materialablage/bestand", warten=0.3)
        assert da(s, "document.getElementById('mat-fehlerzustand')", 10)
        f = s.js("""(() => { const k = document.getElementById('mat-fehlerzustand');
          return [k.getAttribute('role'), k.querySelector('p').textContent, k.querySelector('button[data-neu-laden]').textContent,
                  document.querySelectorAll('#mat-inhalt .mat-laedt:not([hidden])').length, Boolean(document.querySelector('#mat-inhalt h1'))]; })()""")
        assert f[0] == "alert" and f[1] and f[2] == "Neu laden" and f[4], f
    finally:
        s.b.rufen("Page.removeScriptToEvaluateOnNewDocument", identifier=kennung)
    s.sammeln()
    s.fehler[:] = [f for f in s.fehler if "500" not in f and "Platzhalter-Fehler" not in f]     # die 500 sind gewollt


# --- 10. Jahresbericht und Zeilenbreite -----------------------------------------------------------------------------------------

def jahresbericht_textbreite(u, d, s, t):
    """Jahresbericht: Die breiten Tabellen (je Unterordner, Prüfdurchgänge) werden schon bei 760 px Inhaltsbreite zu
    Karten, die schmalen erst bei 600. Fließtext und Hilfesätze enden bei der Zeilenbreite (--zeilenbreite), Kästen
    (.notice) und ihr Text nutzen die ganze Breite, Journaleinträge 90 Zeichen."""
    # Herkunft: test_material_vor_merge.py::test_oberflaeche_statisch (mat-bericht-breit), test_material_textbreite.py
    # (Regeln als Messung; die Quelltextregeln stehen in test_regeln_quelltext.py).
    als(u, s, "materialwart")
    for breite in (1280, 1024):
        groesse(s, breite, 900)
        laden(s, f"/materialablage/ordner/{d['gid']}/bericht", "#mat-inhalt table.mat-bericht-breit")
        m = s.js("""(() => { const w = document.querySelector('#mat-inhalt').getBoundingClientRect().width, zeile = (t) => getComputedStyle(t.querySelector('tbody tr')).display;
          const breit = [...document.querySelectorAll('#mat-inhalt table.mat-bericht-breit')].filter((t) => t.querySelector('tbody tr')).map(zeile);
          const schmal = [...document.querySelectorAll('#mat-inhalt table.list:not(.mat-bericht-breit):not(.mat-bericht-monate)')].filter((t) => t.querySelector('tbody tr')).map(zeile);
          return { w: Math.round(w), breit, schmal }; })()""")
        assert m["breit"] and m["schmal"], m
        if m["w"] > 760:
            assert set(m["breit"]) == {"table-row"} and set(m["schmal"]) == {"table-row"}, m
        else:
            assert 600 < m["w"] and "table-row" not in m["breit"] and set(m["schmal"]) == {"table-row"}, m
    assert m["w"] <= 760, m                                   # 1024 px: der Fall dazwischen kam vor
    groesse(s, 1280, 900)
    b = s.js("""(() => { const zb = (() => { const p = document.createElement('p'); p.className = 'help'; p.style.maxWidth = 'none'; p.style.width = 'var(--zeilenbreite)';
        document.querySelector('#mat-inhalt').append(p);
        const w = getComputedStyle(p).width; p.remove(); return w; })();
      const help = [...document.querySelectorAll('#mat-inhalt p.help:not(.notice)')].map((p) => getComputedStyle(p).maxWidth);
      return { zb, help }; })()""")
    assert b["help"] and all(abs(float(h[:-2]) - float(b["zb"][:-2])) < 0.5 for h in b["help"]), b
    laden(s, f"/materialablage/artikel/{d['journal']}")
    j = s.js("""(() => { const li = document.querySelector('.mat-journal > li'), p = document.createElement('span'); p.style.width = '90ch'; p.style.display = 'block';
      li.append(p); const soll = getComputedStyle(p).width; p.remove(); return [getComputedStyle(li).maxWidth, soll]; })()""")
    assert abs(float(j[0][:-2]) - float(j[1][:-2])) < 0.5, j
    # Ein Kasten, wie ihn die Seiten setzen (p.notice, div.notice mit p.help): ganze Breite, sein Text ebenso.
    n = s.js("""(() => { const i = document.querySelector('#mat-inhalt'), a = document.createElement('p'), b = document.createElement('div');
      a.className = 'notice'; a.textContent = 'Platzhalter'; b.className = 'notice mat-anleitung-hinweis'; b.innerHTML = '<p class="help">Platzhalter</p>';
      i.append(a, b); const w = [getComputedStyle(a).maxWidth, getComputedStyle(b).maxWidth, getComputedStyle(b.firstChild).maxWidth,
        Math.round(a.getBoundingClientRect().width) === Math.round(i.getBoundingClientRect().width - parseFloat(getComputedStyle(i).paddingLeft) - parseFloat(getComputedStyle(i).paddingRight))];
      a.remove(); b.remove(); return w; })()""")
    assert n == ["none", "none", "none", True], n


# --- Ablauf ---------------------------------------------------------------------------------------------------------------------

def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        los = time.time()
        d = aufbauen(u)
        print(f"Welt aufgebaut ({time.time() - los:.1f} s)")
        s = u.seite("materialwart", 1280, 900, False, angebot=False)     # Maus
        t = u.seite("materialwart", 360, 740, True, angebot=False)       # Finger
        try:
            for name, schritte in (
                    ("1. Lange Nummern", (lambda: nummern_ordner_breit(u, d, s), lambda: nummern_schmal(u, d, t),
                                          lambda: nummern_artikel_dialog(u, d, s, t))),
                    ("2. Brotkrumen und Treffflächen", (lambda: brotkrumen_glieder(u, d, s, t), lambda: brotkrumen_maus(u, d, s),
                                                        lambda: brotkrumen_wiki(u, d, s, t), lambda: haken_rundknopf(u, d, s))),
                    ("3. Suchzeile, Reiter, Ultrawide", (lambda: suchzeile_telefon(u, d, t), lambda: suchzeile_katalog_pruefung(u, d, t),
                                                         lambda: reiter_im_dialog_und_ultrawide(u, d, s, t))),
                    ("4. Ordnerleiste und Bestandsbaum", (lambda: ordnerleiste(u, d, s, t), lambda: bestandsbaum(u, d, s, t))),
                    ("5. Übersicht und Prüfungen", (lambda: uebersicht(u, d, s, t), lambda: pruefungen_hinweis(u, d, s))),
                    ("6. Artikelseite und Prüfung angesehen", (lambda: artikelseite(u, d, s, t), lambda: pruefung_angesehen(u, d, s, t))),
                    ("7. Prüfung ausfüllen", (lambda: pruefung_ausfuellen(u, d, s, t),)),
                    ("8. Produktwahl und Katalog", (lambda: produktwahl_foto(u, d, s, t), lambda: katalog(u, d, s, t))),
                    ("9. Dialoge, Toast, Fehlerzustand", (lambda: dialoge_toast_fehler(u, d, s, t),)),
                    ("10. Jahresbericht und Zeilenbreite", (lambda: jahresbericht_textbreite(u, d, s, t),))):
                los = time.time()
                for schritt in schritte:
                    schritt()
                ohne_fehler(s)
                ohne_fehler(t)
                print(f"{name}: bestanden ({time.time() - los:.1f} s)")
        finally:
            s.schliessen()
            t.schliessen()
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
    print(json.dumps({"ok": True}))
