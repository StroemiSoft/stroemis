"""Inventar der Tests der Materialablage – Werkzeug für den Umbau der Tests nach Funktion (Plan vom 08.12.2026).

    python scripts/test_inventar.py [ZIEL.csv]          # Vorgabe: /home/harness/planung/tests-umbau-material/inventar.csv

Liest jede Testdatei, die die Materialablage prüft (test_material*, dazu plan_*, audit*, einfuehrung*, geraetetest*,
module* und wiki_geraetetest, sofern sie Material ansprechen), und schreibt je assert eine Zeile:

  datei, zeile, testfunktion, art, funktion, grundlage, kandidaten, ausdruck, status, neu_in

art         API (Test-Client, auch gerenderte Seiten), Quelltext (gelesene Datei aus app/), Browser (.js() im
            Chromium), Daten (Datenbank, Dienste, Rechnung)
funktion    vermutete Zieldatei tests/test_mat_<funktion>.py
grundlage   woraus die Vermutung kommt: url (Endpunkte im assert bzw. in der Testfunktion – über die Dienste, die die
            Route ruft), dienst (importierte app.material.services), quelltext (gelesene Datei), name (Name der Datei
            bzw. der Testfunktion); „-“ = keine Vermutung
status      leer – im Umbau auszufüllen: übernommen, ersetzt durch …, doppelt zu …, entfällt (Grund)

Nur Standardbibliothek, liest nur. Kein Test (kein „test_“ am Anfang des Dateinamens in tests/)."""
import ast
import collections
import csv
import os
import re
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(WURZEL, "tests")
MATERIAL = os.path.join(WURZEL, "app", "material")
ZIEL = "/home/harness/planung/tests-umbau-material/inventar.csv"

# Dienst (app/material/services/*, dazu tageslauf und cli) → Funktion der Zielgliederung
DIENSTE = {
    "katalog": "katalog", "katalog_export": "katalog", "stueckliste": "katalog", "importer": "katalog",
    "importauftrag": "katalog",
    "bestand": "bestand", "nummern": "bestand", "teilnummern": "bestand", "zuordnung": "bestand", "search": "bestand",
    "globalsuche": "bestand",
    "bestandsimport": "bestandsimport", "tabelle": "bestandsimport",
    "pruefung": "pruefung", "status": "pruefung", "interval": "pruefung", "faelligkeit": "pruefung",
    "unterschrift": "pruefung", "stempel": "pruefung",
    "durchgang": "durchgang",
    "pdf": "nachweis", "protokoll": "nachweis", "globalprotokoll": "nachweis", "lebenslauf": "nachweis", "qr": "nachweis",
    "journal": "nachweis",
    "lebensdauer": "lebensdauer", "loeschung": "lebensdauer",
    "mangel": "mangel_psa", "psa": "mangel_psa", "meldung": "mangel_psa",
    "antrag": "antrag",
    "freigaben": "freigaben", "rechte": "freigaben",
    "erinnerung": "erinnerung", "mailprotokoll": "erinnerung", "tageslauf": "erinnerung",
    "rueckruf": "rueckruf",
    "recherche": "recherche", "recherche_netz": "recherche",
    "export": "export_bericht", "bericht": "export_bericht", "ueberblick": "export_bericht",
    "anhang": "dokumente", "dokablage": "dokumente", "medien": "dokumente", "beschriftung": "dokumente",
    "anleitung": "dokumente",
    "zuruecksetzen": "pflege", "bestand_leeren": "pflege", "cli": "pflege",
}
# routes_<x>.py → Funktion (vor den Diensten, die die Route ruft – etwa katalog zum Laden des Produkts)
ROUTEN_DATEI = {
    "routes_antrag": "antrag", "routes_bericht": "export_bericht", "routes_erinnerung": "erinnerung",
    "routes_export": "export_bericht", "routes_freigaben": "freigaben", "routes_global": "bestand",
    "routes_import": "katalog", "routes_katalog": "katalog", "routes_lebensdauer": "lebensdauer",
    "routes_mailfehler": "erinnerung", "routes_psa": "mangel_psa", "routes_recherche": "recherche",
    "routes_rueckruf": "rueckruf", "routes_zuordnung": "bestand",
}
# erstes Pfadstück einer Route in routes.py → Funktion, wenn die Route keinen Dienst nennt
SEGMENT = {
    "produkte": "katalog", "kategorien": "katalog", "katalog": "katalog", "hersteller": "katalog",
    "formulare": "pruefung", "formular-pool": "pruefung", "formular": "pruefung", "pruefungen": "pruefung",
    "pruefung": "pruefung", "pruefen": "pruefung", "unterschrift": "pruefung", "faellig": "pruefung",
    "entwuerfe": "pruefung", "urkundennummer": "pruefung",
    "artikel": "bestand", "ordner": "bestand", "bestand": "bestand", "suche": "bestand", "m": "bestand",
    "durchgaenge": "durchgang", "durchgang": "durchgang",
    "meldungen": "mangel_psa", "dokumente": "dokumente", "media": "dokumente",
}
# Wörter im Namen der Testdatei bzw. -funktion → Funktion (letzte Rückfallebene)
WOERTER = [
    ("rueckruf", "rueckruf"), ("antrag", "antrag"), ("mangel", "mangel_psa"), ("psa", "mangel_psa"),
    ("verlust", "mangel_psa"), ("meldung", "mangel_psa"), ("recherche", "recherche"),
    ("bestandsimport", "bestandsimport"), ("bestand_leeren", "pflege"), ("zuruecksetzen", "pflege"),
    ("aufraeumen", "pflege"), ("beispielbestand", "pflege"), ("importauftrag", "katalog"), ("import", "katalog"),
    ("katalog", "katalog"), ("stammdaten", "katalog"), ("produktwechsel", "katalog"), ("bestandteile", "katalog"),
    ("erinnerung", "erinnerung"), ("mailprotokoll", "erinnerung"), ("nachtrag_sammel", "erinnerung"),
    ("lebensdauer", "lebensdauer"), ("aussonder", "lebensdauer"), ("export", "export_bericht"),
    ("bericht", "export_bericht"), ("ueberblick", "export_bericht"), ("freigaben", "freigaben"),
    ("rechte", "freigaben"), ("trennung", "freigaben"), ("durchgang", "durchgang"), ("dg_", "durchgang"),
    ("setprotokoll", "nachweis"), ("pdf", "nachweis"), ("lebenslauf", "nachweis"), ("protokoll", "nachweis"),
    ("dokument", "dokumente"), ("anleitung", "dokumente"), ("anhang", "dokumente"), ("formular", "pruefung"),
    ("pruef", "pruefung"), ("unterschrift", "pruefung"), ("globalsuche", "bestand"), ("suche", "bestand"),
    ("zuordnung", "bestand"), ("systemnummer", "bestand"), ("untergruppen", "bestand"), ("ordner", "bestand"),
    ("artikel", "bestand"),
]
# gelesene Quelltextdatei → Funktion
QUELLTEXT = [
    ("freigaben.", "freigaben"), ("pruefen.js", "pruefung"), ("profil_psa", "mangel_psa"),
    ("profil_unterschrift", "pruefung"), ("suche.js", "bestand"), ("global.", "bestand"),
]

BROWSER_AUFRUFE = {"js", "oeffnen", "foto", "fehler", "rufen"}
LESE_AUFRUFE = {"read_text", "read_bytes", "getsource", "open"}
HTTP_AUFRUFE = {"get", "post", "put", "patch", "delete", "open"}
HTTP_FELDER = {"status_code", "json", "get_json", "data", "headers", "mimetype", "location", "content_type"}
URL = re.compile(r"[\"'](/(?:api/material|materialablage|m|media/material)(?:/[^\"'\s?]*)?)")
PFAD = re.compile(r"app/[\w/.-]+\.(?:css|js|html|py)")


def routen():
    """[(regex, funktion)] aller Routen des Moduls, längste zuerst – die Funktion nach den Diensten, die die Route ruft."""
    erg = []
    for name in sorted(os.listdir(MATERIAL)):
        if not (name.startswith("routes") and name.endswith(".py")):
            continue
        modul = name[:-3]
        baum = ast.parse(open(os.path.join(MATERIAL, name), encoding="utf-8").read())
        alias = {}
        for knoten in ast.walk(baum):
            if isinstance(knoten, ast.ImportFrom) and knoten.module and "services" in knoten.module:
                for a in knoten.names:
                    teil = knoten.module.split(".")[-1]
                    dienst = a.name if teil == "services" else teil
                    if dienst in DIENSTE:
                        alias[a.asname or a.name] = dienst
        for f in baum.body:
            if not isinstance(f, ast.FunctionDef):
                continue
            pfade = []
            for d in f.decorator_list:
                if (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and isinstance(d.func.value, ast.Name)
                        and d.func.value.id in ("api", "seiten") and d.args and isinstance(d.args[0], ast.Constant)):
                    pfade.append(("/api/material" if d.func.value.id == "api" else "") + d.args[0].value)
            if not pfade:
                continue
            zaehler = collections.Counter(DIENSTE[alias[n.id]] for n in ast.walk(f)
                                          if isinstance(n, ast.Name) and n.id in alias and alias[n.id] != "rechte")
            for p in pfade:
                if modul in ROUTEN_DATEI:        # eigenes Routenmodul je Funktion – zählt vor den Diensten
                    funktion = ROUTEN_DATEI[modul]
                elif zaehler:
                    funktion = zaehler.most_common(1)[0][0]
                else:
                    teile = [t for t in p.split("/") if t and t not in ("api", "material", "materialablage")]
                    funktion = SEGMENT.get(teile[0], "oberflaeche") if teile else "oberflaeche"
                muster = re.sub(r"<(?:\w+:)?\w+>", r"[^/]+", re.escape(p).replace(r"\<", "<").replace(r"\>", ">"))
                muster = re.sub(r"<(?:\w+:)?\w+>", r"[^/]+", muster)
                erg.append((re.compile("^" + muster + "$"), funktion, p))
    erg.sort(key=lambda t: -len(t[2]))
    return erg


ROUTEN = routen()


def url_funktion(url):
    url = re.sub(r"\{[^}]*\}", "1", url).rstrip("/") or "/"
    for muster, funktion, _ in ROUTEN:
        if muster.match(url):
            return funktion
    # Vorsilbe einer Route (f-String abgeschnitten): längste passende Route
    for muster, funktion, p in ROUTEN:
        if re.sub(r"<[^>]+>", "1", p).startswith(url) and len(url) > len("/api/material/"):
            return funktion
    return None


def betrifft_material(text):
    return bool(re.search(r"/api/material|/materialablage|app\.material|app/material|material\.(?:js|css)", text))


def dateien():
    erg = []
    for n in sorted(os.listdir(TESTS)):
        if not (n.startswith("test_") and n.endswith(".py")):
            continue
        if n.startswith("test_material"):
            erg.append(n)
        elif re.match(r"test_(plan_|audit|einfuehrung|geraetetest|module|wiki_geraetetest)", n):
            if betrifft_material(open(os.path.join(TESTS, n), encoding="utf-8").read()):
                erg.append(n)
    return erg


_DATEIEN = {}


def lade(name):
    if name not in _DATEIEN:
        _DATEIEN[name] = Datei(name)
    return _DATEIEN[name]


def wortfunktion(*namen):
    for name in namen:
        for wort, funktion in WOERTER:
            if wort in name:
                return funktion
    return None


class Datei:
    def __init__(self, name):
        self.name = name
        self.text = open(os.path.join(TESTS, name), encoding="utf-8").read()
        self.zeilen = self.text.splitlines()
        self.baum = ast.parse(self.text)
        self.dienst_alias = {}
        for k in ast.walk(self.baum):
            if isinstance(k, ast.ImportFrom) and k.module and k.module.startswith("app.material"):
                teil = k.module.split(".")[-1]
                for a in k.names:
                    d = a.name if teil in ("services", "material") else teil
                    if d in DIENSTE:
                        self.dienst_alias[a.asname or a.name] = d
            elif isinstance(k, ast.Import):
                for a in k.names:
                    if a.name.startswith("app.material.services."):
                        self.dienst_alias[a.asname or a.name.split(".")[-1]] = a.name.split(".")[-1]
        # Hilfsfunktionen, die eine Datei lesen (lies, lesen, quelle …): Name → gilt als Quelltext
        self.leser = set()
        for k in ast.walk(self.baum):
            if isinstance(k, ast.FunctionDef) and not k.name.startswith("test_") and any(
                    isinstance(n, ast.Call) and (isinstance(n.func, ast.Name) and n.func.id == "open"
                                                 or isinstance(n.func, ast.Attribute) and n.func.attr == "read_text")
                    for n in ast.walk(k)) and not any(isinstance(n, ast.Assert) for n in ast.walk(k)):
                self.leser.add(k.name)
        self.modul_arten = self.arten(self.baum.body, {})
        # Konstanten auf Modulebene mit einer URL der Materialablage (RR = "/api/material/…")
        self.konstanten = {}
        for st in self.baum.body:
            if isinstance(st, ast.Assign):
                z = collections.Counter(filter(None, map(url_funktion, URL.findall(self.quelle(st.value)))))
                for ziel in st.targets:
                    if isinstance(ziel, ast.Name) and z:
                        self.konstanten[ziel.id] = z
        # Hilfsfunktionen dieser Datei (und importierte aus anderen Testdateien): Name → URLs, die sie anspricht
        self.eigene = {f.name: f for f in self.baum.body if isinstance(f, ast.FunctionDef) and not f.name.startswith("test_")}
        self.importe = {}
        for k in self.baum.body:
            if isinstance(k, ast.ImportFrom) and k.module and os.path.exists(os.path.join(TESTS, k.module + ".py")):
                for a in k.names:
                    self.importe[a.asname or a.name] = (k.module + ".py", a.name)

    _cache = {}

    def helfer(self, name, tiefe=0):
        """URL-Funktionen einer aufgerufenen Hilfsfunktion (direkt in ihrem Rumpf, eine Ebene weiter über ihre Aufrufe)."""
        if name in self.eigene:
            schluessel = (self.name, name)
            if schluessel not in Datei._cache:
                Datei._cache[schluessel] = collections.Counter()   # gegen Rekursion
                f = self.eigene[name]
                z = collections.Counter(filter(None, map(url_funktion, URL.findall(self.quelle(f)))))
                if tiefe < 2:
                    for n in ast.walk(f):
                        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id != name:
                            z.update(self.helfer(n.func.id, tiefe + 1))
                Datei._cache[schluessel] = z
            return Datei._cache[schluessel]
        if name in self.importe and tiefe < 2:
            datei, original = self.importe[name]
            return lade(datei).helfer(original, tiefe + 1)
        return collections.Counter()

    def quelle(self, knoten):
        return ast.get_source_segment(self.text, knoten) or ""

    def art_von(self, knoten, arten):
        """Art eines Ausdrucks – nach den Aufrufen und Namen im Baum, nie nach dem Inhalt von Zeichenketten."""
        if knoten is None:
            return None
        gefunden = set()
        for n in ast.walk(knoten):
            if isinstance(n, ast.Call):
                f = n.func
                name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
                if isinstance(f, ast.Attribute) and name in BROWSER_AUFRUFE:
                    gefunden.add("Browser")
                elif name in self.leser or name in LESE_AUFRUFE and not isinstance(f, ast.Attribute) \
                        or isinstance(f, ast.Attribute) and name in ("read_text", "read_bytes", "getsource") \
                        or isinstance(f, ast.Attribute) and name == "read" and isinstance(f.value, ast.Call):
                    gefunden.add("Quelltext")
                elif isinstance(f, ast.Attribute) and name in HTTP_AUFRUFE and n.args and (
                        isinstance(n.args[0], ast.JoinedStr) or isinstance(n.args[0], ast.Constant)
                        and isinstance(n.args[0].value, str) and n.args[0].value.startswith("/")):
                    gefunden.add("API")
            elif isinstance(n, ast.Attribute) and n.attr in HTTP_FELDER:
                gefunden.add("API")
            elif isinstance(n, ast.Name) and n.id in arten:
                gefunden.add(arten[n.id])
        for art in ("Browser", "Quelltext", "API"):
            if art in gefunden:
                return art
        return None

    def arten(self, rumpf, erbe):
        """Name → Art für Zuweisungen in einem Rumpf (in Reihenfolge, Namen erben die Art ihrer Quelle)."""
        arten = dict(erbe)
        for st in rumpf:
            for k in ast.walk(st):
                if isinstance(k, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.For, ast.With, ast.NamedExpr)):
                    if isinstance(k, ast.With):
                        ziele = [i.optional_vars for i in k.items if i.optional_vars]
                        art = next(filter(None, (self.art_von(i.context_expr, arten) for i in k.items)), None)
                    elif isinstance(k, ast.For):
                        ziele, art = [k.target], self.art_von(k.iter, arten)
                    elif isinstance(k, ast.Assign):
                        ziele, art = k.targets, self.art_von(k.value, arten)
                    else:
                        ziele, art = [k.target], self.art_von(k.value, arten)
                    if art:
                        for z in ziele:
                            for n in ast.walk(z):
                                if isinstance(n, ast.Name):
                                    arten.setdefault(n.id, art)
        return arten

    def funktion_aus(self, knoten):
        """(funktion, grundlage, kandidaten) aus URLs, Diensten und gelesenen Dateien in einem Knoten."""
        text = self.quelle(knoten)
        z = collections.Counter()
        for u in URL.findall(text):
            f = url_funktion(u)
            if f:
                z[f] += 1
        for n in ast.walk(knoten):
            if isinstance(n, ast.Name) and n.id in self.konstanten:
                z.update(self.konstanten[n.id])
        if z:
            return z, "url"
        for n in ast.walk(knoten):
            if isinstance(n, ast.Name) and n.id in self.dienst_alias and self.dienst_alias[n.id] != "rechte":
                z[DIENSTE[self.dienst_alias[n.id]]] += 1
            elif isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("app.material"):
                teil = n.module.split(".")[-1]
                for a in n.names:
                    d = a.name if teil in ("services", "material") else teil
                    if d in DIENSTE and d != "rechte":
                        z[DIENSTE[d]] += 1
        if z:
            return z, "dienst"
        # Hilfsfunktionen, die die Testfunktion bzw. der assert ruft (Aufbau-Helfer wie neuer_artikel zählen so nur,
        # wenn sonst nichts da ist)
        for n in ast.walk(knoten):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id != getattr(knoten, "name", None):
                z.update(self.helfer(n.func.id))
        if z:
            return z, "helfer"
        for p in PFAD.findall(text):
            for wort, f in QUELLTEXT:
                if wort in p:
                    z[f] += 1
        if z:
            return z, "quelltext"
        return z, None

    def zeilen_csv(self):
        erg = []
        oben = [s for s in self.baum.body if isinstance(s, (ast.FunctionDef, ast.ClassDef))]
        for st in oben:
            funktionen = [st] if isinstance(st, ast.FunctionDef) else [m for m in st.body if isinstance(m, ast.FunctionDef)]
            for f in funktionen:
                arten = self.arten(f.body, self.modul_arten)
                f_z, f_grund = self.funktion_aus(f)
                for a in ast.walk(f):
                    if not isinstance(a, ast.Assert):
                        continue
                    text = self.quelle(a)
                    art = self.art_von(a, arten) or "Daten"
                    a_z, a_grund = self.funktion_aus(a)
                    if art == "Quelltext" and not a_grund:
                        w = wortfunktion(f.name, self.name)
                        z, grund = (collections.Counter({w: 1}), "name") if w else (collections.Counter(), None)
                    elif a_grund:
                        z, grund = a_z, a_grund
                    elif f_grund:
                        z, grund = f_z, f_grund
                    else:
                        z, grund = collections.Counter(), None
                    if z:
                        funktion = z.most_common(1)[0][0]
                    elif art == "Quelltext":
                        funktion, grund = "oberflaeche", "-"
                    else:
                        funktion = wortfunktion(f.name, self.name)
                        grund = "name" if funktion else "-"
                        funktion = funktion or ("oberflaeche" if art in ("Browser", "Quelltext") else "?")
                    if art == "Quelltext" and re.search(r"prefers-color-scheme|:root|onclick=|unsafe-inline|#[0-9a-fA-F]{6}\b",
                                                        text):
                        funktion = "regeln_quelltext?"
                    name = f.name if isinstance(st, ast.FunctionDef) else f"{st.name}.{f.name}"
                    ausdruck = " ".join(text.split())
                    erg.append([self.name, a.lineno, name, art, funktion, grund,
                                " ".join(f"{k}:{v}" for k, v in z.most_common()), ausdruck[:200], "", ""])
        # asserts auf Modulebene (selten)
        for st in self.baum.body:
            if isinstance(st, ast.Assert):
                erg.append([self.name, st.lineno, "<modul>", self.art_von(st, self.modul_arten) or "Daten",
                            wortfunktion(self.name) or "?", "name", "", " ".join(self.quelle(st).split())[:200], "", ""])
        return erg


def main():
    ziel = sys.argv[1] if len(sys.argv) > 1 else ZIEL
    namen = dateien()
    alle = []
    for n in namen:
        alle.extend(lade(n).zeilen_csv())
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with open(ziel, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["datei", "zeile", "testfunktion", "art", "funktion", "grundlage", "kandidaten", "ausdruck",
                    "status", "neu_in"])
        w.writerows(alle)
    arten = collections.Counter(r[3] for r in alle)
    funktionen = collections.Counter(r[4] for r in alle)
    gruende = collections.Counter(r[5] for r in alle)
    print(f"{len(namen)} Dateien ({sum(n.startswith('test_material') for n in namen)} test_material*), "
          f"{len(alle)} asserts → {ziel}")
    print("Art:        " + ", ".join(f"{k} {v}" for k, v in arten.most_common()))
    print("Grundlage:  " + ", ".join(f"{k} {v}" for k, v in gruende.most_common()))
    print("Funktion:")
    for k, v in funktionen.most_common():
        print(f"  {k:<20} {v:>6}")


if __name__ == "__main__":
    main()
