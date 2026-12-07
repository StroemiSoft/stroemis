"""Startseite und „Seite nicht gefunden“ im Browser (Critique und Audit vom 04.12.2026, Phase 2 Paket B: F2, F4, F8, F10).
python tests/test_start_browser.py  oder  pytest tests/test_start_browser.py

Geprüft in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium, als Redakteur der
Strömipedia, Ankerplätze und Riegenkarten: „Zu erledigen“ steht oben, dringendes zuerst (rot), das Modul unter der Zeile
nur bei mehreren Modulen (seit Plan Phase 5d, F49 – hier eins); Kacheln nur für Module mit weiteren Zahlen (mit
Beschreibung), die übrigen kompakt als Link mit Beschreibung, die Strömipedia ohne Kachel (F48);
„Zuletzt besucht“ einzeilig mit „…“ und vollem Titel im title, Modul und Zeit ganz sichtbar; die 404-Seite mit Suchfeld
und „Zuletzt besucht“. Am Rechner (1280 px, Maus) und am Telefon (360 px, Touch: Tippflächen gemessen, mindestens
44 px); keine Konsolenfehler, kein seitliches Rollen. Ohne Chromium übersprungen. Alle Inhalte sind Platzhalter."""
import os
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen  # noqa: E402

LANG = "Platzhalter mit einem sehr langen Titel, der in keiner Zeile der Liste auf der Startseite Platz findet"

ZU_ERLEDIGEN = """(() => [...document.querySelectorAll('.start-erledigen .start-zeile')].map((a) => ({
  zahl: a.querySelector('strong').textContent, text: a.querySelector('span').firstChild.textContent.trim(),
  modul: (a.querySelector('.start-modul') || {}).textContent || null, dringend: a.classList.contains('dringend'),
  rot: getComputedStyle(a.querySelector('strong')).color })))()"""

TITEL = """(() => [...document.querySelectorAll('.start-liste li > a')].map((a) => {
  const t = a.querySelector('.start-titel'), m = a.querySelector('.start-meta'), r = a.getBoundingClientRect();
  return { title: t.title, abgeschnitten: t.scrollWidth > t.clientWidth, einzeilig: t.getClientRects().length === 1
      && t.getBoundingClientRect().height < 2 * parseFloat(getComputedStyle(t).lineHeight || 20),
    meta: m.textContent.trim(), metaGanz: m.scrollWidth <= m.clientWidth + 1 && m.getBoundingClientRect().right <= r.right + 1 };
}))()"""

TIPPFLAECHEN = """(() => [...document.querySelectorAll('.start-zeile, .start-kompakt > a, .start-liste li > a, .start-kachel h2 a')]
  .filter((e) => e.getClientRects().length).map((e) => {
    const r = e.getBoundingClientRect();
    if (r.top < 0 || r.bottom > innerHeight) e.scrollIntoView({ block: 'center' });
    const q = e.getBoundingClientRect(), t = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2);
    return { was: e.className || e.textContent.trim().slice(0, 30), hoehe: Math.round(q.height),
             trifft: Boolean(t && (t === e || e.contains(t))) };
  }))()"""


def _daten(u):
    """Ein laufender Lehrgang mit dem Redakteur als Leitung: eine Leistung, zwei Teilnehmende – einer mangelhaft (offener
    Mangel), einer ohne Abnahme. Dazu eine Seite mit langem Titel, die der Redakteur geöffnet hat. Keine Alben und kein
    Bestand – Ankerplätze und Materialablage (das Konto bekommt dort die Stufe Mitglied) stehen kompakt."""
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Platzhalter Lehrgang Start", "status": "laufend",
                                                       "ausbilder": [{"user_id": u.ids["redakteur"], "funktion": "Leitung",
                                                                      "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": "Platzhalter Leistung"})
    assert r.status_code == 201, r.get_json()
    pl = r.json["leistung"]["id"]
    tn = []
    for name in ("Platzhalter Eins", "Platzhalter Zwei"):
        r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"name": name, "vorname": "P"})
        assert r.status_code == 201, r.get_json()
        tn.append(r.json["teilnehmer"]["id"])
    r = u.adm.post(f"/api/pruefungen/teilnehmer/{tn[0]}/leistungen/{pl}/versuche",
                   json={"ergebnis": "mangelhaft", "kommentar": "Platzhalter", "nachpruefung": False})
    assert r.status_code == 201, r.get_json()
    r = u.adm.post("/api/wiki/pages", json={"title": LANG, "content": "Platzhalter", "parent_id": None})
    assert r.status_code == 201, r.get_json()
    red = u._anmelden(mail("redakteur"), PASSWORT)
    assert red.get(f"/api/wiki/pages/{r.json['page']['slug']}").status_code == 200
    return lid


def _pruefen(u, breite, hoehe, touch):
    s = u.seite("redakteur", breite, hoehe, touch=touch)
    wo = f"{breite} px{' Touch' if touch else ''}"
    try:
        s.oeffnen("/", warten=1.0)
        assert s.warte("!!document.querySelector('.start-erledigen, .start-erledigt')"), wo
        s.ruhe(1.0)
        z = s.js(ZU_ERLEDIGEN)
        # Beide Zeilen aus einem Modul: ohne Modulnamen darunter (Plan Phase 5d, F49).
        assert [(x["zahl"], x["text"], x["modul"], x["dringend"]) for x in z] == [
            ("1", "offener Mangel", None, True),
            ("1", "Leistung noch nicht abgenommen", None, False)], (wo, z)
        assert z[0]["rot"] != z[1]["rot"], (wo, z)
        # „Zu erledigen“ steht vor allem anderen, darunter alle Module in einer Liste – in der Reihenfolge der Kopfleiste
        # (Phase 6, F27; vorher erst die Kacheln, dann die kompakten).
        reihe = s.js("[...document.querySelector('#start-inhalt').children].map((e) => e.className)")
        assert reihe[0] == "start-erledigen" and reihe[1] == "start-kacheln" and reihe[2] == "start-listen", (wo, reihe)
        module = s.js("[...document.querySelectorAll('.start-kacheln > li')].map((li) => li.className || 'kachel')")
        assert module == ["start-kompakt", "kachel", "start-kompakt"], (wo, module)        # Strömipedia ohne Kachel (F48)
        # Bündig (Nutzer 04.12.2026): Die Modulreihe ist so breit wie „Zu erledigen“; am Rechner alle vier in einer Reihe,
        # gleich hoch, die Zahlen der Kacheln auf einer Höhe.
        lage = s.js("""(() => { const r = (e) => e.getBoundingClientRect(), e = r(document.querySelector('.start-erledigen')),
          k = r(document.querySelector('.start-kacheln')), li = [...document.querySelectorAll('.start-kacheln > li')].map(r),
          z = [...document.querySelectorAll('.start-kachel .start-zeile strong')].map((x) => Math.round(r(x).bottom));
          return { links: Math.round(k.left - e.left), rechts: Math.round(k.right - e.right), oben: li.map((x) => Math.round(x.top)),
                   hoehe: li.map((x) => Math.round(x.height)), zahlen: z }; })()""")
        assert lage["links"] == 0 and lage["rechts"] == 0, (wo, lage)
        if not touch:
            assert len(set(lage["oben"])) == 1 and len(set(lage["hoehe"])) == 1, (wo, lage)
            assert len(set(lage["zahlen"])) == 1, (wo, lage)
        kacheln = s.js("[...document.querySelectorAll('.start-kachel')].map((k) => [k.querySelector('h2').textContent,"
                       " k.querySelector('.start-beschreibung').textContent,"
                       " [...k.querySelectorAll('.start-zeile')].map((a) => a.textContent.replace(/\\s+/g, ' ').trim())])")
        assert kacheln == [["Riegenkarten", "Lehrgänge, Kataloge und Prüfungen abnehmen", ["1 laufender Lehrgang"]]], (wo, kacheln)
        kompakt = s.js("[...document.querySelectorAll('.start-kompakt > a')].map((a) => [a.getAttribute('href'),"
                       " a.querySelector('.start-modulname').textContent, a.querySelector('.start-beschreibung').textContent])")
        assert kompakt == [["/ankerplaetze", "Ankerplätze", "Übungsobjekte und Übungsgewässer auf der Karte"],
                           ["/materialablage", "Materialablage", "Ausrüstungsbestand und Prüfnachweise"]], (wo, kompakt)
        # „Zuletzt besucht“: der lange Titel einzeilig mit „…“, voll im title, Modul und Zeit ganz sichtbar.
        t = s.js(TITEL)
        lang = [x for x in t if x["title"] == LANG]
        assert len(lang) >= 2, (wo, t)                       # in „Zuletzt besucht“ und in „Neu und geändert“
        for x in lang:
            assert x["abgeschnitten"] and x["einzeilig"] and x["metaGanz"], (wo, x)
            assert x["meta"].startswith("Strömipedia · "), (wo, x)
        assert s.js("getComputedStyle(document.querySelector('.start-titel')).textOverflow") == "ellipsis"
        assert s.js("document.documentElement.scrollWidth <= innerWidth"), f"{wo}: seitliches Rollen"
        if touch:
            for f in s.js(TIPPFLAECHEN):
                assert f["hoehe"] >= 44 and f["trifft"], (wo, f)
        # Seite nicht gefunden: Suchfeld zur Strömipedia und „Zuletzt besucht“ mit dem langen Titel.
        s.oeffnen("/gibt-es-nicht", warten=0.8)
        assert s.js("document.querySelector('h1').textContent") == "Seite nicht gefunden"
        assert s.js("document.querySelector('form.fehler-suche').getAttribute('action')") == "/stroemipedia"
        t = s.js(TITEL)
        assert [x["title"] for x in t] == [LANG] and t[0]["einzeilig"] and t[0]["metaGanz"], (wo, t)
        assert s.js("document.documentElement.scrollWidth <= innerWidth"), f"{wo}: seitliches Rollen (404)"
        if touch:
            for f in s.js(TIPPFLAECHEN):
                assert f["hoehe"] >= 44 and f["trifft"], (wo, "404", f)
            h = s.js("Math.round(document.querySelector('form.fehler-suche button').getBoundingClientRect().height)")
            assert h >= 44, (wo, "Suchen", h)
        s.sammeln()
        # Die 404 der Seite selbst meldet Chromium im Protokoll – gewollt; sonst kein Fehler.
        fehler = [f for f in s.fehler if not f.endswith("/gibt-es-nicht")]
        assert not fehler, (wo, fehler)
    finally:
        s.schliessen()


def test_start_browser():
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        _daten(u)
        _pruefen(u, 1280, 900, touch=False)
        _pruefen(u, 360, 740, touch=True)


if __name__ == "__main__":
    test_start_browser()
    print("ok")
