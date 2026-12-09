const REMKO_CURVE_LABELS = {
  de: {
    title: "Remko Heiz- und Kühlkurve",
    tabs: "Kurve auswählen",
    heating: "Heizen",
    cooling: "Kühlen",
    supply: "Vorlauf",
    return: "Rücklauf",
    outdoor: "Außentemperatur",
    water: "Wassertemperatur",
    start: "Fußpunkt",
    end: "Endpunkt",
    apply: "Übernehmen",
    saving: "Speichert …",
    saved: "Sollwert übernommen.",
    confirmed: "Bestätigt",
    unavailable: "Warte auf Werte von der Wärmepumpe.",
    invalid: "Gib einen Sollwert im zulässigen Bereich ein.",
    failed: "Sollwert konnte nicht übernommen werden.",
  },
  en: {
    title: "Remko heating and cooling curves",
    tabs: "Select curve",
    heating: "Heating",
    cooling: "Cooling",
    supply: "Supply",
    return: "Return",
    outdoor: "Outdoor temperature",
    water: "Water temperature",
    start: "Start point",
    end: "End point",
    apply: "Apply",
    saving: "Saving …",
    saved: "Setpoint updated.",
    confirmed: "Confirmed",
    unavailable: "Waiting for values from the heat pump.",
    invalid: "Enter a setpoint within the allowed range.",
    failed: "Could not apply the setpoint.",
  },
};

const REMKO_CURVE_MODES = ["heating", "cooling"];
const REMKO_CURVE_POINTS = ["start", "end"];

class RemkoCurveCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._mode = "heating";
    this._edits = new Map();
    this._pending = new Set();
    this._messages = new Map();
    this._graphData = null;
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          color: var(--primary-text-color, #23343e);
          --curve-supply: var(--primary-color, #168ab2);
          --curve-return: var(--accent-color, #b55f2e);
          --curve-line: var(--divider-color, #dce5eb);
          --curve-soft: var(--secondary-background-color, #f3f6f8);
        }
        ha-card { padding: clamp(12px, 3vw, 22px); }
        h2 {
          font-size: 1.25rem;
          line-height: 1.3;
          font-weight: 600;
          margin: 0;
        }
        .header { display: grid; gap: 14px; margin-bottom: 16px; }
        .title { display: flex; align-items: center; gap: 10px; }
        .title ha-icon { color: var(--curve-supply); }
        .tabs {
          display: flex;
          gap: 4px;
          width: fit-content;
          max-width: 100%;
          box-sizing: border-box;
          padding: 3px;
          border: 1px solid var(--curve-line);
          border-radius: 12px;
          background: var(--curve-soft);
        }
        button {
          font: inherit;
          cursor: pointer;
          color: inherit;
        }
        button:focus-visible, input:focus-visible {
          outline: 2px solid var(--primary-color, #168ab2);
          outline-offset: 2px;
        }
        .tabs button {
          display: inline-flex;
          justify-content: center;
          align-items: center;
          gap: 6px;
          min-height: 40px;
          padding: 4px 12px;
          color: var(--secondary-text-color, #50616b);
          font-weight: 600;
          background: transparent;
          border: 1px solid transparent;
          border-radius: 8px;
        }
        .tabs button[aria-selected="true"] {
          color: var(--primary-text-color, #23343e);
          background: var(--card-background-color, #fff);
          border-color: var(--curve-line);
        }
        .tabs ha-icon { --mdc-icon-size: 19px; }
        .chart {
          position: relative;
          border: 1px solid var(--curve-line);
          border-radius: 12px;
          padding: 8px 8px 12px;
        }
        canvas {
          display: block;
          width: 100%;
          height: clamp(215px, 42vw, 270px);
        }
        .legend {
          display: flex;
          justify-content: center;
          flex-wrap: wrap;
          gap: 18px;
          color: var(--secondary-text-color, #50616b);
          font-size: 0.875rem;
        }
        .legend-item { display: flex; align-items: center; gap: 8px; }
        .legend-item::before { content: ""; display: block; width: 22px; }
        .legend-supply::before { border-top: 3px solid var(--curve-supply); }
        .legend-return::before { border-top: 2px dashed var(--curve-return); }
        .empty {
          min-height: 150px;
          display: grid;
          place-items: center;
          padding: 16px;
          color: var(--secondary-text-color, #50616b);
          text-align: center;
        }
        [hidden] { display: none !important; }
        .controls {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr));
          gap: 12px;
          margin-top: 14px;
        }
        form {
          min-width: 0;
          display: grid;
          gap: 8px;
          padding: 12px;
          background: var(--curve-soft);
          border-radius: 10px;
        }
        label { font-weight: 600; }
        .conditions, .confirmation {
          color: var(--secondary-text-color, #50616b);
          font-size: 0.875rem;
        }
        .entry { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
        .value { display: flex; align-items: center; gap: 6px; flex: 1; }
        .value input {
          box-sizing: border-box;
          width: 100%;
          min-width: 64px;
          max-width: 145px;
          min-height: 44px;
          border: 1px solid var(--curve-line);
          border-radius: 7px;
          padding: 6px 8px;
          background: var(--card-background-color, #fff);
          color: var(--primary-text-color, #23343e);
          font: inherit;
          font-size: 1rem;
        }
        .entry button {
          min-height: 44px;
          border: 1px solid var(--curve-line);
          border-radius: 7px;
          padding: 6px 10px;
          background: var(--card-background-color, #fff);
          color: var(--primary-text-color, #23343e);
          font-weight: 600;
        }
        button:disabled, input:disabled { opacity: 0.58; cursor: default; }
        .feedback { font-size: 0.875rem; overflow-wrap: anywhere; }
        .feedback:empty { display: none; }
        .feedback.error { color: var(--error-color, #b23c3c); }
      </style>
      <ha-card>
        <div class="header">
          <div class="title">
            <ha-icon icon="mdi:chart-line-variant" aria-hidden="true"></ha-icon>
            <h2 id="title"></h2>
          </div>
          <div class="tabs" role="tablist">
            <button type="button" id="heating-tab" role="tab" aria-controls="curve-panel">
              <ha-icon icon="mdi:fire" aria-hidden="true"></ha-icon><span></span>
            </button>
            <button type="button" id="cooling-tab" role="tab" aria-controls="curve-panel">
              <ha-icon icon="mdi:snowflake" aria-hidden="true"></ha-icon><span></span>
            </button>
          </div>
        </div>
        <div id="curve-panel" role="tabpanel">
          <div class="chart">
            <canvas role="img"></canvas>
            <div class="legend" aria-hidden="true">
              <span class="legend-item legend-supply"></span>
              <span class="legend-item legend-return"></span>
            </div>
            <div class="empty" role="status" hidden></div>
          </div>
          <div class="controls">${REMKO_CURVE_POINTS.map((point) => `
            <form id="${point}-form" novalidate>
              <label for="${point}-input"></label>
              <div id="${point}-conditions" class="conditions"></div>
              <div class="entry">
                <div class="value">
                  <input id="${point}-input" type="number" inputmode="decimal" required
                    aria-describedby="${point}-conditions ${point}-current">
                  <span aria-hidden="true">°C</span>
                </div>
                <button type="submit"></button>
              </div>
              <div id="${point}-current" class="confirmation"></div>
              <div class="feedback" aria-live="polite"></div>
            </form>`).join("")}</div>
        </div>
      </ha-card>`;

    const root = this.shadowRoot;
    this._title = root.getElementById("title");
    this._tabs = root.querySelector(".tabs");
    this._panel = root.getElementById("curve-panel");
    this._canvas = root.querySelector("canvas");
    this._legend = root.querySelector(".legend");
    this._empty = root.querySelector(".empty");
    this._legendSupply = root.querySelector(".legend-supply");
    this._legendReturn = root.querySelector(".legend-return");
    this._tabButtons = Object.fromEntries(REMKO_CURVE_MODES.map((mode) => {
      const button = root.getElementById(`${mode}-tab`);
      button.addEventListener("click", () => this._setMode(mode));
      button.addEventListener("keydown", (event) => {
        if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
        event.preventDefault();
        const target = event.key === "Home" ? "heating" : event.key === "End" ? "cooling"
          : REMKO_CURVE_MODES.find((option) => option !== mode);
        this._setMode(target);
        this._tabButtons[target].focus();
      });
      return [mode, button];
    }));
    this._controls = Object.fromEntries(REMKO_CURVE_POINTS.map((point) => {
      const form = root.getElementById(`${point}-form`);
      const input = root.getElementById(`${point}-input`);
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        this._apply(point);
      });
      input.addEventListener("input", () => {
        const key = this._key(point);
        this._edits.set(key, input.value);
        this._messages.delete(key);
        this._update(point);
      });
      input.addEventListener("blur", () => this._update(point));
      return [point, {
        input,
        label: form.querySelector("label"),
        button: form.querySelector("button"),
        conditions: root.getElementById(`${point}-conditions`),
        current: root.getElementById(`${point}-current`),
        feedback: form.querySelector(".feedback"),
      }];
    }));
  }

  connectedCallback() {
    this._observer = new ResizeObserver(() => this._draw());
    this._observer.observe(this._canvas);
    this._render();
  }

  disconnectedCallback() {
    this._observer?.disconnect();
  }

  setConfig(config) {
    for (const mode of REMKO_CURVE_MODES) {
      for (const point of REMKO_CURVE_POINTS) {
        const key = `${mode}_${point}`;
        if (typeof config[key] !== "string" || !/^number\.[a-z0-9_]+$/.test(config[key])) {
          throw new Error(`${key}: expected a Home Assistant number entity ID`);
        }
      }
    }
    this._config = config;
    this._edits.clear();
    this._messages.clear();
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 7;
  }

  _setMode(mode) {
    if (this._mode === mode) return;
    this._mode = mode;
    this._render(true);
  }

  _key(point, mode = this._mode) {
    return `${mode}_${point}`;
  }

  _labels() {
    const language = this._hass?.locale?.language || this._hass?.language || "en";
    return REMKO_CURVE_LABELS[language.toLowerCase().split("-")[0]] || REMKO_CURVE_LABELS.en;
  }

  _number(value) {
    return typeof value === "number" && Number.isFinite(value)
      || (typeof value === "string" && value.trim() !== "" && Number.isFinite(Number(value)))
      ? Number(value) : null;
  }

  _format(value) {
    return new Intl.NumberFormat(this._hass?.locale?.language || this._hass?.language, {
      maximumFractionDigits: 2,
    }).format(value);
  }

  _entity(key) {
    return this._hass?.states?.[this._config?.[key]];
  }

  _reference(entity) {
    const unit = entity?.attributes?.unit_of_measurement;
    return unit === "°F"
      ? this._fahrenheit(this._number(entity?.attributes?.reference_outdoor_temperature))
      : this._number(entity?.attributes?.reference_outdoor_temperature);
  }

  _fahrenheit(value) {
    return value === null ? null : value * 9 / 5 + 32;
  }

  _update(point, force = false) {
    const labels = this._labels();
    const key = this._key(point);
    const entity = this._entity(key);
    const confirmed = this._number(entity?.state);
    const attributes = entity?.attributes || {};
    const unit = attributes.unit_of_measurement || "°C";
    const reference = this._reference(entity);
    const control = this._controls[point];
    const { input, button, conditions, current, feedback, label } = control;
    const pending = this._pending.has(key);
    const message = this._messages.get(key);

    label.textContent = labels[point];
    conditions.textContent = reference === null ? "–" : `${labels.outdoor} ${this._format(reference)} ${unit}`;
    current.textContent = confirmed === null ? "–" : `${labels.confirmed} ${this._format(confirmed)} ${unit}`;
    input.parentElement.querySelector("span").textContent = unit;
    for (const option of ["min", "max", "step"]) {
      const attr = this._number(attributes[option]);
      if (attr === null) input.removeAttribute(option);
      else input.setAttribute(option, String(attr));
    }
    if (force || (this.shadowRoot.activeElement !== input && !this._edits.has(key))) {
      input.value = this._edits.get(key) ?? (confirmed === null ? "" : String(confirmed));
    }
    input.disabled = confirmed === null || pending;
    button.disabled = input.disabled || !this._edits.has(key);
    button.textContent = pending ? labels.saving : labels.apply;
    const feedbackText = message ? labels[message] : "";
    if (feedback.textContent !== feedbackText) feedback.textContent = feedbackText;
    feedback.classList.toggle("error", message === "failed" || message === "invalid");
  }

  async _apply(point) {
    const key = this._key(point);
    const entityId = this._config?.[key];
    const input = this._controls[point].input;
    const value = input.valueAsNumber;
    if (!entityId || this._pending.has(key) || this._number(this._entity(key)?.state) === null) return;
    if (!input.validity.valid || !Number.isFinite(value)) {
      this._messages.set(key, "invalid");
      this._update(point);
      return;
    }

    this._pending.add(key);
    this._messages.delete(key);
    this._update(point);
    try {
      await this._hass.callService("number", "set_value", { entity_id: entityId, value });
      if (this._config?.[key] === entityId) {
        this._edits.delete(key);
        this._messages.set(key, "saved");
      }
    } catch {
      if (this._config?.[key] === entityId) this._messages.set(key, "failed");
    } finally {
      this._pending.delete(key);
      this._update(point);
    }
  }

  _curve() {
    const start = this._entity(this._key("start"));
    const end = this._entity(this._key("end"));
    const startTarget = this._number(start?.state);
    const endTarget = this._number(end?.state);
    const startOutdoor = this._reference(start);
    const endOutdoor = this._reference(end);
    const unit = end?.attributes?.unit_of_measurement || "°C";
    const returnCelsius = this._number(end?.attributes?.curve_return_temperature);
    const returnTarget = unit === "°F" ? this._fahrenheit(returnCelsius) : returnCelsius;
    const exponent = this._number(end?.attributes?.curve_exponent);
    if ([startTarget, endTarget, startOutdoor, endOutdoor, returnTarget, exponent].includes(null)
      || startOutdoor === endOutdoor || exponent <= 0) return null;
    return { startTarget, endTarget, startOutdoor, endOutdoor, returnTarget, exponent, unit };
  }

  _render(force = false) {
    const labels = this._labels();
    const title = this._config?.title || labels.title;
    this._title.textContent = title;
    this._tabs.setAttribute("aria-label", labels.tabs);
    this._panel.setAttribute("aria-labelledby", `${this._mode}-tab`);
    for (const [mode, button] of Object.entries(this._tabButtons)) {
      const active = this._mode === mode;
      button.setAttribute("aria-selected", String(active));
      button.tabIndex = active ? 0 : -1;
      button.querySelector("span").textContent = labels[mode];
    }
    for (const point of REMKO_CURVE_POINTS) this._update(point, force);
    this._legendSupply.textContent = labels.supply;
    this._legendReturn.textContent = labels.return;
    this._empty.textContent = labels.unavailable;
    const curve = this._curve();
    this._canvas.hidden = !curve;
    this._legend.hidden = !curve;
    this._empty.hidden = Boolean(curve);
    const signature = JSON.stringify([curve, labels]);
    if (this._graphData === signature) return;
    this._graphData = signature;
    if (curve) {
      this._canvas.setAttribute("aria-label",
        `${labels[this._mode]}. ${labels.start} ${this._format(curve.startTarget)} ${curve.unit}, `
        + `${labels.end} ${this._format(curve.endTarget)} ${curve.unit}. `
        + `${labels.return} ${this._format(curve.returnTarget)} ${curve.unit}.`);
    }
    this._draw();
  }

  _draw() {
    const curve = this._curve();
    const canvas = this._canvas;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!curve || width < 100 || height < 100) return;
    const { startTarget, endTarget, startOutdoor, endOutdoor, returnTarget, exponent, unit } = curve;
    const scale = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.scale(scale, scale);

    const styles = getComputedStyle(this);
    const color = (name, fallback) => styles.getPropertyValue(name).trim() || fallback;
    const labels = this._labels();
    const primary = color("--primary-color", "#168ab2");
    const secondary = color("--accent-color", "#b55f2e");
    const grid = color("--divider-color", "#dce5eb");
    const text = color("--secondary-text-color", "#50616b");
    const font = styles.fontFamily || "system-ui";
    const left = 39;
    const right = width - 18;
    const top = 27;
    const bottom = height - 46;
    const samples = Array.from({ length: 61 }, (_, index) => {
      const ratio = index / 60;
      const difference = endTarget - returnTarget;
      const supply = ((endTarget + returnTarget) / 2 - startTarget)
        * Math.pow(ratio, 1 / exponent) + startTarget + difference / 2 * ratio;
      return [supply, supply - difference * ratio];
    });
    const temperatures = samples.flat();
    const lowest = Math.min(...temperatures);
    const highest = Math.max(...temperatures);
    const range = Math.max(highest - lowest, 4);
    const step = Math.max(1, Math.ceil(range / 4));
    const minimum = Math.floor((lowest - 0.25 * step) / step) * step;
    const maximum = Math.ceil((highest + 0.25 * step) / step) * step;
    const x = (ratio) => left + ratio * (right - left);
    const y = (temperature) => bottom - (temperature - minimum) / (maximum - minimum) * (bottom - top);

    ctx.font = `12px ${font}`;
    ctx.fillStyle = text;
    ctx.strokeStyle = grid;
    ctx.textAlign = "left";
    ctx.fillText(`${labels.water} (${unit})`, left, 15);
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    for (let temperature = minimum; temperature <= maximum; temperature += step) {
      const lineY = y(temperature);
      ctx.beginPath();
      ctx.moveTo(left, lineY);
      ctx.lineTo(right, lineY);
      ctx.stroke();
      ctx.fillText(this._format(temperature), left - 7, lineY);
    }
    ctx.textAlign = "center";
    for (let tick = 0; tick <= 4; tick++) {
      const ratio = tick / 4;
      const lineX = x(ratio);
      ctx.beginPath();
      ctx.moveTo(lineX, top);
      ctx.lineTo(lineX, bottom);
      ctx.stroke();
      ctx.fillText(this._format(startOutdoor + ratio * (endOutdoor - startOutdoor)), lineX, bottom + 12);
    }
    ctx.fillText(`${labels.outdoor} (${unit})`, (left + right) / 2, height - 12);

    for (const [index, stroke] of [primary, secondary].entries()) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = index === 0 ? 3 : 2;
      ctx.setLineDash(index === 0 ? [] : [7, 5]);
      ctx.beginPath();
      for (const [stepIndex, values] of samples.entries()) {
        const pointX = x(stepIndex / (samples.length - 1));
        const pointY = y(values[index]);
        if (stepIndex === 0) ctx.moveTo(pointX, pointY);
        else ctx.lineTo(pointX, pointY);
      }
      ctx.stroke();
    }
    ctx.fillStyle = primary;
    for (const [ratio, temperature] of [[0, startTarget], [1, endTarget]]) {
      ctx.beginPath();
      ctx.arc(x(ratio), y(temperature), 4, 0, Math.PI * 2);
      ctx.fill();
    }
  }
}

if (!customElements.get("remko-curve-card")) {
  customElements.define("remko-curve-card", RemkoCurveCard);
}
window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "remko-curve-card")) {
  window.customCards.push({
    type: "remko-curve-card",
    name: "Remko heating and cooling curves",
    description: "View and adjust the Remko heating and cooling curves.",
  });
}
