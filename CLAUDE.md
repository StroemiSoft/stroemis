# Hinweise für Claude

## Pull Requests

- Nach dem Öffnen eines Pull Requests sofort Auto-Merge einschalten, Methode „Merge-Commit“ (Wunsch des Nutzers vom
  21.11.2026). GitHub führt ihn dann von selbst zusammen, sobald die Pflichtprüfung `Tests` grün ist – ein Merge nach
  `main` rollt die Produktion aus (`.github/workflows/deploy.yml`).

## dev zieht mit

- Was nach `main` geht, kommt gleich danach auch nach `dev` (dev.strömis.de; Wunsch des Nutzers vom 21.11.2026). Seit dem
  08.12.2026 erledigt das `.github/workflows/deploy.yml` selbst: Erst nach grünen Tests auf `main` wird die Produktion
  ausgerollt, danach `dev` vorgespult und ausgerollt – nicht mehr von Hand pushen. Nur wenn der Lauf „Deploy“ die Warnung
  „dev nicht nachgezogen“ zeigt (`dev` hat eigene Commits), `main` von Hand in `dev` mergen.
- Lokal testen mit `python scripts/tests.py` (`--geaendert` für die eigenen Änderungen) – derselbe Lauf wie in GitHub.
- Nur wenn der Nutzer es ausdrücklich sagt, geht eine Änderung allein nach `dev` und nicht nach `main` – dann als Pull
  Request gegen `dev`.
