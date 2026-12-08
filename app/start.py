"""Startseite über alle Module (Wunsch und Entscheidung des Nutzers vom 02.11.2026: „Start über alle Module“).

„/“ zeigt jedem angemeldeten Konto mit mindestens einem Modul (oder dem Lesemodus der Strömipedia) diese Seite: oben
„Zu erledigen“ – die Zeilen aller Module, die Handeln verlangen (ZU_ERLEDIGEN), nach Dringlichkeit –, darunter je Modul
eine Kachel mit den übrigen Zahlen bzw. kompakt Name und Beschreibung (Critique vom 04.12.2026, F2/F4), dann „Zuletzt
besucht“ und „Neu und geändert“ über die Module und die obersten Abschnitte der Strömipedia als Karten. Die Strömipedia
hat keine Kachel (Plan Phase 5d, F48 – Entscheidung des Nutzers vom 06.12.2026): Sie stand sonst zweimal mit demselben
Namen da, als Kachel und als Abschnitt mit den Karten; was neu ist, sagt „Neu und geändert“. Alles kommt über
GET /api/start, nach den Rechten des Kontos gefiltert – ein Modul ohne Zugang taucht weder als Kachel noch in einer Liste
auf. Die Zahlen rechnet jeweils der Dienst, der sie im
Modul selbst zeigt (Materialablage: bestand.zaehlung, mangel.anzahl_offen, antrag.zu_entscheiden, psa.kurz – dieselben
Aufrufe wie GET /api/material/start); hier werden sie nur zusammengetragen.

„Neu seit deinem letzten Besuch“: verglichen wird mit dem vorigen Besuch der Startseite. Ein Besuch endet erst nach
BESUCH_PAUSE ohne Aufruf der Startseite – wer zwischendurch in ein Modul springt und über das Logo zurückkommt oder die
Seite neu lädt, sieht dieselben Zahlen wie eben (sonst wären sie nach dem ersten Blick schon fort). Gemerkt wird mit
POST /api/start/besuch (schreibt – also mit dem CSRF-Schutz der Schnittstelle), die Seite ruft ihn nach dem Zeichnen.

Merker ohne Schemaschritt in mat_meta, der Schlüssel-Wert-Tabelle, die auch das Willkommen der Materialablage nutzt
(beide gehen mit dem Konto, konto_vergessen in api_admin.delete_user; ein Zurücksetzen der Materialablage auf dev leert
sie mit):
  start:besuch:<Konto>  {"bisher": Zeitpunkt, "zuletzt": Zeitpunkt} – Vergleichspunkt und letzter Aufruf der Startseite
  start:ziele:<Konto>   [[modul, kennung, Zeitpunkt], …] – zuletzt geöffnete Alben, Lehrgänge und Artikel, höchstens
                        ZIELE_MAX, neueste zuerst
Seiten der Strömipedia stehen weiter in wiki_views (wie für „Zuletzt besucht“ der Übersicht der Strömipedia, seit dem
02.11.2026 auch die des Lesemodus). Beim Zeigen wird jedes Ziel erneut nach den Rechten von jetzt gefiltert: Was das
Konto nicht mehr sehen darf oder was gelöscht ist, fällt weg. Kein localStorage – Geräte werden geteilt."""
import json
import sqlite3
from datetime import datetime, timedelta, timezone

from flask import Blueprint, current_app, jsonify, request

from . import api_pruefungen, api_wiki, auth, db, module

bp = Blueprint("start", __name__, url_prefix="/api/start")
auth.eingabefehler_abfangen(bp)

BESUCH = "start:besuch:{uid}"
ZIELE = "start:ziele:{uid}"
ZIELE_MAX = 20                  # gemerkte Ziele je Konto (Alben, Lehrgänge, Artikel)
LISTE_MAX = 8                   # Einträge in „Zuletzt besucht“ und „Neu und geändert“
BESUCH_PAUSE = timedelta(minutes=30)
ZIEL_MODULE = ("karte", "pruefungen", "material")
WIKI_KARTEN = 6                 # Abschnitte der Strömipedia auf der Startseite (alle unter „alle →“)
WIKI_UNTERSEITEN = 3            # Unterseiten je Karte
FEHLERSEITE_MAX = 5             # zuletzt besuchte Ziele auf der Seite „Seite nicht gefunden“ (Critique 04.12.2026, F8)

# Zeilen, die Handeln verlangen, in der Reihenfolge ihrer Dringlichkeit (Entscheidung des Nutzers zu F2 vom 04.12.2026,
# „Zu erledigen + ruhige Zeile“): Sie stehen oben unter „Zu erledigen“ und nicht noch einmal in ihrer Kachel. Zuerst, was
# Ausrüstung oder Menschen gerade nicht einsatzbereit macht (überfällige Prüfung, gemeldeter Mangel, eigene PSA nicht
# einsatzbereit, offener Mangel im Lehrgang – DRINGEND, rot), dann was den Bestand aufhält (neu: vor der Eingangsprüfung
# nicht einsatzbereit, wie psa.DRINGEND), was auf eine Entscheidung wartet (Änderungsanträge, Kontoanfragen), was bald
# fällig wird, zuletzt die Arbeit im laufenden Lehrgang. Reine Bestandszahlen (Alben, laufende Lehrgänge,
# zugeordnete PSA) und „neu seit deinem letzten Besuch“ bleiben in der Kachel. Seit dem Maßnahmenplan vom 08.12.2026
# (Phase 3, F26) stehen gesperrte Artikel ganz vorn und „Lebensdauer erreicht“ hinter „überfällig“ (beide dringend);
# die Eingangsprüfungen bleiben eine Zeile, mit dem Fortschritt „n von m geprüft“ (_material_kachel).
ZU_ERLEDIGEN = ("gesperrt", "ueberfaellig", "lebensdauer", "maengel", "psa_dringend", "lehrgang_maengel", "neu",
                "antraege", "anfragen", "bald_faellig", "leistungen_offen")
DRINGEND = {"gesperrt", "ueberfaellig", "lebensdauer", "maengel", "psa_dringend", "lehrgang_maengel"}


# --- Wer die Startseite bekommt --------------------------------------------------------------------------------------

def zugang(user=None):
    """Hat das Konto die Startseite? Ein Modul mit Stufe (die Materialablage mit Stufe und Namen, rechte.zugang), „Meine
    PSA“ oder der Lesemodus der Strömipedia. Sonst bleibt die Hinweisseite „noch kein Bereich freigeschaltet“."""
    from .material.services import psa
    from .material.services import rechte as mat_rechte
    user = user or auth.current_user()
    if not user:
        return False
    return bool(any(auth.nutzt(m, user) for m in ("wiki", "karte", "pruefungen", "verwaltung"))
                or mat_rechte.zugang(user) or auth.wiki_lesemodus(user) or psa.kopfleiste(user))


# --- Merker ----------------------------------------------------------------------------------------------------------

def _zeit(text):
    try:
        t = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _merker(schluessel, vorgabe):
    row = db.query("SELECT wert FROM mat_meta WHERE schluessel = ?", (schluessel,), one=True)
    try:
        wert = json.loads(row["wert"]) if row else vorgabe
    except ValueError:
        return vorgabe
    return wert if isinstance(wert, type(vorgabe)) else vorgabe


def _merken(schluessel, wert):
    db.execute("INSERT INTO mat_meta (schluessel, wert) VALUES (?, ?) "
               "ON CONFLICT(schluessel) DO UPDATE SET wert = excluded.wert", (schluessel, json.dumps(wert)))


def _vergleichspunkt(besuch, jetzt):
    """Seit wann „neu“ zählt: der vorige Besuch. Liegt der letzte Aufruf weniger als BESUCH_PAUSE zurück, läuft der Besuch
    noch – dann gilt weiter der Punkt davor. Beim allerersten Besuch None (es gibt kein „seit“)."""
    zuletzt = _zeit(besuch.get("zuletzt"))
    if zuletzt and jetzt - zuletzt < BESUCH_PAUSE:
        return besuch.get("bisher")
    return besuch.get("zuletzt")


def seit(user):
    return _vergleichspunkt(_merker(BESUCH.format(uid=int(user["id"])), {}), datetime.now(timezone.utc))


@bp.post("/besuch")
@auth.login_required
def besuch():
    """Die Startseite wurde gezeigt: Vergleichspunkt fortschreiben (siehe _vergleichspunkt). Unter der Schreibsperre – zwei
    Reiter gleichzeitig sollen den Punkt nicht zweimal weiterschieben."""
    uid = int(auth.current_user()["id"])
    jetzt = datetime.now(timezone.utc)
    with db.transaction(sofort=True):
        alt = _merker(BESUCH.format(uid=uid), {})
        _merken(BESUCH.format(uid=uid), {"bisher": _vergleichspunkt(alt, jetzt), "zuletzt": db.now()})
    return jsonify(ok=True)


def ziel_merken(modul, kennung, user=None):
    """Ein geöffnetes Ziel für „Zuletzt besucht“ vormerken (Album, Lehrgang, Artikel der Materialablage) – aufgerufen von der
    Route, die es zeigt, nachdem sie das Recht geprüft hat. Höchstens ZIELE_MAX je Konto, ein Ziel steht nur einmal da.
    Scheitert das Merken (Datenbank gesperrt), bleibt es diesmal ungemerkt – die Seite kommt trotzdem."""
    user = user or auth.current_user()
    if not user or modul not in ZIEL_MODULE:
        return
    schluessel = ZIELE.format(uid=int(user["id"]))
    try:
        with db.transaction(sofort=True):
            liste = [z for z in _merker(schluessel, []) if isinstance(z, list) and len(z) == 3
                     and [z[0], z[1]] != [modul, int(kennung)]]
            _merken(schluessel, [[modul, int(kennung), db.now()], *liste][:ZIELE_MAX])
    except sqlite3.Error as exc:
        current_app.logger.warning("Startseite: Besuch von %s %s nicht gemerkt (Konto %s) – %s", modul, kennung,
                                   user["id"], exc)


def konto_vergessen(uid):
    """Beim Löschen eines Kontos (api_admin.delete_user): beide Merker gehen mit – users.id wird sonst womöglich neu
    vergeben, und ein Nachfolger erbte die Liste."""
    db.execute("DELETE FROM mat_meta WHERE schluessel IN (?, ?)", (BESUCH.format(uid=int(uid)), ZIELE.format(uid=int(uid))))


# --- Kacheln ---------------------------------------------------------------------------------------------------------

def _zeile(art, zahl, href, **zusatz):
    return dict(art=art, zahl=zahl or 0, href=href, **zusatz)


def _kachel(modul, zeilen, name=None, pfad=None):
    """Eine Kachel: Kopf mit Modulname, Link und Beschreibung (module.BESCHREIBUNG), darunter die Zeilen mit einer Zahl über
    0. Ohne Zeilen (auch nachdem _aufteilen die zu erledigenden genommen hat) zeigt die Seite das Modul kompakt."""
    return {"modul": modul, "name": name or module.NAME[modul], "pfad": pfad or module.PFAD[modul],
            "beschreibung": module.BESCHREIBUNG[modul], "zeilen": [z for z in zeilen if z["zahl"]]}


def _aufteilen(kacheln):
    """Nimmt die Zeilen aus ZU_ERLEDIGEN aus den Kacheln (keine Zeile steht doppelt) und gibt sie nach Dringlichkeit
    geordnet zurück – jede mit ihrem Modul (Name wie der Kopf der Kachel, also auch „Meine PSA“) und „dringend“."""
    offen = []
    for k in kacheln:
        offen += [dict(z, modul=k["modul"], modulname=k["name"], dringend=z["art"] in DRINGEND)
                  for z in k["zeilen"] if z["art"] in ZU_ERLEDIGEN]
        k["zeilen"] = [z for z in k["zeilen"] if z["art"] not in ZU_ERLEDIGEN]
    return sorted(offen, key=lambda z: ZU_ERLEDIGEN.index(z["art"]))


def _karte_kachel(uid, ab):
    """Alben gesamt (jedes Konto mit Stufe sieht alle Alben, wie /api/albums); neue Alben und Bilder anderer seit dem
    letzten Besuch. Betrifft das Neue genau ein Album, führt der Link dorthin (/ankerplaetze#album=…)."""
    pfad = module.PFAD["karte"]
    alben = db.query("SELECT COUNT(*) AS n FROM albums", one=True)["n"]
    neue_alben = db.query("SELECT id FROM albums WHERE created_at > ? AND owner_id <> ?", (ab, uid)) if ab else []
    bilder = db.query("SELECT COUNT(*) AS n, COUNT(DISTINCT album_id) AS a, MIN(album_id) AS album FROM photos "
                      "WHERE created_at > ? AND owner_id <> ?", (ab, uid), one=True) if ab else {"n": 0}
    return _kachel("karte", [
        _zeile("alben", alben, pfad),
        _zeile("alben_neu", len(neue_alben), f"{pfad}#album={neue_alben[0]['id']}" if len(neue_alben) == 1 else pfad),
        _zeile("bilder_neu", bilder["n"], f"{pfad}#album={bilder['album']}" if bilder["n"] and bilder["a"] == 1 else pfad),
    ])


def _lehrgang_sicht(uid):
    """Bedingung über pruef_lehrgaenge l: die Lehrgänge, die das Konto sieht – wie api_pruefungen.list_lehrgaenge (die
    Verwaltung alle, sonst die, in denen es mit seinem Konto als Ausbilder steht)."""
    if auth.verwaltet("pruefungen"):
        return "1", ()
    return "l.id IN (SELECT lehrgang_id FROM pruef_ausbilder WHERE user_id = ?)", (uid,)


def _pruefungen_kachel(uid):
    """Laufende Lehrgänge, die das Konto sieht, und darin die Zahlen der Lehrgangsliste (_LEHRGANG_SQL): Leistungen ohne
    Abnahme (Zellen gesamt − abgenommen, wie „x/y Leistungen abgenommen“) und offene Mängel. Bei genau einem laufenden
    Lehrgang führen die Zeilen in ihn (Reiter Bewertung bzw. Mängel)."""
    bedingung, args = _lehrgang_sicht(uid)
    rows = db.query(api_pruefungen._LEHRGANG_SQL + f"WHERE l.status = 'laufend' AND {bedingung}", args)
    pfad = module.PFAD["pruefungen"]
    einer = f"{pfad}/{rows[0]['id']}" if len(rows) == 1 else None
    offen = sum(max(0, r["tn_anzahl"] * r["leistungen_anzahl"] - r["zellen_abgenommen"]) for r in rows)
    return _kachel("pruefungen", [
        _zeile("laufend", len(rows), einer or pfad),
        _zeile("leistungen_offen", offen, f"{einer}#bewertung" if einer else pfad),
        _zeile("lehrgang_maengel", sum(r["offene_maengel"] for r in rows), f"{einer}#maengel" if einer else pfad),
    ])


def _material_kachel(user):
    """Mit Bestand im eigenen Bereich dieselben Zahlen wie die Übersicht der Materialablage (GET /api/material/start):
    gesperrt, überfällig, Lebensdauer erreicht, neu (Eingangsprüfung offen) und bald fällig aus bestand.zaehlung (wie
    ihre Statuskacheln), gemeldete Mängel aus mangel.anzahl_offen (= „maengel_gesamt“),
    zu entscheidende Änderungsanträge aus antrag.zu_entscheiden. „neu“ trägt dazu den Fortschritt der Eingangsprüfungen:
    „bestand“ (alle Artikel außer ausgesonderten, wie „Artikel im Bestand“) und „geprueft“ (davon mit abgeschlossener
    Prüfung, bestand.geprueft_im_bestand). Ohne
    Bestand die eigene PSA (psa.kurz, wie der Kasten der Übersicht)."""
    from .material.services import antrag, bestand, mangel, psa
    from .material.services import rechte as mat_rechte
    from .material.services import status as st
    pfad = module.PFAD["material"]
    if mat_rechte.sicht(user).irgendwo("lesen"):
        z = bestand.zaehlung()
        im_bestand = sum(z[s] for s in st.BESTAND)
        return _kachel("material", [
            _zeile("gesperrt", z["gesperrt"], "/materialablage/pruefungen?status=gesperrt#zu-pruefen"),
            _zeile("ueberfaellig", z["ueberfaellig"], "/materialablage/pruefungen?status=ueberfaellig#zu-pruefen"),
            _zeile("lebensdauer", z["lebensdauer"], "/materialablage/pruefungen?status=lebensdauer#zu-pruefen"),
            _zeile("neu", z["neu"], "/materialablage/pruefungen?status=neu#zu-pruefen",
                   bestand=im_bestand, geprueft=bestand.geprueft_im_bestand()),
            _zeile("bald_faellig", z["bald_faellig"], "/materialablage/pruefungen?status=bald_faellig#zu-pruefen",
                   tage=st.schwelle_tage()),
            _zeile("maengel", mangel.anzahl_offen(), pfad),
            _zeile("antraege", antrag.zu_entscheiden(user), "/materialablage/bestand/antraege"),
        ])
    return _psa_kachel(psa.kurz(user), "material")


def _psa_kachel(k, modul):
    """„Meine PSA“: zugeordnete Artikel und davon nicht einsatzbereit (gesperrt, überfällig, Lebensdauer erreicht, neu –
    psa.DRINGEND), beides mit Link auf „Meine PSA“."""
    ziel = module.PFAD["material"] + "/meine-psa"
    k = k or {"anzahl": 0, "dringend": 0}
    return _kachel(modul, [_zeile("psa", k["anzahl"], ziel), _zeile("psa_dringend", k["dringend"], ziel)],
                   name="Meine PSA" if modul == "meine_psa" else None, pfad=ziel if modul == "meine_psa" else None)


def _verwaltung_kachel():
    """Offene Kontoanfragen – dieselbe Auswahl wie der Kasten „Offene Kontoanfragen“ der Leitstelle (status pending)."""
    n = db.query("SELECT COUNT(*) AS n FROM users WHERE status = 'pending'", one=True)["n"]
    return _kachel("verwaltung", [_zeile("anfragen", n, module.PFAD["verwaltung"] + "#pending")])


# --- Listen ----------------------------------------------------------------------------------------------------------

def _eintrag(modul, titel, href, zeit, zusatz=""):
    return {"modul": modul, "modulname": module.NAME[modul], "titel": titel, "zusatz": zusatz, "href": href, "zeit": zeit}


def _artikel_titel(r):
    return " ".join(x for x in (r["manufacturer"], r["model"]) if x)


def _zuletzt_besucht(user, wiki):
    """Die zuletzt geöffneten Ziele über die Module, neueste zuerst, höchstens LISTE_MAX – jedes erneut nach den Rechten
    von jetzt gefiltert (Seiten: lesbar bzw. freigegeben; Alben: Stufe Ankerplätze; Lehrgänge: sichtbar; Artikel: im
    eigenen Bereich, rechte.artikel_filter wie die Artikelseite). Gelöschtes fällt mit den Zeilen weg."""
    uid = int(user["id"])
    out = []
    if wiki is not None:
        sichtbar = {s["id"]: s for s in wiki["seiten"]}
        zusaetze = wiki["zusaetze"]
        for v in db.query("SELECT page_id, seen_at FROM wiki_views WHERE user_id = ? ORDER BY seen_at DESC LIMIT ?",
                          (uid, ZIELE_MAX)):
            s = sichtbar.get(v["page_id"])
            if s:
                out.append(_eintrag("wiki", api_wiki.mit_zusatz(s["title"], zusaetze.get(s["id"])),
                                    f"{module.PFAD['wiki']}/{s['slug']}", v["seen_at"]))
    ziele = {}
    for z in _merker(ZIELE.format(uid=uid), []):
        if isinstance(z, list) and len(z) == 3 and z[0] in ZIEL_MODULE and isinstance(z[1], int):
            ziele.setdefault(z[0], {})[z[1]] = z[2]

    def ids(modul):
        return json.dumps(sorted(ziele.get(modul, {})))
    if ziele.get("karte") and auth.nutzt("karte", user):
        for r in db.query("SELECT id, title FROM albums WHERE id IN (SELECT value FROM json_each(?))", (ids("karte"),)):
            out.append(_eintrag("karte", r["title"], f"{module.PFAD['karte']}#album={r['id']}", ziele["karte"][r["id"]]))
    if ziele.get("pruefungen") and auth.is_pruefer(user):
        bedingung, args = _lehrgang_sicht(uid)
        for r in db.query(f"SELECT l.id, l.titel FROM pruef_lehrgaenge l WHERE l.id IN (SELECT value FROM json_each(?)) "
                          f"AND {bedingung}", (ids("pruefungen"), *args)):
            out.append(_eintrag("pruefungen", r["titel"], f"{module.PFAD['pruefungen']}/{r['id']}",
                                ziele["pruefungen"][r["id"]]))
    from .material.services import rechte as mat_rechte
    if ziele.get("material") and mat_rechte.zugang(user):
        for r in db.query("SELECT i.id, i.inventory_no, p.manufacturer, p.model FROM mat_item i "
                          "JOIN mat_product p ON p.id = i.product_id WHERE i.id IN (SELECT value FROM json_each(?)) "
                          f"AND {mat_rechte.artikel_filter('i', user=user)}", (ids("material"),)):
            out.append(_eintrag("material", r["inventory_no"], f"{module.PFAD['material']}/artikel/{r['id']}",
                                ziele["material"][r["id"]], _artikel_titel(r)))
    out.sort(key=lambda e: e["zeit"] or "", reverse=True)
    return out[:LISTE_MAX]


def _neu_und_geaendert(user, wiki):
    """Die letzten Änderungen über die Module, neueste zuerst, höchstens LISTE_MAX: Seiten der Strömipedia (nur sichtbare),
    Alben (mit Stufe Ankerplätze alle), Lehrgänge (nur sichtbare). Die Materialablage nicht: Ihr Journal verzeichnet jeden
    Handgriff – als „neu und geändert“ wäre es nur Rauschen; ihre Zahlen stehen in der Kachel."""
    out = []
    if wiki is not None:
        for s in sorted(wiki["seiten"], key=lambda s: s["updated_at"], reverse=True)[:LISTE_MAX]:
            out.append(dict(_eintrag("wiki", api_wiki.mit_zusatz(s["title"], wiki["zusaetze"].get(s["id"])),
                                     f"{module.PFAD['wiki']}/{s['slug']}", s["updated_at"]),
                            neu=s["created_at"] == s["updated_at"]))
    if auth.nutzt("karte", user):
        for r in db.query("SELECT id, title, created_at, updated_at FROM albums ORDER BY updated_at DESC LIMIT ?",
                          (LISTE_MAX,)):
            out.append(dict(_eintrag("karte", r["title"], f"{module.PFAD['karte']}#album={r['id']}", r["updated_at"]),
                            neu=r["created_at"] == r["updated_at"]))
    if auth.is_pruefer(user):
        bedingung, args = _lehrgang_sicht(int(user["id"]))
        for r in db.query(f"SELECT l.id, l.titel, l.created_at, l.updated_at FROM pruef_lehrgaenge l WHERE {bedingung} "
                          "ORDER BY l.updated_at DESC LIMIT ?", (*args, LISTE_MAX)):
            out.append(dict(_eintrag("pruefungen", r["titel"], f"{module.PFAD['pruefungen']}/{r['id']}", r["updated_at"]),
                            neu=r["created_at"] == r["updated_at"]))
    out.sort(key=lambda e: e["zeit"] or "", reverse=True)
    return out[:LISTE_MAX]


def _wiki_sicht(user):
    """(Lesemodus, {"seiten": …, "zusaetze": …} oder None): die Seiten der Strömipedia, die das Konto sieht – mit Stufe die
    lesbaren, im Lesemodus die freigegebenen, sonst keine. zusaetze: der Abschnitt gleichnamiger Seiten für „Zuletzt
    besucht“ und „Neu und geändert“ (Critique vom 04.12.2026, F17), gezählt nur über diese Seiten."""
    lesemodus = auth.wiki_lesemodus(user)
    if not (auth.nutzt("wiki", user) or lesemodus):
        return lesemodus, None
    # Im Lesemodus zählt eine Elternseite nur, wenn auch sie freigegeben ist (wie /api/public/tree) – titel_zusaetze
    # sucht Vorfahren nur unter den übergebenen Seiten.
    seiten = api_wiki.sichtbare_seiten(lesemodus)
    return lesemodus, {"seiten": seiten, "zusaetze": api_wiki.titel_zusaetze(seiten)}


def fehler_vorschlaege():
    """Für die Seite „Seite nicht gefunden“ (error.html mit 404, Critique vom 04.12.2026, F8): die zuletzt besuchten Ziele
    des angemeldeten Kontos – dieselbe Quelle und dieselben Rechte wie „Zuletzt besucht“ der Startseite, höchstens
    FEHLERSEITE_MAX. None ohne Anmeldung (die Seite verrät dann nichts), ohne Startseite (kein Bereich) und in einer
    Übung (Übungsseiten zeigen keine echten Daten, app/einfuehrung.py). Scheitert die Abfrage, bleibt die Seite schlicht –
    sie soll gerade dann noch kommen."""
    user = auth.current_user()
    if not user or request.args.get("uebung"):
        return None
    try:
        if not zugang(user):
            return None
        return {"zuletzt": _zuletzt_besucht(user, _wiki_sicht(user)[1])[:FEHLERSEITE_MAX]}
    except sqlite3.Error as exc:
        current_app.logger.warning("Seite nicht gefunden: Vorschläge für Konto %s nicht geladen – %s", user["id"], exc)
        return None


# --- Schnittstelle ---------------------------------------------------------------------------------------------------

@bp.get("")
@auth.login_required
def lesen():
    """Alles für die Startseite, nach den Rechten des Kontos: „kacheln“ in der Reihenfolge der Navigation (Ankerplätze,
    Riegenkarten, Materialablage bzw. „Meine PSA“, Leitstelle; die Strömipedia steht nur als „abschnitte“, F48) – nur
    Module, die das Konto nutzt; „zuletzt“
    und „neu“ (je höchstens LISTE_MAX); „abschnitte“ der Strömipedia (oder null ohne Zugang, auch nicht im Lesemodus);
    „lesemodus“; „seit“ (Vergleichspunkt für „neu“, null beim ersten Besuch). „zu_erledigen“: die Zeilen aus
    ZU_ERLEDIGEN über alle Kacheln, nach Dringlichkeit, je mit modul, modulname und dringend – sie fehlen dafür in den
    Kacheln. Jede Kachel trägt „beschreibung“ (module.BESCHREIBUNG). Ohne Startseite (kein Modul) 403."""
    from .material.services import psa
    from .material.services import rechte as mat_rechte
    user = auth.current_user()
    if not zugang(user):
        return jsonify(error="Für dein Konto ist noch kein Bereich freigeschaltet."), 403
    uid = int(user["id"])
    ab = seit(user)
    lesemodus, wiki = _wiki_sicht(user)
    kacheln = []
    if auth.nutzt("karte", user):
        kacheln.append(_karte_kachel(uid, ab))
    if auth.is_pruefer(user):
        kacheln.append(_pruefungen_kachel(uid))
    if mat_rechte.zugang(user):
        kacheln.append(_material_kachel(user))
    elif psa.kopfleiste(user):
        kacheln.append(_psa_kachel(psa.kurz(user), "meine_psa"))
    if auth.is_admin(user):
        kacheln.append(_verwaltung_kachel())
    abschnitte = api_wiki.abschnitte(wiki["seiten"], lesemodus, WIKI_UNTERSEITEN) if wiki is not None else None
    zu_erledigen = _aufteilen(kacheln)
    return jsonify(zu_erledigen=zu_erledigen, kacheln=kacheln, zuletzt=_zuletzt_besucht(user, wiki), neu=_neu_und_geaendert(user, wiki),
                   abschnitte=abschnitte[:WIKI_KARTEN] if abschnitte is not None else None,
                   abschnitte_gesamt=len(abschnitte or ()), lesemodus=lesemodus, seit=ab)
