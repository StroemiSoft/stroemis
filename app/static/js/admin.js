(function () {
  const tbody = document.querySelector("#users tbody");
  let users = [];

  /* Wann jemand zuletzt da war – die Antwort auf „wer arbeitet hier eigentlich noch mit?“.
     Das Datum allein sagt wenig, solange man nicht nachrechnet; deshalb steht der Abstand
     davor und das genaue Datum im Titel. Ein Konto, das sich noch nie angemeldet hat, ist
     etwas anderes als eines, das lange nicht da war – das darf nicht dasselbe aussehen. */
  function letzterLogin(u) {
    if (!u.last_login) {
      return u.status === "pending"
        ? '<span class="muted">wartet auf Freigabe</span>'
        : '<span class="muted">noch nie</span>';
    }
    const tage = Math.floor((Date.now() - new Date(u.last_login)) / 86400000);
    const text = tage <= 0 ? "heute" : tage === 1 ? "gestern"
      : tage < 31 ? `vor ${tage} Tagen`
      : tage < 365 ? `vor ${Math.round(tage / 30)} Monaten`
      : `vor ${Math.floor(tage / 365)} Jahr${Math.floor(tage / 365) > 1 ? "en" : ""}`;
    // Über einem halben Jahr nichts mehr: Das ist der Fall, den man in der Liste sehen will.
    const alt = tage >= 180 ? " muted" : "";
    return `<span class="${alt.trim()}" title="${S.esc(S.fmtDate(u.last_login, true))}">${text}</span>`;
  }

  /* Rechte je Modul: Jeder Nutzer hat in jedem der fünf Module eine Stufe – kein Zugriff,
     Mitglied, Redakteur oder Verwaltung (Zahlen wie app/auth.py, S.STUFE). Was die Stufe im Modul bedeutet, steht hier
     an EINER Stelle und erscheint als Titel am Auswahlfeld, in der Tabelle wie im Dialog. Redakteur gibt es nur in
     Strömipedia, Ankerplätzen und Riegenkarten (Stufe Redakteur, 01.11.2026); in der Leitstelle gibt es nur „kein Zugriff“
     und „Verwaltung“: Konten, Rechte und Einstellungen pflegt man ganz oder gar nicht.
     In der Materialablage ist die Stufe der Zugang (Mitglied) bzw. die Material-Verwaltung; den Bestand
     zeigen einem Mitglied erst Freigaben, die der Verwalter eines Ordners vergibt.
     Die sichtbaren Namen (t) kommen aus app/module.py (STROEMIS.module) – die Schlüssel k bleiben. */
  const NAME = (STROEMIS.module || {}).name || {};
  const PFAD = (STROEMIS.module || {}).pfad || {};
  // Reihenfolge wie die Kopfleiste (Strömipedia, Ankerplätze, Riegenkarten, Materialablage, Leitstelle).
  const MODULE = [
    { k: "wiki", t: NAME.wiki, redakteur: true, hilfe: "Kein Zugriff: nur die für alle Angemeldeten freigegebenen Seiten lesen. Mitglied: alle Seiten lesen und kommentieren. Redakteur: dazu eigene Seiten anlegen und bearbeiten. Verwaltung: alle Seiten, beschränkte lesen, für alle Angemeldeten freigeben, HTML-Bausteine, ZIP-Import, Ersteller ändern." },
    { k: "karte", t: NAME.karte, redakteur: true, hilfe: "Mitglied: Alben ansehen. Redakteur: eigene Alben anlegen und bearbeiten. Verwaltung: alle Alben." },
    { k: "pruefungen", t: NAME.pruefungen, redakteur: true, hilfe: "Mitglied: Lehrgänge, in denen das Konto als Ausbilder steht – dort bewerten (Ausbilder ist nur, wer mindestens Mitglied ist). Redakteur: dazu Lehrgänge und eigene Kataloge anlegen. Verwaltung: alle Lehrgänge und Kataloge." },
    { k: "material", t: NAME.material, hilfe: "Mitglied: die Materialablage nutzen – Katalog, Suche, Profil; Bestand nur über Freigaben, die der Verwalter eines Ordners vergibt. Verwaltung: zusätzlich Produktkatalog pflegen (Kategorien, Produkte, Dokumente, Prüfformulare, Meldungen, Rückrufe), alle Bestände aller Gliederungen, Gliederungen anlegen, jede Freigabe. Prüfen nur mit Häkchen „Prüfer“, Urkundennummer und Prüffreigabe." },
    { k: "verwaltung", t: NAME.verwaltung, nurVoll: true,
      hilfe: "Verwaltung: Konten, Rechte und Einstellungen – schließt alle Rechte in allen Modulen ein." },
  ];
  const ST = S.STUFE;
  // „kein Zugriff“ steht ausgeschrieben in der Auswahl (Neubewertung 07.12.2026, F28 – vorher „–“, erklärt nur im title).
  const STUFEN = [[ST.kein, "kein Zugriff"], [ST.mitglied, "Mitglied"], [ST.redakteur, "Redakteur"], [ST.verwaltung, "Verwaltung"]];
  // Welche Stufen ein Modul kennt – wie auth.STUFEN_JE_MODUL: Redakteur nur, wo es eigene Inhalte gibt; Leitstelle ganz
  // oder gar nicht.
  const stufenVon = (m) => STUFEN.filter(([v]) => !(v === ST.redakteur && !m.redakteur) && !(m.nurVoll && v === ST.mitglied));
  const VORGABE = { karte: 0, wiki: 0, pruefungen: 0, material: 1, verwaltung: 0 };   // neues Konto (wie auth.VORGABE_NEU)
  const ERGIBT_SICH = "ergibt sich aus Verwaltung";

  /* Ein Auswahlfeld für die Stufe eines Moduls. Steht die Verwaltung auf „Verwaltung“, sind die
     übrigen vier Felder nur noch Anzeige: Der Server speichert dort ohnehin Verwaltung, und ein Feld, das
     man umstellt und das sofort zurückspringt, wäre verwirrender als ein abgeschaltetes. Das
     eigene Konto kann sich die Verwaltung nicht entziehen – der Server lehnt es ab, also wird
     es gar nicht erst angeboten. */
  function rechtFeld(m, rechte, opts) {
    opts = opts || {};
    rechte = rechte || {};
    const voll = (rechte.verwaltung | 0) === ST.verwaltung;
    let wert = rechte[m.k] | 0, aus = false, titel = m.hilfe;
    if (m.k !== "verwaltung" && voll) { wert = ST.verwaltung; aus = true; titel = ERGIBT_SICH; }
    if (m.k === "verwaltung" && opts.eigenes) { aus = true; titel = "Dein eigenes Konto: Die Verwaltung kannst du dir nicht selbst entziehen."; }
    const stufen = stufenVon(m);
    /* Der Name sagt, wessen Recht es ist (Audit 08.12.2026, A27): In der Tabelle stehen je Zeile fünf Felder, die sonst
       alle nur „Strömipedia“, „Materialablage“ … hießen – ohne Zeilenbezug für Vorlesehilfen. */
    const name = opts.konto ? `${m.t}: Recht von ${opts.konto.name || opts.konto.email}` : m.t;
    return `<select class="recht-wahl" data-modul="${m.k}"${opts.id ? ` id="${opts.id}"` : ""} aria-label="${S.esc(name)}"
      title="${S.esc(titel)}"${aus ? " disabled" : ""}>${stufen.map(([v, l]) => `<option value="${v}"${v === wert ? " selected" : ""}>${l}</option>`).join("")}</select>`;
  }

  /* Die fünf Zellen einer Zeile neu zeichnen – nach jeder Antwort des Servers, ob Erfolg oder
     Fehler: So zeigt die Zeile immer das, was gespeichert ist, und bei Verwaltung in der Leitstelle ziehen
     die anderen vier Felder von selbst nach. */
  function zeichneRechte(tr, u) {
    MODULE.forEach((m) => {
      tr.querySelector(`td.recht[data-modul="${m.k}"]`).innerHTML = rechtZelle(m, u);
    });
    tr.querySelector("td.u-rollen").innerHTML = rollenMarken(u);
  }

  /* --- Suche, Filter und zugeklappte Karten (Gerätetest 01.11.2026, B6) ---------------------------------------------
     Am Telefon standen 56 Konten mit je fünf Auswahlfeldern untereinander (24 000 px) – ohne Suche, und ein Tipp beim
     Rollen traf leicht ein Feld, das sofort speichert. Jetzt: Suchfeld (Name, E-Mail, Gliederung) und Filter nach Rolle
     über der Tabelle, gefiltert im Browser (alle Konten bleiben geladen). In der Kartenansicht (schmaler Inhalt,
     app.css) ist jede Karte zugeklappt: Name als Aufklapper, Gliederung und die Rollen als Marken – die Auswahlfelder
     und Knöpfe erst nach dem Aufklappen. Am Rechner bleibt die Tabelle, wie sie war. */
  // Die Stufe, die ein Modul wirklich hat: Verwaltung in der Leitstelle schließt alle ein (wie rechtFeld).
  const stufeIn = (u, k) => (((u.rechte || {}).verwaltung | 0) === ST.verwaltung ? ST.verwaltung : (u.rechte || {})[k] | 0);
  const STUFE_TEXT = Object.fromEntries(STUFEN.map(([v, t]) => [v, t]));
  function rollenMarken(u) {
    const marken = ((u.rechte || {}).verwaltung | 0) === ST.verwaltung
      ? [`<span class="badge grey">${S.esc(NAME.verwaltung)}: Verwaltung (alle Module)</span>`]
      : MODULE.filter((m) => stufeIn(u, m.k)).map((m) => `<span class="badge grey">${S.esc(m.t)}: ${STUFE_TEXT[stufeIn(u, m.k)]}</span>`);
    // Eingeklappte Karte (Telefon, Tablet hochkant): „Prüfer“ samt Zustand wie in der Spalte Material (L2-G01) –
    // „Urkundennummer fehlt“ gelb, „wirkt nicht – kein Zugang“ rot umrandet.
    marken.push(...materialMarken(u));
    return marken.length ? marken.join(" ") : '<span class="muted small">ohne Zugriff</span>';
  }
  const aufgeklappt = new Set();              // aufgeklappte Karten (Kennungen) – bleiben über ein Neuladen der Liste offen
  const sucheFeld = document.getElementById("u-suche"), rolleFeld = document.getElementById("u-rolle");
  // „Alle Rollen“, Prüfer, deaktiviert, dann je Modul seine Stufen (ohne „kein Zugriff“) – Reihenfolge wie die Spalten.
  rolleFeld.insertAdjacentHTML("beforeend", '<option value="pruefer">Prüfer (Materialablage)</option>'
    + '<option value="aus">Deaktivierte Konten</option>' + '<option value="ohne">Ohne Zugriff</option>'
    + MODULE.map((m) => stufenVon(m).filter(([v]) => v).map(([v, t]) => `<option value="${m.k}:${v}">${S.esc(m.t)}: ${t}</option>`).join("")).join(""));
  const grund = (t) => String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ß/g, "ss");
  function passt(u) {
    const woerter = grund(sucheFeld.value).split(/\s+/).filter(Boolean);
    const text = grund([u.name, u.email, u.gliederung].join(" "));
    if (!woerter.every((w) => text.includes(w))) return false;
    const r = rolleFeld.value;
    if (!r) return true;
    if (r === "pruefer") return !!u.mat_pruefer;
    if (r === "aus") return !u.active;
    if (r === "ohne") return MODULE.every((m) => !stufeIn(u, m.k));
    const [k, v] = r.split(":");
    return stufeIn(u, k) === +v;
  }
  function filtern() {
    const liste = users.filter((u) => u.status !== "pending");
    let n = 0;
    tbody.querySelectorAll("tr[data-id]").forEach((tr) => {
      const u = users.find((x) => x.id === +tr.dataset.id);
      const zeigen = !!u && passt(u);
      tr.classList.toggle("hidden", !zeigen);
      if (zeigen) n++;
    });
    const aktiv = !!(sucheFeld.value.trim() || rolleFeld.value);
    document.getElementById("u-zahl").textContent = aktiv ? `${n} von ${mehrzahl(liste.length, "Konto", "Konten")}`
      : mehrzahl(liste.length, "Konto", "Konten");
    document.getElementById("u-leer").classList.toggle("hidden", n > 0 || !liste.length);
  }
  let sucheTakt;
  sucheFeld.addEventListener("input", () => { clearTimeout(sucheTakt); sucheTakt = setTimeout(filtern, 150); });
  rolleFeld.addEventListener("change", filtern);

  /* Unter dem Material-Feld: das Häkchen „Prüfer“ (gesetzt im Dialog „Bearbeiten“; gelb, solange die
     Urkundennummer fehlt – die trägt der Prüfer selbst im Profil ein) und klein die Zahl gültiger
     Freigaben. Rot umrandet, was nicht wirkt: Häkchen oder Freigaben ohne Stufe in der Materialablage, eine Stufe
     ohne Namen – beides gibt keinen Zugang (materialMarken, oben). */
  /* Prüfer und was in der Materialablage nicht wirkt – dieselben Marken in der Spalte Material und auf der eingeklappten
     Karte (L2-G01). Gelb nur, was bald zu tun ist (Urkundennummer fehlt); was keinen Zugang gibt, ist der Zustand
     „gesperrt“: rot umrandet wie in der Materialablage (.marke-gesperrt, app.css; UI/UX-Audit 11.12.2026, L2-03). */
  function materialMarken(u) {
    const marken = [];
    const stufe = (u.rechte || {}).material | 0, n = u.mat_freigaben | 0;
    if (u.mat_pruefer && u.urkunde_gueltig) marken.push(`<span class="badge grey" title="Prüfer (Sachkundiger), Urkundennummer ${S.esc(u.urkundennummer)}">Prüfer</span>`);
    else if (u.mat_pruefer) marken.push('<span class="badge urkunde-fehlt" title="Häkchen „Prüfer“ gesetzt, aber noch keine Urkundennummer – die trägt der Prüfer selbst im Profil ein. Bis dahin darf er nicht prüfen.">Prüfer – Urkunden&shy;nummer fehlt</span>');
    if (!stufe && (u.mat_pruefer || n)) {
      marken.push('<span class="marke-gesperrt kein-zugang" title="Ohne Stufe Mitglied oder Verwaltung in der Materialablage wirken Häkchen und Freigaben nicht.">wirkt nicht – kein Zugang</span>');
    } else if (stufe && !String(u.name || "").trim()) {
      marken.push('<span class="marke-gesperrt kein-zugang" title="In der Materialablage steht jeder mit Namen in Journal und Protokollen – ohne Namen kein Zugang.">ohne Namen – kein Zugang</span>');
    }
    return marken;
  }
  function rechtZelle(m, u) {
    const feld = rechtFeld(m, u.rechte, { eigenes: u.id === STROEMIS.user.id, konto: u });
    if (m.k !== "material") return feld;
    const marken = materialMarken(u);
    const n = u.mat_freigaben | 0;
    if (n) marken.push(`<span class="recht-klein" title="Gültige Freigaben in der Materialablage – vergeben am Ordner (Bestand → Ordner → Bearbeiten → Freigaben)">${n} Frei&shy;gabe${n === 1 ? "" : "n"}</span>`);
    return feld + (marken.length ? `<div class="recht-marken">${marken.join(" ")}</div>` : "");
  }

  /* Zeilenaktionen nach der Knopfregel (Browserprüfung vor dem Merge, V5): „Bearbeiten“ als grauer Knopf, die seltenen
     „Reset-Mail senden“ und „Löschen“ im Zeilenmenü „Mehr“ – vorher drei rote Textlinks (btn ghost) je Zeile. Schließen
     per Klick daneben, Escape oder Eintrag: app-weit in common.js (seit der Lieferung nach dem Merge auch Riegenkarten).
     Beim eigenen Konto bleibt nur „Reset-Mail senden“ – auch das steht im Menü (alsMenue), nicht als eigener Knopf: Der
     war breiter als „Mehr“ und schob am Tablet quer (1180 px, Finger) die Seite 8 px seitwärts (zweite Folgerunde zu
     Phase 6); so sieht jede Zeile gleich aus. */
  // Eine E-Mail steht als Einheit (name-einheit, UI/UX D10): ganz in die nächste Zeile; passt sie allein nicht in die
  // schmale Spalte, bricht sie am „@“ (V5), erst ein Teil, der allein nicht passt, im Wort.
  const mailUmbruch = (mail) => `<span class="name-einheit">${S.esc(mail).replace(/@/, "<wbr>@")}</span>`;

  /* Spalte „Inhalte“: Artikel, Alben und Bilder immer, Lehrgänge (angelegt) und Kataloge der Riegenkarten nur, wenn es
     welche gibt – für Schritt 7 der Inbetriebnahme („wer Lehrgänge anlegen soll, bekommt Redakteur“, Rechte-Hinweis H5). */
  const inhalte = (u) => [`${u.page_count} Artikel`, mehrzahl(u.album_count, "Album", "Alben"),
    mehrzahl(u.photo_count, "Bild", "Bilder"), u.lehrgang_count ? mehrzahl(u.lehrgang_count, "Lehrgang", "Lehrgänge") : "",
    u.katalog_count ? mehrzahl(u.katalog_count, "Katalog", "Kataloge") : ""].filter(Boolean).join(", ");

  /* In der Tabelle steht nur die Summe (Neubewertung 07.12.2026, F31 – „0 Artikel, 0 Alben, 0 Bilder“ brach in drei Zeilen
     und machte jede Zeile 81 px hoch); was sie zählt, steht im title und für die Vorlesehilfe dahinter. Als Karte
     (schmal) steht die Aufzählung wie bisher (app.css). */
  const inhalteZelle = (u) => {
    const summe = (u.page_count | 0) + (u.album_count | 0) + (u.photo_count | 0) + (u.lehrgang_count | 0) + (u.katalog_count | 0);
    return `<span class="u-inhalte-zahl" title="${S.esc(inhalte(u))}" aria-hidden="true">${summe}</span><span class="u-inhalte-lang">${S.esc(inhalte(u))}</span>`;
  };

  async function load() {
    try { users = (await S.api("/api/admin/users")).users; }
    catch (e) { S.toast("Die Konten ließen sich nicht laden: " + e.message, true); return; }
    const pend = users.filter((u) => u.status === "pending");
    const box = document.getElementById("pending");
    box.innerHTML = pend.length ? `<h2>Offene Kontoanfragen <span class="badge">${pend.length}</span></h2>${pend.map((u) => `
      <div class="request" data-id="${u.id}">
        <div><strong>${S.esc(u.name)}</strong> · ${S.esc(u.email)}<br><span class="small">${S.esc(u.gliederung)}${u.phone ? " · " + S.esc(u.phone) : ""} · angefragt ${S.fmtDate(u.created_at, true)}</span>
          ${u.reason ? `<div class="c-quote" style="margin-top:6px">${S.esc(u.reason)}</div>` : ""}</div>
        <div class="btn-row"><button class="btn secondary small" data-act="approve">Freigeben</button><button class="btn secondary small" data-act="reject">Ablehnen</button></div>
      </div>`).join("")}` : "";
    tbody.innerHTML = users.filter((u) => u.status !== "pending").map((u) => `
      <tr data-id="${u.id}" class="${u.active ? "" : "muted"}${aufgeklappt.has(u.id) ? " offen" : ""}">
        <td class="u-name"><button type="button" class="u-auf" aria-expanded="${aufgeklappt.has(u.id)}">${S.esc(u.name || u.email)}</button><span class="u-name-text">${S.esc(u.name) || "<span class='muted'>–</span>"}</span>${u.active ? "" : ' <span class="badge grey">deaktiviert</span>'}</td>
        <td class="mail" data-l="E-Mail">${mailUmbruch(u.email)}</td>
        <td data-l="Gliederung">${S.esc(u.gliederung)}</td>
        <td class="u-rollen">${rollenMarken(u)}</td>
        ${MODULE.map((m) => `<td class="recht" data-l="${m.t}" data-modul="${m.k}">${rechtZelle(m, u)}</td>`).join("")}
        <td class="small" data-l="Zuletzt da">${letzterLogin(u)}</td>
        <td class="small u-inhalte" data-l="Inhalte">${inhalteZelle(u)}</td>
        <td class="tabelle-aktionen"><div class="btn-row">
          <button class="btn secondary small" data-act="edit">Bearbeiten</button>
          ${S.menue({ art: "zeilenmenue", alsMenue: true, eintraege: [{ text: "Reset-Mail senden", attrs: 'data-act="reset"' },
            u.id !== STROEMIS.user.id && { text: "Löschen", attrs: 'data-act="delete"' }] })}
        </div></td>
      </tr>`).join("");
    filtern();
  }

  /* Probemail: Kommt bei jemandem nichts an, sagt der Mailserver hier wörtlich, woran es liegt –
     keine Verbindung, Anmeldung abgelehnt, Empfänger abgewiesen. Die Antwort steht im Dialog
     und nicht in einem Kurzhinweis: Sie ist zum Lesen und Weitergeben da. Der Knopf steht in den Einstellungen unter
     „E-Mail“ (zeichneEinstellungen; Plan Phase 5d, F47 – vorher dauerhaft im Seitenkopf). */
  function testmailDialog() {
    S.dialog(`<h2>Testmail senden</h2>
      <p class="help">Verschickt eine Probemail über den eingerichteten Mailserver und zeigt, was er
        dazu sagt.${S.info("SPF, DKIM, DMARC", "Kommt sie an, funktioniert der Weg bis zu diesem Postfach; landet sie im Spam oder gar nicht, liegt es meist an SPF, DKIM oder DMARC der Absenderdomain.")}</p>
      <label for="tm-to">Empfänger</label>
      <input type="email" id="tm-to" value="${S.esc(STROEMIS.user.email || "")}" autocomplete="off">
      <div id="tm-out" role="status"></div>
      <div class="dlg-actions"><button class="btn secondary" data-close type="button">Schließen</button>
      <button class="btn" id="tm-go" type="button">Senden</button></div>`,
      (dlg, body) => {
        const raus = body.querySelector("#tm-out");
        body.querySelector("#tm-go").onclick = async (ev) => {
          const knopf = ev.currentTarget;
          if (knopf.disabled) return;
          knopf.disabled = true;
          raus.innerHTML = '<p class="help">wird verschickt …</p>';
          try {
            const d = await S.api("/api/admin/testmail", { method: "POST", body: { to: body.querySelector("#tm-to").value } });
            raus.innerHTML = `<div class="mail-bericht ${d.ok ? "ok" : "fehler"}">
              <strong>${d.ok ? "Angenommen" : "Nicht hinausgegangen"}</strong>
              <p>${S.esc(d.meldung)}</p>
              <dl class="kv"><dt>An</dt><dd>${S.esc(d.an)}</dd>
                <dt>Absender</dt><dd>${S.esc(d.absender)}</dd>
                ${d.umschlag ? `<dt>Umschlag</dt><dd>${S.esc(d.umschlag)}</dd>` : ""}</dl></div>`;
          } catch (e) {
            raus.innerHTML = `<div class="mail-bericht fehler"><strong>Fehlgeschlagen</strong><p>${S.esc(e.message)}</p></div>`;
          }
          knopf.disabled = false;
        };
      });
  }

  /* Videopflege: Bestandsvideos werden nach dem Start im Hintergrund gewandelt. Die Zeile
     erscheint nur, solange etwas läuft oder etwas zu berichten ist – sonst bleibt die Seite
     ruhig. Solange es läuft, wird nachgesehen. */
  async function videopflege() {
    const el = document.getElementById("videopflege");
    let d;
    try { d = await S.api("/api/admin/videos"); } catch (e) { return; }
    const teile = [];
    if (d.laeuft) teile.push(`Videos werden im Hintergrund aufbereitet – ${d.geprueft} geprüft, ${d.gewandelt} gewandelt …`);
    else if (d.gewandelt || d.fehler) teile.push(`Videopflege: ${d.geprueft} geprüft, ${d.gewandelt} gewandelt${d.fehler ? `, ${d.fehler} nicht lesbar` : ""}.`);
    el.textContent = teile.join(" ");
    el.classList.toggle("hidden", !teile.length);
    if (d.laeuft) setTimeout(videopflege, 5000);
  }
  videopflege();

  document.getElementById("pending").addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-act]");
    if (!b) return;
    const id = +b.closest(".request").dataset.id;
    // Die Anfragen stehen schon im HTML (admin.html) – auch bevor die Nutzerliste geladen ist, hat jede ihren Namen.
    const u = users.find((x) => x.id === id) || { name: b.closest(".request").querySelector("strong").textContent };
    try {
      if (b.dataset.act === "approve") {
        const r = await S.api(`/api/admin/users/${id}/approve`, { method: "POST", body: {} });
        // Ohne Mailserver geht keine Mail, mit einem kann der Versand scheitern – beides ist mailed: false (Rechte-Hinweis H6).
        S.toast(r.mailed ? `${u.name} freigegeben – E-Mail verschickt`
          : r.mailserver ? `${u.name} freigegeben – die E-Mail ließ sich nicht verschicken („Testmail senden“ unter Einstellungen → E-Mail zeigt, woran es liegt)`
            : `${u.name} freigegeben (keine E-Mail: kein Mailserver eingerichtet)`, !r.mailed && !!r.mailserver);
      } else {
        if (!(await S.confirm(`Anfrage von ${u.name} ablehnen und löschen?`, "Ablehnen"))) return;
        await S.api(`/api/admin/users/${id}/reject`, { method: "POST", body: {} });
        S.toast("Anfrage abgelehnt");
      }
      load();
    } catch (err) { S.toast(err.message, true); }
  });

  /* Die Urkundennummer zeigt der Dialog nur – eintragen und ändern kann sie allein der Prüfer im
     eigenen Profil (PUT /api/material/urkundennummer). Hier steht nur der Zustand; dass er sie selbst im Profil
     einträgt, sagt der Hilfetext darunter (sonst stand es zweimal untereinander). */
  function urkundeLesend(u) {
    if (u.id && u.urkunde_gueltig) return `Urkundennummer: <strong>${S.esc(u.urkundennummer)}</strong>`;
    return "Urkundennummer: noch keine – solange darf er nicht prüfen.";
  }

  function userForm(u) {
    u = u || {};
    const rechte = u.rechte || VORGABE;
    const eigenes = !!u.id && u.id === STROEMIS.user.id;
    return `
      <div class="field-row">
        <div><label for="u-name">Name</label><input type="text" id="u-name" value="${S.esc(u.name)}"></div>
        <div><label for="u-gl">Gliederung</label><input type="text" id="u-gl" value="${S.esc(u.gliederung)}"></div>
      </div>
      <label for="u-email">E-Mail-Adresse (Pflicht)</label><input type="email" id="u-email" value="${S.esc(u.email)}" required>
      <label for="u-phone">Telefon</label><input type="tel" id="u-phone" value="${S.esc(u.phone)}">
      <label>Rechte${S.info("Rechte", `„kein Zugriff“ sperrt das Modul (in der Strömipedia: nur die für alle Angemeldeten freigegebenen Seiten lesen) · „Mitglied“ liest und arbeitet mit
        (Riegenkarten: bewertet in den eigenen Lehrgängen; Materialablage: Bestand über Freigaben je Ordner) · „Redakteur“
        (Strömipedia, Ankerplätze, Riegenkarten) legt eigene Inhalte an · „Verwaltung“ alles im Modul. Verwaltung in der
        Leitstelle schließt alle Rechte ein. Was eine Stufe genau umfasst, steht als Hinweis am Feld.`)}</label>
      <div class="rechte-reihe">${MODULE.map((m) => `<div><label for="u-r-${m.k}">${m.t}</label>${rechtFeld(m, rechte, { id: "u-r-" + m.k, eigenes, konto: u })}</div>`).join("")}</div>
      <fieldset class="mat-rollen"><legend>Materialablage</legend>
        <label class="inline"><input type="checkbox" id="u-mat-pruefer" ${u.mat_pruefer ? "checked" : ""}> Prüfer (Sachkundiger)${S.info("Prüfer", `Das Häkchen wirkt nur mit Stufe „Mitglied“ oder „Verwaltung“ in der Materialablage. Urkundennummer und Unterschrift
          trägt der Prüfer selbst in seinem Profil ein („Urkundennummer und Unterschrift“); beides steht später auf jedem Prüfprotokoll.
          Prüfen kann er erst mit Urkundennummer und einer Prüffreigabe am Ordner (befristet nur für externe Prüfer) – auch die
          Verwaltung. Das Konto braucht einen Namen, damit es in der Materialablage handeln kann.`)}</label>
        <p class="mat-urkunde" ${u.mat_pruefer ? "" : "hidden"}>${urkundeLesend(u)}</p>
        <p class="help mat-pruef-hinweis" ${u.mat_pruefer ? "" : "hidden"}>Prüfen kann die Person erst mit einer Prüffreigabe am Ordner –
          die vergibt der Verwalter des Ordners in der Materialablage: <a href="${S.esc(PFAD.material || "/materialablage")}/bestand">Bestand</a>
          → Ordner → Bearbeiten → Freigaben.</p>
        <p class="help mat-stufe-auto" role="status" hidden>Materialablage steht jetzt auf „Mitglied“ – ohne Stufe wirkt das Häkchen nicht. Gespeichert wird beim Speichern.</p>
      </fieldset>
      ${u.id ? `<fieldset class="mat-rollen"><legend>Freigaben in der Materialablage${S.info("Freigaben in der Materialablage", "Angelegt wird eine Freigabe am Ordner (Bestand → Ordner → Bearbeiten → Freigaben), nicht hier.")}</legend>
        <p class="notice u-freigaben-kein-zugang" ${(rechte.material | 0) || !(u.mat_freigaben | 0) ? "hidden" : ""}>Diese Freigaben wirken nicht – das Konto hat keinen Zugang zur Materialablage.</p>
        <div id="u-freigaben"><p class="help">Wird geladen …</p></div>
      </fieldset>
      <details class="accordion" id="u-verlauf" data-nachladen><summary>Verlauf (Materialablage)${S.info("Verlauf", "Änderungen an Stufe, Häkchen „Prüfer“, Urkundennummer und Unterschrift (ohne Bild) – die letzten 50, neueste zuerst.")}</summary>
        <div class="accordion-body"><div id="u-verlauf-liste" aria-live="polite"><p class="help">Wird geladen …</p></div></div></details>` : ""}
      <label for="u-pw">${u.id ? "Neues Passwort (leer lassen, um es zu behalten)" : "Passwort (leer lassen, um eines zu erzeugen)"}</label>
      <input type="text" id="u-pw" autocomplete="off">
      ${u.id ? `<label class="inline"><input type="checkbox" id="u-active" ${u.active ? "checked" : ""}> Konto aktiv</label>`
             : `<label class="inline"><input type="checkbox" id="u-invite" checked> Einladung per E-Mail schicken (Link zum Passwort setzen)</label>`}`;
  }

  function read(body) {
    const rechte = {};
    MODULE.forEach((m) => { rechte[m.k] = +body.querySelector("#u-r-" + m.k).value; });
    return {
      name: body.querySelector("#u-name").value, gliederung: body.querySelector("#u-gl").value,
      email: body.querySelector("#u-email").value, phone: body.querySelector("#u-phone").value,
      password: body.querySelector("#u-pw").value || undefined, rechte,
      // Die Urkundennummer schickt der Dialog nicht mit: Sie gehört dem Prüfer (Profil).
      mat_pruefer: body.querySelector("#u-mat-pruefer").checked,
    };
  }

  /* Im Dialog gilt dieselbe Regel wie in der Tabelle, nur ohne Server dazwischen: Wer die
     Verwaltung auf „Verwaltung“ stellt, sieht die vier anderen Felder sofort auf „Verwaltung“
     springen und erstarren – und bekommt beim Zurückstellen seine vorherigen Werte wieder.
     Dazu in der Materialablage: Wer das Häkchen „Prüfer“ setzt, während Material auf „kein Zugriff“ steht, sieht
     die Auswahl auf „Mitglied“ springen (ohne Stufe wirkte das Häkchen nicht; gespeichert wird erst
     mit „Speichern“). Wer Material danach ausdrücklich auf „kein Zugriff“ stellt, behält das Häkchen – es wirkt
     dann nur nicht. Setzt man das Häkchen, während die Verwaltung auf „Verwaltung“ steht (Material zeigt
     „Verwaltung“ und ist aus), kommt die Hebung beim Zurückstellen der Verwaltung, falls Material dann auf
     „kein Zugriff“ stünde. Solange Material überdeckt ist, steht der Hinweis nicht da. */
  function koppleRechte(body, u) {
    const material = body.querySelector("#u-r-material");
    const pruefer = body.querySelector("#u-mat-pruefer");
    const auto = body.querySelector(".mat-stufe-auto");
    let gehoben = false;      // steht Material gerade wegen des Häkchens auf „Mitglied“ (noch nicht gespeichert)?
    let offen = false;        // Häkchen gesetzt, während die Verwaltung Material überdeckte – Hebung beim Zurückstellen
    // Über den Freigaben des Kontos: Sie wirken nicht, solange Material auf „kein Zugriff“ steht.
    const ohneZugang = () => {
      const hinweis = body.querySelector(".u-freigaben-kein-zugang");
      if (hinweis) hinweis.hidden = material.value !== "0" || !(u.mat_freigaben | 0);
    };
    // Der Hinweis zur Hebung steht, solange der Wert von ihr kommt und die Verwaltung das Feld nicht überdeckt.
    /* M4 (Gerätetest 01.11.2026): Das Häkchen allein lässt niemanden prüfen – neben ihm steht, dass es eine Prüffreigabe am
       Ordner braucht, solange das Konto keine gültige hat (freigabenZeigen setzt data-freigabe). */
    const pruefHinweis = body.querySelector(".mat-pruef-hinweis");
    const zeigen = () => {
      auto.hidden = !gehoben || material.disabled; ohneZugang();
      pruefHinweis.hidden = !pruefer.checked || pruefHinweis.dataset.freigabe === "1";
    };
    const heben = () => { if (material.value === "0") { material.value = "1"; gehoben = true; } };
    // Ausdrücklich gewählt: Ein „kein Zugriff“ von Hand bleibt, auch über ein Hin und Her der Verwaltung hinweg.
    material.addEventListener("change", () => { gehoben = false; offen = false; zeigen(); });
    // Der Hinweis zur Urkundennummer gehört nur zu einem Prüfer – er erscheint mit dem Häkchen.
    pruefer.addEventListener("change", () => {
      body.querySelector(".mat-urkunde").hidden = !pruefer.checked;
      if (!pruefer.checked) offen = false;
      else if (material.disabled) offen = true;
      else heben();
      zeigen();
    });
    const chef = body.querySelector("#u-r-verwaltung");
    chef.addEventListener("change", () => {
      const voll = +chef.value === ST.verwaltung;
      MODULE.filter((m) => m.k !== "verwaltung").forEach((m) => {
        const f = body.querySelector("#u-r-" + m.k);
        if (voll) { f.dataset.vorher = f.value; f.value = String(ST.verwaltung); f.disabled = true; f.title = ERGIBT_SICH; }
        else { f.disabled = false; f.title = m.hilfe; if (f.dataset.vorher !== undefined) f.value = f.dataset.vorher; }
      });
      if (!voll && offen) { offen = false; heben(); }
      zeigen();
    });
  }

  /* Fehler am Feld (UI/UX vor dem Merge, A2): Welche Meldung des Servers zu welchem Feld des Nutzerdialogs gehört – das
     Feld bekommt sie samt Fokus; sonst steht sie als Toast da und der Fokus auf „Anlegen“/„Speichern“. */
  const FEHLER_FELD = [[/E-Mail-Adresse/, "#u-email"], [/Passwort/, "#u-pw"], [/Namen/, "#u-name"]];
  const fehlerFeld = (body, err) => { const t = FEHLER_FELD.find(([re]) => re.test(err.message || "")); return t ? body.querySelector(t[1]) : body; };
  const EMAIL_FEHLT = "Bitte eine gültige E-Mail-Adresse angeben.";

  document.getElementById("btn-new-user").addEventListener("click", () => {
    S.dialog(`<h2>Konto anlegen</h2>${userForm()}
      <div class="dlg-actions"><button class="btn secondary" data-close type="button">Abbrechen</button><button class="btn" id="u-save" type="button">Anlegen</button></div>`,
      (dlg, body) => {
        koppleRechte(body, {});
        body.querySelector("#u-save").onclick = async (ev) => {
          const knopf = ev.currentTarget;
          if (knopf.disabled) return;          // Doppelklick legte den Nutzer zweimal an
          const d = read(body);
          if (!d.email) return S.feldFehler(body.querySelector("#u-email"), EMAIL_FEHLT);
          knopf.disabled = true;
          d.send_invite = body.querySelector("#u-invite").checked;
          try {
            const r = await S.api("/api/admin/users", { method: "POST", body: d });
            await load();
            const info = r.initial_password
              ? `<p>Erzeugtes Passwort: <code>${S.esc(r.initial_password)}</code></p><p class="help">Bitte sicher weitergeben – es wird nicht erneut angezeigt.</p>`
              : "";
            const mail = d.send_invite ? (r.invite_sent ? "<p>Die Einladung wurde per E-Mail verschickt.</p>" : "<p class='notice'>Kein Mailserver eingerichtet – der Einladungslink steht im Protokoll des Servers.</p>") : "";
            S.dialog(`<h2>Konto angelegt</h2><p>${S.esc(d.email)}</p>${info}${mail}<div class="dlg-actions"><button class="btn secondary" data-close type="button">Schließen</button></div>`);
          } catch (e) { S.fehlschlag(knopf, e, fehlerFeld(body, e)); }
          finally { knopf.disabled = false; }
        };
      });
  });

  /* Rechte direkt in der Tabelle ändern: ein Wechsel, ein PUT mit nur diesem Modul. Die Antwort
     trägt die vollständigen Rechte – bei Verwaltung in der Leitstelle also auch die nachgezogenen –, und
     daraus wird die Zeile gezeichnet. Schlägt es fehl (etwa weil man sich selbst die Verwaltung
     entzieht), bleibt der alte Stand und das Feld springt zurück. Material auf „kein Zugriff“ beim einzigen
     Materialwart einer Gliederung erst nach der Rückfrage (materialwartBleibt) – Abbrechen ebenso.
     Gesperrt und neu gezeichnet verliert die Auswahl den Fokus, und die Rückfrage findet beim Schließen
     nicht zu ihr zurück – die neue Auswahl des Moduls bekommt ihn, solange er nicht woanders steht.
     Plan Phase 5d (Critique F15): Die Meldung nennt Konto, Modul und Stufe („DEMO-Prüfer: Materialablage → Verwaltung“)
     und bietet „Rückgängig“ – das stellt die Rechte der Zeile wieder her, wie sie vorher waren. Vor dem Hochstufen auf
     Verwaltung und vor dem Entzug der Leitstelle fragt die Leitstelle nach. Mit der Tastatur gewählt (Pfeiltasten,
     Buchstaben – Chrome unter Windows meldet die Änderung eines geschlossenen Auswahlfelds sofort, beim Durchgehen der
     Stufen wurde jede gespeichert) gilt die Stufe erst beim Verlassen des Felds oder mit Enter; Esc nimmt sie zurück. */
  const stufeWort = (v) => (v ? STUFE_TEXT[v] : "kein Zugriff");
  const kontoName = (u) => u.name || u.email;
  // Der Satz zur Stufe Verwaltung aus der Hilfe des Moduls („Verwaltung: alle Alben.“).
  const verwaltungSatz = (m) => { const t = /Verwaltung: (.*?\.)(?:\s|$)/.exec(m.hilfe || ""); return t ? t[1] : ""; };
  async function rechtRueckfrage(u, m, wert) {
    const vorher = (u.rechte || {})[m.k] | 0, name = S.esc(kontoName(u));
    if (wert === ST.verwaltung && vorher !== ST.verwaltung) {
      return m.k === "verwaltung"
        ? rueckfrage(`${kontoName(u)} die ${m.t} geben?`, `<p>Mit der ${S.esc(m.t)} hat <strong>${name}</strong> die Verwaltung in
            allen Modulen: Konten, Rechte und Einstellungen und alle Inhalte.</p>`, `${m.t} geben`)
        : rueckfrage(`${kontoName(u)}: ${m.t} auf Verwaltung setzen?`, `<p>Verwaltung darf im Modul alles – ${S.esc(verwaltungSatz(m))}</p>`,
          "Auf Verwaltung setzen");
    }
    if (m.k === "verwaltung" && vorher === ST.verwaltung && wert !== ST.verwaltung) {
      return rueckfrage(`${kontoName(u)} die ${m.t} entziehen?`, `<p><strong>${name}</strong> verliert Konten, Rechte und
          Einstellungen. In den anderen Modulen bleibt zunächst die Stufe Verwaltung stehen – die stellst du danach in der
          Zeile einzeln zurück.</p>`, "Entziehen");
    }
    return true;
  }
  const zeileVon = (u) => tbody.querySelector(`tr[data-id="${u.id}"]`);
  async function rechteZurueck(u, vorher) {
    try {
      const r = await S.api(`/api/admin/users/${u.id}`, { method: "PUT", body: { rechte: vorher } });
      u.rechte = (r.user && r.user.rechte) || vorher;
      S.toast(`${kontoName(u)}: Rechte wie vorher`);
    } catch (err) { S.toast(err.message, true); }
    const tr = zeileVon(u);
    if (tr) zeichneRechte(tr, u);
  }
  async function rechtUebernehmen(sel) {
    delete sel.dataset.wartet;
    const tr = sel.closest("tr");
    const u = users.find((x) => x.id === +tr.dataset.id);
    const m = MODULE.find((x) => x.k === sel.dataset.modul);
    if (!u || !m) return;
    const wert = +sel.value, vorher = Object.assign({}, u.rechte);
    if (wert === ((u.rechte || {})[m.k] | 0)) return;
    sel.disabled = true;      // kein zweiter Wechsel, solange der erste unterwegs ist
    try {
      if (await rechtRueckfrage(u, m, wert) && (m.k !== "material" || await materialwartBleibt(u, wert))) {
        const r = await S.api(`/api/admin/users/${u.id}`, { method: "PUT", body: { rechte: { [m.k]: wert } } });
        u.rechte = (r.user && r.user.rechte) || Object.assign({}, u.rechte, { [m.k]: wert });
        S.toast(`${kontoName(u)}: ${m.t} → ${stufeWort(wert)}`, false, { aktion: "Rückgängig", tun: () => rechteZurueck(u, vorher) });
      }
    } catch (err) { S.toast(err.message, true); }
    zeichneRechte(tr, u);
    const neu = tr.querySelector(`select[data-modul="${m.k}"]`);
    if (neu && S.fokusFrei()) neu.focus();
  }
  const rechtWahl = (e) => (e.target.closest ? e.target.closest("select[data-modul]") : null);
  tbody.addEventListener("keydown", (e) => {
    const sel = rechtWahl(e);
    if (!sel) return;
    if (sel.dataset.wartet && e.key === "Enter") { e.preventDefault(); rechtUebernehmen(sel); return; }
    if (sel.dataset.wartet && e.key === "Escape") {
      e.preventDefault();
      delete sel.dataset.wartet;
      const alt = [...sel.options].find((o) => o.defaultSelected);
      if (alt) sel.value = alt.value;
      return;
    }
    if (!["Tab", "Enter", "Escape", "Shift", "Control", "Alt", "Meta"].includes(e.key)) sel.dataset.taste = "1";
  });
  tbody.addEventListener("keyup", (e) => { const sel = rechtWahl(e); if (sel) delete sel.dataset.taste; });
  tbody.addEventListener("focusout", (e) => { const sel = rechtWahl(e); if (sel && sel.dataset.wartet) rechtUebernehmen(sel); });
  tbody.addEventListener("change", (e) => {
    const sel = rechtWahl(e);
    if (!sel) return;
    if (sel.dataset.taste) { sel.dataset.wartet = "1"; return; }   // mit Tasten: erst beim Verlassen oder mit Enter
    rechtUebernehmen(sel);
  });

  tbody.addEventListener("click", async (e) => {
    const auf = e.target.closest("button.u-auf");
    if (auf) {
      const tr = auf.closest("tr"), id = +tr.dataset.id;
      const jetzt = !tr.classList.contains("offen");
      tr.classList.toggle("offen", jetzt);
      auf.setAttribute("aria-expanded", String(jetzt));
      if (jetzt) aufgeklappt.add(id); else aufgeklappt.delete(id);
      return;
    }
    const btn = e.target.closest("button[data-act]");
    if (!btn) return;
    const id = +btn.closest("tr").dataset.id;
    const u = users.find((x) => x.id === id);
    if (btn.dataset.act === "edit") {
      S.dialog(`<h2>${S.esc(u.name || u.email)}</h2>${userForm(u)}
        <div class="dlg-actions"><button class="btn secondary" data-close type="button">Abbrechen</button><button class="btn" id="u-save" type="button">Speichern</button></div>`,
        (dlg, body) => {
          koppleRechte(body, u);
          freigabenZeigen(body.querySelector("#u-freigaben"), u);
          verlaufAnbinden(body.querySelector("#u-verlauf"), u);
          body.querySelector("#u-save").onclick = async (ev) => {
            const knopf = ev.currentTarget;
            if (knopf.disabled) return;
            knopf.disabled = true;
            const d = read(body);
            d.active = body.querySelector("#u-active").checked;
            try {
              // Einziger Materialwart einer Gliederung: erst die Rückfrage – Abbrechen lässt den Dialog offen, nichts gespeichert.
              if (!(await materialwartBleibt(u, d.rechte.material, d.active))) return;
              await S.api(`/api/admin/users/${id}`, { method: "PUT", body: d }); dlg.close(); await load(); S.toast("Gespeichert");
            }
            catch (err) { S.fehlschlag(knopf, err, fehlerFeld(body, err)); }
            finally {
              knopf.disabled = false;
              // Gesperrt verliert „Speichern“ den Fokus, und die Rückfrage gibt ihn beim Schließen nicht zurück (der Knopf
              // ist dann noch gesperrt) – bleibt der Dialog offen (Abbrechen, Fehler), kommt er auf den Knopf zurück,
              // sonst stünde er auf der Seite, und Tab finge oben im Dialog an.
              if (dlg.open && !dlg.contains(document.activeElement)) knopf.focus();
            }
          };
        });
    } else if (btn.dataset.act === "reset") {
      // Rückfrage: Ein Versehen im Zeilenmenü schickte sofort eine Passwort-Mail (Browserprüfung vor dem Merge,
      // Verbesserung 14).
      if (!(await S.confirm(`Eine Mail zum Zurücksetzen des Passworts an ${u.email} senden?`, "Senden", "", { endgueltig: false }))) return;
      try { const r = await S.api(`/api/admin/users/${id}/reset-mail`, { method: "POST", body: {} }); S.toast(r.message); }
      catch (err) { S.toast(err.message, true); }
    } else if (btn.dataset.act === "delete") {
      loeschDialog(u);
    }
  });

  /* --- Materialablage im Dialog „Bearbeiten“: die Freigaben des Kontos -------------------------- */
  const RECHT = { lesen: "lesen", verwalten: "verwalten", pruefen: "prüfen" };
  // „2027-12-31“ → „31.12.2027“ – ohne Date-Objekt, damit keine Zeitzone den Tag verschiebt.
  const tag = (iso) => { const m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})/); return m ? `${m[3]}.${m[2]}.${m[1]}` : ""; };
  const mehrzahl = S.plural;              // „1 Bild“, „3 Bilder“ – app-weit in common.js (UI/UX vor dem Merge, A11)

  function zustand(f) {
    if (!f.gueltig) return `<span class="muted">abgelaufen am ${tag(f.bis)}</span>`;
    if (!f.wirkt) {
      // Der Grund kommt vom Server (wirkt_nicht) – in fester Reihenfolge: deaktiviert, ohne Namen, kein Zugang zum Modul
      // Material, Qualifikation fehlt, dauerhaft nur mit lesen oder verwalten.
      const titel = {
        "kein Zugang zur Materialablage": "Ohne Stufe Mitglied oder Verwaltung in der Materialablage wirkt keine Freigabe.",
        "Qualifikation fehlt": "Ohne Häkchen und Urkundennummer wirkt eine Prüffreigabe nicht.",
        "dauerhaft nur mit lesen oder verwalten": "Dauerhaft prüft nur, wer dort auch lesen oder verwalten hat.",
      }[f.wirkt_nicht] || "";
      return `<span class="marke-gesperrt"${titel ? ` title="${titel}"` : ""}>wirkt nicht${f.wirkt_nicht ? ` – ${S.esc(f.wirkt_nicht)}` : ""}</span>`;
    }
    const t = f.laeuft_ab_in_tagen;
    if (t != null) return `<span class="badge">läuft ${t === 0 ? "heute" : t === 1 ? "morgen" : `in ${t} Tagen`} ab</span>`;
    return "gültig";
  }

  /* Ordnerpfad (Link), Recht, bis, Zustand und „Entziehen“ – angelegt und geändert wird am Ordner: Der Link öffnet dort
     „Ordner bearbeiten“ im Reiter „Freigaben“ (?freigaben). Die Notiz sieht die Verwaltung hier mit, der Inhaber nie
     unter „Meine Freigaben“ (nur als Verwalter des Ordners im Reiter). */
  async function freigabenZeigen(el, u) {
    if (!el) return;
    let liste;
    try { liste = (await S.api(`/api/material/freigaben?user_id=${u.id}`)).freigaben; }
    catch (e) { el.innerHTML = `<p class="help">Die Freigaben ließen sich nicht laden: ${S.esc(e.message)}</p>`; return; }
    // Hat das Konto schon eine gültige Prüffreigabe, entfällt der Satz am Häkchen „Prüfer“ (M4).
    const hinweis = el.closest(".dlg-body") && el.closest(".dlg-body").querySelector(".mat-pruef-hinweis");
    if (hinweis) {
      hinweis.dataset.freigabe = liste.some((f) => f.recht === "pruefen" && f.gueltig) ? "1" : "";
      hinweis.hidden = !document.getElementById("u-mat-pruefer").checked || hinweis.dataset.freigabe === "1";
    }
    el.innerHTML = liste.length ? `<table class="list"><thead><tr><th scope="col">Ordner</th><th scope="col">Recht</th><th scope="col">bis</th><th scope="col">Zustand</th><th scope="col"></th></tr></thead><tbody>
      ${liste.map((f) => `<tr>
        <td data-l="Ordner"><a href="/materialablage/ordner/${f.ordner.id}?freigaben" title="Freigaben dieses Ordners öffnen">${S.esc(f.ordner.pfad)}</a>${f.notiz ? `<div class="small muted">${S.esc(f.notiz)}</div>` : ""}</td>
        <td data-l="Recht">${S.esc(RECHT[f.recht] || f.recht)}</td>
        <td data-l="bis">${f.bis ? tag(f.bis) : "dauerhaft"}</td>
        <td data-l="Zustand">${zustand(f)}</td>
        <td class="tabelle-aktionen"><button class="btn secondary small" type="button" data-entziehen="${f.id}">Entziehen</button></td>
      </tr>`).join("")}</tbody></table>`
      : ((u.rechte || {}).material | 0) === ST.verwaltung
        ? '<p class="leerzustand">Keine Freigaben – als Material-Verwaltung sieht das Konto ohnehin alle Bestände; prüfen nur mit eigener Prüffreigabe.</p>'
        : '<p class="leerzustand">Keine Freigaben – das Konto sieht keinen Bestand.</p>';
    el.querySelectorAll("[data-entziehen]").forEach((b) => b.addEventListener("click", async () => {
      const f = liste.find((x) => x.id === +b.dataset.entziehen);
      // An einem Grundrecht können dauerhafte Prüffreigaben hängen, die ohne es nicht mehr wirken – die Rückfrage sagt es.
      const haengt = !f.traegt_pruefen ? "" : f.traegt_pruefen === 1
        ? " Daran hängt eine dauerhafte Prüffreigabe – ohne dieses Grundrecht wirkt sie nicht mehr."
        : ` Daran hängen ${f.traegt_pruefen} dauerhafte Prüffreigaben – ohne dieses Grundrecht wirken sie nicht mehr.`;
      if (!(await S.confirm(`Freigabe „${RECHT[f.recht] || f.recht}“ für ${f.ordner.pfad} entziehen?${haengt}`, "Entziehen", "", { endgueltig: false }))) return;
      b.disabled = true;
      try {
        const r = await S.api(`/api/material/freigaben/${f.id}`, { method: "DELETE" });
        S.toast("Freigabe entzogen");
        await freigabenZeigen(el, u);
        // Offene Prüfungen, die das Konto danach nicht fortsetzen darf, gibt ein Verwalter im Modul frei – der Hinweis
        // bleibt stehen und führt hin (wie im Reiter „Freigaben“ am Ordner).
        if (r.offene_entwuerfe) {
          el.insertAdjacentHTML("afterbegin", `<p class="notice">Entzogen – ${mehrzahl(r.offene_entwuerfe, "offene Prüfung", "offene Prüfungen")}
            des Kontos unter <a href="/materialablage/pruefungen">Materialablage → Prüfungen</a> → „Offene Prüfungen“ mit „Reservierung aufheben“.</p>`);
        }
        load();
      } catch (e) { S.fehlschlag(b, e); }
    }));
  }

  /* --- Materialablage im Dialog „Bearbeiten“: Verlauf des Kontos (Entscheidung E3 A, 26.10.2026) ----------------------
     Das Journal am Konto, geladen erst beim Aufklappen (selten gebraucht). Der Server liefert fertige Zeilen – Namen statt
     E-Mail, die Unterschrift nur als „hinterlegt“/„–“. */
  function verlaufAnbinden(box, u) {
    if (!box) return;
    const ziel = box.querySelector("#u-verlauf-liste");
    let geladen = false;
    const feld = (f) => `${S.esc(f.feld)}: ${f.nur_nachher ? "" : `${S.esc(f.vorher)} → `}${S.esc(f.nachher)}`;
    box.addEventListener("toggle", async () => {
      if (!box.open || geladen) return;
      geladen = true;
      let d;
      try { d = await S.api(`/api/admin/users/${u.id}/journal`); }
      catch (e) { geladen = false; ziel.innerHTML = `<p class="notice">Der Verlauf ließ sich nicht laden: ${S.esc(e.message)}</p>`; return; }
      const zeilen = d.eintraege || [];
      ziel.innerHTML = zeilen.length ? `<table class="list"><thead><tr><th scope="col">Zeit</th><th scope="col">Was</th><th scope="col">Von</th><th scope="col">Änderung</th></tr></thead><tbody>
        ${zeilen.map((z) => `<tr><td data-l="Zeit">${S.esc(z.zeit)}</td><td data-l="Was">${S.esc(z.aktion)}</td>
          <td data-l="Von">${S.esc(z.von)}</td><td data-l="Änderung">${z.felder.length ? z.felder.map(feld).join("<br>") : "–"}</td></tr>`).join("")}
        </tbody></table>` : '<p class="leerzustand">Noch keine Einträge.</p>';
    });
  }

  /* --- Materialablage: einziger Materialwart einer Gliederung ------------------------------------ */
  // „der Gliederung „A““, „der Gliederungen „A“ und „B““, „… „A“, „B“ und „C““ – Pfad, damit eine verschachtelte
  // Gliederung nicht mit einer gleichnamigen verwechselt wird.
  function gliederungenText(gl) {
    const namen = gl.map((x) => `„${S.esc(x.pfad || x.name)}“`);
    const liste = namen.length > 1 ? `${namen.slice(0, -1).join(", ")} und ${namen[namen.length - 1]}` : namen[0];
    return `${namen.length > 1 ? "der Gliederungen" : "der Gliederung"} ${liste}`;
  }

  /* Rückfrage mit dem roten Hauptknopf: S.confirm in der Form für Nicht-Endgültiges („Trotzdem speichern“ löscht nichts);
     eigener Dialog, damit „Bearbeiten“ darunter offen bleibt. Abbrechen hat den Fokus, auch am Touchgerät; Esc bricht ab.
     (Bis zum 27.10.2026 eine eigene Hilfe hier – UI/UX vor dem Merge, A4.) */
  const rueckfrage = (titel, html, okLabel) => S.confirm("", okLabel, "", { titel, html, endgueltig: false, fokus: "nein" });

  /* Material von „Mitglied“ oder „Verwaltung“ auf „kein Zugriff“ oder das Konto deaktiviert: Ist es heute der einzige Materialwart
     einer Gliederung (letzter_materialwart aus GET …/material-folgen, gezählt wie die Regel „keine Gliederung ohne
     Verwalter“ am Ordner), fragt die Leitstelle vorher nach – danach verwaltet dort nur noch die
     Material-Verwaltung. Nur eine Warnung, keine Sperre. Ohne Senkung, ohne betroffene Gliederung oder wenn die
     Auskunft fehlt: keine Rückfrage. true heißt speichern. */
  async function materialwartBleibt(u, material, aktiv) {
    const senkt = ((u.rechte || {}).material | 0) >= 1 && (material | 0) === 0;
    const aus = !!u.active && aktiv === false;
    if (!senkt && !aus) return true;
    let gl;
    try { gl = (await S.api(`/api/admin/users/${u.id}/material-folgen`)).letzter_materialwart || []; }
    catch (e) { return true; }
    if (!gl.length) return true;
    const wie = senkt && aus ? "Mit Materialablage „kein Zugriff“ und dem Deaktivieren" : senkt ? "Mit Materialablage „kein Zugriff“" : "Mit dem Deaktivieren";
    return rueckfrage("Einziger Materialwart", `<p><strong>${S.esc(u.name || u.email)}</strong> ist der einzige
        Materialwart ${gliederungenText(gl)}. ${wie} verwaltet dort danach nur noch die Material-Verwaltung und vergibt
        Freigaben.</p>
      <p class="help">Soll dort weiter jemand aus der Gliederung verwalten, vorher einen zweiten Materialwart eintragen:
        Bestand → Gliederung → Bearbeiten → Freigaben, Rolle „Materialwart“.</p>`, "Trotzdem speichern");
  }

  /* Löschen: Was in der Materialablage daraus folgt, steht vorher da (GET …/material-folgen) – auch, wenn das Konto der
     einzige Materialwart einer Gliederung ist. Fehlt die Auskunft, lässt sich trotzdem löschen – der Dialog sagt dann
     nur, dass er die Folgen nicht kennt. Seit dem UI/UX-Audit (11.12.2026, LS-07) die Rückfrage aller Module
     (S.confirm): Titel „Konto „Name“ löschen?“, darunter die Folgen – nur, was es wirklich gibt (vorher „0 Freigaben
     werden entfernt, 0 Artikel …“). */
  function folgenText(f) {
    const n = (x) => x | 0;
    const weg = [
      n(f.freigaben) && `${mehrzahl(n(f.freigaben), "Freigabe wird", "Freigaben werden")} entfernt`,
      n(f.zuordnungen) && `${mehrzahl(n(f.zuordnungen), "Artikel verliert seine", "Artikel verlieren ihre")} Zuordnung`,
      n(f.entwuerfe) && `${mehrzahl(n(f.entwuerfe), "offene Prüfung wird zur Reservierung", "offene Prüfungen werden zu Reservierungen")} ohne Prüfer`,
    ].filter(Boolean);
    const bleibt = [
      n(f.pruefungen) && `${mehrzahl(n(f.pruefungen), "festgeschriebene Prüfung behält", "festgeschriebene Prüfungen behalten")} den Namen – Nachweis nach EN 365.`,
      n(f.maengel) && `${mehrzahl(n(f.maengel), "Mangelmeldung behält", "Mangelmeldungen behalten")} den Namen.`,
      n(f.antraege) && `${mehrzahl(n(f.antraege), "Änderungsantrag behält", "Änderungsanträge behalten")} den Namen.`,
    ].filter(Boolean);
    const satz = weg.length ? `${weg.join(", ").replace(/, ([^,]*)$/, " und $1")}.` : "";
    return [satz, ...bleibt].filter(Boolean).join(" ");
  }

  /* Die Rückfrage steht sofort (modal – ein zweites „Mehr › Löschen“ in der Zwischenzeit geht nicht), die Folgen kommen
     nach, sobald die Materialablage geantwortet hat (Nachbesserung GV-A01: vorher öffnete sie erst nach der Antwort, und
     wer bei langsamer Leitung noch einmal wählte, bekam zwei Rückfragen und nach dem zweiten Bestätigen „Konto nicht
     gefunden“). */
  async function loeschDialog(u) {
    const name = u.name || u.email;
    const html = `<p>${u.name ? `${S.esc(u.email)}. ` : ""}Alben, Bilder, Seiten der Strömipedia und Kataloge der Riegenkarten bleiben erhalten und gehen auf dich über. Aus den Lehrgängen der Riegenkarten wird das Konto als Ausbilder ausgetragen – seine Bewertungen behalten den Namen; einen Lehrgang, den es allein geleitet hat, pflegt danach nur die Verwaltung der Riegenkarten.</p>
      <div id="u-folgen" aria-live="polite"><p class="help">Folgen in der Materialablage werden ermittelt …</p></div>`;
    const antwort = S.confirm({ was: `Konto „${name}“`, html });
    const platz = [...document.querySelectorAll("dialog[open] #u-folgen")].pop();
    S.api(`/api/admin/users/${u.id}/material-folgen`).then((f) => {
      const gl = f.letzter_materialwart || [];
      const text = folgenText(f);
      return `${text ? `<p class="notice">Materialablage: ${text}</p>` : ""}${gl.length ? `<p class="notice">${S.esc(name)}
          ist der einzige Materialwart ${gliederungenText(gl)} – danach verwaltet dort nur noch die Material-Verwaltung und
          vergibt Freigaben.</p>` : ""}`;
    }, (e) => `<p class="help">Was das Löschen in der Materialablage entfernt (Freigaben, Zuordnungen, offene Prüfungen), ließ sich
          nicht ermitteln${e.status === 404 ? "" : `: ${S.esc(e.message)}`}. Festgeschriebene Prüfungen behalten den Namen des Prüfers.</p>`)
      .then((folgen) => { if (platz) platz.innerHTML = folgen; });
    if (!(await antwort)) return;
    try { await S.api(`/api/admin/users/${u.id}`, { method: "DELETE" }); await load(); S.toast("Konto gelöscht"); }
    catch (err) { S.fehlschlag(null, err); }
  }

  load().catch((e) => S.toast(e.message, true));

  /* --- Reiter: Nutzer und Einstellungen ------------------------------------------------ */
  const reiter = (name) => {
    // Der gewählte Reiter steht nicht nur in Farbe (Audit 07.12.2026, A21): aria-selected für Vorlesehilfen, und nur er
    // liegt in der Tab-Reihenfolge – den anderen erreicht man mit den Pfeiltasten (unten), wie in den Riegenkarten.
    document.querySelectorAll("[data-reiter]").forEach((b) => {
      const an = b.dataset.reiter === name;
      b.classList.toggle("sel", an);
      b.setAttribute("aria-selected", String(an));
      b.tabIndex = an ? 0 : -1;
    });
    document.getElementById("bereich-nutzer").classList.toggle("hidden", name !== "nutzer");
    document.getElementById("bereich-einstellungen").classList.toggle("hidden", name === "nutzer");
    // Die Überschrift bleibt „Leitstelle“ (C5); der Reiter des Browsers nennt den Reiter vorn (V2).
    S.titel(name === "nutzer" ? "Konten" : "Einstellungen", "verwaltung");
    // „Konto anlegen“ gehört zur Liste. Die Probemail steht bei den Mail-Einstellungen (F47).
    document.getElementById("btn-new-user").classList.toggle("hidden", name !== "nutzer");
    if (name !== "nutzer" && !felder.length) ladeEinstellungen();
    // Der Reiter gehört in die Adresse: Wer die Einstellungen offen hatte und neu lädt, landet
    // sonst wieder bei den Nutzern.
    history.replaceState(null, "", name === "nutzer" ? PFAD.verwaltung : PFAD.verwaltung + "#einstellungen");
  };
  document.querySelectorAll("[data-reiter]").forEach((b) => b.onclick = () => reiter(b.dataset.reiter));
  // Pfeil links/rechts, Pos1 und Ende wählen den Nachbarn (mit Umlauf) und nehmen den Fokus mit – gewählt wird über
  // denselben Klick wie mit Maus oder Finger.
  document.querySelector('.leitstelle [role="tablist"]').addEventListener("keydown", (e) => {
    const tab = e.target.closest('[role="tab"]');
    if (!tab || e.altKey || e.ctrlKey || e.metaKey) return;
    const tabs = [...e.currentTarget.querySelectorAll('[role="tab"]')];
    const i = tabs.indexOf(tab);
    const ziel = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
    if (ziel === undefined) return;
    e.preventDefault();
    const neu = tabs[(ziel + tabs.length) % tabs.length];
    neu.click();
    neu.focus();
  });

  /* --- Einstellungen ------------------------------------------------------------------- */
  /* Die Felder kommen vom Server, nicht aus dieser Datei: Was einstellbar ist, steht in
     app/einstellungen.py – an einer Stelle, zusammen mit Erklärung, Art und Ziel in der
     Konfiguration. Sonst müsste jede neue Einstellung an zwei Orten gepflegt werden. */
  let felder = [], gruppen = [];
  const form = document.getElementById("einst-form");
  // Geprüft wird beim Server (Meldung am Feld): Die eingebaute Prüfung des Browsers bliebe an einem Feld in einer
  // zugeklappten Gruppe stumm hängen.
  form.noValidate = true;

  /* Woher der geltende Wert kommt – in Worten der Plattform-Verwaltung (UI/UX vor dem Merge C4/C8): Die Datei auf dem
     Server heißt hier „Grundeinstellung“, ihr Name (.env) und die Schlüssel (SMTP_STARTTLS …) stehen in der README und nur
     noch im title der Marke für den, der in der Datei nachsehen will. */
  const QUELLE = {
    gespeichert: ["hier gesetzt", "Gilt vor der Grundeinstellung auf dem Server."],
    umgebung: ["Grundeinstellung", "Steht in der Grundeinstellung auf dem Server."],
    vorgabe: ["Vorgabe", "Eingebauter Wert – nirgends gesetzt."],
  };
  const offeneGruppen = new Set();

  // Die Gegenprobe zu den Mail-Einstellungen am Ende ihrer Gruppe (F47); der Satz steht über dem Knopf (Knopfsprache).
  const TESTMAIL = `<div class="einst-testmail"><p class="help">Ob der Mailserver Mails annimmt, zeigt eine Probemail – sie
      geht mit den gespeicherten Einstellungen hinaus.</p>
    <button type="button" class="btn secondary" data-testmail>Testmail senden</button></div>`;

  /* Gegliedert und kurz (C4): je Gruppe ein zugeklappter Abschnitt – vorher standen 37 Felder untereinander (rund 3 900 px).
     Im Kopf steht, wie viele Werte hier gesetzt sind; was offen war, bleibt nach dem Speichern offen. */
  function zeichneEinstellungen() {
    form.innerHTML = gruppen.map((g) => {
      const meine = felder.filter((f) => f.gruppe === g);
      const gesetzt = meine.filter((f) => f.quelle === "gespeichert").length;
      return `<details class="accordion einst-gruppe" data-gruppe="${S.esc(g)}"${offeneGruppen.has(g) ? " open" : ""}>
        <summary>${S.esc(g)}<span class="einst-zahl">${S.plural(meine.length, "Feld", "Felder")}${gesetzt ? `, ${gesetzt} hier gesetzt` : ""}</span></summary>
        <div class="accordion-body">${meine.map(feldHtml).join("")}${g === "E-Mail" ? TESTMAIL : ""}</div></details>`;
    }).join("") + `<div class="btn-row einst-aktionen">
        <button class="btn" type="submit">Speichern</button>
        <span class="help" id="einst-stand"></span></div>`;
    form.querySelectorAll("details.einst-gruppe").forEach((d) => d.addEventListener("toggle", () => {
      if (d.open) offeneGruppen.add(d.dataset.gruppe); else offeneGruppen.delete(d.dataset.gruppe);
    }));
  }

  function feldHtml(f) {
    const id = "e-" + f.schluessel;
    const [kurz, titel] = QUELLE[f.quelle] || QUELLE.vorgabe;
    const marke = `<span class="einst-quelle q-${f.quelle}" title="${S.esc(`${titel} (${f.schluessel})`)}">${kurz}</span>`;
    const zurueck = f.quelle === "gespeichert"
      ? `<button type="button" class="btn secondary small" data-zurueck="${f.schluessel}">Zurücksetzen</button>` : "";
    let eingabe;
    if (f.art === "schalter") {
      eingabe = `<label class="einst-schalter schalter"><input type="checkbox" id="${id}" data-k="${f.schluessel}" data-feld="${f.schluessel}"`
        + `${f.wert === "true" || f.wert === "True" || f.wert === "1" ? " checked" : ""}> ${S.esc(f.titel)}</label>`;
    } else if (f.art === "mehrzeilig") {
      eingabe = `<textarea id="${id}" data-k="${f.schluessel}" data-feld="${f.schluessel}" rows="2" placeholder="${S.esc(f.platzhalter)}">${S.esc(f.wert)}</textarea>`;
    } else {
      const typ = f.art === "passwort" ? "password" : f.art === "zahl" ? "number" : f.art === "email" ? "email" : "text";
      const bereich = f.bereich ? ` min="${Number(f.bereich[0])}" max="${Number(f.bereich[1])}" step="1"` : "";
      eingabe = `<input type="${typ}" id="${id}" data-k="${f.schluessel}" data-feld="${f.schluessel}" autocomplete="off"${bereich}`
        + ` value="${S.esc(f.wert)}" placeholder="${S.esc(f.platzhalter)}">`;
    }
    const hilfe = f.geheim && f.gesetzt ? (f.hilfe + " Zurzeit ist ein Wert hinterlegt.") : f.hilfe;
    return `<div class="einst-feld">
      <div class="einst-kopf">${f.art === "schalter" ? "" : `<label for="${id}">${S.esc(f.titel)}</label>`}
        ${marke}${zurueck}</div>
      ${eingabe}
      ${hilfe ? `<div class="help">${S.esc(hilfe)}</div>` : ""}
    </div>`;
  }

  function uebernehmen(d) {
    felder = d.felder || [];
    gruppen = d.gruppen || [];
    document.getElementById("einst-aus").classList.toggle("hidden", !d.aus);
    zeichneEinstellungen();
  }

  async function ladeEinstellungen() {
    form.innerHTML = '<p class="help">Wird geladen …</p>';
    try { uebernehmen(await S.api("/api/admin/einstellungen")); }
    catch (e) { form.innerHTML = `<p class="notice">Die Einstellungen ließen sich nicht laden: ${S.esc(e.message)}</p>`; }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const knopf = form.querySelector('button[type=submit]');
    if (knopf.disabled) return;
    knopf.disabled = true;
    /* Nur Geändertes schicken. Würde das Formular alles senden, schriebe ein einziges Speichern
       JEDEN Wert fest – auch die unberührten. Von da an stünde alles auf „hier gesetzt“, und die
       .env hätte keine Wirkung mehr, ohne dass jemand das gewollt hätte. */
    const werte = {};
    form.querySelectorAll("[data-k]").forEach((el) => {
      const f = felder.find((x) => x.schluessel === el.dataset.k);
      if (!f) return;
      if (el.type === "checkbox") {
        if (el.checked !== (f.wert === "true")) werte[f.schluessel] = el.checked;
      } else if (f.geheim) {
        if (el.value) werte[f.schluessel] = el.value;      // leer heißt „unverändert“
      } else if (el.value !== f.wert) {
        werte[f.schluessel] = el.value;
      }
    });
    if (!Object.keys(werte).length) { knopf.disabled = false; return S.toast("Nichts geändert."); }
    try {
      const d = await S.api("/api/admin/einstellungen", { method: "PUT", body: { werte } });
      uebernehmen(d);
      S.toast("Einstellungen gespeichert");
    } catch (err) {
      // Die Antwort nennt das Feld („feld“ = Schlüssel, data-feld): Fehler am Feld, seine Gruppe geht auf (S.fehlschlag;
      // UI/UX-Audit LS-04 – „Bald fällig“ mit Anführungszeichen im Titel fand der Wortlaut nicht).
      S.fehlschlag(knopf, err, form);
    } finally { knopf.disabled = false; }
  });

  form.addEventListener("click", async (e) => {
    if (e.target.closest("[data-testmail]")) { e.preventDefault(); testmailDialog(); return; }
    const b = e.target.closest("[data-zurueck]");
    if (!b) return;
    e.preventDefault();
    const f = felder.find((x) => x.schluessel === b.dataset.zurueck);
    if (!(await S.confirm(`„${f ? f.titel : b.dataset.zurueck}“ zurücksetzen? Danach gilt wieder die Grundeinstellung `
                          + "auf dem Server – oder die eingebaute Vorgabe.", "Zurücksetzen"))) return;
    try {
      uebernehmen(await S.api(`/api/admin/einstellungen/${encodeURIComponent(b.dataset.zurueck)}`, { method: "DELETE" }));
      S.toast("Zurückgesetzt");
    } catch (err) { S.toast(err.message, true); }
  });

  if (location.hash === "#einstellungen") reiter("einstellungen");
  else S.titel("Konten", "verwaltung");
})();
