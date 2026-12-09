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
Alle Namen und Nummern sind Platzhalter."""
import json
import os
import sys
import time
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, formular_neu, freigeben, heute, jpeg, katalog_grund, neuer_artikel, ordner,  # noqa: E402
                      pruefung_festschreiben, unterschrift_hinterlegen)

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
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close())")
    s.b.warten(0.15)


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
    assert s.js("document.querySelector('.mat-gefiltert').textContent").startswith("Gefiltert: Status „gesperrt“")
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
    kann ein gleich danach geöffneter Dialog in diesen Schritt geraten (unter Last einmal rot, 09.12.2026)."""
    s.js("document.querySelectorAll('dialog[open]').forEach((x) => x.close())")
    assert da(s, "!document.querySelector('dialog[open]') && !(history.state && history.state.stroemisOverlay)", 5), \
        s.js("JSON.stringify(history.state)")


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
        assert da(s, "!(history.state && history.state.stroemisOverlay)", 5), s.js("JSON.stringify(history.state)")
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
        tippe(s, "dialog[open] [data-close]")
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
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
    print(json.dumps({"ok": True}))
