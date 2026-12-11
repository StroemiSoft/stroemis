/* Startseite über alle Module (Wunsch vom 02.11.2026; Server: app/start.py, Vorlage start.html).
   Holt alles aus GET /api/start – der Server liefert nur Module, Zahlen, Titel und Links, die das Konto sehen darf – und
   zeichnet: oben „Zu erledigen“ (die Zeilen aller Module, die Handeln verlangen, nach Dringlichkeit – je mit ihrem Modul,
   wenn sie aus mehreren Modulen kommen (Plan Phase 5d, F49) –, sonst ein ruhiger Satz; Critique vom 04.12.2026, F2),
   darunter die Module in der Reihenfolge der Kopfleiste – mit weiteren Zahlen als Kachel (jede Zeile ein Link auf die
   passende Ansicht, unter dem Kopf die Beschreibung des Moduls), sonst kompakt als Link mit Beschreibung (F4) –, dann
   „Zuletzt besucht“ und „Neu und geändert“ über die Module (lange Titel einzeilig mit „…“, F10; am Telefon Modul und Zeit
   in einer zweiten Zeile) und die obersten Abschnitte der Strömipedia als Karten –
   die Strömipedia hat keine Kachel (F48). Danach merkt POST /api/start/besuch den Besuch – der Vergleichspunkt für „seit deinem letzten Besuch“.
   Alle Texte aus Eingaben (Titel, Namen) gehen durch esc. */
(function () {
  const { esc, api } = S;
  const ziel = document.getElementById("start-inhalt");
  if (!ziel) return;

  /* Platzhalter des Suchfelds (Plan Phase 5d, am 04.12.2026 entschieden): Passt „Strömipedia durchsuchen …“ nicht ganz
     ins Feld (Telefon), steht dort der kurze aus data-platzhalter-kurz („Strömipedia“) – vorher endete er abgeschnitten.
     Der Name des Felds für die Vorlesehilfe bleibt „Strömipedia durchsuchen“. Gemessen wird bei jeder Größenänderung
     des Felds und noch einmal, wenn die Schrift geladen ist. */
  const suchfeld = document.querySelector(".start-suche input[data-platzhalter-kurz]");
  if (suchfeld && window.ResizeObserver) {
    const lang = suchfeld.placeholder, kurz = suchfeld.dataset.platzhalterKurz;
    const mass = document.createElement("canvas").getContext("2d");
    const platzhalterAnpassen = () => {
      const st = getComputedStyle(suchfeld);
      if (!suchfeld.clientWidth || !mass) return;
      mass.font = `${st.fontStyle} ${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
      const platz = suchfeld.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight);
      suchfeld.placeholder = mass.measureText(lang).width <= platz ? lang : kurz;
    };
    new ResizeObserver(platzhalterAnpassen).observe(suchfeld);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(platzhalterAnpassen);
  }

  /* Die Wörter zu den Zeilen: [Einzahl, Mehrzahl] hinter der Zahl. Arten wie in app/start.py; was dort in ZU_ERLEDIGEN
     steht, erscheint nur unter „Zu erledigen“ (mit dem Modul darunter) – darum ohne „davon“ und mit „Artikel“, wo die Kachel
     es vorher sagte. „dringend“ (vom Server) färbt die Zahl zusätzlich, das Wort sagt es schon. */
  const SEIT = " seit deinem letzten Besuch";
  const ZEILE = {
    alben: ["Album", "Alben"],
    alben_neu: ["neues Album" + SEIT, "neue Alben" + SEIT],
    bilder_neu: ["neues Bild" + SEIT, "neue Bilder" + SEIT],
    laufend: ["laufender Lehrgang", "laufende Lehrgänge"],
    leistungen_offen: ["Leistung noch nicht abgenommen", "Leistungen noch nicht abgenommen"],
    lehrgang_maengel: ["offener Mangel", "offene Mängel"],
    gesperrt: ["Artikel gesperrt", "Artikel gesperrt"],
    ueberfaellig: ["Artikel überfällig", "Artikel überfällig"],
    lebensdauer: ["Artikel am Ende der Lebensdauer", "Artikel am Ende der Lebensdauer"],
    neu: ["Artikel ohne Eingangsprüfung", "Artikel ohne Eingangsprüfung"],
    bald_faellig: ["Artikel bald fällig", "Artikel bald fällig"],
    maengel: ["gemeldeter Mangel", "gemeldete Mängel"],
    antraege: ["offener Änderungsantrag", "offene Änderungsanträge"],
    psa: ["Artikel dir zugeordnet", "Artikel dir zugeordnet"],
    psa_dringend: ["Artikel deiner PSA nicht einsatzbereit", "Artikel deiner PSA nicht einsatzbereit"],
    anfragen: ["offene Kontoanfrage", "offene Kontoanfragen"],
  };

  /* Fortschritt der Eingangsprüfungen unter der Zeile „Artikel ohne Eingangsprüfung“ (Maßnahmenplan 08.12.2026, Phase 3,
     F26): „112 von 680 geprüft“ mit einem kleinen Balken – Zahl und Wort tragen es, der Balken ist Zugabe. Vorher stand
     nur die große Zahl da und wirkte wie die dringendste Aufgabe. */
  function fortschrittHtml(z) {
    if (z.art !== "neu" || !z.bestand) return "";
    const anteil = Math.max(0, Math.min(100, (100 * Number(z.geprueft)) / Number(z.bestand)));
    return `<span class="start-fortschritt"><span class="start-balken" aria-hidden="true"><span style="width:${anteil.toFixed(1)}%"></span></span>${Number(z.geprueft)} von ${Number(z.bestand)} geprüft</span>`;
  }

  // mitModul: unter „Zu erledigen“ das Modul unter dem Wort – nur, wenn die Zeilen aus mehreren Modulen stammen (F49).
  function zeileHtml(z, mitModul) {
    const w = ZEILE[z.art] || ["", ""];
    const wort = (z.zahl === 1 ? w[0] : w[1]) + (z.art === "bald_faellig" && z.tage != null ? ` (${Number(z.tage)} Tage)` : "");
    const modul = mitModul && z.modulname ? `<span class="start-modul">${esc(z.modulname)}</span>` : "";
    return `<li><a class="start-zeile${z.dringend ? " dringend" : ""}" href="${esc(z.href)}"><strong>${Number(z.zahl)}</strong>
      <span>${esc(wort)}${fortschrittHtml(z)}${modul}</span></a></li>`;
  }

  /* „Zu erledigen“: eine Liste über alle Module in der Reihenfolge des Servers (dringendes zuerst). Unter jeder Zeile steht
     ihr Modul, sobald die Zeilen aus mehr als einem Modul kommen (Plan Phase 5d, F49 – vorher viermal „Materialablage“ beim
     Materialwart). Nichts zu tun: ein ruhiger Satz statt des Abschnitts. Die Zahlen stehen rechtsbündig untereinander wie in den Kacheln (--ziffern,
     Feinschliff 04.12.2026 – vorher begann das Wort hinter „10“ weiter rechts als hinter „7“). */
  const ziffernStil = (zeilen) => (zeilen.length > 1
    ? ` style="--ziffern: ${Math.max(1, ...zeilen.map((z) => String(Number(z.zahl)).length))}"` : "");
  function erledigenHtml(zeilen) {
    if (!zeilen.length) return `<p class="start-ruhig start-erledigt">Gerade ist nichts zu erledigen.</p>`;
    const mehrereModule = new Set(zeilen.map((z) => z.modul)).size > 1;
    return `<section class="start-erledigen" aria-labelledby="start-erledigen-titel"><h2 id="start-erledigen-titel">Zu erledigen</h2>
      <ul class="start-zeilen"${ziffernStil(zeilen)}>${zeilen.map((z) => zeileHtml(z, mehrereModule)).join("")}</ul></section>`;
  }

  /* Eine Kachel mit Zahlen. Hinter jeder Zahl steht das Wort im selben Abstand (vorher „1     laufender Lehrgang“); hat die
     Kachel mehrere Zeilen, gibt --ziffern (die längste Zahl) der Zahlenspalte ihre Breite, die Zahlen stehen dann
     rechtsbündig untereinander. */
  function kachelHtml(k) {
    const id = `start-k-${esc(k.modul)}`;
    return `<li><section class="start-kachel" aria-labelledby="${id}"><h2 id="${id}"><a href="${esc(k.pfad)}">${esc(k.name)}</a></h2>
      <p class="start-beschreibung">${esc(k.beschreibung)}</p>
      <ul class="start-zeilen"${ziffernStil(k.zeilen)}>${k.zeilen.map((z) => zeileHtml(z, false)).join("")}</ul></section></li>`;
  }

  /* Ein Modul ohne weitere Zahlen: kompakt, der Name als Link und darunter, was das Modul ist – in derselben Reihe und
     mit derselben Kante wie die Kacheln, nur ohne Zahlen (Neubewertung 07.12.2026, F27). */
  const kompaktHtml = (k) => `<li class="start-kompakt"><a href="${esc(k.pfad)}">
      <span class="start-modulname">${esc(k.name)}</span><span class="start-beschreibung">${esc(k.beschreibung)}</span></a></li>`;

  // Zeitangabe der Listen (heute die Uhrzeit, gestern „gestern“, sonst Tag und Monat): S.wann, wie „Zuletzt …“ auf der
  // Übersicht der Strömipedia (F51).
  const wann = S.wann;

  function listeHtml(titel, id, eintraege, leer) {
    // Einzeilig: ein langer Titel endet mit „…“ (CSS), der volle Titel steht im title; Modul und Zeit bleiben sichtbar.
    const zeilen = eintraege.map((e) => `<li><a href="${esc(e.href)}"><span class="start-titel" title="${esc(e.titel + (e.zusatz ? " · " + e.zusatz : ""))}">${esc(e.titel)}${e.zusatz
      ? `<span class="start-zusatz"> · ${esc(e.zusatz)}</span>` : ""}</span>
      <span class="start-meta">${esc(e.modulname)} · ${e.neu ? "neu · " : ""}${wann(e.zeit)}</span></a></li>`).join("");
    return `<section class="section start-liste" aria-labelledby="${id}"><h2 id="${id}">${titel}</h2>
      ${eintraege.length ? `<ul>${zeilen}</ul>` : `<div class="leerzustand"><strong>${leer[0]}</strong>${leer[1]}</div>`}</section>`;
  }

  /* Karten der Strömipedia: dieselben wie auf der Übersicht der Strömipedia (.wiki-karten in app.css). */
  function wikiHtml(d) {
    if (!d.abschnitte) return "";
    const seite = (s) => `<a href="/stroemipedia/${esc(s.slug)}">${s.icon ? esc(s.icon) + " " : ""}${esc(s.title)}</a>`;
    const karten = d.abschnitte.map((a) => `<li class="wiki-karte"><h3>${seite(a)}</h3>
      <p class="wiki-karte-zahl">${esc(S.plural(a.seiten, "Seite", "Seiten"))}</p>
      ${a.unterseiten.length ? `<ul>${a.unterseiten.map((u) => `<li>${seite(u)}</li>`).join("")}</ul>` : ""}</li>`).join("");
    const leer = d.lesemodus ? ["Keine freigegebenen Seiten", "Derzeit sind keine Seiten für alle Angemeldeten freigegeben."]
      : ["Die Strömipedia ist noch leer", "Sobald jemand eine Seite anlegt, steht sie hier."];
    return `<section class="section start-wiki" aria-labelledby="start-wiki-titel">
      <div class="abschnittskopf"><h2 id="start-wiki-titel">Strömipedia</h2><a class="start-alle" href="/stroemipedia">alle<span class="nur-vorlesen"> Abschnitte</span> ${S.symbol("pfeil-rechts")}</a></div>
      ${d.abschnitte.length ? `<ul class="wiki-karten">${karten}</ul>` : `<div class="leerzustand"><strong>${leer[0]}</strong>${leer[1]}</div>`}</section>`;
  }

  async function laden() {
    let d;
    try { d = await api("/api/start"); }
    catch (e) {
      ziel.innerHTML = `<p class="notice" role="alert">Die Startseite ließ sich nicht laden: ${esc(e.message)} Lade die Seite neu, um es noch einmal zu versuchen.</p>`;
      return;
    }
    /* Alle Module in einer Reihe über die volle Breite, bündig mit „Zu erledigen“ (Nutzer 04.12.2026: die zentrierten
       Kacheln und die zweite, wieder anders zentrierte Reihe der kompakten Module sahen nicht gut aus) – in der
       Reihenfolge des Servers, also der der Kopfleiste (Neubewertung 07.12.2026, F27; vorher erst die Kacheln mit Zahlen,
       dann die kompakten – der Platz eines Moduls wechselte mit seinen Zahlen). */
    ziel.innerHTML = `${erledigenHtml(d.zu_erledigen)}
      ${d.kacheln.length ? `<ul class="start-kacheln" data-anzahl="${d.kacheln.length}" aria-label="Module">${d.kacheln.map((k) => (k.zeilen.length ? kachelHtml(k) : kompaktHtml(k))).join("")}</ul>` : ""}
      <div class="start-listen">
        ${listeHtml("Zuletzt besucht", "start-zuletzt", d.zuletzt, ["Noch nichts besucht", "Was du öffnest, steht hier zum schnellen Wiederfinden."])}
        ${listeHtml("Neu und geändert", "start-neu", d.neu, ["Nichts Neues", "Hier steht, was zuletzt angelegt oder geändert wurde."])}
      </div>
      ${wikiHtml(d)}`;
    // Erst nach dem Zeichnen: Der Besuch zählt, wenn die Zahlen zu sehen waren. Scheitert es, bleibt der alte Punkt.
    try { await api("/api/start/besuch", { method: "POST", body: {} }); } catch (e) { /* beim nächsten Mal */ }
  }
  laden();
})();
