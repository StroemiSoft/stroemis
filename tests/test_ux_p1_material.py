"""UI/UX-Audit, Paket P1 „Datenverlust und Fehlbedienung“ – Materialablage und Einführung (Verhalten im Browser):
python tests/test_ux_p1_material.py  oder  pytest tests/test_ux_p1_material.py

L2-05  „Lösen“ einer Zuordnung am Artikel läuft sofort; der Toast nennt die Person und nimmt es mit „Rückgängig“ zurück.
       „Zuordnung lösen“ für gewählte Artikel fragt vorher nach – mit der Zahl und der Folge; „Abbrechen“ lässt alles.
EF-08  Nach „Übung unterbrechen“ steht auf der echten Seite derselbe Hinweis wie nach „Nicht jetzt“ („… im Profil unter
       „Einführungen“.“) – einmal, nicht bei jedem Laden.

Chromium über tests/einfuehrung_browser.Umgebung. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from einfuehrung_browser import Umgebung, uebersprungen

API = "/api/material"
DIALOG = "document.querySelector('dialog[open] #c-titel')"
IM_PROFIL = "Die Übung findest du jederzeit im Profil unter „Einführungen“."


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def aufbauen(u):
    """In „Übung Gliederung“ (aus der Umgebung) ein Ordner mit vier Artikeln, drei davon dem Übungskonto „mitglied“
    zugeordnet."""
    from mat_welt import katalog_grund, neuer_artikel, ordner
    ids = katalog_grund(u.adm)
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    fid = ordner(u.adm, gid, "Platzhalter Spind")
    artikel = [neuer_artikel(u.adm, ids["hms"], fid, serial_no=f"P1-{n}")["id"] for n in range(4)]
    for iid in artikel[:3]:
        r = u.adm.put(f"{API}/artikel/{iid}/zuordnung", json={"user_id": u.ids["mitglied"]})
        assert r.status_code == 200, r.get_json()
    return fid, artikel


def zugeordnet(u, iid):
    return u.sql("SELECT assigned_user_id FROM mat_item WHERE id = ?", (iid,))[0]["assigned_user_id"]


def vorbereiten(s, pfad, warten_auf):
    s.oeffnen(pfad, warten=0.3)
    assert da(s, f"document.querySelector({warten_auf!r})", 15), pfad
    s.dialoge_zu()


def l205_einzeln(u, iid, breite, hoehe, touch):
    wo = f"L2-05 einzeln {breite}×{hoehe}{' Touch' if touch else ''}"
    s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
    try:
        vorbereiten(s, f"/materialablage/artikel/{iid}", "[data-act=zuordnung-loesen]")
        assert s.klick("[data-act=zuordnung-loesen]") is None, wo
        assert da(s, "document.querySelector('#toast.mit-aktion .toast-aktion')", 5), wo
        assert not s.js("!!document.querySelector('dialog[open]')"), (wo, "keine Rückfrage")
        assert s.js("document.getElementById('toast').firstChild.textContent.trim()") == "Zuordnung zu Übungskonto mitglied gelöst"
        assert s.js("document.querySelector('#toast .toast-aktion').textContent") == "Rückgängig"
        assert zugeordnet(u, iid) is None, wo
        # „Rückgängig“: wieder an dieselbe Person, die Seite zeigt es.
        assert s.klick("#toast .toast-aktion") is None, wo
        assert da(s, "document.getElementById('toast').textContent === 'Wieder zugeordnet an Übungskonto mitglied'", 5), wo
        assert zugeordnet(u, iid) == u.ids["mitglied"], wo
        assert da(s, "document.querySelector('[data-act=zuordnung-loesen]')", 10), wo
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def l205_sammel(u, fid, artikel, breite, hoehe, touch):
    wo = f"L2-05 Sammel {breite}×{hoehe}{' Touch' if touch else ''}"
    s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
    try:
        vorbereiten(s, f"/materialablage/ordner/{fid}", ".mat-wahl-art")
        # Zwei Zugeordnete und einer ohne Person: Die Frage zählt die, deren Zuordnung gelöst wird.
        for iid in (artikel[0], artikel[1], artikel[3]):
            assert s.js(f"(() => {{ const c = document.querySelector('.mat-wahl-art[value=\"{iid}\"]'); c.click(); return c.checked; }})()"), (wo, iid)
        assert da(s, "document.querySelector('#mat-sammel:not([hidden]) [data-act=sammel-loesen]:not([hidden])')", 5), wo
        assert s.klick("[data-act=sammel-loesen]") is None, wo
        assert da(s, DIALOG, 5), (wo, "Rückfrage")
        assert s.js(f"{DIALOG}.textContent") == "Zuordnung von 2 Artikel lösen?"
        text = s.js("document.querySelector('dialog[open]').textContent")
        assert "Danach sind sie niemandem mehr zugeordnet; wem sie zugeordnet waren" in text and "Journal" in text, (wo, text)
        knoepfe = s.js("[...document.querySelectorAll('dialog[open] .dlg-actions button')].map((b) => [b.textContent, b.className])")
        assert knoepfe == [["Abbrechen", "btn secondary"], ["Zuordnung lösen", "btn"]], (wo, knoepfe)
        assert s.klick("dialog[open] #c-no") is None, wo
        assert da(s, f"!{DIALOG}", 5) and s.verlauf_ruhig(), wo
        assert [zugeordnet(u, i) for i in artikel[:2]] == [u.ids["mitglied"]] * 2, (wo, "Abbrechen lässt alles")
        # Ein Artikel: die Folge in der Einzahl (Prüfung P1-A04).
        s.js(f"document.querySelector('.mat-wahl-art[value=\"{artikel[1]}\"]').click(); true")
        assert s.klick("[data-act=sammel-loesen]") is None, wo
        assert da(s, DIALOG, 5), (wo, "Rückfrage Einzahl")
        assert s.js(f"{DIALOG}.textContent") == "Zuordnung von 1 Artikel lösen?"
        text = s.js("document.querySelector('dialog[open]').textContent")
        assert "Danach ist er niemandem mehr zugeordnet; wem er zugeordnet war" in text, (wo, text)
        assert s.klick("dialog[open] #c-no") is None, wo
        assert da(s, f"!{DIALOG}", 5) and s.verlauf_ruhig(), wo
        assert s.js(f"(() => {{ const c = document.querySelector('.mat-wahl-art[value=\"{artikel[1]}\"]'); c.click(); return c.checked; }})()"), wo
        assert s.klick("[data-act=sammel-loesen]") is None, wo
        assert da(s, DIALOG, 5), wo
        assert s.klick("dialog[open] #c-ok") is None, wo
        assert da(s, "/Zuordnung gelöst/.test(document.getElementById('toast').textContent)", 5), wo
        assert [zugeordnet(u, i) for i in artikel[:2]] == [None, None], wo
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()
    # Für die nächste Größe wieder zuordnen.
    for iid in artikel[:2]:
        assert u.adm.put(f"{API}/artikel/{iid}/zuordnung", json={"user_id": u.ids["mitglied"]}).status_code == 200


TOAST_HINWEIS = f"document.getElementById('toast')?.textContent === {IM_PROFIL!r}"


def ef08_unterbrechen(u, breite, hoehe, touch):
    wo = f"EF-08 {breite}×{hoehe}{' Touch' if touch else ''}"
    u.merker_leeren("mitglied")
    s = u.seite("mitglied", breite, hoehe, touch)
    try:
        s.oeffnen("/ankerplaetze", warten=0.5)
        s.js("location.href = '/ankerplaetze?uebung=grund'")
        assert da(s, "document.querySelector('.fuehrung-blase .fuehrung-unterbrechen')", 15), wo
        assert s.klick(".fuehrung-blase .fuehrung-unterbrechen", blase=True) is None, wo
        assert da(s, "location.pathname === '/ankerplaetze' && !location.search && document.readyState === 'complete'", 10), wo
        assert da(s, TOAST_HINWEIS, 5), (wo, s.js("document.getElementById('toast').textContent"))
        assert s.js("document.getElementById('toast').getAttribute('role')") == "status"
        assert u.merker("mitglied")["karte:grund"]["zustand"] == "unterbrochen"
        # Einmal: Neu laden zeigt ihn nicht wieder.
        s.js("location.reload()")
        s.b.warten(1.0)
        assert da(s, "document.readyState === 'complete' && document.querySelector('#toast')", 10), wo
        assert not s.warte(TOAST_HINWEIS, 2), (wo, "Hinweis nur einmal")
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def test_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        fid, artikel = aufbauen(u)
        for breite, hoehe, touch in ((360, 740, True), (1280, 900, False)):
            l205_einzeln(u, artikel[2], breite, hoehe, touch)
            l205_sammel(u, fid, artikel, breite, hoehe, touch)
            ef08_unterbrechen(u, breite, hoehe, touch)
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
