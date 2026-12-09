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
Alle Namen und Nummern sind Platzhalter."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, formular_neu, freigeben, jpeg, katalog_grund, neuer_artikel, ordner,  # noqa: E402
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


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        d = aufbauen(u)
        global_aufbauen(u, d)
        for breite, hoehe, touch in GROESSEN:
            los = time.time()
            s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
            try:
                zweig(u, d, s, breite, touch)
                kategorie_filter(d, s, breite, touch)
                artikel_dialog(u, d, s, breite)
                if touch:
                    leerzustand(s, d)
                else:
                    globalsuche(u, d, s)      # zuletzt: meldet die Seite am Ende als Mitglied an
                ohne_fehler(s)
            finally:
                s.schliessen()
            print(f"Ordnerseite, Filter, Artikeldialoge{'' if touch else ' und Suche außerhalb des Bereichs'} "
                  f"{breite}×{hoehe}{' Touch' if touch else ''}: bestanden "
                  f"({time.time() - los:.1f} s)")
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
    print(json.dumps({"ok": True}))
