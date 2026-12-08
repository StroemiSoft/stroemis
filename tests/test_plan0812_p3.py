"""Maßnahmenplan vom 08.12.2026, Phase 3 „Lebensdauer und Fälligkeit“ (Critique vom 08.12.2026, alle P1):
python tests/test_plan0812_p3.py  oder  pytest tests/test_plan0812_p3.py

F6   Listen: Lebensdauer als „66 % verbraucht“ mit kleinem Balken in den Farben des Felds der Artikelansicht
     (lebensdauer.farbe – Anthrazit, gelb vor der nächsten Fälligkeit, rot erreicht); die Artikelzeile trägt dafür
     „lebensdauer_farbe“. Unter dem Status (enge Tabelle, Karte) „Lebensdauer 66 % verbraucht“.
F19  Artikelkopf: nächste Prüfung und Lebensdauer kompakt unter der Seriennummer („Nächste Prüfung … · Lebensdauer …
     verbraucht“; neu „Eingangsprüfung ausstehend“, gesperrt „Freiprüfung ausstehend“, gelb „ablegereif am …“); die
     Stammdaten bleiben vollständig.
F25  „Als Nächstes zu prüfen“: gesperrt › überfällig › Lebensdauer erreicht › bald fällig › neu, in jeder Gruppe nach
     Fälligkeit (ohne Datum zuerst), dann Inventarnummer – auf dem Server (bestand.NAECHSTE, bestand.DRINGLICHKEIT).
F26  Startseite „Zu erledigen“: gesperrte Artikel zuerst, „Lebensdauer erreicht“ dahinter (beide dringend); die
     Eingangsprüfungen als eine Zeile „n Artikel ohne Eingangsprüfung“ mit „x von y geprüft“ und Balken.

Server-Teile mit dem Test-Client, dazu die Oberfläche in Chromium (echte App, Server im Faden; ohne Chromium
übersprungen) bei 1280 px mit Maus und 390 px am Finger, hell und dunkel. Alle Namen, Nummern und Daten sind
Platzhalter."""
import os
import re
import sys
import tempfile
from datetime import timedelta

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from test_material import _heute, gliederung, katalog_grund, neuer_artikel, umgebung  # noqa: E402
from test_material_ueberblick import ordner_neu, sperren, zustand  # noqa: E402


def lies(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def ok(r, code=200):
    assert r.status_code == code, (r.status_code, r.get_json())
    return r.get_json()


def bestand_aufbauen(c, p, app, ids, ablage):
    """Je Zustand Artikel in einem Ordner: zwei gesperrte, zwei überfällige (einer ohne Fälligkeit), Lebensdauer erreicht,
    bald fällig, zwei neue, einsatzbereit; dazu ein Gurt mit gelber Lebensdauer (Ablegedatum vor der nächsten Prüfung).
    c: Konto, das anlegt (Materialwart), p: Konto mit Prüferrecht (sperren). Liefert {Name: Kennung}."""
    h = _heute()

    def tag(n):
        return (h + timedelta(days=n)).isoformat()
    a = {}
    for name in ("neu_b", "neu_a"):                                                  # neu, Inventarnummer umgekehrt angelegt
        a[name] = neuer_artikel(c, ids["hms"], ablage)["id"]
    a["bald"] = neuer_artikel(c, ids["hms"], ablage)["id"]
    zustand(app, a["bald"], last_inspected_on=tag(-300), next_due_on=tag(10))
    a["ueber_spaet"] = neuer_artikel(c, ids["hms"], ablage)["id"]
    zustand(app, a["ueber_spaet"], last_inspected_on=tag(-400), next_due_on=tag(-3))
    a["ueber_frueh"] = neuer_artikel(c, ids["hms"], ablage)["id"]
    zustand(app, a["ueber_frueh"], last_inspected_on=tag(-500), next_due_on=tag(-40))
    a["ueber_ohne"] = neuer_artikel(c, ids["hms"], ablage)["id"]
    zustand(app, a["ueber_ohne"], last_inspected_on=tag(-400), next_due_on=None)
    a["ld_rot"] = neuer_artikel(c, ids["gurt"], ablage, manufactured_on=f"{h.year - 11}-01")["id"]
    a["bereit"] = neuer_artikel(c, ids["hms"], ablage)["id"]
    zustand(app, a["bereit"], last_inspected_on=tag(-30), next_due_on=tag(300))
    a["ld_gelb"] = neuer_artikel(c, ids["gurt"], ablage, manufactured_on=f"{h.year - 3}-01")["id"]
    zustand(app, a["ld_gelb"], last_inspected_on=tag(-30), next_due_on=tag(300), retire_by=tag(60))
    for name, grund in (("gesperrt_a", "rueckruf"), ("gesperrt_b", "verlust")):
        a[name] = neuer_artikel(c, ids["hms"], ablage)["id"]
        sperren(p, a[name], grund)
    return a


# --- F25 Reihenfolge ---------------------------------------------------------------------------------------------------

def test_f25_reihenfolge():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, p = k["wart"], k["pruefer"]
        gid, _ = gliederung(w, "OG Platzhalter Reihe")
        lager = ordner_neu(w, gid, "Platzhalter Lager")
        a = bestand_aufbauen(w, p, app, ids, lager)
        start = ok(w.get("/api/material/start"))
        reihe = [x["id"] for x in start["naechste"]]
        # Gesperrt zuerst (gleiche Fälligkeit: nach Inventarnummer), überfällig ohne Datum vor dem ältesten Datum, dann
        # Lebensdauer erreicht, bald fällig, zuletzt neu (nach Inventarnummer) – einsatzbereit und Gelb (einsatzbereit)
        # nicht.
        soll = [a["gesperrt_a"], a["gesperrt_b"], a["ueber_ohne"], a["ueber_frueh"], a["ueber_spaet"], a["ld_rot"],
                a["bald"], a["neu_b"], a["neu_a"]]
        assert reihe == soll, ([x["status"] for x in start["naechste"]], reihe, soll)
        assert [x["status"] for x in start["naechste"]] == ["gesperrt"] * 2 + ["ueberfaellig"] * 3 + [
            "lebensdauer", "bald_faellig", "neu", "neu"]
        assert start["faellig_gesamt"] == len(soll)
        # Höchstens zehn; die Zahl zählt alle.
        for _ in range(3):
            neuer_artikel(w, ids["hms"], lager)
        start = ok(w.get("/api/material/start"))
        assert len(start["naechste"]) == 10 and start["faellig_gesamt"] == len(soll) + 3
        assert [x["id"] for x in start["naechste"]][:7] == soll[:7]
        # „Zu prüfen“ (alles Fällige, ohne gesperrte) in derselben Reihenfolge; der Link der Übersicht holt die gesperrten
        # dazu – dieselbe Zahl.
        z = ok(w.get("/api/material/faellig"))
        assert [x["id"] for x in z["artikel"]][:6] == soll[2:8], z["artikel"]
        alle = ok(w.get("/api/material/faellig", query_string={"status": "gesperrt,ueberfaellig,lebensdauer,neu,bald_faellig"}))
        assert alle["gesamt"] == start["faellig_gesamt"] and [x["id"] for x in alle["artikel"]][:7] == soll[:7]
        with app.app_context():
            from app.material.services import bestand
            assert bestand.NAECHSTE == ("gesperrt",) + bestand.FAELLIG
            assert bestand.DRINGLICHKEIT == ("gesperrt", "ueberfaellig", "lebensdauer", "bald_faellig", "neu")
            assert set(bestand.DRINGLICHKEIT) == set(bestand.NAECHSTE)
    print("F25 Reihenfolge bestanden.")


# --- F6 Lebensdauer in Listen ------------------------------------------------------------------------------------------

def test_f6_liste():
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, p = k["wart"], k["pruefer"]
        gid, _ = gliederung(w, "OG Platzhalter Liste")
        lager = ordner_neu(w, gid, "Platzhalter Lager")
        a = bestand_aufbauen(w, p, app, ids, lager)
        zeilen = {x["id"]: x for x in ok(w.get(f"/api/material/ordner/{lager}"))["ordner"]["artikel"]}
        farbe = {n: (zeilen[i]["lebensdauer_proz"] is not None, zeilen[i]["lebensdauer_farbe"]) for n, i in a.items() if i in zeilen}
        assert farbe["ld_rot"] == (True, "rot") and farbe["ld_gelb"] == (True, "gelb"), farbe
        assert farbe["bereit"] == (False, None) and farbe["neu_a"] == (False, None), farbe            # Metall: keine
        with app.app_context():
            from app import db
            from app.material.services import lebensdauer
            i = dict(db.query("SELECT * FROM mat_item WHERE id = ?", (a["ld_gelb"],), one=True))
            assert zeilen[a["ld_gelb"]]["lebensdauer_farbe"] == lebensdauer.farbe(i)
        # Dieselbe Farbe wie das Feld der Artikelansicht.
        assert ok(w.get(f"/api/material/artikel/{a['ld_gelb']}"))["artikel"]["lebensdauer"]["farbe"] == "gelb"
        # Zu prüfen, Übersicht und Suche liefern sie auch.
        assert all("lebensdauer_farbe" in x for x in ok(w.get("/api/material/faellig"))["artikel"])
        assert all("lebensdauer_farbe" in x for x in ok(w.get("/api/material/start"))["naechste"])
    print("F6 Liste bestanden.")


# --- F26 Startseite ---------------------------------------------------------------------------------------------------

def test_f26_startseite():
    from app import start
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        w, p = k["wart"], k["pruefer"]
        gid, _ = gliederung(w, "OG Platzhalter Start")
        lager = ordner_neu(w, gid, "Platzhalter Lager")
        a = bestand_aufbauen(w, p, app, ids, lager)
        d = ok(w.get("/api/start"))
        mat = [z for z in d["zu_erledigen"] if z["modul"] == "material"]
        arten = [z["art"] for z in mat]
        assert arten == ["gesperrt", "ueberfaellig", "lebensdauer", "neu", "bald_faellig"], arten
        z = {x["art"]: x for x in mat}
        assert (z["gesperrt"]["zahl"], z["ueberfaellig"]["zahl"], z["lebensdauer"]["zahl"], z["neu"]["zahl"]) == (2, 3, 1, 2)
        assert z["gesperrt"]["dringend"] and z["lebensdauer"]["dringend"] and not z["neu"]["dringend"]
        assert z["gesperrt"]["href"] == "/materialablage/pruefungen?status=gesperrt#zu-pruefen"
        assert z["lebensdauer"]["href"] == "/materialablage/pruefungen?status=lebensdauer#zu-pruefen"
        # Fortschritt: alle außer ausgesonderten; geprüft = mit abgeschlossener Prüfung (hier: bald, drei überfällige,
        # einsatzbereit, gelb) – die beiden gesperrten und der rote Gurt sind nie geprüft, aber auch nicht „neu“.
        assert (z["neu"]["bestand"], z["neu"]["geprueft"]) == (len(a), 6), z["neu"]
        assert start.ZU_ERLEDIGEN[:3] == ("gesperrt", "ueberfaellig", "lebensdauer")
        assert {"gesperrt", "lebensdauer"} <= start.DRINGEND and "neu" not in start.DRINGEND
        # Eine fremde Gliederung zählt nicht mit (Fortschritt aus derselben Sicht wie die Zahlen).
        fremd, _ = gliederung(w, "OG Platzhalter Fremd", standard=False)
        x = neuer_artikel(k["adm"], ids["hms"], fremd)["id"]
        zustand(app, x, last_inspected_on=(_heute() - timedelta(days=5)).isoformat(),
                next_due_on=(_heute() + timedelta(days=300)).isoformat())
        z = {x["art"]: x for x in ok(w.get("/api/start"))["zu_erledigen"]}
        assert (z["neu"]["bestand"], z["neu"]["geprueft"]) == (len(a), 6), z["neu"]
        z = {x["art"]: x for x in ok(k["adm"].get("/api/start"))["zu_erledigen"]}
        assert (z["neu"]["bestand"], z["neu"]["geprueft"]) == (len(a) + 1, 7), z["neu"]
    print("F26 Startseite bestanden.")


# --- Statisch: Texte, Tokens, Übung ------------------------------------------------------------------------------------

def test_statisch():
    js = lies("app/material/static/material.js")
    assert "`${Number(a.lebensdauer_proz)}&nbsp;% verbraucht`" in js
    assert '`<span class="mat-ld-wort">Lebensdauer </span>${Number(a.lebensdauer_proz)}&nbsp;% verbraucht`' in js
    assert '<span class="mat-fortschritt mat-ld-balken" aria-hidden="true">' in js
    assert "Lebensdauer ${a.lebensdauer_proz} %" not in js                     # die Zahl ohne Richtung ist weg
    for text in ('"<strong>Eingangsprüfung ausstehend</strong>"', '"<strong>Freiprüfung ausstehend</strong>"',
                 "`<strong>ablegereif am ${esc(fmtTag(ld.ende))}</strong>`", '"Lebensdauer erreicht"',
                 "${kopfFaellig}"):
        assert text in js, text
    # Die Stammdaten behalten „Nächste Prüfung“ und „Lebensdauer“.
    assert '${zeile("Lebensdauer", ldText)}' in js and '${zeile("Nächste Prüfung", aus ?' in js
    assert 'const NAECHSTE = `gesperrt,${FAELLIG}`;' in js and '"alles Fällige und gesperrte"' in js
    st = lies("app/static/js/start.js")
    for text in ('gesperrt: ["Artikel gesperrt", "Artikel gesperrt"]', 'lebensdauer: ["Artikel am Ende der Lebensdauer",',
                 'neu: ["Artikel ohne Eingangsprüfung", "Artikel ohne Eingangsprüfung"]',
                 '${Number(z.geprueft)} von ${Number(z.bestand)} geprüft', '<span class="start-balken" aria-hidden="true">'):
        assert text in st, text
    # Neue Regeln nur mit Tokens, keine freien Farbwerte; Touch-Regeln bleiben unberührt.
    mat = lies("app/material/static/material.css")
    teil = mat[mat.index("/* Maßnahmenplan 08.12.2026, Phase 3, F6"):mat.index("/* Prüfformular: Systemfeld")]
    teil += mat[mat.index("/* Nächste Prüfung und Lebensdauer im Artikelkopf"):mat.index("/* „Art.-Nr. …“")]
    app_css = lies("app/static/css/app.css")
    teil += app_css[app_css.index("/* Fortschritt der Eingangsprüfungen"):app_css.index(".start-erledigt {")]
    ohne = re.sub(r"/\*.*?\*/", "", teil, flags=re.S)
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgba?\(", ohne), ohne
    assert ".mat-ld-mini .mat-ld-balken > span { background: var(--anthrazit); }" in mat
    assert mat.index(".mat-ld-mini .mat-ld-balken > span") < mat.index(".mat-ld-gelb .mat-ld-balken > span")
    # Die Übung liefert dieselben Felder und dieselbe Reihenfolge.
    ue = lies("app/static/js/uebung/material.js")
    assert 'const RANG = ["gesperrt", "ueberfaellig", "lebensdauer", "bald_faellig", "neu"];' in ue
    assert "lebensdauer_farbe: lebensdauerProz(z, a) === null ? null : lebensdauerFarbe(a)," in ue
    print("Statisch bestanden.")


# --- Oberfläche --------------------------------------------------------------------------------------------------------

KOPF = "(document.querySelector('.mat-kopf-faellig') || {}).innerText || ''"
LD = """(() => [...document.querySelectorAll('#mat-inhalt tr[data-id]')].map((tr) => {
  const sicht = (e) => e && e.getClientRects().length > 0;
  const zelle = tr.querySelector('td.mat-ld-spalte'), zusatz = tr.querySelector('.mat-ld-zusatz');
  const quelle = sicht(zelle) ? zelle : sicht(zusatz) ? zusatz : null;
  const fuell = quelle && quelle.querySelector('.mat-ld-balken > span');
  return { id: +tr.dataset.id, text: quelle ? quelle.innerText.replace(/\\s+/g, ' ').trim() : null,
           farbe: fuell ? getComputedStyle(fuell).backgroundColor : null,
           breite: fuell ? fuell.style.width : null };
}))()"""
ERLEDIGEN = """(() => [...document.querySelectorAll('.start-erledigen .start-zeile')].map((a) => {
  const r = a.getBoundingClientRect();
  if (r.top < 0 || r.bottom > innerHeight) a.scrollIntoView({ block: 'center' });
  const q = a.getBoundingClientRect(), t = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2);
  const f = a.querySelector('.start-fortschritt'), b = a.querySelector('.start-balken > span');
  return { text: a.innerText.replace(/\\s+/g, ' ').trim(), hoehe: Math.round(q.height), trifft: Boolean(t && a.contains(t)),
           fortschritt: f ? f.innerText.trim() : null, balken: b ? b.style.width : null,
           balkenFarbe: b ? getComputedStyle(b).backgroundColor : null };
}))()"""


def farbe_von(s, token):
    """Der berechnete Wert eines Tokens (als rgb(…)) im gerade gesetzten Schema."""
    return s.js(f"(() => {{ const e = document.createElement('i'); e.style.color = 'var({token})'; document.body.append(e);"
                f" const c = getComputedStyle(e).color; e.remove(); return c; }})()")


def test_browser():
    from einfuehrung_browser import PASSWORT, Umgebung, mail, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    from test_material import freigeben, unterschreiben
    with Umgebung() as u:
        ids = katalog_grund(u.adm)
        gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
        for recht in ("lesen", "pruefen"):
            freigeben(u.adm, gid, u.ids["pruefer"], recht)
        p = u._anmelden(mail("pruefer"), PASSWORT)
        unterschreiben(p)
        lager = ordner_neu(u.adm, gid, "Platzhalter Lager")
        a = bestand_aufbauen(u.adm, p, u.app, ids, lager)
        for schema in ("hell", "dunkel"):
            for breite, hoehe, touch in ((1280, 900, False), (390, 844, True)):
                wo = f"{breite} px {schema}{' Touch' if touch else ''}"
                s = u.seite("materialwart", breite, hoehe, touch=touch)
                try:
                    def oeffnen(pfad, warten_auf):
                        s.oeffnen(pfad, warten=1.0)
                        if schema == "dunkel":
                            s.js("document.documentElement.setAttribute('data-farbschema', 'dunkel'); true")
                        s.js("document.querySelectorAll('.einfuehrung-angebot').forEach((e) => e.remove()); true")
                        assert s.warte(warten_auf, sek=15), (wo, pfad)
                        s.ruhe(0.5)
                    # F26: Startseite.
                    oeffnen("/", "!!document.querySelector('.start-erledigen')")
                    z = s.js(ERLEDIGEN)
                    texte = [x["text"].split(" ", 1)[1] if " " in x["text"] else x["text"] for x in z]
                    assert texte[:3] == ["Artikel gesperrt", "Artikel überfällig", "Artikel am Ende der Lebensdauer"], (wo, z)
                    neu = next(x for x in z if x["text"].startswith("2 Artikel ohne Eingangsprüfung"))
                    assert neu["fortschritt"] == f"6 von {len(a)} geprüft", (wo, neu)
                    assert neu["balken"] == f"{100 * 6 / len(a):.1f}%" and neu["balkenFarbe"] == farbe_von(s, "--anthrazit"), (wo, neu)
                    if touch:
                        for x in z:
                            assert x["hoehe"] >= 44 and x["trifft"], (wo, x)
                    assert s.js("document.documentElement.scrollWidth <= innerWidth"), f"{wo}: seitliches Rollen (Start)"
                    # F6: Ordnerliste – Spalte bzw. Zeile unter dem Status mit Richtung und Balken.
                    oeffnen(f"/materialablage/ordner/{lager}", "!!document.querySelector('#mat-inhalt tr[data-id]')")
                    ld = {x["id"]: x for x in s.js(LD)}
                    wort = "" if breite > 820 else "Lebensdauer "
                    assert re.fullmatch(wort + r"\d+ % verbraucht", ld[a["ld_gelb"]]["text"] or ""), (wo, ld[a["ld_gelb"]])
                    assert ld[a["ld_rot"]]["text"] == wort + "100 % verbraucht" and ld[a["ld_rot"]]["breite"] == "100%", (wo, ld)
                    assert ld[a["ld_gelb"]]["farbe"] == farbe_von(s, "--status-warnung-ka"), (wo, ld[a["ld_gelb"]])
                    assert ld[a["ld_rot"]]["farbe"] == farbe_von(s, "--status-gesperrt"), (wo, ld[a["ld_rot"]])
                    assert ld[a["bereit"]]["text"] in ("–", None), (wo, ld[a["bereit"]])          # Metall: keine Lebensdauer
                    assert s.js("document.documentElement.scrollWidth <= innerWidth"), f"{wo}: seitliches Rollen (Ordner)"
                    # F25: Übersicht – gesperrt zuerst, der Link holt die gesperrten dazu.
                    oeffnen("/materialablage", "!!document.querySelector('.mat-nebeneinander tr[data-id]')")
                    reihe = s.js("[...document.querySelectorAll('.mat-nebeneinander tr[data-id]')].map((tr) => +tr.dataset.id)")
                    assert reihe[:3] == [a["gesperrt_a"], a["gesperrt_b"], a["ueber_ohne"]] and reihe[-2:] == [a["neu_b"], a["neu_a"]], (wo, reihe)
                    # F19: Artikelkopf.
                    for name, soll in (("neu_a", "Eingangsprüfung ausstehend"), ("gesperrt_a", "Freiprüfung ausstehend"),
                                       ("ueber_frueh", "Prüfung überfällig seit "), ("bereit", "Nächste Prüfung "),
                                       ("ld_gelb", "Nächste Prüfung "), ("ld_rot", "Eingangsprüfung ausstehend")):
                        oeffnen(f"/materialablage/artikel/{a[name]}", "!!document.querySelector('.mat-artikeltitel')")
                        kopf = re.sub(r"\s+", " ", s.js(KOPF)).replace(" ·", "").strip()
                        assert kopf.startswith(soll), (wo, name, kopf)
                        if name == "ld_gelb":
                            assert re.search(r"Lebensdauer \d+,\d % verbraucht ablegereif am \d\d\.\d\d\.\d{4}$", kopf), (wo, kopf)
                        if name == "ld_rot":
                            assert kopf.endswith("Lebensdauer erreicht"), (wo, kopf)
                        if name in ("bereit", "neu_a", "gesperrt_a"):
                            assert "Lebensdauer" not in kopf, (wo, kopf)
                        # Kopf über den Stammdaten; die Stammdaten behalten „Nächste Prüfung“.
                        assert s.js("[...document.querySelectorAll('.mat-daten dt')].some((d) => d.textContent === 'Nächste Prüfung')")
                        assert s.js("document.documentElement.scrollWidth <= innerWidth + 1"), f"{wo}: seitliches Rollen ({name})"
                    fehler = [f for f in s.b.fehler() if "favicon" not in f]
                    assert not fehler, (wo, fehler)
                finally:
                    s.schliessen()
    print("Oberfläche im Browser bestanden.")


if __name__ == "__main__":
    test_f25_reihenfolge()
    test_f6_liste()
    test_f26_startseite()
    test_statisch()
    test_browser()
    print("ok")
