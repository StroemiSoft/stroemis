"""UI/UX-Audit, Paket P1 „Datenverlust und Fehlbedienung“ – Riegenkarten (Verhalten im Browser):
python tests/test_ux_p1_riegen.py  oder  pytest tests/test_ux_p1_riegen.py

L4-01  Der senkrechte Rollstand bleibt beim Neuzeichnen der Lehrgangsseite: nach dem Speichern einer Person weit unten,
       nach einem Häkchen „Voraussetzung“ und nach einer Bewertung (vorher stand man wieder oben, Telefon 1399 → 0). Das
       Gegenstück dessen, was man angetippt hat (Name, Häkchen, Zelle), bleibt im Bild; das Häkchen behält den Fokus.
L4-G01 Foto im Bewertungsdialog: hochladen, im Leuchtkasten löschen, ein anderes wählen – es wird hochgeladen (vorher ging
       ein leerer PUT voraus, der den leeren Versuch löschte, und das Foto blieb still liegen). Ohne Änderung kein PUT.
       Lehnt der Server die einzige Datei ab, bleibt kein leerer Versuch „in Arbeit“ zurück (Prüfung P1-A02); ein Foto
       danach wird hochgeladen.
L4-03  Im Editor „Beschreibung“ des Leistungsdialogs führen Tab und Umschalt+Tab außerhalb von Listen und Tabellen aus dem
       Text heraus bzw. hinein; der Text bekommt keinen Tabulator.

Chromium über tests/einfuehrung_browser.Umgebung (Konto „leitung“, Leitung im Lehrgang). Ohne Chromium „übersprungen“
mit rc 0. Alle Inhalte sind Platzhalter."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BILD = os.path.join(WURZEL, "app/static/uebung/karte/uebungsbild-1.jpg")
KEIN_BILD = os.path.join(WURZEL, "requirements.txt")          # ein Dateityp, den der Server ablehnt
API = "/api/pruefungen"
DLG = "document.querySelector('dialog#dlg[open]')"


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def lehrgang(u):
    """Ein Lehrgang mit 24 Teilnehmenden, zwei Voraussetzungen und drei Leistungen – angelegt wie in Umgebung, gefüllt von
    der Leitung."""
    c = u._anmelden(mail("leitung"), PASSWORT)
    r = u.adm.post(f"{API}/lehrgaenge", json={"titel": "Platzhalter Lehrgang P1", "status": "laufend", "ausbilder": [
        {"user_id": u.ids["leitung"], "funktion": "Platzhalter", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    for i in range(1, 25):
        r = c.post(f"{API}/lehrgaenge/{lid}/teilnehmer", json={"name": f"Platzhalter {i:02d}", "vorname": "Person"})
        assert r.status_code == 201, r.get_json()
    for i in (1, 2):
        assert c.post(f"{API}/lehrgaenge/{lid}/voraussetzungen", json={"bezeichnung": f"Platzhalter Voraussetzung {i}"}).status_code == 201
    for i in (1, 2, 3):
        r = c.post(f"{API}/lehrgaenge/{lid}/leistungen", json={"bezeichnung": f"Platzhalter Leistung {i}",
                                                              "kriterien": ["Platzhalter Kriterium a", "Platzhalter Kriterium b"]})
        assert r.status_code == 201, r.get_json()
    return c, lid


def oeffnen(s, lid, reiter):
    s.oeffnen(f"/riegenkarten/{lid}#{reiter}", warten=0.5)
    assert da(s, "document.querySelector('#reiter-inhalt') && document.querySelector('[data-act]')", 15), reiter
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def im_bild(s, sel):
    return s.js(f"""(() => {{ const el = [...document.querySelectorAll({sel!r})].find((e) => e.getClientRects().length);
      if (!el) return null; const r = el.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }})()""")


def ruhig(s, sek=1.5):
    """Bis der Rollstand sich nicht mehr ändert (Neuzeichnen nach der Antwort des Servers)."""
    letzte, ende = None, time.time() + sek
    while time.time() < ende:
        y = s.js("scrollY")
        if y == letzte:
            return y
        letzte = y
        s.b.warten(0.25)
    return letzte


def hinrollen(s, sel):
    """Das Element weit unten in die Mitte des Bildes rollen; liefert den Rollstand."""
    assert s.js(f"(() => {{ const el = [...document.querySelectorAll({sel!r})].filter((e) => e.getClientRects().length).pop();"
                " if (!el) return false; el.scrollIntoView({ block: 'center' }); return true; })()"), sel
    s.b.warten(0.3)
    return s.js("scrollY")


def l401_rollstand(u, lid, breite, hoehe, touch):
    wo = f"L4-01 {breite}×{hoehe}{' Touch' if touch else ''}"
    s = u.seite("leitung", breite, hoehe, touch, angebot=False)
    try:
        # a) Teilnehmende: die vorletzte Person bearbeiten und speichern.
        oeffnen(s, lid, "teilnehmer")
        tid = s.js("[...document.querySelectorAll('[data-act=tn-edit]')].filter((e) => e.getClientRects().length).slice(-2)[0].dataset.tid")
        sel = f"[data-act=tn-edit][data-tid='{tid}']"
        vor = hinrollen(s, sel)
        assert vor > 600, (wo, "Die Seite ist lang genug", vor)
        assert s.klick(sel) is None, wo
        assert da(s, "document.querySelector('dialog[open] #tn-save')", 5), wo
        assert s.klick("dialog[open] #tn-save") is None, wo
        assert da(s, "!document.querySelector('dialog[open]')", 10), wo
        nach = ruhig(s)
        assert abs(nach - vor) <= 40, (wo, "Teilnehmende", vor, nach)
        assert im_bild(s, sel), (wo, "Person im Bild")
        # b) Häkchen „Voraussetzung“ der letzten Person (am Telefon in der aufgeklappten Karte).
        s.js("document.querySelectorAll('details.vor-klapp').forEach((d) => { d.open = true; }); true")
        sel = "input[data-vk]:not(:disabled)"
        vor = hinrollen(s, sel)
        kennung = s.js(f"(() => {{ const el = [...document.querySelectorAll({sel!r})].filter((e) => e.getClientRects().length).pop();"
                       " return [el.dataset.vk, el.dataset.tid || el.closest('[data-tid]')?.dataset.tid, el.checked]; })()")
        s.js(f"[...document.querySelectorAll({sel!r})].filter((e) => e.getClientRects().length).pop().setAttribute('data-probe', '1'); true")
        assert s.klick("[data-probe='1']") is None, wo
        gegen = f"input[data-vk='{kennung[0]}']"
        assert da(s, f"[...document.querySelectorAll(\"{gegen}\")].some((e) => e.checked !== {str(kennung[2]).lower()})", 10), wo
        s.b.warten(0.8)
        nach = ruhig(s)
        assert abs(nach - vor) <= 60, (wo, "Häkchen", vor, nach)
        assert s.js(f"(() => {{ const a = document.activeElement; return !!a && a.matches(\"{gegen}\"); }})()"), (wo, "Fokus am Häkchen")
        assert s.js("(() => { const r = document.activeElement.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; })()"), \
            (wo, "Häkchen im Bild")
        # c) Bewertung: die letzte Zelle bzw. Zeile bewerten.
        oeffnen(s, lid, "bewertung")
        sel = "[data-act=zelle]:not(.gesperrt)"
        vor = hinrollen(s, sel)
        s.js(f"[...document.querySelectorAll({sel!r})].filter((e) => e.getClientRects().length).pop().setAttribute('data-probe', '2'); true")
        tid, lid_l = s.js("(() => { const e = document.querySelector(\"[data-probe='2']\"); return [e.dataset.tid, e.dataset.lid]; })()")
        if vor > 300:
            assert s.klick("[data-probe='2']") is None, wo
            assert da(s, DLG, 5), wo
            assert im_dialog_klick(s, "dialog#dlg[open] #bw-wahl button[data-erg=bestanden]") is None, wo
            assert da(s, "/Gespeichert/.test(document.querySelector('#bw-stand').textContent)", 10), wo
            assert s.klick("dialog#dlg[open] #bw-schliessen") is None, wo
            assert da(s, "!document.querySelector('dialog[open]')", 10), wo
            s.b.warten(0.8)
            nach = ruhig(s)
            assert abs(nach - vor) <= 60, (wo, "Bewertung", vor, nach)
            assert im_bild(s, f"[data-act=zelle][data-tid='{tid}'][data-lid='{lid_l}']"), (wo, "Zelle im Bild")
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def im_dialog_klick(s, sel):
    """Ein Klick auf ein Element im Dialog – erst in dessen Mitte gerollt; unten klebt die Fußleiste mit dem Speicherstand."""
    s.js(f"document.querySelector({sel!r}).scrollIntoView({{ block: 'center' }}); true")
    s.b.warten(0.2)
    return s.klick(sel)


def datei_waehlen(s, knopf, datei=BILD):
    """Die Dateiauswahl über den Knopf öffnen und eine Datei wählen, sonst das Übungsbild (CDP fängt den Dialog ab)."""
    s.b.rufen("Page.setInterceptFileChooserDialog", enabled=True)
    s.b.ereignisse = []
    assert im_dialog_klick(s, knopf) is None, (knopf, s.punkt(knopf))
    knoten, ende = None, time.time() + 10
    while knoten is None and time.time() < ende:
        s.b.warten(0.1)
        knoten = next((e["params"]["backendNodeId"] for e in s.b.ereignisse if e.get("method") == "Page.fileChooserOpened"), None)
    assert knoten, "keine Dateiauswahl"
    s.b.rufen("DOM.setFileInputFiles", files=[datei], backendNodeId=knoten)


def g01_foto(u, c, lid, breite, hoehe, touch):
    wo = f"L4-G01 {breite}×{hoehe}{' Touch' if touch else ''}"
    s = u.seite("leitung", breite, hoehe, touch, angebot=False)
    try:
        oeffnen(s, lid, "bewertung")
        s.js("(() => { const z = [...document.querySelectorAll('[data-act=zelle]:not(.gesperrt)')].filter((e) => e.getClientRects().length);"
             " const k = z.find((e) => !/bestanden|mangelhaft|in Arbeit/.test(e.textContent)) || z[0]; k.setAttribute('data-probe', 'g'); return true; })()")
        tid, leistung = s.js("(() => { const e = document.querySelector(\"[data-probe='g']\"); return [e.dataset.tid, +e.dataset.lid]; })()")
        assert s.klick("[data-probe='g']") is None, wo
        assert da(s, DLG, 5), wo
        datei_waehlen(s, "dialog#dlg[open] #bw-medien-knopf")
        assert da(s, "document.querySelectorAll('dialog#dlg[open] button.medium').length === 1", 20), wo
        # Im Leuchtkasten löschen.
        assert im_dialog_klick(s, "dialog#dlg[open] button.medium") is None, wo
        assert da(s, "document.querySelector('#lightbox[open] #lb-del') && document.querySelector('#lightbox[open] img')?.complete", 8), wo
        s.b.warten(0.5)                            # das Bild steht, der Leuchtkasten hat seine Größe
        assert s.klick("#lightbox[open] #lb-del") is None, wo
        assert da(s, "document.querySelector('dialog[open] .dlg-actions .btn.danger')", 5), wo
        s.js("[...document.querySelectorAll('dialog[open] .dlg-actions .btn.danger')].pop().setAttribute('data-probe', 'weg'); true")
        assert s.klick("[data-probe='weg']") is None, wo
        assert da(s, f"!document.querySelector('#lightbox[open]') && {DLG} && "
                     "!document.querySelectorAll('dialog#dlg[open] button.medium').length", 15), wo
        s.b.warten(0.8)
        # Ein anderes Foto: Es wird hochgeladen – ohne PUT davor (nichts geändert).
        n = len(u.protokoll)
        datei_waehlen(s, "dialog#dlg[open] #bw-medien-knopf")
        assert da(s, "document.querySelectorAll('dialog#dlg[open] button.medium').length === 1", 20), \
            (wo, [x[:2] for x in u.protokoll[n:] if x[1].startswith(API)], s.js("document.getElementById('toast').textContent"))
        schreiben = [x[:2] for x in u.protokoll[n:] if x[1].startswith(API) and x[0] != "GET"]
        assert [m for m, _ in schreiben] == ["POST"] and schreiben[0][1].endswith("/medien"), (wo, schreiben)
        versuche = c.get(f"{API}/teilnehmer/{tid}/versuche").json
        medien = sum(len(v.get("medien") or []) for v in (versuche.get("versuche") or []) if v["leistung_id"] == leistung)
        assert medien == 1, (wo, versuche)
        assert s.klick("dialog#dlg[open] #bw-schliessen") is None, wo
        assert da(s, "!document.querySelector('dialog[open]')", 10), wo
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def g01_abgelehnt(u, c, lid):
    """P1-A02: Ohne Versuch legt die Dateiwahl einen an. Lehnt der Server die Datei ab, wird er wieder entfernt – vorher
    blieb die Zelle „in Arbeit“, ohne dass etwas erfasst war."""
    wo = "L4-G01 abgelehnt 1280×900"
    s = u.seite("leitung", 1280, 900, False, angebot=False)
    try:
        oeffnen(s, lid, "bewertung")
        s.js("(() => { const z = [...document.querySelectorAll('[data-act=zelle]:not(.gesperrt)')].filter((e) => e.getClientRects().length"
             " && /offen/.test(e.textContent)); z[0].setAttribute('data-probe', 'a'); return true; })()")
        tid, leistung = s.js("(() => { const e = document.querySelector(\"[data-probe='a']\"); return [e.dataset.tid, +e.dataset.lid]; })()")
        zelle = f"[data-act=zelle][data-tid='{tid}'][data-lid='{leistung}']"
        versuche = lambda: [v for v in (c.get(f"{API}/teilnehmer/{tid}/versuche").json.get("versuche") or [])
                            if v["leistung_id"] == leistung]
        assert not versuche(), wo
        assert s.klick("[data-probe='a']") is None, wo
        assert da(s, DLG, 5), wo
        datei_waehlen(s, "dialog#dlg[open] #bw-medien-knopf", KEIN_BILD)
        assert da(s, "document.getElementById('toast').classList.contains('err') && /Dateityp/.test(document.getElementById('toast').textContent)", 15), \
            (wo, s.js("document.getElementById('toast').textContent"))
        assert da(s, "/Wird beim Eintragen gespeichert/.test(document.querySelector('#bw-stand').textContent)", 10), \
            (wo, s.js("document.querySelector('#bw-stand').textContent"))
        assert not versuche(), (wo, "kein leerer Versuch", versuche())
        assert s.js("document.querySelector('#bw-up').classList.contains('hidden') && !document.querySelector('#bw-medien-knopf').disabled"), wo
        # Danach ein Foto: Es entsteht ein Versuch mit genau diesem Foto.
        datei_waehlen(s, "dialog#dlg[open] #bw-medien-knopf")
        assert da(s, "document.querySelectorAll('dialog#dlg[open] button.medium').length === 1", 20), wo
        assert [len(v.get("medien") or []) for v in versuche()] == [1], (wo, versuche())
        # Wieder ohne Foto: schließen – die Zelle steht „in Arbeit“ (mit Foto), nicht „offen“.
        assert s.klick("dialog#dlg[open] #bw-schliessen") is None, wo
        assert da(s, f"!document.querySelector('dialog[open]') && /in Arbeit/.test(document.querySelector(\"{zelle}\").textContent)", 10), \
            (wo, s.js(f"document.querySelector(\"{zelle}\").textContent"))
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


IM_TEXT = "document.activeElement && document.activeElement.classList.contains('ProseMirror')"


def l403_tab(u, lid):
    wo = "L4-03 1280×900"
    s = u.seite("leitung", 1280, 900, False, angebot=False)
    try:
        oeffnen(s, lid, "leistungen")
        assert s.klick("[data-act=pl-neu]") is None, wo
        pm = "document.querySelector('dialog[open] .toastui-editor-ww-container .ProseMirror')"
        assert da(s, pm, 10), wo
        s.js(f"{pm}.focus(); true")
        s.b.rufen("Input.insertText", text="Platzhalter Beschreibung")
        assert da(s, f"{pm}.textContent.includes('Platzhalter Beschreibung')", 5), wo
        for art in ("keyDown", "keyUp"):
            s.b.rufen("Input.dispatchKeyEvent", type=art, key="Tab", code="Tab", windowsVirtualKeyCode=9)
        assert da(s, f"!({IM_TEXT}) && document.activeElement.closest('dialog[open]')", 5), \
            (wo, s.js("document.activeElement.outerHTML.slice(0, 120)"))
        assert "\t" not in s.js(f"{pm}.textContent") and s.js(f"{pm}.textContent").strip() == "Platzhalter Beschreibung"
        for art in ("keyDown", "keyUp"):
            s.b.rufen("Input.dispatchKeyEvent", type=art, key="Tab", code="Tab", windowsVirtualKeyCode=9, modifiers=8)
        assert da(s, IM_TEXT, 5), (wo, s.js("document.activeElement.outerHTML.slice(0, 120)"))
        s.dialoge_zu()
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


def test_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        c, lid = lehrgang(u)
        for breite, hoehe, touch in ((360, 740, True), (1280, 900, False)):
            l401_rollstand(u, lid, breite, hoehe, touch)
        g01_foto(u, c, lid, 360, 740, True)
        g01_foto(u, c, lid, 1280, 900, False)
        g01_abgelehnt(u, c, lid)
        l403_tab(u, lid)
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
