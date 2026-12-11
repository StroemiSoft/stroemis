# Changelog: Bereich „Prüfungen“ (Stand 27.09.2026)

Erweiterung von strömis.de um Lehrgänge, Teilnehmende, Voraussetzungen, Prüfungsleistungen, Bewertungen mit
Stoppuhr, Nachprüfungen, Medien und eine Mängelübersicht für Feedbackrunden – nur für Nutzer mit dem neuen
Zusatzrecht „Prüfer“.

## UI/UX-Audit – Grundlage Gestaltung (11.12.2026)

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md (alle Module); hier, was die Riegenkarten betrifft. Kein Schema.
- Teilnehmerbild ohne Foto grau mit anthrazitfarbenen Initialen statt hellrot (DS-08) – in der Matrix stand der rote
  Kreis neben roten Mängeln.
- „in Arbeit“ in der Matrix ist das Zeichen `in-arbeit` aus dem gemeinsamen Satz (DS-04; vorher per CSS gezeichnet).
- Zwischentitel der Dialoge (Bewertung, Import) als `.zwischentitel` (DS-03; vorher eigene Größe .95rem, Sperrung .04em).
- Reiter des Lehrgangs mit dem gemeinsamen Randhinweis `.rollrand`/`S.rollrand` (DS-15; vorher eigene Maske).
- Kästchen der Vorbereitung (`.vk-zeile`) immer 24 px (`--kaestchen`, LS-13); die Haken der Voraussetzungen bleiben 44 px.
- Fokus des Teilnehmerbilds und der gewählten Ausbilder mit `--fokus-linie`; z-index und Schriftgrößen über die Tokens.

## UI/UX-Audit, Paket P1 „Datenverlust und Fehlbedienung“ (11.12.2026)

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md (alle Module); hier, was die Riegenkarten betrifft. Kein Schema.
- **Rollstand (L4-01):** Die Lehrgangsseite behält beim Neuzeichnen den senkrechten Rollstand – nach jedem Häkchen
  „Voraussetzung“, jeder Bewertung, nach Speichern oder Löschen von Teilnehmenden und nach ↑/↓. Vorher stand man danach
  wieder oben (Telefon 1399 → 0), das Kästchen mit dem Fokus außerhalb des Bildes. Das Gegenstück dessen, was man
  angetippt hat (Name, Häkchen, Zelle – gleiche `data-`Angaben), bleibt im Bild, auch wenn sich darüber etwas verschoben
  hat; bei offenem Dialog erst nach dem Schließen.
- **Foto im Bewertungsdialog (L4-G01):** Vor dem Hochladen geht kein PUT ohne Änderung mehr hinaus. Vorher löschte er
  einen leeren Versuch in Arbeit (Foto hochgeladen und im Leuchtkasten wieder gelöscht), und das nächste Foto wurde still
  nicht hochgeladen. Jetzt: offene Eingaben speichern, ohne Versuch einen anlegen, dann hochladen; fehlt die Kennung
  trotzdem, meldet es ein Fehler am Knopf (`S.fehlschlag`) statt still abzubrechen. „Alles entfernt – kein Versuch
  gespeichert“ steht grau, nicht grün. Lehnt der Server die Dateien eines eben dafür angelegten Versuchs alle ab
  (Dateityp) oder bricht das Hochladen ab, wird der leere Versuch gleich wieder entfernt (PUT ohne Felder, der Server
  löscht nur einen ganz leeren Versuch in Arbeit) – vorher blieb die Zelle „in Arbeit“, ohne dass etwas erfasst war
  (Prüfung P1-A02, bestand schon vor P1).
- **Tab im Editor „Beschreibung“ (L4-03):** Tab und Umschalt+Tab verlassen den Editor außerhalb von Listen und Tabellen
  (weiter zu Kriterien und „Anlegen“); Einrücken in Listen bleibt, Esc unverändert.
- **„Änderungen verwerfen?“ im Leistungsdialog (Nachtrag, Frage 8a – Entscheidung des Nutzers vom 11.12.2026):** Im
  Dialog „Prüfungsleistung anlegen/bearbeiten“ (Lehrgang und Katalog; nur dieser Dialog, alle anderen bleiben) fragen Esc
  – auch aus der Beschreibung –, „Abbrechen“ und Zurück nach, wenn etwas geändert ist: „Änderungen verwerfen?“ mit
  „Weiter bearbeiten“ (vorausgewählt, auch Esc) und „Verwerfen“ – wie die Rückfragen des Strömipedia-Editors (F11).
  „Weiter bearbeiten“ behält alles und setzt den Fokus zurück, wo er vorher stand (auch in die Beschreibung, mit der
  Schreibmarke); „Verwerfen“ schließt, ohne etwas zu speichern. Geändert heißt: Bezeichnung, Zeitansatz oder Beschreibung
  weichen vom Stand beim Öffnen ab, beim Anlegen auch der Entwurf der Kriterien, dazu ein angefangenes „Neues Kriterium“;
  auf den alten Wert zurückgetippt gilt als unverändert. Die Kriterien einer bestehenden Leistung zählen nicht – sie
  werden beim Verlassen des Felds gespeichert, „Verwerfen“ nähme sie nicht zurück. Ohne Änderungen schließt Esc sofort
  wie bisher; ✕ und Klick auf den Hintergrund hat dieser Dialog nicht. Esc fängt der Dialog (und die Rückfrage) schon
  beim Tastendruck ab: Eine Rückfrage, die ohne Klick oder Tippen davor aufgeht, legen Chromium, Firefox und WebKit mit
  dem Dialog darunter zusammen – das dritte Esc in Folge schloss sonst beide, samt Änderungen. Test:
  `tests/test_ux_p1n_riegen.py`.
- **Nachbesserung nach den Prüfungen des Nachtrags (P1N, 11.12.2026):**
  - Die Rückfrage nennt die Folge: beim Anlegen „Die Prüfungsleistung ist noch nicht angelegt – deine Eingaben gehen
    verloren.“, beim Bearbeiten „Deine Änderungen an dieser Prüfungsleistung gehen verloren. Bereits gespeicherte
    Kriterien bleiben.“ (V01; vorher nur Überschrift und Knöpfe).
  - Esc im Namen eines Kriteriums einer bestehenden Leistung nimmt eine Umbenennung erst zurück, ohne zu speichern; das
    nächste Esc gilt dem Dialog (V02). Vorher schloss Esc den Dialog, das Feld verlor den Fokus und speicherte – Esc wirkte
    dort wie „Speichern“.
  - Während „Speichern“ läuft, fragen Esc, „Abbrechen“ und Zurück nicht und schließen nicht; ist das Speichern fertig,
    schließt der Dialog von selbst, nach einem Fehler fragen sie wieder wie sonst (A01). Vorher kam „Änderungen
    verwerfen?“ auch während des Speicherns: „Verwerfen“ schloss, gespeichert wurde trotzdem; blieb die Rückfrage stehen,
    schloss das Ende des Speicherns den Dialog darunter, und die Rückfrage stand allein. Schließt der Dialog, geht eine
    noch offene Rückfrage mit zu.
  - Test ergänzt (A02): Esc aus der unveränderten Beschreibung schließt, nur der Zeitansatz geändert fragt, Esc im
    Kriterium, verzögertes und gescheitertes Speichern. Die statische Prüfung N3 in `test_module_vor_merge` prüft wieder
    nur den Esc-Weg im Editor (seit `verwerfenFragen` dahinter steht, war sie immer erfüllt).
- **Knopfzeile über der Beschreibung (gefunden bei der Geräteprobe des Nachtrags, bestand schon vorher):** Der Text des
  Editors trägt aus Toast UI `z-index: 20` und lag damit über der klebenden Knopfzeile des Dialogs (`z-index: 2`). Stand
  die Beschreibung beim Rollen hinter der Knopfzeile – etwa auf dem aufgeklappten Fold (717 × 512) –, traf ein Tipp auf
  „Abbrechen“ oder „Anlegen“ den Text (Chromium, Firefox, WebKit). Jetzt `z-index: auto` für `.md-editor
  .toastui-editor-contents` (pruefungen.css).

## Nachtrag (02.11.2026): Kleinigkeiten aus dem Artikel-Nachzug

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md (alle Module); hier, was die Riegenkarten betrifft. Kein Schema.
- Leistungsdialog bei eingefrorenen Bewertungen (`kriterien_eingefroren` beim Öffnen): Bezeichnung, Zeitansatz,
  Beschreibung und Kriterien nur zum Lesen, darüber der Satz über der Knopfzeile (`LEISTUNG_EINGEFROREN`), „Speichern“
  ausgegraut mit `aria-disabled` – vorher erst 409 nach dem Klick. Begründung: `update_leistung` sperrt alle drei Felder
  mit derselben Bedingung wie die Kriterien, änderbar bleibt nichts.
- Hilfetext im Ausbilder-Dialog: „über Namen oder vollständige E-Mail-Adresse“ (wie die Suche und ihr aria-label).
- Anleitung als „i“ an der Überschrift von Lehrgangsliste, Lehrgangsseite und Katalogseite statt des Textlinks
  „Anleitung“ (alle Module, Nachtrag Punkt 11); die Sonderregel für die Lehrgangsseite am Telefon (Link unter dem Titel)
  entfällt.

## Anleitungsverweise und Nachträge aus den Modul-Artikeln (01.11.2026)

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md (alle Module); hier, was die Riegenkarten betrifft. Kein Schema.
- „Anleitung“ hinter dem Titel von Lehrgangsliste, Lehrgangsseite und Katalogseite, „Mehr dazu in der Strömipedia“ in
  den sieben „i“ – Ziele im Artikel „Riegenkarten“ (Titel und Anker in README „Verweise auf die Anleitung“).
- Import als neuer Lehrgang: Wer importiert, wird Leitung – auch mit Stufe Verwaltung (Entscheidung des Nutzers).
- Kriterien einer Leistung mit eingefrorenen Bewertungen: neu anlegen und umsortieren jetzt wie Ändern und Löschen 409
  (`KRITERIEN_EINGEFROREN`); `leistungen[].kriterien_eingefroren`; der Dialog zeigt die Kriterien nur zum Lesen und einen
  Satz statt „Kriterium anlegen“ (Entscheidung des Nutzers).
- „je Leistung“: „mangelhaft Kriterien 2/3“ bricht in der Zelle um statt über den Rand zu laufen; Import-Vorschau mit
  Abstand über „Spalten und Zuordnung“.

## Nachtrag (01.11.2026): Hinweiskästen über die ganze Breite

Entscheidung des Nutzers „Kästen über die ganze Breite“ (ersetzt aus V10 „der Kasten darf schmaler sein“): Hinweiskästen
(`.notice`, etwa „2 Voraussetzungen sind noch nicht erfüllt.“ in der Bewertung je Teilnehmende) laufen über die volle
Breite der Spalte, ihr Inhalt bleibt höchstens 100ch (rund 120 Zeichen je Zeile) – über die gemeinsame Regel in app.css
(Einzelheiten: CHANGELOG-Material.md, gleichnamiger Abschnitt). pruefungen.css begrenzt nur noch die Hilfetexte
(`.pruef .help`). Bei 1280 px endete der Kasten vorher 391 px vor dem rechten Rand der Spalte, ab 1780 px 726 px.

## Gerätetest 01.11.2026 – Teil 3 (Riegenkarten)

Wunsch des Nutzers: „Nimm diesen UI/UX Test und setze die Findings um.“ (Gerätetest auf Pixel 8 Pro, Pixel 10 Pro Fold,
Vale V12X, Galaxy Tab S6 Lite; Auftrag planung/geraetetest/auftrag_geraetetest.md, Teil 3). Nur Oberfläche, kein Schema.
- **B2** „Voraussetzungen“ in den Karten der Teilnehmenden (Telefon) ist eine erkennbare Zeile zum Aufklappen: Pfeil,
  Rahmen, rechts „4 von 6 erfüllt“ (rot, solange etwas offen ist); bei offenen Voraussetzungen aufgeklappt. Wer auf- oder
  zuklappt oder darin abhakt, behält den Zustand beim Neuzeichnen. Der Pfeil wird selbst gezeichnet (wie beim
  Aufklapper der Leitstelle) – auch an „Beschreibung“, „Prüfungsbeschreibung“ und „Frühere Stände“, wo ihn die
  Fingerregel (summary als flex) ebenfalls verschluckte.
- **B3/Q3** Lehrgangsseite: Die Reiter kleben unter der Kopfleiste (Höhe gemessen – rollt die Kopfleiste mit, ganz oben);
  ein Reiterwechsel weit unten beginnt unter ihnen. Status, Nummer, Datum, Ort, Leitung, Beschreibung und Fortschritt
  stehen am Telefon und bei weniger als 600 px Höhe in der zugeklappten Zeile „Angaben zum Lehrgang“; „Bearbeiten“ und
  „Import“ im Menü „Mehr“ der Seite (am Telefon neben dem Titel). Erster Bildschirm 448 × 891: Reiter bei 279 px statt
  435 px (im Test mit Leitung und langer Beschreibung rund 900 px), 947 × 364: bei 258 px statt nach dem Rollen.
- **F2** Lehrgangsliste: Statusspalte fest 9,5 em, die Marke bricht nicht mehr („abgeschlo/ssen“); offene Mängel und
  Teilnehmende mit offenen Voraussetzungen stehen unter dem Titel statt in der Fortschrittsspalte.
- **W1** Ohne Netz: Ein Häkchen, dessen Anfrage scheitert, springt zurück, die Meldung heißt „Nicht gespeichert – keine
  Verbindung.“ (auch Bewertung, Kommentar, Lehrgangsergebnis, Reihenfolgen); keine Warteschlange. Solange die Antwort
  fehlt (Funkloch, die Anfrage hängt), steht unter dem Kasten „Wird gespeichert …“, nach zehn Sekunden „Noch nicht
  gespeichert – keine Antwort vom Server“ – vorher sah das Häkchen gespeichert aus.
- **W2** Abhaken meldet „Gespeichert – Name: „Voraussetzung“ erfüllt/nicht erfüllt“ (Toast mit role="status"); der Fokus
  bleibt auf dem Kasten. Die Zuschreibung unter dem Häkchen (Telefon) in 14 px statt 12 px.
- **W4** Kriterien im Bewertungsdialog nennen ihren Zustand im Namen („Kriterium: nicht erfüllt“) statt aria-pressed
  (kannte nur zwei Zustände); ein Wechsel wird angesagt.
- **B11** Überschriften in den Beschreibungen der Prüfungsleistungen kommen drei Stufen tiefer an (H1 → H4), leere fallen
  weg.
- **FT6** „Lehrgang anlegen“ öffnet den Reiter „Teilnehmende“ mit „Noch niemand eingetragen“ und dem Weg zum Import;
  „Lehrgang angelegt“ erscheint auf der neuen Seite. „Alle Bewertungen“ ohne gewählte Person meldet am Feld
  „Teilnehmende“, ohne Teilnehmende gibt es den Knopf nicht. „Verlauf“ steht erst da, wenn es einen gibt (ausgegraut
  ohne Grund wirkte er kaputt).
- **FT7** Die Pflichtfelder der Riegenkarten melden schon über S.feldFehler (aria-describedby, Fokus); role="alert" kommt
  mit Teil 1. Neu am Feld statt als Toast: „Bitte „bestanden“ oder „mangelhaft“ wählen.“ und die Kommentar-Pflicht aus
  der Antwort des Servers.
- **FT4** Erfolgsmeldungen für bisher stille Schreibvorgänge: Reihenfolge (Katalog, Lehrgang, Voraussetzungen,
  Kriterien), Voraussetzung und Kriterium angelegt/gelöscht, „Lehrgang angelegt“. „Umbenannt“ (Voraussetzung) gab es
  schon.

**Bestätigt am 02.11.2026** (Nutzer: „Alles offene bestätigen“ – die offenen „Bitte bestätigen“ aus
`planung/geraetetest/bericht_teil3.md`, wie gebaut):
- W1: der Wortlaut „Wird gespeichert …“ bzw. nach zehn Sekunden „Noch nicht gespeichert – keine Antwort vom Server“,
  ohne Abbruch der hängenden Anfrage.
- B3: „Bearbeiten“ und „Import“ stehen auch am Rechner im Menü „Mehr“.
- B2: Karten mit offenen Voraussetzungen stehen aufgeklappt.
- W4: der Zustand im Namen („Kriterium: nicht erfüllt“) statt `aria-pressed="mixed"`.

## Nachtrag (01.11.2026): Ausbilder nur noch mit Konto

Wunsch des Nutzers: „Entferne die Freitext-Ausbilder in der Riegenkarte, entweder Personen haben einen Account und
mindestens das Recht Mitglied, oder machen keine Lehrgänge.“ – Vorschlag bestätigt, „aber ohne Text in der
Beschreibung“.
- Lehrgang anlegen/bearbeiten: Ausbilder nur aus den Konten mit Stufe in den Riegenkarten (Suche nach Name oder
  E-Mail-Adresse), kein freier Name und kein Häkchen „extern“ mehr; Funktion und „Leitung“ bleiben je Ausbilder, die
  anlegende Person bleibt Leitung. Der Server lehnt anderes mit Klartext an der Zeile ab.
- Ein eingetragenes Konto ohne Stufe (oder deaktiviert) bleibt stehen und ist markiert („ohne Zugriff – Stufe in der
  Leitstelle vergeben“); es sieht den Lehrgang nicht. Ein gelöschtes Konto verschwindet aus den Lehrgängen.
- Excel-Import: Ausbilder per E-Mail-Adresse, sonst per eindeutigem Namen einem Konto zugeordnet; die übrigen stehen in
  Vorschau und Ergebnis als „Nicht übernommen – kein Konto mit Riegenkarten-Stufe“.
- Bestand: Schritt 34 verknüpft eindeutig passende Freitext-Ausbilder und entfernt die übrigen – ohne Text in der
  Beschreibung, nur das Startprotokoll nennt sie (README „Ausbilder nur mit Konto“, vorher in der Produktion mit
  Konten versehen).
- Kopf des Lehrgangs und Druckansichten nennen Leitung und Referierende mit den Namen der Konten.

## Nachtrag (01.11.2026): Stufe „Redakteur“, Sichtbarkeit und eigene Kataloge

Wunsch des Nutzers (28.10.2026: „So machen wir es. Nenne es analog Redakteur“; Entscheidungen „Bestätigt“, „Ja / Ja /
ja“ und 6A vom 01.11.2026):
- **Mitglied** sieht nur noch die Lehrgänge, in denen es mit seinem Konto als Ausbilder eingetragen ist, und bewertet
  dort (Versuche, Haken, Medien, Kommentar); fremde Lehrgänge samt Teilnehmenden, Bewertungen, Medien, Mängeln und
  Druckansicht antworten 404. Es legt keine Lehrgänge an und sieht keine Kataloge.
- **Redakteur** legt Lehrgänge an (wird Leitung), kopiert und importiert als neuen Lehrgang, sieht alle Kataloge und
  nutzt sie als Vorlage, legt eigene Kataloge an und pflegt nur diese.
- **Leitung** bleibt die Rolle je Lehrgang: Ein Redakteur kann ein Mitglied als Leitung eintragen; es pflegt dann diesen
  Lehrgang (auch Import hinein und dessen Vorschau), kopiert ihn aber nicht. Bestehende Leitungen behalten ihre
  Lehrgänge.
- **Verwaltung** wie bisher: alle Lehrgänge, alle Kataloge (auch solche ohne Ersteller).
- Bestehende Mitglieder bleiben Mitglied. Freitext-Ausbilder ohne Konto sehen nichts; Lehrgänge nur mit ihnen sieht
  danach nur Leitung und Verwaltung (Inbetriebnahme: Ausbilder mit Konten verknüpfen, README Schritt 7).
- Siehe CHANGELOG-Material.md, „Stufe Redakteur (Schritt 33)“.

## Nachtrag (26.10.2026): Das Modul heißt „Riegenkarten“

Wunsch des Nutzers („Prüfungen in Riegenkarten umbenennen“): Reiter, Seitentitel, Überschrift der Lehrgangsliste,
Spalte der Rechte-Matrix, Einstellungsgruppe („Diktieren per Mikrofon“) und die Zugangsmeldung („Für dein Konto sind die
Riegenkarten nicht freigeschaltet.“ statt „Nur für Prüfer“) heißen jetzt „Riegenkarten“. Die Seiten liegen unter
`/riegenkarten`, `/riegenkarten/kataloge[/<id>]`, `/riegenkarten/<id>[/druck]`; die alten Adressen `/pruefungen…`
leiten dauerhaft weiter (301, Abfrage bleibt). Innerhalb des Moduls bleiben die Begriffe (Lehrgang, Katalog, Prüfungen
abnehmen, Prüfer, Prüfungsleistung), ebenso der interne Schlüssel `pruefungen`, die Schnittstelle `/api/pruefungen/…`
und die Medien unter `/media/pruefung/…`. Siehe CHANGELOG-Material.md, „Neue Modulnamen“.

## Nachtrag (25.10.2026): Beispieldaten-Skript entfernt

- `scripts/beispieldaten.py` entfernt (Wunsch des Nutzers, 25.10.2026) – Testdaten für den Prüfungsbereich gibt es nur
  noch über die Tests.

## Nachtrag (20.10.2026): Knöpfe „… anlegen“ statt „+ …“

App-weit einheitlich: „Lehrgang anlegen“, „Katalog anlegen“, „Prüfungsleistung anlegen“, „Teilnehmende:n anlegen“,
„Kriterium anlegen“, „Person anlegen“ und in der leeren Kommentarzelle „Kommentar anlegen“. Auf dem Telefon (bis 600 px)
kurz „+ Lehrgang“ usw.; Screenreader lesen immer den vollen Namen (siehe CHANGELOG-Material.md, Wünsche vom 20.10.2026).

## Nachtrag (19.10.2026): Importgrenzen schon vor dem Laden – verbundene Zellen, Links, Kommentare

Befund der Sicherheitsprüfung zum Bestandsimport im Modul Material, der den Excel-Import hier genauso traf: openpyxl
legt schon beim Laden der Arbeitsmappe ein Zellobjekt für jedes Feld eines Bereichs verbundener Zellen
(`<mergeCell ref="A3:KN20000"/>`), eines Links und eines Kommentars an, dazu eines je `<c/>` – auch leer. Eine 5-KB-Datei
kostete so 1,6–2,8 GB und bis 76 s, ein Bereich bis XFD1048576 den ganzen Arbeitsprozess; die Grenzen aus dem Nachtrag
vom 15.10. greifen erst nach dem Laden. Neu zählt `_blaetter_vorpruefen` (in `_arbeitsblatt` zwischen
`_archiv_pruefen` und `load_workbook`, gemeinsam mit dem Bestandsimport) jeden XML-Teil des Archivs mit demselben
Parser wie openpyxl, ohne etwas aufzubauen: Zellen, Zeilen und Bereichsflächen zusammen höchstens 500.000, kein Bereich
über Zeile 20.000 oder Spalte 300 hinaus, höchstens 20 Arbeitsblätter und 5 Mio. XML-Elemente insgesamt
(`MAX_XML_ELEMENTE`). Abgelehnt wird mit Klartext (400), in unter einer halben Sekunde; eine Liste mit verbundenen
Kopfzellen und Links bleibt lesbar, sonst ändert sich am Import nichts – außer dass weitere Blätter mitzählen
(openpyxl lud sie schon immer vollständig, auch wenn nur das erste mit Inhalt gelesen wird). Abgesichert durch `test_grenzen_vor_dem_laden`
(`tests/test_pruefungen_import.py`, Dateien aus `xlsx_bomben` – auch mit Präfix, Zeichenreferenz, UTF-16, Entität und
Blatt unter fremdem Pfad).

## Nachtrag (16.10.2026): Rechte-Matrix statt Prüfer-Häkchen

Das Zusatzrecht `is_pruefer` ist in der Rechte-Matrix aufgegangen (`users.recht_pruefungen`, siehe `auth.MODULE`):
Stufe 1 „Mitglied“ ist der bisherige Prüfer, Stufe 2 „Verwaltung“ pflegt zusätzlich die Kataloge und leitet jeden
Lehrgang – das war vorher an die Administratorrolle gebunden. Verwaltung im Modul Verwaltung schließt Prüfungen ein;
ein Administrator braucht das Häkchen also nicht mehr. Die Umstellung überträgt das Häkchen einmalig (Nacharbeit in
`db.MIGRATIONS`), die Spalten `role` und `is_pruefer` fallen danach. Schnittstelle: `public_user` liefert `rechte`
statt `role`/`is_pruefer`; `PUT /api/admin/users/<id>` nimmt `{"rechte": {"pruefungen": 0|1|2}}`. Oberfläche:
`istAdmin()` in pruefungen.js fragt `rechte.pruefungen === 2`.

## Nachtrag (15.10.2026): Sicherheits-Review – Importgrenzen, Namensvettern, Einfrieren, Wettläufe

Befunde eines Sicherheits-Reviews des Prüfungsmoduls, behoben in `api_pruefungen.py` und `pruefungen_import.py` und
abgesichert durch `test_sicherheit` (`tests/test_pruefungen.py`) sowie `test_grenzen` und `test_leitungsrolle`
(`tests/test_pruefungen_import.py`). Oberfläche und Schema unverändert.

- **Import-Grenzen gegen dünn besetzte und aufgeblasene Dateien.** openpyxl legt beim Durchlaufen eines Blatts für
  jedes Feld im Rechteck „höchste Zeile × höchste Spalte“ ein Zellobjekt an – eine 5-KB-Datei mit einer einzigen Zelle
  in Zeile 3000/Spalte 300 kostete 900.000 Zellen und 230 MB, eine Zelle in XFD1048576 den ganzen Arbeitsprozess.
  Jetzt wird das Rechteck vor dem Durchlaufen gemessen: höchstens 20.000 Zeilen, 300 Spalten und 500.000 Felder je
  Arbeitsmappe (gemessen ≈ 125 MB und 1 s; 2 Millionen wären 490 MB), höchstens 20 Arbeitsblätter. Davor prüft der
  Import das ZIP-Archiv selbst: höchstens 500 Einträge und 200 MB entpackt – die 25-MB-Uploadgrenze galt nur für das
  komprimierte Archiv, XML lässt sich hundertfach verdichten. Außerdem höchstens 2.000 Datenzeilen je Import und 50
  Spalten mit weiteren Angaben (der Rest wird „ignorieren“ und gemeldet); Spaltentitel werden auf 100, Werte auf 500
  Zeichen gekürzt – auch beim Zusammenführen mit älteren Zusatzangaben am Datensatz. Alle Grenzen sind benannte
  Konstanten (`MAX_*`) in `pruefungen_import.py`; Überschreitungen ergeben 400 mit Klartext, der sagt, was zu tun ist.
- **Namensvettern beim Import.** Stand eine Person ohne Geburtsdatum im Lehrgang und brachte die Datei zwei
  gleichnamige Zeilen mit verschiedenen Geburtsdaten, hat die erste Zeile die Person samt Geburtsdatum übernommen und
  die zweite ihre Haken dazugeschrieben. Der Abgleich läuft jetzt vor dem Schreiben über alle Zeilen
  (`_treffer_im_bestand`): Mehrere Dateizeilen auf dieselbe Person gelten wie bisher „eine Zeile auf mehrere
  Personen“ als mehrdeutig – Warnung in Vorschau und Übernahme, keine der Zeilen wird übernommen, bis das
  Geburtsdatum im Lehrgang ergänzt ist.
- **Leitung nur als ganzes Wort.** Fehlt in einem Aufruf das Kennzeichen `ist_leitung` (und bei der Leitung aus der
  Importdatei), entschied der Teilstring „leit“ – „Begleitung“ oder „Anleitung Knoten“ wurden Leitung. Jetzt zählt eine
  Wortliste (Lehrgangsleitung, Leitung, Leiter/Leiterin samt Genderformen, Ltg, LGL), und jedes Wort der Funktion
  muss ganz passen: „Leitung und Prüfer“ zählt, „Begleitung“ nicht (`_ist_leitungsfunktion`, gleiche Regel in
  `pruefungen_import.ist_leitungsrolle`). Das Kennzeichen aus dem Dialog hat weiter Vorrang.
- **Einfrieren deckt Löschen und Definitionen ab.** Eine Person mit vermerktem Lehrgangsergebnis lässt sich nicht mehr
  löschen (409), bis die Leitung das Ergebnis aufhebt. Leistungen, Kriterien und Voraussetzungen, an denen eine
  eingefrorene Person Bewertungen bzw. Haken hat, lassen sich weder ändern (Bezeichnung, Beschreibung, Zeitansatz)
  noch löschen (409, `_eingefroren_betroffen_pruefen`); Definitionen ohne solche Daten und das Umsortieren bleiben
  frei. Den Lehrgang als Ganzes darf die Leitung weiterhin löschen – das tut sie bewusst und vollständig.
- **Wettläufe zwischen Lesen und Schreiben.** `create_versuch` schreibt „letzter Versuch ist mangelhaft“ und „Person
  nicht eingefroren“ als Bedingung in den INSERT selbst (`INSERT … SELECT … WHERE`), Versuch und Kriterien-Haken in
  einer Transaktion; wurde der letzte Versuch zwischen Lesen und Schreiben auf „bestanden“ gesetzt, gibt es 409 statt
  einer Nachprüfung hinter einer bestandenen Prüfung. `update_versuch` schreibt die Haken erst NACH dem gelungenen
  bedingten UPDATE in derselben Transaktion – bei 409 bleiben sie, wie sie waren. Kommentar, Voraussetzungshaken,
  Medien-Upload, Medium- und Personen-Löschen tragen „… AND ergebnis IS NULL“ im Schreibzugriff und melden 409, wenn
  das Ergebnis genau dazwischen vermerkt wurde (`_eingefroren_nachpruefen`).
- **Keine verwaisten Dateien.** Ein Medium, dessen Zeile nicht geschrieben werden konnte (Person inzwischen
  eingefroren, Versuch gelöscht), wird sofort wieder von der Platte genommen. Der Profilbild-Upload schreibt bedingt
  wie `auth.set_avatar` (`WHERE bild = <alter Stand>`): Laden zwei Reiter gleichzeitig hoch, gewinnt einer, der
  andere räumt seine Datei weg und bekommt 409; Entfernen löscht nur die Datei, die wirklich aus der Zeile genommen
  wurde. Ein zweites Löschen desselben Mediums ergibt 404 statt eines stummen Erfolgs.
- **Kleinigkeiten.** Die Dublettenprüfung innerhalb der Datei ist nach Namen gebündelt (dict statt linear
  durchsuchter Liste, gleiches Verhalten, nicht mehr quadratisch); eine absurd tief verschachtelte Spaltenzuordnung
  ergibt 400 statt 500 (`RecursionError` abgefangen). `list_lehrgaenge` bestimmt `darf_leiten` mit einer Abfrage
  für alle Zeilen (die Lehrgänge, in denen der Aufrufer Leitung ist) statt einer je Lehrgang.

## Neue Dateien

| Datei | Inhalt |
|---|---|
| `app/api_pruefungen.py` | Blueprint `/api/pruefungen`: Lehrgänge (Liste mit Suche/Jahr/Fortschritt, Anlegen, Bearbeiten, Löschen, Kopieren), Teilnehmende, Voraussetzungen samt Status und Verlauf, Prüfungsleistungen mit Reihenfolge, Versuche (Bewertung, Bearbeitung mit Verlauf, Nachprüfung, Löschen des letzten Versuchs), Medien-Upload und -Auslieferung, Mängelübersicht, Excel-Import (Vorschau und Übernahme) |
| `app/pruefungen_import.py` | Excel-Erkennung ohne Flask/Datenbank: Kopfzeile finden, Lehrgangsdaten aus den Kopfzeilen lesen, Spalten zuordnen, ja/nein/Datum als „erfüllt“ deuten, Duplikate und Leerzeilen melden |
| `app/templates/pruefungen.html` | Seite für Lehrgangsliste, Lehrgang (Reiter Teilnehmende, Leistungen, Bewertung, Mängel) und Druckansicht |
| `app/static/js/pruefungen.js` | Oberfläche des Bereichs: Dialoge, Bewertungsmatrix, Stoppuhr, Medien-Upload mit Fortschritt, Mängelübersicht, Import-Vorschau |
| `app/static/css/pruefungen.css` | Gestaltung des Bereichs (DLRG-CD, mobil zuerst, Druck) |
| `tests/test_pruefungen.py` | Rauchtests der Abnahmekriterien über die API |
| `tests/test_pruefungen_import.py` | Tests der Excel-Erkennung mit synthetischen Dateien |
| `CHANGELOG-Pruefungen.md` | diese Datei |

## Geänderte Dateien

| Datei | Änderung |
|---|---|
| `app/db.py` | Zehn neue Tabellen (siehe unten); Migration `users.is_pruefer` |
| `app/auth.py` | `is_pruefer()`, Decorator `pruefer_required`, `public_user()` liefert `is_pruefer` |
| `app/api_admin.py` | Nutzer anlegen/bearbeiten nimmt `is_pruefer` an |
| `app/static/js/admin.js` | Checkbox „Prüfer“ im Nutzerdialog, Marke „Prüfer“ in der Rollenspalte |
| `app/templates/base.html` | Reiter „Prüfungen“ (nur mit Flag), `STROEMIS.user.is_pruefer` |
| `app/__init__.py` | Blueprint registriert; Seitenrouten `/pruefungen`, `/pruefungen/<id>`, `/pruefungen/<id>/druck` (403 ohne Flag); geschützte Medienroute `/media/pruefung/<kind>/<datei>`; Upload-Endpunkte in `GROSSE_UPLOADS`; Template-Kontext `is_pruefer` |
| `app/einstellungen.py` | Hilfetext zur Upload-Grenze erwähnt Prüfungsmedien |
| `requirements.txt` | `openpyxl==3.1.5` |
| `README.md` | Funktionsübersicht, Aufbau, Testaufrufe |

## Neue Tabellen

`pruef_lehrgaenge`, `pruef_ausbilder`, `pruef_teilnehmer`, `pruef_voraussetzungen`, `pruef_voraussetzung_status`,
`pruef_voraussetzung_verlauf`, `pruef_leistungen`, `pruef_versuche`, `pruef_versuch_verlauf`, `pruef_medien`.
Alle werden beim Start mit `CREATE TABLE IF NOT EXISTS` angelegt (wie bisher); vorhandene Daten bleiben unberührt.
Neue Spalte: `users.is_pruefer` (additiv, Vorgabe 0).

## Neue Abhängigkeiten

- `openpyxl==3.1.5` (Python, .xlsx lesen). Keine neuen JavaScript-Bibliotheken – Toast UI, marked und DOMPurify liegen
  bereits unter `app/static/vendor/`.
- Dockerfile unverändert: `COPY app ./app` nimmt die neuen Dateien mit, `pip install -r requirements.txt` zieht openpyxl.

## Medien

Bilder und Videos zu Prüfungen liegen unter `<DATA_DIR>/media/pruefungen/{orig,web,thumb}` (Original, Web-Variante,
Thumbnail bzw. Poster-Frame). Videos werden wie in den Alben nach H.264 gewandelt, das Standbild kommt aus ffmpeg oder vom
Browser; ohne ffmpeg bleibt ein Platzhalter mit Play-Dreieck. Ausgeliefert wird ausschließlich über
`/media/pruefung/<kind>/<datei>` – ohne Anmeldung 401, ohne Prüfer-Flag 403, `Cache-Control: private`.

## Getroffene Annahmen

- **Nur das Flag zählt.** Auch ein Administrator sieht den Bereich erst, wenn er sich das Zusatzrecht „Prüfer“ in der
  Nutzerverwaltung gibt. So ist das Abnahmekriterium „Benutzer ohne Rolle Prüfer sehen den Tab nicht“ wörtlich erfüllt
  und der Kreis derer, die Teilnehmerdaten sehen, bleibt bewusst klein.
- **Alle Prüfer sehen alle Lehrgänge.** Es gibt keine Zuordnung von Prüfern zu einzelnen Lehrgängen; ein Prüfer darf jeden
  Lehrgang anlegen, bearbeiten, bewerten und löschen. Für eine Ortsgruppe mit einem festen Prüferkreis ist das der
  gewünschte Ablauf; eine Beschränkung je Lehrgang ließe sich über die Ausbilderliste nachrüsten.
- **Nachvollziehbarkeit übersteht Kontolöschungen.** Zu jeder Bewertung, jedem Haken und jedem Medium wird neben der
  Nutzer-ID der Name als Schnappschuss gespeichert. Wird ein Konto gelöscht, bleibt „abgenommen von M. Müller“ lesbar.
- **Letzter Versuch ist maßgeblich.** Der Zellstatus in der Matrix folgt dem Versuch mit der höchsten Nummer; eine
  Nachprüfung ist nur nach einer mangelhaften Bewertung möglich, beliebig oft hintereinander. Gelöscht werden kann nur der
  jeweils letzte Versuch einer Zelle – so bleibt die Reihenfolge lückenlos.
- **Bearbeiten statt Doppelbewertung.** Gibt es zu einer Zelle schon einen Versuch und der letzte ist bestanden, wird
  keine weitere Bewertung angelegt; die vorhandene lässt sich bearbeiten (mit „bearbeitet von … am …“ und Verlauf).
- **Kopie ohne Nummer.** Beim Kopieren eines Lehrgangs wird die Lehrgangsnummer geleert – sie bezeichnet eine
  Durchführung und wäre in der Kopie falsch. Status der Kopie ist „geplant“.
- **Import stellt zurückgesetzte Haken nicht zurück.** Steht eine Voraussetzung in der Excel auf „nein“, während sie im
  System manuell abgehakt wurde, bleibt der Haken. Die Datei ergänzt, sie löscht nicht.
- **Spalten mit ja/nein gelten als Voraussetzung**, auch verwaltende wie „Kostenübernahme“ oder „Zahlung“; die Vorschau
  erlaubt es, einzelne Spalten auf „ignorieren“ zu setzen. Die Spalte „Alter“ der Beispieldatei enthält Geburtsdaten und
  wird deshalb als Geburtsdatum übernommen. Weitere Spalten (Rolle, Status) landen als „weitere Angaben“ am Teilnehmenden.
- **Zeilen mit einer Rolle außer „Teilnehmender“** (etwa „Lehrgangsleitung“) werden als Ausbilder des Lehrgangs
  übernommen, nicht als Teilnehmende.
- **Import ist zustandslos.** Vorschau und Übernahme bekommen die Datei jeweils erneut geschickt – Gunicorn läuft mit
  mehreren Arbeitsprozessen ohne gemeinsamen Speicher, und die Dateien sind klein.
- **Größenlimit für Videos** ist die vorhandene, in den Einstellungen änderbare Grenze `MAX_UPLOAD_MB` (Vorgabe 5 GB);
  eine zweite Grenze nur für Prüfungsmedien hätte zwei Stellen für dieselbe Frage geschaffen.
- **Testdaten sind erfunden.** Die Beispiel-Excel enthält echte Namen und Geburtsdaten; sie liegt nicht im Projekt. Die
  Tests erzeugen eine strukturgleiche Datei mit erfundenen Namen (Kopfzeile in Zeile 7, verbundene Zellen, Datumstexte,
  ja/nein-Spalten, Leerzeilen, Duplikat). Der Import der echten Datei wurde zusätzlich von Hand geprüft.
- **Eigenes Stylesheet.** Die Gestaltung des Bereichs liegt in `pruefungen.css` und wird nur auf dieser Seite geladen;
  Variablen und Bausteine kommen weiter aus `app.css`.
- **Suche unabhängig von Groß-/Kleinschreibung auch bei Umlauten.** Der Textfilter der Lehrgangsliste läuft in Python
  (casefold), weil SQLite `lower()` nur ASCII kennt und „Köln“ über LIKE nicht durch „köln“ gefunden würde.
- **Eine Bewertung, auf die schon eine Nachprüfung folgt, lässt sich nicht mehr auf „bestanden“ ändern** (409) – sonst
  stünde eine Nachprüfung hinter einer bestandenen Prüfung, ein Zustand, den das Anlegen nie erzeugt.
- **Zeitangaben** werden als Sekunden gespeichert und in „mm:ss“, „m:ss“, „h:mm:ss“ oder als Zahl angenommen; mehr als
  24 Stunden werden abgewiesen. Feldgrenzen: Titel/Ort 200, Nummer 60, Bezeichnungen 300, Kommentar 5000,
  Beschreibung 20000 bzw. 50000 Zeichen.
- **Reihenfolge-Endpunkte übergehen fremde Kennungen** (nur Zeilen des eigenen Lehrgangs werden umsortiert), statt die
  ganze Anfrage abzuweisen.
- **Import: Stammdaten füllen nur leere Felder, „weitere Angaben“ überschreiben.** Vorname, Geburtsdatum, Gliederung,
  E-Mail und Bemerkung eines vorhandenen Teilnehmenden werden nur ergänzt, wenn sie leer sind; die Zusatzspalten
  (etwa Rolle, Status) kommen aus derselben Datei und tragen beim Neuimport den aktuelleren Stand.
- **Import: Stammdaten-Synonyme gelten nur am Anfang eines Spaltentitels.** „Bestätigung Gliederung“ oder ein Titel mit
  „Heimatgliederung“ mitten im Text wird nicht zur Gliederung, sondern bleibt – bei ja/nein-Werten – eine Voraussetzung.
  Excel-Seriennummern werden nur in Geburtsdatum-Spalten als Datum gelesen; „Alter“ mit Zahlen bleibt eine weitere Angabe.
  Zwei Spalten mit derselben Stammdaten-Zuordnung: die erste gewinnt, die zweite wird zur weiteren Angabe und gemeldet.
  Ein Zeitraum mit nur einem Datum setzt von = bis; zweistellige Jahre wie üblich (00–68 → 20xx).
- **Nicht lesbare Excel-Dateien** (kein .xlsx, kein ZIP, kaputte Arbeitsmappe) ergeben 400 mit Klartext; der Grund steht im Log.
- **openpyxl wird erst beim Import geladen**, nicht beim Start jedes Gunicorn-Arbeitsprozesses.

## Durchsicht und Nachbesserungen (27./28.09.2026)

Der Bereich wurde nach dem Bau aus fünf Blickwinkeln geprüft (Rechte und Sicherheit, Korrektheit gegen die
Anforderungen, Frontend, Excel-Import, Datenintegrität); bestätigte Befunde wurden behoben und mit Tests
(`test_nachtraege` in `tests/test_pruefungen.py`) abgesichert:

- **Stoppuhr-Wiederaufnahme:** Nach einem Neuladen der Seite (oder über das Banner „Stoppuhr läuft“) hielt der
  Dialog die laufende Uhr sofort wieder an, weil der erste Takt noch vor dem Öffnen des Dialogs lief – das
  Zeitfeld blieb leer. Behoben; Speichern übernimmt außerdem eine noch laufende Messung ins Zeitfeld, wenn es leer ist.
- **Zeitangaben** werden streng geprüft: nur „mm:ss“, „h:mm:ss“ oder Sekunden, Einzelteile 0–59 – „1:90“, „1:-5“
  oder Python-Schreibweisen wie „1_0:00“ werden mit 400 abgewiesen.
- **Ja/Nein-Felder** (`erfuellt`, `nachpruefung`) nehmen nur echte Wahrheitswerte oder „true/false/1/0/ja/nein“ an;
  der Text „false“ galt vorher als wahr.
- **Gleichzeitiges Arbeiten:** Bearbeiten und Löschen eines Versuchs prüfen „gibt es schon eine Nachprüfung?“ im
  Schreibzugriff selbst; eine zwischenzeitlich geänderte Bewertung wird nicht mehr stumm überschrieben (409 mit
  Hinweis, die Seite neu zu laden). Fremdschlüsselfehler (Person gerade gelöscht) ergeben 409 statt 500 oder einer
  falschen „schon bewertet“-Meldung.
- **Dateien:** Ein Löschfehler bei einer Mediendatei bricht das Aufräumen nicht mehr ab (Protokoll statt 500);
  Fehlermeldungen beim Upload nennen keine Serverpfade mehr; das vom Browser mitgeschickte Standbild zu Videos
  unterliegt derselben Pixelgrenze wie Bilder.
- **Excel-Import:** Die Import-Endpunkte haben eine eigene Anfragegrenze von 25 MB (statt der Filmgrenze); Zeilen ohne
  Nachnamen werden in Vorschau UND Übernahme gleich behandelt (übersprungen, mit Hinweis); eine Datei ohne erkennbare
  Namensspalte liefert eine korrigierbare Vorschau statt eines Fehlers; ein verdrehter Zeitraum wird gedreht, ein
  zum vorhandenen Datum unpassender nicht übernommen; gleichnamige Teilnehmende ohne Geburtsdatum in der Datei
  werden nicht geraten, sondern gemeldet; „Nachname, Vorname“ in einer Spalte wird am Komma getrennt; „TN“ und
  „Teiln.“ gelten als Teilnehmende, unbekannte Rollen bleiben Teilnehmende mit Hinweis, nur bekannte Ausbilderwörter
  (Lehrgangsleitung, Ausbilder, Referent, Prüfer, Dozent, Trainer, Helfer) machen eine Zeile zum Ausbilder; reine
  Datumsspalten mit Titeln wie „Anmeldung“ oder „Stand“ werden keine Voraussetzung; eine titellose
  Voraussetzungsspalte bekommt den Namen „Spalte C“; eine Kopfzeile aus nur „Vorname“ und „Nachname“ wird erkannt.
- **Oberfläche:** Der Jahresfilter der Liste baute die Jahresauswahl aus der bereits gefilterten Antwort neu;
  im Voraussetzungen-Dialog häuften sich Klick-Handler (Doppelaktionen); eine im Bearbeiten-Formular gestartete
  Stoppuhr ist über das Banner wieder erreichbar; „Abbrechen“ im Nachprüfungsformular führt zur Übersicht; im
  Import-Dialog bleiben eigene Eingaben zu Titel/Nummer/Ort/Datum beim Ändern der Zuordnung erhalten, und nach
  einem Vorschaufehler bleibt die Datei gewählt; gerenderte Beschreibungen tragen keine id-Attribute mehr
  (Formularfelder des Dialogs ließen sich sonst durch Markdown überdecken); Touchziele in allen Dialogen ≥ 44 px.
- **Kopie:** Der Vorgabetitel „… (Kopie)“ hält die 200-Zeichen-Grenze ein.

Bewusst nicht geändert (geprüft und verworfen): Zeitfelder mit `inputmode="numeric"` (Sekunden lassen sich auch ohne
Doppelpunkt tippen); die Hintergrund-Videopflege für Bestandsvideos bleibt auf Alben und Wiki beschränkt (Videos zu
Prüfungen werden bereits beim Hochladen gewandelt).

## Zweite Runde (28.09.2026): Rechte, Profilbilder, Lehrgangsergebnis, Umbenennungen, Beispieldaten

**Neu/geändert**

- **Rechte im Bereich.** Zwei Stufen: *Lehrgangsleitung* (im Lehrgang mit Nutzerkonto und einer Funktion, die „Leitung“
  enthält, eingetragen) und *Administration* dürfen Lehrgänge bearbeiten, kopieren und löschen, Teilnehmende anlegen,
  ändern und löschen, Voraussetzungen und Prüfungsleistungen definieren, Versuche löschen, das Lehrgangsergebnis setzen
  und in einen bestehenden Lehrgang importieren. Alle übrigen Prüfenden (Referierende ohne Leitungsfunktion, sonstige
  Prüfer) bewerten, laden Medien hoch, haken Voraussetzungen ab und schreiben Kommentare. Wer einen Lehrgang anlegt (auch
  per Import), wird automatisch als Lehrgangsleitung eingetragen – außer Administratoren.
- **Profilbild je Teilnehmendem** (`POST/DELETE /api/pruefungen/teilnehmer/<id>/bild`, 256×256 wie das Nutzer-Profilbild,
  Ablage unter `media/pruefungen/avatar`, Auslieferung nur an Prüfer über `/media/pruefung/avatar/<datei>`). Wird mit der
  Person bzw. dem Lehrgang gelöscht.
- **Freier Kommentar je Teilnehmendem** (`PUT …/kommentar`, alle Prüfenden) und **Lehrgangsergebnis** der Leitung
  (`PUT …/ergebnis` mit `bestanden`, `nicht_bestanden` oder `null` zum Aufheben; speichert wer/wann). Mit vermerktem
  Ergebnis sind die Prüfungsdaten der Person **eingefroren**: Versuche anlegen/ändern/löschen, Medien, Haken und Kommentar
  antworten mit 409, der Import übergeht die Person. Stammdaten und Profilbild bleiben für die Leitung änderbar.
  Kommentar und Ergebnis (👍/👎) werden in der Bewertungsansicht „je TN“ gepflegt; eingefrorene Personen tragen 🔒
  (auch in der Matrix, die selbst nur die Leistungen zeigt).
- **Begriff „Ausbilder“ → „Referierende“** in allen Oberflächentexten; Funktionen im Dialog: „Lehrgangsleitung“ und
  „Referierende:r“. Die Feldnamen der Schnittstelle (`ausbilder`) bleiben.
- **„Excel importieren“ → „Import“**; der Dialog erklärt den Weg über das ISC (Dokumente → Checkliste Voraussetzungen
  (Excel) → „Allgemeine Lehrgangsinformationen mit ausgeben“).
- **Lehrgangsliste** ohne „Excel importieren“ je Lehrgang; Bearbeiten/Kopieren/Löschen nur für die Leitung.
  **Lehrgangsseite**: rechts nur „Import“ und ganz rechts „Bearbeiten“, kein Kopieren mehr (das bleibt in der Liste).
- **Beispieldaten** (`POST /api/pruefungen/beispieldaten`, nur Administration; Knopf in der Lehrgangsliste;
  `python -m app.beispieldaten`): SR1 mit 14 Voraussetzungen, 9 Leistungen, 8 Personen, Bewertungen, einer Nachprüfung und
  einem Ergebnis; SR2 nach der Checkliste „Beurteilung Strömungsretter 2“ mit 5 Voraussetzungen und 17 Leistungen in der
  Reihenfolge der Checkliste (die doppelten Kriterien „Führungsverhalten“ und „Teamfähigkeit“ sind als „(Seiltechnik)“ und
  „(Wasser)“ unterschieden), 6 Personen, vollständige Bewertungen und Ergebnisse. Alle Personen sind erfunden.
- Neue Spalten `pruef_teilnehmer.bild`, `kommentar`, `ergebnis`, `ergebnis_von`, `ergebnis_von_name`, `ergebnis_am`
  (additiv, per Migration); `LehrgangKurz`/`LehrgangDetail` liefern `darf_leiten`, `ergebnis_bestanden`,
  `ergebnis_nicht_bestanden`; `TN` liefert `bild`, `kommentar`, `ergebnis`, `ergebnis_von_name`, `ergebnis_am`, `eingefroren`.

**Annahmen dieser Runde**

- „Prüfungen löschen“ heißt: Lehrgänge und einzelne Prüfungsversuche löschen – beides nur Leitung/Administration.
- Ein Freitext-Eintrag als Lehrgangsleitung (ohne Nutzerkonto) verleiht keine Rechte; die Leitung muss über ihr Konto
  eingetragen sein.
- Eine Leitung kann sich nicht selbst aussperren: Bearbeitet sie die Liste der Referierenden und fehlt darin, wird sie
  wieder als Lehrgangsleitung eingetragen (Administratoren nicht). Die Leitung wechselt, indem die Administration oder
  die neue Leitung die Liste anpasst.
- Eingefroren sind die Prüfungsdaten (Versuche, Medien, Haken, Kommentar), nicht die Stammdaten – ein Tippfehler im Namen
  soll sich auch nach dem Abschluss korrigieren lassen.
- Das Lehrgangsergebnis ist von den Zellstatus unabhängig: Die Leitung entscheidet, auch wenn Leistungen offen sind.
- Die Spalte „Führung“ der SR2-Checkliste ist in den Beispieldaten nicht als eigenes Feld abgebildet; sie lässt sich als
  Kommentar am Versuch festhalten.

## Nachtrag (28.09.2026): Profilbild vergrößern, Ansicht „je TN“

- Ein Profilbild lässt sich überall antippen und öffnet groß im Leuchtkasten (Name, Gliederung, Geburtsdatum, Ergebnis) –
  auch aus dem Bewertungsdialog heraus, der dabei geöffnet bleibt. Initialen-Kreise sind nicht antippbar.
- In der Bewertungsansicht „je TN“ steht das Profilbild groß im Kopf; jede Leistung zeigt die gebrauchte Zeit neben der
  Sollzeit („⏱ 01:15 von 01:00 – über Sollzeit“) und den Kommentar des letzten Versuchs.
- Die Zellen im Lehrgangsdetail liefern dafür zusätzlich `letzter_kommentar`.

## Nachtrag (28.09.2026): Matrix ohne Zusatzspalten

- Die Spalten „Kommentar“ und „Lehrgang“ sind aus der Matrix entfernt; sie zeigt nur noch die Prüfungsleistungen.
  Kommentar und Lehrgangsergebnis bleiben in der Ansicht „je TN“ (Block über der Leistungsliste) erreichbar.
  Schloss und Dämpfung eingefrorener Personen bleiben in der Matrix erhalten.

## Wiki-Nachträge (28.09.2026)

- **Nutzerverwaltung:** Die Spalte „Inhalte“ zählt jetzt auch die angelegten Artikel („3 Artikel, 2 Alben, 14 Bilder“;
  Seiten im Papierkorb zählen nicht). Schnittstelle: `page_count` in `GET /api/admin/users`.
- **Einklappbare Boxen im Editor:** Sie beginnen zugeklappt – wie im Artikel – und lassen sich über den Pfeil vor dem Titel
  auf- und zuklappen (Klick auf die linken 30 px des Titels; der Titeltext bleibt normal bearbeitbar). Ausgeblendet werden
  nur Körper und Trennmarke in der Ansicht, das Dokument ändert sich nicht. Die Pfeiltasten überspringen einen zugeklappten
  Körper wie im Artikel; landet der Schreibstrich dennoch darin (etwa nach Rückgängig), klappt die Box von selbst auf,
  und beim Zuklappen rückt er ans Ende des Titels. Damit
  steht der Text unter einer Box im Editor auf gleicher Höhe wie in der Leseansicht – vorher lag er um den ganzen
  Boxinhalt tiefer. Alte `$$accordion`-Blöcke aus Browser-Entwürfen werden ebenfalls zugeklappt gezeigt.
- **Profilbilder im Wiki größer:** Autorzeile 32 statt 24 px, Autorentafel 40 statt 30 px – in Lese- und Editoransicht gleich.
- **Anhänge sichtbar:** Sind zu einer Prüfung Bilder oder Videos hinterlegt, zeigen die Bewertungsübersichten (Matrix,
  „je Leistung“, „je TN“) in der Zelle eine Büroklammer, ab zwei Anhängen mit Zähler. Schnittstelle: `medien_anzahl`
  je Zelle im Lehrgangsdetail.

## Nachtrag (28.09.2026): Mehrere Lehrgangsleitungen

- Die Leitung ist jetzt ein eigenes Kennzeichen je Person (`pruef_ausbilder.ist_leitung`) statt eines Wortes in der
  Funktion. Im Lehrgangsdialog hat jede Zeile den Haken „Leitung“; beliebig viele Personen können ihn tragen, und
  „+ Lehrgangsleitung“ legt direkt eine weitere Leitungszeile an. Die Funktion bleibt freier Text (z. B. „Seiltechnik“).
- Ein neuer Lehrgang beginnt mit der anlegenden Person als vorgewählter Leitung; der Server ergänzt sie weiterhin, falls
  sie fehlt (Eintrag mit leerer Funktion und Kennzeichen).
- Rechte hat nur, wer über sein Nutzerkonto gewählt ist. Externe Freitext-Einträge dürfen das Kennzeichen tragen (etwa
  die Leitung aus der ISC-Liste), erscheinen damit aber nur in der Anzeige.
- Lehrgangskopf: „Leitung: A, B · Referierende: C (Seiltechnik)“. Bei Leitungen wird eine Funktion, die nur
  „Lehrgangsleitung“ oder „Leitung“ lautet, nicht noch einmal in Klammern wiederholt.
- Migration: Die Spalte kommt additiv dazu; vorhandene Einträge, deren Funktion „leit“ enthält („Lehrgangsleitung“,
  „Leiter:in“), erhalten das Kennzeichen einmalig beim ersten Start (`NACHARBEITEN` in `app/db.py`).
- Schnittstelle: `ausbilder[].ist_leitung` (bool) in Lehrgangsdetail, Import-Vorschau und beim Anlegen/Bearbeiten. Fehlt
  das Feld im Aufruf, zählt wie bisher ein „leit“ in der Funktion – ältere Aufrufe bleiben gültig.
- Beispieldaten: SR1 hat eine zweite, externe Leitung.

## Nachtrag (28.09.2026): Diktat, Scrollen unter der iOS-Tastatur, volle Breite

- **Diktieren per Mikrofon** (`app/static/js/diktat.js`): Neben den Kommentarfeldern der Prüfungen – Bewertung,
  Kommentar je Person, Bemerkung im Teilnehmerdialog, Beschreibung des Lehrgangs – steht ein Knopf „Diktieren“.
  Er nutzt die Web Speech API des Browsers (Deutsch, fortlaufend, mit Vorschau des gerade Verstandenen); der
  erkannte Text landet hinter dem vorhandenen und bleibt wie getippt änderbar. Ein zweiter Tipp stoppt, ebenso das
  Schließen des Dialogs oder das Verlassen der Seite. Kann der Browser auf dem Gerät erkennen (Chrome ab 139 mit
  Sprachpaket), wird das bevorzugt. Ohne Unterstützung (Firefox) gibt es keinen Knopf.
  Datenschutz: Die Erkennung übernimmt der Browser – Chrome und Safari können das Audio dafür an Google bzw. Apple
  senden; der Hinweis steht am Feld. Die Einstellung **SPRACHEINGABE** (Verwaltung → Einstellungen → Prüfungen,
  Vorgabe an) schaltet alles ab. Der Header `Permissions-Policy` erlaubt das Mikrofon für die eigene Seite.
- **Scrollen mit offener Tastatur (iOS):** Dialoge waren unter der Tastatur so hoch wie der ganze Bildschirm – ihr
  Inhalt hatte nichts zu rollen, und Safari verschob stattdessen den sichtbaren Ausschnitt hin und her. Jetzt misst
  `common.js` den sichtbaren Bereich (`visualViewport`) und legt ihn als `--vv-h`/`--vv-top` samt Klasse `tastatur`
  an das `<html>`; `app.css` begrenzt offene Dialoge damit auf den sichtbaren Bereich und hängt sie an dessen
  Oberkante. Der Inhalt rollt dann innen, das Feld mit dem Fokus wird hineingeholt. Gilt für alle Dialoge der
  Anwendung auf Telefon und Tablet; Android verkleinert das Fenster selbst (`interactive-widget=resizes-content`).
- **Volle Breite am Rechner:** Die Prüfungsseite nutzt die ganze Bildschirmbreite (vorher 1200 px), damit Matrix und
  Teilnehmertabelle mehr Spalten ohne Rollen zeigen. Das Wiki behält seine Lesebreite.
- **Mobile Durchsicht (Telefon, Querformat, Foldables 540/653 px, Tablets 768/1024 px):**
  - Kopfzeile: Zwischen 641 und 900 px schoben sich Schriftzug und Navigation ineinander, „Abmelden“ lag hinter dem
    rechten Rand (Tablet hochkant, Faltgeräte, Telefon quer). Jetzt weichen dort der Zusatz „strömis.de“ und der eigene
    Name (bis 720 px auch der Schriftzug, das Zeichen bleibt); „Profil“ bleibt der Weg zum Konto. Betrifft alle Seiten,
    ist aber reine Platzkorrektur – Aufbau und Breite des Wikis bleiben.
  - „Voraussetzungen verwalten“ auf dem Telefon: Das Textfeld hatte neben den drei Knöpfen nur 150 px und schnitt
    „Mindestalter 16 Jahre“ ab – jetzt volle Breite, die Knöpfe darunter.
  - „je TN“ auf dem Telefon: Die Gliederung steht in eigener Zeile unter dem Namen statt mit einem verwaisten „·“ am
    Zeilenanfang.
  - Geprüft und in Ordnung: Lehrgangsliste als Karten bis 760 px, Teilnehmerkarten, Matrix mit seitlichem Rollen der
    Leistungsspalten, Bewertungsdialog im Querformat (306 px hoch, innen rollbar), Import-, Mängel- und
    Prüfungsleistungsdialog, keine waagerechten Überläufe des Dokuments bei 375/540/653/768 px.
- **Aus der Code-Durchsicht der mobilen Ansichten** (umgesetzt):
  - Stoppuhr-Knöpfe: Bei 360–390 px waren „▶ Start / ■ Stopp / Zurücksetzen“ breiter als der Dialog, der dann seitwärts
    rollte. Sie dürfen jetzt umbrechen; unter 400 px stehen Start und Stopp nebeneinander, Zurücksetzen darunter.
  - Zeitfeld: Die Zifferntastatur des Telefons hat keinen Doppelpunkt. „230“ oder „0230“ gilt jetzt als 2:30, ein- und
    zweistellige Eingaben bleiben Sekunden; Beschriftung und Fehlertext sagen das.
  - Wischgesten aus Dialogen wandern nicht mehr an die Seite dahinter (kein „zum Neuladen ziehen“ auf Android, kein
    Mitrollen der Seite auf iOS) – auf allen Breiten, nicht nur unter 640 px.
  - Matrix auf dem Telefon: klebende Namensspalte schmaler, Zellen ohne Nebenzeile; eine am Tablet gespeicherte
    Matrix-Ansicht fällt auf dem Telefon auf „je Leistung“ zurück. Zwei Matrixregeln (Zellpolster, zentrierte Köpfe)
    griffen wegen der Spezifität nie – behoben.
  - Neuzeichnen nach dem Speichern behält den seitlichen Rollstand der Matrizen und offene Beschreibungen bei.
  - Dialoge öffnen jetzt vor `onOpen` (common.js): Fokus und „zum Formular rollen“ wirken auch beim ersten Öffnen.
    Auf Touch-Geräten wird beim Öffnen kein Feld mehr automatisch fokussiert – die Tastatur verdeckte sonst sofort den
    halben Dialog.
  - Telefon quer (Höhe ≤ 500 px): flachere Dialoge, kleinere Stoppuhr, kürzere Textfelder; Eingabefelder auch dort
    16 px (kein iOS-Zoom). Datumsfelder sehen jetzt wie die übrigen Felder aus.
  - Abbrechen/Speichern kleben im Bewertungsdialog am unteren Rand; Zurück-Verweis, aufklappbare Beschreibungen und
    Ankreuzfelder in Dialogen sind 44 px hoch; kein Doppeltipp-Zoom auf Knöpfen und Zellen; Ergebnisknöpfe und
    Namen-Verweise ohne Hover-Zustand erkennbar; Seitenpolster respektieren die Kerbe im Querformat.
  - Kleinere Schrift der Nebenangaben auf mindestens 12 px, gesperrte Zellen weniger stark gedämpft; Pinch-Zoom gilt
    nicht mehr als „Tastatur offen“; Schließkreuz des Leuchtkastens auch auf Tablets 44 px.
  - Nicht umgesetzt: klebende Kopfzeile der Matrix auf Tablets (bräuchte einen eigenen Rollbereich mit fester Höhe),
    Zweiteilung für aufgespannte Faltgeräte, Stoppuhr ohne localStorage, Lösch-Kreuz der Medienkacheln.

## Nachtrag (28.09.2026): Prüfungsleistungskataloge, besser sichtbare Fehlermeldungen, Beispieldaten entfernt

- **Prüfungsleistungskataloge** (`pruef_kataloge`, `pruef_katalog_leistungen`): Vorlagen für die Prüfungsleistungen
  eines Lehrgangs, unabhängig von einer einzelnen Durchführung. Neue Seite `/pruefungen/kataloge` (Liste) und
  `/pruefungen/kataloge/<id>` (ein Katalog mit seinen Leistungen), Knopf „Kataloge“ in der Lehrgangsliste links
  neben „+ Lehrgang anlegen“.
  - Lesen darf jede:r Prüfer:in – auch, um beim Anlegen eines Lehrgangs einen Katalog als Vorlage zu wählen
    (`POST /api/pruefungen/lehrgaenge` nimmt dafür `katalog_id` entgegen). Anlegen, Ändern, Löschen eines Katalogs
    und Pflege seiner Leistungen (`POST/PUT/DELETE .../kataloge`, `.../kataloge/<id>/leistungen`,
    `.../katalog-leistungen/<id>`, `.../kataloge/<id>/leistungen/reihenfolge`) ist der Administration vorbehalten –
    anders als beim Lehrgang gibt es keine Leitung, die dafür geradestünde.
  - **Kopiert, nicht verknüpft:** Die Leistungen eines gewählten Katalogs werden beim Anlegen des Lehrgangs einmalig
    in dessen eigene `pruef_leistungen` geschrieben (derselbe Weg wie beim „Lehrgang kopieren“). Eine spätere
    Änderung am Katalog – Umbenennen, neue oder gelöschte Leistungen, sogar das Löschen des ganzen Katalogs – wirkt
    sich nie auf einen schon angelegten Lehrgang aus. Individuelle Leistungen lassen sich unabhängig davon wie
    bisher jederzeit ergänzen, auch während der Lehrgang läuft.
  - Oberfläche: Katalog-Leistungen nutzen dieselbe Karte und denselben Toast-UI-Editor wie die Leistungen eines
    Lehrgangs (`leistungKarteHtml`, `mdEditorEinrichten` – aus der bisherigen Leistungen-Oberfläche herausgezogen).
- **Fehlermeldungen bei Dialogen besser zu finden:** Bislang erschien jede Meldung (`S.toast`) fest am unteren
  Fensterrand. Bei einem mittig geöffneten, nicht bildschirmfüllenden Dialog auf einem großen oder hohen Bildschirm
  lag da leicht ein großer, leerer Abstand dazwischen – wer auf den Dialog sah, bekam „Bitte einen Titel angeben“
  leicht nicht mit. `common.js` positioniert die Meldung jetzt bei jedem Aufruf neu: Ist ein Dialog offen, schwebt
  sie wie eine Fahne über seinem oberen Rand; füllt der Dialog fast den Bildschirm (Telefon), rutscht sie
  stattdessen in seinen oberen Rand hinein. Ohne offenen Dialog bleibt es beim unteren Fensterrand bzw. der
  bestehenden mobilen Ecke unter der Kopfzeile. Zusätzlich: ein Warnzeichen (⚠) vor Fehlermeldungen, ein deutlicherer
  Schatten, und `role`/`aria-live` wechseln zwischen `alert`/`assertive` (Fehler, unterbricht sofort) und
  `status`/`polite` (Bestätigung). Diese Änderung liegt in `common.js`/`app.css` und wirkt deshalb auf jeden Dialog
  der Anwendung, nicht nur auf die Prüfungen – dort war die Meldung aber der gemeldete Auslöser.
- **Beispieldaten entfernt:** Der Knopf „Beispieldaten anlegen“, `POST /api/pruefungen/beispieldaten` und
  `app/beispieldaten.py` (SR1/SR2 mit erfundenen Personen) sind ersatzlos entfernt. Betroffene Tests wurden auf
  direkte API-Aufrufe umgestellt, ohne an Aussagekraft zu verlieren.

**Getroffene Annahmen:**
- Kataloge sind ein Rechtsbereich für sich: Anlegen/Ändern/Löschen ist Adminsache, nicht Sache einer wählbaren
  „Katalogleitung“ – es gab dafür keine Vorgabe, und ein eigenes Leitungskonzept nur für Kataloge hätte die
  Rechtematrix ohne erkennbaren Nutzen verkompliziert.
- Die Katalogauswahl gilt nur für das *Anlegen* eines Lehrgangs, nicht für den Excel-Import (der einen Lehrgang
  ohne Zielangabe ebenfalls neu anlegen kann) – der Import hat einen eigenen Ablauf ohne diese Auswahl, und danach
  lassen sich Leistungen ohnehin einzeln ergänzen.
- Ein Katalog trägt nur Prüfungsleistungen als Vorlage, keine Voraussetzungen – so war es angefragt
  („Vorlage der Prüfungsleistungen“).

## Nachtrag (29.09.2026): Druckansicht „je TN“

- In der Bewertungsansicht „je TN“ steht jetzt neben der Personenauswahl ein Knopf „🖨 Druckansicht“. Er öffnet
  `/pruefungen/<id>/druck?ansicht=tn&teilnehmer=<tid>` in einem neuen Tab – eine eigene, druckbare Seite mit
  Profilbild, dem freien Kommentar und jeder Prüfungsleistung als Karte (Versuchsnummer, Ergebnis, Zeit neben
  Sollzeit, Kommentar, **Bilder und Videos des Versuchs**, wer wann abgenommen hat). Lässt sich drucken oder über
  den Browser als PDF speichern, genau wie die bestehende Mängelübersicht.
  - Kein neuer Endpunkt nötig: Die Seite nutzt `GET /api/pruefungen/teilnehmer/<tid>/versuche`, denselben Aufruf
    wie der Dialog „Alle Bewertungen“ aus der Mängelübersicht.
  - Der gemeinsame Rumpf (Kommentar + Versuchskarten mit Medien) ist aus dem bisherigen Dialog in eine eigene
    Funktion (`bewertungenListeHtml`) gezogen, damit Dialog und Druckansicht nie auseinanderlaufen.
  - Die bestehende Route `/pruefungen/<id>/druck` bekommt dafür den Parameter `ansicht=tn`; ohne ihn (auch bei
    alten, gespeicherten Verweisen) zeigt sie wie bisher die Mängelübersicht.
  - Nutzt vollständig die schon vorhandene Druck-Gestaltung (`.versuch-karte`, `.medien-grid`, `@media print`) –
    keine neue CSS nötig.

## Nachtrag (29.09.2026): Ein Knopf statt zwei bei Leitung/Referierende

- Im Lehrgang-Dialog gab es zwei Knöpfe, um eine Zeile bei „Lehrgangsleitung und Referierende“ anzulegen
  („+ Lehrgangsleitung“ mit vorgesetztem Haken, „+ Referierende:r“ mit vorgesetzter Funktion) – nebeneinander
  wirkte das redundant, zumal jede Zeile ohnehin einen eigenen Leitung-Haken und ein freies Funktionsfeld hat.
  Jetzt gibt es nur noch „+ Person“: eine leere Zeile, Haken und Funktion werden direkt darin gesetzt.

## Nachtrag (29.09.2026): Voraussetzungen je Person auf dem Telefon zugeklappt

- In der schmalen Kartenansicht der Teilnehmenden (≤ 760 px, senkrechtes Telefon) ist die Liste der
  Voraussetzungen je Person jetzt zugeklappt – ein Antippen von „Voraussetzungen“ öffnet sie. Wer noch offene
  Punkte hat, steht weiterhin sofort sichtbar in der Marke im Kartenkopf; zum Abhaken selbst muss man die
  passende Karte antippen, statt sich durch alle acht oder mehr Personen zu scrollen.
- Der Zustand übersteht das Setzen eines Hakens: Die Seite zeichnet sich danach komplett neu (Fortschritt und
  Zähler ändern sich mit), und die schon vorhandene Merklogik für offene `<details>` (aus der Druckvorschau-
  Beschreibung) hält die gerade geöffnete Karte offen – kein erneutes Aufklappen nach jedem Tipp nötig.
- Die breite Tabellenansicht (Desktop und Querformat-Telefon/Tablet ab 761 px) bleibt unverändert eine Matrix
  Teilnehmende × Voraussetzungen, wie bisher.

## Nachtrag (29.09.2026): Kriterienliste je Prüfungsleistung

- **Zusätzlich zur freien Beschreibung** lässt sich an jeder Prüfungsleistung optional eine **Kriterienliste** anlegen –
  einzelne, einzeln abhakbare Punkte (z. B. „Mindestens zwei Treffer“, „Sicherer Stand, Seil nicht um die Hand
  gewickelt“). Verwaltet wird sie im Bearbeiten-Dialog der Leistung, direkt unter der Beschreibung; verfügbar ist sie
  erst, sobald die Leistung angelegt ist (wie das Profilbild bei einer Person). Anlegen, Umbenennen, Umsortieren und
  Löschen ist wie bei den Leistungen selbst Sache der Lehrgangsleitung; ein Antippen/Verlassen des Felds speichert
  sofort, ohne den restlichen, noch unfertig ausgefüllten Dialog anzutasten.
- **Der Haken im Bewertungsdialog:** Ist eine Kriterienliste vorhanden, zeigt der Bewertungsdialog sie zwischen Zeit
  und Ergebnis. Jeder Punkt ist ein Knopf mit drei Zuständen – **nicht bewertet** (⬜), **erfüllt** (✅, grün) und
  **nicht erfüllt** (❌, rot) –, ein Antippen schaltet zyklisch weiter. Der Stand wird zusammen mit Ergebnis, Zeit,
  Kommentar und Medien gespeichert und lässt sich beim Bearbeiten eines Versuchs erneut ändern, auch unabhängig davon,
  ob sich sonst etwas an der Bewertung ändert.
- **Sichtbar überall, wo ein Versuch im Detail steht:** „Bisherige Versuche“ im Bewertungsdialog, der Dialog „Alle
  Bewertungen“, die Mängelübersicht und die Druckansicht „je TN“ zeigen unter Kommentar und Zeit kompakt, welche
  Kriterien mit ✅ oder ❌ bewertet wurden – nicht bewertete Punkte bleiben dort unerwähnt, um die Ansicht nicht mit
  „offenem“ vollzustellen. Die Leistungskarte zeigt zusätzlich ein Zählmarke („📋 2“), wenn eine Kriterienliste
  hinterlegt ist.
- **Kopiert, nicht verknüpft:** „Lehrgang kopieren“ nimmt die Kriterienliste jeder Leistung als Vorlage mit (wie die
  Beschreibung), mit neuen, eigenen Kennungen im neuen Lehrgang – ein Bearbeiten der Kopie wirkt sich nie auf das
  Original aus. Löschen eines Kriteriums oder der ganzen Leistung entfernt zugehörige Haken an Versuchen automatisch
  (Fremdschlüssel-Kaskade), wie es beim Löschen einer Voraussetzung schon der Fall war.
- Neue Tabellen `pruef_kriterien` (Definition je Leistung) und `pruef_versuch_kriterien` (Haken je Versuch), acht neue
  Endpunkte unter `/api/pruefungen` (`kriterien`, `katalog-`… bewusst nicht betroffen, siehe unten), `kriterien` als
  neues Feld an jeder Leistung im Lehrgang und an jedem Versuch.

**Getroffene Annahmen:**
- Die Kriterienliste gibt es nur für Leistungen **im Lehrgang**, nicht für Kataloge (Prüfungsleistungskataloge). Ein
  Katalog hat keine Teilnehmenden und keine Versuche, an denen sich ein Haken setzen ließe – die namensgebende
  Interaktion („mehrmals antippen, um durch die Zustände zu gehen“) ergibt dort keinen Sinn. Wer eine Kriterienliste
  auch als Katalog-Vorlage mitführen möchte, kann das als eigenen Auftrag nachreichen.
  **↳ Überholt, siehe Nachtrag „Kriterienlisten auch für Kataloge und beim Anlegen“ vom selben Tag.**
- Beim Bearbeiten eines Versuchs zählt ein reines Ändern der Kriterien-Haken nicht als „bearbeitet“ im Sinne der
  Verlaufsanzeige (kein neuer Verlaufseintrag, kein neues „bearbeitet von … am …“) – dafür gibt es keine eigene
  Versionsgeschichte je Kriterium, anders als bei Ergebnis/Zeit/Kommentar.

## Nachtrag (29.09.2026): Kriterienlisten auch für Kataloge und beim Anlegen

Erweitert die Kriterienliste des vorigen Nachtrags um die beiden dort bewusst ausgesparten Fälle:

- **Auch Katalog-Leistungen können eine Kriterienliste tragen.** Dieselbe Oberfläche (Dreizustands-Knöpfe ⬜/✅/❌ im
  Bewertungsdialog, Umsortieren/Umbenennen/Löschen im Bearbeiten-Dialog) wie bei einer Lehrgangs-Leistung – ein
  Katalog hat weiterhin keine Versuche, daher dient die Liste dort als reine Vorlage ohne Bewertungsteil. Verwaltet
  wird sie wie bisher über eigene Endpunkte (`/api/pruefungen/katalog-leistungen/<id>/kriterien`,
  `/api/pruefungen/katalog-kriterien/<id>`, `.../reihenfolge`), Rechte wie beim übrigen Katalog: nur Administration.
- **Beim erstmaligen Anlegen einer Leistung** – Lehrgang wie Katalog – lässt sich die Kriterienliste jetzt direkt im
  selben Dialog mit aufbauen, statt erst nach dem Speichern warten zu müssen: Ein rein lokaler Entwurf (Hinzufügen,
  Entfernen, Umsortieren im Speicher des Browsers, ohne eigene Endpunkte, solange die Leistung noch keine Kennung
  hat) wird beim Anlegen als Liste von Bezeichnungen mitgeschickt und in derselben Datenbank-Transaktion wie die
  Leistung selbst gespeichert.
- **Katalog → Lehrgang kopiert jetzt auch die Kriterien mit.** Wird beim Anlegen eines Lehrgangs ein Katalog als
  Vorlage gewählt, entstehen zu jeder übernommenen Leistung auch ihre Kriterien neu (eigene Kennungen, wie die
  Leistungen selbst) – eine spätere Änderung am Katalog wirkt sich weiterhin nie auf einen schon angelegten Lehrgang
  aus (geprüft: Umbenennen eines Katalog-Kriteriums nach dem Kopieren ändert die Kopie im Lehrgang nicht).
- Neue Tabelle `pruef_katalog_kriterien` (Definition je Katalog-Leistung, gleicher Aufbau wie `pruef_kriterien`);
  jede Katalog-Leistung liefert jetzt ebenfalls ein `kriterien`-Feld.

**Hebt eine Annahme des vorigen Nachtrags auf:** Kataloge kennen jetzt doch Kriterien (siehe oben). Die zweite
Annahme jenes Nachtrags (Kriterien-Haken zählen nicht als „bearbeitet“) gilt unverändert weiter.

## Nachtrag (29.09.2026): Beispieldaten als eigenständiges Entwicklungswerkzeug

- **`scripts/beispieldaten.py`** (neu, außerhalb von `app/`): legt von der Kommandozeile aus (`python
  scripts/beispieldaten.py`) unter dem ersten Administrator-Konto denselben SR1-/SR2-Beispieldatensatz an wie das
  frühere `app/beispieldaten.py` – laufender SR1- und abgeschlossener SR2-Lehrgang, erfundene Personen,
  Voraussetzungen, Bewertungen, eine Nachprüfung, Lehrgangsergebnisse – jetzt zusätzlich mit **Kriterienlisten** an
  zwei Leistungen (Wurfsackwurf: drei Kriterien mit gemischten ✅/❌/nicht-bewertet-Haken an mehreren Versuchen;
  Eigensicherung: vier Kriterien ohne Versuche, zeigt den frisch angelegten Zustand) und korrekt gesetztem
  `ist_leitung` (die Spalte kam erst nach dem alten Skript dazu).
  - **Kein Ersatz für den entfernten Weg in der Anwendung.** Kein Knopf, keine Route, kein Import in `app/`; das
    `Dockerfile` kopiert nur `app/` ins Abbild, das Skript kommt dort nie mit. Gedacht ist es ausschließlich dazu,
    eine lokale Entwicklungsdatenbank (`DATA_DIR`, wie bei `run.py` standardmäßig `./data`) von Hand mit Testdaten
    zu füllen – etwa nach einem frischen Klon oder einem geleerten `DATA_DIR`.
  - Geprüft: Lauf gegen eine frische Testdatenbank, Kriterien und Haken stichprobenartig über die Datenbank
    nachgezählt (7 Kriterien, 18 Haken in der erwarteten Verteilung), die bestehenden 17 Tests bleiben unberührt,
    da das Skript von keinem App- oder Testcode importiert wird.

## Nachtrag (29.09.2026): X/Y erfüllte Kriterien als Indikator in Matrix, „je Leistung“ und „je TN“

- Hat eine Prüfungsleistung eine Kriterienliste, zeigt jede Zelle mit einem Versuch jetzt zusätzlich „📋 X/Y“
  (erfüllte von insgesamt definierten Kriterien) – in der Matrix, in „je Leistung“ und in „je TN“ gleichermaßen,
  da alle drei Ansichten dieselbe Zellen-Funktion (`zelleHtml`) teilen. Gezählt wird nur der letzte Versuch der
  Zelle und nur „erfüllt“ (✅); „nicht erfüllt“ (❌) und noch nicht bewertete Kriterien zählen nicht zu X, senken Y
  aber auch nicht – Y ist immer die volle Länge der Kriterienliste. Ohne Versuch (Status „offen“) erscheint kein
  Indikator, auch wenn die Leistung Kriterien hat – vor dem ersten Versuch gibt es nichts zu berichten. Leistungen
  ohne Kriterienliste bleiben unverändert ohne das Symbol.
  - Das Badge sitzt wie die vorhandene Anhang-Büroklammer im Textblock der Zelle (`.txt`), nicht in der Zeile mit
    Prüfer und Uhrzeit (`.sub`) – letztere blendet die schmale Matrix auf dem Telefon aus, das Badge bleibt dort
    bewusst sichtbar, weil genau dort der schnelle Überblick ohne Aufklappen am meisten zählt.
  - Neues Feld `kriterien_erfuellt` an jeder Zelle in der Teilnehmerliste des Lehrgangs (`GET
    /api/pruefungen/lehrgaenge/<id>`, `teilnehmer[].leistungen[<leistung_id>].kriterien_erfuellt`) – die Gesamtzahl
    Y kommt weiterhin aus der schon vorhandenen Kriterienliste der Leistung selbst, dafür war kein neues Feld nötig.
  - Im Bewertungsdialog selbst (die eigentliche Detailansicht) ändert sich nichts – dort steht die Kriterienliste
    bereits vollständig mit jedem einzelnen Haken; der neue Indikator ist gezielt für die Ansichten davor gedacht.

## Nachtrag (29.09.2026): „je TN“ zeigt die Kriterienliste im Detail statt nur des X/Y-Kürzels

- **Verfeinert den vorigen Nachtrag für die Ansicht „je TN“:** Statt des kompakten „📋 X/Y“ steht dort jetzt direkt
  unter Zeit und Kommentar des letzten Versuchs die vollständige Kriterienliste als Zeilen mit ✅/❌ und Bezeichnung
  – wie es Mängelübersicht, Druckansicht „je TN“ und der Dialog „Alle Bewertungen“ für einen Versuch schon zeigen
  (`kriterienErgebnisHtml`, jetzt auch hier wiederverwendet statt neu gebaut). Nicht bewertete Kriterien bleiben
  unerwähnt. Matrix und „je Leistung“ bleiben beim kompakten Kürzel – dort stehen viele Zellen nebeneinander, wo
  eine volle Liste je Zelle die Übersicht sprengen würde; „je TN“ zeigt ohnehin nur eine Person mit reichlich Platz
  je Zeile, dort ist die Detailliste die bessere Wahl.
  - Neues Feld `kriterien_stand` an jeder Zelle der Teilnehmerliste (`teilnehmer[].leistungen[<id>].kriterien_stand`)
    – derselbe `{kriterium_id: erfüllt}`-Stand wie an `versuch["kriterien"]`, nur schon in der Lehrgangs-Detailantwort
    enthalten statt über einen eigenen Aufruf je Zelle nachgeladen werden zu müssen. `kriterien_erfuellt` bleibt für
    Matrix/„je Leistung“ bestehen und wird jetzt aus demselben Stand abgeleitet statt separat gezählt.
  - Die Liste liegt als eigenes `<li>` nach dem Knopf der Zeile, nicht darin: ein `<ul>` ist kein gültiger Inhalt
    eines `<button>`, das hätte der Browser sonst durch Verschieben „repariert“ und die Klickfläche verändert.

## Nachtrag (29.09.2026): Leistungstitel in „je TN“ nach Ergebnis eingefärbt

- Der Titel jeder Prüfungsleistung in der Ansicht „je TN“ ist jetzt grün, wenn der letzte Versuch bestanden ist,
  rot bei mangelhaft, und unverändert (Standardfarbe) ohne Versuch – dieselben Farben, die Symbol und Text der
  Zelle selbst schon tragen (`var(--ok)`/`var(--rot)`), nur zusätzlich am Titel. Zeit- und Kommentarzeile darunter
  behalten ihre eigene, unveränderte Farbe. Reines CSS/Markup, kein neues Feld – der Status steht an der Zelle
  bereits als `status` zur Verfügung. Matrix und „je Leistung“ bleiben unverändert: Dort trägt schon die ganze
  Zelle (Hintergrund, Rahmen, Symbol) die Ergebnisfarbe, ein zusätzlich eingefärbter Titel wäre dort doppelt.

## Nachtrag (29.09.2026): Kriterienliste (Ergebnis) untereinander statt nebeneinander

- Die kompakte ✅/❌-Kriterienliste eines Versuchs (`.kriterien-ergebnis`) stand bisher als Fließtext nebeneinander
  und brach nur am Zeilenende um – bei mehr als zwei, drei Kriterien oder längeren Bezeichnungen unübersichtlich.
  Sie steht jetzt als echte Liste untereinander. Eine reine CSS-Änderung (`flex-direction: column` statt `flex-wrap:
  wrap`), wirkt deshalb überall, wo diese Liste erscheint: „je TN“, „Bisherige Versuche“ im Bewertungsdialog, der
  Dialog „Alle Bewertungen“, die Mängelübersicht und die Druckansicht „je TN“.

## Nachtrag (29.09.2026): Schwebende Formatleiste statt fester Toolbar bei der Beschreibung

- Die Beschreibung einer Prüfungsleistung (Lehrgang wie Katalog) hatte bisher eine feste Werkzeugleiste über dem
  Textfeld (Toast UI in Standardeinstellung: Überschrift, Fett, Kursiv, Aufzählung, Nummerierte Liste, Link als
  sechs feste Symbole). Jetzt gibt es dort keine feste Leiste mehr – wie im Wiki-Editor erscheint bei markiertem
  Text eine schwebende Formatleiste mit genau diesen sechs Werkzeugen (Überschrift/Text und Listen in einem
  „Umwandeln in …“-Auswahlfeld, dazu Fett, Kursiv, Link), direkt über der Auswahl.
  - **Kein neuer Editor, keine neue Bibliothek.** Beide Editoren – Wiki wie Prüfungen – laufen auf demselben
    Toast-UI-Editor; das Wiki blendet seine eigene feste Toolbar schon länger aus (`toolbarItems: []`) und ersetzt
    sie durch eine solche Leiste. Für die Beschreibung reicht ein schlankes Gegenstück, gebaut auf denselben
    öffentlichen Editor-Befehlen (`exec`, `getSelection`, `setSelection`, `replaceSelection`) wie das große Vorbild
    – ohne dessen Wiki-eigene Bausteine (Spalten, Callouts, synchronisierte Abschnitte, Tabellen), die in einer
    einzelnen Beschreibung keinen Sinn ergäben. Neue Funktionen `mdBubbleEinrichten` und `linkEinfuegenDialog` in
    `pruefungen.js`; die vorhandene CSS für schwebende Leisten (`.ed-bubble` in `app.css`) wird unverändert
    mitbenutzt, keine neuen Symbole nötig außer dem einen Ketten-Symbol für „Link“.
  - Link einfügen öffnet einen eigenen kleinen, gestapelten Dialog (Text, Adresse) statt des großen Link-Dialogs
    des Wikis mit Ziel/Attributen – dafür braucht es in einer kurzen Ablaufbeschreibung keine weiteren Optionen.
    Der Dialog liegt als eigenes `<dialog>`-Element neben dem Leistungsdialog (wie `S.confirm`), nicht über
    `dialogOeffnen`: Letzteres würde den offen stehenden Leistungsdialog überschreiben und dessen noch unfertig
    ausgefüllte Felder leeren.
  - Die Formatleiste hängt am `<dialog>` der Leistung selbst, nicht an `document.body` wie beim Wiki: Ein modal
    geöffneter `<dialog>` (`showModal()`) liegt im eigenen Top-Layer des Browsers, ein an `document.body`
    gehängtes Element bliebe trotz hohem `z-index` dahinter verdeckt. `position: fixed` statt `absolute` macht
    ihre Position dabei unabhängig vom Bildlauf.
  - Geprüft: Formatleiste erscheint bei Textauswahl in beiden Dialogen (Lehrgangs- wie Katalog-Leistung) an der
    richtigen Stelle; Fett/Kursiv togglen korrekt inklusive aktivem Zustand an der Leiste; Aufzählung ↔
    Nummerierte Liste wandelt um; Link fügt mit vorausgefülltem markiertem Text einen echten Link ein und stellt
    die Auswahl nach dem Dialog wieder her. Die bestehenden 17 Tests bleiben unberührt (reine Oberflächenänderung,
    keine Schnittstelle betroffen).

## Nachtrag (29.09.2026): Aktionsspalte der Listen füllte nicht die ganze Zeile

- In der Lehrgangsliste (und ebenso in der Katalogliste sowie, unabhängig von den Prüfungen, in der
  Nutzerverwaltung) war die letzte Spalte mit den Knöpfen „Öffnen/Bearbeiten/…“ sichtbar niedriger als die
  übrige Zeile – der Hover-Hintergrund und die Zellenfläche endeten vor dem unteren Zeilenrand, sobald eine
  andere Spalte durch mehrzeiligen Inhalt (Titel, Nummer, Ort) höher wurde.
  - **Ursache:** Die Klasse `.btn-row` (`display: flex`) saß direkt auf dem `<td>`. Ein Tabellenzelle mit
    eigenem `display:flex` wird beim Tabellenlayout nicht mehr wie die übrigen Zellen auf die Zeilenhöhe
    gestreckt, sondern nur so hoch wie ihr Inhalt – hier die Knöpfe, meist niedriger als die Nachbarspalten.
  - **Behoben** durch Umhängen: `<td>` bleibt eine gewöhnliche Zelle (neue Klasse `.tabelle-aktionen` nur für
    einen kleinen mobilen Abstand), die Knöpfe stehen in einem `<div class="btn-row">` darin – wie überall sonst
    im Programm schon üblich. Die mobile Sonderregel für diese eine Zelle entfällt damit ersatzlos.
  - Geprüft: Zellenhöhe der Aktionsspalte stimmt jetzt exakt mit der Zeilenhöhe überein (per Messung), der
    Hover-Hintergrund deckt die ganze Zeile ab. Ein Kommentar an der `.btn-row`-Basisregel warnt jetzt davor,
    die Klasse künftig wieder direkt an ein `<td>` zu hängen.

## Nachtrag (29.09.2026): Größeres Profilbild in „je TN“, Gliederung unter dem Namen

- Das Profilbild im Kopf der Ansicht „je TN“ (interaktiv wie Druckansicht) ist von 76 auf 104 px gewachsen.
  Damit daneben kein Leerraum bleibt, steht die Gliederung jetzt immer – nicht mehr nur auf dem Telefon – unter
  statt neben dem Namen; beide teilen sich die neue Bildhöhe sinnvoll. Die bisherige, nur für schmale Bildschirme
  gedachte Sonderregel (Einzug per `padding-left`, passend zur alten Bildbreite) ist damit hinfällig und entfernt
  – das gestapelte Layout gilt jetzt einheitlich auf allen Breiten. Betrifft nur `.tn-block-kopf` (den Kopf dieser
  einen Ansicht); das kleinere Profilbild im Teilnehmenden-Dialog („Bild wählen …“) bleibt bei 76 px.

## Nachtrag (29.09.2026): Bugfix – Beschreibung wurde bei Überlänge stillschweigend gekappt

- **Fehlerbild:** Ein in die Beschreibung einer Prüfungsleistung eingefügtes Bild (per Einfügen aus der
  Zwischenablage oder Ziehen ins Textfeld – dafür gibt es keinen eigenen Hochladeweg, Toast UI bettet es
  ersatzweise als Base64-Text direkt im Markdown ein) konnte nach dem Speichern kaputt oder gar nicht mehr
  angezeigt werden.
- **Ursache:** `_leistung_felder()` in `api_pruefungen.py` schnitt `beschreibung_md` serverseitig auf 50.000
  Zeichen zu (`[:50000]`) – ohne Fehlermeldung, ohne Rückmeldung. Landete der Schnitt mitten im eingebetteten
  Base64-Bild (bei einem echten Foto sehr wahrscheinlich, ein Bild allein sprengt die Grenze oft schon), war das
  gespeicherte Markdown kaputt: `![…](data:image/png;base64,AAAA…` ohne schließende Klammer – kein gültiger
  Bildverweis mehr, `marked` rendert den Rest stattdessen als sichtbaren Text-Wulst. Betraf gleichermaßen
  Leistungen im Lehrgang und im Katalog (beide teilen sich `_leistung_felder`).
- **Behoben:** Eine zu lange Beschreibung wird jetzt mit 400 und der Meldung „Die Beschreibung ist zu lang
  (höchstens 50.000 Zeichen). Ein eingefügtes Bild wird als Text mitgezählt und ist dafür oft schon zu groß.“
  abgelehnt, statt stillschweigend beschädigt gespeichert zu werden. Die Meldung erscheint im Leistungsdialog
  wie jede andere Fehlermeldung als Toast; der zuvor gespeicherte Stand bleibt dabei unangetastet.
- **Nicht behoben, bewusst offengelassen:** Die eigentliche Ursache – dass Bilder in dieser Beschreibung
  überhaupt nur als roher Base64-Text landen, ohne echten Hochladeweg wie ihn Wiki-Artikel (`uploadFile()`,
  `addImageBlobHook`) oder Medien an einem Versuch (`orig`/`web`/`thumb`, HEIC/Video-Wandlung) längst haben –
  bleibt bestehen. Ein Bild, das unter der 50.000-Zeichen-Grenze bleibt, funktioniert weiterhin einwandfrei
  (geprüft: Einfügen, Speichern, Kartenvorschau, erneutes Öffnen zeigen es alle korrekt an); ein größeres, echtes
  Foto lässt sich damit aber weiterhin nicht sinnvoll einbetten – es scheitert jetzt nur ehrlich statt heimlich.
  Ob dafür ein echter Hochladeweg für diese Beschreibung gebaut werden soll, ist eine eigene, größere
  Entscheidung und war nicht Teil dieses Bugfixes.
- Neue Testzusicherung in `tests/test_pruefungen.py`: Ablehnung über der Grenze, unveränderter Altbestand nach
  der Ablehnung, Erfolg genau an der Grenze (50.000 Zeichen).

## Nachtrag (01.10.2026): Name in der Matrix öffnet direkt „je TN“

- Der Name in der ersten Spalte der Matrix ist jetzt ein Knopf: ein Klick wechselt direkt in die Ansicht
  „je TN“ für genau diese Person, statt erst über den Reiter zu wechseln und sie dort in der Auswahl zu
  suchen. Nur die Matrix – „je Leistung“ zeigt die Namen unverändert als reinen Text, dort öffnet ein Klick
  auf die Zeile bereits den Bewertungsdialog der gewählten Leistung.
  - Neuer Fall `bew-zu-tn` im gemeinsamen Klick-Verteiler der Seite: setzt `state.bewTn` und wechselt die
    Ansicht wie der Reiter „je TN“ selbst (`bewAnsichtSetzen`), dann wird neu gezeichnet.
  - Wiederverwendet den vorhandenen `.linkbtn`-Baustein (wie der Name in der Teilnehmenden-Liste, der den
    Bearbeiten-Dialog öffnet) – keine neue Gestaltung nötig. Funktioniert auch für eingefrorene Personen,
    da nur das Ansehen betroffen ist.

## Nachtrag (26.10.2026): Nachbesserung vor dem Merge – Esc, Fokus und Meldungen

Aus der Durchsicht vor dem Merge dev → main (bericht_pruefung_vor_merge_browser_module.md N3, N5).

- **Esc schließt „Prüfungsleistung anlegen/bearbeiten“ auch aus der Beschreibung.** ProseMirror (im Toast-UI-Editor)
  verschluckt jede Esc-Taste (`preventDefault`), der Dialog blieb deshalb offen, solange der Fokus im Editor stand.
  `mdEditorEinrichten` hört jetzt am Editor auf Esc und schließt den Dialog selbst – gilt für die Leistung im Lehrgang
  und im Katalog. Der Fokus geht danach wie bei jedem Dialog an den auslösenden Knopf zurück.
  Seit dem 11.12.2026 (UI/UX-Audit, Frage 8a) gilt das nur noch ohne Änderungen; ist etwas geändert, fragt Esc – auch
  aus der Beschreibung – erst „Änderungen verwerfen?“ (siehe „UI/UX-Audit, Paket P1“ oben).
- **Fokus beim Öffnen auf „Bezeichnung“** – beim Anlegen wie beim Bearbeiten. Toast UI nahm sich beim Anlegen des
  Editors selbst den Fokus (`autofocus`, Vorgabe an); jetzt `autofocus: false`. Am Touchgerät gilt weiter die app-weite
  Regel: Fokus auf den Titel, die Bildschirmtastatur geht nicht von selbst auf.
- **„Lehrgang bearbeiten“** (und jeder andere lange Dialog über `S.dialog`): Fokus aufs erste Feld statt auf den
  rollenden Dialogkörper (common.js; siehe CHANGELOG-Material.md, „Nachbesserung vor dem Merge – übrige Module“).
- **Meldungen ohne „Administration“:** „Nur die Lehrgangsleitung oder die Verwaltung der Riegenkarten darf das.“,
  „Kataloge pflegt nur die Verwaltung der Riegenkarten.“, Leerzustand der Kataloge „Die Verwaltung der Riegenkarten legt
  sie an.“ – die Stufe „Verwaltung“ in den Riegenkarten (die Plattform-Verwaltung hat sie überall). Bitte bestätigen:
  „Verwaltung der Riegenkarten“ statt eines neuen Rollennamens („Riegenkarten-Verwaltung“ steht nicht in der
  Designsprache) – **bestätigt am 02.11.2026** (Nutzer: „Alles offene bestätigen“).
- Tests: `tests/test_module_vor_merge.py` (Meldungen über die Schnittstelle, Editor-Einstellungen statisch),
  `tests/test_pruefungen.py` (Wortlaut der Katalog-Meldung); Browserprobe Chromium 1280 und Touch 390: Esc aus
  „Bezeichnung“ und aus der Beschreibung schließt, Fokus zurück auf „+ Prüfungsleistung anlegen“ bzw. „Bearbeiten“.

## Nachtrag (27.10.2026): Lieferung nach dem Merge – Knopfsprache, Tippflächen, Begriffe

- Seitentitel der Druckansicht „Prüfungsleistungen“ ohne Namen der Person (Browserverlauf), stattdessen der Lehrgang.
- „Teilnehmende“ statt „TN“/„Teilnehmende:r“ in allen sichtbaren Texten; Reiter „je Teilnehmende“.
- Knöpfe nach der Designsprache: kein `btn ghost`, keine Emoji/Pfeile in Knöpfen („Hoch/Runter/Löschen“, „Start/Stopp“,
  „Drucken“, „Verlauf“), je Ansicht eine rote Hauptaktion, Löschen-Auslöser grau mit Rückfrage, seltene Zeilenaktionen
  der Lehrgangs-, Katalog- und Leistungslisten im Zeilenmenü „Mehr“.
- Unter Touch: Voraussetzungs-Haken und Stempel 44 px, Felder in Dialogen 44 px.
- Lehrgangs- und Katalogliste auf breiten Bildschirmen höchstens 1280 px breit; „Alle Bewertungen“ ohne grauen Knopf.
Siehe CHANGELOG-Material.md, „Lieferung nach dem Merge, Teil B“.

## Nachtrag (27.10.2026): Info-„i“ statt Erklärsätzen

- Erklärungen, die nicht jeder bei jedem Besuch braucht, stehen hinter einem gekringelten „i“ am Begriff (Hover, Fokus,
  Antippen; Esc schließt): „Lehrgangsleitung und Referierende“ (das title „Lehrgangsleitung: darf …“ je Zeile entfällt),
  „Prüfungsleistungen aus Katalog übernehmen“, Seitentitel „Prüfungsleistungskataloge“, „Zeitansatz“ und
  „Kriterienliste“ (Katalog und Lehrgang), Excel-Import „Datei (.xlsx)“ und „ISC“ (die Schritte im ISC stehen in der Info).
- Das Schloss eingefrorener Personen: title je Zeile bleibt, dazu ein „i“ an „Teilnehmende“ und „Bewertung“, sobald
  jemand eingefroren ist.
Siehe CHANGELOG-Material.md, „Info-„i“ app-weit“.

## Nachtrag (02.11.2026): Nachbesserung aus der zweiten Durchsicht vor dem Merge

- **Kontosuche** (`GET /api/pruefungen/nutzer`): Name als Teil, E-Mail-Adresse nur ganz – als Teil ließ sie sich Zeichen
  für Zeichen erraten. Ohne Treffer nach einem „@“ sagt die Suche, dass die Adresse nur vollständig zählt.
- **Import-Vorschau:** je Ausbilder nur der Name des zugeordneten Kontos und „schon eingetragen“, keine Kontokennung.
- **Lehrgang kopieren:** nur Ausbilder mit passendem Konto (aktiv, Stufe); die übrigen nennt die Meldung nach dem
  Kopieren („Nicht übernommen – kein Konto mit Riegenkarten-Stufe: …“), der Dialog sagt „Referierende mit
  Riegenkarten-Stufe“.
- **Leitung:** Wer sich als Leitung im Dialog das Kennzeichen nimmt, bleibt Leitung in der eigenen Zeile (keine zweite).
- **Schritt 34:** Das Startprotokoll nennt jede Verknüpfung (Lehrgang, Freitext → Konto) und die Summe getrennt nach
  verknüpft, zusammengelegt und entfernt; Vorschau vor dem Merge mit `scripts/vor_merge_riegenkarten.py`.
- **Leitstelle:** „Inhalte“ zählt angelegte Lehrgänge und eigene Kataloge; der Löschdialog nennt die Kataloge.
Siehe CHANGELOG-Material.md, „Nachbesserung aus der zweiten Durchsicht vor dem Merge“.

## Nachtrag (04.12.2026): Tabelle Teilnehmende × Voraussetzungen schmal (Audit, F12)

- Abhakspalten etwa 56 px statt mindestens 110 px: unter dem Häkchen nur der Tag („03.11.“, grün/rot), der volle Stempel
  im `title` und im Namen des Knopfs, Tipp aufs Datum öffnet den Verlauf; Spaltenköpfe senkrecht (höchstens 160 px, bei
  wenig Fensterhöhe 96 px, „…“ mit vollem Namen im `title`); Speicherstand in der Zelle kurz, voll in einer Live-Region.
  Telefon-Karten unverändert. Test: `tests/test_pruefungen_matrix.py`.
Siehe CHANGELOG-Material.md, „Design: Maßnahmenplan nach Critique und Audit, Phase 2“.

## Nachtrag (04.12.2026): Robustheit (Audit, Phase 3)

- Datum unter dem Haken in der Tabelle Teilnehmende × Voraussetzungen mit der Maus mindestens 24 px hoch (A4);
  `scope="col"` an allen Spaltenköpfen (A6), Leistungsbeschreibungen mit Tabellen ebenso. Die Kopfleiste hat
  „Abmelden“ im Profilmenü (F9).
Siehe CHANGELOG-Material.md, „Robustheit: Maßnahmenplan nach Critique und Audit, Phase 3“.

## Nachtrag (04.12.2026): Zeilenlänge und „Löschen“ im „Mehr“ (Audit, Phase 4)

- Beschreibungen von Lehrgang, Katalog und Leistung, Hilfetexte und Leerzustände höchstens rund 70 Zeichen je Zeile
  (`--zeilenbreite: 55ch`; Leistungsbeschreibung bei 1280 px 68 statt 189 Zeichen), auch im Bewertungsdialog und im
  eingefrorenen Leistungsdialog; Hinweiskästen bleiben breit (F15).
- „Löschen“ einer Prüfungsleistung (Lehrgang und Katalog) steht im „Mehr“ der Leistung, die Rückfrage bleibt (F16).
- Neue Medien-Uploads verlieren ein Datum „19700101-000000“ vorn im Dateinamen (A10, gemeinsames `store_upload`).
Siehe CHANGELOG-Material.md, „Lesbarkeit und Telefon: Maßnahmenplan nach Critique und Audit, Phase 4“.

## Nachtrag (04.12.2026): Profilbild groß (Wunsch des Nutzers)

- Der Leuchtkasten, den ein Tipp auf das Profilbild öffnet, zeigt das Bild bis 720 px breit (am Telefon über die ganze
  Breite) statt höchstens 420 px – und als ganzes Bild aus einer neuen großen Fassung (längste Kante höchstens 1024 px,
  `media/pruefungen/avatar-gross/<gleicher Name>`). Vorher lag nur das runde 256-px-Bild vor; im Leuchtkasten wurde es
  hochgerechnet und wirkte verwaschen.
- Unter „je Teilnehmende“ steht das Profilbild 200 px groß (vorher 104 px; Telefon 140 px), aus der großen Fassung. Die
  Druckansicht behält 104 px.
- Server: `images.store_avatar(…, gross=True)` (nur Teilnehmende; Profilbilder der Nutzer unverändert),
  `delete_avatar` räumt beide Fassungen weg, `/media/pruefung/avatar-gross/…` mit denselben Rechten wie das kleine Bild,
  `bild_gross` im Teilnehmer-JSON (fehlt bei Bildern von vorher – die Oberfläche nimmt dann das kleine). Kein Schema.
- Test: `tests/test_pruefungen_tn_bild_gross.py`.

## Nachtrag (04.12.2026): Medien eines Versuchs ohne Dateinamen (Feinschliff, Schlussphase)

- Bilder und Videos eines Versuchs heißen für Vorlesehilfen „Bild n von m“ bzw. „Video n von m“ (Kachel, Großansicht und
  ihre Überschrift, „Bild 2 von 3 löschen“ am ✕ statt überall „Medium löschen“); der Dateiname steht weiter in den Angaben
  der Großansicht und in der Rückfrage beim Löschen.
Siehe CHANGELOG-Material.md, „Feinschliff: Maßnahmenplan nach Critique und Audit, Schlussphase“.

## Nachtrag (05.12.2026): Profilbilder scharf („Die TN Bilder sind sehr pixelig“)

- Zwei Ursachen. **Ältere Bilder** (vor dem 04.12.2026 hochgeladen) gibt es auf dem Server nur als 256-px-Quadrat; das
  Original wurde nie aufbewahrt. Der Leuchtkasten zog sie bis 720 px auf. Jetzt zeigt er sie in eigener Größe (256 px)
  mit dem Satz „Nur klein gespeichert (vor dem 04.12.2026 hochgeladen). Noch einmal hochgeladen, ist es auch groß
  scharf.“ – derselbe Satz steht im TN-Dialog statt „Quadratisch zugeschnitten, 256 Pixel“. Scharf werden sie nur durch
  neues Hochladen.
- **Neue Bilder** verkleinerte der Browser vor dem Hochladen in einem einzigen Schritt mit der Glättung „low“: Haare,
  Stoff und Kanten wurden treppig (Streifentest: in WebKit 64 von 128 Grauwerten daneben, gemessen in Chromium 8 dB
  Abstand zu Lanczos statt 21 dB). Jetzt halbiert `S.bildVerkleinern` (common.js) in Stufen mit
  `imageSmoothingQuality = "high"` – auch für das eigene Profilbild (profile.js).
- Die große Fassung hat jetzt bis 1600 px Kantenlänge statt 1024 (`images.AVATAR_GROSS`, im Browser
  `BILD_GROSS_KANTE`): Ein Hochformat steht im Leuchtkasten am Rechner gut 800 px hoch, bei doppelter Pixeldichte
  braucht das rund 1600 Pixel. Schon gespeicherte große Fassungen bleiben bei 1024.
- Kein Schema. Test: `tests/test_pruefungen_tn_bild_gross.py` (1600-px-Fassung, Streifentest im Browser, Leuchtkasten
  und TN-Dialog bei einem älteren Bild).

## Nachtrag (05.12.2026): Reiter mit Auswahlzustand (Maßnahmenplan Phase 5a, F1)

- Die Reiter des Lehrgangs und der Umschalter der Bewertung sagen Vorlesehilfen, welcher gewählt ist (`aria-selected`,
  `aria-controls` auf das `tabpanel`); nur der aktive liegt in der Tab-Reihenfolge, Pfeil links/rechts, Pos1 und Ende
  wählen den Nachbarn mit Umlauf. Test: `tests/test_plan_p5a_reiter.py`.
Siehe CHANGELOG-Material.md, „Barrierefreiheit: Maßnahmenplan Phase 5a“.

## Nachtrag (06.12.2026): Profilbild am Finger, Ergebnisknöpfe, große Schrift (Maßnahmenplan Phase 5b)

- Das Profilbild ist am Finger über 44 × 44 px tippbar (Namensspalte dafür 10 px eingerückt) und heißt für
  Vorlesehilfen „Profilbild von <Name> vergrößern“.
- Ergebnisknöpfe: nicht gesetzt in voller Farbe mit grauem Rand, gesetzt mit ✓ und fett (`.erg-knopf`); eingefrorene
  Zellen grau statt durchscheinend.
- Ohne Stempel kein leerer, namenloser Knopf mehr; Mängel-Druck mit `h2` je Person.
- Bei Text 200 % am Telefon rollen Teilnehmende, Bewertung und Mängel nicht mehr seitwärts.
- Test: `tests/test_plan_p5b_riegen.py`.
Siehe CHANGELOG-Material.md, „Robustheit und Ladeverhalten: Maßnahmenplan Phase 5b“.

## Nachtrag (06.12.2026): Rot nur bei Handlungsbedarf, ✓/✗ statt Emoji, Tablet (Maßnahmenplan Phase 5c)

- Rot und fett nur noch am laufenden Lehrgang; Zeilen mit offenen Voraussetzungen ohne rosa Fläche, die Plakette reicht.
- Reiter als Wischzeile am Telefon; kompakter Kopf auch bei geringer Fensterhöhe, Matrix am Tablet mit dichten Zellen.
- „✓ bestanden“ / „✗ mangelhaft“ statt 👍/👎, gewählt hell mit kräftigem Rand statt rot gefüllt; Kriterien als
  gezeichnete Kästchen mit Wort, „1 Anhang“ statt 📎.
- Spaltenköpfe der Voraussetzungen waagerecht, solange Platz ist (Entscheidung des Nutzers vom 06.12.2026).
- Titel im Linkstil ohne „Öffnen“, Namen durchgezogen unterstrichen, „zurück“ am zurückgenommenen Haken.
- Test: `tests/test_plan_p5c_riegen.py`.
Siehe CHANGELOG-Material.md, „Telefon-Dichte und Riegenkarten-Sprache: Maßnahmenplan Phase 5c“.

## Nachtrag (07.12.2026): Begriffe statt Kürzel, Plakette „eingefroren“, Löschen im Leuchtkasten (Maßnahmenplan Phase 5d)

- Eingefrorene Personen tragen die graue Plakette „eingefroren“ hinter dem Namen (Matrix und Teilnehmende: unter dem
  Namen bei den übrigen Plaketten) statt des Schlosses 🔒.
- „Nachprüfung“ und „n Voraussetzungen offen“ ausgeschrieben; in der dichten Matrix (< 900 px) „NP“ und
  „n Vorauss. offen“, erklärt im „i“ an „Bewertung“ (vorgelesen immer lang).
- Bilder und Videos im Bewertungsdialog ohne ✕ auf der Kachel; gelöscht wird im Leuchtkasten („Löschen“, Rückfrage).
- Test: `tests/test_plan_p5d_navi.py`.
Siehe CHANGELOG-Material.md, „Klartext, Begriffe und Kleinigkeiten: Maßnahmenplan Phase 5d“.

## Nachtrag (07.12.2026): Matrix am Telefon ohne Bildlauf der Seite (Neubewertung nach Phase 5, C2/B3)

- Rückschritt aus Phase 5d behoben: In der Bewertung „Matrix“ wurde die Seite am Telefon breiter als das Fenster
  (589 statt 390 px), sobald eine „Nachprüfung“ in einer Spalte rechts außerhalb des Rollrahmens stand – die versteckte
  Langform („Nachprüfung“ für Vorlesehilfen) hing am Dokument statt an der Zelle. In WebKit (iPhone) rollte dadurch die
  ganze Seite samt Kopfleiste seitwärts. Die Zelle ist jetzt der Bezugskasten (`pruefungen.css`,
  `.bew-matrix .zelle { position: relative; }`); der Rollrahmen schneidet wieder ab.
- Test: `tests/test_plan_p5d_navi.py` (390 und 360 px, Nachprüfung in der letzten Spalte: Seite so breit wie das
  Fenster, Langform bleibt im Text).

## Nachtrag (07.12.2026): Matrix, Listenzelle, Dialoge, Lehrgangskarten (Maßnahmenplan Phase 6)

Befunde C3 = B4, F2, F3, F4 (P2) und F15, F20, F30, F32, C12, F29, C9, B8, B13 der Neubewertung vom 07.12.2026. Nur
Oberfläche (`pruefungen.js`, `pruefungen.css`, `pruefungen.html`); kein Schema. Nicht gebaut: F21 (Profilbild unter „je
Teilnehmende“ – die 200 px sind ein Wunsch vom 04.12.2026).

- **Matrix (F2):** Dichte Zellen (Zeichen und Ergebniswort), sobald die Leistungsspalten in voller Form nicht alle in
  den Rahmen passen – gemessen beim Zeichnen und bei neuer Fenstergröße statt fest bis 900 px Inhaltsbreite. Bei 1024,
  1280 und 1920 px stehen alle fünf Leistungen im Bild (vorher zwei, drei, vier); den Platz, der bleibt, bekommen die
  Leistungsspalten.
- **Tastatur in der Matrix (C3/B4):** Eine fokussierte Zelle steht neben der klebenden Namensspalte, nie darunter
  (`scroll-padding-left` in Breite der Spalte; angeschnittene Zellen holt der Tastaturfokus ganz ins Bild). Vorher
  lagen 277 von 277 px verdeckt.
- **„je Leistung“, „je Teilnehmende“ (F3):** Ab 700 px Inhaltsbreite steht die Zelle einzeilig neben dem Namen –
  Zeile 60 statt 153 px, bei 1280 × 900 sechs statt zwei Personen im ersten Bild.
- **Nebenzeile der Zelle (F4, B13):** „wer · wann · Zeit“ in 14 px; am Telefon nur Tag mit Uhrzeit und darunter die
  Zeit. Kein Trennpunkt mehr am Zeilenanfang (auch im Stempel der Voraussetzungen in den Karten).
- **Dialoge (F15):** Die Knopfzeile klebt auch mit der Maus am unteren Rand; im Bewertungsdialog bleibt „Schließen“
  sichtbar, auch über drei Versuchen mit Medien. Der Bewertungsdialog hat am Rechner nur noch einen Rollbalken (die
  unsichtbaren Texte für Vorlesehilfen hingen am Dialog statt am rollenden Inhalt).
- **Lehrgangsliste am Telefon (F20):** Karten ohne Feld-Etiketten – Titel mit „Mehr“ daneben, Nummer und Ort,
  Datum · Status · „n Teilnehmende“ in einer Zeile, Fortschritt mit Balken; 163–233 statt 301–344 px je Karte.
- **Kleinigkeiten:** „Titel / Lehrgangsbezeichnung (Pflicht)“ (C12); der Leerzustand der Lehrgangssuche nennt den
  nächsten Schritt und hat „Suche leeren“ (F29); im Kopf je Person (Mängel, Druck) stehen Name und Gliederung auf einer
  Linie (F30); „zurückgenommen“ statt „zurück“ unter dem leeren Kasten (F32); die Großansicht hat einen Namen (C9);
  Platzhalter des Beschreibungsfelds in Grau mit 5,2 : 1 (B8); „je Teilnehmende“ einzeilig, die Auswahl „Teilnehmende“
  passt am Telefon in ihr Feld, „Prüfungsleistungs-kataloge“ trennt an der Wortfuge, der Name ragt nicht mehr aus der
  klebenden Spalte (B13).
- Test: `tests/test_plan_p6_riegen.py`.
Siehe CHANGELOG-Material.md, „Maßnahmenplan Phase 6: Befunde der Neubewertung vom 07.12.2026“.

## Nachtrag (07.12.2026): ein Auswahlstil für Umschalter und Ergebnisknöpfe (Maßnahmenplan Phase 6, F16)

- „Matrix / je Leistung / je Teilnehmende“, das Lehrgangsergebnis und die Ergebnisknöpfe im Bewertungsdialog zeigen
  „gewählt“ wie alle Umschalter der App: weiße Fläche, kräftiger Rand, fette Schrift (vorher rot bzw. grün getönt). Die
  Ergebnisknöpfe tragen den Rand in der Farbe des Ergebnisses und kein zweites Häkchen neben ihrem ✓ bzw. ✗.
- Test: `tests/test_plan_p6_stil.py`.
Siehe CHANGELOG-Material.md, „Nachtrag zu Phase 6 (07.12.2026)“.

## Folgerunde zu Phase 6 (07.12.2026)

- Pflichtfelder sagen es überall gleich: „Titel (Pflicht)“ im Katalog, „Bezeichnung (Pflicht)“ an der Prüfungsleistung,
  „Nachname (Pflicht)“ an der Person – wie „Titel / Lehrgangsbezeichnung (Pflicht)“.
- Die klebende Knopfzeile der Dialoge gilt jetzt in der ganzen App; der eigene Block der Riegenkarten ist entfallen.
- Die Beschreibung der Prüfungsleistung heißt für Vorlesehilfen „Beschreibung – Ablauf“ (mehrzeiliges Textfeld); „Fett“
  und „Kursiv“ der Textleiste sagen, ob sie anliegen, und zeigen „an“ als Rand in Anthrazit.
- Test: `tests/test_plan_p6_folge.py`.
Siehe CHANGELOG-Material.md, „Folgerunde zu Phase 6 (07.12.2026)“.

## Zweite Folgerunde zu Phase 6 (08.12.2026)

- „Link einfügen“ (Beschreibung der Prüfungsleistung) kennzeichnet „Adresse (Pflicht)“.
- Test: `tests/test_plan_p6_folge2.py`.
Siehe CHANGELOG-Material.md, „Zweite Folgerunde zu Phase 6 (08.12.2026)“.

## Sicherheitszustände (08.12.2026, Maßnahmenplan vom 08.12.2026, Phase 1)

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md; hier, was die Riegenkarten betrifft. Kein Schema.
- Lehrgangsergebnis am Namen (F11, Entscheidung des Nutzers): Die Namensfarbe grün/rot bleibt, davor steht das Zeichen
  „✓“ bzw. „✗“ (`.erg-zeichen`, `aria-hidden`; Vorleseprogramme hören weiter „, Lehrgang bestanden“) – in der Liste der
  Teilnehmenden, der Matrix, „je Leistung“, „je Teilnehmende“, im Bild- und Bewertungsdialog und im Druck.
- Bewertungsmatrix (F12): „bestanden“ ohne grüne Fläche und ohne grünen Rand, das „✓“ grau, das Wort in Anthrazit;
  „✗ mangelhaft“ bleibt die rote Zelle mit Wort. Leistungstitel „je TN“, Versuchskarten, Zähler, Kriterien, Verlauf und
  Mängelkarten färben über die Status-Tokens (Grün nur „bestanden“, Rot nur „mangelhaft / nicht bestanden“).
- Rot entlastet: Titel der Lehrgangsliste als Link in Anthrazit; Name als Knopf beim Überfahren kräftiger unterstrichen
  statt rot; Hinweise auf Handlungsbedarf im laufenden Lehrgang im dunklen Rot (`--status-gesperrt-text`).
- Test: `tests/test_plan0812_p1.py`, `tests/test_pruefungen_ergebnis_name.py` (Zeichen).

## Dunkelmodus (08.12.2026, Maßnahmenplan vom 08.12.2026, Phase 1b)

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md; hier, was die Riegenkarten betrifft. Kein Schema.
- Die Riegenkarten folgen dem dunklen Schema über die Tokens: Matrix, Ergebnisse am Namen (✓/✗ mit grünem bzw. rotem
  Namen in der helleren Stufe), Mängel, Fortschritt und Versuche bleiben in beiden Schemata lesbar.
- Stoppuhr „überschritten“, hängender Versuch und Fehlertexte über `--rot-text`; der Stoppuhr-Banner (gelb) mit dunkler
  Schrift (`--anthrazit-fest`); Diktat „an“ und die Zahl offener Mängel rot mit weißer Schrift.
- Beschreibungs-Editor (Toast UI) im Dialog „Prüfungsleistung anlegen/bearbeiten“: im Dunkeln dunkle Fläche und helle
  Schrift (eigene Regeln in app.css), hell unverändert.
- Test: `tests/test_plan0812_p1b.py`.

## Dunkelmodus entfernt (08.12.2026)

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md; hier, was die Riegenkarten betrifft. Kein Schema.
- Die Riegenkarten sind wieder nur hell. Stoppuhr „überschritten“, hängender Versuch und Fehlertexte wieder über
  `--rot`, Stoppuhr-Banner über `--anthrazit`, Diktat „an“ über `--weiss` (gleiche Farben wie bisher im hellen Bild).
- Der Beschreibungs-Editor (Toast UI) hat keine eigenen Regeln für das dunkle Schema mehr.
- Test: `tests/test_dunkelmodus_entfernt.py`.

## UI/UX-Audit – GL (11.12.2026)

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md; hier, was die Riegenkarten betrifft. Kein Schema.
- **Rückweg (V-01):** Über Lehrgang, Katalogliste und Katalog steht der Pfad „Riegenkarten / …“ (Baustein `.pfad`,
  ohne Unterstrich, aktuelle Seite ohne Link); bis 600 px wie bisher „← Alle Lehrgänge“ bzw. „← Alle Kataloge“, jetzt
  mit 44 px Trefferfläche am Finger. Die alte Zeile `a.zurueck` ist fort.
- **Druckansicht (DP-12, DP-06):** Am Bildschirm „Schließen“ (grau) neben „Drucken“ (rot) – schließt den Tab, den der
  Lehrgang geöffnet hat, sonst zurück in den Lehrgang auf den Reiter „Mängel“ bzw. „Bewertung“. Auf Papier oben die
  Kopfzeile „strömis.de · Riegenkarten“ mit Datum; Marken als Umriss in der Statusfarbe (DP-03).
- **Seitenrand (V-02):** 20 px am Telefon statt 12 px. **Kopfknöpfe (V-03):** gestreckt nur bis 600 px Inhaltsbreite
  (Container `liste`), vorher bis 760 px Fensterbreite.
- **Großansicht (L4-13):** Medien und Profilbild mit ✕ in der Fensterecke und Startfokus auf ✕.
- **Wenig Höhe:** die Regeln für flache Fenster (Stoppuhr, Bewertung, Textfelder) gelten bis 560 statt 500 px.
- **Plakette „eingefroren“:** In „je Teilnehmende“ rückt sie unter den Namen, wenn beide nicht in die Zeile passen –
  mit 20 px Seitenrand schob sie die Seite bei 360 px sonst 3 px seitwärts (Übung „Lehrgangsergebnis“).
- Tests: `tests/test_ux_gl_rueckweg_browser.py`, `tests/test_ux_gl_layout_browser.py`, `tests/test_ux_gl_druck_browser.py`,
  `tests/test_ux_gl_grossansicht_browser.py`.

## UI/UX-Audit – GV Grundlage Verhalten (11.12.2026)

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md; hier, was die Riegenkarten betrifft. Kein Schema.
- **Bewertung (RK-06):** Die klebende Knopfzeile des Bewertungsdialogs hält ihre gemessene Höhe frei (bis 126 px mit
  dem Speicherstand) – Pflichtmeldung und fokussiertes Feld liegen nicht mehr darunter. „Gespeichert …“ steht nicht
  grün, solange „mangelhaft“ auf den Kommentar wartet: „Gespeichert 13:02 – „mangelhaft“ wartet auf den Kommentar“.
- **Fokus (L4-02, RK-03):** Nach Speichern, Löschen, Hochladen, ↑/↓, „Bewertung schließen“ und „Nachprüfung
  durchführen“ steht der Fokus am Gegenstück im neu Gezeichneten bzw. an der Überschrift des Bereichs, nie auf BODY
  (Fokuswächter in common.js).
- **Fehler (DS-10):** Ein Fehlerstil – `aria-invalid` mit Meldung unter dem Feld (`S.feldFehler`); die zweite
  Markierung `.pruef-dlg .fehler` ist entfernt.
- **Rückfragen (LS-07):** Lehrgang, Katalog und Medium löschen fragen „Lehrgang „Name“ löschen?“ mit der Folge als Satz.
- **Platzhalter (LS-G01):** „Funktion“ im Lehrgang zeigt auf schmalen Feldern die Kurzform, vorgelesen „Funktion
  (optional)“.
- **Zum Inhalt (SN-04, SN-10):** landet unter der Kopfleiste (vorher 24 px darunter verdeckt).

## UI/UX-Audit – GT Texte und Begriffe (11.12.2026)

Teil des gleichnamigen Abschnitts in CHANGELOG-Material.md; hier, was die Riegenkarten betrifft. Kein Schema.
- „Importieren“ im Kopf und im Menü „Mehr“ (statt „Import“), Dialog „Teilnehmerliste importieren“ (+ „– Vorschau“).
- „Kopie anlegen“ im Menü eines Lehrgangs (statt „Kopieren“), Dialog „Kopie des Lehrgangs anlegen“ mit Fuß „Anlegen“;
  auch „Lehrgang anlegen“ schließt mit „Anlegen“.
- Funktionen in der Auswahlliste: „Referierende“ und „Helfende“; Platzhalter der Personensuche „Name oder E-Mail“, die
  Mindestlänge im Hilfetext darüber („… (ab 2 Zeichen).“ – der längere Platzhalter wurde am Telefon abgeschnitten). Die Rollen „Ausbilder“ und „Prüfer“ bleiben.
- Hochladegrenze mit Komma (`S.groesseMb`), Seitentitel der Mängelübersicht wie die h1.
- Test: `tests/test_ux_gt_texte.py` (Riegenkarten).
