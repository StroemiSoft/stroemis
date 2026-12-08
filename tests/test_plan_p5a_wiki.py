"""Maßnahmenplan Phase 5a, Paket B2 (Audit vom 04.12.2026) – Strömipedia ohne Ziehbewegung:
python tests/test_plan_p5a_wiki.py  oder  pytest tests/test_plan_p5a_wiki.py

Verschieben  „Verschieben“ im „⋯“ der Baumzeile und im Seitenmenü, wo die Zeile auch ziehbar ist (can_delete). Dialog
             „Seite „X“ verschieben“: „Einsortieren unter“ (dieselbe Auswahl wie beim ZIP-Import, die Seite selbst, ihre
             Unterseiten und Abschnitte ohne can_create ausgegraut), „Position“ (An den Anfang / Nach „…“ / Ans Ende,
             vorgewählt die heutige Lage bzw. „Ans Ende“; Stellen, an denen fremde Seiten mitwandern müssten,
             ausgegraut). Dahinter ablagePlan wie beim Ziehen und PUT /api/wiki/reorder; der Server entscheidet weiter.
             Fehler am Feld, Fokus danach auf die Zeile bzw. „⋯“. In der Übung antwortet „In der Übung nicht verfügbar.“.
Zuschneiden  Der Rahmen nimmt den Fokus (Name mit Bedienung), Pfeiltasten verschieben, Umschalt + Pfeil ändert die Größe,
             Strg + Pfeil in großen Schritten, Grenzen wie beim Ziehen; pointercancel beendet ein Ziehen (Rahmen wie
             vorher, nichts hängt nach); Ecken mit unsichtbarer Trefferfläche: 24 px mit der Maus, 44 px am Finger.

1. Statisch: Skript, CSS, Übungsdatei. 2. Dienst: PUT /api/wiki/reorder mit den Plänen des Dialogs, je Rolle.
3. Browser (Chromium über tests/einfuehrung_browser.Umgebung): 1280 × 900 Maus und 360 × 780 Touch; keine
Konsolenfehler, kein waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"X-Requested-With": "XMLHttpRequest"}


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


def abschnitt(text, anfang, ende):
    i = text.index(anfang)
    return text[i:text.index(ende, i + len(anfang))]


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    wiki = lies("app/static/js/wiki.js")
    # Beide Menüs führen „Verschieben“ unter derselben Bedingung wie das Ziehen (can_delete), ohne „…“.
    zeile = abschnitt(wiki, "  function treeRowMenu(anchor, page) {", "\n  }\n")
    assert "${page.can_delete ? '<button type=\"button\" data-a=\"move\">Verschieben</button>' : \"\"}" in zeile
    assert 'if (a === "move") return verschiebenDialog(page, "baum");' in zeile
    seite = abschnitt(wiki, "  function pageMenu(anchor, p) {", "\n  }\n")
    assert "${p.can_delete && state.byId.has(p.id) ? '<button type=\"button\" data-a=\"move\">Verschieben</button>' : \"\"}" in seite
    assert 'if (a === "move") return verschiebenDialog(p, "seite");' in seite
    assert "<div class=\"row\"${p.can_delete ? ' draggable=\"true\"' : \"\"}>" in wiki
    # Eine Rechnung für Ziehen und Dialog: stellenPlan übersetzt in ablagePlan, die Schnittstelle bleibt dieselbe.
    plan = abschnitt(wiki, "  function stellenPlan(moved, parentId, stelle) {", "\n  }\n")
    for teil in ('ablagePlan(moved, geschw[0], "before")', 'ablagePlan(moved, vor, "after")', 'ablagePlan(moved, eltern, "into")'):
        assert teil in plan, teil
    dlg = abschnitt(wiki, "  function verschiebenDialog(seite, zurueck) {", "\n  }\n")
    for teil in ('<label for="vs-ziel">Einsortieren unter</label>', '<select id="vs-ziel" autofocus>',
                 "– oberste Ebene –", "zielOptionen(zielGesperrt)", '<label for="vs-stelle">Position</label>',
                 '"An den Anfang"', "`Nach „${x.title}“`", '"Ans Ende"', 'class="btn secondary" data-close',
                 'class="btn" id="vs-ok" type="button">Verschieben</button>', 'api("/api/wiki/reorder", { method: "PUT"',
                 "S.fehlschlag(knopf, e, ziel);", "mehrKnopf()", "> .row > a`"):
        assert teil in dlg, teil
    # Der Import nimmt dieselbe Auswahl.
    imp = abschnitt(wiki, "  function importDialog() {", "\n  }\n")
    assert '<option value="">– oberste Ebene –</option>${zielOptionen()}</select>' in imp
    assert "zielOeffentlich(ziel)" in imp and "const ablaufen" not in imp
    # Zuschneiden: fokussierbar mit Namen, Tasten am Rahmen, Abbruch des Ziehens, Fokus beim Öffnen.
    crop = abschnitt(wiki, "    const cropStart = (img) => {", "\n    };\n")
    for teil in ("rahmen.tabIndex = 0;", '"Bildausschnitt – Pfeiltasten verschieben, Umschalt + Pfeiltasten ändern die Größe"',
                 "rahmen.setPointerCapture(ev.pointerId);", '"pointercancel", "lostpointercapture"',
                 "e.ctrlKey || e.altKey || e.metaKey ? 0.1 : 0.01", "klemm(a.b + sx * d, MIN, 1 - a.x)",
                 "klemm(a.x + sx * d, 0, 1 - a.b)", 'role="status"', "rahmen.focus({ preventScroll: true });",
                 '.closest(".ed-crop-leiste button")'):
        assert teil in crop, teil
    css = lies("app/static/css/app.css")
    for regel in ('.ed-crop-ecke::before { content: ""; position: absolute; width: 24px; height: 24px; }',
                  "@media (pointer: coarse) {\n  .ed-crop-ecke::before { width: 44px; height: 44px; }\n"
                  "  .ed-crop-leiste .btn { min-height: 44px; }\n}",
                  ".ed-crop-rahmen:focus-visible {"):
        assert regel in css, regel
    # Der Griff selbst bleibt, wie er war.
    assert ".ed-crop-ecke {\n  position: absolute; width: 16px; height: 16px;" in css
    neu = abschnitt(css, "/* Trefferfläche der Ecken größer", ".ed-crop-leiste {")
    assert "#" not in re.sub(r"/\*.*?\*/", "", neu, flags=re.S) and "rgb" not in neu, "nur Tokens"
    # Übung: Verschieben ändert nichts.
    uebung = lies("app/static/js/uebung/wiki.js")
    assert '["PUT", "/api/wiki/reorder", () => NICHT],' in uebung
    print("Statisch bestanden.")


# --- 2. Dienst ---------------------------------------------------------------------------------------------------------

def aufbauen(u):
    """Redakteur: Ordner A › Kind A1, Kind A2; Ordner B › Kind B1 (Stelle 0), dazu von der Verwaltung „Fremd B2“ (Stelle
    1) unter B; die Verwaltung: „Öffentlich“ (samt Unterseiten freigegeben); Redakteur: „Bild“ und „Bild Telefon“ mit einem Platzhalterbild."""
    from einfuehrung_browser import PASSWORT, mail
    from PIL import Image
    r = u._anmelden(mail("redakteur"), PASSWORT)

    def seite(c, titel, eltern=None, position=0, inhalt="Text."):
        a = c.post("/api/wiki/pages", json={"title": titel, "content": f"# {titel}\n\n{inhalt}", "parent_id": eltern,
                                            "position": position})
        assert a.status_code == 201, a.get_json()
        return a.json["page"]
    p = {"oa": seite(r, "Platzhalter Ordner A")}
    p["a1"] = seite(r, "Platzhalter Kind A1", p["oa"]["id"])
    p["a2"] = seite(r, "Platzhalter Kind A2", p["oa"]["id"])
    p["ob"] = seite(r, "Platzhalter Ordner B")
    p["b1"] = seite(r, "Platzhalter Kind B1", p["ob"]["id"], 0)
    p["b2"] = seite(u.adm, "Platzhalter Fremd B2", p["ob"]["id"], 1)
    p["oe"] = seite(u.adm, "Platzhalter Offen")
    assert u.adm.put(f"/api/wiki/pages/{p['oe']['id']}/share", json={"is_public": True, "public_children": True}).status_code == 200
    buf = io.BytesIO()
    Image.new("RGB", (640, 480), (40, 90, 160)).save(buf, "JPEG")
    buf.seek(0)
    d = r.post("/api/wiki/files", data={"file": (buf, "platzhalter.jpg")}, headers=H, content_type="multipart/form-data")
    assert d.status_code == 200 and d.json["kind"] == "image", d.get_json()
    # Zwei Seiten mit demselben Bild: am Rechner und am Telefon je eine – die Sitzung am Rechner hält ihr Schreibrecht an
    # „Bild“ noch, bis ihr Herzschlag ausbleibt.
    for k, titel in (("bild", "Platzhalter Bild"), ("bild2", "Platzhalter Bild Telefon")):
        p[k] = seite(r, titel, inhalt=f"Absatz davor.\n\n![Platzhalterbild]({d.json['url']})\n\nAbsatz danach.")
    p["bild_url"] = d.json["url"]
    return p, r


def baum(c):
    return {x["id"]: x for x in c.get("/api/wiki/tree").json["pages"]}


def test_dienst():
    """Die Pläne, die der Dialog schickt, an der bestehenden Schnittstelle – der Server entscheidet wie beim Ziehen."""
    from einfuehrung_browser import PASSWORT, Umgebung, mail
    with Umgebung() as u:
        p, r = aufbauen(u)
        i = {k: v["id"] for k, v in p.items() if isinstance(v, dict)}
        t = baum(r)
        # Rechte der Baumzeilen (Grundlage der Menüeinträge und Ausgrauungen).
        assert t[i["a1"]]["can_delete"] and not t[i["b2"]]["can_delete"] and not t[i["oe"]]["can_create"], t
        # „Nach „Fremd B2““ unter Ordner B: nur die eigene Seite wandert.
        assert r.put("/api/wiki/reorder", json={"items": [{"id": i["a1"], "parent_id": i["ob"], "position": 2}]}).status_code == 200
        t = baum(r)
        assert (t[i["a1"]]["parent_id"], t[i["a1"]]["position"]) == (i["ob"], 2)
        # „An den Anfang“ unter Ordner B müsste „Fremd B2“ mitschieben – das darf der Redakteur nicht.
        plan = [{"id": i["a2"], "parent_id": i["ob"], "position": 0}, {"id": i["b1"], "parent_id": i["ob"], "position": 1},
                {"id": i["b2"], "parent_id": i["ob"], "position": 2}]
        a = r.put("/api/wiki/reorder", json={"items": plan})
        assert a.status_code == 403 and "Ersteller" in a.json["error"], a.get_json()
        assert baum(r)[i["a2"]]["parent_id"] == i["oa"], "nichts geschrieben"
        # Unter die eigene Unterseite: abgewiesen.
        a = r.put("/api/wiki/reorder", json={"items": [{"id": i["oa"], "parent_id": i["a2"], "position": 0}]})
        assert a.status_code == 400 and "unter sich selbst" in a.json["error"], a.get_json()
        # In einen für alle Angemeldeten freigegebenen Abschnitt nur die Wiki-Verwaltung.
        a = r.put("/api/wiki/reorder", json={"items": [{"id": i["a2"], "parent_id": i["oe"], "position": 0}]})
        assert a.status_code == 403 and "Wiki-Verwaltung" in a.json["error"], a.get_json()
        # Ein Mitglied verschiebt nichts.
        m = u._anmelden(mail("mitglied"), PASSWORT)
        assert m.put("/api/wiki/reorder", json={"items": [{"id": i["a2"], "parent_id": None, "position": 9}]}).status_code == 403
        # Die Wiki-Verwaltung darf den ganzen Plan.
        v = u._anmelden(mail("wikiverwaltung"), PASSWORT)
        assert v.put("/api/wiki/reorder", json={"items": plan}).status_code == 200
        t = baum(v)
        assert [t[i[k]]["position"] for k in ("a2", "b1", "b2")] == [0, 1, 2] and t[i["a2"]]["parent_id"] == i["ob"]
    print("Dienst bestanden.")


# --- 3. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def tipp(s, sel, sek=5):
    """Wie s.klick, wartet aber bis zu sek Sekunden, bis die Mitte des Ziels frei ist: Ein Menü oder eine Leiste, die
    mit Übergang erscheint, lässt den ersten Versuch auf einem langsamen Rechner danebengehen (CI am 07.12.2026, rot an
    „Abbrechen“ der Zuschneide-Leiste; unter Last auch an „Verschieben“ im Seitenmenü). Liefert den letzten Befund oder
    None; ein verfehlter erster Versuch steht im Protokoll."""
    ende = time.monotonic() + sek
    erster = True
    while True:
        befund = s.klick(sel)
        if befund is None or time.monotonic() > ende:
            return befund
        if erster:
            print("Hinweis, erster Versuch:", befund)
            erster = False
        s.b.warten(0.2)


def oeffnen(s, pfad, warten="document.querySelector('.wiki-head') && document.querySelector('#tree li')"):
    s.oeffnen(pfad, warten=0.5)
    assert da(s, warten, 15), pfad
    angebot_aus(s)


def angebot_aus(s):
    """Das Angebot der Einführung erscheint für neue Konten – manchmal erst nach dem Laden und dann als Leiste über den
    unteren Einträgen eines Menüs bzw. einer Ecke des Zuschnitts (CI 07.12.2026). Für die Tests entfernen, auch wenn es
    später kommt – samt dem Platz, den die Seite für die Leiste freihält (html.fuehrung-leiste, --fuehrung-hoehe): Seit der
    zweiten Folgerunde zu Phase 6 enden Menüs über dieser Leiste und rollen in sich (CI 08.12.2026)."""
    s.js("""(() => {
      const w = document.documentElement;
      const aus = () => {
        document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove());
        if (document.querySelector('.fuehrung-blase')) return;          // eine laufende Übung behält ihre Leiste
        if (w.classList.contains('fuehrung-leiste')) w.classList.remove('fuehrung-leiste');
        if (w.style.getPropertyValue('--fuehrung-hoehe')) w.style.removeProperty('--fuehrung-hoehe');
      };
      if (!window.testOhneAngebot) {
        window.testOhneAngebot = new MutationObserver(aus);
        window.testOhneAngebot.observe(document.body, { childList: true });
        window.testOhneAngebot.observe(w, { attributes: true, attributeFilter: ['class', 'style'] });
      }
      aus();
      return true; })()""")


def taste(s, key, code, vk, mod=0, text=None):
    """Eine Taste mit Umschalt (8), Strg (2) oder Alt (1); text für Enter, damit der Browser einen Knopf auslöst."""
    for art in ("keyDown", "keyUp"):
        extra = {"text": text} if text and art == "keyDown" else {}
        s.b.rufen("Input.dispatchKeyEvent", type=art, key=key, code=code, windowsVirtualKeyCode=vk, modifiers=mod, **extra)


def enter(s):
    taste(s, "Enter", "Enter", 13, text="\r")


def tab(s):
    taste(s, "Tab", "Tab", 9)


PFEIL = {"links": ("ArrowLeft", 37), "rechts": ("ArrowRight", 39), "hoch": ("ArrowUp", 38), "runter": ("ArrowDown", 40)}


def pfeil(s, richtung, mod=0):
    key, vk = PFEIL[richtung]
    taste(s, key, key, vk, mod)


def fokus(s):
    return s.js("(() => { const a = document.activeElement; return a ? (a.id || a.className || a.tagName) + '|' + "
                "(a.textContent || '').trim().slice(0, 60) : ''; })()")


def fehlerfrei(s, wo):
    s.sammeln()
    assert not s.fehler, (wo, s.fehler)
    assert not s.js("document.documentElement.scrollWidth > innerWidth"), (wo, "waagerechter Bildlauf")


def optionen(s, sel):
    return s.js(f"[...document.querySelectorAll('{sel} option')].map((o) => [o.value, o.textContent, o.disabled])")


def menue_eintrag_per_tastatur(s, text):
    """Im offenen Menü mit ↓ bis zum Eintrag gehen und Enter drücken."""
    assert da(s, "document.querySelector('.tree-menu button') && document.activeElement.closest('.tree-menu')")
    for _ in range(12):
        if s.js("document.activeElement.textContent.trim()") == text:
            break
        pfeil(s, "runter")
    assert s.js("document.activeElement.textContent.trim()") == text, fokus(s)
    enter(s)


DIALOG_OFFEN = "document.getElementById('dlg').open && document.getElementById('vs-ziel')"
DIALOG_ZU = "!document.getElementById('dlg').open"


def reorder_anfragen(u):
    return sum(1 for m, pfad, _ in u.protokoll if m == "PUT" and pfad == "/api/wiki/reorder")


def verschieben_maus(s, u, p):
    """1280 Maus, nur Tastatur: A1 aus Ordner A hinter „Fremd B2“ in Ordner B; Ordner A nicht unter die eigene
    Unterseite."""
    i = {k: v["id"] for k, v in p.items() if isinstance(v, dict)}
    oeffnen(s, f"/stroemipedia/{p['a1']['slug']}")
    # Ziehen bleibt: eigene Zeilen ziehbar, die fremde nicht.
    zieh = s.js("Object.fromEntries([...document.querySelectorAll('#tree li')].map((li) => [li.dataset.id, "
                "li.querySelector(':scope > .row').draggable]))")
    assert zieh[str(i["a1"])] and not zieh[str(i["b2"])], zieh
    # „⋯“ der Zeile A1 mit der Tastatur: Fokus, Enter, ↓ bis „Verschieben“, Enter.
    s.js(f"document.querySelector('#tree li[data-id=\"{i['a1']}\"] > .row .row-menu').focus(); true")
    enter(s)
    menue_eintrag_per_tastatur(s, "Verschieben")
    assert da(s, DIALOG_OFFEN)
    assert da(s, "document.activeElement.id === 'vs-ziel'"), fokus(s)
    assert s.js("document.querySelector('#dlg h2').textContent") == "Seite „Platzhalter Kind A1“ verschieben"
    z = {w: (t, aus) for w, t, aus in optionen(s, "#vs-ziel")}
    assert z[""] == ("– oberste Ebene –", False), z
    assert z[str(i["a1"])][1] and z[str(i["oe"])][1], "die Seite selbst und der freigegebene Abschnitt sind ausgegraut"
    assert not z[str(i["ob"])][1] and not z[str(i["oa"])][1], z
    assert z[str(i["a2"])][0] == "  Platzhalter Kind A2", z          # eingerückt wie beim Import
    # Heutige Lage vorgewählt: erste unter Ordner A.
    assert s.js("document.getElementById('vs-ziel').value") == str(i["oa"])
    assert s.js("document.getElementById('vs-stelle').value") == "anfang"
    # Ziel Ordner B: „An den Anfang“ und „Nach B1“ schöben „Fremd B2“ mit – ausgegraut, mit Satz; vorgewählt „Ans Ende“.
    assert s.waehlen("#vs-ziel", str(i["ob"])) is None
    st = optionen(s, "#vs-stelle")
    assert st == [["anfang", "An den Anfang", True], [str(i["b1"]), "Nach „Platzhalter Kind B1“", True],
                  [str(i["b2"]), "Nach „Platzhalter Fremd B2“", False], ["ende", "Ans Ende", False]], st
    assert s.js("document.getElementById('vs-stelle').value") == "ende"
    assert "Seiten anderer" in s.js("document.getElementById('vs-grund').textContent")
    # Weiter nur mit der Tastatur: Tab auf „Position“, „Nach Fremd B2“ wählen, Tab, Tab auf „Verschieben“, Enter.
    s.js("document.getElementById('vs-ziel').focus(); true")
    tab(s)
    assert s.js("document.activeElement.id") == "vs-stelle", fokus(s)
    assert s.waehlen("#vs-stelle", str(i["b2"])) is None
    tab(s)
    tab(s)
    assert s.js("document.activeElement.id") == "vs-ok", fokus(s)
    enter(s)
    assert da(s, DIALOG_ZU)
    assert da(s, f"document.querySelector('#tree li[data-id=\"{i['ob']}\"] li[data-id=\"{i['a1']}\"]')")
    # Fokus auf der verschobenen Zeile, Reihenfolge im Baum B1, Fremd B2, A1; Toast mit Gegenstand.
    assert da(s, f"document.activeElement === document.querySelector('#tree li[data-id=\"{i['a1']}\"] > .row > a')"), fokus(s)
    reihe = s.js(f"[...document.querySelectorAll('#tree li[data-id=\"{i['ob']}\"] > ul > li')].map((li) => +li.dataset.id)")
    assert reihe == [i["b1"], i["b2"], i["a1"]], reihe
    assert da(s, "document.getElementById('toast').textContent.includes('„Platzhalter Kind A1“ verschoben')")
    t = baum(u.adm)
    assert (t[i["a1"]]["parent_id"], t[i["a1"]]["position"]) == (i["ob"], 2), t[i["a1"]]
    # Die offene Seite bleibt offen, ihr Pfad stimmt.
    assert s.js("location.pathname") == f"/stroemipedia/{p['a1']['slug']}"
    assert da(s, "document.querySelector('.wiki-head .krumen').textContent.includes('Platzhalter Ordner B')")
    # Ordner A: weder er selbst noch seine Unterseite sind Ziel – und mit Gewalt gewählt, geht nichts zum Server.
    s.js(f"document.querySelector('#tree li[data-id=\"{i['oa']}\"] > .row .row-menu').focus(); true")
    enter(s)
    menue_eintrag_per_tastatur(s, "Verschieben")
    assert da(s, DIALOG_OFFEN) and da(s, "document.activeElement.id === 'vs-ziel'")
    z = {w: aus for w, _, aus in optionen(s, "#vs-ziel")}
    assert z[str(i["oa"])] and z[str(i["a2"])] and not z[str(i["ob"])], z
    assert "Ihre Unterseite kommt mit." in s.js("document.querySelector('#dlg .help').textContent")
    vorher = reorder_anfragen(u)
    s.js(f"(() => {{ const z = document.getElementById('vs-ziel'); z.value = '{i['a2']}';"
         " z.dispatchEvent(new Event('change', { bubbles: true })); })()")
    assert all(aus for _, _, aus in optionen(s, "#vs-stelle"))
    s.js("document.getElementById('vs-ok').focus(); true")
    enter(s)
    assert da(s, "document.getElementById('vs-stelle').getAttribute('aria-invalid') === 'true'")
    assert "nicht verschieben" in s.js("document.getElementById('vs-stelle-fehler').textContent")
    assert reorder_anfragen(u) == vorher, "unerlaubtes Ziel ging an den Server"
    # Esc schließt, der Fokus geht zurück auf „⋯“ der Zeile.
    s.taste()
    assert da(s, DIALOG_ZU)
    assert da(s, f"document.activeElement === document.querySelector('#tree li[data-id=\"{i['oa']}\"] > .row .row-menu')"), fokus(s)
    assert baum(u.adm)[i["oa"]]["parent_id"] is None
    fehlerfrei(s, "Verschieben 1280")


def verschieben_finger(s, u, p):
    """360 Touch, Seitenmenü: A2 auf die oberste Ebene ans Ende; Fokus danach auf „⋯“ der Seite – am Telefon steht es
    seit Plan Phase 6 (F24) in der Suchzeile (#wiki-mehr), die Artikel-Leiste entfällt dort."""
    i = {k: v["id"] for k, v in p.items() if isinstance(v, dict)}
    oeffnen(s, f"/stroemipedia/{p['a2']['slug']}")
    assert s.klick("#wiki-mehr") is None
    assert da(s, "document.querySelector('.tree-menu [data-a=\"move\"]')")
    befund = tipp(s, ".tree-menu [data-a=\"move\"]")
    assert befund is None, befund
    assert da(s, DIALOG_OFFEN)
    assert da(s, "document.activeElement.id === 'vs-ziel'"), fokus(s)
    # Tippflächen im Dialog (gemessen) und ein Tipp auf die Mitte trifft.
    groessen = s.js("['vs-ziel', 'vs-stelle', 'vs-ok'].map((id) => { const b = document.getElementById(id).getBoundingClientRect();"
                    " return [id, Math.round(b.width), Math.round(b.height)]; })"
                    ".concat([[...document.querySelectorAll('#dlg [data-close]')].map((k) => Math.round(k.getBoundingClientRect().height))])")
    assert all(h >= 44 for _, _, h in groessen[:3]) and all(h >= 44 for h in groessen[3]), groessen
    assert s.waehlen("#vs-ziel", "") is None
    assert s.js("document.getElementById('vs-stelle').value") == "ende"
    assert s.klick("#vs-ok") is None
    assert da(s, DIALOG_ZU)
    assert da(s, "document.activeElement && document.activeElement.id === 'wiki-mehr'"), fokus(s)
    t = baum(u.adm)
    assert t[i["a2"]]["parent_id"] is None, t[i["a2"]]
    assert da(s, f"document.querySelector('#tree > ul > li[data-id=\"{i['a2']}\"]')")
    assert da(s, "!document.querySelector('.wiki-head .krumen').textContent.includes('Platzhalter Ordner A')")
    fehlerfrei(s, "Verschieben 360")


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


def editor_bild(s, p, k="bild"):
    """Seite „Bild“ im Editor öffnen, Bild antippen/anklicken, „Bild zuschneiden“."""
    oeffnen(s, f"/stroemipedia/{p[k]['slug']}")
    assert bearbeiten(s) is None
    bild = "document.querySelector('.toastui-editor-ww-container .ProseMirror img')"
    assert da(s, f"{bild} && {bild}.complete && {bild}.getBoundingClientRect().width > 100", 15)
    assert s.klick(".toastui-editor-ww-container .ProseMirror img") is None
    assert da(s, "document.querySelector('[data-act=crop]') && document.querySelector('[data-act=crop]').getClientRects().length")
    assert s.klick("[data-act=crop]") is None
    assert da(s, "document.querySelector('.ed-crop-rahmen')")


RAHMEN = """(() => { const h = document.querySelector('.ed-crop').getBoundingClientRect(),
  r = document.querySelector('.ed-crop-rahmen').getBoundingClientRect();
  return { x: (r.left - h.left) / h.width, y: (r.top - h.top) / h.height, b: r.width / h.width, h: r.height / h.height,
           hw: h.width, hh: h.height }; })()"""


def nah(a, b, eps=0.004):
    return all(abs(a[k] - b[k]) <= eps for k in ("x", "y", "b", "h"))


ECKEN = """((rand) => { const h = document.querySelector('.ed-crop').getBoundingClientRect();
  const lage = { lo: [h.left, h.top, 1, 1], ro: [h.right, h.top, -1, 1], lu: [h.left, h.bottom, 1, -1],
                 ru: [h.right, h.bottom, -1, -1] };
  const aus = {};
  for (const [ecke, [x0, y0, sx, sy]] of Object.entries(lage)) {
    const el = document.querySelector('.ed-crop-ecke.ecke-' + ecke), g = el.getBoundingClientRect();
    // Proben innen am Rand der Fläche (0,5 px und rand − 0,5 px vom Eck) und in ihrer Mitte.
    const punkte = [[0.5, 0.5], [rand - 0.5, 0.5], [0.5, rand - 0.5], [rand - 0.5, rand - 0.5], [rand / 2, rand / 2]];
    aus[ecke] = { griff: [Math.round(g.width), Math.round(g.height)],
      flaeche: getComputedStyle(el, '::before').width,
      trifft: punkte.every(([dx, dy]) => document.elementFromPoint(x0 + sx * dx, y0 + sy * dy) === el),
      // Was statt der Ecke getroffen wird – nur zur Fehlersuche in der Meldung.
      wer: punkte.map(([dx, dy]) => { const t = document.elementFromPoint(x0 + sx * dx, y0 + sy * dy);
                                      return t === el ? '' : t ? `${t.tagName}.${t.className}` : 'nichts'; }).join(' ').trim(),
      daneben: document.elementFromPoint(x0 + sx * (rand + 2), y0 + sy * (rand + 2)) !== el };
  }
  return aus; })"""


def zuschneiden_maus(s, u, p):
    """1280 Maus: Rahmen hat den Fokus und einen Namen, Ecken 24 px, Tasten mit Grenzen, pointercancel, Enter schneidet."""
    editor_bild(s, p)
    assert da(s, "document.activeElement === document.querySelector('.ed-crop-rahmen')"), fokus(s)
    name = s.js("document.querySelector('.ed-crop-rahmen').getAttribute('aria-label')")
    assert name == "Bildausschnitt – Pfeiltasten verschieben, Umschalt + Pfeiltasten ändern die Größe", name
    # Kurz warten, bis nichts mehr über den Ecken liegt (das Bildmenü und ein Toast des Editors verschwinden mit
    # Übergang; im CI lag einmal etwas über der Ecke rechts unten).
    da(s, f"Object.values({ECKEN}(24)).every((e) => e.trifft)", 5)
    ecken = s.js(ECKEN + "(24)")
    assert all(e["griff"] == [16, 16] and e["flaeche"] == "24px" and e["trifft"] and e["daneben"] for e in ecken.values()), ecken
    assert nah(s.js(RAHMEN), {"x": 0, "y": 0, "b": 1, "h": 1})
    # Am Bildrand bleibt der Rahmen stehen (Grenzen wie beim Ziehen).
    pfeil(s, "links")
    pfeil(s, "hoch")
    assert nah(s.js(RAHMEN), {"x": 0, "y": 0, "b": 1, "h": 1})
    # Umschalt + Strg + ←: 10 % schmaler; Strg + →: 10 % nach rechts; Umschalt + ↑ dreimal: 3 % niedriger; ↓: 1 % runter.
    pfeil(s, "links", 8 | 2)
    pfeil(s, "rechts", 2)
    for _ in range(3):
        pfeil(s, "hoch", 8)
    pfeil(s, "runter")
    soll = {"x": 0.1, "y": 0.01, "b": 0.9, "h": 0.97}
    assert da(s, f"(() => {{ const r = {RAHMEN}; return Math.abs(r.y - 0.01) < 0.004; }})()"), s.js(RAHMEN)
    assert nah(s.js(RAHMEN), soll), s.js(RAHMEN)
    # Weiter nach rechts als bis zum Rand geht es nicht.
    pfeil(s, "rechts", 2)
    assert nah(s.js(RAHMEN), soll), s.js(RAHMEN)
    ansage = s.js("document.querySelector('.ed-crop-leiste [role=status]').textContent")
    assert ansage == "Ausschnitt 90 % breit, 97 % hoch, 10 % von links, 1 % von oben", ansage
    # Ziehen mit der Maus, dann bricht der Browser die Geste ab: Der Rahmen steht wie vorher, weitere Bewegung wirkt nicht.
    r = s.js("(() => { const b = document.querySelector('.ed-crop-rahmen').getBoundingClientRect();"
             " return [b.left + b.width / 2, b.top + b.height / 2]; })()")
    s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=r[0], y=r[1])
    s.b.rufen("Input.dispatchMouseEvent", type="mousePressed", x=r[0], y=r[1], button="left", clickCount=1)
    s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=r[0] - 30, y=r[1], button="left", buttons=1)
    assert da(s, f"(() => {{ const r = {RAHMEN}; return r.x < 0.09; }})()"), s.js(RAHMEN)
    s.js("document.querySelector('.ed-crop-rahmen').dispatchEvent(new PointerEvent('pointercancel',"
         " { pointerId: 1, pointerType: 'mouse', bubbles: true })); true")
    assert nah(s.js(RAHMEN), soll), s.js(RAHMEN)
    s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=r[0] - 60, y=r[1], button="left", buttons=1)
    s.b.rufen("Input.dispatchMouseEvent", type="mouseReleased", x=r[0] - 60, y=r[1], button="left", clickCount=1)
    assert nah(s.js(RAHMEN), soll), s.js(RAHMEN)
    # Ein neues Ziehen geht danach wieder (kein hängender Zustand) – und mit pointerup bleibt der neue Stand.
    s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=r[0], y=r[1])
    s.b.rufen("Input.dispatchMouseEvent", type="mousePressed", x=r[0], y=r[1], button="left", clickCount=1)
    s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=r[0] - 1000, y=r[1], button="left", buttons=1)
    s.b.rufen("Input.dispatchMouseEvent", type="mouseReleased", x=r[0] - 1000, y=r[1], button="left", clickCount=1)
    gezogen = s.js(RAHMEN)
    assert nah(gezogen, {"x": 0, "y": 0.01, "b": 0.9, "h": 0.97}), gezogen
    # Fokus zurück auf den Rahmen, Strg + → wieder auf 10 %, Enter schneidet: neue Datei 576 × 465, das Bild zeigt darauf.
    s.js("document.querySelector('.ed-crop-rahmen').focus(); true")
    pfeil(s, "rechts", 2)
    assert nah(s.js(RAHMEN), soll), s.js(RAHMEN)
    vorher = len(u.protokoll)
    enter(s)
    assert da(s, "!document.querySelector('.ed-crop-rahmen')", 15)
    assert any(m == "POST" and pfad == "/api/wiki/files/zuschnitt" for m, pfad, _ in u.protokoll[vorher:])
    bild = "document.querySelector('.toastui-editor-ww-container .ProseMirror img')"
    assert da(s, f"{bild} && !{bild}.getAttribute('src').startsWith({json.dumps(p['bild_url'])}) && {bild}.complete"
                 f" && {bild}.naturalWidth > 0", 15), s.js(f"{bild}.getAttribute('src')")
    assert s.js(f"[{bild}.naturalWidth, {bild}.naturalHeight]") == [576, 465]
    # Der Fokus landet im Text, nicht im Leeren.
    assert s.js("!!document.activeElement.closest('.ProseMirror')"), fokus(s)
    # Abbrechen mit Esc, auch wenn vorher Tasten gedrückt wurden: nichts geht an den Server.
    assert s.klick(".toastui-editor-ww-container .ProseMirror img") is None
    assert da(s, "document.querySelector('[data-act=crop]') && document.querySelector('[data-act=crop]').getClientRects().length")
    assert s.klick("[data-act=crop]") is None
    assert da(s, "document.activeElement === document.querySelector('.ed-crop-rahmen')")
    pfeil(s, "links", 8)
    vorher = len(u.protokoll)
    s.taste()
    assert da(s, "!document.querySelector('.ed-crop-rahmen')")
    assert not any(pfad == "/api/wiki/files/zuschnitt" for _, pfad, _ in u.protokoll[vorher:])
    fehlerfrei(s, "Zuschneiden 1280")


def zuschneiden_finger(s, p):
    """360 Touch: Ecken 44 px Trefferfläche (Proben innen an den Kanten und in der Mitte), der Griff bleibt 16 px; Knöpfe der
    Leiste 44 px."""
    editor_bild(s, p, "bild2")
    # Kurz warten, bis nichts mehr über den Ecken liegt (das Bildmenü und ein Toast des Editors verschwinden mit
    # Übergang; im CI lag einmal etwas über der Ecke rechts unten).
    da(s, f"Object.values({ECKEN}(44)).every((e) => e.trifft)", 5)
    ecken = s.js(ECKEN + "(44)")
    assert all(e["griff"] == [16, 16] and e["flaeche"] == "44px" and e["trifft"] and e["daneben"] for e in ecken.values()), ecken
    knoepfe = s.js("[...document.querySelectorAll('.ed-crop-leiste button')].map((k) => { const b = k.getBoundingClientRect();"
                   " return [Math.round(b.width), Math.round(b.height), b.right <= innerWidth]; })")
    assert all(w >= 44 and h >= 44 and drin for w, h, drin in knoepfe), knoepfe
    # Die Leiste hält rechts Abstand zur Fensterkante wie links.
    assert s.js("innerWidth - document.querySelector('.ed-crop-leiste').getBoundingClientRect().right >= 7.5")
    # Ein Finger an der Ecke rechts unten zieht sie (Tipp mitten in die Trefferfläche, 22 px vom Eck).
    h = s.js("(() => { const b = document.querySelector('.ed-crop').getBoundingClientRect(); return [b.right, b.bottom, b.width]; })()")
    x, y = h[0] - 22, h[1] - 22
    # Wie ein Finger: in Schritten, am Ende kurz still. Ein Zug ohne Zeit hätte unendliche Geschwindigkeit – Chromium
    # nähme ihn als Wischen und schluckte den nächsten Tipp (Tipp hält ein Wischen an), hier den auf „Abbrechen“.
    s.b.rufen("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
    for k in range(1, 6):
        s.b.rufen("Input.dispatchTouchEvent", type="touchMove", touchPoints=[{"x": x - h[2] / 2 * k / 5, "y": y}])
        s.b.warten(0.03)
    s.b.warten(0.3)
    s.b.rufen("Input.dispatchTouchEvent", type="touchMove", touchPoints=[{"x": x - h[2] / 2, "y": y}])
    s.b.warten(0.1)
    s.b.rufen("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
    assert da(s, f"(() => {{ const r = {RAHMEN}; return r.b < 0.6 && r.b > 0.4 && r.x === 0; }})()"), s.js(RAHMEN)
    befund = tipp(s, ".ed-crop-leiste [data-crop=weg]")
    assert befund is None, befund
    assert da(s, "!document.querySelector('.ed-crop-rahmen')")
    fehlerfrei(s, "Zuschneiden 360")


def uebung(u):
    """Übung (Redakteur): „Verschieben“ steht an der eigenen Übungsseite, ändert aber nichts – Antwort am Feld."""
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        vorher = reorder_anfragen(u)
        s.oeffnen(u.adresse("wiki", "redakteur"), warten=0.5)
        zeile = "#tree li[data-id=\"910000003\"] > .row"
        assert da(s, f"document.querySelector('{zeile}')", 15)
        s.js(f"document.querySelector('{zeile} .row-menu').click(); true")
        assert da(s, "document.querySelector('.tree-menu [data-a=\"move\"]')")
        s.js("document.querySelector('.tree-menu [data-a=\"move\"]').click(); true")
        assert da(s, DIALOG_OFFEN)
        assert s.waehlen("#vs-ziel", "") is None
        s.js("document.getElementById('vs-ok').click(); true")
        assert da(s, "document.getElementById('vs-ziel-fehler') && document.getElementById('vs-ziel-fehler').textContent"
                     " === 'In der Übung nicht verfügbar.'"), s.js("document.getElementById('dlg').innerText")
        assert s.js("document.getElementById('vs-ok').disabled") is False
        assert reorder_anfragen(u) == vorher, "die Übung schrieb an den Server"
        s.taste()
        assert da(s, DIALOG_ZU)
        fehlerfrei(s, "Übung")
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        p, _ = aufbauen(u)
        s = u.seite("redakteur", 1280, 900, False, angebot=False)
        try:
            verschieben_maus(s, u, p)
            print("Verschieben 1280 bestanden.")
            zuschneiden_maus(s, u, p)
            print("Zuschneiden 1280 bestanden.")
        finally:
            s.schliessen()
        s = u.seite("redakteur", 360, 780, True, angebot=False)
        try:
            verschieben_finger(s, u, p)
            print("Verschieben 360 bestanden.")
            zuschneiden_finger(s, p)
            print("Zuschneiden 360 bestanden.")
        finally:
            s.schliessen()
        uebung(u)
        print("Übung bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_dienst()
    test_browser()
    print(json.dumps({"ok": True}))
