"""Maßnahmenplan nach Critique und Audit vom 04.12.2026, Schlussphase „Feinschliff“:
python tests/test_plan_p5_polish.py  oder  pytest tests/test_plan_p5_polish.py

1  Strömipedia „Duplizieren“: Ist die erste Zeile die Titelzeile „# X“, heißt sie in der Kopie „# X (Kopie)“ wie der Titel
   (vorher zwei Überschriften, und der Editor nannte die Kopie beim ersten Speichern still wieder „X“). Auszeichnungen und
   schließende Rauten bleiben; eine andere erste Zeile bleibt, wie sie ist.
2  Riegenkarten: Alternativtext und Titel der Bilder eines Versuchs „Bild n von m“ bzw. „Video n von m“ – nie der
   Dateiname (wie bildAlt der Ankerplätze); ebenso der Name des ✕ und die Großansicht.
3  Materialablage: Fließtext ohne Kasten (.help, p.small, p.muted, Fußsätze des Jahresberichts, Grund eines ausgegrauten
   Knopfs, Zeile der Recherche) höchstens etwa 70 Zeichen je Zeile (--zeilenbreite) – gemessen bei 1280 px, „vorher“ mit
   der alten Regel (100ch) als Stilblatt darübergelegt. Hinweiskästen bleiben über die ganze Breite.
4  Ordner am Telefon: „alle auswählen“ und „Sortieren nach“ in EINER Zeile über den Karten (wie „Filter“ auf „Prüfungen“);
   die Auswahl bleibt dabei lesbar breit – auch auf „Prüfungen“ nach einer Sortierung (vorher 24 px).
5  Führung (einfuehrung.js, leisteBei): Eine klebende Tabellenzelle (erste Spalte) zählt nicht als Leiste; eine echte
   klebende Leiste weiter.
6  Übung Materialablage: Am Telefon nennt der Schritt „Prüfdurchgang anlegen“ das Menü „Mehr“ statt „Prüfdurchgänge“.
Die Punkte 3, 4 und 6 (Materialablage) stehen seit Dezember 2026 in test_mat_oberflaeche_listen_browser.py (zeilenbreite,
kartenkopf, uebung_text), die Regeln zu 3 in test_regeln_quelltext.py::test_eine_zeilenbreite_fuer_hilfetexte.
Aus dem Durchgang: Startseite „Zu erledigen“ mit rechtsbündiger Zahlenspalte wie die Kacheln (--ziffern); im Prüfdurchgang am
   Telefon trennt ein zu langes Wort der Zahlenkacheln (hyphens); im Panel der Karte steht kein „·“ allein am Zeilenende.

Browser: Chromium über tests/einfuehrung_browser.Umgebung (1280 × 900 Maus, 360 × 780 Touch); keine Konsolenfehler, kein
waagerechter Bildlauf. Ohne Chromium „übersprungen“ mit rc 0. Alle Inhalte sind Platzhalter."""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = {"X-Requested-With": "XMLHttpRequest"}
API = "/api/material"


def lies(rel):
    with open(os.path.join(WURZEL, rel), encoding="utf-8") as fh:
        return fh.read()


# --- 1. Statisch -------------------------------------------------------------------------------------------------------

def test_statisch():
    # 2: ein Name für Alternativtext, Titel, ✕ und Großansicht – nie original_name.
    rk = lies("app/static/js/pruefungen.js")
    assert 'const medienName = (m, i, n) => `${m.kind === "video" ? "Video" : "Bild"} ${i + 1} von ${n}`;' in rk
    kacheln = rk[rk.index("function medienGridHtml("):rk.index("function openLightbox(")]
    # Titel und Alternativtext; das ✕ auf der Kachel ist seit Plan Phase 5d (F26) entfallen – gelöscht wird im Leuchtkasten.
    assert "original_name" not in kacheln and kacheln.count("medienName(m, i, medien.length)") == 2, kacheln
    gross = rk[rk.index("function renderLightbox("):]
    gross = gross[:gross.index("lb.tabIndex")]
    assert 'alt="${esc(medienName(m, i, medien.length))}"' in gross and 'alt="${esc(m.original_name' not in gross
    assert not re.search(r'(alt|title)="\$\{esc\(m\.original_name', rk)
    # 3, 4 und 6 (Materialablage) prüft seit Dezember 2026 test_mat_oberflaeche_listen_browser.py im Browser.
    # 5: Tabellenzellen sind keine Leisten.
    ef = lies("app/static/js/einfuehrung.js")
    assert 'if (klebt(n) && !n.matches("th, td")) return n.getBoundingClientRect().height <= window.innerHeight / 2 ? n : null;' in ef
    # Durchgang: „Zu erledigen“ mit derselben Zahlenspalte wie die Kacheln. Die Zahlkacheln im Prüfdurchgang (hier
    # getrennt) gibt es seit Plan Phase 5c (F3) nicht mehr – die Zahlen stehen nur an den Filtern.
    st = lies("app/static/js/start.js")
    assert st.count("${ziffernStil(") == 2 and '<ul class="start-zeilen">' not in st, "Zahlenspalte"
    app_css = lies("app/static/css/app.css")
    assert ".seitenfuss.im-panel .fuss-punkt { display: none; }" in app_css
    print("Statisch bestanden.")


# --- 2. Dienst: Duplizieren ---------------------------------------------------------------------------------------------

def test_kopie_inhalt():
    from app.api_wiki import _kopie_inhalt
    from app.wiki_import import titel_aus
    faelle = [
        ("# Platzhalter\n\nText", "Platzhalter", "# Platzhalter (Kopie)\n\nText"),
        ("\n\n# Platzhalter\nText", "Platzhalter", "\n\n# Platzhalter (Kopie)\nText"),
        ("# **Platzhalter** ##\n\nText", "Platzhalter", "# **Platzhalter** (Kopie) ##\n\nText"),
        ("# Platzhalter", "Platzhalter", "# Platzhalter (Kopie)"),
        ("#  platzhalter  \nText", "Platzhalter", "#  platzhalter (Kopie)  \nText"),
        # Bleibt: erste Zeile ist eine andere Überschrift, keine Überschrift, eine tiefere Überschrift, leer.
        ("# Anderer Titel\n\nText", "Platzhalter", "# Anderer Titel\n\nText"),
        ("Text ohne Titelzeile\n# Platzhalter", "Platzhalter", "Text ohne Titelzeile\n# Platzhalter"),
        ("## Platzhalter\n\nText", "Platzhalter", "## Platzhalter\n\nText"),
        ("", "Platzhalter", ""),
        (None, "Platzhalter", ""),
    ]
    for inhalt, titel, soll in faelle:
        assert _kopie_inhalt(inhalt, titel) == soll, (inhalt, _kopie_inhalt(inhalt, titel))
    # Die neue Titelzeile ergibt genau den Titel der Kopie – der Editor benennt sie nicht mehr um.
    for inhalt, titel, _ in faelle[:5]:
        assert titel_aus(_kopie_inhalt(inhalt, titel).lstrip("\n")).casefold() == f"{titel} (Kopie)".casefold()
    print("Inhalt der Kopie bestanden.")


def test_duplizieren():
    from test_material import make_app
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(tmp)
        c = app.test_client()
        assert c.post("/api/auth/login", json={"email": "admin@example.org", "password": "geheim123"}).status_code == 200
        r = c.post("/api/wiki/pages", json={"title": "Platzhalter-Seite", "content": "# Platzhalter-Seite\n\nPlatzhaltertext."})
        assert r.status_code == 201, r.get_json()
        orig = r.json["page"]
        r = c.post(f"/api/wiki/pages/{orig['id']}/duplicate", json={})
        assert r.status_code == 201, r.get_json()
        kopie = c.get(f"/api/wiki/pages/{r.json['page']['slug']}").json["page"]
        assert kopie["title"] == "Platzhalter-Seite (Kopie)", kopie["title"]
        assert kopie["content"] == "# Platzhalter-Seite (Kopie)\n\nPlatzhaltertext.", kopie["content"]
        # Auch die erste Fassung im Verlauf trägt die neue Titelzeile; das Original bleibt unverändert.
        fassungen = c.get(f"/api/wiki/pages/{kopie['id']}/revisions").json["revisions"]
        assert len(fassungen) == 1, fassungen
        f = c.get(f"/api/wiki/revisions/{fassungen[0]['id']}").json["revision"]
        assert f["content"].startswith("# Platzhalter-Seite (Kopie)\n") and f["title"] == "Platzhalter-Seite (Kopie)", f
        assert c.get(f"/api/wiki/pages/{orig['slug']}").json["page"]["content"] == "# Platzhalter-Seite\n\nPlatzhaltertext."
        # Eine Kopie der Kopie: „(Kopie) (Kopie)“ in Titel und Titelzeile.
        r = c.post(f"/api/wiki/pages/{kopie['id']}/duplicate", json={})
        assert r.status_code == 201, r.get_json()
        k2 = c.get(f"/api/wiki/pages/{r.json['page']['slug']}").json["page"]
        assert k2["title"] == "Platzhalter-Seite (Kopie) (Kopie)" and k2["content"].startswith("# Platzhalter-Seite (Kopie) (Kopie)\n"), k2
    print("Duplizieren bestanden.")


# --- 3. Browser --------------------------------------------------------------------------------------------------------

def da(s, ausdruck, sek=10):
    return s.warte(f"!!({ausdruck})", sek)


def ohne_angebot(s):
    s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")


def waagerecht(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth")


def riegen_medien(u):
    """Ein Versuch mit zwei Bildern; im Bewertungsdialog und in der Großansicht „Bild n von 2“, nie der Dateiname."""
    from test_material import jpeg
    lid = u.sql("SELECT id FROM pruef_lehrgaenge WHERE titel = 'Übung Platzhalter'")[0]["id"]
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"name": "Platzhalter", "vorname": "Person"})
    assert r.status_code == 201, r.get_json()
    tid = r.json["teilnehmer"]["id"]
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": "Platzhalter-Leistung"})
    assert r.status_code == 201, r.get_json()
    leid = r.json["leistung"]["id"]
    r = u.adm.post(f"/api/pruefungen/teilnehmer/{tid}/leistungen/{leid}/versuche", json={"ergebnis": "bestanden", "kommentar": ""})
    assert r.status_code == 201, r.get_json()
    vid = r.json["versuch"]["id"]
    r = u.adm.post(f"/api/pruefungen/versuche/{vid}/medien", data={"files": [(jpeg(), "IMG_Platzhalter_1.jpg"), (jpeg(), "Platzhalter-2.jpg")]},
                   headers=H, content_type="multipart/form-data")
    assert r.status_code in (200, 201), r.get_json()
    s = u.seite("leitung", 1280, 900, False, angebot=False)
    try:
        s.oeffnen(f"/riegenkarten/{lid}#bewertung", warten=1.0)
        s.ruhe(1.0)
        ohne_angebot(s)
        zelle = f'[data-act=zelle][data-tid="{tid}"][data-lid="{leid}"]'
        assert da(s, f"document.querySelector('{zelle}')"), "Zelle"
        assert s.klick(zelle) is None
        assert da(s, "document.querySelectorAll('dialog[open] .medium img').length === 2"), "Medien im Dialog"
        kacheln = s.js("[...document.querySelectorAll('dialog[open] .medium')].map((b) => [b.title, b.querySelector('img').alt])")
        assert kacheln == [["Bild 1 von 2", "Bild 1 von 2"], ["Bild 2 von 2", "Bild 2 von 2"]], kacheln
        weg = s.js("[...document.querySelectorAll('dialog[open] .medium-weg')].map((b) => b.getAttribute('aria-label'))")
        assert weg in ([], ["Bild 1 von 2 löschen", "Bild 2 von 2 löschen"]), weg
        assert s.klick('dialog[open] .medium[data-i="1"]') is None
        assert da(s, "document.querySelector('#lightbox[open] .lb-img img')"), "Großansicht"
        gross = s.js("[document.querySelector('#lightbox .lb-img img').alt, document.querySelector('#lightbox .lb-side h2').textContent]")
        assert gross == ["Bild 2 von 2", "Bild 2 von 2"], gross
        alle = s.js("[...document.querySelectorAll('[alt], [title], [aria-label]')].map((e) => [e.getAttribute('alt'), e.getAttribute('title'), e.getAttribute('aria-label')].join('|')).join(' ')")
        assert "Platzhalter_1.jpg" not in alle and "Platzhalter-2.jpg" not in alle, alle
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


# Zeichen je Zeile (wie tests/test_plan_p4_rest.py) und die alten Regeln der Materialablage als Stilblatt.
# Ein Rahmen mit Tabelle, deren erste Spalte klebt (wie die Riegenkarten), darüber eine klebende Leiste; das Ziel steht in
# der ersten Spalte einer Zeile weiter unten.
AUFBAU = r"""(() => {
  document.querySelector('#p5-probe')?.remove();
  const d = document.createElement('div'); d.id = 'p5-probe';
  d.innerHTML = `<div id="p5-leiste" style="position: sticky; top: 0; height: 40px; background: #fff; z-index: 5">Leiste</div>
    <div style="overflow-x: auto"><table style="border-collapse: separate; width: 2000px"><tbody>${Array.from({ length: 40 }, (_, i) =>
      `<tr style="height: 40px"><th scope="row" style="position: sticky; left: 0; background: #fff; width: 200px">
        <button type="button" id="p5-z${i}" style="width: 180px">Platzhalter ${i}</button></th><td>Zelle</td></tr>`).join('')}</tbody></table></div>`;
  document.body.prepend(d);
  window.scrollTo(0, 0);
  document.querySelector('#p5-z20').scrollIntoView({ block: 'end' });
  return true; })()"""


def leiste(u):
    ef = lies("app/static/js/einfuehrung.js")
    quelle = ef[ef.index("  const klebt = (n) =>"):ef.index("  function freieFlaeche(el) {")]
    alt = quelle.replace('if (klebt(n) && !n.matches("th, td")) return', "if (klebt(n)) return")
    assert alt != quelle
    s = u.seite("mitglied", 1280, 900, False, angebot=False)
    try:
        s.oeffnen("/", warten=0.5)
        assert s.js(AUFBAU)
        probe = r"""((quelle) => { const leisteBei = new Function(quelle + '; return leisteBei;')();
          const ziel = document.querySelector('#p5-z20'), r = ziel.getBoundingClientRect(), x = r.left + r.width / 2;
          const oben = leisteBei(ziel, x, 1), mitte = leisteBei(ziel, x, 60);
          return [oben ? oben.id || oben.tagName : null, mitte ? mitte.id || mitte.tagName : null, r.top > 100]; })"""
        neu = s.js(f"({probe})({json.dumps(quelle)})")
        vorher = s.js(f"({probe})({json.dumps(alt)})")
        # Oben im Fenster liegt die klebende Leiste (eine Leiste), darunter klebende Zellen anderer Zeilen (keine Leiste).
        assert neu == ["p5-leiste", None, True], neu
        assert vorher == ["p5-leiste", "TH", True], vorher           # Gegenprobe: so fand das Ziel nie Platz
    finally:
        s.schliessen()


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        riegen_medien(u)
        print("2 Riegenkarten-Medien bestanden.")
        leiste(u)
        print("5 Leiste der Führung bestanden.")


if __name__ == "__main__":
    test_statisch()
    test_kopie_inhalt()
    test_duplizieren()
    test_browser()
    print(json.dumps({"ok": True}))
