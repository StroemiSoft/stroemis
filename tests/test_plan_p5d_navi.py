"""Maßnahmenplan Phase 5d („Klartext, Begriffe und Kleinigkeiten“), Paket „navi“ (Critique vom 04.12.2026, Abschnitt 8):
python tests/test_plan_p5d_navi.py  oder  pytest tests/test_plan_p5d_navi.py

F7  Ankerplätze: je Art ein Filter (auch „Sonstiges“), beschriftet wie die Marke im Album („Übungsgewässer“); die Liste
    erklärt die Zahlen („4 Alben · 3 auf der Karte · 1 ohne Position“), vorgelesen „n Alben auf der Karte“.
F44 Album-Panel am Telefon: Telefon und E-Mail stehen auf der Grundlinie ihrer Beschriftung.
F15 Leitstelle: Meldung mit Gegenstand und „Rückgängig“; Rückfrage vor „Verwaltung“ und vor dem Entzug der Leitstelle;
    Pfeiltasten auf dem geschlossenen Auswahlfeld speichern erst beim Verlassen (oder Enter), Esc nimmt zurück.
F47 „Testmail senden“ steht im Reiter „Einstellungen“ in der Gruppe „E-Mail“, nicht mehr im Seitenkopf.
F60 Die Anmeldeseite nennt auch Riegenkarten und Materialablage.
F26 Riegenkarten: kein ✕ auf den Vorschaubildern, gelöscht wird im Leuchtkasten.
F27 „Nachprüfung“ und „n Voraussetzungen offen“ ausgeschrieben; in der dichten Matrix „NP“/„Vorauss. offen“ mit Legende
    im „i“ an „Bewertung“ (vorgelesen immer lang).
5c  Plakette „eingefroren“ statt 🔒.
F41 Wortabstand der DLRG Univers: Die WOFF2-Dateien unterschneiden das Leerzeichen nicht mehr (Kern-Paare mit dem
    Leerzeichen entfernt, Entscheidung des Nutzers vom 07.12.2026) – kein zusätzliches word-spacing im CSS.
F57 Toast unten über festen bzw. unten klebenden Leisten (nicht über den Reitern oben); bei offener Tastatur oben.
F61 „/“ fokussiert die Suche der Seite – nicht in Feldern, nicht mit Strg, nicht bei offenem Dialog.

1. Statisch. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung), auf Zustände gewartet, nicht auf Zeiten.
Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"X-Requested-With": "XMLHttpRequest"}


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def ohne_kommentare(js):
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    return re.sub(r"(?m)(^|\s)//[^\n]*", r"\1", js)


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def schrift_ohne_leerzeichen_kern():
    """F41: In keiner der drei WOFF2-Dateien der DLRG Univers steht noch ein Kern-Paar mit dem Leerzeichen (vorher fett:
    vor T −150 von 278 Einheiten, normal −180) – alle übrigen Paare bleiben (fett 381, normal und kursiv je 332).
    fontTools kommt mit WeasyPrint (requirements.txt)."""
    from fontTools.ttLib import TTFont
    for name, paare in (("bold", 381), ("italic", 332), ("regular", 332)):
        f = TTFont(os.path.join(WURZEL, "app", "static", "fonts", f"dlrg-univers-{name}.woff2"))
        cmap = f.getBestCmap()
        leer = {cmap[c] for c in (0x20, 0xA0) if c in cmap}
        assert leer and "GPOS" not in f, name
        tabelle = f["kern"].kernTables[0].kernTable
        assert not [k for k in tabelle if leer & set(k)], name
        assert len(tabelle) == paare, (name, len(tabelle))
        assert f["hmtx"][cmap[0x20]][0] == 278, name


def test_statisch():
    idx = lies("app/templates/index.html")
    for cat, wort in (("seil", "Seiltechnik"), ("wasser", "Übungsgewässer"), ("sonstiges", "Sonstiges")):
        # seit Phase 6 (F16) mit aria-pressed schon in der Vorlage
        assert f'<button class="chip {cat}" type="button" data-cat="{cat}" aria-pressed="false">{wort}</button>' in idx, cat
    assert 'const CAT = { seil: "Seiltechnik", wasser: "Übungsgewässer", sonstiges: "Sonstiges" };' in lies("app/static/js/common.js")
    karte = lies("app/static/js/map.js")
    assert 'b.dataset.name = (b.dataset.cat && CAT[b.dataset.cat]) || b.textContent.trim();' in karte
    assert "auf der Karte · ${ohnePos} ohne Position" in karte
    assert "Tippe auf „Übungsgewässer“." in lies("app/static/js/uebung/karte.js")
    css = lies("app/static/css/app.css")
    # Seit Phase 6 (F16): die Farbe der Art als Punkt im Filter, nicht mehr als Fläche des gewählten.
    assert ".chip-punkt { display: inline-block;" in css and "background: var(--co-note-ka); }" in css
    assert re.search(r"\.contact \{[^}]*align-items: baseline;", css)
    assert "word-spacing" not in css and re.search(r"(?m)^h1, h2, h3, h4 \{[^}]*font-family: var\(--font-marke\)", css)
    schrift_ohne_leerzeichen_kern()
    assert "#toast.show.mit-aktion { pointer-events: auto; }" in css
    assert "html.tastatur #toast:not(.bei-dialog) { bottom: auto;" in css
    # F47: nicht mehr im Seitenkopf
    admin_html, admin = lies("app/templates/admin.html"), lies("app/static/js/admin.js")
    assert "btn-testmail" not in admin_html and "btn-testmail" not in admin
    assert '${g === "E-Mail" ? TESTMAIL : ""}' in admin and "data-testmail>Testmail senden</button>" in admin
    # F15
    assert 'S.toast(`${kontoName(u)}: ${m.t} → ${stufeWort(wert)}`, false, { aktion: "Rückgängig", tun: () => rechteZurueck(u, vorher) });' in admin
    assert 'S.toast("Gespeichert");\n      }\n    } catch (err) { S.toast(err.message, true); }\n    zeichneRechte' not in admin
    # Maßnahmenplan 08.12.2026: F9 „Rückgängig“ 10 s (vorher 8 s), A27 Name des Kontos am Auswahlfeld
    assert "toastTimer = setTimeout(ablauf, opt.aktion ? 10000 : isError ? 5000 : 2800);" in lies("app/static/js/common.js")
    assert "const name = opts.konto ? `${m.t}: Recht von ${opts.konto.name || opts.konto.email}` : m.t;" in admin
    assert 'aria-label="${S.esc(name)}"' in admin and 'aria-label="${S.esc(m.t)}"' not in admin
    # F60
    login = lies("app/templates/login.html")
    assert "Dazu die {{ modul.name.pruefungen }} für die Bewertung im Lehrgang und die {{ modul.name.material }}" in login
    # Riegenkarten: kein Schloss, kein ✕ auf Kacheln, Plakette, lange Wörter
    rk = ohne_kommentare(lies("app/static/js/pruefungen.js"))
    assert "🔒" not in rk and "schlossHtml" not in rk and 'class="schloss"' not in rk and "medium-weg" not in rk and "loeschbar" not in rk
    assert '<span class="badge grey frost" title="${esc(EINGEFROREN)}">eingefroren</span>' in rk
    assert 'wortHtml("Nachprüfung", "NP")' in rk and '"Vorauss.")} offen</span>' in rk
    rkcss = lies("app/static/css/pruefungen.css")
    assert "medium-weg" not in rkcss and ".schloss" not in rkcss and ".wort-kurz { display: none; }" in rkcss
    # F61
    assert 'if (e.key !== "/" || e.ctrlKey || e.altKey || e.metaKey || e.defaultPrevented || e.isComposing) return;' in lies("app/static/js/common.js")
    print("Statisch bestanden.")


def test_anmeldeseite():
    from test_material import make_app
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        r = app.test_client().get("/login")
        text = r.get_data(as_text=True)
        assert r.status_code == 200
        satz = re.search(r"<p>Übungsobjekte für die seiltechnische Rettung.*?</p>", text, re.S).group(0)
        for wort in ("Strömipedia", "Riegenkarten", "Materialablage", "Übungsgewässer"):
            assert wort in satz, (wort, satz)
    print("Anmeldeseite bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def fehlerfrei(s, wo):
    s.sammeln()
    assert not s.fehler, (wo, s.fehler)
    assert not s.js("document.documentElement.scrollWidth > innerWidth"), (wo, "waagerechter Bildlauf")


def angebot_weg(s):
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
    assert da(s, "!document.querySelector('#einf-nicht-jetzt') && !document.documentElement.classList.contains('fuehrung-leiste')", 5)


def jpeg(farbe=(30, 120, 200)):
    buf = io.BytesIO()
    Image.new("RGB", (200, 150), farbe).save(buf, "JPEG")
    buf.seek(0)
    return buf


def alben(u):
    """Redakteur: je Art ein Album mit Position, ein „Sonstiges“ ohne Position (ein Bild ohne Geotag); das erste mit
    Ansprechpartner samt Telefon und E-Mail."""
    for i, art in enumerate(("seil", "wasser", "sonstiges", "sonstiges")):
        angaben = {"title": f"Platzhalter-Album {i + 1}", "category": art}
        if i == 0:
            angaben.update({"contact_name": "Platzhalter Person", "contact_phone": "0000 000000",
                            "contact_email": "platzhalter@example.invalid"})
        r = u.adm.post("/api/albums", json=angaben)
        assert r.status_code == 201, r.get_json()
        r = u.adm.post(f"/api/albums/{r.json['album']['id']}/photos", data={"files": (jpeg(), "platzhalter.jpg")},
                       content_type="multipart/form-data", headers=H)
        assert r.status_code == 201, r.get_json()
        if i < 3:
            assert u.adm.put(f"/api/photos/{r.json['photos'][0]['id']}", json={"lat": 50.0 + i, "lon": 7.0 + i}).status_code == 200


TOAST = """(async () => { S.toast('Platzhalter-Meldung'); await new Promise((r) => setTimeout(r, 300));
  const t = document.getElementById('toast').getBoundingClientRect();
  return { oben: Math.round(t.top), unten: Math.round(t.bottom), hoehe: document.documentElement.clientHeight }; })()"""


def karte(u):
    # F7 am Rechner: vier Filter, Zahlen, Liste
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/ankerplaetze", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.chip .chip-zahl')", 15)
        chips = s.js("[...document.querySelectorAll('.chip')].map((c) => [c.dataset.cat, c.dataset.name, c.querySelector('.chip-zahl').textContent,"
                     " c.querySelector('.chip-zahl').nextElementSibling.textContent])")
        assert chips == [["", "Alle", "3", " Alben auf der Karte"], ["seil", "Seiltechnik", "1", " Album auf der Karte"],
                         ["wasser", "Übungsgewässer", "1", " Album auf der Karte"], ["sonstiges", "Sonstiges", "1", " Album auf der Karte"]], chips
        s.js("document.getElementById('btn-albums').click(); true")
        assert da(s, "document.querySelectorAll('#panel .album-wahl').length === 4", 10)
        assert s.js("document.getElementById('al-zahl').textContent") == "4 Alben · 3 auf der Karte · 1 ohne Position"
        # Wörter auf Filter und Marke gleich
        marken = s.js("[...new Set([...document.querySelectorAll('#panel .cat')].map((e) => e.textContent))].sort()")
        assert marken == ["Seiltechnik", "Sonstiges", "Übungsgewässer"], marken
        s.js("document.querySelector('.chip[data-cat=sonstiges]').click(); true")
        assert da(s, "document.querySelector('.chip[data-cat=sonstiges]').getAttribute('aria-pressed') === 'true'"
                     " && document.querySelectorAll('#panel .album-wahl').length === 2")
        assert s.js("document.getElementById('al-zahl').textContent") == "2 von 4 Alben · 1 auf der Karte · 1 ohne Position"
        chip = s.js("(() => { const c = document.querySelector('.chip[data-cat=sonstiges]'); return [getComputedStyle(c).backgroundColor,"
                    " getComputedStyle(c, '::before').content, getComputedStyle(c.querySelector('.chip-punkt')).backgroundColor]; })()")
        # Seit Phase 6 (F16): gewählt = weiß mit „✓“; die Farbe der Art steht als Punkt davor (Sonstiges: --grau).
        assert chip[0] == "rgb(255, 255, 255)" and chip[2] == "rgb(109, 109, 108)" and "✓" in chip[1], chip
        s.js("document.querySelector('.chip[data-cat=seil]').click(); true")
        assert da(s, "document.querySelectorAll('#panel .album-wahl').length === 1")
        assert s.js("document.getElementById('al-zahl').textContent") == "1 von 4 Alben"
        fehlerfrei(s, "Ankerplätze 1280")
    finally:
        s.schliessen()
    # F44 und F57 am Telefon
    s = u.seite("redakteur", 390, 844, True, angebot=False)
    try:
        s.oeffnen("/ankerplaetze", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.chip .chip-zahl') && document.getElementById('btn-new-album')", 15)
        # F57: „+ Album“ steht fest unten links – die Meldung darüber, nicht darauf; oben bleibt frei.
        t = s.js(TOAST)
        knopf = s.js("document.getElementById('btn-new-album').getBoundingClientRect().top")
        assert t["unten"] <= knopf and t["oben"] > t["hoehe"] / 2, (t, knopf)
        s.js("document.getElementById('btn-albums').click(); true")
        assert da(s, "document.querySelectorAll('#panel .album-wahl').length === 4", 10)
        s.js("[...document.querySelectorAll('#panel .album-wahl')].find((b) => b.textContent.includes('Platzhalter-Album 1')).click(); true")
        assert da(s, "document.querySelectorAll('#panel dl.contact dd a').length === 2", 10)
        s.js("document.querySelector('#panel dl.contact').scrollIntoView(); true")
        s.b.warten(0.3)
        grund = s.js("""[...document.querySelectorAll('#panel dl.contact dt')].map((dt) => {
          const dd = dt.nextElementSibling; const r = document.createRange();
          const unten = (el) => { r.selectNodeContents(el); const q = [...r.getClientRects()]; return Math.round(q[q.length - 1].bottom); };
          return [dt.textContent, unten(dt), unten(dd.querySelector('a') || dd),
                  dd.querySelector('a') ? Math.round(dd.querySelector('a').getBoundingClientRect().height) : 0]; })""")
        for name, a, b, h in grund:
            assert abs(a - b) <= 1, grund
            if name in ("Telefon", "E-Mail"):
                assert h >= 44, grund
        fehlerfrei(s, "Ankerplätze 390")
    finally:
        s.schliessen()


def leitstelle(u):
    s = u.seite_admin(1280, 900)
    try:
        s.oeffnen("/leitstelle", warten=0.5)
        angebot_weg(s)
        uid = u.ids["mitglied"]
        zeile = f"#users tr[data-id='{uid}']"
        assert da(s, f"document.querySelector(\"{zeile} select[data-modul=material]\")", 15)
        # A27 (Audit 08.12.2026): Das Feld nennt Modul und Konto – ohne Zeilenbezug hießen alle fünf nur nach dem Modul.
        namen = s.js(f"[...document.querySelectorAll(\"{zeile} select[data-modul]\")].map((e) => e.getAttribute('aria-label'))")
        assert "Materialablage: Recht von Übungskonto mitglied" in namen and all(n.endswith(": Recht von Übungskonto mitglied") for n in namen), namen
        # F47: im Seitenkopf nur „Konto anlegen“ (seit Phase 6, F12, „Konto“ statt „Nutzer“)
        assert s.js("[...document.querySelectorAll('#kopf-knoepfe button')].map((b) => b.textContent.trim())") == ["+ Konto anlegen"]
        # F15: Hochstufen fragt nach; Abbrechen ändert nichts
        assert s.waehlen(f"{zeile} select[data-modul=karte]", "3") is None
        assert da(s, "document.querySelector('dialog[open] #c-ok')", 5)
        frage = s.js("[document.querySelector('dialog[open] h2').textContent, document.querySelector('#c-ok').textContent, document.activeElement.id]")
        assert frage == ["Übungskonto mitglied: Ankerplätze auf Verwaltung setzen?", "Auf Verwaltung setzen", "c-no"], frage
        s.js("document.getElementById('c-no').click(); true")
        assert da(s, f"!document.querySelector('dialog[open]') && document.querySelector(\"{zeile} select[data-modul=karte]\").value === '1'", 5)
        assert u.sql("SELECT recht_karte FROM users WHERE id = ?", (uid,))[0]["recht_karte"] == 1
        # Bestätigt: Meldung mit Gegenstand und „Rückgängig“
        assert s.waehlen(f"{zeile} select[data-modul=karte]", "3") is None
        assert da(s, "document.querySelector('dialog[open] #c-ok')", 5)
        s.js("document.getElementById('c-ok').click(); true")
        assert da(s, "document.querySelector('#toast.show .toast-aktion')", 5)
        assert s.js("document.getElementById('toast').textContent") == "Übungskonto mitglied: Ankerplätze → Verwaltung Rückgängig"
        assert u.sql("SELECT recht_karte FROM users WHERE id = ?", (uid,))[0]["recht_karte"] == 3
        assert s.klick("#toast .toast-aktion") is None
        assert da(s, "document.getElementById('toast').textContent === 'Übungskonto mitglied: Rechte wie vorher'", 5)
        assert da(s, f"document.querySelector(\"{zeile} select[data-modul=karte]\").value === '1'", 5)
        assert u.sql("SELECT recht_karte FROM users WHERE id = ?", (uid,))[0]["recht_karte"] == 1
        # Senken ohne Rückfrage, Meldung „kein Zugriff“
        assert s.waehlen(f"{zeile} select[data-modul=wiki]", "0") is None
        assert da(s, "document.getElementById('toast').textContent.startsWith('Übungskonto mitglied: Strömipedia → kein Zugriff')", 5)
        assert not s.js("!!document.querySelector('dialog[open]')")
        assert u.sql("SELECT recht_wiki FROM users WHERE id = ?", (uid,))[0]["recht_wiki"] == 0
        # Leitstelle geben und entziehen: je eine Rückfrage
        assert s.waehlen(f"{zeile} select[data-modul=verwaltung]", "3") is None
        assert da(s, "document.querySelector('dialog[open] #c-ok')", 5)
        assert s.js("document.querySelector('dialog[open] h2').textContent") == "Übungskonto mitglied die Leitstelle geben?"
        s.js("document.getElementById('c-ok').click(); true")
        assert da(s, "document.getElementById('toast').textContent.startsWith('Übungskonto mitglied: Leitstelle → Verwaltung')", 5)
        assert s.waehlen(f"{zeile} select[data-modul=verwaltung]", "0") is None
        assert da(s, "document.querySelector('dialog[open] #c-ok')", 5)
        assert s.js("[document.querySelector('dialog[open] h2').textContent, document.querySelector('#c-ok').textContent]") == \
            ["Übungskonto mitglied die Leitstelle entziehen?", "Entziehen"]
        s.js("document.getElementById('c-ok').click(); true")
        assert da(s, "document.getElementById('toast').textContent.startsWith('Übungskonto mitglied: Leitstelle → kein Zugriff')", 5)
        assert u.sql("SELECT recht_verwaltung FROM users WHERE id = ?", (uid,))[0]["recht_verwaltung"] == 0
        # Tastatur: Pfeil auf dem geschlossenen Feld speichert noch nicht; Esc nimmt zurück; Tab speichert.
        u.sql("UPDATE users SET recht_pruefungen = 0 WHERE id = ?", (uid,))
        s.oeffnen("/leitstelle", warten=0.5)
        feld = f"{zeile} select[data-modul=pruefungen]"
        assert da(s, f"document.querySelector(\"{feld}\")", 15)
        s.js(f"document.querySelector(\"{feld}\").focus(); true")
        s.taste("ArrowDown", "ArrowDown", 40)
        assert da(s, f"document.querySelector(\"{feld}\").value === '1'", 3)
        s.taste("ArrowDown", "ArrowDown", 40)
        assert da(s, f"document.querySelector(\"{feld}\").value === '2'", 3)
        s.b.warten(0.3)
        assert u.sql("SELECT recht_pruefungen FROM users WHERE id = ?", (uid,))[0]["recht_pruefungen"] == 0
        s.taste()
        assert da(s, f"document.querySelector(\"{feld}\").value === '0'", 3)
        s.taste("ArrowDown", "ArrowDown", 40)
        assert da(s, f"document.querySelector(\"{feld}\").value === '1'", 3)
        s.taste("Tab", "Tab", 9)
        assert da(s, "document.getElementById('toast').textContent.startsWith('Übungskonto mitglied: Riegenkarten → Mitglied')", 5)
        assert u.sql("SELECT recht_pruefungen FROM users WHERE id = ?", (uid,))[0]["recht_pruefungen"] == 1
        # F47: Testmail in den Einstellungen, Gruppe „E-Mail“
        s.js("document.querySelector('[data-reiter=einstellungen]').click(); true")
        assert da(s, "document.querySelector('details.einst-gruppe[data-gruppe=\"E-Mail\"] [data-testmail]')", 10)
        assert s.js("document.querySelectorAll('[data-testmail]').length") == 1
        assert s.js("[...document.querySelectorAll('#kopf-knoepfe button')].filter((b) => b.getClientRects().length).length") == 0
        s.js("document.querySelector('details.einst-gruppe[data-gruppe=\"E-Mail\"]').open = true; true")
        assert s.klick("[data-testmail]") is None
        assert da(s, "document.querySelector('dialog[open] #tm-go') && document.querySelector('dialog[open] h2').textContent === 'Testmail senden'", 5)
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')", 5)
        # F61: „/“ mit offenem Dialog bleibt ohne Wirkung; im Reiter „Nutzer“ fokussiert es die Suche.
        s.js("document.querySelector('[data-reiter=nutzer]').click(); document.activeElement.blur(); true")
        assert da(s, "document.getElementById('u-suche').getClientRects().length")
        schraeg(s)
        assert da(s, "document.activeElement.id === 'u-suche'", 3)
        schraeg(s)
        assert s.js("document.getElementById('u-suche').value") == "/"           # im Feld wird „/“ getippt
        s.js("document.getElementById('u-suche').value = ''; document.activeElement.blur(); true")
        schraeg(s, strg=True)
        assert s.js("document.activeElement === document.body")
        fehlerfrei(s, "Leitstelle")
    finally:
        s.schliessen()


def schraeg(s, strg=False):
    for art in ("keyDown", "keyUp"):
        s.b.rufen("Input.dispatchKeyEvent", type=art, key="/", code="Slash", windowsVirtualKeyCode=191,
                  modifiers=2 if strg else 0, **({"text": "/"} if art == "keyDown" and not strg else {}))
    s.b.warten(0.2)


def toast_leiste(u):
    """F57 am Telefon: Einstellungen der Leitstelle mit offener Gruppe – „Speichern“ klebt unten, die Meldung steht darüber;
    oben (Reiter) liegt sie nicht. Mit offener Tastatur (html.tastatur) oben."""
    s = u.seite_admin(390, 844, True)
    try:
        s.oeffnen("/leitstelle#einstellungen", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('details.einst-gruppe[data-gruppe=\"E-Mail\"]')", 15)
        s.js("document.querySelectorAll('details.einst-gruppe').forEach((d) => { d.open = true; }); window.scrollTo(0, 300); true")
        s.b.warten(0.4)
        leiste = s.js("document.querySelector('.einst-aktionen').getBoundingClientRect().top")
        t = s.js(TOAST)
        assert t["unten"] <= leiste and t["oben"] > t["hoehe"] / 2, (t, leiste)
        s.js("document.documentElement.classList.add('tastatur'); true")
        t = s.js(TOAST)
        assert t["oben"] < 100, t
        s.js("document.documentElement.classList.remove('tastatur'); true")
        fehlerfrei(s, "Toast 390")
    finally:
        s.schliessen()


def lehrgang(u):
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Platzhalter 5d", "status": "laufend", "ausbilder": [
        {"user_id": u.ids["redakteur"], "funktion": "Leitung", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    tids = [c.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"vorname": "Platzhalter", "name": f"Person {i + 1}"}).json["teilnehmer"]["id"]
            for i in range(4)]
    vid = c.post(f"/api/pruefungen/lehrgaenge/{lid}/voraussetzungen", json={"bezeichnung": "Platzhalter-Voraussetzung"}).json["voraussetzung"]["id"]
    for tid in tids[1:]:
        assert c.put(f"/api/pruefungen/teilnehmer/{tid}/voraussetzungen/{vid}", json={"erfuellt": True}).status_code == 200
    lls = [c.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": f"Platzhalter-Leistung {k}"}).json["leistung"]["id"]
           for k in range(1, 6)]
    # Person 1: Leistung 1 mangelhaft, dann Nachprüfung bestanden; Person 2: Versuch in Arbeit mit zwei Bildern;
    # Person 4: Lehrgangsergebnis vermerkt (eingefroren).
    for k, erg in enumerate(("mangelhaft", "bestanden")):
        assert c.post(f"/api/pruefungen/teilnehmer/{tids[0]}/leistungen/{lls[0]}/versuche",
                      json={"ergebnis": erg, "kommentar": "Platzhalter", "nachpruefung": k > 0}).status_code == 201
    r = c.post(f"/api/pruefungen/teilnehmer/{tids[1]}/leistungen/{lls[0]}/versuche", json={"kommentar": "Platzhalter"})
    assert r.status_code == 201, r.get_json()
    r = c.post(f"/api/pruefungen/versuche/{r.json['versuch']['id']}/medien", headers=H, content_type="multipart/form-data",
               data={"files": [(jpeg(), "a.jpg"), (jpeg((200, 60, 60)), "b.jpg")]})
    assert r.status_code in (200, 201), r.get_json()
    assert c.post(f"/api/pruefungen/teilnehmer/{tids[3]}/leistungen/{lls[1]}/versuche", json={"ergebnis": "bestanden"}).status_code == 201
    assert c.put(f"/api/pruefungen/teilnehmer/{tids[3]}/ergebnis", json={"ergebnis": "bestanden"}).status_code == 200
    return lid, tids, lls


MATRIX = """(() => { const m = document.querySelector('.bew-matrix');
  const sichtbar = (e) => e.getClientRects().length && getComputedStyle(e).clipPath === 'none' && e.getBoundingClientRect().width > 2;
  return { np: [...m.querySelectorAll('.badge.np > span')].filter(sichtbar).map((e) => e.textContent),
           vor: [...m.querySelectorAll('td:first-child .badge:not(.frost)')].map((b) => [...b.childNodes].filter((n) => n.nodeType === 3 || sichtbar(n)).map((n) => n.textContent).join('').replace(/\\s+/g, ' ').trim()),
           frost: [...document.querySelectorAll('.badge.frost')].map((e) => e.textContent),
           info: (document.querySelector('.abschnittskopf h2 .info-text') || {}).textContent || '',
           schloss: document.body.innerText.includes('🔒') }; })()"""


def riegen(u):
    lid, tids, lls = lehrgang(u)
    for breite, touch, np, vor in ((1280, False, "Nachprüfung", "1 Voraussetzung offen"), (768, True, "NP", "1 Vorauss. offen")):
        s = u.seite("redakteur", breite, 1000, touch, angebot=False)
        try:
            s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelector('[data-act=bew-ansicht][data-a=matrix]')", 15)
            s.js("document.querySelector('[data-act=bew-ansicht][data-a=matrix]').click(); true")
            assert da(s, "document.querySelector('.bew-matrix .badge.np')", 10)
            m = s.js(MATRIX)
            assert m["np"] == [np] and m["frost"] == ["eingefroren"] and not m["schloss"], (breite, m)
            assert m["vor"] == [vor], (breite, m)
            assert "„NP“: Nachprüfung" in m["info"] and "„Vorauss. offen“" in m["info"] and "„eingefroren“ am Namen" in m["info"], m
            # Vorgelesen immer lang: Name der Zelle mit „Nachprüfung“, nicht „NP“
            name = s.js("""(() => { const z = document.querySelector('.bew-matrix .badge.np').closest('.zelle');
              return [...z.querySelectorAll('.txt *')].filter((e) => e.getAttribute('aria-hidden') === 'true').map((e) => e.textContent); })()""")
            assert name == ["NP"], name
            # F26: Bewertungsdialog mit Bildern – kein ✕ auf den Kacheln, „Löschen“ im Leuchtkasten
            zelle = f'[data-act=zelle][data-tid="{tids[1]}"][data-lid="{lls[0]}"]'
            s.js(f"document.querySelector('{zelle}').scrollIntoView({{block: 'center'}}); true")
            s.b.warten(0.3)
            assert s.klick(zelle) is None
            assert da(s, "document.querySelectorAll('dialog[open] .medium img').length === 2", 10)
            assert s.js("document.querySelectorAll('dialog[open] .medien-grid .zeichenknopf, dialog[open] .medien-grid button:not(.medium)').length") == 0
            kachel = s.js("(() => { const k = document.querySelector('dialog[open] .medium'); const r = k.getBoundingClientRect();"
                          " const t = document.elementFromPoint(r.right - 8, r.top + 8); return !!t && k.contains(t); })()")
            assert kachel, "Die Ecke der Kachel gehört zur Kachel"
            s.js("document.querySelector('dialog[open] .medium').scrollIntoView({block: 'center'}); true")
            s.b.warten(0.3)
            assert s.klick("dialog[open] .medium") is None
            assert da(s, "document.querySelector('#lightbox[open] #lb-del')", 5)
            assert s.js("document.getElementById('lb-del').textContent") == "Löschen"
            fehlerfrei(s, f"Riegenkarten {breite}")
        finally:
            s.schliessen()
    # Am Telefon bleibt die Seite so breit wie das Fenster (Neubewertung 07.12.2026, C2/B3): Die versteckten Langformen
    # liegen absolut – ohne Bezugskasten in der Zelle ragten sie aus dem Rollrahmen, die Seite wurde 589 px breit und
    # rollte in WebKit seitwärts. Dazu braucht es eine Nachprüfung in einer Spalte rechts außerhalb des Rahmens.
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    for k, erg in enumerate(("mangelhaft", "bestanden")):
        assert c.post(f"/api/pruefungen/teilnehmer/{tids[2]}/leistungen/{lls[4]}/versuche",
                      json={"ergebnis": erg, "kommentar": "Platzhalter", "nachpruefung": k > 0}).status_code == 201
    for breite in (390, 360):
        s = u.seite("redakteur", breite, 800, True, angebot=False)
        try:
            s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelector('[data-act=bew-ansicht][data-a=matrix]')", 15)
            s.js("document.querySelector('[data-act=bew-ansicht][data-a=matrix]').click(); true")
            assert da(s, "document.querySelectorAll('.bew-matrix .badge.np .wort-lang').length === 2", 10)
            breit = s.js("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            assert breit[0] <= breit[1], (breite, breit)
            # … und die Langform bleibt im Text (vorgelesen), nur unsichtbar.
            lang = s.js("(() => { const w = document.querySelector('.bew-matrix .badge.np .wort-lang');"
                        " const r = w.getBoundingClientRect(); return [w.textContent, getComputedStyle(w).display, Math.round(r.width)]; })()")
            assert lang[0] == "Nachprüfung" and lang[1] != "none" and lang[2] <= 1, lang
            fehlerfrei(s, f"Matrix {breite}")
        finally:
            s.schliessen()
    # Teilnehmende: Plakette bei den Plaketten unter dem Namen, nicht im Namen
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#teilnehmende", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.tn-matrix .badge.frost')", 15)
        assert s.js("!document.querySelector('.tn-kopfzeile .badge.frost') && document.body.innerText.indexOf('🔒') < 0")
        fehlerfrei(s, "Teilnehmende 1280")
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen, Seite
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return

    class Admin(Seite):
        """Die Leitstelle braucht die Plattform-Verwaltung (admin@example.org aus make_app)."""
        def __init__(self, u, breite, hoehe, touch):
            import einfuehrung_browser as eb
            alt = eb.mail, eb.PASSWORT
            eb.mail, eb.PASSWORT = (lambda _r: "admin@example.org"), "geheim123"
            try:
                super().__init__(u, "admin", breite, hoehe, touch)
            finally:
                eb.mail, eb.PASSWORT = alt

    with Umgebung() as u:
        def seite_admin(breite, hoehe, touch=False):
            s = Admin(u, breite, hoehe, touch)
            u.seiten.append(s)
            return s
        u.seite_admin = seite_admin
        alben(u)
        karte(u)
        print("Ankerplätze bestanden.")
        leitstelle(u)
        print("Leitstelle bestanden.")
        toast_leiste(u)
        print("Toast bestanden.")
        riegen(u)
        print("Riegenkarten bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_anmeldeseite()
    test_browser()
    print(json.dumps({"ok": True}))
