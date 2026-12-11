"""Fehlerantworten nennen das Feld (UI/UX-Audit 11.12.2026, Abschnitt GV, S3: MK-05 mit AP-08, LS-04, L2-04, OK-04).
python tests/test_ux_gv_feld.py  oder  pytest tests/test_ux_gv_feld.py

Jede geprüfte Fehlerantwort behält „error“ (alte offene Reiter lesen nur das) und trägt zusätzlich „feld“ – den
Schlüssel des Felds in der Anfrage; die Oberfläche zeigt den Fehler dann an diesem Feld (S.fehlschlag, README
„Fehler am Feld“). Geprüft über die Schnittstelle: Katalog (Kategorie ohne Namen, Prüfintervall und Lebensdauer außerhalb bzw.
keine Zahl, Dokument ohne Titel), Bildformular der Ankerplätze (Objekthöhe „zwölf“, Breite bzw. Länge unlesbar oder
außerhalb), Einstellungen der Leitstelle („Bald fällig“ 999 – ohne doppelte
Anführungszeichen), Profil (leerer Name, falsches Passwort, zu kurzes neues Passwort), Kontoanfrage (E-Mail, Name,
Gliederung, Passwort). Fehler ohne Feldbezug tragen kein „feld“. Alle Namen und Werte sind Platzhalter."""
import io
import os
import sys
import tempfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (WURZEL, os.path.join(WURZEL, "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mat_welt import API, H, anmelden, kategorie_neu, make_app
from PIL import Image


def _fehler(r, code=400):
    assert r.status_code == code, (r.status_code, r.get_json())
    return r.get_json()


def _bild():
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), (20, 90, 160)).save(buf, "JPEG", quality=80)
    buf.seek(0)
    return buf


def test_material_feld():
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = anmelden(app, "admin@example.org", "geheim123")
        # Kategorie ohne Namen: „„Name“ fehlt.“ am Feld „name“ (MK-05).
        d = _fehler(adm.post(f"{API}/kategorien", json={"name": "  "}))
        assert d == {"error": "„Name“ fehlt.", "feld": "name"}, d
        kid = kategorie_neu(adm, "Platzhalter-Kategorie")
        d = _fehler(adm.put(f"{API}/kategorien/{kid}", json={"name": ""}))
        assert d["feld"] == "name", d
        # Dokument umbenennen ohne Titel (L2-04): Feld „title“.
        r = adm.post(f"{API}/kategorien/{kid}/dokumente", data={"kind": "datenblatt", "title": "Platzhalter-Dokument",
                                                                "url": "https://example.invalid/platzhalter.pdf"},
                     headers=H, content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        did = r.json["dokument_id"]
        d = _fehler(adm.put(f"{API}/dokumente/{did}", json={"title": ""}))
        assert d == {"error": "„Titel“ fehlt.", "feld": "title"}, d
        # Zahlen im Kategorie-Dialog (Nachbesserung GV-A03): Prüfintervall 500 bzw. Lebensdauer „viele“ am jeweiligen Feld.
        d = _fehler(adm.post(f"{API}/kategorien", json={"name": "Platzhalter-Kategorie Zahl", "default_interval_months": 500}))
        assert d == {"error": "„Prüfintervall (Monate)“ muss zwischen 1 und 120 liegen.", "feld": "default_interval_months"}, d
        d = _fehler(adm.put(f"{API}/kategorien/{kid}", json={"name": "Platzhalter-Kategorie", "default_lifetime_years": "viele"}))
        assert d["feld"] == "default_lifetime_years", d
        # Ein Fehler ohne Feldbezug trägt kein „feld“.
        d = _fehler(adm.get(f"{API}/kategorien/999999/dokumente"), 404)
        assert "feld" not in d, d


def test_bild_und_einstellungen_feld():
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = anmelden(app, "admin@example.org", "geheim123")
        # Bildformular: unlesbare Objekthöhe bzw. Höhe ü. NN am jeweiligen Feld (AP-08).
        aid = adm.post("/api/albums", json={"title": "Platzhalter-Album", "category": "seil"}).json["album"]["id"]
        r = adm.post(f"/api/albums/{aid}/photos", data={"files": [(_bild(), "1.jpg")]}, headers=H,
                     content_type="multipart/form-data")
        assert r.status_code == 201, r.get_json()
        pid = r.json["photos"][0]["id"]
        d = _fehler(adm.put(f"/api/photos/{pid}", json={"height_m": "zwölf"}, headers=H))
        assert d == {"error": "„zwölf“ ist keine gültige Zahl.", "feld": "height_m"}, d
        d = _fehler(adm.put(f"/api/photos/{pid}", json={"altitude": "hoch"}, headers=H))
        assert d["feld"] == "altitude", d
        # Koordinaten (Nachbesserung GV-A03): die Angabe, die nicht passt – Breite vor Länge.
        for koord, feld in (({"lat": "abc", "lon": "10"}, "lat"), ({"lat": "50", "lon": "abc"}, "lon"),
                            ({"lat": "95", "lon": "10"}, "lat"), ({"lat": "50", "lon": "200"}, "lon")):
            d = _fehler(adm.put(f"/api/photos/{pid}", json=koord, headers=H))
            assert d["feld"] == feld and d["error"], (koord, d)
        # Einstellungen: Wert außerhalb des Bereichs am Feld, der Titel mit „…“ ohne doppelte Anführungszeichen (LS-04).
        d = _fehler(adm.put("/api/admin/einstellungen", json={"werte": {"MATERIAL_BALD_FAELLIG_TAGE": "999"}}, headers=H))
        assert d["feld"] == "MATERIAL_BALD_FAELLIG_TAGE", d
        assert d["error"].startswith("„Bald fällig“ ab") and "„„" not in d["error"], d
        d = _fehler(adm.put("/api/admin/einstellungen", json={"werte": {"MATERIAL_BALD_FAELLIG_TAGE": "viele"}}, headers=H))
        assert d["feld"] == "MATERIAL_BALD_FAELLIG_TAGE" and d["error"].endswith("braucht eine Zahl."), d


def test_konto_feld():
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = anmelden(app, "admin@example.org", "geheim123")
        r = adm.post("/api/admin/users", json={"email": "platzhalter@example.org", "password": "passwort1",
                                               "name": "Platzhalter", "rechte": {}})
        assert r.status_code == 201, r.get_json()
        c = anmelden(app, "platzhalter@example.org", "passwort1")
        # Profil (OK-04): leerer Name, falsches aktuelles Passwort, zu kurzes neues.
        d = _fehler(c.put("/api/me", json={"name": " "}, headers=H))
        assert d == {"error": "Der Name darf nicht leer sein.", "feld": "name"}, d
        d = _fehler(c.put("/api/me/password", json={"current": "falsch", "password": "passwort2"}, headers=H))
        assert d["feld"] == "current", d
        d = _fehler(c.put("/api/me/password", json={"current": "passwort1", "password": "kurz"}, headers=H))
        assert d["feld"] == "password", d
        # Kontoanfrage: jedes Feld für sich.
        anon = app.test_client()
        gut = {"email": "anfrage@example.org", "name": "Platzhalter", "gliederung": "Platzhalter-Gliederung",
               "password": "passwort1", "reason": ""}
        for aenderung, feld in (({"email": "abc@x"}, "email"), ({"name": " "}, "name"),
                                ({"gliederung": " "}, "gliederung"), ({"password": "kurz"}, "password")):
            d = _fehler(anon.post("/api/auth/register", json=dict(gut, **aenderung), headers=H))
            assert d["feld"] == feld, (aenderung, d)


if __name__ == "__main__":
    test_material_feld()
    test_bild_und_einstellungen_feld()
    test_konto_feld()
    print("ok")
