"""Erinnerungsmails, Tageslauf und Mailprotokoll (app/material/services/erinnerung.py, mailprotokoll.py, tageslauf.py,
routes_erinnerung.py, routes_mailfehler.py):  python tests/test_mat_erinnerung.py  oder  pytest tests/test_mat_erinnerung.py

Funktion „erinnerung“ des Plans „Tests der Materialablage nach Funktion umbauen“. Ein Tageslauf ab 6 Uhr deutscher Zeit
schickt den Verwaltern eines Ordners eine Sammelmail zu Fälligkeiten (30 und 7 Tage vorher, überfällig), zum Lebensende
(90 Tage vorher) und zu Freigaben, die in 30 Tagen ablaufen – je Stufe einmal (Log mit Kontoverweis); eine ablaufende
Freigabe auch ihrem Inhaber („Deine Freigaben“), zugeordnete PSA der Person („Deine PSA“). Jede Modul-Mail geht über den
Versand-Wrapper (mailprotokoll.senden), der Fehlschläge gereinigt in mat_mail_fehler schreibt (Kasten „Mailversand“).
Bis Dezember 2026 standen diese Prüfungen in test_material_erinnerung.py (Phase 2 · Lieferung 2 und Phase 3 · L1),
test_material_mailprotokoll.py (Phase 4 · L1) und test_material_feinschliff.py (E2 B); die Herkunft steht an jedem Test.
Was diese Dateien als Quelltext von material.js und material.css prüften (Probelauf-Dialog mit DEMO-Kästchen und der
Zeile je Mail, Kasten „Mailversand“ mit Fokus, Rückfrage und Karten bis 800 px), steht als Ablauf in
test_mat_antrag_browser.py (Abschnitt „Erinnerungen und Mailversand auf der Übersicht“).

Echte Mails gehen nie hinaus: Die Nahtstelle des Versand-Wrappers (mailprotokoll.versand) ist ersetzt (mat_welt.post_liste,
MailErsatz), der Mailserver heißt smtp.example.invalid. Die Welt (Konten, Katalog, Gliederung mit Lager bzw. zwei
Gliederungen) wird je Prozess einmal gebaut und je Test kopiert (mat_welt.erinnerung_welt, mailprotokoll_welt). Die
Hilfen stehen in mat_welt.py; die Körper der Erinnerungstests rufen sie unter ihren alten Kurznamen (Import mit „as“):
uhr, tag, post, versand, lauf, planen, mit, log, ref (users.mat_ref), an, cli, artikel, viele, konto.

  1. Tageslauf: Stufen, Nachholen, Doppelläufe, Zeitzone, Schalter und Sperre, Aufräumen, Thread, Einstellung.
  2. Empfänger: Rechteschnitt, Fehlschläge, DEMO, Schalter je Ordner, Konto löschen.
  3. Freigaben: Ablaufmail, Inhaber („Deine Freigaben“), Journal „freigabe_abgelaufen“.
  4. Mailtext und Probelauf (Schnittstelle /erinnerungen/probelauf, /start, Kommandozeile).
  5. „Deine PSA“.
  6. Mailprotokoll: Reinigung, Ausnahmepfad, Stille, Sicht und Erledigt, Dienste, Unterordner-Verwalter, Nachholen,
     Pflege, Konto löschen, Trigger.
  7. Migrationen 10 → 11 und 18 → 19.
Alle Namen, Produkte, Nummern, Adressen und Daten sind Platzhalter."""
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import types
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mat_welt import ERINNERUNG_T0 as T0  # noqa: E402
from mat_welt import SMTP_TEST as SMTP  # noqa: E402
from mat_welt import (H, MailErsatz, Uhr, bis_schritt, endversion, erinnerung_modul, erinnerung_welt,  # noqa: E402
                      erinnerungslog_wie_schritt_1, erinnerungslog_wie_schritt_11, freigeben, gliederung, katalog_grund,
                      konto_ref, letzte_log_id, logzeilen, mail_senden, mailfehler_einfuegen, mailfehler_start,
                      mailfehler_zeilen, mailprotokoll_modul, mailprotokoll_welt, make_app, neuer_artikel, neues_konto,
                      pruef_formulare, psa_log, psa_mail, psa_person, sql, starten, um, umgebung, umwelt, zeilen,
                      zuordnen_sql, zustand)
from mat_welt import erinnerung_artikel as artikel  # noqa: E402
from mat_welt import erinnerung_planen as planen  # noqa: E402
from mat_welt import erinnerungslog as log  # noqa: E402
from mat_welt import im_app as mit  # noqa: E402
from mat_welt import konto_mit_namen as konto  # noqa: E402
from mat_welt import mails_an as an  # noqa: E402
from mat_welt import mat_ref as ref  # noqa: E402
from mat_welt import ordner as ordner_neu  # noqa: E402
from mat_welt import post_liste as post  # noqa: E402
from mat_welt import remind_cli as cli  # noqa: E402
from mat_welt import rueckruf_anlegen  # noqa: E402
from mat_welt import rueckruf_post_abfangen as post_abfangen  # noqa: E402
from mat_welt import rueckruf_post_zurueck as post_zurueck  # noqa: E402
from mat_welt import tageslauf as lauf  # noqa: E402
from mat_welt import uhr_tag as tag  # noqa: E402
from mat_welt import uhr_um as uhr  # noqa: E402
from mat_welt import versand_an as versand  # noqa: E402
from mat_welt import viele_artikel as viele  # noqa: E402

# Die Tests rechnen ohne Sperre aus der Umgebung (test_schalter_aus setzt sie gezielt).
for _name in ("MATERIAL_ERINNERUNGEN", "MATERIAL_ERINNERUNGEN_SPERRE", "STROEMIS_NAME"):
    os.environ.pop(_name, None)

BASIS = "https://strömis.de"
ABGEWIESEN = "Der Mailserver hat den Empfänger abgewiesen – {an}: 550 <{an}> User unknown"
VERBINDUNG = f"Keine Verbindung zum Mailserver {SMTP}:587: [Errno 111] Connection refused"
ANMELDUNG = f"Anmeldung am Mailserver abgelehnt ({SMTP}:587): (535, b'Authentication failed')"


# --- 1. Tageslauf: Stufen, Nachholen, Doppelläufe, Zeitzone, Schalter, Aufräumen, Thread, Einstellung -------------------


# Herkunft: test_material_erinnerung::test_stufen
def test_stufen():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        e = erinnerung_modul()
        d = date(2026, 12, 1)
        assert [e.stufe(d.isoformat(), d - timedelta(days=n)) for n in (31, 30, 8, 7, 0, -1)] == \
            [None, "30_tage", "30_tage", "7_tage", "7_tage", "faellig"]
        try:
            e.stufe("2026-02-30", d)
            raise AssertionError("unlesbares Datum")
        except ValueError:
            pass
        with uhr(um(T0)):
            r = T0 + timedelta(days=91)
            a = artikel(app, k["wart"], ids["gurt"], lager, "G-1", faellig=T0 + timedelta(days=200), lebensende=r)
            neu = artikel(app, k["wart"], ids["hms"], lager, "N-1", faellig=T0 + timedelta(days=20), neu=True)
            kand, _ = mit(app, e.artikel_kandidaten, T0)
            assert [(x.kennung, x.stufe) for x in kand] == [(neu["id"], "30_tage")], kand
            kand, _ = mit(app, e.artikel_kandidaten, T0 + timedelta(days=1))          # R − 90
            assert (a["id"], "lebensdauer", r.isoformat()) in [(x.kennung, x.stufe, x.faellig_am) for x in kand]
            # Freigabe: V − 31 nichts, V − 30 ein Eintrag.
            ext, ext_id = konto(app, k["adm"], "extern@example.org")
            v = T0 + timedelta(days=31)
            freigeben(k["adm"], gid, ext_id, "lesen", bis=v)
            assert not mit(app, e.freigaben_kandidaten, T0)[0]
            kand = mit(app, e.freigaben_kandidaten, T0 + timedelta(days=1))[0]
            assert [(x.stufe, x.faellig_am, x.daten["recht"]) for x in kand] == [("freigabe_ablauf", v.isoformat(),
                                                                                  "lesen")]
            # Status „neu“: Zusatz in der Mail.
            p = planen(app)
            text = an([(m.adresse, m.betreff, m.text) for m in p.mails], "wart@example.org")[0][2]
            assert "N-1   fällig am" in text and "Eingangsprüfung offen" in text, text
    print("Stufen bestanden.")


# Herkunft: test_material_erinnerung::test_nachholen
def test_nachholen():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        wart_ref = None
        with uhr(um(T0)), versand(app), post() as liste:
            d1 = T0 + timedelta(days=20)
            a1 = artikel(app, k["wart"], ids["hms"], lager, "NH-1", faellig=d1)
            a2 = artikel(app, k["wart"], ids["hms"], lager, "NH-2")          # zunächst ohne Fälligkeit
            d3 = T0 + timedelta(days=3)
            a3 = artikel(app, k["wart"], ids["hms"], lager, "NH-3", faellig=d3)
            gesehen, mailtage = {}, set()

            def lauf_am(n):
                tag(n)
                ab = letzte_log_id(app)
                r = lauf(app)
                assert r.get("mails") and not r["mails"]["fehler"], r
                if log(app, ab):
                    mailtage.add(n)
                # nur Artikel – die Prüffreigabe der Standardfreigaben läuft nach einem Jahr auch ab
                neu = {(z["item_id"], z["kind"], z["due_on"]) for z in log(app, ab) if z["item_id"]}
                gesehen[n] = neu
                return neu

            assert lauf_am(0) == {(a1["id"], "30_tage", d1.isoformat()), (a3["id"], "7_tage", d3.isoformat())}
            wart_ref = ref(app, k["wart_id"])
            assert {z["konto_ref"] for z in log(app)} == {wart_ref}
            # Zweiter Artikel: erst jetzt eine Fälligkeit in 5 Tagen – nur 7_tage, danach nie 30_tage.
            d2 = T0 + timedelta(days=6)
            zustand(app, a2["id"], next_due_on=d2.isoformat())
            # Dritter Artikel: Prüfung am Tag 1, neue Fälligkeit ein Jahr später – neuer Zyklus.
            from app.material.services.interval import plus_monate
            d3neu = plus_monate(d3, 12)
            zustand(app, a3["id"], next_due_on=d3neu.isoformat(), last_inspected_on=(T0 + timedelta(days=1)).isoformat())
            assert lauf_am(1) == {(a2["id"], "7_tage", d2.isoformat())}
            for n in range(2, 22):
                neu = lauf_am(n)
                erwartet = set()
                if n == 13:                                     # D1 − 7
                    erwartet = {(a1["id"], "7_tage", d1.isoformat())}
                if n == 7:                                      # D2 + 1
                    erwartet = {(a2["id"], "faellig", d2.isoformat())}
                if n == 21:                                     # D1 + 1
                    erwartet = {(a1["id"], "faellig", d1.isoformat())}
                assert neu == erwartet, (n, neu)
            assert lauf_am(22) == set() and lauf_am(60) == set()   # D1 + 2, D1 + 40: nichts mehr
            # Der neue Zyklus des dritten Artikels: bei D3′ − 30 (ausgefallene Tage dazwischen sind egal).
            n = (d3neu - T0).days - 30
            neu = lauf_am(n)
            assert neu == {(a3["id"], "30_tage", d3neu.isoformat())}, (n, neu, d3neu)
            assert not [z for z in log(app) if z["item_id"] == a2["id"] and z["kind"] == "30_tage"]
            # Tag D1 (letzter Tag, Status „bald fällig“): nichts – 7_tage steht schon im Log.
            assert gesehen[20] == set()
            # Je Tag eine an den Materialwart. Läuft die Prüffreigabe der Standardfreigaben in dieser Zeit ab, bekommt
            # der Prüfer als ihr Inhaber dazu seine eigene (test_inhaber).
            assert len(an(liste, "wart@example.org")) == len(mailtage), liste
            assert {n for n, neu in gesehen.items() if neu} <= mailtage
            assert all(m[0] == "pruefer@example.org" and m[1].endswith("Deine Freigabe läuft ab")
                       for m in liste if m[0] != "wart@example.org"), liste
    print("Nachholen bestanden.")


# Herkunft: test_material_erinnerung::test_doppellaeufe
def test_doppellaeufe():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        e = erinnerung_modul()
        # Eine zweite Gliederung mit eigenem Verwalter – zwei Empfänger.
        g2, _ = gliederung(k["adm"], "OG Nachbarstadt", standard=False)
        w2, w2_id = konto(app, k["adm"], "wart2@example.org")
        freigeben(k["adm"], g2, w2_id, "verwalten")
        with uhr(um(T0)), versand(app):
            artikel(app, k["wart"], ids["hms"], lager, "DL-1", faellig=T0 + timedelta(days=5))
            artikel(app, w2, ids["hms"], g2, "DL-2", faellig=T0 + timedelta(days=5))
            with post() as liste:
                assert lauf(app)["mails"]["mails"] == 2
                assert lauf(app) == {"uebersprungen": "erledigt", "um": e._utc(um(T0))}, lauf(app)
                assert len(liste) == 2

            # Zwei Läufe gleichzeitig (zwei Arbeitsprozesse): jede Adresse genau eine Mail, einer meldet „läuft“.
            tag(1)
            artikel(app, k["wart"], ids["hms"], lager, "DL-3", faellig=T0 + timedelta(days=30))
            artikel(app, w2, ids["hms"], g2, "DL-4", faellig=T0 + timedelta(days=30))
            ergebnisse, start = [], threading.Barrier(2)

            def los():
                start.wait()
                ergebnisse.append(lauf(app))
            with post(schlaf=0.2) as liste:
                faeden = [threading.Thread(target=los) for _ in range(2)]
                for f in faeden:
                    f.start()
                for f in faeden:
                    f.join()
            assert sorted(liste_an[0] for liste_an in liste) == ["wart2@example.org", "wart@example.org"], liste
            assert sorted(str(r.get("uebersprungen")) for r in ergebnisse) == ["None", "laeuft"], ergebnisse

            # Herzschlag vor 10 min: kein Lauf; vor 31 min: der Lauf übernimmt. Gerechnet mit services.jetzt().
            tag(2)
            sql(app, "INSERT INTO mat_meta (schluessel, wert) VALUES ('tageslauf_laeuft', ?) ON CONFLICT(schluessel) "
                     "DO UPDATE SET wert = excluded.wert", ((Uhr.jetzt - timedelta(minutes=10)).isoformat(),))
            r = lauf(app)
            assert r["uebersprungen"] == "laeuft", r
            code, text = cli(app)
            assert code == 0 and "Ein anderer Lauf ist gerade im Gange (seit 07:50)" in text, text
            code, text = cli(app, "--erneut")
            assert code == 0 and "Ein anderer Lauf ist gerade im Gange" in text, text
            sql(app, "UPDATE mat_meta SET wert = ? WHERE schluessel = 'tageslauf_laeuft'",
                ((Uhr.jetzt - timedelta(minutes=31)).isoformat(),))
            with post():
                r = lauf(app)
            assert r.get("pflege") and r["pflege"]["tag"] == (T0 + timedelta(days=2)).isoformat(), r
            assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'tageslauf_laeuft'")[0]["wert"] == ""
            code, text = cli(app)
            assert code == 0 and "Heute schon gelaufen (08:00)" in text, text
            # --erneut: nur, was noch nicht im Log steht.
            neu = artikel(app, k["wart"], ids["hms"], lager, "DL-5", faellig=T0 + timedelta(days=10))
            with post() as liste:
                code, text = cli(app, "--erneut")
            assert code == 0 and len(liste) == 1 and "DL-5" in liste[0][2] and "DL-3" not in liste[0][2], (text, liste)
            assert {z["item_id"] for z in log(app) if z["due_on"] == (T0 + timedelta(days=10)).isoformat()} == {neu["id"]}

            # Ein Lauf um 23:50, dessen Versand über Mitternacht geht: Plan, Text und Marken bleiben beim Tag T.
            tag(5, 23)
            Uhr.jetzt = Uhr.jetzt.replace(minute=50)
            t = T0 + timedelta(days=5)
            spaet = artikel(app, k["wart"], ids["hms"], lager, "DL-6", faellig=t + timedelta(days=25))

            def mitternacht(_an):
                Uhr.jetzt = um(t + timedelta(days=1), 0, 10)
            with post(bei=mitternacht) as liste:
                r = lauf(app)
            assert r["mails"]["tag"] == t.isoformat() and f"Stand {t.strftime('%d.%m.%Y')}" in liste[0][2], r
            assert "in 25 Tagen" in liste[0][2], liste[0][2]
            assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'erinnerung_tag'")[0]["wert"] == t.isoformat()
            Uhr.jetzt = um(t + timedelta(days=1), 6, 30)
            with post() as liste:
                r = lauf(app)
            assert r["mails"]["tag"] == (t + timedelta(days=1)).isoformat(), r
            assert not [m for m in liste if "DL-6" in m[2]], liste            # DL-1 ist jetzt überfällig, DL-6 nicht neu
            assert len([z for z in log(app) if z["item_id"] == spaet["id"]]) == 1

        # Eine von Hand doppelt eingefügte Zeile verletzt UNIQUE.
        z = log(app)[0]
        conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        try:
            conn.execute("INSERT INTO mat_reminder_log (item_id, kind, due_on, konto_ref, sent_at) VALUES (?,?,?,?,?)",
                         (z["item_id"], z["kind"], z["due_on"], z["konto_ref"], "2026-11-02T05:00:00+00:00"))
            raise AssertionError("doppelte Zeile angenommen")
        except sqlite3.IntegrityError:
            pass
        finally:
            conn.close()
    print("Doppelläufe bestanden.")


# Herkunft: test_material_erinnerung::test_zeitzone
def test_zeitzone():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        e = erinnerung_modul()
        from app.material import services
        utc = timezone.utc

        def versuch(jetzt):
            Uhr.jetzt = jetzt
            return mit(app, e.tageslauf_versuchen)
        with uhr(datetime(2026, 10, 17, 22, 30, tzinfo=utc)):
            assert versuch(datetime(2026, 10, 17, 22, 30, tzinfo=utc)) == {"uebersprungen": "zu_frueh"}  # 0:30 MESZ
            assert services.heute() == date(2026, 10, 18)
            assert versuch(datetime(2026, 10, 18, 3, 59, tzinfo=utc)) == {"uebersprungen": "zu_frueh"}   # 5:59 MESZ
            r = versuch(datetime(2026, 10, 18, 4, 0, tzinfo=utc))                                        # 6:00 MESZ
            assert r["pflege"]["tag"] == "2026-10-18", r
            assert versuch(datetime(2026, 10, 18, 4, 15, tzinfo=utc)) == {"uebersprungen": "erledigt"}
            # Tag der Zeitumstellung (25.10.2026, 3 Uhr MESZ → 2 Uhr MEZ): 6 Uhr ist jetzt 5 Uhr UTC.
            assert versuch(datetime(2026, 10, 25, 4, 59, tzinfo=utc)) == {"uebersprungen": "zu_frueh"}
            assert versuch(datetime(2026, 10, 25, 5, 0, tzinfo=utc))["pflege"]["tag"] == "2026-10-25"
            # Winter.
            assert versuch(datetime(2026, 12, 14, 4, 59, tzinfo=utc)) == {"uebersprungen": "zu_frueh"}
            assert versuch(datetime(2026, 12, 14, 5, 0, tzinfo=utc))["pflege"]["tag"] == "2026-12-14"
            # Um 23:30 UTC ist in Deutschland schon der nächste Tag: Eine Fälligkeit am UTC-Tag ist dann überfällig.
            Uhr.jetzt = datetime(2026, 12, 14, 23, 30, tzinfo=utc)
            a = artikel(app, k["wart"], ids["hms"], lager, "TZ-1", faellig=date(2026, 12, 14))
            b = artikel(app, k["wart"], ids["hms"], lager, "TZ-2", faellig=date(2026, 12, 15))
            kand, _ = mit(app, e.artikel_kandidaten, services.heute())
            assert {(x.kennung, x.stufe) for x in kand} >= {(a["id"], "faellig"), (b["id"], "7_tage")}, kand
    print("Zeitzone bestanden.")


# Herkunft: test_material_erinnerung::test_schalter_aus
def test_schalter_aus():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        e = erinnerung_modul()
        with uhr(um(T0)):
            artikel(app, k["wart"], ids["hms"], lager, "SA-1", faellig=T0 + timedelta(days=5))
            with post() as liste:
                r = lauf(app)
            assert r["pflege"]["tag"] == T0.isoformat() and r["mails"] is None and not liste and not log(app), r
            code, text = cli(app)
            assert code == 2 and "ausgeschaltet (Leitstelle → Einstellungen)" in text, text
            code, text = cli(app, "--stichtag", "2026-11-20")
            assert code == 2 and "Ein echter Lauf gilt immer für heute." in text, text
            code, text = cli(app, "--trocken", "--stichtag", "20.11.2026")
            assert code == 2 and "JJJJ-MM-TT" in text, text

            # --trocken zeigt die Mails mit Adresse – und schreibt nichts (Log, Journal, Meta, Kontoverweise).
            sql(app, "UPDATE users SET mat_ref = NULL WHERE id = ?", (k["wart_id"],))

            def stand():
                return [zeilen(app, f"SELECT * FROM {t} ORDER BY rowid") for t in ("mat_reminder_log", "mat_audit",
                                                                                   "mat_meta")] + \
                    [zeilen(app, "SELECT id, mat_ref FROM users ORDER BY id")]
            vorher = stand()
            code, text = cli(app, "--trocken")
            assert code == 0 and "An: wart <wart@example.org> (1 Artikel, 0 Freigaben)" in text, text
            assert "Probelauf für heute, den 02.11.2026" in text and "SA-1" in text and "ausgeschaltet" in text, text
            code, text = cli(app, "--trocken", "--stichtag", "2026-11-20")
            assert code == 0 and "Probelauf für den 20.11.2026" in text and "überfällig" in text, text
            assert stand() == vorher

            # Sperre aus der Umgebung: Schalter an, Mailserver da – trotzdem keine Mail, kein Log; Pflege und Probelauf
            # laufen, remind endet mit 2. Ein Wert in den Browser-Einstellungen ändert daran nichts.
            tag(1)
            with versand(app), umwelt(MATERIAL_ERINNERUNGEN_SPERRE="1"), post() as liste:
                r = lauf(app)
                assert r["pflege"] and r["mails"] is None and not liste and not log(app), r
                code, text = cli(app)
                assert code == 2 and "in dieser Umgebung gesperrt" in text, text
                assert mit(app, e.probelauf)["mails"] and mit(app, e.stand)["gesperrt"]
            with versand(app), umwelt(MATERIAL_ERINNERUNGEN_SPERRE=None, STROEMIS_NAME="stroemis-dev"):
                assert mit(app, e.gesperrt) and not mit(app, e.versand_an)
                with app.app_context():
                    from app import einstellungen
                    einstellungen.speichern({"MATERIAL_ERINNERUNGEN": True}, k["adm_id"])
                    einstellungen.anwenden()
                    assert app.config["MATERIAL_ERINNERUNGEN"] is True and not e.versand_an()
                    einstellungen.zuruecksetzen("MATERIAL_ERINNERUNGEN")
                    einstellungen.anwenden()                 # der Prozess vergisst den übernommenen Wert …
                    app.config["MATERIAL_ERINNERUNGEN"] = True   # … und setzt den Grundstand – hier wieder an
                with umwelt(MATERIAL_ERINNERUNGEN_SPERRE="0"):
                    assert mit(app, e.versand_an)
                with umwelt(MATERIAL_ERINNERUNGEN_SPERRE="vielleicht"):
                    assert mit(app, e.gesperrt)
            with umwelt(MATERIAL_ERINNERUNGEN_SPERRE="off", STROEMIS_NAME="stroemis-dev"):
                assert not mit(app, e.gesperrt)

            # Echter Lauf über die Kommandozeile: Exit 0, mit Fehlschlag Exit 1.
            with versand(app), post() as liste:
                code, text = cli(app)
            assert code == 0 and len(liste) == 1 and "Mails: 1 verschickt" in text, text
            tag(2)
            artikel(app, k["wart"], ids["hms"], lager, "SA-2", faellig=T0 + timedelta(days=20))
            with versand(app), post(scheitert=("wart@example.org",)):
                code, text = cli(app)
            assert code == 1 and "Gescheitert – an wen, steht im Mailfehler-Protokoll" in text, text
            assert [z["rolle"] for z in zeilen(app, "SELECT rolle FROM mat_mail_fehler WHERE erledigt_at IS NULL")] == ["verwalter"]
            with versand(app, smtp=""):
                code, text = cli(app, "--erneut")
            assert code == 2 and "Kein Mailserver eingerichtet" in text, text
    print("Schalter und Sperre bestanden.")


# Herkunft: test_material_erinnerung::test_aufraeumen
def test_aufraeumen():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        e = erinnerung_modul()
        with uhr(um(T0)):
            a = artikel(app, k["wart"], ids["hms"], lager, "AR-1", faellig=T0 + timedelta(days=5))
            with app.app_context():
                from app.material.services import journal
                wart = journal.konto_ref(k["wart_id"])["ref"]

            def zeile(kind, due, konto, gesendet):
                sql(app, "INSERT INTO mat_reminder_log (item_id, kind, due_on, konto_ref, sent_at) VALUES (?,?,?,?,?)",
                    (a["id"], kind, due, konto, gesendet))
            zeile("30_tage", "2025-09-30", wart, "2025-10-01T04:00:00+00:00")     # 13 Monate und einen Tag
            zeile("7_tage", "2025-11-01", wart, "2025-11-02T04:00:00+00:00")      # 12 Monate
            zeile("faellig", "2026-10-01", "unbekannt", "2026-10-02T04:00:00+00:00")
            sql(app, "INSERT INTO mat_global_search (user_id, user_name, art, anfrage, treffer, item_ids, created_at) "
                     "VALUES (NULL, 'Test', 'suche', 'x', 0, '[]', '2025-01-01T00:00:00+00:00')")
            r = mit(app, e.aufraeumen)
            assert r == {"log": 1, "waisen": 1, "suche": 1, "mailfehler": {"alt": 0, "erledigt": 0, "waisen": 0}}, r
            assert [z["kind"] for z in log(app)] == ["7_tage"]
            # Beim Start: dieselbe Frist, ohne Thread.
            zeile("30_tage", "2025-09-29", wart, "2025-09-30T04:00:00+00:00")
            zeile("faellig", "2026-10-02", "weg", "2026-10-02T04:00:00+00:00")
            app = make_app(tmp)
            assert [z["kind"] for z in log(app)] == ["7_tage"]
            # pflege_veraltet: nach 7 Uhr ohne Pflege heute – auch bei Versand aus.
            Uhr.jetzt = um(T0, 7, 30)
            st = mit(app, e.stand)
            assert st["pflege_veraltet"] and not st["veraltet"] and not st["versand"] and st["pflege"] is None, st
            lauf(app)
            assert not mit(app, e.stand)["pflege_veraltet"]
            tag(1, 6)
            assert not mit(app, e.stand)["pflege_veraltet"]                  # vor 7 Uhr noch nicht
            Uhr.jetzt = um(T0 + timedelta(days=1), 7, 1)
            assert mit(app, e.stand)["pflege_veraltet"]
            # veraltet: Versand an, Mailserver da, nach 7 Uhr, letzter Mailteil gestern.
            with versand(app), post():
                Uhr.jetzt = um(T0 + timedelta(days=1), 6, 10)
                lauf(app)
                Uhr.jetzt = um(T0 + timedelta(days=2), 7, 5)
                assert mit(app, e.stand)["veraltet"]
    print("Aufräumen bestanden.")


# Herkunft: test_material_erinnerung::test_thread_start
def test_thread_start():
    import logging
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        from app.material import tageslauf
        alt = (tageslauf.threading, tageslauf._gestartet, tageslauf._einmal, tageslauf._schlafen)
        try:
            # Mit TESTING startet nichts.
            tageslauf._gestartet = False
            assert k["fuehrung"].get("/api/material/start").status_code == 200 and not tageslauf._gestartet

            # Thread.start wirft: die Anfrage gelingt, einmal geloggt, die nächste Anfrage versucht es nicht noch einmal.
            versuche, meldungen = [], []

            class Kaputt:
                def __init__(self, *a, **kw):
                    versuche.append(kw)

                def start(self):
                    raise RuntimeError("can't start new thread")

            class Fang(logging.Handler):
                def emit(self, record):
                    meldungen.append(record.getMessage())
            fang = Fang()
            app.logger.addHandler(fang)
            tageslauf.threading = types.SimpleNamespace(Thread=Kaputt)
            app.config["TESTING"] = False
            try:
                for _ in range(2):
                    assert k["fuehrung"].get("/api/material/start").status_code == 200
            finally:
                app.config["TESTING"] = True
                app.logger.removeHandler(fang)
            assert len(versuche) == 1 and tageslauf._gestartet
            assert len([m for m in meldungen if "Thread nicht gestartet" in m]) == 1, meldungen

            # Parallele erste Anfragen: genau ein Thread.
            gestartet = []

            class Zaehler:
                def __init__(self, *a, **kw):
                    self.kw = kw

                def start(self):
                    gestartet.append(self.kw["name"])
            tageslauf.threading = types.SimpleNamespace(Thread=Zaehler)
            tageslauf._gestartet = False
            app.config["TESTING"] = False
            schranke = threading.Barrier(8)

            def anfrage():
                with app.test_request_context("/api/material/start"):
                    schranke.wait()
                    tageslauf.anstossen()
            try:
                faeden = [threading.Thread(target=anfrage) for _ in range(8)]
                for f in faeden:
                    f.start()
                for f in faeden:
                    f.join()
            finally:
                app.config["TESTING"] = True
            assert gestartet == ["tageslauf"], gestartet

            # Eine Runde wirft: Die Schleife läuft weiter (Runde und Schlaf ersetzt, angehalten über BaseException).
            class Halt(BaseException):
                pass
            runden, schlaefe = [], []

            def runde(_app):
                runden.append(1)
                if len(runden) == 1:
                    raise RuntimeError("Testfehler in der Runde")

            def schlafen(s):
                schlaefe.append(s)
                if len(schlaefe) > 3:
                    raise Halt()
            tageslauf._einmal, tageslauf._schlafen = runde, schlafen
            try:
                tageslauf._schleife(app)
                raise AssertionError("Schleife endete")
            except Halt:
                pass
            assert len(runden) == 3 and 60 <= schlaefe[0] <= 180 and schlaefe[1:] == [tageslauf.WACH_SEKUNDEN] * 3
            tageslauf._einmal = alt[2]

            # _einmal wendet eine eben im Browser gespeicherte Einstellung an.
            e = erinnerung_modul()
            gesehen = []
            alt_versuch = e.tageslauf_versuchen
            e.tageslauf_versuchen = lambda: gesehen.append(bool(__import__("flask").current_app.config.get(
                "MATERIAL_ERINNERUNGEN")))
            app.config["MATERIAL_ERINNERUNGEN"] = False
            try:
                with app.app_context():
                    from app import einstellungen
                    einstellungen.speichern({"MATERIAL_ERINNERUNGEN": "true"}, k["adm_id"])
                tageslauf._einmal(app)
                assert gesehen == [True], gesehen
                with app.app_context():
                    einstellungen.zuruecksetzen("MATERIAL_ERINNERUNGEN")
                    einstellungen.anwenden()
            finally:
                e.tageslauf_versuchen = alt_versuch
                app.config["MATERIAL_ERINNERUNGEN"] = False
        finally:
            tageslauf.threading, tageslauf._gestartet, tageslauf._einmal, tageslauf._schlafen = alt
    print("Thread bestanden.")


# Herkunft: test_material_erinnerung::test_einstellung
def test_einstellung():
    with tempfile.TemporaryDirectory() as tmp:
        with umwelt(MATERIAL_ERINNERUNGEN=None):
            app = make_app(tmp)
            with app.app_context():
                from app import einstellungen
                feld = next(f for f in einstellungen.als_json()["felder"] if f["schluessel"] == "MATERIAL_ERINNERUNGEN")
            assert feld["gruppe"] == "Materialablage" and feld["art"] == "schalter" and feld["wert"] == "false", feld
            assert feld["titel"] == "Erinnerungsmails verschicken" and "ab 6 Uhr" in feld["hilfe"]
            assert app.config["MATERIAL_ERINNERUNGEN"] is False
    print("Einstellung bestanden.")


# --- 2. Empfänger: Rechteschnitt, Fehlschläge, DEMO, Schalter je Ordner, Konto löschen ----------------------------------


# Herkunft: test_material_erinnerung::test_rechteschnitt
def test_rechteschnitt():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm = k["adm"]
        with uhr(um(T0)):
            f = T0 + timedelta(days=5)
            a = artikel(app, k["wart"], ids["hms"], lager, "RS-A", faellig=f)
            sql(app, "UPDATE mat_item SET assigned_user_id = ? WHERE id = ?", (k["fuehrung_id"], a["id"]))
            gb, _ = gliederung(adm, "OG Nachbarstadt", standard=False)
            wb, wb_id = konto(app, adm, "wart_b@example.org")
            freigeben(adm, gb, wb_id, "verwalten")
            b = artikel(app, wb, ids["hms"], gb, "RS-B", faellig=f)

            def mails(p=None):
                p = p or planen(app)
                return {m.adresse.casefold(): m for m in p.mails}
            m = mails()
            # Die zugeordnete Führungskraft bekommt RS-A nur im Abschnitt „Deine PSA“ (Phase 3 · L1), nie als Verwalterin.
            assert set(m) == {"wart@example.org", "wart_b@example.org", "fuehrung@example.org"}, set(m)
            assert erinnerung_modul().zahlen(m["fuehrung@example.org"]) == (0, 0, 0, 1)
            assert "DEINE PSA" in m["fuehrung@example.org"].text and "\nARTIKEL" not in m["fuehrung@example.org"].text
            assert "RS-A" in m["wart@example.org"].text and "RS-B" not in m["wart@example.org"].text
            assert "OG Nachbarstadt" not in m["wart@example.org"].text
            assert "RS-B" in m["wart_b@example.org"].text and "OG Musterstadt" not in m["wart_b@example.org"].text
            assert "kein Materialwart" not in m["wart@example.org"].text

            # Gliederung ohne Verwalter: an die Material-Verwaltung, gekennzeichnet; ohne sie an die Plattform-Verwaltung;
            # eine Plattform-Verwaltung ohne Namen bekommt nichts – der Artikel steht dann „ohne Empfänger“.
            gc, _ = gliederung(adm, "OG Ohnewart", standard=False)
            c = artikel(app, adm, ids["hms"], gc, "RS-C", faellig=f)
            m = mails()
            kat = m["katalog@example.org"].text
            assert "RS-C" in kat and "OG Ohnewart (1) – kein Materialwart eingetragen, darum an die Material-Verwaltung" \
                in kat, kat
            assert f"Materialwart vergeben: {BASIS}/materialablage/ordner/{gc}?freigaben=materialwart" in kat
            assert "weil du zur Material-Verwaltung gehörst" in kat and "RS-A" not in kat
            assert "weil du diese Ordner verwaltest" not in kat                # nur Rückfall – der Satz entfällt
            assert "Du bekommst diese Mail, weil du diese Ordner verwaltest." in m["wart@example.org"].text
            sql(app, "UPDATE users SET recht_material = 1 WHERE id = ?", (k["katalog_id"],))
            m = mails()
            assert "katalog@example.org" not in m and "an die Plattform-Verwaltung" in m["admin@example.org"].text
            sql(app, "UPDATE users SET name = '' WHERE id = ?", (k["adm_id"],))
            p = planen(app)
            assert "admin@example.org" not in mails(p) and [x.kennung for x in p.ohne_empfaenger] == [c["id"]], p
            sql(app, "UPDATE users SET name = 'Administrator' WHERE id = ?", (k["adm_id"],))
            sql(app, "UPDATE users SET recht_material = 3 WHERE id = ?", (k["katalog_id"],))

            # Plattform-Verwaltung als eingetragener Materialwart (und eine zweite Material-Verwaltung): Die PV bekommt
            # ihre Gliederung ohne Rückfall, die übrige Verwaltung nicht. Ebenso eine MV als Materialwart.
            mv2, mv2_id = konto(app, adm, "mv2@example.org", rechte={"material": 3})
            gd, _ = gliederung(adm, "OG Plattform", standard=False)
            freigeben(adm, gd, k["adm_id"], "verwalten")
            artikel(app, adm, ids["hms"], gd, "RS-D", faellig=f)
            ge, _ = gliederung(adm, "OG Verwaltung", standard=False)
            freigeben(adm, ge, k["katalog_id"], "verwalten")
            artikel(app, adm, ids["hms"], ge, "RS-E", faellig=f)
            m = mails()
            assert "RS-D" in m["admin@example.org"].text and "kein Materialwart" not in m["admin@example.org"].text
            assert "RS-E" in m["katalog@example.org"].text and "RS-D" not in m["katalog@example.org"].text
            assert "RS-D" not in m["mv2@example.org"].text and "RS-E" not in m["mv2@example.org"].text
            assert "RS-C" in m["mv2@example.org"].text and "RS-C" in m["katalog@example.org"].text

            # Befristet: gültiger Verwalter ja, abgelaufener nicht. Kein Mail an Deaktivierte, Konten ohne Namen oder
            # ohne Stufe, Prüfer (auch mit Prüffreigabe), Führungskraft (lesen) – die zugeordnete Person nur mit ihrer
            # eigenen PSA.
            gf, _ = gliederung(adm, "OG Befristet", standard=False)
            wf, wf_id = konto(app, adm, "wart_f@example.org")
            wg, wg_id = konto(app, adm, "wart_g@example.org")
            freigeben(adm, gf, wf_id, "verwalten", bis=T0 + timedelta(days=10))
            freigeben(adm, gf, wg_id, "verwalten", bis=T0 - timedelta(days=1))
            artikel(app, adm, ids["hms"], gf, "RS-F", faellig=f)
            sonder = {}
            for name, spalten in (("deaktiviert", "active = 0"), ("namenlos", "name = ''"), ("stufe0", "recht_material = 0")):
                _, uid = konto(app, adm, f"{name}@example.org")
                freigeben(adm, gid, uid, "verwalten")
                sql(app, f"UPDATE users SET {spalten} WHERE id = ?", (uid,))
                sonder[name] = uid
            freigeben(adm, gid, k["pruefer_id"], "pruefen")
            m = mails()
            assert "RS-F" in m["wart_f@example.org"].text and "wart_g@example.org" not in m
            for adresse in ("deaktiviert@example.org", "namenlos@example.org", "stufe0@example.org", "pruefer@example.org",
                            "nutzer@example.org"):
                assert adresse not in m, adresse
            assert erinnerung_modul().zahlen(m["fuehrung@example.org"]) == (0, 0, 0, 1)

            # Zwei Konten mit derselben Adresse in anderer Schreibung: eine Mail, beide vermerkt.
            _, dopp_id = konto(app, adm, "doppelt@example.org")
            sql(app, "UPDATE users SET email = 'Wart_B@Example.org' WHERE id = ?", (dopp_id,))
            freigeben(adm, gb, dopp_id, "verwalten")
            gleich = [x for x in planen(app).mails if x.adresse.casefold() == "wart_b@example.org"]
            assert len(gleich) == 1 and len(gleich[0].konten) == 2, gleich
            with versand(app), post() as liste:
                r = lauf(app)
            assert len([x for x in liste if x[0].casefold() == "wart_b@example.org"]) == 1, liste
            refs = {z["konto_ref"] for z in log(app) if z["item_id"] == b["id"]}
            assert refs == {ref(app, wb_id), ref(app, dopp_id)}, (refs, r)
    print("Rechteschnitt bestanden.")


# Herkunft: test_material_erinnerung::test_gescheitert
def test_gescheitert():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm = k["adm"]
        e = erinnerung_modul()
        g2, _ = gliederung(adm, "OG Zweite", standard=False)
        w2, w2_id = konto(app, adm, "zweite@example.org", name="Zweite Wartin")
        freigeben(adm, g2, w2_id, "verwalten")
        with uhr(um(T0)), versand(app):
            d = T0 + timedelta(days=7)
            a = artikel(app, k["wart"], ids["hms"], lager, "GS-1", faellig=d)
            artikel(app, w2, ids["hms"], g2, "GS-2", faellig=d)
            with post(scheitert=("wart@example.org",)) as liste:
                r = lauf(app)
            assert r["mails"]["mails"] == 1 and r["mails"]["fehlgeschlagen"] == 1 and len(liste) == 2, r
            assert {z["konto_ref"] for z in log(app)} == {ref(app, w2_id)}
            st = mit(app, e.stand)
            assert st["letzter"]["fehlgeschlagen"] == 1 and "fehlgeschlagen_refs" not in st["letzter"], st
            assert "fehlgeschlagen_an" not in st["letzter"], st
            # Wer die Mail nicht bekam, steht im Mailfehler-Protokoll – mit Gliederung, Rolle und ohne Adresse.
            r = k["katalog"].get("/api/material/start").json
            assert r["erinnerungen"]["letzter"]["fehlgeschlagen"] == 1, r["erinnerungen"]
            mf = r["mailfehler"]
            assert mf["offen"] == 1 and len(mf["zeilen"]) == 1, mf
            z = mf["zeilen"][0]
            assert (z["art"], z["klasse"], z["empfaenger"], z["rolle"], z["folder_id"], z["bezug_art"]) == \
                ("erinnerung", "empfaenger_abgewiesen", "wart", "verwalter", gid, "none"), z
            assert "@" not in z["meldung"] and "[Adresse]" in z["meldung"] and "550 Testablehnung" in z["meldung"], z
            tag(1)
            with post() as liste:
                lauf(app)
            assert [m[0] for m in liste] == ["wart@example.org"] and "GS-1" in liste[0][2]
            assert [(z["item_id"], z["kind"]) for z in log(app) if z["konto_ref"] == ref(app, k["wart_id"])] == \
                [(a["id"], "7_tage")]
            # Nachgeholt: Die gelungene Mail hakt den Fehler des Kontos ab.
            mf = zeilen(app, "SELECT erledigt_von_name FROM mat_mail_fehler")
            assert mf == [{"erledigt_von_name": "nachgeholt"}], mf
            assert k["katalog"].get("/api/material/start").json["mailfehler"] is None

            # versand wirft: zählt als Fehlschlag, der nächste Empfänger bekommt seine Mail.
            tag(2)
            artikel(app, k["wart"], ids["hms"], lager, "GS-3", faellig=T0 + timedelta(days=20))
            artikel(app, w2, ids["hms"], g2, "GS-4", faellig=T0 + timedelta(days=20))
            with post(wirft=("wart@example.org",)) as liste:
                r = lauf(app)
            assert r["mails"]["fehlgeschlagen"] == 1 and r["mails"]["mails"] == 1 and len(liste) == 2, r

            # Ein frisch angelegtes Konto (ohne Kontoverweis) als einzige Material-Verwaltung im Rückfall – seine Mail
            # scheitert: Der Stand nennt es trotzdem mit Namen.
            tag(3)
            neu, neu_id = konto(app, adm, "neu-mv@example.org", name="Neue Verwaltung", rechte={"material": 3})
            sql(app, "UPDATE users SET mat_ref = NULL WHERE id = ?", (neu_id,))
            sql(app, "UPDATE users SET recht_material = 1 WHERE id = ?", (k["katalog_id"],))
            g3, _ = gliederung(adm, "OG Ohnewart", standard=False)
            artikel(app, adm, ids["hms"], g3, "GS-5", faellig=T0 + timedelta(days=10))
            with post(scheitert=("neu-mv@example.org",)):
                r = lauf(app)
            assert mit(app, e.stand)["letzter"]["fehlgeschlagen"] == 1, r
            assert ref(app, neu_id)
            mf = zeilen(app, "SELECT konto_ref, rolle, folder_id FROM mat_mail_fehler WHERE erledigt_at IS NULL")
            assert mf == [{"konto_ref": ref(app, neu_id), "rolle": "verwaltung", "folder_id": g3}], mf
            sql(app, "UPDATE users SET recht_material = 3 WHERE id = ?", (k["katalog_id"],))

            # Während des Versands werden ein Artikel gelöscht und eine Freigabe der Mail entzogen: kein
            # Fremdschlüsselfehler, die übrigen Zeilen stehen im Log, die Mails danach gehen hinaus.
            tag(4)
            weg = artikel(app, k["wart"], ids["hms"], lager, "GS-6", faellig=T0 + timedelta(days=20))
            bleibt = artikel(app, k["wart"], ids["hms"], lager, "GS-7", faellig=T0 + timedelta(days=20))
            _, ext_id = konto(app, adm, "extern@example.org")
            grant = freigeben(adm, gid, ext_id, "lesen", bis=T0 + timedelta(days=20))
            artikel(app, w2, ids["hms"], g2, "GS-8", faellig=T0 + timedelta(days=20))

            # Gelöscht wird vor der ersten Mail – das ist die an extern, den Inhaber der Freigabe.
            def loeschen(adresse):
                if adresse == "extern@example.org":
                    conn = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
                    conn.execute("DELETE FROM mat_item WHERE id = ?", (weg["id"],))
                    conn.execute("DELETE FROM mat_folder_grant WHERE id = ?", (grant,))
                    conn.commit()
                    conn.close()
            ab = letzte_log_id(app)
            with post(bei=loeschen) as liste:
                r = lauf(app)
            reihe = [m for m in liste if m[0] in ("wart@example.org", "zweite@example.org")]
            assert [m[0] for m in reihe] == ["wart@example.org", "zweite@example.org"], liste
            assert liste[0][0] == "extern@example.org", liste
            assert "GS-6" in reihe[0][2] and "extern – lesen bis" in reihe[0][2], reihe[0][2]
            assert r["mails"]["vermerk_fehler"] == 0 and r["mails"]["fehlgeschlagen"] == 0, r
            neu_log = log(app, ab)
            assert bleibt["id"] in {z["item_id"] for z in neu_log} and weg["id"] not in {z["item_id"] for z in neu_log}
            assert not [z for z in neu_log if z["grant_id"]], neu_log

            # Die Pflege scheitert: Der Mailteil läuft trotzdem, der Stand trägt den Fehler.
            tag(5)
            artikel(app, k["wart"], ids["hms"], lager, "GS-9", faellig=T0 + timedelta(days=30))
            alt = e.abgelaufene_eintragen

            def kaputt(_stichtag):
                raise RuntimeError("Testfehler in der Pflege")
            e.abgelaufene_eintragen = kaputt
            try:
                with post() as liste:
                    r = lauf(app)
            finally:
                e.abgelaufene_eintragen = alt
            assert "Testfehler in der Pflege" in r["pflege"]["fehler"] and r["mails"]["mails"] == 1, r
            assert "Testfehler" in mit(app, e.stand)["pflege"]["fehler"]

            # Eine Datenzeile mit unlesbarem Datum: übersprungen und gezählt, die übrigen Mails gehen hinaus; Exit 1.
            tag(6)
            kaputt_a = artikel(app, k["wart"], ids["hms"], lager, "GS-10")
            sql(app, "UPDATE mat_item SET next_due_on = '2026-02-30' WHERE id = ?", (kaputt_a["id"],))
            artikel(app, w2, ids["hms"], g2, "GS-11", faellig=T0 + timedelta(days=30))
            with post() as liste:
                code, text = cli(app)
            assert code == 1 and "1 Datenzeilen ließen sich nicht lesen" in text, text
            assert [m[0] for m in liste] == ["zweite@example.org"], liste
            st = k["katalog"].get("/api/material/start").json["erinnerungen"]
            assert st["letzter"]["fehlerhaft"] == 1 and st["letzter"]["ausloeser"] == "kommandozeile", st
            sql(app, "UPDATE mat_item SET next_due_on = NULL WHERE id = ?", (kaputt_a["id"],))

            # Der Mailteil bricht ganz ab (etwa in der Auswahl): der Fehler steht als letzter.fehler im Stand.
            tag(7)
            alt = e.planen

            def planen_kaputt(_stichtag):
                raise RuntimeError("Testfehler beim Planen")
            e.planen = planen_kaputt
            try:
                r = lauf(app)
            finally:
                e.planen = alt
            st = k["adm"].get("/api/material/start").json["erinnerungen"]
            assert "Testfehler beim Planen" in st["letzter"]["fehler"] and st["letzter"]["tag"] == "2026-11-09", st

        # Versand an, aber kein Mailserver: Es wird nichts versucht, der Pflegeteil läuft, der Stand sagt es.
        with uhr(um(T0 + timedelta(days=8))), versand(app, smtp=""), post() as liste:
            r = lauf(app)
            assert r["mails"] is None and r["pflege"]["tag"] == "2026-11-10" and not liste, r
            st = k["katalog"].get("/api/material/start").json["erinnerungen"]
            assert st["versand"] and not st["smtp"] and st["letzter"]["tag"] == "2026-11-09", st
    print("Fehlschläge bestanden.")


# Herkunft: test_material_erinnerung::test_demo
def test_demo():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm = k["adm"]
        with uhr(um(T0)):
            f = T0 + timedelta(days=5)
            r = adm.post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                                         "model": "Demo Gamma", "material_kind": "metall_hardware",
                                                         "interval_months": 12})
            demo_produkt = r.json["produkt"]["id"]
            sql(app, "UPDATE mat_product SET demo = 1 WHERE id = ?", (demo_produkt,))
            artikel(app, k["wart"], demo_produkt, lager, "DM-1", faellig=f)              # DEMO-Produkt, echter Ordner
            gdemo, _ = gliederung(adm, "DEMO OG Beispiel", standard=False)
            sql(app, "UPDATE mat_folder SET demo = 1 WHERE id = ?", (gdemo,))
            artikel(app, adm, ids["hms"], gdemo, "DM-2", faellig=f)                        # echtes Produkt, DEMO-Ordner
            echt = artikel(app, k["wart"], ids["hms"], lager, "DM-3", faellig=f)
            # Ein DEMO-Konto als einziger Verwalter einer Gliederung, die einzige Material-Verwaltung ein DEMO-Konto:
            # Die Mail geht an die Plattform-Verwaltung.
            gx, _ = gliederung(adm, "OG Demowart", standard=False)
            _, dw_id = konto(app, adm, "demo-wart@example.invalid")
            freigeben(adm, gx, dw_id, "verwalten")
            artikel(app, adm, ids["hms"], gx, "DM-4", faellig=f)
            sql(app, "UPDATE users SET email = 'demo-mv@example.invalid' WHERE id = ?", (k["katalog_id"],))
            # Freigaben an einem DEMO-Ordner und eines DEMO-Kontos laufen ab: keine Ablaufmail.
            _, ext_id = konto(app, adm, "extern@example.org")
            freigeben(adm, gdemo, ext_id, "lesen", bis=T0 + timedelta(days=10))
            freigeben(adm, gid, dw_id, "lesen", bis=T0 + timedelta(days=10))
            p = planen(app)
            adressen = {m.adresse for m in p.mails}
            assert adressen == {"wart@example.org", "admin@example.org"}, adressen
            alle = "\n".join(m.text for m in p.mails)
            assert "DM-1" not in alle and "DM-2" not in alle and "DM-3" in alle and "DM-4" in alle, alle
            assert "Plattform-Verwaltung" in {m.adresse: m for m in p.mails}["admin@example.org"].text
            assert not [x for m in p.mails for x in m.eintraege if x.art == "freigabe"]
            assert p.ausgelassen["demo"] == 2 and not p.ohne_empfaenger, p.ausgelassen
            assert echt["id"] in {x.kennung for m in p.mails for x in m.eintraege}
    print("DEMO bestanden.")


# Herkunft: test_material_erinnerung::test_ordner_aus
def test_ordner_aus():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm, w = k["adm"], k["wart"]
        e = erinnerung_modul()
        regal = ordner_neu(w, lager, "Regal")
        with uhr(um(T0)), versand(app):
            a = artikel(app, w, ids["hms"], regal, "OA-1", faellig=T0 + timedelta(days=20))
            _, ext_id = konto(app, adm, "extern@example.org")
            freigeben(adm, lager, ext_id, "lesen", bis=T0 + timedelta(days=20))
            r = w.put(f"/api/material/ordner/{lager}", json={"reminders_off": True})
            assert r.status_code == 200 and r.json["ordner"]["reminders_off"] is True, r.get_json()
            o = w.get(f"/api/material/ordner/{regal}").json["ordner"]
            assert o["reminders_off"] is False and o["erinnerungen"] == {
                "aus": True, "eigen": False, "geerbt_von": {"id": lager, "pfad": "OG Musterstadt / Lager",
                                                            "sichtbar": True}}, o
            # Wer nur „Regal“ verwaltet, sieht „Lager“ nur als Pfad – ohne Link (sonst 404).
            rw, rw_id = konto(app, adm, "regalwart@example.org")
            freigeben(adm, regal, rw_id, "verwalten")
            o = rw.get(f"/api/material/ordner/{regal}").json["ordner"]
            assert o["erinnerungen"]["geerbt_von"] == {"id": lager, "pfad": "OG Musterstadt / Lager",
                                                       "sichtbar": False}, o
            assert rw.get(f"/api/material/ordner/{lager}").status_code == 404
            sql(app, "DELETE FROM mat_folder_grant WHERE user_id = ?", (rw_id,))     # bekäme sonst unten auch Mails
            o = w.get(f"/api/material/ordner/{lager}").json["ordner"]
            assert o["erinnerungen"] == {"aus": True, "eigen": True, "geerbt_von": None}, o
            journal_e = zeilen(app, "SELECT * FROM mat_audit WHERE entity = 'folder' AND entity_id = ? "
                                    "AND action = 'geaendert' ORDER BY id DESC", (lager,))[0]
            assert json.loads(journal_e["before_json"]) == {"reminders_off": 0}
            assert json.loads(journal_e["after_json"]) == {"reminders_off": 1}
            assert journal_e["user_name"] == "wart"
            # Rechte und Eingaben: lesen 403, fremd 404, Systemordner 409, Unsinn 400.
            assert k["fuehrung"].put(f"/api/material/ordner/{lager}", json={"reminders_off": False}).status_code == 403
            gb, _ = gliederung(adm, "OG Nachbarstadt", standard=False)
            wb, wb_id = konto(app, adm, "wart_b@example.org")
            freigeben(adm, gb, wb_id, "verwalten")
            assert wb.put(f"/api/material/ordner/{lager}", json={"reminders_off": False}).status_code == 404
            assert w.put(f"/api/material/ordner/{system['gesperrt']}", json={"reminders_off": True}).status_code == 409
            r = w.put(f"/api/material/ordner/{lager}", json={"reminders_off": "vielleicht"})
            assert r.status_code == 400 and "Erinnerungsmails aus" in r.json["error"], r.get_json()
            # Nichts zum Artikel, die Ablaufmail der Freigabe geht weiter – auch an ihren Inhaber; der Probelauf nennt
            # den Ordner.
            with post() as liste:
                lauf(app)
            assert [m[0] for m in liste] == ["extern@example.org", "wart@example.org"], liste
            wm = an(liste, "wart@example.org")[0][2]
            assert "OA-1" not in wm and "extern – lesen bis" in wm, wm
            eigen = an(liste, "extern@example.org")[0][2]
            assert "OG Musterstadt / Lager\n  lesen bis 22.11.2026 (in 20 Tagen)\n" in eigen, eigen
            p = mit(app, e.probelauf)
            assert p["ausgelassen"]["ordner_aus"] == [{"id": regal, "pfad": "OG Musterstadt / Lager / Regal",
                                                       "artikel": 1}], p
            # Wieder an: Am nächsten Tag kommt die höchste offene Stufe.
            assert w.put(f"/api/material/ordner/{lager}", json={"reminders_off": "nein"}).status_code == 200
            tag(13)
            with post() as liste:
                lauf(app)
            assert len(liste) == 1 and "OA-1" in liste[0][2], liste
            assert [(z["item_id"], z["kind"]) for z in log(app) if z["item_id"]] == [(a["id"], "7_tage")]
            # Anlegen mit Schalter.
            r = w.post("/api/material/ordner", json={"name": "Keller", "kind": "standort", "parent_id": gid,
                                                     "reminders_off": True})
            assert r.status_code == 201 and r.json["ordner"]["reminders_off"] is True, r.get_json()
    print("Schalter je Ordner bestanden.")


# Herkunft: test_material_erinnerung::test_kontoloeschen
def test_kontoloeschen():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm = k["adm"]
        with uhr(um(T0)), versand(app):
            w2, w2_id = konto(app, adm, "wart2@example.org")
            freigeben(adm, gid, w2_id, "verwalten")
            a = artikel(app, k["wart"], ids["hms"], lager, "KL-1", faellig=T0 + timedelta(days=5))
            b = artikel(app, k["wart"], ids["hms"], lager, "KL-2", faellig=T0 + timedelta(days=5))
            _, ext_id = konto(app, adm, "extern@example.org")
            grant = freigeben(adm, gid, ext_id, "lesen", bis=T0 + timedelta(days=10))
            with post():
                lauf(app)
            r2, rw, re = ref(app, w2_id), ref(app, k["wart_id"]), ref(app, ext_id)
            assert {z["konto_ref"] for z in log(app)} == {r2, rw, re}           # re: der Inhaber der Freigabe
            r = adm.delete(f"/api/admin/users/{w2_id}", headers=H)
            assert r.status_code == 200, r.get_json()
            assert {z["konto_ref"] for z in log(app)} == {rw, re}
            # Löschen eines Artikels und einer Freigabe nimmt ihre Zeilen mit (Fremdschlüssel).
            sql(app, "DELETE FROM mat_item WHERE id = ?", (a["id"],))
            sql(app, "DELETE FROM mat_folder_grant WHERE id = ?", (grant,))
            assert {(z["item_id"], z["grant_id"]) for z in log(app)} == {(b["id"], None)}
    print("Kontolöschen bestanden.")


# --- 3. Freigaben: Ablaufmail, Inhaber, Journal „freigabe_abgelaufen“ ---------------------------------------------------


# Herkunft: test_material_erinnerung::test_freigabe_ablauf
def test_freigabe_ablauf():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm = k["adm"]
        pruef_formulare(k["katalog"], ids)
        with uhr(um(T0)), versand(app):
            ext, ext_id = konto(app, adm, "extern@example.org", name="Erika Extern", mat_pruefer=True,
                                urkundennummer="1012-4799")
            v = T0 + timedelta(days=30)
            grant = freigeben(adm, gid, ext_id, "pruefen", bis=v)
            for s in ("FA-1", "FA-2"):
                a = artikel(app, k["wart"], ids["hms"], lager, s)
                r = starten(ext, a["id"])
                assert r.status_code in (200, 201), r.get_json()
            with post() as liste:
                lauf(app)
            # An die Verwalter des Ankers und – Entscheidung vom 19.10.2026 – an den Inhaber selbst (test_inhaber).
            assert [m[0] for m in liste] == ["extern@example.org", "wart@example.org"], liste
            eigen = an(liste, "extern@example.org")[0]
            assert eigen[1] == "strömis.de – Materialablage: Deine Freigabe läuft ab", eigen[1]
            assert "OG Musterstadt\n  prüfen bis 02.12.2026 (in 30 Tagen) · 2 offene Prüfungen\n" \
                   "  Verlängern kann: wart.\n" in eigen[2], eigen[2]
            assert "Offene Prüfungen schließt du am besten vor dem Ablauf ab" in eigen[2]
            text = an(liste, "wart@example.org")[0][2]
            assert "Erika Extern – prüfen bis 02.12.2026 (in 30 Tagen) · 2 offene Prüfungen" in text, text
            assert f"Verlängern: {BASIS}/materialablage/ordner/{gid}?freigaben=verlaengern" in text
            assert "1 Freigabe läuft ab" in an(liste, "wart@example.org")[0][1]
            # Nur Freigaben: Der Schalter am Ordner hält sie nicht an – die Fußzeile verspricht es auch nicht.
            assert "abschalten" not in text and text.rstrip().endswith(
                "Ablaufende Freigaben melden sich immer – auch in Ordnern mit „Erinnerungsmails aus“."), text
            assert {(z["grant_id"], z["kind"], z["due_on"], z["konto_ref"]) for z in log(app)} == {
                (grant, "freigabe_ablauf", v.isoformat(), ref(app, ext_id)),
                (grant, "freigabe_ablauf", v.isoformat(), ref(app, k["wart_id"]))}
            tag(1)
            with post() as liste:
                lauf(app)
            assert not liste
            # Verlängert auf T + 100: bei T + 70 eine neue Mail.
            sql(app, "UPDATE mat_folder_grant SET valid_until = ? WHERE id = ?",
                ((T0 + timedelta(days=100)).isoformat(), grant))
            tag(69)
            with post() as liste:
                lauf(app)
            assert not liste
            tag(70)
            with post() as liste:
                lauf(app)
            assert [m[0] for m in liste] == ["extern@example.org", "wart@example.org"], liste
            assert all("(in 30 Tagen)" in m[2] for m in liste), liste
            # Dauerhafte Freigaben laufen nicht ab; die eines deaktivierten Kontos und eine Prüffreigabe ohne
            # Qualifikation wirken nicht – keine Mail.
            tag(71)
            _, dauer_id = konto(app, adm, "dauer@example.org")
            freigeben(adm, gid, dauer_id, "lesen")
            _, deakt_id = konto(app, adm, "deaktiviert@example.org")
            freigeben(adm, gid, deakt_id, "lesen", bis=T0 + timedelta(days=80))
            sql(app, "UPDATE users SET active = 0 WHERE id = ?", (deakt_id,))
            _, ohneq_id = konto(app, adm, "ohnequali@example.org")
            freigeben(adm, gid, ohneq_id, "pruefen", bis=T0 + timedelta(days=80))
            with post() as liste:
                lauf(app)
            assert not liste, liste
            # Ist der Inhaber der einzige Verwalter, geht die Mail an die Material-Verwaltung – er kann die eigene nicht
            # verlängern – und an ihn selbst, im Abschnitt „Deine Freigaben“ (nicht als Verwalter).
            tag(72)
            gx, _ = gliederung(adm, "OG Einzelwart", standard=False)
            _, ew_id = konto(app, adm, "einzel@example.org")
            freigeben(adm, gx, ew_id, "verwalten", bis=T0 + timedelta(days=90))
            with post() as liste:
                lauf(app)
            assert [m[0] for m in liste] == ["einzel@example.org", "katalog@example.org"], liste
            eigen = an(liste, "einzel@example.org")[0][2]
            assert "OG Einzelwart\n  verwalten bis 31.01.2027 (in 18 Tagen)\n" \
                   "  Verlängern kann: die Material-Verwaltung.\n" in eigen, eigen
            assert "FREIGABEN, DIE BALD ABLAUFEN\n" not in eigen.replace("DEINE FREIGABEN", ""), eigen
            text = an(liste, "katalog@example.org")[0][2]
            # Ein Materialwart ist eingetragen – nur eben der Inhaber selbst: kein „kein Materialwart eingetragen“, kein
            # „Materialwart vergeben“, aber „Verlängern“.
            assert "OG Einzelwart (1) – nur der Inhaber selbst verwaltet hier, darum an die Material-Verwaltung" in text, text
            assert "einzel – verwalten bis" in text and "kein Materialwart" not in text
            assert f"Verlängern: {BASIS}/materialablage/ordner/{gx}?freigaben=verlaengern" in text
            assert "freigaben=materialwart" not in text, text
            assert "Gruppen mit „nur der Inhaber selbst verwaltet hier“ bekommst du, weil du zur Material-Verwaltung " \
                   "gehörst." in " ".join(text.split()), text
            # Befristetes lesen, daran eine dauerhafte Prüffreigabe mit offenem Entwurf: Mit dem lesen endet auch das
            # Prüfen – die Mail nennt den Entwurf. Ein befristetes lesen ohne dauerhaftes Prüfen nennt keine.
            tag(73)
            p_c, p_id = konto(app, adm, "pruef2@example.org", name="Paul Probe", mat_pruefer=True,
                              urkundennummer="1012-4800")
            freigeben(adm, gid, p_id, "lesen", bis=T0 + timedelta(days=93))
            gp = freigeben(adm, gid, p_id, "pruefen")
            sql(app, "UPDATE mat_folder_grant SET valid_until = NULL WHERE id = ?", (gp,))
            a = artikel(app, k["wart"], ids["hms"], lager, "FA-3")
            assert starten(p_c, a["id"]).status_code in (200, 201)
            _, l_id = konto(app, adm, "leser@example.org", name="Lena Leser")
            freigeben(adm, gid, l_id, "lesen", bis=T0 + timedelta(days=95))
            with post() as liste:
                lauf(app)
            text = an(liste, "wart@example.org")[0][2]
            assert "Paul Probe – lesen bis 03.02.2027 (in 20 Tagen) · 1 offene Prüfung\n" in text, text
            assert "Lena Leser – lesen bis 05.02.2027 (in 22 Tagen)\n" in text, text
    print("Ablaufmail für Freigaben bestanden.")


# Herkunft: test_material_erinnerung::test_inhaber
def test_inhaber():
    """Entscheidung vom 19.10.2026: Der Inhaber einer ablaufenden befristeten Freigabe bekommt sie selbst – im Abschnitt
    „Deine Freigaben“, zusätzlich zu den Verwaltern des Ankers, nach denselben Regeln, einmal je Freigabe und Enddatum
    (eigener Vermerk), nach Verlängern neu; nie als Verwalter, nie DEMO, nie ohne Adresse; „Erinnerungsmails aus“ hält
    sie nicht an. Er sieht nur, was „Meine Freigaben“ zeigt."""
    from dataclasses import replace
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm = k["adm"]
        e = erinnerung_modul()
        url = "/api/material/erinnerungen/probelauf"
        with uhr(um(T0)), versand(app):
            _, max_id = konto(app, adm, "max@example.org", name="Max Muster")
            freigeben(adm, gid, max_id, "verwalten")
            erika, erika_id = konto(app, adm, "erika@example.org", name="Erika Extern")
            g_erika = freigeben(adm, lager, erika_id, "lesen", bis=T0 + timedelta(days=20))
            # Wilma verwaltet „Lager“ selbst befristet: Sie ist Verwalterin für Erikas Freigabe und Inhaberin ihrer
            # eigenen – die steht in ihrer Mail nur einmal, unter „Deine Freigaben“.
            _, wilma_id = konto(app, adm, "wilma@example.org", name="Wilma Wartin")
            g_wilma = freigeben(adm, lager, wilma_id, "verwalten", bis=T0 + timedelta(days=25))
            _, demo_id = konto(app, adm, "demo-gast@example.invalid", name="DEMO-Gast")      # DEMO-Konto
            g_demo = freigeben(adm, lager, demo_id, "lesen", bis=T0 + timedelta(days=15))
            _, otto_id = konto(app, adm, "otto@example.org", name="Otto Ohnepost")
            g_otto = freigeben(adm, lager, otto_id, "lesen", bis=T0 + timedelta(days=18))
            sql(app, "UPDATE users SET email = '' WHERE id = ?", (otto_id,))                  # ohne Adresse
            sql(app, "UPDATE mat_folder SET reminders_off = 1 WHERE id = ?", (lager,))      # hält Freigaben nicht an

            # Probelauf: die Mails der Inhaber mit eigener Zahl, ohne Adressen; DEMO nur mit demo=1.
            p = k["katalog"].get(url).json
            namen = {m["name"]: m for m in p["mails"]}
            assert set(namen) == {"Erika Extern", "Max Muster", "wart", "Wilma Wartin"}, namen
            zahl = {n: (m["artikel"], m["freigaben"], m["eigene"]) for n, m in namen.items()}
            assert zahl == {"Erika Extern": (0, 0, 1), "Max Muster": (0, 3, 0), "wart": (0, 3, 0),
                            "Wilma Wartin": (0, 2, 1)}, zahl
            assert p["ausgelassen"]["demo_freigaben"] == 1 and "@" not in json.dumps(p, ensure_ascii=False), p
            p = k["katalog"].get(url + "?demo=1").json
            gast = next(m for m in p["mails"] if m["name"] == "DEMO-Gast")
            assert gast["demo"] is True and gast["eigene"] == 1 and gast["betreff"].startswith("[DEMO] "), gast
            code, text = cli(app, "--trocken")
            assert code == 0, text
            assert "An: Erika Extern <erika@example.org> (0 Artikel, 0 Freigaben, 1 eigene Freigabe)" in text, text
            assert "An: Wilma Wartin <wilma@example.org> (0 Artikel, 2 Freigaben, 1 eigene Freigabe)" in text, text
            assert "demo-gast@" not in text and "Otto Ohnepost <" not in text, text

            with post() as liste:
                erg = lauf(app)
            assert [m[0] for m in liste] == ["erika@example.org", "max@example.org", "wart@example.org",
                                             "wilma@example.org"], [m[0] for m in liste]
            assert erg["mails"]["mails"] == 4 and erg["mails"]["fehlgeschlagen"] == 0, erg
            betreff, text = an(liste, "erika@example.org")[0][1:]
            assert betreff == "strömis.de – Materialablage: Deine Freigabe läuft ab", betreff
            assert text == (
                "Hallo Erika Extern,\n\n"
                "hier steht, welche deiner Freigaben in der Materialablage bald ablaufen (Stand 02.11.2026) und wer sie "
                "verlängern kann.\n\n"
                "DEINE FREIGABEN, DIE BALD ABLAUFEN\n\n"
                "OG Musterstadt / Lager\n"
                "  lesen bis 22.11.2026 (in 20 Tagen)\n"
                "  Verlängern kann: Max Muster, wart oder Wilma Wartin.\n\n"
                f"Deine Freigaben im Überblick („Meine Freigaben“): {BASIS}/materialablage\n\n"
                "Du bekommst diese Mail, weil es deine eigenen Freigaben sind – einmal je Freigabe und "
                "Enddatum.\n"), text
            # Nicht mehr, als „Meine Freigaben“ ihr zeigt: dieselben Verwalter, dasselbe Ende, derselbe Pfad.
            meine = erika.get("/api/material/freigaben/meine").json["freigaben"]
            assert [(f["ordner"]["pfad"], f["recht"], f["bis"], f["verwalter"]) for f in meine] == [
                ("OG Musterstadt / Lager", "lesen", (T0 + timedelta(days=20)).isoformat(),
                 ["Max Muster", "wart", "Wilma Wartin"])], meine
            # Wilma: ihre eigene Freigabe nur unter „Deine Freigaben“, Erikas und Ottos als Verwalterin.
            betreff, text = an(liste, "wilma@example.org")[0][1:]
            assert betreff == "strömis.de – Materialablage: Deine Freigabe läuft ab, außerdem 2 Freigaben laufen ab", betreff
            assert "DEINE FREIGABEN, DIE BALD ABLAUFEN\n\nOG Musterstadt / Lager\n  verwalten bis 27.11.2026 " \
                   "(in 25 Tagen)\n  Verlängern kann: Max Muster oder wart.\n" in text, text
            assert "Wilma Wartin –" not in text and text.count("verwalten bis 27.11.2026") == 1, text
            assert "  Otto Ohnepost – lesen bis 20.11.2026 (in 18 Tagen)\n  Erika Extern – lesen bis" in text, text
            assert text.index("DEINE FREIGABEN") < text.index("\nFREIGABEN, DIE BALD ABLAUFEN"), text
            assert text.rstrip().endswith("Du bekommst diese Mail, weil du diese Ordner verwaltest. „Deine Freigaben“ "
                                          "bekommst du, weil es deine eigenen sind. Ablaufende Freigaben melden sich "
                                          "immer – auch in Ordnern mit „Erinnerungsmails aus“."), text
            # Max und der Materialwart bekommen alle drei als Verwalter, keinen Abschnitt „Deine Freigaben“.
            for adr in ("max@example.org", "wart@example.org"):
                t = an(liste, adr)[0][2]
                assert "DEINE FREIGABEN" not in t and all(f"{n} – " in t for n in ("Erika Extern", "Wilma Wartin",
                                                                                    "Otto Ohnepost")), t
            alle = "\n".join(m[2] for m in liste)
            assert "DEMO" not in alle and "Deine Freigaben" not in an(liste, "max@example.org")[0][2], alle
            # Log: der Inhaber mit eigenem Vermerk, je Freigabe und Enddatum einmal; DEMO und ohne Adresse nie.
            vermerkt = {}
            for z in log(app):
                vermerkt.setdefault(z["grant_id"], set()).add(z["konto_ref"])
            r = {n: ref(app, u) for n, u in (("erika", erika_id), ("max", max_id), ("wart", k["wart_id"]),
                                             ("wilma", wilma_id))}
            assert vermerkt == {g_erika: {r["erika"], r["max"], r["wart"], r["wilma"]},
                                g_wilma: {r["max"], r["wart"], r["wilma"]},
                                g_otto: {r["max"], r["wart"], r["wilma"]}}, vermerkt
            assert g_demo not in vermerkt and ref(app, demo_id) is None and ref(app, otto_id) is None

            # Am nächsten Tag nichts; nach Verlängern kommt sie 30 Tage vor dem neuen Ende wieder – auch an Erika.
            tag(1)
            with post() as liste:
                lauf(app)
            assert not liste, liste
            sql(app, "UPDATE mat_folder_grant SET valid_until = ? WHERE id = ?",
                ((T0 + timedelta(days=60)).isoformat(), g_erika))
            tag(29)
            with post() as liste:
                lauf(app)
            assert not liste, liste
            tag(30)
            with post() as liste:
                lauf(app)
            assert [m[0] for m in liste] == ["erika@example.org", "max@example.org", "wart@example.org"], liste
            assert "  lesen bis 01.01.2027 (in 30 Tagen)\n  Verlängern kann: Max Muster oder wart.\n" in liste[0][2]
            assert [z["due_on"] for z in log(app) if z["grant_id"] == g_erika and z["konto_ref"] == r["erika"]] == [
                (T0 + timedelta(days=20)).isoformat(), (T0 + timedelta(days=60)).isoformat()]

        # Zwei Konten mit derselben Adresse (Groß/klein), das eine Inhaber, das andere Verwalter: Die Freigabe steht
        # in der einen Mail nur unter „Deine Freigaben“ und zählt nur dort.
        with app.app_context():
            f = e.Eintrag("freigabe", 999, "freigabe_ablauf", "2026-11-22", lager,
                          {"name": "Erika Extern", "recht": "lesen", "bis": "2026-11-22", "tage": 20, "inhaber": 1,
                           "offen": 0})
            m = e.Mail(konten=[], adresse="erika@example.org", name="Erika Extern",
                       eintraege=[f, replace(f, inhaber=True, daten=dict(f.daten, verlaengern=["wart"]))])
            betreff, text = e.mailtext(m, T0)
            assert e.zahlen(m) == (0, 0, 1, 0) and betreff.endswith("Materialablage: Deine Freigabe läuft ab"), betreff
            assert "Erika Extern – lesen" not in text and "  Verlängern kann: wart.\n" in text, text
    # Die Zeile je Mail im Probelauf („1 eigene Freigabe“) prüft test_mat_antrag_browser.py::test_browser
    # (erinnerungen).
    print("Inhaber bestanden.")


# Herkunft: test_material_erinnerung::test_freigabe_abgelaufen_journal
def test_freigabe_abgelaufen_journal():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm = k["adm"]

        def abgelaufen():
            return zeilen(app, "SELECT * FROM mat_audit WHERE action = 'freigabe_abgelaufen' ORDER BY id")
        with uhr(um(T0)):
            _, ext_id = konto(app, adm, "extern@example.org", name="Erika Extern")
            gestern = T0 - timedelta(days=1)
            grant = freigeben(adm, lager, ext_id, "lesen", bis=gestern)
            r = lauf(app)                                   # Versand aus: der Pflegeteil läuft trotzdem
            assert r["pflege"]["abgelaufen"] == 1 and r["mails"] is None, r
            e1 = abgelaufen()
            assert len(e1) == 1 and e1[0]["entity_id"] == lager and e1[0]["user_name"] == "Tageslauf"
            assert json.loads(e1[0]["after_json"]) == {"freigabe": grant, "konto": {"ref": ref(app, ext_id)},
                                                       "recht": "lesen", "bis": gestern.isoformat()}
            assert e1[0]["before_json"] is None and e1[0]["user_id"] is None
            tag(1)
            assert lauf(app)["pflege"]["abgelaufen"] == 0
            # Verlängert nach dem Ablauf, wieder abgelaufen: ein zweiter Eintrag.
            sql(app, "UPDATE mat_folder_grant SET valid_until = ? WHERE id = ?", ((T0 + timedelta(days=3)).isoformat(),
                                                                                 grant))
            tag(2)
            assert lauf(app)["pflege"]["abgelaufen"] == 0
            tag(4)
            assert lauf(app)["pflege"]["abgelaufen"] == 1 and len(abgelaufen()) == 2
            # Sichtbarkeit: Verlauf der Freigaben für den Verwalter, nicht im Ordnerjournal der Führungskraft.
            v = k["wart"].get(f"/api/material/ordner/{lager}/freigaben").json["verlauf"]
            ab = [x for x in v if x["aktion"] == "freigabe_abgelaufen"]
            assert len(ab) == 2 and ab[0]["konto"] == "Erika Extern" and ab[0]["wer"] == "Tageslauf", ab
            assert ab[0]["recht"] == "lesen" and ab[0]["bis"] == (T0 + timedelta(days=3)).isoformat()
            j = k["wart"].get(f"/api/material/ordner/{lager}").json["ordner"]["journal"]
            assert any(x["action"] == "freigabe_abgelaufen" for x in j)
            j = k["fuehrung"].get(f"/api/material/ordner/{lager}").json["ordner"]["journal"]
            assert not any(x["action"] == "freigabe_abgelaufen" for x in j), j
            # Gelöscht und mit derselben Kennung neu erteilt (kein AUTOINCREMENT): Bei ihrem Ablauf ein eigener Eintrag.
            sql(app, "DELETE FROM mat_folder_grant WHERE id = ?", (grant,))
            with app.app_context():
                from app import db
                from app.material.services import journal
                neu = db.execute("INSERT INTO mat_folder_grant (id, folder_id, user_id, permission, valid_until, "
                                 "created_at) VALUES (?,?,?,?,?,?)", (grant, lager, ext_id, "lesen",
                                                                      (T0 + timedelta(days=3)).isoformat(), db.now()))
                journal.eintragen("folder", lager, "freigabe_erteilt", None,
                                  {"freigabe": neu, "konto": journal.konto_ref(ext_id), "recht": "lesen",
                                   "bis": (T0 + timedelta(days=3)).isoformat()}, name="Test")
            assert neu == grant
            tag(5)
            assert lauf(app)["pflege"]["abgelaufen"] == 1 and len(abgelaufen()) == 3
    print("Journal freigabe_abgelaufen bestanden.")


# --- 4. Mailtext und Probelauf ------------------------------------------------------------------------------------------


# Herkunft: test_material_erinnerung::test_mailtext
def test_mailtext():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        w = k["wart"]
        with uhr(um(T0)), versand(app):
            fahrzeug = ordner_neu(w, gid, "Fahrzeug 1", kind="fahrzeug")
            artikel(app, w, ids["hms"], fahrzeug, "MT-1", faellig=T0 + timedelta(days=30), neu=True)
            artikel(app, w, ids["hms"], lager, "MT-2", faellig=T0 - timedelta(days=10))
            artikel(app, w, ids["hms"], lager, "MT-3", faellig=T0 + timedelta(days=5))
            artikel(app, w, ids["gurt"], lager, "MT-4", faellig=T0 + timedelta(days=200), lebensende=T0 + timedelta(days=88))
            artikel(app, w, ids["gurt"], lager, "MT-5", faellig=T0 + timedelta(days=200), lebensende=T0 - timedelta(days=3))
            artikel(app, w, ids["gurt"], lager, "MT-6", faellig=T0 + timedelta(days=6), lebensende=T0 + timedelta(days=60))
            p = planen(app)
            m = {x.adresse: x for x in p.mails}["wart@example.org"]
            assert m.betreff == ("strömis.de – Materialablage: 1 überfällig, 1 Lebensdauer erreicht, 2 in 7 Tagen fällig, "
                                 "1 in 30 Tagen fällig, 2 erreichen bald das Lebensende"), m.betreff
            t = m.text
            assert t.startswith("Hallo wart,\n\nhier steht nur, was seit der letzten Erinnerung neu fällig ist"), t
            assert f"Alles Fällige: {BASIS}/materialablage/pruefungen" in t
            assert t.index("OG Musterstadt / Fahrzeug 1 (1)") < t.index("OG Musterstadt / Lager (5)"), t
            assert "MT-5" in t and ("Lebensdauer erreicht seit 30.10.2026 – prüfen lassen („aussondern empfohlen“), "
                                    "danach sondert der Materialwart aus") in t, t
            assert "Lebensende am 30.01.2027 (in 89 Tagen)" not in t and "Lebensende am 29.01.2027 (in 88 Tagen)" in t
            assert "fällig am 08.11.2026 (in 6 Tagen) · Lebensende am 01.01.2027 (in 60 Tagen)" in t, t
            assert "überfällig – fällig war der 23.10.2026" in t
            zeilen_lager = t.split("OG Musterstadt / Lager (5)\n")[1].split("\n\n")[0].splitlines()
            assert [z.split("SN ")[1].split()[0] for z in zeilen_lager[:5]] == ["MT-2", "MT-5", "MT-3", "MT-6", "MT-4"], \
                zeilen_lager
            links = [z for z in t.splitlines() if "http" in z]
            assert links and all(f"{BASIS}/materialablage/" in z for z in links), links
            assert t.endswith("Für einen Ordner abschalten: Ordner → Bearbeiten → „Erinnerungsmails aus“.\n"), t
            assert "@" not in t, t
            # Steuerzeichen im Namen der Seite: der Betreff bleibt eine Zeile.
            app.config["SITE_NAME"] = "strömis .de\n"
            p = planen(app)
            betreff = p.mails[0].betreff
            assert "\n" not in betreff and " " not in betreff and betreff.startswith("strömis .de – Materialablage:")
            app.config["SITE_NAME"] = "strömis.de"

            with post():
                lauf(app)                                        # die Artikel oben sind damit gemeldet
            # 120 fällige Artikel in drei Ordnern: 100 Zeilen, jede Gruppe mit Pfad, Zahl und Link, der Rest gezählt –
            # vermerkt werden alle.
            tag(1)
            gross, _ = gliederung(k["adm"], "OG Großlager")
            o = [ordner_neu(k["adm"], gross, n) for n in ("A-Halle", "B-Halle", "C-Halle")]
            for fid, n, v in zip(o, (50, 40, 30), ("A", "B", "C")):
                viele(app, ids["hms"], fid, n, T0 + timedelta(days=4 + ord(v) - 65), f"V{v}")
            zaehler = []

            def gezaehlt():
                with app.app_context():
                    from app import db
                    from app.material import services
                    n = [0]
                    db.get_db().set_trace_callback(lambda _s: n.__setitem__(0, n[0] + 1))
                    p = erinnerung_modul().planen(services.heute())
                    db.get_db().set_trace_callback(None)
                    zaehler.append(n[0])
                    return p
            p = gezaehlt()
            m = {x.adresse: x for x in p.mails}["wart@example.org"]
            t = m.text
            zeilen_a = [z for z in t.splitlines() if z.startswith("  V")]
            assert len(zeilen_a) == 100, len(zeilen_a)
            for name, n in (("A-Halle", 50), ("B-Halle", 40), ("C-Halle", 30)):
                assert f"OG Großlager / {name} ({n})" in t, name
            for fid in o:
                assert f"Ordner: {BASIS}/materialablage/ordner/{fid}" in t
            assert "… und 20 weitere in diesem Ordner" in t and "… und 0 weitere" not in t, t
            assert t.index("OG Großlager / A-Halle") < t.index("OG Großlager / B-Halle") < t.index("OG Großlager / C-Halle")
            # Dringlichkeit: A und B (früher fällig) ganz, C nur zu 10 Zeilen.
            assert len([z for z in zeilen_a if z.startswith("  VC")]) == 10
            viele(app, ids["hms"], o[0], 60, T0 + timedelta(days=4), "VD")
            gezaehlt()
            assert zaehler[1] == zaehler[0] and zaehler[0] < 80, zaehler
            sql(app, "DELETE FROM mat_item WHERE serial_no LIKE 'VD-%'")
            with post():
                lauf(app)
            assert len({z["item_id"] for z in log(app) if z["konto_ref"] == ref(app, k["wart_id"])}) >= 120
            # Artikel und Freigaben in einer Mail: Abschalten gilt nur für die Artikel.
            _, f_id = konto(app, k["adm"], "fuss@example.org", name="Fritz Fuss")
            freigeben(k["adm"], gid, f_id, "lesen", bis=T0 + timedelta(days=20))
            artikel(app, w, ids["hms"], lager, "MT-9", faellig=T0 + timedelta(days=12))
            t = {x.adresse: x for x in planen(app).mails}["wart@example.org"].text
            assert "MT-9" in t and "Fritz Fuss – lesen bis" in t, t
            assert t.endswith("Für einen Ordner abschalten: Ordner → Bearbeiten → „Erinnerungsmails aus“. Ablaufende "
                              "Freigaben melden sich weiter.\n"), t
    print("Mailtext bestanden.")


# Herkunft: test_material_erinnerung::test_demo_probelauf
def test_demo_probelauf():
    """Probelauf mit DEMO (nur Ansicht): Ohne demo zeigt er nichts aus DEMO, mit demo=1 DEMO-Artikel, -Freigaben und
    -Konten wie echte, mit DEMO-Kennzeichen. Verschicken und Vermerken lehnen einen solchen Plan ab; Tageslauf und
    Kommandozeile ohne --trocken lassen DEMO weiter aus."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm = k["adm"]
        url = "/api/material/erinnerungen/probelauf"
        with uhr(um(T0)):
            f = T0 + timedelta(days=5)
            r = adm.post("/api/material/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                                         "model": "Demo Gamma", "material_kind": "metall_hardware",
                                                         "interval_months": 12})
            demo_produkt = r.json["produkt"]["id"]
            sql(app, "UPDATE mat_product SET demo = 1 WHERE id = ?", (demo_produkt,))
            dm1 = artikel(app, k["wart"], demo_produkt, lager, "DM-1", faellig=f)        # DEMO-Produkt, echter Ordner
            gdemo, _ = gliederung(adm, "DEMO OG Beispiel", standard=False)
            sql(app, "UPDATE mat_folder SET demo = 1 WHERE id = ?", (gdemo,))
            dm2 = artikel(app, adm, ids["hms"], gdemo, "DM-2", faellig=f)                  # echtes Produkt, DEMO-Ordner
            artikel(app, k["wart"], ids["hms"], lager, "DM-3", faellig=f)                  # echt
            _, dw_id = konto(app, adm, "demo-wart@example.invalid")                        # DEMO-Materialwart
            freigeben(adm, gdemo, dw_id, "verwalten")
            _, ext_id = konto(app, adm, "extern@example.org")
            demo_freigabe = freigeben(adm, gdemo, ext_id, "lesen", bis=T0 + timedelta(days=10))   # DEMO-Freigabe
            gc, _ = gliederung(adm, "OG Ohnewart", standard=False)
            artikel(app, adm, ids["hms"], gc, "DM-5", faellig=f)                           # echt, Rückfall

            def tabellen():
                return [zeilen(app, f"SELECT * FROM {t} ORDER BY rowid") for t in ("mat_reminder_log", "mat_audit",
                                                                                   "mat_meta")] + \
                    [zeilen(app, "SELECT id, mat_ref FROM users ORDER BY id")]
            vorher = tabellen()

            # Ohne demo: nichts aus DEMO, aber gezählt – das Kästchen der Oberfläche hängt daran.
            p = k["katalog"].get(url).json
            assert p["demo"] is False and all(m["demo"] is False for m in p["mails"]), p
            alle = "\n".join(m["text"] for m in p["mails"])
            assert "DM-1" not in alle and "DM-2" not in alle and "DEMO" not in alle and "DM-3" in alle, alle
            assert p["ausgelassen"]["demo"] == 2 and p["ausgelassen"]["demo_freigaben"] == 1, p["ausgelassen"]
            assert {m["name"] for m in p["mails"]} == {"wart", "katalog"}
            assert k["katalog"].get(url + "?demo=0").json == p

            # Mit demo=1: DEMO-Artikel, die DEMO-Freigabe und der DEMO-Materialwart als Empfänger – gekennzeichnet.
            for c in (k["katalog"], adm):
                assert c.get(url + "?demo=1").status_code == 200
            for c in (k["wart"], k["nutzer"]):
                assert c.get(url + "?demo=1").status_code == 403
            assert k["katalog"].get(url + "?demo=vielleicht").status_code == 400
            p = k["katalog"].get(url + "?demo=1").json
            assert tabellen() == vorher                                         # schreibt nichts
            assert p["demo"] is True and p["ausgelassen"]["demo"] == 0 and p["ausgelassen"]["demo_freigaben"] == 0, p
            assert "@" not in json.dumps(p, ensure_ascii=False)
            namen = {m["name"]: m for m in p["mails"]}
            assert set(namen) == {"wart", "katalog", "demo-wart", "extern"}, namen
            # Der Inhaber der DEMO-Freigabe bekommt seine eigene – im Probelauf, gekennzeichnet (test_inhaber).
            x = namen["extern"]
            assert x["demo"] is True and (x["artikel"], x["freigaben"], x["eigene"], x["psa"]) == (0, 0, 1, 0), x
            assert x["betreff"] == "[DEMO] strömis.de – Materialablage: Deine Freigabe läuft ab", x["betreff"]
            assert "DEINE FREIGABEN, DIE BALD ABLAUFEN" in x["text"] and "Verlängern kann: demo-wart." in x["text"], x
            assert "  lesen bis 12.11.2026 (in 10 Tagen) · DEMO\n" in x["text"], x["text"]
            w, d, kv = namen["wart"], namen["demo-wart"], namen["katalog"]
            assert w["demo"] is True and w["artikel"] == 2 and w["betreff"].startswith("[DEMO] "), w
            assert w["text"].startswith("DEMO – geht nie hinaus."), w["text"]
            zeile_dm1 = next(z for z in w["text"].splitlines() if "DM-1" in z)
            zeile_dm3 = next(z for z in w["text"].splitlines() if "DM-3" in z)
            assert zeile_dm1.endswith(" · DEMO") and "DEMO" not in zeile_dm3, (zeile_dm1, zeile_dm3)
            assert d["demo"] is True and d["artikel"] == 1 and d["freigaben"] == 1, d
            assert "DM-2" in d["text"] and "extern – lesen bis" in d["text"] and "DEMO OG Beispiel (1)" in d["text"], d
            assert "kein Materialwart" not in d["text"]                         # DEMO-Wart zählt wie ein echter
            assert kv["demo"] is False and "DEMO" not in kv["text"] + kv["betreff"] and "DM-5" in kv["text"], kv

            # Strukturell: Ein Plan mit DEMO geht nie hinaus und wird nie vermerkt.
            e = erinnerung_modul()
            with post() as liste:
                with app.app_context():
                    plan = e.planen(T0, demo=True)
                    assert plan.nur_ansicht and any(m.demo for m in plan.mails)
                    for versuch in (lambda: e.verschicken(plan), lambda: e.vermerken(plan.mails[0])):
                        try:
                            versuch()
                            raise AssertionError("Plan mit DEMO wurde angenommen")
                        except ValueError as exc:
                            assert "nur zur Ansicht" in str(exc)
                    # Auch eine einzelne DEMO-Mail in einem sonst echten Plan hält verschicken an.
                    echt = e.planen(T0)
                    assert not echt.nur_ansicht and not any(m.demo for m in echt.mails)
                    echt.mails.append(next(m for m in plan.mails if m.demo))
                    try:
                        e.verschicken(echt)
                        raise AssertionError("DEMO-Mail wurde angenommen")
                    except ValueError:
                        pass
                    assert e.planen(T0, demo=1).nur_ansicht is False       # nur ein echtes True
                assert liste == []
            assert tabellen() == vorher

            # Kommandozeile: --demo nur mit --trocken; --trocken --demo zeigt dasselbe mit Adressen.
            code, text = cli(app, "--demo")
            assert code == 2 and "--demo nur mit --trocken" in text, text
            with versand(app):
                code, text = cli(app, "--demo", "--erneut")
                assert code == 2, text
            code, text = cli(app, "--trocken")
            assert code == 0 and "DM-2" not in text and "demo-wart@" not in text, text
            assert "Ausgelassen: 2 DEMO-Artikel; 1 DEMO-Freigabe" in text and "remind --trocken --demo" in text, text
            code, text = cli(app, "--trocken", "--demo")
            assert code == 0 and "DEMO-Bestand einbezogen" in text, text
            assert "An: demo-wart <demo-wart@example.invalid>" in text and "[DEMO – geht nie hinaus]" in text, text
            assert "An: extern <extern@example.org> (0 Artikel, 0 Freigaben, 1 eigene Freigabe)  [DEMO" in text, text
            assert "DM-1" in text and "DM-2" in text and "Ausgelassen" not in text, text
            assert tabellen() == vorher

            # Der echte Lauf lässt DEMO weiter aus: keine DEMO-Zeile in Mail, Log und Stand.
            with versand(app), post() as liste:
                erg = lauf(app)
            assert erg["mails"]["mails"] == 2 and erg["mails"]["ausgelassen"]["demo"] == 2, erg
            assert {m[0] for m in liste} == {"wart@example.org", "katalog@example.org"}, [m[0] for m in liste]
            assert ref(app, ext_id) is None                                     # der Inhaber der DEMO-Freigabe: nie
            text = "\n".join(m[2] for m in liste)
            assert "DM-1" not in text and "DM-2" not in text and "DEMO" not in text, text
            gemahnt = log(app)
            assert gemahnt and not {r["item_id"] for r in gemahnt} & {dm1["id"], dm2["id"]}, gemahnt
            assert demo_freigabe not in {r["grant_id"] for r in gemahnt}
            assert ref(app, dw_id) is None                                      # kein Kontoverweis für DEMO
    # Die Oberfläche (Kästchen nur bei ausgelassenem oder einbezogenem DEMO, Umschalten, ein Knopf) prüft
    # test_mat_antrag_browser.py::test_browser (erinnerungen).
    print("DEMO im Probelauf bestanden.")


# Herkunft: test_material_erinnerung::test_routen
def test_routen():
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        adm = k["adm"]
        url = "/api/material/erinnerungen/probelauf"
        with uhr(um(T0)):
            assert app.test_client().get(url).status_code == 401
            for c, code in ((k["katalog"], 200), (adm, 200), (k["wart"], 403), (k["fuehrung"], 403), (k["nutzer"], 403)):
                assert c.get(url).status_code == code, (c, code)
            artikel(app, k["wart"], ids["hms"], lager, "RT-1", faellig=T0 + timedelta(days=5))
            artikel(app, k["wart"], ids["hms"], lager, "RT-2", faellig=T0 + timedelta(days=31))   # morgen 30_tage
            gc, _ = gliederung(adm, "OG Ohnewart", standard=False)
            artikel(app, adm, ids["hms"], gc, "RT-3", faellig=T0 + timedelta(days=5))
            aus = ordner_neu(k["wart"], gid, "Fahrzeug 1", kind="fahrzeug")
            artikel(app, k["wart"], ids["hms"], aus, "RT-4", faellig=T0 + timedelta(days=5))
            assert k["wart"].put(f"/api/material/ordner/{aus}", json={"reminders_off": True}).status_code == 200

            def tabellen():
                return [zeilen(app, f"SELECT * FROM {t} ORDER BY rowid") for t in ("mat_reminder_log", "mat_audit",
                                                                                   "mat_meta")] + \
                    [zeilen(app, "SELECT id, mat_ref FROM users ORDER BY id")]
            vorher = tabellen()
            p = k["katalog"].get(url).json
            assert tabellen() == vorher
            assert p["stichtag"] == T0.isoformat() and p["morgen"] is False and p["letzter"] is None, p
            assert p["versand"] is False and p["gesperrt"] is False and p["smtp"] is False
            namen = {m["name"]: m for m in p["mails"]}
            assert set(namen) == {"wart", "katalog"}, namen
            assert namen["wart"]["artikel"] == 1 and "RT-1" in namen["wart"]["text"] and namen["wart"]["gliederung"] == ""
            assert "kein Materialwart eingetragen" in namen["katalog"]["text"]
            assert p["ausgelassen"] == {"ordner_aus": [{"id": aus, "pfad": "OG Musterstadt / Fahrzeug 1", "artikel": 1}],
                                        "demo": 0, "demo_freigaben": 0}, p["ausgelassen"]
            assert p["demo"] is False
            assert "@" not in json.dumps(p, ensure_ascii=False)
            # Nach dem Mailteil: der Probelauf zeigt morgen – mit dem heutigen Log und der Zeile zum letzten Lauf.
            with versand(app), post():
                lauf(app)
                assert k["katalog"].get(url).json["smtp"] is True
            p = k["katalog"].get(url).json
            assert p["stichtag"] == (T0 + timedelta(days=1)).isoformat() and p["morgen"] is True, p
            assert p["letzter"]["mails"] == 2 and p["letzter"]["fehlgeschlagen"] == 0, p["letzter"]
            assert [m["name"] for m in p["mails"]] == ["wart"] and "RT-2" in p["mails"][0]["text"], p["mails"]
            assert "RT-1" not in p["mails"][0]["text"]
            # Ohne Empfänger (keine Material-Verwaltung, Plattform-Verwaltung ohne Namen): Ordner mit Zahl.
            artikel(app, adm, ids["hms"], gc, "RT-5", faellig=T0 + timedelta(days=12))
            sql(app, "UPDATE users SET recht_material = 1 WHERE id = ?", (k["katalog_id"],))
            sql(app, "UPDATE users SET name = '' WHERE id = ?", (k["adm_id"],))
            p = mit(app, erinnerung_modul().probelauf)
            sql(app, "UPDATE users SET name = 'Administrator' WHERE id = ?", (k["adm_id"],))
            sql(app, "UPDATE users SET recht_material = 3 WHERE id = ?", (k["katalog_id"],))
            assert p["ohne_empfaenger"] == [{"ordner": "OG Ohnewart", "artikel": 2, "freigaben": 0}], p["ohne_empfaenger"]
            # /start: der Laufstand nur für Material- und Plattform-Verwaltung.
            assert k["katalog"].get("/api/material/start").json["erinnerungen"]["letzter"]["mails"] == 2
            assert adm.get("/api/material/start").json["erinnerungen"]["startzeit"] == "06:00"
            for c in (k["wart"], k["fuehrung"]):
                assert c.get("/api/material/start").json["erinnerungen"] is None
            o = k["wart"].get(f"/api/material/ordner/{lager}").json["ordner"]
            assert o["erinnerungen"] == {"aus": False, "eigen": False, "geerbt_von": None} and o["reminders_off"] is False
    print("Routen bestanden.")


# --- 5. „Deine PSA“ (Phase 3 · L1) --------------------------------------------------------------------------------------


# Herkunft: test_material_erinnerung::test_psa_stufen
def test_psa_stufen():
    """Person ohne Stufe: 30 Tage vorher „DEINE PSA“ (Log 30_tage), kein 7-Tage-Schritt, überfällig einmal, Lebensende
    in 80 Tagen einmal; liegt die Fälligkeit beim ersten Lauf schon in 3 Tagen, kommt sie als 30_tage."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            _, pid = psa_person(app, k["adm"])
            a = artikel(app, k["wart"], ids["hms"], lager, "PS-1", faellig=T0 + timedelta(days=25))
            g = artikel(app, k["wart"], ids["gurt"], lager, "PS-2", faellig=T0 + timedelta(days=200),
                        lebensende=T0 + timedelta(days=80))
            for iid in (a["id"], g["id"]):
                zuordnen_sql(app, iid, pid)
            with versand(app), post() as liste:
                lauf(app)
            m = an(liste, "person@example.org")
            assert len(m) == 1 and "DEINE PSA" in m[0][2] and "PS-1" in m[0][2] and "PS-2" in m[0][2], liste
            assert sorted(psa_log(app, pid)) == sorted([(a["id"], "30_tage"), (g["id"], "lebensdauer")])
            for n, soll in ((20, []), (26, [(a["id"], "faellig")]), (27, [])):
                tag(n)
                vorher = len(psa_log(app, pid))
                with versand(app), post() as liste:
                    lauf(app)
                assert psa_log(app, pid)[vorher:] == soll, (n, psa_log(app, pid))
                assert bool(an(liste, "person@example.org")) == bool(soll), (n, liste)
            assert an(liste, "wart@example.org") == []                     # (die Verwaltermail kam am Tag 26)
        with uhr(um(T0 + timedelta(days=40))):
            b = artikel(app, k["wart"], ids["hms"], lager, "PS-3", faellig=T0 + timedelta(days=43))
            zuordnen_sql(app, b["id"], pid)
            p = planen(app)
            assert [(e.kennung, e.stufe, e.psa) for e in psa_mail(p).eintraege] == [(b["id"], "30_tage", True)]
            assert "in 3 Tagen" in psa_mail(p).text
    print("PSA: Stufen bestanden.")


# Herkunft: test_material_erinnerung::test_psa_doppelrolle
def test_psa_doppelrolle():
    """Ein Materialwart mit eigener PSA im verwalteten Ordner: unter ARTIKEL wie bisher (auch 7_tage), nicht unter
    „Deine PSA“; verliert er danach die Verwalterrolle, kommt die gemeldete Stufe nicht noch einmal als PSA."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            a = artikel(app, k["wart"], ids["hms"], lager, "DR-1", faellig=T0 + timedelta(days=25))
            zuordnen_sql(app, a["id"], k["wart_id"])
            for n, stufe_ in ((0, "30_tage"), (18, "7_tage")):
                tag(n)
                with versand(app), post() as liste:
                    lauf(app)
                m = an(liste, "wart@example.org")
                assert len(m) == 1 and "DR-1" in m[0][2] and "DEINE PSA" not in m[0][2], liste
                assert "\nARTIKEL\n" in m[0][2] and psa_log(app, k["wart_id"])[-1] == (a["id"], stufe_)
            assert psa_log(app, k["wart_id"]) == [(a["id"], "30_tage"), (a["id"], "7_tage")]
            sql(app, "DELETE FROM mat_folder_grant WHERE user_id = ? AND permission = 'verwalten'", (k["wart_id"],))
            tag(19)
            p = planen(app)
            assert psa_mail(p, "wart@example.org") is None, [m.adresse for m in p.mails]
    print("PSA: Doppelrolle bestanden.")


# Herkunft: test_material_erinnerung::test_psa_obergrenze
def test_psa_obergrenze():
    """60 fällige zugeordnete Artikel: 50 Zeilen und „… und 10 weitere – alle unter Meine PSA“, alle 60 vermerkt;
    „Meine PSA“ mit 210 Zuordnungen: 200 Karten, gesamt 210."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            c, pid = psa_person(app, k["adm"])
            viele(app, ids["hms"], lager, 60, T0 + timedelta(days=10), "OB")
            sql(app, "UPDATE mat_item SET assigned_user_id = ? WHERE serial_no LIKE 'OB-%'", (pid,))
            with versand(app), post() as liste:
                erg = lauf(app)
            text = an(liste, "person@example.org")[0][2]
            assert text.count("    zur Prüfung fällig am") == 50, text
            assert "  … und 10 weitere – alle unter Meine PSA" in text
            assert len(psa_log(app, pid)) == 60 and erg["mails"]["psa"] == 60, erg
            viele(app, ids["hms"], lager, 150, T0 + timedelta(days=100), "OC")
            sql(app, "UPDATE mat_item SET assigned_user_id = ? WHERE serial_no LIKE 'OC-%'", (pid,))
            d = c.get("/api/material/meine-psa").json
            assert len(d["artikel"]) == 200 and d["gesamt"] == 210, (len(d["artikel"]), d["gesamt"])
    print("PSA: Obergrenze bestanden.")


# Herkunft: test_material_erinnerung::test_psa_abmeldung
def test_psa_abmeldung():
    """Abbestellt (mat_psa_mails = 0): kein Abschnitt „Deine PSA“; als Verwalter weiter unter ARTIKEL."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            _, pid = psa_person(app, k["adm"])
            a = artikel(app, k["wart"], ids["hms"], lager, "AB-1", faellig=T0 + timedelta(days=10))
            b = artikel(app, k["wart"], ids["hms"], lager, "AB-2", faellig=T0 + timedelta(days=10))
            zuordnen_sql(app, a["id"], pid)
            zuordnen_sql(app, b["id"], k["wart_id"])
            sql(app, "UPDATE users SET mat_psa_mails = 0 WHERE id IN (?, ?)", (pid, k["wart_id"]))
            p = planen(app)
            assert psa_mail(p) is None
            w = psa_mail(p, "wart@example.org")
            assert "AB-1" in w.text and "AB-2" in w.text and "DEINE PSA" not in w.text
    print("PSA: Abmeldung bestanden.")


# Herkunft: test_material_erinnerung::test_psa_zulaessig
def test_psa_zulaessig():
    """Ohne Adresse, mit DEMO-Adresse, deaktiviert, ohne Namen: nichts; ohne Stufe: ja."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            leute = {}
            for n, spalten in enumerate(("email = ''", "email = 'x@demo.invalid'", "active = 0", "name = ''", None)):
                _, uid = psa_person(app, k["adm"], f"p{n}@example.org", name=f"Person {n}")
                a = artikel(app, k["wart"], ids["hms"], lager, f"ZL-{n}", faellig=T0 + timedelta(days=10))
                zuordnen_sql(app, a["id"], uid)
                if spalten:
                    sql(app, f"UPDATE users SET {spalten} WHERE id = ?", (uid,))
                leute[n] = uid
            p = planen(app)
            psa = [m for m in p.mails if any(e.psa for e in m.eintraege)]
            assert [m.adresse for m in psa] == ["p4@example.org"], [m.adresse for m in psa]
            assert len(p.mails) == 2                                         # p4 und der Materialwart
    print("PSA: Zulässigkeit bestanden.")


# Herkunft: test_material_erinnerung::test_psa_auswahl
def test_psa_auswahl():
    """Ordner mit „Erinnerungsmails aus“ (geerbt): seit E2 B (26.10.2026) trotzdem „Deine PSA“; gesperrt (auch durch
    eine Mangelmeldung): nichts;
    DEMO-Artikel an eine DEMO-Einsatzkraft nur im Probelauf mit DEMO, gekennzeichnet."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            _, pid = psa_person(app, k["adm"])
            unter = ordner_neu(k["wart"], lager, "Fach")
            a = artikel(app, k["wart"], ids["hms"], unter, "AW-1", faellig=T0 + timedelta(days=10))
            b = artikel(app, k["wart"], ids["hms"], lager, "AW-2", faellig=T0 + timedelta(days=10))
            for iid in (a["id"], b["id"]):
                zuordnen_sql(app, iid, pid)
            sql(app, "UPDATE mat_folder SET reminders_off = 1 WHERE id = ?", (lager,))
            m = psa_mail(planen(app))
            assert m and sorted(e.kennung for e in m.eintraege) == sorted([a["id"], b["id"]]), m
            sql(app, "UPDATE mat_folder SET reminders_off = 0 WHERE id = ?", (lager,))
            sql(app, "UPDATE mat_item SET lock_state = 'gesperrt' WHERE id IN (?, ?)", (a["id"], b["id"]))
            assert psa_mail(planen(app)) is None
            gdemo, _ = gliederung(k["adm"], "DEMO OG Platzhalter", standard=False)
            sql(app, "UPDATE mat_folder SET demo = 1 WHERE id = ?", (gdemo,))
            d = artikel(app, k["adm"], ids["hms"], gdemo, "AW-D", faellig=T0 + timedelta(days=10))
            _, kraft = psa_person(app, k["adm"], "einsatzkraft@beispiel.invalid", name="DEMO-Einsatzkraft")
            zuordnen_sql(app, d["id"], kraft)
            assert psa_mail(planen(app), "einsatzkraft@beispiel.invalid") is None
            with app.app_context():
                p = erinnerung_modul().planen(T0, demo=True)
            m = psa_mail(p, "einsatzkraft@beispiel.invalid")
            assert m and m.demo and "AW-D" in m.text and m.betreff.startswith("[DEMO] "), m
            assert "DEINE PSA" in m.text and "· DEMO" in m.text
    print("PSA: Auswahl bestanden.")


# Herkunft: test_material_feinschliff::test_e2_psa_trotz_ordner_aus
def test_psa_trotz_ordner_aus():
    """E2 B: In einem Ordner mit „Erinnerungsmails aus“ bekommen die Verwalter keine Sammelmail, die zugeordnete Person
    aber „Deine PSA“ – auch wenn sie den Ordner selbst verwaltet; abbestellt (Profil) bekommt sie nichts. Der Ordner zählt
    weiter als ausgelassen; ein nicht zugeordneter Artikel dort bleibt ganz still."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            _, pid = psa_person(app, k["adm"])
            a = artikel(app, k["wart"], ids["hms"], lager, "AUS-1", faellig=T0 + timedelta(days=10))
            b = artikel(app, k["wart"], ids["hms"], lager, "AUS-2", faellig=T0 + timedelta(days=10))
            c = artikel(app, k["wart"], ids["hms"], lager, "AUS-3", faellig=T0 + timedelta(days=10))
            zuordnen_sql(app, a["id"], pid)
            zuordnen_sql(app, b["id"], k["wart_id"])                 # der Materialwart trägt selbst ein Teil
            assert k["wart"].put(f"/api/material/ordner/{lager}", json={"reminders_off": True}).status_code == 200
            p = planen(app)
            person = psa_mail(p)
            assert person and [(e.kennung, e.psa) for e in person.eintraege] == [(a["id"], True)], person
            assert "DEINE PSA" in person.text and "AUS-1" in person.text
            wart = psa_mail(p, "wart@example.org")
            assert wart and [(e.kennung, e.psa) for e in wart.eintraege] == [(b["id"], True)], wart
            assert "\nARTIKEL\n" not in wart.text and "AUS-2" in wart.text and "AUS-3" not in wart.text
            assert all("AUS-3" not in m.text for m in p.mails)
            assert all(e.kennung != c["id"] for e in p.ohne_empfaenger)
            assert [(o["id"], o["artikel"]) for o in p.ausgelassen["ordner_aus"]] == [(lager, 3)], p.ausgelassen
            # Der Tageslauf verschickt und vermerkt sie wie jede „Deine PSA“ – einmal je Stufe.
            with versand(app), post() as liste:
                lauf(app)
            assert len(an(liste, "person@example.org")) == 1 and psa_log(app, pid) == [(a["id"], "30_tage")]
            assert len(an(liste, "wart@example.org")) == 1 and "\nARTIKEL\n" not in an(liste, "wart@example.org")[0][2]
            with versand(app), post() as liste:
                lauf(app)
            assert an(liste, "person@example.org") == []
            # Abbestellt: nichts, auch nicht als Verwalter (der Ordner ist ja aus).
            sql(app, "UPDATE users SET mat_psa_mails = 0 WHERE id = ?", (k["wart_id"],))
            sql(app, "DELETE FROM mat_reminder_log")
            p = planen(app)
            assert psa_mail(p, "wart@example.org") is None and psa_mail(p) is not None
            # Schalter wieder an: wie vorher – Verwalter unter ARTIKEL, Person unter „Deine PSA“.
            assert k["wart"].put(f"/api/material/ordner/{lager}", json={"reminders_off": False}).status_code == 200
            p = planen(app)
            assert "AUS-3" in psa_mail(p, "wart@example.org").text and psa_mail(p).eintraege[0].psa
            assert p.ausgelassen["ordner_aus"] == []
    print("E2 B bestanden.")


# Herkunft: test_material_erinnerung::test_psa_mailtext
def test_psa_mailtext():
    """Ganzer Text und Betreff (nur PSA); gemischt mit Artikeln und mit eigenen Freigaben; Links der reinen PSA-Mail nur
    „Meine PSA“ und Profil."""
    import re
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            _, pid = psa_person(app, k["adm"])
            a = artikel(app, k["wart"], ids["hms"], lager, "MT-1", faellig=T0 - timedelta(days=1))
            b = artikel(app, k["wart"], ids["hms"], lager, "MT-2", faellig=T0 + timedelta(days=12), neu=True)
            for x in (a, b):
                zuordnen_sql(app, x["id"], pid)
            m = psa_mail(planen(app))
            inv = {r["id"]: r["inventory_no"] for r in zeilen(app, "SELECT id, inventory_no FROM mat_item")}
            assert m.betreff == "strömis.de – Deine PSA: 1 überfällig, 1 in 30 Tagen fällig", m.betreff
            soll = (
                "Hallo Person Platzhalter,\n\n"
                "hier steht, was an der Ausrüstung, die dir persönlich zugeordnet ist, ansteht (Stand 02.11.2026). "
                "Jede Erinnerung kommt nur einmal.\n\n"
                "DEINE PSA\n\n"
                f"  {inv[a['id']]}  Testwerk HMS Beta, SN MT-1\n"
                "    Prüfung überfällig – fällig war der 01.11.2026. Nicht verwenden, bis sie geprüft ist.\n"
                f"  {inv[b['id']]}  Testwerk HMS Beta, SN MT-2\n"
                "    zur Prüfung fällig am 14.11.2026 (in 12 Tagen) – bitte rechtzeitig deinem Materialwart geben.\n"
                "    Die Eingangsprüfung steht noch aus.\n\n"
                f"Deine PSA im Überblick: {BASIS}/materialablage/meine-psa\n\n"
                "Du bekommst diese Mail, weil dir diese Ausrüstung in der Materialablage zugeordnet ist. Abbestellen: "
                f"Profil → „Erinnerungen zu meiner PSA“ ({BASIS}/profil).\n")
            assert m.text == soll, m.text
            assert set(re.findall(r"https://\S+?(?=[)\s])", m.text)) == {f"{BASIS}/materialablage/meine-psa", f"{BASIS}/profil"}
            # Gemischt: Verwalterin in Gliederung A, eigene PSA in B (dort verwaltet sie nicht).
            _, mid = konto(app, k["adm"], "misch@example.org", name="Misch Platzhalter")
            freigeben(k["adm"], gid, mid, "verwalten")
            gb, _ = gliederung(k["adm"], "OG Nachbarstadt", standard=False)
            c = artikel(app, k["adm"], ids["hms"], gb, "MT-3", faellig=T0 - timedelta(days=2))
            zuordnen_sql(app, c["id"], mid)
            m = psa_mail(planen(app), "misch@example.org")
            assert m.betreff == "strömis.de – Materialablage: Deine PSA (1 überfällig), außerdem 1 überfällig, " \
                               "1 in 30 Tagen fällig", m.betreff
            assert m.text.index("DEINE PSA") < m.text.index("\nARTIKEL\n") and "MT-3" in m.text
            assert "„Deine PSA“ bekommst du, weil dir diese Ausrüstung zugeordnet ist (abbestellen im Profil)." in m.text
            assert erinnerung_modul().zahlen(m) == (2, 0, 0, 1)
            # Mit einer eigenen ablaufenden Freigabe.
            freigeben(k["adm"], gb, mid, "lesen", bis=T0 + timedelta(days=10))
            m = psa_mail(planen(app), "misch@example.org")
            assert m.betreff.startswith("strömis.de – Materialablage: Deine PSA (1 überfällig), Deine Freigabe läuft ab, "
                                        "außerdem "), m.betreff
            assert m.text.index("DEINE PSA") < m.text.index("DEINE FREIGABEN") < m.text.index("\nARTIKEL\n")
    print("PSA: Mailtext bestanden.")


# Herkunft: test_material_erinnerung::test_psa_probelauf
def test_psa_probelauf():
    """Probelauf: mails[].psa; remind --trocken „(0 Artikel, 0 Freigaben, 2 PSA)“; echter Lauf „davon 2 PSA“ und
    Laufstand mit psa."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            _, pid = psa_person(app, k["adm"])
            for n in (1, 2):
                a = artikel(app, k["wart"], ids["hms"], lager, f"PL-{n}", faellig=T0 + timedelta(days=10))
                zuordnen_sql(app, a["id"], pid)
            p = k["katalog"].get("/api/material/erinnerungen/probelauf").json
            x = next(m for m in p["mails"] if m["name"] == "Person Platzhalter")
            assert (x["artikel"], x["freigaben"], x["eigene"], x["psa"]) == (0, 0, 0, 2), x
            w = next(m for m in p["mails"] if m["name"] == "wart")
            assert (w["artikel"], w["psa"]) == (2, 0), w
            code, text = cli(app, "--trocken")
            assert code == 0 and "An: Person Platzhalter <person@example.org> (0 Artikel, 0 Freigaben, 2 PSA)" in text
            assert "An: wart <wart@example.org> (2 Artikel, 0 Freigaben)\n" in text, text
            with versand(app), post():
                code, text = cli(app)
            assert code == 0 and "Mails: 2 verschickt (2 Artikel, davon 2 PSA, 0 Freigaben)" in text, text
            stand = json.loads(zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'tageslauf_stand'")[0]["wert"])
            assert stand["letzter"]["psa"] == 2 and stand["letzter"]["artikel"] == 2, stand
    print("PSA: Probelauf bestanden.")


# Herkunft: test_material_erinnerung::test_psa_kontoloeschen
def test_psa_kontoloeschen():
    """Die Log-Zeilen aus „Deine PSA“ gehen mit dem Konto."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = erinnerung_welt(tmp)
        with uhr(um(T0)):
            _, pid = psa_person(app, k["adm"])
            a = artikel(app, k["wart"], ids["hms"], lager, "KL-1", faellig=T0 + timedelta(days=10))
            zuordnen_sql(app, a["id"], pid)
            with versand(app), post():
                lauf(app)
            r = ref(app, pid)
            assert psa_log(app, pid) == [(a["id"], "30_tage")]
            assert k["adm"].delete(f"/api/admin/users/{pid}", headers=H).status_code == 200
            assert not [z for z in log(app) if z["konto_ref"] == r]
    print("PSA: Kontolöschen bestanden.")


# --- 6. Mailprotokoll: Versand-Wrapper und Kasten „Mailversand“ (Phase 4 · L1) ------------------------------------------


# Herkunft: test_material_mailprotokoll::test_reinigung
def test_mailfehler_reinigung():
    """Drei Fehlerbilder – abgewiesene Adresse, Ausnahme mit Adresse im Text, Verbindungsfehler mit Host und Port – und
    eine abgelehnte Anmeldung: Keine Zeile trägt ein „@“ oder den Mailserver; Klasse, Bezug, Rolle, Gliederung und
    Kontoverweis stimmen; Betreff und Meldung sind gekürzt (160/300)."""
    with tempfile.TemporaryDirectory() as tmp:
        t = mailprotokoll_welt(tmp)
        app, wart = t.app, t.k["wart_id"]
        an = "Wart@Example.org"
        antworten = {
            "abgewiesen": lambda a, b, x: (False, ABGEWIESEN.format(an=a)),
            "verbindung": lambda a, b, x: (False, VERBINDUNG),
            "anmeldung": lambda a, b, x: (False, ANMELDUNG),
        }

        def wirft(a, b, x):
            raise RuntimeError(f"Timeout beim Senden an {a.lower()} über {SMTP}:587 (Umschlag <noreply@example.org>)")
        antworten["ausnahme"] = wirft
        lang = "Betreff " + "x" * 200
        for name, antwort in antworten.items():
            with MailErsatz(antwort) as liste:
                ok = mail_senden(app, an, lang, "Text", art="mangel", konto_id=wart, rolle="verwalter", bezug_art="report",
                            bezug_id=7, folder_id=t.a)
            assert ok is False and len(liste) == 1, (name, liste)
        rows = mailfehler_zeilen(app)
        assert [r["klasse"] for r in rows] == ["empfaenger_abgewiesen", "verbindung", "anmeldung", "ausnahme"], rows
        for r in rows:
            assert "@" not in r["meldung"] and SMTP not in r["meldung"] and "example" not in r["meldung"].lower(), r
            assert (r["art"], r["bezug_art"], r["bezug_id"], r["folder_id"], r["rolle"]) == ("mangel", "report", 7, t.a,
                                                                                            "verwalter"), r
            assert r["konto_ref"] == konto_ref(app, wart) and r["erledigt_at"] is None and len(r["betreff"]) == 160, r
        assert rows[0]["meldung"] == "Der Mailserver hat den Empfänger abgewiesen – [Adresse]: 550 <[Adresse]> User unknown"
        assert rows[1]["meldung"] == "Keine Verbindung zum Mailserver [Mailserver]: [Errno 111] Connection refused"
        assert rows[2]["meldung"].startswith("Anmeldung am Mailserver abgelehnt ([Mailserver]): (535")
        assert rows[3]["meldung"] == ("Ausnahme beim Versand: Timeout beim Senden an [Adresse] über [Mailserver] "
                                      "(Umschlag [Adresse])"), rows[3]
        # Überlange Serverantwort: 300 Zeichen, auch wenn die Adresse erst am Ende stünde.
        with MailErsatz(lambda a, b, x: (False, "Der Mailserver hat abgelehnt: " + "y" * 400 + f" {a}")):
            mail_senden(app, an, "B", "T", art="mangel", konto_id=wart, rolle="verwalter", bezug_art="report", bezug_id=7,
                   folder_id=t.a)
        r = mailfehler_zeilen(app)[-1]
        assert len(r["meldung"]) == 300 and "@" not in r["meldung"] and r["klasse"] == "abgelehnt", r
        # Befund B1 der Sicherheitsprüfung: der Anmeldename in der 535-Antwort (Exim „set_id=…“, ohne „@“) wird ersetzt –
        # als ganzes Wort, ohne Rücksicht auf die Schreibweise; Wörter, die ihn nur enthalten, bleiben.
        app.config["SMTP_USER"] = "smtp-login-xyz"
        with MailErsatz(lambda a, b, x: (False, f"Anmeldung am Mailserver abgelehnt ({SMTP}:587): (535, b'Incorrect "
                                            "authentication data (set_id=SMTP-Login-XYZ)') smtp-login-xyz2")):
            mail_senden(app, an, "B", "T", art="mangel", konto_id=wart, rolle="verwalter", bezug_art="report", bezug_id=7,
                   folder_id=t.a)
        r = mailfehler_zeilen(app)[-1]
        assert r["meldung"] == ("Anmeldung am Mailserver abgelehnt ([Mailserver]): (535, b'Incorrect authentication "
                                "data (set_id=[Anmeldename])') smtp-login-xyz2"), r["meldung"]
        with app.app_context():
            assert mailprotokoll_modul().reinigen("Username smtp-login-xyz and password not accepted") == \
                "Username [Anmeldename] and password not accepted"
        # Ein Anmeldename mit „@“ ist eine Adresse und fällt ebenso.
        app.config["SMTP_USER"] = "Login@Example.org"
        with app.app_context():
            assert mailprotokoll_modul().reinigen("535 set_id=login@example.org") == "535 set_id=[Anmeldename]"
        app.config["SMTP_USER"] = ""
        # Befund B2: Der Betreff läuft durch dieselbe Reinigung (Rückruf-Titel ist freier Text).
        with MailErsatz(lambda a, b, x: (False, VERBINDUNG)):
            mail_senden(app, an, f"Rückruf: Produkt – Kontakt {an.lower()}, <info@example.org> über {SMTP}", "T",
                   art="rueckruf", konto_id=wart, rolle="verwalter", bezug_art="recall", bezug_id=3, folder_id=t.a)
        r = mailfehler_zeilen(app)[-1]
        assert r["betreff"] == "Rückruf: Produkt – Kontakt [Adresse], [Adresse] über [Mailserver]", r["betreff"]
        n = len(mailfehler_zeilen(app))
        # Eine Zeile mit „@“ – in der Meldung oder im Betreff – nimmt die Tabelle nicht an (Netz hinter der Reinigung).
        with app.app_context():
            from app import db
            try:
                db.execute("INSERT INTO mat_mail_fehler (art, klasse, bezug_art, folder_id, konto_ref, rolle, betreff, "
                           "meldung, created_at) VALUES ('mangel', 'verbindung', 'none', NULL, 'abc', 'verwalter', "
                           "'an x@y', 'm', 't')")
                raise AssertionError("Betreff mit @ angenommen")
            except sqlite3.IntegrityError:
                pass
        with app.app_context():
            from app import db
            try:
                db.execute("INSERT INTO mat_mail_fehler (art, klasse, bezug_art, folder_id, konto_ref, rolle, betreff, "
                           "meldung, created_at) VALUES ('mangel', 'verbindung', 'none', NULL, 'abc', 'verwalter', 'b', "
                           "'an x@y', 't')")
                raise AssertionError("Zeile mit @ angenommen")
            except sqlite3.IntegrityError:
                pass
        # Erfolg: keine Zeile, Rückgabe True, nichts geloggt als Fehler.
        with MailErsatz() as liste, logzeilen(app) as log:
            assert mail_senden(app, an, art="mangel", konto_id=wart, rolle="pruefer", bezug_art="report", bezug_id=7,
                          folder_id=t.a) is True
        assert len(liste) == 1 and len(mailfehler_zeilen(app)) == n and not log, (liste, log)
        # Unbekannte Art oder Rolle: Programmfehler, laut.
        for kw in ({"art": "sms", "rolle": "verwalter"}, {"art": "mangel", "rolle": "chef"},
                   {"art": "mangel", "rolle": "verwalter", "bezug_art": "x"}):
            try:
                mail_senden(app, an, konto_id=wart, **kw)
                raise AssertionError(kw)
            except ValueError:
                pass
    print("Reinigung bestanden.")


# Herkunft: test_material_mailprotokoll::test_ausnahme_und_gesperrte_tabelle
def test_mailfehler_ausnahme_und_gesperrte_tabelle():
    """Eine zweite Verbindung hält die Schreibsperre (BEGIN IMMEDIATE): Die Protokollzeile der ersten, gescheiterten Mail
    lässt sich nicht schreiben – nur eine Logzeile, senden wirft nicht, und die zweite Mail geht trotzdem hinaus. Nach dem
    Ende der Sperre schreibt der nächste Fehlschlag wieder. senden innerhalb einer Transaktion: Logzeile, keine Zeile."""
    with tempfile.TemporaryDirectory() as tmp:
        t = mailprotokoll_welt(tmp)
        app, wart = t.app, t.k["wart_id"]
        sperre = sqlite3.connect(os.path.join(tmp, "stroemis.db"))
        sperre.execute("BEGIN IMMEDIATE")
        try:
            with MailErsatz(lambda a, b, x: (a != "eins@example.org", "Keine Verbindung zum Mailserver x:1: zu")) as liste, \
                    logzeilen(app) as log, app.app_context():
                from app import db
                db.get_db().execute("PRAGMA busy_timeout = 300")       # nicht 15 s auf die Sperre warten
                erg = [mailprotokoll_modul().senden(a, "B", "T", art="rueckruf", konto_id=wart, rolle="verwalter", bezug_art="recall",
                                      bezug_id=1, folder_id={t.a}) for a in ("eins@example.org", "zwei@example.org")]
            assert erg == [False, True] and [m[0] for m in liste] == ["eins@example.org", "zwei@example.org"], (erg, liste)
            assert any("Zeile zu rueckruf" in z and "nicht geschrieben" in z for z in log), log
        finally:
            sperre.rollback()
            sperre.close()
        assert mailfehler_zeilen(app) == []
        with MailErsatz(lambda a, b, x: (False, "Keine Verbindung zum Mailserver x:1: zu")):
            assert mail_senden(app, "eins@example.org", art="rueckruf", konto_id=wart, rolle="verwalter", bezug_art="recall",
                          bezug_id=1, folder_id={t.a}) is False
        assert [(r["klasse"], r["folder_id"]) for r in mailfehler_zeilen(app)] == [("verbindung", t.a)]
        # Innerhalb einer Transaktion: Versand ja, Zeile nein (Logzeile).
        with MailErsatz(lambda a, b, x: (False, "Keine Verbindung zum Mailserver x:1: zu")), logzeilen(app) as log, \
                app.app_context():
            from app import db
            with db.transaction():
                assert mailprotokoll_modul().senden("drei@example.org", "B", "T", art="mangel", konto_id=wart, rolle="verwalter",
                                      bezug_art="report", bezug_id=1, folder_id=t.a) is False
        assert any("innerhalb einer Transaktion" in z for z in log), log
        assert len(mailfehler_zeilen(app)) == 1
        # Ein Konto, das es nicht (mehr) gibt: keine Zeile, Logzeile.
        with MailErsatz(lambda a, b, x: (False, "Keine Verbindung zum Mailserver x:1: zu")), logzeilen(app) as log:
            assert mail_senden(app, "vier@example.org", art="mangel", konto_id=999999, rolle="verwalter", bezug_art="report",
                          bezug_id=1, folder_id=t.a) is False
        assert any("kein Konto 999999" in z for z in log) and len(mailfehler_zeilen(app)) == 1, log
        # Ein Ordner, den es nicht mehr gibt: Zeile ohne Gliederung.
        with MailErsatz(lambda a, b, x: (False, "Keine Verbindung zum Mailserver x:1: zu")):
            mail_senden(app, "fuenf@example.org", art="mangel", konto_id=wart, rolle="verwalter", bezug_art="report",
                   bezug_id=1, folder_id=999999)
        assert mailfehler_zeilen(app)[-1]["folder_id"] is None
    print("Ausnahmepfad und gesperrte Tabelle bestanden.")


# Herkunft: test_material_mailprotokoll::test_stille
def test_mail_stille():
    """Je Mailart: ohne Mailserver, unter der Umgebungssperre (Variable und …-dev) und an eine DEMO-Adresse bzw. für einen
    DEMO-Gegenstand kein Versand, keine Zeile, Rückgabe False – nur eine Logzeile mit Grund. Über die Dienste: Rückruf-
    und Produktmeldungs-Mails bleiben unter der Sperre jetzt ebenfalls still (Entscheidung Nr. 6)."""
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        t = mailprotokoll_welt(tmp)
        app, wart = t.app, t.k["wart_id"]
        faelle = [("kein Mailserver", {}, False, "wart@example.org", False),
                  ("Umgebungssperre", {"MATERIAL_ERINNERUNGEN_SPERRE": "1"}, True, "wart@example.org", False),
                  ("Umgebungssperre", {"STROEMIS_NAME": "stroemis-dev"}, True, "wart@example.org", False),
                  ("DEMO-Adresse", {}, True, "demo@beispiel.invalid", False),
                  ("DEMO-Artikel", {}, True, "wart@example.org", True)]
        for art in models.MAILARTEN:
            for grund, umg, mailserver, an, demo in faelle:
                with umwelt(**umg), MailErsatz(mailserver=mailserver) as liste, logzeilen(app) as log:
                    ok = mail_senden(app, an, "Testbetreff still", "Testtext still", art=art, konto_id=wart, rolle="verwalter",
                                demo=demo)
                assert ok is False and not liste and not mailfehler_zeilen(app), (art, grund, liste)
                assert any(f"Mail nicht verschickt ({grund})" in z and "Testbetreff still" in z and "Testtext still" in z
                           for z in log), (art, grund, log)
        # Rückruf über den Dienst unter der Sperre: kein Versand, mat_recall zählt die Mails als nicht hinausgegangen.
        with umwelt(MATERIAL_ERINNERUNGEN_SPERRE="1"):
            post, alt = post_abfangen()
            try:
                r = rueckruf_anlegen(t.k["katalog"], t.ids["hms"], title="Still")
            finally:
                post_zurueck(alt)
            assert r.status_code == 201 and r.json["empfaenger"] >= 1, r.get_json()
            assert post == [] and not mailfehler_zeilen(app)
            z = zeilen(app, "SELECT mail_count, mail_failed FROM mat_recall WHERE id = ?", (r.json["rueckruf"]["id"],))[0]
            assert z["mail_count"] == 0 and z["mail_failed"] >= 1, z
            # Produktmeldung ebenso.
            from app.material.services import meldung
            alt = meldung.HINTERGRUND
            meldung.HINTERGRUND = lambda f, *a: f(*a)
            try:
                with MailErsatz() as liste, logzeilen(app) as log:
                    r = t.wart_a.post("/api/material/meldungen", json={"manufacturer": "Stillwerk", "model": "Modell still",
                                                                       "folder_id": t.lager_a})
            finally:
                meldung.HINTERGRUND = alt
            assert r.status_code == 201 and liste == [] and not mailfehler_zeilen(app), (r.get_json(), liste)
            assert any("Produktmeldung: Mail nicht verschickt (Umgebungssperre)" in z for z in log), log
    print("Stille bestanden.")


# Herkunft: test_material_mailprotokoll::test_sicht_und_erledigt
def test_mailfehler_sicht_und_erledigt():
    """Vier Zeilen: A/verwalter, A/verwaltung, B/verwalter, ohne Gliederung (Erinnerung an die Verwaltung). Die
    Material-Verwaltung sieht alle vier, wart_a nur A/verwalter, wart_b nur B/verwalter, fuehrung (liest) nichts (kein
    Block). Erledigt: eigene Zeile 200 und idempotent, fremde und unbekannte 404; „Alle erledigt“ trifft nur die eigene
    Sicht (Leser 403). Ohne Mailserver: Dauerhinweis nur für die Verwaltung."""
    with tempfile.TemporaryDirectory() as tmp:
        t = mailprotokoll_welt(tmp)
        app, k = t.app, t.k
        rw, rb, rk = konto_ref(app, k["wart_id"]), konto_ref(app, t.wart_b_id), konto_ref(app, k["katalog_id"])
        z1 = mailfehler_einfuegen(app, rw, t.a, art="mangel", rolle="verwalter", betreff="Mangel A")
        z2 = mailfehler_einfuegen(app, rk, t.a, art="antrag", rolle="verwaltung", bezug=("change", 3), betreff="Antrag A")
        z3 = mailfehler_einfuegen(app, rb, t.b, art="rueckruf", rolle="verwalter", bezug=("recall", 2), betreff="Rückruf B")
        z4 = mailfehler_einfuegen(app, rk, None, art="erinnerung", rolle="verwaltung", bezug=("none", None), betreff="Erinnerung")
        mv = mailfehler_start(k["katalog"])
        assert mv["offen"] == 4 and mv["alle"] is True and mv["kein_mailserver"] is False, mv
        assert [z["id"] for z in mv["zeilen"]] == [z4, z3, z2, z1], mv
        z = {x["id"]: x for x in mv["zeilen"]}
        assert (z[z1]["empfaenger"], z[z1]["rolle"], z[z1]["folder_id"], z[z1]["bezug_art"], z[z1]["bezug_id"],
                z[z1]["art_text"]) == ("wart", "verwalter", t.a, "report", 1, "Mangel"), z[z1]
        assert z[z3]["empfaenger"] == "Wart Nachbarstadt" and z[z4]["folder_id"] is None
        assert set(z[z1]) == {"id", "created_at", "art", "art_text", "klasse", "empfaenger", "rolle", "bezug_art",
                              "bezug_id", "folder_id", "betreff", "meldung", "erledigt_at", "erledigt_von_name", "bezug"}
        assert all("@" not in str(v) for x in mv["zeilen"] for v in x.values())
        # Der Bezug als Weg ins Modul (Oberfläche, P4-L1): Mangelmeldung 1 gibt es nicht → Text ohne Weg; Antrag →
        # Meldungen-Seite; Rückruf 2 gibt es nicht → nur Text; Erinnerung ohne Gliederung → nichts.
        assert z[z1]["bezug"] == {"text": "Mangelmeldung", "pfad": None}, z[z1]["bezug"]
        assert z[z2]["bezug"] == {"text": "Änderungsantrag", "pfad": "/materialablage/bestand/antraege"}
        assert z[z3]["bezug"] == {"text": "Rückruf", "pfad": None} and z[z4]["bezug"] == {"text": "", "pfad": None}
        wa = mailfehler_start(t.wart_a)
        assert wa["offen"] == 1 and [x["id"] for x in wa["zeilen"]] == [z1] and wa["alle"] is False, wa
        wb = mailfehler_start(t.wart_b)
        assert wb["offen"] == 1 and [x["id"] for x in wb["zeilen"]] == [z3], wb
        assert mailfehler_start(k["fuehrung"]) is None
        assert mailfehler_start(k["pruefer"]) is None
        # „Weitere anzeigen“ (Browserprüfung V2): alle offenen Zeilen der Sicht, höchstens LISTE_ALLE; Leser 403.
        r = k["katalog"].get("/api/material/mailfehler")
        assert r.status_code == 200 and r.json["offen"] == 4 and len(r.json["zeilen"]) == 4, r.get_json()
        assert r.json["grenze"] == mailprotokoll_modul().LISTE_ALLE and r.json["zeilen"][0]["id"] == z4, r.get_json()
        r = t.wart_a.get("/api/material/mailfehler")
        assert r.status_code == 200 and [x["id"] for x in r.json["zeilen"]] == [z1], r.get_json()
        assert k["fuehrung"].get("/api/material/mailfehler").status_code == 403
        # Ohne Mailserver: Dauerhinweis für die Verwaltung, auch ohne Zeilen; für Verwalter und Leser kein Block.
        app.config["SMTP_HOST"] = ""
        assert mailfehler_start(k["katalog"])["kein_mailserver"] is True
        assert mailfehler_start(k["fuehrung"]) is None and mailfehler_start(t.wart_a)["kein_mailserver"] is False
        app.config["SMTP_HOST"] = SMTP

        # Erledigt: eigene Zeile, idempotent; fremde und unbekannte 404; Leser 404.
        r = t.wart_a.post(f"/api/material/mailfehler/{z1}/erledigt", headers=H)
        assert r.status_code == 200 and r.json["zeile"]["erledigt_von_name"] == "wart", r.get_json()
        erledigt_at = r.json["zeile"]["erledigt_at"]
        assert erledigt_at
        r = t.wart_a.post(f"/api/material/mailfehler/{z1}/erledigt", json={})
        assert r.status_code == 200 and r.json["zeile"]["erledigt_at"] == erledigt_at, r.get_json()
        for c, zid in ((t.wart_a, z3), (t.wart_a, z2), (t.wart_a, z4), (t.wart_a, 999999), (k["fuehrung"], z1),
                       (k["fuehrung"], z3), (k["nutzer"], z3)):
            r = c.post(f"/api/material/mailfehler/{zid}/erledigt", headers=H)
            assert r.status_code in (403, 404), (zid, r.status_code, r.get_json())
            if r.status_code == 404:
                assert r.json["error"] == "Mailfehler nicht gefunden.", r.get_json()
        assert t.wart_a.post(f"/api/material/mailfehler/{z3}/erledigt").status_code == 403   # CSRF-Wache
        assert mailfehler_start(t.wart_a) is None and mailfehler_start(k["katalog"])["offen"] == 3
        # Alle erledigt: wart_b nur seine; Leser 403; die Verwaltung den Rest.
        r = t.wart_b.post("/api/material/mailfehler/alle-erledigt", headers=H)
        assert r.status_code == 200 and r.json["anzahl"] == 1, r.get_json()
        r = k["fuehrung"].post("/api/material/mailfehler/alle-erledigt", headers=H)
        assert r.status_code == 403 and "Materialwarte" in r.json["error"], r.get_json()
        offen = mailfehler_zeilen(app, "WHERE erledigt_at IS NULL")
        assert [x["id"] for x in offen] == [z2, z4], offen
        r = k["katalog"].post("/api/material/mailfehler/alle-erledigt", headers=H)
        assert r.status_code == 200 and r.json["anzahl"] == 2, r.get_json()
        assert not mailfehler_zeilen(app, "WHERE erledigt_at IS NULL") and mailfehler_start(k["katalog"]) is None
        assert {x["erledigt_von_name"] for x in mailfehler_zeilen(app)} == {"wart", "Wart Nachbarstadt", "katalog"}
        r = k["katalog"].post("/api/material/mailfehler/alle-erledigt", headers=H)
        assert r.status_code == 200 and r.json["anzahl"] == 0
    print("Sicht und Erledigt bestanden.")


# Herkunft: test_material_mailprotokoll::test_dienste
def test_mailfehler_der_dienste():
    """Mangelmeldung: je Empfänger eine Zeile mit Rolle (Verwalter, Prüfer, zugeordnete Person) und der Heimat des
    Artikels als Ordner (Einzelmail); Produktmeldung: Bescheid an den Melder mit Rolle Melder (Konto-Kennung aus der
    Abfrage) und dem Ordner der Meldung; Rückruf: je Gliederung der Artikel in der Mail eine Zeile (Sammelmail)."""
    from app.material.services import mangel, meldung
    with tempfile.TemporaryDirectory() as tmp:
        t = mailprotokoll_welt(tmp)
        app, k = t.app, t.k
        _, person_id = neues_konto(app, "person@example.org", name="Person Platzhalter", stufe=0)
        assert t.wart_a.put(f"/api/material/artikel/{t.art_a['id']}/zuordnung", json={"user_id": person_id}).status_code == 200
        alt = mangel.HINTERGRUND
        mangel.HINTERGRUND = lambda f, *a: f(*a)
        try:
            with MailErsatz(lambda a, b, x: (False, ABGEWIESEN.format(an=a))) as liste:
                r = k["fuehrung"].post(f"/api/material/artikel/{t.art_a['id']}/mangel", headers=H,
                                       json={"beschreibung": "Platzhalter Mangel"})
            assert r.status_code == 201 and r.json["mail"] is True, r.get_json()
        finally:
            mangel.HINTERGRUND = alt
        rows = mailfehler_zeilen(app)
        assert sorted(m[0] for m in liste) == ["person@example.org", "pruefer@example.org", "wart@example.org"], liste
        assert sorted((x["rolle"], x["folder_id"], x["bezug_art"], x["bezug_id"], x["art"]) for x in rows) == \
            sorted([("verwalter", t.lager_a, "report", 1, "mangel"), ("pruefer", t.lager_a, "report", 1, "mangel"),
                    ("zugeordnet", t.lager_a, "report", 1, "mangel")]), rows
        assert {x["konto_ref"] for x in rows} == {konto_ref(app, k["wart_id"]), konto_ref(app, k["pruefer_id"]), konto_ref(app, person_id)}
        assert all("@" not in x["meldung"] and "[Adresse]" in x["meldung"] for x in rows), rows
        assert all("Mangel gemeldet" in x["betreff"] for x in rows if x["rolle"] != "zugeordnet"), rows
        # Der Bezug im Kasten: die Mangelmeldung führt zum Artikel (Inventarnummer, Modul-Route) – auch für wart_a.
        z = mailfehler_start(t.wart_a)["zeilen"]
        assert z and all(x["bezug"] == {"text": f"Mangelmeldung {t.art_a['inventory_no']}",
                                        "pfad": f"/materialablage/artikel/{t.art_a['id']}"} for x in z), z
        sql(app, "DELETE FROM mat_mail_fehler")

        # Produktmeldung: Melder wart_a bekommt den Bescheid nicht – Zeile mit Rolle Melder und dem Ordner der Meldung.
        alt = meldung.HINTERGRUND
        meldung.HINTERGRUND = lambda f, *a: f(*a)
        try:
            with MailErsatz(lambda a, b, x: (False, VERBINDUNG)) as liste:
                r = t.wart_a.post("/api/material/meldungen", json={"manufacturer": "Meldewerk", "model": "Modell X",
                                                                   "folder_id": t.lager_a})
                assert r.status_code == 201, r.get_json()
                mid = r.json["meldung"]["id"]
                r = k["katalog"].post(f"/api/material/meldungen/{mid}/ablehnen", json={"antwort": "Platzhalter nein"})
                assert r.status_code == 200, r.get_json()
        finally:
            meldung.HINTERGRUND = alt
        rows = mailfehler_zeilen(app)
        assert [m[0] for m in liste] == ["katalog@example.org", "wart@example.org"], liste
        assert [(x["rolle"], x["folder_id"], x["bezug_art"], x["bezug_id"], x["art"], x["konto_ref"]) for x in rows] == \
            [("verwaltung", t.lager_a, "request", mid, "meldung", konto_ref(app, k["katalog_id"])),
             ("melder", t.lager_a, "request", mid, "meldung", konto_ref(app, k["wart_id"]))], rows
        # Der Zweig-Verwalter sieht beide Zeilen nicht (Rollen nur für die Verwaltung), die Verwaltung schon.
        assert mailfehler_start(t.wart_a) is None and mailfehler_start(k["katalog"])["offen"] == 2
        sql(app, "DELETE FROM mat_mail_fehler")

        # Rückruf über beide Gliederungen: Die Material-Verwaltung verwaltet nirgends – Verwalter sind wart (A) und
        # wart_b (B); dazu ein Ordner in A ohne eigenen Verwalter? Nein: alle Artikel in A hat wart. Ein Konto, das beide
        # verwaltet, bekommt eine Mail mit zwei Gliederungen → zwei Zeilen.
        _, beide_id = neues_konto(app, "beide@example.org", name="Beide Warte")
        freigeben(t.adm, t.a, beide_id, "verwalten")
        freigeben(t.adm, t.b, beide_id, "verwalten")
        post, alt = post_abfangen(scheitert=("beide@example.org", "wart_b@example.org"))
        try:
            r = rueckruf_anlegen(k["katalog"], t.ids["hms"], title="Testrückruf")
        finally:
            post_zurueck(alt)
        assert r.status_code == 201, r.get_json()
        ruid = r.json["rueckruf"]["id"]
        assert sorted(m[0] for m in post) == ["beide@example.org", "wart@example.org", "wart_b@example.org"], post
        rows = mailfehler_zeilen(app)
        assert sorted((x["konto_ref"], x["folder_id"], x["rolle"], x["bezug_art"], x["bezug_id"]) for x in rows) == \
            sorted([(konto_ref(app, beide_id), t.a, "verwalter", "recall", ruid), (konto_ref(app, beide_id), t.b, "verwalter", "recall", ruid),
                    (konto_ref(app, t.wart_b_id), t.b, "verwalter", "recall", ruid)]), rows
        assert all(x["art"] == "rueckruf" and x["betreff"].startswith("Rückruf: ") for x in rows)
        # wart_a sieht nur die Zeile seiner Gliederung (die von beide an A), wart_b die zwei von B.
        assert [x["folder_id"] for x in mailfehler_start(t.wart_a)["zeilen"]] == [t.a]
        assert mailfehler_start(t.wart_b)["offen"] == 2
    print("Dienste bestanden.")


# Herkunft: test_material_mailprotokoll::test_unterordner_verwalter
def test_mailfehler_unterordner_verwalter():
    """Befund B1 der Ablaufprüfung: Wer nur einen Unterordner verwaltet (Freigabe „verwalten“ am Lager), bekommt die
    Mangel-Mail als Verwalter der Heimat – und sieht deren Fehlschlag im Kasten, hakt ihn ab; den Fehlschlag aus dem
    Nachbarordner sieht er nicht (404). Der Gliederungs-Verwalter sieht beide (Vererbung nach unten)."""
    from app.material.services import mangel
    with tempfile.TemporaryDirectory() as tmp:
        t = mailprotokoll_welt(tmp)
        app, k = t.app, t.k
        fahrzeug = ordner_neu(t.wart_a, t.a, "Fahrzeug Platzhalter")
        art_f = neuer_artikel(t.wart_a, t.ids["hms"], fahrzeug, serial_no="TEST-F-0001")
        lagerwart, lagerwart_id = neues_konto(app, "lagerwart@example.org", name="Lagerwart Platzhalter")
        freigeben(t.adm, t.lager_a, lagerwart_id, "verwalten")
        alt = mangel.HINTERGRUND
        mangel.HINTERGRUND = lambda f, *a: f(*a)
        try:
            with MailErsatz(lambda a, b, x: (False, ABGEWIESEN.format(an=a))) as liste:
                for iid in (t.art_a["id"], art_f["id"]):
                    r = k["fuehrung"].post(f"/api/material/artikel/{iid}/mangel", headers=H,
                                           json={"beschreibung": "Platzhalter Mangel"})
                    assert r.status_code == 201, r.get_json()
        finally:
            mangel.HINTERGRUND = alt
        assert "lagerwart@example.org" in [m[0] for m in liste], liste
        eigene = mailfehler_zeilen(app, "WHERE konto_ref = ?", (konto_ref(app, lagerwart_id),))
        assert [(x["folder_id"], x["rolle"]) for x in eigene] == [(t.lager_a, "verwalter")], eigene
        nachbar = [x for x in mailfehler_zeilen(app) if x["folder_id"] == fahrzeug]
        assert nachbar, mailfehler_zeilen(app)
        # Der Lagerwart sieht nur die Zeilen des Lagers (seine und die des Gliederungs-Verwalters bzw. Prüfers dort).
        lw = mailfehler_start(lagerwart)
        assert lw and {x["folder_id"] for x in lw["zeilen"]} == {t.lager_a} and eigene[0]["id"] in \
            [x["id"] for x in lw["zeilen"]], lw
        # Der Gliederungs-Verwalter sieht beide Ordner.
        assert {x["folder_id"] for x in mailfehler_start(t.wart_a)["zeilen"]} == {t.lager_a, fahrzeug}
        # Nachbarordner: 404 wie unbekannt; eigene Zeile abhaken: 200.
        r = lagerwart.post(f"/api/material/mailfehler/{nachbar[0]['id']}/erledigt", headers=H)
        assert r.status_code == 404, r.get_json()
        r = lagerwart.post(f"/api/material/mailfehler/{eigene[0]['id']}/erledigt", headers=H)
        assert r.status_code == 200 and r.json["zeile"]["erledigt_von_name"] == "Lagerwart Platzhalter", r.get_json()
        # „Alle erledigt“ trifft nur das Lager – die Zeilen des Fahrzeugs bleiben offen.
        r = lagerwart.post("/api/material/mailfehler/alle-erledigt", headers=H)
        assert r.status_code == 200, r.get_json()
        assert all(x["erledigt_at"] is None for x in mailfehler_zeilen(app) if x["folder_id"] == fahrzeug)
        assert all(x["erledigt_at"] for x in mailfehler_zeilen(app) if x["folder_id"] == t.lager_a)
    print("Unterordner-Verwalter bestanden.")


# Herkunft: test_material_mailprotokoll::test_nachgeholt_pflege_loeschen_trigger
def test_mailfehler_nachgeholt_pflege_loeschen_trigger():
    with tempfile.TemporaryDirectory() as tmp:
        t = mailprotokoll_welt(tmp)
        app, k = t.app, t.k
        rw, rb = konto_ref(app, k["wart_id"]), konto_ref(app, t.wart_b_id)
        # Nachgeholt: Eine gelungene Erinnerung schließt nur offene Erinnerungs-Fehler desselben Kontos.
        e1 = mailfehler_einfuegen(app, rw, t.a, art="erinnerung", bezug=("none", None))
        e2 = mailfehler_einfuegen(app, rb, t.b, art="erinnerung", bezug=("none", None))
        m1 = mailfehler_einfuegen(app, rw, t.a, art="mangel")
        with MailErsatz():
            assert mail_senden(app, "wart@example.org", art="erinnerung", konto_id=k["wart_id"], rolle="verwalter",
                          folder_id={t.a}) is True
        rows = {x["id"]: x["erledigt_von_name"] for x in mailfehler_zeilen(app)}
        assert rows == {e1: "nachgeholt", e2: None, m1: None}, rows
        with MailErsatz():
            assert mail_senden(app, "wart@example.org", art="mangel", konto_id=k["wart_id"], rolle="verwalter",
                          bezug_art="report", bezug_id=1, folder_id=t.a) is True
        assert {x["id"]: x["erledigt_von_name"] for x in mailfehler_zeilen(app)}[m1] is None     # nur Erinnerungen holen nach
        sql(app, "DELETE FROM mat_mail_fehler")

        # Pflege: älter als 13 Monate weg, erledigte älter als 3 Monate weg, Waisen weg, der Rest bleibt.
        from app.material.services.interval import plus_monate
        heute = date.today()
        alt = plus_monate(heute, -14).isoformat() + "T06:00:00+00:00"
        jung = plus_monate(heute, -12).isoformat() + "T06:00:00+00:00"
        e_alt = plus_monate(heute, -4).isoformat() + "T06:00:00+00:00"
        e_jung = plus_monate(heute, -2).isoformat() + "T06:00:00+00:00"
        a = mailfehler_einfuegen(app, rw, t.a, created_at=alt)
        b = mailfehler_einfuegen(app, rw, t.a, created_at=jung)
        c = mailfehler_einfuegen(app, rw, t.a, created_at=jung, erledigt=e_alt)
        d = mailfehler_einfuegen(app, rw, t.a, created_at=jung, erledigt=e_jung)
        w = mailfehler_einfuegen(app, "waise-ohne-konto", t.a, created_at=jung)
        with app.app_context():
            erg = mailprotokoll_modul().aufraeumen()
        assert erg == {"alt": 1, "erledigt": 1, "waisen": 1}, erg
        assert [x["id"] for x in mailfehler_zeilen(app)] == [b, d], (a, c, w)
        # Dasselbe beim Start (Verbindung des Startlaufs) und im Tageslauf.
        mailfehler_einfuegen(app, rw, t.a, created_at=alt)
        app2 = make_app(tmp)
        assert [x["id"] for x in mailfehler_zeilen(app2)] == [b, d]
        mailfehler_einfuegen(app2, rw, t.a, created_at=alt)
        with app2.app_context():
            from app.material.services import erinnerung
            p = erinnerung.aufraeumen()
        assert p["mailfehler"] == {"alt": 1, "erledigt": 0, "waisen": 0}, p
        sql(app2, "DELETE FROM mat_mail_fehler")

        # Konto löschen: seine Zeilen gehen mit, andere bleiben; die Zahl im Dialog bleibt, wie sie war.
        _, weg_id = neues_konto(app, "weg@example.org", name="Geht Weg")
        freigeben(t.adm, t.a, weg_id, "verwalten")
        rweg = konto_ref(app2, weg_id)
        mailfehler_einfuegen(app2, rweg, t.a)
        mailfehler_einfuegen(app2, rweg, None, art="erinnerung", bezug=("none", None))
        bleibt = mailfehler_einfuegen(app2, rw, t.a)
        adm = t.adm
        assert adm.delete(f"/api/admin/users/{weg_id}", headers=H).status_code == 200
        assert [x["id"] for x in mailfehler_zeilen(app2)] == [bleibt]

        # Trigger: nur erledigt_* ändern; Löschen des Ordners setzt die Gliederung auf NULL; kein Ersetzen.
        pfad = os.path.join(tmp, "stroemis.db")
        conn = sqlite3.connect(pfad)
        conn.execute("PRAGMA foreign_keys = ON")
        for befehl in ("UPDATE mat_mail_fehler SET betreff = 'anders'", "UPDATE mat_mail_fehler SET meldung = 'anders'",
                       "UPDATE mat_mail_fehler SET art = 'antrag'", "UPDATE mat_mail_fehler SET klasse = 'ausnahme'",
                       "UPDATE mat_mail_fehler SET konto_ref = 'x'", "UPDATE mat_mail_fehler SET rolle = 'pruefer'",
                       "UPDATE mat_mail_fehler SET bezug_id = 9", "UPDATE mat_mail_fehler SET created_at = 'x'",
                       f"UPDATE mat_mail_fehler SET folder_id = {t.b}",
                       "UPDATE mat_mail_fehler SET erledigt_at = 'x'"):          # ohne Namen: CHECK
            try:
                conn.execute(befehl)
                raise AssertionError(befehl)
            except sqlite3.IntegrityError:
                conn.rollback()
        conn.execute("UPDATE mat_mail_fehler SET erledigt_at = 'x', erledigt_von_name = 'Test'")
        conn.commit()
        conn.close()
        # Ordner löschen: ein leerer Unterordner mit einer Zeile (die Gliederung selbst hat Artikel).
        leer = ordner_neu(t.wart_a, t.a, "Leer")
        z = mailfehler_einfuegen(app2, rw, leer)
        assert t.wart_a.delete(f"/api/material/ordner/{leer}", headers=H).status_code == 200
        assert mailfehler_zeilen(app2, "WHERE id = ?", (z,))[0]["folder_id"] is None
    print("Nachgeholt, Pflege, Konto löschen und Trigger bestanden.")


# --- 7. Migrationen -----------------------------------------------------------------------------------------------------


# Herkunft: test_material_erinnerung::test_migration_11
def test_migration_11():
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        pfad = os.path.join(tmp, "stroemis.db")
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == str(
            models.SCHEMA_VERSION)
        assert erinnerungslog_wie_schritt_11(app)
        tabelle = zeilen(app, "SELECT sql FROM sqlite_master WHERE name = 'mat_reminder_log'")[0]["sql"]
        assert "freigabe_ablauf" in tabelle and "sent_to" not in tabelle, tabelle
        conn = sqlite3.connect(pfad)
        conn.execute("INSERT INTO mat_folder (name, created_at, updated_at) VALUES ('Test', 'x', 'x')")
        assert conn.execute("SELECT reminders_off FROM mat_folder").fetchone()[0] == 0
        for befehl in ("UPDATE mat_folder SET reminders_off = 2",):
            try:
                conn.execute(befehl)
                raise AssertionError(befehl)
            except sqlite3.IntegrityError:
                pass
        einfuegen = "INSERT INTO mat_reminder_log (item_id, grant_id, kind, due_on, konto_ref, sent_at) VALUES (?,?,?,?,?,?)"
        conn.execute(einfuegen, (1, None, "30_tage", "2026-11-01", "abc", "t"))
        conn.execute(einfuegen, (1, None, "7_tage", "2026-11-01", "abc", "t"))      # andere Stufe: erlaubt
        conn.execute(einfuegen, (None, 1, "freigabe_ablauf", "2026-11-01", "abc", "t"))
        for zeile in ((1, None, "30_tage", "2026-11-01", "abc", "t"),             # doppelt (Artikel)
                      (None, 1, "freigabe_ablauf", "2026-11-01", "abc", "t"),     # doppelt (Freigabe)
                      (None, None, "30_tage", "2026-11-01", "abc", "t"),          # kein Ziel
                      (1, 1, "30_tage", "2026-11-01", "abc", "t"),                # zwei Ziele
                      (1, None, "freigabe_ablauf", "2026-11-01", "abc", "t"),     # Freigabestufe am Artikel
                      (None, 2, "faellig", "2026-11-01", "abc", "t"),             # Artikelstufe an der Freigabe
                      (2, None, "30_tage", None, "abc", "t"),                     # ohne Fälligkeit
                      (2, None, "30_tage", "1.11.2026", "abc", "t"),              # kein JJJJ-MM-TT
                      (2, None, "30_tage", "2026-11-01", "", "t"),                # ohne Kontoverweis
                      (2, None, "erinnert", "2026-11-01", "abc", "t")):           # unbekannte Stufe
            try:
                conn.execute(einfuegen, zeile)
                raise AssertionError(zeile)
            except sqlite3.IntegrityError:
                pass
        conn.rollback()
        conn.close()

        # 10 → 11: das Log in der Form aus Schritt 1 mit zwei gleichen Altzeilen, ohne Schalter am Ordner.
        app_k, k = umgebung(tmp)
        gid, _ = gliederung(k["adm"], "OG Altstand")
        ordner_vorher = zeilen(app_k, "SELECT * FROM mat_folder ORDER BY id")
        erinnerungslog_wie_schritt_1(pfad)
        conn = sqlite3.connect(pfad)
        for _ in range(2):
            conn.execute("INSERT INTO mat_reminder_log (item_id, kind, due_on, sent_to, sent_at) "
                         "VALUES (1, '30_tage', '2026-11-01', 'alt@example.org', '2026-10-01T04:00:00+00:00')")
        conn.execute("UPDATE mat_meta SET wert = '10' WHERE schluessel = 'schema_version'")
        conn.commit()
        assert "reminders_off" not in [r[1] for r in conn.execute("PRAGMA table_info(mat_folder)")]
        conn.close()
        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        assert erinnerungslog_wie_schritt_11(app) and not log(app)
        assert zeilen(app, "SELECT * FROM mat_folder ORDER BY id") == [dict(o, reminders_off=0) for o in ordner_vorher]

        # Ein zweiter Lauf ändert nichts – auch Schritt 11 direkt nicht.
        conn = sqlite3.connect(pfad)
        n = conn.total_changes
        assert models.migrieren(conn) == models.SCHEMA_VERSION
        conn.execute("BEGIN")
        models._schritt_11(conn)
        assert conn.total_changes == n
        conn.rollback()
        conn.close()
    print("Migration 11 bestanden.")


# Herkunft: test_material_mailprotokoll::test_migration_19
def test_migration_19():
    """18 → 19 auf einem Datenordner mit Bestand: Tabelle, Indizes und Trigger entstehen, die Zeilen bleiben; ein zweiter
    Lauf ändert nichts (nur IF NOT EXISTS); Schritt 19 ist für sich wiederholbar; eine Datenbank auf Stand 18 trägt noch
    keine Tabelle, die Startpflege übersteht das (Tabellen-Guard)."""
    from app.material import models
    with tempfile.TemporaryDirectory() as tmp:
        app18 = bis_schritt(18)(make_app, tmp)
        pfad = os.path.join(tmp, "stroemis.db")

        def schema():
            conn = sqlite3.connect(pfad)
            out = {(r[0], r[1]) for r in conn.execute("SELECT type, name FROM sqlite_master WHERE name LIKE '%mail_fehler%' "
                                                        "OR name IN ('idx_mat_inspection_inspected_on', "
                                                        "'idx_mat_audit_entity_action')")}
            conn.close()
            return out
        assert zeilen(app18, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == "18"
        assert schema() == set()
        app, k = umgebung(tmp)
        gid, _ = gliederung(k["adm"])
        lager = ordner_neu(k["wart"], gid, "Lager")
        ids = katalog_grund(k["adm"])
        art = neuer_artikel(k["wart"], ids["hms"], lager, serial_no="MIG-1")
        vorher = zeilen(app, "SELECT COUNT(*) AS n FROM mat_item")[0]["n"]
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        soll = {("table", "mat_mail_fehler"), ("index", "idx_mat_mail_fehler_offen"), ("index", "idx_mat_mail_fehler_ordner"),
                ("index", "idx_mat_mail_fehler_konto"), ("trigger", "mat_mail_fehler_fest"),
                ("trigger", "mat_mail_fehler_ordner"), ("index", "idx_mat_inspection_inspected_on"),
                ("index", "idx_mat_audit_entity_action"),
                ("trigger", "mat_mail_fehler_zeile")}                      # seit Schritt 30 (Kennung, auch über rowid)
        assert schema() == soll, schema()
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_item")[0]["n"] == vorher and art["id"]
        # Zweiter Lauf und Schritt 19 für sich: keine Änderung.
        make_app(tmp)
        assert schema() == soll
        conn = sqlite3.connect(pfad)
        for befehl in models.SCHRITT_19:
            conn.execute(befehl)
        conn.commit()
        conn.close()
        assert schema() == soll
        assert models.SCHEMA_VERSION >= 20 and models.SCHRITTE[19] is models.SCHRITT_19   # seit Schritt 21: 21
    print("Migration 18 → 19 bestanden.")


def migration_aus_kopie(quelle):
    """Eine KOPIE einer Datenbank auf Stand 7 durch alle Schritte bis 11 – von Hand:
    python tests/test_mat_erinnerung.py --kopie /pfad/zur/kopie.db (die Quelle bleibt unberührt)."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copyfile(quelle, os.path.join(tmp, "stroemis.db"))
        app = make_app(tmp)
        assert zeilen(app, "SELECT wert FROM mat_meta WHERE schluessel = 'schema_version'")[0]["wert"] == endversion()
        assert erinnerungslog_wie_schritt_11(app)
        print("Kopie migriert:", zeilen(app, "SELECT COUNT(*) AS n FROM mat_folder")[0]["n"], "Ordner,",
              zeilen(app, "SELECT COUNT(*) AS n FROM mat_folder_grant")[0]["n"], "Freigaben,",
              zeilen(app, "SELECT COUNT(*) AS n FROM mat_reminder_log")[0]["n"], "Log-Zeilen")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--kopie":
        migration_aus_kopie(sys.argv[2])
        sys.exit(0)
    test_stufen()
    test_nachholen()
    test_doppellaeufe()
    test_zeitzone()
    test_schalter_aus()
    test_aufraeumen()
    test_thread_start()
    test_einstellung()
    test_rechteschnitt()
    test_gescheitert()
    test_demo()
    test_ordner_aus()
    test_kontoloeschen()
    test_freigabe_ablauf()
    test_inhaber()
    test_freigabe_abgelaufen_journal()
    test_mailtext()
    test_demo_probelauf()
    test_routen()
    test_psa_stufen()
    test_psa_doppelrolle()
    test_psa_obergrenze()
    test_psa_abmeldung()
    test_psa_zulaessig()
    test_psa_auswahl()
    test_psa_trotz_ordner_aus()
    test_psa_mailtext()
    test_psa_probelauf()
    test_psa_kontoloeschen()
    test_mailfehler_reinigung()
    test_mailfehler_ausnahme_und_gesperrte_tabelle()
    test_mail_stille()
    test_mailfehler_sicht_und_erledigt()
    test_mailfehler_der_dienste()
    test_mailfehler_unterordner_verwalter()
    test_mailfehler_nachgeholt_pflege_loeschen_trigger()
    test_migration_11()
    test_migration_19()
    print("Alle Tests der Erinnerungen und des Mailprotokolls bestanden.")
