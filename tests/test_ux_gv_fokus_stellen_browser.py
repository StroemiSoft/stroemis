"""Fokus an den Fundstellen von L4-02 (UI/UX-Audit 11.12.2026, Abschnitt GV; Nachbesserung GV-A02, GV-A04).
python tests/test_ux_gv_fokus_stellen_browser.py  oder  pytest tests/test_ux_gv_fokus_stellen_browser.py

test_ux_gv_fokus_browser prüft den Fokuswächter an einer eingespritzten Liste und an zwei echten Stellen; hier stehen die
übrigen Fundstellen des Befunds, jede in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung, Chromium):
  - L2-02: Materialablage, „Alle Prüffreigaben verlängern“ → „Verlängern“ per Enter. Der Knopf geht weg, der Fokus steht
    auf dem Ergebnis (role="status"), nicht auf BODY – vorher wartete der Wächter auf den gesperrten, ausgeblendeten
    Knopf für immer.
  - L1-05: Esc in einem Dialog auf einer Adresse mit Sprungmarke (#…) – der Fokus steht wieder auf dem Auslöser.
  - OK-14: Kontoanfrage und „Passwort vergessen“ – die Erfolgsmeldung ersetzt das Formular und hat den Fokus.
  - L3-04: Strömipedia am Telefon, Kommentarblatt → „Antworten“ – der Fokus steht im Textfeld der Antwort.
  - AP-11: Ankerplätze, Großansicht „Mehr › Löschen“ → „Abbrechen“ – der Fokus steht auf „Mehr“.
Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import io
import os
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen
from mat_welt import H
from PIL import Image

AKTIV = """(() => { const a = document.activeElement; return { tag: a.tagName, id: a.id,
  text: (a.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 60), rolle: a.getAttribute('role') }; })()"""


def _enter(s):
    """Enter wie von der Tastatur – mit Text, sonst löst ein Knopf nicht aus."""
    s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13, text="\r")
    s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)


def _daten(u):
    d = {}
    # Eine befristete Prüffreigabe an der Gliederung des Materialwarts – „Alle Prüffreigaben verlängern“ steht dann da.
    d["gid"] = u.sql("SELECT folder_id FROM mat_folder_grant WHERE user_id = ? AND permission = 'verwalten'",
                     (u.ids["materialwart"],))[0]["folder_id"]
    u.sql("INSERT INTO mat_folder_grant (folder_id, user_id, permission, valid_until, granted_by, created_at) "
          "VALUES (?, ?, 'pruefen', date('now', '+20 days'), 1, datetime('now'))", (d["gid"], u.ids["pruefer"]))
    # Strömipedia: eine Seite mit einem Kommentar an einer Textstelle.
    r = u.adm.post("/api/wiki/pages", json={"title": "Platzhalter Kommentarseite", "parent_id": None,
                                            "content": "Platzhalter-Absatz mit einer Zitatstelle zum Kommentieren."})
    assert r.status_code == 201, r.get_json()
    d["slug"] = r.json["page"]["slug"]
    r = u.adm.post(f"/api/wiki/pages/{r.json['page']['id']}/comments", json={"body": "Platzhalter", "quote": "Zitatstelle"})
    assert r.status_code == 201, r.get_json()
    # Ankerplätze: ein eigenes Album des Redakteurs mit einem Bild.
    red = u._anmelden(mail("redakteur"), PASSWORT)
    r = red.post("/api/albums", json={"title": "Platzhalter-Album Fokus", "category": "seil"}, headers=H)
    assert r.status_code == 201, r.get_json()
    d["aid"] = r.json["album"]["id"]
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), (20, 90, 160)).save(buf, "JPEG", quality=80)
    buf.seek(0)
    r = red.post(f"/api/albums/{d['aid']}/photos", data={"files": [(buf, "1.jpg")]}, headers=H, content_type="multipart/form-data")
    assert r.status_code == 201, r.get_json()
    return d


def _verlaengern(u, d):
    s = u.seite("materialwart", 1280, 800, touch=False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/ordner/{d['gid']}?freigaben=verlaengern", warten=1.0)
        assert s.warte("!!document.querySelector('#mf-verlaengern')", 10)
        s.js("document.getElementById('mf-verlaengern').focus()")
        _enter(s)
        assert s.warte("!!document.querySelector('dialog[open] #mfv-ok')", 5)
        s.js("document.getElementById('mfv-ok').focus()")
        _enter(s)
        assert s.warte("!!document.querySelector('#mfv-ergebnis .notice')", 10)
        s.b.warten(0.8)                                   # Wächter (30 ms) und Neuladen der Liste darunter
        a = s.js(AKTIV)
        assert a["id"] == "mfv-ergebnis" and a["rolle"] == "status" and "verlängert" in a["text"], a
        assert s.js("document.getElementById('mfv-ok').hidden")
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def _sprungmarke(u, d):
    s = u.seite("materialwart", 1280, 800, touch=False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/ordner/{d['gid']}/import#bi-nacharbeit", warten=1.5)
        s.js("""(() => { const b = document.createElement('button'); b.id = 'probe-knopf'; b.type = 'button';
          b.textContent = 'Platzhalter öffnen'; document.querySelector('main').append(b);
          b.addEventListener('click', () => S.dialog('<h2>Platzhalter</h2><input id="probe-feld" aria-label="Platzhalter">'
            + '<div class="dlg-actions"><button class="btn secondary" data-close type="button">Abbrechen</button></div>'));
          b.focus(); })()""")
        _enter(s)
        assert s.warte("!!document.querySelector('dialog[open] #probe-feld')", 3)
        s.b.warten(0.3)
        s.taste("Escape", "Escape", 27)
        assert s.warte("!document.querySelector('dialog[open]')", 3)
        assert s.warte("document.activeElement.id === 'probe-knopf'", 3), s.js(AKTIV)
    finally:
        s.schliessen()


def _meldungen(u):
    s = u.seite("mitglied", 360, 740, touch=True, angebot=False)
    try:
        s.b.rufen("Network.clearBrowserCookies")
        s.oeffnen("/register", warten=1.0)
        assert s.warte("!!document.getElementById('f-register')", 5)
        for sel, wert in (("#name", "Platzhalter Anfrage"), ("#gliederung", "Platzhalter-Gliederung"),
                          ("#email", "fokus-anfrage@example.invalid"), ("#password", "Platzhalter123")):
            assert not s.tippen(sel, wert)
        assert not s.klick("#f-register button[type=submit]")
        assert s.warte("!!document.querySelector('#f-register .notice')", 10)
        s.b.warten(0.5)
        a = s.js(AKTIV)
        assert a["tag"] == "P" and a["text"], a
        assert s.js("document.activeElement === document.querySelector('#f-register .notice')"), a
        s.oeffnen("/forgot", warten=1.0)
        assert not s.tippen("#email", "fokus-anfrage@example.invalid")
        assert not s.klick("#f-forgot button[type=submit]")
        assert s.warte("!!document.querySelector('#f-forgot .notice')", 10)
        s.b.warten(0.5)
        assert s.js("document.activeElement === document.querySelector('#f-forgot .notice')"), s.js(AKTIV)
    finally:
        s.schliessen()


def _kommentarblatt(u, d):
    s = u.seite("mitglied", 360, 740, touch=True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{d['slug']}", warten=1.0)
        assert s.warte("!!document.querySelector('#article mark.cq')", 10)
        s.js("document.querySelector('#article mark.cq').scrollIntoView({ block: 'center' })")
        s.b.warten(0.3)
        assert not s.klick("#article mark.cq")
        assert s.warte("!!document.querySelector('dialog[open] #dlg-body [data-reply]')", 5)
        s.js("document.querySelector('#dlg-body [data-reply]').click()")
        assert s.warte("!!document.querySelector('dialog[open] #c-text')", 5)
        assert s.warte("document.activeElement.id === 'c-text'", 3), s.js(AKTIV)
        assert s.dialoge_zu()
    finally:
        s.schliessen()


def _grossansicht(u, d):
    s = u.seite("redakteur", 1280, 800, touch=False, angebot=False)
    try:
        s.oeffnen(f"/ankerplaetze#album={d['aid']}", warten=1.5)
        assert s.warte("!!document.querySelector('#panel .photo-grid button')", 10)
        assert not s.klick("#panel .photo-grid button")
        assert s.warte("!!document.querySelector('#lightbox details.menue > summary')", 5)
        assert not s.klick("#lightbox details.menue > summary")
        assert s.warte("!!document.querySelector('#lightbox details.menue[open] #lb-del')", 3)
        s.js("document.getElementById('lb-del').scrollIntoView({ block: 'nearest' })")
        s.b.warten(0.3)
        k = s.klick("#lb-del")
        assert not k, k
        assert s.warte("!!document.querySelector('dialog[open] #c-no')", 5)
        assert not s.klick("dialog[open] #c-no")
        assert s.warte("!document.querySelector('dialog[open] #c-no')", 3)
        assert s.warte("document.activeElement.tagName === 'SUMMARY' && !!document.activeElement.closest('#lightbox')", 3), \
            s.js(AKTIV)
    finally:
        s.schliessen()


def test_ux_gv_fokus_stellen_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        d = _daten(u)
        _verlaengern(u, d)
        _sprungmarke(u, d)
        _meldungen(u)
        _kommentarblatt(u, d)
        _grossansicht(u, d)


if __name__ == "__main__":
    test_ux_gv_fokus_stellen_browser()
    print("ok")
