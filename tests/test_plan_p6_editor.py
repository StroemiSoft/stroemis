"""Plan Phase 6 (Befunde der Neubewertung vom 07.12.2026), Paket „editor“ – Strömipedia: Editor, Bilderliste, Überschriften:
python tests/test_plan_p6_editor.py  oder  pytest tests/test_plan_p6_editor.py

B1   Der Editor hält den Tastaturfokus nicht mehr fest: Esc im Text setzt den Fokus auf „Lesen“ (neue Seite: „Anlegen“),
     von dort geht es mit Tab weiter. Steht noch ein Menü am Text (Formatleiste, Blockmenü), schließt das erste Esc nur
     das. Tab rückt in Listen weiter ein. Der Weg steht im Menü „Mehr“ („Text verlassen, weiter mit Tab – Esc“) und als
     Beschreibung der Schreibfläche für Vorleseprogramme.

1. Statisch. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung, 1280 × 900 Maus). Ohne Chromium „übersprungen“
mit rc 0. Alle Inhalte sind Platzhalter."""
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
    tab(s)
    assert da(s, "document.querySelector('#editor .toastui-editor-ww-container .ProseMirror li li')", 5), s.js("document.querySelector('#editor .toastui-editor-ww-container .ProseMirror ul').outerHTML")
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
    fehlerfrei(s, "B1 Liste")


def test_browser():
    from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        r = u._anmelden(mail("redakteur"), PASSWORT)
        p = {"text": seite(r, "Platzhalter Text", TEXT)}
        s = u.seite("redakteur", 1280, 900, False)
        try:
            b1_tastatur(s, p)
            print("B1 Tastatur bestanden.")
            b1_liste(s, p)
            print("B1 Liste bestanden.")
        finally:
            s.schliessen()


if __name__ == "__main__":
    test_statisch()
    test_browser()
    print(json.dumps({"ok": True}))
