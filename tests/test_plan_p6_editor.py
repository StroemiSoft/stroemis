"""Plan Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „editor“ – Strömipedia: Editor, Bilderliste, Überschriften:
python tests/test_plan_p6_editor.py  oder  pytest tests/test_plan_p6_editor.py

B1   Der Editor hält den Tastaturfokus nicht mehr fest: Esc im Text setzt den Fokus auf „Lesen“ (neue Seite: „Anlegen“),
     von dort geht es mit Tab weiter. Steht noch ein Menü am Text (Formatleiste, Blockmenü), schließt das erste Esc nur
     das. Tab rückt in Listen weiter ein; außerhalb von Listen und Tabellen führt Tab aus dem Text, Umschalt+Tab hinein
     (UI/UX-Audit L4-03, Dezember 2026). Der Weg steht im Menü „Mehr“ („Text verlassen, weiter mit Tab – Esc“) und als
     Beschreibung der Schreibfläche für Vorleseprogramme.

B15  Enter auf „Bearbeiten“: Der Fokus steht danach auf dem gedrückten Umschalter „Bearbeiten“ im Editorkopf (vorher auf
     body), auf dem Rückweg auf „Lesen“ der Leseansicht.
F11  Die Rückfragen beim Verlassen des Editors („Neue Seite verwerfen?“ …) sind Dialoge der Anwendung (S.confirm, Gegenstand
     im Titel, „Weiter bearbeiten“ / „Verwerfen“) statt window.confirm – beim Klick im Seitenbaum und bei „Zurück“.
B11  „Angaben zur Seite“ im Editor (mit C15): am Finger 44 × 44 px (vorher 44 × 28 – toastui-editor.css setzt jedem Knopf
     der Schreibfläche 28 px Höhe), mit der Maus wieder ein Kreis von 22 px.

Zusatz 1  Bildbeschreibung direkt in der Liste „Bilder ohne Beschreibung“: an jeder Kachel Feld „Beschreibung“, Häkchen
     „Schmuckbild – ohne Beschreibung“ und „Speichern“. PUT /api/wiki/pages/<id>/bildbeschreibung schreibt den
     Alternativtext des n-ten Bildes: Rechte wie Bearbeiten, nur bei unveränderter Fassung (409, die Liste lädt neu), nicht
     solange jemand die Seite bearbeitet (423 mit Namen), Eintrag im Verlauf (ein Aufruf der Liste = eine Fassung je
     Seite), kein Dateiname als Beschreibung. Die Marke bleibt ![Schmuckbild](…), der Sprung an die Stelle bleibt.

Zusatz 2  Eine h1 je Seite (Audit A13): „Überschrift 1“ steht in „Umwandeln in …“ und im „/“-Menü nur noch in der
     Titelzeile. Leseansicht, Lesemodus und das Verzeichnis einer Seite ohne Text nehmen die erste Überschrift 1, die dem
     Titel gleicht, heraus – auch wenn ein Block über ihr steht – und geben jede weitere als h2 aus (Inhaltsverzeichnis
     entsprechend); der gespeicherte Text bleibt.

1. Statisch. 2. Schnittstelle (Test-Client). 3. Browser (Chromium über tests/einfuehrung_browser.Umgebung, 1280 × 900 Maus,
390 × 800 und 360 × 780 Touch). Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"X-Requested-With": "XMLHttpRequest"}
TEXT = ("# Platzhalter Text\n\nPlatzhalter Absatz eins.\n\n- Platzhalter Punkt eins\n- Platzhalter Punkt zwei\n\n"
        "## Platzhalter Abschnitt\n\nPlatzhalter Absatz zwei.\n")


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def abschnitt(text, anfang, ende):
    i = text.index(anfang)
    return text[i:text.index(ende, i + len(anfang))]


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    wiki, doku = lies("app/static/js/wiki.js"), lies("docs/Editor - Bedienung und Kuerzel.md")
    # B1: Esc im Text – erst das offene Menü, dann hinaus; Ziel „Lesen“ bzw. „Anlegen“; der Hinweis an drei Stellen.
    tasten = abschnitt(wiki, '    root.addEventListener("keydown", (e) => {', "      if (!ed.isWysiwygMode()) return;")
    for teil in ('if (e.key === "Escape" && !slash && !e.isComposing && !e.ctrlKey && !e.metaKey && !e.altKey && !e.shiftKey) {',
                 'if (!bubble.classList.contains("hidden") || !ctx.classList.contains("hidden")) { hideBubble(); return; }',
                 "if (state.editorHinaus) { e.preventDefault(); state.editorHinaus(); }"):
        assert teil in tasten, teil
    assert 'const editorHinaus = () => { const ziel = $("#ed-read") || $("#ed-save"); if (ziel) ziel.focus(); };' in wiki
    assert "editorCleanup.push(() => { state.editorHinaus = null; });" in wiki
    assert '<button type="button" data-a="hinaus">Text verlassen, weiter mit Tab <span class="muted small">Esc</span></button>' in wiki
    assert 'else if (b.dataset.a === "hinaus") editorHinaus();' in wiki
    assert ('<span class="nur-vorlesen" id="ed-tastenhinweis">Esc verlässt den Text und führt zu „${isNew ? "Anlegen" : "Lesen"}“.</span>'
            in wiki)
    assert 'el.setAttribute("aria-describedby", "ed-tastenhinweis")' in wiki
    assert "| `Esc` | den Text verlassen:" in doku
    # B15: Der Fokus folgt dem Umschalter in den Editorkopf.
    # (seit F24 auch von „⋯“ in der Suchzeile aus, über das am Telefon „Bearbeiten“ läuft)
    assert ('const vomUmschalter = !!(document.activeElement && ((content.contains(document.activeElement)\n'
            '      && document.activeElement.closest(".mode-toggle")) || document.activeElement === zeilenMehr));') in wiki
    assert ('if (vomUmschalter) { const an = content.querySelector(".mode-toggle button.on"); if (an) an.focus({ preventScroll: true }); }'
            in wiki)
    # F11: keine Rückfrage des Browsers mehr im Skript der Strömipedia; eine Stelle fragt, die Aufrufer geben ihren Schritt mit.
    assert "window.confirm" not in wiki.replace("vorher window.confirm des Browsers", "")
    verlassen = abschnitt(wiki, "  function leaveEditor(weiter) {", "  function destroyEditor() {")
    for teil in ('["Neue Seite verwerfen?", "Die Seite ist noch nicht angelegt – deine Eingaben gehen verloren.", "Verwerfen"]',
                 '["Ungespeicherte Änderungen verwerfen?", "", "Verwerfen"]',
                 'S.confirm(frage[1], frage[2], "Weiter bearbeiten", { titel: frage[0] }).then((ja) => {',
                 "try { weiter(); } finally { verlassenBestaetigt = false; }"):
        assert teil in verlassen, teil
    for teil in ("if (!leaveEditor(() => navigate(ziel, push))) return;", "if (!leaveEditor(() => sucheOeffnen(q))) return;",
                 "const leer = () => { if (leaveEditor(leer)) openEditor({ parent_id: parentId }); };",
                 "if (!leaveEditor(weiter)) { los.disabled = false; return; }",
                 "if (!leaveEditor(lesen)) return;",
                 "if (!verlassenFragt()) { leaveEditor(); return ansichtAusAdresse(); }",
                 'if (location.pathname + location.search + location.hash !== gemeint) history.pushState(null, "", gemeint);'):
        assert teil in wiki, teil
    # B11/C15: die Höhe des Rundknopfs in der Schreibfläche – Touch-Regel nur unter pointer: coarse.
    css = lies("app/static/css/app.css")
    assert ".toastui-editor-contents .autorzeile .rundknopf { height: 22px; }" in css
    assert "@media (pointer: coarse) { .toastui-editor-contents .autorzeile .rundknopf { height: 44px; } }" in css
    # Zusatz 1: Feld, Häkchen und „Speichern“ je Kachel; eine Schnittstelle, die prüft, bevor sie schreibt.
    py = lies("app/api_wiki.py")
    liste = abschnitt(wiki, "  async function zeigeBilderliste() {", "  /* „Zuletzt besucht“ und „Zuletzt geändert“")
    for teil in ('<form class="bild-eintrag" novalidate>', '<label for="${id}">Beschreibung<span class="nur-vorlesen"> für Bild ${b.nr}</span></label>',
                 '<label class="inline"><input type="checkbox"> Schmuckbild – ohne Beschreibung</label>',
                 '<button class="btn secondary small" type="submit">Speichern<span class="nur-vorlesen">: Bild ${b.nr}</span></button>',
                 'api(`/api/wiki/pages/${pid}/bildbeschreibung`, { method: "PUT",',
                 "if (e.daten && e.daten.neu_laden) { toast(e.message, true); return zeigeBilderliste(); }",
                 "return S.fehlschlag(knopf, e, feld);", 'href="/stroemipedia/${esc(p.slug)}#bild:${b.nr}"'):
        assert teil in liste, teil
    assert "trag unter „ALT“ ein" not in wiki
    route = abschnitt(py, '@bp.put("/pages/<int:pid>/bildbeschreibung")', '@bp.post("/pages")')
    for teil in ("if not (can_edit(p) and can_read(p)):", "return jsonify(error=BILD_KONFLIKT, neu_laden=True), 409",
                 "_praesenz_aufraeumen(ts)", "), 423", "WHERE id = ? AND version = ?",
                 '_revision(pid, p["title"], inhalt, p["format"], uid, ts, sitzung=_sitzung(d))'):
        assert teil in route, teil
    assert "notify_watchers" not in route
    for regel in (".bilderliste > li { display: flex; flex-direction: column;", ".bild-eintrag { display: flex; flex-direction: column;",
                  "@media (pointer: coarse) { .bild-eintrag > label.inline { min-height: 44px; } }"):
        assert regel in css, regel
    # Zusatz 2: eine Stelle nimmt die Titelzeile heraus und stuft weitere h1 herab; der Editor bietet h1 nur in der Titelzeile.
    md, pub = lies("app/static/js/markdown.js"), lies("app/static/js/public.js")
    heraus = abschnitt(md, "  function titelzeileHeraus(root, titel) {", "\n  }\n")
    for teil in ('const alle = [...root.querySelectorAll("h1")];', "const zeile = alle.find((h) => h.textContent.trim().toLowerCase() === soll);",
                 'const h2 = document.createElement("h2");', "h.replaceWith(h2);"):
        assert teil in heraus, teil
    assert "klappTitel, titelzeileHeraus, buildToc, tocHtml," in md
    assert wiki.count("MD.titelzeileHeraus(art, p.title);") == 1 and "MD.titelzeileHeraus(div, k.title);" in wiki
    assert "MD.titelzeileHeraus(art, p.title);" in pub
    for datei in (wiki, pub):
        assert 'first.tagName === "H1"' not in datei and "s.titelzeile" not in datei
    assert '"titelzeile"' not in abschnitt(py, "def verzeichnis(pid):", "# --- Bilder ohne Beschreibung")
    for teil in ('{ t: "Überschrift 1", d: "Seitentitel – nur in der ersten Zeile", nurTitel: true, run: () => ed.exec("heading", { level: 1 }) },',
                 "const list = items.filter((it) => (!it.nurTitel || titel) && (", "else h1Wahl.remove();",
                 "return ed.isWysiwygMode() && wahl.$from.index(0) === 0 && wahl.$to.index(0) === 0;"):
        assert teil in wiki, teil
    print("Statisch bestanden.")


# --- 2. Schnittstelle ---------------------------------------------------------------------------------------------------

def png(farbe=(200, 30, 30)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (64, 40), farbe).save(buf, "PNG")
    return buf.getvalue()


def hochladen(c, name, farbe=(200, 30, 30)):
    r = c.post("/api/wiki/files", data={"file": (io.BytesIO(png(farbe)), name)}, headers=H, content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    return r.json["url"]


def liste_von(c, pid):
    d = c.get("/api/wiki/bilder-ohne-beschreibung").json
    return next((x for x in d["seiten"] if x["id"] == pid), None)


def inhalt_von(c, slug):
    return c.get(f"/api/wiki/pages/{slug}?leise=1").json["page"]


def bilder_seite(c, titel, urls):
    """Fünf Bildstellen: leer, nur Dateiname, Schmuckbild, rohes <img>, leer in einer Zeile mit Code – dazu ein Film."""
    a, b, c3, d = urls
    return seite(c, titel, f"# {titel}\n\nPlatzhalter Absatz.\n\n![]({a})\n\n![IMG_2034]({b})\n\n![Schmuckbild]({c3})\n\n"
                           f"<img src=\"{d}\" width=\"40\">\n\n![Platzhalter Film](/media/wiki/platzhalter.mp4)\n\n"
                           f"![]({a}) und `Code`\n")


def test_schnittstelle():
    from einfuehrung_browser import PASSWORT, Umgebung, mail
    with Umgebung() as u:
        r, v = u._anmelden(mail("redakteur"), PASSWORT), u._anmelden(mail("wikiverwaltung"), PASSWORT)
        m, l = u._anmelden(mail("mitglied"), PASSWORT), u._anmelden(mail("pruefer"), PASSWORT)
        urls = [hochladen(r, n) for n in ("IMG_2034.png", "Platzhalter b.png", "Platzhalter c.png", "Platzhalter d.png")]
        p = bilder_seite(r, "Platzhalter Bilder", urls)
        pid = p["id"]
        adresse = f"/api/wiki/pages/{pid}/bildbeschreibung"

        def put(c, nr, **rumpf):
            return c.put(adresse, json=dict(rumpf, nr=nr))
        fassungen = lambda: u.sql("SELECT id, sitzung, user_id FROM wiki_revisions WHERE page_id = ? ORDER BY id", (pid,))  # noqa: E731
        # Die Liste nennt die Fassung der Seite; gezählt wird jedes Bild (der Film nicht).
        offen = liste_von(r, pid)
        assert offen["version"] == p["version"] and [(b["nr"], b["art"]) for b in offen["bilder"]] == [
            (1, "leer"), (2, "dateiname"), (4, "leer"), (5, "leer")], offen
        v0, n0 = p["version"], len(fassungen())
        # Rechte wie Bearbeiten: Mitglied ohne Freigabe 403, Lesemodus 403, unbekannte Seite 404 – nichts geschrieben.
        assert put(m, 1, base_version=v0, text="Platzhalter").status_code == 403
        assert put(l, 1, base_version=v0, text="Platzhalter").status_code == 403
        assert r.put("/api/wiki/pages/999999/bildbeschreibung", json={"nr": 1, "base_version": 1, "text": "Platzhalter"}).status_code == 404
        # Eingaben: leer, zu lang, nur ein Dateiname, ein Zeichen, das die Schreibweise aufbricht.
        for rumpf, teil in (({"text": "   "}, "Bitte beschreib das Bild"), ({"text": "x" * 501}, "höchstens 500 Zeichen"),
                            ({"text": "IMG_4711"}, "nur ein Dateiname"), ({"schmuck": "ja", "text": ""}, "Bitte beschreib das Bild")):
            a = put(r, 1, **dict(rumpf, base_version=v0))
            assert a.status_code == 400 and teil in a.json["error"], (rumpf, a.get_json())
        a = put(r, 5, base_version=v0, text="Platzhalter ` offen")
        assert a.status_code == 400 and "ohne das Zeichen `" in a.json["error"], a.get_json()
        # Fassungsprüfung: andere oder fehlende Fassung, ein Bild, das es nicht gibt oder das schon beschrieben ist → 409, neu laden.
        for nr, base in ((1, v0 - 1), (1, None), (1, str(v0)), (9, v0), (3, v0), ("1", v0), (None, v0)):
            a = put(r, nr, base_version=base, text="Platzhalter")
            assert a.status_code == 409 and a.json["neu_laden"] is True and "neu geladen" in a.json["error"], (nr, base, a.get_json())
        assert inhalt_von(r, p["slug"])["version"] == v0 and len(fassungen()) == n0, "bis hier nichts geschrieben"
        # Schreibplatz: Solange jemand die Seite bearbeitet, geht es nicht – Meldung mit Namen; auch nicht neben dem eigenen Editor.
        assert v.post("/api/wiki/praesenz", json={"reiter": "reiter-verwaltung-1", "page_id": pid, "modus": "schreiben"}).json["modus"] == "schreiben"
        a = put(r, 1, base_version=v0, text="Platzhalter")
        assert a.status_code == 423 and a.json["error"].startswith("Übungskonto wikiverwaltung bearbeitet diese Seite gerade"), a.get_json()
        assert a.json["schreiber"] == "Übungskonto wikiverwaltung"
        assert v.post("/api/wiki/praesenz", json={"reiter": "reiter-verwaltung-1", "weg": True}).status_code == 200
        assert r.post("/api/wiki/praesenz", json={"reiter": "reiter-redakteur-1", "page_id": pid, "modus": "schreiben"}).json["modus"] == "schreiben"
        a = put(r, 1, base_version=v0, text="Platzhalter")
        assert a.status_code == 423 and a.json["error"].startswith("Du bearbeitest diese Seite gerade in einem anderen Fenster"), a.get_json()
        assert r.post("/api/wiki/praesenz", json={"reiter": "reiter-redakteur-1", "weg": True}).status_code == 200
        assert inhalt_von(r, p["slug"])["version"] == v0 and len(fassungen()) == n0
        # Schreiben: nur der Text zwischen den eckigen Klammern, Klammern geschützt; Fassung + 1, eine Fassung im Verlauf.
        sitzung = "platzhalter-sitzung-1"
        a = put(r, 1, base_version=v0, text="  Platzhalter [rot]\n am   Ufer ", sitzung=sitzung)
        assert a.status_code == 200 and a.json == {"ok": True, "version": v0 + 1}, a.get_json()
        seite1 = inhalt_von(r, p["slug"])
        assert f"![Platzhalter \\[rot\\] am Ufer]({urls[0]})\n\n![IMG_2034]({urls[1]})" in seite1["content"], seite1["content"]
        assert seite1["version"] == v0 + 1 and len(fassungen()) == n0 + 1 and fassungen()[-1]["sitzung"] == sitzung
        assert [b["nr"] for b in liste_von(r, pid)["bilder"]] == [2, 4, 5]
        # Die alte Fassung gilt nicht mehr; mit der neuen geht das nächste Bild – dieselbe Sitzung schreibt die Fassung fort.
        assert put(r, 2, base_version=v0, schmuck=True, sitzung=sitzung).status_code == 409
        a = put(r, 2, base_version=v0 + 1, schmuck=True, sitzung=sitzung)
        assert a.status_code == 200 and a.json["version"] == v0 + 2, a.get_json()
        assert f"![Schmuckbild]({urls[1]})" in inhalt_von(r, p["slug"])["content"] and len(fassungen()) == n0 + 1
        # Rohes <img>: das Attribut alt, geschützt; die übrigen Attribute bleiben. Ohne Sitzung eine eigene Fassung.
        a = put(r, 4, base_version=v0 + 2, text='Platzhalter "A" & <b>')
        assert a.status_code == 200, a.get_json()
        assert f'<img alt="Platzhalter &quot;A&quot; &amp; &lt;b&gt;" src="{urls[3]}" width="40">' in inhalt_von(r, p["slug"])["content"]
        assert len(fassungen()) == n0 + 2
        # Die Wiki-Verwaltung darf fremde Seiten; danach steht nichts mehr in der Liste, der Film und der Code sind unberührt.
        a = put(v, 5, base_version=v0 + 3, text="Platzhalter fünf")
        assert a.status_code == 200, a.get_json()
        ende = inhalt_von(r, p["slug"])["content"]
        assert liste_von(r, pid) is None and f"![Platzhalter fünf]({urls[0]}) und `Code`" in ende
        assert "![Platzhalter Film](/media/wiki/platzhalter.mp4)" in ende and f"![Schmuckbild]({urls[2]})" in ende
        # Die Leseansicht zählt wie der Server: Wiederherstellen der ersten Fassung bringt alle vier Bilder zurück in die Liste.
        erste = fassungen()[0]["id"]
        assert r.post(f"/api/wiki/revisions/{erste}/restore", headers=H).status_code == 200
        assert [b["nr"] for b in liste_von(r, pid)["bilder"]] == [1, 2, 4, 5]
    print("Schnittstelle bestanden.")


# --- 3. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def oeffnen(s, pfad, warten="document.querySelector('.wiki-head') && document.querySelector('#tree li')"):
    s.oeffnen(pfad, warten=0.5)
    assert da(s, warten, 15), pfad
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def taste(s, key, code, vk, mod=0, text=None):
    """Eine Taste mit Umschalt (8), Strg (2) oder Alt (1); text für Enter, damit der Browser einen Knopf auslöst."""
    for art in ("keyDown", "keyUp"):
        extra = {"text": text} if text and art == "keyDown" else {}
        s.b.rufen("Input.dispatchKeyEvent", type=art, key=key, code=code, windowsVirtualKeyCode=vk, modifiers=mod, **extra)


def enter(s):
    taste(s, "Enter", "Enter", 13, text="\r")


def tab(s, mod=0):
    taste(s, "Tab", "Tab", 9, mod)


def esc(s):
    taste(s, "Escape", "Escape", 27)


def fokus(s):
    return s.js("(() => { const a = document.activeElement; return a ? (a.id || a.className || a.tagName) + '|' + "
                "(a.textContent || '').trim().slice(0, 40) : ''; })()")


IM_TEXT = "document.activeElement && document.activeElement.classList.contains('ProseMirror')"


def fehlerfrei(s, wo, erwartet=()):
    """Keine Konsolenfehler, kein waagerechter Bildlauf. erwartet: Teile von Meldungen, die der Lauf selbst auslöst (der
    Browser protokolliert jede abgelehnte Anfrage)."""
    s.sammeln()
    s.fehler = [f for f in s.fehler if not any(teil in f for teil in erwartet)]
    assert not s.fehler, (wo, s.fehler)
    assert not s.js("document.documentElement.scrollWidth > innerWidth"), (wo, "waagerechter Bildlauf")


def seite(c, titel, inhalt, eltern=None):
    r = c.post("/api/wiki/pages", json={"title": titel, "content": inhalt, "parent_id": eltern})
    assert r.status_code == 201, r.get_json()
    return r.json["page"]


def editor_auf(s, slug):
    """Die Seite öffnen und mit der Tastatur auf „Bearbeiten“ gehen (Enter auf dem Umschalter)."""
    oeffnen(s, f"/stroemipedia/{slug}")
    assert s.js("(() => { document.querySelector('#pg-edit').focus(); return document.activeElement.id === 'pg-edit'; })()")
    enter(s)
    assert da(s, "document.body.classList.contains('editing') && document.querySelector('#editor .toastui-editor-ww-container .ProseMirror')", 20), "Editor offen"


def in_den_text(s, hoechstens=8):
    """Mit Tab in die Schreibfläche – wie der Befund: Bearbeiten → Lesen → Inhalt → Mehr → Text."""
    for _ in range(hoechstens):
        if s.js(IM_TEXT):
            return True
        tab(s)
        s.b.warten(0.1)
    return bool(s.js(IM_TEXT))


def b1_tastatur(s, p):
    editor_auf(s, p["text"]["slug"])
    # B15: Der Fokus steht auf dem gedrückten Umschalter – nicht auf body.
    assert da(s, "document.activeElement.matches('.editing-head .mode-toggle button.on[aria-pressed=true]')", 5), fokus(s)
    assert s.js("document.activeElement.matches(':focus-visible')"), "Ring am Umschalter"
    assert in_den_text(s), fokus(s)
    # Seit UI/UX-Audit L4-03 (Dezember 2026): Außerhalb von Listen und Tabellen führt Tab aus dem Text zum nächsten
    # Bedienelement und Umschalt+Tab wieder hinein (bis dahin schluckte der Editor beide und hielt den Fokus im Text).
    tab(s)
    assert da(s, f"!({IM_TEXT}) && document.activeElement !== document.body", 5), fokus(s)
    assert "Platzhalter Absatz eins." in s.js("document.querySelector('#editor .toastui-editor-ww-container .ProseMirror').textContent")
    assert "\t" not in s.js("document.querySelector('#editor .toastui-editor-ww-container .ProseMirror').textContent")
    tab(s, 8)
    assert da(s, IM_TEXT, 5), fokus(s)
    # Vorleseprogramme hören den Weg hinaus an der Schreibfläche.
    assert s.js("document.getElementById(document.activeElement.getAttribute('aria-describedby')).textContent") == \
        "Esc verlässt den Text und führt zu „Lesen“."
    # Esc: Fokus auf „Lesen“, mit sichtbarem Ring; der Editor bleibt offen, nichts verloren.
    esc(s)
    assert da(s, "document.activeElement.id === 'ed-read'", 5), fokus(s)
    assert s.js("document.activeElement.matches(':focus-visible') && getComputedStyle(document.activeElement).outlineStyle !== 'none'")
    assert s.js("document.body.classList.contains('editing')")
    # Von dort mit Tab weiter: „Inhalt“ bzw. „Mehr“ – und mit Umschalt+Tab zurück zu den Brotkrumen und der Kopfleiste.
    tab(s)
    s.b.warten(0.1)
    assert s.js("['pg-toc', 'ed-more'].includes(document.activeElement.id)"), fokus(s)
    while s.js("document.activeElement.id") != "ed-more":
        tab(s)
        s.b.warten(0.1)
    # Das Menü „Mehr“ nennt den Weg neben den anderen Kürzeln; der Eintrag führt ebenfalls auf „Lesen“.
    enter(s)
    assert da(s, "document.querySelector('.menue-schwebend [data-a=hinaus]')", 5)
    assert s.js("document.querySelector('.menue-schwebend [data-a=hinaus]').textContent.replace(/\\s+/g, ' ').trim()") == \
        "Text verlassen, weiter mit Tab Esc"
    assert s.js("(() => { document.querySelector('.menue-schwebend [data-a=hinaus]').click(); return true; })()")
    assert da(s, "document.activeElement.id === 'ed-read' && !document.querySelector('.menue-schwebend')", 5), fokus(s)
    # Text markiert: Die Formatleiste steht – das erste Esc schließt nur sie, das zweite verlässt den Text.
    assert s.js("""(() => { const pm = document.querySelector('#editor .toastui-editor-ww-container .ProseMirror'); pm.focus();
      const r = document.createRange(); r.selectNodeContents(pm.querySelector('p'));
      const a = getSelection(); a.removeAllRanges(); a.addRange(r); return true; })()""")
    assert da(s, "!document.querySelector('.ed-bubble').classList.contains('hidden')", 5), "Formatleiste"
    esc(s)
    assert da(s, "document.querySelector('.ed-bubble').classList.contains('hidden')", 5)
    assert s.js(IM_TEXT), fokus(s)
    esc(s)
    assert da(s, "document.activeElement.id === 'ed-read'", 5), fokus(s)
    # „Lesen“ per Enter: zurück in die Leseansicht, der Text steht noch da.
    enter(s)
    assert da(s, "!document.body.classList.contains('editing') && document.querySelector('#article')", 15)
    assert "Platzhalter Absatz zwei." in s.js("document.querySelector('#article').textContent")
    # B15, Rückweg: der Fokus steht auf dem gedrückten Umschalter „Lesen“ der Leseansicht.
    assert da(s, "document.activeElement.matches('.wiki-head:not(.editing-head) .mode-toggle button.on[aria-pressed=true]')", 5), fokus(s)
    fehlerfrei(s, "B1 Tastatur")


def b1_liste(s, p):
    """Tab rückt in einer Liste weiter ein (das bleibt), und Esc öffnet im „/“-Menü weiter nur das Menü zu."""
    editor_auf(s, p["text"]["slug"])
    # Erst wenn die Autorenzeile in der Schreibfläche steht, liegt der Text an seinem Platz (sie schiebt ihn nach unten).
    assert da(s, "document.querySelector('#editor .autorzeile')", 10)
    # Ein echter Klick ans Ende des zweiten Listenpunkts setzt den Cursor dorthin, Tab rückt ihn ein. Der Editor übernimmt
    # die Cursorstelle erst mit dem nächsten selectionchange – unter Last kam der Tab davor an; dann noch einmal.
    eingerueckt = "document.querySelector('#editor .toastui-editor-ww-container .ProseMirror li li')"
    for _ in range(5):
        r = s.js("""(() => { const li = document.querySelectorAll('#editor .toastui-editor-ww-container .ProseMirror li')[1]; li.scrollIntoView({ block: 'center' });
          const k = li.querySelector('p') || li; const b = document.createRange(); b.selectNodeContents(k);
          const e = [...b.getClientRects()].pop(); return { x: e.right - 2, y: e.top + e.height / 2 }; })()""")
        for art in ("mouseMoved", "mousePressed", "mouseReleased"):
            s.b.rufen("Input.dispatchMouseEvent", type=art, x=r["x"], y=r["y"], button="left", clickCount=1)
        assert da(s, IM_TEXT, 5), fokus(s)
        assert da(s, "(() => { const a = getSelection().anchorNode; return a && document.querySelectorAll("
                     "'#editor .toastui-editor-ww-container .ProseMirror li')[1].contains(a); })()", 5), "Cursor im zweiten Punkt"
        s.b.warten(0.2)
        tab(s)
        if da(s, eingerueckt, 2):
            break
        print("Hinweis: Tab kam vor der Cursorstelle an – noch einmal.")
    assert da(s, eingerueckt, 1), s.js("document.querySelector('#editor .toastui-editor-ww-container .ProseMirror ul').outerHTML")
    assert s.js(IM_TEXT), fokus(s)
    # „/“ öffnet das Einfügemenü; Esc schließt es, der Fokus bleibt im Text.
    taste(s, "End", "End", 35)
    enter(s)
    s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="/", code="Slash", windowsVirtualKeyCode=191, text="/")
    s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="/", code="Slash", windowsVirtualKeyCode=191)
    assert da(s, "!document.querySelector('.ed-slash').classList.contains('hidden')", 5), "Einfügemenü"
    esc(s)
    assert da(s, "document.querySelector('.ed-slash').classList.contains('hidden')", 5)
    assert s.js(IM_TEXT), fokus(s)
    # Zurück in die Leseansicht – der Editor speichert dabei; sonst hielte „Seite verlassen?“ den nächsten Aufruf an.
    esc(s)
    assert da(s, "document.activeElement.id === 'ed-read'", 5), fokus(s)
    enter(s)
    assert da(s, "!document.body.classList.contains('editing') && document.querySelector('#article li li')", 15)
    fehlerfrei(s, "B1 Liste")


DIALOG = "document.querySelector('dialog[open] #c-titel')"


def f11_rueckfragen(s, p):
    """Neue Seite mit Eingabe: Klick im Seitenbaum und „Zurück“ fragen im Dialog der Anwendung – nie über den Browser."""
    text, zwei = p["text"]["slug"], p["zwei"]["slug"]
    ruhig = "!(history.state && history.state.stroemisOverlay)"       # der Verlaufseintrag des Dialogs ist wieder weg

    def neue_seite_mit_eingabe():
        assert s.klick("#btn-new-page") is None
        assert da(s, "document.body.classList.contains('editing') && document.querySelector('#editor .toastui-editor-ww-container .ProseMirror')", 20)
        assert s.js("(() => { document.querySelector('#editor .toastui-editor-ww-container .ProseMirror').focus(); return true; })()")
        s.b.rufen("Input.insertText", text="Platzhalter Eingabe")
        assert da(s, "document.querySelector('#editor .toastui-editor-ww-container .ProseMirror').textContent.includes('Platzhalter Eingabe')", 5)

    def baum(slug):
        return f"#tree a[href='/stroemipedia/{slug}']"

    # Von „Text“ in der Anwendung zu „Zwei“ – so hat „Zurück“ einen Eintrag derselben Seite vor sich.
    oeffnen(s, f"/stroemipedia/{text}")
    assert s.klick(baum(zwei)) is None
    assert da(s, f"location.pathname === '/stroemipedia/{zwei}' && document.querySelector('h1.seitentitel')?.textContent.startsWith('Platzhalter Zwei')", 10)
    neue_seite_mit_eingabe()
    s.sammeln()
    s.b.ereignisse = []
    # 1. Klick im Baum: Dialog mit Gegenstand im Titel; „Weiter bearbeiten“ lässt alles stehen.
    assert s.klick(baum(text)) is None
    assert da(s, DIALOG, 5), "Rückfrage"
    assert s.js(f"{DIALOG}.textContent") == "Neue Seite verwerfen?"
    knoepfe = s.js("[...document.querySelectorAll('dialog[open] .dlg-actions button')].map((b) => [b.textContent, b.className])")
    assert knoepfe == [["Weiter bearbeiten", "btn secondary"], ["Verwerfen", "btn danger"]], knoepfe
    assert "noch nicht angelegt" in s.js(f"{DIALOG}.closest('dialog').textContent")
    assert s.klick("dialog[open] #c-no") is None
    assert da(s, f"!{DIALOG} && {ruhig}", 5)
    assert s.js("document.body.classList.contains('editing')")
    assert "Platzhalter Eingabe" in s.js("document.querySelector('#editor .toastui-editor-ww-container .ProseMirror').textContent")
    # 2. „Zurück“ im Browser: dieselbe Frage; die Adresse zeigt wieder auf die Seite, von der aus angelegt wird.
    s.js("history.back(); true")
    assert da(s, DIALOG, 5), "Rückfrage bei Zurück"
    assert s.js("location.pathname") == f"/stroemipedia/{zwei}", s.js("location.pathname")
    assert s.klick("dialog[open] #c-no") is None
    assert da(s, f"!{DIALOG} && {ruhig}", 5)
    assert s.js("document.body.classList.contains('editing') && location.pathname") == f"/stroemipedia/{zwei}"
    # 3. Noch einmal „Zurück“, jetzt „Verwerfen“: die Seite, die „Zurück“ gemeint hat, steht da, der Editor ist zu.
    s.js("history.back(); true")
    assert da(s, DIALOG, 5), "Rückfrage bei Zurück"
    assert s.klick("dialog[open] #c-ok") is None
    assert da(s, f"!document.body.classList.contains('editing') && location.pathname === '/stroemipedia/{text}'"
                 " && document.querySelector('h1.seitentitel')?.textContent.startsWith('Platzhalter Text')", 10), s.js("location.pathname")
    assert da(s, f"!document.querySelector('dialog[open]') && {ruhig}", 5)
    # 4. Klick im Baum mit „Verwerfen“: die gewählte Seite steht da.
    neue_seite_mit_eingabe()
    assert s.klick(baum(zwei)) is None
    assert da(s, DIALOG, 5)
    assert s.klick("dialog[open] #c-ok") is None
    assert da(s, f"!document.body.classList.contains('editing') && location.pathname === '/stroemipedia/{zwei}'"
                 " && document.querySelector('h1.seitentitel')?.textContent.startsWith('Platzhalter Zwei')", 10), s.js("location.pathname")
    assert da(s, f"!document.querySelector('dialog[open]') && {ruhig}", 5)
    # Kein Dialog des Browsers in der ganzen Zeit.
    s.b.warten(0.2)
    assert not [e for e in s.b.ereignisse if e.get("method") == "Page.javascriptDialogOpening"]
    fehlerfrei(s, "F11")


KNOPF = """(() => { const k = document.querySelector('#editor .autorzeile .rundknopf'); if (!k) return null;
  k.scrollIntoView({ block: 'center' });
  const r = k.getBoundingClientRect(), x = r.left + r.width / 2;
  const trifft = (y) => { const t = document.elementFromPoint(x, y); return t === k || k.contains(t); };
  return { b: r.width, h: r.height, oben: trifft(r.top + 2), mitte: trifft(r.top + r.height / 2), unten: trifft(r.bottom - 2),
           name: k.getAttribute('aria-label'), grob: matchMedia('(pointer: coarse)').matches }; })()"""


def bearbeiten(s):
    """In den Editor: der Knopf „Bearbeiten“ der Artikel-Leiste – am Telefon (bis 640 px) steht sie seit Plan Phase 6
    (F24) nicht mehr, dort über „⋯“ in der Suchzeile und den Eintrag „Bearbeiten“. Liefert einen Befund oder None."""
    if s.breite > 640:
        return s.klick("#pg-edit")
    befund = s.klick("#wiki-mehr")
    if befund:
        return befund
    if not s.warte("!!document.querySelector('.menue-schwebend [data-a=\"edit\"]')"
                   " && !!document.activeElement.closest('.menue-schwebend')", 5):
        return "Das Menü „⋯“ der Suchzeile öffnet nicht"
    return s.klick(".menue-schwebend [data-a=\"edit\"]")


def b11_rundknopf(s, p, grob):
    """„Angaben zur Seite“ in der Autorenzeile des Editors – gemessen, nicht nur die Regel gelesen."""
    oeffnen(s, f"/stroemipedia/{p['zwei']['slug']}")
    assert bearbeiten(s) is None
    assert da(s, "document.body.classList.contains('editing') && document.querySelector('#editor .autorzeile .rundknopf')", 20)
    k = s.js(KNOPF)
    assert k["name"] == "Angaben zur Seite" and k["grob"] is grob, k
    soll = 44 if grob else 22
    assert abs(k["b"] - soll) < 0.5 and abs(k["h"] - soll) < 0.5, k
    assert k["oben"] and k["mitte"] and k["unten"], k
    # Zurück in die Leseansicht: gibt den Schreibplatz frei (der nächste Lauf bearbeitet dieselbe Seite).
    assert s.klick("#ed-read") is None
    assert da(s, "!document.body.classList.contains('editing') && document.querySelector('#pg-edit')", 15)
    fehlerfrei(s, "B11")


LISTE = "/stroemipedia?bilder=ohne-beschreibung"
TOAST = "document.getElementById('toast').textContent"
MASS = """((sel) => { const el = document.querySelector(sel); el.scrollIntoView({ block: 'center' }); const r = el.getBoundingClientRect();
  const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { b: Math.round(r.width), h: Math.round(r.height), trifft: !!t && (t === el || el.contains(t) || t.contains(el)) }; })"""


def liste_auf(s):
    oeffnen(s, LISTE, "document.querySelector('.bilder-inhalt .bilderliste li, .bilder-inhalt .leerzustand')")


def kacheln(s, pid):
    """Die Kacheln einer Seite: [nr, Sprungziel, Text am Link, Feld leer, Feld gesperrt, Häkchen, Knopf]."""
    return s.js(f"""[...document.querySelectorAll('.bilder-seite[data-seite="{pid}"] .bilderliste > li')].map((li) => [+li.dataset.nr,
      li.querySelector('a').getAttribute('href'), li.querySelector('a').innerText.replace(/\\s+/g, ' ').trim(),
      li.querySelector('input[type=text]').value, li.querySelector('input[type=text]').disabled,
      li.querySelector('input[type=checkbox]').checked, li.querySelector('button').className])""")


def z1_liste_maus(s, u, p, r, v):
    """1280 Maus (Redakteur): eintragen, Schmuckbild, Pflicht, Schreibplatz, Fassung, Sprung, bis die Liste leer ist."""
    a, b = p["bilder"], p["bild_b"]
    kachel = lambda pid, nr: f'.bilder-seite[data-seite="{pid}"] li[data-nr="{nr}"]'  # noqa: E731
    fassungen = lambda: len(u.sql("SELECT id FROM wiki_revisions WHERE page_id = ?", (a["id"],)))  # noqa: E731
    n0 = fassungen()
    liste_auf(s)
    assert s.js("document.querySelector('.bilder-zahl').textContent") == "5 Bilder auf 2 Seiten"
    k = kacheln(s, a["id"])
    assert [x[0] for x in k] == [1, 2, 4, 5] and all(x[3:] == ["", False, False, "btn secondary small"] for x in k), k
    assert k[0][1:3] == [f"/stroemipedia/{a['slug']}#bild:1", "Bild 1, ohne Beschreibung"], k
    assert k[1][2] == "Bild 2, nur der Dateiname: „IMG_2034“", k
    assert s.js(f"document.querySelector('{kachel(a['id'], 1)} label').textContent") == "Beschreibung für Bild 1"
    assert "Schmuckbild – ohne Beschreibung" in s.js(f"document.querySelector('{kachel(a['id'], 1)} label.inline').textContent")
    # Pflicht sichtbar: leer speichern schreibt nichts, die Meldung steht am Feld, der Fokus im Feld.
    assert s.klick(f"{kachel(a['id'], 1)} button") is None
    assert da(s, f"document.querySelector('{kachel(a['id'], 1)} .feld-fehler')?.textContent === 'Bitte beschreib das Bild oder kennzeichne es als Schmuckbild.'", 5)
    assert s.js(f"document.activeElement === document.querySelector('{kachel(a['id'], 1)} input[type=text]') && document.activeElement.getAttribute('aria-invalid')") == "true"
    assert fassungen() == n0
    # Eintragen und Enter: gespeichert, die Kachel ist weg, die Zahlen ziehen nach, der Fokus steht im nächsten Feld.
    s.b.rufen("Input.insertText", text="Platzhalter: Retter am Ufer")
    enter(s)
    assert da(s, f"!document.querySelector('{kachel(a['id'], 1)}') && {TOAST} === 'Bildbeschreibung gespeichert'", 10), s.js(TOAST)
    assert s.js("document.querySelector('.bilder-zahl').textContent") == "4 Bilder auf 2 Seiten"
    assert s.js(f"document.querySelector('#bs-{a['id']} .badge').textContent") == "3"
    assert s.js("document.activeElement.id") == f"bb-{a['id']}-2", fokus(s)
    assert f"![Platzhalter: Retter am Ufer]({p['urls'][0]})" in inhalt_von(r, a["slug"])["content"]
    # Schmuckbild: Das Häkchen sperrt das Feld; „Speichern“ schreibt die Marke. Beide Bilder teilen sich eine Fassung im Verlauf.
    assert s.klick(f"{kachel(a['id'], 2)} input[type=checkbox]") is None
    assert da(s, f"document.querySelector('{kachel(a['id'], 2)} input[type=text]').disabled", 5)
    assert s.klick(f"{kachel(a['id'], 2)} button") is None
    assert da(s, f"!document.querySelector('{kachel(a['id'], 2)}') && {TOAST} === 'Bild als Schmuckbild gekennzeichnet'", 10), s.js(TOAST)
    assert f"![Schmuckbild]({p['urls'][1]})" in inhalt_von(r, a["slug"])["content"]
    assert fassungen() == n0 + 1, (n0, fassungen())
    # Schreibplatz: Bearbeitet jemand die Seite, steht die Meldung mit Namen am Feld – die Kachel bleibt, nichts geschrieben.
    assert v.post("/api/wiki/praesenz", json={"reiter": "reiter-verwaltung-2", "page_id": a["id"], "modus": "schreiben"}).json["modus"] == "schreiben"
    stand = inhalt_von(r, a["slug"])["version"]
    assert s.js(f"(() => {{ document.querySelector('{kachel(a['id'], 4)} input[type=text]').focus(); return true; }})()")
    s.b.rufen("Input.insertText", text="Platzhalter vier")
    enter(s)
    assert da(s, f"(document.querySelector('{kachel(a['id'], 4)} .feld-fehler')?.textContent || '').startsWith('Übungskonto wikiverwaltung bearbeitet diese Seite gerade')", 10)
    assert not s.js(f"document.querySelector('{kachel(a['id'], 4)} button').disabled") and inhalt_von(r, a["slug"])["version"] == stand
    assert v.post("/api/wiki/praesenz", json={"reiter": "reiter-verwaltung-2", "weg": True}).status_code == 200
    # Fassung: Die Seite wurde seit dem Laden der Liste geändert → nichts schreiben, Meldung, die Liste lädt neu.
    seite_a = inhalt_von(v, a["slug"])
    assert v.put(f"/api/wiki/pages/{a['id']}", json={"content": seite_a["content"] + "\nPlatzhalter Nachsatz.\n",
                                                     "base_version": seite_a["version"]}).status_code == 200
    s.js(f"(() => {{ document.querySelector('{kachel(a['id'], 4)}').dataset.alt = '1'; return true; }})()")
    assert s.klick(f"{kachel(a['id'], 4)} button") is None
    assert da(s, f"{TOAST} === 'Die Seite wurde inzwischen geändert – die Liste wird neu geladen.'", 10), s.js(TOAST)
    assert da(s, f"document.querySelector('{kachel(a['id'], 4)}') && !document.querySelector('{kachel(a['id'], 4)}').dataset.alt", 10), "Liste neu geladen"
    assert [x[0] for x in kacheln(s, a["id"])] == [4, 5] and "Platzhalter vier" not in inhalt_von(r, a["slug"])["content"]
    # Mit der neuen Fassung geht es weiter.
    assert s.js(f"(() => {{ document.querySelector('{kachel(a['id'], 4)} input[type=text]').focus(); return true; }})()")
    s.b.rufen("Input.insertText", text="Platzhalter vier")
    enter(s)
    assert da(s, f"!document.querySelector('{kachel(a['id'], 4)}') && {TOAST} === 'Bildbeschreibung gespeichert'", 10), s.js(TOAST)
    assert f'<img alt="Platzhalter vier" src="{p["urls"][3]}" width="40">' in inhalt_von(r, a["slug"])["content"]
    # Der Sprung an die Stelle bleibt: Das Bild der Kachel führt zu „bild:5“ im Artikel; „Zurück“ zur Liste.
    assert s.klick(f"{kachel(a['id'], 5)} a") is None
    assert da(s, f"location.pathname === '/stroemipedia/{a['slug']}' && location.hash === '#bild:5' && document.getElementById('bild:5')", 15)
    s.js("history.back(); true")
    assert da(s, f"location.search === '?bilder=ohne-beschreibung' && document.querySelector('{kachel(a['id'], 5)}')", 15)
    # Die letzten beiden: Mit dem letzten Bild einer Seite verschwindet ihr Abschnitt, mit dem letzten überhaupt die Liste.
    assert s.js(f"(() => {{ document.querySelector('{kachel(a['id'], 5)} input[type=text]').focus(); return true; }})()")
    s.b.rufen("Input.insertText", text="Platzhalter fünf")
    enter(s)
    assert da(s, f"!document.querySelector('.bilder-seite[data-seite=\"{a['id']}\"]') && document.querySelector('.bilder-zahl').textContent === '1 Bild auf 1 Seite'", 10)
    assert s.js("document.activeElement.id") == f"bb-{b['id']}-1", fokus(s)
    s.b.rufen("Input.insertText", text="Platzhalter Bild B")
    enter(s)
    assert da(s, "document.querySelector('.bilder-inhalt .leerzustand strong')?.textContent === 'Alle Bilder sind beschrieben'", 10)
    assert s.js("document.querySelector('.bilder-zahl').textContent") == "Kein Bild ohne Beschreibung"
    assert f"![Platzhalter Bild B]({p['urls'][0]})" in inhalt_von(r, b["slug"])["content"]
    # Abgelehnt wurde zweimal mit Absicht (423 Schreibplatz, 409 Fassung); der Film der Platzhalterseite hat keine Datei.
    fehlerfrei(s, "Zusatz 1, 1280", ("status of 423 (LOCKED)", "status of 409 (CONFLICT)", "/media/wiki/platzhalter.mp4"))


def z1_liste_finger(s, p, v):
    """360 Touch (Wiki-Verwaltung): Feld, Häkchenzeile und „Speichern“ mindestens 44 px hoch und getroffen; antippen speichert."""
    c = p["bild_c"]
    kachel = f'.bilder-seite[data-seite="{c["id"]}"] li[data-nr="1"]'
    liste_auf(s)
    assert s.js("matchMedia('(pointer: coarse)').matches")
    for teil in ("a", "input[type=text]", "label.inline", "button"):
        m = s.js(f"({MASS})({json.dumps(kachel + ' ' + teil)})")
        assert m["h"] >= 44 and m["trifft"], (teil, m)
    assert not s.js("document.documentElement.scrollWidth > innerWidth"), "waagerechter Bildlauf"
    assert s.klick(f"{kachel} input[type=checkbox]") is None
    assert da(s, f"document.querySelector('{kachel} input[type=checkbox]').checked && document.querySelector('{kachel} input[type=text]').disabled", 5)
    assert s.klick(f"{kachel} button") is None
    assert da(s, f"!document.querySelector('{kachel}') && {TOAST} === 'Bild als Schmuckbild gekennzeichnet'", 10), s.js(TOAST)
    assert f"![Schmuckbild]({p['urls'][2]})" in inhalt_von(v, c["slug"])["content"]
    fehlerfrei(s, "Zusatz 1, 360")


UEBERSCHRIFTEN = """(() => ({ h1: [...document.querySelectorAll('#wiki-content h1')].map((h) => h.className),
  artikel: [...document.querySelectorAll('#article :is(h1, h2, h3)')].map((h) => [h.tagName, h.id]),
  inhalt: [...document.querySelectorAll('#toc .toc-list a')].map((a) => a.getAttribute('href')) }))()"""
ZWEI_H1 = ("# Platzhalter Zwei H1\n\nPlatzhalter Absatz eins.\n\n# Platzhalter weitere Überschrift\n\nPlatzhalter Absatz zwei.\n\n"
           "## Platzhalter Unterabschnitt\n\nPlatzhalter Absatz drei.\n")


def z2_lesen(s, p, lesemodus=False):
    """Leseansicht bzw. Lesemodus: genau eine h1 (der Seitentitel), die weitere „Überschrift 1“ als h2 mit ihrem Anker."""
    wo = "Lesemodus" if lesemodus else "Leseansicht"
    for k, artikel in (("zwei_h1", [["H2", "platzhalter-weitere-ueberschrift"], ["H2", "platzhalter-unterabschnitt"]]),
                       ("davor", [["H2", "platzhalter-abschnitt"]])):
        oeffnen(s, f"/stroemipedia/{p[k]['slug']}", "document.querySelector('#article') && document.querySelector('h1.seitentitel')")
        assert da(s, "document.querySelector('#article h2[id]')", 10), (wo, k)
        z = s.js(UEBERSCHRIFTEN)
        assert z["h1"] == ["seitentitel"] and z["artikel"] == artikel, (wo, k, z)
        assert z["inhalt"] == ["#" + a[1] for a in artikel], (wo, k, z)
        fehlerfrei(s, f"Zusatz 2 {wo} {k}")
    # Der Anker der herabgestuften Überschrift springt wie zuvor.
    oeffnen(s, f"/stroemipedia/{p['zwei_h1']['slug']}#platzhalter-weitere-ueberschrift", "document.getElementById('platzhalter-weitere-ueberschrift')")
    assert s.js("document.getElementById('platzhalter-weitere-ueberschrift').tagName") == "H2"


def z2_verzeichnis(s, p):
    """Seite ohne eigenen Text: Der Titel jeder Unterseite ist kein Abschnitt – auch nicht, wenn ein Block über ihm steht."""
    oeffnen(s, f"/stroemipedia/{p['sammlung']['slug']}")
    assert da(s, "document.querySelectorAll('.verzeichnis .vz-abschnitte').length === 2", 10)
    v = s.js("[...document.querySelectorAll('.verzeichnis > ul > li')].map((li) => [li.querySelector('.vz-seite').textContent.trim(),"
             " [...li.querySelectorAll(':scope > .vz-abschnitte a')].map((a) => a.textContent)])")
    assert sorted(v) == [["Platzhalter Block davor", ["Platzhalter Abschnitt"]],
                         ["Platzhalter Zwei H1", ["Platzhalter weitere Überschrift", "Platzhalter Unterabschnitt"]]], v
    fehlerfrei(s, "Zusatz 2 Verzeichnis")


def z2_editor(s, p, r):
    """„Überschrift 1“ nur in der Titelzeile: in „Umwandeln in …“ und im „/“-Menü. Der gespeicherte Text bleibt."""
    pm = "#editor .toastui-editor-ww-container .ProseMirror"
    oeffnen(s, f"/stroemipedia/{p['zwei_h1']['slug']}")
    assert s.klick("#pg-edit") is None
    assert da(s, f"document.body.classList.contains('editing') && document.querySelector('{pm} p')", 20)
    wahl = "[...document.querySelectorAll('.ed-bubble .ed-style option')].map((o) => o.textContent)"

    def markieren(sel):
        """Die Zeile wie von Hand markieren: Klick hinein, Pos1, Umschalt+Ende – so kennt der Editor die Markierung sicher."""
        for _ in range(5):
            r0 = s.js(f"(() => {{ const k = document.querySelector('{pm} {sel}'); k.scrollIntoView({{ block: 'center' }}); const b = document.createRange();"
                      " b.selectNodeContents(k); const e = b.getClientRects()[0]; return { x: e.left + 4, y: e.top + e.height / 2 }; })()")
            for art in ("mouseMoved", "mousePressed", "mouseReleased"):
                s.b.rufen("Input.dispatchMouseEvent", type=art, x=r0["x"], y=r0["y"], button="left", clickCount=1)
            if not da(s, f"(() => {{ const a = getSelection().anchorNode; return a && document.querySelector('{pm} {sel}').contains(a); }})()", 3):
                continue
            s.b.warten(0.2)
            taste(s, "Home", "Home", 36)
            taste(s, "End", "End", 35, mod=8)
            if da(s, f"!document.querySelector('.ed-bubble').classList.contains('hidden') && getSelection().toString().trim() === "
                     f"document.querySelector('{pm} {sel}').textContent.trim()", 3):
                return
        raise AssertionError(f"„{sel}“ ließ sich nicht markieren: " + s.js("getSelection().toString()"))

    assert da(s, "document.querySelector('#editor .autorzeile')", 10)
    # Ein Absatz unter dem Titel: die Gliederung beginnt bei „Überschrift 2“.
    markieren("p")
    assert da(s, f"{wahl}.slice(0, 4).join('|') === 'Umwandeln in …|Text|Überschrift 2|Überschrift 3'", 5), s.js(wahl)
    # Die Titelzeile: dort steht „Überschrift 1“ (an ihrem Platz vor „Überschrift 2“).
    markieren("h1")
    assert da(s, f"{wahl}.slice(0, 4).join('|') === 'Umwandeln in …|Text|Überschrift 1|Überschrift 2'", 5), s.js(wahl)
    # Und wieder darunter – die vorhandene zweite „Überschrift 1“ zählt nicht als Titelzeile.
    markieren("h1 ~ h1")
    assert da(s, f"!{wahl}.includes('Überschrift 1')", 5), s.js(wahl)
    # „/“ in einer neuen Zeile unter dem ersten Absatz: ohne „Überschrift 1“.
    r0 = s.js(f"(() => {{ const k = document.querySelector('{pm} p'); k.scrollIntoView({{ block: 'center' }}); const b = document.createRange();"
              " b.selectNodeContents(k); const e = [...b.getClientRects()].pop(); return { x: e.right - 2, y: e.top + e.height / 2 }; })()")
    for art in ("mouseMoved", "mousePressed", "mouseReleased"):
        s.b.rufen("Input.dispatchMouseEvent", type=art, x=r0["x"], y=r0["y"], button="left", clickCount=1)
    assert da(s, f"(() => {{ const a = getSelection(); return a.isCollapsed && a.anchorNode && document.querySelector('{pm} p').contains(a.anchorNode); }})()", 5)
    s.b.warten(0.3)                          # die Markierung der Überschrift ist aufgehoben – sonst ersetzte die Eingabe sie
    eintraege = "[...document.querySelectorAll('.ed-slash:not(.hidden) button strong')].map((b) => b.textContent)"
    for _ in range(5):                       # der Editor übernimmt die Cursorstelle erst mit dem nächsten selectionchange
        taste(s, "End", "End", 35)
        enter(s)
        s.b.rufen("Input.dispatchKeyEvent", type="keyDown", key="/", code="Slash", windowsVirtualKeyCode=191, text="/")
        s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key="/", code="Slash", windowsVirtualKeyCode=191)
        if da(s, f"{eintraege}.length > 5", 2):
            break
    liste = s.js(eintraege)
    assert liste[:3] == ["Text", "Überschrift 2", "Überschrift 3"] and "Überschrift 1" not in liste, liste
    assert s.js("document.querySelector('.ed-slash button:nth-of-type(2) span').textContent") == "Große Abschnittsüberschrift"
    esc(s)
    assert da(s, "document.querySelector('.ed-slash').classList.contains('hidden')", 5)
    assert s.klick("#ed-read") is None
    assert da(s, "!document.body.classList.contains('editing') && document.querySelector('#pg-edit')", 15)
    # Der gespeicherte Text behält seine zweite „Überschrift 1“ – herabgestuft wird nur beim Anzeigen.
    text = inhalt_von(r, p["zwei_h1"]["slug"])["content"]
    assert "\n# Platzhalter weitere Überschrift\n" in text, text
    fehlerfrei(s, "Zusatz 2 Editor")


def test_browser():
    from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        r = u._anmelden(mail("redakteur"), PASSWORT)
        p = {"text": seite(r, "Platzhalter Text", TEXT), "zwei": seite(r, "Platzhalter Zwei", "# Platzhalter Zwei\n\nPlatzhalter Absatz.\n")}
        s = u.seite("redakteur", 1280, 900, False, angebot=False)
        try:
            b1_tastatur(s, p)
            print("B1 und B15 Tastatur bestanden.")
            b1_liste(s, p)
            print("B1 Liste bestanden.")
            f11_rueckfragen(s, p)
            print("F11 bestanden.")
            b11_rundknopf(s, p, False)
            print("B11 Maus bestanden.")
        finally:
            s.schliessen()
        s = u.seite("redakteur", 390, 800, True, angebot=False)
        try:
            b11_rundknopf(s, p, True)
            print("B11 Finger bestanden.")
        finally:
            s.schliessen()
        # Zusatz 1: Seiten mit Bildern – zwei des Redakteurs, eine der Wiki-Verwaltung (die sieht der Redakteur nicht in seiner Liste).
        v = u._anmelden(mail("wikiverwaltung"), PASSWORT)
        p["urls"] = [hochladen(r, n, f) for n, f in (("IMG_2034.png", (200, 30, 30)), ("Platzhalter b.png", (30, 120, 200)),
                                                     ("Platzhalter c.png", (240, 220, 0)), ("Platzhalter d.png", (60, 160, 60)))]
        p["bilder"] = bilder_seite(r, "Platzhalter Bilder", p["urls"])
        p["bild_b"] = seite(r, "Platzhalter Bild B", f"# Platzhalter Bild B\n\n![]({p['urls'][0]})\n")
        s = u.seite("redakteur", 1280, 900, False, angebot=False)
        try:
            z1_liste_maus(s, u, p, r, v)
            print("Zusatz 1 Liste 1280 bestanden.")
        finally:
            s.schliessen()
        # Zusatz 2: eine Sammlung ohne Text, darunter eine Seite mit zweiter „Überschrift 1“ und eine mit einem Bild über dem
        # Titel – für alle Angemeldeten freigegeben (Lesemodus).
        p["sammlung"] = seite(v, "Platzhalter Sammlung", "")
        p["zwei_h1"] = seite(v, "Platzhalter Zwei H1", ZWEI_H1, p["sammlung"]["id"])
        p["davor"] = seite(v, "Platzhalter Block davor", f"![Platzhalter: Bild über dem Titel]({p['urls'][3]})\n\n# Platzhalter Block davor\n\n"
                                                         "Platzhalter Absatz.\n\n## Platzhalter Abschnitt\n\nPlatzhalter Text.\n", p["sammlung"]["id"])
        assert v.put(f"/api/wiki/pages/{p['sammlung']['id']}/share", json={"is_public": True, "public_children": True}).status_code == 200
        s = u.seite("wikiverwaltung", 1280, 900, False, angebot=False)
        try:
            z2_lesen(s, p)
            z2_verzeichnis(s, p)
            print("Zusatz 2 Leseansicht und Verzeichnis bestanden.")
            z2_editor(s, p, v)
            print("Zusatz 2 Editor bestanden.")
        finally:
            s.schliessen()
        s = u.seite("pruefer", 1280, 900, False, angebot=False)
        try:
            z2_lesen(s, p, lesemodus=True)
            assert s.js("!!document.querySelector('.wiki-shell.lesemodus')"), "Lesemodus"
            print("Zusatz 2 Lesemodus bestanden.")
        finally:
            s.schliessen()
        p["bild_c"] = seite(v, "Platzhalter Bild C", f"# Platzhalter Bild C\n\n![]({p['urls'][2]})\n\n![]({p['urls'][3]})\n")
        s = u.seite("wikiverwaltung", 360, 780, True, angebot=False)
        try:
            z1_liste_finger(s, p, v)
            print("Zusatz 1 Liste 360 bestanden.")
        finally:
            s.schliessen()


if __name__ == "__main__":
    test_statisch()
    test_schnittstelle()
    test_browser()
    print(json.dumps({"ok": True}))
