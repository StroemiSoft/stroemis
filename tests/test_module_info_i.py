"""Info-„i“ app-weit (27.10.2026): python tests/test_module_info_i.py  oder  pytest tests/test_module_info_i.py

Entscheidungen des Nutzers: „Alle 55 in einem Zug“, „Ja, app-weit“, „Ein „i“ je Liste“ (Bestandsaufnahme
planung/info-i/bestandsaufnahme.md). Geprüft wird hier:
  - S.info in common.js (Markup, aria, Verhalten einmal je Seite, Esc im Dialog, Fokus beim Öffnen eines Dialogs nicht
    aufs „i“), Aussehen in app.css (.info, 44 px nur unter pointer: coarse), das Jinja-Makro „info“ mit demselben Markup;
  - jede der Stellen außerhalb der Materialablage (R1–R9, W1–W6, A1, L1–L6, P1–P2): das „i“ steht am Begriff, der
    Erklärsatz nicht mehr darunter; was sichtbar bleiben muss (Folge der Aktion, Rechtsfolge), steht noch da;
  - die Marken einer Liste mit einem „i“ an der Überschrift (title je Zeile bleibt);
  - die gerenderten Vorlagen (Leitstelle, Profil) mit einem Konto.
Das Verhalten im Browser (Hover, Antippen, Esc, Tab in den Link, Tippflächen) ist gemessen (Bericht); hier hängen die
Stellen im Code. Alle Konten und Inhalte sind Platzhalter.

Die Materialablage (M1–M31, Sichtbares, Nebenbefunde, ihre Nutzung von S.info) prüfen seit dem Umbau C1 (Dezember
2026) test_regeln_quelltext.py (test_erklaersaetze_im_i, test_bausteine_der_plattform) und test_mat_oberflaeche_browser.py
(Abschnitt 17)."""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_smoke import make_app  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


RK, WIKI, MAP, ADM = "app/static/js/pruefungen.js", "app/static/js/wiki.js", "app/static/js/map.js", "app/static/js/admin.js"
ADMIN_HTML, PROFIL = "app/templates/admin.html", "app/templates/profil.html"

# (Stelle, Datei, das „i“ am Begriff, der frühere Erklärsatz als Hilfezeile – darf nicht mehr vorkommen). Die Stellen der
# Materialablage (M1–M31) prüft seit dem Umbau C1 test_regeln_quelltext.py::test_erklaersaetze_im_i.
STELLEN = [
    ("R1", RK, '<label>Lehrgangsleitung und Referierende${info("Lehrgangsleitung und Referierende", `Mehrere Personen', "Mehrere Personen können"),
    ("R2", RK, 'aus Katalog übernehmen${ohneLeer ? "" : " (optional)"}${info("Prüfungsleistungen aus Katalog", `Die Leistungen werden einmalig', "Die Leistungen werden einmalig"),
    ("R3", RK, '<h1>Prüfungs&shy;leistungs&shy;kataloge${info("Prüfungsleistungskataloge", `Ein Katalog ist eine Vorlage', "Ein Katalog ist eine Vorlage"),
    ("R4", RK, '<label for="kl-zeit">Zeitansatz${info("Zeitansatz", ZEITANSATZ_INFO + mehrDazu("zeitansatz"))}', "Mit Zeitansatz zeigt"),
    ("R5", RK, '<label for="pl-zeit">Zeitansatz${info("Zeitansatz", ZEITANSATZ_INFO + mehrDazu("zeitansatz"))}', "Mit Zeitansatz zeigt"),
    ("R6", RK, '${info("Kriterienliste", `${KRITERIEN_INFO} Wird beim Anlegen', "!Zusätzlich zur Beschreibung: einzeln abhakbare Punkte. Wird"),
    ("R7", RK, '${info("Kriterienliste", `${KRITERIEN_INFO} Im Bewertungsdialog', "!Zusätzlich zur Beschreibung: einzeln abhakbare Punkte. Im"),
    ("R8", RK, 'Datei (.xlsx)${info("Datei", `Kopfzeilen über der Tabelle', "Kopfzeilen über der Tabelle"),
    ("W1", WIKI, '<h2>Papierkorb${rows.length ? info("Papierkorb", `Wiederhergestellte Seiten', "Wiederhergestellte Seiten kommen"),
    ("W2", WIKI, '<h3>Bearbeiten erlauben${info("Bearbeiten erlauben", `Freigegebene Redakteure', "Freigegebene Redakteure und Mitglieder bearbeiten"),
    ("W4", WIKI, '<h2>Textfarbe${info("Textfarbe", `Nach dem Handbuch CD', "Nach dem Handbuch CD"),
    ("W6", WIKI, '<h2>Spalten einfügen${info("Spalten einfügen", `Die Spalten stehen im Editor', "Die Spalten stehen im Editor"),
    ("A1", MAP, '${S.info("Album", `Ein Album ist ein Übungsobjekt oder ein Übungsgewässer.${S.anleitung.mehrDazu(isNew ? "album_neu" : "album_bearbeiten")}`)}</h2>',
     "!Ein Album ist ein Übungsobjekt oder ein Übungsgewässer. Alle"),
    ("L1", ADM, '<label>Rechte${S.info("Rechte", `„kein Zugriff“ sperrt das Modul', "sperrt das Modul (in der Strömipedia: nur die für alle Angemeldeten freigegebenen Seiten lesen) · „Mitglied“"),
    ("L2", ADM, 'Prüfer (Sachkundiger)${S.info("Prüfer", `Das Häkchen wirkt nur', "Das Häkchen wirkt nur mit Stufe"),
    ("L3", ADM, '<legend>Freigaben in der Materialablage${S.info("Freigaben in der Materialablage", "Angelegt wird', "Angelegt wird eine Freigabe am Ordner (Bestand"),
    ("L4", ADM, '<summary>Verlauf (Materialablage)${S.info("Verlauf", "Änderungen an Stufe', "!Änderungen an Stufe, Häkchen „Prüfer“, Urkundennummer und Unterschrift (ohne Bild) –\n"),
    ("L6", ADM, 'dazu sagt.${S.info("SPF, DKIM, DMARC", "Kommt sie an', "!dazu sagt. Kommt sie an"),
    ("P1", PROFIL, '<h2>Profilbild{% call info("profilbild", "Profilbild") %}Es steht neben deinem Namen', '!<div class="help">Es steht neben deinem Namen'),
    ("P2", PROFIL, 'Erinnerungen zu meiner PSA per Mail{% call info("psa-mails", "Erinnerungen zu meiner PSA") %}Eine Mail am Morgen',
     '!<div class="help">Eine Mail am Morgen'),
]


def test_app_weit_bereitgestellt():
    common, css = lies("app/static/js/common.js"), lies("app/static/css/app.css")
    info = common[common.index("function info(thema, html) {"):common.index("/* Verhalten der Info-Symbole")]
    for stelle in ('const id = `info-${++infoZahl}`;', '<span class="info"><button type="button" class="info-knopf"',
                   'aria-label="Info zu ${esc(thema)}" aria-expanded="false"', 'aria-controls="${id}" aria-describedby="${id}"',
                   'aria-hidden="true" focusable="false"', '<span class="info-text" role="tooltip" id="${id}" hidden>${html}</span></span>'):
        assert stelle in info, stelle
    assert "return { esc, api, toast, dialog, confirm, fmtDate, fmtCoord, CAT, titel, info, overlayVerlauf," in common
    verhalten = common[common.index("function infoZeigen(w, an, fest) {"):common.index("/* Seitentitel im Reiter")]
    # Einmal je Seite am document (Delegation) – auch für später gezeichnete; Info in einem Dialog bleibt in dessen Inhalt.
    for stelle in ('document.addEventListener("click"', 'document.addEventListener("pointerover"', 'document.addEventListener("pointerout"',
                   'document.addEventListener("focusin"', 'document.addEventListener("focusout"', 'w.closest("dialog .dlg-body, dialog")',
                   'if (!k && w && e.target.closest(".info-text") && !e.target.closest("a[href]")) e.preventDefault();',
                   'if (w.closest("dialog")) { e.preventDefault(); e.stopPropagation(); }', "}, true);"):
        assert stelle in verhalten, stelle
    # Öffnet ein Dialog mit einem „i“ im Titel, bekommt das erste Bedienelement den Fokus, nicht das „i“.
    # Seit dem UI/UX-Audit (11.12.2026, SN-06) in dialogFokus (S.dialog ruft ihn), nur sichtbare Bedienelemente.
    dlg = common[common.index("function dialog(html, onOpen) {"):common.index("function confirm(")]
    assert '.find((el) => !el.closest(".info") && el.getClientRects().length);' in dlg
    for regel in (".info { position: relative; display: inline-block;", ".info-knopf { display: inline-flex;",
                  ".info-text { position: absolute; top: calc(100% + 6px);", ".info-text[hidden] { display: none; }",
                  ".info-absatz { display: block;",
                  "@media (pointer: coarse) {\n  .info-knopf { width: 44px; height: 44px; margin: -11px -8px -11px -6px; }"):
        assert regel in css, regel
    # Jedes Modul holt sich S.info (Strömipedia, Riegenkarten) bzw. ruft es direkt (Leitstelle, Ankerplätze). Die
    # Materialablage (material.js, freigaben.js, material.css ohne eigene Umsetzung): seit dem Umbau C1
    # test_regeln_quelltext.py::test_bausteine_der_plattform.
    for datei in (WIKI, RK):
        assert "const { esc, api, toast, dialog, fmtDate, info } = S;" in lies(datei), datei
    print("App-weit bereitgestellt bestanden.")


def test_makro_wie_skript():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = make_app(tmp)
        with app.app_context():
            t = app.jinja_env.from_string('{% from "_makros.html" import info %}{% call info("probe", "Probe <x>") %}'
                                          'Text mit <a href="/x">Link</a>{% endcall %}')
            html = t.render()
    assert html.startswith('<span class="info"><button type="button" class="info-knopf" aria-label="Info zu Probe &lt;x&gt;" '
                           'aria-expanded="false"\n  aria-controls="info-probe" aria-describedby="info-probe">'), html
    assert html.endswith('<span class="info-text" role="tooltip" id="info-probe" hidden>Text mit <a href="/x">Link</a></span></span>'), html
    # Dasselbe Bild wie im Skript (Kreis, Punkt, Strich).
    svg = re.search(r"<svg.*?</svg>", html, re.S).group(0)
    common = lies("app/static/js/common.js")
    assert re.sub(r"\s+", " ", svg) == re.sub(r"\s+", " ", re.search(r"<svg.*?</svg>", common, re.S).group(0))
    print("Makro wie Skript bestanden.")


def test_alle_stellen():
    texte = {d: lies(d) for d in {s[1] for s in STELLEN}}
    # R9 (ISC-Anleitung), W3 („Lesen einschränken“) und L5 (Herkunft der Einstellungen) stehen seit UI/UX vor dem Merge C8
    # wieder als sichtbarer Satz da – geprüft in test_module_uiux_u3.py. M19 und M21 entfielen am 04.11.2026 mit der
    # Prüfanleitung aus der Strömipedia, W5 („Abschnitt einbinden“) am 13.11.2026 mit den synchronisierten Abschnitten.
    assert len(STELLEN) == 20
    # Der alte Satz steht nicht mehr als Hilfezeile da (class="help"/"notice" mit dem Satz) – er ist ins „i“ gewandert;
    # mit „!“ davor: dieses Stück (Markup oder Satzfolge von früher) darf gar nicht mehr vorkommen.
    for nr, datei, neu, alt in STELLEN:
        assert neu in texte[datei], (nr, neu)
        if alt.startswith("!"):
            assert alt[1:] not in texte[datei], (nr, "Erklärsatz steht noch da", alt)
        else:
            assert alt in texte[datei], (nr, "Satz fehlt in der Info", alt)
            assert not re.search(r'class="(?:help|notice)[^"]*">[^<]{0,40}?' + re.escape(alt[:50]), texte[datei]), (nr, alt)
    print("Alle Stellen außerhalb der Materialablage bestanden.")


def test_sichtbar_geblieben():
    """Was nach der Regel sichtbar bleibt: Datenschutz, Folge der Aktion, Rechtsfolge, Sperrgrund."""
    adm, karte = lies(ADM), lies(MAP)
    # Die Materialablage (Datenschutz im Jahresbericht, benutzte Formularversion, Rückruf, Anleitung in der Prüfung,
    # Personen im Bestandsimport) zeigt seit dem Umbau C1 test_mat_oberflaeche_browser.py (Abschnitt 17) bzw.
    # test_mat_bestand_browser.py am Bildschirm.
    assert '<p class="help">Alle mit Zugang zu den Ankerplätzen können es sehen.</p>' in karte   # berichtigt 01.11.2026
    assert '<p class="help">Verschickt eine Probemail über den eingerichteten Mailserver und zeigt, was er\n        dazu sagt.' in adm
    assert "Name und Kontaktdaten sind für alle anderen Angemeldeten sichtbar" in lies(PROFIL)   # neutral seit 08.12.2026
    print("Sichtbar geblieben bestanden.")


def test_marken_je_liste():
    rk, html = lies(RK), lies(ADMIN_HTML)
    # Riegenkarten: „eingefroren“ – title je Zeile bleibt, ein „i“ an „Teilnehmende“ und „Bewertung“. Seit Plan Phase 5d
    # eine graue Plakette „eingefroren“ statt des Schlosses 🔒; an „Bewertung“ steht die Legende (bewertungInfo) mit NP,
    # „Vorauss. offen“ und „eingefroren“.
    assert '<span class="badge grey frost" title="${esc(EINGEFROREN)}">eingefroren</span>' in rk
    assert 'const EINGEFROREN_INFO = `„eingefroren“ am Namen: ${esc(EINGEFROREN)}`;' in rk
    assert 'const eingefrorenInfo = (tns) => (tns.some((t) => t.eingefroren) ? info("eingefroren", `${EINGEFROREN_INFO}${mehrDazu("eingefroren")}`) : "");' in rk   # ohne Emoji (UI/UX D14)
    assert '<h2>Teilnehmende${eingefrorenInfo(tns)}</h2>' in rk and '<h2>Bewertung${bewertungInfo(tns)}</h2>' in rk
    assert 'title="Lehrgangsleitung: darf' not in rk                                           # R1: das title je Zeile entfällt
    # Prüfung: Das „i“ „kritisch“ an den Befunden ist mit der Funktion am 03.11.2026 entfallen – test_regeln_quelltext.py::
    # test_kein_rest_von_kritisch.
    # Leitstelle: Marken der Nutzerliste seit dem Auftrag „letzte offene Punkte“ (Nutzer: „i“ und Box redundant) in der
    # Box „Hilfe: Rechte je Modul“ statt im „i“ am Seitentitel; das title je Marke bleibt.
    assert 'data-titel-info="nutzer"' not in html and 'info("nutzerliste"' not in html
    html = html[html.index("<summary>Hilfe: Rechte je Modul</summary>"):html.index("</details>", html.index("Hilfe: Rechte je Modul"))]
    for marke in ("„Prüfer – Urkundennummer fehlt“", "„wirkt nicht – kein Zugang“", "„ohne Namen – kein Zugang“", "„n Freigaben“"):
        assert marke in html, marke
    assert "titelInfo" not in lies(ADM)                        # die Überschrift heißt immer „Leitstelle“ (UI/UX C5)
    assert 'title="Ohne Stufe Mitglied oder Verwaltung in der Materialablage wirken Häkchen und Freigaben nicht."' in lies(ADM)
    print("Marken je Liste bestanden.")


def test_vorlagen_gerendert():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = make_app(tmp)
        c = app.test_client()
        assert c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        leit = c.get("/leitstelle").get_data(as_text=True)
        assert 'Info zu Nutzerverwaltung' not in leit and 'info-nutzerliste' not in leit
        # Seit UI/UX vor dem Merge C8 steht die Herkunft der Einstellungen als Satz da – kein „i“ mehr am Titel.
        assert 'data-titel-info' not in leit and 'id="info-einstellungen"' not in leit
        assert leit.count('class="info-knopf"') == 0
        hilfe = leit[leit.index("Hilfe: Rechte je Modul"):leit.index("</details>", leit.index("Hilfe: Rechte je Modul"))]
        assert "Marken in der Spalte „Materialablage“:" in hilfe and "„Prüfer – Urkundennummer fehlt“" in hilfe
        profil = c.get("/profil").get_data(as_text=True)
        assert 'aria-label="Info zu Profilbild"' in profil and 'id="info-profilbild" hidden>Es steht neben deinem Namen' in profil
        wiki = c.get("/stroemipedia").get_data(as_text=True)
        # Seit dem Auftrag „letzte offene Punkte“: Import der obersten Ebene im Menü „⋯“ über dem Baum (title nennt ihn).
        assert 'id="btn-baum-mehr"' in wiki and 'title="Papierkorb, Seiten aus ZIP importieren"><svg class="sym" aria-hidden="true" focusable="false"><use href="#sym-mehr"></use></svg></button>' in wiki
        # Am Finger sind die Einträge des „⋯“-Menüs im Seitenbaum (mit dem Import) 44 px hoch.
        css = lies("app/static/css/app.css")
        # Seit UI/UX D4 im gemeinsamen Menübaustein (app.css).
        assert ".menue-schwebend, .tree-menu) > :is(a, button) { min-height: 44px; }" in css
        # Ohne Wiki-Verwaltung kein Knopf „Importieren“ (der Server lehnt den Import ohnehin ab).
        r = c.post("/api/admin/users", json={"email": "mitglied-info@example.org", "name": "Mitglied Platzhalter",
                                             "password": "geheim123", "rechte": {"wiki": 2}})   # Redakteur
        assert r.status_code in (200, 201), r.json
        m = app.test_client()
        assert m.post("/api/auth/login", json={"email": "mitglied-info@example.org", "password": "geheim123"}).status_code == 200
        mw = m.get("/stroemipedia").get_data(as_text=True)
        # Ohne Wiki-Verwaltung (Redakteur) nur der Papierkorb – als Knopf, kein Menü „⋯“ (Nutzer 27.10.2026).
        assert 'id="btn-baum-mehr"' not in mw and 'id="btn-papierkorb" type="button">Papierkorb</button>' in mw
        assert "Seiten aus ZIP importieren" not in mw
    print("Vorlagen gerendert bestanden.")


if __name__ == "__main__":
    test_app_weit_bereitgestellt()
    test_makro_wie_skript()
    test_alle_stellen()
    test_sichtbar_geblieben()
    test_marken_je_liste()
    test_vorlagen_gerendert()
