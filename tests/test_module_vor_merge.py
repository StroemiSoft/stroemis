"""Nachbesserung vor dem Merge, Teil B – Strömipedia, Leitstelle, Riegenkarten, Anmeldung (26.10.2026):
python tests/test_module_vor_merge.py  oder  pytest tests/test_module_vor_merge.py

  F1  Rechte-Felder im Nutzerdialog breit genug für „Verwaltung“ (Raster mit Mindestbreite statt fünf Spalten).
  N1  Ein Klick auf einen Link im Text legt einen Verlaufseintrag an (wireLinks verdrahtet jeden Link einmal).
  N3  Esc schließt „Prüfungsleistung anlegen/bearbeiten“ auch aus dem Beschreibungs-Editor; Fokus auf „Bezeichnung“;
      lange Dialoge („Nutzer bearbeiten“) setzen den Fokus aufs erste Feld statt auf den rollenden Dialogkörper.
  N4  Emoji-Raster ist ein Tab-Stopp mit Pfeiltasten (Roving Tabindex).
  N5  Meldungen nennen die Wiki-Verwaltung, die Verwaltung der Riegenkarten bzw. die Plattform-Verwaltung statt
      „Redakteur“/„Administrator“/„Administration“; .env.example nennt die Leitstelle.
  N6  Schrägstrich am Ende der Startseiten (Weiterleitung: test_umbenennung), Seitentitel der Anmeldeseiten,
      „Seite nicht gefunden“ nur einmal, Kommentar-Aktionen brechen um.
Export → Import gleichnamiger Geschwister: test_wiki_import.test_rundweg_gleichnamige_geschwister.
Dazu (seit Dezember 2026, Umbau der Materialtests „oberflaeche“ A2) die übrigen Module aus Runde 3
(test_material_vor_merge_3) und die Leitstelle aus Plan Phase 5b (test_plan_p5b_material).

Die Browserproben stehen im Bericht (Chromium, Firefox, WebKit); hier die Server-Seite und die Stellen im Code, an
denen die Lösungen hängen. Alle Namen und Seiten sind Platzhalter."""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_smoke import H, make_app  # noqa: E402
from test_wiki_lesemodus import konto  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def _anmelden(app):
    adm = app.test_client()
    assert adm.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
    return adm


def test_titel_der_anmeldeseiten():
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = app.test_client()
        for pfad, titel in (("/login", "Anmelden"), ("/register", "Konto anfragen"),
                            ("/forgot", "Passwort zurücksetzen"), ("/reset", "Neues Passwort setzen")):
            r = c.get(pfad)
            assert r.status_code == 200, (pfad, r.status_code)
            assert f"<title>{titel} – strömis.de</title>" in r.text, (pfad, re.findall(r"<title>.*?</title>", r.text))
        # Kontoanfrage: Hilfe und Rückmeldung nennen die Plattform-Verwaltung.
        r = c.get("/register")
        assert "Die Plattform-Verwaltung prüft deine Anfrage" in r.text and "Administrator" not in r.text
        r = c.post("/api/auth/register", json={"email": "neu@example.org", "password": "passwort1",
                                               "name": "Neu Platzhalter", "gliederung": "OG Platzhalter"})
        assert r.status_code == 201 and "an die Plattform-Verwaltung geschickt" in r.json["message"], r.json
        r = c.post("/api/auth/login", json={"email": "neu@example.org", "password": "passwort1"})
        assert r.status_code == 403 and r.json["error"] == ("Deine Kontoanfrage wartet noch auf die Freigabe durch die "
                                                           "Plattform-Verwaltung."), r.json
        # Kontoanfragen aus: die Seite und der Endpunkt sagen, an wen man sich wendet.
        adm = _anmelden(app)
        r = adm.put("/api/admin/einstellungen", json={"werte": {"ALLOW_REGISTRATION": False}})
        assert r.status_code == 200, r.json
        assert "Die Plattform-Verwaltung kann dein Konto anlegen." in c.get("/register").text
        r = c.post("/api/auth/register", json={"email": "neu2@example.org", "password": "passwort1", "name": "N",
                                               "gliederung": "OG"})
        assert r.status_code == 403 and r.json["error"] == ("Kontoanfragen sind deaktiviert. Bitte wende dich an die "
                                                           "Plattform-Verwaltung."), r.json
    print("Titel der Anmeldeseiten bestanden.")


def test_rollennamen_in_meldungen():
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = _anmelden(app)
        # Redakteur (Stufe seit dem 01.11.2026): darf anlegen, aber weder veröffentlichen noch fremde Seiten löschen.
        mitglied, _ = konto(app, adm, "mitglied@example.org", "Mitglied Platzhalter", {"wiki": 2, "pruefungen": 1})
        p = adm.post("/api/wiki/pages", json={"title": "Platzhalter", "content": "# Platzhalter\n"}).json["page"]
        r = mitglied.put(f"/api/wiki/pages/{p['id']}/share", json={"is_public": True})
        assert r.status_code == 403 and r.json["error"] == "Veröffentlichen darf nur die Wiki-Verwaltung.", r.json
        r = mitglied.delete(f"/api/wiki/pages/{p['id']}", headers=H)
        assert r.status_code == 403 and r.json["error"] == ("Nur der Ersteller oder die Wiki-Verwaltung kann diese "
                                                           "Seite löschen."), r.json
        r = mitglied.post("/api/pruefungen/kataloge", json={"titel": "Platzhalter"})
        assert r.status_code == 403 and r.json["error"] == ("Kataloge sehen und anlegen dürfen Redakteure und die "
                                                           "Verwaltung der Riegenkarten."), r.json
    # Keine sichtbare Meldung nennt noch die alten Rollen (Kommentare und Docstrings dürfen die Geschichte erzählen).
    # „Redakteur“ ist seit dem 01.11.2026 wieder ein Begriff – als Stufe zwischen Mitglied und Verwaltung.
    alt = re.compile(r"Administrator|Administration|\bAdmin\b")
    for pfad in ("app/api_wiki.py", "app/api_pruefungen.py", "app/auth.py", "app/einstellungen.py"):
        for zeile in lies(pfad).splitlines():
            code = zeile.split("#", 1)[0]
            if re.search(r"(error=|Abgelehnt\(|hilfe=|_MSG|NUR_LEITUNG|^\s*\")", code) and alt.search(code):
                if '"""' not in code and "logger" not in code:
                    raise AssertionError(f"{pfad}: {zeile.strip()}")
    for pfad, alt_text in (("app/static/js/wiki.js", "die Administration und die oben"),
                           ("app/static/js/wiki.js", "nur Ersteller oder Admin<"),
                           ("app/static/js/pruefungen.js", "Die Administration legt sie an."),
                           ("app/templates/login.html", "Administrator")):
        assert alt_text not in lies(pfad), (pfad, alt_text)
    env = lies(".env.example")
    assert "Verwaltung → Einstellungen" not in env and env.count("Leitstelle → Einstellungen") == 2
    print("Rollennamen in Meldungen bestanden.")


def test_oberflaeche_statisch():
    css = lies("app/static/css/app.css")
    # F1: Raster mit Mindestbreite statt fünf Spalten von je rund 95 px.
    assert "grid-template-columns: repeat(auto-fill, minmax(min(100%, 8.5em), 1fr))" in css
    assert ".rechte-reihe { display: grid; grid-template-columns: repeat(5, 1fr)" not in css
    # N6: Kommentar-Aktionen brechen um.
    assert ".c-actions { display: flex; flex-wrap: wrap;" in css
    wiki = lies("app/static/js/wiki.js")
    # N1: jeder Link einmal verdrahtet.
    w = wiki[wiki.index("function wireLinks(root)"):]
    w = w[:w.index("\n  }\n")]
    assert "if (verdrahtet.has(a)) return;" in w and "verdrahtet.add(a);" in w
    assert "const verdrahtet = new WeakSet();" in wiki
    # N4: Emoji-Raster – ein Tab-Stopp, Pfeiltasten, Pos1/Ende.
    e = wiki[wiki.index("const emojiPicker = (body, initial, opt = {}) => {"):wiki.index("/* Bild wählen und hochladen")]
    assert 'tabindex="${i ? -1 : 0}"' in e and "ArrowDown: spalten()" in e and 'e.key === "Home"' in e
    assert 'grid.setAttribute("role", "group")' in e
    # N6: „Seite nicht gefunden“ nur einmal.
    s = wiki[wiki.index("async function show(slug)"):]
    s = s[:s.index("state.current = d.page;")]
    assert 'e.status === 404 ? "Diese Seite gibt es nicht (mehr)' in s
    # N3: Editor nimmt sich den Fokus nicht, Esc aus dem Editor schließt, Fokus auf „Bezeichnung“ auch beim Bearbeiten.
    # Nur der Editor selbst – seit Frage 8a steht verwerfenFragen (mit eigenem dlg.close()) dahinter (P1N-A02); das
    # Verhalten (unverändert schließt, geändert fragt) prüft test_ux_p1n_riegen im Browser.
    pr = lies("app/static/js/pruefungen.js")
    m = pr[pr.index("function mdEditorEinrichten("):pr.index("function verwerfenFragen(")]
    assert "autofocus: false," in m
    assert 'e.key === "Escape" && e.defaultPrevented && dlg.open' in m and "if (!ev.defaultPrevented) dlg.close();" in m
    assert 'fokus($("#pl-bez", body));' in pr and 'fokus($("#kl-bez", body));' in pr
    assert 'if (neu) fokus($("#pl-bez"' not in pr
    # N3: Fokus nicht auf dem rollenden Dialogkörper.
    co = lies("app/static/js/common.js")
    d = co[co.index("function dialog(html, onOpen)"):co.index("function confirm(")]
    # Seit 27.10.2026 auch, wenn der Fokus auf einem „i“ im Titel landete (Info-„i“ app-weit).
    # Seit dem UI/UX-Audit (11.12.2026, SN-06, L1-02) über dialogFokus, auch im Folgedialog desselben #dlg.
    assert d.index("dlg.showModal()") < d.index('if (folge || ae === body || ae === dlg || !body.contains(ae) || (ae && ae.closest && ae.closest(".info"))) dialogFokus(dlg);') < d.index("onOpen(dlg, body)")
    print("Oberfläche (statisch) bestanden.")



def _titel(html):
    t = re.findall(r"<title>(.*?)</title>", html, re.S)
    assert len(t) == 1, t
    return re.sub(r"\s+", " ", t[0]).strip()


def test_titel_und_vorlagen_runde_3():
    """Runde 3 vor dem Merge (26.10.2026), V2/V5/V6/V8: Ankerplätze, Riegenkarten und Leitstelle tragen vom Server nur
    ihren Modulnamen (die Ansicht setzt das Skript über S.titel); Überschrift der Ankerplätze zum Vorlesen und „+ Album
    anlegen“; Leitstelle mit zugeklappter Hilfe und Reitern als Linie; „☰“ der Strömipedia nur zum Ansehen."""
    # Herkunft: test_material_vor_merge_3.py::test_seitentitel_vom_server (Teil übrige Module, unverändert übernommen,
    # Plan Entscheidung 23; den Teil Materialablage prüft test_mat_oberflaeche.py::test_seitentitel_und_pruefseite).
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = _anmelden(app)
        for pfad, titel in (("/ankerplaetze", "Ankerplätze – strömis.de"), ("/riegenkarten", "Riegenkarten – strömis.de"),
                            ("/leitstelle", "Leitstelle – strömis.de")):
            r = adm.get(pfad)
            assert r.status_code == 200 and _titel(r.text) == titel, (pfad, r.status_code, _titel(r.text))
        karte = adm.get("/ankerplaetze").text
        assert '<h1 class="nur-vorlesen">Ankerplätze</h1>' in karte
        assert ('<button class="btn" id="btn-new-album"><span class="k-text"><span class="k-plus" aria-hidden="true">+ </span>'
                'Album<span class="k-anlegen"> anlegen</span></span></button>') in karte and "Neues Album" not in karte
        leit = adm.get("/leitstelle").text
        assert '<details class="accordion leitstelle-hilfe">' in leit and "<summary>Hilfe: Rechte je Modul</summary>" in leit
        assert '<div class="c-tabs reiter-linie" role="tablist" aria-label="Bereiche der Leitstelle">' in leit
        assert "ghost" not in leit
        wiki = adm.get("/stroemipedia").text
        assert '<svg class="sym" aria-hidden="true" focusable="false"><use href="#sym-menue"></use></svg><span class="nur-vorlesen">Seiten</span>' in wiki and ">☰ Seiten<" not in wiki   # DS-04
    print("Titel und Vorlagen (Runde 3) bestanden.")


def test_uebrige_module_runde_3():
    """Runde 3 vor dem Merge (26.10.2026), übrige Module: Titel über S.titel, Zeilenmenü und Mail-Umbruch der Leitstelle,
    Reiter als Linie, Tippflächen, Werkzeuge der Karte, „Seite nicht gefunden“ einmal, „☰ Seiten“ zum Vorlesen."""
    # Herkunft: test_material_vor_merge_3.py::test_uebrige_module_statisch (unverändert übernommen, Plan Entscheidung 23:
    # nicht Materialablage).
    co = lies("app/static/js/common.js")
    assert "function titel(teile, modul) {" in co and "return { esc, api, toast, dialog, confirm, fmtDate, fmtCoord, CAT, titel, info, overlayVerlauf," in co  # info seit 27.10.2026, Bausteine UI/UX vor dem Merge
    admin = lies("app/static/js/admin.js")
    assert 'S.titel(name === "nutzer" ? "Konten" : "Einstellungen", "verwaltung");' in admin   # Überschrift „Leitstelle“ (UI/UX C5)
    assert "ghost" not in admin.replace("(btn ghost)", "")
    # Zeilenmenü seit UI/UX vor dem Merge (A3) über S.menue – seit der zweiten Folgerunde zu Phase 6 auch beim eigenen
    # Konto (ein Eintrag) ein Menü, kein Knopf „Reset-Mail“.
    assert 'S.menue({ art: "zeilenmenue", alsMenue: true, eintraege: [{ text: "Reset-Mail senden", attrs: \'data-act="reset"\' },' in admin
    # Seit UI/UX D10 als Einheit (name-einheit), Umbruch nur noch am „@“.
    assert 'const mailUmbruch = (mail) => `<span class="name-einheit">${S.esc(mail).replace(/@/, "<wbr>@")}</span>`;' in admin
    assert '<td class="mail" data-l="E-Mail">${mailUmbruch(u.email)}</td>' in admin
    app_css = lies("app/static/css/app.css")
    assert "#users td.mail { overflow-wrap: break-word; }" in app_css
    assert ".c-tabs.reiter-linie button.sel { background: none; border-bottom-color: var(--rot); color: var(--schwarz); }" in app_css
    assert "#users .btn, #users .recht-wahl { min-height: 44px; }" in app_css
    # Menüeinträge (auch das Zeilenmenü) seit UI/UX D4 im gemeinsamen Menübaustein, am Finger 44 px.
    assert ".zeilenmenue-liste, .menue-schwebend, .tree-menu) > :is(a, button) { min-height: 44px; }" in app_css
    assert "  .krumen a.krume { min-height: 44px; min-width: 44px; }" in app_css
    # V6: Werkzeuge der Karte rollen nicht mehr seitlich, sie brechen um.
    assert ".map-tools { flex-wrap: nowrap; overflow-x: auto;" not in app_css
    assert ".nur-vorlesen { position: absolute;" in app_css
    karte = lies("app/static/js/map.js")
    assert 'S.titel(title, "karte");' in karte and 'S.titel([], "karte");' in karte and '"Album anlegen"' in karte
    pr = lies("app/static/js/pruefungen.js")
    for aufruf in ('S.titel(lg.titel, "pruefungen");', 'S.titel(k.titel, "pruefungen");',
                   'S.titel("Prüfungsleistungskataloge", "pruefungen");', 'S.titel([], "pruefungen");'):
        assert aufruf in pr, aufruf
    pcss = lies("app/static/css/pruefungen.css")
    # Seit Plan Phase 5c (F9) sind Zeilen und Karten mit offenen Voraussetzungen nicht mehr rot hinterlegt – die Regel für
    # Nebentext auf dem roten Grund ist mit ihnen entfallen.
    assert "tr.offen" not in pcss and ".tn-karte.offen" not in pcss
    wiki = lies("app/static/js/wiki.js")
    assert wiki.count('document.title = "Seite nicht gefunden – Strömipedia – strömis.de";') == 1
    assert 'if (isNew) document.title = "Neue Seite – Strömipedia – strömis.de";' in wiki
    # Das Zeichen steht jetzt in einem eigenen <span>: „Tippen daneben“ fragt closest, nicht die id des Ziels.
    for datei in ("app/static/js/wiki.js", "app/static/js/public.js"):
        t = lies(datei)
        assert '!e.target.closest("#wiki-menu")' in t and 'e.target.id !== "wiki-menu"' not in t, datei
    # Strömipedia und Lesemodus seit der Suchzeile (02.11.2026): nur „☰“ zu sehen, „Seiten“ zum Vorlesen (public.html
    # gibt es seit Plan Phase 6, C17, nicht mehr).
    for vorlage in ("app/templates/wiki.html", "app/templates/wiki_lesemodus.html"):
        assert 'id="wiki-menu">{{ symbol("menue") }}<span class="nur-vorlesen">Seiten</span></button>' in lies(   # DS-04
            vorlage), vorlage
    print("Übrige Module (statisch) bestanden.")



def test_leitstelle_kontoanfragen_vom_server():
    """Leitstelle (Plan Phase 5b, B3): Offene Kontoanfragen und die Zahl der Konten stehen schon im HTML – der Name
    escapt, mit Gliederung, Zeit der Anfrage und Begründung; admin.js zeichnet dasselbe Markup und kennt den Namen
    auch vor dem Laden der Liste."""
    # Herkunft: test_plan_p5b_material.py::server (Teil Leitstelle) und ::test_statisch (Teil Leitstelle) – nicht
    # Materialablage (Plan Entscheidung 23); den Sprung beim Laden misst test_mat_oberflaeche_browser.py::laden_ohne_spruenge.
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        adm = _anmelden(app)
        with app.test_client() as gast:
            r = gast.post("/api/auth/register", json={"email": "anfrage-platzhalter@example.invalid", "password": "Platzhalter-2026",
                                                      "name": "Platzhalter <b>Anfrage</b>", "gliederung": "Platzhalter-Gliederung",
                                                      "reason": "Platzhalter-Grund"})
            assert r.status_code == 201 and r.json["pending"], r.get_json()
        html = adm.get("/leitstelle").get_data(as_text=True)
        assert '<h2>Offene Kontoanfragen <span class="badge">1</span></h2>' in html
        assert "<strong>Platzhalter &lt;b&gt;Anfrage&lt;/b&gt;</strong> · anfrage-platzhalter@example.invalid" in html
        assert re.search(r"Platzhalter-Gliederung · angefragt \d\d\.\d\d\.\d{4}, \d\d:\d\d</span>", html)
        assert '<div class="c-quote" style="margin-top:6px">Platzhalter-Grund</div>' in html
        with app.app_context():
            from app import db
            n = db.query("SELECT COUNT(*) AS n FROM users WHERE status IS NOT 'pending'", one=True)["n"]
        assert f'<p class="meta" id="u-zahl" role="status">{n} {"Konto" if n == 1 else "Konten"}</p>' in html, n
        assert '<div class="btn-row"><button class="btn secondary small" data-act="approve">Freigeben</button><button class="btn secondary small" data-act="reject">Ablehnen</button></div>' in html
    app_css = lies("app/static/css/app.css")
    assert "main.leitstelle .nutzer-rahmen:has(> table > tbody:empty) { min-height: 100vh; }" in app_css
    a_js = lies("app/static/js/admin.js")
    assert 'const u = users.find((x) => x.id === id) || { name: b.closest(".request").querySelector("strong").textContent };' in a_js
    assert '<div class="btn-row"><button class="btn secondary small" data-act="approve">Freigeben</button><button class="btn secondary small" data-act="reject">Ablehnen</button></div>' in a_js
    assert '<div class="c-quote" style="margin-top:6px">' in a_js
    print("Leitstelle: Kontoanfragen vom Server bestanden.")


def test_zeit_der_kontoanfrage():
    """Die Zeit der Kontoanfrage in deutscher Ortszeit (Sommer- und Winterzeit), ohne Zone als UTC gelesen; Unlesbares
    bleibt, wie es ist."""
    # Herkunft: test_plan_p5b_material.py::test_zeit_de (unverändert übernommen, nicht Materialablage).
    from app import _zeit_de
    assert _zeit_de("2026-11-01T10:00:00+00:00") == "01.11.2026, 11:00"
    assert _zeit_de("2026-07-01T10:00:00+00:00") == "01.07.2026, 12:00"
    assert _zeit_de("2026-07-01T10:00:00") == "01.07.2026, 12:00"
    assert _zeit_de("kaputt") == "kaputt" and _zeit_de(None) == ""
    print("Zeit der Kontoanfrage bestanden.")


if __name__ == "__main__":
    test_titel_der_anmeldeseiten()
    test_rollennamen_in_meldungen()
    test_oberflaeche_statisch()
    test_titel_und_vorlagen_runde_3()
    test_uebrige_module_runde_3()
    test_leitstelle_kontoanfragen_vom_server()
    test_zeit_der_kontoanfrage()
