"""Phase 6, zweite Folgerunde (Freigabe des Nutzers vom 08.12.2026):  python tests/test_plan_p6_folge2.py  oder
pytest tests/test_plan_p6_folge2.py

1. Weitere Pflichtfelder mit „(Pflicht)“ – die fünf aus der ersten Folgerunde (Album, Einwurf, „Konto anlegen“,
   Prüfformular-Editor, „Neue Version“) und die beim gründlichen Suchen gefundenen (Felder, die der Server als Pflicht
   prüft). Jedes Feld mit `required` trägt „(Pflicht)“ – außer in den Formularen der Anmeldung, in denen jedes Feld
   Pflicht ist und das eine freiwillige „(optional)“ heißt.
2. „angemeldete Nutzer“ neutral: Anmeldeseite und Profil; „Nutzer“ steht in keinem sichtbaren Text der Vorlagen mehr.
3. Seitenkopf des Editors: Lange Speicherstände brechen ab 641 px um, statt die Knöpfe über die Kopfzeile zu schieben –
   im Browser alle langen Stände bei 1024/1280/1440/1920 px mit der Maus und 1024/1180 px am Finger: kein Knopf rechts
   über der Kopfzeile, Stand ganz zu sehen (nicht abgeschnitten), Knopfreihe in einer Zeile.

Alles Platzhalter. Ohne Chromium wird der Browserteil übersprungen (rc 0)."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


# --- 1. „(Pflicht)“ ------------------------------------------------------------------------------------------------------

PFLICHT = {
    "app/static/js/map.js": ('<label for="al-title">Titel (Pflicht)</label>', '<label for="ew-title">Titel (Pflicht)</label>'),
    "app/static/js/admin.js": ('<label for="u-email">E-Mail-Adresse (Pflicht)</label>',),
    "app/static/js/pruefungen.js": ('<label for="lk-url">Adresse (Pflicht)</label>',),
    "app/material/static/freigaben.js": ('<label for="mf-person">Person (Pflicht)</label>',),
    "app/templates/profil.html": ('<label for="name">Name (Pflicht)</label>',),
    "app/material/static/material.js": (
        '<label for="fp-titel">Titel (Pflicht)</label>', '<label for="nv-titel">Titel (Pflicht)</label>',
        '<label for="rd-titel">Titel (Pflicht)</label>', '<label for="od-name">Name (Pflicht)</label>',
        '<label for="kd-name">Name (Pflicht)</label>', '<label for="pd-her">Hersteller (Pflicht)</label>',
        '<label for="pd-mod">Modell (Pflicht)</label>', '<label for="bt-${i}-bez">Bezeichnung (Pflicht)</label>',
        '<label for="fa-kat">Kategorie (Pool, Pflicht)</label>', '<label for="fa-titel">Titel (Pflicht)</label>',
        '<label for="me-her">Hersteller (Pflicht)</label>', '<label for="me-mod">Modell (Pflicht)</label>',
        '<label for="rr-titel">Titel (Pflicht)</label>'),
}


def test_pflicht_beschriftungen():
    for datei, zeilen in PFLICHT.items():
        text = lies(datei)
        for zeile in zeilen:
            assert zeile in text, (datei, zeile)


def test_required_hat_kennzeichen():
    """Jedes Feld mit `required` (mit Kennung und <label for>) heißt „… (Pflicht)“ – außer auf der Anmeldeseite und bei
    den Passwörtern im Profil: Dort ist jedes Feld Pflicht, das eine freiwillige heißt „(optional)“."""
    ausnahmen = {"app/templates/login.html", "app/templates/profil.html"}
    fehlt = []
    for wurzel, _, dateien in os.walk(os.path.join(WURZEL, "app")):
        if "vendor" in wurzel:
            continue
        for name in dateien:
            if not name.endswith((".js", ".html")):
                continue
            rel = os.path.relpath(os.path.join(wurzel, name), WURZEL)
            if rel in ausnahmen:
                continue
            text = lies(rel)
            for m in re.finditer(r"<(?:input|select|textarea)\b[^>]*?(?<![-\w])required\b[^>]*>", text, re.S):
                kennung = re.search(r'\bid="([^"]+)"', m.group(0))
                if not kennung:
                    continue
                label = re.search(r'<label[^>]*for="%s"[^>]*>(.*?)</label>' % re.escape(kennung.group(1)), text, re.S)
                if label and not re.search(r"\(Pflicht|Pflicht\)", label.group(1)):
                    fehlt.append(f"{rel}: {kennung.group(1)} – {label.group(1)[:60]}")
    assert not fehlt, fehlt
    # Die Anmeldeformulare: Das einzige freiwillige Feld ist als solches gekennzeichnet.
    assert '<label for="reason">Begründung <span class="muted">(optional)</span></label>' in lies("app/templates/login.html")


# --- 2. „angemeldete Nutzer“ ------------------------------------------------------------------------------------------

def test_angemeldete_neutral():
    assert '<p class="small">Die Inhalte sind nur nach der Anmeldung sichtbar.</p>' in lies("app/templates/login.html")
    assert ("Name und Kontaktdaten sind für alle anderen Angemeldeten sichtbar, wenn du als Ansprechpartner eingetragen bist."
            in lies("app/templates/profil.html"))
    # In keiner Vorlage steht „Nutzer“ noch außerhalb eines Jinja-Kommentars.
    vorlagen = os.path.join(WURZEL, "app", "templates")
    for wurzel, _, dateien in os.walk(vorlagen):
        for name in dateien:
            if name.endswith(".html"):
                rel = os.path.relpath(os.path.join(wurzel, name), WURZEL)
                ohne = re.sub(r"\{#.*?#\}", "", lies(rel), flags=re.S)
                assert "Nutzer" not in ohne, rel


# --- 3. Seitenkopf mit langem Speicherstand -------------------------------------------------------------------------

def test_kopf_statisch():
    css = lies("app/static/css/app.css")
    block = css[css.index("@media (min-width: 641px) {\n  .wiki-head.editing-head .btn-row"):]
    block = block[:block.index("\n}")]
    assert ".wiki-head.editing-head .btn-row { flex: 0 1 auto; min-width: 0; flex-wrap: nowrap; }" in block
    assert "white-space: normal;" in block and "flex: 0 1 auto; min-width: 0;" in block


LANGE_STAENDE = ("Nicht gespeichert – keine Berechtigung mehr", "Nicht gespeichert – die Seite wurde zwischenzeitlich geändert",
                 "Nicht gespeichert – der Artikel wäre leer", "Platzhalter Konto Eins bearbeitet jetzt – nicht mehr gespeichert",
                 "Lade Platzhalter-Datei-mit-sehr-langem-Dateinamen-0000.jpg hoch (1/3) …")

KOPF = """JSON.stringify((() => { const h = document.querySelector('.wiki-head'), hr = h.getBoundingClientRect(), st = document.querySelector('#ed-status');
  const kinder = [...h.querySelectorAll('.btn-row > *')].filter((e) => e.getClientRects().length && getComputedStyle(e).display !== 'none');
  const tops = new Set(kinder.filter((e) => e !== st).map((e) => Math.round(e.getBoundingClientRect().top / 10)));
  return { rechts: Math.round(Math.max(...kinder.map((e) => e.getBoundingClientRect().right))), linie: Math.round(hr.right),
    abgeschnitten: st.scrollWidth > st.clientWidth + 1 || st.scrollHeight > st.clientHeight + 1, zeilen: tops.size,
    stand: Math.round(st.getBoundingClientRect().height), kopf: Math.round(hr.height) }; })())"""


def kopf(u, seiten):
    """Je Größe eine eigene Seite: Den Schreibplatz einer Seite hält das Konto nach dem Verlassen noch kurz."""
    for (breite, hoehe, touch), seite in zip(((1024, 768, False), (1280, 800, False), (1440, 900, False),
                                              (1920, 1080, False), (1024, 768, True), (1180, 820, True)), seiten):
        s = u.seite("redakteur", breite, hoehe, touch)
        try:
            s.oeffnen(f"/stroemipedia/{seite['slug']}", warten=0.5)
            angebot_weg(s)
            assert da(s, "document.querySelector('#pg-edit')", 15)
            s.js("document.querySelector('#pg-edit').click(); true")
            assert da(s, "document.querySelector('.wiki-head.editing-head #ed-status') && document.querySelector('#editor .ProseMirror')", 20)
            for text in LANGE_STAENDE:
                s.js("(() => { const st = document.querySelector('#ed-status'); st.textContent = %s; st.classList.add('warn'); return true; })()"
                     % json.dumps(text))
                assert da(s, "document.querySelector('#ed-status').textContent === %s" % json.dumps(text), 5)
                m = json.loads(s.js(KOPF))
                wo = (breite, touch, text)
                assert m["rechts"] <= m["linie"], (wo, m)
                assert not m["abgeschnitten"] and m["zeilen"] == 1, (wo, m)
                assert m["stand"] <= 40 and m["kopf"] <= (62 if touch else 48), (wo, m)
            s.sammeln()
            assert not s.fehler, s.fehler
        finally:
            s.schliessen()


def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def angebot_weg(s):
    if s.warte("!!document.querySelector('#einf-nicht-jetzt')", 2):
        s.js("document.querySelector('#einf-nicht-jetzt').click(); true")
        s.warte("!document.querySelector('#einf-nicht-jetzt') && !document.documentElement.classList.contains('fuehrung-leiste')", 5)


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        c = u._anmelden("uebung-redakteur@example.invalid", "passwort1")
        seiten = []
        for n in range(6):
            r = c.post("/api/wiki/pages", json={"title": f"Platzhalter Folgerunde Zwei {n}", "parent_id": None,
                                                "content": f"# Platzhalter Folgerunde Zwei {n}\n\nPlatzhaltertext."})
            assert r.status_code == 201, r.get_json()
            seiten.append(r.json["page"])
        kopf(u, seiten)
        print("Seitenkopf mit langem Speicherstand bestanden.")


if __name__ == "__main__":
    test_pflicht_beschriftungen()
    test_required_hat_kennzeichen()
    test_angemeldete_neutral()
    test_kopf_statisch()
    test_browser()
    print("Alle Prüfungen bestanden.")
