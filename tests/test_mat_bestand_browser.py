"""Bestand im Browser – Ordnerseite, Artikeldialoge und Suche außerhalb des eigenen Bereichs:  python tests/test_mat_bestand_browser.py  oder  pytest …

Die Abläufe und Messungen der Ordnerseite (ganzer Zweig mit Überschriften, „Weitere anzeigen“, Mehrfachauswahl über
Gruppen, Filtermenü mit Status und Kategorie) und der Dialoge „Artikel bearbeiten“ und „Artikel anlegen“ in der echten
App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium – ohne Chromium „übersprungen“ mit rc 0. Ein
Server, je Ablauf eine eigene Gliederung. Was früher als Quelltext von material.js und material.css geprüft wurde
(test_material_bestand_zweig, test_material_stammdaten, test_material_systemnummer, test_material_wuensche_2510), steht
hier als Verhalten (Grundsatz 3 des Plans „Tests der Materialablage nach Funktion umbauen“). Die Schnittstelle prüft
test_mat_bestand.py.

  1. Ordnerseite mit dem ganzen Zweig bei 1280×900 (Maus) und 360×740 (Touch), Leerzustand (Wunsch vom 05.11.2026).
  2. Filtermenü mit Kategorie: Wahl, „Filter (n)“, „Gefiltert: …“, leere Liste, Spalte „Kategorie“ (Wunsch W3, 25.10.2026).
  3. Dialog „Artikel bearbeiten“: Seriennummer und Herstellung oben nebeneinander, Reihenfolge, nach der ersten Prüfung
     schreibgeschützt (Nachbesserung 21.10.2026); „Durch Systemnummer ersetzen“ (Wunsch vom 08.11.2026); „Artikel anlegen“.
  4. Suche außerhalb des eigenen Bereichs (Teil B, nur 1280×900): Angebot unter der Trefferliste, Rückfrage, Ergebnis
     mit Trennlinie und Steckbrief, dasselbe in den Vorschlägen des Suchfelds, Bildgrößen gemessen, QR-Seite eines
     fremden Artikels, Übersicht eines Kontos ohne Freigabe (Entscheidungen vom 18.10.2026, Prüfung der Nachbesserung).
     Ersetzt die Quelltext-Vergleiche aus test_material_globalsuche (global.js, suche.js, material.js) und die Bildgrößen
     der Suche aus test_audit0712_rest; die Schnittstelle prüft test_mat_bestand.py (Abschnitt 9).
  5. Freigaben (Funktion „freigaben“): Reiter „Freigaben“ in „Ordner bearbeiten“ – Rollenkarten, Gültigkeit, „Einzeln“,
     Person suchen, Fehler am Feld, Erteilen; „Rechte ändern“ je Person mit Rückfrage und EINER Anfrage; ein befristeter
     Verwalter; Maße (44 px nur am Finger, Ordnerbild 96/64 px) je Größe; dazu die Nutzerverwaltung der Leitstelle
     (Material, einziger Materialwart, Häkchen „Prüfer“, Verlauf, Vorgabe neuer Konten). Ersetzt die Quelltext-Vergleiche
     aus test_material_rechte_dialog, test_material_freigaben, test_material_stufen und test_material_feinschliff (E3);
     die Schnittstelle prüft test_mat_freigaben.py.
  6. Katalog (Funktion „katalog“, zuletzt und nur 1280×900): die Regel für Name und Bemerkung (window.MatProdukt gleich
     katalog.produktname), Name und grauer Zusatz in Katalogliste, Produktseite, Artikelliste, Produktsuche, Vorschlägen
     und Steckbrief, Kategorie über dem Hersteller (900–979 px), Kontrast im Rückruf-Kasten; Produktdialog mit dem Feld
     „Bemerkung“ (Höchstlänge, „Bitte kürzen“, Meldung ohne Anfrage), „Schon vergeben“, Menü „Mehr“, Produkt aus Meldung;
     „Bestandteile bearbeiten“ mit den Pfeilen der Reihenfolge, Seriennummern der Bestandteile in der Prüfung mit
     Hinweis bei doppelter Nummer (samt aria-describedby auch nach dem Speichern und bei langsamem Netz); Produktwechsel im Dialog „Bearbeiten“. Ersetzt die Quelltext-Vergleiche aus
     test_material_beschreibung, test_material_bestandteile und test_material_produktwechsel; die Schnittstelle prüft
     test_mat_katalog.py.
  7. Katalogimport (Funktion „katalog“, Teil B, im selben Lauf wie 6): Dialog „Katalog importieren“ – erst fragen, ob ein
     Import läuft, dann hochladen mit Fortschritt (gedrosselt), „Datei wird abgelegt …“, Fokus auf den Stand des Berichts,
     „Übernehmen“ mit Phase und Zahlen, nach dem Neuladen Fokus auf „Bericht ansehen“, „davon …“ in älteren Berichten.
     Ersetzt die Quelltext-Vergleiche aus test_material_importauftrag; die Schnittstelle prüft test_mat_katalogimport.py.
  8. Bestandsimport (Funktion „bestandsimport“, nach 7 in derselben Seite, eigene Gliederung): Einstieg über „Export /
     Import“, Reiter und Ordnerleiste, Satz zur Abstimmung mit der Plattform-Verwaltung; Datei zu groß (vor und vom
     Server), anderer Import läuft (429), Bericht mit Personenspalte und Dateiinhalten nur als Text, Zuordnung ändern
     (ein Probelauf nach 600 ms, ein laufender bricht ab), Übernehmen mit Fokus auf dem Ergebnis, dieselbe Datei gesperrt;
     Liste ohne Seriennummernspalte (Häkchen und seine Rücksetzer); Hinweise auf offene Nacharbeit; Nacharbeit mit
     Karten (melden vorbelegt, zeilenweise zuordnen, „Übernehmen“, Material-Verwaltung legt an), Filter, „alle n
     offenen“ verwerfen, schon erledigte Zeilen; am Telefon (360×740) kurze Fassungen, Knöpfe und Karten. Ersetzt die
     Quelltext-Vergleiche aus test_material_import, test_material_wuensche_2510 und die Teile Bestandsimport aus
     test_module_pwa_kontakt, test_module_letzte_offene, test_module_info_i und test_material_nachtrag_sammel; die
     Schnittstelle prüft test_mat_bestandsimport.py.
Alle Namen und Nummern sind Platzhalter."""
import json
import os
import re
import sys
import time
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, formular_neu, freigeben, heute, jpeg, katalog_grund, neuer_artikel, ordner,  # noqa: E402
                      pruefung_festschreiben, starten, unterschrift_hinterlegen)

GROESSEN = ((1280, 900, False), (360, 740, True))


# --- Hilfen -------------------------------------------------------------------------------------------------------------

def klick(s, sel):
    befund = s.klick(sel)
    assert not befund, befund
    s.b.warten(0.1)


def flaeche(s, sel):
    """Breite, Höhe und ob ein Tipp auf die Mitte das Element trifft – für alle sichtbaren Treffer, das kleinste zuerst."""
    return s.js(f"""(() => [...document.querySelectorAll({json.dumps(sel)})].filter((e) => e.getClientRects().length).map((e) => {{
      e.scrollIntoView({{ block: 'nearest' }}); const r = e.getBoundingClientRect();
      const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
      return [Math.round(r.width), Math.round(r.height), Boolean(t && (t === e || e.contains(t)))]; }})
      .sort((a, b) => Math.min(a[0], a[1]) - Math.min(b[0], b[1])))()""")


def tippflaechen(s, sel):
    werte = flaeche(s, sel)
    assert werte, f"„{sel}“ nicht gefunden"
    b, h, trifft = werte[0]
    assert b >= 44 and h >= 44 and trifft, (sel, werte[0])


def rechteck(s, sel):
    """getBoundingClientRect des ersten Treffers als {l, t, r, b, w, h} (gerundet) – None, wenn es ihn nicht gibt."""
    return s.js(f"""(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return null;
      const r = e.getBoundingClientRect(); return {{ l: Math.round(r.left), t: Math.round(r.top), r: Math.round(r.right),
      b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height) }}; }})()""")


def ohne_fehler(s):
    s.sammeln()
    assert not s.fehler, s.fehler


def vorbereiten(s, pfad, warten_auf="#mat-artikel-titel"):
    s.oeffnen(pfad, warten=0.3)
    assert s.warte(f"!!document.querySelector({json.dumps(warten_auf)})"), f"{pfad} lädt nicht"
    # Offene Hinweise beiseite – sie liegen sonst über Zeilen. Das Übungsangebot schweigt (Seite mit angebot=False).
    # Statt einer festen Pause: bis der Schritt zurück im Verlauf gelaufen ist (Seite.dialoge_zu).
    s.dialoge_zu()


# --- Aufbau ---------------------------------------------------------------------------------------------------------------

def aufbauen(u):
    """Z „Übung Gliederung“ (aus der Umgebung) › Platzhalter Lager › Platzhalter Regal (55 Artikel – eine Gruppe mit
    „weitere anzeigen“), Platzhalter Fahrzeug (2 Artikel), Platzhalter Leer (ohne Artikel); 1 Artikel direkt in der
    Gliederung, einer gesperrt (Gruppe „Gesperrt“).
    A „Platzhalter Artikel“: ein Gurt und drei Karabiner – neu (Herstellernummer, ungeprüft), str (Systemnummer,
    ungeprüft) und fest (geprüft). Materialwart verwaltet, Prüfer liest und prüft."""
    ids = katalog_grund(u.adm)
    formular_neu(u.adm, {"kategorie_id": ids["karabiner"]}, "Platzhalter-Formular",
                 [{"text": "Platzhalter Verschluss", "art": "yesno", "soll": "ja"}])
    unterschrift_hinterlegen(u.app, u.ids["pruefer"])
    from einfuehrung_browser import PASSWORT, mail
    p = u._anmelden(mail("pruefer"), PASSWORT)
    d = {"ids": ids}
    # Z (wie test_material_bestand_zweig._browser_bestand)
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    d.update(gid=gid, lager=ordner(u.adm, gid, "Platzhalter Lager"))
    d.update(regal=ordner(u.adm, d["lager"], "Platzhalter Regal"), fahrzeug=ordner(u.adm, gid, "Platzhalter Fahrzeug", "fahrzeug"),
             leer=ordner(u.adm, gid, "Platzhalter Leer"))
    with u.app.test_request_context():
        from flask import g

        from app import db
        from app.material.services import bestand
        g.user = db.query("SELECT * FROM users WHERE email = 'admin@example.org'", one=True)
        g.mat_akteur = "Test"
        for n in range(55):
            with db.transaction():
                bestand.artikel_anlegen({"product_id": ids["hms"], "folder_id": d["regal"], "serial_no": f"B-RE-{n:02d}"})
    d["a_gl"] = neuer_artikel(u.adm, ids["hms"], gid, serial_no="B-GL")["id"]
    d["fz"] = [neuer_artikel(u.adm, ids["hms"], d["fahrzeug"], serial_no=f"B-FZ-{n}")["id"] for n in range(2)]
    # Gesperrt per „Verlust melden“ (Prüfer, ohne Prüfung): Gruppe „Gesperrt“ mit ausgegrautem Häkchen.
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, gid, u.ids["pruefer"], recht)
    d["gesperrt"] = neuer_artikel(u.adm, ids["hms"], d["fahrzeug"], serial_no="B-SP")["id"]
    r = p.post(f"{API}/artikel/{d['gesperrt']}/sperren", json={"grund": "verlust", "text": "Platzhalter"})
    assert r.status_code == 200, r.get_json()
    # A
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter Artikel", "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    d["ga"] = ga = r.json["ordner"]["id"]
    freigeben(u.adm, ga, u.ids["materialwart"], "verwalten")
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, ga, u.ids["pruefer"], recht)
    d["gurt"] = neuer_artikel(u.adm, ids["gurt"], ga, serial_no="PH-GURT-1", manufactured_on="2025-01")["id"]
    d["neu"] = neuer_artikel(u.adm, ids["hms"], ga, serial_no="PH-SYS-1", manufactured_on="2024-03")["id"]
    d["str"] = neuer_artikel(u.adm, ids["hms"], ga, manufactured_on="2024-03")["id"]
    d["fest"] = neuer_artikel(u.adm, ids["hms"], ga, serial_no="PH-FEST-1", manufactured_on="2024-03",
                              purchased_on="2024-05")["id"]
    pruefung_festschreiben(p, d["fest"])
    return d


# --- 1. Ordnerseite mit dem ganzen Zweig -----------------------------------------------------------------------------------

def zweig(u, d, s, breite, touch):
    # Herkunft: test_material_bestand_zweig.py::_ablauf; ersetzt dazu (Grundsatz 3) ::test_statisch – Gruppen statt Seiten,
    # ein <tbody> je Gruppe mit Kopfzeile (Pfad mit „›“ als Link, scope="rowgroup"), „Weitere n anzeigen“ als grauer
    # kleiner Knopf, Titel „Artikel samt Unterordnern“, Liste „Unterordner“ nur ohne Ordnerleiste, Mehrfachauswahl über
    # alle Gruppen mit Gruppen-Häkchen und Verschieben aus mehreren Quellen, Filter in der Schublade, 44 px am Finger.
    vorbereiten(s, f"/materialablage/ordner/{d['gid']}")
    # Überschriften: Pfad relativ zur Gliederung, Baumreihenfolge, leere Ordner fehlen, Gesperrt dabei.
    koepfe = s.js("[...document.querySelectorAll('tr.mat-zweig-kopf th a')].map((a) => a.textContent.trim())")
    assert koepfe == ["Platzhalter Fahrzeug", "Platzhalter Lager › Platzhalter Regal", "Gesperrt"], koepfe
    gruppen = s.js("[...document.querySelectorAll('tbody.mat-zweig-gruppe')].map((t) => +t.dataset.gruppe)")
    assert gruppen[:3] == [d["gid"], d["fahrzeug"], d["regal"]] and len(gruppen) == 4, gruppen
    assert s.js("[...document.querySelectorAll('tr.mat-zweig-kopf th')].every((th) => th.getAttribute('scope') === 'rowgroup')")
    assert s.js("document.querySelector('#mat-artikel-titel').textContent.trim()") == "Artikel samt Unterordnern"
    # Keine Liste „Unterordner“ mehr (Wunsch vom 04.12.2026): Die Ordnerleiste zeigt sie – der Ordner ist dort
    # aufgeklappt, seine Unterordner stehen als Links darunter (am Telefon in der Schublade hinter „☰ Ordner“).
    assert s.js("![...document.querySelectorAll('#mat-inhalt h2, main h2')].some((h) => h.textContent.trim() === 'Unterordner')")
    assert s.js("!document.querySelector('.mat-unterordner')")
    unter = s.js("[...document.querySelectorAll('#mat-baumnav a[aria-current=\"page\"]')].map((a) => [...a.closest('li')"
                 ".querySelectorAll(':scope > ul > li > .row a')].map((x) => x.textContent.trim()))")
    assert unter and "Platzhalter Fahrzeug" in unter[0] and "Platzhalter Lager" in unter[0], unter
    # Die erste Gruppe (direkt in der Gliederung) ohne Überschrift; je Gruppe höchstens 50 Zeilen.
    assert s.js("!document.querySelector('tbody.mat-zweig-gruppe').querySelector('tr.mat-zweig-kopf')")
    assert s.js(f"document.querySelectorAll('tbody[data-gruppe=\"{d['regal']}\"] tr[data-id]').length") == 50
    assert s.js("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    mehr = '[data-act="gruppe-mehr"]'
    assert s.js(f"[...document.querySelector('{mehr}').classList].sort().join(' ')") == "btn secondary small"
    if touch:
        # Karten: Überschriftzeile mit Häkchen links, Link 44 px; „weitere anzeigen“ 44 px.
        assert s.js("getComputedStyle(document.querySelector('table.mat-artikel thead')).display") == "none"
        tippflaechen(s, "tr.mat-zweig-kopf th a")
        tippflaechen(s, "tr.mat-zweig-kopf .mat-wahl-feld")
        tippflaechen(s, mehr)
    # „Weitere 5 anzeigen“: hängt die restlichen an, der Knopf verschwindet, der Fokus geht auf die erste neue Zeile.
    assert s.js(f"document.querySelector('{mehr}').textContent.trim()") == "Weitere 5 anzeigen"
    klick(s, mehr)
    assert s.warte(f"document.querySelectorAll('tbody[data-gruppe=\"{d['regal']}\"] tr[data-id]').length === 55")
    assert s.js(f"!document.querySelector('{mehr}')")
    assert s.js("document.activeElement && document.activeElement.classList.contains('mat-inv')")
    # Mehrfachauswahl über Gruppen: Häkchen der Gruppe „Fahrzeug“ und ein Artikel des Regals → 3 ausgewählt.
    fz = f'tbody[data-gruppe="{d["fahrzeug"]}"] .mat-zweig-alle'
    klick(s, f'tbody[data-gruppe="{d["fahrzeug"]}"] tr.mat-zweig-kopf .mat-wahl-feld' if touch else fz)
    erster = s.js(f"document.querySelector('tbody[data-gruppe=\"{d['regal']}\"] .mat-wahl-art').value")
    klick(s, f'tbody[data-gruppe="{d["regal"]}"] tr[data-id="{erster}"] .mat-wahl-feld')
    assert s.warte("document.querySelector('#mat-sammel-n').textContent.includes('3 Artikel')"), \
        s.js("document.querySelector('#mat-sammel-n').textContent")
    assert s.js(f"document.querySelector('{fz}').checked")
    # Das gesperrte Häkchen der Gruppe „Gesperrt“ bleibt aus; „alle auswählen“ steht halb.
    assert s.js("document.querySelector('.mat-alle').indeterminate")
    # Verschieben aus zwei Quellen: Ziel „Platzhalter Leer“.
    klick(s, '[data-act="sammel-verschieben"]')
    assert s.warte("!!document.querySelector('#dlg[open] input[name=ziel]')")
    klick(s, f'#dlg input[name=ziel][value="{d["leer"]}"]' if not touch else f'#dlg label:has(> input[name=ziel][value="{d["leer"]}"])')
    klick(s, "#ow-ok")
    assert s.warte(f"!!document.querySelector('tbody[data-gruppe=\"{d['leer']}\"]')"), "Ziel erscheint nicht als Gruppe"
    assert s.js(f"document.querySelectorAll('tbody[data-gruppe=\"{d['leer']}\"] tr[data-id]').length") == 3
    assert s.js(f"!document.querySelector('tbody[data-gruppe=\"{d['fahrzeug']}\"]')")
    # Filter „gesperrt“ (am Telefon über die Schublade): nur die Gruppe „Gesperrt“; danach zurücksetzen.
    if touch:
        klick(s, '[data-act="filter-auf"]')
        assert s.warte("document.querySelector('#mat-side').classList.contains('open')"), "Schublade öffnet nicht"
        s.b.warten(0.5)
        tippflaechen(s, '#mat-side-filter [data-act="filter"][data-f="gesperrt"]')
    klick(s, '#mat-side-filter [data-act="filter"][data-f="gesperrt"]')
    assert s.warte("document.querySelectorAll('tr.mat-zweig-kopf').length === 1")
    assert s.js("document.querySelector('tr.mat-zweig-kopf th a').textContent.trim()") == "Gesperrt"
    assert s.js("document.querySelector('.mat-gefiltert').textContent").startswith("Gefiltert: Status „Gesperrt“")
    assert s.js("document.querySelector('#mat-side-filter [data-f=\"\"] .mat-side-anzahl').textContent") == "59"
    klick(s, '[data-act="filter-weg"]')
    assert s.warte("document.querySelectorAll('tr.mat-zweig-kopf').length === 3")
    # Ein Ordner ohne eigene Artikel: nur das Regal als Überschrift.
    vorbereiten(s, f"/materialablage/ordner/{d['lager']}")
    assert s.js("document.querySelectorAll('tr.mat-zweig-kopf').length") == 1
    if not touch:
        assert flaeche(s, "tr.mat-zweig-kopf th a")
    # Für die nächste Größe zurück: die verschobenen Artikel wieder ins Fahrzeug bzw. Regal.
    for a in u.sql("SELECT id, serial_no FROM mat_item WHERE folder_id = ?", (d["leer"],)):
        ziel = d["fahrzeug"] if a["serial_no"].startswith("B-FZ") else d["regal"]
        r = u.adm.post(f"{API}/artikel/verschieben", json={"ids": [a["id"]], "folder_id": ziel})
        assert r.status_code == 200, r.get_json()


def leerzustand(s, d):
    # Herkunft: test_material_bestand_zweig.py::test_browser (Leerzustand).
    vorbereiten(s, f"/materialablage/ordner/{d['leer']}")
    assert s.js("document.querySelector('.leerzustand').textContent.trim()") == "Hier liegen keine Artikel."
    assert s.js("document.querySelector('#mat-artikel-titel').textContent.trim()") == "Artikel in diesem Ordner"


# --- 2. Filtermenü mit Kategorie ---------------------------------------------------------------------------------------------

def kategorie_filter(d, s, breite, touch):
    # Ersetzt (Grundsatz 3): test_material_wuensche_2510.py::test_bestand_oberflaeche – das Filtermenü steht unter dem
    # Ordnerbaum (Abschnitt mit „Filter“ als Text, nicht als Überschrift), Gruppentitel als <p>, Kategorie als Knopf mit
    # aria-pressed, „Filter (n)“ nur als Schublade unter 1024 px, „Gefiltert: … – Filter zurücksetzen“, Leertext, Spalte
    # „Kategorie“, 44 px am Finger.
    vorbereiten(s, f"/materialablage/ordner/{d['ga']}")
    box = "#mat-side-filter"
    assert s.js(f"document.querySelector('{box}').getAttribute('aria-labelledby')") == "mat-filter-titel"
    assert s.js("document.querySelector('#mat-filter-titel').tagName") == "P"
    assert s.js("document.querySelector('#mat-filter-titel').textContent.trim()") == "Filter"
    assert s.js(f"[...document.querySelectorAll('{box} .mat-filtergruppe-titel')].every((p) => p.tagName === 'P')")
    assert s.js(f"!document.querySelector('{box} h2, {box} h3')")
    assert s.js("document.querySelector('#mat-fg-status').textContent.trim()") == "Status"
    knopf = s.js("getComputedStyle(document.querySelector('.mat-filter-auf')).display")
    assert (knopf == "none") == (breite >= 1024), (breite, knopf)
    # Spalte bzw. Kartenzeile „Kategorie“ je Artikel.
    kat = s.js(f"document.querySelector('tr[data-id=\"{d['gurt']}\"] td[data-l=\"Kategorie\"]').textContent.trim()")
    assert kat == "Gurte", kat
    gurte = f'{box} [data-act="kategorie"][data-k="{d["ids"]["gurte"]}"]'
    assert s.js(f"document.querySelector('{gurte}').getAttribute('aria-pressed')") == "false"
    if touch:
        klick(s, '[data-act="filter-auf"]')
        assert s.warte("document.querySelector('#mat-side').classList.contains('open')"), "Schublade öffnet nicht"
        s.b.warten(0.5)
        tippflaechen(s, gurte)
    else:
        assert s.js(f"getComputedStyle(document.querySelector('{gurte}')).minHeight") in ("0px", "auto")
    klick(s, gurte)
    assert s.warte(f"document.querySelectorAll('tr[data-id]').length === 1 && !!document.querySelector('tr[data-id=\"{d['gurt']}\"]')")
    assert s.js(f"document.querySelector('{gurte}').getAttribute('aria-pressed')") == "true"
    text = s.js("document.querySelector('.mat-gefiltert').textContent.trim()")
    assert text.startswith("Gefiltert: Kategorie „") and text.endswith("Filter zurücksetzen"), text
    assert s.js("document.querySelector('.mat-filter-auf').textContent.trim()") == "Filter (1)"
    # Status dazu, der hier nichts trifft: der Leertext der Filter.
    if touch:
        klick(s, '[data-act="filter-auf"]')
        assert s.warte("document.querySelector('#mat-side').classList.contains('open')")
        s.b.warten(0.5)
    klick(s, f'{box} [data-act="filter"][data-f="gesperrt"]')
    assert s.warte("!!document.querySelector('.leerzustand')")
    assert s.js("document.querySelector('.leerzustand').textContent.trim()") == "Keine Artikel mit diesen Filtern."
    assert s.js("document.querySelector('.mat-filter-auf').textContent.trim()") == "Filter (2)"
    assert " · " in s.js("document.querySelector('.mat-gefiltert').textContent")
    klick(s, '[data-act="filter-weg"]')
    assert s.warte("document.querySelectorAll('tr[data-id]').length === 4")


# --- 3. Dialoge „Artikel bearbeiten“ und „Artikel anlegen“ -------------------------------------------------------------------

def bearbeiten_oeffnen(s, iid):
    vorbereiten(s, f"/materialablage/artikel/{iid}", '[data-act="bearbeiten"]')
    klick(s, '[data-act="bearbeiten"]')
    assert s.warte("!!document.querySelector('dialog[open] #ad-ok')"), "Dialog „bearbeiten“ öffnet nicht"
    s.b.warten(0.3)


def artikel_dialog(u, d, s, breite):
    # Ersetzt (Grundsatz 3): test_material_stammdaten.py::test_oberflaeche_statisch – Seriennummer und Herstellung oben
    # nebeneinander (auch unter 480 px), darunter Kauf, Erstgebrauch, Intervall, Bemerkung; nach der ersten Prüfung als
    # schreibgeschützter, grau hinterlegter Block mit Hinweis, gespeichert wird dann nur das Direkte (kein 409); Anlegen
    # mit eigener Zeile für die Seriennummer und Herstellung neben Kauf.
    bearbeiten_oeffnen(s, d["neu"])
    sn, herst = rechteck(s, "dialog[open] #ad-sn"), rechteck(s, "dialog[open] #ad-herst")
    assert abs(sn["t"] - herst["t"]) <= 2 and sn["r"] <= herst["l"] and sn["w"] > 40 and herst["w"] > 40, (sn, herst)
    assert s.js("!!document.querySelector('dialog[open] #ad-sn').closest('.mat-stammzeile')")
    oben = [rechteck(s, f"dialog[open] {x}")["t"] for x in ("#ad-sn", "#ad-kauf", "#ad-int", "#ad-notes")]
    assert oben == sorted(oben) and len(set(oben)) == 4, oben
    # Gewöhnliche Feldzeilen stapeln unter 480 px – die Zeile Seriennummer | Herstellung bleibt zweispaltig.
    kauf, erst = rechteck(s, "dialog[open] #ad-kauf"), rechteck(s, "dialog[open] #ad-erst")
    assert (abs(kauf["t"] - erst["t"]) <= 2) == (breite > 480), (breite, kauf, erst)
    assert s.js("document.querySelector('dialog[open] #ad-sn').readOnly") is False
    assert "Leer lassen behält die Nummer." in s.js("document.querySelector('dialog[open]').textContent")
    # Ersetzt (Grundsatz 3): test_material_systemnummer.py::test_oberflaeche_statisch – Kästchen „Durch Systemnummer
    # ersetzen (STR-…)“ sperrt das Feld; beim Speichern eine Rückfrage, die nichts vernichtet; geschickt wird
    # „systemnummer: true“ (der Server vergibt die Nummer).
    sysnr = "STR-" + u.sql("SELECT inventory_no FROM mat_item WHERE id = ?", (d["neu"],))[0]["inventory_no"][2:]
    label = s.js("document.querySelector('dialog[open] label:has(#ad-sys)').textContent.replace(/\\s+/g, ' ').trim()")
    assert label == f"Durch Systemnummer ersetzen ({sysnr})", label
    assert s.js("document.querySelector('dialog[open] #ad-sys').type") == "checkbox"
    klick(s, "dialog[open] #ad-sys")
    assert s.js("document.querySelector('dialog[open] #ad-sn').disabled") is True
    klick(s, "dialog[open] #ad-sys")
    assert s.js("document.querySelector('dialog[open] #ad-sn').disabled") is False
    klick(s, "dialog[open] #ad-sys")
    klick(s, "dialog[open] #ad-ok")
    assert s.warte("!!document.querySelector('dialog[open] #c-ok')"), "Rückfrage fehlt"
    frage = s.js("document.querySelector('dialog[open] #c-ok').closest('dialog').textContent")
    assert f"„PH-SYS-1“ durch die Systemnummer {sysnr} ersetzen?" in frage, frage
    assert s.js("document.querySelector('dialog[open] #c-ok').textContent.trim()") == "Ersetzen"
    assert not s.js("document.querySelector('dialog[open] #c-ok').classList.contains('danger')")
    klick(s, "dialog[open] #c-ok")
    assert s.warte(f"!document.querySelector('dialog[open]') && document.body.textContent.includes('{sysnr}')", 15)
    z = u.sql("SELECT serial_no, serial_generated FROM mat_item WHERE id = ?", (d["neu"],))[0]
    assert (z["serial_no"], z["serial_generated"]) == (sysnr, 1), dict(z)

    # Vom System vergebene Nummer: kein Kästchen, das Feld leer mit der Nummer als Platzhalter.
    bearbeiten_oeffnen(s, d["str"])
    assert s.js("!document.querySelector('dialog[open] #ad-sys')")
    assert s.js("document.querySelector('dialog[open] #ad-sn').value") == ""
    assert s.js("document.querySelector('dialog[open] #ad-sn').placeholder").endswith("(vom System)")
    klick(s, "dialog[open] [data-close]")

    # Nach der ersten Prüfung: alles oben schreibgeschützt, grau; nur Fälligkeit und Bemerkung offen.
    bearbeiten_oeffnen(s, d["fest"])
    for feld in ("#ad-sn", "#ad-herst", "#ad-kauf", "#ad-erst", "#ad-int", "#ad-produkt-fest"):
        assert s.js(f"document.querySelector('dialog[open] {feld}').readOnly"), feld
        assert s.js(f"!!document.querySelector('dialog[open] {feld}').closest('.mat-festblock')"), feld
    sn, herst = rechteck(s, "dialog[open] #ad-sn"), rechteck(s, "dialog[open] #ad-herst")
    assert abs(sn["t"] - herst["t"]) <= 2 and sn["r"] <= herst["l"], (sn, herst)
    grau = s.js("getComputedStyle(document.querySelector('dialog[open] #ad-sn')).backgroundColor")
    weiss = s.js("getComputedStyle(document.querySelector('dialog[open] #ad-notes')).backgroundColor")
    assert grau != weiss, (grau, weiss)
    assert "Seit der ersten Prüfung fest – Teil des Prüfnachweises." in s.js("document.querySelector('dialog[open]').textContent")
    assert s.js("!document.querySelector('dialog[open] #ad-sys')")
    s.js("document.querySelector('dialog[open] #ad-notes').value = 'Platzhalter Bemerkung'; true")
    klick(s, "dialog[open] #ad-ok")
    assert s.warte("!document.querySelector('dialog[open]')", 15), s.js("(document.querySelector('#toast') || {}).textContent")
    assert u.sql("SELECT notes FROM mat_item WHERE id = ?", (d["fest"],))[0]["notes"] == "Platzhalter Bemerkung"

    # Systemnummer im Änderungsantrag: dasselbe Kästchen sperrt die Seriennummer des Antrags.
    bearbeiten_oeffnen(s, d["fest"])
    klick(s, "dialog[open] #ad-antrag")
    assert s.warte("!!document.querySelector('dialog[open] #aa-sys')"), "Antrag ohne Systemnummer-Kästchen"
    klick(s, "dialog[open] #aa-sys")
    assert s.js("document.querySelector('dialog[open] #aa-sn').disabled") is True
    klick(s, "dialog[open] [data-close]")

    # Anlegen: Seriennummer über die ganze Breite, Herstellung neben Kauf; keine Stammzeile.
    vorbereiten(s, f"/materialablage/artikel/neu?ordner={d['ga']}", "#an-sn")
    sn, herst, kauf = (rechteck(s, x) for x in ("#an-sn", "#an-herst", "#an-kauf"))
    if breite > 480:
        assert abs(herst["t"] - kauf["t"]) <= 2 and herst["r"] <= kauf["l"], (herst, kauf)
    else:
        assert herst["b"] <= kauf["t"], (herst, kauf)
    assert sn["t"] < herst["t"] and sn["r"] >= kauf["r"] - 2 and sn["l"] <= herst["l"] + 2, (sn, herst, kauf)
    assert s.js("!document.querySelector('.mat-stammzeile')")
    # Für die nächste Größe zurück: wieder die Herstellernummer.
    r = u.adm.put(f"{API}/artikel/{d['neu']}", json={"serial_no": "PH-SYS-1"})
    assert r.status_code == 200, r.get_json()


# --- 4. Suche außerhalb des eigenen Bereichs (Teil B) ------------------------------------------------------------------------

def global_aufbauen(u, d):
    """Ein Produkt mit Bild; „Platzhalter Fremd“ (keine Freigabe für den Materialwart) mit einem gesperrten Artikel
    PH-GLOBAL-1, „Platzhalter Suche“ (Materialwart verwaltet) mit PH-BILD-1 – beide vom Produkt mit Bild."""
    r = u.adm.post(f"{API}/produkte", json={"category_id": d["ids"]["karabiner"], "manufacturer": "Testwerk",
                                            "model": "Platzhalter Bildkarabiner", "material_kind": "metall_hardware",
                                            "interval_months": 12})
    assert r.status_code == 201, r.get_json()
    bild = r.json["produkt"]["id"]
    r = u.adm.post(f"{API}/produkte/{bild}/bild", data={"file": (jpeg(), "bild.jpg")}, headers=H,
                   content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    gliederungen = {}
    for name in ("Platzhalter Fremd", "Platzhalter Suche"):
        r = u.adm.post(f"{API}/ordner", json={"name": name, "kind": "gliederung"})
        assert r.status_code == 201, r.get_json()
        gliederungen[name] = r.json["ordner"]["id"]
    freigeben(u.adm, gliederungen["Platzhalter Suche"], u.ids["materialwart"], "verwalten")
    neuer_artikel(u.adm, bild, gliederungen["Platzhalter Suche"], serial_no="PH-BILD-1")
    d["fremd"] = fremd = neuer_artikel(u.adm, bild, gliederungen["Platzhalter Fremd"], serial_no="PH-GLOBAL-1")["id"]
    gesperrt = u.sql("SELECT id FROM mat_folder WHERE parent_id = ? AND system_kind = 'gesperrt'",
                     (gliederungen["Platzhalter Fremd"],))[0]["id"]
    u.sql("UPDATE mat_item SET lock_state = 'gesperrt', lock_reason = 'Platzhalter', folder_id = ?, origin_folder_id = ? "
          "WHERE id = ?", (gesperrt, gliederungen["Platzhalter Fremd"], fremd))


def text(s, sel):
    """Text des ersten Treffers (textContent – innerText folgte text-transform), Leerraum zusammengezogen."""
    return s.js(f"((document.querySelector({json.dumps(sel)}) || {{}}).textContent || '').replace(/\\s+/g, ' ').trim()")


def such_protokoll(u):
    return [z["art"] for z in u.sql("SELECT art FROM mat_global_search ORDER BY id")]


def bildmass(s, sel):
    """[Breite, Höhe, width-Attribut, height-Attribut, loading] des ersten Bilds."""
    return s.js(f"""(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return null;
      e.scrollIntoView({{ block: 'nearest' }}); const r = e.getBoundingClientRect();
      return [Math.round(r.width), Math.round(r.height), e.getAttribute('width'), e.getAttribute('height'),
              e.getAttribute('loading')]; }})()""")


def ohne_alte_worte(s):
    # Seit der Prüfung der Nachbesserung heißt es überall „außerhalb deines Bereichs“, nie „andere Gliederungen“ oder
    # „globale Suche“ (test_material_globalsuche.py::test_teilfreigabe).
    seite = s.js("document.body.innerText")
    for alt in ("Aus anderen Gliederungen", "In anderen Gliederungen", "Suche in anderen Gliederungen",
                "Artikel anderer Gliederungen", "auch in allen Gliederungen", "globale Suche", "Nur Stammdaten und Zugehörigkeit"):
        assert alt not in seite, alt


def feld_neu(s, wert):
    """Das Suchfeld der Kopfzeile leeren und wert hineintippen (wie die Tastatur: ein input-Ereignis)."""
    feld = 'form.mat-suche input[name="q"]'
    s.js(f"(() => {{ const f = document.querySelector({json.dumps(feld)}); f.value = ''; "
         "f.dispatchEvent(new Event('input', { bubbles: true })); })()")
    befund = s.tippen(feld, wert)
    assert not befund, befund


def globalsuche(u, d, s):
    # Ersetzt (Grundsatz 3): test_material_globalsuche.py::test_sperrwort und ::test_teilfreigabe (Texte in global.js,
    # suche.js und material.js) und test_audit0712_rest.py::test_bilder_statisch (Bildgrößen .mv-bild und .mg-bild) –
    # Angebot unter der Trefferliste, Rückfrage, Ergebnis mit Trennlinie und Steckbrief, dasselbe in den Vorschlägen
    # des Suchfelds, die QR-Seite eines fremden Artikels und die Übersicht eines Kontos ohne Freigabe.
    # 1. Trefferseite ohne eigenen Treffer: darunter das Angebot – gesucht wird erst nach der Rückfrage.
    vorbereiten(s, "/materialablage/suche?q=PH-GLOBAL-1", '[data-mg="suchen"]')
    assert text(s, '[data-mg="suchen"]') == "Außerhalb deines Bereichs nach der Seriennummer „PH-GLOBAL-1“ suchen"
    assert "Nur Stammdaten, Zugehörigkeit und Sperrzustand – die Suche wird mit deinem Namen protokolliert." \
        in text(s, ".mg-angebot")
    ohne_alte_worte(s)
    vorher = len(such_protokoll(u))
    klick(s, '[data-mg="suchen"]')
    assert s.warte("!!document.querySelector('dialog[open] #mg-ok')"), "Rückfrage fehlt"
    frage = text(s, "dialog[open]")
    assert frage.startswith("Außerhalb deines Bereichs suchen") and "PH-GLOBAL-1" in frage, frage
    assert "ob der Artikel gesperrt, verloren gemeldet oder ausgesondert ist" in frage, frage
    assert len(such_protokoll(u)) == vorher
    klick(s, "dialog[open] #mg-ok")
    assert s.warte("!!document.querySelector('.mg-fremde .mg-karte')"), "kein Steckbrief"
    assert text(s, ".mg-fremde h2") == "Außerhalb deines Bereichs"
    karte = text(s, ".mg-fremde .mg-karte")
    assert "Platzhalter Fremd" in karte and "gesperrt" in karte and "PH-GLOBAL-1" in karte, karte
    assert bildmass(s, ".mg-karte img.mg-bild") == [72, 72, "72", "72", "lazy"]
    assert such_protokoll(u)[vorher:] == ["suche"]
    ohne_alte_worte(s)
    # 2. Vorschläge im Suchfeld (suche.js): ein eigener Artikel mit Produktbild; bei genau seiner Nummer sagt das Angebot,
    # dass es nur Fremdes zeigt; zu einer fremden Nummer das Angebot, nach der Rückfrage Trennzeile und Steckbrief.
    feld_neu(s, "PH-BILD")
    assert s.warte("!document.querySelector('#mat-vorschlaege').hidden && "
                   "!!document.querySelector('#mat-vorschlaege img.mv-bild')"), "keine Vorschläge"
    assert bildmass(s, "#mat-vorschlaege img.mv-bild") == [52, 52, "52", "52", "lazy"]
    feld_neu(s, "PH-BILD-1")
    assert s.warte("(document.querySelector('#mat-vorschlaege .mv-global') || {}).textContent"
                   "?.includes('Zeigt nur Artikel außerhalb deines Bereichs')"), text(s, "#mat-vorschlaege")
    feld_neu(s, "PH-GLOBAL-1")
    assert s.warte("(document.querySelector('#mat-vorschlaege .mv-global') || {}).textContent"
                   "?.includes('„PH-GLOBAL-1“')"), text(s, "#mat-vorschlaege")
    vorschlaege = text(s, "#mat-vorschlaege")
    assert "Kein Artikel in deinem Bereich mit „PH-GLOBAL-1“" in vorschlaege, vorschlaege
    assert text(s, "#mat-vorschlaege .mv-global") == ("Außerhalb deines Bereichs nach der Seriennummer „PH-GLOBAL-1“ "
                                                       "suchen Nur Stammdaten, Zugehörigkeit und Sperrzustand – die Suche "
                                                       "wird protokolliert.")
    klick(s, "#mat-vorschlaege .mv-global button")
    assert s.warte("!!document.querySelector('dialog[open] #mg-ok')"), "Rückfrage fehlt"
    klick(s, "dialog[open] #mg-ok")
    assert s.warte("!!document.querySelector('#mat-vorschlaege .mv-steckbrief .mg-karte')"), text(s, "#mat-vorschlaege")
    assert text(s, "#mat-vorschlaege .mv-trenner") == "Außerhalb deines Bereichs"
    assert such_protokoll(u)[vorher:] == ["suche", "suche"]
    # 3. QR-Seite eines fremden Artikels (global.js, Ansicht „fremd“): erst nichts, nach dem Knopf der Steckbrief.
    token = u.sql("SELECT qr_token FROM mat_item WHERE id = ?", (d["fremd"],))[0]["qr_token"]
    vorbereiten(s, f"/m/{token}", '[data-mg="steckbrief"]')
    assert text(s, "h1") == "Artikel aus einem anderen Bereich"
    assert "PH-GLOBAL-1" not in s.js("document.body.innerText")
    klick(s, '[data-mg="steckbrief"]')
    assert s.warte("!!document.querySelector('.mg-ergebnis .mg-karte')"), "kein Steckbrief"
    assert "PH-GLOBAL-1" in text(s, ".mg-ergebnis .mg-karte")
    assert such_protokoll(u)[vorher:] == ["suche", "suche", "qr"]
    # 4. Übersicht eines Kontos ohne Freigabe (material.js) – dieselbe Seite, angemeldet als Mitglied.
    from einfuehrung_browser import PASSWORT, mail, treiber
    s.b.cookie("session", treiber().anmelden(u.basis, mail("mitglied"), PASSWORT))
    vorbereiten(s, "/materialablage", ".page-head h1")
    assert s.warte("document.body.innerText.includes('außerhalb deines Bereichs')"), text(s, "main")
    assert ("Die Nummernsuche oben findet eine Herstellerseriennummer auf Wunsch auch außerhalb deines Bereichs – das "
            "wird mit deinem Namen protokolliert.") in s.js("document.body.innerText.replace(/\\s+/g, ' ')")
    ohne_alte_worte(s)


# --- 5. Freigaben und Rechte (Funktion „freigaben“) -------------------------------------------------------------------------
# Hier statt in einer eigenen …_browser.py: Für die Freigaben fällt keine alte Browserdatei weg (Entscheidung 3 des Plans),
# und der Reiter „Freigaben“ gehört zu „Ordner bearbeiten“ der Ordnerseite. Die Schnittstelle prüft test_mat_freigaben.py.
# Ersetzt (Grundsatz 3) die Quelltext-Vergleiche aus test_material_rechte_dialog.py::test_oberflaeche_statisch
# (freigaben.js/.css), test_material_freigaben.py::test_person_oberflaeche_statisch (freigaben.js, material.js/.css),
# test_material_stufen.py::test_letzter_materialwart_oberflaeche, ::test_nutzerverwaltung_oberflaeche und
# ::test_vorgabe_neue_konten (admin.js, common.js) sowie test_material_feinschliff.py::test_e3_verlauf_des_kontos (admin.js).

PRUEFEN_FOLGT = "Prüfen gilt, solange das Grundrecht gilt."
OHNE_QUALI = "Prüfen erst mit Häkchen durch die Verwaltung und Urkundennummer im Profil."
ROLLEN_TITEL = [["fuehrungskraft", "Führungskraft"], ["materialwart", "Materialwart"],
                ["materialwart_pruefer", "Materialwart und Prüfer"], ["pruefer", "Prüfer"], ["extern", "Externer Prüfer"],
                ["einzeln", "Einzeln"]]


def da(s, ausdruck, sek=10):
    """Wie s.warte, aber als Wahrheitswert: Ein gefundenes Element käme als {} zurück (falsch in Python)."""
    return s.warte(f"!!({ausdruck})", sek)


def tippe(s, sel):
    """Ein Klick bzw. Tipp, das Element vorher in die Mitte geholt – unten im Dialog „Ordner bearbeiten“ klebt die
    Knopfzeile. Ohne die Pause von klick(): Das Ereignis ist verarbeitet, wenn der Treiber zurückkommt; worauf eine
    Anfrage folgt, darauf wartet da()."""
    s.js(f"(() => {{ const e = [...document.querySelectorAll({json.dumps(sel)})].find((x) => x.getClientRects().length); "
         "if (e) e.scrollIntoView({ block: 'center' }); })()")
    befund = s.klick(sel)
    assert not befund, befund


def alle_zu(s):
    """Offene Dialoge schließen und warten, bis der Schritt zurück im Verlauf (Eintrag des Overlays) gelaufen ist – sonst
    kann ein gleich danach geöffneter Dialog in diesen Schritt geraten (unter Last einmal rot, 09.12.2026). Seit Teil B
    des Umbaus „oberflaeche“ eine Hilfe des Treibers (einfuehrung_browser.Seite.dialoge_zu)."""
    assert s.dialoge_zu(), s.js("JSON.stringify(history.state)")


def tag(n):
    return (heute() + timedelta(days=n)).isoformat()


def fmt(iso):
    j, m, t = iso.split("-")
    return f"{t}.{m}.{j}"


def sichtbar(s, sel):
    return s.js(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); return !!e && e.getClientRects().length > 0; }})()")


def wert(s, sel, was="value"):
    return s.js(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); return e ? e[{json.dumps(was)}] : null; }})()")


def stil(s, sel, *eigenschaften):
    return s.js(f"""(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return null;
      const c = getComputedStyle(e); return {json.dumps(list(eigenschaften))}.map((p) => c[p]); }})()""")


def gewaehlt(s, name):
    """Der Wert des gewählten Radioknopfs der Gruppe name (Rolle oder Gültigkeit) – None, wenn keiner."""
    return s.js(f"(() => {{ const e = document.querySelector('input[name=\"{name}\"]:checked'); return e ? e.value : null; }})()")


def rolle_waehlen(s, name, k):
    tippe(s, f'.mf-vorlage:has(input[name="{name}"][value="{k}"])')
    assert gewaehlt(s, name) == k, (name, k)


def datum_tippen(s, sel, iso_oder_text):
    s.js(f"(() => {{ const f = document.querySelector({json.dumps(sel)}); f.value = ''; }})()")
    befund = s.tippen(sel, fmt(iso_oder_text) if "-" in iso_oder_text else iso_oder_text)
    assert not befund, befund


def anfragen(u, methode, teil, von=0):
    return [p for m, p, _ in u.protokoll[von:] if m == methode and teil in p]


def rechte_an(u, fid, uid):
    return sorted((z["permission"], z["valid_until"]) for z in u.sql(
        "SELECT permission, valid_until FROM mat_folder_grant WHERE folder_id = ? AND user_id = ?", (fid, uid)))


def mf_oeffnen(s, fid):
    """„Ordner bearbeiten“ im Reiter „Freigaben“ (?freigaben – wie „Dort öffnen“ aus der Leitstelle)."""
    s.oeffnen(f"/materialablage/ordner/{fid}?freigaben", warten=0.3)
    assert da(s, "document.querySelector('dialog[open] #od-reiter-freigaben[aria-selected=true]') "
                   "&& document.querySelector('dialog[open] #mf-rollen .mf-vorlage input')", 20), \
        ("Reiter „Freigaben“", s.fehler, s.js("(document.querySelector('#od-teil-freigaben') || document.body).innerText.slice(0, 300)"))


def unter_offen(s):
    return da(s, "document.querySelector('dialog.mf-unter[open] #mfp-rollen')", 10)


def unter_zu(s):
    tippe(s, "dialog.mf-unter[open] [data-close]")
    assert da(s, "!document.querySelector('dialog.mf-unter') && history.state && history.state.stroemisOverlay === 1", 5), \
        ("„Rechte ändern“ bleibt offen", s.js("JSON.stringify(history.state)"))


def bestaetigen_dlg(s, enthaelt):
    """Die Rückfrage (S.confirm) ist offen, nennt enthaelt und ist nicht „endgültig“: „Entziehen“ als roter Hauptknopf
    ohne „danger“, „Abbrechen“ grau davor. Liefert ihren Text."""
    assert da(s, "document.querySelector('dialog[open] #c-ok')", 10), "Rückfrage"
    r = s.js("""(() => { const d = [...document.querySelectorAll('dialog[open]')].pop();
      return { text: d.textContent.replace(/\\s+/g, ' ').trim(), ok: d.querySelector('#c-ok').className,
               okText: d.querySelector('#c-ok').textContent, nein: d.querySelector('#c-no').className,
               vorn: d.querySelector('#c-no').compareDocumentPosition(d.querySelector('#c-ok')) === 4 }; })()""")
    assert enthaelt in r["text"] and r["ok"] == "btn" and r["nein"] == "btn secondary" and r["vorn"], r
    return r


def freigaben_aufbauen(u, d):
    """F „Platzhalter Freigaben“ (mit Ordnerfoto): der Materialwart verwaltet dauerhaft, die Prüferin liest und prüft
    dauerhaft (Rolle „Prüfer“, mit Notiz), „Platzhalter Leser“ liest. F2 „Platzhalter Befristet“: der Materialwart
    verwaltet bis heute + 80 Tage; dort liest die Prüferin dauerhaft (weiter als er – für ihn nicht änderbar) und prüft
    bis heute + 30, der Leser liest bis heute + 20. Dazu „Platzhalter Helferin“ (Mitglied ohne Qualifikation) und
    „Platzhalter Ruhend“ (ohne Stufe, mit einer Lesefreigabe an F). Eigene Konten statt „Übungskonto mitglied“: Die
    Suche außerhalb des Bereichs (globalsuche) prüft dessen Übersicht ohne Freigabe."""
    from einfuehrung_browser import PASSWORT
    ids = u.ids
    for name, feld in (("F", "Platzhalter Freigaben"), ("F2", "Platzhalter Befristet")):
        r = u.adm.post(f"{API}/ordner", json={"name": feld, "kind": "gliederung"})
        assert r.status_code == 201, r.get_json()
        d[name] = r.json["ordner"]["id"]
    f, f2 = d["F"], d["F2"]
    r = u.adm.post(f"{API}/ordner/{f}/foto", data={"file": (jpeg(), "ordner.jpg")}, headers=H,
                   content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    freigeben(u.adm, f, ids["materialwart"], "verwalten")
    freigeben(u.adm, f, ids["pruefer"], "lesen")
    freigeben(u.adm, f, ids["pruefer"], "pruefen", bis=None)
    u.sql("UPDATE mat_folder_grant SET valid_until = NULL, note = 'Platzhalter Notiz' WHERE folder_id = ? AND user_id = ?",
          (f, ids["pruefer"]))
    for name, stufe in (("leser", 1), ("helferin", 1), ("ruhend", 0)):
        r = u.adm.post("/api/admin/users", json={"email": f"platzhalter-{name}@example.org", "password": PASSWORT,
                                                 "name": f"Platzhalter {name.capitalize()}", "rechte": {"material": stufe}})
        assert r.status_code == 201, r.get_json()
        d[name] = r.json["user"]["id"]
    freigeben(u.adm, f, d["leser"], "lesen")
    freigeben(u.adm, f2, ids["materialwart"], "verwalten", bis=tag(80))
    freigeben(u.adm, f2, ids["pruefer"], "lesen")
    freigeben(u.adm, f2, ids["pruefer"], "pruefen", bis=tag(30))
    freigeben(u.adm, f2, d["leser"], "lesen", bis=tag(20))
    freigeben(u.adm, f, d["ruhend"], "lesen")


def freigaben_anlegen(u, d, s):
    """„Freigabe anlegen“ an F (der Materialwart verwaltet dauerhaft): Rollenkarten, Gültigkeit, „Einzeln“, Notiz,
    Person suchen, Fehler am Feld – und eine Freigabe über die Rolle „Führungskraft“."""
    f = d["F"]
    mf_oeffnen(s, f)
    # Dieselben sechs Rollenkarten wie in „Rechte ändern“, Legende „Rolle“ mit „i“, die Gründe darunter verborgen.
    karten = s.js("[...document.querySelectorAll('#mf-rollen .mf-vorlage')].map((k) => [k.querySelector('input').value, "
                  "k.querySelector('strong').textContent])")
    assert karten == ROLLEN_TITEL, karten
    assert s.js("(() => { const l = document.querySelector('#mf-rollen > legend'); return l.textContent.trim().startsWith('Rolle') "
                "&& !!l.querySelector('button'); })()"), "Legende „Rolle“ mit „i“"
    # Im „i“ je Rolle der lange Text, am Ende der Link in die Strömipedia (wo die Person die Anleitung lesen darf).
    info = s.js("""(() => { const i = document.querySelector('#mf-rollen > legend .info-text');
      const mehr = window.MatAnleitung ? MatAnleitung.mehrDazu('freigaben') : '';
      return [[...i.querySelectorAll('.info-absatz strong')].map((x) => x.textContent), !mehr || i.innerHTML.endsWith(mehr)]; })()""")
    assert info == [[f"{t}:" for _, t in ROLLEN_TITEL], True], info
    assert not sichtbar(s, "#mf-rollen-gruende")
    # Gültigkeit als Radiogruppe „dauerhaft / bis [Datum]“ – das Datumsfeld immer sichtbar, „Gültig“ mit „i“.
    g = s.js("""(() => { const g = document.getElementById('mf-gueltig');
      return { rolle: g.getAttribute('role'), name: g.getAttribute('aria-label'),
               knoepfe: [...g.querySelectorAll('label.inline')].map((l) => l.textContent.trim()),
               info: !!g.querySelector('.mf-gueltig-titel button'), feld: g.querySelector('#mf-gueltig-bis').className }; })()""")
    assert g == {"rolle": "radiogroup", "name": "Gültig", "knoepfe": ["dauerhaft", "bis"], "info": True,
                 "feld": "mat-datum"}, g
    # Keine Felder „Grundrecht bis“/„Prüfen bis“ mit Kästchen „dauerhaft“ mehr; „Grundrecht“ nur unter „Einzeln“.
    dlg = s.js("document.querySelector('dialog[open]').textContent")
    for alt in ("Grundrecht bis", "Prüfen bis", "Gilt, solange die Person hier lesen oder verwalten hat"):
        assert alt not in dlg, alt
    assert s.js("document.querySelectorAll('#mf-dauerhaft, #mf-pruefen-dauerhaft, #mf-enden').length") == 0
    assert s.js("document.querySelector('label[for=mf-grund]').closest('#mf-einzeln') !== null "
                "&& document.querySelector('label[for=mf-grund]').textContent === 'Grundrecht'")
    assert not sichtbar(s, "#mf-einzeln")
    # Notiz zugeklappt, mit dem Satz zum Datenschutz.
    assert s.js("!document.querySelector('details.mf-notiz').open") and "sehen nur Verwalter dieses Ordners" in \
        text(s, "details.mf-notiz")

    # Rolle ohne Prüfen und mit: „dauerhaft“ vorgewählt, kein Datum, keine Hilfe; „Externer Prüfer“ nur „bis“ mit dem
    # Vorschlag (31.12. des Folgejahres, gekappt) und „Spätestens …“.
    rolle_waehlen(s, "mf-vorlage", "pruefer")
    assert (gewaehlt(s, "mf-gueltig"), wert(s, "#mf-gueltig-bis"), sichtbar(s, "#mf-gueltig-hilfe")) == ("dauerhaft", "", False)
    rolle_waehlen(s, "mf-vorlage", "extern")
    assert s.js("document.getElementById('mf-gueltig').classList.contains('nur-bis')")
    assert stil(s, "#mf-gueltig .mf-dauerhaft", "display") == ["none"]
    assert stil(s, '#mf-gueltig .mf-bis input[type="radio"]', "display") == ["none"]
    assert gewaehlt(s, "mf-gueltig") == "bis" and wert(s, "#mf-gueltig-bis"), wert(s, "#mf-gueltig-bis")
    assert text(s, "#mf-gueltig-hilfe").startswith("Spätestens ") and "höchstens 24 Monate." in text(s, "#mf-gueltig-hilfe")
    # Zurück zu „Prüfer“: Was die Rolle vorgab, geht mit (wieder „dauerhaft“, Feld leer).
    rolle_waehlen(s, "mf-vorlage", "pruefer")
    assert (gewaehlt(s, "mf-gueltig"), wert(s, "#mf-gueltig-bis")) == ("dauerhaft", "")
    # Der Fokus allein (Tab) wählt nichts; Tippen ins Feld wählt „bis“ – und das Prüfen folgt dem Grundrecht.
    s.js("document.getElementById('mf-gueltig-bis').focus()")
    assert gewaehlt(s, "mf-gueltig") == "dauerhaft"
    datum_tippen(s, "#mf-gueltig-bis", tag(100))
    assert gewaehlt(s, "mf-gueltig") == "bis" and text(s, "#mf-gueltig-hilfe") == PRUEFEN_FOLGT
    # Was man selbst gesetzt hat, bleibt beim Rollenwechsel.
    rolle_waehlen(s, "mf-vorlage", "fuehrungskraft")
    assert (gewaehlt(s, "mf-gueltig"), wert(s, "#mf-gueltig-bis")) == ("bis", fmt(tag(100)))
    assert not sichtbar(s, "#mf-gueltig-hilfe")

    # „Einzeln“: Grundrecht und Prüffreigabe je mit eigener Zeile; die Zeile der Rolle samt Hilfe verborgen.
    rolle_waehlen(s, "mf-vorlage", "einzeln")
    assert sichtbar(s, "#mf-einzeln") and not sichtbar(s, "#mf-gueltig") and not sichtbar(s, "#mf-gueltig-hilfe")
    assert stil(s, "#mf-gueltig", "display") == ["none"]
    assert not sichtbar(s, "#mf-grund-g") and not sichtbar(s, "#mf-pruefen-g")
    assert not s.waehlen("#mf-grund", "lesen")
    assert sichtbar(s, "#mf-grund-g") and gewaehlt(s, "mf-grund-g") == "dauerhaft"
    tippe(s, 'label:has(> #mf-pruefen)')
    assert sichtbar(s, "#mf-pruefen-g") and gewaehlt(s, "mf-pruefen-g") == "dauerhaft"
    assert not s.js("document.getElementById('mf-pruefen-g').classList.contains('nur-bis')")
    # Ohne Grundrecht (hier oder darüber) prüft niemand dauerhaft: nur „bis“, ohne Datum, mit „Spätestens …“.
    assert not s.waehlen("#mf-grund", "")
    assert not sichtbar(s, "#mf-grund-g") and not sichtbar(s, "#mf-grund-g-hilfe")
    assert s.js("document.getElementById('mf-pruefen-g').classList.contains('nur-bis')")
    assert (gewaehlt(s, "mf-pruefen-g"), wert(s, "#mf-pruefen-g-bis")) == ("bis", "")
    assert text(s, "#mf-pruefen-g-hilfe").startswith("Spätestens ")

    # Ohne Person: der Fehler steht am Feld (aus test_module_uiux_verhalten.py::test_a2_fehler_am_feld, Umbau C1).
    tippe(s, "#mf-erteilen")
    assert da(s, "document.getElementById('mf-person').getAttribute('aria-invalid') === 'true'", 5), "Fehler am Feld „Person“"
    assert s.js("document.getElementById('mf-person').closest('dialog').querySelector('.feld-fehler').textContent") == \
        "Bitte zuerst eine Person wählen."
    # Person suchen: nur mit Zugang; ohne Qualifikation sind die Rollen mit Prüfen ausgegraut – mit einem Satz darunter.
    befund = s.tippen("#mf-person", "Platzhalter Hel")
    assert not befund, befund
    assert da(s, "document.querySelector('#mf-treffer:not([hidden]) button.mf-person')", 10), "Treffer"
    tippe(s, "#mf-treffer button.mf-person")
    assert da(s, "!document.getElementById('mf-gewaehlt').hidden", 5)
    assert "Platzhalter Helferin" in text(s, "#mf-gewaehlt")
    aus = s.js("[...document.querySelectorAll('#mf-rollen input')].filter((e) => e.disabled).map((e) => e.value)")
    assert aus == ["materialwart_pruefer", "pruefer", "extern"], aus
    assert text(s, "#mf-rollen-gruende") == f"„Materialwart und Prüfer“, „Prüfer“, „Externer Prüfer“: {OHNE_QUALI}"
    assert s.js("document.querySelector('#mf-rollen input[value=pruefer]').getAttribute('aria-describedby')") == "mf-rollen-gruende"
    assert s.js("document.getElementById('mf-pruefen').disabled")
    # „bis“ ohne Datum: Fehler am Feld, nichts geschickt.
    rolle_waehlen(s, "mf-vorlage", "fuehrungskraft")
    s.js("document.getElementById('mf-gueltig-bis').value = ''")
    tippe(s, '#mf-gueltig label:has(input[value="bis"])')
    vorher = len(u.protokoll)
    tippe(s, "#mf-erteilen")
    assert da(s, "document.getElementById('mf-gueltig-bis').getAttribute('aria-invalid') === 'true'", 5), "Fehler am Feld"
    assert text(s, "#mf-gueltig-bis-fehler") == "Bitte ein Datum angeben – oder „dauerhaft“."
    assert not anfragen(u, "POST", "/freigaben", vorher)
    # „dauerhaft“ als Führungskraft: die Rolle geht als lesen dauerhaft an die Schnittstelle.
    tippe(s, '#mf-gueltig label:has(input[value="dauerhaft"])')
    tippe(s, "#mf-erteilen")
    zeile = f'tr[data-person="{f}:{d["helferin"]}"]'
    assert da(s, f"document.querySelector('dialog[open] {zeile}')", 10), "neue Zeile"
    assert anfragen(u, "POST", f"/api/material/ordner/{f}/freigaben", vorher) == [f"/api/material/ordner/{f}/freigaben"]
    assert rechte_an(u, f, d["helferin"]) == [("lesen", None)]

    # Wer hier schon Rechte hat, steht beim Wählen mit „Rechte ändern“ als Textknopf da – der öffnet den Dialog.
    befund = s.tippen("#mf-person", "Platzhalter Les")
    assert not befund, befund
    assert da(s, "document.querySelector('#mf-treffer:not([hidden]) button.mf-person')", 10), "Treffer"
    tippe(s, "#mf-treffer button.mf-person")
    assert da(s, "!document.getElementById('mf-schon').hidden", 5)
    assert text(s, "#mf-schon") == "Platzhalter Leser hat hier schon: lesen (dauerhaft). Rechte ändern"
    assert s.js("document.querySelector('#mf-schon button').className") == "lnk"
    tippe(s, "#mf-schon button")
    assert unter_offen(s)
    assert gewaehlt(s, "mfp-rolle") == "fuehrungskraft"
    unter_zu(s)
    tippe(s, '#mf-gewaehlt [data-act="person-weg"]')


def freigaben_person(u, d, s):
    """Die Listen (eine Zeile je Person) und „Rechte ändern“ an F – Speichern ohne Änderung, Rollenwechsel mit
    Rückfrage, Ablehnung des Servers am Feld, Entziehen in der Zeile, die eigene Zeile."""
    f, pid, mid, wid = d["F"], u.ids["pruefer"], d["leser"], u.ids["materialwart"]
    start = len(u.protokoll)
    mf_oeffnen(s, f)
    from einfuehrung_browser import PASSWORT, mail
    w = u._anmelden(mail("materialwart"), PASSWORT)
    api = w.get(f"{API}/ordner/{f}/freigaben").json
    # Zähler zählen Personen (die Prüferin hat zwei Rechte, eine Zeile); geändert und entzogen wird je Person.
    zahl = s.js("+document.querySelector('dialog[open] details.mf-teil:not(.mf-neu) .mf-zahl').textContent")
    zeilen_ = s.js("[...document.querySelector('dialog[open] details.mf-teil:not(.mf-neu) table').querySelectorAll('tbody tr')]"
                   ".map((t) => t.dataset.person)")
    assert zahl == len(zeilen_) == len({x["konto"]["id"] for x in api["direkt"]}) < len(api["direkt"]), (zahl, zeilen_)
    assert f"{f}:{pid}" in zeilen_ and s.js("document.querySelectorAll('dialog[open] [data-zeile], .mf-tabelle [data-id]').length") == 0
    assert s.js(f"!!document.querySelector('[data-act=aendern][data-person=\"{f}:{pid}\"]') "
                f"&& !!document.querySelector('[data-act=entziehen][data-person=\"{f}:{pid}\"]')")
    # Die eigene Zeile des einzigen Verwalters: kein „Entziehen“, statt dessen wer helfen kann.
    eigen = f'tr[data-person="{f}:{wid}"]'
    assert s.js(f"!document.querySelector('{eigen} [data-act=entziehen]')")
    assert "Entziehen nur über die Material-Verwaltung" in text(s, f"{eigen} .mf-nur-pv")
    tippe(s, f'{eigen} [data-act="aendern"]')
    assert unter_offen(s)
    gr = text(s, "#mfp-rollen-gruende")
    assert "Herabsetzen und entziehen nur über die Material-Verwaltung" in gr and "Dir selbst vergibst du keine Prüffreigabe" in gr, gr
    assert gewaehlt(s, "mfp-rolle") == "materialwart"
    unter_zu(s)

    # „Rechte ändern“ der Prüferin: dieselben Karten, die Rolle zu den heutigen Rechten, Notiz offen (es gibt eine).
    knopf = f'[data-act="aendern"][data-person="{f}:{pid}"]'
    tippe(s, knopf)
    assert unter_offen(s)
    karten = s.js("[...document.querySelectorAll('#mfp-rollen .mf-vorlage')].map((k) => [k.querySelector('input').value, "
                  "k.querySelector('strong').textContent])")
    assert karten == ROLLEN_TITEL and text(s, "dialog.mf-unter h2") == "Rechte ändern", karten
    assert gewaehlt(s, "mfp-rolle") == "pruefer" and gewaehlt(s, "mfp-gueltig") == "dauerhaft"
    assert not sichtbar(s, "#mfp-einzeln") and not sichtbar(s, "#mfp-traegt")
    assert s.js("document.querySelector('dialog.mf-unter details.mf-notiz').open") and wert(s, "#mfp-notiz") == "Platzhalter Notiz"
    assert "Sehen nur Verwalter dieses Ordners und die Material-Verwaltung" in text(s, "dialog.mf-unter details.mf-notiz")
    # Ein Eintrag im Verlauf des Browsers: „Zurück“ schließt nur „Rechte ändern“.
    s.js("history.back()")
    assert da(s, "!document.querySelector('dialog.mf-unter')", 5) and s.js("!!document.querySelector('dialog[open] #mf-rollen')")
    # Speichern ohne Änderung schließt ohne Anfrage.
    tippe(s, knopf)
    assert unter_offen(s)
    vorher = len(u.protokoll)
    tippe(s, "#mfp-ok")
    assert da(s, "!document.querySelector('dialog.mf-unter')", 5) and not anfragen(u, "PUT", "/freigaben", vorher)
    # „Prüfer“ mit eigenem Ende: das Prüfen folgt dem Grundrecht (Hilfe), „Externer Prüfer“ bekommt den Vorschlag.
    tippe(s, knopf)
    assert unter_offen(s)
    datum_tippen(s, "#mfp-gueltig-bis", tag(100))
    assert gewaehlt(s, "mfp-gueltig") == "bis" and text(s, "#mfp-gueltig-hilfe") == PRUEFEN_FOLGT
    unter_zu(s)
    tippe(s, knopf)
    assert unter_offen(s)
    rolle_waehlen(s, "mfp-rolle", "extern")
    assert s.js("document.getElementById('mfp-gueltig').classList.contains('nur-bis')") and wert(s, "#mfp-gueltig-bis")
    assert text(s, "#mfp-gueltig-hilfe").startswith("Spätestens ")
    rolle_waehlen(s, "mfp-rolle", "fuehrungskraft")
    assert (gewaehlt(s, "mfp-gueltig"), wert(s, "#mfp-gueltig-bis")) == ("dauerhaft", "")
    # Ablehnung des Servers zum Ende (über 24 Monate) steht am Datumsfeld; alles bleibt, wie es war.
    rolle_waehlen(s, "mfp-rolle", "extern")
    datum_tippen(s, "#mfp-gueltig-bis", tag(800))
    vorher = len(u.protokoll)
    tippe(s, "#mfp-ok")
    bestaetigen_dlg(s, "„lesen“ von Übungskonto pruefer an Platzhalter Freigaben entziehen?")
    tippe(s, "dialog[open] #c-ok")
    assert da(s, "document.getElementById('mfp-gueltig-bis').getAttribute('aria-invalid') === 'true'", 10), "Fehler am Feld"
    assert "24 Monate" in text(s, "#mfp-gueltig-bis-fehler")
    # Die erwartete Ablehnung steht als 400 in der Konsole – nur sie wird aus den Fehlern genommen.
    s.sammeln()
    s.fehler[:] = [x for x in s.fehler if not ("400" in x and f"/freigaben/person/{pid}" in x)]
    assert anfragen(u, "PUT", "/freigaben/person/", vorher) == [f"/api/material/ordner/{f}/freigaben/person/{pid}"]
    assert rechte_an(u, f, pid) == [("lesen", None), ("pruefen", None)]
    unter_zu(s)
    # „Führungskraft“: Prüfen fällt weg – Rückfrage (nicht endgültig, ohne „Daran hängt …“ für die Prüffreigabe hier),
    # dann EINE Anfrage über den Endpunkt je Person.
    tippe(s, knopf)
    assert unter_offen(s)
    rolle_waehlen(s, "mfp-rolle", "fuehrungskraft")
    assert not sichtbar(s, "#mfp-traegt")
    vorher = len(u.protokoll)
    tippe(s, "#mfp-ok")
    r = bestaetigen_dlg(s, "„prüfen“ von Übungskonto pruefer an Platzhalter Freigaben entziehen?")
    assert "Daran hängt" not in r["text"] and r["okText"] == "Entziehen", r
    tippe(s, "dialog[open] #c-ok")
    assert da(s, "!document.querySelector('dialog.mf-unter')", 10)
    assert anfragen(u, "PUT", "/freigaben/", vorher) == [f"/api/material/ordner/{f}/freigaben/person/{pid}"]
    assert rechte_an(u, f, pid) == [("lesen", None)]
    # „Entziehen“ in der Zeile des Mitglieds: Rückfrage, dann alle Rechte der Person über denselben Endpunkt.
    assert da(s, f"document.querySelector('[data-act=entziehen][data-person=\"{f}:{mid}\"]')", 10)
    vorher = len(u.protokoll)
    tippe(s, f'[data-act="entziehen"][data-person="{f}:{mid}"]')
    bestaetigen_dlg(s, "„lesen“ von Platzhalter Leser an Platzhalter Freigaben entziehen?")
    tippe(s, "dialog[open] #c-ok")
    assert da(s, f"!document.querySelector('tr[data-person=\"{f}:{mid}\"]')", 10)
    assert anfragen(u, "PUT", "/freigaben/", vorher) == [f"/api/material/ordner/{f}/freigaben/person/{mid}"]
    assert rechte_an(u, f, mid) == []
    # Je Freigabe ändert und entzieht der Reiter nichts mehr (nur je Person).
    assert not [p for m, p, _ in u.protokoll[start:] if m in ("PUT", "DELETE") and p.startswith("/api/material/freigaben/")]


def freigaben_befristet(u, d, s):
    """F2: Der Materialwart verwaltet nur bis heute + 80 – „dauerhaft“ gibt es fürs Grundrecht nicht, ein Datum steht nur
    beim externen Prüfer; was weiter reicht als er, steht fest („Einzeln“, als Text); der Ablaufhinweis zählt Freigaben."""
    f2, pid, mid = d["F2"], u.ids["pruefer"], d["leser"]
    mf_oeffnen(s, f2)
    from einfuehrung_browser import PASSWORT, mail
    w = u._anmelden(mail("materialwart"), PASSWORT)
    n = w.get(f"{API}/ordner/{f2}/freigaben").json["laeuft_ab"]
    assert n >= 1 and text(s, "dialog[open] .mf-ablauf") == (
        f"{n} Freigabe{' läuft' if n == 1 else 'n laufen'} in den nächsten 30 Tagen ab."), text(s, "dialog[open] .mf-ablauf")
    eigen = f"Du verwaltest hier bis {fmt(tag(80))} – länger geht nicht."
    rolle_waehlen(s, "mf-vorlage", "fuehrungskraft")
    assert s.js("document.getElementById('mf-gueltig').classList.contains('nur-bis')")
    assert (gewaehlt(s, "mf-gueltig"), wert(s, "#mf-gueltig-bis"), text(s, "#mf-gueltig-hilfe")) == ("bis", "", eigen)
    rolle_waehlen(s, "mf-vorlage", "pruefer")
    assert text(s, "#mf-gueltig-hilfe") == f"{eigen} {PRUEFEN_FOLGT}"
    rolle_waehlen(s, "mf-vorlage", "extern")
    assert wert(s, "#mf-gueltig-bis") == fmt(tag(80))
    assert text(s, "#mf-gueltig-hilfe") == (f"Spätestens {fmt(tag(80))} – höchstens 24 Monate und nicht länger als deine "
                                            "eigene Verwalterfreigabe.")
    # Unter „Einzeln“ steht die Hilfe der Rollenzeile nicht da (die Zeile ist verborgen).
    rolle_waehlen(s, "mf-vorlage", "einzeln")
    assert not sichtbar(s, "#mf-gueltig-hilfe")
    # Die Prüferin liest hier dauerhaft (weiter als er): kein „Entziehen“, der Dialog öffnet in „Einzeln“ mit dem Recht
    # als Text, jede Rolle ausgegraut.
    assert s.js(f"!document.querySelector('[data-act=entziehen][data-person=\"{f2}:{pid}\"]')")
    tippe(s, f'[data-act="aendern"][data-person="{f2}:{pid}"]')
    assert unter_offen(s)
    assert gewaehlt(s, "mfp-rolle") == "einzeln" and sichtbar(s, "#mfp-einzeln")
    assert s.js("[...document.querySelectorAll('#mfp-rollen input')].filter((e) => !e.disabled).map((e) => e.value)") == ["einzeln"]
    assert "Ein Recht der Person reicht weiter als dein eigenes Verwalten" in text(s, "#mfp-rollen-gruende")
    assert text(s, "#mfp-einzeln .mfp-fest").startswith("lesen (dauerhaft) – ändern kann es nur")
    assert wert(s, "#mfp-pruefen-g-bis") == fmt(tag(30))
    unter_zu(s)
    # Der Leser liest bis heute + 20: „Führungskraft“, nur „bis“, das gespeicherte Ende im Feld.
    tippe(s, f'[data-act="aendern"][data-person="{f2}:{mid}"]')
    assert unter_offen(s)
    assert gewaehlt(s, "mfp-rolle") == "fuehrungskraft"
    assert s.js("document.getElementById('mfp-gueltig').classList.contains('nur-bis')")
    assert (wert(s, "#mfp-gueltig-bis"), text(s, "#mfp-gueltig-hilfe")) == (fmt(tag(20)), eigen)
    unter_zu(s)


def freigaben_mass(u, d, s, breite, touch):
    """Maße des Reiters: die Gültigkeit bricht um („bis“ und Feld zusammen), 44 px nur am Finger, die Karten am Telefon
    untereinander; Tippen ins Datumsfeld wählt „bis“. Dazu das Ordnerbild im Seitenkopf (96 px, am Telefon 64 px)."""
    f = d["F"]
    # Ordnerbild: im Seitenkopf vor der Titelgruppe, nicht in der Überschrift, nicht im Kasten darunter.
    s.oeffnen(f"/materialablage/ordner/{f}", warten=0.3)
    assert da(s, "document.querySelector('.page-head .mat-ordnerfoto') && document.querySelector('.mat-ordnertitel h1')", 15), \
        "Ordnerbild"
    s.js("document.querySelectorAll('dialog[open]').forEach((x) => x.close())")
    kopf = s.js("""(() => { const b = document.querySelector('.page-head .mat-ordnerfoto'), r = b.getBoundingClientRect();
      return { w: Math.round(r.width), h: Math.round(r.height), inH1: !!b.closest('h1'),
               vorn: !!(b.compareDocumentPosition(document.querySelector('.mat-ordnertitel')) & 4),
               kasten: document.querySelectorAll('.mat-ordnerkopf img').length }; })()""")
    soll = 64 if breite <= 600 else 96
    assert kopf == {"w": soll, "h": soll, "inH1": False, "vorn": True, "kasten": 0}, kopf
    mf_oeffnen(s, f)
    rolle_waehlen(s, "mf-vorlage", "pruefer")
    assert stil(s, "#mf-gueltig", "display", "flexWrap") == ["flex", "wrap"]
    # „bis“ und das Datumsfeld bleiben in einer Zeile beisammen (auch am Telefon, wo die Gruppe umbricht).
    bis = s.js("""(() => { const l = document.querySelector('#mf-gueltig .mf-bis label').getBoundingClientRect(),
      f = document.getElementById('mf-gueltig-bis').getBoundingClientRect();
      return [Math.abs((l.top + l.bottom) / 2 - (f.top + f.bottom) / 2) < 4, f.left >= l.right - 1]; })()""")
    assert bis == [True, True], bis
    links = s.js("[...new Set([...document.querySelectorAll('#mf-rollen .mf-vorlage')].map((k) => Math.round(k.getBoundingClientRect().left)))].length")
    if touch:
        for sel in ("#mf-rollen .mf-vorlage", "#mf-gueltig label.inline", "#mf-gueltig .mat-datum"):
            hoehen = s.js(f"[...document.querySelectorAll({json.dumps(sel)})].filter((e) => e.getClientRects().length)"
                          ".map((e) => Math.round(e.getBoundingClientRect().height))")
            assert hoehen and min(hoehen) >= 44, (sel, hoehen)
        if breite <= 600:
            assert links == 1, links                            # untereinander, kein Halbspaltenraster
        # Ein Tipp ins Datumsfeld wählt „bis“ (pointerdown), ohne Datum.
        assert gewaehlt(s, "mf-gueltig") == "dauerhaft"
        tippe(s, "#mf-gueltig-bis")
        assert gewaehlt(s, "mf-gueltig") == "bis"
    else:
        assert stil(s, "#mf-rollen .mf-vorlage", "minHeight") != ["44px"]
        assert stil(s, "#mf-gueltig label.inline", "minHeight") != ["44px"]
        assert links > 1, links                                 # nebeneinander, so viele hineinpassen


def freigaben_leitstelle(u, d, s):
    """Nutzerverwaltung (Plattform-Verwaltung, 1280 × 900): Material als Stufe mit Marken, das Häkchen „Prüfer“ hebt
    „kein Zugriff“ auf „Mitglied“, die Rückfrage beim einzigen Materialwart (Tabelle, Dialog, Deaktivieren, Löschen) mit
    dem Fokus danach, der Verlauf des Kontos erst beim Aufklappen, die Vorgabe neuer Konten. In der Seite des
    Materialwarts, angemeldet per Cookie als Plattform-Verwaltung (kein zweites Chromium); danach wieder als Materialwart."""
    from einfuehrung_browser import PASSWORT, mail, treiber
    wid, rid = u.ids["materialwart"], d["ruhend"]
    try:
        s.b.cookie("session", treiber().anmelden(u.basis, "admin@example.org", "geheim123"))
        s.oeffnen("/leitstelle", warten=0.5)
        assert da(s, f"document.querySelector('#users tr[data-id=\"{wid}\"] select[data-modul=material]')", 15), "Konten"
        seite = s.js("document.body.textContent")
        for alt in ("Produktkatalogpfleger", "Stufe aus Phase 1", "Spalte Material ist nur Anzeige"):
            assert alt not in seite, alt
        assert s.js("document.querySelectorAll('#u-mat-katalog, .u-mat-katalog').length") == 0
        # Material ist eine gewöhnliche Auswahl (keine Stufe „alles“, keine Marke „Katalog“).
        wahl = s.js(f"[...document.querySelector('#users tr[data-id=\"{wid}\"] select[data-modul=material]').options].map((o) => o.text)")
        assert wahl and "alles" not in " ".join(wahl).lower(), wahl
        assert "Katalog" not in s.js("[...document.querySelectorAll('#users td.recht[data-modul=material] .badge')].map((b) => b.textContent).join(' ')")
        # Marken an Material: ohne Stufe „wirkt nicht – kein Zugang“, dazu „1 Freigabe“.
        marken = text(s, f'#users tr[data-id="{rid}"] td.recht[data-modul=material] .recht-marken').replace("­", "")
        assert marken == "wirkt nicht – kein Zugang 1 Freigabe", marken

        # Tabelle: Material des einzigen Materialwarts auf „kein Zugriff“ – Rückfrage mit den Gliederungen, „Abbrechen“
        # grau vorn mit dem Fokus, „Trotzdem speichern“ rot ohne „danger“; danach der Fokus auf der neuen Auswahl.
        sel = f'#users tr[data-id="{wid}"] select[data-modul=material]'
        vorher = len(u.protokoll)
        assert not s.waehlen(sel, "0")
        r = bestaetigen_dlg(s, "ist der einzige Materialwart der Gliederung")
        assert "nur noch die Material-Verwaltung" in r["text"] and "Freigaben, Rolle „Materialwart“." in r["text"], r
        assert "„Platzhalter Freigaben“" in r["text"] and r["okText"] == "Trotzdem speichern", r
        assert s.js("document.activeElement.id") == "c-no"
        tippe(s, "dialog[open] #c-no")
        assert da(s, f"document.activeElement && document.activeElement.matches({json.dumps(sel)})", 5), \
            s.js("document.activeElement.outerHTML.slice(0, 120)")
        assert wert(s, sel) == "1" and not anfragen(u, "PUT", f"/api/admin/users/{wid}", vorher)
        assert s.verlauf_ruhig(), s.js("JSON.stringify(history.state)")
        assert u.sql("SELECT recht_material FROM users WHERE id = ?", (wid,))[0]["recht_material"] == 1

        # Dialog „Bearbeiten“: Material „kein Zugriff“ und Deaktivieren fragen ebenso; nach dem Abbrechen steht der Fokus
        # auf „Speichern“. Der Verlauf lädt erst beim Aufklappen.
        tippe(s, f'#users tr[data-id="{wid}"] [data-act="edit"]')
        assert da(s, "document.querySelector('dialog[open] #u-save')", 10)
        v = s.js("""(() => { const v = document.getElementById('u-verlauf'); const sum = v.querySelector('summary');
          return { offen: v.open, titel: sum.firstChild.textContent.trim(), info: !!sum.querySelector('button') }; })()""")
        assert v == {"offen": False, "titel": "Verlauf (Materialablage)", "info": True}, v
        assert not anfragen(u, "GET", f"/api/admin/users/{wid}/journal")
        s.js("document.querySelector('#u-verlauf summary').click()")
        assert da(s, "document.querySelector('#u-verlauf-liste table, #u-verlauf-liste .leerzustand')", 10), "Verlauf"
        assert anfragen(u, "GET", f"/api/admin/users/{wid}/journal") == [f"/api/admin/users/{wid}/journal"]
        for aenderung in ("document.getElementById('u-r-material').value = '0'",
                          "document.getElementById('u-active').checked = false"):
            s.js("document.getElementById('u-r-material').value = '1'; document.getElementById('u-active').checked = true")
            s.js(aenderung)
            vorher = len(u.protokoll)
            tippe(s, "dialog[open] #u-save")
            bestaetigen_dlg(s, "ist der einzige Materialwart")
            tippe(s, "dialog[open] #c-no")
            assert da(s, "document.activeElement && document.activeElement.id === 'u-save'", 5), \
                s.js("document.activeElement.outerHTML.slice(0, 120)")
            assert s.js("!!document.querySelector('dialog[open] #u-save')")
            assert not anfragen(u, "PUT", f"/api/admin/users/{wid}", vorher)
        alle_zu(s)
        # Löschen nennt dieselbe Folge (ohne zu löschen).
        s.js(f"document.querySelector('#users tr[data-id=\"{wid}\"] [data-act=delete]').click()")
        assert da(s, "document.querySelector('dialog[open] #u-folgen .notice')", 10), "Folgen"
        folgen = text(s, "dialog[open] #u-folgen")
        assert "ist der einzige Materialwart" in folgen and "nur noch die Material-Verwaltung" in folgen, folgen
        tippe(s, "dialog[open] #c-no")              # Rückfrage nach S.confirm (UI/UX-Audit 11.12.2026, LS-07)
        alle_zu(s)

        # Häkchen „Prüfer“ bei Material „kein Zugriff“: Material springt auf „Mitglied“, mit Hinweis; die Zeile zur
        # Urkundennummer nennt nur den Zustand – „trägt der Prüfer selbst in seinem Profil ein“ steht einmal (im „i“).
        tippe(s, f'#users tr[data-id="{rid}"] [data-act="edit"]')
        assert da(s, "document.querySelector('dialog[open] #u-mat-pruefer')", 10)
        assert wert(s, "#u-r-material") == "0" and not sichtbar(s, ".mat-stufe-auto")
        tippe(s, 'dialog[open] label:has(> #u-mat-pruefer)')
        assert wert(s, "#u-r-material") == "1" and sichtbar(s, ".mat-stufe-auto")
        assert text(s, ".mat-stufe-auto").startswith("Materialablage steht jetzt auf „Mitglied“")
        assert text(s, "dialog[open] .mat-urkunde") == "Urkundennummer: noch keine – solange darf er nicht prüfen."
        assert s.js("document.querySelector('dialog[open]').innerHTML.split('trägt der Prüfer selbst in seinem Profil ein').length") == 2
        # Hin und Her der Verwaltung: Material überdeckt – kein Hinweis; zurück – die Hebung bleibt bzw. kommt.
        tippe(s, 'dialog[open] label:has(> #u-mat-pruefer)')
        assert not s.waehlen("#u-r-material", "0")
        assert not s.waehlen("#u-r-verwaltung", "3")
        tippe(s, 'dialog[open] label:has(> #u-mat-pruefer)')
        assert s.js("document.getElementById('u-r-material').disabled") and not sichtbar(s, ".mat-stufe-auto")
        assert not s.waehlen("#u-r-verwaltung", "0")
        assert wert(s, "#u-r-material") == "1" and sichtbar(s, ".mat-stufe-auto")
        # Ausdrücklich „kein Zugriff“ bleibt – das Häkchen wirkt dann nur nicht.
        assert not s.waehlen("#u-r-material", "0")
        assert not sichtbar(s, ".mat-stufe-auto") and wert(s, "#u-r-material") == "0"
        alle_zu(s)

        # „Konto anlegen“: Vorgabe Materialablage „Mitglied“, sonst nichts (wie auth.VORGABE_NEU).
        tippe(s, "#btn-new-user")
        assert da(s, "document.querySelector('dialog[open] #u-r-material')", 10)
        vorgabe = s.js("Object.fromEntries(['karte', 'wiki', 'pruefungen', 'material', 'verwaltung']"
                       ".map((k) => [k, +document.getElementById('u-r-' + k).value]))")
        assert vorgabe == {"karte": 0, "wiki": 0, "pruefungen": 0, "material": 1, "verwaltung": 0}, vorgabe
        alle_zu(s)
    finally:
        s.b.cookie("session", treiber().anmelden(u.basis, mail("materialwart"), PASSWORT))


# --- 6. Katalog (Funktion „katalog“, Plan „Tests nach Funktion“, Teil A) ---------------------------------------------------
# Ersetzt (Grundsatz 3) die Quelltext-Vergleiche aus test_material_beschreibung.py (test_oberflaeche_statisch,
# test_bemerkung_heisst_so, test_regel_gleich_in_material_js), test_material_bestandteile.py::test_oberflaeche_statisch und
# test_material_produktwechsel.py::test_oberflaeche_statisch. Die Schnittstelle prüft test_mat_katalog.py.

LANG_BEMERKUNG = ("Platzhalter für eine ältere, lange Bemerkung aus der Zeit vor der Grenze von achtzig Zeichen, mit "
                  "mehreren Sätzen.\nZweite Zeile des Platzhalters.")
TEILE = [{"bezeichnung": "Platzhalter Teil A", "anzahl": 2}, {"bezeichnung": "Platzhalter Teil B", "anzahl": 1},
         {"bezeichnung": "Platzhalter Teil C", "anzahl": 1}]


def katalog_aufbauen(u, d):
    """„Platzhalter Katalog“ (Materialwart verwaltet, Prüfer liest und prüft) und „Platzhalter Katalog fremd“ (ohne Freigabe
    für den Materialwart). Im Katalog unter Karabiner: „Platzhalter Zusatz“ (Bemerkung „Screwlock“), „Platzhalter Lang“
    (eine ältere, lange Bemerkung – per SQL wie vor der Grenze) und „Platzhalter Teile“ (Bestandteile A ×2, B, C). Artikel:
    ein HMS Beta für den Produktwechsel, einer mit offenem Entwurf, ein „Platzhalter Zusatz“ (auch einer in der fremden
    Gliederung), ein „Platzhalter Teile“ in einer offenen Prüfung; eine offene Produktmeldung mit Bemerkung."""
    from einfuehrung_browser import PASSWORT, mail
    ids = d["ids"]
    p = u._anmelden(mail("pruefer"), PASSWORT)
    kg = {}
    for name in ("Platzhalter Katalog", "Platzhalter Katalog fremd"):
        r = u.adm.post(f"{API}/ordner", json={"name": name, "kind": "gliederung"})
        assert r.status_code == 201, r.get_json()
        kg[name] = r.json["ordner"]["id"]
    d["kg"] = kg["Platzhalter Katalog"]
    freigeben(u.adm, d["kg"], u.ids["materialwart"], "verwalten")
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, d["kg"], u.ids["pruefer"], recht)

    def produkt(modell, nr, **mehr):
        r = u.adm.post(f"{API}/produkte", json=dict({"category_id": ids["karabiner"], "manufacturer": "Testwerk", "model": modell,
                                                     "article_no": nr, "material_kind": "metall_hardware",
                                                     "interval_months": 12}, **mehr))
        assert r.status_code == 201, r.get_json()
        return r.json["produkt"]["id"]
    d["p_zusatz"] = produkt("Platzhalter Zusatz", "PH-ZU-1", description="Screwlock")
    d["p_lang"] = produkt("Platzhalter Lang", "PH-LA-1")
    u.sql("UPDATE mat_product SET description = ? WHERE id = ?", (LANG_BEMERKUNG, d["p_lang"]))
    d["p_teile"] = produkt("Platzhalter Teile", "PH-TE-1", bestandteile=TEILE)
    d["kat_wechsel"] = neuer_artikel(u.adm, ids["hms"], d["kg"], serial_no="PH-KAT-W")["id"]
    d["kat_entwurf"] = neuer_artikel(u.adm, ids["hms"], d["kg"], serial_no="PH-KAT-E")["id"]
    d["kat_zusatz"] = neuer_artikel(u.adm, d["p_zusatz"], d["kg"], serial_no="PH-KAT-Z")["id"]
    neuer_artikel(u.adm, d["p_zusatz"], kg["Platzhalter Katalog fremd"], serial_no="PH-KAT-FREMD")
    d["kat_teile"] = neuer_artikel(u.adm, d["p_teile"], d["kg"], serial_no="PH-KAT-T")["id"]
    for iid in (d["kat_entwurf"], d["kat_teile"]):
        r = starten(p, iid)
        assert r.status_code == 201, r.get_json()
    d["kat_teile_pid"] = r.json["pruefung"]["id"]
    r = u.adm.post(f"{API}/meldungen", headers=H, json={"manufacturer": "Meldewerk", "model": "Platzhalter Gemeldet",
                                                        "note": "Platzhalter Hinweis des Melders", "folder_id": d["kg"]})
    assert r.status_code == 201, r.get_json()
    d["kat_meldung"] = r.json["meldung"]["id"]


def als(u, s, rolle):
    """Rollenwechsel im Browser: mat_welt.als (wartet dort auch auf späte Antworten der vorigen Seite)."""
    from mat_welt import als as wechseln
    wechseln(u, s, rolle)


def anfragen_seit(u, von, methode, teil):
    return [p for m, p, _ in u.protokoll[von:] if m == methode and teil in p]


def text_von(s, sel):
    return s.js(f"(document.querySelector({json.dumps(sel)}) || {{}}).textContent?.replace(/\\s+/g, ' ').trim() ?? null")


def stil_von(s, sel, *namen):
    return s.js(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); if (!e) return null; const c = getComputedStyle(e); "
                f"return {json.dumps(list(namen))}.map((n) => c.getPropertyValue(n)); }})()")


def katalog_regel(u, d, s):
    # Ersetzt test_material_beschreibung.py::test_regel_gleich_in_material_js (Node.js mit einem Ausschnitt aus material.js)
    # und die Konstanten aus ::test_oberflaeche_statisch: window.MatProdukt in der Seite liefert dasselbe wie der Server.
    from app.material.services import katalog
    als(u, s, "matverwaltung")
    vorbereiten(s, "/materialablage/katalog", "#kat-q")
    assert s.js("['name', 'nameHtml', 'zusatzHtml', 'zusatz', 'max', 'artNr'].every((n) => n in window.MatProdukt)")
    assert s.js("window.MatProdukt.max") == katalog.BESCHREIBUNG_MAX == 80
    faelle = [["D Classic", ""], ["D Classic", None], ["D Classic", "Screwlock"], ["D Classic | Screwlock", ""],
              ["D Classic | Screwlock", " screwlock "], ["D Classic | Screwlock", "Twistlock"],
              ["D Classic", "Screw\n  lock\tAlu"], ["A | B | C", ""], ["| Nur", ""], ["A |", "x"], ["A||B", ""],
              ["D Test", LANG_BEMERKUNG], ["D Test | Screwlock", LANG_BEMERKUNG], ["D <b>", 'a&b "c"'], ["D", "y" * 84]]
    aus = s.js(f"""{json.dumps(faelle)}.map(([m, b]) => {{ const p = {{ manufacturer: "Testwerk", model: m, description: b }};
      return [window.MatProdukt.name(p), window.MatProdukt.nameHtml(p), window.MatProdukt.zusatzHtml(p)]; }})""")
    zeichen = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}

    def escape(t):                                     # wie esc in common.js
        return re.sub("[&<>\"']", lambda m: zeichen[m[0]], t)
    for (modell, beschr), (text, name_html, zusatz_html) in zip(faelle, aus):
        p = {"manufacturer": "Testwerk", "model": modell, "description": beschr}
        name, zusatz = katalog.produkt_teile(p)
        assert text == katalog.produktname(p) and "|" not in text, (modell, beschr, text)
        assert name_html == escape(name), (modell, name_html)
        if zusatz:
            assert zusatz_html.startswith(' <span class="muted mat-zusatz"') and zusatz_html.endswith(
                f">{escape(zusatz)}</span>"), (modell, zusatz_html)
            assert ("title=" in zusatz_html) == (beschr == LANG_BEMERKUNG or len(beschr or "") > 80), zusatz_html
        else:
            assert zusatz_html == "", (modell, zusatz_html)
    assert s.js("window.MatProdukt.artNr('PH-1')").count("mat-ganz") == 1


def katalog_bemerkung(u, d, s):
    # Ersetzt test_material_beschreibung.py::test_oberflaeche_statisch und den Teil der Oberfläche aus
    # ::test_bemerkung_heisst_so: Name und grauer Zusatz in Katalogliste, Produktseite, Artikelliste, Produktsuche,
    # Vorschlägen, Steckbrief und Hinweis „Schon vergeben“; das Feld „Bemerkung“ im Produktdialog (einzeilig, Höchstlänge,
    # Hilfe, Hinweis „Bitte kürzen“, Meldung ohne Anfrage), Journal und Platzhalter mit „Bemerkung“, Ordner und Rückruf
    # weiter mit „Beschreibung“.
    from app.material.services import katalog
    zid, lid = d["p_zusatz"], d["p_lang"]
    # Katalogliste (F20): Name (in der Kategorie ohne Hersteller) und Bemerkung fett im roten Link, dann grau die
    # Artikelnummer; nirgends ein Strich.
    vorbereiten(s, f"/materialablage/katalog?kategorie={d['ids']['karabiner']}", f'a[href="/materialablage/katalog/produkt/{zid}"]')
    link = f'a[href="/materialablage/katalog/produkt/{zid}"]'
    assert text_von(s, f"{link} strong") == "Platzhalter Zusatz Screwlock", text_von(s, f"{link} strong")
    assert s.js(f"document.querySelector('{link}').nextElementSibling.textContent.trim()").endswith("PH-ZU-1")
    assert s.js(f"document.querySelector('{link}').nextElementSibling.classList.contains('muted')")
    name_farbe = stil_von(s, f"{link} strong", "color")
    variante = s.js(f"(() => {{ const e = [...document.querySelectorAll('{link} strong *')].find((x) => x.textContent.includes('Screwlock'));"
                    " return e ? getComputedStyle(e).color : null; })()")
    assert variante == name_farbe[0], (variante, name_farbe)          # so sichtbar wie der Name, nicht grau
    assert "|" not in text_von(s, "#mat-inhalt")
    # Katalogsuche: der volle Text mit „Bemerkung“ (als Name; der Platzhalter kürzt sich nach der Breite der Seite).
    voll = "Produkte suchen: Hersteller, Modell, Bemerkung, Artikelnummer, Norm"
    assert s.js("document.querySelector('#kat-q').getAttribute('aria-label')") == voll
    assert s.js("document.querySelector('#kat-q').placeholder") in (voll, "Hersteller, Modell, Art.-Nr., Norm")
    muted = stil_von(s, f"{link} + .muted", "color")[0]
    # Produktseite mit älterer, langer Bemerkung: in der Überschrift gekürzt mit dem vollen Text im title, so sichtbar wie
    # der Name (F20); darunter die ganze Bemerkung mit Hinweis.
    vorbereiten(s, f"/materialablage/katalog/produkt/{lid}", "main h1")
    z = katalog.zusatz("Platzhalter Lang", LANG_BEMERKUNG)
    assert text_von(s, "main h1 .mat-variante") == z and z.endswith("…")
    assert s.js("document.querySelector('main h1 .mat-variante').title") == " ".join(LANG_BEMERKUNG.split())
    assert stil_von(s, "main h1 .mat-variante", "font-weight", "color") == stil_von(s, "main h1", "font-weight", "color")
    dl = text_von(s, "dl.mat-daten")
    assert "Bemerkung" in dl and "Länger als 80 Zeichen, in der Überschrift gekürzt" in dl, dl
    # Artikelnummer als ein Stück (bricht nicht am Bindestrich): inline-block, höchstens so breit wie die Zeile.
    assert stil_von(s, "dl.mat-daten .mat-ganz", "display", "max-width") == ["inline-block", "100%"]
    # Dialog „Bearbeiten“: ein einzeiliges Feld „Bemerkung“ mit Höchstlänge und Hilfe; die alte, lange steht mit „Bitte
    # kürzen“ darüber; Speichern ohne Kürzen meldet es, ohne zu senden; gekürzt geht es, das Journal sagt „Bemerkung“.
    klick(s, 'main [data-act="bearbeiten"]')
    assert s.warte("!!document.querySelector('dialog[open] #pd-desc')"), "Produktdialog öffnet nicht"
    feld = "dialog[open] #pd-desc"
    assert s.js(f"document.querySelector('{feld}').tagName + ':' + document.querySelector('{feld}').type") == "INPUT:text"
    assert s.js(f"document.querySelector('{feld}').maxLength") == katalog.BESCHREIBUNG_MAX
    assert text_von(s, "dialog[open] label[for=pd-desc]") == "Bemerkung", text_von(s, "dialog[open] label[for=pd-desc]")
    assert text_von(s, "dialog[open] #pd-desc-hilfe") == "Kurzer Zusatz hinter dem Namen, z. B. die Verschlussart.", text_von(s, "dialog[open] #pd-desc-hilfe")
    alt = text_von(s, "dialog[open] #pd-desc-alt")
    assert alt.startswith("Bitte kürzen:") and f"Die bisherige Bemerkung hat {len(LANG_BEMERKUNG)} Zeichen" in alt, alt
    assert "Beschreibung" not in text_von(s, "dialog[open]")
    von = len(u.protokoll)
    klick(s, "dialog[open] #pd-ok")
    assert s.warte("(document.querySelector('#toast') || {}).textContent?.includes('Bitte kürzen')"), text_von(s, "#toast")
    laenge = len(" ".join(LANG_BEMERKUNG.split()))
    assert text_von(s, "#toast") == (f"Die Bemerkung ist ein kurzer Zusatz hinter dem Namen – höchstens 80 Zeichen, hier "
                                     f"sind es {laenge}. Bitte kürzen.")
    assert not anfragen_seit(u, von, "PUT", f"/produkte/{lid}")
    s.js(f"(() => {{ const f = document.querySelector('{feld}'); f.value = 'Platzhalter kurz'; f.dispatchEvent(new Event('input', {{ bubbles: true }})); }})()")
    klick(s, "dialog[open] #pd-ok")
    assert s.warte("!document.querySelector('dialog[open]')", 15), text_von(s, "#toast")
    assert u.sql("SELECT description FROM mat_product WHERE id = ?", (lid,))[0]["description"] == "Platzhalter kurz"
    assert s.warte("document.querySelector('main h1').textContent.includes('Platzhalter kurz')")
    journal = s.js("[...document.querySelectorAll('main section h2')].find((h) => h.textContent.trim() === 'Journal').parentElement.textContent")
    assert "Bemerkung" in journal and "Beschreibung" not in journal, journal
    # Menü „Mehr“ der Produktseite: „Als Variante kopieren“ mit Satz; „Rückruf anlegen“ – dort weiter „Beschreibung“.
    klick(s, "main details.mat-menue > summary")
    menue = text_von(s, "main .mat-menue")
    assert "Als Variante kopieren" in menue and "Neues Produkt mit diesen Stammdaten." in menue, menue
    assert s.js("!document.querySelector('main .btn-row > [data-act=\"variante\"]')")         # nicht als eigener Knopf
    klick(s, 'main [data-act="rr-neu"]')
    assert s.warte("!!document.querySelector('dialog[open] #rr-text')"), "Rückrufdialog öffnet nicht"
    assert s.js("document.querySelector('dialog[open] #rr-text').placeholder") == "Beschreibung und Empfehlung des Herstellers"
    klick(s, "dialog[open] [data-close]")
    # Hinweis „Schon vergeben“ im Dialog „Produkt anlegen“: der Name im Link, der Zusatz grau dahinter, außerhalb.
    vorbereiten(s, f"/materialablage/katalog?kategorie={d['ids']['karabiner']}", '[data-act="produkt-neu"]')
    klick(s, '[data-act="produkt-neu"]')
    assert s.warte("!!document.querySelector('dialog[open] #pd-art')"), "Produktdialog öffnet nicht"
    s.js("(() => { for (const [id, v] of [['pd-her', 'Testwerk'], ['pd-art', 'PH-ZU-1']]) { const f = document.querySelector("
         "'dialog[open] #' + id); f.value = v; f.dispatchEvent(new Event('input', { bubbles: true })); "
         "f.dispatchEvent(new Event('change', { bubbles: true })); } })()")
    assert s.warte("!!document.querySelector('dialog[open] .mat-warn a')"), text_von(s, "dialog[open]")
    assert text_von(s, "dialog[open] .mat-warn a") == "Testwerk Platzhalter Zusatz", text_von(s, "dialog[open] .mat-warn a")
    assert s.js("document.querySelector('dialog[open] .mat-warn a').nextElementSibling.textContent.trim()") == "Screwlock"
    assert s.js("document.querySelector('dialog[open] .mat-warn a').nextElementSibling.classList.contains('mat-zusatz')")
    klick(s, "dialog[open] [data-close]")
    # Produkt aus einer Meldung: die Bemerkung der Meldung heißt dort „Bemerkung des Melders“.
    vorbereiten(s, "/materialablage/katalog/meldungen", f'[data-act="anlegen"][data-id="{d["kat_meldung"]}"]')
    klick(s, f'[data-act="anlegen"][data-id="{d["kat_meldung"]}"]')
    assert s.warte("!!document.querySelector('dialog[open] #pd-desc')"), "Dialog „Produkt anlegen“ öffnet nicht"
    kasten = text_von(s, "dialog[open] .mat-meldekasten")
    assert "Bemerkung des Melders" in kasten and "Platzhalter Hinweis des Melders" in kasten, kasten
    assert text_von(s, "dialog[open] label[for=pd-desc]") == "Bemerkung", text_von(s, "dialog[open] label[for=pd-desc]")
    klick(s, "dialog[open] [data-close]")
    # Als Materialwart: Artikelliste (Name als Link, Zusatz und Nummer grau dahinter), Ordnerdialog mit „Beschreibung“,
    # Produktsuche beim Anlegen, Vorschläge des Suchfelds und Steckbrief außerhalb des Bereichs.
    als(u, s, "materialwart")
    vorbereiten(s, f"/materialablage/ordner/{d['kg']}")
    zeile = f'tr[data-id="{d["kat_zusatz"]}"]'
    assert text_von(s, f"{zeile} a.mat-produktname") == "Platzhalter Zusatz", text_von(s, f"{zeile} a.mat-produktname")
    assert s.js(f"document.querySelector('{zeile} a.mat-produktname').nextElementSibling.textContent.trim()") == "Screwlock"
    assert stil_von(s, f"{zeile} .mat-zusatz", "font-weight")[0] == "400"
    assert s.js(f"!document.querySelector('{zeile} .mat-zusatz').closest('a, strong')")
    # Kategorie über dem Hersteller, wenn die Seite 900–979 px breit ist (@container mat-seite): Spalte weg, Zusatz da.
    for breite, spalte, zusatz in ((940, "none", "block"), (1000, "table-cell", "none")):
        # Breite des Inhalts (der Container misst ohne Innenabstand).
        s.js(f"(() => {{ const m = document.querySelector('#mat'), c = getComputedStyle(m); m.style.width = "
             f"({breite} + parseFloat(c.paddingLeft) + parseFloat(c.paddingRight) + parseFloat(c.borderLeftWidth) "
             f"+ parseFloat(c.borderRightWidth)) + 'px'; }})()")
        s.b.warten(0.1)
        assert stil_von(s, f"{zeile} td[data-l=Kategorie]", "display")[0] == spalte, breite
        assert stil_von(s, f"{zeile} .mat-kat-zusatz", "display")[0] == zusatz, breite
    s.js("document.querySelector('#mat').style.width = ''")
    s.oeffnen(f"/materialablage/ordner/{d['kg']}?freigaben", warten=0.3)          # „Ordner bearbeiten“
    assert s.warte("!!document.querySelector('dialog[open] #od-desc')"), "Ordnerdialog öffnet nicht"
    assert text_von(s, "dialog[open] label[for=od-desc]") == "Beschreibung", text_von(s, "dialog[open] label[for=od-desc]")
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close())")
    vorbereiten(s, f"/materialablage/artikel/neu?ordner={d['kg']}", "#an-sn")
    assert s.js("document.querySelector('#an-q').placeholder") == "Hersteller, Modell, Bemerkung, Artikelnummer …"
    befund = s.tippen("#an-q", "Platzhalter Zusatz")
    assert not befund, befund
    treffer = "main .mat-treffer strong"
    assert s.warte(f"[...document.querySelectorAll('{treffer}')].some((e) => e.textContent.trim() === 'Testwerk Platzhalter Zusatz')"), \
        text_von(s, "main .mat-treffer")
    folge = s.js(f"(() => {{ const e = [...document.querySelectorAll('{treffer}')].find((x) => x.textContent.trim() === "
                 "'Testwerk Platzhalter Zusatz'); const z = e.nextElementSibling; return [z.className, z.textContent.trim(), "
                 "z.nextElementSibling ? z.nextElementSibling.textContent.trim() : null, getComputedStyle(z).fontWeight, "
                 "getComputedStyle(z).color]; })()")
    assert folge[:3] == ["muted mat-zusatz", "Screwlock", "PH-ZU-1"] and folge[3] == "400", folge
    assert folge[4] == muted, (folge, muted)                       # grau wie die Artikelnummer in der Katalogliste
    feld_neu(s, "PH-KAT-Z")
    assert s.warte("!!document.querySelector('#mat-vorschlaege .mv-produkt .mat-zusatz')"), text(s, "#mat-vorschlaege")
    assert text(s, "#mat-vorschlaege .mv-produkt .mat-zusatz") == "Screwlock"
    feld_neu(s, "PH-KAT-FREMD")
    assert s.warte("!!document.querySelector('#mat-vorschlaege .mv-global button')"), text(s, "#mat-vorschlaege")
    klick(s, "#mat-vorschlaege .mv-global button")
    assert s.warte("!!document.querySelector('dialog[open] #mg-ok')"), "Rückfrage fehlt"
    klick(s, "dialog[open] #mg-ok")
    assert s.warte("!!document.querySelector('#mat-vorschlaege .mg-produkt')"), text(s, "#mat-vorschlaege")
    assert text(s, "#mat-vorschlaege .mg-produkt .mat-zusatz") == "Screwlock"
    assert "PH-ZU-1" in text(s, "#mat-vorschlaege .mg-produkt .mat-ganz")
    s.taste()
    # Im Rückruf-Kasten der Übersicht (hellroter Grund) ist der graue Zusatz dunkler – sonst unter WCAG AA (4,5:1).
    s.js("(() => { const k = document.createElement('div'); k.className = 'mat-rr-kasten'; k.id = 'probe-rr'; "
         "k.innerHTML = '<span class=\"muted mat-zusatz\">Probe</span>'; document.querySelector('main').append(k); "
         "const z = document.createElement('span'); z.className = 'muted mat-zusatz'; z.id = 'probe-zusatz'; "
         "document.querySelector('main').append(z); })()")
    farben = s.js("""(() => { const rgb = (t) => t.match(/[\\d.]+/g).slice(0, 3).map(Number);
      const lum = (c) => { const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      const vorne = rgb(getComputedStyle(document.querySelector('#probe-rr .mat-zusatz')).color);
      const grund = rgb(getComputedStyle(document.querySelector('#probe-rr')).backgroundColor);
      const [a, b] = [lum(vorne), lum(grund)].sort((x, y) => y - x);
      return [getComputedStyle(document.querySelector('#probe-rr .mat-zusatz')).color,
              getComputedStyle(document.querySelector('#probe-zusatz')).color, (a + 0.05) / (b + 0.05)]; })()""")
    assert farben[0] != farben[1] and farben[2] >= 4.5, farben
    s.js("document.querySelectorAll('#probe-rr, #probe-zusatz').forEach((e) => e.remove())")


def katalog_bestandteile(u, d, s):
    # Ersetzt test_material_bestandteile.py::test_oberflaeche_statisch (Entscheidung 9: die Pfeile als Ablauf): Abschnitt
    # „Bestandteile“ mit „Bestandteile bearbeiten“ öffnet den Reiter „Bestandteile“; Pfeile und ✕ je Position (oben kein
    # „hoch“, unten kein „runter“); „runter“ tauscht, Speichern schickt die neue Reihenfolge. In der Prüfung: Gruppe
    # „Bestandteile“, die Bemerkung mit Label vor den Seriennummern, Hinweis bei doppelter Nummer.
    als(u, s, "matverwaltung")
    pid = d["p_teile"]
    vorbereiten(s, f"/materialablage/katalog/produkt/{pid}", '[data-act="stueckliste"]')
    assert text_von(s, '[data-act="stueckliste"]') == "Bestandteile bearbeiten", text_von(s, '[data-act="stueckliste"]')
    klick(s, '[data-act="stueckliste"]')
    assert s.warte("!!document.querySelector('dialog[open] .mat-bt')"), "Reiter „Bestandteile“ öffnet nicht"
    assert s.js("document.querySelector('dialog[open] #pd-reiter-bestandteile').getAttribute('aria-selected')") == "true"
    aus = s.js("[...document.querySelectorAll('dialog[open] .mat-bt')].map((f) => [f.querySelector('[data-bt=hoch]').disabled, "
               "f.querySelector('[data-bt=runter]').disabled, !!f.querySelector('[data-bt=weg]'), f.querySelector('.bt-bez').value])")
    assert aus == [[True, False, True, "Platzhalter Teil A"], [False, False, True, "Platzhalter Teil B"],
                   [False, True, True, "Platzhalter Teil C"]], aus
    assert s.js("document.querySelector('dialog[open] [data-bt=hoch][data-i=\"1\"]').getAttribute('aria-label')") == "Position 2 nach oben"
    klick(s, 'dialog[open] [data-bt="runter"][data-i="0"]')
    assert s.js("[...document.querySelectorAll('dialog[open] .bt-bez')].map((f) => f.value)") == [
        "Platzhalter Teil B", "Platzhalter Teil A", "Platzhalter Teil C"]
    assert s.js("document.activeElement.matches('[data-bt=\"runter\"][data-i=\"1\"]')")          # der Fokus wandert mit
    klick(s, 'dialog[open] [data-bt="hoch"][data-i="2"]')
    von = len(u.protokoll)
    klick(s, "dialog[open] #pd-ok")
    assert s.warte("!document.querySelector('dialog[open]')", 15), text_von(s, "#toast")
    assert anfragen_seit(u, von, "PUT", f"/produkte/{pid}/bestandteile")
    reihe = [z["bezeichnung"] for z in u.sql("SELECT bezeichnung FROM mat_product_component WHERE set_product_id = ? "
                                              "ORDER BY position", (pid,))]
    assert reihe == ["Platzhalter Teil B", "Platzhalter Teil C", "Platzhalter Teil A"], reihe
    # Prüfung eines Artikels davon (als Prüfer): Gruppe „Bestandteile“, je Zeile die Bemerkung mit Label vor den Nummern.
    als(u, s, "pruefer")
    s.oeffnen(f"/materialablage/pruefung/{d['kat_teile_pid']}", warten=0.5)
    # Einmal (unter Last, --geaendert am 09.12.2026) blieb das Feld aus, allein grün – die Meldung nennt jetzt Seite,
    # Inhalt und Fehler der Seite.
    assert s.warte("!!document.querySelector('.mat-punkt-nummern')"), (
        "Prüfung ohne Seriennummern der Bestandteile", s.js("location.href"), (text_von(s, "main") or "")[:800],
        (s.sammeln(), s.fehler)[1])
    koepfe = s.js("[...document.querySelectorAll('.mat-gruppenkopf')].map((e) => e.textContent.replace(/\\s+/g, ' ').trim())")
    from app.material.services import stueckliste
    assert any(k.startswith(stueckliste.BESTANDTEIL_GRUPPE) for k in koepfe), koepfe
    lage = s.js("""[...document.querySelectorAll('.mat-punkt-nummern')].map((f) => { const l = f.closest('.mat-punkt').querySelector('.mat-pnotiz-label');
      return l ? [Boolean(l.compareDocumentPosition(f) & Node.DOCUMENT_POSITION_FOLLOWING), l.textContent.trim()] : null; })""")
    assert lage and all(x and x[0] and x[1] == "Bemerkung" for x in lage), lage
    felder = s.js("[...document.querySelectorAll('.mat-pnummer')].filter((f) => f.dataset.name.startsWith('Platzhalter Teil A')).map((f) => '#' + f.id)")
    assert len(felder) == 2, felder
    von = len(u.protokoll)
    punkte = f"/pruefungen/{d['kat_teile_pid']}/punkte/"

    def gespeichert(n):                                # gespeichert wird beim Verlassen des Feldes („change“)
        s.js("document.activeElement.blur()")
        for _ in range(50):
            if len(anfragen_seit(u, von, "PUT", punkte)) >= n:
                break
            s.b.warten(0.1)
        s.b.warten(0.5)                                # die Karte ist danach neu gezeichnet
        assert len(anfragen_seit(u, von, "PUT", punkte)) == n
    befund = s.tippen(felder[0], "PH-DOPPELT")
    assert not befund, befund
    gespeichert(1)
    befund = s.tippen(felder[1], "PH-DOPPELT")
    assert not befund, befund
    hinweis = s.js(f"(document.getElementById('{felder[1][1:]}-doppelt') || {{}}).textContent")
    assert hinweis == "Diese Nummer steht schon an „Platzhalter Teil A (2×), Stück 1“.", hinweis
    assert s.js(f"document.querySelector('{felder[1]}').getAttribute('aria-describedby')") == f"{felder[1][1:]}-doppelt"
    gespeichert(2)
    # Nach dem Speichern ist die Karte neu gezeichnet: Hinweis und Verweis des Feldes darauf stehen weiter (Befund 15).
    hid = f"{felder[1][1:]}-doppelt"
    assert s.js(f"(document.getElementById('{hid}') || {{}}).textContent") == hinweis
    assert s.js(f"document.querySelector('{felder[1]}').getAttribute('aria-describedby')") == hid
    # Langsames Netz: Wer vom ersten Feld ins zweite wechselt und dort tippt, bevor die Antwort zum ersten da ist, behält
    # beim Neuzeichnen Text, Hinweis und Verweis – die Antwort kennt das zweite Feld noch mit der alten Nummer.
    s.js(f"document.querySelector('{felder[0]}').focus(); document.querySelector('{felder[0]}').select()")
    s.b.rufen("Input.insertText", text="PH-NEU")
    assert s.js(f"!document.getElementById('{hid}')")             # an Stück 1 geändert: kein Doppel mehr
    # Der Stand gleich nach dem Neuzeichnen der Karte (die alte trägt eine Marke; das Tippen selbst zählt nicht).
    s.js(f"""window.__neu = []; document.querySelector('{felder[1]}').closest('.mat-punkt').dataset.alt = '1';
      new MutationObserver(() => {{ const f = document.querySelector('{felder[1]}'), h = document.getElementById('{hid}');
        if (!f.closest('.mat-punkt').dataset.alt && !window.__neu.length) window.__neu.push([f.value,
          f.getAttribute('aria-describedby'), h && h.textContent, document.activeElement === f]); }})
        .observe(document.querySelector('.mat-punkte'), {{ childList: true, subtree: true }})""")
    s.b.rufen("Network.emulateNetworkConditions", offline=False, latency=1500, downloadThroughput=-1, uploadThroughput=-1)
    try:
        von = len(u.protokoll)
        s.js(f"document.querySelector('{felder[1]}').focus(); document.querySelector('{felder[1]}').select()")
        s.b.rufen("Input.insertText", text="PH-NEU")                # Stück 1 speichert beim Verlassen („change“)
        assert s.js(f"document.querySelector('{felder[1]}').getAttribute('aria-describedby')") == hid
        assert s.warte("window.__neu.length > 0", 15), "Karte nach der Antwort nicht neu gezeichnet"
        neu = s.js("window.__neu[0]")
        assert neu == ["PH-NEU", hid, "Diese Nummer steht schon an „Platzhalter Teil A (2×), Stück 1“.", True], neu
    finally:
        s.b.rufen("Network.emulateNetworkConditions", offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1)
    s.js("document.activeElement.blur()")
    rid = int(felder[1].split("-")[1])

    def gespeicherte_nummern():
        z = u.sql("SELECT component_serials FROM mat_inspection_result WHERE id = ?", (rid,))
        return [x.get("neu") for x in json.loads(z[0]["component_serials"])]
    for _ in range(100):                               # beide Stück gespeichert, bevor die Rolle wechselt
        if gespeicherte_nummern() == ["PH-NEU", "PH-NEU"]:
            break
        s.b.warten(0.1)
    assert gespeicherte_nummern() == ["PH-NEU", "PH-NEU"], gespeicherte_nummern()
    s.b.warten(0.5)                                    # die Karte ist danach neu gezeichnet
    assert anfragen_seit(u, von, "PUT", punkte)
    als(u, s, "materialwart")
    # Im Dialog „Bearbeiten“ des Artikels: die Gruppe „Seriennummern der Bestandteile“, je Stück ein Feld.
    bearbeiten_oeffnen(s, d["kat_teile"])
    assert text_von(s, "dialog[open] fieldset.mat-teilnr-satz > legend") == "Seriennummern der Bestandteile"
    assert s.js("document.querySelectorAll('dialog[open] fieldset.mat-teilnr-satz input.mat-teilnr').length") == 4
    klick(s, "dialog[open] [data-close]")


def katalog_produktwechsel(u, d, s):
    # Ersetzt test_material_produktwechsel.py::test_oberflaeche_statisch: Im Dialog „Bearbeiten“ eines ungeprüften Artikels
    # „anderes Produkt“, Suche wie beim Anlegen, Folgen-Hinweis, „zurück zum bisherigen“, ein roter Knopf; Speichern schickt
    # product_id, das Journal sagt „Produkt geändert“ (Feld „Produkt“, keine Kennung). Mit offenem Entwurf kein „anderes
    # Produkt“, sondern der Satz des Servers (bestand.PRODUKT_ENTWURF).
    from app.material.services import bestand
    bearbeiten_oeffnen(s, d["kat_entwurf"])
    assert s.js("!document.querySelector('dialog[open] #ad-anders')")
    assert text_von(s, "dialog[open] #ad-produkt-hilfe") == bestand.PRODUKT_ENTWURF
    klick(s, "dialog[open] [data-close]")
    bearbeiten_oeffnen(s, d["kat_wechsel"])
    assert s.js("document.querySelectorAll('dialog[open] .btn:not(.secondary)').length") == 1
    assert s.js("!document.querySelector('dialog[open] .btn.danger, dialog[open] .btn.ghost')")
    assert text_von(s, "dialog[open] #ad-produkt-hilfe") == "Bis zur ersten Prüfung änderbar – danach per Änderungsantrag.", text_von(s, "dialog[open] #ad-produkt-hilfe")
    klick(s, "dialog[open] #ad-anders")
    assert s.warte("!document.querySelector('dialog[open] #ad-wahl').hidden"), "Produktwahl öffnet nicht"
    assert s.js("document.querySelector('dialog[open] #ad-q').placeholder") == "Hersteller, Modell, Bemerkung, Artikelnummer …"
    befund = s.tippen("dialog[open] #ad-q", "Platzhalter Zusatz")
    assert not befund, befund
    wahl = "dialog[open] #ad-treffer button.mat-treffer-wahl"
    assert s.warte(f"[...document.querySelectorAll('{wahl}')].some((b) => b.textContent.includes('Platzhalter Zusatz'))"), \
        text_von(s, "dialog[open] #ad-treffer")
    s.js(f"[...document.querySelectorAll('{wahl}')].find((b) => b.textContent.includes('Platzhalter Zusatz')).click()")
    assert s.warte("!document.querySelector('dialog[open] #ad-folgen').hidden"), "kein Folgen-Hinweis"
    folgen = text_von(s, "dialog[open] #ad-folgen")
    assert folgen.startswith("Neues Produkt: Testwerk Platzhalter Zusatz Screwlock. Beim Speichern:"), folgen
    assert text_von(s, "dialog[open] #ad-zurueck") == "zurück zum bisherigen", text_von(s, "dialog[open] #ad-zurueck")
    assert "Platzhalter Zusatz" in text_von(s, "dialog[open] #ad-produkt")
    von = len(u.protokoll)
    klick(s, "dialog[open] #ad-ok")
    assert s.warte("!document.querySelector('dialog[open]')", 15), text_von(s, "#toast")
    assert anfragen_seit(u, von, "PUT", f"/artikel/{d['kat_wechsel']}")
    assert u.sql("SELECT product_id FROM mat_item WHERE id = ?", (d["kat_wechsel"],))[0]["product_id"] == d["p_zusatz"]
    vorbereiten(s, f"/materialablage/artikel/{d['kat_wechsel']}", '[data-act="bearbeiten"]')
    journal = s.js("document.body.innerText")
    assert "Produkt geändert" in journal and "product_id" not in journal, journal[-1500:]
    eintrag = s.js("(() => { const t = [...document.querySelectorAll('main *')].filter((e) => e.children.length === 0 && "
                   "e.textContent.trim() === 'Produkt'); return t.length; })()")
    assert eintrag >= 1, eintrag


# --- 7. Katalogimport (Funktion „katalog“, Plan „Tests nach Funktion“, Teil B) ---------------------------------------------
# Ersetzt (Grundsatz 3) test_material_importauftrag.py::test_oberflaeche_statisch (Quelltext von material.js): Der Dialog
# „Katalog importieren“ fragt vor dem Hochladen, ob schon ein Import läuft, lädt mit Fortschritt hoch, zeigt „Datei wird
# abgelegt …“, setzt den Fokus auf den Stand des Berichts, „Übernehmen“ zeigt Phase und Zahlen, nach dem Neuladen steht der
# Fokus auf „Bericht ansehen“; ältere Berichte ohne „davon“ nennen die Zahl wie bisher. Die Schnittstelle prüft
# test_mat_katalogimport.py.

def katalogimport_datei():
    """Ein Katalog (Format 2) mit zwei Platzhalter-Produkten in einer neuen Kategorie, je mit einem Datenblatt (PDF) von
    gut 150 KB – gedrosselt dauert das Hochladen so einen Moment."""
    import io
    import zipfile
    from mat_welt import PDF
    produkte, dateien = [], {}
    for i in (1, 2):
        dateien[f"dateien/dokumente/d{i}.pdf"] = PDF + os.urandom(150_000)
        produkte.append({"uid": f"c0ffee{i:026x}", "kategorie": ["Platzhalter Import"], "hersteller": "Importwerk",
                         "modell": f"Platzhalter Import {i}", "artikelnummer": f"PH-IM-{i}", "materialart": "metall_hardware",
                         "intervall_monate": 12, "dokumente": [{"art": "datenblatt", "titel": f"Platzhalter Blatt {i}",
                                                                "datei": f"dateien/dokumente/d{i}.pdf"}]})
    daten = {"format": "stroemis-material-katalog", "version": 2,
             "kategorien": [{"uid": "c0ffee" + "0" * 26, "name": "Platzhalter Import"}], "produkte": produkte}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        z.writestr("katalog.json", json.dumps(daten))
        for name, inhalt in dateien.items():
            z.writestr(name, inhalt)
    return buf.getvalue()


def ki_mitschnitt(s):
    """Jeden Stand von #ki-stand (Text, max und value des Balkens) in window.__ki festhalten – Zwischenstände wie
    „Datei wird abgelegt …“ dauern nur einen Moment."""
    assert s.js("""(() => { const st = document.querySelector('dialog[open] #ki-stand'); if (!st) return false;
      window.__ki = [];
      const merken = () => { const b = st.querySelector('.mat-import-balken');
        window.__ki.push([st.textContent.replace(/\\s+/g, ' ').trim(), b ? b.getAttribute('max') : null,
                          b ? b.getAttribute('value') : null]); };
      new MutationObserver(merken).observe(st, { subtree: true, childList: true, characterData: true, attributes: true });
      return true; })()""")


def katalogimport_bericht_umschreiben(u, kennung, **kw):
    """Den gespeicherten Bericht eines Auftrags ändern – wie ein Bericht von vor dem Feinschliff (er bleibt 7 Tage)."""
    pfad = os.path.join(u.app.config["DATA_DIR"], "katalog-import", f"{kennung}.bericht.json")
    with open(pfad, encoding="utf-8") as fh:
        b = json.load(fh)
    b.update(kw)
    with open(pfad, "w", encoding="utf-8") as fh:
        json.dump(b, fh)


def katalogimport_hinweis_fokus(s):
    """Nach dem Schließen (Übernehmen): die Seite lädt neu, der Fokus steht auf „Bericht ansehen“."""
    assert s.warte("document.readyState === 'complete' && document.activeElement && "
                   "document.activeElement.dataset.act === 'kat-import-stand'", 15), \
        s.js("document.activeElement && document.activeElement.outerHTML")


def katalog_import(u, d, s):
    import base64
    from app.material.services import importauftrag, importer
    als(u, s, "matverwaltung")
    vorbereiten(s, "/materialablage/katalog", "#kat-q")
    assert s.warte("!!document.querySelector('#kat-import-hinweis')"), "Kein Platz für den Hinweis"
    assert text_von(s, "#kat-import-hinweis") == ""                         # noch kein Import
    # Menü „Export / Import“ → „Katalog importieren“ (mit der Maus).
    klick(s, "main details.mat-menue > summary")
    klick(s, 'main [data-act="kat-import"]')
    assert s.warte("!!document.querySelector('dialog[open] #ki-datei')"), "Dialog „Katalog importieren“ öffnet nicht"
    assert text_von(s, "dialog[open] h2") == "Katalog importieren"
    assert s.js("document.querySelector('dialog[open] #ki-ok').hidden")
    ki_mitschnitt(s)
    # Hochladen gedrosselt (Fortschritt), der Server antwortet erst nach einer Pause (die Datei liegt dann schon ganz oben).
    roh = katalogimport_datei()
    echt_starten = importauftrag.starten

    def langsam_starten(*a, **kw):
        time.sleep(1.5)
        return echt_starten(*a, **kw)
    von = len(u.protokoll)
    s.b.rufen("Network.emulateNetworkConditions", offline=False, latency=0, downloadThroughput=-1,
              uploadThroughput=150 * 1024)
    importauftrag.starten = langsam_starten
    try:
        s.js(f"""(() => {{ const b = Uint8Array.from(atob({json.dumps(base64.b64encode(roh).decode())}), (c) => c.charCodeAt(0));
          const dt = new DataTransfer(); dt.items.add(new File([b], 'katalog.zip', {{ type: 'application/zip' }}));
          const f = document.querySelector('dialog[open] #ki-datei'); f.files = dt.files;
          f.dispatchEvent(new Event('change', {{ bubbles: true }})); return true; }})()""")
        assert s.warte("!!document.querySelector('dialog[open] #ki-bericht .mat-austausch-stand')", 30), text_von(s, "dialog[open]")
    finally:
        importauftrag.starten = echt_starten
        s.b.rufen("Network.emulateNetworkConditions", offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1)
    # Erst gefragt, ob ein Import läuft, dann hochgeladen (früher: „katalog/import/aktuell“ im Quelltext).
    wege = [(m, p) for m, p, _ in u.protokoll[von:] if "/katalog/import" in p]
    assert wege[:2] == [("GET", f"{API}/katalog/import/aktuell"), ("POST", f"{API}/katalog/import")], wege
    # Fortschritt beim Hochladen (upload.onprogress, Zahlen als Zahl), dann „Datei wird abgelegt …“ mit unbestimmtem Balken.
    log = s.js("window.__ki")
    prozent = [x for x in log if re.search(r"\d+ % · ", x[0])]
    assert prozent and all(x[1] and float(x[1]) > len(roh) for x in prozent), log[:12]       # max: die ganze Anfrage
    abgelegt = [x for x in log if x[0].startswith("Datei wird abgelegt …")]
    assert abgelegt and "katalog.zip · " in abgelegt[-1][0] and abgelegt[-1][0].endswith("hochgeladen"), log
    assert abgelegt[-1][2] is None, abgelegt[-1]                          # ohne value: der Balken läuft unbestimmt
    # Bericht des Probelaufs; der Fokus steht auf dem Stand (ohne Ring nach der Maus).
    assert text_von(s, "dialog[open] .mat-austausch-stand") == "Probelauf – noch nichts gespeichert."
    assert s.js("document.activeElement.classList.contains('mat-austausch-stand')"), \
        s.js("document.activeElement.outerHTML")
    assert not s.js("document.activeElement.matches(':focus-visible')")
    tabelle = s.js("[...document.querySelectorAll('dialog[open] table.mat-austausch tbody tr')]"
                   ".map((r) => [...r.cells].map((c) => c.textContent.trim()).join(' '))")
    assert {"Kategorien 1 0 0", "Produkte 2 0 0", "Dokumente 2 0 0"} <= set(tabelle), tabelle
    assert not s.js("document.querySelector('dialog[open] #ki-ok').hidden")
    assert u.sql("SELECT COUNT(*) AS n FROM mat_product WHERE manufacturer = 'Importwerk'")[0]["n"] == 0
    # „Übernehmen“: startet den echten Lauf mit der Datei des Probelaufs; Phase und Zahlen im Stand, Balken mit max.
    echt_ablegen = importer._ablegen

    def langsam_ablegen(*a, **kw):
        time.sleep(2.5)
        return echt_ablegen(*a, **kw)
    ki_mitschnitt(s)
    von = len(u.protokoll)
    importer._ablegen = langsam_ablegen
    try:
        klick(s, "dialog[open] #ki-ok")
        assert s.warte("(document.querySelector('dialog[open] .mat-austausch-stand') || {}).textContent === 'Übernommen.'",
                       30), text_von(s, "dialog[open]")
    finally:
        importer._ablegen = echt_ablegen
    assert [p for m, p, _ in u.protokoll[von:] if m == "POST" and p.endswith("/uebernehmen")], u.protokoll[von:]
    log = s.js("window.__ki")
    ablegen = [x for x in log if x[0].startswith("Übernehmen: Dateien ablegen – ")]
    assert ablegen and re.match(r"Übernehmen: Dateien ablegen – \d von 2 …", ablegen[0][0]), log
    assert ablegen[0][1] == "2", ablegen
    assert s.warte("(document.querySelector('#toast') || {}).textContent?.includes('Katalog übernommen')"), text_von(s, "#toast")
    assert u.sql("SELECT COUNT(*) AS n FROM mat_product WHERE manufacturer = 'Importwerk'")[0]["n"] == 2
    # Schließen: Die Seite lädt neu, der Fokus steht auf „Bericht ansehen“ (früher: sessionStorage im Quelltext).
    klick(s, "dialog[open] [data-close]")
    katalogimport_hinweis_fokus(s)
    assert text_von(s, "#kat-import-hinweis strong") == "Katalogimport übernommen."
    assert text_von(s, '[data-act="kat-import-stand"]') == "Bericht ansehen"
    assert s.js("sessionStorage.getItem('mat-katalogimport-fokus')") is None
    # Ein Bericht von vor dem Feinschliff hat kein „davon“, nur die Zahl – der Dialog nennt sie als Kategoriewechsel; ein
    # neuer bringt den Satz selbst mit.
    kennung = s.js("document.querySelector('[data-act=\"kat-import-stand\"]').dataset.id")
    for kw, satz in (({"zuweisungen_geloest": 2}, "davon 2 durch Kategoriewechsel"),
                     ({"zuweisungen_geloest": 0, "davon": "davon 2 durch verschobene Kategorien"},
                      "davon 2 durch verschobene Kategorien")):
        katalogimport_bericht_umschreiben(u, kennung, kategoriewechsel=kw,
                                          zuweisungen={"neu": 0, "geloest": 2, "unveraendert": 0})
        klick(s, '[data-act="kat-import-stand"]')
        assert s.warte("!!document.querySelector('dialog[open] #ki-bericht .mat-austausch-stand')", 15), "Bericht fehlt"
        zw = s.js("[...document.querySelectorAll('dialog[open] #ki-bericht p.help')].map((p) => p.textContent)"
                  ".find((t) => t.startsWith('Zuweisungen der Prüfformulare'))")
        assert zw == f"Zuweisungen der Prüfformulare: 0 gesetzt, 2 gelöst ({satz}), 0 unverändert.", zw
        klick(s, "dialog[open] [data-close]")
        katalogimport_hinweis_fokus(s)
    # Fundstellen lesbar: Der Server nennt sie wie in der Datei (ab 0 gezählt), der Dialog als „Produkt 1 „Name“: …“.
    # Herkunft: test_material_nach_merge.py::test_oberflaeche_statisch (fundstelleLesbar, Browserprüfung vor dem Merge, V7).
    katalogimport_bericht_umschreiben(u, kennung, kategoriewechsel={}, warnungen=[
        "produkte[0] (Platzhalter-Produkt): Platzhalter-Satz A.", "kategorien[1].unterkategorien[0]: Platzhalter-Satz B.",
        "produkte[2].bild: Platzhalter-Satz C.", "Platzhalter ohne Fundstelle."])
    klick(s, '[data-act="kat-import-stand"]')
    assert s.warte("!!document.querySelector('dialog[open] #ki-bericht .mat-austausch-stand')", 15), "Bericht fehlt"
    zeilen = s.js("[...document.querySelectorAll('dialog[open] #ki-bericht .mat-austausch-liste.warnung li')].map((li) => li.textContent.trim())")
    assert zeilen == ["Produkt 1 „Platzhalter-Produkt“: Platzhalter-Satz A.", "Kategorie 2 › Unterkategorie 1: Platzhalter-Satz B.",
                      "Produkt 3 › Bild: Platzhalter-Satz C.", "Platzhalter ohne Fundstelle."], zeilen
    klick(s, "dialog[open] [data-close]")
    katalogimport_hinweis_fokus(s)


# --- 8. Bestandsimport (Funktion „bestandsimport“, Plan „Tests nach Funktion“) ----------------------------------------------
# Ersetzt (Grundsatz 3) test_material_import.py::test_oberflaeche_statisch und test_material_wuensche_2510.py::
# test_nacharbeit_oberflaeche (material.js/.css), dazu die Teile Bestandsimport aus test_module_pwa_kontakt.py::
# test_bestandsimport_satz_und_profil (importKontakt), test_module_letzte_offene.py::test_datenschutz_eine_zeile und
# test_module_info_i.py::test_sichtbar_geblieben (IMPORT_PERSONEN) und test_material_nachtrag_sammel.py::
# test_changelog_fokus_und_readme_csv („Als CSV herunterladen“). Die Schnittstelle prüft test_mat_bestandsimport.py.

BI_KOPF = ["Hersteller", "Modell", "Seriennummer", "Ordner", "Kaufdatum", "Ausgegeben an", "<b>Titel</b>", "Größe",
           "Standort"]
BI_ZEILEN = [["Testwerk", "HMS Beta", "PH-BI-1", "", "", "", "", "", ""],
             ["Testwerk", "HMS Beta", "PH-BI-2", "", "Frühjahr <i>2018</i>", "Platzhalter Person", "<b>x</b>", "", ""],
             ["Nirgendwerk", "Platzhalter Phantom", "PH-BI-3", "", "", "", "", "L", "Lager"],
             ["Nirgendwerk", "Platzhalter Phantom", "PH-BI-4", "", "", "", "", "M", "Lager"],
             ["Importmeldewerk", "Platzhalter Delta", "PH-BI-5", "", "", "", "", "", ""],
             ["Testwerk", "HMS Beta", "", '<a href="/x">MTW</a>', "", "", "", "", ""]]
BI_ZU_GROSS = "Die Datei ist größer als 5 MB – bitte nur die Liste speichern (ohne Bilder und weitere Blätter) oder als CSV."
BI_OHNE_SERIE_HILFE = ("Keine Spalte ist als Seriennummer zugeordnet. Steht die Seriennummer doch in einer Spalte, ordne sie oben "
                       "unter „Spalten“ zu – dann braucht es kein Häkchen.")
BI_NEU_BESCHRIFTEN = ("Alte Inventarnummern stehen in der Bemerkung und sind nicht suchbar – die Artikel bitte neu beschriften. "
                      "Eine Liste dafür liefert „Export“ im Ordner.")


def bi_aufbauen(u, d):
    """„Platzhalter Import“ mit „Platzhalter Importlager“: der Materialwart verwaltet, der Prüfer liest."""
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter Import", "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    d["bi_gid"] = r.json["ordner"]["id"]
    freigeben(u.adm, d["bi_gid"], u.ids["materialwart"], "verwalten")
    freigeben(u.adm, d["bi_gid"], u.ids["pruefer"], "lesen")
    d["bi_lager"] = ordner(u.adm, d["bi_gid"], "Platzhalter Importlager")


def bi_csv(zeilen):
    import csv
    import io
    buf = io.StringIO()
    csv.writer(buf, delimiter=";", lineterminator="\r\n").writerows(zeilen)
    return buf.getvalue().encode("utf-8-sig")


def bi_datei(s, roh, name="liste.csv"):
    """Eine Datei ins Feld „Datei wählen“ legen (wie gewählt) – ohne Pfad, auch für ein Chromium, das /tmp nicht liest."""
    import base64
    s.js(f"""(() => {{ const b = Uint8Array.from(atob({json.dumps(base64.b64encode(roh).decode())}), (c) => c.charCodeAt(0));
      const dt = new DataTransfer(); dt.items.add(new File([b], {json.dumps(name)}, {{ type: 'text/csv' }}));
      const f = document.querySelector('#bi-datei'); f.files = dt.files; f.dispatchEvent(new Event('change', {{ bubbles: true }}));
      return true; }})()""")


def bi_bericht(s, sek=15):
    """Wartet auf den Bericht eines Probelaufs (die Reiter der Zeilen; kein Probelauf läuft oder folgt gleich) – liefert
    den Text des Berichts."""
    assert da(s, "document.querySelector('#bi-bericht .mat-import-reiter') && !document.querySelector('#bi-bericht.laedt') "
                 "&& !document.querySelector('#bi-stand p')", sek), (text_von(s, "#bi-stand"), text_von(s, "#bi-bericht"))
    return text_von(s, "#bi-bericht")


def bi_knopf(s):
    """Text, Klasse und disabled des Knopfs „Übernehmen: …“ – None, wenn es ihn nicht gibt."""
    return s.js("(() => { const k = document.querySelector('#bi-bericht [data-act=\"bi-uebernehmen\"]'); "
                "return k ? [k.textContent.trim(), k.className, k.disabled] : null; })()")


def bi_probelaeufe(u, von):
    return [p for m, p, _ in u.protokoll[von:] if m == "POST" and p.endswith("/import/probelauf")]


def bi_seite(s, lager):
    vorbereiten(s, f"/materialablage/ordner/{lager}/import", "#bi-nacharbeit .mat-nacharbeit-kopf, #bi-nacharbeit .leerzustand")
    alle_zu(s)


def bi_karte(s, teil):
    """Der Index (data-i) der Karte der Nacharbeit, deren Angabe teil enthält."""
    i = s.js(f"(() => {{ const k = [...document.querySelectorAll('.mat-na-karte')].find((k) => k.querySelector('.mat-na-angabe')"
             f".textContent.includes({json.dumps(teil)})); return k ? [...document.querySelectorAll('.mat-na-karte')].indexOf(k) : null; }})()")
    assert i is not None, (teil, text_von(s, "#bi-nacharbeit"))
    return i


def bi_karte_knoepfe(s, i):
    """Klasse, Text und data-act der Knöpfe der Karte i."""
    return s.js(f"[...[...document.querySelectorAll('.mat-na-karte')][{i}].querySelectorAll('.btn-row button')]"
                ".map((b) => [b.className, b.textContent.trim(), b.dataset.act])")


def bi_karte_text(s, i):
    return s.js(f"[...document.querySelectorAll('.mat-na-karte')][{i}].textContent.replace(/\\s+/g, ' ').trim()")


def bi_dialog(s, titel_anfang, sek=10):
    assert da(s, f"document.querySelector('dialog[open] h2') && document.querySelector('dialog[open] h2').textContent"
                 f".startsWith({json.dumps(titel_anfang)})", sek), text_von(s, "dialog[open]")
    return text_von(s, "dialog[open]")


def bi_einstieg(u, d, s):
    """Einstieg über „Export / Import“ im Ordnerkopf, Reiter und Ordnerleiste, Satz zur Abstimmung (importKontakt)."""
    lager = d["bi_lager"]
    als(u, s, "pruefer")
    vorbereiten(s, f"/materialablage/ordner/{lager}", "details.mat-menue")
    menue = s.js("[...document.querySelectorAll('details.mat-menue')].map((m) => [m.querySelector('summary').textContent.trim(), "
                 "[...m.querySelectorAll('a strong')].map((a) => a.textContent)])")
    export = [x for x in menue if x[0].startswith("Export")]
    assert len(export) == 1 and export[0][0] == "Export" and "Bestandsliste importieren" not in export[0][1], menue  # nur lesen
    als(u, s, "materialwart")
    vorbereiten(s, f"/materialablage/ordner/{lager}", "details.mat-menue")
    menue = s.js("[...document.querySelectorAll('details.mat-menue')].map((m) => [m.querySelector('summary').textContent.trim(), "
                 "[...m.querySelectorAll('a strong')].map((a) => a.textContent)])")
    export = [x for x in menue if x[0].startswith("Export")]
    assert len(export) == 1 and export[0][0] == "Export / Import" and export[0][1][-1] == "Bestandsliste importieren", menue
    assert not any(x.startswith("Nacharbeit") for x in export[0][1]), menue                    # noch nichts offen
    # Die Seite: Reiter „Bestand“ markiert, Ordnerleiste mit dem Zielordner markiert.
    bi_seite(s, lager)
    assert text_von(s, "main h1").startswith("Bestandsliste importieren")
    assert s.js("document.querySelector('.mat-nav a[aria-current=page]').dataset.nav") == "bestand"
    assert s.js("!document.querySelector('#mat-side').hidden && document.querySelector('#mat-shell').classList.contains('mit-leiste')")
    assert da(s, f"document.querySelector('#mat-side [aria-current=page]') && document.querySelector('#mat-side [aria-current=page]')"
                 f".getAttribute('href').endsWith('/ordner/{lager}')", 5), "Zielordner in der Leiste"
    # Satz zur Abstimmung über dem Abschnitt „Neue Liste“: die lange Fassung, kein „i“, Link an die Kontaktadresse.
    k = s.js("""(() => { const p = document.querySelector('.mat-import-kontakt'); if (!p) return null;
      let n = p.nextElementSibling; return { vor: n && n.id, lang: getComputedStyle(p.querySelector('.lang')).display,
        kurz: getComputedStyle(p.querySelector('.kurz')).display, text: p.querySelector('.lang').textContent.replace(/\\s+/g, ' '),
        href: p.querySelector('a').getAttribute('href'), a: p.querySelector('a').textContent, i: p.querySelectorAll('.info').length }; })()""")
    adresse = u.app.config["KONTAKT_EMAIL"]
    assert k == {"vor": "bi-neu", "lang": "inline", "kurz": "none", "i": 0, "href": f"mailto:{adresse}", "a": adresse,
                 "text": "Übernimmst du einen bestehenden Bestand? Stimm dich vorher mit der Plattform-Verwaltung ab:"}, k
    # Ohne Kontaktadresse kein Satz.
    u.app.config["KONTAKT_EMAIL"] = ""
    try:
        bi_seite(s, lager)
        assert not s.js("document.querySelector('.mat-import-kontakt')")
    finally:
        u.app.config["KONTAKT_EMAIL"] = adresse


def bi_neue_liste(u, d, s):
    """Datei wählen: zu groß (vor und vom Server), belegt (429), Bericht mit Spalten, Zuordnung ändern, Übernehmen."""
    from app.material.services import bestandsimport, tabelle
    lager = d["bi_lager"]
    bi_seite(s, lager)
    # Größer als 5 MB: kein Probelauf, der Satz sofort.
    von = len(u.protokoll)
    s.js("""(() => { const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(5 * 1024 * 1024 + 1)], 'gross.csv'));
      const f = document.querySelector('#bi-datei'); f.files = dt.files; f.dispatchEvent(new Event('change', { bubbles: true })); })()""")
    assert da(s, "document.querySelector('#bi-stand .error')", 5), text_von(s, "#bi-stand")
    assert text_von(s, "#bi-stand .error") == BI_ZU_GROSS and text_von(s, "#bi-name").startswith("gross.csv · ")
    s.b.warten(0.3)
    assert not bi_probelaeufe(u, von)
    # Der Server sagt 413 (hier mit kleiner Grenze): derselbe Satz statt der Meldung des Servers.
    roh = bi_csv([BI_KOPF] + BI_ZEILEN)
    alt_max = tabelle.MAX_BYTES
    tabelle.MAX_BYTES = 100
    try:
        bi_datei(s, roh)
        assert da(s, "document.querySelector('#bi-stand .error')", 10), text_von(s, "#bi-stand")
    finally:
        tabelle.MAX_BYTES = alt_max
    assert text_von(s, "#bi-stand .error") == BI_ZU_GROSS and len(bi_probelaeufe(u, von)) == 1
    assert not s.js("document.querySelector('#bi-stand [data-act=bi-wiederholen]')")
    # Ein anderer Import läuft (429): die Meldung mit „Erneut versuchen“; danach geht es.
    alt_warten = bestandsimport.SPERRE_WARTEN
    bestandsimport.SPERRE_WARTEN = 0.1
    assert bestandsimport.SPERRE.acquire(timeout=5)
    try:
        bi_datei(s, roh)
        assert da(s, "document.querySelector('#bi-stand .error [data-act=bi-wiederholen]')", 10), text_von(s, "#bi-stand")
        assert "anderer Bestandsimport" in text_von(s, "#bi-stand .error")
        assert s.js("document.querySelector('#bi-stand [data-act=bi-wiederholen]').className") == "lnk"
    finally:
        bestandsimport.SPERRE.release()
        bestandsimport.SPERRE_WARTEN = alt_warten
    tippe(s, "#bi-stand [data-act=bi-wiederholen]")
    bericht = bi_bericht(s)
    # Die Konsole meldet die beiden absichtlich abgewiesenen Probeläufe – nur sie.
    s.sammeln()
    erwartet = [f for f in s.fehler if re.search(r"status of (413|429) .*/import/probelauf$", f)]
    assert len(erwartet) == 2, s.fehler
    s.fehler = [f for f in s.fehler if f not in erwartet]
    # Dateiinhalte nur als Text: kein Element aus Spaltentitel, Beispiel, Ordner oder Datum.
    assert not s.js("document.querySelector('#bi-bericht b, #bi-bericht i, #bi-bericht a[href=\"/x\"], #bi-bericht img')")
    beispiele = s.js("[...document.querySelectorAll('#bi-bericht .mat-beispiel')].map((e) => e.textContent)")
    assert "<b>x</b>" in beispiele, beispiele
    spalten = s.js("[...document.querySelectorAll('#bi-bericht .mat-spaltenwahl td[data-l=Spalte]')].map((e) => e.textContent)")
    assert "<b>Titel</b>" in spalten, spalten
    # Personenspalte: gesperrt; „Personen werden nicht übernommen.“ sichtbar, der Rest im „i“ an „Spalten“.
    assert text_von(s, "#bi-bericht details.mat-import-spalten > p.help") == "Personen werden nicht übernommen."
    info = s.js("document.querySelector('#bi-bericht details.mat-import-spalten summary .info-text').textContent")
    assert "Artikel ordnest du nach dem Import im Ordner über „Zuordnen“ einer Person zu." in info, info
    assert "Personenangaben – werden nicht übernommen" in text_von(s, "#bi-bericht .mat-spaltenwahl")
    # Gründe und Hinweise als Text (Ordner mit HTML, Kaufdatum mit HTML).
    gruende = s.js("[...document.querySelectorAll('#bi-bericht .mat-gruende li, #bi-bericht .mat-hinweise li, "
                   "#bi-bericht .mat-austausch-liste li')].map((e) => e.textContent)")
    assert any('<a href="/x">MTW</a>' in g for g in gruende), gruende
    # Zahlen im Knopf; rot nur er (die Knopfregel der Seite), „Neu wählen“ grau davor.
    assert bi_knopf(s) == ["Übernehmen: 2 Artikel anlegen, 4 Zeilen in die Nacharbeit", "btn", False], bi_knopf(s)
    assert s.js("[...document.querySelectorAll('main .btn')].filter((b) => b.getClientRects().length && "
                "!b.classList.contains('secondary')).map((b) => b.dataset.act)") == ["bi-uebernehmen"]
    assert s.js("[...document.querySelectorAll('#bi-bericht .mat-import-knoepfe .btn')].map((b) => b.textContent.trim())")[0] == "Neu wählen"
    # Die Frist der Nacharbeit steht über den Knöpfen.
    assert bestandsimport.FRIST_TEXT in s.js("[...document.querySelectorAll('#bi-bericht > p.help')].map((p) => p.textContent)"), bericht
    lage = s.js("(() => { const p = [...document.querySelectorAll('#bi-bericht > p.help')].find((x) => x.textContent.includes(%s)), "
                "k = document.querySelector('#bi-bericht .mat-import-knoepfe'); return [p.getBoundingClientRect().bottom, "
                "k.getBoundingClientRect().top]; })()" % json.dumps(bestandsimport.FRIST_TEXT))
    assert lage[0] <= lage[1], lage           # über der Knopfzeile (test_material_aussondern::test_oberflaeche_statisch)
    # Reiter „Nacharbeit“: Nummern und Daten am Stück.
    tippe(s, '#bi-bericht [data-act=bi-reiter][data-r="nacharbeit"]')
    assert da(s, "document.querySelector('#bi-bericht table.mat-import-zeilen .mat-ungeteilt')", 5)
    assert stil(s, "#bi-bericht table.mat-import-zeilen .mat-ungeteilt", "whiteSpace", "overflowWrap") == ["nowrap", "normal"]
    assert s.js("[...document.querySelectorAll('#bi-bericht table.mat-import-zeilen tbody tr')].length") == 4
    # Zuordnung ändern: sofort „Zuordnung geändert …“, „Übernehmen“ gesperrt; zwei Änderungen kurz nacheinander ergeben
    # EINEN Probelauf, 600 ms nach der letzten.
    von = len(u.protokoll)
    s.waehlen('#bi-bericht select[data-spalte="7"]', "ignorieren")
    assert text_von(s, "#bi-stand") == "Zuordnung geändert – der Probelauf folgt gleich …"
    assert bi_knopf(s)[2] is True
    s.waehlen('#bi-bericht select[data-spalte="8"]', "ignorieren")
    s.b.warten(0.3)
    assert not bi_probelaeufe(u, von)
    bi_bericht(s)
    assert da(s, "!document.querySelector('#bi-stand p')", 5) and len(bi_probelaeufe(u, von)) == 1, u.protokoll[von:]
    assert bi_knopf(s)[2] is False
    # Läuft ein Probelauf, bricht eine neue Zuordnung ihn ab (der Satz sagt „folgt gleich“, nicht „läuft“).
    echt = bestandsimport.probelauf

    def langsam(*a, **kw):
        time.sleep(1.5)
        return echt(*a, **kw)
    bestandsimport.probelauf = langsam
    try:
        tippe(s, "#bi-bericht [data-act=bi-automatisch]")          # „Zuordnung wie erkannt“
        assert da(s, "(document.querySelector('#bi-stand') || {}).textContent === 'Probelauf läuft …'", 5), text_von(s, "#bi-stand")
        s.waehlen('#bi-bericht select[data-spalte="7"]', "ignorieren")
        assert text_von(s, "#bi-stand") == "Zuordnung geändert – der Probelauf folgt gleich …"
        bi_bericht(s, 20)
    finally:
        bestandsimport.probelauf = echt
    assert s.js("document.querySelector('#bi-bericht select[data-spalte=\"7\"]').value") == "ignorieren"
    tippe(s, "#bi-bericht [data-act=bi-automatisch]")
    bi_bericht(s)
    assert da(s, "document.querySelector('#bi-bericht select[data-spalte=\"7\"]').value === 'bemerkung'", 10)
    assert not s.js("document.querySelector('#bi-bericht [data-act=bi-automatisch]')")
    # Übernehmen: Ergebnis mit Fokus, Reiter „angelegt“ mit den neuen Nummern, Satz zum Beschriften.
    tippe(s, "#bi-bericht [data-act=bi-uebernehmen]")
    assert da(s, "document.querySelector('#bi-bericht .mat-austausch-stand')", 15), text_von(s, "#bi-bericht")
    assert text_von(s, "#bi-bericht .mat-austausch-stand") == "Übernommen: 2 Artikel angelegt, 4 Zeilen in die Nacharbeit."
    assert s.js("document.activeElement.classList.contains('mat-austausch-stand')"), s.js("document.activeElement.outerHTML")
    assert BI_NEU_BESCHRIFTEN in text_von(s, "#bi-bericht")
    nummern = s.js("[...document.querySelectorAll('#bi-bericht table.mat-angelegt a.mat-inv')].map((a) => a.textContent)")
    assert nummern == [z["inventory_no"] for z in u.sql("SELECT inventory_no FROM mat_item WHERE folder_id = ? ORDER BY id",
                                                        (lager,))], nummern
    assert stil(s, "#bi-bericht table.mat-angelegt .mat-ungeteilt", "whiteSpace") == ["nowrap"]
    assert s.js("[...document.querySelectorAll('#bi-bericht .mat-import-knoepfe .btn')].map((b) => [b.className, b.textContent.trim()])") \
        == [["btn secondary", "Weitere Liste importieren"]]
    assert da(s, "document.querySelector('#bi-nacharbeit h2').textContent === 'Nacharbeit – 4 offen'", 10), text_von(s, "#bi-nacharbeit h2")
    # Dieselbe Datei gleich noch einmal: gesperrt bis …, kein „Übernehmen“.
    bi_datei(s, roh)
    text = bi_bericht(s)
    assert "noch einmal übernehmen geht erst ab" in text and " Uhr (dann „Probelauf wiederholen“)" in text, text
    assert bi_knopf(s) is None


def bi_ohne_serie(u, d, s):
    """Liste ohne Seriennummernspalte: Kästchen über dem roten Knopf, gesperrt bis zum Häkchen; neue Datei, neuer
    Probelauf, geänderte Zuordnung und „Neu wählen“ nehmen es zurück; mit Häkchen bekommt jeder Artikel eine STR-Nummer."""
    lager = d["bi_lager"]
    bi_seite(s, lager)
    roh = bi_csv([["Hersteller", "Modell", "Kennung", "Bemerkung"], ["Testwerk", "HMS Beta", "PH-K-1", ""],
                  ["Testwerk", "HMS Beta", "PH-K-2", ""]])
    haken = "document.querySelector('#bi-ohne-serie')"

    def setzen():
        tippe(s, "#bi-ohne-serie")
        assert s.js(f"{haken}.checked") and bi_knopf(s)[2] is False

    def zurueck(wie):
        assert da(s, f"{haken} && !{haken}.checked", 10), wie
        assert bi_knopf(s)[2] is True, wie
    bi_datei(s, roh, "ohne.csv")
    bi_bericht(s)
    r = s.js("""(() => { const h = document.querySelector('#bi-ohne-serie'), k = document.querySelector('[data-act="bi-uebernehmen"]');
      return { satz: h.closest('label').textContent.trim(), hilfe: document.getElementById(h.getAttribute('aria-describedby')).textContent,
               vor: Boolean(h.compareDocumentPosition(k.closest('.mat-import-knoepfe')) & Node.DOCUMENT_POSITION_FOLLOWING) }; })()""")
    assert r == {"satz": "Diese Liste hat keine Seriennummern – alle 2 Artikel bekommen eine Seriennummer vom System (STR-…).",
                 "hilfe": BI_OHNE_SERIE_HILFE, "vor": True}, r
    zurueck("anfangs")
    # Das Häkchen gibt den Knopf frei, ohne neu zu zeichnen: dasselbe Kästchen, der Fokus bleibt daran.
    s.js(f"{haken}.dataset.alt = '1'")
    setzen()
    assert s.js(f"{haken}.dataset.alt") == "1" and s.js("document.activeElement.id") == "bi-ohne-serie"
    tippe(s, "#bi-bericht [data-act=bi-wiederholen]")                 # neuer Probelauf
    bi_bericht(s)
    zurueck("Probelauf wiederholen")
    setzen()
    s.waehlen('#bi-bericht select[data-spalte="3"]', "ignorieren")    # geänderte Zuordnung
    assert not s.js(f"{haken}.checked") and bi_knopf(s)[2] is True
    bi_bericht(s)
    zurueck("Zuordnung")
    setzen()
    bi_datei(s, roh, "ohne.csv")                                       # dieselbe Datei neu gewählt
    bi_bericht(s)
    zurueck("neue Datei")
    setzen()
    s.js("document.querySelector('#bi-datei').click = () => {}")      # „Neu wählen“ öffnet sonst die Dateiauswahl
    tippe(s, "#bi-bericht [data-act=bi-neu]")
    assert da(s, "!document.querySelector('#bi-bericht').textContent.trim()", 5)
    bi_datei(s, roh, "ohne.csv")
    bi_bericht(s)
    zurueck("Neu wählen")
    setzen()
    bis = u.sql("SELECT MAX(id) AS n FROM mat_item")[0]["n"]
    tippe(s, "#bi-bericht [data-act=bi-uebernehmen]")
    assert da(s, "document.querySelector('#bi-bericht .mat-austausch-stand')", 15), text_von(s, "#bi-bericht")
    serien = [z["serial_no"] for z in u.sql("SELECT serial_no FROM mat_item WHERE folder_id = ? AND id > ? ORDER BY id",
                                            (lager, bis))]
    assert len(serien) == 2 and all(x.startswith("STR-") for x in serien), serien


def bi_hinweise(u, d, s):
    """Offene Nacharbeit: Hinweis im Ordnerkopf, Eintrag im Menü, Hinweis auf der Übersicht; der Link springt zur Nacharbeit."""
    lager = d["bi_lager"]
    vorbereiten(s, f"/materialablage/ordner/{lager}", "details.mat-menue")
    hinweis = s.js("(() => { const p = [...document.querySelectorAll('p.notice')].find((x) => x.textContent.includes('Bestandsimport'));"
                   " return p ? [p.textContent.replace(/\\s+/g, ' ').trim(), p.querySelector('a').getAttribute('href')] : null; })()")
    assert hinweis == ["Aus einem Bestandsimport warten 4 Zeilen auf Nacharbeit. Nacharbeit öffnen",
                       f"/materialablage/ordner/{lager}/import#bi-nacharbeit"], hinweis
    eintraege = s.js("[...document.querySelectorAll('details.mat-menue')].find((m) => m.querySelector('summary').textContent"
                     ".startsWith('Export')).querySelectorAll('a strong')].map((a) => a.textContent)".replace(
                         "[...document", "[...[...document", 1))
    assert eintraege[-2:] == ["Bestandsliste importieren", "Nacharbeit (4 offen)"], eintraege
    vorbereiten(s, "/materialablage", "#mat-ue")
    start = s.js("(() => { const p = [...document.querySelectorAll('p.notice')].find((x) => x.textContent.includes('Nacharbeit aus "
                 "Bestandsimporten')); return p ? [...p.querySelectorAll('a')].map((a) => [a.textContent, a.getAttribute('href'), "
                 "p.textContent.replace(/\\s+/g, ' ').trim()]) : null; })()")
    assert start == [["Platzhalter Import / Platzhalter Importlager", f"/materialablage/ordner/{lager}/import#bi-nacharbeit",
                      "Nacharbeit aus Bestandsimporten: Platzhalter Import / Platzhalter Importlager (4)"]], start
    tippe(s, f'p.notice a[href="/materialablage/ordner/{lager}/import#bi-nacharbeit"]')
    assert da(s, "document.querySelector('#bi-nacharbeit .mat-nacharbeit-kopf')", 15)
    assert da(s, "Math.abs(document.querySelector('#bi-nacharbeit').getBoundingClientRect().top) < 120", 5), \
        s.js("document.querySelector('#bi-nacharbeit').getBoundingClientRect().top")


def bi_nacharbeit(u, d, s):
    """Nacharbeit: Kopf mit „Als CSV herunterladen“, Frist, Karten (melden, zuordnen – auch zeilenweise –, übernehmen),
    Dialoge mit Fokus, Material-Verwaltung legt an, Filter, „alle n offenen“ verwerfen, schon erledigte Zeilen."""
    lager = d["bi_lager"]
    bi_seite(s, lager)
    s.sammeln()
    url = f"{u.basis}{API}/ordner/{lager}/nacharbeit?gruppe=alle&seite=1"
    assert any(a == url for a, _, _ in s.anfragen), [a for a, _, _ in s.anfragen if "nacharbeit" in a]
    na = u.app.test_client()
    from einfuehrung_browser import PASSWORT, mail
    na.post("/api/auth/login", json={"email": mail("materialwart"), "password": PASSWORT})
    stand = na.get(f"{API}/ordner/{lager}/nacharbeit").get_json()
    # Kopf: ein Eintrag im Menü-Baustein wird ein grauer Knopf.
    assert s.js(f"(() => {{ const a = document.querySelector('.mat-nacharbeit-kopf a[href=\"/materialablage/ordner/{lager}/nacharbeit.csv\"]');"
                " return a ? [a.className, a.textContent] : null; })()") == ["btn secondary small", "Als CSV herunterladen"]
    assert stand["frist"] in text_von(s, "#bi-nacharbeit > p.help")
    offen_bis = s.js("[...document.querySelectorAll('#bi-nacharbeit table.mat-na-zeilen td[data-l=Gründe] .small')].map((e) => e.textContent)")
    assert offen_bis and all(x == f"offen bis {fmt(z['offen_bis'][:10])}" for x, z in zip(offen_bis, stand["zeilen"])), (offen_bis, stand["zeilen"][:1])
    # Bemerkung aus zwei Spalten: je Spalte eine Zeile.
    assert stil(s, "#bi-nacharbeit .mat-na-bem", "whiteSpace") == ["pre-line"]
    assert s.js("(() => { const e = document.querySelector('#bi-nacharbeit .mat-na-bem'); return e.getClientRects().length; })()") >= 1
    assert s.js("(() => { const e = document.querySelector('#bi-nacharbeit .mat-na-bem'); const r = document.createRange(); "
                "r.selectNodeContents(e); return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size; })()") == 2
    # Karten als Materialwart: „Fehlendes Produkt melden“ statt „Im Katalog anlegen“, alle Knöpfe grau.
    i = bi_karte(s, "Importmeldewerk")
    assert "nicht im Katalog" in bi_karte_text(s, i)
    assert bi_karte_knoepfe(s, i) == [["btn secondary small", "Produkt zuordnen", "na-gruppe-zuordnen"],
                                      ["btn secondary small", "Fehlendes Produkt melden", "na-melden"]], bi_karte_knoepfe(s, i)
    # Melden: vorbelegt aus der Karte (auch die Bemerkung), geschickt an die Nacharbeit mit der Angabe.
    karte = next(g for g in stand["gruppen"] if g["hersteller"] == "Importmeldewerk")
    tippe(s, f'.mat-na-karte [data-act="na-melden"][data-i="{i}"]')
    bi_dialog(s, "Fehlendes Produkt melden")
    werte = s.js("['me-her', 'me-mod', 'me-art', 'me-norm', 'me-kat', 'me-note'].map((x) => document.getElementById(x).value)")
    assert werte == ["Importmeldewerk", "Platzhalter Delta", "", "", "", karte["meldung_bemerkung"]], werte
    assert s.js("document.querySelectorAll('#me-kat option').length") > 1             # die Kategorien zur Wahl
    von = len(u.protokoll)
    tippe(s, "dialog[open] #me-ok")
    assert da(s, "!document.querySelector('dialog[open]')", 10), text_von(s, "dialog[open]")
    posts = [p for m, p, _ in u.protokoll[von:] if m == "POST"]
    assert posts == [f"{API}/ordner/{lager}/nacharbeit/melden"], posts
    m = u.sql("SELECT note FROM mat_product_request WHERE manufacturer = 'Importmeldewerk'")
    assert len(m) == 1 and m[0]["note"] == karte["meldung_bemerkung"], m
    assert da(s, f"[...document.querySelectorAll('.mat-na-karte')][{bi_karte(s, 'Importmeldewerk')}].textContent.includes('Gemeldet')", 10)
    assert [k[2] for k in bi_karte_knoepfe(s, bi_karte(s, "Importmeldewerk"))] == ["na-gruppe-zuordnen"]
    # Eine Zeile der Karte „Phantom“ einzeln zuordnen (Suche, Fokus auf „Zuordnen“), danach gleich „übernehmen?“.
    zeile = s.js("[...document.querySelectorAll('#bi-nacharbeit table.mat-na-zeilen tbody tr')].find((r) => r.textContent.includes('PH-BI-3')).dataset.id")
    tippe(s, f'#bi-nacharbeit input.mat-na-wahl[value="{zeile}"]')
    assert text_von(s, "#na-sammel-n") == "1 Zeile ausgewählt"
    tippe(s, "#na-sammel [data-act=na-zeilen-zuordnen]")
    bi_dialog(s, "Produkt zuordnen: 1 Zeile")
    befund = s.tippen("dialog[open] #nz-q", "HMS Beta")
    assert not befund, befund
    assert da(s, "document.querySelector('dialog[open] #nz-treffer .mat-treffer-wahl')", 10), text_von(s, "dialog[open]")
    tippe(s, "dialog[open] #nz-treffer .mat-treffer-wahl")
    assert da(s, "document.activeElement && document.activeElement.id === 'nz-ok'", 5), s.js("document.activeElement.outerHTML")
    tippe(s, "dialog[open] #nz-ok")
    text = bi_dialog(s, "Zugeordnet – übernehmen?")
    assert "1 Zeile zugeordnet." in text and "1 Zeile geprüft: 1 übernehmbar" in text, text
    assert s.js("[...document.querySelectorAll('dialog[open] .dlg-actions .btn')].map((b) => [b.className, b.textContent.trim()])") == \
        [["btn secondary", "Abbrechen"], ["btn mat-knopf-umbruch", "1 Artikel übernehmen"]]
    assert stil(s, "dialog[open] #np-ok", "whiteSpace") == ["normal"]
    tippe(s, "dialog[open] [data-close]")
    alle_zu(s)
    i = bi_karte(s, "Phantom")
    assert "zeilenweise zugeordnet: 1 von 2" in bi_karte_text(s, i) and "nicht im Katalog" in bi_karte_text(s, i), bi_karte_text(s, i)
    assert [k[1] for k in bi_karte_knoepfe(s, i)] == ["Produkt zuordnen", "Fehlendes Produkt melden", "Übernehmen"]
    assert all(k[0] == "btn secondary small" for k in bi_karte_knoepfe(s, i))
    # „Produkt zuordnen“ an der Karte sagt, dass es die zeilenweise Zuordnung ersetzt.
    tippe(s, f'.mat-na-karte [data-act="na-gruppe-zuordnen"][data-i="{i}"]')
    text = bi_dialog(s, "Produkt zuordnen: Nirgendwerk Platzhalter Phantom")
    assert "Das ersetzt die zeilenweise Zuordnung (1 Zeile)" in text, text
    alle_zu(s)
    # „Übernehmen“ an der Karte: prüft genau diese Angabe; „1 Artikel übernehmen“ → Ergebnis breit, Fokus auf dem Titel.
    von = len(u.protokoll)
    tippe(s, f'.mat-na-karte [data-act="na-uebernehmen"][data-i="{i}"]')
    text = bi_dialog(s, "Übernehmen")
    assert "2 Zeilen geprüft: 1 übernehmbar, 1 weiter offen." in text, text
    tippe(s, "dialog[open] #np-ok")
    bi_dialog(s, "Übernommen")
    assert s.js("document.activeElement.tagName + ' ' + document.activeElement.textContent") == "H2 Übernommen"
    assert s.js("document.querySelector('dialog[open]').classList.contains('mat-uebernommen')")
    assert s.js("Math.round(document.querySelector('dialog[open]').getBoundingClientRect().width)") == 820
    assert s.js("[...document.querySelectorAll('dialog[open] .mat-dlg-liste table.mat-angelegt th')].map((t) => t.textContent)")[0] == "Nacharbeit-Nr."
    assert stil(s, "dialog[open] .mat-dlg-liste", "containerType", "containerName") == ["inline-size", "mat-seite"]
    assert BI_NEU_BESCHRIFTEN in text_von(s, "dialog[open]")
    pruefen = [p for m, p, _ in u.protokoll[von:] if m == "POST" and p.endswith("/nacharbeit/pruefen")]
    assert len(pruefen) == 2, pruefen
    alle_zu(s)
    assert not s.js("document.querySelector('#dlg').classList.contains('mat-uebernommen')")
    # Die Material-Verwaltung: „Im Katalog anlegen“ statt „Melden“; ganz zugeordnet heißt die Karte „zugeordnet“.
    als(u, s, "matverwaltung")
    bi_seite(s, lager)
    i = bi_karte(s, "Phantom")
    assert [k[1] for k in bi_karte_knoepfe(s, i)] == ["Produkt zuordnen", "Im Katalog anlegen"], bi_karte_knoepfe(s, i)
    tippe(s, f'.mat-na-karte [data-act="na-gruppe-zuordnen"][data-i="{i}"]')
    bi_dialog(s, "Produkt zuordnen")
    befund = s.tippen("dialog[open] #nz-q", "HMS Beta")
    assert not befund, befund
    assert da(s, "document.querySelector('dialog[open] #nz-treffer .mat-treffer-wahl')", 10)
    tippe(s, "dialog[open] #nz-treffer .mat-treffer-wahl")
    tippe(s, "dialog[open] #nz-ok")
    bi_dialog(s, "Zugeordnet – übernehmen?")
    alle_zu(s)
    assert da(s, f"[...document.querySelectorAll('.mat-na-karte')][{bi_karte(s, 'Phantom')}].querySelector('.mat-na-art').textContent === 'zugeordnet'", 10)
    i = bi_karte(s, "Phantom")
    assert [k[1] for k in bi_karte_knoepfe(s, i)] == ["Produkt zuordnen", "Übernehmen"], bi_karte_knoepfe(s, i)
    als(u, s, "materialwart")
    bi_seite(s, lager)
    # Die Nacharbeits-CSV vor dem Verwerfen (für „schon erledigt“ unten).
    csv_daten = na.get(f"/materialablage/ordner/{lager}/nacharbeit.csv").data
    # Filter „Ordner“: eine Zeile; „alle 3 offenen auswählen (alle Gründe)“ → Verwerfen schickt „alle“.
    tippe(s, '#bi-nacharbeit [data-act=na-filter][data-g="ordner"]')
    assert da(s, "document.querySelector('#bi-nacharbeit [data-act=na-filter][data-g=\"ordner\"]').getAttribute('aria-pressed') === 'true'", 10)
    s.sammeln()
    assert any(a.endswith("/nacharbeit?gruppe=ordner&seite=1") for a, _, _ in s.anfragen)
    assert s.js("document.querySelectorAll('#bi-nacharbeit table.mat-na-zeilen tbody tr').length") == 1
    tippe(s, "#bi-nacharbeit thead input.mat-na-alle")
    assert da(s, "!document.querySelector('#na-sammel [data-act=na-alle-offen]').hidden", 5)
    assert text_von(s, "#na-sammel [data-act=na-alle-offen]") == "alle 3 offenen auswählen (alle Gründe)"
    tippe(s, "#na-sammel [data-act=na-alle-offen]")
    assert text_von(s, "#na-sammel-n") == "alle 3 offenen Zeilen ausgewählt"
    tippe(s, "#na-sammel [data-act=na-verwerfen]")
    # Rot mit „danger“ nur hier, in der Rückfrage (die Werte werden gelöscht) – auf der Seite nie.
    assert da(s, "document.querySelector('dialog[open] #c-ok')", 10), "Rückfrage"
    r = s.js("[...document.querySelectorAll('dialog[open] .btn')].map((b) => [b.className, b.textContent.trim()])")
    assert r == [["btn secondary", "Abbrechen"], ["btn danger", "Verwerfen"]], r
    assert "3 Zeilen verwerfen?" in text_von(s, "dialog[open]")
    tippe(s, "dialog[open] #c-ok")
    assert da(s, "document.querySelector('#bi-nacharbeit h2') && document.querySelector('#bi-nacharbeit h2').textContent === 'Nacharbeit – 0 offen'", 10), \
        text_von(s, "#bi-nacharbeit")
    assert not u.sql("SELECT 1 FROM mat_import_row r JOIN mat_import i ON i.id = r.import_id WHERE i.folder_id = ? "
                     "AND r.status = 'offen'", (lager,))
    assert "Zuletzt erledigt" in text_von(s, "#bi-nacharbeit")
    # Die alte Nacharbeits-CSV noch einmal: die verworfenen Zeilen sind „schon erledigt“; ohne Seriennummer steht „–“.
    bi_datei(s, csv_daten, "nacharbeit.csv")
    bi_bericht(s)
    tippe(s, '#bi-bericht [data-act=bi-reiter][data-r="erledigt"]')
    assert da(s, "document.querySelector('#bi-bericht table.mat-import-zeilen')", 5)
    serien = s.js("[...document.querySelectorAll('#bi-bericht table.mat-import-zeilen td[data-l=Seriennummer]')].map((t) => t.textContent.trim())")
    assert "–" in serien and "ohne" not in serien and "PH-BI-5" in serien, serien


def bi_telefon(u, d, s):
    """Am Telefon (360 px, Container „mat-seite“): kurze Fassung des Abstimmungssatzes, „Datei wählen“ breit, Knöpfe untereinander
    in voller Breite und umbrechend, Kästchen links oben, Auswahlkästchen der Nacharbeit vorn in der Karte, das Ergebnis
    „Übernommen“ als Karten."""
    lager = d["bi_lager"]
    s.b.rufen("Emulation.setDeviceMetricsOverride", width=360, height=740, deviceScaleFactor=1, mobile=True)
    s.b.warten(0.3)
    try:
        # Eine Liste nur für die Nacharbeit: der Knopf sagt es so; danach zwei offene Zeilen für die Karten.
        bi_seite(s, lager)
        bi_datei(s, bi_csv([["Hersteller", "Modell", "Seriennummer"], ["Nirgendwerk", "Platzhalter Omega", "PH-TE-1"],
                            ["Nirgendwerk", "Platzhalter Omega", "PH-TE-2"]]), "telefon.csv")
        bi_bericht(s)
        assert bi_knopf(s) == ["2 Zeilen in die Nacharbeit übernehmen", "btn", False], bi_knopf(s)
        tippe(s, "#bi-bericht [data-act=bi-uebernehmen]")
        assert da(s, "document.querySelector('#bi-bericht .mat-austausch-stand')", 15), text_von(s, "#bi-bericht")
        bi_seite(s, lager)
        assert stil(s, ".mat-import-kontakt .lang", "display") == ["none"] and stil(s, ".mat-import-kontakt .kurz", "display") == ["inline"]
        assert text_von(s, ".mat-import-kontakt .kurz") == "Übernahme abstimmen:"
        knopf, ablage = rechteck(s, ".mat-import .mat-ablage-knopf"), rechteck(s, "#bi-ablage")
        assert stil(s, ".mat-import .mat-ablage-knopf", "display") == ["flex"] and knopf["w"] >= ablage["w"] - 40, (knopf, ablage)
        bi_datei(s, bi_csv([["Hersteller", "Modell", "Kennung"], ["Testwerk", "HMS Beta", "PH-T-1"],
                            ["Nirgendwerk", "Platzhalter Omega", "PH-T-3"]]), "telefon2.csv")
        bi_bericht(s)
        lage = s.js("""(() => { const l = document.querySelector('.mat-import-ohne-serie label.inline').getBoundingClientRect(),
          h = document.querySelector('#bi-ohne-serie').getBoundingClientRect();
          return [Math.round(h.left - l.left), Math.round(h.top - l.top), Math.round(l.height)]; })()""")
        assert lage[0] <= 2 and lage[1] <= 6 and lage[2] > 30, lage                       # Kästchen links oben, Satz daneben
        assert stil(s, ".mat-import-ohne-serie label.inline", "display") == ["flex"]
        knoepfe = s.js("""[...document.querySelectorAll('#bi-bericht .mat-import-knoepfe .btn')].map((b) => {
          const r = b.getBoundingClientRect(), p = b.parentElement.getBoundingClientRect();
          return [Math.round(r.width), Math.round(p.width), getComputedStyle(b).whiteSpace, b.scrollWidth <= b.clientWidth]; })""")
        assert len(knoepfe) == 2 and all(k[0] == k[1] and k[2] == "normal" and k[3] for k in knoepfe), knoepfe
        assert s.js("(() => { const k = document.querySelectorAll('#bi-bericht .mat-import-knoepfe .btn'); "
                    "return k[1].getBoundingClientRect().top > k[0].getBoundingClientRect().bottom; })()")       # untereinander
        # Nacharbeit als Karten: das Auswahlkästchen vorn (order −3) – links in der ersten Zeile der Karte.
        zellen = s.js("""(() => { const tr = document.querySelector('#bi-nacharbeit table.mat-na-zeilen tbody tr');
          const w = tr.querySelector('td.mat-k-wahl'), r = w.getBoundingClientRect();
          const zeile = [...tr.cells].filter((c) => c !== w && c.getClientRects().length).map((c) => c.getBoundingClientRect())
            .filter((x) => Math.abs(x.top - r.top) < 20);
          return [getComputedStyle(w).order, zeile.length, zeile.every((x) => x.left >= r.right - 1),
                  Math.round(r.top - tr.getBoundingClientRect().top)]; })()""")
        assert zellen[0] == "-3" and zellen[1] >= 1 and zellen[2] and zellen[3] < 30, zellen
        # Das Ergebnis „Übernommen“ im Dialog: Karten (ohne Tabellenkopf), der Dialog nicht auf 820 px.
        i = bi_karte(s, "Omega")
        tippe(s, f'.mat-na-karte [data-act="na-gruppe-zuordnen"][data-i="{i}"]')
        bi_dialog(s, "Produkt zuordnen")
        befund = s.tippen("dialog[open] #nz-q", "HMS Beta")
        assert not befund, befund
        assert da(s, "document.querySelector('dialog[open] #nz-treffer .mat-treffer-wahl')", 10)
        tippe(s, "dialog[open] #nz-treffer .mat-treffer-wahl")
        tippe(s, "dialog[open] #nz-ok")
        bi_dialog(s, "Zugeordnet – übernehmen?")
        np = s.js("(() => { const b = document.querySelector('dialog[open] #np-ok'); return [getComputedStyle(b).whiteSpace, b.scrollWidth <= b.clientWidth]; })()")
        assert np == ["normal", True], np
        tippe(s, "dialog[open] #np-ok")
        bi_dialog(s, "Übernommen")
        dlg = s.js("""(() => { const d = document.querySelector('dialog[open]'), t = d.querySelector('.mat-dlg-liste table.mat-angelegt');
          return [Math.round(d.getBoundingClientRect().width) <= 360, getComputedStyle(t.querySelector('thead')).display,
                  getComputedStyle(t.querySelector('tbody tr')).display]; })()""")
        assert dlg[0] and dlg[1] == "none" and dlg[2] != "table-row", dlg
        alle_zu(s)
    finally:
        s.b.rufen("Emulation.setDeviceMetricsOverride", width=1280, height=900, deviceScaleFactor=1, mobile=False)
        s.b.warten(0.3)


def bestandsimport(u, d, s):
    bi_aufbauen(u, d)
    bi_einstieg(u, d, s)
    bi_neue_liste(u, d, s)
    bi_ohne_serie(u, d, s)
    bi_hinweise(u, d, s)
    bi_nacharbeit(u, d, s)
    bi_telefon(u, d, s)


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        d = aufbauen(u)
        global_aufbauen(u, d)
        freigaben_aufbauen(u, d)
        for breite, hoehe, touch in GROESSEN:
            los = time.time()
            s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
            try:
                zweig(u, d, s, breite, touch)
                kategorie_filter(d, s, breite, touch)
                artikel_dialog(u, d, s, breite)
                if not touch:
                    # Die Abläufe der Freigaben einmal (sie ändern Freigaben), die Maße je Größe.
                    freigaben_anlegen(u, d, s)
                    freigaben_person(u, d, s)
                    freigaben_befristet(u, d, s)
                    freigaben_leitstelle(u, d, s)
                freigaben_mass(u, d, s, breite, touch)
                if touch:
                    leerzustand(s, d)
                else:
                    globalsuche(u, d, s)      # zuletzt: meldet die Seite am Ende als Mitglied an
                ohne_fehler(s)
            finally:
                s.schliessen()
            mehr = "" if touch else ", Nutzerverwaltung und Suche außerhalb des Bereichs"
            print(f"Ordnerseite, Filter, Artikeldialoge, Freigaben{mehr} {breite}×{hoehe}{' Touch' if touch else ''}: bestanden "
                  f"({time.time() - los:.1f} s)")
        # Der Katalog (Funktion „katalog“) zuletzt und einmal: seine Gliederungen stünden sonst in den Zielen der
        # Abläufe oben, und die Abläufe ändern Produkte und Artikel.
        los = time.time()
        katalog_aufbauen(u, d)
        s = u.seite("materialwart", 1280, 900, False, angebot=False)
        try:
            katalog_regel(u, d, s)
            katalog_bemerkung(u, d, s)
            katalog_bestandteile(u, d, s)
            katalog_produktwechsel(u, d, s)
            katalog_import(u, d, s)               # legt Kategorie und Produkte an
            ohne_fehler(s)
            print(f"Katalog: Name und Bemerkung, Bestandteile, Produktwechsel, Katalogimport 1280×900: bestanden "
                  f"({time.time() - los:.1f} s)")
            los = time.time()
            bestandsimport(u, d, s)               # eigene Gliederung; zuletzt, kurz auch 360×740
            ohne_fehler(s)
        finally:
            s.schliessen()
        print(f"Bestandsimport 1280×900 und 360×740: bestanden ({time.time() - los:.1f} s)")
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
    print(json.dumps({"ok": True}))
