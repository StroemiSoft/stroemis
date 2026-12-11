/* Karte mit Thumbnail-Markern, Clustern, Alben und Bild-Details */
(function () {
  const { esc, api, toast, dialog, fmtDate, fmtCoord, CAT } = S;
  const me = STROEMIS.user;
  // Alben anlegen (Knopf, Ablegen von Dateien auf der Karte) ab Redakteur (Stufe Redakteur, 01.11.2026) – ein Mitglied
  // sieht Spots und Alben. Was es an einem Album darf, sagt der Server (can_edit; Verwaltung: alle Alben).
  const darfAnlegen = S.stufe("karte") >= S.STUFE.redakteur;

  const state = {
    map: null, cluster: null, photos: [], markers: new Map(), filter: "",
    album: null, lbIndex: 0, locateQueue: [], locating: null, tempMarker: null, meMarker: null,
    // Suche und Liste (Gerätetest 01.11.2026, B8): alben = zuletzt geladene Albenliste (null: beim nächsten Bedarf neu
    // laden), suche = Suchbegriff, standort = eigener Standort (L.LatLng) für „in der Nähe“, liste = Leiste zeigt die Liste.
    alben: null, suche: "", standort: null, liste: false,
  };

  const $ = (sel) => document.querySelector(sel);
  const panel = $("#panel"), panelTitle = $("#panel-title"), panelBody = $("#panel-body");
  const fileInput = $("#file-input");

  /* --- Karte ------------------------------------------------------------ */
  function initMap() {
    const c = STROEMIS.mapCenter.split(",").map(Number);
    state.map = L.map("map", { zoomControl: false }).setView(c, STROEMIS.mapZoom);
    /* Bedienelemente der Karte deutsch (Audit A14, 04.12.2026): Leaflet bringt „Zoom in“, „Zoom out“ und „Layers“ als
       Titel und Namen mit. Die Quellenangabe bleibt inhaltlich, wie sie ist – nur der Titel ihres Leaflet-Links ist
       übersetzt. Name und Tastaturhinweis der Karte selbst stehen in index.html (#map, #map-tasten). */
    L.control.zoom({ position: "bottomright", zoomInTitle: "Vergrößern", zoomOutTitle: "Verkleinern" }).addTo(state.map);
    const praefix = state.map.attributionControl && state.map.attributionControl.options.prefix;
    if (typeof praefix === "string") {
      state.map.attributionControl.setPrefix(praefix.replace('title="A JavaScript library for interactive maps"',
        'title="Eine JavaScript-Bibliothek für interaktive Karten"'));
    }
    /* Kacheln sind <img> ohne width und height – Leaflet setzt ihre Größe nur als Stil. Die Attribute dazu (Audit vom
       07.12.2026, A3), für jede Ebene an einer Stelle; am Bild ändert sich nichts, der Stil gilt weiter. */
    L.TileLayer.addInitHook(function () {
      this.on("tileloadstart", (e) => {
        const g = this.getTileSize();
        if (e.tile && e.tile.tagName === "IMG") { e.tile.width = g.x; e.tile.height = g.y; }
      });
    });
    const strasse = L.tileLayer(STROEMIS.tileUrl, { maxZoom: 19, attribution: STROEMIS.tileAttribution });
    /* Das Luftbild steht zuerst und ist die Startebene: Wer einen Spot sucht, erkennt darauf Stege,
       Slipstellen, Kiesbänke und Wehre – auf der Straßenkarte ist an dieser Stelle nur Blau. */
    const satellit = STROEMIS.satUrl
      ? L.tileLayer(STROEMIS.satUrl, { maxZoom: 19, attribution: STROEMIS.satAttribution })
      : null;
    /* Beschriftung über dem Luftbild: Ohne Straßen-, Orts- und Gewässernamen ist ein Luftbild
       zur Orientierung mühsam – man sieht die Kiesbank, weiß aber nicht, an welchem Fluss.
       Die Ebenen liegen in einer eigenen Schicht über den Kacheln (--z-karte-beschriftung in
       app.css, zwischen Kachel- und Markierungsebene), damit die Reihenfolge unabhängig davon
       stimmt, wann welche Ebene dazukommt. Sie gehören zum Luftbild und gehen mit ihm. */
    state.map.createPane("beschriftung");
    state.map.getPane("beschriftung").style.pointerEvents = "none";
    const beschriftung = L.layerGroup(
      (STROEMIS.satLabelsUrl || "").split(",").map((u) => u.trim()).filter(Boolean)
        .map((u) => L.tileLayer(u, { maxZoom: 19, pane: "beschriftung" })));

    const layers = {};
    if (satellit) layers["Satellit"] = satellit;
    layers["Karte"] = strasse;
    if (STROEMIS.topoUrl) {
      layers["Gelände (OpenTopoMap)"] = L.tileLayer(STROEMIS.topoUrl, { maxZoom: 17, attribution: STROEMIS.topoAttribution });
    }
    (satellit || strasse).addTo(state.map);
    const beschriftungFuehren = (ebene) => {
      if (ebene === satellit && beschriftung.getLayers().length) beschriftung.addTo(state.map);
      else state.map.removeLayer(beschriftung);
    };
    beschriftungFuehren(satellit || strasse);
    state.map.on("baselayerchange", (e) => beschriftungFuehren(e.layer));
    if (Object.keys(layers).length > 1) {
      const ebenen = L.control.layers(layers, null, { position: "bottomright" }).addTo(state.map);
      const knopf = ebenen.getContainer().querySelector(".leaflet-control-layers-toggle");
      if (knopf) { knopf.title = "Kartenebene wählen"; knopf.setAttribute("aria-label", "Kartenebene wählen"); }
      // Die aufgeklappte Liste der Ebenen ist eine Radiogruppe ohne Namen – sie heißt wie der Knopf.
      const liste = ebenen.getContainer().querySelector(".leaflet-control-layers-base");
      if (liste) { liste.setAttribute("role", "radiogroup"); liste.setAttribute("aria-label", "Kartenebene"); }
    }
    // Eigener Standort – im Gelände praktisch, um Bilder ohne Geotag direkt hier zu platzieren
    const LocateCtl = L.Control.extend({
      onAdd() {
        const div = L.DomUtil.create("div", "leaflet-bar");
        const a = L.DomUtil.create("a", "locate-me", div);
        a.href = "#"; a.title = "Meinen Standort anzeigen"; a.innerHTML = S.symbol("ortung"); a.setAttribute("role", "button");
        // Gezeichnetes Zeichen (DS-04; vorher „◎“ aus der Ersatzschrift); der Knopf heißt, was er tut (UI/UX vor dem Merge C3).
        a.setAttribute("aria-label", "Meinen Standort anzeigen");
        L.DomEvent.on(a, "click", (e) => {
          L.DomEvent.preventDefault(e);
          standortSuchen(true);
        });
        return div;
      },
    });
    new LocateCtl({ position: "bottomright" }).addTo(state.map);
    state.map.on("locationerror", ortungFehler);
    state.map.on("locationfound", (e) => {
      ortungEnde();
      state.standort = e.latlng;
      if (state.meMarker) state.map.removeLayer(state.meMarker);
      // Der eigene Standort in der Wasserfarbe aus app.css (--wasser, Farbrollen) statt einer festen Zahl (DS-07).
      const farbe = (n, sonst) => getComputedStyle(document.documentElement).getPropertyValue(n).trim() || sonst;
      state.meMarker = L.circleMarker(e.latlng, { radius: 7, color: farbe("--weiss", "#fff"), weight: 2, fillColor: farbe("--wasser", "#0069b4"),
        fillOpacity: .95 }).addTo(state.map);
      if (state.locating) onMapClick({ latlng: e.latlng });
      if (state.liste) listeZeichnen();          // „in der Nähe“ sortiert jetzt nach Entfernung
    });
    state.cluster = L.markerClusterGroup({
      maxClusterRadius: 72,
      showCoverageOnHover: false,
      spiderfyOnMaxZoom: true,
      zoomToBoundsOnClick: true,
      iconCreateFunction: clusterIcon,
    });
    // Enter zoomt heran (markercluster selbst); die Leertaste tut dasselbe wie an jedem Knopf (Audit A5) – sonst
    // geschah nichts. Die Gruppe macht aus „click“ mit einem Stapel als layer selbst „clusterclick“. Danach liegt der Fokus
    // auf der Karte wie nach Enter: Der Stapel ist dann nicht mehr da.
    state.cluster.on("clusterkeypress", (e) => {
      if (e.originalEvent.key !== " " && e.originalEvent.keyCode !== 32) return;
      e.originalEvent.preventDefault();
      state.cluster.fire("click", { layer: e.layer, propagatedFrom: e.layer, originalEvent: e.originalEvent });
      state.map.getContainer().focus();
    });
    state.map.addLayer(state.cluster);
    state.map.on("click", onMapClick);
    // Marken unter der offenen Leiste (BN2): neu messen, wenn sich die Karte bewegt oder Marken dazukommen.
    state.map.on("moveend zoomend layeradd", markenUnterLeiste);
    state.cluster.on("animationend", markenUnterLeiste);
    window.addEventListener("resize", markenUnterLeiste);
  }

  /* Leaflet macht das Symbol eines Stapels zum Knopf (tabindex 0, role="button"), setzt aber keine Attribute aus dem
     Symbol – sein Name stand nur im title der Zahl darin. Dieses DivIcon gibt dem Knopf selbst den Namen (Audit A5);
     Leaflet nimmt beim Neuzeichnen dasselbe Element wieder, darum bei jedem Aufruf. */
  const StapelSymbol = L.DivIcon.extend({
    createIcon(vorher) {
      const div = L.DivIcon.prototype.createIcon.call(this, vorher);
      div.setAttribute("aria-label", this.options.name);
      return div;
    },
  });

  function clusterIcon(cluster) {
    const kids = cluster.getAllChildMarkers();
    const n = kids.length;
    // „12 Bilder in 3 Alben – heranzoomen“; liegen alle auf einem Punkt, fächert ein Klick sie auf (spiderfy).
    const alben = new Set(kids.map((m) => m.options.photo.album_id)).size;
    const ort = kids[0].getLatLng();
    const tut = kids.every((m) => m.getLatLng().equals(ort)) ? "auffächern" : "heranzoomen";
    const name = `${S.plural(n, "Bild", "Bilder")} in ${S.plural(alben, "Album", "Alben")} – ${tut}`;
    // Ein festgelegtes Albumdeckblatt liegt obenauf – sonst zeigt der Stapel das, was der Zufall
    // der Reihenfolge gerade nach vorn spült. sort() ist stabil, die übrige Folge bleibt also.
    const geordnet = kids.slice().sort((x, y) => (y.options.photo.cover ? 1 : 0) - (x.options.photo.cover ? 1 : 0));
    // Adressen vom Server kommen escaped in die Attribute – nicht weil sie heute Böses
    // enthielten, sondern damit das nicht davon abhängt, wie der Server sie morgen baut.
    const thumbs = geordnet.slice(0, 3).map((m) => esc(m.options.photo.thumb));
    let html = '<div class="cm">';
    if (thumbs[2]) html += `<div class="stack s3" style="background-image:url('${thumbs[2]}')"></div>`;
    if (thumbs[1]) html += `<div class="stack s2" style="background-image:url('${thumbs[1]}')"></div>`;
    html += `<div class="stack s1" style="background-image:url('${thumbs[0]}')"></div>`;
    html += `<div class="count" title="${n} Bilder zusammengefasst">${n}</div></div>`;
    return new StapelSymbol({ className: "cluster-marker", html, iconSize: [71, 71], iconAnchor: [33, 33], name });
  }

  function photoMarker(p) {
    const icon = L.divIcon({
      className: "thumb-marker",
      html: `<div class="tm ${esc(p.category)}" style="background-image:url('${esc(p.thumb)}')" title="${esc(p.album_title)}">${p.kind === "video" ? '<span class="play" aria-hidden="true">▶</span>' : ""}</div>`,
      iconSize: [64, 64], iconAnchor: [32, 32],
    });
    const m = L.marker([p.lat, p.lon], { icon, photo: p, title: p.album_title });
    m.on("click", () => {
      if (state.locating) return;
      openAlbum(p.album_id, p.id, true);
    });
    return m;
  }

  async function loadMap() {
    // Scheitert der Abruf (Netz weg, Server neu gestartet), bleibt die Karte stehen, wie sie ist,
    // und sagt es. Vorher brach der Aufruf still ab – mitten in einer Kette, deren Rest damit
    // ebenfalls ausfiel, ohne dass irgendwo etwas zu sehen war.
    let d;
    try { d = await api("/api/map"); } catch (e) { return toast("Die Karte ließ sich nicht laden: " + e.message, true); }
    state.photos = d.photos;
    state.markers.clear();
    for (const p of state.photos) state.markers.set(p.id, photoMarker(p));
    // Die Karte wird nach jeder Änderung neu gelesen (Hochladen, Position, Löschen) – Suche und Liste mit ihr (B8, FT8).
    await albenAuffrischen();
    applyFilter();
    if (state.liste) listeZeichnen();
  }

  function applyFilter() {
    state.cluster.clearLayers();
    // Mit Suchbegriff nur die Bilder der passenden Alben (B8) – dieselbe Auswahl wie die Liste.
    const treffer = state.suche && state.alben ? new Set(passendeAlben(true).map((a) => a.id)) : null;
    const list = [];
    for (const [, m] of state.markers) {
      const p = m.options.photo;
      if ((!state.filter || p.category === state.filter) && (!treffer || treffer.has(p.album_id))) list.push(m);
    }
    state.cluster.addLayers(list);
    chipZahlen(treffer);
  }

  /* Zahlen an den Filtern (Plan Phase 2, F11): Jeder Chip nennt, wie viele Alben er auf der Karte zeigt – Alben mit
     mindestens einem Bild mit Position, bei einer Suche nur die Treffer. Gezählt wird aus den geladenen Daten bei jedem
     applyFilter, also nach jeder Änderung (Hochladen, Position, Löschen, Suche). Vorgelesen „Seiltechnik, 12 Alben auf
     der Karte“; der gewählte Filter trägt aria-pressed. Alben ohne Position zählt die Liste dazu („11 Alben · 10 auf
     der Karte · 1 ohne Position“, listeZeichnen). Die Namen der Arten kommen aus CAT – dieselben Wörter wie die Marke im
     Album (Plan Phase 5d, F7). Vor dem Namen einer Art steht ihr Farbpunkt (.chip-punkt, app.css): Die Farbe der Art ist
     Kennzeichen, nicht mehr Füllung des gewählten Filters (Neubewertung 07.12.2026, F16). */
  const chips = [...document.querySelectorAll(".chip")];
  const filterZeile = $("#karten-filter");          // ihre Zeile (Randhinweis: filterRand)
  chips.forEach((b) => {
    b.dataset.name = (b.dataset.cat && CAT[b.dataset.cat]) || b.textContent.trim();
    b.setAttribute("aria-pressed", String(b.classList.contains("active")));
  });
  function chipZahlen(treffer) {
    const alben = {};
    for (const p of state.photos) {
      if (treffer && !treffer.has(p.album_id)) continue;
      (alben[p.category] = alben[p.category] || new Set()).add(p.album_id);
      (alben[""] = alben[""] || new Set()).add(p.album_id);
    }
    chips.forEach((b) => {
      const n = (alben[b.dataset.cat] || new Set()).size;
      b.innerHTML = `${b.dataset.cat ? '<span class="chip-punkt" aria-hidden="true"></span>' : ""}${esc(b.dataset.name)}<span class="nur-vorlesen">,</span> <span class="chip-zahl">${n}</span><span class="nur-vorlesen"> ${n === 1 ? "Album" : "Alben"} auf der Karte</span>`;
    });
    requestAnimationFrame(filterRand);    // nach dem Zeichnen messen, nicht mitten darin
  }

  /* Am Telefon rollen die Filter in EINER Zeile seitlich (Plan Phase 5c, F42; app.css .karten-filter): Wie bei den Reitern
     der Materialablage zeigt ein ausgeblendeter Rand, dass in diese Richtung noch ein Filter kommt. Breiter passt alles,
     dann trägt die Zeile keine der beiden Klassen. Gemessen wird nach dem Zeichnen der Zahlen, beim Rollen und wenn
     sich die Breite ändert (Drehen, Schriftgröße) – der gemeinsame Baustein S.rollrand (common.js, app.css .rollrand). */
  function filterRand() {
    if (filterZeile) S.rollrand(filterZeile);
  }
  filterRand();

  chips.forEach((b) => b.addEventListener("click", () => {
    chips.forEach((x) => { x.classList.remove("active"); x.setAttribute("aria-pressed", "false"); });
    b.classList.add("active");
    b.setAttribute("aria-pressed", "true");
    state.filter = b.dataset.cat;
    applyFilter();
    if (state.liste) listeZeichnen();
  }));

  function fitAlbum(album) {
    const pts = album.photos.filter((p) => p.lat != null).map((p) => [p.lat, p.lon]);
    if (!pts.length) return toast("Dieses Album hat noch keine Bilder mit Position.", true);
    if (pts.length === 1) state.map.setView(pts[0], Math.max(state.map.getZoom(), 17));
    else state.map.fitBounds(L.latLngBounds(pts), { padding: [60, 60], maxZoom: 18 });
  }

  /* --- Seitenleiste ------------------------------------------------------ */
  /* Ansage und Fokus (Critique F45, Plan Phase 5b): Die Leiste war als Ganzes Live-Region – Vorlesehilfen lasen beim Öffnen
     eines Albums oder der Liste alles vor. Jetzt sagt #panel-ansage (index.html) nur einen kurzen Satz, und der Fokus
     springt auf die Überschrift, sobald die Leiste etwas Neues zeigt (inhalt.schluessel: „liste“ oder „album:<id>“).
     Dasselbe Album neu gezeichnet (nach dem Speichern, nach der Großansicht) sagt nichts an; verschwand dabei das
     Element mit dem Fokus, geht er auf die Überschrift. inhalt.fokus = false: Fokus bleibt (Tippen im Suchfeld),
     inhalt.ansage = false: kein Satz (Aufruf der Seite mit #album=). Beim Schließen bekommt das Element den Fokus zurück,
     von dem aus die Leiste geöffnet wurde (Marker, „Alben“, Suchfeld) – ist es weg, die Karte bzw. „Alben“. */
  const panelAnsage = $("#panel-ansage");
  let panelInhalt = "", panelAusloeser = null, ansageTakt;
  /* Zugeklappt ist die Leiste für Tastatur und Vorlesehilfe nicht da (Neubewertung 07.12.2026, B2): Vorher war sie nur
     aus dem Bild geschoben – der letzte Tab-Stopp der frischen Seite war ihr unsichtbares „Schließen“, der Browser holte
     es ins Bild und der Kartenrahmen rollte 420 px zur Seite; nach dem Schließen eines Albums standen dessen Knöpfe
     und Links weiter in der Tab-Folge. Jetzt trägt sie zugeklappt inert und aria-hidden (so steht sie schon in
     index.html) und ist unsichtbar (app.css: visibility). Jede Stelle, die die Leiste auf- oder zuklappt, geht hier durch. */
  function panelAuf(an) {
    panel.classList.toggle("open", an);
    panel.inert = !an;
    if (an) panel.removeAttribute("aria-hidden"); else panel.setAttribute("aria-hidden", "true");
    markenUnterLeiste();
  }
  /* Marken unter der offenen Leiste (Neubewertung 07.12.2026, BN2): Bilder und Stapel, deren Mitte die Leiste verdeckt,
     blieben fokussierbar – rückwärts und vom Seitenanfang landete der Fokus auf einer Marke, die man nicht sieht. Solange
     die Leiste offen ist, sind sie inert; gemessen wird die Lage der Leiste ohne ihre Verschiebung (offset…, der Übergang
     läuft beim Öffnen noch), nach dem Zeichnen und neu bei jeder Bewegung der Karte. */
  let markenTakt = 0;
  function markenUnterLeiste() {
    cancelAnimationFrame(markenTakt);
    markenTakt = requestAnimationFrame(() => {
      const auf = panel.classList.contains("open");
      const schale = panel.offsetParent ? panel.offsetParent.getBoundingClientRect() : { left: 0, top: 0 };
      const links = schale.left + panel.offsetLeft, oben = schale.top + panel.offsetTop;
      document.querySelectorAll("#map .leaflet-marker-icon").forEach((el) => {
        const q = el.getBoundingClientRect();
        const x = q.left + q.width / 2 - links, y = q.top + q.height / 2 - oben;
        el.inert = auf && x >= 0 && x <= panel.offsetWidth && y >= 0 && y <= panel.offsetHeight;
      });
    });
  }
  const fokusSichtbar = (el) => !!(el && el.isConnected && el.getClientRects().length && !el.closest("[inert]"));
  function ansagen(satz) {
    // Erst leeren, dann setzen: Derselbe Satz noch einmal (zweimal dasselbe Album) wird sonst nicht wieder angesagt.
    panelAnsage.textContent = "";
    clearTimeout(ansageTakt);
    ansageTakt = setTimeout(() => { panelAnsage.textContent = satz; }, 60);
  }
  /* thema: Anleitung in der Strömipedia als „i“ am Titel der Leiste (Nachtrag vom 01.11.2026, S.anleitung; seit dem
     02.11.2026 „i“ statt Textlink; nur, wenn das Konto die Seite lesen darf) – die Liste der Alben führt zum Artikel „Ankerplätze“, ein Album zu „Alben“. Die
     Karte selbst hat keinen Seitenkopf: In der Werkzeugleiste ist am Telefon kein Platz, und „Alben“ ist ein Tipp. */
  function openPanel(title, html, liste, thema, inhalt) {
    const neu = !panel.classList.contains("open") || inhalt.schluessel !== panelInhalt;
    const aktiv = document.activeElement;
    const fokusDrin = panel.contains(aktiv);
    if (neu && !fokusDrin) panelAusloeser = aktiv && aktiv !== document.body ? aktiv : null;
    panelTitle.textContent = title;
    const link = thema ? S.anleitung.kopf(thema) : "";
    if (link) panelTitle.insertAdjacentHTML("beforeend", link);
    panelBody.innerHTML = html;
    // Fuß mit den Kontaktadressen (_fuss.html): Unter der Vollbild-Karte hätte er keinen Platz – er stünde außerhalb des
    // Bilds oder läge über der Karte. Er kommt ans Ende des Panels, wo man ohnehin liest (Alben, Album).
    const fuss = document.querySelector("body > .seitenfuss");
    if (fuss) { const kopie = fuss.cloneNode(true); kopie.classList.add("im-panel"); panelBody.append(kopie); }
    panelAuf(true);
    state.liste = !!liste;
    listeKnopf.setAttribute("aria-expanded", String(state.liste));
    S.titel(title, "karte");          // Reiter des Browsers: „Album … – Ankerplätze – strömis.de“ (V2)
    panelInhalt = inhalt.schluessel;
    if (neu && inhalt.ansage !== false) ansagen(inhalt.satz);
    if (neu ? inhalt.fokus !== false : fokusDrin && !panel.contains(document.activeElement)) panelTitle.focus({ preventScroll: true });
  }
  function closePanel() {
    const zurueck = panel.contains(document.activeElement) || S.fokusFrei();
    const ausloeser = panelAusloeser;
    panelAusloeser = null;
    panelInhalt = "";
    clearTimeout(ansageTakt);
    panelAnsage.textContent = "";     // kein veralteter Satz, den die Vorlesehilfe beim Lesen der Seite noch fände
    panelAuf(false);
    S.titel([], "karte");
    state.album = null;
    state.liste = false;
    listeKnopf.setAttribute("aria-expanded", "false");
    if (location.hash.startsWith("#album=")) history.replaceState(null, "", location.pathname);
    if (zurueck) {
      const ziel = fokusSichtbar(ausloeser) ? ausloeser
        : ausloeser && ausloeser.closest && ausloeser.closest("#map") ? state.map.getContainer() : listeKnopf;
      ziel.focus({ preventScroll: true });
    }
  }
  $("#panel-close").addEventListener("click", closePanel);
  // Zurück (UI/UX vor dem Merge, A1) und Esc (UI/UX-Audit AP-18 – Esc schloss nur die Großansicht) schließen die
  // Seitenleiste (Alben, Album) wie „✕“ – S.schublade; inert und Fokus regeln panelAuf und closePanel selbst.
  S.schublade(panel, { schliessen: closePanel, gilt: () => true, inert: false, fokus: false });

  /* --- Suche und Liste „in der Nähe“ (Gerätetest 01.11.2026, B8) ----------------------------------------------------
     Ein bestimmtes Objekt fand man am Telefon nur durch Zoomen und Tippen. Das Suchfeld über der Karte sucht in den
     Angaben der Alben (Titel, Beschreibung, Gliederung des Ansprechpartners – einen eigenen Ort hat ein Album nicht,
     er steht meist im Titel oder in der Beschreibung); die Karte zeigt dann nur die Bilder der Treffer. „Alben“ schaltet
     die Liste auf und zu: mit bekanntem Standort nach Entfernung sortiert, sonst alphabetisch mit dem Angebot, den
     Standort zu verwenden. Alle Alben bleiben in der Liste – kein seitenweises Laden. */
  const listeKnopf = $("#btn-albums"), sucheFeld = $("#alben-suche");
  // Groß/klein, Akzente und ß spielen beim Suchen keine Rolle („Muhle“ findet „Mühle“, „strasse“ findet „Straße“).
  const grund = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ß/g, "ss");
  const nachName = (x, y) => String(x.title).localeCompare(String(y.title), "de", { sensitivity: "base", numeric: true });

  // alleArten: ohne den gewählten Filter (Zahlen an den Chips zählen je Art).
  function passendeAlben(alleArten) {
    const woerter = grund(state.suche).split(/\s+/).filter(Boolean);
    return (state.alben || []).filter((a) => {
      if (state.filter && !alleArten && a.category !== state.filter) return false;
      const text = grund([a.title, a.description, a.contact_org].join(" "));
      return woerter.every((w) => text.includes(w));
    });
  }

  async function albenLaden() {
    try { state.alben = (await api("/api/albums")).albums; }
    catch (e) { toast("Die Alben ließen sich nicht laden: " + e.message, true); return false; }
    return true;
  }
  // Nach einer Änderung: Mit Suche oder offener Liste gleich neu laden, sonst erst beim nächsten Bedarf.
  async function albenAuffrischen() {
    if (state.suche || state.liste) await albenLaden();
    else state.alben = null;
  }

  listeKnopf.addEventListener("click", () => {
    // Zweiter Tipp auf „Alben“ bei offener Liste: zurück zur Karte.
    if (state.liste && panel.classList.contains("open")) closePanel();
    else showAlbums();
  });
  // opts: fokus/ansage wie bei openPanel (inhalt).
  const LISTE = (opts) => Object.assign({ schluessel: "liste", satz: "Liste der Alben" }, opts);
  async function showAlbums(opts = {}) {
    if (!(await albenLaden())) return;
    state.album = null;
    if (location.hash.startsWith("#album=")) history.replaceState(null, "", location.pathname);
    if (!state.alben.length) {
      return openPanel("Alben", `<div class="leerzustand"><strong>Noch keine Alben</strong>${darfAnlegen
        ? "Lege ein Album an und lade Bilder hoch – Bilder mit Geotag erscheinen sofort auf der Karte."
        : "Sobald jemand ein Album anlegt, steht es hier."}</div>`, true, "uebersicht", LISTE(opts));
    }
    // Die Zahl der Treffer ist beim Suchen die einzige Ansage (role=status); die Liste selbst wird nicht vorgelesen.
    openPanel("Alben", `<p class="help alben-sortierung" id="al-sortierung"></p>
      <p class="meta" id="al-zahl" role="status"></p>
      <ul class="album-list" id="al-liste"></ul>`, true, "uebersicht", LISTE(opts));
    listeZeichnen();
    // Hat der Browser den Standort schon freigegeben, sortiert die Liste gleich nach Entfernung – ohne Rückfrage.
    if (!state.standort && (await ortungsRecht()) === "granted") standortSuchen(false);
  }

  function listeZeichnen() {
    const ziel = $("#al-liste");
    if (!state.liste || !ziel) return;
    const treffer = passendeAlben();
    const ort = state.standort;
    const zeilen = treffer.map((a) => ({ a, m: ort && a.lat != null ? ort.distanceTo([a.lat, a.lon]) : null }));
    // Mit Standort: nächstes zuerst, Alben ohne Position am Ende; ohne: nach dem Namen.
    zeilen.sort((x, y) => (ort ? (x.m == null) - (y.m == null) || (x.m || 0) - (y.m || 0) : 0) || nachName(x.a, y.a));
    $("#al-sortierung").innerHTML = ort ? "In der Nähe: nach Entfernung zu deinem Standort sortiert."
      : ortungLaeuft ? "Dein Standort wird ermittelt …"
      : 'Ohne deinen Standort alphabetisch sortiert. <button type="button" class="lnk" id="al-standort">Standort verwenden</button>';
    const knopf = $("#al-standort");
    if (knopf) knopf.onclick = () => standortSuchen(false);
    const gesamt = state.alben.length;
    // Die Liste zählt auch Alben ohne Position, die Filter über der Karte nicht – die Zeile sagt, wie beides zusammenpasst
    // („11 Alben · 10 auf der Karte · 1 ohne Position“; Plan Phase 5d, F7).
    const ohnePos = treffer.filter((a) => a.lat == null).length;
    $("#al-zahl").textContent = (treffer.length === gesamt ? S.plural(gesamt, "Album", "Alben")
      : `${treffer.length} von ${S.plural(gesamt, "Album", "Alben")}${state.suche ? ` für „${state.suche}“` : ""}`)
      + (ohnePos ? ` · ${treffer.length - ohnePos} auf der Karte · ${ohnePos} ohne Position` : "");
    ziel.innerHTML = zeilen.length ? zeilen.map(({ a, m }) => `
      <li><button type="button" class="album-wahl" data-id="${a.id}">
        ${a.cover ? `<img src="${esc(a.cover)}" alt="" width="56" height="56">` : '<span class="noimg"></span>'}
        <span class="album-text">
          <span class="t">${esc(a.title)}</span>
          <span class="small"><span class="cat ${esc(a.category)}">${CAT[a.category] || esc(a.category)}</span>
            ${S.plural(a.photo_count, "Bild", "Bilder")}${a.unlocated_count ? ` <span class="badge" title="Bilder ohne Position">${a.unlocated_count} ohne Position</span>` : ""}</span>
          <span class="meta">${m != null ? `${abstandText(m)} entfernt · ` : a.lat == null ? "noch nicht auf der Karte · " : ""}${esc(a.owner_name || "")}${a.contact_name ? " · Ansprechpartner: " + esc(a.contact_name) : ""}</span>
        </span>
      </button></li>`).join("")
      : `<li class="leerzustand"><strong>Kein Album passt${state.suche ? ` zu „${esc(state.suche)}“` : ""}</strong>Ändere den Suchbegriff${state.filter ? " oder wähle oben „Alle“" : ""}.</li>`;
    ziel.querySelectorAll(".album-wahl").forEach((b) => b.addEventListener("click", () => openAlbum(+b.dataset.id)));
  }

  let sucheTakt;
  async function suchen() {
    state.suche = sucheFeld.value.trim();
    if (!state.alben && !(await albenLaden())) return;
    applyFilter();
    if (state.liste) listeZeichnen();
    else if (state.suche) showAlbums({ fokus: false });   // die Treffer stehen in der Liste; der Fokus bleibt im Feld
  }
  sucheFeld.addEventListener("input", () => { clearTimeout(sucheTakt); sucheTakt = setTimeout(suchen, 200); });
  // Enter: ein Treffer öffnet sein Album und zeigt es auf der Karte; mehrere rückt die Karte ins Bild.
  $("#karten-suche").addEventListener("submit", async (e) => {
    e.preventDefault();
    clearTimeout(sucheTakt);
    await suchen();
    const treffer = state.suche ? passendeAlben() : [];
    const orte = treffer.filter((a) => a.lat != null).map((a) => [a.lat, a.lon]);
    if (treffer.length === 1) {
      sucheFeld.blur();                            // Tastatur zu, das Album ist zu sehen
      await openAlbum(treffer[0].id);
      if (orte.length) state.map.setView(orte[0], Math.max(state.map.getZoom(), 15));
    } else if (orte.length) {
      state.map.fitBounds(L.latLngBounds(orte), { padding: [60, 60], maxZoom: 15 });
    }
  });

  /* --- Eigener Standort (Gerätetest 01.11.2026, FT2) ------------------------------------------------------------------
     Die Meldung kommt erst mit der Antwort der Ortung und sagt, woran es liegt: verweigert, Zeitüberschreitung (draußen
     braucht GPS einen Moment – 20 s statt der 10 s von Leaflet), nicht verfügbar. Ist der Standort für die Seite schon
     blockiert, sagt es ein Hinweis sofort, statt dass nichts geschieht. Kommt gar keine Antwort (der Browser fragt
     nicht nach, weil er die Rückfrage still unterdrückt), meldet sich die Seite nach einer Weile selbst. */
  const ORTUNG_MS = 20000;
  let ortungLaeuft = false, ortungWache = null;
  const BLOCKIERT = "Der Standort ist für diese Seite blockiert – erlaube ihn in den Einstellungen des Browsers (Website-Einstellungen → Standort).";
  async function ortungsRecht() {
    try { return (await navigator.permissions.query({ name: "geolocation" })).state; } catch (e) { return ""; }
  }
  function ortungEnde() {
    ortungLaeuft = false;
    clearTimeout(ortungWache);
    const k = document.querySelector(".locate-me");
    if (k) { k.classList.remove("sucht"); k.removeAttribute("aria-busy"); }
  }
  async function standortSuchen(hinfahren) {
    if (!navigator.geolocation) return toast("Dieser Browser gibt keinen Standort heraus.", true);
    if ((await ortungsRecht()) === "denied") return toast(BLOCKIERT, true);
    ortungLaeuft = true;
    const k = document.querySelector(".locate-me");
    if (k) { k.classList.add("sucht"); k.setAttribute("aria-busy", "true"); }
    if (state.liste) listeZeichnen();
    clearTimeout(ortungWache);
    ortungWache = setTimeout(() => {
      if (!ortungLaeuft) return;
      ortungEnde();
      if (state.liste) listeZeichnen();
      toast("Keine Antwort zum Standort – hat der Browser die Freigabe blockiert? Sieh in den Website-Einstellungen nach.", true);
    }, ORTUNG_MS + 10000);
    state.map.locate({ setView: hinfahren, maxZoom: 17, enableHighAccuracy: true, timeout: ORTUNG_MS, maximumAge: 60000 });
  }
  function ortungFehler(e) {
    const lief = ortungLaeuft;
    ortungEnde();
    if (state.liste) listeZeichnen();
    if (!lief) return;                           // schon gemeldet (keine Antwort) – kein zweiter Hinweis
    toast(e.code === 1 ? "Standort nicht freigegeben. Du kannst ihn in den Einstellungen des Browsers für diese Seite erlauben."
      : e.code === 3 ? "Kein Standort nach 20 Sekunden – draußen braucht GPS manchmal einen Moment. Versuch es gleich noch einmal."
      : e.code === 2 ? "Standort gerade nicht verfügbar – ist die Ortung am Gerät eingeschaltet?"
      : "Dieser Browser gibt keinen Standort heraus.", true);
  }

  // opts: fokus/ansage wie bei openPanel (inhalt).
  async function openAlbum(id, highlightId, openBig, opts = {}) {
    let d;
    try { d = await api(`/api/albums/${id}`); } catch (e) { return toast(e.message, true); }
    const a = d.album;
    state.album = a;
    history.replaceState(null, "", `#album=${a.id}`);
    const contact = [];
    if (a.contact_name) contact.push(["Name", esc(a.contact_name)]);
    if (a.contact_org) contact.push(["Gliederung", esc(a.contact_org)]);
    if (a.contact_phone) contact.push(["Telefon", `<a href="tel:${esc(a.contact_phone.replace(/\s+/g, ""))}">${esc(a.contact_phone)}</a>`]);
    if (a.contact_email) contact.push(["E-Mail", `<a href="mailto:${esc(a.contact_email)}">${esc(a.contact_email)}</a>`]);
    if (a.contact_notes) contact.push(["Hinweise", esc(a.contact_notes)]);

    openPanel(a.title, `
      <div class="btn-row">
        <span class="cat ${esc(a.category)}">${CAT[a.category] || esc(a.category)}</span>
        ${a.photos.some((p) => p.lat != null) ? '<button class="btn secondary small" id="a-fit">Auf Karte zeigen</button>' : ""}
        ${a.can_edit ? '<button class="btn secondary small" id="a-edit">Bearbeiten</button>' : ""}
      </div>
      ${a.lat == null ? `<p class="help">${a.can_edit
        ? "Noch nicht auf der Karte – lade ein Bild mit Standort (GPS) hoch oder setze die Position eines Bildes mit „Auf Karte platzieren“."
        : "Noch nicht auf der Karte – das Album hat noch kein Bild mit Position."}</p>` : ""}
      ${a.description ? `<h3>Beschreibung</h3><div class="text-zeilen">${esc(a.description)}</div>` : ""}
      <h3>Ansprechpartner</h3>
      ${contact.length ? `<dl class="contact">${contact.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")}</dl>`
                       : `<div class="muted small">Kein Ansprechpartner eingetragen.${a.can_edit ? " Über „Bearbeiten“ nachtragen." : ""}</div>`}
      <h3>Bilder (${a.photos.length})${a.unlocated_count ? ` <span class="badge">${a.unlocated_count} ohne Position</span>` : ""}</h3>
      ${a.can_edit ? `<div class="btn-row"><button class="btn secondary small" id="a-upload">Bilder / Videos hochladen</button>
        ${a.unlocated_count ? '<button class="btn secondary small" id="a-locate">Bilder ohne Position lokalisieren</button>' : ""}</div>` : ""}
      ${a.photos.length ? `<div class="photo-grid">${a.photos.map((p, i) => `
        <button data-i="${i}" ${p.id === highlightId ? 'class="hi"' : ""} title="${esc(bildName(p, i, a.photos.length))}">
          <img src="${esc(p.thumb)}" alt="${esc(bildAlt(p, i, a.photos.length))}" width="256" height="256" loading="lazy">
          ${p.kind === "video" ? '<span class="play" aria-hidden="true">▶</span>' : ""}
          ${p.lat == null ? '<span class="badge nogeo" title="Keine Position">ohne Ort</span>' : ""}
          ${p.title ? `<span class="cap">${esc(p.title)}</span>` : ""}
        </button>`).join("")}</div>`
        : `<div class="leerzustand"><strong>Noch keine Bilder</strong>${a.can_edit ? "Lade Bilder hoch – Geotags werden automatisch ausgelesen." : ""}</div>`}
      <div class="meta abgesetzt">Angelegt von ${esc(a.owner_name || "")}${a.owner_gliederung ? " (" + esc(a.owner_gliederung) + ")" : ""}, zuletzt geändert ${fmtDate(a.updated_at, true)}</div>
    `, false, "album", Object.assign({ schluessel: `album:${a.id}`, satz: `Album „${a.title}“ geöffnet` }, opts));
    panelBody.querySelectorAll(".photo-grid button").forEach((b) => b.addEventListener("click", () => openLightbox(+b.dataset.i)));
    const hi = panelBody.querySelector(".photo-grid .hi");
    if (hi) hi.scrollIntoView({ block: "center" });
    if (openBig && highlightId) { const idx = a.photos.findIndex((p) => p.id === highlightId); if (idx >= 0) openLightbox(idx); }
    const fit = $("#a-fit"); if (fit) fit.onclick = () => fitAlbum(a);
    const ed = $("#a-edit"); if (ed) ed.onclick = () => albumDialog(a);
    const up = $("#a-upload"); if (up) up.onclick = () => { fileInput.value = ""; fileInput.click(); };
    const lo = $("#a-locate"); if (lo) lo.onclick = () => startLocate(a.photos.filter((p) => p.lat == null));
  }

  /* Album löschen: selten und endgültig – deshalb nicht mehr als eigener Knopf im Panel, sondern links außen im Dialog
     „Album bearbeiten“ (UI/UX vor dem Merge C7; Knopfsprache „seltene Funktionen in Dialog oder Untermenü“). */
  async function albumLoeschen(a, dlg) {
    const n = (a.photos || []).length;
    // Rückfrage nach dem Muster (S.confirm, UI/UX-Audit LS-07): Frage im Titel, die Folge als Satz – ohne Bilder keiner.
    if (!(await S.confirm({ was: `Album „${a.title}“`,
                            folge: n ? `${n === 1 ? "Sein Bild wird" : `Alle ${n} Bilder werden`} mitgelöscht.` : "" }))) return;
    try {
      await api(`/api/albums/${a.id}`, { method: "DELETE" });
      if (dlg) dlg.close();
      toast("Album gelöscht");
      // Danach steht die frisch geladene Liste da – ohne das gelöschte Album (Gerätetest 01.11.2026, FT8).
      state.alben = null;
      await showAlbums();
      loadMap();
    } catch (e) { toast(e.message, true); }
  }

  /* --- Album anlegen / bearbeiten --------------------------------------- */
  function albumDialog(a) {
    a = a || { category: "seil" };
    const isNew = !a.id;
    // Wer es sieht: alle Konten mit Stufe in den Ankerplätzen (karte_required) – nicht jedes angemeldete Konto
    // (Nachtrag vom 01.11.2026; neue Konten starten seit dem 18.10.2026 ohne Zugriff).
    dialog(`<h2>${isNew ? "Album anlegen" : "Album bearbeiten"}${S.info("Album", `Ein Album ist ein Übungsobjekt oder ein Übungsgewässer.${S.anleitung.mehrDazu(isNew ? "album_neu" : "album_bearbeiten")}`)}</h2>
      <p class="help">Alle mit Zugang zu den Ankerplätzen können es sehen.</p>
      <label for="al-title">Titel (Pflicht)</label><input type="text" id="al-title" value="${esc(a.title)}" placeholder="z. B. Wehr Musterstadt, Brücke B12" data-kurz="z. B. Wehr Musterstadt|z. B. Wehr" required>
      <label for="al-cat">Art</label>
      <select id="al-cat">
        <option value="seil" ${a.category === "seil" ? "selected" : ""}>Übungsobjekt Seiltechnik</option>
        <option value="wasser" ${a.category === "wasser" ? "selected" : ""}>Übungsgewässer Strömungsrettung</option>
        <option value="sonstiges" ${a.category === "sonstiges" ? "selected" : ""}>Sonstiges</option>
      </select>
      <label for="al-desc">Allgemeine Infos</label>
      <textarea id="al-desc" placeholder="Zufahrt, Parken, Besonderheiten, Genehmigungen, Gefahren …">${esc(a.description)}</textarea>
      <h3 class="abgesetzt">Ansprechpartner für das Objekt</h3>
      <div class="field-row">
        <div><label for="al-cname">Name</label><input type="text" id="al-cname" value="${esc(a.contact_name)}"></div>
        <div><label for="al-corg">Gliederung / Organisation</label><input type="text" id="al-corg" value="${esc(a.contact_org)}"></div>
        <div><label for="al-cphone">Telefon</label><input type="tel" id="al-cphone" value="${esc(a.contact_phone)}"></div>
        <div><label for="al-cemail">E-Mail</label><input type="email" id="al-cemail" value="${esc(a.contact_email)}"></div>
      </div>
      <label for="al-cnotes">Hinweise zur Kontaktaufnahme</label>
      <textarea id="al-cnotes" style="min-height:60px" placeholder="z. B. Übungen bitte 2 Wochen vorher anmelden">${esc(a.contact_notes)}</textarea>
      ${isNew ? '<label class="inline abgesetzt"><input type="checkbox" id="al-upload" checked> Danach direkt Bilder hochladen</label>' : ""}
      <div class="dlg-actions">${!isNew && a.can_edit ? '<button class="btn secondary dlg-neben" id="al-del" type="button">Album löschen</button>' : ""}<button class="btn secondary" data-close type="button">Abbrechen</button><button class="btn" id="al-save" type="button">${isNew ? "Album anlegen" : "Speichern"}</button></div>`,
      (dlg, body) => {
        const weg = body.querySelector("#al-del");
        if (weg) weg.onclick = () => albumLoeschen(a, dlg);
        body.querySelector("#al-save").onclick = async (ev) => {
          const knopf = ev.currentTarget;
          if (knopf.disabled) return;          // zweiter Klick, während die Anfrage läuft
          const titel = body.querySelector("#al-title");
          if (!titel.value.trim()) return S.feldFehler(titel, "Bitte einen Titel für das Album angeben.");
          knopf.disabled = true;
          const d = {
            title: body.querySelector("#al-title").value, category: body.querySelector("#al-cat").value,
            description: body.querySelector("#al-desc").value, contact_name: body.querySelector("#al-cname").value,
            contact_org: body.querySelector("#al-corg").value, contact_phone: body.querySelector("#al-cphone").value,
            contact_email: body.querySelector("#al-cemail").value, contact_notes: body.querySelector("#al-cnotes").value,
          };
          try {
            const r = isNew ? await api("/api/albums", { method: "POST", body: d })
                            : await api(`/api/albums/${a.id}`, { method: "PUT", body: d });
            const wantUpload = isNew && body.querySelector("#al-upload").checked;
            dlg.close();
            toast(isNew ? "Album angelegt" : "Gespeichert");
            // Neu lesen statt nur die Alben: Eine andere Art (Seiltechnik/Gewässer) ändert Filter und Zahlen an den Chips.
            await loadMap();
            await openAlbum(r.album.id);
            if (wantUpload) {
              fileInput.value = "";
              // iOS öffnet den Dateidialog nur direkt aus einer Berührung – nach den Wartezeiten
              // hier ist die Geste verbraucht. Dann zeigt ein Hinweis auf den Knopf – im Leerzustand der Leiste direkt
              // darunter statt als Meldung, die genau auf dem Knopf lag (UI/UX-Audit, AP-06).
              if (window.matchMedia("(pointer: coarse)").matches) {
                const up = $("#a-upload");
                if (up) up.focus({ preventScroll: true });
                const leer = panelBody.querySelector(".leerzustand");
                if (leer) leer.innerHTML = "<strong>Noch keine Bilder</strong>Jetzt über „Bilder / Videos hochladen“ Bilder hinzufügen – Geotags werden automatisch ausgelesen.";
              } else fileInput.click();
            }
          } catch (e) { S.fehlschlag(knopf, e, body); }
          finally { knopf.disabled = false; }
        };
      });
  }
  const neuesAlbum = $("#btn-new-album");          // nur ab Redakteur (index.html)
  if (neuesAlbum) neuesAlbum.addEventListener("click", () => albumDialog());

  /* --- Upload ------------------------------------------------------------ */
  fileInput.addEventListener("change", () => {
    if (!state.album || !fileInput.files.length) return;
    uploadFiles(state.album.id, Array.from(fileInput.files));
  });

  /* Standbild aus einem Video ziehen (Canvas) – dient als Vorschau auf Karte und im Album */
  function posterFor(file) {
    return new Promise((resolve) => {
      const v = document.createElement("video");
      const url = URL.createObjectURL(file);
      let done = false;
      const finish = (blob) => { if (done) return; done = true; URL.revokeObjectURL(url); resolve(blob); };
      v.muted = true; v.playsInline = true; v.preload = "auto";
      v.onloadeddata = () => { try { v.currentTime = Math.min(1, (v.duration || 2) / 2); } catch (e) { finish(null); } };
      v.onseeked = () => {
        try {
          const c = document.createElement("canvas");
          const scale = Math.min(1, 1600 / Math.max(v.videoWidth, 1));
          c.width = Math.round(v.videoWidth * scale); c.height = Math.round(v.videoHeight * scale);
          c.getContext("2d").drawImage(v, 0, 0, c.width, c.height);
          c.toBlob((b) => finish(b), "image/jpeg", 0.85);
        } catch (e) { finish(null); }
      };
      v.onerror = () => finish(null);
      setTimeout(() => finish(null), 10000);
      v.src = url;
    });
  }
  const isVideo = (f) => /^video\//.test(f.type) || /\.(mp4|m4v|mov|webm)$/i.test(f.name);
  // „bis 0 GB“ half niemandem: unter einem Gigabyte in Megabyte, sonst mit einer Stelle.
  const groesse = (mb) => (mb >= 1024 ? `${(mb / 1024).toFixed(mb % 1024 ? 1 : 0).replace(".", ",")} GB` : `${mb} MB`);

  /* albumId: Ziel eines gewöhnlichen Hochladens. neu: {title, category} – dann entsteht aus den
     Dateien ein neues Album (Einwurf von der Karte), und der Server sagt dazu, ob in der Nähe
     schon eines liegt. */
  async function uploadFiles(albumId, files, neu) {
    // Erst das Fenster zeigen, dann die Standbilder ziehen: bei mehreren Videos dauert das
    // spürbar lange, und ohne Rückmeldung sähe die Seite so lange aus wie eingefroren.
    const dlg = dialog(`<h2>${neu ? `Neues Album „${esc(neu.title)}“` : "Dateien hochladen"}</h2>
      <p id="up-step">${files.length} ${files.length === 1 ? "Datei" : "Dateien"} werden vorbereitet …</p>
      <progress id="up-prog" max="100" value="0"></progress>
      <ul class="upload-list">${files.map((f) => `<li><span>${esc(f.name)}</span><span class="muted">${(f.size / 1048576).toFixed(1)} MB</span></li>`).join("")}</ul>
      <div class="help">Bilder und Videos (MP4, MOV, WebM) bis ${groesse(STROEMIS.maxUploadMb)} je Hochladevorgang. Geotags aus den EXIF-Daten werden automatisch ausgelesen. Bilder ohne Position kannst du gleich im Anschluss auf der Karte setzen.</div>
      <div class="dlg-actions"><button class="btn secondary" id="up-abbruch" type="button">Abbrechen</button></div>`);
    const prog = dlg.querySelector("#up-prog");
    // Escape darf den Dialog nicht wegdrücken: Der Upload liefe unsichtbar weiter und schlösse am
    // Ende, was inzwischen im selben Dialog geöffnet wurde. Abbrechen heißt abbrechen.
    const festhalten = (e) => e.preventDefault();
    dlg.addEventListener("cancel", festhalten);
    let xhr = null, abgebrochen = false;
    const loslassen = () => { dlg.removeEventListener("cancel", festhalten); if (dlg.querySelector("#up-prog") === prog) dlg.close(); };
    dlg.querySelector("#up-abbruch").onclick = () => { abgebrochen = true; if (xhr) xhr.abort(); else loslassen(); };
    const step = dlg.querySelector("#up-step");
    const videos = files.filter(isVideo).length;
    const posters = [];
    let done = 0;
    for (const f of files) {
      if (isVideo(f)) {
        step.textContent = `Vorschaubild ${++done} von ${videos} wird erzeugt …`;
        posters.push(await posterFor(f));
      } else {
        posters.push(null);
      }
    }
    if (abgebrochen) return;
    step.textContent = `${files.length} ${files.length === 1 ? "Datei" : "Dateien"} werden hochgeladen und verarbeitet …`;
    const fd = new FormData();
    files.forEach((f, i) => { fd.append("files", f); fd.append("posters", posters[i] || new Blob(), posters[i] ? "poster.jpg" : ""); });
    if (neu) { fd.append("title", neu.title); fd.append("category", neu.category); }
    xhr = new XMLHttpRequest();
    xhr.onabort = () => { loslassen(); toast("Hochladen abgebrochen"); };
    xhr.open("POST", neu ? "/api/albums/einwurf" : `/api/albums/${albumId}/photos`);
    xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) prog.value = Math.round((e.loaded / e.total) * 100); };
    xhr.onload = async () => {
      let d = {};
      try { d = JSON.parse(xhr.responseText); } catch (e) { /* leer */ }
      loslassen();
      if (xhr.status === 401) { location.href = "/login"; return; }
      if (xhr.status >= 400) return toast(d.error || "Hochladen fehlgeschlagen", true);
      /* Das Ergebnis meldet ein Toast – folgt aber eine Rückfrage (Album in der Nähe, Bilder ohne Geotag), läge er unter
         ihrem Dialog: Dann kommt er nach der Frage bzw. steht im Dialog selbst (Gerätetest 01.11.2026, FT4). */
      const fehler = !!(d.errors && d.errors.length);
      const meldung = fehler ? d.errors.join(" ") : `${S.plural(d.photos.length, "Bild", "Bilder")} hochgeladen`;
      let gemeldet = false;
      await loadMap();
      if (neu) {
        albumId = d.album.id;
        // Liegt in der Nähe schon ein Album, das man selbst führt, gehören die Bilder womöglich
        // dorthin. Die Frage kommt erst jetzt: Vorher kannte niemand die Geotags.
        if (d.nahe.some((n) => n.can_edit)) {
          albumId = await naheFrage(d);
          gemeldet = albumId !== d.album.id && !fehler;     // „… zu „X“ hinzugefügt“ sagt es schon
        }
        // Nach dem Zusammenlegen tragen die Bilder das Zielalbum – das Lokalisieren unten
        // kehrt am Ende dorthin zurück, nicht in das aufgelöste Album.
        d.photos.forEach((p) => { p.album_id = albumId; });
      }
      await openAlbum(albumId);
      if (!d.unlocated.length && !gemeldet) toast(meldung, fehler);
      if (d.unlocated.length) {
        const unl = d.photos.filter((p) => d.unlocated.includes(p.id));
        dialog(`<h2>${unl.length === 1 ? "Ein Bild ohne Geotag" : unl.length + " Bilder ohne Geotag"}</h2>
          ${fehler ? `<p class="notice">${esc(meldung)}</p>` : `<p><strong>${esc(meldung)}.</strong></p>`}
          <p>${unl.length === 1 ? "Dieses Bild enthält" : "Diese Bilder enthalten"} keine Positionsdaten. Möchtest du ${unl.length === 1 ? "es" : "sie"} jetzt auf der Karte platzieren?</p>
          <div class="photo-grid">${unl.map((p, i) => `<button type="button" disabled><img src="${esc(p.thumb)}" alt="${esc(bildAlt(p, i, unl.length))}" width="256" height="256"></button>`).join("")}</div>
          <div class="dlg-actions"><button class="btn secondary" data-close type="button">Später</button><button class="btn" id="loc-start" type="button">Jetzt auf der Karte platzieren</button></div>`,
          (dl2, body) => { body.querySelector("#loc-start").onclick = () => { dl2.close(); startLocate(unl); }; });
      }
    };
    xhr.onerror = () => { dlg.close(); toast("Upload fehlgeschlagen – Verbindung unterbrochen.", true); };
    xhr.send(fd);
  }

  /* --- Einwurf: Dateien auf die Karte ziehen ------------------------------ */
  /* Was der Browser hier annimmt, entscheidet dieselbe Liste wie beim Dateidialog: die Endungen im accept des
     versteckten Eingabefelds, und die kommen vom Server (images.MEDIEN_ACCEPT – Nachtrag vom 01.11.2026; vorher nahmen
     beide auch GIF, BMP und AVIF an, die der Server ablehnt). Geprüft wird am Dateinamen, denn eine gezogene HEIC-Datei
     kommt ohne brauchbaren MIME-Typ an – und der Server entscheidet ebenfalls nach der Endung. */
  const ENDUNGEN = new Set(fileInput.accept.split(",").map((x) => x.trim().toLowerCase()).filter((x) => x.startsWith(".")));
  const endung = (name) => { const m = /\.[^.]+$/.exec(String(name || "")); return m ? m[0].toLowerCase() : ""; };
  const ablage = (dateien) => Array.from(dateien).filter((f) => ENDUNGEN.has(endung(f.name)));
  const abstandText = (m) => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1).replace(".", ",")} km`);

  function einwurfDialog(files) {
    dialog(`<h2>Neues Album aus ${files.length} ${files.length === 1 ? "Datei" : "Dateien"}</h2>
      <p class="help">Die Dateien werden hochgeladen und als neues Album abgelegt. Liegt in der Nähe
        (2 km) schon ein Album von dir, fragt die Anwendung danach, ob die Bilder dorthin gehören.</p>
      <ul class="upload-list">${files.map((f) => `<li><span>${esc(f.name)}</span><span class="muted">${(f.size / 1048576).toFixed(1)} MB</span></li>`).join("")}</ul>
      <label for="ew-title">Titel (Pflicht)</label><input type="text" id="ew-title" placeholder="z. B. Wehr Musterstadt, Brücke B12" data-kurz="z. B. Wehr Musterstadt|z. B. Wehr" required>
      <label for="ew-cat">Art</label>
      <select id="ew-cat">
        <option value="seil">Übungsobjekt Seiltechnik</option>
        <option value="wasser">Übungsgewässer Strömungsrettung</option>
        <option value="sonstiges">Sonstiges</option>
      </select>
      <div class="dlg-actions"><button class="btn secondary" data-close type="button">Abbrechen</button><button class="btn" id="ew-go" type="button">Album anlegen und hochladen</button></div>`,
      (dlg, body) => {
        const titel = body.querySelector("#ew-title");
        titel.focus();
        const los = () => {
          const title = titel.value.trim();
          if (!title) return S.feldFehler(titel, "Bitte einen Titel für das Album angeben.");
          const category = body.querySelector("#ew-cat").value;
          dlg.close();
          uploadFiles(null, files, { title, category });
        };
        body.querySelector("#ew-go").onclick = los;
        titel.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); los(); } });
      });
  }

  /* Liefert die Kennung des Albums, in dem die Bilder am Ende liegen: das Zielalbum nach dem
     Zusammenlegen – oder das neue, wenn es dabei bleibt (auch bei Escape: Nichts zu tun ist
     der sichere Ausgang, das neue Album steht ja schon). */
  function naheFrage(d) {
    const eigene = d.nahe.filter((n) => n.can_edit), fremde = d.nahe.filter((n) => !n.can_edit);
    const n = d.photos.length;
    return new Promise((resolve) => {
      let ergebnis = null;                          // gesetzt, sobald zusammengelegt wurde
      const dlg = dialog(`<h2>In der Nähe liegt schon ein Album</h2>
        <p>${n === 1 ? "Das Bild liegt" : "Die Bilder liegen"} nach ${n === 1 ? "seinem" : "ihrem"} Geotag nahe an
          ${eigene.length === 1 ? "einem Album, das du führst" : "Alben, die du führst"}.
          ${n === 1 ? "Gehört es" : "Gehören sie"} dorthin?</p>
        <ul class="nahe-liste">${eigene.map((a) => `<li><button type="button" class="btn secondary" data-ziel="${a.id}">
            Zu „${esc(a.title)}“ hinzufügen</button>
            <span class="muted small">${abstandText(a.abstand_m)} entfernt · ${a.photo_count} ${a.photo_count === 1 ? "Bild" : "Bilder"}</span></li>`).join("")}</ul>
        ${fremde.length ? `<p class="help">Ebenfalls in der Nähe, aber nicht von dir zu bearbeiten: ${fremde.map((a) =>
          `„${esc(a.title)}“ (${abstandText(a.abstand_m)}, von ${esc(a.owner_name || "")})`).join(", ")}.</p>` : ""}
        <div class="dlg-actions"><button class="btn" id="nahe-neu" type="button">Als eigenes Album „${esc(d.album.title)}“ behalten</button></div>`,
        (dl, body) => {
          body.querySelector("#nahe-neu").onclick = () => dl.close();
          body.querySelectorAll("[data-ziel]").forEach((b) => b.onclick = async () => {
            if (b.disabled) return;
            b.disabled = true;
            try {
              const r = await api(`/api/albums/${d.album.id}/zusammenlegen`, { method: "POST", body: { ziel: +b.dataset.ziel } });
              ergebnis = r.album.id;
              toast(`${n} ${n === 1 ? "Bild" : "Bilder"} zu „${r.album.title}“ hinzugefügt`);
              await loadMap();
              dl.close();
            } catch (e) { S.fehlschlag(b, e); }
          });
        });
      // Das Schließen entscheidet – gleich ob per Knopf, Zusammenlegen oder Escape.
      dlg.addEventListener("close", () => resolve(ergebnis || d.album.id), { once: true });
    });
  }

  /* Die Ablagefläche: Dateien über der Karte ergeben ein neues Album; über der Seitenleiste
     mit einem Album, das man selbst führt, kommen sie dorthin. Gezählt wird das Betreten und
     Verlassen, weil jedes Kind der Fläche beide Ereignisse noch einmal auslöst – sonst
     flackerte die Kennzeichnung bei jeder Bewegung. */
  const schale = $(".map-shell");
  let ziehTiefe = 0;
  const hatDateien = (e) => e.dataTransfer && Array.from(e.dataTransfer.types || []).includes("Files");
  const ueberAlbum = (e) => !!(state.album && state.album.can_edit && panel.classList.contains("open") && panel.contains(e.target));
  // Ohne Recht zum Anlegen gibt es keine Ablagefläche – außer über einem Album, das man bearbeiten darf (Verwaltung hat
  // ohnehin beides). Die Seite selbst nimmt die Dateien trotzdem nicht als Seite auf (document weiter unten).
  const ablageMoeglich = (e) => hatDateien(e) && (darfAnlegen || ueberAlbum(e));
  const ablageZeigen = (e) => {
    const zuAlbum = ueberAlbum(e);
    schale.classList.add("drop-aktiv");
    schale.dataset.drop = zuAlbum ? `Loslassen: zu „${state.album.title}“ hinzufügen` : "Loslassen: neues Album aus den Dateien";
    panel.classList.toggle("drop-ziel", zuAlbum);
  };
  const ablageWeg = () => { ziehTiefe = 0; schale.classList.remove("drop-aktiv"); panel.classList.remove("drop-ziel"); };
  schale.addEventListener("dragenter", (e) => { if (!ablageMoeglich(e)) return; e.preventDefault(); ziehTiefe++; ablageZeigen(e); });
  schale.addEventListener("dragover", (e) => {
    if (!ablageMoeglich(e)) { if (hatDateien(e)) ablageWeg(); return; }
    e.preventDefault(); e.dataTransfer.dropEffect = "copy"; ablageZeigen(e);
  });
  schale.addEventListener("dragleave", (e) => { if (!hatDateien(e)) return; if (--ziehTiefe <= 0) ablageWeg(); });
  schale.addEventListener("drop", (e) => {
    if (!ablageMoeglich(e)) { if (hatDateien(e)) { e.preventDefault(); ablageWeg(); } return; }
    e.preventDefault();
    const zuAlbum = ueberAlbum(e);
    ablageWeg();
    if (state.locating) return toast("Erst die Position setzen oder abbrechen – dann Dateien ablegen.", true);
    const files = ablage(e.dataTransfer.files);
    if (!files.length) return toast("Darunter war kein Bild und kein Video, das sich hochladen lässt (JPEG, PNG, WebP, HEIC, TIFF, MP4, MOV, M4V, WebM).", true);
    if (zuAlbum) uploadFiles(state.album.id, files);
    else einwurfDialog(files);
  });
  // Ein Bild, das neben der Fläche landet, öffnete der Browser sonst als Seite – die Karte wäre weg.
  document.addEventListener("dragover", (e) => { if (hatDateien(e)) e.preventDefault(); });
  document.addEventListener("drop", (e) => { if (hatDateien(e)) e.preventDefault(); });

  /* --- Lokalisieren ------------------------------------------------------- */
  const banner = $("#locate-banner");

  function startLocate(photos) {
    if (!photos.length) return;
    state.locateQueue = photos.slice();
    panelAuf(false);
    $("#map").classList.add("locating");
    nextLocate();
  }

  function nextLocate() {
    clearTemp();
    const p = state.locateQueue.shift();
    if (!p) return finishLocate();
    state.locating = p;
    // Die Albumposition ist der Mittelpunkt der Bilder mit Position (api_albums.album_json) – setLocation führt sie nach,
    // sobald ein Bild dieses Albums platziert ist. Ohne sie gibt es den Knopf nicht (vorher stand er nach dem ersten
    // Bild da, schickte aber „keine Position“ und meldete „Position gespeichert“ – Befund aus dem Artikel, 01.11.2026).
    const albumPos = !!(state.album && state.album.lat != null && state.album.lon != null);
    const rest = state.locateQueue.length;
    const nr = state.album ? state.album.photos.findIndex((x) => x.id === p.id) : -1;
    banner.classList.remove("hidden");
    banner.innerHTML = `<img src="${esc(p.thumb)}" alt="" width="44" height="44">
      <div><strong>Auf die Karte tippen, um die Position zu setzen</strong>
        <span class="small">${esc(bildName(p, nr, state.album ? state.album.photos.length : 0))}${rest ? ` · danach noch ${rest}` : ""}</span></div>
      <form class="loc-suche" id="loc-form">
        <input type="search" id="loc-q" placeholder="Adresse oder Ort" aria-label="Adresse oder Ort suchen"
               autocomplete="off" enterkeyhint="search">
        <button class="btn secondary small" type="submit">Suchen</button>
      </form>
      <div class="btn-row">
        ${albumPos ? '<button class="btn secondary small" id="loc-album">Album-Position übernehmen</button>' : ""}
        <button class="btn secondary small" id="loc-me">Mein Standort</button>
        <button class="btn secondary small" id="loc-skip">Überspringen</button>
        <button class="btn secondary small" id="loc-cancel">Abbrechen</button>
      </div>
      <ul class="loc-treffer hidden" id="loc-treffer"></ul>`;
    /* Adresssuche: Sie fährt die Karte nur an die Stelle – gesetzt wird die Position weiterhin
       mit einem Tippen. Eine Hausnummer ist selten der Ort, an dem das Bild entstand. */
    const treffer = $("#loc-treffer");
    $("#loc-form").onsubmit = async (e) => {
      e.preventDefault();
      const frage = $("#loc-q").value.trim();
      if (frage.length < 3) return;
      treffer.classList.remove("hidden");
      treffer.innerHTML = '<li class="muted">wird gesucht …</li>';
      try {
        const d = await api(`/api/geocode?q=${encodeURIComponent(frage)}`);
        if (!d.results.length) return (treffer.innerHTML = '<li class="muted">Nichts gefunden.</li>');
        treffer.innerHTML = d.results.map((t, i) => `<li><button type="button" data-i="${i}">${esc(t.name)}</button></li>`).join("");
        treffer.querySelectorAll("button").forEach((b) => b.onclick = () => {
          const t = d.results[+b.dataset.i];
          state.map.setView([t.lat, t.lon], Math.max(state.map.getZoom(), 17));
          treffer.classList.add("hidden");
        });
      } catch (err) {
        treffer.innerHTML = `<li class="muted">${esc(err.message)}</li>`;
      }
    };
    if (albumPos) $("#loc-album").onclick = () => setLocation(p, state.album.lat, state.album.lon);
    $("#loc-me").onclick = () => standortSuchen(true);
    $("#loc-skip").onclick = nextLocate;
    $("#loc-cancel").onclick = () => { state.locateQueue = []; finishLocate(); };
    if (albumPos && !state.map.getBounds().contains([state.album.lat, state.album.lon])) {
      state.map.setView([state.album.lat, state.album.lon], Math.max(state.map.getZoom(), 15));
    }
  }

  function clearTemp() {
    if (state.tempMarker) { state.map.removeLayer(state.tempMarker); state.tempMarker = null; }
  }

  async function finishLocate() {
    const albumId = state.locating && state.locating.album_id;
    state.locating = null;
    clearTemp();
    banner.classList.add("hidden");
    $("#map").classList.remove("locating");
    await loadMap();
    if (albumId) openAlbum(albumId);
  }

  function onMapClick(e) {
    if (!state.locating) return;
    const p = state.locating;
    clearTemp();
    state.tempMarker = L.marker(e.latlng, {
      icon: L.divIcon({ className: "thumb-marker", html: `<div class="tm temp" style="background-image:url('${esc(p.thumb)}')"></div>`, iconSize: [64, 64], iconAnchor: [32, 32] }),
    }).addTo(state.map);
    banner.querySelector("strong").textContent = `Position: ${fmtCoord(e.latlng.lat, e.latlng.lng)}`;
    let ok = banner.querySelector("#loc-ok");
    if (!ok) {
      ok = document.createElement("button");
      ok.id = "loc-ok"; ok.className = "btn small"; ok.textContent = "Position speichern";
      banner.querySelector(".btn-row").prepend(ok);
    }
    ok.onclick = () => setLocation(p, e.latlng.lat, e.latlng.lng);
  }

  async function setLocation(p, lat, lon) {
    // Ohne Ziel nichts schicken: „lat/lon = null“ hieße für den Server „Position entfernen“.
    if (lat == null || lon == null) return toast("Keine Position zum Übernehmen – bitte auf die Karte tippen.", true);
    try {
      await api(`/api/photos/${p.id}`, { method: "PUT", body: { lat, lon } });
      albumPositionNachfuehren(p.id, lat, lon);
      toast("Position gespeichert");
      nextLocate();
    } catch (e) { toast(e.message, true); }
  }

  /* Nach dem Platzieren: das Bild im geöffneten Album trägt seine Position, und die Albumposition ist wieder der
     Mittelpunkt aller Bilder mit Position – wie der Server sie beim nächsten Laden rechnet (api_albums.album_json). So
     übernimmt „Album-Position übernehmen“ beim nächsten Bild eine echte Position, auch wenn das Album beim Öffnen noch
     keine hatte; ein anderes Album erbt nichts davon. */
  function albumPositionNachfuehren(photoId, lat, lon) {
    const a = state.album;
    const bild = a && (a.photos || []).find((x) => x.id === photoId);
    if (!bild) return;
    bild.lat = lat; bild.lon = lon;
    const mit = a.photos.filter((x) => x.lat != null && x.lon != null);
    a.lat = mit.length ? mit.reduce((n, x) => n + x.lat, 0) / mit.length : null;
    a.lon = mit.length ? mit.reduce((n, x) => n + x.lon, 0) / mit.length : null;
  }

  /* --- Bild-Detail ------------------------------------------------------- */
  const lb = $("#lightbox"), lbBody = $("#lb-body");

  /* Wie ein Bild heißt: sein Titel, sonst der Dateiname – aber nicht, wenn der nur aus Ziffern besteht. Die Fotoauswahl von
     Android liefert Dateien unter Zufallsnummern („48698.jpg“); im Löschdialog und als Überschrift sagte das nichts
     (Gerätetest 01.11.2026, FT5). Dann: „Bild 3 von 3“. i ist die Stelle im Album (-1: unbekannt). Ebenso „bild.jpg“ – so
     heißt ein Upload, dessen Name nur aus dem Datum der Unix-Zeit 0 bestand (images.ursprungsname, Audit A10). */
  const nurZiffern = (name) => /^(?:[\d\s_-]+|bild)(\.[a-z0-9]{1,5})?$/i.test(String(name || "").trim());
  function bildName(p, i, n) {
    if (p.title) return p.title;
    if (p.original_name && !nurZiffern(p.original_name)) return p.original_name;
    const art = p.kind === "video" ? "Video" : "Bild";
    return i >= 0 && n ? `${art} ${i + 1} von ${n}` : `${art} ohne Titel`;
  }
  /* Der Alternativtext eines Bildes (Audit A10, 04.12.2026): seine Bildunterschrift (der Titel, der im Album unter dem
     Vorschaubild steht), sonst „Bild n von m“ – nie der Dateiname, den das Gerät vergeben hat („48698.jpg“,
     „19700101-000000.jpg“): Er sagt beim Vorlesen nichts über das Bild. Im Album, in der Großansicht und in der Liste
     „Bilder ohne Geotag“. */
  function bildAlt(p, i, n) {
    if (p.title) return p.title;
    return `${p.kind === "video" ? "Video" : "Bild"} ${i + 1} von ${n}`;
  }

  /* „Bild bearbeiten“ schickt nur, was im Formular geändert wurde (Kleinigkeiten 02.11.2026): Manche Felder zeigen den
     Wert gekürzt – „Höhe ü. NN“ auf eine Nachkommastelle, die Aufnahmezeit ohne Sekunden –, und jedes Speichern schrieb
     bisher die gekürzte Fassung zurück, auch wenn man nur den Titel geändert hatte. Verglichen wird mit dem, was das
     Formular beim Öffnen zeigte; leere Zahlenfelder gehen als null (löschen) hinaus. Die Position regelt der Aufrufer. */
  const BILD_FELDER = { title: "#p-title", note: "#p-note", details: "#p-details", taken_at: "#p-taken",
                        height_m: "#p-height", altitude: "#p-alt" };
  function bildAenderungen(anfang, jetzt) {
    const body = {};
    for (const k of Object.keys(BILD_FELDER)) {
      if (jetzt[k] === anfang[k]) continue;
      body[k] = (k === "height_m" || k === "altitude") && !jetzt[k] ? null : jetzt[k];
    }
    return body;
  }

  function openLightbox(i) {
    state.lbIndex = i;
    renderLightbox();
    if (!lb.open) { lb.showModal(); S.dialogVerlauf(lb); }
    // Startfokus auf ✕ wie in der Großansicht der Materialablage und der Strömipedia (UI/UX-Audit 11.12.2026, L4-13);
    // die Pfeiltasten blättern weiter (keydown am Dialog).
    $("#lb-close").focus();
  }

  function renderLightbox(editing) {
    const a = state.album;
    const p = a.photos[state.lbIndex];
    if (!p) return lb.close();
    const name = bildName(p, state.lbIndex, a.photos.length);
    // Wie api_albums.can_edit_photo: wer das Album bearbeiten darf, dazu der Hochlader ab Redakteur.
    const canEdit = a.can_edit || (darfAnlegen && p.owner_id === me.id);
    const kv = [];
    if (p.taken_at) kv.push(["Aufgenommen", esc(fmtDate(p.taken_at, true))]);
    kv.push(["Position", p.lat != null ? `<a href="https://www.openstreetmap.org/?mlat=${p.lat}&mlon=${p.lon}#map=18/${p.lat}/${p.lon}" target="_blank" rel="noopener">${fmtCoord(p.lat, p.lon)}</a> <span class="muted">(${p.geo_source === "exif" ? "aus Bild" : "manuell"})</span>` : '<span class="badge">keine Position</span>']);
    if (p.altitude != null) kv.push(["Höhe ü. NN", `${Math.round(p.altitude)} m`]);
    if (p.height_m != null) kv.push(["Objekthöhe", `${String(p.height_m).replace(".", ",")} m`]);
    if (p.kind === "video") kv.push(["Video", `${esc(p.original_name)} – <a href="${esc(p.orig)}" target="_blank" rel="noopener">herunterladen</a>`]);
    else if (p.width) kv.push(["Original", `${p.width} × ${p.height} px – <a href="${esc(p.orig)}" target="_blank" rel="noopener">herunterladen</a>`]);

    // Knöpfe der Großansicht: was man oft braucht, als Knopf; „Als Deckblatt“ und „Löschen“ sind selten und stehen im Menü
    // „Mehr“ (UI/UX vor dem Merge C7 – vorher fünf Knöpfe). Bleibt nur einer von beiden, steht er als Knopf da (S.menue).
    const view = `
      <h2 id="lb-titel">${esc(name)}</h2>
      <div class="meta">Bild ${state.lbIndex + 1} von ${a.photos.length} · ${esc(a.title)}</div>
      ${p.note ? `<div class="note-box">${esc(p.note)}</div>` : ""}
      <dl class="kv">${kv.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")}</dl>
      ${p.details ? `<h3 class="small muted">Weitere Infos</h3><div class="text-zeilen lb-details">${esc(p.details)}</div>` : ""}
      <div class="lb-aktionen">
        <div class="btn-row">
          ${canEdit ? '<button class="btn secondary small" id="lb-edit">Bearbeiten</button>' : ""}
          ${canEdit ? `<button class="btn secondary small" id="lb-loc">${p.lat != null ? "Position ändern" : "Auf Karte platzieren"}</button>` : ""}
          ${p.lat != null ? '<button class="btn secondary small" id="lb-fit">Auf Karte zeigen</button>' : ""}
          ${S.menue({ art: "zeilenmenue", eintraege: [
            canEdit && a.can_edit && { text: a.cover_photo_id === p.id ? "Ist das Deckblatt" : "Als Deckblatt",
                                      attrs: `id="lb-cover"${a.cover_photo_id === p.id ? " disabled" : ""}` },
            canEdit && { text: "Löschen", attrs: 'id="lb-del"' }] })}
        </div>
      </div>`;

    const form = `
      <h2 id="lb-titel">Bild bearbeiten</h2>
      <label for="p-title">Titel</label><input type="text" id="p-title" value="${esc(p.title)}" placeholder="z. B. Ankerpunkt Nordseite">
      <label for="p-note">Notiz</label><textarea id="p-note" placeholder="Was ist hier zu sehen, worauf ist zu achten?">${esc(p.note)}</textarea>
      <div class="field-row">
        <div><label for="p-height">Objekthöhe (m)</label><input type="text" id="p-height" data-feld="height_m" inputmode="decimal" value="${p.height_m ?? ""}"></div>
        <div><label for="p-alt">Höhe ü. NN (m)</label><input type="text" id="p-alt" data-feld="altitude" inputmode="decimal" value="${p.altitude != null ? Math.round(p.altitude * 10) / 10 : ""}"></div>
        <div><label for="p-lat">Breite (°)</label><input type="text" id="p-lat" data-feld="lat" inputmode="decimal" value="${p.lat ?? ""}"></div>
        <div><label for="p-lon">Länge (°)</label><input type="text" id="p-lon" data-feld="lon" inputmode="decimal" value="${p.lon ?? ""}"></div>
      </div>
      <label for="p-taken">Aufnahmezeit</label><input type="datetime-local" id="p-taken" value="${p.taken_at ? p.taken_at.slice(0, 16) : ""}">
      <label for="p-details">Weitere Infos</label><textarea id="p-details" placeholder="Bruchlast, Zugang, Material, Genehmigung …">${esc(p.details)}</textarea>
      <div class="dlg-actions"><button class="btn secondary" id="p-cancel">Abbrechen</button><button class="btn" id="p-save">Speichern</button></div>`;

    lbBody.innerHTML = `
      <div class="lb-img">
        ${p.kind === "video" ? `<video controls playsinline preload="metadata" poster="${esc(p.web)}" src="${esc(p.orig)}"></video>` : `<img src="${esc(p.web)}" alt="${esc(bildAlt(p, state.lbIndex, a.photos.length))}"${S.webMasse(p.width, p.height)}>`}
        ${a.photos.length > 1 ? '<button class="lb-nav prev" id="lb-prev" aria-label="Vorheriges">‹</button><button class="lb-nav next" id="lb-next" aria-label="Nächstes">›</button>' : ""}
      </div>
      <div class="lb-side">${S.schliessenKnopf('id="lb-close"', "close")}${editing ? form : view}</div>`;
    // Das zuvor fokussierte Element (ein Pfeilknopf) ist mit dem Neuzeichnen verschwunden; ohne
    // Fokus im Dialog kämen die Pfeiltasten nicht mehr an – Blättern ginge nur einmal.
    lb.tabIndex = -1;
    if (!editing) lb.focus();
    lbBody.classList.toggle("editing", !!editing);   // Telefon: Bild weicht dem Formular (CSS)
    // Wischen blättert – Pfeiltasten gibt es auf dem Telefon nicht.
    const flaeche = lbBody.querySelector(".lb-img");
    let x0 = null;
    flaeche.addEventListener("touchstart", (e) => { if (e.target.tagName === "VIDEO") return; x0 = e.touches[0].clientX; }, { passive: true });
    flaeche.addEventListener("touchend", (e) => {
      if (x0 == null) return;
      const dx = e.changedTouches[0].clientX - x0; x0 = null;
      if (Math.abs(dx) < 50 || editing) return;
      const ziel = $(dx < 0 ? "#lb-next" : "#lb-prev"); if (ziel) ziel.click();
    }, { passive: true });

    $("#lb-close").onclick = () => lb.close();
    const prev = $("#lb-prev"), next = $("#lb-next");
    if (prev) prev.onclick = () => { state.lbIndex = (state.lbIndex - 1 + a.photos.length) % a.photos.length; renderLightbox(); };
    if (next) next.onclick = () => { state.lbIndex = (state.lbIndex + 1) % a.photos.length; renderLightbox(); };

    if (editing) {
      const g = (id) => lbBody.querySelector(id).value.trim();
      const formular = () => Object.fromEntries(Object.entries(BILD_FELDER).map(([k, sel]) => [k, g(sel)]));
      const anfang = formular();
      $("#p-cancel").onclick = () => renderLightbox(false);
      $("#p-save").onclick = async () => {
        const body = bildAenderungen(anfang, formular());
        const lat = g("#p-lat").replace(",", "."), lon = g("#p-lon").replace(",", ".");
        // Die Position geht nur mit, wenn sie im Formular geändert wurde: Erst dann ist sie „(manuell)“ – sonst bleibt die
        // Herkunft (aus dem Bild) stehen, auch wenn man nur den Titel ändert (Entscheidung des Nutzers vom 01.11.2026).
        if (lat !== String(p.lat ?? "") || lon !== String(p.lon ?? "")) {
          if (lat || lon) { body.lat = lat; body.lon = lon; } else { body.lat = null; body.lon = null; }
        }
        try {
          const r = await api(`/api/photos/${p.id}`, { method: "PUT", body });
          a.photos[state.lbIndex] = Object.assign({}, p, r.photo);
          toast("Gespeichert");
          renderLightbox(false);
          loadMap();
        } catch (e) { S.fehlschlag($("#p-save"), e, lbBody); }
      };
      return;
    }

    const fit = $("#lb-fit"); if (fit) fit.onclick = () => {
      state.leiseSchliessen = true;
      lb.close();
      // Auf dem Telefon deckt die Seitenleiste die Karte fast ganz ab – dann muss sie weichen.
      if (window.matchMedia("(max-width: 640px)").matches) panelAuf(false);
      state.map.setView([p.lat, p.lon], Math.max(state.map.getZoom(), 17));
      flash(p.id);
    };
    const ed = $("#lb-edit"); if (ed) ed.onclick = () => renderLightbox(true);
    const loc = $("#lb-loc"); if (loc) loc.onclick = () => { state.leiseSchliessen = true; lb.close(); startLocate([p]); };
    const cov = $("#lb-cover"); if (cov) cov.onclick = async () => {
      try {
        await api(`/api/albums/${a.id}/cover`, { method: "PUT", body: { photo_id: p.id } });
        a.cover_photo_id = p.id;
        toast("Deckblatt festgelegt");
        renderLightbox();
        // Die Karte zeigt das Deckblatt im Bilderstapel eines Haufens – dafür neu einlesen.
        await loadMap();
      } catch (e) { toast(e.message, true); }
    };
    const del = $("#lb-del"); if (del) del.onclick = async () => {
      if (!(await S.confirm({ was: /^(Bild|Video) \d/.test(name) ? name : `Bild „${name}“` }))) return;
      try {
        await api(`/api/photos/${p.id}`, { method: "DELETE" });
        // Erst die Großansicht schließen, dann melden: Sonst stand die Meldung an ihrem oberen Rand – nach dem Schließen
        // mitten in der Kopfleiste (FT4).
        lb.close();
        toast("Bild gelöscht");
        await loadMap();
        openAlbum(a.id);
      } catch (e) { toast(e.message, true); }
    };
  }

  lb.addEventListener("keydown", (e) => {
    // Im Formular bewegen die Pfeiltasten den Cursor, im Videoplayer spulen sie – dort darf
    // kein Bildwechsel dazwischenfahren, der das Formular samt Eingaben wegzeichnet.
    const t = e.target;
    if ((t && /^(INPUT|TEXTAREA|SELECT|VIDEO)$/.test(t.tagName)) || lbBody.querySelector("#p-save")) return;
    if (e.key === "ArrowLeft") { const b = $("#lb-prev"); if (b) b.click(); }
    if (e.key === "ArrowRight") { const b = $("#lb-next"); if (b) b.click(); }
  });
  lb.addEventListener("click", (e) => { if (e.target === lb) lb.close(); });
  // Nach dem Schließen zeigt die Seitenleiste das Album wieder – außer der Leuchtkasten ging
  // zu, um den Blick auf die Karte freizugeben (Position setzen, „Auf Karte zeigen“).
  lb.addEventListener("close", () => {
    const leise = state.leiseSchliessen;
    state.leiseSchliessen = false;
    if (!state.album || state.locating || leise) return;
    // Der Fokus kehrt auf das Vorschaubild zurück, dessen Großansicht zuletzt offen war (Neubewertung 07.12.2026, B9) –
    // die Leiste zeichnet das Album neu, vorher landete er auf ihrer Überschrift. Ist das Bild weg (gelöscht), bleibt es dabei.
    const i = state.lbIndex;
    openAlbum(state.album.id).then(() => {
      const bild = panelBody.querySelector(`.photo-grid button[data-i="${i}"]`);
      const ae = document.activeElement;
      if (bild && (S.fokusFrei() || panel.contains(ae))) bild.focus();
    });
  });

  function flash(photoId) {
    const m = state.markers.get(photoId);
    if (!m) return;
    const el = m.getElement && m.getElement();
    if (el) { el.classList.add("hi"); setTimeout(() => el.classList.remove("hi"), 2500); }
  }

  /* --- Start ------------------------------------------------------------- */
  initMap();
  loadMap().then(() => {
    const m = location.hash.match(/^#album=(\d+)/);
    // Beim Aufruf der Seite weder Ansage noch Fokussprung – der Seitentitel nennt das Album schon.
    if (m) openAlbum(+m[1], undefined, false, { fokus: false, ansage: false });
    else if (!state.photos.length) showAlbums({ fokus: false, ansage: false });
    else state.cluster.getBounds().isValid() && state.map.fitBounds(state.cluster.getBounds(), { padding: [40, 40], maxZoom: 14 });
  }).catch((e) => toast(e.message, true));
})();
