/* Kleines Wörterbuch der Oberfläche (UI/UX-Audit 11.12.2026, S11): Wörter, die in allen Modulen gleich heißen sollen, an
   einer Stelle – Knopfwörter nach der Knopfregel (README, Designsprache) und das Muster der Rückfrage (A4: Der Titel ist
   die Frage, darunter die Folge in einem Satz, ohne Nullposten; Endgültiges bestätigt der rote Rahmenknopf). Geladen vor
   common.js (base.html); dort als S.texte. Neue Wörter nur, wenn sie wirklich in mehreren Modulen wiederkehren –
   Wortlaut einzelner Stellen bleibt bei der Stelle.

   frage(was, tun): „Konto „Name“ löschen?“ – was ist der Gegenstand samt Namen (mit Anführungszeichen „…“, Eingaben
   vorher nicht escapen: S.confirm escapet), tun das Verb im Infinitiv (Vorgabe „löschen“).
   anzahl(n, eins, viele): „1 Bild“, „3 Bilder“ – null ergibt "" (kein Nullposten in Folgesätzen). */
window.STROEMIS_TEXTE = Object.freeze({
  anlegen: "Anlegen",
  loeschen: "Löschen",
  abbrechen: "Abbrechen",
  verwerfen: "Verwerfen",
  speichern: "Speichern",
  schliessen: "Schließen",
  weiterBearbeiten: "Weiter bearbeiten",
  frage: (was, tun = "löschen") => `${String(was || "").trim()} ${tun}?`,
  anzahl: (n, eins, viele) => (n ? `${n} ${n === 1 ? eins : viele}` : ""),
});
