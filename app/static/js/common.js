/* Gemeinsame Hilfsfunktionen für alle Seiten */
window.S = (function () {
  // Wörterbuch (texte.js, vor diesem Skript geladen) – ohne es die Grundwörter.
  const TEXTE = window.STROEMIS_TEXTE || { loeschen: "Löschen", abbrechen: "Abbrechen", frage: (was, tun = "löschen") => `${was} ${tun}?`,
                                           anzahl: (n, eins, viele) => (n ? `${n} ${n === 1 ? eins : viele}` : "") };
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* Meldungen ohne Text vom Server (UI/UX-Audit TX-21): sagen, was passiert ist und was zu tun ist – vorher stand nur
     „Fehler 502“ da, etwa wenn beim Neustart der vorgeschaltete Webserver statt der App antwortet. Echte Fehler der App
     bringen ihren eigenen Satz mit (FEHLER_TEXT in app/__init__.py). */
  const KEIN_NETZ = "Keine Verbindung zum Server. Prüf dein Netz und versuch es noch einmal.";
  const ersatzText = (status) => (status >= 500
    ? `Der Server ist gerade nicht erreichbar (Fehler ${status}). Versuch es gleich noch einmal.`
    : `Das hat nicht geklappt (Fehler ${status}). Lade die Seite neu und versuch es noch einmal.`);

  async function api(path, opts = {}) {
    const init = { method: opts.method || "GET", headers: { "X-Requested-With": "XMLHttpRequest" }, credentials: "same-origin" };
    // keepalive: Die Anfrage kommt auch an, wenn die Seite gerade geht (Neuladen, Zurück) – etwa Getipptes im Prüfformular.
    if (opts.keepalive) init.keepalive = true;
    if (opts.body instanceof FormData) {
      init.body = opts.body;
    } else if (opts.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(opts.body);
    }
    let res;
    try {
      res = await fetch(path, init);
    } catch (e) {
      // Kein Serverstatus: Das Netz war weg, der Server nicht erreichbar oder die Anfrage
      // abgebrochen. Das ist etwas anderes als "gibt es nicht" – wer beides gleich behandelt,
      // behauptet bei jedem Wacklen, der Inhalt existiere nicht.
      const netz = new Error(KEIN_NETZ);
      netz.status = 0;
      throw netz;
    }
    if (res.status === 401 && !path.startsWith("/api/auth/")) {
      location.href = "/login?next=" + encodeURIComponent(location.pathname);
      throw new Error("Nicht angemeldet");
    }
    let data = {};
    try { data = await res.json(); } catch (e) { /* leer */ }
    if (!res.ok) {
      // Der Status gehört an den Fehler: Nur damit lässt sich später "gibt es nicht" (404/403)
      // von "gerade nicht erreichbar" (0, 5xx) unterscheiden.
      const err = new Error(data.error || ersatzText(res.status));
      err.status = res.status;
      // Die ganze Antwort für Felder neben „error“ (etwa „zeile“ der Riegenkarten: welche Ausbilderzeile gemeint ist).
      err.daten = data;
      throw err;
    }
    return data;
  }

  let toastTimer;
  /* Ist ein Dialog offen, erscheint die Meldung bei IHM statt am unteren Fensterrand: Auf einem
     großen, hohen Bildschirm sitzt ein mittig geöffneter Dialog oft weit über dem unteren Rand –
     eine Fehlermeldung dort ("Bitte einen Titel angeben") blieb unbemerkt, während der Blick noch
     auf dem Formular lag. Ist über dem Dialog Platz, schwebt die Meldung wie eine Fahne darüber;
     füllt der Dialog fast den Bildschirm (Telefon), rutscht sie stattdessen in seinen oberen Rand.
     Berechnet wird das bei jedem Aufruf neu – der Dialog bewegt sich während der kurzen Anzeigezeit
     ohnehin nicht. */
  /* Ohne Dialog steht die Meldung unten – über allem, was dort klebt (Plan Phase 5d, F57: am Telefon stand sie oben und
     verdeckte die Reiter des Moduls; davor lag sie unten auf „Festschreiben“). Gemessen wird bei jeder Meldung, was in
     der unteren Hälfte des Fensters fest steht oder gerade unten klebt (Abschluss- und Sammelleiste der Materialablage,
     „Speichern“ der Einstellungen, Leiste der Einführung, „+ Album“, „Kommentieren“): ein Raster von Punkten, je Punkt
     elementsFromPoint. Flächen, die in der oberen Hälfte beginnen (Schubladen, Karte), zählen nicht; Dialoge regelt
     „bei-dialog“. Der Abstand vom unteren Rand bis zur obersten solchen Kante geht als --toast-unten an app.css. */
  function leistenUnten() {
    const h = document.documentElement.clientHeight, w = document.documentElement.clientWidth;
    let oben = h;
    const gesehen = new Set();
    for (let y = h - 2; y > h / 2; y -= 16) {
      for (const x of [0.08, 0.3, 0.5, 0.7, 0.92]) {
        for (const el of document.elementsFromPoint(w * x, y)) {
          if (gesehen.has(el)) continue;
          gesehen.add(el);
          if (el.id === "toast" || el.closest("dialog")) continue;
          const st = getComputedStyle(el);
          const r = el.getBoundingClientRect();
          // Unten klebend zählt nur, wer gerade klebt (an seinem Abstand vom unteren Rand steht) – eine Knopfzeile mitten
          // in einer kurzen Seite nicht.
          const klebt = st.position === "sticky" && st.bottom !== "auto" && Math.abs(r.bottom + parseFloat(st.bottom) - h) <= 2;
          if (st.position !== "fixed" && !klebt) continue;
          if (r.top >= h / 2 && r.top < oben) oben = r.top;
        }
      }
    }
    return Math.max(0, Math.round(h - oben));
  }
  function toastPositionieren(el) {
    const offene = document.querySelectorAll("dialog[open]");
    const dlg = offene[offene.length - 1];   // zuletzt geöffnet liegt oben (z. B. eine Rückfrage)
    if (!dlg) {
      el.classList.remove("bei-dialog", "bei-dialog-innen");
      el.style.setProperty("--toast-unten", leistenUnten() + "px");
      return;
    }
    const r = dlg.getBoundingClientRect();
    el.style.setProperty("--toast-x", Math.round(r.left + r.width / 2) + "px");
    el.classList.add("bei-dialog");
    if (r.top > 64) {
      el.style.setProperty("--toast-y", Math.round(r.top - 10) + "px");
      el.classList.remove("bei-dialog-innen");
    } else {
      el.style.setProperty("--toast-y", Math.round(r.top + 10) + "px");
      el.classList.add("bei-dialog-innen");
    }
  }
  /* Nicht auf dem Ziel (UI/UX-Audit 11.12.2026, AP-06): Ohne Dialog meidet die Meldung das Element mit dem Fokus bzw.
     opt.ziel – nach „Album anlegen“ lag „Album angelegt“ am Telefon genau auf „Bilder / Videos hochladen“, dem nächsten
     Schritt. Deckt sie es, rückt sie darüber (8 px Abstand), ist dort kein Platz, darunter. Bei offener Tastatur steht sie
     oben (app.css) – dann bleibt es dabei. */
  function zielMeiden(el, ziel) {
    const z = ziel || document.activeElement;
    if (el.classList.contains("bei-dialog") || document.documentElement.classList.contains("tastatur")) return;
    if (!z || z === document.body || z === document.documentElement || el.contains(z) || !z.getClientRects().length) return;
    const t = el.getBoundingClientRect(), r = z.getBoundingClientRect();
    if (!t.height || r.bottom <= t.top || r.top >= t.bottom || r.right <= t.left || r.left >= t.right) return;
    const h = document.documentElement.clientHeight;
    const jetzt = parseFloat(el.style.getPropertyValue("--toast-unten")) || 0;
    const sockel = h - t.bottom - jetzt;                 // fester Abstand der Regel in app.css (24 px, am Finger 12 px + Rand)
    const ueber = r.top - 8;                             // Unterkante der Meldung über dem Ziel
    const neu = ueber - t.height >= 8 ? h - ueber - sockel : h - (r.bottom + 8 + t.height) - sockel;
    el.style.setProperty("--toast-unten", Math.max(0, Math.round(neu)) + "px");
  }
  /* Solange die Meldung steht, gilt ihre Lage neu, wenn sich unten etwas ändert (EF-G01): Die Leiste der Führung wächst
     nach einer Aktion mit dem Text des nächsten Schritts – vorher blieb die Meldung 2,8 s auf „Weiter“ liegen, weil ihre
     Lage nur beim Erscheinen gemessen wurde. Beobachtet werden Klasse und Stil der Wurzel (--fuehrung-hoehe,
     fuehrung-leiste), die Fenstergröße und ein neuer Fokus (er ist das Ziel) – dazu das Ende jeder Bewegung auf der Seite
     (transitionend, animationend): Das Bottom-Sheet der Albumleiste fährt nach „Album anlegen“ 0,2 s lang herein, der
     Fokus kam auf „Bilder / Videos hochladen“, solange der Knopf noch unter der Meldung durchfuhr – danach lag sie am
     Telefon wieder 14 px darauf (Nachbesserung GV-B01). */
  let toastWache = null, toastZiel = null;
  const BEWEGUNG = ["transitionend", "animationend"];
  function toastNachfuehren(el, an) {
    if (toastWache) {
      toastWache.disconnect(); toastWache = null;
      window.removeEventListener("resize", toastNachfuehren.neu); document.removeEventListener("focusin", toastNachfuehren.neu);
      BEWEGUNG.forEach((t) => document.removeEventListener(t, toastNachfuehren.bewegt, true));
    }
    if (!an || !window.MutationObserver) return;
    let takt = 0;
    toastNachfuehren.neu = () => {
      cancelAnimationFrame(takt);
      takt = requestAnimationFrame(() => { if (el.classList.contains("show")) { toastPositionieren(el); zielMeiden(el, toastZiel); } });
    };
    // Die eigene Einblendung (opacity) zählt nicht.
    toastNachfuehren.bewegt = (e) => { if (e.target !== el) toastNachfuehren.neu(); };
    toastWache = new MutationObserver(toastNachfuehren.neu);
    toastWache.observe(document.documentElement, { attributes: true, attributeFilter: ["class", "style"] });
    window.addEventListener("resize", toastNachfuehren.neu);
    document.addEventListener("focusin", toastNachfuehren.neu);
    BEWEGUNG.forEach((t) => document.addEventListener(t, toastNachfuehren.bewegt, true));
  }

  /* Der Toast liegt als Popover in der obersten Ebene des Browsers – über dem Backdrop eines
     modalen Dialogs. Sonst stand „Bitte einen Nutzer wählen“ gedimmt HINTER dem Dialog, aus
     dem die Meldung kam. Ältere Browser ohne Popover zeigen ihn wie bisher.
     Die gemeinsame Rückmeldung für jede Schreibaktion (Gerätetest 01.11.2026, FT4): S.toast("Gespeichert") – eine
     Bestätigung als role="status" (höflich), ein Fehler (isError) als role="alert". Damit die Vorlesehilfe sie sicher
     ansagt, bleibt der Toast nach dem Ausblenden geöffnet (unsichtbar, ohne Text, nimmt keine Klicks an): Eine Live-Region,
     die erst mit ihrem Text sichtbar wird, sagt Chrome nicht verlässlich an – eine, deren Text sich ändert, schon. Bei
     jeder Meldung kommt er neu nach oben (über einen inzwischen geöffneten Dialog, sonst wäre er hinter dessen
     Abdunklung inert).
     opt.aktion/opt.tun (Plan Phase 5d, F15): ein Knopf in der Meldung, etwa „Rückgängig“ – die Meldung bleibt dann 10 s
     (Maßnahmenplan 08.12.2026, F9 – vorher 8 s) stehen, nimmt Klicks an und bleibt, solange Maus oder Fokus auf ihr liegen; der Knopf schließt sie und ruft tun().
     opt.ziel: das Element, um das es geht – die Meldung liegt nie darauf (ohne Angabe: das Element mit dem Fokus). */
  function toast(msg, isError, opt = {}) {
    const el = document.getElementById("toast");
    if (!el) return;
    // Ein Fehler unterbricht sofort (assertive), eine Bestätigung wartet, bis eine Sprechpause ist.
    const rolle = isError ? "alert" : "status";
    if (el.getAttribute("role") !== rolle) {
      el.setAttribute("role", rolle);
      el.setAttribute("aria-live", isError ? "assertive" : "polite");
    }
    el.className = "show" + (isError ? " err" : "");
    toastPositionieren(el);
    try {
      if (!el.hasAttribute("popover")) el.setAttribute("popover", "manual");
      if (el.matches(":popover-open")) el.hidePopover();
      el.showPopover();
    } catch (e) { /* kein Popover */ }
    el.textContent = msg;
    const weg = () => {
      toastNachfuehren(el, false);
      el.className = "";
      // Nach dem Ausblenden (Übergang 0,2 s) ohne Text – sonst fände man die alte Meldung beim Lesen der Seite.
      toastTimer = setTimeout(() => { el.textContent = ""; }, 250);
    };
    if (opt.aktion) {
      const knopf = document.createElement("button");
      knopf.type = "button";
      knopf.className = "toast-aktion";
      knopf.textContent = opt.aktion;
      knopf.addEventListener("click", () => { clearTimeout(toastTimer); weg(); opt.tun(); });
      el.append(" ", knopf);
      el.classList.add("mit-aktion");
    }
    toastZiel = opt.ziel || null;
    zielMeiden(el, toastZiel);
    toastNachfuehren(el, true);
    clearTimeout(toastTimer);
    const ablauf = () => {
      if (opt.aktion && (el.matches(":hover") || el.contains(document.activeElement))) { toastTimer = setTimeout(ablauf, 1000); return; }
      weg();
    };
    toastTimer = setTimeout(ablauf, opt.aktion ? 10000 : isError ? 5000 : 2800);
  }

  /* --- Zurück schließt Overlays (UI/UX vor dem Merge, A1) ---------------------------------------------------------
     Die Zurück-Taste oder -Geste (Android, Wischen am iPhone) verließ die Seite, auch wenn nur ein Dialog, eine
     Schublade oder eine Großansicht offen war – ein halb ausgefülltes Formular war damit weg. Jetzt legt jedes Overlay
     beim Öffnen einen eigenen Verlaufseintrag an (dieselbe Adresse, im Zustand die Tiefe unter OV); Zurück schließt das
     oberste Overlay statt die Seite zu verlassen. Schließt es auf anderem Weg (Knopf, Esc, daneben), nimmt es seinen
     Eintrag wieder heraus – kein doppeltes Zurück, und „Vor“ führt nicht in einen Zustand, den es nicht mehr gibt (ein
     solcher toter Eintrag wird sofort wieder verlassen).
     Ein Dialog wird dabei wie mit Esc geschlossen (Ereignis „cancel“): Wer Esc abfängt – ungespeicherte Freigaben,
     laufendes Hochladen, Unterschrift unterwegs –, hält auch Zurück auf; der Eintrag kommt dann wieder hinzu.
     Verträglich mit der eigenen Adressführung der Seiten: history.pushState/replaceState sind hier umhüllt. Schreibt
     eine Seite ihre Adresse um, während ein Overlay offen ist (Filter, #album=…), gilt die neue Adresse auch nach dem
     Schließen; wechselt die Strömipedia die Seite aus der offenen Schublade heraus, nimmt die neue Seite den Eintrag des
     Overlays ein, statt darüber zu liegen. Schritte zurück, die nur Overlays betreffen, sieht der Code der Seite nicht
     (popstate wird angehalten) – der Editor der Strömipedia fragte sonst „Änderungen verwerfen?“.
     Geht die Seite gerade (beforeunload: Speichern, dann location.href), unterbleibt der Schritt zurück: Chromium
     bräche damit den Seitenwechsel ab. Der Eintrag bleibt dann tot stehen und wird beim nächsten Zurück übersprungen. */
  const OV = "stroemisOverlay";
  const ovStapel = [];                 // offene Overlays mit eigenem Eintrag, unterstes zuerst: { tiefe, schliessen, offen }
  const ovNachher = [];                // geöffnet, während ein Schritt zurück lief – ihr Eintrag kommt danach
  let ovWarten = false;                // ein eigener Schritt zurück läuft, sein popstate steht aus
  let ovImZurueck = false;             // Overlays schließen gerade wegen Zurück
  let ovPlan = null;                   // geplanter Schritt zurück (setTimeout)
  let ovSeiteGeht = 0;                 // Zeitpunkt von beforeunload
  let ovVerborgen = false;             // zwischen pagehide und pageshow (bfcache)
  let ovSeite = null;                  // { state, url }: was die Seite in die Adresse schrieb, während ein Overlay offen war
  let ovAktuell = 0;                   // Tiefe des Eintrags, auf dem wir stehen
  let ovGesehen = location.href;       // die Adresse, die der Code der Seite zuletzt kannte
  const ovPush = history.pushState.bind(history);
  const ovReplace = history.replaceState.bind(history);
  const ovTiefe = (st) => (st && typeof st === "object" && typeof st[OV] === "number" ? st[OV] : 0);
  const ovMit = (st, d) => (d ? Object.assign({}, st && typeof st === "object" ? st : null, { [OV]: d }) : ovOhne(st));
  function ovOhne(st) {
    if (!st || typeof st !== "object" || !(OV in st)) return st;
    const rest = Object.assign({}, st);
    delete rest[OV];
    return Object.keys(rest).length ? rest : null;
  }
  const ovOben = () => (ovStapel.length ? ovStapel[ovStapel.length - 1].tiefe : 0);
  // Ein frisch geladenes Dokument hat kein offenes Overlay – stand der Eintrag auf einem (Zurück von einer anderen Seite
  // ohne bfcache), gilt er als gewöhnlicher Eintrag der Seite.
  if (ovTiefe(history.state)) ovReplace(ovOhne(history.state), "");

  function ovEintragen(o) {
    const d = ovTiefe(history.state);
    const k = ovOben();
    o.tiefe = k + 1;
    // Steht oben noch ein toter Eintrag (Overlay zu, Eintrag geblieben), nimmt das neue Overlay ihn ein.
    if (d > k) ovReplace(ovMit(history.state, o.tiefe), "");
    else ovPush(ovMit(history.state, o.tiefe), "", location.href);
    ovAktuell = o.tiefe;
    ovStapel.push(o);
  }
  function ovNachtragen() { ovNachher.splice(0).forEach((o) => { if (o.offen) ovEintragen(o); }); }
  /* Was erst nach dem eigenen Schritt zurück geschehen darf (UI/UX-Audit 11.12.2026, SN-02): Ein Link im Menü der
     Kopfleiste öffnete seine Seite, während das Schließen des Menüs noch history.go(-1) plante – in Chromium gewann der
     Seitenwechsel, der Eintrag des Menüs blieb stehen, und Zurück brauchte danach zwei Schritte. nachVerlauf(fn) ruft fn,
     sobald kein solcher Schritt mehr aussteht (sofort, wenn keiner geplant ist; spätestens nach 800 ms). */
  const ovDanach = [];
  function ovFertig() { ovDanach.splice(0).forEach((f) => { try { f(); } catch (e) { /* der nächste trotzdem */ } }); }
  function nachVerlauf(fn) {
    ovDanach.push(fn);
    if (!ovPlan && !ovWarten) ovFertig();
    else setTimeout(ovFertig, 800);
  }
  function ovZurueck() {
    if (ovPlan || ovVerborgen) return;
    ovFokus = document.activeElement;
    ovPlan = setTimeout(() => {
      ovPlan = null;
      if (ovVerborgen || ovWarten || ovImZurueck) return;
      const n = ovTiefe(history.state) - ovOben();
      if ((ovSeiteGeht && Date.now() - ovSeiteGeht < 3000) || n <= 0) { ovFokus = null; ovFertig(); return; }
      ovWarten = true;
      history.go(-n);
    }, 0);
  }
  /* Der Fokus vor dem eigenen Schritt zurück (L1-05): Steht in der Adresse eine Sprungmarke (…/import#bi-nacharbeit),
     setzt der Browser beim Schritt den Fokus aufs Dokument – nach Esc im Dialog lag er dann auf BODY statt auf dem Knopf,
     den der Dialog eben zurückbekommen hatte. Danach kommt er dorthin zurück. */
  let ovFokus = null;
  function ovFokusHalten() {
    const el = ovFokus;
    ovFokus = null;
    const zurueck = () => {
      const ae = document.activeElement;
      if (el && el !== ae && (!ae || ae === document.body) && fokussierbar(el)) el.focus({ preventScroll: true });
    };
    zurueck();
    setTimeout(zurueck, 0);
  }
  // Die Adresse, die die Seite während des Overlays gesetzt hat, gilt auch für den Eintrag darunter.
  function ovSeiteSetzen(d) {
    if (!ovSeite) return;
    ovReplace(ovMit(ovSeite.state, d), "", ovSeite.url);
    if (!d) ovSeite = null;
  }

  /* Ein Overlay anmelden: schliessen() schließt es wegen Zurück (false = bleibt offen). Zurück kommt { zu }, das der
     Aufrufer beim Schließen auf anderem Weg ruft (mehrfach unschädlich). */
  function overlayVerlauf(schliessen) {
    const o = { tiefe: 0, schliessen, offen: true };
    if (ovWarten || ovImZurueck) ovNachher.push(o);
    else ovEintragen(o);
    return {
      // Liegt dieses Overlay zuoberst? (Esc einer Schublade wirkt nur dann – darüber liegt sonst ein Menü oder Dialog.)
      oben: () => o.offen && (ovStapel.length ? ovStapel[ovStapel.length - 1] === o : ovNachher.includes(o)),
      zu() {
        if (!o.offen) return;
        o.offen = false;
        const i = ovNachher.indexOf(o);
        if (i >= 0) { ovNachher.splice(i, 1); return; }
        const j = ovStapel.indexOf(o);
        if (j < 0) return;                       // von einer neuen Seite abgelöst
        ovStapel.splice(j, 1);
        ovZurueck();
      },
    };
  }

  /* Ein <dialog> anmelden (nach showModal). Ein Folgedialog im selben Element (S.dialog bei offenem #dlg) behält den
     Eintrag; erst das endgültige Schließen nimmt ihn heraus. */
  const dlgVerlauf = new WeakMap();
  function dialogVerlauf(dlg) {
    if (dlg && dlg.open) fussMessen(dlg);
    if (!dlg || dlgVerlauf.has(dlg)) return;
    const h = overlayVerlauf(() => {
      const ev = new Event("cancel", { cancelable: true });
      dlg.dispatchEvent(ev);
      if (ev.defaultPrevented) return false;
      dlgVerlauf.delete(dlg);
      dlg.close();
      return true;
    });
    dlgVerlauf.set(dlg, h);
    const zu = () => {
      if (dlg.open) return;                      // gleich wieder geöffnet (Folgedialog)
      dlg.removeEventListener("close", zu);
      if (dlgVerlauf.get(dlg) === h) dlgVerlauf.delete(dlg);
      h.zu();
    };
    dlg.addEventListener("close", zu);
  }

  /* Ein Overlay, das eine Klasse öffnet (Schubladen, Seitenleiste der Karte): offen, solange el die Klasse trägt und
     gilt() stimmt (etwa: die Leiste ist gerade eine Schublade). schliessen() schließt es so, wie es die Seite selbst tut. */
  function klassenVerlauf(el, klasse, schliessen, gilt) {
    if (!el) return;
    let h = null;
    const pruefen = () => {
      const auf = el.classList.contains(klasse) && (!gilt || gilt());
      if (auf && !h) {
        const neu = overlayVerlauf(() => { if (h === neu) h = null; schliessen(); return !el.classList.contains(klasse); });
        h = neu;
      } else if (!auf && h) {
        const alt = h;
        h = null;
        alt.zu();
      }
    };
    new MutationObserver(pruefen).observe(el, { attributes: true, attributeFilter: ["class"] });
    pruefen();
    return { oben: () => Boolean(h && h.oben()) };
  }

  /* Eine Seitenleiste, die unter 1024 px zur Schublade wird (Seitenbaum der Strömipedia; Gerätetest 01.11.2026, B14):
     Zugeklappt ist sie inert und aria-hidden – für Tastatur und Vorlesehilfe nicht da, nicht nur nach links geschoben.
     Die Knöpfe, die sie öffnen (knoepfe: Selektor, auch später gezeichnete), tragen aria-expanded. Zugeklappt heißt: ohne
     die Klasse „open“, solange sie eine Schublade ist (position: fixed); ab 1024 px steht sie fest daneben und bleibt
     bedienbar. Neu geprüft bei jedem Öffnen und Schließen und wenn sich die Fenstergröße ändert. */
  function schubladeZustand(el, knoepfe) {
    if (!el) return;
    const pruefen = () => {
      const auf = el.classList.contains("open");
      const zu = !auf && getComputedStyle(el).position === "fixed";
      el.inert = zu;
      if (zu) el.setAttribute("aria-hidden", "true"); else el.removeAttribute("aria-hidden");
      if (knoepfe) document.querySelectorAll(knoepfe).forEach((k) => k.setAttribute("aria-expanded", String(auf)));
    };
    new MutationObserver(pruefen).observe(el, { attributes: true, attributeFilter: ["class"] });
    window.addEventListener("resize", pruefen);
    pruefen();
  }

  /* --- Schublade: ein Baustein (UI/UX-Audit 11.12.2026, S10) -------------------------------------------------------
     Vorher hatte jede Schublade ihre eigene Logik; Esc schloss den Seitenbaum der Strömipedia und die Albumleiste der
     Ankerplätze nicht (WI-07, AP-18), während Lesemodus, Inhalt-Schublade und Materialablage es taten (README, „Esc
     schließt Menüs und Schubladen“). schublade(el, opt) gibt einer Leiste, die eine Klasse öffnet, alles zusammen:
     Zurück schließt (klassenVerlauf), Esc schließt – nur, wenn sie zuoberst liegt (kein Menü, Dialog oder Großansicht
     darüber) –, der Fokus kommt an den Auslöser zurück (das Element, das ihn beim Öffnen hatte, sonst der erste Knopf
     aus opt.knoepfe), und zugeklappt ist sie inert und aria-hidden (schubladeZustand). opt: klasse (Vorgabe „open“),
     knoepfe (Selektor der Knöpfe, die sie öffnen – sie tragen aria-expanded), schliessen (wie die Seite sie schließt,
     Vorgabe: Klasse weg), gilt (ob sie gerade eine Schublade ist; Vorgabe: position fixed), inert: false und fokus: false,
     wenn die Seite das selbst regelt (Albumleiste: panelAuf, closePanel). Seitenbaum von links und Inhalt von rechts
     bleiben, wie sie sind (README) – der Baustein regelt nur das Verhalten. */
  function schublade(el, opt = {}) {
    if (!el) return null;
    const klasse = opt.klasse || "open";
    const gilt = opt.gilt || (() => getComputedStyle(el).position === "fixed");
    const schliessen = opt.schliessen || (() => el.classList.remove(klasse));
    const verlauf = klassenVerlauf(el, klasse, schliessen, gilt);
    if (opt.inert !== false) schubladeZustand(el, opt.knoepfe);
    let ausloeser = null, auf = el.classList.contains(klasse);
    new MutationObserver(() => {
      const jetzt = el.classList.contains(klasse);
      if (jetzt === auf) return;
      auf = jetzt;
      if (opt.fokus === false) return;
      if (jetzt) { const ae = document.activeElement; ausloeser = ae && ae !== document.body && !el.contains(ae) ? ae : null; return; }
      const ae = document.activeElement;
      if (ae && ae !== document.body && !el.contains(ae)) { ausloeser = null; return; }   // der Fokus steht schon woanders
      const knopf = opt.knoepfe ? [...document.querySelectorAll(opt.knoepfe)].find(fokussierbar) : null;
      const ziel = fokussierbar(ausloeser) ? ausloeser : knopf;
      ausloeser = null;
      if (ziel) ziel.focus({ preventScroll: true });
    }).observe(el, { attributes: true, attributeFilter: ["class"] });
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape" || e.defaultPrevented || !el.classList.contains(klasse) || !gilt() || !verlauf.oben()) return;
      // Ein Dialog darüber (Großansicht aus der Albumleiste) schließt zuerst – sein Esc gehört ihm.
      if ([...document.querySelectorAll("dialog[open]")].some((d) => !el.contains(d) && d.matches(":modal"))) return;
      e.preventDefault();
      schliessen();
    });
    return { schliessen };
  }

  window.addEventListener("popstate", (e) => {
    const d = ovTiefe(e.state);
    const vorher = ovAktuell;
    ovAktuell = d;
    // Den Code der Seite (Strömipedia, öffentliche Seiten) geht der Schritt nur an, wenn sich die Adresse wirklich ändert.
    const durchlassen = () => {
      if (location.href === ovGesehen) e.stopImmediatePropagation();
      else ovGesehen = location.href;
    };
    if (ovWarten) {                                   // unser eigener Schritt zurück
      if (d > ovOben()) { e.stopImmediatePropagation(); history.go(-(d - ovOben())); return; }   // noch nicht unten
      ovWarten = false;
      ovSeiteSetzen(d);
      durchlassen();
      ovNachtragen();
      ovFokusHalten();
      ovFertig();
      return;
    }
    const k = ovOben();
    if (d > k) {                                      // toter Eintrag (Vor, oder Zurück auf ein schon geschlossenes Overlay)
      e.stopImmediatePropagation();
      ovWarten = true;
      history.go(-(d - k));
      return;
    }
    if (d === k) {
      // Nur ein toter Eintrag lag dazwischen (Overlay zu, während die Seite schon ging): weiter zurück, als wäre er nicht da.
      if (vorher > d) { e.stopImmediatePropagation(); history.back(); return; }
      durchlassen();
      return;
    }
    // Zurück: die Overlays über d schließen, das oberste zuerst; ein Dialog kann es ablehnen (cancel wie Esc).
    ovSeiteSetzen(d);
    durchlassen();
    ovImZurueck = true;
    const bleiben = [];
    try {
      while (ovStapel.length && ovOben() > d) {
        const o = ovStapel.pop();
        if (o.schliessen() === false) { bleiben.push(o); break; }
        o.offen = false;
      }
    } finally {
      ovImZurueck = false;
    }
    // Abgelehnt: das Overlay (und was darunter über d lag) bekommt seinen Eintrag zurück.
    const wieder = ovStapel.filter((o) => o.tiefe > d).concat(bleiben);
    ovStapel.splice(ovStapel.length - (wieder.length - bleiben.length), wieder.length - bleiben.length);
    wieder.forEach(ovEintragen);
    ovNachtragen();
  });
  window.addEventListener("hashchange", () => { ovGesehen = location.href; });
  window.addEventListener("beforeunload", () => { ovSeiteGeht = Date.now(); });
  window.addEventListener("pagehide", () => { ovVerborgen = true; });
  window.addEventListener("pageshow", (e) => {
    ovVerborgen = false;
    ovSeiteGeht = 0;
    if (!e.persisted) return;
    ovAktuell = ovTiefe(history.state);
    ovGesehen = location.href;
    // Aus dem bfcache zurück: Was beim Verlassen schloss (Schubladen), hat seinen Eintrag noch – den verlassen wir.
    const n = ovTiefe(history.state) - ovOben();
    if (n > 0) { ovWarten = true; history.go(-n); }
  });
  history.pushState = function (state, titel, url) {
    if (ovTiefe(history.state)) {
      // Seitenwechsel aus einem offenen Overlay heraus: Die neue Seite nimmt dessen Eintrag ein; die offenen Overlays
      // schließen danach ohne eigenen Schritt zurück.
      ovStapel.splice(0);
      ovNachher.splice(0);
      ovSeite = null;
      ovReplace(ovOhne(state), titel, url);
    } else {
      ovPush(state, titel, url);
    }
    ovAktuell = 0;
    ovGesehen = location.href;
  };
  history.replaceState = function (state, titel, url) {
    const d = ovTiefe(history.state);
    if (d) {
      ovReplace(ovMit(ovOhne(state), d), titel, url);
      ovSeite = { state: ovOhne(state), url: location.href };
    } else {
      ovReplace(state, titel, url);
    }
    ovGesehen = location.href;
  };

  /* Dialog mit HTML-Inhalt. onOpen erhält das Dialog-Element. */
  function dialog(html, onOpen) {
    const dlg = document.getElementById("dlg");
    const body = document.getElementById("dlg-body");
    const folge = dlg.open;
    body.innerHTML = html;
    // Ein Folgedialog im selben #dlg (Übernahme aus der Recherche, „Konto angelegt“, Antworten aus dem Kommentarblatt)
    // beginnt oben – vorher erbte er die Rollposition des vorigen und öffnete mitten im Inhalt (UI/UX-Audit, L1-02).
    body.scrollTop = 0;
    body.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", () => dlg.close()));
    // Der Titel benennt den Dialog – so sagt die Vorlesehilfe beim Öffnen, worum es geht.
    const titel = body.querySelector("h2");
    if (titel) { titel.id = titel.id || "dlg-titel"; dlg.setAttribute("aria-labelledby", titel.id); }
    else dlg.removeAttribute("aria-labelledby");
    // showModal() setzt den Fokus selbst aufs erste Bedienelement – auf dem Telefon meist ein Textfeld, und dann ging
    // sofort die Bildschirmtastatur auf und verdeckte den halben Dialog. Am Touchgerät bekommt deshalb der Titel den
    // Fokus (autofocus; ein autofocus am <dialog> selbst übergeht Chromium); die Tastatur kommt erst, wenn man ins
    // Feld tippt. Mit Maus und Tastatur bleibt es beim ersten Feld. Wer ein Feld ausdrücklich mit autofocus versieht
    // (Kommentar und Antwort im Wiki: Der Dialog ist nur zum Schreiben da), behält es – auch am Touchgerät.
    if (titel && window.matchMedia("(pointer: coarse)").matches && !body.querySelector("[autofocus]")) {
      titel.tabIndex = -1; titel.autofocus = true;
    }
    // Erst öffnen, dann onOpen: Ein geschlossener Dialog ist display:none – focus() und
    // scrollIntoView() darin liefen ins Leere, und der Fokus landete auf dem ersten Element.
    if (!folge) dlg.showModal();
    dialogVerlauf(dlg);
    fussMessen(dlg);
    // Rollt der Inhalt (lange Dialoge wie „Nutzer bearbeiten“), zählt Chromium den rollenden Körper selbst als erstes
    // Bedienelement und setzt den Fokus dorthin statt aufs erste Feld – dann eben von Hand aufs erste Feld.
    // Ebenso, wenn es das „i“ hinter dem Titel oder einem Feld traf: Der Fokus gehört aufs erste Bedienelement, und die
    // Info soll nicht beim Öffnen von selbst aufgehen. Ein Folgedialog bekommt von showModal() gar keinen Fokus (er lag
    // danach auf BODY – L3-04, LS-05): dieselbe Regel von Hand. Nie mit Rollen (S7): Der Dialog beginnt oben.
    const ae = document.activeElement;
    if (folge || ae === body || ae === dlg || !body.contains(ae) || (ae && ae.closest && ae.closest(".info"))) dialogFokus(dlg);
    else body.scrollTop = 0;
    if (onOpen) onOpen(dlg, body);
    return dlg;
  }
  const BEDIENELEMENT = "input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled]), button:not([disabled]), a[href], summary";
  /* Fokus beim Öffnen eines Dialogs (UI/UX-Audit 11.12.2026, S7; „Schon entschieden“ 7): am Finger auf den Titel, mit
     Maus und Tastatur aufs erste Bedienelement (erstes: ein bestimmtes, etwa „Übung starten“ im Willkommen der
     Materialablage), ein Feld mit autofocus behält ihn. Immer ohne Rollen, und der Inhalt steht danach oben – das
     Willkommen öffnete auf fold-zu und Telefon quer sonst ans Ende gerollt, der Titel verdeckt (SN-06). Für eigene
     <dialog> der Module (nach showModal) wie für S.dialog. */
  function dialogFokus(dlg, erstes) {
    const body = dlg.querySelector(".dlg-body") || dlg;
    const titel = body.querySelector("h2");
    const auto = body.querySelector("[autofocus]:not(h2)");
    let ziel = auto;
    if (!ziel && titel && window.matchMedia("(pointer: coarse)").matches) { titel.tabIndex = -1; ziel = titel; }
    if (!ziel) ziel = erstes || [...body.querySelectorAll(BEDIENELEMENT)].find((el) => !el.closest(".info") && el.getClientRects().length);
    if (!ziel && titel) { titel.tabIndex = -1; ziel = titel; }
    if (ziel) ziel.focus({ preventScroll: true });
    body.scrollTop = 0;
    dlg.scrollTop = 0;
    // Ein Feld mit autofocus weiter unten kommt doch ins Bild (es ist der Zweck des Dialogs).
    if (ziel === auto && auto && auto.scrollIntoView) auto.scrollIntoView({ block: "nearest" });
  }
  /* Platz über der klebenden Knopfzeile (UI/UX-Audit 11.12.2026, RK-06 und MP-02): scroll-padding-bottom des rollenden
     Dialogkörpers kommt aus der gemessenen Höhe der Zeile (--dlg-fuss, app.css) – fest 80 px reichten nicht, die Zeile
     mit dem Speicherstand der Bewertung ist bis 126 px hoch, und Pflichtmeldung bzw. fokussiertes Feld lagen darunter.
     Gemessen bei jedem Öffnen und Inhaltswechsel und wenn die Zeile ihre Höhe ändert (Stand bricht um). */
  const fussBeobachter = window.ResizeObserver ? new ResizeObserver((liste) => liste.forEach((e) => {
    const b = e.target.parentElement;
    if (b) b.style.setProperty("--dlg-fuss", `${Math.ceil(e.target.getBoundingClientRect().height)}px`);
  })) : null;
  function fussMessen(dlg) {
    if (!dlg) return;
    dlg.querySelectorAll(".dlg-body > .dlg-actions:last-child").forEach((fuss) => {
      fuss.parentElement.style.setProperty("--dlg-fuss", `${Math.ceil(fuss.getBoundingClientRect().height)}px`);
      if (fussBeobachter) fussBeobachter.observe(fuss);
    });
  }

  /* Rückfrage in einem eigenen Dialog – so bleibt ein bereits offener Dialog (z. B. der Versionsverlauf) darunter stehen,
     statt mit geschlossen zu werden. neinLabel: wenn „Abbrechen“ missverständlich wäre (die Hauptaktion heißt selbst
     „… abbrechen“). Der Titel ist die Frage selbst („Ordner „X“ löschen?“, UI/UX vor dem Merge A4) – aus dem Text
     genommen, der Rest steht darunter; opt.titel setzt ihn ausdrücklich, opt.html ersetzt den Text darunter (fertiges
     HTML, Eingaben mit esc). Endgültiges (Vorgabe) bestätigt der rote Rahmenknopf „btn danger“; opt.endgueltig: false
     für Rückfragen, bei denen nichts verloren geht („Senden“, „Wiederherstellen“, „Zuordnen“, „Entziehen“) – dann ist
     die Hauptaktion der gewöhnliche rote Knopf. Der Fokus steht beim Öffnen auf „Abbrechen“ (opt.fokus: "nein" sagt
     dasselbe ausdrücklich; seit GV-B03 immer so, auch wenn die Rückfrage rollt). */
  function frageTeilen(text) {
    const t = String(text || "").trim();
    const ende = t.indexOf("?");
    if (ende < 0) return { titel: t || "Bist du sicher?", rest: "" };
    const satz = t.lastIndexOf(". ", ende);
    const anfang = satz < 0 ? 0 : satz + 2;
    return { titel: t.slice(anfang, ende + 1), rest: `${t.slice(0, anfang)}${t.slice(ende + 1)}`.trim() };
  }
  /* Seit dem UI/UX-Audit (11.12.2026, S11, LS-07) die bevorzugte Form: confirm({ was, tun, folge, ok, nein, endgueltig,
     fokus, html }) – der Titel nach dem Muster aus texte.js („Konto „Name“ löschen?“: was = Gegenstand mit Namen, tun =
     Verb, Vorgabe „löschen“), darunter folge als Satz (ohne Nullposten – wer zählt, nimmt S.texte.anzahl), der Knopf
     heißt nach dem Verb („Löschen“; ok setzt ihn ausdrücklich). Vorher gab es drei Formen nebeneinander (Titel ohne
     Frage, „Endgültig löschen“ neben „Löschen“, „0 Artikel …“). Die Textform oben bleibt gültig.
     Fokus (S9): Nach dem Schließen steht er wieder am Auslöser – auch wenn der in einem inzwischen geschlossenen Menü lag
     („Mehr › Löschen“, AP-11): dann auf dessen Knopf. Zeichnet die Seite den Auslöser nach der Antwort neu, sucht
     der Fokuswächter (unten) sein Gegenstück. */
  function confirm(text, okLabel, neinLabel, opt = {}) {
    if (text && typeof text === "object") {
      const o = text;
      const tun = o.tun || "löschen";
      const titel = o.frage || TEXTE.frage(o.was, tun);
      const ok = o.ok || (tun === "löschen" ? TEXTE.loeschen : tun.charAt(0).toUpperCase() + tun.slice(1));
      return confirm("", ok, o.nein || "", { titel, html: o.html !== undefined ? o.html : (o.folge ? `<p>${esc(o.folge)}</p>` : ""),
                                            endgueltig: o.endgueltig, fokus: o.fokus });
    }
    // Der Auslöser, solange er noch dasteht – danach kann ihn die Seite neu zeichnen oder sein Menü geschlossen sein.
    // Ohne Fokus (ein Menüeintrag, dessen Menü sich beim Klick schloss, verlor ihn schon): der zuletzt angeklickte Knopf.
    const ae0 = document.activeElement;
    const merk = ae0 && ae0.nodeType === 1 && ae0 !== document.body ? merken(ae0) : fokusMerk || zuletztGeklickt();
    return new Promise((resolve) => {
      const teile = frageTeilen(text);
      const titel = opt.titel || teile.titel;
      const unten = opt.html !== undefined ? opt.html : (opt.titel ? (text ? `<p>${esc(text)}</p>` : "") : (teile.rest ? `<p>${esc(teile.rest)}</p>` : ""));
      const dlg = document.createElement("dialog");
      dlg.setAttribute("aria-labelledby", "c-titel");
      dlg.innerHTML = `<div class="dlg-body"><h2 id="c-titel">${esc(titel)}</h2>${unten}
        <div class="dlg-actions"><button class="btn secondary" id="c-no" type="button">${esc(neinLabel || TEXTE.abbrechen)}</button>
        <button class="${opt.endgueltig === false ? "btn" : "btn danger"}" id="c-ok" type="button">${esc(okLabel || TEXTE.loeschen)}</button></div></div>`;
      document.body.appendChild(dlg);
      const done = (v) => { resolve(v); dlg.close(); };
      dlg.querySelector("#c-ok").onclick = () => done(true);
      dlg.querySelector("#c-no").onclick = () => done(false);
      dlg.addEventListener("close", () => {
        resolve(false);
        dlg.remove();
        const ae = document.activeElement;
        if ((!ae || ae === document.body || !ae.getClientRects().length) && merk) wiederfinden(merk, true);
      });
      dlg.showModal();
      dialogVerlauf(dlg);
      // Der Fokus steht immer auf „Abbrechen“, der sicheren Wahl – am Finger wie mit der Tastatur, ohne zu rollen. Von
      // selbst nahm der Browser bei einer Rückfrage, die höher ist als das Fenster, den rollenden Körper (fold-zu,
      // Nachbesserung GV-B03); die Frage steht oben, die Knöpfe kleben unten im Bild.
      dlg.querySelector("#c-no").focus({ preventScroll: true });
      dlg.querySelector(".dlg-body").scrollTop = 0;
    });
  }

  function fmtDate(iso, withTime) {
    if (!iso) return "";
    const d = new Date(iso);
    if (isNaN(d)) return iso;
    const o = { day: "2-digit", month: "2-digit", year: "numeric" };
    if (withTime) { o.hour = "2-digit"; o.minute = "2-digit"; }
    return d.toLocaleString("de-DE", o);
  }

  /* Zeitangabe in Listen („Zuletzt besucht“, „Neu und geändert“ – Startseite und Übersicht der Strömipedia, Plan Phase 5d,
     F51): heute die Uhrzeit, gestern „gestern“, sonst Tag und Monat (das Jahr nur, wenn es nicht dieses ist); die volle
     Angabe im title. Liefert ein <time>-Element als HTML. */
  function wann(iso) {
    const d = new Date(iso);
    if (!iso || isNaN(d)) return "";
    const jetzt = new Date();
    const gestern = new Date(jetzt.getFullYear(), jetzt.getMonth(), jetzt.getDate() - 1);
    let text;
    if (d.toDateString() === jetzt.toDateString()) text = d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
    else if (d.toDateString() === gestern.toDateString()) text = "gestern";
    else text = d.toLocaleDateString("de-DE", d.getFullYear() === jetzt.getFullYear()
      ? { day: "2-digit", month: "2-digit" } : { day: "2-digit", month: "2-digit", year: "numeric" });
    return `<time datetime="${esc(iso)}" title="${esc(fmtDate(iso, true))}">${esc(text)}</time>`;
  }

  function fmtCoord(lat, lon) {
    if (lat == null || lon == null) return "";
    return `${lat.toFixed(5)}, ${lon.toFixed(5)}`;
  }

  const CAT = { seil: "Seiltechnik", wasser: "Übungsgewässer", sonstiges: "Sonstiges" };

  /* Was beim Abmelden aus dem Browser verschwindet: Entwürfe, die Stoppuhr einer Prüfung –
     alles, was Inhalt trägt. Am gemeinsamen Rechner fände sonst die nächste Person den
     ungespeicherten Text ihres Vorgängers im Entwurfsbalken. Einstellungen ohne Inhalt
     (Breite der Seitenleiste, zugeklapptes Verzeichnis) bleiben; sie verraten nichts. Die
     Ansichtswahl der Prüfungsseite teilt den Vorsatz „pruef:“ und geht mit – ein Klick stellt
     sie wieder her. */
  const BLEIBT = new Set(["stroemis-sidebar", "stroemis-toc-aus"]);
  function ablageLeeren() {
    // In einer Übung zeigen localStorage und sessionStorage auf die Übungsablage (einfuehrung.js) – geleert wird die echte.
    const echt = window.S && window.S.einfuehrung && window.S.einfuehrung.echteAblage;
    for (const speicher of echt ? echt() : [window.localStorage, window.sessionStorage]) {
      try {
        const weg = [];
        for (let i = 0; i < speicher.length; i++) {
          const k = speicher.key(i);
          if (k && /^(stroemis-|pruef:)/.test(k) && !BLEIBT.has(k)) weg.push(k);
        }
        weg.forEach((k) => speicher.removeItem(k));
      } catch (e) { /* kein Speicher (privater Modus, abgeschaltet) – dann gibt es auch nichts zu löschen */ }
    }
  }

  document.addEventListener("click", async (e) => {
    /* Nur der Knopf in der Hauptnavigation (base.html) meldet ab. Geprüft wurde vorher allein
       die id – und ein <span id="logout"> im Artikel warf damit jeden hinaus, der es anklickte.
       Die Reinigung (markdown.js, RAHMEN_ID) lässt die id im Inhalt inzwischen nicht mehr zu;
       das hier ist der zweite Riegel. */
    const knopf = e.target.closest && e.target.closest("button#logout, a#logout");
    if (!knopf || !knopf.closest("header nav")) return;
    try { await api("/api/auth/logout", { method: "POST", body: {} }); }
    catch (err) { toast("Abmelden hat nicht geklappt: " + err.message, true); return; }
    ablageLeeren();
    location.href = "/login";
  });

  /* Abmelden und „Zurück“ (Sicherheitshinweis der zweiten Durchsicht vor dem Merge, 02.11.2026): Der Browser hält zuletzt
     besuchte Seiten samt Inhalt im Speicher (bfcache) und zeigt sie bei „Zurück“ ohne Anfrage an den Server – nach dem
     Abmelden also die angemeldete Seite. Kommt eine angemeldete Seite so zurück, fragt sie /api/me; gehört die Sitzung
     nicht mehr diesem Konto (abgemeldet, abgelaufen, anderes Konto) oder antwortet niemand (kein Netz), lädt sie neu – dann
     entscheidet der Server (Anmeldung) bzw. der Service Worker (Hinweisseite ohne Netz). Bis die Antwort da ist, bleibt der
     Inhalt verdeckt. Bewusst nicht „Cache-Control: no-store“ für angemeldete Seiten: Ob ein Browser solche Seiten aus dem
     bfcache hält, regelt jeder anders (Chromium seit 2024 zum Teil doch), und der schnelle Rückweg bleibt so erhalten. */
  window.addEventListener("pageshow", async (e) => {
    const ich = window.STROEMIS && window.STROEMIS.user;
    if (!e.persisted || !ich) return;
    const wurzel = document.documentElement;
    wurzel.style.visibility = "hidden";
    let gleich;
    try {
      const r = await fetch("/api/me", { credentials: "same-origin", cache: "no-store",
                                         headers: { "X-Requested-With": "XMLHttpRequest" } });
      const d = r.ok ? await r.json() : null;
      gleich = !!(d && d.user && d.user.id === ich.id);
    } catch (err) { gleich = false; }
    if (gleich) wurzel.style.visibility = "";
    else location.reload();
  });

  /* Ein Tipp neben ein offenes Menü schließt nur (UI/UX-Audit 11.12.2026, SN-09): Das Menü schloss schon beim Aufsetzen,
     der Klick danach lief aber weiter – wer am Telefon neben das Menü tippte, um es zu schließen, öffnete zugleich den
     Link darunter (etwa „gesperrt“ in der Übersicht der Materialablage). Jetzt schluckt ein solcher Klick sich selbst –
     für die Menüs der Kopfleiste, jedes details.menue und die schwebenden Menüs gleich. Am Fenster in der
     Erfassungsphase: vor allen anderen Handlern, solange das Menü noch offen ist. Ein Tipp auf den Menüknopf selbst oder
     in die Liste wirkt wie bisher; Tasten lösen kein pointerdown aus und bleiben unberührt. */
  const MENUE_OFFEN = "details.menue[open], .menue-schwebend, .nav-mehr-liste:not([hidden]), .nav-profil-liste:not([hidden])";
  let menueSchlucken = 0;
  window.addEventListener("pointerdown", (e) => {
    menueSchlucken = 0;
    const offen = [...document.querySelectorAll(MENUE_OFFEN)];
    if (!offen.length || e.button > 0) return;
    const drin = offen.some((m) => {
      const huelle = m.matches(".nav-mehr-liste, .nav-profil-liste") ? m.parentElement : m;
      return huelle.contains(e.target) || Boolean(m.menueAnker && m.menueAnker.contains(e.target));
    });
    if (drin) return;
    // Der Knopf eines anderen Menüs wechselt in einem Tipp hinüber (Profilmenü offen, Tipp auf „Mehr“) – nur Links und
    // Knöpfe darunter bleiben ungetroffen.
    const anderer = e.target.closest && e.target.closest(".nav-mehr-knopf, .nav-profil-knopf, details.menue > summary");
    if (!anderer) menueSchlucken = Date.now();
    // details.menue schloss bisher erst beim Klick – der kommt jetzt nicht mehr an.
    offen.forEach((m) => { if (m.matches("details.menue")) menueZu(m, false); });
  }, true);
  window.addEventListener("click", (e) => {
    if (!menueSchlucken) return;
    const frisch = Date.now() - menueSchlucken < 1500;
    menueSchlucken = 0;
    if (!frisch) return;
    e.preventDefault();
    e.stopPropagation();
  }, true);

  /* Hauptnavigation, die nicht in die Bauchbinde passt (Telefon, Tablet hochkant, Konten mit allen Modulen): Vorher
     rollte die Leiste unsichtbar seitlich, und „Profil“ und „Abmelden“ lagen ohne jeden Hinweis hinter dem Rand.
     Jetzt weicht Schritt für Schritt, was entbehrlich ist – erst der eigene Name, dann der Schriftzug neben dem
     Zeichen. Reicht das nicht, wandern die hinteren Punkte (zuerst „Profil“ und „Abmelden“ aus dem Profilmenü, dann
     die Module von rechts) in das Menü „Mehr“ am rechten Rand („Priority+“); der gerade aktive Punkt bleibt immer
     stehen. Neu geordnet wird bei jeder Breitenänderung und wenn die Hausschrift nachgeladen ist. Ohne Skript rollt
     die Leiste wie bisher.
     Profilmenü (Maßnahmenplan vom 04.12.2026, F9): „<Name> Profil“ klappt „Profil“ und „Abmelden“ auf – dasselbe
     Verhalten wie „Mehr“ (aufklapper). Wandert es nach „Mehr“, stehen beide dort als eigene Einträge, kein Menü im Menü. */
  (function kopfleiste() {
    const kopf = document.querySelector("header.bauchbinde");
    const nav = kopf && kopf.querySelector("nav.nav");
    const mehr = nav && nav.querySelector(".nav-mehr");
    if (!mehr) return;
    const knopf = mehr.querySelector(".nav-mehr-knopf");
    const liste = mehr.querySelector(".nav-mehr-liste");
    const profil = nav.querySelector(".nav-profil");
    const profilKnopf = profil && profil.querySelector(".nav-profil-knopf");
    const profilListe = profil && profil.querySelector(".nav-profil-liste");
    const profilEintraege = profilListe ? Array.from(profilListe.children) : [];
    const punkte = Array.from(nav.children).filter((el) => el !== mehr);
    const aktiv = (p) => p.classList.contains("active") || Boolean(p.querySelector(".nav-profil-knopf.active"));
    // Ohne Spielraum: Schon ein überstehendes Pixel (gerundete Breiten) schickt den hintersten Punkt ins Menü – sonst
    // lief er bei 375 px 1 px über den Rand (Browserprüfung der Umbenennung, B2). Den Abstand zum Fensterrand hält
    // der rechte Rand der Bauchbinde (app.css, mindestens 8 px).
    const zuBreit = () => nav.scrollWidth > nav.clientWidth;

    /* Ein Aufklapper der Kopfleiste (Disclosure: Knopf mit aria-expanded, Liste darunter): Klick auf den Knopf öffnet und
       schließt; ein Klick daneben (schon beim Aufsetzen – ein Wisch oder Zug auf der Karte erzeugt kein „click“, und die
       Liste stand dann weiter über der Seite), Rollen der Seite, Tab hinaus, die Wahl eines Eintrags (Abmelden, Profil – der
       Seitenwechsel lässt die Liste sonst stehen) und Esc schließen; Esc gibt den Fokus an den Knopf zurück und ist damit
       verbraucht (eine Übung fragt dann nicht nach dem Unterbrechen). Zurück-Taste/-Geste schließt, statt die Seite zu
       verlassen (Gerätetest 01.11.2026, B5) – derselbe Verlaufseintrag wie bei Dialogen und Schubladen (S.overlayVerlauf).
       Die Liste hängt an der Bauchbinde (app.css), ausrichten() setzt sie unter den Knopf.
       UI/UX-Audit 11.12.2026: Ein Link im Menü öffnet seine Seite erst, wenn der Verlaufseintrag des Menüs heraus ist
       (SN-02 – sonst brauchte Zurück danach zwei Schritte); derselbe Klick wird dafür nach dem Schritt zurück noch einmal
       ausgelöst, damit Ziel, Referer-Regel und Übung (einfuehrung.js) gelten wie bei einem gewöhnlichen Klick. ↓/↑ auf
       dem Knopf öffnen und setzen den Fokus auf den ersten bzw. letzten Eintrag, in der Liste wandern ↓/↑, Pos1/Ende
       (SN-03 – vorher schloss ↓ das Menü und rollte die Seite). */
    function aufklapper(huelle, k, l, ausrichten) {
      let verlauf = null;
      const zu = () => {
        l.hidden = true;
        k.setAttribute("aria-expanded", "false");
        if (verlauf) { const v = verlauf; verlauf = null; v.zu(); }
      };
      k.addEventListener("click", () => {
        if (!l.hidden) { zu(); return; }
        l.hidden = false;
        k.setAttribute("aria-expanded", "true");
        if (ausrichten) ausrichten();
        const v = overlayVerlauf(() => {
          if (verlauf === v) verlauf = null;
          l.hidden = true;
          k.setAttribute("aria-expanded", "false");
          return true;
        });
        verlauf = v;
      });
      document.addEventListener("click", (e) => { if (!l.hidden && !huelle.contains(e.target)) zu(); });
      const nochmal = new WeakSet();
      l.addEventListener("click", (e) => {
        const a = e.target.closest("a[href]");
        if (a && nochmal.has(a)) { nochmal.delete(a); return; }
        if (a && verlauf && !e.defaultPrevented && e.button === 0 && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey
            && (!a.target || a.target === "_self") && !a.hasAttribute("download")) {
          e.preventDefault();
          zu();
          nachVerlauf(() => { nochmal.add(a); a.click(); });
          return;
        }
        if (e.target.closest("a, button")) zu();
      });
      const eintraege = () => [...l.querySelectorAll("a[href], button:not([disabled])")].filter((x) => x.getClientRects().length);
      huelle.addEventListener("keydown", (e) => {
        if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(e.key) || e.altKey || e.ctrlKey || e.metaKey) return;
        const amKnopf = document.activeElement === k;
        if (!amKnopf && !l.contains(document.activeElement)) return;
        if (amKnopf && (e.key === "Home" || e.key === "End")) return;
        e.preventDefault();
        if (l.hidden) k.click();
        const liste = eintraege();
        if (!liste.length) return;
        const at = liste.indexOf(document.activeElement);
        const ziel = amKnopf ? (e.key === "ArrowUp" ? liste.length - 1 : 0) : { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: liste.length - 1 }[e.key];
        liste[(ziel + liste.length) % liste.length].focus();
      });
      window.addEventListener("pagehide", () => { if (!l.hidden) zu(); });
      document.addEventListener("pointerdown", (e) => { if (!l.hidden && !huelle.contains(e.target)) zu(); }, true);
      window.addEventListener("scroll", () => { if (!l.hidden) zu(); }, { passive: true });
      huelle.addEventListener("focusout", (e) => { if (e.relatedTarget && !huelle.contains(e.relatedTarget)) zu(); });
      document.addEventListener("keydown", (e) => {
        if (e.key !== "Escape" || l.hidden) return;
        zu();
        e.preventDefault();
        if (huelle.contains(document.activeElement)) k.focus();
      });
      return zu;
    }
    const mehrZu = aufklapper(mehr, knopf, liste, null);
    // Das Profilmenü steht rechtsbündig unter seinem Knopf – rechts neben ihm kann „Mehr“ stehen (auf /profil bleibt der
    // aktive Punkt in der Leiste) –, höchstens bis 6 px an den linken Fensterrand.
    const profilZu = profil ? aufklapper(profil, profilKnopf, profilListe, () => {
      const k = kopf.getBoundingClientRect();
      const b = profilKnopf.getBoundingClientRect();
      const rechts = Math.min(k.right - b.right, k.width - profilListe.offsetWidth - 6);
      profilListe.style.right = `${Math.max(6, Math.round(rechts))}px`;
    }) : () => {};

    // Ein Strich trennt im „Mehr“ die Module von „Profil“ und „Abmelden“, sobald beide dort stehen (SN-13).
    const trenner = document.createElement("hr");
    trenner.className = "menue-trenner";
    let breite = -1;
    function anordnen() {
      mehrZu();
      profilZu();
      trenner.remove();
      punkte.forEach((p) => nav.insertBefore(p, mehr));
      if (profil) { profilEintraege.forEach((e) => profilListe.appendChild(e)); profil.hidden = false; }
      kopf.classList.remove("nav-eng", "nav-enger");
      mehr.hidden = true;
      nav.scrollLeft = 0;
      if (!zuBreit()) return;
      kopf.classList.add("nav-eng");                 // ohne den eigenen Namen
      if (!zuBreit()) return;
      kopf.classList.add("nav-enger");               // ohne den Schriftzug neben dem Zeichen
      if (!zuBreit()) return;
      mehr.hidden = false;
      for (let i = punkte.length - 1; i >= 0 && zuBreit(); i--) {
        const p = punkte[i];
        if (aktiv(p)) continue;
        if (p === profil) { liste.prepend(...profilEintraege); profil.hidden = true; }
        else liste.prepend(p);
      }
      const erster = profilEintraege[0];
      if (erster && erster.parentElement === liste && erster.previousElementSibling) liste.insertBefore(trenner, erster);
    }
    // Nur die Breite zählt: Die Höhe ändert sich am Telefon schon beim Rollen (Adressleiste) und mit der Tastatur.
    const pruefen = () => { const b = kopf.clientWidth; if (b !== breite) { breite = b; anordnen(); } };
    if (window.ResizeObserver) new ResizeObserver(pruefen).observe(kopf);
    else window.addEventListener("resize", pruefen);
    pruefen();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(anordnen);
  })();

  /* --- „Zum Inhalt“ und klebende Leisten (UI/UX-Audit 11.12.2026, S2) ----------------------------------------------
     Sprungziel (SN-10): Steht vor dem Hauptinhalt eine Seitenleiste (Seitenbaum der Strömipedia, Ordner der
     Materialablage), kommt das Ziel von „Zum Inhalt“ an den Anfang von <main> – vorher führten danach noch 48 bzw. 41
     Tabs durch die Leiste bis zum Artikel. Ohne Skript bleibt es hinter der Kopfleiste.
     --kleb-oben (app.css: Kopfleiste + klebende Leiste des Moduls) ist der Platz, den oben Klebendes belegt; html hält ihn
     mit scroll-padding-top frei (SN-04: „Zum Inhalt“ und jedes Sprung- oder Fokusziel landeten sonst unter der
     Kopfleiste). Die Kopfleiste steckt in --topbar (0 bei wenig Höhe und offener Tastatur, dann rollt sie mit). Eine
     klebende Leiste eines Moduls trägt data-kleb-oben: Ihre Höhe kommt hier gemessen als --kleb-leiste dazu, solange sie
     zu sehen ist und klebt. */
  (function sprungziel() {
    const ziel = document.getElementById("inhalt");
    const main = document.querySelector("main");
    if (!ziel || !main || main.contains(ziel)) return;
    for (let x = main.previousElementSibling; x; x = x.previousElementSibling) {
      if (x.matches("aside")) { main.prepend(ziel); return; }
    }
  })();
  const klebBeobachter = window.ResizeObserver ? new ResizeObserver(() => klebMessen()) : null;
  const klebGesehen = new WeakSet();
  function klebMessen() {
    let h = 0;
    document.querySelectorAll("[data-kleb-oben]").forEach((el) => {
      if (klebBeobachter && !klebGesehen.has(el)) { klebGesehen.add(el); klebBeobachter.observe(el); }
      const st = getComputedStyle(el);
      if ((st.position === "sticky" || st.position === "fixed") && el.getClientRects().length) h += el.getBoundingClientRect().height;
    });
    const wert = `${Math.ceil(h)}px`;
    if (document.documentElement.style.getPropertyValue("--kleb-leiste") !== wert) document.documentElement.style.setProperty("--kleb-leiste", wert);
  }
  klebMessen();
  window.addEventListener("resize", klebMessen);

  /* Sichtbarer Ausschnitt: Auf dem iPhone nimmt die Tastatur die halbe Höhe, aber 100dvh weiß davon
     nichts. Ein Dialog blieb deshalb bildschirmhoch, sein Inhalt hatte nichts zu rollen, und iOS
     schob stattdessen den ganzen Ausschnitt hin und her – „Scrollen geht nicht mehr“. Die beiden
     Variablen tragen Höhe und Versatz des tatsächlich sichtbaren Bereichs, die Klasse „tastatur“
     sagt, dass er deutlich kleiner ist als das Fenster; app.css begrenzt offene Dialoge damit.
     Android (interactive-widget=resizes-content) verkleinert das Fenster selbst; die Tastatur erkennt man dort daran,
     dass das Fenster bei gleicher Breite deutlich niedriger wird, während ein Eingabefeld den Fokus hat (Gerätetest
     01.11.2026, Q1 – vorher bekam Android die Klasse nie). Mit ihr klebt die Kopfleiste nicht mehr (app.css), und das
     Feld mit dem Fokus wird in die Mitte des Rests geholt – auch außerhalb von Dialogen (Anmelden quer: 73 px blieben,
     die Kopfleiste belegte 52 davon, das Feld lag darunter). Text im Editor der Strömipedia (contenteditable) zieht
     der Editor selbst nach; hier nur in Dialogen. */
  const istEingabe = (el) => Boolean(el && (el.isContentEditable || el.tagName === "TEXTAREA" || el.tagName === "SELECT"
    || (el.tagName === "INPUT" && !/^(checkbox|radio|button|submit|reset|file|range|color|image|hidden)$/.test(el.type))));
  function feldNachziehen(ae, immer) {
    if (!istEingabe(ae) || !ae.getBoundingClientRect) return;
    if (ae.isContentEditable && !(ae.closest && ae.closest("dialog[open]"))) return;
    const vv = window.visualViewport;
    const hoehe = vv ? vv.height : window.innerHeight;
    const r = ae.getBoundingClientRect();
    if (!immer && r.top >= 0 && r.bottom <= hoehe) return;              // steht schon ganz im Bild
    try { ae.scrollIntoView({ block: r.height < hoehe ? "center" : "nearest", inline: "nearest" }); } catch (e) { /* egal */ }
  }
  (function sichtbarerAusschnitt() {
    const vv = window.visualViewport;
    if (!vv) return;
    const root = document.documentElement;
    const grob = window.matchMedia("(pointer: coarse)");
    let tick = null, warTastatur = false;
    let breite = window.innerWidth, volleHoehe = window.innerHeight;   // Fensterhöhe ohne Tastatur bei dieser Breite
    const setzen = () => {
      tick = null;
      root.style.setProperty("--vv-h", Math.round(vv.height) + "px");
      root.style.setProperty("--vv-top", Math.round(vv.offsetTop) + "px");
      const ae = document.activeElement;
      // Gedreht oder Fenster neu: Die volle Höhe gilt ab jetzt neu; sonst die größte bei dieser Breite.
      if (window.innerWidth !== breite) { breite = window.innerWidth; volleHoehe = window.innerHeight; }
      else volleHoehe = Math.max(volleHoehe, window.innerHeight);
      const android = grob.matches && istEingabe(ae) && window.innerHeight < volleHoehe - 150;
      // Beim Hineinzoomen schrumpft der Ausschnitt ebenfalls – das ist keine Tastatur.
      const tastatur = vv.scale <= 1.01 && (vv.height < window.innerHeight - 100 || android);
      root.classList.toggle("tastatur", tastatur);
      // Gerade aufgegangen: Das Feld mit dem Fokus in den nun kleineren Ausschnitt holen – iOS hat es
      // vorher nur im großen Ausschnitt sichtbar gemacht, Android rechnete die klebende Kopfleiste nicht ein.
      if (tastatur && !warTastatur) feldNachziehen(ae, true);
      warTastatur = tastatur;
    };
    const planen = () => { if (tick == null) tick = requestAnimationFrame(setzen); };
    vv.addEventListener("resize", planen);
    vv.addEventListener("scroll", planen);
    window.addEventListener("resize", planen);
    // Bei offener Tastatur von Feld zu Feld („Weiter“): Liegt das neue Feld nicht ganz im Bild, kommt es in die Mitte.
    document.addEventListener("focusin", (e) => {
      if (root.classList.contains("tastatur")) requestAnimationFrame(() => { if (document.activeElement === e.target) feldNachziehen(e.target, false); });
    });
    setzen();
  })();

  /* --- „/“ springt in die Suche der Seite (Plan Phase 5d, Critique F61) ---------------------------------------------
     Nummernsuche der Materialablage, Suche der Strömipedia, Katalog, Alben der Ankerplätze, Lehrgänge, Nutzer der
     Leitstelle: das erste sichtbare Suchfeld der Seite, eins in einer Suchzeile (role="search") zuerst. Nicht in Feldern
     und im Editor (dort tippt man „/“ bzw. öffnet die „/“-Befehle), nicht mit Strg, Alt oder Meta und nicht bei offenem
     Dialog; ohne sichtbares Suchfeld (am Telefon hinter einer Schublade) bleibt die Taste ohne Wirkung. */
  function suchfeldDerSeite() {
    if (document.querySelector("dialog[open]")) return null;
    const sichtbar = (f) => f.getClientRects().length && !f.disabled && !f.closest("[inert], [hidden], dialog")
      && getComputedStyle(f).visibility !== "hidden";
    const felder = [...document.querySelectorAll('input[type="search"]')].filter(sichtbar);
    return felder.find((f) => f.closest("[role=search]")) || felder[0] || null;
  }
  document.addEventListener("keydown", (e) => {
    if (e.key !== "/" || e.ctrlKey || e.altKey || e.metaKey || e.defaultPrevented || e.isComposing) return;
    const ziel = e.target;
    if (istEingabe(ziel) || (ziel && ziel.closest && ziel.closest("[contenteditable]:not([contenteditable=false])"))) return;
    const feld = suchfeldDerSeite();
    if (!feld) return;
    e.preventDefault();
    feld.focus();
    feld.select();
  });
  /* Der Hinweis dazu (Neubewertung 07.12.2026, F25 – die Taste stand nirgends): Am Rechner trägt das Feld, in das „/“
     springt, den Hinweis im title (Maus) und aria-keyshortcuts (Vorlesehilfe) – gesetzt, sobald die Maus darüberfährt
     oder der Fokus hineinkommt, denn die meisten Suchfelder zeichnet erst das Skript ihrer Seite. Ein vorhandener title
     bleibt davor stehen. Am Finger gibt es die Taste nicht. */
  const kuerzelHinweis = (e) => {
    const f = e.target;
    if (!f || !f.matches || !f.matches('input[type="search"]') || f.hasAttribute("aria-keyshortcuts")) return;
    if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches || f !== suchfeldDerSeite()) return;
    f.setAttribute("aria-keyshortcuts", "/");
    const titel = f.getAttribute("title");
    f.title = `${titel ? titel + " – " : ""}Taste „/“ springt in dieses Feld`;
  };
  document.addEventListener("pointerover", kuerzelHinweis);
  document.addEventListener("focusin", kuerzelHinweis);

  /* --- Platzhalter in der Kurzform (UI/UX-Audit 11.12.2026, S6) ---------------------------------------------------
     Lange Platzhalter endeten auf schmalen Feldern abgeschnitten („Name, E-Mail oder Gliederur“, „Strömipedia dur“) –
     zehn Felder in sechs Modulen; nur die Startseite und die Materialablage hatten eine Kurzform, jede für sich. Jetzt
     eine für alle: Ein Feld mit data-kurz (kürzere Fassungen, mit „|“ getrennt, die längere zuerst; data-platzhalter-kurz
     gilt gleich) zeigt die längste Fassung, die in seine Breite passt – gemessen in der Schrift des Felds, sobald es
     sichtbar wird und wenn sich seine Breite ändert (auch in Dialogen und später gezeichneten Ansichten). Auf breiten
     Feldern bleibt der volle Text („Album suchen: Name oder Ort“, README). Den vollen Text tragen aria-label bzw. title.
     Auswahllisten: Optionen mit data-kurz zeigen alle ihre Kurzform, sobald die gewählte nicht mehr ins Feld passt
     („1–2x“ statt „1–2x seit der letzten Prüfung“ unter der Beschriftung, die es schon sagt). */
  const KURZ_FELD = "input[data-kurz], input[data-platzhalter-kurz], textarea[data-kurz]";
  const kurzMesser = document.createElement("canvas").getContext("2d");
  function platzhalterAnpassen(f) {
    if (!kurzMesser || !f.isConnected || !f.getClientRects().length) return;
    const st = getComputedStyle(f);
    kurzMesser.font = `${st.fontStyle} ${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
    const pfeil = f.tagName === "SELECT" && st.appearance !== "none" ? 24 : 0;
    const platz = f.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight) - pfeil;
    const passt = (t) => kurzMesser.measureText(t).width <= platz;
    if (f.tagName === "SELECT") {
      const opts = [...f.options].filter((o) => o.dataset.kurz);
      opts.forEach((o) => { if (o.dataset.lang === undefined) o.dataset.lang = o.textContent; });
      const g = f.selectedOptions[0];
      const lang = g ? (g.dataset.lang !== undefined ? g.dataset.lang : g.textContent) : "";
      const kurz = !passt(lang);
      opts.forEach((o) => { const t = kurz ? o.dataset.kurz : o.dataset.lang; if (o.textContent !== t) o.textContent = t; });
      return;
    }
    if (f.dataset.lang === undefined) f.dataset.lang = f.placeholder;
    const fassungen = [f.dataset.lang, ...String(f.dataset.kurz || f.dataset.platzhalterKurz || "").split("|").filter(Boolean)];
    const text = fassungen.find(passt) || fassungen[fassungen.length - 1];
    if (f.placeholder !== text) f.placeholder = text;
  }
  const kurzGesehen = new WeakSet();
  const kurzBeobachter = window.ResizeObserver ? new ResizeObserver((liste) => liste.forEach((e) => platzhalterAnpassen(e.target))) : null;
  let kurzTakt = 0;
  function platzhalterSuchen() {
    kurzTakt = 0;
    const felder = [...document.querySelectorAll(KURZ_FELD)];
    document.querySelectorAll("option[data-kurz]").forEach((o) => { const sel = o.closest("select"); if (sel && !felder.includes(sel)) felder.push(sel); });
    felder.forEach((f) => {
      if (kurzGesehen.has(f)) return;
      kurzGesehen.add(f);
      if (f.tagName === "SELECT") f.addEventListener("change", () => platzhalterAnpassen(f));
      if (kurzBeobachter) kurzBeobachter.observe(f); else platzhalterAnpassen(f);
    });
  }
  platzhalterSuchen();
  if (window.MutationObserver) {
    new MutationObserver(() => { if (!kurzTakt) kurzTakt = requestAnimationFrame(() => { platzhalterSuchen(); klebMessen(); }); })
      .observe(document.documentElement, { childList: true, subtree: true });
  }
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(() => document.querySelectorAll(`${KURZ_FELD}, select`).forEach((f) => { if (kurzGesehen.has(f)) platzhalterAnpassen(f); }));
  }

  /* --- Menüs: ein Baustein für alle Module (UI/UX vor dem Merge, A3/D1) --------------------------------------------
     Vorher gab es drei Bauarten mit je eigener Logik (details.mat-menue der Materialablage, details.zeilenmenue der
     Leitstelle und Riegenkarten, die schwebenden Menüs der Strömipedia). Jetzt eine: S.menue() zeichnet
       <details class="menue"><summary class="btn secondary small" aria-haspopup="menu">Mehr</summary>
         <div class="menue-liste" role="menu"> Einträge: <a role="menuitem"> oder <button role="menuitem"> </div></details>
     und das Verhalten hier gilt für jedes details.menue und jedes schwebende Menü (S.menueSchwebend): Nur eins ist
     offen; ein Klick daneben oder auf einen Eintrag schließt, ebenso Esc (Fokus zurück auf den Menüknopf – in einem
     Dialog schließt Esc nur das Menü) und Tab hinaus (focusout); ↑/↓, Pos1/Ende wandern durch die Einträge, ↓ auf dem
     Menüknopf öffnet. Mit der Tastatur geöffnet, steht der Fokus gleich auf dem ersten Eintrag. Die Liste bleibt im
     Bild: waagerecht rückt sie ein (auf einem Doppelbildschirm in die eigene Hälfte), senkrecht öffnet sie nach oben,
     wenn unten der Platz fehlt, sonst rollt sie in sich. Das Aussehen kommt von der Klasse „menue“ (app.css); bis zur
     Zusammenführung tragen die Menüs zusätzlich ihre bisherige Klasse (art: "mat-menue" bzw. "zeilenmenue").
     Bleibt nur EIN Eintrag, zeichnet S.menue einen grauen Knopf statt eines Menüs (Nutzer 27.10.2026). */
  const MENUE_EINTRAG = "a[href], button:not([disabled])";
  const menueOffen = () => [...document.querySelectorAll("details.menue[open], .menue-schwebend")];
  const menueListe = (m) => (m.matches(".menue-schwebend") ? m : m.querySelector(":scope > .menue-liste"));
  const menueEintraege = (m) => {
    const l = menueListe(m);
    return l ? [...l.querySelectorAll(MENUE_EINTRAG)].filter((x) => x.getClientRects().length) : [];
  };
  const menueSchwebendZu = new WeakMap();      // schwebendes Menü → schließen(fokusZurueck)
  function menueZu(m, fokus) {
    if (m.matches(".menue-schwebend")) { const zu = menueSchwebendZu.get(m); if (zu) zu(fokus); return; }
    m.open = false;
    if (fokus) m.querySelector("summary").focus();
  }
  // Die Grenzen des Bilds: das Fenster unter der Kopfleiste – auf einem Doppelbildschirm die Hälfte, in der der Knopf steht.
  // Steht das Menü in einem Rahmen, der seinen Inhalt abschneidet (overflow – die Nutzertabelle der Leitstelle rollt
  // zwischen 760 und 1 100 px Inhalt seitwärts, Gerätetest Teil X), gelten auch dessen Ränder: Die Liste öffnet dann
  // nach oben oder rollt in sich, statt am Rahmen abgeschnitten zu werden. Steht unten die Leiste der Einführung (Angebot
  // oder Sprechblase, html.fuehrung-leiste), endet das Bild über ihr: Ein langes Menü lief sonst darunter, die unteren
  // Einträge waren nicht zu tippen – jetzt rollt es in sich, und der Satz der Leiste bleibt lesbar (zweite Folgerunde zu
  // Phase 6).
  function menueRahmen(knopf, el) {
    let links = 0;
    let rechts = document.documentElement.clientWidth;
    const haelften = window.viewport && window.viewport.segments;
    if (haelften && haelften.length > 1) {
      const h = Array.from(haelften).find((x) => knopf.left >= x.x - 1 && knopf.left < x.x + x.width);
      if (h) { links = h.x; rechts = Math.min(rechts, h.x + h.width); }
    }
    const kopf = document.querySelector("header.bauchbinde");
    let oben = Math.max(0, kopf ? kopf.getBoundingClientRect().bottom : 0);
    let unten = window.visualViewport ? window.visualViewport.height : window.innerHeight;
    const wurzel = document.documentElement;
    if (wurzel.classList.contains("fuehrung-leiste")) {
      unten -= parseFloat(getComputedStyle(wurzel).getPropertyValue("--fuehrung-hoehe")) || 0;
    }
    for (let e = el && el.parentElement; e && e !== document.body; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.overflowX === "visible" && cs.overflowY === "visible") continue;
      const b = e.getBoundingClientRect();
      links = Math.max(links, b.left); rechts = Math.min(rechts, b.right);
      oben = Math.max(oben, b.top); unten = Math.min(unten, b.bottom);
      break;
    }
    return { links: links + 8, rechts: rechts - 8, oben: oben + 8, unten: unten - 8 };
  }
  function menueAusrichten(m) {
    const liste = menueListe(m);
    if (!liste) return;
    liste.style.left = ""; liste.style.right = ""; liste.style.top = ""; liste.style.bottom = "";
    liste.style.maxHeight = ""; liste.style.overflowY = "";
    const knopf = m.getBoundingClientRect();
    const r = menueRahmen(knopf, m);
    const breite = liste.offsetWidth;
    const links = Math.max(r.links, Math.min(knopf.right - breite, r.rechts - breite));
    liste.style.right = "auto";
    liste.style.left = `${Math.round(links - knopf.left)}px`;
    const hoehe = liste.offsetHeight;
    const unten = r.unten - knopf.bottom - 6;
    const oben = knopf.top - r.oben - 6;
    if (hoehe <= unten) return;
    if (hoehe <= oben || oben > unten) { liste.style.top = "auto"; liste.style.bottom = "calc(100% + 6px)"; }
    if (hoehe > Math.max(oben, unten)) { liste.style.maxHeight = `${Math.max(120, Math.floor(Math.max(oben, unten)))}px`; liste.style.overflowY = "auto"; }
  }
  function menueRollen(m) {
    const liste = menueListe(m);
    if (!liste) return;
    liste.setAttribute("role", "menu");
    liste.querySelectorAll(MENUE_EINTRAG).forEach((x) => x.setAttribute("role", "menuitem"));
  }
  /* Zurück schließt ein offenes Menü wie Esc (Gerätetest 01.11.2026, B5): Jedes Menü bekommt beim Öffnen einen
     Verlaufseintrag (S.overlayVerlauf) und gibt ihn beim Schließen auf anderem Weg wieder ab. Ein Menü, das mit seiner
     Ansicht verschwindet (neu gezeichnet, ohne „toggle“), gibt ihn beim nächsten Klick ab. */
  const menueVerlauf = new Map();            // offenes Menü → Verlaufseintrag
  function menueVerlaufAn(m) {
    if (menueVerlauf.has(m)) return;
    menueVerlauf.set(m, overlayVerlauf(() => { menueVerlauf.delete(m); menueZu(m, false); return true; }));
  }
  function menueVerlaufAus(m) {
    const h = menueVerlauf.get(m);
    if (!h) return;
    menueVerlauf.delete(m);
    h.zu();
  }
  const menueVerlaufPruefen = () => menueVerlauf.forEach((h, m) => {
    if (!m.isConnected || (m instanceof HTMLDetailsElement && !m.open)) menueVerlaufAus(m);
  });
  let menueTaste = null;                     // der Menüknopf, der gerade per Tastatur geöffnet wird
  document.addEventListener("toggle", (e) => {
    const m = e.target;
    if (!(m instanceof HTMLDetailsElement) || !m.classList.contains("menue")) return;
    if (!m.open) { menueVerlaufAus(m); return; }
    menueVerlaufAn(m);
    menueOffen().forEach((x) => { if (x !== m && !x.contains(m)) menueZu(x, false); });
    menueRollen(m);
    menueAusrichten(m);
    if (menueTaste === m) { menueTaste = null; const erste = menueEintraege(m)[0]; if (erste) erste.focus(); }
  }, true);
  document.addEventListener("click", (e) => {
    menueOffen().forEach((m) => {
      // (Der Klick, der ein schwebendes Menü eben geöffnet hat, kommt danach hier an – an seinem Knopf bleibt es offen.)
      const daneben = !m.contains(e.target) && !(m.menueAnker && m.menueAnker.contains(e.target));
      if (daneben || e.target.closest(".menue-liste a, .menue-liste button, .menue-schwebend a, .menue-schwebend button")) menueZu(m, false);
    });
    setTimeout(menueVerlaufPruefen, 0);
  });
  // Beim Verlassen der Seite zu – aus dem bfcache zurück stand das Menü sonst offen da.
  window.addEventListener("pagehide", () => menueOffen().forEach((m) => menueZu(m, false)));
  // Schwebende Menüs schließen schon beim Aufsetzen daneben; ein Tipp auf ihren Knopf schließt nur (öffnet nicht neu).
  document.addEventListener("pointerdown", (e) => {
    document.querySelectorAll(".menue-schwebend").forEach((m) => {
      if (m.contains(e.target)) return;
      const anker = m.menueAnker;
      if (anker && anker.contains(e.target)) anker.menueGeradeZu = Date.now();
      menueZu(m, false);
    });
  }, true);
  document.addEventListener("focusout", (e) => {
    const m = e.target.closest && e.target.closest("details.menue[open], .menue-schwebend");
    if (m && e.relatedTarget && !m.contains(e.relatedTarget)) menueZu(m, false);
  });
  document.addEventListener("keydown", (e) => {
    const ae = document.activeElement;
    const knopf = ae && ae.matches && ae.matches("details.menue > summary") ? ae : null;
    if (knopf && (e.key === "Enter" || e.key === " ")) { menueTaste = knopf.parentElement; return; }
    if (knopf && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
      e.preventDefault();
      const m = knopf.parentElement;
      if (!m.open) { menueTaste = null; m.open = true; }
      const liste = menueEintraege(m);
      if (liste.length) liste[e.key === "ArrowDown" ? 0 : liste.length - 1].focus();
      return;
    }
    const offen = menueOffen();
    if (!offen.length) return;
    if (e.key === "Escape") {
      const m = offen.find((x) => x.contains(ae)) || offen.find((x) => x.menueAnker && x.menueAnker === ae) || offen[offen.length - 1];
      menueZu(m, true);
      e.preventDefault();
      if (m.closest("dialog") || (m.menueAnker && m.menueAnker.closest("dialog"))) e.stopPropagation();
      return;
    }
    const m = offen.find((x) => menueListe(x) && menueListe(x).contains(ae));
    if (!m) return;
    // Tab aus einem schwebenden Menü: zurück auf seinen Knopf, von dort geht Tab weiter.
    if (e.key === "Tab" && m.matches(".menue-schwebend")) { menueZu(m, true); return; }
    const liste = menueEintraege(m);
    const at = liste.indexOf(ae);
    const ziel = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: liste.length - 1 }[e.key];
    if (ziel === undefined) return;
    e.preventDefault();
    if (liste.length) liste[(ziel + liste.length) % liste.length].focus();
  });
  window.addEventListener("resize", () => document.querySelectorAll("details.menue[open]").forEach(menueAusrichten));

  /* Markup eines Menüs. opt: { text: Beschriftung des Knopfs (Vorgabe „Mehr“), klein: false für einen normal großen
     Knopf, art: bisherige Klasse ("mat-menue" | "zeilenmenue"), links: Einträge als <a> (Aussehen der Materialablage),
     eintraege: [{ text, satz?, href?, attrs? }] } – attrs ist fertiges Attribut-HTML (data-act …), satz eine kurze
     Erklärung unter dem Eintrag (höchstens eine Zeile am Telefon), href ein Ziel (sonst ein Knopf bzw. href="#").
     Leere Einträge (false, null) fallen weg; { trenner: true } zieht einen Strich vor die folgenden. Bleibt ein Eintrag,
     wird es ein Knopf mit dessen Text – außer mit alsMenue: true: Dann bleibt auch ein einzelner Eintrag im Menü, etwa
     „Löschen“ neben „Bearbeiten“ an jeder Prüfungsleistung (Maßnahmenplan F16, Nutzer 04.12.2026). */
  function menue(opt) {
    const roh = (opt.eintraege || []).filter(Boolean);
    // Ein Strich nur zwischen Einträgen (fällt am Anfang, am Ende und doppelt weg).
    const alle = roh.filter((x, i) => !x.trenner || (roh.slice(0, i).some((y) => !y.trenner) && roh.slice(i + 1).some((y) => !y.trenner)
      && !(roh[i + 1] && roh[i + 1].trenner)));
    const eintraege = alle.filter((x) => !x.trenner);
    if (!eintraege.length) return "";
    const klein = opt.klein === false ? "" : " small";
    const attrs = (x) => (x.attrs ? ` ${x.attrs}` : "");
    if (eintraege.length === 1 && !opt.alsMenue) {
      const x = eintraege[0];
      return x.href ? `<a class="btn secondary${klein}" href="${esc(x.href)}"${attrs(x)}>${esc(x.text)}</a>`
        : `<button type="button" class="btn secondary${klein}"${attrs(x)}>${esc(x.text)}</button>`;
    }
    const art = opt.art ? ` ${opt.art}` : "";
    const eintrag = (x) => {
      if (x.trenner) return `<hr class="menue-trenner${opt.art ? ` ${opt.art}-trenner` : ""}">`;
      const inhalt = opt.links ? `<strong>${esc(x.text)}</strong>${x.satz ? `<span>${esc(x.satz)}</span>` : ""}` : esc(x.text);
      return x.href || opt.links ? `<a href="${esc(x.href || "#")}" role="menuitem"${attrs(x)}>${inhalt}</a>`
        : `<button type="button" role="menuitem"${attrs(x)}>${inhalt}</button>`;
    };
    // symbol: ein gezeichnetes Zeichen statt des Worts (etwa „mehr“ an Tabellenzeilen) – opt.text ist dann der Name.
    const knopf = opt.symbol ? ` aria-label="${esc(opt.text || "Mehr")}" title="${esc(opt.text || "Mehr")}">${symbol(opt.symbol)}` : `>${esc(opt.text || "Mehr")}`;
    return `<details class="menue${art}"><summary class="btn secondary${klein}" aria-haspopup="menu"${knopf}</summary>`
      + `<div class="menue-liste${opt.art ? ` ${opt.art}-liste` : ""}" role="menu">${alle.map(eintrag).join("")}</div></details>`;
  }

  /* Ein schwebendes Menü an einem Knopf (Strömipedia: „⋯“ am Seitenbaum, an der Baumzeile, im Seitenkopf): box ist ein
     fertiges Element mit Knöpfen; es kommt ans Ende der Seite (sonst schnitte die rollende Seitenleiste es ab), steht
     unter dem Knopf und im Bild, bekommt den Fokus auf den ersten Eintrag und dasselbe Verhalten wie jedes Menü.
     Zurück kommt schliessen(fokusZurueck). */
  function menueSchwebend(anker, box) {
    if (anker.menueGeradeZu && Date.now() - anker.menueGeradeZu < 800) { anker.menueGeradeZu = 0; return () => {}; }
    box.classList.add("menue", "menue-schwebend");
    box.menueAnker = anker;
    document.body.appendChild(box);
    menueOffen().forEach((x) => { if (x !== box) menueZu(x, false); });
    menueRollen(box);
    const a = anker.getBoundingClientRect();
    const r = menueRahmen(a);
    box.style.left = `${Math.max(r.links, Math.min(r.rechts - box.offsetWidth, a.left))}px`;
    // Unter dem Knopf, wenn es dort passt, sonst darüber; passt es nirgends (Telefon quer), dort, wo mehr Platz ist,
    // und die Liste rollt in sich.
    const unten = r.unten - a.bottom - 4;
    const oben = a.top - r.oben - 4;
    const hoehe = box.offsetHeight;
    const hoch = hoehe > unten && oben > unten;
    if (hoehe > Math.max(unten, oben)) { box.style.maxHeight = `${Math.max(120, Math.floor(Math.max(unten, oben)))}px`; box.style.overflowY = "auto"; }
    box.style.top = `${window.scrollY + (hoch ? Math.max(r.oben, a.top - 4 - box.offsetHeight) : a.bottom + 4)}px`;
    const schliessen = (fokus) => {
      menueVerlaufAus(box);
      if (!box.isConnected) return;
      box.remove();
      if (fokus !== false && anker && anker.focus) anker.focus();
    };
    menueSchwebendZu.set(box, schliessen);
    menueVerlaufAn(box);
    setTimeout(() => { const erste = menueEintraege(box)[0]; if (erste) erste.focus(); }, 0);
    return schliessen;
  }

  /* Info zu einem Begriff (designsprache „Info-Symbol „i““; seit 27.10.2026 app-weit, vorher infoKnopf in material.js):
     ein gekringeltes „i“ hinter dem Begriff statt eines Erklärsatzes darunter. Ein Knopf (aria-label „Info zu …“,
     aria-expanded, aria-describedby auf die Info); die Info (role="tooltip", darf Links enthalten – html ist fertiges
     HTML ohne Eingaben) erscheint beim Darüberfahren mit der Maus, bei Tastaturfokus und beim Antippen; Esc, ein Tipp
     daneben oder der Fokus woanders schließt. Aussehen in app.css (.info), dasselbe Markup erzeugt das Jinja-Makro
     „info“ (templates/_makros.html). */
  let infoZahl = 0;
  function info(thema, html) {
    const id = `info-${++infoZahl}`;
    return `<span class="info"><button type="button" class="info-knopf" aria-label="Info zu ${esc(thema)}" aria-expanded="false"
      aria-controls="${id}" aria-describedby="${id}"><svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true" focusable="false"><circle cx="10" cy="10" r="8.6"
      fill="none" stroke="currentColor" stroke-width="1.7"/><circle cx="10" cy="6.1" r="1.25" fill="currentColor"/><path d="M10 9v5.6" stroke="currentColor"
      stroke-width="2" stroke-linecap="round"/></svg></button><span class="info-text" role="tooltip" id="${id}" hidden>${html}</span></span>`;
  }

  /* Verhalten der Info-Symbole, einmal je Seite für alle (auch später gezeichnete): offen, solange die Maus über „i“
     oder Info steht, der Fokus darin ist oder sie angetippt wurde (fest – bis zum nächsten Tipp auf „i“, daneben oder
     Esc). Die Info steht unter dem „i“ und rückt ins Bild – in einem Dialog in dessen Inhalt, der sie sonst abschnitte. */
  const infoTeil = (w, sel) => (w ? w.querySelector(sel) : null);
  const infoOffen = (w) => { const t = infoTeil(w, ".info-text"); return Boolean(t && !t.hidden); };
  function infoZeigen(w, an, fest) {
    const k = infoTeil(w, ".info-knopf");
    const t = infoTeil(w, ".info-text");
    if (!k || !t) return;
    w.classList.toggle("fest", Boolean(an && (fest || w.classList.contains("fest"))));
    if (!an) w.classList.remove("fest");
    k.setAttribute("aria-expanded", String(an));
    t.hidden = !an;
    if (!an) return;
    const rahmen = w.closest("dialog .dlg-body, dialog");
    const r0 = rahmen ? rahmen.getBoundingClientRect() : null;
    const links = (r0 ? r0.left : 0) + 8;
    const rechts = (r0 ? r0.left + rahmen.clientWidth : document.documentElement.clientWidth) - 8;
    t.style.maxWidth = r0 ? `${Math.max(160, Math.min(320, Math.floor(rechts - links)))}px` : "";
    t.style.left = "0px";
    const r = t.getBoundingClientRect();
    const verschub = r.right > rechts ? rechts - r.right : 0;
    t.style.left = `${Math.round(Math.max(verschub, links - r.left))}px`;
    /* Unten kein Platz (Neubewertung 07.12.2026, B17): Ragt die Info unter den Fensterrand (bzw. den Rand des Dialogs),
       öffnet sie über dem „i“ – wie das Menü. Passt sie auf keiner Seite ganz, nimmt sie die mit mehr Platz und rollt
       in sich. Oben endet der Platz an der Kopfleiste, solange sie im Bild steht. */
    w.classList.remove("nach-oben");
    t.style.maxHeight = "";
    t.style.overflowY = "";
    const kopf = document.querySelector("header.bauchbinde");
    const oben = Math.max(r0 ? r0.top : 0, kopf ? kopf.getBoundingClientRect().bottom : 0) + 8;
    const unten = Math.min(r0 ? r0.bottom : Infinity, document.documentElement.clientHeight) - 8;
    const q = t.getBoundingClientRect();
    if (q.bottom <= unten) return;
    const platzOben = k.getBoundingClientRect().top - 6 - oben, platzUnten = unten - q.top;
    if (q.height <= platzOben || platzOben > platzUnten) w.classList.add("nach-oben");
    if (q.height > Math.max(platzOben, platzUnten)) {
      t.style.maxHeight = `${Math.max(120, Math.floor(Math.max(platzOben, platzUnten)))}px`;
      t.style.overflowY = "auto";
    }
  }
  const infoAlleZu = (ausser) => document.querySelectorAll(".info").forEach((w) => { if (w !== ausser && infoOffen(w)) infoZeigen(w, false); });
  document.addEventListener("click", (e) => {
    const k = e.target.closest && e.target.closest(".info-knopf");
    const w = e.target.closest && e.target.closest(".info");
    infoAlleZu(w);
    // Ein Tipp in die Info (nicht auf einen Link darin) wirkt nicht auf das, worin das „i“ steht – ein Haken in einem
    // <label> kippte sonst, ein <summary> klappte auf oder zu.
    if (!k && w && e.target.closest(".info-text") && !e.target.closest("a[href]")) e.preventDefault();
    if (!k || !w) return;
    e.preventDefault();
    // Mit der Maus ist die Info beim Klick schon offen (Darüberfahren): Der Klick hält sie fest, ein zweiter schließt.
    infoZeigen(w, !(infoOffen(w) && w.classList.contains("fest")), true);
  });
  document.addEventListener("pointerover", (e) => {
    if (e.pointerType !== "mouse") return;
    const w = e.target.closest && e.target.closest(".info");
    if (w && !infoOffen(w)) { infoAlleZu(w); infoZeigen(w, true); }
  });
  document.addEventListener("pointerout", (e) => {
    if (e.pointerType !== "mouse") return;
    const w = e.target.closest && e.target.closest(".info");
    if (!w || w.contains(e.relatedTarget) || w.classList.contains("fest") || w.contains(document.activeElement)) return;
    infoZeigen(w, false);
  });
  document.addEventListener("focusin", (e) => {
    const w = e.target.closest && e.target.closest(".info");
    infoAlleZu(w);
    // Nach Esc kommt der Fokus auf das „i“ zurück – ohne die Info gleich wieder zu öffnen.
    if (w && w.dataset.esc) { delete w.dataset.esc; return; }
    if (w && e.target.matches(".info-knopf:focus-visible")) infoZeigen(w, true);
  });
  document.addEventListener("focusout", (e) => {
    const w = e.target.closest && e.target.closest(".info");
    if (w && !w.contains(e.relatedTarget) && !w.classList.contains("fest") && !w.matches(":hover")) infoZeigen(w, false);
  });
  /* Esc schließt zuerst eine offene Info – und nur sie: Ein Dialog, in dem sie steht, bleibt offen (darum in der
     Erfassungsphase, vor den Esc-Regeln der Dialoge und Menüs). */
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const w = [...document.querySelectorAll(".info")].find(infoOffen);
    if (!w) return;
    infoZeigen(w, false);
    if (w.closest("dialog")) { e.preventDefault(); e.stopPropagation(); }
    const k = infoTeil(w, ".info-knopf");
    if (w.contains(document.activeElement) && document.activeElement !== k) {
      w.dataset.esc = "1";
      k.focus();
    }
  }, true);

  /* --- Fokus nach dem Neuzeichnen (UI/UX-Audit 11.12.2026, S9) -----------------------------------------------------
     Nach Speichern, Löschen, Anlegen oder einer Rückfrage zeichneten die Module ihre Ansicht per innerHTML neu – den
     Auslöser gab es danach nicht mehr, und der Fokus fiel auf BODY (L4-02 und sieben weitere Stellen in sechs Modulen):
     Tastatur und Vorlesehilfe fingen wieder oben an. Zwei Teile:
     fokusNachRender(schluessel, opt) – nach dem Neuzeichnen ausdrücklich: schluessel ist ein Element, ein Selektor oder
     eine Liste davon (das erste, das da und sichtbar ist, gewinnt); opt.bereich grenzt die Suche ein, opt.ersatz ist der
     Rückfall (Nachbarzeile, Überschrift). Eine Überschrift o. ä. ohne eigenen Tab-Stopp bekommt tabindex="-1". Am Finger
     ohne Rollen (die Seite bleibt stehen), mit Maus und Tastatur rollt der Browser es nur ins Bild, wenn nötig. Liefert das
     fokussierte Element oder null.
     Der Fokuswächter – die Regel „nie auf BODY“ für alle: Er merkt sich das Element mit dem Fokus (Kennung, data-*,
     Text, Vorfahren; beim Öffnen eines Dialogs auch den Auslöser davor). Verschwindet es, wird es unsichtbar oder
     schließt sein Dialog, und der Fokus liegt danach auf BODY, setzt er ihn auf das Gegenstück im neu Gezeichneten
     (gleiche Kennung bzw. gleiche data-*-Merkmale, sonst gleicher Text am gleichen Ort), sonst auf die nächste Überschrift
     des Bereichs, in dem es stand. Ein Tipp oder Klick daneben (der Fokus geht dann gewollt auf die Seite) beendet das
     Merken. Was ein Modul selbst fokussiert, bleibt unberührt – der Wächter greift nur, wenn der Fokus auf BODY liegt. */
  const grobZeiger = () => window.matchMedia("(pointer: coarse)").matches;
  // checkVisibility: auch der Inhalt eines zugeklappten details (Menüeintrag) hat noch Rechtecke, nimmt aber keinen Fokus.
  const fokussierbar = (el) => Boolean(el && el.nodeType === 1 && el !== document.body && el.isConnected
    && el.getClientRects().length && (!el.checkVisibility || el.checkVisibility({ visibilityProperty: true }))
    && !el.disabled && !el.closest("[inert], [hidden]") && getComputedStyle(el).visibility !== "hidden"
    && (!el.closest("dialog") || el.closest("dialog").open));
  // ohneRollen: der Wächter rollt nie (die Module halten ihren Rollstand selbst, P1); ausdrücklich nur am Finger nicht.
  function fokusSetzen(el, ohneRollen) {
    if (!el) return null;
    if (!el.matches(`${BEDIENELEMENT}, [tabindex]`)) el.tabIndex = -1;
    el.focus({ preventScroll: Boolean(ohneRollen) || grobZeiger() });
    return document.activeElement === el ? el : null;
  }
  function fokusNachRender(schluessel, opt = {}) {
    const bereich = opt.bereich || document;
    const kandidaten = [].concat(schluessel, opt.ersatz || []).filter(Boolean);
    for (const k of kandidaten) {
      const el = typeof k === "string" ? [...bereich.querySelectorAll(k)].find(fokussierbar) : (fokussierbar(k) ? k : null);
      if (el) { fokusMerk = null; return fokusSetzen(el); }
    }
    return null;
  }
  // Merkmale, an denen sich das Gegenstück erkennen lässt – ohne die Merker der Bausteine selbst.
  const MERK_OHNE = new Set(["data-fehler-weg", "data-esc", "data-lang", "data-stand", "data-probe"]);
  const textVon = (el) => (el.getAttribute("aria-label") || el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 80);
  function merkmale(el) {
    const daten = [...el.attributes].filter((a) => a.name.startsWith("data-") && !MERK_OHNE.has(a.name)).map((a) => [a.name, a.value]);
    return { tag: el.tagName.toLowerCase(), id: el.id, daten, name: el.getAttribute("name") || "", text: textVon(el) };
  }
  function gegenstueck(m, bereich) {
    if (m.id && !/^(feld|info|dlg-titel)-?\d*$/.test(m.id)) {
      const el = document.getElementById(m.id);
      if (fokussierbar(el) && bereich.contains(el)) return el;
    }
    const finde = (sel, auch = () => true) => [...bereich.querySelectorAll(sel)].find((el) => fokussierbar(el) && auch(el)) || null;
    if (m.daten.length) {
      const el = finde(m.tag + m.daten.map(([k, v]) => `[${k}="${CSS.escape(v)}"]`).join(""));
      if (el) return el;
    }
    if (m.name) { const el = finde(`${m.tag}[name="${CSS.escape(m.name)}"]`); if (el) return el; }
    return m.text && !m.daten.length ? finde(m.tag, (el) => textVon(el) === m.text) : null;
  }
  const UEBERSCHRIFT = "h1, h2, h3, [data-fokus-ersatz]";
  function ueberschriftIn(start) {
    for (let x = start; x && x !== document.documentElement; x = x.parentElement) {
      const h = x.matches(UEBERSCHRIFT) ? x : [...x.querySelectorAll(UEBERSCHRIFT)].find(fokussierbar);
      if (fokussierbar(h)) return h;
    }
    return null;
  }
  // Ein Eintrag in einem geschlossenen Menü: dessen Knopf („Mehr › Löschen“ → „Mehr“, AP-11).
  function menueKnopfVon(el) {
    if (!el || !el.closest) return null;
    const m = el.closest("details.menue");
    if (m) return m.querySelector(":scope > summary");
    const schwebend = el.closest(".menue-schwebend");
    if (schwebend) return schwebend.menueAnker || null;
    const kopf = el.closest(".nav-mehr, .nav-profil");
    return kopf ? kopf.querySelector(".nav-mehr-knopf, .nav-profil-knopf") : null;
  }
  let fokusMerk = null;
  function merken(el) {
    const vorfahren = [];
    for (let x = el.parentElement; x && x !== document.body; x = x.parentElement) vorfahren.push(x);
    const dlg = el.closest("dialog");
    // Beim Schritt in einen Dialog bleibt der Auslöser davor gemerkt: Schließt der Dialog und ist der Auslöser neu
    // gezeichnet (oder in einem geschlossenen Menü), ist er bzw. sein Gegenstück das Ziel.
    let vorher = null;
    if (fokusMerk && fokusMerk.el !== el) vorher = dlg && fokusMerk.dlg !== dlg ? fokusMerk : fokusMerk.dlg === dlg ? fokusMerk.vorher : null;
    return { el, m: merkmale(el), vorfahren, dlg, vorher, menue: menueKnopfVon(el) };
  }
  /* Das Ziel für ein gemerktes Element, das selbst nicht mehr fokussierbar ist; erst ist der Merker selbst dran, dann
     sein Auslöser vor dem Dialog (vorher). erstes: auch das Element selbst, wenn es noch geht (ohne: dann nichts). Gewollt
     genommenen Fokus (blur() für die Bildschirmtastatur) fasst der Wächter nicht an – dort ist der Merker schon leer. */
  function wiederfinden(merk, erstes) {
    for (let m = merk, i = 0; m; m = m.vorher, i++) {
      if ((i || erstes) && fokussierbar(m.el)) return fokusSetzen(m.el, true);
      if (i === 0 && fokussierbar(m.el)) return null;
      if (m.dlg && (!m.dlg.open || !m.dlg.isConnected)) continue;     // sein Dialog ist zu: der Auslöser davor
      if (fokussierbar(m.menue)) return fokusSetzen(m.menue, true);
      const bleibt = m.vorfahren.find((x) => x.isConnected && x.getClientRects().length);
      if (!bleibt) continue;
      const el = gegenstueck(m.m, bleibt);
      if (el) return fokusSetzen(el, true);
      const h = ueberschriftIn(bleibt);
      if (h) return fokusSetzen(h, true);
    }
    const dlg = [...document.querySelectorAll("dialog[open]")].pop();
    const h = ueberschriftIn(dlg ? (dlg.querySelector("h2") || dlg) : document.querySelector("main"));
    return h ? fokusSetzen(h, true) : null;
  }
  /* Liegt der Fokus nirgends – oder dort, wohin der Wächter ihn ersatzweise gesetzt hat? Module mit eigenem Ziel nach dem
     Neuzeichnen fragen so statt „activeElement === document.body“: Der Wächter ist nach 30 ms schon da, ihr Ziel steht
     oft erst nach einer Anfrage (Strömipedia: zurück aus dem Editor auf „⋯“). */
  let waechterFokus = null;
  function fokusFrei() {
    const ae = document.activeElement;
    return !ae || ae === document.body || ae === document.documentElement || ae === waechterFokus;
  }
  let fokusTakt = 0;
  function fokusPruefen() {
    fokusTakt = 0;
    const ae = document.activeElement;
    if (!fokusMerk || (ae && ae !== document.body && ae !== document.documentElement)) return;
    const merk = fokusMerk;
    // Gesperrt, solange die Anfrage läuft – kommt wieder. Nur, solange er dasteht: Ein gesperrter Knopf, der danach
    // verschwindet („Verlängern“ nach dem Erfolg), kommt nie wieder, der Fokus blieb sonst für immer auf BODY (GV-A02).
    if (merk.el.isConnected && merk.el.disabled && merk.el.getClientRects().length && !merk.el.closest("[inert]")) return;
    fokusMerk = null;
    // Steht das Element wieder bereit (Knopf nach der Anfrage entsperrt), bekommt es ihn zurück; gewollt genommen
    // (blur(), Klick daneben) ist der Merker schon leer.
    waechterFokus = wiederfinden(merk, true);
  }
  const fokusPlanen = () => { if (fokusMerk && !fokusTakt) fokusTakt = setTimeout(fokusPruefen, 30); };
  document.addEventListener("focusin", (e) => {
    const el = e.target;
    if (!el || el.nodeType !== 1 || el === document.body || el === document.documentElement || el.closest("#toast")) return;
    if (el !== waechterFokus) waechterFokus = null;
    fokusMerk = merken(el);
  }, true);
  // Fokus gewollt weg (blur() für die Bildschirmtastatur, ein Klick auf freie Fläche): Das Element steht noch da.
  document.addEventListener("focusout", (e) => {
    const el = e.target;
    if (!fokusMerk || fokusMerk.el !== el || e.relatedTarget) return;
    queueMicrotask(() => {
      const ae = document.activeElement;
      if (fokusMerk && fokusMerk.el === el && fokussierbar(el) && (!ae || ae === document.body)) fokusMerk = null;
    });
  }, true);
  // Der zuletzt angeklickte Bedienknopf außerhalb von Dialogen (höchstens 30 s alt) – für Rückfragen, deren Auslöser den
  // Fokus beim Klick schon verlor (confirm).
  let letzterKlick = null;
  document.addEventListener("click", (e) => {
    const el = e.target && e.target.closest && e.target.closest(BEDIENELEMENT);
    if (el && !el.closest("dialog")) letzterKlick = { el, m: merken(el), zeit: Date.now() };
  }, true);
  const zuletztGeklickt = () => (letzterKlick && Date.now() - letzterKlick.zeit < 30000 ? letzterKlick.m : null);
  window.addEventListener("pointerdown", (e) => {
    // Ein Tipp oder Klick, der nicht dem Gemerkten gilt: Ab jetzt zählt, was er fokussiert (oder gewollt nichts).
    if (fokusMerk && !(fokusMerk.el.contains && fokusMerk.el.contains(e.target))) fokusMerk = null;
  }, true);
  if (window.MutationObserver) {
    new MutationObserver(fokusPlanen).observe(document.documentElement, { childList: true, subtree: true, attributes: true,
                                                                          attributeFilter: ["hidden", "disabled", "inert", "open", "class"] });
  }
  document.addEventListener("close", fokusPlanen, true);

  /* --- Fehler am Feld (UI/UX vor dem Merge, A2) ----------------------------------------------------------------
     Vorher meldete fast jeder Dialog einen Fehler nur als Toast; der Fokus fiel dabei auf die Seite (BODY), weil der
     ausgegraute Knopf ihn verlor, und das Feld blieb unmarkiert. Wie „Mangel melden“ jetzt überall:
     feldFehler(feld, text) – das Feld trägt aria-invalid, darunter steht der Satz (role="alert", mit aria-describedby
     verknüpft), der Fokus geht aufs Feld; die nächste Eingabe nimmt beides wieder weg. Mit { fokus: false } bleibt der
     Fokus, wo er ist – für Fehler, die von selbst auftauchen (automatisches Speichern im Prüfformular-Editor), während
     man woanders tippt.
     fehlschlag(knopf, fehler, feld) – für das catch nach einer Anfrage: gibt den Knopf frei und meldet am Feld, wenn
     eins betroffen ist. feld ist das Feld selbst oder ein Bereich (Dialog): Dann sucht die Hilfe das Feld, das die
     Meldung des Servers nennt („„Titel“ fehlt.“ → das Feld mit der Beschriftung „Titel“). Ohne Feld: Toast und der Fokus
     zurück auf den Knopf (nie auf BODY).
     Seit dem UI/UX-Audit (11.12.2026, S3, MK-05) nennt der Server das Feld ausdrücklich: Fehlerantworten tragen neben
     „error“ den Schlüssel „feld“ (der Name des Felds in der Anfrage, etwa „name“, „title“, „height_m“; README,
     Schnittstelle). fehlschlag sucht es im Bereich über data-feld bzw. name, hat der Bereich nur ein einziges Feld,
     ist es dieses; erst ohne „feld“ zählt der Wortlaut wie bisher (alte Antworten, Stellen ohne Angabe). Steht das Feld in
     einem zugeklappten Abschnitt (details), geht der auf. Ein Fehlerstil am Feld: aria-invalid (app.css). */
  let fehlerZahl = 0;
  const beschriftung = (l) => {
    const k = l.cloneNode(true);
    k.querySelectorAll(".info, .info-text, input, select, textarea, button").forEach((x) => x.remove());
    return k.textContent.replace(/\s+/g, " ").replace(/[*:]\s*$/, "").trim();
  };
  function feldZuName(bereich, name) {
    if (!bereich || !name) return null;
    const n = name.trim().toLowerCase();
    for (const l of bereich.querySelectorAll("label")) {
      const t = beschriftung(l).toLowerCase();
      if (l.control && (t === n || t.startsWith(`${n} (`) || t.startsWith(`${n} –`))) return l.control;
    }
    return [...bereich.querySelectorAll("input, select, textarea")].find((f) => (f.getAttribute("aria-label") || "").toLowerCase() === n) || null;
  }
  function feldOk(feld) {
    feld.removeAttribute("aria-invalid");
    feld.classList.remove("ungueltig");
    const p = feld.id ? document.getElementById(`${feld.id}-fehler`) : null;
    if (p) p.hidden = true;
  }
  function feldFehler(feld, text, opt = {}) {
    if (!feld) return;
    if (!feld.id) feld.id = `feld-${++fehlerZahl}`;
    let p = document.getElementById(`${feld.id}-fehler`);
    if (!p) {
      p = document.createElement("p");
      p.id = `${feld.id}-fehler`;
      p.className = "error feld-fehler";
      // Vorgelesen, sobald sie erscheint (Gerätetest FT7); das Feld verweist zusätzlich mit aria-describedby darauf.
      p.setAttribute("role", "alert");
      // Hinter dem Feld – bei Feldern mit Knopf daneben (Suche mit Trefferliste, Datum) hinter dieser Gruppe.
      // Ein Knopf einer Auswahlliste (Radio): hinter der Liste.
      const gruppe = (feld.type === "radio" && feld.closest(".user-pick, .mat-wahl, [role=radiogroup], fieldset"))
        || feld.closest(".feld-gruppe, .mat-produktwahl, .em-row") || feld;
      gruppe.insertAdjacentElement("afterend", p);
    }
    p.textContent = text;
    p.hidden = false;
    const beschr = (feld.getAttribute("aria-describedby") || "").split(/\s+/).filter(Boolean);
    if (!beschr.includes(p.id)) feld.setAttribute("aria-describedby", [...beschr, p.id].join(" "));
    feld.setAttribute("aria-invalid", "true");
    feld.classList.add("ungueltig");
    if (!feld.dataset.fehlerWeg) {
      feld.dataset.fehlerWeg = "1";
      const weg = () => feldOk(feld);
      feld.addEventListener("input", weg);
      feld.addEventListener("change", weg);
    }
    if (opt.fokus !== false) {
      feld.focus();
      // Auch der Satz darunter ins Bild – über einer klebenden Knopfzeile (scroll-padding, UI/UX-Audit RK-06).
      if (p.scrollIntoView) p.scrollIntoView({ block: "nearest" });
    }
    return false;
  }
  const FELDER = "input:not([type=hidden]):not([type=button]):not([type=submit]), select, textarea";
  // Das Feld zum Schlüssel „feld“ der Antwort (S3).
  function feldZuSchluessel(bereich, schluessel) {
    if (!bereich || !schluessel) return null;
    const k = CSS.escape(String(schluessel));
    const genannt = bereich.querySelector(`[data-feld="${k}"], [name="${k}"]`);
    if (genannt) return genannt.matches(FELDER) ? genannt : genannt.querySelector(FELDER);
    const alle = [...bereich.querySelectorAll(FELDER)].filter((f) => f.type !== "checkbox" && f.type !== "radio" && !f.disabled);
    return alle.length === 1 ? alle[0] : null;
  }
  function fehlschlag(knopf, fehler, feld) {
    const text = fehler && typeof fehler === "object" ? fehler.message : String(fehler || "");
    if (knopf) knopf.disabled = false;
    const el = feld instanceof Element ? feld : null;
    let ziel = el && el.matches("input, select, textarea") ? el : null;
    const schluessel = fehler && fehler.daten && fehler.daten.feld;
    if (!ziel && el && schluessel) ziel = feldZuSchluessel(el, schluessel);
    if (!ziel && el) {
      const m = text.match(/^„([^“]+)“/);
      ziel = m ? feldZuName(el, m[1]) : null;
    }
    if (ziel) {
      for (let d = ziel.closest("details:not([open])"); d; d = d.parentElement && d.parentElement.closest("details:not([open])")) d.open = true;
      feldFehler(ziel, text);
      return;
    }
    toast(text, true);
    const ae = document.activeElement;
    if (knopf && knopf.isConnected && (fokusFrei() || ae.tagName === "DIALOG" || ae === knopf)) knopf.focus();
  }

  /* --- Kleinere gemeinsame Hilfen ---------------------------------------------------------------------------------
     plural: „1 Bild“, „3 Bilder“ (A11; vorher eigene Kopien in Materialablage, Riegenkarten, Freigaben, Leitstelle).
     rollen: weiches Rollen nur, wenn „Bewegung reduzieren“ nicht gewählt ist (A15) – sonst springt die Ansicht.
     schliessenKnopf, reihenfolgeKnoepfe, entfernenKnopf: dieselben Bedienzeichen in allen Modulen (D3, Zeichen der
     Materialablage, Nutzer V13) – „schliessen“ zum Schließen und Entfernen, „pfeil-hoch“/„pfeil-runter“ für die Reihenfolge
     (gezeichnet seit dem UI/UX-Audit vom 11.12.2026, DS-04; vorher ✕ ↑ ↓), jeweils mit Namen fürs Vorlesen.
     attrs ist fertiges Attribut-HTML, klasse die Knopfklasse. */
  const plural = (n, eins, viele) => `${n} ${n === 1 ? eins : viele}`;
  /* webMasse: width und height für das <img> einer Web-Fassung (längste Kante höchstens 1800 px, images.WEB_MAX) aus
     den Maßen des Originals – so steht der Platz im Leuchtkasten, bevor das Bild geladen ist (Audit 07.12.2026, A3).
     Ohne Maße (ältere Zeilen, Videos ohne Angabe) leer. */
  const webMasse = (b, h) => {
    if (!(b > 0 && h > 0)) return "";
    const f = Math.min(1, 1800 / Math.max(b, h));
    return ` width="${Math.max(1, Math.round(b * f))}" height="${Math.max(1, Math.round(h * f))}"`;
  };
  const bewegungAus = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function rollen(el, opt = {}) {
    if (!el) return;
    el.scrollIntoView(Object.assign({}, opt, { behavior: bewegungAus() ? "auto" : "smooth" }));
  }
  const weich = () => (bewegungAus() ? "auto" : "smooth");
  /* Tab aus dem Toast-UI-Editor (UI/UX-Audit L4-03): Toast UI fängt Tab und Umschalt+Tab überall – im Absatz rückte Tab vier
     Leerzeichen ein, und mit der Tastatur kam man nicht mehr heraus (WCAG 2.1.2; im Dialog „Prüfungsleistung anlegen“
     waren Kriterien und „Anlegen“ unerreichbar). Außerhalb von Listen und Tabellen kommt die Taste nicht mehr bei ihm an
     (Abfangen auf dem Hinweg, vor ProseMirror) und der Browser setzt den Fokus weiter bzw. zurück wie in jedem Feld. In einer
     Liste rückt Tab weiter ein, in einer Tabelle springt es zur nächsten Zelle. Esc bleibt, wie es ist. ausnahme(): gilt
     die Taste gerade etwas anderem (das Einfügemenü „/“ der Strömipedia nimmt mit Tab einen Eintrag). */
  function tabDurchlassen(wurzel, ausnahme) {
    wurzel.addEventListener("keydown", (e) => {
      if (e.key !== "Tab" || e.ctrlKey || e.altKey || e.metaKey || e.isComposing) return;
      const text = e.target.closest && e.target.closest(".ProseMirror");
      if (!text || (ausnahme && ausnahme())) return;
      const sel = document.getSelection();
      const n = sel && sel.anchorNode;
      const el = n && (n.nodeType === 1 ? n : n.parentElement);
      if (el && text.contains(el) && el.closest("li, td, th")) return;
      e.stopPropagation();
    }, true);
  }
  /* Gezeichnetes Bedienzeichen aus dem Satz in base.html (_symbole.html; UI/UX-Audit 11.12.2026, DS-04): menue, mehr,
     schliessen, pfeil-links/-rechts/-hoch/-runter, sortieren, ziehgriff, aufklappen, zuklappen, ortung, schloss,
     kommentar, ausrichtung-links/-mitte/-rechts, in-arbeit, sanduhr. Wird nicht vorgelesen – den Namen trägt der Knopf. */
  const symbol = (name, klasse = "") =>
    `<svg class="sym${klasse ? ` ${klasse}` : ""}" aria-hidden="true" focusable="false"><use href="#sym-${name}"></use></svg>`;
  const schliessenKnopf = (attrs = "", klasse = "schliessen") =>
    `<button type="button" class="${klasse}" aria-label="Schließen" title="Schließen"${attrs ? ` ${attrs}` : ""}>${symbol("schliessen")}</button>`;
  // name: der ganze Name fürs Vorlesen („Kriterium entfernen“, „Voraussetzung löschen“).
  const entfernenKnopf = (attrs = "", name = "Entfernen", klasse = "btn secondary small") =>
    `<button type="button" class="${klasse} zeichenknopf" aria-label="${esc(name)}" title="${esc(name)}"${attrs ? ` ${attrs}` : ""}>${symbol("schliessen")}</button>`;
  // i: Platz (ab 0), n: Anzahl; hoch/runter: Attribut-HTML der beiden Knöpfe; name: was verschoben wird („Position 2“).
  const reihenfolgeKnoepfe = (i, n, hoch, runter, name = "", klasse = "btn secondary small") =>
    `<button type="button" class="${klasse} zeichenknopf" ${hoch} aria-label="${esc(name ? `${name} nach oben` : "Nach oben")}" title="Nach oben"${i <= 0 ? " disabled" : ""}>${symbol("pfeil-hoch")}</button>`
    + `<button type="button" class="${klasse} zeichenknopf" ${runter} aria-label="${esc(name ? `${name} nach unten` : "Nach unten")}" title="Nach unten"${i >= n - 1 ? " disabled" : ""}>${symbol("pfeil-runter")}</button>`;

  /* Randhinweis einer seitwärts rollenden Zeile oder Tabelle – EIN Baustein für alle Module (UI/UX-Audit 11.12.2026,
     DS-15; vorher je Modul eigener Code und eigene Masken). Setzt rollt-links bzw. rollt-rechts an ziel (sonst am Element
     selbst), solange in diese Richtung noch etwas verborgen ist (2 px Spiel gegen Rundungen beim Zoomen). Beim ersten
     Aufruf beobachtet es das Element (Rollen, Größe – Drehen, Schrift, nachgeladene Inhalte); jeder weitere Aufruf misst
     nur neu (nach dem Einrollen des aktiven Reiters). Aussehen in app.css: .rollrand blendet den Rand aus (Reiter,
     Filter), .tabelle-rand zeigt einen Schatten (Tabellen). */
  const rollrandGesehen = new WeakSet();
  function rollrand(el, ziel = el) {
    if (!el) return;
    const messen = () => {
      const rest = el.scrollWidth - el.clientWidth - el.scrollLeft;
      ziel.classList.toggle("rollt-links", el.scrollLeft > 2);
      ziel.classList.toggle("rollt-rechts", rest > 2);
    };
    if (!rollrandGesehen.has(el)) {
      rollrandGesehen.add(el);
      el.addEventListener("scroll", messen, { passive: true });
      if (window.ResizeObserver) new ResizeObserver(messen).observe(el);
      else window.addEventListener("resize", messen);
    }
    messen();
  }

  /* Passwort anzeigen (Gerätetest 01.11.2026, B9): Ein Häkchen <input type="checkbox" data-pw-zeigen> in einem Formular
     zeigt dessen Passwortfelder (autocomplete current-/new-password) im Klartext – mit nassen Händen oder Handschuhen
     vertippt man sich leicht, und die Meldung sagt nur „falsch“. Ohne Großschreibung und Autokorrektur der
     Bildschirmtastatur, die im Klartextfeld sonst eingriffen. Anmelden, Konto anfragen, neues Passwort, Profil. */
  document.addEventListener("change", (e) => {
    const h = e.target.closest && e.target.closest("input[data-pw-zeigen]");
    if (!h || !h.form) return;
    h.form.querySelectorAll('input[autocomplete="current-password"], input[autocomplete="new-password"]').forEach((f) => {
      f.setAttribute("autocapitalize", "off");
      f.setAttribute("autocorrect", "off");
      f.spellcheck = false;
      f.type = h.checked ? "text" : "password";
    });
  });

  /* Seitentitel im Reiter des Browsers und im Verlauf: das Gezeigte vorn, dann das Modul, dann die Seite –
     „M-000123 – Materialablage – strömis.de“ (Browserprüfung vor dem Merge, V2). teile: Texte (leere fallen weg),
     modul: Schlüssel aus app/module.py („material“ …) oder leer. Kein HTML: document.title zeigt Text, wie er ist. */
  function titel(teile, modul) {
    const name = modul ? ((window.STROEMIS && STROEMIS.module && STROEMIS.module.name) || {})[modul] : "";
    document.title = [...[].concat(teile || []), name, "strömis.de"].map((t) => String(t || "").trim()).filter(Boolean).join(" – ");
  }

  /* Hinweis „Entwicklungsserver“ (UI/UX vor dem Merge C10): base.html setzt den Dialog nur auf dev und nur einmal nach der
     Anmeldung in die Seite. Mittig und modal wie jeder Dialog, Zurück schließt ihn (A1), der Fokus steht auf „Verstanden“ –
     sonst nähme der Browser den Mail-Link davor. Esc schließt ihn wie der Knopf. */
  (function devHinweis() {
    const dlg = document.getElementById("dev-hinweis");
    if (!dlg || typeof dlg.showModal !== "function") return;
    const ok = dlg.querySelector("#dev-hinweis-ok");
    ok.addEventListener("click", () => dlg.close());
    dlg.showModal();
    dialogVerlauf(dlg);
    ok.focus();
  })();

  /* Als App installieren (Wunsch vom 28.10.2026, Punkt 1; app/pwa.py, Quelle des Workers app/static/js/sw.js).
     Der Worker wird auf jeder Seite mit Kopfleiste angemeldet (auch Anmeldung und Fehlerseiten) – der Browser holt ihn
     nur neu, wenn sich /sw.js geändert hat. Nur in einem sicheren Kontext (HTTPS oder localhost), sonst gibt es ihn nicht.
     Hinweis „App installieren“ unauffällig im Profil (#app-installieren): Chrome, Edge, Samsung Internet bieten die
     Installation über „beforeinstallprompt“ an – dann ein grauer Knopf; iPhone und iPad kennen das nicht – dann die
     kurze Anleitung über „Teilen“. Läuft die Seite schon als App (display-mode: standalone), bleibt der Abschnitt weg.
     preventDefault: Chrome am Telefon zeigt dann keine eigene Leiste unten – die Installation bleibt im Browsermenü. */
  (function appInstallieren() {
    if ("serviceWorker" in navigator && window.isSecureContext) {
      const anmelden = () => navigator.serviceWorker.register("/sw.js").catch(() => { /* ohne Worker geht alles wie bisher */ });
      if (document.readyState === "complete") anmelden(); else window.addEventListener("load", anmelden);
    }
    const box = document.getElementById("app-installieren");
    const knopf = box && box.querySelector("#app-installieren-knopf");
    const anleitung = box && box.querySelector("#app-ios");
    const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    const alsApp = () => window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
    let angebot = null;
    function zeigen() {
      if (!box) return;
      box.classList.toggle("hidden", alsApp() || !(angebot || ios));
      knopf.classList.toggle("hidden", !angebot);
      anleitung.classList.toggle("hidden", !(ios && !angebot));
    }
    window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); angebot = e; zeigen(); });
    window.addEventListener("appinstalled", () => {
      angebot = null;
      zeigen();
      if (box) toast("strömis.de ist als App installiert.");
    });
    if (!box) return;
    knopf.addEventListener("click", async () => {
      const a = angebot;
      if (!a) return;
      angebot = null;                 // ein Angebot gilt nur einmal; lehnt man ab, kommt später ein neues
      a.prompt();
      try { await a.userChoice; } catch (e) { /* abgebrochen */ }
      zeigen();
    });
    zeigen();
  })();

  /* Einführung (app/einfuehrung.py, einfuehrung.js): Im Übungsmodus (STROEMIS.einfuehrung.uebung) behält jede Adresse
     einer Seite desselben Moduls die Kennung „uebung=<teil>“ – sonst lüde der Seitenwechsel die echte Seite. Die Module
     setzen jeden programmatischen Wechsel (location.href = …, location.replace/assign, window.open) mit S.ziel(adresse);
     außerhalb der Übung kommt die Adresse unverändert zurück, ebenso fremde Adressen und Seiten anderer Module. Seiten
     ohne Übungszweig (nicht in STROEMIS.einfuehrung.seiten: Meine PSA, Echtheit prüfen, Bericht …) bekommen keine
     Kennung – den Wechsel dorthin hält einfuehrung.js an („In der Übung nicht verfügbar.“), der Server sperrt ihn auch. */
  /* Ein Foto vor dem Hochladen verkleinern (Profilbilder; „Die TN Bilder sind sehr pixelig“, 05.12.2026). Ein einziges
     drawImage auf ein Viertel rechnet der Browser mit der Glättung „low“ – praktisch nächster Nachbar: Haare, Stoff und
     Kanten werden zu Treppen und Moiré (gemessen in Chromium: 8 dB Abstand zu Lanczos statt 21 dB). Deshalb jeder Schritt
     mit imageSmoothingQuality „high“ und höchstens halbiert, bis die Zielgröße erreicht ist – so bleibt es auch in
     Browsern ohne „high“ ein sauberer Mittelwert. kante: längste Kante in Pixeln. Geht es nicht (ein HEIC, den dieser
     Browser nicht kennt), ist das Bild schon klein genug oder wird die Datei nicht kleiner, kommt sie unverändert zurück –
     dann verkleinert der Server (Lanczos). */
  async function bildVerkleinern(f, kante, name = "bild.jpg") {
    if (!window.createImageBitmap || !window.HTMLCanvasElement) return f;
    let bild = null;
    try {
      bild = await createImageBitmap(f, { imageOrientation: "from-image" });
      const faktor = kante / Math.max(bild.width, bild.height);
      if (faktor >= 1) return f;
      const zielB = Math.max(1, Math.round(bild.width * faktor)), zielH = Math.max(1, Math.round(bild.height * faktor));
      const zeichnen = (quelle, b, h) => {
        const c = document.createElement("canvas");
        c.width = b; c.height = h;
        const g = c.getContext("2d");
        g.imageSmoothingEnabled = true;
        g.imageSmoothingQuality = "high";
        g.drawImage(quelle, 0, 0, b, h);
        return c;
      };
      let c = bild, b = bild.width, h = bild.height;
      while (b > zielB * 2) {
        const vorher = c;
        b = Math.round(b / 2); h = Math.round(h / 2);
        c = zeichnen(vorher, b, h);
        if (vorher !== bild) vorher.width = 0;       // Zwischenstufe gleich freigeben (iOS rechnet Canvas-Speicher knapp)
      }
      const fertig = zeichnen(c, zielB, zielH);
      if (c !== bild) c.width = 0;
      const blob = await new Promise((r) => fertig.toBlob(r, "image/jpeg", 0.9));
      return blob && blob.size < f.size ? new File([blob], name, { type: "image/jpeg" }) : f;
    } catch (e) {
      return f;
    } finally {
      if (bild) bild.close();
    }
  }

  function ziel(url) {
    const e = window.STROEMIS && window.STROEMIS.einfuehrung;
    if (!e || !e.uebung) return url;
    let u;
    try { u = new URL(String(url), location.href); } catch (err) { return url; }
    const pfad = ((window.STROEMIS.module && window.STROEMIS.module.pfad) || {})[e.modul];
    if (u.origin !== location.origin || !pfad || !(u.pathname === pfad || u.pathname.startsWith(`${pfad}/`))
        || u.searchParams.has("uebung")) return url;
    const mitUebung = (e.seiten || []).some((s) => { try { return new RegExp(s).test(u.pathname); } catch (err) { return false; } });
    if (!mitUebung) return url;
    u.searchParams.set("uebung", e.uebung);
    return u.pathname + u.search + u.hash;
  }

  return { esc, api, toast, dialog, confirm, fmtDate, fmtCoord, CAT, titel, info, overlayVerlauf, dialogVerlauf, klassenVerlauf,
           schubladeZustand, schublade, dialogFokus, fokusNachRender, fokusFrei, texte: TEXTE,
           tabDurchlassen,
           feldFehler, feldOk, fehlschlag, menue, menueSchwebend, plural, wann, rollen, weich, webMasse, schliessenKnopf, entfernenKnopf,
           reihenfolgeKnoepfe, ziel, bildVerkleinern, symbol, rollrand };
})();

/* Stufen der Rechte-Matrix (Stufe Redakteur, 01.11.2026) – dieselben Zahlen wie app/auth.py (KEIN_ZUGRIFF … VERWALTUNG;
   in Vorlagen „stufe“): 2 heißt seit Schritt 33 Redakteur, Verwaltung ist 3. S.stufe(modul) liest die wirksame Stufe
   des angemeldeten Kontos aus STROEMIS.user.rechte. Was ein Konto im Einzelnen darf (eigene Seite, eigenes Album, Leitung),
   sagt der Server je Gegenstand (can_edit, darf_leiten …) – die Stufe entscheidet hier nur, ob ein Anlegen-Knopf steht. */
window.S.STUFE = Object.freeze({ kein: 0, mitglied: 1, redakteur: 2, verwaltung: 3 });
window.S.stufe = (modul) => {
  const u = window.STROEMIS && window.STROEMIS.user;
  return (u && u.rechte && u.rechte[modul]) | 0;
};

/* Zahlen und Dateigrößen auf Deutsch (UI/UX-Audit TX-03, 11.12.2026): Dezimalkomma statt Punkt („2,8 MB“ statt
   „2.8 MB“), Tausenderpunkt ab 1 000 – eine Stelle für alle Module statt toFixed(…).replace(".", ",") je Datei.
   S.zahl(wert, stellen) schreibt genau so viele Nachkommastellen; { gruppen: false } ohne Tausenderpunkt (für Felder,
   die die Zahl wieder lesen). S.groesse(bytes) nennt eine Dateigröße mit 1 024 Byte je kB: unter 10 kB mit einer Stelle
   (mindestens „0,1 kB“ – der Verlauf der Strömipedia unterscheidet so „2,4 kB“ von „2,0 kB“), bis 999 kB ganze kB, darüber
   MB bzw. ab 1 000 MB GB mit einer Stelle – nie vierstellig, denn ein Tausenderpunkt („1.022 kB“) läse sich wie der
   Dezimalpunkt, den TX-03 abschafft; die Grenzen runden wie die Anzeige („1,0 MB“, „1,0 GB“). 0 Byte heißt „leer“ (vorher
   „0.0 kB“ bzw. „0.0 MB“ für jedes kleine Bild).
   S.groesseMb(mb) dasselbe für Grenzen in MB (Hochladegrenze): ganze MB ohne Tausenderpunkt, ab 1 024 MB GB („2 GB“,
   „1,5 GB“). */
window.S.zahl = (wert, stellen = 0, opt) => new Intl.NumberFormat("de-DE", {
  minimumFractionDigits: stellen, maximumFractionDigits: stellen, useGrouping: !(opt && opt.gruppen === false),
}).format(Number(wert) || 0);
window.S.groesse = (bytes) => {
  const b = Math.max(0, Number(bytes) || 0);
  if (!b) return "leer";
  const kb = b / 1024;
  if (kb < 9.95) return `${window.S.zahl(Math.max(0.1, kb), 1)} kB`;
  if (Math.round(kb) < 1000) return `${window.S.zahl(kb)} kB`;
  const mb = kb / 1024;
  return mb < 999.95 ? `${window.S.zahl(mb, 1)} MB` : `${window.S.zahl(mb / 1024, 1)} GB`;
};
window.S.groesseMb = (mb) => (mb >= 1024 ? `${window.S.zahl(mb / 1024, mb % 1024 ? 1 : 0)} GB` : `${window.S.zahl(mb, 0, { gruppen: false })} MB`);

/* Anleitung in der Strömipedia für Strömipedia, Ankerplätze und Riegenkarten (Nachtrag vom 01.11.2026, wie in der
   Materialablage): Der Server gibt der Seite die Adressen mit, die das Konto lesen darf (app/anleitung.py, data-anleitung
   am Rahmen der Seite: {Thema: Adresse}); fehlt ein Thema, gibt es keinen Link – kein toter Link, keine Meldung, das „i“
   behält seinen Text. mehrDazu(thema) ist der letzte Absatz einer Info, kopf(thema) das „i“ an der Überschrift einer
   Ansicht (seit dem 02.11.2026 statt des Textlinks „Anleitung“ hinter ihr, Wunsch des Nutzers: „Füge die Anleitungen
   einheitlich in einem i bei der Überschrift hinzu“; gehört INS Element der Überschrift): ein Satz, worum es geht
   (opt.satz, sonst ein allgemeiner), und „Anleitung in der Strömipedia öffnen“. Hat die Überschrift schon ein „i“, gehört
   der Link als mehrDazu dort hinein – je Begriff ein „i“. Beide öffnen einen neuen Tab (ein offener Dialog, die Karte,
   eine laufende Stoppuhr bleiben stehen) – außer kopf(thema, { neuerTab: false }) in der Strömipedia selbst. ausser:
   die Seite der Strömipedia, die gerade offen ist (Adresse ohne /stroemipedia/) – auf sie zeigt kein Link. */
window.S.anleitung = (function () {
  let tabelle = null;
  const lesen = () => {
    if (tabelle) return tabelle;
    const el = document.querySelector("[data-anleitung]");
    try { tabelle = JSON.parse((el && el.dataset.anleitung) || "{}") || {}; } catch (e) { tabelle = {}; }
    return tabelle;
  };
  function url(thema, opt) {
    const u = typeof lesen()[thema] === "string" ? lesen()[thema] : "";
    const ausser = opt && opt.ausser;
    if (u && ausser && decodeURIComponent(u.split("#")[0]) === `/stroemipedia/${ausser}`) return "";
    return u;
  }
  const mehrDazu = (thema, opt) => (url(thema, opt) ? `<span class="info-absatz"><a href="${window.S.esc(url(thema, opt))}"
    target="_blank" rel="noopener">Mehr dazu in der Strömipedia</a></span>` : "");
  const ANLEITUNG_SATZ = "Wie diese Seite funktioniert, erklärt die Anleitung in der Strömipedia.";
  const kopf = (thema, opt) => {
    const u = url(thema, opt);
    if (!u) return "";
    const tab = opt && opt.neuerTab === false ? "" : ' target="_blank" rel="noopener"';
    return window.S.info("Anleitung", `${window.S.esc((opt && opt.satz) || ANLEITUNG_SATZ)}<span class="info-absatz"><a
      class="kopf-anleitung" href="${window.S.esc(u)}"${tab}>Anleitung in der Strömipedia öffnen</a></span>`);
  };
  return { url, mehrDazu, kopf };
})();

/* Pfad und Rückweg (UI/UX-Audit vom 11.12.2026, S16/V-01; Baustein .pfad in app.css): S.pfad(glieder) baut aus den
   Ebenen über der Seite und der Seite selbst eine Zeile – ab 601 px der ganze Pfad, bis 600 px „← Elternseite“.
   glieder: [{ text, href, zurueck }] von oben nach unten; das letzte ist die Seite (ohne href). zurueck: was die Zeile
   „← …“ statt des Namens der Elternseite sagt („Alle Lehrgänge“). Texte werden hier maskiert. */
window.S.pfad = function (glieder) {
  const esc = window.S.esc;
  const liste = (glieder || []).filter(Boolean);
  const eltern = liste.slice(0, -1).reverse().find((g) => g.href);
  const teile = liste.map((g, i) => {
    const trenner = i ? '<span class="pfad-trenner" aria-hidden="true">/</span>' : "";
    const inhalt = g.href ? `<a href="${esc(g.href)}">${esc(g.text)}</a>` : `<span aria-current="page">${esc(g.text)}</span>`;
    return `<span class="pfad-glied">${trenner}${inhalt}</span>`;
  });
  const zurueck = eltern ? `<span class="pfad-zurueck"><a href="${esc(eltern.href)}"><span class="pfad-zurueck-text"><span
    aria-hidden="true">←&nbsp;</span>${esc(eltern.zurueck || eltern.text)}</span></a></span>` : "";
  return `<nav class="pfad" aria-label="Pfad">${teile.join("")}${zurueck}</nav>`;
};

/* Browserdruck (UI/UX-Audit vom 11.12.2026, S14; app.css „Druck-Grundbaustein“): Vor dem Druck stehen alle Aufklapper
   offen – zugeklappt fehlte ihr Inhalt auf dem Papier (DP-01) –, danach sind die vorher geschlossenen wieder zu. Menüs
   (details.menue) und was nicht gedruckt wird, bleiben, wie sie sind. Ebenso Aufklapper, die ihren Inhalt erst beim
   Aufklappen laden (data-nachladen: Globale Suchen der Leitstelle, Verlauf im Kontodialog, Jahre der Prüfdurchgänge,
   „gilt für n Produkte“) – geöffnet stand auf dem Papier nur „Wird geladen …“, und jeder Druck schickte Abfragen ab
   (GL-A03). Die Kopfzeile des Papiers trägt das Datum. */
(function () {
  const datum = () => document.querySelectorAll(".druck-kopfzeile .druck-datum").forEach((el) => {
    el.textContent = new Date().toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" });
  });
  let geoeffnet = [];
  window.addEventListener("beforeprint", () => {
    datum();
    geoeffnet = [...document.querySelectorAll("details:not([open], [data-nachladen], .menue, .no-print, .leitstelle-hilfe)")]
      .filter((d) => !d.closest(".no-print, [hidden], .menue, dialog:not([open])"));   // nichts in geschlossenen Dialogen
    geoeffnet.forEach((d) => { d.open = true; });
  });
  window.addEventListener("afterprint", () => {
    geoeffnet.forEach((d) => { if (d.isConnected) d.open = false; });
    geoeffnet = [];
  });
  datum();
})();
