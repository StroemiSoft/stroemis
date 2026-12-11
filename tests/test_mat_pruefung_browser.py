"""Prüfen im Browser:  python tests/test_mat_pruefung_browser.py  oder  pytest tests/test_mat_pruefung_browser.py

Die Prüfseite, der Artikelkopf mit fremdem Entwurf, „Artikel anlegen“, „Artikel bearbeiten“ nach der ersten Prüfung, der
Unterschrift-Dialog im Profil und die Einstellung „Bald fällig“ in der Leitstelle in der echten App (Server im Faden,
tests/einfuehrung_browser.Umgebung) in Chromium – ohne Chromium „übersprungen“ mit rc 0. Je Baustein einmal gemessen
(Grundsatz 3 des Plans „Tests der Materialablage nach Funktion umbauen“): Was früher als Quelltext von material.js,
material.css, unterschrift.js und admin.js geprüft wurde (test_plan_p5d_pruefung, test_plan_p6_pruefung,
test_material_reste::test_unterschrift_fokus, test_material_vor_merge::test_bald_faellig_bereich), steht hier als
Verhalten. Die Schnittstelle prüft test_mat_pruefung.py.

  1. Prüfseite bei 390 × 844 Touch und 1280 × 900 Maus (Plan Phase 5d F27/F29/F30/F31, Phase 6 F9/F18/F33): Angaben zur
     Prüfung, „nicht zutreffend“, Pfadzeile neben „☰“, Speicherstand in der Leiste, Ergebnis/Grund/Nächste als Entwurf
     am Server (keepalive, nichts im Fenster), Fokus auf „Foto“, Festschreiben; Foto mit sprechendem Alternativtext
     (B-N1); Unterschrift-Dialog im Profil (Fokus nicht auf „Abbrechen“).
  2. Artikelseite mit fremder offener Prüfung bei 320–430 px Touch und am Rechner (N1, F19/B13), „Nutzung:“ (F22),
     „Artikel bearbeiten“ nach der ersten Prüfung (B8: Platzhalter lesbar), „Artikel anlegen“ (F14).
  3. Leitstelle: „Bald fällig“ nur 0–365 Tage.
  4. Mängel, Verlust, Meine PSA (Funktion „mangel_psa“, seit 09.12.2026; ersetzt die Quelltext-Vergleiche aus
     test_material_mangel, test_material_verlust_melden und test_material_reste): Dialog „Mangel melden“ für Materialwart
     und Leser (Fotos, Pflichtfeld, Quittung), Banner mit „Weiterlesen“, Marke in Liste und Suche, Kasten der Übersicht,
     Häkchen im Festschreib-Dialog samt Meldung dazwischen (409), „wieder offen“, „Verlust melden“, „Sperren (Rückruf)“,
     „Meine PSA“ mit und ohne Modulstufe, „fremd“ nach dem QR-Scan, Konto löschen, Knopf „Produktmeldungen“. Die
     Schnittstelle dazu prüft test_mat_mangel_psa.py.
  5. Echtheit prüfen (Funktion „nachweis“, seit 09.12.2026; ersetzt die Quelltext-Vergleiche aus
     test_material_nach_merge::test_pruefseite_texte und test_material_uiux_u2::test_b10_echtheit_pruefen): Knopf auf
     „Prüfungen“, „Prüfen“ ohne Datei, Prüfprotokoll, Lebenslauf und fremdes PDF, Fehler nur im Ergebniskasten (kein
     Toast), ohne Anmeldung. Die Schnittstelle dazu prüft test_mat_nachweis.py.
  6. Lebensdauer und Aussonderung (Funktion „lebensdauer“, seit 09.12.2026; ersetzt test_material_lebensdauer::test_browser
     und die Quelltext-Vergleiche aus test_material_lebensdauer::test_statisch, test_material_aussondern::
     test_oberflaeche_statisch und test_material_a4_n5::test_oberflaeche_statisch): Lebensdauerfeld am Artikel, Nutzung
     im Prüfformular (vorausgewählt, Vorschau, 44 px nur am Finger), Seite „Lebensdauer nach Nutzung“ (neu berechnen nur
     die Plattform-Verwaltung), Startklasse im Ordnerdialog, Filter „Lebensende in 12 Monaten“ und „Aussonderung
     empfohlen“, Hinweis der Übersicht, Marke, Banner, Dialog „Aussondern“, Ergebnisse als Radiogruppe, Sätze über den
     Knopfzeilen. Die Schnittstelle dazu prüft test_mat_lebensdauer.py.
Alle Namen und Nummern sind Platzhalter."""
import json
import os
import re
import sys
import time
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, festschreiben, formular_neu, freigeben, heute, jpeg, katalog_grund,  # noqa: E402
                      neuer_artikel, nutzung_setzen, starten, unterschrift_hinterlegen)


# --- Hilfen -------------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


def ohne_fehler(s, erlaubt=()):
    """Keine Fehler in der Konsole – außer Zeilen mit einem der Teile in erlaubt (eine erwartete Antwort wie 409)."""
    s.sammeln()
    s.fehler[:] = [f for f in s.fehler if not any(e in f for e in erlaubt)]          # erledigt – nicht noch einmal
    fehler = [f for f in s.fehler if "favicon" not in f]
    assert not fehler, fehler


def ohne_angebot(s):
    """Das Angebot der Übung (schwebende Karte, nach jedem Laden wieder) weg – es läge über der Leiste."""
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); "
         "document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def zum_ende(s):
    s.js("document.querySelector('.mat-abschluss-ende').scrollIntoView({ block: 'end' }); true")
    s.ruhe(1.0)


def ruhig(s, sel, sek=5):
    """Wartet, bis das Element an seinem Platz steht (zweimal nacheinander dasselbe Rechteck) – die Abschlussleiste klappt
    nach einer Wahl mit einem Bild Verzögerung um, ein Klick dazwischen ginge daneben."""
    ende, vorher = time.monotonic() + sek, None
    while time.monotonic() < ende:
        jetzt = s.js(f"JSON.stringify((() => {{ const b = document.querySelector({json.dumps(sel)}).getBoundingClientRect(); "
                     "return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; })())")
        if jetzt == vorher:
            return True
        vorher = jetzt
        s.b.warten(0.2)
    return False


def server(u, sql, args, erwartet, sek=5):
    """Wartet, bis die Datenbank den erwarteten Wert zeigt (das Speichern läuft gebündelt im Hintergrund)."""
    ende = time.monotonic() + sek
    while True:
        z = u.sql(sql, args)[0]
        wert = tuple(z[k] for k in z.keys())
        if wert == erwartet or time.monotonic() > ende:
            return wert
        time.sleep(0.1)


def rgb(text):
    return [int(x) for x in re.findall(r"\d+", text)[:3]]


def kontrast(a, b):
    def hell(c):
        k = [x / 255 for x in c]
        k = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in k]
        return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]
    h1, h2 = sorted((hell(a), hell(b)), reverse=True)
    return (h1 + 0.05) / (h2 + 0.05)


# Mitschnitt der Anfragen der Seite (Methode, Pfad, keepalive, Körper) – über einen Umschlag um window.fetch.
MITSCHNITT = """(() => { if (window.__anfragen) return true; window.__anfragen = []; const f = window.fetch;
  window.fetch = (u, i) => { i = i || {}; window.__anfragen.push({ m: i.method || 'GET', u: String(u), k: !!i.keepalive,
    b: typeof i.body === 'string' ? i.body : null }); return f(u, i); }; return true; })()"""
GEWAEHLT = ("[...document.querySelectorAll('.mat-ergebnis [role=radio]')].filter((b) => b.getAttribute('aria-checked') "
            "=== 'true').map((b) => b.dataset.e)")
# Sichtbarer Text eines Knopfs (ohne das, was nur Bildschirmleser hören).
SICHTBAR = ("((b) => [...b.querySelectorAll('span')].filter((x) => x.getBoundingClientRect().width > 1)"
            ".map((x) => x.textContent).join('') || b.textContent.trim())")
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


# --- Aufbau -------------------------------------------------------------------------------------------------------------

def aufbauen(u):
    """Katalog mit Formularen für Gurte und Karabiner; in „Übung Gliederung“ ein Lager mit drei Gurten (kurze
    Seriennummern), der Prüfer liest und prüft dort; eine offene Prüfung des Prüfers am ersten Gurt; eine
    festgeschriebene Prüfung mit Mangel und Foto an einem Karabiner."""
    # Herkunft: test_plan_p5d_seiten.py::aufbauen (von test_plan_p6_pruefung benutzt) und test_plan_p5d_pruefung.py::test_browser.
    from einfuehrung_browser import PASSWORT, mail
    ids = katalog_grund(u.adm)
    formular_neu(u.adm, {"kategorie_id": ids["gurte"]}, "Platzhalter-Formular Gurte",
                 [{"text": "Platzhalter Band", "art": "yesno", "soll": "nein"}])
    formular_neu(u.adm, {"kategorie_id": ids["karabiner"]}, "Platzhalter-Formular", [
        {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 1", "art": "yesno", "soll": "ja"},
        {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 2", "art": "yesno", "soll": "ja"}])
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter Lager", "kind": "standort", "parent_id": gid})
    assert r.status_code == 201, r.get_json()
    lager = r.json["ordner"]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, gid, u.ids["pruefer"], recht)
    unterschrift_hinterlegen(u.app, u.ids["pruefer"])
    artikel = [neuer_artikel(u.adm, ids["gurt"], lager, serial_no=f"PLATZH-NR-{n:04d}", manufactured_on="2025-01")
               for n in range(3)]
    p = u._anmelden(mail("pruefer"), PASSWORT)
    assert starten(p, artikel[0]["id"]).status_code == 201
    # Festgeschrieben mit Mangel und Foto (für den Alternativtext und „Artikel bearbeiten“ nach der ersten Prüfung).
    k = neuer_artikel(u.adm, ids["hms"], lager, serial_no="PLATZH-FOTO")
    pr = starten(p, k["id"]).json["pruefung"]
    punkt = pr["punkte"][0]["id"]
    assert p.put(f"{API}/pruefungen/{pr['id']}/punkte/{punkt}",
                 json={"wert": "nein", "notiz": "Platzhalter Bemerkung"}).status_code == 200
    r = p.post(f"{API}/pruefungen/{pr['id']}/punkte/{punkt}/foto", data={"file": (jpeg(), "platzhalter.jpg")},
               headers=H, content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    r = festschreiben(p, pr["id"], ergebnis="instandsetzen")
    assert r.status_code == 200, r.get_json()
    return {**ids, "gid": gid, "lager": lager, "artikel": [a["id"] for a in artikel], "p": p,
            "fest": k["id"], "fest_pid": pr["id"]}


# --- 1. Prüfseite ------------------------------------------------------------------------------------------------------

def pruefseite(u, d, breite, hoehe, touch, zweite_sitzung):
    """Eine Prüfung von Anfang bis Festschreiben. F31: Angaben zur Prüfung am Telefon zugeklappt (44 px am Finger),
    breit offen ohne die Zeile; Titel in Anführungszeichen, Urkundennummer ohne Klammern. F27: „nicht zutreffend“
    ausgeschrieben, im schmalen Inhalt „n. z.“ mit dem „i“ an „Prüfpunkte“. F18: „☰“ und der Zurück-Link in einer Zeile
    (Schublade, unter 1024 px). F9: nach einer Antwort „Gespeichert HH:MM“ in der klebenden Leiste. F33: mit Ergebnis und
    Mangel ohne Foto ausgegraut (0,55) – der Klick führt zum Foto des Punkts (F29); die Statuszeile höchstens zwei
    Zeilen. F30: Ergebnis, Grund und „Nächste Prüfung“ gehen als Entwurf an den Server (keepalive), nichts davon ins
    Fenster; neu laden und eine zweite Sitzung sehen sie; ein Klick auf das gewählte Ergebnis nimmt es zurück;
    Festschreiben schickt nur die Bemerkung, danach kein PUT mehr."""
    # Herkunft: test_plan_p5d_pruefung.py::ablauf und ::test_statisch, test_plan_p6_pruefung.py::pruefung und
    # ::test_statisch (F9, F18, F33).
    a = neuer_artikel(u.adm, d["hms"], d["lager"], serial_no=f"PLATZH-P-{breite}")
    r = starten(d["p"], a["id"])
    assert r.status_code == 201, r.get_json()
    pid = r.json["pruefung"]["id"]
    ids = {x["text"]: x["id"] for x in r.json["pruefung"]["punkte"]}
    punkt = f"#pp-{ids['Platzhalter Punkt 1']}"
    wo = (breite, touch)
    schmal = breite < 600
    s = u.seite("pruefer", breite, hoehe, touch, angebot=False)
    try:
        s.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.5)
        assert da(s, "document.querySelector('.mat-punkt')", 15), wo
        ohne_angebot(s)
        s.js(MITSCHNITT)
        s.ruhe(0.6)
        # F18
        z = s.js(PFADZEILE)
        if breite < 1024:
            assert z["oben"] and z["knopfTrifft"] and z["linkTrifft"], (wo, z)
            assert abs(z["knopf"]["o"] - z["link"]["o"]) <= 2 and z["link"]["l"] >= z["knopf"]["r"] + 6, (wo, z)
            assert z["knopf"]["u"] - z["knopf"]["o"] >= 44 and z["h1"]["o"] >= z["knopf"]["u"], (wo, z)
        else:
            assert not z["oben"] and z["knopf"] is None and z["linkTrifft"], (wo, z)
        # F31
        k = s.js("""(() => { const d = document.querySelector('details.mat-pr-angaben'), su = d.querySelector('summary');
          return { offen: d.open, zeile: getComputedStyle(su).display !== 'none', h: su.getBoundingClientRect().height,
                   meta: document.querySelector('.mat-pr-meta').textContent.replace(/\\s+/g, ' '),
                   seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })()""")
        assert k["offen"] is (not schmal) and k["zeile"] is schmal, (wo, k)
        assert "Formular „Platzhalter-Formular“, Version 1 · Prüfer" in k["meta"], (wo, k)
        assert "· Urkundennummer UEBUNG-1 ·" in k["meta"] and "(Urkundennummer" not in k["meta"], (wo, k)
        assert k["seitlich"] <= 0, (wo, k)
        if schmal:
            if touch:
                assert k["h"] >= 44, (wo, k)
            assert (befund := s.klick("details.mat-pr-angaben > summary")) is None, (wo, befund)
            assert da(s, "document.querySelector('details.mat-pr-angaben').open"), wo
            assert (befund := s.klick("details.mat-pr-angaben > summary")) is None, (wo, befund)
            assert da(s, "!document.querySelector('details.mat-pr-angaben').open"), wo
        # F27
        nz = s.js(f"[...document.querySelectorAll('[data-befund=nicht_zutreffend], .mat-alle-nz')].map({SICHTBAR})")
        assert nz and set(nz) == {"n. z." if schmal else "nicht zutreffend"}, (wo, nz)
        assert bool(s.js("document.querySelector('.mat-punkte h2 .mat-nz-info').getClientRects().length")) is schmal, wo
        hoehen = s.js("[...new Set([...document.querySelectorAll('.mat-wahl3 button')].map((b) => "
                      "Math.round(b.getBoundingClientRect().height)))]")
        assert len(hoehen) == 1, (wo, "Umschalter ungleich hoch", hoehen)

        # F9: erst kein Stand in der Leiste, nach der Antwort der kurze Stand im Bild, der Satz am Ende außerhalb.
        st = s.js(LEISTE)
        assert st["text"] == "" and st["ende"], (wo, st)
        s.js(f"document.querySelector('{punkt}').scrollIntoView({{ block: 'center' }}); true")
        s.ruhe(0.6)
        assert (befund := s.klick(f'{punkt} [data-wert="nein"]')) is None, (wo, befund)
        assert da(s, f"document.querySelector('{punkt}.mangel')"), wo
        assert s.warte("/^Gespeichert \\d\\d:\\d\\d$/.test(document.getElementById('pr-stand-leiste').textContent)", 10), \
            (wo, s.js(LEISTE))
        st = s.js(LEISTE)
        assert st["imBild"] and st["inLeiste"] and st["ende"], (wo, st)
        assert s.js("document.getElementById('pr-stand').textContent").startswith("Alles ist gespeichert"), wo
        # F33: ohne Ergebnis ausgegraut (wie bisher), mit Ergebnis und offenem Pflichtfoto ebenfalls.
        k = s.js(OK_KNOPF)
        assert k["aus"] == "true" and not k["trotzdem"] and "Wähle ein Ergebnis." in k["hinweis"], (wo, k)
        zum_ende(s)
        assert ruhig(s, '.mat-ergebnis [data-e="instandsetzen"]'), wo
        assert (befund := s.klick('.mat-ergebnis [data-e="instandsetzen"]')) is None, (wo, befund)
        assert da(s, "document.getElementById('pr-ok').hasAttribute('data-trotzdem')"), (wo, s.js(OK_KNOPF))
        k = s.js(OK_KNOPF)
        assert k["aus"] == "true" and k["deckkraft"] == "0.55", (wo, k)
        assert k["hinweis"] == "1 Mangel ohne Foto · 1 Mangel ohne Bemerkung", (wo, k)
        # F30: das Ergebnis am Server, nicht im Fenster, kein Erklärabsatz.
        sql = "SELECT draft_result, COALESCE(reason, '') FROM mat_inspection WHERE id = ?"
        assert server(u, sql, (pid,), ("instandsetzen", ""))[0] == "instandsetzen", wo
        assert s.warte("document.getElementById('pr-stand').textContent.startsWith('Alles ist gespeichert')", 10), wo
        assert "Fenster" not in s.js("document.getElementById('pr-stand').textContent"), wo
        assert s.js("Object.keys(sessionStorage).filter((k) => k.startsWith('stroemis-mat-pruefung-'))") == [], wo
        # F29: „Festschreiben“ führt zu „Foto“ des Mangels; kein Dialog; die Statuszeile ganz lesbar.
        assert ruhig(s, "#pr-ok"), wo
        assert (befund := s.klick("#pr-ok")) is None, (wo, befund)
        ziel = f"{punkt} input[data-foto][capture]"
        assert s.warte(f"document.activeElement === document.querySelector('{ziel}')", 10), (wo, s.js(
            "[document.activeElement.tagName, document.activeElement.className]"), s.js(OK_KNOPF))
        assert not s.js("Boolean(document.querySelector('dialog[open]'))"), wo
        s.ruhe(1.0)
        h = s.js("""(() => { const h = document.getElementById('pr-hinweis');
          return { text: h.textContent, voll: h.scrollHeight <= h.clientHeight + 1,
                   zeilen: Math.round(h.getBoundingClientRect().height / parseFloat(getComputedStyle(h).lineHeight)) }; })()""")
        assert h["text"] == "1 Mangel ohne Foto · 1 Mangel ohne Bemerkung" and h["voll"] and h["zeilen"] <= 2, (wo, h)

        # Neu laden und (einmal) eine zweite Sitzung: das Ergebnis kommt vom Server.
        s.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.5)
        assert da(s, "document.querySelector('.mat-punkt')", 15), wo
        ohne_angebot(s)
        s.js(MITSCHNITT)
        assert s.warte(f"JSON.stringify({GEWAEHLT}) === '[\"instandsetzen\"]'", 15), (wo, s.js(GEWAEHLT))
        if zweite_sitzung:
            s2 = u.seite("pruefer", 1280, 900, False, angebot=False)
            try:
                s2.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.5)
                assert s2.warte(f"JSON.stringify({GEWAEHLT}) === '[\"instandsetzen\"]'", 15), (wo, s2.js(GEWAEHLT))
            finally:
                s2.schliessen()
        # Mangel weg: der Knopf ist frei. „instandsetzen“ ohne Mangel braucht einen Grund – getippt geht er an den Server.
        s.js(f"document.querySelector('{punkt}').scrollIntoView({{ block: 'center' }}); true")
        s.ruhe(0.8)
        assert (befund := s.klick(f'{punkt} [data-wert="ja"]')) is None, (wo, befund)
        assert da(s, "!document.getElementById('pr-ok').hasAttribute('aria-disabled') && "
                     "!document.getElementById('pr-ok').hasAttribute('data-trotzdem')"), (wo, s.js(OK_KNOPF))
        zum_ende(s)
        assert ruhig(s, "#pr-ok"), wo
        assert (befund := s.klick("#pr-ok")) is None, (wo, befund)
        assert da(s, "document.querySelector('dialog[open] #fs-grund')", 15), wo
        # Pflicht in der Beschriftung; leer festgeschrieben meldet das Feld den Grund (aus test_module_uiux_verhalten.py::
        # test_a2_fehler_am_feld, Umbau C1).
        assert s.js("document.querySelector('dialog[open] label[for=\"fs-grund\"]').textContent") == "Grund (Pflicht – ohne Mangel)", wo
        assert (befund := s.klick("dialog[open] #fs-ok")) is None, (wo, befund)
        assert da(s, "document.getElementById('fs-grund').getAttribute('aria-invalid') === 'true'", 10), wo
        assert s.js("document.querySelector('dialog[open] .feld-fehler').textContent") == "Ohne Mangel braucht „instandsetzen“ einen Grund.", wo
        assert s.tippen("dialog[open] #fs-grund", "Platzhalter Grund") is None
        assert server(u, sql, (pid,), ("instandsetzen", "Platzhalter Grund")) == ("instandsetzen", "Platzhalter Grund"), wo
        assert (befund := s.klick("dialog[open] [data-close]")) is None, (wo, befund)
        assert da(s, "!document.querySelector('dialog[open]')"), wo
        # Ein Klick auf das gewählte Ergebnis nimmt es zurück – auch am Server.
        zum_ende(s)
        assert ruhig(s, '.mat-ergebnis [data-e="instandsetzen"]'), wo
        assert (befund := s.klick('.mat-ergebnis [data-e="instandsetzen"]')) is None, (wo, befund)
        assert s.warte(f"{GEWAEHLT}.length === 0 && document.getElementById('pr-ok').getAttribute('aria-disabled') === 'true'",
                       10), (wo, s.js(GEWAEHLT))
        assert server(u, sql, (pid,), (None, "Platzhalter Grund"))[0] is None, wo

        # Festschreiben mit „einsatzbereit“ und eigener „Nächster Prüfung“: es gilt der Stand am Server.
        assert ruhig(s, '.mat-ergebnis [data-e="einsatzbereit"]'), wo
        assert (befund := s.klick('.mat-ergebnis [data-e="einsatzbereit"]')) is None, (wo, befund)
        assert s.warte(f"JSON.stringify({GEWAEHLT}) === '[\"einsatzbereit\"]' && "
                       "!document.querySelector('#pr-ok').hasAttribute('aria-disabled')", 10), wo
        assert ruhig(s, "#pr-ok"), wo
        assert (befund := s.klick("#pr-ok")) is None, (wo, befund)
        assert da(s, "document.querySelector('dialog[open] #fs-due')", 15), wo
        frueher = (heute() + timedelta(days=100)).strftime("%d.%m.%Y")
        assert s.js(f"""(() => {{ const f = document.querySelector('dialog[open] #fs-due'); f.value = '{frueher}';
          f.dispatchEvent(new Event('change', {{ bubbles: true }})); return true; }})()"""), wo
        zaehler = len(u.protokoll)
        assert (befund := s.klick("dialog[open] #fs-ok")) is None, (wo, befund)
        assert da(s, "!document.querySelector('dialog[open]') && !document.querySelector('#pr-ok')", 20), wo
        z = u.sql("SELECT result, next_due_on, draft_result, draft_next_due_on FROM mat_inspection WHERE id = ?", (pid,))[0]
        iso = "-".join(reversed(frueher.split(".")))
        assert tuple(z[k] for k in z.keys()) == ("einsatzbereit", iso, None, None), (wo, dict(z))
        # Das Datum ging vorher als Feld des Entwurfs (PUT, keepalive), die Anfrage selbst nennt nur die Bemerkung;
        # danach kein PUT mehr.
        s.ruhe(1.5)
        anfragen = s.js("window.__anfragen")
        # Die Felder des Abschlusses gehen mit keepalive (sie kommen auch an, wenn die Seite gerade geht).
        puts = [x for x in anfragen if x["m"] == "PUT" and x["u"].endswith(f"/pruefungen/{pid}")]
        assert puts and all(x["k"] for x in puts), (wo, puts)
        assert any(json.loads(x["b"]) == {"next_due_on": iso} for x in puts), (wo, puts)
        fest = [x for x in anfragen if x["m"] == "POST" and x["u"].endswith(f"/pruefungen/{pid}/festschreiben")]
        assert len(fest) == 1 and set(json.loads(fest[0]["b"])) == {"bemerkung"}, (wo, fest)
        # Erst ist alles gesendet, dann wird festgeschrieben.
        datum = [i for i, x in enumerate(anfragen) if x["m"] == "PUT" and x["b"] and json.loads(x["b"]) == {"next_due_on": iso}]
        assert datum and max(datum) < anfragen.index(fest[0]), (wo, anfragen)
        danach = [x[:2] for x in u.protokoll[zaehler:] if x[0] in ("PUT", "POST")]
        post = ("POST", f"/api/material/pruefungen/{pid}/festschreiben")
        assert danach.count(post) == 1 and not [x for x in danach[danach.index(post) + 1:] if x[0] == "PUT"], (wo, danach)
        assert not waagerecht(s), wo
        ohne_fehler(s)

        # B-N1: Das Foto am Prüfpunkt sagt, wozu es gehört.
        s.oeffnen(f"/materialablage/pruefung/{d['fest_pid']}", warten=0.5)
        assert da(s, "document.querySelector('img.mat-mini')", 15), wo
        assert s.js("document.querySelector('img.mat-mini').alt") == "Foto zum Mangel: Platzhalter Punkt 1", wo

        # Unterschrift im Profil: Fokus am Rechner auf der Zeichenfläche, am Finger auf dem Titel – nie auf „Abbrechen“.
        # Herkunft: test_material_reste.py::test_unterschrift_fokus (Reste vor dem finalen Test, 5).
        s.oeffnen("/profil", warten=0.5)
        assert da(s, "!document.getElementById('us-zeichnen').disabled", 15), wo
        assert (befund := s.klick("#us-zeichnen")) is None, (wo, befund)
        assert da(s, "document.querySelector('dialog[open] canvas')"), wo
        s.ruhe(0.3)
        f = s.js("""(() => { const a = document.activeElement; return { tag: a.tagName, us: a.dataset.us || '',
          ab: document.querySelector('dialog[open] [data-us="ab"]').textContent.trim() }; })()""")
        assert f == {"tag": "H2" if touch else "CANVAS", "us": "", "ab": "Abbrechen"}, (wo, f)
        assert (befund := s.klick('dialog[open] [data-us="ab"]')) is None, (wo, befund)
        assert da(s, "!document.querySelector('dialog[open]')"), wo
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- 2. Artikelseite, Artikeldialoge ---------------------------------------------------------------------------------------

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


def artikel_fremder_entwurf(u, d):
    """N1: Bei jeder Breite von 320 bis 430 px (Touch) stehen „ansehen“ und „Reservierung aufheben“ in einer Zeile, je 44 px
    hoch, und ein Tipp auf die Mitte trifft den Knopf selbst. F19/B13: Kein Stück beginnt eine Zeile mit sichtbarem Punkt;
    mitten in der Zeile steht er da. Am Rechner dieselben Regeln, auch nach schmaler Ziehen."""
    # Herkunft: test_plan_p6_pruefung.py::artikel_fremder_entwurf und ::test_statisch (N1, F19/B13).
    aid = d["artikel"][0]
    s = u.seite("matverwaltung", 360, 780, True, angebot=False)
    try:
        vorn = mitten = 0
        for breite in range(320, 431, 10):
            s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=780, deviceScaleFactor=1, mobile=True)
            s.oeffnen(f"/materialablage/artikel/{aid}", warten=0.5)
            assert da(s, "document.querySelector('.mat-artikeltitel p.small .lnk')"), breite
            s.ruhe(0.5)
            s.js("document.querySelector('.mat-artikeltitel p.small').scrollIntoView({ block: 'center' }); true")
            a = s.js(ARTIKELKOPF)
            assert [k["text"] for k in a["knoepfe"]] == ["ansehen", "Reservierung aufheben"], (breite, a)
            assert abs(a["knoepfe"][0]["oben"] - a["knoepfe"][1]["oben"]) <= 2, (breite, a)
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
        ohne_fehler(s)
    finally:
        s.schliessen()


def artikel_rechner(u, d):
    """Am Rechner: Artikelkopf wie am Telefon, auch nach schmaler Ziehen (ResizeObserver); F22 „Nutzung:“ in der
    Lebensdauer; B8: nach der ersten Prüfung sind die Stammdaten in „Artikel bearbeiten“ Lesefelder, ihr Platzhalter „–“
    lesbar (Kontrast mindestens 4,5 : 1); F14: in „Artikel anlegen“ ist das Produkt als Pflicht gekennzeichnet."""
    # Herkunft: test_plan_p6_pruefung.py::artikel_fremder_entwurf (Rechner), ::artikel_anlegen, ::test_statisch (F14,
    # F22, B8).
    s = u.seite("matverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/artikel/{d['artikel'][0]}", warten=0.5)
        assert da(s, "document.querySelector('.mat-artikeltitel p.small .lnk')"), "Rechner"
        for breite in (1280, 700, 1280):
            s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=900, deviceScaleFactor=1, mobile=False)
            s.ruhe(0.6)
            a = s.js(ARTIKELKOPF)
            assert all(st["vorn"] != st["sichtbar"] and st["vorn"] == (st["punktLinks"] < 0) for st in a["stuecke"]), (breite, a)
            assert all(k["trifft"] for k in a["knoepfe"]), (breite, a)
        # F22
        ld = s.js("document.querySelector('.mat-ld').textContent.replace(/\\s+/g, ' ')")
        assert re.search(r" · Nutzung: \S", ld), ld

        # B8: Artikel nach der ersten Prüfung bearbeiten.
        s.oeffnen(f"/materialablage/artikel/{d['fest']}", warten=0.5)
        assert da(s, "document.querySelector('[data-act=\"bearbeiten\"]')", 15)
        assert (befund := s.klick('[data-act="bearbeiten"]')) is None, befund
        assert da(s, "document.querySelector('dialog[open] .mat-festblock #ad-kauf')"), "Dialog „bearbeiten“"
        f = s.js("""(() => { const e = document.querySelector('dialog[open] .mat-festblock #ad-kauf'), p = getComputedStyle(e, '::placeholder');
          return { ro: e.readOnly, wert: e.value, platz: e.placeholder, farbe: p.color, deckkraft: p.opacity,
                   grund: getComputedStyle(e).backgroundColor }; })()""")
        assert f["ro"] and f["wert"] == "" and f["platz"] == "–" and f["deckkraft"] == "1", f
        assert kontrast(rgb(f["farbe"]), rgb(f["grund"])) >= 4.5, f
        assert (befund := s.klick("dialog[open] [data-close]")) is None, befund

        # F14
        s.oeffnen(f"/materialablage/artikel/neu?ordner={d['lager']}", warten=0.5)
        assert da(s, "document.querySelector('#an-q')"), "Formular"
        f = s.js("""(() => { const q = document.getElementById('an-q');
          return { label: document.querySelector('label[for="an-q"]').textContent, pflicht: q.getAttribute('aria-required') }; })()""")
        assert f == {"label": "Produkt aus dem Katalog (Pflicht)", "pflicht": "true"}, f
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- 3. Leitstelle -------------------------------------------------------------------------------------------------------

def leitstelle_bald_faellig(u):
    """„Bald fällig“ (MATERIAL_BALD_FAELLIG_TAGE) nimmt in der Leitstelle nur ganze Zahlen von 0 bis 365."""
    # Herkunft: test_material_vor_merge.py::test_bald_faellig_bereich (Regex auf admin.js).
    from einfuehrung_browser import treiber
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
    try:
        s.b.cookie("session", treiber().anmelden(u.basis, "admin@example.org", "geheim123"))
        s.oeffnen("/leitstelle", warten=0.5)
        assert da(s, "document.getElementById('reiter-einstellungen')", 15)
        assert (befund := s.klick("#reiter-einstellungen")) is None, befund
        sel = 'input[data-k="MATERIAL_BALD_FAELLIG_TAGE"]'
        assert da(s, f"document.querySelector('{sel}')", 15), "Feld „Bald fällig“"
        f = s.js(f"(() => {{ const e = document.querySelector('{sel}'); return [e.type, e.min, e.max, e.step]; }})()")
        assert f == ["number", "0", "365", "1"], f
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- 4. Mängel, Verlust, Meine PSA (Funktion „mangel_psa“) -------------------------------------------------------------
# Hier statt in einer eigenen …_browser.py: Für die Funktion fällt keine alte Browserdatei weg (Entscheidung 3 des Plans);
# die Freiprüfung mit Häkchen gehört ohnehin zur Prüfseite. Ein Chromium, die Konten wechseln per Cookie. Ersetzt die
# Quelltext-Vergleiche aus test_material_mangel.py::test_oberflaeche_statisch, test_material_verlust_melden.py::
# test_oberflaeche und ::test_meine_psa_verloren (material.js), test_material_reste.py::test_mangeltext_weiterlesen und
# ::test_produktmeldungen, test_material_uiux_u2.py::test_b5_b14_mangel (B5). Die Schnittstelle prüft
# test_mat_mangel_psa.py.

LESER = "uebung-leser@example.invalid"
OHNE = "uebung-ohne@example.invalid"                       # ohne Modulstufe: nur „Meine PSA“
MARKUP = 'Platzhalter <b>fett</b> & "Zeichen" <img src=x onerror=alert(1)>'
BEISEITE = "Leg ihn sofort beiseite (aus Fahrzeug oder Lager) und gib ihn deinem Materialwart."

# Der oberste offene Dialog: Titel, Text der Warnung, Hilfe, Felder und Knöpfe (rote Hauptknöpfe = class „btn“ ohne
# secondary).
DIALOG = r"""(() => { const d = [...document.querySelectorAll('dialog[open]')].pop(); if (!d) return null;
  const q = (s) => d.querySelector(s), t = (e) => e ? e.textContent.replace(/\s+/g, ' ').trim() : null;
  const k = [...d.querySelectorAll('button.btn, a.btn')].filter((b) => b.getClientRects().length);
  const f = q('#mg-fotos'), tx = q('#mg-text'), sd = q('#sd-text');
  return { h2: t(q('h2')), text: t(d), warnung: t(q('.mat-mangel-warnung')), hilfe: t(q('#mg-text-hilfe')), kopf: t(q('#mg-fotos-kopf')),
           maxlength: tx ? tx.maxLength : null, accept: f ? f.accept : null, multiple: f ? f.multiple : null,
           capture: f ? f.hasAttribute('capture') : null, select: d.querySelectorAll('select').length,
           sdLabel: t(q('label[for="sd-text"]')), sdMax: sd ? sd.maxLength : null, sdWert: sd ? sd.value : null,
           haupt: k.filter((b) => !b.classList.contains('secondary')).map((b) => b.textContent.trim()),
           danger: d.querySelectorAll('.btn.danger').length, ghost: d.querySelectorAll('.btn.ghost').length,
           fokus: document.activeElement ? document.activeElement.id : null }; })()"""
# n Fotos (kleine JPEGs) in die Dateiwahl des Mangel-Dialogs – wie eine Wahl in der Galerie.
FOTOS = r"""(async () => { const c = document.createElement('canvas'); c.width = 64; c.height = 48;
  c.getContext('2d').fillRect(0, 0, 64, 48); const b = await new Promise((r) => c.toBlob(r, 'image/jpeg'));
  const dt = new DataTransfer(); for (let i = 0; i < %d; i++) dt.items.add(new File([b], `platzhalter-${Date.now()}-${i}.jpg`, { type: 'image/jpeg' }));
  const i = document.querySelector('dialog[open] #mg-fotos'); i.files = dt.files; i.dispatchEvent(new Event('change', { bubbles: true }));
  return true; })()"""
# Farbe eines Tokens aus :root, so wie der Browser sie rechnet (Probe-Element) – keine festen Werte im Test.
TOKEN = r"""((name, art) => { const e = document.createElement('span'); e.style[art || 'color'] = `var(${name})`;
  document.body.appendChild(e); const w = getComputedStyle(e)[art || 'color']; e.remove(); return w; })"""


def _als(u, s, adresse, passwort=None):
    """Dieselbe Seite unter einem anderen Konto – über den gemeinsamen Wechsel in mat_welt (leere Seite, kein sendBeacon,
    laufende Anfragen abwarten)."""
    from mat_welt import als
    als(u, s, "admin" if passwort else adresse)


def _rolle(rolle):
    from einfuehrung_browser import mail
    return mail(rolle)


def _klick(s, sel):
    s.js(f"(() => {{ const e = [...document.querySelectorAll({json.dumps(sel)})].find((x) => x.getClientRects().length); "
         "if (e) e.scrollIntoView({ block: 'center' }); })()")
    befund = s.klick(sel)
    assert befund is None, befund


def _text(s, sel):
    return s.js(f"((document.querySelector({json.dumps(sel)}) || {{}}).textContent || '').replace(/\\s+/g, ' ').trim()")


def _dialog_zu(s):
    assert s.dialoge_zu(), s.js("JSON.stringify(history.state)")


def _toast(s):
    assert da(s, "document.querySelector('#toast') && document.querySelector('#toast').textContent.trim()", 10)
    return _text(s, "#toast")


def _artikel(u, s, iid, warten="#mat-artikel-titel, .mat-artikeltitel h1"):
    s.oeffnen(f"/materialablage/artikel/{iid}", warten=0.4)
    assert da(s, f"document.querySelector({json.dumps(warten)})", 15), iid
    ohne_angebot(s)


def _posts(u, von, teil):
    return [x for x in u.protokoll[von:] if x[0] == "POST" and x[1].endswith(teil)]


def mangel_aufbauen(u, d):
    """Im Lager „Platzhalter Mangellager“ der Übungsgliederung sechs Karabiner (PLATZH-MG-1 … -6) und ein Karabiner eines
    eigenen Produkts mit laufendem Rückruf; ein Leser (lesen an der Gliederung), ein Konto ohne Modulstufe. PLATZH-MG-3
    (wird als verloren gemeldet) und PLATZH-MG-4 sind dem Übungskonto „mitglied“ zugeordnet, an PLATZH-MG-4 steht eine
    Bemerkung mit Markup; PLATZH-MG-5 dem Konto ohne Modulstufe. An
    PLATZH-MG-6 ist die Freiprüfung einer Meldung später zu „instandsetzen“ berichtigt (wieder offen)."""
    from einfuehrung_browser import PASSWORT
    from mat_welt import mangel_melden, ordner, produkt_neu
    gid = d["gid"]
    lager = ordner(u.adm, gid, "Platzhalter Mangellager")
    r = u.adm.post("/api/admin/users", json={"email": LESER, "password": PASSWORT, "name": "Übungskonto leser",
                                             "rechte": {"material": 1}})
    assert r.status_code == 201, r.get_json()
    leser_id = r.json["user"]["id"]
    freigeben(u.adm, gid, leser_id, "lesen")
    r = u.adm.post("/api/admin/users", json={"email": OHNE, "password": PASSWORT, "name": "Übungskonto ohne",
                                             "rechte": {"material": 0}})
    assert r.status_code == 201, r.get_json()
    ohne_id = r.json["user"]["id"]
    m = {n: neuer_artikel(u.adm, d["hms"], lager, serial_no=f"PLATZH-MG-{n}")["id"] for n in range(1, 7)}
    for n, uid in ((3, u.ids["mitglied"]), (4, u.ids["mitglied"]), (5, ohne_id)):
        assert u.adm.put(f"{API}/artikel/{m[n]}/zuordnung", json={"user_id": uid}).status_code == 200
    u.sql("UPDATE mat_item SET notes = ? WHERE id = ?", (MARKUP, m[4]))
    mv = u._anmelden(_rolle("matverwaltung"), PASSWORT)
    rr_produkt = produkt_neu(mv, d["karabiner"], "Platzhalter Rückrufkarabiner", "PLATZH-RR")
    rr = neuer_artikel(u.adm, rr_produkt, lager, serial_no="PLATZH-RR-1")["id"]
    r = mv.post(f"{API}/produkte/{rr_produkt}/rueckrufe", json={"title": "Platzhalter-Rückruf", "mail": False})
    assert r.status_code == 201, r.get_json()
    # Wieder offen: gemeldet, freigeprüft mit Häkchen, die Freiprüfung zu „instandsetzen“ berichtigt.
    p = d["p"]
    assert mangel_melden(mv, m[6], "Platzhalter: Naht offen").status_code == 201
    mid = u.sql("SELECT id FROM mat_defect_report WHERE item_id = ?", (m[6],))[0]["id"]
    pr = starten(p, m[6]).json["pruefung"]
    for punkt in pr["punkte"]:
        assert p.put(f"{API}/pruefungen/{pr['id']}/punkte/{punkt['id']}", json={"wert": "ja"}).status_code == 200
    assert festschreiben(p, pr["id"], ergebnis="einsatzbereit", maengel_gesehen=[mid]).status_code == 200
    r = p.post(f"{API}/pruefungen/{pr['id']}/berichtigen", json={"grund": "Platzhalter: falsch bewertet"})
    assert r.status_code == 201, r.get_json()
    ber = r.json["pruefung"]["id"]
    assert festschreiben(p, ber, ergebnis="instandsetzen", grund="Platzhalter: doch Schaden").status_code == 200
    inv = {iid: u.sql("SELECT inventory_no FROM mat_item WHERE id = ?", (iid,))[0]["inventory_no"] for iid in [*m.values(), rr]}
    return {"m": m, "rr": rr, "inv": inv, "leser_id": leser_id, "mv": mv, "ber6": ber,
            "leser": u._anmelden(LESER, PASSWORT), "wart": u._anmelden(_rolle("materialwart"), PASSWORT)}


def mangel_dialog(u, d, x, s):
    """Materialwart (verwaltet) am freien Artikel: „Zuordnen“ sagt, dass die Person Mängel melden kann; „Mangel melden“
    öffnet den Dialog – Warnung ohne „gib ihn deinem Materialwart“ (B5), Pflichttext mit Höchstlänge wie im Dienst, Fotos
    ohne capture (Kamera oder Galerie), gesammelt bis zur Höchstzahl, „Melden und sperren“ als einzige rote Fläche (nicht
    danger). Ohne Text Fehler am Feld und keine Anfrage. Danach steht die Quittung oben (fokussiert, kein Toast), genau eine
    Meldung mit drei Fotos und dem Text wörtlich – im Banner maskiert; „Mangel melden“ und „Aussondern“ ausgegraut mit Satz;
    die Marke „Mangel“ in der Liste „Gesperrt“ und in den Suchvorschlägen."""
    from app.material.services import mangel
    iid, inv = x["m"][1], x["inv"][x["m"][1]]
    _als(u, s, _rolle("materialwart"))
    _artikel(u, s, iid, ".mat-pruefknoepfe [data-act=mangel]")
    _klick(s, "[data-act=zuordnen]")
    assert da(s, "document.querySelector('dialog[open]')"), "Dialog „Zuordnen“"
    assert "kann Mängel melden (das sperrt)" in s.js(DIALOG)["text"], s.js(DIALOG)["text"]
    _dialog_zu(s)
    _klick(s, ".mat-pruefknoepfe [data-act=mangel]")
    assert da(s, "document.querySelector('dialog[open] #mg-text')"), "Dialog „Mangel melden“"
    g = s.js(DIALOG)
    assert g["h2"] == f"Mangel melden – {inv}", g
    assert g["warnung"].startswith("Mit dem Melden wird der Artikel sofort gesperrt.") and \
        "Leg ihn sofort beiseite (aus Fahrzeug oder Lager). Freigeben" in g["warnung"] and "Materialwart" not in g["warnung"], g
    assert g["hilfe"] == "Mit Beschreibung und Fotos – Materialwarte und Prüfer bekommen eine Mail.", g
    assert g["maxlength"] == mangel.TEXT_MAX and g["kopf"] == f"Fotos (bis zu {mangel.MAX_FOTOS})", g
    assert g["accept"] == "image/*" and g["multiple"] is True and g["capture"] is False, g
    assert g["haupt"] == ["Melden und sperren"] and g["danger"] == 0 and g["ghost"] == 0, g
    assert da(s, "document.activeElement && document.activeElement.id === 'mg-text'"), "Fokus im Textfeld"
    # Ohne Beschreibung: Fehler am Feld, nichts geht hinaus.
    von = len(u.protokoll)
    _klick(s, "dialog[open] #mg-ok")
    assert da(s, "!document.querySelector('#mg-text-fehler').hidden"), "Fehler am Feld"
    f = s.js("[document.querySelector('#mg-text-fehler').textContent, document.querySelector('#mg-text').getAttribute('aria-invalid'), "
             "document.activeElement.id]")
    assert f == ["Bitte beschreib, was dir aufgefallen ist.", "true", "mg-text"], f
    # Fotos: zwei, dann noch zwei – mehr als drei nimmt die Liste nicht; die Eingabe ist danach leer und gesperrt.
    s.js(FOTOS % 2)
    assert da(s, "document.querySelectorAll('#mg-fotos-liste li').length === 2"), "zwei Fotos"
    assert _text(s, "#mg-fotos-stand") == "2 Fotos gewählt" and s.js("document.querySelector('#mg-fotos').value") == ""
    s.js(FOTOS % 2)
    assert da(s, "document.querySelectorAll('#mg-fotos-liste li').length === 3"), "drei Fotos"
    assert _text(s, "#mg-fotos-stand") == f"{mangel.MAX_FOTOS} von {mangel.MAX_FOTOS} Fotos – mehr gehen nicht"
    assert s.js("document.querySelector('#mg-fotos').disabled") is True
    assert _toast(s) == f"Höchstens {mangel.MAX_FOTOS} Fotos."
    assert not _posts(u, von, f"/artikel/{iid}/mangel")
    assert s.tippen("dialog[open] #mg-text", MARKUP) is None
    s.js("document.getElementById('toast').textContent = ''")
    _klick(s, "dialog[open] #mg-ok")
    assert da(s, "!document.querySelector('dialog[open]') && document.querySelector('.mat-mangel-quittung')", 15), "Quittung"
    q = s.js("""(() => { const q = document.querySelector('.mat-mangel-quittung');
      return [q.textContent, q.getAttribute('role'), q.getAttribute('tabindex'), document.activeElement === q]; })()""")
    assert q == ["Gemeldet – der Artikel ist gesperrt. Es ging keine Mail hinaus. Leg ihn beiseite, bis ein Prüfer ihn ansieht.",
                 "status", "-1", True], q
    assert not _text(s, "#toast").startswith("Gemeldet"), _text(s, "#toast")
    assert len(_posts(u, von, f"/artikel/{iid}/mangel")) == 1
    z = u.sql("SELECT description, photos_json FROM mat_defect_report WHERE item_id = ?", (iid,))
    assert len(z) == 1 and z[0]["description"] == MARKUP and len(json.loads(z[0]["photos_json"])) == 3, z
    # Banner: Text wörtlich (maskiert), Melder, drei Fotos, „beiseitelegen“ ohne „beim Materialwart abgeben“.
    b = s.js("""(() => { const b = document.querySelector('.mat-mangel-banner'), t = b.querySelector('.mat-mangel-text');
      return { titel: b.querySelector('.mat-mangel-titel').textContent, text: t.textContent, kinder: t.children.length,
               fotos: b.querySelectorAll('.mat-mangel-fotos img').length,
               zeile: [...b.querySelectorAll('.mat-mangel-zeile')].pop().textContent.replace(/\\s+/g, ' ') }; })()""")
    assert b["titel"].startswith("MANGEL GEMELDET am ") and b["titel"].endswith(" · von Übungskonto materialwart"), b
    farbe = s.js(f"""(() => {{ const c = getComputedStyle(document.querySelector('.mat-mangel-banner'));
      return [c.backgroundColor, c.color, {TOKEN}('--status-gesperrt', 'backgroundColor'), {TOKEN}('--status-gesperrt-auf')]; }})()""")
    assert farbe[0] == farbe[2] and farbe[1] == farbe[3], farbe
    assert b["text"] == MARKUP and b["kinder"] == 0 and b["fotos"] == 3, b
    assert b["zeile"].startswith("Nicht verwenden – beiseitelegen. Freigeben kann ihn nur ein Prüfer"), b
    grund = x["wart"].get(f"{API}/artikel/{iid}").json["artikel"]["aussondern"]["grund"]
    k = s.js("""(() => { const m = [...document.querySelectorAll('.mat-pruefknoepfe button')].find((b) => b.textContent === 'Mangel melden');
      const a = [...document.querySelectorAll('.mat-pruefknoepfe button')].find((b) => b.textContent === 'Aussondern');
      return { m: [m.disabled, m.getAttribute('aria-describedby'), m.dataset.act || null], a: [a.disabled, a.getAttribute('aria-describedby')],
               schon: document.getElementById('mat-schon-gemeldet').textContent, hilfe: document.getElementById('mat-aussondern-hilfe').textContent }; })()""")
    assert k["m"] == [True, "mat-schon-gemeldet", None] and k["a"] == [True, "mat-aussondern-hilfe"], k
    assert re.fullmatch(r"Du hast am \d\d\.\d\d\.\d{4} schon gemeldet – ein Prüfer sieht es sich an\.", k["schon"]), k
    assert k["hilfe"] == grund == mangel.NUR_GEMELDET, (k, grund)
    # Marke „Mangel“ in der Liste „Gesperrt“ (Baustein einmal gemessen) und in den Vorschlägen der Suche.
    gesperrt = u.sql("SELECT id FROM mat_folder WHERE parent_id = ? AND system_kind = 'gesperrt'", (d["gid"],))[0]["id"]
    s.oeffnen(f"/materialablage/ordner/{gesperrt}", warten=0.4)
    assert da(s, "document.querySelector('.mat-mangel-marke')", 15), "Marke in der Liste"
    mk = s.js(f"""(() => {{ const e = document.querySelector('.mat-mangel-marke'), c = getComputedStyle(e);
      return [e.textContent, e.title, c.backgroundColor, c.color, {TOKEN}('--status-gesperrt', 'backgroundColor'),
              {TOKEN}('--status-gesperrt-auf')]; }})()""")
    assert mk[:2] == ["Mangel", "Mangel gemeldet"] and mk[2] == mk[4] and mk[3] == mk[5], mk
    # Kasten der Übersicht: der Kurztext maskiert.
    s.oeffnen("/materialablage", warten=0.4)
    assert da(s, "document.querySelector('.mat-mangel-kasten .mat-mangel-kurz')", 15), "Kasten mit Kurztext"
    kurz = s.js("[...document.querySelectorAll('.mat-mangel-kasten .mat-mangel-kurz')].map((e) => [e.textContent, e.children.length])")
    assert [k for k in kurz if k[0].startswith("Platzhalter <b>fett</b>")] and all(n == 0 for _, n in kurz), kurz
    s.js("(() => { const f = document.querySelector('form.mat-suche input[name=\"q\"]'); f.focus(); return true; })()")
    assert s.tippen("form.mat-suche input[name=\"q\"]", inv) is None
    assert da(s, "[...document.querySelectorAll('form.mat-suche [role=option]')].some((o) => o.querySelector('.mat-mangel-marke'))",
              10), s.js("document.querySelector('form.mat-suche').innerText")
    ohne_fehler(s)


def mangel_leser(u, d, x, s):
    """Leser (lesen, kein Materialwart): Warnung mit „gib ihn deinem Materialwart“, Quittung „sag deinem Materialwart
    Bescheid“, Banner „beim Materialwart abgeben“, „Ergänzungen bitte direkt an den Materialwart“. Ein langer Text steht
    eingeklappt mit „Weiterlesen“ (aria-expanded, aria-controls) und klappt auf und zu. Die fremde Meldung sieht er nur als
    Zeitpunkt; im Kasten der Übersicht die eigene mit Kurztext, die fremde ohne – Kasten und Banner in den Farben der
    Tokens."""
    iid, fremd = x["m"][2], x["m"][1]
    lang = ("Platzhalter Beschreibung " * 80).strip()                                          # 1 999 Zeichen
    _als(u, s, LESER)
    _artikel(u, s, iid, ".mat-pruefknoepfe [data-act=mangel]")
    _klick(s, ".mat-pruefknoepfe [data-act=mangel]")
    assert da(s, "document.querySelector('dialog[open] #mg-text')"), "Dialog „Mangel melden“"
    g = s.js(DIALOG)
    assert BEISEITE in g["warnung"] and g["haupt"] == ["Melden und sperren"], g
    assert s.tippen("dialog[open] #mg-text", lang) is None
    _klick(s, "dialog[open] #mg-ok")
    assert da(s, "!document.querySelector('dialog[open]') && document.querySelector('.mat-mangel-quittung')", 15), "Quittung"
    assert _text(s, ".mat-mangel-quittung") == ("Gemeldet – der Artikel ist gesperrt. Es ging keine Mail hinaus – sag deinem "
                                               "Materialwart Bescheid und gib ihm den Artikel.")
    assert _text(s, ".mat-mangel-banner .mat-mangel-zeile").startswith(
        "Nicht verwenden – beiseitelegen und beim Materialwart abgeben."), _text(s, ".mat-mangel-banner .mat-mangel-zeile")
    assert _text(s, "#mat-schon-gemeldet").endswith("schon gemeldet – ein Prüfer sieht es sich an. Ergänzungen bitte direkt "
                                                     "an den Materialwart.")
    LANG = """(() => { const k = document.querySelector('[data-act="mangel-weiterlesen"]'), t = document.getElementById(k.getAttribute('aria-controls'));
      const r = t.querySelector('.mat-mangel-rest'), p = t.querySelector('.mat-mangel-punkte');
      return { knopf: k.textContent, auf: k.getAttribute('aria-expanded'), rest: r.hidden, punkte: p.hidden,
               sichtbar: t.innerText.length, ganz: t.textContent.replace(' …', ''), klasse: k.className }; })()"""
    w = s.js(LANG)
    assert w["knopf"] == "Weiterlesen" and w["auf"] == "false" and w["rest"] is True and w["punkte"] is False, w
    assert w["sichtbar"] < 600 and w["ganz"] == lang and w["klasse"] == "btn secondary small", w
    assert s.js("getComputedStyle(document.querySelector('.mat-mangel-banner .mat-mangel-mehr')).margin") == "2px 0px 10px"
    _klick(s, '[data-act="mangel-weiterlesen"]')
    w = s.js(LANG)
    assert w["knopf"] == "Weniger anzeigen" and w["auf"] == "true" and w["rest"] is False and w["punkte"] is True, w
    assert w["sichtbar"] >= len(lang), w
    _klick(s, '[data-act="mangel-weiterlesen"]')
    assert s.js(LANG)["auf"] == "false"
    # Am Telefon (Touch) ist „Weiterlesen“ so hoch wie jeder Knopf im Inhalt (mindestens 44 px).
    t = u.seite("mitglied", 390, 844, True, angebot=False)
    try:
        _als(u, t, LESER)
        _artikel(u, t, iid, '[data-act="mangel-weiterlesen"]')
        h = t.js("['[data-act=\"mangel-weiterlesen\"]', '.mat-pruefknoepfe .btn'].map((q) => Math.round(document.querySelector(q).getBoundingClientRect().height))")
        assert min(h) >= 44, h
    finally:
        t.schliessen()
    # Die Meldung des Materialwarts: nur der Zeitpunkt.
    _artikel(u, s, fremd, ".mat-mangel-banner")
    b = s.js("""(() => { const b = document.querySelector('.mat-mangel-banner');
      return [b.querySelector('.mat-mangel-titel').textContent, b.querySelector('.mat-mangel-text').textContent,
              b.querySelector('.mat-mangel-text').classList.contains('mat-mangel-verborgen'), b.querySelectorAll('img').length]; })()""")
    assert b[0].startswith("MANGEL GEMELDET am ") and " · von " not in b[0], b
    assert b[1:] == ["Was gemeldet wurde, sehen nur Prüfer und Materialwart.", True, 0], b
    # Kasten der Übersicht: eigene Meldung mit Kurztext, fremde ohne.
    s.oeffnen("/materialablage", warten=0.4)
    assert da(s, "document.querySelector('.mat-mangel-kasten li')", 15), "Kasten „Gemeldete Mängel“"
    kasten = s.js(f"""(() => {{ const k = document.querySelector('.mat-mangel-kasten'), c = getComputedStyle(k);
      return {{ zeilen: [...k.querySelectorAll('li')].map((l) => [l.querySelector('a').getAttribute('href'), Boolean(l.querySelector('.mat-mangel-kurz'))]),
               rand: [c.borderLeftWidth, c.borderLeftColor, {TOKEN}('--status-gesperrt-text')] }}; }})()""")
    zeilen = dict(kasten["zeilen"])
    assert zeilen[f"/materialablage/artikel/{iid}"] is True and zeilen[f"/materialablage/artikel/{fremd}"] is False, kasten
    assert kasten["rand"][0] == "6px" and kasten["rand"][1] == kasten["rand"][2], kasten
    ohne_fehler(s)


def mangel_festschreiben(u, d, x, s):
    """Prüfer am gesperrten Artikel mit zwei Meldungen: „Mangel melden“ im Menü „Mehr“ öffnet den Dialog für einen schon
    gesperrten Artikel (Knopf „Melden“), „Verlust melden“ fehlt. In der Prüfung je Meldung ein Hinweis; „Festschreiben“
    erst nach je einem Häkchen – ein Tipp auf den ausgegrauten Knopf springt zum ersten offenen. Kommt inzwischen eine
    Meldung dazu, lädt die Prüfung neu (Hinweis des Dienstes); danach gehen genau die abgehakten Meldungen mit und der
    Artikel ist frei. Wieder offen nach einer Berichtigung: der Link im Banner weiß und unterstrichen."""
    from app.material.services import mangel
    iid = x["m"][1]
    assert x["leser"].post(f"{API}/artikel/{iid}/mangel", headers=H, json={"beschreibung": "Platzhalter vom Leser"}).status_code == 201
    _als(u, s, _rolle("pruefer"))
    _artikel(u, s, iid, ".mat-artikeltitel .mat-menue")
    menue = s.js("[...document.querySelectorAll('.mat-artikeltitel .mat-menue [role=menuitem] strong')].map((e) => e.textContent)")
    assert "Mangel melden" in menue and "Verlust melden" not in menue, menue
    _klick(s, ".mat-artikeltitel .mat-menue > summary")
    _klick(s, '.mat-artikeltitel .mat-menue [data-act="mangel"]')
    assert da(s, "document.querySelector('dialog[open] #mg-text')"), "Dialog am gesperrten Artikel"
    g = s.js(DIALOG)
    assert g["warnung"].startswith("Der Artikel ist schon gesperrt.") and g["haupt"] == ["Melden"], g
    _dialog_zu(s)
    p = d["p"]
    pr = starten(p, iid).json["pruefung"]
    for punkt in pr["punkte"]:
        assert p.put(f"{API}/pruefungen/{pr['id']}/punkte/{punkt['id']}", json={"wert": "ja"}).status_code == 200
    assert p.put(f"{API}/pruefungen/{pr['id']}", json={"ergebnis": "einsatzbereit"}).status_code == 200
    nutzung_setzen(p, pr["id"])
    s.oeffnen(f"/materialablage/pruefung/{pr['id']}", warten=0.5)
    assert da(s, "document.querySelectorAll('.mat-mangel-banner').length === 2", 15), "zwei Hinweise"
    ohne_angebot(s)
    s.js(MITSCHNITT)
    h = s.js("[...document.querySelectorAll('.mat-mangel-banner')].map((b) => [b.querySelector('.mat-mangel-titel').textContent, "
             "[...b.querySelectorAll('.mat-mangel-zeile')].pop().textContent])")
    assert all(t.startswith("GEMELDETER MANGEL vom ") and z == "Mit „einsatzbereit“ hebst du die Sperre auf (Freiprüfung) "
               "und erledigst die Meldung." for t, z in h), h
    HAKEN = """(() => { const k = document.querySelector('dialog[open] #fs-ok'), h = [...document.querySelectorAll('dialog[open] input[data-mangel]')];
      return { aus: k.getAttribute('aria-disabled'), sprung: k.dataset.sprung || null, ids: h.map((e) => +e.dataset.mangel),
               labels: h.map((e) => e.closest('label').textContent.replace(/\\s+/g, ' ').trim()),
               fokus: document.activeElement.dataset ? +document.activeElement.dataset.mangel || null : null }; })()"""

    def festschreiben_oeffnen(n):
        zum_ende(s)
        assert ruhig(s, "#pr-ok")
        assert s.klick("#pr-ok") is None
        assert da(s, f"document.querySelectorAll('dialog[open] input[data-mangel]').length === {n}", 15), n
        return s.js(HAKEN)
    f = festschreiben_oeffnen(2)
    ids = [z["id"] for z in u.sql("SELECT id FROM mat_defect_report WHERE item_id = ? ORDER BY id", (iid,))]
    assert f["ids"] == ids and f["aus"] == "true" and f["sprung"] == "input[data-mangel]:not(:checked)", f
    assert all(re.fullmatch(r"Gemeldeten Mangel vom \d\d\.\d\d\.\d{4} geprüft", t) for t in f["labels"]), f
    _klick(s, f'dialog[open] input[data-mangel="{ids[0]}"]')
    assert s.js(HAKEN)["aus"] == "true"
    _klick(s, "dialog[open] #fs-ok")
    assert da(s, f"document.activeElement === document.querySelector('dialog[open] input[data-mangel=\"{ids[1]}\"]')"), s.js(HAKEN)
    assert not [a for a in s.js("window.__anfragen") if a["u"].endswith("/festschreiben")]
    # Inzwischen meldet die Material-Verwaltung noch etwas: Festschreiben mit beiden Häkchen lädt neu.
    dazwischen = ("Platzhalter dazwischen " * 30).strip()                                 # lang: nur der Banner am Artikel kürzt
    assert x["mv"].post(f"{API}/artikel/{iid}/mangel", headers=H, json={"beschreibung": dazwischen}).status_code == 201
    _klick(s, f'dialog[open] input[data-mangel="{ids[1]}"]')
    assert s.js(HAKEN)["aus"] is None
    _klick(s, "dialog[open] #fs-ok")
    assert da(s, "!document.querySelector('dialog[open]') && document.querySelectorAll('.mat-mangel-banner').length === 3", 15)
    assert _toast(s) == mangel.MANGEL_NEU
    texte = s.js("[...document.querySelectorAll('.mat-mangel-banner .mat-mangel-text')].map((e) => e.textContent)")
    assert dazwischen in texte and not s.js("document.querySelector('[data-act=\"mangel-weiterlesen\"]')"), texte
    alle = [z["id"] for z in u.sql("SELECT id FROM mat_defect_report WHERE item_id = ? ORDER BY id", (iid,))]
    f = festschreiben_oeffnen(3)
    assert f["ids"] == alle, f
    for mid in alle:
        _klick(s, f'dialog[open] input[data-mangel="{mid}"]')
    _klick(s, "dialog[open] #fs-ok")
    assert da(s, "!document.querySelector('dialog[open]') && !document.querySelector('#pr-ok')", 20), "festgeschrieben"
    fest = [json.loads(a["b"]) for a in s.js("window.__anfragen") if a["m"] == "POST" and a["u"].endswith("/festschreiben")]
    assert [sorted(b.get("maengel_gesehen", [])) for b in fest] == [ids, alle], fest
    z = u.sql("SELECT COUNT(*) AS n FROM mat_defect_report WHERE item_id = ? AND closed_inspection_id = ?", (iid, pr["id"]))
    assert z[0]["n"] == 3 and u.sql("SELECT lock_state FROM mat_item WHERE id = ?", (iid,))[0]["lock_state"] == "frei"
    # Erledigt: eingeklappt unter „Gemeldete Mängel“, auch der lange Text ganz.
    _artikel(u, s, iid, ".mat-mangel-alt")
    alt = s.js("[document.querySelector('.mat-mangel-alt > summary').textContent, [...document.querySelectorAll('.mat-mangel-alt .mat-text')]"
               ".map((e) => e.textContent), Boolean(document.querySelector('[data-act=\"mangel-weiterlesen\"]'))]")
    assert alt[0] == "3 erledigte Meldungen" and dazwischen in alt[1] and alt[2] is False, alt
    # Wieder offen (PLATZH-MG-6): Link auf die Berichtigung im Banner – weiß und unterstrichen wie im Rückruf-Banner.
    _artikel(u, s, x["m"][6], ".mat-mangel-wieder a")
    w = s.js(f"""(() => {{ const a = document.querySelector('.mat-mangel-wieder a'), c = getComputedStyle(a);
      return [a.textContent, a.getAttribute('href'), a.parentElement.textContent.replace(/\\s+/g, ' '), c.color,
              c.textDecorationLine, {TOKEN}('--weiss')]; }})()""")
    assert w[:2] == ["Freiprüfung später berichtigt", f"/materialablage/pruefung/{x['ber6']}"], w
    assert "(jetzt: instandsetzen) – die Meldung ist wieder offen" in w[2] and w[3] == w[5] and w[4] == "underline", w
    neu6 = starten(p, x["m"][6]).json["pruefung"]["id"]                                   # und im Hinweis der Prüfung
    s.oeffnen(f"/materialablage/pruefung/{neu6}", warten=0.5)
    assert da(s, "document.querySelector('.mat-mangel-banner .mat-mangel-wieder a')", 15), "Hinweis „wieder offen“"
    assert s.js("document.querySelector('.mat-mangel-wieder a').getAttribute('href')") == f"/materialablage/pruefung/{x['ber6']}"
    ohne_fehler(s, erlaubt=[f"status of 409 (CONFLICT) {u.basis}/api/material/pruefungen/{pr['id']}/festschreiben"])


def verlust_und_rueckruf(u, d, x, s):
    """Prüfer am freien Artikel: Menü „Mehr“ mit „Mangel melden“ vor „Verlust melden“ (je mit Satz), kein „Sperren“.
    „Verlust melden“: Dialog ohne Auswahl mit Titel „… als verloren melden“, Folgen, Freitext bis 300 Zeichen, Hauptaktion
    „Verlust melden“; danach Toast, Marke „verloren“ und Banner „Taucht er wieder auf“. Rückruf-Banner: „Sperren (Rückruf)“
    mit Titel, Knopf und Toast „wegen Rückruf“, der Titel des Rückrufs vorbelegt."""
    iid, inv = x["m"][3], x["inv"][x["m"][3]]
    _als(u, s, _rolle("pruefer"))
    _artikel(u, s, iid, ".mat-artikeltitel .mat-menue")
    menue = s.js("[...document.querySelectorAll('.mat-artikeltitel .mat-menue [role=menuitem]')].map((e) => [e.querySelector('strong').textContent, "
                 "(e.querySelector('span') || {}).textContent || ''])")
    namen = [m[0] for m in menue]
    assert namen.index("Mangel melden") < namen.index("Verlust melden") and not any("Sperren" in n for n in namen), menue
    assert dict(menue)["Verlust melden"] == "Sperrt den Artikel als verloren.", menue
    _klick(s, ".mat-artikeltitel .mat-menue > summary")
    _klick(s, '.mat-artikeltitel .mat-menue [data-act="verlust"]')
    assert da(s, "document.querySelector('dialog[open] #sd-text')"), "Dialog „Verlust melden“"
    g = s.js(DIALOG)
    assert g["h2"] == f"{inv} als verloren melden" and g["select"] == 0, g
    for teil in ("gesperrt", "zählt als verloren", "Taucht er wieder auf: nicht verwenden", "Freiprüfung",
                 "Der Materialwart kann ihn mit dem Grund „Verlust“ sofort aussondern."):
        assert teil in g["text"], (teil, g)
    assert g["sdLabel"] == "Was ist passiert?" and g["sdMax"] == 300 and g["haupt"] == ["Verlust melden"], g
    assert s.tippen("dialog[open] #sd-text", "nach der Übung nicht mehr da") is None
    _klick(s, "dialog[open] #sd-ok")
    assert _toast(s) == f"{inv} als verloren gemeldet"
    assert da(s, "document.querySelector('.mat-artikeltitel h1 .mat-status.gross')", 15)
    z = u.sql("SELECT lock_state, lock_reason FROM mat_item WHERE id = ?", (iid,))[0]
    assert (z["lock_state"], z["lock_reason"]) == ("verloren", "Verlust: nach der Übung nicht mehr da"), dict(z)
    # Der Toast kommt vor dem Neuzeichnen (zeigen lädt den Artikel neu) – auf die neue Marke warten, nicht die alte lesen.
    assert da(s, "(document.querySelector('.mat-artikeltitel h1 .mat-status.gross') || {}).textContent === 'verloren'", 15), \
        _text(s, ".mat-artikeltitel h1 .mat-status.gross")
    assert _text(s, ".mat-banner.s-gesperrt") == ("GESPERRT – als verloren gemeldet (nach der Übung nicht mehr da). Taucht er "
                                                 "wieder auf: nicht verwenden, bis eine Freiprüfung ihn freigibt.")
    # Rückruf: der Knopf im Banner.
    rr, rr_inv = x["rr"], x["inv"][x["rr"]]
    _artikel(u, s, rr, '[data-act="rr-sperren"]')
    assert s.js("(() => { const b = document.querySelector('[data-act=\"rr-sperren\"]'); return [b.textContent, b.className]; })()") == \
        ["Sperren (Rückruf)", "btn small"]
    _klick(s, '[data-act="rr-sperren"]')
    assert da(s, "document.querySelector('dialog[open] #sd-text')"), "Dialog „Rückruf“"
    g = s.js(DIALOG)
    assert g["h2"] == f"{rr_inv} wegen Rückruf sperren" and g["sdWert"] == "Platzhalter-Rückruf", g
    assert g["haupt"] == ["Wegen Rückruf sperren"], g
    _klick(s, "dialog[open] #sd-ok")
    assert _toast(s) == f"{rr_inv} wegen Rückruf gesperrt"
    assert u.sql("SELECT lock_state FROM mat_item WHERE id = ?", (rr,))[0]["lock_state"] == "gesperrt"
    ohne_fehler(s)


def meine_psa(u, d, x, s):
    """„Meine PSA“ (Mitglied ohne Freigabe, zwei Artikel): ohne Ordnerleiste, zwei Karten nebeneinander (breit), Banner
    „Als verloren gemeldet“ und Marke „verloren“, Bemerkung und Gliederung maskiert; Zeile zu den Erinnerungen. Am
    verlorenen Artikel fragt der Dialog „Melden“ (schon gesperrt); am anderen „Melden und sperren“ mit „gib ihn deinem
    Materialwart“, danach Quittung, Banner, ausgegrauter Knopf mit Satz und „Deine Meldungen (1)“."""
    verloren, frei = x["m"][3], x["m"][4]
    _als(u, s, _rolle("mitglied"))
    s.oeffnen("/materialablage/meine-psa", warten=0.4)
    assert da(s, "document.querySelectorAll('.mat-psa-karte').length === 2", 15), "zwei Karten"
    ohne_angebot(s)
    KARTEN = f"""(() => [...document.querySelectorAll('.mat-psa-karte')].map((k) => {{ const r = k.getBoundingClientRect(), c = getComputedStyle(k);
      const dd = (t) => {{ const e = [...k.querySelectorAll('dt')].find((x) => x.textContent === t); return e ? e.nextElementSibling : null; }};
      const knopf = k.querySelector('[data-act="mangel"]');
      return {{ id: +k.getAttribute('aria-labelledby').slice(4), oben: Math.round(r.top), links: Math.round(r.left),
               banner: k.querySelector('.mat-banner') ? [k.querySelector('.mat-banner').className, k.querySelector('.mat-banner').textContent] : null,
               marke: (k.querySelector('h2 .mat-status') || {{}}).textContent || null,
               bemerkung: dd('Bemerkung') ? [dd('Bemerkung').textContent, dd('Bemerkung').querySelectorAll('b, img').length] : null,
               gliederung: dd('Gliederung') ? dd('Gliederung').textContent : null,
               knopf: [knopf.disabled, knopf.getAttribute('aria-describedby')], rand: [c.borderLeftWidth, c.borderLeftColor],
               rot: {TOKEN}('--status-gesperrt', 'borderLeftColor'),
               meldungen: (k.querySelector('.mat-psa-meldungen summary') || {{}}).textContent || null }}; }}))()"""
    karten = {k["id"]: k for k in s.js(KARTEN)}
    v, f = karten[verloren], karten[frei]
    assert v["banner"] == ["mat-banner s-gesperrt", "Als verloren gemeldet – taucht sie wieder auf: nicht verwenden, gib sie "
                                                    "deinem Materialwart."] and v["marke"] == "verloren", v
    assert v["rand"] == ["6px", v["rot"]], v
    assert f["banner"][0] == "mat-banner s-neu" and f["marke"] == "neu", f                    # noch nie geprüft
    assert f["bemerkung"] == [MARKUP, 0] and f["gliederung"] == "Übung Gliederung", f
    assert v["oben"] == f["oben"] and v["links"] != f["links"], (v, f)                       # zwei Spalten (≥ 900 px)
    assert s.js("(() => { const l = document.getElementById('mat-side'); return !l || l.hidden; })()")
    assert _text(s, ".mat-psa-mails") == "Erinnerungen per Mail: an – im Profil ändern"
    _klick(s, f'[data-act="mangel"][data-id="{verloren}"]')
    assert da(s, "document.querySelector('dialog[open] #mg-text')"), "Dialog am verlorenen Artikel"
    g = s.js(DIALOG)
    assert g["warnung"].startswith("Der Artikel ist schon gesperrt.") and g["haupt"] == ["Melden"], g
    _dialog_zu(s)
    _klick(s, f'[data-act="mangel"][data-id="{frei}"]')
    assert da(s, "document.querySelector('dialog[open] #mg-text')"), "Dialog am freien Artikel"
    g = s.js(DIALOG)
    assert BEISEITE in g["warnung"] and g["haupt"] == ["Melden und sperren"], g
    assert s.tippen("dialog[open] #mg-text", "Platzhalter: Schnalle klemmt") is None
    # Ohne Mailserver antwortet der Server mail: false – hier spielt die Seite die Antwort mit Mail (Zweig der Quittung).
    s.js("""(() => { const f = window.fetch; window.fetch = async (u, i) => { const r = await f(u, i);
      if (!(i && i.method === 'POST' && /\\/mangel$/.test(String(u)) && r.ok)) return r;
      const j = await r.json(); j.mail = true; window.fetch = f;
      return new Response(JSON.stringify(j), { status: r.status, headers: { 'Content-Type': 'application/json' } }); }; return true; })()""")
    _klick(s, "dialog[open] #mg-ok")
    assert da(s, "!document.querySelector('dialog[open]') && document.querySelector('.mat-mangel-quittung')", 15), "Quittung"
    assert s.js("document.activeElement === document.querySelector('.mat-mangel-quittung')")
    assert _text(s, ".mat-mangel-quittung") == ("Gemeldet – der Artikel ist gesperrt. Die Mail an Materialwart und Prüfer ist "
                                               "unterwegs. Leg ihn beiseite und gib ihn deinem Materialwart.")
    f = {k["id"]: k for k in s.js(KARTEN)}[frei]
    assert f["banner"][0] == "mat-banner mat-mangel-banner" and f["banner"][1].startswith("Mangel gemeldet am "), f
    assert f["knopf"] == [True, f"psa-schon-{frei}"] and f["meldungen"] == "Deine Meldungen (1)", f
    assert _text(s, f"#psa-schon-{frei}") == ("Du hast schon gemeldet – ein Prüfer sieht es sich an. Ergänzungen bitte direkt "
                                             "an den Materialwart.")
    # Der Satz steht über der Knopfzeile der Karte (Designsprache vom 25.10.2026; test_material_aussondern::
    # test_oberflaeche_statisch).
    _ueber(s, f"#psa-schon-{frei}", f'.mat-psa-karte[aria-labelledby="psa-{frei}"] .mat-psa-knoepfe')
    ohne_fehler(s)
    # Ohne Modulstufe: dieselbe Ansicht ohne Modulnavigation und Ordnerleiste – und ohne Fehler im Skript.
    _als(u, s, OHNE)
    s.oeffnen("/materialablage/meine-psa", warten=0.4)
    assert da(s, "document.querySelectorAll('.mat-psa-karte').length === 1", 15), "eine Karte"
    o = s.js("[document.title, Boolean(document.querySelector('.mat-nav')), Boolean(document.getElementById('mat-side')), "
             "Boolean(document.querySelector('.mat-pfad'))]")
    assert o == ["Meine PSA – strömis.de", False, False, False], o
    ohne_fehler(s)


def mangel_andere_seiten(u, d, x, s):
    """Sätze zu Mängeln an anderen Stellen: nach einem QR-Scan eines fremden Artikels („Schaden entdeckt?“), im Dialog
    „Konto löschen“ der Leitstelle (Meldungen behalten den Namen), der Knopf „Produktmeldungen“ im Katalog."""
    from app.material.services import mangel  # noqa: F401  (Texte des Dienstes stehen in den Abläufen oben)
    token = u.sql("SELECT qr_token FROM mat_item WHERE id = ?", (x["m"][2],))[0]["qr_token"]
    _als(u, s, _rolle("mitglied"))
    s.oeffnen(f"/m/{token}", warten=0.4)
    assert da(s, "document.querySelector('[data-mg=steckbrief]')", 15), "Ansicht „fremd“"
    assert "Schaden entdeckt? Sag dem Materialwart der Gliederung Bescheid." in _text(s, "#mat-inhalt")
    _als(u, s, "admin@example.org", "geheim123")
    s.oeffnen("/leitstelle", warten=0.5)
    lid = x["leser_id"]
    assert da(s, f"document.querySelector('#users tr[data-id=\"{lid}\"] [data-act=delete]')", 15), "Konten"
    s.js(f"document.querySelector('#users tr[data-id=\"{lid}\"] [data-act=delete]').click()")
    assert da(s, "document.querySelector('dialog[open] #u-folgen .notice')", 10), "Folgen"
    n = u.sql("SELECT COUNT(*) AS n FROM mat_defect_report WHERE reporter_id = ?", (lid,))[0]["n"]
    assert n == 2 and f"{n} Mangelmeldungen behalten den Namen." in _text(s, "dialog[open] #u-folgen"), (n, _text(s, "#u-folgen"))
    _dialog_zu(s)
    _als(u, s, _rolle("matverwaltung"))
    s.oeffnen("/materialablage/katalog", warten=0.4)
    sel = 'a.btn[href="/materialablage/katalog/meldungen"]'
    assert da(s, f"document.querySelector('{sel}')", 15), "Knopf „Produktmeldungen“"
    k = s.js(f"[...document.querySelectorAll('{sel}')].map((a) => [a.firstChild.textContent.trim(), Boolean(a.querySelector('#kat-meldungen'))])")
    assert k == [["Produktmeldungen", True]], k
    ohne_fehler(s)


def mangel_psa(u, d):
    x = mangel_aufbauen(u, d)
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
    try:
        for schritt in (mangel_dialog, mangel_leser, mangel_festschreiben, verlust_und_rueckruf, meine_psa,
                        mangel_andere_seiten):
            los = time.time()
            schritt(u, d, x, s)
            print(f"{schritt.__name__}: bestanden ({time.time() - los:.1f} s)")
    finally:
        s.schliessen()


# --- 5. Echtheit prüfen (Funktion „nachweis“) ---------------------------------------------------------------------------
# Seit dem 09.12.2026; ersetzt die Quelltext-Vergleiche aus test_material_nach_merge::test_pruefseite_texte (pruefen.js:
# kein Toast, „Nicht geprüft“; material.js: Link „Echtheit prüfen“ statt „Protokoll (oder Lebenslauf) prüfen“) und
# test_material_uiux_u2::test_b10_echtheit_pruefen (material.js: kein „Prüfseite“, Link „Echtheit prüfen“). Die
# Schnittstelle prüft test_mat_nachweis.py.

# Eine Datei in die Dateiwahl der Seite „Echtheit prüfen“ – wie eine Wahl im Dateidialog. Quelle: eine Adresse der App
# (mit der Sitzung des Kontos geholt) oder ein fester Text; dazu der Name.
ECHT_DATEI = r"""(async (quelle, text, name) => { const b = quelle ? await (await fetch(quelle)).blob()
    : new Blob([text], { type: 'application/pdf' });
  const dt = new DataTransfer(); dt.items.add(new File([b], name, { type: 'application/pdf' }));
  const i = document.getElementById('pr-datei'); i.files = dt.files; i.dispatchEvent(new Event('change', { bubbles: true }));
  return b.size; })"""
ECHT_STAND = r"""(() => { const t = (id) => (document.getElementById(id) || {}).innerText.replace(/\s+/g, ' ').trim();
  const e = document.getElementById('pr-ergebnis'), a = e.querySelector('a'), los = document.getElementById('pr-los');
  return { aus: los.getAttribute('aria-disabled'), grund: document.getElementById('pr-grund').hidden,
           betont: document.getElementById('pr-grund').classList.contains('betont'), name: t('pr-name'),
           kasten: e.hidden ? null : e.className, text: e.hidden ? null : t('pr-ergebnis'),
           link: a ? [a.textContent.trim(), a.getAttribute('href')] : null, knopf: los.textContent.trim(),
           toast: (document.getElementById('toast') || {}).textContent || '' }; })()"""


def _echt_pruefen(s, quelle=None, text="", name="protokoll.pdf"):
    """Datei wählen, „Prüfen“ klicken, auf den Ergebniskasten warten – liefert den Stand der Seite."""
    assert s.js(f"{ECHT_DATEI}({json.dumps(quelle)}, {json.dumps(text)}, {json.dumps(name)})") > 0
    st = s.js(ECHT_STAND)
    assert st["aus"] is None and st["grund"] is True and name in st["name"], st
    _klick(s, "#pr-los")
    assert da(s, "!document.getElementById('pr-ergebnis').hidden && document.getElementById('pr-los').textContent.trim() "
                 "=== 'Prüfen'", 10)
    return s.js(ECHT_STAND)


def echtheit_pruefen(u, d):
    """Prüfungen: „Echtheit prüfen“ als Knopf (kein „Prüfseite“, kein „Protokoll prüfen“) führt zur Seite. Dort ist
    „Prüfen“ ohne Datei ausgegraut, der Klick hebt nur den Grund hervor (keine Anfrage). Ein festgeschriebenes
    Prüfprotokoll: „Unverändert“ mit Art und Protokoll-ID und „Zum Vorgang“; ein Lebenslauf: Kennung, Stand und „Zum
    Artikel“; ein fremdes PDF: „Nicht erkannt“. Antwortet der Server mit einem Fehler (etwa die Bremse), steht er nur im
    Ergebniskasten als „Nicht geprüft“ – kein Toast dazu. Ohne Anmeldung: dieselbe Seite ohne Pfad."""
    from mat_welt import PDF
    pid, iid = d["fest_pid"], d["fest"]
    protokoll_id = u.sql("SELECT protocol_id FROM mat_inspection WHERE id = ?", (pid,))[0]["protocol_id"]
    s = u.seite("pruefer", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.4)
        sel = '#mat-inhalt .page-head a.btn[href="/materialablage/pruefen"]'
        assert da(s, f"document.querySelector('{sel}')", 15), "Knopf „Echtheit prüfen“"
        knopf = s.js(f"(() => {{ const a = document.querySelector('{sel}'); return [a.textContent.trim(), a.className, a.title]; }})()")
        assert knopf == ["Echtheit prüfen", "btn secondary", "Ist ein Protokoll oder Lebenslauf (PDF) unverändert?"], knopf
        links = s.js("[...document.querySelectorAll('a')].map((a) => a.textContent.trim())")
        assert "Protokoll prüfen" not in links and "Protokoll oder Lebenslauf prüfen" not in links, links
        assert "Prüfseite" not in s.js("document.body.innerText"), "„Prüfseite“ auf „Prüfungen“"
        _klick(s, sel)
        # Bis pruefen.js läuft (readyState „complete“): Ein Klick auf „Prüfen“ davor schickte das Formular selbst ab
        # (GET …/pruefen?datei=) – unter Last rot, Phase 4 des Plans (10.12.2026).
        assert da(s, "location.pathname === '/materialablage/pruefen' && document.getElementById('pr-los') "
                     "&& document.readyState === 'complete'", 15)
        assert s.js("document.title") == "Echtheit prüfen – Materialablage – strömis.de"
        assert s.js("[...document.querySelectorAll('.mat-pfad a')].map((a) => a.textContent)") == ["Materialablage", "Prüfungen"]
        assert s.js(MITSCHNITT)
        st = s.js(ECHT_STAND)
        assert (st["aus"], st["grund"], st["betont"], st["kasten"]) == ("true", False, False, None), st
        _klick(s, "#pr-los")                                                   # ohne Datei: nur der Grund, betont
        assert da(s, "document.getElementById('pr-grund').classList.contains('betont')", 5)
        assert s.js("window.__anfragen.filter((x) => x.u.includes('/pruefen')).length") == 0
        # Ein festgeschriebenes Prüfprotokoll.
        st = _echt_pruefen(s, f"/materialablage/pruefung/{pid}/pdf")
        assert st["kasten"] == "mat-pruefergebnis ok" and st["text"].startswith("Unverändert"), st
        assert f"Prüfprotokoll {protokoll_id}" in st["text"] and "Byte für Byte" in st["text"], st
        assert st["link"] == ["Zum Vorgang in strömis.de", f"/materialablage/pruefung/{pid}"], st
        # Ein Lebenslauf: Kennung und Stand, der Link führt zum Artikel.
        st = _echt_pruefen(s, f"/materialablage/artikel/{iid}/lebenslauf.pdf", name="lebenslauf.pdf")
        assert st["kasten"] == "mat-pruefergebnis ok" and re.search(r"Lebenslauf L-\d{4}-\d{6} · Stand \d\d\.\d\d\.\d{4}, "
                                                                     r"\d\d:\d\d Uhr", st["text"]), st
        assert st["link"] == ["Zum Artikel in strömis.de", f"/materialablage/artikel/{iid}"], st
        # Ein fremdes PDF.
        st = _echt_pruefen(s, text=PDF.decode(), name="fremd.pdf")
        assert st["kasten"] == "mat-pruefergebnis neutral" and st["text"].startswith("Nicht erkannt") and not st["link"], st
        # Fehler des Servers (gespielt: die nächste Anfrage antwortet 429): nur im Kasten, kein Toast.
        s.js("(() => { const f = window.fetch; window.fetch = (u, i) => { window.fetch = f; return Promise.resolve(new Response("
             "JSON.stringify({ error: 'Platzhalter: zu viele Prüfungen.' }), { status: 429, headers: { 'Content-Type': "
             "'application/json' } })); }; return true; })()")
        st = _echt_pruefen(s, text=PDF.decode(), name="fremd.pdf")
        assert st["kasten"] == "mat-pruefergebnis fehler", st
        assert st["text"] == "Nicht geprüft Platzhalter: zu viele Prüfungen.", st
        s.ruhe(0.5)
        assert not s.js(ECHT_STAND)["toast"].strip(), "Toast zum Fehler"
        assert len(_posts(u, 0, "/api/material/pruefen")) >= 3
        ohne_fehler(s)
        # Ohne Anmeldung: dieselbe Seite, ohne Pfad zur Materialablage, Prüfen geht.
        s.b.cookie("session", "")
        s.oeffnen("/materialablage/pruefen", warten=0.4)
        assert da(s, "document.getElementById('pr-los')", 15)
        assert s.js("document.querySelectorAll('.mat-pfad').length") == 0
        st = _echt_pruefen(s, text=PDF.decode(), name="fremd.pdf")
        assert st["kasten"] == "mat-pruefergebnis neutral" and not st["link"], st
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- 6. Lebensdauer und Aussonderung (Funktion „lebensdauer“) -----------------------------------------------------------
# Hier statt in einer eigenen …_browser.py (Entscheidung 3 des Plans): Die alte test_material_lebensdauer.py trug nur einen
# kurzen Browserlauf mit eigenem Server – hier fällt der Serverstart weg. Ersetzt test_material_lebensdauer.py::
# test_browser und ::test_statisch (material.js/.css), test_material_aussondern.py::test_oberflaeche_statisch und
# test_material_a4_n5.py::test_oberflaeche_statisch. Die Schnittstelle prüft test_mat_lebensdauer.py, die Beschriftungen
# der Journalfelder test_regeln_quelltext.py.

# Oben-Kante und Unterkante je Selektor (sichtbares Element) – für „Satz über der Knopfzeile“.
LAGE = r"""((sels) => sels.map((s) => { const e = [...document.querySelectorAll(s)].find((x) => x.getClientRects().length);
  if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom)]; }))"""


def _ueber(s, *sels):
    """Die sichtbaren Elemente stehen in dieser Reihenfolge untereinander (jedes endet, bevor das nächste beginnt)."""
    lage = s.js(f"{LAGE}({json.dumps(list(sels))})")
    assert all(lage), (sels, lage)
    assert all(a[1] <= b[0] for a, b in zip(lage, lage[1:])), (sels, lage)


def _beantworten(p, pr):
    """Alle Punkte des Entwurfs mit ihrem Sollwert – ohne Mangel."""
    for punkt in pr["punkte"]:
        r = p.put(f"{API}/pruefungen/{pr['id']}/punkte/{punkt['id']}", json={"wert": punkt.get("soll") or "ja"})
        assert r.status_code == 200, r.get_json()


def ld_aufbauen(u, d):
    """Im Lager „Platzhalter Lebensdauer“ der Übungsgliederung: Gurt PLATZH-LD-1 (3 Jahre alt, einmal mit „3–5x jährlich“
    geprüft, eine zweite Prüfung offen), Gurt PLATZH-LD-ALT (11 Jahre, Lebensende erreicht, Aussonderung empfohlen),
    Gurt PLATZH-LD-12 (9,5 Jahre – Lebensende in 12 Monaten), Karabiner PLATZH-LD-K1 (im Durchgang „Platzhalter
    Lebensdauer“ mit „aussondern empfohlen“ festgeschrieben), PLATZH-LD-K3 (vom Materialwart als Mangel gemeldet) und
    PLATZH-LD-K4 (offene Prüfung zum Wählen des Ergebnisses). Dazu die Gliederung „Platzhalter OG Lesen“, in der der Prüfer
    nur liest, mit einem Karabiner, an dem er einen Mangel gemeldet hat."""
    from mat_welt import mangel_melden, ordner
    p, h = d["p"], heute()
    lager = ordner(u.adm, d["gid"], "Platzhalter Lebensdauer")
    alt = lambda jahre: (h.replace(day=1) - timedelta(days=int(jahre * 365.25))).strftime("%Y-%m")  # noqa: E731
    g = neuer_artikel(u.adm, d["gurt"], lager, serial_no="PLATZH-LD-1", manufactured_on=f"{h.year - 3}-{h.month:02d}")["id"]
    g_alt = neuer_artikel(u.adm, d["gurt"], lager, serial_no="PLATZH-LD-ALT", manufactured_on=f"{h.year - 11}-01")["id"]
    g12 = neuer_artikel(u.adm, d["gurt"], lager, serial_no="PLATZH-LD-12", manufactured_on=alt(9.5))["id"]
    k = {n: neuer_artikel(u.adm, d["hms"], lager, serial_no=f"PLATZH-LD-K{n}")["id"] for n in (1, 3, 4)}
    r = u.adm.post(f"{API}/durchgaenge", json={"folder_id": lager, "titel": "Platzhalter Lebensdauer"})
    assert r.status_code == 201, r.get_json()
    rid = r.json["durchgang"]["id"]
    # Gurt: eine Prüfung mit „3–5x jährlich“, die nächste offen.
    pr = starten(p, g).json["pruefung"]
    _beantworten(p, pr)
    r = festschreiben(p, pr["id"], ergebnis="einsatzbereit", nutzung="3-5")
    assert r.status_code == 200, r.get_json()
    pr = starten(p, g).json["pruefung"]
    _beantworten(p, pr)
    entwurf = pr["id"]
    # Empfehlungen: der Karabiner im Durchgang, der alte Gurt (Lebensende).
    pr = starten(p, k[1], durchgang_id=rid).json["pruefung"]
    _beantworten(p, pr)
    r = festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Platzhalter verformt")
    assert r.status_code == 200, r.get_json()
    pr = starten(p, g_alt).json["pruefung"]
    assert pr["einsatzbereit_gesperrt"], pr
    _beantworten(p, pr)
    r = festschreiben(p, pr["id"], ergebnis="aussondern_empfohlen", grund="Lebensdauer überschritten")
    assert r.status_code == 200, r.get_json()
    pr4 = starten(p, k[4]).json["pruefung"]["id"]
    wart = u._anmelden(_rolle("materialwart"), _passwort())
    assert mangel_melden(wart, k[3], "Platzhalter: Mangel vom Materialwart").status_code == 201
    # Fremde Gliederung: der Prüfer liest dort nur und meldet einen Mangel.
    r = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter OG Lesen", "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    og = r.json["ordner"]["id"]
    freigeben(u.adm, og, u.ids["pruefer"], "lesen")
    lesen = neuer_artikel(u.adm, d["hms"], og, serial_no="PLATZH-LD-LESEN")["id"]
    assert mangel_melden(p, lesen, "Platzhalter: Mangel vom Prüfer").status_code == 201
    gesperrt = u.sql("SELECT id FROM mat_folder WHERE parent_id = ? AND system_kind = 'gesperrt'", (d["gid"],))[0]["id"]
    return {"lager": lager, "g": g, "entwurf": entwurf, "g_alt": g_alt, "g12": g12, "k": k, "rid": rid, "pr4": pr4,
            "lesen": lesen, "gesperrt": gesperrt, "inv": {iid: u.sql("SELECT inventory_no FROM mat_item WHERE id = ?", (iid,))[0][
                "inventory_no"] for iid in (g, g_alt, g12, *k.values())}}


def _passwort():
    from einfuehrung_browser import PASSWORT
    return PASSWORT


def ld_artikel_und_pruefung(u, d, x):
    """Artikel: Lebensdauerfeld mit Balken, Verbrauch, Ablegedatum und „Verlauf der Berechnung“ (Tabelle der Zeiträume).
    Prüfung: Feld „Nutzung seit der letzten Prüfung“ vorausgewählt mit der Startklasse (kein „bitte wählen“, kein „Nutzung
    fehlt“), die Vorschau steht schon da und folgt der Wahl; gespeichert wird beim Wählen. Am Telefon 44 px hoch (Touch),
    am Rechner gilt die Touch-Höhe nicht; kein waagerechter Bildlauf."""
    # Herkunft: test_material_lebensdauer.py::test_browser und ::test_statisch (lebensdauerFeld, nutzungHtml, nutzungStand,
    # id="pr-nutzung", Touch-Regel nur unter (pointer: coarse)).
    p, g, pid = d["p"], x["g"], x["entwurf"]
    for breite in (1280, 360):
        s = u.seite("pruefer", breite, 900, touch=breite < 400, angebot=False)
        try:
            s.oeffnen(f"/materialablage/artikel/{g}", warten=0.5)
            ohne_angebot(s)
            assert s.warte("!!document.querySelector('.mat-ld .mat-ld-balken')", sek=15), "Lebensdauerfeld fehlt"
            text = s.js("document.querySelector('.mat-ld').innerText")
            assert "verbraucht" in text and "noch etwa" not in text and "ablegereif" in text and "Verlauf der Berechnung" in text, text
            zeilen = s.js("[...document.querySelectorAll('.mat-ld .mat-ld-verlauf tbody tr')].map((z) => z.querySelector('[data-l=Nutzung]').textContent)")
            assert zeilen and zeilen[-1].startswith("3–5x jährlich"), zeilen
            assert not waagerecht(s), ("Artikel", breite)
            assert p.put(f"{API}/pruefungen/{pid}", json={"nutzung": None}).status_code == 200      # je Breite von vorn
            s.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.5)
            assert s.warte("!!document.querySelector('#pr-nutzung')", sek=15), "Nutzungsfeld fehlt"
            ohne_angebot(s)
            assert _text(s, "label[for=pr-nutzung]") == "Nutzung seit der letzten Prüfung (Pflicht)"
            assert s.js("document.querySelector('#pr-nutzung').value") != ""
            assert not s.js("[...document.querySelectorAll('#pr-nutzung option')].some((o) => o.value === '')")
            assert s.js("document.querySelector('#pr-nutzung-vorbelegt').textContent").startswith("Vorausgewählt: ")
            assert _text(s, "#pr-nutzung-letzte") == "Letzte Prüfung: 3–5x jährlich"
            assert not s.js("document.querySelector('#pr-hinweis').textContent").startswith("Nutzung fehlt")
            assert s.warte("document.querySelector('#pr-nutzung-vorschau').textContent.includes('ablegereif')", sek=10)
            vorher = _text(s, "#pr-nutzung-vorschau")
            assert s.waehlen("#pr-nutzung", "1-2") is None
            assert s.warte(f"(() => {{ const t = document.querySelector('#pr-nutzung-vorschau').textContent.replace(/\\s+/g, ' ').trim(); "
                           f"return t.includes('ablegereif') && t !== {json.dumps(vorher)}; }})()", sek=10), vorher
            assert server(u, "SELECT usage_class FROM mat_inspection WHERE id = ?", (pid,), ("1-2",)) == ("1-2",), breite
            assert not waagerecht(s), ("Prüfung", breite)
            f = s.js("(() => { const e = document.querySelector('#pr-nutzung'); return [e.getBoundingClientRect().height, "
                     "getComputedStyle(e).minHeight]; })()")
            assert (f[0] >= 44) if breite < 400 else (f[1] != "44px"), (breite, f)
            ohne_fehler(s)
        finally:
            s.schliessen()


def ld_seite_und_ordner(u, d, x, s):
    """Seite „Lebensdauer nach Nutzung“: Wertetabelle mit fünf Klassen; nur die Plattform-Verwaltung ändert und rechnet neu
    (Rückfrage, Toast). Ordnerdialog: „Startklasse“ mit Vorschau je Wahl. Filter „Lebensende in 12 Monaten“ mit Zahl, auch
    aus der Adresse vorgewählt."""
    # Herkunft: test_material_lebensdauer.py::test_statisch (lebensdauerSeite, startklasse-vorschau, LEBENSENDE_12,
    # „Lebensende in 12 Monaten“).
    _als(u, s, _rolle("matverwaltung"))
    s.oeffnen("/materialablage/lebensdauer", warten=0.4)
    assert da(s, "document.querySelector('.mat-ld-klassen tbody tr')", 15), "Wertetabelle"
    ohne_angebot(s)
    assert _text(s, "#mat-inhalt h1").startswith("Lebensdauer nach Nutzung")
    klassen = s.js("[...document.querySelectorAll('#mat-inhalt .mat-ld-klassen tbody tr')].map((z) => [z.cells[0].textContent, z.cells[1].textContent])")
    assert klassen == [["ohne Benutzung", "10 Jahre"], ["1–2x jährlich", "8 Jahre"], ["3–5x jährlich", "7 Jahre"],
                       ["bis zu 10x jährlich", "6 Jahre"], ["nicht bekannt", "6 Jahre"]], klassen
    assert not s.js("document.querySelector('[data-act=\"neu-berechnen\"], [data-act=\"tabelle\"]')")
    assert "Ändern darf nur die Plattform-Verwaltung." in _text(s, "#mat-inhalt")
    _als(u, s, "admin@example.org", "geheim123")
    s.oeffnen("/materialablage/lebensdauer", warten=0.4)
    assert da(s, "document.querySelector('[data-act=\"neu-berechnen\"]')", 15), "Knopf „neu berechnen“"
    ohne_angebot(s)
    _klick(s, '[data-act="neu-berechnen"]')
    assert da(s, "[...document.querySelectorAll('dialog[open] button')].find((b) => b.textContent.trim() === 'Neu berechnen')"), "Rückfrage"
    s.js("[...document.querySelectorAll('dialog[open] button')].find((b) => b.textContent.trim() === 'Neu berechnen').click()")
    assert _toast(s).startswith("Lebensdauer neu berechnet – ")
    ohne_fehler(s)
    # Ordnerdialog des Materialwarts: Startklasse mit Vorschau.
    _als(u, s, _rolle("materialwart"))
    s.oeffnen(f"/materialablage/ordner/{x['lager']}", warten=0.4)
    assert da(s, "document.querySelector('[data-act=\"bearbeiten\"]')", 15), "Ordner bearbeiten"
    ohne_angebot(s)
    s.js("document.querySelector('[data-act=\"bearbeiten\"]').click()")
    assert da(s, "document.querySelector('dialog[open] #od-start')"), "Feld „Startklasse“"
    assert _text(s, "dialog[open] label[for=od-start]").startswith("Startklasse (Nutzung ohne Angabe)")
    assert s.js("document.querySelector('dialog[open] #od-start').getAttribute('aria-describedby')") == "od-start-vorschau"
    assert s.waehlen("dialog[open] #od-start", "bis10") is None
    assert s.warte("/^Mit dieser Startklasse stehen \\d+ von \\d+ Artikeln mit Lebensdauer/.test("
                   "document.querySelector('#od-start-vorschau').textContent)", 10), _text(s, "#od-start-vorschau")
    _dialog_zu(s)
    # Filter „Lebensende in 12 Monaten“: mit Zahl; gewählt nur, was in 12 Monaten endet oder schon erreicht ist.
    knopf = "[data-act=filter][data-f=lebensende_12]"
    assert da(s, f"document.querySelector('{knopf}')"), "Filter"
    f = s.js(f"(() => {{ const b = document.querySelector('{knopf}'); return [b.querySelector('span').textContent, "
             "b.querySelector('.mat-side-anzahl').textContent, b.getAttribute('aria-pressed')]; })()")
    assert f == ["Lebensende in 12 Monaten", "1", "false"], f                 # der alte Gurt liegt gesperrt in „Gesperrt“
    s.oeffnen(f"/materialablage/ordner/{x['lager']}?status=lebensende_12", warten=0.4)
    assert da(s, f"document.querySelector('{knopf}[aria-pressed=true]')", 15), "aus der Adresse vorgewählt"
    nummern = s.js("[...document.querySelectorAll('#mat-inhalt table.list tbody tr')].map((z) => z.textContent)")
    assert len(nummern) == 1 and x["inv"][x["g12"]] in nummern[0], nummern
    ohne_fehler(s)


def ld_empfehlung(u, d, x, s):
    """„Aussonderung empfohlen“: Prüfseite mit genau den drei wählbaren Ergebnissen als Radiogruppe (Hinweis darüber, keine
    „endgültig“-Warnung, kein roter Knopf); auf der Übersicht der Hinweis mit Link auf den gefilterten Ordner „Gesperrt“
    (Filter vorgewählt), Marke in der Liste (am Telefon umbrechend) und in der Durchgangsliste; am Artikel der Banner mit
    „Empfohlen von …“ statt einer Marke am Titel, der Grund nur einmal; der Dialog „Aussondern“ zeigt die Empfehlung und belegt
    den Grund vor (Lebensende → Lebensdauer, sonst irreparabel)."""
    # Herkunft: test_material_aussondern.py::test_oberflaeche_statisch (WAEHLBAR, Radiogruppe, „endgültig“, empfohlenMarke,
    # empfZeile, sperrText, vorbelegt, aria-describedby, Karten-CSS) und test_material_a4_n5.py::test_oberflaeche_statisch
    # (EMPFOHLEN, empfohlenHinweis, vorgabeStatus).
    _als(u, s, _rolle("pruefer"))
    s.oeffnen(f"/materialablage/pruefung/{x['pr4']}", warten=0.4)
    assert da(s, "document.querySelector('.mat-ergebnis [role=radio]')", 15), "Ergebnisse"
    ohne_angebot(s)
    e = s.js("""(() => { const g = document.querySelector('.mat-ergebnis'), k = document.getElementById('pr-ok');
      return { rolle: g.getAttribute('role'), name: g.getAttribute('aria-label'), beschr: g.getAttribute('aria-describedby'),
               wahl: [...g.querySelectorAll('[role=radio]')].map((b) => b.dataset.e), ok: k.getAttribute('aria-describedby') }; })()""")
    assert e == {"rolle": "radiogroup", "name": "Ergebnis", "beschr": "pr-hinweis",
                 "wahl": ["einsatzbereit", "instandsetzen", "aussondern_empfohlen"], "ok": "pr-hinweis"}, e
    zum_ende(s)
    _ueber(s, "#pr-hinweis", ".mat-ergebnis")
    assert ruhig(s, '.mat-ergebnis [data-e="aussondern_empfohlen"]')
    _klick(s, '.mat-ergebnis [data-e="aussondern_empfohlen"]')
    assert s.warte(f"JSON.stringify({GEWAEHLT}) === '[\"aussondern_empfohlen\"]'", 10), s.js(GEWAEHLT)
    b = s.js(f"""(() => {{ const c = getComputedStyle(document.querySelector('.mat-ergebnis [data-e="aussondern_empfohlen"]'));
      return [c.color, c.borderTopColor, {TOKEN}('--status-gesperrt-text')]; }})()""")
    assert b[0] == b[1] == b[2], b                                    # gewählt: Schrift und Rand in der Sperrfarbe
    assert not s.js("document.getElementById('pr-ok').classList.contains('danger')")
    assert "endgültig" not in _text(s, "#mat-inhalt")
    ohne_fehler(s)
    # Übersicht des Materialwarts: Hinweis mit Link, Filter vorgewählt.
    _als(u, s, _rolle("materialwart"))
    s.oeffnen("/materialablage", warten=0.4)
    assert da(s, "document.querySelector('.mat-empfohlen-hinweis a')", 15), "Hinweis auf der Übersicht"
    ohne_angebot(s)
    h = s.js("(() => { const p = document.querySelector('.mat-empfohlen-hinweis'), a = p.querySelector('a'); "
             "return [p.textContent.replace(/\\s+/g, ' ').trim(), new URL(a.href).pathname + new URL(a.href).search]; })()")
    assert h[0].startswith("2 Artikel mit Aussonderungsempfehlung – gesperrt, ein Prüfer empfiehlt die Aussonderung"), h
    assert h[1] == f"/materialablage/ordner/{x['gesperrt']}?status=aussonderung_empfohlen", h
    _klick(s, ".mat-empfohlen-hinweis a")
    knopf = "[data-act=filter][data-f=aussonderung_empfohlen]"
    assert da(s, f"document.querySelector('{knopf}[aria-pressed=true]')", 15), "Filter vorgewählt"
    f = s.js(f"(() => {{ const b = document.querySelector('{knopf}'); return [b.querySelector('span').textContent, "
             "b.querySelector('.mat-side-anzahl').textContent]; })()")
    assert f == ["Aussonderung empfohlen", "2"], f
    marken = s.js("[...document.querySelectorAll('#mat-inhalt table.list tbody tr')].map((z) => (z.querySelector('.mat-empfohlen-marke') || {}).textContent || null)")
    assert marken == ["Aussonderung empfohlen", "Aussonderung empfohlen"], marken
    m = s.js(f"""(() => {{ const c = getComputedStyle(document.querySelector('#mat-inhalt .mat-empfohlen-marke'));
      return [c.color, c.borderTopColor, c.whiteSpace, {TOKEN}('--status-gesperrt-text')]; }})()""")
    assert m[0] == m[1] == m[3] and m[2] == "nowrap", m
    # Am Telefon (Karten) bricht die lange Marke um, statt über den Rand zu ragen.
    s.b.rufen("Emulation.setDeviceMetricsOverride", width=360, height=780, deviceScaleFactor=1, mobile=True)
    s.oeffnen(f"/materialablage/ordner/{x['gesperrt']}?status=aussonderung_empfohlen", warten=0.4)
    assert da(s, "document.querySelector('table.mat-karten td.mat-k-marke .mat-empfohlen-marke')", 15), "Marke in der Karte"
    m = s.js("(() => { const e = document.querySelector('table.mat-karten td.mat-k-marke .mat-empfohlen-marke'), c = getComputedStyle(e), "
             "td = e.closest('td').getBoundingClientRect(), b = e.getBoundingClientRect(); return [c.whiteSpace, c.maxWidth, b.right <= td.right + 1]; })()")
    assert m == ["normal", "100%", True], m
    assert not waagerecht(s)
    s.b.rufen("Emulation.setDeviceMetricsOverride", width=1280, height=900, deviceScaleFactor=1, mobile=False)
    # Durchgangsliste: dieselbe Marke.
    s.oeffnen(f"/materialablage/durchgang/{x['rid']}", warten=0.4)
    assert da(s, "document.querySelector('.mat-dg-filter [data-f=\"erledigt\"]')", 15), "Durchgang"
    ohne_angebot(s)
    _klick(s, '.mat-dg-filter [data-f="erledigt"]')                     # beim ersten Laden steht „offen“
    assert da(s, "document.querySelector('#dg-liste .mat-empfohlen-marke')", 15), "Marke in der Durchgangsliste"
    zeilen = s.js("[...document.querySelectorAll('#dg-liste .mat-empfohlen-marke')].map((m) => m.closest('tr').textContent)")
    assert len(zeilen) == 2 and sorted(any(x["inv"][i] in z for z in zeilen) for i in (x["k"][1], x["g_alt"])) == [True, True], zeilen
    # Artikel: Banner statt Marke am Titel, Grund nur einmal, „Aussondern“ frei; Dialog mit Empfehlung, Grund vorbelegt.
    _artikel(u, s, x["k"][1], ".mat-banner.s-gesperrt")
    b = _text(s, ".mat-banner.s-gesperrt")
    assert b.startswith("GESPERRT – Aussonderung empfohlen"), b
    zeile = _text(s, ".mat-banner.s-gesperrt .mat-banner-zeile")
    assert re.fullmatch(r"Empfohlen von .+ am \d\d\.\d\d\.\d{4} \(Protokoll P-\d{4}-\d{6}\): Platzhalter verformt\. "
                        r"Aussondern kann der Materialwart\.", zeile), zeile
    assert b.count("Platzhalter verformt") == 1, b
    assert not s.js("document.querySelector('.mat-artikeltitel .mat-empfohlen-marke')")
    _klick(s, '.mat-pruefknoepfe [data-act="aussondern"]')
    assert da(s, "document.querySelector('dialog[open] #au-grund')"), "Dialog „Aussondern“"
    a = s.js("[document.querySelector('dialog[open] #au-grund').value, (document.querySelector('dialog[open] .mat-empfehlung') || {}).textContent]")
    assert a[0] == "irreparabel" and a[1].startswith("Aussonderung empfohlen von ") and "Platzhalter verformt" in a[1], a
    _dialog_zu(s)
    _artikel(u, s, x["g_alt"], '.mat-pruefknoepfe [data-act="aussondern"]')
    _klick(s, '.mat-pruefknoepfe [data-act="aussondern"]')
    assert da(s, "document.querySelector('dialog[open] #au-grund')"), "Dialog „Aussondern“ (Lebensende)"
    assert s.js("document.querySelector('dialog[open] #au-grund').value") == "lebensdauer"
    _dialog_zu(s)
    ohne_fehler(s)


def ld_saetze_ueber_knoepfen(u, d, x, s):
    """Designsprache (Nutzer, 25.10.2026): Was ein Knopf gerade nicht kann, steht als Satz ÜBER seiner Knopfzeile – am
    Artikel „Du hast am … schon gemeldet“ über „Aussondern geht erst nach einer Prüfung“ über den Knöpfen (Materialwart),
    der Hinweis zur fehlenden Prüffreigabe über „schon gemeldet“ (Prüfer, der dort nur liest)."""
    # Herkunft: test_material_aussondern.py::test_oberflaeche_statisch (Reihenfolge Satz vor Knopfzeile; „Meine PSA“ misst
    # meine_psa, die Frist der Nacharbeit test_mat_bestand_browser.py::bi_bericht).
    _als(u, s, _rolle("materialwart"))
    _artikel(u, s, x["k"][3], "#mat-aussondern-hilfe")
    k = s.js("(() => { const a = [...document.querySelectorAll('.mat-pruefknoepfe button')].find((b) => b.textContent === 'Aussondern'); "
             "return [a.disabled, a.getAttribute('aria-describedby')]; })()")
    assert k == [True, "mat-aussondern-hilfe"], k
    _ueber(s, "#mat-schon-gemeldet", "#mat-aussondern-hilfe", ".mat-pruefknoepfe")
    _als(u, s, _rolle("pruefer"))
    _artikel(u, s, x["lesen"], "#mat-schon-gemeldet")
    hinweis = s.js("[...document.querySelectorAll('#mat-inhalt p.notice.small')].map((p) => p.textContent)")
    assert hinweis == ["Für diesen Ordner hast du keine Prüffreigabe – die vergibt der Materialwart unter Ordner → Bearbeiten → "
                       "Freigaben."], hinweis
    _ueber(s, "#mat-inhalt p.notice.small", "#mat-schon-gemeldet", ".mat-pruefknoepfe")
    ohne_fehler(s)


def lebensdauer(u, d):
    x = ld_aufbauen(u, d)
    los = time.time()
    ld_artikel_und_pruefung(u, d, x)
    print(f"ld_artikel_und_pruefung: bestanden ({time.time() - los:.1f} s)")
    s = u.seite("matverwaltung", 1280, 900, False, angebot=False)
    try:
        for schritt in (ld_seite_und_ordner, ld_empfehlung, ld_saetze_ueber_knoepfen):
            los = time.time()
            schritt(u, d, x, s)
            print(f"{schritt.__name__}: bestanden ({time.time() - los:.1f} s)")
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        d = aufbauen(u)
        for breite, hoehe, touch in ((390, 844, True), (1280, 900, False)):
            los = time.time()
            pruefseite(u, d, breite, hoehe, touch, zweite_sitzung=touch)
            print(f"Prüfseite {breite}×{hoehe}{' Touch' if touch else ''}: bestanden ({time.time() - los:.1f} s)")
        artikel_fremder_entwurf(u, d)
        artikel_rechner(u, d)
        print("Artikelkopf, Artikeldialoge bestanden.")
        leitstelle_bald_faellig(u)
        print("Leitstelle „Bald fällig“ bestanden.")
        mangel_psa(u, d)
        los = time.time()
        echtheit_pruefen(u, d)
        print(f"Echtheit prüfen: bestanden ({time.time() - los:.1f} s)")
        lebensdauer(u, d)
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
    print(json.dumps({"ok": True}))
