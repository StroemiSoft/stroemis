"""Maßnahmenplan Phase 5d, Paket „Prüfung“ (Prüfseite eines Artikels in der Materialablage):
python tests/test_plan_p5d_pruefung.py  oder  pytest tests/test_plan_p5d_pruefung.py

F30 Ergebnis, Grund und „Nächste Prüfung“ des Entwurfs am Server (Entscheidung 3 des Nutzers vom 06.12.2026, Schema 42):
    PUT …/pruefungen/<id> nimmt „ergebnis“ (wählbar oder leer), „grund“ und „next_due_on“ (ISO oder leer) wie die übrigen
    Felder des Entwurfs – nur der Prüfer des Entwurfs, nie an einer festgeschriebenen Prüfung (409, Trigger). Das
    Festschreiben nimmt sie, wenn die Anfrage sie nicht nennt (die Oberfläche schickt sie nicht mit), und leert die
    Entwurfsspalten. Die Oberfläche speichert sie wie die übrigen Felder (Tipp-Speichern, keepalive, „Alles ist
    gespeichert“), der Erklärabsatz und die Ablage im Fenster (sessionStorage) sind weg; neu laden, eine zweite Sitzung
    desselben Kontos zeigen den Stand.
F29 Nach einem Festschreiben-Fehler (Mangel ohne Foto) steht der Fokus auf „Foto“ des ersten betroffenen Punkts – auch am
    Finger –, die Statuszeile der eingeklappten Leiste darf zweizeilig werden.
F31 Kopf der Prüfseite am Telefon: Formular, Prüfer, Urkundennummer, Beginn und Durchgang zugeklappt unter „Angaben zur
    Prüfung“ (ab 601 px Inhaltsbreite offen, ohne die Zeile); keine doppelte Klammer im DEMO-Formulartitel.
F27 „n. z.“ ausgeschrieben („nicht zutreffend“), wo Platz ist; am Telefon „n. z.“ mit der Erklärung im „i“ an „Prüfpunkte“.

1. Dienst und Schnittstelle, 2. Migration (frisch, 41 → 42 mit Altbestand, zweiter Lauf), 3. Statisch, 4. Browser
(Chromium über tests/einfuehrung_browser.Umgebung; ohne Chromium „übersprungen“ mit rc 0). Alle Inhalte sind Platzhalter."""
import os
import re
import sqlite3
import sys
import tempfile
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_material import (_heute, gliederung, katalog_grund, make_app, neuer_artikel, nutzung_setzen,  # noqa: E402
                           pruef_formulare, starten, umgebung, zweiter_pruefer)
from test_material_trennung import bis_schritt, zeilen  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "/api/material"


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def entwurf(c, pid):
    r = c.get(f"{API}/pruefungen/{pid}")
    assert r.status_code == 200, r.get_json()
    return r.json["pruefung"]


# --- 1. Dienst und Schnittstelle ------------------------------------------------------------------------------------

def test_dienst():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p1, leser = k["wart"], k["pruefer"], k["fuehrung"]
        p2 = zweiter_pruefer(app, k["adm"])
        gid, _ = gliederung(w)
        a = neuer_artikel(w, ids["hms"], gid)
        r = starten(p1, a["id"])
        assert r.status_code == 201, r.get_json()
        pr = r.json["pruefung"]
        pid = pr["id"]
        assert (pr["entwurf_ergebnis"], pr["entwurf_naechste"], pr["grund"]) == (None, None, ""), pr
        morgen = (_heute() + timedelta(days=1)).isoformat()
        # Speichern wie die übrigen Felder: einzeln, die anderen bleiben.
        r = p1.put(f"{API}/pruefungen/{pid}", json={"ergebnis": "instandsetzen"})
        assert r.status_code == 200 and r.json["pruefung"]["entwurf_ergebnis"] == "instandsetzen", r.get_json()
        r = p1.put(f"{API}/pruefungen/{pid}", json={"grund": "Platzhalter Grund"})
        assert r.status_code == 200 and r.json["pruefung"]["grund"] == "Platzhalter Grund", r.get_json()
        r = p1.put(f"{API}/pruefungen/{pid}", json={"next_due_on": morgen})
        assert r.status_code == 200, r.get_json()
        pr = r.json["pruefung"]
        assert (pr["entwurf_ergebnis"], pr["entwurf_naechste"], pr["grund"]) == ("instandsetzen", morgen, "Platzhalter Grund")
        # Eine zweite Sitzung desselben Kontos (anderes Gerät) sieht denselben Stand.
        from test_material import anmelden
        p1b = anmelden(app, "pruefer@example.org", "passwort1")
        pr = entwurf(p1b, pid)
        assert (pr["entwurf_ergebnis"], pr["entwurf_naechste"], pr["grund"]) == ("instandsetzen", morgen, "Platzhalter Grund")
        # Ungültiges lehnt der Server ab, ohne etwas zu ändern; leer nimmt das Ergebnis bzw. das Datum zurück.
        for body in ({"ergebnis": "aussondern"}, {"ergebnis": "gut"}, {"next_due_on": "01.02.2030"}, {"grund": "x" * 301}):
            r = p1.put(f"{API}/pruefungen/{pid}", json=body)
            assert r.status_code == 400, (body, r.get_json())
        assert entwurf(p1, pid)["entwurf_ergebnis"] == "instandsetzen"
        # Rechte wie bei den übrigen Feldern: eine andere Prüferin (403), wer nur liest (403), nie ohne Anmeldung.
        for c, code in ((p2, 403), (leser, 403), (app.test_client(), 401)):
            r = c.put(f"{API}/pruefungen/{pid}", json={"ergebnis": "einsatzbereit"})
            assert r.status_code == code, (code, r.status_code, r.get_json())
        assert entwurf(p1, pid)["entwurf_ergebnis"] == "instandsetzen"
        # Festschreiben ohne die drei Angaben in der Anfrage: es gilt der Stand am Server.
        r = p1.put(f"{API}/pruefungen/{pid}", json={"ergebnis": "einsatzbereit"})
        assert r.status_code == 200, r.get_json()
        nutzung_setzen(p1, pid)
        r = p1.post(f"{API}/pruefungen/{pid}/festschreiben", json={})
        assert r.status_code == 200, r.get_json()
        pr = r.json["pruefung"]
        assert (pr["ergebnis"], pr["naechste"], pr["grund"]) == ("einsatzbereit", morgen, ""), pr
        assert "entwurf_ergebnis" not in pr and "entwurf_naechste" not in pr
        assert zeilen(app, "SELECT draft_result, draft_next_due_on FROM mat_inspection WHERE id = ?", (pid,)) == [
            {"draft_result": None, "draft_next_due_on": None}]
        # Danach: kein Schreiben mehr – weder über die Schnittstelle noch an der Datenbank vorbei.
        r = p1.put(f"{API}/pruefungen/{pid}", json={"ergebnis": "instandsetzen"})
        assert r.status_code == 409, r.get_json()
        with app.app_context():
            from app import db
            for sql in ("UPDATE mat_inspection SET draft_result = 'instandsetzen' WHERE id = ?",
                        "UPDATE mat_inspection SET draft_next_due_on = '2030-01-01' WHERE id = ?"):
                try:
                    db.execute(sql, (pid,))
                    raise AssertionError(f"müsste scheitern: {sql}")
                except sqlite3.IntegrityError as e:
                    assert "unveränderlich" in str(e), e
        # Ohne Ergebnis im Entwurf und in der Anfrage: „Ergebnis“ fehlt. Mit Ergebnis in der Anfrage gilt die Anfrage
        # (Schnittstelle wie bisher), ein „instandsetzen“ ohne Mangel braucht seinen Grund – aus dem Entwurf genügt er.
        r = starten(p1, a["id"])
        pid2 = r.json["pruefung"]["id"]
        nutzung_setzen(p1, pid2)
        r = p1.post(f"{API}/pruefungen/{pid2}/festschreiben", json={})
        assert r.status_code == 400 and "Ergebnis" in r.json["error"], r.get_json()
        assert p1.put(f"{API}/pruefungen/{pid2}", json={"ergebnis": "einsatzbereit", "grund": "Platzhalter B"}).status_code == 200
        r = p1.post(f"{API}/pruefungen/{pid2}/festschreiben", json={"ergebnis": "instandsetzen"})
        assert r.status_code == 200 and (r.json["pruefung"]["ergebnis"], r.json["pruefung"]["grund"]) == (
            "instandsetzen", "Platzhalter B"), r.get_json()
        # Ein Datum außerhalb der Grenzen im Entwurf lehnt erst das Festschreiben ab (wie vorher das mitgeschickte).
        r = starten(p1, a["id"])
        pid3 = r.json["pruefung"]["id"]
        nutzung_setzen(p1, pid3)
        gestern = (_heute() - timedelta(days=1)).isoformat()
        assert p1.put(f"{API}/pruefungen/{pid3}", json={"ergebnis": "einsatzbereit", "next_due_on": gestern}).status_code == 200
        r = p1.post(f"{API}/pruefungen/{pid3}/festschreiben", json={})
        assert r.status_code in (400, 409) and "nächste prüfung" in r.json["error"].lower(), r.get_json()
    print("Dienst bestanden.")


# --- 2. Migration ----------------------------------------------------------------------------------------------------

def test_migration():
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        with app.app_context():
            from app import db
            assert db.query("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'", one=True)["wert"] == "42"
            spalten = [r["name"] for r in db.query("PRAGMA table_info(mat_inspection)")]
            assert {"draft_result", "draft_next_due_on"} <= set(spalten), spalten
            namen = {r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type = 'trigger'")}
            assert "mat_inspection_entwurf_fest" in namen
    with tempfile.TemporaryDirectory() as tmp:
        # Stand 41 mit Altbestand: ein offener Entwurf und eine festgeschriebene Prüfung (an einer KOPIE im Testordner).
        def altbestand():
            app, k = umgebung(tmp)
            ids = katalog_grund(k["adm"])
            pruef_formulare(k["katalog"], ids)
            gid, _ = gliederung(k["wart"])
            a = neuer_artikel(k["wart"], ids["hms"], gid)
            b = neuer_artikel(k["wart"], ids["hms"], gid)
            pid = starten(k["pruefer"], a["id"]).json["pruefung"]["id"]
            fest = starten(k["pruefer"], b["id"]).json["pruefung"]["id"]
            nutzung_setzen(k["pruefer"], fest)
            r = k["pruefer"].post(f"{API}/pruefungen/{fest}/festschreiben", json={"ergebnis": "einsatzbereit"})
            assert r.status_code == 200, r.get_json()
            return pid, fest
        pid, fest = bis_schritt(41)(altbestand)
        pfad = os.path.join(tmp, "stroemis.db")
        con = sqlite3.connect(pfad)
        assert con.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "41"
        # bis_schritt rüstet die Spalten nach (die Dienste lesen sie) – den Trigger gibt es auf Stand 41 nicht.
        assert not con.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_inspection_entwurf_fest'").fetchone()
        vorher = con.execute("SELECT * FROM mat_inspection ORDER BY id").fetchall()
        con.close()
        app = make_app(tmp)                                  # 41 → 42
        with app.app_context():
            from app import db
            assert db.query("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'", one=True)["wert"] == "42"
            assert db.query("SELECT 1 FROM sqlite_master WHERE name = 'mat_inspection_entwurf_fest'", one=True)
            nachher = [tuple(r) for r in db.get_db().execute("SELECT * FROM mat_inspection ORDER BY id").fetchall()]
        assert nachher == [tuple(r) for r in vorher]            # am Altbestand ändert sich nichts
        # Zweiter Lauf: nichts ändert sich; ein erneuter Schritt 42 auf dem Endstand ebenso.
        app = make_app(tmp)
        with app.app_context():
            from app import db
            con = db.get_db()
            models._schritt_42(con)
            assert [tuple(r) for r in con.execute("SELECT * FROM mat_inspection ORDER BY id").fetchall()] == nachher
            assert [r["name"] for r in db.query("PRAGMA table_info(mat_inspection)")].count("draft_result") == 1
            try:
                db.execute("UPDATE mat_inspection SET draft_result = 'instandsetzen' WHERE id = ?", (fest,))
                raise AssertionError("müsste scheitern")
            except sqlite3.IntegrityError:
                pass
            db.execute("UPDATE mat_inspection SET draft_result = 'instandsetzen' WHERE id = ?", (pid,))   # Entwurf: geht
            try:
                db.execute("UPDATE mat_inspection SET draft_result = 'aussondern' WHERE id = ?", (pid,))   # CHECK
                raise AssertionError("müsste scheitern")
            except sqlite3.IntegrityError:
                pass
    print("Migration bestanden.")


# --- 3. Statisch -----------------------------------------------------------------------------------------------------

def abschnitt(text, von, bis):
    i = text.index(von)
    return text[i:text.index(bis, i)]


def test_statisch():
    js, css = lies("app/material/static/material.js"), lies("app/material/static/material.css")
    uebung = lies("app/static/js/uebung/material.js")
    pr = abschnitt(js, "  async function pruefungAnsicht() {", "  /* --- Prüfdurchgang")
    # F30: keine Ablage des Abschlusses im Fenster, kein Erklärabsatz; die drei Felder gehen wie die übrigen an den Server.
    assert not re.search(r"\bABSCHLUSS\b", js)
    for weg in ("abschlussMerken", "abschlussZurueck", "abschlussStand", "abschlussEntwurf", "Alles außer dem Ergebnis",
                "nur dieses Fenster"):
        assert weg not in js, weg
    assert 'const ABSCHLUSS_FELDER = { ergebnis: ["ergebnis", "entwurf_ergebnis"], grund: ["grund", "grund"], faellig: ["next_due_on", "entwurf_naechste"] };' in pr
    assert "if (offen(e) && !abschlussFeld(k)) daten[k]" in pr                      # nicht ins Fenster (ablegen)
    assert "keepalive: true });" in abschnitt(pr, "    function anfrage(k, wert) {", "\n    }")
    assert 'if (grundFeld) grundFeld.addEventListener("input", () => vormerken("grund", grundFeld.value));' in pr
    fest = abschnitt(pr, "        async function festschreiben() {", "        knopf.onclick = festschreiben;")
    assert "const body = { bemerkung: daten.bemerkung };" in fest and "body: daten" not in fest and "next_due_on" not in fest
    assert fest.index("await allesGesendet()") < fest.index("/festschreiben`")
    assert "ergebnisSetzen(ergebnis === b.dataset.e && !b.dataset.pfeil ? null : b.dataset.e);" in pr
    # Die Übung (Attrappe der Schnittstelle) kennt die Felder auch.
    assert 'if (body && "ergebnis" in body) x.entwurf_ergebnis = body.ergebnis || null;' in uebung
    assert "const d = Object.assign({ ergebnis: x.entwurf_ergebnis, grund: x.grund, next_due_on: x.entwurf_naechste }, body || {});" in uebung
    # F29: Fokus auf „Foto“ des ersten Mangels ohne Foto – auch am Finger; die Statuszeile zweizeilig.
    assert "zuPunkt(h.ohneFoto[0], $(`#pp-${h.ohneFoto[0].id} input[data-foto][capture]`)); return;" in pr
    assert "if (ziel && ziel.matches(TIPPFELD)) fokus(ziel);" in pr and "else if (ziel) ziel.focus({ preventScroll: true });" in pr
    kompakt = abschnitt(css, ".mat-pruefung:not(.tippt) .mat-abschluss.kompakt .mat-abschluss-hinweis {", "}")
    assert "-webkit-line-clamp: 2" in kompakt and "white-space: nowrap" not in kompakt
    # F31: Angaben zur Prüfung, am Telefon zugeklappt; Titel in Anführungszeichen, Urkundennummer ohne Klammern.
    assert '<details class="mat-pr-angaben"${angabenOffen() ? " open" : ""}><summary><span class="mat-pr-angaben-titel">Angaben zur Prüfung</span>' in pr
    assert "Formular „${esc(pr.formular.titel" in pr and "(Urkundennummer ${" not in js
    assert ".mat-pr-angaben > summary { display: none; }" in css and "@media (pointer: coarse) { .mat-pr-angaben > summary { min-height: 44px; } }" in css
    assert "Petzl-Prüfbericht für {v['bezugsprodukt']}" in lies("scripts/material_beispielbestand.py")
    # F27: „n. z.“ nur noch als Kurzform im schmalen Inhalt, sonst ausgeschrieben; die Erklärung im „i“ an „Prüfpunkte“.
    assert ">n. z.</button>" not in js and 'title="nicht zutreffend"' not in js and "Alle n. z." not in js
    assert js.count("${NZ_TEXT}") == 3 and '["nicht_zutreffend", NZ_TEXT, ""]' in pr
    assert '<h2>Prüfpunkte<span class="mat-nz-info">${infoKnopf("n. z.", esc(NZ_INFO))}</span></h2>' in pr
    assert ".mat-nz-kurz, .mat-nz-info { display: none; }" in css
    # Die neuen Regeln: kein :hover, Tippflächen nur unter (pointer: coarse).
    neu = abschnitt(css, "/* Angaben zur Prüfung (Plan Phase 5d", "min-height: 44px; } }")
    assert ":hover" not in neu and "min-height: 44px" not in neu.replace("@media (pointer: coarse) { .mat-pr-angaben > summary {", "")
    print("Statisch bestanden.")


# --- 4. Browser ------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


GEWAEHLT = "[...document.querySelectorAll('.mat-ergebnis [role=radio]')].filter((b) => b.getAttribute('aria-checked') === 'true').map((b) => b.dataset.e)"
# Sichtbarer Text eines Knopfs (ohne das, was nur Bildschirmleser hören).
SICHTBAR = ("((b) => [...b.querySelectorAll('span')].filter((x) => x.getBoundingClientRect().width > 1)"
            ".map((x) => x.textContent).join('') || b.textContent.trim())")


def ohne_angebot(s):
    """Das Angebot der Übung (schwebende Karte, nach jedem Laden wieder) weg – es läge über der Leiste."""
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close()); document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def zum_ende(s):
    s.js("document.querySelector('.mat-abschluss-ende').scrollIntoView({ block: 'end' }); true")
    s.ruhe(1.0)


def ablauf(u, iid, breite, hoehe, touch):
    from einfuehrung_browser import PASSWORT, mail
    from test_material import starten
    p = u._anmelden(mail("pruefer"), PASSWORT)
    r = starten(p, iid)
    assert r.status_code == 201, r.get_json()
    pid = r.json["pruefung"]["id"]
    ids = {x["text"]: x["id"] for x in r.json["pruefung"]["punkte"]}
    wo = (breite, touch)
    schmal = breite < 600
    s = u.seite("pruefer", breite, hoehe, touch)
    try:
        s.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.5)
        assert da(s, "document.querySelector('.mat-punkt')", 15), wo
        ohne_angebot(s)
        # F31: Angaben zur Prüfung – am Telefon zugeklappt (eine Zeile, 44 px am Finger), breit offen ohne die Zeile.
        k = s.js("""(() => { const d = document.querySelector('details.mat-pr-angaben'), su = d.querySelector('summary');
          return { offen: d.open, zeile: getComputedStyle(su).display !== 'none', h: su.getBoundingClientRect().height,
                   meta: document.querySelector('.mat-pr-meta').textContent.replace(/\\s+/g, ' '),
                   punkt: Math.round(document.querySelector('.mat-punkt').getBoundingClientRect().top + scrollY),
                   seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth }; })()""")
        assert k["offen"] is (not schmal) and k["zeile"] is schmal, (wo, k)
        assert "Formular „Platzhalter-Formular“, Version 1 · Prüfer" in k["meta"] and "· Urkundennummer UEBUNG-1 ·" in k["meta"], (wo, k)
        assert k["seitlich"] <= 0, (wo, k)
        if schmal:
            if touch:
                assert k["h"] >= 44, (wo, k)
            assert (befund := s.klick("details.mat-pr-angaben > summary")) is None, (wo, befund)
            assert da(s, "document.querySelector('details.mat-pr-angaben').open"), wo
            assert (befund := s.klick("details.mat-pr-angaben > summary")) is None, (wo, befund)
            assert da(s, "!document.querySelector('details.mat-pr-angaben').open"), wo
        # F27: „nicht zutreffend“ ausgeschrieben, am Telefon „n. z.“ mit dem „i“ an „Prüfpunkte“.
        nz = s.js(f"[...document.querySelectorAll('[data-befund=nicht_zutreffend], .mat-alle-nz')].map({SICHTBAR})")
        assert nz and set(nz) == {"n. z." if schmal else "nicht zutreffend"}, (wo, nz)
        assert bool(s.js("document.querySelector('.mat-punkte h2 .mat-nz-info').getClientRects().length")) is schmal, wo
        hoehen = s.js("[...new Set([...document.querySelectorAll('.mat-wahl3 button')].map((b) => Math.round(b.getBoundingClientRect().height)))]")
        assert len(hoehen) == 1, (wo, "Umschalter ungleich hoch", hoehen)
        # F30: Ergebnis wählen → am Server; kein Erklärabsatz, nichts davon im Fenster; neu laden und zweite Sitzung.
        zum_ende(s)
        assert (befund := s.klick('.mat-ergebnis [data-e="instandsetzen"]')) is None, (wo, befund)
        assert s.warte("!!(document.getElementById('pr-stand').textContent.startsWith('Alles ist gespeichert'))", 10), wo
        for _ in range(50):
            if u.sql("SELECT draft_result FROM mat_inspection WHERE id = ?", (pid,))[0]["draft_result"] == "instandsetzen":
                break
            s.b.warten(0.1)
        assert u.sql("SELECT draft_result FROM mat_inspection WHERE id = ?", (pid,))[0]["draft_result"] == "instandsetzen", wo
        assert "Fenster" not in s.js("document.getElementById('pr-stand').textContent"), wo
        assert s.js("Object.keys(sessionStorage).filter((k) => k.startsWith('stroemis-mat-pruefung-'))") == [], wo
        s.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.5)
        assert da(s, "document.querySelector('.mat-punkt')", 15), wo
        ohne_angebot(s)
        assert s.warte(f"JSON.stringify({GEWAEHLT}) === '[\"instandsetzen\"]'", 15), (wo, s.js(GEWAEHLT))
        s2 = u.seite("pruefer", 1280, 900, False)
        try:
            s2.oeffnen(f"/materialablage/pruefung/{pid}", warten=0.5)
            assert s2.warte(f"JSON.stringify({GEWAEHLT}) === '[\"instandsetzen\"]'", 15), (wo, "zweite Sitzung", s2.js(GEWAEHLT))
        finally:
            s2.schliessen()
        # F29: Mangel ohne Foto → „Festschreiben“ → der Fokus auf „Foto“ dieses Punkts, die Statuszeile ganz lesbar.
        assert da(s, "document.querySelector('.mat-punkt')", 15), wo
        s.js(f"document.querySelector('#pp-{ids['Platzhalter Punkt 1']}').scrollIntoView({{ block: 'center' }}); true")
        s.ruhe(0.8)
        assert (befund := s.klick(f'#pp-{ids["Platzhalter Punkt 1"]} [data-wert="nein"]')) is None, (wo, befund)
        assert da(s, f"document.querySelector('#pp-{ids['Platzhalter Punkt 1']}.mangel')"), wo
        zum_ende(s)
        assert (befund := s.klick("#pr-ok")) is None, (wo, befund)
        ziel = f"#pp-{ids['Platzhalter Punkt 1']} input[data-foto][capture]"
        assert s.warte(f"document.activeElement === document.querySelector('{ziel}')", 10), (wo, s.js(
            "[document.activeElement.tagName, document.activeElement.className, document.activeElement.dataset.act || '']"))
        s.ruhe(1.0)
        h = s.js("""(() => { const h = document.getElementById('pr-hinweis'), b = document.getElementById('pr-abschluss');
          return { kompakt: b.classList.contains('kompakt'), text: h.textContent, voll: h.scrollHeight <= h.clientHeight + 1,
                   zeilen: Math.round(h.getBoundingClientRect().height / parseFloat(getComputedStyle(h).lineHeight)) }; })()""")
        assert h["text"] == "1 Mangel ohne Foto · 1 Mangel ohne Bemerkung" and h["voll"] and h["zeilen"] <= 2, (wo, h)
        # Festschreiben mit „einsatzbereit“ und eigener „Nächster Prüfung“: es gilt der Stand am Server; danach kein PUT mehr.
        s.js(f"document.querySelector('#pp-{ids['Platzhalter Punkt 1']}').scrollIntoView({{ block: 'center' }}); true")
        s.ruhe(0.8)
        assert (befund := s.klick(f'#pp-{ids["Platzhalter Punkt 1"]} [data-wert="ja"]')) is None, (wo, befund)
        assert da(s, f"!document.querySelector('#pp-{ids['Platzhalter Punkt 1']}.mangel')"), wo
        zum_ende(s)
        assert (befund := s.klick('.mat-ergebnis [data-e="einsatzbereit"]')) is None, (wo, befund)
        assert s.warte(f"JSON.stringify({GEWAEHLT}) === '[\"einsatzbereit\"]' && !document.querySelector('#pr-ok').hasAttribute('aria-disabled')", 10), wo
        assert (befund := s.klick("#pr-ok")) is None, (wo, befund)
        assert da(s, "document.querySelector('dialog[open] #fs-due')", 15), wo
        vorschlag = u.sql("SELECT next_due_on FROM mat_item WHERE id = ?", (iid,))[0]["next_due_on"]
        frueher = (datetime_heute() + timedelta(days=100)).strftime("%d.%m.%Y")
        assert s.js(f"""(() => {{ const f = document.querySelector('dialog[open] #fs-due'); f.value = '{frueher}';
          f.dispatchEvent(new Event('change', {{ bubbles: true }})); return true; }})()"""), wo
        zaehler = len(u.protokoll)
        assert (befund := s.klick("dialog[open] #fs-ok")) is None, (wo, befund)
        assert da(s, "!document.querySelector('dialog[open]') && !document.querySelector('#pr-ok')", 20), wo
        z = u.sql("SELECT result, next_due_on, draft_result, draft_next_due_on, completed_at FROM mat_inspection WHERE id = ?", (pid,))[0]
        iso = "-".join(reversed(frueher.split(".")))
        assert (z["result"], z["next_due_on"], z["draft_result"], z["draft_next_due_on"]) == ("einsatzbereit", iso, None, None), (wo, z, vorschlag)
        # Das Datum ging vorher als Feld des Entwurfs (PUT), die Anfrage selbst nennt es nicht; danach kein PUT mehr.
        s.ruhe(1.5)
        danach = [x[:2] for x in u.protokoll[zaehler:] if x[0] in ("PUT", "POST")]
        fest = ("POST", f"/api/material/pruefungen/{pid}/festschreiben")
        assert danach.count(fest) == 1 and not [x for x in danach[danach.index(fest) + 1:] if x[0] == "PUT"], (wo, danach)
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
        print(f"  {breite}×{hoehe}{' Touch' if touch else ''}: erster Prüfpunkt bei {k['punkt']} px, n. z. „{nz[0]}“, Leiste {h['zeilen']} Zeilen")
    finally:
        s.schliessen()


def datetime_heute():
    from test_material import _heute
    return _heute()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    from test_material import formular_neu, freigeben, katalog_grund, neuer_artikel, unterschrift_hinterlegen
    with Umgebung() as u:
        ids = katalog_grund(u.adm)
        formular_neu(u.adm, {"kategorie_id": ids["karabiner"]}, "Platzhalter-Formular", [
            {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 1", "art": "yesno", "soll": "ja"},
            {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 2", "art": "yesno", "soll": "ja"}])
        gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
        for recht in ("lesen", "pruefen"):
            freigeben(u.adm, gid, u.ids["pruefer"], recht)
        unterschrift_hinterlegen(u.app, u.ids["pruefer"])
        for breite, hoehe, touch in ((390, 844, True), (1280, 900, False)):
            a = neuer_artikel(u.adm, ids["hms"], gid, serial_no=f"PLATZHALTER-{breite}")
            ablauf(u, a["id"], breite, hoehe, touch)
    print("Browser bestanden.")


if __name__ == "__main__":
    test_dienst()
    test_migration()
    test_statisch()
    test_browser()
