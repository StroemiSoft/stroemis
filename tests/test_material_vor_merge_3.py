"""Nachbesserung vor dem Merge, Runde 3 – Tippflächen und Verbesserungen aus der Browserprüfung (26.10.2026):
python tests/test_material_vor_merge_3.py  oder  pytest tests/test_material_vor_merge_3.py

  B-1  Brotkrumen: Glieder unter Touch mindestens 44 × 44 px, der Schrägstrich hängt am folgenden Glied (pfadHtml).
  B-2  „Deine Meldungen (n)“ (Meine PSA) unter Touch mindestens 44 px hoch.
  V1   Katalog: Kategoriekopf kompakt (Bearbeiten-Menü mit „Löschen“, Dokumente einklappbar), nach der Wahl aus der
       Schublade steht die Liste oben.
  V2   Seitentitel je Ansicht („M-000123 – Materialablage – strömis.de“), auch in Leitstelle, Riegenkarten, Ankerplätze
       und für „Seite nicht gefunden“ in der Strömipedia.
  V3   Zurück aus der Produktseite: Suche, Sortierung, Nachgeladenes und Scrollhöhe kommen wieder; die Schublade
       schließt beim Verlassen (bfcache).
  V5   Leitstelle: Hilfe zugeklappt, E-Mail bricht am „@“, Zeilenaktionen grau bzw. im Zeilenmenü, Reiter als Linie.
  V6   Ankerplätze: „Album anlegen“ („+ Album“ am Telefon), Werkzeuge brechen um, Überschrift für Vorlesehilfen.
  V8   „☰“ nicht im zugänglichen Namen, ✕ im Katalog „Kategorien schließen“.
  V9   Eine graue Linie unter den Reitern (die klebende Reiterregel gilt nur den Reitern im Dialog).
  V11  Telefon quer: Die Reiter im Dialog kleben nicht.
  V13  Nebentext auf rotem Grund in den Riegenkarten in Anthrazit.
Nachtrag (Entscheidungen des Nutzers 26./27.10.2026): V4 Nummernsuche am Telefon zu, Reiter in eigener Zeile; V7 Sperrgrund
im Mangel-Banner; V10 Hilfetexte höchstens rund 120 Zeichen (test_material_textbreite); Mangelbeschreibung im Verlauf.

Die Browserproben (Messungen der Tippflächen, Zurück/Vor, Fotos) stehen im Bericht; hier die Server-Seite und die
Stellen im Code, an denen die Lösungen hängen. Alle Namen und Daten sind Platzhalter."""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import freigeben, umgebung  # noqa: E402
from test_material_meine_psa import aufbau, melden, post_mangel  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def _titel(html):
    t = re.findall(r"<title>(.*?)</title>", html, re.S)
    assert len(t) == 1, t
    return re.sub(r"\s+", " ", t[0]).strip()


def test_seitentitel_vom_server():
    """V2: Jede Ansicht der Materialablage trägt vorn ein festes Wort, bis material.js den Namen kennt."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        c = k["katalog"]                                   # Material-Verwaltung: sieht alle Ansichten
        for pfad, titel in (("/materialablage", "Übersicht – Materialablage – strömis.de"),
                            ("/materialablage/pruefungen", "Prüfungen – Materialablage – strömis.de"),
                            ("/materialablage/bestand", "Bestand – Materialablage – strömis.de"),
                            ("/materialablage/katalog", "Katalog – Materialablage – strömis.de"),
                            ("/materialablage/katalog/meldungen", "Produktmeldungen – Materialablage – strömis.de"),
                            ("/materialablage/suche?q=PLATZHALTER", "Suche – Materialablage – strömis.de")):
            r = c.get(pfad)
            assert r.status_code == 200, (pfad, r.status_code)
            assert _titel(r.text) == titel, (pfad, _titel(r.text))
        # Übrige Module: unverändert vom Server, die Ansicht setzt das Skript (S.titel).
        for pfad, titel in (("/ankerplaetze", "Ankerplätze – strömis.de"), ("/riegenkarten", "Riegenkarten – strömis.de"),
                            ("/leitstelle", "Leitstelle – strömis.de")):
            r = k["adm"].get(pfad)
            assert r.status_code == 200 and _titel(r.text) == titel, (pfad, r.status_code, _titel(r.text))
        # V6: Überschrift der Ankerplätze für Vorlesehilfen, Anlegen-Knopf nach dem Muster.
        karte = k["adm"].get("/ankerplaetze").text
        assert '<h1 class="nur-vorlesen">Ankerplätze</h1>' in karte
        assert ('<button class="btn" id="btn-new-album"><span class="k-text"><span class="k-plus" aria-hidden="true">+ </span>'
                'Album<span class="k-anlegen"> anlegen</span></span></button>') in karte and "Neues Album" not in karte
        # V5: Leitstelle – Hilfe zugeklappt, Reiter als Linie, kein btn ghost mehr.
        leit = k["adm"].get("/leitstelle").text
        assert '<details class="accordion leitstelle-hilfe">' in leit and "<summary>Hilfe: Rechte je Modul</summary>" in leit
        assert '<div class="c-tabs reiter-linie" role="tablist" aria-label="Bereiche der Leitstelle">' in leit        # Name seit Audit 07.12.2026 (A21)
        assert "ghost" not in leit
        # V8: „☰“ nur zum Ansehen – Materialablage und Strömipedia.
        mat = c.get("/materialablage/katalog").text
        # Im Katalog heißt die Leiste seit Plan Phase 5b (B3) schon im HTML „Kategorien“ (vorher setzte es material.js).
        assert '<span aria-hidden="true">☰</span><span class="mat-side-auf-text"> Kategorien</span>' in mat
        wiki = k["adm"].get("/stroemipedia").text
        # Seit der Suchzeile (02.11.2026) nur „☰“ zu sehen, „Seiten“ zum Vorlesen (test_wiki_suchzeile.py).
        assert '<span aria-hidden="true">☰</span><span class="nur-vorlesen">Seiten</span>' in wiki and ">☰ Seiten<" not in wiki
    print("Seitentitel und Vorlagen bestanden.")


def test_materialablage_statisch():
    js = lies("app/material/static/material.js")
    css = lies("app/material/static/material.css")
    seite = lies("app/material/templates/material/seite.html")
    # B-1: Brotkrumen nur noch über pfadHtml – keine Glieder mehr mit „ / “ aneinandergehängt.
    # Seit den Resten vor dem finalen Test (2) steht auch das erste Glied in einem .mat-pfad-glied (test_material_reste).
    assert 'return liste.map((g, i) => `<span class="mat-pfad-glied">${i ? "/ " : ""}${g}</span>`).join(" ") + zurueck;' in js        # Plan Phase 5d, F38: dazu „← Elternordner“
    for m in re.finditer(r'<div class="mat-pfad">(.*)', js):
        zeile = m.group(1)
        # Formularseite (Brotkrumen der Prüfformulare, 05.11.2026): poolPfad baut sie ebenso über pfadHtml.
        # Lebensdauer und Meine PSA (Plan Phase 5d, F54): uebersichtPfad baut sie ebenso über pfadHtml.
        assert zeile.startswith(("${pfadHtml(", "${bc}", "${DARF.katalog ? poolPfad(", "${poolPfad(", "${uebersichtPfad(")), zeile[:80]
    pool_pfad = js[js.index("  function poolPfad("):]
    assert pool_pfad[:pool_pfad.index("\n  }\n")].count("return pfadHtml([") == 1
    assert '.map(pfadGlied).join(" / ")' not in js and "</a> / " not in js
    assert "const bc = pfadHtml(a.pfad.map(pfadGlied));" in js
    assert ("  .mat-pfad a { display: inline-flex; align-items: center; justify-content: center; min-height: 44px; "
            "min-width: 44px; padding: 0 2px; }") in css
    assert "  .mat-pfad-glied { display: inline-flex; align-items: center; gap: 0 6px; min-width: 0; }" in css
    pruefen = lies("app/material/templates/material/pruefen.html")
    assert '<span class="mat-pfad-glied">/ <a href="/materialablage/pruefungen">Prüfungen</a></span>' in pruefen
    # B-2
    assert ".mat-psa-meldungen > summary, .mat-mangel-alt > summary { padding: 10px 0; min-height: 44px; box-sizing: border-box; }" in css
    # V1: Bearbeiten-Menü mit „Löschen“, kein eigener Löschen-Knopf; Dokumente einklappbar, als Schublade zu.
    assert 'data-act="kat-loeschen">Löschen</button>' not in js
    menue = js[js.index("const kategorieMenue = "):js.index("] });", js.index("const kategorieMenue = "))]
    assert 'data-act="kat-bearbeiten"' in menue and '{ text: "Löschen", satz: "Nur ohne Unterkategorien und Produkte.", attrs: \'data-act="kat-loeschen"\' }' in menue
    assert '<details class="mat-katdoks mat-auf"${alsSchublade() ? "" : " open"}><summary>Dokumente für alle Produkte dieser Kategorie<span id="kat-doks-zahl"></span>${infoKnopf("Dokumente für alle Produkte dieser Kategorie", ' in js
    assert "katalogWahl(kat.dataset.kat ? +kat.dataset.kat : null, alsSchublade());" in js
    assert "window.scrollTo(0, ziel.getBoundingClientRect().top + window.scrollY - such.offsetHeight - oben);" in js
    # V2: Titel je Ansicht.
    assert 'const seitenTitel = (...teile) => S.titel(teile, OHNE_MODUL ? "" : "material");' in js
    for aufruf in ('seitenTitel("Übersicht");', 'seitenTitel("Prüfungen");', 'seitenTitel("Bestand");', "seitenTitel(d.name);",
                   "seitenTitel(a.inventory_no);", "seitenTitel(produktName(p));", 'seitenTitel(`${f.titel || "Prüfformular"} v${f.version}`',
                   'seitenTitel("Prüfformulare", "Katalog");',
                   'seitenTitel(k ? k.name : "", "Katalog");', "seitenTitel(d.titel);", 'seitenTitel("Änderungsanträge");',
                   "seitenTitel(`Prüfung ${a.inventory_no}`);", "seitenTitel(`Jahresbericht ${k.ordner} ${k.jahr}`)"):
        assert aufruf in js, aufruf
    assert "document.title" not in js
    for ansicht in ("dashboard", "pruefungen", "bestand", "ordner", "artikel", "katalog", "produkt", "formular", "meldungen",
                    "suche", "pruefung", "durchgang", "bericht", "meine_psa", "fremd"):
        assert f'"{ansicht}": "' in seite, ansicht
    # V3: Stand der Liste im Verlauf, kein eigenes Rollen des Browsers; Schublade zu beim Verlassen.
    assert "const gemerkt = history.state && history.state.katalog;" in js
    assert 'if ("scrollRestoration" in history) history.scrollRestoration = "manual";' in js
    assert 'window.addEventListener("pagehide", merken);' in js
    assert 'window.addEventListener("pagehide", () => leisteZu());' in js
    assert "while (geladen < Math.min(zurueck.geladen || 0, gesamt, PRO_SEITE * 20))" in js
    # V8
    # Seit Plan Phase 5b (B3) steht die Beschriftung schon im HTML (seite.html, leiste_katalog).
    assert "aria-label=\"{{ 'Kategorien schließen' if leiste_katalog else 'Ordnerleiste schließen' }}\"" in seite
    # V9/V11: Die klebende Reiterregel gilt nur den Reitern im Dialog; quer klebt sie nicht.
    assert ".c-tabs.mat-reiter { position: sticky; top: -18px;" in css
    assert not re.search(r"^\.mat-reiter \{ position: sticky", css, re.M)
    assert "@media (max-height: 500px) { .c-tabs.mat-reiter { position: static; } }" in css
    # Nachtrag V4: Nummernsuche am Telefon zu (nur mit Suchbegriff offen); passen die Reiter nicht neben „☰“ und Lupe,
    # bekommen sie eine eigene Zeile.
    assert 'if (matNav && sucheForm && $("input", sucheForm).value) matNav.classList.add("suche-offen");' in js
    assert '["dashboard", "bestand", "suche"].includes(ANSICHT)' not in js
    for regel in (".mat-nav.enger .mat-lupe { order: 2; margin-left: auto; }",
                  ".mat-nav.enger .mat-reiter { order: 3; flex: 1 1 100%; }", ".mat-nav.enger .mat-suche { order: 4; }"):
        assert regel in css, regel
    # Nachtrag V7: anderer Sperrgrund plus offene Mangelmeldung – eine Zeile im (ersten) Mangel-Banner, kein GESPERRT-Banner.
    assert "const sperreImMangel = a.status === \"gesperrt\" && !sperreDurchMangel && offeneMaengel.length > 0;" in js
    # (seit UI/UX vor dem Merge, B7: gesperrtBanner, Banner als div mit der Empfehlungszeile)
    assert 'const gesperrtBanner = a.status === "gesperrt" && !sperreDurchMangel && !sperreImMangel;' in js
    assert '${gesperrtBanner ? `<div class="mat-banner s-gesperrt" role="note">' in js
    assert 'offeneMaengel.map((m, i) => mangelBanner(m, sperreImMangel && i === 0 ? sperrText || "" : null, darf.verwalten,' in js
    assert '<p class="mat-mangel-sperre"><strong>Außerdem gesperrt</strong>${sperre ? `: ${esc(sperre)}` : ""}.</p>' in js
    print("Materialablage (statisch) bestanden.")


def test_uebrige_module_statisch():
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
        assert 'id="wiki-menu"><span aria-hidden="true">☰</span><span class="nur-vorlesen">Seiten</span></button>' in lies(
            vorlage), vorlage
    print("Übrige Module (statisch) bestanden.")


def test_mangelbeschreibung_im_verlauf():
    """„Mangel gemeldet“ im Verlauf am Artikel trägt die Beschreibung (Feld „mangelbeschreibung“) – wie der Lebenslauf
    nur für Materialwart, Prüfer, Verwaltung und die eigene Meldung; Leser sonst „(Person)“ ohne Text. Gelesen aus der
    Meldung, das gespeicherte Journal bleibt unverändert."""
    with post_mangel(), tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        a1 = t.art[0]
        f, p, leser = t.k["fuehrung"], t.k["pruefer"], t.mitglied
        freigeben(t.adm, t.gid, t.mitglied_id, "lesen")
        assert melden(t.w, a1, "Platzhalter Mangel vom Materialwart").status_code == 201
        assert melden(f, a1, 'Platzhalter <b>vom Leser</b> mit "Zeichen"').status_code == 201

        def verlauf(c):
            r = c.get(f"/api/material/artikel/{a1}")
            assert r.status_code == 200, r.status_code
            return [e for e in r.json["artikel"]["journal"] if e["action"] == "mangel_gemeldet"]
        for c in (t.w, p, t.k["katalog"], t.adm):                    # Materialwart, Prüfer, Material-/Plattform-Verwaltung
            texte = sorted(e["nachher"].get("mangelbeschreibung", "") for e in verlauf(c))
            assert texte == ['Platzhalter <b>vom Leser</b> mit "Zeichen"', "Platzhalter Mangel vom Materialwart"], texte
        # Leser ohne eigene Meldung: weder Text noch Name.
        e = verlauf(leser)
        assert len(e) == 2 and all("mangelbeschreibung" not in x["nachher"] and x["user_name"] == "(Person)" for x in e), e
        # Leser mit eigener Meldung: nur die eigene mit Text.
        e = verlauf(f)
        assert sorted(x["nachher"].get("mangelbeschreibung", "") for x in e) == ["", 'Platzhalter <b>vom Leser</b> mit "Zeichen"'], e
        assert [x["user_name"] for x in e if "mangelbeschreibung" not in x["nachher"]] == ["(Person)"], e
        # Das gespeicherte Journal kennt das Feld nicht.
        with t.app.app_context():
            from app import db
            roh = [r["after_json"] for r in db.query("SELECT after_json FROM mat_audit WHERE action = 'mangel_gemeldet'")]
        assert len(roh) == 2 and not any("mangelbeschreibung" in x or "Mangel vom" in x or "vom Leser" in x for x in roh), roh
    print("Mangelbeschreibung im Verlauf bestanden.")


if __name__ == "__main__":
    test_mangelbeschreibung_im_verlauf()
    test_seitentitel_vom_server()
    test_materialablage_statisch()
    test_uebrige_module_statisch()
