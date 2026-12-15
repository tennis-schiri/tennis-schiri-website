/* Tennis-Schiri: confirmed public nuLiga data for the existing, curated tournament calendar. */
(() => {
  "use strict";
  const URL = "/data/nuliga-tournaments.json";
  let pending;
  const lkEvents = new Set();

  async function load() {
    if (!pending) {
      pending = fetch(URL, { credentials: "omit", cache: "no-store" })
        .then(r => r.ok ? r.json() : null)
        .then(data => data && typeof data.events === "object" ? data.events : {})
        .catch(() => ({}));
    }
    return pending;
  }

  function validSource(value) {
    try {
      const url = new URL(value);
      return url.protocol === "https:" &&
        ["tvbb.liga.nu", "tmv.liga.nu"].includes(url.hostname) &&
        url.pathname.endsWith("/tournamentCalendar") ? url.href : "";
    } catch (_) { return ""; }
  }

  function fact(card, title, value) {
    if (!value) return;
    let list = card.querySelector(".tournament-details");
    if (!list) {
      list = document.createElement("dl");
      list.className = "tournament-details";
      const meta = card.querySelector(".tournament-meta");
      if (meta) meta.after(list); else card.appendChild(list);
    }
    let item = Array.from(list.querySelectorAll(".tournament-detail")).find(x =>
      x.querySelector("dt")?.textContent?.trim() === title);
    if (!item) {
      item = document.createElement("div");
      item.className = "tournament-detail";
      const term = document.createElement("dt");
      term.textContent = title;
      const description = document.createElement("dd");
      item.append(term, description);
      list.appendChild(item);
    }
    item.querySelector("dd").textContent = value;
  }

  function updateCard(card, record) {
    if (!record || !Array.isArray(record.competitions) || !record.competitions.length) return;
    const comps = record.competitions.filter(x => x && typeof x.name === "string" && x.name.length <= 130);
    if (!comps.length) return;
    const lkValues = [...new Set(comps.map(x => x.lk).filter(Boolean))];
    fact(card, "Konkurrenzen", comps.map(x =>
      x.name + (lkValues.length > 1 && x.lk ? " (LK " + x.lk + ")" : "")
    ).join(" · "));
    if (lkValues.length === 1) fact(card, "LK-Bereich", lkValues[0]);
    if (record.official_title) {
      // Keep the friendly editorial title; expose the official nuLiga title as a title attribute.
      card.querySelector(".tourney-detail-link")?.setAttribute("title", record.official_title);
    }
    const source = validSource(record.source_url);
    const actions = card.querySelector(".event-actions,.tourney-actions");
    if (actions && source && !actions.querySelector(".nuliga-source")) {
      const a = document.createElement("a");
      a.className = "nuliga-source";
      a.textContent = new URL(source).hostname === "tmv.liga.nu" ? "TMV-Kalender ↗" : "TVBB-Kalender ↗";
      a.href = source;
      a.rel = "noopener noreferrer";
      a.target = "_blank";
      a.title = "Öffentliche nuLiga-Quelle, geprüft am " + (record.verified_on || "unbekannt");
      actions.appendChild(a);
    }
  }

  async function applyToCards(scope) {
    const [events, registrations] = await Promise.all([load(),loadRegistrations()]);
    const root = scope || document;
    const cards = root.querySelectorAll("#event-list .tournament-row, #tourney-grid > .tourney-card");
    for (const card of cards) {
      const id = card.dataset.eventId || card.id;
      if (id && card.querySelector(".type-lk")) lkEvents.add(id);
      if (id && Object.prototype.hasOwnProperty.call(events, id)) {
        updateCard(card, events[id]);
      }
      if (id && Object.prototype.hasOwnProperty.call(registrations,id)) registrationChip(card,registrations[id]);
    }
    return events;
  }

  async function get(id) {
    const events = await load();
    return Object.prototype.hasOwnProperty.call(events, id) ? events[id] : null;
  }


  // Independent, aggregate-only registration feed. Never derive zero from a failed fetch.
  let registrationsPending;
  const quantity = n => Number.isSafeInteger(n) && n >= 0 && n <= 10000;
  function validRegistration(record) {
    if (!record || !["nuliga","nk4"].includes(record.source) ||
        !/^\d{4}-\d{2}-\d{2}$/.test(record.date_start || "") ||
        !["current","stale","unavailable"].includes(record.status)) return false;
    if (record.status === "unavailable") return true;
    if (!Number.isFinite(Date.parse(record.checked_at)) || !Array.isArray(record.competitions) ||
        !record.competitions.length || record.competitions.length > 100) return false;
    if (!record.competitions.every(c => c && typeof c.name === "string" && c.name.length <= 90 &&
        ["singles","teams"].includes(c.type) && quantity(c.count))) return false;
    return record.singles === record.competitions.filter(c => c.type === "singles").reduce((n,c) => n+c.count,0) &&
      record.teams === record.competitions.filter(c => c.type === "teams").reduce((n,c) => n+c.count,0);
  }
  async function loadRegistrations() {
    if (!registrationsPending) {
      registrationsPending = fetch("/data/tournament-registrations.json", {credentials:"omit",cache:"no-store"})
        .then(r => r.ok ? r.json() : null)
        .then(d => d?.version === 1 && d.events && typeof d.events === "object" ? d.events : {})
        .catch(() => ({}));
    }
    return registrationsPending;
  }
  function todayBerlin() {
    const parts = new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Berlin",year:"numeric",month:"2-digit",day:"2-digit"})
      .formatToParts(new Date());
    const field = key => parts.find(p => p.type === key)?.value;
    return field("year")+"-"+field("month")+"-"+field("day");
  }
  function usable(record) {
    return validRegistration(record) && record.date_start >= todayBerlin();
  }
  async function getRegistration(id) {
    const records = await loadRegistrations();
    return Object.prototype.hasOwnProperty.call(records,id) && usable(records[id]) ? records[id] : null;
  }
  function registrationDate(record) {
    if (!record?.checked_at || !Number.isFinite(Date.parse(record.checked_at))) return "";
    return new Intl.DateTimeFormat("de-DE",{timeZone:"Europe/Berlin",day:"2-digit",month:"2-digit",year:"numeric",
      hour:"2-digit",minute:"2-digit"}).format(new Date(record.checked_at))+" Uhr";
  }
  function registrationStale(record) {
    return record.status === "stale" || Date.now()-Date.parse(record.checked_at) > 36*60*60*1000;
  }
  function registrationSummary(record) {
    if (!usable(record) || record.status === "unavailable") return "Meldestand noch nicht verfügbar";
    const kinds = new Set(record.competitions.map(c => c.type));
    const parts = [];
    if (kinds.has("singles")) parts.push(record.singles+" Einzelmeldung"+(record.singles===1?"":"en"));
    if (kinds.has("teams")) parts.push(record.teams+" Team"+(record.teams===1?"":"s"));
    return parts.join(" · ");
  }
  function registrationChip(card,record) {
    if (!usable(record)) return;
    const meta = card.querySelector(".tournament-meta");
    if (!meta) return;
    let chip = meta.querySelector(".registration-chip");
    if (!chip) {
      chip = document.createElement("span");
      chip.className = "meta-chip registration-chip";
      meta.append(chip);
    }
    const available = record.status !== "unavailable";
    chip.textContent = registrationSummary(record)+(available && registrationStale(record)?" · letzter Stand":"");
    chip.classList.toggle("registration-unavailable",!available);
    chip.title = available ? "Meldestand "+registrationDate(record)+(record.capture==="manual"?"; manuell aus nuTurnier übernommen":record.source==="nuliga"?"; einschließlich offener Meldungen":"") :
      "Noch keine verlässlichen Meldezahlen vorhanden";
  }
  function renderRegistration(id,record) {
    const panel = document.getElementById("event-registration-counts");
    if (!panel || !id.startsWith("turnier-") || !usable(record)) return;
    panel.hidden = false;
    const summary = panel.querySelector("[data-registration-summary]");
    const note = panel.querySelector("[data-registration-note]");
    const list = panel.querySelector("[data-registration-competitions]");
    summary.textContent = registrationSummary(record);
    list.replaceChildren();
    if (record.status === "unavailable") {
      note.textContent = "Die Meldezahlen sind noch nicht verlässlich abrufbar. Sie werden täglich geprüft.";
      list.hidden = true;
      return;
    }
    list.hidden = false;
    const isLK = lkEvents.has(id);
    for (const c of record.competitions) {
      const row = document.createElement("div");
      const name = document.createElement("dt");
      const value = document.createElement("dd");
      name.textContent = c.name;
      value.textContent = c.count+" "+(c.type==="teams"?(c.count===1?"Team":"Teams"):(c.count===1?"Meldung":"Meldungen"));
      if (isLK) {
        // Only confirmed admissions establish the LK minimum field size.
        const confirmed = quantity(c.confirmed) ? c.confirmed : null;
        if (confirmed !== null) {
          const playable = confirmed >= 3;
          const marker = document.createElement("span");
          marker.textContent = playable ? "Spielbar" : "Noch nicht spielbar";
          marker.style.cssText = "display:inline-block;margin-inline-start:.5em;padding:.1em .5em;border-radius:4px;font-size:.78em;font-weight:700;vertical-align:baseline;";
          marker.style.color = playable ? "#166534" : "#991b1b";
          marker.style.backgroundColor = playable ? "#dcfce7" : "#fee2e2";
          value.style.fontWeight = "700";
          value.style.color = playable ? "#15803d" : "#dc2626";
          marker.title = confirmed + " bestätigte " + (c.type === "teams" ? "Paarungen" : "Teilnehmer") + " (LK-Mindestzahl: 3)";
          value.append(marker);
        }
      }
      row.append(name,value);
      list.append(row);
    }
    const stamp = registrationDate(record);
    if (record.capture === "manual") {
      note.textContent = (registrationStale(record)?"Letzter Meldestand: ":"Stand: ")+stamp+
        " · Meldungen manuell aus nuTurnier übernommen. Die Zahl der bestätigten Zulassungen ist nicht ausgewiesen. Doppel und Mixed werden als Teams gezählt.";
      return;
    }
    note.textContent = (registrationStale(record)?"Letzter erfolgreicher Abruf: ":"Stand: ")+stamp+
      " · Quelle: "+(record.source==="nuliga"?"nuLiga (bestätigte und offene Meldungen)":"NK4 Tour")+
      ". Doppel und Mixed werden als Teams gezählt." + (isLK ? " LK-Ampel: Grün ab 3 bestätigten Teilnehmern bzw. Paarungen, Rot darunter. Bewertung nach dem angezeigten Meldestand." : "");
  }

  window.TSNuLiga = { load, applyToCards, get, validSource, getRegistration, renderRegistration };
})();
