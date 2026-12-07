"""Riegenkarten, Reiter „Teilnehmende“: die Tabelle Teilnehmende × Voraussetzungen (Audit vom 04.12.2026, Befund F12).
python tests/test_pruefungen_matrix.py  oder  pytest tests/test_pruefungen_matrix.py

Vorher stand in jeder Zelle unter dem Häkchen der volle Stempel („✓ M. Müller · 03.11.2026 14:22 · importiert“), jede
Zelle war mindestens 110 px, jeder Kopf mindestens 120 px breit – bei 19 Voraussetzungen wurde die Tabelle 5615 px breit,
ein Tablet zeigte keine zwei Spalten. Entscheidungen des Nutzers: Abhakzellen etwa 56 px; unter dem Häkchen nur das
kurze Datum („03.11.“, grün erfüllt / rot nicht erfüllt), der volle Stempel im title und im Namen des Knopfs, ein Tipp
aufs Datum öffnet den Verlauf; Köpfe senkrecht (von unten nach oben), höchstens etwa 160 px hoch, lange Namen mit „…“,
der volle Name im title; die Namensspalte klebt. Die Telefon-Karten bleiben unverändert.

Geprüft in der echten App (Server im Faden) in Chromium bei 1024 × 768 mit Maus und mit Touch; ohne Chromium
übersprungen. Alle Bezeichnungen sind Platzhalter."""
import os
import re
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from einfuehrung_browser import Umgebung, uebersprungen  # noqa: E402

ZAHL = 19
LANG = "Platzhalter-Voraussetzung mit einem sehr langen Namen, der nicht in den Spaltenkopf passt"
PERSONEN = [("Platzhalter", "Anna"), ("Platzhalter", "Bert"), ("Platzhalter", "Carla")]
RK_JS = os.path.join(WURZEL, "app", "static", "js", "pruefungen.js")
RK_CSS = os.path.join(WURZEL, "app", "static", "css", "pruefungen.css")


def lies(pfad):
    with open(pfad, encoding="utf-8") as f:
        return f.read()


def _aufbauen(u):
    """Lehrgang mit 19 Voraussetzungen und drei Personen; Anna hat zwei Stempel (einer importiert, einer „nicht
    erfüllt“), Bert einen, Carla keinen."""
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Matrix", "status": "laufend", "ausbilder": [
        {"user_id": u.ids["redakteur"], "funktion": "Leitung", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    vids = []
    for i in range(ZAHL):
        bez = LANG if i == 0 else f"Platzhalter {i + 1:02d}"
        r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/voraussetzungen", json={"bezeichnung": bez})
        assert r.status_code == 201, r.get_json()
        vids.append(r.json["voraussetzung"]["id"])
    tids = []
    for name, vorname in PERSONEN:
        r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"name": name, "vorname": vorname})
        assert r.status_code == 201, r.get_json()
        tids.append(r.json["teilnehmer"]["id"])
    for tid, vid, erfuellt in ((tids[0], vids[0], True), (tids[0], vids[1], False), (tids[1], vids[0], True)):
        r = u.adm.put(f"/api/pruefungen/teilnehmer/{tid}/voraussetzungen/{vid}", json={"erfuellt": erfuellt})
        assert r.status_code == 200, r.get_json()
    # Ein Stempel aus dem Import, mit fester Zeit – so steht im title „importiert“ und eine bekannte Uhrzeit.
    u.sql("UPDATE pruef_voraussetzung_status SET quelle = 'import', gesetzt_am = '2026-11-03T14:22:00' "
          "WHERE teilnehmer_id = ? AND voraussetzung_id = ?", (tids[0], vids[0]))
    return lid, vids, tids


def _oeffnen(s, lid):
    s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=1.5)
    s.ruhe(1.0)
    assert s.warte("!!document.querySelector('.tn-matrix input[data-vk]')"), "Matrix fehlt"


def breite(s):
    return s.js("Math.round(document.querySelector('.tn-matrix').getBoundingClientRect().width)")


ZELLE = "document.querySelector('.tn-matrix input[data-vk][data-tid=\"{tid}\"][data-vid=\"{vid}\"]').closest('.vk')"


def _maus(u, lid, vids, tids):
    s = u.seite("redakteur", 1024, 768, touch=False)
    try:
        _oeffnen(s, lid)
        b = breite(s)
        print(f"Tabellenbreite 1024 × 768, Maus: {b} px")
        # 19 Spalten zu etwa 56 px und die Namensspalte (höchstens 220 px)
        assert b <= 240 + ZAHL * 60, b
        assert s.js("document.documentElement.scrollWidth <= innerWidth"), "die Seite rollt seitwärts"
        # Die Abhakzellen etwa 56 px breit – nur die Spalte mit dem zurückgenommenen Haken (die zweite) ist seit Phase 6 so
        # breit wie „genommen“ (Neubewertung 07.12.2026, F32: „zurückgenommen“ statt „zurück“, höchstens rund 80 px).
        zellen = s.js("[...document.querySelectorAll('.tn-matrix tbody tr:first-child td + td')].map((t) => t.getBoundingClientRect().width)")
        assert len(zellen) == ZAHL and all(50 <= w <= (84 if i == 1 else 60) for i, w in enumerate(zellen)), zellen
        # Unter dem Häkchen nur das kurze Datum, Farbe nach Zustand; ohne Stempel ein leeres span statt eines Knopfs
        # (seit Plan Phase 5b, Audit B10 – vorher ein deaktivierter Knopf ohne Namen)
        z = ZELLE.format(tid=tids[0], vid=vids[0])
        stand = s.js(f"(() => {{ const k = {z}.querySelector('.vk-stand'); return {{ text: k.textContent.trim(), title: k.title,"
                     " name: k.getAttribute('aria-label'), klasse: k.className, act: k.dataset.act, aus: k.disabled }; })()")
        assert stand["text"] == "03.11.", stand
        assert re.fullmatch(r"✓ .+ · 03\.11\.2026,? 14:22 · importiert", stand["title"]), stand
        assert re.fullmatch(r"Verlauf: erfüllt, .+, 03\.11\.2026,? 14:22, importiert", stand["name"]), stand
        assert " ja" in f" {stand['klasse']}" and stand["act"] == "vk-verlauf" and not stand["aus"], stand
        nein = s.js(f"(() => {{ const k = {ZELLE.format(tid=tids[0], vid=vids[1])}.querySelector('.vk-stand');"
                    " return [k.textContent.trim(), k.className, k.title]; })()")
        # Zurückgenommen: das Wort über dem Tag, grau (Plan Phase 5c, F24 – vorher nur das rote Datum).
        # Seit Phase 6 (F32) ausgeschrieben, mit weicher Trennstelle.
        assert re.fullmatch(r"zurück\u00adgenommen\d\d\.\d\d\.", nein[0]) and "nein" in nein[1].split() and nein[2].startswith("✗ zurückgenommen · "), nein
        leer = s.js(f"(() => {{ const k = {ZELLE.format(tid=tids[2], vid=vids[0])}.querySelector('.vk-stand');"
                    " return [k.textContent.trim(), k.tagName]; })()")
        assert leer == ["", "SPAN"], leer
        # Köpfe senkrecht, von unten nach oben, höchstens etwa 160 px hoch; der lange Name gekürzt, voll im title
        kopf = s.js("""(() => { const th = document.querySelectorAll('.tn-matrix thead th')[1], t = th.querySelector('.tn-vor-titel');
          const cs = getComputedStyle(t), r = t.getBoundingClientRect();
          return { modus: cs.writingMode, dreh: cs.transform, hoehe: r.height, breit: r.width, gekuerzt: t.scrollHeight > t.clientHeight + 1,
                   title: th.title, ueber: cs.textOverflow, thHoehe: th.getBoundingClientRect().height }; })()""")
        assert kopf["modus"] == "vertical-rl" and kopf["dreh"] != "none", kopf
        assert kopf["hoehe"] <= 162 and kopf["thHoehe"] <= 180 and kopf["breit"] < 40, kopf
        assert kopf["gekuerzt"] and kopf["ueber"] == "ellipsis" and kopf["title"] == LANG, kopf
        # Die Namensspalte klebt
        assert s.js("getComputedStyle(document.querySelector('.tn-matrix tbody td')).position") == "sticky"
        # Ein Klick aufs Datum öffnet den Verlauf
        s.klick(f".tn-matrix .vk-stand[data-tid='{tids[0]}'][data-vid='{vids[0]}']")
        assert s.warte("(() => { const d = document.querySelector('#dlg'); return d && d.open && d.textContent.includes('Verlauf')"
                       " && d.textContent.includes('Anna Platzhalter') && d.textContent.includes('✓ erfüllt'); })()"), s.js("document.querySelector('#dlg') && document.querySelector('#dlg').outerHTML.slice(0, 400)")
        s.taste()
        assert s.warte("!(document.querySelector('#dlg') && document.querySelector('#dlg').open)"), "Dialog bleibt offen"
        # Abhaken: danach das Datum von heute, voller Stempel im title
        s.klick(f".tn-matrix input[data-vk][data-tid='{tids[2]}'][data-vid='{vids[2]}']")
        heute = s.js("(() => { const d = new Date(); return `${String(d.getDate()).padStart(2, '0')}.${String(d.getMonth() + 1).padStart(2, '0')}.`; })()")
        sel = f".tn-matrix .vk-stand[data-tid='{tids[2]}'][data-vid='{vids[2]}']"
        assert s.warte(f"document.querySelector(\"{sel}\").textContent.trim() === '{heute}'"), s.js(f"document.querySelector(\"{sel}\").outerHTML")
        assert s.js(f"document.querySelector(\"{sel}\").title").startswith("✓ Ü. redakteur · ")
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def _speichern(u, lid, vids, tids):
    """Während des Speicherns ein kurzer Zustand in der Zelle, der volle Text im title, im Namen und in der Live-Region;
    nach „zehn“ Sekunden (hier verkürzt) „keine Antwort“; ein Fehler kommt als Toast (role="alert"), der Kasten springt
    zurück."""
    s = u.seite("redakteur", 1024, 768, touch=False)
    try:
        _oeffnen(s, lid)
        s.js("""(() => { const f = window.fetch, t = window.setTimeout;
          window.setTimeout = (fn, ms, ...a) => t(fn, ms === 10000 ? 300 : ms, ...a);
          window.__haengt = true;
          window.fetch = (url, init) => (init && init.method === 'PUT' && String(url).includes('/voraussetzungen/')
            ? new Promise((_, nein) => { window.__abbrechen = () => nein(new TypeError('Netz weg')); })
            : f(url, init)); })()""")
        sel = f".tn-matrix .vk-stand[data-tid='{tids[2]}'][data-vid='{vids[3]}']"
        s.klick(f".tn-matrix input[data-vk][data-tid='{tids[2]}'][data-vid='{vids[3]}']")
        zustand = f"(() => {{ const k = document.querySelector(\"{sel}\"); return [k.textContent.trim(), k.title, k.getAttribute('aria-label'), k.className, document.querySelector('#tn-vk-ansage').textContent]; }})()"
        z = s.js(zustand)
        assert z[0] == "…" and z[1] == z[2] == z[4] == "Wird gespeichert …" and "speichert" in z[3].split(), z
        assert s.warte(f"document.querySelector(\"{sel}\").title.startsWith('Noch nicht gespeichert')", sek=3), s.js(zustand)
        z = s.js(zustand)
        assert z[0] == "wartet" and "haengt" in z[3].split(), z
        assert z[1] == z[2] == z[4] == "Noch nicht gespeichert – keine Antwort vom Server", z
        # Die Zelle bleibt schmal, auch mit dem Zustand
        w = s.js(f"document.querySelector(\"{sel}\").closest('td').getBoundingClientRect().width")
        assert w <= 60, w
        s.js("window.__abbrechen()")
        assert s.warte("(() => { const t = document.querySelector('#toast'); return t && t.getAttribute('role') === 'alert'"
                       " && t.textContent.includes('Nicht gespeichert – keine Verbindung.'); })()", sek=3), "Fehler nicht sichtbar"
        z = s.js(zustand)
        assert z[0] == "" and "speichert" not in z[3].split(), z
        assert s.js(f"document.querySelector(\".tn-matrix input[data-vk][data-tid='{tids[2]}'][data-vid='{vids[3]}']\").checked") is False
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def _touch(u, lid, vids, tids):
    s = u.seite("redakteur", 1024, 768, touch=True)
    try:
        _oeffnen(s, lid)
        b = breite(s)
        print(f"Tabellenbreite 1024 × 768, Touch: {b} px")
        assert b <= 240 + ZAHL * 64, b
        assert s.js("document.documentElement.scrollWidth <= innerWidth"), "die Seite rollt seitwärts"
        masse = s.js(f"""(() => {{ const z = {ZELLE.format(tid=tids[0], vid=vids[0])};
          const k = z.querySelector('input').getBoundingClientRect(), d = z.querySelector('.vk-stand').getBoundingClientRect();
          return [k.width, k.height, d.width, d.height]; }})()""")
        assert all(m >= 44 for m in masse), masse
        # Ein Tipp auf die Mitte des Datums trifft den Knopf
        p = s.punkt(f".tn-matrix .vk-stand[data-tid='{tids[0]}'][data-vid='{vids[0]}']")
        assert p and p["trifft"], p
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def test_quelltext():
    js, css = lies(RK_JS), lies(RK_CSS)
    # Der volle Stempel bleibt für die Telefon-Karten; die Tabelle zeigt das kurze Datum.
    assert "function stempelText(st) {" in js and "function stempelKurz(st) {" in js
    assert '<small class="vk-stand${st ? (st.erfuellt ? " ja" : " nein") : ""}">${st ? stempelHtml(st) : ""}</small>' in js
    assert '<th scope="col" title="${esc(v.bezeichnung)}"><span class="tn-vor-titel">${esc(v.bezeichnung)}</span></th>' in js
    assert '<span class="nur-vorlesen" id="tn-vk-ansage" role="status" aria-live="polite"></span>' in js
    # Die übrigen Matrizen behalten die allgemeine Regel; die Tabelle der Teilnehmenden überschreibt sie gezielt.
    assert ".pruef .table-scroll th { font-size: var(--fs-klein); color: var(--grau); font-weight: 700;" in css
    assert ".pruef .tn-matrix th + th {" in css
    assert "Audit vom 04.12.2026, F12" in css and "Audit vom 04.12.2026, F12" in js


def test_matrix_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        lid, vids, tids = _aufbauen(u)
        _maus(u, lid, vids, tids)
        _speichern(u, lid, vids, tids)
        _touch(u, lid, vids, tids)


if __name__ == "__main__":
    test_quelltext()
    test_matrix_browser()
    print("ok")
