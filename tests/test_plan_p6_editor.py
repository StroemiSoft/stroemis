"""Plan Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „editor“ – Strömipedia: Editor, Bilderliste, Überschriften:
python tests/test_plan_p6_editor.py  oder  pytest tests/test_plan_p6_editor.py

B1   Der Editor hält den Tastaturfokus nicht mehr fest: Esc im Text setzt den Fokus auf „Lesen“ (neue Seite: „Anlegen“),
     von dort geht es mit Tab weiter. Steht noch ein Menü am Text (Formatleiste, Blockmenü), schließt das erste Esc nur
     das. Tab rückt in Listen weiter ein. Der Weg steht im Menü „Mehr“ („Text verlassen, weiter mit Tab – Esc“) und als
     Beschreibung der Schreibfläche für Vorleseprogramme.

B15  Enter auf „Bearbeiten“: Der Fokus steht danach auf dem gedrückten Umschalter „Bearbeiten“ im Editorkopf (vorher auf
     body), auf dem Rückweg auf „Lesen“ der Leseansicht.
F11  Die Rückfragen beim Verlassen des Editors („Neue Seite verwerfen?“ …) sind Dialoge der Anwendung (S.confirm, Gegenstand
     im Titel, „Weiter bearbeiten“ / „Verwerfen“) statt window.confirm – beim Klick im Seitenbaum und bei „Zurück“.
B11  „Angaben zur Seite“ im Editor (mit C15): am Finger 44 × 44 px (vorher 44 × 28 – toastui-editor.css setzt jedem Knopf
     der Schreibfläche 28 px Höhe), mit der Maus wieder ein Kreis von 22 px.

1. Statisch. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung, 1280 × 900 Maus und 390 × 800 Touch). Ohne
Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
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
    assert 'const vomUmschalter = !!(document.activeElement && content.contains(document.activeElement)' in wiki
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
                 'leaveEditor(() => { if (!leaveEditor()) return; history.pushState(null, "", gemeint); ansichtAusAdresse(); });'):
        assert teil in wiki, teil
    # B11/C15: die Höhe des Rundknopfs in der Schreibfläche – Touch-Regel nur unter pointer: coarse.
    css = lies("app/static/css/app.css")
    assert ".toastui-editor-contents .autorzeile .rundknopf { height: 22px; }" in css
    assert "@media (pointer: coarse) { .toastui-editor-contents .autorzeile .rundknopf { height: 44px; } }" in css
    print("Statisch bestanden.")


# --- 2. Browser --------------------------------------------------------------------------------------------------------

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


def fehlerfrei(s, wo):
    s.sammeln()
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
    # Der Befund: Tab und Umschalt+Tab bleiben im Text (außerhalb von Listen und Tabellen schluckt der Editor sie).
    for mod in (0, 0, 8):
        tab(s, mod)
        s.b.warten(0.1)
    assert s.js(IM_TEXT), fokus(s)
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
    # Ein echter Klick ans Ende des zweiten Listenpunkts setzt den Cursor dorthin.
    r = s.js("""(() => { const li = document.querySelectorAll('#editor .toastui-editor-ww-container .ProseMirror li')[1]; li.scrollIntoView({ block: 'center' });
      const k = li.querySelector('p') || li; const b = document.createRange(); b.selectNodeContents(k);
      const e = [...b.getClientRects()].pop(); return { x: e.right - 2, y: e.top + e.height / 2 }; })()""")
    for art in ("mouseMoved", "mousePressed", "mouseReleased"):
        s.b.rufen("Input.dispatchMouseEvent", type=art, x=r["x"], y=r["y"], button="left", clickCount=1)
    assert da(s, IM_TEXT, 5), fokus(s)
    assert da(s, "(() => { const a = getSelection().anchorNode; return a && document.querySelectorAll("
                 "'#editor .toastui-editor-ww-container .ProseMirror li')[1].contains(a); })()", 5), "Cursor im zweiten Punkt"
    # Der Editor übernimmt die Cursorstelle erst mit dem nächsten selectionchange – unter Last kommt der erste Tab davor an.
    eingerueckt = "document.querySelector('#editor .toastui-editor-ww-container .ProseMirror li li')"
    for _ in range(5):
        tab(s)
        if da(s, eingerueckt, 1):
            break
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


def b11_rundknopf(s, p, grob):
    """„Angaben zur Seite“ in der Autorenzeile des Editors – gemessen, nicht nur die Regel gelesen."""
    oeffnen(s, f"/stroemipedia/{p['zwei']['slug']}")
    assert s.klick("#pg-edit") is None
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


def test_browser():
    from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        r = u._anmelden(mail("redakteur"), PASSWORT)
        p = {"text": seite(r, "Platzhalter Text", TEXT), "zwei": seite(r, "Platzhalter Zwei", "# Platzhalter Zwei\n\nPlatzhalter Absatz.\n")}
        s = u.seite("redakteur", 1280, 900, False)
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
        s = u.seite("redakteur", 390, 800, True)
        try:
            b11_rundknopf(s, p, True)
            print("B11 Finger bestanden.")
        finally:
            s.schliessen()


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
