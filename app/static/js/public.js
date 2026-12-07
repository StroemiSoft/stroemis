/* Öffentliche Strömipedia: freigegebene Seiten lesen – ohne Login (public.html) und im Lesemodus für angemeldete Konten
   ohne Stufe im Wiki (wiki_lesemodus.html). Beide lesen nur über /api/public: Was zu sehen ist, entscheidet der
   Server an einer Stelle (api_wiki.is_public), nicht dieses Skript. */
(function () {
  const esc = MD.esc;
  const $ = (s) => document.querySelector(s);
  const shell = $(".wiki-shell"), treeEl = $("#tree"), content = $("#wiki-content"), tocEl = $("#toc"), side = $("#wiki-side");
  // Zurück schließt die offene Schublade (UI/UX vor dem Merge, A1) – im Lesemodus mit common.js, die öffentliche Seite hat es nicht.
  if (window.S && S.klassenVerlauf && side) {
    S.klassenVerlauf(side, "open", () => side.classList.remove("open"), () => getComputedStyle(side).position === "fixed");
    // Zugeklappt inert und aria-hidden, „☰“ mit aria-expanded (Gerätetest B14).
    if (S.schubladeZustand) S.schubladeZustand(side, "#wiki-menu");
  } else if (side && $("#wiki-menu")) {
    // public.html ohne common.js: „☰“ trägt seit der Suchzeile (02.11.2026) aria-expanded – es folgt der Schublade.
    new MutationObserver(() => $("#wiki-menu").setAttribute("aria-expanded", String(side.classList.contains("open"))))
      .observe(side, { attributes: true, attributeFilter: ["class"] });
  }
  const lesemodus = shell.dataset.modus === "lesemodus";
  /* Seiten liegen unter prefix + slug, die Übersicht unter start. Im Lesemodus sind das /stroemipedia/… und
     /stroemipedia – eine Adresse /stroemipedia/ gibt es dort nicht, ein Neuladen der Übersicht endete sonst auf der 404-Seite. */
  const prefix = shell.dataset.prefix || (location.pathname.startsWith("/oeffentlich") ? "/oeffentlich/" : "/");
  const start = shell.dataset.start || prefix;
  const adresse = (slug) => (slug ? prefix + slug : start);
  /* Gespeicherte interne Links: /wiki/<slug> (vor der Umbenennung vom 26.10.2026, Inhalte werden nicht umgeschrieben)
     und /stroemipedia/<slug> – beide auf das Präfix dieses Lesers umbiegen. */
  const internUmbiegen = (el) => el.querySelectorAll('a[href^="/stroemipedia/"], a[href^="/wiki/"]').forEach((a) =>
    a.setAttribute("href", prefix + a.getAttribute("href").replace(/^\/(?:stroemipedia|wiki)\//, "")));
  const slugAusPfad = () => (location.pathname.startsWith(prefix) ? location.pathname.slice(prefix.length) : "");
  let stopSpy = null;
  // „Stand 04.12.2026“ wie überall (S.fmtDate, Plan Phase 5d, F52 – vorher „4.12.2026“); public.html lädt common.js nicht.
  const datum = (iso) => (window.S && S.fmtDate ? S.fmtDate(iso)
    : new Date(iso).toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" }));

  async function get(path) {
    let r;
    // Der Status gehört an den Fehler – sonst ist "gibt es nicht" von "gerade nicht erreichbar" nicht zu unterscheiden.
    try { r = await fetch(path, { credentials: "same-origin" }); }
    catch (e) { const netz = new Error("Keine Verbindung zum Server."); netz.status = 0; throw netz; }
    const d = await r.json().catch(() => ({}));
    if (!r.ok) { const err = new Error(d.error || "Fehler " + r.status); err.status = r.status; throw err; }
    return d;
  }

  /* Eigene Adressen, die keine Wiki-Seite sind: Anhänge, statische Dateien, API. */
  const isFile = (href) => /^\/(api|media|static)\//.test(href);
  /* Fremd ist, was einen anderen Ursprung hat – ganz, nicht als Vorsatz: Mit startsWith galt
     "https://stroemis.de.evil.example/" als eigene Adresse. Lässt sich die Adresse nicht
     deuten, zählt sie als fremd. */
  const istFremd = (href) => { try { return new URL(href, location.href).origin !== location.origin; } catch (e) { return true; } };

  function wire(root) {
    root.querySelectorAll("a[href]").forEach((a) => {
      const href = a.getAttribute("href") || "";
      if (/^https?:\/\//i.test(href) && istFremd(href)) { a.target = "_blank"; a.rel = "noopener"; }
      else if ((href.startsWith(prefix) || href === start) && !isFile(href)) a.addEventListener("click", (e) => { e.preventDefault(); navigate(href === start ? "" : href.slice(prefix.length)); });
    });
  }

  function navigate(ziel, push = true) {
    side.classList.remove("open");        // auf dem Telefon liegt die Seitenleiste über dem Text
    // Ein Link mit Sprungmarke (…/seite#abschnitt): Die Marke gehört in die Adresse, nicht in den Seitennamen –
    // sonst fragte der Leser nach „seite#abschnitt“ und meldete eine vorhandene Seite als nicht gefunden.
    const slug = ziel.split("#")[0];
    if (push) history.pushState({ slug }, "", adresse(slug) + ziel.slice(slug.length));
    show(slug);
  }
  /* Ein Schritt im Verlauf zeigt eine andere Seite – die Trefferliste der Suchzeile gehört nicht dazu. (Im Lesemodus
     schließt Zurück sie schon vorher als eigener Schritt, S.klassenVerlauf; public.html hat common.js nicht.) */
  window.addEventListener("popstate", () => {
    if (zeilenSuche) zeilenSuche.schliessen();
    ansichtAusAdresse();
  });

  /* Seitenbaum des Lesers (Wunsch des Nutzers vom 30.11.2026: „Der Baum sollte für Personen ohne Mitgliedsrechte
     trotzdem die Ansicht mit ausklappen etc. haben“) – vorher zeigte die Übersicht nur die Einstiegsseiten und jede Seite
     nur ihren eigenen Abschnitt, immer ganz offen. Jetzt stehen alle freigegebenen Seiten da (/api/public/tree), wie im
     Seitenbaum der internen Strömipedia (wiki.js branch/renderTree): Klappzeichen als Knopf (gezeichneter Winkel, beim
     Aufklappen nach unten gedreht, app.css), die oberste Ebene offen, darunter zu, der Weg zur offenen Seite immer offen;
     was man auf- oder zuklappt, bleibt beim Blättern so (zu: id zugeklappt, -id aufgeklappt – wie state.collapsed). */
  const KLAPPZEICHEN = '<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M6 3.5L10.5 8 6 12.5"/></svg>';
  let alleSeiten = null;
  const zu = new Set();
  /* Gleichnamige Seiten mit Abschnitt, „Halten (Seiltechnik)“ (Befund F17 der Critique vom 04.12.2026, MD.titelZusaetze):
     gezählt wird nur über die freigegebenen Seiten des Baums – parent_id nennt dort nur freigegebene Elternseiten, ein
     interner Abschnitt kommt so nie in einen Titel. In Listen, Suche und Reitertitel; Baum und Pfad bleiben ohne. Zeilen
     ohne Kennung (Unterseiten der Karten) findet anzeige über die Adresse. */
  let zusaetze = new Map();
  const anzeige = (r) => {
    const s = r.id ? r : (alleSeiten || []).find((x) => x.slug === r.slug) || {};
    return MD.mitZusatz(r.title, zusaetze.get(s.id));
  };
  async function baumSeiten() {
    if (!alleSeiten) {
      try { alleSeiten = (await get("/api/public/tree")).pages; } catch (e) { return []; }
      zusaetze = MD.titelZusaetze(alleSeiten);
    }
    return alleSeiten;
  }
  function tree(rows, current) {
    const kinder = new Map(), byId = new Map(rows.map((r) => [r.id, r]));
    rows.forEach((r) => { const pid = r.parent_id || null; if (!kinder.has(pid)) kinder.set(pid, []); kinder.get(pid).push(r); });
    // Der Weg zur offenen Seite (ihre Vorfahren) bleibt offen.
    const weg = new Set();
    let c = rows.find((r) => r.slug === current);
    for (let p = c && c.parent_id ? byId.get(c.parent_id) : null; p && !weg.has(p.id); p = p.parent_id ? byId.get(p.parent_id) : null) weg.add(p.id);
    const branch = (pid, tiefe) => {
      const k = kinder.get(pid) || [];
      return k.length ? `<ul>${k.map((r) => {
        const sub = branch(r.id, tiefe + 1);
        const geschlossen = sub && !weg.has(r.id) && (zu.has(r.id) || (tiefe >= 1 && !zu.has(-r.id)));
        const tg = sub ? `aria-label="${esc(r.title)} ${geschlossen ? "aufklappen" : "zuklappen"}" aria-expanded="${!geschlossen}"`
          : 'aria-hidden="true" tabindex="-1"';
        return `<li class="${sub ? "" : "leaf"}${geschlossen ? " collapsed" : ""}" data-id="${r.id}"><div class="row"><button class="tg" type="button" ${tg}>${sub ? KLAPPZEICHEN : ""}</button><a href="${prefix}${esc(r.slug)}" title="${esc(r.title)}" class="${r.slug === current ? "active" : ""}"${r.slug === current ? ' aria-current="page"' : ""}>${r.icon ? `<span class="tree-icon" aria-hidden="true">${esc(r.icon)}</span>` : ""}<span class="baum-titel">${esc(r.title)}</span></a></div>${sub}</li>`;
      }).join("")}</ul>` : "";
    };
    treeEl.innerHTML = branch(null, 0);
    treeEl.querySelectorAll("button.tg[aria-expanded]").forEach((b) => b.addEventListener("click", () => {
      const li = b.closest("li"), id = +li.dataset.id;
      const jetztZu = li.classList.toggle("collapsed");
      if (jetztZu) { zu.add(id); zu.delete(-id); } else { zu.delete(id); zu.add(-id); }
      const seite = byId.get(id);
      b.setAttribute("aria-expanded", String(!jetztZu));
      if (seite) b.setAttribute("aria-label", `${seite.title} ${jetztZu ? "aufklappen" : "zuklappen"}`);
    }));
    wire(treeEl);
  }

  let ladeLauf = 0;          // die zuletzt gewählte Ansicht gilt – eine späte Antwort der Trefferseite bleibt liegen
  async function show(slug) {
    ladeLauf++;
    if (!slug) return home();
    shell.classList.remove("uebersicht");
    let d;
    try { d = await get(`/api/public/pages/${encodeURIComponent(slug)}`); }
    catch (e) {
      /* Im Lesemodus sagt die Meldung, wo die Seite sonst sein könnte – für „gibt es nicht“ und „nicht öffentlich“
         wortgleich, wie die Schnittstelle selbst: Sonst ließe sich abfragen, welche internen Seiten es gibt. */
      const text = lesemodus && e.status === 404 ? "Diese Seite gibt es nicht, oder sie steht nur in der internen Strömipedia." : e.message;
      content.innerHTML = `<div class="wiki-head"><h1>Seite nicht gefunden</h1></div><p class="leerzustand">${esc(text)}</p>
        <div class="btn-row"><a class="btn secondary small" href="${start}">Zur Übersicht</a></div>`;
      wire(content);
      // Das Inhaltsverzeichnis gehörte der vorigen Seite – seine Sprungziele gibt es hier nicht. Ebenso ihr Titel im
      // Reiter (und im Verlauf) und ihre Markierung im Baum: Sonst stand dort weiter die Seite, die man verlassen hat.
      tocEl.innerHTML = "";
      if (stopSpy) { stopSpy(); stopSpy = null; }
      document.title = "Seite nicht gefunden – Strömipedia – strömis.de";
      treeEl.querySelectorAll("a.active").forEach((a) => { a.classList.remove("active"); a.removeAttribute("aria-current"); });
      // Direkt aufgerufen stand der Baum sonst leer da: dann der ganze Baum ohne offene Seite. Nach dem Laden noch
      // einmal nachsehen – ist inzwischen eine andere Seite offen, hat sie den Baum schon gezeichnet.
      if (lesemodus && !treeEl.children.length) {
        const rows = await baumSeiten();
        if (!treeEl.children.length) tree(rows, null);
      }
      return;
    }
    const p = d.page;
    if (p.slug !== slug) history.replaceState({ slug: p.slug }, "", prefix + p.slug);
    const rows = await baumSeiten();
    document.title = `${anzeige(p)} – Strömipedia – strömis.de`;
    tree(rows, p.slug);
    MD.bildmasse(p.bildmasse);          // Breite und Höhe der Bilder (Audit vom 04.12.2026, A3)
    const html = MD.render(p.content);
    // Derselbe Aufbau wie im angemeldeten Wiki: klebende Pfadzeile, Titel, Autorzeile –
    // vorher stand der Titel in der klebenden Leiste und darunter zwei dicke Linien. Der Titel im Pfad steht in
    // .krume-text, damit er am Telefon mit „…“ endet statt abgeschnitten (Plan Phase 5d, F39). Rechts „Inhalt“ für die
    // Breiten, in denen die Spur mit der Gliederung fehlt und die Suchzeile noch nicht steht (1024 bis 1180 px, app.css).
    content.innerHTML = `<div class="wiki-head"><nav class="krumen" aria-label="Pfad"><span class="krume" aria-current="page"><span class="krume-text">${esc(p.title)}</span></span></nav>
      <button class="btn secondary small kopfknopf kopfknopf-wort lese-inhalt-knopf hidden" type="button" aria-controls="wiki-inhalt" aria-expanded="false">Inhalt</button></div>
      <h1 class="seitentitel">${esc(p.title)}</h1>
      <div class="autorzeile"><span class="autorname">Stand ${datum(p.updated_at)}</span></div>
      <article class="wiki-content" id="article">${html}</article>`;
    const art = $("#article");
    const first = art.firstElementChild;
    if (first && first.tagName === "H1" && first.textContent.trim().toLowerCase() === p.title.trim().toLowerCase()) first.remove();
    // Links auf interne Seiten auf den öffentlichen Bereich umbiegen
    internUmbiegen(art);
    wire(content);
    const items = MD.buildToc(art);
    const verzeichnisZeichnen = (liste) => {
      tocEl.innerHTML = liste.length ? `<div class="rail-title">Inhalt</div>${MD.tocHtml(liste)}` : "";
      if (stopSpy) stopSpy();
      stopSpy = MD.tocScrollspy(art, tocEl);
    };
    MD.enhance(art, { children: (d.tree || []).filter((t) => t.parent_id === p.id), prefix, titel: anzeige });
    verzeichnisZeichnen(items);
    if (!MD.scrollToHash(content)) window.scrollTo(0, 0);
  }

  async function einstiegsseiten() {
    try { return (await get("/api/public/index")).pages; } catch (e) { return []; }
  }

  async function home() {
    document.title = "Strömipedia – strömis.de";
    const [pages, rows] = await Promise.all([einstiegsseiten(), baumSeiten()]);
    tree(rows, null);
    tocEl.innerHTML = "";
    // Im Lesemodus steht der Hinweis auf die Freischaltung schon über dem Text (wiki_lesemodus.html), und angemeldet
    // ist das Konto bereits – deshalb dort ohne „anmelden“ und mit eigenem Text, wenn nichts freigegeben ist.
    // Im Lesemodus heißt die Seite nicht noch einmal „Strömipedia“ – das stehen schon Reiter und Hinweis darüber (UI/UX vor
    // dem Merge C5: vorher dreimal untereinander); die Pfadzeile mit nur dem Seitennamen fällt auf der Übersicht weg.
    const titel = lesemodus ? "Freigegebene Seiten" : "Öffentliche Strömipedia";
    const einleitung = lesemodus
      ? "Freigegebene Inhalte aus der Strömungsrettung."
      : `Freigegebene Inhalte aus der Strömungsrettung. Für alles Weitere: <a href="${STROEMIS.baseUrl}/login">anmelden</a>.`;
    const leer = lesemodus ? "Derzeit sind keine Seiten für alle Angemeldeten freigegeben." : "Derzeit sind keine Seiten freigegeben.";
    /* Die Einstiegsseiten als Karten wie auf der Übersicht der Strömipedia (wiki.js) und der Startseite: Titel, Zahl der
       Seiten, die ersten Unterseiten (/api/public/index, api_wiki.abschnitte) – vorher eine Liste. */
    // Mit dem Symbol der Seite wie auf der Startseite und der Übersicht der Strömipedia (wiki.js).
    const seite = (s) => `<a href="${prefix}${esc(s.slug)}">${s.icon ? esc(s.icon) + " " : ""}${esc(anzeige(s))}</a>`;
    const karte = (p) => {
      const mehr = (p.kinder || 0) - (p.unterseiten || []).length;
      return `<li class="wiki-karte"><h2>${seite(p)}</h2>
        <p class="wiki-karte-zahl">${p.seiten === 1 ? "1 Seite" : `${Number(p.seiten)} Seiten`}</p>
        ${(p.unterseiten || []).length ? `<ul>${p.unterseiten.map((u) => `<li>${seite(u)}</li>`).join("")}${mehr > 0
          ? `<li class="wiki-karte-mehr"><a href="${prefix}${esc(p.slug)}">… ${mehr} weitere<span class="nur-vorlesen"> ${mehr === 1 ? "Unterseite" : "Unterseiten"} von ${esc(p.title)}</span></a></li>` : ""}</ul>` : ""}</li>`;
    };
    if (lesemodus) shell.classList.add("uebersicht");
    content.innerHTML = `<h1 class="seitentitel">${titel}</h1>
      <p class="help">${einleitung}</p>
      ${pages.length ? `<ul class="wiki-karten">${pages.map(karte).join("")}</ul>` : `<p class="muted">${leer}</p>`}`;
    wire(content);
  }

  /* Trefferseite der Suche im Inhalt (Befund F1 der Critique vom 04.12.2026, Entscheidung „Trefferseite im Inhalt“) – wie
     in wiki.js (zeigeTreffer): start?suche=<Begriff>, Enter und „Alle Treffer zeigen“ mit pushState, Neuladen und Teilen
     zeigen sie wieder. Aufbau in markdown.js (MD.trefferseite); gesucht wird über /api/public/search (nur freigegebene
     Seiten), der Pfad kommt aus dem Baum des Lesers (/api/public/tree – nur freigegebene Seiten, darüber endet er). */
  const suchAdresse = (q) => `${start}?suche=${encodeURIComponent(q)}`;
  function sucheAusAdresse() {
    if (slugAusPfad()) return null;
    const q = new URLSearchParams(location.search).get("suche");
    return q === null ? null : q.trim();
  }
  function sucheOeffnen(q) {
    side.classList.remove("open");
    if (sucheAusAdresse() === q) history.replaceState({ suche: q }, "", suchAdresse(q));
    else history.pushState({ suche: q }, "", suchAdresse(q));
    zeigeTreffer(q);
  }
  function ansichtAusAdresse() {
    const q = sucheAusAdresse();
    if (q === null) return show(slugAusPfad());
    if (!q) { history.replaceState(history.state, "", start + location.hash); return show(""); }
    return zeigeTreffer(q);
  }
  async function zeigeTreffer(q) {
    const lauf = ++ladeLauf;
    shell.classList.remove("uebersicht");
    document.title = `Suche: ${q} – Strömipedia – strömis.de`;
    tocEl.innerHTML = "";
    if (stopSpy) { stopSpy(); stopSpy = null; }
    [searchInput, zeilenSuche && zeilenSuche.feld].forEach((f) => { if (f && f !== document.activeElement) f.value = q; });
    const rows = await baumSeiten();
    if (lauf !== ladeLauf) return;
    tree(rows, null);
    const byId = new Map(rows.map((r) => [r.id, r]));
    const pfad = (r) => {
      const weg = [], gesehen = new Set();
      for (let p = byId.get((byId.get(r.id) || {}).parent_id); p && !gesehen.has(p.id); p = byId.get(p.parent_id)) {
        gesehen.add(p.id);
        weg.unshift(p.title);
      }
      return weg;
    };
    await MD.trefferseite(content, {
      q,
      holen: (begriff) => get(`/api/public/search?q=${encodeURIComponent(begriff)}&alle=1`),
      adresse: (slug) => prefix + slug,
      uebersicht: start,
      pfad,
      zusatz: (r) => zusaetze.get(r.id) || "",
      hinweis: "Gesucht wird nur in den freigegebenen Seiten.",
      verdrahten: wire,
      aktuell: () => lauf === ladeLauf,
    });
  }

  /* Artikel suchen – im Feld über dem Seitenbaum und unter 1024 px in der Suchzeile oben im Inhalt (wiki_lesemodus.html,
     public.html; wie in der Strömipedia seit dem 02.11.2026, für den Lesemodus vom Nutzer am selben Tag bestätigt).
     Dieselbe Logik wie dort (MD.sucheVerdrahten, MD.suchzeileEinrichten in markdown.js), nur über /api/public/search:
     Gefunden werden ausschließlich freigegebene Seiten. */
  const searchInput = $("#wiki-search"), searchResults = $("#search-results");
  const artikelsuche = {
    suchen: async (q) => (await get(`/api/public/search?q=${encodeURIComponent(q)}`)).results,
    adresse: (slug) => prefix + slug,
    oeffnen: (href) => navigate(href.slice(prefix.length)),      // navigate schließt auch die Schublade
    titel: anzeige,
    alleZeigen: (q) => sucheOeffnen(q),
    alleAdresse: suchAdresse,
    // Im Lesemodus mit der Meldung aus common.js; public.html lädt common.js nicht – dort bleibt es still wie bisher.
    fehler: (text) => { if (window.S && S.toast) S.toast(text, true); },
  };
  MD.sucheVerdrahten(searchInput, searchResults, artikelsuche);
  const suchzeile = $("#wiki-suchzeile");
  const zeilenSuche = suchzeile && MD.sucheVerdrahten($("#zeilen-suche"), $("#zeilen-treffer"), { ...artikelsuche, zeile: suchzeile });
  MD.suchzeileEinrichten(shell, suchzeile, zeilenSuche, searchInput);
  // „Inhalt“ in der Suchzeile: das Inhaltsverzeichnis als Schublade von rechts (F13, markdown.js) – im Lesemodus gab es
  // unter 1180 px vorher keins. Zwischen 1024 und 1180 px steht die Suchzeile nicht; dort öffnet „Inhalt“ in der
  // Pfadzeile dieselbe Schublade (Plan Phase 5d, Rückfrage aus 5c – vorher ging es dort gar nicht zur Gliederung).
  MD.inhaltEinrichten(shell, ["#wiki-inhalt-knopf", ".lese-inhalt-knopf"], tocEl);

  $("#wiki-menu").addEventListener("click", () => side.classList.toggle("open"));
  // Tippen daneben oder Escape schließt die Schublade – wie im angemeldeten Wiki.
  document.addEventListener("pointerdown", (e) => {
    if (side.classList.contains("open") && !side.contains(e.target) && !e.target.closest("#wiki-menu")) side.classList.remove("open");
  }, true);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") side.classList.remove("open"); });
  /* Suchfeld der Startseite und der 404-Seite: /stroemipedia?suche=<Begriff> zeigt gleich die Trefferseite
     (ansichtAusAdresse, seit dem 04.12.2026 wie in wiki.js) – der Parameter bleibt in der Adresse stehen. */
  Promise.resolve(shell.dataset.slug ? show(shell.dataset.slug) : ansichtAusAdresse());
})();
