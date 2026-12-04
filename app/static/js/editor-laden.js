/* Toast UI Editor erst bei Bedarf laden (Audit vom 04.12.2026, A2).

   Bis dahin lud jede Seite der Strömipedia und der Riegenkarten den Editor gleich mit – rund 720 kB Skript und Stil,
   auch zum bloßen Lesen. Jetzt nennt das Skript-Element dieser Datei nur die Adressen (data-js, data-css, beide mit
   Stempel aus url_for); geladen wird erst, wenn jemand bearbeitet: EDITOR_LADEN() liefert ein Promise, das mit true
   erfüllt ist, sobald toastui.Editor da ist. Scheitert das Laden (kein Netz), kommt false – die Aufrufer haben schon immer
   einen Rückfall ohne Editor (Markdown-Textfeld), und der nächste Aufruf versucht es neu.

   Die Skripte werden mit async = false eingefügt: Sie laden parallel und laufen trotzdem in der genannten Reihenfolge
   (Plugin und Sprachdatei brauchen den Editor). Die CSP erlaubt sie über 'self'. */
(function () {
  "use strict";
  const quelle = document.currentScript;
  const liste = (name) => ((quelle && quelle.dataset[name]) || "").split(/\s+/).filter(Boolean);
  const JS = liste("js");
  const CSS = liste("css");
  let laeuft = null;

  const da = () => !!(window.toastui && window.toastui.Editor);

  /* Die Stile kommen an die Stelle, an der sie vorher im Kopf standen: gleich hinter app.css. So gewinnen
     pruefungen.css und die Regeln der Seite weiter gegen die des Editors, wo beide gleich spezifisch sind. */
  let anker = null;
  function einfuegen(tag, attrs) {
    return new Promise((fertig) => {
      const el = document.createElement(tag);
      Object.assign(el, attrs);
      el.onload = () => fertig(true);
      el.onerror = () => { el.remove(); fertig(false); };
      if (tag === "link") {
        anker = anker || document.querySelector('link[rel="stylesheet"][href*="/css/app.css"]');
        if (anker) { anker.after(el); anker = el; return; }
      }
      document.head.appendChild(el);
    });
  }

  window.EDITOR_LADEN = function () {
    if (da()) return Promise.resolve(true);
    if (laeuft) return laeuft;
    anker = null;
    laeuft = Promise.all([
      ...CSS.map((href) => einfuegen("link", { rel: "stylesheet", href })),
      ...JS.map((src) => einfuegen("script", { src, async: false })),
    ]).then(() => {
      if (!da()) laeuft = null;
      return da();
    });
    return laeuft;
  };
})();
