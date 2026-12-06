"""Maßnahmenplan Phase 5d, Paket „Formulare“:
python tests/test_plan_p5d_formulare.py  oder  pytest tests/test_plan_p5d_formulare.py

F28 Prüfpunkte neutral statt im Sie (Entscheidung 6 des Nutzers vom 06.12.2026): Die Petzl-Prüfpunkte des
    Beispielbestands (scripts/beispielbestand_petzl_punkte.json) stehen als knappe Frage oder Feststellung ohne Anrede
    („Seriennummer und CE-Kennzeichnung vorhanden und lesbar?“) – weder „Sie“ noch „du“. Der Sollwert passt dazu (bei
    „ja“ heißt „ja“ in Ordnung, die fünf Vorgeschichte-Punkte der Abseilachten fragen nach dem Schaden, Soll „nein“).
    Zahl der Punkte, Gruppen, Arten, Pflicht, Sollwerte, „kritisch“ und Fundstellen sind unverändert (Prüfsumme über
    diese Felder vom Stand vor der Umstellung); der Herstellerwortlaut bleibt je Punkt im Feld „wortlaut“.

Nur statisch (Datei und Skript), kein Browser. Inhalte: die Recherche-Kopie im Repository, keine erfundenen Daten."""
import hashlib
import importlib.util
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PETZL = os.path.join(WURZEL, "scripts", "beispielbestand_petzl_punkte.json")
# Anrede in einem Prüfpunkt – weder Sie-Form noch du-Form (Designsprache, Abschnitt „Texte“, seit 06.12.2026).
ANREDE = re.compile(r"\b(Sie|Ihr|Ihre|Ihrem|Ihren|Ihrer|Ihres|du|dein|deine|deinem|deinen|deiner|deines|dich|dir)\b")
# Prüfsumme über Kategorie, Nr., Gruppe, Art, App-Art, Pflicht, Soll, kritisch und Fundstelle aller Punkte – berechnet
# am Stand vor der Umstellung (origin/main 0cf2181); die neutrale Fassung ändert nur „text“.
STRUKTUR = "218ebc225ae68ffb7e0c3bad25b47b1d1e58d58ff00dc7e3a204bb71df846892"


def lade():
    with open(PETZL, encoding="utf-8") as fh:
        return json.load(fh)


def test_neutral():
    daten = lade()
    punkte = [(k, p) for k, v in daten.items() for p in v["punkte"]]
    assert len(daten) == 13 and len(punkte) == 147, (len(daten), len(punkte))
    assert all(v["anzahl_punkte"] == len(v["punkte"]) for v in daten.values())
    zeilen = [(k, p["nr"], p["gruppe"], p["art"], p["art_app"], p["pflicht"], p["soll"], p["kritisch"], p["fundstelle"])
              for k, p in punkte]
    assert hashlib.sha256(json.dumps(zeilen, ensure_ascii=False).encode()).hexdigest() == STRUKTUR
    for k, p in punkte:
        assert not ANREDE.search(p["text"]), (k, p["nr"], p["text"])
        assert p.get("wortlaut"), (k, p["nr"])
        if p["art"] == "ja_nein":
            assert "?" in p["text"], (k, p["nr"], p["text"])
        assert len(p["text"]) <= 1000, (k, p["nr"])          # katalog.PUNKT_TEXT_MAX
    # Das Beispiel aus dem Befund – der Herstellerwortlaut bleibt daneben stehen.
    p = daten["Gurte"]["punkte"][1]
    assert p["text"] == "Seriennummer und CE-Kennzeichnung vorhanden und lesbar?", p
    assert p["wortlaut"] == "Vergewissern Sie sich, dass Seriennummer und CE-Kennzeichnung vorhanden und lesbar sind.", p
    # Sollwert „nein“ nur bei den fünf Vorgeschichte-Punkten der Abseilachten: Sie fragen nach dem Schaden.
    nein = [(k, p["nr"]) for k, p in punkte if p["soll"] == "nein"]
    assert nein == [("Abseilachten", n) for n in range(1, 6)], nein
    assert daten["Abseilachten"]["punkte"][1]["text"] == "Komponente hat einen schweren Schlag erlitten?"
    # Ausschlussgründe des Herstellers bleiben im Text (Inhalt nicht verfälscht).
    assert "das Produkt nicht mehr verwenden" in daten["Abseilgeräte"]["punkte"][6]["text"]
    assert "muss ausgesondert werden, wenn er eine Abnutzung von mehr als 1 mm aufweist" in \
        daten["Verbindungselemente"]["punkte"][5]["text"]
    # Berichtigte Tippfehler: Original weiter im Feld „wortlaut_original“, berichtigt in „wortlaut“.
    for k, p in punkte:
        if "wortlaut_original" in p:
            assert p["wortlaut_original"] != p["wortlaut"] and "„wortlaut“" in p["hinweis"], (k, p["nr"])
    print("F28 Petzl-Prüfpunkte neutral bestanden.")


def test_beispielbestand():
    """Das Skript übernimmt die neutrale Fassung als Prüfpunkttext (nicht den Herstellerwortlaut)."""
    spec = importlib.util.spec_from_file_location("material_beispielbestand_p5d",
                                                  os.path.join(WURZEL, "scripts", "material_beispielbestand.py"))
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    vorlagen, fehlt = modul.petzl_vorlagen()
    assert not fehlt and len(vorlagen) == 13, (fehlt, sorted(vorlagen))
    for name, v in vorlagen.items():
        punkte = modul.petzl_punkte(v)
        assert [p["text"] for p in punkte] == [p["text"] for p in v["punkte"]], name
        assert not any(ANREDE.search(p["text"]) for p in punkte), name
        assert [p["soll"] for p in punkte] == [p["soll"] for p in v["punkte"]], name
    print("F28 Beispielbestand übernimmt die neutrale Fassung bestanden.")


if __name__ == "__main__":
    test_neutral()
    test_beispielbestand()
    print(json.dumps({"ok": True}))
