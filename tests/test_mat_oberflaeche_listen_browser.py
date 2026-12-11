"""Oberfläche der Materialablage im Browser – Listen, Sortieren, Fokus, Auswahl und Tippflächen:
python tests/test_mat_oberflaeche_listen_browser.py  oder  pytest tests/test_mat_oberflaeche_listen_browser.py

Seit Teil C2 des Umbaus „oberflaeche“ (Dezember 2026) der Materialteil der plattformweiten Plan-Dateien
(test_plan_p3_ziele, test_plan_p5_polish, test_plan_p5d_seiten, test_plan_p6_tabellen, test_plan_p6_stil,
test_plan_p6_navi, test_plan_p6_folge). Dort stand er als eigener Chromium je Seite, Größe und Rolle oder als Quelltext
von material.js/.css – hier am Bildschirm, mit einem Server, einem Chromium für die Maus und einem für den Finger: die
Größe wechselt per Emulation (test_mat_oberflaeche_browser.groesse), die Rolle über mat_welt.als.

  1. Tippflächen und Kopfzellen (Plan Phase 3, A4/A6): Übersicht, Prüfungen, Ordner – mit der Maus jedes Ziel 24 px samt
     Trefferprobe, das Layout wie mit den alten Maßen, jede Kopfzelle mit scope; am Finger (1024 und 360) 44 px.
  2. Fokusring (Phase 6, C1): Sortierkopf, Klappknopf, Prüfsumme, Dateiwahl, Personen- und Rollenwahl der Freigaben,
     „Ja/Nein/n. z.“ der Prüfung tragen den Ring der App (2 px Anthrazit, gelber Hof), nie Gelb.
  3. Sortieren (Phase 6 C4, Phase 5d F35, Feinschliff 4): Fokus nach dem Neuzeichnen zurück, Statuszeile; „Sortieren
     nach“ mit der echten Ordnung; am Telefon die Zeile über den Karten.
  4. Listen (Phase 6 F1, B6, C12, B12, F29, B13, B16, C15): enge Tabelle mit „Ablage“, Zahlmarken unter dem Zeiger,
     keine leere Kopfzelle, Zeilenköpfe im Jahresbericht, Leerzustand der Suche, Namen ohne Umbruch im Wort, Satzlänge,
     Vorschau der Lebensdauer mit Randhinweis.
  5. Seiten (Phase 5d): Prüfformulare (F16/F36), Platzhalter nach Feldbreite, „☰“ an festem Platz (F21), „Freigaben
     vergeben“ (F32) bis in den Reiter, Artikelseite (F37/F38/F40/F53), Ordner (F40/F46), Lebensdauer und Meine PSA
     (F54/F55), „in Prüfung bei dir – weiter“ (F34/F56); Zeilenbreite (Feinschliff 3).
  6. Reiter mit aria-current (Phase 6 C6), Rollenkarte und klebende Knopfzeile im Dialog „Ordner bearbeiten“ (Folgerunde
     zu Phase 6, F15 und Punkt 5), Auswahlstil der Filter, Antworten und Ergebnisse (Phase 6 F16), zuletzt die Übung:
     „Standard … (n)“ auf Prüfformulare (Phase 5d F16) und der Text am Telefon und am Rechner (Feinschliff 6).
Die übrigen Module prüfen die Plan-Dateien weiter. Alle Namen und Nummern sind Platzhalter."""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, als, formular_neu, freigeben, jpeg, katalog_grund, neuer_artikel, ordner,  # noqa: E402
                      starten)
from test_mat_bestand_browser import da, ohne_fehler, tippe  # noqa: E402
from test_mat_oberflaeche_browser import TOKEN_JS, groesse, laden, waagerecht  # noqa: E402

WEISS, ANTHRAZIT, OK, ROT_DUNKEL = "rgb(255, 255, 255)", "rgb(87, 87, 86)", "rgb(43, 122, 61)", "rgb(179, 0, 14)"
HOF = "rgba(255, 237, 0, 0.6)"
PFAD_GANZ = "Übung Gliederung / Platzhalter Lager / Platzhalter Regal"
PFAD_KURZ = "Platzhalter Lager / Platzhalter Regal"


# --- Hilfen -------------------------------------------------------------------------------------------------------------

def taste(s, key, code, vk, text=None):
    """Eine Taste wie von der Tastatur (Enter braucht text, damit ein Knopf auslöst)."""
    unten = dict(type="keyDown", key=key, code=code, windowsVirtualKeyCode=vk)
    if text:
        unten["text"] = text
    s.b.rufen("Input.dispatchKeyEvent", **unten)
    s.b.rufen("Input.dispatchKeyEvent", type="keyUp", key=key, code=code, windowsVirtualKeyCode=vk)


def tastatur(s):
    """Einmal Tab: Danach gilt die Tastatur als Eingabegerät – ein per Skript gesetzter Fokus zeigt den Ring."""
    taste(s, "Tab", "Tab", 9)


def kontrast(farbe, grund=WEISS):
    def lum(t):
        r, g, b = [int(x) / 255 for x in re.findall(r"\d+", t)[:3]]
        k = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in (r, g, b)]
        return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]
    a, b = sorted((lum(farbe), lum(grund)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def ruhig_laden(s, pfad, warten_auf="#mat-inhalt h1"):
    """Seite laden und warten, bis Bildlauf und Lage ruhen – vor Messungen, die Lagen vergleichen."""
    laden(s, pfad, warten_auf)
    s.ruhe(1.0)


# --- Aufbau ---------------------------------------------------------------------------------------------------------------

def aufbauen(u):
    """Katalog mit Standard für „Gurte“ (zwei Ja/Nein-Punkte), ein eigenes Formular des Karabiners (zwei Punkte in einer
    Gruppe), ein
    Produktbild am Gurt; „Übung Gliederung“ › „Platzhalter Lager“ › „Platzhalter Regal“ mit sechs neuen Gurten (kurze
    Nummern, 14 Zeichen), die letzten zwei dem Mitglied zugeordnet; der Prüfer liest und prüft dort, der Materialwart
    verwaltet (Umgebung); ein Prüfdurchgang; der Prüfer hat die Prüfung des ersten Gurts begonnen. Dazu eine zweite
    Gliederung mit einem Karabiner (nur für die Material-Verwaltung sichtbar)."""
    # Herkunft: test_plan_p6_tabellen.py::aufbauen, test_plan_p5d_seiten.py::aufbauen, test_plan_p6_stil.py::test_browser.
    from einfuehrung_browser import PASSWORT, mail
    adm = u.adm
    d = katalog_grund(adm)
    d["formular"] = formular_neu(adm, {"kategorie_id": d["gurte"]}, "Platzhalter-Formular Gurte",
                                 [{"text": "Platzhalter Band ohne Schäden?", "art": "yesno", "soll": "ja"},
                                  {"text": "Platzhalter Naht ohne Schäden?", "art": "yesno", "soll": "ja"}])
    formular_neu(adm, {"produkt_id": d["hms"]}, "Platzhalter-Formular Karabiner", [
        {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 1", "art": "yesno", "soll": "ja"},
        {"gruppe": "Platzhalter Gruppe", "text": "Platzhalter Punkt 2", "art": "yesno", "soll": "ja"}])
    r = adm.post(f"{API}/produkte/{d['gurt']}/bild", data={"file": (jpeg(), "gurt.jpg")}, headers=H,
                 content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    d["gid"] = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    d["lager"] = ordner(adm, d["gid"], "Platzhalter Lager")
    d["regal"] = ordner(adm, d["lager"], "Platzhalter Regal")
    freigeben(adm, d["gid"], u.ids["pruefer"], "lesen")
    # Die Prüffreigabe dauerhaft (ohne Ende): Sie hängt am Grundrecht „lesen“ – das sagt die Liste der Freigaben.
    freigeben(adm, d["gid"], u.ids["pruefer"], "pruefen", ohne_ende=True)
    # Eine zweite Gliederung mit einem Karabiner (Metall, ohne Lebensdauer) – nur die Material-Verwaltung sieht sie.
    r = adm.post(f"{API}/ordner", json={"name": "Platzhalter Gliederung Metall", "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    d["metall"] = r.json["ordner"]["id"]
    neuer_artikel(adm, d["hms"], d["metall"], serial_no="PLATZH-METALL")
    d["artikel"] = [neuer_artikel(adm, d["gurt"], d["regal"], serial_no=f"PLATZH-NR-{n:04d}", manufactured_on="2025-01")["id"]
                    for n in range(1, 7)]
    r = adm.post(f"{API}/durchgaenge", json={"folder_id": d["gid"], "titel": "Platzhalter-Durchgang"})
    assert r.status_code == 201, r.get_json()
    d["durchgang"] = r.json["durchgang"]["id"]
    for aid in d["artikel"][4:]:
        r = adm.put(f"{API}/artikel/{aid}/zuordnung", json={"user_id": u.ids["mitglied"]})
        assert r.status_code == 200, r.get_json()
    r = starten(u._anmelden(mail("pruefer"), PASSWORT), d["artikel"][0])
    assert r.status_code in (200, 201), r.get_json()
    d["pid"] = r.json["pruefung"]["id"]
    return d


# --- 1. Tippflächen und Kopfzellen (Plan Phase 3, A4/A6) ---------------------------------------------------------------------

ZIELE = [".tree .tg", ".tree .row-add", ".tree .row-menu", ".info-knopf", ".rundknopf", ".mat-sort", ".mat-ue-klapp"]
NUR_FLAECHE = {".rundknopf"}          # nur mit unsichtbar vergrößerter Fläche (::before) – gemessen über elementFromPoint
MESSEN = r"""((sels, min, quadrat) => {
  const sicht = (e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && !e.disabled
    && e.getBoundingClientRect().width > 2 && e.getBoundingClientRect().height > 2
    && !e.closest('[inert], [hidden], details:not([open]) > :not(summary)');
  const out = {};
  for (const sel of sels) {
    const els = [...document.querySelectorAll(sel)].filter(sicht);
    if (!els.length) continue;
    out[sel] = els.slice(0, 30).map((e) => {
      let r = e.getBoundingClientRect();
      if (r.top < 70 || r.bottom > innerHeight - 10) { e.scrollIntoView({ block: 'center' }); r = e.getBoundingClientRect(); }
      const x = r.left + r.width / 2, y = r.top + r.height / 2;
      const was = (dx, dy) => { const t = document.elementFromPoint(x + dx, y + dy); return t && (t === e || e.contains(t)) ? '' : `${dx},${dy}→${t ? t.tagName + '.' + String(t.className).slice(0, 30) : '–'}`; };
      const h = quadrat / 2;
      const daneben = [[0, 0], [-h, 0], [h, 0], [0, -h], [0, h], [-h, -h], [h, h], [-h, h], [h, -h]].map(([a, b]) => was(a, b)).filter(Boolean);
      return { w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10, daneben,
               name: (e.getAttribute('aria-label') || e.textContent || '').trim().slice(0, 40) };
    });
  }
  return out;
})"""
# Der Fingerabdruck des Layouts (Titel, Kopf- und Tabellenzeilen, Zeichen in den Knöpfen) – mit den alten Maßen (ALT, als
# Stilblatt darübergelegt) gleich: Die größeren Flächen verschieben nichts.
FINGERABDRUCK = r"""(() => {
  const r = (x) => { const b = x.getBoundingClientRect(); return [b.left, b.top + scrollY, b.width, b.height].map((v) => Math.round(v * 2) / 2); };
  const text = (e) => { const t = [...e.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim()); if (!t) return null;
    const g = document.createRange(); g.selectNodeContents(t); const b = g.getBoundingClientRect(); return [Math.round(b.left * 2) / 2, Math.round((b.top + scrollY) * 2) / 2]; };
  const alle = (sel, f) => [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length).slice(0, 25).map(f);
  return { titel: alle('.tree .baum-titel, .mat-tree .row > a, .mat-ue-name a', r), koepfe: alle('thead th', r), zeilen: alle('tbody tr', r),
           info: alle('.info', r), ueberschrift: alle('h1, h2', r),
           zeichen: alle('.tree .tg svg, .info-knopf svg, .tree .row-add, .tree .row-menu, .mat-sort', (e) => e.tagName === 'svg' ? r(e) : text(e)) };
})()"""
ALT = """.tree .tg { width: var(--baum-spalte) !important; margin: 0 !important; position: static !important; }
.tree .row-add, .tree .row-menu { width: 20px !important; height: 20px !important; margin: 0 0 0 2px !important; }
.tree .row { margin-right: 0 !important; }
.info-knopf { width: 22px !important; height: 22px !important; margin: -2px 0 0 4px !important; }
.mat-sort { padding: 0 !important; margin: 0 !important; }
.mat-ue-klapp { width: 22px !important; height: 22px !important; margin: 0 2px 0 0 !important; }"""
SCOPE = r"""(() => [...document.querySelectorAll('th')].map((th) => {
  const teil = th.parentElement && th.parentElement.parentElement;
  return [teil ? teil.tagName : '', th.getAttribute('scope') || '', th.textContent.trim().slice(0, 30)];
}))()"""
# Am Finger: (Mindestbreite, Mindesthöhe). Der Ordnerbaum der Materialablage hat 44 px hohe Klappzeichen; „+“ und „⋯“ im
# Baum sind in der Schublade 36 px hoch (Ausnahme der Designsprache), ab 1024 px 44.
FINGER = {".tree .tg": (44, 44), ".tree .row-add": (44, 36), ".tree .row-menu": (44, 36), ".info-knopf": (44, 44),
          ".rundknopf": (44, 44), ".mat-sort": (44, 44), ".mat-ue-klapp": (44, 44)}


def ziel_seiten(d):
    return (("Übersicht", "/materialablage", "#mat-ue .mat-ue-klapp"),
            ("Prüfungen", "/materialablage/pruefungen", "#pr-liste .mat-sort"),
            ("Ordner", f"/materialablage/ordner/{d['regal']}", "#mat-inhalt .mat-sort"))


def ziele_maus(u, d, s):
    """1280 × 900 Maus als Material-Verwaltung: Klappzeichen, „+“ und „⋯“ im Ordnerbaum, Info-„i“, Sortierknöpfe und
    Klappknopf der Übersicht mindestens 24 × 24 px, ein Klick auf jede Stelle des Quadrats um die Mitte trifft; das Layout
    steht wie mit den alten Maßen; jede Kopfzelle mit passendem scope; kein Baum und keine Leiste rollt seitwärts."""
    # Herkunft: test_plan_p3_ziele.py::maus (Übersicht, Prüfungen, Ordner) und ::test_statisch (A4 Maus-Regeln in
    # material.css, A6 Zeilenköpfe in material.js – der Rest der Datei prüft Strömipedia, Riegenkarten, Leitstelle).
    als(u, s, "matverwaltung")
    groesse(s, 1280, 900)
    gesehen = set()
    for titel, pfad, warten in ziel_seiten(d):
        ruhig_laden(s, pfad, warten)
        m = s.js(f"({MESSEN})({json.dumps(ZIELE)}, 24, 22)")
        for sel, ziele in m.items():
            gesehen.add(sel)
            for z in ziele:
                if sel not in NUR_FLAECHE:
                    assert z["w"] >= 24 and z["h"] >= 24, (titel, sel, z)
                assert not z["daneben"], (titel, sel, z)
        s.js("scrollTo(0, 0); true")
        jetzt = s.js(FINGERABDRUCK)
        s.js(f"(() => {{ const st = document.createElement('style'); st.id = 'alt-masse'; st.textContent = {json.dumps(ALT)}; document.head.append(st); return true; }})()")
        vorher = s.js(FINGERABDRUCK)
        s.js("document.querySelector('#alt-masse').remove(); true")
        for teil in jetzt:
            assert len(jetzt[teil]) == len(vorher[teil]), (titel, teil)
            for a, b in zip(jetzt[teil], vorher[teil]):
                if a is None or b is None:
                    assert a == b, (titel, teil, a, b)
                    continue
                assert all(abs(x - y) <= 1 for x, y in zip(a, b)), (titel, teil, a, b)
        koepfe = s.js(SCOPE)
        assert koepfe, (titel, "keine Kopfzellen")
        for teil, scope, text in koepfe:
            erlaubt = ("col", "colgroup") if teil == "THEAD" else ("row", "rowgroup", "col")
            assert scope in erlaubt, (titel, teil, scope, text)
        assert not waagerecht(s), titel
        assert s.js("[...document.querySelectorAll('.tree .row, .mat-side')].every((r) => r.scrollWidth <= r.clientWidth + 1)"), titel
    assert {".mat-sort", ".mat-ue-klapp", ".info-knopf"} <= gesehen, gesehen


def ziele_finger(u, d, t):
    """Am Finger (1024 × 768 und 360 × 780): dieselben Ziele 44 px (Baum in der Schublade: „+“ und „⋯“ 36 px), die
    Trefferprobe am Mittelpunkt, die Maus-Ränder des „i“ gelten nicht, kein waagerechter Bildlauf."""
    # Herkunft: test_plan_p3_ziele.py::finger (Übersicht, Prüfungen, Ordner) und ::test_statisch (Touch-Regeln in material.css).
    als(u, t, "matverwaltung")
    for breite, hoehe in ((1024, 768), (360, 780)):
        groesse(t, breite, hoehe)
        for titel, pfad, warten in ziel_seiten(d):
            ruhig_laden(t, pfad, "body" if breite < 760 and titel == "Ordner" else warten)
            m = t.js(f"({MESSEN})({json.dumps(list(FINGER))}, 44, 0)")
            for sel, ziele in m.items():
                bmin, hmin = FINGER[sel]
                if sel.startswith(".tree") and breite >= 1024:
                    hmin = 44
                for z in ziele:
                    assert z["w"] >= bmin and z["h"] >= hmin, (titel, breite, sel, z)
                    assert not z["daneben"], (titel, breite, sel, z)
            st = t.js("(() => { const i = document.querySelector('.info-knopf'); return i ? getComputedStyle(i).margin : null; })()")
            assert st in (None, "-11px -8px -11px -6px"), (titel, st)
            assert not waagerecht(t), (titel, breite)


# --- 2. Fokusring (Phase 6, C1) -----------------------------------------------------------------------------------------------

# Der Ring am Element (bzw. an dem, das ihn trägt: traeger), nachdem fokus den Fokus bekommen hat.
RING = r"""((fokus, traeger) => { const f = document.querySelector(fokus); if (!f) return null;
  f.focus(); const t = traeger ? f.closest(traeger) : f, st = getComputedStyle(t);
  return { aktiv: document.activeElement === f, stil: st.outlineStyle, breite: parseFloat(st.outlineWidth), farbe: st.outlineColor,
           versatz: parseFloat(st.outlineOffset), schatten: st.boxShadow }; })(%s, %s)"""


def ring(s, fokus, traeger=None, versatz=None, hof=True, ort=""):
    r = s.js(RING % (json.dumps(fokus), json.dumps(traeger)))
    assert r and r["aktiv"], (ort, fokus, r)
    assert r["stil"] == "solid" and r["breite"] >= 2 and r["farbe"] == ANTHRAZIT, (ort, fokus, r)
    if versatz is not None:
        assert r["versatz"] == versatz, (ort, fokus, r)
    if hof:
        assert HOF in r["schatten"], (ort, fokus, r)
    return r


def fokusring(u, d, s):
    """Mit der Tastatur steht an jedem Baustein der Ring der App – 2 px Anthrazit (7,2 : 1 auf Weiß) mit gelbem Hof, nie
    Gelb: Sortierkopf und Klappknopf außen (2 px Abstand), Prüfsumme und Dateiwahl (am Label) ebenso, die Personenwahl
    der Freigaben innen (die Liste schneidet außen ab), die Rollenkarte am Rahmen ohne Hof; „Ja/Nein/n. z.“ frei mit Hof
    innen, gewählt innerhalb des farbigen Rands. Prüfsumme, Dateiwahl und Freigaben an Markup wie aus dem Skript."""
    # Herkunft: test_plan_p6_tabellen.py::fokusring (Materialablage) und ::test_kein_gelber_ring (die Sonderregeln in
    # material.css und freigaben.css); Riegenkarten und Strömipedia prüft die Datei weiter.
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, "/materialablage/pruefungen", "#mat-inhalt thead button.mat-sort")
    tastatur(s)
    ring(s, "#mat-inhalt thead button.mat-sort[data-feld='inventar']", versatz=2, ort="sortierkopf")
    laden(s, "/materialablage", "#mat-ue button.mat-ue-klapp")
    tastatur(s)
    ring(s, "#mat-ue button.mat-ue-klapp", versatz=2, ort="klappknopf")
    s.js("""document.querySelector('#mat-inhalt').insertAdjacentHTML('beforeend', `<div id="p6-probe">
      <button type="button" class="mat-summe"><span class="mat-summe-text">platzhalter</span></button>
      <label class="btn secondary"><input type="file" class="mat-datei">Datei wählen</label>
      <ul class="mf-treffer"><li><button type="button" class="mf-person">Platzhalter Eins</button></li><li><button type="button" class="mf-person" id="p6-person">Platzhalter Zwei</button></li></ul>
      <label class="mf-vorlage"><input type="radio" name="p6" id="p6-rolle"><span><strong>Platzhalter</strong></span></label></div>`); true""")
    ring(s, "#p6-probe .mat-summe", versatz=2, ort="pruefsumme")
    ring(s, "#p6-probe .mat-datei", traeger="label", versatz=2, ort="dateiwahl")
    r = ring(s, "#p6-person", versatz=-3, ort="personenwahl")
    assert "inset" in r["schatten"], r
    ring(s, "#p6-rolle", traeger=".mf-vorlage", versatz=2, hof=False, ort="rollenkarte")
    s.js("document.querySelector('#p6-probe').remove(); true")
    als(u, s, "pruefer")
    laden(s, f"/materialablage/pruefung/{d['pid']}", "#mat-inhalt .mat-wahl3 button")
    tastatur(s)
    s.js("document.querySelector('#mat-inhalt .mat-wahl3 button:not([aria-checked=\"true\"])').id = 'p6-frei'; true")
    r = ring(s, "#p6-frei", versatz=-3, ort="wahl3 frei")
    assert "inset" in r["schatten"], r
    # Nach dem Klick zeichnet die Prüfung den Punkt neu – der Knopf an derselben Stelle ist dann gewählt.
    nr = s.js("(() => { const k = document.querySelector('#p6-frei'), n = [...document.querySelectorAll('#mat-inhalt .mat-wahl3 button')].indexOf(k); k.click(); return n; })()")
    assert da(s, f"(() => {{ const k = document.querySelectorAll('#mat-inhalt .mat-wahl3 button')[{nr}]; if (!k || k.getAttribute('aria-checked') !== 'true') return false; k.id = 'p6-gewaehlt'; return true; }})()")
    r = ring(s, "#p6-gewaehlt", versatz=-6, hof=False, ort="wahl3 gewählt")
    assert "0px 0px 0px 3px inset" in r["schatten"], r           # der farbige Rand der Auswahl bleibt, der Hof innen daneben


# --- 3. Sortieren -------------------------------------------------------------------------------------------------------------

SORT_STAND = """(() => { const a = document.activeElement, k = document.querySelector('#mat-inhalt thead th[aria-sort="ascending"], #mat-inhalt thead th[aria-sort="descending"]');
  return { aktiv: a ? a.tagName + (a.className ? '.' + a.className.split(' ')[0] : '') : '', feld: a && a.dataset ? a.dataset.feld || '' : '', im_inhalt: Boolean(a && a.closest('#mat-inhalt')),
           richtung: k ? k.getAttribute('aria-sort') : '', status: (document.querySelector('#mat-sort-status') || {}).textContent || '',
           rolle: (document.querySelector('#mat-sort-status') || { getAttribute: () => '' }).getAttribute('role') }; })()"""


def sortieren_tastatur(u, d, s, t):
    """Enter auf dem Sortierkopf: danach steht der Fokus wieder auf dem Kopf derselben Spalte (nicht auf body), ein zweites
    Enter kehrt die Richtung um, die Statuszeile (role=status) nennt Spalte und Richtung – in „Prüfungen“, im Ordner und
    im Katalog. Über den Karten (360 px) ebenso mit „Sortieren nach“ und dem Richtungsknopf; zurück zur Vorgabe nennt die
    Zeile die gewählte Ordnung."""
    # Herkunft: test_plan_p6_tabellen.py::sortieren und ::test_statisch (C4: Versprechen der Aktion „sortieren“,
    # sortFokus, Statuszeile).
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    for pfad, feld, titel in (("/materialablage/pruefungen", "inventar", "Inventar-Nr."),
                              (f"/materialablage/ordner/{d['regal']}", "inventar", "Inventar-Nr."),
                              ("/materialablage/katalog", "hersteller", "Hersteller")):
        kopf = f"#mat-inhalt thead button.mat-sort[data-feld='{feld}']"
        laden(s, pfad, kopf)
        tastatur(s)
        vorher = s.js(f"(() => {{ const k = document.querySelector({json.dumps(kopf)}); k.focus(); return k.closest('th').getAttribute('aria-sort'); }})()")
        erwartet = "descending" if vorher == "ascending" else "ascending"
        for richtung in (erwartet, "ascending" if erwartet == "descending" else "descending"):
            wort = "absteigend" if richtung == "descending" else "aufsteigend"
            s.js("document.activeElement.dataset.alt = '1'; true")       # der alte Knopf – nach dem Zeichnen ist er weg
            taste(s, "Enter", "Enter", 13, "\r")
            assert da(s, f"(() => {{ const k = document.querySelector({json.dumps(kopf)}); return k && !k.dataset.alt && k.closest('th').getAttribute('aria-sort') === '{richtung}' && document.activeElement === k; }})()"), (pfad, richtung, s.js(SORT_STAND))
            stand = s.js(SORT_STAND)
            assert stand["aktiv"] == "BUTTON.mat-sort" and stand["feld"] == feld and stand["im_inhalt"], (pfad, stand)
            assert stand["status"] == f"Nach „{titel}“ {wort} sortiert" and stand["rolle"] == "status", (pfad, stand)
        assert not waagerecht(s), pfad
    als(u, t, "materialwart")
    groesse(t, 360, 740)
    laden(t, "/materialablage/pruefungen", "#mat-inhalt select[data-sortwahl]")
    wahl = "document.querySelector('#mat-inhalt select[data-sortwahl]')"
    for wert, status in (("produkt", "Nach „Produkt“ aufsteigend sortiert"), (None, "Nach „Produkt“ absteigend sortiert"),
                         ("", "Nach „Dringlichkeit“ sortiert")):
        if wert is None:                                                  # der Richtungsknopf
            assert da(t, "document.querySelector('#mat-inhalt .mat-sortrichtung')")
            t.js("(() => { const k = document.querySelector('#mat-inhalt .mat-sortrichtung'); k.dataset.alt = '1'; k.focus(); k.click(); return true; })()")
            assert da(t, "(() => { const k = document.querySelector('#mat-inhalt .mat-sortrichtung'); return k && !k.dataset.alt && document.activeElement === k; })()"), t.js(SORT_STAND)
        else:
            t.js(f"""(() => {{ const w = {wahl}; w.dataset.alt = '1'; w.focus(); w.value = {json.dumps(wert)};
              w.dispatchEvent(new Event('change', {{ bubbles: true }})); return true; }})()""")
            assert da(t, f"(() => {{ const w = {wahl}; return w && !w.dataset.alt && document.activeElement === w && w.value === {json.dumps(wert)}; }})()"), t.js(SORT_STAND)
        assert t.js(SORT_STAND)["status"] == status, (wert, t.js(SORT_STAND))


SORTWAHL = r"""(() => { const s = document.querySelector('#mat-sortwahl'); if (!s) return null; const k = s.closest('.mat-kartenkopf');
  const koepfe = [...document.querySelectorAll('thead button.mat-sort')].filter((b) => b.getClientRects().length).map((b) => b.dataset.feld);
  return { sichtbar: k.getClientRects().length > 0 && !s.closest('.mat-sortwahl').hidden, wert: s.value,
           optionen: [...s.options].map((o) => [o.value, o.text]), koepfe }; })()"""


def sortwahl(u, d, s, t):
    """„Sortieren nach“ nennt die echte Ordnung statt „Vorgabe“ (Ordner: Inventar-Nr., Prüfungen: Dringlichkeit); über
    einer Tabelle stehen nur Felder ohne eigenen Spaltenkopf (dazu die gewählte), über den Karten alle – bei 390 und 768
    (Touch) und 1280 (Maus); Suche, Katalog und Prüfdurchgang mit ihrer eigenen Ordnung."""
    # Herkunft: test_plan_p5d_seiten.py::sortierung und ::test_statisch (F35: kartenKopf ohne „Vorgabe“,
    # sortwahlAbgleichen, sortVorgabe je Liste, .mat-sortwahl[hidden]).
    als(u, t, "matverwaltung")
    als(u, s, "matverwaltung")
    for seite, breite, hoehe in ((t, 390, 844), (t, 768, 1024), (s, 1280, 900)):
        groesse(seite, breite, hoehe)
        laden(seite, f"/materialablage/ordner/{d['regal']}", "#mat-sortwahl")
        o = seite.js(SORTWAHL)
        assert o and o["wert"] == "inventar" and "Vorgabe" not in json.dumps(o, ensure_ascii=False), (breite, o)
        freie = [f for f, _ in o["optionen"] if f not in o["koepfe"]]
        if o["koepfe"]:
            assert all(f == o["wert"] or f not in o["koepfe"] for f, _ in o["optionen"]), (breite, o)
        else:
            assert len(o["optionen"]) >= 7, (breite, o)
        assert o["sichtbar"] == bool(freie) or not o["koepfe"], (breite, o)
        laden(seite, "/materialablage/pruefungen", "#mat-sortwahl")
        o = seite.js(SORTWAHL)
        assert o and o["optionen"][0] == ["", "Dringlichkeit"], (breite, o)
        assert not waagerecht(seite), breite
    # Die übrigen Listen über den Karten (390): Suche „beste Treffer“, Katalog nach Hersteller, Prüfdurchgang „Stand und
    # Ablage“ – nirgends „Vorgabe“.
    groesse(t, 390, 844)
    for pfad, erwartet in (("/materialablage/suche?q=PLATZH", ["", "beste Treffer"]), ("/materialablage/katalog", "hersteller"),
                           (f"/materialablage/durchgang/{d['durchgang']}", ["", "Stand und Ablage"])):
        laden(t, pfad, "#mat-sortwahl")
        o = t.js(SORTWAHL)
        assert o and "Vorgabe" not in json.dumps(o, ensure_ascii=False), (pfad, o)
        assert (o["wert"] == erwartet if isinstance(erwartet, str) else o["optionen"][0] == erwartet and o["wert"] == ""), (pfad, o)
    groesse(t, 360, 740)


KARTENKOPF = r"""(() => { const k = document.querySelector('#mat-inhalt .mat-kartenkopf');
  if (!k || !k.getClientRects().length) return null;
  k.scrollIntoView({ block: 'center' });
  const r = (sel) => { const e = k.querySelector(sel); if (!e || !e.getClientRects().length) return null;
    const q = e.getBoundingClientRect(); return { o: q.top, u: q.bottom, l: q.left, r: q.right, w: q.width, h: q.height }; };
  return { vorn: r(':scope > .mat-alle-feld') || r(':scope > .mat-filterklappe-knopf'), wahl: r('.mat-sortwahl select'),
           richtung: r('.mat-sortrichtung'), kopf: r(':scope > .mat-sortwahl'), wert: k.querySelector('select').value,
           breite: k.getBoundingClientRect().right }; })()"""


def kartenkopf(u, d, s, t):
    """360 × 780 Touch: Ordner – „alle auswählen“ und „Sortieren nach“ in einer Zeile, Auswahl ≥ 100 px; sortiert rücken
    Auswahl und Richtung darunter. Prüfungen – „Filter“ und Auswahl in einer Zeile, auch sortiert (Auswahl lesbar breit),
    die Richtung darunter; Tippflächen 44 px. „Inventar-Nr.“ passt ganz in die Auswahl. Am Rechner steht „alle
    auswählen“ im Tabellenkopf, nicht darüber."""
    # Herkunft: test_plan_p5_polish.py::kartenkopf und ::test_statisch (4: Gruppe „Sortieren nach“, Regeln der Zeile);
    # test_plan_p6_tabellen.py::kleinigkeiten_schmal und ::test_statisch_p3 (B13: Auswahl schmal gepolstert).
    als(u, t, "materialwart")
    groesse(t, 360, 780)
    laden(t, f"/materialablage/ordner/{d['regal']}", "#mat-inhalt .mat-kartenkopf .mat-alle-feld")
    t.ruhe(1.0)
    w = t.js("""(() => { const s = document.querySelector('#mat-sortwahl'), st = getComputedStyle(s), c = document.createElement('canvas').getContext('2d');
      c.font = `${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
      return { wert: s.selectedOptions[0].text, text: c.measureText(s.selectedOptions[0].text).width,
               platz: s.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight) - 20, hoehe: s.getBoundingClientRect().height }; })()""")
    assert w["wert"] == "Inventar-Nr." and w["platz"] >= w["text"] and w["hoehe"] >= 44, w      # 20 px: der Pfeil der Auswahl
    k = t.js(KARTENKOPF)
    assert k and k["vorn"] and k["wahl"], k
    assert k["wahl"]["o"] < k["vorn"]["u"] and k["vorn"]["o"] < k["wahl"]["u"] and k["wahl"]["l"] >= k["vorn"]["r"], k
    assert k["wahl"]["w"] >= 100 and k["wahl"]["h"] >= 44 and k["vorn"]["h"] >= 44 and k["wahl"]["r"] <= k["breite"] + 0.5, k
    assert t.waehlen("#mat-sortwahl", "faellig") is None
    assert da(t, "document.querySelector('#mat-sortwahl') && document.querySelector('#mat-sortwahl').value === 'faellig' && document.querySelector('.mat-kartenkopf .mat-sortrichtung')"), "sortiert"
    k = t.js(KARTENKOPF)
    assert k["kopf"]["o"] >= k["vorn"]["u"] - 0.5 and k["wahl"]["w"] >= 140 and k["richtung"]["h"] >= 44, k
    assert not waagerecht(t)
    laden(t, "/materialablage/pruefungen", "#mat-inhalt .mat-kartenkopf .mat-filterklappe-knopf")
    t.ruhe(1.0)
    for wert in ("", "faellig"):
        if wert:
            assert t.waehlen("#mat-sortwahl", wert) is None
            assert da(t, "document.querySelector('#mat-sortwahl').value === 'faellig' && document.querySelector('.mat-kartenkopf .mat-sortrichtung')"), "sortiert"
        k = t.js(KARTENKOPF)
        assert k["wahl"]["o"] < k["vorn"]["u"] and k["vorn"]["o"] < k["wahl"]["u"], (wert, k)
        assert k["wahl"]["w"] >= 140 and k["wahl"]["r"] <= k["breite"] + 0.5, (wert, k)
        if wert:
            assert k["richtung"]["o"] >= k["wahl"]["u"] - 0.5 and k["richtung"]["h"] >= 44, k
    assert not waagerecht(t)
    groesse(t, 360, 740)
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, f"/materialablage/ordner/{d['regal']}", "#mat-inhalt table.mat-artikel")
    k = s.js(KARTENKOPF)
    assert k is None or k["vorn"] is None, k


# --- 4. Listen -------------------------------------------------------------------------------------------------------------------

# Die Liste mit Spalte „Ablage“: sichtbare Köpfe, Breite von „Produkt“, Zeilenhöhen, Lage von Bild und Name, Text der Ablage.
TABELLE = r"""(() => { const t = document.querySelector('#mat-inhalt table.mat-mit-ablage'); if (!t) return null;
  const sichtbar = (e) => e.getClientRects().length > 0, runde = (v) => Math.round(v);
  const zeilen = [...t.querySelectorAll('tbody tr[data-id]')];
  const kopf = (th) => { const k = th.cloneNode(true); k.querySelectorAll('.mat-kopf-zusatz, .mat-sort-pfeil').forEach((x) => x.remove());
    return k.textContent.replace(/­/g, '').replace(/\s+/g, ' ').trim(); };
  return { koepfe: [...t.querySelectorAll('thead th')].filter(sichtbar).map(kopf),
    produkt: runde((t.querySelector('tbody td[data-l="Produkt"]') || t).getBoundingClientRect().width),
    hoehe: zeilen.map((z) => runde(z.getBoundingClientRect().height)),
    rechts: [runde(t.getBoundingClientRect().right), runde(document.querySelector('#mat-inhalt').getBoundingClientRect().right)],
    namen: zeilen.map((z) => { const a = z.querySelector('a.mat-produktname'), b = z.querySelector('img.mat-mini');
      return { teile: a.getClientRects().length, neben: !b || a.getBoundingClientRect().left >= b.getBoundingClientRect().right,
               auf_hoehe: !b || a.getBoundingClientRect().top < b.getBoundingClientRect().bottom,
               bild: b ? [b.getAttribute('width'), b.getAttribute('height'), b.loading, b.alt] : null }; }),
    ablage: zeilen.map((z) => { const k = z.querySelector('.mat-pfad-kurz'), g = z.querySelector('.mat-pfad-ganz');
      return { kurz: k && sichtbar(k) ? k.textContent : '', ganz: g && sichtbar(g) ? g.textContent : '', title: k ? k.title : '' }; }),
    zusatz: sichtbar(t.querySelector('tbody .mat-schmal-zusatz')) }; })()"""
ENG = ["Inventar-Nr.", "Produkt", "Ablage", "Status"]


def tabellen(u, d, s, t):
    """„Zu prüfen“, Suche und „Als Nächstes zu prüfen“ bei 1280 px (945 px Inhalt neben der Ordnerleiste) als enge Tabelle
    – ohne „Hersteller“, „Seriennummer“, „Nächste Prüfung“, „Lebensdauer“ (klein in den Nachbarzellen); „Produkt“ breit
    genug, Bild (40 px) und Name in einem Stück nebeneinander, „Ablage“ mit den letzten zwei Ebenen und dem ganzen Pfad
    im title. Bei 1920 px die volle Tabelle, in der Übersicht daneben „Fälligkeiten je Ordner“ und wieder die enge; als
    Karte (360 px) der ganze Pfad."""
    # Herkunft: test_plan_p6_tabellen.py::tabellen und ::test_statisch (F1: mat-mit-ablage, ablageZelle, mat-produkt-bild,
    # @container bis 1099 px, .mat-pfad-ganz).
    als(u, s, "pruefer")
    groesse(s, 1280, 900)
    zeile = "#mat-inhalt table.mat-mit-ablage tbody tr[data-id]"
    for pfad in ("/materialablage/pruefungen", "/materialablage/suche?q=PLATZH", "/materialablage"):
        laden(s, pfad, zeile)
        m = s.js(TABELLE)
        assert [k for k in m["koepfe"] if k != "Aktionen"] == ENG and m["zusatz"], (pfad, m["koepfe"])
        assert m["produkt"] >= 180, (pfad, m["produkt"])
        assert len(m["hoehe"]) == 6 and max(m["hoehe"]) <= 100, (pfad, m["hoehe"])
        assert m["rechts"][0] <= m["rechts"][1] + 1, (pfad, m["rechts"])
        assert all(n["teile"] == 1 and n["neben"] and n["auf_hoehe"] and n["bild"] == ["40", "40", "lazy", ""] for n in m["namen"]), (pfad, m["namen"])
        assert all(a == {"kurz": PFAD_KURZ, "ganz": "", "title": PFAD_GANZ} for a in m["ablage"]), (pfad, m["ablage"])
        assert not waagerecht(s), pfad
    groesse(s, 1920, 1080)
    laden(s, "/materialablage/pruefungen", zeile)
    m = s.js(TABELLE)
    assert [k for k in m["koepfe"] if k != "Aktionen"] == ["Inventar-Nr.", "Hersteller", "Produkt", "Seriennummer", "Ablage",
                                                          "Nächste Prüfung", "Lebensdauer", "Status"], m["koepfe"]
    assert not m["zusatz"] and all(n["teile"] == 1 and n["neben"] for n in m["namen"]), m
    assert all(a["kurz"] == PFAD_KURZ and not a["ganz"] for a in m["ablage"]), m["ablage"]
    laden(s, "/materialablage", zeile)
    assert s.js("getComputedStyle(document.querySelector('.mat-nebeneinander')).display") == "grid"
    m = s.js(TABELLE)
    assert [k for k in m["koepfe"] if k != "Aktionen"] == ENG and m["zusatz"], m["koepfe"]
    assert max(m["hoehe"]) <= 100 and all(n["teile"] == 1 for n in m["namen"]), m
    assert not waagerecht(s)
    groesse(s, 1280, 900)
    als(u, t, "pruefer")
    groesse(t, 360, 740)
    laden(t, "/materialablage/pruefungen", zeile)
    m = t.js(TABELLE)
    assert all(a["kurz"] == "" and a["ganz"] == PFAD_GANZ for a in m["ablage"]), m["ablage"]
    assert all(n["neben"] for n in m["namen"]), m["namen"]
    assert not waagerecht(t)


# Kontrast der Zahlmarken in der überfahrenen Zeile (WCAG-Formel), dazu die Unterstreichung der Marke unter dem Zeiger.
MARKEN = r"""(() => { const lum = (c) => { const [r, g, b] = c.match(/[\d.]+/g).slice(0, 3).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  return [...document.querySelectorAll('#mat-ue tr:hover a.mat-zahl')].map((a) => { const st = getComputedStyle(a), x = lum(st.color), y = lum(st.backgroundColor);
    return { klasse: a.className, farbe: st.color, kontrast: Math.round(100 * (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)) / 100,
             unterstrichen: st.textDecorationLine.includes('underline'), zeiger: a.matches(':hover') }; }); })()"""


def zahlmarken(u, d, s):
    """Liegt der Zeiger auf einer Zeile von „Fälligkeiten je Ordner“, behält die Zahl in der Marke ihre Schrift mit
    mindestens 4,5 : 1; auf der Marke selbst ist sie unterstrichen (nur mit der Maus)."""
    # Herkunft: test_plan_p6_tabellen.py::zahlmarken und ::test_statisch (B6: keine Regel für die überfahrene Zeile,
    # Unterstreichung nur in @media (hover: hover)).
    als(u, s, "materialwart")
    groesse(s, 1280, 900)
    laden(s, "/materialablage", "#mat-ue a.mat-zahl")
    p = s.js("""(() => { const a = document.querySelector('#mat-ue a.mat-zahl'); a.scrollIntoView({ block: 'center' });
      const n = a.closest('tr').querySelector('.mat-ue-name').getBoundingClientRect(), m = a.getBoundingClientRect();
      return { name: [n.left + 8, n.top + n.height / 2], marke: [m.left + m.width / 2, m.top + m.height / 2] }; })()""")
    s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=p["name"][0], y=p["name"][1])
    marken = s.warte(f"(() => {{ const m = {MARKEN}; return m.length ? m : null; }})()", 5)
    assert marken and all(m["kontrast"] >= 4.5 and not m["unterstrichen"] for m in marken), marken
    s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=p["marke"][0], y=p["marke"][1])
    marken = s.warte(f"(() => {{ const m = {MARKEN}; return m.some((x) => x.zeiger) ? m : null; }})()", 5)
    assert marken and all(m["kontrast"] >= 4.5 for m in marken) and [m for m in marken if m["zeiger"]][0]["unterstrichen"], marken
    s.b.rufen("Input.dispatchMouseEvent", type="mouseMoved", x=1, y=1)


# Sichtbare Kopfzellen ohne Text und ohne Namen (ein Kästchen „alle auswählen“ darin zählt als Name).
LEERE_KOEPFE = """[...document.querySelectorAll('#mat-inhalt thead th')].filter((th) => th.getClientRects().length && !th.textContent.trim()
  && !th.getAttribute('aria-label') && !th.querySelector('input, [aria-label]')).length"""
# Je Absatz: Breite und die meisten Zeichen in einer Zeile.
ZEICHEN = r"""((sel) => [...document.querySelectorAll(sel)].filter((p) => p.getClientRects().length).map((p) => { const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), z = {}; let n;
  while ((n = w.nextNode())) { for (let i = 0; i < n.length; i++) { const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1); const b = r.getClientRects()[0];
    if (b) z[Math.round(b.top)] = (z[Math.round(b.top)] || 0) + 1; } }
  return { text: p.textContent.trim().slice(0, 30), gesamt: p.textContent.trim().length, max: Math.max(...Object.values(z)), grenze: getComputedStyle(p).maxWidth }; }))"""
# Namen in Tabellen: Wörter, die über zwei Zeilen gehen.
WORT = r"""[...document.querySelectorAll('#mat-inhalt table .mat-name')].filter((e) => e.getClientRects().length).map((e) => { const t = e.firstChild, text = t.textContent, out = [];
  let i = 0; for (const w of text.split(/(?<=[ -])/)) { const r = document.createRange(); r.setStart(t, i); r.setEnd(t, i + w.trimEnd().length);
    if (new Set([...r.getClientRects()].map((b) => Math.round(b.top))).size > 1) out.push(w); i += w.length; }
  return { name: text, umbruch: getComputedStyle(e).overflowWrap, zerrissen: out }; })"""
ABSTAND = "* { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; } p { margin-bottom: 2em !important; }"
ROLLRAHMEN = """(() => { const k = document.querySelector('#mat-inhalt .mat-ld-tabelle'), r = k.parentElement;
  return { rest: k.scrollWidth - k.clientWidth, tabindex: k.getAttribute('tabindex'), rolle: k.getAttribute('role'), name: k.getAttribute('aria-label'),
           links: r.classList.contains('mehr-links'), rechts: r.classList.contains('mehr-rechts'), schatten: getComputedStyle(r, '::after').opacity }; })()"""


def kleinigkeiten(u, d, s, t):
    """Bei 1280 px als Material-Verwaltung: keine leere Kopfzelle in „Prüfungen“, Ordner, Prüfdurchgang und Prüfformular
    (die Namen nur zum Vorlesen, 1 px); „Zu prüfen“ mit den Textabständen nach WCAG 1.4.12 ohne Bildlauf; Namen in der
    Spalte „Person“ ohne Umbruch im Wort; im Jahresbericht jede Zahl mit Zeilenkopf, der aussieht wie die Zelle; der
    Leerzustand der Suche mit dem nächsten Schritt; der Satz „Formular: …“ vor einer Prüfung und „Geprüft wird nach …“
    am Produkt höchstens 80 Zeichen je Zeile. Die Vorschau der Lebensdauer rollt am Tablet hochkant (673 und 768) in
    einem Rahmen mit Tastaturfokus, Namen und Schatten am Rand, der am Ende die Seite wechselt; passt sie (1280), gibt
    es weder Schatten noch Tab-Stopp."""
    # Herkunft: test_plan_p6_tabellen.py::kleinigkeiten_rechner, ::kleinigkeiten_schmal und ::test_statisch_p3 (C12
    # Kopfzellen zum Vorlesen, B12 Zeilenkopf, F29 Leerzustand, C15 Rollrahmen, B13, B16).
    als(u, s, "matverwaltung")
    groesse(s, 1280, 900)
    for pfad, da_ist in (("/materialablage/pruefungen", "#mat-inhalt table.mat-artikel thead th"),
                         (f"/materialablage/ordner/{d['regal']}", "#mat-inhalt table.mat-artikel thead th"),
                         (f"/materialablage/durchgang/{d['durchgang']}", "#mat-inhalt table thead th"),
                         (f"/materialablage/katalog/formular/{d['formular']}", "#mat-inhalt #fp-tabelle thead th")):
        laden(s, pfad, da_ist)
        assert s.js(LEERE_KOEPFE) == 0, pfad
        assert s.js("[...document.querySelectorAll('#mat-inhalt thead th .nur-vorlesen')].every((x) => x.getBoundingClientRect().width <= 1)"), pfad
        assert not waagerecht(s), pfad
    laden(s, "/materialablage/pruefungen", "#mat-inhalt table.mat-mit-ablage tbody tr[data-id]")
    s.js("""document.querySelectorAll('#mat-inhalt table.mat-artikel td[data-l=Status]').forEach((td) => { const m = td.querySelector('.mat-status'); if (!m) return;
      m.textContent = 'Lebensdauer erreicht'; const e = m.cloneNode(true); e.textContent = 'Aussonderung empfohlen'; m.after(' ', e); }); true""")
    s.js(f"(() => {{ const st = document.createElement('style'); st.textContent = {json.dumps(ABSTAND)}; document.head.append(st); return true; }})()")
    s.b.warten(0.3)
    assert not waagerecht(s), s.js("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    laden(s, f"/materialablage/ordner/{d['regal']}", "#mat-inhalt table.mat-artikel td[data-l=\"Person\"] .mat-name")
    namen = s.js(WORT)
    assert len(namen) == 2 and all(n["umbruch"] == "break-word" and not n["zerrissen"] for n in namen), namen
    assert not waagerecht(s)
    laden(s, f"/materialablage/ordner/{d['gid']}/bericht", "#mat-inhalt table.mat-zahlen")
    b = s.js("""(() => { const t = [...document.querySelectorAll('#mat-inhalt table.mat-zahlen')], z = t.flatMap((x) => [...x.rows]);
      const st = getComputedStyle(document.querySelector('#mat-inhalt table.mat-zahlen th'));
      return { tabellen: t.length, zeilen: z.length, mit_kopf: z.filter((r) => r.querySelector('th[scope="row"]') && r.querySelector('td.mat-zahl-wert')).length,
               stil: [st.fontWeight, st.textAlign, st.color] }; })()""")
    assert b["tabellen"] >= 5 and b["zeilen"] == b["mit_kopf"] and b["stil"] == ["400", "left", ANTHRAZIT], b
    laden(s, "/materialablage/suche?q=gibtesnicht", "#mat-inhalt .leerzustand")
    leer = s.js("(() => { const l = document.querySelector('#mat-inhalt .leerzustand'); return [l.querySelector('strong').textContent, l.lastChild.textContent, getComputedStyle(l.querySelector('strong')).display]; })()")
    assert leer == ["Kein Artikel in deinem Bereich gefunden.", "Prüfe die Nummer – es genügt auch ein Teil der Inventar-, Serien- oder Herstellernummer.", "block"], leer
    laden(s, "/materialablage/lebensdauer", "#mat-inhalt .tabelle-rand > .mat-ld-tabelle")
    s.b.warten(0.3)
    r = s.js(ROLLRAHMEN)
    assert r["rest"] <= 1 and r["tabindex"] is None and r["rolle"] is None and not r["rechts"] and not r["links"], r
    als(u, s, "pruefer")
    laden(s, f"/materialablage/artikel/{d['artikel'][1]}/pruefung/neu", "#mat-inhalt .mat-formular > p:not([class])")
    saetze = s.js(ZEICHEN + "('#mat-inhalt .mat-formular > p:not([class])')")
    assert saetze and saetze[0]["text"].startswith("Formular: Platzhalter-Formular") and saetze[0]["gesamt"] > 80, saetze
    assert all(x["max"] <= 80 and x["grenze"] != "none" for x in saetze), saetze
    als(u, t, "matverwaltung")
    groesse(t, 768, 1024)
    laden(t, f"/materialablage/katalog/produkt/{d['gurt']}", "#mat-inhalt .mat-spalten .section > p:not([class])")
    saetze = t.js(ZEICHEN + "('#mat-inhalt .mat-spalten .section > p:not([class])')")
    assert saetze and any(x["text"].startswith("Geprüft wird nach") for x in saetze) and all(x["max"] <= 80 and x["grenze"] != "none" for x in saetze), saetze
    for breite, hoehe in ((673, 841), (768, 1024)):
        groesse(t, breite, hoehe)
        laden(t, "/materialablage/lebensdauer", "#mat-inhalt .tabelle-rand > .mat-ld-tabelle")
        r = t.warte(f"(() => {{ const r = {ROLLRAHMEN}; return r.tabindex === '0' && r.schatten === '1' ? r : null; }})()", 5)
        assert r and r["rest"] > 1 and r["rolle"] == "region" and r["name"] == "Vorschau je Gliederung" and r["rechts"] and not r["links"], (breite, t.js(ROLLRAHMEN))
        t.js("(() => { const k = document.querySelector('#mat-inhalt .mat-ld-tabelle'); k.scrollLeft = k.scrollWidth; return true; })()")
        r = t.warte(f"(() => {{ const r = {ROLLRAHMEN}; return r.links && !r.rechts ? r : null; }})()", 5)
        assert r, (breite, t.js(ROLLRAHMEN))
        assert not waagerecht(t), breite
    groesse(t, 360, 740)


# --- 5. Seiten (Plan Phase 5d) und Zeilenbreite ---------------------------------------------------------------------------------

def formulare_liste(u, d, s):
    """Prüfformulare: „Standard für alle Produkte der Kategorie ohne eigenes Formular (n)“ in der Zeile des Formulars,
    der Titel nicht noch einmal im Kopf; kein „gilt für kein Produkt“, „gilt für …“ nur am Formular eines Produkts; die
    Suche mit dem langen Platzhalter."""
    # Herkunft: test_plan_p5d_seiten.py::formulare_liste und ::test_statisch (F16/F36).
    als(u, s, "matverwaltung")
    groesse(s, 1280, 900)
    laden(s, "/materialablage/katalog/formulare", ".mat-pool-gruppe")
    z = s.js("""(() => { const g = [...document.querySelectorAll('.mat-pool-gruppe')].find((x) => x.querySelector('h2').textContent.includes('Gurte'));
      return { kopf: g.querySelector('.mat-pool-standard') ? g.querySelector('.mat-pool-standard').textContent : null,
               gilt: g.querySelector('.mat-pool-gilt').textContent.trim(), titel: g.querySelectorAll('.mat-pool-titel').length,
               wirksam: [...document.querySelectorAll('.mat-pool-gruppe')].map((x) => [x.querySelector('h2').textContent.trim(),
                 [...x.querySelectorAll('.mat-wirksam summary')].map((e) => e.textContent.trim())]),
               alles: document.querySelector('#pool-liste').textContent }; })()""")
    assert z["kopf"] is None and z["titel"] == 1, z
    # „gilt für …“ nur am Formular, das einem Produkt zugewiesen ist (Karabiner), nicht am Standard der Gurte.
    wirksam = {k: v for k, v in z["wirksam"] if v}
    assert len(wirksam) == 1 and "Karabiner" in next(iter(wirksam)) and next(iter(wirksam.values())) == ["gilt für 1 Produkt"], z["wirksam"]
    assert z["gilt"] == "Standard für alle Produkte der Kategorie ohne eigenes Formular (1)", z
    assert "gilt für kein Produkt" not in z["alles"], z
    assert s.js("document.querySelector('#pool-q').placeholder") == "Formular, Kategorie oder Produkt suchen"


PLATZHALTER = r"""(() => { const c = document.createElement('canvas').getContext('2d'); const out = [];
  document.querySelectorAll('input[placeholder]').forEach((f) => { if (!f.getClientRects().length || !f.placeholder) return;
    const st = getComputedStyle(f); c.font = `${st.fontStyle} ${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
    const platz = f.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight);
    if (c.measureText(f.placeholder).width > platz + 0.5) out.push([f.id || f.name, f.placeholder]); });
  return out; })()"""


def platzhalter(u, d, t):
    """Am Telefon (344 und 390 px, Touch) zeigen Felder mit data-kurz die längste Fassung, die in ihre Breite passt –
    Übersicht (Nummernsuche), Katalog, Prüfformulare, Produktwahl und Seriennummer beim Anlegen."""
    # Herkunft: test_plan_p5d_seiten.py::platzhalter (344/360/390 – hier die engste und die breiteste) und ::test_statisch
    # (Befund 1: platzhalterAnpassen, data-kurz der Formularsuche und der Nummernsuche).
    als(u, t, "matverwaltung")
    for breite, hoehe in ((344, 740), (390, 844)):
        groesse(t, breite, hoehe)
        for pfad, warten in (("/materialablage", "#mat-suche input[data-kurz]"), ("/materialablage/katalog", "#kat-q"),
                             ("/materialablage/katalog/formulare", "#pool-q"),
                             (f"/materialablage/artikel/neu?ordner={d['gid']}", "#an-q")):
            laden(t, pfad, warten)
            assert t.warte(f"(() => {{ const p = {PLATZHALTER}; return p.length === 0; }})()", 5), (breite, pfad, t.js(PLATZHALTER))
    groesse(t, 360, 740)


SUCHZEILE = r"""(() => { const k = document.querySelector('#mat-side-auf'); const nav = document.querySelector('.mat-nav');
  if (!k || !k.getClientRects().length) return null; const r = k.getBoundingClientRect();
  return { inZeile: Boolean(k.closest('#mat-suchzeile, .mat-suchzeile-kopf')), oben: Math.round(r.top), links: Math.round(r.left),
           unterNav: r.top >= nav.getBoundingClientRect().bottom - 1, hoehe: Math.round(r.height) }; })()"""


def burger_platz(u, d, t):
    """„☰“ steht überall links in der Zeile unter den Reitern, an derselben Stelle – Übersicht, Produkt, Katalog (als
    Material-Verwaltung) und die Prüfung (als Prüfer), 44 px hoch."""
    # Herkunft: test_plan_p5d_seiten.py::burger_platz und ::test_statisch (F21: #mat-suchzeile außer im Katalog,
    # .mat-suchzeile.ohne-feld).
    groesse(t, 390, 844)
    lagen = []
    for rolle, pfade in (("matverwaltung", ("/materialablage", f"/materialablage/katalog/produkt/{d['gurt']}", "/materialablage/katalog")),
                         ("pruefer", (f"/materialablage/pruefung/{d['pid']}",))):
        als(u, t, rolle)
        for pfad in pfade:
            laden(t, pfad)
            assert t.warte(f"(() => {{ const l = {SUCHZEILE}; return l && l.inZeile && l.hoehe >= 44; }})()", 5), (pfad, t.js(SUCHZEILE))
            t.ruhe(1.0)
            lage = t.js(SUCHZEILE)
            assert lage and lage["inZeile"] and lage["unterNav"] and lage["hoehe"] >= 44, (pfad, lage)
            lagen.append(lage["links"])
    assert max(lagen) - min(lagen) <= 1, lagen
    groesse(t, 360, 740)


KNOPFZEILE = """JSON.stringify((() => { const ds = [...document.querySelectorAll('dialog[open]')], d = ds[ds.length - 1];
  const bd = d.querySelector('.dlg-body'), a = bd.lastElementChild, dr = d.getBoundingClientRect(), ar = a.getBoundingClientRect();
  return { zeile: a.classList.contains('dlg-actions'), klebt: getComputedStyle(a).position, rollt: bd.scrollHeight - bd.clientHeight,
    imDialog: ar.top >= dr.top - 1 && ar.bottom <= dr.bottom + 1, imFenster: ar.bottom <= innerHeight && ar.top >= 0,
    dialogRollt: d.scrollHeight - d.clientHeight, grund: getComputedStyle(a).backgroundColor,
    knoepfe: [...a.querySelectorAll('button')].filter((b) => b.getClientRects().length).map((b) => b.textContent.trim()) }; })())"""
FOKUS = """JSON.stringify((() => { const ds = [...document.querySelectorAll('dialog[open]')], d = ds[ds.length - 1];
  const a = d.querySelector('.dlg-body').lastElementChild, f = document.activeElement, r = f.getBoundingClientRect();
  return { feld: f.id || f.tagName, unten: Math.round(r.bottom), knopfzeile: Math.round(a.getBoundingClientRect().top),
    ende: a.contains(f) || !d.contains(f) }; })())"""
ROLLENKARTEN = """JSON.stringify([...document.querySelectorAll('dialog[open] .mf-vorlage')].map((k) => {
  const st = getComputedStyle(k), titel = k.querySelector('strong'), vor = getComputedStyle(titel, '::before');
  return { an: k.querySelector('input').checked, rand: st.borderTopColor, schatten: st.boxShadow, fett: +st.fontWeight,
    flaeche: st.backgroundColor, vor: vor.content, klein: +getComputedStyle(k.querySelector('.small') || titel).fontWeight }; }))"""


def freigaben_vergeben(u, d, s):
    """Der Materialwart (verwaltet, prüft nicht) bekommt auf „Prüfungen“ den Link „Freigaben vergeben“ statt „… unter
    Ordner → Bearbeiten → …“ – er öffnet „Ordner bearbeiten“ im Reiter „Freigaben“. Dort (1280 × 720, Maus) trägt die
    gewählte Rollenkarte einen Rand in Anthrazit, „✓“ vor dem Namen und fette Schrift, die übrigen nicht; die Knopfzeile
    klebt unten im Dialog, steht ganz im Dialog und im Fenster, der Inhalt rollt, der Dialog nicht; kein Feld steht nach
    Tab halb hinter ihr."""
    # Herkunft: test_plan_p5d_seiten.py::pruefungen_link und ::test_statisch (F32); test_plan_p6_folge.py::
    # dialoge_mit_maus (Materialablage), ::rollenkarte, ::test_auswahl_statisch (Rollenkarte in freigaben.css) und
    # ::test_knopfzeile_statisch (keine Sonderregel in material.css) – die übrigen Module prüft die Datei weiter.
    als(u, s, "materialwart")
    groesse(s, 1280, 720)
    laden(s, "/materialablage/pruefungen", ".mat-freigaben-weg a")
    href = s.js("document.querySelector('.mat-freigaben-weg a').getAttribute('href')")
    assert href == f"/materialablage/ordner/{d['gid']}?freigaben=pruefer", href
    assert "Ordner → Bearbeiten" not in s.js("document.querySelector('#mat-inhalt').textContent")
    tippe(s, ".mat-freigaben-weg a")
    assert da(s, "document.querySelector('dialog[open] #od-reiter-freigaben[aria-selected=\"true\"]') && document.querySelector('dialog[open] .mf-vorlage input')", 20), \
        s.js("location.href + ' | ' + [...document.querySelectorAll('dialog[open]')].map((x) => x.id + ': ' + x.innerText.slice(0, 200)).join(' / ')")
    assert s.js("matchMedia('(pointer: fine)').matches && !matchMedia('(pointer: coarse)').matches")
    s.js("document.querySelector('dialog[open] .mf-vorlage input:not(:disabled):not(:checked)').click(); true")
    assert da(s, "document.querySelector('dialog[open] .mf-vorlage input:checked')", 5)
    karten = json.loads(s.js(ROLLENKARTEN))
    an = [k for k in karten if k["an"]]
    assert len(an) == 1, karten
    k = an[0]
    assert k["rand"] == ANTHRAZIT and ANTHRAZIT in k["schatten"] and k["fett"] == 700 and k["flaeche"] == WEISS, k
    assert "✓" in k["vor"] and k["klein"] == 400, k
    assert all("✓" not in x["vor"] and x["rand"] != ANTHRAZIT for x in karten if not x["an"]), karten
    k = json.loads(s.js(KNOPFZEILE))
    assert k["zeile"] and k["klebt"] == "sticky" and k["rollt"] > 20, k
    assert k["imDialog"] and k["imFenster"] and k["dialogRollt"] <= 0 and k["grund"] == WEISS and k["knoepfe"] == ["Schließen"], k
    s.js("(() => { const ds = [...document.querySelectorAll('dialog[open]')]; const bd = ds[ds.length - 1].querySelector('.dlg-body'); bd.scrollTop = bd.scrollHeight; return true; })()")
    k = json.loads(s.js(KNOPFZEILE))
    assert k["klebt"] == "sticky" and k["imDialog"] and k["imFenster"], ("unten", k)
    s.js("(() => { const ds = [...document.querySelectorAll('dialog[open]')], x = ds[ds.length - 1]; x.querySelector('.dlg-body').scrollTop = 0; x.focus(); return true; })()")
    for _ in range(60):
        s.taste("Tab", "Tab", 9)
        f = json.loads(s.js(FOKUS))
        if f["ende"]:
            break
        assert f["unten"] <= f["knopfzeile"] + 1, f
    assert f["ende"], ("Tab erreicht die Knopfzeile nicht", f)
    assert s.dialoge_zu(), s.js("JSON.stringify(history.state)")
    groesse(s, 1280, 900)


def artikel_seite(u, d, s, t):
    """Artikelseite: am Telefon „← Platzhalter Regal“ statt des Pfads (44 px), Inventarnummer und Titel oben, ein
    Produktbild klein (64 px) daneben; am Rechner der Pfad. Die kurze Seriennummer bricht nicht um; „ansehen“ und
    „Reservierung aufheben“ (fremde offene Prüfung, Material-Verwaltung) in einem Stil."""
    # Herkunft: test_plan_p5d_seiten.py::artikel_telefon und ::test_statisch (F37 mat-kopf-artikel, F38 mat-pfad-zurueck,
    # F40 .mat-nr nowrap, F53 ein Stil).
    aid = d["artikel"][0]
    for seite, breite, hoehe in ((t, 360, 740), (s, 1280, 900)):
        als(u, seite, "matverwaltung")
        groesse(seite, breite, hoehe)
        laden(seite, f"/materialablage/artikel/{aid}", ".mat-artikeltitel h1")
        seite.ruhe(1.0)
        a = seite.js("""(() => { const p = document.querySelector('#mat-inhalt .mat-pfad'); const z = p.querySelector('.mat-pfad-zurueck');
          const sichtbar = (e) => Boolean(e && e.getClientRects().length);
          const an = [...document.querySelectorAll('.mat-artikeltitel p.small :is(a, button).lnk')];
          const bild = document.querySelector('.mat-kopf-artikel img.mat-produktbild');
          const stil = (e) => { const c = getComputedStyle(e); return [c.color, c.textDecorationLine, c.fontSize]; };
          const nr = document.querySelector('.mat-artikeltitel .mat-nr');
          return { zurueck: sichtbar(z) ? z.textContent : null, glieder: [...p.querySelectorAll('.mat-pfad-glied')].filter(sichtbar).length,
                   zurueckH: sichtbar(z) ? z.querySelector('a').getBoundingClientRect().height : 0,
                   h1: Math.round(document.querySelector('.mat-artikeltitel h1').getBoundingClientRect().top + scrollY),
                   bild: sichtbar(bild) ? [Math.round(bild.getBoundingClientRect().width), Math.round(bild.getBoundingClientRect().top + scrollY)] : null,
                   stile: an.map(stil), texte: an.map((e) => e.textContent.trim()), nrZeilen: nr ? nr.getClientRects().length : 0 }; })()""")
        if breite < 600:
            assert a["zurueck"] == "← Platzhalter Regal" and a["glieder"] == 0 and a["zurueckH"] >= 44, a
            assert a["bild"] and a["bild"][0] <= 64 and a["bild"][1] <= a["h1"] + 4, a
        else:
            assert a["zurueck"] is None and a["glieder"] == 3, a
        assert a["texte"] == ["ansehen", "Reservierung aufheben"] and a["stile"][0] == a["stile"][1], a
        assert a["nrZeilen"] == 1, a
        assert not waagerecht(seite), breite
    groesse(t, 360, 740)


def ordner_ansicht(u, d, s, t):
    """Ordner (768 Touch, 1280 Maus): die erste Überschrift ist die H1 („Filter“ ohne Überschriftenrolle), die
    Seriennummern stehen in der engen Tabelle in einer Zeile."""
    # Herkunft: test_plan_p5d_seiten.py::ordner_ansicht und ::test_statisch (F46 #mat-filter-titel als p, F40).
    for seite, breite, hoehe in ((t, 768, 1024), (s, 1280, 900)):
        als(u, seite, "matverwaltung")
        groesse(seite, breite, hoehe)
        laden(seite, f"/materialablage/ordner/{d['regal']}", "#mat-inhalt table.mat-artikel")
        o = seite.js("""(() => ({ erste: document.querySelector('h1, h2, h3, h4').tagName,
          filterTitel: document.querySelector('#mat-filter-titel').tagName,
          nummern: [...document.querySelectorAll('#mat-inhalt .mat-nr')].filter((e) => e.getClientRects().length).map((e) => e.getClientRects().length) }))()""")
        assert o["erste"] == "H1" and o["filterTitel"] == "P", o
        assert o["nummern"] and all(n == 1 for n in o["nummern"]), o
        assert not waagerecht(seite), breite
    groesse(t, 360, 740)


def lebensdauer_psa(u, d, s):
    """Lebensdauer (Material-Verwaltung) und Meine PSA (Mitglied) ohne markierten Reiter, mit der Brotkrume „Übersicht /
    …“; die Rechenregel als Satz, die Formel im „i“; die Vorschau zählt Metall nicht mit."""
    # Herkunft: test_plan_p5d_seiten.py::lebensdauer_psa und ::test_statisch (F54 kein Reiter, uebersichtPfad; F55
    # Rechenweg im „i“).
    groesse(s, 1280, 900)
    for rolle, pfad, name in (("matverwaltung", "/materialablage/lebensdauer", "Lebensdauer"), ("mitglied", "/materialablage/meine-psa", "Meine PSA")):
        als(u, s, rolle)
        laden(s, pfad)
        z = s.js("""(() => ({ aktiv: document.querySelectorAll('.mat-nav a.aktiv').length,
          pfad: (document.querySelector('#mat-inhalt .mat-pfad') || {}).textContent || '',
          satz: (() => { const p = document.querySelector('.mat-ld-seite > p.help'); if (!p) return '';
            const k = p.cloneNode(true); k.querySelectorAll('.info').forEach((e) => e.remove()); return k.textContent; })(),
          info: (document.querySelector('.mat-ld-seite > p.help .info') || {}).textContent || '' }))()""")
        assert z["aktiv"] == 0 and z["pfad"].replace("\n", " ").split("←")[0].split() == ["Übersicht", "/", *name.split()], z
        if rolle == "matverwaltung":
            assert z["satz"].startswith("Jede Prüfung nennt, wie oft") and "÷" not in z["satz"] and "÷" in z["info"], z
            # Die Vorschau je Gliederung zählt nur Artikel mit Lebensdauer: sechs Gurte, der Karabiner (Metall) nicht.
            zeilen = s.js("""[...document.querySelectorAll('#mat-inhalt .mat-ld-tabelle tbody tr')].map((r) =>
              [r.querySelector('[data-l="Gliederung"]').textContent.trim(), r.querySelector('[data-l="mit Lebensdauer"]').textContent.trim()])""")
            assert ["Übung Gliederung", "6"] in zeilen and ["Platzhalter Gliederung Metall", "0"] in zeilen, zeilen


def weiter_in_die_pruefung(u, d, t):
    """„Als Nächstes zu prüfen“ (Prüfer, 390 Touch): die eigene offene Prüfung als Link „in Prüfung bei dir – weiter“
    (44 px, ohne die Marke mit dem eigenen Namen), der in die Prüfung führt; die Nullen als Satz, nicht „0 Artikel: …“."""
    # Herkunft: test_plan_p5d_seiten.py::uebersicht_weiter und ::test_statisch (F34, F56).
    als(u, t, "pruefer")
    groesse(t, 390, 844)
    laden(t, "/materialablage", ".mat-weiter a")
    t.ruhe(1.0)
    w = t.js("""(() => { const a = document.querySelector('.mat-weiter a'); a.scrollIntoView({ block: 'center' });
      return { text: a.textContent, href: a.getAttribute('href'), h: a.getBoundingClientRect().height,
               fremd: [...document.querySelectorAll('#mat-inhalt .mat-k-marke')].some((m) => m.textContent.includes('Übungskonto pruefer')) }; })()""")
    assert w["text"] == "in Prüfung bei dir – weiter" and w["href"] == f"/materialablage/pruefung/{d['pid']}" and w["h"] >= 44, w
    assert not w["fremd"], w
    null = t.js("(document.querySelector('.mat-nullzeile') || {}).textContent || ''")
    assert "0 Artikel" not in null, null
    assert t.klick(".mat-weiter a") is None
    assert da(t, f"location.pathname === '/materialablage/pruefung/{d['pid']}'"), "in die Prüfung"
    groesse(t, 360, 740)


# Zeichen je Zeile (wie test_plan_p4_rest.py) und die alten Regeln der Materialablage (100ch) als Stilblatt.
ZEILEN = r"""((sels) => {
  const out = {};
  for (const sel of sels) {
    const els = [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length);
    if (!els.length) continue;
    out[sel] = Math.max(...els.map((el) => {
      const zeilen = [];
      const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      let t;
      while ((t = w.nextNode())) {
        for (let i = 0; i < t.textContent.length; i++) {
          const r = document.createRange(); r.setStart(t, i); r.setEnd(t, i + 1);
          const q = r.getClientRects()[0];
          if (!q || q.width === 0) continue;
          const mitte = q.top + q.height / 2;
          let z = zeilen.find((x) => Math.abs(x.m - mitte) < 6);
          if (!z) { z = { m: mitte, n: 0 }; zeilen.push(z); }
          z.n++;
        }
      }
      return zeilen.length ? Math.max(...zeilen.map((z) => z.n)) : 0;
    }));
  }
  return out;
})"""
ALT_BREITE = """:where(#mat-inhalt, #mat-side) :is(.help, p.small, p.muted, .mat-bericht-fuss):not(.notice, .notice *), .mat-knopfgrund,
.mat-recherche-zeile > span { max-width: 100ch !important; }"""
TEXTE = ["#mat-inhalt .help", "#mat-inhalt p.small", "#mat-inhalt p.muted", "#mat-inhalt .mat-knopfgrund"]
GRENZE = 78                      # 55ch ergeben gemessen höchstens rund 70–75 Zeichen


def zeilenbreite(u, d, s):
    """Fließtext ohne Kasten (Hilfesätze, kleine und leise Absätze, Grund eines ausgegrauten Knopfs) höchstens etwa 70
    Zeichen je Zeile bei 1280 px – mit der alten Regel (100ch) darübergelegt stand mindestens einer über 100."""
    # Herkunft: test_plan_p5_polish.py::zeilenbreite und ::test_statisch (3; die Regeln selbst stehen in
    # test_regeln_quelltext.py::test_eine_zeilenbreite_fuer_hilfetexte).
    groesse(s, 1280, 900)
    vorher_max = 0
    for rolle, pfad, warten in (("materialwart", "/materialablage/pruefungen", "#pr-liste table, #pr-liste .leerzustand"),
                                ("materialwart", "/materialablage/meine-psa", "#mat-inhalt h1"),
                                ("matverwaltung", "/materialablage/lebensdauer", "#mat-inhalt h1"),
                                ("matverwaltung", "/materialablage/katalog/formulare", "#mat-inhalt h1")):
        als(u, s, rolle)
        ruhig_laden(s, pfad, warten)
        s.b.warten(0.4)
        nachher = s.js(f"({ZEILEN})({json.dumps(TEXTE)})")
        s.js(f"(() => {{ const st = document.createElement('style'); st.textContent = {json.dumps(ALT_BREITE)}; document.head.append(st); return true; }})()")
        vorher = s.js(f"({ZEILEN})({json.dumps(TEXTE)})")
        assert nachher, (pfad, "nichts gemessen")
        for sel, n in nachher.items():
            assert n <= GRENZE, (pfad, sel, n)
            vorher_max = max(vorher_max, vorher.get(sel) or 0)
        assert not waagerecht(s), pfad
    assert vorher_max > 100, vorher_max


# --- 6. Reiter, Auswahlstil, Übung ----------------------------------------------------------------------------------------------

REITER = ("[...document.querySelectorAll('.mat-nav a')].filter((a) => a.classList.contains('aktiv') || a.hasAttribute('aria-current'))"
          ".map((a) => [a.textContent.trim(), a.getAttribute('aria-current'), a.classList.contains('aktiv')])")


def reiter_aktuell(u, d, s):
    """Genau der markierte Reiter der Materialablage trägt aria-current="page" (Übersicht, Prüfungen, Bestand, Katalog,
    Prüfformulare); die Lebensdauer markiert keinen."""
    # Herkunft: test_plan_p6_navi.py::aktive_seite (Reiter der Materialablage) und ::test_statisch (C6 in material.js);
    # die Hauptnavigation prüft die Datei weiter.
    als(u, s, "matverwaltung")
    groesse(s, 1280, 900)
    for pfad, name in (("/materialablage", "Übersicht"), ("/materialablage/pruefungen", "Prüfungen"),
                       ("/materialablage/bestand", "Bestand"), ("/materialablage/katalog", "Katalog"),
                       ("/materialablage/katalog/formulare", "Prüfformulare")):
        laden(s, pfad, ".mat-nav a.aktiv")
        assert s.js(REITER) == [[name, "page", True]], (pfad, s.js(REITER))
    laden(s, "/materialablage/lebensdauer")
    assert s.js(REITER) == [], s.js(REITER)


# Alle sichtbaren Knöpfe eines Umschalters: Zustand und Aussehen.
MESSEN_WAHL = """((sel) => JSON.stringify([...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length).map((e) => {
  const s = getComputedStyle(e), v = getComputedStyle(e, '::before'), r = e.getBoundingClientRect();
  const an = ['aria-pressed', 'aria-checked', 'aria-selected'].some((a) => e.getAttribute(a) === 'true');
  return { text: e.innerText.replace(/\\s+/g, ' ').trim(), an: an, flaeche: s.backgroundColor, schrift: s.color, fett: +s.fontWeight,
    rand: s.borderTopColor, randbreite: s.borderTopWidth, schatten: s.boxShadow, vor: v.content, h: Math.round(r.height), b: Math.round(r.width) }; })))"""


def pruefe_wahl(s, wo, sel, farbe=ANTHRAZIT, hoehe=44):
    """Der gewählte Knopf unter sel: weiß, fett, Rand in farbe (Schatten nach innen), „✓“ davor – die übrigen ohne „✓“,
    nicht fett, ohne den Rand der Auswahl. Unter Touch ist die Fläche mindestens hoehe px hoch."""
    k = json.loads(s.js(f"{MESSEN_WAHL}({json.dumps(sel)})"))
    an = [x for x in k if x["an"]]
    assert len(an) == 1 and len(k) >= 2, (wo, k)
    g = an[0]
    assert g["flaeche"] == WEISS and g["fett"] >= 700, (wo, g)
    assert "inset" in g["schatten"] and g["schatten"].startswith(farbe), (wo, g)
    assert kontrast(farbe) >= 3 and kontrast(g["schrift"]) >= 4.5, (wo, g, kontrast(farbe), kontrast(g["schrift"]))
    assert "✓" in g["vor"], (wo, g)
    for x in k:
        if not x["an"]:
            assert x["fett"] < 700 and x["vor"] in ("none", "normal") and "inset" not in x["schatten"], (wo, x)
    if s.touch:
        assert all(x["h"] >= hoehe for x in k), (wo, [(x["text"], x["h"]) for x in k])
    return g, [x for x in k if not x["an"]]


def fokus_auf_wahl(s, wo, sel, innen=False):
    """Tastaturfokus auf dem gewählten Knopf: Ring der App (2 px Anthrazit) und gelber Hof kommen zum Rand der Auswahl."""
    s.taste("Shift", "ShiftLeft", 16)      # Tastatur als letzte Eingabe – :focus-visible gilt auch nach einem Klick davor
    f = json.loads(s.js(f"""JSON.stringify((() => {{ const e = [...document.querySelectorAll({json.dumps(sel)})].find((x) => x.getClientRects().length);
      const vor = getComputedStyle(e).boxShadow; e.focus();
      const st = getComputedStyle(e); return {{ sichtbar: e.matches(':focus-visible'), vor: vor, nach: st.boxShadow, ring: st.outlineStyle + ' ' + st.outlineWidth + ' ' + st.outlineColor }}; }})())"""))
    assert f["sichtbar"] and f["ring"] == f"solid 2px {ANTHRAZIT}", (wo, f)
    assert HOF not in f["vor"] and HOF in f["nach"] and f["nach"].count("inset") == (2 if innen else 1), (wo, f)


def auswahlstil(u, d, s, t):
    """Ein Auswahlstil (Rand + „✓“ + fett) bei 1280 (Maus) und 360 (Touch, 44 px): Filter von „Prüfungen“ (Anthrazit);
    in einer Prüfung die Antwort wie das Soll grün, die Abweichung rot (Rand und Schrift), mit Fokus Ring und Hof dazu;
    das Ergebnis „einsatzbereit“ grün, „instand setzen“ Anthrazit mit gelbem Band innen, „aussondern empfohlen“ rot.
    Nicht gewählt: Antworten 1 px, Ergebnisse 2 px grau umrandet. Legt je Größe einen Artikel an und beginnt seine
    Prüfung – darum nach den Listen."""
    # Herkunft: test_plan_p6_stil.py::material und ::test_statisch (F16: keine eigene Regel für „gewählt“ in material.css,
    # graue Ränder, Statusfarben über --auswahl-farbe); die übrigen Module prüft die Datei weiter.
    from einfuehrung_browser import PASSWORT, mail
    grau = s.js(f"{TOKEN_JS}('--grau')")
    for seite, breite, hoehe in ((s, 1280, 900), (t, 360, 740)):
        a = neuer_artikel(u.adm, d["hms"], d["lager"], serial_no=f"PLATZH-STIL-{breite}")
        r = starten(u._anmelden(mail("pruefer"), PASSWORT), a["id"])
        assert r.status_code == 201, r.get_json()
        pid = r.json["pruefung"]["id"]
        als(u, seite, "pruefer")
        groesse(seite, breite, hoehe)
        laden(seite, "/materialablage/pruefungen", "#pr-filter [aria-pressed=true]")
        if seite.js("(() => { const k = document.querySelector('.mat-filterklappe-knopf[aria-expanded=false]'); return !!k && k.getClientRects().length > 0; })()"):
            seite.js("document.querySelector('.mat-filterklappe-knopf').click(); true")      # am Telefon hinter „Filter (n)“
        assert da(seite, "document.querySelector('#pr-filter button').getClientRects().length > 0", 5), "Filter der Prüfungen"
        g, _ = pruefe_wahl(seite, ("Filter", breite), "#pr-filter button")
        assert g["rand"] == ANTHRAZIT, g
        laden(seite, f"/materialablage/pruefung/{pid}", ".mat-wahl3 [role=radio]")
        rid = seite.js("document.querySelector('.mat-wahl3 button.abw').dataset.rid")
        gruppe = f".mat-wahl3:has(button[data-rid='{rid}'])"
        for klasse, farbe in (("abw", ROT_DUNKEL), ("soll", OK)):
            seite.js(f"document.querySelector(\"{gruppe} button.{klasse}\").click(); true")
            assert da(seite, f"document.querySelector(\"{gruppe} button.{klasse}[aria-checked=true]\") && !document.querySelector('.mat-punkt.laedt')", 10), klasse
            g, frei = pruefe_wahl(seite, ("Antwort", klasse, breite), f"{gruppe} button", farbe)
            assert g["schrift"] == farbe, g
            assert all(x["rand"] == grau and x["randbreite"] == "1px" for x in frei), frei
        fokus_auf_wahl(seite, ("Antwort", breite), f"{gruppe} button[aria-checked=true]", innen=True)
        ergebnisse = seite.js("[...document.querySelectorAll('.mat-ergebnis button')].map((b) => [b.dataset.e, b.disabled])")
        assert ergebnisse == [["einsatzbereit", False], ["instandsetzen", False], ["aussondern_empfohlen", False]], ergebnisse
        for e, farbe in (("einsatzbereit", OK), ("instandsetzen", ANTHRAZIT), ("aussondern_empfohlen", ROT_DUNKEL)):
            seite.js(f"document.querySelector('.mat-ergebnis button.e-{e}').click(); true")
            assert da(seite, f"document.querySelector('.mat-ergebnis button.e-{e}[aria-checked=true]')", 10), e
            g, frei = pruefe_wahl(seite, ("Ergebnis", e, breite), ".mat-ergebnis button", farbe)
            assert g["rand"] == farbe and ("255, 237, 0" in g["schatten"]) == (e == "instandsetzen"), g
            assert all(x["rand"] == grau and x["randbreite"] == "2px" for x in frei), frei
    groesse(t, 360, 740)


def pflichtmarke(u, d, s):
    """Die Marke „ist Pflicht“ (Foto bzw. Bemerkung, wo die Prüfung sie verlangt) steht dunkelrot und fett – gemessen an einer
    Sonde mit Platzhalter, der Zustand selbst braucht eine Prüfung mit Mangel und Pflichtfoto."""
    # Herkunft: test_plan_p6_folge.py::test_pflicht (.mat-pflicht in material.css; die Sternchen-Regel bleibt dort).
    laden(s, "/materialablage")
    m = s.js("""(() => { const e = document.createElement('span'); e.className = 'mat-pflicht'; e.textContent = 'Platzhalter';
      document.querySelector('#mat-inhalt').append(e); const c = getComputedStyle(e); const w = [c.color, c.fontWeight]; e.remove(); return w; })()""")
    # Seit dem UI/UX-Audit (MP-06) im lesbaren Dunkelrot --rot-auf-flaeche (AA auf der Mangelfläche), nicht --rot.
    assert m == [s.js(f"{TOKEN_JS}('--rot-auf-flaeche')"), "700"], m


def uebung_standard_n(u, d, s):
    """Die Übung (Teil „Material-Verwaltung“) nennt auf „Prüfformulare“ dieselbe Zahl wie der Server: „Standard für alle
    Produkte der Kategorie ohne eigenes Formular (n)“ – für die Gurte der Welt 1, nicht 0."""
    # Herkunft: test_plan_p5d_seiten.py::test_standard_n (standard_n in uebung/material.js).
    als(u, s, "matverwaltung")
    groesse(s, 1280, 900)
    s.oeffnen(u.adresse("material", "verwaltung", 0), warten=1.0)
    assert s.warte("window.S && S.einfuehrung && S.einfuehrung.zustand() && S.einfuehrung.zustand().bereit", 15), "Übung bereit"
    s.oeffnen("/materialablage/katalog/formulare?uebung=verwaltung", warten=0.5)
    gilt = s.warte("""(() => { const g = [...document.querySelectorAll('.mat-pool-gruppe')].map((x) => [x.querySelector('h2').textContent.trim(),
      (x.querySelector('.mat-pool-gilt') || {}).textContent || '']); return g.length ? g : null; })()""", 15)
    assert gilt, "Prüfformulare der Übung"
    gurte = [t for h, t in gilt if "Gurte" in h]
    assert gurte and gurte[0].strip() == "Standard für alle Produkte der Kategorie ohne eigenes Formular (1)", gilt


def uebung_text(u, d, s, t):
    """Übung „Materialwart“, Ablauf „Prüfdurchgang“: am Telefon nennt der Schritt das Menü „Mehr“, am Rechner
    „Prüfdurchgänge“. Zuletzt, weil die Übung im Fenster weiterläuft."""
    # Herkunft: test_plan_p5_polish.py::uebung_text und ::test_statisch (6).
    for seite, breite, hoehe, menue in ((t, 360, 780, "„Mehr“"), (s, 1280, 900, "„Prüfdurchgänge“")):
        als(u, seite, "materialwart")
        groesse(seite, breite, hoehe)
        seite.oeffnen(u.adresse("material", "materialwart", 0), warten=1.0)
        ablauf = seite.warte("window.S && S.einfuehrung && S.einfuehrung.teile('material').materialwart"
                             " && S.einfuehrung.teile('material').materialwart.ablaeufe.findIndex((a) => a.titel === 'Prüfdurchgang') + 1", 15)
        assert ablauf, "Ablauf „Prüfdurchgang“"
        seite.oeffnen(u.adresse("material", "materialwart", ablauf - 1), warten=1.0)
        text = seite.warte("document.querySelector('.fuehrung-blase:not([hidden])') && /Prüfdurchgang/.test(document.querySelector('.fuehrung-blase').textContent) && document.querySelector('.fuehrung-blase').textContent", 15)
        assert text and f"steht dasselbe im Menü {menue}." in text, (breite, text)


# --- Ablauf ---------------------------------------------------------------------------------------------------------------------

def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        los = time.time()
        d = aufbauen(u)
        print(f"Welt aufgebaut ({time.time() - los:.1f} s)")
        s = u.seite("matverwaltung", 1280, 900, False, angebot=False)     # Maus
        t = u.seite("matverwaltung", 360, 740, True, angebot=False)       # Finger
        try:
            for name, schritte in (
                    ("1. Tippflächen und Kopfzellen", (lambda: ziele_maus(u, d, s), lambda: ziele_finger(u, d, t))),
                    ("2. Fokusring", (lambda: fokusring(u, d, s),)),
                    ("3. Sortieren", (lambda: sortieren_tastatur(u, d, s, t), lambda: sortwahl(u, d, s, t),
                                      lambda: kartenkopf(u, d, s, t))),
                    ("4. Listen", (lambda: tabellen(u, d, s, t), lambda: zahlmarken(u, d, s), lambda: kleinigkeiten(u, d, s, t))),
                    ("5. Seiten und Zeilenbreite", (lambda: formulare_liste(u, d, s), lambda: platzhalter(u, d, t),
                                                    lambda: burger_platz(u, d, t), lambda: freigaben_vergeben(u, d, s),
                                                    lambda: artikel_seite(u, d, s, t), lambda: ordner_ansicht(u, d, s, t),
                                                    lambda: lebensdauer_psa(u, d, s), lambda: weiter_in_die_pruefung(u, d, t),
                                                    lambda: zeilenbreite(u, d, s))),
                    ("6. Reiter, Auswahlstil, Übung", (lambda: reiter_aktuell(u, d, s), lambda: pflichtmarke(u, d, s),
                                                       lambda: auswahlstil(u, d, s, t), lambda: uebung_standard_n(u, d, s),
                                                       lambda: uebung_text(u, d, s, t)))):
                los = time.time()
                for schritt in schritte:
                    schritt()
                ohne_fehler(s)
                ohne_fehler(t)
                print(f"{name}: bestanden ({time.time() - los:.1f} s)")
        finally:
            s.schliessen()
            t.schliessen()
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
    print(json.dumps({"ok": True}))
