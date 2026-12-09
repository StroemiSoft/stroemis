"""Artikellänge (Schritt 20, Wunsch und Entscheidungen des Nutzers vom 22.10.2026):
  python tests/test_material_laenge.py  oder  pytest tests/test_material_laenge.py

Häkchen „Artikel haben eine Länge“ an der Kategorie mit Vererbung, Katalogdatei (Format 2) mit „artikel_laenge“,
CSV-Spalte, Bestandsimport-Spalte, Trennung. Der Artikel mit Länge steht seit dem 09.12.2026 in tests/test_mat_bestand.py;
Migration 19 → 20, Prüfpunkt „Länge“ in Formular, Prüfung, Berichtigung und Protokoll in tests/test_mat_formular.py.
Alle Namen, Hersteller, Längen und Prüfpunkte sind Platzhalter."""
import csv
import io
import json
import os
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_material import (_heute, gliederung, katalog_grund, make_app, neuer_artikel, pruef_formulare,  # noqa: E402
                           umgebung)
from test_material_import import csv_bytes, nach_nr, ok, probelauf, uebernehmen  # noqa: E402
from test_material_katalog import exportieren, importieren  # noqa: E402
from test_material_trennung import zeilen  # noqa: E402
from test_material_ueberblick import ordner_neu  # noqa: E402

ART = "/api/material/artikel"


def kategorie_neu(c, **d):
    r = c.post("/api/material/kategorien", json=d)
    assert r.status_code == 201, r.get_json()
    return r.json["kategorie"]


def formular_neu(c, ziel, titel, punkte, aktivieren=True):
    """Wie test_material.formular_neu (seit dem Formular-Pool: Formular im Pool, aktiviert und zugewiesen)."""
    from test_material import formular_neu as neu
    return neu(c, ziel, titel, punkte, aktivieren)


def aufbau(tmp):
    """Umgebung mit Katalog (katalog_grund: Gurte textil, Karabiner Metall) plus Kategorie „Seile“ (Häkchen „Artikel
    haben eine Länge“) mit Unterkategorie „Statikseile“ (ohne eigenes Häkchen) und dem Produkt „Seil Gamma“ darin;
    generisches Formular der Seile mit einem Längenpunkt und einem Ja/Nein-Punkt; Gliederung mit Lager."""
    app, k = umgebung(tmp)
    ids = katalog_grund(k["adm"])
    kp = k["katalog"]
    seile = kategorie_neu(kp, name="Seile", parent_id=ids["psa"], default_material_kind="textil",
                          default_interval_months=12, items_have_length=True)["id"]
    statik = kategorie_neu(kp, name="Statikseile", parent_id=seile)["id"]
    r = kp.post("/api/material/produkte", json={"category_id": statik, "manufacturer": "Testwerk", "model": "Seil Gamma",
                                                "article_no": "SG-1", "material_kind": "textil", "lifetime_years": 10})
    assert r.status_code == 201, r.get_json()
    seil = r.json["produkt"]["id"]
    form = formular_neu(kp, {"kategorie_id": seile}, "Seilprüfung Platzhalter", [
        {"gruppe": "Maße", "text": "Testpunkt Seillänge", "art": "laenge"},
        {"gruppe": "Mantel", "text": "Testpunkt Mantel", "art": "yesno", "soll": "nein"}])
    f = pruef_formulare(kp, ids)
    gid, system = gliederung(k["adm"])
    lager = ordner_neu(k["wart"], gid, "Lager Platzhalter")
    h = _heute()
    return SimpleNamespace(app=app, k=k, ids=ids, kp=kp, seile=seile, statik=statik, seil=seil, form=form, formulare=f,
                           gid=gid, system=system, lager=lager, w=k["wart"], p=k["pruefer"], adm=k["adm"],
                           herst=f"{h.year - 1}-03")


def csv_lesen(daten):
    text = daten.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    return rows[0], [dict(zip(rows[0], r)) for r in rows[1:]]


# --- 1. Migration 19 → 20 ----------------------------------------------------------------------------------------------

# --- 2. Kategorie-Häkchen mit Vererbung --------------------------------------------------------------------------------

def test_haekchen_vererbt():
    """Das Häkchen steht an der Kategorie und wirkt auf Unterkategorien (laenge_wirksam); die Produkte darin tragen
    laenge_moeglich; nur die Katalogpflege setzt es; es steht im Journal; weg ist weg – auch für die Unterkategorie."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        kats = {k["id"]: k for k in t.kp.get("/api/material/kategorien").json["kategorien"]}
        assert kats[t.seile]["items_have_length"] is True and kats[t.seile]["laenge_wirksam"] is True
        assert kats[t.statik]["items_have_length"] is False and kats[t.statik]["laenge_wirksam"] is True
        assert kats[t.ids["gurte"]]["items_have_length"] is False and kats[t.ids["gurte"]]["laenge_wirksam"] is False
        assert t.kp.get(f"/api/material/produkte/{t.seil}").json["produkt"]["laenge_moeglich"] is True
        assert t.kp.get(f"/api/material/produkte/{t.ids['gurt']}").json["produkt"]["laenge_moeglich"] is False
        with t.app.app_context():
            from app.material.services import katalog
            assert katalog.laenge_wirksam(t.statik) and not katalog.laenge_wirksam(t.ids["karabiner"])
        # Nur die Katalogpflege; der Materialwart nicht.
        assert t.w.put(f"/api/material/kategorien/{t.seile}", json={"items_have_length": False}).status_code == 403
        # Journal und Wahrheitswerte („ja“, 1, true).
        j = zeilen(t.app, "SELECT after_json FROM mat_audit WHERE entity = 'category' AND entity_id = ? AND action = 'angelegt'",
                   (t.seile,))
        assert json.loads(j[0]["after_json"])["items_have_length"] == 1
        assert t.kp.put(f"/api/material/kategorien/{t.statik}", json={"items_have_length": "ja"}).json["kategorie"]["items_have_length"] is True
        assert t.kp.put(f"/api/material/kategorien/{t.statik}", json={"items_have_length": "vielleicht"}).status_code == 400
        assert t.kp.put(f"/api/material/kategorien/{t.statik}", json={"items_have_length": 0}).json["kategorie"]["items_have_length"] is False
        j = zeilen(t.app, "SELECT before_json, after_json FROM mat_audit WHERE entity = 'category' AND entity_id = ? "
                          "AND action = 'geaendert' ORDER BY id", (t.statik,))
        assert [json.loads(x["after_json"])["items_have_length"] for x in j] == [1, 0]
        # Häkchen an der Oberkategorie weg: die Unterkategorie verliert es mit.
        r = t.kp.put(f"/api/material/kategorien/{t.seile}", json={"items_have_length": False})
        assert r.status_code == 200 and r.json["kategorie"]["laenge_wirksam"] is False
        kats = {k["id"]: k for k in t.kp.get("/api/material/kategorien").json["kategorien"]}
        assert kats[t.statik]["laenge_wirksam"] is False
        assert t.kp.get(f"/api/material/produkte/{t.seil}").json["produkt"]["laenge_moeglich"] is False
    print("Häkchen mit Vererbung bestanden.")


# --- 3. Katalogdatei (Format 2) ----------------------------------------------------------------------------------------

def _katalog_json(roh):
    import zipfile
    with zipfile.ZipFile(io.BytesIO(roh)) as z:
        return json.loads(z.read("katalog.json"))


def _kat(daten, *pfad):
    liste = daten["kategorien"]
    k = None
    for name in pfad:
        k = next(x for x in liste if x["name"] == name)
        liste = k.get("unterkategorien", [])
    return k


def test_katalogformat():
    """Der Export schreibt „artikel_laenge“ an jede Kategorie; der Import liest es: true setzt, false nimmt weg, ein
    fehlender Schlüssel lässt es, wie es war (neu: false). Auch in einer reinen JSON-Datei."""
    with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
        t = aufbau(tmp_a)
        daten = _katalog_json(exportieren(t.kp))
        assert daten["version"] == 3                    # Format 3 seit dem Formular-Pool (Schritt 38)
        assert _kat(daten, "PSA gegen Absturz", "Seile")["artikel_laenge"] is True
        assert _kat(daten, "PSA gegen Absturz", "Seile", "Statikseile")["artikel_laenge"] is False
        assert _kat(daten, "PSA gegen Absturz", "Gurte")["artikel_laenge"] is False
        # Instanz B: der Export von A kommt an – mit dem Häkchen.
        app_b = make_app(tmp_b)
        from test_material import anmelden
        b = anmelden(app_b, "admin@example.org", "geheim123")
        roh = exportieren(t.kp)
        ber = importieren(b, roh, False)
        assert ber["gespeichert"] and not ber["fehler"], ber
        kats = {k["name"]: k for k in b.get("/api/material/kategorien").json["kategorien"]}
        assert kats["Seile"]["items_have_length"] is True and kats["Statikseile"]["laenge_wirksam"] is True
        assert kats["Gurte"]["items_have_length"] is False
        # Fehlender Schlüssel: unverändert (Seile behält es), neue Kategorie ohne Schlüssel: false.
        j = {"format": "stroemis-material-katalog", "version": 2, "kategorien": [
            {"name": "PSA gegen Absturz", "unterkategorien": [{"name": "Seile", "norm": "Platzhalter-Norm"},
                                                              {"name": "Bandschlingen Platzhalter"}]}],
             "produkte": [], "formulare": []}
        ber = importieren(b, json.dumps(j).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"], ber
        kats = {k["name"]: k for k in b.get("/api/material/kategorien").json["kategorien"]}
        assert kats["Seile"]["items_have_length"] is True and kats["Seile"]["norm"] == "Platzhalter-Norm"
        assert kats["Bandschlingen Platzhalter"]["items_have_length"] is False
        # false nimmt es weg, true setzt es (auch an der Unterkategorie).
        j["kategorien"][0]["unterkategorien"] = [{"name": "Seile", "artikel_laenge": False,
                                                 "unterkategorien": [{"name": "Statikseile", "artikel_laenge": True}]}]
        ber = importieren(b, json.dumps(j).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"] and ber["kategorien"]["geaendert"] == 2, ber
        kats = {k["name"]: k for k in b.get("/api/material/kategorien").json["kategorien"]}
        assert kats["Seile"]["items_have_length"] is False and kats["Statikseile"]["items_have_length"] is True
        assert kats["Seile"]["laenge_wirksam"] is False and kats["Statikseile"]["laenge_wirksam"] is True
        # null wie ein fehlender Schlüssel (Prüfung der Länge, V8): Statikseile behält das Häkchen.
        j["kategorien"][0]["unterkategorien"] = [{"name": "Seile", "unterkategorien": [
            {"name": "Statikseile", "artikel_laenge": None}]}]
        ber = importieren(b, json.dumps(j).encode(), False, "katalog.json")
        assert ber["gespeichert"] and not ber["fehler"], ber
        kats = {k["name"]: k for k in b.get("/api/material/kategorien").json["kategorien"]}
        assert kats["Statikseile"]["items_have_length"] is True
        # Ein Wert, der kein Wahrheitswert ist: Fehlerzeile, nichts gespeichert.
        j["kategorien"][0]["unterkategorien"] = [{"name": "Seile", "artikel_laenge": "lang"}]
        ber = importieren(b, json.dumps(j).encode(), False, "katalog.json")
        assert not ber["gespeichert"] and any("Artikel haben eine Länge" in f for f in ber["fehler"]), ber
    print("Katalogformat bestanden.")


# --- 5. CSV-Export und Bestandsimport ----------------------------------------------------------------------------------

def test_csv_und_import():
    """CSV: Spalte „Länge (m)“ hinter „Lebensende“ mit „57,5“ (leer ohne Länge). Bestandsimport: Spalte „Länge“ wird
    erkannt (Feld laenge), „60,5“ und „12.0“ kommen an, bei einer Kategorie ohne Länge nur als Hinweis und in der
    Bemerkung, Unlesbares ebenso; die Nacharbeits-CSV führt die Spalte."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        from app.material.services import export
        a = neuer_artikel(t.w, t.seil, t.lager, manufactured_on=t.herst, serial_no="SL-1", length_m="57,5")
        hms = neuer_artikel(t.w, t.ids["hms"], t.lager, serial_no="HB-1")
        r = t.w.get(f"/materialablage/export/{t.lager}.csv")
        assert r.status_code == 200
        kopf, rows = csv_lesen(r.data)
        assert kopf == list(export.ARTIKEL_SPALTEN) and kopf[kopf.index("Lebensende") + 1] == "Länge (m)", kopf
        assert kopf[kopf.index("Länge (m)") + 1] == "Bemerkung"
        z = {x["Inventarnummer"]: x for x in rows}
        assert z[a["inventory_no"]]["Länge (m)"] == "57,5" and z[hms["inventory_no"]]["Länge (m)"] == "", z
        # Bestandsimport.
        kopfzeile = ["Hersteller", "Modell", "Artikelnummer", "Seriennummer", "Herstelldatum", "Länge"]
        daten = csv_bytes([kopfzeile,
                           ["Testwerk", "Seil Gamma", "SG-1", "IM-1", "03/2024", "60,5"],
                           ["Testwerk", "Seil Gamma", "SG-1", "IM-2", "03/2024", "12.0"],
                           ["Testwerk", "Seil Gamma", "SG-1", "IM-3", "03/2024", "lang"],
                           ["Testwerk", "HMS Beta", "HB-7", "IM-4", "", "3"],
                           ["Testwerk", "Seil Gamma", "SG-1", "IM-5", "03/2024", ""]])
        b = ok(probelauf(t.w, t.lager, daten, "laengen.csv"))
        assert [s["zuordnung"] for s in b["spalten"]][-1] == "laenge", b["spalten"]
        assert any(f["feld"] == "laenge" and f["text"] == "Länge (m)" for f in b["felder"])
        z = nach_nr(b)
        assert all(z[n]["status"] == "uebernehmbar" for n in (2, 3, 4, 5, 6)), {n: z[n]["status"] for n in z}
        assert any("unlesbar" in h for h in z[4]["hinweise"]), z[4]
        assert any("keine Länge vorgesehen" in h for h in z[5]["hinweise"]), z[5]
        assert not z[2]["hinweise"] or not any("Länge" in h for h in z[2]["hinweise"]), z[2]
        b = ok(uebernehmen(t.w, t.lager, daten, "laengen.csv"), 201)
        assert b["import"]["angelegt"] == 5 and b["zahlen"]["angelegt"] == 5, b["zahlen"]
        nach_serie = {r["serial_no"]: r for r in zeilen(t.app, "SELECT serial_no, length_m, notes FROM mat_item")}
        assert nach_serie["IM-1"]["length_m"] == 60.5 and nach_serie["IM-2"]["length_m"] == 12.0
        assert nach_serie["IM-3"]["length_m"] is None and "Länge laut Liste: lang" in nach_serie["IM-3"]["notes"]
        assert nach_serie["IM-4"]["length_m"] is None and "Länge laut Liste: 3" in nach_serie["IM-4"]["notes"]
        assert nach_serie["IM-5"]["length_m"] is None and "Länge" not in nach_serie["IM-5"]["notes"]
        # „Länge: …“ landet nicht mehr als Bemerkungstitel; „Seillänge (m)“ wird ebenso erkannt.
        from app.material.services import bestandsimport
        assert bestandsimport.erkennen("Seillänge (m)")[0] == "laenge" and bestandsimport.erkennen("Länge")[0] == "laenge"
        assert bestandsimport.erkennen("Farbe")[0] == "bemerkung"
        assert ("Länge (m)", "laenge") in bestandsimport.NACHARBEIT_SPALTEN
    print("CSV und Bestandsimport bestanden.")


# --- 6. Prüfung mit Längenpunkt ----------------------------------------------------------------------------------------

# --- 6b. Nachbesserungen nach der Prüfung vom 22.10.2026 -----------------------------------------------------------------

def test_import_einheiten():
    """B5/V6: „Länge (cm)“ und andere Einheiten werden nicht als Meter gelesen (Hinweis, Bemerkung), „1.200“ ist
    mehrdeutig (Hinweis), „50 m“ und „50m“ sind Meter."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        from app.material.services import bestandsimport
        assert bestandsimport.erkennen("Länge (cm)")[0] == "laenge"
        assert [bestandsimport.laenge_einheit(x) for x in ("Länge (cm)", "Länge [mm]", "Länge in ft", "Länge (Fuß)",
                                                             "Länge in m", "Länge (m)", "Seillänge")] == \
            ["cm", "mm", "ft", "Fuß", None, None, None]
        daten = csv_bytes([["Hersteller", "Modell", "Artikelnummer", "Seriennummer", "Herstelldatum", "Länge (cm)"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-1", "03/2024", "3000"]])
        z = nach_nr(ok(probelauf(t.w, t.lager, daten, "cm.csv")))
        assert any("in cm – bitte in Metern" in h for h in z[2]["hinweise"]), z[2]
        daten = csv_bytes([["Hersteller", "Modell", "Artikelnummer", "Seriennummer", "Herstelldatum", "Länge"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-2", "03/2024", "1.200"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-3", "03/2024", "50 m"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-4", "03/2024", "50,5m"],
                           ["Testwerk", "Seil Gamma", "SG-1", "EH-5", "03/2024", "12 ft"]])
        z = nach_nr(ok(probelauf(t.w, t.lager, daten, "m.csv")))
        assert any("mehrdeutig" in h for h in z[2]["hinweise"]), z[2]
        assert not any("Länge" in h for h in z[3]["hinweise"] + z[4]["hinweise"]), (z[3], z[4])
        assert any("in ft" in h for h in z[5]["hinweise"]), z[5]
        b = ok(uebernehmen(t.w, t.lager, daten, "m.csv"), 201)
        assert b["import"]["angelegt"] == 4, b
        nach_serie = {r["serial_no"]: r for r in zeilen(t.app, "SELECT serial_no, length_m, notes FROM mat_item")}
        assert nach_serie["EH-2"]["length_m"] is None and "Länge laut Liste: 1.200" in nach_serie["EH-2"]["notes"]
        assert nach_serie["EH-3"]["length_m"] == 50.0 and nach_serie["EH-4"]["length_m"] == 50.5
        assert nach_serie["EH-5"]["length_m"] is None and "Länge laut Liste: 12 ft" in nach_serie["EH-5"]["notes"]
    print("Einheiten im Bestandsimport bestanden.")


# --- 7. Trennung -------------------------------------------------------------------------------------------------------

def test_trennung():
    """Fremde Artikel antworten wie unbekannte (404), auch beim Setzen einer Länge; die Länge eines fremden Artikels
    steht in keiner Antwort."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        fremd_gid, _ = gliederung(t.adm, "OG Nachbarstadt", standard=False)
        fremd = neuer_artikel(t.adm, t.seil, fremd_gid, manufactured_on=t.herst, serial_no="FR-1", length_m="40")
        unbekannt = t.w.put(f"{ART}/999999", json={"length_m": "41"})
        r = t.w.put(f"{ART}/{fremd['id']}", json={"length_m": "41"})
        assert r.status_code == unbekannt.status_code == 404 and r.get_json() == unbekannt.get_json(), r.get_json()
        assert t.w.get(f"{ART}/{fremd['id']}").status_code == 404
        assert zeilen(t.app, "SELECT length_m FROM mat_item WHERE id = ?", (fremd["id"],))[0]["length_m"] == 40.0
        assert "40,0" not in t.w.get(f"/materialablage/export/{t.lager}.csv").get_data(as_text=True)
    print("Trennung bestanden.")


if __name__ == "__main__":
    test_haekchen_vererbt()
    test_katalogformat()
    test_csv_und_import()
    test_import_einheiten()
    test_trennung()
    print("Alle Tests zur Artikellänge bestanden.")
