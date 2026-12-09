"""Recherche per Claude API (app/material/services/recherche.py, recherche_netz.py, routes_recherche.py; app/ki.py nur, soweit
die Recherche es nutzt): python tests/test_mat_recherche.py  oder  pytest tests/test_mat_recherche.py

Funktion „recherche“ des Plans „Tests der Materialablage nach Funktion umbauen“. Bis Dezember 2026 standen diese Prüfungen
in test_material_recherche.py (Recherche an der Produktmeldung, 21.11.2026), test_material_recherche_robust.py
(Nachbesserung nach Sicherheits- und Ablaufprüfung, 21.11.2026) und test_material_recherche_reiter.py (Reiter „Recherche“
im Produktdialog, 22.11.2026); die Herkunft steht an jedem Test. Was diese Dateien als Quelltext von material.js und
material.css prüften (Knopf und Statuszeile an der Karte, Dialoge, Nachfragen alle 5 s, Reiter im Produktdialog, Maße),
steht als Ablauf in test_mat_recherche_browser.py; die Beschriftungen des Journals in
test_regeln_quelltext.py::test_journalfelder_in_beiden_sprachen.

Keine echten API-Aufrufe (Attrappe aus test_ki.py), keine echten Downloads: ein lokaler HTTPS-Server mit eigenem
Zertifikat, Namen über einen eingesetzten Auflöser (mat_welt.netz_server, netz_einsetzen). Die Welt (Konten,
Grundkatalog, Gliederung) wird je Prozess einmal gebaut und je Test kopiert (mat_welt.recherche_welt).

  1. Downloads und Adressen: nur https, nur Herstellerdomains und Subdomains, Webarchiv nur mit Original auf der
     Herstellerdomain und in der Roh-Fassung, Weiterleitungen, SSRF-Auflösung, HTML statt PDF, Magic Bytes, Größe,
     Zeitüberschreitung, tröpfelnde Server, Backslash/Steuerzeichen/Zugangsdaten, Port 443, NAT64.
  2. Ergebnis und Zusammenführen: Katalogregeln, Schemaprüfung, Ergebnis robust, Fotos ohne Metadaten, Dokumentprüfung
     nach einem Ausweichen, „unklar“ nicht vorbelegt, nur abgerufene Seiten belegen.
  3. Der Lauf an einer Meldung: was an die API geht und was nie, Vorschlag, Mehrfach-Übernahme, Teilfehler, Nachladen,
     von Anthropic gesperrte Domains, Übernahme robust.
  4. Rechte und Wechselwirkungen: Rollen, ohne Schlüssel, Kontingent, eine app-weit, Erledigen bricht ab, Meldung
     löschen, Kontolöschung, dev-zuruecksetzen, dev-bestand-leeren, Wettläufe, tote Läufe.
  5. Reiter „Recherche“ im Produktdialog (Lauf ohne Meldung): Start, eigener Lauf, Verwerfen, anhaengen ohne und aus
     einer Meldung, Nachbesserung, Aufräumen, Kontolöschung, Rechte.
Alle Namen, Nummern, Normen und Angaben hier sind Platzhalter."""
import io
import json
import os
import re
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (H, RechercheServer, anmelden, antworter, ergebnis_probe, jpeg, make_app,  # noqa: E402
                      mails_abfangen, mails_zurueck, netz_einsetzen, netz_server, netz_zurueck, neues_konto,
                      pruefung_antwort, recherche_beleg, recherche_pdfs, recherche_welt, umgebung, web_fetch_abruf)
from test_ki import SCHLUESSEL, Attrappe, _Strom, einsetzen, im_kontext, nachricht, text, werkzeug  # noqa: E402

PDF_A, PDF_C = recherche_pdfs().a, recherche_pdfs().c
BASIS = "/api/material/recherche"


class _OhneServer:
    """Adressen ohne Server – für Tests, die nur das Zusammenführen brauchen."""
    port = 443

    def url(self, host, pfad):
        return f"https://{host}{pfad}"


def _umgebung(tmp):
    """Schlüssel, Testserver mit eingesetztem Netz und die kopierte Welt – liefert (server, alt_netz, app, k, ids, gid).
    (Bis Dezember 2026 test_material_recherche_reiter._umgebung und test_material_recherche_robust._lauf_umgebung.)"""
    os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
    os.environ.pop("MATERIAL_RECHERCHE_JE_MONAT", None)
    server, _ = netz_server(tmp)
    alt_netz = netz_einsetzen(server)
    app, k, ids, gid = recherche_welt(os.path.join(tmp, "daten"))
    return server, alt_netz, app, k, ids, gid


# --- 1. Downloads und Adressen (recherche_netz) -------------------------------------------------------------------------


# Herkunft: test_material_recherche::test_downloads
def test_downloads():
    from app.material.services import katalog
    from app.material.services import recherche_netz as netz
    with tempfile.TemporaryDirectory() as tmp:
        ablage = os.path.join(tmp, "ablage")
        os.makedirs(ablage)
        server, bild = netz_server(tmp)
        alt = netz_einsetzen(server)
        domains = ["hersteller.test"]
        try:
            app = make_app(os.path.join(tmp, "daten"))
            with app.app_context():
                d = netz.herunterladen(server.url("hersteller.test", "/anleitung.pdf"), domains, ablage)
                assert d.ext == ".pdf" and d.seiten == 1 and d.groesse == len(PDF_A) and d.mime == "application/pdf"
                assert os.path.basename(d.pfad) == d.sha256 + ".pdf" and open(d.pfad, "rb").read() == PDF_A
                assert oct(os.stat(d.pfad).st_mode & 0o777) == "0o600"
                host, pfad, kopf = server.abrufe[-1]
                assert kopf.get("User-Agent") == netz.AGENT and "Cookie" not in kopf and "Referer" not in kopf, kopf
                # Gleicher Inhalt unter anderer Adresse: derselbe Name (SHA-256).
                d2 = netz.herunterladen(server.url("hersteller.test", "/datenblatt.pdf"), domains, ablage)
                assert d2.sha256 == d.sha256 and d2.pfad == d.pfad
                # Subdomain erlaubt, Bild nur als Bild.
                b = netz.herunterladen(server.url("cdn.hersteller.test", "/bild.jpg"), domains, ablage, bild=True)
                assert b.ext == ".jpg" and b.seiten is None
                # Weiterleitung auf demselben Host geht.
                assert netz.herunterladen(server.url("hersteller.test", "/weiter"), domains, ablage).sha256 == d.sha256
                # Webarchiv: nur mit Original auf der Herstellerdomain, geladen wird die Roh-Fassung.
                a = netz.herunterladen(server.url("web.archive.org", "/web/20240501123000/https://hersteller.test/alt.pdf"),
                                       domains, ablage)
                assert open(a.pfad, "rb").read() == PDF_C and "id_/" in server.abrufe[-1][1], server.abrufe[-1]
                assert netz.quelle(server.url("web.archive.org", "/web/2024/https://hersteller.test/x"), domains) \
                    == "webarchiv" and netz.archiv_stand("20240501123000") == "2024-05-01"
                # Was nicht geladen wird – mit dem Satz für den Vorschlag.
                n_vorher = len(server.abrufe)
                for url, teil, kwargs in (
                        ("http://hersteller.test/anleitung.pdf", "Nur https", {}),
                        (server.url("haendler.test", "/anleitung.pdf"), "Nicht von einer bestätigten Herstellerseite", {}),
                        (server.url("hersteller.test.boese.test", "/anleitung.pdf"), "Nicht von einer bestätigten", {}),
                        (server.url("web.archive.org", "/web/2024/https://haendler.test/x.pdf"), "Nicht von einer", {}),
                        ("https://nutzer:pw@hersteller.test/anleitung.pdf", "Zugangsdaten", {}),
                        (server.url("intern.hersteller.test", "/anleitung.pdf"), "nicht öffentliche Adresse", {}),
                        (server.url("privat.hersteller.test", "/anleitung.pdf"), "nicht öffentliche Adresse", {}),
                        (server.url("linklocal.hersteller.test", "/anleitung.pdf"), "nicht öffentliche Adresse", {})):
                    try:
                        netz.herunterladen(url, domains, ablage, **kwargs)
                        raise AssertionError(f"geladen: {url}")
                    except netz.Fehler as exc:
                        assert teil in str(exc), (url, str(exc))
                assert len(server.abrufe) == n_vorher, "bei abgelehnten Adressen darf keine Verbindung entstehen"
                for pfad, teil, kwargs in (
                        ("/weiter-fremd", "Nicht von einer bestätigten Herstellerseite", {}),
                        ("/weiter-privat", "nicht öffentliche Adresse", {}),
                        ("/weiter-http", "Nur https", {}),
                        ("/schleife", "Weiterleitungen", {}),
                        ("/seite.pdf", "Seite statt Datei", {}),
                        ("/falsch.png", "Unbekannter Dateityp", {}),
                        ("/kaputt.pdf", "lässt sich nicht lesen", {}),
                        ("/fehlt.pdf", "404", {}),
                        ("/anleitung.pdf", "Unbekannter Dateityp", {"bild": True}),
                        ("/langsam.pdf", "Zeitüberschreitung", {"frist": time.monotonic() + 0.8})):
                    try:
                        netz.herunterladen(server.url("hersteller.test", pfad), domains, ablage, **kwargs)
                        raise AssertionError(f"geladen: {pfad}")
                    except netz.Fehler as exc:
                        assert teil in str(exc), (pfad, str(exc))
                # Zu groß: mit Content-Length vorab, ohne beim Lesen gezählt.
                alt_max = katalog.DOK_MAX_BYTES
                katalog.DOK_MAX_BYTES = 4000
                try:
                    for pfad in ("/gross.pdf", "/gross-ohne-laenge.pdf"):
                        try:
                            netz.herunterladen(server.url("hersteller.test", pfad), domains, ablage)
                            raise AssertionError(pfad)
                        except netz.Fehler as exc:
                            assert "größer als" in str(exc), (pfad, str(exc))
                finally:
                    katalog.DOK_MAX_BYTES = alt_max
                # Keine Zwischendateien übrig.
                assert not [n for n in os.listdir(ablage) if n.startswith(".")], os.listdir(ablage)
            # Die echte Regel: private, Loopback-, Link-Local- und Multicast-Adressen sind nie öffentlich.
            for ip, oeff in (("127.0.0.1", False), ("10.1.2.3", False), ("172.16.0.1", False), ("192.168.0.1", False),
                             ("169.254.169.254", False), ("100.64.0.1", False), ("224.0.0.1", False), ("0.0.0.0", False),
                             ("::1", False), ("fe80::1", False), ("fc00::1", False), ("::ffff:10.0.0.1", False),
                             ("93.184.216.34", True), ("2606:4700::1111", True), ("kaputt", False)):
                assert netz.oeffentlich(ip) is oeff, ip
            netz.ADRESSE_ERLAUBT = netz.oeffentlich
            try:
                netz.herunterladen(server.url("hersteller.test", "/anleitung.pdf"), domains, ablage)
                raise AssertionError("127.0.0.1 mit der echten Regel geladen")
            except netz.Fehler as exc:
                assert "nicht öffentliche Adresse" in str(exc), str(exc)
            # Domains aus der Eingabe
            assert netz.domain_lesen("https://www.Hersteller.TEST/produkt") == "hersteller.test"
            assert netz.domain_lesen("münchen.test") == "xn--mnchen-3ya.test"
            for falsch in ("", "localhost", "10.0.0.1", "web.archive.org", "x", "-a.test", "a..test"):
                assert netz.domain_lesen(falsch) is None, falsch
        finally:
            netz_zurueck(alt)
            server.stop()
    print("Downloads der Recherche bestanden.")


BYTES_TROPFEN = 80


def _tropfen(h):
    """Kopfzeilen sofort, dann ein Byte je 0,2 s – endet, wenn der Client weg ist (oder nach BYTES_TROPFEN)."""
    try:
        h.send_response(200)
        h.send_header("Content-Length", "100000")
        h.end_headers()
        h.wfile.write(b"%PDF-1.4\n")
        h.wfile.flush()
        for _ in range(BYTES_TROPFEN):
            time.sleep(0.2)
            h.wfile.write(b"0")
            h.wfile.flush()
    except OSError:
        pass


def _tropfkopf(h):
    """Schon die Kopfzeilen kommen Byte für Byte (getresponse liest sie über readline)."""
    try:
        for b in b"HTTP/1.1 200 OK\r\nX-Langsam: " + b"a" * BYTES_TROPFEN:
            h.wfile.write(bytes([b]))
            h.wfile.flush()
            time.sleep(0.1)
    except OSError:
        pass
    h.close_connection = True


def _stumm(h):
    """Kopfzeilen und ein Anfang, dann Schweigen (16 s) – nur shutdown() weckt das recv vor seiner Zeitgrenze."""
    try:
        h.send_response(200)
        h.send_header("Content-Length", "100000")
        h.end_headers()
        h.wfile.write(b"%PDF-1.4\n")
        h.wfile.flush()
        time.sleep(BYTES_TROPFEN * 0.2)
    except OSError:
        pass


def _zu_kurz(h):
    h.send_response(200)
    h.send_header("Content-Length", "5000")
    h.send_header("Connection", "close")
    h.end_headers()
    h.wfile.write(b"%PDF-1.4\n" + b"0" * 100)
    h.close_connection = True


# Herkunft: test_material_recherche_robust::test_tropfender_download
def test_tropfender_download():
    """S1: read1 statt read, Frist nach jedem Stück und für die Kopfzeilen (Wächter), Abbrechen und Zeitgrenze des
    Laufs beenden den Socket mit shutdown – danach ist die app-weite Sperre frei."""
    from app import ki
    from app.material.services import recherche_netz as netz
    alt_puls, alt_grenze = ki.PULS_SEK, ki.ARTEN["mat_recherche"]["gesamt_sek"]
    ki.PULS_SEK = 0.05
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
        server = RechercheServer(tmp, {"/tropfen.pdf": _tropfen, "/tropfkopf.pdf": _tropfkopf, "/stumm.pdf": _stumm,
                              "/kurz.pdf": _zu_kurz})
        alt = netz_einsetzen(server)
        domains = ["hersteller.test"]
        try:
            app = make_app(os.path.join(tmp, "daten"))
            ablage = os.path.join(tmp, "ablage")
            os.makedirs(ablage)
            with app.app_context():
                # Frist je Datei: gilt nach jedem Stück und schon für die Kopfzeilen; nach der Frist beendet der
                # Wächter den Socket (alt_zeit: die Zeitgrenze je Empfang allein hülfe dann nicht).
                alt_zeit = netz._zeit
                netz._zeit = lambda frist: netz.VERBINDEN_SEK
                try:
                    for pfad in ("/tropfen.pdf", "/tropfkopf.pdf", "/stumm.pdf"):
                        t0 = time.monotonic()
                        try:
                            netz.herunterladen(server.url("hersteller.test", pfad), domains, ablage,
                                               frist=time.monotonic() + 1.0)
                            raise AssertionError(pfad)
                        except netz.Fehler as exc:
                            assert "Zeitüberschreitung" in str(exc), (pfad, str(exc))
                        assert time.monotonic() - t0 < 2.5, (pfad, time.monotonic() - t0)
                finally:
                    netz._zeit = alt_zeit
                # Zu kurz angekommen (read1 meldet das nicht selbst).
                try:
                    netz.herunterladen(server.url("hersteller.test", "/kurz.pdf"), domains, ablage)
                    raise AssertionError("zu kurz angenommen")
                except netz.Fehler as exc:
                    assert "nicht vollständig" in str(exc), str(exc)
                assert not [n for n in os.listdir(ablage) if n.startswith(".")], os.listdir(ablage)

            def arbeit(lauf, pfad="/stumm.pdf"):
                lauf.schritt("dateien")
                netz.herunterladen(server.url("hersteller.test", pfad), domains, lauf.ordner,
                                   frist=time.monotonic() + 60, pruefen=lauf.pruefen, merken=lauf.download_merken)
                return {}
            ctx = im_kontext(app)
            try:
                # Abbrechen mitten im Download – der Server schweigt (das recv wartete sonst 10 s) bzw. tröpfelt.
                for pfad in ("/stumm.pdf", "/tropfen.pdf"):
                    t0 = time.monotonic()
                    z = ki.starten("mat_recherche", "mat_meldung:1", {}, lambda lauf, p=pfad: arbeit(lauf, p),
                                   mit_ordner=True)
                    time.sleep(0.6)
                    assert ki.abbrechen(z["id"]) and ki.warten(z["id"], 10)
                    z = ki.zeile(z["id"])
                    assert z["status"] == "abgebrochen" and z["fehler"] == "Abgebrochen." \
                        and time.monotonic() - t0 < 2.5, (pfad, dict(z), time.monotonic() - t0)
                # Die app-weite Sperre ist frei: Ein neuer Lauf startet sofort – und endet an der Zeitgrenze.
                ki.ARTEN["mat_recherche"]["gesamt_sek"] = 0.8
                t0 = time.monotonic()
                z = ki.starten("mat_recherche", "mat_meldung:2", {}, arbeit, mit_ordner=True)
                assert ki.warten(z["id"], 10)
                z = ki.zeile(z["id"])
                assert z["status"] == "abgebrochen" and "Zeitgrenze" in z["fehler"] \
                    and time.monotonic() - t0 < 3.0, (dict(z), time.monotonic() - t0)
                assert ki.laufend("mat_recherche") is None
                assert not os.path.isdir(ki.ordner(z["id"]))
            finally:
                ctx.pop()
        finally:
            ki.PULS_SEK = alt_puls
            ki.ARTEN["mat_recherche"]["gesamt_sek"] = alt_grenze
            netz_zurueck(alt)
            server.stop()
    print("Tröpfelnder Download bestanden.")


# Herkunft: test_material_recherche_robust::test_adressen
def test_adressen():
    """S6 und Hinweis S2: Backslash, Leer-/Steuerzeichen und Zugangsdaten gelten nirgends (auch nicht als Original im
    Archiv); geladen wird die neu zusammengesetzte Adresse; nur Port 443; NAT64 und IPv4-kompatibles IPv6 sind nicht
    öffentlich; ergebnis_abgeben lehnt solche Adressen ab."""
    from app.material.services import recherche
    from app.material.services import recherche_netz as netz
    d = ["hersteller.test"]
    for url in ("https://boese.test\\@hersteller.test/doc.pdf", "https://hersteller.test/a b.pdf",
                "https://hersteller.test/a\tb", "https://hersteller.test/\x00", "https://nutzer:pw@hersteller.test/",
                "https://nutzer@hersteller.test/", "https://hersteller.test:99999/", "ftp://hersteller.test/",
                "https://hersteller.test/\u0085"):
        assert not netz.sauber(url) and netz.quelle(url, d) == "fremd", url
        try:
            netz._ziel(url, d)
            raise AssertionError(url)
        except netz.Fehler:
            pass
    for inner in ("https://boese.test\\@hersteller.test/doc.pdf", "https://x:y@hersteller.test/doc.pdf"):
        archiv = f"https://web.archive.org/web/20240501000000/{inner}"
        assert netz.archiv_original(archiv) is None and netz.quelle(archiv, d) == "fremd", archiv
    # Aus den geprüften Teilen neu zusammengesetzt (ohne Anker, Schema/Host klein).
    assert netz._ziel("https://CDN.Hersteller.test/a/b.pdf?v=1#x", d) == "https://cdn.hersteller.test/a/b.pdf?v=1"
    assert netz._ziel("https://web.archive.org/web/2024im_/https://Hersteller.test:8443/alt.pdf#s", d) \
        == "https://web.archive.org/web/2024id_/https://hersteller.test:8443/alt.pdf"
    assert netz.archiv_original("https://web.archive.org/web/2024/http://hersteller.test/x") \
        == ("2024", "http://hersteller.test/x")
    # Nur Port 443 (Tests ergänzen den Port ihres Servers).
    try:
        netz._ziel("https://hersteller.test:6379/x.pdf", d)
        raise AssertionError("Port 6379 geladen")
    except netz.Fehler as exc:
        assert "Port 443" in str(exc), str(exc)
    assert netz._ziel("https://hersteller.test:443/x.pdf", d) == "https://hersteller.test/x.pdf"
    # NAT64 und IPv4-kompatibles IPv6 (ipaddress hielte sie für öffentlich).
    for ip in ("64:ff9b::a9fe:a9fe", "64:ff9b:1::a00:1", "::127.0.0.1", "::a9fe:a9fe", "2002:a9fe:a9fe::1"):
        assert not netz.oeffentlich(ip), ip
    assert netz.oeffentlich("2606:4700::1111") and netz.oeffentlich("::ffff:93.184.216.34")
    # ergebnis_abgeben: solche Adressen sind ein Verstoß (Claude bekommt die Stelle genannt).
    e = ergebnis_probe(_OhneServer(), 1)
    e["ausfuehrungen"][0]["artikelnummer"]["quelle_url"] = "https://boese.test\\@hersteller.test/p"
    _, fehler = recherche.ergebnis_pruefen(e)
    assert any("ausfuehrungen[0].artikelnummer.quelle_url" in f for f in fehler), fehler
    # Gemeinsame Endungen sind keine Herstellerdomain; ihre Subdomains bleiben möglich.
    for s in ("github.io", "co.uk", "https://www.amazonaws.com/", "sharepoint.com", "dropbox.com"):
        assert netz.domain_lesen(s) is None and netz.gemeinsam(s), s
    assert netz.domain_lesen("hersteller.co.uk") == "hersteller.co.uk" and not netz.gemeinsam("hersteller.co.uk")
    print("Adressen bestanden.")


# --- 2. Ergebnis von Claude und Zusammenführen nach den Katalogregeln ---------------------------------------------------


# Herkunft: test_material_recherche::test_zusammenfuehren_regeln
def test_zusammenfuehren_regeln():
    """Katalogregeln im Zusammenführen ohne Lauf: Metall ohne Lebensdauer, textil ohne Herstellerzahl 10 mit Vermerk,
    Edelrid überall 10, sonstiges nur mit Angabe, Intervall-Vermerk, Händlernummer nicht vorbelegt, Webarchiv-Vermerk,
    lange Fundstelle ohne Zitat; Schemaprüfung von ergebnis_abgeben."""
    from app.material.services import recherche
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
        app, k, ids, _gid = recherche_welt(tmp)
        with app.app_context():
            from app import db
            kats = [{"id": r["id"], "pfad": str(r["id"])} for r in db.query("SELECT id FROM mat_category")]
            eingabe = {"domains": ["hersteller.test"], "meldung": {"hersteller": "Edelrid", "modell": "M",
                                                                     "kategorie": None},
                       "katalog": {"kategorien": kats, "hersteller": ["Testwerk"], "produkte": []}}

            def lauf(materialart, hersteller="Hersteller", nummer_url="https://hersteller.test/p", dok=None, iv=None):
                e = ergebnis_probe(_OhneServer(), ids["gurte"])
                e["gemeinsam"]["materialart"]["wert"] = materialart
                e["gemeinsam"]["hersteller"]["wert"] = hersteller
                e["gemeinsam"]["dokumente"] = []
                e["gemeinsam"]["pruefintervall_monate"] = iv or recherche_beleg(None, "", "nicht_belegt")
                e["ausfuehrungen"] = [{"artikelnummer": recherche_beleg("X-1", nummer_url), "bemerkung": recherche_beleg(None, "",
                                                                                                     "nicht_belegt"),
                                       "abweichend": {}, "dokumente": [], "bild": None}]
                erg, fehler = recherche.ergebnis_pruefen(e)
                assert not fehler, fehler
                dateien = dok or []
                return recherche.zusammenfuehren(erg, dateien, eingabe)
            v = lauf("metall_hardware")
            assert v["gemeinsam"]["lifetime_years"]["wert"] is None and "Metall" in v["gemeinsam"]["lifetime_years"][
                "vermerk"]
            v = lauf("textil")
            assert v["gemeinsam"]["lifetime_years"]["wert"] == 10 \
                and "keine Herstellerangabe" in v["gemeinsam"]["lifetime_years"]["vermerk"]
            assert v["gemeinsam"]["interval_months"]["wert"] == 12 \
                and v["gemeinsam"]["interval_months"]["vermerk"] == "Intervall nicht vom Hersteller belegt"
            v = lauf("sonstiges")
            assert v["gemeinsam"]["lifetime_years"]["wert"] is None
            v = lauf("textil", hersteller="EDELRID")
            assert v["gemeinsam"]["lifetime_years"]["wert"] == 10 and "Edelrid" in v["gemeinsam"]["lifetime_years"][
                "vermerk"]
            v = lauf("textil", nummer_url="https://haendler.test/p")
            nr = v["ausfuehrungen"][0]["felder"]["article_no"]
            assert nr["beleg"] == "nur_identifikation" and not nr["vorbelegt"] and "Händlernummern" in nr["vermerk"], nr
            v = lauf("textil", nummer_url="https://web.archive.org/web/20230102000000/https://hersteller.test/p")
            nr = v["ausfuehrungen"][0]["felder"]["article_no"]
            assert nr["beleg"] == "webarchiv" and nr["vorbelegt"] and "Stand 2023-01-02" in nr["vermerk"], nr
            v = lauf("textil", iv=recherche_beleg(6, "https://hersteller.test/p", zitat="alle 6 Monate"))
            assert v["gemeinsam"]["interval_months"]["wert"] == 12 and "6 Monate" in v["gemeinsam"]["interval_months"][
                "vermerk"]
            # Lange Fundstelle: ohne Zitat, mit Hinweis (Zitate nicht verstümmeln).
            dok = [{"art": "gebrauchsanleitung", "url": "https://hersteller.test/a.pdf", "titel": "Anleitung",
                    "sprache": "de", "fuer": [0], "bild": False, "quelle": "hersteller", "stand": None, "fehler": "",
                    "datei": {"sha256": "a" * 64, "ext": ".pdf", "mime": "application/pdf", "groesse": 10, "seiten": 1},
                    "pruefung": recherche.pruefung_lesen(json.loads(pruefung_antwort("x/anleitung.pdf", None)) | {
                        "lebensdauer": {"jahre": 8, "seite": 3, "zitat": "z" * 400}}, ["X-1"])}]
            v = lauf("textil", dok=dok)
            assert v["gemeinsam"]["lifetime_years"]["wert"] == 8 \
                and v["gemeinsam"]["lifetime_source"]["wert"] == "Anleitung, Version A-2024, S. 3", v["gemeinsam"]
            assert any("ohne Zitat" in h for h in v["hinweise"])
            # Schemaprüfung: Fehlerliste statt Ausnahme.
            _, fehler = recherche.ergebnis_pruefen({"gemeinsam": {"hersteller": {"wert": 3, "beleg": "irgendwas"}},
                                                    "ausfuehrungen": [{"artikelnummer": "PR-1"}] * 11, "x": 1})
            text_f = " ".join(fehler)
            for teil in ("gemeinsam.hersteller.wert: Text erwartet", "beleg: eine von", "höchstens 10", "x: unbekanntes",
                         "artikelnummer: Objekt"):
                assert teil in text_f, (teil, fehler)
            _, fehler = recherche.ergebnis_pruefen("kein Objekt")
            assert fehler
    print("Zusammenführen nach den Katalogregeln bestanden.")


# Herkunft: test_material_recherche_robust::test_ergebnis_robust
def test_ergebnis_robust():
    """S3 und S9: materialart als Liste ist ein Verstoß (kein TypeError) – nach zwei Korrekturen ist Schluss (3 Aufrufe,
    nicht 20); eine Ausnahme der Prüfung zählt ebenso; Hinweise und Rückfragen als Text sind eine Zeile."""
    from app import ki
    from app.material.services import meldung, recherche
    e = ergebnis_probe(_OhneServer(), 1)
    e["gemeinsam"]["materialart"]["wert"] = ["textil"]
    e["hinweise"], e["rueckfragen"] = "Ein Satz als Text.", "Eine Frage als Text?"
    erg, fehler = recherche.ergebnis_pruefen(e)
    assert any("materialart.wert" in f for f in fehler) and erg["gemeinsam"]["materialart"]["wert"] is None, fehler
    assert erg["hinweise"] == ["Ein Satz als Text."] and erg["rueckfragen"] == ["Eine Frage als Text?"], erg
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        alt_mail = mails_abfangen(meldung)
        try:
            for art in ("liste", "ausnahme"):
                mid = melden(k, gid, model=f"Probe {art}")
                eingabe = ergebnis_probe(server, ids["gurte"])
                eingabe["gemeinsam"]["materialart"]["wert"] = ["textil"]
                a = Attrappe(lambda anfrage, nr, eingabe=eingabe: nachricht(
                    [werkzeug("ergebnis_abgeben", eingabe, f"toolu_{nr}")], stop="tool_use"))
                alt_pruefen = recherche.ergebnis_pruefen
                if art == "ausnahme":
                    recherche.ergebnis_pruefen = lambda x: 1 / 0
                alt = _starten(k, mid, a)
                try:
                    z = warten(mid, app)
                finally:
                    ki.CLIENT = alt
                    recherche.ergebnis_pruefen = alt_pruefen
                assert z["status"] == "fehlgeschlagen" and "zwei Korrekturen" in z["fehler"] and len(a.anfragen) == 3, \
                    (art, dict(z), len(a.anfragen))
                if art == "ausnahme":
                    rueck = a.anfragen[1]["messages"][-1]["content"][0]
                    assert rueck["is_error"] and "nicht lesbar" in rueck["content"], rueck
                with app.app_context():
                    assert ki.laufend("mat_recherche") is None
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Ergebnis robust bestanden.")


# Herkunft: test_material_recherche_robust::test_fotos_ohne_kommentar
def test_fotos_ohne_kommentar():
    """S5: Die Fassung an die API trägt weder JPEG-Kommentar noch XMP (noch EXIF)."""
    from PIL import Image

    from app.material.services import katalog, recherche
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        with app.app_context():
            web = os.path.join(katalog.medien_dir(), "web")
            os.makedirs(web, exist_ok=True)
            exif = Image.Exif()
            exif[0x013B] = "Platzhalter Fotograf"                   # Artist
            Image.new("RGB", (40, 30), "red").save(os.path.join(web, "probe.jpg"), "JPEG", exif=exif.tobytes(),
                                                     comment=b"Foto: Platzhalter Name",
                                                     xmp=b"<x:xmpmeta>XMP-Platzhalter</x:xmpmeta>")
            with Image.open(os.path.join(web, "probe.jpg")) as b:
                assert "comment" in b.info and "xmp" in b.info                 # die Probe trägt beides
            block = recherche._foto_block("probe.jpg")
        import base64
        roh = base64.b64decode(block["source"]["data"])
        assert b"Platzhalter" not in roh, "Metadaten gingen mit"
        with Image.open(io.BytesIO(roh)) as b:
            assert not {"comment", "xmp", "exif", "icc_profile"} & set(b.info) and not dict(b.getexif()), b.info
    print("Fotos ohne Kommentar bestanden.")


# Herkunft: test_material_recherche_robust::test_pruefung_ausweichen_unklar_abgerufen
def test_pruefung_ausweichen_unklar_abgerufen():
    """A1: Die Dokumentprüfung liest nach einem Ausweichen mitten in der Ausgabe den Text nach dem fallback-Block.
    A2: Lebensdauer aus einer Anleitung mit Zuordnung „unklar“ steht mit Fundstelle und Vermerk da, aber nicht vorbelegt
    (statt 10 nach Katalogregel); das Intervall steht mit Fundstelle und Vermerk da und ist trotzdem mit 12 vorbelegt
    (Entscheidung des Nutzers vom 21.11.2026). Hinweis S1/A1: Eine Fundstelle auf der Herstellerdomain, die
    Claude nie abgerufen hat, ist nur Identifikation."""
    from app import ki
    from app.material.services import meldung, recherche
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        alt_mail = mails_abfangen(meldung)
        try:
            mid = melden(k, gid)
            basis = antworter(server, ids["gurte"], {"geprueft": []})
            fb = {"type": "fallback", "from": {"model": "claude-opus-5-5"}, "to": {"model": "claude-opus-4-8"},
                  "trigger": {"type": "refusal", "category": "cyber"}}

            def antwort(anfrage, nr):
                if (anfrage.get("output_config") or {}).get("format"):
                    url = anfrage["messages"][0]["content"][-1]["text"].split("geladen von ", 1)[1].split(".\n")[0]
                    p = json.loads(pruefung_antwort(url, server))
                    if url.endswith("/anleitung.pdf"):
                        p.update(passt="unklar", gehoert_zu=[], lebensdauer={"jahre": 5, "seite": 4, "zitat": "5 Jahre"})
                    if url.endswith("/erklaerung.pdf"):
                        voll = json.dumps(p)
                        return nachricht([text(voll[:40]), fb, text(voll)], modell="claude-opus-4-8")
                    return nachricht([text(json.dumps(p))])
                if nr == 0:
                    e = ergebnis_probe(server, ids["gurte"])
                    # PR-2: Nummer „von der Herstellerseite“, die Claude aber nie abgerufen hat.
                    e["ausfuehrungen"][1]["artikelnummer"]["quelle_url"] = server.url("hersteller.test", "/nie-gelesen")
                    return nachricht([*web_fetch_abruf(server, "srvtoolu_9", "/produkt"),
                                      werkzeug("ergebnis_abgeben", e, "toolu_9")], stop="tool_use")
                return basis(anfrage, nr)
            a = Attrappe(antwort)
            alt = _starten(k, mid, a)
            try:
                z = warten(mid, app)
            finally:
                ki.CLIENT = alt
            assert z["status"] == "fertig", dict(z)
            v = k["katalog"].get(f"/api/material/meldungen/{mid}/recherche").json["recherche"]["vorschlag"]
            dateien = {f["url"].rsplit("/", 1)[1]: f for f in v["dateien"]}
            erkl = dateien["erklaerung.pdf"]
            assert erkl["pruefung"] and erkl["pruefung_fehler"] == "" and erkl["vorgewaehlt"], erkl      # A1
            a1, a2, _ = v["ausfuehrungen"]
            assert a1["felder"]["norm"]["wert"].startswith("EN 813:2008, EN 12277:2015"), a1["felder"]["norm"]
            lj, iv, q = (v["gemeinsam"].get(x) or a1["felder"][x] for x in ("lifetime_years", "interval_months",
                                                                              "lifetime_source"))
            assert lj["wert"] == 5 and not lj["vorbelegt"] and recherche.NICHT_SICHER in lj["vermerk"], lj      # A2
            assert iv["vorbelegt"] and iv["wert"] == 12 and iv["zitat"] and "anleitung" in iv["quelle_url"] \
                and recherche.NICHT_SICHER in iv["vermerk"], iv
            assert not q["vorbelegt"] and "anleitung" in q["quelle_url"], q
            assert not dateien["anleitung.pdf"]["vorgewaehlt"] and dateien["anleitung.pdf"]["anbieten"]
            nr1, nr2 = a1["felder"]["article_no"], a2["felder"]["article_no"]
            assert nr1["beleg"] == "hersteller" and nr1["vorbelegt"], nr1
            assert nr2["beleg"] == "nur_identifikation" and not nr2["vorbelegt"] \
                and recherche.NICHT_ABGERUFEN in nr2["vermerk"], nr2
            with app.app_context():
                erg = json.loads(ki.zeile(z["id"])["ergebnis_json"])["ergebnis"]
                assert erg["abgerufen"] == [server.url("hersteller.test", "/produkt")], erg["abgerufen"]
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Dokumentprüfung nach Ausweichen, „unklar“ und abgerufene Seiten bestanden.")


# --- 3. Der Lauf an einer Produktmeldung: Anfrage, Vorschlag, Übernahme -------------------------------------------------


def melden(k, gid, **f):
    d = dict({"manufacturer": "Hersteller", "model": "Rettungsgurt Probe", "article_no": "PR-1", "norm": "EN 813",
              "folder_id": gid, "note": "Gehört Max Platzhalter, bitte schnell",
              "links": "https://hersteller.test/produkt?ref=haendler\nhttps://haendler.test/angebot?id=5"}, **f)
    r = k["wart"].post("/api/material/meldungen", json=d, headers=H)
    assert r.status_code == 201, r.get_json()
    return r.json["meldung"]["id"]


def warten(mid, app, sekunden=30):
    from app import ki
    from app.material.services import recherche
    with app.app_context():
        z = recherche._lauf(mid)
    assert ki.warten(z["id"], sekunden), "Recherche nicht fertig"
    with app.app_context():
        return ki.zeile(z["id"])


def _starten(k, mid, a):
    from app import ki
    alt = einsetzen(a)
    try:
        r = k["katalog"].post(f"/api/material/meldungen/{mid}/recherche", headers=H,
                              json={"domains": ["hersteller.test"]})
        assert r.status_code == 202, r.get_json()
    except BaseException:
        ki.CLIENT = alt
        raise
    return alt


# Herkunft: test_material_recherche::test_lauf_und_uebernahme
def test_lauf_und_uebernahme():
    from app import ki
    from app.material.services import meldung, recherche
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
        os.environ.pop("MATERIAL_RECHERCHE_JE_MONAT", None)
        server, bild = netz_server(tmp)
        alt_netz = netz_einsetzen(server)
        post = []
        alt_mail = mails_abfangen(meldung, lambda an, betreff, inhalt: post.append((an, betreff, inhalt)) or True)
        stand = {"geprueft": []}
        try:
            app, k, ids, gid = recherche_welt(os.path.join(tmp, "daten"))
            kat = k["katalog"]
            # PR-9 steht schon im Katalog (Dublette über die Artikelnummer beim selben Hersteller).
            r = kat.post("/api/material/produkte", json={"category_id": ids["gurte"], "manufacturer": "Hersteller",
                                                         "model": "Rettungsgurt Probe", "article_no": "PR-9",
                                                         "material_kind": "textil", "lifetime_years": 10})
            assert r.status_code == 201, r.get_json()
            mid = melden(k, gid)
            # Startdaten: Domains aus den Links mit dem Herstellernamen, Bemerkung zur Kontrolle, was hinausgeht.
            r = kat.get(f"/api/material/meldungen/{mid}/recherche")
            assert r.status_code == 200 and r.json["recherche"] is None and r.json["moeglich"]["an"], r.get_json()
            assert r.json["start"]["domains"] == ["hersteller.test"] and r.json["start"]["fotos"] == 0
            ds = r.json["start"]["datenschutz"]
            assert r.json["start"]["bemerkung"].startswith("Gehört") and "Anthropic" in ds["titel"] \
                and len(ds["gesendet"]) == 4 and ds["nie"].startswith("Nie:"), ds
            assert r.json["start"]["links"] == ["https://hersteller.test/produkt", "https://haendler.test/angebot"]
            # Eingaben
            for falsch, teil in (({"domains": []}, "1 bis 3"), ({"domains": ["a.test", "b.test", "c.test", "d.test"]},
                                                                  "1 bis 3"),
                                 ({"domains": ["localhost"]}, "keine Domain"), ({"domains": "x"}, "keine Domain"),
                                 ({"domains": ["hersteller.test"], "fotos": "vielleicht"}, "ja oder nein")):
                r = kat.post(f"/api/material/meldungen/{mid}/recherche", json=falsch, headers=H)
                assert r.status_code == 400 and teil in r.json["error"], (falsch, r.get_json())

            a = Attrappe(antworter(server, ids["gurte"], stand))
            alt = einsetzen(a)
            try:
                r = kat.post(f"/api/material/meldungen/{mid}/recherche", headers=H,
                             json={"domains": ["https://www.hersteller.test/"], "fotos": False, "bemerkung": False})
                assert r.status_code == 202 and r.json["recherche"]["status"] in ("wartet", "laeuft", "fertig"), \
                    r.get_json()
                z = warten(mid, app)
            finally:
                ki.CLIENT = alt
            assert z["status"] == "fertig", dict(z)

            # Was an die API ging – und was nie.
            erste = a.anfragen[0]
            assert erste["model"] == "claude-opus-5-5" and erste["betas"] == ["server-side-fallback-2026-07-01"] \
                and erste["fallbacks"] == "default" and erste["thinking"] == {"type": "adaptive"} \
                and erste["output_config"] == {"effort": "high"} and "tool_choice" not in erste \
                and erste["cache_control"] == {"type": "ephemeral"} \
                and erste["system"][0]["cache_control"] == {"type": "ephemeral"}, sorted(erste)
            werkzeuge = {w["name"]: w for w in erste["tools"]}
            assert werkzeuge["web_search"] == {"type": "web_search_20260209", "name": "web_search", "max_uses": 8}
            assert werkzeuge["web_fetch"]["allowed_domains"] == ["haendler.test", "hersteller.test"] \
                and werkzeuge["web_fetch"]["max_uses"] == 12
            assert werkzeuge["ergebnis_abgeben"]["eager_input_streaming"] is True \
                and "strict" not in werkzeuge["ergebnis_abgeben"]
            assert "Katalogregeln" in erste["system"][0]["text"] and "## Felder" in erste["system"][0]["text"] \
                and "/home/" not in erste["system"][0]["text"]
            gesendet = json.dumps([x for x in erste["messages"]], ensure_ascii=False, default=str)
            for nie in ("wart@example.org", "OG Musterstadt", "Max Platzhalter", "katalog@example.org", "?ref=", "?id="):
                assert nie not in gesendet, nie
            nutzer = erste["messages"][0]["content"][-1]["text"]
            assert "Hersteller: Hersteller" in nutzer and "Artikelnummer: PR-1" in nutzer \
                and f"{ids['gurte']}: PSA gegen Absturz / Gurte" in nutzer and "https://hersteller.test/" in nutzer \
                and "PR-9 – Rettungsgurt Probe" in nutzer, nutzer
            assert not [b for b in erste["messages"][0]["content"] if b["type"] == "image"]
            # Der Schemaverstoß ging mit is_error und der Fehlerliste zurück; danach das gültige Ergebnis.
            zurueck = a.anfragen[1]["messages"][-1]["content"][0]
            assert zurueck["is_error"] and "ausfuehrungen" in zurueck["content"], zurueck
            # Dokumentprüfung: je geladenem PDF ein Aufruf mit Structured Output, ohne Werkzeuge, PDF als Dokument.
            pruef = [x for x in a.anfragen if (x.get("output_config") or {}).get("format")]
            assert len(pruef) == 3 and all("tools" not in x and x["messages"][0]["content"][0]["type"] == "document"
                                           for x in pruef), len(pruef)
            assert sorted(u.rsplit("/", 1)[1] for u in stand["geprueft"]) == ["alt.pdf", "anleitung.pdf",
                                                                               "erklaerung.pdf"]
            eingabe = json.loads(z["eingabe_json"])
            assert eingabe["domains"] == ["hersteller.test"] and not eingabe["bemerkung"] \
                and "bemerkung" not in eingabe["meldung"] and eingabe["fotos"] == []

            # Der Vorschlag.
            r = kat.get(f"/api/material/meldungen/{mid}/recherche")
            st = r.json["recherche"]
            v = st["vorschlag"]
            assert st["status"] == "fertig" and st["kosten_cent"] == ki.kosten_cent(json.loads(z["usage_json"])) \
                and st["kosten"].startswith("ca. ") and st["ausweichmodell"] is None, st
            g = v["gemeinsam"]
            assert g["manufacturer"]["wert"] == "Hersteller" and g["category_id"]["wert"] == ids["gurte"] \
                and g["material_kind"]["wert"] == "textil"
            # Lebensdauer textil = min(12, 10) mit Fundstelle aus der Anleitung; Intervall 12 mit Zitat.
            assert g["lifetime_years"]["wert"] == 10 and "höchstens 10" in g["lifetime_years"]["vermerk"], g
            assert g["lifetime_source"]["wert"] == ("Gebrauchsanleitung Probe, Version A-2024, S. 4: „Lebensdauer: 12 "
                                                    "Jahre ab Herstellung“"), g["lifetime_source"]
            assert g["interval_months"]["wert"] == 12 and g["interval_months"]["zitat"]
            dateien = {f["url"].rsplit("/", 1)[1]: f for f in v["dateien"]}
            assert set(dateien) == {"anleitung.pdf", "erklaerung.pdf", "alt.pdf", "blatt.pdf", "seite.pdf", "bild.jpg"}, \
                set(dateien)
            # Gleiche SHA-256 (Datenblatt = Anleitung): ein Eintrag, die zweite Art als „auch_als“.
            assert dateien["anleitung.pdf"]["auch_als"] == ["datenblatt"]
            assert dateien["blatt.pdf"]["datei"] is False and "Herstellerseite" in dateien["blatt.pdf"]["fehler"]
            assert dateien["seite.pdf"]["datei"] is False and "Seite statt Datei" in dateien["seite.pdf"]["fehler"]
            alt_f = dateien["alt.pdf"]
            assert alt_f["quelle"] == "webarchiv" and alt_f["stand"] == "2024-05-01" and not alt_f["anbieten"] \
                and alt_f["pruefung"]["begruendung"] == "anderes Modell", alt_f            # F3 A
            erkl = dateien["erklaerung.pdf"]
            assert erkl["anbieten"] and erkl["vorgewaehlt"] and erkl["version"] == "DoC 7" \
                and erkl["gueltig_ab"] == "2024-03-01" and erkl["gehoert_zu"] == [1], erkl
            assert dateien["bild.jpg"]["art"] == "produktbild" and dateien["bild.jpg"]["gehoert_zu"] == [1]
            a1, a2, a3 = v["ausfuehrungen"]
            # Norm: PR-1 mit Erklärung (Normen mit Jahr + Zusatz der Seite, ohne CE, UKCA zuletzt); PR-2 nur die Seite.
            assert a1["felder"]["norm"]["wert"] == "EN 813:2008, EN 12277:2015, UIAA, UKCA", a1["felder"]["norm"]
            assert a2["felder"]["norm"]["wert"] == "EN 813, UIAA, UKCA" \
                and "ohne Konformitätserklärung" in a2["felder"]["norm"]["vermerk"], a2["felder"]["norm"]
            assert any("außer Typ D" in h for h in v["hinweise"]), v["hinweise"]
            # Werte von Händlerseiten werden nie vorbelegt.
            assert a2["felder"]["description"]["beleg"] == "nur_identifikation" \
                and not a2["felder"]["description"]["vorbelegt"]
            assert a1["felder"]["article_no"]["vorbelegt"] and a1["felder"]["description"]["wert"] == "Gr. M/L"
            assert a1["anlegbar"] and a2["anlegbar"] and not a3["anlegbar"] and "PR-9" in a3["im_katalog"]["name"]
            assert a1["bild"] == dateien["bild.jpg"]["n"] and a2["bild"] is None
            assert dateien["anleitung.pdf"]["n"] in a1["dateien"] and dateien["anleitung.pdf"]["n"] in a2["dateien"]
            assert dateien["erklaerung.pdf"]["n"] in a1["dateien"] and dateien["erklaerung.pdf"]["n"] not in a2["dateien"]
            assert v["rueckfragen"] == ["Gibt es eine deutsche Prüfanweisung?"]
            # Liste: „recherche“ nur für die Material-Verwaltung.
            r = kat.get("/api/material/meldungen")
            m = next(x for x in r.json["meldungen"] if x["id"] == mid)
            assert m["recherche"]["status"] == "fertig" and "vorschlag" not in m["recherche"] \
                and r.json["recherche_moeglich"]["an"], r.json.get("recherche_moeglich")
            for wer in ("wart", "fuehrung"):
                r = k[wer].get("/api/material/meldungen", query_string={"eigene": "0"})
                assert r.status_code == 200 and "recherche_moeglich" not in r.json \
                    and all("recherche" not in x for x in r.json["meldungen"]), wer
            # Datei ausliefern: nur die Material-Verwaltung, mit strengen Kopfzeilen.
            n = dateien["anleitung.pdf"]["n"]
            r = kat.get(f"/api/material/meldungen/{mid}/recherche/dateien/{n}")
            assert r.status_code == 200 and r.data == PDF_A and r.mimetype == "application/pdf"
            assert "sandbox" in r.headers["Content-Security-Policy"] and r.headers["X-Content-Type-Options"] == "nosniff" \
                and "no-store" in r.headers["Cache-Control"], dict(r.headers)
            for wer, code in (("wart", 403), ("fuehrung", 403), ("pruefer", 403), ("nutzer", 403)):
                assert k[wer].get(f"/api/material/meldungen/{mid}/recherche/dateien/{n}").status_code == code, wer
            assert app.test_client().get(f"/api/material/meldungen/{mid}/recherche/dateien/{n}").status_code == 401
            assert kat.get(f"/api/material/meldungen/{mid}/recherche/dateien/999").status_code == 404
            assert kat.get(f"/api/material/meldungen/{mid}/recherche/dateien/{dateien['alt.pdf']['n']}").status_code \
                in (200, 404)

            # Übernehmen: die dritte Ausführung steht schon im Katalog.
            gem = {"manufacturer": "Hersteller", "model": "Rettungsgurt Probe", "category_id": ids["gurte"],
                   "material_kind": "textil", "lifetime_years": 10, "interval_months": 12,
                   "lifetime_source": g["lifetime_source"]["wert"]}
            n_anl, n_erkl = dateien["anleitung.pdf"]["n"], dateien["erklaerung.pdf"]["n"]
            wahl = [{"nr": 1, "article_no": "PR-1", "description": "Gr. M/L", "norm": a1["felder"]["norm"]["wert"],
                     "dateien": [n_anl, n_erkl], "bild": True},
                    {"nr": 2, "article_no": "PR-2", "description": "Gr. XL", "norm": a2["felder"]["norm"]["wert"],
                     "dateien": [n_anl]}]
            url = f"/api/material/meldungen/{mid}/recherche/uebernehmen"
            r = kat.post(url, json={"gemeinsam": gem, "ausfuehrungen": wahl + [{"nr": 3, "article_no": "PR-9"}]},
                         headers=H)
            assert r.status_code == 409 and "Ausführung 3 steht schon im Katalog" in r.json["error"], r.get_json()
            for falsch, teil in (({"ausfuehrungen": wahl}, "gemeinsam"), ({"gemeinsam": gem, "ausfuehrungen": []},
                                                                           "mindestens eine"),
                                 ({"gemeinsam": gem, "ausfuehrungen": [{"nr": 7}]}, "Unbekannte Ausführung"),
                                 ({"gemeinsam": gem, "ausfuehrungen": [wahl[0], wahl[0]]}, "doppelt"),
                                 ({"gemeinsam": gem, "ausfuehrungen": [dict(wahl[1], bild=True)]}, "kein Bild"),
                                 ({"gemeinsam": gem, "ausfuehrungen": [dict(wahl[1], dateien=[alt_f["n"]])]},
                                  "nicht angebotene"),
                                 ({"gemeinsam": dict(gem, lifetime_years=None),
                                   "ausfuehrungen": [wahl[0]]}, "Ausführung 1 (PR-1): Bei textilem Material ist die Lebensdauer Pflicht")):
                r = kat.post(url, json=falsch, headers=H)
                assert r.status_code in (400, 409) and teil in r.json["error"], (teil, r.get_json())
            with app.app_context():
                from app import db
                assert db.query("SELECT COUNT(*) AS n FROM mat_product WHERE manufacturer = 'Hersteller'",
                                one=True)["n"] == 1, "eine gescheiterte Übernahme hat etwas angelegt"
                assert meldung.meldung(mid)["status"] == "offen"
            # Teilfehler: die Datei der Erklärung fehlt beim Anhängen.
            ordner = os.path.join(app.config["DATA_DIR"], "ki", str(z["id"]))
            pfad_erkl = os.path.join(ordner, erkl["sha256"] + ".pdf")
            beiseite = pfad_erkl + ".beiseite"
            os.rename(pfad_erkl, beiseite)
            post.clear()
            r = kat.post(url, json={"gemeinsam": gem, "ausfuehrungen": wahl, "antwort": "Danke!"}, headers=H)
            assert r.status_code == 201, r.get_json()
            produkte = {p["article_no"]: p for p in r.json["produkte"]}
            assert set(produkte) == {"PR-1", "PR-2"} and r.json["meldung"]["status"] == "eingepflegt"
            assert r.json["meldung"]["produkt"]["article_no"] == "PR-1"                # die gemeldete Nummer
            an = r.json["anhaengen"]
            assert an["angehaengt"] == 3 and an["uebersprungen"] == 0 and len(an["fehler"]) == 1 \
                and an["fehler"][0]["datei"] == n_erkl and "von Hand" in an["fehler"][0]["fehler"], an
            assert r.json["recherche"]["status"] == "uebernommen"
            p1, p2 = produkte["PR-1"], produkte["PR-2"]
            assert p1["norm"] == "EN 813:2008, EN 12277:2015, UIAA, UKCA" and p1["description"] == "Gr. M/L" \
                and p1["lifetime_years"] == 10 and p1["bild"] and not p2["bild"], p1
            # Mail an den Melder nennt beide Produkte.
            assert len(post) == 1 and post[0][0] == "wart@example.org" and "PR-1" in post[0][2] \
                and "PR-2" in post[0][2] and "mehreren Ausführungen" in post[0][2], post
            os.rename(beiseite, pfad_erkl)
            # Nachladen: hängt nur das Fehlende an; ein zweites Mal überspringt alles; „Übernehmen“ erneut ebenso.
            r = kat.post(f"/api/material/meldungen/{mid}/recherche/nachladen", headers=H)
            assert r.status_code == 200 and r.json["anhaengen"] == {"angehaengt": 1, "uebersprungen": 3, "fehler": []}, \
                r.get_json()
            r = kat.post(url, json={}, headers=H)
            assert r.status_code == 200 and r.json["anhaengen"]["angehaengt"] == 0 \
                and r.json["anhaengen"]["uebersprungen"] == 4, r.get_json()
            with app.app_context():
                docs = db.query("SELECT product_id, kind, file_path, sha256, version, valid_from FROM mat_product_document"
                                " WHERE product_id IN (?, ?) ORDER BY product_id, kind", (p1["id"], p2["id"]))
                assert [(d["product_id"], d["kind"]) for d in docs] == [
                    (p1["id"], "gebrauchsanleitung"), (p1["id"], "konformitaetserklaerung"),
                    (p2["id"], "gebrauchsanleitung")], docs
                assert docs[0]["file_path"] == docs[2]["file_path"]                      # liegt einmal auf der Platte
                assert docs[1]["version"] == "DoC 7" and docs[1]["valid_from"] == "2024-03-01"
                m_row = meldung.meldung(mid)
                assert m_row["product_id"] == p1["id"]
                eintraege = db.query("SELECT entity, action, after_json FROM mat_audit WHERE entity IN ('request', "
                                     "'recherche') AND entity_id = ? ORDER BY id", (mid,))
                aktionen = [(e["entity"], e["action"]) for e in eintraege]
                assert aktionen == [("request", "angelegt"), ("recherche", "recherche_gestartet"),
                                    ("recherche", "recherche_beendet"), ("request", "eingepflegt"),
                                    ("recherche", "recherche_uebernommen")], aktionen
                assert json.loads(eintraege[3]["after_json"])["produkte"] == [p1["id"], p2["id"]]
                uebernommen = json.loads(eintraege[4]["after_json"])
                assert uebernommen["produkte"] == [p1["id"], p2["id"]] \
                    and any(x.startswith("Konformitätserklärung: ") for x in uebernommen["dateien"]), uebernommen
                beendet = json.loads(eintraege[2]["after_json"])
                assert beendet["status"] == "fertig" and beendet["dateien"] == 4 and "kosten" not in beendet, beendet
            # Journal am Produkt: Einträge der Recherche nur für die Material-Verwaltung.
            j = kat.get(f"/api/material/produkte/{p1['id']}").json["produkt"]["journal"]
            assert any(e["entity"] == "recherche" for e in j), [e["entity"] for e in j]
            jw = k["wart"].get(f"/api/material/produkte/{p1['id']}").json["produkt"]["journal"]
            assert any(e["entity"] == "request" for e in jw) and not any(e["entity"] == "recherche" for e in jw)
            # Auch am zweiten Produkt aus derselben Meldung stehen Meldung und Recherche.
            j2 = kat.get(f"/api/material/produkte/{p2['id']}").json["produkt"]["journal"]
            assert {e["entity"] for e in j2} >= {"product", "document", "request", "recherche"}, {e["entity"] for e in j2}
            # Die Liste nennt die angelegten Produkte (Satz an der Karte, Oberfläche vom 21.11.2026) – ein gelöschtes nicht
            # mehr, auch wenn SQLite seine Kennung einem neueren Produkt gibt.
            liste = kat.get("/api/material/meldungen?status=erledigt").json["meldungen"]
            lauf_kurz = next(x for x in liste if x["id"] == mid)["recherche"]
            assert [p["id"] for p in lauf_kurz["produkte"]] == [p1["id"], p2["id"]] \
                and lauf_kurz["produkte"][1]["article_no"] == "PR-2", lauf_kurz
            assert kat.delete(f"/api/material/produkte/{p2['id']}", headers=H).status_code == 200
            neu = kat.post("/api/material/produkte", json={"category_id": ids["gurte"], "manufacturer": "Andere",
                                                            "model": "Platzhalter", "material_kind": "textil",
                                                            "lifetime_years": 10}, headers=H).json["produkt"]
            with app.app_context():
                db.execute("UPDATE mat_product SET created_at = '2099-01-01T00:00:00+00:00' WHERE id = ?", (neu["id"],))
            r = kat.get(f"/api/material/meldungen/{mid}/recherche").json["recherche"]
            assert [p["id"] for p in r["produkte"]] == [p1["id"]], (neu["id"], p2["id"], r["produkte"])
            # Nach der Übernahme kein neuer Start (Meldung erledigt).
            r = kat.post(f"/api/material/meldungen/{mid}/recherche", json={"domains": ["hersteller.test"]}, headers=H)
            assert r.status_code == 409 and "erledigt" in r.json["error"]
            # Tageslauf: Die Dateien bleiben 30 Tage nach dem Erledigen, danach gehen sie.
            with app.app_context():
                recherche.aufraeumen()
                assert os.path.isdir(ordner)
                db.execute("UPDATE mat_product_request SET resolved_at = '2020-01-01T00:00:00+00:00' WHERE id = ?",
                           (mid,))
                recherche.aufraeumen()
                assert not os.path.isdir(ordner)
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Lauf, Vorschlag und Mehrfach-Übernahme bestanden.")


def abgelehnt_400(meldung):
    """Eine echte BadRequestError des SDK (MockTransport, kein Netz) mit dieser Meldung der Schnittstelle."""
    import anthropic
    import httpx2
    from test_ki import _echter_client
    client = _echter_client(lambda _r: httpx2.Response(400, headers={"request-id": "req_probe"}, json={
        "type": "error", "error": {"type": "invalid_request_error", "message": meldung}}), [])
    try:
        with client.beta.messages.stream(model="claude-opus-5-5", max_tokens=10,
                                         messages=[{"role": "user", "content": "x"}]) as s:
            s.get_final_message()
    except anthropic.BadRequestError as exc:
        return exc
    raise AssertionError("Die Attrappe hat keine 400 geliefert.")


GESPERRT = "The following domains are not accessible to our user agent: [{}]. Read more: https://support.anthropic.com/x"


# Herkunft: test_material_recherche::test_von_anthropic_gesperrte_domains
def test_von_anthropic_gesperrte_domains():
    """23.11.2026 auf dev: Anthropic lehnt web.archive.org in allowed_domains von web_fetch mit 400 ab. Das Webarchiv
    geht deshalb nicht mehr hinaus; lehnt Anthropic eine weitere Domain so ab, läuft der Aufruf ohne sie neu (vermerkt
    in der Eingabe und als Hinweis im Vorschlag), ohne abrufbare Domain ganz ohne web_fetch. Jede andere 400 bleibt
    ein Fehler."""
    from app import ki
    from app.material.services import meldung
    import anthropic
    # Die Meldung der Schnittstelle, wie sie das SDK liefert – und nur sie.
    exc = abgelehnt_400(GESPERRT.format("'web.archive.org', \"Hersteller.test\""))
    assert ki.gesperrte_domains(exc) == ["web.archive.org", "hersteller.test"], str(exc)
    assert ki.gesperrte_domains(abgelehnt_400("max_tokens: too large")) == []
    assert ki.gesperrte_domains(ValueError(GESPERRT.format("'a.test'"))) == []
    assert issubclass(anthropic.BadRequestError, anthropic.APIStatusError)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
        os.environ.pop("MATERIAL_RECHERCHE_JE_MONAT", None)
        server, _bild = netz_server(tmp)
        alt_netz = netz_einsetzen(server)
        alt_mail = mails_abfangen(meldung)
        try:
            app, k, ids, gid = recherche_welt(os.path.join(tmp, "daten"))
            kat = k["katalog"]
            mid = melden(k, gid)
            basis = f"/api/material/meldungen/{mid}/recherche"

            def lauf(*vorweg):
                """Ein Lauf, dessen erste Anfragen mit den Ausnahmen in vorweg scheitern; danach die übliche Probe."""
                normal = antworter(server, ids["gurte"], {"geprueft": []})
                a = Attrappe(lambda anf, nr: vorweg[nr] if nr < len(vorweg) else normal(anf, nr - len(vorweg)))
                alt = einsetzen(a)
                try:
                    r = kat.post(basis, json={"domains": ["hersteller.test"]}, headers=H)
                    assert r.status_code == 202, r.get_json()
                    z = warten(mid, app)
                finally:
                    ki.CLIENT = alt
                return a, z

            # Ohne Webarchiv: abrufbar sind nur die Herstellerdomain und die Domain eines Links der Meldung.
            a, z = lauf()
            assert z["status"] == "fertig", dict(z)
            erste = {w["name"]: w for w in a.anfragen[0]["tools"]}
            assert erste["web_fetch"]["allowed_domains"] == ["haendler.test", "hersteller.test"], erste["web_fetch"]
            anweisung = a.anfragen[0]["system"][0]["text"]
            assert "kann web_fetch nicht lesen" in anweisung and "der Server lädt sie selbst" in anweisung
            assert "abruf_gesperrt" not in json.loads(z["eingabe_json"])

            # Anthropic sperrt die Herstellerdomain: ein Neuversuch ohne sie, vermerkt, Hinweis im Vorschlag.
            a, z = lauf(abgelehnt_400(GESPERRT.format("'hersteller.test'")))
            assert z["status"] == "fertig", dict(z)
            zweite = {w["name"]: w for w in a.anfragen[1]["tools"]}
            assert zweite["web_fetch"]["allowed_domains"] == ["haendler.test"], zweite["web_fetch"]
            assert len(a.anfragen[1]["messages"]) == 1, "Der Neuversuch beginnt von vorn."
            nutzer = a.anfragen[1]["messages"][0]["content"][-1]["text"]
            assert "nicht abrufen (von Anthropic gesperrt): hersteller.test." in nutzer, nutzer
            eingabe = json.loads(z["eingabe_json"])
            assert eingabe["abruf_domains"] == ["haendler.test"] and eingabe["abruf_gesperrt"] == ["hersteller.test"] \
                and eingabe["domains"] == ["hersteller.test"], eingabe
            st = kat.get(basis).json["recherche"]
            assert st["eingabe"]["abruf_gesperrt"] == ["hersteller.test"], st["eingabe"]
            assert any(h.startswith("Anthropic sperrt den Abruf von hersteller.test") for h in st["vorschlag"]["hinweise"]), \
                st["vorschlag"]["hinweise"]
            # Der Server lädt die Dateien von der Herstellerdomain trotzdem selbst.
            assert any(f["datei"] and "hersteller.test" in f["url"] for f in st["vorschlag"]["dateien"])

            # Nacheinander beide Domains gesperrt: zuletzt ganz ohne web_fetch.
            a, z = lauf(abgelehnt_400(GESPERRT.format("'hersteller.test'")),
                        abgelehnt_400(GESPERRT.format("'haendler.test'")))
            assert z["status"] == "fertig", dict(z)
            assert [w["name"] for w in a.anfragen[2]["tools"]] == ["web_search", "ergebnis_abgeben"], a.anfragen[2]
            eingabe = json.loads(z["eingabe_json"])
            assert eingabe["abruf_domains"] == [] and eingabe["abruf_gesperrt"] == ["haendler.test", "hersteller.test"]

            # Eine andere 400, oder eine gesperrte Domain, die gar nicht hinausging: Fehler, kein Neuversuch.
            # Der Anfang der Meldung steht in der Statuszeile (seit dem 23.11.2026, ki.fehlertext).
            for meldung in ("tools.1: unknown field", GESPERRT.format("'web.archive.org'")):
                a, z = lauf(abgelehnt_400(meldung))
                assert z["status"] == "fehlgeschlagen" and len(a.anfragen) == 1 \
                    and z["fehler"] == f"Die Schnittstelle hat die Anfrage abgelehnt: „{meldung}“ (mehr im Protokoll " \
                                       "des Servers).", dict(z)
                assert kat.get(basis).json["recherche"]["fehler"] == z["fehler"]
                assert "abruf_gesperrt" not in json.loads(z["eingabe_json"])
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Von Anthropic gesperrte Domains bestanden.")


# Herkunft: test_material_recherche_robust::test_uebernahme_robust
def test_uebernahme_robust():
    """A3: Ein inzwischen gelöschtes Produkt (PR-9) lässt sich aus dem Vorschlag anlegen – es zählt der Katalog von
    jetzt. S4: Zwei gleichzeitige „Nachladen“ hängen dieselbe Datei nur einmal an. O1: Ein Produkt mit wieder vergebener
    Kennung bekommt beim Nachladen nichts („Das Produkt gibt es nicht mehr.“)."""
    from app import db, ki
    from app.material.services import katalog, meldung
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        alt_mail = mails_abfangen(meldung)
        kat = k["katalog"]
        try:
            r = kat.post("/api/material/produkte", json={"category_id": ids["gurte"], "manufacturer": "Hersteller",
                                                         "model": "Rettungsgurt Probe", "article_no": "PR-9",
                                                         "material_kind": "textil", "lifetime_years": 10}, headers=H)
            pr9 = r.json["produkt"]["id"]
            mid = melden(k, gid)
            alt = _starten(k, mid, Attrappe(antworter(server, ids["gurte"], {"geprueft": []})))
            try:
                z = warten(mid, app)
            finally:
                ki.CLIENT = alt
            v = kat.get(f"/api/material/meldungen/{mid}/recherche").json["recherche"]["vorschlag"]
            assert not v["ausfuehrungen"][2]["anlegbar"]
            # V2: Ohne Schlüssel bleiben Vorschlag, Dateien und Statuszeile lesbar; nur der Start fehlt.
            os.environ.pop("ANTHROPIC_API_KEY")
            try:
                r = kat.get(f"/api/material/meldungen/{mid}/recherche")
                assert r.status_code == 200 and r.json["recherche"]["vorschlag"] and r.json["start"] is None, r.json
                assert kat.get(f"/api/material/meldungen/{mid}/recherche/dateien/1").status_code == 200
                liste = kat.get("/api/material/meldungen").json
                assert "recherche_moeglich" not in liste \
                    and next(x for x in liste["meldungen"] if x["id"] == mid)["recherche"]["status"] == "fertig"
                assert kat.post(f"/api/material/meldungen/{mid}/recherche", headers=H,
                                json={"domains": ["hersteller.test"]}).status_code == 503
            finally:
                os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
            assert kat.delete(f"/api/material/produkte/{pr9}", headers=H).status_code == 200
            v = kat.get(f"/api/material/meldungen/{mid}/recherche").json["recherche"]["vorschlag"]
            assert v["ausfuehrungen"][2]["anlegbar"] and v["ausfuehrungen"][2]["im_katalog"] is None, v["ausfuehrungen"][2]
            dateien = {f["url"].rsplit("/", 1)[1]: f for f in v["dateien"]}
            n_anl, n_erkl = dateien["anleitung.pdf"]["n"], dateien["erklaerung.pdf"]["n"]
            gem = {"manufacturer": "Hersteller", "model": "Rettungsgurt Probe", "category_id": ids["gurte"],
                   "material_kind": "textil", "lifetime_years": 10, "interval_months": 12}
            # Die Erklärung fehlt beim Übernehmen (beiseite gelegt) – sie kommt mit dem Nachladen.
            ordner = os.path.join(app.config["DATA_DIR"], "ki", str(z["id"]))
            pfad_erkl = os.path.join(ordner, dateien["erklaerung.pdf"]["sha256"] + ".pdf")
            os.rename(pfad_erkl, pfad_erkl + ".beiseite")
            r = kat.post(f"/api/material/meldungen/{mid}/recherche/uebernehmen", headers=H, json={
                "gemeinsam": gem, "ausfuehrungen": [{"nr": 3, "article_no": "PR-9", "dateien": [n_anl, n_erkl]},
                                                    {"nr": 1, "article_no": "PR-1", "dateien": [n_anl, n_erkl]}]})
            assert r.status_code == 201 and len(r.json["anhaengen"]["fehler"]) == 2, r.get_json()          # A3
            produkte = {p["article_no"]: p["id"] for p in r.json["produkte"]}
            assert kat.get(f"/api/material/meldungen/{mid}/recherche").json["recherche"]["fehlt"] == 2       # V5
            os.rename(pfad_erkl + ".beiseite", pfad_erkl)
            # S4: zwei gleichzeitige „Nachladen“ – das Fenster zwischen „schon da?“ und dem Einfügen gedehnt.
            original = katalog._datei_schreiben

            def langsam(*a, **kw):
                time.sleep(0.4)
                return original(*a, **kw)
            katalog._datei_schreiben = langsam
            zweiter = anmelden(app, "katalog@example.org", "passwort1")
            antworten = {}

            def klick(name, c, warten_s):
                time.sleep(warten_s)
                r = c.post(f"/api/material/meldungen/{mid}/recherche/nachladen", headers=H)
                antworten[name] = (r.status_code, r.get_json()["anhaengen"])
            faeden = [threading.Thread(target=klick, args=("a", kat, 0)),
                      threading.Thread(target=klick, args=("b", zweiter, 0.1))]
            try:
                for f in faeden:
                    f.start()
                for f in faeden:
                    f.join(30)
            finally:
                katalog._datei_schreiben = original
            assert {x[0] for x in antworten.values()} == {200}, antworten
            assert sum(x[1]["angehaengt"] for x in antworten.values()) == 2, antworten
            with app.app_context():
                for pid in produkte.values():
                    arten = [d["kind"] for d in db.query("SELECT kind FROM mat_product_document WHERE product_id = ? "
                                                         "ORDER BY kind", (pid,))]
                    assert arten == ["gebrauchsanleitung", "konformitaetserklaerung"], (pid, arten)
            assert kat.get(f"/api/material/meldungen/{mid}/recherche").json["recherche"]["fehlt"] == 0
            # O1: PR-1 löschen, ein neues Produkt bekommt dieselbe Kennung (SQLite ohne AUTOINCREMENT).
            pid1 = produkte["PR-1"]
            with app.app_context():
                assert pid1 == db.query("SELECT MAX(id) AS n FROM mat_product", one=True)["n"]
            assert kat.delete(f"/api/material/produkte/{pid1}", headers=H).status_code == 200
            neu = kat.post("/api/material/produkte", json={"category_id": ids["gurte"], "manufacturer": "Andere",
                                                            "model": "Platzhalter", "material_kind": "textil",
                                                            "lifetime_years": 10}, headers=H).json["produkt"]["id"]
            assert neu == pid1, (neu, pid1)
            with app.app_context():
                db.execute("UPDATE mat_product SET created_at = '2099-01-01T00:00:00+00:00' WHERE id = ?", (neu,))
            r = kat.post(f"/api/material/meldungen/{mid}/recherche/nachladen", headers=H)
            an = r.json["anhaengen"]
            assert r.status_code == 200 and an["angehaengt"] == 0 \
                and any(f["product_id"] == neu and "gibt es nicht mehr" in f["fehler"] for f in an["fehler"]), an
            with app.app_context():
                assert not db.query("SELECT 1 FROM mat_product_document WHERE product_id = ?", (neu,), one=True)
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Übernahme robust bestanden.")


# --- 4. Rechte und Wechselwirkungen -------------------------------------------------------------------------------------


# Herkunft: test_material_recherche::test_rechte_und_wechselwirkungen
def test_rechte_und_wechselwirkungen():
    """Rechte je Rolle für alle Routen, ohne Schlüssel, Kontingent, eine app-weit, Erledigen bricht ab, Fotos und
    Bemerkung nur mit Häkchen, Meldung löschen, Kontolöschung, dev-zuruecksetzen, dev-bestand-leeren."""
    from app import ki
    from app.material.services import meldung
    alt_puls = ki.PULS_SEK
    ki.PULS_SEK = 0.05
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
        os.environ.pop("MATERIAL_RECHERCHE_JE_MONAT", None)
        alt_mail = mails_abfangen(meldung)
        try:
            app, k, _ids, gid = recherche_welt(os.path.join(tmp, "daten"))
            kat = k["katalog"]
            mid = melden(k, gid)
            r = k["wart"].post("/api/material/meldungen", headers=H, data={
                "manufacturer": "Hersteller", "model": "Seil Probe", "folder_id": str(gid), "note": "Notiz Probe",
                "fotos": (jpeg(), "etikett.jpg")})
            assert r.status_code == 201, r.get_json()
            mid2 = r.json["meldung"]["id"]
            basis = f"/api/material/meldungen/{mid}/recherche"
            wege = [("post", basis, {"domains": ["hersteller.test"]}), ("get", basis, None),
                    ("post", basis + "/abbrechen", None), ("get", basis + "/dateien/1", None),
                    ("post", basis + "/uebernehmen", {}), ("post", basis + "/nachladen", None)]

            def aufruf(c, art, weg, d):
                return getattr(c, art)(weg, json=d, headers=H) if art == "post" else c.get(weg)
            for wer in ("wart", "fuehrung", "pruefer", "nutzer"):
                for art, weg, d in wege:
                    assert aufruf(k[wer], art, weg, d).status_code == 403, (wer, weg)
            for art, weg, d in wege:
                assert aufruf(app.test_client(), art, weg, d).status_code == 401, weg
            # Fremde oder unbekannte Meldung: 404.
            assert kat.get("/api/material/meldungen/99999/recherche").status_code == 404
            assert kat.post("/api/material/meldungen/99999/recherche", json={"domains": ["hersteller.test"]},
                            headers=H).status_code == 404
            # Noch keine Recherche: Abbrechen, Übernehmen, Nachladen, Datei → 404.
            for art, weg, d in wege[2:]:
                assert aufruf(kat, art, weg, d).status_code == 404, weg
            # Ohne Schlüssel: Start und Abbrechen 503 für die Material-Verwaltung; was schon da ist, bleibt lesbar (ohne
            # Aufruf der API – V2 der Browserprüfung): GET 200 ohne Startdaten, die übrigen wie mit Schlüssel (hier 404,
            # es gibt noch keinen Lauf). 403 für alle anderen; die Liste trägt „recherche“, aber kein „recherche_moeglich“.
            os.environ.pop("ANTHROPIC_API_KEY")
            for art, weg, d in wege:
                code = 503 if weg in (basis, basis + "/abbrechen") and art == "post" else 200 if art == "get" \
                    and weg == basis else 404
                assert aufruf(kat, art, weg, d).status_code == code, (weg, code)
                assert aufruf(k["wart"], art, weg, d).status_code == 403, weg
            r = kat.get(basis)
            assert r.json["start"] is None and r.json["moeglich"]["eingerichtet"] is False \
                and not r.json["moeglich"]["an"], r.json
            r = kat.get("/api/material/meldungen")
            assert "recherche_moeglich" not in r.json and all("recherche" in x for x in r.json["meldungen"])
            os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL

            # Eine app-weit: Während eine läuft (hängt), 409 für jede andere Meldung; Erledigen bricht sie ab.
            strom = _Strom(nachricht([text("nie")]), haengen=True)
            a = Attrappe(lambda anfrage, nr: strom)
            alt = einsetzen(a)
            try:
                r = kat.post(basis, json={"domains": ["hersteller.test"], "fotos": True, "bemerkung": True}, headers=H)
                assert r.status_code == 202, r.get_json()
                r = kat.post(f"/api/material/meldungen/{mid2}/recherche", json={"domains": ["hersteller.test"],
                                                                                "fotos": True, "bemerkung": True},
                             headers=H)
                assert r.status_code == 409 and "Es läuft schon eine Recherche zu „Hersteller Rettungsgurt Probe“" \
                    in r.json["error"], r.get_json()
                r = kat.get("/api/material/meldungen")
                assert not r.json["recherche_moeglich"]["an"] and "läuft schon" in r.json["recherche_moeglich"]["grund"]
                assert kat.post(f"/api/material/meldungen/{mid}/ablehnen", json={"antwort": "Doppelt gemeldet."},
                                headers=H).status_code == 200
                z = warten(mid, app)
            finally:
                ki.CLIENT = alt
            # Der Status steht schon auf „abgebrochen“, bevor der Lauf die Verbindung schließt – darauf kurz warten (in
            # der CI am 04.12.2026 einmal knapp verpasst).
            assert z["status"] == "abgebrochen" and strom.geschlossen.wait(5), dict(z)
            # Mit Häkchen: Bemerkung und Foto (EXIF-freie Web-Fassung) gehen mit – und stehen im Nachweis.
            eingabe = json.loads(z["eingabe_json"])
            assert eingabe["bemerkung"] and eingabe["meldung"]["bemerkung"].startswith("Gehört")
            a = Attrappe([nachricht([text("ohne Ergebnis")])] * 2)
            alt = einsetzen(a)
            try:
                r = kat.post(f"/api/material/meldungen/{mid2}/recherche", headers=H,
                             json={"domains": ["hersteller.test"], "fotos": True, "bemerkung": True})
                assert r.status_code == 202, r.get_json()
                z2 = warten(mid2, app)
            finally:
                ki.CLIENT = alt
            assert z2["status"] == "fehlgeschlagen" and "kein Ergebnis" in z2["fehler"], dict(z2)
            inhalt = a.anfragen[0]["messages"][0]["content"]
            bilder = [b for b in inhalt if b["type"] == "image"]
            assert len(bilder) == 1 and "Notiz Probe" in inhalt[-1]["text"]
            from PIL import Image
            import base64
            with Image.open(io.BytesIO(base64.b64decode(bilder[0]["source"]["data"]))) as b:
                assert not dict(b.getexif()) and "exif" not in b.info, b.info
            assert a.anfragen[1]["messages"][-1]["content"].startswith("Bitte gib das Ergebnis")   # einmal nachgefragt
            r = kat.get(f"/api/material/meldungen/{mid2}/recherche")
            assert r.json["recherche"]["status"] == "fehlgeschlagen" and r.json["recherche"]["vorschlag"] is None \
                and r.json["recherche"]["phase"] == "recherche" and r.json["recherche"]["phase_text"] == ""
            assert r.json["recherche"]["eingabe"]["fotos"] == 1 and r.json["start"]["domains"] == ["hersteller.test"]
            # Kontingent erschöpft: 429 mit Monat und Zahlen.
            os.environ["MATERIAL_RECHERCHE_JE_MONAT"] = "2"
            try:
                r = kat.post(f"/api/material/meldungen/{mid2}/recherche", json={"domains": ["hersteller.test"]},
                             headers=H)
                assert r.status_code == 429 and "aufgebraucht" in r.json["error"], r.get_json()
                r = kat.get("/api/material/meldungen")
                rm = r.json["recherche_moeglich"]
                assert not rm["an"] and rm["rest"] == 0 and "aufgebraucht" in rm["grund"], rm
            finally:
                os.environ.pop("MATERIAL_RECHERCHE_JE_MONAT")
            # Meldung löschen (der Melder): Inhalt und Ordner weg, die Zeile bleibt fürs Kontingent.
            with app.app_context():
                os.makedirs(ki.ordner(z2["id"]), exist_ok=True)
            assert k["wart"].delete(f"/api/material/meldungen/{mid2}", headers=H).status_code == 200
            with app.app_context():
                z2 = ki.zeile(z2["id"])
                assert z2["eingabe_json"] == "{}" and z2["ergebnis_json"] is None \
                    and not os.path.isdir(ki.ordner(z2["id"])) and ki.kontingent("mat_recherche")["verbraucht"] == 2
            # Kontolöschung der Material-Verwaltung: Name in den Läufen „(gelöschtes Konto)“.
            uid = next(x["id"] for x in k["adm"].get("/api/admin/users").json["users"]
                       if x["email"] == "katalog@example.org")
            assert k["adm"].delete(f"/api/admin/users/{uid}", headers=H).status_code == 200
            with app.app_context():
                from app import db
                assert {r["gestartet_von_name"] for r in db.query("SELECT gestartet_von_name FROM ki_laeufe")} \
                    == {"(gelöschtes Konto)"}
                fremd = db.execute("INSERT INTO ki_laeufe (art, status, gestartet_am, beendet_am) VALUES "
                                   "('wiki_entwurf', 'fertig', ?, ?)", (db.now(), db.now()))
                os.makedirs(ki.ordner(z["id"]), exist_ok=True)
            # dev-bestand-leeren: Läufe und Journal der Recherche bleiben (entity „recherche“ ist eingeordnet).
            from mat_welt import DEV, leeren_aufrufen
            from mat_welt import dev_umwelt as umwelt
            from mat_welt import zuruecksetzen_aufrufen as aufrufen
            with umwelt(app, **DEV):
                ausgabe, rc = leeren_aufrufen(app, "--ja-bestand-loeschen")
                assert rc == 0, ausgabe
                with app.app_context():
                    assert db.query("SELECT COUNT(*) AS n FROM ki_laeufe", one=True)["n"] == 3
                # dev-zuruecksetzen: Läufe der Recherche und ihre Ordner gehen, andere Arten bleiben.
                ausgabe, rc = aufrufen(app, "--trocken")
                assert rc == 0 and "2 Läufe der Recherche per Claude API" in ausgabe, ausgabe
                ausgabe, rc = aufrufen(app, "--ja-alles-loeschen")
                assert rc == 0 and "2 Läufe der Recherche per Claude API" in ausgabe, ausgabe
            with app.app_context():
                assert [r["id"] for r in db.query("SELECT id FROM ki_laeufe")] == [fremd]
                assert not os.path.isdir(ki.ordner(z["id"]))
        finally:
            mails_zurueck(alt_mail)
            ki.PULS_SEK = alt_puls
    print("Rechte und Wechselwirkungen der Recherche bestanden.")


# Herkunft: test_material_recherche_robust::test_wettlauf_konto_tote
def test_wettlauf_konto_tote():
    """A4: Lehnt jemand die Meldung ab, während der Start noch läuft, bricht der Lauf ab, bevor er etwas fragt.
    A6: Wird das Konto, das gestartet hat, während des Laufs gelöscht, steht „Recherche beendet“ ohne Kennung im
    Journal. Hinweis A2: Ein toter Lauf bekommt „Recherche beendet“ nachgetragen. Hinweis S3: Domains aus Links der
    Meldung sind gekennzeichnet, gemeinsame Endungen werden nicht vorgeschlagen und beim Bestätigen abgelehnt."""
    from app import db, ki
    from app.material.services import meldung, recherche
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        alt_mail = mails_abfangen(meldung)
        kat = k["katalog"]

        def journal(mid):
            with app.app_context():
                return [(r["action"], r["user_id"], r["user_name"], json.loads(r["after_json"] or "{}"))
                        for r in db.query("SELECT * FROM mat_audit WHERE entity = 'recherche' AND entity_id = ? "
                                          "ORDER BY id", (mid,))]
        try:
            # A4
            mid = melden(k, gid)
            orig = recherche.eingabe_bauen

            def eingabe_bauen(m, *a):
                e = orig(m, *a)
                meldung.ablehnen(mid, {"antwort": "Kein PSA-Produkt (Platzhalter)."})
                return e
            recherche.eingabe_bauen = eingabe_bauen
            a = Attrappe(antworter(server, ids["gurte"], {"geprueft": []}))
            try:
                alt = _starten(k, mid, a)
                try:
                    z = warten(mid, app)
                finally:
                    ki.CLIENT = alt
            finally:
                recherche.eingabe_bauen = orig
            assert z["status"] == "abgebrochen" and not a.anfragen and z["kosten_cent"] == 0, (dict(z), len(a.anfragen))
            assert [x[0] for x in journal(mid)] == ["recherche_gestartet", "recherche_beendet"]

            # A6: ein zweites Konto der Material-Verwaltung startet, wird während des Laufs gelöscht.
            zweit, uid = neues_konto(app, "zweit@example.org", rechte={"material": 3})
            mid2 = melden(k, gid, model="Probe Konto")
            weiter = threading.Event()
            basis = antworter(server, ids["gurte"], {"geprueft": []})

            def antwort(anfrage, nr):
                weiter.wait(10)
                return basis(anfrage, nr)
            alt = einsetzen(Attrappe(antwort))
            try:
                r = zweit.post(f"/api/material/meldungen/{mid2}/recherche", headers=H,
                               json={"domains": ["hersteller.test"]})
                assert r.status_code == 202, r.get_json()
                assert k["adm"].delete(f"/api/admin/users/{uid}", headers=H).status_code == 200
                weiter.set()
                z = warten(mid2, app)
            finally:
                ki.CLIENT = alt
            assert z["status"] == "fertig" and z["gestartet_von"] is None, dict(z)
            j = journal(mid2)
            assert [x[0] for x in j] == ["recherche_gestartet", "recherche_beendet"], j
            assert j[1][1] is None and j[1][2] == ki.GELOESCHT and j[1][3]["status"] == "fertig", j

            # Hinweis A2: tote Läufe
            mid3 = melden(k, gid, model="Probe tot")
            with app.app_context():
                alt_zeit = "2026-01-01T00:00:00+00:00"
                tot = db.execute("INSERT INTO ki_laeufe (art, bezug, status, gestartet_von_name, gestartet_am, "
                                 "lebenszeichen_am) VALUES ('mat_recherche', ?, 'laeuft', 'Platzhalter', ?, ?)",
                                 (recherche.bezug(mid3), alt_zeit, alt_zeit))
            assert kat.get(f"/api/material/meldungen/{mid3}/recherche").status_code == 200      # räumt auf
            j = journal(mid3)
            assert j and j[-1][0] == "recherche_beendet" and j[-1][2] == "Platzhalter" \
                and j[-1][3] == {"status": "abgebrochen", "ki_lauf": tot, "grund": ki.TOT_TEXT}, j

            # Hinweis S3: Domains aus den Links der Meldung gekennzeichnet; gemeinsame Endungen nie.
            mid4 = melden(k, gid, model="Probe Links", links="https://hersteller-doku.github.io/a\nhttps://github.io/x")
            s = kat.get(f"/api/material/meldungen/{mid4}/recherche").json["start"]
            assert "hersteller-doku.github.io" in s["domains"] and "github.io" not in s["domains"] \
                and s["domains_aus_links"] == ["hersteller-doku.github.io"], s
            for falsch in ("github.io", "co.uk", "https://www.sharepoint.com/"):
                r = kat.post(f"/api/material/meldungen/{mid4}/recherche", headers=H, json={"domains": [falsch]})
                assert r.status_code == 400 and "gemeinsame Endung" in r.json["error"], (falsch, r.get_json())
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Wettlauf, Kontolöschung, tote Läufe und Domains bestanden.")


# --- 5. Reiter „Recherche“ im Produktdialog: Lauf ohne Meldung ----------------------------------------------------------


def formular(kategorie=None, **f):
    """Die Felder des Reiters „Produkt“ wie die Oberfläche sie schickt (Platzhalter)."""
    return dict({"manufacturer": "Hersteller", "model": "Rettungsgurt Probe", "article_no": "PR-1", "norm": "EN 813",
                 "category_id": kategorie, "description": "Gr. M/L", "domains": ["hersteller.test"]}, **f)


def lauf_ende(app, lid, sekunden=30):
    from app import ki
    assert ki.warten(lid, sekunden), "Recherche nicht fertig"
    with app.app_context():
        return ki.zeile(lid)


def recherchieren(c, app, a, d):
    """Start ohne Meldung mit der Attrappe a bis zum Ende → (Zeile, Antwort des Starts)."""
    from app import ki
    alt = einsetzen(a)
    try:
        r = c.post(BASIS, json=d, headers=H)
        assert r.status_code == 202, r.get_json()
        z = lauf_ende(app, r.json["recherche"]["id"])
    finally:
        ki.CLIENT = alt
    return z, r


def pr9_anlegen(k, ids):
    r = k["katalog"].post("/api/material/produkte", headers=H, json={
        "category_id": ids["gurte"], "manufacturer": "Hersteller", "model": "Rettungsgurt Probe", "article_no": "PR-9",
        "material_kind": "textil", "lifetime_years": 10})
    assert r.status_code == 201, r.get_json()
    return r.json["produkt"]["id"]


def produkt_anlegen(c, ids, nr, **f):
    r = c.post("/api/material/produkte", headers=H, json=dict({
        "category_id": ids["gurte"], "manufacturer": "Hersteller", "model": "Rettungsgurt Probe", "article_no": nr,
        "material_kind": "textil", "lifetime_years": 10}, **f))
    assert r.status_code == 201, r.get_json()
    return r.json["produkt"]["id"]


def dateien_nach_name(v):
    return {f["url"].rsplit("/", 1)[1]: f for f in v["dateien"]}


# Herkunft: test_material_recherche_reiter::test_start_ohne_meldung
def test_start_ohne_meldung():
    """Pflichtfelder, Grenzen, Kategorie und Domains (400); E2 (409 mit Produkt, Dublette und Artikelnummer beim
    Hersteller); E3 (Hinweis); 503 ohne Schlüssel; was hinausgeht; Anweisung und Zusammenführen mit „aus dem
    Formular“; ein Lauf und ein Kontingent app-weit für Meldung und Reiter."""
    from app import ki
    from app.material.services import katalog, meldung, recherche
    alt_puls = ki.PULS_SEK
    ki.PULS_SEK = 0.05
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        alt_mail = mails_abfangen(meldung)
        kat = k["katalog"]
        try:
            # GET ohne Lauf: Startdaten mit dem Datenschutz des Reiters.
            r = kat.get(f"{BASIS}?hersteller=Hersteller")
            assert r.status_code == 200 and r.json["recherche"] is None and r.json["moeglich"]["an"], r.get_json()
            ds = r.json["start"]["datenschutz"]
            assert "aus dem Formular" in ds["gesendet"][0] and "Bemerkung" in ds["gesendet"][0] \
                and len(ds["gesendet"]) == 3 and ds["nie"].startswith("Nie:"), ds
            assert r.json["start"]["domains"] == []
            # Eingaben (400) – es entsteht kein Lauf.
            lang = "x" * (katalog.BESCHREIBUNG_MAX + 1)
            for falsch, teil in (({"manufacturer": ""}, "Hersteller"), ({"model": ""}, "Modell"),
                                 ({"manufacturer": "H" * 121}, "Hersteller"), ({"model": "M" * 161}, "Modell"),
                                 ({"article_no": "A" * 81}, "Artikelnummer"), ({"norm": "N" * 201}, "Norm"),
                                 ({"category_id": 99999}, "Kategorie"), ({"category_id": "x"}, "Kategorie"),
                                 ({"description": lang}, "Bemerkung"), ({"domains": []}, "1 bis 3"),
                                 ({"domains": ["localhost"]}, "keine Domain"),
                                 ({"domains": ["a.test", "b.test", "c.test", "d.test"]}, "1 bis 3")):
                r = kat.post(BASIS, json=formular(**falsch), headers=H)
                assert r.status_code == 400 and teil in r.json["error"], (falsch, r.get_json())
            with app.app_context():
                assert ki.kontingent(recherche.ART)["verbraucht"] == 0
            # E2: steht schon im Katalog – gleiche Dublette bzw. dieselbe Artikelnummer beim Hersteller (409 mit Produkt).
            pr9 = pr9_anlegen(k, ids)
            for f in ({"article_no": "PR-9"}, {"model": "Anderes Modell", "article_no": "pr 9"}):
                r = kat.post(BASIS, json=formular(**f), headers=H)
                assert r.status_code == 409 and "steht schon im Katalog" in r.json["error"] \
                    and r.json["produkt"]["id"] == pr9 and "PR-9" in r.json["produkt"]["name"], r.get_json()
            # 503 ohne Schlüssel – nach der Rechteprüfung (wart: 403).
            os.environ.pop("ANTHROPIC_API_KEY")
            try:
                assert kat.post(BASIS, json=formular(), headers=H).status_code == 503
                assert k["wart"].post(BASIS, json=formular(), headers=H).status_code == 403
                r = kat.get(BASIS)
                assert r.status_code == 200 and r.json["start"] is None and not r.json["moeglich"]["an"]
            finally:
                os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL

            # E3: eine offene Meldung zum selben Produkt – Hinweis, der Start geht trotzdem.
            mid = melden(k, gid)
            a = Attrappe(antworter(server, ids["gurte"], {"geprueft": []}))
            z, r = recherchieren(kat, app, a, formular(ids["gurte"], domains=["https://www.hersteller.test/"]))
            assert r.json["hinweis"]["meldung"] == mid and "offene Produktmeldung" in r.json["hinweis"]["text"], r.json
            assert z["status"] == "fertig" and z["bezug"] == "mat_katalog", dict(z)
            # Was hinausging: Angaben aus dem Formular samt Bemerkung (ohne Häkchen, B2 A) – nie Namen, E-Mail, Ordner.
            eingabe = json.loads(z["eingabe_json"])
            assert eingabe["herkunft"] == "katalog" and eingabe["domains"] == ["hersteller.test"] \
                and eingabe["bemerkung"] is True and eingabe["meldung"]["bemerkung"] == "Gr. M/L" \
                and eingabe["meldung"]["links"] == [] and eingabe["fotos"] == [] \
                and eingabe["meldung"]["kategorie"]["id"] == ids["gurte"], eingabe
            assert eingabe["abruf_domains"] == ["hersteller.test"], eingabe["abruf_domains"]
            gesendet = json.dumps(a.anfragen[0]["messages"], ensure_ascii=False, default=str)
            for nie in ("katalog@example.org", "wart@example.org", "OG Musterstadt", "Max Platzhalter", "Gehört"):
                assert nie not in gesendet, nie
            nutzer = a.anfragen[0]["messages"][0]["content"][-1]["text"]
            assert nutzer.startswith("Produkt (Angaben der Material-Verwaltung aus dem Formular, ungeprüft):") \
                and "- Bemerkung (Zusatz hinter dem Namen): Gr. M/L" in nutzer \
                and f"- Kategorie aus dem Formular: PSA gegen Absturz / Gurte (Kennung {ids['gurte']})" in nutzer \
                and "Melder" not in nutzer and "PR-9 – Rettungsgurt Probe" in nutzer, nutzer
            # Zusammenführen: Rückfallwerte „aus dem Formular“ statt „aus der Meldung“ bzw. „Vorschlag des Melders“.
            with app.app_context():
                ergebnis = json.loads(z["ergebnis_json"])["ergebnis"]
                ergebnis["gemeinsam"]["modell"] = {"wert": None, "quelle_url": "", "fundstelle": "", "zitat": "",
                                                   "beleg": "nicht_belegt"}
                ergebnis["gemeinsam"]["kategorie_id"]["wert"] = None
                v = recherche.zusammenfuehren(ergebnis, [], eingabe)
                assert v["gemeinsam"]["model"]["vermerk"] == "aus dem Formular" \
                    and v["gemeinsam"]["model"]["wert"] == "Rettungsgurt Probe", v["gemeinsam"]["model"]
                assert v["gemeinsam"]["category_id"]["vermerk"] == "aus dem Formular", v["gemeinsam"]["category_id"]
                assert "Melder" not in json.dumps(v, ensure_ascii=False)
            # Der eigene Lauf steht im GET (voll, mit Vorschlag und Herkunft); PR-9 ist nicht anlegbar.
            r = kat.get(f"{BASIS}?hersteller=Hersteller")
            st = r.json["recherche"]
            assert st["id"] == z["id"] and st["status"] == "fertig" and st["eingabe"]["herkunft"] == "katalog" \
                and [x["anlegbar"] for x in st["vorschlag"]["ausfuehrungen"]] == [True, True, False], st
            # B4 A: die Domains der letzten Recherche zum selben Hersteller.
            assert r.json["start"]["domains"] == ["hersteller.test"], r.json["start"]
            # Die Meldungsliste kennt den Lauf ohne Meldung nicht (je_meldung), stört aber nicht.
            r = kat.get("/api/material/meldungen")
            assert r.status_code == 200 and next(x for x in r.json["meldungen"] if x["id"] == mid)["recherche"] is None

            # Eine laufende Recherche app-weit: Der Reiter sperrt die Meldung und umgekehrt – mit verständlichem Grund.
            strom = _Strom(nachricht([text("nie")]), haengen=True)
            alt = einsetzen(Attrappe(lambda anfrage, nr: strom))
            try:
                r = kat.post(BASIS, json=formular(ids["gurte"], article_no="PR-5"), headers=H)
                assert r.status_code == 202, r.get_json()
                lid = r.json["recherche"]["id"]
                r = kat.post(f"/api/material/meldungen/{mid}/recherche", json={"domains": ["hersteller.test"]},
                             headers=H)
                assert r.status_code == 409 and r.json["error"] == \
                    "Es läuft schon eine Recherche zu „Hersteller Rettungsgurt Probe“ (katalog).", r.get_json()
                r = kat.get("/api/material/meldungen")
                assert "(katalog)" in r.json["recherche_moeglich"]["grund"], r.json["recherche_moeglich"]
                # Abbrechen über die Kennung des Laufs.
                r = kat.post(f"{BASIS}/{lid}/abbrechen", headers=H)
                assert r.status_code == 200, r.get_json()
                zl = lauf_ende(app, lid)
            finally:
                ki.CLIENT = alt
            assert zl["status"] == "abgebrochen" and kat.post(f"{BASIS}/{lid}/abbrechen", headers=H).status_code == 409
            strom = _Strom(nachricht([text("nie")]), haengen=True)
            alt = einsetzen(Attrappe(lambda anfrage, nr: strom))
            try:
                r = kat.post(f"/api/material/meldungen/{mid}/recherche", json={"domains": ["hersteller.test"]},
                             headers=H)
                assert r.status_code == 202, r.get_json()
                r = kat.post(BASIS, json=formular(ids["gurte"], article_no="PR-6"), headers=H)
                assert r.status_code == 409 and r.json["error"] == \
                    "Es läuft schon eine Recherche zu „Hersteller Rettungsgurt Probe“ (Produktmeldung).", r.get_json()
                assert kat.post(f"/api/material/meldungen/{mid}/recherche/abbrechen", headers=H).status_code == 200
                warten(mid, app)
            finally:
                ki.CLIENT = alt
            # Ein Kontingent für beide Wege: drei Starts (Reiter zwei, Meldung einer) zählen zusammen.
            with app.app_context():
                n = ki.kontingent(recherche.ART)["verbraucht"]
            assert n == 3, n
            os.environ["MATERIAL_RECHERCHE_JE_MONAT"] = "3"
            try:
                r = kat.post(BASIS, json=formular(ids["gurte"], article_no="PR-7"), headers=H)
                assert r.status_code == 429 and "aufgebraucht (3 von 3)" in r.json["error"], r.get_json()
                r = kat.post(f"/api/material/meldungen/{mid}/recherche", json={"domains": ["hersteller.test"]},
                             headers=H)
                assert r.status_code == 429, r.get_json()
            finally:
                os.environ.pop("MATERIAL_RECHERCHE_JE_MONAT")
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
            ki.PULS_SEK = alt_puls
    print("Start ohne Meldung bestanden.")


# Herkunft: test_material_recherche_reiter::test_eigener_lauf_und_verwerfen
def test_eigener_lauf_und_verwerfen():
    """Nur der Startende sieht seinen Lauf (C1 A, C2 A); ein neuer Start ersetzt ihn und nimmt dessen Dateien mit;
    Verwerfen nur der Startende (403), nur ohne Meldung (404), nicht während des Laufs (409)."""
    from app import ki
    from app.material.services import meldung
    alt_puls = ki.PULS_SEK
    ki.PULS_SEK = 0.05
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        alt_mail = mails_abfangen(meldung)
        kat = k["katalog"]
        try:
            zweite, _ = neues_konto(app, "katalog2@example.org", "lesen", rechte={"material": 3})
            z1, _ = recherchieren(kat, app, Attrappe(antworter(server, ids["gurte"], {"geprueft": []})),
                                  formular(ids["gurte"]))
            assert z1["status"] == "fertig"
            with app.app_context():
                ordner1 = ki.ordner(z1["id"])
            assert os.path.isdir(ordner1) and os.listdir(ordner1)
            # Die zweite Material-Verwaltung sieht ihn nicht als eigenen, darf ihn aber über die Kennung lesen.
            assert zweite.get(BASIS).json["recherche"] is None
            r = zweite.get(f"{BASIS}/{z1['id']}")
            assert r.status_code == 200 and r.json["recherche"]["vorschlag"], r.get_json()
            assert zweite.get(f"{BASIS}/{z1['id']}/dateien/1").status_code == 200
            # Verwerfen: nur, wer gestartet hat.
            r = zweite.post(f"{BASIS}/{z1['id']}/verwerfen", headers=H)
            assert r.status_code == 403 and "gestartet" in r.json["error"], r.get_json()
            # Ein neuer Start ersetzt den eigenen Vorgänger – dessen Dateien gehen sofort.
            z2, _ = recherchieren(kat, app, Attrappe(antworter(server, ids["gurte"], {"geprueft": []})),
                                  formular(ids["gurte"]))
            assert not os.path.isdir(ordner1) and kat.get(BASIS).json["recherche"]["id"] == z2["id"]
            r = kat.get(f"{BASIS}/{z1['id']}/dateien/1")
            assert r.status_code == 404 and "nicht mehr vor" in r.json["error"], r.get_json()
            # Der Lauf der anderen Material-Verwaltung bleibt unberührt, wenn sie selbst startet – und umgekehrt.
            z3, _ = recherchieren(zweite, app, Attrappe(antworter(server, ids["gurte"], {"geprueft": []})),
                                  formular(ids["gurte"]))
            with app.app_context():
                assert os.path.isdir(ki.ordner(z2["id"])) and os.path.isdir(ki.ordner(z3["id"]))
            assert kat.get(BASIS).json["recherche"]["id"] == z2["id"]
            assert zweite.get(BASIS).json["recherche"]["id"] == z3["id"]
            # Verwerfen eines Meldungslaufs über die Kennung: 404 (die Kennung kennt nur Läufe ohne Meldung); unbekannt 404.
            mid = melden(k, gid)
            alt = einsetzen(Attrappe(antworter(server, ids["gurte"], {"geprueft": []})))
            try:
                assert kat.post(f"/api/material/meldungen/{mid}/recherche", json={"domains": ["hersteller.test"]},
                                headers=H).status_code == 202
                zm = warten(mid, app)
            finally:
                ki.CLIENT = alt
            for weg in (f"{BASIS}/{zm['id']}/verwerfen", f"{BASIS}/99999/verwerfen"):
                assert kat.post(weg, headers=H).status_code == 404, weg
            for weg in (f"{BASIS}/{zm['id']}", f"{BASIS}/{zm['id']}/dateien/1", f"{BASIS}/99999"):
                assert kat.get(weg).status_code == 404, weg
            assert kat.post(f"{BASIS}/{zm['id']}/abbrechen", headers=H).status_code == 404
            # Während des Laufs: 409.
            strom = _Strom(nachricht([text("nie")]), haengen=True)
            alt = einsetzen(Attrappe(lambda anfrage, nr: strom))
            try:
                r = kat.post(BASIS, json=formular(ids["gurte"]), headers=H)
                lid = r.json["recherche"]["id"]
                r = kat.post(f"{BASIS}/{lid}/verwerfen", headers=H)
                assert r.status_code == 409 and "läuft noch" in r.json["error"], r.get_json()
                g = kat.get(BASIS).json
                assert g["recherche"]["id"] == lid and g["recherche"]["status"] in ("wartet", "laeuft") \
                    and not g["moeglich"]["an"], g
                assert kat.post(f"{BASIS}/{lid}/abbrechen", headers=H).status_code == 200
                lauf_ende(app, lid)
            finally:
                ki.CLIENT = alt
            # Abgebrochen: Er steht (mit Grund) im Reiter, bis er verworfen ist.
            g = kat.get(BASIS).json["recherche"]
            assert g["id"] == lid and g["status"] == "abgebrochen" and g["vorschlag"] is None, g
            assert kat.post(f"{BASIS}/{lid}/verwerfen", headers=H).json == {"ok": True}
            assert kat.get(BASIS).json["recherche"] is None
            # Fertig verwerfen: Dateien weg, Eingabe und Vorschlag bleiben (Nachweis); wiederholt: ok.
            r = zweite.post(f"{BASIS}/{z3['id']}/verwerfen", headers=H)
            assert r.status_code == 200 and zweite.post(f"{BASIS}/{z3['id']}/verwerfen", headers=H).status_code == 200
            with app.app_context():
                z3 = ki.zeile(z3["id"])
                assert not os.path.isdir(ki.ordner(z3["id"])) and json.loads(z3["eingabe_json"])["meldung"] \
                    and json.loads(z3["ergebnis_json"])["vorschlag"] and json.loads(z3["ergebnis_json"])["verworfen"]
            assert zweite.get(BASIS).json["recherche"] is None
            # Ein verworfener Vorschlag nimmt nichts mehr an.
            pid = produkt_anlegen(zweite, ids, "PR-1")
            r = zweite.post(f"{BASIS}/{z3['id']}/anhaengen", json={"product_id": pid, "nr": 1}, headers=H)
            assert r.status_code == 409 and "verworfen" in r.json["error"], r.get_json()
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
            ki.PULS_SEK = alt_puls
    print("Eigener Lauf und Verwerfen bestanden.")


# Herkunft: test_material_recherche_reiter::test_anhaengen_ohne_meldung
def test_anhaengen_ohne_meldung():
    """Nach „Anlegen“: Dateien und Bild der gewählten Ausführung an das neue Produkt; Status „übernommen“, Übernahme je
    Produkt mit Zeit; wiederholt ohne Doppel, Teilfehler und Nachladen; falsche Dateien und Bild (400), älteres
    Produkt (409), wieder vergebene Kennung (O1); eine zweite Ausführung später, bis keine mehr anlegbar ist; Journal
    am Produkt nur für die Material-Verwaltung."""
    from app import db, ki
    from app.material.services import meldung
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        alt_mail = mails_abfangen(meldung)
        kat = k["katalog"]
        try:
            pr9 = pr9_anlegen(k, ids)
            z, _ = recherchieren(kat, app, Attrappe(antworter(server, ids["gurte"], {"geprueft": []})),
                                 formular(ids["gurte"]))
            lid = z["id"]
            v = kat.get(BASIS).json["recherche"]["vorschlag"]
            d = dateien_nach_name(v)
            # Das Datenblatt von PR-2 hat denselben Inhalt wie die Anleitung – es steht einmal da („auch als“).
            anl, erkl, alt_pdf = d["anleitung.pdf"]["n"], d["erklaerung.pdf"]["n"], d["alt.pdf"]["n"]
            blatt = anl
            assert "datenblatt" in d["anleitung.pdf"]["auch_als"] and "datenblatt.pdf" not in d
            a1 = v["ausfuehrungen"][0]
            assert a1["bild"] and sorted(a1["dateien"]) == sorted([anl, erkl]), a1
            assert d["erklaerung.pdf"]["gehoert_zu"] == [1] and not d["alt.pdf"]["anbieten"]
            # Ein Produkt von vor dem Lauf nimmt nichts an (G3 A) – „vor“ in ganzen Sekunden (db.now), deshalb ein Jahr
            # früher als gestartet.
            with app.app_context():
                db.execute("UPDATE mat_product SET created_at = ? WHERE id = ?", (z["gestartet_am"].replace(
                    z["gestartet_am"][:4], str(int(z["gestartet_am"][:4]) - 1), 1), pr9))
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json={"product_id": pr9, "nr": 3}, headers=H)
            assert r.status_code == 409 and "danach angelegt" in r.json["error"], r.get_json()
            pid1 = produkt_anlegen(kat, ids, "PR-1")
            for falsch, code, teil in (
                    ({"nr": 7}, 400, "Unbekannte Ausführung"), ({"nr": True}, 400, "Unbekannte Ausführung"),
                    ({"nr": 1, "dateien": [alt_pdf]}, 400, "nicht angebotene"),            # gehört nicht dazu
                    ({"nr": 1, "dateien": [99]}, 400, "nicht angebotene"),
                    ({"nr": 1, "dateien": [a1["bild"]]}, 400, "nicht angebotene"),         # das Bild ist kein Dokument
                    ({"nr": 2, "dateien": [erkl]}, 400, "nicht angebotene"),               # gehört nur zu PR-1
                    ({"nr": 2, "bild": True}, 400, "kein Bild"),
                    ({"nr": 1, "felder": ["passwort"]}, 400, "felder"),
                    ({"nr": 1, "product_id": 99999}, 404, "nicht gefunden")):
                r = kat.post(f"{BASIS}/{lid}/anhaengen", json=dict({"product_id": pid1}, **falsch), headers=H)
                assert r.status_code == code and teil in r.json["error"], (falsch, r.get_json())
            with app.app_context():
                assert ki.zeile(lid)["status"] == "fertig"
            # Teilfehler: Die Erklärung liegt nicht mehr vor – der Rest hängt an.
            with app.app_context():
                ordner = ki.ordner(lid)
            pfad = os.path.join(ordner, d["erklaerung.pdf"]["sha256"] + ".pdf")
            os.rename(pfad, pfad + ".beiseite")
            anfrage = {"product_id": pid1, "nr": 1, "dateien": [anl, erkl], "bild": True,
                       "felder": ["manufacturer", "model", "article_no", "norm"]}
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json=anfrage, headers=H)
            an = r.json["anhaengen"]
            assert r.status_code == 200 and an["angehaengt"] == 2 and len(an["fehler"]) == 1 \
                and an["fehler"][0]["datei"] == erkl and "nicht mehr vor" in an["fehler"][0]["fehler"] \
                and an["fehler"][0]["url"].endswith("/erklaerung.pdf"), an
            assert r.json["recherche"]["status"] == "uebernommen" \
                and [p["id"] for p in r.json["recherche"]["produkte"]] == [pid1], r.json["recherche"]
            os.rename(pfad + ".beiseite", pfad)
            # Ein zweiter Klick hängt nur an, was fehlt – nichts doppelt, kein zweiter Journaleintrag.
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json=anfrage, headers=H)
            an = r.json["anhaengen"]
            assert an == {"angehaengt": 1, "uebersprungen": 2, "fehler": []}, an
            assert kat.post(f"{BASIS}/{lid}/anhaengen", json=anfrage, headers=H).json["anhaengen"]["angehaengt"] == 0
            with app.app_context():
                arten = [x["kind"] for x in db.query("SELECT kind FROM mat_product_document WHERE product_id = ? "
                                                     "ORDER BY kind", (pid1,))]
                assert arten == ["gebrauchsanleitung", "konformitaetserklaerung"], arten
                assert db.query("SELECT image FROM mat_product WHERE id = ?", (pid1,), one=True)["image"]
                ue = json.loads(ki.zeile(lid)["ergebnis_json"])["uebernahme"]
                assert [(e["nr"], e["product_id"], e["dateien"], bool(e["bild"])) for e in ue["produkte"]] \
                    == [(1, pid1, sorted([anl, erkl]), True)] and ue["produkte"][0]["am"], ue
                eintraege = db.query("SELECT * FROM mat_audit WHERE entity = 'ki_lauf' AND entity_id = ? ORDER BY id",
                                     (lid,))
                assert [e["action"] for e in eintraege] == ["recherche_gestartet", "recherche_beendet",
                                                            "recherche_uebernommen"], [e["action"] for e in eintraege]
                nachher = json.loads(eintraege[-1]["after_json"])
                assert nachher["produkte"] == [pid1] and nachher["ausfuehrung"] == 1 and nachher["ki_lauf"] == lid \
                    and nachher["felder"] == ["article_no", "manufacturer", "model", "norm"] \
                    and len(nachher["dateien"]) == 3 and any(x.startswith("Produktbild") for x in nachher["dateien"]), \
                    nachher
            # Journal am Produkt: die Einträge des Laufs nur für die Material-Verwaltung.
            j = kat.get(f"/api/material/produkte/{pid1}").json["produkt"]["journal"]
            assert {e["action"] for e in j if e["entity"] == "ki_lauf"} == {"recherche_gestartet", "recherche_beendet",
                                                                           "recherche_uebernommen"}, j
            j = k["fuehrung"].get(f"/api/material/produkte/{pid1}").json["produkt"]["journal"]
            assert not [e for e in j if e["entity"] == "ki_lauf"], j
            # Der Vorschlag bleibt im Reiter (PR-2 ist noch anlegbar); PR-1 steht jetzt „im Katalog“.
            st = kat.get(BASIS).json["recherche"]
            assert st["status"] == "uebernommen" \
                and [a["anlegbar"] for a in st["vorschlag"]["ausfuehrungen"]] == [False, True, False] \
                and st["vorschlag"]["ausfuehrungen"][0]["im_katalog"]["id"] == pid1, st
            # Eine zweite Ausführung später; danach ist keine mehr anlegbar – der Reiter zeigt den Start.
            pid2 = produkt_anlegen(kat, ids, "PR-2")
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json={"product_id": pid2, "nr": 2, "dateien": [blatt]}, headers=H)
            assert r.status_code == 200 and r.json["anhaengen"]["angehaengt"] == 1, r.get_json()
            assert [p["id"] for p in r.json["recherche"]["produkte"]] == [pid1, pid2]
            assert kat.get(BASIS).json["recherche"] is None
            with app.app_context():
                assert db.query("SELECT COUNT(*) AS n FROM mat_audit WHERE entity = 'ki_lauf' AND entity_id = ? AND "
                                "action = 'recherche_uebernommen'", (lid,), one=True)["n"] == 2
            # Ohne Dateien geht es auch (der Lauf gilt dann als übernommen) – hier ein schon übernommenes Produkt.
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json={"product_id": pid2, "nr": 2}, headers=H)
            assert r.status_code == 200 and r.json["anhaengen"]["fehler"] == [], r.get_json()
            # O1: PR-2 gelöscht, ein neues Produkt bekommt dieselbe Kennung – der alte Eintrag gilt nicht mehr, das neue
            # bekommt einen eigenen; die Statuszeile nennt nur das neue.
            with app.app_context():
                assert pid2 == db.query("SELECT MAX(id) AS n FROM mat_product", one=True)["n"]
                # Die Übernahme von PR-2 liegt „früher“ (sonst fiele alles in dieselbe Sekunde).
                erg = json.loads(ki.zeile(lid)["ergebnis_json"])
                erg["uebernahme"]["produkte"][1]["am"] = "2000-01-01T00:00:00+00:00"
                db.execute("UPDATE ki_laeufe SET ergebnis_json = ? WHERE id = ?", (json.dumps(erg), lid))
            assert kat.delete(f"/api/material/produkte/{pid2}", headers=H).status_code == 200
            st = kat.get(f"{BASIS}/{lid}").json["recherche"]
            assert [p["id"] for p in st["produkte"]] == [pid1], st["produkte"]
            neu = produkt_anlegen(kat, ids, "PR-2", model="Rettungsgurt Probe", description="neu")
            assert neu == pid2
            st = kat.get(f"{BASIS}/{lid}").json["recherche"]
            assert [p["id"] for p in st["produkte"]] == [pid1], st["produkte"]      # das neue ist ein anderes
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json={"product_id": neu, "nr": 2, "dateien": [blatt]}, headers=H)
            assert r.status_code == 200 and r.json["anhaengen"]["angehaengt"] == 1, r.get_json()
            assert [p["id"] for p in r.json["recherche"]["produkte"]] == [pid1, neu]
            with app.app_context():
                ue = json.loads(ki.zeile(lid)["ergebnis_json"])["uebernahme"]
                assert [e["product_id"] for e in ue["produkte"]] == [pid1, neu] \
                    and ue["produkte"][1]["am"] > "2000-01-01", ue
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Anhängen ohne Meldung bestanden.")


# Herkunft: test_material_recherche_reiter::test_anhaengen_aus_meldung
def test_anhaengen_aus_meldung():
    """Aus „Produkt aus Meldung anlegen“: derselbe Lauf wie an der Karte; anhaengen nur, wenn die Meldung mit genau
    diesem Produkt erledigt ist (409 sonst); danach „übernommen“ mit dem Produkt, Journal unter entity „recherche“."""
    from app import db, ki
    from app.material.services import meldung
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        post = []
        alt_mail = mails_abfangen(meldung, lambda an, betreff, inhalt: post.append((an, betreff)) or True)
        kat = k["katalog"]
        try:
            mid = melden(k, gid)
            alt = einsetzen(Attrappe(antworter(server, ids["gurte"], {"geprueft": []})))
            try:
                assert kat.post(f"/api/material/meldungen/{mid}/recherche", json={"domains": ["hersteller.test"]},
                                headers=H).status_code == 202
                z = warten(mid, app)
            finally:
                ki.CLIENT = alt
            lid = z["id"]
            v = kat.get(f"/api/material/meldungen/{mid}/recherche").json["recherche"]["vorschlag"]
            d = dateien_nach_name(v)
            anl = d["anleitung.pdf"]["n"]
            # Der eigene Lauf ohne Meldung ist es nicht.
            assert kat.get(BASIS).json["recherche"] is None
            # Vor dem Anlegen (Meldung offen): 409.
            fremd = produkt_anlegen(kat, ids, "PR-77")
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json={"product_id": fremd, "nr": 1, "dateien": [anl]}, headers=H)
            assert r.status_code == 409 and "Meldung" in r.json["error"], r.get_json()
            # „Anlegen“ wie heute über die Meldung (legt an, erledigt, Mail an den Melder).
            r = kat.post(f"/api/material/meldungen/{mid}/produkt", headers=H, json={
                "category_id": ids["gurte"], "manufacturer": "Hersteller", "model": "Rettungsgurt Probe",
                "article_no": "PR-1", "material_kind": "textil", "lifetime_years": 10, "antwort": ""})
            assert r.status_code == 201, r.get_json()
            pid = r.json["produkt"]["id"]
            assert any("wart@example.org" in str(an) for an, _ in post), post      # Bescheid an den Melder
            with app.app_context():
                assert ki.zeile(lid)["status"] == "fertig"     # bleibt fertig, bis anhaengen kommt
            # Ein anderes Produkt als das der Meldung: 409.
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json={"product_id": fremd, "nr": 1}, headers=H)
            assert r.status_code == 409, r.get_json()
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json={"product_id": pid, "nr": 1, "dateien": [anl], "bild": True,
                                                         "felder": ["norm"]}, headers=H)
            assert r.status_code == 200 and r.json["anhaengen"]["angehaengt"] == 2, r.get_json()
            assert r.json["recherche"]["status"] == "uebernommen" and [p["id"] for p in r.json["recherche"]["produkte"]] \
                == [pid]
            # Die Karte zeigt „Aus der Recherche … angelegt: <Produkt>“ (recherche.produkte in der Liste).
            liste = kat.get("/api/material/meldungen?status=erledigt").json["meldungen"]
            m = next(x for x in liste if x["id"] == mid)
            assert m["recherche"]["status"] == "uebernommen" and [p["id"] for p in m["recherche"]["produkte"]] == [pid]
            with app.app_context():
                e = db.query("SELECT * FROM mat_audit WHERE entity = 'recherche' AND entity_id = ? AND action = "
                             "'recherche_uebernommen'", (mid,))
                assert len(e) == 1 and json.loads(e[0]["after_json"])["produkte"] == [pid], [dict(x) for x in e]
                assert not db.query("SELECT 1 FROM mat_audit WHERE entity = 'ki_lauf'", one=True)
                ue = json.loads(ki.zeile(lid)["ergebnis_json"])["uebernahme"]
                assert ue["haupt"] == pid and ue["produkte"][0]["product_id"] == pid
            # Nachladen an der Meldung geht danach wie immer.
            r = kat.post(f"/api/material/meldungen/{mid}/recherche/nachladen", headers=H)
            assert r.status_code == 200 and r.json["anhaengen"]["angehaengt"] == 0, r.get_json()
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Anhängen aus einer Meldung bestanden.")


# Herkunft: test_material_recherche_reiter::test_nachbesserung_anhaengen
def test_nachbesserung_anhaengen():
    """Nachbesserung nach den Prüfungen (22.11.2026): nr und Dateien nur als ganze Zahl (S4); eine Ausführung, die
    schon als anderes Produkt im Katalog steht, hängt nicht an (AB3); ein Produkt hat genau eine Ausführung (S2, 409),
    nachgewählte Dateien stehen als „Recherche nachgeladen“ im Journal; am Produkt nur die Übernahmen DIESES Produkts,
    aus dem Journal bestimmt – auch nach geleertem Lauf und Kontolöschung, nicht an einer wieder vergebenen Kennung
    (S1, O1); ohne anlegbare Ausführung zeigt der Reiter den Start, gleich in welchem Status (AB4); ein ersetzter Lauf
    nimmt nichts mehr an und gilt nicht als übernommen (AB2, ohne und mit Meldung); nach der Frist der Dateien zeigt
    der Reiter den Vorschlag nicht mehr, schon bevor der Tageslauf aufräumt (AB1)."""
    import time
    from app import db, ki
    from app.material.services import meldung, recherche
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        alt_mail = mails_abfangen(meldung)
        kat = k["katalog"]
        try:
            zweite, uid2 = neues_konto(app, "katalog2@example.org", "lesen", rechte={"material": 3})
            z, _ = recherchieren(zweite, app, Attrappe(antworter(server, ids["gurte"], {"geprueft": []})),
                                 formular(ids["gurte"]))
            lid = z["id"]
            v = zweite.get(BASIS).json["recherche"]["vorschlag"]
            d = dateien_nach_name(v)
            anl, erkl = d["anleitung.pdf"]["n"], d["erklaerung.pdf"]["n"]
            pid1 = produkt_anlegen(zweite, ids, "PR-1")
            weg = f"{BASIS}/{lid}/anhaengen"
            # S4: nr nur als ganze Zahl, Dateien ebenso.
            for falsch in (1.0, "1", True, [1], None):
                r = zweite.post(weg, json={"product_id": pid1, "nr": falsch}, headers=H)
                assert r.status_code == 400 and "Unbekannte Ausführung" in r.json["error"], (falsch, r.get_json())
            r = zweite.post(weg, json={"product_id": pid1, "nr": 1, "dateien": [float(anl)]}, headers=H)
            assert r.status_code == 400 and "nicht angebotene" in r.json["error"], r.get_json()
            # AB3: Ausführung 1 steht als PR-1 im Katalog – an ein anderes neues Produkt hängt sie nicht an.
            fremd = produkt_anlegen(zweite, ids, "FX-77", model="Fremd Probe")
            r = zweite.post(weg, json={"product_id": fremd, "nr": 1, "dateien": [anl]}, headers=H)
            assert r.status_code == 409 and "Ausführung 1 steht schon im Katalog als" in r.json["error"] \
                and "PR-1" in r.json["error"], r.get_json()
            with app.app_context():
                assert ki.zeile(lid)["status"] == "fertig"
            # S2: PR-1 kommt aus Ausführung 1 – eine andere Ausführung lehnt anhaengen danach ab.
            r = zweite.post(weg, json={"product_id": pid1, "nr": 1, "dateien": [anl], "felder": ["norm"]}, headers=H)
            assert r.status_code == 200 and r.json["anhaengen"]["angehaengt"] == 1, r.get_json()
            r = zweite.post(weg, json={"product_id": pid1, "nr": 2, "dateien": [anl]}, headers=H)
            assert r.status_code == 409 and r.json["error"] == "Dieses Produkt wurde aus Ausführung 1 angelegt.", \
                r.get_json()
            # Später dazugewählt: Erklärung und Bild – „Recherche nachgeladen“ mit genau diesen, ohne „felder“.
            r = zweite.post(weg, json={"product_id": pid1, "nr": 1, "dateien": [anl, erkl], "bild": True}, headers=H)
            assert r.status_code == 200 and r.json["anhaengen"] == {"angehaengt": 2, "uebersprungen": 1, "fehler": []}, \
                r.get_json()
            # Eine bloße Wiederholung schreibt nichts.
            assert zweite.post(weg, json={"product_id": pid1, "nr": 1, "dateien": [anl, erkl], "bild": True},
                               headers=H).json["anhaengen"]["angehaengt"] == 0
            with app.app_context():
                ue = json.loads(ki.zeile(lid)["ergebnis_json"])["uebernahme"]
                assert [(e["nr"], e["product_id"], e["dateien"], bool(e["bild"])) for e in ue["produkte"]] \
                    == [(1, pid1, sorted([anl, erkl]), True)], ue
                e = db.query("SELECT action, after_json FROM mat_audit WHERE entity = 'ki_lauf' AND entity_id = ? "
                             "ORDER BY id", (lid,))
                assert [x["action"] for x in e] == ["recherche_gestartet", "recherche_beendet", "recherche_uebernommen",
                                                    "recherche_nachgeladen"], [x["action"] for x in e]
                nach = json.loads(e[-1]["after_json"])
                assert nach["produkte"] == [pid1] and nach["ausfuehrung"] == 1 and "felder" not in nach \
                    and len(nach["dateien"]) == 2 and nach["dateien"][0].startswith("Konformitätserklärung") \
                    and nach["dateien"][1].startswith("Produktbild"), nach
            # S1: ein zweites Produkt aus Ausführung 2 – an jedem Produkt nur seine eigenen Übernahmen.
            pid2 = produkt_anlegen(zweite, ids, "PR-2")
            assert zweite.post(weg, json={"product_id": pid2, "nr": 2}, headers=H).status_code == 200

            def ki_journal(pid):
                j = kat.get(f"/api/material/produkte/{pid}").json["produkt"]["journal"]
                return sorted((e["action"], tuple((e["nachher"] or {}).get("produkte") or ())) for e in j
                              if e["entity"] == "ki_lauf")
            beginn = [("recherche_beendet", ()), ("recherche_gestartet", ())]
            assert ki_journal(pid1) == beginn + [("recherche_nachgeladen", (pid1,)),
                                                 ("recherche_uebernommen", (pid1,))], ki_journal(pid1)
            assert ki_journal(pid2) == beginn + [("recherche_uebernommen", (pid2,))], ki_journal(pid2)
            assert ki_journal(fremd) == []
            # … aus dem Journal, nicht aus dem Lauf: auch mit geleertem Lauf und nach der Löschung des Kontos.
            with app.app_context():
                ki.leeren(lid)
            assert ki_journal(pid2) == beginn + [("recherche_uebernommen", (pid2,))]
            assert k["adm"].delete(f"/api/admin/users/{uid2}", headers=H).status_code == 200
            assert ki_journal(pid1)[-1] == ("recherche_uebernommen", (pid1,)) and len(ki_journal(pid1)) == 4
            assert not [e for e in k["fuehrung"].get(f"/api/material/produkte/{pid1}").json["produkt"]["journal"]
                        if e["entity"] == "ki_lauf"]
            # O1: PR-2 gelöscht, ein neues Produkt mit derselben Kennung (eine Sekunde später) zeigt keine der alten.
            assert kat.delete(f"/api/material/produkte/{pid2}", headers=H).status_code == 200
            time.sleep(1.1)
            assert produkt_anlegen(kat, ids, "PR-2", description="neu") == pid2
            assert ki_journal(pid2) == []

            # AB1 mit einem eigenen Lauf der Material-Verwaltung (Ausführung 3 ist noch anlegbar): Nach der Frist der
            # Dateien zeigt der Reiter ihn nicht mehr – schon bevor der Tageslauf die Dateien entfernt.
            z2, _ = recherchieren(kat, app, Attrappe(antworter(server, ids["gurte"], {"geprueft": []})),
                                  formular(ids["gurte"], article_no="PR-5"))
            assert kat.get(BASIS).json["recherche"]["id"] == z2["id"]
            with app.app_context():
                db.execute("UPDATE ki_laeufe SET beendet_am = ? WHERE id = ?", ("2020-01-01T00:00:00+00:00", z2["id"]))
            assert kat.get(BASIS).json["recherche"] is None
            with app.app_context():
                assert os.path.isdir(ki.ordner(z2["id"]))
                recherche.aufraeumen()
                assert not os.path.isdir(ki.ordner(z2["id"]))
            # AB4: Ausführung 3 von Hand angelegt – jede Ausführung steht im Katalog; der fertige Lauf ist per Kennung
            # lesbar, der Reiter zeigt den Start.
            produkt_anlegen(kat, ids, "PR-9")
            z3, _ = recherchieren(kat, app, Attrappe(antworter(server, ids["gurte"], {"geprueft": []})),
                                  formular(ids["gurte"], article_no="PR-6"))
            st = kat.get(f"{BASIS}/{z3['id']}").json["recherche"]
            assert st["status"] == "fertig" and not [a for a in st["vorschlag"]["ausfuehrungen"] if a["anlegbar"]], st
            assert kat.get(BASIS).json["recherche"] is None
            # AB2: z3 hat z2 ersetzt – anhaengen an z2 lehnt ab und bucht ihn nicht als übernommen.
            neu = produkt_anlegen(kat, ids, "PR-6")
            r = kat.post(f"{BASIS}/{z2['id']}/anhaengen", json={"product_id": neu, "nr": 1}, headers=H)
            assert r.status_code == 409 and "neuere Recherche" in r.json["error"], r.get_json()
            with app.app_context():
                assert ki.zeile(z2["id"])["status"] == "fertig"
                assert not db.query("SELECT 1 FROM mat_audit WHERE entity = 'ki_lauf' AND entity_id = ? AND action = "
                                    "'recherche_uebernommen'", (z2["id"],), one=True)
            # AB2 an einer Meldung: ein neuerer Lauf derselben Meldung ersetzt den alten.
            mid = melden(k, gid, article_no="PR-7")
            meldungslaeufe = []
            for _ in range(2):
                alt = einsetzen(Attrappe(antworter(server, ids["gurte"], {"geprueft": []})))
                try:
                    assert kat.post(f"/api/material/meldungen/{mid}/recherche", json={"domains": ["hersteller.test"]},
                                    headers=H).status_code == 202
                    meldungslaeufe.append(warten(mid, app))
                finally:
                    ki.CLIENT = alt
            erster, zweiter = meldungslaeufe
            assert zweiter["id"] > erster["id"] and erster["status"] == "fertig"
            r = kat.post(f"/api/material/meldungen/{mid}/produkt", headers=H, json={
                "category_id": ids["gurte"], "manufacturer": "Hersteller", "model": "Rettungsgurt Probe",
                "article_no": "PR-7", "material_kind": "textil", "lifetime_years": 10, "antwort": ""})
            assert r.status_code == 201, r.get_json()
            r = kat.post(f"{BASIS}/{erster['id']}/anhaengen", json={"product_id": r.json["produkt"]["id"], "nr": 1},
                         headers=H)
            assert r.status_code == 409 and "neuere Recherche" in r.json["error"], r.get_json()
            with app.app_context():
                assert ki.zeile(erster["id"])["status"] == "fertig"
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Nachbesserung: Anhängen, Journal, Start statt Vorschlag bestanden.")


# Herkunft: test_material_recherche_reiter::test_aufraeumen_konto_tote
def test_aufraeumen_konto_tote():
    """Läufe ohne Meldung behalten ihre Dateien bis zur Frist (30 Tage nach dem Ende); vorher weg bei einem neueren
    eigenen Lauf, bei „verworfen“ und ohne Konto. Meldungsläufe wie bisher. Kontolöschung (C6 A, Nachbesserung S3):
    Eingabe und Vorschlag der eigenen Läufe ohne Meldung bleiben, der Name wird „(gelöschtes Konto)“, die Dateien gehen
    erst nach dem COMMIT, ein laufender Lauf bricht ab – scheitert die Löschung, bleibt alles stehen. Ein toter Lauf
    ohne Meldung trägt „Recherche beendet“ (entity „ki_lauf“). JOURNAL_BLEIBT kennt „ki_lauf“."""
    from app import db, ki, start
    from app.material.services import bestand_leeren, recherche
    alt_puls = ki.PULS_SEK
    ki.PULS_SEK = 0.05
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
        app, k = umgebung(os.path.join(tmp, "daten"))
        zweite, uid2 = neues_konto(app, "katalog2@example.org", "lesen", rechte={"material": 3})
        with app.app_context():
            uid1 = db.query("SELECT id FROM users WHERE email = 'katalog@example.org'", one=True)["id"]
            alt = "2020-01-01T00:00:00+00:00"
            jetzt = db.now()

            def lauf(uid, beendet=jetzt, status="fertig", bezug="mat_katalog", erg=None):
                lid = db.execute(
                    "INSERT INTO ki_laeufe (art, bezug, status, eingabe_json, ergebnis_json, gestartet_von, "
                    "gestartet_von_name, gestartet_am, beendet_am) VALUES ('mat_recherche', ?, ?, ?, ?, ?, ?, ?, ?)",
                    (bezug, status, json.dumps({"meldung": {"hersteller": "H", "modell": "M"}}),
                     json.dumps(erg or {"vorschlag": {"ausfuehrungen": [], "dateien": []}}), uid, "Probe",
                     beendet, beendet))
                os.makedirs(ki.ordner(lid), exist_ok=True)
                return lid
            frisch = lauf(uid1)
            abgelaufen = lauf(uid2, beendet=alt)
            verworfen = lauf(uid2, erg={"verworfen": jetzt})
            ersetzt = lauf(uid1)
            neuer = lauf(uid1)              # ersetzt „frisch“ und „ersetzt“
            ohne_konto = lauf(None)
            meldungslauf = lauf(uid1, bezug="mat_meldung:4242")       # Meldung gibt es nicht → weg wie bisher
            recherche.aufraeumen()
            da = {n: os.path.isdir(ki.ordner(n)) for n in (frisch, abgelaufen, verworfen, ersetzt, neuer,
                                                           ohne_konto, meldungslauf)}
            assert da == {frisch: False, abgelaufen: False, verworfen: False, ersetzt: False, neuer: True,
                          ohne_konto: False, meldungslauf: False}, da
            eigen2 = lauf(uid2)
            assert os.path.isdir(ki.ordner(eigen2))
            recherche.aufraeumen()
            assert os.path.isdir(ki.ordner(eigen2)) and os.path.isdir(ki.ordner(neuer))
            # Ein Meldungslauf mit einer Meldung, die es gibt und die offen ist, bleibt.
            mid = db.execute("INSERT INTO mat_product_request (manufacturer, model, article_no, dedupe_key, "
                             "links_json, photos_json, created_at) VALUES ('H', 'M', '', 'h|m|', '[]', '[]', ?)",
                             (jetzt,))
            offen = lauf(uid1, bezug=f"mat_meldung:{mid}")
            recherche.aufraeumen()
            assert os.path.isdir(ki.ordner(offen))
            # Die Meldungsliste stört eine Zeile mit bezug „mat_katalog“ nicht.
            assert recherche.je_meldung([mid])[mid]["id"] == offen
        r = k["katalog"].get("/api/material/meldungen")
        assert r.status_code == 200 and [m["recherche"]["id"] for m in r.json["meldungen"]] == [offen], r.json
        # Kontolöschung mit einem laufenden Lauf ohne Meldung des Kontos (hängt, bis er abgebrochen wird).
        strom = _Strom(nachricht([text("nie")]), haengen=True)
        alt_client = einsetzen(Attrappe(lambda anfrage, nr: strom))
        try:
            r = zweite.post(BASIS, json=formular(), headers=H)
            assert r.status_code == 202, r.get_json()
            laeuft = r.json["recherche"]["id"]
            with app.app_context():
                # Der Start hat die Dateien der älteren eigenen Läufe entfernt – ein fertiger mit Ordner danach.
                fertig2 = lauf(uid2)
                vorher = {n: dict(ki.zeile(n)) for n in (fertig2, laeuft)}
            # Scheitert die Löschung (künstlich, nach dem Kennzeichen), bleibt alles: Konto, Zeilen, Ordner, der Lauf.
            alt_vergessen = start.konto_vergessen

            def scheitern(uid):
                raise RuntimeError("Probe: Löschung scheitert")
            start.konto_vergessen = scheitern
            try:
                try:
                    r = k["adm"].delete(f"/api/admin/users/{uid2}", headers=H)
                    assert r.status_code == 500, r.status_code
                except RuntimeError:
                    pass
            finally:
                start.konto_vergessen = alt_vergessen
            # Was ein laufender Lauf selbst schreibt (Lebenszeichen, Status, Phase), zählt nicht – sonst hinge der
            # Vergleich davon ab, ob der Thread vor oder nach „vorher“ seinen ersten Schritt meldet (rot auf GitHub
            # am 22.11.2026).
            lebt = dict.fromkeys(("lebenszeichen_am", "status", "phase", "fortschritt"))
            with app.app_context():
                assert db.query("SELECT 1 FROM users WHERE id = ?", (uid2,), one=True)
                for n in (fertig2, laeuft):
                    assert dict(ki.zeile(n)) | lebt == vorher[n] | lebt, (n, dict(ki.zeile(n)), vorher[n])
                assert os.path.isdir(ki.ordner(fertig2)) and os.path.isdir(ki.ordner(laeuft))
                assert ki.zeile(laeuft)["status"] in ki.LAUFEND and not ki.zeile(laeuft)["abbrechen"]
            assert not strom.geschlossen.wait(0.3)            # der Lauf läuft weiter
            # Die echte Löschung: Eingabe und Vorschlag bleiben (ohne Personendaten), Name „(gelöschtes Konto)“,
            # Kennung NULL, Ordner sofort weg; der laufende bricht ab – „Recherche beendet“ unter dem neuen Namen.
            assert k["adm"].delete(f"/api/admin/users/{uid2}", headers=H).status_code == 200
            lauf_ende(app, laeuft)
        finally:
            ki.CLIENT = alt_client
        with app.app_context():
            for n in (fertig2, laeuft):
                z = ki.zeile(n)
                assert z["eingabe_json"] == vorher[n]["eingabe_json"] != "{}" and z["gestartet_von"] is None \
                    and z["gestartet_von_name"] == ki.GELOESCHT and not os.path.isdir(ki.ordner(n)), dict(z)
            assert json.loads(ki.zeile(fertig2)["ergebnis_json"]) == json.loads(vorher[fertig2]["ergebnis_json"])
            assert ki.zeile(laeuft)["status"] == "abgebrochen"
            e = db.query("SELECT user_name, after_json FROM mat_audit WHERE entity = 'ki_lauf' AND entity_id = ? AND "
                         "action = 'recherche_beendet'", (laeuft,))
            assert len(e) == 1 and e[0]["user_name"] == ki.GELOESCHT \
                and json.loads(e[0]["after_json"])["status"] == "abgebrochen", [dict(x) for x in e]
            assert ki.zeile(offen)["eingabe_json"] != "{}"
            # Ein toter Lauf ohne Meldung: „Recherche beendet“ unter entity „ki_lauf“ im Namen dessen, der startete.
            tot = db.execute("INSERT INTO ki_laeufe (art, bezug, status, eingabe_json, gestartet_von, "
                             "gestartet_von_name, gestartet_am, lebenszeichen_am) VALUES ('mat_recherche', "
                             "'mat_katalog', 'laeuft', '{}', ?, 'Katalog Probe', ?, ?)", (uid1, alt, alt))
            assert tot in ki.tote_aufraeumen()
            e = db.query("SELECT * FROM mat_audit WHERE entity = 'ki_lauf' AND entity_id = ?", (tot,))
            assert [x["action"] for x in e] == ["recherche_beendet"] and e[0]["user_name"] == "Katalog Probe" \
                and json.loads(e[0]["after_json"])["grund"] == ki.TOT_TEXT, [dict(x) for x in e]
        assert "ki_lauf" in bestand_leeren.JOURNAL_BLEIBT
    ki.PULS_SEK = alt_puls
    print("Aufräumen, Kontolöschung und tote Läufe bestanden.")


# Herkunft: test_material_recherche_reiter::test_rechte
def test_reiter_rechte():
    """Alle sieben neuen Routen: Plattform- und Material-Verwaltung dürfen, Materialwart, Führungskraft, Prüfer ohne
    Freigabe und ein Konto ohne Modulzugang bekommen 403, ohne Anmeldung 401. darf.recherche nur für die
    Material-Verwaltung mit Schlüssel, nicht in der Übung."""
    from app import einfuehrung, ki
    from app.material.services import meldung
    with tempfile.TemporaryDirectory() as tmp:
        server, alt_netz, app, k, ids, gid = _umgebung(tmp)
        alt_mail = mails_abfangen(meldung)
        try:
            z, _ = recherchieren(k["adm"], app, Attrappe(antworter(server, ids["gurte"], {"geprueft": []})),
                                 formular(ids["gurte"]))
            lid = z["id"]
            pid = produkt_anlegen(k["adm"], ids, "PR-1")
            wege = [("get", BASIS, None), ("post", BASIS, formular(ids["gurte"], article_no="PR-3")),
                    ("get", f"{BASIS}/{lid}", None), ("post", f"{BASIS}/{lid}/abbrechen", None),
                    ("get", f"{BASIS}/{lid}/dateien/1", None),
                    ("post", f"{BASIS}/{lid}/anhaengen", {"product_id": pid, "nr": 1}),
                    ("post", f"{BASIS}/{lid}/verwerfen", None)]

            def aufruf(c, art, weg, d):
                return getattr(c, art)(weg, json=d, headers=H) if art == "post" else c.get(weg)
            for wer in ("wart", "fuehrung", "pruefer", "nutzer"):
                for art, weg, d in wege:
                    r = aufruf(k[wer], art, weg, d)
                    assert r.status_code == 403, (wer, weg, r.status_code)
            for art, weg, d in wege:
                assert aufruf(app.test_client(), art, weg, d).status_code == 401, weg
            # Material-Verwaltung (fremder Lauf: lesen ja, verwerfen 403) und Plattform-Verwaltung (eigener).
            kat = k["katalog"]
            assert kat.get(BASIS).status_code == 200 and kat.get(f"{BASIS}/{lid}").status_code == 200
            assert kat.get(f"{BASIS}/{lid}/dateien/1").status_code == 200
            assert kat.post(f"{BASIS}/{lid}/abbrechen", headers=H).status_code == 409          # läuft nicht mehr
            assert kat.post(f"{BASIS}/{lid}/verwerfen", headers=H).status_code == 403
            r = kat.post(f"{BASIS}/{lid}/anhaengen", json={"product_id": pid, "nr": 1}, headers=H)
            assert r.status_code == 200, r.get_json()
            assert k["adm"].get(BASIS).json["recherche"]["id"] == lid
            assert k["adm"].post(f"{BASIS}/{lid}/verwerfen", headers=H).status_code == 200
            alt = einsetzen(Attrappe(antworter(server, ids["gurte"], {"geprueft": []})))
            try:
                r = kat.post(BASIS, json=formular(ids["gurte"], article_no="PR-3"), headers=H)
                assert r.status_code == 202, r.get_json()
                lauf_ende(app, r.json["recherche"]["id"])
            finally:
                ki.CLIENT = alt
            # darf.recherche: Material-Verwaltung mit Schlüssel – sonst nicht; in der Übung fehlt das Feld.
            assert kat.get("/api/material/start").json["darf"]["recherche"] is True
            assert k["adm"].get("/api/material/start").json["darf"]["recherche"] is True
            for wer in ("wart", "fuehrung", "pruefer"):
                assert k[wer].get("/api/material/start").json["darf"]["recherche"] is False, wer
            html = kat.get("/materialablage/katalog").get_data(as_text=True)
            darf = json.loads(re.search(r'data-darf="([^"]*)"', html).group(1).replace("&#34;", '"'))
            assert darf["recherche"] is True and darf["katalog"] is True, darf
            os.environ.pop("ANTHROPIC_API_KEY")
            try:
                assert kat.get("/api/material/start").json["darf"]["recherche"] is False
                # Ohne Schlüssel bleibt Lesen, Start und Abbrechen antworten 503.
                assert kat.get(BASIS).status_code == 200
                assert kat.post(BASIS, json=formular(), headers=H).status_code == 503
                assert kat.post(f"{BASIS}/{lid}/abbrechen", headers=H).status_code == 503
            finally:
                os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
            assert all("recherche" not in d for d in einfuehrung.DARF_MATERIAL.values())
            html = kat.get("/materialablage/katalog?uebung=verwaltung").get_data(as_text=True)
            m = re.search(r'data-darf="([^"]*)"', html)
            if m:
                darf = json.loads(m.group(1).replace("&#34;", '"'))
                assert "recherche" not in darf, darf
        finally:
            mails_zurueck(alt_mail)
            netz_zurueck(alt_netz)
            server.stop()
    print("Rechte der Recherche im Produktdialog bestanden.")


if __name__ == "__main__":
    test_downloads()
    test_tropfender_download()
    test_adressen()
    test_zusammenfuehren_regeln()
    test_ergebnis_robust()
    test_fotos_ohne_kommentar()
    test_pruefung_ausweichen_unklar_abgerufen()
    test_lauf_und_uebernahme()
    test_von_anthropic_gesperrte_domains()
    test_uebernahme_robust()
    test_rechte_und_wechselwirkungen()
    test_wettlauf_konto_tote()
    test_start_ohne_meldung()
    test_eigener_lauf_und_verwerfen()
    test_anhaengen_ohne_meldung()
    test_anhaengen_aus_meldung()
    test_nachbesserung_anhaengen()
    test_aufraeumen_konto_tote()
    test_reiter_rechte()
    print("Alle Tests der Recherche bestanden.")
