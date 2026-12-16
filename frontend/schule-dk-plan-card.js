/*
 * Dashboard card for the ha_schule_dk integration.
 * Shows the substitution plan of one child as a table.
 */

const CARD_TYPE = "schule-dk-plan-card";
const EDITOR_TYPE = "schule-dk-plan-card-editor";
const WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag"];

const DEFAULTS = {
  show_times: true,
  compact: false,
  hide_empty_days: false,
  subjects: {},
  teachers: {},
};

const LABELS = {
  entity: "Sensor",
  title: "Titel",
  show_times: "Zeiten anzeigen",
  compact: "Kompakte Darstellung",
  hide_empty_days: "Leere Tage ausblenden",
  subjects_text: "Fächer",
  teachers_text: "Lehrer",
};

const HELPERS = {
  entity: "Sensor eines Kindes aus der Integration ha_schule_dk.",
  title: "Leer lassen: Name des Kindes wird verwendet.",
  show_times: "Spalte mit Stunde und Uhrzeit anzeigen.",
  hide_empty_days: "Tage ohne Einträge in dieser Woche nicht anzeigen.",
  subjects_text: "Eine Zeile pro Kürzel, z. B. MA = Mathe.",
  teachers_text: "Eine Zeile pro Kürzel, z. B. Fy = Frau Yilmaz.",
};

const escapeHtml = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (char) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[char]
  );

const cellText = (row, index) => {
  const cells = row && Array.isArray(row.cells) ? row.cells : [];
  const value = cells[index];
  return value === null || value === undefined ? "" : String(value);
};

const parseMappingText = (text) => {
  const map = {};
  if (typeof text !== "string") return map;
  for (const rawLine of text.split("\n")) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#")) continue;
    const match = line.match(/^([^=:]+?)\s*[=:]\s*(.+)$/);
    if (!match) continue;
    const key = match[1].trim();
    const value = match[2].trim();
    if (key && value) map[key] = value;
  }
  return map;
};

const formatMappingText = (map) => {
  if (!map || typeof map !== "object" || Array.isArray(map)) return "";
  return Object.entries(map)
    .filter(
      ([key, value]) =>
        key && value !== null && value !== undefined && String(value).trim()
    )
    .map(([key, value]) => `${key} = ${value}`)
    .join("\n");
};

const buildLookup = (subjects, teachers) => {
  const lookup = new Map();
  for (const map of [teachers, subjects]) {
    if (!map || typeof map !== "object" || Array.isArray(map)) continue;
    for (const [key, value] of Object.entries(map)) {
      const k = String(key ?? "").trim().toLowerCase();
      const v =
        value === null || value === undefined ? "" : String(value).trim();
      if (k && v) lookup.set(k, v);
    }
  }
  return lookup;
};

const translateToken = (token, lookup) => {
  const direct = lookup.get(token.toLowerCase());
  if (direct !== undefined) return direct;
  const match = token.match(/^([!]+)?(.*?)([!]+)?$/);
  if (match && match[2]) {
    const mapped = lookup.get(match[2].toLowerCase());
    if (mapped !== undefined) {
      return `${match[1] || ""}${mapped}${match[3] || ""}`;
    }
  }
  return token;
};

const translateLine = (line, lookup) => {
  if (!lookup.size) return line;
  const trimmed = line.trim();
  if (!trimmed) return line;
  const whole = lookup.get(trimmed.toLowerCase());
  if (whole !== undefined) return whole;
  return line.replace(/\S+/g, (token) => translateToken(token, lookup));
};

const CARD_STYLES = `
:host { display: block; }
ha-card { overflow: hidden; }
.card-header {
  padding: 12px 16px 4px;
  font-size: 1.25rem;
  font-weight: 500;
  color: var(--ha-card-header-color, var(--primary-text-color));
}
.content { padding: 8px 16px 16px; overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td {
  border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.3));
  padding: 8px 10px;
  text-align: left;
  vertical-align: top;
  font-size: 14px;
  line-height: 1.35;
  color: var(--primary-text-color);
}
th {
  font-weight: 600;
  background: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
  white-space: nowrap;
}
th.time, td.time { width: 1%; white-space: nowrap; }
.time-name { font-weight: 600; }
.time-range { font-size: 0.85em; color: var(--secondary-text-color); }
.message { color: var(--secondary-text-color); font-size: 14px; padding: 4px 0; }
.compact .card-header { padding: 8px 12px 2px; font-size: 1rem; }
.compact .content { padding: 4px 12px 12px; }
.compact th, .compact td { padding: 4px 6px; font-size: 12px; }
`;

class SchuleDkPlanCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;

    const style = document.createElement("style");
    style.textContent = CARD_STYLES;
    this._root = document.createElement("div");
    this.shadowRoot.append(style, this._root);
  }

  static getConfigElement() {
    return document.createElement(EDITOR_TYPE);
  }

  static getStubConfig(hass) {
    let entity = "";
    if (hass && hass.states) {
      for (const [id, stateObj] of Object.entries(hass.states)) {
        const attrs = stateObj && stateObj.attributes;
        if (id.startsWith("sensor.") && attrs && Array.isArray(attrs.rows)) {
          entity = id;
          break;
        }
      }
    }
    return { entity };
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Bitte einen Sensor auswählen (entity).");
    }
    this._config = { ...DEFAULTS, ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  get hass() {
    return this._hass;
  }

  getCardSize() {
    if (!this._hass) return 4;
    const stateObj = this._hass.states[this._config.entity];
    const rows =
      stateObj && Array.isArray(stateObj.attributes.rows)
        ? stateObj.attributes.rows
        : [];
    return Math.max(3, rows.length + 2);
  }

  _card(title, body) {
    const compactClass = this._config.compact ? " compact" : "";
    return `
      <ha-card class="${compactClass.trim()}">
        <div class="card-header">${escapeHtml(title)}</div>
        <div class="content">${body}</div>
      </ha-card>
    `;
  }

  _render() {
    if (!this._hass || !this._config || !this._config.entity) {
      return;
    }

    const stateObj = this._hass.states[this._config.entity];
    if (!stateObj) {
      this._root.innerHTML = this._card(
        this._config.title || "Stundenplan",
        `<div class="message">Sensor „${escapeHtml(
          this._config.entity
        )}“ wurde nicht gefunden.</div>`
      );
      return;
    }

    const attrs = stateObj.attributes || {};
    const title =
      this._config.title ||
      attrs.kind ||
      attrs.friendly_name ||
      "Stundenplan";

    if (stateObj.state === "unavailable" || stateObj.state === "unknown") {
      this._root.innerHTML = this._card(
        title,
        '<div class="message">Der Sensor ist gerade nicht verfügbar.</div>'
      );
      return;
    }

    const rows = Array.isArray(attrs.rows) ? attrs.rows : [];
    if (!rows.length) {
      this._root.innerHTML = this._card(
        title,
        '<div class="message">Keine Einträge für diese Woche.</div>'
      );
      return;
    }

    const lookup = buildLookup(this._config.subjects, this._config.teachers);
    const showTimes = this._config.show_times !== false;
    let dayIndexes = WEEKDAYS.map((_, index) => index);
    if (this._config.hide_empty_days) {
      dayIndexes = dayIndexes.filter((index) =>
        rows.some((row) => cellText(row, index) !== "")
      );
    }
    if (!dayIndexes.length) {
      this._root.innerHTML = this._card(
        title,
        '<div class="message">Keine Einträge für diese Woche.</div>'
      );
      return;
    }

    const headCells = [];
    if (showTimes) {
      headCells.push('<th class="time">Zeit</th>');
    }
    for (const index of dayIndexes) {
      headCells.push(`<th>${WEEKDAYS[index]}</th>`);
    }

    const bodyRows = rows.map((row) => {
      const cells = [];
      if (showTimes) {
        const parts = [];
        if (row.time) {
          parts.push(
            `<div class="time-name">${escapeHtml(row.time)}</div>`
          );
        }
        const range = [row.start, row.end].filter(Boolean).join("–");
        if (range) {
          parts.push(`<div class="time-range">${escapeHtml(range)}</div>`);
        }
        cells.push(`<td class="time">${parts.join("")}</td>`);
      }
      for (const index of dayIndexes) {
        const text = cellText(row, index);
        const html = text
          ? text
              .split("\n")
              .map(
                (line) =>
                  `<div>${escapeHtml(translateLine(line, lookup))}</div>`
              )
              .join("")
          : "";
        cells.push(`<td>${html}</td>`);
      }
      return `<tr>${cells.join("")}</tr>`;
    });

    const table = `
      <table>
        <thead><tr>${headCells.join("")}</tr></thead>
        <tbody>${bodyRows.join("")}</tbody>
      </table>
    `;
    this._root.innerHTML = this._card(title, table);
  }
}

class SchuleDkPlanCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._form = null;
    this._skipNextData = false;
  }

  set hass(hass) {
    this._hass = hass;
    if (this._form) {
      this._form.hass = hass;
    }
  }

  get hass() {
    return this._hass;
  }

  setConfig(config) {
    this._config = { ...DEFAULTS, ...config };
    this._render();
  }

  _render() {
    if (!this._form) {
      const form = document.createElement("ha-form");
      form.schema = [
        {
          name: "entity",
          required: true,
          selector: { entity: { domain: "sensor" } },
        },
        { name: "title", selector: { text: {} } },
        { name: "show_times", selector: { boolean: {} } },
        { name: "compact", selector: { boolean: {} } },
        { name: "hide_empty_days", selector: { boolean: {} } },
        { name: "subjects_text", selector: { text: { multiline: true } } },
        { name: "teachers_text", selector: { text: { multiline: true } } },
      ];
      form.computeLabel = (schema) => LABELS[schema.name] || schema.name;
      form.computeHelper = (schema) => HELPERS[schema.name] || "";
      form.addEventListener("value-changed", (event) => {
        event.stopPropagation();
        const value = event.detail.value;
        const config = {
          ...this._config,
          entity: value.entity,
          title: value.title || "",
          show_times: value.show_times !== false,
          compact: value.compact === true,
          hide_empty_days: value.hide_empty_days === true,
          subjects: parseMappingText(value.subjects_text),
          teachers: parseMappingText(value.teachers_text),
        };
        this._config = config;
        this._skipNextData = true;
        this.dispatchEvent(
          new CustomEvent("config-changed", {
            detail: { config },
            bubbles: true,
            composed: true,
          })
        );
      });
      this._form = form;
      this.shadowRoot.appendChild(form);
    }
    this._form.hass = this._hass;
    if (this._skipNextData) {
      this._skipNextData = false;
    } else {
      this._form.data = {
        entity: this._config.entity || "",
        title: this._config.title || "",
        show_times: this._config.show_times !== false,
        compact: this._config.compact === true,
        hide_empty_days: this._config.hide_empty_days === true,
        subjects_text: formatMappingText(this._config.subjects),
        teachers_text: formatMappingText(this._config.teachers),
      };
    }
  }
}

if (!customElements.get(CARD_TYPE)) {
  customElements.define(CARD_TYPE, SchuleDkPlanCard);
}
if (!customElements.get(EDITOR_TYPE)) {
  customElements.define(EDITOR_TYPE, SchuleDkPlanCardEditor);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === CARD_TYPE)) {
  window.customCards.push({
    type: CARD_TYPE,
    name: "schule.dk Stundenplan",
    description: "Zeigt den Vertretungsplan eines Kindes als Tabelle.",
    preview: false,
    documentationURL: "https://github.com/Ceel84/ha_schule_dk",
  });
}
