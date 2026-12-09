"""Set-Protokolle im Prüfdurchgang (Schritt 27, Wunsch vom 25.10.2026):  python tests/test_material_setprotokolle.py  oder
pytest

Hier steht nur noch der ASCII-Ersatzname der Downloads (Funktion „export_bericht“). Die Set-Protokolle selbst (Inhalt je
PDF, Nummern, Zwischenzeilen, Verzeichnis, Journal, Schritt 27, Prüfseite, Nummernschutz) stehen seit dem 09.12.2026 in
test_mat_nachweis.py; Set als Durchgang, Abbruch, Fehler beim Rendern, Rechte (F4 a), Ordnerseite, ZIP (F5 a),
zweistufiger und gleichzeitiger Abschluss und die Oberfläche in test_mat_durchgang.py bzw. test_mat_durchgang_browser.py.

Alle Namen, Nummern und Ergebnisse hier sind Platzhalter."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_dateiname_ascii():
    """Der ASCII-Ersatzname eines Downloads schreibt „ue“ statt das „ü“ zu verlieren; filename* trägt den echten Namen."""
    from app.material.services import export
    kopf = export.anhang_kopf("Protokolle_Jahresprüfung 2026_S-2026-000001.zip")
    assert kopf == ('attachment; filename="Protokolle_Jahrespruefung 2026_S-2026-000001.zip"; '
                    "filename*=UTF-8''Protokolle_Jahrespr%C3%BCfung%202026_S-2026-000001.zip"), kopf
    assert 'filename="Grosse_Oefen_Uebung.csv"' in export.anhang_kopf("Große_Öfen_Übung.csv")
    print("Dateiname bestanden.")


if __name__ == "__main__":
    test_dateiname_ascii()
    print("Alle Tests der Set-Protokolle bestanden.")
