"""Prüfdurchgänge im Browser:  python tests/test_mat_durchgang_browser.py  oder  pytest tests/test_mat_durchgang_browser.py

Die Abläufe und Messungen der Durchgangsseite, der Seite „Abgeschlossene Prüfdurchgänge“ und des Kastens auf „Prüfungen“
in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium – ohne Chromium „übersprungen“ mit
rc 0. Ein Server, je Ablauf eine eigene Gliederung (aufbauen). Je Baustein einmal gemessen, nicht je Seite (Grundsatz 3
des Plans „Tests der Materialablage nach Funktion umbauen“): Was früher als Quelltext von material.js, material.css und
common.js geprüft wurde (test_material_dg_archiv, test_material_setprotokolle, test_material_geraetetest4,
test_material_durchgang_aufnehmen), steht hier als Verhalten. Die Schnittstelle prüft test_mat_durchgang.py.

  1. Liste und Aufnehmen: Artikel aufnehmen, Filter „offen“ als Vorgabe, Suche, Ausnehmen/Einbeziehen mit Meldung,
     „Prüfen“/„Weiter prüfen“ mit Rückkehr in den Durchgang (Wunsch vom 29.11.2026), keine Rückkehr ohne Herkunft.
  2. Kasten und Menü auf „Prüfungen“, leere Zustände.
  3. Durchgang am Telefon und am Rechner (Plan Phase 5c F2/F3, Phase 5d F33, Phase 6 F5/F26), „Nächsten offenen
     Artikel prüfen“.
  4. Set-Protokolle an Durchgang und Ordner, Rückfragen beim Abbrechen und Abschließen (Schritt 27).
  5. Abgeschlossene Prüfdurchgänge: Jahre, Filter, „Weitere anzeigen“, Rückweg, am Finger (Wunsch vom 27.10.2026).
Alle Namen und Nummern sind Platzhalter."""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, ausnehmen, durchgang, formular_neu, freigeben, katalog_grund, neuer_artikel,  # noqa: E402
                      ordner, pruefung_festschreiben, starten, unterschrift_hinterlegen)

TELEFON = (390, 844)


# --- Hilfen -------------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


def toast(s, teil):
    return s.warte(f"[...document.querySelectorAll('#toast, [role=status], [role=alert]')].some((e) => "
                   f"e.textContent.includes({json.dumps(teil)}))", sek=8)


def ohne_fehler(s):
    s.sammeln()
    fehler = [f for f in s.fehler if "favicon" not in f]
    assert not fehler, fehler


def festschreiben(s):
    """Ergebnis „einsatzbereit“ wählen und festschreiben – am Telefon unter Last auf jeden Zustand gewartet: die Wahl ist
    angekommen, der Knopf frei; öffnet der Dialog nicht, ein zweiter Tipp (der erste kann in eine Speicherung fallen)."""
    # Herkunft: test_plan_p5c_material.py::festschreiben (robuster als test_material_durchgang_aufnehmen::_festschreiben).
    if s.js("!!document.querySelector('#pr-nutzung')"):
        assert s.waehlen("#pr-nutzung", "ohne") is None
    # Die Leiste klappt beim Hinunterrollen auf – ein Tipp in die Bewegung hält nur den Bildlauf an; dann noch einmal.
    gewaehlt = "document.querySelector('.mat-ergebnis [data-e=einsatzbereit]').getAttribute('aria-checked') === 'true'"
    for _ in range(3):
        s.js("document.querySelector('.mat-abschluss-ende').scrollIntoView({ block: 'end' }); true")
        s.ruhe(1.0)
        assert s.klick('.mat-ergebnis [data-e="einsatzbereit"]') is None
        if s.warte(f"!!({gewaehlt})", sek=5):
            break
    assert da(s, f"({gewaehlt}) && !document.querySelector('#pr-ok').hasAttribute('aria-disabled')", 15), ("Ergebnis nicht gewählt", s.js(
        "[document.querySelector('#pr-ok').outerHTML.slice(0, 200), (document.querySelector('#pr-hinweis') || {}).textContent, scrollY]"))
    for _ in range(2):
        s.js("document.querySelector('#pr-ok').scrollIntoView({ block: 'center' }); true")
        s.ruhe(0.3)
        assert s.klick("#pr-ok") is None
        if s.warte("!!document.querySelector('dialog[open] #fs-ok')", sek=15):
            break
    else:
        raise AssertionError("Festschreib-Dialog fehlt")
    assert s.klick("dialog[open] #fs-ok") is None


def _gliederung(u, name, rechte):
    """Eine Gliederung mit Freigaben {rolle: [recht, …]} für die Konten der Umgebung."""
    r = u.adm.post(f"{API}/ordner", json={"name": name, "kind": "gliederung"})
    assert r.status_code == 201, r.get_json()
    gid = r.json["ordner"]["id"]
    for rolle, liste in rechte.items():
        for recht in liste:
            freigeben(u.adm, gid, u.ids[rolle], recht)
    return gid


def aufbauen(u):
    """Katalog mit Standardformular für Gurte; Prüfer liest und prüft überall, der Materialwart verwaltet.
    A „Platzhalter Aufnehmen“: ein Gurt im Durchgang, zwei später dazugekommen; dazu ein Leser.
    B „Übung Gliederung“: zehn Gurte in einem Durchgang – einer erledigt, einer ausgenommen, einer in Prüfung beim
      Prüfer, die übrigen offen; „Platzhalter Zwei“: ein abschließbarer Durchgang.
    C „Platzhalter Telefon“: drei Gurte mit kurzen Seriennummern, ein Durchgang, einer davon in Prüfung.
    S „Platzhalter Sets“: ein abgeschlossener Durchgang über „Fahrzeug S“ mit dem Set „Rucksack S“ (Set-Protokoll) und
      ein offener über „Lager S“ mit dem Set „Kiste S“ (ein Artikel geprüft, einer offen).
    R „Platzhalter Archiv“: 52 beendete Durchgänge im laufenden Jahr (einer echt abgebrochen, einer mit Markup im Titel),
      einer im Vorjahr. L „Platzhalter leer“: nur für den Leser „leser“ – dort läuft nichts."""
    ids = katalog_grund(u.adm)
    formular_neu(u.adm, {"kategorie_id": ids["gurte"]}, "Platzhalter-Formular",
                 [{"text": "Platzhalter Band", "art": "yesno", "soll": "nein"}])
    unterschrift_hinterlegen(u.app, u.ids["pruefer"])
    from einfuehrung_browser import PASSWORT, mail
    r = u.adm.post("/api/admin/users", json={"email": mail("leser"), "password": PASSWORT, "name": "Übungskonto leser",
                                             "rechte": {"material": 1}})
    assert r.status_code == 201, r.get_json()
    u.ids["leser"] = r.json["user"]["id"]
    p = u._anmelden(mail("pruefer"), PASSWORT)
    alle = {"pruefer": ["lesen", "pruefen"], "materialwart": ["verwalten"]}

    def gurt(fid, nr):
        return neuer_artikel(u.adm, ids["gurt"], fid, serial_no=nr, manufactured_on="2025-01")["id"]
    x = {"ids": ids}
    # A
    x["ga"] = ga = _gliederung(u, "Platzhalter Aufnehmen", dict(alle, mitglied=["lesen"]))
    x["a_erster"] = gurt(ga, "PH-1")
    x["rid_a"] = durchgang(u.adm, ga, "Platzhalter-Durchgang")
    x["a_zwei"], x["a_drei"] = gurt(ga, "PH-2"), gurt(ga, "PH-3")
    # B (wie test_plan_p5c_material.aufbauen)
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    for recht in alle["pruefer"]:
        freigeben(u.adm, gid, u.ids["pruefer"], recht)
    b = [gurt(gid, f"PLATZHALTER-{n}") for n in range(10)]
    x["rid_b"] = rid = durchgang(u.adm, gid, "Platzhalter-Durchgang")
    pruefung_festschreiben(p, b[0], rid)
    ausnehmen(u.adm, rid, b[1], "Platzhalter")
    assert starten(p, b[2], durchgang_id=rid).status_code == 201
    heute = datetime.date.today()
    u.sql("UPDATE mat_item SET last_inspected_on = ?, next_due_on = ? WHERE id = ?",
          ((heute - datetime.timedelta(days=400)).isoformat(), (heute - datetime.timedelta(days=30)).isoformat(), b[3]))
    u.sql("UPDATE mat_item SET lock_state = 'gesperrt', lock_reason = 'Platzhalter' WHERE id = ?", (b[4],))
    zwei = _gliederung(u, "Platzhalter Zwei", alle)
    z = gurt(zwei, "PLATZHALTER-Z")
    x["rid_fertig"] = durchgang(u.adm, zwei, "Platzhalter-Fertig")
    ausnehmen(u.adm, x["rid_fertig"], z, "Platzhalter")
    # C (wie test_plan_p5d_seiten.aufbauen): Kurze Nummern (14 Zeichen) – lange dürfen umbrechen (Audit 07.12.2026, A15).
    gc = _gliederung(u, "Platzhalter Telefon", alle)
    lager = ordner(u.adm, gc, "Platzhalter Lager")
    c = [gurt(lager, f"PLATZH-NR-{n:04d}") for n in range(3)]
    x["rid_c"] = durchgang(u.adm, gc, "Platzhalter-Durchgang")
    assert starten(p, c[0]).status_code == 201
    # S
    gs = _gliederung(u, "Platzhalter Sets", alle)
    fz = ordner(u.adm, gs, "Fahrzeug S", "fahrzeug")
    x["set_s"] = rucksack = ordner(u.adm, fz, "Rucksack S", "set")
    s1 = [gurt(rucksack, f"PH-S-{n}") for n in range(2)]
    x["rid_s_zu"] = rid = durchgang(u.adm, fz, "Platzhalter Sets zu")
    for iid in s1:
        pruefung_festschreiben(p, iid, rid)
    r = u.adm.post(f"{API}/durchgaenge/{rid}/abschliessen", json={})
    assert r.status_code == 200 and len(r.json["durchgang"]["set_protokolle"]) == 1, r.get_json()
    x["fz_s"] = fz
    # Danach ein Durchgang über das Set selbst (alles ausgenommen): Die Ordnerseite des Sets nennt dann beide Arten.
    rid = durchgang(u.adm, rucksack, "Platzhalter Rucksack")
    for iid in s1:
        ausnehmen(u.adm, rid, iid, "Platzhalter")
    assert u.adm.post(f"{API}/durchgaenge/{rid}/abschliessen", json={}).status_code == 200
    lager_s = ordner(u.adm, gs, "Lager S")
    kiste = ordner(u.adm, lager_s, "Kiste S", "set")
    s2 = [gurt(kiste, f"PH-K-{n}") for n in range(2)]
    x["rid_s_offen"] = rid = durchgang(u.adm, lager_s, "Platzhalter Sets offen")
    pruefung_festschreiben(p, s2[0], rid)
    x["s_offen_rest"] = s2[1]
    # R: beendete Durchgänge direkt in der Tabelle (ohne Zeilen und Protokoll – die Liste zeigt sie trotzdem), einer
    # echt abgebrochen (mit Sammelprotokoll).
    x["gr"] = gr = _gliederung(u, "Platzhalter Archiv", alle)
    jahr = heute.year
    for n in range(50):
        u.sql("INSERT INTO mat_round (folder_id, title, opened_by_name, opened_on, closed_on, closed_by_name) "
              "VALUES (?, ?, 'Platzhalter', ?, ?, 'Platzhalter')", (gr, f"Platzhalter Archiv {n:02d}", f"{jahr}-01-02", f"{jahr}-01-03"))
    u.sql("INSERT INTO mat_round (folder_id, title, opened_by_name, opened_on, closed_on, closed_by_name) "
          "VALUES (?, '<i>Platzhalter Markup</i>', 'Platzhalter', ?, ?, 'Platzhalter')", (gr, f"{jahr}-01-02", f"{jahr}-01-04"))
    u.sql("INSERT INTO mat_round (folder_id, title, opened_by_name, opened_on, closed_on, closed_by_name) "
          "VALUES (?, 'Platzhalter Vorjahr', 'Platzhalter', ?, ?, 'Platzhalter')", (gr, f"{jahr - 1}-03-02", f"{jahr - 1}-03-03"))
    x["vorjahr"] = u.sql("SELECT id FROM mat_round WHERE title = 'Platzhalter Vorjahr'")[0]["id"]
    r_art = gurt(gr, "PH-R-1")
    x["rid_abbruch"] = rid = durchgang(u.adm, gr, "Platzhalter abgebrochen")
    pruefung_festschreiben(p, r_art, rid)
    assert u.adm.post(f"{API}/durchgaenge/{rid}/abbrechen", json={}).status_code == 200
    x["jahr"] = jahr
    # L
    x["gl"] = _gliederung(u, "Platzhalter leer", {"leser": ["lesen"]})
    return x


# --- 1. Liste und Aufnehmen ---------------------------------------------------------------------------------------------

LISTE = r"""(() => { const f = [...document.querySelectorAll('.mat-dg-filter button')];
  return { filter: f.map((b) => [b.dataset.f, b.getAttribute('aria-pressed'), b.classList.contains('sel')]),
           zeilen: [...document.querySelectorAll('#dg-liste tbody tr')].map((z) => z.querySelector('.mat-inv').textContent.trim()),
           treffer: document.getElementById('dg-treffer').textContent.replace(/\s+/g, ' ').trim(),
           leer: (document.querySelector('#dg-liste .leerzustand') || {}).textContent || '',
           beschrieben: document.getElementById('dg-suche').getAttribute('aria-describedby'),
           live: document.getElementById('dg-treffer').getAttribute('aria-live'),
           qr: Boolean(document.getElementById('dg-qr')),
           scan: 'BarcodeDetector' in window && matchMedia('(pointer: coarse)').matches }; })()"""


def suchen(s, text):
    s.js(f"(() => {{ const f = document.getElementById('dg-suche'); f.value = {json.dumps(text)}; "
         "f.dispatchEvent(new Event('input', { bubbles: true })); return true; })()")


def liste_und_aufnehmen(u, x):
    """Aufnehmen über den Dialog; Filter „offen“ als Vorgabe (aria-pressed); Suche über Nummern ohne Bindestrich mit
    Trefferzeile; QR-Knopf nur mit BarcodeDetector am Finger; Ausnehmen und Einbeziehen melden sich (role="status");
    „Prüfen“ und „Weiter prüfen“ tragen ?durchgang= bis in die Prüfung, nach dem Festschreiben zurück mit Meldung; aus der
    Artikelansicht und mit einem fremden Durchgang in der Adresse bleibt die Prüfung stehen."""
    # Herkunft: test_material_durchgang_aufnehmen.py::_ablauf (Wunsch vom 29.11.2026); ersetzt (Grundsatz 3):
    # test_material_durchgang_aufnehmen.py::test_statisch, test_material_geraetetest4.py::test_w3_durchgang_suche_und_vorgabe
    # (W3) und ::test_ft4_ausnehmen_einbeziehen_melden_sich (FT4).
    rid, zwei, drei = x["rid_a"], x["a_zwei"], x["a_drei"]
    nr = {r["id"]: r["inventory_no"] for r in u.sql("SELECT id, inventory_no FROM mat_item")}
    # Ohne Übungsangebot: Es erscheint verzögert, und sein „Nicht jetzt“ überschrieb einmal die Meldung „2 Artikel …
    # aufgenommen“ im selben Meldungsfeld (Wackler vom 08.12.2026).
    s = u.seite("pruefer", 1280, 900, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgang/{rid}", warten=1.0)
        assert da(s, "document.querySelector('.mat-dg-aufnehmen')", 15), "Hinweis „Artikel aufnehmen“ fehlt"
        assert s.js("document.querySelector('.mat-dg-aufnehmen span').textContent").startswith("2 Artikel liegen im Ordner")
        # Dialog: beide Artikel, ohne Wahl gesperrt; „alle auswählen“ → „2 aufnehmen“.
        assert s.klick('[data-act="aufnehmen"]') is None
        assert da(s, "document.querySelectorAll('dialog[open] .da-wahl').length === 2")
        assert s.js("document.getElementById('da-ok').getAttribute('aria-disabled')") == "true"
        assert s.js("[...document.querySelectorAll('dialog[open] .da-wahl')].map((h) => +h.value).sort((a, b) => a - b)") == sorted([zwei, drei])
        assert s.klick("#da-alle") is None
        assert s.js("document.getElementById('da-ok').textContent") == "2 aufnehmen"
        assert s.js("document.getElementById('da-ok').hasAttribute('aria-disabled')") is False
        assert s.klick("#da-ok") is None
        assert toast(s, "2 Artikel in den Prüfdurchgang aufgenommen"), "Toast fehlt"
        assert da(s, "!document.querySelector('dialog[open]') && !document.querySelector('.mat-dg-aufnehmen')")
        assert len(u.sql("SELECT item_id FROM mat_round_item WHERE round_id = ?", (rid,))) == 3
        # W3: Vorgabe „offen“; Suchfeld mit Trefferzeile; Nummern ohne Bindestriche; kein QR-Knopf ohne Finger.
        assert da(s, "document.querySelectorAll('#dg-liste tbody tr').length === 3")
        m = s.js(LISTE)
        assert [f[0] for f in m["filter"] if f[1] == "true" and f[2]] == ["offen"], m["filter"]
        assert all(f[1] == "false" for f in m["filter"] if f[0] != "offen"), m["filter"]
        assert m["beschrieben"] == "dg-treffer" and m["live"] == "polite" and m["treffer"] == "", m
        assert m["qr"] is m["scan"] is False, m
        suchen(s, "PH2")
        assert da(s, "document.querySelectorAll('#dg-liste tbody tr').length === 1")
        m = s.js(LISTE)
        assert m["zeilen"] == [nr[zwei]] and m["treffer"] == "1 Treffer für „PH2“ unter „Offen“", m
        suchen(s, "Gurt PH 3")                   # jedes Wort, Hersteller/Modell und Nummer gemischt
        assert da(s, "document.querySelectorAll('#dg-liste tbody tr').length === 1")
        assert s.js(LISTE)["zeilen"] == [nr[drei]]
        suchen(s, "Platzhalter-gibt-es-nicht")
        assert da(s, "document.querySelector('#dg-liste .leerzustand')")
        assert s.js(LISTE)["leer"] == "Kein Artikel in diesem Prüfdurchgang passt zu „Platzhalter-gibt-es-nicht“."
        suchen(s, "")
        assert da(s, "document.querySelectorAll('#dg-liste tbody tr').length === 3")
        assert s.klick('.mat-dg-filter [data-f=""]') is None
        assert da(s, "document.querySelector('.mat-dg-filter [data-f=\"\"]').getAttribute('aria-pressed') === 'true'")
        assert s.js("document.querySelector('.mat-dg-filter [data-f=\"offen\"]').getAttribute('aria-pressed')") == "false"
        # FT4: Ausnehmen (Dialog mit Pflichtgrund) und Einbeziehen melden sich mit einem Toast (role="status").
        assert s.klick(f'#dg-liste [data-act="ausnehmen"][data-id="{drei}"]') is None
        assert da(s, "document.querySelector('dialog[open] #dn-grund')"), "Dialog „ausnehmen“"
        assert s.tippen("#dn-grund", "Platzhalter verliehen") is None
        assert s.klick("dialog[open] #dn-ok") is None
        assert toast(s, f"{nr[drei]} ausgenommen"), "Toast „ausgenommen“ fehlt"
        assert s.js("document.getElementById('toast').getAttribute('role')") == "status"
        assert da(s, f"document.querySelector('#dg-liste [data-act=\"einbeziehen\"][data-id=\"{drei}\"]')"), "Einbeziehen fehlt"
        assert s.klick(f'#dg-liste [data-act="einbeziehen"][data-id="{drei}"]') is None
        assert toast(s, f"{nr[drei]} wieder einbezogen"), "Toast „wieder einbezogen“ fehlt"
        # „Prüfen“ aus der Liste → Prüfung beginnen (Zurück führt in den Durchgang) → zurück zur Liste: „Weiter prüfen“
        # mit Herkunft → Festschreiben → zurück in die Übersicht mit Meldung.
        pruefen = f'a[href="/materialablage/artikel/{zwei}/pruefung/neu?durchgang={rid}"]'
        assert da(s, f"document.querySelector({json.dumps(pruefen)})", 10), "„Prüfen“ fehlt"
        assert s.js(f"document.querySelector({json.dumps(pruefen)}).textContent") == "Prüfen"
        assert s.klick(pruefen) is None
        assert da(s, "document.querySelector('[data-act=\"beginnen\"]')", 15)
        assert s.js("document.querySelector('.mat-knoepfe a.btn.secondary').getAttribute('href')") == f"/materialablage/durchgang/{rid}"
        assert s.klick('[data-act="beginnen"]') is None
        assert s.warte(f"location.pathname.startsWith('/materialablage/pruefung/') && location.search === '?durchgang={rid}'"
                       " && !!document.querySelector('#pr-ok')", sek=15), s.js("location.href")
        pid = int(s.js("location.pathname.split('/').pop()"))
        s.oeffnen(f"/materialablage/durchgang/{rid}", warten=0.5)
        # Unter der Vorgabe „offen“ steht die begonnene Prüfung nicht – „in Prüfung“ zeigt sie.
        assert da(s, "document.querySelector('.mat-dg-filter [data-f=\"in_pruefung\"]')", 15)
        assert s.klick('.mat-dg-filter [data-f="in_pruefung"]') is None
        weiter = f'a[href="/materialablage/pruefung/{pid}?durchgang={rid}"]'
        assert da(s, f"document.querySelector({json.dumps(weiter)})", 15), "„Weiter prüfen“ fehlt"
        assert s.js(f"document.querySelector({json.dumps(weiter)}).textContent") == "Weiter prüfen"
        assert s.klick(weiter) is None
        assert s.warte(f"location.pathname === '/materialablage/pruefung/{pid}' && location.search === '?durchgang={rid}'"
                       " && !!document.querySelector('#pr-ok')", sek=15), s.js("location.href")
        festschreiben(s)
        assert s.warte(f"location.pathname === '/materialablage/durchgang/{rid}' && !!document.querySelector('#dg-liste')",
                       sek=20), s.js("location.href")
        protokoll = u.sql("SELECT protocol_id, round_id, completed_at FROM mat_inspection WHERE id = ?", (pid,))[0]
        assert protokoll["round_id"] == rid and protokoll["completed_at"], protokoll
        assert toast(s, f"{nr[zwei]}: Festgeschrieben – Protokoll {protokoll['protocol_id']}"), "Meldung fehlt"
        # Der Hinweis kommt nur einmal.
        assert s.js("sessionStorage.getItem('stroemis-mat-nach-durchgang')") is None
        # Aus der Artikelansicht begonnen (ohne Herkunft): Nach dem Festschreiben bleibt die Prüfung stehen.
        s.oeffnen(f"/materialablage/artikel/{drei}/pruefung/neu", warten=1.0)
        assert da(s, "document.querySelector('[data-act=\"beginnen\"]')", 15)
        assert s.klick('[data-act="beginnen"]') is None
        assert s.warte("location.pathname.startsWith('/materialablage/pruefung/') && !location.search && !!document.querySelector('#pr-ok')", sek=15)
        festschreiben(s)
        assert da(s, "!document.querySelector('#pr-ok') && document.querySelector('.mat-protokoll')", 20), "nicht festgeschrieben"
        assert s.js("location.pathname").startswith("/materialablage/pruefung/")
        # Zurück nur in genau den Durchgang, in dem die Prüfung zählt: ein anderer in der Adresse – die Prüfung bleibt stehen.
        from einfuehrung_browser import PASSWORT, mail
        p = u._anmelden(mail("pruefer"), PASSWORT)
        pid = starten(p, x["a_erster"]).json["pruefung"]["id"]
        assert u.sql("SELECT round_id FROM mat_inspection WHERE id = ?", (pid,))[0]["round_id"] == rid
        s.oeffnen(f"/materialablage/pruefung/{pid}?durchgang={x['rid_c']}", warten=1.0)
        assert da(s, "document.querySelector('#pr-ok')", 15)
        festschreiben(s)
        assert da(s, "!document.querySelector('#pr-ok') && document.querySelector('.mat-protokoll')", 20), "nicht festgeschrieben"
        assert s.js("location.pathname") == f"/materialablage/pruefung/{pid}", s.js("location.href")
        ohne_fehler(s)
    finally:
        s.schliessen()
    # Wer nur liest, bekommt weder den Hinweis zum Aufnehmen noch Knöpfe – auch wenn es etwas aufzunehmen gibt.
    neuer_artikel(u.adm, x["ids"]["gurt"], x["ga"], serial_no="PH-4", manufactured_on="2025-01")
    s = u.seite("mitglied", 1280, 900, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgang/{rid}", warten=0.5)
        assert da(s, "document.querySelector('#dg-liste tbody tr')", 15)
        k = s.js("[!!document.querySelector('.mat-dg-aufnehmen'), document.querySelectorAll('#dg-liste .tabelle-aktionen :is(a, button)').length,"
                 " !!document.querySelector('[data-act=\"schliessen\"], [data-act=\"abbrechen\"]')]")
        assert k == [False, 0, False], k
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- 2. Kasten und Menü auf „Prüfungen“, leere Zustände -----------------------------------------------------------------

PRUEFUNGEN = r"""(() => { const kasten = document.getElementById('pr-runden');
  const m = [...document.querySelectorAll('#mat-inhalt details.mat-menue')].find((d) => d.querySelector('summary').textContent.trim() === 'Prüfdurchgänge');
  const zeile = (rid) => { const a = kasten.querySelector(`a[href="/materialablage/durchgang/${rid}"]`); const li = a && a.closest('li');
    return li ? { text: li.textContent.replace(/\s+/g, ' ').trim(), titel: li.querySelector('.mat-fortschritt').getAttribute('title') } : null; };
  return { h2: kasten.querySelector('h2') ? kasten.querySelector('h2').firstChild.textContent.trim() : null,
           leer: (kasten.querySelector('.leerzustand') || {}).textContent || '', anlegen: Boolean(kasten.querySelector('[data-act="runde"]')),
           menue: m ? m.querySelector('summary').textContent.trim() : null,
           eintraege: m ? [...m.querySelectorAll('[role=menuitem]')].map((e) => [e.querySelector('strong').textContent, e.getAttribute('href'), e.dataset.act || null]) : [],
           einzeln: [...document.querySelectorAll('#mat-inhalt a.btn.secondary')].filter((a) => a.textContent === 'Abgeschlossene Prüfdurchgänge').map((a) => a.getAttribute('href')),
           rot: [...document.querySelectorAll('#mat-inhalt .btn')].filter((b) => b.className === 'btn').length,
           kAnlegen: document.querySelectorAll('#mat-inhalt .page-head .k-anlegen').length,
           b: zeile(%(b)s), fertig: zeile(%(fertig)s) }; })()"""


def pruefungen_seite(u, x):
    """„Prüfungen“: der Kasten „Laufende Prüfdurchgänge“ mit „n von m fertig“ (Tooltip mit der Rechnung, Gerätetest M3),
    das Menü „Prüfdurchgänge“ mit „Prüfdurchgang anlegen“ und „Abgeschlossene Prüfdurchgänge“ – kein roter Knopf, kein
    Anlegen-Knopf im Kopf. Wer nichts anlegen darf, hat einen Knopf statt des Menüs; läuft nichts, steht der Leertext da;
    ohne beendete Durchgänge der Leertext der Archivseite."""
    # Ersetzt (Grundsatz 3): test_material_dg_archiv.py::test_oberflaeche_statisch (Menü, Kasten, Leertexte) und
    # test_material_geraetetest4.py::test_m3_eine_zaehlweise.
    ausdruck = PRUEFUNGEN % {"b": x["rid_b"], "fertig": x["rid_fertig"]}
    s = u.seite("pruefer", 1280, 900, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        assert da(s, "document.querySelector('#pr-runden .mat-runden')", 15), "Kasten fehlt"
        m = s.js(ausdruck)
        assert m["h2"] == "Laufende Prüfdurchgänge" and not m["leer"], m
        assert m["menue"] == "Prüfdurchgänge" and m["eintraege"] == [
            ["Prüfdurchgang anlegen", "#", "runde"], ["Abgeschlossene Prüfdurchgänge", "/materialablage/durchgaenge", None]], m
        assert m["rot"] == 0 and m["kAnlegen"] == 0, m
        # B: 1 erledigt + 1 ausgenommen von 10, einer in Prüfung; der fertige: 0 erledigt + 1 ausgenommen.
        assert "2 von 10 fertig · 1 in Prüfung" in m["b"]["text"], m["b"]
        assert m["b"]["titel"] == "1 erledigt + 1 ausgenommen = 2 von 10 fertig", m["b"]
        assert m["fertig"]["titel"] == "0 erledigt + 1 ausgenommen = 1 von 1 fertig" and "1 von 1 fertig" in m["fertig"]["text"], m
        # Die Übersicht zeigt laufende Durchgänge im selben Kasten (ohne Leertext).
        s.oeffnen("/materialablage", warten=0.5)
        assert da(s, f"document.querySelector('#mat-runden a[href=\"/materialablage/durchgang/{x['rid_b']}\"]')", 15), "Kasten auf der Übersicht"
        assert s.js("document.querySelector('#mat-runden').textContent").count("von 10 fertig") == 1
        ohne_fehler(s)
    finally:
        s.schliessen()
    s = u.seite("leser", 1280, 900, angebot=False)
    try:
        s.oeffnen("/materialablage/pruefungen", warten=0.5)
        assert da(s, "document.querySelector('#pr-runden .leerzustand')", 15), "Leertext fehlt"
        m = s.js(ausdruck)
        assert m["leer"] == "Gerade läuft kein Prüfdurchgang." and not m["anlegen"], m
        assert m["menue"] is None and m["einzeln"] == ["/materialablage/durchgaenge"], m
        s.oeffnen("/materialablage/durchgaenge", warten=0.5)
        assert da(s, "document.querySelector('#dg-jahre .leerzustand')", 15)
        assert s.js("document.querySelector('#dg-jahre .leerzustand').textContent") == "Noch keine abgeschlossenen Prüfdurchgänge."
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- 3. Durchgang am Telefon und am Rechner -----------------------------------------------------------------------------

DG_LAGE = r"""(() => {
  const sicht = (e) => e && e.getClientRects().length > 0;
  const karte = document.querySelector('#dg-liste tbody tr');
  const liste = document.getElementById('dg-liste');
  // Text vor der Liste ohne die Filter und ohne das „i“ (das zählt nichts).
  const vorher = [...document.querySelectorAll('#mat-inhalt > *')].filter((e) => e.compareDocumentPosition(liste) & Node.DOCUMENT_POSITION_FOLLOWING)
    .filter((e) => !e.matches('.mat-dg-filter')).map((e) => { const k = e.cloneNode(true); k.querySelectorAll('.info-text').forEach((x) => x.remove()); return k.textContent; }).join(' ');
  const kopf = document.querySelector('#mat-inhalt .page-head');
  return { karte: karte ? Math.round(karte.getBoundingClientRect().top + scrollY) : null,
           kacheln: document.querySelectorAll('#mat-inhalt .mat-kachel').length,
           balken: [...document.querySelectorAll('#mat-inhalt .mat-dg-fortschritt')].filter(sicht).map((e) => e.textContent.replace(/\s+/g, ' ').trim()),
           chips: [...document.querySelectorAll('.mat-dg-filter button')].map((b) => b.textContent.trim()),
           vorher: vorher.replace(/\s+/g, ' '),
           hilfe: [...document.querySelectorAll('#mat-inhalt p.help')].filter(sicht).map((e) => e.textContent).join(' | '),
           kopfKnoepfe: kopf ? [...kopf.querySelectorAll('.btn')].map((b) => b.textContent.trim()) : [],
           ende: [...document.querySelectorAll('.mat-dg-ende .btn')].map((b) => b.textContent.trim()),
           grund: (document.getElementById('dg-abschluss') || {}).textContent || '',
           endeNachListe: Boolean(document.querySelector('.mat-dg-ende') && (liste.compareDocumentPosition(document.querySelector('.mat-dg-ende')) & Node.DOCUMENT_POSITION_FOLLOWING)),
           seitlich: document.documentElement.scrollWidth - document.documentElement.clientWidth };
})()"""


def durchgang_ansicht(u, x, breite, hoehe, touch):
    """Eine Zählung (Filter mit Zahl, Balken „n von m fertig“, keine Kacheln, kein Satz oben), erste Karte am Telefon im
    ersten Bild, Erklärung im „i“ an der Überschrift, Knöpfe am Ende mit dem Grund über dem ausgegrauten (bzw. im Kopf,
    wenn abschließbar); „Durchgang abbrechen“ öffnet die Rückfrage."""
    # Herkunft: test_plan_p5c_material.py::durchgang_ansicht (Plan Phase 5c, F2/F3).
    s = u.seite("pruefer", breite, hoehe, touch, angebot=False)
    wo = ("pruefer", breite)
    try:
        s.oeffnen(f"/materialablage/durchgang/{x['rid_b']}", warten=0.5)
        assert da(s, "document.querySelector('#dg-liste tbody tr')", 15), wo
        m = s.js(DG_LAGE)
        z = u.adm.get(f"{API}/durchgaenge/{x['rid_b']}").json["durchgang"]["zaehlung"]
        assert m["kacheln"] == 0, (wo, m)
        fertig = z["erledigt"] + z["ausgenommen"]
        assert m["balken"] == [f"{fertig} von {z['gesamt']} fertig"], (wo, m["balken"])
        # Filter wie Reiter (UI/UX-Audit TX-09): Wort groß, die Zahl ohne Klammer als Marke.
        assert m["chips"] == [f"Alle {z['gesamt']}", f"Offen {z['offen']}", f"In Prüfung {z['in_pruefung']}",
                              f"Erledigt {z['erledigt']}", f"Ausgenommen {z['ausgenommen']}"], (wo, m["chips"])
        # Genau eine Zählung: vor der Liste (ohne Filter) keine Zahl zu offen, in Prüfung, erledigt, ausgenommen.
        assert not re.search(r"\d+ (offen|in Prüfung|erledigt|ausgenommen)", m["vorher"]), (wo, m["vorher"])
        assert "erledigt +" not in m["vorher"] and "Jeder öffnet" not in m["hilfe"], (wo, m)
        # Knöpfe am Ende der Seite, nach der Liste; im Kopf keine; der Grund über dem ausgegrauten Knopf.
        assert m["kopfKnoepfe"] == [] and m["ende"] == ["Durchgang abbrechen", "Durchgang abschließen"] and m["endeNachListe"], (wo, m)
        assert m["grund"] == f"Noch {z['offen']} offen und {z['in_pruefung']} in Prüfung.", (wo, m["grund"])
        assert s.js("document.querySelector('.mat-dg-ende [data-act=\"schliessen\"]').getAttribute('aria-disabled')") == "true"
        assert m["seitlich"] <= 0, (wo, "waagerecht")
        if breite <= 400:
            assert m["karte"] is not None and m["karte"] <= hoehe, (wo, "erste Karte nicht im ersten Bild", m["karte"])
        # Erklärung im „i“ an der Überschrift: Tipp bzw. Klick öffnet sie.
        assert s.klick("#mat-inhalt h1 .info-knopf") is None
        assert da(s, "[...document.querySelectorAll('#mat-inhalt h1 .info-text')].some((t) => !t.hidden && t.textContent.includes('reserviert ihn damit'))"), wo
        if touch:
            g = s.js("(() => { const r = document.querySelector('#mat-inhalt h1 .info-knopf').getBoundingClientRect(); return [r.width, r.height]; })()")
            assert g[0] >= 44 and g[1] >= 44, (wo, g)
        s.taste()
        # „Durchgang abbrechen“ am Ende erreichbar: Tipp auf die Mitte trifft ihn, die Rückfrage öffnet, Esc schließt.
        s.js("document.querySelector('.mat-dg-ende').scrollIntoView({ block: 'center' }); true")
        s.b.warten(0.3)
        assert s.klick('.mat-dg-ende [data-act="abbrechen"]') is None
        assert da(s, "document.querySelector('dialog[open]')"), wo
        s.taste()
        assert da(s, "!document.querySelector('dialog[open]')"), wo
        # Abschließbar: die Knöpfe stehen im Kopf, nicht am Ende.
        s.oeffnen(f"/materialablage/durchgang/{x['rid_fertig']}", warten=0.5)
        assert da(s, "document.querySelector('#dg-liste tbody tr, #dg-liste .leerzustand')", 15), wo
        f = s.js(DG_LAGE)
        assert f["kopfKnoepfe"] == ["Durchgang abbrechen", "Durchgang abschließen"] and f["ende"] == [], (wo, f)
        assert s.js("document.querySelector('.page-head [data-act=\"schliessen\"]').hasAttribute('aria-disabled')") is False
        ohne_fehler(s)
    finally:
        s.schliessen()


def pruefen_bis_zurueck(s, rid, iid):
    """„Prüfen“ in der Liste → „Prüfung beginnen“ → festschreiben → zurück im Durchgang. Liefert den Hinweis."""
    # Herkunft: test_plan_p5c_material.py::pruefen_bis_zurueck.
    link = f'a[href="/materialablage/artikel/{iid}/pruefung/neu?durchgang={rid}"]'
    assert da(s, f"document.querySelector({json.dumps(link)})", 15), ("„Prüfen“ fehlt", iid)
    s.js(f"document.querySelector({json.dumps(link)}).scrollIntoView({{ block: 'center' }}); true")
    s.b.warten(0.3)
    assert s.klick(link) is None
    assert da(s, "document.querySelector('[data-act=\"beginnen\"]')", 15)
    assert s.klick('[data-act="beginnen"]') is None
    assert s.warte(f"location.pathname.startsWith('/materialablage/pruefung/') && location.search === '?durchgang={rid}'"
                   " && !!document.querySelector('#pr-ok')", sek=15), s.js("location.href")
    festschreiben(s)
    assert s.warte(f"location.pathname === '/materialablage/durchgang/{rid}' && !!document.querySelector('#dg-liste tbody tr')", sek=20), s.js("location.href")
    assert da(s, "document.getElementById('dg-weiter')", 10), "kein Angebot „Nächsten offenen Artikel prüfen“"
    return s.js("""(() => { const w = document.getElementById('dg-weiter'), a = w.querySelector('a.btn');
      return { text: w.textContent.replace(/\\s+/g, ' ').trim(), href: a.getAttribute('href'), rolle: w.getAttribute('role'), knopf: a.textContent.trim(),
               oben: Math.round(w.getBoundingClientRect().top + scrollY), h: a.getBoundingClientRect().height }; })()""")


def naechster(u, x):
    """Am Telefon: den zweiten offenen Artikel der Liste prüfen – angeboten wird der dritte; den letzten offenen prüfen –
    angeboten wird wieder der erste (in Prüfung beim Prüfer zählt nicht)."""
    # Herkunft: test_plan_p5c_material.py::naechster (Plan Phase 5c, F2).
    rid = x["rid_b"]
    offen = [a["id"] for a in u.adm.get(f"{API}/durchgaenge/{rid}").json["durchgang"]["artikel"] if a["zustand"] == "offen"]
    assert len(offen) >= 4, offen
    nr = {r["id"]: r["inventory_no"] for r in u.sql("SELECT id, inventory_no FROM mat_item")}
    s = u.seite("pruefer", *TELEFON, True, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgang/{rid}", warten=0.5)
        assert da(s, "document.querySelector('#dg-liste tbody tr')", 15)
        w = pruefen_bis_zurueck(s, rid, offen[1])
        assert w["href"] == f"/materialablage/artikel/{offen[2]}/pruefung/neu?durchgang={rid}", (w, offen)
        assert w["knopf"] == "Nächsten offenen Artikel prüfen" and w["rolle"] == "status" and w["h"] >= 44, w
        protokoll = u.sql("SELECT protocol_id FROM mat_inspection WHERE item_id = ? AND completed_at IS NOT NULL", (offen[1],))[0]["protocol_id"]
        assert w["text"].startswith(f"{nr[offen[1]]}: Festgeschrieben – Protokoll {protokoll}. Als Nächstes offen: {nr[offen[2]]}"), w
        # Neu laden: kein Angebot mehr (die Meldung gilt einmal).
        s.oeffnen(f"/materialablage/durchgang/{rid}", warten=0.5)
        assert da(s, "document.querySelector('#dg-liste tbody tr')", 15)
        assert not s.js("!!document.getElementById('dg-weiter')")
        # Der letzte offene: angeboten wird wieder der erste.
        w = pruefen_bis_zurueck(s, rid, offen[-1])
        assert w["href"] == f"/materialablage/artikel/{offen[0]}/pruefung/neu?durchgang={rid}", (w, offen)
        # Das Angebot führt zum Artikel.
        assert s.klick("#dg-weiter a.btn") is None
        assert s.warte(f"location.pathname === '/materialablage/artikel/{offen[0]}/pruefung/neu' && location.search === '?durchgang={rid}'", 15), s.js("location.href")
        assert da(s, "document.querySelector('[data-act=\"beginnen\"]')", 15)
        ohne_fehler(s)
    finally:
        s.schliessen()


ANGABEN = r"""(() => { const q = (sel) => document.querySelector(sel);
  const r = (e) => { if (!e || !e.getClientRects().length) return null; const b = e.getBoundingClientRect();
    return { o: Math.round(b.top), u: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right), h: Math.round(b.height) }; };
  const a = q('details.mat-dg-angaben'), f = q('.c-tabs.mat-dg-filter'), an = f.querySelector('button.sel');
  return { angaben: r(a), offen: a.open, kopf: r(a.querySelector('summary')), kopfText: a.querySelector('summary').innerText.replace(/\s+/g, ' ').trim(),
           ordner: a.open ? r(a.querySelector('p a')) : null, balken: a.open ? r(a.querySelector('.mat-fortschritt')) : null,   // zugeklappt liefert Chromium trotzdem Rechtecke
           filter: r(f), rollt: f.scrollWidth > f.clientWidth + 1, links: f.classList.contains('rollt-links'), rechts: f.classList.contains('rollt-rechts'),
           knoepfe: [...f.querySelectorAll('button')].map(r), gewaehlt: an ? [an.dataset.f, r(an)] : null,
           suche: r(q('.mat-dg-suche')), karte: r(q('#dg-liste tbody tr')), hoehe: innerHeight }; })()"""


def durchgang_telefon(u, x):
    """F5: 360 × 780 und 390 × 844 Touch – die Angaben zugeklappt in einer Zeile (44 px), die Filter in einer Zeile, die
    rollt; die erste Karte beginnt höchstens bei y = 590 px. Aufklappen zeigt Ordner und Balken und bleibt nach einer
    Aktion offen; der letzte Filter rollt ins Bild."""
    # Herkunft: test_plan_p6_pruefung.py::durchgang_telefon (Phase 6, F5).
    for breite, hoehe in ((360, 780), (390, 844)):
        s = u.seite("pruefer", breite, hoehe, True, angebot=False)
        try:
            s.oeffnen(f"/materialablage/durchgang/{x['rid_c']}", warten=0.5)
            s.ruhe(1.0)
            assert da(s, "document.querySelector('#dg-liste tbody tr')"), "Liste"
            d = s.js(ANGABEN)
            assert not d["offen"] and d["ordner"] is None and d["balken"] is None, d
            assert 44 <= d["kopf"]["h"] <= 48 and d["kopfText"].endswith("Durchgang 0 von 3 fertig"), d
            assert d["kopfText"].startswith("Angaben zum") == (breite > 360), d
            assert d["rollt"] and d["rechts"] and not d["links"] and 44 <= d["filter"]["h"] <= 56, d
            assert len({k["o"] for k in d["knoepfe"]}) == 1 and all(k["h"] >= 44 for k in d["knoepfe"]), d
            assert d["gewaehlt"][0] == "offen" and d["gewaehlt"][1]["l"] >= d["filter"]["l"] and d["gewaehlt"][1]["r"] <= d["filter"]["r"], d
            assert d["karte"]["o"] <= 590 and d["karte"]["o"] < d["hoehe"] - 150, d
            assert not waagerecht(s), breite
            # Der letzte Filter liegt außerhalb des Bilds – die Zeile dorthin gerollt (wie mit dem Finger), ein Tipp wählt ihn.
            assert d["knoepfe"][-1]["l"] > d["filter"]["r"], d
            s.js("(() => { const f = document.querySelector('.c-tabs.mat-dg-filter'); f.scrollLeft = f.scrollWidth; return true; })()")
            assert da(s, "document.querySelector('.c-tabs.mat-dg-filter').classList.contains('rollt-links')"), "links ausgeblendet"
            assert s.klick('.c-tabs.mat-dg-filter [data-f="ausgenommen"]') is None
            assert da(s, "document.querySelector('.c-tabs.mat-dg-filter [data-f=\"ausgenommen\"].sel')"), "ausgenommen gewählt"
            d = s.js(ANGABEN)
            assert d["links"] and not d["rechts"], d
            assert d["gewaehlt"][1]["l"] >= d["filter"]["l"] and d["gewaehlt"][1]["r"] <= d["filter"]["r"] + 1, d
            # Aufklappen: Ordner und Balken; nach „alle“ und einer Suche steht die Klappe weiter offen.
            assert s.klick("details.mat-dg-angaben > summary") is None
            assert da(s, "document.querySelector('details.mat-dg-angaben').open"), "Angaben offen"
            d = s.js(ANGABEN)
            assert d["ordner"] and d["balken"] and d["suche"]["o"] >= d["angaben"]["u"], d
            s.js("(() => { document.querySelector('.c-tabs.mat-dg-filter').scrollLeft = 0; return true; })()")
            assert da(s, "!document.querySelector('.c-tabs.mat-dg-filter').classList.contains('rollt-links')"), "wieder am Anfang"
            assert s.klick('.c-tabs.mat-dg-filter [data-f=""]') is None
            assert da(s, "document.querySelectorAll('#dg-liste tbody tr').length === 3"), "alle"
            assert s.js("document.querySelector('details.mat-dg-angaben').open")
            assert not waagerecht(s), breite
            ohne_fehler(s)
        finally:
            s.schliessen()


def durchgang_karten(u, x):
    """F33 (Telefon, Filter „offen“): kein „Stand“, „Prüfen“ breit vorn, „Ausnehmen“ als Textknopf daneben (44 px am
    Finger); unter „alle“ steht der Stand wieder da. F5 am Rechner: Ordner und Fortschritt stehen offen da (ohne die
    Zeile „Angaben …“), die Filter rollen nicht."""
    # Herkunft: test_plan_p5d_seiten.py::durchgang (Phase 5d, F33) und test_plan_p6_pruefung.py::durchgang_rechner.
    s = u.seite("pruefer", *TELEFON, True, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgang/{x['rid_c']}", warten=0.5)
        s.ruhe(1.0)
        assert da(s, "document.querySelector('.mat-runde .mat-dg-ausnehmen')"), "Liste"
        k = s.js("""(() => { const z = document.querySelector('.mat-runde tbody tr:has(.mat-dg-ausnehmen)');
          const r = (e) => { const q = e.getBoundingClientRect(); return { l: q.left, r: q.right, w: q.width, h: q.height, o: q.top }; };
          return { stand: Boolean(z.querySelector('td[data-l="Stand"]')), pruefen: r(z.querySelector('.mat-dg-pruefen')),
                   aus: r(z.querySelector('.mat-dg-ausnehmen')), ausKlasse: z.querySelector('.mat-dg-ausnehmen').className,
                   optionen: [...document.querySelector('#mat-sortwahl').options].map((o) => o.text) }; })()""")
        assert not k["stand"] and k["ausKlasse"] == "lnk mat-dg-ausnehmen", k
        assert k["pruefen"]["l"] < k["aus"]["l"] and k["pruefen"]["w"] > 2 * k["aus"]["w"] and k["aus"]["h"] >= 44 and k["pruefen"]["h"] >= 44, k
        assert k["optionen"][0] == "Stand und Ablage" and "Stand" not in k["optionen"], k
        assert s.klick('[data-act="filter"][data-f=""]') is None
        assert da(s, "document.querySelector('.mat-runde td[data-l=\"Stand\"]')"), "Stand unter „alle“"
        assert not waagerecht(s)
        ohne_fehler(s)
    finally:
        s.schliessen()
    s = u.seite("pruefer", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgang/{x['rid_c']}", warten=0.5)
        assert da(s, "document.querySelector('#dg-liste tbody tr')"), "Liste"
        d = s.js(ANGABEN)
        assert d["offen"] and d["kopf"] is None and d["ordner"] and d["balken"], d
        assert not d["rollt"] and not d["links"] and not d["rechts"], d
        assert d["ordner"]["o"] < d["suche"]["o"] < d["filter"]["o"] < d["karte"]["o"], d
        ohne_fehler(s)
    finally:
        s.schliessen()


def durchgang_ausnehmen(u, x):
    """F26: Der Materialwart (verwaltet, prüft nicht) sieht „Ausnehmen“ als grauen Knopf – am Rechner und in der Karte
    (44 px am Finger); kein roter Textknopf in der Liste. Der Knopf öffnet weiter den Dialog mit dem Pflichtgrund."""
    # Herkunft: test_plan_p6_pruefung.py::durchgang_ausnehmen (Phase 6, F26).
    for breite, hoehe, touch in ((1280, 900, False), TELEFON + (True,)):
        s = u.seite("materialwart", breite, hoehe, touch, angebot=False)
        try:
            s.oeffnen(f"/materialablage/durchgang/{x['rid_c']}", warten=0.5)
            s.ruhe(1.0)
            assert da(s, "document.querySelector('#dg-liste [data-act=\"ausnehmen\"]')"), breite
            k = s.js("""(() => { const b = [...document.querySelectorAll('#dg-liste [data-act="ausnehmen"]')];
              const st = getComputedStyle(b[0]), r = b[0].getBoundingClientRect();
              return { n: b.length, klassen: [...new Set(b.map((e) => e.className))], farbe: st.color, rand: st.borderTopWidth, h: Math.round(r.height),
                       pruefen: document.querySelectorAll('#dg-liste .mat-dg-pruefen').length, lnk: document.querySelectorAll('#dg-liste .lnk').length }; })()""")
            assert k["n"] >= 2 and k["klassen"] == ["btn secondary small"] and k["pruefen"] == 0 and k["lnk"] == 0, (breite, k)
            assert k["farbe"] == "rgb(87, 87, 86)" and k["rand"] != "0px", (breite, k)
            if touch:
                assert k["h"] >= 44, (breite, k)
            assert s.klick('#dg-liste [data-act="ausnehmen"]') is None
            assert da(s, "document.querySelector('dialog[open] #dn-grund')"), "Dialog „ausnehmen“"
            assert not waagerecht(s), breite
            ohne_fehler(s)
        finally:
            s.schliessen()


QR_FALSCH = r"""(() => { window.__qrWert = ''; window.BarcodeDetector = class { async detect() { return window.__qrWert ? [{ rawValue: window.__qrWert }] : []; } }; })();"""

QR_FOTO = r"""(() => { (async () => { const c = document.createElement('canvas'); c.width = c.height = 8;
  const b = await new Promise((r) => c.toBlob(r, 'image/png')); const dt = new DataTransfer();
  dt.items.add(new File([b], 'qr.png', { type: 'image/png' })); const i = document.getElementById('dg-qr'); i.files = dt.files;
  i.dispatchEvent(new Event('change', { bubbles: true })); })(); return true; })()"""


def qr_scan(u, x):
    """W3 „QR-Code scannen“ am Finger (BarcodeDetector hier nachgebildet, er liefert den eingestellten Wert): ein Etikett
    eines Artikels im Durchgang sucht nach seiner Inventarnummer; ein anderer Code wird zum Suchbegriff; kein Code – der
    Satz zum neuen Foto; ein Artikel außerhalb – „Artikel öffnen“; einer im Ordner, aber nicht im Durchgang – „In den
    Durchgang aufnehmen“, das ihn aufnimmt. Das Foto kommt als Datei (capture), ein Kamerabild braucht die Seite nicht."""
    # Ersetzt (Grundsatz 3): test_material_geraetetest4.py::test_w3_durchgang_suche_und_vorgabe (QR-Teil).
    rid = x["rid_c"]
    artikel = [a for a in u.adm.get(f"{API}/durchgaenge/{rid}").json["durchgang"]["artikel"]]
    zeile = u.sql("SELECT id, inventory_no, qr_token, folder_id FROM mat_item WHERE id = ?", (artikel[1]["id"],))[0]
    fremd = u.sql("SELECT qr_token FROM mat_item WHERE id = ?", (x["a_erster"],))[0]["qr_token"]
    neu = neuer_artikel(u.adm, x["ids"]["gurt"], zeile["folder_id"], serial_no="PLATZH-NR-0009", manufactured_on="2025-01")
    neu_token = u.sql("SELECT qr_token FROM mat_item WHERE id = ?", (neu["id"],))[0]["qr_token"]
    assert zeile["qr_token"] and fremd and neu_token
    s = u.seite("pruefer", *TELEFON, True, angebot=False)
    try:
        s.b.rufen("Page.addScriptToEvaluateOnNewDocument", source=QR_FALSCH)
        s.oeffnen(f"/materialablage/durchgang/{rid}", warten=0.5)
        assert da(s, "document.querySelector('#dg-liste tbody tr')", 15), "Liste"
        k = s.js("(() => { const l = document.querySelector('label.mat-dg-scan'), i = document.getElementById('dg-qr');"
                 " return l && [l.className, l.textContent.trim(), i.getAttribute('capture'), i.accept, Math.round(l.getBoundingClientRect().height)]; })()")
        assert k and k[:4] == ["btn secondary mat-dg-scan", "QR-Code scannen", "environment", "image/*"] and k[4] >= 44, k

        def scannen(wert):
            s.js(f"window.__qrWert = {json.dumps(wert)}; document.getElementById('dg-treffer').textContent = ''; true")
            assert s.js(QR_FOTO)
        scannen(f"{u.basis}/m/{zeile['qr_token']}")
        assert da(s, f"document.getElementById('dg-suche').value === {json.dumps(zeile['inventory_no'])}"
                     " && document.querySelectorAll('#dg-liste tbody tr').length === 1", 10), s.js("document.getElementById('dg-suche').value")
        scannen("PLATZH-NR-0002")
        assert da(s, "document.getElementById('dg-suche').value === 'PLATZH-NR-0002'", 10)
        scannen("")
        assert s.warte("document.getElementById('dg-treffer').textContent.startsWith('Auf dem Foto ist kein Code zu erkennen')", sek=10)
        scannen(f"{u.basis}/m/{fremd}")
        assert s.warte(f"!!document.querySelector('#dg-treffer a[href=\"/materialablage/artikel/{x['a_erster']}\"]')", sek=10), \
            s.js("document.getElementById('dg-treffer').textContent")
        assert s.js("document.getElementById('dg-treffer').textContent").startswith("Dieser Artikel steht nicht in diesem Prüfdurchgang.")
        scannen(f"{u.basis}/m/{neu_token}")
        knopf = f'#dg-treffer [data-act="aufnehmen-eins"][data-id="{neu["id"]}"]'
        assert s.warte(f"!!document.querySelector({json.dumps(knopf)})", sek=10), s.js("document.getElementById('dg-treffer').textContent")
        assert s.js("document.getElementById('dg-treffer').textContent").startswith(f"{neu['inventory_no']} liegt im Ordner, steht aber nicht")
        assert s.klick(knopf) is None
        assert toast(s, "1 Artikel in den Prüfdurchgang aufgenommen"), "Toast fehlt"
        assert u.sql("SELECT 1 FROM mat_round_item WHERE round_id = ? AND item_id = ?", (rid, neu["id"]))
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- 4. Set-Protokolle und Rückfragen -----------------------------------------------------------------------------------

SETS = r"""(() => { const zip = document.querySelector('.page-head a[href$="/protokolle.zip"]');
  const h2 = [...document.querySelectorAll('#mat-inhalt h2')].map((h) => h.firstChild.textContent.trim());
  const pdf = [...document.querySelectorAll('.mat-setprotokolle a.mat-pdf')];
  const summe = document.querySelector('.mat-summe-text');
  const krume = document.querySelector('.mat-pfad a[href="/materialablage/durchgaenge"]');
  return { zip: zip ? [zip.className, zip.textContent, getComputedStyle(zip).backgroundColor] : null, h2,
           pdf: pdf.map((a) => [a.getAttribute('aria-label'), a.textContent]),
           summe: summe ? getComputedStyle(summe).borderBottomStyle : null, krume: krume ? krume.textContent : null }; })()"""


def set_protokolle(u, x):
    """Ein beendeter Durchgang mit Set-Protokoll: „Alle Protokolle (ZIP)“ als grauer Knopf, Liste „Set-Protokolle“ mit
    eigenem Namen je PDF-Link, Prüfsumme mit gestrichelter Linie, Brotkrume zu „Abgeschlossene Prüfdurchgänge“. Ordnerseite
    des Sets mit Set- und Sammelprotokoll: „Set- und Sammelprotokolle“. Ein offener mit Sets: „hier bis zu n“ im „i“, die
    Rückfrage beim Abbrechen mit „Zurück“ und dem Satz zu den Set-Protokollen; beim Abschließen nennen Rückfrage und
    Meldung die Zahl der Set-Protokolle."""
    # Ersetzt (Grundsatz 3): test_material_setprotokolle.py::test_oberflaeche_statisch (Schritt 27, Nachbesserung
    # 25.10.2026) und aus test_material_dg_archiv.py::test_oberflaeche_statisch die Brotkrume.
    from einfuehrung_browser import PASSWORT, mail
    s = u.seite("pruefer", 1280, 900, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgang/{x['rid_s_zu']}", warten=0.5)
        assert da(s, "document.querySelector('.mat-setprotokolle')", 15), "Set-Protokolle fehlen"
        m = s.js(SETS)
        t = u.sql("SELECT protocol_id FROM mat_round_setprotokoll WHERE round_id = ?", (x["rid_s_zu"],))[0]["protocol_id"]
        assert m["zip"] and m["zip"][0] == "btn secondary" and m["zip"][1] == "Alle Protokolle (ZIP)", m
        weiss = s.js("getComputedStyle(document.querySelector('.page-head .btn.secondary')).backgroundColor")
        rot = s.js("(() => { const b = document.createElement('button'); b.className = 'btn'; document.body.appendChild(b);"
                   " const f = getComputedStyle(b).backgroundColor; b.remove(); return f; })()")
        assert m["zip"][2] == weiss and m["zip"][2] != rot, (m, rot)
        assert "Set-Protokolle" in m["h2"] and m["pdf"] == [[f"Set-Protokoll {t} (PDF)", "Protokoll (PDF)"]], m
        assert m["summe"] == "dashed" and m["krume"] == "Abgeschlossene Prüfdurchgänge", m
        # Ordnerseite des Sets: die Überschrift nennt beide Arten; das Fahrzeug (kein Set) hat keine Liste.
        s.oeffnen(f"/materialablage/ordner/{x['set_s']}", warten=0.5)
        assert da(s, "document.querySelector('.mat-setprotokolle')", 15), "Liste am Set"
        m = s.js(SETS)
        assert "Set- und Sammelprotokolle" in m["h2"] and sorted(p[0].split(" ")[0] for p in m["pdf"]) == ["Sammelprotokoll", "Set-Protokoll"], m
        s.oeffnen(f"/materialablage/ordner/{x['fz_s']}", warten=0.5)
        assert da(s, "document.querySelector('#mat-inhalt h1')", 15)
        assert not s.js("!!document.querySelector('.mat-setprotokolle')")
        # Offen mit Sets: „hier bis zu 1“ im „i“; Abbrechen fragt mit „Zurück“ und sagt, dass keine Set-Protokolle entstehen.
        rid = x["rid_s_offen"]
        s.oeffnen(f"/materialablage/durchgang/{rid}", warten=0.5)
        assert da(s, "document.querySelector('.mat-dg-ende [data-act=\"abbrechen\"]')", 15)
        info = s.js("document.querySelector('#mat-inhalt h1 .info-text').textContent")
        assert "hier bis zu 1; Sets mit Geprüftem bisher: 1" in info, info
        s.js("document.querySelector('.mat-dg-ende').scrollIntoView({ block: 'center' }); true")
        assert s.klick('.mat-dg-ende [data-act="abbrechen"]') is None
        assert da(s, "document.querySelector('dialog[open] #c-no')")
        frage = s.js("[document.querySelector('dialog[open]').textContent.replace(/\\s+/g, ' '), document.querySelector('dialog[open] #c-no').textContent,"
                     " document.querySelector('dialog[open] #c-ok').textContent]")
        assert "Set-Protokolle entstehen dabei keine – nur beim Abschließen." in frage[0] and frage[1:] == ["Zurück", "Durchgang abbrechen"], frage
        assert s.klick("dialog[open] #c-no") is None
        assert da(s, "!document.querySelector('dialog[open]')")
        assert u.sql("SELECT closed_on FROM mat_round WHERE id = ?", (rid,))[0]["closed_on"] is None
        # Abschließen: Rückfrage und Meldung nennen das Set-Protokoll.
        ausnehmen(u._anmelden(mail("pruefer"), PASSWORT), rid, x["s_offen_rest"])
        s.oeffnen(f"/materialablage/durchgang/{rid}", warten=0.5)
        assert da(s, "document.querySelector('.page-head [data-act=\"schliessen\"]')", 15)
        assert s.klick('.page-head [data-act="schliessen"]') is None
        assert da(s, "document.querySelector('dialog[open] #c-ok')")
        assert "1 Set-Protokoll werden festgeschrieben." in s.js("document.querySelector('dialog[open]').textContent.replace(/\\s+/g, ' ')")
        assert s.klick("dialog[open] #c-ok") is None
        assert toast(s, "Prüfdurchgang abgeschlossen – Sammelprotokoll S-"), "Meldung fehlt"
        assert toast(s, "und 1 Set-Protokoll"), "Set-Protokoll in der Meldung fehlt"
        ohne_fehler(s)
    finally:
        s.schliessen()


# --- 5. Abgeschlossene Prüfdurchgänge -----------------------------------------------------------------------------------

ARCHIV = r"""(() => { const jahre = [...document.querySelectorAll('details.mat-dg-klapp')];
  return { h1: document.querySelector('#mat-inhalt h1').firstChild.textContent.trim(), titel: document.title,
           ordner: [document.getElementById('dg-ordner').options[0].text, document.getElementById('dg-ordner').value],
           jahre: jahre.map((d) => [d.dataset.jahr, d.open, d.querySelector('summary h2').textContent.replace(/\s+/g, ' ').trim(),
                                   d.querySelectorAll('tbody tr').length]),
           mehr: [...document.querySelectorAll('[data-act="dg-mehr"]')].map((b) => b.textContent),
           leer: (document.querySelector('#dg-jahre .leerzustand') || {}).textContent || '' }; })()"""


def archiv(u, x):
    """„Abgeschlossene Prüfdurchgänge“ mit Ordner aus der Adresse: Überschrift und Seitentitel, Jahre als Klappen mit
    Anzahl (das neueste offen), 50 je Abruf und „Weitere anzeigen (n)“ (Fokus auf die erste neue Zeile), „abgebrochen“
    und PDF-Link, Titel als Text (esc); ein älteres Jahr lädt beim Aufklappen; Filter in der Adresse und die drei
    Leertexte; zurück aus einem Durchgang dieselben Jahre und Zeilen; am Finger 44 px hohe Jahresköpfe."""
    # Ersetzt (Grundsatz 3): test_material_dg_archiv.py::test_oberflaeche_statisch (Wunsch vom 27.10.2026).
    J, gr = x["jahr"], x["gr"]
    s = u.seite("pruefer", 1280, 900, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgaenge?ordner={gr}", warten=0.5)
        assert da(s, "document.querySelector('details.mat-dg-klapp tbody tr')", 15), "Liste fehlt"
        m = s.js(ARCHIV)
        assert m["h1"] == "Abgeschlossene Prüfdurchgänge" and m["titel"].startswith("Abgeschlossene Prüfdurchgänge"), m
        assert m["ordner"] == ["Alle Ordner", str(gr)], m
        assert m["jahre"] == [[str(J), True, f"{J} · 52 Prüfdurchgänge", 50], [str(J - 1), False, f"{J - 1} · 1 Prüfdurchgang", 0]], m
        assert m["mehr"] == ["Weitere anzeigen (2)"], m
        zeilen = s.js("""[...document.querySelectorAll('details[data-jahr] tbody tr')].map((z) => ({ text: z.querySelector('td').textContent.trim(),
          kursiv: z.querySelectorAll('i').length, abgebrochen: Boolean(z.querySelector('.badge.grey')), pdf: (z.querySelector('a.mat-pdf') || {}).ariaLabel || null }))""")
        assert zeilen[0]["text"] == "Platzhalter abgebrochen abgebrochen" and zeilen[0]["abgebrochen"], zeilen[0]
        assert zeilen[0]["pdf"] and zeilen[0]["pdf"].startswith("Sammelprotokoll S-") and zeilen[0]["pdf"].endswith(" (PDF)"), zeilen[0]
        assert zeilen[1]["text"] == "<i>Platzhalter Markup</i>" and zeilen[1]["kursiv"] == 0, zeilen[1]
        assert s.klick('[data-act="dg-mehr"]') is None
        assert da(s, f"document.querySelectorAll('details[data-jahr=\"{J}\"] tbody tr').length === 52", 15)
        assert s.js("document.activeElement === document.querySelectorAll('details[data-jahr] tbody tr')[50].querySelector('a')")
        assert not s.js("document.querySelector('[data-act=\"dg-mehr\"]')")
        # Das Vorjahr lädt beim Aufklappen.
        assert s.klick(f'details[data-jahr="{J - 1}"] > summary') is None
        assert da(s, f"document.querySelectorAll('details[data-jahr=\"{J - 1}\"] tbody tr').length === 1", 15)
        # Zurück aus einem Durchgang: beide Jahre offen, alle Zeilen wieder da; der beendete Durchgang führt mit der
        # Brotkrume hierher.
        s.js(f"document.querySelector('details[data-jahr=\"{J - 1}\"] tbody a').click(); true")
        assert s.warte(f"location.pathname === '/materialablage/durchgang/{x['vorjahr']}' && !!document.querySelector('.mat-pfad')", sek=15)
        assert s.js("document.querySelector('.mat-pfad a[href=\"/materialablage/durchgaenge\"]').textContent") == "Abgeschlossene Prüfdurchgänge"
        s.js("history.back(); true")
        assert da(s, f"location.pathname === '/materialablage/durchgaenge' && document.querySelectorAll('details[data-jahr=\"{J - 1}\"] tbody tr').length === 1", 15)
        m = s.js(ARCHIV)
        assert [j[1] for j in m["jahre"]] == [True, True] and m["jahre"][0][3] == 52, m
        # Filter: Titel (in die Adresse), Ordner und Titel, nur Ordner, nur Titel – je ihr Leertext.
        assert s.tippen("#dg-q", "nichtda") is None
        # Nach „zurück“ (Seite aus dem Verlaufsspeicher) geht das Tippen per CDP gelegentlich verloren – dann bliebe das
        # Feld leer, die Seite sähe keine Änderung und lüde nichts (auf GitHub rot am 09.12.2026). Fehlt der Text, setzt
        # ihn der Test selbst; das Ereignis „input“ löst er ohnehin aus.
        if not da(s, "document.getElementById('dg-q').value === 'nichtda'", 2):
            s.js("document.getElementById('dg-q').value = 'nichtda'; true")
        s.js("document.getElementById('dg-q').dispatchEvent(new Event('input', { bubbles: true })); true")
        assert da(s, "document.querySelector('#dg-jahre .leerzustand')", 15)
        assert s.js("location.search").endswith("q=nichtda"), s.js("location.search")
        assert s.js(ARCHIV)["leer"] == "In diesem Ordner keine abgeschlossenen Prüfdurchgänge mit diesen Wörtern im Titel."
        assert s.waehlen("#dg-ordner", "") is None
        assert da(s, "document.querySelector('#dg-jahre .leerzustand') && document.querySelector('#dg-jahre .leerzustand').textContent === "
                     "'Keine abgeschlossenen Prüfdurchgänge mit diesen Wörtern im Titel.'", 15), s.js(ARCHIV)
        s.js("(() => { const f = document.getElementById('dg-q'); f.value = ''; f.dispatchEvent(new Event('input', { bubbles: true })); return true; })()")
        assert s.waehlen("#dg-ordner", str(x["ga"])) is None
        assert da(s, "document.querySelector('#dg-jahre .leerzustand') && document.querySelector('#dg-jahre .leerzustand').textContent === "
                     "'In diesem Ordner (mit Unterordnern) keine abgeschlossenen Prüfdurchgänge.'", 15), s.js(ARCHIV)
        ohne_fehler(s)
    finally:
        s.schliessen()
    s = u.seite("pruefer", *TELEFON, True, angebot=False)
    try:
        s.oeffnen(f"/materialablage/durchgaenge?ordner={gr}", warten=0.5)
        assert da(s, "document.querySelector('details.mat-dg-klapp tbody tr')", 15)
        h = s.js("[...document.querySelectorAll('.mat-dg-klapp > summary')].map((e) => e.getBoundingClientRect().height)")
        assert h and all(x_ >= 44 for x_ in h), h
        assert not waagerecht(s)
        ohne_fehler(s)
    finally:
        s.schliessen()


def verwerfen_zurueck(u, x):
    """Ein Entwurf, aus dem Durchgang geöffnet und verworfen, führt in den Durchgang zurück („<Nr>: Entwurf verworfen“);
    der Artikel ist dort wieder offen."""
    # Ersetzt (Grundsatz 3): test_material_durchgang_aufnehmen.py::test_statisch (zurueckZu, zumDurchgang).
    rid = x["rid_b"]
    zeile = next(a for a in u.adm.get(f"{API}/durchgaenge/{rid}").json["durchgang"]["artikel"] if a["zustand"] == "in_pruefung")
    pid = zeile["entwurf"]["id"]
    s = u.seite("pruefer", 1280, 900, angebot=False)
    try:
        s.oeffnen(f"/materialablage/pruefung/{pid}?durchgang={rid}", warten=0.5)
        assert da(s, "document.querySelector('[data-act=\"verwerfen\"]')", 15), "„Entwurf verwerfen“ fehlt"
        assert s.js("document.querySelector('[data-act=\"verwerfen\"]').textContent") == "Entwurf verwerfen"
        s.js("document.querySelector('[data-act=\"verwerfen\"]').scrollIntoView({ block: 'center' }); true")
        s.ruhe(0.5)
        assert s.klick('[data-act="verwerfen"]') is None
        assert da(s, "document.querySelector('dialog[open] #c-ok')")
        assert s.klick("dialog[open] #c-ok") is None
        assert s.warte(f"location.pathname === '/materialablage/durchgang/{rid}' && !!document.querySelector('#dg-liste')", sek=20), s.js("location.href")
        assert toast(s, f"{zeile['inventory_no']}: Entwurf verworfen"), "Meldung fehlt"
        assert u.sql("SELECT 1 FROM mat_inspection WHERE id = ?", (pid,)) == []
        ohne_fehler(s)
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        x = aufbauen(u)
        liste_und_aufnehmen(u, x)
        print("Liste, Aufnehmen und Rückkehr bestanden.")
        pruefungen_seite(u, x)
        print("Prüfungen: Kasten, Menü, Leertexte bestanden.")
        for breite, hoehe, touch in ((*TELEFON, True), (768, 1024, True), (1280, 900, False)):
            durchgang_ansicht(u, x, breite, hoehe, touch)
        durchgang_telefon(u, x)
        durchgang_karten(u, x)
        durchgang_ausnehmen(u, x)
        print("Durchgang am Telefon und am Rechner bestanden.")
        qr_scan(u, x)
        print("QR-Code scannen bestanden.")
        set_protokolle(u, x)
        print("Set-Protokolle und Rückfragen bestanden.")
        archiv(u, x)
        print("Abgeschlossene Prüfdurchgänge bestanden.")
        naechster(u, x)
        print("Nächsten offenen Artikel prüfen bestanden.")
        verwerfen_zurueck(u, x)
        print("Verwerfen mit Rückkehr bestanden.")


if __name__ == "__main__":
    test_browser()
    print(json.dumps({"ok": True}))
