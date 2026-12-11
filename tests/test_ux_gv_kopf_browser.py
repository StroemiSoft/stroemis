"""Kopfleiste und „Zum Inhalt“ im Browser (UI/UX-Audit 11.12.2026, Abschnitt GV: SN-02, SN-03, SN-04, SN-09, SN-10,
SN-13).
python tests/test_ux_gv_kopf_browser.py  oder  pytest tests/test_ux_gv_kopf_browser.py

Geprüft in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium:
  - Telefon (360 px, Touch), „Mehr“: vor „Profil“ steht ein Trenner (SN-13); ein Tipp auf einen Eintrag führt hin, und
    EIN Zurück führt auf die Seite davor (SN-02 – vorher zwei, weil der Schritt des Menüs im Verlauf blieb); ein Tipp
    neben das offene Menü schließt es nur, der Link darunter löst nicht aus (SN-09).
  - Rechner (1280 px, Maus), Profilmenü: ↓ öffnet bzw. geht auf den ersten Eintrag, Ende/Anfang auf den letzten/ersten,
    die Seite rollt dabei nicht (SN-03).
  - „Zum Inhalt“ und Tab: Das erste Bedienelement danach liegt im Hauptinhalt (nicht in der Seitenleiste der
    Strömipedia, SN-10) und unter der Kopfleiste, nicht dahinter (SN-04: Leitstelle, Lehrgang der Riegenkarten).
Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import os
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen

TAB, ENTER = ("Tab", "Tab", 9), ("Enter", "Enter", 13)
FOKUS = """(() => { const a = document.activeElement, r = a.getBoundingClientRect(),
  k = document.querySelector('.topbar, header'), aside = a.closest('aside');
  return { tag: a.tagName, text: (a.textContent || '').trim().slice(0, 40), imMain: !!a.closest('main'), inAside: !!aside,
           oben: Math.round(r.top), kopf: Math.round(k.getBoundingClientRect().bottom) }; })()"""


def _daten(u):
    """Eine Seite der Strömipedia (Baum links), ein Lehrgang, ein Konto mit Leitstelle."""
    r = u.adm.post("/api/wiki/pages", json={"title": "Platzhalter Kopfprobe", "content": "Platzhalter\n\n" * 40,
                                            "parent_id": None})
    assert r.status_code == 201, r.get_json()
    slug = r.json["page"]["slug"]
    r = u.adm.post("/api/admin/users", json={"email": mail("leitstelle"), "password": PASSWORT, "name": "Platzhalter Leitstelle",
                                             "rechte": {"verwaltung": 3, "wiki": 1, "karte": 1, "pruefungen": 3, "material": 1}})
    assert r.status_code == 201, r.get_json()
    lg = u.sql("SELECT id FROM pruef_lehrgaenge ORDER BY id LIMIT 1")
    return slug, lg[0]["id"]


def _sprung(s, pfad):
    """„Zum Inhalt“ von oben: Tab auf den Sprunglink, Enter, Tab – wo steht der Fokus?"""
    s.oeffnen(pfad, warten=1.0)
    s.js("scrollTo(0, 0); document.activeElement && document.activeElement.blur()")
    s.taste(*TAB)
    assert s.js("document.activeElement.classList.contains('sprunglink')"), (pfad, s.js(FOKUS))
    s.taste(*ENTER)
    s.b.warten(0.3)
    s.taste(*TAB)
    s.b.warten(0.3)
    return s.js(FOKUS)


def _telefon(u):
    s = u.seite("leitstelle", 360, 740, touch=True, angebot=False)
    try:
        s.oeffnen("/stroemipedia", warten=1.0)
        assert s.warte("!!document.querySelector('.nav-mehr-knopf') && document.querySelector('.nav-mehr-knopf').getClientRects().length")
        assert not s.klick(".nav-mehr-knopf")
        assert s.warte("!document.getElementById('nav-mehr-liste').hidden", 3)
        # SN-13: Trenner vor „Profil“ – die Einträge des Profilmenüs sind von den Modulen abgesetzt.
        t = s.js("""(() => { const hr = document.querySelector('#nav-mehr-liste .menue-trenner');
          return hr && { sichtbar: hr.getClientRects().length > 0, danach: hr.nextElementSibling.textContent.trim() }; })()""")
        assert t and t["sichtbar"] and t["danach"].startswith("Profil"), t
        # SN-02: über „Mehr“ zur Leitstelle, dann EIN Zurück.
        assert not s.klick("#nav-mehr-liste a[href='/leitstelle']")
        assert s.warte("location.pathname === '/leitstelle'"), s.js("location.href")
        s.b.warten(0.5)
        s.js("history.back()")
        assert s.warte("location.pathname === '/stroemipedia'", 5), s.js("location.href")
        # SN-09: Menü offen, Tipp auf einen Link im Inhalt daneben – schließt nur, keine Navigation.
        s.oeffnen("/stroemipedia", warten=1.0)
        assert not s.klick(".nav-mehr-knopf")
        assert s.warte("!document.getElementById('nav-mehr-liste').hidden", 3)
        ziel = s.js("""(() => { const l = document.getElementById('nav-mehr-liste').getBoundingClientRect();
          const a = [...document.querySelectorAll('main a[href]')].find((x) => { const r = x.getBoundingClientRect();
            return r.width && r.top > l.bottom + 10 && r.bottom < innerHeight; });
          if (!a) return null; a.dataset.probe = 'daneben'; return a.getAttribute('href'); })()""")
        assert ziel, "kein Link unter dem Menü"
        assert not s.klick("[data-probe=daneben]")
        s.b.warten(1.0)
        assert s.js("location.pathname") == "/stroemipedia", s.js("location.href")
        assert s.js("document.getElementById('nav-mehr-liste').hidden"), "Menü noch offen"
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def _rechner(u, slug, lid):
    s = u.seite("leitstelle", 1280, 800, touch=False, angebot=False)
    try:
        s.oeffnen("/stroemipedia", warten=1.0)
        # SN-03: Pfeiltasten im Profilmenü, die Seite rollt nicht.
        s.js("scrollTo(0, 0); document.getElementById('nav-profil-knopf').focus()")
        s.taste("ArrowDown", "ArrowDown", 40)
        assert s.warte("!document.getElementById('nav-profil-liste').hidden", 3)
        eintraege = s.js("[...document.querySelectorAll('#nav-profil-liste a, #nav-profil-liste button')]"
                         ".filter((e) => e.getClientRects().length).map((e) => e.textContent.trim())")
        assert len(eintraege) >= 2, eintraege
        assert s.js("document.activeElement.textContent.trim()") == eintraege[0]
        s.taste("End", "End", 35)
        assert s.js("document.activeElement.textContent.trim()") == eintraege[-1]
        s.taste("Home", "Home", 36)
        assert s.js("document.activeElement.textContent.trim()") == eintraege[0]
        s.taste("ArrowDown", "ArrowDown", 40)
        assert s.js("document.activeElement.textContent.trim()") == eintraege[1]
        assert s.js("scrollY") == 0
        s.taste("Escape", "Escape", 27)
        # SN-10: In der Strömipedia landet Tab nach „Zum Inhalt“ im Artikel, nicht im Seitenbaum.
        f = _sprung(s, f"/stroemipedia/{slug}")
        assert f["imMain"] and not f["inAside"], f
        # SN-04: Das Ziel liegt unter der Kopfleiste (Leitstelle: „Konto anlegen“; Lehrgang: „← Alle Lehrgänge“).
        for pfad in ("/leitstelle", f"/riegenkarten/{lid}"):
            f = _sprung(s, pfad)
            assert f["imMain"] and f["oben"] >= f["kopf"], (pfad, f)
        s.sammeln()
        assert not s.fehler, s.fehler
    finally:
        s.schliessen()


def test_ux_gv_kopf_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        slug, lid = _daten(u)
        _telefon(u)
        _rechner(u, slug, lid)


if __name__ == "__main__":
    test_ux_gv_kopf_browser()
    print("ok")
