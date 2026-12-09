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
                      neuer_artikel, starten, unterschrift_hinterlegen)


# --- Hilfen -------------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


def ohne_fehler(s):
    s.sammeln()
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
    from einfuehrung_browser import PASSWORT, mail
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
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
    print(json.dumps({"ok": True}))
