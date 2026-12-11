# strömis.de

Übungsobjekte für die seiltechnische Rettung und Übungsgewässer für die Strömungsrettung auf einer Karte katalogisieren (Ankerplätze) – plus ein gemeinsames Wiki (Strömipedia), die Prüfungen der Lehrgänge (Riegenkarten) und Ausrüstungsbestand mit Prüfnachweisen (Materialablage). Ein Docker-Container, Gestaltung nach dem DLRG-Handbuch Corporate Design.

## Was die Anwendung kann

**Module und Adressen** (Umbenennung vom 26.10.2026, Wunsch des Nutzers): Die Module heißen **Strömipedia** (bis dahin „Wiki“), **Ankerplätze** („Spots“, die Karte), **Riegenkarten** („Prüfungen“ – Lehrgänge, Kataloge, Prüfungen abnehmen), **Materialablage** („Material“) und **Leitstelle** („Verwaltung“). Umbenannt sind nur die sichtbaren Namen und die Seitenadressen; die Rollen („Material-Verwaltung“, „Wiki-Verwaltung“, „Plattform-Verwaltung“), die Stufe „Verwaltung“ in jedem Modul, die Begriffe in den Modulen (Album, Lehrgang, Katalog, Prüfer, die Prüfungen der Materialablage) und alle internen Schlüssel (`recht_<modul>`, `auth.MODULE`, Datei- und Endpunktnamen) bleiben. Namen und Adressen stehen an einer Stelle: `app/module.py`.

| Modul | Seiten (neu) | alte Adresse – leitet dauerhaft weiter |
|---|---|---|
| Startseite | `/` (seit dem 02.11.2026 über alle Module, siehe „Startseite“) | – |
| Strömipedia | `/stroemipedia`, `/stroemipedia/<slug>` | `/wiki`, `/wiki/<slug>`, auch `/strömipedia…` |
| Ankerplätze | `/ankerplaetze` | `/karte`, auch `/ankerplätze` |
| Riegenkarten | `/riegenkarten`, `/riegenkarten/kataloge[/<id>]`, `/riegenkarten/<id>[/druck]` | `/pruefungen…` |
| Materialablage | `/materialablage…` (Übersicht, Prüfungen, Bestand, Katalog, Artikel, „Echtheit prüfen“ `/materialablage/pruefen` …) | `/material…` (auch `/material/pruefen` aus gedruckten Protokollen) |
| Leitstelle | `/leitstelle` | `/admin` |

Die Weiterleitung (301, erster `before_request`-Haken, ohne Anmeldung und ohne Datenbankabfrage) gilt für GET und HEAD, behält die Abfrage (`?status=…`, `?freigaben=…`) – den Anker behält der Browser – und führt nur auf einen eigenen Pfad (festes Präfix plus der kodierte Rest, kein Host, kein Schema). Ein Schrägstrich am Ende einer Startseite (`/stroemipedia/`, `/ankerplaetze/`, `/riegenkarten/`, `/materialablage/`, `/leitstelle/`, auch `/wiki/` usw.) führt ebenso per 301 auf die Adresse ohne – nur diese fünf festen Pfade, Unterseiten mit Schrägstrich bleiben 404. `Cache-Control: max-age=86400`: Browser merken sich die 301 einen Tag, nicht unbegrenzt. Unverändert bleiben `/m/<token>` (QR- und NFC-Etiketten), `/api/…`, `/media/…`, `/static/…`, `/oeffentlich/…` und die früheren öffentlichen Adressen `wiki.strömis.de/<slug>` (seit dem 01.11.2026 Einstiege zur Anmeldung, siehe „Freigabe für alle Angemeldeten“). Gespeicherte Links in Wiki-Seiten (`](/wiki/<slug>)`) werden nicht umgeschrieben: Beide Schreibweisen gelten als interner Link (Rückverweise, Klick ohne Neuladen, Umschreiben im öffentlichen Teil); neue Links schreibt der Editor als `/stroemipedia/<slug>`. Festgeschriebene Protokolle bleiben, wie sie sind (sie tragen `strömis.de/material/pruefen`); neue Protokolle und Lebensläufe drucken `strömis.de/materialablage/pruefen` und „Materialablage · …“ im Kopf.

**Als App und Kontakt** (01.11.2026, Wünsche vom 28.10.2026): strömis.de lässt sich als App auf den Startbildschirm
legen (eigenes Fenster ohne Adressleiste, Maskottchen auf Rot als Symbol; ohne Netz nur eine Hinweisseite, nichts
Angemeldetes im Speicher – siehe „Als App installieren (PWA)“). Ganz unten auf jeder Seite stehen klein die
Kontaktadressen „Fragen: verwalter@stroemis.de · Fehler: bugs@stroemis.de“ (einstellbar unter Leitstelle →
Einstellungen, Gruppe „Seite“); passt eine Angabe allein nicht in die Zeile (Telefon mit großer Schrift), bricht sie nach
dem Doppelpunkt und notfalls in der Adresse um, statt über den Rand zu ragen (Plan Phase 5c, Rest B11 aus 5b).

**Meldungen und Suche, app-weit** (Plan Phase 5d, Critique F57/F61/F41): Kurzmeldungen (Toast) stehen ohne offenen Dialog
unten mittig – über allem, was dort fest steht oder gerade unten klebt (Abschlussleiste der Prüfung, Sammelleiste,
„Speichern“ der Einstellungen, Leiste der Einführung, „+ Album“); bisher standen sie am Finger oben und verdeckten die
Reiter des Moduls. Nur bei offener Bildschirmtastatur stehen sie oben unter der Kopfleiste. Eine Meldung kann einen
Knopf tragen (`S.toast(text, false, { aktion, tun })`, z. B. „Rückgängig“ in der Leitstelle); sie bleibt dann 8 s und
solange Maus oder Fokus auf ihr liegen. Die Taste **„/“** springt in die Suche der Seite (Nummernsuche, Strömipedia,
Katalog, Alben, Lehrgänge, Nutzer der Leitstelle, Startseite) – nicht in Eingabefeldern und im Editor (dort öffnet „/“
das Einfügemenü), nicht mit Strg, Alt oder Meta und nicht bei offenem Dialog.

**Wortlaut, app-weit** (UI/UX-Audit, Abschnitt GT, Entscheidungen des Nutzers vom 11.12.2026 – „für alles a“): ein Wort je
Sache in allen Modulen. Anlegen nach der Knopfregel „XY anlegen“, am Telefon „+ XY“ (auch „Seite anlegen“ / „+ Seite“ in
der Strömipedia); im Dialog zum Anlegen nennt der Titel den Gegenstand, der Fuß heißt „Anlegen“. Kopieren heißt
„Kopie anlegen“ (Strömipedia, Riegenkarten, Materialablage; „Kopieren“ allein meint die Zwischenablage), Einlesen
„Importieren“, Ausklappen „… anzeigen“ (nicht „zeigen“). Blättern „‹ Zurück“ / „Weiter ›“, Nachladen „Weitere anzeigen“.
Filter-Umschalter schreiben sich wie Reiter: das Wort groß, die Zahl ohne Klammer als graue Marke `.reiter-zahl` („Offen 17“);
Auswahlwerte beginnen groß („Persönlich“, „Textil“, „Periodische Prüfung“ in h1 und Reiter), Statusmarken bleiben klein
(„überfällig“, „einsatzbereit“) – PDF, CSV und Journal-Export nehmen weiter die Wörter aus `models.py`. Personen
neutral nach der Partizip-Regel („Teilnehmende“, „Referierende“, „Helfende“, „Ansprechperson“); Rollen und Stufen
(„Prüfer“, „Ausbilder“, „Redakteur“) bleiben, wie Rechte und Schnittstelle sie nennen. Platzhalter der Personensuche nennen,
wonach gesucht wird, und die Mindestlänge, wo sie ins Feld passt („Name – ab 3 Zeichen“; in den Riegenkarten „Name oder
E-Mail“ mit „ab 2 Zeichen“ im Hilfetext darüber; ohne Mindestlänge „Name oder Gliederung“). Der Seitentitel im Browser beginnt mit der h1 (außer der Startseite). Meldungen sagen, was passiert
ist und was zu tun ist, in du-Form („Versuch es gleich noch einmal.“); ohne Text vom Server setzt `S.api` einen solchen
Satz mit dem Status ein („Der Server ist gerade nicht erreichbar (Fehler 502). Versuch es gleich noch einmal.“). Zahlen und
Dateigrößen mit Dezimalkomma über `S.zahl(wert, stellen)`, `S.groesse(bytes)` (1 024 Byte je kB, unter 10 kB mit einer
Stelle, bis 999 kB ganze kB, darüber MB bzw. ab 1 000 MB GB mit einer Stelle – nie vierstellig mit Tausenderpunkt; 0 Byte
„leer“) und `S.groesseMb(mb)` aus `common.js` – nicht mit `toFixed`.

**Kopfleiste** (rote Bauchbinde): links Zeichen und Schriftzug (führt zur Startseite), rechts die Module, für die das
Konto freigeschaltet ist, und ganz rechts das **Profilmenü** – seit dem Maßnahmenplan vom 04.12.2026 (F9, Entscheidung
„Menü unter Profil“) klappt „<Name> Profil“ ein kleines Menü mit „Profil“ und „Abmelden“ auf, statt dass „Abmelden“ als
eigener Punkt in der Leiste steht (ein Punkt weniger, kein Abmelden aus Versehen). Es verhält sich wie „Mehr“: Klick
öffnet und schließt, Esc schließt und gibt den Fokus an den Knopf zurück, ebenso ein Klick daneben, Tab hinaus, Rollen
und Zurück; auf `/profil` trägt der Knopf die gelbe Linie des aktiven Punkts. Passt die Leiste nicht (Telefon, Tablet
hochkant, Konten mit allen Modulen), weicht erst der eigene Name, dann der Schriftzug, dann wandern die hinteren Punkte
in das Menü „Mehr“ – zuerst „Profil“ und „Abmelden“, dort als eigene Einträge (kein Menü im Menü), dann die Module von
rechts; der aktive Punkt bleibt stehen (auf `/profil` also das Profilmenü neben „Mehr“). Ohne JavaScript stehen
„Profil“ und „Abmelden“ wie früher als Punkte in der Leiste (`@media (scripting: none)`); Abmelden selbst braucht wie
die Anmeldung JavaScript (`POST /api/auth/logout`). Ohne Navigation (abgemeldet, Anmeldung, Fehlerseiten) steht auf
jeder Breite die volle Marke – Zeichen, Trenner, „Strömungsrettung“ und „strömis.de“ –, wie auf der Hinweisseite ohne
Netz; die Regeln, nach denen der Schriftzug weicht, gelten nur neben der Navigation (`.bauchbinde:has(.nav)`, SN-17).

**Layout-Grundlage** (UI/UX-Audit vom 11.12.2026, Abschnitt GL; Regeln und Tabelle am Kopf von `app.css`):
- **Skala der Umschaltbreiten:** Telefon bis 600 px (Inhaltsbreite, sonst Fenster), Tablet 601–1023 px, Rechner ab
  1024 px, „flach“ bis 560 px Fensterhöhe, Touch nur über `(pointer: coarse)` (kein any-pointer, kein `hover: none`).
  Begründete Ausnahmen (Riegenkarten-Listen und Bewertung bis 760 px, Strömipedia 1024–1180 px, die Kopfleiste …) stehen
  in der Tabelle. Kopfknöpfe stehen nur bis 600 px Inhaltsbreite über die volle Breite gestreckt.
- **Seitenrand:** `--seitenrand` (20 px) links und rechts am Inhalt jeder Seite, auch in Riegenkarten (vorher 12 px) und
  Strömipedia am Telefon bis 600 px (vorher 16 px); ab Tablet (601 px) behält die Strömipedia ihr Lesepolster (24/36 px).
- **Schmal (280 px, Fold zu):** Die Kinder der Layout-Bausteine (Kopfzeilen, Formularzeilen, Angabenlisten, Knopfzeilen)
  dürfen schrumpfen (`min-width: 0`), Pfade, Adressen und Angaben brechen notfalls im Wort um, Raster nehmen
  `minmax(min(X, 100%), 1fr)` – keine Seite rollt seitwärts.
- **Wenig Höhe:** eine Grenze `max-height: 560px` für alles (vorher 500 bzw. 520 px – das offene Fold mit 512 px fiel
  durch): die Kopfleiste rollt mit, Dialoge werden fast fensterhoch, die Leiste der Einführung steht unten, die
  Großansicht zweispaltig. Was dabei oben oder unten klebt oder schwebt, nimmt höchstens etwa ein Viertel der Höhe
  (`--flach-leiste`, 25dvh) und rollt in sich; die Module richten ihre Banner danach.
- **Rückweg:** Baustein `.pfad` (`S.pfad([{ text, href, zurueck }, …, { text }])` in `common.js`): ab 601 px der ganze
  Pfad ohne Unterstrich (Navigation), die aktuelle Seite ohne Link; bis 600 px statt des Pfads eine Zeile „← Elternseite“
  mit 44 px Trefferfläche am Finger. So in den Riegenkarten (Lehrgang, Kataloge, Katalog); die Materialablage behält ihr
  eigenes Markup mit demselben Verhalten (Pfad ohne Unterstrich). In der Strömipedia steht am Telefon (bis 640 px) über dem
  Titel einer Unterseite „← Titel der Oberseite“; der Lesemodus hat keine Hierarchie und keine Zeile.
- **Druck:** Ein Grundbaustein in `app.css` druckt jede Seite ohne Bedienung (Knöpfe, Suchfelder, Reiter, Menüs,
  Kartensteuerung, Einführung, `.no-print`; in der Materialablage auch Auswahlspalte, „Sortieren nach“ und die Wahl von
  Jahr und „Prüfer nennen“ im Jahresbericht), mit ungekürztem Pfad, kleineren breiten Tabellen (die Leitstelle druckt
  ihre Konten auch auf A4 – rund 700 px nach dem Seitenrand – als Tabelle, die ganz auf die Seite passt, nie als Karten)
  und Status-Marken als Umriss in der Statusfarbe – lesbar auch ohne „Hintergrundgrafiken“, ebenso „Mangel“, „Rückruf“
  und die Zähler der Materialablage. Banner der Materialablage drucken mit Rahmen statt Fläche und ohne Verbotszeichen.
  Nur auf Papier steht oben eine schmale Kopfzeile wie im PDF: „strömis.de · Modul“, Datum, rote Linie. Vor dem Druck
  öffnet `common.js` alle Aufklapper (`beforeprint`) und schließt sie danach wieder – außer denen, die ihren Inhalt erst
  beim Aufklappen laden (`data-nachladen`: Globale Suchen, Verlauf eines Kontos, Jahre der Prüfdurchgänge, „gilt für
  n Produkte“); sie bleiben zu. Das Album der Ankerplätze druckt seine Angaben einspaltig über den Bildern, ohne Karte. Die
  Druckansicht der Riegenkarten hat am Bildschirm „Schließen“ neben „Drucken“ (schließt den Tab, sonst zurück in den
  Lehrgang).
- **Großansicht** (`dialog.lightbox`: Album, Medien und Profilbild der Riegenkarten) wie in Materialablage und
  Strömipedia: ✕ ohne Kreis oben rechts in der Fensterecke, Startfokus auf ✕, dunkle Fläche dahinter; die Angabenspalte
  bleibt. Telefon quer und offenes Fold (bis 560 px Höhe): Bild links, Angaben rechts; Tablet hochkant und Telefon: Bild
  oben in voller Breite, so hoch, dass der Anfang der Angaben im Bild bleibt.

**Ankerplätze (Karte)**
- Bilder erscheinen als Thumbnail-Marker (fliederfarbene Umrandung = Seiltechnik, blaue = Übungsgewässer – dieselben Farben wie die Marke der Art im Album und der gewählte Filter; seit Plan Phase 5c, F43, nicht mehr Rot, das app-weit Alarm heißt). Beim Herauszoomen werden sie zu einem Stapel mit Zähler zusammengefasst; ein Klick zoomt hinein, auf der letzten Stufe fächern sie sich auf. Der Stapel ist ein Knopf mit eigenem Namen für Vorlesehilfen – „12 Bilder in 3 Alben – heranzoomen“, liegen alle Bilder auf einem Punkt „… – auffächern“ –; mit der Tastatur erreicht man ihn per Tab, Enter und Leertaste lösen ihn aus, danach steht der Fokus auf der Karte (Audit A5, Dezember 2026).
- Klick auf ein Bild öffnet das Album mit allen Bildern, allgemeinen Infos und der Ansprechperson (Name, Gliederung, Telefon, E-Mail, Hinweise). Hat ein Album noch kein Bild mit Position, sagt ein Satz, wie es auf die Karte kommt (Bild mit GPS hochladen oder „Auf Karte platzieren“).
- **Vorlesehilfen** (Plan Phase 5b, Critique F45, 05.12.2026): Die Seitenleiste (Alben, Album) ist keine Live-Region mehr –
  beim Öffnen wurde sonst ihr ganzer Inhalt vorgelesen. Angesagt wird nur ein kurzer Satz („Liste der Alben“ bzw.
  „Album „X“ geöffnet“), der Fokus springt auf die Überschrift der Leiste; beim Schließen geht er zurück auf das, wovon
  aus sie geöffnet wurde (Marker, „Alben“, Eintrag der Suche), sonst auf „Alben“ bzw. die Karte. Beim Tippen im Suchfeld
  bleibt der Fokus im Feld, beim Aufruf mit `#album=` gibt es weder Ansage noch Fokussprung.
- **Suche und Liste** (Gerätetest 01.11.2026): Das Suchfeld über der Karte („Album suchen: Name oder Ort“) sucht in Titel, Beschreibung und Gliederung der Ansprechperson der Alben – ein eigenes Ortsfeld hat ein Album nicht, der Ort steht meist im Titel oder in der Beschreibung; Groß/klein, Akzente und ß zählen nicht. Die Karte zeigt dann nur die Bilder der Treffer, die Liste die Treffer selbst; Enter öffnet einen einzelnen Treffer bzw. rückt mehrere ins Bild. „Alben“ schaltet die Liste auf und zu: Ist der eigene Standort bekannt (oder für die Seite schon freigegeben), heißt sie „In der Nähe“ und ist nach Entfernung sortiert (mit „x km entfernt“, Alben ohne Position am Ende), sonst alphabetisch mit „Standort verwenden“. Die Filter „Seiltechnik“, „Übungsgewässer“ und „Sonstiges“ – je Art einer, beschriftet wie die Marke im Album (`S.CAT`; seit Plan Phase 5d, F7, vorher „Gewässer“ und kein Filter „Sonstiges“) – gelten auch für die Liste (der gewählte trägt „✓“ und die Farbe seiner Art: Seiltechnik Flieder, Übungsgewässer Blau aus der Callout-Palette, Sonstiges Grau, Schrift schwarz; die Marke der Art im Album ebenso – Plan Phase 5c, F43); alle Alben bleiben in ihr (kein seitenweises Laden). Jeder Filter nennt hinter seinem Namen, wie viele Alben er auf der Karte zeigt (Alben mit mindestens einem Bild mit Position; bei einer Suche nur die Treffer – „Alle 6“, „Seiltechnik 2“; seit Dezember 2026, Plan Phase 2, F11), gezählt aus den geladenen Daten nach jeder Änderung; vorgelesen „Seiltechnik, 2 Alben auf der Karte“, der gewählte Filter als gedrückt. Die Liste zählt auch Alben ohne Position und sagt, wie beides zusammenpasst: „11 Alben · 10 auf der Karte · 1 ohne Position“ (mit Filter oder Suche „4 von 11 Alben · …“). Im Album stehen Telefon und E-Mail der Ansprechperson auf der Grundlinie ihrer Beschriftung (am Finger 44 px hohe Tippflächen; Plan Phase 5d, F44). Nach dem Löschen eines Albums steht die frische Liste da.
- **Eigener Standort** („◎“): Die Meldung kommt erst mit der Antwort der Ortung und nennt den Fall – nicht freigegeben, nach 20 Sekunden kein Standort (draußen braucht GPS einen Moment), am Gerät nicht verfügbar. Ist der Standort für die Seite im Browser blockiert, steht sofort ein Hinweis auf die Website-Einstellungen da; kommt gar keine Antwort (der Browser unterdrückt die Rückfrage), meldet sich die Seite nach 30 Sekunden. Solange gesucht wird, blinkt „◎“ blau.
- Jedes Bild hat Titel, Notiz, Objekthöhe, Höhe ü. NN, Aufnahmezeit, Koordinaten und ein Freitextfeld für weitere Infos. Alles ist nachträglich änderbar. Die Herkunft der Position („aus Bild“ oder „manuell“) wechselt in „Bild bearbeiten“ nur, wenn Breite oder Länge im Formular wirklich geändert wurden – wer nur den Titel ändert, behält den Geotag als Herkunft (Entscheidung des Nutzers vom 01.11.2026; der Server prüft es ebenso). Gespeichert werden überhaupt nur die Felder, die im Formular geändert wurden (seit dem 02.11.2026) – „Höhe ü. NN“ (im Feld auf eine Nachkommastelle) und die Aufnahmezeit (im Feld ohne Sekunden) bleiben sonst auf die Stelle genau erhalten.
- **Bilder auf die Karte ziehen** legt ein neues Album an: Ein kurzer Dialog fragt Titel und Art, dann wird hochgeladen. Liegt der Mittelpunkt der Geotags innerhalb von 2 km an einem Album, das man selbst führt, fragt die Anwendung anschließend, ob die Bilder dorthin gehören – dann wandern sie in das vorhandene Album und das neue löst sich wieder auf. Alben anderer in der Nähe werden genannt, aber nicht angeboten. Dateien über der Seitenleiste eines eigenen Albums kommen direkt in dieses Album.
- Beim Hochladen werden Geotag, Höhe und Aufnahmezeit aus den EXIF-Daten gelesen (JPEG, PNG, WebP, TIFF, HEIC/HEIF vom iPhone). Die Dateiauswahl und das Ablegen auf der Karte nehmen genau diese Bildformate und die Videos (MP4, M4V, MOV, WebM) an – die Liste kommt vom Server (`images.MEDIEN_ACCEPT`; GIF, BMP und AVIF lehnt er ab und lassen sich seit dem 01.11.2026 auch nicht mehr wählen). Bilder ohne Geotag werden erkannt; die Anwendung bietet direkt an, sie auf der Karte zu platzieren – per Tipp auf die Karte, über die Album-Position (den Mittelpunkt der Bilder des Albums mit Position; den Knopf „Album-Position übernehmen“ gibt es erst, wenn eines davon eine hat – auch ein eben platziertes), den eigenen Standort oder über eine Adresssuche, die die Karte an die gesuchte Stelle fährt. Die Suche läuft über den eigenen Server (Nominatim), damit die Adresse nicht mit der IP des Mitglieds nach außen geht.
- Kartenansichten (Ebenenwahl oben rechts): Satellit (Esri-Luftbild, Startansicht), Karte (OpenStreetMap) und Gelände (OpenTopoMap), Filter nach Seiltechnik/Übungsgewässer/Sonstiges. Über dem Luftbild liegt eine Beschriftungsebene mit Straßen, Orts- und Gewässernamen – sonst sieht man zwar die Kiesbank, weiß aber nicht, an welchem Fluss; sie erscheint nur zum Luftbild und ist über `SAT_LABELS_URL` austauschbar oder abschaltbar. Ist die Seitenleiste offen, rücken Zoom, Ebenenwahl und Rechtehinweise neben sie, statt darunter zu verschwinden. **Am Telefon** (bis 640 px; Plan Phase 5c, F42) stehen oben Suche und „Alben“, darunter die Filter als EINE Zeile, die seitlich rollt, wenn sie nicht passt (große Schrift; Randhinweis wie bei den Reitern der Materialablage) – die Leiste endet bei 158 statt 208 px; „+ Album“ steht unten links in der Daumenzone über der Karte (über einer Leiste der Einführung, unter der offenen Albumleiste). Die Kartenknöpfe heißen deutsch (Audit A14, Dezember 2026): „Vergrößern“, „Verkleinern“, „Kartenebene wählen“, „Meinen Standort anzeigen“; die Karte selbst heißt für Vorlesehilfen „Karte der Ankerplätze“ und nennt ihre Tasten (Pfeiltasten verschieben, Plus und Minus zoomen). Die Quellenangabe bleibt inhaltlich, wie sie ist – nur der Titel des Leaflet-Links ist übersetzt.
- Das Deckblatt eines Albums lässt sich festlegen (in der Großansicht eines Bildes „Als Deckblatt“). Es steht in der Albumliste und liegt auf der Karte im Bilderstapel eines Haufens obenauf. Ohne Wahl zeigt das Album sein erstes Bild.
- Ein Bild heißt nach seinem Titel, sonst nach dem Dateinamen – außer der besteht nur aus Ziffern (die Fotoauswahl von Android liefert „48698.jpg“) oder heißt „bild“: dann „Bild 3 von 5“ in Großansicht, Bildraster und Rückfrage beim Löschen. Der **Alternativtext** eines Bildes (Audit A10, Dezember 2026) ist seine Bildunterschrift – der Titel, der im Album unter dem Vorschaubild steht –, sonst „Bild n von m“, nie der Dateiname: im Album, in der Großansicht und in der Liste „Bilder ohne Geotag“. Beginnt der Dateiname eines neuen Uploads mit dem Datum der Unix-Zeit 0 („19700101-000000“ – ein Gerät ohne gestellte Uhr oder eine App ohne Aufnahmedatum), fällt das Datum weg bzw. wird durch das Aufnahmedatum aus dem EXIF ersetzt; bleibt kein Name, heißt die Datei „bild“ (`images.ursprungsname`). Ein EXIF-Aufnahmedatum am 01.01.1970 gilt als unbekannt. Ältere Uploads bleiben, wie sie sind. Nach dem Hochladen meldet ein Toast „n Bilder hochgeladen“; folgt die Frage nach Bildern ohne Geotag, steht das Ergebnis in ihr.
- Videos (MP4, MOV, WebM) können wie Bilder hochgeladen werden. Was nicht jeder Browser abspielt – vor allem Aufnahmen vom iPhone (.mov mit HEVC) – wird beim Hochladen nach H.264/AAC gewandelt und bekommt ein Vorschaubild aus dem Film; dafür bringt der Container ffmpeg mit – als statisch gebundenes Programm (GPLv3) aus dem Abbild `mwader/static-ffmpeg` von Docker Hub, festgenagelt über dessen Prüfsumme (bis 21.10.2026 von johnvansickle.com, das nicht mehr erreichbar war). Aus der Paketverwaltung kostete dasselbe rund 630 MB statt etwa 260 MB. Das gilt auch für Videos in Artikeln und für den **Bestand**: Nach jedem Start prüft ein Hintergrundlauf alle vorhandenen Videos und wandelt, was nötig ist – Verweise in Seiten, Fassungen und Anhangslisten ziehen mit, und die alte Adresse (`….mov`) führt weiter zum Film. Unter „Nutzer“ steht, solange es läuft, eine Zeile mit dem Stand; `VIDEOPFLEGE=0` schaltet den Lauf ab. Ein Klick auf ein Thumbnail öffnet direkt die Großansicht.

**Startseite** (`/`, Wunsch und Entscheidung des Nutzers vom 02.11.2026 „Start über alle Module“; `app/start.py`, `start.html`, `start.js`)
- Jedes angemeldete Konto mit mindestens einem Modul, „Meine PSA“ oder dem Lesemodus der Strömipedia landet hier – nach der Anmeldung (ein `next` geht vor), über das Logo und als Start der App (`start_url`). Einen Reiter „Start“ gibt es nicht; auf der Startseite ist keiner aktiv, „Strömipedia“ führt nach `/stroemipedia`. Ein Konto ganz ohne Bereich bekommt weiter die Hinweisseite „noch kein Bereich freigeschaltet“ (mit dem Weg ins Profil). Fehlerseiten führen „Zur Startseite“ (unter `/materialablage` mit Modulzugang weiter zur Übersicht der Materialablage).
- **Seite nicht gefunden** (404, seit der Critique vom 04.12.2026, F8): Angemeldete Konten mit Startseite bekommen darunter das Suchfeld der Strömipedia (wie auf der Startseite: mit Stufe oder im Lesemodus) und „Zuletzt besucht“ – dieselbe Quelle wie auf der Startseite, nach den Rechten von jetzt, höchstens fünf (`start.fehler_vorschlaege`, aus `error.html` gerufen, auch für die 404 der Materialablage). Ohne Anmeldung, ohne Bereich, in einer Übung und bei allen anderen Fehlern bleibt die Seite wie bisher.
- Kopf: „Hallo, <Name>“ (ohne Namen „Willkommen“) und das Suchfeld der Strömipedia (mit Stufe oder im Lesemodus) – es öffnet `/stroemipedia?suche=<Begriff>`, die **Trefferseite** der Strömipedia (siehe dort, „Suche“); der Begriff steht im Suchfeld (unter 1024 px im Feld „Artikel suchen“ der Suchzeile). Passt der Platzhalter „Strömipedia durchsuchen …“ nicht ganz ins Feld (Telefon), steht dort „Strömipedia“ (Plan Phase 5d; gemessen in `start.js`, der Name für die Vorlesehilfe bleibt).
- **Zu erledigen** (Critique vom 04.12.2026, F2, Entscheidung „Zu erledigen + ruhige Zeile“): oben die Zeilen aller Module, die Handeln verlangen, nach Dringlichkeit – Artikel gesperrt, Artikel überfällig, Artikel am Ende der Lebensdauer, gemeldete Mängel, Artikel deiner PSA nicht einsatzbereit, offene Mängel im Lehrgang (diese sechs mit roter Zahl; gesperrt und Lebensdauer seit dem Maßnahmenplan vom 08.12.2026, Phase 3, F26), Artikel ohne Eingangsprüfung (eine Zeile mit „x von y geprüft“ und kleinem Balken), offene Änderungsanträge, offene Kontoanfragen, Artikel bald fällig, Leistungen noch nicht abgenommen (`start.ZU_ERLEDIGEN`); jede Zeile führt wie bisher auf die passende Ansicht und nennt klein ihr Modul – seit Plan Phase 5d (F49) nur, wenn die Zeilen aus mehreren Modulen stammen. Ist nichts zu tun, steht nur „Gerade ist nichts zu erledigen.“ Die Zeilen stehen in so vielen Spalten von mindestens 260 px, wie die Breite hergibt (von links nach rechts gelesen); die Zahlen stehen rechtsbündig untereinander wie in den Kacheln (seit Dezember 2026, Feinschliff).
- **Kacheln** je Modul in der Reihenfolge der Navigation, nur Module, die das Konto nutzt, und nur mit Zahlen, die nicht schon unter „Zu erledigen“ stehen (keine Zeile doppelt); der Kopf führt ins Modul, darunter klein, was das Modul ist (`module.BESCHREIBUNG`, F4), jede Zeile mit einer Zahl über 0 auf die passende (möglichst gefilterte) Ansicht. Module ohne weitere Zahlen stehen kompakt dahinter in derselben Reihe – als Link mit Name und Beschreibung, ohne Zahlen, mit derselben Kante wie die Kacheln (F27; README angeglichen im UI/UX-Audit vom 11.12.2026, SN-08). Die Strömipedia hat keine Kachel (Plan Phase 5d, F48, Entscheidung des Nutzers vom 06.12.2026 – sie stand sonst zweimal da): Sie zeigt sich über „Neu und geändert“ und ihre Abschnitte als Karten. Die Zahlen je Modul: **Ankerplätze** – Alben, neue Alben und neue Bilder anderer seit dem letzten Besuch; **Riegenkarten** – laufende Lehrgänge, die das Konto sieht, darin Leistungen ohne Abnahme und offene Mängel (bei genau einem Lehrgang führen die Zeilen hinein); **Materialablage** – mit Bestand dieselben Zahlen wie ihre Übersicht (überfällig, neu/Eingangsprüfung, bald fällig, gemeldete Mängel, zu entscheidende Änderungsanträge), ohne Bestand die eigene PSA (zugeordnet, davon nicht einsatzbereit); ohne Modulzugang mit PSA eine Kachel „Meine PSA“; **Leitstelle** (nur Plattform-Verwaltung) – offene Kontoanfragen. Alle Module stehen in einem Raster über die volle Breite, bündig mit „Zu erledigen“ (seit dem 04.12.2026; vorher standen die Kacheln schmaler und mittig darunter): 1 Spalte, ab 560 px Inhalt 2 (ein übriges Modul nimmt die ganze Reihe), ab 1100 px je Modul eine; die Zahlen stehen am Fuß der Kachel auf einer Höhe, hinter jeder Zahl das Wort im selben Abstand.
- **Zuletzt besucht** (die letzten 8 geöffneten Seiten, Alben, Lehrgänge und Artikel der Materialablage mit Modul und Zeit) und **Neu und geändert** (die letzten 8 Änderungen an Seiten, Alben und Lehrgängen – die Materialablage nicht, ihr Journal wäre nur Rauschen); ab 740 px Inhalt nebeneinander. Dieselbe Form haben „Zuletzt besucht“ und „Zuletzt geändert“ auf der Übersicht der Strömipedia (Plan Phase 5d, F51; Zeit über `S.wann`). Jeder Eintrag ist einzeilig: Ein langer Titel endet mit „…“, der volle steht im Tooltip (`title`), Modul und Zeit bleiben ganz sichtbar (F10). Gemerkt wird serverseitig je Konto (kein localStorage – Geräte werden geteilt), beim Zeigen neu nach Rechten gefiltert: Gelöschtes und nicht mehr Sichtbares fällt weg.
- Darunter die obersten **Abschnitte der Strömipedia als Karten** (Titel, Zahl der Seiten, drei Unterseiten) und „alle →“; eine nicht volle letzte Reihe steht linksbündig (Plan Phase 5d, F50 – ebenso auf der Übersicht der Strömipedia und im Lesemodus).
- „Letzter Besuch“: verglichen wird mit dem vorigen Besuch der Startseite; ein Besuch endet erst nach 30 Minuten ohne Aufruf der Startseite (Neuladen oder Zurückkommen über das Logo zeigt dieselben Zahlen). Merker ohne Schemaschritt in `mat_meta` (`start:besuch:<Konto>`, `start:ziele:<Konto>` mit höchstens 20 Zielen), Seiten der Strömipedia weiter in `wiki_views`; beides geht mit dem Konto. Schnittstelle: `GET /api/start` (alles, nach Rechten gefiltert – `zu_erledigen` mit `modul`, `modulname`, `dringend`, `kacheln` mit `beschreibung` und den übrigen Zeilen; ohne Bereich 403), `POST /api/start/besuch` (merkt den Besuch, nur aus eigenem Skript).

**Strömipedia (das Wiki; Docmost-Nachfolger)**
- WYSIWYG-Editor (Toast UI). Markdown-Zeichen wirken beim Tippen **nicht** – `# `, `- `, `> ` oder ` ``` ` am Zeilenanfang bleiben Text; Blöcke kommen aus dem Einfügemenü (`/`), Auszeichnungen aus der Auswahlleiste oder von Tastenkürzeln. Beim Tippen wirken nur `/` (Einfügemenü), `::` (Emoji), die Auszeichnungen ohne Markdown-Entsprechung (`++…++`, `==…==`, `^…^`, `~…~`, `{{farbe:…}}`, `{status:…}`) und die Typografie (`--` → –, `...` → …, deutsche Anführungszeichen); eingefügtes Markdown (Strg+V) kommt fertig gesetzt an (Hilfeseite `docs/Editor - Bedienung und Kuerzel.md`). Eine Quelltextansicht gibt es nicht – gespeichert wird trotzdem Markdown.
- Keine feste Toolbar: `/` öffnet ein Einfügemenü (Überschriften, Listen, Tabelle, Bild, Video, Datei, Audio, HTML-Baustein, Callout, Spalten, Box, Inhaltsverzeichnis, Emoji, Datum …); markierter Text bekommt eine schwebende Leiste mit „Umwandeln in …“ (Überschriften, Listen, Zitat, Code-Block, Callout – die markierten Absätze kommen samt Formatierung hinein, seit 12.11.2026 –, Code, Hervorheben, Hoch-/Tiefstellen), Fett/Kursiv/Durchgestrichen/Unterstrichen, Textfarbe, Link, Ausrichtung und Rückgängig/Wiederholen. Klick in Tabellen, auf Bilder, Links oder in einen Abschnitt öffnet ein Kontextmenü wie in Docmost: Zeilen/Spalten, Spaltenausrichtung, Zellen verbinden und wieder teilen (ein Zug über mehrere Zellen, dann *Zellen verbinden*; gespeichert als `@cols=`/`@rows=` vor dem Zelleninhalt, sortiert wird eine solche Tabelle nicht mehr), Bildbreite (Presets, Zahlenwert oder Ziehgriff), Ausrichtung, Alt-Text, Zuschneiden (Rahmen über dem Bild; das Ergebnis ist eine neue Datei, das Original bleibt liegen; seit Dezember 2026 auch ohne Ziehen: Der Rahmen hat beim Öffnen den Fokus, Pfeiltasten verschieben ihn um 1 %, mit Strg um 10 %, Umschalt + Pfeil ändert die Größe, Enter übernimmt, Esc bricht ab; die Ecken fassen mit der Maus 24, am Finger 44 px, ohne dass der Griff größer aussieht – Plan Phase 5a, B2), Spaltenanzahl, Callout-Art und Emoji, Duplizieren, Löschen. Die Menüs tragen nur Symbole (eigene SVG, keine Icon-Bibliothek); markierter Text blendet das Blockmenü aus und die Formatleiste ein, und umgekehrt. Der Editor zeigt Spalten nebeneinander, Callouts als farbige Kisten – auch die einzeilige Form in einer Tabellenzelle, deren Marken dort ausgeblendet sind –, einklappbare Boxen zugeklappt wie im Artikel (der Pfeil vor dem Titel klappt sie auf und zu) und Ausrichtung wirklich ausgerichtet – der Inhalt ist dabei gewöhnlicher Editorinhalt und wird direkt bearbeitet, ohne Dialog. Jede Spalte fließt für sich (gemessenes Layout statt geteilter Rasterzeilen), in Breite und Rinne deckungsgleich mit der Leseansicht. Auch der Zeilenfall stimmt überein: Die Leerzeile, mit der Markdown zwei Absätze trennt, ist im Editor technisch ein leerer Absatz – sie bleibt im Dokument stehen, wird aber zugeklappt. Jede darüber hinaus gesetzte Leerzeile bleibt dagegen sichtbar und wird als `&nbsp;`-Absatz gespeichert; früher schrieb der Editor dafür eine `<br>`-Zeile, und die verschluckte in der Leseansicht den folgenden Absatz. Auf schmalen Bildschirmen stehen Spalten in beiden Ansichten untereinander (ab 640 px). Blöcke lassen sich am Griff links verschieben; an einer Marke wandert der ganze Abschnitt mit. Tabellen, Spalten- und Ausrichtungsabschnitte lassen sich nicht mit Entfernen oder Rücktaste löschen – nur über ihr eigenes Menü; eine halb gelöschte Abschnittsmarke nähme beim Speichern den ganzen Abschnitt mit. Eine leere Zeile dagegen nehmen Rücktaste und Entfernen als Ganzes weg – ein Tastendruck, eine Zeile, auch zwischen zwei Boxen oder neben einer Tabelle (seit dem 11.11.2026; vorher wehrte der Schutz dort ab, und zwischen zwei Absätzen blieb die Zeile stehen oder wurde zu zweien); Dafür muss der Cursor nicht in der Zeile stehen: Rücktaste am Anfang der Zeile darunter (auch eines Box-Titels) und Entfernen am Ende der Zeile darüber (auch des Titels einer zugeklappten Box) nehmen sie ebenso weg, eine Zeile aus unsichtbaren Zeichen und eine Überschrift ohne Text („#### “) gelten als leer; stehen bleiben nur die erste und die letzte Zeile des Artikels und eine Leerzeile als ganzer Inhalt eines Abschnitts. Der Titel einer einklappbaren Box trägt seine Formatierung (fett, kursiv, Code, Link) auch in der Leseansicht (seit 11.11.2026; vorher standen die Sternchen da); eine Überschrift als Titel verliert ihre Rauten („#### “), in der Leseansicht wie beim Speichern (seit 12.11.2026). Ein Callout hat oben so viel Rand wie unten, auch wenn er mit einer Ausrichtung beginnt oder endet, und steht im Editor auf denselben Pixeln wie im Artikel (seit 12.11.2026); zwei Callouts direkt untereinander stehen so weit auseinander wie zwei Absätze (seit 12.11.2026); ein Callout in einer Klappbox steht auch im Editor mit Farbfläche und Einzug im Rahmen der Box, wie im Artikel (seit 12.11.2026). Ein `:::` ohne Schlusszeile – etwa ein Hinweis, dessen `:::` am Ende der letzten Textzeile steht – ist im Editor wie in der Leseansicht ein gewöhnlicher Absatz; vorher galt er im Editor als Abschnitt bis zum Artikelende, und ein neuer Spaltenabschnitt landete dort statt am Cursor. Oben rechts schaltet ein Umschalter zwischen Lesen und Bearbeiten, beide in derselben Breite. Bilder per Drag & Drop, Einfügen aus der Zwischenablage sowie Kopieren und Ausschneiden.
- Ein **HTML-Baustein** (`/`-Menü „HTML einbetten“, nur mit Verwaltungsrecht im Wiki) bettet eine selbst hochgeladene, eigenständige HTML-Datei (eigenes Skript, eigenes Stylesheet – etwa eine interaktive Grafik) in den Artikel ein, in Lese- und Bearbeitungsansicht gleich; eingebunden wird sie wie ein Bild (`![Titel](baustein.html)`). Zum Rahmen wird nur eine eigene Datei unter `/media/wiki/`; eine fremde Adresse mit `.html`-Endung bleibt ein Bildverweis. Im Editor hat der Baustein wie ein Bild ein eigenes Menü (Griff oben links im Rahmen oder Klick in den Rahmen): Breite, Höhe, Ausrichtung, Titel, Ersetzen, Duplizieren, Löschen; Griffe rechts, unten und in der Ecke ziehen die Größe. Gespeichert werden die Maße in der Adresse, wie die Bildbreite: `![Titel](baustein.html#w=60%&h=420)`. Ausgeliefert wird sie in einem gesandboxten `<iframe>` (`sandbox="allow-scripts"`, bewusst *ohne* `allow-same-origin`): Das Skript darin läuft, hat aber keinen Zugriff auf Cookies, Sitzung, Speicher oder DOM von strömis.de und kann nicht aus dem Rahmen heraus navigieren – auch auf einer für alle Angemeldeten freigegebenen Seite bleibt das so, denn dort erreicht der Baustein jedes angemeldete Konto, auch ohne Wiki-Stufe. Wer im Wiki kein Verwaltungsrecht hat, bekommt die Datei beim Hochladen abgelehnt.
- Callouts (`info`, `tip`, `warning`, `success`, `danger`, `note`) mit frei wählbarem Emoji und wahlweise einer eigenen Pastellfarbe (`farbe:mint` in der Kopfzeile; acht Töne zur Auswahl) (Auswahl aller darstellbaren Unicode-Emojis oder Eingabe über den System-Emoji-Picker). Abschnitte mit 2 bis 5 Spalten, einklappbare Boxen (Accordions; Titel und Inhalt direkt im Text bearbeitbar – im Editor zugeklappt wie im Artikel, der Pfeil vor dem Titel klappt auf) – beide ineinander verschachtelbar. Ausrichtungsblöcke (`:::align center`). **Synchronisierte Abschnitte sind ausgebaut** (Auftrag des Nutzers vom 13.11.2026): Beim ersten Start danach (`db.DERIVED_VERSION` 6) löst die App ihre Marken im Bestand auf – auch im Papierkorb, still ohne Fassung im Verlauf, die Versionsnummer zählt hoch: `:::baustein <kennung>` verliert nur das Markenpaar, der Text bleibt, wo er steht; `:::einbau <seite>#<kennung>` wird der Link „→ Abschnitt „kennung“ auf der Seite [Titel](/stroemipedia/…)“ (Entscheidung des Nutzers: Link statt Kopie; fehlt die Seite, ohne Link). Dasselbe beim ZIP-Import älterer Exporte (`api_wiki.sync_abschnitte_aufloesen`). Ältere Fassungen im Verlauf bleiben, wie sie waren. Gespeichert wird Markdown mit `:::`-Blöcken; bestehende Seiten funktionieren unverändert. Tabellen, Callouts, einklappbare Boxen, Spalten und Ausrichtungsblöcke lassen sich im Editor nicht mit Entfernen oder Rücktaste löschen – nur über ihr Inline-Menü; ein versehentlicher Tastendruck würde sonst eine Marke entfernen und beim Speichern den ganzen Abschnitt auflösen.
- Die Übersicht (`/stroemipedia`) zeigt die obersten Abschnitte als Karten im Raster (seit dem 02.11.2026): Titel, Zahl der Seiten (der Abschnitt und alles darunter), die ersten sechs Unterseiten und „… n weitere“ zum Abschnitt; alles Weitere steht im Seitenbaum. Die Übersicht nutzt die Breite (die Lesebreite gilt nur für Artikel). Die Karten haben eine feste Spaltenbreite – volle Reihen füllen die Breite, eine nicht volle Reihe steht mittig wie auf der Startseite (eine Regel `.wiki-karten` für Übersicht, Lesemodus und Startseite; Spalten nach der Breite der Liste: 2 ab 492 px, 3 ab 744, 4 ab 996, 5 ab 1248). Darunter „zuletzt besucht“ und „zuletzt geändert“. Im Lesemodus stehen die freigegebenen Einstiegsseiten ebenso als Karten (`/api/public/index` liefert dazu `seiten`, `kinder`, `unterseiten`).
- Die erste Überschrift im Text ist zugleich der Seitentitel – wie in Docmost. Wer sie ändert, benennt die Seite um; ein eigenes Titelfeld gibt es nicht mehr. **Eine `h1` je Seite** (Audit vom 07.12.2026, A13; seit Plan Phase 6): „Überschrift 1“ steht im Menü „Umwandeln in …“ und im „/“-Menü nur noch in der Titelzeile (dem ersten Block), darunter beginnt die Gliederung bei „Überschrift 2“. Leseansicht, Lesemodus und das Verzeichnis einer Seite ohne eigenen Text nehmen die erste „Überschrift 1“, die dem Seitentitel gleicht, heraus – auch wenn ein Block über ihr steht (ein Bild über dem Titel) – und geben jede weitere als `h2` aus, das Inhaltsverzeichnis entsprechend (`MD.titelzeileHeraus`); der gespeicherte Text und die Anker bleiben. Einsortiert wird eine Seite durch Ziehen im Seitenbaum links (auf eine Seite ziehen macht sie zur Unterseite) oder – ohne Ziehen, mit Tastatur und am Finger (seit Dezember 2026, Plan Phase 5a, B2) – über „Verschieben“ im „⋯“ der Baumzeile und der Seite: Der Dialog fragt „Einsortieren unter“ (dieselbe Auswahl wie beim ZIP-Import) und „Position“ (An den Anfang, Nach „…“, Ans Ende; vorgewählt die heutige Lage). Er steht dort, wo die Zeile ziehbar ist (Ersteller ab Redakteur, Wiki-Verwaltung), rechnet wie das Ziehen und schickt dieselbe Anfrage (`PUT /api/wiki/reorder`); ausgegraut ist, was nicht geht – die Seite selbst und ihre Unterseiten, Abschnitte, in denen das Konto nichts anlegen darf, und Stellen, an denen Seiten anderer mitwandern müssten. In der Übung antwortet er „In der Übung nicht verfügbar.“
- **Seitenbaum** links (seit dem 28.10.2026 übersichtlicher): vor jedem Titel eine feste Spalte mit einem gezeichneten Winkel als Klappzeichen (nach rechts = zugeklappt, nach unten = offen; Name „<Seite> aufklappen/zuklappen“, `aria-expanded`), Seiten ohne Unterseiten halten die Spalte frei, damit alle Titel einer Ebene bündig stehen. Jede Ebene rückt gleich weit ein, eine dünne Linie unter dem Klappzeichen der Elternseite fasst ihre Unterseiten zusammen; die oberste Ebene steht fett und ohne Einzug. Aktive Seite mit rotem Balken, fett. Am Rechner enden lange Titel mit „…“ (voller Titel im Tooltip), „+“ und „⋯“ erscheinen beim Überfahren oder wenn die Zeile den Tastaturfokus hat. Mit der Maus haben Klappzeichen, „+“ und „⋯“ seit Dezember 2026 je eine Fläche von mindestens 24 × 24 px (WCAG 2.2, 2.5.8; Audit A4) – sie reicht unsichtbar ein paar Pixel über Spalte und Rand, Titel und Linien stehen wie vorher; ebenso im Ordner- und Kategorienbaum der Materialablage. Am Finger (grober Zeiger, Telefon wie Tablet) ist der Baum seit dem 02.11.2026 kompakter: Zeilen 36 px (bewusste Ausnahme von den sonst 44 px am Finger), lange Titel brechen unter ihrer ersten Zeile um (Zeilenhöhe 1,25, 6 px Polster), statt Abstand trennt eine feine Linie jede Zeile, vor jedem weiteren Abschnitt der obersten Ebene eine kräftigere; das Klappzeichen hat 44 × 36 px Tippfläche über einer nur 24 px breiten Spalte, „⋯“ (44 × 36 px) steht nur in der Zeile der geöffneten Seite – für eine andere Seite tippt man sie erst an, mit der Tastatur erscheint es am fokussierten Eintrag; der Ordnerbaum der Materialablage bleibt bei 44 px; die Schublade (unter 1024 px) ist bis 360 px breit, daneben bleibt ein Streifen der Seite, der sie schließt. Ab 1024 px, wo der Baum am Finger fest in der Leiste steht (Tablet quer), sind Zeilen, Klappzeichen und „⋯“ 44 px hoch (seit der zweiten Folgerunde zu Phase 6, 08.12.2026 – die Geräte-Prüfung zählte dort 11 Zeilen unter 44 px); in der Schublade bleibt er kompakt. Im „⋯“ einer Seite: Unterseite anlegen, Merkliste, Symbol ändern, Duplizieren, Als Markdown herunterladen, In den Papierkorb. Die Kopie heißt „X (Kopie)“; ist die erste Zeile die Titelzeile „# X“, heißt auch sie „# X (Kopie)“ (seit Dezember 2026, Feinschliff des Maßnahmenplans – vorher standen zwei Überschriften auf der Kopie, und der Editor nannte sie beim ersten Speichern wieder „X“; bestehende Kopien bleiben).
- **Vorlagen** (Entscheidung des Nutzers vom 01.11.2026): Eine Seite mit „Als Vorlage anbieten“ (im „⋯“ der Seite) bieten „Seite anlegen“, „Unterseite anlegen“, das „+“ im Seitenbaum und „Erste Seite anlegen“ an (die beiden letzten seit dem 02.11.2026) – der Dialog „Neue Seite“ fragt „Beginnen mit“: Leer oder eine der Vorlagen, die das Konto lesen darf (`GET /api/wiki/templates`). Der Inhalt der Vorlage wird ohne ihre Titelzeile in den Editor der neuen Seite **kopiert**; angelegt wird mit „Anlegen“ wie jede neue Seite, danach hängt nichts mehr an der Vorlage (ändern oder löschen wirkt nicht zurück). Bilder und Anhänge wie beim Duplizieren: die neue Seite verweist auf dieselben Dateien. Gibt es keine lesbare Vorlage, öffnet „Neue Seite“ den Editor gleich leer wie bisher. Vorlagen stehen nicht in den Anleitungsverweisen.
- Die Kopfzeile bleibt beim Scrollen stehen und ist wie in Docmost aufgeteilt: links der Pfad zur Seite mit den Symbolen der Ebenen, rechts der Umschalter Lesen/Bearbeiten, „Kommentieren“, „Teilen“, „Inhalt“ (blendet das Inhaltsverzeichnis aus und ein; seit Plan Phase 5c, F11, ein Wort wie am Telefon statt „☰“, das nur noch die Schublade mit dem Seitenbaum öffnet) und „Mehr“ für alles Weitere (Verlauf, Merkliste, Beobachten, Export, Drucken, Symbol ändern, Vorlage, Verschieben, Duplizieren, Papierkorb – seit Plan Phase 6, F7, in Gruppen mit Strich: verfolgen · ausgeben · Seite, „In den Papierkorb“ abgesetzt am Ende, ebenso im „⋯“ der Baumzeile). **Wörter statt Zeichen** (Plan Phase 5d, F18): Wo die Kopfzeile mindestens 560 px breit ist (am Rechner auch neben Seitenbaum und Spur), stehen „Kommentieren“, „Teilen“ und „Mehr“ als Wort; schmaler (Telefon, Tablet hochkant) bleiben Sprechblase, Teilen-Zeichen und „⋯“. Steht die Marke „… bearbeitet“ in der Zeile, bleibt es ebenfalls bei den Zeichen. Der **Umschalter** zeigt die gewählte Ansicht mit dunklem Rand und fetter Schrift auf Weiß (F20 – vorher rot gefüllt); rot bleibt nur „Seite anlegen“, auch beim Bearbeiten – grau wird es nur neben einem anderen roten Knopf („Anlegen“ einer neuen Seite, „Entwurf übernehmen“, „Erste Seite anlegen“). Vor dem Titel steht das gewählte **Seitensymbol** (mit Bearbeitungsrecht ein Knopf, der den Dialog „Symbol der Seite“ öffnet); ohne Symbol steht dort nichts – gewählt wird es über „Symbol ändern“ im Menü „Mehr“ oder im „⋯“ der Baumzeile (F19 – vorher ein großes „＋“, das sich wie „Seite hinzufügen“ las). Die Zeile bleibt eine Zeile (Gerätetest 01.11.2026): Der Pfad nimmt nur, was die Knöpfe übrig lassen, und kürzt sich auf „erste Ebene / … / Seite“, sobald ein Glied sonst abgeschnitten würde – seit Dezember 2026 (Plan Phase 4, F22) bleibt dabei die erste Ebene ganz: Zuerst enden die Ebenen dazwischen mit „…“, erst unter 6 em weichen sie „…“, danach wird der Titel der Seite gekürzt; wäre er schmaler als 6 em, bleibt nur die erste Ebene stehen (Plan Phase 5d – mit den Wörtern bleiben dem Pfad bei 1280 px rund 100 px); am Finger weichen „Teilen“ und „Inhaltsverzeichnis“ in „Mehr“ bzw. „⋯“ aus, wenn die Leiste schmaler als 720 px ist. Bei höchstens 560 px Höhe (Telefon quer, offenes Fold, Tablet mit Bildschirmtastatur) klebt sie nicht, sondern rollt mit dem Text weg. Unter der Überschrift steht, wer die Seite angelegt hat – ein Klick darauf zeigt Ersteller und Mitwirkende –, daneben ein Knopf, der rechts die Angaben zur Seite aufklappt: Herkunft, Zeitpunkte, Wörter, Zeichen, Lesezeit und die Verweise in beide Richtungen.
- Artikel mittig mit fester Lesebreite; rechts ein automatisches Inhaltsverzeichnis, die Angaben zur Seite und die Kommentare. **Auf dem Telefon** (unter 1180 px) rücken Kommentare und Angaben unter den Artikel, das Inhaltsverzeichnis öffnet dann der Knopf „Inhalt“ als Schublade von rechts – unter 1024 px in der Suchzeile (seit Dezember 2026, siehe unten), zwischen 1024 und 1180 px in der Artikel-Leiste (seit dem Audit vom 07.12.2026, A16; vorher dort nur im Menü „Mehr“, wo es im Editor bleibt und als Dialog öffnet); unter 1024 px (Telefon, Tablet hochkant, Foldable) steht oben im Inhalt eine **Suchzeile** wie in der Materialablage (seit dem 02.11.2026): links „☰“ – der Seitenbaum als Schublade –, daneben das Feld „Artikel suchen“ über die restliche Breite; sie klebt beim Rollen unter der Kopfleiste, die Kopfzeile einer Seite direkt darunter. **Am Telefon (bis 640 px) steht über einem Artikel nur noch diese eine Leiste** (Plan Phase 6, F24 – vorher zwei Leisten mit sieben Bedienelementen, der Titel begann bei 206 px, jetzt bei 124 px): Die Kopfzeile der Seite, die dort ohnehin keinen Pfad mehr trägt, entfällt in der Leseansicht; ihre Funktionen stehen im Menü „⋯“ rechts in der Suchzeile – „Bearbeiten“, „Kommentieren“, dann die Einträge von „Mehr“ in ihren Gruppen (jede Funktion höchstens zwei Tipps). Ab 641 px (Tablet hochkant, Telefon quer), im Editor und im Lesemodus bleibt alles, wie es war; Übersicht, Trefferseite und „Seite nicht gefunden“ behalten ihre Überschrift. Gesucht wird wie über dem Baum (ab zwei Zeichen), die Vorschläge stehen als Liste unter der Zeile über dem Text; Tippen öffnet die Seite, Enter und „Alle Treffer anzeigen“ die Trefferseite (siehe „Suche“), Esc, Tippen daneben und Zurück schließen die Liste. In der Schublade steht dann kein zweites Suchfeld; im Editor gibt es die Zeile nicht – dort bleiben „☰“ in seiner Kopfzeile und die Suche in der Schublade. Dieselbe Zeile hat der Lesemodus (seit dem 02.11.2026; gesucht nur in den freigegebenen Seiten). Bis 560 px Höhe und bei offener Tastatur klebt nur die Suchzeile (am oberen Rand). Der Pfad weicht dem Titel. Fingerziele wachsen auf Touch-Geräten, Eingabefelder haben 16 px (kein iOS-Zoom), Dialoge und Leuchtkasten füllen den Bildschirm, die Listen der Leitstelle und der Riegenkarten werden nach der Breite des Inhalts zur Kartenliste. Bei **1024 px** (Tablet quer) ist der Seitenbaum höchstens 260 px breit, das Seitenpolster 24 px, die Albumleiste 340 px. **Faltgeräte** aufgeklappt (Galaxy Fold, Pixel Fold): meldet der Browser zwei Bildschirmhälften (Viewport Segments), liegt die Falz genau auf der Trennlinie – links Seitenbaum, rechts Text; auf der Karte rechts die Albumleiste; zusammengeklappt füllt die Schublade die linke Hälfte. Leitstelle, Riegenkarten und Profil stehen dann ganz in der rechten Hälfte, nichts liegt auf der Falz. Alles davon liegt in Media-Queries – am Rechner ändert sich nichts. Mit der Maus (WCAG 2.2, 2.5.8; Audit A4, Dezember 2026) ist jeder kleine Knopf dieser Art mindestens 24 × 24 px groß: Klappzeichen in Seiten-, Ordner- und Kategorienbaum und in „Fälligkeiten je Ordner“, „+“ und „⋯“ im Seitenbaum, die Sortierknöpfe der Wiki-Tabellen (vorher 13 × 17 px; das Zeichen bleibt rechts im Kopf) und der Listen der Materialablage (vorher 20 px hoch), das Info-„i“ (vorher 22 px), „Angaben zur Seite“ und das Datum unter den Haken der Riegenkarten – die Fläche wächst durch Polster mit negativen Rändern bzw. eine unsichtbare Trefffläche, Zeichen, Zeilen und Spalten stehen wie vorher. **Tabellen** sagen Vorlesehilfen, wofür ihre Kopfzellen stehen (Audit A6): Spaltenköpfe tragen `scope="col"`, Zeilenköpfe `scope="row"` (Gruppenköpfe `rowgroup`) – in allen Listen der Module, in den PDF-Vorlagen und in den Tabellen der Strömipedia, auch in eingefügtem HTML (beim Reinigen gesetzt, `markdown.js`). Der Editor benutzt dieselbe Spalte: Kopfzeile, Titel, Autorzeile und jeder Block sitzen in beiden Ansichten auf demselben Pixel. Gemessen über ein Dokument mit Spalten, Ausrichtung, Liste, Tabelle und Bild mit Unterschrift bleibt der Unterschied unter zwei Pixeln und summiert sich nicht: Die Abschnittsmarken kosten keine Höhe, Tabellen und Bildunterschriften übernehmen die Maße der Leseansicht.
- **Suchzeile am Telefon, „Inhalt“, Tabellen** (Plan Phase 4 nach Critique und Audit, Dezember 2026; F13, F14, A12, F21): Rechts in der Suchzeile steht **„Inhalt“** (nur, wenn die Seite Überschriften hat): Es öffnet das Inhaltsverzeichnis als Schublade von rechts – wie „☰“ den Seitenbaum von links, darunter abgedunkelt, jeder Abschnitt eine 44-px-Zeile, der gerade gelesene markiert. Ein Tipp auf einen Abschnitt schließt sie und springt dorthin (die Überschrift nimmt den Fokus, die Adresse den Anker); Tippen daneben, Esc (Fokus zurück auf „Inhalt“) und Zurück schließen sie. Das „⋯“-Menü führt das Verzeichnis dann nicht mehr (weiter im Editor); auch im Lesemodus, der vorher am Telefon kein Verzeichnis hatte. Die **Suchzeile rollt weg**: Kopfleiste, Suchzeile und Kopfzeile klebten am Telefon zusammen 172 px hoch; beim Runterrollen gleitet die Zeile unter die Kopfleiste und die Kopfzeile rückt nach (114 px), beim kleinsten Hochrollen ist sie wieder da (am Telefon bis 640 px steht seit Plan Phase 6, F24, über einem Artikel keine Kopfzeile mehr – dort bleibt beim Runterrollen nur die Kopfleiste, „Bearbeiten“ und „Kommentieren“ sind nach dem kleinsten Hochrollen über „⋯“ wieder da). Sie bleibt, solange ihr Feld den Fokus hat, Vorschläge offen sind oder der Tastaturfokus in ihr steht; am Seitenanfang steht sie immer, das Gummiband von iOS zählt nicht als Hochrollen, der Text springt nicht, „Bewegung reduzieren“ schaltet das Gleiten ab; Sprungziele (Inhalt, Anker, Treffer) landen nie unter den Leisten. **Tabellen**, die seitwärts rollen, zeigen an der Kante einen Schatten, solange in diese Richtung noch Spalten kommen (Audit A12); Zellen mit einem langen Wort (ab 16 Zeichen ohne Leerzeichen oder Bindestrich) brechen es um – mit Trennstrich, wo der Browser die Silben kennt, nie schmaler als 5 em –, aber nur, wenn die Tabelle dadurch in die Spalte passt; rollt sie ohnehin, bleiben die Wörter ganz. **Blocksatz** (`:::align justify`) trennt Silben (`hyphens: auto`, Sprache `de`; F21). Alles auch im Lesemodus; am Rechner ändert sich nur der Randhinweis.
- **Lange Artikel, Sortierknöpfe, Kontrast** (Plan Phase 5b, Dezember 2026; Audit B4, B5, B6, B9): Lange Artikel stehen schneller bedienbar da – die Tabellen werden erst alle umgebaut und dann gemeinsam nach dem Layout gemessen (Randhinweis und Wortumbruch wie oben), das Inhaltsverzeichnis folgt dem Rollen über einen IntersectionObserver statt jede Überschrift zu messen (markiert wird wie bisher der Abschnitt, dessen Überschrift oben erreicht ist); „Rechtesystem“ am Telefon, vierfach gedrosselt: längste Aufgabe rund 0,2 statt 0,5 s. Die **Sortierknöpfe** in den Spaltenköpfen einer Tabelle heißen für Vorlesehilfen „Nach „Stufe“ sortieren“ (das Zeichen ⇅ bzw. ↑/↓ ist nur zu sehen, die Kopfzelle heißt weiter „Stufe“), die Richtung steht als `aria-sort` an der Kopfzelle, und nach dem Sortieren sagt eine Statuszeile „Nach „Stufe“ aufsteigend sortiert“. Seitensymbol „＋“ (seit Plan Phase 5d entfallen, F19), „#“ hinter Überschriften am Finger und das Sortierzeichen stehen in Grau statt halb durchsichtig (≥ 4,5 : 1; ein gewähltes Seitensymbol in seinen Farben), der eigene Name und „strömis.de“ in der Kopfleiste in vollem Weiß. Der **Seitenbaum** rollt bei langen Titeln mit Entwurf oder Freigabe nicht mehr seitwärts. Alles auch im Lesemodus.
- **Inhaltsverzeichnis in jeder Breite, Randhinweis, lange Links, Links auf Flächen** (Audit vom 07.12.2026; A16, A12, A22, A9): Das **Inhaltsverzeichnis** ist in jeder Ansicht und Breite einen Klick entfernt – entweder steht die Spalte rechts da (ab 1181 px) oder ein Knopf „Inhalt“: unter 1024 px in der Suchzeile, zwischen 1024 und 1180 px in der Artikel-Leiste (mit Stufe an der Stelle des Knopfs, der sonst die Spalte aus- und einblendet; im Lesemodus rechts in der Pfadzeile). Am Finger weicht „Inhalt“ ab 1181 px in einer schmalen Leiste weiter in „Mehr“ aus – außer die Gliederung ist ausgeblendet: Dann bleibt der Knopf stehen und holt sie mit einem Tipp zurück. Der **Randhinweis** rollender Tabellen ist 24 statt 14 px breit und an der Kante dunkler (`--abdunkeln`), und er steht auch, wenn die Seite in einem Reiter im Hintergrund geladen wurde (der ResizeObserver meldet dort nicht; nach 250 ms wird einmal von Hand gemessen). **Lange Links** – Adressen und Dateinamen ohne Trennstelle – brechen an jeder Stelle um: im Artikel, im Titel einer Klappbox und in den Listen „Unterseiten“, „Was hierher verweist“ und „Anhänge dieser Seite“; bei 320 px ragt keine Seite mehr über. In Tabellen entscheidet weiter die Zelle (langes Wort, siehe oben). **Links auf Flächen** stehen im dunklen Rot (`--rot-auf-flaeche`, mindestens 4,5 : 1): in Hervorhebungen (`==…==`, auch die Marke einer kommentierten Stelle), in gelb hinterlegtem Text, in Kopfzellen, Code und im Titel einer Klappbox – und im Editor auch auf Callouts und im Zitat, wo die Regel bisher nicht griff. Alles auch im Lesemodus.
- **Bildbeschreibung und Liste „Bilder ohne Beschreibung“** (Audit vom 07.12.2026, A17 – 205 von 747 Artikelbildern hatten keinen brauchbaren Alternativtext; Entscheidung des Nutzers „Editor fragt + Liste der Altfälle“): **Nach dem Einfügen eines Bildes** – „Bild“ im Einfügemenü, Einfügen aus der Zwischenablage, Hineinziehen – öffnet der Editor den Dialog **„Bildbeschreibung“**: Vorschau, ein Feld für einen Satz und das Häkchen „Schmuckbild – ohne Beschreibung“; mehrere Bilder auf einmal stehen in **einem** Dialog untereinander („Bild 1 von 3“). „Später“ lässt das Bild unbeschrieben. Der Dateiname wird nicht mehr als Beschreibung eingetragen (auch nicht über Toast UI, das für einen leeren Alternativtext bisher den Dateinamen einsetzte). Am Bild öffnet „ALT“ denselben Dialog. Ein **Schmuckbild** steht im Text als `![Schmuckbild](…)`: Die Leseansicht gibt es mit leerem `alt` aus (Vorleseprogramme übergehen es), in der Liste fehlt es – so unterscheidet es sich von einem Bild, das noch niemand beschrieben hat (`![](…)`). Die Marke steht im Alternativtext, weil sie dort Editor, „Als Markdown kopieren“, Markdown- und ZIP-Export und Import übersteht; die Suche findet solche Seiten weiter, ihr Ausschnitt nennt die Marke nicht. Die **Liste** (`/stroemipedia?bilder=ohne-beschreibung`, `GET /api/wiki/bilder-ohne-beschreibung`) zeigt je Seite, die das Konto bearbeiten darf, die Bilder, deren Alternativtext leer ist und die keine Bildunterschrift haben (Titel in Anführungszeichen, `<figcaption>` oder ein kursiver Absatz direkt unter dem Bild), oder deren Alternativtext nur ein Dateiname ist (mit Bildendung, wie die Datei beim Hochladen hieß oder abgelegt ist, oder wie Kameras und Bildschirmfotos benennen: „IMG_2034“) – mit Vorschau, Art und Sprung an die Stelle im Artikel (jedes Bild der Leseansicht trägt die Kennung `bild:n`). **Eingetragen wird gleich in der Liste** (seit Plan Phase 6, Entscheidung des Nutzers vom 07.12.2026 – vorher je Bild fünf Schritte über den Editor): An jeder Kachel stehen das Feld „Beschreibung“, das Häkchen „Schmuckbild – ohne Beschreibung“ und „Speichern“ (die Eingabetaste im Feld speichert ebenfalls); danach verschwindet die Kachel, die Zahlen ziehen nach, der Fokus steht im nächsten Feld. `PUT /api/wiki/pages/<id>/bildbeschreibung` (`{nr, base_version, text}` oder `{nr, base_version, schmuck: true}`, dazu das Kennzeichen `sitzung` der Liste) ändert wie der Editor nur den Text zwischen den eckigen Klammern des n-ten Bildes (bei rohem `<img>` das Attribut `alt`): Rechte wie Bearbeiten; geschrieben wird nur, wenn die Seite noch die Fassung hat, mit der die Liste geladen wurde (sonst 409 – die Liste lädt neu), und nicht, solange jemand die Seite bearbeitet (423, Meldung mit Namen am Feld – dessen Editor liefe sonst in einen Konflikt); ein Dateiname wird als Beschreibung abgelehnt. Jede Änderung steht im Verlauf, mehrere Bilder einer Seite aus einem Aufruf der Liste teilen sich eine Fassung; benachrichtigt wird dabei niemand. Videos, Ton, HTML-Bausteine und Dateianhänge sind keine Bilder. Auf der Übersicht steht ein Hinweis mit der Zahl, solange es welche gibt; gerechnet wird bei jedem Abruf aus dem Text der Seiten (keine abgeleitete Tabelle, kein Schema). Im Lesemodus gibt es die Liste nicht.
- **Bilder in der Großansicht** (Plan Phase 5d, F17): Ein Klick bzw. Tipp auf ein Bild im Artikel öffnet es über dem stark abgedunkelten Text (`--abdunkeln-stark`, seit Phase 5d 96 % statt 90 % – der Text dahinter ist nicht mehr zu lesen). Ein knapper Hinweis unten sagt, wie man vergrößert („Zum Vergrößern doppelt tippen oder mit zwei Fingern ziehen“ bzw. „Zum Vergrößern doppelklicken oder + drücken“): Doppeltipp/Doppelklick vergrößert an der Stelle auf die volle Auflösung des Bildes (mindestens 2,5-fach, höchstens 6-fach) und wieder zurück, zwei Finger zoomen frei um ihre Mitte, vergrößert verschiebt ein Finger bzw. die Maus das Bild (nie über seinen Rand hinaus); mit der Tastatur zoomen + und − um die Mitte, 0 setzt zurück, die Pfeiltasten verschieben. Der Browser zoomt dabei die Seite nicht mit. Ein Tipp neben das Bild, „✕“, Esc und Zurück schließen – nicht, wer eben verschoben oder gezoomt hat. Gilt auch im Lesemodus (`markdown.js openLightbox`).
- **Gleichnamige Seiten** (Plan Phase 4, F17, Entscheidung „Abschnitt nur bei Gleichheit“): Kommt ein Titel unter den Seiten, die das Konto sieht, mehrfach vor („Halten“, „Vorstieg“), steht hinter ihm der Abschnitt: „Halten (Seiltechnik)“ – die Elternseite, und heißt die bei einer anderen gleichnamigen Seite genauso, die nächste Ebene darüber, die sich unterscheidet. So in Suchvorschlägen, Trefferseite, Übersicht und Verzeichnis, Unterseiten, Merkliste, Verweisen, „Zuletzt besucht/geändert“, Vorlagen und Link-Dialog, im Reitertitel („Halten (Seiltechnik) – Strömipedia“) und auf der Startseite („Zuletzt besucht“, „Neu und geändert“); Seitenbaum und Pfad zeigen die Ebenen selbst und bleiben ohne. Gezählt wird nur über lesbare Seiten (im Lesemodus nur über freigegebene) – ist der zweite „Vorstieg“ lesebeschränkt, steht für andere nur „Vorstieg“, und der Name eines Abschnitts, den das Konto nicht lesen darf, erscheint nie (`MD.titelZusaetze` in `markdown.js`, für die Startseite `api_wiki.titel_zusaetze`).
- **Suche** (Feld „Strömipedia durchsuchen“ über dem Seitenbaum, unter 1024 px „Artikel suchen“ in der Suchzeile; Trefferseite seit dem 04.12.2026, Befund F1 der Critique, Entscheidung „Trefferseite im Inhalt“): Jedes Wort muss im Titel oder Text vorkommen, Wortteile genügen, Groß/klein zählt nicht; Treffer im Titel stehen vorn. Beim Tippen (ab zwei Zeichen) erscheinen bis zu 30 Vorschläge unter dem Feld, am Ende „Alle Treffer anzeigen“; ↓/↑ wandern durch die Liste, ein Treffer öffnet die Seite. **Enter** oder „Alle Treffer anzeigen“ öffnet die **Trefferseite im Inhalt** unter `/stroemipedia?suche=<Begriff>`: Überschrift „Suche: „Begriff““ (sie nimmt den Fokus), darunter die Zahl der Treffer (Live-Region; „Mindestens …“, wenn die Suche an ihre Grenze von 200 Kandidaten stößt), je Treffer der Titel als Link, der Pfad darüber liegender Seiten, ein kurzer Textausschnitt (steht das Wort nur im Titel, der Anfang des Texts) mit markierten Suchwörtern – seit dem 05.12.2026 (Befund F5 der Critique) als **Klartext** wie im Artikel, ohne Markdown: Titelzeile, Rauten, Auszeichnungen, Tabellenstriche (Zellen trennt „ · “), Listen- und Zitatmarken und alle `:::`-Marken fallen weg, Links werden zu ihrem Text, Bilder fallen ganz weg (ihre Unterschrift bleibt; steht das Wort nur im Alt-Text eines Bildes, zeigt der Ausschnitt den Alt-Text; nur in einer Bild- oder Linkadresse: der Anfang des Texts), Code bleibt Wort für Wort; der Ausschnitt beginnt und endet an Wortgrenzen (`api_wiki.klartext`, gleich in Vorschlägen, Trefferseite und Lesemodus; gefunden wird weiter im gespeicherten Markdown) und die Marken „Entwurf“ und „Lesebeschränkt“ (die Seite oder ein Abschnitt darüber); gezeigt werden bis zu 100, darüber sagt ein Satz, dass weitere Wörter die Suche eingrenzen. Ohne Treffer ein Leerzustand mit Tipps (Schreibweise, weniger Wörter, Wortteile) und „Zur Übersicht“. Die Adresse bleibt stehen: Zurück führt zur vorigen Seite, Neuladen und geteilte Links zeigen die Trefferseite wieder – dorthin führt auch das Suchfeld der Startseite; ein leeres `?suche=` zeigt die Übersicht. Ein offener Editor wird verlassen wie beim Seitenwechsel (eine neue, noch nicht angelegte Seite mit Eingaben fragt nach). Gefunden wird nur, was das Konto lesen darf (`GET /api/wiki/search?q=…` – Vorschläge, mit `alle=1` die Trefferseite; Antwort `results`, `terms`, `gesamt`, `mehr`). Der Lesemodus hat dieselbe Trefferseite über `GET /api/public/search` (nur freigegebene Seiten, Vorschläge bis 20, mit Kennung `id` wie im Baum des Lesemodus).
- Kommentare zu beliebigen Textstellen (Text markieren → „Kommentieren“) oder zur ganzen Seite, mit Antworten und „Erledigt“. Löschen dürfen Kommentator, Seitenersteller und die Wiki-Verwaltung. Bis 1180 px (Kommentare unter dem Artikel) öffnet ein Tipp auf eine markierte Stelle den Kommentar samt Antworten als Dialog über dem Text, statt ans Seitenende zu springen; „Erledigt“, „Wieder öffnen“ und „Löschen“ bestätigen sich mit einer Meldung; die nach „Erledigt“ trägt „Rückgängig“ (öffnet den Kommentar wieder; UI/UX-Audit L3-01, Dezember 2026). Am Finger stehen umbrechende Aktionen so weit auseinander, dass sich ihre Tippflächen nicht überlappen. Kästchen von Aufgabenlisten sind 24 px groß und tragen den Text ihres Punkts als Namen.
- **Verzeichnis leerer Seiten** (Wunsch vom 13.11.2026): Eine Seite ohne eigenen Text – etwa „Anleitungen“, die nur Unterseiten sammelt – zeigt statt der kurzen Liste „Unterseiten“ ein Verzeichnis aller lesbaren Unterseiten über alle Ebenen, je Seite ihre Hauptabschnitte (oberste Überschriftenebene unter dem Titel) als Sprungziele. Die Überschriftenzeilen liefert `GET /api/wiki/pages/<id>/verzeichnis` (ohne Codeblöcke, nur Lesbares), die Anker bildet der Browser wie beim Lesen der Unterseite. Seiten mit Text behalten die Liste der direkten Unterseiten.
- Bearbeitungsfreigaben: Der Ersteller gibt einzelne Nutzer zum Bearbeiten frei (ohne Löschrecht); die Freigabe gilt auch für Unterseiten. Ohne Freigabe können andere Nutzer lesen und kommentieren.
- Den **Ersteller** einer Seite kann die Wiki-Verwaltung umschreiben (Klick auf „Von …“ unter dem Titel → „Ersteller ändern“). Gebraucht wird das, wenn jemand die Gliederung verlässt. Mit dem Namen wechseln auch seine Rechte: löschen und Bearbeiter freigeben. Zur Wahl stehen nur Konten mit Stufe in der Strömipedia; seit dem 02.11.2026 lehnt auch der Server ein Konto ohne Stufe ab (400). Ebenso „Bearbeiten erlauben“: Ein neu gewähltes Konto ohne Stufe lehnt der Server ab, statt es still zu speichern – wer schon freigegeben ist und die Stufe verloren hat, bleibt stehen, bis man ihn abwählt.
- **Freigabe für alle Angemeldeten** (früher „öffentliche Freigabe“; nur mit Verwaltungsrecht im Wiki, Menü „Teilen“ → „Für alle Angemeldeten freigeben“): einzelne Seiten oder ganze Abschnitte inkl. Unterseiten lesen dann auch angemeldete Konten **ohne** Stufe in der Strömipedia (Lesemodus) – samt der eingebundenen Bilder und Videos; mit Stufe „Mitglied“ liest man ohnehin alle nicht beschränkten Seiten. **Ohne Anmeldung gibt es seit dem 01.11.2026 keine Strömipedia-Inhalte mehr** (Nutzer: „Es gibt kein öffentlich stehendes Wiki ohne Anmeldungen mehr.“): `/api/public/pages|index|search` und Wiki-Anhänge antworten ohne Sitzung 401 (Anhänge leiten zur Anmeldung), `/oeffentlich/…` und die Subdomain `wiki.strömis.de/<slug>` leiten zur Anmeldung auf `BASE_URL` mit Rücksprung nach `/stroemipedia/<slug>` (angemeldet direkt dorthin); alte Bild- und Dateilinks der Subdomain (`wiki.strömis.de/media/wiki/<datei>`) ebenso mit Rücksprung auf die Datei. Wer schon angemeldet ist, springt von `/login?next=…` gleich zum Ziel (nur seiteneigene Ziele, Nachbesserung vom 02.11.2026). Nicht betroffen: die Bilder der Anmeldeseite (`/api/public/slideshow`), die QR-Adressen `/m/…` und „Echtheit prüfen“. `public.js` bleibt (der Lesemodus nutzt es); die Vorlage `public.html` und die Zweige dafür in `public.js`, `markdown.js` und `app.css` sind seit Plan Phase 6 (C17) entfernt. Anhänge über die Freigabe liegen nur noch im eigenen Zwischenspeicher (`private`, ein Tag). Nicht freigegebene Anhänge bleiben geschützt. In einem freigegebenen Abschnitt darf auch Unterseiten nur die Wiki-Verwaltung anlegen oder dorthin verschieben – sonst käme Freigeben durch die Hintertür. Marke am Seitentitel „für alle Angemeldeten“, im Baum ein gezeichneter Globus als blaue Scheibe – bei Seiten, die nur über einen Abschnitt darüber freigegeben sind, derselbe Globus als grauer Umriss, Tooltip und Vorlesehilfe nennen den Abschnitt (seit dem 27.11.2026, `freigabeAbschnitt` in `wiki.js`; seit Plan Phase 5c, F10, gezeichnet statt des Emoji 🌐 mit Graufilter und Deckkraft – Form und Farbe tragen den Unterschied, Kontrast ≥ 4,5 : 1). **Entwürfe** (seit dem 26.11.2026, Wunsch des Nutzers „Alle Artikel in der Strömipedia, die nicht veröffentlicht sind, sollen als Entwurf gekennzeichnet werden“): Jede Seite, die weder selbst noch über einen Abschnitt darüber für alle Angemeldeten freigegeben ist, trägt am Seitentitel die graue Marke „Entwurf“ (Tooltip „Noch nicht veröffentlicht – nicht für alle Angemeldeten freigegeben“). Im Seitenbaum steht ihr Titel grau, das Wort „Entwurf“ steht im Tooltip und für Vorlesehilfen. Auch lesebeschränkte Seiten (🔒) zählen als Entwurf, Vorlagen nicht. Die Regel steht in `wiki.js` (`istEntwurf`, wie `api_wiki.is_public`), ohne eigene Spalte. Nach dem Freigeben über „Teilen“ verschwindet die Marke sofort. Der Lesemodus zeigt nur freigegebene Seiten, also nie einen Entwurf.
- **Lesemodus für Konten ohne Wiki-Zugriff:** Ein angemeldetes Konto mit „kein Zugriff“ in der Strömipedia sieht unter „Strömipedia“ (`/stroemipedia`, `/stroemipedia/<slug>`) genau die Seiten, die für alle Angemeldeten freigegeben sind – auch die Unterseiten freigegebener Abschnitte, mit ihren Bildern und Dateien, Seitenbaum und Suche –, in der eigenen Kopfleiste. **Der Seitenbaum** zeigt seit dem 30.11.2026 (Wunsch des Nutzers: „Der Baum sollte für Personen ohne Mitgliedsrechte trotzdem die Ansicht mit ausklappen etc. haben“) auf der Übersicht und auf jeder Seite alle freigegebenen Seiten (`/api/public/tree`) und klappt wie der interne: Klappzeichen als Knopf, die oberste Ebene offen, darunter zu, der Weg zur offenen Seite offen, Auf- und Zuklappen bleibt beim Blättern; eine freigegebene Seite unter einer internen steht oben (ihr interner Platz bleibt verborgen) – vorher standen auf der Übersicht nur die Einstiegsseiten und auf einer Seite nur ihr Abschnitt, immer offen. Alles wie bisher – unter 1024 px mit derselben Suchzeile „☰“ + „Artikel suchen“ wie die Strömipedia (seit dem 02.11.2026, vorher „☰ Seiten“), seit Dezember 2026 mit „Inhalt“, Wegrollen und Abschnitt gleichnamiger Seiten (gezählt nur über freigegebene Seiten, siehe oben). Zwischen 1024 und 1180 px (Tablet quer, kleines Notebook) fehlt die Spur mit der Gliederung und die Suchzeile steht noch nicht – dort öffnet seit Plan Phase 5d „Inhalt“ rechts in der Pfadzeile dieselbe Schublade von rechts (vorher ging es dort nicht zur Gliederung). Der Pfad nennt die Seite, ein langer Titel endet mit „…“ (F39), darunter „Stand TT.MM.JJJJ“ (F52, `S.fmtDate`). Auf der Übersicht sagt eine Zeile über dem Text: „Du siehst die Seiten der Strömipedia, die für alle Angemeldeten freigegeben sind. Für alle übrigen schaltet dich die Plattform-Verwaltung frei.“ Auf einem Artikel steht derselbe Satz als Info-„i“ hinter „Stand TT.MM.JJJJ“ (seit Plan Phase 6, F23 – über jedem Artikel nahm die Zeile am Telefon 63 px; Trefferseite und „Seite nicht gefunden“ zeigen sie nicht). Mehr gibt es nicht: kein Bearbeiten, Anlegen oder Löschen, kein Papierkorb, keine Versionen, Kommentare, Autorenangaben oder beschränkten Seiten; ein Link auf eine interne Seite meldet „gibt es nicht, oder sie steht nur in der internen Strömipedia“ – wortgleich für beides. Seiten, die das Konto früher beobachtet hat, melden sich nicht mehr per Mail. Der Lesemodus benutzt den Leser und die Schnittstelle des früheren öffentlichen Teils (`public.js`, `/api/public`, seit dem 01.11.2026 nur mit Anmeldung; `public.js` setzt `common.js` voraus): Was freigegeben ist, entscheidet weiter eine Stelle (`api_wiki.is_public`), und die internen Schnittstellen antworten diesem Konto wie bisher 403. `tests/test_wiki_lesemodus.py` geht dafür jede Wiki-Route durch.
- Versionsverlauf mit Wiederherstellen (standardmäßig die letzten 100 Fassungen je Seite, `WIKI_MAX_REVISIONS`), Volltextsuche, Export einzelner Seiten oder ganzer Abschnitte als Markdown beziehungsweise ZIP. Im ZIP liegt jede Seite unter genau einem Pfad, ihre Unterseiten im gleichnamigen Ordner; heißen zwei Geschwister gleich, bekommt das zweite `-<slug>` angehängt – samt Ordner für seine Unterseiten; ist auch dieser Name schon vergeben, zählt er weiter (`-<slug>-2` …) –, damit der Import den Baum unverändert wieder aufbaut. Fehlt einer Seite die Titelzeile `# …` (etwa per Schnittstelle angelegt), schreibt der Export sie davor – so behält die Seite beim Import ihren Titel statt des Dateinamens. Die heruntergeladene Datei heißt `<Titel>_<JJJJ-MM-TT>_<HHMM>.md` bzw. `.zip`, und jeder Abruf hat eine eigene Adresse (seit dem 27.10.2026 – sonst bot Chrome auf Android die alte Datei an).
- **Import aus einem ZIP** (Wunsch vom 25.10.2026; nur die Wiki-Verwaltung; seit 28.10.2026 nur noch im Menü „⋯“ neben „Seite anlegen“ über dem Seitenbaum (dort auch der Papierkorb) → „Seiten aus ZIP importieren“ – weder im „⋯“ jeder Seite im Baum noch im „⋯“ des Seitenkopfs): Dialog „Seiten importieren“ mit Dateiwahl und „Einsortieren unter“ (eine Seite aus dem Baum oder „– oberste Ebene –“, vorgewählt die oberste Ebene); ein Satz sagt vorher, wenn das Ziel ohne Anmeldung sichtbar oder lesebeschränkt ist – die neuen Seiten erben das, gesetzt wird nichts. Das Ergebnis steht im selben Dialog (Seiten als Links, Hinweise), „Schließen“ öffnet die erste neue Seite. **Aufbau des ZIP** wie beim Export: Jede `*.md`/`*.markdown` (UTF-8, auch mit BOM) ist eine Seite, `A/B.md` eine Unterseite von `A.md`; ein Ordner ohne eigene `.md` wird eine Seite mit seinem Namen; Geschwister in natürlicher Reihenfolge der Dateinamen („2 …“ vor „10 …“) hinter die vorhandenen. **Titel** = erste Zeile `# …` (wie im Editor), sonst der Dateiname – dann steht `# <Titel>` vorn; höchstens 200 Zeichen. **Anhänge** kommen nur mit, wenn eine Seite auf sie verweist (Bilder werden wie beim Hochladen neu geschrieben, ohne Aufnahmeangaben; Dokumente, GIF, SVG und HTML-Bausteine unverändert; jede Datei einmal); **Videos werden übergangen** („Videos einzeln hochladen“), ebenso fremde Dateitypen und unbenutzte Dateien – das Ergebnis nennt sie. **Verweise** außerhalb von Code: `/media/wiki/<datei>` (so schreibt der Export, Eintrag `media/<datei>`) und relative Pfade zeigen danach auf die neue Datei, das Fragment (`#w=…`) bleibt; ein relativer Verweis auf eine andere importierte `.md` wird `/stroemipedia/<neue Adresse>`; `/stroemipedia/…`- und `/wiki/…`-Links und fremde Adressen bleiben (ein `:::einbau` aus einem älteren Export wird der Link auf die Seite, siehe oben), was sich nicht auflösen lässt, bleibt stehen und steht als Hinweis da. **Gleicher Titel** unter derselben Seite: Es entsteht trotzdem eine neue Seite mit eigener Adresse, die vorhandene bleibt unberührt (Hinweis im Ergebnis). Alles oder nichts: Scheitert etwas, entsteht keine Seite und keine Datei. Keine Mails an Beobachter. Höchstens 200 MB je ZIP (`WIKI_IMPORT_MB`), 2000 Einträge, 500 Seiten.
- Beim Umbenennen einer Seite ändert sich ihre Adresse, die bisherige bleibt aber gültig – vorhandene Links und Lesezeichen laufen weiter.
- **Es bearbeitet immer nur eine Person.** Wer den Editor öffnet, bekommt den Schreibplatz; alle anderen sehen in der Kopfzeile „Anna Muster bearbeitet“ und einen ausgegrauten Knopf „Bearbeiten“, der sagt, worauf zu warten ist – am Telefon (bis 640 px, dort steht die Kopfzeile nicht – Plan Phase 6, F24) ist stattdessen „⋯“ in der Suchzeile gelb und nennt den Namen für die Vorlesehilfe; im Menü dahinter steht „Bearbeiten“ ausgegraut mit der Marke „Anna Muster bearbeitet“ (ein Tipp sagt, worauf zu warten ist), wer nicht bearbeiten darf, liest die Marke in einer Zeile über den Einträgen (Test `tests/test_wiki_kopf_schreiber.py`; vom 12.11.2026 bis dahin stand gelb „Anna“ über „bearbeitet“ im Knopf selbst). Entreißen lässt sich der Platz nicht – der Editor speichert von allein, und wer ihn mitten im Satz verlöre, merkte vom Verlust seiner Arbeit nichts. **Dieselbe Person auf einem zweiten Gerät** (oder in einem zweiten Fenster; Plan Phase 5d, F59 – vorher stand dort der eigene Name, und man war ausgesperrt): Dort heißt die Marke „Du bearbeitest auf einem anderen Gerät“ (am Telefon ohne Marke), „Bearbeiten“ bleibt frei und fragt „Du bearbeitest auf einem anderen Gerät – hier weitermachen?“. „Hier weitermachen“ übernimmt ohne Datenverlust: Das erste Gerät erfährt es mit seinem nächsten Herzschlag (höchstens 15 s), sichert seinen Text, wechselt ins Lesen („Du machst auf dem anderen Gerät weiter – hier ist alles gespeichert.“; was sich nicht sichern ließ, bleibt dort als Entwurf im Browser) und gibt erst dann den Platz frei; das zweite Gerät öffnet den Editor mit dieser Fassung. Ist das erste Gerät aus oder ohne Netz, wird der Platz nach 45 s frei wie sonst; nach einer Minute ohne Erfolg bleibt es beim Lesen mit Hinweis. Schnittstelle: `POST /api/wiki/praesenz` mit `uebernehmen: true` (nur dieselbe Person; ein fremder Schreiber bleibt unberührt), der schreibende Reiter steht dann auf `modus: "abgeben"`; die Antwort trägt `schreiber.eigen` und `uebergabe`. Jeder offene Reiter meldet sich alle 15 Sekunden; bleibt die Meldung aus, wird der Platz nach 45 Sekunden frei, und wer dann zurückkommt, erfährt, dass hier nicht mehr gespeichert wird. **Warten muss trotzdem niemand:** Wer liest, während jemand anderes schreibt, sieht dessen gespeicherte Änderungen von selbst erscheinen – der Herzschlag der Leser läuft solange alle 4 statt alle 15 Sekunden, und weicht die gespeicherte Fassung von der gezeigten ab, wird der Artikel nachgezeichnet. Die Lesestelle bleibt dabei stehen: gemerkt wird der oberste sichtbare Absatz, nicht die Bildlaufhöhe, sonst rutschte man bei jedem oberhalb eingefügten Satz weiter. Unter einer Textauswahl oder einem offenen Dialog wird nicht gezeichnet (Prüfstand: `tests/live_mitlesen.html`). Gespeichert wird nur, wenn die Fassung noch stimmt: Die Prüfung sitzt im Schreibzugriff selbst, zwei gleichzeitige Speichervorgänge können sich also nicht mehr gegenseitig überschreiben.
- Der Editor speichert von allein, kurz nach jeder Änderung – einen Speichern-Knopf gibt es nicht; der Stand steht links in der Kopfzeile: sofort nach der ersten Eingabe „Ungespeichert“, während der Anfrage „Speichert …“, danach „Gespeichert 13:02“ (als Live-Region, die Vorlesehilfe sagt den Wechsel an; Gerätetest 01.11.2026). Ein langer Stand („Nicht gespeichert – keine Berechtigung mehr“, „… die Seite wurde zwischenzeitlich geändert“, „Lade <Datei> hoch …“) bricht ab 641 px Breite in zwei Zeilen um, statt die Knöpfe über die Kopfzeile zu schieben (seit der zweiten Folgerunde zu Phase 6); am Telefon endet er weiter mit „…“. Bis 420 px Fensterbreite steht der Stand seit Dezember 2026 (UI/UX-Audit WI-03) nur als Zeichen rechts oben an „⋯“: grauer Punkt, solange etwas offen ist oder läuft, Haken auf Grün, wenn gespeichert, „!“ auf Rot bei einem Fehler; der volle Text steht im zugänglichen Namen, im Tooltip und zuoberst im Menü „⋯“. Scheitert das Speichern (auch ohne Netz), meldet das zusätzlich einmal ein Toast „Nicht gespeichert: … Dein Text steht noch im Editor“ – auf jeder Breite, bis es wieder klappt. Hochgeladene Bilder und Dateien melden sich mit „Bild hochgeladen“ bzw. „Datei hochgeladen“; ein Bild bekommt seinen Dateinamen nicht mehr als Alternativtext – nach dem Einfügen fragt der Dialog „Bildbeschreibung“ danach (seit dem Audit vom 07.12.2026, siehe „Bildbeschreibung“ oben; vorher blieb nur ein rein numerischer Name wie „48698.jpg“ der Fotoauswahl von Android außen vor). Das `/`-Menü öffnet über dem Cursor, wenn darunter (etwa über der Bildschirmtastatur) kein Platz ist, und ist höchstens 40 % des sichtbaren Bereichs hoch; der Cursor bleibt beim Tippen unter den klebenden Leisten sichtbar. Zwischenstände füllen weder den Verlauf noch lösen sie Benachrichtigungen aus: Alle Speichervorgänge einer Bearbeitung – vom Öffnen bis zum Verlassen des Editors – gehören zu einer Fassung; jede neue Bearbeitung legt eine eigene an, auch kurz nach der vorigen. Die Post an Beobachter folgt einer eigenen Regel: Wer dieselbe Seite kurz hintereinander mehrfach bearbeitet, schreibt zwar jedes Mal eine eigene Fassung, löst aber innerhalb von zehn Minuten nur eine Nachricht aus. Einen „Verwerfen“-Knopf gibt es nur noch beim Anlegen einer neuen Seite; bei einer vorhandenen holt der Verlauf ältere Stände zurück. Ist schon etwas eingegeben, fragt „Verwerfen“ wie das Verlassen „Neue Seite verwerfen?“ („Weiter bearbeiten“ behält den Text); in einer Kopfzeile bis 280 px steht „Verwerfen“ im Menü „⋯“ (UI/UX-Audit WI-02). Eine neue Seite wird weiterhin ausdrücklich über „Anlegen“ erzeugt.
- Speichern zwei Leute dieselbe Seite, wird die zweite Änderung nicht stillschweigend überschrieben: Der Server lehnt sie ab, das automatische Speichern hält an und weist auf die zwischenzeitliche Fassung im Verlauf hin.

**Nutzer**
- Anmeldung mit E-Mail und Passwort, Passwort per E-Mail zurücksetzen. Nach zehn Fehlversuchen je Adresse oder je Absender-IP ist eine Viertelstunde Pause – gegen das Durchprobieren von Passwörtern. „Konto anfragen“: Name, Gliederung, E-Mail und Passwort sind Pflicht, eine Begründung ist optional. Die Anfrage geht per E-Mail an die Verwaltung; erst nach Freigabe ist die Anmeldung möglich (der Nutzer wird per Mail informiert). Der allererste Nutzer bekommt überall Verwaltungsrecht.
- Eigenes Zeichen: Liegt `app/static/img/maskottchen.webp` (oder .png/.jpg/.svg) bereit, steht es in Kopfzeile und Anmeldung anstelle des DLRG-Schriftzugs – 44 px in der Leiste, 96 px auf dem Anmeldebildschirm. WebP wird bevorzugt; ein knapp bemessenes Bild (rund 256 px Kantenlänge) reicht dafür und spart gegenüber einer 1024er-PNG-Vorlage rund das Vierzigfache an Übertragung.
- Profil mit Name, Gliederung, Telefon und Profilbild (quadratisch auf 256 px gebracht; es steht an den Autorenangaben der Artikel).
- **Rechte-Matrix statt Rollen:** Jedes Konto trägt je Modul eine Stufe – **kein Zugriff** (0), **Mitglied** (1), **Redakteur** (2, nur in Strömipedia, Ankerplätzen und Riegenkarten) oder **Verwaltung** (3) –, gesetzt unter „Leitstelle → Nutzer“ direkt in der Tabelle oder im Nutzerdialog. Die Module: **Strömipedia** (Mitglied: alle nicht beschränkten Seiten lesen und kommentieren, eigene Kommentare ändern, löschen, erledigen – bearbeiten nur Seiten, für die es selbst freigegeben ist, samt Unterseiten wie ein Redakteur (seit dem 02.11.2026, vorher genau diese Seite), ohne sie zu verschieben, dafür auch Bilder hochladen; Redakteur: dazu eigene Seiten und Unterseiten anlegen (auch unter fremden Seiten außerhalb freigegebener Abschnitte), duplizieren, bearbeiten, verschieben, in den Papierkorb legen und wiederherstellen, Lesen einschränken, Bearbeiter freigeben, Kommentare an eigenen Seiten erledigen und löschen, freigegebene fremde Seiten samt Unterseiten bearbeiten (nicht verschieben – verschieben darf nur, wer die Seite auch in den Papierkorb legen darf), Bilder und Dateien hochladen; Verwaltung: alle Seiten, beschränkte lesen, für alle Angemeldeten freigeben – das darf nur sie –, HTML-Bausteine, ZIP-Import, Ersteller ändern), **Ankerplätze** (Mitglied: Karte, Alben und Bilder ansehen; Redakteur: eigene Alben anlegen – auch per Ablegen auf der Karte –, bearbeiten, löschen, Bilder nur in eigene Alben, ein einzelnes Bild zusätzlich, wer es hochgeladen hat; Verwaltung: alle Alben, auch Bilder in fremde), **Riegenkarten** (Mitglied: nur die Lehrgänge, in denen das Konto als Ausbilder eingetragen ist – dort bewerten, abhaken, Medien, Kommentar; als Leitung eingetragen auch leiten; fremde Lehrgänge samt Teilnehmenden, Bewertungen und Medien sind „nicht gefunden“ (404); Redakteur: dazu Lehrgänge anlegen, kopieren und als neuen Lehrgang importieren (wird Leitung), Kataloge lesen und als Vorlage nutzen, eigene anlegen und pflegen; Verwaltung: alle Lehrgänge und Kataloge), **Materialablage** (Mitglied: das Modul nutzen – Katalog, Suche, Profil –, Bestand nur über Freigaben je Ordner; Verwaltung, die **Material-Verwaltung**: Produktkatalog pflegen, alle Bestände aller Gliederungen, Gliederungen anlegen, jede Freigabe – prüfen nur mit Häkchen „Prüfer“, Urkundennummer und Prüffreigabe; siehe „Materialablage“), **Leitstelle** (nur kein Zugriff oder Verwaltung: Anfragen freigeben, Nutzer anlegen, bearbeiten, deaktivieren, löschen – Inhalte gehen auf den Löschenden über, auch Kataloge der Riegenkarten –, Reset-Mail auslösen (mit Rückfrage), Einstellungen). Verwaltung in der Leitstelle schließt alle Rechte überall ein. Neue Konten (Kontoanfrage und Leitstelle) starten als Mitglied in der Materialablage und sonst ohne Zugriff – in der Strömipedia also im Lesemodus (seit dem 18.10.2026, am 01.11.2026 bestätigt; bis dahin Mitglied in Spots und Wiki, vorhandene Konten behalten ihre Stufen); Redakteure vergibt die Plattform-Verwaltung von Hand; mit der Materialablage braucht ein Konto einen Namen; wem ein Modul fehlt, sieht den Reiter nicht und bekommt auf Adresse und Schnittstelle 403 – auch die Mediendateien des Moduls. Die Oberfläche blendet aus, was die Stufe nicht erlaubt (kein „Seite anlegen“, „Album anlegen“, „Lehrgang anlegen“, „Kataloge“ für Mitglieder; Bearbeiten, Kopieren, Löschen nach den Angaben des Servers je Gegenstand), statt 403 zu zeigen. Ausnahme Strömipedia: Ohne Stufe dort bleibt der Reiter und führt in den Lesemodus mit den für alle Angemeldeten freigegebenen Seiten (siehe oben); wer gar kein Modul hat, landet dort statt auf einer Hinweisseite. Niemand kann sich selbst die Verwaltung entziehen. Mehr unter [„Stufe Redakteur“](#stufe-redakteur-01112026).
- **Nutzerliste der Leitstelle** (Gerätetest 01.11.2026): Über der Tabelle sucht ein Feld in Name, E-Mail und Gliederung, daneben filtert „Alle Rollen“ nach Prüfer, deaktivierten Konten, Konten ohne Zugriff oder einer Stufe je Modul („Riegenkarten: Redakteur“); darunter steht „n von m Konten“. Gefiltert wird im Browser, die Liste bleibt vollständig geladen. In der Kartenansicht (unter 760 px Inhalt, also Fenster unter 800 px – Telefon, kleines Tablet hochkant) ist jede Karte zugeklappt – Name als Aufklapper, Gliederung, die Rollen als Marken; Auswahlfelder und Knöpfe erst nach dem Aufklappen, so trifft ein Tipp beim Rollen kein Feld, das sofort speichert. Eine Stufe in der Tabelle gilt sofort; die Meldung nennt Konto, Modul und Stufe („DEMO-Prüfer: Materialablage → Verwaltung“) und bietet 8 s lang „Rückgängig“ (stellt die Rechte der Zeile wieder her, wie sie vorher waren). Vor dem Hochstufen auf „Verwaltung“ (in jedem Modul) und vor dem Entzug der Leitstelle fragt die Leitstelle nach. Mit der Tastatur gewählt (Pfeiltasten oder Buchstaben auf dem geschlossenen Auswahlfeld – Chrome unter Windows meldet jede Stufe sofort als Änderung) gilt die Stufe erst beim Verlassen des Felds oder mit Enter, Esc nimmt sie zurück (Plan Phase 5d, F15). „Testmail senden“ steht im Reiter „Einstellungen“ am Ende der Gruppe „E-Mail“ (F47; vorher im Seitenkopf). Die Spaltenköpfe der Tabelle brechen an weichen Trennstellen um („Material-/ablage“), statt ineinanderzulaufen. Zwischen 760 und 1 100 px Inhalt (Fold innen, Tablet hochkant) ist die Tabelle 1 100 px breit und rollt in ihrem Rahmen seitwärts, der Name bleibt links stehen – so stehen die Auswahlfelder mit „Verwaltung“ ganz da.
- Beim Umstieg von den früheren Rollen werden sie einmalig übertragen: Administrator → überall Verwaltung, die damalige Rolle „Redakteur“ (bis 16.10.2026 – nicht die heutige Stufe) → Verwaltung in Spots und Wiki, Nutzer → Mitglied in Spots und Wiki, das Prüfer-Häkchen → Mitglied in Prüfungen.

**Anmeldeseite**
- Der Satz neben der Anmeldung nennt alle Module außer der Leitstelle: Übungsobjekte, Übungsgewässer und Strömipedia, dazu
  die Riegenkarten (Bewertung im Lehrgang) und die Materialablage (Ausrüstung und ihre Prüfung) – Plan Phase 5d, F60.
- Slideshow mit zufälligen Bildern aus den Ankerplätzen (langsam wandernd, überblendet; abschaltbar mit `LOGIN_SLIDESHOW=false`, respektiert „Bewegung reduzieren“). Die Bilder werden über signierte, 24 h gültige Links ausgeliefert (bleibt ohne Anmeldung). Eine Strömipedia ohne Anmeldung gibt es seit dem 01.11.2026 nicht mehr. Seit dem Gerätetest (01.11.2026) in einer eigenen kleinen Fassung – WebP, längste Kante 1000 px, angelegt beim ersten Abruf unter `media/slide/` (ein Zehntel der Web-Variante) –; geladen werden nur das gezeigte und das nächste Bild, erst wenn die Fläche im Bild ist, und in einem verborgenen Reiter wird nicht weitergeblättert.
- Eine Überschrift erster Ordnung je Seite (Anmelden, Konto anfragen, Passwort zurücksetzen, Neues Passwort setzen); „Passwort anzeigen“ als Häkchen unter dem Passwortfeld (auch „Passwort ändern“ im Profil); Fehlermeldungen werden vorgelesen (`role="alert"`, die Felder verweisen mit `aria-describedby` darauf), nach „falsch“ steht der Fokus im Passwortfeld; die Antworten auf „Link anfordern“ und „Konto anfragen“ sind Live-Regionen. Nach dem Anmelden ersetzt die Zielseite die Anmeldeseite im Verlauf (Zurück führt nicht mehr auf ein leeres Anmeldeformular).

**Riegenkarten** (Modul „pruefungen“; nur mit Zugang zu den Riegenkarten)
- Lehrgänge mit Titel, Nummer, Zeitraum, Ort, Status, Lehrgangsleitung und Referierenden (immer Konten mit Stufe in den Riegenkarten, gesucht über Name oder E-Mail-Adresse – Freitext-Ausbilder gibt es seit dem 01.11.2026 nicht mehr, siehe [„Ausbilder nur mit Konto“](#ausbilder-nur-mit-konto-01112026)). Liste mit Suche, Jahresfilter, Teilnehmerzahl, Fortschritt („18/24 Leistungen abgenommen“) und – unter dem Titel – offenen Mängeln und Teilnehmenden mit offenen Voraussetzungen.
- **Lehrgangsseite** (Gerätetest 01.11.2026): Die Reiter Teilnehmende, Leistungen, Bewertung und Mängel kleben beim Rollen unter der Kopfleiste (rollt die Kopfleiste mit, ganz oben); ein Reiterwechsel weit unten beginnt direkt unter ihnen. Die Reiter stehen in **einer Zeile, die seitlich rollt** (Wischzeile wie in der Materialablage; der gewählte Reiter wird ins Bild gerollt, ein ausgeblendeter Rand zeigt, dass noch einer kommt – Plan Phase 5c, F12; vorher brachen sie bei 360 px in eine zweite Zeile um). Status, Nummer, Datum, Ort, Leitung, Beschreibung und Fortschritt stehen am Telefon (bis 760 px) und **bis 800 px Fensterhöhe** (seit Plan Phase 5c, F13 – vorher unter 600 px, das Tablet quer fiel durch) in der zugeklappten Zeile „Angaben zum Lehrgang“ (Status, Datum und Stand darin auch zugeklappt), sonst offen. Mit diesem kompakten Kopf rollt die Seite beim Öffnen des Reiters „Bewertung“ (über den Reiter oder die Adresse `#bewertung`) bis zu den klebenden Reitern – Titel und Angaben rollen weg, am Tablet quer (1024 × 768) beginnt die Matrix bei y ≈ 212 statt 453–534; wer schon weiter unten ist, bleibt dort. Offene Mängel und Voraussetzungen (Kopf, Mängelzahl am Reiter, Plaketten „n offen“) sind nur im **laufenden** Lehrgang rot, im geplanten und abgeschlossenen grau (F8). „Bearbeiten“ und „Importieren“ stehen für die Leitung im Menü „Mehr“ neben dem Titel. Ein neu angelegter Lehrgang öffnet bei den Teilnehmenden („Noch niemand eingetragen“ mit dem Weg zum Importieren).
- Lehrgänge anlegen, kopieren und als neuen Lehrgang importieren darf, wer in den Riegenkarten mindestens **Redakteur** ist. Wer über den Dialog anlegt, steht darin vorbelegt als Leitung; wer eine Liste als neuen Lehrgang importiert, wird Leitung – auch mit Stufe Verwaltung (Entscheidung des Nutzers vom 01.11.2026; vorher trug sich die Verwaltung beim Import nicht ein). Innerhalb eines Lehrgangs zwei Stufen: **Lehrgangsleitung** (wer im Lehrgang mit dem Kennzeichen „Leitung“ eingetragen ist – mehrere Personen je Lehrgang sind möglich) und die Verwaltung der Riegenkarten legen Teilnehmende, Voraussetzungen und Leistungen an, ändern und löschen sie; alle anderen Prüfenden – etwa Referierende – nehmen Prüfungen ab und haken Voraussetzungen ab.
- Je Teilnehmendem ein Profilbild, ein freier Kommentar der Prüfenden und das **Lehrgangsergebnis** der Leitung (bestanden / nicht bestanden) – seit dem 13.11.2026 überall im Modul als Farbe des Namens (grün bzw. rot, auch in der Matrix; für die Vorlesehilfe als Wort), seit dem 08.12.2026 mit dem Zeichen „✓“ bzw. „✗“ davor, damit die Farbe es nicht allein trägt; die Marken daneben sind entfallen. Mit dem Ergebnis sind die Prüfungsdaten der Person eingefroren – keine neuen Versuche, Medien oder Haken, bis die Leitung das Ergebnis aufhebt. Eine Person mit vermerktem Ergebnis lässt sich auch nicht löschen, und Leistungen, Kriterien oder Voraussetzungen, an denen eingefrorene Bewertungen oder Haken hängen, lassen sich weder ändern noch löschen; an einer solchen Leistung lassen sich seit dem 01.11.2026 auch keine Kriterien mehr anlegen oder umsortieren (409 mit Klartext; der Dialog zeigt die Kriterien nur zum Lesen und einen Satz statt „Kriterium anlegen“). Ist das beim Öffnen des Leistungsdialogs schon so, steht seit dem 02.11.2026 alles nur zum Lesen da (Beschreibung als Text), über der Knopfzeile ein Satz, was nicht mehr geht, und „Speichern“ ist ausgegraut (fokussierbar, ein Klick hebt den Satz hervor) – vorher scheiterte „Speichern“ erst mit 409. Den Lehrgang als Ganzes darf die Leitung weiterhin löschen.
- **Diktieren per Mikrofon** an den Kommentarfeldern (Web Speech API des Browsers, Deutsch). Die Erkennung läuft im Browser – Chrome und Safari können das Audio an Google bzw. Apple senden; die Einstellung `SPRACHEINGABE` schaltet den Knopf ab.
- **Prüfungsleistungskataloge**: Vorlagen für die Prüfungsleistungen eines Lehrgangs, unabhängig von einer einzelnen Durchführung. Auch Katalog-Leistungen können eine **Kriterienliste** tragen, als reine Vorlage ohne Bewertungsteil (ein Katalog hat keine Versuche). Sehen und anlegen darf, wer in den Riegenkarten mindestens Redakteur ist (Auswahl beim Anlegen eines Lehrgangs, Knopf „Kataloge“ neben „+ Lehrgang anlegen“); ändern, löschen und die Leistungen samt Kriterien darin pflegen darf der Ersteller eines Katalogs, alle Kataloge die Verwaltung der Riegenkarten. Ein Mitglied sieht keine Kataloge. Die Leistungen eines gewählten Katalogs werden beim Anlegen einmalig samt ihrer Kriterien in den Lehrgang **kopiert** (dieselbe Auswahl steht seit dem 13.11.2026 auch in der Import-Vorschau, wenn der Import einen neuen Lehrgang anlegt; ein Lehrgang ohne Leistungen – etwa ein schon importierter – bietet im Reiter „Leistungen“ **„Aus Katalog übernehmen“** an, für seine Leitung ab Redakteur; hat er Leistungen, lehnt der Server mit 409 ab) – eine spätere Änderung am Katalog (auch sein Löschen) wirkt sich nie auf einen schon angelegten Lehrgang aus. Individuelle Leistungen lassen sich unabhängig davon jederzeit ergänzen, auch während der Lehrgang läuft.
- **Import** der Teilnehmerliste (.xlsx, etwa die ISC-Checkliste „Voraussetzungen“ mit allgemeinen Lehrgangsinformationen): Die Datei wird vorab gelesen und in einer Vorschau gezeigt – erkannte Spalten, Zuordnung (Stammdaten, Voraussetzung, weitere Angabe, ignorieren) per Auswahl korrigierbar, Warnungen zu Leerzeilen und Duplikaten. Kopfzeilen der Datei (Nummer, Titel, Zeitraum, Ort) füllen leere Lehrgangsfelder; Spalten mit ja/nein werden zu **Voraussetzungen** des Lehrgangs, bereits erfüllte Häkchen werden übernommen und als „importiert“ protokolliert. Ein zweiter Import derselben Liste aktualisiert statt zu verdoppeln. Gleichnamige Teilnehmende werden dabei nie geraten: Passen mehrere Dateizeilen auf eine Person ohne Geburtsdatum im Lehrgang, werden sie als mehrdeutig gemeldet und nicht übernommen. Der Import prüft Dateien vor dem Einlesen: höchstens 500 Archiv-Einträge und 200 MB entpackt, 20 Arbeitsblätter, 20.000 Zeilen × 300 Spalten bzw. 500.000 Felder je Arbeitsmappe (gezählt, bevor die Datei geladen wird – leere Zellen, Zeilen und die ganze Fläche verbundener Zellen, Links und Kommentare zählen mit), 2.000 Datenzeilen je Import und 50 Spalten mit weiteren Angaben (Titel 100, Werte 500 Zeichen); Überschreitungen ergeben eine Meldung mit Hinweis, was zu tun ist.
- **Voraussetzungen** je Teilnehmendem abhaken – am Telefon steht unter jedem Haken klein, wer ihn wann gesetzt hat; jede Änderung bleibt im Verlauf („Verlauf“ erscheint, sobald es einen Eintrag gibt). In der Tabelle „Teilnehmende × Voraussetzungen“ (Rechner und Tablet) ist jede Abhakspalte seit dem Audit vom 04.12.2026 (F12) nur etwa 56 px breit: Unter dem Haken steht nur der Tag („03.11.“, grün erfüllt; ein wieder genommener Haken grau mit dem Wort „zurückgenommen“ über dem Tag – seit Plan Phase 5c, F24, vorher ein rotes Datum unter dem leeren Kasten; ausgeschrieben seit Phase 6, F32, die Spalte wird dafür etwas breiter); wer, wann mit Uhrzeit und „importiert“ erscheinen beim Überfahren und stehen für Vorlesehilfen im Namen des Knopfs, ein Klick oder Tipp aufs Datum öffnet den Verlauf (mit der Maus eine Fläche von mindestens 24 × 24 px, ohne dass die Zeile höher wird – Audit A4). Die Spaltenköpfe stehen waagerecht, solange jede Spalte neben der Namensspalte etwa 7,5 Zeichenbreiten bekommt (höchstens drei Zeilen; seit Plan Phase 5c, F25 – gemessen beim Zeichnen und bei neuer Fenstergröße), sonst senkrecht (von unten nach oben, höchstens 160 px hoch, bei wenig Fensterhöhe 96 px; lange Namen enden mit „…“, der volle Name beim Überfahren), die Namensspalte klebt; am Finger bleiben Kasten und Datum 44 × 44 px. Vorher war die Tabelle bei 19 Voraussetzungen 5615 px breit. Teilnehmende mit offenen Voraussetzungen tragen die Plakette „n offen“ (seit Plan Phase 5c, F9, ohne die rosa Zeilen- bzw. Kartenfläche; grau hinterlegt sind nur eingefrorene Personen). Am Telefon hat jede Person eine Zeile „Voraussetzungen · 4 von 6 erfüllt“ zum Aufklappen – aufgeklappt, solange etwas offen ist; wer sie auf- oder zuklappt oder darin abhakt, behält den Zustand. Jedes Häkchen meldet „Gespeichert – Name: „Voraussetzung“ erfüllt“; solange die Antwort des Servers fehlt, steht darunter „Wird gespeichert …“ (nach zehn Sekunden „Noch nicht gespeichert – keine Antwort vom Server“; in der schmalen Tabellenzelle kurz „…“ bzw. „wartet“ in Rot, der volle Satz beim Überfahren und für Vorlesehilfen). **Ohne Netz** springt der Kasten zurück und die Meldung sagt „Nicht gespeichert – keine Verbindung.“ – es gibt keine Warteschlange; ebenso beim Speichern einer Bewertung und eines Kommentars (die Eingaben bleiben im Dialog stehen) und beim Lehrgangsergebnis (eine Rückfrage ohne Eingaben – nach dem Fehlschlag noch einmal vermerken).
- **Prüfungsleistungen** mit Beschreibung (Editor wie im Wiki: keine feste Toolbar, stattdessen eine schwebende Formatleiste bei Textauswahl für Überschrift/Text, Liste, fett, kursiv, Link), optionalem Zeitansatz und optionaler **Kriterienliste** (einzeln abhakbare Punkte zusätzlich zur Beschreibung); sortierbar. Die Kriterienliste lässt sich schon beim Anlegen einer Leistung mit aufbauen, nicht erst danach – als lokaler Entwurf, bis die Leistung gespeichert wird. Ist im Dialog „Prüfungsleistung anlegen/bearbeiten“ (Lehrgang und Katalog) etwas geändert – Bezeichnung, Zeitansatz, Beschreibung oder der Entwurf der Kriterien –, fragen Esc (auch aus der Beschreibung), „Abbrechen“ und Zurück seit dem 11.12.2026 „Änderungen verwerfen?“ (vorausgewählt „Weiter bearbeiten“, UI/UX-Audit Frage 8a; die Rückfrage nennt, was verloren geht – bereits gespeicherte Kriterien bleiben); ohne Änderungen schließen sie sofort, während des Speicherns gar nicht. Die Kriterien einer bestehenden Leistung werden beim Verlassen des Felds gespeichert; Esc im Feld nimmt eine Umbenennung erst zurück. Ein Lehrgang lässt sich samt Leistungen, ihren Kriterien und Voraussetzungs-Definitionen **kopieren** – ohne Teilnehmende und Ergebnisse.
- **Prüfungen abnehmen** in einer Matrix Teilnehmende × Leistungen, auf dem Telefon als Liste je Leistung oder je Teilnehmendem. Bei höchstens 560 px Höhe (Telefon quer, offenes Fold) ist die Matrix kompakt: ohne Gliederung unter dem Namen und ohne „wer/wann“ in den Zellen, Zeilen 54 statt 91 px (Gerätetest 01.11.2026). Passen die Leistungsspalten in voller Form nicht alle in den Rahmen, hat die Matrix **dichte Zellen** – nur Zeichen und Ergebniswort (mit „NP“), wer/wann, Zeit, Kriterienstand und Anhänge stehen im Dialog und in den Listen (Plan Phase 5c, F14; seit Phase 6, Neubewertung 07.12.2026, F2, nach Messung beim Zeichnen und bei neuer Fenstergröße statt fest bis 900 px Inhaltsbreite): Bei 768, 1024, 1280 und 1920 px sind so alle fünf Leistungsspalten eines Lehrgangs im Bild (vorher bei 1024/1280/1920 px zwei, drei, vier); den Platz, der bleibt, teilen sich die Leistungsspalten. Rollt die Matrix trotzdem in ihrem Rahmen (viele Leistungen), steht eine mit der Tastatur fokussierte Zelle immer neben der klebenden Namensspalte, nie darunter (C3/B4). In „je Leistung“ und „je Teilnehmende“ steht die Zelle ab 700 px Inhaltsbreite einzeilig direkt neben dem Namen (Zeichen, Ergebnis, Anhänge, Kriterienstand, dann wer, wann und die Zeit; Zeile rund 60 statt 153 px, F3); die Nebenzeile „wer · wann · Zeit“ steht in 14 px, am Telefon nur als Tag mit Uhrzeit und darunter die Zeit (F4). Die Vorgabe bleibt „Matrix“ (Telefon: „je Leistung“), eine gewählte Ansicht merkt sich das Gerät je Lehrgang. Hat eine Leistung eine Kriterienliste, zeigt die Zelle in Matrix und „je Leistung“ „Kriterien erfüllt/gesamt“ (z. B. „Kriterien 1/2“; reicht die Zelle nicht, in einer zweiten Zeile) als schnellen Indikator, ohne sie öffnen zu müssen; in „je Teilnehmende“ steht dort mehr Platz zur Verfügung, deshalb erscheint direkt die volle Kriterienliste mit ✓/✗ je Punkt unter Zeit und Kommentar des letzten Versuchs; dort ist außerdem der Titel jeder Leistung grün (bestanden), rot (mangelhaft) oder unverändert (noch kein Versuch) eingefärbt. In „je Leistung“ wählt eine Auswahl neben der Leistung die Reihenfolge: „Nach Name“ (Nachname, Vorname) oder „Offene zuerst“ – wer die Leistung noch nicht bestanden hat, steht vorn, Gesperrte (Lehrgangsergebnis vermerkt) am Ende; gemerkt je Gerät. Der Bewertungsdialog hat eine **Stoppuhr** (nur bei Zeitansatz; überlebt Neuladen und Bildschirmsperre, weil der Startzeitpunkt im Browser liegt), ein immer manuell befüllbares Zeitfeld, die **Kriterienliste** der Leistung – falls vorhanden – mit einem dreistufigen Haken je Punkt (Antippen wechselt nicht bewertet → erfüllt → nicht erfüllt → nicht bewertet; ein gezeichnetes Kästchen – leer, grün mit ✓, dunkelrot umrandet mit ✗ – und das Wort rechts, seit Plan Phase 5c statt ⬜/✅/❌), große Knöpfe „✓ bestanden“ / „✗ mangelhaft“ (bis Plan Phase 5c 👍/👎; gewählt mit heller Fläche, kräftigem Rand und fett statt grün bzw. rot gefüllt), einen Kommentar (Pflicht bei mangelhaft) und Bilder/Videos direkt von der Kamera (Alternativtext und Titel „Bild n von m“ bzw. „Video n von m“, nie der Dateiname – seit Dezember 2026). Der Dialog **speichert von selbst** (seit 14.11.2026): Kriterien und Bewertung sofort beim Antippen, Zeit und Kommentar kurz nach dem Tippen bzw. beim Verlassen des Felds, Medien beim Auswählen; neben „Schließen“ steht der Stand („Gespeichert 10:42“, ohne Netz „Nicht gespeichert – keine Verbindung.“, dann beim nächsten Eintrag oder Schließen erneut). Eine Bewertung ist keine Pflicht: Ohne bestanden/mangelhaft ist der Versuch **„in Arbeit“** (Zelle „in Arbeit“ mit einem halb gefüllten Kreis, gelb gestrichelt; bis Plan Phase 5c mit dem Stift „✎“) und zählt als offen – nicht als abgenommen, eine Nachprüfung in Arbeit lässt den Mangel offen; „mangelhaft“ gilt erst mit Kommentar. Wer die Bewertung abgibt, ist der Prüfer. Ein ganz geleerter Versuch in Arbeit fällt weg, sonst bleibt er, bis jemand bewertet oder die Leitung ihn löscht; das Lehrgangsergebnis lässt sich trotzdem vermerken (er wird mit eingefroren). Jede Bewertung trägt Prüfer und Zeitpunkt; Änderungen werden als „bearbeitet von … am …“ gekennzeichnet, der alte Stand bleibt im Verlauf – ein Eintrag je Öffnen des Dialogs, auch wenn er dabei mehrmals gespeichert hat.
- **Nachprüfung** als zusätzlicher Versuch; die Erstprüfung bleibt sichtbar, für die Matrix zählt der letzte Versuch.
- **Mängel / Feedback**: alle mangelhaften Leistungen je Teilnehmendem mit Kommentar, Medien, Zeit, Prüfer und Stand der Nachprüfung – filterbar und als Druckansicht für das Feedbackgespräch.
- **Profilbild am Finger** (Plan Phase 5b, Audit B-Z2/B10, 05.12.2026): Das runde Bild vor dem Namen (28 px) hat am
  Finger eine unsichtbare Trefferfläche von 44 × 44 px – 8 px nach oben und unten, 10 px nach links, nach rechts nur bis
  zum Namen (in „je Leistung“ 6 px nach oben, 10 px nach unten); die Namensspalte der Tabellen ist dafür am Finger 10 px
  eingerückt. Der Knopf heißt „Profilbild von <Name> vergrößern“. Ohne Stempel steht unter einem Häkchen der Tabelle
  kein leerer, deaktivierter Knopf mehr; die Mängelübersicht der Druckansicht gliedert h1 → h2.
- **Lehrgangsergebnis-Knöpfe** (Plan Phase 5b, Audit B5; Zeichen und Auswahl seit Plan Phase 5c): „✓ bestanden“/„✗ nicht
  bestanden“ stehen nicht gesetzt als normale Knöpfe in voller Farbe da (vorher über Deckkraft ausgegraut, 3,12 : 1),
  gesetzt mit heller Fläche (hellgrün bzw. hellrot), kräftigem Rand und fett – nicht mehr grün bzw. rot gefüllt mit weißer
  Schrift und ohne eigenen Haken davor (das Zeichen ist schon ✓ bzw. ✗).
  Eingefrorene Zellen und Kommentare sind gedämpft grau (Graustufen bzw. `--grau`) statt durchscheinend.
- **Text 200 % am Telefon** (Plan Phase 5b, Audit B11): Knöpfe im Abschnittskopf brechen um, der Ansichtsumschalter
  der Bewertung wird zweizeilig, „Verlauf“ einer Voraussetzung rückt in eine eigene Zeile und die Statusspalte von „je
  Leistung“/„je TN“ wächst mit einem Wort, das nicht hineinpasst – kein waagerechter Bildlauf mehr (bei normaler Schrift
  unverändert).
- **Sprache der Riegenkarten** (Plan Phase 5c, Critique 04.12.2026 F10/F22–F24): Keine Emoji und Bildzeichen mehr als
  Bedien- oder Zustandszeichen: ✓/✗ mit Wort statt 👍/👎 in Matrixzellen, Bewertungswahl und Lehrgangsergebnis
  (Entscheidung des Nutzers vom 06.12.2026), Anhänge einer Zelle stehen als Wort („1 Anhang“, „2
  Anhänge“) statt „📎“, Kriterien als gezeichnetes Kästchen mit ✓/✗ und Wort statt ⬜/✅/❌, „in Arbeit“ mit einem
  gezeichneten halben Kreis statt „✎“, das „⚠“ hinter Personen mit offenen Voraussetzungen in „je Leistung“ ist entfallen
  (die Zeile nennt sie als Text). Namen, die etwas öffnen (Bearbeiten, „je Teilnehmende“), sind durchgezogen
  unterstrichen statt gepunktet und behalten die Farbe des Lehrgangsergebnisses. Die Initialen im Kreis (Personen ohne
  Bild) bleiben bei großer Schrift im Kreis: Der kleine Kreis wächst mit (bei 16 px Grundschrift 28 px wie bisher), in
  den großen Kreisen (Dialog, „je Teilnehmende“) wird die Schrift nicht größer, als der Kreis fasst.
- **Begriffe der Riegenkarten** (Plan Phase 5d, Critique F26/F27): Eingefrorene Personen (Lehrgangsergebnis vermerkt)
  tragen die graue Plakette „eingefroren“ hinter dem Namen statt des Schlosses 🔒 davor – in Matrix und Teilnehmenden
  bei den übrigen Plaketten unter dem Namen. „Nachprüfung“ und „n Voraussetzungen offen“ stehen ausgeschrieben; nur in
  der dichten Matrix (sobald die Leistungsspalten in voller Form nicht alle passen) heißen sie „NP“ bzw. „n Vorauss. offen“ – das „i“ an „Bewertung“
  erklärt beide und „eingefroren“, Vorlesehilfen hören immer die lange Form. Bilder und Videos eines Versuchs haben kein
  „✕“ mehr auf der Kachel (dort tippt man zum Vergrößern); gelöscht wird im Leuchtkasten mit „Löschen“ und Rückfrage.
- **Profilbild groß** (04.12.2026): Ein Tipp auf das Profilbild einer Person öffnet es im Leuchtkasten bis 720 px breit
  (am Telefon über die ganze Breite), als ganzes Bild ohne runden Zuschnitt. Dafür legt der Upload neben dem runden
  256-px-Bild eine große Fassung ab (längste Kante höchstens 1600 px, bis 05.12.2026 1024 px,
  `media/pruefungen/avatar-gross/`, gleicher Dateiname, gleiche Rechte wie das kleine; `bild_gross` im JSON). Unter
  „je Teilnehmende“ steht das Bild 200 px groß (Telefon 140 px), die Druckansicht behält 104 px. Bilder von vor dem
  04.12.2026 haben nur die kleine Fassung: Der Leuchtkasten zeigt sie in eigener Größe (256 px), er und der TN-Dialog
  sagen „Nur klein gespeichert … Noch einmal hochgeladen, ist es auch groß scharf.“ Vor dem Hochladen verkleinert der
  Browser das Foto in Stufen mit hoher Glättung (`S.bildVerkleinern` in common.js; ein einziger Schritt machte feine
  Muster treppig) – ebenso das eigene Profilbild (auf 1024 px).
- **Druckansicht „je Teilnehmende“**: In der Bewertungsansicht „je Teilnehmende“ zeigt „Druckansicht“ alle Prüfungsleistungen der gewählten Person auf einer eigenen Seite – mit Profilbild, freiem Kommentar sowie je Leistung Ergebnis, Zeit, Kommentar und den hochgeladenen Bildern/Videos. Drucken oder als PDF speichern. Der Seitentitel (Reiter, Browserverlauf) nennt nur Ansicht und Lehrgang, nicht die Person.
- Lehrgangs-, Katalog- und Leistungslisten: Der Titel ist der Link im Linkstil der App (rot, unterstrichen – seit Plan Phase 5c, F22; vorher fetter Text mit einem Knopf „Öffnen“ daneben), Leistungen haben „Bearbeiten“ als Knopf, Seltenes (Bearbeiten, Kopieren, Verschieben, Löschen) im Zeilenmenü „Mehr“ – an einer Prüfungsleistung steht „Löschen“ seit Dezember 2026 (Maßnahmenplan F16) auch als einziger Eintrag im „Mehr“ statt als eigener Knopf neben „Bearbeiten“, die Rückfrage bleibt; rot ist je Ansicht nur die Hauptaktion („Lehrgang anlegen“ …; der Bewertungsdialog speichert von selbst und hat nur „Schließen“).
- Die Medien liegen in einem eigenen Ordner und werden nur an Konten ausgeliefert, die den Lehrgang sehen (die Verwaltung der Riegenkarten alle).
- **Zeilenlänge** (Maßnahmenplan F15, Dezember 2026): Fließtext außerhalb der Strömipedia steht höchstens etwa 70 Zeichen breit (`--zeilenbreite: 55ch` in app.css, gemessen 60–75 Zeichen je Zeile) – in den Riegenkarten die Beschreibungen der Leistungen (vorher bei 1280 px bis 189 Zeichen), eines Lehrgangs und eines Katalogs und die Hilfetexte, in der Leitstelle die Hilfe (vorher 100ch, rund 120 Zeichen), dazu jeder Leerzustand. Seit dem Feinschliff (Dezember 2026) ebenso in der Materialablage: Hilfe- und Erklärtexte ohne Kasten, die Fußsätze des Jahresberichts, der Grund eines ausgegrauten Knopfs und die Zeile der Recherche (vorher 100ch, gemessen bis 124 Zeichen); das Journal (Zeilen mit Tabelle) bleibt bei 90ch. Tabellen, Formulare, Kacheln und Hinweiskästen bleiben breit; die Strömipedia behält ihre Lesebreite.

**Materialablage** (Ausrüstungsbestand und Prüfnachweise; nur mit Zugang zur Materialablage – „Meine PSA“ auch ohne; Stand: Phasen 1 bis 4 freigegeben – zuletzt Jahresbericht und Mailfehler-Protokoll, Änderungsanträge an alle Stammdaten (Schema 23 und 24), Bestandteil-Listen (Schema 25), Rückbau der Set-Funktion mit Set-Protokollen im Prüfdurchgang (Schema 26 und 27), Aussondern nur durch den Materialwart (Schema 28), Anträge ohne Materialwart (Schema 29); die Lieferungen 2 und 2b (Sets mit Komponenten) sind durch den Rückbau ersetzt. Nachbesserung vor dem Merge nach main (26.10.2026, **Schema 30**), Prüfsumme und Kennung für den Lebenslauf (27.10.2026, **Schema 31**), Liste nach dem Merge – Materialablage (27.10.2026, **Schema 32**), Prüfformular eines anderen Produkts übernehmen (04.11.2026, **Schema 35**), Nachbesserung nach der Sicherheitsprüfung (04.11.2026, **Schema 36**), Aufräumen (04.11.2026, **Schema 37**), Formular-Pool je Kategorie (04.11.2026, **Schema 38**; ersetzt „übernehmen“ aus Schema 35/36), Untergruppen in Prüfformularen (04.11.2026, **Schema 39**), Gliederung aus „Fälligkeiten je Ordner“ ausblenden (10.11.2026, **Schema 40**), Lebensdauer nach Nutzung (30.11.2026, **Schema 41**), Ergebnis des Prüfentwurfs am Server (06.12.2026, **Schema 42**). Verlauf in `CHANGELOG-Material.md`)
- Verwaltet PSA gegen Absturz und Seiltechnik sowie Wasser-Material (Schwimmwesten, Wasserrettungshelme, Wurfsäcke, Neopren- und Trockenanzüge) aller Gliederungen in einer Instanz. Lampen, Pumpen, Funk, Verbrauchsmaterial, Ausleihe und Fahrzeuginventar gehören bewusst nie hinein – das Modul ersetzt Prüfkarte und Excel-Liste des Materialwarts, kein Lager.
- **Rollen**: Die Stufe in der Materialablage setzt die Plattform-Verwaltung in der Leitstelle wie bei den anderen Modulen. **Mitglied** heißt Zugang zum Modul (Katalog, Suchfeld, Profil, „Meine Freigaben“); Bestand sieht ein Mitglied nur über **Freigaben je Ordner** (siehe unten), die der Verwalter eines Ordners vergibt – getrennt von der Stufe. **Verwaltung** heißt **Material-Verwaltung**: Sie pflegt den Produktkatalog (Kategorien, Produkte, Herstellerdokumente, Prüfformulare, Produktmeldungen, Rückrufe), sieht und verwaltet den ganzen Bestand aller Gliederungen, legt die Gliederungen auf oberster Ebene an und vergibt jede Freigabe; die Plattform-Verwaltung (Verwaltung in der Leitstelle) gehört immer dazu. Änderungsanträge an Stammdaten entscheiden aber nur die Materialwarte des Ordners – auch die Material-Verwaltung nur mit eigener Freigabe „verwalten“ dort oder darüber; sie darf sie sich selbst geben (Freigaben und Journal zeigen es). Eine Gliederung in einem Ordner legt an, wer den Oberordner verwaltet. Ohne Stufe wirken weder Freigaben noch das Häkchen; die eigenen Daten bleiben erreichbar – die hinterlegte Unterschrift lässt sich im Profil entfernen, die eigene Produktmeldung löschen. Dazu das Häkchen **Prüfer** (Sachkundiger) am Konto, plattformweit und von der Plattform-Verwaltung gesetzt; die Urkundennummer trägt der Prüfer selbst im Profil ein (Abschnitt „Urkundennummer und Unterschrift“); bis dahin zeigen Profil, Artikel und Nutzerliste „Urkundennummer fehlt“. **Prüfen** darf nur, wer Stufe, Häkchen, Urkundennummer **und** eine gültige Prüffreigabe für den Ordner hat – auch Materialwarte und die Material-Verwaltung; das Häkchen setzt die Plattform-Verwaltung, die Prüffreigabe der Materialwart. Zum Modul gehört ein Name im Profil: Wer handelt, steht mit Namen im Journal und in den Protokollen – nie nur mit der E-Mail; das Feld „Anmeldung“ eines Prüf- oder Aussonderungsprotokolls nennt zusätzlich die E-Mail-Adresse beim Festschreiben (die „Login-Identität“ der einfachen elektronischen Unterschrift, als Kopie – Entscheidung E1 A vom 26.10.2026); ohne Namen fehlt der Reiter „Materialablage“, und die Startseite zeigt keine Kachel der Materialablage. In der Leitstelle ist die Spalte Materialablage eine Auswahl wie bei den anderen Modulen („–“, „Mitglied“, „Verwaltung“); darunter stehen „Prüfer“, klein „n Freigaben“ und gelb „wirkt nicht – kein Zugang“, wenn Häkchen oder Freigaben ohne Stufe dastehen. Setzt man im Dialog „Bearbeiten“ das Häkchen „Prüfer“, während Materialablage auf „–“ steht, springt die Auswahl auf „Mitglied“ (gespeichert wird mit „Speichern“); unter dem Häkchen steht, dass Prüfen erst mit einer Prüffreigabe am Ordner geht (mit Link zum Bestand) – solange das Konto keine gültige hat (Gerätetest 01.11.2026, M4); der Dialog zeigt auch die Freigaben des Kontos und, eingeklappt, seinen **Verlauf (Materialablage)**: die letzten 50 Einträge des Journals am Konto – Stufe, Häkchen „Prüfer“, Urkundennummer, Unterschrift (nur „hinterlegt“/„–“, ohne Bild) – mit Zeit und Handelndem (Entscheidung E3 A vom 26.10.2026; `GET /api/admin/users/<id>/journal`, nur Plattform-Verwaltung). Ist das Konto heute der einzige Materialwart einer Gliederung, fragt die Leitstelle nach, bevor die Materialablage auf „–“ geht (in der Tabelle wie im Dialog) oder das Konto deaktiviert wird, und der Dialog „Löschen“ nennt es – danach verwaltet dort nur noch die Material-Verwaltung und vergibt Freigaben; „Trotzdem speichern“ speichert. Jede Änderung an Stufe, Häkchen, Urkundennummer, Unterschrift und Freigaben steht im Journal des Moduls.
- **Freigaben je Ordner**: Wer einen Ordner verwaltet, gibt unter Bestand → Ordner → **Bearbeiten** im Reiter **Freigaben** einem Konto – auch aus einer anderen Gliederung – das Recht **lesen** (alles ansehen, CSV und Protokoll-ZIP, Lebenslauf, Journal, zugeordnete Personen; dazu **Mängel melden – das sperrt den Artikel sofort**), **prüfen** (die Prüfsicht: Artikel, Prüfungen samt Protokollen, Durchgänge samt Sammel- und Set-Protokollen und „Alle Protokolle (ZIP)“, dazu prüfen, sperren und Durchgänge führen – kein Export des Ordners (CSV, Protokoll-ZIP), kein Lebenslauf, kein Journal, keine Personen) oder **verwalten** (dazu Ordner und Artikel pflegen, aussondern, Personen zuordnen, Freigaben vergeben). Eine Freigabe gilt im Ordner und in allen Unterordnern; Rechte addieren sich. lesen und verwalten gelten dauerhaft oder bis zu einem Tag. Freigaben gibt es nur an Konten mit Zugang zum Modul (Stufe Mitglied oder Verwaltung). Eine Prüffreigabe wirkt nur bei Konten mit Häkchen und Urkundennummer; befristet (höchstens 24 Monate) ist sie nur für externe Prüfer – wer dort auch lesen oder verwalten hat, prüft dauerhaft, und zwar nur, solange dieses Grundrecht gilt (entzogen oder abgelaufen, wirkt die dauerhafte Prüffreigabe nicht mehr). Der letzte Tag zählt mit: Eine Freigabe „bis 31.12.“ gilt den ganzen 31.12. und endet um 0:00 Uhr deutscher Zeit. Man wählt eine **Rolle** (Karten, beim Anlegen und Ändern dieselben; die gewählte mit Rand in Anthrazit, „✓“ und fett wie jeder Umschalter der App): Führungskraft (lesen), Materialwart (verwalten), Materialwart und Prüfer, Prüfer (lesen und prüfen) oder Externer Prüfer (nur prüfen, mit Enddatum) – seltene Kombinationen unter „Einzeln“ (Grundrecht und Prüffreigabe je mit eigener Gültigkeit). Die **Gültigkeit** ist eine Radiogruppe „dauerhaft / bis [Datum]“ mit immer sichtbarem Datumsfeld; bei einer Rolle gilt sie fürs Grundrecht, das Prüfen von Prüfer und Materialwart und Prüfer ist immer dauerhaft und gilt, solange das Grundrecht gilt – auch wenn der Vergebende selbst nur befristet verwaltet („Prüfen folgt dem Grundrecht“, Entscheidung des Nutzers vom 03.11.2026; der Server erlaubt eine dauerhafte Prüffreigabe von einem befristeten Verwalter, wenn die Person dort in derselben Anfrage ein Grundrecht bekommt oder dort bzw. darüber schon eines hat). „dauerhaft“ fürs Grundrecht gibt es nur, wer selbst dauerhaft verwaltet, sonst endet es spätestens mit der eigenen Verwalterfreigabe; dann ist „bis“ gewählt und das Datumsfeld leer („Du verwaltest hier bis … – länger geht nicht.“), das Datum trägt man selbst ein. Ein Datum ist nirgends vorbelegt außer beim externen Prüfer: Er bekommt nur „bis“ (vorgeschlagen der 31.12. des Folgejahres, höchstens 24 Monate und nicht länger als das eigene Verwalten). Ein Rollenwechsel lässt, was man an der Gültigkeit selbst gesetzt hat. Befristete Prüffreigaben interner Personen aus der Zeit davor bleiben, wie sie sind (der Dialog öffnet sie unter „Einzeln“); auf dauerhaft bringt sie die Rolle „Prüfer“ bzw. „Materialwart und Prüfer“ oder unter „Einzeln“ die Prüffreigabe „dauerhaft“. Rollen, die nicht gehen, sind ausgegraut, der Grund steht als Satz darunter (z. B. Prüfen ohne Qualifikation, eigene Rechte erweitern); „Alle Prüffreigaben verlängern“ verlängert die befristeten eines ganzen Zweigs auf einmal. Die Listen „Hier vergeben“, „Geerbt von oben“ und „In Unterordnern“ zeigen **eine Zeile je Person** (geerbt und in Unterordnern je Person und Ordner) mit ihren Rechten und deren Zustand, z. B. „verwalten (dauerhaft)“ und „prüfen (bis 31.12.2027)“; die Zahl im Kopf zählt diese Zeilen (geerbt und in Unterordnern also Person und Ordner). **„Ändern“** öffnet **„Rechte ändern“** mit denselben Rollenkarten, vorgewählt die Rolle zu den heutigen Rechten (passt keine oder ist ein Recht nicht änderbar: „Einzeln“), dazu Gültigkeit und Notiz (zugeklappt, offen, wenn es eine gibt) – gespeichert in einem Schritt, ganz oder gar nicht (lehnt der Server ein Recht ab, bleibt alles, wie es war, und die Meldung steht an der Gültigkeit bzw. der Rolle); fällt ein Recht weg, fragt der Dialog vorher, ohne Änderung schließt er ohne Anfrage (Wunsch des Nutzers vom 02.11.2026, „Rollen wie beim Anlegen“); **„Entziehen“** nimmt nach einer Rückfrage alle Rechte der Person an diesem Ordner. Wählt man unter „Freigabe anlegen“ jemanden, der am gewählten Ordner schon Rechte hat, steht „… hat hier schon: …“ mit „Rechte ändern“ da (Wunsch des Nutzers vom 02.11.2026). Verlauf, „Meine Freigaben“ und die Leitstelle bleiben je Freigabe. Ein Verwalter vergibt nie länger, als er selbst verwaltet (eine dauerhafte Prüffreigabe gilt ohnehin nur, solange das Grundrecht der Person gilt), ändert fremde Freigaben nur, wenn er sie selbst so hätte vergeben dürfen (eine dauerhafte Prüffreigabe nur, wenn das Grundrecht, das sie trägt, nicht länger läuft als sein eigenes Verwalten), und kann keine Gliederung ohne einen Verwalter lassen, der mindestens so lange bleibt. Die Notiz an einer Freigabe sehen nur die Verwalter des Ordners und die Material-Verwaltung. Auf der Übersicht stehen unter **Meine Freigaben** die eigenen, gelb, was in 30 Tagen abläuft; im Ordnerkopf sieht der Verwalter, wie viele in den nächsten 30 Tagen ablaufen. Abgelaufene bleiben in der Liste stehen, bis jemand sie verlängert oder entfernt; „Meine Freigaben“ nennt bei abgelaufenen das Datum und wer verlängern kann. Ohne Freigabe sieht ein Konto keinen Bestand, und was es nicht sieht, behandelt das Modul, als gäbe es das nicht – auch in Suche, Zählungen, Exporten und Mediendateien. Oberordner ohne eigenes Recht erscheinen im Baum nur als grauer Pfad, „Gesperrt“ und „Ausgesondert“ einer Gliederung, die man nicht ganz sieht, nur mit den eigenen Artikeln. Gesperrte und ausgesonderte Artikel gehören weiter zu ihrem Herkunftsordner – für Rechte, Export und Durchgänge.
- **Verschieben zwischen Gliederungen** darf nur, wer beide Gliederungen verwaltet, oder die Material-Verwaltung. Mit einem Ordner wandern seine Freigaben (was vom alten Oberordner geerbt war, gilt am neuen Ort nicht mehr) und seine gesperrten und ausgesonderten Artikel in die Systemordner der neuen Gliederung. Verlässt ein Artikel den Bereich eines offenen Prüfdurchgangs – auch innerhalb einer Gliederung –, nimmt der Durchgang ihn mit dem Grund „verschoben am …“ aus; das Sammelprotokoll nennt dann keinen Ordner und keinen Prüfer der anderen Gliederung. Einen vorhandenen Ordner zur Gliederung machen ist ebenfalls ein Wechsel für alles darin: Das darf nur, wer die Gliederung darüber verwaltet, oder die Material-Verwaltung (die Plattform-Verwaltung gehört dazu).
- **Katalog**: Kategoriebaum mit Normen und Vorgaben, Produkte (Hersteller, Modell, Bemerkung als kurzer Zusatz von höchstens 80 Zeichen, etwa die Verschlussart – überall grau direkt hinter dem Modell und vor der Artikelnummer, ohne Strich; in der Katalogliste und in der Überschrift der Produktseite unterscheidet er die Varianten und steht deshalb so sichtbar wie der Name: in der Liste mit ihm im fetten roten Link, auf der Produktseite in der Schrift der Überschrift – Plan Phase 4, F20, Dezember 2026; im Katalogformat heißt der Schlüssel weiter `beschreibung`, der Import nimmt auch `bemerkung` –, Artikelnummer, Norm, Materialart, Prüfintervall, Lebensdauer) mit Dublettenprüfung auf Hersteller + Modell + Artikelnummer (Schreibweise egal, „-“ als Artikelnummer zählt als keine); jede Artikelnummer gibt es zudem je Hersteller nur einmal – bei einem anderen Hersteller ist sie ein anderes Produkt (seit dem 22.10.2026; vorher katalogweit: echte Herstellernummern wie P53 kollidieren zwischen Herstellern). Lebensdauer: Pflicht bei textil, verboten bei Metall, bei „sonstiges“ nur mit Fundstelle der Herstellerangabe. Produktbild über die vorhandene Bildverarbeitung, Herstellerdokumente (PDF/Bild oder Link) mit Version, Gültigkeitsbeginn, neuer Version, Zurückziehen und Umbenennen – ein Protokoll verweist später auf die am Prüftag gültige. Eine Dokumentdatei liegt **einmal je Inhalt** unter `media/material/dok/<SHA-256>.<Endung>` und gehört allen Dokumenten mit diesem Inhalt (Varianten, dieselbe Anleitung an vielen Produkten, Katalogimport); gelöscht wird sie erst, wenn kein Dokument sie mehr nennt – ein Dokument aus einem festgeschriebenen Protokoll nie (Schritt 18, 22.10.2026). Allgemeine Dokumente (Pflegehinweise, Anleitungen) hängen an einer Kategorie und gelten für alle Produkte darin und darunter. Listen mit eigener Herstellerspalte, sortierbar per Klick auf den Spaltenkopf (je Kopf ein Sortierknopf; legt eine schmale Tabelle Spalten zusammen – 601 bis 820 px Inhaltsbreite, mit Spalte „Kategorie“ bis 979 px –, steht die zusammengelegte Angabe als Text im Kopf, und „Sortieren nach“ über der Tabelle sortiert nach ihr; so in allen Artikellisten, im Katalog und im Prüfdurchgang, seit Dezember 2026 – Plan Phase 2, F6); links der Kategorienbaum als Navigation (unter 1024 px als Schublade; „☰“ dafür steht in der Katalogliste links in der Suchzeile, die beim Scrollen oben stehen bleibt – Wunsch vom 26.10.2026; nach der Wahl einer Kategorie aus der Schublade steht die Liste oben, die Dokumente der Kategorie sind dort zugeklappt, „Löschen“ steht unter „Bearbeiten“; zurück von einer Produktseite kommt die Liste an derselben Stelle wieder, mit Suche, Sortierung und allem Nachgeladenen). Suche serverseitig mit Trigramm-Index und Seiten. Pflegen darf nur die Material-Verwaltung. Ein Produkt bleibt auch mit Artikeln bearbeitbar; jede Änderung steht im Produktjournal, im Journal der Artikel („Produkt geändert“) und – seit dem 24.10.2026 – im Lebenslauf der Artikel (Stammdaten, Bild, Bestandteil-Liste seit dem Anlegen des Artikels; Rückrufe stehen dort in ihrem eigenen Abschnitt). Löschen lässt sich ein Produkt nur ohne Artikel und nur, solange keine Prüfung nach einem seiner Prüfformulare steht (seit 04.11.2026 – auch an Artikeln eines Produkts, das sein Formular übernimmt; sonst bietet die Produktseite „Löschen“ nicht an und die Schnittstelle antwortet „Das Prüfformular dieses Produkts wurde schon für Prüfungen benutzt – es bleibt im Katalog.“), seine Materialart mit Artikeln nicht ändern. **DEMO im Katalog** (Regel des Katalog-Exports, seit 04.11.2026 auch für die Übung der Einführung und „Formular übernehmen“, `katalog.demo_kategorien`/`produkt_ist_demo`/`formular_ist_demo`): DEMO ist eine Kategorie mit DEMO-Kennzeichen samt ihrem ganzen Teilbaum, ein Produkt mit Kennzeichen oder in einer solchen Kategorie, ein Formular mit Kennzeichen oder an einem solchen Ziel – auch wenn die Oberfläche Produkt oder Formular darin ohne Kennzeichen angelegt hat. Fehlt beim Anlegen eines Artikels ein Produkt, meldet der Materialwart es mit Links, Fotos und Bemerkung; die Material-Verwaltung bekommt eine Mail (gibt es keine außer der Plattform-Verwaltung, diese), legt es an (oder ordnet ein vorhandenes zu) oder lehnt mit Begründung ab, und der Melder bekommt Bescheid. Eine Meldung sehen nur die Material-Verwaltung, der Melder und wer ihren Ordner sieht; die Mail nennt nur die Gliederung.
- **Prüfformulare – Formular-Pool je Kategorie** (seit 04.11.2026, **Schema 38**; ersetzt „generisch je Kategorie,
  spezifisch je Produkt, Formular eines anderen Produkts übernehmen“ aus Schema 35/36): Jedes Prüfformular steht im **Pool
  genau einer Kategorie** (seine Heimat), versioniert wie bisher – höchstens eine Version aktiv, eine benutzte Version
  wird nie mehr geändert, Änderungen über „Neue Version“. Es gilt als **Standard** einer Kategorie (auch in
  Unterkategorien ohne eigenen Standard; eine Unterkategorie darf einen Standard aus dem Pool darüber haben) oder ist
  einem **Produkt zugewiesen** (geht dem Standard vor und bleibt, auch wenn sich der Standard ändert). Eine neue aktive
  Version gilt sofort überall, laufende Prüfungen behalten ihre. Zuweisen lässt sich ein Formular nur im Teilbaum seiner
  Heimat (Produkte und Kategorien dort; Trigger als Netz), nur mit aktiver Version – ohne ist „Zuweisen“ auf der
  Formularseite („Gilt für“) und je Zeile der Seite „Prüfformulare“ ausgegraut, der Grund „Erst aktivieren – dann
  zuweisen.“ steht sichtbar darüber und daneben ein grauer Knopf „Aktivieren“ (wie im Kopf der Formularseite, wartet
  dort auf das letzte automatische Speichern; in der Zeile die neueste Version), danach ist „Zuweisen“ frei (seit
  08.11.2026); deaktivieren und löschen geht erst,
  wenn es nirgends mehr zugewiesen ist. Ein Formular mit Prüfpunkt „Länge (m)“ nur an Produkte mit Artikellänge. Ohne
  Zuweisung und ohne Standard (auch oben) ist ein Artikel nicht prüfbar – Produkt- und Kategorieseite warnen.
  **Seite „Prüfformulare“** (`/materialablage/katalog/formulare`, eigener Reiter rechts neben „Katalog“ – seit dem
  05.11.2026 statt des Knopfs im Katalogkopf, markiert auch auf den Formularseiten; **nur die Material-Verwaltung**
  sieht Seite und Reiter; am Telefon rollen die fünf Reiter seitlich in ihrer Zeile – seit Dezember 2026, Plan Phase 4, F18):
  der ganze Kategorienbaum, je Kategorie die Formulare ihres Pools in je einer Zeile mit Titel, Version, Status,
  „Zuweisen“ und wofür sie gelten: „Standard für alle Produkte der Kategorie ohne eigenes Formular (n)“ (n aus
  `standard_n` der Schnittstelle), „Standard für „X““ bei Unterkategorien, „zugewiesen: …“ und nur dann „gilt für n
  Produkte“ (aufklappbar), sonst „nicht zugewiesen“ (Plan Phase 5d, F16/F36 – vorher stand der Titel des Standards
  zusätzlich im Kopf, und „gilt für kein Produkt“ las sich, als gelte er für nichts); im Kopf der Kategorie steht ein
  Standard nur noch, wenn er nicht aus ihrer Liste kommt („geerbt von …“, aus dem Pool einer Oberkategorie, „kein
  Standard“). Suche nach Formular,
  Kategorie oder Produkt (blendet nur aus), „+ Prüfformular anlegen“ (Kategorie, Titel – Pflicht –, optional „Prüfpunkte
  übernehmen von …“) und je Zeile **„Zuweisen“**: ein Dialog mit Häkchen je Kategorie (als Standard) und je Produkt im
  Teilbaum der Heimat – je Zeile, was dort heute gilt („bisher: „X““ – ein Haken holt die Zuweisung hierher; „gilt über
  Standard …“), Längen-Konflikte ausgegraut mit Grund, Suche über den Produkten, über der Knopfzeile die Zahl der
  Änderungen; am Telefon über die ganze Fläche. Die **Formularseite** (für alle mit Modulzugang lesbar) zeigt „Gilt für“
  (Standard für, zugewiesen, insgesamt n Produkte) mit „Zuweisen“, im Menü „Kopie anlegen“ (neues Formular mit den
  Punkten dieser Version). **Produkt-, Kategorie- und Artikelseite** zeigen nur, welches Formular gilt („dem Produkt
  zugewiesen“ bzw. „Standard der Kategorie „X““, Link zur Version) – Knöpfe dafür gibt es dort nicht mehr. Wird ein
  Produkt in eine andere Kategorie oder eine Kategorie an eine andere Stelle verschoben und läge eine Zuweisung danach
  außerhalb des Pools ihres Formulars, wird sie gelöst – der Dialog sagt es vorher. Journal am Formular, am Produkt und
  an der Kategorie („Prüfformular zugewiesen“, „Zuweisung des Prüfformulars gelöst“, „Standard-Prüfformular gesetzt“, „Standard-Prüfformular gelöst“). Datenmodell:
  `mat_formular` (Heimat, uid), `mat_form` = Version mit `formular_id` (Kennungen aus der Zeit davor unverändert),
  `mat_formular_zuweisung` (Kategorie oder Produkt; je Ziel höchstens eine). Die Migration (Schema 38) legt je bisherigem
  Ziel ein Formular an und prüft, dass danach für jedes Produkt dieselbe Version gilt – sonst bricht sie ab und die
  Datenbank bleibt, wie sie war. Migration und Einzelheiten: `CHANGELOG-Material.md`, „Formular-Pool je Kategorie
  (Schema 38)“. Prüfpunkte mit Gruppe, Untergruppe, Art (Ja/Nein, Text, Datum, Zahl, Foto, Unterschrift, Länge), Pflicht und Sollwert. **Untergruppen** (seit 04.11.2026, **Schema 39**): eine Ebene unter der Gruppe (Gruppe › Untergruppe › Prüfpunkte), gemischt erlaubt – in einer Gruppe stehen zuerst die Punkte ohne Untergruppe, danach die Untergruppen als zusammenhängende Blöcke (der Server ordnet so, stabil; bestehende Formulare bleiben unverändert gültig). Gespeichert als Feld `untergruppe` je Punkt (leer = keine; eine Zeile, höchstens 80 Zeichen wie die Gruppe), kopiert in die Befundzeilen der Prüfung – festgeschriebene Protokolle bleiben, wie sie waren (Trigger `mat_result_untergruppe`). Im Editor eine Stufe tiefer als die Gruppe: „+ Untergruppe“ am Ende jeder Gruppe (ohne Untergruppen neben ihrem „+ Prüfpunkt“), eingezogene Zwischenzeile mit Namensfeld (volle Breite, bricht um), Griff ⠿ (zieht die Untergruppe samt Punkten innerhalb der Gruppe und in andere Gruppen, Einfügemarke, Esc) und Knopf „Untergruppe entfernen“ (mit Punkten nach Rückfrage samt Anzahl), darunter ihre Punkte eingezogen und ihr „+ Prüfpunkt“; Punkte zieht man hinein und heraus (über die untere Hälfte des Untergruppenkopfs an ihren Anfang, über die obere ans Ende des Abschnitts davor), „Nach oben/unten“ wechselt auch über Untergruppengrenzen, „In Gruppe verschieben“ nennt die Untergruppen eingerückt. Eine Untergruppe mit Punkten braucht beim Speichern einen Namen, gleiche Namen in einer Gruppe gehen nicht (Fehler am Feld); eine leere fällt beim Speichern weg. Nur-Lese-Ansicht, Prüfung (eigene Zwischenüberschrift unter der Gruppe, Karten eingezogen), festgeschriebene Prüfung („Gruppe › Untergruppe“ über dem Punkt) und Prüfprotokoll-PDF (Zwischenzeile in der Spalte „Prüfpunkt“, Punkte eingezogen) zeigen sie; neue Version, „Kopie anlegen“, Berichtigung, Katalog-Export/-Import (Format 3, Feld `untergruppe`; ältere Dateien ohne Feld → leer; eine andere Untergruppe gibt eine neue Version) und die Übung übernehmen sie. **Editor** (seit 04.11.2026): Jede Gruppe steht als eigene Zwischenzeile über ihren Punkten – der Name in voller Breite (bis 80 Zeichen, bricht um), Umbenennen gilt für alle Punkte darunter; Gruppen sind aufeinanderfolgende Punkte mit gleicher Gruppe, Punkte ohne Gruppe ein Block ohne Namen, zwei getrennte Blöcke gleichen Namens bleiben zwei. Je Punktzeile ein Griff ⠿ zum Ziehen (Maus und Finger, auch in eine andere Gruppe, am Rand rollt die Seite, Esc bricht ab) und ein Menü „⋯“ mit „Nach oben“/„Nach unten“ (über die Gruppengrenze als letzter bzw. erster Punkt der Nachbargruppe), „In Gruppe verschieben“ (Dialog mit den Gruppen und „Neue Gruppe“, der Punkt kommt ans Ende) und „Entfernen“ – so geht alles auch per Tastatur; je Gruppe der Knopf „Gruppe entfernen“ (mit Punkten nach Rückfrage samt Anzahl; „Gruppe nach oben“/„nach unten“ im Menü „⋯“ entfiel am 04.11.2026 auf Wunsch des Nutzers – Gruppen verschiebt nur der Griff, per Tastatur nicht). Ganze Gruppen lassen sich auch ziehen (seit 04.11.2026): Griff ⠿ vorn an der Gruppenzeile (nur bei mehr als einer Gruppe; Maus und Finger, am Rand rollt die Seite, Esc bricht ab) – der Block mit seinen Punkten bleibt beim Ziehen stehen, eine blaue Einfügemarke zeigt die Grenze zwischen zwei Gruppen, an die er kommt; nie mitten in eine Gruppe. „+ Prüfpunkt“ am Ende jeder Gruppe, unten „+ Gruppe“ (mit einem leeren Punkt); eine leere Gruppe steht mit Hinweis da und wird nicht gespeichert. **Automatisches Speichern** (seit 06.11.2026, Wunsch des Nutzers – kein Knopf „Speichern“ mehr): Jede Änderung geht über die unveränderte Schnittstelle an den Server – Getipptes (Titel, Gruppen- und Untergruppennamen, Punkttext, Sollwert) nach einer Sekunde Ruhe bzw. beim Verlassen des Felds, alles andere (Art, Soll, „optional“, Ziehen, Menü „⋯“, Anlegen, Entfernen) sofort; höchstens eine Anfrage ist unterwegs, was währenddessen dazukommt, geht danach als neuester Stand hinterher. Ein neuer Punkt ohne Text wird erst mit Text gespeichert. Der Stand steht im Kopf vor den Knöpfen (Live-Region wie im Editor der Strömipedia): „Ungespeichert“, „Speichert …“, „Gespeichert 13:02“, nach 10 s ohne Antwort „Noch nicht gespeichert – keine Antwort vom Server“. Was nicht geht (Titel fehlt, Untergruppe ohne Namen oder doppelt, eine Ablehnung des Servers wie „Prüfpunkt n …“, kein Netz), steht am Feld – ohne den Fokus zu nehmen – und im Stand als „Nicht gespeichert – <Grund>“; im Editor bleibt alles stehen, nach der Behebung speichert er weiter. Beim Verlassen der Seite geht Offenes noch los (keepalive mit CSRF); ließe es sich nicht speichern, fragt der Browser vorher. „Aktivieren“, „Deaktivieren“, „Neue Version“, „Kopie anlegen“ und „Zuweisen“ warten auf den letzten Speichervorgang. Ins **Journal** kommt höchstens ein Eintrag „geändert“ je Version und Bearbeiter in zehn Minuten: Liegt der letzte eigene Eintrag kürzer zurück, schreibt das Speichern keinen; danach nennt der nächste alles seit dem letzten Stand im Journal. Was noch fehlt, trägt der nächste Schritt an der Version im Namen des Bearbeiters nach – Speichern durch ein anderes Konto, Aktivieren, Deaktivieren, neue Version oder Kopie daraus, die erste Prüfung –, sodass das Journal dann den ganzen Stand nennt (ohne Schemaschritt). Benutzte Versionen bleiben unveränderlich wie bisher. Getipptes (Titel, Gruppennamen, Punkte) bleibt bei jedem Neuzeichnen stehen. Gespeichert wird unverändert die flache Liste mit `gruppe` (seit Schema 39 dazu `untergruppe`) je Punkt (`PUT /api/material/formulare/<id>`). Die Ansicht ohne Bearbeiten zeigt dieselben Zwischenzeilen. **„optional“ statt „Pflicht“** (seit 04.11.2026): Jeder Prüfpunkt ist Pflicht; im Editor setzt man das (normal leere) Häkchen „optional“ nur, wo ein Punkt entfallen darf (etwa Wartung oder Pflege) – gespeichert wird weiter `pflicht` je Punkt (Häkchen = nicht Pflicht), neue Punkte sind Pflicht; ohne Bearbeiten trägt nur ein optionaler Punkt die Marke „optional“ (die Prüfung zeigte schon nur „optional“, Prüfprotokoll und Katalogdatei bleiben). **Absätze im Prüfpunkt** (seit 04.11.2026): Enter fügt im Prüfpunkt einen Zeilenumbruch ein; der Server behält ihn (`\r\n` → `\n`, mehr als eine Leerzeile wird eine, Leerzeilen am Rand fallen weg, je Zeile wie bisher ohne Steuerzeichen und doppelte Leerzeichen; einzeilige Punkte unverändert; höchstens 1000 Zeichen); Formularansicht, Prüfung, Prüfprotokoll-PDF, neue Version und Katalog-Export/-Import übernehmen ihn, Meldungen nennen den Punkt in einer Zeile. Die Markierung „kritisch“ (ein Mangel an diesem Punkt schloss „einsatzbereit“ aus) ist seit dem 03.11.2026 ganz entfernt: kein Häkchen im Formular-Editor, keine Marke in Prüfung und Protokoll, keine Sperre – bei jedem Mangel wählt der Prüfer das Ergebnis selbst. Die Spalte `is_critical` an den Prüfpunkten ist seit Schritt 37 (Aufräumen) entfernt; ein Feld `kritisch` in Formular-Anfragen und Katalogdateien wird ohne Prüfung übergangen, neue Punkte tragen es nicht. **Artikellänge** (seit 22.10.2026): Trägt eine Kategorie das Häkchen „Artikel haben eine Länge“ (es gilt auch für ihre Unterkategorien – etwa Seile und Meterware), bekommen Artikel ihrer Produkte das Feld „Länge (m)“ (eine Nachkommastelle, Komma oder Punkt, Anzeige „57,5 m“ im Steckbrief, in Listen, im Lebenslauf, in „Meine PSA“ und als CSV-Spalte „Länge (m)“; der Bestandsimport liest eine Spalte „Länge“ in Metern – „Länge (cm)“, andere Einheiten und „1.200“ nur als Hinweis und Bemerkung), und ein Prüfpunkt der Art „Länge“ (höchstens einer je Formular) ist in der Prüfung mit der Artikellänge vorbelegt – trägt der Prüfer einen anderen Wert ein, übernimmt das Festschreiben ihn in den Artikel (Journal „Länge geändert“, Protokoll „57,5 m → 55,0 m“). Hat jemand die Länge während der Prüfung geändert, fragt das Festschreiben nach (der Punkt zeigt die neue Länge).
- **Bestand**: Ordnerbaum, oben die Gliederungen, darunter frei verschachtelt Standorte, Fahrzeuge, Sets; hinter jedem Ordner sein Bestand und die Zahlen je Status (erklärt im „i“ an der Überschrift, jede Zahl mit title) – am Telefon nur „überfällig“ und ohne Marken, die unter den Namen rutschen (Ordnerart, „DEMO“ nur am obersten DEMO-Ordner; Gerätetest 01.11.2026). Hat ein Ordner ein Foto, steht es auf seiner Seite links neben Name und Knopfzeile – 96 px, am Telefon 64 px mit der Knopfzeile darunter; Klick oder Tippen zeigt es groß (Wunsch des Nutzers vom 02.11.2026). Jede Gliederung bekommt die Systemordner „Gesperrt“ und „Ausgesondert“ (nicht umbenennbar, verschiebbar, löschbar; nichts kommt von Hand hinein). Artikel bekommen eine plattformweit eineindeutige Inventarnummer (`M-000001`) und – ohne Herstellernummer – eine eindeutige Seriennummer (`STR-000001`, dieselbe Zahl wie die Inventarnummer); beide werden nie wieder vergeben. **„Durch Systemnummer ersetzen“** (seit 08.11.2026): Ein Kästchen unter der Seriennummer gibt dem Artikel statt der Herstellernummer diese STR-Nummer (`serial_generated` 1) – im Dialog „Bearbeiten“ bis zur ersten Prüfung (nur der Materialwart, mit Rückfrage beim Speichern, Journal mit alter und neuer Nummer), danach als Wahl im Änderungsantrag: Der Antrag nennt die Nummer schon („… (vom System)“), sie wird erst mit der Bestätigung die Seriennummer – mit den Folgen jeder Seriennummernänderung (Rückruf-Hinweise, „vormals …“ im Sammelprotokoll, Trigger). Die Nummer hängt an der Inventarnummer, geht also nie an einen anderen Artikel, auch wenn er sie später wieder gegen eine Herstellernummer tauscht; einen Zähler verbraucht sie nicht. Hat der Artikel schon eine vom System, fehlt das Kästchen. Lebensende (bei Produkten mit Lebensdauer: textil und seit Schema 41 „sonstiges“ mit Lebensdauer) = das früheste aus der Rechnung nach Nutzung und Herstellung (Monat genügt) + Lebensdauer – siehe „Lebensdauer nach Nutzung“; es lässt sich vorziehen – vor der ersten Prüfung direkt (nur nach vorn – zurück erst nach der ersten Prüfung per Antrag), danach per Antrag, der ein vorgezogenes Lebensende auch wieder nach hinten setzen darf, höchstens bis zur Rechnung (genau die Rechnung: nicht mehr von Hand gesetzt, Schritt 24). **Die Stammdaten stehen seit der ersten abgeschlossenen Prüfung fest** (ein Entwurf zählt nicht) – sie stehen im Prüfprotokoll: Produkt, Seriennummer (auch eine STR-Nummer), Herstellung, Kauf, Erstgebrauch, Lebensende (auch vorziehen und zurücksetzen) und das Prüfintervall am Artikel (Wunsch vom 24.10.2026; vorher nur Seriennummer und Herstellung). Direkt ändern Materialwart **und Prüfer** danach nur noch Bemerkung, Länge und die nächste Prüfung (vorziehen) – Prüfer bekommen dafür „Bearbeiten“ mit genau diesen drei Feldern (vor und nach der ersten Prüfung; „Nächste Prüfung“ erst nach ihr – vorher steht „Eingangsprüfung ausstehend“, auch für den Materialwart). **Das Produkt** ändert der Materialwart bis zur ersten Prüfung im Dialog „Bearbeiten“ (Feld „Produkt“ ganz oben mit „anderes Produkt“ und der Produktsuche; ein Hinweis sagt, was der Wechsel nachzieht – Lebensende aus der Lebensdauer des neuen Produkts oder weg, die Länge fällt weg, wenn die Kategorie keine vorsieht, ein kürzeres Prüfintervall rückt die nächste Prüfung vor, Rückrufe gelten nach dem neuen Produkt; Durchgang und Zuordnung bleiben), danach per Antrag; nie mit offener Prüfung oder über die DEMO-Grenze. Nach der ersten Prüfung zeigt der Dialog „Artikel … bearbeiten“ alle freigabepflichtigen Felder oben schreibgeschützt („Seit der ersten Prüfung fest – Teil des Prüfnachweises.“); der Server lehnt eine Änderung mit 409 ab, Datenbank-Trigger fangen den Rest. Ein leeres Feld nachtragen geht dann ebenfalls nur per Antrag (auch das Herstelldatum bei Metall); **entfernen lässt sich ein Herstelldatum nach der ersten Prüfung nie**, auch nicht per Antrag. **Änderungsanträge**: Materialwart oder Prüfer beantragen mit Begründung („Änderung beantragen“ in den Stammdaten oder im Dialog „Bearbeiten“) – alle Felder, die sich ändern sollen, in **einem** Antrag (mit Antrag-Nr.; vorbelegt mit den heutigen Werten, auch „anderes Produkt“ mit seinen Folgen); je Artikel ein offener Antrag. **Vor der ersten Prüfung** (seit dem 29.11.2026, Wunsch des Nutzers „Änderungsantrag soll auch vor der ersten Prüfung durch Prüfer beantragt werden können“) beantragt der Prüfer ebenso – dieselben Felder und Regeln, dieselben Entscheider; im Dialog „Bearbeiten“ steht dann „Diese Stammdaten ändert der Materialwart – stimmt etwas nicht, beantrage die Änderung.“, die Mail nennt „der Artikel ist noch nicht geprüft“. Der Materialwart ändert vor der ersten Prüfung weiter direkt (für ihn kein Antrag, `antrag.nur_per_antrag`); hat er inzwischen direkt geändert, lässt sich der Antrag nur noch ablehnen. **Entscheiden die Materialwarte des Ordners** – wer eine eigene gültige Freigabe „verwalten“ an der Heimat des Artikels oder darüber hat, auch aus einer anderen Gliederung, auch für den eigenen Antrag; die Material-Verwaltung nur mit so einer Freigabe. Die Liste steht unter **Bestand → „Änderungsanträge“** (Knopf mit Blase: offene, die man entscheidet, ab 100 „99+“; Filter offen | erledigt | alle; die alte Adresse unter Katalog → Meldungen leitet dorthin weiter, „Produktmeldungen“ zeigt nur noch gemeldete fehlende Produkte); jeder sieht dort seine eigenen und die, die er entscheidet, die Übersicht nennt die Zahl, die Artikelseite führt Zuständige mit „Entscheiden“ hin. Bestätigt oder abgelehnt (nur mit Begründung) wird der ganze Antrag; beim Bestätigen prüft der Server den ganzen neuen Stand noch einmal (Herstellung nicht nach Kauf, Seriennummer je Produkt eindeutig …) und verlangt, dass der Artikel noch die alten Werte trägt – sonst nur ablehnen. Danach steht alles sofort am Artikel; Journal und Lebenslauf zeigen einen Eintrag mit alten und neuen Werten, Antragsteller, Bestätiger und Begründung (wer den Artikel nur liest, sieht dort nur Felder, Werte und Zeitpunkt); festgeschriebene Protokolle behalten die alten Werte, ein später festgeschriebenes Sammelprotokoll nennt „vormals … (Änderungsantrag Nr. …)“ bei Seriennummer und Produkt. Fiele der Artikel mit neuer Seriennummer oder anderem Produkt aus einem laufenden Rückruf (oder käme hinein), sagen es Antragsdialog, Karte und Rückfrage, das Journal vermerkt es. Ebenso, wenn ein laufender Rückruf ihn danach weiter trifft und für ihn durch eine Prüfung schon erledigt war: Nach dem Antrag zählt nur eine neue Prüfung, der Rückruf gilt dann wieder als offen – auch bei einem reinen Tippfehler in der Seriennummer (Liste nach dem Merge). Einen offenen Antrag **zieht der Antragsteller selbst zurück** (Rückfrage; Stand „zurückgezogen“, keine Mail). Mails an die zuständigen Materialwarte (ohne den Antragsteller; gibt es gar keinen, an die Material-Verwaltung mit dem Hinweis auf die Freigabe) und an den Antragsteller (nur, solange er den Artikel liest); verliert ein Ordner mit offenem Antrag später seinen letzten Materialwart – Freigabe entzogen, abgelaufen, Konto deaktiviert oder gelöscht, Ordner verschoben –, bekommt die Material-Verwaltung einmal je Wegfall eine Mail mit Ordner und Zahl der Anträge (Schema 29); bei DEMO, auf dev und ohne Mailserver ins Log. Die Trigger lassen nur genau die Änderungen eines bestätigten Antrags zu, und die nur einmal; weitere (Schritt 16) verhindern die Umwege, einen geprüften Artikel zu ersetzen, umzunummerieren, zu löschen oder die Materialart seines Produkts zu ändern. Anträge sind nach der Entscheidung oder dem Zurückziehen unveränderlich und unlöschbar (Trigger, Schritte 17 und 23). Mehrfachauswahl zum Verschieben, Journal mit Vorher/Nachher je Feld an Produkt, Artikel und Ordner. Links steht der Ordnerbaum als Navigation (eigene Ebene markiert; Klappzeichen wie im Seitenbaum der Strömipedia – ein gezeichneter Winkel, nach rechts zu, nach unten offen –, jede Unterebene eingerückt mit Führungslinie; im Katalog ebenso der Kategorienbaum); unter 1024 px Breite klappt er als Schublade hinter „☰ Ordner“ auf (ihr Kopf mit „✕“ bleibt beim Rollen oben stehen), von 1024 bis 1199 px steht er als schmalere Leiste daneben (260 px, seit Dezember 2026 statt 240 px – Plan Phase 2, F3; darüber 280 px). Lange Ordnernamen brechen um (an Wortgrenzen, nach Silben, notfalls im Wort), auch am Finger – kein „…“ mehr. **Artikelliste des Ordners** (Wünsche vom 25.10.2026; seit 05.11.2026 der ganze Zweig): Ein Ordner zeigt seine eigenen Artikel und die aller Unterordner, die das Konto sieht – zuerst die direkt darin, dann je Unterordner eine Überschrift mit dem Pfad relativ zum Ordner („Zentrallager / Regal 3“, Link auf den Unterordner, mit Zahl) in der Reihenfolge des Baums; leere Unterordner erscheinen nicht, „Gesperrt“ steht als eigene Gruppe da, „Ausgesondert“ nur mit dem Statusfilter „ausgesondert“ (auf seiner eigenen Seite immer). Je Gruppe stehen die ersten 50, darunter „Weitere n anzeigen“ (lädt die nächsten nach); die Spaltenköpfe sortieren innerhalb jeder Gruppe; die Mehrfachauswahl geht über alle Gruppen („alle auswählen“ und das Häkchen einer Überschrift nehmen die angezeigten Artikel). Ein Ordner ohne Unterordner sieht aus wie bisher. Die Liste „Unterordner“ über den Artikeln steht seit dem 04.12.2026 nur noch für Konten ohne Ordnerleiste da (Wunsch des Nutzers: die Leiste zeigt sie schon – der geöffnete Ordner ist dort immer aufgeklappt, am Telefon hinter „☰ Ordner“). Vorn die Spalte „Kategorie“ (sortierbar; bis 899 px Inhaltsbreite enge Tabelle, zwischen 900 und 979 px klein über dem Hersteller, als Karte klein über Hersteller und Produkt – so rollt die Liste nie seitwärts), die Filter stehen im **Filtermenü unter dem Baum** – Status (dazu „Aussonderung empfohlen“, wo es so einen Artikel gibt – meist in „Gesperrt“), Kategorie (bei gleichem Namen mit Pfad) und „Zugeordnet an“ (nur mit Grundrecht; zur Wahl stehen alle Personen mit Zuordnungen im Zweig; ohne Zahlen), verknüpft mit „und“ und gültig für den ganzen Zweig; Status und Kategorie zeigen je Eintrag die Zahl im ganzen Zweig mit den übrigen Filtern (Status dazu „ausgesondert“, wo es solche gibt); über der Liste „Gefiltert: … – Filter zurücksetzen“. Als Schublade öffnet der Knopf „Filter (n)“ über der Liste sie gleich bei den Filtern, nach einer Wahl schließt sie. Die Artikelseite zeigt die Norm des Produkts in einer eigenen Zeile der Stammdaten.
- **Prüfintervall**: Herstellerseite (Produkt, sonst Kategorie) und Organisation (Artikel, sonst nächster Ordner bis zur Gliederung) – es gilt das kürzere. Ein Ordner kann verschärfen, nicht verlängern. Wird das wirksame Intervall kürzer, ziehen Fälligkeiten hinter „letzte Prüfung + Intervall“ (ohne Prüfung „heute + Intervall“) auf diese Grenze vor – liegt sie schon zurück, ist der Artikel überfällig (mit Journaleintrag).
- **Status** wird nie gespeichert, sondern abgeleitet: neu (noch keine Prüfung – die Eingangsprüfung steht aus), einsatzbereit, bald fällig (Einstellung `MATERIAL_BALD_FAELLIG_TAGE`, Vorgabe 30), überfällig, gesperrt, Lebensdauer erreicht, ausgesondert. Die **Übersicht** zeigt oben Kacheln je Status mit Artikeln (dazu „Artikel im Bestand“; Status mit 0 stehen seit Dezember 2026 als eine ruhige Zeile darunter, „0 Artikel: gesperrt · Lebensdauer erreicht“, ohne Links – Plan Phase 2, F5; am Telefon – Platz unter 570 px – statt der Kacheln eine Liste „Zahl + Wort“ in zwei Spalten, nur Status mit Artikeln, das Dringende zuerst: überfällig, gesperrt, Lebensdauer erreicht, neu, bald fällig, einsatzbereit, zuletzt der Bestand; dieselben Links wie die Kacheln, ohne die Zeile der Nullen – Plan Phase 5c, F4), darunter die laufenden Prüfdurchgänge (nur, wenn einer läuft), dann **„Als Nächstes zu prüfen“** (die ersten zehn gesperrten und fälligen Artikel nach Dringlichkeit: gesperrt ›
überfällig › Lebensdauer erreicht › bald fällig › neu, in jeder Gruppe nach Fälligkeit, dann Inventarnummer – Maßnahmenplan
08.12.2026, Phase 3, F25; „Alle n anzeigen →“ zählt die gesperrten mit) und danach die Fälligkeiten je Ordner (ab 1500 px Inhaltsbreite beide nebeneinander, die Liste links; Gliederungen mit ihren Unterordnern eingerückt, seit dem 11.11.2026 beim Laden zugeklappt – zuerst stehen nur die Gliederungen da, ▸ zeigt die Ordner darunter; ein grauer Oberordner ohne eigene Freigabe bleibt offen –; Spalten: Bestand, überfällig, neu, bald fällig, gesperrt, Lebensdauer erreicht, nächste Fälligkeit; jede Zahl öffnet die gefilterte Liste und springt zu ihr, der gewählte Filter ist als gedrückt markiert); laufende Rückrufe und Mängel stehen als Kästen darüber. Gesperrte und Ausgesonderte zählen bei ihrer Gliederung; „fällig“ umfasst auch „Lebensdauer erreicht“. **Gliederung ausblenden** (seit 10.11.2026, **Schema 40**): Eine Gliederung der obersten Ebene, die keine echte ist (etwa „Private PSA“), nimmt heraus, wer sie verwaltet – Ordner → **Bearbeiten** → „Ordner bearbeiten“ → Reiter „Ordner“ → „Nicht in „Fälligkeiten je Ordner“ anzeigen“ (steht im Journal). Sie fehlt dann samt ihrem Zweig in der Tabelle, darunter steht „Nicht gezeigt: …“ mit Link auf den Ordner (ohne Link, wenn das Konto nur einen Ordner darin sieht), damit dort Fälliges nicht unbemerkt bleibt. Ordnerleiste, Bestand, Kacheln, „Als Nächstes zu prüfen“, Erinnerungen und alle übrigen Zahlen zählen sie weiter mit. Das Häkchen gibt es nur an Gliederungen der obersten Ebene (der Server lehnt es darunter mit 400 ab); wer eine solche Gliederung unter eine andere verschiebt, setzt es zurück (mit Journal).
- **Prüfung** (nur Prüfer mit Urkundennummer und Prüffreigabe für den Ordner): jederzeit aus der Artikelansicht startbar, die erste ist immer die Eingangsprüfung. Formular = die aktive Version des dem Produkt zugewiesenen Formulars, sonst die des Standards seiner Kategorie (oder der nächsten Oberkategorie mit einem; Formular-Pool, Schema 38) – eine Stelle (`katalog.formular_fuer_produkt`) für Prüfung, Produkt- und Artikelseite; das Protokoll nennt „„Titel“, Version n (Prüfformular der Kategorie „Heimat“)“; jeder Befund ist mit „in Ordnung“ vorbelegt, Ja/Nein-Punkte mit ihrem Sollwert. Fürs Telefon gebaut: große Umschalter je Prüfpunkt (mit der Tastatur je Punkt ein Tab-Stopp, Pfeiltasten wählen; Sprunglink „Zum Abschluss“), Kamera-Knopf, feste Leiste unten mit Ergebnis und „Festschreiben“ – höchstens rund ein Fünftel der Höhe, beim Scrollen eingeklappt auf eine Zeile (was noch fehlt bzw. das gewählte Ergebnis und „Zum Abschluss“), voll am Ende des Formulars (Gerätetest 01.11.2026); ein Tipp auf das ausgegraute „Festschreiben“ hebt den Grund hervor und führt zum fehlenden Schritt (Ergebnis, im Dialog der erste nicht abgehakte gemeldete Mangel); Grund bzw. „Nächste Prüfung“ fragt der Dialog „Prüfung festschreiben“ (seit UI/UX vor dem Merge); jede Eingabe wird sofort gespeichert – seit dem 06.12.2026 (**Schema 42**, Plan Phase 5d, F30) auch das gewählte Ergebnis, der Grund und die „Nächste Prüfung“: als Felder des Entwurfs am Server (`PUT /api/material/pruefungen/<id>` mit `ergebnis`, `grund`, `next_due_on`; nur der Prüfer des Entwurfs, nie an einer festgeschriebenen Prüfung – Trigger `mat_inspection_entwurf_fest`), sie überstehen Neuladen, Gerätewechsel und geschlossene Tabs; „Festschreiben“ nimmt den Stand am Server (die Anfrage nennt sie nicht mehr; nennt sie sie, gilt die Anfrage) und leert die Entwurfsspalten. Am Telefon (Inhalt bis 600 px) stehen Formular, Prüfer, Urkundennummer, Beginn und Durchgang zugeklappt unter „Angaben zur Prüfung“; „nicht zutreffend“ heißt nur dort „n. z.“ (erklärt im „i“ an „Prüfpunkte“). Scheitert „Festschreiben“ an einem Mangel ohne Foto, steht der Fokus auf „Foto“ dieses Punkts (Plan Phase 5d, F27/F29/F31). Seit Phase 6 (Dezember 2026) nennt die eingeklappte Leiste auch den Speicherstand („Wird gespeichert …“, „Gespeichert 14:41“, „Noch nicht gespeichert“; F9 – er zählt auch Befund, Foto und Unterschrift der Prüfpunkte mit; der Satz „Alles ist gespeichert …“ steht weiter am Formularende), und „Festschreiben“ ist auch mit gewähltem Ergebnis ausgegraut, solange ein Pflichtpunkt ohne Befund oder ein Mangel ohne Foto oder Bemerkung ist – ein Klick nennt weiter die Punkte und führt zum ersten (F33). An jeder Gruppen- und Untergruppenüberschrift setzt der Knopf **„n. z.“** (seit 05.11.2026; Name für Bildschirmleser „<Gruppe>: alle Punkte nicht zutreffend“) alle Punkte darunter – bei einer Gruppe samt Untergruppen – auf „nicht zutreffend“, je Punkt über dieselbe Schnittstelle wie ein Tipp auf „n. z.“ (gleichzeitig; 30 Punkte rund 0,2 s am Server); nachgefragt wird nur, wenn schon ein Mangel, ein Foto, eine Bemerkung oder eine Unterschrift betroffen ist (mit Anzahl; Fotos und Bemerkungen bleiben am Punkt), sonst Toast mit Anzahl; zurück geht es je Punkt; optionale Antwortpunkte (unten) bleiben, wie sie sind. Stehen alle übrigen Punkte einer Gruppe bzw. Untergruppe auf „n. z.“, ist sie **zugeklappt** (aus den Befunden abgeleitet, nach dem Neuladen ebenso): an der Überschrift allein die graue Marke „nicht zutreffend“, rechtsbündig; ein Klick auf die Marke hebt es auf (die Punkte wieder auf ihre Vorbelegung – Ja/Nein der Sollwert, sonst „in Ordnung“ ohne neuen Wert; bis 05.11.2026 ein eigener Knopf „n. z. aufheben“) – nur so klappt ein solcher Block wieder auf (bis 09.11.2026 daneben „n Punkte zeigen“); klappt ein Block unter dem Fokus zu, steht der Fokus auf seiner Überschrift (nicht auf der Marke, ein zweites Enter hebt nichts auf), Bildschirmleser hören dort „nicht zutreffend, n Punkte ausgeblendet“; Untergruppen klappen mit ihrer Gruppe; Festschreiben und Protokoll unverändert (die Punkte stehen als „nicht zutreffend“ darin). Die Knöpfe der Köpfe stehen rechtsbündig (reicht der Platz neben dem Namen nicht, in einer eigenen Zeile darunter), vor jeder Gruppe außer der ersten ein neutraler Trenner (`--linie`), vor Untergruppen keiner (seit 05.11.2026). **Optionale Punkte der Arten Ja/Nein, Text, Zahl und Datum** (seit 05.11.2026) nehmen nur ihre Antwort auf: kein „in Ordnung/Mangel/n. z.“, keine Bemerkung, kein Foto – „Nein“ gegen das Soll ist kein Mangel; der Server speichert den Befund „in Ordnung“ und lehnt Mangel, „n. z.“, eine neue Bemerkung und ein Foto ab, das Prüfprotokoll nennt als Befund „optional“ und im Wert die Antwort; was ein älterer Entwurf dort noch als Mangel oder „n. z.“ trägt, gleicht das Festschreiben an (festgeschriebene Prüfungen bleiben, wie sie sind); optionale Foto-, Unterschrifts- und Längenpunkte bleiben wie bisher. Jeder Mangel braucht ein Foto und eine Bemerkung; bei einem Mangel wählt der Prüfer das Ergebnis selbst (seit 03.11.2026 ohne Sperre durch „kritische“ Punkte), nur ein erreichtes Lebensende schließt „einsatzbereit“ aus; die nächste Fälligkeit (Prüftag + Intervall) lässt sich nur vorziehen. Anhänge (Prüfkarte, Bericht) als PDF oder Foto; mehrere Fotos eines Scans werden ein PDF. Der offene Entwurf reserviert den Artikel: andere sehen „in Prüfung bei …“, eine liegen gebliebene Reservierung hebt der Materialwart auf. Abschließen heißt **Festschreiben**: Es braucht die im Profil hinterlegte Unterschrift und erzeugt das Prüfprotokoll als PDF (siehe „Nachweis“); danach ist die Prüfung unveränderlich. Unterschriftsfelder eines Formulars füllt man auf dem Signatur-Pad.
- **Sperren und Aussondern**: „instandsetzen“ sperrt und verschiebt nach „Gesperrt“ der Gliederung (Herkunft gemerkt); zurück bringt nur eine Freiprüfung mit „einsatzbereit“. Ohne Prüfung sperrt ein Prüfer (seit 01.11.2026) nur noch auf zwei Wegen mit festem Grund: **„Verlust melden“** im Menü „Mehr“ der Artikelseite (Grund „Verlust“, „Was ist passiert?“ freiwillig; der Artikel ist gesperrt und zählt als verloren – taucht er wieder auf, bringt ihn nur eine Freiprüfung zurück) und **„Sperren (Rückruf)“** im Rückruf-Banner (Dialog „M-… wegen Rückruf sperren“, Knopf „Wegen Rückruf sperren“). Beschädigung und Sturzbelastung meldet man über **„Mangel melden“** (Beschreibung, Fotos, Mail an die Verwalter); der Server lehnt die früheren Sperrgründe „sturz“ und „beschaedigung“ mit Klartext ab, ältere Sperren mit diesen Gründen bleiben in Anzeige, Lebenslauf, Journal und Jahresbericht unverändert lesbar. **Prüfer sondern nicht aus** (Wunsch vom 25.10.2026, Schema 28): Ihr Ergebnis „aussondern empfohlen“ sperrt wie „instandsetzen“; die Empfehlung steht im Prüfprotokoll, am Artikel (Hinweis und Marke „Aussonderung empfohlen“, auch in der Liste „Gesperrt“) und im Dialog „Aussondern“; die Übersicht nennt Materialwarten (und der Material-Verwaltung) die Zahl der Artikel mit Empfehlung, die sie aussondern dürfen, mit Link auf „Gesperrt“ mit gesetztem Filter „Aussonderung empfohlen“. **Aussondern darf nur der Materialwart** (Recht „verwalten“) – und nur, wenn die letzte Prüfung des gesperrten Artikels „instandsetzen“ oder „aussondern empfohlen“ ergab; nach einer Sperre wegen Rückruf (früher auch Sturz oder Beschädigung) oder einer Mangelmeldung also erst nach einer Prüfung, nach „Verlust“ sofort (Grund „Verlust“ vorbelegt). Sonst ist „Aussondern“ ausgegraut und sagt, was fehlt. Jede Aussonderung ist ein eigener Vorgang mit Grund und Datum und eigenem, festgeschriebenem Aussonderungsprotokoll (mit seiner Unterschrift); der Artikel wandert nach „Ausgesondert“ und zählt nirgends mehr als Bestand – er gehört aber weiter zu seinem Herkunftsordner, dessen Verwalter ihn und sein Aussonderungsprotokoll weiter sehen. Prüfungen vor dem 25.10.2026 mit dem Ergebnis „aussondern“ (das damals zugleich aussonderte) heißen jetzt „aussondern (ausgesondert)“.
- **Prüfdurchgang** (Materialwart oder Prüfer eröffnet ihn für einen Ordner): alle Artikel darin und darunter auf einer gemeinsamen Liste (offen, in Prüfung bei …, erledigt, mit Grund ausgenommen) – beim Öffnen mit dem Filter „offen“, solange es Offenes gibt; darüber ein Suchfeld nach Nummer oder Name (Inventar-, Serien-, Herstellernummer, Hersteller, Modell, Kategorie; blendet nur aus, die Liste bleibt vollständig) und am Telefon mit Chrome unter Android „QR-Code scannen“ (ein Foto des Etiketts; steht der Artikel im Durchgang, zeigt die Liste ihn – ohne diese Möglichkeit öffnet die Kamera-App den Artikel über seinen QR-Code direkt); die Zahlen stehen nur an den Filtern („offen (8)“, „in Prüfung (1)“ …), darüber eine Zustandszeile mit Balken und „7 von 16 fertig“ (seit Dezember 2026, Plan Phase 5c, F3 – vorher Zahlkacheln, ein Satz und eine Rechnung mit denselben Zahlen); der Grund über dem ausgegrauten „Durchgang abschließen“ zählt mit denselben Wörtern. Wie ein Durchgang abläuft, steht im „i“ an der Überschrift; „Durchgang abbrechen“ und „Durchgang abschließen“ stehen unter „Prüfdurchgang beenden“ am Ende der Seite, solange noch etwas offen oder in Prüfung ist, und im Kopf, sobald er sich abschließen lässt (F2 – am Telefon beginnt die erste Artikelkarte so im ersten Bild). Im schmalen Inhalt (bis 600 px) stehen Ordner, „eröffnet …“ und der Balken zugeklappt in der Zeile „Angaben zum Durchgang“ (zugeklappt mit „n von m fertig“) und die Filter in einer Zeile, die seitlich rollt – bei 360 × 780 px beginnt die erste Karte bei y = 569 statt 684 px und steht ganz im ersten Bild (Phase 6, F5). Je Artikel steht „Prüfen“ vorn (am Telefon über die Breite der Karte), „Ausnehmen“ als Textknopf daneben – steht „Ausnehmen“ allein (wer verwaltet, aber nicht prüft), als grauer Knopf (Phase 6, F26); das Wort des Stands („offen“, „in Prüfung“, „ausgenommen“) steht nur unter dem Filter „alle“ – unter einem Filter bleibt nur, was dazukommt (Ergebnis und Prüfer, „bei … seit …“, Grund), ohne solche Angaben fehlt die Spalte „Stand“ (Plan Phase 5d, F33). Ausnehmen und Einbeziehen bestätigt eine Meldung; mehrere Prüfer zugleich, jeder mit eigener Urkundennummer. **Artikel aufnehmen** (seit dem 29.11.2026): Die Liste steht ab der Eröffnung fest – was danach in den Ordner kommt (angelegt, importiert, hineinverschoben), nennt ein Hinweis über der Suche („3 Artikel liegen im Ordner, aber nicht in diesem Prüfdurchgang …“); „Artikel aufnehmen“ öffnet die Auswahl (Häkchen, „alle auswählen“, Suche ab sieben Artikeln). Angeboten wird nur, was im Ordner des Durchgangs oder darunter liegt, nicht ausgesondert ist, nicht schon darin steht (Ausgenommene holt „Einbeziehen“ zurück) und in keinem anderen offenen Durchgang zu prüfen ist; alle oder keiner, eine schon begonnene Prüfung zählt danach im Durchgang, das Journal des Durchgangs nennt jeden. Ein QR-Scan eines solchen Artikels bietet „In den Durchgang aufnehmen“ gleich an. Dürfen: wer ausnehmen darf (verwalten oder prüfen am Ordner). **Zurück in den Durchgang** (seit dem 29.11.2026): „Prüfen“ und „Weiter prüfen“ in der Durchgangsliste merken die Herkunft (`?durchgang=<id>`); nach dem Festschreiben – und nach dem Verwerfen des Entwurfs – geht es zurück in die Übersicht, ein Hinweis nennt Inventarnummer und Protokoll-ID. Nach dem Festschreiben steht er oben in der Seite und bietet **„Nächsten offenen Artikel prüfen“** an (seit Dezember 2026, Plan Phase 5c, F2): den nächsten offenen Artikel, den das Konto prüfen darf, hinter dem geprüften in der Reihenfolge der Liste (Ablage, Inventarnummer), hinter dem letzten wieder den ersten – Artikel in Prüfung bei anderen zählen nicht; gibt es keinen, bleibt es bei der kurzen Meldung; „Abbrechen“ vor dem Beginn führt ebenfalls dorthin. Aus der Artikelansicht begonnen bleibt es wie bisher. Abschließen erst, wenn alles geprüft oder ausgenommen ist – dann entsteht das Sammelprotokoll mit allen Artikeln, Ausnahmen, Prüfern samt Urkundennummer und Unterschrift und den Prüfsummen der Einzelprotokolle; „Abbrechen“ beendet ihn vorzeitig (offene Prüfungen laufen einzeln weiter, Ungeprüftes steht darin als „nicht geprüft“, auch im Sammelprotokoll). Seit Schema 27 bekommt beim regulären Abschluss jedes Set darunter dazu sein Set-Protokoll (siehe unten „Set-Protokolle im Prüfdurchgang“). Auf „Prüfungen“ stehen nur die laufenden Durchgänge – läuft keiner, steht unter „Gerade läuft kein Prüfdurchgang.“ der graue Knopf „Prüfdurchgang anlegen“ (seit Dezember 2026, Plan Phase 2, F7; dieselben Konten und derselbe Dialog wie im Menü); das Menü **„Prüfdurchgänge“** bietet „Prüfdurchgang anlegen“ (wer irgendwo verwaltet oder prüft) und **„Abgeschlossene Prüfdurchgänge“** (`/materialablage/durchgaenge`): beendete und abgebrochene je Jahr des Abschlusses (neuestes Jahr offen, ältere zum Aufklappen, je 50 mit „Weitere anzeigen“), filterbar nach Ordner (mit Unterordnern) und Wörtern im Titel, je Zeile Titel, Ordner, eröffnet, abgeschlossen, Stand und Sammelprotokoll (PDF); am Telefon als Karten. Zurück von einem Durchgang steht die Seite wieder so da wie vorher.
- **Nachweis**: Prüfer (und wer aussondert) hinterlegen ihre Unterschrift einmal im Profil (Signatur-Pad). Beim Festschreiben entsteht ein PDF/A-Protokoll (WeasyPrint) – Prüf-, Aussonderungs-, Sammel- oder Set-Protokoll mit Protokoll-ID (`P-`, `A-`, `S-`, `T-2026-000123`); Prüf- und Aussonderungsprotokolle mit Unterschrift, Anmeldung (E-Mail-Adresse beim Festschreiben) und Zeitpunkt; Sammel- und Set-Protokolle mit den Unterschriften der beteiligten Prüfer – wer den Durchgang abschließt, steht mit Name und Zeitpunkt darin und unterschreibt nicht. Das Prüfprotokoll folgt dem Muster der EN-365-Karte mit Befunden, Mangelfotos, Herstellerdokumenten, Anhängen samt Prüfsumme (auf Wunsch hinten angefügt) und QR-Code zur Artikelseite (für die zugeordnete Person „Meine PSA“; neue Protokolle beschriften ihn „Artikel online“, bis 26.10.2026 „Lebenslauf online“). **Seitenaufbau** (seit 27.10.2026, nur neue PDFs): Im Prüfprotokoll beginnt der Abschluss – Ergebnis, Bemerkung, Herstellerdokumente (Art und Version in einer Spalte), Anhänge und Unterschrift – immer auf einer neuen Seite, die Fotos zu den Prüfpunkten folgen als Anlage danach. Das Aussonderungsprotokoll hält Aussonderung, letzte Prüfung und Unterschrift zusammen. In allen Listen bleiben Überschrift, Tabellenkopf und die ersten vier Zeilen zusammen, die letzten drei gehen gemeinsam auf eine neue Seite, kurze Listen (bis etwa eine halbe Seite) werden nicht geteilt. Im Fuß jeder Seite steht „SHA-256 (erste N Bytes): …“: nachrechenbar mit `head -c N datei.pdf | sha256sum` oder auf der öffentlichen Seite „Echtheit prüfen“ `/materialablage/pruefen` (Knopf auf „Prüfungen“, ohne Anmeldung; zeigt nur „unverändert“ oder „verändert“ und die Protokoll-ID – bei einem Lebenslauf dessen Kennung und Stand). Die Dateien liegen schreibgeschützt unter `/data/pdf/<jahr>/`; Datenbank-Trigger weisen jede Änderung an festgeschriebenen Prüfungen und abgeschlossenen Durchgängen ab. Eine Korrektur ist eine **Berichtigung**: ein neuer Entwurf mit allen Befunden, Fotos und Anhängen, demselben Prüftag und Verweis – das Original bleibt mit seinem Protokoll erhalten.
- **Suche** nach Serien-, Inventar- und Herstellernummer mit Teiltreffern (Feld „Inventar-, Serien-, Herstellernr.“ – derselbe Wortlaut in der Suchzeile und in der Modulnavigation, Gerätetest 01.11.2026 –, nicht im Katalog – dort sucht die Suchzeile Produkte, Wunsch vom 26.10.2026; am Telefon und Tablet hochkant – solange die Ordnerleiste eine Schublade ist – steht es auf allen übrigen Seiten wie im Katalog offen als Artikelsuche in einer Suchzeile oben im Inhalt, die beim Scrollen unter der Kopfleiste stehen bleibt, links daneben „☰“ für die Ordner (auf „Bestand“, wo der Baum selbst der Inhalt ist, nur das Feld); keine Lupe mehr – Wünsche vom 28.10.2026; nur in der Prüfung selbst bleibt die Suche am Telefon ausgeblendet); ein eindeutiger Treffer öffnet den Artikel direkt. **Eine Stelle für jede Suche** (Plan Phase 4, F19, Dezember 2026): Am Rechner steht die Suche rechts in der Reiterzeile – die Nummernsuche wie die Produktsuche des Katalogs und die Suche der Seite „Prüfformulare“ (die beiden standen vorher in einer eigenen Zeile über der Überschrift); solange die Leiste eine Schublade ist (Telefon, Tablet hochkant), steht jede in der Suchzeile direkt unter den Reitern, links daneben „☰“. Suchfelder, die nur eine Liste der Seite eingrenzen („Im Titel“ im Archiv der Prüfdurchgänge, „Nummer oder Name“ im Prüfdurchgang), und die Suchfelder in Dialogen bleiben an ihrer Liste.
- **Telefon: Wischzeile + Mehr** (Plan Phase 4, F18, Dezember 2026): Die Reiter stehen in einer Zeile, die seitlich rollt – der aktive ist im Bild, ein ausgeblendeter Rand zeigt, dass noch einer kommt, am Finger 44 px. Ist der Inhalt schmal (bis 600 px, wie die Karten der Listen), stehen die grauen Knöpfe und Untermenüs des Seitenkopfs (etwa „Echtheit prüfen“ und „Prüfdurchgänge“, „+ Unterordner“, „+ Artikel“, „Bearbeiten“, „Export / Import“, „+ Kategorie“, „+ Produkt“, „Produktmeldungen“) in **einem Menü „Mehr“** rechts neben der Überschrift – mit denselben Einträgen und Zielen, Untermenüs flach mit Strich dazwischen; eine rote Hauptaktion bliebe daneben sichtbar, ein einzelner Knopf oder ein einzelnes Untermenü bleibt, wie es ist. Nicht im Formular-Editor (Knopfzeile mit Speicherstand) und nicht in Artikel-, Produkt-, Prüfungs- und Durchgangskopf (eigene Aufteilung). Auf „Prüfungen“ stehen die Statusfilter zugeklappt hinter **„Filter (n)“** vorn in der Zeile „Sortieren nach“ (geöffnet darunter; ist einer gesetzt, sagt ein Satz welcher, mit „Filter zurücksetzen“); ebenso steht in Artikellisten mit Mehrfachauswahl „alle auswählen“ vorn in dieser Zeile (Feinschliff, Dezember 2026 – vorher eine eigene Zeile). Wird es eng, bricht „Sortieren nach“ in zwei Zeilen um, die Auswahl bleibt lesbar breit (vorher schrumpfte sie auf „Prüfungen“ nach einer Sortierung auf 24 px), die Richtung rückt darunter; im Archiv der Prüfdurchgänge stehen Ordner und Titel hinter „Filter (n)“, im Ordner steht „Filter (n)“ rechts neben „Artikel samt Unterordnern“. Weniger Abstand zwischen Reitern, Suchzeile, Überschrift und Liste. Gemessen bei 375 × 812 (Testdaten): die erste Zeile von „Zu prüfen“ von 827 auf 594 px (Material-Verwaltung 875 → 594), der Bestandsbaum von 283 auf 263 px (Material-Verwaltung 385 → 263). Breiter bleibt alles, wie es war.
- **Telefon und Tablet: feste Plätze und Klartext** (Plan Phase 5d, Dezember 2026): „☰“ steht, solange die Leiste eine Schublade ist, auf jeder Seite links in der Zeile unter den Reitern – auf Produkt, Prüfformular, Produktmeldungen und in der Prüfung ohne Suchfeld in dieser Zeile, die dort nicht klebt (F21; vorher allein in einer Zeile über den Reitern); beginnt der Inhalt dort mit dem Pfad bzw. „← zurück“, steht der rechts neben „☰“ in derselben Zeile (Phase 6, F18 – in der Prüfung steht der Pfad dafür vor dem DEMO-Streifen). Brotkrumen zeigen bis 600 px Inhaltsbreite nur „← Elternordner“ – das letzte verlinkte Glied (Ordner über dem Ordner, Ordner des Artikels, Artikel der Prüfung, Kategorie des Produkts, „Übersicht“ unter Lebensdauer und Meine PSA); der Knopf „…“ für den ganzen Pfad ist ausgebaut (F38). „Sortieren nach“ nennt die Ordnung ohne Wahl („Inventar-Nr.“ im Ordner, „Hersteller“ im Katalog, „Dringlichkeit“ auf „Prüfungen“, „Stand und Ablage“ im Prüfdurchgang, „beste Treffer“ in der Suche – vorher „Vorgabe“); über einer Tabelle bietet es nur Spalten ohne eigenen sortierenden Kopf und fehlt, wenn es keine gibt (F35). Platzhalter, die nicht ins Feld passen, kürzen sich nach der gemessenen Feldbreite (Prüfformulare, Katalog, Produktwahl, Seriennummer beim Anlegen, Nummernsuche am zugeklappten Fold; Befund 1). Die Artikelseite zeigt bis 560 px das Produktbild klein rechts neben Inventarnummer und Produkt (F37). Seriennummern brechen in Listen und Köpfen nicht am Bindestrich um (F40) – bis 16 Zeichen; längere (erlaubt sind 80) dürfen umbrechen, an ihren Trennstellen und ohne Trennstelle an jeder Stelle, auch im Dialog „Artikel aufnehmen“ des Prüfdurchgangs: Eine 23-stellige Nummer in einem Stück schob die Ordnertabelle sonst bei 1280 und 1440 px über die Seite (Audit vom 07.12.2026, A15). Auf der Übersicht führt die eigene offene Prüfung in „Als Nächstes zu prüfen“ als „in Prüfung bei dir – weiter“ hinein (F34); die Nullen heißen „Nichts überfällig, neu, bald fällig oder gesperrt.“ (F56). Auf „Prüfungen“ steht für Verwalter ohne Prüfrecht der Link „Freigaben vergeben“ (öffnet den obersten verwalteten Ordner im Reiter „Freigaben“ mit der Rolle „Prüfer“, F32).
- **Listen, Fokus, Sortieren** (Neubewertung vom 07.12.2026, Phase 6): Listen mit Spalte „Ablage“ („Zu prüfen“, Suche, „Als Nächstes zu prüfen“) stehen bis 1099 px Inhaltsbreite als enge Tabelle (bei 1280 px Fensterbreite neben der Ordnerleiste), „Ablage“ zeigt die letzten zwei Ebenen (ganzer Pfad im `title`, als Karte ganz), Bild und Produktname stehen nebeneinander. Nach dem Sortieren bleibt der Tastaturfokus auf dem Spaltenkopf, eine Statuszeile nennt Spalte und Richtung. Der Tastaturfokus ist an jedem Baustein der Ring der App (Anthrazit mit gelbem Hof). Kacheln und Statusliste der Übersicht stehen in einer Reihenfolge, der Bestand zuletzt.
- **Kontrast und Ziele** (Plan Phase 4, A9/A11, Dezember 2026): Links und Textknöpfe auf hellen Flächen der Materialablage (Ordnerleiste mit „✕“, Kopf einer Kategorie, Berichtigungen, Meldungen, Ergebnis von „Echtheit prüfen“, Austauschlisten, Kasten „Meine PSA“, ausgewählte Zeilen, gewählter Vorschlag) stehen im dunklen Rot (über 4,5 : 1), der markierte Suchtext in den Vorschlägen in Anthrazit bzw. dunklem Rot auf Gelb. Im Prüfformular-Editor heißen die Auswahlen „Art von Prüfpunkt n“ und „Soll von Prüfpunkt n“. Das Häkchen der Mehrfachauswahl trifft man mit der Maus auf 24 × 24 px (unsichtbare Fläche um das Kästchen; Zeilen und Kästchen stehen wie vorher), am Finger weiter 44 px. Die Glieder der Brotkrumen sind mit der Maus mindestens 24 px hoch (Polster mit negativem Rand, die Zeile bleibt; vorher 16 px) – ebenso die verlinkten Krumen der Pfadzeile in der Strömipedia (vorher 20 px; Audit vom 07.12.2026, A4). Jeder Artikel hat eine Adresse `https://strömis.de/m/<token>` für QR-Code, NFC- oder RFID-Tag – sie führt über die Anmeldung zum Artikel (liegt er außerhalb des eigenen Bereichs, nur zu einem Hinweis, siehe „Globale Suche“); ist er ausgesondert, gesperrt oder am Lebensende, steht das sofort groß auf der Seite. Etiketten druckt das Modul nicht: Die Adresse am Artikel kopieren und auf einen Tag schreiben oder mit einem beliebigen Etikettenprogramm als QR-Code drucken. Die Adresse ist dauerhaft – `BASE_URL` danach nicht mehr ändern, und Etiketten von dev.strömis.de nie ans echte Material.
- **Globale Suche**: Unter den eigenen Treffern bieten Trefferseite und Suchvorschläge „Außerhalb deines Bereichs nach der Seriennummer „…“ suchen“ an – zu jeder Anfrage, die dafür taugt, auch neben eigenen Treffern und wenn ein eigener Artikel genau diese Nummer hat; auch Mitgliedern und Prüfern ohne Freigabe, nicht aber der Material-Verwaltung, die ohnehin alles sieht. Nach einer Bestätigung sucht sie nur unter den Artikeln, die man nicht sieht, und zeigt bis zu zehn Steckbriefe direkt unter der eigenen Liste – ab der Trennlinie „Außerhalb deines Bereichs“ (andere Gliederungen; wer nur einen Teil einer Gliederung sieht, auch deren übrige Ordner), jeder gestrichelt umrandet und mit seiner Gliederung als Marke ganz oben: Produkt mit Bild, Inventar- und Seriennummer, Herstellung, Lebensende, ein Wort zum Sperrzustand („gesperrt“, „verloren gemeldet“ oder „ausgesondert“ – ohne Grund und Datum) und „Gehört zu <Gliederung> · <Ordner>“ – keine Prüfungen, Protokolle, Fotos, Bemerkungen oder Personen. Gesucht wird nur nach der ganzen Herstellerseriennummer (ab 3 Zeichen, seit 08.11.2026; vorher 4), nie nach den fortlaufenden Inventar- und STR-Nummern. Ein eindeutiger eigener Treffer öffnet wie bisher gleich den Artikel statt der Trefferseite – dann steht das Angebot dort unter dem Kopf des Artikels (und in den Suchvorschlägen). Ein QR-Scan an einem fremden Artikel zeigt „Dieser Artikel gehört nicht zu deinem Bereich.“ und auf Wunsch denselben Steckbrief – samt Sperrwort, damit ein Finder sieht, ob ein fremdes Seil gesperrt, verloren gemeldet oder ausgesondert ist. Gibt es die Seriennummer beim Anlegen für dasselbe Produkt schon in einem fremden Bereich, sagt die Meldung nur das – ohne Inventarnummer und Gliederung – und verweist auf die globale Suche. Alle drei stehen jedes Mal zwölf Monate mit Namen im Protokoll (Leitstelle → Nutzer, „Protokoll der globalen Suche“ – nur die Plattform-Verwaltung); eine Grenze, wie oft man suchen darf, gibt es nicht – die Kontrolle ist das Protokoll.
- **Export** (mit lesen oder verwalten am Ordner, beim Lebenslauf am Artikel): je Ordner im Untermenü „Export / Import“ „Artikelliste exportieren (CSV)“ (für Excel: `;`, UTF-8 mit BOM, Status, Fälligkeiten, Lebensende, zugeordnete Person, hinter „Modell“ die Spalte „Bemerkung (Produkt)“ und weiter hinten die „Bemerkung“ des Artikels – samt der von hier gesperrten und ausgesonderten Artikel) und „Protokolle exportieren (ZIP)“ (alle festgeschriebenen Protokolle dieser Artikel, die Sammelprotokolle der Durchgänge und die Set-Protokolle der Sets im Zweig, mit `Verzeichnis.csv` samt Prüfsummen; eine fehlende oder veränderte Datei steht dort mit ihrem Zustand, statt den Export abzubrechen), je Artikel „Lebenslauf (PDF)“: Stammdaten, Zustand, alle Prüfungen chronologisch mit Protokoll-ID und Prüfsumme, Durchgänge, Rückrufe und Ereignisse – auf Abruf gesetzt (ein Festschreiben des Lebenslaufs gibt es nicht, auch nicht bei der Aussonderung). Seit Schema 31 bekommt jeder Abruf eine **Kennung** `L-<Jahr>-<Nr>` (fortlaufend je Jahr; Lücken sind abgebrochene Abrufe) im Kopf und Fuß jeder Seite und unten den **Prüfsummen-Stempel** wie ein Protokoll („Lebenslauf L-2026-000123 · SHA-256 (erste N Bytes): …“). Gespeichert werden nur Kennung, Inventarnummer, Stand und die Prüfsummen (Tabelle `mat_lebenslauf`, unveränderlich) – **nicht, wer abgerufen hat**, nicht der Inhalt, keine Datei. So erkennt die Prüfseite einen ausgegebenen Lebenslauf Byte für Byte wieder („Lebenslauf“, Kennung, Stand; angemeldet mit Leserecht dazu der Link zum Artikel). Nach dem Zurückspielen einer älteren Sicherung kennt sie die seither ausgegebenen Lebensläufe nicht mehr; die **Kennung eines ausgegebenen Lebenslaufs wird nicht noch einmal vergeben** – die zuletzt vergebene steht zusätzlich als leere Datei unter `data/pdf/lebenslauf/` (Name = Kennung, eine je Jahr), und das Zurückspielen ergänzt `pdf/` nur (seit dem 27.10.2026). Eine Anfrage mit HEAD (etwa Vorabladen) bekommt nach der Rechteprüfung nur die Kopfzeilen – ohne Kennung und ohne Eintrag. Je Konto höchstens 60 Lebensläufe in einer Viertelstunde (wie die Bremse der Prüfseite); darüber antwortet der Abruf mit „Bitte in einer Viertelstunde noch einmal“ (429). Jeder Abruf setzt neu: Der Name trägt Datum, Uhrzeit und Kennung (`Lebenslauf_<Inventarnummer>_<JJJJ-MM-TT>_<HHMM>_<Kennung>.pdf`, deutsche Zeit wie „Stand“), und der Knopf hängt beim Antippen einen Zeitstempel an die Adresse (`?stand=…`, der Server übergeht ihn) – so öffnet Chrome auf Android nicht die schon heruntergeladene Datei mit altem Stand. Ebenso Artikelliste, Protokoll-ZIP, Jahresbericht (PDF und Prüfungen-CSV), Nacharbeit-CSV und Katalogdatei; festgeschriebene Protokolle und „Alle Protokolle (ZIP)“ eines Durchgangs behalten ihren Namen.
- **PDF und Downloads** (UI/UX-Audit, Abschnitt PDF, 11.12.2026; nur neu gesetzte PDFs – festgeschriebene bleiben Byte für Byte, wie sie sind): **Dateinamen** aller Downloads der Materialablage und der Strömipedia folgen einer Regel (`services.dateiname`, `services.anhang_kopf`/`mit_dateiname`): Teile mit „_“, keine Leerzeichen, Gedankenstriche als „-“, Pfadtrenner und Zeichen ohne Platz im Namen fallen weg, höchstens 120 Zeichen; der Kopf trägt immer `filename*` (UTF-8, Umlaute bleiben – „Prüfungen_OG_Übungsstadt_2026_…csv“) und einen ASCII-Ersatz mit „ae/oe/ue/ss“. PDFs öffnen im Browser (`inline`), CSV und ZIP werden gespeichert; die Namen IN einem ZIP bleiben, wie sie waren. **Pfadtrenner** ist überall „ / “ – Protokolle (Ordner und Kategorie), Lebenslauf, Gruppenköpfe der Ordneransicht und Pool der Prüfformulare wie schon CSV, Import und Ablage-Spalte (Protokolle bis 11.12.2026 mit „›“; „Gruppe › Untergruppe“ der Prüfpunkte bleibt). In den PDF-Tabellen werden Namen und Pfade nie mit Trennstrich getrennt (`hyphens: manual`; auch „Name, Datum“ hinter einer Ausnahme im Sammel- und Set-Protokoll), „einsatzbereit“ ist auch im Sammel- und Set-Protokoll grün. Der **Lebenslauf** zeigt oben je Banner der Artikelansicht einen Kasten mit denselben Wörtern und derselben Farbe (Ausgesondert, Gesperrt, Aussonderung empfohlen, Mangel gemeldet, Lebensdauer erreicht, Neu, laufender Rückruf – `lebenslauf._hinweise`; der Satz zum Mangel wie im Banner nach dem Recht des abrufenden Kontos: „beiseitelegen“ für den Verwalter, sonst „… und beim Materialwart abgeben“), in den Ereignissen die Prüfart als volles Wort, Bildänderungen ohne Dateinamen und Kennungen in Monospace. Im **Jahresbericht** steht „Stand …, … Uhr“ als eigene Zeile im Kopf, der Fuß („Jahresbericht <Ordner> <Jahr> · Stand … · kein Prüfnachweis“, ein langer Ordnername nach der Breite mit „…“ gekürzt, auch mit „[DEMO] “ davor und in Großbuchstaben – `pdf.gekuerzt`) ist einzeilig.
- **Personenzuordnung**: PSA, die eine Person dauerhaft nutzt, ordnet ein Verwalter ihr zu – in der Artikelansicht („Zugeordnet an“ → „Zuordnen“) oder für mehrere Artikel aus der Ordnerliste; wählbar ist jedes aktive Konto mit Namen, auch ohne Zugang zum Modul. Die Zuordnung sehen nur Konten mit lesen oder verwalten (Spalte „Person“, Filter „Zugeordnet an …“, CSV-Spalte „Zugeordnet an“) – nicht die Prüfsicht, nicht die globale Suche und nie ein Protokoll oder der Lebenslauf. Im Journal steht die Person nur als pseudonymer Verweis. Aussondern löst die Zuordnung; ein deaktiviertes Konto steht mit „(deaktiviert)“ da.
- **Jahresbericht je Zweig** (Phase 4 · Lieferung 1): Im Ordnerkopf unter „Export“ → „Jahresbericht exportieren“ – für einen Ordnerzweig (in der Regel die Gliederung) und ein Kalenderjahr: Bestand zum Stichtag heute (Status, je Kategorie, je Unterordner), Bewegungen, Prüfungen (je Prüfart, je Ergebnis, mit Mangel – die Zahl „mit kritischem Mangel“ und die CSV-Spalte „kritischer Mangel“ sind seit 03.11.2026 entfallen) mit Prüfabdeckung und Liste der nicht geprüften Artikel, Prüfdurchgänge mit Ausnahmen, Sperren und Freiprüfungen, Aussonderungen, Mangelmeldungen, Rückrufe, Ausblick über zwölf Monate – als Seite (mit Sprungmarken zu den Blöcken), PDF/A (nicht festgeschrieben, kein Prüfnachweis; Listen gekürzt – 500 Zeilen je Liste, 1 500 im ganzen PDF, 50 Artikel je Rückruf) und CSV-Prüfungsliste. Namen von Prüfern stehen nur mit dem Haken „Prüfer nennen“ darin (Dateiname „-mit-pruefern“); DEMO-Artikel zählen mit und sind gekennzeichnet. Für Führungskraft und Materialwart (lesen oder verwalten am Zweig) und die Material-Verwaltung.
- **Mailversand im Blick** (Phase 4 · Lieferung 1): Jede Modul-Mail (Erinnerung, Mangel, Änderungsantrag, Produktmeldung, Rückruf), die der Mailserver nicht annimmt, steht im Kasten „Mailversand“ auf der Übersicht – ohne Adressen und ohne Zugangsdaten des Mailservers, mit Empfänger, Rolle, Bezug (Link ins Modul), Betreff und der gereinigten Serverantwort; die letzten 20, „Weitere anzeigen“ für alle offenen (bis 200), „Erledigt“ je Zeile, „Alle erledigt“ mit Rückfrage im Untermenü. Die Material-Verwaltung sieht alles, Materialwarte die Zeilen der Ordner, die sie verwalten (Mangel, Antrag, Produktmeldung: die Heimat des Artikels – auch, wer nur einen Unterordner verwaltet; Erinnerung und Rückruf: je Gliederung). Erinnerungen holt der nächste Lauf nach; sonst gibt es keinen erneuten Versand (Mailtexte werden nicht gespeichert). Ohne Mailserver, unter der Umgebungssperre (dev) und bei DEMO geht nichts hinaus und nichts ins Protokoll. Zeilen bleiben 13 Monate, erledigte 3; mit dem Konto werden sie gelöscht.
- **Ruhiges Laden und Tippflächen am Finger** (Plan Phase 5b, B3/B7, Dezember 2026): Ob links die Ordner- bzw.
  Kategorienleiste steht, weiß die Seite schon beim ersten Bild (die Route setzt Raster und Leiste, der Baum lädt darin
  nach) – vorher sprang die Hauptspalte um die Breite der Leiste nach rechts. „Wird geladen …“ hält eine Fensterhöhe frei,
  die Übersicht zeigt laufende Prüfdurchgänge und „Meine Freigaben“ mit dem ersten Zeichnen, „Prüfungen“ Durchgänge,
  offene Prüfungen und Liste in einem Zug; in der Leitstelle stehen offene Kontoanfragen (oben, wie bisher) und die
  Kontenzahl schon im HTML. Nichts rückt mehr beim Laden (CLS ≤ 0,1, gemessen bei 1280 px Maus, 1024 px Touch und am
  Telefon mit gedrosselter CPU). Am Finger sind frei stehende Links 44 px hoch – die Ordner im Bestandsbaum (die Zeilen
  werden dafür höher), „Nr. …“ im Journal, Werte der Stammdaten wie „Gliederung“, „Gilt für“, Herstellerdokumente, das
  Produkt im Artikelkopf, „Alle n anzeigen →“ und auf Fehlerseiten der Weg zurück; Links mitten im Satz bleiben, wie sie sind.
- **Meine PSA und Mangelmeldung** (Phase 3 · Lieferung 1): Wem ein Verwalter Ausrüstung zugeordnet hat, sieht sie unter **„Meine PSA“** (`/materialablage/meine-psa`) – jedes aktive Konto mit Namen, **auch ohne Stufe in der Materialablage** (dann ohne Modulnavigation und Ordnerleiste). Je Artikel eine Karte: Status (ein verloren gemeldeter Artikel mit der Marke „verloren“ wie auf der Artikelseite, seit dem 02.11.2026), nächste Prüfung, Lebensende, letzte Prüfung, Gliederung (nur der Name), Bemerkung, Sperrgrund, Produktbild (nur Web- und Vorschaufassung), Serien- und Inventarnummer, Gebrauchsanleitung, Pflegehinweis, Konformitätserklärung und Datenblatt des Herstellers, Titel laufender Rückrufe und die eigenen Meldungen – keine Ordner, keine Protokolle, keine Prüfhistorie, kein Journal. Der Eintrag „Meine PSA“ steht in der Kopfleiste, sobald etwas zugeordnet ist und das Konto nirgends im Bestand lesen darf (ohne Stufe oder Mitglied ohne Freigabe); wer liest, verwaltet oder prüft, findet seine PSA als Kasten unten auf der Übersicht. Der QR-Link `/m/<token>` der eigenen PSA führt ohne Leserecht auf ihre Karte; fremde Artikel antworten ohne Stufe weiter mit „nicht freigeschaltet“. **„Mangel melden“** (grauer Knopf an der Karte und an der Artikelansicht) dürfen die zugeordnete Person und jeder mit lesen, verwalten oder prüfen am Artikel: Beschreibung (Pflicht, bis 2000 Zeichen) und bis zu 3 Fotos (am Telefon Kamera oder Galerie, nacheinander gesammelt; das Original mit Aufnahmeort wird sofort gelöscht, es bleiben Web- und Vorschaufassung ohne EXIF). **Jede Meldung sperrt sofort** (Systemordner „Gesperrt“, Grund „Mangel gemeldet am …“, Journal „Mangel gemeldet“ mit Namen und – im Verlauf am Artikel – der Mangelbeschreibung; beides sehen dort nur Prüfer und Materialwarte und der Melder bei seiner eigenen Meldung, sonst steht „(Person)“ ohne Text) – auch bei offenem Prüfentwurf; alle Texte sagen: beiseitelegen und dem Materialwart geben (wer den Artikel selbst verwaltet, liest nur „beiseitelegen“; am schon gesperrten Artikel heißt der Knopf „Melden“). Die Quittung steht danach oben auf der Seite, ohne Toast daneben. Zurück nur über eine **Freiprüfung**: Mit „einsatzbereit“ hakt der Prüfer im Festschreib-Dialog jede offene Meldung einzeln ab („Gemeldeten Mangel geprüft“), dann ist sie erledigt; „instandsetzen“ lässt sie offen, eine Berichtigung gibt nie frei (und wird die Freiprüfung später zu „instandsetzen“ berichtigt, ist die Meldung wieder offen), und aussondern kann der Materialwart nach einer reinen Mangelsperre erst, wenn ein Prüfer den Artikel seither geprüft hat (der Knopf ist bis dahin ausgegraut). Sichtbar als rotes Banner am Artikel (eine Beschreibung ab 600 Zeichen dort eingeklappt mit „Weiterlesen“; die Fotos stehen seit dem 04.11.2026 als Spalte links neben dem Text, ebenso im Banner der Prüfung; die Karte in Meine PSA zeigt nur den Text), Marke „Mangel“ in Listen und Suche, Kasten „Gemeldete Mängel“ oben auf der Übersicht (bis ein Prüfer geprüft hat) und Hinweis in der Prüfung (Prüfart „außerplanmäßig“ vorgeschlagen). **Text, Fotos und den Namen des Melders** sehen nur Prüfer (wirksame Prüffreigabe, auch der externe Prüfer) und Materialwarte des Artikels (verwalten; Material- und Plattform-Verwaltung ebenso) – und der Melder seine eigene Meldung; wer den Artikel nur liest, sieht „Mangel gemeldet am …“ ohne Text, Fotos und Namen (die Foto-Adressen antworten ihm 404), die zugeordnete Person bei fremder Meldung nur den Zeitpunkt (Entscheidung vom 21.10.2026). Dieselbe Regel gilt im **Lebenslauf (PDF)**: Bei „Mangel gemeldet“ stehen für Prüfer, Materialwart und den Melder bei seiner eigenen Meldung der Name und die vollständige Mangelbeschreibung (Zeilenumbrüche bleiben), für alle anderen „(Person)“ ohne Text; Fotos nie (Wunsch vom 26.10.2026). **Mails sofort**: an die Verwalter der Heimat (ohne sie Material-, ohne diese Plattform-Verwaltung) und an jeden Prüfer mit Prüffreigabe dort oder darüber; meldet jemand anderes die PSA einer Person, bekommt sie eine kurze Sperrmitteilung ohne Melder und Text (nicht abbestellbar – sie betrifft ihre Sicherheit). Nie an den Melder, nie an DEMO-Adressen; bei DEMO-Artikeln, auf dev (Umgebungssperre) und ohne Mailserver stehen die Mails nur im Log, und der Dialog sagt „Es ging keine Mail hinaus“. Eine offene Meldung je Konto und Artikel (dann ist „Mangel melden“ ausgegraut), keine Tagesgrenze, kein Zurückziehen. Im **Profil** lassen sich die Erinnerungen „Deine PSA“ abbestellen.
- **Rückrufe**: Die Material-Verwaltung legt am Produkt einen Rückruf an (Titel, was zu tun ist, Link des Herstellers, optional die betroffenen Seriennummern). Er steht am Produkt, als rotes Banner an jedem betroffenen Artikel, in der Prüfung, als Marke in den Listen und auf der Übersicht; eine Mail geht je betroffenem Artikel an die Verwalter seines Bereichs (gibt es keinen, an die Material-Verwaltung – an die Plattform-Verwaltung nur, wenn es keine gibt) und an die Prüfer, die ihn geprüft haben und dort noch prüfen dürfen – jeder bekommt eine Mail mit genau den Artikeln, die er sehen darf. Liste, Zahlen und Produktseite zeigen jedem nur seinen Bereich. Gesperrt wird nicht automatisch: Prüfer sperren mit dem Grund „Rückruf“, und eine Prüfung nach dem Rückruf erledigt ihn für den Artikel ebenso. Kam der Artikel erst durch einen bestätigten Änderungsantrag (andere Seriennummer oder anderes Produkt) in den Rückruf, zählt nur eine Prüfung nach diesem Antrag – eine frühere kannte den Rückruf für ihn nicht (Nachbesserung vor dem Merge, R1). Maßgeblich ist, wann der Prüfentwurf begann, nicht wann er abgeschlossen wurde: Ein Entwurf, der schon offen war, als der Rückruf angelegt oder der Antrag bestätigt wurde, erledigt ihn nicht – der Artikel braucht danach eine neue Prüfung (Runde 2, N-A1). Ohne Mailserver oder unter der Sperre der Entwicklung sagen Rückmeldung und Produktseite, dass keine Mail hinausging („kein Mailserver eingerichtet“ bzw. „in dieser Umgebung sind Mails gesperrt“) – maßgeblich ist der Stand beim Anlegen, nicht der Mailserver von heute (seit Schema 32; ältere Rückrufe tragen keinen Vermerk); gezählt wird der Versuch weiter als gescheitert. Beendet wird er mit Vermerk. Ändern oder löschen lässt sich ein Rückruf nicht (Entscheidung E4 A vom 26.10.2026): Er hat Mails ausgelöst und steht im Lebenslauf; ein Fehler wird mit „Beenden“ (etwa „irrtümlich angelegt – ersetzt durch …“) und einem neuen Rückruf berichtigt. Eine eigene Liste gibt es nicht – die laufenden stehen auf der Übersicht, alle eines Produkts auf der Produktseite.
- **Recherche per Claude API an Produktmeldungen** (seit 21.11.2026, nur mit Schlüssel – Leitstelle → Einstellungen oder `ANTHROPIC_API_KEY`; siehe „Recherche per
  Claude API (Materialablage)“): Die Material-Verwaltung lässt zu einer offenen Meldung recherchieren – Herstellerseite
  (1–3 Domains) bestätigen, Fotos und Bemerkung des Melders nur mit Häkchen. Claude sucht frei zur Identifikation, liest
  nur Herstellerseiten, die Links der Meldung und deren Archivstände und liefert je Ausführung (eigene Artikelnummer)
  einen Vorschlag mit Fundstelle je Wert nach den Katalogregeln; der Server lädt Gebrauchsanleitung,
  Konformitätserklärung, Prüfanweisung, Datenblatt und Bild nur von den Herstellerdomains, Claude prüft jedes PDF, ob es
  zu den Artikelnummern gehört. Übernommen wird nur durch einen Menschen: mehrere Ausführungen auf einmal als Produkte
  (eine Transaktion, Katalogregeln, Dubletten), Dateien danach angehängt (wiederholbar). Kontingent je Kalendermonat
  (Vorgabe 20), höchstens eine Recherche gleichzeitig; Status, Vorschlag, Dateien und Journal sieht nur die
  Material-Verwaltung. In der Oberfläche: an der Meldung „Recherchieren lassen“ (danach „Erneut recherchieren“; geht
  kein Start, steht der Grund einmal über der Liste), darunter der Stand des Laufs (läuft mit „Abbrechen“, fertig mit
  „Vorschlag ansehen“, gescheitert, abgebrochen, übernommen). „Vorschlag ansehen“ zeigt jedes Feld mit Fundstelle und
  Beleg, die Ausführungen und die Dateien samt Prüfergebnis; „Produkte anlegen“ öffnet einen Dialog mit den Feldern des
  Produktdialogs (vorbelegt nur, was belegt ist), Häkchen je Ausführung, Bild und Datei. Fehlt nach dem Anlegen eine
  Datei, lädt „Fehlendes nachladen“ sie nach (der Knopf steht nur, wenn etwas fehlt). Stehen alle Ausführungen schon im
  Katalog, sagt der Vorschlag es und verweist auf „Vorhandenes zuordnen“. Ohne Schlüssel bleiben vorhandene Vorschläge
  und Übernahmen lesbar, nur der Start fehlt. Seit dem 22.11.2026 auch als dritter Reiter **„Recherche“** im
  Produktdialog („Produkt anlegen“ und „Produkt aus Meldung anlegen“, nicht beim Bearbeiten, bei einer Variante und in
  der Nacharbeit; nur mit Schlüssel): Recherchiert wird mit Hersteller, Modell, Artikelnummer, Norm, Kategorie und
  Bemerkung aus dem Reiter „Produkt“ (aus einer Meldung derselbe Lauf wie an der Karte), „In die Felder übernehmen“
  füllt die Felder der gewählten Ausführung (nur Belegtes, Fundstelle unter dem Feld), unter dem Bild stehen die
  „Dateien aus der Recherche“ mit Häkchen; „Anlegen“ legt an und hängt sie danach an.
- **Erinnerungsmails** (Schalter unter „Leitstelle → Einstellungen“, Vorgabe aus – siehe „Erinnerungsmails (Materialablage)“): Jeden Morgen ab 6 Uhr bekommen die Verwalter eines Ordners eine Sammelmail, gruppiert nach Ordnerpfad – Prüfung in 30 und in 7 Tagen fällig, überfällig (einmal je Fälligkeit), Lebensende in 90 Tagen (nur Artikel mit Lebensdauer am Produkt) und befristete Freigaben, die in 30 Tagen ablaufen. Jede Stufe kommt je Empfänger nur einmal. Verwaltet an einem Ordner niemand, geht die Mail an die Material-Verwaltung, ohne sie an die Plattform-Verwaltung („kein Materialwart eingetragen“). Wessen befristete Freigabe abläuft, bekommt sie zusätzlich selbst – im Abschnitt „Deine Freigaben“, mit den Namen derer, die verlängern können (wie unter „Meine Freigaben“). Zugeordnete Personen bekommen ihre eigene PSA im Abschnitt „Deine PSA“ (30 Tage vor der Prüfung, überfällig, Lebensende in 90 Tagen; abbestellbar im Profil, siehe „Meine PSA und Mangelmeldung“). Nie für DEMO-Bestand (den der Probelauf auf Wunsch zur Ansicht einbezieht). Im Dialog „Ordner bearbeiten“ lassen sich Erinnerungen je Ordner abschalten (gilt für alle Unterordner). Die Material-Verwaltung sieht unten auf der Übersicht den Stand des letzten Laufs und einen Probelauf (wer bekäme welche Mail – es geht nichts hinaus).
- **Bestandsimport** (wer einen Ordner verwaltet; im Ordnerkopf „Export / Import“ → „Bestandsliste importieren“): Eine vorhandene Bestandsliste kommt als Excel-Arbeitsmappe (.xlsx) oder CSV (UTF-8 oder Windows-1252 wie aus deutschem Excel, Trennzeichen `;`, `,` oder Tab) in den Ordner. **Ablauf**: Datei wählen oder hineinziehen – der **Probelauf** läuft sofort und schreibt nichts; er ordnet die Spalten selbst zu (Hersteller, Modell bzw. Typ bzw. Bezeichnung, Artikelnummer, Seriennummer – auch „Ser.-Nr.“, „Serien-Nummer“, „Fabr.-Nr.“ –, bisherige Inventarnummer, Ordner als Pfad unter dem Zielordner, Herstelldatum, Kaufdatum, Erstgebrauch, zuletzt geprüft, nächste Prüfung, Prüfintervall, Lebensende, Anzahl, Bemerkung – Größe, Farbe, Standort und weitere Spalten als „Titel: Wert“ in die Bemerkung); die Zuordnung lässt sich je Spalte ändern, Personenspalten (Ausgegeben an, Telefon …) lassen sich keinem Feld zuordnen – auch nicht in der Nacharbeits-CSV. Ist keine Spalte als Seriennummer zugeordnet, warnt der Probelauf zuerst (sonst bekäme jede Zeile still eine STR-Nummer) und nennt die nicht zugeordneten Spalten; übernommen wird dann nur mit einem Häkchen „Diese Liste hat keine Seriennummern …“ direkt über dem Knopf – es gilt auch für die Zeilen, die in die Nacharbeit gehen, und jeder neue Probelauf nimmt es zurück. Das **Prüfintervall** zählt in Monaten; „Jahre“ im Spaltentitel („Prüfintervall (Jahre)“, „Intervall in Jahren“) oder am Wert („1 Jahr“, „0,5 Jahre“) gilt, ebenso „jährlich“, „halbjährlich“, „2x jährlich“, „alle 6 Monate“; eine 1 oder 2 ohne Einheit kommt in die Nacharbeit (Monate oder Jahre?), ein kürzeres Intervall als das wirksame wird mit Hinweis am Artikel gespeichert. „1“, „01“, „1,0“ und „1 Stk.“ sind ein Artikel, größere Anzahlen Sammelzeilen. Dann **„Übernehmen: n Artikel anlegen, m Zeilen in die Nacharbeit“** – in einer Transaktion. Die Tabelle „angelegt“ nennt je Zeile die neue Inventarnummer zum Beschriften (alte Nummern stehen nur in der Bemerkung und sind nicht suchbar). Importierte Artikel stehen auf **„neu“**; die Fälligkeit kommt aus „nächste Prüfung“ bzw. „zuletzt geprüft“ + Intervall (höchstens heute + Intervall), ohne beides ist die Eingangsprüfung sofort fällig. Zeilen ohne Herstellerseriennummer bekommen eine Seriennummer vom System (STR-…). Was die Liste sagt, aber nicht übernommen wird (unlesbare Daten, ein Lebensende bei Metall), steht als „… laut Liste: …“ in der Bemerkung. Was schon im Bestand steht (Produkt und Seriennummer), wird übersprungen, nie aktualisiert; dieselbe Datei in denselben Ordner wird 10 Minuten lang abgelehnt – der Probelauf sagt dann, ab wann es wieder geht, und bietet kein „Übernehmen“ an. Stehen Zeilen derselben Datei (gleiche Prüfsumme) noch in der Nacharbeit, ersetzt ein erneutes Hochladen sie über die Zeilennummer, statt sie zu verdoppeln; Zeilen ohne Seriennummer, die damals schon angelegt wurden, entstünden dagegen noch einmal (der Probelauf sagt es). Produkte werden nie geraten: nur gleicher Dublettenschlüssel, gleiche Artikelnummer beim gleichen Hersteller (trägt sie mehr als ein Hersteller und die Liste nennt keinen davon, geht die Zeile in die Nacharbeit) oder Hersteller + Modellname bei genau einem Produkt (ein Grundprodukt mit Varianten „Modell | Zusatz“ ist mehrdeutig, auch ohne Artikelnummern); dieselbe Seriennummer bei einer anderen Variante desselben Modells (Hersteller und Modellname vor „|“ gleich, etwa zwei Längen einer Schlinge) – in derselben Datei oder im Bestand – geht als „Seriennummer bei anderer Variante“ in die Nacharbeit; bei einem anderen Modell desselben Herstellers nicht, denn viele Hersteller vergeben Seriennummern nur je Produkt (seit 08.11.2026; vorher jedes Produkt des Herstellers – so offen gebliebene Zeilen löst „Erneut prüfen“ und Übernehmen). Der Import legt keine Produkte und keine Ordner an. **Grenzen**: höchstens 5 MB (xlsx entpackt 10 MB, CSV 10 000 Zeilen), 2000 Datenzeilen, 300 Spalten; je Arbeitsprozess ein Import gleichzeitig. **Nacharbeit**: Was nicht sicher passt (Produkt unbekannt oder mehrdeutig, Seriennummer unbrauchbar oder zu kurz – unter 3 Zeichen (seit 08.11.2026; vorher 4, dieselbe Grenze wie die globale Suche) –, Pflichtdatum fehlt, Ordner unbekannt, Sammelzeile „Anzahl 10“, Dublette), steht in der Nacharbeit des Zielordners – unten auf derselben Seite, mit Hinweis im Ordnerkopf und auf der Übersicht. Dort ordnet man Produkte je Angabe oder zeilenweise zu (Größen, Varianten), meldet ein fehlendes Produkt (die Material-Verwaltung legt es gleich im Katalog an), prüft erneut und übernimmt oder verwirft. Je Produktangabe eine Karte: „Produkt zuordnen“ – danach öffnet sich gleich die Prüfung dieser Zeilen mit „k Artikel übernehmen“ (rot) oder „Abbrechen“; eine zugeordnete Karte (oder eine eingepflegte Meldung) trägt dafür auch „Übernehmen“ (Wünsche vom 25.10.2026). Die Material-Verwaltung legt ein fehlendes Produkt mit „Im Katalog anlegen“ an (danach dieselbe Prüfung; mit API-Schlüssel seit dem 26.11.2026 mit den Reitern „Produkt“ und „Recherche“, siehe „Reiter „Recherche“ im Produktdialog“), alle anderen Verwalter melden es mit **„Fehlendes Produkt melden“** – vorbelegt mit Hersteller, Modell, Artikelnummer und einer Bemerkung (Satz zum Import und bis zu fünf Bemerkungen der Zeilen, ohne Serien- und Inventarnummern); Norm und Kategorie kennt der Import nicht. Werte korrigiert man in der CSV (Knopf „Als CSV herunterladen“, Spalte „Nacharbeit-Nr.“ nicht ändern) und lädt sie als neue Liste hoch – die alten Zeilen werden dabei erledigt, auch zweimal hochgeladen entsteht nichts doppelt. **Offene Zeilen verfallen einen Monat nach dem Import** (danach verworfen, Werte gelöscht); eine vorher heruntergeladene CSV prüft solche Zeilen beim Hochladen wie neue – von Hand verworfene bleiben erledigt (Nacharbeit-Nr. leeren, um sie doch zu übernehmen). Gespeichert werden nur zugeordnete Spalten und nur, solange die Zeile offen ist; der Dateiname steht nur am Import und im Ordnerjournal; beim Löschen eines Kontos wird sein Name dort „(gelöschtes Konto)“. Ein Ordner mit offener Nacharbeit lässt sich nicht löschen.
- **Prüfanleitung aus der Strömipedia** (Phase 2 · L3) ist **seit dem 04.11.2026 entfernt** (Wunsch des Nutzers): keine Zeile „Prüfanleitung in der Strömipedia“ am Prüfformular, kein Dialog zur Seitenwahl, keine Einblendung in offenen Prüfungen; `GET /api/material/wiki/seiten` und `PUT /api/material/formulare/<id>/wiki` antworten 404, `formular.wiki`, `formular.wiki_aendern` und `pruefung.anleitung` gibt es nicht mehr, neue Formularversionen erben nichts. Die Spalte `mat_form.wiki_page_id` samt Index entfernt Schritt 37 (siehe „Aufräumen“); alte Journal-Einträge „Prüfanleitung (Strömipedia) geändert“ bleiben lesbar. Für Prüfanweisungen bleiben die Herstellerdokumente am Produkt (Art „Prüfanweisung“).
- **Verweise auf die Anleitung** (Wunsch vom 28.10.2026, Entscheidung „Nur wer lesen darf“): Die Materialablage verlinkt den Strömipedia-Artikel „Materialablage“ und seine Unterseiten – als „Mehr dazu in der Strömipedia“ am Ende von 28 Infos („i“; vier an Seitenüberschriften, drei neu: „Gemeldete Mängel“, „Laufende Prüfdurchgänge“, „Art“ im Ordnerdialog), als **„i“ an der Überschrift** jeder anderen Seite (15 Seiten und die Übersicht „Materialablage“; seit dem 02.11.2026 – Wunsch des Nutzers „Füge die Anleitungen einheitlich in einem i bei der Überschrift hinzu“ – statt des Textlinks „Anleitung“ dahinter und des blauen Hinweiskastens oben auf der Übersicht: ein Satz, worum es geht, und „Anleitung in der Strömipedia öffnen“; hat die Überschrift schon ein „i“, steht der Link dort als „Mehr dazu“), in der Hilfe-Box von „Echtheit prüfen“ und im Dialog **„Willkommen in der Materialablage“** beim allerersten Besuch der Übersicht (je Konto einmal, gemerkt in `mat_meta` als `willkommen:<Konto>`, ohne Schemaschritt; auf dev erst nach dem Hinweis „Entwicklungsserver“) mit „Später“ und „Anleitung lesen“ – wird die Übung angeboten, zusätzlich mit ihrem Satz und „Übung starten“ als Hauptaktion; dann folgt keine Übungskarte (Plan Phase 5d, F58, siehe „Einführungen“). Gefunden wird jede Zielseite zur Laufzeit über ihren **Titel** im Teilbaum unter der Seite „Materialablage“ (mit Unterseiten; nicht über die Adresse, die der ZIP-Import aus dem Titel bildet), ein Anker nur, wenn die Seite die Überschrift hat; sonst führt der Link an den Seitenanfang. **Es zählen nur Seiten, die für alle Angemeldeten freigegeben sind** (selbst oder über einen Abschnitt darüber) – die Wurzel und jede Themenseite, auch für Übersicht und Willkommen (Entscheidung des Nutzers vom 01.11.2026 nach der Sicherheitsprüfung: vorher konnte jeder Redakteur die Verweise mit einer eigenen, neueren Seite „Materialablage“ oder einer Unterseite mit kleiner `position` umlenken; freigeben darf nur die Wiki-Verwaltung, und in einem freigegebenen Abschnitt legt nur sie Seiten an). Der Artikel wird also **erst verlinkt, wenn die Wiki-Verwaltung ihn über „Teilen“ → „Für alle Angemeldeten freigeben“ (samt Unterseiten) freigegeben hat**; mehrere freigegebene Seiten „Materialablage“ mit Unterseiten: die neueste gewinnt. Zusätzlich wird jede Seite mit den Rechten der Strömipedia geprüft (Stufe in der Strömipedia samt Lesebeschränkung, ohne Stufe nur die für alle Angemeldeten freigegebenen Seiten): Was das Konto nicht lesen darf, im Papierkorb liegt oder fehlt, bekommt keinen Link – das „i“ behält seinen Text, das „i“ der Anleitung und das Willkommen entfallen. Die Tabelle Thema → (Seitentitel, Anker) steht nur in `app/material/services/anleitung.py` (`THEMEN`); ändert sich ein Titel oder eine Überschrift im Artikel, verschwindet der Link bzw. sein Anker still – `tests/test_mat_dokumente.py` gleicht die Tabelle mit dem Artikel ab, wenn er auf dem Rechner liegt. Alle Links öffnen einen neuen Tab.
  - **Strömipedia, Ankerplätze und Riegenkarten** (seit dem 01.11.2026, Freigabe des Nutzers: `planung/wiki-module/plan_anleitungsverweise.md`): die Anleitung als „i“ an der Überschrift (seit dem 02.11.2026, vorher der Textlink „Anleitung“ im Seitenkopf; `S.anleitung.kopf` in common.js liefert das „i“, das ins Element der Überschrift gehört) und „Mehr dazu in der Strömipedia“ am Ende der vorhandenen „i“ – kein Willkommen, kein Hinweiskasten. „Anleitung zum Editor“ im „⋯“ des Editors bleibt; „Anleitung zur Strömipedia“ im „⋯“ einer Seite ist am 02.11.2026 entfallen (Wunsch des Nutzers – die Anleitung steht im „i“ der Übersicht). Dieselben Regeln wie oben (Titel unter der Wurzel, Anker über die Kennung der Überschrift, **nur für alle Angemeldeten freigegebene Seiten** – die drei Artikel werden erst nach „Teilen“ → „Für alle Angemeldeten freigeben“ samt Unterseiten verlinkt –, nur wer lesen darf, fehlt die Seite, kein Link); die Suche steht allgemein in `app/anleitung.py` (`aufloesen`, eine Wurzel und eine Themen-Tabelle je Modul in `TABELLEN`), die Materialablage nutzt sie mit ihrer eigenen Tabelle unverändert. Die Seiten bekommen die Adressen als `data-anleitung`, die Oberfläche fragt über `S.anleitung` (common.js). Links öffnen einen neuen Tab – außer dem „i“ an der Übersicht der Strömipedia, das in der Strömipedia bleibt. Weil der Artikel „Strömipedia“ selbst in der Strömipedia liegt, zeigt dort kein Link auf die Seite, die gerade offen ist (gelesen oder bearbeitet). `tests/test_module_anleitung.py` gleicht die Tabellen mit den Artikeln unter `/home/harness/wiki-*/artikel` ab, wenn sie auf dem Rechner liegen. **Diese Titel und Überschriften dürfen sich in den Artikeln nicht ändern** (sonst verschwindet der Link bzw. führt an den Seitenanfang):
    - **Strömipedia** (Wurzel „Strömipedia“): Übersicht → „i“ an „Strömipedia“ auf „Strömipedia“; „⋯“ im Editor → „Anleitung zum Editor“ auf „Der Editor“; „i“ Papierkorb → „Papierkorb, Export und Import“ `#papierkorb`; „i“ Bearbeiten erlauben (Teilen) → „Teilen und Freigaben“ `#bearbeiten-erlauben`; „i“ Textfarbe → „Der Editor“ `#auswahlleiste`; „i“ Spalten einfügen → „Der Editor“ `#callouts-spalten-und-boxen`. Ohne Stufe in der Strömipedia (Lesemodus) gibt es dort keinen Link – die Lesemodus-Ansicht hat weder Seitenkopf noch „i“.
    - **Ankerplätze** (Wurzel „Ankerplätze“): Seitenleiste „Alben“ → „i“ am Titel auf „Ankerplätze“; Seitenleiste eines Albums → „Alben“ `#album-in-der-seitenleiste`; „i“ Album im Dialog „Album anlegen“ → „Alben“ `#album-anlegen`, in „Album bearbeiten“ → `#album-bearbeiten`. Die Karte selbst hat keinen Seitenkopf; in der Werkzeugleiste ist am Telefon kein Platz.
    - **Riegenkarten** (Wurzel „Riegenkarten“): Lehrgangsliste → „i“ an „Riegenkarten“ auf „Riegenkarten“; Lehrgangsseite → „i“ am Titel auf „Lehrgänge“ `#die-lehrgangsseite`; Katalogseite → „Prüfungsleistungen und Kataloge“ `#katalogseite`; „i“ an „Prüfungsleistungskataloge“ → dieselbe Seite `#pruefungsleistungskataloge`; „i“ Lehrgangsleitung und Referierende → „Lehrgänge“ `#leitung-und-referierende-eintragen`; „i“ Prüfungsleistungen aus Katalog → „Lehrgänge“ `#pruefungsleistungen-aus-einem-katalog`; „i“ Zeitansatz → „Bewertung“ `#stoppuhr`; „i“ Kriterienliste → „Prüfungsleistungen und Kataloge“ `#kriterienliste`; „i“ Datei (.xlsx) im Import → „Teilnehmerliste importieren“ `#was-der-import-erkennt`; „i“ eingefroren → „Mängel, Druckansichten und Lehrgangsergebnis“ `#eingefroren`. Die Druckansichten bekommen keine Adressen.
- **Austritt und Löschen**: Beim Austritt 1. die PSA zurücknehmen (Zuordnung lösen), 2. das Konto deaktivieren (seine Freigaben wirken dann nicht mehr), 3. nach Klärung offener Prüfungen löschen – der Dialog „Löschen“ nennt vorher, was im Modul folgt. Beim Löschen entfernt die Anwendung Freigaben und Zuordnungen (je mit Journaleintrag), setzt offene Entwürfe auf „(gelöschtes Konto)“ ohne Urkundennummer (die Reservierung hebt der Materialwart auf), nimmt den Namen aus Produktmeldungen und Suchprotokoll und löscht die Zeilen des Kontos im Erinnerungslog und im Mailfehler-Protokoll (Arbeitsdaten, sonst nach 13 Monaten weg). Festgeschriebene Prüfungen, Aussonderungen, Durchgänge, Rückrufe, Mangelmeldungen und das Journal behalten die Namen der Handelnden – Nachweis nach EN 365 (der Dialog „Löschen“ nennt die Zahl der Mangelmeldungen, die den Namen behalten). **Prüfnachweise werden unbefristet aufbewahrt** (Entscheidung des Betreibers vom 18.10.2026): Prüfungen samt Befunden, Befundfotos und Anhängen, Aussonderungen, Prüf-, Aussonderungs- und Sammelprotokolle, Durchgänge mit Geprüftem, das Journal und die Herstellerdokumente, die ein Protokoll nennt, löscht die Anwendung nie – auch nicht nach der Aussonderung oder mit dem Konto des Prüfers; Artikel, Ordner, Durchgänge und Kategorien, an denen ein Nachweis hängt, lassen sich nicht löschen. Verwerfen lassen sich nur offene Entwürfe. Betroffene (wer eine Freigabe hatte, wem etwas zugeordnet war) stehen im Journal nur unter einer Zufallskennung, die mit dem Konto verschwindet. Das ist **Pseudonymisierung, keine Anonymisierung**: Aus dem Zusammenhang (Zeitpunkt, wer gleichzeitig handelte) bleibt ein Rückschluss möglich. Die stündliche Sicherung `~/data.bak` (siehe „Daten und Sicherung“) hält nur den Stand der letzten vollen Stunde – Gelöschtes ist spätestens nach einer Stunde auch dort weg; weitere Kopien (etwa Snapshots des Hosters) halten es bis zu ihrer eigenen Frist. Vorschlag für das Verfahrensverzeichnis der Gliederung (abstimmen und juristisch prüfen lassen): Zweck Prüfnachweis der PSA und Materialverwaltung; Kategorien Konto, Rolle, Urkundennummer, Unterschrift, Zuordnung PSA ↔ Person, Freigaben, Suchprotokoll, Mangelmeldungen (Beschreibung, bis 3 Fotos ohne Ortsangaben, Melder, Zeitpunkt; unbefristet mit dem Artikel) – das Verzeichnis ausgegebener Lebensläufe (Kennung, Inventarnummer, Zeitpunkt, Prüfsummen) enthält keine Personendaten, wer abruft, wird nicht gespeichert –, Mails an Zugeordnete (Erinnerungen „Deine PSA“ abbestellbar, Sperrmitteilung nicht; auch an Konten ohne Modulstufe; Erinnerungslog 13 Monate; Mailfehler-Protokoll: Arbeitsdaten, 13 Monate, mit dem Konto gelöscht); Empfänger Verwalter und Prüfer des Ordners, Material-Verwaltung, Plattform-Verwaltung, die zugeordnete Person (nur ihre eigene PSA); Maßnahmen Pseudonymisierung der Betroffenen im Journal, Löschung des Kontos; Fristen: Suchprotokoll zwölf Monate, Sicherungen mit ihrer Frist (trägt der Betreiber ein), Prüfnachweise unbefristet, auch nach der Aussonderung (Entscheidung des Betreibers vom 18.10.2026 – die Begründung der unbefristeten Speicherung im Verfahrensverzeichnis bitte juristisch prüfen lassen).
- **Aufräumen** (Wunsch vom 04.11.2026; **Schema 37**): Spalten entfernter Funktionen fallen mit `ALTER TABLE … DROP COLUMN` (SQLite ≥ 3.35, kein Neuaufbau einer Tabelle): `mat_form.wiki_page_id` samt `idx_mat_form_wiki` (Prüfanleitung), `mat_product.wiki_page_id` (nie benutzt), `mat_folder.owner_user_id` (nie benutzt), am Artikel `parent_item_id` samt den Wächtern `mat_item_kein_teil*`, `lock_cause`, `set_lock_origin`, `set_pruefen` (Sets, seit Schema 26 leer), an der Produktmeldung `is_set` und `set_teile` (Set-Meldung – die Zeile „Teile laut Meldung“ entfällt), `mat_checklist_item.is_critical` (Marke „kritisch“, entfallen am 03.11.2026) und `users.mat_katalog` (Häkchen „Produktkatalogpfleger“, seit Schritt 10 ungelesen; nicht mehr in `db.MIGRATIONS`). **Bleiben** als Nachweis bzw. weil Schutz-Trigger sie nennen: `mat_product.is_set`, die Set-Spalten der Bestandteil-Liste, `mat_inspection.set_lauf_id` mit `mat_set_lauf` und `mat_set_protokoll_zeile`, `mat_inspection_result.is_critical` (Kopie in festgeschriebenen Befundzeilen); Journal-Beschriftungen alter Einträge ebenso. Das Startprotokoll nennt je Spalte, wie viele Zeilen einen Wert verloren (`grep "Schritt 37"`). Dazu fiel toter Code: `rechte.urkunde_fehlt`, der alte Pfad `POST /api/material/pruefungen/<id>/abschliessen` (heute nur `…/festschreiben`), `GET /api/wiki/watches` (Beobachten selbst bleibt), die unbenutzten Übungsbilder in `app/static/uebung/` und eine CSS-Regel ohne Erzeuger. Rückweg nur über die Sicherung (siehe „Daten und Sicherung“).
- **Sets als Ordner** (Rückbau der Set-Funktion, Wunsch vom 25.10.2026; **Schema 26**): Ein Set ist wieder ein Ordner der Art „Set“ (Rucksack, Kiste, Beutel) im Bestand – kein Katalogprodukt mit Teilen mehr. „Set anlegen“, Set-Artikel mit Teilen, „Set prüfen“, Teile tauschen, entnehmen oder einsetzen, „Stückliste übertragen“ und die Set-Meldung gibt es nicht mehr; „Fehlendes Produkt melden“ meldet nur ein Produkt. Herstellersets stehen als Produkt mit Bestandteil-Liste im Katalog (unten). Die Katalogdatei lehnt `"set": true` als Fehler dieses Produkts ab. Schritt 26 hat den Altbestand auf dev umgestellt: Teile sind eigene Artikel im selben Ordner (Gesperrte bleiben gesperrt, bis ein Prüfer frei prüft), Set-Produkte normale Produkte mit ihren Text-Positionen; festgeschriebene Set-Protokolle bleiben Datei und Prüfsumme. Einzelheiten und Rückweg: `CHANGELOG-Material.md`, „Rückbau der Set-Funktion“.
- **Set-Protokolle im Prüfdurchgang** (Wunsch vom 25.10.2026; **Schema 27**): Schließt man einen Durchgang regulär ab, bekommt jedes Set (Ordner der Art „Set“) unterhalb des Durchgangsordners, in dem mindestens ein Artikel geprüft wurde, zusätzlich zum Sammelprotokoll ein eigenes **Set-Protokoll** (T-<Jahr>-<Nr>) – „wie ein Durchgang nur für dieses Set“: alle Artikel darunter (auch die innerer Sets), Ergebnisübersicht, Prüfer dieses Sets mit Unterschrift, „Teil von Sammelprotokoll S-…“. Nicht beim Abbruch. Im Sammelprotokoll stehen die Artikel eines Sets zusammen unter Zwischenzeilen (je Set von außen nach innen, „(Fortsetzung)“ beim Rückweg in ein äußeres Set, „Außerhalb von Sets“ danach), dahinter das Verzeichnis der Set-Protokolle mit Prüfsumme. Die Durchgangsseite zeigt die Set-Protokolle und „Alle Protokolle (ZIP)“ (Sammelprotokoll, Set-Protokolle, Verzeichnis.csv – den Knopf gibt es nur bei Durchgängen mit Set-Protokollen; sonst genügt „Protokoll (PDF)“ neben der Überschrift „Sammelprotokoll“, die Einzelprotokolle stehen im Protokoll-ZIP des Ordners), die Ordnerseite eines Sets den Abschnitt „Set-Protokolle“ (bzw. „Set- und Sammelprotokolle“). Öffnen darf ein Set-Protokoll, wer den Durchgang sieht oder das Set lesen darf – auch nach dem Verschieben des Sets in eine andere Gliederung (vom Nutzer bestätigt); die Prüfseite erkennt es. Die PDFs entstehen vor dem kurzen Festschreiben ohne Schreibsperre – ein Abschluss mit vielen Sets hält die übrige Plattform nicht auf.
- **Produkte mit Bestandteil-Liste** (Wunsch vom 25.10.2026; **Schema 25**): Herstellersets kommen als normale Produkte mit einer Liste „Bestandteile“ (je Position Bezeichnung und Anzahl, nur Text, ohne Teil-Artikel); pflegen darf sie die Material-Verwaltung. Im Produktdialog hat jedes Produkt die Reiter „Produkt“ und „Bestandteile“; die Produktseite zeigt den Abschnitt „Bestandteile“ („Bestandteile bearbeiten“), die Artikelseite, Meine PSA und das Lebenslauf-PDF die Zeile „Bestandteile“. Jede Prüfung fragt je Position „vorhanden/fehlt“ ab (oder „n. z.“, wenn die Position an diesem Artikel nicht vorkommt – dann ohne Seriennummern) – „fehlt“ ist ein Mangel (Foto und Bemerkung). **Seriennummern der Bestandteile**: am Artikel je Stück freiwillig, beim Anlegen und bis zur ersten Prüfung direkt (Dialog „Bearbeiten“), danach trägt sie der Prüfer in der Prüfung ein (Protokoll „alt → neu“) oder man beantragt sie; die Suche findet den Artikel auch über sie, Rückrufe treffen Bestandteile nicht. Die Katalogdatei kennt `bestandteile` (Bericht „Bestandteil-Listen“; Vorlage `docs/material-katalog-bestandteile-vorlage.json`).
- Katalogimport für die Ergebnisse aus Phase 0: `flask --app "app:create_app()" material import-catalog datei.json` (Format in `CHANGELOG-Material.md`, Vorlage mit Kategorien und Normen in `docs/material-katalog-vorlage.json`). Prüfpunkte im Katalogformat: `gruppe`, `untergruppe` (seit Format 3), `text`, `art`, `pflicht`, `soll`; ein `kritisch` aus älteren Dateien wird seit dem 03.11.2026 ohne Fehler übergangen (nicht gespeichert, auch nicht geprüft), der Export schreibt es nicht mehr. Ein erneuter Import derselben Datei legt keine neue Formularversion an, nur weil ein vorhandenes Formular noch die alte Markierung trägt.
- **Katalog exportieren und importieren**: Katalog → „Katalog exportieren“ (oder `material export-catalog katalog.zip`) – ein ZIP im **Format 3** mit Kategorien, Produkten samt Bild und Herstellerdokumenten und den **aktiven Prüfformularen samt Zuweisungen** (je Formular des Pools mit aktiver Version genau diese, mit uid, Heimat, „standard_fuer“ und „zugewiesen“; auch mit DEMO-Kennzeichen und aktive Platzhalter der Skripte; ohne aktive Version keins), ohne DEMO-Kategorien und -Produkte, ohne Bestand, Prüfungen, Meldungen, Rückrufe und **ohne Journal** (keine Konten, Namen, Bearbeitungszeiten). Der Bericht im ZIP nennt die Formulare und welche hier DEMO bzw. Platzhalter sind. Auf der anderen Anlage Katalog → „Katalog importieren“: erst ein Probelauf mit Bericht (neu, geändert, unverändert, Warnungen zu vorhandenen Artikeln, Zuweisungen gesetzt/gelöst), dann „Übernehmen“ (oder `import-catalog katalog.zip --trocken`, danach ohne `--trocken`). Kategorien, Produkte und Formulare tragen eine dauerhafte Katalogkennung – umbenennen oder verschieben auf dev kommt als Änderung an, nicht als Dublette; ein Formular ohne bekannte Kennung findet der Import über den Titel in derselben Heimat (der Bericht nennt es mit seinen bisherigen Zuweisungen). Der Import **übernimmt nie ein DEMO-Kennzeichen** (auch kein Feld `demo` der Datei), nimmt ein führendes „DEMO“ aus Formulartiteln (groß oder klein geschrieben) und macht jedes Formular der Datei **aktiv** (eine neue Version, wenn Titel oder Prüfpunkte abweichen; ein zweiter Import ändert nichts). Für Zuweisungen ist **die Datei maßgeblich**: Für jedes Formular und jede Kategorie bzw. jedes Produkt der Datei gilt danach genau, was sie sagt – eine Zuweisung hier, die sie nicht nennt, wird gelöst; Zuweisungen zwischen Formularen und Zielen, die es nur hier gibt, bleiben (eine Datei ganz ohne Formulare löst so die Zuweisungen ihrer Kategorien und Produkte – der Bericht warnt und nennt sie). **Wechselt ein Produkt die Kategorie** (seit 09.11.2026 gemeldet, am Import selbst ändert sich nichts): je Produkt mit Artikeln (ausgesonderte zählen nicht) eine Warnung – alte → neue Kategorie (der gemeinsame Oberpfad einmal: „„Schlingen“ → „Textilmaterial“ (unter „…“)“), Zahl der Artikel im Bestand, eine dabei gelöste Zuweisung an das Produkt und was danach gilt: kein Prüfformular mehr (die Artikel lassen sich nicht prüfen), ein anderes, dasselbe oder (bisher keins) eins; verglichen wird, was vor dem Lauf galt, mit dem Stand nach allen Zuweisungen der Datei. Produkte ohne Artikel bekommen keine Warnung (die Zeile „geändert (Kategorie)“ bleibt). **Verschiebt die Datei eine Kategorie** unter eine andere Oberkategorie (nur mit Kennung, etwa ein Katalog-Export; Feinschliff vom 09.11.2026), gilt dasselbe: Zuweisungen, die danach außerhalb der Heimat ihres Formulars lägen, werden gelöst (Z6) und zählen unter „gelöst“, die Warnung „verschoben „alt“ → „neu“ – betrifft n Artikel im Bestand“ der Kategorie nennt zusätzlich, was aus den Prüfformularen der Artikel darunter wird und welche Zuweisungen gelöst werden, die Zusammenfassung „n Kategorien werden verschoben – darin m Produkte mit Artikeln im Bestand …“. Ein Produkt darunter, das in derselben Datei selbst die Kategorie wechselt oder unter einer weiteren verschobenen Kategorie steht, zählt nur bei seiner eigenen Warnung bzw. der inneren Kategorie – die Warnung sagt dann „betrifft n Artikel im Bestand, davon m mit eigener Warnung“; als alter Pfad steht immer der vor dem Import (auch bei gelösten Zuweisungen an eine Kategorie), auf die oberste Ebene heißt es „→ oberste Ebene“. Im Dialog steht alles, was vorhandene Artikel betrifft, in **einem** gelben Kasten „Achtung“ gleich unter dem Stand (vor Tabelle und „Übernehmen“): oben die Zusammenfassung, darunter je alte → neue (bzw. verschobene) Kategorie eine Zeile mit Zahl der Produkte und Artikel und der Folge für die Prüfformulare, die Formulare und Produkte aufklappbar unter „Einzelheiten“, danach die übrigen Warnungen (Prüfintervall, Lebensdauer); die Kommandozeile gibt die Warnungen weiter je Produkt bzw. Kategorie aus. Ist mindestens ein Produkt mit Artikeln betroffen oder nimmt eine neu angelegte Kategorie Produkte aus einer bestehenden auf, heißt der Kasten „Achtung – Produkte wechseln die Kategorie“ (nur verschobene Kategorien: „Achtung – Kategorien werden verschoben“, sonst „Achtung – betrifft vorhandene Artikel“) und beginnt mit der Zusammenfassung (Produkte, davon mit Artikeln, Artikel ohne bzw. mit anderem Prüfformular, gelöste Produkt-Zuweisungen; im Probelauf „wechseln“, nach dem Speichern „haben gewechselt“ – ebenso die Warnungen je Produkt: „wird gelöst“, „künftig gilt“ bzw. „wurde gelöst“, „jetzt gilt“) und im zweiten Fall dem Hinweis auf eine ältere Datei mit einem früheren Kategorienamen (siehe „Kategorie im Katalog umbenennen“); steht der Kasten im Dialog nicht ganz im Bild (Telefon, „Übernehmen“ klebt unten), rollt der Dialog den Bericht beim Anzeigen nach oben. Beim Anzeigen eines fertigen Berichts kommt der Fokus auf dessen Stand („Probelauf – noch nichts gespeichert.“; nach Klick oder Tipp ohne Ring), nach Esc zurück auf den Knopf, der den Dialog geöffnet hat; nach „Übernehmen“ lädt die Seite beim Schließen neu und setzt den Fokus auf „Bericht ansehen“. Die Kommandozeile gibt die Sätze als erste „ACHTUNG“-Zeilen aus. Zuweisungen, die ein solcher Wechsel löst (Entscheidung Z6), zählen unter „gelöst“ mit („davon n durch Kategoriewechsel“ bzw. „durch verschobene Kategorien“). Sonst löscht der Import nichts: `"bestandteile": []` leert eine Bestandteil-Liste, `"artikel_laenge": false` nimmt das Häkchen weg. Ältere Dateien (Format 1/2) kommen weiter herein: ein Formular mit `kategorie` wird deren Standard, eins mit `produkt` kommt in den Pool der Kategorie des Produkts und wird ihm zugewiesen, `formular_von` (Schema 35) wird die Zuweisung an das Formular der Quelle. Ein Formular hier schreibt eine solche Datei nur um, wenn es allein diesem Ziel gilt (beim Produkt auch den Produkten, die es laut derselben Datei übernehmen); gilt es auch anderswo (Standard, weitere Produkte), kommt ein neues in den Pool und das geteilte bleibt unverändert – der Bericht sagt es und nennt bei jeder neuen Version, wofür das Formular bisher galt. Für die Produktion siehe „Inbetriebnahme in der Produktion“: dev exportieren, dort importieren.
- **Katalogimport im Hintergrund** (24.10.2026): Probelauf und Übernehmen laufen als Auftrag auf dem Server. Der Dialog lädt die Datei hoch (mit Fortschritt), zeigt dann Phase und Zahlen („Datei prüfen“, „Probedurchgang“, „Dateien ablegen n von m“, „Datenbank schreiben“) und am Ende den Bericht; „Übernehmen“ nimmt die Datei des Probelaufs (sie liegt eine Stunde bereit, kein zweiter Upload). Der Dialog darf zu – oben auf der Katalogseite steht ein laufender oder am selben Tag beendeter Import mit „Stand ansehen“ bzw. „Bericht ansehen“. Es läuft immer nur ein Katalogimport (ein zweiter Start bekommt die Meldung mit dem laufenden). Endet der Server mitten im Lauf (Neustart, Deploy), zeigt der Auftrag nach spätestens 30 s „abgebrochen“. Die Datenbank schreibt der Import ganz oder gar nicht; schon abgelegte Bilder und Dokumente räumt der Server weg – höchstens die eine Datei, die er im Moment des Abbruchs gerade schrieb, kann unter `media/material` liegen bleiben (mit nichts verknüpft, nie angezeigt; ein Dokument heißt nach seinem Inhalt und wird beim nächsten Lauf wiederverwendet). Brach ein „Übernehmen“ ab, bevor es gespeichert hatte, liegt die Datei des Probelaufs wieder eine Stunde bereit und „Übernehmen“ geht noch einmal; sonst zeigt ein neuer Probelauf mit derselben Datei, ob noch etwas fehlt. Vor dem Hochladen fragt der Dialog, ob schon ein Import läuft, und lädt dann gar nicht erst hoch; nach 100 % steht „Datei wird abgelegt …“, bis der Server antwortet – wer da schließt, bricht nichts mehr ab. Ein neuer Import löscht die Datei eines älteren Probelaufs (dessen „Übernehmen“ ist damit überholt); reicht der Platz auf dem Server nicht für die Datei plus 64 MB Reserve, lehnt er mit 507 und den Zahlen ab. Der Auftrag nennt das Konto, das ihn gestartet hat, nur über den pseudonymen Kontoverweis wie das Journal – nach dem Löschen des Kontos steht dort „(gelöschtes Konto)“, und niemand sonst kann seinen Probelauf übernehmen (Nachbesserung nach der Sicherheitsprüfung, 24.10.2026). Zwischendaten liegen unter `data/katalog-import/` (nur für den Container lesbar, nach 7 Tagen weg). Die Zeitgrenze des Reverse-Proxys gilt für den Import nicht mehr, nur noch für das Hochladen selbst. Die Kommandozeile bleibt synchron.
- **Update auf Schritt 18 (Herstellerdokumente einmal je Inhalt, 22.10.2026)**: Beim ersten Start danach führt die Anwendung die vorhandenen Dokumentdateien unter `media/material/dok` einmal zusammen – jede bekommt den Namen ihrer Prüfsumme (aus der Datei gerechnet, nicht aus der Datenbank), gleiche Inhalte werden eine Datei, die Datenbank bekommt die neuen Namen samt Prüfsumme und Größe; die alten Namen verschwinden erst nach dem Commit; ein Abbruch vor dem Commit lässt beide Namen stehen und der nächste Start holt es nach, ein Abbruch danach lässt die alten Namen als Dateien ohne Zeile zurück, die der nächste Start aufräumt. Das Log sagt dann einmal `Herstellerdokumente einmal je Inhalt (Schritt 18): N Dateien → M, X MB frei; …`. Eine Zeile, deren Datei fehlt, behält ihren Namen und steht als Warnung im Log (`Dokumentdatei fehlt unter media/material/dok: …`). Jeder spätere Start räumt den Ordner unter `media/material/dok` nur noch auf: Dateien ohne Zeile, deren Inhalt unter seinem Inhaltsnamen liegt, und Zwischendateien (Name mit Punkt davor) älter als ein Tag gehen weg (`media/material/dok aufgeräumt: …` als Info); andere Dateien ohne Zeile bleiben liegen und stehen als Warnung im Log (`media/material/dok: n Dateien ohne Zeile (x MB) – sie bleiben liegen …`) – dann nachsehen, was da liegt (22.10.2026). Ist `media/material/dok` beim Start nicht erreichbar, geschieht nichts, die Anwendung startet trotzdem, und das Log warnt (`… nicht erreichbar – die Zusammenführung … wartet auf den nächsten Start`). Von Hand, mit Bericht (Dateien und Bytes vorher/nachher, fehlende Dateien, Dateien ohne Zeile, entfernte Zwischendateien): `docker compose exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material dok-zusammenfuehren --probe` (rechnet nur) bzw. ohne `--probe`. Vorher wie immer die stündliche Sicherung abwarten oder `data/` sichern.
- **Inbetriebnahme in der Produktion**: siehe den eigenen Abschnitt [„Inbetriebnahme in der Produktion (erster Merge dev → main)“](#inbetriebnahme-in-der-produktion-erster-merge-dev--main) – Sicherung, Merge, Kontrolle, Gliederungen und Stufen, Katalog-ZIPs, Erinnerungsmails zuletzt. Wo es schon Gliederungen gibt (dev), hat die Migration aus den Stufen aus Phase 1 Freigaben gemacht (Schritt 8) und danach die Stufen gesetzt (Schritt 10: bisherige Produktkatalogpfleger und die Plattform-Verwaltung werden Material-Verwaltung, wer eine Stufe, eine Freigabe oder das Häkchen „Prüfer“ hat, wird Mitglied); befristete Prüffreigaben externer Prüfer laufen bis zum 31.12. des Folgejahres und kündigen sich per Erinnerungsmail an.

## Schnellstart

```bash
cp .env.example .env        # BASE_URL, ADMIN_EMAIL, ADMIN_PASSWORD setzen
mkdir -p data && sudo chown -R 1000:1000 data   # der Datenordner gehört dem Nutzer im Container
docker compose up -d --build
```

Danach läuft die Anwendung auf `http://127.0.0.1:8080`.

> **Beim ersten Ausprobieren ohne HTTPS unbedingt `COOKIE_SECURE=false` in die `.env` schreiben.**
> Sonst markiert die Anwendung das Sitzungscookie als `Secure`, der Browser verwirft es auf einer
> HTTP-Seite – die Anmeldung meldet Erfolg und man landet trotzdem wieder auf der Anmeldeseite.
> Im Protokoll (`docker compose logs`) steht dann ein entsprechender Hinweis. Hinter einem
> Reverse-Proxy mit TLS bleibt `COOKIE_SECURE=true` richtig; der Proxy muss `X-Forwarded-Proto`
> mitschicken (Caddy tut das von sich aus).

Läuft der Container, aber die Seite lädt nicht, hilft `docker compose logs` weiter; `docker compose ps` zeigt außerdem, ob der Healthcheck grün ist.

Beim Bauen lädt der Container die JavaScript-Bibliotheken (Leaflet, Leaflet.markercluster, marked, DOMPurify, Toast UI Editor) in festen Versionen herunter und prüft jede Datei gegen `vendor.sha256`; zur Laufzeit ist außer den Kartenkacheln kein fremder Server nötig. Einzige Ausnahme ist die deutsche Sprachdatei des Editors: sie hat eine eigene Prüfsumme im Dockerfile und darf fehlen – dann läuft der Editor auf Englisch weiter.

## Betrieb hinter strömis.de

Der Container spricht nur HTTP auf Port 8080. TLS und die Umlaut-Domain übernimmt ein Reverse-Proxy, z. B. Caddy:

```
strömis.de, xn--strmis-yxa.de, wiki.strömis.de, wiki.xn--strmis-yxa.de {
    encode zstd gzip
    reverse_proxy 127.0.0.1:8080
    request_body {
        max_size 5GB
    }
}
```

**Komprimieren und Zwischenspeichern** (02.12.2026, Packen seit dem Audit vom 07.12.2026): Die Anwendung packt ihre
statischen Textdateien selbst (`app/statisch.py`): CSS, JavaScript, SVG, JSON und Text unter `/static/` und
`/static/material/` gehen mit gzip hinaus, wenn der Browser es annimmt – je Datei einmal je Prozess gepackt und im
Speicher gehalten, neu bei geänderter Datei. Die eigenen CSS-Dateien gehen dazu ohne Kommentare und Leerzeilen hinaus
(die Dateien im Repository bleiben, wie sie sind). Eine Seite der Materialablage lädt so beim ersten Aufruf rund 0,5 MB
Text statt 1,7 MB. Nicht gepackt werden Bilder, Schriften und andere schon gepackte Formate, Dateien unter 1 kB und
Teilabrufe (Range). Am Proxy ist dafür nichts einzustellen.

Seiten (HTML) packt der Proxy wie bisher; die JSON-Antworten der Schnittstelle gehen ungepackt hinaus, solange der Proxy
sie nicht packt. Wer auch sie packen will (`encode zstd gzip` bei Caddy packt alles), trägt in nginx (auch OpenResty
bzw. Nginx Proxy Manager, dort beim Proxy-Host unter „Advanced“) ein – nötig ist es nicht mehr, und doppelt gepackt
wird nichts (nginx fasst Antworten mit `Content-Encoding` nicht an):

```
gzip on;
gzip_vary on;
gzip_proxied any;
gzip_min_length 1024;
gzip_types text/css application/javascript text/javascript application/json application/manifest+json image/svg+xml;
```

Prüfen: `curl -sI -H "Accept-Encoding: gzip" https://xn--strmis-yxa.de/static/css/app.css | grep -i content-encoding`
muss `gzip` zeigen (auch ohne die Zeilen oben). Zwischenspeichern regelt die Anwendung ebenfalls selbst: Jede Adresse unter
`/static/`, die eine Seite über `url_for` baut, trägt einen Stempel aus der Prüfsumme der Datei (`?v=…`); mit dem
aktuellen Stempel darf der Browser die Datei ein Jahr behalten (`Cache-Control: public, max-age=31536000, immutable`)
und fragt bei einem Seitenwechsel nicht mehr nach. Ändert ein Deploy eine Datei, ändert sich ihre Adresse. Ohne oder mit
einem anderen Stempel bleibt es beim Nachfragen (`no-cache`); die gepackte und die ungepackte Fassung haben je einen
eigenen `ETag`, `Vary: Accept-Encoding` steht an beiden. Der Proxy darf diese Kopfzeilen nicht überschreiben.

**Nur über HTTPS (HSTS)** (Audit vom 04.12.2026, B8; aus der Anwendung seit dem Audit der Produktion vom 07.12.2026):
Die Anwendung setzt `Strict-Transport-Security: max-age=31536000` selbst – auf jede Antwort zu einer Anfrage, die über
HTTPS kam (hinter dem Proxy erkennt sie das an `X-Forwarded-Proto: https`, wie beim Sitzungscookie), ohne
`includeSubDomains` (dev.strömis.de und andere Unterdomains zieht sie nicht mit) und ohne `preload`. Über einfaches
HTTP (lokal, `COOKIE_SECURE=false`) steht die Zeile nicht da. Am Proxy ist dafür nichts mehr einzustellen; wer sie
dort schon gesetzt hat (Caddy `header Strict-Transport-Security …`, Nginx Proxy Manager „HSTS Enabled“, nginx
`add_header Strict-Transport-Security …`), nimmt sie heraus – sonst stünde sie doppelt in der Antwort (der Browser
wertet dann nur die erste). Prüfen: `curl -sI https://xn--strmis-yxa.de/ | grep -i strict-transport` muss genau eine
Zeile zeigen.

**Ladegewicht** (Audit vom 04.12.2026, Phase 1 des Maßnahmenplans): Das Abbild `python:3.12-slim` bringt keine
`mime.types` mit – `.webp`, `.woff2`, `.m4a`, `.docx` und einige Endungen mehr gingen deshalb als
`application/octet-stream` hinaus. `app/statisch.py` (`MEDIENTYPEN`) trägt sie beim Start nach, für `/static/` und
`/media/`. Strömipedia und Riegenkarten laden den Editor (Toast UI, rund 720 kB) erst, wenn jemand bearbeitet
(`app/static/js/editor-laden.js`); zum Lesen kommt er nicht mehr mit. Das Produktbild der Materialablage (180 px) lädt
eine 400-px-Fassung (`/media/material/mittel/…`, entsteht beim ersten Abruf aus der Web-Fassung) statt der Web-Fassung mit
1800 px. Große Artikel-PNGs der Strömipedia (ab 150 kB) bekommt ein `<img>` als WebP (`Sec-Fetch-Dest: image` und
`Accept: image/webp`; entsteht beim ersten Abruf unter `media/wiki_webp/`, nur wenn sie höchstens 70 % wiegt) – die Datei
selbst, Verweise, Export, PDF, Zuschneiden und „Original öffnen“ bleiben beim PNG. Jede Seite der Strömipedia bringt Breite
und Höhe ihrer Bilder mit (`bildmasse`); die Leseansicht schreibt sie an das `<img>`, der Platz steht, bevor das Bild
geladen ist.

**Bildmaße und schmalere Artikelbilder** (Audit vom 07.12.2026, A3): Jedes `<img>` der Anwendung trägt `width` und
`height` – den Kasten aus dem CSS, wo er fest ist (Vorschaubilder der Listen, Produktbild, Ordnerfoto), sonst die Maße
der Fassung (256 px für Vorschau- und Profilbilder, die Web-Fassung in der Großansicht, die Datei beim Zeichen der
Kopfleiste); die Kacheln der Karte bekommen sie beim Anlegen. Ausnahmen: Unterschriften (Maße nicht bekannt) und ein
Artikelbild mit Breite in % (bekommt sein Seitenverhältnis als Stil). Ein Artikelbild der Strömipedia, das breiter ist
als nötig, nennt dem Browser über `srcset` schmalere Fassungen: `/media/wiki/<Bild>?b=400`, `?b=1000`, `?b=1800` (die
Breiten der vorhandenen Größen – mittlere Fassung, Slideshow, Web-Variante). Sie entstehen beim ersten Abruf als WebP
unter `media/wiki_webp/<Bild>.<Breite>.webp`, mit den Rechten des Bildes und nur für ein `<img>` mit `Accept:
image/webp`; die Medienpflege räumt sie mit dem Bild weg. Welche Fassung lädt, entscheidet der Browser nach
Anzeigebreite (gemessen in `markdown.js`, auch in Tabellen und am Telefon) und Pixeldichte. Die Datei selbst, die
Großansicht, Export und PDF bleiben beim Bild.

Beide Hostnamen zeigen auf denselben Container: Anfragen mit dem Host `wiki.strömis.de` (`PUBLIC_HOST`) landen intern unter `/oeffentlich/…` – seit dem 01.11.2026 (kein Wiki ohne Anmeldung mehr) nur noch eine Weiterleitung zur Anmeldung auf `BASE_URL` mit Rücksprung in die Strömipedia (angemeldet gleich zur Seite); die Sitzung gilt nur auf der Hauptadresse. Alte Links auf die Subdomain bleiben so gültig; wer sie nicht mehr braucht, kann `wiki.*` aus dem Caddy-Block nehmen (dann laufen alte Links ins Leere). Dafür braucht die Subdomain einen DNS-Eintrag und ein Zertifikat (Caddy holt es automatisch).

Uploads bis 5 GB: bei nginx/Traefik `client_max_body_size`/`maxRequestBodyBytes` und die Timeouts entsprechend erhöhen (Gunicorn im Container wartet bis zu 60 Minuten). Der Katalogimport (Materialablage) wartet seit dem 24.10.2026 nicht mehr auf das Ende des Imports: Nach dem Hochladen kommt die Antwort sofort, der Import läuft im Hintergrund – die Antwort-Zeitgrenze des Proxys spielt für ihn keine Rolle mehr, nur die für den Upload. Der Container wertet `X-Forwarded-Proto/For/Host` aus (ProxyFix), damit Links und sichere Cookies stimmen. `docker-compose.yml` veröffentlicht Port 8080 auf allen Schnittstellen, damit auch ein Proxy auf einem anderen Rechner ihn erreicht. Wer den Container direkt erreicht, könnte diese Kopfzeilen selbst setzen und damit die Anmeldebremse je IP umgehen – und Docker öffnet Ports an einer `ufw`-Firewall vorbei. Den Port deshalb in der Firewall des Anbieters nur für den Proxy freigeben; läuft der Proxy auf demselben Host, genügt `"127.0.0.1:8080:8080"` in der Compose-Datei. Der Container läuft ohne Capabilities und ohne Rechtegewinn (`cap_drop`, `no-new-privileges`), und sein Wurzeldateisystem ist schreibgeschützt (`read_only`): Beschreibbar bleiben nur das Datenvolumen `/data` und ein flüchtiges `/tmp` für Gunicorns Prozess-Lebenszeichen, den Schriften-Zwischenspeicher von Fontconfig und die Zwischendateien von WeasyPrint beim Erzeugen eines Protokolls (je Protokoll einige 100 kB, danach gelöscht).

Nach einem Update gilt: Wer die Anwendung im Browser offen hat, lädt die Seite einmal neu. Ein Reiter, der noch die alten Skripte ausführt, spricht sonst weiter mit der alten Schnittstelle – im schlimmsten Fall legt jeder seiner Zwischenstände eine eigene Fassung im Verlauf an.

### Automatisches Deployment

Die Pipeline seit dem 08.12.2026, vom Pull Request bis zur Produktion:

1. **Pull Request** (gegen `main` oder `dev`): `tests.yml` lässt die ganze Suite in vier Teilen laufen und baut und
   startet das Docker-Image („Tests bei jedem Pull Request“ unten). Die Pflichtprüfung `Tests` hält den Merge an, bis
   alles grün ist; Auto-Merge führt danach von selbst zusammen.
2. **Merge nach `main`:** `tests.yml` läuft noch einmal auf dem Merge-Commit – das ist der Stand, der wirklich
   ausgerollt wird (der Pull Request war gegen einen älteren `main` geprüft).
3. **Produktion:** `.github/workflows/deploy.yml` startet erst, wenn dieser Lauf grün ist (`workflow_run`), und rollt
   genau diesen Commit aus. Rot oder abgebrochen: kein Deploy, nur eine Warnung im Lauf „Deploy“.
4. **Entwicklung:** Danach wird `dev` auf denselben Commit vorgespult und `dev.strömis.de` ausgerollt. Hat `dev`
   eigene Commits, bleibt es stehen (Warnung „dev nicht nachgezogen“) – dann `main` von Hand in `dev` mergen.

Ein Push nach `dev` (Pull Request gegen `dev`, Vorspulen von Hand) rollt `dev.strömis.de` sofort aus; „Run workflow“
rollt den gewählten Zweig ohne Warten auf Tests aus (Notweg). Andere Zweige werden nie ausgerollt.

Ausgerollt wird in `.github/workflows/ausrollen.yml` per SSH auf dem VPS, `main` in den Klon unter `DEPLOY_PATH`,
`dev` in den eigenen Klon (siehe unten): Klon auf den geprüften Commit vorspulen, das laufende Image als `:vorher`
merken, `docker compose up -d --build --remove-orphans` – der Build läuft auf dem VPS selbst, ohne Umweg über eine
Registry –, dann bis zu 90 s auf `/healthz` im Container warten (zweimal im Abstand von 5 s). Erst wenn die App gesund
ist, räumt `docker image prune -f` auf. Wird sie nicht gesund, gehen Klon und Image auf den vorigen Stand zurück und
der Lauf wird rot; die Seite bleibt erreichbar. Grenze: Hat der neue Stand beim Start schon das Datenbankschema
gehoben, läuft der alte Code auf dem neuen Schema – wird auch er nicht gesund, sagt der Lauf das ausdrücklich, und es
muss jemand von Hand auf den VPS.
Vorher prüft er, dass `data/` dem Nutzer 1000 gehört; sonst bricht er ab, und der laufende
Container bleibt stehen, statt durch einen ersetzt zu werden, der beim Start an fehlenden Schreibrechten stirbt.
Läuft gerade schon ein Deploy (auch der anderen Umgebung), wartet ein zweiter statt parallel zu starten. Die SSH-Action ist auf einen festen
Commit gepinnt (Kommentar `# v1` daneben): Ein wanderndes Tag könnte sonst anderen Code mit dem Deploy-Schlüssel
ausführen; zum Heben den neuen Commit eintragen.

Einmalige Einrichtung:

1. Auf dem eigenen Rechner ein eigenes Schlüsselpaar nur für dieses Deployment erzeugen (nicht den persönlichen
   Schlüssel verwenden): `ssh-keygen -t ed25519 -C "github-actions-deploy" -f deploy_key -N ""`.
2. Den öffentlichen Teil (`deploy_key.pub`) auf dem VPS in `~/.ssh/authorized_keys` des Deploy-Nutzers eintragen.
3. Im GitHub-Repository unter **Settings → Secrets and variables → Actions** anlegen:
   - `DEPLOY_HOST` – Adresse des VPS
   - `DEPLOY_USER` – SSH-Nutzer auf dem VPS
   - `DEPLOY_SSH_KEY` – Inhalt der privaten Schlüsseldatei (`deploy_key`)
   - `DEPLOY_PATH` – absoluter Pfad zum Klon dieses Repositories auf dem VPS (dort liegt `docker-compose.yml`)
   - `DEPLOY_PATH_DEV` – nur nötig, wenn der Klon der Entwicklungsumgebung nicht neben dem der Produktion
     liegt (Vorgabe: `DEPLOY_PATH` mit `-dev` dahinter, siehe „Entwicklungsumgebung“)
   - `DEPLOY_PORT` – nur nötig, wenn SSH dort nicht auf Port 22 läuft
4. Auf dem VPS sicherstellen, dass der Deploy-Nutzer `git pull` im Repository ohne Rückfrage ausführen kann (bei
   einem privaten Repository braucht der VPS selbst einen eigenen, lesenden Zugang zu GitHub – z. B. ein weiteres
   Deploy-Schlüsselpaar, auf GitHub unter **Settings → Deploy keys** des Repositories hinterlegt) und Mitglied
   der Gruppe `docker` ist (`docker compose` ohne `sudo`).

Bis diese Secrets gesetzt sind, schlägt der Workflow beim ersten Lauf fehl – manuelles Deployment per SSH
funktioniert unverändert genauso wie bisher.

### Tests bei jedem Pull Request

`.github/workflows/tests.yml` (seit dem 20.11.2026) lässt die ganze Testsuite bei jedem Pull Request (auch gegen
`dev`), bei jedem Push nach `main` und von Hand über „Run workflow“ laufen – seit dem 08.12.2026 mit demselben Skript wie
lokal, `scripts/tests.py` (unter „Entwicklung ohne Docker“): jede `tests/test_*.py` als eigenes Skript, je Kern eine
gleichzeitig, höchstens 15 Minuten je Datei. Ein Push nach `dev` löst keinen Lauf aus – `dev` bekommt `main` per
Vorspulen, derselbe Commit ist dort schon geprüft. Die Suite läuft in vier Teilen auf vier Runnern zugleich (Job
„Teil 1“ … „Teil 4“): Seit dem 08.12.2026 verteilt `--teil K/4` die Dateien nach ihrer Laufzeit
(`tests/laufzeiten.json`, gemessen in GitHub Actions; neue Dateien zählen 60 s) statt reihum nach Namen, die langen
zuerst – die Teile sind gleich lang (je rund 25 min Rechenzeit), vorher lagen sie zwischen 20 und 31. Eine rote Datei läuft
einmal allein nach: Grün allein heißt „wackelig“ – der Lauf bleibt grün, die Datei steht als Warnung im Lauf und in der
Zusammenfassung; rot allein bleibt rot. Die Protokolle aller Dateien liegen sieben Tage als Artefakt `testlogs-teil-K`
am Lauf. Der Job „Docker-Image“ baut das Image wie der VPS, startet es mit denselben Schutzschaltern wie
`docker-compose.yml` (nur lesbar, ohne Rechte, Wegwerf-`.env`) und wartet auf `/healthz` – ein Fehler im Dockerfile oder
beim Start fällt so vor dem Merge auf. Der Job „Tests“ sammelt veraPDF, die Teile und das Image ein – er ist die
Pflichtprüfung, und auf `main` löst sein Grün den Deploy aus.

Was `scripts/tests.py` für alle Testdateien gleich einrichtet (seit dem 08.12.2026, Abschnitt „Testabdeckung und
Laufzeit“ im CHANGELOG): `tests/lauf/sitecustomize.py` kommt über `PYTHONPATH` in jeden Testprozess und hasht Passwörter
mit einer Runde PBKDF2 statt scrypt – die Suite legt Hunderte Konten an, scrypt kostete je Konto 0,13 s und in den
schweren Dateien rund die Hälfte der Laufzeit; App und Produktion bleiben bei scrypt (`--echtes-hashing` schaltet es
auch für die Tests ab). Im Browser-Helfer (`tests/einfuehrung_browser.py`) gelten Wartefristen ab 5 s mindestens 15 s
(ein grüner Test wartet nur, bis die Bedingung stimmt); `Seite.warte` wertet ein gefundenes Element (über CDP ein leeres
Objekt) als gefunden, `Seite.dialoge_zu()` und `Seite.verlauf_ruhig()` warten nach dem Schließen eines Dialogs, bis
dessen Schritt zurück im Verlauf gelaufen ist (statt fester Pausen), und `Umgebung.seite(…, angebot=False)` lässt das
Übungsangebot schweigen, wo ein Test etwas anderes prüft. Dazu kommen Python 3.12 wie im Image, die Systempakete für
WeasyPrint, ffmpeg und für die Tests allein pytest 9.1.1 und poppler-utils – `test_pruefungen_import` nimmt
`pytest.raises` auch als Skript, und `pdf_seiten` liest Protokolle mit `pdftotext` (ohne fiele es auf pypdf zurück,
das Leerzeichen vor Satzzeichen setzt); ins Image gehört beides nicht. Die Browser-Tests und die Prüfstände
`tests/*.html` (`tests/test_pruefstaende_html.py`) laufen seit dem 20.11.2026 mit: mit `tests/cdp_treiber.py` und dem
Google Chrome des Runners – fehlt es, scheitert der Lauf, statt sie still zu überspringen. Seit dem 21.11.2026 prüft
veraPDF die PDFs der Materialablage auch dort als PDF/A (auf dem Entwicklungsrechner `st-vera`): Version und Bezug
stehen in `tests/verapdf/pom.xml` (Maven Central), den Aufruf bekommen die Tests in `VERAPDF`
(`mat_welt.pdfa_pruefer`). Geholt wird es einmal je Lauf im Job „veraPDF holen“; die Teile bekommen es als
Artefakt von GitHub (Maven Central drosselt Runner mit HTTP 429 – dann den Lauf mit „Re-run failed jobs“ neu starten). Weiter nur auf dem Entwicklungsrechner laufen die Migrationen aus der Kopie einer
Datenbank auf Stand 7 (`MATERIAL_KOPIE_STAND_7`) und die Abgleiche mit den Wiki-Artikeln unter `/home/harness` – sie
melden „übersprungen“ bzw. entfallen still. Rote Dateien stehen am Ende des Logs mit ihrem Protokoll zum Aufklappen. Die
Actions sind wie beim Deploy auf feste Commits gepinnt.

Damit ein Pull Request erst mit grünen Tests nach `main` (und damit in die Produktion) geht – auch mit Auto-Merge:
unter **Settings → Rules → Rulesets** eine Regel für `main` mit „Require status checks to pass“ und dem Check
`Tests` anlegen (er steht zur Auswahl, sobald der Workflow einmal gelaufen ist), dann unter **Settings → General →
Pull Requests** „Allow auto-merge“ einschalten. Auch ein direkter Push nach `main` geht erst nach grünen Tests in die
Produktion (`deploy.yml` wartet auf den Lauf auf `main`).

### Entwicklungsumgebung (dev.strömis.de)

Der Zweig `dev` läuft genauso wie die Produktion, nur getrennt: eigener Klon auf demselben VPS, eigene `.env`,
eigene Daten, eigener Container `stroemis-dev` auf Port 8008, erreichbar unter `https://dev.strömis.de`
(`dev.xn--strmis-yxa.de`). Jeder Push auf `dev` rollt dort automatisch aus, und nach jedem Deploy der Produktion
zieht `dev` von selbst auf `main` nach (siehe „Automatisches Deployment“); was nur für `dev` gedacht ist, kommt als
Pull Request gegen `dev`. Die Entwicklung beginnt mit leeren Daten und schickt Mails mit „(DEV)“ im
Absendernamen.

Nach jeder Anmeldung zeigt die Entwicklung einmal den Hinweis „Entwicklungsserver“ (Daten können sich ändern oder
verschwinden, Fehler sind zu erwarten, Rückmeldungen an bugs@stroemis.de) – auf der ersten Seite danach, egal welches
Modul. Erkannt wird die Entwicklung an `STROEMIS_NAME` mit „-dev“ am Ende (setzt `dev-einrichten.sh`; dieselbe Regel wie
die Sperre der Erinnerungsmails); in der Produktion und lokal ohne „-dev“ erscheint er nie.
Derselbe Hinweis steht dort auch in der Mail „dein Konto ist freigegeben“ (Wunsch vom 15.11.2026): Dies ist der
Entwicklungsserver, nicht die eigentliche Plattform – samt der Adresse für Fehlermeldungen, wenn eine eingestellt ist.

Damit man die Entwicklung auch ohne den Hinweis erkennt (Wunsch vom 11.11.2026), steht dort neben dem Zeichen
„Entwicklungsserver“ statt „Strömungsrettung“ und darunter „dev.strömis.de“ – in der Kopfleiste, auf der Anmeldeseite, in
der öffentlichen Strömipedia und auf der Hinweisseite ohne Netz. Das Maskottchen trägt dort einen orangefarbenen
Leitkegel als Hut (`app/static/img/maskottchen-dev.webp`, erzeugt aus `maskottchen.png` mit
`python3 scripts/maskottchen_dev.py`; `create_app` wählt es, wenn die Entwicklung erkannt ist). Am Telefon steht wie
in der Produktion nur das Zeichen, der Kegel zeigt dort die Entwicklung. Das App-Symbol behält seine Marke „dev“.

Einmalige Einrichtung:

1. DNS: `dev.xn--strmis-yxa.de` als A-Eintrag (und AAAA, falls vorhanden) auf den VPS.
2. Auf dem VPS als Deploy-Nutzer das Einrichtungsskript aus dem Zweig `dev` holen und mit dem Ordner der
   Produktion aufrufen (an der Produktion ändert das nichts):

   ```bash
   git -C /pfad/zur/produktion fetch origin dev
   git -C /pfad/zur/produktion show origin/dev:scripts/dev-einrichten.sh > ~/dev-einrichten.sh
   bash ~/dev-einrichten.sh /pfad/zur/produktion
   ```

   Es klont den Zweig `dev` neben die Produktion (Ordnername mit `-dev`), kopiert die `.env` der Produktion und
   stellt sie um (Projekt-, Container- und Abbildname `stroemis-dev`, Port 8008, Adressen auf `dev.strömis.de`,
   eigener Sitzungsschlüssel), legt `data/` für den Nutzer 1000 an (einmal `sudo`), baut
   und startet. Ein anderer Zielordner: als zweites Argument angeben und in GitHub das Secret `DEPLOY_PATH_DEV`
   setzen.
3. Den Reverse-Proxy ergänzen und neu laden, z. B. Caddy:

```
dev.strömis.de, dev.xn--strmis-yxa.de {
    reverse_proxy 127.0.0.1:8008
    request_body {
        max_size 5GB
    }
    header X-Robots-Tag "noindex, nofollow"
}
```

Wie bei der Produktion veröffentlicht Docker den Port auf allen Schnittstellen und an `ufw` vorbei; 8008 also in
der Firewall des Anbieters nur für den Proxy öffnen, oder – läuft der Proxy auf demselben Host – in der `.env`
der Entwicklung `STROEMIS_PORT=127.0.0.1:8008` setzen. Unterscheiden sich Produktion und Entwicklung sonst
noch, dann nur über ihre `.env`; `docker-compose.yml` und das Dockerfile sind für beide dieselben.

`GET /healthz` antwortet ohne Anmeldung mit `{"ok": true}` – darauf setzt der `HEALTHCHECK` des Containers auf (alle 30 s, `docker ps` zeigt den Zustand). Die Daten liegen im Volume unter `/data`: `stroemis.db` (SQLite mit WAL), `media/` (Originale, Web-Größen, Thumbnails, Wiki-Anhänge, Profilbilder), `pdf/` (festgeschriebene Protokolle der Materialablage) und `secret_key`. Für eine Sicherung genügt es, dieses Volume zu kopieren – am besten bei gestopptem Container.

### DEMO-Daten und DEMO-Konten (nur dev)

DEMO-Daten und DEMO-Konten entstehen seit dem 25.10.2026 nur noch über den Beispielbestand (nächster Abschnitt) – das
frühere `scripts/material_demo.py` mit seinem kleinen DEMO-Katalog ist entfernt; der Beispielbestand braucht den
echten Katalog. **So kommen Browserproben an DEMO-Daten** (lokal, eigener Datenordner, nie im Repository):

```bash
export DATA_DIR=/home/…/probe-daten BASE_URL=http://localhost:8080 COOKIE_SECURE=false VIDEOPFLEGE=0
flask --app "app:create_app()" material import-catalog katalog-gesamt-teil01.zip   # ein Teil der Katalogserie
python scripts/material_beispielbestand.py --beispielbestand --artikel 60          # knapp zwei Minuten; 800: rund 30 min
python run.py                                                                      # dann mit den Konten aus der Ausgabe anmelden
```

Ohne `--artikel` fragt das Skript im Terminal nach der Zahl (1 bis 5000, Eingabe ohne Zahl = Vorgabe 800) – nur, wenn
Ein- und Ausgabe ein Terminal sind; bei einer Pipe, einer Umleitung in eine Datei oder `docker exec` ohne `-t` gilt
ohne Frage die Vorgabe 800 (die Ausgabe sagt es).

Die Ausgabe nennt die Konten mit Passwort (`demo-wart-a@example.invalid` Materialwart, `demo-pruefer@…` Prüfer,
`demo-extern@…` externer Prüfer, `demo-mv@…` Material-Verwaltung, `demo-mitglied@…`, `demo-einsatzkraft-01@…` …).
Mails gehen keine hinaus. Für einen zweiten Stand einen neuen Datenordner nehmen – der Beispielbestand läuft je
Datenbank nur einmal – oder im selben Ordner erst `flask --app "app:create_app()" material dev-bestand-leeren
--ja-bestand-loeschen` (der Katalog bleibt; „Nur den Bestand leeren“ unten), dann das Skript erneut.

### Beispielbestand (nur dev)

`scripts/material_beispielbestand.py` legt aus dem **vorhandenen Katalog** den Bestand einer großen Gliederung mit gut
zwei Jahren Geschichte an (Wunsch des Nutzers vom 25.10.2026) – **nur in der Materialablage** (Wunsch vom 08.11.2026):
Strömipedia, Ankerplätze, Riegenkarten und die Einstellungen der Leitstelle bleiben Zeile für Zeile unverändert, neue
DEMO-Konten haben nur dort eine Stufe (in den übrigen Modulen „kein Zugriff“), vorhandene Konten bleiben, wie sie sind.
DEMO-Inhalte für die übrigen Module legt kein Skript im Repository an. Die **Zahl der Artikel ist wählbar**:
`--artikel N` (1 bis 5000); ohne die Angabe fragt das Skript im Terminal nach ihr – erst nach den Sperren und
Vorprüfungen, Eingabe ohne Zahl nimmt die Vorgabe 800, Ungültiges fragt erneut, Strg-D/Strg-C oder dreimal ungültig
brechen ab (Rückgabewert 2, nichts angelegt). Ohne Terminal (Pipe, Datei, `docker exec` ohne `-t`, wie im Befehl für
den VPS unten) gilt ohne Frage die Vorgabe 800.

- **Struktur:** „DEMO-Kreisverband Flussland“ mit Zentrallager (Regale Seile, Hardware, PSA, Reserve), fünf Fahrzeugen
  (zwei GW-Wasserrettung, zwei MTW, Mehrzweckboot) mit Seilrucksäcken und Taschen als Ordner der Art „Set“ (die
  Flaschenzugtasche liegt im Seilrucksack 1 – ein Set im Set), drei Strömungsrettungsgruppen und persönlichen Ordnern für
  bis zu 40 DEMO-Einsatzkräfte (je 20 Artikel eine); dazu die kleine „DEMO-OG Nachbarstadt“ (Lager, MTW) für die
  Trennung je Gliederung und die globale Suche (Seriennummer `DEMO-NS-4711`).
- **Artikel:** Vorgabe 800 (`--artikel N` oder die Frage im Terminal), nur echte Produkte ohne Bestandteil-Liste. Mix nach Kategorien: viele Karabiner und
  Schlingen, je Einsatzkraft Gurt, Helm, Karabiner, Schlinge, Abseilgerät (soweit der Katalog sie hat; von Anfang
  an, Ersatz nach einer Aussonderung), Seile mit einer Länge, wenige Rollen, Flaschenzüge und Seilklemmen; je Typ wenige
  Standardprodukte. Den Typ gibt der Name der Kategorie (die unterste zuerst): Abseilgeräte und Abseilachten sind
  Abseilgeräte, die Kategorie „Schlingen“ (auch unter ihren früheren Namen „Textilmaterial“ und „Bandmaterial“)
  Schlingen, Seilrollen und Flaschenzüge Rollen – keine Seile. Seriennummern
  `DEMO-FL-0001` …, Ersatz `…-E`.
- **Geschichte („volles Leben“):** Ersterfassung je Bereich kurz vor seiner ersten Jahresprüfung, jährliche
  Prüfdurchgänge je Bereich (abgeschlossen, mit Sammelprotokoll), dazwischen Prüfungen bei kürzerem Intervall und
  außerplanmäßige nach Einsätzen, Mängel mit Sperre und Prüfung nach Reparatur, Aussonderungen (Mangel, Lebensdauer,
  Verlust) mit Nachkauf, Nachkäufe über die Jahre, verloren gemeldete Artikel, Verschiebungen, Zuordnungen (Einsatzkräfte
  scheiden aus, ihre Ausrüstung geht über die Reserve an neue; Ausgeschiedene bekommen danach nichts mehr), Änderungsanträge
  (bestätigt, abgelehnt, zurückgezogen, offen – jeder Zustand kommt vor). Ein Mangel (instandsetzen) wie ein schwerer, der
  zur Aussonderung führt, liegt auf einem Ja/Nein-Prüfpunkt – seit Schema 28 empfiehlt der Prüfer die Aussonderung
  („aussondern empfohlen“, sperrt), der Materialwart sondert danach aus (nach Verlust direkt); beim Lebensende steht
  der Punkt zur Lebensdauer auf „nicht in Ordnung“. Änderungsanträge entscheidet der Materialwart des Ordners. Dafür stellt das Skript die Uhr **seines eigenen Prozesses** zurück und lässt sie
  Tag für Tag laufen, nie über gestern hinaus – Journal, Prüftage, Protokolle und Durchgänge tragen ihr damaliges Datum.
  Bekannte Grenze: Was SQLite selbst stempelt (`applied_at` bestätigter Anträge, Trigger mit `'now'`), trägt den Lauftag.
  Die erste Prüfung im Durchgang heißt auch beim Erstbestand „Eingangsprüfung“ – ohne abgeschlossene Prüfung lässt die
  App keine andere Art zu. Heute: ein offener Durchgang im Zentrallager (teils erledigt, einer in Prüfung beim externen
  Prüfer, einer ausgenommen), im MTW 2 ist die Jahresprüfung ausgefallen (überfällig), die persönliche Ausrüstung ist
  bald fällig. Jeder Zustand kommt vor. Alle Texte (Befunde, Gründe,
  Bemerkungen) sind „DEMO – nicht für echte Prüfungen“, Mängel haben ein DEMO-Platzhalterfoto.
- **Lebensdauer nach Nutzung (Schema 41):** Startklassen an Zentrallager („1–2x jährlich“), Reserve („ohne Benutzung“),
  Fahrzeugen („3–5x jährlich“) und Einsatzgruppen („bis zu 10x jährlich“); die Nachbarstadt und die persönliche
  Ausrüstung haben keine („nicht bekannt“). Jede Prüfung nennt eine Nutzung nach dem Profil ihres Bereichs (etwa 70 % die
  Klasse des Bereichs, 20 % eine Nachbarklasse, 10 % „nicht bekannt“; Reserve und Artikel mit geplantem Lebensende
  „ohne Benutzung“) – erfundene Bestandsangaben. Ist das Lebensende mit der gewählten Nutzung erreicht, empfiehlt die
  Prüfung die Aussonderung. Offene Entwürfe von heute haben noch keine Nutzung.
- **Formulare:** Hat eine echte Kategorie kein wirksames aktives Prüfformular, legt das Skript eins an –
  DEMO-gekennzeichnet und aktiv (seit dem 05.11.2026 nimmt der Katalog-Export jedes aktive Formular einer echten Kategorie
  mit, also auch diese; der Import nimmt „DEMO“ vorn aus dem Titel und kein Kennzeichen): nach den **Petzl-Prüfberichten**, wo
  `scripts/beispielbestand_petzl_punkte.json` die Kategorie nach ihrem Namen kennt (13 Kategorien – „Schlingen“
  auch unter den früheren Namen „Textilmaterial“ und „Bandmaterial“ –, Punkte seit dem 06.12.2026 als neutrale Frage ohne Anrede
  („Seriennummer und CE-Kennzeichnung vorhanden und lesbar?“; der Herstellerwortlaut bleibt je Punkt im Feld „wortlaut“
  der Datei) mit Gruppe und Soll – das Feld „kritisch“ der Datei
  bleibt seit dem 03.11.2026 ungenutzt; Fundstelle je Punkt in der Datei, Quellen mit Version im Bericht – Petzl, „Überprüfung von PSA – Prüfbericht/Vorgehensweise bei der
  Überprüfung“ je Produktgruppe, z. B. Gurte 110526, Karabiner 260625, Seile 071215; Abseilachten und Kantenschutz mit
  der nächstliegenden Vorlage), sonst ein Platzhalter (Ja/Nein, Text, Zahl, bei Artikellänge „Länge (m)“) an der
  obersten Kategorie ohne Formular. Echte Formulare bleiben unberührt.
- **Konten** (nur Materialablage, Passwörter nur in der Ausgabe; gibt es ein DEMO-Konto mit der Adresse schon, übernimmt
  der Lauf es nur, wenn es aktiv und freigeschaltet ist und die Stufe seiner Rolle hat – unverändert samt Passwort und
  Rollen, Abweichungen nennt der Bericht; eine offene Kontoanfrage oder ein deaktiviertes Konto mit einer dieser Adressen
  lässt ihn vor jedem Schreiben abbrechen – dann unter Leitstelle → Nutzer ablehnen bzw. selbst einstellen):
  `demo-wart-a@example.invalid` (Materialwart Kreisverband), `demo-wart-b@…` (Nachbarstadt), `demo-pruefer@…` und
  `demo-pruefer-2@…` (dauerhaft lesen und prüfen), `demo-pruefer-ns@…`, `demo-extern@…` (prüfen im Zentrallager, 30
  Tage – befristet sind Prüffreigaben nur für Externe), `demo-mitglied@…` (lesen), `demo-mv@…`
  (DEMO-Material-Verwaltung, Stufe Verwaltung) und `demo-einsatzkraft-01@…` … – die erste liest ihren persönlichen
  Ordner, die übrigen haben keinen Modulzugang und sehen „Meine PSA“ (ein gemeinsames Passwort).

Am Katalog ändert das Skript sonst nichts; erfunden sind nur Bestandsangaben, alle mit „DEMO“. Ein Artikel in einer
DEMO-Gliederung gilt überall als DEMO – Oberfläche, Protokolle, Lebenslauf, CSV und Steckbrief –, auch wenn sein
Produkt aus dem echten Katalog stammt; zwischen DEMO-Gliederungen und echtem Bestand lässt sich nichts verschieben (409).
Mails gehen keine hinaus (auch nicht ins Mailprotokoll). Nur auf dev oder lokal: `BASE_URL` muss gesetzt sein (das
Skript belegt sie nicht vor) und in der Umgebung **und** in der Anwendung die Positivliste von `dev-zuruecksetzen`
erfüllen (Host mit „dev.“ davor oder localhost), dazu die dev-Kennung `STROEMIS_NAME` auf `-dev` (wie bei
`dev-zuruecksetzen`) – ohne sie nur, wenn beide Adressen localhost/127.0.0.1 sind und der Lauf außerhalb des
Containers ist (`DATA_DIR` nicht `/data` – im Produktionscontainer ließe sich die Ausnahme sonst mit
`BASE_URL=http://localhost:8080` erzwingen). Sonst legt das Skript nichts an.

Vorher:

1. **Katalog exportieren** (Katalog → „Katalog exportieren“ oder `material export-catalog`) und das ZIP aufheben – damit
   kommt der Katalog nach dem Zurücksetzen von dev wieder hinein (die Produktion bekommt die Import-ZIPs der
   Katalog-Lieferungen, siehe „Inbetriebnahme in der Produktion“). Der Bestand kommt mit keinem Export mit; die aktiven
   DEMO-Formulare des Beispielbestands schon (der Import nimmt „DEMO“ vorn aus dem Titel – „Formulare“ oben).
2. Wissen, was danach gilt: Jede benutzte **Formularversion ist „benutzt“** und lässt sich nur noch über eine neue
   Version ändern. Jedes Produkt mit Artikeln lässt sich **nicht mehr löschen und seine Materialart nicht mehr
   ändern**; seine Kategorie lässt sich nicht mehr löschen. In der App lässt sich der Bestand **nicht entfernen** – auf
   dev leert ihn `material dev-bestand-leeren` („Nur den Bestand leeren“ unten, Katalog und Formulare bleiben); alles
   zurück geht, indem man das Modul auf dev zurücksetzt („Materialablage auf dev zurücksetzen“) und den Export importiert.

Auf dem VPS im Klon der Entwicklung (das Abbild enthält `scripts/` nicht – Skript und Petzl-Datei gehen per tar in das
flüchtige `/tmp` des Containers, die App liegt dort unter `/srv`, die Daten unter `/data`):

```bash
tmux new -s beispielbestand          # oder screen – siehe unten
tar c scripts/material_beispielbestand.py scripts/beispielbestand_petzl_punkte.json | docker exec -i stroemis-dev sh -c 'rm -rf /tmp/bb && mkdir /tmp/bb && tar x -C /tmp/bb && echo $$ > /tmp/bb/pid && export VIDEOPFLEGE=0 PYTHONPATH=/srv && exec python /tmp/bb/scripts/material_beispielbestand.py --beispielbestand --artikel 800'
```

Hier kommt die Eingabe aus der Pipe (kein Terminal), das Skript fragt also nicht – die Zahl steht deshalb im Befehl
(`--artikel 800`, für weniger etwa `--artikel 200`; ohne die Angabe ebenfalls 800).

Der Lauf dauert bei 800 Artikeln rund **eine halbe Stunde** (gemessen 28 Minuten neben der laufenden Testsuite, unter
Last länger) – jede Prüfung bekommt ihr Protokoll (gut eine halbe Sekunde je PDF), und nach jedem Vorgang lässt er eine
kurze Pause (0,05 s), damit andere Schreiber dazwischenkommen; er zählt je Monat und Durchgang mit, `--artikel N` für
weniger (60 Artikel: knapp zwei Minuten). **dev ist während des Laufs nur
eingeschränkt benutzbar**: Anmelden und Speichern gehen, können aber einige Sekunden warten – am besten laufen lassen,
wenn niemand auf dev arbeitet. Er endet mit einem Bericht: Konten mit Passwörtern, Mengen, Zustände, angelegte Formulare
mit ihren Quellen, Hinweise auf Gescheitertes. Er läuft nur einmal – gibt es die Gliederungen schon, legt er nichts an; neu anlegen nach
`material dev-bestand-leeren` (unten). **Nie in der Produktion** (Container `stroemis`).

**Den Befehl in `tmux` oder `screen` starten** und die **Ausgabe mit den Passwörtern sichern** (aus dem Fenster in den
Passwortmanager – sie werden nirgends gespeichert und nicht erneut angezeigt). Strg-C oder eine abgerissene Verbindung
beenden den Lauf **nicht**: `docker exec -i` hat kein Terminal, das Skript im Container läuft weiter bis zum Ende, nur
seine Ausgabe – mit den Passwörtern – ist dann verloren (Passwörter dann unter Leitstelle → Nutzer neu setzen).
Abbrechen geht nur so (der laufende Vorgang rollt samt Protokolldateien zurück):

```bash
docker exec stroemis-dev sh -c 'kill -TERM "$(cat /tmp/bb/pid)"'
```

Nach einem Abbruch bleibt ein Teilbestand, und kein weiterer Lauf vervollständigt ihn: Er meldet „unvollständig“ mit
Rückgabewert 1 und legt nichts an. Neu geht es dann nach `material dev-bestand-leeren` (der Katalog bleibt).

#### Petzl-Prüfpunkte neutral angleichen (nur dev, einmalig – 07.12.2026)

Die Petzl-Formulare, die der Beispielbestand vor dem 06.12.2026 angelegt hat, tragen noch den Herstellerwortlaut
(„Vergewissern Sie sich, dass …“); die Datei hat inzwischen die neutrale Fassung („Seriennummer und CE-Kennzeichnung
vorhanden und lesbar?“). `scripts/dev-skripte/petzl_punkte_neutral.py` gleicht sie an – wie „Neue Version“ +
„Aktivieren“ im Formular-Editor: Jedes Formular, dessen aktive Version einen früheren Petzl-Text trägt (Feld „wortlaut“
der Datei, je Vorlage; beim ABSORBICA entscheidet die Gruppe), bekommt eine neue Version, in der nur diese Texte neu
sind, und sie wird aktiv. Reihenfolge, Gruppen, Untergruppen, Art, Pflicht, Soll, eigene Punkte, Titel, DEMO-Kennzeichen
und Zuweisungen bleiben; laufende Prüfungen und Protokolle behalten ihre Texte. Die Ausgabe nennt je Formular „n von m
Punkten neu gefasst“ und Punkte mit Anrede, die keinem bekannten Text entsprechen (bleiben); ein zweiter Lauf meldet
„Nichts zu tun“. Ohne `--ja` ist es ein Probelauf. Sperren wie `dev-zuruecksetzen` (`STROEMIS_NAME` auf `-dev`,
`BASE_URL` in Umgebung und Anwendung auf dev oder localhost) – sonst Rückgabewert 2, nichts geändert.

```bash
# lokal (Klon, Daten in ./data):
STROEMIS_NAME=lokal-dev BASE_URL=http://localhost:8080 python scripts/dev-skripte/petzl_punkte_neutral.py        # Probelauf
STROEMIS_NAME=lokal-dev BASE_URL=http://localhost:8080 python scripts/dev-skripte/petzl_punkte_neutral.py --ja
# auf dev über den eingeschränkten Zugang des Harness (Befehl „dev-skript NAME [--ja]“ für scripts/dev-skripte/NAME.py):
ssh vps-dev dev-skript petzl_punkte_neutral
ssh vps-dev dev-skript petzl_punkte_neutral --ja
```

Danach auf dev **Katalog → Export / Import → „Katalog exportieren“** und das ZIP in der Produktion unter **Katalog →
Export / Import → „Katalog importieren“** einspielen. Der Probelauf des Imports muss unter „Formulare“ so viele „neu“
zeigen, wie das Skript Formulare angeglichen hat (je eine neue Version), „Im Einzelnen“ je Formular „neue Version N,
aktiv – gilt bisher: …“, bei den Zuweisungen „0 gesetzt, 0 gelöst“ und keinen Kasten „Achtung“; erst dann
„Übernehmen“. Zeigt er mehr (andere Produkte, Kategorien, gelöste Zuweisungen), weicht der Katalog der Produktion von
dev ab – erst klären. Ist die Produktion angeglichen, kommt das Skript wieder aus dem Repository (der Befehl
`dev-skript` bleibt für spätere Einmal-Skripte).

#### Nur den Bestand leeren (`dev-bestand-leeren`, nur dev)

`flask material dev-bestand-leeren` leert auf dev **nur den Bestand** der Materialablage, damit sich der Beispielbestand
neu anlegen lässt (Wunsch des Nutzers vom 08.11.2026) – anders als `dev-zuruecksetzen` (unten), das auch Katalog und
Formulare leert:

- **Gelöscht**: Ordner und Gliederungen samt Systemordnern, Artikel, Prüfungen samt Befunden, Anhängen und Protokollen,
  Durchgänge samt Sammel- und Set-Protokollen, Set-Läufe, Freigaben, Zuordnungen, Änderungsanträge, Mangelmeldungen,
  Erinnerungslog, Mailfehler-Protokoll, Bestandsimporte samt Nacharbeit, Lebensläufe, das Protokoll der globalen Suche,
  die Journaleinträge an Artikeln, Ordnern, Prüfungen und Durchgängen, die Merker des Beispielbestands und die Artikel
  unter „Zuletzt besucht“ der Startseite. Dazu die **DEMO-Konten des Beispielbestands** – genau die Adressen aus dem
  Skript (`demo-wart-a@example.invalid` … `demo-einsatzkraft-NN@…`, Name „DEMO-…“) samt ihren Journaleinträgen und
  Merkern, und nur, wenn außerhalb des Bestands nichts auf sie verweist; andere Konten mit `@example.invalid` und
  DEMO-Konten mit Verweisen bleiben (die Ausgabe nennt sie mit Grund). Der nächste Beispielbestand legt sie mit neuen
  Passwörtern wieder an.
- **Bleibt**: Kategorien, Produkte, Bestandteil-Listen, Dokumente, Bilder, Prüfformulare (Pool, Versionen, Zuweisungen,
  Standards – auch die DEMO-Formulare des Beispielbestands, der nächste Lauf benutzt sie wieder), Rückrufe (ihre
  Erledigung je Artikel wird nur abgeleitet, nie gespeichert), Produktmeldungen (sie verlieren nur ihren Ordner), das
  Journal an Katalog und Konten, alle übrigen Konten, Strömipedia, Ankerplätze, Riegenkarten und die Einstellungen.
- **Zähler laufen weiter**: Inventar- und STR-Nummern, Protokoll-IDs und Lebenslauf-Kennungen beginnen nicht wieder
  bei 1 – keine Nummer, die einmal auf einem Etikett oder Protokoll stand, wird zweimal vergeben (die Zählerdateien
  unter `pdf/lebenslauf` bleiben deshalb liegen). Die internen Kennungen von Artikeln und Ordnern beginnen neu; die
  QR-Adressen hängen nicht an ihnen.
- **Vorher** sichert der Befehl die ganze Datenbank (Online-Backup wie `dev-zuruecksetzen`) und **verschiebt** die Medien
  des Bestands – Ordner-, Befund- und Mangelfotos unter `media/material`, `media/material/anhang` und `pdf/` (ohne
  `pdf/lebenslauf`) – nach `data/sicherung-bestand-JJJJ-MM-TT_hhmmss/` (0700, Kopie 0600, mit `LIESMICH.txt` samt
  Rückweg); Produktbilder und Herstellerdokumente bleiben am Platz. Scheitert die Sicherung, löscht er nichts.
- **Wie**: in einer Transaktion; die Trigger der Unveränderlichkeit werden dafür gezielt entfernt und mit ihrem genauen
  SQL wieder angelegt. Vor dem Abschluss prüft er, dass das Schema samt Triggern Zeichen für Zeichen wie vorher ist
  (Schemaversion unverändert), keine neuen Fremdschlüsselverstöße entstanden sind und `quick_check` ok ist – sonst
  rollt er zurück und legt die Medien zurück (Rückgabewert 1). Eine Tabelle des Moduls, die er nicht kennt (ein neuer
  Schemaschritt), lässt ihn abbrechen, bevor er etwas ändert.
- **Sperren** wie `dev-zuruecksetzen`: nur mit `STROEMIS_NAME` auf `-dev`, `BASE_URL` in der `.env` **und** unter
  Leitstelle → Einstellungen auf dev/localhost und dem Schalter `--ja-bestand-loeschen` (sonst Rückgabewert 2, auch in
  der Produktion); läuft ein Katalogimport, bricht er ab (1). Einen laufenden Beispielbestand erkennt er nicht – vorher
  abbrechen oder enden lassen. SIGTERM/SIGHUP (Neustart, Deploy) brechen sauber ab wie bei `dev-zuruecksetzen`.

Auf dem VPS im Klon der Entwicklung:

```bash
cd /pfad/zur/produktion-dev
# 1. Ansehen, was geschähe: Zeilen je Tabelle, Medien, DEMO-Konten, Sicherungsordner – ändert nichts
docker compose exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material dev-bestand-leeren --trocken
# 2. Sichern und leeren
docker compose exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material dev-bestand-leeren --ja-bestand-loeschen
# 3. Neu starten, dann den Beispielbestand neu anlegen (oben)
docker compose restart
```

Rückgabewert 0 = geleert; 1 = Sicherung oder ein späterer Schritt gescheitert oder Katalogimport läuft – nichts
geändert; 2 = nicht dev oder ohne Schalter. Die Sicherung enthält alle Konten: löschen, sobald Neustart und erster Test
geklappt haben (`rm -rf data/sicherung-bestand-…`, steht in der Ausgabe); beide Befehle nennen ältere Sicherungen
beider Arten.

### Materialablage auf dev zurücksetzen (nur dev)

`flask material dev-zuruecksetzen` leert die Materialablage auf dev, um es von null an zu testen: Katalog, Ordner und
Gliederungen, Bestand, Prüfungen samt Protokollen, Durchgänge, Importe, Rückrufe, Anträge, Meldungen, Journal,
Erinnerungslog und Mailfehler-Protokoll (alle Tabellen `mat_*` samt Triggern und Volltextindizes) und die Dateien unter
`media/material` und `pdf/`. **Es bleiben** die Konten (samt Modulstufe, Häkchen „Prüfer“, Urkundennummer, Unterschrift
und PSA-Mails), Strömipedia, Ankerplätze, Riegenkarten und die Einstellungen (Leitstelle → Einstellungen). Vorher sichert der
Befehl die ganze Datenbank (Online-Backup, wie die stündliche Sicherung) und **verschiebt** die Medien des Moduls in
einen Sicherungsordner – scheitert die Sicherung, löscht er nichts. Danach legt er das Schema des Moduls frisch an, wie
eine neue Installation (dieselbe Schemaversion wie ein frischer Start, heute 39), und leert `data/katalog-import/` (Aufträge des Katalogimports im
Hintergrund). Läuft gerade ein Katalogimport, bricht er vorher ab (Rückgabewert 1, nichts geändert); während des Laufs
bekommt ein Import-Start „läuft schon“. Wer den Katalog behalten will: vorher Katalog → „Katalog exportieren“, danach
importieren.

Er wirkt nur, wenn `STROEMIS_NAME` auf `-dev` endet (setzt `dev-einrichten.sh`, dieselbe Regel wie die Sperre der
Erinnerungsmails), `BASE_URL` in der `.env` **und** unter Leitstelle → Einstellungen auf eine Adresse der Entwicklung
zeigt – der Host beginnt mit `dev.` (etwa `https://dev.strömis.de`) oder ist `localhost`/`127.0.0.1` – und
`--ja-alles-loeschen` dabeisteht. Jede andere, leere oder unlesbare `BASE_URL` sperrt, auch jede Schreibweise von
`strömis.de` (ohne Schema, mit Leerzeichen, in Punycode, mit zerlegtem „ö“ oder ideographischem Punkt). Sonst
Rückgabewert 2, nichts geändert. In der Produktion (Container `stroemis`) lehnt er also auch mit Schalter ab.

Auf dem VPS im Klon der Entwicklung (`dev-einrichten.sh` legt ihn neben die Produktion, Ordnername mit `-dev`; Container
`stroemis-dev` laut `.env` – `docker compose` erreicht ihn dort über den Dienst `stroemis`):

```bash
cd /pfad/zur/produktion-dev
# 1. Ansehen, was geschähe: Tabellen mit Zeilen, Medien mit Größe, Sicherungsordner, DEMO-Konten – ändert nichts
docker compose exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material dev-zuruecksetzen --trocken
# 2. Sichern und zurücksetzen
docker compose exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material dev-zuruecksetzen --ja-alles-loeschen
# 3. Neu starten
docker compose restart
```

Die Ausgabe nennt den Sicherungsordner (`/data/sicherung-material-JJJJ-MM-TT_hhmmss` im Container, also
`data/sicherung-material-…` im Klon), die Zahl der geleerten Tabellen und Zeilen, die verschobenen Medien und die
DEMO-Konten. Rückgabewert 0 = zurückgesetzt; 1 = die Sicherung oder ein späterer Schritt ist gescheitert – dann ist
nichts geändert (Datenbank unverändert, Medien zurück an ihrem Platz; die Meldung sagt es); 2 = nicht dev oder ohne
Schalter. Der Server darf dabei laufen: Der Befehl hält während Sicherung und Umbau die Schreibsperre der Datenbank
(Schreibzugriffe warten so lange); der Neustart danach räumt auf, was die Arbeitsprozesse noch im Speicher halten.
**Während des Laufs (wenige Sekunden) nicht auf `dev` pushen und den Container nicht neu starten.** Ein `docker compose
stop/restart` oder Deploy (SIGTERM) bricht sauber ab – Datenbank unverändert, Medien zurück, Rückgabewert 1. Nur wenn der
Prozess hart beendet wird (SIGKILL), bleiben die Medien im Sicherungsordner liegen; dessen `LIESMICH.txt` steht dann mit
„LAUF UNVOLLSTÄNDIG“ da und nennt die `mv`-Zeilen, die sie zurückbringen (die Datenbank ist auch dann unverändert).

- **Sicherung löschen**: Die Sicherung ist eine Kopie der **ganzen** Datenbank – alle Konten mit E-Mail,
  Passwort-Hash, Urkundennummer und Unterschrift, dazu Wiki und Prüfungen. Ein Konto, das danach auf dev gelöscht wird,
  bleibt in ihr stehen. Deshalb **löschen, sobald der Neustart und ein erster Test geklappt haben, spätestens nach
  einer Woche**: `rm -rf data/sicherung-material-…` (Befehl und Ordnername stehen in der Ausgabe und in `LIESMICH.txt`;
  ggf. mit `sudo`). Der Ordner ist nur für seinen Besitzer lesbar (0700, Kopie 0600). Jeder Lauf und jeder Probelauf
  nennt die älteren Sicherungen mit Datum und Größe.
- **Platz**: Die Kopie der Datenbank braucht einmal deren Größe (der Probelauf nennt Größe und freien Platz); die Medien
  werden nur umbenannt, nicht kopiert.
- **DEMO-Konten** (`@example.invalid`) löscht der Befehl nicht, er listet sie. Sie haben danach keine Freigaben mehr;
  über die Leitstelle löschen, falls nicht mehr gebraucht. Der Beispielbestand (nach dem Katalog-Import) übernimmt
  vorhandene DEMO-Konten samt Passwort, gibt ihnen ihre Freigaben neu und legt nur fehlende an.
- **Rückweg** (der ganze Stand vor dem Zurücksetzen; was seither auf dev entstand – auch an Konten, Strömipedia,
  Ankerplätzen und Riegenkarten –, geht verloren). Dieselben Zeilen mit dem richtigen Ordnernamen stehen in `LIESMICH.txt` im
  Sicherungsordner. Gehört `data/` nicht deinem Nutzer, `rm`, `cp` und `mv` mit `sudo`:

  ```bash
  cd /pfad/zur/produktion-dev
  S=data/sicherung-material-2026-10-23_174512      # der Ordner aus der Ausgabe
  docker compose stop
  rm -f data/stroemis.db-wal data/stroemis.db-shm
  cp "$S/stroemis.db" data/stroemis.db
  rm -rf data/media/material data/pdf
  mv "$S/media/material" data/media/material
  mv "$S/pdf" data/pdf
  sudo chown -R 1000:1000 data
  docker compose up -d
  ```

  (Lag vor dem Zurücksetzen unter `data/pdf` oder `data/media/material` nichts, fehlt der Ordner auch in der Sicherung –
  dann diese `mv`-Zeile weglassen.)

### Recherche per Claude API (Materialablage)

Seit dem 21.11.2026 kann die Material-Verwaltung eine Produktmeldung per Claude API recherchieren lassen (Modell
`claude-opus-5-5`, Python-SDK `anthropic`, gemeinsamer Baustein `app/ki.py`, Fachteil
`app/material/services/recherche.py`). Ohne Schlüssel gibt es keinen Start: kein Knopf „Recherchieren lassen“, Start
und Abbrechen antworten 503. Was schon da ist (Stand, Vorschlag, Dateien, Übernahme, Nachladen), braucht keinen Aufruf
der API und bleibt erreichbar.

- **Reiter „Recherche“ im Produktdialog** (seit dem 22.11.2026, `entwurf_recherche_reiter_produkt.md`): nur für die
  Material-Verwaltung mit Schlüssel (`darf.recherche`; in der Übung nie), nur in „Produkt anlegen“, „Produkt aus
  Meldung anlegen“ und seit dem 26.11.2026 in „Im Katalog anlegen“ der Nacharbeit eines Bestandsimports (Wunsch des
  Nutzers, Variante A2 B des Entwurfs). In der Nacharbeit gibt es nur die Reiter „Produkt“ und „Recherche“, ohne
  „Bestandteile“. Vorbelegt sind Hersteller, Modell und Artikelnummer der Angabe. Nach „Anlegen“ hängen die
  gewählten Dateien an, dann ordnet die Nacharbeit das Produkt der Angabe zu und öffnet die Prüfung. Ohne Schlüssel
  bleibt der Dialog dort ohne Reiter. Ohne Meldung recherchiert er mit den Angaben aus dem Reiter „Produkt“ (Hersteller und Modell
  Pflicht; die Bemerkung des Produkts geht ohne Häkchen mit) und den bestätigten Herstellerdomains. Steht das Produkt
  schon im Katalog (gleiche Dublette oder Artikelnummer beim Hersteller), gibt es keinen Start (409 mit dem Produkt);
  zu einer offenen Meldung desselben Produkts kommt nur ein Hinweis. Aus einer Meldung liest und startet er den Lauf
  der Meldung (ein Lauf für Karte und Reiter). Kontingent und „höchstens eine gleichzeitig“ gelten für beide Wege
  zusammen. **Läufe ohne Meldung** tragen den Bezug `mat_katalog`; wem einer gehört, sagt `gestartet_von`. Der Reiter
  zeigt je Konto den jüngsten eigenen Lauf (andere Verwalter sehen nur den Sperrgrund „Es läuft schon eine Recherche zu
  „…“ (Name)“), auch nach dem Schließen des Dialogs – oben im Reiter „Produkt“ steht dann „Deine Recherche … läuft“ bzw.
  „… ist fertig“. Ein neuer Start („Recherchieren lassen“, unter einem Vorschlag „Erneut recherchieren“) ersetzt ihn –
  eine schon erfolgte Übernahme in die Felder verliert dann ihre Dateien, die Werte bleiben –, „Verwerfen“ (nur wer
  gestartet hat) nimmt ihn samt Dateien weg; nicht mehr gezeigt wird er auch nach der Frist seiner Dateien (30 Tage)
  und wenn keine Ausführung mehr anlegbar ist. „In die Felder übernehmen“ überschreibt die
  belegten Felder der gewählten Ausführung (Kategorie zuerst, deren Vorgaben, dann die Werte); „Anlegen“ legt das
  Produkt an und hängt danach die gewählten Dateien und auf Wunsch das Bild an (`POST
  /api/material/recherche/<lauf>/anhaengen`, nur an ein nach dem Lauf angelegtes Produkt, an einer Meldung nur an ihr
  Produkt; nie eine Ausführung, die schon als anderes Produkt im Katalog steht, und je Produkt nur eine Ausführung;
  wiederholbar, ein eigenes Bild gewinnt). Fehlt eine Datei, bleibt der Dialog offen („Das Produkt ist angelegt, aber
  nicht alles hängt dran“) und „Fehlendes anhängen“ hängt nur an, was fehlt. Weitere Ausführungen legt man danach mit „Produkt anlegen“ nacheinander an. Journal: Läufe
  ohne Meldung unter „Recherche (Claude API)“ (entity `ki_lauf`; „Recherche nachgeladen“, wenn später Dateien dazukommen)
  am Produkt – nur für die Material-Verwaltung, bestimmt aus dem Journal selbst (bleibt auch nach einer Kontolöschung).
- **Einschalten:** unter **Leitstelle → Einstellungen → Materialablage → „Schlüssel für die Claude API“** (seit dem
  21.11.2026; gilt sofort, ohne Neustart) oder als `ANTHROPIC_API_KEY` in der `.env` des Klons, danach
  `docker compose up -d` (ein bloßer `docker restart` liest die `.env` nicht neu). Der gespeicherte Schlüssel hat wie
  jede Einstellung Vorrang; „Zurücksetzen“ löscht ihn, dann gilt wieder die `.env`, mit `EINSTELLUNGEN_AUS=1` nur sie.
  Er ist geheim wie das Mailkennwort: gespeichert in der Datenbank (Tabelle `einstellungen` – also auch in jeder
  Sicherung des Datenordners), nie wieder ausgeliefert, nie in Seiten, Logs oder Fehlertexten. Speichern nimmt nur
  einen Schlüssel der Form `sk-ant-…` ohne Leerraum an und lehnt einen Admin-Schlüssel (`sk-ant-admin…`) ab. Wer eine
  Datenbank der Produktion in die Entwicklung einspielt, nimmt den Schlüssel mit – dort zurücksetzen. Für dev und
  Produktion je ein eigener Schlüssel aus einem eigenen Arbeitsbereich der Anthropic-Console mit eigenem
  **Monatslimit** – das ist die harte Grenze in Geld.
  Dazu zählt die App die Starts: `MATERIAL_RECHERCHE_JE_MONAT` (Vorgabe 20 je Kalendermonat, app-weit; jeder Start
  zählt, auch abgebrochene). Höchstens eine Recherche läuft gleichzeitig.
- **Netz:** Der Container braucht ausgehend HTTPS zu `api.anthropic.com` und zu den Herstellerseiten (der Server lädt
  die Dokumente selbst; nur https auf Port 443, nur die bestätigten Herstellerdomains und ihre Archivstände bei
  `web.archive.org`, keine privaten Adressen (auch nicht über NAT64), höchstens 3 Weiterleitungen, 60 s – auch gegen
  Server, die Byte für Byte tröpfeln – und 50 MB je Datei). Gemeinsame Endungen wie github.io oder co.uk sind keine
  Herstellerdomain; eine Domain aus einem Link der Meldung kennzeichnet der Startdialog. Claude selbst liest Seiten
  (`web_fetch`) nur von den Herstellerdomains und den Domains der Links – `web.archive.org` lehnt Anthropic dafür ab
  (400 „not accessible to our user agent“, seit dem 23.11.2026 nicht mehr in der Liste), Archivstände lädt nur der
  Server. Lehnt Anthropic so eine weitere Domain ab, läuft die Recherche ohne sie neu (in der Eingabe als
  `abruf_gesperrt`, im Vorschlag als Hinweis).
- **Ablauf und Kosten:** Ein Lauf dauert Minuten (Hintergrund im Arbeitsprozess, Lebenszeichen alle 10 s; nach einem
  Neustart gilt er nach 120 s als abgebrochen; höchstens 20 Minuten). Je Lauf eine Recherche (Websuche höchstens 8,
  Abrufe höchstens 12, Effort `high`, Ausweichmodell nach einer Ablehnung) und je PDF eine Dokumentprüfung. Die Kosten
  stehen als Schätzung am Lauf (Preise von Opus 5.5 als Konstanten in `app/ki.py`; nach einem Ausweichen ausdrücklich
  „Schätzung“; brach eine Antwort mitten im Stream ab, „mindestens ca. … $“). Abbrechen und Zeitgrenze wirken sofort,
  auch mitten in einer Antwort oder einem Download. Je Lauf steht im Container-Log „KI-Lauf n: größter Abstand zwischen
  zwei Ereignissen des Streams … s“ – Grundlage, um die Lese-Zeitgrenze (600 s) nach einer Messung auf dev zu senken.
  Lehnt die Schnittstelle einen Aufruf ab (400 – etwa Guthaben oder Monatslimit des Arbeitsbereichs, in der Console
  abgeschaltete Websuche, Parameterfehler), zeigt die Statuszeile seit dem 23.11.2026 den Anfang der Meldung (eine
  Zeile, höchstens 200 Zeichen, ohne Schlüssel); Klasse, Status und Anfragekennung stehen im Container-Log („KI-Lauf n:
  BadRequestError …“).
  Werte gelten nur als „belegt“, wenn Claude die Seite wirklich abgerufen hat oder der Server die Datei geladen hat;
  Werte aus einem Dokument, das die Prüfung nicht sicher zuordnet, werden nicht vorbelegt. Keine Batches, keine Mails.
- **Dateien:** `DATA_DIR/ki/<Lauf>/` (0700/0600). Weg, sobald ein Lauf scheitert oder abbricht, ein neuer ihn ersetzt
  oder die Meldung gelöscht wird; nach der Übernahme 30 Tage nach dem Erledigen der Meldung (Tageslauf). Läufe ohne
  Meldung: 30 Tage nach ihrem Ende, sofort bei einem neueren eigenen Lauf ohne Meldung, bei „Verwerfen“ und beim
  Löschen des Kontos (Eingabe und Vorschlag bleiben dann stehen, nur der Name wird „(gelöschtes Konto)“). Die Zeilen in
  `ki_laeufe` bleiben fürs Kontingent (beim Löschen der Meldung ohne Inhalt). `flask material dev-zuruecksetzen` löscht
  die Läufe der Recherche samt Ordnern, `dev-bestand-leeren` lässt sie stehen.
- **Datenschutz:** An Anthropic gehen Hersteller, Modell, Artikelnummer, Norm und Kategorie-Vorschlag der Meldung, ihre
  Links ohne Abfrageteil, die bestätigten Herstellerdomains, die Kategorien des Katalogs, die Hersteller-Schreibweisen
  und die Produkte dieses Herstellers im Katalog; nur mit Häkchen im Startdialog die Fotos der Meldung (Web-Fassung, neu
  gespeichert ohne Metadaten – ohne EXIF, XMP, ICC und JPEG-Kommentar) und die Bemerkung des Melders (der Dialog zeigt
  sie vorher). Nie: Namen, E-Mail-Adressen, Ordner, Gliederung. Was hinausging, steht am Lauf (`ki_laeufe.eingabe_json`).
  Der Startdialog sagt das als kurze Liste. Im Reiter des Produktdialogs ohne Meldung gehen Hersteller, Modell,
  Artikelnummer, Norm, Kategorie und Bemerkung aus dem Formular, die Herstellerdomains und dieselben Katalogangaben –
  keine Links, keine Fotos.
  Vor dem Einschalten in der Produktion prüft der Betreiber das Data Processing Addendum der Anthropic-Bedingungen.
  Zeile für das Verzeichnis der Verarbeitungstätigkeiten (Vorschlag): *Recherche zu gemeldeten Produkten und
  Recherche im Produktdialog (Angaben aus dem Formular) – Zweck: Katalogdaten aus Herstellerquellen vorschlagen;
  Kategorien: Produktangaben, optional Fotos von Etiketten und die Bemerkung des Melders (können Personenbezug haben);
  Empfänger: Anthropic PBC (Claude API, USA) als Auftragsverarbeiter; Löschung: Eingabe und Vorschlag mit der Meldung,
  Dateien 30 Tage nach dem Erledigen (ohne Meldung: nach dem Ende des Laufs); beim Löschen des Kontos, das gestartet
  hat, wird der Name am Lauf „(gelöschtes Konto)“; Eingabe und Vorschlag eines Laufs ohne Meldung (ohne Personendaten)
  bleiben, seine Dateien gehen sofort.* (Übersicht auch im Kopf von
  `app/material/services/loeschung.py`.)

### Lebensdauer nach Nutzung (Materialablage, Schema 41)

Konzept des Nutzers vom 30.11.2026 („Nutzungserfassung und Lebensdauerrechnung“), Bauentwurf und Entscheidungen in
`planung/lebensdauer`. Jede Prüfung eines Artikels mit Herstellerlebensdauer nennt die **Nutzung seit der letzten
Prüfung**; strömis.de rechnet daraus die verbleibende Lebensdauer laufend nach (`app/material/services/lebensdauer.py`).

- **Geltungsbereich:** jeder Artikel, dessen Produkt eine Lebensdauer laut Hersteller hat – textil und „sonstiges“ mit
  Lebensdauer (die Regel „Lebensende nur bei textil“ ist damit aufgehoben). Metall nie, „sonstiges“ ohne Lebensdauer
  wird nicht gerechnet („keine festgeschriebene Lebensdauer“). Bei „sonstiges“ mit Lebensdauer ist das Herstelldatum
  jetzt Pflicht (Anlegen, Produktwechsel, Bestandsimport); ältere Artikel ohne Herstelldatum bleiben bearbeitbar und
  zeigen „Herstelldatum fehlt“ – nachgetragen wird es vor der ersten Prüfung direkt, danach per Antrag.
- **Wertetabelle** (Materialablage → Übersicht → „Lebensdauer nach Nutzung“, `/materialablage/lebensdauer`): ohne
  Benutzung 10, 1–2x jährlich 8, 3–5x jährlich 7, bis zu 10x jährlich 6 Jahre (Merkblatt SR-07-20, Zeile Gurte, obere
  Grenze) und „nicht bekannt“ mit 6 Jahren. Die Material-Verwaltung sieht Tabelle und Vorschau je Gliederung; ändern
  und „Lebensdauer neu berechnen“ darf nur die Plattform-Verwaltung. Speichern rechnet gleich neu; festgeschriebene
  Prüfungen behalten ihre Werte von damals. Eine Klasse „nicht wählbar“ fehlt im Prüfformular.
- **Rechnung** (auf der Seite seit Plan Phase 5d, F55, als Satz in Alltagssprache, die Formel im „i“ „Rechenweg“;
  die Seite hat statt eines markierten Reiters die Brotkrume „Übersicht / Lebensdauer“, F54): Jeder Zeitraum zwischen
  zwei Prüfungen verbraucht Tage ÷ (Jahre der Klasse × 365,25), ab Herstellung
  aufsummiert; die Zeit von der Herstellung bis zum Erstgebrauch zählt als „ohne Benutzung“. Der Rest wird mit der
  zuletzt angegebenen Klasse fortgeschrieben. `retire_by` = das früheste aus Nutzung, Herstellergrenze (Herstellung +
  Lebensdauer) und einem von Hand vorgezogenen Lebensende. Es wird beim Schreiben gesetzt (Festschreiben einer Prüfung,
  Stammdaten direkt oder per Antrag, Lebensdauer am Produkt, Startklasse, Verschieben, Wertetabelle) und bleibt zwischen
  zwei Prüfungen fest; der Prozentwert läuft beim Anzeigen weiter. Status, Erinnerungen und Listen lesen weiter
  nur `retire_by`. Ins Journal kommt „Lebensende nachgezogen“ mit Grund, nur wenn sich das Datum ändert.
- **Prüfformular:** Pflichtfeld „Nutzung seit der letzten Prüfung“ vor den Prüfpunkten – in jeder Prüfart außer der
  Aussonderung, auch in der Eingangsprüfung und im Durchgang. Vorausgewählt ist die Startklasse des Ordners (geerbt,
  sonst die Vorgabe 3–5x; Wunsch des Nutzers vom 30.11.2026) – sie gilt beim Festschreiben, bis die Prüfer:in eine
  andere wählt. Die Auswahl nennt die Klassen „… seit der letzten Prüfung“ (statt „jährlich“), die Erklärung steht im
  „i“; das Banner „Lebensende bisher …“ im Prüfformular ist entfallen (alles drei Wünsche vom 30.11.2026). Zeitraum, Hilfetext, letzte Angabe und eine Vorschau je
  Klasse („Nach dieser Prüfung … verbraucht · voraussichtlich ablegereif am …“). Ohne Wahl kein Festschreiben; ist das
  Lebensende mit der gewählten Nutzung am Prüftag erreicht, ist „einsatzbereit“ gesperrt; liegt es vor der nächsten
  Fälligkeit, sagt ein Hinweis (auch im Festschreib-Dialog), dass sich die nächste Prüfung vorziehen lässt. Eine
  Berichtigung übernimmt die Angabe des Originals und ersetzt es in der Rechnung. Das Protokoll (PDF/A) druckt Nutzung,
  Zeitraum, Verbrauch und Ablegedatum mit der maßgeblichen Grenze.
- **Anzeige:** Feld „Lebensdauer“ der Artikelseite mit Balken (seit dem 08.12.2026 Anthrazit statt grün: Ablegedatum
  nach der nächsten Fälligkeit, gelb: davor, rot: erreicht), Verbrauch, Ablegedatum mit Grenze, Herstellergrenze, Stand
  der letzten Prüfung und „Verlauf der Berechnung anzeigen“; kompakt auch im Artikelkopf neben der nächsten Prüfung
  („Nächste Prüfung … · Lebensdauer 66,0 % verbraucht“, gelb mit „ablegereif am …“; Maßnahmenplan 08.12.2026, Phase 3,
  F19). Spalte „Lebensdauer“ („66 % verbraucht“ mit kleinem Balken in denselben Farben, sortierbar; seit Phase 3, F6) in
  allen Artikellisten, in engen Breiten klein unter dem Status („Lebensdauer 66 % verbraucht“); Filter „Lebensende in 12
  Monaten“ (bereits erreichte eingeschlossen) im Bestand.
- **Startklasse je Ordner** (Ordner → Bearbeiten, wer den Ordner verwaltet): Nutzung für Zeit ohne Angabe – alle Prüfungen
  vor Schema 41 und neue Artikel bis zu ihrer Eingangsprüfung. Unterordner erben sie wie das Prüfintervall, maßgeblich
  ist die Heimat des Artikels heute (Verschieben rechnet neu); hat kein Ordner der Kette eine, gilt die **Vorgabe 3–5x
  jährlich** (Wunsch des Nutzers vom 30.11.2026; „nicht bekannt“ bleibt als Startklasse wählbar). Beim Wählen zeigt
  der Dialog, wie viele Artikel im Zweig damit auf „Lebensdauer erreicht“ stehen bzw. in 90 Tagen ablaufen (jetzt
  gegen danach).
- **Einführung ohne Schalter (Entscheidung F5 b):** Mit dem Deploy gilt die Rechnung sofort. Gleich nach Schritt 41
  rechnet der erste Start den Bestand einmal nach (Merker `lebensdauer_nachgerechnet` in `mat_meta`, Journal mit Grund
  „Einführung“). Bis ein Materialwart eine Startklasse setzt, rechnet der Altbestand mit der Vorgabe 3–5x jährlich (7
  Jahre; bis zum Nachtrag vom 30.11.2026 „nicht bekannt“, 6 Jahre) – ältere Artikel stehen dann auf „Lebensdauer
  erreicht“, und am nächsten Morgen folgen die Erinnerungsmails (bekannt und so entschieden). Vorher lohnt der Blick auf
  die Vorschau der Seite „Lebensdauer nach Nutzung“.
- **Offener Antrag „Lebensende“:** Er nennt das wirksame Lebensende als alten Wert. Ändert eine Prüfung es inzwischen,
  lässt er sich nur noch ablehnen (wie nach einem Produktwechsel im Katalog).
- **Rückweg:** nur über die Sicherung vor dem Deploy (ein älterer Stand übergeht Tabelle und Spalten und rechnete wieder
  nur mit der Herstellergrenze).

**Test auf dev** (mit dem vorhandenen Beispielbestand): 1. Übersicht → „Lebensdauer nach Nutzung“: Vorschau je
Gliederung lesen (wie viele Artikel stehen mit „nicht bekannt“ auf „erreicht“). 2. Startklassen an DEMO-Ordnern setzen
(Ordner → Bearbeiten → „Startklasse“, etwa Zentrallager „1–2x jährlich“, Reserve „ohne Benutzung“, Fahrzeuge „3–5x“,
Einsatzgruppen „bis zu 10x“) und die Vorschau im Dialog prüfen. 3. Einen Artikel ansehen (Feld „Lebensdauer“, Verlauf),
prüfen mit einer Klasse (Vorschau, Sperre, Hinweis), festschreiben und das Protokoll öffnen. 4. Bestand: Spalte
„Lebensdauer“ sortieren, Filter „Lebensende in 12 Monaten“. 5. Als Plattform-Verwaltung die Wertetabelle ändern und
„Lebensdauer neu berechnen“. Ein neu angelegter Beispielbestand setzt Startklassen und je Prüfung eine Klasse von selbst.

### Erinnerungsmails (Materialablage)

Die Anwendung verschickt die Erinnerungsmails selbst – ohne Cron und ohne Handgriff auf dem VPS: Jeder
Arbeitsprozess startet mit der ersten Anfrage einen Hintergrundlauf, der alle 15 Minuten aufwacht und **einmal am Tag
ab 6 Uhr deutscher Zeit** arbeitet. Dass zwei Arbeitsprozesse, ein Neustart oder die Kommandozeile nie doppelt mahnen,
regeln Tagesmarken in der Datenbank und das Erinnerungslog – außer, wenn ein Prozess genau zwischen der Annahme einer
Mail und ihrem Vermerk endet (etwa beim Neustart nach einem Deploy kurz nach 6 Uhr); dann kommt diese eine Mail am
nächsten Morgen noch einmal. Ausgefallene Tage holt der nächste Lauf nach (mit der höchsten erreichten Stufe).

- **Einschalten in der Produktion im Browser**: Leitstelle → Einstellungen → Materialablage → „Erinnerungsmails
  verschicken“. Die **Vorgabe ist aus**. Nicht in der `.env` einschalten – die Entwicklung kopiert sie. Nach dem
  Einschalten kommen die ersten Mails binnen 15 Minuten, danach jeden Morgen. Der erste Lauf schickt den Rückstand:
  alles, was schon in einem Fenster liegt, einmal.
- **Aus** heißt: keine Mails, kein Log. Der tägliche Pflegeteil läuft trotzdem – Journaleintrag „Freigabe
  abgelaufen“, Löschen des Erinnerungslogs nach 13 Monaten, Kürzen des Protokolls der globalen Suche und des
  Mailfehler-Protokolls (13 Monate, erledigte Zeilen 3 Monate).
- **Ohne `SMTP_HOST`** wird nichts versucht; die Übersicht sagt dann „kein Mailserver eingerichtet“.
- **Stand und Probelauf**: Materialablage → Übersicht, ganz unten (nur Material- und Plattform-Verwaltung): an/aus/gesperrt,
  letzter Lauf mit Uhrzeit, Zahl der Mails und Fehlschläge, dazu der Textlink „Probelauf ansehen“ – er zeigt je
  Empfänger Betreff und Text des nächsten Laufs (heute, oder morgen, wenn heute schon verschickt wurde) und nennt
  Ordner mit „Erinnerungen aus“. Er verschickt und vermerkt nichts. Steht der Lauf (nach 7 Uhr noch keiner), ist eine
  Mail gescheitert oder gab es einen Fehler, steht das zusätzlich gelb oben auf der Übersicht. Eine gescheiterte Mail
  geht am nächsten Morgen erneut.
- **DEMO-Bestand im Probelauf ansehen** (für dev, wo alles DEMO ist): Hat der Probelauf DEMO ausgelassen, bietet er das
  Kästchen „DEMO-Bestand einbeziehen (nur Ansicht)“. Mit Haken zählen DEMO-Artikel, DEMO-Freigaben und DEMO-Konten
  wie echte; solche Mails tragen die Marke „DEMO“, „DEMO – geht nie hinaus“ und „[DEMO]“ im Betreff. Der echte Lauf
  lässt DEMO immer aus – eine Mail mit DEMO lässt sich weder verschicken noch vermerken.
- **Kommandozeile** (im Container; `VIDEOPFLEGE=0` hält den Videolauf aus dem kurzen Prozess heraus):

  ```bash
  # Probelauf: zeigt die Mails des nächsten Laufs mit Adressen, verschickt und schreibt nichts – geht auch bei „aus“
  docker exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material remind --trocken
  # Probelauf für einen bestimmten Tag (Fälligkeiten dieses Tages, Rechte von heute)
  docker exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material remind --trocken --stichtag 2026-11-01
  # Probelauf mit DEMO-Bestand (nur Ansicht, etwa auf dev) – --demo geht nur zusammen mit --trocken
  docker exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material remind --trocken --demo
  # Echter Lauf jetzt (nur bei eingeschaltetem Versand und mit Mailserver); --erneut schickt am selben Tag noch einmal,
  # was nicht im Log steht
  docker exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material remind
  ```

  Rückgabewert 0 = in Ordnung, 1 = eine Mail ist gescheitert oder ein Fehler steht im Stand, 2 = Versand aus,
  gesperrt, kein Mailserver oder falscher Aufruf (`--stichtag` oder `--demo` ohne `--trocken`, unlesbares Datum). Ein
  Cron auf dem Host ist nicht nötig; einer mit `remind` mahnte trotzdem nicht doppelt.
- **Die Entwicklung bleibt still**: `MATERIAL_ERINNERUNGEN_SPERRE` (nur in der `.env`, kein Wert im Browser übersteuert
  sie) sperrt den Versand. Ohne Eintrag greift sie, wenn `STROEMIS_NAME` auf `-dev` endet – das setzt
  `dev-einrichten.sh`, die bestehende Entwicklung ist also ohne Handgriff gesperrt; künftige Einrichtungen tragen
  `MATERIAL_ERINNERUNGEN_SPERRE=1` zusätzlich ausdrücklich ein. Die Übersicht auf dev zeigt „in dieser Umgebung
  gesperrt“; der Probelauf geht trotzdem, mit dem Kästchen „DEMO-Bestand einbeziehen“ auch für den DEMO-Bestand. Wer
  auf dev bewusst Mails ausprobieren will, setzt `MATERIAL_ERINNERUNGEN_SPERRE=0` (DEMO-Konten bekommen auch dann
  nichts).
- **Datenbank der Produktion auf dev einspielen**: Die Sperre schützt vor Mails. Damit auch die übrigen Einstellungen
  der Produktion (Mailserver, `BASE_URL`) nicht gelten, dort `EINSTELLUNGEN_AUS=1` setzen.
- **Je Ordner abschalten**: Ordner → Bearbeiten → Reiter „Ordner“ → „Erinnerungsmails aus“ (nur wer den Ordner
  verwaltet; gilt für alle Unterordner, steht im Journal). Ablaufende Freigaben melden sich weiter, ebenso „Deine PSA“ an
  die Personen, denen dort etwas zugeordnet ist – dafür zählt nur ihr eigener Haken im Profil (Entscheidung E2 B vom
  26.10.2026; bis dahin fiel der Abschnitt mit dem Ordner weg).

## Konfiguration

Beim ersten Start richtet `.env` die Anlage ein (Vorlage: `.env.example`). Danach lässt sich
fast alles davon **im Browser** ändern: **Leitstelle → Einstellungen**. Jedes Feld zeigt dort,
woher sein geltender Wert kommt – hier gesetzt, aus der `.env` oder eingebaute Vorgabe – und
lässt sich einzeln zurücksetzen.

In der Leitstelle heißt die `.env` „Grundeinstellung auf dem Server“: Die Marke an jedem Feld sagt „hier gesetzt“,
„Grundeinstellung“ (aus der `.env`) oder „Vorgabe“; den Namen der Variablen zeigt ihr Tooltip, die Tabelle unten nennt alle.
Die Felder stehen je Gruppe (Seite, Riegenkarten, Materialablage, E-Mail, Ankerplätze, Grenzen, Sicherheit) in einem
zugeklappten Abschnitt.

Ein im Browser gesetzter Wert hat **Vorrang** vor der `.env`. Andernfalls ließe sich etwas
einstellen, ohne dass es wirkt, und der Grund stünde in einer Datei auf dem Server. Die Werte
liegen in der Datenbank und gelten sofort in allen Arbeitsprozessen; ein Neustart ist für keine
Einstellung nötig.

Nur in der `.env` einstellbar bleiben `SECRET_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `DATA_DIR`,
`VIDEOPFLEGE`, `MATERIAL_ERINNERUNGEN_SPERRE` und `MATERIAL_RECHERCHE_JE_MONAT`. Das Mailkennwort und der Schlüssel
für die Claude API (seit 21.11.2026) werden gespeichert, aber nie wieder ausgeliefert – auch nicht an die
Plattform-Verwaltung.

> **Notausgang:** Hat eine Einstellung die Anwendung unbedienbar gemacht – der klassische Fall
> ist `COOKIE_SECURE` an, während der Zugriff über einfaches HTTP läuft –, käme niemand mehr an
> die Oberfläche, um sie zurückzunehmen. Dafür gibt es `EINSTELLUNGEN_AUS=1`: Damit gilt wieder
> allein die `.env`, die gespeicherten Werte bleiben erhalten.

| Variable | Bedeutung |
| --- | --- |
| `BASE_URL` | Öffentliche Adresse, wird in E-Mail-Links verwendet |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Erstes Konto mit Verwaltungsrecht, wird beim Start angelegt |
| `SECRET_KEY` | Sitzungsschlüssel; leer = wird erzeugt und unter `/data/secret_key` gespeichert |
| `ALLOW_REGISTRATION` | Selbstregistrierung erlauben (`true`/`false`) |
| `COOKIE_SECURE` | Cookies nur über HTTPS (`true` im Produktivbetrieb) |
| `MAX_UPLOAD_MB` | Obergrenze je Hochladevorgang (Standard 5120 = 5 GB) |
| `MAX_REQUEST_MB` | Obergrenze einer gewöhnlichen Anfrage ohne Upload (Standard 1) – begrenzt auch die Länge einer Wiki-Seite. Gilt auch am Datenstrom; Anfragen ohne `Content-Length` (chunked) werden mit 411 abgewiesen |
| `SITE_NAME` | Name der Anwendung in Betreffzeilen und Absendern |
| `PUBLIC_HOST`, `PUBLIC_URL` | Subdomain und Adresse der früheren öffentlichen Strömipedia (seit 01.11.2026 nur Einstieg zur Anmeldung) |
| `KONTAKT_EMAIL` | Kontaktadresse für Fragen und Anliegen (Vorgabe `verwalter@stroemis.de`): im Fuß jeder Seite – angemeldet, Anmeldung, Fehlerseiten – und im Satz vor dem Bestandsimport der Materialablage. Leer gesetzt: Die Angabe entfällt; keine gültige Adresse: Warnung im Log, es gilt die Vorgabe. Auch unter „Leitstelle → Einstellungen“ (Gruppe „Seite“, „Kontaktadresse“) – dort lehnt Speichern eine ungültige Adresse ab |
| `FEHLER_EMAIL` | Adresse für Fehler und Verbesserungsvorschläge (Vorgabe `bugs@stroemis.de`): im Fuß jeder Seite und im Hinweis „Entwicklungsserver“ auf dev (Betreff „strömis.de dev: “). Leer: Die Angabe entfällt, der Hinweis bleibt ohne den Satz. Sonst wie `KONTAKT_EMAIL` („Adresse für Fehlermeldungen“) |
| `ADMIN_NOTIFY_EMAIL` | Empfänger für Kontoanfragen (leer = das dienstälteste Konto mit Plattform-Verwaltung; es geht bewusst genau eine Mail hinaus, damit die Antwortzeit nicht verrät, ob eine Adresse schon ein Konto hat – die übrigen sehen die Anfrage unter „Leitstelle → Nutzer“) |
| `LOGIN_SLIDESHOW` | Slideshow auf der Anmeldeseite (`true`/`false`) |
| `SMTP_*`, `MAIL_FROM` | Mailversand für Passwort-Reset; ohne `SMTP_HOST` steht der Link im Container-Log (`docker compose logs`) |
| `SMTP_ENVELOPE_FROM` | Absender des Umschlags (Return-Path). Leer = die Adresse aus `MAIL_FROM`; gegen sie prüft der Empfänger SPF (siehe „Damit Mails ankommen“) |
| `WIKI_MAX_REVISIONS` | Fassungen je Wiki-Seite im Verlauf (Standard 100, `0` = alle behalten) |
| `WIKI_IMPORT_MB` | Obergrenze eines Wiki-Imports als ZIP (Standard 200) |
| `MAP_CENTER`, `MAP_ZOOM`, `TILE_URL`, `TOPO_URL`, `SAT_URL` | Kartenstart und Kachelquellen; `SAT_URL` ist das Luftbild und die Startansicht (leer = nur Straßenkarte) |
| `SAT_LABELS_URL` | Beschriftungsebenen über dem Luftbild (Straßen, Orts- und Gewässernamen), mehrere durch Komma; leer = keine |
| `TILE_ATTRIBUTION`, `TOPO_ATTRIBUTION`, `SAT_ATTRIBUTION` | Rechtehinweise unter der Karte (leer = Vorgaben von OSM, OpenTopoMap und Esri) |
| `MATERIAL_BALD_FAELLIG_TAGE` | Materialablage: so viele Tage vor der nächsten Prüfung gilt ein Artikel als „bald fällig“ (Standard 30, erlaubt eine ganze Zahl von 0 bis 365; ein anderer Wert in der `.env` – etwa `abc` oder `1000` – gilt nicht: Die App startet trotzdem, schreibt eine Warnung ins Log und nimmt die Vorgabe 30, und die Leitstelle zeigt 30 als Vorgabe. Auch unter „Leitstelle → Einstellungen“ – dort lehnt Speichern andere Werte ab, und ein unbrauchbarer gespeicherter Wert gilt nicht: dann wirkt und erscheint der Wert aus `.env` bzw. Vorgabe, in jedem Arbeitsprozess gleich) |
| `MATERIAL_ERINNERUNGEN` | Materialablage: Erinnerungsmails verschicken (`true`/`false`, Standard `false`). Im Browser einschalten (Leitstelle → Einstellungen), nicht hier – die Entwicklung kopiert die `.env` |
| `MATERIAL_ERINNERUNGEN_SPERRE` | `1` sperrt die Erinnerungsmails hart, `0` hebt die Sperre auf; ohne Eintrag gesperrt, wenn `STROEMIS_NAME` auf `-dev` endet. Nur in der `.env` – kein Wert im Browser übersteuert sie |
| `ANTHROPIC_API_KEY` | Materialablage: Schlüssel für die Recherche per Claude API an Produktmeldungen und im Produktdialog. Leer = kein Start (kein Knopf, kein Reiter „Recherche“, Start und Abbrechen 503; vorhandene Vorschläge bleiben lesbar). Auch unter „Leitstelle → Einstellungen“ (geheim wie das Mailkennwort, Vorrang vor der `.env`); je Umgebung ein eigener Schlüssel mit Monatslimit in der Anthropic-Console (siehe „Recherche per Claude API (Materialablage)“) |
| `MATERIAL_RECHERCHE_JE_MONAT` | Materialablage: Recherchen je Kalendermonat (deutsche Zeit), app-weit; jeder Start zählt (Standard 20, ganze Zahl ≥ 0; anderes gilt nicht). Nur in der `.env` |
| `VIDEOPFLEGE` | `0` schaltet den Hintergrundlauf ab, der nach dem Start Bestandsvideos nach H.264 wandelt (Standard: an) |
| `EINSTELLUNGEN_AUS` | `1` setzt alle im Browser gespeicherten Werte außer Kraft – dann gilt allein diese Datei |
| `GEOCODE_URL` | Adresssuche beim Platzieren von Bildern (leer = abgeschaltet). Die öffentliche Nominatim-Adresse erlaubt eine Anfrage je Sekunde; wer viel sucht, betreibt eine eigene. |

Ohne `ADMIN_EMAIL`/`ADMIN_PASSWORD` bekommt der erste Nutzer, der ein Konto anfragt, sofort überall Verwaltungsrecht. Ohne SMTP werden Kontoanfragen nicht per Mail gemeldet – offene Anfragen stehen aber immer oben unter „Nutzer“.

## Wie die Anwendung abgesichert ist

- **Anmeldung:** Sitzungs-Cookie (HttpOnly, SameSite=Lax, mit `COOKIE_SECURE` nur über HTTPS), Passwörter als Werkzeug-Hash. Schreibende API-Aufrufe verlangen `Sec-Fetch-Site: same-origin` und einen JSON-Body oder `X-Requested-With` – ein Formular von einer fremden Seite erfüllt das nicht.
- **Passwort-Reset:** Der Link trägt den Token hinter `#`. Fragmente schickt der Browser nicht an den Server, der Token steht also weder im Zugriffsprotokoll noch im Referer. Das Protokoll von Gunicorn führt ohnehin nur den Pfad, nicht die Abfrage. Ein Token wird ungültig, sobald das Passwort geändert wurde; gesperrte und noch nicht freigegebene Konten weist der Reset ab.
- **Kontoanfragen** antworten immer gleich, auch wenn es die Adresse schon gibt – von außen ist nicht zu erkennen, wer hier ein Konto hat. Der Inhaber bekommt stattdessen eine Hinweismail.
- **Medien:** Bilder und Videos hinter der Anmeldung werden als `Cache-Control: private` ausgeliefert, landen also in keinem gemeinsamen Zwischenspeicher. Alle Mediendateien bekommen eine eigene, sehr enge CSP – auch ein direkt aufgerufenes SVG kann damit nichts ausführen.
- **Sitzungsschlüssel:** wird beim ersten Start exklusiv angelegt, damit nicht zwei Gunicorn-Worker mit verschiedenen Schlüsseln starten (das äußerte sich sonst in sporadischen Abmeldungen).
- **JavaScript-Bibliotheken** werden beim Bauen gegen `vendor.sha256` geprüft. Nach einem Versionswechsel im Dockerfile die Prüfsummen neu erzeugen (Anleitung steht in der Datei).
- **Wiki-Inhalte** werden im Browser gerendert und mit DOMPurify bereinigt; Seiten liefern eine CSP mit Nonce, kein `unsafe-inline` für Skripte. Das `style`-Attribut wird aus Inhalten entfernt (sonst ließe sich die Oberfläche aller Leser überlagern), ebenso Formulare, Rahmen und ids, die die Oberfläche selbst benutzt. Der Editor bekommt dieselbe Reinigung als Option mit; was er speichert, läuft beim Anzeigen in jedem Fall erneut durch sie – der Schutz der Leser hängt nicht am Editor. Bilder dürfen nur vom eigenen Server und von den eingestellten Kachelservern kommen – ein Bild von einer fremden Adresse meldete dieser sonst jeden Aufruf. Externe Bilder in Seiten bitte hochladen statt verlinken.
- **Editor und Browserspeicher:** Wer den Editor verlässt, während eine Speicherung läuft, verliert nichts – der letzte Stand wird nach deren Antwort nachgesendet, und der Browser-Entwurf bleibt, bis sein Inhalt gesichert ist. Beim Abmelden werden Entwürfe und Prüfungsdaten aus dem Browserspeicher entfernt. Eingebaute Abschnitte und das Live-Nachziehen lesen Seiten mit `?leise=1`, zählen also nicht als Besuch.
- **Anfragegrößen:** Jede Route hat ihre Grenze (1 MB normal, 8 MB Profilbild, 25 MB Excel-Import, 200 MB Wiki-Import `WIKI_IMPORT_MB`, `MAX_UPLOAD_MB` für Filme), und sie gilt am Datenstrom; eine Anfrage ohne `Content-Length` (chunked) wird mit 411 abgewiesen. Zwischendateien großer Uploads und der ZIP-Export liegen unter `/data/tmp`, nicht im Container.
- **Sitzungen** sind an den Passwortstand gebunden: Wer sein Passwort ändert oder zurücksetzt, meldet damit alle anderen Browser ab. „Passwort vergessen“ ist je Absender und je Adresse gebremst, der Versand läuft im Hintergrund (die Antwortzeit verrät nicht, ob es das Konto gibt).
- **Verschieben (Strömipedia):** Elternseite oder Stelle im Baum ändert nur, wer die Seite auch in den Papierkorb legen darf – ihr Ersteller ab Redakteur oder die Wiki-Verwaltung (Entscheidung des Nutzers vom 01.11.2026). Eine Bearbeitungsfreigabe reicht zum Bearbeiten, nicht zum Umhängen: Sonst ließe sich eine fremde Seite unter eine eigene lesebeschränkte hängen und wäre für alle anderen verschwunden. Gilt für `PUT /api/wiki/pages/<id>` (`parent_id`, `position`) und `PUT /api/wiki/reorder` (Einträge, die Elternseite und Stelle behalten, bleiben unberührt); der Seitenbaum lässt nur solche Seiten ziehen und nur dorthin ablegen, wo es der Server annimmt.
- **Abmelden und „Zurück“:** Kommt eine angemeldete Seite aus dem Seitenspeicher des Browsers zurück (bfcache), fragt sie `/api/me` und lädt neu, wenn die Sitzung nicht mehr diesem Konto gehört oder niemand antwortet – nach dem Abmelden zeigt „Zurück“ so die Anmeldung statt der zuletzt gelesenen Seite. Der Speicherstand einer offenen Prüfung (Materialablage, `sessionStorage`) trägt die Kontokennung im Schlüssel.
- **Lesebeschränkte Abschnitte:** Herausverschieben darf nur, wer die Beschränkung aufheben dürfte (Ersteller des Abschnitts oder Wiki-Verwaltung); Fehlermeldungen nennen keine Titel fremder Seiten; unter eine Seite hängen kann nur, wer sie lesen darf. In den Papierkorb legen oder endgültig löschen kann ein Redakteur nur eigene Seiten und nur Teilbäume ohne Seiten anderer Ersteller; ein Mitglied löscht keine Seiten, die Wiki-Verwaltung jede (`can_delete`).
- **Wiki-Import (ZIP):** nur die Wiki-Verwaltung (Mitglied 403, bevor die Datei gelesen wird). Geprüft wird vor dem Entpacken: Zahl der Einträge (höchstens 2000) und Größe des Inhaltsverzeichnisses (512 KB) aus dem Ende-Satz, keine doppelten Namen, nichts verschlüsselt, entpackt höchstens 1 GB, je Eintrag ab 1 MB ein Packverhältnis bis 100:1; gelesen wird nie mehr als die angegebene Größe. Pfade nur relativ – `..`, führender Schrägstrich, Rückstrich, Laufwerk, Steuerzeichen, symbolische Verweise und mehr als 20 Ebenen brechen ab; `__MACOSX/`, versteckte Dateien und `Thumbs.db` werden still übergangen. Seiten je höchstens `MAX_REQUEST_MB` (wie im Editor), zusammen höchstens 64 MB, UTF-8 ohne Nullzeichen. Anhänge gehen durch dieselbe Ablage wie beim Hochladen (Endung, Pixelgrenze, Bilder neu geschrieben); Videos nimmt der Import nicht mit. Geschrieben wird in einer Transaktion; scheitert sie, löscht der Import die schon abgelegten Dateien.
- **HTML-Bausteine** stellt nur die Wiki-Verwaltung ein – die Endung wird dafür genauso bestimmt wie bei der Ablage, auch wenn der Browser statt eines Dateinamens nur einen Inhaltstyp mitschickt.
- **Videos:** ffmpeg arbeitet nur mit lokalen Dateien (`-protocol_whitelist`), entfernt beim Wandeln und beim Umpacken die Begleitangaben (Aufnahmeort vom Telefon) und läuft je Arbeitsprozess nur einmal zugleich. Der ZIP-Export packt jede Datei einmal, auf Platte, bis 2 GB.
- **Aufräumen:** Nach dem Start entfernt der Hintergrundlauf Artikeldateien unter `media/wiki`, die seit einer Woche weder eine Seite noch eine Fassung im Verlauf nennt (Uploads ohne Speichern, alte Zuschnitte, Anhänge endgültig gelöschter Seiten, abgebrochene Umwandlungen), und WebP-Fassungen unter `media/wiki_webp`, deren PNG nicht mehr da ist.
- **Anmeldeseite:** Die Slideshow zeigt je Tag dieselbe Auswahl, nicht bei jedem Aufruf andere Bilder – sonst ließe sich der Bestand ohne Anmeldung einsammeln.
- **Protokolle (Materialablage):** Festgeschriebene Prüfungen, Aussonderungen und Durchgänge ändert auch die Datenbank nicht mehr (Trigger); die PDF-Dateien liegen schreibgeschützt unter `/data/pdf` und werden nur ausgeliefert, wenn ihre Prüfsumme noch stimmt. WeasyPrint lädt beim Rendern nichts aus dem Netz und keine fremden Dateien – nur die eigenen Schriften; Bilder kommen eingebettet. Die öffentliche Seite „Echtheit prüfen“ `/materialablage/pruefen` speichert nichts, nennt keine Personendaten und ist je Adresse auf 20 Prüfungen in 15 Minuten und 200 MB je Datei gebremst.
- **Trennung je Gliederung (Materialablage):** Rechte am Bestand gibt es für Mitglieder nur über Freigaben je Ordner (alle Bestände sieht nur die Material-Verwaltung); der Server prüft sie bei jeder Anfrage, und ohne Stufe im Modul wirkt keine. `tests/test_mat_freigaben.py` (`test_ohne_stufe_rundum`) ruft jede Route des Moduls mit einem Konto auf, das Freigaben, aber keine Stufe hat (403 vor jeder Frage nach dem Gegenstand). Was ein Konto nicht sieht, antwortet wie etwas, das es nicht gibt – 404 mit derselben Meldung, ob die Kennung im Pfad oder im Inhalt der Anfrage steht; 403 nur, wenn man den Gegenstand sieht, die Aktion aber nicht darf. Listen, Zählungen, Suche, Exporte, Rückrufe und Meldungen filtert der Server, nicht die Oberfläche. Mediendateien prüft er je Datei (Ordnerfoto am Ordner, Befundfoto und Prüfanhang am Artikel, Meldungsfoto an der Meldung; Produktbilder und Herstellerdokumente für alle mit Zugang). Die globale Seriennummernsuche, der Steckbrief nach einem QR-Scan und die Meldung „gibt es schon in einem Bereich, den du nicht siehst“ beim Anlegen stehen jedes Mal zwölf Monate mit Namen im Protokoll – ungebremst, die Kontrolle ist dieses Protokoll; gesucht wird nur nach der ganzen Herstellerseriennummer, nach ausdrücklicher Bestätigung und nur unter dem, was man nicht sieht. Die Personensuche für Freigaben und Zuordnung zeigt ab drei Zeichen nur Name, Gliederung und ob jemand Prüfer ist – keine E-Mail. `tests/test_mat_trennung.py` ruft jede Route des Moduls mit Kennungen einer fremden Gliederung auf und sucht deren Merkmale in allen Antworten.
- **Export und Katalogaustausch (Materialablage):** Exporte gibt es nur mit lesen oder verwalten am Ordner (Freigaben je Ordner); Werte, die eine Tabellenkalkulation als Formel läse (`=`, `+`, `-`, `@` am Anfang), stehen in der CSV mit vorangestelltem `'`. Das Protokoll-ZIP gibt nur Dateien heraus, deren Prüfsumme noch stimmt, und entsteht als Zwischendatei unter `/data/tmp` (höchstens 2 GB). Den Katalog exportieren und importieren nur die Material-Verwaltung. Der Import liest aus dem ZIP nur die Einträge, auf die `katalog.json` verweist (keine absoluten Pfade, kein `..`, keine doppelten Namen), prüft Zahl, Größe und Packverhältnis der Einträge vor dem Lesen und lässt Bilder und Dokumente durch dieselben Prüfungen wie beim Hochladen (Endung, Inhalt, Größe, Pixel); ein Fehler irgendwo speichert nichts.
- **Übungssperre (Einführung):** Eine Übung läuft ganz im Browser – die Schicht in `einfuehrung.js` beantwortet jede Anfrage der Seite aus dem Übungsbestand. Zweite Absicherung auf dem Server (`einfuehrung.sperre`, erster Schritt von `csrf_guard`): Eine Übungsanfrage – Kopfzeile `X-Uebung: 1` oder ein Referer derselben Herkunft mit `uebung=` im Abfrageteil (so auch Bilder, Beacons, Datei-Links und neue Fenster) – bekommt an `/api/` und `/media/` (auch lesend), mit jeder schreibenden Methode und an jede Datei (Endung, `…/pdf`, `…/sammelprotokoll`) 403 „In der Übung gesperrt – es wird nichts gespeichert.“. Durch gehen nur der Merker (`/api/einfuehrung/…`), `GET /api/me`, Abmelden (`POST /api/auth/logout`, ändert nur die Sitzung), `/static/` und Seitenaufrufe. Seiten gibt es in der Übung nur mit Übungszweig (`einfuehrung.UEBUNGSSEITEN`): Jeder andere Seitenaufruf mit `uebung=` – oder aus einer Übungsseite heraus unter einem Modulpfad (Meine PSA, Echtheit prüfen, Bericht, Bestandsimport, Druck der Riegenkarten …) – bekommt vor der Route die Fehlerseite „In der Übung nicht verfügbar“ (403) mit „Zurück zur Übung“; die Kopfleiste führt ohne Referer hinaus. Eine Übungsseite hat eine engere CSP: Bilder, Medien und Rahmen nur aus `/static/` (dazu `data:`, `blob:`, Kartenkacheln), Verbindungen nur zu den Ausnahmen, `default-src 'none'` (kein Prefetch) mit `manifest-src 'self'`, Worker nur der Service Worker (`worker-src …/sw.js`) – so erreicht auch ein Element mit `referrerpolicy="no-referrer"` `/api/` und `/media/` nicht; dazu `Cache-Control: no-store`. Einzige Ausnahme unter `/media/`: Aus der Übung der Materialablage laden die Produktbilder der Katalogauswahl (`einfuehrung.katalog_bilder`, Web- und Vorschaufassung) – nur mit GET, nur genau diese Dateien, in Sperre und `img-src` der CSP gleich; die Medienroute prüft danach wie immer Anmeldung und Modulzugang. Die Schicht hält auch Downloads (`<a download>`, auch losgelöst) an. Alte Adressen leiten aus der Übung mit der Kennung weiter (`einfuehrung.mit_kennung`, ohne Zwischenspeicher). Eine Übung gilt nur, wenn ihr Teil für das Konto gilt – die Stufe in der Übung ist nie höher als die echte. `tests/test_einfuehrung.py` ruft jede Regel unter `/api/` mit jeder Methode und jede Seitenregel der Module mit `uebung=` auf und prüft, dass sich die Datenbank nicht ändert.

## Damit Mails ankommen

Die Anwendung verschickt nur wenige, dafür wichtige Mails: Passwort-Reset, Kontofreigabe,
Benachrichtigung an Beobachter. Ob sie ankommen, entscheidet nicht die Anwendung, sondern das
DNS der Absenderdomain. Empfänger prüfen drei Dinge:

- **SPF** – ein TXT-Eintrag auf der Domain, der sagt, welche Server für sie versenden dürfen.
  Fehlt er, gilt jede Mail als ungedeckt.
- **DKIM** – eine Signatur, die der versendende Mailserver anbringt. Sie entsteht nur, wenn die
  Mail über genau diesen Server hinausgeht.
- **DMARC** – die Ansage, was bei Misserfolg geschehen soll. `p=reject` heißt: wegwerfen. Es
  genügt, wenn SPF **oder** DKIM passt, aber die geprüfte Domain muss zu der in `MAIL_FROM`
  gehören – dafür sorgt der Umschlagabsender (`SMTP_ENVELOPE_FROM`, leer = wie `MAIL_FROM`).

Die Anwendung tut, was von ihrer Seite möglich ist: `Message-ID` und `Auto-Submitted` in jeder
Mail, der Anzeigename als ein sauber kodiertes Wort, und die Antwort des Mailservers landet im
Log statt im Nichts. **Testmail senden** in der Leitstelle (Reiter „Einstellungen“, Gruppe „E-Mail“) verschickt eine Probemail und
zeigt wörtlich, was der Mailserver dazu sagt – Verbindung, Anmeldung, abgewiesener Empfänger.

### Wenn Mails trotzdem im Spam landen

In der Reihenfolge, in der es sich lohnt:

1. **Die Absenderdomain.** Sie wiegt schwerer als alles andere. Exotische Endungen (`.tech`,
   `.xyz`, `.top`) werden von manchen Empfängern pauschal abgewiesen – die DLRG-Server tun
   genau das (`550 5.7.1 Absender-TLD nicht erlaubt`). Eine `.de`-Domain, die zur Seite gehört,
   löst dieses Problem vollständig und ist durch nichts zu ersetzen.
2. **SPF, DKIM und DMARC vollständig** auf ebendieser Domain. Alle drei, nicht zwei davon.
   Bei DMARC mit `p=none` anfangen und die Berichte lesen, bevor auf `quarantine` oder
   `reject` gestellt wird.
3. **Ausrichtung.** Die Domain im Umschlagabsender muss zu der in `MAIL_FROM` passen, sonst
   scheitert DMARC trotz gültigem SPF. Beides steht unter Leitstelle → Einstellungen → E-Mail.
4. **Rückwärtsauflösung (PTR)** der versendenden IP auf einen Namen der Domain, und dieser
   Name wieder auf die IP. Fehlt sie, stuft fast jeder Empfänger herab.
5. **Ein bedienter Posteingang** hinter der Absenderadresse. `noreply@` ist verbreitet und
   wird trotzdem schlechter bewertet als eine Adresse, an die man antworten kann.
6. **Über einen Versanddienst schicken** (Postmark, Brevo, Mailjet, der Mailserver des
   Hosters), statt selbst zuzustellen. Deren Adressbereiche haben einen Ruf, ein einzelner
   Server hat keinen. Bei den meisten heißt das: `SMTP_ENVELOPE_FROM` auf eine Adresse ihrer
   Domain setzen, `MAIL_FROM` bleibt die eigene.
7. **Aufwärmen.** Eine Domain, die jahrelang nichts verschickt hat und plötzlich Mails an
   dieselbe Empfängerdomain schickt, fällt auf. Erst wenige, dann mehr.

Nicht zielführend: den Text umschreiben, Bilder weglassen oder auf Wörter wie „Passwort“
verzichten. Bei transaktionalen Mails entscheidet fast ausschließlich die Absenderdomain.

## Stufe Redakteur (01.11.2026)

Wunsch des Nutzers (28.10.2026, Entscheidungen vom 28.10. und 01.11.2026): In Strömipedia, Ankerplätzen und
Riegenkarten gibt es zwischen Mitglied und Verwaltung die Stufe **Redakteur** – Mitglieder lesen (und bewerten in den
Riegenkarten dort, wo sie eingetragen sind), Redakteure legen eigene Inhalte an, die Verwaltung darf alles. Was jede
Stufe darf, steht oben unter „Rechte-Matrix statt Rollen“ und in der Leitstelle (Hilfe „Rechte je Modul“, Hinweis am
Auswahlfeld). Kurz die Regeln, die nicht offensichtlich sind:

- **Zahlen:** In allen fünf Spalten `users.recht_*` gilt eine Skala: 0 kein Zugriff, 1 Mitglied, 2 Redakteur,
  3 Verwaltung (`auth.py`: `KEIN_ZUGRIFF … VERWALTUNG`, `STUFEN_JE_MODUL`; Oberfläche `S.STUFE` in `common.js`, Vorlagen
  `stufe`). Materialablage kennt 0/1/3, die Leitstelle 0/3 – die Leitstelle lehnt andere Werte mit 400 ab.
  Verwaltung in der Leitstelle zieht alles auf 3.
- **Migration (Schritt 33 der Materialablage):** hebt in jeder Spalte 2 → 3; 0 und 1 bleiben – bestehende Mitglieder
  bleiben Mitglied, niemand wird von selbst Redakteur. Läuft einmal je Schema-Stand (Versionsvermerk, eine
  Transaktion – bricht er ab, steht alles wie vorher); ein zweiter Start ändert nichts. Kein Journal (gleiche
  Bedeutung, neue Zahl); die Beschriftung der Materialablage zeigt 2 (Einträge vor Schritt 33) und 3 als
  „Verwaltung“. Kataloge der Riegenkarten: `created_by` gab es schon; Kataloge ohne Ersteller (Konto gelöscht) pflegt
  nur die Verwaltung.
- **Strömipedia:** Ersteller- und Freigaberechte wirken ab Redakteur. Eine Bearbeitungsfreigabe erlaubt einem Mitglied
  wie einem Redakteur die Seite samt Unterseiten (seit dem 02.11.2026 auf Wunsch des Nutzers; vorher für Mitglieder
  genau diese Seite) – bearbeiten, mit Bildern, nicht verschieben (Elternseite und Stelle ändert nur, wer die Seite in den Papierkorb legen
  darf; Entscheidung vom 01.11.2026). „Bearbeiten erlauben“ bietet nur Konten mit Strömipedia-Stufe an. In einem für
  alle Angemeldeten freigegebenen Abschnitt zeigt der Baum Redakteuren kein „+“, kein „Unterseite anlegen“ und kein
  „Kopie anlegen“ (`can_create` je Baumzeile und Seite, `can_duplicate` an der Seite). Wird beim Schreiben die Stufe oder
  die Freigabe entzogen, meldet der Editor die Antwort des Servers einmal und hört auf zu speichern; der Text bleibt
  zum Kopieren stehen – beim Speichern (403) wie beim Herzschlag (`POST /api/wiki/praesenz` liefert dafür
  `darf_schreiben`; seit dem 02.11.2026 meldet er nicht mehr „… bearbeitet jetzt“, sondern „keine Berechtigung mehr“). Lesebeschränkte Seiten gelten für Mitglied und Redakteur gleich. Für alle Angemeldeten freigeben,
  HTML-Bausteine, ZIP-Import und Ersteller ändern: nur die Wiki-Verwaltung.
- **Ankerplätze:** Bilder in fremde Alben nur die Verwaltung.
- **Riegenkarten:** Ohne Verwaltung sieht ein Konto nur Lehrgänge, in denen es mit seinem Konto als Ausbilder steht;
  alles andere (Lehrgang, Teilnehmende, Versuche, Medien unter `/media/pruefung/…`, Druckansicht, Mängel, Import
  in den Lehrgang) antwortet 404 wie „gibt es nicht“. Leitung ist die Rolle je Lehrgang – ein Redakteur kann ein
  Mitglied als Leitung eintragen; es pflegt dann diesen Lehrgang (auch Import hinein), kopiert ihn aber nicht
  (Kopieren und Import als neuer Lehrgang ab Redakteur). Ausbilder sind seit dem 01.11.2026 immer Konten (siehe
  „Ausbilder nur mit Konto“).
- **Inbetriebnahme:** siehe „Inbetriebnahme in der Produktion“, Schritt 7 (Redakteure vergeben, Ausbilder verknüpfen).

**Rückweg** auf einen Stand vor Schritt 33 (älterer Code): Er läse Redakteure (2) als Verwaltung – eine
Rechteausweitung. Vor dem Zurückgehen deshalb an der Datenbank (nach einer Sicherung, mit gestoppter App):

```sql
BEGIN;
UPDATE users SET recht_karte = CASE recht_karte WHEN 3 THEN 2 WHEN 2 THEN 1 ELSE recht_karte END,
                 recht_wiki = CASE recht_wiki WHEN 3 THEN 2 WHEN 2 THEN 1 ELSE recht_wiki END,
                 recht_pruefungen = CASE recht_pruefungen WHEN 3 THEN 2 WHEN 2 THEN 1 ELSE recht_pruefungen END,
                 recht_material = CASE recht_material WHEN 3 THEN 2 ELSE recht_material END,
                 recht_verwaltung = CASE recht_verwaltung WHEN 3 THEN 2 ELSE recht_verwaltung END;
UPDATE mat_meta SET wert = '32' WHERE schluessel = 'schema_version';
COMMIT;
```

Redakteure werden dabei Mitglied (sie behalten ihre Inhalte; der ältere Code lässt Mitglieder wieder anlegen). Die
Indizes `idx_pruef_ausbilder_user`, `idx_pruef_medien_file`, `idx_pruef_tn_bild` dürfen bleiben. Das gilt auch ab
Schritt 34 (siehe unten): Die SQL setzt den Stand auf 32, Schritt 34 braucht keinen eigenen Rückweg.

## Ausbilder nur mit Konto (01.11.2026)

Wunsch des Nutzers (01.11.2026): „Entferne die Freitext-Ausbilder in der Riegenkarte, entweder Personen haben einen
Account und mindestens das Recht Mitglied, oder machen keine Lehrgänge.“ Bestätigt mit „ohne Text in der Beschreibung“.

- **Regel:** Ausbilder (Leitung und Referierende) ist ein aktives Konto mit Stufe in den Riegenkarten (mindestens
  Mitglied; die Plattform-Verwaltung hat sie überall). Funktion (frei) und Kennzeichen „Leitung“ bleiben je Ausbilder;
  wer einen Lehrgang anlegt, wird wie bisher Leitung. Die Namen kommen aus dem Konto (auch nach einer Umbenennung).
- **Lehrgang anlegen/bearbeiten:** je Zeile die Suche nach Name oder E-Mail-Adresse (`GET /api/pruefungen/nutzer?q=`,
  ab 2 Zeichen, höchstens 20 Treffer, nur passende Konten, ohne E-Mail-Adresse in der Antwort; suchen darf, wer
  Lehrgänge anlegt oder einen leitet). Der Name zählt als Teil, die E-Mail-Adresse nur ganz (Groß/klein egal) – als
  Teil ließ sie sich über die Treffer Zeichen für Zeichen erraten (Nachbesserung vom 02.11.2026). Nimmt sich eine
  Leitung im Dialog das Kennzeichen „Leitung“, bleibt sie Leitung in ihrer eigenen Zeile (keine zweite).
  **Kopieren** übernimmt nur Ausbilder mit passendem Konto (aktiv, Stufe); die übrigen nennt die Meldung
  (`ausbilder_nicht_uebernommen`). Der Server lehnt eine Zeile ohne Konto oder mit einem Konto ohne Stufe
  (auch deaktiviert) mit 400 ab – mit Klartext und `zeile`, der Dialog zeigt die Meldung an der Zeile. Ein Konto, das
  schon eingetragen ist und seine Stufe verliert, bleibt eingetragen; Lehrgang und Druckansicht markieren es mit
  „ohne Zugriff“, der Dialog mit „ohne Zugriff – Stufe in der Leitstelle vergeben“ (bzw. „Konto deaktiviert“). Es
  sieht den Lehrgang nicht, bis es die Stufe wieder hat. Ein gelöschtes Konto verschwindet aus allen Lehrgängen (seine
  Bewertungen behalten den Namen).
- **Excel-Import:** Ausbilder aus der Datei (Rolle) werden einem Konto zugeordnet – zuerst über die E-Mail-Adresse der
  Zeile (gehört sie zu einem Konto, entscheidet nur dieses), sonst über den Namen, wenn er unter den passenden Konten
  genau einmal vorkommt („Nachname, Vorname“ wie „Vorname Nachname“, Groß/klein egal). Wer nicht eindeutig passt, wird
  nicht übernommen und steht in Vorschau und Ergebnis unter „Nicht übernommen – kein Konto mit Riegenkarten-Stufe“
  (`ausbilder_nicht_uebernommen`: Name, Funktion). Schon eingetragene Konten kommen nicht doppelt. Die Vorschau nennt
  je Zeile nur den Namen des zugeordneten Kontos und ob es schon eingetragen ist (keine Kennung, keine Adresse).
- **Bestand (Schritt 34 der Materialablage):** Jeder Freitext-Ausbilder wird verknüpft, wenn sein Name eindeutig zu
  einem aktiven Konto mit Stufe passt (Funktion und Leitung bleiben; steht das Konto schon im Lehrgang, wird es eine
  Zeile – Leitung, wenn eine es war). Sonst wird er **entfernt – ohne Text in der Lehrgangsbeschreibung**. Das
  Startprotokoll nennt jede Verknüpfung („Schritt 34 (Riegenkarten): Lehrgang … – Freitext „…“ (Funktion) mit Konto n
  verknüpft“ bzw. „… mit der vorhandenen Zeile von Konto n zusammengelegt“), je Lehrgang die Entfernten („… – Ausbilder
  ohne passendes Konto entfernt: …“) und eine Summenzeile mit verknüpft, zusammengelegt und entfernt getrennt
  (`pruef_ausbilder` nachher = vorher − zusammengelegt − entfernt). Läuft einmal (Versionsvermerk, eine Transaktion); ein zweiter Start ändert
  nichts. Rückweg auf Schritt 33: nichts zu tun – der ältere Stand nimmt Stand 34 als aktuell und liest die
  verknüpften Zeilen wie immer; entfernte Freitext-Ausbilder gibt es nur in der Sicherung vor dem Deploy.
- **Vor dem Merge (Produktion):** Freitext-Ausbilder vorher mit Konten versehen – sonst fallen sie beim ersten Start
  weg (die Sicherung vor dem Merge enthält sie). Was Schritt 34 tun wird, zeigt das Werkzeug
  `scripts/vor_merge_riegenkarten.py` – nur lesend, nur Python, im laufenden Container der Produktion (kein `sqlite3`
  auf dem Rechner nötig, die Datei muss nicht dorthin):
  `git fetch origin && git show origin/dev:scripts/vor_merge_riegenkarten.py | docker exec -i stroemis python - /data/stroemis.db`.
  Teil 1, **Vorschau auf Schritt 34:** je Freitext-Ausbilder „verknüpfen“ bzw. „zusammenlegen“ (mit Konto, Name und
  Gliederung – gegenlesen: eine Verknüpfung über den Namen gibt dem Konto Einsicht in Teilnehmende und Bewertungen des
  Lehrgangs; ein Namensvetter wäre falsch) oder „ENTFERNEN“ mit Grund (mehrdeutig, nur Konten ohne Stufe, kein Konto),
  dazu die Summe und die Zahl der Ausbilder-Zeilen danach. Teil 2, **Bewertet ohne Eintrag:** wer in einem Lehrgang
  bewertet hat, ohne mit seinem Konto als Ausbilder darin zu stehen (und keine Verwaltung der Riegenkarten ist) – diese
  Konten sehen den Lehrgang nach dem Merge nicht mehr, außer Schritt 34 verknüpft sie (steht dabei).
  Für jede Person, die weiter prüfen soll: Konto anlegen (Name genau wie im Lehrgang) und Stufe „Mitglied“ in den
  Riegenkarten geben – dann verknüpft der Schritt sie selbst –, oder vorher im alten Stand den Eintrag auf das Konto
  umstellen (Häkchen „extern“ weg, Konto wählen); wer bewertet hat, ohne eingetragen zu sein, kommt im alten Stand als
  Ausbilder in den Lehrgang. Danach das Werkzeug noch einmal laufen lassen. Nach dem Start steht im Startprotokoll
  (gesichert in Schritt 4 der Inbetriebnahme, `grep "Schritt 34"`), wer verknüpft und wer entfernt wurde.

## Daten und Sicherung

Alles liegt im Volume `/data`: `stroemis.db` (SQLite), `media/orig` (Originale), `media/web` und `media/thumb` (erzeugte Varianten), `media/slide` (Fassungen der Anmeldeseite, entstehen bei Bedarf neu – muss nicht gesichert werden), `media/wiki` (Wiki-Bilder), `media/wiki_webp` (WebP-Fassungen großer Artikel-PNGs und schmalere Fassungen der Artikelbilder, entstehen bei Bedarf neu – muss nicht gesichert werden), `media/avatar` (Profilbilder), `media/pruefungen` (Medien zu Prüfungen, Profilbilder der Teilnehmenden in `avatar/` und groß in `avatar-gross/`), `media/material` (Fotos, Herstellerdokumente und Prüfanhänge der Materialablage; Herstellerdokumente unter `media/material/dok/<SHA-256>.<Endung>`, eine Datei je Inhalt; `media/material/mittel` sind 400-px-Fassungen, die bei Bedarf neu entstehen), `pdf/` (festgeschriebene Protokolle der Materialablage, schreibgeschützt – unbedingt mitsichern: die Datenbank verweist auf sie, und ihre Prüfsummen lassen sich nicht neu erzeugen), `secret_key`, nur auf dev `sicherung-material-…` und `sicherung-bestand-…` (Sicherungen von `material dev-zuruecksetzen` bzw.
`material dev-bestand-leeren`, siehe dort) und `tmp/` (Zwischendateien laufender Uploads und Exporte – muss nicht gesichert werden), `katalog-import/` (Zwischendaten des Katalogimports im Hintergrund, nach 7 Tagen weg – muss nicht gesichert werden). Verwaiste Dateien unter `media/wiki` räumt der Hintergrundlauf nach einer Woche weg (siehe „Wie die Anwendung abgesichert ist“).

**Stündliche Sicherung nach `~/data.bak`** – ein einzelner Cron-Eintrag auf dem VPS. Er gehört in den Cron des
Nutzers, dem `data/` gehört (uid 1000), oder in den von root: Nur die dürfen `secret_key` lesen. Mit `crontab -e`
eintragen und den Pfad anpassen:

```
0 * * * * cd /pfad/zur/produktion && mkdir -p ~/data.bak && docker exec stroemis python -c "import sqlite3; d = sqlite3.connect('/data/tmp/abzug.db'); sqlite3.connect('/data/stroemis.db').backup(d); d.execute('PRAGMA journal_mode=DELETE')" && cp data/tmp/abzug.db ~/data.bak/stroemis.db && rsync -a --delete --exclude=/tmp/ --exclude=/katalog-import/ --exclude='/stroemis.db*' data/ ~/data.bak/
```

Die Datenbank läuft im WAL-Modus; eine bloße Dateikopie kann mitten in einem Schreibvorgang einen unbrauchbaren
Stand erwischen. Deshalb zieht der Eintrag sie zuerst über SQLites Online-Backup im laufenden Container ab und legt
diesen Abzug als `stroemis.db` in die Sicherung, umgestellt auf das gewöhnliche Journal: So entstehen in
`~/data.bak` auch beim Hineinschauen keine WAL-Dateien, die beim Zurückspielen mitkämen. Danach spiegelt `rsync`
alle übrigen Dateien: Es überträgt nur Geändertes, und was in `data/` gelöscht wurde, verschwindet auch aus der
Sicherung. `~/data.bak` hält also immer nur den Stand der letzten vollen Stunde. Auf dem Host braucht es `rsync`.

Zurückspielen (im Ordner der Produktion):

```bash
docker compose down
rsync -a --delete --exclude=/pdf/ ~/data.bak/ data/    # --delete räumt auch alte WAL-Dateien neben der Datenbank weg
if [ -d ~/data.bak/pdf ]; then rsync -a ~/data.bak/pdf/ data/pdf/; fi   # Protokolle nur ergänzen, nie löschen (siehe unten)
sudo chown -R 1000:1000 data
docker compose up -d
```

Ohne `pdf/` in der Sicherung (vor dem ersten festgeschriebenen Protokoll, jede Sicherung von vor dem Merge) fällt die
zweite `rsync`-Zeile weg – sonst endete sie mit Fehler 23 und hielte ein Skript mit `set -e` an.

Festgeschriebene Protokolle der Materialablage (`data/pdf/`) werden beim Zurückspielen nicht gelöscht: Ein
Protokoll, das nach der letzten Sicherung entstand, ist vielleicht schon ausgehändigt. Die Datenbank kennt es nach
dem Zurückspielen nicht mehr; der Start legt es deshalb nach `data/pdf/verwaist/`, und seine Protokoll-ID wird nicht
noch einmal vergeben (ist der zugehörige Entwurf wieder offen, bekommt sein neues Protokoll eine Folgenummer wie
`P-2026-000007-2`). Die Prüfung ist im System neu festzuschreiben. Ebenso vergibt der Lebenslauf keine Kennung zweimal: Die zuletzt vergebene
steht als leere Datei unter `data/pdf/lebenslauf/`, und der Abruf nimmt die höchste Nummer aus Datenbank und Datei.
Maßgeblich für die Echtheit eines Lebenslaufs bleibt seine Prüfsumme; die Seite „Echtheit prüfen“ kennt die nach der Sicherung
ausgegebenen nicht mehr.

**Aufräumen (Schritt 37 der Materialablage, 04.11.2026) – Rückweg nur über die Sicherung:** Der Schritt entfernt
Spalten entfernter Funktionen (siehe „Aufräumen“ oben). Ein älterer Stand ≤ 36 liefe auf der migrierten Datenbank nicht
überall (er schriebe etwa beim Beispielbestand `mat_katalog`, vor dem Entfernen der Prüfanleitung `mat_form.wiki_page_id`)
– zurück also nur mit Code **und** Daten von vorher, wie unter „Zurückspielen“. Verlorene Werte (Markierungen
„kritisch“ an Prüfpunkten, Verknüpfungen Formular → Wiki-Seite) nennt das Startprotokoll je Spalte mit Zahl
(`docker compose logs | grep "Schritt 37"`); die Sicherung vor dem Deploy enthält sie. Mit SQLite < 3.35 bliebe alles
stehen (Meldung im Startprotokoll) – das Abbild `python:3.12-slim` bringt 3.46.

**Von Hand in der Datenbank** (Reparatur mit `sqlite3`, nur bei gestopptem Container und mit eigener Kopie vorher):
immer zuerst `PRAGMA foreign_keys = ON; PRAGMA recursive_triggers = ON;` – so wie die Anwendung jede Verbindung öffnet.
Ohne die beiden greifen Fremdschlüssel und die Lösch-Trigger bei `INSERT OR REPLACE` nicht. Festgeschriebene Nachweise
(Prüfungen samt Befunden und Anhängen, Durchgänge, Set-Protokolle, Journal, Mangelmeldungen, Anträge,
Mailfehler-Zeilen, seit Schema 31 das Verzeichnis ausgegebener Lebensläufe) schützen Trigger gegen Ändern, Löschen,
Ersetzen und – seit Schema 30 – jede Änderung der Kennung
(auch `SET rowid = …`); Kontoverweise darin dürfen nur auf NULL (so setzt sie das Löschen eines Kontos). Seit Schema 32
halten sie auch ohne `recursive_triggers`, wo REPLACE eine Zeile verdrängen würde: `UPDATE OR REPLACE` auf die Kennung
einer Prüfung oder eines Durchgangs (auch aus einem Entwurf oder offenen Durchgang heraus – die Kennungen ändern sich
nie) und REPLACE über Inventarnummer, QR-Kennung oder Produkt + Seriennummer eines geprüften Artikels. Die beiden PRAGMAs
bleiben trotzdem Pflicht.

**Übergang beim ersten Merge nach main (26.10.2026).** Der alte Deploy-Workflow sicherte vor jedem Neustart
(`scripts/sicherung.sh`, auf Wunsch aufs NAS); der neue sichert **nicht mehr** – es gilt allein der Cron-Eintrag oben.
Deshalb vor dem Merge auf dem VPS:

1. Eigene Kopie der Daten, nicht `~/data.bak` (die wird stündlich überschrieben und enthält eine Stunde nach dem Merge
   schon den migrierten Stand): `cd /pfad/zur/produktion && docker compose stop && cp -a data ~/data.vor-merge-$(date +%F) && docker compose start`
   (als Nutzer 1000 oder mit `sudo`; Pause unter einer Minute).
2. Das laufende Abbild als Rückweg aufheben – der Deploy räumt das alte Abbild mit `docker image prune -f` weg, und der
   alte Stand lässt sich heute nicht mehr ohne Weiteres neu bauen: `docker tag stroemis:latest stroemis:vor-merge-5c7e848`.
3. Den alten Cron-Eintrag entfernen: `crontab -l` (und `sudo crontab -l`) – die Zeile mit `# stroemis-sicherung` ruft
   nach dem Merge ein gelöschtes Skript auf (Rückgabewert 127, eine NAS-Sicherung endete still). Stattdessen die Zeile
   oben eintragen; nach dem Merge `sicherung.log` im Ordner der Produktion löschen. Die `BACKUP_*`-Zeilen der `.env`
   liest nichts mehr.

**Rückweg** nach dem Merge – nur mit den Daten von vorher, nie bloß den Code zurück: Der alte Stand liefe zwar auf der
migrierten Datenbank, löschte beim Kontolöschen aber Freigaben der Materialablage ohne Journal. Im Ordner der
Produktion:

```bash
docker compose down
mv data data.nach-merge-$(date +%F-%H%M)            # aufheben: Protokolle (pdf/) und alles seit dem Merge
cp -a ~/data.vor-merge-<Datum> data && sudo chown -R 1000:1000 data
docker tag stroemis:vor-merge-5c7e848 stroemis:latest
docker compose up -d                                 # ohne --build: das alte Abbild, die Compose-Datei bleibt
```

Danach nichts nach main pushen und keinen Deploy für main starten, bis der Fehler behoben ist; nicht per Force-Push
zurückgehen (der Klon auf dem VPS bliebe auf dem neuen Stand). Die Weiterleitungen der alten Adressen (`/wiki` →
`/stroemipedia`, `/karte`, `/admin`, `/material`, `/pruefungen`) hält der Browser einen Tag im Zwischenspeicher – nach
einem Rückweg führen alte Lesezeichen bis zu 24 Stunden ins Leere (hart neu laden hilft). Ein paar Wochen nach einem
gelungenen Merge `docker image rm stroemis:vor-merge-5c7e848` und `~/data.vor-merge-…` löschen.

## Inbetriebnahme in der Produktion (erster Merge dev → main)

Die Produktion (main) hat bis zum Merge keine Materialablage; der erste Start danach legt ihr Schema in einem Lauf an
(Schemaversion 34, unter einer Sekunde) und ändert an Konten, Strömipedia, Ankerplätzen und Riegenkarten nur die
Rechte-Matrix (Schritt 33: Verwaltung 2 → 3, siehe „Stufe Redakteur“) und die Riegenkarten-Ausbilder ohne Konto
(Schritt 34: verknüpfen oder entfernen, siehe „Ausbilder nur mit Konto“ – **vorher** die Freitext-Ausbilder mit
Konten versehen). Es geht keine Mail von selbst hinaus (Erinnerungsmails sind aus). Reihenfolge:

1. **Vorab:** Stand der Produktion ansehen (`git status --short; git log -1 --oneline` im Ordner der Produktion,
   `docker port stroemis`). Läuft der Reverse-Proxy auf demselben Rechner, `STROEMIS_PORT=127.0.0.1:8080` in die `.env`
   der Produktion – sonst veröffentlicht Compose den Port auf allen Schnittstellen. `stat -c %u data` im Ordner der
   Produktion muss `1000` sagen – sonst bricht der neue Deploy vor dem Neustart ab (einmalig
   `sudo chown -R 1000:1000 data`). Offene Kontoanfragen vorher erledigen (sie behalten die alten Vorgaben der Rechte).
   Mindestens 6 GB frei (Katalog unter `media/material` etwa 2 GB, dieselbe Menge in `~/data.bak`). Die Nutzer
   vorab informieren: Die Module heißen jetzt Strömipedia, Ankerplätze, Riegenkarten, Materialablage und Leitstelle,
   die Adressen `/stroemipedia`, `/ankerplaetze`, `/riegenkarten`, `/materialablage`, `/leitstelle` (alte Lesezeichen
   leiten weiter; die Seite nach dem Merge einmal neu laden).
2. **Sicherung:** wie unter „Übergang beim ersten Merge“ (eigene Kopie, Abbild taggen, Cron-Eintrag ersetzen). Die
   Kopie prüfen – **zuerst zählen**, direkt nach dem Kopieren: `find ~/data.vor-merge-<Datum> -type f | wc -l` gleich
   `find data -type f | wc -l`; dann die Unversehrtheit:
   `python3 -c "import sqlite3;print(sqlite3.connect('file:$HOME/data.vor-merge-<Datum>/stroemis.db?mode=ro&immutable=1',uri=True).execute('pragma integrity_check').fetchone())"`
   → `('ok',)`. `immutable=1` legt an der ruhenden Kopie keine `-shm`/`-wal`-Dateien an (mit nur `mode=ro` stünden
   danach zwei Dateien mehr in der Kopie als im Original).
3. **Merge und Deploy:** im Repository (nicht im Ordner der Produktion) den **geprüften Stand** nach main bringen –
   nicht den lokalen Zweig `dev`, der kann hinter `origin/dev` stehen und brächte dann einen älteren Stand in die
   Produktion: `git fetch origin && git checkout main && git merge --ff-only <geprüfter Commit>` (oder
   `git merge --ff-only origin/dev`, wenn `origin/dev` der geprüfte Stand ist). **Vor dem Push** prüfen:
   `git log -1 --oneline` nennt den geprüften Commit, und `grep -n "^SCHEMA_VERSION =" app/material/models.py` sagt
   `SCHEMA_VERSION = 34`. Erst dann `git push origin main`; der Workflow baut und startet neu. Den Lauf beobachten (GitHub → Actions, oder
   `curl -s "https://api.github.com/repos/HinzenSoft/stroemis/actions/runs?branch=main&per_page=1"` → `status`,
   `conclusion`): git pull, Prüfung `data` = uid 1000, Build, Neustart.
4. **Kontrolle:** `docker ps` (healthy), `docker port stroemis` wie unter 1 festgelegt (mit `STROEMIS_PORT` nur
   `127.0.0.1:8080`), `docker compose logs --tail 200` ohne Traceback; Schemaversion und
   Unversehrtheit: `docker exec stroemis python -c "import sqlite3;c=sqlite3.connect('/data/stroemis.db');print(c.execute(\"select wert from mat_meta where schluessel='schema_version'\").fetchone(), c.execute('pragma integrity_check').fetchone())"`
   → `('34',) ('ok',)`. **Startprotokoll sichern**, bevor ein späterer Deploy den Container ersetzt (nur dort stehen
   die Namen aus Schritt 34): `docker compose logs > ~/start-nach-merge-$(date +%F).log`, darin
   `grep "Schritt 34" ~/start-nach-merge-*.log`. Zählung vorher/nachher gegen die Vor-Merge-Kopie über **alle** Tabellen
   der Kopie (neue Tabellen der Materialablage zählen nicht mit):
   `for d in ~/data.vor-merge-<Datum> data; do python3 -c "import sqlite3,sys;c=sqlite3.connect('file:'+sys.argv[1]+'/stroemis.db?mode=ro',uri=True);k=sqlite3.connect('file:'+sys.argv[2]+'/stroemis.db?mode=ro&immutable=1',uri=True);print([(t,c.execute(f'select count(*) from \"{t}\"').fetchone()[0]) for (t,) in k.execute(\"select name from sqlite_master where type='table' and name not like 'sqlite_%' order by name\")])" $d ~/data.vor-merge-<Datum>; done`
   – beide Zeilen gleich bis auf **`pruef_ausbilder`**: Dort ist nachher = vorher − zusammengelegt − entfernt (Zahlen aus
   der Summenzeile von Schritt 34 im Startprotokoll; ohne Freitext-Ausbilder gleich). Dazu
   `find data/media -type f | wc -l` gegen die Kopie (als Nutzer 1000 oder mit `sudo`). Im Browser als
   Plattform-Verwaltung: fünf Module in der Kopfleiste, Leitstelle → Nutzer (Materialablage nur bei der
   Plattform-Verwaltung „Verwaltung“), alte Lesezeichen leiten weiter. Nach der nächsten vollen Stunde:
   `ls -la ~/data.bak` (Zeitstempel dieser Stunde) und `crontab -l` (nur noch die neue Zeile, keine
   `# stroemis-sicherung`).
5. **Materialablage einrichten:** Gibt es noch keine Gliederung, vergibt die Migration keine Freigaben, und nur die
   Plattform-Verwaltung hat das Modul. In Leitstelle → Nutzer der Material-Verwaltung die Stufe „Verwaltung“ und den
   Mitgliedern der Gliederung „Mitglied“ geben (neue Konten haben „Mitglied“ schon), Prüfern dazu das Häkchen
   „Prüfer“; alle brauchen einen Namen. Als Material-Verwaltung unter Materialablage → Bestand „Gliederung anlegen“ –
   danach öffnet sich „Ordner bearbeiten“ im Reiter „Freigaben“ mit der Rolle „Materialwart“: im selben Schritt den
   ersten Materialwart wählen. Ab da verwaltet die Gliederung ihren Ordner selbst (weitere Freigaben, Prüffreigaben);
   die Urkundennummer tragen Prüfer selbst im Profil ein.
6. **Katalog:** die Import-ZIPs der Katalog-Lieferungen direkt in der Produktion einspielen – je Teil erst Probelauf,
   dann „Übernehmen“ (Katalog → „Katalog importieren“ oder `scp` nach `data/import/` und
   `docker exec -e VIDEOPFLEGE=0 stroemis flask --app "app:create_app()" material import-catalog /data/import/<teil>.zip --trocken`,
   dann ohne `--trocken`); eine Update-Datei erst nach der Serie, auf die sie aufsetzt. Danach `data/import/` leeren.
   **Prüfformulare kommen per Export von dev** (seit dem Formular-Pool, Schema 38; die Entscheidung vom 26.10.2026
   „Formulare kommen nicht per Export“ ist **aufgehoben**): Auf dev Katalog → „Katalog exportieren“, in der
   Produktion Katalog → „Katalog importieren“ (erst Probelauf, dann „Übernehmen“) bzw. `import-catalog` wie oben. Der
   Export bringt je Formular mit aktiver Version genau diese samt Standards und Zuweisungen; der Import macht sie
   aktiv, übernimmt kein DEMO-Kennzeichen und nimmt „DEMO“ vorn aus den Titeln (auch aktive Platzhalter der Skripte
   kommen so mit – vorher auf dev durch echte Formulare ersetzen oder deaktivieren, was nicht in die Produktion
   soll). Für die Zuweisungen ist die Datei maßgeblich. Danach legt die Material-Verwaltung unter Materialablage →
   „Prüfformulare“ an und weist zu, was noch fehlt. Ohne Zuweisung und Standard lässt sich ein Artikel nicht
   prüfen (die App sagt es beim Start der Prüfung).
7. **Redakteure vergeben, Riegenkarten-Ausbilder verknüpfen** (Stufe Redakteur, 01.11.2026): Bestehende Mitglieder
   bleiben Mitglied und legen in Strömipedia und Ankerplätzen nichts mehr an und bearbeiten nichts mehr – auch nicht,
   was sie früher selbst angelegt haben. In Leitstelle → Nutzer zeigt die Spalte „Inhalte“, wer Artikel, Alben oder
   Bilder hat: diesen Konten bei Bedarf „Redakteur“ in der Strömipedia bzw. den Ankerplätzen geben. In den
   Riegenkarten sieht ein Mitglied nur noch die Lehrgänge, in denen es **mit seinem Konto** als Ausbilder steht; wer
   Lehrgänge anlegen soll, bekommt „Redakteur“ – wer bisher welche angelegt hat oder Kataloge pflegt, nennt dieselbe
   Spalte („n Lehrgänge“, „n Kataloge“). Ausbilder ohne Konto gibt es nicht mehr: Schritt 34 hat sie verknüpft
   oder entfernt (vorher vorbereitet, siehe „Ausbilder nur mit Konto“ – „Vor dem Merge“); im Startprotokoll
   nachsehen, wer entfernt wurde, und diese Personen bei Bedarf mit Konto und Stufe „Mitglied“ wieder eintragen.
   Verknüpfte Konten ohne Stufe stehen im Lehrgang als „ohne Zugriff“ – ihnen die Stufe geben oder sie austragen.
   Lehrgänge der Verwaltung ohne Ausbilder-Eintrag sieht nur die Verwaltung.
8. **Erinnerungsmails zuletzt:** erst wenn Gliederungen, Freigaben und Bestand stehen – Materialablage → Übersicht →
   „Probelauf ansehen“, dann Leitstelle → Einstellungen → Materialablage → „Erinnerungsmails verschicken“ an. In der
   `.env` der Produktion weder `MATERIAL_ERINNERUNGEN_SPERRE` noch `STROEMIS_NAME=…-dev`.

## Kategorie im Katalog umbenennen (Beispiel „Textilmaterial“ → „Schlingen“, 09.11.2026)

Die Kategorie der Schlingen (Band-, Rund-, Express-, Reepschnur-, Tritt- und Stahlseilschlingen) heißt seit dem
09.11.2026 „Schlingen“ statt „Textilmaterial“ (davor bis 24.10.2026 „Bandmaterial“). Umbenannt wird sie in der App –
in der Produktion und auf dev; die Katalog-ZIPs sind mit dem neuen Namen neu gebaut.

**Wer:** nur die Material-Verwaltung (Stufe „Verwaltung“ in der Materialablage, die Plattform-Verwaltung
eingeschlossen). Materialwarte sehen den Eintrag nicht, die Schnittstelle antwortet ihnen mit 403.

**Weg:** Materialablage → Reiter „Katalog“ → links im Kategorienbaum unter „Persönliche Schutzausrüstung gegen Absturz“
die Kategorie „Textilmaterial“ wählen (unter 1024 px über „☰“ links in der Suchzeile) → im Kopf der Kategorie
„Bearbeiten“ → „Kategorie bearbeiten“ → im Feld „Name“ `Schlingen` eintragen, die übrigen Felder (Oberkategorie, Norm,
Materialart, Prüfintervall, Lebensdauer, „Artikel haben eine Länge“) so lassen → „Speichern“. Zurück geht es auf
demselben Weg.

**Was dabei passiert:** Es ändert sich nur der Name (Journal der Kategorie: Name „Textilmaterial“ → „Schlingen“).
Kennung und Katalogkennung (uid), Produkte, Artikel, Prüfintervalle und Fälligkeiten bleiben.
- **Prüfformular-Pool, Standard, Zuweisungen:** hängen an der Kennung der Kategorie, nicht am Namen – die Formulare
  bleiben im Pool derselben Kategorie, ihr Standard und die Zuweisungen an Produkte bleiben, nichts wird gelöst. Titel
  von Prüfformularen ändern sich nicht mit: Nennt ein Titel den alten Namen (auf dev etwa das DEMO-Formular des
  Beispielbestands „… – Textilmaterial“), bleibt er so – bei Bedarf unter „Prüfformulare“ im Editor ändern (eine schon
  benutzte Version nur über eine neue Version).
- **Anzeige:** Katalog, Prüfformulare, Bestand, Artikelseiten, Suche und die Exporte der Artikelliste lesen den Namen
  jedes Mal neu und zeigen sofort „Schlingen“. Neue Prüfprotokolle nennen „Schlingen“; festgeschriebene Protokolle
  bleiben, wie sie sind („Textilmaterial“).
- **Katalog-Export:** schreibt ab dann „Schlingen“ (mit derselben Katalogkennung), auch als Heimat der Formulare.
- **Übung der Einführung:** nicht betroffen – sie nimmt ihre Beispielprodukte aus Gurten, Seilen und Helmen bzw.
  Karabinern (`einfuehrung.KATALOG_ROLLEN`), nie aus den Schlingen; die Übungsdatei nennt weder „Textilmaterial“ noch „Schlingen“.
- **Beispielbestand (nur dev):** erkennt die Kategorie unter „Schlingen“ wie unter den früheren Namen (Typ Schlinge,
  Petzl-Vorlage „Schlingen“).

**Reihenfolge:** erst in beiden Anlagen umbenennen, danach nur noch die neuen ZIPs einspielen (was schon da ist, ergibt
im Probelauf „unverändert“); einen Katalog-Export von dev erst nach dem Umbenennen auf dev ziehen.

**Warnung – keine alte ZIP mehr einspielen.** Die Katalogserie und die Einzelimporte tragen keine Katalogkennung; der
Import erkennt Kategorien am Namen an derselben Stelle des Baums. Eine alte Datei mit „Textilmaterial“ legt nach dem
Umbenennen deshalb eine neue Kategorie „Textilmaterial“ an (auch ein Teil ohne Schlingen – fast jede ZIP bringt den
ganzen Kategorienbaum mit) und schiebt jedes ihrer Produkte, das schon unter „Schlingen“ steht, dorthin zurück (gefunden
über Hersteller + Modell + Artikelnummer, die Kategorie kommt aus der Datei). Folgen: Der Standard von „Schlingen“ gilt
für diese Produkte nicht mehr, ihre Zuweisungen an Formulare aus dem Pool von „Schlingen“ werden gelöst (Journal
„Produkt in eine andere Kategorie verschoben“) – ihre Artikel haben dann kein Prüfformular und lassen sich nicht prüfen.
Rückgängig nur von Hand: jedes Produkt über „Bearbeiten“ wieder in „Schlingen“, die Zuweisungen neu setzen, die leere
„Textilmaterial“ löschen. Erkennbar ist das vorher im **Probelauf**: Seit dem 09.11.2026 steht gleich unter dem Stand
der Kasten „Achtung – Produkte wechseln die Kategorie“ (Kommandozeile: die ersten „ACHTUNG“-Zeilen) mit „n Produkte
wechseln die Kategorie – davon m mit Artikeln im Bestand (a Artikel); a Artikel verlieren ihr Prüfformular, z
Produkt-Zuweisungen werden gelöst.“ und „Neu angelegt: „Textilmaterial“ (unter „Persönliche Schutzausrüstung gegen
Absturz“) nimmt n Produkte aus „Schlingen“ auf. Vielleicht ist die Datei älter …“; darunter im selben Kasten die Zeile
„Kategorie „Schlingen“ → „Textilmaterial“ (unter „Persönliche Schutzausrüstung gegen Absturz“) – m Produkte mit a Artikeln
im Bestand; …“ und unter „Einzelheiten“, was aus ihren Prüfformularen wird (siehe „Katalog exportieren und
importieren“). Dazu wie bisher „Kategorien neu 1“, „Kategorie „… / Textilmaterial“: neu“ und
„Produkt „…“: geändert (Kategorie)“ – dann nicht „Übernehmen“. Ein **Katalog-Export von vor dem Umbenennen**
(mit Kennung, etwa dev → Produktion) findet die Kategorie dagegen über ihre Kennung und benennt sie zurück in
„Textilmaterial“ (Probelauf: „Kategorien geändert 1“, „geändert (Name)“) – Produkte und Zuweisungen bleiben, nur der
Name ist wieder der alte. Geprüft in `tests/test_mat_katalogimport.py::test_kategorie_umbenennen`.

## Als App installieren (PWA)

Seit dem 01.11.2026 ist strömis.de eine installierbare Web-App (Wunsch des Nutzers vom 28.10.2026; Entscheidungen vom
01.11.2026: Symbol „Maskottchen auf Rot“, ohne Netz nur eine Hinweisseite). Alles dafür steht in `app/pwa.py`:

| Adresse | Inhalt |
| --- | --- |
| `/manifest.webmanifest` | `application/manifest+json`, ohne Anmeldung: Name „strömis.de“, `start_url` und `scope` „/“, `display: standalone`, Farben aus den Tokens (`--rot` als Leiste, `--weiss` als Hintergrund beim Start), Symbole 192/512 als „any“ und „maskable“, Kurzbefehle zu allen fünf Modulen (lange auf das Symbol drücken; wer ein Modul nicht hat, landet auf der Fehlerseite mit seinem Bereich). `no-cache`: Änderungen gelten nach dem Deploy sofort |
| `/sw.js` | der Service Worker (Quelle `app/static/js/sw.js`) mit Versionsstempel; `no-cache`, liegt am Ursprung und gilt damit für „/“ |
| `/offline` | die Hinweisseite „Keine Verbindung – strömis.de braucht das Netz. Versuch es gleich noch einmal.“ – ohne Mittel von außen (Stil, Zeichen als `data:`-Bild, „Erneut versuchen“ als Link auf dieselbe Adresse) |

Jede Seite mit Kopfleiste (auch Anmeldung und Fehlerseiten) verweist auf das Manifest und das Symbol für iPhone/iPad
(`apple-touch-icon`, iOS liest die Manifest-Symbole nicht) und meldet den Worker an (`common.js`, nur über HTTPS oder
localhost). **Was der Worker tut:** nur zweierlei – die Seite installierbar machen und die Hinweisseite zeigen, wenn eine
Seite nicht geladen werden kann (Netz weg). **Zwischengespeichert wird nur `/offline`** – keine Seite, keine Antwort der
Schnittstelle, kein Bild, nichts Angemeldetes. Jede Seite kommt wie ohne Worker vom Server, Fehlerseiten (403, 404, 500,
auch 502 des Proxys während eines Deploys) gehen unverändert durch. Gar nicht angefasst werden: alles außer dem Aufruf
einer Seite per GET (Skripte, Bilder, `fetch`, Formulare, Uploads), `/api/…`, `/media/…`, `/static/…`, die QR-Adressen
`/m/…` und Downloads (Adressen mit Dateiendung wie `…/lebenslauf.pdf`, `…/protokolle.zip`, `…/export/12.csv`, dazu
`…/pdf` und `…/sammelprotokoll`).

**Hinweis „App installieren“:** unauffällig im Profil, Abschnitt „App“ – mit Knopf, wo der Browser die Installation
anbietet (Chrome, Edge, Samsung Internet), mit der Anleitung „Teilen → Zum Home-Bildschirm“ auf iPhone und iPad; nicht,
wenn die Seite schon als App läuft. Chrome am Telefon zeigt keine eigene Leiste mehr; die Installation bleibt auch im
Browsermenü. Auf iPhone/iPad hat die App eine eigene Anmeldung (iOS trennt ihre Cookies von Safari) – einmal anmelden,
dann gilt sie wie im Browser 30 Tage.

**dev und Produktion** sind getrennte Apps (eigener Ursprung). Auf dev (`STROEMIS_NAME` endet auf `-dev`) heißt die App
„strömis.de dev“, und ihre Symbole tragen eine gelbe Marke „dev“. Die frühere öffentliche Strömipedia (`wiki.strömis.de`)
leitet seit dem 01.11.2026 zur Anmeldung (es gibt ohne Anmeldung keine Strömipedia-Seiten mehr); eine eigene
Installation dort ist nicht vorgesehen.

**Symbole** liegen fertig unter `app/static/img/pwa/` (je 192/512 „any“ und „maskable“, 96 für die Kurzbefehle, 180 für
iOS, dazu das Favicon 16/32/48 als PNG und als `favicon.ico` – seit dem UI/UX-Audit vom 11.12.2026, DS-14, aus derselben
Vorlage –, jeweils auch mit `-dev`). Erzeugt aus `app/static/img/maskottchen.png` mit `python3 scripts/pwa_symbole.py` (Pillow;
Maskottchen auf `--rot`, „maskable“ kleiner mit Schutzrand – alles Wichtige im inneren Kreis von 40 % –, die dev-Marke in
der Hausschrift). Nur nötig, wenn sich das Maskottchen ändert; die Dateien werden eingecheckt. Nur die Favicons:
`python3 scripts/pwa_symbole.py favicon`.

**Betrieb – Worker-Aktualisierung beim Deploy:** Der Versionsstempel ist eine Prüfsumme über `sw.js`, die Hinweisseite, das Favicon
und das Maskottchen (beim Start berechnet). Ändert sich eins davon, ist `/sw.js` nach dem Deploy ein anderes Byte-Muster:
Der Browser holt den neuen Worker beim nächsten Seitenaufruf, er legt die neue Hinweisseite ab, übernimmt sofort
(`skipWaiting`, `clients.claim` – unbedenklich, weil er nichts außer der Hinweisseite aus einem Speicher liefert) und
räumt den alten Speicher weg. Ändert sich nichts davon, bleibt der installierte Worker; Seiten, Skripte und Stile kommen
ohnehin frisch vom Server. Nichts davon braucht einen Schritt beim Deploy. **Notausgang**, falls der Worker je stören
sollte: `app/static/js/sw.js` durch einen Worker ersetzen, der sich bei `activate` selbst abmeldet
(`self.registration.unregister()`) und keinen `fetch`-Haken hat, und ausrollen – die Browser holen ihn beim nächsten
Aufruf, danach läuft alles wie ohne Worker.

## Einführungen (Übungen je Modul)

Seit dem 03.11.2026 bietet jedes Modul außer der Leitstelle eine kurze Übung an (Wunsch des Nutzers vom 28.10.2026,
Entscheidungen vom 03.11.2026; Bauvorlage `planung/tutorial/entwurf.md`). Freiwillig: Beim Betreten eines Moduls
erscheint ein Angebot – unten rechts als schwebende Karte, am Telefon (unter 600 px Breite oder bis 560 px Höhe, also auch
quer) als Leiste unten, nicht modal und erst, wenn der Hinweis „Entwicklungsserver“ geschlossen ist. Beim allerersten
Besuch der Materialablage (Übersicht, mit Anleitung) kommt stattdessen EIN Dialog: das Willkommen mit „Übung starten ·
Anleitung lesen · Später“ (Plan Phase 5d, F58 – vorher nacheinander Willkommen, Karte und Toast); „Später“, „Anleitung
lesen“, Esc und Zurück lehnen die Übung ab wie „Nicht jetzt“, ohne Toast – der Dialog sagt selbst, dass sie im Profil
steht. „Kurze Übung …“ heißt es nur, wenn die genannte Dauer höchstens 5 Minuten ist. „Nicht jetzt“ gilt für
alle angebotenen Teile, danach nur noch das Profil (Abschnitt „Einführungen“ unter „Passwort ändern“: je Modul eine
Zeile mit den geltenden Teilen als kleine Knöpfe – ✓ erledigt, „· fortsetzen“ mit der Stelle darunter; der Knopf startet,
setzt fort oder zeigt erneut, Dauer und Stand stehen in title und aria-label). Keine
Sperre, keine Weiterleitung; kein Angebot auf der Startseite, im Profil, in der Leitstelle, auf Druck- und Fehlerseiten,
im Lesemodus der Strömipedia und in „Meine PSA“.

**Teile** (`app/einfuehrung.py`, `TEILE`): je Modul ein Grundteil für alle mit Modulzugang und ein Zusatzteil je Rolle –
Materialablage: Grundteil, „Prüfer“ (Häkchen und Urkundennummer), „Materialwart“ (Verwalterfreigabe irgendwo),
„Material-Verwaltung“; Strömipedia: Grundteil, „Redakteur“, „Verwaltung“; Ankerplätze: Grundteil, „Redakteur“;
Riegenkarten: Grundteil, „Leitung“ (Leitung in einem Lehrgang oder Redakteur), „Redakteur“. Die Rollen rechnet der
Server bei jedem Seitenaufruf: Kommt eine Rolle hinzu, wird nur ihr Teil angeboten; fällt sie weg, verschwindet der Teil
aus Angebot und Profil (sein Stand bleibt).

**Übungsmodus:** die gewohnte Seite mit `?uebung=<teil>` (etwa `/materialablage?uebung=grund`) – nur, wenn der Teil für
das Konto gilt, sonst wird der Parameter übergangen. Der Server zeichnet dann nur die Hülle ohne echte Daten mit den
Rechten des Teils (`rechte[modul]` und in der Materialablage `data-darf`; kein Banner, kein Willkommen, kein „Zuletzt
besucht“, keine Suche mit Weiterleitung, kein `_sichtbar` der Riegenkarten); Titel mit dem Vorsatz „Übung · “. Im
Browser legt `app/static/js/einfuehrung.js` vor den Skripten der Seite eine Schicht um `fetch`, `XMLHttpRequest`,
`sendBeacon`, `window.open`, Datei-Links, GET-Formulare und den Verlauf: Anfragen an `/api/` und `/media/` beantwortet die
Übungsdatei des Moduls (`app/static/js/uebung/<modul>.js`) aus ihrem Übungsbestand, Schreibvorgänge spielt sie darin
nach (je Ablauf frisch, im `sessionStorage` des Reiters unter `stroemis-uebung`). `localStorage` und `sessionStorage`
zeigen in der Übung auf eine eigene Übungsablage (`stroemis-uebung-ablage` im `sessionStorage` des Reiters): Kein Skript
der Seite liest oder schreibt die echte Ablage – eine laufende echte Stoppuhr, zugeklappte Ordner oder ein ausgeblendeter
Hinweis bleiben, wie sie sind. Hochgeladene Dateien bleiben im
Browser („Übungsbild nehmen“ setzt ein Bild aus `/static/uebung/` in die Dateiwahl); Dateien öffnen eine Übungsdatei
(`/static/uebung/uebungsdatei.pdf`) oder melden „In der Übung gibt es diese Datei nicht.“. Seitenwechsel behalten die
Kennung (Links und Formulare des Moduls, Verlauf, im Code `S.ziel(adresse)` aus `common.js`); die Kopfleiste und ein neuer
Reiter führen auf die echten Seiten – auch ein Klick mit Strg, Cmd, Umschalt oder Alt wie der Mittelklick: Der Link bekommt
keine Kennung, der neue Reiter (das neue Fenster, der Download) zeigt die echte Seite, die Übung in diesem Reiter läuft
weiter, und ihr Merker bleibt. Öffnet ein Reiter ohne Übungszustand die Übung (Lesezeichen, Link mit Kennung), beginnt er
beim gemerkten Ablauf und setzt den Merker nie auf einen kleineren zurück. Seiten des Moduls ohne Übungszweig (nicht in `STROEMIS.einfuehrung.seiten`, vom
Server aus `UEBUNGSSEITEN`) öffnen sich in der Übung nicht: Links, Formulare und Seitenwechsel per Code (Navigation API)
bleiben auf der Seite mit dem Toast „In der Übung nicht verfügbar.“; ohne Navigation API antwortet der Server mit der
Fehlerseite und „Zurück zur Übung“ (Übungszustand bleibt). Ebenso die alten Adressen der Module (`/material…`, `/wiki/…`,
`/karte`, `/pruefungen…`, Schreibweisen mit Umlaut): Ihre Weiterleitung behält aus der Übung die Kennung (Kennung in der
Adresse oder Referer derselben Übung, `einfuehrung.mit_kennung`; auch `…/katalog/meldungen?bereich=antraege`) und landet
nie auf der echten Seite im selben Reiter. Zurück im Browser nach dem Verlassen der Übung („Übung unterbrechen“,
„Geschafft“, Kopfleiste) zeigt die echte Startseite des Moduls, keine Übungsseite ohne Führung: Übungsseiten kommen mit
`Cache-Control: no-store`, und eine Übungsseite aus dem Verlauf (auch aus dem Seitenspeicher des Browsers, `pageshow`)
ohne laufende Übung dieses Teils geht mit `location.replace` zur Startseite. Abmelden geht auch aus der Übung und leert die echte Ablage
samt Übungszustand. Kartenkacheln laden wie sonst. Zweite Absicherung ist die Sperre auf dem Server
(siehe „Wie die Anwendung abgesichert ist“). Übungs-Kennungen: Materialablage 900000001–900000999, Strömipedia 9100000xx,
Ankerplätze 9200000xx, Riegenkarten 9300000xx – echte Zeilen erreichen sie nie; beim Ende, beim Unterbrechen und auf
jeder echten Seite räumt `einfuehrung.js` die Übungsablage und den Übungszustand weg (beim Abmelden gehen sie ohnehin mit).

**Führung:** ein Rahmen in `--wasser` um das Ziel (die Seite bleibt bedienbar), eine Sprechblase daneben bzw. als Leiste
unten mit „Übung · Schritt n von m“, Ablauftitel, Text, „Zurück“/„Weiter“ (grau umrandet – der rote Hauptknopf im Bild
gehört der Seite) und „Übung unterbrechen“; in einem offenen Dialog wandert sie in den Dialog. Als **Leiste** steht sie
unter 600 px Breite oder bis 560 px Höhe (Telefon hochkant und quer) und in jedem Schritt, in dem die schwebende Blase neben
dem Ziel keinen Platz findet; ist die Leiste breit (ab 600 px), stehen ihre Knöpfe rechts neben dem Text. Die schwebende
Blase steht unter, über, rechts oder links neben dem Ziel (samt aufgeklappter Liste eines Kombinationsfelds, etwa der
Vorschläge der Suche) und deckt nie das Ziel, die Kopfleiste, die Leisten darüber, offene Menüs oder die Knöpfe des
Dialogs (`.dlg-actions`); auf einem faltbaren Gerät bleibt sie in einem Bildschirmsegment (`viewport.segments`). Jeden
Schritt sagt eine Live-Region an („Übung · Schritt n von m: Text“). „Tippe“ in den Texten der Übungsdateien heißt ohne
Touch-Zeiger „Klicke“. Ein Eingabeschritt geht erst weiter, wenn du fertig bist: nach 1,5 s ohne Tastendruck, beim
Verlassen des Felds, mit Enter oder bei einer Auswahl (seit dem 04.11.2026; vorher schon beim ersten passenden Zeichen). Esc fragt „Übung unterbrechen?“ – mit dem Satz, dass du im Profil unter „Einführungen“ fortsetzen
kannst; nach dem Unterbrechen (Rückfrage oder Knopf in der Blase) sagt es die echte Seite noch einmal als Toast, wie
nach „Nicht jetzt“ (einmal, über die Ablage des Reiters; UI/UX-Audit EF-08, Dezember 2026). Führt eine Aktion auf eine andere Seite, setzt die neue Seite fort (bis 5 s Warten auf das Ziel, sonst „Hier geht
es in der Übung nicht weiter.“ mit „Ablauf neu beginnen“); kommst du per Zurück im Browser auf eine Seite eines früheren
Schritts, sagt die Blase, dass „Vor“ zum Schritt zurückführt oder der Ablauf neu beginnen kann. Nach dem Neuladen setzt
die Führung am gespeicherten Schritt fort – nach einer Eingabe in diesem Ablauf (Text, Suchbegriff, die das Neuladen
löscht) am Anfang des Ablaufs. Am Ende eines Teils der Dialog „Geschafft“ – mit der Anleitung des Moduls in der
Strömipedia, wenn das Konto sie lesen darf, und „Nicht jetzt“/„Weiter mit „…““, wenn ein weiterer Teil offen ist.

Wie die Führung ein Ziel zeigt (seit 04.11.2026, „Führung robust“): Sie holt es **sofort** (ohne weichen Bildlauf) in die
Mitte des freien Bereichs – zwischen festen bzw. klebenden Leisten oben (Kopfleiste, Suchzeile, Reiter; gesucht mit
`elementsFromPoint` an der waagerechten Mitte des Ziels; eine klebende Tabellenzelle, etwa die erste Spalte der
Riegenkarten, zählt seit Dezember 2026 nicht als Leiste) und unten (Abschlussleiste, am Telefon die Leiste der Führung),
begrenzt von Rahmen, die in sich rollen (Dialog, Schublade); höhere Ziele stehen mit ihrem Anfang oben. „Bereit“ ist ein
Schritt erst, wenn die Webschriften geladen sind (`document.fonts`), kein Overlay mehr seinen Schritt zurück im Verlauf
nimmt (`S.dialogVerlauf`: das Zurück stellt die alte Bildlaufhöhe her), keine Animation am Ziel oder einem Vorfahren
läuft (Schublade) und das Ziel zwei Bilder lang still steht. Rutscht es in den 2,5 s danach doch unter eine Leiste, holt
die Führung es noch einmal ins Bild (nicht, wenn du selbst rollst). Bei offenem modalem Dialog zählen nur Ziele in ihm.
Während ein Seitenwechsel läuft, wertet sie auf der alten Seite nichts aus (kein `wenn`, nichts gespeichert); welche
Schritte nicht zutreffen, hält sie beim Betreten eines Ablaufs fest – „Schritt n von m“ springt nicht. **Jeder Ablauf
beginnt mit frischem Übungsbestand und neu geladener Startseite**, auch bei gleicher Adresse oder nur anderem Anker. Ziele
im Editor (`contenteditable`) bekommen kein `aria-describedby` (ProseMirror zeichnete sonst neu) – den Text sagt eine
Live-Region an. Seitenwechsel auf Dateien (`/api/`, `/media/`, Endung – wie bei Links, etwa der Export der Strömipedia)
hält die Schicht über die Navigation API an: Übungsdatei oder „In der Übung gibt es diese Datei nicht.“. Ein vom Nutzer
geöffnetes Menü bleibt frei (die Blase weicht aus oder liegt unter einem schwebenden Menü, der Rahmen dunkelt es nicht
ab). Steht die Blase oder das Angebot als Leiste unten, endet jedes Menü über ihr und rollt in sich (`menueRahmen` in
`common.js` zieht `--fuehrung-hoehe` ab) – die Leiste bleibt lesbar, jeder Eintrag zu tippen (zweite Folgerunde zu
Phase 6; vorher lief etwa „⋯“ der Suchzeile mit 14 Einträgen bei 360 × 780 unter die Leiste). Klebende Leisten unten (`position: sticky/fixed; bottom: 0`) und fensterhohe Flächen enden über der Leiste der
Führung: unter `html.fuehrung-leiste` mit `bottom: var(--fuehrung-hoehe, 0px)` bzw. abgezogener Höhe (Regel in `app.css`,
Abschnitt „Einführung“; `scroll-padding-bottom` ebenso).

**Übungen je Modul** (Bau 04.11.2026; Übungsdateien `app/static/js/uebung/<modul>.js`, Bilder unter
`app/static/uebung/<modul>/` aus `scripts/uebungsdateien.py`; nur Platzhalter „Übung“, keine erfundenen Fachdaten wie
Intervalle oder Lebensdauern – die Materialablage nimmt Produkte und Prüfformulare, wo es geht, aus dem echten Katalog):
- **Materialablage**: Grundteil (Zurechtfinden, Artikel finden, Mangel melden), „Prüfer“ (Prüfung durchführen),
  „Materialwart“ (Artikel anlegen, Freigabe erteilen, Prüfdurchgang), „Material-Verwaltung“ (Katalog und Prüfformular,
  Prüfformulare zuweisen – beginnt im Katalog mit dem Reiter „Prüfformulare“). Übungsbestand: „Übung – Gliederung“ mit
  Lager und Fahrzeug 1 (und den Systemordnern), drei Übungsartikel (Ü-0001 Gurt,
  Ü-0002 Seil, Ü-0003 Helm), Übungsperson A/B; Kennungen 900000001–900000999. Ein im Teil „Materialwart“ angelegter
  Artikel ohne Herstellernummer bekommt wie echt eine Systemnummer „STR-…“ (Zahl der Übungsinventarnummer), die Artikel
  tragen `systemnummer` wie `GET …/artikel/<id>` (seit 10.11.2026). **Lebensdauer nach Nutzung** (seit 30.11.2026): Gurt
  und Seil tragen einen Herstellmonat (Übung), ihre früheren Übungsprüfungen „1–2x jährlich“; hat das Produkt eine
  Lebensdauer (aus dem Katalog – die Platzhalter nicht), rechnet die Übung wie `lebensdauer.rechnen` mit den Startwerten
  der Wertetabelle und der Vorgabe 3–5x als Startklasse (die Übungsordner haben keine): Feld „Lebensdauer“ der
  Artikelseite (eigener Schritt im Ablauf „Artikel finden“), Prozente der Listen, vorausgewählte Nutzung im Prüfformular,
  Lebensende beim Festschreiben; ein neuer Artikel mit Lebensdauer braucht die Herstellung (dann ein Schritt dafür in
  „Artikel anlegen“). Jeder Seitenwechsel in `material.js`,
  `suche.js`, `global.js`, `freigaben.js` geht über `S.ziel`. Tests `tests/test_mat_oberflaeche.py` (Abschnitte 6–9:
  Angebot, Übungsseiten, Übungsdatei, Katalogauswahl), `tests/test_mat_oberflaeche_uebung_browser.py` (Durchläufe,
  Willkommen, Seiten ohne Übungszweig) und `tests/test_mat_oberflaeche_uebung_katalog_browser.py` (mit Katalog), Regeln zu `S.ziel` und Platzhaltern in `tests/test_regeln_quelltext.py`.
  **Produkte aus dem Katalog** (seit 04.11.2026, Wunsch „Produkte und Prüfbögen, die im Katalog sind – ohne Echtdaten der
  Artikel“): Eine Übungsseite der Materialablage trägt in `STROEMIS.einfuehrung.katalog` eine feste Auswahl echter
  Katalogprodukte samt geltendem Prüfformular (`einfuehrung.katalog_material`, kein Weg unter `/api/`). Je Rolle ein
  Produkt – Gurt: eine Kategorie im Pfad endet auf „Gurt(e)“, textil; Seil: „Seil(e)“, textil; Helm: „Helm(e)“, sonst
  „Karabiner“ (der Katalog hat keine Helme) –, nicht DEMO, ohne laufenden Rückruf, mit geltendem Formular
  (`katalog.formular_fuer_produkt`, nicht DEMO, mit Prüfpunkten); Produkte mit Bild zuerst, dann die kleinste Kennung.
  DEMO nach der Regel des Katalog-Exports (seit der Nachbesserung vom 04.11.2026): auch ein Produkt oder Formular in einer
  DEMO-Kategorie ohne eigenes Kennzeichen. Die Auswahl liegt je Arbeitsprozess im Zwischenspeicher – neu gerechnet nach
  einer Änderung am Katalog (Zahl und letzte Änderung von Produkten, Formularen, Prüfpunkten, Kategorien, Rückrufen,
  Dokumenten), an einem neuen Tag oder spätestens nach 60 Sekunden (`einfuehrung.KATALOG_FRIST`). Die Bildausnahme der
  Sperre prüft zuerst Methode (GET), Pfad (`/media/material/web|thumb/`), Dateinamen und Anmeldung mit Modulzugang und
  sieht erst dann in die Auswahl – ohne Anmeldung kostet eine Anfrage mit `X-Uebung` nichts mehr.
  Mitgegeben werden nur Katalogfelder: Hersteller, Modell, Beschreibung, Artikelnummer, Norm, Materialart,
  Kategoriepfad (Namen), Prüfintervall und Lebensdauer mit Quelle, Produktbild (Web- und Vorschaufassung), Namen,
  Art, Version, Gültigkeit und Größe der geltenden Herstellerdokumente; vom Formular Titel, Version, Quelle und Prüfpunkte
  (Gruppe, Text mit Absätzen, Art, Soll, optional). Nichts über Artikel, Ordner, Bestand, Personen, Journal, Prüfungen
  oder Meldungen; Kennungen, Artikel (Inventar- und Seriennummern „Ü-…“), Ordner und Personen bleiben Übung, Links führen
  nie auf echte Produktseiten. Herstellerdokumente öffnen in der Übung nicht („In der Übung gibt es diese Datei
  nicht.“). Die Prüfung im Teil „Prüfer“ nutzt die Punkte des echten Formulars, vorbelegt wie echt; was in Pflichtpunkten
  danach noch leer ist, trägt die Übung ein (Text „Übung“, Zahl „1“, Datum heute, Foto und Unterschrift der Übung) – bis
  auf den ersten Zahl- oder Textpunkt, den trägst du ein. Längenpunkte sind „nicht zutreffend“ (Übungsartikel haben keine
  Länge). Der Teil „Material-Verwaltung“ bearbeitet eine Übungskopie des Formulars (neuer Punkt in der ersten Gruppe).
  Die Schritte nennen die Produkte („Such „<Modell>““, „Öffne „<Hersteller Modell>““). Fehlt eine Rolle (kein Katalog,
  kein passendes Produkt), bleibt ihr Platzhalter („Übungsgurt“, „Übungsseil“, „Übungshelm“ vom Hersteller „Übung“ mit
  dem „Übungsformular“ aus drei Platzhalter-Punkten, ohne Intervall und Lebensdauer).
- **Strömipedia**: Grundteil (Lesen, Suchen, Kommentieren, Bearbeiten), „Redakteur“ (Seite anlegen, Bearbeiten erlauben,
  Verlauf), „Verwaltung“ (Für alle Angemeldeten freigeben, Papierkorb) am Übungsabschnitt „Übung: Start“ (Adressen
  `/stroemipedia/uebung-…`, Kennungen 9100000xx). Löschen, Verschieben, Duplizieren, Lesebeschränkung, Hochladen, Import
  und Export gibt es in der Übung nicht. Test `tests/test_einfuehrung_wiki.py`.
- **Ankerplätze**: Grundteil (Karte und Album; Suchen und filtern), „Redakteur“ (Album anlegen; Bilder hochladen mit
  Rückfrage „ohne Geotag“, Adresssuche und Tipp auf die Karte; Bild beschreiben). Drei Übungsalben um den
  Kartenmittelpunkt, die Adresssuche findet nur den „Übungsort“; nicht in der Übung: Löschen, Zusammenlegen, Deckblatt,
  Ziehen und Ablegen. Test `tests/test_einfuehrung_karte.py`.
- **Riegenkarten**: Grundteil (Lehrgang öffnen, Voraussetzung abhaken, Bewerten, Mängel), „Leitung“ (Teilnehmende
  eintragen, Lehrgangsergebnis; beginnt im Übungslehrgang), „Redakteur“ (Lehrgang anlegen). „Übungslehrgang“ mit
  „Teilnehmer Übung 1–3“, Leistungen, Kriterien und Voraussetzungen als Platzhalter, ohne Zeitansatz (keine Stoppuhr);
  Kennungen 9300000xx. Druckansichten, Import, Kopieren, Löschen, Profilbilder, Medien und das Bearbeiten von Katalogen,
  Voraussetzungen und Leistungen gibt es in der Übung nicht. Test `tests/test_einfuehrung_riegen.py`.

**Merker** ohne Schemaschritt in `mat_meta` (Schema bleibt 34): Schlüssel `einfuehrung:<Konto>`, Wert
`{"<modul>:<teil>": {"zustand": "abgelehnt" | "unterbrochen" | "erledigt", "ablauf": n, "am": …}}`; ein unlesbarer Wert
(kein JSON, falsche Typen, tief geschachtelt) gilt als leer. „unterbrochen“ trägt den nächsten unfertigen Ablauf,
fortgesetzt wird an seinem Anfang. Schnittstelle: `PUT /api/einfuehrung/<modul>/<teil>` mit
`{"zustand": "abgelehnt" | "unterbrochen" | "erledigt", "ablauf": n}` (`ablauf` ganzzahlig ab 0, kleiner als die Zahl der
Abläufe, fehlt → 0) → `{"ok": true}`; nur angemeldet (401) und aus eigenem Skript (JSON, wie alle schreibenden
Schnittstellen; fremde Seite 403), 404 unbekannter Teil, 403 wenn der Teil nicht für das Konto gilt, 400 falscher Zustand
oder Ablauf; aus „erledigt“ wird nichts anderes (Antwort trotzdem ok); unter der Schreibsperre, gleichzeitige Aufrufe
verlieren nichts. Lesen tut ihn nur der Server (Angebot, Profil, `STROEMIS.einfuehrung.teile`) – eine Leseschnittstelle
gibt es nicht. Die Übung darf ihn auch aus der Übung heraus schreiben (Ausnahme der Sperre). Kein Journal, keine Mail, keine Anzeige in der Leitstelle. Der
Merker geht mit dem Konto (`api_admin.delete_user`); ein Zurücksetzen der Materialablage auf dev leert `mat_meta` und
damit auch ihn – alle bekommen das Angebot dann wieder. Rückweg: `DELETE FROM mat_meta WHERE schluessel LIKE
'einfuehrung:%'`.

**Übungsdateien** (`app/static/js/uebung/<modul>.js`) registrieren sich mit
`S.einfuehrung.modul(modul, { bestand, antworten, dateien, teile })`:

| Feld | Inhalt |
| --- | --- |
| `bestand` | `() => ({ … })` – Übungsbestand, frisch je Ablauf; nur Platzhalter „Übung“, Kennungen im Bereich des Moduls |
| `antworten` | `[[methode, muster, (treffer, body, z, url) => antwort], …]` – `methode` „GET“ … oder „*“, `muster` RegExp auf den Pfad oder genauer Pfad; Antwort: Objekt (JSON 200), `{status, error}` (Fehler), `{datei: "/static/…"}` (Datei) oder eine `Response`, auch als Promise; was sie in `z` ändert, bleibt bis zum Ende des Ablaufs |
| `dateien` | `[[RegExp, "/static/uebung/…"], …]` – Datei-Adressen, die in der Übung eine Übungsdatei öffnen |
| `teile` | `{ <teil>: { ablaeufe: [{ titel, start, schritte: [schritt, …] }, …] }, … }` – genau die Teile aus `TEILE`, die Titel der Abläufe und die Startadresse des ersten wie dort (`tests/test_einfuehrung.py` vergleicht) |

Ein Schritt: `ziel` (Selektor, Funktion → Element oder `null` = Blase mittig ohne Rahmen), `text` (reiner Text, du, ein
bis zwei Sätze), `warten` (fehlt → Knopf „Weiter“; `{klick: sel}`, `{wert: [sel, RegExp]}`, `{anfrage: "METHODE /pfad"}`
oder RegExp, `{da: sel}`, `{bedingung: (z) => bool}`), `wenn` (`() => bool`, Schritt nur, wenn zutreffend), `datei`
(`{input: sel, bild: "/static/uebung/…"}` – Knopf „Übungsbild nehmen“), `probe` (nur für den Durchlauftest: `{klick: sel}`,
`{klick: sel, frei: true}` – Tipp auf die Mitte der größten freien Stelle, etwa auf die Karte; gibt es keine, mit
`sonst: sel` auf jenes –, `{tippen: [sel, text]}`, `{datei: true}`; ohne probe klickt der Test `warten.klick` bzw.
„Weiter“). Mehrere Angaben in `warten`: was zuerst eintritt. `text` darf ein Getter sein und `ziel` eine Funktion – beide
fragt die Führung immer wieder neu (die Lupe der Materialablage, bis das Suchfeld offen ist). Texte schreiben „Tippe“; am
Rechner sagt die Blase „Klicke“. Anlegen-Knöpfe nennt ein Text mit `S.einfuehrung.anlegen("Album")` in einem Getter – bis
600 px „+ Album“, sonst „Album anlegen“, wie der Knopf dasteht. Ziele sind einfache Selektoren oder
Funktionen, die sagen, wann ein Ziel zur richtigen Seite gehört – Bildlauf, Dialoge, Schriften und Schubladen wartet die
Führung selbst ab. Testschnittstelle
(nur lesend): `S.einfuehrung.zustand()`, `S.einfuehrung.teile(modul)`. Übungsbilder und die Übungsdatei erzeugt
`python3 scripts/uebungsdateien.py` (Pillow; ohne Angabe nur die Übungsdatei, Bilder nur mit `--ziel` in den Ordner
eines Teils, `--von`, `--bis`).

**Nach einer Änderung an der Oberfläche nachziehen:** Wird ein Durchlauftest rot (`tests/test_einfuehrung_browser.py`,
je Modul `tests/test_einfuehrung_<modul>.py`, für die Materialablage `tests/test_mat_oberflaeche_uebung_browser.py` und `…_uebung_katalog_browser.py`; Befunde nennen Ablauf, Schritt und Ziel; der Test prüft auch, dass
„Schritt n von m“ von Schritt zu Schritt steigt und ein genannter Anlegen-Knopf so heißt, wie er dasteht), stimmt meist ein Selektor in
`uebung/<modul>.js` nicht mehr, oder die Seite stellt eine neue Anfrage, die die Antworttabelle noch nicht kennt
(„Unbeantwortete Anfragen“). Neue programmatische Seitenwechsel im Modul gehen über `S.ziel(…)`. Bekommt eine Seite einen
Übungszweig, gehört ihr Endpunkt in `UEBUNGSSEITEN` (sonst „In der Übung nicht verfügbar“). Ändern sich Abläufe
(Titel, Startadresse des ersten), gehören sie auch in `TEILE`. Die Browser-Tests laufen mit Chromium über
`/home/harness/devtools/cdp` (Hilfe `tests/einfuehrung_browser.py`), wo der fehlt – etwa in GitHub Actions – über
`tests/cdp_treiber.py` (nur Standardbibliothek; welches Chromium, sagt `CHROMIUM`, sonst das erste von
`google-chrome`, `chromium`, `chromium-browser`); ohne Chromium melden sie „übersprungen“.

## DLRG-Wortmarke einsetzen

Die Kopfzeile ist als rote Bauchbinde mit Wortmarke, Trennstrich und Funktionsbezeichnung aufgebaut. Bis die offizielle Wortmarke vorliegt, steht dort der Schriftzug „DLRG“ in Gelb. Die SVG-Wortmarke aus dem DLRG-Downloadbereich als `app/static/img/dlrg-wortmarke.svg` ablegen und den Container neu bauen – sie wird dann automatisch verwendet.

Die Hausschrift **DLRG Univers 55 Roman** liegt als WOFF2 unter `app/static/fonts/` (Regular, Kursiv, Fett; zusammen rund 74 kB) und wird für die Bauchbinde, die Wortmarke auf der Anmeldeseite und alle Überschriften benutzt – in der Leseansicht und im Editor gleichermaßen. Der übrige Text bleibt beim Systemschnitt.

Die drei Dateien sind gegenüber der gelieferten Schrift in einem Punkt verändert (Entscheidung des Nutzers vom
07.12.2026, Critique F41): Die Kern-Paare mit dem Leerzeichen sind aus der `kern`-Tabelle entfernt (fett 14, normal und
kursiv je 7 – vor T, Y, V, W, A, Anführungszeichen und nach Satzzeichen). Die Schrift rückte das Wort danach sonst bis
zu 180 von 278 Einheiten an das Leerzeichen heran – „Alien Total“ las sich als ein Wort. Alle übrigen Paare und Tabellen
sind unverändert (geprüft in `tests/test_plan_p5d_navi.py`). Wer die Schrift neu einspielt, entfernt die Paare wieder,
etwa mit fontTools: je Datei `TTFont(pfad)`, aus `f["kern"].kernTables[0].kernTable` jedes Paar mit `space` oder
`nonbreakingspace` löschen, `f.flavor = "woff2"`, `f.save(pfad)`.

Farben nach Handbuch CD (Stand 09/2024): Rot `#e30613`, Gelb `#ffed00` (nur für die Wortmarke und als Hinweisfarbe), 80 % Schwarz `#575756` als Textfarbe, Blau `#0069b4` als Kennfarbe für Gewässer. Seit dem Maßnahmenplan vom 08.12.2026 (Phase 1) trägt Rot nur Marke (Logo, Kopfleiste, die eine Hauptaktion) und Gefahr: Links und Überschriften erster Ordnung stehen in Anthrazit, Links und Textknöpfe unterstrichen; Sicherheitszustände haben eigene Status-Tokens in `app.css` – `--status-gesperrt` (Rot: gesperrt, nicht einsetzen, Mangel, überfällig, Lebensdauer erreicht), `--status-warnung` (Gelb mit dunkler Schrift: bald fällig, neu, in Arbeit), `--status-ok` (Grün, nur bestanden/in Ordnung) und `--status-info` (Blau, nur reine Information) – nie als Farbe allein, immer mit Wort oder Zeichen. Schrift: Univers, ersatzweise Arial (die Univers ist lizenzpflichtig und wird nicht mitgeliefert – liegt sie auf dem Rechner vor, wird sie verwendet). Ein dunkles Schema gibt es nicht (Phase 1b vom 08.12.2026 am selben Tag wieder entfernt, Wunsch des Nutzers): strömis.de ist immer hell, im Profil gibt es keine Wahl „Darstellung“.

**Gemeinsame Gestaltung** (UI/UX-Audit vom 11.12.2026, Abschnitt GG – gilt für alle Module, steht in `app.css`):
- *Farbrollen:* Kopf von `app.css` als Tabelle – Marke (`--rot`, `--gelb`), Aktion (`--rot`), Gefahr
  (`--status-gesperrt*`), Status, Hinweis, Wasser (`--wasser`, auch der eigene Standort auf der Karte), Fokus
  (`--fokus-*`), Markierung (`--markierung`, Suchtreffer), Text und Fläche. Personenkreise sind grau, nicht rot.
- *Formen:* Bedienbares und Schwebendes (Knöpfe, Felder, Menüs, Panels, Blasen) mit `--radius` (2 px);
  `--radius-gross` nur für Marken, die in zwei Zeilen umbrechen (D7).
- *Tokens:* `--fokus-ring-knopf` (ein Fokusring für `.btn` in allen Modulen, auch auf der Karte der Ankerplätze – dort
  mit dem Kartenschatten dahinter), `--kaestchen` (Kästchen und Auswahlpunkte am Finger 24 px), `--ziel-min` (44 px
  Trefferfläche am Finger für `[role=button]`, `.schalter`, Kästchenzeilen und Editor-Blasen; in Editor-Leisten liegt
  die Fläche hinter den Knöpfen, ein Tipp auf einen Knopf trifft nie den Nachbarn), z-Skala `--z-unter` bis `--z-lightbox` (keine Zahlen mehr
  als z-index), Schriftgrößen `--fs-*`.
- *Symbole:* ein Satz gezeichneter Zeichen in `app/templates/_symbole.html` (einmal je Seite über `base.html`), in
  Vorlagen `{{ symbol("menue") }}` (`_makros.html`), im Skript `S.symbol("menue")`; Namen: menue, mehr, schliessen,
  pfeil-links/-rechts/-hoch/-runter, sortieren, ziehgriff, aufklappen, zuklappen, ortung, schloss, kommentar,
  ausrichtung-links/-mitte/-rechts, in-arbeit, sanduhr. Kein Bedienzeichen aus der Ersatzschrift, keine Emoji als
  Bedienzeichen; ✓/✗ mit Wort bleiben.
- *Bausteine:* `.zwischentitel` (der eine Zwischentitel in Versalien), `.rollrand` mit `S.rollrand(el)` (ausgeblendeter
  Rand einer seitwärts rollenden Zeile; an `.tabelle-rand` dieselben Klassen), `.nur-maus` (nur mit Maus sichtbar,
  etwa „hierher ziehen“), `.marke-gesperrt` (Zustand „gesperrt“/„wirkt nicht“ rot umrandet ohne Fläche); gesperrte
  und nur lesbare Felder sind grau. `.listenkarte` (an einer Karte gesetzt: ihre Links bekommen am Finger die Fläche aus
  `--ziel-min`, hinter den Links) ist bereitgestellt, aber noch an keiner Stelle gesetzt – das tun die Abschnitte der
  Welle 2 an ihren Listenkarten (etwa LS-12, L3-09).

## Editor-Syntax (Markdown)

Der Editor arbeitet WYSIWYG; gespeichert wird Markdown, das auch von Hand geschrieben werden kann:

```
:::warning ⚠️
**Große Lastwinkel**

Text …
:::

:::columns
Linke Spalte
|||
Rechte Spalte
:::

:::accordion Titel der einklappbaren Box
Inhalt, der erst nach dem Aufklappen sichtbar ist.
:::

![Video](/media/wiki/abc123.mp4)
```

Nach `:::art` steht optional das Emoji (Standard: 💡 info und tip, ⚠️ warning, ✅ success, ⛔ danger, 📝 note), dahinter wahlweise `farbe:<name>`. Im Editor stehen diese Blöcke so da, wie sie später aussehen; bearbeitet wird direkt im Text, einen Dialog gibt es nicht mehr. Videos sind Bild-Links mit Video-Endung.

## Hilfeseite für den Editor

Unter `docs/` liegt die Seite „Editor: Bedienung und Kürzel“ als Markdown-Datei. Sie erklärt
Kürzel, Einfügemenü, Auswahlleiste, Callouts, Spalten, Tabellen und Medien – und ist zugleich ihr
eigenes Beispiel. Als App-Anleitung hat sie keinen Abschnitt „Quellen“ (seit 10.11.2026); „Typische Fehler“ ist der
letzte. In eine frische Installation kommt sie über eine neue Seite, in die der Inhalt
der Datei eingefügt wird.

## Entwicklung ohne Docker

```bash
pip install -r requirements.txt
python run.py                 # http://127.0.0.1:8080, Daten in ./data
python scripts/tests.py --geaendert   # Tests zu den eigenen Änderungen gegenüber origin/main (Name der geänderten Datei im Test; bei Helfern in tests/ alle, die sie importieren)
python scripts/tests.py material      # nur Dateien mit „material“ im Namen; ohne Wort: die ganze Suite wie in GitHub
python scripts/tests.py --liste --geaendert  # nur zeigen, was laufen würde
python scripts/tests.py --abdeckung   # dazu Testabdeckung von app/ je Datei und Testdateien ohne eigene Zeile (pip install coverage)
python tests/test_smoke.py    # Rauchtest über die API (Login, Upload, EXIF, Rechte, Wiki, Reset)
                              # und Härtungstest (Freigaben, alte Adressen, Anmeldebremse, Grenzen)
python tests/test_pruefstaende_html.py  # die Prüfstände tests/*.html in Chromium (wie per Doppelklick), rot bei jeder roten Zeile
python tests/test_wiki_lesemodus.py    # Wiki-Lesemodus: Konto ohne Wiki-Stufe sieht genau die freigegebenen Seiten, ohne Anmeldung nichts (alle Wiki-Routen)
python tests/test_rechte_redakteur.py  # Stufe Redakteur: Mitglied/Redakteur/Verwaltung je Endpunkt, Sichtbarkeit der Riegenkarten, Schritt 33
python tests/test_rechte_ausbilder.py  # Riegenkarten-Ausbilder nur mit Konto: Anlegen/Bearbeiten, Kontosuche, Import-Zuordnung, Schritt 34
python tests/test_pruefungen.py         # Prüfungsbereich (Rechte, Kataloge, Excel-Import, Kopieren, Nachprüfung, Medien)
python tests/test_pruefungen_katalog_import.py  # Katalog beim Import als neuer Lehrgang und nachträglich in einen Lehrgang ohne Leistungen (Server und Chromium)
python tests/test_pruefungen_ergebnis_name.py  # Lehrgangsergebnis als Farbe des Namens (Teilnehmende, Matrix, je Leistung, je TN; ohne Marken), Leistungsbeschreibung ohne Verlauf, nach drei Zeilen „…“
python tests/test_ux_gl_layout_browser.py      # UI/UX-Audit GL (11.12.2026): Seitenrand 20 px in allen Modulen, Kopfknöpfe nur
                                               # bis 600 px gestreckt, Strömipedia 1024–1180, Kopfleiste bis 560 px Höhe,
                                               # 280 px ohne Seitwärtsrollen, volle Marke ohne Navigation (Chromium)
python tests/test_ux_gl_rueckweg_browser.py    # GL: Pfad und „← Elternseite“ (Riegenkarten, Strömipedia, Materialablage),
                                               # „Schließen“ der Druckansicht der Riegenkarten
python tests/test_ux_gl_druck_browser.py       # GL: Druck-Emulation – keine Bedienung, Kopfzeile „strömis.de · Modul“,
                                               # Marken als Umriss, Aufklapper offen, Leitstelle passt, Album einspaltig
python tests/test_ux_gl_grossansicht_browser.py  # GL: Großansicht – ✕ in der Ecke mit Fokus, dunkle Fläche, zwei Spalten
                                               # quer/Fold, Bild oben am Tablet hochkant und Telefon
python tests/test_start_browser.py      # Startseite und „Seite nicht gefunden“ in Chromium (1280 px Maus, 360 px Touch): Zu erledigen, Kacheln, „…“, 44 px
python tests/test_plan_p3_profilmenue.py  # Plan Phase 3, F9: Profilmenü der Kopfleiste („Profil“, „Abmelden“) – Markup, Fehlerseiten,
                                        # Chromium 1280 Maus/360 Touch: Klick, Tastatur, Esc, daneben, Zurück, Abmelden, unter „Mehr“
                                        # als eigene Einträge, 44 px, ohne Skript als Punkte der Leiste
python tests/test_pruefungen_leistung_sortierung.py  # „je Leistung“: Reihenfolge „Nach Name“ / „Offene zuerst“ (gesperrt am Ende), gemerkt je Gerät
python tests/test_pruefungen_in_arbeit.py  # Versuch „in Arbeit“ (ohne Bewertung), Prüfer = wer bewertet, ein Verlaufseintrag je Öffnen, leerer Versuch fällt weg, Mängel/Zähler, Einfrieren; Dialog speichert von selbst (Telefon, Chromium)
python tests/test_pruefungen_import.py  # Excel-Erkennung
python tests/test_umbenennung.py        # Neue Modulnamen: jede alte Adresse → neue (301, Abfrage, Umlaute, kein offener Sprung), Rechte,
                                        # Kopfleiste und Titel, Mails, neue PDFs mit /materialablage/pruefen, alte PDFs unverändert, Wiki-Links
python tests/test_module_vor_merge.py   # Nachbesserung vor dem Merge (übrige Module): Titel der Anmeldeseiten, Rollennamen in Meldungen, Rechte-Raster, Verlauf, Esc/Fokus, Emoji-Raster
                                        # Runde 3 (Titel, Vorlagen und Stellen der übrigen Module), Kontoanfragen der Leitstelle im HTML
python tests/test_module_nach_merge.py  # Lieferung nach dem Merge (übrige Module): Wiki-Export (Namen bis frei, Titelzeile), Seitentitel ohne Namen,
                                        # Knopfsprache, Sprunglink, Tippflächen und Leitstelle (statisch), Reset-Mail
python tests/test_module_info_i.py      # Info-„i“ app-weit: S.info und Jinja-Makro (Markup, aria, Verhalten, Esc im Dialog), die
                                        # umgestellten Stellen der übrigen Module, was sichtbar bleibt, Marken je Liste, Vorlagen
                                        # gerendert (Materialablage: test_regeln_quelltext, test_mat_oberflaeche_browser)
python tests/test_module_letzte_offene.py  # Letzte offene Punkte: Baumknöpfe der Strömipedia einzeilig, Blatt-Symbol „Angaben zur
                                        # Seite“ (Datenschutzsätze und Abschnittsaktion der Materialablage: test_mat_oberflaeche_browser)
python tests/test_geraetetest_teil1.py  # Gerätetest Teil 1: Slideshow als WebP, Anmeldeseiten (H1, Meldung, Passwort anzeigen,
                                        # location.replace), Menüs und Zurück, Schubladen inert, Kopfleiste bei wenig Höhe, Toast
python tests/test_module_uiux_verhalten.py  # UI/UX vor dem Merge, Teil U1a: Zurück schließt Overlays, Fehler am Feld, ein
                                        # Menübaustein, Rückfragen, Mehrzahl, Export mit Uhrzeit, Fehlerseiten, Bedienzeichen – in
                                        # den übrigen Modulen (Materialablage: test_mat_*_browser, test_regeln_quelltext)
python tests/test_wiki_fehlerart.py     # Fehlerart beim Ablegen von Dateien der Strömipedia (Import, Hochladen, Drehen, Zuschneiden)
python tests/test_wiki_leerzeile.py     # Editor: Leerzeilen mit Rücktaste/Entf löschen – zwischen Boxen, neben Tabelle und Hinweis,
                                        # zwischen Absätzen, vor Überschriften, auch von der Nachbarzeile aus, leere Überschrift; Boxen bleiben zu,
                                        # Schutz bleibt (Chromium)
python tests/test_wiki_titel_einfuegen.py  # Klappbox-Titel mit Formatierung in der Leseansicht, ohne Überschrifts-Rauten; ":::" ohne
                                        # Schlusszeile kein Abschnitt, Spaltenabschnitt kommt an den Cursor statt ans Artikelende (Chromium)
python tests/test_wiki_callout_rand.py  # Callout-Rand oben = unten, auch mit Ausrichtung am Anfang/Ende; zwei Callouts untereinander einen Absatzabstand auseinander; Editor und Leseansicht
python tests/test_wiki_klappbox_callout.py  # Callout in einer Klappbox: Editor zeigt Fläche, Kante und Einzug wie die Leseansicht (Zeilen und Flächen ±1 px)
python tests/test_wiki_callout_umwandeln.py  # „Umwandeln in … → Callout“: markierte Absätze samt Fett, Kursiv, Links in die Kiste, auch in einer Klappbox; Auswahl mitten im Absatz nimmt den ganzen Absatz
python tests/test_wiki_kopf_schreiber.py  # Telefon: schreibt jemand anderes, ist „⋯“ in der Suchzeile gelb und nennt den Namen (Vorlesehilfe, Menüeintrag
                                          # „Bearbeiten“), die Suchzeile bleibt einzeilig (344–430 px; bis Phase 6 „Vorname“ über „bearbeitet“ im Knopf); am Rechner Marke wie bisher
python tests/test_wiki_verzeichnis.py  # Seite ohne Text: Verzeichnis aller Unterseiten mit Abschnitten, Sprung an doppelte Überschrift, beschränkte Seite nur für Berechtigte; Seite mit Text behält die kurze Liste
python tests/test_wiki_sync_ausbau.py  # Ausbau der synchronisierten Abschnitte: Auflösen (Verschachtelung, Code, Einzug, Link mit Titel/alter Adresse/fehlender Seite), Startschritt am Bestand (still, Version +1), Katalog fort
                                        # pixelgleich (echte App, Chromium)
python tests/test_wiki_geraetetest.py   # Gerätetest 01.11.2026, Teil 2: Speicherstand, „/“-Menü, Artikel-Leiste, Inhaltsverzeichnis in „⋯“,
                                        # Kommentar als Blatt, Aufgabenlisten, Dateinamen, Erfolgsmeldungen (statisch)
python tests/test_module_uiux_u1b.py    # UI/UX vor dem Merge, Teil Aussehen: Kontrast auf hellen Flächen, Tippflächen, Menü, Abschnittskopf,
                                        # Leerzustand, Statusmarken, Reiter, Textknopf, Namen, Tokens, CSS-Hygiene (statisch; ohne
                                        # material.css – die Materialablage misst test_mat_oberflaeche_browser)
python tests/test_module_uiux_u3.py     # UI/UX vor dem Merge, Teil U3: Hinweis „Entwicklungsserver“ (nur dev, einmal je Anmeldung),
                                        # Anmeldung, Leitstelle, 403-Weg, Strömipedia, Ankerplätze, Riegenkarten (statisch; ohne
                                        # Wortlaute der Materialablage – die stehen in test_regeln_quelltext)
python tests/test_dev_kopf.py           # Kopfleiste auf dev: „Entwicklungsserver“, „dev.strömis.de“, Maskottchen mit
                                        # Leitkegel (Anmeldung, Kopfleiste, Hinweisseite); Produktion unverändert
python tests/test_statisch.py           # Statische Dateien mit Stempel ?v=… (auch /static/material/): ein Jahr im Browser nur mit
                                        # dem aktuellen Stempel (auch 304), sonst no-cache; Stempel folgt dem Inhalt
python tests/test_ladegewicht.py        # Audit 04.12.2026 Phase 1: Medientypen (.webp, .woff2, .docx …), Editor erst beim
                                        # Bearbeiten, Produktbild 400 px, große Artikel-PNGs als WebP, Bildmaße (auch Chromium)
python tests/test_module_geraetetest_t5.py  # Gerätetest 01.11.2026, Teil 5: Ankerplätze Suche/Liste „in der Nähe“, Standort,
                                        # Bildnamen, Hochlade-Meldung; Leitstelle Suche/Filter/Karten, Spaltenköpfe, Prüffreigabe-Satz
python tests/test_geraetetest_riegen.py # Gerätetest 01.11.2026, Riegenkarten: Aufklapper „Voraussetzungen“, klebende Reiter, Kopf, ohne Netz,
                                        # Erfolgsmeldungen, Kriterien-Zustand, Überschriften, Fehler am Feld (statisch)
python tests/test_pruefungen_matrix.py  # Audit 04.12.2026, F12: Tabelle Teilnehmende × Voraussetzungen schmal (56-px-Zellen, Datum statt
                                        # Stempel, Stempel im title/Namen, senkrechte Köpfe, Speicherstand kurz) – Chromium 1024 × 768
python tests/test_pruefungen_tn_bild_gross.py  # Profilbild groß (04.12.2026): große Fassung (1600 px) ablegen, ausliefern, mitlöschen;
                                        # Leuchtkasten bis 720 px, „je TN“ 200/140 px, Druckansicht 104 px (Chromium 1280 Maus, 360 Touch);
                                        # scharf (05.12.2026): Verkleinern in Stufen (Streifentest), ältere Bilder in eigener Größe mit Hinweis
python tests/test_geraetetest_quer.py  # Gerätetest 01.11.2026, Teil X: :hover nur mit Maus (:active am Finger), Schrift 14/15 px,
                                        # Listen ab 760 px Inhalt als Tabelle, Abschlussleiste ohne Überbreite, Matrix quer (statisch)
python tests/test_mat_migration.py      # Materialablage, Migration: neue Installation, Wiederanlauf, Datenbank vor dem Modul,
                                        # Stand der Lieferung 1 mit Zeilen → Endversion (bis Dezember 2026 test_material.py; die
                                        # Migrationen späterer Schritte stehen bei ihrer Funktion, Hilfen für alte Stände: mat_stand)
python tests/test_mat_durchgang.py      # Prüfdurchgänge: Eröffnen, Reservieren, Ausnehmen, Abschließen, Löschen, Artikel aufnehmen,
                                        # Abbrechen, Sammel- und Set-Protokolle, Verschieben und Gliederungstrennung, Archiv
python tests/test_mat_durchgang_browser.py  # Prüfdurchgänge im Browser: Liste und Aufnehmen, Kasten und Menü auf „Prüfungen“,
                                        # Durchgang am Telefon und am Rechner, Set-Protokolle, Rückfragen, Archiv
python tests/test_regeln_quelltext.py   # Regeln, die der Quelltext selbst ist (Tokens nur in :root, keine festen Farben, CSP ohne
                                        # Inline-Handler, keine Reste alter Funktionen, Wortlaute in beiden Sprachen) – Umbau der Tests
python tests/test_mat_export_bericht.py  # Export, Jahresbericht und Überblick: Artikelliste (CSV), Protokoll-ZIP, ASCII-Ersatzname,
                                        # jeder Abruf frisch, Rechte; Jahresbericht (Zahlen, Rechte, Eingaben, PDF/A, CSV, Kappung,
                                        # Rückrufe, Ausblick, ohne „kritisch“); Zählung je Ordner, Führungskraft nur lesend (alle
                                        # Routen), Gliederung ausblenden (Schema 40); Seiten im Browser: test_mat_antrag_browser
python tests/test_mat_dokumente.py      # Herstellerdokumente und Anleitung: eine Datei je Inhalt (Hochladen, Variante, Löschen,
                                        # Version, Protokollregel, Katalogimport mit Probelauf und Rollback, Schritt 18 samt
                                        # Kommandozeile, Wettlauf Löschen/Ablegen, Aufräumen); Verweise auf die Anleitung in der
                                        # Strömipedia (nur freigegeben und lesbar, kein Umlenken), Willkommen je Konto einmal;
                                        # Prüfanleitung entfernt (Routen 404, kein Feld, keine Spalte); im Browser:
                                        # test_mat_antrag_browser, Quelltext-Regeln: test_regeln_quelltext
python tests/test_mat_rueckruf.py       # Rückrufe: Rechte und Eingaben (nur die Material-Verwaltung legt an und beendet), betroffene
                                        # Artikel, Banner, Übersicht und Listen je Bereich, Mail-Empfänger (Verwalter, Prüfer,
                                        # Material-Verwaltung, ohne DEMO-Konten), Hintergrund, „still“ ohne Mailserver und unter der
                                        # Sperre, Zustand je Artikel (Sperre, Prüfung, Antrag, Entwurf), Beenden, Löschen, Lebenslauf –
                                        # keine echten Mails; Texte der Oberfläche: test_mat_antrag_browser
python tests/test_mat_oberflaeche.py    # Oberfläche vom Server: Seitengerüst mit „Mehr“, Modulnavigation und Suchzeile je Ansicht und
                                        # Konto, ein Platzhalter, Seitentitel, Brotkrumen der Prüfseite, Produktfoto in der Liste,
                                        # Ordnerleiste und „Wird geladen …“ schon im HTML; Übung der Materialablage: Angebot
                                        # je Rolle, Übungsseiten nur als Hülle, Übungsdatei (Node), Katalogauswahl, Bildausnahme
python tests/test_mat_oberflaeche_uebung_browser.py  # Übung der Materialablage im Browser: Willkommen und Angebot (1280/360),
                                        # Seiten ohne Übungszweig (Toast), alle vier Teile bis „Geschafft“ (360), Systemnummer –
                                        # Datenbank unverändert
python tests/test_mat_oberflaeche_uebung_katalog_browser.py  # dasselbe mit Platzhalter-Katalog: alle Teile bei 1280/360, Grundteil
                                        # 844 quer, Produktbilder laden (nur sie), Lebensdauer gegen lebensdauer.rechnen
python tests/test_mat_oberflaeche_browser.py  # Oberfläche im Browser (Chromium Maus und Touch): lange Nummern, Brotkrumen und
                                        # Treffflächen, Suchzeile und Schublade, Reiter, Ultrawide, Ordnerleiste, Bestandsbaum,
                                        # Übersicht, Artikelseite, Prüfung, Produktfoto, Katalog, Dialoge, Toast, Fehlerkasten, Zeilenbreite;
                                        # Kacheln/Liste der Übersicht, Sortieren und Filter, „Mehr“ und Suche je Rolle, Variante,
                                        # Kontrast, Häkchen, Layoutsprünge (CLS, gedrosselt), Tippflächen, Text 200 %, Seitentitel
python tests/test_mat_oberflaeche_listen_browser.py  # Listen und Bedienung im Browser (eine Maus, ein Finger): Tippflächen
                                        # 24/44 px und Kopfzellen, Fokusring der Bausteine, Sortieren per Tastatur und „Sortieren
                                        # nach“, Zeile über den Karten, enge Tabelle mit „Ablage“, Zahlmarken, Rollrahmen,
                                        # Prüfformulare, Platzhalter nach Feldbreite, „☰“ an einem Platz, „Freigaben vergeben“ mit
                                        # Rollenkarten und klebender Knopfzeile, Artikelseite, Reiter mit aria-current, Auswahlstil
                                        # der Prüfung, Übung (bis Dezember 2026 in den Plan-Dateien p3/p5/p6)
python tests/test_ki.py                  # Läufe über die Claude API (app/ki.py): Tabelle, Kosten, Kontingent, Gesprächsschleife,
                                        # Abbruch, tote Läufe, Fehlerkette – Attrappe und echter SDK-Client gegen MockTransport, kein Netz
python tests/test_mat_recherche.py      # Produktrecherche: Downloads (lokaler HTTPS-Server, tröpfelnd, SSRF, Adressen), Ergebnis und
                                        # Zusammenführen, ganzer Lauf an der Meldung, Vorschlag, Mehrfach-Übernahme, Nachladen, von
                                        # Anthropic gesperrte Domains, Rechte, Wettläufe, tote Läufe; Reiter „Recherche“ im
                                        # Produktdialog: Start ohne Meldung, eigener Lauf, Verwerfen, Anhängen, Aufräumen, Rechte
python tests/test_mat_recherche_browser.py  # Produktrecherche im Browser: Karte, Startdialog, Nachfragen, Abbrechen, Vorschlag,
                                        # Übernahme, Teilfehler, Reiter „Recherche“ (Telefon/Maus), Nacharbeit eines Imports, Übung
python tests/test_mat_erinnerung.py     # Erinnerungsmails und Mailprotokoll: Tageslauf (Stufen, Nachholen, Doppelläufe, Zeitzone,
                                        # Schalter und Sperre, Aufräumen, Thread, Einstellung), Empfänger (Rechteschnitt, Fehlschläge,
                                        # DEMO, Schalter je Ordner), Freigaben und „Deine Freigaben“, Mailtext, Probelauf, „Deine PSA“,
                                        # Versand-Wrapper (Reinigung, Stille, Sicht, Erledigt, Dienste, Pflege), Migrationen 11 und 19 –
                                        # keine echten Mails; Probelauf-Dialog und Kasten „Mailversand“: test_mat_antrag_browser
python tests/test_mat_lebensdauer.py    # Lebensdauer und Aussonderung: Rechnung nach Nutzung (Startklasse, Verlauf, Grenzen), Nutzung im
                                        # Prüfformular, Nachziehen und vorgezogenes Lebensende, Listen; Sperre, Empfehlung und Aussonderung
                                        # (Rechte, Mangel, Berichtigung, Durchgang, Altbestand), Aussonderungsdatum, Aussonderungsprotokoll,
                                        # Zählung und Filter „Aussonderung empfohlen“; Löschkonzept (Prüfnachweise und Dokumente bleiben);
                                        # Migrationen 28 und 41 – braucht WeasyPrint samt Pango; im Browser: test_mat_pruefung_browser
python tests/test_mat_nachweis.py       # Nachweise: Prüfprotokoll (Befundtabelle, „Artikel online“, Umbrüche), Sammel- und Set-Protokolle
                                        # (Verzeichnis, Zwischenzeilen), Echtheit prüfen (Protokoll, Lebenslauf, Set-Protokoll, Seite),
                                        # Lebenslauf (Inhalt, PDF/A, Kennung, Zurückspielen, HEAD, Bremse), QR-Ziel, Journal, Trigger und
                                        # Migrationen 27, 30, 31, 32 – den Stempel liest pdftotext (poppler-utils), ohne es pypdf
python tests/test_mat_mangel_psa.py     # Mängel, Verlust, Meine PSA, Produktmeldungen: Melden (Rechte, Fotos, Vorprüfung, Grenzen), Sperre
                                        # und Erledigung (Freiprüfung mit Häkchen, Aussondern, Berichtigung), Mails, Sichtbarkeit,
                                        # Trigger und Migration 13, Meine PSA (auch ohne Modulstufe: Karte, QR, Medien, Kopfleiste,
                                        # Profil, Seite), alte Sperren und „verloren“, Produktmeldungen je Bereich
python tests/test_mat_katalog.py        # Katalog (ohne Import): Kategorien und Produkte, Artikelnummer, Varianten, Bemerkung hinter dem
                                        # Namen (Regel, Länge, PDF, CSV), Prüfformulare und Herstellerdokumente, Absätze im Prüfpunkt,
                                        # Bestandteil-Liste, Artikellänge an der Kategorie, Produkt am Artikel ändern, Prüfformulare im
                                        # Katalogaustausch (Format 3, alte Formate, Sicherheit), Rückbau der Set-Funktion; im Browser:
                                        # test_mat_bestand_browser (Abschnitt 6)
python tests/test_mat_katalogimport.py  # Katalogimport (Teil B des Katalogs): Export als ZIP und Import (Rundlauf, ohne DEMO, Kennungen,
                                        # Nebenwirkungen, Format 1 und JSON, Kommandozeile, Rechte), Befunde der Durchsicht, ZIP-Sicherheit,
                                        # Kategorie umbenennen, Warnungen bei Kategoriewechsel und verschobenen Kategorien, Import im
                                        # Hintergrund (Auftrag, Übernehmen, SIGKILL, Aufräumen, Plattenplatz), Petzl-Skript (dev → Export →
                                        # Import); im Browser: test_mat_bestand_browser (Abschnitt 7)
python tests/test_mat_bestandsimport.py # Bestandsimport: Lesen (CSV, xlsx, Grenzen), Spalten und Werte (Seriennummer ab 3 Zeichen,
                                        # Daten, Fälligkeit, Pflichtangaben, Sammelzeilen, ohne Seriennummernspalte), Produktabgleich
                                        # (Varianten, Dubletten, Rückruf, DEMO), Probelauf und Übernehmen (Wiederholung, Ordnerspalte,
                                        # Last), Nacharbeit (je Angabe übernehmen, melden, CSV-Rundweg), Rechte, Datenschutz und Frist,
                                        # Migration 12; im Browser: test_mat_bestand_browser (Abschnitt 8)
python tests/test_mat_bestand.py         # Bestand: Ordner, Artikel, Datumsangaben, Stammdaten fest nach der ersten Prüfung (Dienst 409,
                                        # Trigger, Migration 14), Systemnummer, Länge, Teilnummern, Ordnerseite mit dem ganzen Zweig;
                                        # Nummern- und Produktsuche, Suche außerhalb des eigenen Bereichs (Steckbrief, QR, Protokoll,
                                        # keine Bremse, nur Fremdes), Personenzuordnung (einzeln, Sammelaktion, Filter, Lebenslauf)
python tests/test_mat_bestand_browser.py # Bestand im Browser: Ordnerseite mit Gruppen, Nachladen, Auswahl und Verschieben, Kategorie-Filter,
                                        # Artikeldialoge (Stammzeile, Systemnummer, fester Block) – 1280×900 Maus, 360×740 Touch;
                                        # Suche außerhalb des Bereichs (Angebot, Rückfrage, Vorschläge, QR-Seite, Bildgrößen) – 1280×900; Reiter „Freigaben“
                                        # (Rollen, Gültigkeit, „Einzeln“, „Rechte ändern“, befristeter Verwalter, Ordnerbild, 44 px am Finger)
                                        # und Nutzerverwaltung (Material, einziger Materialwart, Häkchen „Prüfer“, Verlauf, Vorgabe) – 1280×900;
                                        # Katalog (Name und Bemerkung, Produktdialog, „Bestandteile bearbeiten“ mit Pfeilen, Nummern der
                                        # Bestandteile, Produktwechsel) und Katalogimport (fragen, hochladen mit Fortschritt, „Datei wird
                                        # abgelegt …“, Fokus, „Übernehmen“, „Bericht ansehen“) – 1280×900; Bestandsimport (Einstieg,
                                        # zu groß, belegt, Bericht, Zuordnung ändern, ohne Seriennummernspalte, Nacharbeit mit Karten,
                                        # Filter und „alle offenen“) – 1280×900, kurz 360×740
python tests/test_mat_freigaben.py      # Freigaben und Rechte: Modulstufe und Rollen (Migration 9 → 10, ohne Stufe wirkt nichts – alle Routen),
                                        # Freigaben erteilen, ändern, entziehen, verlängern, Übernahme-Schutz, Rechte je Person in einer
                                        # Transaktion, Rollen gegen die Schnittstelle (Node), Personensuche, Nutzerverwaltung, Verlauf des Kontos
python tests/test_mat_trennung.py       # Trennung je Gliederung: Migration 7 → 8 → 9, Sicht und requires_folder, Ablauf, nichts aus einer
                                        # fremden Gliederung in irgendeiner Antwort (alle Routen), Kennungen im Inhalt, Heimat, kein Abziehen,
                                        # Prüfsicht, Produktjournal, Dubletten, Journal und Seiten
python tests/test_mat_pruefung.py        # Prüfung: Status, Fälligkeit, „Bald fällig“, Prüfen und Prüfpunkte, Entwurf des Abschlusses (Schema 42),
                                        # Sperren ohne Prüfung, Anhänge, Festschreiben (Protokoll, Prüfsumme, Stempel, Trigger), Berichtigung,
                                        # Unterschrift und Unterschriftsfelder, Urkundennummer im Profil, Kennungen
python tests/test_mat_pruefung_browser.py # Prüfung im Browser: Prüfseite (Angaben, n. z., Speicherstand, Entwurf am Server, Fokus auf „Foto“,
                                        # Festschreiben, Fotobeschreibung) 390 Touch und 1280; Unterschrift-Dialog; Artikelkopf mit fremdem
                                        # Entwurf 320–430 Touch; „Artikel bearbeiten“ nach der ersten Prüfung; „Artikel anlegen“; Leitstelle;
                                        # Mängel, Verlust, Meine PSA (Dialog, Banner, „Weiterlesen“, Häkchen beim Festschreiben, Marke,
                                        # Kasten, Rückruf, Karten mit und ohne Modulstufe, „fremd“, Konto löschen, „Produktmeldungen“);
                                        # „Echtheit prüfen“ (Knopf, ohne Datei, Protokoll, Lebenslauf, fremd, Fehler ohne Toast, ohne Anmeldung);
                                        # Lebensdauer und Aussonderung (Lebensdauerfeld, Nutzung in der Prüfung, Seite „Lebensdauer“,
                                        # Startklasse im Ordner, Filter, Empfehlung mit Marke, Banner und Dialog, Sätze über den Knöpfen)
python tests/test_mat_formular.py        # Prüfformulare: Pool (Auflösung, Zuweisen, Titel/Kopie/Vorlage, Verschieben, Löschen, Trigger,
                                        # Rechte und Routen samt Reiter „Prüfformulare“, katalog_stand), Formular in der Prüfung,
                                        # Journal-Regel des Speicherns, ohne „kritisch“, Untergruppen, optionale Punkte, Prüfpunkt „Länge“,
                                        # Bestandteile in der Prüfung, Migrationen 19 → 20, 37 → 38 (Abbruch, frisch) und 38 → 39
python tests/test_mat_formular_browser.py # Prüfformulare im Browser 1280 Maus/360 Touch: Editor (Gruppen, Ziehen, Menü „⋯“, „optional“,
                                        # Absätze, HTML bleibt Text), automatisches Speichern, „Zuweisen“ ohne aktive Version
python tests/test_mat_formular_gruppen_browser.py # dasselbe, zweite Hälfte: Untergruppen, „n. z.“ je Gruppe, Reiter „Prüfformulare“
                                        # (1280–344 px); Übung mit Untergruppen
python tests/test_mat_antrag.py          # Änderungsanträge: wer beantragt (Rollen, Zuständigkeit E5–E7, vor der ersten Prüfung), Eingaben,
                                        # Bestätigen/Ablehnen/Sammelantrag/Zurückziehen, Bescheid nur mit Recht, alle Felder samt Produkt
                                        # und Systemnummer, Mails und Ordner ohne Materialwart (N5), Artikel/Liste/Journal/Lebenslauf,
                                        # Leser ohne Inhalt, Rückruf und „vormals“ im Sammelprotokoll (SAMMELPROTOKOLL_ABLAGE=datei.pdf
                                        # legt es für st-vera ab), Trigger 15/16/23/24, Migrationen 15–17, 23, 24, 25, 29
                                        # (7 → Ende mit MATERIAL_KOPIE_STAND_7)
python tests/test_mat_antrag_browser.py  # Änderungsanträge im Browser 1280 Maus: Prüfer vor der ersten Prüfung, Bearbeiten und
                                        # Antragsdialog nach der ersten Prüfung (Felder, Produkt mit Folgen, Rückruf-Hinweis, Pflicht-
                                        # begründung), „Offene Änderungsanträge“ in der rechten Spalte, Zurückziehen, Liste mit Blase,
                                        # Rückfragen und Marken, Journal, Ordner ohne Materialwart, Konto löschen; dazu auf der
                                        # Übersicht der Probelauf der Erinnerungsmails und der Kasten „Mailversand“; Export und
                                        # Jahresbericht (Dateien auf Abruf frisch, Seite des Berichts, Datumsfehler am Feld),
                                        # „Fälligkeiten je Ordner“ (zugeklappt, Gliederung ausblenden), die Anleitung in der
                                        # Strömipedia (Willkommen, „i“ an den Überschriften, „Mehr dazu“) und Rückrufe („still“ ohne
                                        # Mailserver, „wieder offen“ nach einem Antrag)
python tests/test_plan_p4_wiki.py           # Plan Phase 4, Paket G (Strömipedia): „Inhalt“ als Schublade (F13), Suchzeile rollt weg
                                             # (F14, gemessene Lage), Abschnitt gleichnamiger Seiten in Listen, Suche, Reitertitel,
                                             # Startseite, Lesemodus und ohne Leserecht (F17), Silbentrennung (F21), Brotkrumen (F22),
                                             # Randhinweis und Wortumbruch der Tabellen (A12); Chromium 360/390 Touch, 1024, 1280
python tests/test_plan_p3_ziele.py          # Plan Phase 3, Paket E: Maus-Ziele ≥ 24 × 24 px gemessen (Klappzeichen, +/⋯, Sortierknöpfe,
                                             # „i“, Datum der Riegenkarten; Layout unverändert, Finger weiter 44 px), Name und Tasten der
                                             # Bilderstapel und Zahlen an den Filtern der Ankerplätze, scope an jeder Kopfzelle (Quellen und Chromium)
python tests/test_plan_p4_rest.py           # Plan Phase 4, Paket I: Zeichen je Zeile vorher/nachher (Riegenkarten, Leitstelle, Profil,
                                             # Album; 1280 Maus, 360 Touch), „Löschen“ der Leistung im „Mehr“ mit Rückfrage, Alt-Texte
                                             # der Albumfotos, Dateiname neuer Uploads ohne 1970-Präfix, deutsche Kartenknöpfe (Chromium)
python tests/test_plan_p5_polish.py         # Plan, Feinschliff: Duplizieren mit Titelzeile „# X (Kopie)“, Medien der Riegenkarten
                                             # „Bild n von m“, Zeichen je Zeile der Materialablage vorher/nachher, „alle auswählen“
                                             # und „Sortieren nach“ in einer Zeile (360 Touch), Leiste der Führung, Übungstext (Chromium)
python tests/test_plan_p5a_reiter.py        # Plan Phase 5a, F1: Reiter und Ansichtsumschalter der Riegenkarten mit aria-selected,
                                             # aria-controls/tabpanel, ein Tab-Stopp, Pfeile/Pos1/Ende mit Umlauf (Chromium, Tastatur)
python tests/test_plan_p5a_wiki.py          # Plan Phase 5a, B2 (Strömipedia ohne Ziehen): „Verschieben“ im „⋯“ der Baumzeile und der
                                             # Seite (Dialog mit Tastatur, Ausgrauen, Position, Fokus danach, eigene Unterseite kein
                                             # Ziel, Übung), Pläne an PUT /api/wiki/reorder je Rolle; Zuschneiden mit Pfeiltasten,
                                             # pointercancel, Ecken 24/44 px gemessen (Chromium 1280 Maus, 360 Touch)
python tests/test_plan_p5a_suche.py         # Plan Phase 5a, F5: Suchausschnitte als Klartext – jede Schreibweise des Editors, echte
                                             # Anleitungsartikel (ZIPs, wenn vorhanden), Alt-Text/Titel/Adresse, Wortgrenzen, beide
                                             # Schnittstellen, Übung; Trefferseite und Vorschläge 1280 Maus, 360 Touch, Lesemodus (Chromium)
python tests/test_plan_p5b_wiki.py          # Plan Phase 5b (Strömipedia, gemeinsame Oberfläche): lange Artikel ohne synchrone Maße
                                             # (Leseaufrufe und Layouts gezählt), Randhinweis und Inhaltsverzeichnis wie vorher,
                                             # Sortierknöpfe mit Namen, aria-sort und Statuszeile, Kontrast mit Deckkraft, Seitenbaum
                                             # ohne Seitwärtsrollen 1024/1280/1920 (Chromium 1280 Maus, 360 Touch, Lesemodus)
python tests/test_plan_p5b_riegen.py        # Plan Phase 5b, Riegenkarten und Ankerplätze: Profilbild 44 × 44 px am Finger (elementFromPoint,
                                             # ohne Nachbarn, 360/1024/844×390 Touch) und Name, Stempel ohne leeren Knopf (Accessibility-
                                             # Baum), Druck h1 → h2, Text 200 % bei 390 px ohne Seitwärtsrollen (auch Mängel), Kontrast der Ergebnis-
                                             # knöpfe und eingefrorenen Zellen mit Deckkraft, Ankerplätze: kurzer Satz, Fokus (Chromium)
python tests/test_plan_p5c_navi.py          # Plan Phase 5c, Navigation: „☰“ nur an Schubladen (Seitenbaum, Ordner/Kategorien), „Inhalt“
                                             # im Artikelkopf und in der Suchzeile (angemeldet, Editor, Lesemodus; Accessibility-Baum),
                                             # kein ✏/🌐 – Schreiber am Telefon an „⋯“ der Suchzeile (344/390 px einzeilig,
                                             # seit Phase 6), Globus gezeichnet mit
                                             # Kontrast ≥ 4,5 : 1 ohne Deckkraft; Ankerplätze 390/360 Touch: Leiste ≤ 158 px, Filter in einer
                                             # rollenden Zeile mit Randhinweis (24 px Schrift), „+ Album“ 44 px unten links; Kategoriefarben
                                             # ohne Rot; Seitenfuß bei 390 px/32 px ohne Überlauf (Chromium)
python tests/test_plan_p5c_riegen.py        # Plan Phase 5c, Riegenkarten: Rot nur im laufenden Lehrgang (Liste, Kopf, Reiter, Plaketten),
                                             # Plakette statt rosa Zeile/Karte, Reiter als Wischzeile bei 360 px (eine Zeile, rollt, aktiver
                                             # im Bild, Semantik aus 5a), Matrix am 1024 × 768 im oberen Drittel, dichte Zellen bei 768 px
                                             # (alle Spalten im Bild, gemerkte Ansicht vor Vorgabe), kein 👍/👎/📎/⬜/✅/❌/✎ mehr, Titel und
                                             # Namen im Linkstil, „zurück“ am Datum, Initialen bei 32 px im Kreis, kein Seitwärtsrollen,
                                             # Voraussetzungsköpfe waagerecht/senkrecht nach Platz, Auswahl hell mit Rand (Kontrast) (Chromium)
python tests/test_plan_p5d_wiki.py          # Plan Phase 5d, Strömipedia/Startseite: Zoom im Leuchtkasten, Kopf mit Wörtern, kein „＋“,
                                             # Umschalter ohne Rot, zweites Gerät, Lesemodus-Inhalt, Startseite ohne Wiki-Kachel
python tests/test_plan_p5d_navi.py          # Plan Phase 5d, navi: Ankerplätze – vier Filter wie die Marke („Übungsgewässer“,
                                             # „Sonstiges“), Liste „… auf der Karte · 1 ohne Position“, Grundlinie Telefon/E-Mail;
                                             # Leitstelle – Rückfrage vor Verwaltung/Leitstelle, Toast mit Gegenstand und
                                             # „Rückgängig“, Pfeiltasten speichern erst beim Verlassen, Testmail in „Einstellungen“;
                                             # „/“ fokussiert die Suche; Toast unten; Riegenkarten – „Nachprüfung“/„NP“, Plakette
                                             # „eingefroren“, „Löschen“ im Leuchtkasten; Anmeldeseite nennt alle Module
python tests/test_plan_p5d_formulare.py     # Plan Phase 5d, Formulare: Petzl-Prüfpunkte des Beispielbestands neutral ohne Anrede
                                             # (F28), Soll/kritisch/Fundstellen unverändert
python tests/test_audit0712_rest.py         # Audit 07.12.2026, alle Module: Reiter der Leitstelle (aria-selected, Tastatur), Bildmaße und
                                             # schmalere Artikelbilder (srcset, ?b=), gzip und CSS ohne Kommentare aus /static,
                                             # Diashow der Anmeldeseite endet (A1, A3, A18, A19, A21)
python tests/test_audit0712_wiki.py         # Audit 07.12.2026, Strömipedia: „Inhalt“ in jeder Breite (A16), Randhinweis (A12), lange
                                             # Links (A22), Links auf Flächen (A9), Bildbeschreibung nach dem Einfügen und Liste der
                                             # Bilder ohne Beschreibung (A17)
python tests/test_plan_p6_tabellen.py       # Phase 6 (Neubewertung 07.12.2026), Materialablage-Listen: Fokusring der App an zehn
                                             # Bausteinen (statisch über alle CSS-Dateien), Sortieren per Tastatur hält den Fokus,
                                             # „Zu prüfen“/Suche/Übersicht als enge Tabelle bei 1280 px, Zahlmarken beim Überfahren,
                                             # Kopfzellen, Lebensdauer-Vorschau mit Randhinweis, Kachelreihenfolge, Leerzustand der
                                             # Suche, Satz und Umbruch (C1, C4, F1, B6, C12, C15, B12, F17, F29, B13, B16; Chromium)
python tests/test_plan_p6_riegen.py        # Phase 6 (Neubewertung 07.12.2026), Riegenkarten: Tastaturfokus der Matrix nie unter der
                                            # Namensspalte, dichte Zellen nach Messung (alle Leistungen im Bild), Listenzelle einzeilig,
                                            # Nebenzeile 14 px, Knopfzeile der Dialoge klebt, Lehrgangskarten ohne Etiketten, Pflicht am
                                            # Titel, Leerzustand der Suche, „zurückgenommen“, Großansicht mit Namen, Satz und Umbruch
python tests/test_plan_p6_editor.py         # Plan Phase 6, Strömipedia-Editor: Esc verlässt den Text (B1), Fokus am Umschalter (B15),
                                             # Rückfragen als Dialog (F11), Rundknopf im Editor (B11/C15), Bildbeschreibung in der Liste
                                             # (Zusatz 1), eine h1 je Seite (Zusatz 2, A13)
python tests/test_plan_p6_lesen.py          # Plan Phase 6, Strömipedia lesen: Rot auf Grau (C5/B8), aria-current im Seitenbaum (C6), Menü „Mehr“
                                            # in Gruppen (F7), gelber Text (Zusatz 3), Ansage der Vorschläge (C10), Lesemodus-Hinweis (F23),
                                            # Callout-Farben aus Tokens (C16), public.html entfernt (C17)
python tests/test_plan_p6_navi.py          # Phase 6, navi: aria-current in Navigation und Reitern, Leiste der Ankerplätze zugeklappt inert,
                                           # Filter neben der Leiste, Startseite am Telefon, Leitstelle („Konto“, „kein Zugriff“), Menüfarbe, Mausziele, Fuß, Info, HSTS
python tests/test_plan_p6_stil.py          # Phase 6, stil: ein Auswahlstil für Umschalter und Filter-Kästen (Rand, „✓“, fett) in allen Modulen,
                                           # Statusfarbe nur als Rand, Auswahl + Fokus, 1280 px Maus und 360 px Touch (F16)
python tests/test_plan_p6_kopf.py           # Plan Phase 6, Strömipedia: Artikelkopf am Telefon (F24) – eine Leiste vor dem Titel, Menü „⋯“ der
                                             # Suchzeile mit „Bearbeiten“ und „Kommentieren“, Schreiber an „⋯“, Tastaturfokus, Sprungziele, Übung
python tests/test_plan_p6_folge.py          # Phase 6, Folgerunde: „(Pflicht)“ statt Sternchen, Knopfzeile klebt in jedem Dialog auch mit der Maus
                                            # (1280 × 720 in allen Modulen), Bild zur Kartenmarke, Schreibfläche des Editors benannt, Auswahlstil
                                            # in Freigaben und Editor-Leisten, „Konto“ statt „Nutzer“
python tests/test_plan_p6_folge2.py         # Phase 6, zweite Folgerunde: „(Pflicht)“ an jedem Pflichtfeld, „Angemeldete“ statt „Nutzer“, langer
                                            # Speicherstand im Editorkopf (1024–1920 px Maus, 1024/1180 Finger), Tablet quer (Seitenbaum 44 px,
                                            # Leitstelle ohne Bildlauf), Menüs über der Leiste der Einführung (360 × 780, 390 × 844, Übung)
python tests/test_ux_gg_grundlage.py        # UI/UX-Audit 11.12.2026, Grundlage Gestaltung (Browser, Maus und Finger): Fokusring je Modul,
                                            # Kästchen 24 px, Trefferflächen, z-Skala, Radius, Symbole, Randhinweis, Farben, gesperrte
                                            # Felder, Zwischentitel, „hierher ziehen“, Anmeldeseite, „wirkt nicht“ in der Leitstelle
python tests/test_ux_gg_nachbesserung.py   # GG, Nachbesserung: Fokusring auf der Karte der Ankerplätze, Name des Schlosses im
                                            # Barrierefreiheitsbaum, Trefferflächen in umbrechenden Editor-Leisten und .listenkarte
python tests/test_ux_gg_favicon.py          # Favicon aus der Vorlage des App-Symbols: Verweise, 16/32/48, ICO, dev, Hinweisseite, Worker-Stand
python tests/test_plan0812_p1.py            # Maßnahmenplan 08.12.2026, Phase 1 „Sicherheitszustände“ (statisch): Status-Tokens und ihre Kontraste,
                                            # Links/h1 Anthrazit, Banner „NEU“ rot mit Verbotszeichen, Lebensdauerbalken, ✓/✗ am Namen, Matrix, s-*-Klassen
python tests/test_dunkelmodus_entfernt.py   # Dunkelmodus entfernt: kein light-dark()/color-scheme, kein Kopfskript, kein Profil „Darstellung“;
                                            # Kontraste der Tokens im hellen Schema, Produktmeldungen und Fortschritt über die Status-Tokens
python tests/test_ux_p1_wiki.py             # UI/UX-Audit, Paket P1, Strömipedia (Browser): Kommentar-Aktionen am Finger ohne Überlappung
                                            # und „Erledigt“ mit „Rückgängig“ (L3-01), „Verwerfen“ einer neuen Seite mit Rückfrage, 280 px im
                                            # Menü „⋯“ (WI-02), Speicherstand als Zeichen bis 420 px und Toast bei „Nicht gespeichert“
                                            # (WI-03), Kontextleiste an der Zelle bzw. unten angedockt, Zelle markiert (WI-01)
python tests/test_ux_p1_riegen.py           # UI/UX-Audit, Paket P1, Riegenkarten (Browser): Rollstand und Gegenstück beim Neuzeichnen
                                            # (L4-01), Foto nach Löschen im Leuchtkasten wird hochgeladen, kein leerer PUT (L4-G01), Tab
                                            # verlässt den Editor „Beschreibung“ (L4-03); 360 px Touch und 1280 px Maus
python tests/test_ux_p1n_riegen.py          # UI/UX-Audit, P1-Nachtrag Frage 8a, Riegenkarten (Browser): „Prüfungsleistung anlegen/bearbeiten“
                                            # (Lehrgang und Katalog) – Esc, „Abbrechen“, Zurück fragen nur bei Änderungen „Änderungen verwerfen?“,
                                            # „Weiter bearbeiten“ mit Fokus zurück, „Verwerfen“ ohne Speichern; Esc in Folge; 360 px Touch, 1280 px Maus;
                                            # 717 × 512: „Abbrechen“ trifft auch, wenn die Beschreibung hinter der Knopfzeile liegt; Folgetext der
                                            # Rückfrage, Esc im Kriterium nimmt zurück, keine Rückfrage während des Speicherns (Nachbesserung P1N)
python tests/test_ux_p1_material.py         # UI/UX-Audit, Paket P1, Materialablage und Einführung (Browser): „Lösen“ sofort mit Toast samt
                                            # Name und „Rückgängig“, Sammelaktion mit Rückfrage (L2-05); Hinweis „Profil › Einführungen“ nach
                                            # „Übung unterbrechen“, einmal (EF-08)
python tests/test_plan0812_p3.py            # Phase 3 „Lebensdauer und Fälligkeit“: „Als Nächstes zu prüfen“ gesperrt › überfällig › Lebensdauer
                                            # › bald fällig › neu, „66 % verbraucht“ mit Balken (Farbe wie die Artikelansicht), Artikelkopf, Startseite
                                            # (gesperrt zuerst, Eingangsprüfungen mit Fortschritt); Browser 1280/390 px
python tests/test_mat_pflege.py         # Pflege auf dev: material dev-zuruecksetzen (Sperren – dev-Kennung, BASE_URL als Positivliste,
                                        # Schalter –, --trocken, Sicherung 0700/0600, vollständig, Schema wie neu, übrige Module
                                        # byteidentisch, Scheitern, SIGTERM/SIGHUP/SIGKILL, laufender Katalogimport) und
                                        # dev-bestand-leeren (nur der Bestand weg, Katalog/Formulare/Konten/übrige Module/Schema
                                        # unverändert, Medien in der Sicherung, Trigger wieder da, Neustart, Beispielbestand erneut);
                                        # Aufräumen (Schema 37: frisch, 36 → 37 mit Werten in allen elf Spalten, SQLite < 3.35,
                                        # Schnittstelle je Rolle, alte Wege wie unbekannte); Reste im Code: test_regeln_quelltext
python tests/test_einfuehrung.py         # Einführung je Modul: Übungssperre (jede /api/-Regel × Methode), Merker, Angebot je Rolle,
                                        # Übungsseiten ohne echte Daten, Seiten ohne Übungszweig (jede Seitenregel), engere CSP, Abmelden,
                                        # Profil „Einführungen“, Übungsdateien gegen TEILE (statisch); Materialablage: test_mat_oberflaeche
python tests/test_einfuehrung_browser.py # Einführung im Browser (Chromium, sonst „übersprungen“): Gerüst-Übung von Strömipedia,
                                        # Ankerplätzen und Riegenkarten bis „Geschafft“, Esc, Blase im Dialog, kein /api/ und /media/ im
                                        # Übungsmodus, Übungsablage, ohne Referer (CSP), Abmelden aus der Übung, Strg-Klick;
                                        # Materialablage (Willkommen, Angebot, Durchläufe): test_mat_oberflaeche_uebung_browser
python tests/test_einfuehrung_wiki.py   # Übungen der Strömipedia: drei Teile bei 1280/360, Router mit Kennung, Export als Hinweis (Menü
                                        # frei), echte Seite nicht in der Übung, wiki_*-Tabellen unverändert
python tests/test_einfuehrung_karte.py  # Übungen der Ankerplätze: beide Teile bei 1280/360, echtes Album nicht in der Übung, Datenbank
                                        # und Medienordner unverändert
python tests/test_einfuehrung_riegen.py # Übungen der Riegenkarten: drei Teile bei 1280/360, echter Lehrgang nicht in der Übung, Druck →
                                        # Toast, Stoppuhr-Reste, pruef_*-Tabellen unverändert
python tests/test_mat_pflege_beispielbestand.py  # Beispielbestand: Katalog unverändert bis auf DEMO-Formulare (nicht im Export), Struktur,
                                                # Geschichte über zwei Jahre, alle Zustände, Protokolle, DEMO-Kennzeichnung, Konten, Petzl- und
                                                # Platzhalter-Formulare, abgebrochener Lauf, Sperre (BASE_URL, dev-Kennung), Grenze der Demodaten
                                                # beim Verschieben, Typ nach Kategorienamen, Mangelpunkte, Uhr, vorhandene Konten, „Neue Version“
                                                # bleibt DEMO, übrige Module/Einstellungen/vorhandene Konten unverändert, Artikelzahl (Schalter,
                                                # Frage am Terminal, Vorgabe)
python tests/test_ux_gv_feld.py           # UI/UX-Audit GV: Fehlerantworten nennen das Feld („feld“) – Materialablage, Bildformular,
                                        # Einstellungen, Profil, Kontoanfrage
python tests/test_ux_gv_kopf_browser.py   # UI/UX-Audit GV: Kopfleiste (ein Zurück nach „Mehr“, Pfeiltasten, Tipp daneben schließt nur,
                                        # Trenner), „Zum Inhalt“ unter der Kopfleiste und im Hauptinhalt
python tests/test_ux_gv_fokus_browser.py  # UI/UX-Audit GV: Fokus nach dem Neuzeichnen und nach Rückfragen, Dialoge beginnen oben,
                                        # Rückfrage „… löschen?“, Schubladen (Esc, Zurück), Toast weicht dem Ziel aus
python tests/test_ux_gv_felder_browser.py # UI/UX-Audit GV: Fehler am Feld aus der Antwort, Platzhalter-Kurzform, Leerzustände, klebende
                                        # Knopfzeile im Dialog
python scripts/material_beispielbestand.py --beispielbestand  # DEMO-Bestand und DEMO-Konten aus dem vorhandenen Katalog, nur Materialablage (nur dev/localhost,
                                                              # siehe „Beispielbestand (nur dev)“; die Passwörter stehen nur in der Ausgabe;
                                                              # ohne --artikel N fragt es am Terminal nach der Zahl, sonst Vorgabe 800)
flask --app "app:create_app()" material import-catalog katalog.json --trocken   # Katalogdatei prüfen (JSON oder ZIP)
flask --app "app:create_app()" material export-catalog katalog.zip              # Katalog ohne DEMO als ZIP (Format 3)
```

Die JavaScript-Bibliotheken liegen im Arbeitsbaum unter `app/static/vendor/` und werden im Docker-Build noch einmal frisch geladen und gegen `vendor.sha256` geprüft.

WeasyPrint (Protokolle der Materialablage) braucht außerhalb von Docker die Systembibliotheken Pango und HarfBuzz – unter Debian/Ubuntu `sudo apt install libpango-1.0-0 libpangoft2-1.0-0 fonts-dejavu-core` (dazu `libharfbuzz-subset0` ab Debian 12 bzw. Ubuntu 24.04 – älteren Systemen fehlt das Paket, WeasyPrint läuft dann ohne), unter macOS `brew install pango`.

`tests/rundlauf.html` prüft die zentrale Invariante des Editors – Markdown öffnen und speichern darf kein Byte ändern – über einen Korpus aus 67 Fällen. Ein zweiter Abschnitt prüft den Rückgängig-Verlauf (ein Strg+Z direkt nach dem Laden darf am Dokument nichts ändern, eigene Änderungen müssen weiterhin rückgängig zu machen sein), gesetzte Leerzeilen, das Auflösen unvollständiger Abschnitte und die Grenzen des Renderers: Aufgabenlisten behalten ihr Kästchen, Formulare und Stilblöcke aus dem Seitentext kommen nicht durch. Ein dritter Abschnitt prüft die zusammengefassten Zellen: dass ein Zug über mehrere Zellen überhaupt eine Zellauswahl ergibt (das Bündel von Toast UI ist an dieser Stelle fehlerhaft übersetzt und wird geflickt), dass Verbinden und Teilen die erwartete Schreibweise ergeben und dass die Leseansicht daraus `colspan` und `rowspan` macht – mit Gegenproben, die ohne die Reparatur beziehungsweise ohne die Nachbearbeitung fehlschlagen müssen. Die Datei lädt die Projektskripte über relative Pfade; ein Doppelklick genügt, ein Server ist nicht nötig.

`tests/gleichstand.html` hält Leseansicht und Editor nebeneinander und misst für 18 Bausteine Schriftgröße, Schnitt, Farbe, Auszeichnung, Ausrichtung und den linken Textanfang – die Probe darauf, dass der Editor zeigt, was der Artikel später zeigt.

`tests/nachgeholtes_speichern.html` prüft, dass das automatische Speichern niemals die falsche Seite trifft: Ein Speichervorgang, der seinen eigenen Editor überlebt, weil die Anfrage hängt und man inzwischen die Seite gewechselt hat, darf den Text der neuen Seite nicht unter der Kennung der alten ablegen. Die Datei fährt das Wiki mit einem nachgestellten Server hoch, der jede Schreibanfrage so lange festhält, bis der Test sie freigibt – der Ablauf hängt damit an keiner Laufzeit. Auch hier genügt ein Doppelklick.

`tests/live_mitlesen.html` prüft das Mitlesen: Sobald jemand anderes schreibt, meldet sich der Leser alle 4 statt alle 15 Sekunden, holt jede neue Fassung und zeichnet den Artikel nach – der oberste sichtbare Absatz bleibt dabei auf ±2 px an seiner Stelle, auch wenn oberhalb ein Absatz eingefügt wurde; unter einer Textauswahl wird nicht gezeichnet, und nach dem Weggang des Schreibers kommt der letzte Stand noch an, danach gilt wieder der lange Takt. Der Lauf dauert rund eine halbe Minute, weil die echten Takte gelten.

`tests/baustein_editor.html` prüft den HTML-Baustein in beiden Ansichten: Im Artikel entsteht aus der Bild-Schreibweise ein gesandboxter Rahmen mit den Maßen aus der Adresse, kein rohes `<iframe>` und keine fremde Adresse kommt durch. Im Editor steckt er in einer Hülle mit Griff, bekommt dasselbe Menü wie ein Bild und wird an drei Griffen gezogen; geprüft wird jeweils, was der Editor danach an den Server schickt (`#w=…&h=…`), und dass die Zuordnung zu einem Bild daneben stimmt. Der Server ist eine Attrappe, ein Doppelklick genügt.

## Oberflächenbausteine und Zustände (UI/UX-Audit GV, 11.12.2026)

Gemeinsames Verhalten liegt in `app/static/js/common.js` (Objekt `S`) und `app/static/js/texte.js` (`S.texte`); die
Module bauen darauf auf, statt es je Seite nachzubauen. Was hier steht, gilt für neue Ansichten.

**Bausteine**

| Baustein | Wofür | Hinweise |
|---|---|---|
| `S.dialog(html, aufbau)`, `S.dialogFokus(dlg, erstes)` | Dialog öffnen, Fokus setzen | Jeder Inhaltswechsel beginnt oben (`scrollTop = 0`, auch im Folgedialog desselben `#dlg`). Fokus am Finger auf den Titel, mit der Maus auf `erstes` bzw. das erste Bedienelement, ein Feld mit `autofocus` geht vor; nie mit Rollen. Die klebende Knopfzeile wird gemessen (`--dlg-fuss`), `scroll-padding-bottom` hält sie frei. |
| `S.confirm({ was, tun, folge, html, ok, nein, endgueltig, fokus })` | Rückfrage | Titel nach `S.texte.frage(was, tun)`: „Konto „Name“ löschen?“; darunter `folge` als Satz (oder `html`), Knopf nach dem Verb („Löschen“). Kein Bestätigungswort, kein Nullposten (zählen mit `S.texte.anzahl(n, eins, viele)`, das bei 0 nichts liefert). Beim Öffnen steht der Fokus auf „Abbrechen“ (am Finger wie mit der Tastatur, ohne Rollen, auch wenn die Rückfrage höher ist als das Fenster) – anders als im Dialog, wo am Finger der Titel ihn bekommt. Was erst nachgeladen wird (Folgen eines Löschens), kommt in einen Platz im `html` nach; die Rückfrage öffnet sofort. Fokus danach am Auslöser bzw. am Knopf seines Menüs. Die Textform `confirm("…?")` bleibt gültig. |
| `S.feldFehler(feld, text)`, `S.feldOk(feld)` | Fehler am Feld | Einziger Fehlerstil: `aria-invalid` plus Meldung `#<id>-fehler` unter dem Feld (`aria-describedby`), Fokus ins Feld; die Meldung rollt ins Bild. |
| `S.fehlschlag(knopf, fehler, bereich)` | Antwort des Servers zeigen | Nennt die Antwort `feld` (siehe unten), sucht es in `bereich` über `data-feld="<schlüssel>"` bzw. `name`, öffnet einen zugeklappten Abschnitt und meldet dort; sonst Toast. Entsperrt `knopf`. |
| `S.toast(text, fehler, opt)` | Kurze Rückmeldung | Liegt nie auf dem fokussierten Element bzw. `opt.ziel` und weicht aus, solange sie steht (neu gemessen bei Fokuswechsel, Fenstergröße und am Ende jeder Bewegung – eine hereinfahrende Leiste). Für Hinweise, die zu einer Stelle gehören, den Leerzustand oder das Feld nehmen, nicht den Toast. |
| `S.schublade(el, { klasse, knoepfe, schliessen, gilt, inert, fokus })` | Schublade, Seitenleiste | Zurück und Esc schließen (Esc nicht, solange ein modaler Dialog darüber liegt), der Fokus geht an den Auslöser zurück (sonst an `knoepfe`), zugeklappt `inert`. Seitenbaum der Strömipedia, Albumleiste der Ankerplätze. |
| `S.fokusNachRender(schluessel, { ersatz, bereich })`, `S.fokusFrei()` | Fokus nach dem Neuzeichnen | Den Rest erledigt der Fokuswächter: Verschwindet das fokussierte Element, bekommt sein Gegenstück den Fokus (Kennung, `data-*`, `name`, Text), sonst die Überschrift des Bereichs, nie BODY; gerollt wird nicht. Wer danach ein eigenes Ziel setzt, fragt `S.fokusFrei()` statt `activeElement === document.body` (frei heißt: BODY oder nur vom Wächter ersatzweise gesetzt). Eigene Merkmale, die nicht zum Wiederfinden taugen, gehören in `MERK_OHNE`; `data-fokus-ersatz` macht ein Element zur Ersatzüberschrift. |
| Platzhalter-Kurzform | Suchfelder, schmale Felder | `data-kurz="Kürzer|Am kürzesten"` (oder `data-platzhalter-kurz`) am Feld: Es zeigt die längste Fassung, die passt; den vollen Text tragen `aria-label`/`title`. Auswahllisten: `option[data-kurz]`. Ein Platzhalter ist nie die Erklärung – die gehört als Hilfetext unter das Feld. |
| `data-kleb-oben`, `--kleb-oben` | Klebende Leisten | Eine Leiste, die unter der Kopfleiste klebt, trägt `data-kleb-oben`; ihre Höhe kommt als `--kleb-leiste` in `--kleb-oben` (Kopfleiste + Leiste). `html { scroll-padding-top }` hält den Platz für Sprung- und Fokusziele frei („Zum Inhalt“, Anker). Module mit eigener Regel (Materialablage, Strömipedia) bleiben genauer. |
| `S.texte` | Wörterbuch | `anlegen`, `loeschen`, `abbrechen`, `verwerfen`, `speichern`, `schliessen`, `weiterBearbeiten`, `frage(was, tun)`, `anzahl(n, eins, viele)` – für Knöpfe und Rückfragen, damit dasselbe überall gleich heißt. |

Kopfleiste: „Mehr“ und das Profilmenü bedienen sich mit ↑/↓/Pos1/Ende (die Seite rollt nicht), ein Tipp neben ein offenes
Menü schließt es nur (der Klick darunter wird geschluckt – auch für `details.menue` und die schwebenden Menüs), Navigation
aus dem Menü braucht danach nur ein Zurück. „Zum Inhalt“ landet am Anfang des Hauptinhalts, auch wenn eine Seitenleiste davor
steht.

**Fehler am Feld in der Schnittstelle:** Eine Fehlerantwort (400, 409, 413, 422) kann neben `error` das Feld nennen:
`{"error": "…", "feld": "<schlüssel>"}` – der Schlüssel, unter dem der Wert in der Anfrage stand (`name`, `norm`,
`title`, `gliederung`, `password`, ein Schlüssel der Einstellungen …). Server: `material.services.Abgelehnt(meldung,
code, feld=…)` (und `services.text(…, feld=…)`, `services.ganzzahl`/`dezimal(…, feld=…)`),
`auth.feldfehler(meldung, feld)`, `einstellungen.Feldfehler`, im Bildformular `feld=` am Fehler (auch `lat`/`lon` der
Position). Ohne `feld` bleibt alles wie bisher; Clients, die es nicht kennen, übergehen es.

**Zustandskatalog** – jeder Zustand mit einem Baustein und dem Wortmuster „Was ist passiert – was tun“ (erst der Kernsatz,
dann der nächste Schritt; kein Nullposten, kein „Fehler:“ davor):

| Zustand | Baustein | Muster |
|---|---|---|
| leer | `.leerzustand` mit `<strong>` (Kernsatz) und Text (Handlung) | „Gerade ist nichts zu erledigen. Neue Aufgaben aus den Modulen erscheinen hier von selbst.“ – „Du hast noch keine Freigabe im Bestand. Der Materialwart deiner Gliederung vergibt sie.“ |
| lädt | `.help` bzw. `.mat-laedt` an der Stelle, an der der Inhalt erscheinen wird | „Wird geladen …“ |
| Fehler | am Feld: `S.feldFehler`/`S.fehlschlag`; ohne Feld: Toast mit Fehlerfarbe; Seite nicht ladbar: Hinweiskasten mit „Neu laden“ | „Bitte einen Namen angeben.“ – „Keine Verbindung zum Server. Neu laden“ |
| Erfolg | `S.toast` (kurz, ohne Fokus) bzw. der neue Zustand selbst; bei einem Formular, das verschwindet, die Meldung mit Fokus | „Konto gelöscht“ – „Anfrage gesendet. Du bekommst eine Mail, sobald …“ |
| kein Zugriff | Fehlerseite bzw. Hinweiskasten mit dem Satz des Servers (`auth.KEIN_ZUGANG`) und einem Weg zurück; was die Stufe nicht erlaubt, ist gar nicht erst zu sehen | „Für dein Konto ist noch kein Bereich freigeschaltet. Bitte wende dich an die Plattform-Verwaltung.“ |


## Aufbau

```
app/
  __init__.py      App-Factory, Seiten-Routen, Weiterleitung der alten Adressen, Medienauslieferung, CSRF-Schutz, Security-Header
  statisch.py      Statische Dateien: Stempel ?v=<Prüfsumme> an url_for, ein Jahr im Browser mit aktuellem Stempel; Text gepackt (gzip), eigenes CSS ohne Kommentare; fehlende Medientypen
  module.py        Sichtbare Modulnamen, Beschreibungen und Seitenadressen (NAME, BESCHREIBUNG, PFAD), alte Adressen (ALT, UMLAUT)
                   und ihr Ziel
  start.py         Startseite über alle Module: GET /api/start (Zu erledigen, Kacheln, Zuletzt besucht, Neu und geändert,
                   Abschnitte), POST /api/start/besuch, Merker in mat_meta (ziel_merken aus den Routen, konto_vergessen),
                   fehler_vorschlaege für „Seite nicht gefunden“
  auth.py          Login, Registrierung, Reset, Profil (Session-Cookie, Werkzeug-Hashes)
  api_albums.py    Alben, Bilder, Kartendaten
  api_wiki.py      Seiten, Versionen, Suche, Freigaben, Kommentare, API des Lesemodus, Datei-Upload, Export, Import (Route)
  wiki_import.py   Wiki-Import aus einem ZIP (Prüfung, Baum, Anhänge, Verweise, eine Transaktion)
  api_admin.py     Nutzerverwaltung
  api_pruefungen.py  Prüfungen: Lehrgänge, Teilnehmende, Voraussetzungen, Leistungen, Kataloge, Versuche, Medien, Mängel, Import, Rechte
  pruefungen_import.py  Excel-Teilnehmerlisten lesen (Kopfzeile finden, Spalten zuordnen, ja/nein deuten) – ohne Flask
  images.py        EXIF (GPS, Höhe, Zeit), Ausrichtung, Thumbnails, HEIC, Videos nach H.264; Fassungen bei Bedarf
                   (Diashow, 400 px, WebP großer Artikel-PNGs), Bildmaße der Artikelbilder
  medienpflege.py  Nach dem Start im Hintergrund: Bestandsvideos wandeln, verwaiste Artikeldateien und WebP-Fassungen aufräumen (eine Sperre, ein Arbeiter)
  db.py            SQLite-Schema, Migrationen, Transaktionsklammer
  material/        Materialablage, eigenständig: models.py (Tabellen mat_*, Schemaversion in mat_meta),
                   routes.py (Seiten /materialablage…, /m/<token>, Schnittstelle /api/material…, Medien),
                   routes_export.py, routes_katalog.py, routes_rueckruf.py (Export, Katalogaustausch, Rückrufe),
                   routes_freigaben.py, routes_global.py, routes_zuordnung.py (Freigaben, globale Suche, Zuordnung),
                   cli.py (flask material import-catalog, export-catalog), services/ (rechte, katalog, bestand,
                   status, interval, search, nummern, qr, journal, importer, katalog_export, pruefung,
                   durchgang, anhang, protokoll (Festschreiben, Ablage, Prüfseite), pdf (WeasyPrint), stempel
                   (Prüfsumme), unterschrift, ueberblick, export, lebenslauf, beschriftung, rueckruf, meldung,
                   freigaben, globalsuche, globalprotokoll (Protokoll der globalen Suchen), medien (Rechte je Datei),
                   zuordnung, loeschung (Löschkonzept), psa (Meine PSA), mangel (Mangelmeldung), antrag
                   (Änderungsanträge an festen Stammdaten), stueckliste (Bestandteil-Liste eines Produkts),
                   teilnummern (Seriennummern der Bestandteile)),
                   routes_psa.py, routes_antrag.py,
                   templates/ (pdf/: Vorlagen der Protokolle und des Lebenslaufs), static/ (material.js, .css,
                   unterschrift.js für das Signatur-Pad, pruefen.js für die Prüfseite, freigaben.js für den Reiter
                   „Freigaben“, global.js für die globale Suche, profil_psa.js für „Meine PSA“ im Profil)
  mailer.py        SMTP-Versand (ohne SMTP_HOST landet die Mail im Log)
  templates/       Jinja-Seiten; _makros.html mit dem Makro „info“ (dasselbe „i“ wie S.info, für Vorlagen)
  static/css/      app.css – ein Blatt für alle Ansichten; pruefungen.css nur für den Prüfungsbereich
  static/fonts/    DLRG Univers als WOFF2 (Regular, Kursiv, Fett)
  static/img/      Favicon, optional die DLRG-Wortmarke
  static/vendor/   Leaflet, markercluster, marked, DOMPurify, Toast UI, signature_pad (im Docker-Build geladen)
  static/js/       common.js       gemeinsame Helfer (api, esc, dialog, toast, Datum, info – das „i“ hinter einem Begriff;
                                   seit UI/UX vor dem Merge: Zurück schließt Overlays (overlayVerlauf, dialogVerlauf,
                                   klassenVerlauf), Fehler am Feld (feldFehler, fehlschlag), ein Menübaustein (menue,
                                   menueSchwebend), confirm mit { endgueltig: false }, plural, rollen, Bedienzeichen ✕ ↑ ↓;
                                   seit dem Gerätetest 01.11.2026: Zurück und Esc schließen auch Menüs, schubladeZustand
                                   (zugeklappt inert), toast als gemeinsame Rückmeldung, html.tastatur auch auf Android,
                                   „Passwort anzeigen“ über data-pw-zeigen; seit dem UI/UX-Audit GV, 11.12.2026: Fokuswächter
                                   und fokusNachRender/fokusFrei, dialogFokus, confirm({ was, folge }), schublade, Feld aus der
                                   Fehlerantwort, Platzhalter-Kurzform, --kleb-oben – siehe „Oberflächenbausteine und Zustände“)
                   texte.js        Wörterbuch der Oberfläche (S.texte: Knopfwörter, frage, anzahl), vor common.js geladen
                   markdown.js     Renderer: Callouts, Spalten, Boxen, Videos, TOC, Auszeichnungen, Tabellenrand; Artikelsuche (Suchzeile),
                                   „Inhalt“-Schublade und Titel gleichnamiger Seiten für wiki.js und public.js
                   editor-format.js  Markdown <-> Editorformat (reine Funktionen, trägt den Rundlauf)
                   editor-layout.js  Darstellung der Abschnitte im Editor (ProseMirror-Dekorationen)
                   editor-verlauf.js Rückgängig-Verlauf: Laden gehört nicht hinein
                   editor-laden.js Toast UI Editor erst bei Bedarf laden (Strömipedia, Riegenkarten)
                   wiki.js         Editor, Seitenbaum, Kommentare, Teilen, Verlauf
                   public.js       Lesemodus (Konten ohne Stufe im Wiki; bis 01.11.2026 auch das öffentliche Wiki)
                   start.js        Startseite über alle Module (Kacheln, Listen, Karten der Strömipedia)
                   map.js          Karte, Alben, Upload, Lokalisieren, Bild-Detail
                   pruefungen.js   Lehrgänge, Voraussetzungen, Bewertungsmatrix, Stoppuhr, Mängel, Excel-Import
                   admin.js (mit admin_globalsuche.js), auth.js, profile.js
tests/
  test_smoke.py    Rauch-, Härtungs- und Befundtest über die API (der Befundtest stellt die Fixes der Sicherheitsprüfung nach)
  test_wiki_lesemodus.py  Lesemodus des Wikis: Konto ohne Stufe im Wiki gegen jede Wiki-Route der url_map
  test_module_kleinigkeiten.py  Kleinigkeiten aus dem Artikel-Nachzug: Ankersprung (node), Herzschlag, Ersteller und
                   Bearbeiter nur mit Stufe, Leistungsdialog eingefroren, „Bild bearbeiten“ ohne Rundung, Texte
  test_module_startseite.py  Startseite: Route und Navigation, Rechte je Rolle, Zahlen der Materialablage wie die Übersicht,
                   Zuletzt besucht, „neu seit dem letzten Besuch“, Abschnitte als Karten, Suchfeld, Zu erledigen,
                   Beschreibungen, Seite nicht gefunden
  test_ux_gl_*_browser.py  UI/UX-Audit GL (Layout, Rückweg, Druck, Großansicht) in Chromium; Hilfe ux_gl_hilfe.py
  test_start_browser.py  Startseite und 404 in Chromium: Reihenfolge, Kacheln/kompakte Module bündig in einer Reihe, „…“, Tippflächen
  test_plan_p3_ziele.py  Maus-Ziele ≥ 24 px, Name und Tasten der Bilderstapel, scope an Kopfzellen (Audit A4–A6)
  test_plan_p4_wiki.py  Strömipedia: „Inhalt“-Schublade, Suchzeile rollt weg, gleichnamige Seiten, Tabellen, Brotkrumen (F13–F22, A12)
  test_plan_p3_profilmenue.py  Profilmenü der Kopfleiste (statisch und Chromium): Öffnen/Schließen, Abmelden, „Mehr“, 44 px
  test_plan_p4_rest.py  Zeilenlänge, „Löschen“ der Leistung im „Mehr“, Alt-Texte, 1970-Präfix, deutsche Kartenknöpfe (F15, F16, A10, A14)
  test_pruefungen_tn_bild_gross.py  Profilbild der Teilnehmenden groß: große Fassung, Leuchtkasten, „je TN“ 200 px
  test_plan_p5_polish.py  Feinschliff: Kopie mit Titelzeile, Medien-Namen, Führung (Zeilenbreite und Zeile über den Karten der Materialablage: test_mat_oberflaeche_listen_browser)
  test_plan_p5a_reiter.py  Riegenkarten: Reiter und Ansichtsumschalter mit aria-selected, tabpanel und Pfeiltasten (F1)
  test_plan_p5a_wiki.py  Strömipedia ohne Ziehen: „Verschieben“ als Dialog, Zuschneiden mit Tasten, Eckenflächen (Audit B2)
  test_plan_p5a_suche.py  Suchausschnitte der Strömipedia als Klartext ohne Markdown (F5): Klartext, Ausschnitt, Schnittstellen, Browser
  test_plan_p5b_wiki.py  Strömipedia: lange Artikel ohne erzwungene Layouts, Sortierknöpfe, Kontrast, Seitenbaum (B4, B5, B6, B9)
  test_plan_p5b_riegen.py  Riegenkarten/Ankerplätze: Profilbild 44 px am Finger, Stempel, Druck-h2, Text 200 %, Ergebnisknöpfe, Leistenansage
  test_plan_p5c_navi.py  „☰“ nur an Schubladen, „Inhalt“, Schreiber und Globus ohne Emoji, Ankerplätze-Leiste am Telefon, Kategoriefarben, Fuß (F10, F11, F42, F43, B11)
  test_plan_p5c_riegen.py  Riegenkarten: Rot nur im laufenden Lehrgang, Wischzeile, Tablet quer/hochkant, ✓/✗ statt Emoji, Linkstil, Initialen, Köpfe
  test_plan_p5d_wiki.py  Leuchtkasten-Zoom, Artikelkopf mit Wörtern, Symbol, Umschalter, zweites Gerät, Lesemodus, Übersicht, Startseite (F17–F20, F39, F48–F52, F59)
  test_plan_p5d_navi.py  Ankerplätze-Filter und Zahlen, Leitstelle (Rückfrage, Rückgängig, Tastatur, Testmail), Toast unten, „/“, Riegenkarten-Begriffe und Plakette (F7, F15, F26, F27, F44, F47, F57, F60, F61)
  test_plan_p5d_formulare.py  Beispielbestand: Petzl-Prüfpunkte als Frage ohne Anrede, Struktur gleich, Herstellerwortlaut im Feld „wortlaut“
  test_audit0712_rest.py  Leitstelle-Reiter, width/height an Bildern, schmalere Fassungen der Artikelbilder, /static gepackt und CSS ohne Kommentare (CSSOM gleich), Diashow der Anmeldeseite (A1, A3, A18, A19, A21)
  test_audit0712_wiki.py  Inhaltsverzeichnis in jeder Breite, Randhinweis, lange Links, Links auf Flächen, Bildbeschreibung und Liste (A16, A12, A22, A9, A17)
  test_plan_p6_tabellen.py  Fokusring: kein gelber Ring in einer CSS-Datei, Lehrgang und Import der Strömipedia (C1; die Listen der Materialablage: test_mat_oberflaeche_listen_browser)
  test_plan_p6_riegen.py   Phase 6: Matrix (Fokus, dichte Zellen), Listenzelle, Dialoge, Lehrgangskarten, Kleinigkeiten der Riegenkarten
  test_plan_p6_editor.py  Editor per Tastatur verlassen, Fokus am Umschalter, Rückfragen als Dialog, Rundknopf im Editor, Bildbeschreibung in der Liste, eine h1 je Seite (B1, B15, F11, B11, Zusatz 1, Zusatz 2)
  test_plan_p6_lesen.py   Rot auf Grau, aria-current im Seitenbaum, Menü „Mehr“ in Gruppen, gelber Text, Ansage der Suchvorschläge, Lesemodus-Hinweis, Callout-Farben, ohne public.html (C5, B8, C6, F7, Zusatz 3, C10, F23, C16, C17)
  test_plan_p6_navi.py  Navigation (aria-current), Ankerplätze (Leiste inert, Marken, Filter, Großansicht), Startseite (Listen am Telefon, Kacheln), Leitstelle (Konto, kein Zugriff, Zeilen), Kopfleiste, Menüfarbe, Mausziele, Fuß, Info, Taste „/“, HSTS (C6, B2, BN2, F8, F6, C9, B10, C11, C12, C13, F10, F12, F13, F25, F27, F28, F31, B17)
  test_plan_p6_stil.py  Auswahlstil der Umschalter: Filter der Ankerplätze (Farbpunkt der Art), Ansicht und Ergebnis in den Riegenkarten, „Bearbeiten / Lesen“, Kommentarfilter – eine Regel an aria-pressed/-checked/-selected (F16; die Prüfung: test_mat_oberflaeche_listen_browser)
  test_plan_p6_kopf.py    Artikelkopf am Telefon: Suchzeile mit „⋯“ statt Artikel-Leiste, Menü, Schreiber, Fokus, Sprungziele, Übung (F24)
  test_plan_p6_folge.py   Folgerunde zu Phase 6: Pflichtkennzeichen, klebende Knopfzeile mit der Maus, Bild zur Kartenmarke, Name der Schreibfläche, Auswahlstil in Freigaben und Editor, „Konto“
  test_plan_p6_folge2.py  Zweite Folgerunde zu Phase 6: „(Pflicht)“ an jedem Pflichtfeld, „Angemeldete“, Speicherstand im Seitenkopf, Tablet quer (Seitenbaum, Leitstelle), Menüs über der Leiste der Einführung
  test_ux_gg_grundlage.py  UI/UX-Audit 11.12.2026, Grundlage Gestaltung: Tokens, Formen, Farben, Symbole, Bausteine im Browser
  test_ux_gg_favicon.py    Favicon aus der Vorlage des App-Symbols (16/32/48, ICO, dev, Hinweisseite)
  test_plan0812_p1.py  Maßnahmenplan 08.12.2026, Phase 1: Status-Tokens (Kontrast), Rot entlastet, Banner „NEU“, Lebensdauerbalken, Zeichen am Namen, Matrix, Statusklassen
  test_dunkelmodus_entfernt.py  Dunkelmodus entfernt (08.12.2026): kein dunkles Schema, keine Wahl „Darstellung“ im Profil; Kontraste hell, Produktmeldungen, Fortschritt
  test_images_gps.py  Aufnahmeort aus EXIF: Süd/West negativ, Höhe unter dem Meeresspiegel, 0/0 und Unmögliches kein Ort, kaputte Angaben ohne Fehler
  test_ux_p1_wiki.py  UI/UX-Audit P1, Strömipedia: Kommentar-Aktionen und „Rückgängig“, „Verwerfen“ mit Rückfrage, Speicherstand als Zeichen, Kontextleiste der Tabelle (L3-01, WI-02, WI-03, WI-01)
  test_ux_p1_riegen.py  UI/UX-Audit P1, Riegenkarten: Rollstand beim Neuzeichnen, Foto im Bewertungsdialog, Tab im Editor „Beschreibung“ (L4-01, L4-G01, L4-03)
  test_ux_p1n_riegen.py  UI/UX-Audit P1, Nachtrag Frage 8a: „Änderungen verwerfen?“ im Leistungsdialog (Lehrgang und Katalog) nur bei Änderungen
  test_ux_p1_material.py  UI/UX-Audit P1: „Zuordnung lösen“ mit „Rückgängig“ bzw. Rückfrage, Hinweis nach „Übung unterbrechen“ (L2-05, EF-08)
  test_plan0812_p3.py  Maßnahmenplan 08.12.2026, Phase 3: Reihenfolge „Als Nächstes zu prüfen“, Lebensdauer „verbraucht“ mit Balken, Artikelkopf, Startseite „Zu erledigen“
  test_pruefungen.py  Prüfungsbereich: Rechte, Kataloge, Import, Kopieren, Pflichtkommentar, Nachprüfung, Medien, Mängel
  test_pruefungen_import.py  Excel-Erkennung mit synthetischen Dateien
  mat_welt.py      Gemeinsame Welt der Materialtests (kein Test): Konten, Gliederungen, Katalog, Artikel, Prüfungen und die
                   Welten je Funktion, je Prozess einmal gebaut und je Test kopiert (welt_kopie); reicht weiter aus
  mat_stand.py     Hilfen für ältere Datenbankstände (bis_schritt, Nachrüsten, Schema-Vergleich) und
  mat_pflege.py    der Pflege-Welt (dev zurücksetzen, Bestand leeren, Beispielbestand; nur_tmp)
  test_mat_migration.py
                   Materialablage, Migration: neue Installation, Wiederanlauf, Stand der Lieferung 1 mit Zeilen
                   (bis Dezember 2026 test_material.py)
  test_mat_durchgang.py, test_mat_durchgang_browser.py
                   Materialablage, Prüfdurchgänge: Eröffnen bis Löschen, Aufnehmen, Abbrechen, Sammel- und
                   Set-Protokolle, Verschieben, Archiv; Liste, Kasten und Durchgang im Browser
  test_mat_bestand.py, test_mat_bestand_browser.py
                   Materialablage, Bestand: Ordner, Artikel, Nummern, Stammdaten fest, Systemnummer, Länge, Teilnummern,
                   Ordnerseite, Suche (auch außerhalb des eigenen Bereichs), Personenzuordnung; im Browser dazu
                   Freigaben, Nutzerverwaltung, Katalog, Katalogimport und Bestandsimport (Abschnitte 1–8)
  test_mat_recherche.py, test_mat_recherche_browser.py
                   Materialablage, Produktrecherche per Claude API: Downloads, Ergebnis, Lauf an der Meldung, Reiter
                   „Recherche“ (ohne echte Aufrufe, lokaler HTTPS-Server); Karte und Dialoge im Browser
  test_mat_freigaben.py (Abläufe im Browser: test_mat_bestand_browser.py)
                   Materialablage, Freigaben: Modulstufe, Rollen, Freigaben je Ordner und je Person, Gültigkeit,
                   Personensuche, Nutzerverwaltung (einziger Materialwart, Verlauf des Kontos)
  test_mat_trennung.py
                   Materialablage, Trennung je Gliederung: Migration der Freigaben, Sicht, nichts aus einer fremden
                   Gliederung in irgendeiner Antwort, Heimat, Prüfsicht
  test_mat_pruefung.py, test_mat_pruefung_browser.py
                   Materialablage, Prüfung: Status, Fälligkeit, Prüfen, Festschreiben, Protokolle mit Prüfsumme,
                   Berichtigung, Unterschrift, Urkundennummer; Prüfseite im Browser (dort auch Mängel, Meine PSA,
                   „Echtheit prüfen“ sowie Lebensdauer und Aussonderung)
  test_mat_nachweis.py
                   Materialablage, Nachweise: Prüfprotokoll (Befundtabelle, „Artikel online“, Umbrüche), Sammel- und
                   Set-Protokolle (Verzeichnis, Zwischenzeilen), Echtheit prüfen (Protokoll, Lebenslauf, Set-Protokoll),
                   Lebenslauf (Inhalt, PDF/A, Kennung und Verzeichnis, Zurückspielen, HEAD, Bremse), QR-Ziel, Journal,
                   Trigger und Migrationen 27, 30, 31, 32; „Echtheit prüfen“ im Browser: test_mat_pruefung_browser.py
  test_mat_mangel_psa.py
                   Materialablage, Mängel, Verlust melden, Meine PSA, Produktmeldungen: Melden und Sperre, Erledigung
                   per Freiprüfung, Mails, Sichtbarkeit, Trigger und Migration 13, Meine PSA auch ohne Modulstufe
  test_mat_formular.py, test_mat_formular_browser.py, test_mat_formular_gruppen_browser.py
                   Materialablage, Prüfformulare: Pool, Zuweisung, Versionen, Untergruppen, optionale Punkte,
                   Länge und Bestandteile in der Prüfung; Editor, automatisches Speichern und Reiter im Browser
  test_mat_antrag.py, test_mat_antrag_browser.py
                   Materialablage, Änderungsanträge: Rechte und Zuständigkeit, Entscheiden, Felder, Mails, Trigger und
                   Migrationen; Dialoge, Liste und Blase im Browser (dort auch Probelauf, Kasten „Mailversand“, Export,
                   Jahresbericht, „Fälligkeiten je Ordner“, die Anleitung in der Strömipedia und Rückrufe)
  test_mat_erinnerung.py
                   Materialablage, Erinnerungsmails und Mailprotokoll: Tageslauf, Empfänger, Freigaben, „Deine PSA“,
                   Mailtext, Probelauf, Kommandozeile, Thread, Versand-Wrapper und Mailfehler, Migrationen 11 und 19
  test_mat_export_bericht.py
                   Materialablage, Export, Jahresbericht und Überblick: Artikelliste (CSV), Protokoll-ZIP, Dateien auf
                   Abruf, Jahresbericht (Seite, PDF/A, CSV, Kappung), Zählung je Ordner, Führungskraft nur lesend,
                   Gliederung ausblenden; im Browser test_mat_antrag_browser.py (Abschnitt 7); Inhalt des Lebenslaufs
                   und QR-Ziel: test_mat_nachweis.py
  test_mat_dokumente.py
                   Materialablage, Herstellerdokumente und Anleitung: eine Datei je Inhalt (Schritt 18, Katalogimport,
                   Wettlauf, Aufräumen), Verweise auf die Anleitung in der Strömipedia und Willkommen, entfernte
                   Prüfanleitung; im Browser test_mat_antrag_browser.py (Abschnitt 8), Themen der Anleitung in beiden
                   Sprachen und „kein Rest der Prüfanleitung“: test_regeln_quelltext.py
  test_mat_rueckruf.py
                   Materialablage, Rückrufe: Rechte und Eingaben, betroffene Artikel und Hinweise je Bereich, Mail
                   (Empfänger, Hintergrund, „still“), Zustand je Artikel nach Sperre, Prüfung, Antrag und Entwurf, Beenden,
                   Löschen, Lebenslauf; im Browser test_mat_antrag_browser.py (Abschnitt 9), Sperrdialog
                   test_mat_pruefung_browser.py (Katalogaustausch: test_mat_katalogimport.py)
  test_mat_oberflaeche.py, test_mat_oberflaeche_browser.py, test_mat_oberflaeche_listen_browser.py,
  test_mat_oberflaeche_uebung_browser.py, test_mat_oberflaeche_uebung_katalog_browser.py
                   Materialablage, Oberfläche über die Funktionen hinweg: Seitengerüst, Modulnavigation und Suchzeile je
                   Ansicht, Seitentitel, Übung der Materialablage (Angebot, Übungsseiten, Übungsdatei, Katalogauswahl)
                   (Server); im Browser die Übung (Willkommen, Angebot, Seiten ohne Übungszweig, Durchläufe ohne und mit
                   Katalog, Systemnummer, Lebensdauer) und lange Nummern, Brotkrumen und Treffflächen, Suchzeile und
                   Schublade am Telefon, Reiter, Ultrawide, Ordnerleiste, Bestandsbaum, Übersicht, Artikelseite,
                   Prüfung (Abschlussleiste, Radiogruppen), Produktfoto, Katalog, Dialoge, Toast, Fehlerkasten,
                   Zeilenbreite, Übersicht als Kacheln oder Liste, Sortieren und Filter, „Mehr“ und Suche je Rolle,
                   Kontrast, Häkchen, Layoutsprünge beim Laden, Tippflächen, Text 200 %, Seitentitel (Plan-Phasen 2–5c);
                   Regeln zu CSS-Klammern, Knopftexten, Zeilenbreite, alten Wortlauten, „kritisch“ und :hover nur mit
                   Maus: test_regeln_quelltext.py; Listen und Bedienung (Tippflächen, Fokusring, Sortieren, Zahlmarken,
                   Platzhalter, Reiter, Auswahlstil): test_mat_oberflaeche_listen_browser.py
  test_regeln_quelltext.py
                   Regeln, die der Quelltext selbst ist: Tokens nur in :root, keine festen Farben, CSP ohne
                   Inline-Handler, keine Reste entfernter Funktionen, Wortlaute in beiden Sprachen
  test_mat_lebensdauer.py
                   Materialablage, Lebensdauer und Aussonderung: Rechnung nach Nutzung, Nutzung im Prüfformular,
                   Nachziehen, Sperre, Empfehlung und Aussonderung, Aussonderungsdatum und -protokoll, Löschkonzept,
                   Migrationen 28 und 41; im Browser test_mat_pruefung_browser.py (Abschnitt 6)
  test_mat_katalog.py
                   Materialablage, Katalog ohne Import: Kategorien und Produkte, Bemerkung hinter dem Namen,
                   Prüfformulare und Herstellerdokumente, Absätze im Prüfpunkt, Bestandteil-Liste, Artikellänge,
                   Produkt am Artikel ändern (Rechte, Entwurf, DEMO-Grenze, Folgen, Journal), Prüfformulare im
                   Katalogaustausch, Rückbau der Set-Funktion (Migration, Trigger, Schnittstelle, Rechte); im Browser
                   test_mat_bestand_browser.py (Abschnitt 6), „kein Set-Rest im Code“: test_regeln_quelltext.py
  test_mat_katalogimport.py
                   Materialablage, Katalogimport: Export als ZIP und Import (Rundlauf, Kennungen, Nebenwirkungen,
                   Format 1 und JSON, Kommandozeile, Rechte), Befunde der Durchsicht, ZIP-Sicherheit, Kategorie
                   umbenennen, Warnungen bei Kategoriewechsel, Import im Hintergrund, Petzl-Skript (dev → Produktion);
                   im Browser test_mat_bestand_browser.py (Abschnitt 7)
  test_mat_bestandsimport.py
                   Materialablage, Bestandsimport: Lesen der Liste, Spalten und Werte, Produktabgleich, Probelauf und
                   Übernehmen, Nacharbeit, Rechte, Datenschutz und Frist, Migration 12; im Browser
                   test_mat_bestand_browser.py (Abschnitt 8)
  test_mat_pflege.py, test_mat_pflege_beispielbestand.py
                   Materialablage, Pflege auf dev: dev zurücksetzen und nur den Bestand leeren (Sperren, Probelauf,
                   Sicherung, Scheitern, Signale, laufender Katalogimport), Aufräumen (Schritt 37, Schnittstelle je
                   Rolle); Beispielbestand (Katalog unverändert, Geschichte, DEMO-Kennzeichnung, Konten, Formulare,
                   Artikelzahl, Grenze der Demodaten); „kein Rest von Schritt 37“: test_regeln_quelltext.py
  rundlauf.html    Rundlauf, Rückgängig-Verlauf und verbundene Zellen im Browser prüfen (Datei einfach öffnen)
  gleichstand.html Leseansicht und Editor nebeneinander messen (Datei einfach öffnen)
  nachgeholtes_speichern.html
                   Automatisches Speichern trifft nie die falsche Seite (Datei einfach öffnen)
  live_mitlesen.html
                   Mitlesen bei fremdem Schreiber: kurzer Takt, Nachzeichnen, Lesestelle bleibt
  baustein_editor.html
                   HTML-Baustein: Rahmen im Artikel, Menü und Ziehgriffe im Editor (Datei einfach öffnen)
```

Hinweise: iPhone-Videos im HEVC-Format (.mov) werden beim Hochladen und für den Bestand nach H.264 gewandelt – ohne ffmpeg (etwa in einer Entwicklungsumgebung ohne Container) bleibt es beim Original, das dann nur Safari abspielt. Die Nutzungsbedingungen der OSM-/OpenTopoMap-Kachelserver gelten für kleine Nutzergruppen; bei größerem Aufkommen `TILE_URL` auf einen eigenen oder kommerziellen Kachelserver umstellen.
