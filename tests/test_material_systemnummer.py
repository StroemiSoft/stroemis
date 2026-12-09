"""Seriennummer durch die Systemnummer ersetzen; Seriennummern im Bestandsimport ab 3 Zeichen (Wunsch vom 08.11.2026):
python tests/test_material_systemnummer.py

„Durch Systemnummer ersetzen“ gibt einem Artikel statt der Herstellernummer die STR-Nummer, die er beim Anlegen ohne
Herstellernummer bekommen hätte (STR- mit der Zahl seiner Inventarnummer, serial_generated 1). Bis zur ersten Prüfung
direkt im Dialog „Bearbeiten“ (Materialwart, Journal mit alter und neuer Nummer), danach nur per Änderungsantrag – die
Nummer steht im Antrag und wird erst mit der Bestätigung die Seriennummer; Rückruf-Hinweise, „vormals …“ und Trigger wie
bei jeder Seriennummernänderung. Dazu die Grenze von 3 Zeichen im Bestandsimport und in der globalen Suche.
Echte Mails gehen nie hinaus (post ersetzt den Versand). Alle Namen, Nummern und Texte sind Platzhalter.
Direkt im Dialog, Trigger und Oberfläche stehen seit dem 09.12.2026 in tests/test_mat_bestand.py und
test_mat_bestand_browser.py, Antrag und Rückruf in tests/test_mat_antrag.py (Plan „Tests nach Funktion“); hier bleibt
der Bestandsimport."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import zeilen_dict as zeilen  # noqa: E402


# --- Import und globale Suche ab 3 Zeichen ----------------------------------------------------------------------------

def test_import_drei_zeichen():
    """Bestandsimport: „A1B“ (3 Zeichen) ist übernehmbar und wird angelegt, „17“ (2) bleibt „von Hand anlegen“ mit dem
    Satz „weniger als 3 Zeichen“. Globale Suche: „ABC“ geht (200, im Protokoll), „AB“ ist zu kurz."""
    from mat_welt import global_suchen, such_protokoll       # test_material_globalsuche ist seit dem 09.12.2026 fort
    from test_material_import import KOPF, aufbau as import_aufbau, codes, csv_bytes, nach_nr, ok, probelauf, uebernehmen
    with tempfile.TemporaryDirectory() as tmp:
        t = import_aufbau(tmp)
        daten = csv_bytes([KOPF, ["Testwerk", "HMS Beta", "A1B"], ["Testwerk", "HMS Beta", "17"]])
        z = nach_nr(ok(probelauf(t.w, t.lager, daten)))
        assert z[2]["status"] == "uebernehmbar" and z[2]["seriennummer"] == "A1B", z[2]
        assert codes(z[3]) == ["serie_von_hand"] and "weniger als 3 Zeichen" in z[3]["gruende"][0]["text"], z[3]
        z = nach_nr(ok(uebernehmen(t.w, t.lager, daten), 201))
        assert zeilen(t.app, "SELECT serial_generated FROM mat_item WHERE id = ? AND serial_no = 'A1B'",
                      (z[2]["artikel"]["id"],)) == [{"serial_generated": 0}]
        from app.material.services import globalsuche
        assert globalsuche.MIN_ZEICHEN == 3 and "Mindestens 3 und" in globalsuche.ZU_KURZ
        vorher = len(such_protokoll(t.app))
        r = global_suchen(t.w, "ABC")
        assert r.status_code == 200 and r.json["treffer"] == [], r.get_json()
        assert len(such_protokoll(t.app)) == vorher + 1
        r = global_suchen(t.w, "AB")
        assert r.status_code == 400 and r.json["error"] == globalsuche.ZU_KURZ, r.get_json()
    print("Import ab 3 Zeichen bestanden.")


if __name__ == "__main__":
    test_import_drei_zeichen()
