"""UI/UX-Audit, Paket P1 „Datenverlust und Fehlbedienung“ – Strömipedia (Verhalten im Browser):
python tests/test_ux_p1_wiki.py  oder  pytest tests/test_ux_p1_wiki.py

L3-01  Die Aktionen eines Kommentars überlappen sich am Finger nicht (umbrechende Zeilen mit Abstand nach der Höhe der
       Tippfläche): Ein Tipp auf Ober-, Unterkante und Mitte jeder Aktion trifft sie selbst. „Erledigt“ meldet sich mit
       einem Toast samt „Rückgängig“, der den Kommentar wieder öffnet.
WI-02  „Verwerfen“ einer neuen Seite fragt wie das Verlassen („Neue Seite verwerfen?“) – nur, wenn schon etwas eingegeben
       ist. Bei 280 px läuft die Knopfreihe nicht über „☰“: „Verwerfen“ steht dann im Menü „⋯“, mit derselben Rückfrage.
WI-03  Bis 420 px steht der Speicherstand als Zeichen an „⋯“, der volle Text im zugänglichen Namen und im Menü „⋯“;
       darüber steht „Nicht gespeichert“ ganz da (Prüfung P1-B01: 375 und 390 px schnitten ihn ab). Scheitert das
       Speichern (auch ohne Netz), sagt es ein Toast – auch nach einer Meldung ohne Punkt in eigenen Sätzen (P1-A03).
WI-01  Die Kontextleiste einer Tabelle steht an der angetippten Zelle (mit der Maus unter oder über ihr, ohne sie zu
       decken); am Finger bis 640 px Breite bzw. bis 500 px Höhe dockt sie unten im sichtbaren Bereich an. Die angetippte
       Zelle ist markiert; der Rahmen liegt nie über der klebenden Kopfzeile (P1-B02). Wandert die Schreibmarke mit Pfeil
       oder Tab, gehen Rahmen und Leiste mit – „Zeile löschen“ trifft die markierte Zeile –, verlässt sie die Tabelle,
       schließt die Leiste (P1-A01).
L4-03 (Tab verlässt den Editor) prüft tests/test_plan_p6_editor.py (B1 Tastatur und Liste).

Chromium über tests/einfuehrung_browser.Umgebung. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from einfuehrung_browser import Umgebung, uebersprungen

PM = "document.querySelector('#editor .toastui-editor-ww-container .ProseMirror')"
DIALOG = "document.querySelector('dialog[open] #c-titel')"
# Jede Meldung im Toast mitschreiben – er blendet sich nach Sekunden aus.
TOAST_MITSCHRIFT = """(() => { if (window.__toasts) return true; window.__toasts = [];
  const t = document.getElementById('toast');
  new MutationObserver(() => { if (t.textContent) window.__toasts.push([t.className, t.textContent]); })
    .observe(t, { childList: true, characterData: true, subtree: true, attributes: true });
  return true; })()"""
TABELLE = "\n".join(["# Platzhalter Tabellen", "", "Platzhalter Absatz vor der Tabelle.", "",
                     "| Platzhalter A | Platzhalter B | Platzhalter C |", "| --- | --- | --- |"]
                    + [f"| Zeile {i} A | Zeile {i} B | Zeile {i} C |" for i in range(1, 19)]
                    + ["", "Platzhalter Absatz nach der Tabelle.", ""])


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def oeffnen(s, pfad):
    s.oeffnen(pfad, warten=0.5)
    if s.warte("document.querySelector('#dev-hinweis')?.open", 1):
        s.js("document.querySelector('#dev-hinweis').close(); true")
    assert da(s, "document.querySelector('.wiki-head') && document.querySelector('#tree li')", 15), pfad
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")
    s.js(TOAST_MITSCHRIFT)


def toasts(s):
    return s.js("JSON.stringify(window.__toasts || [])")


def tippen_bei(s, x, y):
    """Ein Tipp (Touch) bzw. Klick (Maus) an eine Stelle des Fensters."""
    if s.touch:
        s.b.rufen("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
        s.b.rufen("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
    else:
        for art in ("mouseMoved", "mousePressed", "mouseReleased"):
            s.b.rufen("Input.dispatchMouseEvent", type=art, x=x, y=y, button="left", clickCount=1)


def seite_anlegen(c, titel, inhalt):
    r = c.post("/api/wiki/pages", json={"title": titel, "content": inhalt, "parent_id": None})
    assert r.status_code == 201, r.get_json()
    return r.json["page"]


def editor_auf(s, slug):
    oeffnen(s, f"/stroemipedia/{slug}")
    s.js("document.querySelector('#pg-edit').click(); true")
    # Hält ein schon geschlossener Browser desselben Kontos den Schreibplatz noch (sein Abmelden per Beacon kam nicht mehr
    # an), fragt die Seite „hier weitermachen?“ – wie nach einem Gerätewechsel; das ist nicht Gegenstand dieser Tests.
    if s.warte(f"document.body.classList.contains('editing') && {PM} || {DIALOG}", 20) and s.js(DIALOG):
        assert "weitermachen" in s.js(f"{DIALOG}.textContent"), s.js(f"{DIALOG}.textContent")
        assert s.klick("dialog[open] #c-ok") is None
    assert da(s, f"document.body.classList.contains('editing') && {PM}", 20), \
        ("Editor offen", s.js("[document.body.className, document.getElementById('toast').textContent, "
                              "(document.querySelector('dialog[open]') || {}).innerText]"), toasts(s))
    assert da(s, "document.querySelector('#editor .autorzeile')", 10)


def editor_zu(s):
    """Zurück in die Leseansicht (der Editor speichert dabei) – sonst hielte „Seite verlassen?“ den nächsten Aufruf an."""
    s.js("document.querySelector('#ed-read').click(); true")
    assert da(s, "!document.body.classList.contains('editing')", 15)


# --- L3-01 -----------------------------------------------------------------------------------------------------------

AKTIONEN = """(() => [...document.querySelectorAll('.c-actions')].filter((ca) => ca.getClientRects().length).slice(0, 1).map((ca) =>
  [...ca.querySelectorAll('.lnk')].map((l) => { l.scrollIntoView({ block: 'center' }); const r = l.getBoundingClientRect(),
    x = r.left + r.width / 2, trifft = (y) => { const t = document.elementFromPoint(x, y); return t === l || l.contains(t); };
    return { text: l.textContent, oben: trifft(r.top + 1), mitte: trifft(r.top + r.height / 2), unten: trifft(r.bottom - 1),
             h: Math.round(r.height), top: Math.round(r.top), links: Math.round(r.left) }; }))[0] || null)()"""


def l301_aktionen(u, c, breite, hoehe, touch):
    wo = f"L3-01 {breite}×{hoehe}{' Touch' if touch else ''}"
    p = seite_anlegen(c, f"Platzhalter Kommentare {breite}", "Platzhalter Absatz für Kommentare.\n")
    r = c.post(f"/api/wiki/pages/{p['id']}/comments", json={"body": "Platzhalter Kommentar"})
    assert r.status_code == 201, r.get_json()
    s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
    try:
        oeffnen(s, f"/stroemipedia/{p['slug']}")
        if not s.js("[...document.querySelectorAll('.c-actions')].some((ca) => ca.getClientRects().length)"):
            # Schmal stehen die Kommentare im Blatt über dem Artikel – der Knopf „Kommentare“ öffnet es.
            assert s.js("(() => { const k = [...document.querySelectorAll('button')].find((b) => b.getClientRects().length"
                        " && /Kommentare/.test(b.textContent)); if (!k) return false; k.click(); return true; })()"), wo
        assert da(s, "[...document.querySelectorAll('.c-actions')].some((ca) => ca.getClientRects().length)", 10), wo
        aktionen = s.js(AKTIONEN)
        assert [a["text"] for a in aktionen] == ["Antworten", "Bearbeiten", "Erledigt", "Löschen"], (wo, aktionen)
        for a in aktionen:
            assert a["oben"] and a["mitte"] and a["unten"], (wo, "überlappt", a, aktionen)
            if touch:
                assert a["h"] >= 44, (wo, a)
        if breite <= 300:
            assert len({a["top"] for a in aktionen}) > 1, (wo, "die Aktionen brechen hier um", aktionen)
        # „Erledigt“: Toast mit „Rückgängig“; der öffnet den Kommentar wieder.
        assert s.klick(".c-actions [data-resolve]") is None, wo
        assert da(s, "document.querySelector('#toast.mit-aktion .toast-aktion')", 5), (wo, toasts(s))
        assert s.js("document.getElementById('toast').firstChild.textContent.trim()") == "Kommentar erledigt"
        assert c.get(f"/api/wiki/pages/{p['id']}/comments").json["comments"][0]["resolved"]
        assert s.klick("#toast .toast-aktion") is None, wo
        assert da(s, "/Kommentar wieder geöffnet/.test(document.getElementById('toast').textContent)", 5), (wo, toasts(s))
        assert not c.get(f"/api/wiki/pages/{p['id']}/comments").json["comments"][0]["resolved"]
        assert da(s, "document.querySelector('.comment:not(.resolved) .c-actions [data-resolve]')?.textContent === 'Erledigt'", 5)
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
    finally:
        s.schliessen()


# --- WI-02 -----------------------------------------------------------------------------------------------------------

def neue_seite(s):
    s.js("document.querySelector('#btn-new-page').click(); true")
    assert da(s, f"document.body.classList.contains('editing') && {PM}", 20), "Editor der neuen Seite"


def eingeben(s, text):
    s.js(f"{PM}.focus(); true")
    s.b.rufen("Input.insertText", text=text)
    assert da(s, f"{PM}.textContent.includes({json.dumps(text)})", 5)


def wi02_verwerfen(u, c):
    p = seite_anlegen(c, "Platzhalter Verwerfen", "Platzhalter Absatz.\n")
    # 1280 × 900, Maus: ohne Eingabe ohne Rückfrage; mit Eingabe dieselbe Rückfrage wie beim Verlassen.
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        oeffnen(s, f"/stroemipedia/{p['slug']}")
        neue_seite(s)
        assert s.klick("#ed-cancel") is None
        assert da(s, "!document.body.classList.contains('editing')", 10), "ohne Eingabe gleich zu"
        assert not s.js(DIALOG)
        neue_seite(s)
        eingeben(s, "Platzhalter Eingabe")
        assert s.klick("#ed-cancel") is None
        assert da(s, DIALOG, 5), "Rückfrage"
        assert s.js(f"{DIALOG}.textContent") == "Neue Seite verwerfen?"
        knoepfe = s.js("[...document.querySelectorAll('dialog[open] .dlg-actions button')].map((b) => [b.textContent, b.className])")
        assert knoepfe == [["Weiter bearbeiten", "btn secondary"], ["Verwerfen", "btn danger"]], knoepfe
        assert s.klick("dialog[open] #c-no") is None
        assert da(s, f"!{DIALOG}", 5) and s.verlauf_ruhig()
        assert s.js("document.body.classList.contains('editing')")
        assert "Platzhalter Eingabe" in s.js(f"{PM}.textContent")
        assert s.klick("#ed-cancel") is None
        assert da(s, DIALOG, 5)
        assert s.klick("dialog[open] #c-ok") is None
        assert da(s, "!document.body.classList.contains('editing') && !document.querySelector('dialog[open]')", 10)
        assert s.js("location.pathname") == f"/stroemipedia/{p['slug']}"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    # 280 × 653, Touch (Fold zugeklappt): die Knopfreihe läuft nicht über „☰“, „Verwerfen“ im Menü „⋯“.
    s = u.seite("redakteur", 280, 653, True, angebot=False)
    try:
        oeffnen(s, f"/stroemipedia/{p['slug']}")
        neue_seite(s)
        assert s.js("!document.querySelector('#ed-cancel').getClientRects().length"), "Verwerfen nicht in der Reihe"
        for sel in ("#pg-baum", "#ed-more", "#ed-save"):
            pt = s.punkt(sel)
            assert pt and pt["trifft"], (sel, pt)
        assert not s.js("document.documentElement.scrollWidth > innerWidth"), "waagerechter Bildlauf"
        eingeben(s, "Platzhalter Eingabe")
        assert s.klick("#ed-more") is None
        assert da(s, "document.querySelector('.menue-schwebend [data-a=verwerfen]')", 5), "Verwerfen im Menü"
        assert s.klick(".menue-schwebend [data-a=verwerfen]") is None
        assert da(s, DIALOG, 5) and s.js(f"{DIALOG}.textContent") == "Neue Seite verwerfen?"
        assert s.klick("dialog[open] #c-ok") is None
        assert da(s, "!document.body.classList.contains('editing') && !document.querySelector('dialog[open]')", 10)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


# --- WI-03 -----------------------------------------------------------------------------------------------------------

STAND = """(() => { const st = document.querySelector('#ed-status'), r = st.getBoundingClientRect(),
  m = document.querySelector('#ed-more').getBoundingClientRect(), vor = getComputedStyle(st, '::before');
  return { stand: st.dataset.stand || '', text: st.textContent.trim(), name: st.getAttribute('aria-label') || '',
           b: Math.round(r.width), h: Math.round(r.height), farbe: getComputedStyle(st).color, zeichen: vor.content,
           an_mehr: r.left >= m.left - 2 && r.right <= m.right + 8 && r.top >= m.top - 8 && r.bottom <= m.bottom }; })()"""


def wi03_speicherstand(u, c):
    p = seite_anlegen(c, "Platzhalter Speicherstand", "Platzhalter Absatz.\n")
    s = u.seite("redakteur", 360, 740, True, angebot=False)
    try:
        editor_auf(s, p["slug"])
        s.js(f"{PM}.focus(); true")
        s.b.rufen("Input.insertText", text=" Platzhalter")
        assert da(s, "document.querySelector('#ed-status').dataset.stand === 'gespeichert'", 15), s.js(STAND)
        st = s.js(STAND)
        assert st["name"].startswith("Gespeichert") and st["name"] == st["text"], st
        assert st["b"] <= 20 and st["h"] <= 20 and st["an_mehr"] and st["zeichen"] == '"✓"', st
        # Das Menü „⋯“ nennt den vollen Stand.
        assert s.klick("#ed-more") is None
        assert da(s, "document.querySelector('.menue-schwebend .menue-stand')", 5)
        assert s.js("document.querySelector('.menue-schwebend .menue-stand').textContent").startswith("Gespeichert")
        s.taste()
        assert da(s, "!document.querySelector('.menue-schwebend')", 5)
        # Ohne Netz: „Nicht gespeichert“ als Fehler-Toast, als Zeichen „!“ und im Menü.
        s.b.rufen("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
        s.js(f"{PM}.focus(); true")
        s.b.rufen("Input.insertText", text=" offline")
        assert da(s, "document.querySelector('#ed-status').dataset.stand === 'fehler'", 15), s.js(STAND)
        assert da(s, "(window.__toasts || []).some(([k, t]) => k.includes('err') && t.startsWith('Nicht gespeichert'))", 5), toasts(s)
        st = s.js(STAND)
        assert st["name"].startswith("Nicht gespeichert") and st["zeichen"] == '"!"', st
        assert s.klick("#ed-more") is None
        assert da(s, "document.querySelector('.menue-schwebend .menue-stand.warn')", 5)
        assert s.js("document.querySelector('.menue-schwebend .menue-stand').textContent").startswith("Nicht gespeichert")
        s.taste()
        # Wieder mit Netz: das nächste Tippen speichert.
        s.b.rufen("Network.emulateNetworkConditions", offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1)
        s.js(f"{PM}.focus(); true")
        s.b.rufen("Input.insertText", text=" wieder")
        assert da(s, "document.querySelector('#ed-status').dataset.stand === 'gespeichert'", 15), s.js(STAND)
        # Eine Antwort 502 ohne JSON: Der Grund endet mit einem Satzzeichen, bevor „Dein Text …“ folgt (P1-A03). Seit
        # UI/UX-Audit TX-21 ist der Grund der Ersatztext von S.api (vorher nur „Fehler 502“).
        s.js("""(() => { window.__fetch = window.fetch; window.fetch = (u, o) => o && o.method === 'PUT' && /\\/api\\/wiki\\/pages\\//.test(u)
          ? Promise.resolve(new Response('<html>Platzhalter</html>', { status: 502, headers: { 'Content-Type': 'text/html' } }))
          : window.__fetch(u, o); return true; })()""")
        s.js("window.__toasts = []; true")
        s.js(f"{PM}.focus(); true")
        s.b.rufen("Input.insertText", text=" 502")
        assert da(s, "(window.__toasts || []).some(([k, t]) => k.includes('err') && t.startsWith('Nicht gespeichert'))", 15), toasts(s)
        meldung = next(t for k, t in s.js("window.__toasts") if t.startswith("Nicht gespeichert"))
        assert meldung.startswith("Nicht gespeichert: Der Server ist gerade nicht erreichbar (Fehler 502). Versuch es gleich "
                                  "noch einmal. Dein Text steht noch im Editor"), meldung
        s.js("window.fetch = window.__fetch; true")
        s.js(f"{PM}.focus(); true")
        s.b.rufen("Input.insertText", text=" zurueck")
        assert da(s, "document.querySelector('#ed-status').dataset.stand === 'gespeichert'", 15), s.js(STAND)
        # Bis 420 px das Zeichen (375, 390 und 412 px schnitten den Text vorher ab), darüber der ganze Text (P1-B01).
        for breite in (375, 390, 412, 430):
            s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=740, deviceScaleFactor=1, mobile=True)
            s.b.warten(0.3)
            st = s.js(STAND)
            if breite <= 420:
                assert st["b"] <= 20 and st["an_mehr"] and st["zeichen"] == '"✓"', (breite, st)
            else:
                s.js("document.querySelector('#ed-status').textContent = 'Nicht gespeichert'; true")
                voll = s.js("(() => { const st = document.querySelector('#ed-status'); return [st.scrollWidth, st.clientWidth]; })()")
                assert voll[1] >= 100 and voll[0] <= voll[1] + 1, (breite, voll)
        s.b.rufen("Emulation.setDeviceMetricsOverride", width=360, height=740, deviceScaleFactor=1, mobile=True)
        editor_zu(s)
        assert "wieder" in c.get(f"/api/wiki/pages/{p['slug']}?leise=1").json["page"]["content"]
        assert "zurueck" in c.get(f"/api/wiki/pages/{p['slug']}?leise=1").json["page"]["content"]
    finally:
        s.schliessen()
    # Breit: der Stand steht als Text da, ohne Zeichen. Eine eigene Seite – auf der ersten hielte der eben geschlossene
    # Browser den Schreibplatz noch bis zu einer Viertelminute („hier weitermachen?“).
    p = seite_anlegen(c, "Platzhalter Speicherstand breit", "Platzhalter Absatz.\n")
    s = u.seite("redakteur", 1280, 900, False, angebot=False)
    try:
        editor_auf(s, p["slug"])
        s.js(f"{PM}.focus(); true")
        s.b.rufen("Input.insertText", text=" breit")
        assert da(s, "/^Gespeichert/.test(document.querySelector('#ed-status').textContent)", 15)
        st = s.js(STAND)
        assert st["b"] > 40 and st["zeichen"] in ("none", "normal"), st
        editor_zu(s)
    finally:
        s.schliessen()


# --- WI-01 -----------------------------------------------------------------------------------------------------------

ZELLE = """((i) => { const td = PM.querySelectorAll('td')[i]; td.scrollIntoView({ block: 'center' });
  const r = td.getBoundingClientRect(); return { x: r.left + Math.min(20, r.width / 2), y: r.top + r.height / 2 }; })""".replace("PM", PM)
LEISTE = """((i) => { const c = document.querySelector('.ed-ctx'); if (!c || c.classList.contains('hidden')) return null;
  const td = PM.querySelectorAll('td')[i], z = td.getBoundingClientRect(), r = c.getBoundingClientRect();
  const vv = window.visualViewport, oben = vv ? vv.offsetTop : 0, unten = vv ? vv.offsetTop + vv.height : innerHeight;
  const knoepfe = [...c.querySelectorAll('button, select')].filter((e) => e.getClientRects().length);
  const rahmen = document.querySelector('.ed-zelle-rahmen'), m = rahmen && !rahmen.classList.contains('hidden') ? rahmen.getBoundingClientRect() : null;
  return { angedockt: c.classList.contains('angedockt'), oben: Math.round(r.top), unten: Math.round(r.bottom),
    links: Math.round(r.left), rechts: Math.round(r.right), fenster_unten: Math.round(unten),
    knoepfe: knoepfe.length, im_bild: knoepfe.filter((e) => { const q = e.getBoundingClientRect();
      return q.top >= oben - 1 && q.bottom <= unten + 1 && q.left >= -1 && q.right <= innerWidth + 1; }).length,
    deckt_zelle: !(r.bottom <= z.top + 1 || r.top >= z.bottom - 1 || r.right <= z.left || r.left >= z.right),
    zelle_im_bild: z.top >= oben && z.bottom <= unten,
    markiert: !!m && Math.abs(m.left - z.left) < 4 && Math.abs(m.top - z.top) < 4 && Math.abs(m.width - z.width) < 6 }; })""".replace("PM", PM)


# Der sichtbare Teil des Rahmens (ohne den beschnittenen) beginnt nicht über der Unterkante der Kopfzeile.
UNTER_KOPF = """((i, roh) => { const z = document.querySelector('.ed-zelle-rahmen'), m = z.getBoundingClientRect();
  const k = document.querySelector('.wiki-head').getBoundingClientRect(), td = PM.querySelectorAll('td')[i].getBoundingClientRect();
  const inset = /inset\\((\\d+(?:\\.\\d+)?)px/.exec(getComputedStyle(z).clipPath), oben = m.top + (inset ? +inset[1] : 0);
  if (roh) return { rahmen: [m.top, m.bottom], oben, kopf: [k.top, k.bottom], zelle: [td.top, td.bottom], clip: getComputedStyle(z).clipPath };
  // Am Ort der Zelle; sichtbar höchstens unterhalb der Kopfzeile (ganz beschnitten: nichts sichtbar).
  return Math.abs(m.top - td.top) < 4 && (oben >= k.bottom - 1 || oben >= m.bottom - 1); })""".replace("PM", PM)


def wi01_kontextleiste(u, c, breite, hoehe, touch):
    wo = f"WI-01 {breite}×{hoehe}{' Touch' if touch else ''}"
    p = seite_anlegen(c, f"Platzhalter Tabelle {breite}x{hoehe}", TABELLE)
    s = u.seite("redakteur", breite, hoehe, touch, angebot=False)
    try:
        editor_auf(s, p["slug"])
        andocken = touch and (breite <= 640 or hoehe <= 500)
        for i in (4, 25):                          # eine Zelle oben, eine weit unten in der Tabelle
            pt = s.js(f"{ZELLE}({i})")
            s.b.warten(0.3)
            tippen_bei(s, pt["x"], pt["y"])
            assert da(s, "document.querySelector('.ed-ctx:not(.hidden)')", 5), (wo, i)
            s.b.warten(0.6)
            lage = s.js(f"{LEISTE}({i})")
            assert lage["knoepfe"] and lage["im_bild"] == lage["knoepfe"], (wo, i, lage)
            assert lage["markiert"], (wo, i, "Zelle markiert", lage)
            assert lage["zelle_im_bild"], (wo, i, lage)
            if andocken:
                assert lage["angedockt"] and 0 <= lage["fenster_unten"] - lage["unten"] <= 16, (wo, i, lage)
            else:
                assert not lage["angedockt"] and not lage["deckt_zelle"], (wo, i, lage)
            if s.js("getComputedStyle(document.querySelector('.wiki-head')).position") == "sticky":
                # Die Zelle halb und ganz unter die klebende Kopfzeile rollen: Der Rahmen bleibt darunter (P1-B02).
                for anteil in (0.5, 1.5):
                    s.js(f"""(() => {{ const td = {PM}.querySelectorAll('td')[{i}], k = document.querySelector('.wiki-head').getBoundingClientRect();
                      window.scrollBy(0, td.getBoundingClientRect().top - k.bottom + td.getBoundingClientRect().height * {anteil}); return true; }})()""")
                    s.b.warten(0.3)
                    assert s.js(f"({UNTER_KOPF})({i})"), (wo, i, anteil, s.js(f"({UNTER_KOPF})({i}, true)"))
            s.taste()
            assert da(s, "document.querySelector('.ed-ctx').classList.contains('hidden')", 5), (wo, i)
            assert s.js("!document.querySelector('.ed-zelle-rahmen:not(.hidden)')"), wo
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
        editor_zu(s)
    finally:
        s.schliessen()


GEWAEHLT = """(() => { const z = document.querySelector('.ed-zelle-rahmen'), c = document.querySelector('.ed-ctx');
  if (!z || z.classList.contains('hidden') || c.classList.contains('hidden')) return null;
  const m = z.getBoundingClientRect(), td = [...PM.querySelectorAll('td')].find((t) => { const r = t.getBoundingClientRect();
    return Math.abs(r.left - m.left) < 4 && Math.abs(r.top - m.top) < 4 && Math.abs(r.height - m.height) < 4; });
  const n = getSelection().focusNode, e = n && (n.nodeType === 1 ? n : n.parentElement), marke = e && e.closest('td');
  return { rahmen: td ? td.textContent.trim() : '?', marke: marke ? marke.textContent.trim() : null }; })()""".replace("PM", PM)


def wi01_tastatur(u, c):
    """P1-A01 (1280, Maus): Rahmen und Leiste folgen der Schreibmarke – Pfeil runter, Tab, Tippen in der Zelle; „Zeile
    löschen“ löscht die markierte Zeile; aus der Tabelle heraus schließt die Leiste."""
    wo = "WI-01 Tastatur 1280×900"
    p = seite_anlegen(c, "Platzhalter Tabelle Tastatur", TABELLE)
    s = u.seite("redakteur", 1280, 900, False, angebot=False)

    def taste(taste, code, tastencode, mod=0):
        for art in ("keyDown", "keyUp"):
            s.b.rufen("Input.dispatchKeyEvent", type=art, key=taste, code=code, windowsVirtualKeyCode=tastencode, modifiers=mod)
        s.b.warten(0.25)
    try:
        editor_auf(s, p["slug"])
        pt = s.js(f"{ZELLE}(3)")                   # „Zeile 2 A“
        s.b.warten(0.3)
        tippen_bei(s, pt["x"], pt["y"])
        assert da(s, "document.querySelector('.ed-ctx:not(.hidden)')", 5), wo
        s.b.warten(0.4)
        assert s.js(GEWAEHLT) == {"rahmen": "Zeile 2 A", "marke": "Zeile 2 A"}, (wo, s.js(GEWAEHLT))
        taste("ArrowDown", "ArrowDown", 40)
        taste("ArrowDown", "ArrowDown", 40)
        assert s.js(GEWAEHLT) == {"rahmen": "Zeile 4 A", "marke": "Zeile 4 A"}, (wo, "Pfeil runter", s.js(GEWAEHLT))
        taste("Tab", "Tab", 9)
        assert s.js(GEWAEHLT) == {"rahmen": "Zeile 4 B", "marke": "Zeile 4 B"}, (wo, "Tab", s.js(GEWAEHLT))
        taste("Tab", "Tab", 9, 8)
        assert s.js(GEWAEHLT) == {"rahmen": "Zeile 4 A", "marke": "Zeile 4 A"}, (wo, "Umschalt+Tab", s.js(GEWAEHLT))
        # Die Zelle wächst beim Tippen (Zeilenumbruch in der Zelle) – der Rahmen wächst mit.
        hoch = s.js("document.querySelector('.ed-zelle-rahmen').getBoundingClientRect().height")
        taste("End", "End", 35)
        for _ in range(2):
            taste("Enter", "Enter", 13, 8)
        s.b.rufen("Input.insertText", text="Platzhalter")
        s.b.warten(0.3)
        assert s.js("document.querySelector('.ed-zelle-rahmen').getBoundingClientRect().height") > hoch + 20, wo
        assert s.js(GEWAEHLT)["rahmen"].startswith("Zeile 4 A"), (wo, s.js(GEWAEHLT))
        # „Zeile löschen“ trifft die markierte Zeile.
        assert s.klick(".ed-ctx [data-cmd=removeRow]") is None, wo
        s.b.warten(0.4)
        zeilen = s.js(f"[...{PM}.querySelectorAll('tbody tr')].map((r) => r.cells[0].textContent.trim())")
        assert "Zeile 2 A" in zeilen and "Zeile 3 A" in zeilen and not any(z.startswith("Zeile 4 A") for z in zeilen), (wo, zeilen)
        # Aus der Tabelle heraus (unter die letzte Zeile): Die Leiste schließt, der Rahmen geht mit.
        for _ in range(20):
            taste("ArrowDown", "ArrowDown", 40)
            if s.js("document.querySelector('.ed-ctx').classList.contains('hidden')"):
                break
        assert s.js("document.querySelector('.ed-ctx').classList.contains('hidden') && !document.querySelector('.ed-zelle-rahmen:not(.hidden)')"), \
            (wo, s.js(GEWAEHLT))
        s.sammeln()
        assert not s.fehler, (wo, s.fehler)
        editor_zu(s)
    finally:
        s.schliessen()


def test_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        from einfuehrung_browser import PASSWORT, mail
        c = u._anmelden(mail("redakteur"), PASSWORT)
        for breite, hoehe, touch in ((280, 653, True), (360, 740, True), (1280, 900, False)):
            l301_aktionen(u, c, breite, hoehe, touch)
        wi02_verwerfen(u, c)
        wi03_speicherstand(u, c)
        for breite, hoehe, touch in ((360, 740, True), (740, 360, True), (1280, 900, False)):
            wi01_kontextleiste(u, c, breite, hoehe, touch)
        wi01_tastatur(u, c)
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
