/* Gemeinsamer Markdown-Renderer: Docmost-Callouts (mit Emoji), mehrspaltige Abschnitte, Videos, TOC.
   Wird vom internen Wiki, der Editor-Vorschau, dem Lesemodus und den Riegenkarten benutzt – überall mit common.js (S). */
window.MD = (function () {
  const CALLOUTS = { info: "💡", warning: "⚠️", success: "✅", danger: "⛔", note: "📝", tip: "💡" };
  const VIDEO_RE = /\.(mp4|m4v|mov|webm)(\?.*)?$/i;
  const AUDIO_RE = /\.(mp3|m4a|ogg|oga|wav)(\?.*)?$/i;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* Hochgeladener HTML-Baustein (nur Redakteur/Admin, siehe api_wiki.upload_file) – eingebettet
     als gesandboxte <iframe>, nie als Teil der Seite selbst. Siehe EMBED_CSP in app/__init__.py.
     Zum Rahmen wird NUR eine eigene Datei: Pfad unter /media/wiki/, Endung .html, dahinter
     höchstens die Maße (#w=60%&h=420). Vorher genügte die Endung – eine fremde Adresse mit
     „.html“ wurde damit ebenfalls zum Rahmen, und der holte jede beliebige Seite in den Artikel,
     zwar gesandboxt, aber ohne dass jemand sie hochgeladen und damit verantwortet hätte. */
  const BAUSTEIN_RE = /^\/media\/wiki\/([^\s?#]+\.html)(?:#([^\s#]*))?$/i;
  const MASSE_RE = /^(?:w=\d{1,4}(?:px|%25|%)?(?:&h=\d{1,4})?|h=\d{1,4})?$/;
  function istBaustein(href) {
    const m = BAUSTEIN_RE.exec(String(href || ""));
    if (!m || m[1].split("/").includes("..")) return false;
    return MASSE_RE.test(m[2] || "");
  }

  /* Pastelltöne, aus denen die Hintergrundfarbe eines Callouts gewählt werden kann.
     Gespeichert wird der Name, nicht der Farbwert – so bleibt das Markdown lesbar und es
     kann nichts Fremdes in die Seite geraten. Die Farbwerte stehen einmal im Stylesheet (--co-<name>-fl in app.css);
     hier steht je Name nur der Verweis darauf, für die Farbfelder der Auswahl im Editor (Neubewertung vom 07.12.2026,
     C16 – vorher dieselben acht Werte ein zweites Mal als Hex). */
  const CALLOUT_FARBEN = Object.fromEntries(["rosa", "pfirsich", "sonne", "mint", "himmel", "flieder", "sand", "stein"]
    .map((name) => [name, `var(--co-${name}-fl)`]));

  /* Kopfzeile eines Callouts: ":::info", ":::info 🧗", ":::warning ⚠️ farbe:mint" */
  function parseHead(kind, rest) {
    kind = kind.toLowerCase();
    if (!(kind in CALLOUTS)) return null;
    let farbe = "";
    const emoji = String(rest || "").trim().replace(/(?:^|\s)farbe:([a-zäöü]+)\b/i, (t, f) => {
      if (f.toLowerCase() in CALLOUT_FARBEN) { farbe = f.toLowerCase(); return ""; }
      return t;
    }).trim();
    return { kind, emoji: emoji || CALLOUTS[kind], farbe };
  }

  function calloutHtml(kind, emoji, inner, farbe) {
    const f = farbe && farbe in CALLOUT_FARBEN ? ` co-farbe-${farbe}` : "";
    return `<div class="callout callout-${kind}${f}"><span class="callout-emoji" aria-hidden="true">${esc(emoji)}</span><div class="callout-body">${inner}</div></div>`;
  }

  const ALIGNS = new Set(["left", "center", "right", "justify"]);
  // Blöcke ohne eigenen Inhalt – sie werden erst beim Anzeigen gefüllt.
  const MARKERS = ["toc", "unterseiten", "seitenumbruch"];

  /* Einen :::-Block am Anfang von src finden – mit Verschachtelung (Accordion in Callout, Callout in Accordion …).
     Liefert { name, args, inner, raw } oder null. */
  /* Zeilen, die in einem GESCHLOSSENEN Codeblock liegen. Ein nicht geschlossener Fence darf den
     Rest nicht verschlucken – sonst fände der Parser das schließende ":::" nicht mehr und der
     ganze Block fiele als Fließtext heraus. */
  function fenceMask(lines) {
    const mask = new Array(lines.length).fill(false);
    let open = -1;
    let marker = null;
    for (let i = 0; i < lines.length; i++) {
      const m = /^[ \t]{0,3}(`{3,}|~{3,})\s*$/.exec(lines[i]);
      const o = /^[ \t]{0,3}(`{3,}|~{3,})/.exec(lines[i]);
      if (open < 0) {
        if (o) { open = i; marker = o[1][0]; }
        continue;
      }
      // Geschlossen wird nur durch eine Zeile aus demselben Zeichen, mindestens gleich lang.
      if (m && m[1][0] === marker) {
        for (let k = open; k <= i; k++) mask[k] = true;
        open = -1;
        marker = null;
      }
    }
    return mask;                       // ein offen gebliebener Fence bleibt unmarkiert
  }

  /* Einen :::-Block am Anfang von src finden – mit Verschachtelung (Accordion in Callout usw.).
     Bis zu drei führende Leerzeichen sind erlaubt: Docmost-Exporte rücken Blöcke gern ein. */
  function splitFence(src) {
    const head = /^[ \t]{0,3}:::[ \t]*([A-Za-z]+)([^\n]*)\n/.exec(src);
    if (!head) return null;
    const lines = src.split("\n");
    const inCode = fenceMask(lines);
    let depth = 1;
    for (let i = 1; i < lines.length; i++) {
      if (inCode[i]) continue;                       // ":::" im Codebeispiel zählt nicht
      const l = lines[i].replace(/^[ \t]{0,3}/, "");
      if (/^:::[ \t]*[A-Za-z]/.test(l) && !/:::[ \t]*$/.test(l.slice(3))) depth++;
      else if (/^:::[ \t]*$/.test(l)) {
        depth--;
        if (depth === 0) {
          let rawLines = i + 1;
          while (rawLines < lines.length && lines[rawLines].trim() === "") rawLines++;
          const raw = lines.slice(0, rawLines).join("\n") + (rawLines < lines.length ? "\n" : "");
          /* Abgezogen wird der GEMEINSAME Einzug aller nicht leeren Zeilen, höchstens drei
             Zeichen – nicht je Zeile bis zu drei. Sonst verlöre der eingerückte Unterpunkt
             einer Aufzählung seinen Einzug und stünde in der Leseansicht eine Ebene zu hoch,
             während der Editor ihn richtig eingerückt zeigt. */
          const rumpf = lines.slice(1, i);
          const vorn = (x) => /^[ \t]*/.exec(x)[0].length;
          const einzug = rumpf.reduce((n, x) => (x.trim() ? Math.min(n, vorn(x)) : n), 3);
          const inner = rumpf.map((x) => x.slice(Math.min(einzug, vorn(x)))).join("\n");
          return { name: head[1].toLowerCase(), args: (head[2] || "").trim(), inner, raw };
        }
      }
    }
    return null;
  }

  /* Spalten am "|||" trennen – aber weder an einem "|||" im Codeblock noch an einem, das zu
     einem verschachtelten Abschnitt gehört. Der Editor trennt genauso (teileSpalten in
     wiki.js); ohne die Tiefenzählung zerfiele "Spalten in Spalten" in beiden Ansichten
     unterschiedlich. */
  function splitColumns(inner) {
    const lines = inner.split("\n");
    const inCode = fenceMask(lines);
    const cols = [];
    let cur = [];
    let tiefe = 0;
    for (let i = 0; i < lines.length; i++) {
      const l = lines[i];
      if (!inCode[i]) {
        if (/^:::[ \t]*[A-Za-z]/.test(l) && !/:::[ \t]*$/.test(l.slice(3))) tiefe++;
        else if (/^:::[ \t]*$/.test(l)) { if (tiefe) tiefe--; }
        else if (!tiefe && /^[ \t]*\|\|\|[ \t]*$/.test(l)) { cols.push(cur.join("\n")); cur = []; continue; }
      }
      cur.push(l);
    }
    cols.push(cur.join("\n"));
    return cols;
  }

  const calloutBlock = {
    name: "calloutBlock",
    level: "block",
    start(src) { const m = src.match(/(?:^|\n)[ \t]{0,3}:::/); return m ? m.index + (m[0].startsWith("\n") ? 1 : 0) : undefined; },
    tokenizer(src) {
      const f = splitFence(src);
      if (f) {
        if (f.name === "columns") {
          const cols = splitColumns(f.inner).map((c) => this.lexer.blockTokens(c + "\n", []));
          return { type: "columnsBlock", raw: f.raw, cols };
        }
        if (f.name === "accordion") {
          /* Der Titel ist im Editor ein gewöhnlicher Absatz und lässt sich formatieren – fett, kursiv,
             Code, Link. Gespeichert steht das als Markdown in der Kopfzeile; bis 11.11.2026 kam es hier
             als bloßer Text an, und die Leseansicht zeigte die Sternchen (Rückmeldung des Nutzers). */
          const title = klappTitel(f.args) || "Details";
          return { type: "accordionBlock", raw: f.raw, title, titleTokens: this.lexer.inlineTokens(title),
                   tokens: this.lexer.blockTokens(f.inner + "\n", []) };
        }
        if (MARKERS.includes(f.name)) {
          return { type: "markerBlock", raw: f.raw, marker: f.name };
        }
        if (f.name === "align") {
          const mode = ALIGNS.has(f.args.toLowerCase()) ? f.args.toLowerCase() : "center";
          return { type: "alignBlock", raw: f.raw, mode, tokens: this.lexer.blockTokens(f.inner + "\n", []) };
        }
        const head = parseHead(f.name, f.args);
        if (head) return { type: "calloutBlock", raw: f.raw, ...head, tokens: this.lexer.blockTokens(f.inner + "\n", []) };
      }
      const m = /^:::[ \t]*(\w+)[ \t]+(.*?)[ \t]*:::[ \t]*(?:\n+|$)/.exec(src);
      if (m) {
        const head = parseHead(m[1], "");
        if (head) return { type: "calloutBlock", raw: m[0], ...head, inline: true, tokens: this.lexer.inlineTokens(m[2]) };
      }
    },
    renderer(token) {
      if (token.type === "accordionBlock") {
        return `<details class="accordion"><summary>${this.parser.parseInline(token.titleTokens)}</summary><div class="accordion-body">${this.parser.parse(token.tokens)}</div></details>`;
      }
      if (token.type === "markerBlock") {
        // Platzhalter – gefüllt wird er nach dem Rendern (enhance), wo der Seitenbaum bekannt ist.
        if (token.marker === "seitenumbruch") return '<div class="page-break" aria-hidden="true"></div>';
        return `<div class="md-marker" data-marker="${token.marker}"></div>`;
      }
      if (token.type === "alignBlock") {
        return `<div class="align-${token.mode}">${this.parser.parse(token.tokens)}</div>`;
      }
      if (token.type === "columnsBlock") {
        return `<div class="columns cols-${token.cols.length}">${token.cols.map((c) => `<div class="col">${this.parser.parse(c)}</div>`).join("")}</div>`;
      }
      const inner = token.inline ? this.parser.parseInline(token.tokens) : this.parser.parse(token.tokens);
      return calloutHtml(token.kind, token.emoji, inner, token.farbe);
    },
  };
  const columnsRenderer = { name: "columnsBlock", level: "block", renderer: calloutBlock.renderer };
  const accordionRenderer = { name: "accordionBlock", level: "block", renderer: calloutBlock.renderer };
  const alignRenderer = { name: "alignBlock", level: "block", renderer: calloutBlock.renderer };
  const markerRenderer = { name: "markerBlock", level: "block", renderer: calloutBlock.renderer };

  /* Einzeilige Callouts in Tabellenzellen (:::warning <details>…</details> :::) */
  const calloutInline = {
    name: "calloutInline",
    level: "inline",
    start(src) { const i = src.indexOf(":::"); return i < 0 ? undefined : i; },
    tokenizer(src) {
      const m = /^:::[ \t]*(\w+)[ \t]+([\s\S]*?)[ \t]*:::/.exec(src);
      if (m) {
        const head = parseHead(m[1], "");
        if (head) return { type: "calloutInline", raw: m[0], ...head, tokens: this.lexer.inlineTokens(m[2]) };
      }
    },
    renderer(token) { return calloutHtml(token.kind, token.emoji, this.parser.parseInline(token.tokens), token.farbe); },
  };

  /* Schmuckbild (Audit vom 07.12.2026, A17): Ein Bild, das nichts zeigt, was der Text nicht sagt, trägt als Beschreibung
     genau dieses Wort – ![Schmuckbild](bild.jpg). Ausgegeben wird es mit leerem alt (Vorleseprogramme übergehen es), in
     der Liste „Bilder ohne Beschreibung“ fehlt es. So unterscheidet es sich von einem Bild, das noch niemand beschrieben
     hat (leeres alt im Text). Die Marke steht im Alternativtext, weil der alles übersteht, was mit dem Text geschieht:
     Editor, „Als Markdown kopieren“, Export und Import (api_wiki.py SCHMUCKBILD – dieselbe Regel). */
  const SCHMUCKBILD = "Schmuckbild";
  const istSchmuckbild = (alt) => String(alt || "").trim().toLowerCase() === SCHMUCKBILD.toLowerCase();

  /* Bildbreite steckt als Fragment in der Adresse: ![Alt](bild.jpg#w=60%)
     Der WYSIWYG-Editor schreibt Adressen beim Speichern prozentkodiert zurück ("%" wird "%25").
     Beide Schreibweisen werden gelesen, sonst ginge die Breite beim ersten Speichern verloren. */
  /* Breite und Höhe aus dem Fragment: "#w=60%", "#w=60%&h=420" oder nur "#h=420". Die Breite
     wie bei Bildern in Prozent oder Pixeln, die Höhe immer in Pixeln – ein Rahmen hat anders
     als ein Bild keine Höhe, die sich aus seinem Inhalt ergäbe. Liefert { w: "60%"|"420"|"",
     h: 420|null }. Bilder kennen nur die Breite; die Höhe steht nur an HTML-Bausteinen. */
  function embedMasse(href) {
    const s = String(href || "");
    const frag = s.indexOf("#") >= 0 ? s.slice(s.indexOf("#") + 1) : "";
    const w = /(?:^|&)w=(\d{1,4})(px|%25|%)?(?:&|$)/.exec(frag);
    const h = /(?:^|&)h=(\d{1,4})(?:&|$)/.exec(frag);
    return { w: w ? (w[2] === "%" || w[2] === "%25" ? w[1] + "%" : w[1]) : "", h: h ? +h[1] : null };
  }

  function imageWidth(href) {
    return embedMasse(href).w;
  }

  /* Breite und Höhe der Artikelbilder (Audit vom 04.12.2026, A3): Die Seite bringt sie mit (api_wiki.page_json,
     „bildmasse“: Pfad unter /media/wiki/ → [Breite, Höhe]); bildmasse() merkt sie sich, der Renderer schreibt sie an das
     <img>. So steht der Platz, bevor ein Bild geladen ist (loading="lazy"), und der Text rutscht nicht nach. */
  const MASSE = {};
  function bildmasse(m) {
    if (m && typeof m === "object") Object.assign(MASSE, m);
  }
  function masseVon(href) {
    let pfad = String(href || "").replace(/[#?].*$/, "");
    if (!pfad.startsWith("/media/wiki/")) return null;
    pfad = pfad.slice("/media/wiki/".length);
    try { pfad = decodeURIComponent(pfad); } catch (e) { /* bleibt, wie er steht */ }
    const m = MASSE[pfad.replace(/^\/+/, "")];
    return Array.isArray(m) && m[0] > 0 && m[1] > 0 ? m : null;
  }
  /* Die Größenangaben am <img>: ohne eigene Breite die Maße des Bildes; mit Breite in px die passende Höhe; mit Breite
     in % nur sie (eine Höhe ließe sich nicht in % angeben). */
  function bildGroesse(href) {
    const w = imageWidth(href);
    const m = masseVon(href);
    if (m && !w) return ` width="${m[0]}" height="${m[1]}"${bildQuellen(href, m, "")}`;
    if (m && /^\d+$/.test(w)) return ` width="${esc(w)}" height="${Math.max(1, Math.round(w * m[1] / m[0]))}"${bildQuellen(href, m, w)}`;
    // Breite in %: Das Seitenverhältnis reicht nachbearbeiten() als Stil nach (data-masse) – so steht auch hier der Platz.
    return w ? ` width="${esc(w)}"${m ? ` data-masse="${m[0]}x${m[1]}"${bildQuellen(href, m, "")}` : ""}` : "";
  }

  /* Schmalere Fassungen eines großen Artikelbildes (Audit vom 07.12.2026, A3): Der Server liefert JPEG, PNG und WebP
     unter „?b=<Breite>“ auch in 400, 1000 und 1800 px Breite (images.WIKI_STUFEN). srcset nennt die Fassungen, die
     deutlich schmaler sind als das Bild, und zuletzt das Bild selbst; der Browser wählt nach Anzeigebreite (sizes) und
     Pixeldichte. sizes ist bei einer Breite in px genau sie, sonst vorerst die Lesespalte – nachbearbeiten() misst nach
     (Tabelle, Spalten, Telefon). src bleibt das Bild selbst: für die Großansicht, das Bildmenü und Browser ohne srcset. */
  const STUFEN = [400, 1000, 1800];
  const LESESPALTE = 690;                  // --lesebreite in app.css
  function bildQuellen(href, m, breitePx) {
    const pfad = String(href).replace(/[#?].*$/, "");
    // Leerraum oder Komma in der Adresse trennten in srcset die Einträge – dann lieber ohne.
    if (!/\.(jpe?g|png|webp)$/i.test(pfad) || /[\s,]/.test(pfad)) return "";
    const stufen = STUFEN.filter((s) => s <= m[0] * 0.8);
    if (!stufen.length) return "";
    const quellen = stufen.map((s) => `${pfad}?b=${s} ${s}w`).concat(`${pfad} ${m[0]}w`).join(", ");
    const sizes = breitePx ? `${breitePx}px` : `(max-width: ${LESESPALTE}px) 100vw, ${LESESPALTE}px`;
    return ` srcset="${esc(quellen)}" sizes="${esc(sizes)}"${breitePx ? "" : ' data-sizes="messen"'}`;
  }
  /* Die gemessene Anzeigebreite als sizes – nur für Bilder ohne Breite in px und nur, solange sie Platz einnehmen (in
     einer zugeklappten Box bleibt die Lesespalte stehen). Greift max-height, zählt die sichtbare Breite, nicht der Kasten
     (object-fit: contain, app.css). Läuft gleich nach dem Einsetzen: Die Bilder laden erst, wenn sie ins Bild kommen
     (loading="lazy") – bis dahin steht die richtige Breite da. */
  function bildSizesMessen(wurzel) {
    wurzel.querySelectorAll('img[data-sizes="messen"]').forEach((img) => {
      const r = img.getBoundingClientRect();
      const b = +img.getAttribute("width"), h = +img.getAttribute("height");
      const masse = (img.getAttribute("data-masse") || "").split("x").map(Number);
      const verh = b > 0 && h > 0 ? b / h : masse[0] > 0 && masse[1] > 0 ? masse[0] / masse[1] : 0;
      if (!(r.width > 0 && r.height > 0)) return;
      const breite = Math.max(1, Math.ceil(verh ? Math.min(r.width, r.height * verh) : r.width));
      if (img.sizes !== `${breite}px`) img.sizes = `${breite}px`;
    });
  }
  // Fenster gedreht oder verbreitert: neu messen, damit der Browser bei Bedarf die breitere Fassung holt.
  let messUhr = null;
  window.addEventListener("resize", () => {
    clearTimeout(messUhr);
    messUhr = setTimeout(() => bildSizesMessen(document), 250);
  });

  /* --- Auszeichnungen, die Markdown selbst nicht kennt -----------------------------------
     Unterstreichen, Hervorheben, Hoch- und Tiefstellen gibt es in Docmost, in Markdown aber
     nicht. Gespeichert wird deshalb eine reine Textschreibweise:

         ++unterstrichen++   ==hervorgehoben==   10^3^   H~2~O

     Rohes HTML (<u>, <mark>, <sub>, <sup>) wäre die naheliegende Alternative, überlebt aber
     den WYSIWYG-Editor nicht: er kennt diese Auszeichnungen nicht und wirft sie beim Speichern
     ersatzlos weg. Die Textschreibweise reicht er dagegen unverändert durch (siehe wiki.js,
     widgetRules). Bestehende Seiten mit rohem HTML werden beim Öffnen des Editors einmalig
     umgeschrieben – gerendert wird beides. */
  // Der Inhalt darf keine weitere Auszeichnung enthalten: Toast UI baut daraus ein Widget und
  // schneidet beim ersten verschachtelten Element still ab – aus "==A **b** C==" würde "==A **b**",
  // der Rest wäre beim Speichern verloren. Deshalb sind * _ ` [ ] und die Trennzeichen selbst
  // im Inhalt ausgeschlossen; er darf zudem weder mit Leerzeichen beginnen noch enden.
  const MARKS = [
    { tag: "u",    delim: "++", name: "markUnderline",
      re:     /^\+\+([^\s=+~^*_`[\]\n](?:[^=+~^*_`[\]\n]*[^\s=+~^*_`[\]\n])?)\+\+/,
      widget:  /\+\+([^\s=+~^*_`[\]\n](?:[^=+~^*_`[\]\n]*[^\s=+~^*_`[\]\n])?)\+\+/ },
    { tag: "mark", delim: "==", name: "markHighlight",
      re:     /^==([^\s=+~^*_`[\]\n](?:[^=+~^*_`[\]\n]*[^\s=+~^*_`[\]\n])?)==/,
      widget:  /==([^\s=+~^*_`[\]\n](?:[^=+~^*_`[\]\n]*[^\s=+~^*_`[\]\n])?)==/ },
    { tag: "sup",  delim: "^",  name: "markSup",
      re:     /^\^([^\s=+~^*_`[\]\n]+)\^/,
      widget:  /\^([^\s=+~^*_`[\]\n]+)\^/ },
    // Tiefstellen nutzt eine einzelne Tilde – die doppelte gehört zu ~~durchgestrichen~~.
    { tag: "sub",  delim: "~",  name: "markSub",
      re:     /^~(?!~)([^\s=+~^*_`[\]\n]+)~(?!~)/,
      widget: /(?<!~)~([^\s=+~^*_`[\]\n]+)~(?!~)/ },
  ];

  /* Textfarbe im Fließtext: {{rot:Text}}. Bewusst nur die Farben aus dem Handbuch CD –
     freie Farbwahl widerspricht dem Gestaltungsraster. */
  // Welcher Name welchen Farbwert bekommt, steht im Stylesheet (.tc-rot …); hier zählt nur die Auswahl.
  const COLOR_NAMES = ["rot", "blau", "gruen", "grau", "gelb"];
  const colorMark = {
    name: "colorMark",
    level: "inline",
    start(src) { const i = src.indexOf("{{"); return i < 0 ? undefined : i; },
    tokenizer(src) {
      const m = /^\{\{(rot|blau|gruen|grau|gelb):([^}\n]{1,200})\}\}/.exec(src);
      if (m) return { type: "colorMark", raw: m[0], color: m[1], tokens: this.lexer.inlineTokens(m[2]) };
    },
    renderer(token) {
      return `<span class="tc tc-${token.color}">${this.parser.parseInline(token.tokens)}</span>`;
    },
  };

  /* Statusmarke im Fließtext: {status:offen} */
  const STATUS_COLORS = { offen: "warn", "in pruefung": "warn", "in prüfung": "warn", geprueft: "ok",
                          "geprüft": "ok", freigegeben: "ok", entwurf: "grau", veraltet: "danger" };
  const statusMark = {
    name: "statusMark",
    level: "inline",
    start(src) { const i = src.indexOf("{status:"); return i < 0 ? undefined : i; },
    tokenizer(src) {
      const m = /^\{status:([^}\n]{1,40})\}/.exec(src);
      if (m) return { type: "statusMark", raw: m[0], label: m[1].trim() };
    },
    renderer(token) {
      const cls = STATUS_COLORS[token.label.toLowerCase()] || "grau";
      return `<span class="status-badge status-${cls}">${esc(token.label)}</span>`;
    },
  };

  const markExtensions = MARKS.map((m) => ({
    name: m.name,
    level: "inline",
    start(src) { const i = src.indexOf(m.delim); return i < 0 ? undefined : i; },
    tokenizer(src) {
      const hit = m.re.exec(src);
      if (hit) return { type: m.name, raw: hit[0], tokens: this.lexer.inlineTokens(hit[1]) };
    },
    renderer(token) { return `<${m.tag}>${this.parser.parseInline(token.tokens)}</${m.tag}>`; },
  }));

  /* Zeichen, das im Editorformat für einen harten Zeilenumbruch steht (U+2424, „SYMBOL FOR
     NEWLINE"). Der Editor kennt keinen Umbruchknoten – ohne diesen Umweg verschwände ein mit
     zwei Leerzeichen gesetzter Umbruch beim Öffnen, und die Wörter davor und danach klebten
     aneinander. Im gespeicherten Markdown steht das Zeichen nie. */
  const UMBRUCH = "\u2424";

  /* Regeln für den WYSIWYG-Editor: gleiche Schreibweise, nur ohne Zeilenanker. */
  function widgetRules() {
    const extra = [
      { rule: /\u2424/, toDOM() { return document.createElement("br"); } },
      { rule: /\{\{(rot|blau|gruen|grau|gelb):([^}\n]{1,200})\}\}/,
        toDOM(text) {
          const m = /\{\{(rot|blau|gruen|grau|gelb):([^}\n]{1,200})\}\}/.exec(text);
          const el = document.createElement("span");
          el.className = "tc tc-" + (m ? m[1] : "grau");
          el.textContent = m ? m[2] : text;
          return el;
        } },
      { rule: /\{status:[^}\n]{1,40}\}/,
        toDOM(text) {
          const m = /\{status:([^}\n]{1,40})\}/.exec(text);
          const label = m ? m[1].trim() : text;
          const el = document.createElement("span");
          el.className = "status-badge status-" + (STATUS_COLORS[label.toLowerCase()] || "grau");
          el.textContent = label;
          return el;
        } },
    ];
    return extra.concat(MARKS.map((m) => ({
      rule: m.widget,
      toDOM(text) {
        const hit = m.widget.exec(text);
        const el = document.createElement(m.tag);
        el.textContent = hit ? hit[1] : text;
        return el;
      },
    })));
  }


  const MARK_BY_TAG = { u: "++", mark: "==", sup: "^", sub: "~" };

  /* <u>…</u> und Verwandte (etwa aus einem Docmost-Import) in die Textschreibweise bringen.
     Nur einfache Inhalte werden angefasst; alles Verschachtelte bleibt unverändert stehen. */
  function htmlMarksToSyntax(md) {
    return String(md || "").replace(/<(u|mark|sub|sup)>([\s\S]*?)<\/\1>/gi, (all, tag, inner) => {
      const t = tag.toLowerCase(), d = MARK_BY_TAG[t];
      if (!inner || /[<>\n]/.test(inner) || inner.includes(d)) return all;
      const text = inner.trim();
      if (!text) return all;
      if ((t === "sub" || t === "sup") && /\s/.test(text)) return all;  // dort sind Leerzeichen nicht darstellbar
      return d + text + d;
    });
  }

  /* Auswahl im Editor auszeichnen: liefert die Zeichenfolge oder "" bei unpassendem Text. */
  function wrapMark(tag, text) {
    const d = MARK_BY_TAG[tag];
    const t = String(text || "").trim();
    if (!d || !t || t.includes(d)) return "";
    if ((tag === "sub" || tag === "sup") && /\s/.test(t)) return "";
    return d + t + d;
  }

  /* Anhänge (PDF, Word, Tabellen, ZIP, GPX …) werden als beschriftete Schaltfläche gezeigt. */
  const FILE_RE = /\.(pdf|docx?|odt|rtf|xlsx?|ods|csv|pptx?|odp|txt|zip|gpx|kmz?)$/i;
  const FILE_ICON = {
    pdf: "📕", doc: "📘", docx: "📘", odt: "📘", rtf: "📘",
    xls: "📗", xlsx: "📗", ods: "📗", csv: "📗",
    ppt: "📙", pptx: "📙", odp: "📙",
    txt: "📄", zip: "🗜️", gpx: "🗺️", kml: "🗺️", kmz: "🗺️",
  };

  const renderer = {
    link(href, title, text) {
      const tok = typeof href === "object" ? href : null;
      const url = tok ? tok.href : href;
      const label = tok ? tok.text : text;
      const m = FILE_RE.exec(String(url || "").split("?")[0]);
      // Nur hochgeladene Anhänge bekommen die Schaltfläche, alles andere bleibt ein normaler Link.
      if (!m || !/^\/media\/wiki\//.test(url)) return false;
      const icon = FILE_ICON[m[1].toLowerCase()] || "📄";
      return `<a class="attachment" href="${esc(url)}" target="_blank" rel="noopener">`
        + `<span class="att-icon" aria-hidden="true">${icon}</span>`
        + `<span class="att-name">${esc(label || url)}</span>`
        + `<span class="att-ext">${esc(m[1].toUpperCase())}</span></a>`;
    },
    image(href, title, text) {
      if (typeof href === "object") { const t = href; href = t.href; title = t.title; text = t.text; }
      if (VIDEO_RE.test(href || "")) {
        return `<video controls preload="metadata" src="${esc(href)}"${title ? ` title="${esc(title)}"` : ""}></video>`;
      }
      if (AUDIO_RE.test(href || "")) {
        return `<audio controls preload="metadata" src="${esc(href)}"${title ? ` title="${esc(title)}"` : ""}></audio>`;
      }
      if (istBaustein(href)) {
        /* Hier entsteht noch kein Rahmen. DOMPurify verbietet <iframe> grundsätzlich (siehe
           REINIGUNG), und das soll so bleiben – ein rohes <iframe> im Seitentext kommt damit
           nie durch. Genau daran scheiterte aber auch der eigene Rahmen: Er wurde mit
           herausgefiltert, und der Baustein stand nur im Editor, nie im Artikel. Der Renderer
           setzt deshalb einen Platzhalter; nachbearbeiten() macht daraus den Rahmen – aus der
           geprüften Adresse, nicht aus dem HTML. Wo keine Nachbearbeitung läuft (Verlauf),
           steht wenigstens der Dateiname da. */
        const name = href.replace(/^\/media\/wiki\//, "").replace(/#.*$/, "");
        return `<span class="html-embed-platz" data-src="${esc(href)}" data-titel="${esc(text || "")}">HTML-Baustein: ${esc(name)}</span>`;
      }
      const img = `<img src="${esc(href)}" alt="${esc(istSchmuckbild(text) ? "" : text || "")}"${bildGroesse(href)} loading="lazy">`;
      // Der Titel eines Bildes ist die Bildunterschrift: ![Alt](bild.jpg "Unterschrift")
      return title ? `<figure>${img}<figcaption>${esc(title)}</figcaption></figure>` : img;
    },
  };

  marked.use({ gfm: true, breaks: false, renderer,
    extensions: [calloutBlock, columnsRenderer, accordionRenderer, alignRenderer, markerRenderer,
                 calloutInline,
                 statusMark, colorMark, ...markExtensions] });

  /* Eine Zeile, die nur aus "<br>" besteht, ist eine gesetzte Leerzeile. Markdown liest daraus
     einen HTML-Block – und der zieht den unmittelbar folgenden Absatz mit hinein, der damit
     spurlos verschwindet. Ältere Seiten tragen diese Schreibweise noch (der Editor schreibt
     inzwischen "&nbsp;"), deshalb wird sie hier beim Anzeigen begradigt: ein eigener Absatz,
     mit Leerzeilen ringsum. Im Codeblock bleibt jede Zeile, wie sie ist. */
  /* Zellen einer Markdown-Tabellenzeile – ein escaptes "\\|" trennt nicht. */
  function zellen(zeile) {
    return zeile.trim().replace(/^\||\|$/g, "").split(/(?<!\\)\|/);
  }
  /* Eine Kopfzeile mit verbundenen Zellen hat weniger Zellen als die Trennzeile darunter
     ("| A | @cols=2:B |" über "| --- | --- | --- |"). GFM verlangt dieselbe Anzahl, sonst ist
     es gar keine Tabelle – marked ließe die Zeilen als Text stehen. Die fehlenden Zellen
     werden deshalb vor dem Rendern ergänzt; in der Anzeige verschwinden sie wieder
     (siehe verbundeneZellen). */
  function tabellenkoepfeFuellen(md) {
    if (md.indexOf("@cols=") < 0 && md.indexOf("@rows=") < 0) return md;
    const zeilen = md.split("\n");
    const maske = fenceMask(zeilen);
    for (let i = 1; i < zeilen.length; i++) {
      if (maske[i] || !/^[ \t]*\|[\s:|-]*\|[ \t]*$/.test(zeilen[i])) continue;   // Trennzeile?
      if (!/-/.test(zeilen[i])) continue;
      const soll = zellen(zeilen[i]).length;
      const kopf = zeilen[i - 1];
      if (!/^[ \t]*\|/.test(kopf)) continue;
      const ist = zellen(kopf).length;
      if (ist >= soll) continue;
      zeilen[i - 1] = kopf.trimEnd().replace(/\|[ \t]*$/, "|") + " |".repeat(soll - ist);
    }
    return zeilen.join("\n");
  }

  function leerzeilenBegradigen(md) {
    const zeilen = String(md).split("\n");
    if (!zeilen.some((z) => /^[ \t]*<br\s*\/?>[ \t]*$/i.test(z))) return md;
    const maske = fenceMask(zeilen);
    const raus = [];
    zeilen.forEach((z, i) => {
      if (!maske[i] && /^[ \t]*<br\s*\/?>[ \t]*$/i.test(z)) {
        if (raus.length && raus[raus.length - 1].trim()) raus.push("");
        raus.push("&nbsp;", "");
        return;
      }
      if (!maske[i] && !z.trim() && raus.length && !raus[raus.length - 1].trim()) return;
      raus.push(z);
    });
    return raus.join("\n");
  }

  /* Was DOMPurify zusätzlich durchlässt und was ausdrücklich nicht. Ein Artikel darf Filme
     zeigen, aber weder Formulare noch Stilblöcke mitbringen: Ein <style> im Text stellte die
     Oberfläche aller Leser um, ein <form> täuschte Eingaben vor. Dasselbe gilt für das
     style-Attribut: Die CSP erlaubt Inline-Stile, und ein <div style="position:fixed;inset:0">
     legte sich über die ganze Oberfläche jedes Lesers. Was ein Artikel an Gestalt braucht,
     läuft über Klassen (Callout-Farben, Ausrichtung) und Attribute (Bildbreite über width).
     Und ids, die der Rahmen selbst benutzt (dlg, toast, article …), dürfen im Inhalt nicht
     vorkommen – sonst fände getElementById das Element im Artikel statt das des Rahmens
     (DOM-Clobbering). */
  const REINIGUNG = { ADD_TAGS: ["video", "audio", "source"],
                      ADD_ATTR: ["target", "controls", "preload", "playsinline"],
                      FORBID_TAGS: ["style", "form", "textarea", "select", "button", "dialog", "iframe"],
                      FORBID_ATTR: ["style"] };
  /* Jede Kennung und jeder Kennungsvorsatz, den Wiki, öffentlicher Bereich und Rahmen (base.html,
     common.js) selbst vergeben – ohne Abschluss, also als Vorsatz: "dlg" deckt auch "dlg-body".
     Verifiziert war: Ein <span id="logout"> im Artikel meldete beim Anklicken ab, ein
     <div id="info-verweise"> fing die Verweisliste der Seitenangaben ab. Die Prüfungsseite räumt
     die ids gerenderter Beschreibungen selbst weg (pruefungen.js, md()). */
  const RAHMEN_ID = /^(dlg|toast|toc|comments|article|tree|map|banner|favorites|editor|side|fab|logout|ck|wiki-|pg-|ed-|lb-|al-|up-|au-|sh-|ic-|lk-|be-|ce-|dr-|loc-|imp-|p-|h-|btn-|comment-|search-|seiten-|info-|c-|em-|fr-|tb-|eb-|bs-|alt-|iw-|ih-|rev-|home-)/;
  const KENNUNG_RE = /^[A-Za-z][\w-]*$/;
  /* Für Überschriften gilt die Regel enger als für ids im Inhalt: nur die ganzen Wörter des Rahmens
     („toc“, „toc-2“ – nicht „toastbrot“, nicht „mappe“) und seine Vorsätze aus mindestens zwei
     Buchstaben. Ein Anker wie „#p-seil“, „#banner“ oder „#2024“ bleibt, was er immer war: Links
     darauf stehen in anderen Seiten, in Lesezeichen und in verschickten Adressen. */
  const RAHMEN_H = /^(?:(?:dlg|toast|toc|comments|article|tree|map|favorites|editor|logout|ck)(?:-|$)|(?:wiki|pg|ed|lb|al|up|au|sh|ic|lk|be|ce|dr|loc|imp|btn|comment|search|seiten|info|em|fr|tb|eb|bs|alt|iw|ih|rev|home)-)/;
  /* Aufgabenlisten („* [ ] offen“) brauchen ein <input type=checkbox> – das ist der einzige
     Grund, aus dem hier überhaupt ein Eingabefeld stehen darf. Alles andere fliegt raus, und
     auch die Kästchen bleiben abgeschaltet: Ein Artikel soll nichts entgegennehmen. */
  DOMPurify.addHook("uponSanitizeElement", (node, data) => {
    if (data.tagName !== "input") return;
    if ((node.getAttribute("type") || "").toLowerCase() !== "checkbox") { node.remove(); return; }
    for (const a of [...node.attributes]) {
      if (!["type", "checked", "disabled", "class"].includes(a.name)) node.removeAttribute(a.name);
    }
    node.setAttribute("disabled", "");
  });
  DOMPurify.addHook("uponSanitizeAttribute", (node, data) => {
    if (data.attrName === "id" && (!KENNUNG_RE.test(data.attrValue) || RAHMEN_ID.test(data.attrValue))) {
      data.keepAttr = false;
    }
  });
  /* Jede Kopfzelle sagt Vorlesehilfen, wofür sie steht (Audit A6, WCAG 1.3.1): im Tabellenkopf – und in einer Zeile nur
     aus Kopfzellen (rohes HTML ohne <thead>) – scope="col", sonst ist sie der Kopf ihrer Zeile (scope="row"). Ein
     mitgebrachtes gültiges scope bleibt. */
  const SCOPE = ["col", "row", "colgroup", "rowgroup"];
  DOMPurify.addHook("afterSanitizeAttributes", (node) => {
    if (node.nodeName !== "TH" || SCOPE.includes((node.getAttribute("scope") || "").toLowerCase())) return;
    const zeile = node.parentNode;
    const kopf = !zeile || (zeile.parentNode && zeile.parentNode.nodeName === "THEAD")
      || [...zeile.children].every((z) => z.nodeName === "TH");
    node.setAttribute("scope", kopf ? "col" : "row");
  });

  /* Dieselbe Reinigung für alles, was von außen in die Seite will. Die Editoren (wiki.js,
     pruefungen.js) bekommen sie als Option "sanitizer" mit – Toast UI 3.2.2 ruft sie aber nur in
     der Markdown-Vorschau und in eigenen HTML-Renderern auf; eingefügtes HTML im WYSIWYG-Pfad
     reinigt weiter seine mitgebrachte alte DOMPurify-Kopie (2.3.3), danach schneidet ProseMirror
     alles ab, was sein Schema nicht kennt. Der Schutz der Leser liegt in der Leseansicht: Was der
     Editor speichert, läuft beim Anzeigen immer noch einmal durch render() und damit hier durch. */
  const reinigen = (html) => DOMPurify.sanitize(html, REINIGUNG);

  function render(md) {
    let html;
    try { html = marked.parse(tabellenkoepfeFuellen(leerzeilenBegradigen(md || ""))); } catch (e) { html = `<p class="error">Markdown konnte nicht gerendert werden: ${esc(e.message)}</p>`; }
    return reinigen(html);
  }

  /* decodeURIComponent wirft bei einer kaputten Prozentfolge ("%E0%A4%A") – und so eine steht
     schnell in einer Adresse oder einem Anker, den jemand von Hand getippt hat. Dann lieber der
     Rohwert als ein Fehler, der den ganzen Seitenaufbau abbricht. */
  const entziffern = (t) => { try { return decodeURIComponent(t); } catch (e) { return t; } };

  /* Der Seitentitel steht als h1 über dem Artikel – im Text darf keine zweite stehen (Audit vom 07.12.2026, A13; Plan
     Phase 6, Zusatz 2). Die erste „Überschrift 1“ des Texts, die dem Titel gleicht, ist die Titelzeile und kommt heraus
     – auch wenn ein Block über ihr steht (ein Bild über dem Titel); jede weitere wird als h2 ausgegeben, mit allem, was
     sie trägt. Der gespeicherte Text bleibt. Vor buildToc rufen: Das Inhaltsverzeichnis führt sie dann als h2. Für die
     Leseansicht (wiki.js), den Lesemodus (public.js) und das Verzeichnis einer Seite ohne eigenen Text. */
  function titelzeileHeraus(root, titel) {
    const soll = String(titel || "").trim().toLowerCase();
    const alle = [...root.querySelectorAll("h1")];
    const zeile = alle.find((h) => h.textContent.trim().toLowerCase() === soll);
    alle.forEach((h) => {
      if (h === zeile) { h.remove(); return; }
      const h2 = document.createElement("h2");
      [...h.attributes].forEach((a) => h2.setAttribute(a.name, a.value));
      h2.append(...h.childNodes);
      h.replaceWith(h2);
    });
  }

  /* Überschriften mit IDs versehen und Gliederung liefern */
  function buildToc(root) {
    const used = new Set();
    const items = [];
    root.querySelectorAll("h1, h2, h3, h4, h5").forEach((h) => {
      // Die id wird immer aus dem Text gebildet – eine mitgebrachte (rohes HTML, Import) käme
      // ungeprüft in ein href und war so ein Weg am Sanitizer vorbei in die Leiste.
      /* Ohne den Anker rechnen: Sein "#" steht im textContent und flösse in die Kennung ein.
         Heute fällt es am Ende weg, sobald es aber einmal nicht am Rand steht, verschöbe sich
         die Kennung bei jedem weiteren Lauf. */
      const roh = [...h.childNodes].filter((n) => !(n.nodeType === 1 && n.classList.contains("h-anchor")))
        .map((n) => n.textContent).join("");
      let id = roh.trim().toLowerCase().replace(/[äöüß]/g, (c) => ({ ä: "ae", ö: "oe", ü: "ue", ß: "ss" }[c]))
        .replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "abschnitt";
      /* Eine Überschrift „PG Präsenz“ ergäbe "pg-praesenz" – und die Marke mit dieser Kennung
         entsteht erst beim Herzschlag, die Prüfung gegen vorhandene Elemente unten sieht sie also
         nicht. praesenzAnzeigen (wiki.js) löschte dann die Überschrift statt der Marke. Deshalb
         ein Zusatz, sobald die Kennung ein Wort oder einen Vorsatz des Rahmens trifft (RAHMEN_H).
         Alle anderen Anker („#einleitung“, „#2024“) bleiben, wie sie sind. */
      if (RAHMEN_H.test(id)) id += "-abschnitt";
      let n = 2, base = id;
      // Zweimal derselbe Abschnittsname – und: Eine Überschrift „Toc“ oder „Tree“ ergäbe eine
      // Kennung, die es im Rahmen schon gibt (die Leiste, der Seitenbaum). getElementById
      // fände dann das Falsche.
      const fremd = (x) => { const el = document.getElementById(x); return !!el && !root.contains(el); };
      while (used.has(id) || fremd(id)) id = `${base}-${n++}`;
      used.add(id);
      h.id = id;
      // Ohne den Anker: Sonst stünde in der Leiste „Ankertechnik#“.
      items.push({ id, level: +h.tagName[1], text: roh.trim() });
    });
    return items;
  }

  /* Nachbearbeitung des gerenderten Artikels – für Strömipedia und Lesemodus gleich:
     breite Tabellen bekommen einen eigenen Scrollbereich (sonst schieben sie die Spalte auf),
     Codeblöcke einen Kopierknopf, Überschriften einen anklickbaren Anker. */
  /* Alles, was aus dem gerenderten HTML erst den fertigen Artikel macht: Bildunterschrift und
     Vollbild, verbundene Tabellenzellen, Scrollbereich, Kopierknopf am Code, Sortierknöpfe und
     die Anker an den Überschriften. */
  /* Der Rahmen eines HTML-Bausteins – in Leseansicht und Editor derselbe. "allow-scripts" ohne
     "allow-same-origin": der Baustein darf sein eigenes Skript ausführen, bekommt aber nie
     Cookies, Sitzung oder DOM dieser Seite zu sehen (siehe _EMBED_CSP in app/__init__.py, die
     serverseitig dasselbe zusätzlich erzwingt). Gebaut wird er aus Attributen, nie aus HTML –
     und nur für eine Adresse, die istBaustein() für gut befunden hat. */
  function bausteinElement(src, titel) {
    const el = document.createElement("iframe");
    el.className = "html-embed";
    el.setAttribute("sandbox", "allow-scripts");
    el.setAttribute("loading", "lazy");
    el.setAttribute("referrerpolicy", "no-referrer");
    el.setAttribute("title", titel || "Eingebettete Seite");
    el.setAttribute("src", src);
    bausteinMasse(el, src);
    return el;
  }

  /* Die Maße aus dem Fragment anlegen: die Breite an "el", die Höhe an "hoehenEl" (ohne Angabe
     ebenfalls an "el"). Im Editor trägt eine Hülle die Breite und der Rahmen die Höhe – ein
     Prozentwert am Rahmen selbst bezöge sich sonst auf die Hülle, die sich nach ihm richtet.
     Ohne Angabe gilt die Vorgabe aus dem Stylesheet; eine gesetzte Breite darf die Textspalte
     ausfüllen, deshalb fällt die enge Vorgabe (max-width) dann weg. */
  function bausteinMasse(el, src, hoehenEl) {
    const { w, h } = embedMasse(src);
    el.style.width = w ? (/%$/.test(w) ? w : `${w}px`) : "";
    el.style.maxWidth = w ? "100%" : "";
    (hoehenEl || el).style.height = h ? `${h}px` : "";
  }

  function nachbearbeiten(wurzel) {
    // HTML-Bausteine: der Platzhalter des Renderers wird zum gesandboxten Rahmen – nur für eine
    // Adresse, die istBaustein() noch einmal prüft. Alles andere bleibt der Hinweis mit Namen.
    wurzel.querySelectorAll(".html-embed-platz[data-src]").forEach((platz) => {
      const src = platz.getAttribute("data-src") || "";
      if (!istBaustein(src)) return;
      platz.replaceWith(bausteinElement(src, platz.getAttribute("data-titel") || ""));
    });

    // Bildunterschrift: ein kursiver Absatz direkt unter dem Bild wird zur Beschriftung.
    // Diese Schreibweise überlebt den WYSIWYG-Editor, ein Bildtitel ("…") dagegen nicht.
    wurzel.querySelectorAll("p > img:only-child").forEach((img) => {
      const para = img.parentElement;
      const next = para.nextElementSibling;
      if (!next || next.tagName !== "P") return;
      const em = next.firstElementChild;
      if (!em || em.tagName !== "EM" || next.childNodes.length !== 1) return;
      const fig = document.createElement("figure");
      const cap = document.createElement("figcaption");
      cap.textContent = em.textContent;
      para.replaceWith(fig);
      fig.appendChild(img);
      fig.appendChild(cap);
      next.remove();
    });

    /* Aufgabenlisten: Das Kästchen bekommt den Text seines Punkts als Namen (Gerätetest 01.11.2026, O1 – vorher las die
       Vorlesehilfe nur „Kontrollkästchen, nicht aktiviert“). Unterlisten gehören nicht dazu. */
    wurzel.querySelectorAll("li > input[type=checkbox]").forEach((kaestchen) => {
      if (kaestchen.hasAttribute("aria-label")) return;
      const punkt = kaestchen.parentElement.cloneNode(true);
      punkt.querySelectorAll("ul, ol, input").forEach((el) => el.remove());
      const text = punkt.textContent.replace(/\s+/g, " ").trim();
      if (text) kaestchen.setAttribute("aria-label", text.length > 200 ? text.slice(0, 199).trimEnd() + "…" : text);
    });

    // Bild mit Breite in %: das Seitenverhältnis als Stil, damit der Platz steht, bevor es geladen ist (eine Höhe in %
    // gibt es nicht; Audit vom 07.12.2026, A3). „auto“ lässt nach dem Laden das Bild selbst entscheiden.
    wurzel.querySelectorAll("img[data-masse]").forEach((img) => {
      const [b, h] = (img.getAttribute("data-masse") || "").split("x").map(Number);
      if (b > 0 && h > 0) img.style.aspectRatio = `auto ${b} / ${h}`;
    });
    bildSizesMessen(wurzel);

    // Bilder und Videos im Vollbild ansehen
    wurzel.querySelectorAll("img").forEach((img) => {
      if (istSchmuckbild(img.getAttribute("alt"))) img.setAttribute("alt", "");     // rohes <img alt="Schmuckbild"> (Import)
      if (img.closest("a")) return;                     // verlinkte Bilder behalten ihren Link
      // Ein zweiter Lauf über denselben Baum hinge einen zweiten Rückruf an – und ein Klick
      // öffnete das Vollbild doppelt.
      if (img.classList.contains("zoomable")) return;
      img.classList.add("zoomable");
      img.addEventListener("click", () => openLightbox(img.getAttribute("src"), img.getAttribute("alt")));
    });

    /* Zusammengefasste Zellen: Der Editor schreibt sie als Vorsatz in die Zelle
       ("@cols=2:Text", "@rows=2:Text"). marked kennt nur gewöhnliche Tabellen und lässt den
       Vorsatz als Text stehen – hier wird daraus das, was er meint. */
    wurzel.querySelectorAll("td, th").forEach((zelle) => {
      let vorsatz = zelle.textContent;
      if (vorsatz.indexOf("@cols=") !== 0 && vorsatz.indexOf("@rows=") !== 0) return;
      let spalten = 1, zeilen = 1, m;
      while ((m = /^@(cols|rows)=(\d{1,3}):/.exec(vorsatz))) {
        if (m[1] === "cols") spalten = Math.min(30, parseInt(m[2], 10) || 1);
        else zeilen = Math.min(100, parseInt(m[2], 10) || 1);
        vorsatz = vorsatz.slice(m[0].length);
        // Aus dem ersten Textknoten nehmen, damit Auszeichnungen in der Zelle bleiben.
        const tw = document.createTreeWalker(zelle, NodeFilter.SHOW_TEXT);
        const tn = tw.nextNode();
        if (tn) tn.nodeValue = tn.nodeValue.slice(m[0].length);
      }
      if (spalten > 1) zelle.colSpan = spalten;
      if (zeilen > 1) zelle.rowSpan = zeilen;
    });

    /* Und die Zellen wieder weg, die nur dastehen, weil GFM jede Zeile gleich lang haben will:
       Was eine verbundene Zelle überdeckt, steht im Markdown gar nicht – marked füllt es auf.
       Gezählt wird wie im Browser: Jede Zelle rückt auf die nächste freie Spalte. */
    wurzel.querySelectorAll("table").forEach((t) => {
      if (!t.querySelector("[colspan], [rowspan]")) return;
      // Nur einmal je Tabelle: Beim zweiten Lauf stünden die Füllzellen nicht mehr da, und
      // die Rechnung träfe echte Zellen.
      if (t.dataset.zellenGezaehlt) return;
      t.dataset.zellenGezaehlt = "1";
      // Spaltenzahl aus der längsten Zeile: Die Kopfzeile trägt die aufgefüllten Zellen
      // (siehe tabellenkoepfeFuellen) und wäre mit ihren Spannen zu breit gerechnet.
      const breite = [...t.rows].reduce((n, r) => Math.max(n, r.cells.length), 0);
      if (!breite) return;
      const belegt = [];
      [...t.rows].forEach((zeile, z) => {
        let spalte = 0;
        [...zeile.cells].forEach((c) => {
          while (belegt[z] && belegt[z][spalte]) spalte += 1;
          if (spalte >= breite) {
            if (!c.textContent.trim()) c.remove();          // Füllzelle
            return;
          }
          const ds = c.colSpan || 1, dz = c.rowSpan || 1;
          for (let i = 0; i < dz; i += 1) {
            belegt[z + i] = belegt[z + i] || [];
            for (let j = 0; j < ds; j += 1) belegt[z + i][spalte + j] = true;
          }
          spalte += ds;
        });
      });
    });

    /* Breite Tabellen rollen in ihrem Rahmen (.table-scroll). Am Telefon rollten 32 Seiten so seitwärts, ohne dass man es
       sah (Audit vom 04.12.2026, A12): Der äußere Rand (.tabelle-rand) zeigt an der Kante einen Schatten, solange seitlich
       noch etwas kommt, und Zellen mit einem langen Wort (.lang-wort, ab LANG_WORT Zeichen ohne Leerzeichen oder
       Bindestrich) dürfen es umbrechen, statt die Tabelle zu verbreitern (app.css) – siehe randhinweis. Gemessen wird erst,
       wenn alle Tabellen umgebaut sind (Audit B4). */
    const rahmen = [];
    wurzel.querySelectorAll("table").forEach((t) => {
      if (t.parentElement && t.parentElement.classList.contains("table-scroll")) return;
      t.querySelectorAll("th, td").forEach((z) => { if (LANG_WORT.test(z.textContent)) z.classList.add("lang-wort"); });
      const rand = document.createElement("div");
      rand.className = "tabelle-rand";
      const box = document.createElement("div");
      box.className = "table-scroll";
      t.replaceWith(rand);
      rand.appendChild(box);
      box.appendChild(t);
      rahmen.push(box);
    });
    randhinweis(rahmen);

    wurzel.querySelectorAll("pre").forEach((pre) => {
      if (pre.parentElement && pre.parentElement.classList.contains("code-block")) return;
      const box = document.createElement("div");
      box.className = "code-block";
      pre.replaceWith(box);
      box.appendChild(pre);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "code-copy";
      btn.textContent = "Kopieren";
      btn.title = "Code in die Zwischenablage kopieren";
      btn.addEventListener("click", async () => {
        const code = pre.querySelector("code") || pre;
        try {
          await navigator.clipboard.writeText(code.textContent.replace(/\n$/, ""));
          btn.textContent = "Kopiert";
        } catch (e) {
          btn.textContent = "Nicht möglich";
        }
        setTimeout(() => { btn.textContent = "Kopieren"; }, 1800);
      });
      box.appendChild(btn);
    });

    // Tabellen nach Spalte sortieren – rein in der Ansicht, der Inhalt bleibt unverändert.
    wurzel.querySelectorAll("table").forEach((t) => {
      const head = t.tHead && t.tHead.rows[0];
      const body = t.tBodies[0];
      if (!head || !body || body.rows.length < 2) return;
      // Sind Zellen zusammengefasst, gehört eine Spalte nicht mehr zu genau einer Zelle je
      // Zeile – sortieren würde die Tabelle auseinanderreißen.
      if (t.querySelector("[colspan], [rowspan]")) return;
      /* Der Knopf heißt nach seiner Spalte, das Zeichen ist nur zu sehen: Mit „⇅“ als Inhalt hieß er „⇅“ und jede
         Kopfzelle „Stufe ⇅“ (Audit B6). Die Kopfzelle behält ihren Text als Namen – sonst nähme sie den Namen des Knopfs
         mit („Stufe Nach „Stufe“ sortieren“ bei jeder Zelle). Die Richtung steht als aria-sort an der Kopfzelle, nach
         dem Sortieren sagt eine Statuszeile am Rand der Tabelle, wonach sortiert ist. */
      const rand = t.closest(".tabelle-rand");
      let status = rand && rand.querySelector(":scope > .th-sort-status");
      if (rand && !status) {
        status = document.createElement("span");
        status.className = "th-sort-status nur-vorlesen";
        status.setAttribute("role", "status");
        rand.appendChild(status);
      }
      Array.from(head.cells).forEach((th, col) => {
        if (th.querySelector(".th-sort")) return;
        const spalte = th.textContent.replace(/\s+/g, " ").trim();
        if (spalte) th.setAttribute("aria-label", spalte);
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "th-sort";
        btn.title = spalte ? `Nach „${spalte}“ sortieren` : "Nach dieser Spalte sortieren";
        btn.setAttribute("aria-label", btn.title);
        btn.innerHTML = '<span aria-hidden="true">⇅</span>';
        let dir = 0;
        btn.addEventListener("click", () => {
          dir = dir === 1 ? -1 : 1;
          head.querySelectorAll(".th-sort").forEach((x) => { if (x !== btn) x.firstChild.textContent = "⇅"; });
          Array.from(head.cells).forEach((c) => { if (c !== th) c.removeAttribute("aria-sort"); });
          btn.firstChild.textContent = dir === 1 ? "↑" : "↓";
          th.setAttribute("aria-sort", dir === 1 ? "ascending" : "descending");
          if (status) {
            status.textContent = `${spalte ? `Nach „${spalte}“` : "Nach dieser Spalte"} ${dir === 1 ? "aufsteigend" : "absteigend"} sortiert`;
          }
          const rows = Array.from(body.rows);
          const val = (r) => (r.cells[col] ? r.cells[col].textContent.trim() : "");
          const num = (v) => { const n = parseFloat(v.replace(/\./g, "").replace(",", ".")); return isNaN(n) ? null : n; };
          rows.sort((a, b) => {
            const x = val(a), y = val(b);
            const nx = num(x), ny = num(y);
            if (nx !== null && ny !== null) return (nx - ny) * dir;
            return x.localeCompare(y, "de") * dir;
          });
          rows.forEach((r) => body.appendChild(r));
        });
        th.appendChild(btn);
      });
    });

    wurzel.querySelectorAll("h1[id], h2[id], h3[id], h4[id], h5[id]").forEach((h) => {
      /* Einen vorhandenen Anker auffrischen statt ihn stehen zu lassen: buildToc vergibt die
         Kennungen bei jedem Lauf neu, und sobald eingebundener Text dazukommt, können sie sich
         verschieben. Ein Anker mit alter Kennung spränge dann auf die falsche Stelle. */
      const da = h.querySelector(".h-anchor");
      if (da) { da.href = "#" + h.id; return; }
      const a = document.createElement("a");
      a.className = "h-anchor";
      a.href = "#" + h.id;
      a.textContent = "#";
      a.setAttribute("aria-label", `Link zum Abschnitt „${h.textContent.trim()}“`);
      // Der Titel erklärt beim Darüberfahren, wozu das Zeichen da ist – sonst liest es sich
      // wie ein Steuerzeichen im Text.
      a.title = "Link zu diesem Abschnitt";
      h.appendChild(a);
    });
  }

  /* Randhinweis einer rollenden Tabelle (A12): mehr-links/mehr-rechts am äußeren Rand, solange in diese Richtung noch
     etwas verborgen ist – beim Rollen und wenn sich die Breite ändert (Drehen, Bilder laden nach, Schrift). Ein Pixel
     Spiel: Rundungen beim Zoomen ließen sonst am Ende einen Schatten stehen.
     Lange Wörter brechen nur, wenn die Tabelle dadurch in die Spalte passt: Rollt sie auch so seitwärts (viele Spalten),
     bleiben die Wörter ganz (.ganz) – sonst stünde „Strömungsrettungsausbildung“ in Stücken von fünf Buchstaben in einer
     Tabelle, die ohnehin rollt. Neu gewählt wird, wenn sich die Breite des Rahmens ändert (nicht bei jeder Höhe).
     Gemessen wird nur im ResizeObserver, der nach dem Layout meldet – beim ersten Zeichnen für jeden Rahmen –, und für
     alle gemeldeten Rahmen auf einmal: erst lesen, dann schreiben. Vorher maß jede Tabelle gleich nach ihrem Umbau, und
     jede Messung erzwang ein neues Layout des ganzen Artikels („Rechtesystem“ am Telefon gedrosselt: längste Aufgabe
     rund 0,8 s; Audit B4).
     Der ResizeObserver meldet nur, solange der Browser die Seite zeichnet: Lädt sie im Hintergrund (Reiter nicht
     vorn, Prüfwerkzeug), blieb jede rollende Tabelle ohne Hinweis, bis der Reiter nach vorn kam (Audit vom 07.12.2026,
     A12 Rest – in einem Reiter im Hintergrund nachgestellt: 8 Tabellen, 0 Hinweise). Rahmen, die er nach RAND_FRIST
     noch nicht gemeldet hat, werden deshalb einmal von Hand gemessen – gebündelt und erst nach dem Zeichnen, B4 bleibt. */
  const LANG_WORT = /[^\s\-‐–—/]{16,}/u;
  const randVon = (box) => {
    const rand = box.parentElement;
    return rand && rand.classList.contains("tabelle-rand") ? rand : null;
  };
  function randSetzen(box) {
    const rand = randVon(box);
    if (!rand) return;
    rand.classList.toggle("mehr-links", box.scrollLeft > 1);
    rand.classList.toggle("mehr-rechts", box.scrollWidth - box.clientWidth - box.scrollLeft > 1);
  }
  function randMessen(boxen) {
    // 1. Lesen: Welche Rahmen mit langen Wörtern haben eine neue Breite?
    const neu = boxen.map((box) => [box, randVon(box), String(box.clientWidth)])
      .filter(([box, rand, breite]) => rand && rand.dataset.breite !== breite && box.querySelector(".lang-wort"));
    // 2. Schreiben: Wörter umbrechen lassen, dann 3. einmal lesen, ob die Tabelle so passt, und 4. schreiben.
    neu.forEach(([, rand, breite]) => { rand.dataset.breite = breite; rand.classList.remove("ganz"); });
    neu.map(([box]) => box.scrollWidth - box.clientWidth > 1)
      .forEach((rollt, i) => { if (rollt) neu[i][1].classList.add("ganz"); });
    // 5. Randhinweis: alle Maße lesen, dann die Klassen setzen.
    boxen.map((box) => [box, box.scrollLeft, box.scrollWidth - box.clientWidth])
      .forEach(([box, links, rest]) => {
        const rand = randVon(box);
        if (!rand) return;
        rand.classList.toggle("mehr-links", links > 1);
        rand.classList.toggle("mehr-rechts", rest - links > 1);
      });
  }
  const RAND_FRIST = 250;
  const randGemeldet = new WeakSet();
  const randBeobachter = window.ResizeObserver
    ? new ResizeObserver((eintraege) => {
      const boxen = new Set(eintraege.map((e) => e.target.closest(".table-scroll") || e.target));
      boxen.forEach((box) => randGemeldet.add(box));
      randMessen([...boxen]);
    }) : null;
  function randhinweis(boxen) {
    boxen.forEach((box) => {
      box.addEventListener("scroll", () => randSetzen(box), { passive: true });
      if (randBeobachter) { randBeobachter.observe(box); if (box.firstElementChild) randBeobachter.observe(box.firstElementChild); }
    });
    // Ohne ResizeObserver (sehr alte Browser) einmal gleich messen – auch dann gebündelt.
    if (!randBeobachter) randMessen(boxen.filter((box) => box.isConnected));
    // Mit ihm nur, was er nach der Frist noch nicht gemeldet hat (Seite im Hintergrund, siehe oben).
    else if (boxen.length) setTimeout(() => {
      const offen = boxen.filter((box) => box.isConnected && !randGemeldet.has(box));
      if (offen.length) randMessen(offen);
    }, RAND_FRIST);
  }

  function enhance(root, opts) {
    const o = opts || {};

    // Platzhalter aus :::toc und :::unterseiten füllen (o.titel: Titel gleichnamiger Seiten mit Abschnitt, titelZusaetze)
    root.querySelectorAll(".md-marker[data-marker=toc]").forEach((el) => {
      const items = buildToc(root);
      el.innerHTML = items.length
        ? `<div class="inline-toc"><strong>Inhalt</strong>${tocHtml(items)}</div>`
        : '<div class="inline-toc muted small">Noch keine Überschriften.</div>';
    });
    root.querySelectorAll(".md-marker[data-marker=unterseiten]").forEach((el) => {
      const kids = o.children || [];
      el.innerHTML = kids.length
        ? `<div class="children-list"><strong>Unterseiten</strong><ul>${kids.map((k) =>
            `<li><a href="${esc(o.prefix || "/stroemipedia/")}${esc(k.slug)}">${k.icon ? esc(k.icon) + " " : ""}${esc(o.titel ? o.titel(k) : k.title)}</a></li>`).join("")}</ul></div>`
        : '<div class="muted small">Diese Seite hat keine Unterseiten.</div>';
    });

    nachbearbeiten(root);
  }

  /* Bild im Vollbild – ein einziges Overlay für alle Seiten. Zurück schließt es wie Esc (S.overlayVerlauf).
     Schließen mit ✕ wie überall (UI/UX vor dem Merge, D3).
     Zoom (Plan Phase 5d, F17 – die Bilder der Anleitungen sind oft ganze Rechnerseiten, am Telefon war darin nichts zu
     lesen): Doppeltipp bzw. Doppelklick vergrößert an der Stelle auf die volle Auflösung des Bildes (mindestens ZOOM_SCHRITT,
     höchstens ZOOM_MAX) und wieder zurück; zwei Finger zoomen frei um ihre Mitte; vergrößert verschiebt ein Finger bzw.
     die Maus das Bild, nie über seinen Rand hinaus. Tastatur: + und − zoomen um die Mitte, 0 setzt zurück, Pfeiltasten
     verschieben. Ein knapper Hinweis unten sagt, wie es geht; vergrößert tritt er zurück. Ein Tipp neben das Bild schließt
     – nicht, wenn eben verschoben wurde. Der Browser zoomt dabei nicht mit (touch-action: none). */
  const ZOOM_SCHRITT = 2.5, ZOOM_MAX = 6;
  function openLightbox(src, alt) {
    if (!src) return;
    const box = document.createElement("div");
    box.className = "md-lightbox";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.tabIndex = -1;                   // ein Tipp aufs Bild lässt den Fokus im Kasten, nicht auf der Seite dahinter
    box.setAttribute("aria-label", alt ? `Bild: ${alt}` : "Bild");
    const finger = window.matchMedia("(pointer: coarse)").matches;
    // Das Zeichen „schliessen“ des gemeinsamen Satzes (_symbole.html, DS-04) – hier ausgeschrieben, weil markdown.js ohne
    // common.js auskommt (auch die öffentliche Strömipedia).
    box.innerHTML = `<button type="button" class="md-lightbox-close" aria-label="Schließen" title="Schließen"><svg class="sym" viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M3.5 3.5l9 9M12.5 3.5l-9 9"/></svg></button>
      <p class="md-lightbox-hinweis" id="md-lightbox-hinweis">${finger ? "Zum Vergrößern doppelt tippen oder mit zwei Fingern ziehen"
        : "Zum Vergrößern doppelklicken oder + drücken"}</p>`;
    box.setAttribute("aria-describedby", "md-lightbox-hinweis");
    const img = document.createElement("img");
    img.src = src.replace(/#w=[^#]*$/, "");
    img.alt = alt || "";
    img.draggable = false;
    box.insertBefore(img, box.lastElementChild);
    const vorher = document.activeElement;
    let verlauf = null;
    // Lage: Verschiebung (x, y) und Faktor (z) um die Mitte des Bildes, so wie es ohne Zoom dasteht.
    let z = 1, x = 0, y = 0;
    const grenzen = () => {
      const w = img.offsetWidth * z, h = img.offsetHeight * z;
      const bx = Math.max(0, (w - window.innerWidth) / 2), by = Math.max(0, (h - window.innerHeight) / 2);
      x = Math.min(bx, Math.max(-bx, x));
      y = Math.min(by, Math.max(-by, y));
    };
    const zeichnen = (weich) => {
      grenzen();
      img.classList.toggle("weich", !!weich);
      img.style.transform = z === 1 && !x && !y ? "" : `translate(${x}px, ${y}px) scale(${z})`;
      box.classList.toggle("gross", z > 1.01);
    };
    // Mitte des Bildes ohne Verschiebung und Zoom (das Bild steht mittig im Kasten).
    const mitte = () => { const r = box.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
    // Auf Faktor neu zoomen und dabei den Punkt (px, py) des Bildschirms festhalten.
    const zoomen = (neu, px, py, weich) => {
      neu = Math.min(ZOOM_MAX, Math.max(1, neu));
      const [mx, my] = mitte();
      x = px - mx - (neu / z) * (px - mx - x);
      y = py - my - (neu / z) * (py - my - y);
      z = neu;
      if (z === 1) { x = 0; y = 0; }
      zeichnen(weich);
    };
    // Doppeltipp/Doppelklick: auf die volle Auflösung (mindestens ZOOM_SCHRITT) und wieder zurück.
    const umschalten = (px, py) => {
      if (z > 1.01) return zoomen(1, px, py, true);
      const voll = img.naturalWidth && img.offsetWidth ? img.naturalWidth / img.offsetWidth : 1;
      return zoomen(Math.max(ZOOM_SCHRITT, Math.min(voll, ZOOM_MAX)), px, py, true);
    };
    const close = () => {
      if (!box.isConnected) return;
      box.remove();
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("resize", beiGroesse);
      if (verlauf) verlauf.zu();
      if (vorher && vorher.focus && vorher.isConnected) { try { vorher.focus({ preventScroll: true }); } catch (e) { /* egal */ } }
    };
    const onKey = (e) => {
      if (e.key === "Escape") { close(); return; }
      // Einziges Bedienelement ist „✕“ – Tab bleibt im Kasten (aria-modal).
      if (e.key === "Tab") { e.preventDefault(); box.querySelector(".md-lightbox-close").focus(); return; }
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const [mx, my] = mitte();
      const schritt = 60;
      if (e.key === "+" || e.key === "=") zoomen(z * 1.5, mx, my, true);
      else if (e.key === "-" || e.key === "−") zoomen(z / 1.5, mx, my, true);
      else if (e.key === "0") zoomen(1, mx, my, true);
      else if (z > 1.01 && e.key === "ArrowLeft") { x += schritt; zeichnen(true); }
      else if (z > 1.01 && e.key === "ArrowRight") { x -= schritt; zeichnen(true); }
      else if (z > 1.01 && e.key === "ArrowUp") { y += schritt; zeichnen(true); }
      else if (z > 1.01 && e.key === "ArrowDown") { y -= schritt; zeichnen(true); }
      else return;
      e.preventDefault();
    };
    const beiGroesse = () => zeichnen(false);

    /* Zeiger: ein Finger (oder die Maus) verschiebt, zwei zoomen um ihre Mitte. Wer verschoben oder gezoomt hat, schließt
       mit dem Loslassen nicht (bewegt). Doppeltipp erkennen wir selbst – der Browser meldet ihn am Finger nicht verlässlich. */
    const zeiger = new Map();
    let start = null, bewegt = false, letzterTipp = null, art = "";
    const neuBeginnen = () => {
      const p = [...zeiger.values()];
      if (p.length >= 2) {
        start = { abstand: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) || 1, z, x, y,
                  mx: (p[0].x + p[1].x) / 2, my: (p[0].y + p[1].y) / 2 };
      } else if (p.length === 1) {
        start = { px: p[0].x, py: p[0].y, x, y };
      } else start = null;
    };
    box.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".md-lightbox-close")) { bewegt = false; return; }
      zeiger.set(e.pointerId, { x: e.clientX, y: e.clientY });
      art = e.pointerType;
      if (zeiger.size === 1) bewegt = false;
      if (e.target === img) { try { img.setPointerCapture(e.pointerId); } catch (err) { /* egal */ } }
      neuBeginnen();
    });
    box.addEventListener("pointermove", (e) => {
      if (!zeiger.has(e.pointerId) || !start) return;
      zeiger.set(e.pointerId, { x: e.clientX, y: e.clientY });
      const p = [...zeiger.values()];
      if (p.length >= 2 && start.abstand) {
        const abstand = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y);
        const mx = (p[0].x + p[1].x) / 2, my = (p[0].y + p[1].y) / 2;
        // Der Punkt unter der Mitte der Finger zu Beginn wandert mit ihr – Zoomen und Verschieben in einem.
        z = start.z; x = start.x; y = start.y;
        const [cx, cy] = mitte();
        const neu = Math.min(ZOOM_MAX, Math.max(1, start.z * abstand / start.abstand));
        x = mx - cx - (neu / z) * (start.mx - cx - x);
        y = my - cy - (neu / z) * (start.my - cy - y);
        z = neu;
        bewegt = true;
        zeichnen(false);
      } else if (p.length === 1 && z > 1.01 && start.px !== undefined) {
        const dx = p[0].x - start.px, dy = p[0].y - start.py;
        if (Math.abs(dx) + Math.abs(dy) > 4) bewegt = true;
        x = start.x + dx; y = start.y + dy;
        zeichnen(false);
      }
    });
    const loslassen = (e) => {
      if (!zeiger.has(e.pointerId)) return;
      zeiger.delete(e.pointerId);
      neuBeginnen();
      if (e.type !== "pointerup" || zeiger.size || bewegt || e.pointerType === "mouse" || e.target !== img) return;
      const jetzt = Date.now();
      if (letzterTipp && jetzt - letzterTipp.t < 350 && Math.hypot(e.clientX - letzterTipp.x, e.clientY - letzterTipp.y) < 30) {
        letzterTipp = null;
        umschalten(e.clientX, e.clientY);
      } else letzterTipp = { t: jetzt, x: e.clientX, y: e.clientY };
    };
    box.addEventListener("pointerup", loslassen);
    box.addEventListener("pointercancel", loslassen);
    // Doppelklick nur mit der Maus – den Doppeltipp erkennt loslassen (sonst zoomte ein Browser, der ihn auch meldet, zweimal).
    img.addEventListener("dblclick", (e) => { e.preventDefault(); if (art === "mouse") umschalten(e.clientX, e.clientY); });
    // Safari zoomt sonst mit zwei Fingern die ganze Seite.
    box.addEventListener("gesturestart", (e) => e.preventDefault());
    box.querySelector(".md-lightbox-close").addEventListener("click", close);
    box.addEventListener("click", (e) => {
      if (e.target === img || bewegt) { bewegt = false; return; }
      close();
    });
    document.addEventListener("keydown", onKey);
    window.addEventListener("resize", beiGroesse);
    document.body.appendChild(box);
    box.querySelector(".md-lightbox-close").focus({ preventScroll: true });
    verlauf = S.overlayVerlauf(() => { verlauf = null; close(); });
  }

  /* Aktiven Abschnitt im Inhaltsverzeichnis mitführen: der letzte Abschnitt, dessen Überschrift oben die Grenze erreicht
     hat, sonst der erste. Die Grenze folgt dem Abstand, mit dem ein Sprung die Überschrift oben ablegt (scroll-margin-top,
     app.css: Kopfleiste + 72 px = 124 px). Mit fest 120 px galt die eben angesprungene Überschrift noch nicht als erreicht,
     markiert war der Abschnitt davor (Kleinigkeiten 02.11.2026). Ohne Kopfleiste (wenig Höhe) bleibt es bei 120.
     Ein IntersectionObserver meldet, wenn eine Oberkante die Grenze überquert – nach dem Layout, ohne dass beim Öffnen und
     bei jedem Rollen jede Überschrift gemessen wird (Audit B4: 209 ms beim Öffnen von „Rechtesystem“, Telefon gedrosselt).
     Seine Fläche reicht von der Grenze weit nach unten: Unterhalb ganz drin (Anteil 1), über die Grenze ragend weniger,
     darüber nichts – jeder Wechsel löst eine Meldung aus, auch ein Sprung über viele Abschnitte. */
  function tocScrollspy(root, tocEl) {
    if (!root || !tocEl || !window.IntersectionObserver) return () => {};
    const heads = Array.from(root.querySelectorAll("h1[id], h2[id], h3[id], h4[id], h5[id]"));
    if (!heads.length) return () => {};
    const links = new Map(Array.from(tocEl.querySelectorAll("a[href^='#']"))
      .map((a) => [entziffern(a.getAttribute("href").slice(1)), a]));
    const erreicht = new Set();
    // Eine Überschrift in einem zugeklappten Akkordeon wird nicht gezeichnet; ihr Rechteck liegt bei 0 und galt damit
    // immer als „gerade gelesen“.
    const versteckt = new Set();
    let grenze = 0, beobachter = null;
    // Im Rückruf des Beobachters ist der Stil frisch – das Lesen kostet dort nichts.
    const grenzeLesen = () => Math.max(120, (parseFloat(getComputedStyle(heads[0]).scrollMarginTop) || 0) + 8);
    const markieren = () => {
      const sichtbar = heads.filter((h) => !versteckt.has(h));
      if (!sichtbar.length) return;
      let active = sichtbar[0];
      for (const h of sichtbar) {
        if (erreicht.has(h)) active = h; else break;
      }
      links.forEach((a) => a.classList.remove("active"));
      const hit = links.get(active.id);
      if (hit) hit.classList.add("active");
    };
    const melden = (eintraege) => {
      const g = grenzeLesen();
      if (g !== grenze) { beobachten(g); return; }
      eintraege.forEach((e) => {
        const r = e.boundingClientRect;
        if (!r.width && !r.height) { versteckt.add(e.target); erreicht.delete(e.target); return; }
        versteckt.delete(e.target);
        if (r.top <= grenze) erreicht.add(e.target); else erreicht.delete(e.target);
      });
      markieren();
    };
    // Neu beobachten, wenn sich die Grenze ändert (Kopfleiste weg bei wenig Höhe); die erste Meldung bringt alle Lagen.
    function beobachten(g) {
      grenze = g;
      if (beobachter) beobachter.disconnect();
      beobachter = new IntersectionObserver(melden,
        { rootMargin: `-${grenze}px 1000000px 1000000px 1000000px`, threshold: [0, 1] });
      heads.forEach((h) => beobachter.observe(h));
    }
    const groesse = () => { const g = grenzeLesen(); if (g !== grenze) beobachten(g); };
    // Eine aufgeklappte Überschrift über der Grenze wechselte von „nicht gezeichnet“ zu „nicht in der Fläche“ – das
    // meldet der Beobachter nicht. Darum nach jedem Auf- und Zuklappen alle Lagen neu.
    const geklappt = () => beobachten(grenze);
    beobachten(120);
    window.addEventListener("resize", groesse, { passive: true });
    root.addEventListener("toggle", geklappt, true);
    return () => {
      beobachter.disconnect();
      window.removeEventListener("resize", groesse);
      root.removeEventListener("toggle", geklappt, true);
    };
  }

  /* Beim Laden mit #anker: der Artikel steht erst nach dem Rendern, darum hier nachziehen. */
  function scrollToHash(root) {
    const id = entziffern((location.hash || "").slice(1));
    if (!id) return false;
    const t = root.querySelector(`[id="${CSS.escape(id)}"]`) || document.getElementById(id);
    if (!t) return false;
    t.scrollIntoView({ block: "start" });
    ankerHalten(root, t, id);
    return true;
  }

  /* Bilder über dem Ziel haben vor dem Laden keine Höhe (loading="lazy", die Maße kennt der Text nicht). Laden sie nach
     dem Sprung, schieben sie die Überschrift nach unten – die Verankerung des Browsers fängt das nur zum Teil ab (Artikel
     „Riegenkarten“: 4 von 10 Verweisen landeten 170 bis 630 px zu tief, Kleinigkeiten 02.11.2026). Darum richtet jedes
     fertige Bild über dem Ziel es erneut oben aus – nur solange niemand selbst rollt, tippt oder eine Taste drückt, der
     Anker noch derselbe ist und höchstens 10 s lang. */
  function ankerHalten(root, t, id) {
    const offen = Array.from(root.querySelectorAll("img"))
      .filter((i) => !i.complete && (i.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING));
    if (!offen.length) return;
    const SELBST = ["wheel", "touchstart", "pointerdown", "keydown"];
    let rest = offen.length;
    let frist = null;
    function ende() {
      rest = 0;
      clearTimeout(frist);
      SELBST.forEach((art) => window.removeEventListener(art, ende, true));
      offen.forEach((i) => { i.removeEventListener("load", fertig); i.removeEventListener("error", fertig); });
    }
    function fertig() {
      if (!rest) return;
      if (!t.isConnected || entziffern((location.hash || "").slice(1)) !== id) { ende(); return; }
      t.scrollIntoView({ block: "start" });
      if (--rest === 0) ende();
    }
    SELBST.forEach((art) => window.addEventListener(art, ende, { capture: true, passive: true }));
    offen.forEach((i) => { i.addEventListener("load", fertig); i.addEventListener("error", fertig); });
    frist = setTimeout(ende, 10000);
  }

  function tocHtml(items) {
    if (!items.length) return "";
    const min = Math.min(...items.map((i) => i.level));
    return `<ul class="toc-list">${items.map((i) => `<li class="l${i.level - min}"><a href="#${esc(i.id)}">${esc(i.text)}</a></li>`).join("")}</ul>`;
  }

  /* Alle darstellbaren Unicode-Emojis (aus den Emoji-Blöcken, gefiltert über einen Render-Test).
     Der Test misst nur die Textbreite: ein Zeichen ohne Schriftschnitt bekommt das Ersatzkästchen
     mit immer gleicher Breite. Ein Auslesen der Pixel je Zeichen (getImageData) wäre genauer,
     würde die Oberfläche beim ersten Öffnen aber für Sekunden anhalten. */
  let emojiCache = null;
  function allEmojis() {
    if (emojiCache) return emojiCache;
    const ranges = [[0x1F600, 0x1F64F], [0x1F300, 0x1F5FF], [0x1F680, 0x1F6FF], [0x1F900, 0x1F9FF], [0x1FA70, 0x1FAFF],
                    [0x2600, 0x26FF], [0x2700, 0x27BF], [0x1F1E6, 0x1F1FF], [0x2B00, 0x2BFF], [0x2190, 0x21FF]];
    const ctx = document.createElement("canvas").getContext("2d");
    ctx.font = "22px serif";
    const w = (ch) => ctx.measureText(ch).width;
    // Zwei nicht belegte Zeichen als Vergleich – beide ergeben das Ersatzkästchen.
    const tofu = [0x1FFFE, 0x0EFFFF].map((cp) => w(String.fromCodePoint(cp)));
    const out = [];
    for (const [a, b] of ranges) {
      for (let cp = a; cp <= b; cp++) {
        const ch = String.fromCodePoint(cp);
        const cw = w(ch);
        if (cw > 0 && !tofu.includes(cw)) out.push(ch);
      }
    }
    emojiCache = out;
    return out;
  }

  /* Gehört dieses <img> zum Artikel? Im Editor stehen Bilder herum, die nicht im Text stehen:
     der Trennstrich von ProseMirror und das Profilbild in der Autorenzeile. Wer sie mitzählt,
     bringt die Zuordnung „n-tes Bild im Text = n-tes <img>“ durcheinander – und dann trifft
     jede Änderung am Bild das falsche oder bricht ab. */
  const istInhaltsbild = (img) => !!img && img.tagName === "IMG"
    && !img.classList.contains("ProseMirror-separator")
    && !(img.closest && img.closest(".ed-nichtinhalt"));
  /* Dasselbe für alles, was im Text als Bild-Schreibweise steht und ein Menü bekommt: Bilder
     und HTML-Bausteine. Die Reihenfolge dieser Elemente im Editor entspricht der Reihenfolge
     der ![…](…)-Fundstellen im Markdown – darauf beruht die Zuordnung im Bild- und
     Bausteinmenü (wiki.js, rewriteImage). */
  const istInhaltsmedium = (el) => istInhaltsbild(el)
    || !!(el && el.tagName === "IFRAME" && el.classList.contains("html-embed")
          && !(el.closest && el.closest(".ed-nichtinhalt")));

  /* Artikel suchen: eine Logik für das Feld über dem Seitenbaum und – unter 1024 px – das Feld in der Suchzeile oben im
     Inhalt (Wunsch vom 02.11.2026, „wie bei der Materialablage“), für die Strömipedia (wiki.js, /api/wiki/search) wie
     für den Lesemodus (public.js, /api/public/search; Nutzer am 02.11.2026: „ja“). Hier und nicht in common.js, weil
     nur die Leser es brauchen. Der Leser gibt mit, woher die Treffer kommen (suchen(q) → [{slug,
     title, snippet}]), wohin ein Treffer zeigt (adresse(slug)), wie er ihn öffnet (oeffnen(href)), wie er die
     Trefferseite zeigt (alleZeigen(q), Adresse alleAdresse(q)), wie ein Treffer heißt (titel(r) – bei gleichnamigen Seiten
     mit Abschnitt, titelZusaetze) und wie er Fehler meldet (fehler(text)). Gesucht wird ab
     zwei Zeichen, 250 ms nach dem letzten Tippen; unter den Vorschlägen steht „Alle Treffer anzeigen“. Enter öffnet die
     Trefferseite im Inhalt (Befund F1 der Critique vom 04.12.2026, Entscheidung „Trefferseite im Inhalt“ – bis dahin
     öffnete Enter den ersten Treffer), ↓/↑ wandern durch die Liste, Esc führt zurück ins Feld.
     „schwebend“ (Suchzeile): Die Liste liegt über dem Text, reicht höchstens bis zur Unterkante des sichtbaren Bereichs
     und schließt mit Esc, Tippen daneben, Zurück (S.klassenVerlauf an der Zeile) und beim
     Öffnen eines Treffers; Antippen des Felds zeigt die Treffer zum stehenden Begriff wieder. */
  function sucheVerdrahten(feld, liste, { zeile = null, suchen: holen, adresse, oeffnen: seiteOeffnen, alleZeigen, alleAdresse,
    titel = (r) => r.title, fehler = () => {} } = {}) {
    if (!feld || !liste) return null;
    let lauf = null, stand = "";              // stand: der Begriff, zu dem die Liste gerade gehört
    let runde = 0;                            // zählt Anfragen – Enter macht eine Antwort, die noch unterwegs ist, ungültig
    const offen = () => !liste.classList.contains("hidden");
    const hoeheBegrenzen = () => {
      if (!zeile || !offen()) return;
      const vv = window.visualViewport;
      const unten = vv ? vv.offsetTop + vv.height : window.innerHeight;
      zeile.style.setProperty("--treffer-hoehe", Math.max(120, Math.floor(unten - zeile.getBoundingClientRect().bottom - 8)) + "px");
    };
    const zeigen = (an) => {
      liste.classList.toggle("hidden", !an);
      if (!zeile) return;
      zeile.classList.toggle("treffer-auf", an);
      hoeheBegrenzen();
    };
    /* Vorlesehilfen erfahren, dass Vorschläge gekommen sind (Neubewertung vom 07.12.2026, C10 – die Liste erschien
       stumm): eine Zeile nur zum Vorlesen hinter der Liste, role="status". Sie steht von Anfang an leer da, damit die
       Änderung gemeldet wird; das Feld nennt die Liste, die es steuert. */
    const ansage = document.createElement("p");
    ansage.className = "nur-vorlesen";
    ansage.setAttribute("role", "status");
    liste.after(ansage);
    if (liste.id && !feld.hasAttribute("aria-controls")) feld.setAttribute("aria-controls", liste.id);
    const leeren = () => { stand = ""; liste.innerHTML = ""; ansage.textContent = ""; zeigen(false); };
    async function suchen(q) {
      const nr = ++runde;
      const treffer = await holen(q);
      if (nr !== runde || feld.value.trim() !== q) return false;     // inzwischen weitergetippt, geleert oder Enter
      stand = q;
      ansage.textContent = !treffer.length ? "Keine Treffer" : treffer.length === 1 ? "1 Vorschlag" : `${treffer.length} Vorschläge`;
      liste.innerHTML = treffer.length
        ? treffer.map((r) => `<li><a href="${esc(adresse(r.slug))}">${esc(titel(r))}</a>${r.snippet ? `<div class="snip">${esc(r.snippet)}</div>` : ""}</li>`).join("")
          + `<li class="treffer-alle"><a href="${esc(alleAdresse(q))}" data-alle="1">Alle Treffer anzeigen</a></li>`
        : '<li class="muted">Keine Treffer.</li>';
      liste.scrollTop = 0;
      zeigen(true);
      return true;
    }
    const oeffnen = (a) => {
      if (zeile) { zeigen(false); feld.blur(); }     // Liste und Bildschirmtastatur gehen zu, der Artikel kommt
      seiteOeffnen(a.getAttribute("href"));
    };
    // Die Trefferseite steht im Inhalt – die Liste darüber geht zu (auch über dem Baum: sie zeigte dasselbe noch einmal);
    // den Fokus nimmt ihre Überschrift.
    const zurTrefferseite = (q) => {
      clearTimeout(lauf);
      runde++;
      ansage.textContent = "";                         // die Trefferseite sagt ihre Zahl selbst an
      zeigen(false);
      if (zeile) feld.blur();
      alleZeigen(q);
    };
    feld.addEventListener("input", () => {
      clearTimeout(lauf);
      const q = feld.value.trim();
      if (q.length < 2) { leeren(); return; }
      lauf = setTimeout(() => suchen(q).catch((e) => fehler(e.message)), 250);
    });
    feld.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        const q = feld.value.trim();
        if (q.length >= 2) zurTrefferseite(q);
      } else if (e.key === "ArrowDown" && offen() && liste.querySelector("a")) {
        e.preventDefault();
        liste.querySelector("a").focus();
      } else if (e.key === "Escape" && zeile && offen()) {
        e.preventDefault();                            // nur die Liste schließen – der Begriff bleibt stehen
        zeigen(false);
      }
    });
    liste.addEventListener("click", (e) => {
      const a = e.target.closest("a");
      if (!a) return;
      e.preventDefault();
      if (a.dataset.alle) zurTrefferseite(stand);
      else oeffnen(a);
    });
    liste.addEventListener("keydown", (e) => {
      const links = [...liste.querySelectorAll("a")];
      const i = links.indexOf(document.activeElement);
      if (i < 0) return;
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        const n = i + (e.key === "ArrowDown" ? 1 : -1);
        if (n < 0) feld.focus(); else if (links[n]) links[n].focus();
      } else if (e.key === "Escape") {
        e.preventDefault();
        feld.focus();
        if (zeile) zeigen(false);                      // nach dem Fokus – der zeigte die Treffer sonst wieder
      }
    });
    if (zeile) {
      const wieder = () => { if (!offen() && stand && stand === feld.value.trim() && liste.firstChild) zeigen(true); };
      feld.addEventListener("focus", wieder);
      feld.addEventListener("click", wieder);          // auch, wenn das Feld den Fokus noch hat
      // Tippen daneben schließt – auch auf „☰“, das gleich den Seitenbaum öffnet.
      document.addEventListener("pointerdown", (e) => {
        if (offen() && !feld.contains(e.target) && !liste.contains(e.target)) zeigen(false);
      }, true);
      // Tab aus Feld und Liste hinaus schließt ebenfalls.
      zeile.addEventListener("focusout", (e) => {
        if (offen() && e.relatedTarget && !feld.contains(e.relatedTarget) && !liste.contains(e.relatedTarget)) zeigen(false);
      });
      S.klassenVerlauf(zeile, "treffer-auf", () => zeigen(false), () => zeile.getClientRects().length > 0);
      const nachziehen = () => requestAnimationFrame(hoeheBegrenzen);
      window.addEventListener("resize", nachziehen);
      window.addEventListener("scroll", nachziehen, { passive: true });
      if (window.visualViewport) window.visualViewport.addEventListener("resize", nachziehen);
    }
    return { feld, schliessen: () => { if (offen()) zeigen(false); } };
  }

  /* Die Suchzeile im Raster des Lesers: Die Artikel-Leiste klebt direkt unter ihr, Sprungziele landen unter beiden
     (app.css) – --wiki-suchzeile an der .wiki-shell trägt ihre Höhe, 0, wo sie nicht steht (ab 1024 px, im Editor).
     Gemessen statt fest, damit Drehen und größere Schrift keine Lücke und keine Überdeckung lassen. Über die Grenze von
     1024 px gedreht oder gezogen: Der Begriff wandert ins Feld, das jetzt zu sehen ist (seitenfeld: das Feld über dem
     Baum), und die Liste der Suchzeile schließt (sie hielte sonst einen Verlaufseintrag, ohne zu sehen zu sein). Bis
     zum 04.12.2026 kam zurück, ob die Zeile gerade steht – dorthin ging der Begriff der Startseite (?suche=); seitdem
     zeigt die Adresse die Trefferseite im Inhalt. */
  function suchzeileEinrichten(shell, zeile, zeilenSuche, seitenfeld) {
    if (!zeilenSuche) return;
    const hoehe = () => shell.style.setProperty("--wiki-suchzeile", zeile.getBoundingClientRect().height + "px");   // ungerundet
    if (window.ResizeObserver) new ResizeObserver(hoehe).observe(zeile, { box: "border-box" });
    hoehe();
    const grenze = window.matchMedia("(max-width: 1023px)");
    grenze.addEventListener("change", () => {
      zeilenSuche.schliessen();
      const [von, nach] = grenze.matches ? [seitenfeld, zeilenSuche.feld] : [zeilenSuche.feld, seitenfeld];
      if (!von || !nach || !von.value.trim() || nach.value.trim()) return;
      nach.value = von.value;
      nach.dispatchEvent(new Event("input"));
    });
    zeileWegrollen(shell, zeile, zeilenSuche.feld, grenze);
  }

  /* Die Suchzeile rollt weg (Befund F14 der Critique vom 04.12.2026, Entscheidung „Weg beim Runterrollen“): Kopfleiste,
     Suchzeile und Artikel-Leiste klebten am Telefon zusammen 173 px hoch. Beim Runterrollen gleitet die Zeile unter die
     Kopfleiste (.suchzeile-weg an der .wiki-shell, app.css) und die Artikel-Leiste rückt nach; beim kleinsten Hochrollen
     (2 px) ist sie wieder da. Sie bleibt, solange ihr Feld den Fokus hat, die Vorschläge offen sind oder der
     Tastaturfokus in ihr steht, unter 1024 px (grenze) nur außerhalb des Editors und erst, wenn die Artikel-Leiste danach
     oben klebt (schwelle) – am Seitenanfang bliebe sonst eine Lücke. Gerechnet wird mit der Lage zwischen 0 und dem
     Seitenende: Das Gummiband von iOS rollt darüber hinaus und zurück, das wäre sonst ein Hochrollen. Erst 8 px abwärts
     verstecken – ein Zittern des Fingers lässt sie stehen. Je Bild höchstens einmal gerechnet (requestAnimationFrame). */
  const wegrollen = new WeakMap();          // .wiki-shell → { schwelle, hoehe } (für die Sprünge aus „Inhalt“)
  function zeileWegrollen(shell, zeile, feld, grenze) {
    const inhalt = shell.querySelector("#wiki-content");
    let weg = false, bezug = 0, geplant = 0;
    const setzen = (an) => {
      if (weg === an) return;
      weg = an;
      shell.classList.toggle("suchzeile-weg", an);
    };
    const lage = () => Math.min(Math.max(window.scrollY, 0),
      Math.max(0, document.documentElement.scrollHeight - window.innerHeight));
    const haelt = () => {
      if (zeile.classList.contains("treffer-auf")) return true;
      const ae = document.activeElement;
      return !!ae && zeile.contains(ae) && (ae === feld || ae.matches(":focus-visible"));
    };
    const schwelle = () => {
      const oben = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--topbar")) || 0;
      const kopf = inhalt ? inhalt.getBoundingClientRect().top + window.scrollY - oben : 0;
      return Math.max(zeile.offsetHeight, kopf) + 2;
    };
    const pruefen = () => {
      geplant = 0;
      const y = lage();
      if (!grenze.matches || getComputedStyle(zeile).position !== "sticky" || haelt() || y <= schwelle()) {
        bezug = y;
        setzen(false);
      } else if (weg) {
        if (y > bezug) bezug = y;
        else if (bezug - y >= 2) { bezug = y; setzen(false); }
      } else if (y < bezug) bezug = y;
      else if (y - bezug >= 8) { bezug = y; setzen(true); }
    };
    const planen = () => { if (!geplant) geplant = requestAnimationFrame(pruefen); };
    window.addEventListener("scroll", planen, { passive: true });
    window.addEventListener("resize", planen);
    grenze.addEventListener("change", planen);
    // Fokus ins Feld (auch mit Tab) holt die Zeile sofort zurück.
    zeile.addEventListener("focusin", pruefen);
    zeile.addEventListener("focusout", planen);
    wegrollen.set(shell, { schwelle, hoehe: () => (grenze.matches && getComputedStyle(zeile).position === "sticky" ? zeile.offsetHeight : 0) });
    pruefen();
  }

  /* Knopf „Inhalt“ in der Suchzeile (Befund F13 der Critique vom 04.12.2026): Am Telefon und Tablet stand das
     Inhaltsverzeichnis nur im Menü „⋯“ (Eintrag 2 von 11), im Lesemodus gar nicht. Unter 1024 px öffnet „Inhalt“ es als
     Schublade von rechts – wie „☰“ den Seitenbaum von links: Tippen daneben, Esc und Zurück schließen sie (Esc gibt den
     Fokus an den Knopf zurück), zugeklappt ist sie inert und aria-hidden, der Knopf trägt aria-expanded. Der Knopf steht
     nur da, wenn die Seite Überschriften hat. Die Einträge sind die des Verzeichnisses in der rechten Spur (quelle), beim
     Öffnen frisch abgeschrieben samt markiertem Abschnitt; ein Tipp schließt die Schublade und springt dorthin – erst
     nach ihrem Schritt zurück im Verlauf (der Browser stellte dabei sonst die alte Bildlaufhöhe wieder her), weich nur
     ohne „Bewegung reduzieren“. Die Überschrift nimmt danach den Fokus (tabindex -1), die Adresse den Anker. Ihr Abstand
     nach oben ist der der Sprungziele (scroll-margin-top, app.css) – abwärts ohne die Suchzeile, die dabei wegrollt
     (zeileWegrollen); sonst stünde die Überschrift eine Zeilenhöhe tiefer als nötig.
     knoepfe: ein Knopf oder eine Liste aus Knöpfen bzw. Selektoren – Selektoren werden jedes Mal neu gesucht, so dürfen
     Knöpfe mit dem Inhalt neu entstehen (Plan Phase 5d: „Inhalt“ in der Pfadzeile des Lesemodus zwischen 1024 und
     1180 px, public.js). Alle tragen denselben Zustand; Esc gibt den Fokus an den zurück, der die Schublade geöffnet hat. */
  function inhaltEinrichten(shell, knoepfe, quelle) {
    const quellen = (Array.isArray(knoepfe) ? knoepfe : [knoepfe]).filter(Boolean);
    const alle = () => quellen.flatMap((k) => (typeof k === "string" ? [...document.querySelectorAll(k)] : [k]));
    if (!shell || !alle().length || !quelle) return null;
    let knopf = alle()[0];               // der zuletzt benutzte – dorthin kehrt der Fokus zurück
    const lade = document.createElement("nav");
    lade.className = "toc wiki-inhalt";
    lade.id = "wiki-inhalt";
    lade.setAttribute("aria-label", "Inhalt der Seite");
    shell.appendChild(lade);
    const offen = () => lade.classList.contains("open");
    const zustand = () => {
      lade.inert = !offen();
      if (offen()) lade.removeAttribute("aria-hidden"); else lade.setAttribute("aria-hidden", "true");
      alle().forEach((k) => k.setAttribute("aria-expanded", String(offen())));
    };
    new MutationObserver(zustand).observe(lade, { attributes: true, attributeFilter: ["class"] });
    zustand();
    S.klassenVerlauf(lade, "open", () => lade.classList.remove("open"), () => getComputedStyle(lade).position === "fixed");
    const liste = () => quelle.querySelector(".toc-list");
    const knopfStand = () => {
      alle().forEach((k) => {
        k.classList.toggle("hidden", !liste());
        k.setAttribute("aria-expanded", String(offen()));
      });
      if (!liste()) lade.classList.remove("open");
    };
    new MutationObserver(knopfStand).observe(quelle, { childList: true });
    knopfStand();
    const schliessen = (fokus) => {
      if (!offen()) return;
      lade.classList.remove("open");
      if (fokus) (knopf.isConnected ? knopf : alle()[0] || knopf).focus();
    };
    const zumKnopf = (ziel) => (ziel ? alle().find((k) => k.contains(ziel)) : null);
    document.addEventListener("click", (e) => {
      const k = zumKnopf(e.target);
      if (!k) return;
      knopf = k;
      if (offen()) return schliessen(false);
      const l = liste();
      if (!l) return;
      lade.innerHTML = `<div class="rail-title">Inhalt</div>${l.outerHTML}`;
      lade.classList.add("open");
      zustand();               // gleich, nicht erst über den Beobachter: inert ließe den Fokus sonst nicht hinein
      const ziel = lade.querySelector("a.active") || lade.querySelector("a");
      if (ziel) { ziel.focus({ preventScroll: true }); ziel.scrollIntoView({ block: "nearest" }); }
    });
    document.addEventListener("pointerdown", (e) => {
      if (offen() && !lade.contains(e.target) && !zumKnopf(e.target)) schliessen(false);
    }, true);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && offen()) { e.preventDefault(); schliessen(true); }
    });
    window.addEventListener("resize", () => { if (offen() && getComputedStyle(lade).position !== "fixed") schliessen(false); });
    lade.addEventListener("click", (e) => {
      const a = e.target.closest("a[href^='#']");
      if (!a) return;
      e.preventDefault();
      const href = a.getAttribute("href");
      const springen = () => {
        const t = document.getElementById(entziffern(href.slice(1)));
        if (!t) return;
        if (!t.hasAttribute("tabindex")) t.setAttribute("tabindex", "-1");
        t.focus({ preventScroll: true });
        let ziel = t.getBoundingClientRect().top + window.scrollY - (parseFloat(getComputedStyle(t).scrollMarginTop) || 0);
        const weg = wegrollen.get(shell);
        if (weg && weg.hoehe() && ziel - window.scrollY >= 40 && ziel + weg.hoehe() > weg.schwelle()) ziel += weg.hoehe();
        window.scrollTo({ top: Math.max(0, ziel), behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
        history.replaceState(history.state, "", href);
      };
      schliessen(false);
      // Wie nachDialog in wiki.js – aber in der Erfassungsphase: common.js hält den Schritt vor der Seite zurück.
      let erledigt = false;
      const los = () => { if (erledigt) return; erledigt = true; window.removeEventListener("popstate", bei, true); springen(); };
      const bei = () => setTimeout(los, 0);
      window.addEventListener("popstate", bei, true);
      setTimeout(los, 600);
    });
    return { schliessen };
  }

  /* Gleichnamige Seiten (Befund F17 der Critique vom 04.12.2026, Entscheidung „Abschnitt nur bei Gleichheit“): „Halten“,
     „Vorstieg“, „Rollen und Rechte“ gibt es mehrfach. Nur wenn ein Titel unter den Seiten, die das Konto sieht (seiten:
     [{id, title, parent_id}] – mit Stufe der Seitenbaum, im Lesemodus nur die freigegebenen), mehr als einmal vorkommt
     (ohne Rücksicht auf Groß/klein), bekommt jede dieser Seiten ihren Abschnitt: die Elternseite – heißt die bei einer
     anderen gleichnamigen Seite genauso, die nächste Ebene darüber, die sich von allen anderen unterscheidet (sonst die
     Elternseite). Gesucht wird nur unter seiten: Eine Seite, die das Konto nicht sieht, nennt nie ihren Namen. Eine Seite
     ganz oben hat keinen Abschnitt. Liefert {id → Abschnitt}; mitZusatz macht daraus „Halten (Seiltechnik)“. Dieselbe
     Regel rechnet api_wiki.titel_zusaetze für die Startseite. */
  const titelSchluessel = (t) => String(t || "").trim().toLowerCase();
  function titelZusaetze(seiten) {
    const nachId = new Map((seiten || []).map((s) => [s.id, s]));
    const gruppen = new Map();
    nachId.forEach((s) => {
      const k = titelSchluessel(s.title);
      if (!gruppen.has(k)) gruppen.set(k, []);
      gruppen.get(k).push(s);
    });
    const kette = (s) => {
      const out = [], gesehen = new Set([s.id]);
      for (let p = nachId.get(s.parent_id); p && !gesehen.has(p.id); p = nachId.get(p.parent_id)) {
        gesehen.add(p.id);
        out.push(p.title);
      }
      return out;
    };
    const zusatz = new Map();
    gruppen.forEach((gruppe) => {
      if (gruppe.length < 2) return;
      const ketten = gruppe.map(kette);
      gruppe.forEach((s, i) => {
        const meine = ketten[i];
        if (!meine.length) return;
        const ebene = meine.findIndex((t, e) => ketten.every((k, j) => j === i || titelSchluessel(k[e]) !== titelSchluessel(t)));
        zusatz.set(s.id, meine[Math.max(0, ebene)]);
      });
    });
    return zusatz;
  }
  const mitZusatz = (titel, zusatz) => (zusatz ? `${titel} (${zusatz})` : String(titel ?? ""));

  /* Suchwörter in einem Text hervorheben (Trefferseite): jedes Vorkommen, ohne Rücksicht auf Groß/klein, längere Wörter
     zuerst (sonst träfe „Seil“ in „Seilrolle“ nur halb). Der Text wird dabei maskiert – rein kommt Klartext. */
  function markieren(text, woerter) {
    const s = String(text || "");
    const w = [...new Set((woerter || []).map((t) => String(t).toLowerCase()).filter(Boolean))].sort((a, b) => b.length - a.length);
    if (!w.length) return esc(s);
    const re = new RegExp(w.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|"), "gi");
    let aus = "", i = 0;
    for (const m of s.matchAll(re)) {
      if (!m[0]) continue;
      aus += `${esc(s.slice(i, m.index))}<mark>${esc(m[0])}</mark>`;
      i = m.index + m[0].length;
    }
    return aus + esc(s.slice(i));
  }

  /* Trefferseite im Inhalt (Befund F1 der Critique vom 04.12.2026, Entscheidung des Nutzers „Trefferseite im Inhalt“):
     Enter im Suchfeld oder „Alle Treffer anzeigen“ unter den Vorschlägen zeigt in ziel (#wiki-content) die Überschrift mit
     dem Suchbegriff, darunter die Zahl der Treffer als Live-Region, je Treffer Titel (Link), Pfad und Ausschnitt mit
     hervorgehobenen Suchwörtern. Ohne Treffer ein Leerzustand mit Tipps und dem Weg zur Übersicht. Eine Logik für
     beide Leser wie sucheVerdrahten: Der Leser gibt mit, woher die Treffer kommen (holen(q) → {results, terms, gesamt,
     mehr}), wohin ein Treffer zeigt (adresse(slug)), die Übersicht (uebersicht), den Pfad (pfad(r) → [Titel]) und
     Marken (marken(r) → HTML) und den Abschnitt eines gleichnamigen Treffers (zusatz(r), titelZusaetze), einen Satz zum
     Leerzustand (hinweis), wie er Links verdrahtet
     (verdrahten(root)) und ob die Seite noch die gezeigte ist (aktuell()) – sonst bleibt eine späte Antwort liegen.
     Die Überschrift nimmt den Fokus; die Zahl kommt nach, sobald der Server antwortet (so meldet die Live-Region sie). */
  async function trefferseite(ziel, { q, holen, adresse, uebersicht, pfad = () => [], marken = () => "", hinweis = "",
    zusatz = () => "", verdrahten = () => {}, aktuell = () => true }) {
    ziel.innerHTML = `<div class="wiki-head"><h1 class="treffer-kopf" tabindex="-1">Suche: „${esc(q)}“</h1></div>
      <p class="wiki-meta treffer-zahl" role="status" aria-live="polite">${q.length < 2 ? "" : "Wird gesucht …"}</p>
      <div class="treffer-inhalt"></div>`;
    const kopf = ziel.querySelector(".treffer-kopf"), zahl = ziel.querySelector(".treffer-zahl");
    const inhalt = ziel.querySelector(".treffer-inhalt");
    kopf.focus({ preventScroll: true });
    window.scrollTo(0, 0);
    const zurUebersicht = `<div class="btn-row"><a class="btn secondary small" href="${esc(uebersicht)}" data-uebersicht="1">Zur Übersicht</a></div>`;
    const leer = (titel, saetze) => {
      inhalt.innerHTML = `<div class="leerzustand"><strong>${titel}</strong>${saetze}${zurUebersicht}</div>`;
      verdrahten(inhalt);
    };
    if (q.length < 2) return leer("Suchbegriff zu kurz", "Gib mindestens zwei Zeichen ein.");
    let d;
    try { d = await holen(q); } catch (e) {
      if (!aktuell()) return;
      zahl.textContent = "";
      return leer("Die Suche hat nicht geantwortet", `${esc(e.message)} Versuch es gleich noch einmal.`);
    }
    if (!aktuell()) return;
    const treffer = d.results || [];
    const woerter = d.terms || q.split(/\s+/);
    const gesamt = d.gesamt ?? treffer.length;
    if (!treffer.length) {
      zahl.textContent = "Keine Treffer";
      return leer(`Keine Treffer für „${esc(q)}“`, `${hinweis ? `<p>${hinweis}</p>` : ""}<ul class="treffer-tipps">
        <li>Prüfe die Schreibweise oder versuche ein anderes Wort.</li>
        <li>Suche mit weniger Wörtern – eine Seite muss alle Wörter enthalten.</li>
        <li>Ein Wortteil genügt: „Seil“ findet auch „Seilrolle“.</li></ul>`);
    }
    zahl.textContent = `${d.mehr ? "Mindestens " : ""}${gesamt} Treffer`;
    inhalt.innerHTML = `<ol class="trefferliste">${treffer.map((r) => {
      const weg = pfad(r) || [];
      const ab = zusatz(r);
      return `<li><a class="treffer-titel" href="${esc(adresse(r.slug))}">${markieren(r.title, woerter)}${ab ? ` (${esc(ab)})` : ""}</a>${marken(r)}
        ${weg.length ? `<div class="treffer-pfad"><span class="nur-vorlesen">Liegt unter </span>${weg.map(esc).join(" / ")}</div>` : ""}
        ${r.snippet ? `<p class="treffer-auszug">${markieren(r.snippet, woerter)}</p>` : ""}</li>`;
    }).join("")}</ol>${gesamt > treffer.length
      ? `<p class="help">Hier stehen die ersten ${treffer.length}. Mit weiteren Wörtern wird die Suche genauer.</p>` : ""}`;
    verdrahten(inhalt);
  }

  /* Titel einer einklappbaren Box ohne Überschriftszeichen. Steht der Titel im Editor als Überschrift (etwa weil
     eine Überschrift zur Box wurde), schrieb das Speichern „:::accordion #### Anfertigung“ – und die Leseansicht
     zeigte die Rauten (Rückmeldung vom 12.11.2026). Eine Überschrift ist im Titel nicht vorgesehen, es bleibt der
     Text. Nur eine echte Überschriftszeile zählt: Rauten mit Leerzeichen dahinter („#1 Fehler“ bleibt stehen),
     schließende Rauten nur bei ihr. */
  function klappTitel(t) {
    const s = String(t || "").trim();
    const m = /^#{1,6}(?:[ \t]+|$)/.exec(s);
    return m ? s.slice(m[0].length).replace(/(?:^|[ \t]+)#+[ \t]*$/, "").trim() : s;
  }

  return { render, bildmasse, reinigen, entziffern, klappTitel, titelzeileHeraus, buildToc, tocHtml, enhance, scrollToHash, tocScrollspy, istInhaltsbild, istInhaltsmedium,
           SCHMUCKBILD, istSchmuckbild,
           sucheVerdrahten, suchzeileEinrichten, inhaltEinrichten, titelZusaetze, mitZusatz, trefferseite, markieren,
           CALLOUTS, CALLOUT_FARBEN, ALIGNS, MARKERS, COLOR_NAMES, VIDEO_RE, AUDIO_RE, esc, allEmojis,
           fenceMask, imageWidth, embedMasse, istBaustein, bausteinElement, bausteinMasse,
           widgetRules, htmlMarksToSyntax, wrapMark, UMBRUCH };
})();
