#!/usr/bin/env python3
"""Testsuite von strömis.de – derselbe Lauf lokal und in GitHub Actions (.github/workflows/tests.yml).

Jede tests/test_*.py läuft als eigenes Skript (python tests/<datei>.py, wie in README.md unter „Entwicklung ohne
Docker“), mehrere gleichzeitig, höchstens 15 Minuten je Datei. Was rot wird, läuft danach einmal allein nach: Ist es
dann grün, gilt die Datei als „wackelig“ – der Lauf bleibt grün, die Datei steht aber in der Zusammenfassung (und in
GitHub als Warnung), damit der Wackler behoben wird statt sich zu verstecken. Nur die Standardbibliothek.

  python scripts/tests.py                       # alles, je Kern eine Datei gleichzeitig
  python scripts/tests.py material wiki         # nur Dateien, deren Name eines der Wörter enthält
  python scripts/tests.py --geaendert           # nur, was die Änderungen gegenüber origin/main berühren
  python scripts/tests.py --teil 2/4            # Teil 2 von 4 (GitHub Actions), nach Laufzeit ausgeglichen
  python scripts/tests.py --liste --geaendert   # nur zeigen, welche Dateien laufen würden
  python scripts/tests.py --abdeckung           # dazu Testabdeckung von app/ (braucht das Paket coverage)

Laufzeiten: tests/laufzeiten.json (Sekunden je Datei, gemessen in GitHub Actions) verteilt die Dateien auf die Teile
und startet die langen zuerst; unbekannte Dateien zählen 60 s. --laufzeiten-schreiben trägt die Zeiten dieses Laufs ein.
Rückgabewert 0, wenn alles grün (oder wackelig) ist, sonst 1."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(WURZEL, "tests")
LAUFZEITEN = os.path.join(TESTS, "laufzeiten.json")
FRIST = 900                 # Sekunden je Datei, wie bisher in tests.yml
UNBEKANNT = 60              # angenommene Laufzeit einer Datei ohne Messung
IN_ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"


def alle_dateien():
    return sorted(n[:-3] for n in os.listdir(TESTS) if n.startswith("test_") and n.endswith(".py"))


def laufzeiten():
    try:
        with open(LAUFZEITEN, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def geaenderte_pfade(basis):
    """Dateien, die sich gegenüber dem gemeinsamen Vorfahren mit basis geändert haben – Commits und Arbeitskopie."""
    git = ["git", "-C", WURZEL]
    vorfahr = subprocess.run(git + ["merge-base", basis, "HEAD"], capture_output=True, text=True).stdout.strip()
    if not vorfahr:
        sys.exit(f"--geaendert: kein gemeinsamer Stand mit {basis} (erst „git fetch“?)")
    pfade = set()
    for befehl in (["diff", "--name-only", vorfahr], ["ls-files", "--others", "--exclude-standard"]):
        pfade.update(z for z in subprocess.run(git + befehl, capture_output=True, text=True).stdout.splitlines() if z)
    return sorted(pfade)


def importierer(module):
    """Testdateien, die eines der Module aus tests/ (Helfer wie mat_welt oder mat_stand) importieren – auch über
    Zwischenstufen (test_x importiert mat_welt, das aus mat_stand und mat_pflege weiterreicht)."""
    eigene = {n[:-3] for n in os.listdir(TESTS) if n.endswith(".py")}
    graph = {}
    for m in eigene:
        with open(os.path.join(TESTS, m + ".py"), encoding="utf-8") as fh:
            text = fh.read()
        graph[m] = {x for x in re.findall(r"^\s*(?:from|import)\s+(\w+)", text, flags=re.MULTILINE) if x in eigene and x != m}
    getroffen, neu = set(module), set(module)
    while neu:
        neu = {m for m, imp in graph.items() if m not in getroffen and imp & neu}
        getroffen |= neu
    return getroffen


def betroffene(pfade, dateien):
    """Testdateien zu geänderten Pfaden: geänderte Tests selbst, jeder Test, der eine geänderte Datei beim Namen
    nennt (app.css, material.js, pruefungen_import …), und jeder Test, der eine geänderte Datei aus tests/ importiert
    (Helfer wie mat_welt, einfuehrung_browser, mat_stand – auch über Zwischenstufen). Ändert sich etwas, das alle
    trifft (Abhängigkeiten, Dockerfile, Dateien in Unterordnern von tests/, dieses Skript), läuft alles."""
    alles = ("requirements.txt", "Dockerfile", "run.py", "app/__init__.py", "app/db.py", "app/auth.py",
             "app/templates/base.html", "app/static/js/common.js", "scripts/tests.py")
    if any(p in alles or (p.startswith("tests/") and p.count("/") > 1) for p in pfade):
        return list(dateien)
    geaendert = {os.path.basename(p)[:-3] for p in pfade if re.fullmatch(r"tests/\w+\.py", p)}
    gewaehlt = importierer(geaendert) if geaendert else set()
    namen = set()
    for p in pfade:
        if p.startswith("app/") or p.startswith("tests/") and not p.endswith(".py"):   # auch Vorlagen wie rundlauf.html
            name = os.path.basename(p)
            namen.add(name)
            if name.endswith(".py"):
                namen.add(name[:-3])
    if namen:
        muster = re.compile(r"(?<![\w-])(" + "|".join(re.escape(n) for n in sorted(namen, key=len, reverse=True))
                            + r")(?![\w-])")
        for d in dateien:
            with open(os.path.join(TESTS, d + ".py"), encoding="utf-8") as fh:
                if muster.search(fh.read()):
                    gewaehlt.add(d)
    return sorted(g for g in gewaehlt if g in dateien)


def teil(dateien, k, n, zeiten):
    """Teil k von n: die längsten Dateien zuerst, jede in den Teil mit der bisher kleinsten Summe."""
    summen, teile = [0.0] * n, [[] for _ in range(n)]
    for d in sorted(dateien, key=lambda d: (-zeiten.get(d, UNBEKANNT), d)):
        i = summen.index(min(summen))
        teile[i].append(d)
        summen[i] += zeiten.get(d, UNBEKANNT)
    return teile[k - 1]


ABDECKUNG = None            # Pfad der coverage-Einstellungen, wenn --abdeckung


def lauf(name, logs, umgebung):
    log = os.path.join(logs, name + ".log")
    t0 = time.time()
    befehl = [sys.executable, os.path.join("tests", name + ".py")]
    if ABDECKUNG:   # je Testdatei ein eigener Kontext – so zeigt die Auswertung, welche Zeilen nur sie abdeckt
        befehl[1:1] = ["-m", "coverage", "run", f"--rcfile={ABDECKUNG}", f"--context={name}"]
    with open(log, "w", encoding="utf-8") as fh:
        try:
            rc = subprocess.run(befehl, cwd=WURZEL, stdout=fh,
                                stderr=subprocess.STDOUT, env=umgebung, timeout=FRIST).returncode
        except subprocess.TimeoutExpired:
            fh.write(f"\n### Abgebrochen nach {FRIST} s ###\n")
            rc = 124
    return name, rc, time.time() - t0, log


def ende(log, zeilen):
    with open(log, encoding="utf-8", errors="replace") as fh:
        return "".join(fh.readlines()[-zeilen:])


def abdeckung_einrichten(logs):
    try:
        import coverage  # noqa: F401
    except ImportError:
        sys.exit("--abdeckung braucht das Paket coverage (pip install coverage) – nicht in requirements.txt, weil nur hier.")
    rc = os.path.join(logs, "coveragerc")
    with open(rc, "w", encoding="utf-8") as fh:
        fh.write(f"[run]\nsource = app\ndata_file = {os.path.join(logs, '.coverage')}\nparallel = True\n"
                 "omit =\n    app/static/*\n    app/templates/*\n    app/*/templates/*\n    app/*/static/*\n")
    return rc


def abdeckung_auswerten(rc, logs, zeiten):
    """Gesamt und je Datei von app/, die schwächsten Dateien, und Testdateien ohne eine Zeile, die nur sie abdecken –
    Kandidaten zum Zusammenlegen, keine zum Löschen: Sie prüfen oft andere Werte auf denselben Zeilen, oder CSS/JS."""
    import collections
    import coverage
    cov = coverage.Coverage(config_file=rc)
    cov.combine(data_paths=[logs], keep=False)
    cov.save()
    with open(os.path.join(logs, "abdeckung.txt"), "w", encoding="utf-8") as fh:
        gesamt = cov.report(file=fh, skip_empty=True, include=["*.py"])
    daten = cov.get_data()
    je_test, zeilen_je_datei = collections.defaultdict(set), {}
    for datei in daten.measured_files():
        if not datei.endswith(".py"):
            continue
        rel = os.path.relpath(datei, WURZEL)
        ausfuehrbar = cov.analysis2(datei)[1]
        gelaufen = daten.lines(datei) or []
        zeilen_je_datei[rel] = (len(ausfuehrbar), len(set(gelaufen)))
        for zeile, kontexte in daten.contexts_by_lineno(datei).items():
            for k in kontexte:
                if k:
                    je_test[k].add((rel, zeile))
    wie_oft = collections.Counter(x for s in je_test.values() for x in s)
    eigen = {t: sum(1 for x in s if wie_oft[x] == 1) for t, s in je_test.items()}
    print(f"\nAbdeckung app/: {gesamt:.1f} % (je Datei: {os.path.join(logs, 'abdeckung.txt')})")
    print("Schwächste Dateien:")
    for rel, (a, g) in sorted(zeilen_je_datei.items(), key=lambda x: x[1][1] / max(x[1][0], 1))[:8]:
        print(f"  {100 * g / max(a, 1):5.1f} %  {rel} ({a - g} Zeilen ohne Test)")
    ohne = sorted((t for t, n in eigen.items() if n == 0), key=lambda t: -zeiten.get(t, UNBEKANNT))
    print(f"{len(ohne)} Testdateien ohne eigene Zeile (Zusammenlegen prüfen, nicht blind löschen):")
    for t in ohne[:15]:
        print(f"  {t} ({zeiten.get(t, UNBEKANNT)} s)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("filter", nargs="*", help="nur Dateien, deren Name eines dieser Wörter enthält")
    ap.add_argument("--geaendert", nargs="?", const="origin/main", metavar="BASIS",
                    help="nur Tests zu den Änderungen gegenüber BASIS (Vorgabe origin/main)")
    ap.add_argument("--teil", metavar="K/N", help="nur Teil K von N (nach Laufzeit ausgeglichen)")
    ap.add_argument("--jobs", "-j", type=int, default=os.cpu_count() or 2, help="gleichzeitige Dateien (Vorgabe: Kerne)")
    ap.add_argument("--wiederholen", type=int, default=1, metavar="N", help="rote Dateien N-mal allein nachlaufen lassen")
    ap.add_argument("--logs", metavar="ORDNER", help="Protokolle hierhin (Vorgabe: neuer Ordner unter /tmp)")
    ap.add_argument("--liste", action="store_true", help="nur die Auswahl zeigen, nichts ausführen")
    ap.add_argument("--laufzeiten-schreiben", action="store_true", help="gemessene Zeiten in tests/laufzeiten.json")
    ap.add_argument("--echtes-hashing", action="store_true", help="Passwörter wie in der Produktion (scrypt) hashen")
    ap.add_argument("--abdeckung", action="store_true", help="Testabdeckung von app/ messen (Paket coverage)")
    a = ap.parse_args()

    dateien = alle_dateien()
    if a.filter:
        dateien = [d for d in dateien if any(f in d for f in a.filter)]
    if a.geaendert:
        pfade = geaenderte_pfade(a.geaendert)
        dateien = betroffene(pfade, dateien)
        print(f"{len(pfade)} geänderte Pfade gegenüber {a.geaendert} → {len(dateien)} Testdateien")
    zeiten = laufzeiten()
    if a.teil:
        k, n = (int(x) for x in a.teil.split("/"))
        if not 1 <= k <= n:
            sys.exit("--teil K/N mit 1 ≤ K ≤ N")
        dateien = teil(dateien, k, n, zeiten)
    dateien.sort(key=lambda d: (-zeiten.get(d, UNBEKANNT), d))   # lange zuerst: kein Nachzügler am Ende
    if a.liste or not dateien:
        print("\n".join(dateien) if dateien else "Keine Testdatei ausgewählt.")
        return 0

    logs = a.logs or tempfile.mkdtemp(prefix="stroemis-tests-")
    os.makedirs(logs, exist_ok=True)
    global ABDECKUNG
    if a.abdeckung:
        ABDECKUNG = abdeckung_einrichten(logs)
    # tests/lauf/sitecustomize.py: billiges Passwort-Hashing nur im Testlauf (Begründung dort).
    einschub = os.path.join(TESTS, "lauf")
    umgebung = dict(os.environ, PYTHONUNBUFFERED="1",
                    PYTHONPATH=os.pathsep.join(p for p in (einschub, os.environ.get("PYTHONPATH", "")) if p))
    if a.echtes_hashing:
        umgebung["PYTHONPATH"] = os.environ.get("PYTHONPATH", "")
    print(f"{len(dateien)} Testdateien, {a.jobs} gleichzeitig, Protokolle in {logs}", flush=True)
    t_start, gemessen, rot = time.time(), {}, []
    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
        for f in as_completed([pool.submit(lauf, d, logs, umgebung) for d in dateien]):
            name, rc, dauer, _ = f.result()
            gemessen[name] = round(dauer)
            print(f"{'ok ' if rc == 0 else 'ROT'}  {name} ({dauer:.0f} s{'' if rc == 0 else f', Rückgabewert {rc}'})",
                  flush=True)
            if rc:
                rot.append(name)

    wackelig = []
    for runde in range(a.wiederholen):
        if not rot:
            break
        print(f"\nNachlauf {runde + 1}: {len(rot)} rote Dateien einzeln", flush=True)
        noch = []
        for name in sorted(rot):
            os.replace(os.path.join(logs, name + ".log"), os.path.join(logs, f"{name}.rot{runde + 1}.log"))
            _, rc, dauer, _ = lauf(name, logs, umgebung)
            print(f"{'ok ' if rc == 0 else 'ROT'}  {name} (allein, {dauer:.0f} s)", flush=True)
            (wackelig if rc == 0 else noch).append(name)
        rot = noch

    for name in wackelig:
        meldung = f"{name} war erst rot und allein grün – wackelig, bitte beheben (Protokoll: {name}.rot1.log)"
        print(f"::warning title={name}::{meldung}" if IN_ACTIONS else f"WACKELIG  {meldung}")
    for name in rot:
        log = os.path.join(logs, name + ".log")
        if IN_ACTIONS:
            print(f"::group::{name} – letzte 300 Zeilen\n{ende(log, 300)}::endgroup::")
            print(f"::error title={name}::{name} ist rot (Protokoll oben aufklappen)")
        else:
            print(f"\n===== {name} – letzte 60 Zeilen ({log}) =====\n{ende(log, 60)}")

    if ABDECKUNG:
        abdeckung_auswerten(ABDECKUNG, logs, zeiten)
    if a.laufzeiten_schreiben and not ABDECKUNG:   # unter coverage laufen die Dateien langsamer
        zeiten.update(gemessen)
        with open(LAUFZEITEN, "w", encoding="utf-8") as fh:
            json.dump(dict(sorted(zeiten.items())), fh, indent=1, ensure_ascii=False)
            fh.write("\n")
    minuten = (time.time() - t_start) / 60
    print(f"\n{len(dateien)} Dateien in {minuten:.1f} min: {len(dateien) - len(rot) - len(wackelig)} grün, "
          f"{len(wackelig)} wackelig, {len(rot)} rot.")
    if IN_ACTIONS and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(f"**{len(dateien)} Dateien, {minuten:.1f} min** – rot: {', '.join(rot) or 'keine'}; "
                     f"wackelig: {', '.join(wackelig) or 'keine'}\n")
    return 1 if rot else 0


if __name__ == "__main__":
    shutil.which("git") or sys.exit("git fehlt")
    sys.exit(main())
