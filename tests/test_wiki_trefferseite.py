"""Trefferseite der Strömipedia-Suche im Inhalt (Befund F1 der Critique vom 04.12.2026, P1; Entscheidung des Nutzers
„Trefferseite im Inhalt“, planung/phase2):
python tests/test_wiki_trefferseite.py  oder  pytest tests/test_wiki_trefferseite.py

  1. Schnittstelle: /api/wiki/search und /api/public/search liefern zu den Treffern gesamt (alle lesbaren) und mehr;
     alle=1 bis zu 100 Treffer (Vorschläge 30 bzw. 20). Ein Ausschnitt steht auch da, wenn das Wort nur im Titel steht
     (Lesemodus vorher leer). Gezählt wird nur, was das Konto lesen darf; der Lesemodus zählt nur freigegebene Seiten und
     nennt ihre Kennung (wie /api/public/tree).
  2. Im Browser (Chromium, echte App im Faden): Enter im Suchfeld öffnet die Trefferseite im Inhalt (Überschrift mit
     Fokus, Zahl als Live-Region, Titel, Pfad, Ausschnitt mit markierten Wörtern, Marken Entwurf/Lesebeschränkt),
     /stroemipedia?suche=… bleibt in der Adresse, Zurück führt zur vorigen Seite, Neuladen zeigt sie wieder; „Alle
     Treffer zeigen“ unter den Vorschlägen; keine Treffer → Leerzustand mit Tipps und „Zur Übersicht“; ein neuer Editor
     mit Eingaben fragt nach (leaveEditor); Telefon (Suchzeile, Tippflächen gemessen) und Lesemodus; keine
     Konsolenfehler, kein waagerechter Bildlauf. Ohne Chromium übersprungen.
Alle Inhalte sind Platzhalter."""
import json
import os
import sys
import tempfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from test_rechte_redakteur import MITGLIED, anmelden, konto, make_app  # noqa: E402

# Bildschirmfotos der Browserprobe, wenn gewünscht (nur unter /home – das snap-Chromium schreibt dorthin nicht, aber
# Python schon; die Fotos kommen über das DevTools-Protokoll).
FOTOS = os.environ.get("TREFFERSEITE_FOTOS")


def _seite(c, titel, inhalt, eltern=None):
    r = c.post("/api/wiki/pages", json={"title": titel, "content": inhalt, "parent_id": eltern})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["page"]


def _ok(r):
    assert r.status_code == 200, r.get_json()
    return r.get_json()


# --- 1. Schnittstelle ------------------------------------------------------------------------------------------------

def test_schnittstelle():
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = anmelden(app, "admin@example.org", "geheim123")
        mitglied, _ = konto(app, adm, "mitglied@example.org", "Platzhalter Mitglied", {"wiki": MITGLIED})
        leser, _ = konto(app, adm, "leser@example.org", "Platzhalter Leser", {"material": 1})
        abschnitt = _seite(adm, "Platzhalter Abschnitt", "Einleitung ohne das Wort.")
        reihe = [_seite(adm, f"Platzhalter Reihe {i:02d}", f"Satz {i} mit REIHENMARKE darin.", abschnitt["id"])
                 for i in range(35)]
        titel = _seite(adm, "Nur im Titel TITELMARKE", "Erster Satz ohne den Begriff. " + "Weiter. " * 40)
        geheim = _seite(adm, "Platzhalter Geheim", "Auch hier REIHENMARKE.")
        _ok(adm.put(f"/api/wiki/pages/{geheim['id']}/restrict", json={"read_restricted": True}))

        # Vorschläge: höchstens 30, gesamt zählt alle lesbaren – die beschränkte Seite nur für die Verwaltung.
        d = _ok(mitglied.get("/api/wiki/search?q=REIHENMARKE"))
        assert len(d["results"]) == 30 and d["gesamt"] == 35 and d["mehr"] is False, (len(d["results"]), d["gesamt"])
        assert d["terms"] == ["REIHENMARKE"]
        assert geheim["slug"] not in json.dumps(d) and "Geheim" not in json.dumps(d)
        d = _ok(adm.get("/api/wiki/search?q=REIHENMARKE"))
        assert d["gesamt"] == 36
        # Trefferseite: alle=1 bis zu 100.
        d = _ok(mitglied.get("/api/wiki/search?q=REIHENMARKE&alle=1"))
        assert len(d["results"]) == 35 and d["gesamt"] == 35
        assert {r["slug"] for r in d["results"]} == {p["slug"] for p in reihe}
        assert all("REIHENMARKE" in r["snippet"] for r in d["results"])
        # Nur im Titel: Ausschnitt ist der Anfang des Texts (gekürzt).
        d = _ok(mitglied.get("/api/wiki/search?q=TITELMARKE&alle=1"))
        assert [r["slug"] for r in d["results"]] == [titel["slug"]] and d["gesamt"] == 1
        assert d["results"][0]["snippet"].startswith("Erster Satz ohne den Begriff.") and d["results"][0]["snippet"].endswith("…")
        # Unter zwei Zeichen wie bisher nichts.
        assert mitglied.get("/api/wiki/search?q=R&alle=1").json == {"results": []}
        # Keine Treffer: gesamt 0.
        d = _ok(mitglied.get("/api/wiki/search?q=GIBTESNICHT&alle=1"))
        assert d["results"] == [] and d["gesamt"] == 0 and d["mehr"] is False

        # Lesemodus: nur freigegebene Seiten – der Abschnitt samt Unterseiten, die Titelseite einzeln.
        assert leser.get("/api/wiki/search?q=REIHENMARKE").status_code == 403
        assert _ok(leser.get("/api/public/search?q=REIHENMARKE&alle=1")) == {
            "results": [], "terms": ["REIHENMARKE"], "gesamt": 0, "mehr": False}
        _ok(adm.put(f"/api/wiki/pages/{abschnitt['id']}/share", json={"is_public": True, "public_children": True}))
        _ok(adm.put(f"/api/wiki/pages/{titel['id']}/share", json={"is_public": True, "public_children": False}))
        d = _ok(leser.get("/api/public/search?q=REIHENMARKE"))
        assert len(d["results"]) == 20 and d["gesamt"] == 35 and d["mehr"] is False
        d = _ok(leser.get("/api/public/search?q=REIHENMARKE&alle=1"))
        assert len(d["results"]) == 35 and d["gesamt"] == 35 and "Geheim" not in json.dumps(d)
        # Kennung wie im Baum des Lesemodus – darüber findet der Leser den Pfad.
        baum = {p["id"]: p for p in _ok(leser.get("/api/public/tree"))["pages"]}
        assert all(r["id"] in baum and baum[r["id"]]["parent_id"] == abschnitt["id"] for r in d["results"])
        d = _ok(leser.get("/api/public/search?q=TITELMARKE&alle=1"))
        assert [r["slug"] for r in d["results"]] == [titel["slug"]]
        assert d["results"][0]["snippet"].startswith("Erster Satz ohne den Begriff.")
        assert leser.get("/api/public/search?q=R&alle=1").json == {"results": []}
        assert app.test_client().get("/api/public/search?q=REIHENMARKE&alle=1").status_code == 401
        # Die Adresse der Trefferseite liefert die Hülle (Strömipedia bzw. Lesemodus), ohne den Parameter zu verlieren.
        for c, merkmal in ((mitglied, "js/wiki.js"), (leser, "js/public.js")):
            r = c.get("/stroemipedia?suche=REIHENMARKE")
            assert r.status_code == 200 and merkmal in r.get_data(as_text=True)
    print("Schnittstelle bestanden.")


# --- 2. Browser -------------------------------------------------------------------------------------------------------

ZUSTAND = r"""(() => {
  const h = document.querySelector('#wiki-content h1.treffer-kopf');
  const z = document.querySelector('#wiki-content .treffer-zahl');
  return { adresse: location.pathname + location.search, kopf: h ? h.textContent : null,
    fokus: !!h && document.activeElement === h, zahl: z ? z.textContent : null,
    live: z ? [z.getAttribute('role'), z.getAttribute('aria-live')] : null,
    treffer: [...document.querySelectorAll('#wiki-content .trefferliste > li')].map((li) => ({
      titel: li.querySelector('.treffer-titel').textContent, href: li.querySelector('.treffer-titel').getAttribute('href'),
      pfad: (li.querySelector('.treffer-pfad') || {}).textContent || '', marken: [...li.querySelectorAll('.badge')].map((b) => b.textContent),
      markiert: [...li.querySelectorAll('mark')].map((m) => m.textContent) })),
    leer: (document.querySelector('#wiki-content .leerzustand strong') || {}).textContent || null,
    tipps: document.querySelectorAll('#wiki-content .treffer-tipps li').length,
    titel: document.title, quer: document.documentElement.scrollWidth - innerWidth,
    vorschlaege: [...document.querySelectorAll('.search-results')].filter((l) => !l.classList.contains('hidden') && l.getClientRects().length).length };
})()"""


def _fehler(s):
    s.sammeln()
    return [f for f in s.fehler if "favicon" not in f]


def _enter(s):
    for art in ("rawKeyDown", "char", "keyUp"):
        s.b.rufen("Input.dispatchKeyEvent", type=art, key="Enter", code="Enter", windowsVirtualKeyCode=13,
                  **({"text": "\r"} if art == "char" else {}))


def _foto(s, name):
    if not FOTOS:
        return
    import base64
    os.makedirs(FOTOS, exist_ok=True)
    daten = s.b.rufen("Page.captureScreenshot", format="png")["data"]
    with open(os.path.join(FOTOS, name + ".png"), "wb") as fh:
        fh.write(base64.b64decode(daten))


def _suchen(s, feld, begriff):
    assert s.tippen(feld, begriff) is None
    # Die Liste zum Feld: über dem Baum #search-results, in der Suchzeile die Liste aus aria-controls.
    liste = "#zeilen-treffer" if feld == "#zeilen-suche" else "#search-results"
    assert s.warte(f"!!document.querySelector('{liste}:not(.hidden) li.treffer-alle')", sek=10), feld


def _treffer_da(s, begriff):
    return s.warte(f"(() => {{ const z = document.querySelector('#wiki-content .treffer-zahl'); return z && "
                   f"document.querySelector('#wiki-content h1.treffer-kopf')?.textContent === {json.dumps(f'Suche: „{begriff}“')} "
                   f"&& z.textContent && z.textContent !== 'Wird gesucht …'; }})()", sek=10)


def _aufbau(u):
    a = u.adm
    abschnitt = _seite(a, "Platzhalter Abschnitt", "Einleitung des Abschnitts.")
    kind = _seite(a, "Platzhalter Kind", "Ein Satz mit SUCHWORT darin und mehr Text.", abschnitt["id"])
    enkel = _seite(a, "Platzhalter Enkel", "Noch einmal suchwort klein geschrieben.", kind["id"])
    entwurf = _seite(a, "Platzhalter Entwurf SUCHWORT", "Ohne das Wort im Text.")
    geheim = _seite(a, "Platzhalter Geheim", "Beschränkt mit SUCHWORT.")
    _ok(a.put(f"/api/wiki/pages/{geheim['id']}/restrict", json={"read_restricted": True}))
    _ok(a.put(f"/api/wiki/pages/{abschnitt['id']}/share", json={"is_public": True, "public_children": True}))
    return {"abschnitt": abschnitt, "kind": kind, "enkel": enkel, "entwurf": entwurf, "geheim": geheim}


def _desktop(u, p):
    s = u.seite("mitglied", 1280, 900)
    try:
        s.oeffnen(f"/stroemipedia/{p['abschnitt']['slug']}", warten=0.8)
        assert s.warte("document.querySelector('h1.seitentitel')?.textContent.startsWith('Platzhalter Abschnitt')", sek=10)
        # Enter im Feld über dem Baum → Trefferseite, Fokus auf der Überschrift, Vorschläge zu.
        _suchen(s, "#wiki-search", "SUCHWORT")
        _enter(s)
        assert _treffer_da(s, "SUCHWORT")
        z = s.js(ZUSTAND)
        assert z["adresse"] == "/stroemipedia?suche=SUCHWORT" and z["fokus"] and z["vorschlaege"] == 0, z
        assert z["zahl"] == "3 Treffer" and z["live"] == ["status", "polite"], z
        assert z["titel"] == "Suche: SUCHWORT – Strömipedia – strömis.de", z
        nach_titel = {t["titel"]: t for t in z["treffer"]}
        assert set(nach_titel) == {"Platzhalter Kind", "Platzhalter Enkel", "Platzhalter Entwurf SUCHWORT"}, z
        assert nach_titel["Platzhalter Enkel"]["pfad"] == "Liegt unter Platzhalter Abschnitt / Platzhalter Kind", z
        assert nach_titel["Platzhalter Kind"]["pfad"] == "Liegt unter Platzhalter Abschnitt" and not nach_titel["Platzhalter Kind"]["marken"]
        assert nach_titel["Platzhalter Enkel"]["markiert"] == ["suchwort"], z
        assert nach_titel["Platzhalter Entwurf SUCHWORT"]["marken"] == ["Entwurf"] and not nach_titel["Platzhalter Entwurf SUCHWORT"]["pfad"]
        assert "SUCHWORT" in nach_titel["Platzhalter Entwurf SUCHWORT"]["markiert"], z
        assert "Platzhalter Geheim" not in nach_titel and z["quer"] <= 0, z
        _foto(s, "desktop-treffer")
        # Ein Treffer öffnet die Seite; Zurück führt zur Trefferseite, noch einmal Zurück zur Seite davor.
        assert s.klick(f'#wiki-content a.treffer-titel[href="/stroemipedia/{p["enkel"]["slug"]}"]') is None
        assert s.warte("document.querySelector('h1.seitentitel')?.textContent.startsWith('Platzhalter Enkel')", sek=10)
        s.js("history.back()")
        assert _treffer_da(s, "SUCHWORT") and s.js(ZUSTAND)["adresse"] == "/stroemipedia?suche=SUCHWORT"
        s.js("history.back()")
        assert s.warte("document.querySelector('h1.seitentitel')?.textContent.startsWith('Platzhalter Abschnitt')", sek=10)
        assert s.js("location.pathname") == f"/stroemipedia/{p['abschnitt']['slug']}"
        s.js("history.forward()")
        assert _treffer_da(s, "SUCHWORT")
        # Neuladen (und ein geteilter Link) zeigt die Trefferseite wieder – der Parameter bleibt stehen.
        s.oeffnen("/stroemipedia?suche=SUCHWORT", warten=0.5)
        assert _treffer_da(s, "SUCHWORT")
        z = s.js(ZUSTAND)
        assert z["adresse"] == "/stroemipedia?suche=SUCHWORT" and len(z["treffer"]) == 3, z
        assert s.js("document.querySelector('#wiki-search').value") == "SUCHWORT"
        # „Alle Treffer anzeigen“ unter den Vorschlägen (von der Übersicht aus, ohne Einträge nach vorn); derselbe Begriff
        # noch einmal legt keinen zweiten Verlaufseintrag an, ein neuer schon.
        s.oeffnen("/stroemipedia", warten=0.5)
        assert s.warte("!!document.querySelector('.wiki-karten')", sek=10)
        laenge = s.js("history.length")
        for _ in range(2):
            s.js("document.querySelector('#wiki-search').value = ''")
            _suchen(s, "#wiki-search", "SUCHWORT")
            assert s.klick("#search-results li.treffer-alle a") is None
            assert _treffer_da(s, "SUCHWORT") and s.js("history.length") == laenge + 1
        s.js("document.querySelector('#wiki-search').value = ''")
        _suchen(s, "#wiki-search", "Platzhalter Kind")
        assert s.klick("#search-results li.treffer-alle a") is None
        assert _treffer_da(s, "Platzhalter Kind")
        z = s.js(ZUSTAND)
        assert z["adresse"] == "/stroemipedia?suche=Platzhalter%20Kind" and s.js("history.length") == laenge + 2, z
        assert [t["titel"] for t in z["treffer"]] == ["Platzhalter Kind"], z
        s.js("history.back()")
        assert _treffer_da(s, "SUCHWORT")
        s.js("history.back()")
        assert s.warte("location.pathname === '/stroemipedia' && !location.search && !!document.querySelector('.wiki-karten')", sek=10)
        # Keine Treffer: Leerzustand mit Tipps und dem Weg zur Übersicht.
        s.oeffnen("/stroemipedia?suche=GIBTESNICHT", warten=0.5)
        assert _treffer_da(s, "GIBTESNICHT")
        z = s.js(ZUSTAND)
        assert z["zahl"] == "Keine Treffer" and z["leer"] == "Keine Treffer für „GIBTESNICHT“" and z["tipps"] == 3, z
        _foto(s, "desktop-leer")
        assert s.klick('#wiki-content a[data-uebersicht]') is None
        assert s.warte("location.pathname === '/stroemipedia' && !location.search && !!document.querySelector('.wiki-karten')", sek=10)
        # Ein leeres ?suche= zeigt die Übersicht und fällt aus der Adresse.
        s.oeffnen("/stroemipedia?suche=", warten=0.5)
        assert s.warte("!!document.querySelector('.wiki-karten')", sek=10) and s.js("location.search") == ""
        assert not _fehler(s), _fehler(s)
    finally:
        s.schliessen()


def _verwaltung_und_editor(u, p):
    s = u.seite("wikiverwaltung", 1280, 900)
    try:
        s.oeffnen("/stroemipedia?suche=SUCHWORT", warten=0.5)
        assert _treffer_da(s, "SUCHWORT")
        z = s.js(ZUSTAND)
        nach_titel = {t["titel"]: t for t in z["treffer"]}
        assert z["zahl"] == "4 Treffer" and nach_titel["Platzhalter Geheim"]["marken"] == ["Entwurf", "Lesebeschränkt"], z
        # Neue Seite mit Eingaben: Enter im Suchfeld verwirft sie nicht still – leaveEditor fragt (wie beim Seitenwechsel).
        s.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
        assert s.warte("document.querySelector('h1.seitentitel')?.textContent.startsWith('Platzhalter Kind')", sek=10)
        assert s.klick("#btn-new-page") is None
        assert s.warte("document.body.classList.contains('editing') && !!document.querySelector('.ProseMirror')", sek=10)
        assert s.js("(() => { const e = [...document.querySelectorAll('.ProseMirror')].find((x) => x.getClientRects().length);"
                    " e.focus(); return true; })()")
        s.b.rufen("Input.insertText", text="Platzhalter Eingabe")
        s.b.warten(0.5)
        # Seit Plan Phase 6 (F11) fragt ein Dialog der Anwendung (S.confirm) statt window.confirm des Browsers.
        frage = "document.querySelector('dialog[open] #c-titel')"
        s.js("document.querySelector('#wiki-search').value = ''")
        _suchen(s, "#wiki-search", "SUCHWORT")
        _enter(s)
        assert s.warte(f"!!{frage}", sek=5), s.js(ZUSTAND)
        assert s.js(f"{frage}.textContent") == "Neue Seite verwerfen?"
        assert "noch nicht angelegt" in s.js(f"{frage}.closest('dialog').textContent")
        assert s.klick("dialog[open] #c-no") is None
        assert s.warte(f"!{frage}", sek=5)
        assert s.js(f"document.body.classList.contains('editing') && location.pathname + location.search === "
                    f"'/stroemipedia/{p['kind']['slug']}'"), s.js(ZUSTAND)
        s.js("document.querySelector('#wiki-search').focus()")
        _enter(s)
        assert s.warte(f"!!{frage}", sek=5), s.js(ZUSTAND)
        assert s.klick("dialog[open] #c-ok") is None
        assert _treffer_da(s, "SUCHWORT") and not s.js("document.body.classList.contains('editing')")
        assert not _fehler(s), _fehler(s)
    finally:
        s.schliessen()


def _telefon(u, rolle, erwartet):
    s = u.seite(rolle, 360, 780, touch=True)
    try:
        s.oeffnen(f"/stroemipedia/{u.daten['kind']['slug']}", warten=0.8)
        assert s.warte("document.querySelector('h1.seitentitel')?.textContent.startsWith('Platzhalter Kind')", sek=10)
        _suchen(s, "#zeilen-suche", "SUCHWORT")
        _foto(s, f"telefon-{rolle}-vorschlaege")
        _enter(s)
        assert _treffer_da(s, "SUCHWORT")
        z = s.js(ZUSTAND)
        assert z["adresse"] == "/stroemipedia?suche=SUCHWORT" and z["vorschlaege"] == 0 and z["quer"] <= 0, z
        assert sorted(t["titel"] for t in z["treffer"]) == sorted(erwartet), z
        assert s.js("document.activeElement !== document.querySelector('#zeilen-suche')")
        # Tippflächen am Finger gemessen: jeder Treffertitel mindestens 44 px hoch, ein Tipp auf die Mitte trifft ihn.
        hoehen = s.js("[...document.querySelectorAll('#wiki-content .treffer-titel')].map((a) => a.getBoundingClientRect().height)")
        assert hoehen and min(hoehen) >= 44, hoehen
        for i in range(len(hoehen)):
            punkt = s.punkt(f"#wiki-content .trefferliste > li:nth-child({i + 1}) .treffer-titel")
            assert punkt and punkt["trifft"], punkt
        _foto(s, f"telefon-{rolle}-treffer")
        # Vorschläge: „Alle Treffer anzeigen“ 44 px hoch.
        s.js("document.querySelector('#zeilen-suche').value = ''")
        _suchen(s, "#zeilen-suche", "Platzhalter")
        h = s.js("document.querySelector('#zeilen-treffer li.treffer-alle a').getBoundingClientRect().height")
        assert h >= 44, h
        assert s.klick("#zeilen-treffer li.treffer-alle a") is None
        assert _treffer_da(s, "Platzhalter")
        s.oeffnen("/stroemipedia?suche=GIBTESNICHT", warten=0.5)
        assert _treffer_da(s, "GIBTESNICHT")
        h = s.js("document.querySelector('#wiki-content a[data-uebersicht]').getBoundingClientRect().height")
        assert h >= 44 and s.js(ZUSTAND)["quer"] <= 0, h
        _foto(s, f"telefon-{rolle}-leer")
        assert not _fehler(s), _fehler(s)
    finally:
        s.schliessen()


def _lesemodus(u, p):
    s = u.seite("materialwart", 1280, 900)
    try:
        s.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.8)
        assert s.warte("document.querySelector('h1.seitentitel')?.textContent === 'Platzhalter Kind'", sek=10)
        assert s.js("document.querySelector('.wiki-shell').dataset.modus") == "lesemodus"
        _suchen(s, "#wiki-search", "SUCHWORT")
        _enter(s)
        assert _treffer_da(s, "SUCHWORT")
        z = s.js(ZUSTAND)
        assert z["adresse"] == "/stroemipedia?suche=SUCHWORT" and z["fokus"] and z["zahl"] == "2 Treffer", z
        nach_titel = {t["titel"]: t for t in z["treffer"]}
        assert set(nach_titel) == {"Platzhalter Kind", "Platzhalter Enkel"}, z     # weder Entwurf noch Beschränktes
        assert nach_titel["Platzhalter Enkel"]["pfad"] == "Liegt unter Platzhalter Abschnitt / Platzhalter Kind", z
        assert nach_titel["Platzhalter Kind"]["href"] == f"/stroemipedia/{p['kind']['slug']}" and not nach_titel["Platzhalter Kind"]["marken"]
        _foto(s, "lesemodus-treffer")
        assert s.klick(f'#wiki-content a.treffer-titel[href="/stroemipedia/{p["enkel"]["slug"]}"]') is None
        assert s.warte("document.querySelector('h1.seitentitel')?.textContent === 'Platzhalter Enkel'", sek=10)
        s.js("history.back()")
        assert _treffer_da(s, "SUCHWORT")
        s.js("history.back()")
        assert s.warte("document.querySelector('h1.seitentitel')?.textContent === 'Platzhalter Kind'", sek=10)
        s.oeffnen("/stroemipedia?suche=SUCHWORT", warten=0.5)
        assert _treffer_da(s, "SUCHWORT") and len(s.js(ZUSTAND)["treffer"]) == 2
        s.oeffnen("/stroemipedia?suche=Platzhalter%20Entwurf", warten=0.5)
        assert _treffer_da(s, "Platzhalter Entwurf")
        z = s.js(ZUSTAND)
        assert z["leer"] == "Keine Treffer für „Platzhalter Entwurf“" and "freigegebenen Seiten" in s.js(
            "document.querySelector('#wiki-content .leerzustand').textContent"), z
        assert s.klick('#wiki-content a[data-uebersicht]') is None
        assert s.warte("location.pathname === '/stroemipedia' && !location.search && !!document.querySelector('.wiki-karten')", sek=10)
        assert not _fehler(s), _fehler(s)
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        p = u.daten = _aufbau(u)
        _desktop(u, p)
        _verwaltung_und_editor(u, p)
        _telefon(u, "mitglied", ["Platzhalter Kind", "Platzhalter Enkel", "Platzhalter Entwurf SUCHWORT"])
        _telefon(u, "materialwart", ["Platzhalter Kind", "Platzhalter Enkel"])
        _lesemodus(u, p)
    print("Browser bestanden.")


if __name__ == "__main__":
    test_schnittstelle()
    test_browser()
