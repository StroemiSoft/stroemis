"""Petzl-Prüfpunkte neutral – NUR für dev, einmalig (Plan Phase 5d, Nachtrag vom 07.12.2026; Rückfrage 1 aus dem Paket
„Formulare“, vom Nutzer mit „Ja“ beantwortet). Nach dem Angleichen der Produktion kommt das Skript wieder aus dem
Repository.

Seit dem 06.12.2026 stehen die Petzl-Prüfpunkte des Beispielbestands (scripts/beispielbestand_petzl_punkte.json) als
neutrale Frage ohne Anrede („Seriennummer und CE-Kennzeichnung vorhanden und lesbar?“). Formulare, die der Beispielbestand
vorher angelegt hat, tragen noch den Herstellerwortlaut („Vergewissern Sie sich, dass …“). Dieses Skript bringt sie auf
die neuen Texte – so wie es jemand im Formular-Editor täte: „Neue Version“ (aus der aktiven), Texte ersetzen,
„Aktivieren“. Danach den Katalog auf dev exportieren und in der Produktion importieren (README, „Petzl-Prüfpunkte
neutral angleichen“): Der Import legt dort je Formular eine neue Version an und aktiviert sie.

    python scripts/dev-skripte/petzl_punkte_neutral.py          Probelauf: zeigt, was geschähe – ändert nichts
    python scripts/dev-skripte/petzl_punkte_neutral.py --ja     legt die neuen Versionen an und aktiviert sie

Auf dev über den Zugang des Harness: ssh vps-dev dev-skript petzl_punkte_neutral [--ja].

Welche Formulare: jedes Formular des Pools, dessen aktive Version mindestens einen Prüfpunkt trägt, dessen Text genau
einem früheren Text eines Petzl-Punkts entspricht („wortlaut“ der Datei – so hießen die Punkte bis 06.12.2026 – oder
„wortlaut_original“, die unberichtigte Fassung). Die Vorlage gibt die Kategorie des Pools (auch unter einem früheren
Namen, PETZL_ALIAS des Beispielbestands), sonst das Ende des Titels („… – Karabiner“); ersetzt wird nur innerhalb
dieser Vorlage. Steht derselbe Satz unter zwei Gruppen mit verschiedener neuer Fassung (ABSORBICA), entscheidet die
Gruppe des Punkts; passt sie zu keiner, bleibt der Punkt und steht als Hinweis da. Ältere Fassungen der Datei als die
vom 25.10.2026 gibt es nicht (git log -p: bis 06.12.2026 änderte sich nur der Schlüssel „Textilmaterial“ → „Schlingen“).

Wie: nur über die Dienste des Formular-Editors (katalog.formular_anlegen mit der aktiven Version als Vorlage,
formular_speichern, formular_aktivieren) – je Formular in einer Transaktion. So entstehen Journal (Akteur AKTEUR) und
DEMO-Erbe wie bei der Hand-Bedienung, die Trigger bleiben unberührt. Es ändert sich nur der Text passender Punkte;
Reihenfolge, Gruppen, Untergruppen, Art, Pflicht, Soll, eigene Punkte, Titel und DEMO-Kennzeichen bleiben. Zuweisungen
(Standard, Produkte) hängen am Formular des Pools, nicht an der Version – sie gelten für die neue aktive Version weiter.
Laufende Prüfungen und Protokolle behalten ihre Texte (jede Prüfung kopiert die Punkte beim Start).

Ausgabe je Formular: Titel, Version, „n von m Punkten neu gefasst“, Punkte mit Anrede („Sie“, „Ihr…“), die keinem
bekannten Text entsprechen, als Hinweis; am Ende eine Summe. Ein zweiter Lauf meldet „nichts zu tun“.

Nur auf dev: dieselbe Sperre wie flask material dev-zuruecksetzen (zuruecksetzen.sperrgrund: STROEMIS_NAME endet auf
„-dev“, BASE_URL in der Umgebung und in der Anwendung mit Host „dev.…“ oder localhost) – sonst Rückgabewert 2 und nichts
geändert. Rückgabewerte: 0 fertig bzw. nichts zu tun, 1 ein Formular ließ sich nicht angleichen (die übrigen schon),
2 gesperrt oder unbekannte Angabe.

Im Container liegt das Skript unter /tmp (tar von scripts/, mit dem Beispielbestand und der Petzl-Datei daneben), die App
unter /srv (PYTHONPATH) und die Daten unter /data – wie beim Beispielbestand.
"""
import os
import re
import sys

SKRIPTE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.dirname(SKRIPTE)
if os.path.isfile(os.path.join(REPO_ROOT, "app", "__init__.py")):
    sys.path.insert(0, REPO_ROOT)
    os.environ.setdefault("DATA_DIR", os.path.join(REPO_ROOT, "data"))
os.environ.setdefault("COOKIE_SECURE", "false")
os.environ.setdefault("VIDEOPFLEGE", "0")
sys.path.insert(0, SKRIPTE)

import material_beispielbestand as bb  # noqa: E402  (Petzl-Datei, Alias und Gruppen wie beim Anlegen)

AKTEUR = "Skript Petzl-Prüfpunkte neutral"
SCHALTER = "--ja"
# Anrede in einem Prüfpunkt (Sie-Form) – nur als Hinweis, geändert wird nur ein bekannter Text.
ANREDE = re.compile(r"\b(Sie|Ihr|Ihre|Ihrem|Ihren|Ihrer|Ihres)\b")
# Das Ende eines Titels des Beispielbestands: „… – <Kategorie>“, bei einer nächstliegenden Vorlage mit Zusatz.
TITEL_ENDE = re.compile(r" – ([^–]+?)(?: \(nächstliegende Petzl-Vorlage\))?$")


class Abbruch(Exception):
    """Klartext an die Kommandozeile, dann Ende mit dem Rückgabewert code."""

    def __init__(self, text, code=2):
        super().__init__(text)
        self.code = code


def _gleich(text):
    """Ein Text zum Vergleich: Leerraum zusammengefasst (die App fasst mehrfache Leerzeichen beim Speichern zusammen)."""
    return " ".join((text or "").split())


def tabelle(vorlagen):
    """Je Vorlage {früherer Text: [(Gruppe in der App, neue Fassung), …]} – nur Punkte, deren Text sich geändert hat."""
    out = {}
    for name, v in vorlagen.items():
        alt = out.setdefault(name, {})
        for p in v["punkte"]:
            for feld in ("wortlaut", "wortlaut_original"):
                frueher = _gleich(p.get(feld))
                if frueher and frueher != _gleich(p["text"]):
                    eintrag = (bb.petzl_gruppe(p.get("gruppe")), p["text"])
                    if eintrag not in alt.setdefault(frueher, []):
                        alt[frueher].append(eintrag)
    return out


def vorlage_fuer(vorlagen, kategorie_name, titel):
    """Der Schlüssel der Petzl-Vorlage eines Formulars: nach dem Namen seiner Kategorie (auch einem früheren), sonst nach
    dem Ende seines Titels – oder None."""
    namen = [kategorie_name]
    ende = TITEL_ENDE.search(titel or "")
    if ende and "Petzl" in titel:
        namen.append(ende.group(1))
    for name in namen:
        for schluessel in (name, bb.PETZL_ALIAS.get(name)):
            if schluessel in vorlagen:
                return schluessel
    return None


def neu_fassen(punkte, alt):
    """Die Punkte (Zeilen von katalog.punkte) mit neuer Fassung, wo ihr Text einem früheren entspricht. Liefert (liste
    im Format des Editors, Zahl der neu gefassten, Hinweise)."""
    liste, n, hinweise = [], 0, []
    for nr, p in enumerate(punkte, 1):
        e = {"gruppe": p["group_name"], "untergruppe": p["untergruppe"], "text": p["label"], "art": p["editor"],
             "pflicht": bool(p["mandatory"]), "soll": p["expected_value"]}
        treffer = alt.get(_gleich(p["label"]), [])
        fassungen = {neu for _g, neu in treffer}
        if len(fassungen) > 1:                         # derselbe Satz unter mehreren Gruppen: die Gruppe entscheidet
            fassungen = {neu for gruppe, neu in treffer if gruppe == p["group_name"]}
        if len(fassungen) == 1:
            e["text"] = fassungen.pop()
            n += 1
        elif treffer:
            hinweise.append(f"Punkt {nr} „{_kurz(p['label'])}“ steht in der Vorlage unter mehreren Gruppen, die Gruppe "
                            f"„{p['group_name']}“ passt zu keiner – bleibt.")
        elif ANREDE.search(p["label"]):
            hinweise.append(f"Punkt {nr} „{_kurz(p['label'])}“ hat eine Anrede und entspricht keinem bekannten Text – "
                            "bleibt.")
        liste.append(e)
    return liste, n, hinweise


def _kurz(text, n=90):
    text = _gleich(text)
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def planen(vorlagen, alt_je_vorlage):
    """Was zu tun ist: je Formular des Pools mit aktiver Version und mindestens einem neu gefassten Punkt ein Eintrag
    {formular, aktive, letzte, titel, heimat, vorlage, liste, n, m, hinweise}."""
    from app import db
    from app.material.services import katalog
    plan = []
    for r in db.query("SELECT f.id, f.category_id, k.name AS kategorie FROM mat_formular f "
                      "JOIN mat_category k ON k.id = f.category_id ORDER BY f.id"):
        aktive = katalog._aktive_version(r["id"])
        if not aktive:
            continue
        vorlage = vorlage_fuer(vorlagen, r["kategorie"], aktive["title"])
        if not vorlage:
            continue
        punkte = katalog.punkte(aktive["id"])
        liste, n, hinweise = neu_fassen(punkte, alt_je_vorlage[vorlage])
        if not n:
            continue
        katalog.punkte_pruefen(liste)                  # wie der Editor beim Speichern – scheitert hier, nicht mittendrin
        letzte = db.query("SELECT MAX(version) AS v FROM mat_form WHERE formular_id = ?", (r["id"],), one=True)["v"]
        plan.append({"formular": r["id"], "aktive": aktive, "letzte": letzte, "titel": aktive["title"],
                     "heimat": katalog._pfad_text(r["category_id"]), "vorlage": vorlage, "liste": liste, "n": n,
                     "m": len(punkte), "hinweise": hinweise})
    return plan


def angleichen(eintrag):
    """Ein Formular wie im Editor: „Neue Version“ aus der aktiven, Texte speichern, „Aktivieren“ – in einer Transaktion
    (scheitert ein Schritt, bleibt keine halbe Version liegen). Liefert die neue Version (Nummer)."""
    from app import db
    from app.material.services import Abgelehnt, katalog
    with db.transaction(sofort=True):
        aktive = katalog._aktive_version(eintrag["formular"])
        if not aktive or aktive["id"] != eintrag["aktive"]["id"]:
            raise Abgelehnt("Die aktive Version hat sich seit der Planung geändert – bitte erneut starten.")
        vid = katalog.formular_anlegen({"formular_id": eintrag["formular"], "vorlage_id": aktive["id"]})
        katalog.formular_speichern(vid, {"punkte": eintrag["liste"]})
        katalog.formular_aktivieren(vid)
        return katalog.formular(vid)["version"]


def lauf(ja, ausgabe=print):
    """Probelauf (ja=False) oder echter Lauf im App-Kontext. Liefert den Rückgabewert."""
    from flask import current_app

    from app import einstellungen
    from app.material.services import Abgelehnt, zuruecksetzen
    einstellungen.anwenden()
    ausgabe(f"Datenbank: {current_app.config['DB_PATH']} · Adresse: {current_app.config.get('BASE_URL')}")
    grund = zuruecksetzen.sperrgrund()
    if grund:
        raise Abbruch(f"Abgebrochen: {grund} Dieses Skript wirkt nur auf dev – nichts geändert.")
    vorlagen, fehlt = bb.petzl_vorlagen()
    if fehlt:
        raise Abbruch(f"Abgebrochen: {fehlt} – ohne sie weiß das Skript die neuen Texte nicht. Nichts geändert.")
    try:
        plan = planen(vorlagen, tabelle(vorlagen))
    except Abgelehnt as exc:                           # eine neue Fassung, die der Editor nicht annähme
        raise Abbruch(f"Abgebrochen: {exc} Nichts geändert.", 1) from None
    if not plan:
        ausgabe("Nichts zu tun – kein aktives Prüfformular trägt noch einen früheren Petzl-Text.")
        return 0
    ausgabe("Probelauf – nichts geändert." if not ja else "Lege neue Versionen an und aktiviere sie …")
    fehler = punkte_neu = hinweise = fertig = 0
    for e in plan:
        ausgabe("")
        ausgabe(f"„{e['titel']}“ ({e['heimat']}; Petzl-Vorlage {e['vorlage']})")
        ziel = f"Version {e['letzte'] + 1}"
        if ja:
            try:
                ziel = f"Version {angleichen(e)}"
            except Abgelehnt as exc:
                ausgabe(f"  FEHLER Version {e['aktive']['version']}: {exc} – unverändert.")
                fehler += 1
                continue
        ausgabe(f"  Version {e['aktive']['version']} → {ziel}{', aktiv' if ja else ' (würde angelegt und aktiviert)'}: "
                f"{e['n']} von {e['m']} Punkten neu gefasst")
        if e["letzte"] != e["aktive"]["version"]:
            ausgabe(f"  Hinweis: Den Entwurf Version {e['letzte']} lässt das Skript liegen – er trägt womöglich noch die "
                    "früheren Texte.")
        for h in e["hinweise"]:
            ausgabe(f"  Hinweis: {h}")
        fertig += 1
        punkte_neu += e["n"]
        hinweise += len(e["hinweise"])
    ausgabe("")
    ausgabe(f"Summe: {fertig} {'Formular' if fertig == 1 else 'Formulare'} "
            f"{'angeglichen' if ja else 'anzugleichen'}, {punkte_neu} Punkte neu gefasst, {hinweise} "
            f"{'Hinweis' if hinweise == 1 else 'Hinweise'}" + (f", {fehler} mit Fehler (unverändert)" if fehler else "")
            + ".")
    if not ja:
        ausgabe(f"Probelauf – nichts geändert. Anlegen und aktivieren mit {SCHALTER}.")
    else:
        ausgabe("Weiter: Katalog exportieren und in der Produktion importieren (README, „Petzl-Prüfpunkte neutral "
                "angleichen“).")
    return 1 if fehler else 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv not in ([], [SCHALTER]):
        print(__doc__)
        print(f"Abgebrochen: unbekannte Angabe „{' '.join(argv)}“ – nur ohne Angabe (Probelauf) oder {SCHALTER}. "
              "Nichts geändert.")
        sys.exit(2)
    from flask import g

    from app import create_app
    app = create_app()
    with app.app_context():
        g.mat_akteur = AKTEUR
        try:
            code = lauf(argv == [SCHALTER])
        except Abbruch as exc:
            print(exc)
            code = exc.code
    if code:
        sys.exit(code)


if __name__ == "__main__":
    main()
