"""UI/UX-Audit, Paket P1 – Nachtrag Frage 8a (Entscheidung des Nutzers vom 11.12.2026), Riegenkarten (Verhalten im Browser):
python tests/test_ux_p1n_riegen.py  oder  pytest tests/test_ux_p1n_riegen.py

Dialog „Prüfungsleistung anlegen/bearbeiten“ im Lehrgang und im Katalog:
- unverändert: Esc, „Abbrechen“ und Zurück schließen sofort (wie bisher); ebenso, wenn ein Feld auf den alten Wert
  zurückgetippt wurde;
- geändert (Bezeichnung, Zeitansatz, Beschreibung, Entwurf der Kriterien): Esc – auch aus der Beschreibung –,
  „Abbrechen“ und Zurück fragen „Änderungen verwerfen?“; vorausgewählt ist „Weiter bearbeiten“. Das behält alles und
  setzt den Fokus wieder dorthin, wo er vor der Frage stand; „Verwerfen“ schließt, ohne dass etwas zum Server geht.
- Esc auf der Rückfrage heißt „Weiter bearbeiten“, und Esc in Folge fragt jedes Mal wieder: Eine Rückfrage, die ohne
  Klick oder Tippen davor aufgeht, legt der Browser mit dem Dialog darunter zusammen – ein Esc darauf schloss sonst
  beide (nach dem dritten Esc in Folge).
- Fold aufgeklappt (717 × 512): Liegt die Beschreibung hinter der klebenden Knopfzeile, trifft ein Tipp auf „Abbrechen“
  den Knopf (vorher den Text darunter – z-index 20 aus Toast UI).

Nachbesserung (P1N, 11.12.2026):
- Die Rückfrage nennt die Folge: neu „… noch nicht angelegt – deine Eingaben gehen verloren.“, beim Bearbeiten „Deine
  Änderungen … gehen verloren. Bereits gespeicherte Kriterien bleiben.“ (V01).
- Esc in einem umbenannten Kriterium einer bestehenden Leistung nimmt erst die Umbenennung zurück, nichts geht zum Server;
  das nächste Esc schließt (V02 – vorher speicherte das Verlassen des Felds beim Schließen, Esc wirkte wie „Speichern“).
- Unverändert in die Beschreibung, Esc: schließt ohne Rückfrage (Nachtrag 26.10.2026); nur der Zeitansatz geändert:
  Esc fragt (A02).
- Während „Speichern“ läuft, fragen Esc, „Abbrechen“ und Zurück nicht und schließen nicht; danach schließt der Dialog
  allein, der Verlauf ist ruhig (A01 – vorher versprach „Verwerfen“ etwas, das das Speichern nicht mehr zurücknahm).

Chromium über tests/einfuehrung_browser.Umgebung (Konto „leitung“ im Lehrgang, „redakteur“ mit eigenem Katalog). Ohne
Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen

API = "/api/pruefungen"
DLG = "document.querySelector('dialog#dlg[open]')"
FRAGE = "document.querySelector('dialog[open]:not(#dlg) #c-no')"
PM = "document.querySelector('dialog#dlg[open] .toastui-editor-ww-container .ProseMirror')"
IM_TEXT = "document.activeElement && document.activeElement.classList.contains('ProseMirror')"
FOLGE_NEU = "Die Prüfungsleistung ist noch nicht angelegt – deine Eingaben gehen verloren."
FOLGE_BEARBEITEN = "Deine Änderungen an dieser Prüfungsleistung gehen verloren. Bereits gespeicherte Kriterien bleiben."


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def anlegen(u):
    """Ein Lehrgang mit einer Leistung (Leitung) und ein Katalog mit einer Leistung (Redakteur) – je mit Beschreibung."""
    c = u._anmelden(mail("leitung"), PASSWORT)
    r = u.adm.post(f"{API}/lehrgaenge", json={"titel": "Platzhalter Lehrgang P1N", "status": "laufend", "ausbilder": [
        {"user_id": u.ids["leitung"], "funktion": "Platzhalter", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    r = c.post(f"{API}/lehrgaenge/{lid}/leistungen", json={"bezeichnung": "Platzhalter Leistung", "zeitansatz_sekunden": 180,
                                                          "beschreibung_md": "Platzhalter Ablauf",
                                                          "kriterien": ["Platzhalter Kriterium"]})
    assert r.status_code == 201, r.get_json()
    pl = r.json["leistung"]["id"]
    red = u._anmelden(mail("redakteur"), PASSWORT)
    r = red.post(f"{API}/kataloge", json={"titel": "Platzhalter Katalog P1N"})
    assert r.status_code == 201, r.get_json()
    kid = r.json["katalog"]["id"]
    r = red.post(f"{API}/kataloge/{kid}/leistungen", json={"bezeichnung": "Platzhalter Katalogleistung",
                                                          "beschreibung_md": "Platzhalter Katalogablauf",
                                                          "kriterien": ["Platzhalter Katalogkriterium"]})
    assert r.status_code == 201, r.get_json()
    return lid, pl, kid, r.json["leistung"]["id"]


class Dialog:
    """Der Leistungsdialog auf einer Seite: art „pl“ (Lehrgang) oder „kl“ (Katalog)."""

    def __init__(self, u, s, art, pfad, lid):
        self.u, self.s, self.art, self.pfad, self.lid = u, s, art, pfad, lid
        self.neu = False

    def feld(self, name):
        return f"dialog#dlg[open] #{self.art}-{name}"

    def oeffnen(self, neu=False):
        s = self.s
        if not s.js(f"!!document.querySelector('[data-act={self.art}-neu]')"):
            s.oeffnen(self.pfad, warten=0.5)
            assert da(s, f"document.querySelector('[data-act={self.art}-neu]')", 15), self.pfad
            s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")
        assert s.verlauf_ruhig(), "Verlauf nicht ruhig"
        self.neu = neu
        sel = f"[data-act={self.art}-neu]" if neu else f"[data-act={self.art}-edit][data-lid='{self.lid}']"
        # Bearbeiten steht im Zeilenmenü „Mehr“ oder als Knopf – direkt auslösen, der Klickweg ist nicht Thema.
        assert s.js(f"(() => {{ const b = document.querySelector({json.dumps(sel)}); if (!b) return false; b.click(); return true; }})()"), sel
        assert da(s, f"{DLG} && {PM}", 20), "Dialog mit Editor"
        s.b.warten(0.3)
        return s.js("Date.now()")

    def frage(self, wo):
        """Die Rückfrage steht: Titel und vorausgewähltes „Weiter bearbeiten“, der Leistungsdialog bleibt darunter offen."""
        s = self.s
        assert da(s, FRAGE, 5), (wo, "keine Rückfrage", s.js("document.activeElement.outerHTML.slice(0, 100)"))
        titel = s.js("document.querySelector('dialog[open]:not(#dlg) h2').textContent")
        knoepfe = s.js("[...document.querySelectorAll('dialog[open]:not(#dlg) .dlg-actions button')].map((b) => b.textContent)")
        assert titel == "Änderungen verwerfen?" and knoepfe == ["Weiter bearbeiten", "Verwerfen"], (wo, titel, knoepfe)
        # Die Folge steht darunter (V01).
        folge = s.js("[...document.querySelectorAll('dialog[open]:not(#dlg) .dlg-body > p')].map((p) => p.textContent).join(' ')")
        assert folge == (FOLGE_NEU if self.neu else FOLGE_BEARBEITEN), (wo, folge)
        assert s.js("document.activeElement && document.activeElement.id === 'c-no'"), (wo, "Fokus nicht auf „Weiter bearbeiten“")
        assert s.js(f"!!{DLG}"), (wo, "Leistungsdialog zu")

    def zu(self, wo):
        assert da(self.s, "!document.querySelector('dialog[open]')", 5), (wo, "Dialog bleibt offen")
        assert self.s.verlauf_ruhig(), wo

    def schreiben(self, seit):
        """Schreibende Anfragen an die Riegenkarten seit dem Öffnen."""
        return [x[:2] for x in self.u.protokoll[seit:] if x[1].startswith(API) and x[0] != "GET"]


def weiter_per_enter(s):
    for art in ("keyDown", "keyUp"):
        s.b.rufen("Input.dispatchKeyEvent", type=art, key="Enter", code="Enter", windowsVirtualKeyCode=13,
                  **({"text": "\r"} if art == "keyDown" else {}))


def ersetzen(s, sel, text):
    """Den Inhalt eines Felds wie getippt ersetzen: alles markieren, dann einfügen."""
    assert s.js(f"(() => {{ const f = document.querySelector({json.dumps(sel)}); f.focus(); f.select(); return true; }})()"), sel
    s.b.rufen("Input.insertText", text=text)


def ablauf_tastatur(u, d, alt_bez, alt_text):
    """Mit Maus und Tastatur (1280 × 900): alle Wege der Rückfrage."""
    s = d.s
    wo = f"{d.art} 1280"
    # 1. Unverändert: Esc schließt sofort – auch aus der Beschreibung (Nachtrag 26.10.2026: ProseMirror verschluckt Esc,
    #    der Editor reicht es als „cancel“ an den Dialog weiter).
    d.oeffnen()
    s.taste()
    d.zu(f"{wo} unverändert Esc")
    d.oeffnen()
    assert s.klick(f"dialog#dlg[open] #{d.art}-editor .ProseMirror") is None, wo
    assert da(s, IM_TEXT, 5), (wo, "Fokus nicht im Text", s.js("document.activeElement.outerHTML.slice(0, 100)"))
    s.taste()
    d.zu(f"{wo} unverändert Esc aus der Beschreibung")
    assert not s.js(FRAGE), wo
    # Nur der Zeitansatz geändert: Esc fragt; „Verwerfen“ schreibt nichts.
    n = len(u.protokoll)
    d.oeffnen()
    ersetzen(s, d.feld("zeit"), "09:09")
    s.taste()
    d.frage(f"{wo} nur Zeitansatz")
    assert s.klick("dialog[open]:not(#dlg) #c-ok") is None, wo
    d.zu(f"{wo} nur Zeitansatz verworfen")
    assert not d.schreiben(n), (wo, d.schreiben(n))
    # Kriterium einer bestehenden Leistung umbenannt (V02): Esc im Feld nimmt die Umbenennung zurück – keine Rückfrage, der
    # Dialog bleibt; das nächste Esc schließt, und nichts geht zum Server.
    n = len(u.protokoll)
    d.oeffnen()
    krit = "dialog#dlg[open] [data-krit-bez]"
    alt_krit = s.js(f"document.querySelector({json.dumps(krit)}).value")
    assert alt_krit, wo
    ersetzen(s, krit, alt_krit + " umbenannt")
    s.taste()
    s.b.warten(0.3)
    assert not s.js(FRAGE) and s.js(f"!!{DLG}"), (wo, "Esc im Kriterium")
    assert s.js(f"document.querySelector({json.dumps(krit)}).value") == alt_krit, wo
    assert s.js(f"document.activeElement === document.querySelector({json.dumps(krit)})"), wo
    s.taste()
    d.zu(f"{wo} Kriterium zurückgenommen, Esc")
    s.b.warten(0.3)
    assert not d.schreiben(n), (wo, d.schreiben(n))
    # 2. Bezeichnung geändert: Esc fragt; „Weiter bearbeiten“ (Enter, vorausgewählt) behält alles, Fokus zurück aufs Feld.
    n = len(u.protokoll)
    d.oeffnen()
    ersetzen(s, d.feld("bez"), alt_bez + " geändert")
    s.taste()
    d.frage(f"{wo} Bezeichnung")
    weiter_per_enter(s)
    assert da(s, f"!{FRAGE} && {DLG}", 5), wo
    assert s.js(f"document.querySelector({json.dumps(d.feld('bez'))}).value") == alt_bez + " geändert", wo
    assert s.js(f"document.activeElement === document.querySelector({json.dumps(d.feld('bez'))})"), \
        (wo, "Fokus nach „Weiter bearbeiten“", s.js("document.activeElement.outerHTML.slice(0, 100)"))
    # Esc auf der Rückfrage heißt „Weiter bearbeiten“; Esc in Folge ohne Klick oder Tippen dazwischen fragt jedes Mal wieder
    # (eine Rückfrage, die ohne Bedienung davor aufgeht, legt der Browser mit dem Dialog darunter zusammen).
    for i in range(4):
        s.taste()
        d.frage(f"{wo} Esc in Folge {i}")
        s.taste()
        assert da(s, f"!{FRAGE} && {DLG}", 5), (wo, "Esc auf der Rückfrage", i)
        s.b.warten(0.2)
    assert s.js(f"document.querySelector({json.dumps(d.feld('bez'))}).value") == alt_bez + " geändert", wo
    s.taste()
    d.frage(f"{wo} Esc nach der Folge")
    # „Verwerfen“ schließt; nichts geht zum Server.
    assert s.klick("dialog[open]:not(#dlg) #c-ok") is None, wo
    d.zu(f"{wo} Verwerfen")
    assert not d.schreiben(n), (wo, d.schreiben(n))
    # 3. Zurückgetippt: wieder unverändert – Esc schließt sofort.
    d.oeffnen()
    ersetzen(s, d.feld("bez"), alt_bez + " x")
    ersetzen(s, d.feld("bez"), alt_bez)
    s.taste()
    d.zu(f"{wo} zurückgetippt")
    # 4. Beschreibung geändert, Esc im Editor: Rückfrage; danach steht der Fokus wieder im Text, und es lässt sich weiterschreiben.
    n = len(u.protokoll)
    d.oeffnen()
    s.js(f"{PM}.focus(); true")
    s.b.rufen("Input.insertText", text=" ergänzt")
    assert da(s, f"{PM}.textContent.includes('ergänzt')", 5), wo
    s.taste()
    d.frage(f"{wo} Beschreibung")
    weiter_per_enter(s)
    assert da(s, f"!{FRAGE} && ({IM_TEXT})", 5), (wo, "Fokus zurück im Text", s.js("document.activeElement.outerHTML.slice(0, 100)"))
    s.b.rufen("Input.insertText", text=" weiter")
    assert da(s, f"{PM}.textContent.includes('ergänzt weiter')", 5), (wo, s.js(f"{PM}.textContent"))
    assert alt_text in s.js(f"{PM}.textContent"), wo
    # „Abbrechen“ fragt ebenso; danach Fokus wieder auf „Abbrechen“. Dann verwerfen – nichts gespeichert.
    assert s.klick(d.feld("abbrechen")) is None, wo
    d.frage(f"{wo} Abbrechen")
    assert s.klick("dialog[open]:not(#dlg) #c-no") is None, wo
    assert da(s, f"!{FRAGE} && document.activeElement === document.querySelector({json.dumps(d.feld('abbrechen'))})", 5), \
        (wo, "Fokus nach „Weiter bearbeiten“", s.js("document.activeElement.outerHTML.slice(0, 100)"))
    assert s.klick(d.feld("abbrechen")) is None, wo
    d.frage(f"{wo} Abbrechen 2")
    assert s.klick("dialog[open]:not(#dlg) #c-ok") is None, wo
    d.zu(f"{wo} Abbrechen verworfen")
    assert not d.schreiben(n), (wo, d.schreiben(n))
    # 5. Unverändert: „Abbrechen“ schließt sofort.
    d.oeffnen()
    assert s.klick(d.feld("abbrechen")) is None, wo
    d.zu(f"{wo} unverändert Abbrechen")
    # 6. Neu: nur ein Kriterium im Entwurf – Esc aus dem Feld „Neues Kriterium“ fragt; „Verwerfen“ legt nichts an.
    n = len(u.protokoll)
    d.oeffnen(neu=True)
    assert s.tippen("dialog#dlg[open] #krit-neu-text", "Platzhalter Kriterium neu") is None, wo
    s.taste()
    d.frage(f"{wo} neu, Feld „Neues Kriterium“")
    weiter_per_enter(s)
    assert da(s, f"!{FRAGE} && document.activeElement && document.activeElement.id === 'krit-neu-text'", 5), wo
    assert s.klick("dialog#dlg[open] #krit-neu-go") is None, wo
    assert da(s, "document.querySelectorAll('dialog#dlg[open] [data-krit-entwurf]').length === 1", 5), wo
    s.taste()
    d.frage(f"{wo} neu, Kriterium im Entwurf")
    assert s.klick("dialog[open]:not(#dlg) #c-ok") is None, wo
    d.zu(f"{wo} neu verworfen")
    assert not d.schreiben(n), (wo, d.schreiben(n))
    # 7. Geändert und gespeichert: „Speichern“ schließt ohne Rückfrage (die Rückfrage gilt nur dem Verwerfen).
    d.oeffnen()
    ersetzen(s, d.feld("bez"), alt_bez)
    ersetzen(s, d.feld("zeit"), "03:30")
    assert s.klick(d.feld("save")) is None, wo
    d.zu(f"{wo} Speichern")
    assert da(s, f"/3:30/.test(document.querySelector(\".leistung-karte[data-lid='{d.lid}']\").textContent)", 10), \
        (wo, "Karte nach dem Speichern")
    d.oeffnen()
    assert s.js(f"document.querySelector({json.dumps(d.feld('zeit'))}).value") == "03:30", wo
    s.taste()
    d.zu(f"{wo} nach Speichern unverändert")
    # 8. Während „Speichern“ läuft (PUT hier um 1,5 s verzögert), fragen Esc, „Abbrechen“ und Zurück nicht und schließen
    #    nicht; ist das Speichern fertig, schließt der Dialog allein, und der Verlauf ist ruhig (A01).
    n = len(u.protokoll)
    d.oeffnen()
    s.js("""(() => { const f = window.fetch; window.__fetchVorher = f;
      window.fetch = async (pfad, init) => { if (init && init.method === "PUT") await new Promise((r) => setTimeout(r, 1500));
        return f(pfad, init); }; return true; })()""")
    ersetzen(s, d.feld("zeit"), "04:40")
    assert s.klick(d.feld("save")) is None, wo
    assert s.js(f"document.querySelector({json.dumps(d.feld('save'))}).disabled"), (wo, "Speichern läuft nicht")
    s.taste()
    assert s.klick(d.feld("abbrechen")) is None, wo
    s.js("history.back(); true")
    s.b.warten(0.4)
    assert not s.js(FRAGE) and s.js(f"!!{DLG}"), (wo, "während des Speicherns")
    assert s.js("location.pathname") == d.pfad.split("#")[0], wo
    d.zu(f"{wo} nach dem Speichern")
    assert not s.js("document.querySelector('dialog[open]')"), wo
    s.js("window.fetch = window.__fetchVorher; true")
    assert s.js("location.pathname") == d.pfad.split("#")[0], (wo, "Seite verlassen", s.js("location.href"))
    puts = [x for x in d.schreiben(n) if x[0] == "PUT"]
    assert len(puts) == 1, (wo, d.schreiben(n))
    assert da(s, f"/4:40/.test(document.querySelector(\".leistung-karte[data-lid='{d.lid}']\").textContent)", 10), \
        (wo, "Karte nach dem Speichern")
    # Scheitert das Speichern (hier eine Platzhalter-Antwort 500 statt des PUT), fragen die Wege wieder wie sonst.
    n = len(u.protokoll)
    d.oeffnen()
    s.js("""(() => { const f = window.fetch;
      window.fetch = async (pfad, init) => { if (init && init.method === "PUT") { window.fetch = f;
        return new Response(JSON.stringify({ error: "Platzhalter-Fehler" }), { status: 500, headers: { "Content-Type": "application/json" } }); }
        return f(pfad, init); }; return true; })()""")
    ersetzen(s, d.feld("zeit"), "05:50")
    assert s.klick(d.feld("save")) is None, wo
    assert da(s, f"!document.querySelector({json.dumps(d.feld('save'))}).disabled && window.fetch === window.__fetchVorher", 5), wo
    s.taste()
    d.frage(f"{wo} nach Fehler beim Speichern")
    assert s.klick("dialog[open]:not(#dlg) #c-ok") is None, wo
    d.zu(f"{wo} nach Fehler verworfen")
    assert not d.schreiben(n), (wo, d.schreiben(n))


def knopfzeile_ueber_text(u, d):
    """Fold aufgeklappt (717 × 512, Touch): Liegt die Beschreibung beim Rollen hinter der klebenden Knopfzeile, trifft ein
    Tipp auf „Abbrechen“ den Knopf, nicht den Text (Toast UI gab dem Text z-index 20, der Knopfzeile blieb 2)."""
    s = d.s
    wo = f"{d.art} 717×512 Touch"
    d.oeffnen()
    ersetzen(s, d.feld("bez"), "Platzhalter verdeckt")
    s.js("document.activeElement.blur(); true")
    assert s.js(f"""(() => {{ const body = document.querySelector('#dlg-body'), a = body.querySelector('.dlg-actions');
      const pm = {PM}, ar = a.getBoundingClientRect(), pr = pm.getBoundingClientRect();
      body.scrollTop += (pr.top + pr.height / 2) - (ar.top + ar.height / 2);
      const p = pm.getBoundingClientRect(), b = a.getBoundingClientRect(); return p.top < b.bottom && p.bottom > b.top; }})()"""), \
        (wo, "Text liegt nicht hinter der Knopfzeile")
    assert s.klick(d.feld("abbrechen")) is None, (wo, s.punkt(d.feld("abbrechen")))
    d.frage(f"{wo} Abbrechen")
    assert s.klick("dialog[open]:not(#dlg) #c-ok") is None, wo
    d.zu(f"{wo} verworfen")


def ablauf_touch(u, d, alt_bez):
    """Am Finger (360 × 740): „Abbrechen“ und Zurück fragen bei Änderungen, ohne Änderungen schließen sie."""
    s = d.s
    wo = f"{d.art} 360 Touch"
    n = len(u.protokoll)
    d.oeffnen()
    assert s.klick(d.feld("abbrechen")) is None, wo
    d.zu(f"{wo} unverändert Abbrechen")
    d.oeffnen()
    s.js("history.back(); true")
    d.zu(f"{wo} unverändert Zurück")
    d.oeffnen()
    ersetzen(s, d.feld("bez"), alt_bez + " Finger")
    s.js("document.activeElement.blur(); true")
    s.js("history.back(); true")
    d.frage(f"{wo} Zurück")
    assert s.klick("dialog[open]:not(#dlg) #c-no") is None, wo
    assert da(s, f"!{FRAGE} && {DLG}", 5), wo
    assert s.js(f"document.querySelector({json.dumps(d.feld('bez'))}).value") == alt_bez + " Finger", wo
    # Der Dialog hat seinen Verlaufseintrag wieder: ein weiteres Zurück fragt erneut.
    assert s.warte("((history.state && history.state.stroemisOverlay) || 0) >= 1", 5), (wo, s.js("JSON.stringify(history.state)"))
    s.b.warten(0.3)
    s.js("history.back(); true")
    d.frage(f"{wo} Zurück 2")
    assert s.klick("dialog[open]:not(#dlg) #c-ok") is None, wo
    d.zu(f"{wo} Zurück verworfen")
    assert not d.schreiben(n), (wo, d.schreiben(n))
    assert s.js("location.pathname") == d.pfad.split("#")[0], (wo, "Seite verlassen", s.js("location.href"))


def test_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        lid, pl, kid, kl = anlegen(u)
        faelle = (("leitung", "pl", f"/riegenkarten/{lid}#leistungen", pl, "Platzhalter Leistung", "Platzhalter Ablauf"),
                  ("redakteur", "kl", f"/riegenkarten/kataloge/{kid}", kl, "Platzhalter Katalogleistung", "Platzhalter Katalogablauf"))
        for rolle, art, pfad, lid_l, bez, text in faelle:
            s = u.seite(rolle, 1280, 900, False, angebot=False)
            try:
                ablauf_tastatur(u, Dialog(u, s, art, pfad, lid_l), bez, text)
                s.sammeln()
                assert not s.fehler, (art, s.fehler)
            finally:
                s.schliessen()
            s = u.seite(rolle, 360, 740, True, angebot=False)
            try:
                ablauf_touch(u, Dialog(u, s, art, pfad, lid_l), bez)
                s.sammeln()
                assert not s.fehler, (art, s.fehler)
            finally:
                s.schliessen()
            s = u.seite(rolle, 717, 512, True, angebot=False)
            try:
                knopfzeile_ueber_text(u, Dialog(u, s, art, pfad, lid_l))
                s.sammeln()
                assert not s.fehler, (art, s.fehler)
            finally:
                s.schliessen()
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
