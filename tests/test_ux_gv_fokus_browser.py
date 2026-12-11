"""Fokus, Dialoge, Rückfragen und Meldungen im Browser (UI/UX-Audit 11.12.2026, Abschnitt GV: L4-02 mit RK-03, LS-05,
AP-11, L1-05; SN-06, L1-02; RK-06; LS-07 mit TX-08; AP-06).
python tests/test_ux_gv_fokus_browser.py  oder  pytest tests/test_ux_gv_fokus_browser.py

Geprüft in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium, am Rechner (1280 px,
Maus) und am Telefon (360 px, Touch):
  - Folgedialog im selben Dialog (S.dialog bei offenem #dlg): beginnt oben (scrollTop 0), der Titel ist im Bild; Fokus
    am Finger auf dem Titel, mit der Maus auf dem ersten Bedienelement (L1-02, SN-06).
  - Klebende Knopfzeile: --dlg-fuss ist ihre gemessene Höhe; eine Feldmeldung direkt darüber endet über der Zeile
    (RK-06).
  - Fokuswächter (L4-02): Zeichnet eine Ansicht den Knopf mit dem Fokus neu, bekommt ihn das Gegenstück; fehlt es, die
    Überschrift des Bereichs; ein während der Anfrage gesperrter Knopf bekommt ihn danach zurück (LS-05). Riegenkarten:
    „↓“ einer Leistung per Enter – der Fokus bleibt auf „↓“ derselben Leistung.
  - Rückfrage (LS-07, AP-11): Leitstelle „Mehr › Löschen“ – Titel „Konto „Name“ löschen?“, Knöpfe „Abbrechen“ und
    „Löschen“, keine Nullposten; nach Esc steht der Fokus auf „Mehr“ der Zeile (nicht auf BODY).
  - Toast (AP-06): liegt nie auf dem Element mit dem Fokus.
Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import os
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen

AKTIV = """(() => { const a = document.activeElement; return { tag: a.tagName, id: a.id,
  text: (a.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 40),
  daten: Object.assign({}, a.dataset) }; })()"""


def _enter(s):
    """Enter wie von der Tastatur – mit Text, sonst löst ein Knopf nicht aus."""
    s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13, text="\r")
    s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)


def _daten(u):
    r = u.adm.post("/api/admin/users", json={"email": mail("leitstelle"), "password": PASSWORT, "name": "Platzhalter Leitstelle",
                                             "rechte": {"verwaltung": 3, "pruefungen": 3}})
    assert r.status_code == 201, r.get_json()
    lid = u.sql("SELECT id FROM pruef_lehrgaenge ORDER BY id LIMIT 1")[0]["id"]
    for name in ("Platzhalter-Leistung A", "Platzhalter-Leistung B", "Platzhalter-Leistung C"):
        r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": name})
        assert r.status_code == 201, r.get_json()
    return lid


def _dialoge(s, touch):
    wo = "Touch" if touch else "Maus"
    s.oeffnen("/leitstelle", warten=1.0)
    # L1-02: Folgedialog nach Rollen bis ans Ende.
    s.js("""S.dialog('<h2>Platzhalter Eins</h2>' + '<p>Platzhalter</p>'.repeat(120)
      + '<div class="dlg-actions"><button class="btn" id="probe-weiter" type="button">Weiter</button></div>', (dlg, body) => {
        body.querySelector('#probe-weiter').onclick = () => S.dialog('<h2>Platzhalter Zwei</h2>' + '<p>Platzhalter</p>'.repeat(80)
          + '<label for="probe-feld">Platzhalter</label><input id="probe-feld" type="text">'
          + '<div class="dlg-actions"><button class="btn secondary" data-close type="button">Abbrechen</button>'
          + '<button class="btn" id="probe-ok" type="button">Speichern</button></div>'); })""")
    assert s.warte("!!document.querySelector('dialog[open] #probe-weiter')", 3)
    s.js("document.querySelector('dialog[open] .dlg-body').scrollTop = 1e6")
    assert not s.klick("#probe-weiter")
    assert s.warte("document.querySelector('dialog[open] h2').textContent === 'Platzhalter Zwei'", 3)
    s.b.warten(0.3)
    lage = s.js("""(() => { const d = document.querySelector('dialog[open]'), b = d.querySelector('.dlg-body'),
      h = d.querySelector('h2').getBoundingClientRect(); return { scroll: b.scrollTop, titel: Math.round(h.top), hoehe: innerHeight }; })()""")
    assert lage["scroll"] == 0 and 0 <= lage["titel"] < lage["hoehe"], (wo, lage)
    a = s.js(AKTIV)
    if touch:
        assert a["tag"] == "H2", (wo, a)                # am Finger der Titel (keine Tastatur, die aufspringt)
    else:
        assert a["tag"] == "INPUT" and a["id"] == "probe-feld", (wo, a)
    # RK-06: --dlg-fuss = Höhe der Knopfzeile; die Meldung am Feld darüber endet über der Zeile.
    fuss = s.js("""(() => { const b = document.querySelector('dialog[open] .dlg-body'), f = b.querySelector(':scope > .dlg-actions:last-child');
      return { gemessen: parseFloat(getComputedStyle(b).getPropertyValue('--dlg-fuss')), hoehe: f.getBoundingClientRect().height }; })()""")
    assert abs(fuss["gemessen"] - fuss["hoehe"]) <= 1, (wo, fuss)
    s.js("S.feldFehler(document.getElementById('probe-feld'), 'Platzhalter-Meldung über drei Zeilen, die über der klebenden "
         "Knopfzeile stehen muss – auch auf schmalen Geräten, wo sie umbricht.')")
    s.b.warten(0.4)
    r = s.js("""(() => { const m = document.getElementById('probe-feld-fehler').getBoundingClientRect(),
      f = document.querySelector('dialog[open] .dlg-body > .dlg-actions:last-child').getBoundingClientRect();
      return { meldung: Math.round(m.bottom), fuss: Math.round(f.top) }; })()""")
    assert r["meldung"] <= r["fuss"], (wo, r)
    assert s.dialoge_zu()


def _waechter(s, lid, touch):
    wo = "Touch" if touch else "Maus"
    s.oeffnen("/leitstelle", warten=1.0)
    # Neu gezeichnet: das Gegenstück (gleiche data-*), sonst die Überschrift; nie BODY.
    s.js("""(() => { const box = document.createElement('section'); box.id = 'probe-box';
      box.innerHTML = '<h2>Platzhalter-Liste</h2><div id="probe-liste"></div>'; document.querySelector('main').prepend(box);
      const liste = document.getElementById('probe-liste');
      window.probeZeichnen = (n) => { liste.innerHTML = Array.from({ length: n }, (_, i) =>
        `<button type="button" data-act="probe" data-nr="${i}">Platzhalter ${i}</button>`).join(''); };
      probeZeichnen(3); liste.querySelector('[data-nr="1"]').focus(); })()""")
    s.js("probeZeichnen(3)")
    assert s.warte("document.activeElement.dataset.nr === '1' && document.activeElement.isConnected", 3), (wo, s.js(AKTIV))
    s.js("probeZeichnen(1)")
    assert s.warte("document.activeElement.tagName === 'H2' && document.activeElement.textContent === 'Platzhalter-Liste'", 3), \
        (wo, s.js(AKTIV))
    # Gesperrt während der Anfrage, danach wieder frei: zurück auf den Knopf (Testmail, LS-05).
    s.js("probeZeichnen(2); const k = document.querySelector('[data-nr=\"0\"]'); k.focus(); k.disabled = true")
    s.b.warten(0.2)
    s.js("document.querySelector('[data-nr=\"0\"]').disabled = false")
    assert s.warte("document.activeElement.dataset.nr === '0'", 3), (wo, s.js(AKTIV))
    # Riegenkarten: „↓“ einer Leistung per Enter – danach steht der Fokus auf „↓“ derselben Leistung (L4-02).
    s.oeffnen(f"/riegenkarten/{lid}", warten=1.0)
    assert not s.klick("#reiter-leistungen")
    assert s.warte("!!document.querySelector('[data-act=pl-runter]')", 10)
    l1 = s.js("(() => { const b = document.querySelector('[data-act=pl-runter]'); b.focus(); return b.dataset.lid; })()")
    _enter(s)
    assert s.warte("!!document.querySelector('#toast.show')", 10)
    assert s.warte(f"document.activeElement.dataset.act === 'pl-runter' && document.activeElement.dataset.lid === '{l1}'", 3), \
        (wo, s.js(AKTIV))


def _rueckfrage(s):
    s.oeffnen("/leitstelle", warten=1.0)
    assert s.warte("!!document.querySelector('#users tr[data-id] [data-act=delete]')", 10)
    s.js("""(() => { const z = [...document.querySelectorAll('#users tr[data-id]')].find((t) => t.querySelector('[data-act=delete]')
      && t.getClientRects().length); z.dataset.probe = 'zeile'; })()""")
    assert not s.klick("#users tr[data-probe=zeile] summary")
    assert s.warte("!!document.querySelector('#users tr[data-probe=zeile] details[open]')", 3)
    assert not s.klick("#users tr[data-probe=zeile] [data-act=delete]")
    assert s.warte("!!document.querySelector('dialog[open] #u-folgen')", 10)
    s.b.warten(0.3)
    d = s.js("""(() => { const d = document.querySelector('dialog[open]');
      return { titel: d.querySelector('h2').textContent, knoepfe: [...d.querySelectorAll('.dlg-actions button')].map((b) => b.textContent.trim()),
               text: d.textContent.replace(/\\s+/g, ' ') }; })()""")
    assert d["titel"].startswith("Konto „") and d["titel"].endswith("“ löschen?"), d
    assert d["knoepfe"] == ["Abbrechen", "Löschen"], d
    assert " 0 " not in d["text"] and "Endgültig" not in d["text"], d
    s.taste("Escape", "Escape", 27)
    assert s.warte("!document.querySelector('dialog[open]')", 3)
    assert s.warte("document.activeElement.tagName === 'SUMMARY' && !!document.activeElement.closest('tr[data-probe=zeile]')", 3), \
        s.js(AKTIV)


def _toast(s):
    s.oeffnen("/leitstelle", warten=1.0)
    # Ein Feld ganz unten im Fenster hat den Fokus – die Meldung legt sich nicht darauf (AP-06).
    s.js("""(() => { const f = document.createElement('input'); f.id = 'probe-unten'; f.setAttribute('aria-label', 'Platzhalter');
      f.style.cssText = 'position: fixed; left: 0; right: 0; bottom: 20px; height: 48px; width: 100%; z-index: 1';
      document.body.append(f); f.focus(); S.toast('Platzhalter-Meldung'); })()""")
    assert s.warte("!!document.querySelector('#toast.show')", 3)
    s.b.warten(0.4)
    r = s.js("""(() => { const t = document.getElementById('toast').getBoundingClientRect(),
      f = document.getElementById('probe-unten').getBoundingClientRect();
      return { deckt: !(t.bottom <= f.top || t.top >= f.bottom), toast: [Math.round(t.top), Math.round(t.bottom)],
               feld: [Math.round(f.top), Math.round(f.bottom)] }; })()""")
    assert not r["deckt"], r


def test_ux_gv_fokus_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        lid = _daten(u)
        for breite, hoehe, touch in ((1280, 800, False), (360, 740, True)):
            s = u.seite("leitstelle", breite, hoehe, touch=touch, angebot=False)
            try:
                _dialoge(s, touch)
                _waechter(s, lid, touch)
                if not touch:
                    _rueckfrage(s)          # die Zeilenknöpfe der Konten stehen am Telefon im Bearbeiten-Dialog
                _toast(s)
                s.sammeln()
                assert not s.fehler, s.fehler
            finally:
                s.schliessen()


if __name__ == "__main__":
    test_ux_gv_fokus_browser()
    print("ok")
