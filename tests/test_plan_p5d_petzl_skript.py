"""Maßnahmenplan Phase 5d, Nachtrag „Petzl-Skript“ (07.12.2026):
python tests/test_plan_p5d_petzl_skript.py  oder  pytest tests/test_plan_p5d_petzl_skript.py

scripts/dev-skripte/petzl_punkte_neutral.py bringt auf dev Prüfformulare, deren aktive Version noch die früheren
Petzl-Texte trägt („Vergewissern Sie sich, dass …“ – der Stand von scripts/beispielbestand_petzl_punkte.json bis
06.12.2026, heute im Feld „wortlaut“), über „Neue Version“ + „Aktivieren“ auf die neutrale Fassung. Danach kommt der
Katalog per Export/Import in die Produktion (Rückfrage 1 des Pakets „Formulare“, vom Nutzer mit „Ja“ beantwortet).

Geprüft: Sperre ohne dev (Rückgabewert 2, nichts geändert); der Probelauf ändert nichts; --ja legt je Formular genau eine
neue aktive Version mit den erwarteten Texten an – alles andere (Reihenfolge, Gruppen, Untergruppen, Art, Pflicht, Soll,
eigene Punkte, Titel, DEMO-Kennzeichen, Zuweisungen, Pool) bleibt, ebenso Formulare ohne Petzl-Bezug und eine laufende
Prüfung; die Gruppe entscheidet beim ABSORBICA; ein zweiter Lauf ändert nichts; der Weg Export (dev) → Import („prod“)
legt dort je Formular eine neue aktive Version an, ohne „DEMO“ und ohne doppelte Formulare.

Kategorien und Produkte sind Platzhalter, die Prüfpunkte kommen aus der Recherche-Kopie im Repository (keine erfundenen
Inhalte)."""
import contextlib
import copy
import importlib.util
import io
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import gliederung, make_app, neuer_artikel, starten, umgebung  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKRIPT = os.path.join(REPO, "scripts", "dev-skripte", "petzl_punkte_neutral.py")
PETZL = os.path.join(REPO, "scripts", "beispielbestand_petzl_punkte.json")
AKTEUR = "Skript Petzl-Prüfpunkte neutral"
# Die Petzl-Kategorien unter ihrem Namen – die Schlingen unter dem früheren Namen „Textilmaterial“ (PETZL_ALIAS).
NAMEN = {"Schlingen": "Textilmaterial"}
FORMULAR_TABELLEN = ("mat_formular", "mat_form", "mat_checklist_item", "mat_formular_zuweisung")


def lade(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def laufen(tmp, *schalter, adresse="http://localhost:8080", name="stroemis-dev"):
    """Das Skript wie von der Kommandozeile gegen die Datenbank in tmp – (Ausgabe, Rückgabewert). adresse: BASE_URL
    (None: nicht gesetzt), name: STROEMIS_NAME (None: nicht gesetzt)."""
    alt = {v: os.environ.get(v) for v in ("BASE_URL", "STROEMIS_NAME", "DATA_DIR")}
    for v, wert in (("BASE_URL", adresse), ("STROEMIS_NAME", name), ("DATA_DIR", tmp)):
        if wert is None:
            os.environ.pop(v, None)
        else:
            os.environ[v] = wert
    puffer, code = io.StringIO(), 0
    try:
        modul = lade("petzl_punkte_neutral_test", SKRIPT)
        with contextlib.redirect_stdout(puffer):
            modul.main(list(schalter))
    except SystemExit as exc:
        code = exc.code
    finally:
        for v, wert in alt.items():
            if wert is None:
                os.environ.pop(v, None)
            else:
                os.environ[v] = wert
    return puffer.getvalue(), code


def stand(app, mit_journal=True):
    """Alle Zeilen der Formulartabellen, die kopierten Punkte der Prüfungen und die Zahl der Journaleinträge."""
    with app.app_context():
        from app import db
        out = {t: [dict(r) for r in db.query(f"SELECT * FROM {t} ORDER BY id")] for t in FORMULAR_TABELLEN}
        out["mat_inspection_result"] = [dict(r) for r in db.query("SELECT * FROM mat_inspection_result ORDER BY id")]
        if mit_journal:
            out["journal"] = db.query("SELECT COUNT(*) AS n FROM mat_audit", one=True)["n"]
        return out


def punkte_ohne_id(app, fid):
    with app.app_context():
        from app.material.services import katalog
        return [{k: p[k] for k in ("group_name", "untergruppe", "position", "label", "editor", "mandatory",
                                   "expected_value")} for p in katalog.punkte(fid)]


def aktive(app):
    """{Titel ohne „DEMO“: aktive Version} je Formular des Pools."""
    with app.app_context():
        from app import db
        from app.material.services import importer
        return {importer.ohne_demo(r["title"]): dict(r) for r in db.query(
            "SELECT v.*, f.category_id, f.uid FROM mat_form v JOIN mat_formular f ON f.id = v.formular_id "
            "WHERE v.active = 1 ORDER BY v.id")}


def zuweisungen(app):
    """{Titel ohne „DEMO“: [(Kategorie, Produkt), …]} – über Namen, damit sich dev und „prod“ vergleichen lassen."""
    with app.app_context():
        from app import db
        from app.material.services import importer, katalog
        out = {}
        for z in db.query("SELECT z.*, k.name AS kat, p.model FROM mat_formular_zuweisung z "
                          "LEFT JOIN mat_category k ON k.id = z.category_id "
                          "LEFT JOIN mat_product p ON p.id = z.product_id ORDER BY z.id"):
            out.setdefault(importer.ohne_demo(katalog._anzeige_titel(z["formular_id"])), []).append((z["kat"], z["model"]))
        return out


def exportieren(app):
    with app.app_context():
        from app.material.services import katalog_export
        fh = io.BytesIO()
        katalog_export.zip_bauen(fh)
        return fh.getvalue()


def importieren(app, zip_daten, trocken=False):
    with app.app_context():
        from flask import g

        from app.material.services import importer
        g.mat_akteur = "Test"
        bericht = importer.datei_importieren(io.BytesIO(zip_daten), trocken=trocken, quelle="Test-Export")
        assert not bericht["fehler"], bericht["fehler"]
        return bericht


def dev_anlegen(tmp, vorlagen_alt):
    """„dev“: Platzhalter-Katalog mit den 13 Petzl-Kategorien (Schlingen unter „Textilmaterial“) und einer ohne Vorlage,
    darin die DEMO-Formulare des Beispielbestands mit den früheren Texten; dazu Abwandlungen wie nach Handarbeit auf dev.
    Liefert (app, Konten, Kennungen)."""
    app, k = umgebung(tmp)
    bb = lade("material_beispielbestand_p5d_skript", os.path.join(REPO, "scripts", "material_beispielbestand.py"))
    datei = {"format": "stroemis-material-katalog", "version": 1,
             "kategorien": [{"name": NAMEN.get(n, n), "materialart": "sonstiges", "intervall_monate": 12}
                            for n in vorlagen_alt] + [{"name": "Sonderbau (Test)", "materialart": "sonstiges",
                                                       "intervall_monate": 12}],
             "produkte": [{"kategorie": ["Karabiner"], "hersteller": "Testwerk", "modell": "HMS Beta",
                           "artikelnummer": "HB-7", "materialart": "metall_hardware"},
                          {"kategorie": ["Gurte"], "hersteller": "Testwerk", "modell": "Gurt Alpha",
                           "artikelnummer": "GA-100", "materialart": "sonstiges"}]}
    with app.app_context():
        from flask import g

        from app import db
        from app.material.services import importer, katalog
        g.mat_akteur = "Test"
        assert not importer.importieren(datei, quelle="Test")["fehler"]
        petzl, platzhalter = bb.formulare(vorlagen_alt)
        assert len(petzl) == 13 and platzhalter == ["Sonderbau (Test)"], (petzl, platzhalter)
        kid = {r["name"]: r["id"] for r in db.query("SELECT id, name FROM mat_category")}
        pid = {r["model"]: r["id"] for r in db.query("SELECT id, model FROM mat_product")}
        pool = {r["category_id"]: r["id"] for r in db.query("SELECT id, category_id FROM mat_formular")}
        version = {pf: katalog._aktive_version(pf)["id"] for pf in pool.values()}
        # Gurte: von Hand weitergeführt (Version 2) – Untergruppe an einem Petzl-Punkt, ein Petzl-Punkt abgewandelt (bleibt,
        # Hinweis wegen „Sie“), eigene Punkte (einer mit „Sie“ – Hinweis).
        gurte = pool[kid["Gurte"]]
        liste = [katalog.punkt_json(p) for p in katalog.punkte(version[gurte])]
        liste[1]["untergruppe"] = "Kennzeichnung (Test)"
        liste[4]["text"] += " Testergänzung."
        liste += [{"gruppe": "Eigene Gruppe (Test)", "text": "Testpunkt eigener Zusatz", "art": "yesno", "soll": "ja"},
                  {"gruppe": "Eigene Gruppe (Test)", "text": "Testpunkt: Prüfen Sie die Testmarke.", "art": "yesno",
                   "soll": "ja"}]
        v2 = katalog.formular_anlegen({"formular_id": gurte, "vorlage_id": version[gurte]})
        katalog.formular_speichern(v2, {"punkte": liste})
        katalog.formular_aktivieren(v2)
        # Seile: ein liegen gelassener Entwurf (Version 2) – die neue Version kommt aus der aktiven (Version 1).
        katalog.formular_anlegen({"formular_id": pool[kid["Seile"]], "vorlage_id": version[pool[kid["Seile"]]]})
        # Karabiner: auch einem Produkt zugewiesen; daneben ein eigenes Formular ohne Petzl-Bezug (mit „Sie“).
        karabiner = pool[kid["Karabiner"]]
        katalog.zuweisung_setzen(karabiner, {"kategorien": [kid["Karabiner"]], "produkte": [pid["HMS Beta"]]})
        _pf, eigen = katalog.pool_anlegen({"kategorie_id": kid["Karabiner"], "titel": "Karabiner eigene Prüfung (Test)",
                                           "punkte": [{"text": "Testpunkt: Achten Sie auf die Testmarke.",
                                                       "art": "yesno", "soll": "ja"}]})
        katalog.formular_aktivieren(eigen)
    # Eine laufende Prüfung nach dem Karabiner-Formular: Sie hat die Punkte beim Start kopiert und behält sie.
    gid, _ = gliederung(k["wart"])
    a = neuer_artikel(k["wart"], pid["HMS Beta"], gid)
    r = starten(k["pruefer"], a["id"])
    assert r.status_code == 201, r.get_json()
    assert any("Sie" in x["text"] for x in r.json["pruefung"]["punkte"]), r.json["pruefung"]["punkte"]
    return app, k, {"kid": kid, "pid": pid, "pool": pool, "gurte": gurte, "karabiner": karabiner, "eigen": eigen,
                    "pruefung": r.json["pruefung"]["id"]}


def erwartet(alt_punkte, v):
    """Die Punkte der neuen Version: wie alt_punkte, nur der Text früherer Petzl-Punkte der Vorlage v neu – unabhängig vom
    Skript ausgerechnet (bei mehrdeutigem früherem Text nach der Gruppe)."""
    bb = lade("material_beispielbestand_p5d_erwartet", os.path.join(REPO, "scripts", "material_beispielbestand.py"))
    neu = {}
    for p in v["punkte"]:
        neu.setdefault(p["wortlaut"], {})[bb.petzl_gruppe(p["gruppe"])] = p["text"]
    out = []
    for p in alt_punkte:
        p = dict(p)
        je_gruppe = neu.get(p["label"], {})
        if len(set(je_gruppe.values())) == 1:
            p["label"] = next(iter(je_gruppe.values()))
        elif p["group_name"] in je_gruppe:
            p["label"] = je_gruppe[p["group_name"]]
        out.append(p)
    return out


def test_neu_fassen():
    """Die Zuordnung je Punkt: genau ein früherer Text der Vorlage, beim ABSORBICA nach der Gruppe; ein Punkt in einer
    fremden Gruppe mit mehrdeutigem Text bleibt (Hinweis), ebenso einer mit Anrede ohne bekannten Text."""
    modul = lade("petzl_punkte_neutral_einzeln", SKRIPT)
    vorlagen, fehlt = modul.bb.petzl_vorlagen()
    assert not fehlt and len(vorlagen) == 13
    alt = modul.tabelle(vorlagen)
    v = vorlagen["Selbstsicherungen"]
    zwei = [p for p in v["punkte"] if p["wortlaut"] == v["punkte"][4]["wortlaut"]]
    assert len(zwei) == 2 and zwei[0]["text"] != zwei[1]["text"], zwei

    def zeile(gruppe, text):
        return {"group_name": gruppe, "untergruppe": "", "label": text, "editor": "yesno", "mandatory": 1,
                "expected_value": "ja"}
    punkte = [zeile(modul.bb.petzl_gruppe(p["gruppe"]), p["wortlaut"]) for p in zwei]
    punkte += [zeile("Fremde Gruppe (Test)", zwei[0]["wortlaut"]), zeile("Test", "Testpunkt: Prüfen Sie das."),
               zeile("Test", "Testpunkt ohne Anrede")]
    liste, n, hinweise = modul.neu_fassen(punkte, alt["Selbstsicherungen"])
    assert n == 2 and [x["text"] for x in liste] == [zwei[0]["text"], zwei[1]["text"]] + [p["label"] for p in punkte[2:]]
    assert len(hinweise) == 2 and "Punkt 3" in hinweise[0] and "Gruppe" in hinweise[0] and "Punkt 4" in hinweise[1], \
        hinweise
    # Die unberichtigte Fassung („wortlaut_original“) zählt auch; nur innerhalb der Vorlage.
    p = next(p for p in vorlagen["Karabiner"]["punkte"] if p.get("wortlaut_original"))
    liste, n, _ = modul.neu_fassen([zeile(modul.bb.petzl_gruppe(p["gruppe"]), p["wortlaut_original"])], alt["Karabiner"])
    assert n == 1 and liste[0]["text"] == p["text"]
    assert modul.neu_fassen([zeile("", p["wortlaut"])], alt["Gurte"])[1] == 0
    # Vorlage nach der Kategorie (auch dem früheren Namen), sonst nach dem Titelende.
    assert modul.vorlage_fuer(vorlagen, "Textilmaterial", "") == "Schlingen"
    assert modul.vorlage_fuer(vorlagen, "Umbenannt (Test)", "DEMO – Prüfformular nach Petzl-Prüfbericht für X – "
                              "Abseilachten (nächstliegende Petzl-Vorlage)") == "Abseilachten"
    assert modul.vorlage_fuer(vorlagen, "Umbenannt (Test)", "Eigene Prüfung – Gurte") is None
    print("Zuordnung je Punkt bestanden.")


def test_skript_und_weg_in_die_produktion():
    with open(PETZL, encoding="utf-8") as fh:
        vorlagen = json.load(fh)
    # Der Stand bis 06.12.2026: „text“ war der heutige „wortlaut“ (git log -p der Datei).
    vorlagen_alt = copy.deepcopy(vorlagen)
    for v in vorlagen_alt.values():
        for p in v["punkte"]:
            p["text"] = p["wortlaut"]
    with tempfile.TemporaryDirectory() as tmp_dev, tempfile.TemporaryDirectory() as tmp_prod:
        dev, k, ids = dev_anlegen(tmp_dev, vorlagen_alt)
        vorher = stand(dev)
        aktiv_vorher = aktive(dev)
        zuw_vorher = zuweisungen(dev)

        # 1. Sperren: ohne dev-Kennung, mit der Adresse der Produktion, mit unbekannter Angabe – Rückgabewert 2.
        for kw in ({"name": None}, {"name": "stroemis"}, {"adresse": "https://strömis.de"}, {"adresse": None}):
            for schalter in ((), ("--ja",)):
                aus, code = laufen(tmp_dev, *schalter, **kw)
                assert code == 2 and "nichts geändert" in aus, (kw, schalter, code, aus)
        aus, code = laufen(tmp_dev, "--jaa")
        assert code == 2 and "unbekannte Angabe" in aus and "Nichts geändert" in aus, aus
        assert stand(dev) == vorher

        # 2. Probelauf: nennt die 13 Petzl-Formulare, ändert nichts.
        aus, code = laufen(tmp_dev)
        assert code == 0, aus
        assert "Probelauf – nichts geändert." in aus and "Summe: 13 Formulare anzugleichen" in aus, aus
        assert stand(dev) == vorher
        assert "Karabiner eigene Prüfung" not in aus and "Platzhalter" not in aus, aus
        anzahl = {kat: len(v["punkte"]) for kat, v in vorlagen.items()}
        geaendert = {kat: sum(p["text"] != p["wortlaut"] for p in v["punkte"]) for kat, v in vorlagen.items()}
        assert f"{geaendert['Karabiner']} von {anzahl['Karabiner']} Punkten neu gefasst" in aus, aus
        assert f"{geaendert['Gurte'] - 1} von {anzahl['Gurte'] + 2} Punkten neu gefasst" in aus, aus
        assert "„Testpunkt: Prüfen Sie die Testmarke.“ hat eine Anrede" in aus, aus
        assert "Den Entwurf Version 2 lässt das Skript liegen" in aus and "Version 1 → Version 3" in aus, aus

        # 3. „prod“ vor dem Angleichen: Katalog aus dem dev-Export (alte Texte, ohne „DEMO“).
        prod = make_app(tmp_prod)
        importieren(prod, exportieren(dev))
        prod_vorher = aktive(prod)
        assert set(prod_vorher) == set(aktiv_vorher), (sorted(prod_vorher), sorted(aktiv_vorher))
        assert all(not f["demo"] and not f["title"].startswith("DEMO") for f in prod_vorher.values())
        zuw_prod = zuweisungen(prod)
        assert zuw_prod == zuw_vorher, (zuw_prod, zuw_vorher)

        # 4. --ja: je Petzl-Formular genau eine neue aktive Version mit den erwarteten Texten.
        aus, code = laufen(tmp_dev, "--ja")
        assert code == 0, aus
        assert "Summe: 13 Formulare angeglichen" in aus and "Probelauf" not in aus, aus
        nachher = stand(dev)
        neu_aktiv = aktive(dev)
        assert set(neu_aktiv) == set(aktiv_vorher)
        assert len(nachher["mat_formular"]) == len(vorher["mat_formular"])
        assert len(nachher["mat_form"]) == len(vorher["mat_form"]) + 13
        assert nachher["mat_formular_zuweisung"] == vorher["mat_formular_zuweisung"]
        assert zuweisungen(dev) == zuw_vorher
        assert nachher["mat_inspection_result"] == vorher["mat_inspection_result"]       # laufende Prüfung unverändert
        alte_versionen = {r["id"]: r for r in vorher["mat_form"]}
        for r in nachher["mat_form"]:                                                    # alte Versionen unverändert
            if r["id"] in alte_versionen:
                assert {x: r[x] for x in r if x not in ("active", "updated_at")} == \
                    {x: alte_versionen[r["id"]][x] for x in r if x not in ("active", "updated_at")}, r
        petzl_titel = set()
        for titel, alt in aktiv_vorher.items():
            jetzt = neu_aktiv[titel]
            kategorie = next(n for n, i in ids["kid"].items() if i == alt["category_id"])
            schluessel = {v: s for s, v in NAMEN.items()}.get(kategorie, kategorie)
            if schluessel not in vorlagen or titel == "Karabiner eigene Prüfung (Test)":
                assert jetzt["id"] == alt["id"], titel                                   # nicht berührt
                continue
            petzl_titel.add(titel)
            assert jetzt["id"] != alt["id"] and jetzt["formular_id"] == alt["formular_id"], titel
            letzte = max(r["version"] for r in vorher["mat_form"] if r["formular_id"] == alt["formular_id"])
            assert jetzt["version"] == letzte + 1, (titel, jetzt["version"], letzte)
            assert jetzt["title"] == alt["title"] and jetzt["demo"] == alt["demo"] == 1, titel
            soll = erwartet(punkte_ohne_id(dev, alt["id"]), vorlagen[schluessel])
            ist = punkte_ohne_id(dev, jetzt["id"])
            assert ist == soll, (titel, [(a["label"], b["label"]) for a, b in zip(ist, soll) if a != b])
            if titel.endswith("– Gurte"):
                assert [p["label"] for p in ist[-2:]] == ["Testpunkt eigener Zusatz", "Testpunkt: Prüfen Sie die Testmarke."]
                assert any(p["untergruppe"] == "Kennzeichnung (Test)" for p in ist)
                assert sum(p["label"].endswith("Testergänzung.") for p in ist) == 1
            else:
                assert [p["label"] for p in ist] == [p["text"] for p in vorlagen[schluessel]["punkte"]], titel
        assert len(petzl_titel) == 13, sorted(petzl_titel)
        with dev.app_context():
            from app import db
            je_aktion = {a: db.query("SELECT COUNT(*) AS n FROM mat_audit WHERE user_name = ? AND action = ?",
                                     (AKTEUR, a), one=True)["n"] for a in ("angelegt", "geaendert", "aktiviert",
                                                                            "deaktiviert")}
            assert je_aktion == {"angelegt": 13, "geaendert": 13, "aktiviert": 13, "deaktiviert": 13}, je_aktion
        # Die laufende Prüfung zeigt weiter die früheren Texte, eine neue Prüfung die neuen.
        r = k["pruefer"].get(f"/api/material/pruefungen/{ids['pruefung']}")
        assert r.status_code == 200 and any("Sie" in x["text"] for x in r.json["pruefung"]["punkte"]), r.get_json()

        # 5. Zweiter Lauf: nichts zu tun.
        aus, code = laufen(tmp_dev, "--ja")
        assert code == 0 and "Nichts zu tun" in aus, aus
        assert stand(dev) == nachher

        # 6. Export (dev) → Import („prod“): Probelauf nennt je Formular eine neue Version, dann echt.
        zip_neu = exportieren(dev)
        probe = importieren(prod, zip_neu, trocken=True)
        assert probe["formulare"]["neu"] == 13 and probe["formulare"]["unveraendert"] == len(prod_vorher) - 13, \
            probe["formulare"]
        assert sum("neue Version 2, aktiv" in z for z in probe["aenderungen"]) == 13, probe["aenderungen"]
        assert not probe["zuweisungen"]["neu"] and not probe["zuweisungen"]["geloest"], probe["zuweisungen"]
        assert aktive(prod) == prod_vorher                                               # Probelauf: nichts gespeichert
        importieren(prod, zip_neu)
        prod_nachher = aktive(prod)
        with prod.app_context():
            from app import db
            assert db.query("SELECT COUNT(*) AS n FROM mat_formular", one=True)["n"] == len(prod_vorher)
        assert zuweisungen(prod) == zuw_prod
        for titel, alt in prod_vorher.items():
            jetzt = prod_nachher[titel]
            assert jetzt["formular_id"] == alt["formular_id"] and jetzt["uid"] == alt["uid"], titel
            assert not jetzt["demo"] and jetzt["title"] == alt["title"] and not jetzt["title"].startswith("DEMO"), titel
            ist = [{x: p[x] for x in p if x != "position"} for p in punkte_ohne_id(prod, jetzt["id"])]
            dev_punkte = [{x: p[x] for x in p if x != "position"} for p in punkte_ohne_id(dev, neu_aktiv[titel]["id"])]
            assert ist == dev_punkte, titel
            assert (jetzt["version"] == 2) == (titel in petzl_titel), (titel, jetzt["version"])
        # Ein zweiter Import ändert nichts mehr.
        assert importieren(prod, zip_neu, trocken=True)["formulare"]["neu"] == 0
    print("Petzl-Skript: Sperre, Probelauf, --ja, zweiter Lauf und Export/Import bestanden.")


if __name__ == "__main__":
    test_neu_fassen()
    test_skript_und_weg_in_die_produktion()
    print(json.dumps({"ok": True}))
