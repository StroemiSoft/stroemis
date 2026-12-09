"""Recherche per Claude API im Browser – Karte und Dialoge an der Produktmeldung, Reiter „Recherche“ im Produktdialog,
Nacharbeit, Übung:  python tests/test_mat_recherche_browser.py  oder  pytest …

Die Abläufe der Funktion „recherche“ in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium –
ohne Chromium „übersprungen“ mit rc 0. Ein Server, ein Chromium bei 1280×900 (Maus), für die Maße am Telefon kurz ein
zweites (344×882, Touch). Statt der Claude API antwortet die Attrappe aus test_ki.py, Dateien kommen vom lokalen
HTTPS-Server (mat_welt.netz_server) – keine echten API-Aufrufe, keine Downloads aus dem Netz. Die Seite fragt bei einem
laufenden Lauf alle 5 s nach; der Test hält fest, dass die Seite 5 s verlangt, und lässt den Zeitgeber dieser Nachfrage
nach 0,4 s auslösen (sonst wartete jeder Lauf 5 s).

Was test_material_recherche.py und test_material_recherche_reiter.py bis Dezember 2026 als Quelltext von material.js und
material.css prüften (test_oberflaeche_statisch, test_statisch), steht hier als Verhalten (Grundsatz 3 des Plans „Tests der
Materialablage nach Funktion umbauen“); dazu der ganze Ablauf aus test_material_nacharbeit_recherche.py. Die Schnittstelle
prüft test_mat_recherche.py.

  1. Karte und Startdialog: Knopf nur mit Recherche, Startdialog mit einer Hauptaktion, Statuszeile beim Lauf, ein Satz
     über der Liste statt je Karte, Nachfragen alle 5 s nur bei sichtbarer Seite, ohne Schlüssel lesbar ohne
     „Abbrechen“, Abbrechen (nicht endgültig), Kontingent.
  2. Vorschlag ansehen und Übernahme: Fokus, Hauptaktion, Links nur http(s), Karten nach der Dialogbreite, Felder des
     Produktdialogs mit Fundstelle, abgewählte Ausführung ruht, Esc fragt nach, Fehler an der Artikelnummer, Teilfehler
     mit „Fehlendes nachladen“.
  3. Reiter „Recherche“ im Produktdialog: nur für neue Produkte, Reihenfolge der Reiter, graue Knöpfe, Sätze und Verben,
     Start ohne Angaben, Kontingent, steht schon im Katalog, Lauf und Abbrechen, Verwerfen, In die Felder übernehmen,
     eigenes Bild, neuer Start nach der Übernahme, Anlegen mit Teilfehler, gesperrte Ausführung, abgelehntes Anhängen,
     aus einer Meldung; Maße (Dialogbreite, Lage, Telefon).
  4. Nacharbeit eines Imports: „Im Katalog anlegen“ mit den Reitern „Produkt“ und „Recherche“ (Wunsch vom 26.11.2026),
     ohne Schlüssel ohne Reiter; die Übung kennt keine Recherche.
Alle Namen, Nummern und Angaben sind Platzhalter."""
import base64
import json
import os
import re
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (H, antworter, bestandsliste_csv, bestandsimport_uebernehmen, jpeg, katalog_grund,  # noqa: E402
                      netz_einsetzen, netz_server, netz_zurueck, ordner)
from test_ki import SCHLUESSEL, Attrappe, _Strom, einsetzen, nachricht, text as ki_text  # noqa: E402
from test_mat_antrag_browser import client, oben  # noqa: E402
from test_mat_bestand_browser import alle_zu, da, stil, text, tippe, wert  # noqa: E402

API = "/api/material"
REITER = "[...document.querySelectorAll('dialog[open] [role=tab]')].map((t) => t.dataset.reiter)"
# Die Nachfrage bei laufendem Lauf (Karte und Reiter) wartet 5 s – der Test notiert die verlangte Zeit und lässt sie
# nach 0,4 s auslösen. Erkannt an ihrem Rumpf („nachfrage = null“); alle anderen Zeitgeber bleiben, wie sie sind.
SCHNELL = """(() => { const orig = window.setTimeout; window.__rsUhr = [];
  window.setTimeout = function (f, ms, ...rest) {
    if (typeof f === 'function' && ms === 5000 && String(f).includes('nachfrage = null')) { window.__rsUhr.push(ms); ms = 400; }
    return orig.call(window, f, ms, ...rest); }; })();"""
RS_NUMMERN = {"PR-1": "RS-1", "PR-2": "RS-2", "PR-9": "RS-9"}      # Lauf im Reiter: drei neue Ausführungen


# --- Hilfen -------------------------------------------------------------------------------------------------------------

def setzen(s, sel, wert_):
    """Wert eines Felds setzen und input/change auslösen (wie Tippen)."""
    s.js(f"""(() => {{ const f = document.querySelector({json.dumps(sel)}); f.value = {json.dumps(wert_)};
      f.dispatchEvent(new Event('input', {{ bubbles: true }})); f.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()""")


def toast_mit(s, teil, sek=15):
    """Wartet, bis der Toast teil enthält – liefert seinen Text."""
    assert da(s, f"document.querySelector('#toast') && document.querySelector('#toast').textContent.includes({json.dumps(teil)})",
              sek), (teil, text(s, "#toast"))
    return text(s, "#toast")


def rueckfrage(s, enthaelt, ok, nein):
    """Die Rückfrage (S.confirm) nennt enthaelt; „ok“ ist ein roter Hauptknopf OHNE danger (nicht endgültig), „nein“ grau
    davor."""
    assert da(s, "document.querySelector('dialog[open] #c-ok')", 10), "Rückfrage"
    r = s.js("""(() => { const d = [...document.querySelectorAll('dialog[open]')].pop();
      return { text: d.innerText.replace(/\\s+/g, ' ').trim(), ok: d.querySelector('#c-ok').className,
               okText: d.querySelector('#c-ok').textContent.trim(), nein: d.querySelector('#c-no').className,
               neinText: d.querySelector('#c-no').textContent.trim() }; })()""")
    assert enthaelt in r["text"] and r["ok"] == "btn" and r["okText"] == ok and r["nein"] == "btn secondary" \
        and r["neinText"] == nein, r
    return r


def knopf_texte(s, wurzel):
    """Text und Klasse aller sichtbaren Knöpfe unter wurzel."""
    return s.js(f"""[...document.querySelectorAll({json.dumps(wurzel + " button")})].filter((b) => b.getClientRects().length)
      .map((b) => [b.className, b.textContent.replace(/\\s+/g, ' ').trim()])""")


def nachfragen(u, teil, von, sek=0):
    """Die Nachfragen (GET …teil) seit dem Eintrag von im Protokoll des Servers – wartet bis zu sek Sekunden auf eine."""
    ende = time.time() + sek
    while True:
        gefunden = [p for m, p, _ in u.protokoll[von:] if m == "GET" and p.endswith(teil)]
        if gefunden or time.time() >= ende:
            return gefunden
        time.sleep(0.1)


def letzter_lauf(u):
    return u.sql("SELECT id, status, bezug FROM ki_laeufe ORDER BY id DESC LIMIT 1")[0]


def lauf_ende(u, lid):
    from app import ki
    assert ki.warten(lid, 30), "Recherche nicht fertig"
    return u.sql("SELECT status FROM ki_laeufe WHERE id = ?", (lid,))[0]["status"]


def haengend():
    """Eine Attrappe, deren Antwort hängt, bis der Lauf abbricht."""
    strom = _Strom(nachricht([ki_text("nie")]), haengen=True)
    return Attrappe(lambda anfrage, nr: strom)


def datei_beiseite(u, lid, titel):
    """Die Datei eines Vorschlags (nach Titel) vom Server nehmen – liefert eine Funktion, die sie zurücklegt."""
    erg = json.loads(u.sql("SELECT ergebnis_json FROM ki_laeufe WHERE id = ?", (lid,))[0]["ergebnis_json"])
    f = next(x for x in erg["vorschlag"]["dateien"] if x["titel"] == titel)
    pfad = os.path.join(u.app.config["DATA_DIR"], "ki", str(lid), f["sha256"] + ".pdf")
    os.rename(pfad, pfad + ".beiseite")
    return lambda: os.rename(pfad + ".beiseite", pfad)


def groesse(s, breite, hoehe, touch=False):
    s.b.rufen("Emulation.setDeviceMetricsOverride", width=breite, height=hoehe, deviceScaleFactor=1, mobile=touch)
    s.b.warten(0.3)


def anzeige(s, sel):
    """display der ersten Zelle und des Tabellenkopfs einer Vorschlagstabelle."""
    return s.js(f"""(() => {{ const t = document.querySelector({json.dumps(sel)}); if (!t) return null;
      return [getComputedStyle(t.querySelector('td')).display, getComputedStyle(t.querySelector('thead')).display]; }})()""")


def meldungen_oeffnen(s, filter_="offen"):
    s.oeffnen(f"/materialablage/katalog/meldungen?status={filter_}", warten=0.3)
    assert da(s, "document.querySelector('.mat-filter') && document.querySelector('h1')", 15), "Produktmeldungen laden nicht"
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close())")


def karte(s, mid, sel=""):
    return f"#meldung-{mid} {sel}".strip()


# --- Aufbau ---------------------------------------------------------------------------------------------------------------

def aufbauen(u):
    """Grundkatalog, PR-9 schon im Katalog, zwei Meldungen des Materialwarts in „Übung Gliederung“: m1 (Rettungsgurt
    Probe, PR-1, mit Links und Bemerkung) und m2 (Seil Probe, ohne Links). Dazu ein Import mit zwei offenen Zeilen für
    die Nacharbeit."""
    ids = katalog_grund(u.adm)
    r = u.adm.post(f"{API}/produkte", json={"category_id": ids["gurte"], "manufacturer": "Hersteller", "model":
                                            "Rettungsgurt Probe", "article_no": "PR-9", "material_kind": "textil",
                                            "lifetime_years": 10})
    assert r.status_code == 201, r.get_json()
    d = {"ids": ids, "pr9": r.json["produkt"]["id"], "kat": client(u, "matverwaltung")}
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    wart = client(u, "materialwart")
    for name, f in (("m1", {"model": "Rettungsgurt Probe", "article_no": "PR-1", "norm": "EN 813",
                            "note": "Gehört Max Platzhalter, bitte schnell",
                            "links": "https://hersteller.test/produkt?ref=haendler\nhttps://haendler.test/angebot?id=5"}),
                    ("m2", {"model": "Seil Probe", "article_no": "SP-1", "note": "", "links": ""})):
        r = wart.post(f"{API}/meldungen", json=dict({"manufacturer": "Hersteller", "folder_id": gid}, **f), headers=H)
        assert r.status_code == 201, r.get_json()
        d[name] = r.json["meldung"]["id"]
    # Nacharbeit: ein Lager mit einem Import aus zwei Zeilen, die kein Produkt treffen.
    r = u.adm.post(f"{API}/ordner", json={"name": "OG Platzhalter", "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    d["lager"] = lager = ordner(u.adm, r.json["ordner"]["id"], "Lager Platzhalter")
    r = bestandsimport_uebernehmen(u.adm, lager, bestandsliste_csv([
        ["Hersteller", "Modell", "Artikelnummer", "Seriennummer"],
        ["Hersteller", "Rettungsgurt Probe", "NA-1", "NR-0001"], ["Andere", "Seil Platzhalter", "SP-9", "NR-0002"]]))
    assert r.status_code == 201, r.get_json()
    zeilen = u.sql("SELECT r.id FROM mat_import_row r JOIN mat_import i ON i.id = r.import_id WHERE i.folder_id = ? "
                   "AND r.status = 'offen' ORDER BY r.id", (lager,))
    assert len(zeilen) == 2, zeilen
    d["zeilen"] = [z["id"] for z in zeilen]
    return d


# --- 1. Karte und Startdialog -----------------------------------------------------------------------------------------------

def karte_und_start(u, d, s, server):
    """Herkunft: test_material_recherche.py::test_oberflaeche_statisch (Karte, Sperrsatz V6, Statuszeile, Nachfragen,
    Startdialog, Abbrechen nicht endgültig)."""
    from app import ki
    m1, m2 = d["m1"], d["m2"]
    meldungen_oeffnen(s)
    # Knopf nur mit Recherche (recherche_moeglich) und ohne laufenden Lauf: grau, „Recherchieren lassen“; kein Sperrsatz.
    for mid in (m1, m2):
        assert knopf_texte(s, karte(s, mid, ".btn-row"))[-1] == ["btn secondary small", "Recherchieren lassen"], mid
        assert s.js(f"document.querySelector('{karte(s, mid, '[data-act=recherche]')}').getAttribute('aria-disabled')") is None
    assert not s.js("document.querySelector('#mr-grund')") and "Recherchieren lassen" in text(s, ".help")
    # Startdialog: Herstellerseite aus den Links, Bemerkung zur Kontrolle, was hinausgeht, eine rote Hauptaktion.
    tippe(s, karte(s, m1, "[data-act=recherche]"))
    assert da(s, "document.querySelector('dialog[open] #rs-ok')", 10), "Startdialog"
    o = oben(s)
    assert o["haupt"] == ["rs-ok"] and not o["ghost"] and [k for k in o["knoepfe"] if k[0] == "rs-ok"][0][2] == "Recherchieren" \
        and not any("…" in k[2] or "danger" in k[1] for k in o["knoepfe"]), o
    assert wert(s, "#rs-domains") == "hersteller.test" and s.js("document.activeElement.id") == "rs-domains"
    assert "Gehört Max Platzhalter" in text(s, ".mat-recherche-bemerkung") and not s.js("document.querySelector('#rs-bemerkung').checked")
    assert "Anthropic" in text(s, ".mat-recherche-datenschutz") and s.js("document.querySelectorAll('.mat-recherche-datenschutz li').length") == 4
    # Ohne Domain: Fehler am Feld, keine Anfrage.
    vorher = len(u.protokoll)
    setzen(s, "#rs-domains", "")
    tippe(s, "#rs-ok")
    assert da(s, "document.querySelector('#rs-domains').getAttribute('aria-invalid') === 'true'", 5), "Fehler am Feld"
    assert not [p for m, p, _ in u.protokoll[vorher:] if m == "POST"]
    # Start mit einer hängenden Antwort: Statuszeile (role=status) mit „Abbrechen“, der Knopf weg; die andere Karte
    # verweist ausgegraut auf EINEN Satz über der Liste.
    alt = einsetzen(haengend())
    try:
        setzen(s, "#rs-domains", "hersteller.test")
        tippe(s, "#rs-ok")
        toast_mit(s, "Recherche gestartet")
        assert da(s, f"document.querySelector('{karte(s, m1, '.mat-recherche-stand')}')", 10), "Statuszeile"
        lid = letzter_lauf(u)["id"]
        assert s.js(f"document.querySelector('{karte(s, m1, '.mat-recherche-stand')}').getAttribute('role')") == "status"
        assert text(s, karte(s, m1, ".mat-recherche-stand")).startswith("Recherche läuft")
        assert knopf_texte(s, karte(s, m1, ".mat-recherche-zeile")) == [["lnk", "Abbrechen"]]
        assert not s.js(f"document.querySelector('{karte(s, m1, '[data-act=recherche]')}')")
        assert s.js("document.querySelectorAll('#mr-grund').length") == 1 \
            and s.js("document.querySelector('#mr-grund').className") == "notice mat-recherche-sperre" \
            and "läuft schon" in text(s, "#mr-grund")
        k2 = karte(s, m2, "[data-act=recherche]")
        assert s.js(f"document.querySelector('{k2}').getAttribute('aria-disabled')") == "true" \
            and s.js(f"document.querySelector('{k2}').getAttribute('aria-describedby')") == "mr-grund"
        tippe(s, k2)
        s.b.warten(0.3)
        assert not s.js("document.querySelector('dialog[open]')"), "ausgegraut öffnet keinen Dialog"
        # Nachfragen: die Seite verlangt 5 s; nur solange sie sichtbar ist – danach wieder.
        weg = f"/meldungen/{m1}/recherche"
        von = len(u.protokoll)
        assert nachfragen(u, weg, von, 5), "keine Nachfrage beim Lauf"
        assert set(s.js("window.__rsUhr")) == {5000}, s.js("window.__rsUhr")
        s.js("Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });"
             "document.dispatchEvent(new Event('visibilitychange'))")
        s.b.warten(0.5)
        von = len(u.protokoll)
        s.b.warten(1.5)
        assert not nachfragen(u, weg, von), "Nachfrage bei verdeckter Seite"
        s.js("delete document.visibilityState; document.dispatchEvent(new Event('visibilitychange'))")
        assert nachfragen(u, weg, von, 5), "keine Nachfrage nach dem Wiederzeigen"
        # Ohne Schlüssel bleibt die Statuszeile lesbar, nur „Abbrechen“ fehlt (V2).
        os.environ.pop("ANTHROPIC_API_KEY")
        try:
            meldungen_oeffnen(s)
            assert da(s, f"document.querySelector('{karte(s, m1, '.mat-recherche-stand')}')", 10)
            assert knopf_texte(s, karte(s, m1, ".mat-recherche-zeile")) == [] \
                and not s.js("document.querySelector('[data-act=recherche]')")
        finally:
            os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
        # Abbrechen: Rückfrage nicht endgültig, danach „abgebrochen“ an der Karte und „Erneut recherchieren“.
        meldungen_oeffnen(s)
        tippe(s, karte(s, m1, "[data-act=recherche-abbrechen]"))
        rueckfrage(s, "abbrechen? Ein Vorschlag entsteht dann nicht", "Recherche abbrechen", "Weiterlaufen lassen")
        tippe(s, "dialog[open] #c-ok")
        assert lauf_ende(u, lid) == "abgebrochen"
    finally:
        ki.CLIENT = alt
    assert da(s, f"document.querySelector('{karte(s, m1, '.mat-recherche-zeile')}') && "
                 f"document.querySelector('{karte(s, m1, '.mat-recherche-zeile')}').textContent.includes('abgebrochen')", 15)
    assert text(s, karte(s, m1, "[data-act=recherche]")) == "Erneut recherchieren"
    # Erneut, diesmal mit Vorschlag: der Dialog sagt nichts von „ersetzt“ (es gab keinen Vorschlag); fertig per Nachfrage.
    alt = einsetzen(Attrappe(antworter(server, d["ids"]["gurte"], {"geprueft": []})))
    try:
        tippe(s, karte(s, m1, "[data-act=recherche]"))
        assert da(s, "document.querySelector('dialog[open] #rs-ok')", 10)
        assert "ersetzt" not in oben(s)["text"]
        tippe(s, "#rs-ok")
        toast_mit(s, "Recherche gestartet")
        toast_mit(s, "fertig – der Vorschlag steht an der Meldung", 30)
        d["lauf_m1"] = letzter_lauf(u)["id"]
    finally:
        ki.CLIENT = alt
    assert da(s, f"document.querySelector('{karte(s, m1, '[data-act=vorschlag]')}')", 10)
    assert s.js(f"document.querySelector('{karte(s, m1, '[data-act=vorschlag]')}').className") == "btn secondary small"
    assert text(s, karte(s, m1, ".mat-recherche-zeile")).startswith("Recherche vom ")
    # Kontingent aufgebraucht (zwei von zwei): beide Knöpfe ausgegraut, der Grund steht einmal über der Liste.
    os.environ["MATERIAL_RECHERCHE_JE_MONAT"] = "2"
    try:
        meldungen_oeffnen(s)
        assert da(s, "document.querySelector('#mr-grund')", 10) and "aufgebraucht" in text(s, "#mr-grund")
        for mid in (m1, m2):
            k = karte(s, mid, "[data-act=recherche]")
            assert s.js(f"document.querySelector('{k}').getAttribute('aria-disabled')") == "true", mid
        assert s.js("document.querySelectorAll('#mr-grund').length") == 1
    finally:
        os.environ.pop("MATERIAL_RECHERCHE_JE_MONAT")


# --- 2. Vorschlag ansehen und Übernahme an der Meldung ----------------------------------------------------------------------

def vorschlag_und_uebernahme(u, d, s):
    """Herkunft: test_material_recherche.py::test_oberflaeche_statisch (Dialoge „Vorschlag ansehen“, „Produkte aus der
    Recherche anlegen“, „Nicht alle Dateien angehängt“; Links nur http(s); Karten nach der Dialogbreite) und
    test_material_recherche_reiter.py::test_oberflaeche_statisch (Satz „Mehrere Ausführungen auf einmal“)."""
    m1, lid = d["m1"], d["lauf_m1"]
    # Eine Fundstelle mit einer Adresse, die kein http(s) ist (aus dem Netz kann alles kommen): Text ohne Link.
    erg = json.loads(u.sql("SELECT ergebnis_json FROM ki_laeufe WHERE id = ?", (lid,))[0]["ergebnis_json"])
    erg["vorschlag"]["gemeinsam"]["manufacturer"]["quelle_url"] = "javascript:alert(1)"
    erg["vorschlag"]["gemeinsam"]["manufacturer"]["fundstelle"] = "Platzhalter-Fundstelle"
    u.sql("UPDATE ki_laeufe SET ergebnis_json = ? WHERE id = ?", (json.dumps(erg), lid))
    meldungen_oeffnen(s)
    tippe(s, karte(s, m1, "[data-act=vorschlag]"))
    assert da(s, "document.querySelector('dialog[open] .mat-vorschlag table')", 10), "Vorschlag"
    o = oben(s)
    assert o["haupt"] == ["vs-anlegen"] and ["vs-anlegen", "btn", "Produkte anlegen"] in o["knoepfe"] \
        and not any(k[0] == "vs-nach" for k in o["knoepfe"]), o
    assert s.js("document.activeElement.tagName") == "H2" and "Vorschlag für" in s.js("document.activeElement.textContent")
    assert "Platzhalter-Fundstelle" in o["text"] \
        and not s.js("document.querySelector('dialog[open] a[href^=\"javascript\"]')") \
        and s.js("[...document.querySelectorAll('dialog[open] .mat-vorschlag a[target=_blank]')].every((a) => /^https?:/.test(a.getAttribute('href')) || a.getAttribute('href').startsWith('/api/'))")
    # Karten nach der Dialogbreite (V4): bei 860 px Fenster noch Tabelle (der Dialog ist breiter als 640 px), bei 600 px Karten.
    tab = "dialog[open] .mat-vs-tabelle"
    assert anzeige(s, tab) == ["table-cell", "table-header-group"], anzeige(s, tab)
    groesse(s, 860, 900)
    assert anzeige(s, tab) == ["table-cell", "table-header-group"], anzeige(s, tab)
    groesse(s, 600, 900)
    assert anzeige(s, tab) == ["block", "none"], anzeige(s, tab)
    groesse(s, 1280, 900)
    alle_zu(s)
    # Aus der Meldung im Produktdialog: derselbe Lauf, mit dem Satz zu mehreren Ausführungen.
    tippe(s, karte(s, m1, "[data-act=anlegen]"))
    assert da(s, "document.querySelector('dialog[open] #pd-reiter-recherche')", 10), "Reiter „Recherche“"
    assert s.js(REITER) == ["produkt", "bestandteile", "recherche"], s.js(REITER)
    assert "Die Recherche zu dieser Meldung ist fertig." in text(s, "#pd-rs-hinweis")
    tippe(s, "#pd-reiter-recherche")
    assert da(s, "document.querySelector('#pd-rs-uebernehmen')", 10)
    assert "Mehrere Ausführungen auf einmal: „Vorschlag ansehen“ an der Meldung." in text(s, "#pd-teil-recherche")
    assert not s.js("document.querySelector('#pd-rs-verwerfen')")          # an einer Meldung nicht
    alle_zu(s)

    # Übernahme: dieselben Felder wie der Produktdialog (ohne Artikelnummer und Bemerkung), Fundstelle darunter.
    tippe(s, karte(s, m1, "[data-act=vorschlag]"))
    assert da(s, "document.querySelector('dialog[open] #vs-anlegen')", 10)
    tippe(s, "#vs-anlegen")
    assert da(s, "document.querySelector('dialog[open] #ue-ok')", 10), "Übernahme"
    assert s.js("document.activeElement.tagName") == "H2" \
        and s.js("document.activeElement.textContent") == "Produkte aus der Recherche anlegen"
    o = oben(s)
    assert o["haupt"] == ["ue-ok"] and ["ue-ok", "btn", "Anlegen"] in o["knoepfe"] and not o["ghost"], o
    felder = s.js("['pd-kat', 'pd-her', 'pd-mod', 'pd-art', 'pd-desc', 'pd-mk', 'pd-int', 'pd-ld', 'pd-lq']"
                  ".map((i) => [i, document.getElementById(i) ? document.getElementById(i).tagName : null])")
    assert dict(felder) == {"pd-kat": "SELECT", "pd-her": "INPUT", "pd-mod": "INPUT", "pd-art": None, "pd-desc": None,
                            "pd-mk": "SELECT", "pd-int": "INPUT", "pd-ld": "INPUT", "pd-lq": "TEXTAREA"}, felder
    assert wert(s, "#pd-kat") == str(d["ids"]["gurte"]) and wert(s, "#pd-ld") == "10" and text(s, "#pd-int-hilfe")
    assert "Fundstelle:" in text(s, "#pd-lq-quelle") or "Fundstelle:" in text(s, "#pd-ld-quelle")
    assert s.js("document.querySelector('.mat-ue-ausf.nicht[data-nr=\"3\"]').textContent").count("Steht schon im Katalog")
    # Vorgewählt ist die gemeldete Artikelnummer; abgewählt ruhen die Felder (ausgegraut, inert), gewählt sind sie aktiv.
    ruht = ("(() => { const f = document.querySelector('.mat-ue-ausf[data-nr=\"2\"]'); return [f.querySelector('.ue-an').checked, "
            "f.classList.contains('aus'), f.querySelector('.mat-ue-felder').inert, f.querySelector('.ue-art').disabled]; })()")
    assert s.js("document.querySelector('.mat-ue-ausf[data-nr=\"1\"] .ue-an').checked") and s.js(ruht) == [False, True, True, True]
    tippe(s, ".mat-ue-ausf[data-nr='2'] .ue-an")
    assert s.js(ruht) == [True, False, False, False], s.js(ruht)
    # Die Artikelnummer wird wie im Produktdialog geprüft.
    setzen(s, "#ue-2-art", "PR-9")
    assert da(s, "document.querySelector('#ue-2-art-hilfe').textContent.includes('Schon vergeben')", 5)
    setzen(s, "#ue-2-art", "PR-2")
    # Esc nach einer Änderung fragt nach – „Weiter bearbeiten“ lässt den Dialog stehen.
    s.taste()
    rueckfrage(s, "Eingaben verwerfen?", "Verwerfen", "Weiter bearbeiten")
    tippe(s, "dialog[open] #c-no")
    assert da(s, "document.querySelector('dialog[open] #ue-ok')", 5)
    # Fehler an der Artikelnummer (B2): am Feld, Fokus dort.
    setzen(s, "#ue-1-art", "PR-9")
    tippe(s, "#ue-ok")
    assert da(s, "document.querySelector('#ue-1-art').getAttribute('aria-invalid') === 'true'", 10), oben(s)["text"][-300:]
    assert s.js("document.activeElement.id") == "ue-1-art"
    setzen(s, "#ue-1-art", "PR-1")
    # Teilfehler: die Konformitätserklärung fehlt beim Anhängen – „Fehlendes nachladen“ ist Hauptaktion und hat den Fokus.
    zurueck = datei_beiseite(u, lid, "EU-Konformitätserklärung Probe")
    try:
        tippe(s, "#ue-ok")
        toast_mit(s, "2 Produkte angelegt")
        assert da(s, "document.querySelector('dialog[open] #ue-nach')", 10), "Teilfehler"
        o = oben(s)
        assert o["haupt"] == ["ue-nach"] and "Nicht alle Dateien angehängt" in o["text"] \
            and "EU-Konformitätserklärung Probe" in o["text"], o
        assert s.js("document.activeElement.id") == "ue-nach"
        tippe(s, "dialog[open] [data-close]")
        # Der Vorschlag danach: „Fehlendes nachladen“ grau (nur, weil etwas fehlt), kein Anlegen mehr.
        meldungen_oeffnen(s, "erledigt")
        assert "Aus der Recherche vom" in text(s, karte(s, m1, ".mat-recherche-zeile"))
        tippe(s, karte(s, m1, "[data-act=vorschlag]"))
        assert da(s, "document.querySelector('dialog[open] #vs-nach')", 10)
        o = oben(s)
        assert o["haupt"] == [] and ["vs-nach", "btn secondary", "Fehlendes nachladen"] in o["knoepfe"] \
            and "1 gewählte Datei hängt noch nicht am Produkt." in o["text"], o
    finally:
        zurueck()
    tippe(s, "#vs-nach")
    toast_mit(s, "1 Datei nachgeladen")
    assert da(s, "!document.querySelector('dialog[open]')", 5)


# --- 3. Reiter „Recherche“ im Produktdialog -----------------------------------------------------------------------------------

def produkt_neu(s):
    """„+ Produkt anlegen“ im Katalog – wartet auf den Dialog mit dem Reiter „Recherche“."""
    s.oeffnen("/materialablage/katalog", warten=0.3)
    assert da(s, "document.querySelector('[data-act=produkt-neu]')", 15), "Katalog lädt nicht"
    s.js("document.querySelectorAll('dialog[open]').forEach((d) => d.close())")
    s.js("document.querySelector('[data-act=produkt-neu]').click()")       # am Telefon liegt die Liste beim Laden darüber
    assert da(s, "document.querySelector('dialog[open] #pd-reiter-recherche')", 10), "Produktdialog mit Reiter „Recherche“"


def zum_reiter(s, name, warten_auf):
    tippe(s, f"#pd-reiter-{name}")
    assert da(s, f"!document.querySelector('#pd-teil-{name}').hidden && ({warten_auf})", 10), \
        (name, text(s, f"#pd-teil-{name}")[:300])


def reiter_knoepfe_grau(s):
    """Im Reiter nur graue Knöpfe und Textknöpfe – „Anlegen“ in der Knopfzeile bleibt die eine Hauptaktion; keine „…“
    und keine Piktogramme in den Knöpfen."""
    knoepfe = knopf_texte(s, "#pd-teil-recherche")
    assert {k for k, _ in knoepfe} <= {"btn secondary", "lnk"}, knoepfe
    assert not [t for _, t in knoepfe if "…" in t or re.search(r"[←-⯿\U0001f300-\U0001faff]", t)], knoepfe
    assert oben(s)["haupt"] == ["pd-ok"], oben(s)
    return [t for _, t in knoepfe]


def telefon(u):
    """Am Telefon (344 × 882, Fold zugeklappt, Touch): drei Reiter passen in die Leiste (kleinerer Innenabstand nur hier,
    O1), der Dialog hängt oben (8 px), unter der Zeile mit „Verwerfen“ 18 px Abstand für die Tippfläche (O9)."""
    t = u.seite("matverwaltung", 344, 882, touch=True, angebot=False)
    try:
        produkt_neu(t)
        zum_reiter(t, "recherche", "document.querySelector('#pd-rs-verwerfen')")
        leiste = t.js("(() => { const l = document.querySelector('dialog[open] [role=tablist]');"
                      " return [l.scrollWidth, l.clientWidth, getComputedStyle(l.querySelector('button')).paddingLeft,"
                      " new Set([...l.querySelectorAll('button')].map((b) => Math.round(b.getBoundingClientRect().top))).size]; })()")
        assert leiste[0] <= leiste[1] and leiste[2] == "8px" and leiste[3] == 1, leiste
        assert stil(t, "#pd-teil-recherche .mat-recherche-zeile", "marginBottom") == ["18px"]
        assert t.js("Math.round(document.querySelector('dialog[open]').getBoundingClientRect().top)") == 8
    finally:
        t.schliessen()


def reiter(u, d, s, server):
    """Herkunft: test_material_recherche_reiter.py::test_oberflaeche_statisch (Bedingungen, Reihenfolge, Knöpfe, Sätze,
    Nachfragen, Übernahme in die Felder, Anlegen mit anhaengen, AB2, AB4/S2, AB5, O1–O9) und
    test_material_recherche.py::test_oberflaeche_statisch (Feldbausteine des Produktdialogs, Tippflächen)."""
    from app import ki
    gurte = d["ids"]["gurte"]
    produkt_neu(s)
    assert s.js(REITER) == ["produkt", "bestandteile", "recherche"], s.js(REITER)
    dlg = "dialog[open]"
    breite, oben_produkt = s.js(f"(() => {{ const r = document.querySelector('{dlg}').getBoundingClientRect(); "
                                "return [Math.round(r.width), Math.round(r.top)]; })()")
    d["breite_produktdialog"] = breite
    # Ohne Hersteller und Modell: der Grund am ausgegrauten Knopf.
    zum_reiter(s, "recherche", "document.querySelector('#pd-rs-los')")
    assert text(s, "#pd-rs-grund") == "Bitte zuerst im Reiter „Produkt“ Hersteller und Modell eintragen." \
        and s.js("document.querySelector('#pd-rs-los').getAttribute('aria-disabled')") == "true"
    assert reiter_knoepfe_grau(s) == ["Recherchieren lassen"]
    # Kein Höhensprung (O9: der Dialog hängt bei 10dvh − 3 px) und keine breite Fassung (.mat-vorschlag gehört nicht hierher).
    assert s.js(f"Math.round(document.querySelector('{dlg}').getBoundingClientRect().top)") == oben_produkt == 87
    assert s.js(f"Math.round(document.querySelector('{dlg}').getBoundingClientRect().width)") == breite < 900
    assert not s.js(f"document.querySelector('{dlg} .mat-vorschlag')")
    assert stil(s, f"{dlg} .dlg-actions", "position") == ["sticky"]
    # Kontingent aufgebraucht: nur dieser Satz, nicht noch „Kontingent: noch 0 von 2“ (O8).
    zum_reiter(s, "produkt", "true")
    setzen(s, "#pd-kat", str(gurte))
    for sel, w in (("#pd-her", "Hersteller"), ("#pd-mod", "Rettungsgurt Probe"), ("#pd-art", "PR-9")):
        setzen(s, sel, w)
    benutzt = u.sql("SELECT COUNT(*) AS n FROM ki_laeufe WHERE art = 'mat_recherche'")[0]["n"]
    os.environ["MATERIAL_RECHERCHE_JE_MONAT"] = str(benutzt)
    try:
        zum_reiter(s, "recherche", "document.querySelector('#pd-rs-grund').textContent.includes('aufgebraucht')")
        assert "Kontingent: noch" not in text(s, "#pd-teil-recherche")
    finally:
        os.environ.pop("MATERIAL_RECHERCHE_JE_MONAT")
    # Ein anderer Hersteller lädt den Stand neu (B1 A) – zurück zu „Hersteller“: die Herstellerseite der letzten Recherche
    # (B4 A), das Kontingent als Zeile.
    for her in ("Herstellerin", "Hersteller"):
        zum_reiter(s, "produkt", "true")
        setzen(s, "#pd-her", her)
        zum_reiter(s, "recherche", "document.querySelector('#pd-teil-recherche').textContent.includes('Kontingent: noch')")
    assert da(s, "document.querySelector('#pd-rs-domains').value === 'hersteller.test'", 5), wert(s, "#pd-rs-domains")
    assert "Recherchiert wird: Hersteller Rettungsgurt Probe (PR-9)" in text(s, "#pd-teil-recherche")
    # Steht schon im Katalog (E2): Satz am Knopf, Link zum Produkt, Fokus zurück auf den Knopf.
    tippe(s, "#pd-rs-los")
    assert da(s, "document.querySelector('#pd-rs-grund').textContent.includes('steht schon im Katalog')", 10)
    assert s.js(f"!!document.querySelector('#pd-teil-recherche a[href=\"/materialablage/katalog/produkt/{d['pr9']}\"]')")
    assert s.js("document.activeElement.id") == "pd-rs-los"

    # Ein Lauf, der hängt: Statuszeile mit Fokus, „Recherche abbrechen“ als einziger Knopf, der Satz zum Schließen; im
    # Reiter „Produkt“ der Hinweis mit dem Weg zurück.
    zum_reiter(s, "produkt", "true")
    setzen(s, "#pd-art", "RS-1")
    zum_reiter(s, "recherche", "document.querySelector('#pd-rs-los') && !document.querySelector('#pd-rs-grund').textContent")
    alt = einsetzen(haengend())
    try:
        uhr = s.js("window.__rsUhr.length")
        tippe(s, "#pd-rs-los")
        toast_mit(s, "Recherche gestartet")
        assert da(s, "document.querySelector('#pd-teil-recherche .mat-recherche-stand')", 10)
        lid = letzter_lauf(u)["id"]
        assert s.js("document.activeElement.classList.contains('mat-recherche-stand') && "
                    "document.activeElement.getAttribute('role') === 'status'")
        assert "Die Recherche läuft weiter, wenn du den Dialog schließt – du findest sie hier wieder." \
            in text(s, "#pd-teil-recherche")
        assert reiter_knoepfe_grau(s) == ["Recherche abbrechen"]
        assert s.js("document.querySelector('#pd-rs-abbrechen').getBoundingClientRect().height") < 44     # Maus: keine Tippfläche
        assert stil(s, "#pd-teil-recherche .mat-recherche-zeile", "marginBottom") == ["10px"]
        von = len(u.protokoll)
        assert nachfragen(u, f"/recherche/{lid}", von, 5) and s.js("window.__rsUhr.length") > uhr
        zum_reiter(s, "produkt", "true")
        assert "Deine Recherche zu „Hersteller Rettungsgurt Probe“ läuft." in text(s, "#pd-rs-hinweis")
        tippe(s, "#pd-rs-zum")
        assert da(s, "!document.querySelector('#pd-teil-recherche').hidden", 5)
        tippe(s, "#pd-rs-abbrechen")
        rueckfrage(s, "abbrechen? Ein Vorschlag entsteht dann nicht", "Recherche abbrechen", "Weiterlaufen lassen")
        tippe(s, "dialog[open] #c-ok")
        assert lauf_ende(u, lid) == "abgebrochen"
    finally:
        ki.CLIENT = alt
    assert da(s, "document.querySelector('#pd-rs-verwerfen') && document.querySelector('#pd-teil-recherche')"
                 ".textContent.includes('abgebrochen')", 15)
    assert text(s, "#pd-rs-los") == "Erneut recherchieren"
    telefon(u)
    # Verwerfen ohne Vorschlag (O3): nicht endgültig, „Aus dem Reiter nehmen“.
    tippe(s, "#pd-rs-verwerfen")
    rueckfrage(s, "Die abgebrochene Recherche aus dem Reiter nehmen? Sie zählt weiter zum Kontingent.",
               "Aus dem Reiter nehmen", "Abbrechen")
    tippe(s, "dialog[open] #c-ok")
    toast_mit(s, "Recherche aus dem Reiter genommen")
    assert da(s, "!document.querySelector('#pd-rs-verwerfen') && document.querySelector('#pd-rs-los')", 10)
    assert text(s, "#pd-rs-los") == "Recherchieren lassen"

    # Ein fertiger Lauf: Vorschlag mit einer Ausführung je Optionsfeld (vorgewählt die Artikelnummer aus „Produkt“).
    def fertig_starten(knopf="#pd-rs-los", satz="Recherche gestartet"):
        alt = einsetzen(Attrappe(antworter(server, gurte, {"geprueft": []}, nummern=RS_NUMMERN)))
        try:
            tippe(s, knopf)
            toast_mit(s, satz)
            toast_mit(s, "Rettungsgurt Probe“ fertig", 30)
        finally:
            ki.CLIENT = alt
        assert da(s, "document.querySelector('#pd-rs-uebernehmen')", 10)
        return letzter_lauf(u)["id"]
    lid = fertig_starten()
    assert s.js("document.querySelector('input[name=\"pd-rs-nr\"]:checked').value") == "1" \
        and not s.js("document.querySelector('input[name=\"pd-rs-nr\"]:disabled')")
    texte = reiter_knoepfe_grau(s)
    assert {"In die Felder übernehmen", "Erneut recherchieren", "Verwerfen"} <= set(texte) and "Abbrechen" not in texte, texte
    assert s.js("[document.querySelector('#pd-rs-neu').getAttribute('aria-controls'), "
                "document.querySelector('#pd-rs-neu').getAttribute('aria-expanded'), document.querySelector('#pd-rs-startteil').hidden]") \
        == ["pd-rs-startteil", "false", True]
    assert "Mehrere Ausführungen" not in text(s, "#pd-teil-recherche")
    tab = "#pd-teil-recherche .mat-vs-tabelle"
    breit = anzeige(s, tab)
    groesse(s, 600, 900)
    assert anzeige(s, tab) == ["block", "none"], anzeige(s, tab)          # Karten nach der Reiterbreite
    groesse(s, 1280, 900)
    assert anzeige(s, tab) == breit
    zum_reiter(s, "produkt", "true")
    assert "ist fertig." in text(s, "#pd-rs-hinweis") and text(s, "#pd-rs-zum") == "Zum Vorschlag"
    zum_reiter(s, "recherche", "document.querySelector('#pd-rs-uebernehmen')")

    # In die Felder übernehmen: Werte und Fundstellen im Reiter „Produkt“, der Hinweis weg (O5), die Dateien darunter.
    tippe(s, "#pd-rs-uebernehmen")
    toast_mit(s, "übernommen – bitte prüfen")
    assert da(s, "!document.querySelector('#pd-teil-produkt').hidden && document.querySelector('#pd-rs-hinweis').hidden", 5)
    werte = s.js("['pd-kat', 'pd-ld', 'pd-her', 'pd-art', 'pd-desc'].map((i) => document.getElementById(i).value)")
    assert werte == [str(gurte), "10", "Hersteller", "RS-1", "Gr. M/L"], werte          # gleicher Hersteller bleibt, wie getippt
    assert "Fundstelle:" in text(s, "#pd-mod-quelle") \
        and "pd-mod-quelle" in s.js("document.querySelector('#pd-mod').getAttribute('aria-describedby')")
    assert s.js("document.querySelectorAll('#pd-rs-dateien .pd-rs-datei').length") >= 2
    assert stil(s, "#pd-rs-dateien label.inline", "alignItems") == ["center"]
    assert s.js("document.querySelector('#pd-rs-bild').checked")
    # Ein eigenes Bild gewinnt (D5): das Häkchen „Bild aus der Recherche“ geht aus.
    bild = base64.b64encode(jpeg(40, 30).getvalue()).decode()
    s.js(f"""(() => {{ const b = Uint8Array.from(atob('{bild}'), (c) => c.charCodeAt(0)); const dt = new DataTransfer();
      dt.items.add(new File([b], 'eigen.jpg', {{ type: 'image/jpeg' }})); const f = document.querySelector('#pd-bild');
      f.files = dt.files; f.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()""")
    assert da(s, "!document.querySelector('#pd-rs-bild').checked", 5)
    # Neu recherchieren nach der Übernahme (AB2): Feldwerte bleiben, Fundstellen und Dateien gehen, der Toast sagt es.
    zum_reiter(s, "recherche", "document.querySelector('#pd-rs-neu')")
    tippe(s, "#pd-rs-neu")
    assert s.js("document.querySelector('#pd-rs-neu').getAttribute('aria-expanded')") == "true" \
        and not s.js("document.querySelector('#pd-rs-startteil').hidden") and s.js("document.activeElement.id") == "pd-rs-domains"
    assert "Die neue Recherche ersetzt den Vorschlag vom" in text(s, "#pd-rs-startteil")
    lid = fertig_starten("#pd-rs-los", "Die Dateien des alten Vorschlags werden nicht mehr angehängt.")
    assert s.js("document.querySelector('#pd-rs-dateien').innerHTML") == "" and wert(s, "#pd-ld") == "10" \
        and not s.js("document.querySelector('#pd-teil-produkt .mat-fundstelle')")
    tippe(s, "#pd-rs-uebernehmen")
    toast_mit(s, "übernommen – bitte prüfen")
    assert da(s, "document.querySelectorAll('#pd-rs-dateien .pd-rs-datei').length >= 2", 5)
    # Anlegen mit Teilfehler (O4): das Produkt steht, die fehlende Datei als Satz mit Fokus, die Hauptaktion heißt
    # „Fehlendes anhängen“; die Ausführung ist danach festgelegt (S2).
    zurueck = datei_beiseite(u, lid, "EU-Konformitätserklärung Probe")
    try:
        tippe(s, "#pd-ok")
        assert da(s, "document.querySelector('#pd-ok').textContent.trim() === 'Fehlendes anhängen'", 15), text(s, "#pd-ok")
        assert s.js("(() => { const e = document.activeElement; return e.classList.contains('mat-rs-fehler') "
                    "&& e.getAttribute('role') === 'alert' && e.getAttribute('tabindex') === '-1' && !e.querySelector('.error'); })()")
        assert "Das Produkt ist angelegt, aber nicht alles hängt dran:" in text(s, ".mat-rs-fehler") \
            and "EU-Konformitätserklärung Probe" in text(s, ".mat-rs-fehler")
        pid = u.sql("SELECT id FROM mat_product WHERE article_no = 'RS-1'")[0]["id"]
        zum_reiter(s, "recherche", "document.querySelector('#pd-rs-uebernehmen')")
        assert s.js("[...document.querySelectorAll('input[name=\"pd-rs-nr\"]')].map((r) => [r.value, r.checked, r.disabled])") \
            == [["1", True, False], ["2", False, True], ["3", False, True]]
        assert "Das Produkt ist aus Ausführung 1 angelegt – die Wahl bleibt." in text(s, "#pd-teil-recherche")
    finally:
        zurueck()
    zum_reiter(s, "produkt", "true")
    tippe(s, "#pd-ok")
    assert da(s, f"location.pathname === '/materialablage/katalog/produkt/{pid}'", 15), s.js("location.pathname")
    arten = {z["kind"] for z in u.sql("SELECT kind FROM mat_product_document WHERE product_id = ?", (pid,))}
    assert "konformitaetserklaerung" in arten and "gebrauchsanleitung" in arten, arten
    assert u.sql("SELECT image FROM mat_product WHERE id = ?", (pid,))[0]["image"]          # das eigene Bild

    # Abgelehntes Anhängen (AB5): Zwischen „In die Felder“ und „Anlegen“ ist der Vorschlag verworfen (zweiter Tab) – das
    # Produkt steht, der Satz sagt es, die Hauptaktion heißt „Speichern“.
    produkt_neu(s)
    for sel, w in (("#pd-her", "Hersteller"), ("#pd-mod", "Rettungsgurt Probe"), ("#pd-art", "RS-2")):
        setzen(s, sel, w)
    zum_reiter(s, "recherche", "document.querySelector('#pd-rs-uebernehmen')")
    assert s.js("document.querySelector('input[name=\"pd-rs-nr\"]:checked').value") == "2"
    tippe(s, "#pd-rs-uebernehmen")
    toast_mit(s, "übernommen – bitte prüfen")
    assert d["kat"].post(f"{API}/recherche/{lid}/verwerfen", headers=H).status_code == 200
    tippe(s, "#pd-ok")
    assert da(s, "document.querySelector('#pd-ok').textContent.trim() === 'Speichern'", 15), text(s, "#pd-ok")
    assert "die Dateien aus der Recherche hängen aber nicht dran" in text(s, "#pd-rs-dateien") \
        and s.js("document.activeElement.classList.contains('mat-rs-fehler')")
    assert u.sql("SELECT COUNT(*) AS n FROM mat_product WHERE article_no = 'RS-2'")[0]["n"] == 1
    alle_zu(s)
    # Steht jede Ausführung des Vorschlags schon im Katalog, gibt es nichts zu übernehmen – nur der Satz und der neue Start.
    produkt_neu(s)
    for sel, w in (("#pd-her", "Hersteller"), ("#pd-mod", "Rettungsgurt Probe"), ("#pd-art", "RS-3")):
        setzen(s, sel, w)
    zum_reiter(s, "recherche", "document.querySelector('#pd-rs-los') && !document.querySelector('#pd-rs-grund').textContent")
    alt = einsetzen(Attrappe(antworter(server, gurte, {"geprueft": []}, nummern={"PR-1": "RS-1", "PR-2": "RS-2"})))
    try:
        tippe(s, "#pd-rs-los")
        assert da(s, "document.querySelector('#pd-teil-recherche').textContent.includes('stehen schon im Katalog.')", 30), \
            text(s, "#pd-teil-recherche")[:300]
    finally:
        ki.CLIENT = alt
    assert not s.js("document.querySelector('#pd-rs-uebernehmen')") and s.js("!!document.querySelector('#pd-rs-los')") \
        and "ersetzt den Vorschlag" not in text(s, "#pd-teil-recherche")
    alle_zu(s)
    # Nur, wenn ein Produkt neu in den Katalog kommt: nicht beim Bearbeiten, nicht bei „Variante anlegen“.
    for akt in ("bearbeiten", "variante"):
        s.oeffnen(f"/materialablage/katalog/produkt/{d['pr9']}", warten=0.3)
        assert da(s, f"document.querySelector('[data-act={akt}]')", 15), akt
        s.js("document.querySelectorAll('dialog[open]').forEach((x) => x.close())")
        s.js(f"document.querySelector('[data-act={akt}]').click()")         # im Menü „Weitere Aktionen“
        assert da(s, "document.querySelector('dialog[open] #pd-ok')", 10), akt
        assert "recherche" not in s.js(REITER) and not s.js("document.querySelector('#pd-teil-recherche')"), akt
        if akt == "bearbeiten":
            assert s.js("Math.round(document.querySelector('dialog[open]').getBoundingClientRect().width)") == breite
        alle_zu(s)


# --- 4. Nacharbeit eines Imports, Übung -------------------------------------------------------------------------------------

def _nacharbeit_oeffnen(s, lager, erwartet):
    s.oeffnen(f"/materialablage/ordner/{lager}/import", warten=0.3)
    assert da(s, "document.querySelector('[data-act=\"na-anlegen\"]')", 15), "Knopf „Im Katalog anlegen“"
    s.js("document.querySelectorAll('dialog[open]').forEach((x) => x.close())")
    # Die Karten stehen nach Hersteller sortiert – der Knopf der Karte mit dem erwarteten Modell.
    i = s.js(f"[...document.querySelectorAll('.mat-na-karte')].find((k) => k.querySelector('.mat-na-angabe').textContent"
             f".includes({json.dumps(erwartet[1])})).querySelector('[data-act=\"na-anlegen\"]').dataset.i")
    tippe(s, f'[data-act="na-anlegen"][data-i="{i}"]')
    assert da(s, "document.querySelector('dialog[open] #pd-ok')", 10), "Produktdialog"
    # Vorbelegt aus der Angabe der Nacharbeit
    werte = s.js("['pd-her', 'pd-mod', 'pd-art'].map((i) => document.getElementById(i).value)")
    assert werte == erwartet, werte


def nacharbeit(u, d, s, server):
    """Herkunft: test_material_nacharbeit_recherche.py::test_nacharbeit_mit_recherche (Wunsch vom 26.11.2026) und
    test_material_recherche_reiter.py::test_oberflaeche_statisch (ohne Bestandteile in der Nacharbeit)."""
    from app import ki
    _nacharbeit_oeffnen(s, d["lager"], ["Hersteller", "Rettungsgurt Probe", "NA-1"])
    # Reiter „Produkt“ und „Recherche“, kein „Bestandteile“; Start im Reiter „Produkt“
    assert s.js(REITER) == ["produkt", "recherche"], s.js(REITER)
    assert s.js("!document.getElementById('pd-teil-bestandteile') && !document.getElementById('pd-teil-produkt').hidden")
    assert text(s, "dialog[open] h2") == "Produkt anlegen"
    # Die Ausführungen der Attrappe tragen eigene Nummern (PR-1 steht seit Abschnitt 2 im Katalog); NA-1 ist die der Zeile.
    alt = einsetzen(Attrappe(antworter(server, d["ids"]["gurte"], {"geprueft": []}, nummern={"PR-1": "NA-1", "PR-2": "NA-2", "PR-9": "NA-9"})))
    try:
        zum_reiter(s, "recherche", "document.getElementById('pd-rs-domains')")
        setzen(s, "#pd-rs-domains", "hersteller.test")
        tippe(s, "#pd-rs-los")
        # Der Reiter fragt nach; die Attrappe ist schnell fertig.
        assert da(s, "document.getElementById('pd-rs-uebernehmen')", 30), text(s, "#pd-teil-recherche")[:300]
    finally:
        ki.CLIENT = alt
    assert s.js("document.querySelector('input[name=\"pd-rs-nr\"]:checked')?.value") == "1"
    tippe(s, "#pd-rs-uebernehmen")
    # Zurück im Reiter „Produkt“: Kategorie aus dem Vorschlag, darunter die Dateien aus der Recherche
    assert da(s, "!document.getElementById('pd-teil-produkt').hidden && document.querySelectorAll('.pd-rs-datei').length > 0",
              10), "Dateien aus der Recherche"
    assert wert(s, "#pd-kat") == str(d["ids"]["gurte"])
    gewaehlt = s.js("document.querySelectorAll('.pd-rs-datei:checked').length")
    assert gewaehlt >= 1, gewaehlt
    tippe(s, "#pd-ok")
    # Nach dem Anlegen: Zuordnung in der Nacharbeit, danach gleich die Prüfung „Zugeordnet – übernehmen?“
    assert da(s, "document.querySelector('dialog[open] h2') && document.querySelector('dialog[open] h2').textContent"
                 ".startsWith('Zugeordnet')", 20), text(s, "dialog[open] h2")
    s.sammeln()
    assert not [f for f in s.fehler if "favicon" not in f], s.fehler
    # Der Vorschlag überschreibt Hersteller und Modell mit seinen Werten (die Attrappe schreibt „hersteller“ klein).
    produkt = u.sql("SELECT id, category_id FROM mat_product WHERE article_no = 'NA-1'")
    assert len(produkt) == 1 and produkt[0]["category_id"] == d["ids"]["gurte"], produkt
    pid = produkt[0]["id"]
    assert len(u.sql("SELECT kind FROM mat_product_document WHERE product_id = ?", (pid,))) == gewaehlt
    assert u.sql("SELECT product_id FROM mat_import_row WHERE id = ?", (d["zeilen"][0],))[0]["product_id"] == pid
    lauf = letzter_lauf(u)
    assert lauf["status"] == "uebernommen", lauf
    alle_zu(s)
    # Ohne Schlüssel: der Dialog ohne Reiter wie bisher.
    os.environ.pop("ANTHROPIC_API_KEY")
    try:
        _nacharbeit_oeffnen(s, d["lager"], ["Andere", "Seil Platzhalter", "SP-9"])
        assert s.js(REITER) == [] and not s.js("!!document.getElementById('pd-teil-recherche')")
        alle_zu(s)
    finally:
        os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL


def uebung(u, s):
    """Herkunft: test_material_recherche.py::test_statisch (die Übung nennt keine Recherche) und
    test_material_recherche_reiter.py::test_rechte (darf.recherche fehlt in der Übung). Mit Schlüssel und als
    Material-Verwaltung: Die Produktmeldungen der Übung bieten nichts an, der Produktdialog der Übung hat keinen Reiter
    „Recherche“ – und keine Anfrage erreicht den Server."""
    von = len(u.protokoll)
    s.oeffnen("/materialablage/katalog/meldungen?uebung=verwaltung", warten=0.5)
    assert da(s, "document.querySelector('main') && document.querySelector('main').textContent.includes('Produktmeldungen')", 15), text(s, "body")[:400]
    assert "Recherchieren lassen" not in text(s, "main") and not s.js("document.querySelector('[data-act=recherche]')")
    s.oeffnen("/materialablage/katalog?uebung=verwaltung", warten=0.5)
    assert da(s, "document.querySelector('[data-act=produkt-neu]')", 15), "Katalog der Übung"
    s.js("document.querySelectorAll('dialog[open]').forEach((x) => x.close())")
    s.js("document.querySelector('[data-act=produkt-neu]').click()")
    assert da(s, "document.querySelector('dialog[open] #pd-ok')", 10), "Produktdialog der Übung"
    assert "recherche" not in s.js(REITER), s.js(REITER)
    assert not [p for m, p, _ in u.protokoll[von:] if "recherche" in p], u.protokoll[von:]


# --- Lauf -------------------------------------------------------------------------------------------------------------------

def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    from app import ki
    alt_schluessel, alt_puls = os.environ.get("ANTHROPIC_API_KEY"), ki.PULS_SEK
    ki.PULS_SEK = 0.05
    tmp = tempfile.mkdtemp(prefix="recherche-browser-")
    server, _ = netz_server(tmp)
    alt_netz = netz_einsetzen(server)
    try:
        os.environ["ANTHROPIC_API_KEY"] = SCHLUESSEL
        os.environ.pop("MATERIAL_RECHERCHE_JE_MONAT", None)
        with Umgebung() as u:
            d = aufbauen(u)
            s = u.seite("matverwaltung", 1280, 900, angebot=False)
            s.b.rufen("Page.addScriptToEvaluateOnNewDocument", source=SCHNELL)
            # Fehler der Konsole sind rot – außer den Antworten, die ein Ablauf absichtlich hervorruft (Status und Weg).
            for name, ablauf, erwartet in (
                    ("Karte und Startdialog", lambda: karte_und_start(u, d, s, server), ()),
                    ("Vorschlag und Übernahme", lambda: vorschlag_und_uebernahme(u, d, s), ("409 \\(CONFLICT\\) .*/uebernehmen$",)),
                    ("Reiter „Recherche“", lambda: reiter(u, d, s, server),
                     ("409 \\(CONFLICT\\) .*/api/material/recherche$", "409 \\(CONFLICT\\) .*/recherche/\\d+/anhaengen$")),
                    ("Nacharbeit", lambda: nacharbeit(u, d, s, server), ()),
                    ("Übung", lambda: uebung(u, s), ())):
                los = time.time()
                s.sammeln()
                s.fehler = []
                ablauf()
                s.sammeln()
                fehler = [f for f in s.fehler if "favicon" not in f and not any(re.search(e, f) for e in erwartet)]
                assert not fehler, (name, fehler)
                print(f"{name}: bestanden ({time.time() - los:.1f} s)")
    finally:
        netz_zurueck(alt_netz)
        server.stop()
        shutil.rmtree(tmp, ignore_errors=True)
        ki.PULS_SEK = alt_puls
        if alt_schluessel is None:
            os.environ.pop("ANTHROPIC_API_KEY", None)
        else:
            os.environ["ANTHROPIC_API_KEY"] = alt_schluessel


if __name__ == "__main__":
    test_browser()
    print("Recherche im Browser bestanden.")
