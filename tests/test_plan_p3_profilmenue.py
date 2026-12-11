"""Profilmenü in der Kopfleiste (Maßnahmenplan nach Critique und Audit vom 04.12.2026, Phase 3, F9; Entscheidung des
Nutzers „Menü unter Profil“): „<Name> Profil“ klappt ein kleines Menü mit „Profil“ und „Abmelden“ auf.
python tests/test_plan_p3_profilmenue.py  oder  pytest tests/test_plan_p3_profilmenue.py

Statisch: Markup der Kopfleiste (Knopf mit aria-expanded/aria-controls, Liste mit Link und Knopf #logout, aktiver Zustand
auf /profil) auf normalen Seiten, der Startseite im Lesemodus und den Fehlerseiten 403 und 404; keine Kopfleiste auf der Anmeldung;
CSS (Aussehen wie „Mehr“, 44 px am Finger, :hover nur mit Maus, ohne Skript als Punkte der Leiste) und common.js (ein
Aufklapper für „Mehr“ und Profilmenü, Priority+ legt „Profil“ und „Abmelden“ einzeln unter „Mehr“).
Chromium (tests/einfuehrung_browser.Umgebung, ohne Chromium übersprungen): 1280 px Maus und 360 px Touch – öffnen und
schließen mit Klick, Tastatur (Enter, Tab, Esc mit Fokus zurück, Tab hinaus), daneben und Zurück; „Profil“ führt nach
/profil (dort aktiv), „Abmelden“ meldet wirklich ab (danach Anmeldung, /api/me 401); am Telefon stehen beide als eigene
Einträge unter „Mehr“; Tippflächen gemessen (44 px am Finger, mit Maus mindestens 24 px, ein Tipp auf die Mitte trifft);
die Liste bleibt im Bild; keine Konsolenfehler, kein seitliches Rollen. Dazu ein Konto mit allen Modulen, eines ohne
Stufe auf einer Fehlerseite (403) und ohne Skript (beide Punkte in der Leiste). Alle Konten sind Platzhalter."""
import logging
import os
import re
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen  # noqa: E402


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def _nav(html):
    m = re.search(r'<nav class="nav" aria-label="Hauptnavigation">(.*?)</nav>', html, re.S)
    assert m, html[:500]
    return m.group(1)


def _konten(u):
    """Zusätzlich zu den Übungskonten: eines mit allen Modulen und eines ohne Stufe (liest nur die Strömipedia im
    Lesemodus) – nur Platzhalter."""
    for rolle, rechte in (("voll", {"verwaltung": 3, "material": 3, "wiki": 3, "karte": 3, "pruefungen": 3}),
                          ("leer", {"material": 0, "wiki": 0, "karte": 0, "pruefungen": 0})):
        r = u.adm.post("/api/admin/users", json={"email": mail(rolle), "password": PASSWORT, "name": f"Platzhalter {rolle}",
                                                 "rechte": rechte})
        assert r.status_code == 201, (rolle, r.get_json())


# --- statisch ---------------------------------------------------------------------------------------------------------

def test_quelltext():
    css = lies("app/static/css/app.css")
    # Aussehen wie „Mehr“: Knopf mit Winkel, weiße Liste unter der Bauchbinde, aktiver Punkt mit gelber Linie.
    assert ".nav-mehr, .nav-profil { display: flex; flex: none; }" in css
    assert ".nav .nav-profil-knopf.active { border-bottom-color: var(--gelb); }" in css
    assert ".nav-mehr-liste, .nav-profil-liste { position: absolute; top: 100%;" in css
    assert ("@media (pointer: coarse) { .nav :is(.nav-mehr-liste, .nav-profil-liste) :is(a, button) { min-height: 44px; } }"
            in css)
    assert ("@media (hover: hover) and (pointer: fine) { .nav :is(.nav-mehr-liste, .nav-profil-liste) :is(a, button):hover {"
            in css)
    # Ohne Skript: beide Einträge als Punkte der Leiste, kein Knopf; :hover auch dort nur mit Maus.
    ohne = css[css.index("@media (scripting: none) {"):]
    ohne = ohne[:ohne.index("\n}\n") + 2]
    assert ".nav-profil, .nav-profil-liste[hidden] { display: contents; }" in ohne
    assert ".nav .nav-profil-knopf { display: none; }" in ohne
    assert "@media (hover: hover) and (pointer: fine) {\n    .nav .nav-profil-liste :is(a, button):hover" in ohne
    assert "#" not in re.sub(r"/\*.*?\*/", "", ohne, flags=re.S), "Hex-Farben – Farben über Tokens"
    js = lies("app/static/js/common.js")
    kopf = js[js.index("  (function kopfleiste() {"):js.index("  /* Sichtbarer Ausschnitt")]
    assert "const mehrZu = aufklapper(mehr, knopf, liste, null);" in kopf
    assert "const profilZu = profil ? aufklapper(profil, profilKnopf, profilListe, () => {" in kopf
    # Priority+: „Profil“ und „Abmelden“ als eigene Einträge unter „Mehr“, zurück ins Profilmenü bei jeder Neuordnung.
    assert "if (p === profil) { liste.prepend(...profilEintraege); profil.hidden = true; }" in kopf
    assert "profilEintraege.forEach((e) => profilListe.appendChild(e)); profil.hidden = false;" in kopf
    # Esc schließt, gibt den Fokus zurück und ist verbraucht (eine Übung fragt dann nicht nach dem Unterbrechen).
    assert "zu();\n        e.preventDefault();\n        if (huelle.contains(document.activeElement)) k.focus();" in kopf
    # Abmelden: weiter nur Knopf oder Link mit dieser id in der Hauptnavigation (zweiter Riegel gegen id="logout" im Inhalt).
    assert 'e.target.closest("button#logout, a#logout");' in js and 'if (!knopf || !knopf.closest("header nav")) return;' in js


def test_vorlagen():
    logging.disable(logging.INFO)
    with Umgebung() as u:
        _konten(u)
        mitglied = u._anmelden(mail("mitglied"), PASSWORT)
        profil = _nav(mitglied.get("/profil").get_data(as_text=True))
        knopf = re.search(r'<button type="button" class="nav-profil-knopf([^"]*)" id="nav-profil-knopf" aria-expanded="false" '
                          r'aria-controls="nav-profil-liste"><span class="user">([^<]*)</span>Profil</button>', profil)
        assert knopf and knopf.group(1) == " active" and knopf.group(2) == "Übungskonto mitglied ", profil
        assert '<div class="nav-profil-liste" id="nav-profil-liste" hidden>' in profil
        assert '<a href="/profil" class="active" aria-current="page">Profil</a>' in profil
        assert '<button type="button" id="logout">Abmelden</button>' in profil
        # Reihenfolge: Module, Profilknopf, Liste (Profil, Abmelden), dann „Mehr“.
        stellen = [profil.index(x) for x in ('href="/materialablage"', 'id="nav-profil-knopf"', 'href="/profil"',
                                             'id="logout"', 'class="nav-mehr"')]
        assert stellen == sorted(stellen), stellen
        assert profil.count('id="logout"') == 1 and profil.count("Abmelden") == 1
        wiki = _nav(mitglied.get("/stroemipedia").get_data(as_text=True))
        assert 'class="nav-profil-knopf" id="nav-profil-knopf"' in wiki and '<a href="/profil" class="">Profil</a>' in wiki
        # Fehlerseiten: 403 (Modul ohne Recht – ein Konto ohne Stufe liest die Strömipedia im Lesemodus, die Hinweisseite
        # „noch kein Bereich“ gibt es für aktive Konten deshalb kaum) und 404 – das Menü ist da, Abmelden erreichbar.
        leer = u._anmelden(mail("leer"), PASSWORT)
        assert 'id="nav-profil-knopf"' in _nav(leer.get("/").get_data(as_text=True))
        r = leer.get("/riegenkarten")
        assert r.status_code == 403
        nav = _nav(r.get_data(as_text=True))
        assert 'id="nav-profil-knopf"' in nav and 'id="logout"' in nav and 'href="/profil"' in nav
        r = mitglied.get("/gibt-es-nicht")
        assert r.status_code == 404 and 'id="nav-profil-knopf"' in _nav(r.get_data(as_text=True))
        # Ohne Anmeldung keine Kopfleiste mit Menü.
        with u.app.test_client() as gast:
            assert "nav-profil" not in gast.get("/login").get_data(as_text=True)


# --- Chromium ---------------------------------------------------------------------------------------------------------

ZUSTAND = """(() => {
  const sichtbar = (e) => Boolean(e && e.getClientRects().length);
  const profil = document.querySelector('.nav-profil'), knopf = document.getElementById('nav-profil-knopf');
  const liste = document.getElementById('nav-profil-liste'), mehr = document.querySelector('.nav-mehr');
  return { profilInLeiste: sichtbar(knopf), offen: !liste.hidden && sichtbar(liste), expanded: knopf.getAttribute('aria-expanded'),
    mehr: sichtbar(mehr), mehrListe: [...document.getElementById('nav-mehr-liste').children].map((e) => e.textContent.trim()),
    profilListe: [...liste.children].map((e) => e.textContent.trim()), logout: sichtbar(document.getElementById('logout')),
    logoutAnzahl: document.querySelectorAll('#logout').length, aktiv: knopf.classList.contains('active'),
    fokus: document.activeElement ? (document.activeElement.id || document.activeElement.textContent.trim()) : '',
    rollt: document.documentElement.scrollWidth > innerWidth, pfad: location.pathname, profilHidden: profil.hidden };
})()"""

LISTE = """((sel) => {
  const l = document.querySelector(sel), r = l.getBoundingClientRect(), kopf = document.querySelector('header.bauchbinde').getBoundingClientRect();
  return { links: r.left, rechts: r.right, oben: r.top, kopfUnten: kopf.bottom, breite: innerWidth,
    eintraege: [...l.children].filter((e) => !e.matches('hr')).map((e) => {   // ohne Trenner vor „Profil“ (UI/UX-Audit SN-13)
      const q = e.getBoundingClientRect(), t = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2);
      return { text: e.textContent.trim(), hoehe: Math.round(q.height), trifft: Boolean(t && (t === e || e.contains(t))),
               menue: e.hasAttribute('aria-expanded') };
    }) };
})"""


def _zustand(s):
    return s.js(ZUSTAND)


def _daneben(s):
    """Ein Klick bzw. Tipp mitten in die Seite unter der Kopfleiste (nicht auf ein Bedienelement der Kopfleiste)."""
    x, y = 20, s.hoehe - 40
    if s.touch:
        s.b.rufen("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
        s.b.rufen("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
    else:
        for art in ("mouseMoved", "mousePressed", "mouseReleased"):
            s.b.rufen("Input.dispatchMouseEvent", type=art, x=x, y=y, button="left", clickCount=1)


def _taste(s, taste, code, nummer, text=None, umschalt=False):
    for art in ("keyDown", "keyUp"):
        p = {"type": art, "key": taste, "code": code, "windowsVirtualKeyCode": nummer, "modifiers": 8 if umschalt else 0}
        if text and art == "keyDown":
            p["text"] = text
        s.b.rufen("Input.dispatchKeyEvent", **p)
    s.b.warten(0.1)


def _liste_pruefen(s, sel, wo, mindest):
    li = s.js(LISTE + f"({sel!r})")
    assert li["links"] >= 0 and li["rechts"] <= li["breite"], (wo, "Liste außerhalb", li)
    assert abs(li["oben"] - li["kopfUnten"]) <= 1, (wo, "Liste nicht unter der Kopfleiste", li)
    for e in li["eintraege"]:
        assert e["hoehe"] >= mindest and e["trifft"] and not e["menue"], (wo, e)
    return li


def _fehlerfrei(s, wo):
    s.sammeln()
    assert not s.fehler, (wo, s.fehler)
    assert not _zustand(s)["rollt"], f"{wo}: seitliches Rollen"


def _abmelden(s, wo):
    z = _zustand(s)
    assert s.klick("#nav-profil-knopf" if z["profilInLeiste"] else "#nav-mehr-knopf") is None, wo
    assert s.warte("Boolean(document.getElementById('logout').getClientRects().length)", 3), wo
    assert s.klick("#logout") is None, wo
    assert s.warte("location.pathname === '/login' && document.readyState === 'complete'", 10), (wo, s.js("location.href"))
    assert s.js("fetch('/api/me').then((r) => r.status)") == 401, wo


def _maus(u):
    wo = "1280 px Maus"
    s = u.seite("mitglied", 1280, 900, touch=False)
    try:
        s.oeffnen("/stroemipedia", warten=1.0)
        z = _zustand(s)
        assert z["profilInLeiste"] and not z["mehr"] and not z["offen"] and not z["logout"], (wo, z)
        assert z["expanded"] == "false" and not z["aktiv"] and z["profilListe"] == ["Profil", "Abmelden"], (wo, z)
        hoehe = s.js("Math.round(document.getElementById('nav-profil-knopf').getBoundingClientRect().height)")
        assert hoehe >= 24, (wo, hoehe)
        # Klick öffnet, noch ein Klick schließt; die Liste steht rechtsbündig unter dem Knopf.
        assert s.klick("#nav-profil-knopf") is None
        z = _zustand(s)
        assert z["offen"] and z["expanded"] == "true" and z["logout"], (wo, z)
        li = _liste_pruefen(s, "#nav-profil-liste", wo, 24)
        rechts = s.js("document.getElementById('nav-profil-knopf').getBoundingClientRect().right")
        assert abs(li["rechts"] - rechts) <= 1, (wo, li, rechts)
        assert s.klick("#nav-profil-knopf") is None
        assert not _zustand(s)["offen"], wo
        # Klick daneben schließt.
        assert s.klick("#nav-profil-knopf") is None and _zustand(s)["offen"], wo
        _daneben(s)
        assert s.warte("document.getElementById('nav-profil-liste').hidden", 2), wo
        # Tastatur: Enter öffnet, Tab läuft durch Profil und Abmelden, Esc schließt und gibt den Fokus zurück.
        s.js("document.getElementById('nav-profil-knopf').focus()")
        _taste(s, "Enter", "Enter", 13, "\r")
        z = _zustand(s)
        assert z["offen"] and z["fokus"] == "nav-profil-knopf", (wo, z)
        _taste(s, "Tab", "Tab", 9)
        assert _zustand(s)["fokus"] == "Profil", wo
        _taste(s, "Tab", "Tab", 9)
        assert _zustand(s)["fokus"] == "logout", wo
        _taste(s, "Escape", "Escape", 27)
        z = _zustand(s)
        assert not z["offen"] and z["fokus"] == "nav-profil-knopf" and z["expanded"] == "false", (wo, z)
        # Tab hinaus schließt (Umschalt+Tab vom ersten Eintrag zurück auf den Knopf lässt es offen).
        _taste(s, "Enter", "Enter", 13, "\r")
        _taste(s, "Tab", "Tab", 9)
        _taste(s, "Tab", "Tab", 9, umschalt=True)
        z = _zustand(s)
        assert z["offen"] and z["fokus"] == "nav-profil-knopf", (wo, z)
        for _ in range(3):
            _taste(s, "Tab", "Tab", 9)
        z = _zustand(s)
        assert not z["offen"] and z["fokus"] not in ("Profil", "logout", "nav-profil-knopf"), (wo, z)
        # Zurück schließt das Menü und bleibt auf der Seite.
        assert s.klick("#nav-profil-knopf") is None and _zustand(s)["offen"], wo
        s.js("history.back()")
        assert s.warte("document.getElementById('nav-profil-liste').hidden", 3), wo
        assert _zustand(s)["pfad"] == "/stroemipedia", wo
        _fehlerfrei(s, wo)
        # „Profil“ führt nach /profil; dort ist der Knopf aktiv (gelbe Linie) und „Profil“ in der Liste markiert.
        assert s.klick("#nav-profil-knopf") is None
        assert s.klick("#nav-profil-liste a[href='/profil']") is None, wo
        assert s.warte("location.pathname === '/profil' && document.readyState === 'complete'", 10), wo
        s.b.warten(0.5)
        z = _zustand(s)
        assert z["aktiv"] and z["profilInLeiste"] and not z["offen"], (wo, z)
        farbe = s.js("(() => { const p = document.createElement('i'); p.style.color = 'var(--gelb)'; document.body.append(p);"
                     " const c = getComputedStyle(p).color; p.remove(); return [c,"
                     " getComputedStyle(document.getElementById('nav-profil-knopf')).borderBottomColor]; })()")
        assert farbe[0] == farbe[1], (wo, farbe)
        assert s.klick("#nav-profil-knopf") is None
        assert s.js("document.querySelector('#nav-profil-liste a.active').textContent") == "Profil", wo
        _taste(s, "Escape", "Escape", 27)
        _fehlerfrei(s, wo)
        _abmelden(s, wo)
    finally:
        s.schliessen()


def _finger(u):
    wo = "360 px Touch"
    s = u.seite("mitglied", 360, 740, touch=True)
    try:
        s.oeffnen("/stroemipedia", warten=1.0)
        z = _zustand(s)
        # Am Telefon: „Profil“ und „Abmelden“ als eigene Einträge unter „Mehr“ (am Ende, in dieser Folge), kein Menü im Menü.
        assert not z["profilInLeiste"] and z["profilHidden"] and z["mehr"], (wo, z)
        assert z["mehrListe"][-2:] == ["Profil", "Abmelden"] and z["profilListe"] == [] and z["logoutAnzahl"] == 1, (wo, z)
        assert s.klick("#nav-mehr-knopf") is None
        _liste_pruefen(s, "#nav-mehr-liste", wo, 44)
        _daneben(s)
        assert s.warte("document.getElementById('nav-mehr-liste').hidden", 2), wo
        assert s.klick("#nav-mehr-knopf") is None
        assert s.klick("#nav-mehr-liste a[href='/profil']") is None, wo
        assert s.warte("location.pathname === '/profil' && document.readyState === 'complete'", 10), wo
        s.b.warten(0.5)
        # Auf /profil bleibt der aktive Punkt stehen – als Profilmenü in der Leiste, „Mehr“ daneben.
        z = _zustand(s)
        assert z["profilInLeiste"] and z["aktiv"] and z["mehr"] and "Abmelden" not in z["mehrListe"], (wo, z)
        hoehe = s.js("Math.round(document.getElementById('nav-profil-knopf').getBoundingClientRect().height)")
        assert hoehe >= 44, (wo, hoehe)
        assert s.klick("#nav-profil-knopf") is None
        assert _zustand(s)["offen"], wo
        _liste_pruefen(s, "#nav-profil-liste", wo, 44)
        # Ein Tipp auf „Mehr“ schließt das Profilmenü und öffnet „Mehr“ – nie beide offen.
        assert s.klick("#nav-mehr-knopf") is None
        z = _zustand(s)
        assert not z["offen"] and not s.js("document.getElementById('nav-mehr-liste').hidden"), (wo, z)
        _daneben(s)
        assert s.warte("document.getElementById('nav-mehr-liste').hidden", 2), wo
        assert s.klick("#nav-profil-knopf") is None and _zustand(s)["offen"], wo
        _daneben(s)
        assert s.warte("document.getElementById('nav-profil-liste').hidden", 2), wo
        _fehlerfrei(s, wo)
        _abmelden(s, wo)
    finally:
        s.schliessen()


def _weitere(u):
    # Konto mit allen Modulen (Plattform-Verwaltung): genau ein Abmelden, im Profilmenü oder unter „Mehr“.
    for breite, touch in ((1280, False), (360, True)):
        wo = f"alle Module, {breite} px"
        s = u.seite("voll", breite, 800 if touch else 900, touch=touch)
        try:
            s.oeffnen("/leitstelle", warten=1.0)
            z = _zustand(s)
            assert z["logoutAnzahl"] == 1, (wo, z)
            assert z["profilInLeiste"] != ("Abmelden" in z["mehrListe"]), (wo, z)
            _fehlerfrei(s, wo)
            _abmelden(s, wo)
        finally:
            s.schliessen()
    # Konto ohne Stufe (nur der Lesemodus der Strömipedia) auf einer Fehlerseite (403) – Abmelden über das Menü.
    wo = "ohne Stufe, 403, 360 px"
    s = u.seite("leer", 360, 740, touch=True)
    try:
        s.oeffnen("/riegenkarten", warten=1.0)
        assert s.js("document.querySelector('h1').textContent"), wo
        s.sammeln()
        # Die 403 der Seite selbst meldet Chromium im Protokoll – gewollt; sonst kein Fehler.
        assert not [f for f in s.fehler if not f.endswith(u.basis + "/riegenkarten")], (wo, s.fehler)
        assert not _zustand(s)["rollt"], wo
        _abmelden(s, wo)
    finally:
        s.schliessen()
    # Ohne Skript: „Profil“ und „Abmelden“ stehen wie früher als Punkte in der Leiste, der Knopf entfällt.
    wo = "ohne Skript"
    s = u.seite("mitglied", 1280, 900, touch=False)
    try:
        s.b.rufen("Emulation.setScriptExecutionDisabled", value=True)
        s.oeffnen("/profil", warten=1.0)
        z = s.js("""(() => ({ knopf: getComputedStyle(document.getElementById('nav-profil-knopf')).display,
          punkte: [...document.querySelectorAll('#nav-profil-liste > *')].map((e) => { const r = e.getBoundingClientRect();
            return [e.textContent, Math.round(r.top), Math.round(r.height), getComputedStyle(e).color]; }) }))()""")
        assert z["knopf"] == "none", (wo, z)
        assert [p[0] for p in z["punkte"]] == ["Profil", "Abmelden"], (wo, z)
        assert all(p[1] == 0 and p[2] == 52 and p[3] == "rgb(255, 255, 255)" for p in z["punkte"]), (wo, z)
    finally:
        s.schliessen()


def test_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    logging.disable(logging.INFO)
    with Umgebung() as u:
        _konten(u)
        _maus(u)
        _finger(u)
        _weitere(u)


if __name__ == "__main__":
    test_quelltext()
    test_vorlagen()
    test_browser()
    print("ok")
