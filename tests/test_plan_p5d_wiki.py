"""Maßnahmenplan Phase 5d (Klartext, Begriffe und Kleinigkeiten), Paket „wiki“ – Strömipedia und Startseite
(Critique vom 04.12.2026, Freigabe des Nutzers vom 06.12.2026):
python tests/test_plan_p5d_wiki.py  oder  pytest tests/test_plan_p5d_wiki.py

Startseite   Platzhalter des Suchfelds kurz („Strömipedia“), wenn der lange nicht ins Feld passt; F48 keine Kachel
             „Strömipedia“ (der Abschnitt mit den Karten bleibt); F49 das Modul unter einer Zeile von „Zu erledigen“
             nur, wenn die Zeilen aus mehreren Modulen stammen.
F17          Leuchtkasten: Doppeltipp/Doppelklick und zwei Finger zoomen, vergrößert verschiebt ein Finger, + − 0 und
             Pfeiltasten; stärkere Abdunkelung; knapper Hinweis.
F18          Kommentieren, Teilen und „Mehr“ (sonst „⋯“) mit Wort, wo die Kopfzeile Platz hat; der Pfad weicht notfalls
             bis auf die erste Ebene.
F19          Kein „＋“ vor einem Titel ohne Symbol; „Symbol ändern“ im Menü der Seite.
F20          Umschalter Lesen/Bearbeiten mit Rand und fetter Schrift statt rot gefüllt; „Neue Seite“ bleibt beim
             Bearbeiten rot.
F39/F52      Lesemodus: Pfad am Telefon mit „…“, „Stand TT.MM.JJJJ“.
F50/F51      Übersicht: letzte Kartenreihe linksbündig; „Zuletzt besucht“/„Zuletzt geändert“ in der Form der Startseite.
F59          Dieselbe Person auf einem zweiten Gerät: „Du bearbeitest auf einem anderen Gerät – hier weitermachen?“,
             Übergabe ohne Datenverlust (Server: modus „abgeben“).
5c-Rückfrage Lesemodus zwischen 1024 und 1180 px: „Inhalt“ in der Pfadzeile öffnet die Schublade.

1. Statisch. 2. Schnittstelle (Test-Client). 3. Browser (Chromium über tests/einfuehrung_browser.Umgebung): 1280 Maus,
390/360 Touch, 1100 Lesemodus. Keine Konsolenfehler, kein waagerechter Bildlauf. Ohne Chromium „übersprungen“.
Alle Inhalte sind Platzhalter."""
import io
import json
import os
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROT = "rgb(227, 6, 19)"


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def regel(css, selektor):
    """Der Rumpf der ersten Regel, die genau mit dem Selektor beginnt (Zeilenanfang)."""
    m = re.search(r"(?m)^\s*" + re.escape(selektor) + r"\s*\{([^}]*)\}", css)
    assert m, selektor
    return m.group(1)


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    start_js, start_html, start_py = lies("app/static/js/start.js"), lies("app/templates/start.html"), lies("app/start.py")
    wiki, md, pub = lies("app/static/js/wiki.js"), lies("app/static/js/markdown.js"), lies("app/static/js/public.js")
    css, common = lies("app/static/css/app.css"), lies("app/static/js/common.js")
    # Startseite: kurzer Platzhalter, keine Kachel der Strömipedia (samt ihrer Zeilenarten), Modul nur bei mehreren.
    assert 'placeholder="Strömipedia durchsuchen …" data-platzhalter-kurz="Strömipedia"' in start_html
    # Seit dem UI/UX-Audit (11.12.2026, LS-G01) misst common.js für alle Felder mit Kurzform, start.js nicht mehr selbst.
    assert "const passt = (t) => kurzMesser.measureText(t).width <= platz;" in common and "measureText" not in start_js
    assert "_wiki_kachel" not in start_py and "wiki_neu" not in start_js and "seiten_frei" not in start_js
    assert "updated_by" not in re.search(r'_ABSCHNITT_SPALTEN = \(([^)]*)\)', lies("app/api_wiki.py")).group(1)
    assert "const mehrereModule = new Set(zeilen.map((z) => z.modul)).size > 1;" in start_js
    assert "const modul = mitModul && z.modulname ?" in start_js
    # Gemeinsame Zeitangabe der Listen (F51) und gemeinsames Datum im Lesemodus (F52).
    assert "  function wann(iso) {" in common and "plural, wann, rollen," in common
    assert "const wann = S.wann;" in start_js and "function wann(" not in start_js
    assert '<span class="start-meta">${S.wann(meta(r))}</span>' in wiki and 'class="side-title">Zuletzt' not in wiki
    # (Seit Plan Phase 6, C17, ohne den Umweg über datum() – der galt public.html ohne common.js.)
    assert "Stand ${S.fmtDate(p.updated_at)}" in pub and "toLocaleDateString" not in pub
    # F39: der Titel im Pfad des Lesemodus endet mit „…“.
    assert '<span class="krume" aria-current="page"><span class="krume-text">${esc(p.title)}</span></span>' in pub
    # F50: linksbündig.
    assert "justify-content: flex-start;" in regel(css, ".wiki-karten") and "center" not in regel(css, ".wiki-karten")
    # F17: Zoom im Leuchtkasten, stärkere Abdunkelung, Hinweis.
    lb = md[md.index("  function openLightbox(src, alt) {"):md.index("  /* Aktiven Abschnitt im Inhaltsverzeichnis")]
    for teil in ('img.addEventListener("dblclick"', 'box.addEventListener("pointermove"', 'e.key === "+"', 'e.key === "0"',
                 '"ArrowLeft"', "Zum Vergrößern doppelt tippen oder mit zwei Fingern ziehen",
                 "Zum Vergrößern doppelklicken oder + drücken", 'box.setAttribute("aria-modal", "true");'):
        assert teil in lb, teil
    assert "touch-action: none;" in regel(css, ".md-lightbox") and "background: var(--abdunkeln-stark);" in regel(css, ".md-lightbox")
    assert "--abdunkeln-stark: rgba(60, 60, 59, .96);" in css
    # F18: Wort und Zeichen in den Kopfknöpfen, Name im aria-label beginnt mit dem Wort.
    assert 'aria-label="Kommentieren">${kopfInhalt(I.kommentar, "Kommentieren")}</button>' in wiki
    assert 'aria-label="Teilen">${kopfInhalt(I.teilen, "Teilen")}</button>' in wiki
    # Zeichen „mehr“ aus dem gemeinsamen Satz statt „⋯“ (UI/UX-Audit 11.12.2026, DS-04).
    assert 'aria-label="Mehr: weitere Aktionen">${kopfInhalt(S.symbol("mehr"), "Mehr")}</button>' in wiki
    assert 'aria-label="Mehr: weitere Werkzeuge">${kopfInhalt(S.symbol("mehr"), "Mehr")}</button>' in wiki
    assert "@container wiki-kopf (min-width: 560px) {" in css
    # F19: kein „＋“, „Symbol ändern“ im Menü der Seite.
    code = re.sub(r"/\*.*?\*/", "", wiki, flags=re.S)
    assert "＋" not in code
    assert '${p.can_edit ? `<button type="button" data-a="icon">Symbol ändern</button>` : ""}' in wiki
    assert 'if (a === "icon") return iconDialog(p.id, p.icon || "");' in wiki
    # F20: Zustand mit Rand und fett, nicht rot; „Neue Seite“ grau nur neben einem roten Knopf.
    # Seit Phase 6 (F16) über die gemeinsame Auswahlregel (weiß, Rand in Anthrazit, „✓“, fett); hier nur die Randbreite.
    assert ".mode-toggle button.on {" not in css and ".mode-toggle button { --auswahl-breite: 2px;" in css
    assert 'document.body.classList.contains("editing")' not in wiki[wiki.index("if (neueSeiteKnopf) {"):][:900]
    # F59: Server und Client.
    api = lies("app/api_wiki.py")
    assert 'SCHREIBT = ("schreiben", "abgeben")' in api and '"eigen": schreiber["user_id"] == uid' in api
    assert 'S.confirm("Du bearbeitest auf einem anderen Gerät – hier weitermachen?", "Hier weitermachen"' in wiki
    assert 'if (wunsch === "schreiben" && d.modus === "abgeben") { abgeben(p); return d; }' in wiki
    # Lesemodus 1024–1180: „Inhalt“ in der Pfadzeile.
    assert 'MD.inhaltEinrichten(shell, ["#wiki-inhalt-knopf", ".lese-inhalt-knopf"], tocEl);' in pub
    assert "@media (min-width: 1024px) and (max-width: 1180px) {" in css
    # Übung: das Menü heißt, wie es dasteht.
    uebung = lies("app/static/js/uebung/wiki.js")
    assert 'const mehrWort = () => (sichtbar($("#pg-more .kopf-wort")) ? "Mehr" : "⋯");' in uebung
    assert "im Menü „⋯“. Tippe darauf." not in uebung.replace("über dem Seitenbaum", "")
    print("Statisch bestanden.")


# --- 2. Schnittstelle --------------------------------------------------------------------------------------------------

def test_schnittstelle():
    from mat_welt import make_app
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = app.test_client()
        assert adm.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        zweit = app.test_client()          # dieselbe Person auf einem zweiten Gerät
        assert zweit.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        r = adm.post("/api/admin/users", json={"email": "fremd@example.org", "password": "passwort1", "name": "Fremd Platzhalter",
                                               "rechte": {"wiki": 3}})
        assert r.status_code == 201, r.get_json()
        fremd = app.test_client()
        assert fremd.post("/api/auth/login", json={"email": "fremd@example.org", "password": "passwort1"}).status_code == 200
        p = adm.post("/api/wiki/pages", json={"title": "Platzhalter Übergabe", "content": "# Platzhalter Übergabe\n\nText"}).json["page"]

        def puls(c, reiter, modus, **rest):
            r = c.post("/api/wiki/praesenz", json={"reiter": reiter, "page_id": p["id"], "modus": modus, **rest})
            assert r.status_code == 200, r.get_json()
            return r.json

        # F48: keine Kachel „wiki“; die Abschnitte bleiben.
        d = adm.get("/api/start").json
        assert "wiki" not in [k["modul"] for k in d["kacheln"]] and [a["title"] for a in d["abschnitte"]] == ["Platzhalter Übergabe"]
        # F59: Gerät A schreibt; Gerät B (dieselbe Person) sieht den Schreiber als „eigen“.
        assert puls(adm, "geraet-a-0001", "schreiben")["modus"] == "schreiben"
        b = puls(zweit, "geraet-b-0001", "lesen")
        assert b["schreiber"]["eigen"] is True and b["uebergabe"] is False and b["andere"] == [], b
        # Ein fremdes Konto sieht ihn nicht als eigen und kann nicht übernehmen.
        f = puls(fremd, "geraet-f-0001", "schreiben", uebernehmen=True)
        assert f["modus"] == "lesen" and f["schreiber"]["eigen"] is False and f["uebergabe"] is False, f
        assert puls(adm, "geraet-a-0001", "schreiben")["modus"] == "schreiben"
        # Ohne „uebernehmen“ bleibt es beim Lesen; mit „uebernehmen“ soll A abgeben, B wartet (uebergabe).
        assert puls(zweit, "geraet-b-0001", "schreiben")["modus"] == "lesen"
        b = puls(zweit, "geraet-b-0001", "schreiben", uebernehmen=True)
        assert b["modus"] == "lesen" and b["uebergabe"] is True and b["schreiber"]["eigen"] is True, b
        # A erfährt es beim nächsten Herzschlag und hält den Platz, bis es gesichert hat; B wartet weiter.
        assert puls(adm, "geraet-a-0001", "schreiben")["modus"] == "abgeben"
        assert puls(adm, "geraet-a-0001", "schreiben")["modus"] == "abgeben"
        b = puls(zweit, "geraet-b-0001", "schreiben")
        assert b["modus"] == "lesen" and b["uebergabe"] is True, b
        # Inzwischen sichert A – das Speichern geht weiter durch (nichts geht verloren).
        r = adm.put(f"/api/wiki/pages/{p['id']}", json={"title": "Platzhalter Übergabe", "content": "# Platzhalter Übergabe\n\nNeu von A",
                                                         "format": "markdown", "base_version": p["version"]})
        assert r.status_code == 200, r.get_json()
        # Der Fremde bekommt den Platz in der Übergabe nicht.
        assert puls(fremd, "geraet-f-0001", "schreiben")["modus"] == "lesen"
        # A meldet sich als Leser – erst jetzt bekommt B den Platz, mit der eben gesicherten Fassung.
        assert puls(adm, "geraet-a-0001", "lesen")["modus"] == "lesen"
        b = puls(zweit, "geraet-b-0001", "schreiben")
        assert b["modus"] == "schreiben" and b["version"] == r.json["page"]["version"], b
        a = puls(adm, "geraet-a-0001", "lesen")
        assert a["schreiber"]["eigen"] is True, a
        # Hängt die Abgabe länger als PRAESENZ_TTL_SEK, ist der Platz weg wie bei einem Reiter ohne Meldung.
        assert puls(zweit, "geraet-b-0001", "lesen")["modus"] == "lesen"
        assert puls(adm, "geraet-a-0001", "schreiben")["modus"] == "schreiben"
        assert puls(zweit, "geraet-b-0001", "schreiben", uebernehmen=True)["uebergabe"] is True
        with app.app_context():
            from app import db
            db.execute("UPDATE wiki_praesenz SET seit = '2000-01-01T00:00:00+00:00' WHERE reiter = 'geraet-a-0001'")
        assert puls(adm, "geraet-a-0001", "schreiben")["modus"] == "lesen"
        assert puls(zweit, "geraet-b-0001", "schreiben")["modus"] == "schreiben"
    print("Schnittstelle bestanden.")


# --- 3. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def fehlerfrei(s, wo):
    s.sammeln()
    assert not s.fehler, (wo, s.fehler)
    assert not s.js("document.documentElement.scrollWidth > innerWidth"), (wo, "waagerechter Bildlauf")


def angebot_weg(s):
    """Das Angebot der Einführung schließen, falls es kommt – und warten, bis seine Leiste unten weg ist."""
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
    assert da(s, "!document.querySelector('#einf-nicht-jetzt') && !document.documentElement.classList.contains('fuehrung-leiste')", 5)


TREFFER = """((sel) => { const el = document.querySelector(sel); const r = el.getBoundingClientRect();
  const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { b: Math.round(r.width), h: Math.round(r.height), trifft: !!t && (t === el || el.contains(t)) }; })"""
KOPF = """(() => { const h = document.querySelector('.wiki-head');
  const sicht = (e) => e.getClientRects().length && getComputedStyle(e).display !== 'none';
  return { knoepfe: [...h.querySelectorAll('.btn-row > *')].filter(sicht).map((e) => e.id || e.className),
    worte: [...h.querySelectorAll('.kopfknopf')].filter(sicht).map((k) => [k.id, k.innerText.trim(), k.getAttribute('aria-label')]),
    mitten: [...h.querySelectorAll('.btn-row > *')].filter(sicht).filter((e) => getComputedStyle(e).position !== 'absolute')
      .map((e) => Math.round(e.getBoundingClientRect().top + e.getBoundingClientRect().height / 2)),
    hoehe: Math.round(h.getBoundingClientRect().height), pfad: h.querySelector('.krumen') ? h.querySelector('.krumen').innerText.replace(/\\s+/g, ' ').trim() : null,
    neu: document.getElementById('btn-new-page') && getComputedStyle(document.getElementById('btn-new-page')).backgroundColor }; })()"""
UMSCHALTER = """(() => { const on = document.querySelector('.mode-toggle button.on'); const st = getComputedStyle(on);
  return { text: on.textContent.trim(), hinter: st.backgroundColor, schrift: st.fontWeight, rand: st.boxShadow, gedrueckt: on.getAttribute('aria-pressed') }; })()"""


def aufbauen(u):
    """Ein Abschnitt mit Unterseite (Pfad zwei Ebenen) und eine Seite mit Bild (ohne Symbol), freigegeben samt
    Unterseiten (für den Lesemodus); Überschriften für das Inhaltsverzeichnis."""
    def seite(titel, eltern=None, inhalt=""):
        r = u.adm.post("/api/wiki/pages", json={"title": titel, "parent_id": eltern, "content": f"# {titel}\n\nPlatzhaltertext.\n\n"
                                                 f"{inhalt}## Abschnitt A\n\n{'Text. ' * 80}\n\n## Abschnitt B\n\n{'Text. ' * 80}\n\n## Abschnitt C\n\nText."})
        assert r.status_code == 201, r.get_json()
        return r.json["page"]
    p = {"abschnitt": seite("Platzhalter Abschnitt mit langem Namen")}
    p["kind"] = seite("Platzhalter Unterseite mit einem langen Titel für den Pfad", p["abschnitt"]["id"])
    with open(os.path.join(WURZEL, "app/static/uebung/karte/uebungsbild-1.jpg"), "rb") as fh:
        r = u.adm.post("/api/wiki/files", data={"file": (io.BytesIO(fh.read()), "platzhalter.jpg")},
                       headers={"X-Requested-With": "XMLHttpRequest"}, content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    p["bild"] = seite("Platzhalter Bildseite", p["abschnitt"]["id"], f"![Platzhalterbild]({r.json['url']})\n\n")
    r = u.adm.put(f"/api/wiki/pages/{p['abschnitt']['id']}/share", json={"is_public": True, "public_children": True})
    assert r.status_code == 200, r.get_json()
    return p


def kopf_rechner(u, p):
    """F18, F19, F20 am Rechner (1280, Maus): Wörter in den Kopfknöpfen, eine Zeile, Pfad mindestens mit der ersten
    Ebene; kein „＋“; „Symbol ändern“ im Menü; Umschalter ohne Rot, „Neue Seite“ rot – auch im Editor."""
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pg-more') && document.querySelector('#toc a')", 15)
        k = s.js(KOPF)
        assert k["worte"] == [["pg-comment", "Kommentieren", "Kommentieren"], ["pg-share", "Teilen", "Teilen"],
                              ["pg-toc", "Inhalt", None], ["pg-more", "Mehr", "Mehr: weitere Aktionen"]], k
        assert max(k["mitten"]) - min(k["mitten"]) <= 1 and k["hoehe"] <= 48, k
        assert k["pfad"] and k["pfad"].startswith("Platzhalter Abschnitt"), k
        assert k["neu"] == ROT, k
        u_ = s.js(UMSCHALTER)
        assert u_["text"] == "Lesen" and u_["hinter"] == "rgb(255, 255, 255)" and u_["schrift"] == "700", u_
        assert "inset" in u_["rand"] and u_["gedrueckt"] == "true", u_
        # F19: kein Symbol – nichts vor dem Titel; „Symbol ändern“ im Menü öffnet den Dialog.
        assert s.js("document.getElementById('pg-icon')") is None
        assert s.js("document.querySelector('.seitentitel-zeile').firstElementChild.tagName") == "H1"
        assert s.klick("#pg-more") is None
        assert da(s, "document.querySelector('.menue-schwebend button[data-a=\"icon\"]')")
        assert s.js("document.querySelector('.menue-schwebend button[data-a=\"icon\"]').textContent") == "Symbol ändern"
        s.js("document.querySelector('.menue-schwebend button[data-a=\"icon\"]').click(); true")
        assert da(s, "document.querySelector('dialog[open] #em-input')")
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')")
        fehlerfrei(s, "Kopf 1280")
        # Editor: „Bearbeiten“ als Zustand, „Neue Seite“ bleibt rot, die Kopfzeile behält die Knöpfe mit Wort.
        s.js("document.getElementById('pg-edit').click(); true")
        assert da(s, "document.body.classList.contains('editing') && document.querySelector('#ed-more')", 15)
        u_ = s.js(UMSCHALTER)
        assert u_["text"] == "Bearbeiten" and u_["hinter"] == "rgb(255, 255, 255)" and u_["schrift"] == "700", u_
        k = s.js(KOPF)
        assert k["neu"] == ROT, k
        assert [w[:2] for w in k["worte"]] == [["pg-toc", "Inhalt"], ["ed-more", "Mehr"]], k
        assert s.klick("#ed-read") is None
        assert da(s, "!document.body.classList.contains('editing') && document.querySelector('#pg-more')", 15)
        fehlerfrei(s, "Editor 1280")
    finally:
        s.schliessen()


def kopf_telefon(u, p):
    """F18 am Telefon: Zeichen statt Wörter, 44 px, eine Zeile; F20 auch hier ohne Rot. Seit Plan Phase 6 (F24) steht
    über einem Artikel am Telefon keine Artikel-Leiste mehr – „⋯“ steht in der Suchzeile (tests/test_plan_p6_kopf.py);
    die Kopfzeile mit Zeichen hat dort noch der Editor."""
    s = u.seite("wikiverwaltung", 360, 780, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#pg-more') && document.querySelector('#wiki-mehr').offsetWidth", 15)
        assert not s.js("document.querySelector('#wiki-content > .wiki-head').getClientRects().length"), "Artikel-Leiste steht"
        assert s.js("!!document.querySelector('#wiki-mehr use[href=\"#sym-mehr\"]')")   # Zeichen „mehr“ statt „⋯“ (DS-04)
        t = s.js(f"({TREFFER})('#wiki-mehr')")
        assert t["b"] >= 44 and t["h"] >= 44 and t["trifft"], t
        fehlerfrei(s, "Kopf 360")
        # Editor: die Kopfzeile mit Zeichen, 44 px, eine Zeile; der Umschalter ohne Rot.
        s.js("document.getElementById('wiki-mehr').click(); true")
        assert da(s, "document.querySelector('.menue-schwebend [data-a=\"edit\"]')")
        s.js("document.querySelector('.menue-schwebend [data-a=\"edit\"]').click(); true")
        assert da(s, "document.body.classList.contains('editing') && document.querySelector('#ed-more')", 15)
        k = s.js(KOPF)
        # Nur die gezeichneten Zeichen „menue“ und „mehr“ (DS-04, kein Text), der Name steht in aria-label.
        assert k["worte"] == [["pg-baum", "", "Seiten"], ["ed-more", "", "Mehr: weitere Werkzeuge"]], k
        assert max(k["mitten"]) - min(k["mitten"]) <= 2, k
        # Bis 360 px steht der Speicherstand als Zeichen an „⋯“ statt in der Zeile (UI/UX-Audit WI-03, Dezember 2026).
        assert s.js("getComputedStyle(document.querySelector('#ed-status')).position") == "absolute"
        for sel in ("#ed-more", "#ed-read", ".mode-toggle button.on"):
            t = s.js(f"({TREFFER})({json.dumps(sel)})")
            assert t["b"] >= 44 and t["h"] >= 44 and t["trifft"], (sel, t)
        assert s.js(UMSCHALTER)["hinter"] == "rgb(255, 255, 255)"
        assert s.klick("#ed-read") is None
        assert da(s, "!document.body.classList.contains('editing') && document.querySelector('#wiki-mehr').offsetWidth", 15)
        fehlerfrei(s, "Editor 360")
    finally:
        s.schliessen()


LEUCHTKASTEN = """(() => { const b = document.querySelector('.md-lightbox'); if (!b) return null; const i = b.querySelector('img');
  const r = i.getBoundingClientRect(), h = b.querySelector('.md-lightbox-hinweis');
  return { gross: b.classList.contains('gross'), breite: Math.round(r.width), links: Math.round(r.left), tr: i.style.transform,
           hinweis: h.textContent, sichtbar: getComputedStyle(h).opacity, grund: getComputedStyle(b).backgroundColor }; })()"""


def leuchtkasten(u, p):
    """F17 am Telefon (Touch): Doppeltipp zoomt und zurück, zwei Finger zoomen, vergrößert verschiebt ein Finger; ein
    Tipp daneben schließt. Am Rechner: Doppelklick, „+“, „0“, Esc."""
    s = u.seite("wikiverwaltung", 390, 844, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['bild']['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#article img.zoomable') && document.querySelector('#article img.zoomable').complete", 15)
        assert s.klick("#article img.zoomable") is None
        assert da(s, "document.querySelector('.md-lightbox img') && document.querySelector('.md-lightbox img').complete")
        z = s.js(LEUCHTKASTEN)
        assert not z["gross"] and z["hinweis"] == "Zum Vergrößern doppelt tippen oder mit zwei Fingern ziehen" and z["sichtbar"] == "1", z
        assert z["grund"] == "rgba(60, 60, 59, 0.96)", z
        breite = z["breite"]

        def tipp(x, y):
            s.b.rufen("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y, "id": 1}])
            s.b.rufen("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        tipp(195, 422)
        s.b.warten(0.1)
        tipp(195, 422)
        assert da(s, "document.querySelector('.md-lightbox.gross')")
        s.b.warten(0.3)                          # die Bewegung (.weich) ausklingen lassen
        z = s.js(LEUCHTKASTEN)
        assert z["breite"] >= 2 * breite and z["sichtbar"] == "0", z
        links = z["links"]
        s.b.rufen("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": 150, "y": 400, "id": 1}])
        for i in range(1, 6):
            s.b.rufen("Input.dispatchTouchEvent", type="touchMove", touchPoints=[{"x": 150 + 20 * i, "y": 400, "id": 1}])
        s.b.rufen("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        assert da(s, f"(() => {{ const z = {LEUCHTKASTEN}; return z && z.links > {links} + 50; }})()"), s.js(LEUCHTKASTEN)
        assert s.js("!!document.querySelector('.md-lightbox')"), "Verschieben schloss den Kasten"
        tipp(195, 422)
        s.b.warten(0.1)
        tipp(195, 422)
        assert da(s, "document.querySelector('.md-lightbox') && !document.querySelector('.md-lightbox.gross')")
        # Zwei Finger auseinander: vergrößert, der Kasten bleibt offen.
        s.b.rufen("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": 170, "y": 420, "id": 1}, {"x": 220, "y": 420, "id": 2}])
        for i in range(1, 6):
            s.b.rufen("Input.dispatchTouchEvent", type="touchMove", touchPoints=[{"x": 170 - 15 * i, "y": 420, "id": 1},
                                                                                 {"x": 220 + 15 * i, "y": 420, "id": 2}])
        s.b.rufen("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        assert da(s, "document.querySelector('.md-lightbox.gross')"), s.js(LEUCHTKASTEN)
        t = s.js("(" + TREFFER + ")('.md-lightbox-close')")
        assert t["b"] >= 44 and t["h"] >= 44 and t["trifft"], t
        assert s.klick(".md-lightbox-close") is None
        assert da(s, "!document.querySelector('.md-lightbox')")
        fehlerfrei(s, "Leuchtkasten 390")
    finally:
        s.schliessen()
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['bild']['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#article img.zoomable') && document.querySelector('#article img.zoomable').complete", 15)
        assert s.klick("#article img.zoomable") is None
        assert da(s, "document.querySelector('.md-lightbox img') && document.querySelector('.md-lightbox img').complete")
        assert s.js(LEUCHTKASTEN)["hinweis"] == "Zum Vergrößern doppelklicken oder + drücken"
        assert s.js("document.activeElement.className") == "md-lightbox-close"
        m = s.js("(() => { const r = document.querySelector('.md-lightbox img').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        for n in (1, 2):
            for art in ("mousePressed", "mouseReleased"):
                s.b.rufen("Input.dispatchMouseEvent", type=art, x=m[0], y=m[1], button="left", clickCount=n)
        assert da(s, "document.querySelector('.md-lightbox.gross')"), s.js(LEUCHTKASTEN)
        s.taste("0", "Digit0", 48)
        assert da(s, "document.querySelector('.md-lightbox') && !document.querySelector('.md-lightbox.gross')")
        s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="+", text="+")
        s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="+")
        assert da(s, "document.querySelector('.md-lightbox.gross')")
        s.taste()
        assert da(s, "!document.querySelector('.md-lightbox')")
        fehlerfrei(s, "Leuchtkasten 1280")
    finally:
        s.schliessen()


def zweites_geraet(u, p):
    """F59: Dieselbe Person (Wiki-Verwaltung) hat die Seite am Rechner im Editor offen und schreibt; am Telefon sagt
    „Bearbeiten“ nicht ihren Namen, sondern fragt, ob es hier weitergehen soll. Danach ist der Rechner im Lesen (mit
    gespeichertem Text) und das Telefon im Editor – mit diesem Text."""
    a = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    b = u.seite("wikiverwaltung", 390, 844, True, angebot=False)
    try:
        a.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
        angebot_weg(a)
        assert da(a, "document.querySelector('#pg-edit')", 15)
        a.js("document.getElementById('pg-edit').click(); true")
        assert da(a, "document.body.classList.contains('editing') && document.querySelector('.toastui-editor-ww-container .ProseMirror')", 20)
        a.js("""(() => { const pm = document.querySelector('.toastui-editor-ww-container .ProseMirror'); const p = pm.querySelector('p');
          pm.focus(); const r = document.createRange(); r.selectNodeContents(p); r.collapse(false);
          const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); return true; })()""")
        a.b.rufen("Input.insertText", text=" Platzhalter vom Rechner")
        assert da(a, "/Ungespeichert|Speichert|Gespeichert/.test(document.getElementById('ed-status').textContent)", 5)
        b.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
        angebot_weg(b)
        assert da(b, "document.querySelector('#pg-edit') && document.getElementById('pg-edit').getAttribute('aria-label')", 15)
        k = b.js("""(() => { const ed = document.getElementById('pg-edit'), m = document.getElementById('pg-praesenz');
          return { frei: !ed.disabled, text: ed.innerText.trim(), name: ed.getAttribute('aria-label'),
                   marke: m && [m.textContent, getComputedStyle(m).display] }; })()""")
        assert k == {"frei": True, "text": "Bearbeiten", "name": "Bearbeiten – du bearbeitest auf einem anderen Gerät",
                     "marke": ["Du bearbeitest auf einem anderen Gerät", "none"]}, k
        # Am Telefon steht „Bearbeiten“ im Menü „⋯“ der Suchzeile (Plan Phase 6, F24) – frei, ohne Marke.
        assert not b.js("document.getElementById('wiki-mehr').classList.contains('schreibt')")
        assert b.klick("#wiki-mehr") is None
        assert da(b, "document.querySelector('.menue-schwebend [data-a=\"edit\"]') && document.activeElement.closest('.menue-schwebend')")
        assert b.js("document.querySelector('.menue-schwebend [data-a=\"edit\"]').getAttribute('aria-disabled')") is None
        assert b.klick(".menue-schwebend [data-a=\"edit\"]") is None
        assert da(b, "document.querySelector('dialog[open] #c-ok')")
        assert b.js("document.getElementById('c-titel').textContent") == "Du bearbeitest auf einem anderen Gerät – hier weitermachen?"
        assert b.js("document.querySelector('dialog[open] #c-ok').textContent.trim()") == "Hier weitermachen"
        b.js("document.querySelector('dialog[open] #c-ok').click(); true")
        # Der Rechner gibt mit seinem nächsten Herzschlag ab (höchstens 15 s), das Telefon folgt.
        assert da(a, "!document.body.classList.contains('editing') && document.querySelector('#article')", 25), "Rechner gibt nicht ab"
        assert "hier ist alles gespeichert" in a.js("document.getElementById('toast').textContent")
        assert da(b, "document.body.classList.contains('editing') && document.querySelector('.toastui-editor-ww-container .ProseMirror')", 25)
        assert da(b, "document.querySelector('.toastui-editor-ww-container .ProseMirror').innerText.includes('Platzhalter vom Rechner')", 5)
        # Der Rechner sieht jetzt die eigene Person auf dem anderen Gerät – „Bearbeiten“ bleibt frei.
        assert da(a, "document.getElementById('pg-praesenz') && document.getElementById('pg-praesenz').textContent === 'Du bearbeitest auf einem anderen Gerät'", 20)
        assert a.js("document.getElementById('pg-edit').disabled") is False
        fehlerfrei(a, "Rechner nach der Abgabe")
        fehlerfrei(b, "Telefon im Editor")
        assert b.klick("#ed-read") is None
        assert da(b, "!document.body.classList.contains('editing')", 15)
    finally:
        a.schliessen()
        b.schliessen()


def lesemodus(u, p):
    """F39/F52 am Telefon; zwischen 1024 und 1180 px „Inhalt“ in der Pfadzeile (Schublade von rechts)."""
    s = u.seite("pruefer", 390, 844, True, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('.wiki-head .krume-text')", 15)
        k = s.js("""(() => { const t = document.querySelector('.wiki-head .krume-text');
          return { ueber: t.scrollWidth > t.clientWidth, ende: getComputedStyle(t).textOverflow, stand: document.querySelector('.autorzeile').innerText,
                   knopf: getComputedStyle(document.querySelector('.lese-inhalt-knopf')).display }; })()""")
        assert k["ueber"] and k["ende"] == "ellipsis" and k["knopf"] == "none", k
        assert re.fullmatch(r"Stand \d\d\.\d\d\.\d{4}", k["stand"]), k
        fehlerfrei(s, "Lesemodus 390")
    finally:
        s.schliessen()
    for breite, touch in ((1100, False), (1024, True)):
        s = u.seite("pruefer", breite, 800, touch, angebot=False)
        try:
            s.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelector('.lese-inhalt-knopf:not(.hidden)')", 15), breite
            t = s.js(f"({TREFFER})('.lese-inhalt-knopf')")
            assert t["trifft"] and t["h"] >= (44 if touch else 24), (breite, t)
            assert s.js("getComputedStyle(document.getElementById('wiki-inhalt-knopf')).display") == "none"
            assert s.klick(".lese-inhalt-knopf") is None
            assert da(s, "document.querySelector('#wiki-inhalt.open') && document.querySelector('.lese-inhalt-knopf').getAttribute('aria-expanded') === 'true'")
            s.b.warten(0.4)                     # die Schublade gleitet herein
            lage = s.js("(() => { const r = document.getElementById('wiki-inhalt').getBoundingClientRect();"
                        " return [Math.round(r.right), Math.round(r.width), document.documentElement.clientWidth]; })()")
            assert lage[0] == lage[2] and lage[1] == 360, (breite, lage)            # am rechten Rand (ohne Rollbalken)
            s.taste()
            assert da(s, "!document.querySelector('#wiki-inhalt.open') && document.activeElement.classList.contains('lese-inhalt-knopf')"), breite
            fehlerfrei(s, f"Lesemodus {breite}")
        finally:
            s.schliessen()
    # Ab 1181 px steht die Gliederung in der Spur – kein Knopf.
    s = u.seite("pruefer", 1280, 800, False, angebot=False)
    try:
        s.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelector('#toc a')", 15)
        assert s.js("getComputedStyle(document.querySelector('.lese-inhalt-knopf')).display") == "none"
        fehlerfrei(s, "Lesemodus 1280")
    finally:
        s.schliessen()


def uebersicht_und_start(u, p):
    """F50/F51 auf der Übersicht; Startseite: kurzer Platzhalter am schmalen Feld, keine Kachel der Strömipedia, das Modul
    unter „Zu erledigen“ nur bei mehreren Modulen."""
    s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
    try:
        for titel in ("Platzhalter Zwei", "Platzhalter Drei", "Platzhalter Vier"):
            assert u.adm.post("/api/wiki/pages", json={"title": titel, "content": f"# {titel}"}).status_code == 201
        s.oeffnen(f"/stroemipedia/{p['kind']['slug']}", warten=0.5)
        s.oeffnen("/stroemipedia", warten=0.5)
        angebot_weg(s)
        assert da(s, "document.querySelectorAll('.wiki-karte').length === 4 && document.querySelector('#home-recent h2')", 15)
        lage = s.js("[...document.querySelectorAll('.wiki-karte')].map((k) => [Math.round(k.getBoundingClientRect().left), Math.round(k.getBoundingClientRect().top)])")
        reihen = {}
        for x, y in lage:
            reihen.setdefault(y, []).append(x)
        assert len(reihen) == 2 and min(list(reihen.values())[1]) == min(list(reihen.values())[0]), lage   # links bündig
        z = s.js("""[...document.querySelectorAll('#home-recent section')].map((sec) => [sec.querySelector('h2').textContent,
          sec.classList.contains('start-liste'), [...sec.querySelectorAll('li a')].map((a) => [a.querySelector('.start-titel').textContent,
          !!a.querySelector('.start-meta time')])])""")
        assert [x[0] for x in z] == ["Zuletzt besucht", "Zuletzt geändert"] and all(x[1] for x in z), z
        assert z[0][2][0] == [p["kind"]["title"], True], z
        fehlerfrei(s, "Übersicht 1280")
    finally:
        s.schliessen()
    # Zwei Module unter „Zu erledigen“ (Riegenkarten und Leitstelle): Leitung des Übungslehrgangs, dazu Plattform-Verwaltung
    # mit einer offenen Kontoanfrage.
    lg = u.sql("SELECT id FROM pruef_lehrgaenge WHERE titel = 'Übung Platzhalter'")[0]["id"]
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lg}/leistungen", json={"bezeichnung": "Platzhalter Leistung"})
    assert r.status_code == 201, r.get_json()
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lg}/teilnehmer", json={"name": "Platzhalter", "vorname": "P"})
    assert r.status_code == 201, r.get_json()
    for breite, touch, mehrere in ((360, True, False), (1280, False, True)):
        if mehrere:
            assert u.adm.put(f"/api/admin/users/{u.ids['leitung']}", json={"rechte": {"verwaltung": 3}}).status_code == 200
            u.sql("INSERT INTO users (email, password_hash, name, active, status, created_at) VALUES "
                  "('anfrage@example.org', 'x', 'Anfrage Platzhalter', 0, 'pending', '2026-11-01T10:00:00+00:00')")
        s = u.seite("leitung", breite, 844, touch, angebot=False)
        try:
            s.oeffnen("/", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelector('.start-erledigen li')", 15)
            d = s.js("""(() => { const f = document.querySelector('.start-suche input');
              return { platzhalter: f.placeholder, name: f.getAttribute('aria-label'),
                       module: [...document.querySelectorAll('.start-erledigen li')].map((li) => (li.querySelector('.start-modul') || {}).textContent || null),
                       kacheln: [...document.querySelectorAll('.start-kacheln > li')].map((li) => li.querySelector('h2, .start-modulname').textContent),
                       h2: [...document.querySelectorAll('main h2')].map((h) => h.textContent) }; })()""")
            assert d["name"] == "Strömipedia durchsuchen" and "Strömipedia" not in d["kacheln"], d
            assert d["h2"].count("Strömipedia") == 1, d
            if mehrere:
                assert d["platzhalter"] == "Strömipedia durchsuchen …" and d["module"] == ["Leitstelle", "Riegenkarten"], d
            else:
                assert d["platzhalter"] == "Strömipedia" and d["module"] == [None], d
            fehlerfrei(s, f"Startseite {breite}")
        finally:
            s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        p = aufbauen(u)
        kopf_rechner(u, p)
        print("Artikelkopf am Rechner bestanden.")
        kopf_telefon(u, p)
        print("Artikelkopf am Telefon bestanden.")
        leuchtkasten(u, p)
        print("Leuchtkasten bestanden.")
        lesemodus(u, p)
        print("Lesemodus bestanden.")
        zweites_geraet(u, p)
        print("Zweites Gerät bestanden.")
        uebersicht_und_start(u, p)
        print("Übersicht und Startseite bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_schnittstelle()
    t0 = time.time()
    test_browser()
    print(json.dumps({"ok": True, "browser_s": round(time.time() - t0)}))
