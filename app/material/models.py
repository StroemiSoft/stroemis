"""Schema des Moduls Material: alle Tabellen mit dem Vorsatz mat_, die Schemaversion in mat_meta und
die Migrationsschritte, die beim Start laufen (siehe db.SCHEMA_MODULE).

Alle Tabellen entstehen mit Lieferung 1 – auch die, deren Logik erst in Phase 2 kommt (Freigaben je
Ordner, Erinnerungen). Was später dazukommt, ist ein weiterer Schritt in SCHRITTE und eine höhere
SCHEMA_VERSION. Schritt 1 bleibt, wie er ausgeliefert wurde; jeder spätere Schritt baut darauf auf.

Schritt 2 (Lieferung 2) baut mat_inspection und mat_round einmal neu auf: Die Prüfart
„Eingangsprüfung“ muss in die CHECK-Regel (die ändert SQLite nur mit einer neuen Tabelle), und beide
bekommen AUTOINCREMENT – ein verworfener Entwurf oder ein gelöschter leerer Durchgang gibt seine Kennung
sonst an den nächsten weiter, und das unveränderliche Journal hinge am falschen Vorgang. Der Umbau
übernimmt jede vorhandene Zeile (bis Lieferung 1 konnte ohnehin keine entstehen) und läuft nach dem
Verfahren aus der SQLite-Dokumentation: Fremdschlüssel aus, neue Tabelle, kopieren, alte löschen,
umbenennen, Indizes neu, foreign_key_check – alles in einer Transaktion.

Feldnamen folgen dem Konzept vom 16.10.2026 (englisch, wie dort festgelegt). Abweichungen:
  - mat_checklist_item.group_name statt group – „group“ ist ein SQL-Schlüsselwort.
  - mat_round_item (Artikel eines Prüfdurchgangs samt Ausnahmegrund) statt einer JSON-Spalte
    „excluded“ an mat_round: Fortschritt und Abschlussbedingung sind damit einfache Abfragen.
  - mat_category.default_material_kind – ohne sie ließe sich „Lebensdauer nur bei textilen
    Kategorien“ nicht prüfen; mat_product.lifetime_source – „sonstiges nur mit Herstellerangabe“.
  - Namensschnappschüsse (*_name) und demo-Kennzeichen wie im übrigen Bestand.
  - mat_item.last_inspected_on (Lieferung 2): Tag der letzten abgeschlossenen Prüfung. Fehlt er, hat
    der Artikel noch keine Eingangsprüfung – sein Status ist „neu“.
  - mat_inspection.basis_inspection_id (Lieferung 2): Eine Aussonderung, die aus einer Prüfung folgt,
    verweist auf diese; die Prüfart „eingang“ (Eingangsprüfung) kam dazu.
  - mat_product_document.category_id (Schritt 3): Ein Dokument hängt an einem Produkt oder an einer
    Kategorie und gilt dann für alle Produkte darin; Art „Pflegehinweis“.
  - mat_product_request (Schritt 4): Meldung eines Produkts, das beim Anlegen eines Artikels im Katalog
    fehlt – mit Links, Fotos und Bemerkung. Ein Katalogpfleger pflegt es ein (neues oder vorhandenes
    Produkt) oder lehnt mit Begründung ab; der Melder bekommt Bescheid.
  - mat_round.aborted (Schritt 5): 1 = der Durchgang wurde vorzeitig beendet („abgebrochen“), nicht
    abgeschlossen; closed_on ist dann der Tag des Abbruchs.
  - Schritt 6 (Lieferung 3, Nachweis): mat_inspection.locked_login (Anmeldung beim Festschreiben) und
    correction_reason (Grund einer Berichtigung), mat_inspection_result.signature_png (Unterschriftsfeld
    eines Formulars), mat_round.locked_at (Sammelprotokoll festgeschrieben); höchstens eine Berichtigung
    je Prüfung; Indizes für die Prüfseite. Dazu Trigger, die festgeschriebene und abgeschlossene Prüfungen,
    ihre Befunde und Anhänge sowie abgeschlossene Durchgänge unveränderlich machen (auch gegen INSERT OR REPLACE
    und gegen Nachschieben in einen geschlossenen Durchgang) – die Service-Schicht
    weist Änderungen vorher mit Klartext ab, die Trigger fangen, was an ihr vorbeiginge. Ausgenommen sind
    nur die Nutzerkennungen, die die Datenbank beim Löschen eines Kontos selbst auf NULL setzt.
    Wer eine dieser Tabellen später neu aufbaut (wie Schritt 2), muss die Trigger danach neu anlegen.
  - Schritt 7 (Lieferung 4, Überblick): mat_recall – Rückruf eines Produkts durch den Hersteller, angelegt von
    einem Katalogpfleger (Titel, Beschreibung mit Empfehlung, Link, optional die betroffenen Seriennummern;
    beendet mit Vermerk); dazu mat_category.uid und mat_product.uid – eine zufällige, dauerhafte Kennung, über
    die der Katalog-Export einer Instanz (dev) Kategorien und Produkte in einer anderen (Produktion) auch nach
    Umbenennen oder Verschieben wiederfindet. Vorhandene Zeilen bekommen sie bei der Migration, neue per
    Trigger, wenn der einfügende Code keine mitgibt.
  - Schritt 8 (Phase 2 · Lieferung 1, Freigaben je Ordner): mat_folder_grant.note (Notiz, nie im Journal) und
    updated_at, höchstens ein Grundrecht (lesen oder verwalten) je Konto und Ordner, keine Freigaben an
    Systemordnern, Enddatum JJJJ-MM-TT (Trigger); mat_global_search – Protokoll der globalen Suche, der
    QR-Steckbriefe und fremder Dubletten (mit Frist, deshalb nicht im Journal); Indizes für Filter und Medien;
    users.mat_ref für alle Konten (pseudonymer Kontoverweis im Journal, Spalte in app/db.py). Dazu die Freigaben aus
    Phase 1: Wer bisher in den vorhandenen Gliederungen sah, sieht weiter (5.3), und die Bereinigung der Altfälle –
    Gesperrte im Systemordner einer fremden Gliederung, offene Durchgangszeilen außerhalb des Zweigs (5.4). Alles
    wiederholbar; ein zweiter Lauf ändert nichts.
  - Schritt 9 (Phase 2 · Lieferung 1, Nachbesserung vom 18.10.2026): Prüffreigaben sind nur noch für externe Prüfer
    befristet. Die Regel „Prüfrechte nur befristet“ aus Schritt 1 (CHECK permission <> 'pruefen' OR valid_until IS
    NOT NULL) fällt – SQLite entfernt ein CHECK nur mit einer neuen Tabelle: mat_folder_grant wird wie in Schritt 2
    neu aufgebaut (GRANT_9), mit denselben Spalten, Constraints, Indizes und Triggern und allen Zeilen. Ob eine
    dauerhafte Prüffreigabe erlaubt ist (nur mit Grundrecht am Anker), prüft der Dienst (freigaben.py), ob sie wirkt,
    die Sicht (rechte.py). Die Prüffreigaben, die Schritt 8 aus dem Häkchen „Prüfer“ gemacht hat, werden dauerhaft,
    wo das Konto dort auch lesen oder verwalten hat (oder Plattform-Verwaltung ist) und die Zeile seitdem niemand
    geändert hat; Journal „Migration Schritt 9“. Schritt 8 legt sie seitdem gleich so an (er baut die Tabelle dafür
    schon selbst um). Wiederholbar.
  - Schritt 10 (Phase 2 · Lieferung 1, Nachbesserung „Modulstufe“ vom 18.10.2026): Die Stufe im Modul Material
    (users.recht_material) wirkt wieder – 1 Mitglied (Modulzugang, Bestand über Freigaben), 2 Verwaltung
    (Material-Verwaltung: Katalog, alle Bestände, Gliederungen, jede Freigabe). Kein neues Schema, nur die Stufen:
    2 für bisherige Produktkatalogpfleger (mat_katalog) und die Plattform-Verwaltung; 1 für eine Stufe aus Phase 1
    (auch den Materialwart mit 2 – er verwaltet weiter über seine Freigaben), eine Freigabe (auch abgelaufen) oder das
    Häkchen Prüfer; sonst 0. mat_katalog bleibt stehen und wird nicht mehr gelesen (Rückweg). Journal „rollen“ am
    Konto je geänderter Stufe und je aufgelöstem Katalog-Häkchen, „Migration Schritt 10“, das Konto im Inhalt nur als
    Verweis. Wiederholbar.
  - Schritt 11 (Phase 2 · Lieferung 2, Erinnerungen): mat_reminder_log wird verworfen und neu angelegt (REMINDER_11) –
    bis dahin hat kein Code hineingeschrieben, es gibt nichts zu übernehmen. Neu: Kontoverweis konto_ref (users.mat_ref
    des Empfängers) statt der Adresse, Artikel ODER Freigabe (grant_id, Stufe „freigabe_ablauf“), due_on Pflicht und
    UNIQUE je Ziel, Stufe, Fälligkeit und Konto – dieselbe Stufe geht nie zweimal an dasselbe Konto, auch nicht bei
    zwei Läufen gleichzeitig. Dazu mat_folder.reminders_off (1 = keine Erinnerungen zu Artikeln in diesem Ordner und
    darunter; die Vererbung rechnet services/erinnerung.py). Wiederholbar.
  - Schritt 12 (Phase 2 · Lieferung 3, Bestandsimport und Prüfanleitung): mat_import – ein Lauf „Übernehmen“ eines
    Bestandsimports (Zielordner, Dateiname und SHA-256, Zahlen, wer, wann; die Datei selbst wird nicht gespeichert) –
    und mat_import_row – eine Zeile der Nacharbeit mit den zugeordneten Werten (nur solange sie offen ist), Gründen,
    Produktangabe, Produktwahl und Meldung; beide mit AUTOINCREMENT (das Journal nennt Importe). Dazu
    mat_form.wiki_page_id: die Wiki-Seite mit der Prüfanleitung zur Formularversion (ON DELETE SET NULL beim
    endgültigen Löschen der Seite) – nicht mehr genutzt seit 04.11.2026 (Funktion entfernt; Spalte und Index
    entfernt Schritt 37). Rein additiv, wiederholbar. Wer mat_folder künftig neu aufbaut, muss den Verweis
    mat_import.folder_id (ON DELETE CASCADE) bedenken – wie mat_reminder_log.grant_id bei mat_folder_grant.
  - Schritt 13 (Phase 3 · Lieferung 1, Mangelmeldung): mat_defect_report – ein Mangel, den die zugeordnete Person oder
    ein Konto mit Leserecht am Artikel meldet: Beschreibung, Fotos (nur Web- und Vorschaufassung, das Original wird
    sofort gelöscht), Melder (Kennung und Namensschnappschuss), Sperrzustand vor der Meldung, Zeitpunkt; erledigt durch
    die Freiprüfung oder Aussonderung, die sie erledigt hat (closed_inspection_id, closed_at). AUTOINCREMENT – das
    Journal nennt Meldungen. Trigger (TRIGGER_13): Inhalt unveränderlich, kein Löschen (auch nicht per INSERT OR
    REPLACE), nur offen einfügbar, einmal erledigen und nur durch eine abgeschlossene Prüfung desselben Artikels; die
    Kontokennung darf nur auf NULL gehen (Konto gelöscht, der Name bleibt). Dazu users.mat_psa_mails (Erinnerungen zur
    eigenen PSA abbestellen) im Kernschema (app/db.py). Rein additiv, wiederholbar. Wer mat_item oder mat_inspection
    künftig neu aufbaut (wie Schritt 2), muss die Verweise item_id und closed_inspection_id bedenken.
  - Schritt 14 (Phase 3 · Lieferung 1, Nachbesserung vom 21.10.2026): Trigger mat_item_stammdaten_fest (TRIGGER_14) –
    Seriennummer und Herstelldatum eines Artikels ändern sich nicht mehr, sobald er eine abgeschlossene Prüfung hat
    (completed_at gesetzt; ein Entwurf zählt nicht). Beide stehen im Prüfprotokoll. Der Dienst (bestand.artikel_aendern)
    weist vorher mit Klartext ab; der Trigger fängt, was an ihm vorbeiginge – wie die Trigger aus Schritt 6. Kein neues
    Schema, rein additiv, wiederholbar. Wer mat_item künftig neu aufbaut, muss den Trigger danach neu anlegen.
  - Schritt 15 (Phase 3 · Lieferung 1, Entscheidungen vom 21.10.2026): mat_item_change – Antrag auf Änderung von
    Seriennummer oder Herstelldatum nach der ersten Prüfung (je Zeile ein Feld mit altem und neuem Wert, Begründung,
    Antragsteller; bestätigt oder abgelehnt von der Material-Verwaltung, abgelehnt nur mit Begründung; applied_at, sobald
    die bestätigte Änderung am Artikel steht). AUTOINCREMENT – das Journal nennt Anträge. Höchstens ein offener Antrag je
    Artikel und Feld (Index). Trigger (TRIGGER_15): Inhalt unveränderlich, nur offen einfügbar, einmal entscheiden, kein
    Löschen (auch nicht per INSERT OR REPLACE), Kontokennungen nur auf NULL (Konto gelöscht, der Name bleibt). Der Trigger
    mat_item_stammdaten_fest aus Schritt 14 wird ersetzt: Er lässt nach der ersten Prüfung nur noch zwei Änderungen
    zu – das Herstelldatum bei Metall nachtragen (leer → Wert) und genau die Änderung eines bestätigten, noch nicht
    angewendeten Antrags (alter UND neuer Wert müssen passen); mat_item_antrag_angewendet setzt danach applied_at, ein
    Antrag wirkt also genau einmal. Rein additiv, wiederholbar. Wer mat_item künftig neu aufbaut, muss beide Trigger
    und den Verweis item_id bedenken.
  - Schritt 16 (Phase 3 · Lieferung 1, Prüfung der Änderungsanträge vom 21.10.2026): Trigger (TRIGGER_16) gegen die
    Umwege an mat_item_stammdaten_fest vorbei, die nur ein direkter Eingriff in die Datenbank nimmt: einen Artikel per
    INSERT OR REPLACE ersetzen (mat_item_ersetzen), seine Kennung ändern (mat_item_kennung), einen geprüften löschen
    (mat_item_geprueft_loeschen – ohne Fremdschlüssel ginge es sonst samt Neuanlage unter derselben Kennung), sein
    Produkt nach der ersten Prüfung wechseln (mat_item_produkt_fest – wie der Dienst, bestand.artikel_aendern) und die
    Materialart eines Produkts mit geprüften Artikeln ändern oder ein Produkt ersetzen (mat_product_materialart_fest,
    mat_product_ersetzen – an der Materialart hängt das Nachtragen bei Metall). Kein App-Weg tut eines davon. Dazu
    (Entscheidung zu Befund 5): mat_item_stammdaten_fest wird ersetzt – Nachtragen bei Metall nur, solange kein
    angewendeter Antrag ein vorhandenes Herstelldatum entfernt hat. Kein neues Schema, rein additiv, wiederholbar. Wer
    mat_item oder mat_product künftig neu aufbaut, muss die Trigger neu anlegen.
  - Schritt 17 (Phase 3 · Lieferung 1, Entscheidungen vom 21.10.2026 zur Prüfung der Anträge): mat_item_change wird
    umgebaut (alle Zeilen und Kennungen bleiben, AUTOINCREMENT-Stand ebenso) – der CHECK kennt den Stand „zurückgezogen“
    (ANTRAGSSTATUS; Schritt 15 bleibt mit ANTRAGSSTATUS_15, wie er ausgeliefert wurde). Trigger (TRIGGER_17): einen
    offenen Antrag zieht nur der Antragsteller selbst zurück (Endzustand wie bestätigt und abgelehnt, einmal); ein
    Herstelldatum lässt sich nach der ersten Prüfung nicht mehr entfernen, auch nicht per Antrag – kein neuer Antrag mit
    leerem Herstelldatum, ein alter offener lässt sich nicht mehr bestätigen, mat_item_stammdaten_fest (ersetzt, gleicher
    Name) lässt das Feld nicht leer werden. Die Regel aus Schritt 16 (Nachtragen nach einem per Antrag entfernten
    Herstelldatum nur per Antrag) bleibt für Altfälle. Wiederholbar: Umgebaut wird nur, wenn der CHECK den neuen Stand
    noch nicht kennt. Wer mat_item_change künftig neu aufbaut, muss ihre Trigger und die beiden Artikeltrigger, die sie
    lesen, neu anlegen.
  - Schritt 18 (Herstellerdokumente einmal je Inhalt, 22.10.2026): Eine Dokumentdatei heißt seither nach ihrem Inhalt
    (<SHA-256><Endung> unter media/material/dok) und gehört allen Zeilen von mat_product_document mit diesem Inhalt
    (katalog._datei_ablegen, _datei_freigeben). Der Schritt selbst ist klein: Index auf file_path (Auslieferung,
    Freigeben) und das Kennzeichen mat_meta.dok_inhalt = „0“ – die Dateiarbeit (Altbestand umbenennen, Dubletten
    zusammenführen, Prüfsummen aus den Dateien nachtragen) macht nicht die Schematransaktion, sondern
    services/dokablage.beim_start gleich danach im selben Start, in eigener Transaktion mit Commit vor dem Entfernen
    der alten Namen; sie setzt das Kennzeichen auf „1“. Sind die Medien beim Start nicht erreichbar, bleibt es auf „0“
    und der nächste Start (oder flask material dok-zusammenfuehren) holt es nach. Wer mat_product_document künftig neu
    aufbaut, muss den Index neu anlegen.
  - Schritt 19 (Phase 4 · Lieferung 1, Mailfehler-Protokoll und Jahresbericht): mat_mail_fehler – je gescheiterter
    Modul-Mail (Erinnerung, Mangel, Antrag, Produktmeldung, Rückruf) eine Zeile mit Art, Fehlerklasse, gereinigter
    Serverantwort und gereinigtem Betreff (nie eine Adresse: CHECK instr(…, '@') = 0 auf beiden), Bezug, Ordner
    (folder_id: bei Einzelmails die Heimat des Artikels, bei Sammelmails die Gliederung; ON DELETE SET NULL –
    Ordnerkennungen werden wiedervergeben), Kontoverweis und Rolle des Empfängers; geschrieben von
    services/mailprotokoll.senden, abgehakt von der Verwaltung (nur erledigt_* sind änderbar, Trigger
    mat_mail_fehler_fest). Dazu zwei Indizes für den Jahresbericht (inspected_on; entity, action, created_at im
    Journal). Rein additiv, nur IF NOT EXISTS, wiederholbar.
  - Schritt 20 (Artikellänge und Prüfpunkt „Länge“, Wunsch vom 22.10.2026): mat_category.items_have_length – das
    Häkchen „Artikel haben eine Länge“, das auf alle Unterkategorien wirkt (katalog.laenge_wirksam); mat_item.length_m –
    die tatsächliche Länge in Metern mit einer Nachkommastelle (REAL, CHECK 0 < x < 10000), kein Teil der festen
    Stammdaten. Der Prüfpunkt-Typ „laenge“ (EDITOREN) muss in den CHECK von mat_checklist_item: SQLite ändert einen CHECK
    nur mit einer neuen Tabelle, deshalb wird sie wie mat_item_change in Schritt 17 einmal neu aufgebaut (alle Zeilen
    und Kennungen bleiben – mat_inspection_result.checklist_item_id zeigt weiter auf sie; kein AUTOINCREMENT, deshalb
    ohne sqlite_sequence). Schritt 1 bleibt mit EDITOREN_1, wie er ausgeliefert wurde. Wiederholbar: Spalten nur, wenn
    sie fehlen, umgebaut nur, wenn der CHECK „laenge“ noch nicht kennt. Wer mat_checklist_item künftig neu aufbaut,
    muss den Index neu anlegen.
  - Schritt 21 (Phase 4 · Lieferung 2, Sets mit Komponenten, Entwurf B): mat_product.is_set (Set) mit der
    Stückliste mat_product_component (Bestandteil-Produkt ON DELETE RESTRICT, nicht einzeln geführte Bestandteile nur
    als Text, „Austausch laut Hersteller“); am Artikel parent_item_id (Teil eines Sets, eine Ebene), lock_cause (NULL
    frei, „eigen“ eigener Grund, „set“ nur im Set-Verbund gesperrt), set_lock_origin (an der Set-Zeile: Ursprung der
    laufenden Set-Sperre) und set_pruefen (an einem Teil: im Freigabe-Lauf zu prüfen); mat_item_set_slot – die
    Stückliste als Kopie je Set, unveränderlich; mat_set_lauf (Set-Prüfung als kleiner Ablauf, KEIN mat_round) mit
    mat_inspection.set_lauf_id; mat_set_protokoll_zeile (Teiletabelle des Set-Protokolls, geschützt wie
    mat_inspection_result). Rein additiv (ADD COLUMN, neue Tabellen, Trigger), kein Umbau von mat_item, mat_round oder
    mat_inspection, keine neuen Werte in vorhandenen CHECK-Listen. Trigger nur für Übergänge einer Zeile – keine
    Kreuzzeilen-Trigger auf folder_id, origin_folder_id, lock_state oder assigned_user_id: dass Teile liegen, sperren
    und gehören wie ihr Set, hält der Dienst (services/sets.set_lage, set_stimmig). mat_inspection_festgeschrieben und
    mat_inspection_abgeschlossen aus Schritt 6 werden mit set_lauf_id in der Spaltenliste neu angelegt (erst entfernen,
    dann anlegen). Wiederholbar: Spalten nur, wenn sie fehlen, Tabellen und Indizes IF NOT EXISTS, Trigger neu.
  - Schritt 22 (Sets anlegen und Stückliste übertragen, Wunsch vom 24.10.2026): Die Kopie der Stückliste eines
    angelegten Sets (mat_item_set_slot) ändert sich jetzt als Ganzes – „Stückliste übertragen“ (services/setkopie.py)
    löscht sie und schreibt sie neu. mat_slot_neu und mat_slot_loeschen werden dafür neu angelegt: Einfügen nur an
    einem Set-Artikel (Produkt mit is_set, selbst kein Teil), Einfügen und Löschen nie an einem ausgesonderten Set und
    nie während einer offenen Set-Prüfung (deren Ja/Nein-Zeilen kamen aus der Kopie); REPLACE bleibt verboten,
    mat_slot_aendern (nie ein UPDATE) bleibt. Das Löschen mit dem Set (ON DELETE CASCADE) geht weiter – dann gibt es die
    Set-Zeile nicht mehr. Dazu an mat_product_request is_set (gemeldet ist ein Set) und set_teile (die Teile, wie der
    Melder sie kennt – Text). Rein additiv (DROP/CREATE der beiden Trigger, ADD COLUMN, wenn die Spalten fehlen),
    wiederholbar; keine Zeile ändert sich.
  - Schritt 23 (Änderungsanträge an alle Stammdaten, Freigabe durch die zuständigen Materialwarte, Wunsch vom
    24.10.2026): mat_item_change wird umgebaut (alle Zeilen und Kennungen bleiben, AUTOINCREMENT-Stand ebenso) – der
    CHECK kennt alle freigabepflichtigen Felder (ANTRAGSFELDER: Produkt, Seriennummer, Herstellung, Kauf, Erstgebrauch,
    Lebensende, Prüfintervall; Schritt 15 bleibt mit ANTRAGSFELDER_15), Produkt und Lebensende nie leer, dazu group_id:
    Ein Sammelantrag ist ein Kopf (group_id NULL – seine Kennung ist die Antrag-Nr.) mit Folgezeilen, die auf ihn
    zeigen; Altanträge bleiben Einzelanträge. Trigger (TRIGGER_23_ANTRAG): die aus Schritt 15 und 17, der Inhaltsschutz
    mit group_id, mat_item_change_gruppe (je Artikel höchstens ein offener Antrag; Folgezeilen nur zu einem offenen
    Kopf mit gleichem Antragsteller, Zeitpunkt und gleicher Begründung). Am Artikel (TRIGGER_23_ARTIKEL, gleiche Namen
    ersetzt): mat_item_stammdaten_fest deckt nach der ersten Prüfung Seriennummer, Herstellung (nie leer, kein
    Nachtragen bei Metall mehr), Kauf, Erstgebrauch, Prüfintervall und das von Hand gesetzte Lebensende
    (retire_by_manual) – jede Änderung nur mit bestätigtem, noch nicht angewendetem Antrag; mat_item_produkt_fest
    ebenso für das Produkt; mat_item_antrag_angewendet setzt applied_at je gedeckter Zeile. Länge, Bemerkung und
    nächste Prüfung sind nicht freigabepflichtig. Kein Vier-Augen-Trigger (Entscheidung E5). Wiederholbar: Umgebaut
    wird nur, wenn der CHECK „purchased_on“ noch nicht kennt; die Trigger werden entfernt und neu angelegt. Zwei Lücken
    sind nur mit direktem SQL erreichbar und bleiben bewusst offen (die Trigger schützen gegen Programmfehler, nicht
    gegen Zugriff auf die Datei): Beim gedeckten Produktwechsel ist retire_by_manual in derselben Anweisung frei (es
    folgt dem neuen Produkt, der Dienst rechnet es); eine Folgezeile mit gleichem Antragsteller, Zeitpunkt und gleicher
    Begründung lässt sich nachträglich an einen offenen Kopf hängen (antrag.stellen schreibt alle in einer Transaktion).
  - Schritt 24 (Lebensende per Antrag auch wieder nach hinten, Wunsch vom 25.10.2026): Ein Antrag darf ein vorgezogenes
    Lebensende bis zur Rechnung aus Herstellung und Lebensdauer zurücksetzen – genau auf die Rechnung heißt, das von
    Hand gesetzte Lebensende wird leer (retire_by_manual NULL), damit es wieder Herstellung und Katalog folgt. Die
    Trigger aus 23 kannten nur „neuer Wert = retire_by_manual“; mat_item_stammdaten_fest und mat_item_antrag_angewendet
    (gleiche Namen ersetzt) decken zusätzlich „retire_by_manual wird leer und das wirksame retire_by ist der beantragte
    Wert“. Sonst gleich (TRIGGER_24_ARTIKEL); keine Tabelle, keine Zeile. Wiederholbar: entfernen und neu anlegen.
  - Schritt 25 (Bestandteil-Liste an normalen Produkten und Seriennummern der Bestandteile, Wunsch vom 25.10.2026): Ein
    Produkt, das kein Set ist, trägt in mat_product_component eine Bestandteil-Liste nur als Text (einzeln 0, ohne
    Produkt) – mat_component_neu und mat_component_aendern werden ersetzt (STUECKLISTE_REGEL_25; set_product_id nennt
    seitdem das Produkt, dem die Liste gehört). Neu mat_item_component_serial: je Artikel, Position und Stück eine
    freiwillige Seriennummer, nach der ersten abgeschlossenen Prüfung nur gedeckt durch einen bestätigten Antrag (Feld
    component_serial) oder den offenen Prüfentwurf, dessen Zeile „… vorhanden“ genau diese Nummer trägt
    (mat_inspection_result.component_id und component_serials, geschützt durch mat_result_bestandteil). mat_item_change
    wird dafür wie in Schritt 23 umgebaut (Feld component_serial, Spalten component_id, stueck, component_label; der
    eindeutige Index zählt Position und Stück mit; ANTRAGSFELDER_23 bleibt für Schritt 23). Wiederholbar: umgebaut nur,
    wenn der CHECK component_serial nicht kennt; Tabellen IF NOT EXISTS, Spalten nur, wenn sie fehlen, Trigger entfernt
    und neu. Wer mat_item_change künftig neu aufbaut, muss vorher die Trigger mat_teilnummer_* entfernen (sie lesen die
    Tabelle) und danach neu anlegen.
  - Schritt 26 (Rückbau der Set-Funktion, Wunsch vom 25.10.2026): Ein Set ist wieder ein Ordner der Art „Set“, ein
    Herstellerset ein Produkt mit Bestandteil-Liste. Stilllegen statt Umbauen (Entscheidung F6 a): Offene Set-Prüfläufe
    werden abgebrochen (offene Entwürfe darin normale Entwürfe), Teile normale Artikel im selben Ordner (Journal
    „aus_set_geloest“ am Teil, „set_rueckbau“ am früheren Set-Artikel), Sperrursachen leer (Gesperrte bleiben gesperrt),
    Set-Produkte normale Produkte – einzeln geführte Positionen fallen weg, Text-Positionen bleiben die Bestandteil-Liste
    (Journal „bestandteile“ und „geaendert“ am Produkt); mat_item_set_slot und die Indizes idx_mat_item_parent und
    idx_mat_component_teil entfallen. mat_set_lauf und mat_set_protokoll_zeile bleiben eingefroren als Nachweis, die
    Set-Spalten bleiben leer stehen (ein Entfernen hieße mat_item, mat_inspection, mat_product und mat_product_component
    neu aufbauen). Trigger (TRIGGER_26) weisen neue Set-Daten ab: is_set, parent_item_id, Bestandteile außer Text
    (mat_component_neu/aendern ersetzt), neue Set-Prüfläufe und set_lauf_id. Akteur im Journal „Migration Schritt 26“.
    Wiederholbar: jede Änderung nur am Altzustand, Trigger entfernt und neu, DROP … IF EXISTS. Rückweg nur über die
    Sicherung vor dem Deploy (älterer Code fände mat_item_set_slot nicht mehr).
  - Schritt 27 (Set-Protokolle im Prüfdurchgang, Wunsch vom 25.10.2026): mat_round_setprotokoll – je Ordner der Art
    „Set“ unterhalb des Durchgangsordners ein festgeschriebenes Protokoll T-<jahr>-<nr> (Nummer = Kennung,
    AUTOINCREMENT) mit Pfad, Zahl der Artikel und Prüfsummen; Einfügen nur beim Festschreiben eines regulär
    abgeschlossenen Durchgangs, danach unveränderlich (TRIGGER_27). folder_id ohne ON DELETE (ein Set-Ordner mit
    Set-Protokoll bleibt). Rein additiv, wiederholbar. Rückweg: ältere Stände ignorieren die Tabelle, ihre
    verwaiste_beiseite legte die Dateien beiseite – zurück nur über die Sicherung.
  - Schritt 28 (Aussondern nur durch den Materialwart, Wunsch vom 25.10.2026): neues Prüfergebnis „aussondern_empfohlen“
    (sperrt nur). mat_inspection wird dafür einmal neu aufgebaut (CHECK); Trigger und Indizes kommen in ihrer genauen
    gespeicherten Fassung zurück. Wiederholbar; Rückweg über die Sicherung (siehe _schritt_28).
  - Schritt 29 (Anträge ohne Materialwart, Wunsch vom 25.10.2026, N5): mat_antrag_ohne_verwalter – je Ordner die Meldung
    an die Material-Verwaltung, dass er mit offenem Antrag keinen Verwalter mehr hat (Einmaligkeit). Rein additiv,
    wiederholbar (IF NOT EXISTS). Rückweg: ein älterer Stand ignoriert die Tabelle.
  - Schritt 30 (Nachbesserung vor dem Merge, Sicherheitsprüfung Befund 1): Lücken der Unveränderlichkeit bei SQL von Hand
    geschlossen. Trigger „BEFORE UPDATE OF id“ feuern nicht bei „SET rowid = …“ (die Kennung ist ein Alias der rowid);
    die neuen Trigger *_zeile haben deshalb keine Spaltenliste und vergleichen NEW.rowid mit OLD.rowid – an Journal,
    Mangelmeldung, Antrag, Mailfehler-Zeile, Artikel, Produkt, Set-Prüflauf immer, an Prüfung, Befundzeile, Anhang und
    Durchgang samt Zeilen, sobald abgeschlossen. Kontoverweise (Journal, abgeschlossener Durchgang samt Zeilen, Anhang)
    und der Prüfpunkt einer Befundzeile nur noch auf NULL (*_konto, mat_result_pruefpunkt – wie mat_defect_melder); am
    Journal kein INSERT OR REPLACE auf eine vorhandene Kennung (mat_audit_ersetzen – ohne
    recursive_triggers, etwa im sqlite3-Werkzeug, griffe der Lösch-Trigger dabei nicht). Rein additiv (keine Zeile, kein
    alter Trigger ändert sich), wiederholbar (IF NOT EXISTS). Rückweg: ein älterer Stand lässt die Trigger stehen – sie
    sperren nur, was er nie tut.
  - Schritt 31 (Prüfsumme und Kennung für den Lebenslauf, Wunsch vom 27.10.2026): mat_lebenslauf – je ausgegebenem
    Lebenslauf Kennung L-<jahr>-<nr>, Inventarnummer des Artikels, Stand und Prüfsummen wie bei den Protokollen (Inhalt,
    Anzahl Bytes, gestempelte Datei); kein Konto, kein Inhalt, keine Datei. Unveränderlich (SCHRITT_31: kein UPDATE auch
    über rowid, kein DELETE, kein INSERT OR REPLACE). Der Zähler je Jahr steht in mat_meta (lebenslauf_zaehler_<jahr>).
    Rein additiv, wiederholbar (IF NOT EXISTS). Rückweg: ein älterer Stand ignoriert die Tabelle; seine Lebensläufe
    tragen dann wieder keinen Stempel.
  - Schritt 32 (Liste nach dem Merge, 27.10.2026): REPLACE ohne recursive_triggers verdrängt keine geschützte Zeile
    mehr – die *_zeile-Trigger an Prüfung, Befundzeile, Anhang, Durchgang und Durchgangszeile gelten jetzt auch an
    offenen Zeilen (die App ändert nie eine Kennung), und am Artikel weisen zwei Trigger jedes Einfügen und Ändern ab,
    das Inventarnummer, QR-Kennung oder Produkt + Seriennummer eines geprüften Artikels träfe. Dazu mat_recall.mail_still
    (warum beim Versand keine Mail hinausging). Rein additiv, wiederholbar. Rückweg: ein älterer Stand lässt Trigger
    und Spalte stehen.
  - Schritt 33 (Stufe „Redakteur“, 01.11.2026): Die Rechte-Matrix bekommt in Strömipedia, Ankerplätzen und Riegenkarten
    die Stufe Redakteur zwischen Mitglied und Verwaltung – in allen fünf Spalten users.recht_* gilt dieselbe Skala 0 kein
    Zugriff, 1 Mitglied, 2 Redakteur, 3 Verwaltung (auth.py). Der Schritt hebt die bisherige Verwaltung 2 auf 3; 0 und 1
    bleiben (bestehende Mitglieder bleiben Mitglied, niemand wird von selbst Redakteur – Entscheidung vom 28.10.2026).
    Kein Journal: Die Bedeutung bleibt, nur die Zahl ist neu (die Beschriftung zeigt 2 und 3 als „Verwaltung“). NICHT
    frei wiederholbar – ein zweiter Lauf machte spätere Redakteure zu Verwaltung –, deshalb nur über den Versionsvermerk
    (wie jeder Schritt einmal je Stand, in derselben Transaktion) und nie in db.NACHARBEITEN. Rückweg auf einen Stand vor
    Schritt 33: die SQL aus README „Stufe Redakteur – Rückweg“ (sonst läse der ältere Code Redakteure als Verwaltung).
  - Schritt 34 (Riegenkarten: Ausbilder nur mit Konto, Wunsch vom 01.11.2026): Jeder Freitext-Ausbilder (pruef_ausbilder
    ohne user_id) wird dem Konto zugeordnet, dessen Name eindeutig passt – unter den aktiven Konten mit Stufe in den
    Riegenkarten (oder Plattform-Verwaltung); Funktion und Leitung bleiben. Steht das Konto im Lehrgang schon, fallen
    beide Zeilen zu einer zusammen (Leitung, wenn eine es war; die Funktion der Kontozeile, sonst die des Freitexts). Wer
    nicht eindeutig passt, wird entfernt – ohne Text in der Lehrgangsbeschreibung (Entscheidung des Nutzers); nur das
    Startprotokoll nennt je Lehrgang die Entfernten. Verknüpfte Konten ohne Stufe bleiben (die Oberfläche markiert sie).
    Kein Journal (die Riegenkarten führen keines). Einmal je Stand über den Versionsvermerk; ein zweiter Lauf fände
    ohnehin keinen Freitext mehr. Rückweg: Ein älterer Stand liest die verknüpften Zeilen wie immer; entfernte
    Freitext-Ausbilder gibt es nur in der Sicherung vor dem Deploy.
  - Schritt 35 (Prüfformular eines anderen Produkts übernehmen, Wunsch vom 04.11.2026): mat_product.formular_von – das
    Produkt, dessen aktives spezifisches Formular für dieses gilt (katalog.formular_fuer_produkt), mit jeder neuen Version
    dort. ON DELETE SET NULL nur als Netz: produkt_loeschen löst die Verweise vorher selbst (mit Journal). Trigger
    (TRIGGER_35) gegen Ketten (die Quelle verweist selbst, oder auf das Produkt verweisen schon andere), Verweis auf sich
    selbst und DEMO-Mischung (Quelle und Ziel mit verschiedenem demo) – beim Einfügen und beim Ändern von formular_von
    oder demo. Rein additiv: Die Spalte kommt leer dazu, keine Zeile ändert sich. Wiederholbar (Spalte nur, wenn sie
    fehlt; Trigger entfernt und neu; IF NOT EXISTS). Rückweg: Ein älterer Stand übergeht Spalte und Trigger – seine
    Produkte mit Verweis werden dort wieder nach dem eigenen oder generischen Formular geprüft.
  - Schritt 36 (Nachbesserung nach der Sicherheitsprüfung vom 04.11.2026, Befunde 3 und 4): Die Trigger aus Schritt 35
    vergleichen die DEMO-Art nach der Regel des Katalog-Exports (DEMO_KATEGORIEN: ein Produkt in einer DEMO-Kategorie
    oder darunter zählt als DEMO) und greifen auch beim Wechsel der Kategorie eines Produkts; neu ein Trigger beim
    Umhängen einer Kategorie (oder ihrem DEMO-Kennzeichen) und – Verweis oder eigenes Formular – drei Trigger gegen ein
    aktives spezifisches Formular an einem Produkt mit Verweis (TRIGGER_36). Was diese Regeln schon verletzt (nur über
    die Rennlücke beim Aktivieren bzw. vor der DEMO-Regel möglich), richtet der Schritt vorher: Verweise zwischen DEMO
    und echt werden gelöst, ein eigenes aktives Formular neben einem Verweis wird deaktiviert (es galt ohnehin der
    Verweis) – je eine Zeile im Startprotokoll, kein Journal. Wiederholbar (Trigger entfernt und neu; der zweite Lauf
    findet nichts mehr). Rückweg: Ein älterer Stand behält die strengeren Trigger – sie sperren nur, was seine Dienste
    ohnehin abweisen (außer dem Umhängen einer Kategorie über die DEMO-Grenze: dort dann 409 statt Klartext).
  - Schritt 37 (Aufräumen, Wunsch vom 04.11.2026): Spalten entfernter Funktionen fallen – mit ALTER TABLE … DROP COLUMN
    (SQLite ≥ 3.35), ohne Neuaufbau einer Tabelle (SPALTEN_WEG_37): mat_form.wiki_page_id samt idx_mat_form_wiki
    (Prüfanleitung in der Strömipedia), mat_product.wiki_page_id (nie geschrieben), mat_folder.owner_user_id (nie
    benutzt), am Artikel parent_item_id samt den Wächtern mat_item_kein_teil und mat_item_kein_teil_aendern, lock_cause,
    set_lock_origin und set_pruefen (Sets, seit Schritt 26 leer), an der Produktmeldung is_set und set_teile
    (Set-Meldung), mat_checklist_item.is_critical (Marke „kritisch“, entfallen am 03.11.2026) und im Kernschema
    users.mat_katalog (seit Schritt 10 nicht mehr gelesen; die Zeile in db.MIGRATIONS ist gestrichen, sonst legte jeder
    Start sie neu an). Erst die Objekte, die eine Spalte nennen, dann die Spalte. Danach muss der Bestand bis auf die
    Spalten gleich sein (Zeilen je Tabelle, sqlite_sequence, keine neue Fremdschlüssel-Verletzung, keine der Spalten mehr
    da) – sonst Abbruch, die Transaktion von migrieren() nimmt alles zurück. Das Startprotokoll nennt je Spalte, wie
    viele Zeilen einen Wert verloren. Bleiben (Nachweise und Schutz-Trigger – ein Entfernen hieße Tabellen neu aufbauen
    und Unveränderlichkeits-Trigger neu schreiben): mat_product.is_set (Trigger mat_teilnummer_*), die Set-Spalten von
    mat_product_component (Tabellen-CHECK), mat_inspection.set_lauf_id samt mat_set_lauf und mat_set_protokoll_zeile
    (Nachweis, Spaltenliste von mat_inspection_festgeschrieben/abgeschlossen) und mat_inspection_result.is_critical
    (Kopie in festgeschriebenen Befundzeilen). Schritt 1, 12, 21 und 22 legen die Spalten weiter an, Schritt 10 liest
    mat_katalog einer alten Sicherung – erst hier fallen sie. Wiederholbar: DROP … IF EXISTS, eine Spalte nur, wenn sie
    da ist; ein zweiter Lauf ändert nichts. Mit SQLite < 3.35 bleiben die Spalten stehen (wie db.OBSOLETE_COLUMNS) –
    gelesen werden sie nirgends mehr. Kein Journal (nichts Sichtbares ändert sich, wie Schritt 33). Rückweg nur über die
    Sicherung vor dem Deploy: Ein älterer Stand schriebe in die fehlenden Spalten (das Skript des Beispielbestands etwa
    mat_katalog).
  - Schritt 38 (Formular-Pool je Kategorie, Wunsch vom 04.11.2026; Entscheidungen im Entwurf planung/formular-pool):
    Statt generischer Formulare je Kategorie, spezifischer je Produkt und „Prüfformular übernehmen“ (Schritt 35/36) steht
    jedes Formular im Pool genau einer Kategorie (mat_formular: Heimat, uid für den Katalogaustausch, demo = jede Version
    DEMO). mat_form ist eine Version davon (formular_id; category_id und product_id fallen), neu aufgebaut mit denselben
    Kennungen – Prüfungen und Prüfpunkte zeigen weiter auf ihre Version. mat_formular_zuweisung: der Standard einer
    Kategorie (gilt auch in Unterkategorien ohne eigenen) oder die Zuweisung an ein Produkt (geht dem Standard vor), je
    Kategorie bzw. Produkt höchstens eine, nur im Teilbaum der Heimat (TRIGGER_38 als Netz). Die Migration legt je
    bisherigem Ziel ein Formular an (Heimat: die Kategorie bzw. die heutige Kategorie des Produkts), eine aktive Version
    wird Standard bzw. Zuweisung; ein übernommenes Formular wird Zuweisung an das Formular der Quelle – liegt das Produkt
    nicht im Teilbaum, wandert das Formular in die nächste gemeinsame Oberkategorie, ohne eine bekommt das Produkt eine
    Kopie der aktiven Version (M1). Unbenutzte Versionen ohne Titel heißen „Prüfformular <früheres Ziel>“ (M3), benutzte
    bleiben. Danach muss je Produkt dieselbe Version gelten wie vorher (bei den Kopien: dieselben Prüfpunkte) – sonst
    Abbruch, die Datenbank bleibt, wie sie war. Journal „Migration Schritt 38“, Sonderfälle im Startprotokoll. Trigger,
    Index und Spalte formular_von aus Schritt 35/36 fallen (mit SQLite < 3.35 bleibt die Spalte ungelesen stehen). Dazu
    STAND_TRIGGER_38: mat_meta.katalog_stand zählt jede Änderung am Katalog (Zwischenspeicher der Übung). Wiederholbar:
    der Datenteil nur, solange mat_form category_id hat, Tabellen und Trigger IF NOT EXISTS bzw. entfernt und neu. Rückweg
    nur über die Sicherung vor dem Deploy.
  - Schritt 39 (Untergruppen in Prüfformularen, Wunsch vom 04.11.2026; Bauauftrag planung/untergruppen): Spalte
    untergruppe an mat_checklist_item (leer = keine; eine Ebene unter der Gruppe) und als Kopie an mat_inspection_result
    – wie group_name, damit festgeschriebene Protokolle bleiben, wie sie waren. Die Kopie schützt mat_result_untergruppe
    wie mat_result_aendern die übrigen Spalten (deren Spaltenliste bleibt, wie sie ausgeliefert wurde – wie
    mat_result_bestandteil aus Schritt 25). Rein additiv (ADD COLUMN mit Vorgabe '', Trigger entfernt und neu), kein
    Journal, nichts Sichtbares ändert sich am Altbestand; wiederholbar. Die Reihenfolge-Regel (in einer Gruppe erst die
    Punkte ohne Untergruppe, dann die Untergruppen als zusammenhängende Blöcke) hält der Dienst (katalog.punkte_pruefen).
  - Schritt 40 (Gliederung aus „Fälligkeiten je Ordner“ ausblenden, Wunsch vom 10.11.2026; Bauauftrag
    planung/uebersicht-ausblenden): Spalte mat_folder.overview_off (0/1, Vorgabe 0) – 1 = diese Gliederung samt ihrem
    Zweig steht nicht in der Tabelle der Übersicht (ueberblick.ordner_uebersicht), nur unter ihr als „Nicht gezeigt“.
    Nur an Gliederungen der obersten Ebene; wer eine darunter verschiebt, setzt sie zurück (bestand.ordner_verschieben).
    Ordnerleiste, Bestand, Erinnerungen und alle übrigen Zählungen lesen sie nicht. Rein additiv (ADD COLUMN mit Vorgabe
    0, wie reminders_off in Schritt 11), kein Journal, am Altbestand ändert sich nichts; wiederholbar.
  - Schritt 41 (Nutzungserfassung und Lebensdauerrechnung, Konzept des Nutzers vom 30.11.2026; Bauentwurf
    planung/lebensdauer): mat_usage_class – die Wertetabelle der Nutzungsklassen (Merkblatt SR-07-20, Zeile Gurte, obere
    Grenze: ohne Benutzung 10, 1–2x 8, 3–5x 7, bis zu 10x 6 Jahre, dazu „nicht bekannt“ mit 6); Codes und Bezeichnungen
    fest (CHECK, Trigger), Jahre und „aktiv“ pflegt die Plattform-Verwaltung, „nicht bekannt“ bleibt aktiv. An
    mat_inspection die Angabe der Prüfer:in (usage_class, NULL bei allen Prüfungen davor) und der Rechenstand beim
    Festschreiben (Zeitraum, Tage, Jahre, Anteil, Summe, Ablegedatum und maßgebliche Grenze) – geschützt durch den eigenen
    Trigger mat_inspection_nutzung_fest (die Spaltenlisten der Trigger aus Schritt 6/21 bleiben). An mat_item die
    Zwischenstände für Anzeige und Listen (lifetime_consumed, lifetime_basis_on, lifetime_class, retire_by_reason), an
    mat_folder die Startklasse (usage_start_class, NULL = von oben erben). retire_by bleibt das eine wirksame Lebensende:
    min(Nutzung, Herstellergrenze, retire_by_manual) – es gilt für Artikel, deren Produkt eine Herstellerlebensdauer hat
    (textil und „sonstiges“ mit lifetime_years; Metall nie). Rein additiv, wiederholbar (Tabelle und Spalten nur, wenn sie
    fehlen; INSERT OR IGNORE der Startwerte; Trigger entfernt und neu). Die Rechnung gilt sofort (Entscheidung F5 b, kein
    Schalter): Das einmalige Nachrechnen des Bestands läuft nicht in der Schematransaktion, sondern gleich danach
    (services/lebensdauer.beim_start, Merker mat_meta.lebensdauer_nachgerechnet, Journal „lebensende“ mit Grund
    „Einführung“ nur bei geändertem Datum; ein zweiter Lauf ändert nichts). Rückweg nur über die Sicherung vor dem Deploy:
    Ein älterer Stand übergeht Tabelle und Spalten und rechnete beim Bearbeiten wieder nur mit der Herstellergrenze.
  - Schritt 42 (Ergebnis des Entwurfs am Server, Maßnahmenplan Phase 5d, F30; Entscheidung 3 des Nutzers vom
    06.12.2026): mat_inspection.draft_result (eines der wählbaren Ergebnisse oder NULL; geprüft vom Dienst, ohne CHECK)
    und draft_next_due_on (ISO-Datum oder NULL) – das in der Abschlussleiste gewählte Ergebnis und die „Nächste Prüfung“ aus dem Dialog „Prüfung
    festschreiben“, gespeichert wie die übrigen Felder des Entwurfs (der Grund steht schon in reason). Vorher lebten sie
    bis zum Festschreiben nur im Fenster (sessionStorage). Das Festschreiben nimmt sie, wenn die Anfrage sie nicht nennt,
    und leert beide in derselben Anweisung, die completed_at setzt; danach schützt sie mat_inspection_entwurf_fest (eigener
    Trigger wie mat_inspection_nutzung_fest – die Spaltenlisten der Trigger aus Schritt 6/21 bleiben). Rein additiv (ADD
    COLUMN, NULL), kein Journal, am Altbestand ändert sich nichts; wiederholbar. Rückweg nur über die Sicherung vor dem
    Deploy: Ein älterer Stand übergeht die Spalten (ein gewähltes Ergebnis eines offenen Entwurfs ist dann wieder leer).
"""
import json
import logging
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone

SCHEMA_VERSION = 42

# --- Wertelisten -------------------------------------------------------------------------------
# Was die Datenbank per CHECK erzwingt, steht hier ein zweites Mal – mit den Wörtern, die die
# Oberfläche zeigt. Die Reihenfolge ist die der Auswahllisten.
# Der Schlüssel „metall_hardware“ bleibt (Datenbank, Katalogimport); angezeigt wird kurz „Metall“.
MATERIALARTEN = {"textil": "textil", "metall_hardware": "Metall", "sonstiges": "sonstiges"}
# „set“: ein Ordner (Rucksack, Kiste), in dem ein Satz Material zusammen liegt – seit dem Rückbau der Set-Funktion
# (Schritt 26) wieder „Set“ (vom 24.10.2026 bis dahin „Set-Ordner“). Im Prüfdurchgang bekommt er ein Set-Protokoll.
ORDNERARTEN = {"gliederung": "Gliederung", "standort": "Standort", "fahrzeug": "Fahrzeug", "set": "Set",
               "persoenlich": "persönlich", "sonstiges": "sonstiges"}
SYSTEMORDNER = {"gesperrt": "Gesperrt", "ausgesondert": "Ausgesondert"}
DOKUMENTARTEN = {"produktbild": "Produktbild", "konformitaetserklaerung": "Konformitätserklärung",
                 "gebrauchsanleitung": "Gebrauchsanleitung", "pruefanweisung": "Prüfanweisung",
                 "pflegehinweis": "Pflegehinweis", "datenblatt": "Datenblatt", "sonstiges": "Sonstiges"}
# Die Dokumentarten, mit denen Schritt 1 die Tabelle angelegt hat (Schritt 3 nahm „Pflegehinweis“ dazu).
DOKUMENTARTEN_1 = ("produktbild", "konformitaetserklaerung", "gebrauchsanleitung", "pruefanweisung", "datenblatt",
                   "sonstiges")
EDITOREN = {"yesno": "Ja/Nein", "text": "Text", "date": "Datum", "number": "Zahl", "photo": "Foto",
            "signature": "Unterschrift", "laenge": "Länge (m)"}
# Die Prüfpunkt-Arten, mit denen Schritt 1 die Tabelle angelegt hat – Schritt 20 nahm „Länge“ dazu.
EDITOREN_1 = ("yesno", "text", "date", "number", "photo", "signature")
SPERRZUSTAENDE = ("frei", "gesperrt", "ausgesondert", "verloren")
PRUEFARTEN = {"eingang": "Eingangsprüfung", "periodisch": "periodisch", "ausserplanmaessig": "außerplanmäßig",
              "reparatur": "Reparatur", "aussonderung": "Aussonderung"}
# Die Prüfarten, mit denen Schritt 1 die Tabelle angelegt hat – Schritt 1 bleibt, wie er ausgeliefert wurde.
PRUEFARTEN_1 = ("periodisch", "ausserplanmaessig", "reparatur", "aussonderung")
# Sperre ohne Prüfung (nur Prüfer) und Aussonderung durch den Materialwart: die Gründe zur Auswahl. Ohne Prüfung sperrt
# ein Prüfer seit 01.11.2026 nur noch bei Verlust („Verlust melden“) und Rückruf („Sperren (Rückruf)“ im Rückruf-Banner);
# Sturzbelastung und Beschädigung meldet man über „Mangel melden“ (Entscheidung des Nutzers). Ältere Sperren mit diesen
# Gründen tragen ihn als Text in lock_reason und bleiben so lesbar – SPERRGRUENDE_ALT nennt sie nur noch für die Absage.
SPERRGRUENDE = {"verlust": "Verlust", "rueckruf": "Rückruf"}
SPERRGRUENDE_ALT = {"sturz": "Sturzbelastung", "beschaedigung": "Beschädigung"}
AUSSONDERUNGSGRUENDE = {"lebensdauer": "Lebensdauer erreicht", "verlust": "Verlust", "irreparabel": "irreparabel"}
# Prüfergebnisse. Seit Schritt 28 (Wunsch vom 25.10.2026) sondern Prüfer nicht mehr aus: „aussondern empfohlen“ sperrt
# nur, ausgesondert wird durch den Materialwart. „aussondern“ steht nur noch an Aussonderungen (Art „aussonderung“) und an
# Prüfungen vor Schritt 28, die zugleich aussonderten (Altbestand) – wählbar sind WAEHLBARE_ERGEBNISSE.
ERGEBNISSE = {"einsatzbereit": "einsatzbereit", "instandsetzen": "instandsetzen",
              "aussondern_empfohlen": "aussondern empfohlen", "aussondern": "aussondern (ausgesondert)"}
WAEHLBARE_ERGEBNISSE = ("einsatzbereit", "instandsetzen", "aussondern_empfohlen")
# Die Ergebnisse, mit denen Schritt 1 (und 2, 21) die Tabellen angelegt hat – Schritt 28 nahm „aussondern_empfohlen“ dazu.
ERGEBNISSE_1 = ("einsatzbereit", "instandsetzen", "aussondern")
BEFUNDE = ("ok", "mangel", "nicht_zutreffend")
ANHANGARTEN = {"externes_pruefformular": "externes Prüfformular", "pruefbericht": "Prüfbericht", "foto": "Foto",
               "sonstiges": "Sonstiges"}
MELDUNGSSTATUS = {"offen": "offen", "eingepflegt": "eingepflegt", "abgelehnt": "abgelehnt"}
# Änderungsanträge zu den festen Stammdaten (Schritt 15, seit Schritt 23 alle freigabepflichtigen): welche Felder, welche
# Stände. Die Reihenfolge ist die der Oberfläche. „retire_by“ ist das von Hand gesetzte Lebensende (am Artikel
# retire_by_manual; retire_by rechnet daraus und aus Herstellung und Lebensdauer).
ANTRAGSFELDER = {"product_id": "Produkt", "serial_no": "Seriennummer", "manufactured_on": "Herstellung",
                 "purchased_on": "Kauf", "first_use_on": "Erstgebrauch", "retire_by": "Lebensende",
                 "interval_months": "Prüfintervall", "component_serial": "Seriennummer Bestandteil"}
# Die Felder, mit denen Schritt 15 die Tabelle angelegt hat – Schritt 23 nahm die übrigen dazu, Schritt 25 die
# Seriennummer eines Bestandteils (je Position und Stück eine Zeile).
ANTRAGSFELDER_15 = ("serial_no", "manufactured_on")
ANTRAGSFELDER_23 = ("product_id", "serial_no", "manufactured_on", "purchased_on", "first_use_on", "retire_by",
                    "interval_months")
ANTRAGSSTATUS = {"offen": "offen", "bestaetigt": "bestätigt", "abgelehnt": "abgelehnt", "zurueckgezogen": "zurückgezogen"}
# Die Stände, mit denen Schritt 15 die Tabelle angelegt hat – Schritt 17 nahm „zurückgezogen“ dazu.
ANTRAGSSTATUS_15 = ("offen", "bestaetigt", "abgelehnt")
FREIGABEN = ("lesen", "pruefen", "verwalten")
# Die Stufen, mit denen Schritt 1 das Erinnerungslog angelegt hat – Schritt 1 bleibt, wie er ausgeliefert wurde.
ERINNERUNGEN_1 = ("30_tage", "7_tage", "faellig", "lebensdauer")
ERINNERUNGEN = ERINNERUNGEN_1 + ("freigabe_ablauf",)
# Zustand einer Zeile der Nacharbeit (Bestandsimport, Schritt 12) – „ersetzt“: über die Nacharbeits-CSV neu eingelesen.
IMPORT_STATUS = {"offen": "offen", "uebernommen": "übernommen", "im_bestand": "schon im Bestand",
                 "verworfen": "verworfen", "ersetzt": "neu eingelesen"}
# Sets (Schritt 21): „Austausch laut Hersteller“ je Bestandteil, Sperrursache am Artikel, Ursprung einer Set-Sperre,
# Stand eines Set-Prüflaufs, Art einer Zeile im Set-Protokoll.
AUSTAUSCH = {"ja": "ja", "nein": "nein", "nicht_belegt": "nicht belegt"}
SPERRURSACHEN = ("eigen", "set")
SET_SPERRE_URSPRUNG = ("set", "teil")
SET_LAUF_STAND = ("offen", "abgeschlossen", "abgebrochen")
SET_ZEILENARTEN = ("teil", "bestandteil")


def _in(werte):
    return "(" + ", ".join(f"'{w}'" for w in werte) + ")"


# --- Schritt 1: alle Tabellen ---------------------------------------------------------------------
SCHRITT_1 = [
    """CREATE TABLE IF NOT EXISTS mat_category (
      id                      INTEGER PRIMARY KEY,
      parent_id               INTEGER REFERENCES mat_category(id),
      name                    TEXT NOT NULL,
      norm                    TEXT NOT NULL DEFAULT '',
      default_material_kind   TEXT CHECK (default_material_kind IN """ + _in(MATERIALARTEN) + """),
      default_interval_months INTEGER CHECK (default_interval_months BETWEEN 1 AND 120),
      default_lifetime_years  INTEGER CHECK (default_lifetime_years BETWEEN 1 AND 50),
      position                INTEGER NOT NULL DEFAULT 0,
      demo                    INTEGER NOT NULL DEFAULT 0,
      created_at              TEXT NOT NULL,
      updated_at              TEXT NOT NULL,
      -- Eine Lebensdauer gibt es nur bei textilem Material.
      CHECK (default_lifetime_years IS NULL OR default_material_kind = 'textil')
    )""",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_category_name ON mat_category(COALESCE(parent_id, 0), name COLLATE NOCASE)",

    """CREATE TABLE IF NOT EXISTS mat_product (
      id               INTEGER PRIMARY KEY,
      category_id      INTEGER NOT NULL REFERENCES mat_category(id),
      manufacturer     TEXT NOT NULL,
      model            TEXT NOT NULL,
      article_no       TEXT NOT NULL DEFAULT '',
      -- Hersteller + Modell + Artikelnummer, vereinheitlicht (nur Buchstaben und Ziffern, ohne Groß/klein;
      -- „-“ als Artikelnummer zählt als leer): Dubletten wie „Gurt X / 123-45“ und „gurt-x / 12345“
      -- fängt der eindeutige Index.
      dedupe_key       TEXT NOT NULL UNIQUE,
      norm             TEXT NOT NULL DEFAULT '',
      material_kind    TEXT NOT NULL CHECK (material_kind IN """ + _in(MATERIALARTEN) + """),
      interval_months  INTEGER CHECK (interval_months BETWEEN 1 AND 120),
      lifetime_years   INTEGER CHECK (lifetime_years BETWEEN 1 AND 50),
      lifetime_source  TEXT NOT NULL DEFAULT '',    -- Fundstelle der Herstellerangabe zur Lebensdauer
      description      TEXT NOT NULL DEFAULT '',
      image            TEXT NOT NULL DEFAULT '',    -- Datei unter media/material/{orig,web,thumb}
      wiki_page_id     INTEGER REFERENCES wiki_pages(id) ON DELETE SET NULL,   -- ab Phase 2
      demo             INTEGER NOT NULL DEFAULT 0,
      created_by       INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_at       TEXT NOT NULL,
      updated_at       TEXT NOT NULL,
      CHECK (material_kind <> 'textil' OR lifetime_years IS NOT NULL),
      CHECK (material_kind <> 'metall_hardware' OR lifetime_years IS NULL),
      CHECK (material_kind <> 'sonstiges' OR lifetime_years IS NULL OR lifetime_source <> '')
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_product_category ON mat_product(category_id)",

    """CREATE TABLE IF NOT EXISTS mat_product_document (
      id               INTEGER PRIMARY KEY,
      product_id       INTEGER NOT NULL REFERENCES mat_product(id) ON DELETE CASCADE,
      kind             TEXT NOT NULL CHECK (kind IN """ + _in(DOKUMENTARTEN_1) + """),
      title            TEXT NOT NULL,
      file_path        TEXT,                        -- Datei unter media/material/dok
      url              TEXT,
      mime             TEXT NOT NULL DEFAULT '',
      size             INTEGER NOT NULL DEFAULT 0,
      sha256           TEXT NOT NULL DEFAULT '',
      version          TEXT NOT NULL DEFAULT '',
      valid_from       TEXT NOT NULL,               -- 'YYYY-MM-DD'
      replaces_id      INTEGER REFERENCES mat_product_document(id),   -- Vorgängerversion
      withdrawn_on     TEXT,                        -- zurückgezogen ab diesem Tag
      uploaded_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      uploaded_by_name TEXT NOT NULL DEFAULT '',
      uploaded_at      TEXT NOT NULL,
      CHECK ((file_path IS NULL) <> (url IS NULL))
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_document_product ON mat_product_document(product_id)",
    # Jede Version hat höchstens einen Nachfolger – auch wenn zwei gleichzeitig „Neue Version“ drücken.
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_document_nachfolger ON mat_product_document(replaces_id) "
    "WHERE replaces_id IS NOT NULL",

    """CREATE TABLE IF NOT EXISTS mat_form (
      id          INTEGER PRIMARY KEY,
      category_id INTEGER REFERENCES mat_category(id),     -- generisch je Kategorie …
      product_id  INTEGER REFERENCES mat_product(id),      -- … oder spezifisch je Produkt
      version     INTEGER NOT NULL,
      title       TEXT NOT NULL DEFAULT '',
      valid_from  TEXT,                                    -- gesetzt beim ersten Aktivieren
      active      INTEGER NOT NULL DEFAULT 0,
      demo        INTEGER NOT NULL DEFAULT 0,
      created_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_at  TEXT NOT NULL,
      updated_at  TEXT NOT NULL,
      CHECK ((category_id IS NULL) <> (product_id IS NULL))
    )""",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_form_cat_version ON mat_form(category_id, version) WHERE category_id IS NOT NULL",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_form_prod_version ON mat_form(product_id, version) WHERE product_id IS NOT NULL",
    # Höchstens ein aktives Formular je Kategorie und je Produkt – die Datenbank sorgt dafür.
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_form_cat_aktiv ON mat_form(category_id) WHERE category_id IS NOT NULL AND active = 1",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_form_prod_aktiv ON mat_form(product_id) WHERE product_id IS NOT NULL AND active = 1",

    """CREATE TABLE IF NOT EXISTS mat_checklist_item (
      id             INTEGER PRIMARY KEY,
      form_id        INTEGER NOT NULL REFERENCES mat_form(id) ON DELETE CASCADE,
      group_name     TEXT NOT NULL DEFAULT '',
      position       INTEGER NOT NULL DEFAULT 0,
      label          TEXT NOT NULL,
      editor         TEXT NOT NULL CHECK (editor IN """ + _in(EDITOREN_1) + """),
      mandatory      INTEGER NOT NULL DEFAULT 1,
      expected_value TEXT NOT NULL DEFAULT '',
      is_critical    INTEGER NOT NULL DEFAULT 0
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_checklist_form ON mat_checklist_item(form_id, position)",

    """CREATE TABLE IF NOT EXISTS mat_folder (
      id              INTEGER PRIMARY KEY,
      parent_id       INTEGER REFERENCES mat_folder(id),
      name            TEXT NOT NULL,
      description     TEXT NOT NULL DEFAULT '',
      photo           TEXT NOT NULL DEFAULT '',      -- Datei unter media/material/{orig,web,thumb}
      kind            TEXT NOT NULL DEFAULT 'sonstiges' CHECK (kind IN """ + _in(ORDNERARTEN) + """),
      system_kind     TEXT CHECK (system_kind IN """ + _in(SYSTEMORDNER) + """),
      interval_months INTEGER CHECK (interval_months BETWEEN 1 AND 120),
      owner_user_id   INTEGER REFERENCES users(id) ON DELETE SET NULL,
      position        INTEGER NOT NULL DEFAULT 0,
      demo            INTEGER NOT NULL DEFAULT 0,
      created_at      TEXT NOT NULL,
      updated_at      TEXT NOT NULL,
      -- Systemordner hängen immer unter ihrer Gliederung.
      CHECK (system_kind IS NULL OR parent_id IS NOT NULL)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_folder_parent ON mat_folder(parent_id)",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_folder_system ON mat_folder(parent_id, system_kind) WHERE system_kind IS NOT NULL",

    """CREATE TABLE IF NOT EXISTS mat_item (
      id               INTEGER PRIMARY KEY,
      product_id       INTEGER NOT NULL REFERENCES mat_product(id),
      folder_id        INTEGER NOT NULL REFERENCES mat_folder(id),
      origin_folder_id INTEGER REFERENCES mat_folder(id) ON DELETE SET NULL,   -- Herkunft beim Sperren
      serial_no        TEXT NOT NULL,
      serial_generated INTEGER NOT NULL DEFAULT 0,  -- 1 = vom System vergeben (Hersteller hat keine)
      inventory_no     TEXT NOT NULL UNIQUE,        -- plattformweit eineindeutig, vom System vergeben
      manufactured_on  TEXT,                        -- 'YYYY-MM' oder 'YYYY-MM-DD'
      purchased_on     TEXT,
      first_use_on     TEXT,
      retire_by        TEXT,                        -- nur bei textilem Material: wirksames Lebensende
      retire_by_manual TEXT,                        -- vom Materialwart vorgezogen; retire_by = min(Rechnung, dieses)
      lock_state       TEXT NOT NULL DEFAULT 'frei' CHECK (lock_state IN """ + _in(SPERRZUSTAENDE) + """),
      lock_reason      TEXT NOT NULL DEFAULT '',
      next_due_on      TEXT,
      interval_months  INTEGER CHECK (interval_months BETWEEN 1 AND 120),
      assigned_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,      -- Oberfläche ab Phase 2
      qr_token         TEXT NOT NULL UNIQUE,
      notes            TEXT NOT NULL DEFAULT '',
      created_by       INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_at       TEXT NOT NULL,
      updated_at       TEXT NOT NULL
    )""",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_item_serial ON mat_item(product_id, serial_no COLLATE NOCASE)",
    "CREATE INDEX IF NOT EXISTS idx_mat_item_folder ON mat_item(folder_id)",
    "CREATE INDEX IF NOT EXISTS idx_mat_item_product ON mat_item(product_id)",
    "CREATE INDEX IF NOT EXISTS idx_mat_item_due ON mat_item(next_due_on)",

    """CREATE TABLE IF NOT EXISTS mat_round (
      id               INTEGER PRIMARY KEY,
      folder_id        INTEGER NOT NULL REFERENCES mat_folder(id),
      title            TEXT NOT NULL,
      opened_by        INTEGER REFERENCES users(id) ON DELETE SET NULL,
      opened_by_name   TEXT NOT NULL DEFAULT '',
      opened_on        TEXT NOT NULL,
      closed_on        TEXT,
      closed_by        INTEGER REFERENCES users(id) ON DELETE SET NULL,
      closed_by_name   TEXT NOT NULL DEFAULT '',
      protocol_id      TEXT UNIQUE,
      pdf_path         TEXT,
      pdf_sha256       TEXT,
      pdf_hashed_bytes INTEGER,
      file_sha256      TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_round_folder ON mat_round(folder_id)",

    """CREATE TABLE IF NOT EXISTS mat_round_item (
      round_id         INTEGER NOT NULL REFERENCES mat_round(id) ON DELETE CASCADE,
      item_id          INTEGER NOT NULL REFERENCES mat_item(id),
      excluded_reason  TEXT,                        -- gesetzt = mit Grund ausgenommen
      excluded_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      excluded_by_name TEXT NOT NULL DEFAULT '',
      excluded_at      TEXT,
      PRIMARY KEY (round_id, item_id)
    )""",

    """CREATE TABLE IF NOT EXISTS mat_inspection (
      id                     INTEGER PRIMARY KEY,
      item_id                INTEGER NOT NULL REFERENCES mat_item(id),
      round_id               INTEGER REFERENCES mat_round(id),
      protocol_id            TEXT UNIQUE,
      inspector_user_id      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      inspector_name         TEXT NOT NULL DEFAULT '',
      inspector_certificate  TEXT NOT NULL DEFAULT '',   -- Urkundennummer zum Prüfzeitpunkt
      form_id                INTEGER REFERENCES mat_form(id),
      form_version           INTEGER,
      inspected_on           TEXT NOT NULL,
      kind                   TEXT NOT NULL CHECK (kind IN """ + _in(PRUEFARTEN_1) + """),
      result                 TEXT CHECK (result IN """ + _in(ERGEBNISSE_1) + """),
      reason                 TEXT NOT NULL DEFAULT '',   -- Grund einer Sperre oder Aussonderung
      remarks                TEXT NOT NULL DEFAULT '',
      next_due_on            TEXT,
      signature_png          BLOB,                       -- Kopie der Profil-Unterschrift
      corrects_inspection_id INTEGER REFERENCES mat_inspection(id),
      documents_json         TEXT NOT NULL DEFAULT '[]', -- zum Prüfzeitpunkt gültige Produktdokumente
      completed_at           TEXT,                       -- abgeschlossen (Ergebnis wirkt)
      locked_at              TEXT,                       -- festgeschrieben (unveränderlich)
      pdf_path               TEXT,
      pdf_sha256             TEXT,                       -- aufgedruckter Wert
      pdf_hashed_bytes       INTEGER,                    -- N: so viele Bytes deckt der Wert ab
      file_sha256            TEXT,                       -- ganze Datei mit Stempel
      created_at             TEXT NOT NULL,
      updated_at             TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_inspection_item ON mat_inspection(item_id, inspected_on)",
    "CREATE INDEX IF NOT EXISTS idx_mat_inspection_round ON mat_inspection(round_id)",
    "CREATE INDEX IF NOT EXISTS idx_mat_inspection_form ON mat_inspection(form_id)",
    # Eine Reservierung ist der offene Entwurf eines Prüfers – höchstens einer je Artikel.
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_inspection_offen ON mat_inspection(item_id) WHERE completed_at IS NULL",

    """CREATE TABLE IF NOT EXISTS mat_inspection_result (
      id                INTEGER PRIMARY KEY,
      inspection_id     INTEGER NOT NULL REFERENCES mat_inspection(id) ON DELETE CASCADE,
      checklist_item_id INTEGER REFERENCES mat_checklist_item(id) ON DELETE SET NULL,
      position          INTEGER NOT NULL DEFAULT 0,
      group_name        TEXT NOT NULL DEFAULT '',
      checklist_text    TEXT NOT NULL,             -- Kopie: spätere Formularänderungen verfälschen nichts
      editor            TEXT NOT NULL,
      mandatory         INTEGER NOT NULL DEFAULT 0,
      expected_value    TEXT NOT NULL DEFAULT '',
      is_critical       INTEGER NOT NULL DEFAULT 0,
      finding           TEXT CHECK (finding IN """ + _in(BEFUNDE) + """),
      value             TEXT NOT NULL DEFAULT '',
      note              TEXT NOT NULL DEFAULT '',
      photo             TEXT NOT NULL DEFAULT ''   -- Pflicht bei Mangel
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_result_inspection ON mat_inspection_result(inspection_id, position)",

    """CREATE TABLE IF NOT EXISTS mat_inspection_attachment (
      id               INTEGER PRIMARY KEY,
      inspection_id    INTEGER NOT NULL REFERENCES mat_inspection(id) ON DELETE CASCADE,
      kind             TEXT NOT NULL CHECK (kind IN """ + _in(ANHANGARTEN) + """),
      title            TEXT NOT NULL DEFAULT '',
      file_path        TEXT NOT NULL,
      mime             TEXT NOT NULL DEFAULT '',
      pages            INTEGER,
      sha256           TEXT NOT NULL,
      uploaded_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      uploaded_by_name TEXT NOT NULL DEFAULT '',
      uploaded_at      TEXT NOT NULL,
      in_pdf           INTEGER NOT NULL DEFAULT 0
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_attachment_inspection ON mat_inspection_attachment(inspection_id)",

    """CREATE TABLE IF NOT EXISTS mat_folder_grant (
      id          INTEGER PRIMARY KEY,
      folder_id   INTEGER NOT NULL REFERENCES mat_folder(id) ON DELETE CASCADE,
      user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      permission  TEXT NOT NULL CHECK (permission IN """ + _in(FREIGABEN) + """),
      valid_until TEXT,
      granted_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_at  TEXT NOT NULL,
      -- Prüfrechte gibt es nur befristet.
      CHECK (permission <> 'pruefen' OR valid_until IS NOT NULL),
      UNIQUE (folder_id, user_id, permission)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_grant_user ON mat_folder_grant(user_id)",

    """CREATE TABLE IF NOT EXISTS mat_reminder_log (
      id      INTEGER PRIMARY KEY,
      item_id INTEGER NOT NULL REFERENCES mat_item(id) ON DELETE CASCADE,
      kind    TEXT NOT NULL CHECK (kind IN """ + _in(ERINNERUNGEN_1) + """),
      due_on  TEXT,                                -- Fälligkeit, auf die sich die Erinnerung bezieht
      sent_to TEXT NOT NULL DEFAULT '',
      sent_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_reminder_item ON mat_reminder_log(item_id, kind, due_on)",

    """CREATE TABLE IF NOT EXISTS mat_audit (
      id          INTEGER PRIMARY KEY,
      entity      TEXT NOT NULL,                   -- product, item, folder, inspection, document,
                                                   -- category, form, round, user
      entity_id   INTEGER NOT NULL,
      user_id     INTEGER REFERENCES users(id) ON DELETE SET NULL,
      user_name   TEXT NOT NULL DEFAULT '',
      action      TEXT NOT NULL,
      before_json TEXT,
      after_json  TEXT,
      created_at  TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_audit_entity ON mat_audit(entity, entity_id, id)",
    # Das Journal ist nur fortschreibbar. Gelöscht wird nichts, geändert wird nur die Nutzerkennung –
    # die setzt die Datenbank selbst auf NULL, wenn ein Konto gelöscht wird (der Name bleibt stehen).
    """CREATE TRIGGER IF NOT EXISTS mat_audit_unveraenderlich
       BEFORE UPDATE OF entity, entity_id, user_name, action, before_json, after_json, created_at ON mat_audit
       BEGIN SELECT RAISE(ABORT, 'Das Journal des Moduls Material ist unveränderlich.'); END""",
    """CREATE TRIGGER IF NOT EXISTS mat_audit_unloeschbar
       BEFORE DELETE ON mat_audit
       BEGIN SELECT RAISE(ABORT, 'Das Journal des Moduls Material ist unveränderlich.'); END""",
]

# Volltextindex für die Suche nach Teilnummern (Trigramme: findet auch „234“ in „M-001234“). Er ist
# eine Beschleunigung, keine Voraussetzung: Fehlt FTS5 oder der Trigramm-Zerleger (SQLite < 3.34),
# bleibt mat_meta.volltext auf 0 und die Suche fällt auf LIKE zurück (services/search.py).
VOLLTEXT = [
    """CREATE VIRTUAL TABLE IF NOT EXISTS mat_product_fts USING fts5(
         manufacturer, model, article_no, norm, content='mat_product', content_rowid='id', tokenize='trigram')""",
    """CREATE TRIGGER IF NOT EXISTS mat_product_fts_ai AFTER INSERT ON mat_product BEGIN
         INSERT INTO mat_product_fts(rowid, manufacturer, model, article_no, norm)
         VALUES (new.id, new.manufacturer, new.model, new.article_no, new.norm); END""",
    """CREATE TRIGGER IF NOT EXISTS mat_product_fts_ad AFTER DELETE ON mat_product BEGIN
         INSERT INTO mat_product_fts(mat_product_fts, rowid, manufacturer, model, article_no, norm)
         VALUES ('delete', old.id, old.manufacturer, old.model, old.article_no, old.norm); END""",
    """CREATE TRIGGER IF NOT EXISTS mat_product_fts_au AFTER UPDATE OF manufacturer, model, article_no, norm ON mat_product BEGIN
         INSERT INTO mat_product_fts(mat_product_fts, rowid, manufacturer, model, article_no, norm)
         VALUES ('delete', old.id, old.manufacturer, old.model, old.article_no, old.norm);
         INSERT INTO mat_product_fts(rowid, manufacturer, model, article_no, norm)
         VALUES (new.id, new.manufacturer, new.model, new.article_no, new.norm); END""",
    """CREATE VIRTUAL TABLE IF NOT EXISTS mat_item_fts USING fts5(
         serial_no, inventory_no, content='mat_item', content_rowid='id', tokenize='trigram')""",
    """CREATE TRIGGER IF NOT EXISTS mat_item_fts_ai AFTER INSERT ON mat_item BEGIN
         INSERT INTO mat_item_fts(rowid, serial_no, inventory_no) VALUES (new.id, new.serial_no, new.inventory_no); END""",
    """CREATE TRIGGER IF NOT EXISTS mat_item_fts_ad AFTER DELETE ON mat_item BEGIN
         INSERT INTO mat_item_fts(mat_item_fts, rowid, serial_no, inventory_no)
         VALUES ('delete', old.id, old.serial_no, old.inventory_no); END""",
    """CREATE TRIGGER IF NOT EXISTS mat_item_fts_au AFTER UPDATE OF serial_no, inventory_no ON mat_item BEGIN
         INSERT INTO mat_item_fts(mat_item_fts, rowid, serial_no, inventory_no)
         VALUES ('delete', old.id, old.serial_no, old.inventory_no);
         INSERT INTO mat_item_fts(rowid, serial_no, inventory_no) VALUES (new.id, new.serial_no, new.inventory_no); END""",
    "INSERT INTO mat_product_fts(mat_product_fts) VALUES ('rebuild')",
    "INSERT INTO mat_item_fts(mat_item_fts) VALUES ('rebuild')",
]

# --- Schritt 2: Prüfungen (Lieferung 2) ----------------------------------------------------------------
# mat_inspection in ihrer neuen Form: Prüfart „eingang“ und basis_inspection_id – eine Aussonderung, die
# aus einer Prüfung folgt, verweist auf diese. {name} ist beim Umbau zuerst mat_inspection_neu.
INSPECTION_2 = """CREATE TABLE {name} (
      id                     INTEGER PRIMARY KEY AUTOINCREMENT,
      item_id                INTEGER NOT NULL REFERENCES mat_item(id),
      round_id               INTEGER REFERENCES mat_round(id),
      protocol_id            TEXT UNIQUE,
      inspector_user_id      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      inspector_name         TEXT NOT NULL DEFAULT '',
      inspector_certificate  TEXT NOT NULL DEFAULT '',   -- Urkundennummer zum Prüfzeitpunkt
      form_id                INTEGER REFERENCES mat_form(id),
      form_version           INTEGER,
      inspected_on           TEXT NOT NULL,
      kind                   TEXT NOT NULL CHECK (kind IN """ + _in(PRUEFARTEN) + """),
      result                 TEXT CHECK (result IN """ + _in(ERGEBNISSE_1) + """),
      reason                 TEXT NOT NULL DEFAULT '',   -- Grund einer Sperre oder Aussonderung
      remarks                TEXT NOT NULL DEFAULT '',
      next_due_on            TEXT,
      signature_png          BLOB,                       -- Kopie der Profil-Unterschrift
      corrects_inspection_id INTEGER REFERENCES mat_inspection(id),
      basis_inspection_id    INTEGER REFERENCES mat_inspection(id),   -- Aussonderung: aus dieser Prüfung
      documents_json         TEXT NOT NULL DEFAULT '[]', -- zum Prüfzeitpunkt gültige Produktdokumente
      completed_at           TEXT,                       -- abgeschlossen (Ergebnis wirkt)
      locked_at              TEXT,                       -- festgeschrieben (unveränderlich)
      pdf_path               TEXT,
      pdf_sha256             TEXT,                       -- aufgedruckter Wert
      pdf_hashed_bytes       INTEGER,                    -- N: so viele Bytes deckt der Wert ab
      file_sha256            TEXT,                       -- ganze Datei mit Stempel
      created_at             TEXT NOT NULL,
      updated_at             TEXT NOT NULL
    )"""
ROUND_2 = """CREATE TABLE {name} (
      id               INTEGER PRIMARY KEY AUTOINCREMENT,
      folder_id        INTEGER NOT NULL REFERENCES mat_folder(id),
      title            TEXT NOT NULL,
      opened_by        INTEGER REFERENCES users(id) ON DELETE SET NULL,
      opened_by_name   TEXT NOT NULL DEFAULT '',
      opened_on        TEXT NOT NULL,
      closed_on        TEXT,
      closed_by        INTEGER REFERENCES users(id) ON DELETE SET NULL,
      closed_by_name   TEXT NOT NULL DEFAULT '',
      protocol_id      TEXT UNIQUE,
      pdf_path         TEXT,
      pdf_sha256       TEXT,
      pdf_hashed_bytes INTEGER,
      file_sha256      TEXT
    )"""
ROUND_INDIZES = ["CREATE INDEX IF NOT EXISTS idx_mat_round_folder ON mat_round(folder_id)"]
INSPECTION_INDIZES = [
    "CREATE INDEX IF NOT EXISTS idx_mat_inspection_item ON mat_inspection(item_id, inspected_on)",
    "CREATE INDEX IF NOT EXISTS idx_mat_inspection_round ON mat_inspection(round_id)",
    "CREATE INDEX IF NOT EXISTS idx_mat_inspection_form ON mat_inspection(form_id)",
    # Eine Reservierung ist der offene Entwurf eines Prüfers – höchstens einer je Artikel.
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_inspection_offen ON mat_inspection(item_id) WHERE completed_at IS NULL",
]


def _spalten(conn, tabelle):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({tabelle})")]


def _umbauen(conn, tabelle, sql, indizes, entitaet):
    """Eine Tabelle in neuer Form aufbauen, alle Zeilen behalten (Fremdschlüssel sind aus, siehe
    migrieren). Mit AUTOINCREMENT: Die nächste Kennung liegt über jeder je vergebenen – auch über
    gelöschten, die das Journal unter entitaet noch kennt."""
    alt = _spalten(conn, tabelle)
    conn.execute(f"DROP TABLE IF EXISTS {tabelle}_neu")
    conn.execute(sql.format(name=f"{tabelle}_neu"))
    neu = _spalten(conn, f"{tabelle}_neu")
    gemeinsam = ", ".join(s for s in alt if s in neu)
    conn.execute(f"INSERT INTO {tabelle}_neu ({gemeinsam}) SELECT {gemeinsam} FROM {tabelle}")
    conn.execute(f"DROP TABLE {tabelle}")
    conn.execute(f"ALTER TABLE {tabelle}_neu RENAME TO {tabelle}")
    for befehl in indizes:
        conn.execute(befehl)
    hoechste = max(conn.execute(f"SELECT COALESCE(MAX(id), 0) FROM {tabelle}").fetchone()[0],
                   conn.execute("SELECT COALESCE(MAX(entity_id), 0) FROM mat_audit WHERE entity = ?",
                                (entitaet,)).fetchone()[0])
    conn.execute("DELETE FROM sqlite_sequence WHERE name IN (?, ?)", (tabelle, f"{tabelle}_neu"))
    conn.execute("INSERT INTO sqlite_sequence (name, seq) VALUES (?, ?)", (tabelle, hoechste))


def _schritt_2(conn):
    """Prüfart „Eingangsprüfung“, Verweis auf die Prüfung hinter einer Aussonderung und Kennungen, die nie
    wiederkommen (Umbau von mat_inspection und mat_round, alle Zeilen bleiben), sowie
    mat_item.last_inspected_on: der Tag der letzten abgeschlossenen Prüfung. Fehlt er, hat der Artikel
    noch keine – sein Status ist „neu“."""
    vorher = _fk_verletzungen(conn)
    _umbauen(conn, "mat_round", ROUND_2, ROUND_INDIZES, "round")
    _umbauen(conn, "mat_inspection", INSPECTION_2, INSPECTION_INDIZES, "inspection")
    if "last_inspected_on" not in _spalten(conn, "mat_item"):
        conn.execute("ALTER TABLE mat_item ADD COLUMN last_inspected_on TEXT")
    # Was schon abgeschlossen ist, zählt (bis Lieferung 1 gab es nichts – die Zeile schadet nicht).
    conn.execute("UPDATE mat_item SET last_inspected_on = (SELECT MAX(x.inspected_on) FROM mat_inspection x "
                 "WHERE x.item_id = mat_item.id AND x.completed_at IS NOT NULL AND x.kind <> 'aussonderung') "
                 "WHERE last_inspected_on IS NULL")
    # Der Umbau darf keinen Verweis brechen. Was schon vorher verletzt war, ist nicht seine Sache und soll
    # den Start nicht für immer blockieren – gezählt wird nur, was neu dazukommt.
    neu_verletzt = _fk_verletzungen(conn) - vorher
    if neu_verletzt:
        raise sqlite3.IntegrityError(f"Fremdschlüssel nach dem Umbau verletzt: {sorted(neu_verletzt)[:5]}")


def _fk_verletzungen(conn, tabellen=("mat_round", "mat_round_item", "mat_inspection", "mat_inspection_result",
                                     "mat_inspection_attachment")):
    """Verletzte Fremdschlüssel in den Tabellen, die ein Umbau berührt: (Tabelle, Zeile, Ziel)."""
    out = set()
    for tabelle in tabellen:
        for r in conn.execute(f"PRAGMA foreign_key_check({tabelle})"):
            out.add((r[0], r[1], r[2]))
    return out


# --- Schritt 3: Dokumente an Kategorien ----------------------------------------------------------------
# Ein Dokument hängt an einem Produkt ODER an einer Kategorie; dann gilt es für alle Produkte darin und in
# ihren Unterkategorien (Pflegehinweise, allgemeine Anleitungen). product_id wird dafür nullbar – auch das
# geht in SQLite nur mit einer neuen Tabelle. Kennungen kommen wie bei Prüfungen nie wieder.
DOCUMENT_3 = """CREATE TABLE {name} (
      id               INTEGER PRIMARY KEY AUTOINCREMENT,
      product_id       INTEGER REFERENCES mat_product(id) ON DELETE CASCADE,
      category_id      INTEGER REFERENCES mat_category(id) ON DELETE CASCADE,
      kind             TEXT NOT NULL CHECK (kind IN """ + _in(DOKUMENTARTEN) + """),
      title            TEXT NOT NULL,
      file_path        TEXT,                        -- Datei unter media/material/dok
      url              TEXT,
      mime             TEXT NOT NULL DEFAULT '',
      size             INTEGER NOT NULL DEFAULT 0,
      sha256           TEXT NOT NULL DEFAULT '',
      version          TEXT NOT NULL DEFAULT '',
      valid_from       TEXT NOT NULL,               -- 'YYYY-MM-DD'
      replaces_id      INTEGER REFERENCES mat_product_document(id),   -- Vorgängerversion
      withdrawn_on     TEXT,                        -- zurückgezogen ab diesem Tag
      uploaded_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      uploaded_by_name TEXT NOT NULL DEFAULT '',
      uploaded_at      TEXT NOT NULL,
      CHECK ((file_path IS NULL) <> (url IS NULL)),
      CHECK ((product_id IS NULL) <> (category_id IS NULL))
    )"""
DOCUMENT_INDIZES = [
    "CREATE INDEX IF NOT EXISTS idx_mat_document_product ON mat_product_document(product_id)",
    "CREATE INDEX IF NOT EXISTS idx_mat_document_category ON mat_product_document(category_id)",
    # Jede Version hat höchstens einen Nachfolger – auch wenn zwei gleichzeitig „Neue Version“ drücken.
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_document_nachfolger ON mat_product_document(replaces_id) "
    "WHERE replaces_id IS NOT NULL",
]


def _schritt_3(conn):
    """Dokumente auch an Kategorien (Umbau von mat_product_document, alle Zeilen bleiben) und die Art
    „Pflegehinweis“."""
    tabellen = ("mat_product_document",)
    vorher = _fk_verletzungen(conn, tabellen)
    _umbauen(conn, "mat_product_document", DOCUMENT_3, DOCUMENT_INDIZES, "document")
    neu_verletzt = _fk_verletzungen(conn, tabellen) - vorher
    if neu_verletzt:
        raise sqlite3.IntegrityError(f"Fremdschlüssel nach dem Umbau verletzt: {sorted(neu_verletzt)[:5]}")


# Schritt 4: Meldungen fehlender Produkte – eine neue Tabelle, am Bestehenden ändert sich nichts.
SCHRITT_4 = [
    """CREATE TABLE IF NOT EXISTS mat_product_request (
      id               INTEGER PRIMARY KEY AUTOINCREMENT,
      manufacturer     TEXT NOT NULL,
      model            TEXT NOT NULL,
      article_no       TEXT NOT NULL DEFAULT '',
      -- wie mat_product.dedupe_key: So findet die Liste das Produkt, sobald es im Katalog steht.
      dedupe_key       TEXT NOT NULL,
      norm             TEXT NOT NULL DEFAULT '',
      category_id      INTEGER REFERENCES mat_category(id) ON DELETE SET NULL,   -- Vorschlag des Melders
      folder_id        INTEGER REFERENCES mat_folder(id) ON DELETE SET NULL,     -- wohin die Artikel sollen
      links_json       TEXT NOT NULL DEFAULT '[]',  -- Adressen: Hersteller, Gebrauchsanleitung, Händler
      photos_json      TEXT NOT NULL DEFAULT '[]',  -- Dateien unter media/material/{orig,web,thumb}
      note             TEXT NOT NULL DEFAULT '',
      status           TEXT NOT NULL DEFAULT 'offen' CHECK (status IN """ + _in(MELDUNGSSTATUS) + """),
      product_id       INTEGER REFERENCES mat_product(id) ON DELETE SET NULL,    -- das eingepflegte Produkt
      answer           TEXT NOT NULL DEFAULT '',    -- Antwort des Katalogpflegers; bei Ablehnung Pflicht
      created_by       INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_by_name  TEXT NOT NULL DEFAULT '',
      created_at       TEXT NOT NULL,
      resolved_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      resolved_by_name TEXT NOT NULL DEFAULT '',
      resolved_at      TEXT,
      CHECK ((status = 'offen') = (resolved_at IS NULL)),
      CHECK (status <> 'abgelehnt' OR answer <> '')
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_request_status ON mat_product_request(status, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_mat_request_creator ON mat_product_request(created_by)",
    "CREATE INDEX IF NOT EXISTS idx_mat_request_product ON mat_product_request(product_id)",
]


def _schritt_5(conn):
    """Prüfdurchgänge lassen sich abbrechen: mat_round.aborted."""
    if "aborted" not in _spalten(conn, "mat_round"):
        conn.execute("ALTER TABLE mat_round ADD COLUMN aborted INTEGER NOT NULL DEFAULT 0")


# Schritt 6 (Lieferung 3): Festschreiben, Berichtigung, Unterschriftsfelder, Sammelprotokoll.
# Spalten, die eine festgeschriebene Prüfung festhalten – alles außer inspector_user_id, die beim Löschen
# des Kontos auf NULL geht (Name, Urkundennummer und Unterschrift stehen ohnehin als Kopie in der Zeile).
_PRUEFUNG_FEST = ("item_id, round_id, protocol_id, inspector_name, inspector_certificate, form_id, form_version, "
                  "inspected_on, kind, result, reason, remarks, next_due_on, signature_png, corrects_inspection_id, "
                  "basis_inspection_id, documents_json, completed_at, locked_at, locked_login, correction_reason, "
                  "pdf_path, pdf_sha256, pdf_hashed_bytes, file_sha256, created_at, updated_at")
# Der Inhalt einer abgeschlossenen Prüfung – auch einer aus Lieferung 2, die noch kein Protokoll hat.
_PRUEFUNG_INHALT = ("item_id, round_id, inspector_name, inspector_certificate, form_id, form_version, inspected_on, kind, "
                    "result, reason, remarks, next_due_on, corrects_inspection_id, basis_inspection_id, documents_json, "
                    "completed_at, correction_reason, created_at")
_BEFUND_SPALTEN = ("inspection_id, position, group_name, checklist_text, editor, mandatory, expected_value, is_critical, "
                   "finding, value, note, photo, signature_png")
_ANHANG_SPALTEN = "inspection_id, kind, title, file_path, mime, pages, sha256, uploaded_by_name, uploaded_at, in_pdf"
_DURCHGANG_FEST = ("folder_id, title, opened_by_name, opened_on, closed_on, closed_by_name, protocol_id, pdf_path, "
                   "pdf_sha256, pdf_hashed_bytes, file_sha256, aborted, locked_at")
# Der Inhalt eines abgeschlossenen Durchgangs – auch eines aus Lieferung 2 ohne Sammelprotokoll.
_DURCHGANG_INHALT = "folder_id, title, opened_by_name, opened_on, closed_on, closed_by_name, aborted"
_FEST = "'Eine festgeschriebene Prüfung ist unveränderlich.'"
_ABGESCHLOSSEN = "'Eine abgeschlossene Prüfung ist unveränderlich.'"
_DURCHGANG_ZU = "'Ein abgeschlossener Prüfdurchgang ist unveränderlich.'"
_ELTERN_ZU = "EXISTS (SELECT 1 FROM mat_inspection x WHERE x.id = {}.inspection_id AND x.completed_at IS NOT NULL)"
_RUNDE_ZU = "EXISTS (SELECT 1 FROM mat_round r WHERE r.id = {}.round_id AND r.closed_on IS NOT NULL)"
# Eine andere, abgeschlossene Prüfung trägt schon diese Protokoll-ID oder berichtigt schon dasselbe Original.
_GLEICHE_EINDEUTIGE = (
    "((NEW.protocol_id IS NOT NULL AND EXISTS (SELECT 1 FROM mat_inspection x WHERE x.protocol_id = NEW.protocol_id "
    "AND x.id IS NOT NEW.id AND x.completed_at IS NOT NULL)) OR (NEW.corrects_inspection_id IS NOT NULL AND EXISTS "
    "(SELECT 1 FROM mat_inspection x WHERE x.corrects_inspection_id = NEW.corrects_inspection_id AND x.id IS NOT NEW.id "
    "AND x.completed_at IS NOT NULL)))")
_GLEICHE_RUNDEN_ID = ("(NEW.protocol_id IS NOT NULL AND EXISTS (SELECT 1 FROM mat_round r WHERE r.protocol_id = NEW.protocol_id "
                      "AND r.id IS NOT NEW.id AND r.closed_on IS NOT NULL))")
# INSERT OR REPLACE über die Kennung einer Zeile, die zu einer abgeschlossenen Prüfung gehört.
_ERSETZT_ZU = ("EXISTS (SELECT 1 FROM {} k JOIN mat_inspection x ON x.id = k.inspection_id "
               "WHERE k.id = NEW.id AND x.completed_at IS NOT NULL)")


def _trigger(name, wann, bedingung, meldung):
    return (f"CREATE TRIGGER IF NOT EXISTS {name} {wann} WHEN {bedingung} "
            f"BEGIN SELECT RAISE(ABORT, {meldung}); END")


TRIGGER_6 = [
    _trigger("mat_inspection_festgeschrieben", f"BEFORE UPDATE OF {_PRUEFUNG_FEST} ON mat_inspection",
             "OLD.locked_at IS NOT NULL", _FEST),
    _trigger("mat_inspection_abgeschlossen", f"BEFORE UPDATE OF {_PRUEFUNG_INHALT} ON mat_inspection",
             "OLD.completed_at IS NOT NULL", _ABGESCHLOSSEN),
    _trigger("mat_inspection_unloeschbar", "BEFORE DELETE ON mat_inspection", "OLD.completed_at IS NOT NULL",
             _ABGESCHLOSSEN),
    # Die Kontokennung des Prüfers darf nur auf NULL gehen (Konto gelöscht) – sonst dürfte ein anderes Konto die
    # Prüfung berichtigen, als hätte es sie gemacht.
    _trigger("mat_inspection_pruefer", "BEFORE UPDATE OF inspector_user_id ON mat_inspection",
             "OLD.completed_at IS NOT NULL AND NEW.inspector_user_id IS NOT NULL "
             "AND NEW.inspector_user_id IS NOT OLD.inspector_user_id", _ABGESCHLOSSEN),
    # INSERT OR REPLACE löscht ohne Lösch-Trigger (recursive_triggers ist aus) – deshalb auch beim Einfügen prüfen.
    _trigger("mat_inspection_ersetzen", "BEFORE INSERT ON mat_inspection",
             "EXISTS (SELECT 1 FROM mat_inspection x WHERE x.id = NEW.id AND x.completed_at IS NOT NULL) OR "
             + _GLEICHE_EINDEUTIGE, _ABGESCHLOSSEN),
    # Ebenso über die eindeutigen Spalten: Eine Protokoll-ID oder ein Berichtigungsverweis, den schon eine
    # abgeschlossene Prüfung trägt, ließe die andere per OR REPLACE verschwinden.
    _trigger("mat_inspection_eindeutig", "BEFORE UPDATE OF protocol_id, corrects_inspection_id ON mat_inspection",
             _GLEICHE_EINDEUTIGE, _ABGESCHLOSSEN),
    # Nichts kommt nachträglich in einen abgeschlossenen Durchgang.
    _trigger("mat_inspection_in_runde", "BEFORE INSERT ON mat_inspection",
             "NEW.round_id IS NOT NULL AND " + _RUNDE_ZU.format("NEW"), _DURCHGANG_ZU),
    _trigger("mat_inspection_runde_wechsel", "BEFORE UPDATE OF round_id ON mat_inspection",
             "NEW.round_id IS NOT NULL AND " + _RUNDE_ZU.format("NEW"), _DURCHGANG_ZU),
    _trigger("mat_result_aendern", f"BEFORE UPDATE OF {_BEFUND_SPALTEN} ON mat_inspection_result",
             _ELTERN_ZU.format("OLD") + " OR " + _ELTERN_ZU.format("NEW"), _ABGESCHLOSSEN),
    _trigger("mat_result_neu", "BEFORE INSERT ON mat_inspection_result",
             _ELTERN_ZU.format("NEW") + " OR " + _ERSETZT_ZU.format("mat_inspection_result"), _ABGESCHLOSSEN),
    _trigger("mat_result_loeschen", "BEFORE DELETE ON mat_inspection_result", _ELTERN_ZU.format("OLD"), _ABGESCHLOSSEN),
    _trigger("mat_attachment_aendern", f"BEFORE UPDATE OF {_ANHANG_SPALTEN} ON mat_inspection_attachment",
             _ELTERN_ZU.format("OLD") + " OR " + _ELTERN_ZU.format("NEW"), _ABGESCHLOSSEN),
    _trigger("mat_attachment_neu", "BEFORE INSERT ON mat_inspection_attachment",
             _ELTERN_ZU.format("NEW") + " OR " + _ERSETZT_ZU.format("mat_inspection_attachment"), _ABGESCHLOSSEN),
    _trigger("mat_attachment_loeschen", "BEFORE DELETE ON mat_inspection_attachment", _ELTERN_ZU.format("OLD"),
             _ABGESCHLOSSEN),
    _trigger("mat_round_festgeschrieben", f"BEFORE UPDATE OF {_DURCHGANG_FEST} ON mat_round",
             "OLD.locked_at IS NOT NULL", _DURCHGANG_ZU),
    _trigger("mat_round_abgeschlossen", f"BEFORE UPDATE OF {_DURCHGANG_INHALT} ON mat_round",
             "OLD.closed_on IS NOT NULL", _DURCHGANG_ZU),
    _trigger("mat_round_unloeschbar", "BEFORE DELETE ON mat_round", "OLD.closed_on IS NOT NULL", _DURCHGANG_ZU),
    _trigger("mat_round_ersetzen", "BEFORE INSERT ON mat_round",
             "EXISTS (SELECT 1 FROM mat_round r WHERE r.id = NEW.id AND r.closed_on IS NOT NULL) OR "
             + _GLEICHE_RUNDEN_ID, _DURCHGANG_ZU),
    _trigger("mat_round_eindeutig", "BEFORE UPDATE OF protocol_id ON mat_round", _GLEICHE_RUNDEN_ID, _DURCHGANG_ZU),
    _trigger("mat_round_item_aendern",
             "BEFORE UPDATE OF round_id, item_id, excluded_reason, excluded_by_name, excluded_at ON mat_round_item",
             _RUNDE_ZU.format("OLD") + " OR " + _RUNDE_ZU.format("NEW"), _DURCHGANG_ZU),
    _trigger("mat_round_item_neu", "BEFORE INSERT ON mat_round_item", _RUNDE_ZU.format("NEW"), _DURCHGANG_ZU),
    _trigger("mat_round_item_loeschen", "BEFORE DELETE ON mat_round_item", _RUNDE_ZU.format("OLD"), _DURCHGANG_ZU),
]


def _schritt_6(conn):
    """Lieferung 3: Spalten fürs Festschreiben und Berichtigen, Indizes für die Prüfseite, Trigger."""
    neu = [("mat_inspection", "locked_login", "TEXT NOT NULL DEFAULT ''"),
           ("mat_inspection", "correction_reason", "TEXT NOT NULL DEFAULT ''"),
           ("mat_inspection_result", "signature_png", "BLOB"),
           ("mat_round", "locked_at", "TEXT")]
    for tabelle, spalte, art in neu:
        if spalte not in _spalten(conn, tabelle):
            conn.execute(f"ALTER TABLE {tabelle} ADD COLUMN {spalte} {art}")
    for sql in [
        # Eine Prüfung wird höchstens einmal berichtigt (auch der Entwurf der Berichtigung zählt);
        # wer weiter korrigieren will, berichtigt die Berichtigung.
        "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_inspection_berichtigt ON mat_inspection(corrects_inspection_id) "
        "WHERE corrects_inspection_id IS NOT NULL",
        "CREATE INDEX IF NOT EXISTS idx_mat_inspection_basis ON mat_inspection(basis_inspection_id) "
        "WHERE basis_inspection_id IS NOT NULL",
        # Die Prüfseite sucht ein hochgeladenes PDF über seine Prüfsummen.
        "CREATE INDEX IF NOT EXISTS idx_mat_inspection_datei ON mat_inspection(file_sha256) WHERE file_sha256 IS NOT NULL",
        "CREATE INDEX IF NOT EXISTS idx_mat_inspection_inhalt ON mat_inspection(pdf_sha256) WHERE pdf_sha256 IS NOT NULL",
        "CREATE INDEX IF NOT EXISTS idx_mat_round_datei ON mat_round(file_sha256) WHERE file_sha256 IS NOT NULL",
        "CREATE INDEX IF NOT EXISTS idx_mat_round_inhalt ON mat_round(pdf_sha256) WHERE pdf_sha256 IS NOT NULL",
    ] + TRIGGER_6:
        conn.execute(sql)


RECALL_7 = """CREATE TABLE IF NOT EXISTS mat_recall (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  -- Ein Rückruf gehört zu genau einem Produkt; ohne Produkt (gelöscht, also ohne Artikel) hat er keinen Sinn mehr.
  product_id      INTEGER NOT NULL REFERENCES mat_product(id) ON DELETE CASCADE,
  title           TEXT NOT NULL CHECK (title <> ''),
  description     TEXT NOT NULL DEFAULT '',    -- was betroffen ist und was zu tun ist (Empfehlung des Herstellers)
  url             TEXT NOT NULL DEFAULT '',    -- Meldung des Herstellers
  serials         TEXT NOT NULL DEFAULT '',    -- betroffene Seriennummern, eine je Zeile; leer = alle Artikel
  created_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
  created_by_name TEXT NOT NULL DEFAULT '',
  created_at      TEXT NOT NULL,
  closed_at       TEXT,                        -- beendet: kein Hinweis mehr an den Artikeln, bleibt am Produkt sichtbar
  closed_by       INTEGER REFERENCES users(id) ON DELETE SET NULL,
  closed_by_name  TEXT NOT NULL DEFAULT '',
  close_note      TEXT NOT NULL DEFAULT '',
  mailed_at       TEXT,                        -- Benachrichtigung verschickt (Zeitpunkt, Zahl, Fehlschläge)
  mail_count      INTEGER NOT NULL DEFAULT 0,
  mail_failed     INTEGER NOT NULL DEFAULT 0
)"""


def _uid_trigger(tabelle):
    return (f"CREATE TRIGGER IF NOT EXISTS trg_{tabelle}_uid AFTER INSERT ON {tabelle} WHEN NEW.uid IS NULL "
            f"BEGIN UPDATE {tabelle} SET uid = lower(hex(randomblob(16))) WHERE id = NEW.id; END")


def _schritt_7(conn):
    """Lieferung 4: Rückrufe (mat_recall) und dauerhafte Kennungen für den Katalogaustausch (uid)."""
    conn.execute(RECALL_7)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_mat_recall_product ON mat_recall(product_id, closed_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_mat_recall_offen ON mat_recall(closed_at, created_at)")
    for tabelle in ("mat_category", "mat_product"):
        if "uid" not in _spalten(conn, tabelle):
            conn.execute(f"ALTER TABLE {tabelle} ADD COLUMN uid TEXT")
        conn.execute(f"UPDATE {tabelle} SET uid = lower(hex(randomblob(16))) WHERE uid IS NULL")
        conn.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS ux_{tabelle}_uid ON {tabelle}(uid)")
        conn.execute(_uid_trigger(tabelle))


# --- Schritt 8 (Phase 2 · Lieferung 1): Freigaben je Ordner ---------------------------------------------------------
_KEINE_SYSTEMFREIGABE = "'Freigaben gibt es nicht für „Gesperrt“ und „Ausgesondert“ – sie gelten über die Gliederung.'"
_FREIGABE_DATUM = "'Enddatum einer Freigabe: JJJJ-MM-TT.'"
_SYSTEMORDNER_NEU = "(SELECT system_kind FROM mat_folder WHERE id = NEW.folder_id) IS NOT NULL"
_DATUM_FALSCH = ("NEW.valid_until IS NOT NULL AND NEW.valid_until NOT GLOB "
                 "'[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'")
GLOBAL_SEARCH_8 = """CREATE TABLE IF NOT EXISTS mat_global_search (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER REFERENCES users(id) ON DELETE SET NULL,
  user_name  TEXT NOT NULL DEFAULT '',
  art        TEXT NOT NULL CHECK (art IN ('suche', 'qr', 'dublette')),
  anfrage    TEXT NOT NULL,                -- Normalform der Seriennummer; bei „qr“ die Inventarnummer
  treffer    INTEGER NOT NULL,
  item_ids   TEXT NOT NULL DEFAULT '[]',   -- Kennungen der Treffer (JSON)
  created_at TEXT NOT NULL
)"""
# Indizes und Trigger an mat_folder_grant (Schritt 9 legt sie nach dem Neuaufbau wieder an).
GRANT_8 = [
    "CREATE INDEX IF NOT EXISTS idx_mat_grant_folder ON mat_folder_grant(folder_id)",
    # Je Konto und Ordner höchstens ein Grundrecht (lesen ODER verwalten) und höchstens eine Prüffreigabe (UNIQUE aus
    # Schritt 1).
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_grant_grundrecht ON mat_folder_grant(folder_id, user_id) "
    "WHERE permission IN ('lesen', 'verwalten')",
    _trigger("mat_grant_systemordner", "BEFORE INSERT ON mat_folder_grant", _SYSTEMORDNER_NEU, _KEINE_SYSTEMFREIGABE),
    _trigger("mat_grant_systemordner_aendern", "BEFORE UPDATE OF folder_id ON mat_folder_grant", _SYSTEMORDNER_NEU,
             _KEINE_SYSTEMFREIGABE),
    _trigger("mat_grant_datum", "BEFORE INSERT ON mat_folder_grant", _DATUM_FALSCH, _FREIGABE_DATUM),
    _trigger("mat_grant_datum_aendern", "BEFORE UPDATE OF valid_until ON mat_folder_grant", _DATUM_FALSCH,
             _FREIGABE_DATUM),
]
SCHRITT_8 = GRANT_8 + [
    GLOBAL_SEARCH_8,
    "CREATE INDEX IF NOT EXISTS idx_mat_global_search_zeit ON mat_global_search(created_at)",
    # Filter über die Heimat, globale Suche (exakt, ohne Groß/klein) und Medien je Datei.
    "CREATE INDEX IF NOT EXISTS idx_mat_item_serie_nocase ON mat_item(serial_no COLLATE NOCASE)",
    "CREATE INDEX IF NOT EXISTS idx_mat_item_origin ON mat_item(origin_folder_id) WHERE origin_folder_id IS NOT NULL",
    "CREATE INDEX IF NOT EXISTS idx_mat_item_assigned ON mat_item(assigned_user_id) WHERE assigned_user_id IS NOT NULL",
    "CREATE INDEX IF NOT EXISTS idx_mat_folder_photo ON mat_folder(photo) WHERE photo <> ''",
    "CREATE INDEX IF NOT EXISTS idx_mat_product_image ON mat_product(image) WHERE image <> ''",
    "CREATE INDEX IF NOT EXISTS idx_mat_result_photo ON mat_inspection_result(photo) WHERE photo <> ''",
    "CREATE INDEX IF NOT EXISTS idx_mat_attachment_file ON mat_inspection_attachment(file_path)",
]
MIGRATION_8 = "Migration Schritt 8"
# Grundrecht und Notiz je Stufe aus Phase 1 – die Verwaltung (recht_verwaltung = 2) sieht ohnehin alles.
_PHASE_1 = {2: ("verwalten", "aus Phase 1: Stufe Verwaltung"), 1: ("lesen", "aus Phase 1: Stufe Mitglied")}
NOTIZ_PRUEFER_8 = "aus Phase 1: Häkchen Prüfer"


def _jetzt():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _journal_8(conn, entity, entity_id, action, vorher, nachher, wer=MIGRATION_8):
    """Ein Journaleintrag der Migration – direkt über die Verbindung, ohne Anfrage und ohne Konto."""
    def text(d):
        return json.dumps(d, ensure_ascii=False, sort_keys=True, default=str) if d is not None else None
    conn.execute("INSERT INTO mat_audit (entity, entity_id, user_id, user_name, action, before_json, after_json, "
                 "created_at) VALUES (?,?,NULL,?,?,?,?,?)",
                 (entity, entity_id, wer, action, text(vorher), text(nachher), _jetzt()))


def _schritt_8(conn):
    """Phase 2 · Lieferung 1: Schema der Freigaben und des Suchprotokolls, Kontoverweise, die Freigaben aus Phase 1
    und die Bereinigung der Altfälle (siehe oben). Wiederholbar."""
    if "mat_ref" not in _spalten(conn, "users"):              # legt sonst app/db.py an (MIGRATIONS)
        conn.execute("ALTER TABLE users ADD COLUMN mat_ref TEXT")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_users_mat_ref ON users(mat_ref) WHERE mat_ref IS NOT NULL")
    # 128 Bit Zufall je Konto; neue Konten bekommen ihn beim ersten Journaleintrag (journal.konto_ref).
    conn.execute("UPDATE users SET mat_ref = lower(hex(randomblob(16))) WHERE mat_ref IS NULL OR mat_ref = ''")
    spalten = _spalten(conn, "mat_folder_grant")
    if "note" not in spalten:
        conn.execute("ALTER TABLE mat_folder_grant ADD COLUMN note TEXT NOT NULL DEFAULT ''")
    if "updated_at" not in spalten:
        conn.execute("ALTER TABLE mat_folder_grant ADD COLUMN updated_at TEXT")
    for sql in SCHRITT_8:
        conn.execute(sql)
    # Seit Schritt 9 entstehen dauerhafte Prüffreigaben – dafür muss das CHECK „Prüfrechte nur befristet“ aus Schritt 1
    # vorher weg (sonst verwürfe INSERT OR IGNORE die Zeile stillschweigend). Schritt 9 findet die Tabelle dann schon
    # umgebaut vor.
    _grant_ohne_prueffrist(conn)
    _freigaben_aus_phase_1(conn)
    _altfaelle_bereinigen(conn)


def _freigaben_aus_phase_1(conn):
    """Status quo erhalten (5.3): Stufe 1 → lesen, Stufe 2 → verwalten an jeder vorhandenen obersten Gliederung,
    dauerhaft; jedes Konto mit Häkchen „Prüfer“ (auch Stufe 2 und die Verwaltung) dazu eine Prüffreigabe – seit der
    Nachbesserung (Schritt 9) dauerhaft, wo das Konto dort ein Grundrecht bekommt oder Plattform-Verwaltung ist; nur
    Konten ohne Stufe aus Phase 1 (externe Prüfer) bekommen sie bis zum 31.12. des Folgejahres, höchstens 24 Monate.
    Sie wirkt erst mit Urkundennummer. Je eingefügter Zeile ein Journaleintrag am Ordner – mit Kontoverweis, ohne
    Notiz."""
    from . import services as dienste
    from .services.interval import plus_monate
    tag = dienste.heute()
    bis = min(f"{tag.year + 1}-12-31", plus_monate(tag, 24).isoformat())
    gliederungen = [r[0] for r in conn.execute("SELECT id FROM mat_folder WHERE parent_id IS NULL AND kind = 'gliederung' "
                                               "AND system_kind IS NULL ORDER BY id")]
    if not gliederungen:
        return
    jetzt = _jetzt()
    for uid, ref, verwaltung, material, pruefer in conn.execute(
            "SELECT id, mat_ref, recht_verwaltung, recht_material, mat_pruefer FROM users ORDER BY id").fetchall():
        freigaben = []
        if int(verwaltung or 0) < 2 and int(material or 0) in _PHASE_1:
            recht, notiz = _PHASE_1[int(material)]
            freigaben.append((recht, None, notiz))
        if pruefer:
            mit_grund = bool(freigaben) or int(verwaltung or 0) >= 2
            freigaben.append(("pruefen", None if mit_grund else bis, NOTIZ_PRUEFER_8))
        for gid in gliederungen:
            for recht, ende, notiz in freigaben:
                vorher = conn.total_changes
                cur = conn.execute("INSERT OR IGNORE INTO mat_folder_grant (folder_id, user_id, permission, valid_until, "
                                   "granted_by, created_at, note) VALUES (?,?,?,?,NULL,?,?)",
                                   (gid, uid, recht, ende, jetzt, notiz))
                if conn.total_changes > vorher:
                    _journal_8(conn, "folder", gid, "freigabe_erteilt", None,
                               {"freigabe": cur.lastrowid, "konto": {"ref": ref}, "recht": recht, "bis": ende})


def _altfaelle_bereinigen(conn):
    """5.4: Gesperrte und verlorene Artikel, die im Systemordner einer anderen Gliederung liegen als ihre Heimat,
    kommen nach „Gesperrt“ der Gliederung ihrer Heimat. Offene Zeilen offener Durchgänge, deren Heimat nicht im Zweig
    des Durchgangs liegt, werden ausgenommen; offene Entwürfe dazu verlieren den Durchgang. Ausgesonderte aus Phase 1
    bleiben ohne Herkunft und gehören zu ihrer Gliederung. Journal mit „Migration Schritt 8“."""
    ordner = {r[0]: {"parent_id": r[1], "name": r[2], "kind": r[3], "system_kind": r[4]}
              for r in conn.execute("SELECT id, parent_id, name, kind, system_kind FROM mat_folder")}
    kinder = {}
    for fid, o in ordner.items():
        kinder.setdefault(o["parent_id"], []).append(fid)

    def kette(fid):
        out = []
        while fid is not None and fid in ordner and fid not in out:
            out.append(fid)
            fid = ordner[fid]["parent_id"]
        return out

    def gliederung(fid):
        return next((x for x in kette(fid) if ordner[x]["kind"] == "gliederung" and not ordner[x]["system_kind"]), None)

    def pfad_text(fid):
        return " / ".join(ordner[x]["name"] for x in reversed(kette(fid)))

    def zweig(fid):
        gesehen, offen = set(), [fid]
        while offen:
            x = offen.pop()
            if x not in gesehen:
                gesehen.add(x)
                offen.extend(kinder.get(x, ()))
        return gesehen

    jetzt = _jetzt()
    for iid, folder_id, origin in conn.execute(
            "SELECT id, folder_id, origin_folder_id FROM mat_item WHERE lock_state IN ('gesperrt', 'verloren') "
            "AND origin_folder_id IS NOT NULL ORDER BY id").fetchall():
        hier = ordner.get(folder_id)
        if not hier or not hier["system_kind"] or origin not in ordner:
            continue
        ziel_gl = gliederung(origin)
        if ziel_gl is None or ziel_gl == hier["parent_id"]:
            continue
        ziel = next((k for k in kinder.get(ziel_gl, ()) if ordner[k]["system_kind"] == "gesperrt"), None)
        if ziel is None:
            continue
        conn.execute("UPDATE mat_item SET folder_id = ?, updated_at = ? WHERE id = ?", (ziel, jetzt, iid))
        _journal_8(conn, "item", iid, "verschoben", {"folder_id": folder_id, "ordner": pfad_text(folder_id)},
                   {"folder_id": ziel, "ordner": pfad_text(ziel), "grund": "Bereinigung Schritt 8"})

    grund = "verschoben (Bereinigung Schritt 8)"
    for rid, rfid in conn.execute("SELECT id, folder_id FROM mat_round WHERE closed_on IS NULL ORDER BY id").fetchall():
        im_zweig = zweig(rfid)
        zeilen = conn.execute(
            "SELECT i.id, i.lock_state, i.folder_id, i.origin_folder_id FROM mat_round_item ri "
            "JOIN mat_item i ON i.id = ri.item_id WHERE ri.round_id = ? AND ri.excluded_reason IS NULL "
            "AND NOT EXISTS (SELECT 1 FROM mat_inspection x WHERE x.round_id = ri.round_id AND x.item_id = ri.item_id "
            "AND x.completed_at IS NOT NULL) ORDER BY i.id", (rid,)).fetchall()
        for iid, sperre, folder_id, origin in zeilen:
            heimat = origin if sperre != "frei" and origin else folder_id
            if heimat in im_zweig:
                continue
            conn.execute("UPDATE mat_round_item SET excluded_reason = ?, excluded_by = NULL, excluded_by_name = 'System', "
                         "excluded_at = ? WHERE round_id = ? AND item_id = ?", (grund, jetzt, rid, iid))
            _journal_8(conn, "round", rid, "ausgenommen", None, {"item_id": iid, "grund": grund})
            for (xid,) in conn.execute("SELECT id FROM mat_inspection WHERE round_id = ? AND item_id = ? "
                                       "AND completed_at IS NULL", (rid, iid)).fetchall():
                conn.execute("UPDATE mat_inspection SET round_id = NULL WHERE id = ?", (xid,))
                _journal_8(conn, "inspection", xid, "geaendert", {"round_id": rid}, {"round_id": None})


# --- Schritt 9 (Phase 2 · Lieferung 1, Nachbesserung vom 18.10.2026): Prüffreigaben dauerhaft mit Grundrecht -----
# mat_folder_grant ohne das CHECK „Prüfrechte nur befristet“ aus Schritt 1, sonst wie bisher: die Spalten aus Schritt 1
# und 8 in derselben Reihenfolge, ein UNIQUE je Ordner, Konto und Recht, Kennungen ohne AUTOINCREMENT. {name} ist beim
# Umbau zuerst mat_folder_grant_neu. Ob eine Prüffreigabe ohne Ende sein darf, entscheidet der Dienst (nur mit
# Grundrecht am Anker, freigaben.py), ob sie wirkt, die Sicht (rechte.py).
GRANT_9 = """CREATE TABLE {name} (
      id          INTEGER PRIMARY KEY,
      folder_id   INTEGER NOT NULL REFERENCES mat_folder(id) ON DELETE CASCADE,
      user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      permission  TEXT NOT NULL CHECK (permission IN """ + _in(FREIGABEN) + """),
      valid_until TEXT,                         -- leer: dauerhaft (prüfen nur zusammen mit einem Grundrecht)
      granted_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_at  TEXT NOT NULL,
      note        TEXT NOT NULL DEFAULT '',
      updated_at  TEXT,
      UNIQUE (folder_id, user_id, permission)
    )"""
GRANT_INDIZES = ["CREATE INDEX IF NOT EXISTS idx_mat_grant_user ON mat_folder_grant(user_id)"] + GRANT_8
# Das CHECK aus Schritt 1, wie es in sqlite_master steht (Groß/klein und Leerraum egal).
_NUR_BEFRISTET = re.compile(r"permission\s*<>\s*'pruefen'\s+or\s+valid_until\s+is\s+not\s+null", re.IGNORECASE)
MIGRATION_9 = "Migration Schritt 9"


def _grant_ohne_prueffrist(conn):
    """mat_folder_grant ohne das CHECK „Prüfrechte nur befristet“ neu aufbauen – nur, solange es noch da ist (sonst
    nichts). Verfahren wie Schritt 2 (Fremdschlüssel sind aus, siehe migrieren; legacy_alter_table braucht es nicht,
    denn kein Trigger und keine Sicht einer anderen Tabelle nennt mat_folder_grant): neue Tabelle, alle Zeilen
    kopieren, alte löschen, umbenennen. Mit der alten Tabelle gehen ihre Indizes und Trigger – sie entstehen danach
    genau so wieder, wie sie in sqlite_master standen, dazu die bekannten aus Schritt 1 und 8, falls einer fehlte. Fehlt
    danach eine Zeile oder bricht ein Verweis, bricht die Migration ab (die Transaktion rollt zurück).

    Seit Schritt 11 verweist auch mat_reminder_log.grant_id auf mat_folder_grant: Ein künftiger Neuaufbau dieser Tabelle
    muss das bedenken (Fremdschlüssel aus, Kennungen behalten). Auf den Wegen 7→11 und frisch läuft dieser Schritt vor
    Schritt 11 und findet noch das alte Log ohne diesen Verweis vor."""
    tabelle = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
                           ("mat_folder_grant",)).fetchone()
    if not tabelle or not _NUR_BEFRISTET.search(tabelle[0] or ""):
        return False
    vorher = _fk_verletzungen(conn, ("mat_folder_grant",))
    zahl = conn.execute("SELECT COUNT(*) FROM mat_folder_grant").fetchone()[0]
    begleiter = [r[0] for r in conn.execute(
        "SELECT sql FROM sqlite_master WHERE tbl_name = 'mat_folder_grant' AND type IN ('index', 'trigger') "
        "AND sql IS NOT NULL ORDER BY type, name")]
    alt = _spalten(conn, "mat_folder_grant")
    conn.execute("DROP TABLE IF EXISTS mat_folder_grant_neu")
    conn.execute(GRANT_9.format(name="mat_folder_grant_neu"))
    neu = _spalten(conn, "mat_folder_grant_neu")
    if any(s not in neu for s in alt):
        raise sqlite3.IntegrityError(f"mat_folder_grant hat unbekannte Spalten: {[s for s in alt if s not in neu]}")
    spalten = ", ".join(alt)
    conn.execute(f"INSERT INTO mat_folder_grant_neu ({spalten}) SELECT {spalten} FROM mat_folder_grant")
    conn.execute("DROP TABLE mat_folder_grant")
    conn.execute("ALTER TABLE mat_folder_grant_neu RENAME TO mat_folder_grant")
    for befehl in begleiter + GRANT_INDIZES:
        conn.execute(befehl)
    if conn.execute("SELECT COUNT(*) FROM mat_folder_grant").fetchone()[0] != zahl:
        raise sqlite3.IntegrityError("mat_folder_grant: Beim Neuaufbau fehlen Zeilen.")
    neu_verletzt = _fk_verletzungen(conn, ("mat_folder_grant",)) - vorher
    if neu_verletzt:
        raise sqlite3.IntegrityError(f"Fremdschlüssel nach dem Umbau verletzt: {sorted(neu_verletzt)[:5]}")
    return True


def _pruefer_aus_phase_1_dauerhaft(conn):
    """Die Prüffreigaben, die Schritt 8 aus dem Häkchen „Prüfer“ gemacht hat, werden dauerhaft, wo das Konto am Anker
    oder darüber heute ein Grundrecht hat oder Plattform-Verwaltung ist – externe Prüfer behalten ihr Ende. Nur
    unveränderte: ohne vergebendes Konto, mit der Notiz aus Schritt 8, mit dem Journaleintrag „freigabe_erteilt“ von
    „Migration Schritt 8“, ohne Änderung seitdem (updated_at leer, kein „freigabe_geaendert“). Je Zeile ein
    Journaleintrag „Migration Schritt 9“ am Ordner, das Konto nur als Verweis."""
    from . import services as dienste
    heute = dienste.heute().isoformat()
    kandidaten = conn.execute(
        "SELECT g.id, g.folder_id, g.user_id, g.valid_until, u.mat_ref, u.recht_verwaltung FROM mat_folder_grant g "
        "JOIN users u ON u.id = g.user_id WHERE g.permission = 'pruefen' AND g.valid_until IS NOT NULL "
        "AND g.granted_by IS NULL AND g.note = ? AND g.updated_at IS NULL "
        "AND EXISTS (SELECT 1 FROM mat_audit a WHERE a.entity = 'folder' AND a.entity_id = g.folder_id "
        "AND a.action = 'freigabe_erteilt' AND a.user_id IS NULL AND a.user_name = ? "
        "AND json_extract(a.after_json, '$.freigabe') = g.id) "
        "AND NOT EXISTS (SELECT 1 FROM mat_audit a WHERE a.entity = 'folder' AND a.entity_id = g.folder_id "
        "AND a.action = 'freigabe_geaendert' AND json_extract(a.after_json, '$.freigabe') = g.id) ORDER BY g.id",
        (NOTIZ_PRUEFER_8, MIGRATION_8)).fetchall()
    if not kandidaten:
        return
    eltern = dict(conn.execute("SELECT id, parent_id FROM mat_folder").fetchall())
    grund = {}
    for uid, fid in conn.execute("SELECT user_id, folder_id FROM mat_folder_grant WHERE permission IN ('lesen', "
                                 "'verwalten') AND (valid_until IS NULL OR valid_until >= ?)", (heute,)):
        grund.setdefault(uid, set()).add(fid)

    def kette(fid):
        out = []
        while fid is not None and fid not in out:
            out.append(fid)
            fid = eltern.get(fid)
        return out

    jetzt = _jetzt()
    for gid, fid, uid, bis, ref, verwaltung in kandidaten:
        if int(verwaltung or 0) < 2 and not grund.get(uid, set()) & set(kette(fid)):
            continue
        if not ref:                                   # Schritt 8 gab jedem Konto einen – nur zur Sicherheit
            ref = conn.execute("SELECT lower(hex(randomblob(16)))").fetchone()[0]
            conn.execute("UPDATE users SET mat_ref = ? WHERE id = ?", (ref, uid))
        conn.execute("UPDATE mat_folder_grant SET valid_until = NULL, updated_at = ? WHERE id = ?", (jetzt, gid))
        spur = {"freigabe": gid, "konto": {"ref": ref}, "recht": "pruefen"}
        _journal_8(conn, "folder", fid, "freigabe_geaendert", dict(spur, bis=bis),
                   dict(spur, bis=None, grund="nur externe Prüfer befristet"), wer=MIGRATION_9)


def _schritt_9(conn):
    """Nachbesserung zu Phase 2 · Lieferung 1: Prüffreigaben dauerhaft mit Grundrecht (siehe oben). Wiederholbar."""
    _grant_ohne_prueffrist(conn)
    _pruefer_aus_phase_1_dauerhaft(conn)


MIGRATION_10 = "Migration Schritt 10"
# Die Regel für Schritt 10 in SQL (über users u): bisherige Katalogpfleger und die Plattform-Verwaltung → 2; eine
# Stufe aus Phase 1, irgendeine Freigabe (auch abgelaufen) oder das Häkchen Prüfer → 1; sonst 0.
STUFE_10 = ("CASE WHEN COALESCE(u.mat_katalog, 0) = 1 OR COALESCE(u.recht_verwaltung, 0) >= 2 THEN 2 "
            "WHEN COALESCE(u.recht_material, 0) >= 1 OR COALESCE(u.mat_pruefer, 0) = 1 "
            "OR EXISTS (SELECT 1 FROM mat_folder_grant g WHERE g.user_id = u.id) THEN 1 ELSE 0 END")


def _schritt_10(conn):
    """Nachbesserung „Modulstufe“ (siehe oben): die Stufen im Modul Material nach STUFE_10. Der Code liest seitdem
    wieder recht_material (Kopfleiste, Zugang, Material-Verwaltung) und mat_katalog nicht mehr. Freigaben, Häkchen
    Prüfer, Urkundennummern und mat_katalog selbst bleiben unberührt. Ins Journal („rollen“ am Konto, wie die
    Einträge der Nutzerverwaltung) kommt, wessen Stufe sich ändert oder wessen Katalog-Häkchen in der Stufe aufgeht –
    das Konto nur als Verweis {"ref": mat_ref}, ohne Namen und E-Mail. Wiederholbar: Ein zweiter Lauf findet die
    Stufen schon so vor und schreibt nichts; ein Konto mit Eintrag „Migration Schritt 10“ bekommt keinen zweiten."""
    spalten = _spalten(conn, "users")
    if "recht_material" not in spalten:            # legt sonst app/db.py an (MIGRATIONS) – ohne sie gibt es nichts
        return
    katalog = "u.mat_katalog" if "mat_katalog" in spalten else "0"
    pruefer = "u.mat_pruefer" if "mat_pruefer" in spalten else "0"
    regel = STUFE_10.replace("u.mat_katalog", katalog).replace("u.mat_pruefer", pruefer)
    zeilen = conn.execute(
        f"SELECT u.id, u.mat_ref, COALESCE(u.recht_material, 0), COALESCE({katalog}, 0), {regel}, "
        "EXISTS (SELECT 1 FROM mat_audit a WHERE a.entity = 'user' AND a.entity_id = u.id AND a.action = 'rollen' "
        "AND a.user_id IS NULL AND a.user_name = ?) FROM users u ORDER BY u.id", (MIGRATION_10,)).fetchall()
    for uid, ref, alt, kat, neu, schon in zeilen:
        if alt != neu:
            conn.execute("UPDATE users SET recht_material = ? WHERE id = ?", (neu, uid))
        if schon or (alt == neu and not kat):
            continue
        if not ref:
            ref = conn.execute("SELECT lower(hex(randomblob(16)))").fetchone()[0]
            conn.execute("UPDATE users SET mat_ref = ? WHERE id = ?", (ref, uid))
        vorher = {"recht_material": alt}
        if kat:
            vorher["mat_katalog"] = 1
        _journal_8(conn, "user", uid, "rollen", vorher,
                   {"recht_material": neu, "konto": {"ref": ref}, "grund": "Modulstufe Material (Schritt 10)"},
                   wer=MIGRATION_10)


# --- Schritt 11 (Phase 2 · Lieferung 2, Erinnerungen) ------------------------------------------------------------
# Das Erinnerungslog in seiner Form ab Schritt 11: je Zeile eine Erinnerung an genau ein Ziel (Artikel ODER Freigabe), die
# ein Konto bekommen hat – nur, wenn der Mailserver die Mail angenommen hat. Das Konto steht als Kontoverweis
# (users.mat_ref) da, nie mit Adresse; eine user_id könnte SQLite nach dem Löschen neu vergeben. Auf mat_ref gibt es
# keinen Fremdschlüssel (der UNIQUE-Index dort ist partiell) – die Zeilen eines gelöschten Kontos räumen loeschung.py
# und das Aufräumen des Tageslaufs selbst weg. Wird ein Artikel oder eine Freigabe gelöscht, gehen ihre Zeilen mit.
REMINDER_11 = """CREATE TABLE IF NOT EXISTS {name} (
      id        INTEGER PRIMARY KEY,
      item_id   INTEGER REFERENCES mat_item(id) ON DELETE CASCADE,
      grant_id  INTEGER REFERENCES mat_folder_grant(id) ON DELETE CASCADE,
      kind      TEXT NOT NULL CHECK (kind IN """ + _in(ERINNERUNGEN) + """),
      due_on    TEXT NOT NULL CHECK (due_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
                                                -- Fälligkeit, Lebensende bzw. Enddatum der Freigabe
      konto_ref TEXT NOT NULL CHECK (konto_ref <> ''),   -- users.mat_ref des Empfängers, nie die Adresse
      sent_at   TEXT NOT NULL,                  -- UTC, vom Mailserver angenommen
      CHECK ((item_id IS NULL) <> (grant_id IS NULL)),
      CHECK ((kind = 'freigabe_ablauf') = (grant_id IS NOT NULL))
    )"""
REMINDER_INDIZES = [
    # Dieselbe Stufe zur selben Fälligkeit an dasselbe Konto höchstens einmal – auch bei zwei Läufen gleichzeitig.
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_reminder_artikel ON mat_reminder_log(item_id, kind, due_on, konto_ref) "
    "WHERE item_id IS NOT NULL",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_reminder_freigabe ON mat_reminder_log(grant_id, due_on, konto_ref) "
    "WHERE grant_id IS NOT NULL",
    "CREATE INDEX IF NOT EXISTS idx_mat_reminder_zeit ON mat_reminder_log(sent_at)",
    "CREATE INDEX IF NOT EXISTS idx_mat_reminder_konto ON mat_reminder_log(konto_ref)",
]


def _erinnerungslog_neu(conn):
    """Verwerfen und neu anlegen: Bis Schritt 11 hat kein Code ins Log geschrieben, Zeilen aus Schritt 1 gibt es nicht.
    Ohne Übernahme kann auch keine doppelte Altzeile den UNIQUE-Index (in _schritt_11 danach) scheitern lassen."""
    conn.execute("DROP TABLE IF EXISTS mat_reminder_log")
    conn.execute(REMINDER_11.format(name="mat_reminder_log"))


def _schritt_11(conn):
    """Phase 2 · Lieferung 2: Erinnerungslog mit Kontoverweis und Freigaben (Neuaufbau), Schalter je Ordner. Wiederholbar:
    Ein zweiter Lauf findet Spalte und Tabelle schon vor und legt nur fehlende Indizes an."""
    if "reminders_off" not in _spalten(conn, "mat_folder"):
        conn.execute("ALTER TABLE mat_folder ADD COLUMN reminders_off INTEGER NOT NULL DEFAULT 0 "
                     "CHECK (reminders_off IN (0, 1))")
    if "konto_ref" not in _spalten(conn, "mat_reminder_log"):
        _erinnerungslog_neu(conn)
    for sql in REMINDER_INDIZES:
        conn.execute(sql)


# --- Schritt 12 (Phase 2 · Lieferung 3, Bestandsimport und Prüfanleitung aus dem Wiki) ----------------------------
SCHRITT_12_IMPORT = [
    # Ein Lauf „Übernehmen“ eines Bestandsimports – auch einer, der nur Nacharbeit hinterlässt.
    """CREATE TABLE IF NOT EXISTS mat_import (
      id              INTEGER PRIMARY KEY AUTOINCREMENT,
      folder_id       INTEGER NOT NULL REFERENCES mat_folder(id) ON DELETE CASCADE,   -- Zielordner
      file_name       TEXT NOT NULL DEFAULT '',          -- Name der Datei, wie hochgeladen (höchstens 200 Zeichen)
      file_sha256     TEXT NOT NULL DEFAULT '',          -- „dieselbe Datei schon importiert?“
      file_kind       TEXT NOT NULL CHECK (file_kind IN ('csv', 'xlsx')),
      rows_total      INTEGER NOT NULL DEFAULT 0,        -- Datenzeilen mit Inhalt
      rows_created    INTEGER NOT NULL DEFAULT 0,        -- beim Übernehmen angelegte Artikel
      rows_existing   INTEGER NOT NULL DEFAULT 0,        -- schon im Bestand oder schon erledigt (übersprungen)
      rows_rework     INTEGER NOT NULL DEFAULT 0,        -- in die Nacharbeit
      created_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_by_name TEXT NOT NULL DEFAULT '',
      created_at      TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_import_folder ON mat_import(folder_id, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_mat_import_datei ON mat_import(folder_id, file_sha256)",
    # Eine Zeile der Nacharbeit. values_json hält nur die zugeordneten Felder (Schlüssel aus bestandsimport.FELDER) als
    # Text, so wie sie gelesen wurden (je Feld gekürzt) – solange die Zeile offen ist; beim Erledigen wird es geleert.
    """CREATE TABLE IF NOT EXISTS mat_import_row (
      id               INTEGER PRIMARY KEY AUTOINCREMENT,                            -- = „Nacharbeit-Nr.“
      import_id        INTEGER NOT NULL REFERENCES mat_import(id) ON DELETE CASCADE,
      line_no          INTEGER NOT NULL CHECK (line_no >= 1),        -- Zeile in der Datei, wie Excel zählt
      values_json      TEXT NOT NULL DEFAULT '{}',
      reason_code      TEXT NOT NULL DEFAULT '',                     -- Codes der Gründe (bestandsimport.GRUENDE), mit
                                                                     -- „,“ getrennt; der erste bestimmt die Gruppe
      reason           TEXT NOT NULL DEFAULT '',                     -- alle Gründe in Klartext, „ · “ getrennt
      offer_key        TEXT NOT NULL DEFAULT '',                     -- Produktangabe vereinheitlicht (katalog.dedupe_key)
      product_id       INTEGER REFERENCES mat_product(id) ON DELETE SET NULL,            -- zugeordnetes Produkt
      request_id       INTEGER REFERENCES mat_product_request(id) ON DELETE SET NULL,    -- „Produkt melden“
      status           TEXT NOT NULL DEFAULT 'offen'
                       CHECK (status IN """ + _in(IMPORT_STATUS) + """),
      item_id          INTEGER REFERENCES mat_item(id) ON DELETE SET NULL,               -- angelegt/gefunden
      resolved_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      resolved_by_name TEXT NOT NULL DEFAULT '',
      resolved_at      TEXT,
      CHECK ((status = 'offen') = (resolved_at IS NULL)),
      UNIQUE (import_id, line_no)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_import_row_status ON mat_import_row(import_id, status)",
    "CREATE INDEX IF NOT EXISTS idx_mat_import_row_angabe ON mat_import_row(import_id, offer_key)",
    "CREATE INDEX IF NOT EXISTS idx_mat_import_row_meldung ON mat_import_row(request_id) WHERE request_id IS NOT NULL",
]
SCHRITT_12_WIKI = [
    # Prüfanleitung zur Formularversion: eine Wiki-Seite. Kein Abschnitt, kein Anker – eingeblendet wurde der Abschnitt
    # „Prüfung“, wenn die Seite ihn hatte. ADD COLUMN mit REFERENCES geht in SQLite nur mit Vorgabe NULL.
    # Nicht mehr genutzt seit 04.11.2026: Die Funktion ist entfernt, Spalte und Index bleiben unverändert (kein
    # Schemaschritt); vorhandene Werte bleiben stehen und werden nirgends mehr gelesen.
    ("mat_form", "wiki_page_id", "INTEGER REFERENCES wiki_pages(id) ON DELETE SET NULL"),
]
WIKI_INDIZES = [
    # ON DELETE SET NULL beim endgültigen Löschen einer Wiki-Seite (purge) sucht hier.
    "CREATE INDEX IF NOT EXISTS idx_mat_form_wiki ON mat_form(wiki_page_id) WHERE wiki_page_id IS NOT NULL",
]


def _schritt_12(conn):
    """Phase 2 · Lieferung 3: Bestandsimport (mat_import, mat_import_row) und Wiki-Verknüpfung am Prüfformular
    (mat_form.wiki_page_id). Rein additiv; ein zweiter Lauf findet alles vor und ändert nichts. Keine Trigger an
    mat_form: Die Unveränderlichkeit benutzter Formulare setzt weiter der Dienst durch, und die Wiki-Route schrieb nur
    diese eine Spalte (das SET NULL eines Wiki-Purge ist ebenfalls ein UPDATE an mat_form). Die Spalte ist seit dem
    04.11.2026 nicht mehr genutzt (Prüfanleitung entfernt)."""
    for sql in SCHRITT_12_IMPORT:
        conn.execute(sql)
    for tabelle, spalte, art in SCHRITT_12_WIKI:
        if spalte not in _spalten(conn, tabelle):
            conn.execute(f"ALTER TABLE {tabelle} ADD COLUMN {spalte} {art}")
    for sql in WIKI_INDIZES:
        conn.execute(sql)


# --- Schritt 13 (Phase 3 · Lieferung 1, Mangelmeldung) ------------------------------------------------------------
MANGEL_FEST = "'Eine Mangelmeldung lässt sich weder ändern noch löschen.'"
SCHRITT_13 = [
    """CREATE TABLE IF NOT EXISTS mat_defect_report (
      id                   INTEGER PRIMARY KEY AUTOINCREMENT,         -- das Journal nennt Meldungen: nie wiederverwendet
      item_id              INTEGER NOT NULL REFERENCES mat_item(id),  -- kein CASCADE: ein Artikel mit Meldung bleibt
      description          TEXT NOT NULL CHECK (trim(description) <> '' AND length(description) <= 2000),
      photos_json          TEXT NOT NULL DEFAULT '[]',                -- Dateinamen; nur web/thumb liegen vor
      reporter_id          INTEGER REFERENCES users(id) ON DELETE SET NULL,
      reporter_name        TEXT NOT NULL CHECK (trim(reporter_name) <> ''),
      lock_before          TEXT NOT NULL CHECK (lock_before IN ('frei', 'gesperrt', 'verloren')),
      created_at           TEXT NOT NULL,                             -- UTC wie db.now()
      closed_inspection_id INTEGER REFERENCES mat_inspection(id),     -- Freiprüfung bzw. Aussonderung, die erledigt
      closed_at            TEXT,
      CHECK ((closed_at IS NULL) = (closed_inspection_id IS NULL))
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_defect_item ON mat_defect_report(item_id, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_mat_defect_offen ON mat_defect_report(item_id) WHERE closed_at IS NULL",
    # Für ON DELETE SET NULL beim Kontolöschen und die Zahl im Dialog „Konto löschen“ (loeschung.folgen).
    "CREATE INDEX IF NOT EXISTS idx_mat_defect_melder ON mat_defect_report(reporter_id)",
]
TRIGGER_13 = [
    # Inhalt einer Meldung: nie ändern.
    _trigger("mat_defect_aendern", "BEFORE UPDATE OF id, item_id, description, photos_json, reporter_name, lock_before, "
             "created_at ON mat_defect_report", "1", MANGEL_FEST),
    # Die Kontokennung darf nur auf NULL gehen (Konto gelöscht, ON DELETE SET NULL).
    _trigger("mat_defect_melder", "BEFORE UPDATE OF reporter_id ON mat_defect_report",
             "NEW.reporter_id IS NOT NULL AND NEW.reporter_id IS NOT OLD.reporter_id", MANGEL_FEST),
    # Erledigt wird einmal – danach steht es fest.
    _trigger("mat_defect_erledigt", "BEFORE UPDATE OF closed_inspection_id, closed_at ON mat_defect_report",
             "OLD.closed_at IS NOT NULL", MANGEL_FEST),
    _trigger("mat_defect_loeschen", "BEFORE DELETE ON mat_defect_report", "1", MANGEL_FEST),
    # INSERT OR REPLACE löscht ohne Lösch-Trigger (recursive_triggers aus) – deshalb auch beim Einfügen prüfen.
    _trigger("mat_defect_ersetzen", "BEFORE INSERT ON mat_defect_report",
             "EXISTS (SELECT 1 FROM mat_defect_report d WHERE d.id = NEW.id)", MANGEL_FEST),
    # Eine Meldung entsteht immer offen – erledigt wird sie nur per UPDATE (mangel.erledigen).
    _trigger("mat_defect_neu_erledigt", "BEFORE INSERT ON mat_defect_report",
             "NEW.closed_at IS NOT NULL OR NEW.closed_inspection_id IS NOT NULL", MANGEL_FEST),
    # Erledigen nur durch eine abgeschlossene Prüfung (oder Aussonderung) desselben Artikels.
    _trigger("mat_defect_erledigt_durch", "BEFORE UPDATE OF closed_inspection_id ON mat_defect_report",
             "NOT EXISTS (SELECT 1 FROM mat_inspection x WHERE x.id = NEW.closed_inspection_id "
             "AND x.item_id = OLD.item_id AND x.completed_at IS NOT NULL)", MANGEL_FEST),
]


def _schritt_13(conn):
    """Phase 3 · Lieferung 1: Mangelmeldungen (mat_defect_report) mit Triggern. Rein additiv; ein zweiter Lauf findet
    alles vor und ändert nichts. Wer mat_item oder mat_inspection künftig neu aufbaut (wie Schritt 2), muss die
    Verweise item_id und closed_inspection_id bedenken – wie mat_reminder_log.grant_id bei mat_folder_grant.
    users.mat_psa_mails legt das Kernschema an (app/db.py, MIGRATIONS) – init_db läuft vor der Modulmigration."""
    for sql in SCHRITT_13 + TRIGGER_13:
        conn.execute(sql)


# --- Schritt 14 (Phase 3 · Lieferung 1, Nachbesserung vom 21.10.2026): Stammdaten fest seit der ersten Prüfung -------

STAMMDATEN_FEST = "'Seriennummer und Herstelldatum stehen seit der ersten Prüfung fest.'"
TRIGGER_14 = [
    # Nur eine echte Änderung: Derselbe Wert (auch NULL auf NULL) geht durch – artikel_aendern schreibt jede Spalte neu.
    _trigger("mat_item_stammdaten_fest", "BEFORE UPDATE OF serial_no, manufactured_on ON mat_item",
             "(NEW.serial_no IS NOT OLD.serial_no OR NEW.manufactured_on IS NOT OLD.manufactured_on) "
             "AND EXISTS (SELECT 1 FROM mat_inspection x WHERE x.item_id = OLD.id AND x.completed_at IS NOT NULL)",
             STAMMDATEN_FEST),
]


def _schritt_14(conn):
    """Nachbesserung vom 21.10.2026: Seriennummer und Herstelldatum nach der ersten abgeschlossenen Prüfung fest
    (Trigger). Rein additiv; ein zweiter Lauf findet ihn vor und ändert nichts."""
    for sql in TRIGGER_14:
        conn.execute(sql)


# --- Schritt 15 (Phase 3 · Lieferung 1, Entscheidungen vom 21.10.2026): Änderungsanträge zu festen Stammdaten -------

ANTRAG_FEST = "'Ein Änderungsantrag lässt sich nur einmal entscheiden – danach weder ändern noch löschen.'"
SCHRITT_15 = [
    """CREATE TABLE IF NOT EXISTS mat_item_change (
      id               INTEGER PRIMARY KEY AUTOINCREMENT,          -- das Journal nennt Anträge: nie wiederverwendet
      item_id          INTEGER NOT NULL REFERENCES mat_item(id),   -- kein CASCADE: ein Artikel mit Antrag bleibt
      field            TEXT NOT NULL CHECK (field IN """ + _in(ANTRAGSFELDER_15) + """),
      old_value        TEXT,                                       -- Wert beim Antrag (NULL: Herstelldatum leer)
      new_value        TEXT,                                       -- beantragter Wert (NULL: Herstelldatum entfernen)
      reason           TEXT NOT NULL CHECK (trim(reason) <> '' AND length(reason) <= 1000),
      status           TEXT NOT NULL DEFAULT 'offen' CHECK (status IN """ + _in(ANTRAGSSTATUS_15) + """),
      answer           TEXT NOT NULL DEFAULT '' CHECK (length(answer) <= 1000),  -- bei Ablehnung Pflicht
      created_by       INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_by_name  TEXT NOT NULL CHECK (trim(created_by_name) <> ''),
      created_at       TEXT NOT NULL,                              -- UTC wie db.now()
      resolved_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
      resolved_by_name TEXT NOT NULL DEFAULT '',
      resolved_at      TEXT,
      applied_at       TEXT,                                       -- die bestätigte Änderung steht am Artikel
      CHECK (new_value IS NOT old_value),
      CHECK (field <> 'serial_no' OR (new_value IS NOT NULL AND trim(new_value) <> '')),
      CHECK ((status = 'offen') = (resolved_at IS NULL)),
      CHECK (status <> 'abgelehnt' OR trim(answer) <> ''),
      CHECK (applied_at IS NULL OR status = 'bestaetigt')
    )""",
    # Höchstens ein offener Antrag je Artikel und Feld.
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_item_change_offen ON mat_item_change(item_id, field) WHERE status = 'offen'",
    "CREATE INDEX IF NOT EXISTS idx_mat_item_change_item ON mat_item_change(item_id, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_mat_item_change_status ON mat_item_change(status, created_at)",
    # Für ON DELETE SET NULL beim Kontolöschen und die Zahl im Dialog „Konto löschen“ (loeschung.folgen).
    "CREATE INDEX IF NOT EXISTS idx_mat_item_change_antragsteller ON mat_item_change(created_by)",
    "CREATE INDEX IF NOT EXISTS idx_mat_item_change_entscheider ON mat_item_change(resolved_by)",
]
# Eine Änderung eines Feldes, die ein bestätigter, noch nicht angewendeter Antrag genau so deckt (alter und neuer Wert).
_ANTRAG_DECKT = ("EXISTS (SELECT 1 FROM mat_item_change c WHERE c.item_id = OLD.id AND c.field = '{0}' "
                 "AND c.status = 'bestaetigt' AND c.applied_at IS NULL AND c.old_value IS OLD.{0} "
                 "AND c.new_value IS NEW.{0})")
# Herstelldatum bei Metall nachtragen: vorher leer, jetzt ein Wert, das Produkt bleibt und ist aus Metall.
_NACHTRAGEN = ("(OLD.manufactured_on IS NULL AND NEW.manufactured_on IS NOT NULL AND NEW.product_id IS OLD.product_id "
               "AND (SELECT p.material_kind FROM mat_product p WHERE p.id = OLD.product_id) = 'metall_hardware')")
TRIGGER_15_ARTIKEL = [
    # Ersetzt den Trigger aus Schritt 14 (gleicher Name): fest seit der ersten abgeschlossenen Prüfung – außer für das
    # Nachtragen bei Metall und für die Änderung eines bestätigten Antrags.
    _trigger("mat_item_stammdaten_fest", "BEFORE UPDATE OF serial_no, manufactured_on ON mat_item",
             "((NEW.serial_no IS NOT OLD.serial_no AND NOT " + _ANTRAG_DECKT.format("serial_no") + ") "
             "OR (NEW.manufactured_on IS NOT OLD.manufactured_on AND NOT " + _NACHTRAGEN + " AND NOT "
             + _ANTRAG_DECKT.format("manufactured_on") + ")) "
             "AND EXISTS (SELECT 1 FROM mat_inspection x WHERE x.item_id = OLD.id AND x.completed_at IS NOT NULL)",
             STAMMDATEN_FEST),
    # Ein bestätigter Antrag wirkt genau einmal: Die Änderung, die er deckt, setzt in derselben Anweisung applied_at.
    "CREATE TRIGGER IF NOT EXISTS mat_item_antrag_angewendet AFTER UPDATE OF serial_no, manufactured_on ON mat_item "
    "WHEN NEW.serial_no IS NOT OLD.serial_no OR NEW.manufactured_on IS NOT OLD.manufactured_on "
    "BEGIN UPDATE mat_item_change SET applied_at = strftime('%Y-%m-%dT%H:%M:%S+00:00', 'now') "
    "WHERE item_id = NEW.id AND status = 'bestaetigt' AND applied_at IS NULL AND ("
    "(field = 'serial_no' AND NEW.serial_no IS NOT OLD.serial_no AND old_value IS OLD.serial_no "
    "AND new_value IS NEW.serial_no) OR (field = 'manufactured_on' AND NEW.manufactured_on IS NOT OLD.manufactured_on "
    "AND old_value IS OLD.manufactured_on AND new_value IS NEW.manufactured_on)); END",
]
TRIGGER_15_ANTRAG = [
    # Inhalt eines Antrags: nie ändern.
    _trigger("mat_item_change_inhalt", "BEFORE UPDATE OF id, item_id, field, old_value, new_value, reason, "
             "created_by_name, created_at ON mat_item_change", "1", ANTRAG_FEST),
    # Kontokennungen dürfen nur auf NULL gehen (Konto gelöscht, ON DELETE SET NULL) – die Namen bleiben.
    _trigger("mat_item_change_antragsteller", "BEFORE UPDATE OF created_by ON mat_item_change",
             "NEW.created_by IS NOT NULL AND NEW.created_by IS NOT OLD.created_by", ANTRAG_FEST),
    _trigger("mat_item_change_entscheider", "BEFORE UPDATE OF resolved_by ON mat_item_change",
             "OLD.status <> 'offen' AND NEW.resolved_by IS NOT NULL AND NEW.resolved_by IS NOT OLD.resolved_by",
             ANTRAG_FEST),
    # Entschieden wird einmal – danach steht es fest.
    _trigger("mat_item_change_entschieden", "BEFORE UPDATE OF status, answer, resolved_by_name, resolved_at "
             "ON mat_item_change", "OLD.status <> 'offen'", ANTRAG_FEST),
    # applied_at setzt nur mat_item_antrag_angewendet: einmal, nach der Bestätigung (nicht in derselben Anweisung).
    _trigger("mat_item_change_angewendet", "BEFORE UPDATE OF applied_at ON mat_item_change",
             "OLD.applied_at IS NOT NULL OR NEW.applied_at IS NULL OR OLD.status <> 'bestaetigt'", ANTRAG_FEST),
    _trigger("mat_item_change_loeschen", "BEFORE DELETE ON mat_item_change", "1", ANTRAG_FEST),
    # INSERT OR REPLACE löscht ohne Lösch-Trigger (recursive_triggers aus) – deshalb auch beim Einfügen prüfen.
    _trigger("mat_item_change_ersetzen", "BEFORE INSERT ON mat_item_change",
             "EXISTS (SELECT 1 FROM mat_item_change c WHERE c.id = NEW.id)", ANTRAG_FEST),
    # Ein Antrag entsteht immer offen – entschieden wird er nur per UPDATE (antrag.bestaetigen, antrag.ablehnen).
    _trigger("mat_item_change_neu", "BEFORE INSERT ON mat_item_change",
             "NEW.status <> 'offen' OR NEW.resolved_at IS NOT NULL OR NEW.resolved_by IS NOT NULL "
             "OR NEW.applied_at IS NOT NULL OR NEW.answer <> ''", ANTRAG_FEST),
]


def _schritt_15(conn):
    """Entscheidungen vom 21.10.2026: Änderungsanträge (mat_item_change) mit Triggern; der Trigger
    mat_item_stammdaten_fest aus Schritt 14 wird durch die Fassung mit den beiden Ausnahmen ersetzt (erst entfernen,
    dann neu anlegen – CREATE TRIGGER IF NOT EXISTS fände sonst die alte Fassung vor). Rein additiv; ein zweiter Lauf
    legt dieselben Trigger neu an und ändert keine Zeile."""
    for sql in SCHRITT_15:
        conn.execute(sql)
    conn.execute("DROP TRIGGER IF EXISTS mat_item_stammdaten_fest")
    for sql in TRIGGER_15_ARTIKEL + TRIGGER_15_ANTRAG:
        conn.execute(sql)


# --- Schritt 16 (Phase 3 · Lieferung 1, Prüfung der Änderungsanträge vom 21.10.2026): Umwege an der Sperre vorbei ----

PRODUKT_FEST = "'Das Produkt eines Artikels steht seit seiner ersten Prüfung fest.'"
MATERIALART_FEST = "'Die Materialart eines Produkts mit geprüften Artikeln steht fest.'"
ERSETZEN = "'Artikel und Produkte lassen sich nicht ersetzen und ihre Kennung nicht ändern.'"
_GEPRUEFT = "EXISTS (SELECT 1 FROM mat_inspection x WHERE x.item_id = OLD.id AND x.completed_at IS NOT NULL)"
# Befund 5, entschieden am 21.10.2026: Nachtragen bei Metall nur, solange der Artikel noch nie ein Herstelldatum hatte –
# nach der ersten Prüfung macht nur ein angewendeter Antrag mit vorhandenem altem Wert das Feld wieder leer.
_NACHTRAGEN_16 = ("(" + _NACHTRAGEN + " AND NOT EXISTS (SELECT 1 FROM mat_item_change c WHERE c.item_id = OLD.id "
                  "AND c.field = 'manufactured_on' AND c.applied_at IS NOT NULL AND c.old_value IS NOT NULL))")
TRIGGER_16_ARTIKEL = [
    # Ersetzt die Fassung aus Schritt 15 (gleicher Name) – nur das Nachtragen ist enger.
    _trigger("mat_item_stammdaten_fest", "BEFORE UPDATE OF serial_no, manufactured_on ON mat_item",
             "((NEW.serial_no IS NOT OLD.serial_no AND NOT " + _ANTRAG_DECKT.format("serial_no") + ") "
             "OR (NEW.manufactured_on IS NOT OLD.manufactured_on AND NOT " + _NACHTRAGEN_16 + " AND NOT "
             + _ANTRAG_DECKT.format("manufactured_on") + ")) "
             "AND EXISTS (SELECT 1 FROM mat_inspection x WHERE x.item_id = OLD.id AND x.completed_at IS NOT NULL)",
             STAMMDATEN_FEST),
]
TRIGGER_16 = [
    # INSERT OR REPLACE löscht ohne Lösch-Trigger (recursive_triggers aus) – deshalb auch beim Einfügen prüfen. Die App
    # legt Artikel nur neu an (bestand.artikel_anlegen, ohne Kennung).
    _trigger("mat_item_ersetzen", "BEFORE INSERT ON mat_item", "EXISTS (SELECT 1 FROM mat_item i WHERE i.id = NEW.id)",
             ERSETZEN),
    # Mit anderer Kennung hinge keine Prüfung mehr am Artikel – und er wäre nicht mehr fest. Die App ändert sie nie.
    _trigger("mat_item_kennung", "BEFORE UPDATE OF id ON mat_item", "NEW.id IS NOT OLD.id", ERSETZEN),
    # Einen geprüften Artikel löscht die App nie (bestand.artikel_loeschen: nur ohne Prüfung); mit Fremdschlüsseln
    # verhindert es schon mat_inspection.item_id, ohne sie ginge es samt Neuanlage unter derselben Kennung.
    _trigger("mat_item_geprueft_loeschen", "BEFORE DELETE ON mat_item", _GEPRUEFT,
             "'Ein geprüfter Artikel bleibt mit seinem Lebenslauf – aussondern statt löschen.'"),
    # Produktwechsel nach der ersten Prüfung – wie der Dienst (bestand.artikel_aendern, 409). Derselbe Wert geht durch:
    # artikel_aendern schreibt jede Spalte neu.
    _trigger("mat_item_produkt_fest", "BEFORE UPDATE OF product_id ON mat_item",
             "NEW.product_id IS NOT OLD.product_id AND " + _GEPRUEFT, PRODUKT_FEST),
    # Materialart: Der Dienst (katalog.produkt_aendern) sperrt sie schon, sobald es Artikel des Produkts gibt; die
    # Datenbank sperrt sie, sobald einer davon geprüft ist (daran hängen Nachtragen bei Metall und Lebensende).
    _trigger("mat_product_materialart_fest", "BEFORE UPDATE OF material_kind ON mat_product",
             "NEW.material_kind IS NOT OLD.material_kind AND EXISTS (SELECT 1 FROM mat_item i JOIN mat_inspection x "
             "ON x.item_id = i.id WHERE i.product_id = OLD.id AND x.completed_at IS NOT NULL)", MATERIALART_FEST),
    _trigger("mat_product_ersetzen", "BEFORE INSERT ON mat_product",
             "EXISTS (SELECT 1 FROM mat_product p WHERE p.id = NEW.id)", ERSETZEN),
    _trigger("mat_product_kennung", "BEFORE UPDATE OF id ON mat_product", "NEW.id IS NOT OLD.id", ERSETZEN),
]


def _schritt_16(conn):
    """Prüfung vom 21.10.2026: Trigger gegen die Umwege an mat_item_stammdaten_fest vorbei (INSERT OR REPLACE, Kennung,
    Löschen, Produktwechsel, Materialart) und mat_item_stammdaten_fest in der Fassung mit engerem Nachtragen (erst
    entfernen, dann neu anlegen – CREATE TRIGGER IF NOT EXISTS fände sonst die alte Fassung vor). Rein additiv; ein
    zweiter Lauf legt dieselben Trigger neu an und ändert keine Zeile."""
    conn.execute("DROP TRIGGER IF EXISTS mat_item_stammdaten_fest")
    for sql in TRIGGER_16_ARTIKEL + TRIGGER_16:
        conn.execute(sql)


# --- Schritt 17 (Phase 3 · Lieferung 1, Entscheidungen vom 21.10.2026 zur Prüfung): zurückziehen, nicht entfernen -----

HERSTELLUNG_BLEIBT = "'Ein Herstelldatum lässt sich nach der ersten Prüfung nicht entfernen – nur auf Antrag ändern.'"
NUR_ANTRAGSTELLER = "'Einen offenen Änderungsantrag zieht nur der Antragsteller selbst zurück.'"
# Die Tabelle aus Schritt 15, nur mit dem Stand „zurückgezogen“ im CHECK (und dem Kommentar zu new_value).
_ANTRAG_TABELLE_15 = SCHRITT_15[0]
ANTRAG_TABELLE_17 = (_ANTRAG_TABELLE_15
                     .replace("CREATE TABLE IF NOT EXISTS mat_item_change (", "CREATE TABLE {name} (", 1)
                     .replace("CHECK (status IN " + _in(ANTRAGSSTATUS_15) + ")", "CHECK (status IN " + _in(ANTRAGSSTATUS) + ")", 1)
                     .replace("-- beantragter Wert (NULL: Herstelldatum entfernen)",
                              "-- beantragter Wert (NULL nur in Anträgen bis Schritt 16: Herstelldatum entfernen)", 1))
ANTRAG_INDIZES = SCHRITT_15[1:]
TRIGGER_17_ARTIKEL = [
    # Ersetzt die Fassung aus Schritt 16 (gleicher Name): Das Herstelldatum wird nach der ersten Prüfung nie mehr leer –
    # nachtragen (Metall, wie Schritt 16) und ändern per bestätigtem Antrag gehen nur auf einen Wert.
    _trigger("mat_item_stammdaten_fest", "BEFORE UPDATE OF serial_no, manufactured_on ON mat_item",
             "((NEW.serial_no IS NOT OLD.serial_no AND NOT " + _ANTRAG_DECKT.format("serial_no") + ") "
             "OR (NEW.manufactured_on IS NOT OLD.manufactured_on AND (NEW.manufactured_on IS NULL OR (NOT "
             + _NACHTRAGEN_16 + " AND NOT " + _ANTRAG_DECKT.format("manufactured_on") + ")))) "
             "AND EXISTS (SELECT 1 FROM mat_inspection x WHERE x.item_id = OLD.id AND x.completed_at IS NOT NULL)",
             STAMMDATEN_FEST),
    TRIGGER_15_ARTIKEL[1],                          # mat_item_antrag_angewendet, unverändert
]
TRIGGER_17 = [
    # Kein Antrag mehr, der das Herstelldatum entfernt (Entscheidung vom 21.10.2026) …
    _trigger("mat_item_change_herstellung_leer", "BEFORE INSERT ON mat_item_change",
             "NEW.field = 'manufactured_on' AND (NEW.new_value IS NULL OR trim(NEW.new_value) = '')", HERSTELLUNG_BLEIBT),
    # … und ein alter offener (bis Schritt 16 gestellt) lässt sich nicht mehr bestätigen – nur ablehnen oder zurückziehen.
    _trigger("mat_item_change_entfernen_bestaetigen", "BEFORE UPDATE OF status ON mat_item_change",
             "OLD.status = 'offen' AND NEW.status = 'bestaetigt' AND OLD.field = 'manufactured_on' "
             "AND OLD.new_value IS NULL", HERSTELLUNG_BLEIBT),
    # Zurückziehen: nur der Antragsteller (Kennung), ohne Antwort; danach steht der Antrag fest wie ein entschiedener
    # (mat_item_change_entschieden). Nur beim Übergang aus „offen“ – ON DELETE SET NULL setzt später beide Kennungen.
    _trigger("mat_item_change_zurueckziehen", "BEFORE UPDATE OF status, resolved_by, answer ON mat_item_change",
             "OLD.status = 'offen' AND NEW.status = 'zurueckgezogen' AND (NEW.resolved_by IS NULL "
             "OR NEW.resolved_by IS NOT OLD.created_by OR NEW.answer <> '')", NUR_ANTRAGSTELLER),
]


def _schritt_17(conn):
    """Entscheidungen vom 21.10.2026 zur Prüfung der Anträge: mat_item_change mit dem Stand „zurückgezogen“ neu aufbauen
    (nur, wenn ihr CHECK ihn noch nicht kennt – alle Zeilen, Kennungen und der AUTOINCREMENT-Stand bleiben) und die
    Trigger anlegen. Die beiden Artikeltrigger, die mat_item_change lesen, werden vorher entfernt (beim Umbau fehlt die
    Tabelle kurz) und danach neu angelegt – mat_item_stammdaten_fest in der Fassung ohne Entfernen. Ein zweiter Lauf
    baut nichts um und ändert keine Zeile."""
    conn.execute("DROP TRIGGER IF EXISTS mat_item_stammdaten_fest")
    conn.execute("DROP TRIGGER IF EXISTS mat_item_antrag_angewendet")
    tabelle = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'mat_item_change'").fetchone()
    if "'zurueckgezogen'" not in tabelle[0]:
        stand = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'mat_item_change'").fetchone()
        _umbauen(conn, "mat_item_change", ANTRAG_TABELLE_17, ANTRAG_INDIZES, "item_change")
        if stand:
            conn.execute("UPDATE sqlite_sequence SET seq = MAX(seq, ?) WHERE name = 'mat_item_change'", (stand[0],))
    for sql in TRIGGER_15_ANTRAG + TRIGGER_17 + TRIGGER_17_ARTIKEL:
        conn.execute(sql)


# --- Schritt 18 (22.10.2026): Herstellerdokumente einmal je Inhalt -----------------------------------------------------
# Eine Dokumentdatei heißt nach ihrem Inhalt und gehört allen Zeilen, die sie nennen (katalog._datei_ablegen,
# _datei_freigeben). Der Index trägt die Auslieferung (medien.darf_datei: WHERE file_path = ?) und das Freigeben; das
# Kennzeichen „0“ sagt services/dokablage.beim_start, dass der Altbestand noch zusammenzuführen ist – es setzt „1“, sobald
# das mit erreichbaren Medien einmal durchgelaufen ist. Beides wiederholbar; die Dateiarbeit steht bewusst nicht hier
# (siehe Modulbeschreibung).
SCHRITT_18 = [
    "CREATE INDEX IF NOT EXISTS idx_mat_document_file ON mat_product_document(file_path)",
    "INSERT OR IGNORE INTO mat_meta (schluessel, wert) VALUES ('dok_inhalt', '0')",
]


# --- Schritt 19 (Phase 4 · Lieferung 1): Mailfehler-Protokoll und Indizes für den Jahresbericht ----------------------
# Je gescheiterter Modul-Mail eine Zeile (services/mailprotokoll.senden) – Erfolge stehen nicht hier (Erinnerungen im
# Erinnerungslog, Rückrufe zählen in mat_recall). Der Empfänger steht als Kontoverweis (users.mat_ref) und Rolle da, nie
# mit Adresse; Serverantwort und Betreff kommen gereinigt (Adressen, Anmeldename und Mailserver ersetzt) – die CHECKs
# auf „@“ sind das Netz dahinter. folder_id ist der Ordner, dessen Verwalter die Zeile sehen (Einzelmail: die Heimat des
# Artikels, Sammelmail: die Gliederung); der Fremdschlüssel setzt ihn beim Löschen des Ordners auf NULL, weil mat_folder
# Kennungen wiedervergibt. Nur erledigt_at und erledigt_von_name sind änderbar.
MAILARTEN = ("erinnerung", "mangel", "antrag", "meldung", "rueckruf")
MAILKLASSEN = ("empfaenger_abgewiesen", "verbindung", "anmeldung", "abgelehnt", "ausnahme", "sonstiges")
MAILBEZUEGE = ("item", "folder", "report", "change", "request", "recall", "none")
MAILROLLEN = ("verwalter", "pruefer", "zugeordnet", "inhaber", "verwaltung", "antragsteller", "melder")
MAILBETREFF_MAX, MAILMELDUNG_MAX = 160, 300
MAILFEHLER_FEST = "'Eine Mailfehler-Zeile lässt sich nur abhaken, nicht ändern.'"
SCHRITT_19 = [
    """CREATE TABLE IF NOT EXISTS mat_mail_fehler (
      id                INTEGER PRIMARY KEY AUTOINCREMENT,
      art               TEXT NOT NULL CHECK (art IN """ + _in(MAILARTEN) + """),
      klasse            TEXT NOT NULL CHECK (klasse IN """ + _in(MAILKLASSEN) + """),
      bezug_art         TEXT NOT NULL CHECK (bezug_art IN """ + _in(MAILBEZUEGE) + """),
      bezug_id          INTEGER,                                   -- Kennung im Ziel, das selbst prüft (404)
      folder_id         INTEGER REFERENCES mat_folder(id) ON DELETE SET NULL,   -- Gliederung (Sicht der Verwalter)
      konto_ref         TEXT NOT NULL CHECK (konto_ref <> ''),     -- users.mat_ref des Empfängers, nie die Adresse
      rolle             TEXT NOT NULL CHECK (rolle IN """ + _in(MAILROLLEN) + """),
      betreff           TEXT NOT NULL CHECK (length(betreff) <= """ + str(MAILBETREFF_MAX) + """
                                              AND instr(betreff, '@') = 0),
      meldung           TEXT NOT NULL CHECK (length(meldung) <= """ + str(MAILMELDUNG_MAX) + """
                                              AND instr(meldung, '@') = 0),
      created_at        TEXT NOT NULL,                             -- UTC wie db.now()
      erledigt_at       TEXT,
      erledigt_von_name TEXT,                                      -- Handelnder (Löschkonzept) bzw. „nachgeholt“
      CHECK ((erledigt_at IS NULL) = (erledigt_von_name IS NULL))
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_mail_fehler_offen ON mat_mail_fehler(erledigt_at, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_mat_mail_fehler_ordner ON mat_mail_fehler(folder_id)",
    "CREATE INDEX IF NOT EXISTS idx_mat_mail_fehler_konto ON mat_mail_fehler(konto_ref)",
    _trigger("mat_mail_fehler_fest", "BEFORE UPDATE OF id, art, klasse, bezug_art, bezug_id, konto_ref, rolle, betreff, "
             "meldung, created_at ON mat_mail_fehler", "1", MAILFEHLER_FEST),
    # Die Gliederung darf nur auf NULL gehen (Ordner gelöscht, ON DELETE SET NULL).
    _trigger("mat_mail_fehler_ordner", "BEFORE UPDATE OF folder_id ON mat_mail_fehler",
             "NEW.folder_id IS NOT NULL AND NEW.folder_id IS NOT OLD.folder_id", MAILFEHLER_FEST),
    # Jahresbericht (services/bericht.py): Prüfungen je Jahr und Journalzeilen je Art und Zeitraum.
    "CREATE INDEX IF NOT EXISTS idx_mat_inspection_inspected_on ON mat_inspection(inspected_on)",
    "CREATE INDEX IF NOT EXISTS idx_mat_audit_entity_action ON mat_audit(entity, action, created_at)",
]


# --- Schritt 20 (22.10.2026): Artikellänge und Prüfpunkt „Länge“ -----------------------------------------------------
# Das Häkchen an der Kategorie wirkt auf den ganzen Teilbaum (katalog.laenge_wirksam); die Länge am Artikel ist eine
# Zahl in Metern mit einer Nachkommastelle, die eine Prüfung mit dem Prüfpunkt „Länge“ beim Festschreiben übernimmt
# (pruefung.abschliessen, Journal „laenge_geaendert“). Sie gehört nicht zu den festen Stammdaten (kein Antrag).
# mat_checklist_item in der Form von Schritt 1, nur mit dem CHECK, der „laenge“ kennt – für _umbauen_checklist.
CHECKLIST_20 = """CREATE TABLE {name} (
      id             INTEGER PRIMARY KEY,
      form_id        INTEGER NOT NULL REFERENCES mat_form(id) ON DELETE CASCADE,
      group_name     TEXT NOT NULL DEFAULT '',
      position       INTEGER NOT NULL DEFAULT 0,
      label          TEXT NOT NULL,
      editor         TEXT NOT NULL CHECK (editor IN """ + _in(EDITOREN) + """),
      mandatory      INTEGER NOT NULL DEFAULT 1,
      expected_value TEXT NOT NULL DEFAULT '',
      is_critical    INTEGER NOT NULL DEFAULT 0
    )"""
CHECKLIST_INDIZES = ["CREATE INDEX IF NOT EXISTS idx_mat_checklist_form ON mat_checklist_item(form_id, position)"]
SPALTEN_20 = (
    ("mat_category", "items_have_length", "INTEGER NOT NULL DEFAULT 0 CHECK (items_have_length IN (0, 1))"),
    ("mat_item", "length_m", "REAL CHECK (length_m IS NULL OR (length_m > 0 AND length_m < 10000))"),
)


def _umbauen_checklist(conn):
    """mat_checklist_item mit dem erweiterten CHECK neu aufbauen – wie _umbauen, nur ohne AUTOINCREMENT-Pflege: Die
    Tabelle vergibt Kennungen ohne sqlite_sequence, und Prüfpunkte stehen nicht im Journal. Alle Zeilen und Kennungen
    bleiben; Fremdschlüssel sind aus (migrieren), mat_inspection_result.checklist_item_id zeigt danach wieder hin."""
    alt = _spalten(conn, "mat_checklist_item")
    conn.execute("DROP TABLE IF EXISTS mat_checklist_item_neu")
    conn.execute(CHECKLIST_20.format(name="mat_checklist_item_neu"))
    gemeinsam = ", ".join(s for s in alt if s in _spalten(conn, "mat_checklist_item_neu"))
    conn.execute(f"INSERT INTO mat_checklist_item_neu ({gemeinsam}) SELECT {gemeinsam} FROM mat_checklist_item")
    conn.execute("DROP TABLE mat_checklist_item")
    conn.execute("ALTER TABLE mat_checklist_item_neu RENAME TO mat_checklist_item")
    for befehl in CHECKLIST_INDIZES:
        conn.execute(befehl)


def _schritt_20(conn):
    """Artikellänge (Wunsch vom 22.10.2026): die beiden Spalten, wenn sie fehlen, und mat_checklist_item mit dem CHECK,
    der die Art „laenge“ kennt – umgebaut nur, wenn er sie noch nicht kennt. Ein zweiter Lauf ändert nichts."""
    for tabelle, spalte, art in SPALTEN_20:
        if spalte not in _spalten(conn, tabelle):
            conn.execute(f"ALTER TABLE {tabelle} ADD COLUMN {spalte} {art}")
    tabelle = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'mat_checklist_item'").fetchone()
    if "'laenge'" not in tabelle[0]:
        _umbauen_checklist(conn)


# --- Schritt 21 (Phase 4 · Lieferung 2): Sets mit Komponenten ----------------------------------------------------------
# Grenzen der Stückliste (Entwurf A) – der Dienst prüft sie vor dem Schreiben (services/stueckliste.py), die CHECKs sind
# das Netz dahinter.
STUECKLISTE_POSITIONEN_MAX, BESTANDTEIL_ANZAHL_MAX, SET_TEILE_MAX, BEZEICHNUNG_MAX = 30, 20, 50, 120
TABELLEN_21 = [
    # Die Stückliste eines Set-Produkts. Ein Bestandteil-Produkt lässt sich nicht löschen, solange es hier steht (RESTRICT;
    # der Dienst antwortet vorher 409 mit dem Set); mit dem Set-Produkt geht seine Stückliste (es lässt sich ohnehin nur
    # ohne Artikel löschen). Nicht einzeln geführte Bestandteile (Tasche, Seilsatz) sind nur Text – so trifft ein Rückruf
    # keinen Bestandteil ins Leere.
    """CREATE TABLE IF NOT EXISTS mat_product_component (
      id                   INTEGER PRIMARY KEY,
      set_product_id       INTEGER NOT NULL REFERENCES mat_product(id) ON DELETE CASCADE,
      component_product_id INTEGER REFERENCES mat_product(id) ON DELETE RESTRICT,
      bezeichnung          TEXT NOT NULL CHECK (trim(bezeichnung) <> '' AND length(bezeichnung) <= """
    + str(BEZEICHNUNG_MAX) + """),
      anzahl               INTEGER NOT NULL DEFAULT 1 CHECK (anzahl BETWEEN 1 AND """ + str(BESTANDTEIL_ANZAHL_MAX) + """),
      einzeln              INTEGER NOT NULL DEFAULT 0 CHECK (einzeln IN (0, 1)),
      austausch            TEXT NOT NULL DEFAULT 'nicht_belegt' CHECK (austausch IN """ + _in(AUSTAUSCH) + """),
      position             INTEGER NOT NULL DEFAULT 0,
      CHECK ((einzeln = 1) = (component_product_id IS NOT NULL)),
      CHECK (component_product_id IS NOT set_product_id)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_component_set ON mat_product_component(set_product_id, position)",
    "CREATE INDEX IF NOT EXISTS idx_mat_component_teil ON mat_product_component(component_product_id) "
    "WHERE component_product_id IS NOT NULL",
    # Die Stückliste als Kopie je Set, beim Anlegen geschrieben (services/sets.set_anlegen): Vollständigkeit, Tausch und
    # die Bestandteil-Zeilen im Set-Protokoll lesen daraus – eine spätere Änderung der Stückliste färbt kein angelegtes
    # Set um. Unveränderlich; weg nur mit dem (ungeprüften) Set. Seit Schritt 22 als Ganzes ersetzbar („Stückliste
    # übertragen“, TRIGGER_22).
    """CREATE TABLE IF NOT EXISTS mat_item_set_slot (
      id          INTEGER PRIMARY KEY,
      set_item_id INTEGER NOT NULL REFERENCES mat_item(id) ON DELETE CASCADE,
      position    INTEGER NOT NULL DEFAULT 0,
      product_id  INTEGER REFERENCES mat_product(id),
      bezeichnung TEXT NOT NULL,
      anzahl      INTEGER NOT NULL CHECK (anzahl BETWEEN 1 AND """ + str(BESTANDTEIL_ANZAHL_MAX) + """),
      einzeln     INTEGER NOT NULL CHECK (einzeln IN (0, 1)),
      austausch   TEXT NOT NULL CHECK (austausch IN """ + _in(AUSTAUSCH) + """),
      CHECK ((einzeln = 1) = (product_id IS NOT NULL))
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_slot_set ON mat_item_set_slot(set_item_id, position)",
    "CREATE INDEX IF NOT EXISTS idx_mat_slot_produkt ON mat_item_set_slot(product_id) WHERE product_id IS NOT NULL",
    # Set prüfen als kleiner Ablauf (Entwurf E) – kein mat_round: folder_id, Sammelprotokoll und Durchgangsregeln bleiben,
    # wie sie sind. round_id: im Ordner-Durchgang eröffnet. Höchstens ein offener Lauf je Set (Index).
    """CREATE TABLE IF NOT EXISTS mat_set_lauf (
      id                INTEGER PRIMARY KEY AUTOINCREMENT,
      set_item_id       INTEGER NOT NULL REFERENCES mat_item(id),
      round_id          INTEGER REFERENCES mat_round(id),
      opened_at         TEXT NOT NULL,
      opened_by         INTEGER REFERENCES users(id) ON DELETE SET NULL,
      opened_by_name    TEXT NOT NULL DEFAULT '',
      closed_at         TEXT,
      state             TEXT NOT NULL DEFAULT 'offen' CHECK (state IN """ + _in(SET_LAUF_STAND) + """),
      set_inspection_id INTEGER REFERENCES mat_inspection(id),   -- die Prüfung des Set-Artikels, die den Lauf schließt
      CHECK ((state = 'offen') = (closed_at IS NULL))
    )""",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_set_lauf_offen ON mat_set_lauf(set_item_id) WHERE state = 'offen'",
    "CREATE INDEX IF NOT EXISTS idx_mat_set_lauf_set ON mat_set_lauf(set_item_id, opened_at)",
    # Die Teiletabelle des Set-Protokolls (= P-Protokoll der Prüfung des Set-Artikels): Kopie zum Festschreibezeitpunkt –
    # je Teil Nummern, Ergebnis, Protokoll-ID und Prüfsumme seiner Prüfung (oder „übernommen“), je nicht einzeln
    # geführtem Bestandteil „vorhanden“. Geschützt wie mat_inspection_result (TRIGGER_21).
    """CREATE TABLE IF NOT EXISTS mat_set_protokoll_zeile (
      id             INTEGER PRIMARY KEY,
      inspection_id  INTEGER NOT NULL REFERENCES mat_inspection(id) ON DELETE CASCADE,
      position       INTEGER NOT NULL DEFAULT 0,
      art            TEXT NOT NULL CHECK (art IN """ + _in(SET_ZEILENARTEN) + """),
      bezeichnung    TEXT NOT NULL DEFAULT '',
      seriennummer   TEXT NOT NULL DEFAULT '',
      inventarnummer TEXT NOT NULL DEFAULT '',
      ergebnis       TEXT CHECK (ergebnis IS NULL OR ergebnis IN """ + _in(ERGEBNISSE_1) + """),
      protokoll_id   TEXT,
      pruefsumme     TEXT,
      vorhanden      INTEGER CHECK (vorhanden IS NULL OR vorhanden IN (0, 1)),
      uebernommen    INTEGER NOT NULL DEFAULT 0 CHECK (uebernommen IN (0, 1))
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_set_zeile ON mat_set_protokoll_zeile(inspection_id, position)",
]
SPALTEN_21 = (
    ("mat_product", "is_set", "INTEGER NOT NULL DEFAULT 0 CHECK (is_set IN (0, 1))"),
    # Teil eines Sets: die Kennung des Set-Artikels (eine Ebene – TRIGGER_21).
    ("mat_item", "parent_item_id", "INTEGER REFERENCES mat_item(id)"),
    # Sperrursache: NULL frei; „eigen“ eigener Grund dieses Artikels; „set“ nur im Set-Verbund gesperrt (am Teil: das Set
    # ist gesperrt; am Set-Artikel: wegen eines Teils oder der Unvollständigkeit).
    ("mat_item", "lock_cause", "TEXT CHECK (lock_cause IS NULL OR lock_cause IN " + _in(SPERRURSACHEN) + ")"),
    # Nur an der Set-Zeile: Ursprung der laufenden Set-Sperre – „set“ (eigener Grund des Set-Artikels: der Freigabe-Lauf
    # prüft alle Teile) oder „teil“ (ein Teil oder die Vollständigkeit: geprüft werden der Set-Artikel und die Teile mit
    # set_pruefen). NULL, solange das Set frei ist.
    ("mat_item", "set_lock_origin", "TEXT CHECK (set_lock_origin IS NULL OR set_lock_origin IN "
     + _in(SET_SPERRE_URSPRUNG) + ")"),
    # An einem Teil: im nächsten Freigabe-Lauf zu prüfen – neu eingesetzt oder seit Beginn der Set-Sperre aus eigenem
    # Grund gesperrt (Entscheidung vom 23.10.2026). Seit L2b auch an der Zeile des Set-Artikels: ein Bestandteil wurde
    # ersetzt (sets.bestandteil_markieren; ohne Schemaschritt). Freigabe und Aussondern setzen es zurück.
    ("mat_item", "set_pruefen", "INTEGER NOT NULL DEFAULT 0 CHECK (set_pruefen IN (0, 1))"),
    # Prüfungen eines Set-Prüflaufs (Teile und Set-Artikel).
    ("mat_inspection", "set_lauf_id", "INTEGER REFERENCES mat_set_lauf(id)"),
)
INDIZES_21 = [
    "CREATE INDEX IF NOT EXISTS idx_mat_item_parent ON mat_item(parent_item_id) WHERE parent_item_id IS NOT NULL",
    "CREATE INDEX IF NOT EXISTS idx_mat_inspection_set_lauf ON mat_inspection(set_lauf_id) WHERE set_lauf_id IS NOT NULL",
]
# Die Meldungstexte der Trigger aus Schritt 21 bleiben, wie sie ausgeliefert wurden – auch mit dem alten Begriff
# „Hersteller-Set“ (seit dem 24.10.2026 heißt es „Set“, S1): Ein geänderter Text wiche zwischen frischer und migrierter
# Datenbank ab. Die Dienste weisen vorher mit eigenem Text ab.
TEIL_REGEL = ("'Ein Teil gehört zu genau einem Hersteller-Set: Produkt laut dessen Stückliste, eine Ebene, beide nicht "
              "ausgesondert – und ein Teil wechselt das Set nur über „entnehmen“.'")
SET_PRODUKT_FEST = "'Das Produkt eines Sets und seiner Teile steht fest – ebenso, ob ein Artikel ein Set ist.'"
SET_UMSCHALTEN = ("'„Hersteller-Set“ lässt sich nur umschalten, solange es keine Artikel des Produkts gibt, das Produkt in "
                  "keiner Stückliste steht und (ausschalten) keine eigene hat.'")
STUECKLISTE_REGEL = "'In der Stückliste eines Hersteller-Sets stehen nur Produkte, die selbst kein Set sind.'"
SLOT_FEST = "'Die Stückliste eines angelegten Sets ist unveränderlich.'"
LAUF_FEST = "'Ein beendeter Set-Prüflauf ist unveränderlich.'"
LAUF_ZU = "'In einen beendeten Set-Prüflauf kommt keine Prüfung mehr – und nur Prüfungen des Sets und seiner Teile.'"
# Was ein Artikel als Teil eines Sets erfüllen muss (N ist NEW): kein Set-Produkt; das Set ein Set-Artikel ohne eigenes
# Set, nicht ausgesondert; das Teil nicht ausgesondert; sein Produkt steht einzeln geführt in der Kopie der Stückliste.
_TEIL_FALSCH = (
    "((SELECT p.is_set FROM mat_product p WHERE p.id = {n}.product_id) IS NOT 0 "
    "OR NOT EXISTS (SELECT 1 FROM mat_item s JOIN mat_product sp ON sp.id = s.product_id WHERE s.id = {n}.parent_item_id "
    "AND sp.is_set = 1 AND s.parent_item_id IS NULL AND s.lock_state <> 'ausgesondert') "
    "OR {n}.lock_state = 'ausgesondert' "
    "OR NOT EXISTS (SELECT 1 FROM mat_item_set_slot z WHERE z.set_item_id = {n}.parent_item_id AND z.einzeln = 1 "
    "AND z.product_id = {n}.product_id))")
_IST_SET = "(SELECT p.is_set FROM mat_product p WHERE p.id = {}) = 1"
_LAUF_UNPASSEND = (
    "(EXISTS (SELECT 1 FROM mat_set_lauf l WHERE l.id = NEW.set_lauf_id AND l.state <> 'offen') "
    "OR NOT EXISTS (SELECT 1 FROM mat_set_lauf l JOIN mat_item i ON i.id = NEW.item_id WHERE l.id = NEW.set_lauf_id "
    "AND (i.id = l.set_item_id OR i.parent_item_id = l.set_item_id)))")
# Schritt 6 mit der neuen Spalte: eine festgeschriebene bzw. abgeschlossene Prüfung wechselt auch den Set-Prüflauf nicht.
_PRUEFUNG_FEST_21 = _PRUEFUNG_FEST + ", set_lauf_id"
_PRUEFUNG_INHALT_21 = _PRUEFUNG_INHALT + ", set_lauf_id"
TRIGGER_21 = [
    # Ersetzen die Fassungen aus Schritt 6 (gleiche Namen) – vorher entfernt (_schritt_21).
    _trigger("mat_inspection_festgeschrieben", f"BEFORE UPDATE OF {_PRUEFUNG_FEST_21} ON mat_inspection",
             "OLD.locked_at IS NOT NULL", _FEST),
    _trigger("mat_inspection_abgeschlossen", f"BEFORE UPDATE OF {_PRUEFUNG_INHALT_21} ON mat_inspection",
             "OLD.completed_at IS NOT NULL", _ABGESCHLOSSEN),
    # Teil eines Sets: nur über NULL (einsetzen bzw. anlegen; entnehmen setzt NULL) und nur nach _TEIL_FALSCH.
    _trigger("mat_item_teil_neu", "BEFORE INSERT ON mat_item",
             "NEW.parent_item_id IS NOT NULL AND " + _TEIL_FALSCH.format(n="NEW"), TEIL_REGEL),
    _trigger("mat_item_teil_setzen", "BEFORE UPDATE OF parent_item_id ON mat_item",
             "NEW.parent_item_id IS NOT NULL AND NEW.parent_item_id IS NOT OLD.parent_item_id AND "
             "(OLD.parent_item_id IS NOT NULL OR " + _TEIL_FALSCH.format(n="NEW") + ")", TEIL_REGEL),
    # Produkt fest an Teilen, an Sets mit Teilen und von/zu einem Set-Produkt (wie der Dienst, bestand.artikel_aendern).
    _trigger("mat_item_set_produkt", "BEFORE UPDATE OF product_id ON mat_item",
             "NEW.product_id IS NOT OLD.product_id AND (OLD.parent_item_id IS NOT NULL "
             "OR EXISTS (SELECT 1 FROM mat_item t WHERE t.parent_item_id = OLD.id) "
             "OR " + _IST_SET.format("OLD.product_id") + " OR " + _IST_SET.format("NEW.product_id") + ")",
             SET_PRODUKT_FEST),
    # „Set“ umschalten (seit Schritt 22 nur der Katalogimport): nur ohne Artikel; ein Bestandteil wird kein Set, ein Set
    # mit Stückliste kein Nicht-Set.
    _trigger("mat_product_set_umschalten", "BEFORE UPDATE OF is_set ON mat_product",
             "NEW.is_set IS NOT OLD.is_set AND (EXISTS (SELECT 1 FROM mat_item i WHERE i.product_id = OLD.id) "
             "OR (NEW.is_set = 1 AND EXISTS (SELECT 1 FROM mat_product_component c WHERE c.component_product_id = OLD.id)) "
             "OR (NEW.is_set = 0 AND EXISTS (SELECT 1 FROM mat_product_component c WHERE c.set_product_id = OLD.id)))",
             SET_UMSCHALTEN),
    _trigger("mat_component_neu", "BEFORE INSERT ON mat_product_component",
             "(SELECT p.is_set FROM mat_product p WHERE p.id = NEW.set_product_id) IS NOT 1 OR "
             "(NEW.component_product_id IS NOT NULL AND "
             "(SELECT p.is_set FROM mat_product p WHERE p.id = NEW.component_product_id) IS NOT 0)", STUECKLISTE_REGEL),
    _trigger("mat_component_aendern", "BEFORE UPDATE OF set_product_id, component_product_id ON mat_product_component",
             "(SELECT p.is_set FROM mat_product p WHERE p.id = NEW.set_product_id) IS NOT 1 OR "
             "(NEW.component_product_id IS NOT NULL AND "
             "(SELECT p.is_set FROM mat_product p WHERE p.id = NEW.component_product_id) IS NOT 0)", STUECKLISTE_REGEL),
    # Kopie der Stückliste (bis Schritt 22 – mat_slot_neu und mat_slot_loeschen ersetzt TRIGGER_22): nur beim Anlegen
    # (Set-Artikel, noch ohne Teile und ohne Prüfung), nie ändern, weg nur mit
    # dem Set (ON DELETE CASCADE – dann gibt es die Set-Zeile schon nicht mehr; einen geprüften Artikel löscht ohnehin
    # mat_item_geprueft_loeschen nicht). INSERT OR REPLACE löscht ohne Lösch-Trigger – deshalb die Kennung beim Einfügen.
    _trigger("mat_slot_neu", "BEFORE INSERT ON mat_item_set_slot",
             "EXISTS (SELECT 1 FROM mat_item_set_slot z WHERE z.id = NEW.id) "
             "OR NOT EXISTS (SELECT 1 FROM mat_item s JOIN mat_product sp ON sp.id = s.product_id "
             "WHERE s.id = NEW.set_item_id AND sp.is_set = 1 AND s.parent_item_id IS NULL) "
             "OR EXISTS (SELECT 1 FROM mat_item t WHERE t.parent_item_id = NEW.set_item_id) "
             "OR EXISTS (SELECT 1 FROM mat_inspection x WHERE x.item_id = NEW.set_item_id AND x.completed_at IS NOT NULL)",
             SLOT_FEST),
    _trigger("mat_slot_aendern", "BEFORE UPDATE ON mat_item_set_slot", "1", SLOT_FEST),
    _trigger("mat_slot_loeschen", "BEFORE DELETE ON mat_item_set_slot",
             "EXISTS (SELECT 1 FROM mat_item s WHERE s.id = OLD.set_item_id)", SLOT_FEST),
    # Set-Prüflauf: entsteht offen an einem Set-Artikel; Set, Durchgang und Eröffnung stehen fest; beendet ist er fest;
    # gelöscht wird kein abgeschlossener und keiner, an dem eine Prüfung hängt.
    _trigger("mat_set_lauf_neu", "BEFORE INSERT ON mat_set_lauf",
             "EXISTS (SELECT 1 FROM mat_set_lauf l WHERE l.id = NEW.id) OR NEW.state <> 'offen' "
             "OR NEW.closed_at IS NOT NULL OR NEW.set_inspection_id IS NOT NULL "
             "OR NOT EXISTS (SELECT 1 FROM mat_item s JOIN mat_product sp ON sp.id = s.product_id "
             "WHERE s.id = NEW.set_item_id AND sp.is_set = 1)", LAUF_FEST),
    # Ausnahmen nur am offenen Lauf (Nachbesserung): Der Durchgang wird abgebrochen – der Lauf läuft ohne ihn weiter
    # (round_id → NULL, wie ein offener Entwurf); das Konto des Eröffners wird gelöscht – „(gelöschtes Konto)“ wie am
    # Entwurf (loeschung.py). Am beendeten Lauf bleibt beides.
    _trigger("mat_set_lauf_kopf", "BEFORE UPDATE OF id, set_item_id, round_id, opened_at, opened_by_name ON mat_set_lauf",
             "NEW.id IS NOT OLD.id OR NEW.set_item_id IS NOT OLD.set_item_id OR NEW.opened_at IS NOT OLD.opened_at "
             "OR (NEW.round_id IS NOT OLD.round_id AND NOT (OLD.state = 'offen' AND NEW.round_id IS NULL)) "
             "OR (NEW.opened_by_name IS NOT OLD.opened_by_name AND NOT (OLD.state = 'offen' "
             "AND NEW.opened_by_name = '(gelöschtes Konto)'))", LAUF_FEST),
    _trigger("mat_set_lauf_eroeffner", "BEFORE UPDATE OF opened_by ON mat_set_lauf",
             "NEW.opened_by IS NOT NULL AND NEW.opened_by IS NOT OLD.opened_by", LAUF_FEST),
    _trigger("mat_set_lauf_beendet", "BEFORE UPDATE OF state, closed_at, set_inspection_id ON mat_set_lauf",
             "OLD.state <> 'offen'", LAUF_FEST),
    _trigger("mat_set_lauf_loeschen", "BEFORE DELETE ON mat_set_lauf",
             "OLD.state = 'abgeschlossen' OR EXISTS (SELECT 1 FROM mat_inspection x WHERE x.set_lauf_id = OLD.id)",
             LAUF_FEST),
    # Prüfungen im Lauf: nur in einen offenen und nur an Set-Artikel und Teilen dieses Sets.
    _trigger("mat_inspection_in_set_lauf", "BEFORE INSERT ON mat_inspection",
             "NEW.set_lauf_id IS NOT NULL AND " + _LAUF_UNPASSEND, LAUF_ZU),
    _trigger("mat_inspection_set_lauf_wechsel", "BEFORE UPDATE OF set_lauf_id ON mat_inspection",
             "NEW.set_lauf_id IS NOT NULL AND NEW.set_lauf_id IS NOT OLD.set_lauf_id AND " + _LAUF_UNPASSEND, LAUF_ZU),
    # Teiletabelle des Set-Protokolls: wie mat_inspection_result – einfügen nur am offenen Entwurf, danach nie ändern
    # oder löschen, auch nicht per INSERT OR REPLACE.
    _trigger("mat_set_zeile_neu", "BEFORE INSERT ON mat_set_protokoll_zeile",
             _ELTERN_ZU.format("NEW") + " OR " + _ERSETZT_ZU.format("mat_set_protokoll_zeile"), _ABGESCHLOSSEN),
    _trigger("mat_set_zeile_aendern", "BEFORE UPDATE ON mat_set_protokoll_zeile",
             _ELTERN_ZU.format("OLD") + " OR " + _ELTERN_ZU.format("NEW"), _ABGESCHLOSSEN),
    _trigger("mat_set_zeile_loeschen", "BEFORE DELETE ON mat_set_protokoll_zeile", _ELTERN_ZU.format("OLD"),
             _ABGESCHLOSSEN),
]


def spalten_nachruesten(conn, spalten):
    """Fehlende Spalten anlegen (ADD COLUMN) – nur an vorhandenen Tabellen. Für _schritt_21 und für Tests, die einen
    älteren Stand nachstellen und dabei Dienste rufen, die die neuen Spalten schreiben (bis_schritt in
    tests/mat_stand.py)."""
    for tabelle, spalte, art in spalten:
        if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (tabelle,)).fetchone() \
                and spalte not in _spalten(conn, tabelle):
            conn.execute(f"ALTER TABLE {tabelle} ADD COLUMN {spalte} {art}")


def _schritt_21(conn):
    """Sets mit Komponenten (Phase 4 · Lieferung 2): neue Tabellen, die Spalten aus SPALTEN_21, wenn sie fehlen, Indizes und
    Trigger; die beiden Fest-Trigger aus Schritt 6 erst entfernen, dann mit set_lauf_id neu anlegen (CREATE TRIGGER IF NOT
    EXISTS fände sonst die alte Fassung vor) – ebenso mat_set_lauf_kopf, dessen Fassung die Nachbesserung vor der
    Auslieferung geändert hat. Ein zweiter Lauf legt dieselben Trigger neu an und ändert keine Zeile."""
    for sql in TABELLEN_21:
        conn.execute(sql)
    spalten_nachruesten(conn, SPALTEN_21)
    for sql in INDIZES_21:
        conn.execute(sql)
    for name in ("mat_inspection_festgeschrieben", "mat_inspection_abgeschlossen", "mat_set_lauf_kopf"):
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    for sql in TRIGGER_21:
        conn.execute(sql)


# Schritt 22 (Sets anlegen und Stückliste übertragen): Die Kopie der Stückliste ändert sich nur als Ganzes – nie an einem
# ausgesonderten Set und nie während einer offenen Set-Prüfung (setkopie.uebertragen schreibt neu und löscht die alten
# Zeilen). Die Texte der übrigen Trigger aus Schritt 21 bleiben, wie sie ausgeliefert wurden. „Nur als Ganzes“ im Text von
# SLOT_FEST_22 erzwingen die Trigger NICHT: An einem freien Set ohne offene Set-Prüfung ließe direktes SQL einzelne Zeilen
# einfügen oder löschen – das „Ganze“ hält der Dienst; die Trigger schützen gegen Programmfehler an ausgesonderten Sets
# und während einer Set-Prüfung (Prüfung Sicherheit, Hinweis).
SLOT_FEST_22 = ("'Die Stückliste eines angelegten Sets ändert sich nur als Ganzes (Stückliste übertragen) – nicht an einem "
                "ausgesonderten Set und nicht während einer Set-Prüfung.'")
_SET_HAELT_KOPIE = ("EXISTS (SELECT 1 FROM mat_item s WHERE s.id = {}.set_item_id AND (s.lock_state = 'ausgesondert' "
                    "OR EXISTS (SELECT 1 FROM mat_set_lauf l WHERE l.set_item_id = s.id AND l.state = 'offen')))")
TRIGGER_22 = [
    # REPLACE über die Kennung bleibt verboten (es löschte ohne Lösch-Trigger); eingefügt wird nur an einem Set-Artikel.
    _trigger("mat_slot_neu", "BEFORE INSERT ON mat_item_set_slot",
             "EXISTS (SELECT 1 FROM mat_item_set_slot z WHERE z.id = NEW.id) "
             "OR NOT EXISTS (SELECT 1 FROM mat_item s JOIN mat_product sp ON sp.id = s.product_id "
             "WHERE s.id = NEW.set_item_id AND sp.is_set = 1 AND s.parent_item_id IS NULL) "
             "OR " + _SET_HAELT_KOPIE.format("NEW"), SLOT_FEST_22),
    # Löschen mit dem Set (ON DELETE CASCADE) geht: dann gibt es die Set-Zeile schon nicht mehr.
    _trigger("mat_slot_loeschen", "BEFORE DELETE ON mat_item_set_slot", _SET_HAELT_KOPIE.format("OLD"), SLOT_FEST_22),
]
SPALTEN_22 = (
    # Produktmeldung (Schritt 4): gemeldet ist ein Set – mit seinen Teilen als Text, wie der Melder sie kennt (S8).
    ("mat_product_request", "is_set", "INTEGER NOT NULL DEFAULT 0 CHECK (is_set IN (0, 1))"),
    ("mat_product_request", "set_teile", "TEXT NOT NULL DEFAULT ''"),
)


def _schritt_22(conn):
    """Sets anlegen und Stückliste übertragen: mat_slot_neu und mat_slot_loeschen erst entfernen, dann in der Fassung von
    TRIGGER_22 anlegen (mat_slot_aendern bleibt); die Spalten aus SPALTEN_22, wenn sie fehlen. Ein zweiter Lauf legt
    dieselben Trigger neu an und ändert keine Zeile."""
    for name in ("mat_slot_neu", "mat_slot_loeschen"):
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    for sql in TRIGGER_22:
        conn.execute(sql)
    spalten_nachruesten(conn, SPALTEN_22)


# --- Schritt 23 (24.10.2026): Änderungsanträge an alle Stammdaten, Freigabe durch die zuständigen Materialwarte ---------
# Freigabepflichtig nach der ersten abgeschlossenen Prüfung sind seitdem Produkt, Seriennummer, Herstellung, Kauf,
# Erstgebrauch, Lebensende (auch vorziehen) und das Prüfintervall am Artikel (Entscheidungen E1–E4); Bemerkung, Länge und
# das Vorziehen der nächsten Prüfung bleiben direkt (E2). Mehrere Felder eines Antrags sind EIN Sammelantrag: Die erste
# Zeile ist der Kopf (group_id NULL, ihre Kennung ist die Antrag-Nr.), jede weitere zeigt mit group_id auf ihn. Werte
# stehen als Text da (Produkt und Intervall als Zahl in Textform, CAST in den Triggern).
STAMMDATEN_FEST_23 = ("'Die Stammdaten eines Artikels stehen seit seiner ersten Prüfung fest – ändern nur über einen "
                      "bestätigten Änderungsantrag.'")
PRODUKT_FEST_23 = ("'Das Produkt eines Artikels steht seit seiner ersten Prüfung fest – wechseln nur über einen bestätigten "
                   "Änderungsantrag.'")
GRUPPE_23 = ("'Je Artikel höchstens ein offener Änderungsantrag – weitere Felder gehören in denselben Antrag (gleicher "
             "Antragsteller, Zeitpunkt und Begründung).'")
# Die Tabelle aus Schritt 17 mit allen Feldern im CHECK und der Spalte group_id (Kopf des Sammelantrags).
ANTRAG_TABELLE_23 = (ANTRAG_TABELLE_17
                     .replace("CHECK (field IN " + _in(ANTRAGSFELDER_15) + ")", "CHECK (field IN " + _in(ANTRAGSFELDER_23) + ")", 1)
                     .replace("      applied_at       TEXT,",
                              "      group_id         INTEGER REFERENCES mat_item_change(id),   -- NULL: Kopf, sonst sein Kopf\n"
                              "      applied_at       TEXT,", 1)
                     .replace("      CHECK (new_value IS NOT old_value),",
                              "      CHECK (new_value IS NOT old_value),\n"
                              "      CHECK (field NOT IN ('product_id', 'retire_by') OR new_value IS NOT NULL),\n"
                              "      CHECK (group_id IS NULL OR group_id < id),", 1))
ANTRAG_INDIZES_23 = ANTRAG_INDIZES + [
    "CREATE INDEX IF NOT EXISTS idx_mat_item_change_gruppe ON mat_item_change(group_id)",
]
# Feld des Antrags → Spalte am Artikel. Lebensende: der von Hand gesetzte Teil (retire_by_manual); das wirksame retire_by
# rechnet der Dienst daraus und aus Herstellung und Lebensdauer (es folgt auch einer Korrektur im Katalog).
_ANTRAG_SPALTEN_23 = {"product_id": "product_id", "serial_no": "serial_no", "manufactured_on": "manufactured_on",
                      "purchased_on": "purchased_on", "first_use_on": "first_use_on",
                      "interval_months": "interval_months", "retire_by": "retire_by_manual"}


def _deckt_23(feld, praefix="c."):
    """Bedingung über eine Antragszeile: Sie meint genau diese Änderung der Spalte (alter und neuer Wert). Beim Lebensende
    ist der alte Wert das wirksame Lebensende (retire_by), der neue das von Hand gesetzte."""
    spalte = _ANTRAG_SPALTEN_23[feld]
    alt = "OLD.retire_by" if feld == "retire_by" else f"CAST(OLD.{spalte} AS TEXT)"
    return (f"{praefix}field = '{feld}' AND {praefix}old_value IS {alt} "
            f"AND {praefix}new_value IS CAST(NEW.{spalte} AS TEXT)")


def _ungedeckt_23(feld):
    """Die Spalte ändert sich, und kein bestätigter, noch nicht angewendeter Antrag deckt das."""
    spalte = _ANTRAG_SPALTEN_23[feld]
    return (f"NEW.{spalte} IS NOT OLD.{spalte} AND NOT EXISTS (SELECT 1 FROM mat_item_change c WHERE c.item_id = OLD.id "
            f"AND c.status = 'bestaetigt' AND c.applied_at IS NULL AND {_deckt_23(feld)})")


_FEST_23 = [
    "(" + _ungedeckt_23("serial_no") + ")",
    # Das Herstelldatum wird nach der ersten Prüfung nie leer (Schritt 17) – auch nicht per Antrag.
    "(NEW.manufactured_on IS NOT OLD.manufactured_on AND NEW.manufactured_on IS NULL)",
    "(" + _ungedeckt_23("manufactured_on") + ")",
    "(" + _ungedeckt_23("purchased_on") + ")",
    "(" + _ungedeckt_23("first_use_on") + ")",
    "(" + _ungedeckt_23("interval_months") + ")",
    # Beim Produktwechsel folgt das von Hand gesetzte Lebensende dem neuen Produkt – den Wechsel deckt
    # mat_item_produkt_fest.
    "(NEW.product_id IS OLD.product_id AND " + _ungedeckt_23("retire_by") + ")",
]
TRIGGER_23_ARTIKEL = [
    # Ersetzt die Fassung aus Schritt 17 (gleicher Name): nach der ersten Prüfung jede Änderung einer freigabepflichtigen
    # Spalte nur, wenn ein bestätigter Antrag sie deckt – kein Nachtragen bei Metall mehr (E3). Länge, Bemerkung und
    # nächste Prüfung gehören nicht dazu (E2).
    _trigger("mat_item_stammdaten_fest", "BEFORE UPDATE OF serial_no, manufactured_on, purchased_on, first_use_on, "
             "interval_months, retire_by_manual ON mat_item",
             "(" + " OR ".join(_FEST_23) + ") AND " + _GEPRUEFT, STAMMDATEN_FEST_23),
    # Ersetzt die Fassung aus Schritt 16 (gleicher Name): das Produkt nach der ersten Prüfung nur per Antrag (E4).
    _trigger("mat_item_produkt_fest", "BEFORE UPDATE OF product_id ON mat_item",
             _ungedeckt_23("product_id") + " AND " + _GEPRUEFT, PRODUKT_FEST_23),
    # Ersetzt die Fassung aus Schritt 15: Ein bestätigter Antrag wirkt genau einmal – jede Zeile, deren Änderung diese
    # Anweisung ausführt, ist danach angewendet.
    "CREATE TRIGGER IF NOT EXISTS mat_item_antrag_angewendet AFTER UPDATE OF "
    + ", ".join(_ANTRAG_SPALTEN_23.values()) + " ON mat_item WHEN "
    + " OR ".join(f"NEW.{s} IS NOT OLD.{s}" for s in _ANTRAG_SPALTEN_23.values())
    + " BEGIN UPDATE mat_item_change SET applied_at = strftime('%Y-%m-%dT%H:%M:%S+00:00', 'now') "
    "WHERE item_id = NEW.id AND status = 'bestaetigt' AND applied_at IS NULL AND ("
    + " OR ".join(f"(NEW.{_ANTRAG_SPALTEN_23[f]} IS NOT OLD.{_ANTRAG_SPALTEN_23[f]} AND {_deckt_23(f, '')})"
                  for f in _ANTRAG_SPALTEN_23)
    + "); END",
]
TRIGGER_23_ANTRAG = [
    # Wie Schritt 15, mit group_id: Inhalt eines Antrags nie ändern (die übrigen aus Schritt 15 und 17 unverändert).
    _trigger("mat_item_change_inhalt", "BEFORE UPDATE OF id, item_id, field, old_value, new_value, reason, "
             "created_by_name, created_at, group_id ON mat_item_change", "1", ANTRAG_FEST),
] + TRIGGER_15_ANTRAG[1:] + TRIGGER_17 + [
    # Ein Sammelantrag je Artikel: ein Kopf nur, wenn am Artikel nichts offen ist; eine weitere Zeile nur zu einem offenen
    # Kopf desselben Artikels mit demselben Antragsteller, Zeitpunkt und derselben Begründung (antrag.stellen schreibt
    # alle Zeilen in einer Transaktion). Ein Vier-Augen-Trigger fehlt bewusst: Wer zuständig ist, entscheidet auch den
    # eigenen Antrag (Entscheidung E5).
    _trigger("mat_item_change_gruppe", "BEFORE INSERT ON mat_item_change",
             "(NEW.group_id IS NULL AND EXISTS (SELECT 1 FROM mat_item_change c WHERE c.item_id = NEW.item_id "
             "AND c.status = 'offen')) OR (NEW.group_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM mat_item_change k "
             "WHERE k.id = NEW.group_id AND k.group_id IS NULL AND k.item_id = NEW.item_id AND k.status = 'offen' "
             "AND k.created_by IS NEW.created_by AND k.created_by_name = NEW.created_by_name "
             "AND k.created_at = NEW.created_at AND k.reason = NEW.reason))", GRUPPE_23),
]
# Alle Trigger an mat_item_change (Schritte 15, 17, 23) – ein zweiter Lauf entfernt sie und legt sie neu an.
ANTRAG_TRIGGER_23 = tuple(x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in TRIGGER_23_ANTRAG)


def _schritt_23(conn):
    """Änderungsanträge an alle Stammdaten (Wunsch vom 24.10.2026): die drei Artikeltrigger, die mat_item_change lesen,
    entfernen (beim Umbau fehlt die Tabelle kurz); mat_item_change mit allen Feldern im CHECK und group_id neu aufbauen –
    nur, wenn ihr CHECK „purchased_on“ noch nicht kennt (alle Zeilen, Kennungen und der AUTOINCREMENT-Stand bleiben;
    Altanträge sind Einzelanträge, group_id NULL); ihre Trigger entfernen und in der Fassung von Schritt 23 anlegen, dann
    die Artikeltrigger. Ein zweiter Lauf baut nichts um und ändert keine Zeile."""
    for name in ("mat_item_stammdaten_fest", "mat_item_antrag_angewendet", "mat_item_produkt_fest"):
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    tabelle = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'mat_item_change'").fetchone()
    if "'purchased_on'" not in tabelle[0]:
        stand = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'mat_item_change'").fetchone()
        _umbauen(conn, "mat_item_change", ANTRAG_TABELLE_23, ANTRAG_INDIZES_23, "item_change")
        if stand:
            conn.execute("UPDATE sqlite_sequence SET seq = MAX(seq, ?) WHERE name = 'mat_item_change'", (stand[0],))
    for name in ANTRAG_TRIGGER_23:
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    for sql in TRIGGER_23_ANTRAG + TRIGGER_23_ARTIKEL:
        conn.execute(sql)


# --- Schritt 24: Lebensende per Antrag auch wieder nach hinten (Wunsch vom 25.10.2026) --------------------------------
# Ein Antrag auf das Lebensende darf ein vorgezogenes bis zur Rechnung aus Herstellung und Lebensdauer zurücksetzen.
# Genau auf die Rechnung wird das von Hand gesetzte Lebensende leer – der Antrag nennt dann als neuen Wert das wirksame
# Lebensende (retire_by), das der Dienst in derselben Anweisung schreibt. Die übrigen Felder wie in Schritt 23.

def _deckt_24(feld, praefix="c."):
    """Wie _deckt_23; beim Lebensende deckt die Zeile auch „von Hand gesetztes wird leer, wirksam ist der neue Wert“."""
    if feld != "retire_by":
        return _deckt_23(feld, praefix)
    return (f"{praefix}field = 'retire_by' AND {praefix}old_value IS OLD.retire_by "
            f"AND ({praefix}new_value IS CAST(NEW.retire_by_manual AS TEXT) "
            f"OR (NEW.retire_by_manual IS NULL AND {praefix}new_value IS NEW.retire_by))")


def _ungedeckt_24(feld):
    spalte = _ANTRAG_SPALTEN_23[feld]
    return (f"NEW.{spalte} IS NOT OLD.{spalte} AND NOT EXISTS (SELECT 1 FROM mat_item_change c WHERE c.item_id = OLD.id "
            f"AND c.status = 'bestaetigt' AND c.applied_at IS NULL AND {_deckt_24(feld)})")


_FEST_24 = [
    "(" + _ungedeckt_24("serial_no") + ")",
    "(NEW.manufactured_on IS NOT OLD.manufactured_on AND NEW.manufactured_on IS NULL)",
    "(" + _ungedeckt_24("manufactured_on") + ")",
    "(" + _ungedeckt_24("purchased_on") + ")",
    "(" + _ungedeckt_24("first_use_on") + ")",
    "(" + _ungedeckt_24("interval_months") + ")",
    "(NEW.product_id IS OLD.product_id AND " + _ungedeckt_24("retire_by") + ")",
]
TRIGGER_24_ARTIKEL = [
    # Ersetzen die Fassungen aus Schritt 23 (gleiche Namen); mat_item_produkt_fest bleibt, wie Schritt 23 es anlegt.
    _trigger("mat_item_stammdaten_fest", "BEFORE UPDATE OF serial_no, manufactured_on, purchased_on, first_use_on, "
             "interval_months, retire_by_manual ON mat_item",
             "(" + " OR ".join(_FEST_24) + ") AND " + _GEPRUEFT, STAMMDATEN_FEST_23),
    "CREATE TRIGGER IF NOT EXISTS mat_item_antrag_angewendet AFTER UPDATE OF "
    + ", ".join(_ANTRAG_SPALTEN_23.values()) + " ON mat_item WHEN "
    + " OR ".join(f"NEW.{s} IS NOT OLD.{s}" for s in _ANTRAG_SPALTEN_23.values())
    + " BEGIN UPDATE mat_item_change SET applied_at = strftime('%Y-%m-%dT%H:%M:%S+00:00', 'now') "
    "WHERE item_id = NEW.id AND status = 'bestaetigt' AND applied_at IS NULL AND ("
    + " OR ".join(f"(NEW.{_ANTRAG_SPALTEN_23[f]} IS NOT OLD.{_ANTRAG_SPALTEN_23[f]} AND {_deckt_24(f, '')})"
                  for f in _ANTRAG_SPALTEN_23)
    + "); END",
]


def _schritt_24(conn):
    """Lebensende per Antrag auch wieder nach hinten (Wunsch vom 25.10.2026): die zwei Artikeltrigger, die das
    Lebensende decken, in der Fassung von Schritt 24 – entfernen und neu anlegen (ein zweiter Lauf ändert nichts)."""
    for name in ("mat_item_stammdaten_fest", "mat_item_antrag_angewendet"):
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    for sql in TRIGGER_24_ARTIKEL:
        conn.execute(sql)


# --- Schritt 25: Bestandteil-Liste an normalen Produkten und Seriennummern der Bestandteile (Wunsch vom 25.10.2026) ----
# Ein Produkt, das kein Set ist, kann eine Bestandteil-Liste haben – nur Text (Bezeichnung und Anzahl), in derselben
# Tabelle wie die Stückliste eines Sets (mat_product_component: einzeln 0, ohne Produkt, Austausch „nicht belegt“). Der
# Spaltenname set_product_id passt dann nicht mehr wörtlich: Er nennt das Produkt, dem die Liste gehört. Die Trigger aus
# Schritt 21 ließen Positionen nur an einem Set zu; die Fassung von Schritt 25 lässt am Nicht-Set Text-Positionen zu.
STUECKLISTE_REGEL_25 = ("'Die Stückliste eines Sets nennt nur Produkte, die selbst kein Set sind; ein Produkt, das kein Set "
                        "ist, hat nur Bestandteile als Text.'")
_POSITION_FALSCH_25 = (
    "(SELECT p.is_set FROM mat_product p WHERE p.id = NEW.set_product_id) IS NULL "
    "OR ((SELECT p.is_set FROM mat_product p WHERE p.id = NEW.set_product_id) = 0 AND NEW.einzeln <> 0) "
    "OR ((SELECT p.is_set FROM mat_product p WHERE p.id = NEW.set_product_id) = 1 AND NEW.component_product_id IS NOT NULL "
    "AND (SELECT p.is_set FROM mat_product p WHERE p.id = NEW.component_product_id) IS NOT 0)")
# Seriennummern der Bestandteile (Zusatz S1–S3): am Artikel je Position und Stück freiwillig eine Nummer – nur an
# Positionen einer Bestandteil-Liste (nicht einzeln geführt, Produkt kein Set). Bis zur ersten abgeschlossenen Prüfung
# direkt; danach nur in einer Prüfung (der Prüfer trägt sie an der Zeile „… vorhanden“ ein, das Protokoll hält alt → neu
# fest) oder über einen bestätigten Änderungsantrag (Feld component_serial). Eine leere Nummer ist keine Zeile. Fällt eine
# Position weg (oder ihr Stück, weil die Anzahl sinkt) oder wechselt der Artikel das Produkt, gilt die Nummer nicht mehr
# und darf weg – Journal und Protokolle behalten sie.
SERIE_MAX = 80
TEILNUMMER_FEST = ("'Die Seriennummern der Bestandteile stehen seit der ersten Prüfung fest – ändern nur in einer Prüfung "
                   "oder über einen bestätigten Änderungsantrag.'")
TEILNUMMER_POSITION = ("'Eine Seriennummer gehört zu einem Stück einer Bestandteil-Position des Produkts dieses Artikels "
                       "(nur Text-Bestandteile, kein Set).'")
TABELLEN_25 = [
    """CREATE TABLE IF NOT EXISTS mat_item_component_serial (
      id           INTEGER PRIMARY KEY,
      item_id      INTEGER NOT NULL REFERENCES mat_item(id) ON DELETE CASCADE,
      component_id INTEGER NOT NULL REFERENCES mat_product_component(id) ON DELETE CASCADE,
      stueck       INTEGER NOT NULL CHECK (stueck BETWEEN 1 AND """ + str(BESTANDTEIL_ANZAHL_MAX) + """),
      serial_no    TEXT NOT NULL CHECK (trim(serial_no) <> '' AND length(serial_no) <= """ + str(SERIE_MAX) + """),
      updated_at   TEXT NOT NULL,
      UNIQUE (item_id, component_id, stueck)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_teilnummer_position ON mat_item_component_serial(component_id)",
    # Die Suche nach einer Nummer (Treffer ist der Artikel, in dem das Teil steckt).
    "CREATE INDEX IF NOT EXISTS idx_mat_teilnummer_serie ON mat_item_component_serial(serial_no COLLATE NOCASE)",
]
SPALTEN_25 = (
    # An einer Prüfzeile „… vorhanden“ einer Bestandteil-Liste: die Position (ohne Fremdschlüssel – die Zeile bleibt, wenn
    # die Position später wegfällt) und je Stück {"alt", "neu"} als JSON: alt die Nummer beim Festschreiben, neu die vom
    # Prüfer eingetragene (null: nicht angefasst). Geschützt wie die übrigen Spalten der Zeile (mat_result_bestandteil).
    ("mat_inspection_result", "component_id", "INTEGER"),
    ("mat_inspection_result", "component_serials", "TEXT"),
)
_TEIL_GEPRUEFT = "EXISTS (SELECT 1 FROM mat_inspection x WHERE x.item_id = {n}.item_id AND x.completed_at IS NOT NULL)"
_TEIL_POSITION = ("EXISTS (SELECT 1 FROM mat_product_component k JOIN mat_item i ON i.id = {n}.item_id "
                  "JOIN mat_product p ON p.id = k.set_product_id WHERE k.id = {n}.component_id "
                  "AND k.set_product_id = i.product_id AND p.is_set = 0 AND k.einzeln = 0 AND k.anzahl >= {n}.stueck)")
_TEIL_ANTRAG = ("EXISTS (SELECT 1 FROM mat_item_change c WHERE c.item_id = {n}.item_id AND c.field = 'component_serial' "
                "AND c.component_id = {n}.component_id AND c.stueck = {n}.stueck AND c.status = 'bestaetigt' "
                "AND c.applied_at IS NULL AND c.old_value IS {alt} AND c.new_value IS {neu})")
_TEIL_PRUEFUNG = ("EXISTS (SELECT 1 FROM mat_inspection x JOIN mat_inspection_result r ON r.inspection_id = x.id "
                  "WHERE x.item_id = {n}.item_id AND x.completed_at IS NULL AND r.component_id = {n}.component_id "
                  "AND json_extract(r.component_serials, '$[' || ({n}.stueck - 1) || '].neu') IS {neu})")
_TEIL_BISHER = ("(SELECT s.serial_no FROM mat_item_component_serial s WHERE s.item_id = NEW.item_id "
                "AND s.component_id = NEW.component_id AND s.stueck = NEW.stueck)")
_TEIL_ANGEWENDET = ("UPDATE mat_item_change SET applied_at = strftime('%Y-%m-%dT%H:%M:%S+00:00', 'now') "
                    "WHERE item_id = {n}.item_id AND field = 'component_serial' AND component_id = {n}.component_id "
                    "AND stueck = {n}.stueck AND status = 'bestaetigt' AND applied_at IS NULL "
                    "AND old_value IS {alt} AND new_value IS {neu};")
TRIGGER_25 = [
    # Ersetzen die Fassungen aus Schritt 21 (gleiche Namen).
    _trigger("mat_component_neu", "BEFORE INSERT ON mat_product_component", _POSITION_FALSCH_25, STUECKLISTE_REGEL_25),
    _trigger("mat_component_aendern", "BEFORE UPDATE OF set_product_id, component_product_id, einzeln "
             "ON mat_product_component", _POSITION_FALSCH_25, STUECKLISTE_REGEL_25),
    # Eine abgeschlossene Prüfung behält ihre Bestandteil-Spalten wie alle anderen (mat_result_aendern aus Schritt 6).
    _trigger("mat_result_bestandteil", "BEFORE UPDATE OF component_id, component_serials ON mat_inspection_result",
             _ELTERN_ZU.format("OLD") + " OR " + _ELTERN_ZU.format("NEW"), _ABGESCHLOSSEN),
    # Seriennummern der Bestandteile: nur an einer gültigen Position; INSERT OR REPLACE über die Kennung nie (es löschte
    # ohne Lösch-Trigger) – über (Artikel, Position, Stück) ersetzt deckt der Einfüge-Trigger mit dem bisherigen Wert.
    _trigger("mat_teilnummer_position", "BEFORE INSERT ON mat_item_component_serial",
             "NOT " + _TEIL_POSITION.format(n="NEW"), TEILNUMMER_POSITION),
    _trigger("mat_teilnummer_neu", "BEFORE INSERT ON mat_item_component_serial",
             "EXISTS (SELECT 1 FROM mat_item_component_serial s WHERE s.id = NEW.id) OR (" + _TEIL_GEPRUEFT.format(n="NEW")
             + " AND NOT (" + _TEIL_ANTRAG.format(n="NEW", alt=_TEIL_BISHER, neu="NEW.serial_no") + " OR "
             + _TEIL_PRUEFUNG.format(n="NEW", neu="NEW.serial_no") + "))", TEILNUMMER_FEST),
    _trigger("mat_teilnummer_schluessel", "BEFORE UPDATE OF id, item_id, component_id, stueck ON mat_item_component_serial",
             "NEW.id IS NOT OLD.id OR NEW.item_id IS NOT OLD.item_id OR NEW.component_id IS NOT OLD.component_id "
             "OR NEW.stueck IS NOT OLD.stueck", TEILNUMMER_POSITION),
    _trigger("mat_teilnummer_aendern", "BEFORE UPDATE OF serial_no ON mat_item_component_serial",
             "NEW.serial_no IS NOT OLD.serial_no AND " + _TEIL_GEPRUEFT.format(n="OLD") + " AND NOT ("
             + _TEIL_ANTRAG.format(n="OLD", alt="OLD.serial_no", neu="NEW.serial_no") + " OR "
             + _TEIL_PRUEFUNG.format(n="OLD", neu="NEW.serial_no") + ")", TEILNUMMER_FEST),
    # Löschen: eine Nummer, die noch gilt (Position des Produkts, Stück vorhanden), nach der ersten Prüfung nur gedeckt.
    # Mit der Position (ON DELETE CASCADE), dem Artikel oder nach einem Produktwechsel gilt sie nicht mehr.
    _trigger("mat_teilnummer_loeschen", "BEFORE DELETE ON mat_item_component_serial",
             _TEIL_GEPRUEFT.format(n="OLD") + " AND " + _TEIL_POSITION.format(n="OLD") + " AND NOT ("
             + _TEIL_ANTRAG.format(n="OLD", alt="OLD.serial_no", neu="NULL") + " OR "
             + _TEIL_PRUEFUNG.format(n="OLD", neu="''") + ")", TEILNUMMER_FEST),
    # Ein bestätigter Antrag wirkt genau einmal – wie mat_item_antrag_angewendet.
    "CREATE TRIGGER IF NOT EXISTS mat_teilnummer_antrag_neu AFTER INSERT ON mat_item_component_serial BEGIN "
    + _TEIL_ANGEWENDET.format(n="NEW", alt="NULL", neu="NEW.serial_no") + " END",
    "CREATE TRIGGER IF NOT EXISTS mat_teilnummer_antrag_aendern AFTER UPDATE OF serial_no ON mat_item_component_serial "
    "WHEN NEW.serial_no IS NOT OLD.serial_no BEGIN "
    + _TEIL_ANGEWENDET.format(n="NEW", alt="OLD.serial_no", neu="NEW.serial_no") + " END",
    "CREATE TRIGGER IF NOT EXISTS mat_teilnummer_antrag_loeschen AFTER DELETE ON mat_item_component_serial BEGIN "
    + _TEIL_ANGEWENDET.format(n="OLD", alt="OLD.serial_no", neu="NULL") + " END",
]
# Änderungsanträge (Schritt 23) bekommen das Feld component_serial: je Position und Stück eine Zeile mit der Position
# (component_id, ohne Fremdschlüssel – fällt sie weg, lässt sich der Antrag nur noch ablehnen), dem Stück und der
# Bezeichnung zum Zeitpunkt des Antrags (component_label, für Liste, Mail und Journal). Leer (NULL) heißt „Nummer
# entfernen“ – die Nummer ist freiwillig. Dafür wird mat_item_change wie in Schritt 23 neu aufgebaut; der eindeutige Index
# „ein offener Antrag je Artikel und Feld“ zählt die Position und das Stück mit (mehrere Nummern in einem Sammelantrag).
ANTRAG_TABELLE_25 = (ANTRAG_TABELLE_23
                     .replace("CHECK (field IN " + _in(ANTRAGSFELDER_23) + ")", "CHECK (field IN " + _in(ANTRAGSFELDER) + ")", 1)
                     .replace("      applied_at       TEXT,",
                              "      component_id     INTEGER,                                    -- nur component_serial\n"
                              "      stueck           INTEGER,\n"
                              "      component_label  TEXT NOT NULL DEFAULT '',\n"
                              "      applied_at       TEXT,", 1)
                     .replace("      CHECK (group_id IS NULL OR group_id < id),",
                              "      CHECK (group_id IS NULL OR group_id < id),\n"
                              "      CHECK ((field = 'component_serial') = (component_id IS NOT NULL AND stueck IS NOT NULL)),\n"
                              "      CHECK (stueck IS NULL OR stueck BETWEEN 1 AND " + str(BESTANDTEIL_ANZAHL_MAX) + "),", 1))
ANTRAG_INDIZES_25 = [
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_item_change_offen ON mat_item_change(item_id, field, "
    "COALESCE(component_id, 0), COALESCE(stueck, 0)) WHERE status = 'offen'",
] + [x for x in ANTRAG_INDIZES_23 if "ux_mat_item_change_offen" not in x]
TRIGGER_25_ANTRAG = [
    # Wie Schritt 23, mit den neuen Spalten: Inhalt eines Antrags nie ändern.
    _trigger("mat_item_change_inhalt", "BEFORE UPDATE OF id, item_id, field, old_value, new_value, reason, "
             "created_by_name, created_at, group_id, component_id, stueck, component_label ON mat_item_change", "1",
             ANTRAG_FEST),
] + TRIGGER_23_ANTRAG[1:]


def _schritt_25(conn):
    """Bestandteil-Liste an normalen Produkten und Seriennummern der Bestandteile (Wunsch vom 25.10.2026): die beiden
    Stücklisten-Trigger in der Fassung von Schritt 25; mat_item_change mit dem Feld component_serial neu aufbauen – nur,
    wenn ihr CHECK es noch nicht kennt (alle Zeilen, Kennungen und der AUTOINCREMENT-Stand bleiben; vorher die drei
    Artikeltrigger entfernen, die die Tabelle lesen, und danach in der Fassung von Schritt 23/24 neu anlegen); die Tabelle
    der Teilnummern, die Spalten an mat_inspection_result und alle Trigger. Ein zweiter Lauf baut nichts um, legt dieselben
    Trigger neu an und ändert keine Zeile."""
    for name in ("mat_component_neu", "mat_component_aendern", "mat_item_stammdaten_fest", "mat_item_antrag_angewendet",
                 "mat_item_produkt_fest"):
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    tabelle = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'mat_item_change'").fetchone()
    if "'component_serial'" not in tabelle[0]:
        stand = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'mat_item_change'").fetchone()
        _umbauen(conn, "mat_item_change", ANTRAG_TABELLE_25, ANTRAG_INDIZES_25, "item_change")
        if stand:
            conn.execute("UPDATE sqlite_sequence SET seq = MAX(seq, ?) WHERE name = 'mat_item_change'", (stand[0],))
    for name in ANTRAG_TRIGGER_23:
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    for sql in TABELLEN_25:
        conn.execute(sql)
    spalten_nachruesten(conn, SPALTEN_25)
    for sql in TRIGGER_25:
        name = sql.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0]
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    for sql in TRIGGER_25_ANTRAG + TRIGGER_24_ARTIKEL + [TRIGGER_23_ARTIKEL[1]] + TRIGGER_25:
        conn.execute(sql)


# --- Schritt 26: Rückbau der Set-Funktion (Wunsch vom 25.10.2026) ---------------------------------------------------------
# Ein Set ist wieder ein Ordner der Art „Set“; ein Herstellerset ist ein Produkt mit Bestandteil-Liste (nur Text). Die
# Schritte 21 und 22 bleiben, wie sie ausgeliefert wurden (eine frische Datenbank durchläuft sie weiter – 25 braucht
# mat_product_component). Schritt 26 legt still statt umzubauen (Entscheidung F6 a): mat_item_set_slot (reine Kopie ohne
# Nachweiswert) fällt weg; mat_set_lauf und mat_set_protokoll_zeile bleiben eingefroren als Nachweis; die Set-Spalten
# (is_set, parent_item_id, lock_cause, set_lock_origin, set_pruefen, set_lauf_id, mat_product_request.is_set/set_teile)
# bleiben leer stehen; Trigger verhindern neue Set-Daten (gegen Programmfehler, nicht gegen direktes SQL).
MIGRATION_26 = "Migration Schritt 26"
RUECKBAU_26 = "Set-Funktion entfernt (Schritt 26)"
KEIN_SET_26 = "'Sets gibt es nicht mehr – ein Set ist ein Ordner der Art „Set“.'"
STUECKLISTE_REGEL_26 = "'Eine Bestandteil-Liste ist nur Text (Bezeichnung und Anzahl).'"
KEIN_SET_LAUF_26 = "'Set-Prüfungen gibt es nicht mehr – ein Set ist ein Ordner der Art „Set“.'"
_NICHT_NUR_TEXT_26 = "(NEW.einzeln <> 0 OR NEW.component_product_id IS NOT NULL OR NEW.austausch <> 'nicht_belegt')"
TRIGGER_26 = [
    _trigger("mat_product_kein_set", "BEFORE INSERT ON mat_product", "NEW.is_set <> 0", KEIN_SET_26),
    _trigger("mat_product_kein_set_aendern", "BEFORE UPDATE OF is_set ON mat_product", "NEW.is_set <> 0", KEIN_SET_26),
    _trigger("mat_item_kein_teil", "BEFORE INSERT ON mat_item", "NEW.parent_item_id IS NOT NULL", KEIN_SET_26),
    _trigger("mat_item_kein_teil_aendern", "BEFORE UPDATE OF parent_item_id ON mat_item", "NEW.parent_item_id IS NOT NULL",
             KEIN_SET_26),
    # Ersetzen die Fassungen aus Schritt 25 (gleiche Namen): an jedem Produkt nur noch Text-Positionen.
    _trigger("mat_component_neu", "BEFORE INSERT ON mat_product_component", _NICHT_NUR_TEXT_26, STUECKLISTE_REGEL_26),
    _trigger("mat_component_aendern", "BEFORE UPDATE OF set_product_id, component_product_id, einzeln, austausch "
             "ON mat_product_component", _NICHT_NUR_TEXT_26, STUECKLISTE_REGEL_26),
    # Ersetzen die Fassungen aus Schritt 21: kein neuer Set-Prüflauf, keine Prüfung in einem.
    _trigger("mat_set_lauf_neu", "BEFORE INSERT ON mat_set_lauf", "1", KEIN_SET_LAUF_26),
    _trigger("mat_inspection_in_set_lauf", "BEFORE INSERT ON mat_inspection", "NEW.set_lauf_id IS NOT NULL",
             KEIN_SET_LAUF_26),
    _trigger("mat_inspection_set_lauf_wechsel", "BEFORE UPDATE OF set_lauf_id ON mat_inspection",
             "NEW.set_lauf_id IS NOT NULL", KEIN_SET_LAUF_26),
]
# Trigger aus 21/22/25, die den Rückbau blockieren oder Set-Regeln prüfen, die es nicht mehr gibt (die von
# mat_item_set_slot gehen mit der Tabelle). Es bleiben: mat_set_lauf_kopf/eroeffner/beendet/loeschen,
# mat_set_zeile_neu/aendern/loeschen, mat_inspection_festgeschrieben/abgeschlossen (mit set_lauf_id), alle aus 25.
TRIGGER_WEG_26 = ("mat_product_set_umschalten", "mat_item_set_produkt", "mat_item_teil_neu", "mat_item_teil_setzen",
                  "mat_slot_neu", "mat_slot_aendern", "mat_slot_loeschen")


def _tabelle_da(conn, name):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone())


def _schritt_26(conn):
    """Rückbau der Set-Funktion (Wunsch vom 25.10.2026), mit Altbestand (nur dev und Testdaten – die Produktion hatte nie
    Sets). Reihenfolge: blockierende Trigger entfernen; offene Set-Prüfläufe abbrechen (offene Entwürfe darin werden
    normale Entwürfe); Teile werden normale Artikel im selben Ordner (Ordner, Herkunft, Zuordnung und Sperre bleiben);
    Sperrursachen leeren (Gesperrte bleiben gesperrt – frei gibt eine Freiprüfung); Set-Produkte werden normale Produkte
    (einzeln geführte Positionen fallen weg – ihre Teile sind eigene Artikel –, Text-Positionen bleiben die
    Bestandteil-Liste); mat_item_set_slot und die Set-Indizes entfernen; Trigger aus TRIGGER_26. Journal (Akteur
    „Migration Schritt 26“) nur für Zeilen, die sich wirklich ändern; ein zweiter Lauf ändert keine Zeile."""
    for name in TRIGGER_WEG_26 + tuple(x.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0] for x in TRIGGER_26):
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    jetzt = _jetzt()
    # 1. Offene Set-Prüfläufe abbrechen.
    for lauf_id, set_id in conn.execute("SELECT id, set_item_id FROM mat_set_lauf WHERE state = 'offen' "
                                        "ORDER BY id").fetchall():
        conn.execute("UPDATE mat_inspection SET set_lauf_id = NULL WHERE set_lauf_id = ? AND completed_at IS NULL",
                     (lauf_id,))
        geprueft = conn.execute("SELECT COUNT(*) FROM mat_inspection WHERE set_lauf_id = ?", (lauf_id,)).fetchone()[0]
        # Vom Durchgang lösen (geht nur am offenen Lauf, mat_set_lauf_kopf) – sonst hielte der Lauf einen leeren
        # Durchgang fest, der sich löschen lassen soll.
        conn.execute("UPDATE mat_set_lauf SET round_id = NULL WHERE id = ? AND state = 'offen'", (lauf_id,))
        conn.execute("UPDATE mat_set_lauf SET state = 'abgebrochen', closed_at = ? WHERE id = ? AND state = 'offen'",
                     (jetzt, lauf_id))
        _journal_8(conn, "item", set_id, "set_lauf_abgebrochen", None,
                   {"lauf": lauf_id, "geprueft": geprueft, "grund": RUECKBAU_26}, wer=MIGRATION_26)
    # Entwürfe in einem schon beendeten Lauf (gab es nicht – nur zur Sicherheit, damit kein Entwurf an einem Lauf hängt).
    conn.execute("UPDATE mat_inspection SET set_lauf_id = NULL WHERE set_lauf_id IS NOT NULL AND completed_at IS NULL")
    # 2. Teile werden normale Artikel im selben Ordner.
    teile = {}
    for tid, set_id, inventar in conn.execute("SELECT id, parent_item_id, inventory_no FROM mat_item "
                                              "WHERE parent_item_id IS NOT NULL ORDER BY parent_item_id, id").fetchall():
        teile.setdefault(set_id, []).append(inventar)
        set_inventar = conn.execute("SELECT inventory_no FROM mat_item WHERE id = ?", (set_id,)).fetchone()
        conn.execute("UPDATE mat_item SET parent_item_id = NULL, set_pruefen = 0 WHERE id = ?", (tid,))
        _journal_8(conn, "item", tid, "aus_set_geloest",
                   {"set": set_id, "set_inventar": set_inventar[0] if set_inventar else None},
                   {"set": None, "grund": RUECKBAU_26}, wer=MIGRATION_26)
    for set_id, inventare in teile.items():
        _journal_8(conn, "item", set_id, "set_rueckbau", None, {"teile": inventare, "grund": RUECKBAU_26},
                   wer=MIGRATION_26)
    # 3. Sperrursachen und Set-Kennzeichen leeren – lock_state und lock_reason bleiben (kein Journal: nichts Sichtbares
    #    ändert sich, die Felder liest kein Code mehr).
    conn.execute("UPDATE mat_item SET lock_cause = NULL, set_lock_origin = NULL, set_pruefen = 0 "
                 "WHERE lock_cause IS NOT NULL OR set_lock_origin IS NOT NULL OR set_pruefen <> 0")
    # 4. Set-Produkte werden normale Produkte; an jedem Produkt bleiben nur Text-Positionen.
    for (pid,) in conn.execute("SELECT DISTINCT set_product_id FROM mat_product_component WHERE einzeln <> 0 "
                               "OR component_product_id IS NOT NULL OR austausch <> 'nicht_belegt' "
                               "ORDER BY set_product_id").fetchall():
        alt = conn.execute("SELECT bezeichnung, anzahl, einzeln FROM mat_product_component WHERE set_product_id = ? "
                           "ORDER BY position, id", (pid,)).fetchall()
        conn.execute("DELETE FROM mat_product_component WHERE set_product_id = ? AND (einzeln <> 0 "
                     "OR component_product_id IS NOT NULL)", (pid,))
        conn.execute("UPDATE mat_product_component SET austausch = 'nicht_belegt' WHERE set_product_id = ? "
                     "AND austausch <> 'nicht_belegt'", (pid,))
        neu = conn.execute("SELECT bezeichnung, anzahl FROM mat_product_component WHERE set_product_id = ? "
                           "ORDER BY position, id", (pid,)).fetchall()
        vorher = [dict({"bezeichnung": b, "anzahl": a}, **({"einzeln": True} if e else {})) for b, a, e in alt]
        nachher = [{"bezeichnung": b, "anzahl": a} for b, a in neu]
        if vorher != nachher:
            _journal_8(conn, "product", pid, "bestandteile", {"bestandteile": vorher},
                       {"bestandteile": nachher, "grund": RUECKBAU_26}, wer=MIGRATION_26)
    for (pid,) in conn.execute("SELECT id FROM mat_product WHERE is_set <> 0 ORDER BY id").fetchall():
        conn.execute("UPDATE mat_product SET is_set = 0, updated_at = ? WHERE id = ?", (jetzt, pid))
        _journal_8(conn, "product", pid, "geaendert", {"is_set": True}, {"is_set": False, "grund": RUECKBAU_26},
                   wer=MIGRATION_26)
    # 5. Die Kopie der Stückliste je Set (Trigger und Indizes gehen mit) und die Set-Indizes.
    if _tabelle_da(conn, "mat_item_set_slot"):
        conn.execute("DROP TABLE mat_item_set_slot")
    for name in ("idx_mat_item_parent", "idx_mat_component_teil"):
        conn.execute(f"DROP INDEX IF EXISTS {name}")
    # 6. Wächter gegen neue Set-Daten.
    for sql in TRIGGER_26:
        conn.execute(sql)


# --- Schritt 27: Set-Protokolle im Prüfdurchgang (Wunsch vom 25.10.2026) ---------------------------------------------------
# Je Ordner der Art „Set“ unterhalb des Durchgangsordners ein eigenes festgeschriebenes Protokoll (T-<jahr>-<nr>) mit
# allen Artikeln darunter (auch die innerer Sets, Entscheidung F1 b) – nur beim regulären Abschluss und nur, wenn im Set
# mindestens ein Artikel geprüft wurde (F2 b). Eigene Tabelle statt Kind-Durchgängen in mat_round: sonst müsste jede
# Abfrage über Durchgänge sie wieder herausfiltern (Übersicht, Jahresbericht, Lebenslauf). Die Nummer ist die Kennung
# (AUTOINCREMENT, nie zweimal vergeben). folder_id ohne ON DELETE: Ein Set-Ordner mit Set-Protokoll lässt sich nicht
# löschen (der Dienst antwortet vorher 409, bestand.ordner_loeschen). ordner: der Pfad beim Festschreiben.
SETPROTOKOLL_27 = [
    """CREATE TABLE IF NOT EXISTS mat_round_setprotokoll (
      id               INTEGER PRIMARY KEY AUTOINCREMENT,
      round_id         INTEGER NOT NULL REFERENCES mat_round(id),
      folder_id        INTEGER NOT NULL REFERENCES mat_folder(id),
      ordner           TEXT NOT NULL,
      artikel          INTEGER NOT NULL CHECK (artikel >= 1),
      protocol_id      TEXT NOT NULL UNIQUE,
      locked_at        TEXT NOT NULL,
      pdf_path         TEXT NOT NULL,
      pdf_sha256       TEXT NOT NULL,
      pdf_hashed_bytes INTEGER NOT NULL,
      file_sha256      TEXT NOT NULL,
      UNIQUE (round_id, folder_id)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_setprotokoll_ordner ON mat_round_setprotokoll(folder_id)",
]
# Einfügen nur beim Festschreiben eines regulär abgeschlossenen Durchgangs (geschlossen, nicht abgebrochen, Sammelprotokoll
# noch nicht festgeschrieben – durchgang_festschreiben schreibt die Set-Protokolle vor dem Sammelprotokoll); danach nie
# ändern, nie löschen, auch nicht per INSERT OR REPLACE über die Kennung.
SETPROTOKOLL_FEST = ("'Ein Set-Protokoll entsteht nur beim regulären Abschluss eines Prüfdurchgangs und ist danach "
                     "unveränderlich.'")
TRIGGER_27 = [
    _trigger("mat_setprotokoll_neu", "BEFORE INSERT ON mat_round_setprotokoll",
             "EXISTS (SELECT 1 FROM mat_round_setprotokoll s WHERE s.id = NEW.id) "
             "OR NOT EXISTS (SELECT 1 FROM mat_round r WHERE r.id = NEW.round_id AND r.closed_on IS NOT NULL "
             "AND r.aborted = 0 AND r.locked_at IS NULL)", SETPROTOKOLL_FEST),
    _trigger("mat_setprotokoll_aendern", "BEFORE UPDATE ON mat_round_setprotokoll", "1", SETPROTOKOLL_FEST),
    _trigger("mat_setprotokoll_loeschen", "BEFORE DELETE ON mat_round_setprotokoll", "1", SETPROTOKOLL_FEST),
]


def _schritt_27(conn):
    """Set-Protokolle im Prüfdurchgang: die Tabelle, ihr Index und die Trigger (entfernt und neu). Rein additiv; ein
    zweiter Lauf ändert nichts."""
    for sql in SETPROTOKOLL_27:
        conn.execute(sql)
    for sql in TRIGGER_27:
        conn.execute("DROP TRIGGER IF EXISTS " + sql.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0])
        conn.execute(sql)


# --- Schritt 28: Aussondern nur durch den Materialwart (Wunsch vom 25.10.2026) -------------------------------------------
def _schritt_28(conn):
    """Prüfergebnis „aussondern_empfohlen“: mat_inspection mit dem erweiterten CHECK neu aufbauen – SQLite ändert einen
    CHECK nur mit einer neuen Tabelle. Alle Zeilen, Kennungen und der Zähler bleiben. Die Trigger an mat_inspection (sie
    gingen mit DROP TABLE verloren) und die Trigger anderer Tabellen, die mat_inspection nennen (sonst scheiterte das
    Umbenennen an ihnen), werden vorher in ihrer GENAUEN Fassung aus sqlite_master gelesen und danach unverändert neu
    angelegt – so bleibt jeder Schutz festgeschriebener Prüfungen, wie er war; ebenso die Indizes. Die neue Tabelle
    entsteht aus der gespeicherten Fassung der alten (mit allen später angefügten Spalten), nur der CHECK ändert sich.
    Wiederholbar: umgebaut nur, wenn der CHECK „aussondern_empfohlen“ noch nicht kennt. Rückweg: ein älterer Stand liest
    die Tabelle weiter (er kennt den Wert nur nicht – Prüfungen mit „aussondern empfohlen“ zeigt er ohne Ergebnistext);
    sauber zurück nur über die Sicherung vor dem Deploy."""
    tabelle = conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'mat_inspection'").fetchone()[0]
    if "'aussondern_empfohlen'" in tabelle:
        return
    alt_check = "result IN " + _in(ERGEBNISSE_1)
    if tabelle.count(alt_check) != 1:
        raise sqlite3.IntegrityError("Schritt 28: CHECK der Ergebnisse in mat_inspection nicht gefunden.")
    vorher = _fk_verletzungen(conn)
    wort = re.compile(r"\bmat_inspection\b")
    trigger = [(n, sql) for n, t, sql in conn.execute("SELECT name, tbl_name, sql FROM sqlite_master WHERE type = 'trigger' "
                                                      "ORDER BY rowid")
               if t == "mat_inspection" or wort.search(sql)]
    indizes = [sql for (sql,) in conn.execute("SELECT sql FROM sqlite_master WHERE type = 'index' AND "
                                              "tbl_name = 'mat_inspection' AND sql IS NOT NULL ORDER BY rowid")]
    seq = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'mat_inspection'").fetchone()
    for name, _ in trigger:
        conn.execute(f'DROP TRIGGER "{name}"')
    neu = re.sub(r'^CREATE TABLE\s+"?mat_inspection"?', "CREATE TABLE mat_inspection_neu", tabelle, count=1)
    conn.execute("DROP TABLE IF EXISTS mat_inspection_neu")
    conn.execute(neu.replace(alt_check, "result IN " + _in(ERGEBNISSE)))
    spalten = ", ".join(_spalten(conn, "mat_inspection"))
    if _spalten(conn, "mat_inspection") != _spalten(conn, "mat_inspection_neu"):
        raise sqlite3.IntegrityError("Schritt 28: Spalten von mat_inspection weichen ab.")
    conn.execute(f"INSERT INTO mat_inspection_neu ({spalten}) SELECT {spalten} FROM mat_inspection")
    conn.execute("DROP TABLE mat_inspection")
    conn.execute("ALTER TABLE mat_inspection_neu RENAME TO mat_inspection")
    for sql in indizes:
        conn.execute(sql)
    for _, sql in trigger:
        conn.execute(sql)
    conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('mat_inspection', 'mat_inspection_neu')")
    if seq is not None:
        conn.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('mat_inspection', ?)", (seq[0],))
    neu_verletzt = _fk_verletzungen(conn) - vorher
    if neu_verletzt:
        raise sqlite3.IntegrityError(f"Fremdschlüssel nach dem Umbau verletzt: {sorted(neu_verletzt)[:5]}")


# --- Schritt 29: Anträge ohne Materialwart (Wunsch vom 25.10.2026, N5) ---------------------------------------------------
# Je Ordner (Heimat von Artikeln mit offenem Änderungsantrag), dem die Material-Verwaltung gemeldet wurde, dass er keinen
# Materialwart mehr hat – damit die Mail je Wegfall genau einmal geht (antrag.ohne_verwalter_melden). Die Zeile
# verschwindet, sobald der Ordner wieder einen Verwalter (oder keinen offenen Antrag mehr) hat; dann darf ein erneuter
# Wegfall wieder melden. Mit dem Ordner geht die Zeile.
SCHRITT_29 = [
    """CREATE TABLE IF NOT EXISTS mat_antrag_ohne_verwalter (
      folder_id   INTEGER PRIMARY KEY REFERENCES mat_folder(id) ON DELETE CASCADE,
      gemeldet_at TEXT NOT NULL
    )""",
]


# --- Schritt 30: Kennungen und Journal auch gegen SQL von Hand (Nachbesserung vor dem Merge) ----------------------------
# Ein Trigger mit Spaltenliste („OF id“) sieht „UPDATE … SET rowid = …“ nicht – die Kennung ist ein Alias der rowid, die
# Anweisung nennt die Spalte aber nicht. Die Trigger hier haben keine Spaltenliste und vergleichen die rowid selbst; sie
# feuern bei jeder Änderung und lassen alles durch, was die Kennung nicht ändert (die App ändert nie eine). Wer von Hand
# repariert, braucht trotzdem PRAGMA foreign_keys = ON und recursive_triggers = ON (README, Betrieb).
_JOURNAL_FEST = "'Das Journal des Moduls Material ist unveränderlich.'"
_KENNUNG = "NEW.rowid IS NOT OLD.rowid"
_PRUEFUNG_ZU = "EXISTS (SELECT 1 FROM mat_inspection x WHERE x.id = OLD.inspection_id AND x.completed_at IS NOT NULL)"
_DURCHGANG_ZU_ALT = "EXISTS (SELECT 1 FROM mat_round r WHERE r.id = OLD.round_id AND r.closed_on IS NOT NULL)"
SCHRITT_30 = [
    _trigger("mat_audit_zeile", "BEFORE UPDATE ON mat_audit", _KENNUNG, _JOURNAL_FEST),
    # Die Kontokennung setzt nur die Datenbank selbst auf NULL (Konto gelöscht, ON DELETE SET NULL) – nie auf ein Konto.
    _trigger("mat_audit_konto", "BEFORE UPDATE OF user_id ON mat_audit",
             "NEW.user_id IS NOT NULL AND NEW.user_id IS NOT OLD.user_id", _JOURNAL_FEST),
    # INSERT OR REPLACE löscht ohne Lösch-Trigger, wenn recursive_triggers aus ist – deshalb schon beim Einfügen.
    _trigger("mat_audit_ersetzen", "BEFORE INSERT ON mat_audit",
             "EXISTS (SELECT 1 FROM mat_audit a WHERE a.id = NEW.id)", _JOURNAL_FEST),
    _trigger("mat_inspection_zeile", "BEFORE UPDATE ON mat_inspection", f"OLD.completed_at IS NOT NULL AND {_KENNUNG}",
             _ABGESCHLOSSEN),
    _trigger("mat_result_zeile", "BEFORE UPDATE ON mat_inspection_result", f"{_KENNUNG} AND {_PRUEFUNG_ZU}",
             _ABGESCHLOSSEN),
    _trigger("mat_attachment_zeile", "BEFORE UPDATE ON mat_inspection_attachment", f"{_KENNUNG} AND {_PRUEFUNG_ZU}",
             _ABGESCHLOSSEN),
    _trigger("mat_round_zeile", "BEFORE UPDATE ON mat_round", f"OLD.closed_on IS NOT NULL AND {_KENNUNG}", _DURCHGANG_ZU),
    _trigger("mat_round_item_zeile", "BEFORE UPDATE ON mat_round_item", f"{_KENNUNG} AND {_DURCHGANG_ZU_ALT}",
             _DURCHGANG_ZU),
    _trigger("mat_defect_zeile", "BEFORE UPDATE ON mat_defect_report", _KENNUNG, MANGEL_FEST),
    _trigger("mat_item_change_zeile", "BEFORE UPDATE ON mat_item_change", _KENNUNG, ANTRAG_FEST),
    _trigger("mat_mail_fehler_zeile", "BEFORE UPDATE ON mat_mail_fehler", _KENNUNG, MAILFEHLER_FEST),
    _trigger("mat_item_zeile", "BEFORE UPDATE ON mat_item", _KENNUNG, ERSETZEN),
    _trigger("mat_product_zeile", "BEFORE UPDATE ON mat_product", _KENNUNG, ERSETZEN),
    _trigger("mat_set_lauf_zeile", "BEFORE UPDATE ON mat_set_lauf", _KENNUNG, LAUF_FEST),
    # Verweise, die beim Löschen des Kontos bzw. Prüfpunkts NULL werden (ON DELETE SET NULL) – an abgeschlossenen
    # Nachweisen nur noch dahin, nie auf ein anderes Konto oder einen anderen Prüfpunkt (Probe p05 der Sicherheitsprüfung).
    _trigger("mat_round_konto", "BEFORE UPDATE OF opened_by, closed_by ON mat_round",
             "OLD.closed_on IS NOT NULL AND ((NEW.opened_by IS NOT NULL AND NEW.opened_by IS NOT OLD.opened_by) "
             "OR (NEW.closed_by IS NOT NULL AND NEW.closed_by IS NOT OLD.closed_by))", _DURCHGANG_ZU),
    _trigger("mat_round_item_konto", "BEFORE UPDATE OF excluded_by ON mat_round_item",
             f"NEW.excluded_by IS NOT NULL AND NEW.excluded_by IS NOT OLD.excluded_by AND {_DURCHGANG_ZU_ALT}",
             _DURCHGANG_ZU),
    _trigger("mat_attachment_konto", "BEFORE UPDATE OF uploaded_by ON mat_inspection_attachment",
             f"NEW.uploaded_by IS NOT NULL AND NEW.uploaded_by IS NOT OLD.uploaded_by AND {_PRUEFUNG_ZU}", _ABGESCHLOSSEN),
    _trigger("mat_result_pruefpunkt", "BEFORE UPDATE OF checklist_item_id ON mat_inspection_result",
             f"NEW.checklist_item_id IS NOT NULL AND NEW.checklist_item_id IS NOT OLD.checklist_item_id AND {_PRUEFUNG_ZU}",
             _ABGESCHLOSSEN),
]


# --- Schritt 31: Prüfsumme und Kennung für den Lebenslauf (Wunsch vom 27.10.2026) ----------------------------------------
# Je ausgegebenem Lebenslauf eine Zeile: Kennung L-<jahr>-<nr> (fortlaufend je Jahr, Zähler in mat_meta – services/
# lebenslauf.py), der Artikel als Inventarnummer (plattformweit eindeutig und nie wieder vergeben; ohne Fremdschlüssel,
# damit ein falsch angelegter Artikel ohne Prüfung löschbar bleibt), der Zeitpunkt („Stand“, UTC) und die Prüfsummen wie
# bei den Protokollen. Kein Konto (Entscheidung vom 27.10.2026: nicht speichern, wer abruft), kein Inhalt, keine Datei.
# Unveränderlich: kein UPDATE (Trigger ohne Spaltenliste – greift auch bei „SET rowid“), kein DELETE, kein INSERT OR
# REPLACE auf eine vorhandene Kennung oder Zeile (geprüft schon beim Einfügen – ohne recursive_triggers griffe der
# Lösch-Trigger beim Ersetzen nicht).
LEBENSLAUF_FEST = "'Ein ausgegebener Lebenslauf ist verzeichnet und bleibt, wie er ist.'"
SCHRITT_31 = [
    """CREATE TABLE IF NOT EXISTS mat_lebenslauf (
      id               INTEGER PRIMARY KEY AUTOINCREMENT,
      kennung          TEXT NOT NULL UNIQUE CHECK (kennung GLOB 'L-[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9][0-9][0-9]*'),
      inventory_no     TEXT NOT NULL,
      stand            TEXT NOT NULL,
      pdf_sha256       TEXT NOT NULL,
      pdf_hashed_bytes INTEGER NOT NULL CHECK (pdf_hashed_bytes > 0),
      file_sha256      TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_mat_lebenslauf_datei ON mat_lebenslauf(file_sha256)",
    "CREATE INDEX IF NOT EXISTS idx_mat_lebenslauf_inhalt ON mat_lebenslauf(pdf_sha256)",
    _trigger("mat_lebenslauf_neu", "BEFORE INSERT ON mat_lebenslauf",
             "EXISTS (SELECT 1 FROM mat_lebenslauf l WHERE l.id = NEW.id OR l.kennung = NEW.kennung)", LEBENSLAUF_FEST),
    _trigger("mat_lebenslauf_aendern", "BEFORE UPDATE ON mat_lebenslauf", "1", LEBENSLAUF_FEST),
    _trigger("mat_lebenslauf_loeschen", "BEFORE DELETE ON mat_lebenslauf", "1", LEBENSLAUF_FEST),
]


# --- Schritt 32: REPLACE ohne recursive_triggers, Rückruf-Mail beim Versand (Liste nach dem Merge, 27.10.2026) ------------
# Ohne recursive_triggers (Vorgabe des sqlite3-Werkzeugs) löscht REPLACE die verdrängte Zeile, ohne dass ihr Lösch-Trigger
# greift. Zwei Wege blieben nach Schritt 30 offen (Sicherheitsprüfung vor dem Merge, Befund 1):
#   - „UPDATE OR REPLACE … SET id = <Kennung einer festgeschriebenen Zeile>“ aus einer OFFENEN Zeile heraus (Entwurf,
#     offener Durchgang) – die *_zeile-Trigger aus Schritt 30 sahen nur abgeschlossene. Die App ändert nie eine Kennung,
#     auch nicht an Entwürfen; die fünf Trigger gelten deshalb jetzt immer (gleicher Name: DROP und CREATE).
#   - REPLACE über einen anderen eindeutigen Schlüssel des Artikels (Inventarnummer, QR-Kennung, Produkt + Seriennummer):
#     ein neuer oder geänderter Artikel verdrängte einen geprüften. Die App legt keinen Artikel mit dem Schlüssel eines
#     anderen an und ändert keinen darauf (eindeutige Indizes, Dublettenprüfung) – der Trigger trifft nur diesen Umweg.
# Dazu mat_recall.mail_still: warum beim Anlegen keine Mail hinausging (mailprotokoll.still – „kein Mailserver“,
# „Umgebungssperre“), festgehalten beim Versand statt bei jedem Lesen nach dem Mailserver von heute (Ablaufprüfung vor
# dem Merge, Verbesserung 1). NULL: es ging normal hinaus, keine Mail angefordert, oder angelegt vor Schritt 32.
KENNUNG_FEST = "'Die Kennung einer Prüfung oder eines Prüfdurchgangs (samt ihrer Zeilen) ändert sich nie.'"
GEPRUEFT_VERDRAENGEN = ("'Ein geprüfter Artikel lässt sich nicht ersetzen – auch nicht über Inventarnummer, QR-Kennung "
                        "oder Seriennummer.'")
_GLEICHER_SCHLUESSEL = ("(i.inventory_no = NEW.inventory_no OR i.qr_token = NEW.qr_token "
                        "OR (i.product_id = NEW.product_id AND i.serial_no = NEW.serial_no COLLATE NOCASE))")
_I_GEPRUEFT = "EXISTS (SELECT 1 FROM mat_inspection x WHERE x.item_id = i.id AND x.completed_at IS NOT NULL)"
TRIGGER_32_ZEILE = [
    _trigger("mat_inspection_zeile", "BEFORE UPDATE ON mat_inspection", _KENNUNG, KENNUNG_FEST),
    _trigger("mat_result_zeile", "BEFORE UPDATE ON mat_inspection_result", _KENNUNG, KENNUNG_FEST),
    _trigger("mat_attachment_zeile", "BEFORE UPDATE ON mat_inspection_attachment", _KENNUNG, KENNUNG_FEST),
    _trigger("mat_round_zeile", "BEFORE UPDATE ON mat_round", _KENNUNG, KENNUNG_FEST),
    _trigger("mat_round_item_zeile", "BEFORE UPDATE ON mat_round_item", _KENNUNG, KENNUNG_FEST),
]
TRIGGER_32_ARTIKEL = [
    _trigger("mat_item_schluessel_neu", "BEFORE INSERT ON mat_item",
             f"EXISTS (SELECT 1 FROM mat_item i WHERE {_GLEICHER_SCHLUESSEL} AND {_I_GEPRUEFT})", GEPRUEFT_VERDRAENGEN),
    _trigger("mat_item_schluessel_aendern", "BEFORE UPDATE OF inventory_no, qr_token, product_id, serial_no ON mat_item",
             f"EXISTS (SELECT 1 FROM mat_item i WHERE i.id <> OLD.id AND {_GLEICHER_SCHLUESSEL} AND {_I_GEPRUEFT})",
             GEPRUEFT_VERDRAENGEN),
]


def _schritt_32(conn):
    """Die fünf *_zeile-Trigger aus Schritt 30 ohne „abgeschlossen“ (erst entfernen – CREATE TRIGGER IF NOT EXISTS fände
    sonst die alte Fassung vor), die beiden Schlüssel-Trigger am Artikel und die Spalte mat_recall.mail_still. Rein
    additiv: keine Zeile ändert sich, die Spalte kommt leer dazu. Wiederholbar (DROP … IF EXISTS, IF NOT EXISTS, Spalte
    nur, wenn sie fehlt). Rückweg: ein älterer Stand lässt Trigger und Spalte stehen – sie sperren nur, was er nie tut."""
    for name in ("mat_inspection_zeile", "mat_result_zeile", "mat_attachment_zeile", "mat_round_zeile",
                 "mat_round_item_zeile"):
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    for sql in TRIGGER_32_ZEILE + TRIGGER_32_ARTIKEL:
        conn.execute(sql)
    if "mail_still" not in _spalten(conn, "mat_recall"):
        conn.execute("ALTER TABLE mat_recall ADD COLUMN mail_still TEXT")


# Die Spalten der Rechte-Matrix (auth.MODULE), die Schritt 33 umnummeriert – fest hier, nicht aus auth gelesen: Ein
# Schritt bleibt, wie er beim Schreiben war.
STUFEN_SPALTEN_33 = ("recht_karte", "recht_wiki", "recht_pruefungen", "recht_material", "recht_verwaltung")


def _schritt_33(conn):
    """Stufe „Redakteur“: Verwaltung 2 → 3 in jeder vorhandenen Spalte der Rechte-Matrix, Mitglied (1) und kein Zugriff
    (0) bleiben. Danach heißt 2 Redakteur – das gibt es erst ab hier, also hebt der Schritt nur, was Verwaltung war. Eine
    sehr alte Datenbank bekommt ihre Spalten schon vor diesem Schritt (db.NACHARBEITEN schreibt dort noch 2, Schritt 10
    ebenso) – beides läuft vorher und wird hier mitgehoben."""
    vorhanden = _spalten(conn, "users")
    for spalte in STUFEN_SPALTEN_33:
        if spalte in vorhanden:
            conn.execute(f"UPDATE users SET {spalte} = 3 WHERE {spalte} = 2")


def _namensschluessel_34(text):
    """Vergleichsform eines Namens, wie sie beim Schreiben von Schritt 34 galt (api_pruefungen._namensschluessel): NFKC,
    klein, Leerraum auf ein Leerzeichen, „Nachname, Vorname“ wie „Vorname Nachname“. Fest hier – ein Schritt bleibt, wie
    er war."""
    t = unicodedata.normalize("NFKC", str(text or ""))
    if t.count(",") == 1:
        nach, vor = t.split(",")
        t = f"{vor} {nach}"
    return " ".join(t.casefold().split())


def _schritt_34(conn):
    """Freitext-Ausbilder der Riegenkarten: eindeutig passendes Konto → verknüpfen, sonst entfernen (siehe Kopf). Die
    Namen der Entfernten gehen nach dem Festschreiben ins Startprotokoll (_NACH_DEM_FESTSCHREIBEN) – bräche die Migration
    danach ab, stünde sonst im Protokoll, was gar nicht geschehen ist."""
    if "pruef_ausbilder" not in {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}:
        return
    spalten = _spalten(conn, "users")
    if not {"active", "status", "recht_pruefungen", "recht_verwaltung"} <= set(spalten):
        return
    # Mitglied = 1, Verwaltung = 3 (Skala seit Schritt 33, auth.py) – fest hier wie die Spalten in Schritt 33.
    je_name = {}
    for uid, name in conn.execute("SELECT id, name FROM users WHERE active = 1 AND status = 'active' "
                                  "AND (recht_pruefungen >= 1 OR recht_verwaltung >= 3) AND trim(name) <> ''"):
        je_name.setdefault(_namensschluessel_34(name), []).append(uid)
    entfernt = {}
    # Je Verknüpfung eine Zeile (Lehrgang, Freitext → Konto): Eine Verknüpfung allein über den Namen gibt dem Konto
    # Einsicht in Teilnehmende und Bewertungen – das Protokoll muss sagen, wen mit wem (Datenschutz-Hinweis der zweiten
    # Durchsicht vor dem Merge). Zusammengelegt (Konto stand schon im Lehrgang) zählt getrennt: So lässt sich die neue
    # Zahl der Ausbilder-Zeilen nachrechnen (vorher − zusammengelegt − entfernt).
    verknuepft, zusammengelegt, zeilen = 0, 0, []
    for aid, lid, name, funktion, leit in conn.execute(
            "SELECT id, lehrgang_id, name, funktion, ist_leitung FROM pruef_ausbilder WHERE user_id IS NULL "
            "ORDER BY lehrgang_id, sortierung, id").fetchall():
        treffer = je_name.get(_namensschluessel_34(name), [])
        if len(treffer) != 1:
            conn.execute("DELETE FROM pruef_ausbilder WHERE id = ?", (aid,))
            entfernt.setdefault(lid, []).append(f"{name} ({funktion})" if funktion else name)
            continue
        uid = treffer[0]
        vorhanden = conn.execute("SELECT id, funktion FROM pruef_ausbilder WHERE lehrgang_id = ? AND user_id = ? "
                                 "ORDER BY sortierung, id LIMIT 1", (lid, uid)).fetchone()
        wer = f"„{name}“ ({funktion})" if funktion else f"„{name}“"
        if vorhanden:
            conn.execute("UPDATE pruef_ausbilder SET ist_leitung = max(ist_leitung, ?), "
                         "funktion = CASE WHEN trim(funktion) = '' THEN ? ELSE funktion END WHERE id = ?",
                         (leit, funktion, vorhanden[0]))
            conn.execute("DELETE FROM pruef_ausbilder WHERE id = ?", (aid,))
            zusammengelegt += 1
            zeilen.append((lid, f"{wer} mit der vorhandenen Zeile von Konto {uid} zusammengelegt"))
        else:
            conn.execute("UPDATE pruef_ausbilder SET user_id = ? WHERE id = ?", (uid, aid))
            verknuepft += 1
            zeilen.append((lid, f"{wer} mit Konto {uid} verknüpft"))
    titel = dict(conn.execute("SELECT id, titel FROM pruef_lehrgaenge")) if entfernt or zeilen else {}
    for lid, text in zeilen:
        _NACH_DEM_FESTSCHREIBEN.append(f"Schritt 34 (Riegenkarten): Lehrgang {lid} „{titel.get(lid, '')}“ – Freitext "
                                       f"{text}")
    for lid, namen in entfernt.items():
        _NACH_DEM_FESTSCHREIBEN.append(f"Schritt 34 (Riegenkarten): Lehrgang {lid} „{titel.get(lid, '')}“ – Ausbilder "
                                       f"ohne passendes Konto entfernt: {', '.join(namen)}")
    if zeilen or entfernt:
        _NACH_DEM_FESTSCHREIBEN.append(f"Schritt 34 (Riegenkarten): {verknuepft} Freitext-Ausbilder mit Konten "
                                       f"verknüpft, {zusammengelegt} mit einer vorhandenen Zeile zusammengelegt, "
                                       f"{sum(len(n) for n in entfernt.values())} entfernt.")


# Meldungen für das Startprotokoll, die ein Schritt sammelt – migrieren() schreibt sie erst nach dem Festschreiben.
_NACH_DEM_FESTSCHREIBEN = []


# --- Schritt 35: Prüfformular eines anderen Produkts übernehmen (Wunsch vom 04.11.2026) ---------------------------------
# Die Spalte aus Schritt 35 – auch für Tests, die einen älteren Stand nachstellen und dabei Produkte lesen
# (tests/mat_stand.py, bis_schritt; produkt_json fragt, wer das Formular übernimmt).
SPALTEN_35 = (("mat_product", "formular_von", "INTEGER REFERENCES mat_product(id) ON DELETE SET NULL"),)
FORMULAR_KETTE = ("'Ein Produkt übernimmt das Prüfformular nur von einem Produkt mit eigenem Formular – keine Ketten, "
                  "nicht von sich selbst, DEMO nur von DEMO.'")
# Verweist NEW auf eine Quelle, die selbst verweist, auf sich selbst, auf ein Produkt anderer DEMO-Art – oder verweisen
# schon andere auf NEW (dann wäre NEW eine Quelle mit Verweis)? Beim Einfügen ist NEW.id noch leer: Dann trifft nur der
# erste Teil.
_VERWEIS_UNZULAESSIG = ("NEW.formular_von IS NOT NULL AND (NEW.formular_von = NEW.id "
                        "OR NOT EXISTS (SELECT 1 FROM mat_product q WHERE q.id = NEW.formular_von "
                        "AND q.formular_von IS NULL AND q.demo = NEW.demo) "
                        "OR EXISTS (SELECT 1 FROM mat_product b WHERE b.formular_von = NEW.id))")
TRIGGER_35 = [
    _trigger("mat_product_formular_von_neu", "BEFORE INSERT ON mat_product", _VERWEIS_UNZULAESSIG, FORMULAR_KETTE),
    _trigger("mat_product_formular_von", "BEFORE UPDATE OF formular_von, demo ON mat_product", _VERWEIS_UNZULAESSIG,
             FORMULAR_KETTE),
    # Die Quelle: Ihre DEMO-Art bleibt, solange andere auf sie verweisen.
    _trigger("mat_product_formular_quelle", "BEFORE UPDATE OF demo ON mat_product",
             "EXISTS (SELECT 1 FROM mat_product b WHERE b.formular_von = NEW.id AND b.id <> NEW.id AND b.demo <> NEW.demo)",
             FORMULAR_KETTE),
]
SCHRITT_35_INDEX = ("CREATE INDEX IF NOT EXISTS idx_mat_product_formular_von ON mat_product(formular_von) "
                    "WHERE formular_von IS NOT NULL")


def _schritt_35(conn):
    """Spalte mat_product.formular_von (nur, wenn sie fehlt), ihr Index und TRIGGER_35 (entfernt und neu). Rein additiv,
    wiederholbar; siehe Kopf."""
    spalten_nachruesten(conn, SPALTEN_35)
    conn.execute(SCHRITT_35_INDEX)
    for sql in TRIGGER_35:
        conn.execute("DROP TRIGGER IF EXISTS " + sql.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0])
        conn.execute(sql)


# --- Schritt 36: Nachbesserung nach der Sicherheitsprüfung vom 04.11.2026 (Befunde 3 und 4) ------------------------------
# Die DEMO-Regel des Katalogs – dieselbe wie im Katalog-Export (katalog_export.sammeln lässt all das aus): Als DEMO zählt
# eine Kategorie mit DEMO-Kennzeichen samt ihrem ganzen Teilbaum und ein Produkt mit Kennzeichen oder in einer solchen
# Kategorie (ein Formular mit Kennzeichen oder an einem solchen Ziel: katalog.formular_ist_demo). Die eine Fassung in SQL
# für Trigger und Dienste (katalog.demo_kategorien, katalog.produkt_ist_demo, Übung der Einführung, Übernehmen).
DEMO_KATEGORIEN = ("WITH RECURSIVE demo_kategorie(id) AS (SELECT id FROM mat_category WHERE demo = 1 UNION "
                   "SELECT c.id FROM mat_category c JOIN demo_kategorie d ON c.parent_id = d.id) "
                   "SELECT id FROM demo_kategorie")


def produkt_demo_sql(p):
    """SQL-Ausdruck (1 oder 0): Zählt das Produkt p – Tabellenalias oder NEW – als DEMO (DEMO_KATEGORIEN)?"""
    return f"({p}.demo = 1 OR {p}.category_id IN ({DEMO_KATEGORIEN}))"


_VERWEIS_UNZULAESSIG_36 = ("NEW.formular_von IS NOT NULL AND (NEW.formular_von = NEW.id "
                           "OR NOT EXISTS (SELECT 1 FROM mat_product q WHERE q.id = NEW.formular_von "
                           f"AND q.formular_von IS NULL AND {produkt_demo_sql('q')} = {produkt_demo_sql('NEW')}) "
                           "OR EXISTS (SELECT 1 FROM mat_product b WHERE b.formular_von = NEW.id))")
# Der Teilbaum einer umgehängten Kategorie (NEW) – nur Verweise, an denen ein Produkt darin beteiligt ist, zählen; ein
# älterer Fehlstand anderswo sperrt so nicht jedes Umhängen.
_TEILBAUM_36 = ("(WITH RECURSIVE teil(id) AS (SELECT NEW.id UNION SELECT c.id FROM mat_category c JOIN teil t "
                "ON c.parent_id = t.id) SELECT id FROM teil)")
FORMULAR_EIGENES = "'Ein Produkt, das ein Prüfformular übernimmt, hat kein eigenes aktives Formular.'"
_EIGENES_AKTIV_36 = ("NEW.active = 1 AND NEW.product_id IS NOT NULL AND EXISTS (SELECT 1 FROM mat_product p "
                     "WHERE p.id = NEW.product_id AND p.formular_von IS NOT NULL)")
TRIGGER_36 = [
    # Die drei aus Schritt 35 unter demselben Namen, mit der DEMO-Regel und auch beim Wechsel der Kategorie.
    _trigger("mat_product_formular_von_neu", "BEFORE INSERT ON mat_product", _VERWEIS_UNZULAESSIG_36, FORMULAR_KETTE),
    _trigger("mat_product_formular_von", "BEFORE UPDATE OF formular_von, demo, category_id ON mat_product",
             _VERWEIS_UNZULAESSIG_36, FORMULAR_KETTE),
    _trigger("mat_product_formular_quelle", "BEFORE UPDATE OF demo, category_id ON mat_product",
             "EXISTS (SELECT 1 FROM mat_product b WHERE b.formular_von = NEW.id AND b.id <> NEW.id "
             f"AND {produkt_demo_sql('b')} <> {produkt_demo_sql('NEW')})", FORMULAR_KETTE),
    # Umhängen einer Kategorie (oder ihr Kennzeichen): danach gelesen, darum AFTER – RAISE nimmt die Änderung zurück.
    _trigger("mat_category_formular_demo", "AFTER UPDATE OF demo, parent_id ON mat_category",
             "EXISTS (SELECT 1 FROM mat_product b JOIN mat_product q ON q.id = b.formular_von "
             f"WHERE (b.category_id IN {_TEILBAUM_36} OR q.category_id IN {_TEILBAUM_36}) "
             f"AND {produkt_demo_sql('b')} <> {produkt_demo_sql('q')})", FORMULAR_KETTE),
    # Verweis oder eigenes Formular (Befund 3): kein aktives spezifisches Formular an einem Produkt mit Verweis.
    _trigger("mat_form_aktiv_verweis_neu", "BEFORE INSERT ON mat_form", _EIGENES_AKTIV_36, FORMULAR_EIGENES),
    _trigger("mat_form_aktiv_verweis", "BEFORE UPDATE OF active, product_id ON mat_form", _EIGENES_AKTIV_36,
             FORMULAR_EIGENES),
    _trigger("mat_product_verweis_eigenes", "BEFORE UPDATE OF formular_von ON mat_product",
             "NEW.formular_von IS NOT NULL AND EXISTS (SELECT 1 FROM mat_form f WHERE f.product_id = NEW.id "
             "AND f.active = 1)", FORMULAR_EIGENES),
]


def _schritt_36(conn):
    """Bestand richten, den TRIGGER_36 künftig ausschließt (siehe Kopf), dann die Trigger (entfernt und neu). Hat ein
    späterer Stand mat_form schon zum Formular-Pool umgebaut (Schritt 38 – etwa ein Test, der den Versionsvermerk
    zurücksetzt), gibt es hier nichts mehr zu tun: Schritt 38 entfernt diese Trigger ohnehin."""
    if "product_id" not in _spalten(conn, "mat_form"):
        return
    namen = dict(conn.execute("SELECT id, trim(manufacturer || ' ' || model) FROM mat_product "
                              "WHERE formular_von IS NOT NULL OR id IN (SELECT formular_von FROM mat_product)"))
    for bid, qid in conn.execute(
            "SELECT b.id, q.id FROM mat_product b JOIN mat_product q ON q.id = b.formular_von "
            f"WHERE {produkt_demo_sql('b')} <> {produkt_demo_sql('q')} ORDER BY b.id").fetchall():
        conn.execute("UPDATE mat_product SET formular_von = NULL WHERE id = ?", (bid,))
        _NACH_DEM_FESTSCHREIBEN.append(f"Schritt 36 (Materialablage): Produkt {bid} „{namen.get(bid, '')}“ übernimmt "
                                       f"das Prüfformular von Produkt {qid} „{namen.get(qid, '')}“ nicht mehr – eins "
                                       "ist DEMO (auch über die Kategorie), das andere nicht.")
    for fid, version, pid in conn.execute(
            "SELECT f.id, f.version, f.product_id FROM mat_form f JOIN mat_product p ON p.id = f.product_id "
            "WHERE f.active = 1 AND p.formular_von IS NOT NULL ORDER BY f.id").fetchall():
        conn.execute("UPDATE mat_form SET active = 0 WHERE id = ?", (fid,))
        _NACH_DEM_FESTSCHREIBEN.append(f"Schritt 36 (Materialablage): Produkt {pid} „{namen.get(pid, '')}“ übernimmt "
                                       f"ein Prüfformular – sein eigenes Formular (Version {version}, Kennung {fid}) "
                                       "ist jetzt nicht mehr aktiv.")
    for sql in TRIGGER_36:
        conn.execute("DROP TRIGGER IF EXISTS " + sql.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0])
        conn.execute(sql)


# --- Schritt 37: Aufräumen – Spalten entfernter Funktionen (Wunsch vom 04.11.2026) -------------------------------------
# ALTER TABLE … DROP COLUMN (SQLite ≥ 3.35), kein Neuaufbau. Erst die Objekte, die eine Spalte nennen, dann die Spalte.
OBJEKTE_WEG_37 = ("DROP INDEX IF EXISTS idx_mat_form_wiki", "DROP TRIGGER IF EXISTS mat_item_kein_teil",
                  "DROP TRIGGER IF EXISTS mat_item_kein_teil_aendern")
SPALTEN_WEG_37 = (("mat_form", "wiki_page_id"), ("mat_product", "wiki_page_id"), ("mat_folder", "owner_user_id"),
                  ("mat_item", "parent_item_id"), ("mat_item", "lock_cause"), ("mat_item", "set_lock_origin"),
                  ("mat_item", "set_pruefen"), ("mat_product_request", "is_set"), ("mat_product_request", "set_teile"),
                  ("mat_checklist_item", "is_critical"), ("users", "mat_katalog"))


def _schritt_37(conn):
    """Spalten aus SPALTEN_WEG_37 entfernen (siehe Kopf). Was dabei an Werten verloren geht (weder NULL noch 0 noch
    leer), nennt das Startprotokoll je Spalte."""
    if sqlite3.sqlite_version_info < (3, 35):
        _NACH_DEM_FESTSCHREIBEN.append(f"Schritt 37 (Materialablage): SQLite {sqlite3.sqlite_version} kennt kein DROP "
                                       "COLUMN – die Spalten entfernter Funktionen bleiben stehen (gelesen werden sie "
                                       "nicht).")
        return
    tabellen = sorted({t for t, _ in SPALTEN_WEG_37})
    zahl = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tabellen}
    seq = dict(conn.execute("SELECT name, seq FROM sqlite_sequence"))
    vorher = _fk_verletzungen(conn, tabellen)
    for sql in OBJEKTE_WEG_37:
        conn.execute(sql)
    for tabelle, spalte in SPALTEN_WEG_37:
        if spalte not in _spalten(conn, tabelle):
            continue
        n = conn.execute(f"SELECT COUNT(*) FROM {tabelle} WHERE {spalte} IS NOT NULL AND {spalte} NOT IN (0, '')"
                         ).fetchone()[0]
        conn.execute(f"ALTER TABLE {tabelle} DROP COLUMN {spalte}")
        if n:
            _NACH_DEM_FESTSCHREIBEN.append(f"Schritt 37 (Materialablage): Spalte {tabelle}.{spalte} entfernt – {n} "
                                           "Zeile(n) trugen einen Wert.")
    # Prüfungen nachher – sonst Abbruch, die Transaktion von migrieren() nimmt alles zurück.
    if (any(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] != zahl[t] for t in tabellen)
            or dict(conn.execute("SELECT name, seq FROM sqlite_sequence")) != seq
            or _fk_verletzungen(conn, tabellen) - vorher
            or any(s in _spalten(conn, t) for t, s in SPALTEN_WEG_37)):
        raise sqlite3.IntegrityError("Schritt 37: Bestand nach dem Entfernen der Spalten verändert.")


# --- Schritt 38: Formular-Pool je Kategorie (Wunsch vom 04.11.2026) -----------------------------------------------------
# Ein Formular (mat_formular) steht im Pool genau einer Kategorie (Heimat) und hat Versionen (mat_form, wie bisher: höchstens
# eine aktiv, benutzte unveränderlich). Welches Formular für ein Produkt gilt, sagen die Zuweisungen
# (mat_formular_zuweisung): eine an das Produkt selbst, sonst der Standard seiner Kategorie oder der nächsten Oberkategorie
# mit einem (katalog.formular_fuer_produkt). Zuweisen lässt sich ein Formular nur im Teilbaum seiner Heimat (Entscheidung
# Z1) – die Trigger unten sind das Netz hinter den Diensten.
MIGRATION_38 = "Migration Schritt 38"
FORMULAR_38 = [
    """CREATE TABLE IF NOT EXISTS mat_formular (
      id          INTEGER PRIMARY KEY AUTOINCREMENT,
      uid         TEXT,                                          -- Katalogkennung für Export und Import (32 hex)
      category_id INTEGER NOT NULL REFERENCES mat_category(id),  -- Heimat: der Pool, in dem es steht
      herkunft    TEXT NOT NULL DEFAULT '',                      -- nur aus der Migration: das frühere Ziel
      demo        INTEGER NOT NULL DEFAULT 0,                    -- 1 = jede Version trägt das DEMO-Kennzeichen
      created_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_at  TEXT NOT NULL,
      updated_at  TEXT NOT NULL
    )""",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_formular_uid ON mat_formular(uid)",
    "CREATE INDEX IF NOT EXISTS idx_mat_formular_kategorie ON mat_formular(category_id)",
    _uid_trigger("mat_formular"),
    """CREATE TABLE IF NOT EXISTS mat_formular_zuweisung (
      id          INTEGER PRIMARY KEY AUTOINCREMENT,
      formular_id INTEGER NOT NULL REFERENCES mat_formular(id) ON DELETE CASCADE,
      category_id INTEGER REFERENCES mat_category(id) ON DELETE CASCADE,   -- Standard der Kategorie …
      product_id  INTEGER REFERENCES mat_product(id) ON DELETE CASCADE,    -- … oder dem Produkt zugewiesen
      created_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_at  TEXT NOT NULL,
      CHECK ((category_id IS NULL) <> (product_id IS NULL))
    )""",
    # Je Kategorie höchstens ein Standard, je Produkt höchstens eine Zuweisung.
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_zuweisung_kategorie ON mat_formular_zuweisung(category_id) "
    "WHERE category_id IS NOT NULL",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_zuweisung_produkt ON mat_formular_zuweisung(product_id) "
    "WHERE product_id IS NOT NULL",
    "CREATE INDEX IF NOT EXISTS idx_mat_zuweisung_formular ON mat_formular_zuweisung(formular_id)",
]
# mat_form als Version eines Formulars – dieselben Kennungen wie vorher (Prüfungen und Prüfpunkte zeigen weiter hin), ohne
# category_id/product_id. AUTOINCREMENT wie bei den Umbauten aus Schritt 2: Eine gelöschte Version gibt ihre Kennung nicht
# an die nächste weiter (das Journal kennt sie unter „form“).
FORM_38 = """CREATE TABLE {name} (
      id          INTEGER PRIMARY KEY AUTOINCREMENT,
      formular_id INTEGER NOT NULL REFERENCES mat_formular(id) ON DELETE CASCADE,
      version     INTEGER NOT NULL,
      title       TEXT NOT NULL DEFAULT '',
      valid_from  TEXT,                                    -- gesetzt beim ersten Aktivieren
      active      INTEGER NOT NULL DEFAULT 0,
      demo        INTEGER NOT NULL DEFAULT 0,
      created_by  INTEGER REFERENCES users(id) ON DELETE SET NULL,
      created_at  TEXT NOT NULL,
      updated_at  TEXT NOT NULL,
      UNIQUE (formular_id, version)
    )"""
# Höchstens eine aktive Version je Formular – die Datenbank sorgt dafür.
FORM_INDIZES_38 = ["CREATE UNIQUE INDEX IF NOT EXISTS ux_mat_form_aktiv ON mat_form(formular_id) WHERE active = 1"]
# Was aus Schritt 35/36 fällt: die Trigger des Übernehmens (die an mat_form gehen mit der alten Tabelle), Index und Spalte.
TRIGGER_WEG_38 = ("mat_product_formular_von_neu", "mat_product_formular_von", "mat_product_formular_quelle",
                  "mat_category_formular_demo", "mat_form_aktiv_verweis_neu", "mat_form_aktiv_verweis",
                  "mat_product_verweis_eigenes")
FORMULAR_ERSETZEN = "'Prüfformulare lassen sich nicht ersetzen und ihre Kennung nicht ändern.'"
ZUWEISUNG_TEILBAUM = ("'Ein Prüfformular lässt sich nur in seiner Kategorie und ihren Unterkategorien zuweisen (Produkte "
                      "und Kategorien dort).'")


def _teilbaum_38(start):
    """SQL: die Kennungen des Teilbaums ab der Kategorie start (ein Ausdruck) samt start."""
    return (f"(WITH RECURSIVE teil(id) AS (SELECT {start} UNION SELECT c.id FROM mat_category c JOIN teil t "
            "ON c.parent_id = t.id) SELECT id FROM teil)")


# Die Kategorie, um die es bei einer Zuweisung geht: die Kategorie selbst oder die des Produkts.
_ZIEL_38 = "COALESCE({z}.category_id, (SELECT category_id FROM mat_product WHERE id = {z}.product_id))"
# Liegt die Kategorie ziel im Teilbaum von heimat? Über alle Paare (Kategorie, Vorfahr) – ohne Bezug auf eine äußere
# Zeile im WITH, nur in der Abfrage danach; UNION hält auch einen (verbotenen) Kreis endlich.
_IM_TEILBAUM_38 = ("EXISTS (WITH RECURSIVE vorfahr(kat, vor) AS (SELECT id, id FROM mat_category UNION "
                   "SELECT v.kat, c.parent_id FROM vorfahr v JOIN mat_category c ON c.id = v.vor "
                   "WHERE c.parent_id IS NOT NULL) SELECT 1 FROM vorfahr WHERE kat = {ziel} AND vor = {heimat})")
TRIGGER_38 = [
    _trigger("mat_zuweisung_teilbaum_neu", "BEFORE INSERT ON mat_formular_zuweisung",
             f"{_ZIEL_38.format(z='NEW')} NOT IN {_teilbaum_38('(SELECT category_id FROM mat_formular WHERE id = NEW.formular_id)')}",
             ZUWEISUNG_TEILBAUM),
    _trigger("mat_zuweisung_teilbaum", "BEFORE UPDATE OF formular_id, category_id, product_id ON mat_formular_zuweisung",
             f"{_ZIEL_38.format(z='NEW')} NOT IN {_teilbaum_38('(SELECT category_id FROM mat_formular WHERE id = NEW.formular_id)')}",
             ZUWEISUNG_TEILBAUM),
    # Ein Produkt wechselt die Kategorie: Seine Zuweisung muss im Teilbaum bleiben (der Dienst löst sie vorher, Z6).
    _trigger("mat_product_zuweisung_teilbaum", "BEFORE UPDATE OF category_id ON mat_product",
             "EXISTS (SELECT 1 FROM mat_formular_zuweisung z WHERE z.product_id = NEW.id) AND NEW.category_id NOT IN "
             "(WITH RECURSIVE teil(id) AS (SELECT f.category_id FROM mat_formular f JOIN mat_formular_zuweisung z "
             "ON z.formular_id = f.id WHERE z.product_id = NEW.id UNION SELECT c.id FROM mat_category c JOIN teil t "
             "ON c.parent_id = t.id) SELECT id FROM teil)", ZUWEISUNG_TEILBAUM),
    # Eine Kategorie wird umgehängt – danach gelesen, darum AFTER (RAISE nimmt die Änderung zurück): Jede Zuweisung im
    # verschobenen Teilbaum muss weiter unter der Heimat ihres Formulars liegen.
    _trigger("mat_category_zuweisung_teilbaum", "AFTER UPDATE OF parent_id ON mat_category",
             "EXISTS (SELECT 1 FROM mat_formular_zuweisung z JOIN mat_formular f ON f.id = z.formular_id "
             f"WHERE {_ZIEL_38.format(z='z')} IN {_teilbaum_38('NEW.id')} "
             f"AND NOT {_IM_TEILBAUM_38.format(ziel=_ZIEL_38.format(z='z'), heimat='f.category_id')})",
             ZUWEISUNG_TEILBAUM),
    # Ein Formular bekommt eine andere Heimat (die Oberfläche bietet das nicht an, Entscheidung O7).
    _trigger("mat_formular_heimat", "AFTER UPDATE OF category_id ON mat_formular",
             "EXISTS (SELECT 1 FROM mat_formular_zuweisung z WHERE z.formular_id = NEW.id "
             f"AND {_ZIEL_38.format(z='z')} NOT IN {_teilbaum_38('NEW.category_id')})", ZUWEISUNG_TEILBAUM),
    # INSERT OR REPLACE löscht ohne Lösch-Trigger (recursive_triggers aus) – mit anderer Heimat lägen die Zuweisungen
    # danach außerhalb, mit Fremdschlüsseln nähme CASCADE Versionen und Zuweisungen mit (Sicherheitsprüfung Formular-Pool,
    # Hinweis 3). Wie mat_product_ersetzen; die App legt Formulare nur neu an und ändert keine Kennung.
    _trigger("mat_formular_ersetzen", "BEFORE INSERT ON mat_formular",
             "EXISTS (SELECT 1 FROM mat_formular f WHERE f.id = NEW.id)", FORMULAR_ERSETZEN),
    _trigger("mat_formular_kennung", "BEFORE UPDATE OF id ON mat_formular", "NEW.id IS NOT OLD.id", FORMULAR_ERSETZEN),
]
# Stand des Katalogs für den Zwischenspeicher der Übung (einfuehrung.katalog_material, Nachtrag vom 04.11.2026): Jede
# Änderung an diesen Tabellen zählt mat_meta.katalog_stand hoch – auch zwei in derselben Sekunde. Geschrieben wird nur
# beim Ändern, nie beim Lesen. Wer eine dieser Tabellen neu aufbaut, legt die Trigger danach neu an.
KATALOG_STAND_TABELLEN = ("mat_category", "mat_product", "mat_product_document", "mat_recall", "mat_form",
                          "mat_checklist_item", "mat_formular", "mat_formular_zuweisung")


def _stand_trigger(tabelle, art):
    return (f"CREATE TRIGGER IF NOT EXISTS trg_{tabelle}_stand_{art.lower()} AFTER {art} ON {tabelle} "
            "BEGIN UPDATE mat_meta SET wert = CAST(wert AS INTEGER) + 1 WHERE schluessel = 'katalog_stand'; END")


STAND_TRIGGER_38 = [_stand_trigger(t, a) for t in KATALOG_STAND_TABELLEN for a in ("INSERT", "UPDATE", "DELETE")]


def _trigger_name(sql):
    return sql.split("CREATE TRIGGER IF NOT EXISTS ", 1)[1].split()[0]


def _produktname_38(hersteller, modell):
    """Der Name eines Produkts wie katalog.produkt_teile (ohne Zusatz) – für Titel und Startprotokoll."""
    return f"{hersteller or ''} {' '.join((modell or '').split('|')[0].split())}".strip()


def _geltend_vorher_38(conn):
    """Je Produkt die Kennung der Version, nach der es bis Schritt 37 geprüft wurde (katalog.formular_fuer_produkt in
    der alten Form): Verweis formular_von → eigenes aktives spezifisches → aktives generisches der Kategorie oder der
    nächsten Oberkategorie mit einem. None ohne Formular."""
    eltern = dict(conn.execute("SELECT id, parent_id FROM mat_category"))
    kat = dict(conn.execute("SELECT category_id, id FROM mat_form WHERE category_id IS NOT NULL AND active = 1"))
    prod = dict(conn.execute("SELECT product_id, id FROM mat_form WHERE product_id IS NOT NULL AND active = 1"))
    von = "formular_von" if "formular_von" in _spalten(conn, "mat_product") else "NULL"
    out = {}
    for pid, kid, quelle in conn.execute(f"SELECT id, category_id, {von} FROM mat_product").fetchall():
        f = (prod.get(quelle) if quelle else None) or prod.get(pid)
        gesehen = set()
        while not f and kid in eltern and kid not in gesehen:
            gesehen.add(kid)
            f = kat.get(kid)
            kid = eltern[kid]
        out[pid] = f
    return out


def geltend_je_produkt(conn):
    """Je Produkt die Kennung der Version, die nach dem Formular-Pool gilt – dieselbe Regel wie
    katalog.formular_fuer_produkt, für alle Produkte auf einmal (Migration, Pool-Seite): die aktive Version des dem
    Produkt zugewiesenen Formulars, sonst die des Standards seiner Kategorie oder der nächsten Oberkategorie mit einem.
    {Produkt: (Version, Formular, Kategorie des Standards oder None)}; ohne Formular fehlt das Produkt."""
    eltern = dict(conn.execute("SELECT id, parent_id FROM mat_category"))
    aktiv = dict(conn.execute("SELECT formular_id, id FROM mat_form WHERE active = 1"))
    prod = dict(conn.execute("SELECT product_id, formular_id FROM mat_formular_zuweisung WHERE product_id IS NOT NULL"))
    kat = dict(conn.execute("SELECT category_id, formular_id FROM mat_formular_zuweisung WHERE category_id IS NOT NULL"))
    out = {}
    for pid, kid in conn.execute("SELECT id, category_id FROM mat_product").fetchall():
        fid = prod.get(pid)
        if fid in aktiv:
            out[pid] = (aktiv[fid], fid, None)
            continue
        gesehen = set()
        while kid in eltern and kid not in gesehen:
            gesehen.add(kid)
            fid = kat.get(kid)
            if fid in aktiv:
                out[pid] = (aktiv[fid], fid, kid)
                break
            kid = eltern[kid]
    return out


def _formularpool_38(conn):
    """Der Datenteil von Schritt 38 (siehe Kopf): Formulare in den Pool, Zuweisungen, Titel, Vorher/Nachher-Vergleich.
    Läuft nur, solange mat_form noch category_id hat; danach gibt es nichts mehr zu tun."""
    ts = _jetzt()
    vorher = _geltend_vorher_38(conn)
    eltern = dict(conn.execute("SELECT id, parent_id FROM mat_category"))
    kat_namen = dict(conn.execute("SELECT id, name FROM mat_category"))
    produkte = {r[0]: {"kategorie": r[1], "name": _produktname_38(r[2], r[3]), "von": r[4]} for r in conn.execute(
        "SELECT id, category_id, manufacturer, model, "
        f"{'formular_von' if 'formular_von' in _spalten(conn, 'mat_product') else 'NULL'} FROM mat_product")}
    benutzt = {r[0] for r in conn.execute("SELECT DISTINCT form_id FROM mat_inspection WHERE form_id IS NOT NULL")}
    versionen = conn.execute("SELECT id, category_id, product_id, version, title, active, demo, created_by, created_at "
                             "FROM mat_form ORDER BY id").fetchall()
    meldungen = []

    def pfad(kid):
        teile, gesehen = [], set()
        while kid in eltern and kid not in gesehen:
            gesehen.add(kid)
            teile.insert(0, kat_namen[kid])
            kid = eltern[kid]
        return teile

    def vorfahren(kid):
        """kid und alle Oberkategorien, von unten nach oben."""
        out, gesehen = [], set()
        while kid in eltern and kid not in gesehen:
            gesehen.add(kid)
            out.append(kid)
            kid = eltern[kid]
        return out

    # 1. Je Ziel ein Formular – Heimat ist die Kategorie bzw. die heutige Kategorie des Produkts.
    ziele = {}                                     # ("k"|"p", Kennung) → [Versionen]
    for v in versionen:
        ziele.setdefault(("k", v[1]) if v[1] is not None else ("p", v[2]), []).append(v)
    formular_von_ziel, form_zu_formular, aktiv_von = {}, {}, {}
    for (art, ziel), liste in sorted(ziele.items(), key=lambda x: min(v[0] for v in x[1])):
        if art == "k":
            heimat, herkunft = ziel, f"Kategorie „{kat_namen.get(ziel, '?')}“"
        else:
            heimat, herkunft = produkte[ziel]["kategorie"], f"Produkt „{produkte[ziel]['name']}“"
        erste = min(liste, key=lambda v: v[0])
        fid = conn.execute("INSERT INTO mat_formular (category_id, herkunft, demo, created_by, created_at, updated_at) "
                           "VALUES (?,?,?,?,?,?)", (heimat, herkunft, int(all(v[6] for v in liste)), erste[7], erste[8],
                                                    ts)).lastrowid
        formular_von_ziel[(art, ziel)] = fid
        for v in liste:
            form_zu_formular[v[0]] = fid
            if v[5]:
                aktiv_von[fid] = v[0]
        _journal_8(conn, "formular", fid, "angelegt", None,
                   {"heimat": " / ".join(pfad(heimat)), "entstanden": ("generisches Formular der " if art == "k" else
                                                                     "spezifisches Formular von ") + herkunft,
                    "versionen": len(liste)}, MIGRATION_38)
        # Unbenutzte Versionen ohne Titel heißen nach ihrem früheren Ziel (Entscheidung M3); benutzte bleiben, wie sie
        # sind – der Pool zeigt dann die Herkunft.
        name = kat_namen.get(ziel, "?") if art == "k" else produkte[ziel]["name"]
        for v in liste:
            if (v[4] or "").strip():
                continue
            if v[0] in benutzt:
                meldungen.append(f"Version {v[3]} (Kennung {v[0]}) ohne Titel ist schon benutzt und bleibt ohne Titel – "
                                 f"im Pool „(ohne Titel – bisher {herkunft})“.")
                continue
            titel = f"Prüfformular {name}"[:160]
            conn.execute("UPDATE mat_form SET title = ? WHERE id = ?", (titel, v[0]))
            _journal_8(conn, "form", v[0], "geaendert", {"title": ""}, {"title": titel}, MIGRATION_38)

    def zuweisen(fid, spalte, ziel, grund, titel=None):
        conn.execute(f"INSERT INTO mat_formular_zuweisung (formular_id, {spalte}, created_at) VALUES (?,?,?)",
                     (fid, ziel, ts))
        name = " / ".join(pfad(ziel)) if spalte == "category_id" else produkte[ziel]["name"]
        if titel is None:
            titel = conn.execute("SELECT title FROM mat_form WHERE id = ?", (aktiv_von[fid],)).fetchone()[0]
        _journal_8(conn, "formular", fid, "zugewiesen", None,
                   {"kategorie" if spalte == "category_id" else "produkt": name, "grund": grund}, MIGRATION_38)
        _journal_8(conn, "category" if spalte == "category_id" else "product", ziel,
                   "standard_gesetzt" if spalte == "category_id" else "formular_zugewiesen", None,
                   {"formular": titel, "formular_id": fid, "grund": grund}, MIGRATION_38)

    # 2. Standards und Zuweisungen: wo heute eine Version aktiv ist (ein Produkt mit Verweis hatte nie ein eigenes aktives).
    standards = zuweisungen = 0
    for (art, ziel), fid in formular_von_ziel.items():
        if fid not in aktiv_von:
            if art == "p":
                meldungen.append(f"Spezifisches Formular von Produkt {ziel} „{produkte[ziel]['name']}“ ohne aktive Version "
                                 "– im Pool der Kategorie, nicht zugewiesen (es galt schon vorher nicht).")
            continue
        if art == "k":
            zuweisen(fid, "category_id", ziel, "bisher generisches Formular")
            standards += 1
        elif not produkte[ziel]["von"]:
            zuweisen(fid, "product_id", ziel, "bisher spezifisches Formular")
            zuweisungen += 1
    # 3. Übernommene Formulare (formular_von): B bekommt das Formular von A, wenn es gilt (Entscheidung M1 über Grenzen).
    kopien = {}                                    # Produkt B → Version, deren Prüfpunkte B vorher galten (Kopie)
    nutzer = {}
    for b, p in sorted(produkte.items()):
        if p["von"]:
            nutzer.setdefault(p["von"], []).append(b)
    for a, liste in sorted(nutzer.items()):
        fid = formular_von_ziel.get(("p", a))
        if fid not in aktiv_von:
            for b in liste:
                meldungen.append(f"Produkt {b} „{produkte[b]['name']}“ übernahm das Formular von „"
                                 f"{produkte.get(a, {}).get('name', '?')}“, das keine aktive Version hat – es bleibt beim "
                                 "Standard der Kategorie (wie bisher).")
            continue
        heimat = produkte[a]["kategorie"]
        mit, ohne = [], []
        for b in liste:
            gemeinsam = [k for k in vorfahren(produkte[b]["kategorie"]) if k in vorfahren(heimat)]
            (mit if gemeinsam else ohne).append(b)
        # Die nächste gemeinsame Oberkategorie von A und allen B, die mit A einen Baum teilen.
        ziel_heimat = heimat
        for b in mit:
            if ziel_heimat not in vorfahren(produkte[b]["kategorie"]):
                ziel_heimat = next(k for k in vorfahren(ziel_heimat) if k in vorfahren(produkte[b]["kategorie"]))
        if ziel_heimat != heimat:
            conn.execute("UPDATE mat_formular SET category_id = ? WHERE id = ?", (ziel_heimat, fid))
            _journal_8(conn, "formular", fid, "verschoben", {"heimat": " / ".join(pfad(heimat))},
                       {"heimat": " / ".join(pfad(ziel_heimat)), "grund": "gemeinsame Oberkategorie der Produkte, die "
                                                                          "es übernommen hatten"}, MIGRATION_38)
            meldungen.append(f"Formular von Produkt {a} „{produkte[a]['name']}“ steht im Pool von „"
                             f"{' / '.join(pfad(ziel_heimat))}“ – der nächsten gemeinsamen Oberkategorie der Produkte, die es "
                             "übernommen hatten.")
        for b in mit:
            zuweisen(fid, "product_id", b, f"bisher übernommen von „{produkte[a]['name']}“")
            zuweisungen += 1
        for b in ohne:
            # Ohne gemeinsame Oberkategorie: eine Kopie der aktiven Version als eigenes Formular in der Kategorie von B.
            quelle = aktiv_von[fid]
            q = conn.execute("SELECT title, valid_from, demo FROM mat_form WHERE id = ?", (quelle,)).fetchone()
            kopie_fid = conn.execute(
                "INSERT INTO mat_formular (category_id, herkunft, demo, created_at, updated_at) VALUES (?,?,?,?,?)",
                (produkte[b]["kategorie"], f"Kopie des Formulars von „{produkte[a]['name']}“", q[2], ts, ts)).lastrowid
            kopien[b] = (quelle, kopie_fid, q)
            _journal_8(conn, "formular", kopie_fid, "angelegt", None,
                       {"heimat": " / ".join(pfad(produkte[b]["kategorie"])),
                        "entstanden": f"Kopie der aktiven Version des Formulars von „{produkte[a]['name']}“ "
                                      f"(Kennung {quelle})"}, MIGRATION_38)
            meldungen.append(f"Produkt {b} „{produkte[b]['name']}“ übernahm das Formular von Produkt {a} „"
                             f"{produkte[a]['name']}“ aus einem anderen Kategorienbaum – es hat jetzt eine Kopie davon in seiner "
                             "Kategorie (spätere Änderungen am Original gelten dort nicht mehr).")
    return {"vorher": vorher, "form_zu_formular": form_zu_formular, "kopien": kopien, "meldungen": meldungen,
            "standards": standards, "zuweisungen": zuweisungen, "zuweisen": zuweisen, "pfad": pfad,
            "formulare": len(formular_von_ziel)}


def _schritt_38(conn):
    """Formular-Pool (siehe Kopf): Tabellen, Datenteil (nur solange mat_form noch category_id hat), mat_form als Version
    eines Formulars neu aufgebaut, Trigger, Index und Spalte aus Schritt 35/36 weg, Trigger von Schritt 38. Danach gilt
    für jedes Produkt dieselbe Version wie vorher (bis auf die Kopien aus Entscheidung M1 – deren Prüfpunkte gleichen der
    alten Version) – sonst Abbruch, die Transaktion von migrieren() nimmt alles zurück. Wiederholbar."""
    for sql in FORMULAR_38:
        conn.execute(sql)
    conn.execute("INSERT OR IGNORE INTO mat_meta (schluessel, wert) VALUES ('katalog_stand', '0')")
    if "category_id" in _spalten(conn, "mat_form"):
        anzahl = conn.execute("SELECT COUNT(*) FROM mat_form").fetchone()[0]
        punkte = conn.execute("SELECT COUNT(*) FROM mat_checklist_item").fetchone()[0]
        vorher_fk = _fk_verletzungen(conn, ("mat_checklist_item", "mat_inspection"))
        d = _formularpool_38(conn)
        # Erst die Trigger aus Schritt 35/36 (einer nennt mat_form – das Umbenennen prüft jeden Trigger), dann der Umbau.
        for name in TRIGGER_WEG_38:
            conn.execute(f"DROP TRIGGER IF EXISTS {name}")
        conn.execute("DROP TABLE IF EXISTS mat_form_neu")
        conn.execute(FORM_38.format(name="mat_form_neu"))
        conn.execute("CREATE TEMP TABLE _formular_38 (form_id INTEGER PRIMARY KEY, formular_id INTEGER NOT NULL)")
        conn.executemany("INSERT INTO _formular_38 (form_id, formular_id) VALUES (?, ?)", d["form_zu_formular"].items())
        conn.execute("INSERT INTO mat_form_neu (id, formular_id, version, title, valid_from, active, demo, created_by, "
                     "created_at, updated_at) SELECT f.id, m.formular_id, f.version, f.title, f.valid_from, f.active, "
                     "f.demo, f.created_by, f.created_at, f.updated_at FROM mat_form f JOIN _formular_38 m "
                     "ON m.form_id = f.id")
        conn.execute("DROP TABLE _formular_38")
        conn.execute("DROP TABLE mat_form")
        conn.execute("ALTER TABLE mat_form_neu RENAME TO mat_form")
        for sql in FORM_INDIZES_38:
            conn.execute(sql)
        hoechste = max(conn.execute("SELECT COALESCE(MAX(id), 0) FROM mat_form").fetchone()[0],
                       conn.execute("SELECT COALESCE(MAX(entity_id), 0) FROM mat_audit WHERE entity = 'form'").fetchone()[0])
        conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('mat_form', 'mat_form_neu')")
        conn.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('mat_form', ?)", (hoechste,))
        # Die Kopien aus Entscheidung M1: Version 1 mit den Prüfpunkten der Quelle, aktiv, dem Produkt zugewiesen.
        for b, (quelle, kopie_fid, q) in sorted(d["kopien"].items()):
            vid = conn.execute("INSERT INTO mat_form (formular_id, version, title, valid_from, active, demo, created_at, "
                               "updated_at) VALUES (?,1,?,?,1,?,?,?)",
                               (kopie_fid, q[0], q[1], q[2], _jetzt(), _jetzt())).lastrowid
            conn.execute("INSERT INTO mat_checklist_item (form_id, group_name, position, label, editor, mandatory, "
                         "expected_value) SELECT ?, group_name, position, label, editor, mandatory, expected_value "
                         "FROM mat_checklist_item WHERE form_id = ? ORDER BY position, id", (vid, quelle))
            _journal_8(conn, "form", vid, "angelegt", None, {"version": 1, "title": q[0], "vorlage": quelle},
                       MIGRATION_38)
            d["zuweisen"](kopie_fid, "product_id", b, "Kopie des übernommenen Formulars", q[0])
            d["zuweisungen"] += 1
        # Nachher: je Produkt dieselbe Version wie vorher (die Kopien: dieselben Prüfpunkte), nichts verloren.
        nachher = geltend_je_produkt(conn)

        def inhalt(vid):
            return conn.execute("SELECT group_name, position, label, editor, mandatory, expected_value FROM "
                                "mat_checklist_item WHERE form_id = ? ORDER BY position, id", (vid,)).fetchall()
        abweichend = []
        for pid, alt in d["vorher"].items():
            neu = nachher.get(pid, (None,))[0]
            if pid in d["kopien"]:
                if neu is None or inhalt(neu) != inhalt(alt) or alt != d["kopien"][pid][0]:
                    abweichend.append(pid)
            elif neu != alt:
                abweichend.append(pid)
        if (abweichend or conn.execute("SELECT COUNT(*) FROM mat_form").fetchone()[0] != anzahl + len(d["kopien"])
                or conn.execute("SELECT COUNT(*) FROM mat_checklist_item").fetchone()[0] < punkte
                or _fk_verletzungen(conn, ("mat_checklist_item", "mat_inspection", "mat_form", "mat_formular",
                                           "mat_formular_zuweisung")) - vorher_fk):
            raise sqlite3.IntegrityError(f"Schritt 38: Nach dem Umbau gälte für Produkte ein anderes Prüfformular als "
                                         f"vorher: {abweichend[:10]}" if abweichend else
                                         "Schritt 38: Bestand der Prüfformulare nach dem Umbau verändert.")
        if anzahl:
            _NACH_DEM_FESTSCHREIBEN.append(
                f"Schritt 38 (Materialablage): {d['formulare'] + len(d['kopien'])} Prüfformulare im Pool, {d['standards']} "
                f"Standards von Kategorien, {d['zuweisungen']} Zuweisungen an Produkte; für jedes Produkt gilt dasselbe "
                "Formular wie vorher" + (" (bei den Kopien: dieselben Prüfpunkte)." if d["kopien"] else "."))
        _NACH_DEM_FESTSCHREIBEN.extend(f"Schritt 38 (Materialablage): {m}" for m in d["meldungen"])
    for name in TRIGGER_WEG_38:
        conn.execute(f"DROP TRIGGER IF EXISTS {name}")
    conn.execute("DROP INDEX IF EXISTS idx_mat_product_formular_von")
    if "formular_von" in _spalten(conn, "mat_product") and sqlite3.sqlite_version_info >= (3, 35):
        conn.execute("ALTER TABLE mat_product DROP COLUMN formular_von")
    for sql in TRIGGER_38 + STAND_TRIGGER_38:
        conn.execute(f"DROP TRIGGER IF EXISTS {_trigger_name(sql)}")
        conn.execute(sql)


# --- Schritt 39: Untergruppen in Prüfformularen (Wunsch vom 04.11.2026) -----------------------------------------------
# Eine Ebene unter der Gruppe (Gruppe › Untergruppe › Prüfpunkte); leer = keine. Die Befundzeile einer Prüfung trägt eine
# Kopie wie group_name – ein späteres Umbenennen im Formular ändert kein Protokoll.
SPALTEN_39 = (
    ("mat_checklist_item", "untergruppe", "TEXT NOT NULL DEFAULT ''"),
    ("mat_inspection_result", "untergruppe", "TEXT NOT NULL DEFAULT ''"),
)
TRIGGER_39 = [
    # Eine abgeschlossene Prüfung behält auch ihre Untergruppen (wie mat_result_aendern und mat_result_bestandteil).
    _trigger("mat_result_untergruppe", "BEFORE UPDATE OF untergruppe ON mat_inspection_result",
             _ELTERN_ZU.format("OLD") + " OR " + _ELTERN_ZU.format("NEW"), _ABGESCHLOSSEN),
]


def _schritt_39(conn):
    """Die Spalten aus SPALTEN_39 (nur, wenn sie fehlen) und TRIGGER_39 (entfernt und neu). Rein additiv, wiederholbar;
    siehe Kopf."""
    spalten_nachruesten(conn, SPALTEN_39)
    for sql in TRIGGER_39:
        conn.execute(f"DROP TRIGGER IF EXISTS {_trigger_name(sql)}")
        conn.execute(sql)


# --- Schritt 40: Gliederung aus „Fälligkeiten je Ordner“ ausblenden (Wunsch vom 10.11.2026) ---------------------------
SPALTEN_40 = (
    ("mat_folder", "overview_off", "INTEGER NOT NULL DEFAULT 0 CHECK (overview_off IN (0, 1))"),
)


def _schritt_40(conn):
    """Die Spalte aus SPALTEN_40, wenn sie fehlt. Rein additiv, wiederholbar; siehe Kopf."""
    spalten_nachruesten(conn, SPALTEN_40)


# --- Schritt 41: Nutzungserfassung und Lebensdauerrechnung (Konzept vom 30.11.2026) -----------------------------------
# Die Wertetabelle der Nutzungsklassen (Merkblatt SR-07-20, Zeile Gurte, obere Grenze der Spannen; Konzept „Grundlage“).
# Die Codes stehen fest (CHECK), Jahre und „aktiv“ pflegt die Plattform-Verwaltung (services/lebensdauer.py). „nicht
# bekannt“ bleibt immer aktiv – mit ihr rechnet jede Zeit ohne Angabe, für die keine Startklasse gilt.
NUTZUNGSKLASSEN = (("ohne", "ohne Benutzung", 10, 1), ("1-2", "1–2x jährlich", 8, 2), ("3-5", "3–5x jährlich", 7, 3),
                   ("bis10", "bis zu 10x jährlich", 6, 4), ("unbekannt", "nicht bekannt", 6, 5))
NUTZUNG_UNVERAENDERLICH = "'Die Nutzungsklassen stehen fest – ändern lassen sich nur Jahre und „aktiv“.'"
SCHRITT_41_TABELLE = [
    """CREATE TABLE IF NOT EXISTS mat_usage_class (
      code           TEXT PRIMARY KEY CHECK (code IN ('ohne', '1-2', '3-5', 'bis10', 'unbekannt')),
      label          TEXT NOT NULL,
      lifetime_years INTEGER NOT NULL CHECK (lifetime_years BETWEEN 1 AND 50),
      position       INTEGER NOT NULL,
      active         INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
      updated_at     TEXT NOT NULL,
      CHECK (code <> 'unbekannt' OR active = 1)
    )""",
]
# Angabe der Prüfer:in und Rechenstand beim Festschreiben (an der Prüfung, danach unveränderlich wie sie), die
# Zwischenstände für Anzeige und Listen (am Artikel, ohne Nachweiswert) und die Startklasse je Ordner (NULL = von oben
# erben). retire_by_reason an der Prüfung kennt auch „hand“ (das von Hand vorgezogene Lebensende war maßgeblich) – am
# Artikel nennt sie nur die Grenze der Rechnung, „hand“ folgt dort aus retire_by_manual.
SPALTEN_41 = (
    ("mat_inspection", "usage_class", "TEXT REFERENCES mat_usage_class(code)"),
    ("mat_inspection", "usage_from", "TEXT"),
    ("mat_inspection", "usage_days", "INTEGER"),
    ("mat_inspection", "usage_years", "INTEGER"),
    ("mat_inspection", "usage_consumed", "REAL"),
    ("mat_inspection", "lifetime_consumed", "REAL"),
    ("mat_inspection", "retire_by_calc", "TEXT"),
    ("mat_inspection", "retire_by_reason", "TEXT CHECK (retire_by_reason IN ('nutzung', 'hersteller', 'hand'))"),
    ("mat_item", "lifetime_consumed", "REAL"),
    ("mat_item", "lifetime_basis_on", "TEXT"),
    ("mat_item", "lifetime_class", "TEXT"),
    ("mat_item", "retire_by_reason", "TEXT CHECK (retire_by_reason IN ('nutzung', 'hersteller'))"),
    ("mat_folder", "usage_start_class", "TEXT REFERENCES mat_usage_class(code)"),
)
_NUTZUNG_SPALTEN_41 = ", ".join(s for t, s, _ in SPALTEN_41 if t == "mat_inspection")
TRIGGER_41 = [
    # Die neuen Spalten einer abgeschlossenen Prüfung – eigener Trigger wie mat_result_untergruppe (Schritt 39); die
    # Spaltenlisten von mat_inspection_festgeschrieben und mat_inspection_abgeschlossen bleiben, wie sie ausgeliefert wurden.
    _trigger("mat_inspection_nutzung_fest", f"BEFORE UPDATE OF {_NUTZUNG_SPALTEN_41} ON mat_inspection",
             "OLD.completed_at IS NOT NULL", _ABGESCHLOSSEN),
    # Codes und Bezeichnungen der Wertetabelle bleiben (Prüfungen nennen sie), Zeilen gehen nicht weg.
    _trigger("mat_usage_class_fest", "BEFORE UPDATE OF code, label ON mat_usage_class",
             "NEW.code IS NOT OLD.code OR NEW.label IS NOT OLD.label", NUTZUNG_UNVERAENDERLICH),
    _trigger("mat_usage_class_bleibt", "BEFORE DELETE ON mat_usage_class", "1", NUTZUNG_UNVERAENDERLICH),
]


def _schritt_41(conn):
    """Wertetabelle mit Startwerten (nur fehlende Zeilen), die Spalten aus SPALTEN_41 (nur, wenn sie fehlen) und
    TRIGGER_41 (entfernt und neu). Rein additiv, wiederholbar; kein Journal, keine Rechnung – das einmalige Nachrechnen des
    Bestands macht services/lebensdauer.beim_start gleich danach (Merker in mat_meta). Siehe Kopf."""
    for sql in SCHRITT_41_TABELLE:
        conn.execute(sql)
    ts = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    for code, label, jahre, position in NUTZUNGSKLASSEN:
        conn.execute("INSERT OR IGNORE INTO mat_usage_class (code, label, lifetime_years, position, active, updated_at) "
                     "VALUES (?,?,?,?,1,?)", (code, label, jahre, position, ts))
    spalten_nachruesten(conn, SPALTEN_41)
    for sql in TRIGGER_41:
        conn.execute(f"DROP TRIGGER IF EXISTS {_trigger_name(sql)}")
        conn.execute(sql)


# --- Schritt 42: Ergebnis und „Nächste Prüfung“ des Entwurfs am Server (Maßnahmenplan Phase 5d, F30) -------------------
# Ohne CHECK: Die wählbaren Werte prüft der Dienst (kopf_setzen, abschliessen), und ein CHECK mit „'aussondern_empfohlen'“
# hielte _schritt_28 für erledigt, wenn die Spalte (Tests mit älterem Stand, bis_schritt) vor ihm nachgerüstet ist.
SPALTEN_42 = (
    ("mat_inspection", "draft_result", "TEXT"),
    ("mat_inspection", "draft_next_due_on", "TEXT"),
)
TRIGGER_42 = [
    # Eine abgeschlossene Prüfung behält auch ihre (beim Festschreiben geleerten) Entwurfsspalten – wie
    # mat_inspection_nutzung_fest ein eigener Trigger.
    _trigger("mat_inspection_entwurf_fest", "BEFORE UPDATE OF draft_result, draft_next_due_on ON mat_inspection",
             "OLD.completed_at IS NOT NULL", _ABGESCHLOSSEN),
]


def _schritt_42(conn):
    """Die Spalten aus SPALTEN_42 (nur, wenn sie fehlen) und TRIGGER_42 (entfernt und neu). Rein additiv, wiederholbar;
    siehe Kopf."""
    spalten_nachruesten(conn, SPALTEN_42)
    for sql in TRIGGER_42:
        conn.execute(f"DROP TRIGGER IF EXISTS {_trigger_name(sql)}")
        conn.execute(sql)


# Je Version die Schritte, die von der Vorversion dorthin führen: eine Liste von SQL-Befehlen (für sich
# wiederholbar, IF NOT EXISTS) oder eine Funktion. Alle Schritte eines Starts laufen in EINER
# Transaktion – bricht einer ab, bleibt die Datenbank, wie sie war, und der nächste Start versucht es neu.
SCHRITTE = {1: SCHRITT_1, 2: _schritt_2, 3: _schritt_3, 4: SCHRITT_4, 5: _schritt_5, 6: _schritt_6, 7: _schritt_7,
            8: _schritt_8, 9: _schritt_9, 10: _schritt_10, 11: _schritt_11, 12: _schritt_12, 13: _schritt_13,
            14: _schritt_14, 15: _schritt_15, 16: _schritt_16, 17: _schritt_17, 18: SCHRITT_18, 19: SCHRITT_19,
            20: _schritt_20, 21: _schritt_21, 22: _schritt_22, 23: _schritt_23, 24: _schritt_24,
            25: _schritt_25, 26: _schritt_26, 27: _schritt_27, 28: _schritt_28, 29: SCHRITT_29, 30: SCHRITT_30,
            31: SCHRITT_31, 32: _schritt_32, 33: _schritt_33, 34: _schritt_34, 35: _schritt_35,
            36: _schritt_36, 37: _schritt_37, 38: _schritt_38, 39: _schritt_39, 40: _schritt_40,
            41: _schritt_41, 42: _schritt_42}


def _meta(conn, schluessel, vorgabe=None):
    row = conn.execute("SELECT wert FROM mat_meta WHERE schluessel = ?", (schluessel,)).fetchone()
    return row[0] if row else vorgabe


def _meta_setzen(conn, schluessel, wert):
    conn.execute("INSERT INTO mat_meta (schluessel, wert) VALUES (?, ?) "
                 "ON CONFLICT(schluessel) DO UPDATE SET wert = excluded.wert", (schluessel, str(wert)))


def _volltext_anlegen(conn):
    """Volltextindex samt Triggern – in einem Sicherungspunkt, damit ein SQLite ohne FTS5 oder ohne
    Trigramme nur den Index verliert, nicht die ganze Migration."""
    conn.execute("SAVEPOINT mat_volltext")
    try:
        for sql in VOLLTEXT:
            conn.execute(sql)
    except sqlite3.OperationalError:
        conn.execute("ROLLBACK TO mat_volltext")
        conn.execute("RELEASE mat_volltext")
        return False
    conn.execute("RELEASE mat_volltext")
    return True


def migrieren(conn):
    """Bringt das Schema auf SCHEMA_VERSION. Läuft bei jedem Start in jedem Arbeitsprozess; die
    Arbeit macht nur, wer die Schreibsperre zuerst bekommt – die anderen finden danach die neue
    Version vor und tun nichts. Liefert die Version nach dem Lauf."""
    conn.execute("CREATE TABLE IF NOT EXISTS mat_meta (schluessel TEXT PRIMARY KEY, wert TEXT NOT NULL)")
    conn.commit()
    if int(_meta(conn, "schema_version", 0)) >= SCHEMA_VERSION:
        return int(_meta(conn, "schema_version"))
    # Ein Umbau löscht eine Tabelle, auf die andere verweisen. Mit eingeschalteten Fremdschlüsseln
    # löschte DROP TABLE vorher jede abhängige Zeile (ON DELETE CASCADE) – deshalb aus, und zwar vor
    # BEGIN: Innerhalb einer Transaktion wirkt das Pragma nicht.
    fremdschluessel = conn.execute("PRAGMA foreign_keys").fetchone()[0]
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("BEGIN IMMEDIATE")
    _NACH_DEM_FESTSCHREIBEN.clear()
    try:
        stand = int(_meta(conn, "schema_version", 0))      # unter der Sperre noch einmal lesen
        for version in range(stand + 1, SCHEMA_VERSION + 1):
            schritt = SCHRITTE[version]
            if callable(schritt):
                schritt(conn)
            else:
                for sql in schritt:
                    conn.execute(sql)
            if version == 1:
                _meta_setzen(conn, "volltext", 1 if _volltext_anlegen(conn) else 0)
                if _meta(conn, "inventar_zaehler") is None:
                    _meta_setzen(conn, "inventar_zaehler", 0)
            _meta_setzen(conn, "schema_version", version)
        conn.commit()
    except BaseException:
        conn.rollback()
        _NACH_DEM_FESTSCHREIBEN.clear()
        raise
    finally:
        conn.execute(f"PRAGMA foreign_keys = {1 if fremdschluessel else 0}")
    for meldung in _NACH_DEM_FESTSCHREIBEN:
        logging.getLogger(__name__).warning(meldung)
    _NACH_DEM_FESTSCHREIBEN.clear()
    return int(_meta(conn, "schema_version"))
