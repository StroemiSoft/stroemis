"""Hilfe für die Browser-Tests des UI/UX-Audits, Abschnitt GL (Grundlage Layout, 11.12.2026) – selbst kein Test (kein
„test_“ im Namen). Genutzt von tests/test_ux_gl_*.py:

    from ux_gl_hilfe import Umgebung, daten, kasten, uebersprungen
    with Umgebung() as u:
        d = daten(u)                       # Lehrgang, Strömipedia-Seiten, Ordner der Materialablage – alles Platzhalter
        s = u.seite("redakteur", 360, 740, touch=True, angebot=False)
        s.oeffnen(f"/riegenkarten/{d['lehrgang']}")
        r = kasten(s, ".pfad-zurueck a")   # {x, y, b, h, rechts, unten} oder None (nicht zu sehen)

Server und Chromium kommen aus tests/einfuehrung_browser.py (Server im Faden, eigener Datenordner, Konten je Rolle)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen  # noqa: F401

# Ein Kasten in Seitenkoordinaten des Fensters – None, wenn das Element fehlt oder nicht zu sehen ist.
_KASTEN = """(() => {{ const e = document.querySelector({sel!r}); if (!e || !e.getClientRects().length) return null;
  const r = e.getBoundingClientRect(); if (!r.width || !r.height) return null;
  return {{ x: Math.round(r.left), y: Math.round(r.top), b: Math.round(r.width), h: Math.round(r.height),
           rechts: Math.round(r.right), unten: Math.round(r.bottom) }}; }})()"""


def kasten(s, sel):
    return s.js(_KASTEN.format(sel=sel))


def stil(s, sel, eigenschaft, pseudo=None):
    """Ein berechneter Stil (getComputedStyle) – None, wenn das Element fehlt."""
    p = f", {pseudo!r}" if pseudo else ""
    return s.js(f"(() => {{ const e = document.querySelector({sel!r}); return e ? getComputedStyle(e{p}).{eigenschaft} : null; }})()")


def rollt_seitwaerts(s):
    return s.js("document.documentElement.scrollWidth > document.documentElement.clientWidth")


def abmelden(s):
    """Die Seite ohne Anmeldung (Cookies weg) – für Anmeldung und Fehlerseiten."""
    s.b.rufen("Network.clearBrowserCookies")


def daten(u):
    """Platzhalterdaten für alle GL-Tests:
    - Lehrgang (Redakteur leitet) mit einer Leistung, zwei Teilnehmenden, einer mangelhaften Bewertung mit Nachprüfung
      (offener Mangel → Marken in Mängelübersicht und Druck) und einer bestandenen;
    - Strömipedia: „Platzhalter-Oberseite“ mit der Unterseite „Platzhalter-Unterseite“ (Verwaltung legt an);
    - Materialablage: ein Standort unter der Gliederung der Umgebung (Freigabe des Materialwarts)."""
    r = u.adm.post("/api/pruefungen/lehrgaenge", json={"titel": "Platzhalter-Lehrgang GL", "status": "laufend",
                                                       "ausbilder": [{"user_id": u.ids["redakteur"], "funktion": "Leitung",
                                                                      "ist_leitung": True}]})
    assert r.status_code == 201, r.get_json()
    lid = r.json["lehrgang"]["id"]
    r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/leistungen", json={"bezeichnung": "Platzhalter-Leistung"})
    assert r.status_code == 201, r.get_json()
    pl = r.json["leistung"]["id"]
    tn = []
    for name in ("Platzhalter Eins", "Platzhalter Zwei"):
        r = u.adm.post(f"/api/pruefungen/lehrgaenge/{lid}/teilnehmer", json={"name": name, "vorname": "P"})
        assert r.status_code == 201, r.get_json()
        tn.append(r.json["teilnehmer"]["id"])
    r = u.adm.post(f"/api/pruefungen/teilnehmer/{tn[0]}/leistungen/{pl}/versuche",
                   json={"ergebnis": "mangelhaft", "kommentar": "Platzhalter", "nachpruefung": True})
    assert r.status_code == 201, r.get_json()
    r = u.adm.post(f"/api/pruefungen/teilnehmer/{tn[1]}/leistungen/{pl}/versuche", json={"ergebnis": "bestanden"})
    assert r.status_code == 201, r.get_json()
    r = u.adm.post("/api/wiki/pages", json={"title": "Platzhalter-Oberseite", "content": "Platzhalter", "parent_id": None})
    assert r.status_code == 201, r.get_json()
    ober = r.json["page"]
    r = u.adm.post("/api/wiki/pages", json={"title": "Platzhalter-Unterseite", "content": "Platzhalter",
                                            "parent_id": ober["id"]})
    assert r.status_code == 201, r.get_json()
    unter = r.json["page"]
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    r = u.adm.post("/api/material/ordner", json={"name": "Platzhalter-Standort", "kind": "standort", "parent_id": gid})
    assert r.status_code == 201, r.get_json()
    return {"lehrgang": lid, "teilnehmer": tn, "ober": ober["slug"], "unter": unter["slug"], "gliederung": gid,
            "standort": r.json["ordner"]["id"]}
