"""Feldfehler, Platzhalter, Schubladen und Leerzustände im Browser (UI/UX-Audit 11.12.2026, Abschnitt GV: MK-05 mit
OK-04, DS-10; LS-G01 mit TX-24, TX-25, OK-06, MP-09; WI-07 mit AP-18; SN-07 mit V-04).
python tests/test_ux_gv_felder_browser.py  oder  pytest tests/test_ux_gv_felder_browser.py

Geprüft in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium:
  - Feldfehler mit „feld“ (MK-05, OK-04): „Kategorie anlegen“ ohne Namen und „Profil“ mit leerem Namen – das Feld trägt
    aria-invalid, der Satz steht darunter, der Fokus ist im Feld, kein Toast; ebenso „Prüfintervall“ 500 im
    Kategorie-Dialog. Neue Passwörter ungleich: am Feld „wiederholen“. Eine Fehlerklasse „fehler“ gibt es am Feld
    nicht mehr (DS-10).
  - Platzhalter (LS-G01): Auf 280 px zeigen Suchfeld der Startseite, der 404-Seite, Kontensuche der Leitstelle und
    Gliederung im Profil und Titel im Dialog „Album anlegen“ die Kurzform, die ganz ins Feld passt; auf 1280 px den
    vollen Text. Eine Auswahl mit Kurzformen (option data-kurz) zeigt sie, sobald die gewählte nicht mehr passt (MP-09).
  - Schubladen (WI-07, AP-18): Esc schließt den Seitenbaum der Strömipedia (360 px) – der Fokus geht an „☰“ – und die
    Albumleiste der Ankerplätze.
  - Leerzustand (SN-07): „Gerade ist nichts zu erledigen.“ auf der Startseite als .leerzustand.
Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import os
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen

FELD = """((id) => { const f = document.getElementById(id), p = document.getElementById(id + '-fehler');
  return { invalid: f.getAttribute('aria-invalid'), fokus: document.activeElement === f, text: p && !p.hidden ? p.textContent : null,
           klasse: f.classList.contains('fehler'), toast: (document.querySelector('#toast.show') || {}).textContent || null }; })"""
PASST = """((sel) => { const f = document.querySelector(sel), st = getComputedStyle(f), c = document.createElement('canvas').getContext('2d');
  c.font = `${st.fontStyle} ${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
  const platz = f.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight);
  return { text: f.placeholder, passt: c.measureText(f.placeholder).width <= platz + 0.5 }; })"""


def _daten(u):
    r = u.adm.post("/api/admin/users", json={"email": mail("leitstelle"), "password": PASSWORT, "name": "Platzhalter Leitstelle",
                                             "rechte": {"verwaltung": 3, "wiki": 1, "karte": 2}})
    assert r.status_code == 201, r.get_json()
    r = u.adm.post("/api/wiki/pages", json={"title": "Platzhalter Schublade", "content": "Platzhalter", "parent_id": None})
    assert r.status_code == 201, r.get_json()
    slug = r.json["page"]["slug"]
    r = u.adm.post("/api/albums", json={"title": "Platzhalter-Album", "category": "seil"})
    assert r.status_code == 201, r.get_json()
    return slug, r.json["album"]["id"]


def _felder(u):
    s = u.seite("matverwaltung", 1280, 800, touch=False, angebot=False)
    try:
        s.oeffnen("/materialablage/katalog", warten=1.0)
        assert s.warte("!!document.querySelector('[data-act=kat-neu]')", 10)
        assert not s.klick("[data-act=kat-neu]")
        assert s.warte("!!document.querySelector('dialog[open] #kd-name')", 5)
        assert not s.klick("#kd-ok")
        assert s.warte("document.getElementById('kd-name').getAttribute('aria-invalid') === 'true'", 5)
        f = s.js(f"{FELD}('kd-name')")
        assert f["fokus"] and f["text"] == "„Name“ fehlt." and not f["toast"] and not f["klasse"], f
        # Prüfintervall außerhalb (Nachbesserung GV-A03): am Feld, nicht als Toast – das Label heißt anders als die Meldung.
        assert not s.tippen("#kd-name", "Platzhalter-Kategorie Zahl")
        s.js("document.getElementById('kd-int').value = '500'")
        assert not s.klick("#kd-ok")
        assert s.warte("document.getElementById('kd-int').getAttribute('aria-invalid') === 'true'", 5)
        f = s.js(f"{FELD}('kd-int')")
        assert f["fokus"] and f["text"] == "„Prüfintervall (Monate)“ muss zwischen 1 und 120 liegen." and not f["toast"], f
        assert s.dialoge_zu()
        s.oeffnen("/profil", warten=1.0)
        s.js("document.getElementById('name').value = ''")
        assert not s.klick("#f-profile button[type=submit]")
        assert s.warte("document.getElementById('name').getAttribute('aria-invalid') === 'true'", 5)
        f = s.js(f"{FELD}('name')")
        assert f["fokus"] and f["text"] == "Der Name darf nicht leer sein." and not f["toast"], f
        s.js("document.getElementById('current').value = 'passwort1'; document.getElementById('password').value = 'Platzhalter1';"
             " document.getElementById('password2').value = 'Platzhalter2'")
        assert not s.klick("#f-password button[type=submit]")
        assert s.warte("document.getElementById('password2').getAttribute('aria-invalid') === 'true'", 5)
        f = s.js(f"{FELD}('password2')")
        assert f["fokus"] and f["text"] == "Die neuen Passwörter stimmen nicht überein.", f
        s.sammeln()
        # Die 400 der geprüften Fehler meldet Chromium im Protokoll – gewollt; sonst kein Fehler.
        fehler = [f for f in s.fehler if "status of 400" not in f]
        assert not fehler, fehler
    finally:
        s.schliessen()


def _platzhalter(u):
    for breite, kurz in ((280, True), (1280, False)):
        s = u.seite("leitstelle", breite, 740, touch=breite < 400, angebot=False)
        try:
            for pfad, sel, lang in (("/", "input[name=suche]", "Strömipedia durchsuchen …"),
                                    ("/gibt-es-nicht", "input[name=suche]", "Strömipedia durchsuchen …"),
                                    ("/leitstelle", "#u-suche", "Name, E-Mail oder Gliederung"),
                                    ("/profil", "#gliederung", "z. B. OG Musterstadt, LV Bayern")):
                s.oeffnen(pfad, warten=1.0)
                assert s.warte(f"!!document.querySelector('{sel}')", 5), pfad
                s.b.warten(0.3)
                p = s.js(f"{PASST}('{sel}')")
                assert p["passt"], (breite, pfad, p)
                assert (p["text"] != lang) == kurz, (breite, pfad, p)
            # Titel im Dialog „Album anlegen“ (Nachbesserung GV-B02).
            s.oeffnen("/ankerplaetze", warten=1.5)
            assert s.warte("!!document.getElementById('btn-new-album')", 5)
            s.js("document.getElementById('btn-new-album').click()")      # auf 280 px steht er in „Mehr“ der Leiste
            assert s.warte("!!document.querySelector('dialog[open] #al-title')", 5)
            s.b.warten(0.3)
            p = s.js(f"{PASST}('#al-title')")
            assert p["passt"] and (p["text"] != "z. B. Wehr Musterstadt, Brücke B12") == kurz, (breite, p)
            # Schließen genügt – auf 280 px hält die Albumleiste ihren Verlaufseintrag, die nächste Probe lädt neu.
            s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close())")
            s.oeffnen("/leitstelle", warten=1.0)
            # Auswahl mit Kurzformen (MP-09): die gewählte passt nicht – alle Optionen zeigen ihre Kurzform.
            s.js("""(() => { const sel = document.createElement('select'); sel.id = 'probe-wahl'; sel.style.width = '150px';
              sel.innerHTML = '<option>bitte wählen</option><option data-kurz="1–2x" selected>1–2x seit der letzten Prüfung</option>'
                + '<option data-kurz="3–5x">3–5x seit der letzten Prüfung</option>';
              document.querySelector('main').prepend(sel); })()""")
            assert s.warte("document.getElementById('probe-wahl').selectedOptions[0].textContent === '1–2x'", 3), \
                s.js("[...document.getElementById('probe-wahl').options].map((o) => o.textContent)")
            s.js("document.getElementById('probe-wahl').style.width = '600px'")
            assert s.warte("document.getElementById('probe-wahl').selectedOptions[0].textContent === '1–2x seit der letzten Prüfung'", 3)
            s.sammeln()
            fehler = [f for f in s.fehler if not f.endswith("/gibt-es-nicht")]
            assert not fehler, fehler
        finally:
            s.schliessen()


def _schubladen(u, slug, aid):
    s = u.seite("leitstelle", 360, 740, touch=True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{slug}", warten=1.0)
        assert not s.klick("#wiki-menu")
        assert s.warte("document.getElementById('wiki-side').classList.contains('open')", 3)
        s.b.warten(0.4)
        s.taste("Escape", "Escape", 27)
        assert s.warte("!document.getElementById('wiki-side').classList.contains('open')", 3)
        assert s.warte("document.activeElement.id === 'wiki-menu'", 3), s.js("document.activeElement.outerHTML.slice(0, 80)")
        assert s.verlauf_ruhig()
        s.oeffnen(f"/ankerplaetze#album={aid}", warten=1.5)
        assert s.warte("document.getElementById('panel').classList.contains('open')", 10)
        s.b.warten(0.4)
        s.taste("Escape", "Escape", 27)
        assert s.warte("!document.getElementById('panel').classList.contains('open')", 3)
        # SN-07: Ein Konto ohne Aufgaben sieht den Leerzustand.
        s.oeffnen("/", warten=1.0)
        assert s.warte("!!document.querySelector('.start-erledigt')", 10)
        z = s.js("(() => { const e = document.querySelector('.start-erledigt'); return [e.className, e.querySelector('strong').textContent]; })()")
        assert "leerzustand" in z[0] and z[1] == "Gerade ist nichts zu erledigen.", z
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def test_ux_gv_felder_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        slug, aid = _daten(u)
        _felder(u)
        _platzhalter(u)
        _schubladen(u, slug, aid)


if __name__ == "__main__":
    test_ux_gv_felder_browser()
    print("ok")
