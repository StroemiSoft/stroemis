"""Maßnahmenplan Phase 5a, F1 (Critique 04.12.2026, P1): Reiter der Riegenkarten mit Auswahlzustand.

Reiter (Teilnehmende, Leistungen, Bewertung, Mängel) und Ansichtsumschalter der Bewertung (Matrix, je Leistung, je
Teilnehmende) haben role="tab" – jetzt auch aria-selected, aria-controls auf ein tabpanel (#reiter-inhalt bzw.
#bew-inhalt mit aria-labelledby), nur der aktive Reiter in der Tab-Reihenfolge, und Pfeil links/rechts, Pos1 und Ende
wählen den Nachbarn (mit Umlauf), wie die Reiter der Materialablage. Vorher stand der aktive Reiter nur in Farbe.

1. Statisch: Quelltext. 2. Browser (Chromium über tests/einfuehrung_browser.Umgebung): 1280 × 900 Maus, Tastatur.

Aufruf: python tests/test_plan_p5a_reiter.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as f:
        return f.read()


def test_statisch():
    js = lies("app/static/js/pruefungen.js")
    assert 'role="tablist" aria-label="Bereiche des Lehrgangs"' in js
    for name in ("teilnehmer", "leistungen", "bewertung", "maengel"):
        assert f'role="tab" id="reiter-{name}" aria-controls="reiter-inhalt" data-reiter="{name}"' in js, name
    assert '<div id="reiter-inhalt" role="tabpanel"></div>' in js
    assert 'b.setAttribute("aria-selected", String(an));' in js and "b.tabIndex = an ? 0 : -1;" in js
    assert 'ziel.setAttribute("aria-labelledby", `reiter-${state.reiter}`);' in js
    assert 'role="tablist" aria-label="Ansicht der Bewertung"' in js
    assert 'aria-controls="bew-inhalt" aria-selected="${a === k}" tabindex="${a === k ? 0 : -1}"' in js
    assert '<div id="bew-inhalt" role="tabpanel" aria-labelledby="bew-ansicht-${a}">' in js
    assert "{ ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key]" in js
    print("Statisch bestanden.")


def daten(u):
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Platzhalter-Lehrgang", "status": "laufend",
                                                       "ausbilder": [{"user_id": u.ids["redakteur"], "funktion": "Leitung", "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
    for v, n in (("Anna", "Platzhalter"), ("Bernd", "Beispiel")):
        assert c.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"vorname": v, "name": n}).status_code == 201
    assert c.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": "Platzhalter-Leistung"}).status_code == 201
    return lid


# Je tablist: welche Reiter ausgewählt, welche in der Tab-Reihenfolge, wo der Fokus steht, ob aria-controls und das
# tabpanel zusammenpassen.
ZUSTAND = """JSON.stringify([...document.querySelectorAll('#pruef [role=tablist]')].map((l) => {
  const tabs = [...l.querySelectorAll('[role=tab]')];
  const sel = tabs.filter((t) => t.getAttribute('aria-selected') === 'true');
  const panel = sel.length === 1 ? document.getElementById(sel[0].getAttribute('aria-controls')) : null;
  return { name: l.getAttribute('aria-label'), alle: tabs.length,
           ohneZustand: tabs.filter((t) => !['true', 'false'].includes(t.getAttribute('aria-selected'))).length,
           sel: sel.map((t) => t.id), tabstopp: tabs.filter((t) => t.tabIndex === 0).map((t) => t.id),
           fokus: document.activeElement && document.activeElement.id,
           panel: panel && panel.getAttribute('role'), beschriftet: panel && panel.getAttribute('aria-labelledby') }; }))"""

PFEILE = {"ArrowRight": ("ArrowRight", 39), "ArrowLeft": ("ArrowLeft", 37), "Home": ("Home", 36), "End": ("End", 35)}


def test_browser(u, lid):
    from einfuehrung_browser import uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    s = u.seite("redakteur", 1280, 900, False, angebot=False)

    def taste(name):
        code, nr = PFEILE[name]
        s.taste(name, code, nr)

    def zustand():
        return {z["name"]: z for z in json.loads(s.js(ZUSTAND))}

    def erwarte(liste, gewaehlt, fokus=True):
        assert s.warte(f"document.querySelector('#pruef [role=tablist][aria-label=\"{liste}\"] [aria-selected=true]')"
                       f" && document.querySelector('#pruef [role=tablist][aria-label=\"{liste}\"] [aria-selected=true]').id === '{gewaehlt}'", 5), \
            (liste, gewaehlt, zustand())
        z = zustand()[liste]
        assert z["ohneZustand"] == 0 and z["sel"] == [gewaehlt] and z["tabstopp"] == [gewaehlt], z
        assert z["panel"] == "tabpanel" and z["beschriftet"] == gewaehlt, z
        if fokus:
            assert z["fokus"] == gewaehlt, z

    try:
        s.oeffnen(f"/riegenkarten/{lid}#teilnehmer", warten=1.0)
        if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
            s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
            s.warte("!document.querySelector('.einfuehrung-angebot')", 5)
        assert s.warte("!!document.querySelector('#pruef [role=tab][data-reiter=teilnehmer][aria-selected=true]')", 5)
        erwarte("Bereiche des Lehrgangs", "reiter-teilnehmer", fokus=False)
        # Hauptreiter mit der Tastatur: rechts, Ende, rechts (Umlauf), links (Umlauf zurück), Pos1.
        s.js("document.getElementById('reiter-teilnehmer').focus(); true")
        for name, ziel in (("ArrowRight", "reiter-leistungen"), ("End", "reiter-maengel"), ("ArrowRight", "reiter-teilnehmer"),
                           ("ArrowLeft", "reiter-maengel"), ("Home", "reiter-teilnehmer"), ("ArrowRight", "reiter-leistungen"),
                           ("ArrowRight", "reiter-bewertung")):
            taste(name)
            erwarte("Bereiche des Lehrgangs", ziel)
        assert s.js("location.hash") == "#bewertung"
        # Umschalter der Bewertung: neu gezeichnet bei jedem Wechsel, der Fokus bleibt trotzdem am gewählten Knopf.
        assert s.warte("!!document.querySelector('#bew-inhalt')", 5)
        a = s.js("document.querySelector('#pruef [role=tab][data-a][aria-selected=true]').id")
        s.js(f"document.getElementById('{a}').focus(); true")
        reihe = ["bew-ansicht-matrix", "bew-ansicht-leistung", "bew-ansicht-tn"]
        i = reihe.index(a)
        for name, schritt in (("ArrowRight", 1), ("ArrowRight", 1), ("ArrowRight", 1), ("ArrowLeft", -1), ("Home", None), ("End", None)):
            taste(name)
            i = 0 if name == "Home" else 2 if name == "End" else (i + schritt) % 3
            erwarte("Ansicht der Bewertung", reihe[i])
            erwarte("Bereiche des Lehrgangs", "reiter-bewertung", fokus=False)
        # Mit der Maus gewählt: derselbe Zustand.
        assert s.klick("#bew-ansicht-matrix") is None
        erwarte("Ansicht der Bewertung", "bew-ansicht-matrix", fokus=False)
        assert s.klick("#reiter-maengel") is None
        erwarte("Bereiche des Lehrgangs", "reiter-maengel", fokus=False)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()
    print("Browser (1280 Maus und Tastatur) bestanden.")


if __name__ == "__main__":
    test_statisch()
    from einfuehrung_browser import Umgebung
    with Umgebung() as u:
        lid = daten(u)
        test_browser(u, lid)
