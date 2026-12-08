"""Phase 6, zweite Folgerunde (Freigabe des Nutzers vom 08.12.2026):  python tests/test_plan_p6_folge2.py  oder
pytest tests/test_plan_p6_folge2.py

1. Weitere Pflichtfelder mit „(Pflicht)“ – die fünf aus der ersten Folgerunde (Album, Einwurf, „Konto anlegen“,
   Prüfformular-Editor, „Neue Version“) und die beim gründlichen Suchen gefundenen (Felder, die der Server als Pflicht
   prüft). Jedes Feld mit `required` trägt „(Pflicht)“ – außer in den Formularen der Anmeldung, in denen jedes Feld
   Pflicht ist und das eine freiwillige „(optional)“ heißt.
2. „angemeldete Nutzer“ neutral: Anmeldeseite und Profil; „Nutzer“ steht in keinem sichtbaren Text der Vorlagen mehr.

Alles Platzhalter."""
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


if __name__ == "__main__":
    test_pflicht_beschriftungen()
    test_required_hat_kennzeichen()
    test_angemeldete_neutral()
    print("Alle Prüfungen bestanden.")
