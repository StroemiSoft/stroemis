"""Oberfläche der Materialablage im Browser – Bausteine, die mehrere Funktionen kreuzen:  python tests/test_mat_oberflaeche_browser.py  oder  pytest …

Navigation, Suchzeile, Ordnerleiste, Brotkrumen, lange Nummern, Info-Symbole, Dialoge, Banner der Artikelseite,
Abschlussleiste der Prüfung, Katalog und Textbreiten in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung)
in Chromium – ohne Chromium „übersprungen“ mit rc 0. Ein Server, ein Chromium mit Maus und eines mit Touch; die Größe
wechselt per Emulation, die Rollen per Cookie (nach about:blank, Entscheidung 16 des Plans). Je Baustein einmal gemessen
(Grundsatz 3 des Plans „Tests der Materialablage nach Funktion umbauen“): Was früher als Quelltext von material.js,
material.css, app.css, common.js und den Vorlagen geprüft wurde (Oberfläche Teil A: test_material_l5, …_uiux_u2,
…_vor_merge_3, …_suchzeile, …_geraetetest4, …_nachtrag_sammel, …_nach_merge, …_dg_archiv, …_vor_merge, …_textbreite,
…_reste, …_ohne_kritisch, …_wuensche_2510, …_feinschliff), steht hier als Verhalten; dazu die Messungen aus
test_audit0712_material (A15 lange Nummern, A4 Brotkrumen und Treffflächen). Seit Teil A2 auch die Browserprüfungen der
Plan-Phasen 2, 4, 5b und 5c (test_material_plan_p2, test_plan_p4_material, test_plan_p5b_material, test_plan_p5c_material)
als Abschnitte 11–16 – Größen und Rollen nur so oft, wie sie etwas Eigenes zeigen. Was der Server ausliefert (Gerüst,
Markup je Ansicht, Seitentitel, Ordnerleiste), prüft test_mat_oberflaeche.py.

  1. Lange Seriennummern (Audit A15): Ordner bei 1280/1440 (Maus, mit und ohne Spalte „Prüfen“), enge Tabelle (768 Touch),
     Karten (360 Touch), Artikelseite, Dialog „Artikel aufnehmen“, Meine PSA.
  2. Brotkrumen (Reste 2, Runde 3 B-1, Audit A4): Glieder mit „/ “ am folgenden Glied, als umbrechende Reihe; mit der Maus
     24 px Trefffläche ohne Verschieben, am Finger 44 px und „← Elternordner“ in einer Zeile; die Pfadzeile der
     Strömipedia; Häkchen und Rundknopf mit 24 px Trefffläche.
  3. Navigation und Suchzeile am Telefon (Wünsche vom 26./28.10.2026, Gerätetest T2, Runde 3 V4/V8/V9/V11, Liste nach dem
     Merge 11, A10 Ultrawide): „☰“ und die Nummernsuche in der klebenden Zeile, dasselbe Formular, Lupe aus, Esc klappt
     nichts ein, Drehen hängt zurück (Katalog- und Nummernsuche behalten dabei den Fokus); Schublade schließt bei Tippen daneben ohne, bei Esc und „✕“ mit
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
 11. Übersicht (Plan Phase 2 F5, 5c F4, 6 F17): laufende Durchgänge zuerst, Kacheln dringend zuerst, unter 570 px die
     Liste „Zahl + Wort“; Durchgangslink und hängender Einzug am Finger.
 12. Prüfungen (Plan Phase 2 F6/F7, 4 F18): Sortierknöpfe voll und eng („Sortieren nach“), laufender Durchgang oben,
     Ablage als letztes Glied; am Telefon „Mehr“ und die Filter hinter „Filter“, im Ordner nur mit Artikeln.
 13. Reiter, Suche und „Mehr“ je Rolle (Plan Phase 4 F18/F19, Runde 3 V2): Rechner und Telefon je Rolle, Tablet einmal.
 14. Variante im Katalog, Kontrast (A9), Prüfformular-Editor (A11), Häkchen mit 22 px Fläche, Leistenbreite (F3).
 15. Laden ohne Sprünge (Plan Phase 5b B3, 5c; auch die Leitstelle), Tippflächen frei stehender Links (B7), Text 200 % (B11);
     Ordnerleiste für das Mitglied und in der Übung vom Server.
 16. Kleinigkeiten aus den Nachbesserungen (Farben über Tokens, Felder und Knöpfe am Finger, Journal als Karten, Meine PSA,
     Unterschrift, Berichtigen, Aussonderung, Formular-Menü, Seitentitel je Ansicht) und zuletzt der Leerzustand der
     Prüfdurchgänge (bricht den Durchgang der Welt ab).
 17. Bausteine der Plattform (Teil C1: test_module_*, test_audit0712_rest, test_geraetetest_*): Bilder in ihren Maßen,
     Abschnittsköpfe (Protokoll, Sammelprotokoll, Herstellerdokumente, „Gilt für“, Prüfformular nur mit „i“), Rückruf,
     benutzte Formularversion und Jahresbericht mit dem sichtbaren Datenschutzsatz, Zurück schließt Großansicht, Rückfrage
     und „Unterschreiben“, Pflichtgrund am Feld, „Ordner“ über der Leiste, die Schublade inert am Telefon, 44 px am Finger,
     die Abschlussleiste ohne Überbreite.
Alle Namen und Nummern sind Platzhalter."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, formular_neu, freigeben, jpeg, katalog_grund, mangel_melden, neuer_artikel,  # noqa: E402
                      ordner, pool_neu, produkt_neu, sperren, starten, zuweisen)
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
    # 20 s: Im vollen Lauf (vier Dateien gleichzeitig) brauchte ein Ordner einmal länger als 10 s.
    assert da(s, f"document.querySelector({json.dumps(warten_auf)})", 20), (pfad, warten_auf)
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
    kiste = ordner(adm, fach, "Platzhalter Kiste")       # vierte Ebene unter der Gliederung (Einrückung gedeckelt), leer
    fahrzeug = ordner(adm, gid, "Platzhalter Fahrzeug", "fahrzeug")
    d = dict(ids, gid=gid, lager=lager, regal=regal, fach=fach, kiste=kiste, fahrzeug=fahrzeug)
    # Varianten (Plan Phase 4, F20): die Variante im Modell hinter „|“ bzw. als Bemerkung; dazu ein Prüfformular aus dem
    # Pool, das beiden Produkten zugewiesen ist („Gilt für“ mit zwei Links, Plan Phase 5b B7; Editor A11).
    for modell, beschr, nr in (("Platzhalter-Variantenkarabiner | Platzhalter-Variante", "", "PV-1"),
                               ("Platzhalter-Variantenkarabiner", "Platzhalter-Bemerkung", "PV-2")):
        d[nr] = produkt_neu(adm, ids["karabiner"], modell, nr, description=beschr)
    pool, d["formular"] = pool_neu(adm, ids["karabiner"], "Platzhalter-Formular Varianten",
                                   [{"text": "Platzhalter Hülse", "art": "yesno", "soll": "ja"},
                                    {"text": "Platzhalter Feder", "art": "yesno", "soll": "ja"}])
    r = zuweisen(adm, pool, produkte=[d["PV-1"], d["PV-2"]])
    assert r.status_code == 200, r.get_json()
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
    # Eine offene Kontoanfrage (Name mit Zeichen, die escapt werden müssen) für die Leitstelle (Plan Phase 5b, B3).
    with u.app.test_client() as gast:
        r = gast.post("/api/auth/register", json={"email": "anfrage-platzhalter@example.invalid", "password": "Platzhalter-2026",
                                                  "name": "Platzhalter <b>Anfrage</b>", "gliederung": "Platzhalter-Gliederung",
                                                  "reason": "Platzhalter-Grund"})
        assert r.status_code == 201 and r.json["pending"], r.get_json()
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
           auf: auf ? { text: auf.textContent, sym: !!auf.querySelector('use[href="#sym-menue"]'), h: Math.round(auf.getBoundingClientRect().height), w: Math.round(auf.getBoundingClientRect().width),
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
    Knopf und Formular zurück in die Navigation und schließt die Schublade; der Fokus bleibt dabei im Suchfeld."""
    # Herkunft: test_material_suchzeile.py::test_skript_haengt_um, ::test_stil (Wünsche vom 28.10.2026),
    # test_material_geraetetest4.py::test_t2_ein_platzhalter, test_material_nachtrag_sammel.py::
    # test_changelog_fokus_und_readme_csv (Fokus nach Zurück, Esc, „✕“), test_material_l5.py::test_geraete_nachbesserung_zwei
    # (V9 Platzhalter), test_material_vor_merge_3.py::test_materialablage_statisch (V8 „☰“ nicht im Namen).
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    for pfad in ("/materialablage", "/materialablage/pruefungen"):
        laden(t, pfad)
        # Erst messen, wenn „☰“ umgehängt und gezeichnet ist (unter Last einmal 0 × 0 px, 09.12.2026).
        assert da(t, "document.querySelector('#mat-suchzeile #mat-side-auf') && document.querySelector('#mat-side-auf').getBoundingClientRect().height >= 44", 15), (pfad, zeile(t))
        z = zeile(t)
        assert z["zeile"] == {"hidden": False, "ohneFeld": False, "display": "flex", "position": "sticky", "top": "52px",
                              "kinder": ["mat-side-auf", "mat-suche"]}, (pfad, z)
        assert z["formen"] == 1 and z["felder"] == 1 and z["formIn"] == "zeile" and z["aufIn"] == "zeile", (pfad, z)
        assert z["lupe"]["hidden"] and not z["lupe"]["sicht"] and z["suche"]["submit"] == "none", (pfad, z)
        assert z["auf"]["h"] >= 44 and z["auf"]["w"] >= 44 and z["auf"]["text"] == " Ordner" and z["auf"]["sym"], (pfad, z)   # Zeichen „menue“ (DS-04)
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
    # Den Fokus behält beim Drehen auch die Nummernsuche, wie die Katalogsuche (suchzeile_katalog_pruefung): Am Telefon
    # wird ihre Zeile erst nach dem Umhängen sichtbar, der Fokus folgt danach (Befund 24).
    t.js("document.querySelector('#mat-suche input').focus({ preventScroll: true }); true")
    feld_aktiv = "document.activeElement === document.querySelector('#mat-suche input')"
    groesse(t, 360, 740)
    assert da(t, f"document.querySelector('form.mat-suche').closest('.mat-suchzeile') && {feld_aktiv}", 5), zeile(t)
    assert not zeile(t)["offen"]                                               # zurück am Telefon: weiter zu
    groesse(t, 1280, 900)
    assert da(t, f"document.querySelector('form.mat-suche').closest('.mat-nav') && {feld_aktiv}", 5), zeile(t)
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
    assert k["aufText"] == " Kategorien" and k["aufH"] >= 44 and k["textPos"] == "absolute", k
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
    # Die Marke wird erst nach dem Zeichnen der Liste angesprungen – darauf warten (unter Last einmal zu früh gemessen).
    assert da(s, "location.hash === '' && document.activeElement && document.activeElement.id === 'pr-zu-titel'", 10), \
        s.js("[location.hash, document.activeElement && document.activeElement.id]")
    f = s.js("""(() => { const g = document.querySelector('#pr-filter'), t = document.querySelector('#pr-zu-titel');
      return { rolle: g.getAttribute('role'), name: g.getAttribute('aria-label'), klasse: g.className, gewaehlt: g.querySelector('[aria-pressed="true"]').textContent,
               knoepfe: [...g.querySelectorAll('button')].map((b) => [b.getAttribute('aria-pressed'), getComputedStyle(b).flexGrow, getComputedStyle(b).whiteSpace]),
               titelOben: Math.round(t.getBoundingClientRect().top), tab: t.getAttribute('tabindex'), abschnitt: t.closest('section').id,
               hash: location.hash, fokus: document.activeElement.id,
               gerollt: scrollY > 0 && (scrollY >= document.scrollingElement.scrollHeight - innerHeight - 1 || t.getBoundingClientRect().top < 150) }; })()""")
    assert f["rolle"] == "group" and f["name"] == "Status" and "c-tabs" in f["klasse"] and "mat-filter" in f["klasse"], f
    assert f["gewaehlt"].startswith("Überfällig") and all(p in ("true", "false") and g == "0" and w == "nowrap" for p, g, w in f["knoepfe"]), f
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


# --- 11. Übersicht: Kacheln, Liste am Telefon, laufende Durchgänge ----------------------------------------------------------

DRINGEND = ["ueberfaellig", "gesperrt", "lebensdauer", "neu", "bald_faellig", "einsatzbereit"]
STATUSTITEL = {"ueberfaellig": "überfällig", "gesperrt": "gesperrt", "lebensdauer": "Lebensdauer erreicht",
               "neu": "neu (Eingangsprüfung)", "einsatzbereit": "einsatzbereit"}
UE_LAGE = r"""(() => { const sicht = (e) => Boolean(e) && e.getClientRects().length > 0, flach = (t) => t.replace(/­/g, '').replace(/\s+/g, ' ').trim();
  const h2 = [...document.querySelectorAll('#mat-inhalt h2')].filter(sicht), box = document.querySelector('.mat-statuskacheln');
  const runden = document.querySelector('#mat-runden .mat-runden'), naechste = h2.find((h) => h.textContent.startsWith('Als Nächstes'));
  return { h2: h2.map((h) => h.firstChild.textContent.trim()), n: box.dataset.n,
    kacheln: [...box.querySelectorAll('.mat-kachel')].filter(sicht).map((k) => [flach(k.innerText), k.getAttribute('href')]),
    nullzeile: sicht(document.querySelector('.mat-nullzeile')), nullLinks: document.querySelectorAll('.mat-nullzeile a, .mat-kachel.null').length,
    zeilen: [...document.querySelectorAll('.mat-statuszeilen > li')].filter(sicht).map((li) => { const a = li.querySelector('a'), r = (a || li).getBoundingClientRect();
      return { text: flach(li.textContent), href: a ? a.getAttribute('href') : null, h: r.height, w: r.width }; }),
    rahmen: document.querySelector('.mat-kachelrahmen').getBoundingClientRect().width,
    rundenVorher: Boolean(runden && naechste && (runden.compareDocumentPosition(naechste) & Node.DOCUMENT_POSITION_FOLLOWING)),
    runden: [...document.querySelectorAll('#mat-runden li > a')].filter(sicht).map((a) => [getComputedStyle(a).display, Math.round(a.getBoundingClientRect().height)]),
    seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })()"""


def uebersicht_status(u, d, s, t):
    """Übersicht: laufende Prüfdurchgänge vor „Als Nächstes zu prüfen“ vor „Fälligkeiten je Ordner“; Kacheln nur für
    Status mit Artikeln, das Dringende zuerst (überfällig, gesperrt, Lebensdauer, neu, bald fällig, einsatzbereit), der
    Bestand zuletzt (data-n zählt ihn mit), ab Tablet als Kacheln. Unter 570 px Kachelrahmen statt der Kacheln eine Liste
    „Zahl + Wort“ in zwei Spalten ohne Nullzeile, dieselben Links, am Finger 44 px; der Tipp auf „überfällig“ filtert
    „Prüfungen“. Am Finger: Durchgangslink 44 px (echte Fläche), Fälligkeiten mit hängendem Einzug."""
    # Herkunft: test_material_plan_p2.py::uebersicht, ::test_browser (F5 mit laufendem Durchgang) und ::test_statisch (F5);
    # test_plan_p5c_material.py::uebersicht und ::test_statisch (F4 Statuszeilen); test_material_l5.py::
    # test_geraete_nachbesserung_zwei (B5 Durchgangslink 44 px), ::test_geraete_nachbesserung (hängender Einzug).
    from einfuehrung_browser import PASSWORT, mail
    start = u._anmelden(mail("materialwart"), PASSWORT).get(f"{API}/start").json
    z = start["zaehlung"]
    erwartet = [(st, z[st]) for st in DRINGEND if z[st]]
    assert [st for st, _ in erwartet][:2] == ["ueberfaellig", "gesperrt"], erwartet        # die Welt deckt die Reihenfolge ab
    hrefs = [f"/materialablage/pruefungen?status={st}#zu-pruefen" for st, _ in erwartet] + [None]
    texte = [f"{n} bald fällig ({start['schwelle_tage']} Tage)" if st == "bald_faellig" else f"{n} {STATUSTITEL[st]}"
             for st, n in erwartet] + [f"{start['bestand']} Artikel im Bestand"]
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, "/materialablage", "#mat-runden .mat-runden")
    m = s.js(UE_LAGE)
    assert m["h2"].index("Laufende Prüfdurchgänge") < m["h2"].index("Als Nächstes zu prüfen") < m["h2"].index("Fälligkeiten je Ordner"), m
    assert m["rundenVorher"] and m["n"] == str(len(erwartet) + 1), m
    assert [h for _, h in m["kacheln"]] == hrefs and [k for k, _ in m["kacheln"]] == texte, m
    assert m["nullzeile"] and m["nullLinks"] == 0 and not m["zeilen"] and m["seitlich"] <= 0, m
    n = s.js("(() => { const c = getComputedStyle(document.querySelector('.mat-nullzeile')); return [c.color, c.fontSize]; })()")
    assert n == [s.js(f"{TOKEN_JS}('--grau')"), s.js(f"{TOKEN_JS}('--fs-klein', 'fontSize')")], n     # leise, klein
    als(u, t, "materialwart")
    groesse(t, 768, 1024)
    laden(t, "/materialablage", "#mat-runden .mat-runden")
    m = t.js(UE_LAGE)
    assert m["rahmen"] >= 570 and [h for _, h in m["kacheln"]] == hrefs and not m["zeilen"], m
    assert m["runden"] and all(art in ("inline-flex", "flex") and h >= 44 for art, h in m["runden"]), m     # (im Flex-Eltern „flex“)
    e = t.js("(() => { const c = getComputedStyle(document.querySelector('#mat-inhalt table.list.mat-ue td.mat-ue-name')); return [c.textIndent, parseFloat(c.paddingLeft)]; })()")
    assert e[0] == "-38px" and e[1] >= 44, e
    groesse(t, 360, 740)
    laden(t, "/materialablage", "#mat-runden .mat-runden")
    m = t.js(UE_LAGE)
    assert m["rahmen"] < 570 and not m["kacheln"] and not m["nullzeile"] and m["seitlich"] <= 0, m
    assert [x["text"] for x in m["zeilen"]] == texte and [x["href"] for x in m["zeilen"]] == hrefs, m
    assert all(x["w"] < m["rahmen"] * 0.6 and x["h"] >= 44 for x in m["zeilen"]), m
    tippe(t, ".mat-statuszeilen a.s-ueberfaellig")
    assert da(t, "location.pathname === '/materialablage/pruefungen' && location.search === '?status=ueberfaellig'", 10), t.js("location.href")


# --- 12. Prüfungen: Sortierknöpfe, Filter hinter „Filter“, „Mehr“ am Telefon --------------------------------------------------

SICHTBAR = "const sicht = (e) => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';"
PR_KOPF = f"""(() => {{ {SICHTBAR}
  const t = document.querySelector('#pr-liste table.mat-artikel');
  const koepfe = [...t.querySelectorAll('thead th')].filter(sicht).map((th) => [th.innerText.replace(/\\s+/g, ' ').trim(),
    [...th.querySelectorAll('.mat-sort')].filter(sicht).length]);
  const sw = document.querySelector('.mat-sortwahl'), alle = document.querySelector('.mat-kartenkopf .mat-alle-feld');
  return {{ koepfe, sortwahl: Boolean(sw && sicht(sw)), alle: Boolean(alle && sicht(alle)),
           inhalt: document.querySelector('#mat-inhalt').getBoundingClientRect().width,
           seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth }}; }})()"""


def pruefungen_sortieren(u, d, s):
    """Prüfungen: je sichtbarem Spaltenkopf höchstens ein Sortierknopf. Volle Tabelle (über 1099 px Inhaltsbreite): sieben
    Sortierknöpfe, kein „Sortieren nach“. Enge Tabelle (1280 px neben der Ordnerleiste): zusammengelegte Köpfe als Text
    („Inventar-Nr. … Seriennummer“, „Status … Nächste Prüfung“), sortiert wird danach über „Sortieren nach“ (ohne „alle
    auswählen“). Mit laufendem Durchgang steht er oben, ohne Knopf „Prüfdurchgang anlegen“ im Kasten; im Durchgang steht die
    Ablage als letztes Glied des Pfads (ganzer Pfad im title)."""
    # Herkunft: test_material_plan_p2.py::pruefungen_eng (F6, 1920/1280/1100/760 – hier 1920 und 1280), ::test_browser
    # (#pr-runden mit laufendem Durchgang), ::test_statisch (F6); test_material_uiux_u2.py::test_b13_kleinigkeiten
    # (letztesGlied); test_material_nach_merge.py::test_oberflaeche_statisch (rundenKasten oben).
    als(u, s, "materialwart")
    groesse(s, 1920, 1080)
    laden(s, "/materialablage/pruefungen", "#pr-liste table.mat-artikel")
    m = s.js(PR_KOPF)
    assert m["inhalt"] > 1099 and not m["sortwahl"] and m["seitlich"] <= 0, m
    assert sum(n for _, n in m["koepfe"]) == 7 and all(n == 1 for k, n in m["koepfe"] if k != "Ablage"), m
    groesse(s, 1280, 900)
    laden(s, "/materialablage/pruefungen", "#pr-liste table.mat-artikel")
    assert da(s, "document.querySelector('.mat-sortwahl') && !document.querySelector('.mat-sortwahl').hidden", 5)
    m = s.js(PR_KOPF)
    assert 600 < m["inhalt"] <= 1099 and all(n <= 1 for _, n in m["koepfe"]) and m["seitlich"] <= 0, m
    assert any(k.startswith("Inventar-Nr.") and "Seriennummer" in k and n == 1 for k, n in m["koepfe"]), m
    assert any(k.startswith("Status") and "Nächste Prüfung" in k and n == 1 for k, n in m["koepfe"]), m
    assert m["sortwahl"] and not m["alle"], m
    assert s.waehlen("#mat-sortwahl", "faellig") is None
    assert da(s, "document.querySelector('#mat-sortwahl').value === 'faellig' && document.querySelector('th[aria-sort=\"ascending\"] [data-feld=\"faellig\"]')"), s.js(PR_KOPF)
    m = s.js(PR_KOPF)
    assert m["sortwahl"] and all(n <= 1 for _, n in m["koepfe"]), m
    r = s.js("[Boolean(document.querySelector('#pr-runden .mat-runden')), document.querySelectorAll('#pr-runden [data-act=\"runde\"]').length, document.querySelectorAll('.mat-runden-alt').length]")
    assert r == [True, 0, 0], r
    # Im Prüfdurchgang steht die Ablage als letztes Glied des Pfads, der ganze Pfad im title.
    laden(s, f"/materialablage/durchgang/{d['dg_uebung']}", "#mat-inhalt tbody tr")
    ablage = s.js("[...document.querySelectorAll('#mat-inhalt tbody :is(.mat-eng-zusatz, td.mat-eng-weg)[title]')].map((e) => [e.textContent, e.title])")
    assert ablage and all(text == titel.split(" / ")[-1].split(" › ")[-1] for text, titel in ablage), ablage
    assert any(text != titel for text, titel in ablage), ablage


def mehr_und_filter(u, d, s, t):
    """Telefon (375 Touch, Material-Verwaltung): „Mehr“ auf „Prüfungen“ (44 px) öffnet „Prüfdurchgang anlegen“, Esc gibt
    den Fokus an „Mehr“ zurück. Der Statusfilter steht zugeklappt hinter „Filter“ (44 px) in der Zeile von „Sortieren
    nach“: aufklappen, „neu“ wählen – „Filter (1)“, bleibt offen, Fokus am Filter, ein Satz sagt, was gefiltert ist, und
    setzt zurück. Archiv der Prüfdurchgänge: Ordner und Titel hinter „Filter (1)“, aufgeklappt Fokus auf dem Ordner. Ordner:
    „Filter“ in der Zeile der Abschnittsüberschrift – nur, wo es Artikel gibt (ein leerer Ordner hat keinen). Am Rechner
    stehen die Filter offen, ohne Klappe."""
    # Herkunft: test_plan_p4_material.py::mehr_bedienen und ::test_statisch (F18 Filter); test_material_l5.py::
    # test_geraete_nachbesserung (zeigeFilter, leerer Ordner).
    als(u, t, "matverwaltung")
    groesse(t, 375, 812)
    laden(t, "/materialablage/pruefungen", "#pr-liste table")
    assert da(t, "document.querySelector('.mat-kopf-mehr > summary') && document.querySelector('.mat-kopf-mehr > summary').getClientRects().length", 5)
    g = t.js("(() => { const b = document.querySelector('.mat-kopf-mehr > summary').getBoundingClientRect(); return [b.width, b.height]; })()")
    assert g[0] >= 44 and g[1] >= 44, g
    tippe(t, ".mat-kopf-mehr > summary")
    assert da(t, "document.querySelector('.mat-kopf-mehr[open]')", 5)
    tippe(t, '.mat-kopf-mehr [data-act="runde"]')
    assert da(t, "document.querySelector('#dlg[open] #rd-titel')"), "Dialog Prüfdurchgang"
    t.taste()
    assert da(t, "!document.querySelector('#dlg[open]') && document.activeElement && document.activeElement.matches('.mat-kopf-mehr > summary')"), \
        t.js("document.activeElement.outerHTML.slice(0, 80)")
    klappe = "document.querySelector('[data-act=\"filter-klappe\"]')"
    zu = t.js(f"[{klappe}.getAttribute('aria-expanded'), {klappe}.textContent.trim(), document.querySelector('#pr-filter').getClientRects().length, {klappe}.getBoundingClientRect().height]")
    assert zu[:3] == ["false", "Filter", 0] and zu[3] >= 44, zu
    tippe(t, '[data-act="filter-klappe"]')
    assert da(t, f"document.querySelector('#pr-filter').getClientRects().length && {klappe}.getAttribute('aria-expanded') === 'true'", 5)
    tippe(t, '#pr-filter [data-f="neu"]')
    assert da(t, f"{klappe}.textContent.trim() === 'Filter (1)' && document.activeElement && document.activeElement.dataset.f === 'neu'")
    assert t.js("document.querySelector('#pr-filter').getClientRects().length > 0")
    assert t.js("document.querySelector('.mat-filterklappe-stand').textContent.replace(/\\s+/g, ' ').trim()") == \
        "Gefiltert: Status „Neu (Eingangsprüfung)“ – Filter zurücksetzen"
    z = t.js("(() => { const f = document.querySelector('.mat-filterklappe-knopf').getBoundingClientRect(), w = document.querySelector('.mat-sortwahl select').getBoundingClientRect(); return [f.top, f.bottom, w.top, w.bottom]; })()")
    assert z[2] < z[1] and z[0] < z[3], z
    tippe(t, ".mat-filterklappe-stand .lnk")
    assert da(t, f"{klappe}.textContent.trim() === 'Filter' && !document.querySelector('.mat-filterklappe-stand')")
    laden(t, "/materialablage/durchgaenge?q=Platzhalter", "[data-act=\"dg-filter-klappe\"]")
    assert t.js("[document.querySelector('[data-act=\"dg-filter-klappe\"]').textContent.trim(), document.querySelector('#dg-filter').getClientRects().length]") == ["Filter (1)", 0]
    tippe(t, '[data-act="dg-filter-klappe"]')
    assert da(t, "document.querySelector('#dg-filter').getClientRects().length && document.activeElement.id === 'dg-ordner'")
    laden(t, f"/materialablage/ordner/{d['gid']}", "#mat-artikel-titel")
    assert da(t, "document.querySelector('.mat-filter-auf')", 5)
    z = t.js("(() => { const h = document.querySelector('#mat-artikel-titel').getBoundingClientRect(), f = document.querySelector('.mat-filter-auf').getBoundingClientRect(); return [h.top, h.bottom, f.top + f.height / 2, f.height]; })()")
    assert z[0] <= z[2] <= z[1] + 12 and z[3] >= 44, z
    laden(t, f"/materialablage/ordner/{d['kiste']}")
    assert da(t, "document.querySelector('#mat-inhalt .leerzustand, #mat-artikel-titel')", 5)
    assert t.js("[document.querySelectorAll('.mat-filter-auf').length, document.querySelector('#mat-inhalt').textContent.includes('liegen in Unterordnern')]") == [0, False]
    groesse(t, 360, 740)
    als(u, s, "matverwaltung")
    laden(s, "/materialablage/pruefungen", "#pr-liste table")
    assert s.js("!document.querySelector('[data-act=\"filter-klappe\"]').getClientRects().length && document.querySelector('#pr-filter').getClientRects().length > 0")
    laden(s, "/materialablage/durchgaenge", "#dg-filter")
    assert s.js("!document.querySelector('[data-act=\"dg-filter-klappe\"]').getClientRects().length && document.querySelector('#dg-filter').getClientRects().length > 0")


# --- 13. Reiter, Suche und „Mehr“ je Rolle -----------------------------------------------------------------------------------------

# Die Aktionen des Seitenkopfs: am Rechner die sichtbaren grauen Knöpfe, Links und die Einträge ihrer Untermenüs; am
# Telefon die Einträge von „Mehr“ (und was daneben sichtbar bleibt).
AKTIONEN = r"""(() => {
  const text = (el) => { if (el.getAttribute('aria-label') && !el.matches('summary')) return el.getAttribute('aria-label');
    const k = el.cloneNode(true); k.querySelectorAll('[aria-hidden="true"], [hidden]').forEach((x) => x.remove());
    k.querySelectorAll('.mat-meldezahl').forEach((x) => { x.textContent = x.textContent.trim() ? ` (${x.textContent.trim()})` : ''; });
    return k.textContent.replace(/\s+/g, ' ').trim(); };
  const ziel = (el) => (el.dataset.act ? `[${el.dataset.act}]` : '') + (el.getAttribute('href') && el.getAttribute('href') !== '#' ? ' → ' + el.getAttribute('href') : '');
  const eintrag = (el) => { const s = el.querySelector(':scope > strong'); return (s ? text(s) : text(el)) + ziel(el); };
  const reihe = document.querySelector('#mat-inhalt .page-head > .btn-row, #mat-inhalt .page-head > .mat-ordnertitel > .btn-row');
  if (!reihe) return { reihe: false };
  const sicht = (e) => e.getClientRects().length > 0;
  const mehr = reihe.querySelector(':scope > .mat-kopf-mehr');
  const knoepfe = [...reihe.children].filter((e) => sicht(e) && e !== mehr);
  const flach = knoepfe.flatMap((e) => (e.matches('details.menue') ? [...e.querySelectorAll(':scope > .menue-liste > :is(a, button)')].map(eintrag) : [eintrag(e)]));
  return { reihe: true, mehrSichtbar: Boolean(mehr && sicht(mehr)),
           mehr: mehr ? [...mehr.querySelectorAll(':scope > .menue-liste > :is(a, button)')].map(eintrag) : [],
           sichtbar: flach, teile: knoepfe.length };
})()"""

LAGE = r"""(() => {
  const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return { l: b.left, r: b.right, o: b.top + scrollY, u: b.bottom + scrollY, h: b.height, w: b.width }; };
  const sicht = (e) => e && e.getClientRects().length > 0;
  const nav = document.querySelector('.mat-nav'), reiter = document.querySelector('.mat-reiter');
  const tabs = [...reiter.querySelectorAll('a')].map((a) => { const b = a.getBoundingClientRect(), rr = reiter.getBoundingClientRect();
    const t = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
    return { aktiv: a.classList.contains('aktiv'), oben: Math.round(b.top), h: b.height,
             imBild: b.left >= rr.left - 1 && b.right <= rr.right + 1, trifft: Boolean(t && (t === a || a.contains(t))) }; });
  const feld = [...document.querySelectorAll('.mat-nav input[type=search], .mat-suchzeile input[type=search]')].find(sicht);
  const zeile = feld ? feld.closest('.mat-nav, .mat-suchzeile') : null;
  const erste = (sel) => { const e = [...document.querySelectorAll(sel)].find(sicht); return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null; };
  return { nav: r(nav), h1: r(document.querySelector('#mat-inhalt h1')), kopf: r(document.querySelector('#mat-inhalt .page-head')),
           tabs, reiterRollt: reiter.scrollWidth - reiter.clientWidth, maske: getComputedStyle(reiter).maskImage || getComputedStyle(reiter).webkitMaskImage,
           rolltRechts: reiter.classList.contains('rollt-rechts'),
           feld: r(feld), feldIn: zeile ? (feld.closest('.mat-nav') ? 'nav' : 'suchzeile') : null, zeile: r(zeile),
           suche: r(feld ? feld.closest('form, .mat-suchzeile-kopf') : null),
           ersteListe: erste('#mat-inhalt table.list tbody tr, #mat-inhalt ul.mat-baum > li'), zuPruefen: erste('#pr-liste table.list tbody tr'),
           filterZu: !sicht(document.querySelector('#pr-filter')), titel: document.title,
           seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth };
})()"""


def kopf_seiten(d):
    return [("Übersicht", "/materialablage", "#mat-inhalt h1", "Übersicht"),
            ("Prüfungen", "/materialablage/pruefungen", "#pr-liste table, #pr-liste .leerzustand", "Prüfungen"),
            ("Bestand", "/materialablage/bestand", "#mat-inhalt .mat-baum, #mat-inhalt .leerzustand", "Bestand"),
            ("Ordner", f"/materialablage/ordner/{d['gid']}", "#mat-artikel-titel", "Übung Gliederung"),
            ("Katalog", "/materialablage/katalog", "#kat-liste table", "Katalog")]


def kopf_ruhig(s, warten):
    """Seite steht: das Ziel ist da, nichts lädt mehr, und Kopf und Reiter ändern sich zwischen zwei Bildern nicht mehr
    (kopfMehr hängt an einem MutationObserver)."""
    assert da(s, f"document.querySelector({json.dumps(warten)}) && !document.querySelector('#mat-inhalt .mat-laedt')"), warten
    vorher, ende = None, time.time() + 5
    while time.time() < ende:
        jetzt = s.js(f"new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(() => ok(JSON.stringify([{AKTIONEN}, document.querySelector('.mat-reiter').scrollLeft])))))")
        if jetzt == vorher:
            return
        vorher = jetzt
    raise AssertionError(("Kopf kommt nicht zur Ruhe", warten))


def kopf_reiter_suche(u, d, s, t):
    """Je Rolle (Materialwart, Prüfer, Material-Verwaltung) auf Übersicht, Prüfungen, Bestand, Ordner und Katalog:
    Reiter in EINER Zeile, der aktive im Bild und treffbar, am Finger 44 px; rollt die Zeile, mit Randmaske. Eine Stelle für
    die Suche – ab 1024 px rechts bündig in der Reiterzeile, darunter in der Zeile direkt unter den Reitern (mindestens 200 px
    breit). Am Rechner die Aktionen des Seitenkopfs als Knöpfe, am Telefon (375) ab zwei Teilen alle in EINEM „Mehr“ –
    dieselben Einträge –, ein einzelner Teil bleibt, wie er ist; der Kopf bleibt einzeilig. Der Reitertitel nennt die
    Ansicht vorn und endet mit „Materialablage – strömis.de“. Am Tablet (768, nur Materialwart) dasselbe ohne „Mehr“."""
    # Herkunft: test_plan_p4_material.py::je_seite (F18/F19, 3 Größen × 3 Rollen – hier Rechner und Telefon je Rolle, das
    # Tablet nur für den Materialwart) und ::test_browser, ::test_statisch (Reiter rollen, kopfMehr, Suche in der Reiterzeile);
    # test_material_vor_merge_3.py::test_materialablage_statisch (V2 seitenTitel je Ansicht).
    rechner, zweige = {}, set()
    for rolle in ("materialwart", "pruefer", "matverwaltung"):
        als(u, s, rolle)
        groesse(s, 1280, 900)
        for titel, pfad, warten, name in kopf_seiten(d):
            wo = (rolle, 1280, titel)
            laden(s, pfad, warten)
            kopf_ruhig(s, warten)
            m, a = s.js(LAGE), s.js(AKTIONEN)
            kopf_pruefen(m, wo, touch=False)
            assert m["titel"] == f"{name} – Materialablage – strömis.de", (wo, m["titel"])
            assert m["feldIn"] == "nav" and abs(m["suche"]["r"] - m["nav"]["r"]) <= 2 and m["feld"]["o"] < m["nav"]["u"], (wo, m)
            if a["reihe"]:
                assert not a["mehrSichtbar"], (wo, a)
                rechner[(rolle, titel)] = (a["sichtbar"], a["teile"])
    assert rechner[("matverwaltung", "Prüfungen")][0] == ["Echtheit prüfen → /materialablage/pruefen", "Prüfdurchgang anlegen[runde]",
                                                         "Abgeschlossene Prüfdurchgänge → /materialablage/durchgaenge"], rechner
    erste = {}
    for rolle in ("materialwart", "pruefer", "matverwaltung"):
        als(u, t, rolle)
        groesse(t, 375, 812)
        for titel, pfad, warten, _ in kopf_seiten(d):
            wo = (rolle, 375, titel)
            laden(t, pfad, warten)
            kopf_ruhig(t, warten)
            m, a = t.js(LAGE), t.js(AKTIONEN)
            kopf_pruefen(m, wo, touch=True)
            assert m["feldIn"] == "suchzeile" and m["nav"]["u"] - 12 <= m["zeile"]["o"] <= m["h1"]["o"] and m["feld"]["w"] >= 200, (wo, m)
            sichtbar, teile = rechner.get((rolle, titel), ([], 0))
            if a["reihe"] and teile >= 2:
                assert a["mehrSichtbar"] and not a["sichtbar"] and a["mehr"] == sichtbar, (wo, a, sichtbar)
                zweige.add("mehr")
            elif a["reihe"]:
                assert not a["mehrSichtbar"] and a["sichtbar"] == sichtbar, (wo, a)
                zweige.add("einzeln")
            if titel in ("Prüfungen", "Bestand", "Katalog", "Übersicht"):
                assert m["kopf"]["h"] <= 62, (wo, m["kopf"])
            erste[(rolle, titel)] = (m["zuPruefen"] if titel == "Prüfungen" else m["ersteListe"], m["filterZu"])
    assert zweige == {"mehr", "einzeln"}, zweige
    # Die erste Listenzeile steht am Telefon höher, weil die Statusfilter zugeklappt sind (F18): auf „Prüfungen“ ohne
    # offene Filter, auf „Bestand“ im ersten Bild.
    for (rolle, titel), (oben_, filter_zu) in erste.items():
        if titel == "Prüfungen":
            assert filter_zu, (rolle, titel)
        if titel == "Bestand":
            assert oben_ is not None and oben_ <= 270, (rolle, titel, oben_)          # Grenze aus F18
    print(f"  erste Zeile am Telefon: {erste}")
    als(u, t, "materialwart")
    groesse(t, 768, 1024)
    for titel, pfad, warten, _ in kopf_seiten(d):
        wo = ("materialwart", 768, titel)
        laden(t, pfad, warten)
        kopf_ruhig(t, warten)
        m = t.js(LAGE)
        kopf_pruefen(m, wo, touch=True)
        assert m["feldIn"] == "suchzeile" and m["nav"]["u"] - 12 <= m["zeile"]["o"] <= m["h1"]["o"] and m["feld"]["w"] >= 200, (wo, m)
    groesse(t, 360, 740)


def kopf_pruefen(m, wo, touch):
    assert len({x["oben"] for x in m["tabs"]}) == 1, (wo, m["tabs"])
    aktiv = [x for x in m["tabs"] if x["aktiv"]]
    assert len(aktiv) == 1 and aktiv[0]["imBild"] and aktiv[0]["trifft"], (wo, m["tabs"])
    assert not touch or all(x["h"] >= 44 for x in m["tabs"]), (wo, m["tabs"])
    if m["reiterRollt"] > 1:
        assert m["rolltRechts"] or not m["tabs"][0]["imBild"], (wo, "kein Randhinweis")
        assert m["maske"] and m["maske"] != "none", (wo, m["maske"])
    assert m["feld"] and m["seitlich"] <= 0, (wo, m)


# --- 14. Katalog-Variante, Kontrast, Prüfformular-Editor, Häkchen, Leistenbreite ----------------------------------------------

KONTRAST = r"""(() => {
  const parse = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return [0, 0, 0, 0]; const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const mix = (o, u) => { const a = o[3]; return [o[0] * a + u[0] * (1 - a), o[1] * a + u[1] * (1 - a), o[2] * a + u[2] * (1 - a), 1]; };
  const grund = (el) => { const s = []; for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c[3] > 0) { s.push(c); if (c[3] >= 1) break; } }
    let bg = [255, 255, 255, 1]; for (let i = s.length - 1; i >= 0; i--) bg = mix(s[i], bg); return bg; };
  const out = [];
  for (const e of document.querySelectorAll('a, button, summary, .lnk, [role="menuitem"], mark, a *, button *, summary *')) {
    if (!e.getClientRects().length || e.closest('[hidden], [inert], details:not([open]) > :not(summary), dialog:not([open]), .bauchbinde, header, .einfuehrung-angebot')) continue;
    const eigen = [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join('').trim();
    const t = e.matches('a, button, summary, .lnk, [role="menuitem"]') ? eigen || (e.innerText || '').trim() : eigen;
    const cs = getComputedStyle(e);
    if (!t || cs.visibility === 'hidden' || +cs.opacity === 0) continue;
    const bg = grund(e), fg = mix(parse(cs.color), bg);
    const a = lum(fg), b = lum(bg), q = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const gross = parseFloat(cs.fontSize) >= 24 || (parseFloat(cs.fontSize) >= 18.66 && +cs.fontWeight >= 700);
    if (q < (gross ? 3 : 4.5)) out.push({ text: t.slice(0, 30), klasse: String(e.className).slice(0, 40), q: Math.round(q * 100) / 100, fg: cs.color, bg: bg.slice(0, 3).map(Math.round).join(',') });
  }
  return out;
})()"""


def variante_und_editor(u, d, s):
    """Katalog: die Variante steht im fetten Link des Namens (gleiche Farbe, Stärke, Größe, nicht leise), auf der
    Produktseite in der Schrift der Überschrift. Prüfformular-Editor: jede Auswahl „Art“ hat einen eigenen Namen („Art von
    Prüfpunkt n“, auch im Zugänglichkeitsbaum), „Soll“ ebenso."""
    # Herkunft: test_plan_p4_material.py::variante (F20), ::editor (A11), ::test_statisch.
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/katalog?kategorie={d['karabiner']}", "#kat-liste table")
    for nr, wort in (("PV-1", "Platzhalter-Variante"), ("PV-2", "Platzhalter-Bemerkung")):
        m = s.js(f"""(() => {{ const a = document.querySelector('#kat-liste a[href="/materialablage/katalog/produkt/{d[nr]}"]');
          const v = a.querySelector('.mat-variante'), n = a.querySelector('strong'), cv = getComputedStyle(v), cn = getComputedStyle(n);
          return [a.textContent.replace(/\\s+/g, ' ').trim(), v.textContent, cv.color === cn.color, cv.fontWeight === cn.fontWeight, +cv.fontWeight,
                  cv.fontSize === cn.fontSize, v.classList.contains('muted')]; }})()""")
        assert m[0] == f"Platzhalter-Variantenkarabiner {wort}" and m[1] == wort and m[2] and m[3] and m[4] >= 700 and m[5] and not m[6], m
    laden(s, f"/materialablage/katalog/produkt/{d['PV-1']}", "#mat-inhalt h1 .mat-variante")
    m = s.js("""(() => { const h = document.querySelector('#mat-inhalt h1'), v = h.querySelector('.mat-variante'), ch = getComputedStyle(h), cv = getComputedStyle(v);
      return [v.textContent, cv.color === ch.color, cv.fontWeight === ch.fontWeight, cv.fontSize === ch.fontSize]; })()""")
    assert m == ["Platzhalter-Variante", True, True, True], m
    als(u, s, "matverwaltung")
    laden(s, f"/materialablage/katalog/formular/{d['formular']}", "select.fp-art")
    namen = s.js("[...document.querySelectorAll('select.fp-art')].map((e) => e.getAttribute('aria-label'))")
    assert namen == ["Art von Prüfpunkt 1", "Art von Prüfpunkt 2"], namen
    soll = s.js("[...document.querySelectorAll('.fp-soll')].map((e) => e.getAttribute('aria-label'))")
    assert soll == ["Soll von Prüfpunkt 1", "Soll von Prüfpunkt 2"], soll
    knoten = s.b.rufen("DOM.getDocument")["root"]["nodeId"]
    sel = s.b.rufen("DOM.querySelector", nodeId=knoten, selector="select.fp-art")["nodeId"]
    ax = s.b.rufen("Accessibility.getPartialAXTree", nodeId=sel, fetchRelatives=False)["nodes"][0]
    assert ax["name"]["value"] == "Art von Prüfpunkt 1", ax.get("name")


def kontrast(u, d, s, t):
    """Auf Übersicht, Ordner (mit gewähltem Häkchen), Kategorie, Prüfungen (mit den Vorschlägen der Nummernsuche) und
    Produktseite kein Link oder Textknopf unter 4,5 : 1 (groß: 3 : 1); am Telefon mit offener Schublade, deren „✕“
    Anthrazit ist wie jeder Textknopf."""
    # Herkunft: test_plan_p4_material.py::kontrast (A9) und ::test_statisch (Vorschläge, Inventarnummer, Leiste).
    seiten = (("/materialablage", None), (f"/materialablage/ordner/{d['gid']}", "wahl"),
              (f"/materialablage/katalog?kategorie={d['karabiner']}", None), ("/materialablage/pruefungen", "suche"),
              (f"/materialablage/katalog/produkt/{d['PV-1']}", None))
    anthrazit = s.js(f"{TOKEN_JS}('--anthrazit')")
    for seite in (s, t):
        als(u, seite, "matverwaltung")
        if seite is t:
            groesse(t, 375, 812)
        for pfad, schritt in seiten:
            laden(seite, pfad)
            assert da(seite, "!document.querySelector('#mat-inhalt .mat-laedt')", 10), pfad
            if seite is t and t.js("Boolean(document.querySelector('#mat-side-auf')) && getComputedStyle(document.querySelector('#mat-side-auf')).display !== 'none'"):
                tippe(t, "#mat-side-auf")
                assert da(t, "document.querySelector('#mat-side').classList.contains('open') && document.querySelector('#mat-side-zu').getClientRects().length", 5)
                t.ruhe(1.0)
                assert t.js("getComputedStyle(document.querySelector('#mat-side-zu')).color") == anthrazit, pfad
            if schritt == "wahl" and seite is s:
                s.js("document.querySelector('.mat-wahl-art').click(); true")
                assert da(s, "document.querySelector('.mat-wahl-art').checked", 5)
            if schritt == "suche":
                seite.js("(() => { const i = [...document.querySelectorAll('.mat-suche input')].find((x) => x.getClientRects().length); i.focus(); i.value = 'PLATZH'; i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()")
                assert da(seite, "document.querySelector('#mat-vorschlaege mark')"), "Vorschläge"
                seite.js("(() => { const i = [...document.querySelectorAll('.mat-suche input')].find((x) => x.getClientRects().length); i.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true })); return true; })()")
                assert da(seite, "document.querySelector('#mat-vorschlaege [aria-selected=\"true\"]')", 5)
            schlecht = seite.js(KONTRAST)
            assert not schlecht, ("Telefon" if seite is t else "Rechner", pfad, schlecht)
    groesse(t, 360, 740)


HAKEN = r"""(() => [...document.querySelectorAll('td.mat-wahlspalte .mat-wahl-feld, th.mat-wahlspalte .mat-wahl-feld')].filter((e) => e.getClientRects().length).map((l) => {
  const i = l.querySelector('input'), b = i.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2, z = l.closest('tr').getBoundingClientRect();
  const daneben = [[0, 0], [-11, 0], [11, 0], [0, -11], [0, 11], [-11, -11], [11, 11], [-11, 11], [11, -11]].filter(([dx, dy]) => {
    const t = document.elementFromPoint(x + dx, y + dy); return !(t && (t === l || l.contains(t))); });
  return { kasten: [b.left, b.top + scrollY, b.width, b.height].map((v) => Math.round(v * 2) / 2), zeile: [z.top + scrollY, z.height].map((v) => Math.round(v * 2) / 2), daneben };
}))()"""
HAKEN_ALT = """.mat-wahl-feld::before { content: none !important; } .mat-wahl-feld, .mat-wahl-feld input { position: static !important; }"""


def haken_und_leiste(u, d, s, t):
    """Häkchen der Mehrfachauswahl mit der Maus: Ein Klick auf jede Stelle eines Quadrats von 22 px um das Kästchen trifft
    das Häkchen, Kästchen und Zeilen stehen wie ohne die Fläche, ein echter Mausklick 9 px neben das Kästchen wählt den
    Artikel; am Finger ist das Label 44 px hoch. Ordnerleiste: zwischen 1024 und 1199 px 260 px breit (Maus und Finger),
    bei 1280 px 280 px."""
    # Herkunft: test_plan_p4_material.py::haken und ::test_statisch (Häkchen); test_material_plan_p2.py::leiste (F3; die
    # langen Namen ohne „…“ misst ordnerleiste).
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/ordner/{d['fach']}", ".mat-wahl-art")
    jetzt = s.js(HAKEN)
    assert len(jetzt) >= 3 and all(not h["daneben"] for h in jetzt), jetzt
    s.js(f"(() => {{ const st = document.createElement('style'); st.id = 'haken-alt'; st.textContent = {json.dumps(HAKEN_ALT)}; document.head.append(st); return true; }})()")
    vorher = s.js(HAKEN)
    s.js("document.getElementById('haken-alt').remove(); true")
    assert [h["kasten"] for h in jetzt] == [h["kasten"] for h in vorher] and [h["zeile"] for h in jetzt] == [h["zeile"] for h in vorher], (jetzt, vorher)
    assert all(h["daneben"] for h in vorher), "ohne Fläche träfe schon die Mitte nicht daneben"
    p = s.js("(() => { const i = document.querySelector('.mat-wahl-art'); i.scrollIntoView({ block: 'center' }); const b = i.getBoundingClientRect(); return [b.left + b.width / 2 + 9, b.top + b.height / 2 + 9]; })()")
    for art in ("mouseMoved", "mousePressed", "mouseReleased"):
        s.b.rufen("Input.dispatchMouseEvent", type=art, x=p[0], y=p[1], button="left", clickCount=1)
    assert da(s, "document.querySelector('.mat-wahl-art').checked", 5), "Klick neben das Kästchen"
    s.js("document.querySelector('.mat-wahl-art').click(); true")
    als(u, t, "materialwart")
    groesse(t, 375, 812)
    laden(t, f"/materialablage/ordner/{d['fach']}", ".mat-wahl-art")
    g = t.js("[...document.querySelectorAll('.mat-wahl-feld')].filter((e) => e.getClientRects().length).map((e) => e.getBoundingClientRect().height)")
    assert g and all(h >= 44 for h in g), g
    for seite, breite, hoehe, soll in ((s, 1100, 800, 260), (t, 1024, 768, 260), (s, 1280, 900, 280)):
        groesse(seite, breite, hoehe)
        laden(seite, f"/materialablage/ordner/{d['fach']}", "#mat-side .mat-tree a")
        b = seite.js("document.querySelector('#mat-side').getBoundingClientRect().width")
        assert round(b) == soll and not waagerecht(seite), (breite, b)
    groesse(t, 360, 740)


# --- 15. Laden ohne Sprünge, Tippflächen, große Schrift ------------------------------------------------------------------------

# Layout-Instability-API ab dem ersten Byte: jede Verschiebung ohne Eingabe davor, mit den Knoten, die sich bewegten.
BEOBACHTER = """window.__ls = [];
new PerformanceObserver((l) => { for (const e of l.getEntries()) { if (e.hadRecentInput) continue;
  window.__ls.push({ t: e.startTime, v: e.value, q: (e.sources || []).map((s) => { const n = s.node;
    return (n && n.nodeType === 1 ? n.tagName.toLowerCase() + (n.id ? '#' + n.id : '') + (typeof n.className === 'string' && n.className ? '.' + n.className.trim().split(/\\s+/).join('.') : '') : '#text')
      + ' ' + Math.round(s.previousRect.y) + '→' + Math.round(s.currentRect.y); }) }); } }).observe({ type: 'layout-shift', buffered: true });"""
BEREIT = """(() => { const m = document.getElementById('mat-inhalt');
  if (m) return !m.querySelector('.mat-laedt') && !document.querySelector('#mat-side:not([hidden]) #mat-baumnav > p.help');
  const t = document.querySelector('#users tbody'); return Boolean(t && t.children.length); })()"""
CLS_GRENZE = 0.1


def cls_wert(eintraege):
    """Größtes Sitzungsfenster wie Web Vitals (Lücke < 1 s, Fenster ≤ 5 s)."""
    best = fenster = 0.0
    start = letzt = None
    for e in sorted(eintraege, key=lambda x: x["t"]):
        if start is None or e["t"] - letzt > 1000 or e["t"] - start > 5000:
            fenster, start = 0.0, e["t"]
        fenster += e["v"]
        letzt = e["t"]
        best = max(best, fenster)
    return best


def laden_messen(s, pfad):
    """Seite frisch laden (erst about:blank), warten, bis sie steht und 1 s lang nichts mehr rückt – CLS und Quellen."""
    s.b.oeffnen("about:blank", warten=0)
    s.b.oeffnen(s.u.basis + pfad, warten=0)
    assert s.warte(BEREIT, 20), (pfad, "lädt nicht fertig")
    n, ruhig, ende = -1, time.time(), time.time() + 15
    while time.time() < ende:
        k = s.js("window.__ls.length")
        if k != n:
            n, ruhig = k, time.time()
        elif time.time() - ruhig > 1.0:
            break
        s.b.warten(0.1)
    ls = s.js("window.__ls")
    return cls_wert(ls), sorted(ls, key=lambda e: -e["v"])[:3]


def laden_ohne_spruenge(u, d, s, t):
    """Keine Layoutsprünge beim Laden (CLS ≤ 0,1) auf Übersicht, Prüfungen, Bestand, Ordner, Katalog, Artikel und
    Prüfdurchgang – mit der Maus bei 1280 px (Leiste sichtbar) und am Telefon (390 × 844, vierfach gedrosselte CPU, 150 ms
    Netzlatenz); dazu die Leitstelle mit einer offenen Kontoanfrage (der Name escapt). Kein waagerechter Bildlauf."""
    # Herkunft: test_plan_p5b_material.py::cls_browser (B3, dort auch 1024 Touch – die Leiste steht dort wie bei 1280 Maus),
    # ::test_statisch (Leiste und „Wird geladen …“ im HTML, Übersicht und Prüfungen in einem Zug); test_plan_p5c_material.py::
    # cls (Übersicht, Durchgang).
    seiten = [("Übersicht", "/materialablage"), ("Prüfungen", "/materialablage/pruefungen"), ("Bestand", "/materialablage/bestand"),
              ("Ordner", f"/materialablage/ordner/{d['gid']}"), ("Katalog", "/materialablage/katalog"),
              ("Artikel", f"/materialablage/artikel/{d['journal']}"), ("Durchgang", f"/materialablage/durchgang/{d['dg_uebung']}")]
    werte = {}
    for seite, name, breite, hoehe, drossel, latenz in ((s, "1280 Maus", 1280, 900, 1, 0), (t, "390 Telefon", 390, 844, 4, 150)):
        als(u, seite, "materialwart")
        groesse(seite, breite, hoehe)
        kennung = seite.b.rufen("Page.addScriptToEvaluateOnNewDocument", source=BEOBACHTER)["identifier"]
        try:
            for _, pfad in seiten[:2]:                      # einmal vorab: Zwischenspeicher der Skripte und Schriften
                laden(seite, pfad, "#mat-inhalt")
                assert seite.warte(BEREIT, 20), (name, pfad)
            if latenz:
                seite.b.rufen("Network.emulateNetworkConditions", offline=False, latency=latenz, downloadThroughput=-1, uploadThroughput=-1)
            seite.b.rufen("Emulation.setCPUThrottlingRate", rate=drossel)
            for titel, pfad in seiten:
                wert, quellen = laden_messen(seite, pfad)
                werte[(name, titel)] = wert
                assert wert <= CLS_GRENZE, (name, titel, round(wert, 3), quellen)
                assert not waagerecht(seite), (name, titel)
            als(u, seite, "admin")
            wert, quellen = laden_messen(seite, "/leitstelle")
            werte[(name, "Leitstelle")] = wert
            assert wert <= CLS_GRENZE, (name, "Leitstelle", round(wert, 3), quellen)
            assert seite.js("document.querySelector('#pending .request strong').textContent") == "Platzhalter <b>Anfrage</b>"
        finally:
            seite.b.rufen("Emulation.setCPUThrottlingRate", rate=1)
            seite.b.rufen("Network.emulateNetworkConditions", offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1)
            seite.b.rufen("Page.removeScriptToEvaluateOnNewDocument", identifier=kennung)
    groesse(s, 1280, 900)
    groesse(t, 360, 740)
    print("  CLS " + ", ".join(f"{n} {ti} {w:.3f}" for (n, ti), w in sorted(werte.items())))


# Wirksame Trefferfläche eines Links am Finger: senkrecht von seiner Mitte aus, solange elementFromPoint ihn trifft.
FLAECHEN = r"""((sel) => [...document.querySelectorAll(sel)].filter((a) => a.getClientRects().length).map((a) => {
  a.scrollIntoView({ block: 'center' });
  const r = a.getBoundingClientRect(), x = r.left + Math.min(r.width / 2, 20), y = r.top + r.height / 2;
  const trifft = (py) => { const t = document.elementFromPoint(x, py); return Boolean(t && (t === a || a.contains(t))); };
  let o = 0, n = 0;
  while (o < 60 && trifft(y - o - 1)) o++;
  while (n < 60 && trifft(y + n + 1)) n++;
  return { text: a.textContent.trim().slice(0, 40), h: o + n + 1, w: Math.round(r.width), oben: Math.round(y - o + scrollY), unten: Math.round(y + n + scrollY),
           mitte: trifft(y) };
}))"""


def tippflaechen(u, d, t):
    """Frei stehende Links am Finger (390 Touch) 44 × 44 px als echte Fläche, ohne in die des Nachbarn zu reichen:
    Bestandsbaum, Stammdaten-Werte, Produkt im Artikelkopf, Herstellerdokumente, „Nr. …“ im Journal, „Gilt für“ am
    Prüfformular und auf beiden Fehlerseiten der Weg zurück."""
    # Herkunft: test_plan_p5b_material.py::tippflaechen (B7) und ::test_statisch (Regel für frei stehende Links, „Alle n
    # anzeigen →“, Fehlerseite).
    als(u, t, "materialwart")
    groesse(t, 390, 844)
    assert t.js("matchMedia('(pointer: coarse)').matches")
    for pfad, sel, mindestens in (
            ("/materialablage/bestand", "#mat-inhalt .mat-baum .mat-knoten-name > a", 3),
            (f"/materialablage/artikel/{d['journal']}", "#mat-inhalt :is(dl.mat-daten > dd, p.mat-produktzeile, ul.mat-doks > li, table.mat-diff td) > a:not(.btn)", 2),
            (f"/materialablage/katalog/formular/{d['formular']}", "#mat-inhalt dl.mat-daten > dd > a", 2),
            ("/materialablage/gibt-es-nicht", "main .fehler-weg > a", 1),
            ("/gibt-es-nicht", "main .fehler-weg > a", 1)):
        if "gibt-es-nicht" in pfad:
            t.oeffnen(pfad, warten=0.1)
            assert da(t, "document.querySelector('main .fehler-weg > a')", 10), pfad
        else:
            laden(t, pfad, "#mat-inhalt")
            assert t.warte(BEREIT, 20), pfad
        flaechen = t.js(f"({FLAECHEN})({json.dumps(sel)})")
        assert len(flaechen) >= mindestens, (pfad, flaechen)
        for f in flaechen:
            assert f["mitte"] and f["h"] >= 44 and f["w"] >= 44, (pfad, f)
        lagen = sorted((f["oben"], f["unten"], f["text"]) for f in flaechen)
        for a, b in zip(lagen, lagen[1:]):
            assert a[1] < b[0] or a[0] == b[0], (pfad, a, b)
        assert not waagerecht(t), pfad
    t.sammeln()
    t.fehler[:] = [f for f in t.fehler if "404" not in f]          # die beiden Fehlerseiten antworten mit 404
    groesse(t, 360, 740)


# Überlauf bei großer Schrift: die Seite und jedes Element, das über den Rand reicht (außer in Rahmen, die selbst rollen).
UEBERLAUF = r"""(() => { const W = document.documentElement.clientWidth, zu = [];
  const rollt = (el) => { for (let e = el.parentElement; e && e !== document.body; e = e.parentElement) { if (getComputedStyle(e).overflowX !== 'visible') return true; } return false; };
  for (const el of document.querySelectorAll('body *')) {
    // Zugeklappte Schublade (inert), der Inhalt zugeklappter Menüs (details ohne open) und Rahmen, die selbst rollen, zählen nicht.
    const klapp = el.closest('details:not([open])');
    if (!el.getClientRects().length || el.closest('[inert]') || (klapp && !el.closest('summary')) || rollt(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.right > W + 0.5 || r.left < -0.5) zu.push(`${el.tagName}.${typeof el.className === 'string' ? el.className : ''} ${Math.round(r.left)}..${Math.round(r.right)}`);
  }
  const r = (e) => { const b = e.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; };
  return { mehr: document.documentElement.scrollWidth - W, zu: zu.slice(0, 6), schrift: parseFloat(getComputedStyle(document.documentElement).fontSize),
           info: [...document.querySelectorAll('#mat-inhalt .info-knopf')].filter((e) => e.getClientRects().length).map(r),
           reiter: [...document.querySelectorAll('.mat-nav .mat-reiter > a')].map(r) }; })()"""


def grosse_schrift(u, d, t):
    """390 px mit 32 px Grundschrift (Text 200 %) und mit 16 px: auf Übersicht, Prüfungen, Bestand, Ordner, Katalog,
    Artikel und Prüfdurchgang kein seitlicher Überlauf (der app-weite Seitenfuß ausgeblendet); „i“ und Reiter bleiben am
    Finger 44 px."""
    # Herkunft: test_plan_p5c_material.py::text_200 (B11).
    seiten = ["/materialablage", "/materialablage/pruefungen", "/materialablage/bestand", f"/materialablage/ordner/{d['gid']}",
              "/materialablage/katalog", f"/materialablage/artikel/{d['ueber']}", f"/materialablage/durchgang/{d['dg_uebung']}"]
    als(u, t, "materialwart")
    groesse(t, 390, 844)
    try:
        for schrift in (32, 16):
            t.b.rufen("Page.setFontSizes", fontSizes={"standard": schrift, "fixed": schrift})
            for pfad in seiten:
                laden(t, pfad, "#mat-inhalt")
                assert da(t, "!document.querySelector('#mat-inhalt .mat-laedt')", 15), pfad
                t.js("(() => { const st = document.createElement('style'); st.textContent = '.seitenfuss { display: none !important; }'; document.head.append(st); return true; })()")
                m = t.js("new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(() => ok(" + UEBERLAUF + "))))")
                assert m["schrift"] >= schrift * 0.85, (pfad, m)
                assert m["mehr"] <= 0 and not m["zu"], (schrift, pfad, m)
                assert all(b >= 44 and h >= 44 for b, h in m["info"]) and all(h >= 44 for _, h in m["reiter"]), (schrift, pfad, m)
    finally:
        t.b.rufen("Page.setFontSizes", fontSizes={"standard": 16, "fixed": 13})
    groesse(t, 360, 740)


def leiste_ohne_leserecht_und_uebung(u):
    """Ordnerleiste vom Server (Plan Phase 5b, B3) für das Mitglied ohne Leserecht im Bestand: keine Leiste auf der
    Übersicht, im Katalog die Leiste „Kategorien“; in der Übung (Rechte des Teils: lesen) steht sie auf der Übersicht."""
    # Herkunft: test_plan_p5b_material.py::server (Mitglied, Übung); die übrigen Seiten prüft test_mat_oberflaeche.py::
    # test_leiste_und_ladeplatz_vom_server.
    import re
    from einfuehrung_browser import PASSWORT, mail

    def schale(html):
        m = re.search(r'<div class="mat-shell( mit-leiste)?" id="mat-shell">', html)
        a = re.search(r'<aside class="mat-side" id="mat-side" aria-label="([^"]+)"( hidden)?>', html)
        return bool(m.group(1)), not a.group(2), a.group(1)
    m = u._anmelden(mail("mitglied"), PASSWORT)
    assert schale(m.get("/materialablage").get_data(as_text=True)) == (False, False, "Ordner")
    assert schale(m.get("/materialablage/katalog").get_data(as_text=True)) == (True, True, "Kategorien")
    assert schale(m.get(u.adresse("material", "grund")).get_data(as_text=True)) == (True, True, "Ordner")


# --- 16. Kleinigkeiten am Rechner und am Finger, Leerzustand der Prüfdurchgänge ---------------------------------------------

def farben_und_kopfleiste(u, d, s, t):
    """Farben über Tokens: Links Anthrazit (auch im Hinweis), Hilfetexte auf hellen Flächen (Callout, Mangelzeile) Anthrazit
    statt Grau, --rot-auf-flaeche ist --rot-dunkel, der
    gewählte Filter-Umschalter in der Auswahlschrift, die Zähler „gesperrt“ im Bestand hell mit Kante, Markierung der
    Vorschläge. Kopfleiste: der Name so kräftig wie die Leiste, in Weiß; am Finger jeder kurze Punkt 44 px breit."""
    # Herkunft: test_material_l5.py::test_geraete_nachbesserung (Kontrast-Token, Links, Auswahlschrift, .nav .user,
    # .nav > a 44 px); test_material_nach_merge.py::test_oberflaeche_statisch (Text auf hellen Flächen, Links Anthrazit);
    # test_material_vor_merge.py::test_oberflaeche_statisch (.mat-zahl.s-gesperrt); test_plan_p4_material.py::test_statisch
    # (A9 Vorschläge, Inventarnummer Anthrazit).
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/ordner/{d['fach']}", "#mat-artikel-titel")
    tok = lambda name, eig="color": s.js(f"{TOKEN_JS}({json.dumps(name)}, {json.dumps(eig)})")  # noqa: E731
    anthrazit = tok("--anthrazit")
    assert tok("--rot-auf-flaeche") == tok("--rot-dunkel")
    # Probe im Inhalt: ein schlichter Link, ein Link im Hinweis, Hilfetext auf weißem Grund und auf den hellen Flächen.
    f = s.js("""(() => { const c = (e) => getComputedStyle(e).color, k = document.createElement('div');
      k.innerHTML = '<p><a href="#">Platzhalter</a> <span class="help">Platzhalter</span></p><p class="notice"><a href="#">Platzhalter</a></p>'
        + '<div class="callout"><span class="help">Platzhalter</span> <small>Platzhalter</small></div><div class="mat-mangelzeile"><span class="muted">Platzhalter</span></div>';
      document.querySelector('#mat-inhalt').append(k);
      const w = { link: c(k.querySelector('p > a')), hinweis: c(k.querySelector('.notice a')), hilfe: c(k.querySelector('p > .help')),
                  flaeche: [...k.querySelectorAll('.callout > *, .mat-mangelzeile > *')].map(c) };
      k.remove(); const name = document.querySelector('.nav .user');
      w.name = name ? [c(name), getComputedStyle(name).fontWeight, getComputedStyle(name.parentElement).fontWeight] : null; return w; })()""")
    assert f["link"] == f["hinweis"] == anthrazit and f["flaeche"] == [anthrazit] * 3 and f["hilfe"] != anthrazit, (f, anthrazit)
    assert f["name"] and f["name"][0] == tok("--weiss") and f["name"][1] == f["name"][2], f
    laden(s, "/materialablage/pruefungen", "#pr-filter [aria-pressed=\"true\"]")
    w = s.js("""(() => { const b = document.querySelector('#pr-filter [aria-pressed="true"]'), p = document.createElement('span');
      p.style.color = 'var(--auswahl-schrift, var(--schwarz))'; b.append(p); const soll = getComputedStyle(p).color; p.remove(); return [getComputedStyle(b).color, soll]; })()""")
    assert w[0] == w[1], w
    laden(s, "/materialablage/bestand", "#mat-inhalt .mat-baum .mat-zahl.s-gesperrt")
    # Systemordner tragen das Schloss als eigenes Zeichen (nicht vorgelesen), nicht im Namen.
    sch = s.js("[...document.querySelectorAll('#mat-inhalt .mat-schloss')].map((e) => [e.textContent, e.getAttribute('aria-hidden'), (() => { const k = e.parentElement.cloneNode(true); k.querySelector('.mat-schloss').remove(); return k.textContent.includes('🔒'); })()])")
    assert sch and all(x == ["", "true", False] for x in sch), sch   # das Zeichen „schloss“ (DS-04) statt „🔒“
    z = s.js("(() => { const c = getComputedStyle(document.querySelector('#mat-inhalt .mat-baum .mat-zahl.s-gesperrt')); return [c.backgroundColor, c.color]; })()")
    assert z == [tok("--status-gesperrt-fl", "backgroundColor"), tok("--status-gesperrt-text")], z
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    laden(t, "/materialablage")
    n = t.js("[...document.querySelectorAll('.nav > a, .nav > button')].filter((e) => e.getClientRects().length).map((e) => [e.textContent.trim(), Math.round(e.getBoundingClientRect().width)])")
    assert n and all(b >= 44 for _, b in n), n


def am_finger(u, d, t):
    """Am Finger (360 Touch): Felder im Inhalt und im Dialog 44 px; Journal als Karten (Spaltenname vor dem Wert, leeres
    „vorher“ weg, Umbruch im Wort); Prüfsumme als 44-px-Fläche; Meine PSA mit 44-px-Links und „Deine Meldungen“; „Echtheit
    prüfen“ und die Knöpfe des Unterschriftsfelds 44 px – „Übernehmen“ ist ausgegraut, bis unterschrieben ist, und sagt
    warum; die Notiz in „Freigabe vergeben“ 44 px; Verlassen der Seite (pagehide) schließt die Schublade."""
    # Herkunft: test_material_l5.py::test_geraete_nachbesserung_zwei (Felder 44 px, .mat-summe); test_material_nach_merge.py::
    # test_oberflaeche_statisch (7 Journal als Karten, 14 Meine PSA am Finger); test_material_vor_merge.py::
    # test_oberflaeche_statisch (B3: .mat-pruefen-form, .us-aktionen, .mf-notiz); test_material_vor_merge_3.py::
    # test_materialablage_statisch (B-2 „Deine Meldungen“, V3 Schublade zu beim Verlassen); test_material_uiux_u2.py::
    # test_b1_ausgegraute_hauptknoepfe (unterschrift.js).
    from einfuehrung_browser import PASSWORT, mail
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    laden(t, f"/materialablage/artikel/{d['journal']}", ".mat-diff")
    j = t.js("""(() => { const c = (e, p) => getComputedStyle(e, p), tab = document.querySelector('.mat-diff'), td = tab.querySelector('td[data-l]');
      const leer = tab.querySelector('td.mat-j-vorher.leer');
      return [c(tab).display, c(tab.querySelector('thead') || tab).display, c(td).display, c(td, '::before').content, leer ? c(leer).display : 'none', c(td).overflowWrap]; })()""")
    assert j[0] == "block" and j[1] == "none" and j[2] == "block" and j[3].endswith(': "') and j[4] == "none" and j[5] == "break-word", j
    tippe(t, "#mat-inhalt [data-act='bearbeiten']")
    assert da(t, "document.querySelector('dialog[open] input:not([type=checkbox]):not([type=radio]):not([type=hidden])')", 5)
    h = t.js("""[...document.querySelectorAll('dialog[open] :is(input:not([type=checkbox]):not([type=radio]):not([type=hidden]):not([type=file]), select, textarea)')]
      .filter((e) => e.getClientRects().length).map((e) => [e.id || e.name, Math.round(e.getBoundingClientRect().height)])""")
    assert h and all(x >= 44 for _, x in h), h
    alle_zu(t)
    laden(t, f"/materialablage/pruefung/{d['fertig_pruefung']}", ".mat-summe")
    m = t.js("(() => { const e = document.querySelector('#mat-inhalt .mat-summe'); return [getComputedStyle(e).display, Math.round(e.getBoundingClientRect().height)]; })()")
    assert m[0] == "inline-flex" and m[1] >= 44, m
    laden(t, f"/materialablage/ordner/{d['fach']}")
    tippe(t, "#mat-side-auf")
    assert da(t, "document.querySelector('#mat-side').classList.contains('open')", 5)
    t.js("window.dispatchEvent(new PageTransitionEvent('pagehide', { persisted: true })); true")
    assert da(t, "!document.querySelector('#mat-side').classList.contains('open')", 5)
    laden(t, "/materialablage/pruefen", ".mat-pruefen-form .btn")
    b = t.js("[...document.querySelectorAll('.mat-pruefen-form .btn')].filter((e) => e.getClientRects().length).map((e) => Math.round(e.getBoundingClientRect().height))")
    assert b and all(x >= 44 for x in b), b
    laden(t, f"/materialablage/ordner/{d['gid']}?freigaben", "dialog[open] .mf-notiz > summary", zu=False)
    n = t.js("(() => { const s = document.querySelector('dialog[open] .mf-notiz > summary'), c = getComputedStyle(s); return [c.paddingTop, c.paddingBottom, c.cursor]; })()")
    assert n[:2] == ["11px", "11px"], n
    alle_zu(t)
    als(u, t, "pruefer")
    t.oeffnen("/profil", warten=0.1)
    assert da(t, "!document.getElementById('us-zeichnen').disabled", 15)
    tippe(t, "#us-zeichnen")
    assert da(t, "document.querySelector('dialog[open] canvas')", 5)
    p = t.js("""(() => { const ok = document.querySelector('dialog[open] [data-us="ok"]'), g = document.getElementById(ok.getAttribute('aria-describedby'));
      return [ok.getAttribute('aria-disabled'), ok.hasAttribute('disabled'), g && g.textContent,
              [...document.querySelectorAll('dialog[open] .us-aktionen .btn')].filter((e) => e.getClientRects().length).map((e) => Math.round(e.getBoundingClientRect().height))]; })()""")
    assert p[:3] == ["true", False, "Unterschreibe zuerst im Feld."] and p[3] and all(x >= 44 for x in p[3]), p
    t.js("document.querySelector('dialog[open] [data-us=\"ok\"]').click(); true")
    assert t.js("Boolean(document.querySelector('dialog[open] canvas'))")              # nicht übernommen, der Dialog bleibt
    tippe(t, 'dialog[open] [data-us="ab"]')
    assert da(t, "!document.querySelector('dialog[open]')", 5)
    # Eine eigene Meldung des Mitglieds (Artikel mit 80 Zeichen langer Seriennummer), damit „Deine Meldungen“ erscheint;
    # sperrt den Artikel – darum erst hier, nach den Abschnitten, die zählen.
    r = mangel_melden(u._anmelden(mail("mitglied"), PASSWORT), d["nummern"][LANG_80])
    assert r.status_code == 201, r.get_json()
    als(u, t, "mitglied")
    laden(t, "/materialablage/meine-psa", "#mat-inhalt .mat-psa-meldungen")
    k = t.js("""[...document.querySelectorAll('.mat-psa-doks .mat-doks > li > a, .mat-psa-titel h2 > a, .mat-psa-knoepfe > a, .mat-psa-meldungen > summary')]
      .filter((e) => e.getClientRects().length).map((e) => [e.className || e.tagName, getComputedStyle(e).display, Math.round(e.getBoundingClientRect().height)])""")
    assert k and all(h >= 44 for _, _, h in k) and all(art in ("inline-flex", "block", "list-item") for _, art, _ in k), k
    assert any(x[0] == "SUMMARY" for x in k), ("„Deine Meldungen“ fehlt", k)
    assert t.js("getComputedStyle(document.querySelector('.mat-psa-meldungen .mat-mangel-liste p')).overflowWrap") == "anywhere"


def pruefen_und_formular(u, d, s, t):
    """Prüfung (Prüfer, 1280 Maus): Inventarnummer in der Überschrift ohne Umbruch, die Ergebnisknöpfe brechen um, eine
    Abweichung trägt die Farbe „gesperrt“ als Rand und Schrift statt einer Fläche, das ausgegraute „Festschreiben“ bleibt
    beim Überfahren blass. Prüfformular-Editor: Titel „… v1“ im Reiter, aktiv mit grauem „Neue Version“ und „Deaktivieren“
    im Menü. „Artikel anlegen“ mit „Anlegen und nächsten Artikel“; „Gliederung anlegen“ im Bestand, „Unterordner anlegen“
    im Ordner; Katalogimport beginnt mit dem Probelauf. Am Telefon bekommen fünf Reiter eine eigene Zeile (.enger)."""
    # Herkunft: test_material_uiux_u2.py::test_b1_ausgegraute_hauptknoepfe (Überfahren), ::test_b2_abschlussleiste
    # (.mat-wahl3 abw), ::test_b6_knoepfe (formularKnoepfe), ::test_b13_kleinigkeiten (Anlegen und nächsten, Formulartitel,
    # Probelauf); test_material_l5.py::test_geraete_nachbesserung_zwei (B2 Ergebnisknöpfe umbrechend);
    # test_material_nach_merge.py::test_oberflaeche_statisch (h1 der Prüfung, „Gliederung/Unterordner anlegen“);
    # test_material_vor_merge_3.py::test_materialablage_statisch (V4 .mat-nav.enger).
    als(u, s, "pruefer")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/pruefung/{d['pruefung']}", "#pr-abschluss")
    p = s.js("""(() => { const h = document.querySelector('#mat-inhalt h1'), i = h.querySelector('.mat-inv'); return [h.firstChild.textContent.trim(), i && getComputedStyle(i).whiteSpace,
      getComputedStyle(document.querySelector('.mat-ergebnis')).flexWrap]; })()""")
    assert p == ["Eingangsprüfung", "nowrap", "wrap"], p
    gesperrt = s.js(f"{TOKEN_JS}('--status-gesperrt-text')")
    s.js("(() => { const b = document.querySelector('#mat-inhalt .mat-wahl3 button.abw'); b.click(); return true; })()")
    assert da(s, "document.querySelector('#mat-inhalt .mat-wahl3 button.abw').getAttribute('aria-checked') === 'true'", 5)
    a = s.js("""(() => { const c = getComputedStyle(document.querySelector('#mat-inhalt .mat-wahl3 button.abw')); return [c.color, c.boxShadow, c.backgroundColor]; })()""")
    assert a[0] == gesperrt and gesperrt in a[1] and a[2] != gesperrt, (a, gesperrt)
    s.js("(() => { const b = document.querySelector('#mat-inhalt .mat-wahl3 button:not(.abw)'); b.click(); return true; })()")
    s.js("window.scrollTo(0, document.documentElement.scrollHeight); true")      # die Abschlussleiste an ihrem Platz am Ende
    k = s.js("""new Promise((ok) => requestAnimationFrame(() => { const k = document.getElementById('pr-ok'), r = k.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
      const e = document.elementFromPoint(x, y); ok([x, y, k.getAttribute('aria-disabled'), Boolean(e && (e === k || k.contains(e))), innerHeight]); }))""")
    assert k[2] == "true" and k[3], k                                   # Festschreiben ist ausgegraut (Punkte offen) und frei
    if k[2] == "true":
        s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=k[0], y=k[1])
        assert da(s, "document.getElementById('pr-ok').matches(':hover')", 5), k
        assert s.js("getComputedStyle(document.getElementById('pr-ok')).opacity") == "0.55"
        s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=1, y=1)
    # Passen die fünf Reiter der Material-Verwaltung nicht neben „☰“ und Lupe (375 px), bekommen sie eine eigene Zeile:
    # Lupe vor den Reitern, die Suche dahinter.
    als(u, t, "matverwaltung")
    groesse(t, 375, 812)
    laden(t, "/materialablage/pruefungen", "#pr-liste table")
    e = t.js("""(() => { const n = document.querySelector('.mat-nav'), o = (sel) => (n.querySelector(sel) ? getComputedStyle(n.querySelector(sel)).order : null), r = n.querySelector('.mat-reiter').getBoundingClientRect();
      return [n.classList.contains('enger'), o('.mat-lupe'), o('.mat-reiter'), o('.mat-suche'), Math.round(r.width) >= Math.round(n.clientWidth) - 32]; })()""")
    assert e[:3] == [True, "2", "3"] and e[3] in ("4", None) and e[4], e          # die Suche steht am Telefon in der Suchzeile
    groesse(t, 344, 740)                                                # unter 350 px rücken die Reiter enger
    assert da(t, "getComputedStyle(document.querySelector('.mat-nav.enger .mat-reiter > a')).paddingLeft === '4px'", 5)
    groesse(t, 360, 740)
    groesse(t, 360, 740)
    # „Berichtigen“ der eigenen festgeschriebenen Prüfung: grau im Kopf; geht es gerade nicht (offene Mangelmeldung), ist er
    # ausgegraut, und der Grund steht als Satz darüber.
    from app.material.services.mangel import NUR_NEUE_PRUEFUNG
    from einfuehrung_browser import PASSWORT, mail
    BER = """(() => { const b = document.querySelector('#mat-inhalt .page-head [data-act="berichtigen"]'), g = document.getElementById('pr-ber-grund');
      return [b.className, b.getAttribute('aria-disabled'), b.disabled, g && g.textContent,
              Boolean(g && (g.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING))]; })()"""
    laden(s, f"/materialablage/pruefung/{d['fertig_pruefung']}", '#mat-inhalt .page-head [data-act="berichtigen"]')
    assert s.js(BER) == ["btn secondary small", None, False, None, False], s.js(BER)
    w, p = u._anmelden(mail("materialwart"), PASSWORT), u._anmelden(mail("pruefer"), PASSWORT)
    r = mangel_melden(w, d["fertig"], text="Platzhalter: Mangel nach der Prüfung")
    assert r.status_code == 201, r.get_json()
    laden(s, f"/materialablage/pruefung/{d['fertig_pruefung']}", '#mat-inhalt .page-head [data-act="berichtigen"]')
    assert s.js(BER) == ["btn secondary small", "true", False, NUR_NEUE_PRUEFUNG, True], s.js(BER)
    # Die Aussonderung (nach „aussondern empfohlen“) trägt ihr Ergebnis schon im Titel – keine zweite Ergebnismarke.
    from mat_welt import pruefung_festschreiben, unterschrift_hinterlegen
    unterschrift_hinterlegen(u.app, u.ids["materialwart"])              # das Aussonderungsprotokoll braucht sie
    iid = neuer_artikel(w, d["gurt"], d["fach"], serial_no="PLATZH-SN-AUS", manufactured_on="2025-01")["id"]
    pruefung_festschreiben(p, iid, ergebnis="aussondern_empfohlen", grund="Platzhalter verformt")
    r = w.post(f"{API}/artikel/{iid}/aussondern", json={"grund": "irreparabel"})
    assert r.status_code == 200, r.get_json()
    aus = [x for x in w.get(f"{API}/artikel/{iid}").json["artikel"]["pruefungen"] if x["art"] == "aussonderung"][0]
    laden(s, f"/materialablage/pruefung/{aus['id']}", "#mat-inhalt h1")
    h = s.js("[document.querySelector('#mat-inhalt h1').textContent.replace(/\\s+/g, ' ').trim(), document.querySelectorAll('#mat-inhalt h1 .mat-ergebnis-marke').length]")
    assert h[0].startswith("Aussonderung ") and h[1] == 0, h
    als(u, s, "matverwaltung")
    laden(s, f"/materialablage/katalog/formular/{d['formular']}", "select.fp-art")
    assert da(s, "document.title.startsWith('Platzhalter-Formular Varianten Version 1 – ') && document.title.endsWith('Materialablage – strömis.de')", 5), s.js("document.title")
    f = s.js("""(() => { const k = [...document.querySelectorAll('#mat-inhalt .page-head button[data-act]')].filter((b) => !b.closest('details')).map((b) => [b.dataset.act, b.className]);
      const m = [...document.querySelectorAll('#mat-inhalt .page-head details.mat-menue [role=menuitem]')].map((e) => e.dataset.act);
      return { k, m }; })()""")
    assert ["neue-version", "btn secondary small"] in f["k"] and "deaktivieren" in f["m"] and "kopie" in f["m"], f
    laden(s, f"/materialablage/artikel/neu?ordner={d['fach']}", "#an-q")
    assert s.js("[...document.querySelectorAll('#mat-inhalt button')].some((b) => b.textContent.trim() === 'Anlegen und nächsten Artikel')")
    laden(s, "/materialablage/bestand", "#mat-inhalt .mat-baum")
    assert s.js("document.querySelector('#mat-inhalt').textContent.includes('Gliederung anlegen')")
    laden(s, f"/materialablage/ordner/{d['gid']}", "#mat-artikel-titel")
    assert s.js("[...document.querySelectorAll('#mat-inhalt .page-head *')].some((e) => e.textContent.replace(/\\s+/g, ' ').trim() === '+ Unterordner anlegen' || e.textContent.trim() === 'Unterordner anlegen')")
    laden(s, "/materialablage/katalog", "#kat-liste table")
    s.js("document.querySelector('[data-act=\"kat-import\"]').click(); true")
    assert da(s, "document.querySelector('dialog[open] h2') && document.querySelector('dialog[open] h2').textContent === 'Katalog importieren'", 5)
    assert s.js("document.querySelector('dialog[open] p').textContent.trim()").startswith("Erst ein Probelauf (speichert nichts)")
    alle_zu(s)


def seitentitel(u, d, s):
    """Der Reitertitel nennt, was die Seite zeigt, vorn: Artikel mit Inventarnummer, Produkt mit Hersteller und Variante,
    „Prüfformulare – Katalog“, Kategorie mit „Katalog“, Prüfdurchgang mit seinem Titel, „Änderungsanträge“, angesehene
    Prüfung mit Art und Nummer, neue Prüfung, Jahresbericht mit Ordner und Jahr (dort „Bericht (PDF)“), „Deine
    Produktmeldungen“ des Materialwarts (mit „+ Artikel anlegen“; die Material-Verwaltung sieht „Produktmeldungen“)."""
    # Herkunft: test_material_vor_merge_3.py::test_materialablage_statisch (V2 seitenTitel je Ansicht);
    # test_material_uiux_u2.py::test_b13_kleinigkeiten („Bericht (PDF)“, „Artikel anlegen“ bei den eigenen Meldungen).
    import datetime
    from einfuehrung_browser import PASSWORT, mail
    c = u._anmelden(mail("matverwaltung"), PASSWORT)
    inv = lambda iid: c.get(f"{API}/artikel/{iid}").json["artikel"]["inventory_no"]  # noqa: E731
    jahr = datetime.date.today().year
    als(u, s, "matverwaltung")
    groesse(s, 1280, 900)
    for pfad, titel in ((f"/materialablage/artikel/{d['journal']}", inv(d["journal"])),
                        (f"/materialablage/katalog/produkt/{d['PV-1']}", "Testwerk Platzhalter-Variantenkarabiner Platzhalter-Variante"),
                        ("/materialablage/katalog/formulare", "Prüfformulare – Katalog"),
                        (f"/materialablage/katalog?kategorie={d['karabiner']}", "Karabiner – Katalog"),
                        (f"/materialablage/durchgang/{d['dg_uebung']}", "Platzhalter-Durchgang Übung"),
                        ("/materialablage/bestand/antraege", "Änderungsanträge"),
                        (f"/materialablage/pruefung/{d['pruefung']}", f"Eingangsprüfung {inv(d['pruef'])}"),
                        (f"/materialablage/artikel/{d['pruef']}/pruefung/neu", f"Prüfung {inv(d['pruef'])}"),
                        (f"/materialablage/ordner/{d['gid']}/bericht", f"Jahresbericht Übung Gliederung {jahr}")):
        laden(s, pfad, "#mat-inhalt")
        assert da(s, f"document.title === {json.dumps(titel + ' – Materialablage – strömis.de')}", 10), (pfad, s.js("document.title"))
    assert "Bericht (PDF)" in s.js("[...document.querySelectorAll('#mat-inhalt a')].map((a) => a.textContent)")
    # Produktmeldungen: Die Material-Verwaltung sieht alle; der Materialwart „Deine Produktmeldungen“ mit „+ Artikel
    # anlegen“ daneben (dort fiel ihm das fehlende Produkt auf).
    MELD = "[document.querySelector('#mat-inhalt h1').firstChild.textContent.trim(), [...document.querySelectorAll('#mat-inhalt .page-head a.btn[href=\"/materialablage/artikel/neu\"]')].map((a) => a.textContent)]"
    laden(s, "/materialablage/katalog/meldungen", "#mat-inhalt .page-head .btn-row")
    assert s.js(MELD) == ["Produktmeldungen", []], s.js(MELD)
    als(u, s, "materialwart")
    laden(s, "/materialablage/katalog/meldungen", "#mat-inhalt .page-head .btn-row")
    assert s.js(MELD) == ["Deine Produktmeldungen", ["+ Artikel anlegen"]], s.js(MELD)
    assert da(s, "document.title === 'Deine Produktmeldungen – Materialablage – strömis.de'", 5), s.js("document.title")


LEER = """(() => { const b = document.querySelector('#pr-runden [data-act="runde"]'), l = document.querySelector('#pr-runden .leerzustand');
  return { leer: l && l.textContent, knopf: b && { klasse: b.className, text: b.textContent, h: b.getBoundingClientRect().height, sicht: b.getClientRects().length > 0 },
           rot: document.querySelectorAll('#mat-inhalt .btn:not(.secondary):not(.danger)').length }; })()"""


def leerzustand(u, d, s, t):
    """Ohne laufenden Prüfdurchgang steht auf „Prüfungen“ „Gerade läuft kein Prüfdurchgang.“ – mit „+ Prüfdurchgang
    anlegen“ (grau, kein zweiter roter Knopf, am Finger 44 px; derselbe Dialog wie im Menü) nur für, wer einen Durchgang
    anlegen darf; das Mitglied sieht nur den Satz. Bricht den Durchgang der Welt ab – darum als letzter Schritt."""
    # Herkunft: test_material_plan_p2.py::leerzustand und ::test_statisch (F7).
    from einfuehrung_browser import PASSWORT, mail
    w = u._anmelden(mail("materialwart"), PASSWORT)
    r = w.post(f"{API}/durchgaenge/{d['dg_uebung']}/abbrechen", json={"grund": "Platzhalter"})
    assert r.status_code == 200, r.get_json()
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, "/materialablage/pruefungen", "#pr-teile:not([hidden]) #pr-runden .leerzustand")   # erst, wenn alle Teile stehen (sonst unter Last verborgen)
    m = s.js(LEER)
    assert m["leer"] == "Gerade läuft kein Prüfdurchgang." and m["rot"] == 0, m
    assert m["knopf"] == {"klasse": "btn secondary", "text": "+ Prüfdurchgang anlegen", "h": m["knopf"]["h"], "sicht": True}, m
    tippe(s, '#pr-runden [data-act="runde"]')
    assert da(s, "document.querySelector('dialog[open] h2') && document.querySelector('dialog[open] h2').textContent === 'Prüfdurchgang anlegen'"), s.js(LEER)
    alle_zu(s)
    als(u, t, "materialwart")
    laden(t, "/materialablage/pruefungen", "#pr-teile:not([hidden]) #pr-runden .leerzustand")
    m = t.js(LEER)
    assert m["knopf"] and m["knopf"]["sicht"] and m["knopf"]["h"] >= 44, m
    als(u, s, "mitglied")
    laden(s, "/materialablage/pruefungen", "#pr-teile:not([hidden]) #pr-runden .leerzustand")
    m = s.js(LEER)
    assert m["leer"] == "Gerade läuft kein Prüfdurchgang." and m["knopf"] is None, m


# --- 17. Bausteine der Plattform in der Materialablage ----------------------------------------------------------------------
# Seit Teil C1 des Umbaus „oberflaeche“ (Dezember 2026): der Materialteil der plattformweiten Prüfungen
# (test_module_letzte_offene, test_module_info_i, test_module_uiux_verhalten, test_module_uiux_u1b, test_geraetetest_teil1,
# test_geraetetest_quer, test_audit0712_rest), dort als Quelltext von material.js/.css – hier am Bildschirm. Welche
# Bausteine die Materialablage überall benutzt (Dialogverlauf, Menüs, Leerzustand, Tokens), steht als Regel in
# test_regeln_quelltext.py.

BILDER_JS = """[...document.querySelectorAll('#mat-inhalt img')].filter((i) => i.getClientRects().length).map((i) => {
  const r = i.getBoundingClientRect(); return [i.className, i.getAttribute('width'), i.getAttribute('height'), Math.round(r.width), Math.round(r.height)]; })"""
# Ein Abschnittskopf: Überschrift, die Aktion daneben in derselben Zeile rechts davon, die Linie darunter.
KOPF_JS = """((anfang) => { const k = [...document.querySelectorAll('#mat-inhalt .abschnittskopf')].find((x) => x.querySelector('h2')
    && x.querySelector('h2').firstChild.textContent.trim().startsWith(anfang)); if (!k) return null;
  const h = k.querySelector('h2'), a = k.querySelector(':scope > :not(h2)'), c = getComputedStyle(k), rh = h.getBoundingClientRect();
  const ra = a && a.getBoundingClientRect();
  return { h2: h.firstChild.textContent.trim(), aktion: a && (a.matches('a, button') ? a : a.querySelector('button, a') || a).textContent.trim(),
           linie: [c.borderBottomWidth, c.borderBottomStyle],
           zeile: a ? Math.abs((rh.top + rh.bottom) / 2 - (ra.top + ra.bottom) / 2) < 14 && ra.left >= rh.right - 0.5 : null,
           info: Boolean(h.querySelector('.info-knopf')) }; })"""


def bilder_pruefen(s, wo):
    """Jedes sichtbare Bild im Inhalt trägt width und height (kein Sprung beim Laden)."""
    b = s.js(BILDER_JS)
    assert all(w and h for _, w, h, _, _ in b), (wo, b)
    return b


def bilder_und_abschnittskoepfe(u, d, s):
    """Am Rechner (1280, Maus) als Material-Verwaltung: Produktseite mit Produktbild in seinen Maßen (180 × 180 wie im
    HTML), „Prüfformular“ nur mit „i“ (ohne Aktion), „Herstellerdokumente“ mit „+ Dokument“ als Aktion im Kopf; die
    Rückfrage „Rückruf anlegen“ nennt das Produkt und sagt, wo der Hinweis steht – Zurück schließt sie. Die Seite einer
    benutzten Formularversion sagt, dass sie unverändert bleibt, „Gilt für“ trägt „Zuweisen“ im Kopf. Die angesehene
    Prüfung: „Protokoll (PDF)“ neben „Protokoll“, die Kennung darunter. Der Jahresbericht: „Prüfer nennen“ mit „i“, der
    Datenschutz als eine sichtbare Zeile."""
    # Herkunft: test_audit0712_rest.py::test_bilder_statisch (A3, Materialteil); test_module_letzte_offene.py::
    # test_abschnittsaktion_in_der_kopfzeile, ::test_datenschutz_eine_zeile (Jahresbericht); test_module_info_i.py::
    # test_sichtbar_geblieben (Datenschutz, benutzte Version, Rückruf); test_module_uiux_u1b.py::test_d5_abschnittskopf.
    from mat_welt import geltend
    als(u, s, "matverwaltung")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/katalog/produkt/{d['hms']}", "#mat-inhalt img.mat-produktbild")
    assert da(s, "document.querySelector('#mat-inhalt img.mat-produktbild').complete", 10)
    b = bilder_pruefen(s, "Produkt")
    assert ["mat-produktbild", "180", "180", 180, 180] in b, b
    assert s.js(f"{KOPF_JS}('Prüfformular')") is None                     # nur Anzeige – kein Kopf mit Aktion
    assert s.js("""(() => { const h = [...document.querySelectorAll('#mat-inhalt h2')].find((x) => x.firstChild.textContent.trim() === 'Prüfformular');
      return Boolean(h && h.querySelector('.info-knopf')); })()""")
    k = s.js(f"{KOPF_JS}('Herstellerdokumente')")
    assert k and k["zeile"] and k["linie"] == ["1px", "solid"] and k["info"], k
    assert s.js("Boolean(document.querySelector('#mat-inhalt .abschnittskopf [data-act=\"dok-neu\"]'))")
    tippe(s, "main details.mat-menue > summary")
    tippe(s, 'main [data-act="rr-neu"]')
    assert da(s, "document.querySelector('dialog[open] #rr-titel')", 10), "Dialog „Rückruf anlegen“"
    satz = s.js("document.querySelector('dialog[open] p.help').textContent")
    assert satz.startswith("Für „Testwerk HMS Beta“. Der Hinweis steht danach am Produkt, an jedem betroffenen Artikel und auf der Übersicht."), satz
    s.js("history.back(); true")                                                # Zurück schließt die Rückfrage, die Seite bleibt
    assert da(s, "!document.querySelector('dialog[open]')", 5) and s.js("location.pathname") == f"/materialablage/katalog/produkt/{d['hms']}"
    fid = geltend(u.adm, d["hms"])["id"]
    laden(s, f"/materialablage/katalog/formular/{fid}", "#mat-inhalt h2.mat-fp-punkte")
    assert "Diese Version wurde schon für Prüfungen benutzt und bleibt unverändert – Änderungen gehen über eine neue Version." in s.js(
        "document.querySelector('#mat-inhalt').textContent.replace(/\\s+/g, ' ')")
    k = s.js(f"{KOPF_JS}('Gilt für')")
    assert k and k["zeile"] and k["info"] and k["aktion"], k
    laden(s, f"/materialablage/pruefung/{d['fertig_pruefung']}", "#mat-inhalt .mat-protokoll")
    k = s.js(f"{KOPF_JS}('Protokoll')")
    assert k and (k["h2"], k["aktion"], k["linie"], k["zeile"], k["info"]) == ("Protokoll", "Protokoll (PDF)", ["1px", "solid"], True, False), k
    assert s.js("""(() => { const k = document.querySelector('.mat-protokoll .abschnittskopf'), id = document.querySelector('.mat-protokoll .mat-protokoll-kopf .mat-protokoll-id');
      return Boolean(id) && id.getBoundingClientRect().top >= k.getBoundingClientRect().bottom && id.textContent.trim().length > 0; })()""")
    laden(s, f"/materialablage/ordner/{d['fach']}", "#mat-artikel-titel")
    bilder_pruefen(s, "Ordner")
    als(u, s, "materialwart")
    laden(s, f"/materialablage/ordner/{d['gid']}/bericht", "#mat-inhalt .mat-bericht-wahl")
    w = s.js("""(() => { const l = document.querySelector('label[for="be-pruefer-nennen"]'), k = l.querySelector('.info-knopf'), h = l.parentElement.querySelector('.help');
      const zeile = parseFloat(getComputedStyle(h).lineHeight);
      return [k && k.getAttribute('aria-label'), k && document.getElementById(k.getAttribute('aria-controls')).textContent, h.textContent,
              h.getClientRects().length > 0 && h.getBoundingClientRect().height < zeile * 1.5, document.body.textContent.includes('weder die Seite noch PDF oder CSV')]; })()""")
    assert w == ["Info zu Prüfer nennen", "Mit Haken nennen die Seite, das PDF und die CSV die Prüfer mit Urkundennummer und wer ausgesondert hat.",
                 "Ohne Haken nennt keine Ausgabe einen Prüfer.", True, False], w


FLAECHEN_JS = """(() => { const k = document.createElement('div');
  k.innerHTML = '<div class="mat-importhinweis bad"><p class="help">Platzhalter</p><span class="muted">Platzhalter</span></div>'
    + '<fieldset class="mat-fs-maengel"><legend>Platzhalter</legend><p class="help">Platzhalter</p><small>Platzhalter</small></fieldset>';
  document.querySelector('#mat-inhalt').append(k);
  const f = [...k.querySelectorAll('.help, .muted, small')].map((e) => getComputedStyle(e).color); k.remove(); return f; })()"""


def zurueck_und_felder(u, d, s):
    """Am Rechner: Die Ordnerleiste steht neben dem Inhalt und ist bedienbar (nicht inert), ihr Kopf „Ordner“ als
    Zwischentitel (14 px, fett, grau, Versalien); Hilfetexte auf dem roten Importhinweis und im Kasten „Gemeldete Mängel“ in
    Anthrazit. Zurück schließt die Großansicht eines Produktfotos und den Dialog „Unterschreiben“. „Artikel ausnehmen“
    meldet den fehlenden Pflichtgrund am Feld; „Prüfung beginnen“ verweist auf den Satz darüber; „Anlegen und nächsten
    Artikel“ erklärt sich im title."""
    # Herkunft: test_geraetetest_quer.py::test_b12_schriftgroessen (.mat-side-kopf); test_geraetetest_teil1.py::
    # test_b14_schubladen (Leiste); test_module_uiux_u1b.py::test_a5_text_auf_hellen_flaechen (Materialflächen);
    # test_module_uiux_verhalten.py::test_a1_zurueck_schliesst_overlays (S.dialogVerlauf in material.js und
    # unterschrift.js), ::test_a2_fehler_am_feld (Grund beim Ausnehmen); test_module_info_i.py::test_nebenbefunde.
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/ordner/{d['fach']}", "#mat-artikel-titel")
    tok = lambda name, eig="color": s.js(f"{TOKEN_JS}({json.dumps(name)}, {json.dumps(eig)})")  # noqa: E731
    assert s.js("[document.querySelector('#mat-side').inert, document.querySelector('#mat-side').hasAttribute('aria-hidden')]") == [False, False]
    # Der Kopf ist ein Zwischentitel wie „Inhalt“ der Strömipedia (.zwischentitel, UI/UX-Audit DS-03): grau, Versalien.
    assert stil(s, "#mat-side .mat-side-kopf a", "fontSize", "fontWeight", "color", "textTransform") == [tok("--fs-klein", "fontSize"), "700", tok("--grau"), "uppercase"]
    assert s.js(FLAECHEN_JS) == [tok("--anthrazit")] * 4, s.js(FLAECHEN_JS)
    # „Anlegen und nächsten Artikel“: der Satz im title, keine Zeile darunter.
    laden(s, f"/materialablage/artikel/neu?ordner={d['fach']}", "#an-q")
    assert s.js("document.querySelector('[data-act=\"anlegen-weiter\"]').title") == "Produkt und Ordner bleiben für den nächsten Artikel stehen"
    assert "„Anlegen und nächsten“: Produkt und Ordner" not in s.js("document.querySelector('#mat-inhalt').textContent")
    s.js("""(() => { const q = document.querySelector('#an-q'); q.focus(); q.value = 'HMS'; q.dispatchEvent(new Event('input', { bubbles: true })); return true; })()""")
    assert da(s, "document.querySelector('.mat-treffer-produkt > a.mat-bildlink')", 10)
    bilder_pruefen(s, "Produktwahl")
    tippe(s, ".mat-treffer-produkt > a.mat-bildlink")
    assert da(s, "document.querySelector('dialog.mat-lightbox[open] img')", 5)
    s.js("history.back(); true")
    assert da(s, "!document.querySelector('dialog.mat-lightbox[open]')", 5), "Zurück schließt die Großansicht"
    assert s.js("location.pathname") == "/materialablage/artikel/neu"
    s.dialoge_zu()
    # „Artikel ausnehmen“ ohne Grund: Fehler am Feld (aria-invalid, Satz verbunden), der Dialog bleibt offen.
    als(u, s, "matverwaltung")
    laden(s, f"/materialablage/durchgang/{d['durchgang']}", '#dg-liste [data-act="ausnehmen"]')
    tippe(s, '#dg-liste [data-act="ausnehmen"]')
    assert da(s, "document.querySelector('dialog[open] #dn-grund')", 5), "Dialog „ausnehmen“"
    assert s.js("document.querySelector('dialog[open] label[for=\"dn-grund\"]').textContent") == "Grund (Pflicht)"
    tippe(s, "dialog[open] #dn-ok")
    assert da(s, "document.getElementById('dn-grund').getAttribute('aria-invalid') === 'true'", 5), "Fehler am Feld"
    f = s.js("""(() => { const f = document.getElementById('dn-grund'), ids = (f.getAttribute('aria-describedby') || '').split(' ');
      return [ids.map((i) => document.getElementById(i)).filter((e) => e && e.classList.contains('feld-fehler')).map((e) => [e.textContent, e.getAttribute('role')]),
              document.activeElement === f, Boolean(document.querySelector('dialog[open]'))]; })()""")
    assert f == [[["Bitte einen Grund angeben – er steht im Sammelprotokoll.", "alert"]], True, True], f
    alle_zu(s)
    # „Prüfung beginnen“: der Satz über der Knopfzeile beschreibt den Knopf.
    als(u, s, "pruefer")
    laden(s, f"/materialablage/artikel/{d['fertig']}/pruefung/neu", "#pa-folge")
    p = s.js("""(() => { const h = document.getElementById('pa-folge'), b = document.querySelector('[data-act="beginnen"]');
      return [h.textContent.startsWith('Mit dem Beginn reservierst du den Artikel'), b.getAttribute('aria-describedby'),
              h.getBoundingClientRect().bottom <= b.getBoundingClientRect().top]; })()""")
    assert p == [True, "pa-folge", True], p
    # Zurück schließt den Dialog „Unterschreiben“ (unterschrift.js).
    s.oeffnen("/profil", warten=0.1)
    assert da(s, "!document.getElementById('us-zeichnen').disabled", 15)
    tippe(s, "#us-zeichnen")
    assert da(s, "document.querySelector('dialog[open] canvas')", 5)
    s.js("history.back(); true")
    assert da(s, "!document.querySelector('dialog[open]')", 5), "Zurück schließt „Unterschreiben“"
    assert s.js("location.pathname") == "/profil"


SONDE_FINGER_JS = """(() => { const k = document.createElement('div');
  k.innerHTML = '<details class="mat-na-werte"><summary>alle Werte</summary></details><ul class="mat-vorschlaege"><li class="mv-alle"><a href="#">Platzhalter</a></li></ul>';
  document.querySelector('#mat-inhalt').append(k);
  const h = [...k.querySelectorAll('summary, .mv-alle a')].map((e) => Math.round(e.getBoundingClientRect().height)); k.remove(); return h; })()"""


def schublade_und_pruefung_am_finger(u, d, t):
    """Am Telefon (360, Touch): Die zugeklappte Ordnerleiste ist inert und für Vorleser verborgen (aria-hidden), offen
    keins von beiden, ihr Kopf „Ordner“ 44 px hoch; „alle Werte“ der Nacharbeit und „Alle Treffer“ der Vorschläge 44 px.
    In der Prüfung bleibt die Abschlussleiste in ihrem Kasten (Fläche und Linie reichen nur als Zeichnung bis an den
    Rand), nichts ragt über die Fensterbreite; über den Punkten steht, dass sie mit dem Sollwert vorbelegt sind."""
    # Herkunft: test_geraetetest_teil1.py::test_b14_schubladen; test_module_uiux_u1b.py::test_a8_tippflaechen
    # (.mat-na-werte), ::test_a15_touchregeln (.mv-alle); test_geraetetest_quer.py::test_mat_pruefung_ohne_ueberbreite;
    # test_module_info_i.py::test_sichtbar_geblieben (Anleitung in der Prüfung).
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    laden(t, f"/materialablage/ordner/{d['fach']}", "#mat-artikel-titel")
    zustand = "[document.querySelector('#mat-side').inert, document.querySelector('#mat-side').getAttribute('aria-hidden')]"
    assert t.js(zustand) == [True, "true"], t.js(zustand)
    tippe(t, "#mat-side-auf")
    assert da(t, "document.querySelector('#mat-side').classList.contains('open')", 5)
    assert t.js(zustand) == [False, None], t.js(zustand)
    assert t.js("Math.round(document.querySelector('#mat-side .mat-side-kopf a').getBoundingClientRect().height)") >= 44
    t.taste("Escape")
    assert da(t, "!document.querySelector('#mat-side').classList.contains('open') && document.querySelector('#mat-side').inert", 5), t.js(zustand)
    assert t.js(zustand) == [True, "true"]
    assert all(h >= 44 for h in t.js(SONDE_FINGER_JS)), t.js(SONDE_FINGER_JS)
    als(u, t, "pruefer")
    laden(t, f"/materialablage/pruefung/{d['pruefung']}", "#pr-abschluss")
    m = t.js("""(() => { const a = document.getElementById('pr-abschluss'), p = a.closest('.mat-pruefung'), c = getComputedStyle(a);
      const ra = a.getBoundingClientRect(), rp = p.getBoundingClientRect();
      return { drin: ra.left >= rp.left - 0.5 && ra.right <= rp.right + 0.5, breit: document.documentElement.scrollWidth <= innerWidth,
               rand: c.borderImageOutset, schatten: c.boxShadow,
               satz: [...document.querySelectorAll('#mat-inhalt p.help')].some((h) => h.textContent.startsWith('Vorbelegt mit dem Sollwert – ändere nur, was abweicht.')) }; })()""")
    assert m["drin"] and m["breit"] and m["rand"].replace("0px", "0") == "0 12px" and m["satz"], m
    assert m["schatten"].startswith(t.js(f"{TOKEN_JS}('--weiss')") + " -12px 0px 0px"), m


def sammelprotokoll_im_kopf(u, d, s):
    """Ein abgeschlossener Prüfdurchgang trägt „Protokoll (PDF)“ neben der Überschrift „Sammelprotokoll“ – nicht mehr im
    Seitenkopf als „Sammelprotokoll (PDF)“. Legt einen Artikel in die leere Kiste und schließt einen Durchgang darüber ab
    – darum nach dem Leerzustand."""
    # Herkunft: test_module_letzte_offene.py::test_abschnittsaktion_in_der_kopfzeile (Durchgang).
    from einfuehrung_browser import PASSWORT, mail
    from mat_welt import durchgang, pruefung_festschreiben
    a = neuer_artikel(u.adm, d["hms"], d["kiste"], serial_no="PLATZH-SN-0017")["id"]
    rid = durchgang(u.adm, d["kiste"], "Platzhalter-Durchgang mit Protokoll")
    pruefung_festschreiben(u._anmelden(mail("pruefer"), PASSWORT), a, rid)
    r = u.adm.post(f"{API}/durchgaenge/{rid}/abschliessen", json={})
    assert r.status_code == 200, r.get_json()
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/durchgang/{rid}", "#mat-inhalt .mat-protokoll .abschnittskopf")
    k = s.js(f"{KOPF_JS}('Sammelprotokoll')")
    assert k and (k["h2"], k["aktion"], k["zeile"]) == ("Sammelprotokoll", "Protokoll (PDF)", True), k
    assert "Sammelprotokoll (PDF)" not in s.js("[...document.querySelectorAll('#mat-inhalt a')].map((a) => a.textContent).join('|')")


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
                    ("10. Jahresbericht und Zeilenbreite", (lambda: jahresbericht_textbreite(u, d, s, t),)),
                    ("11. Übersicht: Kacheln und Liste", (lambda: uebersicht_status(u, d, s, t),)),
                    ("12. Prüfungen: Sortieren, Filter, Mehr", (lambda: pruefungen_sortieren(u, d, s), lambda: mehr_und_filter(u, d, s, t))),
                    ("13. Reiter, Suche, Mehr je Rolle", (lambda: kopf_reiter_suche(u, d, s, t),)),
                    ("14. Variante, Editor, Kontrast, Häkchen", (lambda: variante_und_editor(u, d, s), lambda: kontrast(u, d, s, t),
                                                                lambda: haken_und_leiste(u, d, s, t))),
                    ("15. Laden, Tippflächen, große Schrift", (lambda: leiste_ohne_leserecht_und_uebung(u), lambda: laden_ohne_spruenge(u, d, s, t),
                                                               lambda: tippflaechen(u, d, t), lambda: grosse_schrift(u, d, t))),
                    ("16. Kleinigkeiten, Leerzustand", (lambda: farben_und_kopfleiste(u, d, s, t), lambda: am_finger(u, d, t),
                                                        lambda: pruefen_und_formular(u, d, s, t), lambda: seitentitel(u, d, s),
                                                        lambda: leerzustand(u, d, s, t))),
                    ("17. Bausteine der Plattform", (lambda: bilder_und_abschnittskoepfe(u, d, s), lambda: zurueck_und_felder(u, d, s),
                                                     lambda: schublade_und_pruefung_am_finger(u, d, t),
                                                     lambda: sammelprotokoll_im_kopf(u, d, s)))):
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
