"""Set-Protokolle im Prüfdurchgang (Schritt 27, Wunsch vom 25.10.2026):  python tests/test_material_setprotokolle.py  oder
pytest

Eine Gliederung G mit Fahrzeug › Set A (darin „Tasche“ und das innere Set B), Set C, Lager › Set D (nur Ausgenommenes)
und Set E (leer); dazu ein gesperrter Artikel mit Herkunft A und einer, der während des Durchgangs in eine andere
Gliederung wandert (mat_welt.sets_abgeschlossen). Durchgang über G regulär abschließen → 1 S + 3 T (A, B, C; F1 b: A
enthält auch B; F2 b: D ohne Geprüftes, E leer, kein T). Inhalt je PDF, Nummern, Prüfer, Haupt-PDF mit Zwischenzeilen und
Verzeichnis (SHA-256 = file_sha256), Journal. Schritt 27 (Tabelle, Trigger, wiederholbar, frisch = migriert), Ordner
löschen 409, Prüfseite, Nummernschutz, Dateinamen.

Set als Durchgang, Abbruch, Fehler beim Rendern, Rechte (F4 a), Ordnerseite, ZIP (F5 a), zweistufiger und gleichzeitiger
Abschluss und die Oberfläche stehen seit Dezember 2026 in test_mat_durchgang.py bzw. test_mat_durchgang_browser.py.

Alle Namen, Nummern und Ergebnisse hier sind Platzhalter."""
import hashlib
import io
import json
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import (H, gliederung, katalog_grund, make_app, neuer_artikel, pruef_formulare,  # noqa: E402
                           umgebung)
from test_material_antrag import _pdf_text  # noqa: E402
from test_material_set_rueckbau import _schema, _unterschied, abgewiesen, roh  # noqa: E402
from test_material_trennung import bis_schritt, endversion, zeilen  # noqa: E402
from test_material_ueberblick import ohne_post, ordner_neu  # noqa: E402

API = "/api/material"

# Aufbau und Bausteine stehen seit Dezember 2026 in tests/mat_welt.py (sets_abgeschlossen); _haupt und durchgang unter den
# alten Namen, weil test_material_lebenslauf_summe, _nach_merge und _vor_merge sie von hier holen.
from mat_welt import pruefung_festschreiben as pruefen  # noqa: E402
from mat_welt import sets_abgeschlossen as _haupt  # noqa: E402


def durchgang(t, fid, titel="Platzhalter-Durchgang"):
    from mat_welt import durchgang as eroeffnen
    return eroeffnen(t.w, fid, titel)


def _set_zeilen(t, rid):
    return {z["folder_id"]: z for z in zeilen(t.app, "SELECT * FROM mat_round_setprotokoll WHERE round_id = ? ORDER BY id",
                                               (rid,))}


def _datei(t, rel):
    with open(os.path.join(t.app.config["DATA_DIR"], rel), "rb") as fh:
        return fh.read()


def test_abschluss():
    """1 S + 3 T, Inhalt je PDF nach F1 b, Nummern T-<jahr>-<nr>, Prüfer je Set, Haupt-PDF mit Zwischenzeilen und
    Verzeichnis, Journal, Antwort der Schnittstelle."""
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = _haupt(tmp)
        s = _set_zeilen(t, t.rid)
        assert set(s) == {t.a, t.b, t.c}, s
        assert (s[t.a]["artikel"], s[t.b]["artikel"], s[t.c]["artikel"]) == (4, 1, 1)
        jahr = s[t.a]["protocol_id"].split("-")[1]
        assert [z["protocol_id"] for z in sorted(s.values(), key=lambda z: z["id"])] == \
            [f"T-{jahr}-{n:06d}" for n in (1, 2, 3)]
        runde = zeilen(t.app, "SELECT * FROM mat_round WHERE id = ?", (t.rid,))[0]
        for z in s.values():
            daten = _datei(t, z["pdf_path"])
            assert hashlib.sha256(daten).hexdigest() == z["file_sha256"]
        text_a = _pdf_text(_datei(t, s[t.a]["pdf_path"]))
        for x in (t.a1, t.a2, t.b1, t.a4):
            assert x["inventory_no"] in text_a, x["inventory_no"]
        for x in (t.c1, t.l1, t.d1, t.a3):
            assert x["inventory_no"] not in text_a, x["inventory_no"]
        flach = " ".join(text_a.split())
        assert f"Teil von Sammelprotokoll {runde['protocol_id']}" in flach and "Prüfer in diesem Set" in flach, flach[:600]
        assert "Artikel im Set" in flach and "Set Rucksack A" in flach
        # Innere Sets haben in A eine Zwischenzeile mit ihrem Protokoll.
        assert f"Beutel B · 1 Artikel · Set-Protokoll {s[t.b]['protocol_id']}" in flach, flach
        text_b = " ".join(_pdf_text(_datei(t, s[t.b]["pdf_path"])).split())
        assert t.b1["inventory_no"] in text_b and t.a1["inventory_no"] not in text_b
        # Haupt-PDF: alle Artikel, Zwischenzeilen, Verzeichnis der Set-Protokolle mit SHA-256.
        haupt = " ".join(_pdf_text(_datei(t, runde["pdf_path"])).split())
        for x in (t.a1, t.a2, t.b1, t.c1, t.l1, t.d1, t.a3, t.a4):
            assert x["inventory_no"] in haupt, x["inventory_no"]
        assert "Set-Protokolle dieses Durchgangs" in haupt
        for z in s.values():
            assert z["protocol_id"] in haupt and z["file_sha256"][:20] in haupt.replace(" ", ""), z["protocol_id"]
        assert "Kiste D · 1 Artikel · kein Set-Protokoll (nichts geprüft)" in haupt, haupt
        # Zusammenhängend: die Zeilen des Sets A (mit Tasche und B) stehen hintereinander.
        pos = sorted((haupt.index(x["inventory_no"]), x["inventory_no"]) for x in (t.a1, t.a2, t.b1, t.a4, t.c1, t.l1))
        block = [nr for _, nr in pos]
        a_nrn = {x["inventory_no"] for x in (t.a1, t.a2, t.b1, t.a4)}
        innen = [i for i, nr in enumerate(block) if nr in a_nrn]
        assert innen == list(range(innen[0], innen[0] + 4)), block
        # Journal und Schnittstelle.
        j = zeilen(t.app, "SELECT after_json FROM mat_audit WHERE entity = 'round' AND entity_id = ? "
                          "AND action = 'festgeschrieben'", (t.rid,))
        nachher = json.loads(j[0]["after_json"])
        assert {x["protocol_id"] for x in nachher["set_protokolle"]} == {z["protocol_id"] for z in s.values()}
        assert len(t.antwort["set_protokolle"]) == 3
        d = t.w.get(f"{API}/durchgaenge/{t.rid}").json["durchgang"]
        x = next(x for x in d["set_protokolle"] if x["folder_id"] == t.a)
        assert x["artikel"] == 4 and x["ordner_sichtbar"] is True and x["protokoll"]["id"] == s[t.a]["protocol_id"]
        assert x["protokoll"]["url"] == f"/materialablage/durchgang/{t.rid}/set/{s[t.a]['id']}.pdf"
        assert t.w.get(x["protokoll"]["url"]).status_code == 200
    print("Abschluss mit Set-Protokollen bestanden.")


def test_schritt_27():
    """Frisch: Tabelle, Index, Trigger. 26 → 27: die Tabelle kommt dazu, sonst nichts; zweiter Lauf ändert nichts; frisch
    = migriert. Trigger: Einfügen nur beim Festschreiben eines regulär abgeschlossenen Durchgangs, nie ändern, löschen
    oder ersetzen."""
    from app.material import models
    with tempfile.TemporaryDirectory() as frisch:
        make_app(frisch)
        schema_frisch = _schema(os.path.join(frisch, "stroemis.db"))
    assert ("table", "mat_round_setprotokoll") in schema_frisch
    for name in ("mat_setprotokoll_neu", "mat_setprotokoll_aendern", "mat_setprotokoll_loeschen"):
        assert ("trigger", name) in schema_frisch, name
    with tempfile.TemporaryDirectory() as tmp:
        bis_schritt(26)(make_app, tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        assert conn.execute("SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'").fetchone()[0] == "26"
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'mat_round_setprotokoll'").fetchone()
        conn.close()
        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        schema = _schema(pfad)
        assert schema == schema_frisch, _unterschied(schema, schema_frisch)
        conn = sqlite3.connect(pfad)
        conn.execute("BEGIN")
        n = conn.total_changes
        models._schritt_27(conn)
        assert conn.total_changes == n
        conn.rollback()
        conn.close()
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = _haupt(tmp)
        offen = durchgang(t, t.c, "Platzhalter offen")
        z = _set_zeilen(t, t.rid)[t.a]
        conn = roh(t.app)
        try:
            text = "Set-Protokoll entsteht nur"
            einfuegen = ("INSERT INTO mat_round_setprotokoll (round_id, folder_id, ordner, artikel, protocol_id, locked_at, "
                         "pdf_path, pdf_sha256, pdf_hashed_bytes, file_sha256) VALUES (?, ?, 'x', 1, ?, 'x', 'x', 'x', 1, 'x')")
            abgewiesen(conn, einfuegen, (offen, t.c, "T-2099-000099"), text)
            abgewiesen(conn, einfuegen, (t.rid, t.e, "T-2099-000098"), text)          # schon festgeschrieben
            abgewiesen(conn, "UPDATE mat_round_setprotokoll SET artikel = 9 WHERE id = ?", (z["id"],), text)
            abgewiesen(conn, "DELETE FROM mat_round_setprotokoll WHERE id = ?", (z["id"],), text)
            abgewiesen(conn, "INSERT OR REPLACE INTO mat_round_setprotokoll (id, round_id, folder_id, ordner, artikel, "
                       "protocol_id, locked_at, pdf_path, pdf_sha256, pdf_hashed_bytes, file_sha256) VALUES "
                       "(?, ?, ?, 'x', 1, 'T-2099-000097', 'x', 'x', 'x', 1, 'x')", (z["id"], t.rid, t.a), text)
        finally:
            conn.close()
        # Ordner löschen: ein Set mit Set-Protokoll bleibt (409), auch leer.
        r = t.w.post(f"{API}/artikel/verschieben", json={"ids": [t.c1["id"]], "folder_id": t.lager})
        assert r.status_code == 200, r.get_json()
        assert t.w.delete(f"{API}/durchgaenge/{offen}", headers=H).status_code == 200
        r = t.w.delete(f"{API}/ordner/{t.c}", headers=H)
        assert r.status_code == 409 and "Set-Protokolle" in r.json["error"], r.get_json()
        assert t.w.delete(f"{API}/ordner/{t.e}", headers=H).status_code == 200      # ohne Protokoll geht es
    print("Schritt 27 bestanden.")


def test_pruefseite_und_ablage():
    """Prüfseite erkennt T (unverändert, verändert); _nummern_schuetzen hebt den Zähler der Tabelle; verwaiste_beiseite
    lässt T-Dateien liegen."""
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        t = _haupt(tmp)
        z = _set_zeilen(t, t.rid)[t.a]
        original = _datei(t, z["pdf_path"])
        anon = t.app.test_client()

        def pruefen_(daten):
            r = anon.post(f"{API}/pruefen", data={"datei": (io.BytesIO(daten), "protokoll.pdf")}, headers=H,
                          content_type="multipart/form-data")
            assert r.status_code == 200, r.get_json()
            return r.json
        e = pruefen_(original)
        assert e == {"ergebnis": "unveraendert", "protokoll_id": z["protocol_id"], "art": "Set-Protokoll",
                     "hinweis": e["hinweis"]}, e
        kopie = bytearray(original)
        kopie[len(kopie) // 3] ^= 1
        e = pruefen_(bytes(kopie))
        assert e["ergebnis"] == "veraendert" and e["protokoll_id"] == z["protocol_id"], e
        # Zähler zurückgesetzt (Sicherung zurückgespielt) → der Start hebt ihn; die Dateien bleiben liegen.
        conn = sqlite3.connect(t.app.config["DB_PATH"])
        with conn:
            conn.execute("UPDATE sqlite_sequence SET seq = 0 WHERE name = 'mat_round_setprotokoll'")
        conn.close()
        with t.app.app_context():
            from app import db
            from app.material.services import protokoll
            protokoll.verwaiste_beiseite(db.get_db())
        assert zeilen(t.app, "SELECT seq FROM sqlite_sequence WHERE name = 'mat_round_setprotokoll'")[0]["seq"] == 3
        assert _datei(t, z["pdf_path"]) == original
        assert not os.path.isdir(os.path.join(tmp, "pdf", "verwaist"))
    print("Prüfseite und Ablage bestanden.")


def _zwischen(app, rid, wurzel=None):
    """Die Zwischenzeilen je Artikel (Inventarnummer → Liste der Texte) im Sammel- bzw. Set-Protokoll."""
    with app.test_request_context():
        from app import db
        from app.material.services import protokoll
        r = db.query("SELECT * FROM mat_round WHERE id = ?", (rid,), one=True)
        d = protokoll._sammelprotokoll(r, "X", r["locked_at"], wurzel=wurzel,
                                       haupt={"protokoll_id": "S", "ordner": "G"} if wurzel else None,
                                       je_set={z["folder_id"]: {"protokoll_id": z["protocol_id"], "kennung": z["id"]}
                                               for z in protokoll.set_protokolle(rid)})
        return [(a["inventarnummer"], a["zwischen"], a["im_set"]) for a in d["artikel"]]


def test_zwischenzeilen():
    """Ablauf B1 = Browser 1: Zwischenzeilen nach der ganzen Kette der Sets. Proben b3/b4 der Ablaufprüfung (Set nur mit
    innerem Set, erster Artikel im inneren Set über einen Unterordner, Artikel ohne Set nach einem Set-Block, dasselbe im
    Set-Protokoll des äußeren Sets) und der Fall aus Browser S-2.png (Artikel nach einem inneren Set); „n Artikel“ zählt
    genau die Zeilen darunter."""
    with ohne_post(), tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        w, p = k["wart"], k["pruefer"]
        g, _ = gliederung(k["adm"], "OG Zeilen")
        f1 = ordner_neu(w, g, "Fahrzeug 1", "fahrzeug")
        rr = ordner_neu(w, f1, "Rucksack R", "set")
        rb = ordner_neu(w, rr, "Beutel RB", "set")
        f2 = ordner_neu(w, g, "Fahrzeug 2", "fahrzeug")
        a = ordner_neu(w, g, "Rucksack A", "set")
        t1 = ordner_neu(w, a, "Tasche1", "sonstiges")
        y = ordner_neu(w, t1, "Beutel Y", "set")
        t2 = ordner_neu(w, a, "Tasche2", "sonstiges")
        kk = ordner_neu(w, g, "Kiste K", "set")
        ee = ordner_neu(w, kk, "Etui E", "set")
        n = {name: neuer_artikel(w, ids["hms"], fid, serial_no=f"ZZ-{name}")["inventory_no"] for name, fid in
             (("r1", rr), ("rb1", rb), ("f2", f2), ("y1", y), ("t2", t2), ("e1", ee))}
        nach_nr = {v: k_ for k_, v in n.items()}
        rid = w.post(f"{API}/durchgaenge", json={"folder_id": g, "titel": "Platzhalter Zeilen"}).json["durchgang"]["id"]
        for iid in [x["item_id"] for x in zeilen(app, "SELECT item_id FROM mat_round_item WHERE round_id = ?", (rid,))]:
            pruefen(p, iid, rid)
        assert w.post(f"{API}/durchgaenge/{rid}/abschliessen", json={}).status_code == 200
        t = {z["folder_id"]: z["protocol_id"] for z in zeilen(app, "SELECT folder_id, protocol_id FROM "
                                                              "mat_round_setprotokoll WHERE round_id = ?", (rid,))}
        assert set(t) == {rr, rb, a, y, kk, ee}
        G = "OG Zeilen"
        erwartet = [
            ("r1", [f"Set {G} › Fahrzeug 1 › Rucksack R · 1 Artikel, im ganzen Set 2 · Set-Protokoll {t[rr]}"], True),
            ("rb1", [f"Set {G} › Fahrzeug 1 › Rucksack R › Beutel RB · 1 Artikel · Set-Protokoll {t[rb]}"], True),
            # Browser S-2.png: der Artikel nach dem inneren Set steht nicht mehr unter dessen Zwischenzeile.
            ("f2", [f"Außerhalb von Sets · {G} › Fahrzeug 2 · 1 Artikel"], False),
            # b4: Kiste K hat nur das innere Set – trotzdem eine Zeile mit ihrem Set-Protokoll, vor der inneren.
            ("e1", [f"Set {G} › Kiste K · im ganzen Set 1 Artikel · Set-Protokoll {t[kk]}",
                    f"Set {G} › Kiste K › Etui E · 1 Artikel · Set-Protokoll {t[ee]}"], True),
            # b3: der erste Artikel von A liegt über Tasche1 im inneren Set Y – A steht davor, nicht dahinter.
            ("y1", [f"Set {G} › Rucksack A · im ganzen Set 2 Artikel · Set-Protokoll {t[a]}",
                    f"Set {G} › Rucksack A › Tasche1 › Beutel Y · 1 Artikel · Set-Protokoll {t[y]}"], True),
            ("t2", [f"Set {G} › Rucksack A (Fortsetzung) · 1 Artikel"], True),
        ]
        assert [(nach_nr[x], z, i) for x, z, i in _zwischen(app, rid)] == erwartet
        # Set-Protokoll von A: A ist die äußerste Ebene – nach Y „Rucksack A (Fortsetzung)“, nicht unter Y.
        assert [(nach_nr[x], z, i) for x, z, i in _zwischen(app, rid, a)] == [
            ("y1", [f"Set {G} › Rucksack A › Tasche1 › Beutel Y · 1 Artikel · Set-Protokoll {t[y]}"], True),
            ("t2", [f"Set {G} › Rucksack A (Fortsetzung) · 1 Artikel"], False)]
        assert [(nach_nr[x], z) for x, z, _ in _zwischen(app, rid, rr)] == [
            ("r1", []), ("rb1", [f"Set {G} › Fahrzeug 1 › Rucksack R › Beutel RB · 1 Artikel · Set-Protokoll {t[rb]}"])]
        # So steht es auch im PDF.
        pfad = zeilen(app, "SELECT pdf_path FROM mat_round WHERE id = ?", (rid,))[0]["pdf_path"]
        with open(os.path.join(tmp, pfad), "rb") as fh:
            haupt = " ".join(_pdf_text(fh.read()).split())
        for _, texte, _ in erwartet:
            for text in texte:
                assert text in haupt, text
        assert haupt.index(f"Set {G} › Kiste K · im ganzen") < haupt.index(f"Set {G} › Kiste K › Etui E")
        # Ein Durchgang direkt auf dem Set A: A als äußerste Ebene, wie im Set-Protokoll.
        rid2 = w.post(f"{API}/durchgaenge", json={"folder_id": a, "titel": "Platzhalter A"}).json["durchgang"]["id"]
        for name in ("y1", "t2"):
            iid = zeilen(app, "SELECT id FROM mat_item WHERE inventory_no = ?", (n[name],))[0]["id"]
            pruefen(p, iid, rid2)
        assert w.post(f"{API}/durchgaenge/{rid2}/abschliessen", json={}).status_code == 200
        assert [(nach_nr[x], z) for x, z, _ in _zwischen(app, rid2)][1] == \
            ("t2", [f"Set {G} › Rucksack A (Fortsetzung) · 1 Artikel"])
    print("Zwischenzeilen bestanden.")


def test_dateiname_ascii():
    """Der ASCII-Ersatzname eines Downloads schreibt „ue“ statt das „ü“ zu verlieren; filename* trägt den echten Namen."""
    from app.material.services import export
    kopf = export.anhang_kopf("Protokolle_Jahresprüfung 2026_S-2026-000001.zip")
    assert kopf == ('attachment; filename="Protokolle_Jahrespruefung 2026_S-2026-000001.zip"; '
                    "filename*=UTF-8''Protokolle_Jahrespr%C3%BCfung%202026_S-2026-000001.zip"), kopf
    assert 'filename="Grosse_Oefen_Uebung.csv"' in export.anhang_kopf("Große_Öfen_Übung.csv")
    print("Dateiname bestanden.")


if __name__ == "__main__":
    test_abschluss()
    test_schritt_27()
    test_pruefseite_und_ablage()
    test_zwischenzeilen()
    test_dateiname_ascii()
    print("Alle Tests der Set-Protokolle bestanden.")
