const REMKO_CURVE_LABELS = {
  de: {
    title: "Remko Heiz- und Kühlkurve",
    tabs: "Kurve auswählen",
    heating: "Heizen",
    cooling: "Kühlen",
    supply: "Vorlauf",
    outdoor: "Außentemperatur",
    supplyTemperature: "Vorlauftemperatur",
    start: "Fußpunkt",
    end: "Endpunkt",
    mode: "Regelung",
    curve: "Kurve",
    fixed: "Festwert",
    target: "Vorlauf Soll",
    above: "darüber",
    below: "darunter",
    matches: "stimmt überein",
    actual: "Vorlauf Ist",
    outside: "außerhalb des Diagramms",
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
    outdoor: "Outdoor temperature",
    supplyTemperature: "Supply temperature",
    start: "Start point",
    end: "End point",
    mode: "Control mode",
    curve: "Curve",
    fixed: "Fixed setpoint",
    target: "Flow target",
    above: "above",
    below: "below",
    matches: "matches",
    actual: "Flow actual",
    outside: "outside the chart range",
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
const REMKO_CURVE_NUMBERS = [...REMKO_CURVE_POINTS, "fixed"];
const REMKO_CURVE_OPTIONS = ["curve", "fixed"];
const REMKO_CURVE_TELEMETRY = ["outdoor_temperature", "flow_target", "flow_actual"];
const REMKO_CURVE_GRID_STEP = 5;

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
          --curve-target: #df44a6;
          --curve-actual: #e2464a;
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
        button:focus-visible, input:focus-visible, select:focus-visible {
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
        .legend-target::before, .legend-actual::before {
          width: 9px;
          height: 9px;
          border-radius: 50%;
          border: 1px solid var(--secondary-text-color, #50616b);
        }
        .legend-target::before { background: var(--curve-target); }
        .legend-actual::before { background: var(--curve-actual); }
        .legend-outside { width: 100%; text-align: center; }
        .comparison {
          margin: 10px 0 0;
          padding: 8px 10px;
          border-radius: 8px;
          background: var(--curve-soft);
          text-align: center;
          font-size: 0.875rem;
        }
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
          align-content: start;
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
        .value input, .value select {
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
        .value select { min-width: 100px; max-width: 100%; }
        .entry button {
          min-height: 44px;
          border: 1px solid var(--curve-line);
          border-radius: 7px;
          padding: 6px 10px;
          background: var(--card-background-color, #fff);
          color: var(--primary-text-color, #23343e);
          font-weight: 600;
        }
        button:disabled, input:disabled, select:disabled { opacity: 0.58; cursor: default; }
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
              <span class="legend-item legend-target" hidden></span>
              <span class="legend-item legend-actual" hidden></span>
              <span class="legend-outside" hidden></span>
            </div>
            <div class="comparison" hidden></div>
            <div class="empty" role="status" hidden></div>
          </div>
          <div class="controls">${REMKO_CURVE_NUMBERS.map((point) => `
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
            </form>`).join("")}
            <form id="mode-form" hidden>
              <label for="mode-select"></label>
              <div class="entry">
                <div class="value"><select id="mode-select"></select></div>
                <button type="submit"></button>
              </div>
              <div class="feedback" aria-live="polite"></div>
            </form>
          </div>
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
    this._legendTarget = root.querySelector(".legend-target");
    this._legendActual = root.querySelector(".legend-actual");
    this._legendOutside = root.querySelector(".legend-outside");
    this._comparison = root.querySelector(".comparison");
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
    this._controls = Object.fromEntries(REMKO_CURVE_NUMBERS.map((point) => {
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
        form,
        input,
        label: form.querySelector("label"),
        button: form.querySelector("button"),
        conditions: root.getElementById(`${point}-conditions`),
        current: root.getElementById(`${point}-current`),
        feedback: form.querySelector(".feedback"),
      }];
    }));
    this._modeForm = root.getElementById("mode-form");
    this._modeSelect = root.getElementById("mode-select");
    this._modeButton = this._modeForm.querySelector("button");
    this._modeFeedback = this._modeForm.querySelector(".feedback");
    this._modeForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const key = this._key("mode");
      if (!this._modeButton.disabled) {
        this._submit(key, "select", "select_option", { option: this._modeSelect.value });
      }
    });
    this._modeSelect.addEventListener("change", () => {
      const key = this._key("mode");
      this._edits.set(key, this._modeSelect.value);
      this._messages.delete(key);
      this._updateMode();
    });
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
      for (const [field, domain] of [["mode", "select"], ["fixed", "number"]]) {
        const key = `${mode}_${field}`;
        if (config[key] !== undefined && !new RegExp(`^${domain}\\.[a-z0-9_]+$`).test(config[key])) {
          throw new Error(`${key}: expected a Home Assistant ${domain} entity ID`);
        }
      }
    }
    for (const key of REMKO_CURVE_TELEMETRY) {
      if (config[key] !== undefined && !/^[a-z0-9_]+\.[a-z0-9_]+$/.test(config[key])) {
        throw new Error(`${key}: expected a Home Assistant entity ID`);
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

  _temperature(key, unit, fallbackCelsius = null) {
    const entity = this._entity(key);
    const configuredValue = this._number(entity?.state);
    const value = configuredValue ?? this._number(fallbackCelsius);
    const sourceUnit = configuredValue === null
      ? "°C" : entity.attributes?.unit_of_measurement || "°C";
    if (value === null || sourceUnit === unit) return value;
    if (sourceUnit === "°F") return (value - 32) * 5 / 9;
    return unit === "°F" ? this._fahrenheit(value) : value;
  }

  _update(point, force = false) {
    const labels = this._labels();
    const key = this._key(point);
    const entity = this._entity(key);
    const confirmed = this._number(entity?.state);
    const attributes = entity?.attributes || {};
    const unit = attributes.unit_of_measurement || "°C";
    const reference = this._reference(entity);
    const { input, button, conditions, current, feedback, label } = this._controls[point];
    const pending = this._pending.has(key);

    label.textContent = labels[point];
    conditions.hidden = point === "fixed";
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
    this._updateFeedback(feedback, key);
  }

  _updateMode() {
    const key = this._key("mode");
    const labels = this._labels();
    const entity = this._entity(key);
    const attributes = entity?.attributes || {};
    const optionLabels = attributes.option_labels || {};
    const rawOptions = Array.isArray(attributes.options) ? attributes.options : [];
    const options = [["", "–"]];
    for (const option of REMKO_CURVE_OPTIONS) {
      const label = optionLabels[option] || labels[option];
      const rawValue = rawOptions.find((raw) => raw === option || raw === label);
      if (rawValue) options.push([rawValue, label]);
    }

    this._modeForm.hidden = !this._config?.[key];
    this._modeForm.querySelector("label").textContent = labels.mode;
    const signature = JSON.stringify(options);
    if (signature !== this._modeOptions) {
      this._modeSelect.replaceChildren(...options.map(([value, name]) => {
        const option = new Option(name, value);
        option.disabled = !value;
        return option;
      }));
      this._modeOptions = signature;
    }
    const confirmed = options.some(([value]) => value === entity?.state) ? entity.state : "";
    const draft = this._edits.get(key);
    this._modeSelect.value = options.some(([value]) => value === draft) ? draft : confirmed;
    const pending = this._pending.has(key);
    this._modeSelect.disabled = !confirmed || pending;
    this._modeButton.disabled = this._modeSelect.disabled
      || !this._modeSelect.value || this._modeSelect.value === confirmed;
    this._modeButton.textContent = pending ? labels.saving : labels.apply;
    this._updateFeedback(this._modeFeedback, key);
  }

  _updateFeedback(feedback, key) {
    const labels = this._labels();
    const message = this._messages.get(key);
    const feedbackText = message ? labels[message] : "";
    if (feedback.textContent !== feedbackText) feedback.textContent = feedbackText;
    feedback.classList.toggle("error", message === "failed" || message === "invalid");
  }

  async _apply(point) {
    const key = this._key(point);
    const input = this._controls[point].input;
    const value = input.valueAsNumber;
    if (input.disabled) return;
    if (!input.validity.valid || !Number.isFinite(value)) {
      this._messages.set(key, "invalid");
      this._update(point);
      return;
    }
    await this._submit(key, "number", "set_value", { value });
  }

  async _submit(key, domain, service, data) {
    const entityId = this._config?.[key];
    if (!entityId || this._pending.has(key)) return;
    this._pending.add(key);
    this._messages.delete(key);
    this._render();
    try {
      await this._hass.callService(domain, service, { entity_id: entityId, ...data });
      if (this._config?.[key] === entityId) {
        this._edits.delete(key);
        this._messages.set(key, "saved");
      }
    } catch {
      if (this._config?.[key] === entityId) this._messages.set(key, "failed");
    } finally {
      this._pending.delete(key);
      this._render();
    }
  }

  _confirmedControlMode() {
    const mode = this._entity(this._key("mode"));
    return REMKO_CURVE_OPTIONS.find((option) =>
      mode?.state === option
      || (mode?.state && mode.state === mode.attributes?.option_labels?.[option]));
  }

  _curve() {
    const start = this._entity(this._key("start"));
    const end = this._entity(this._key("end"));
    const startTarget = this._number(start?.state);
    const endTarget = this._number(end?.state);
    const startOutdoor = this._reference(start);
    const endOutdoor = this._reference(end);
    const isFixed = this._confirmedControlMode() === "fixed";
    const fixedEntity = this._entity(this._key("fixed"));
    const unit = end?.attributes?.unit_of_measurement
      || fixedEntity?.attributes?.unit_of_measurement || "°C";
    const fixedTarget = isFixed ? this._temperature(this._key("fixed"), unit) : null;
    const returnCelsius = this._number(end?.attributes?.curve_return_temperature);
    const returnTarget = unit === "°F" ? this._fahrenheit(returnCelsius) : returnCelsius;
    const exponent = this._number(end?.attributes?.curve_exponent);
    if (isFixed ? fixedTarget === null
      : ([startTarget, endTarget, startOutdoor, endOutdoor, returnTarget, exponent].includes(null)
        || startOutdoor === endOutdoor || exponent <= 0)) return null;
    const axisStartCelsius = 20;
    const axisEndCelsius = this._mode === "heating" ? -20 : 65;
    const axisStepCelsius = Math.sign(axisEndCelsius - axisStartCelsius) * REMKO_CURVE_GRID_STEP;
    const celsiusTicks = Array.from({
      length: (axisEndCelsius - axisStartCelsius) / axisStepCelsius + 1,
    }, (_, index) => axisStartCelsius + index * axisStepCelsius);
    const ticks = unit === "°F" ? celsiusTicks.map((value) => this._fahrenheit(value)) : celsiusTicks;
    const axisStart = ticks[0];
    const axisEnd = ticks[ticks.length - 1];
    const outdoor = this._temperature("outdoor_temperature", unit,
      end?.attributes?.live_outdoor_temperature ?? start?.attributes?.live_outdoor_temperature);
    const target = this._temperature("flow_target", unit,
      end?.attributes?.live_flow_target ?? start?.attributes?.live_flow_target);
    const actual = this._temperature("flow_actual", unit);
    return {
      startTarget, endTarget, startOutdoor, endOutdoor, returnTarget, exponent, unit,
      axisStart, axisEnd, ticks, outdoor, target, actual, fixedTarget,
    };
  }

  _supplyTemperature(curve, outdoor) {
    if (curve.fixedTarget !== null) return curve.fixedTarget;

    const { startOutdoor, endOutdoor, startTarget, endTarget, returnTarget, exponent } = curve;
    const ratio = Math.max(0, (startOutdoor - outdoor) / (startOutdoor - endOutdoor));
    const difference = endTarget - returnTarget;
    return ((endTarget + returnTarget) / 2 - startTarget)
      * Math.pow(ratio, 1 / exponent) + startTarget + difference / 2 * ratio;
  }

  _updateComparison(curve, outdoorsInView, labels) {
    this._comparison.hidden = !outdoorsInView || curve.target === null;
    if (this._comparison.hidden) return;

    const reference = this._supplyTemperature(curve, curve.outdoor);
    const referenceLabel = curve.fixedTarget === null ? labels.curve : labels.fixed;
    const delta = curve.target - reference;
    const magnitude = Math.round(Math.abs(delta) * 10) / 10;
    const differenceUnit = curve.unit === "°F" ? "°F" : "K";
    const difference = magnitude === 0 ? labels.matches
      : `${this._format(magnitude)} ${differenceUnit} ${delta > 0 ? labels.above : labels.below}`;
    this._comparison.textContent = `${referenceLabel} ${this._format(Math.round(reference * 10) / 10)} ${curve.unit} · ${labels.target} ${difference}`;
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
    const controlMode = this._confirmedControlMode();
    for (const point of REMKO_CURVE_NUMBERS) {
      this._controls[point].form.hidden = point === "fixed"
        ? controlMode === "curve" || !this._config?.[this._key(point)]
        : controlMode === "fixed";
      this._update(point, force);
    }
    this._updateMode();
    this._empty.textContent = labels.unavailable;
    const curve = this._curve();
    const fixed = curve?.fixedTarget != null;
    this._legendSupply.textContent = fixed ? labels.fixed : labels.supply;
    const outdoorsInView = curve?.outdoor != null
      && (curve.outdoor - curve.axisStart) / (curve.axisEnd - curve.axisStart) >= 0
      && (curve.outdoor - curve.axisStart) / (curve.axisEnd - curve.axisStart) <= 1;
    for (const [element, key] of [[this._legendTarget, "target"], [this._legendActual, "actual"]]) {
      element.hidden = curve?.[key] == null;
      if (!element.hidden) element.textContent = `${labels[key]} ${this._format(curve[key])} ${curve.unit}`;
    }
    this._legendOutside.hidden = curve?.outdoor == null || outdoorsInView;
    if (!this._legendOutside.hidden) {
      this._legendOutside.textContent = `${labels.outdoor} ${this._format(curve.outdoor)} ${curve.unit} (${labels.outside})`;
    }
    this._updateComparison(curve, outdoorsInView, labels);
    this._canvas.hidden = !curve;
    this._legend.hidden = !curve;
    this._empty.hidden = Boolean(curve);
    const signature = JSON.stringify([curve, labels]);
    if (this._graphData === signature) return;
    this._graphData = signature;
    if (curve) {
      const description = fixed
        ? `${labels.fixed} ${this._format(curve.fixedTarget)} ${curve.unit}.`
        : `${labels.start} ${this._format(curve.startTarget)} ${curve.unit}, `
          + `${labels.end} ${this._format(curve.endTarget)} ${curve.unit}.`;
      const markers = ["outdoor", "target", "actual"]
        .filter((key) => curve[key] !== null)
        .map((key) => {
          const suffix = key === "outdoor" && !outdoorsInView ? ` (${labels.outside})` : "";
          return `${labels[key]} ${this._format(curve[key])} ${curve.unit}${suffix}.`;
        }).join(" ");
      this._canvas.setAttribute("aria-label", `${labels[this._mode]}. ${description} ${markers}`.trim());
    }
    this._draw();
  }

  _draw() {
    const curve = this._curve();
    const canvas = this._canvas;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!curve || width < 100 || height < 100) return;
    const { startTarget, endTarget, startOutdoor, endOutdoor, unit, axisStart, axisEnd,
      ticks, outdoor, target, actual, fixedTarget } = curve;
    const scale = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.scale(canvas.width / width, canvas.height / height);

    const styles = getComputedStyle(this);
    const color = (name, fallback) => styles.getPropertyValue(name).trim() || fallback;
    const labels = this._labels();
    const primary = color("--primary-color", "#168ab2");
    const targetColor = color("--curve-target", "#df44a6");
    const actualColor = color("--curve-actual", "#e2464a");
    const grid = color("--divider-color", "#dce5eb");
    const text = color("--secondary-text-color", "#50616b");
    const font = styles.fontFamily || "system-ui";
    const leftMargin = 39;
    const topMargin = 27;
    const availableWidth = width - leftMargin - 18;
    const availableHeight = height - topMargin - 46;
    const samples = Array.from({ length: 61 }, (_, index) => {
      const sampleOutdoor = axisStart + (axisEnd - axisStart) * index / 60;
      return this._supplyTemperature(curve, sampleOutdoor);
    });
    const outdoorRatio = (outdoor - axisStart) / (axisEnd - axisStart);
    const markers = outdoor !== null && outdoorRatio >= 0 && outdoorRatio <= 1
      ? [[target, targetColor, 7], [actual, actualColor, 4]].filter(([value]) => value !== null)
      : [];
    const temperatures = [...samples, ...markers.map(([value]) => value)];
    const lowest = Math.min(...temperatures);
    const highest = Math.max(...temperatures);
    const step = Math.abs(ticks[1] - ticks[0]);
    const origin = unit === "°F" ? 32 : 0;
    const lowestTick = Math.floor((lowest - origin - 0.25 * step) / step);
    const highestTick = Math.ceil((highest - origin + 0.25 * step) / step);
    const dataIntervals = highestTick - lowestTick;
    if (!Number.isSafeInteger(dataIntervals) || dataIntervals < 1) return;

    const outdoorIntervals = ticks.length - 1;
    const fullWidthCellSize = availableWidth / outdoorIntervals;
    // Fit more of the temperature scale in the space instead of stretching the grid.
    const extraIntervals = Math.max(0, Math.floor(availableHeight / fullWidthCellSize) - dataIntervals);
    const intervals = dataIntervals + extraIntervals;
    const minimum = origin + (lowestTick - Math.floor(extraIntervals / 2)) * step;
    const cellSize = Math.min(fullWidthCellSize, availableHeight / intervals);
    const plotWidth = outdoorIntervals * cellSize;
    const plotHeight = intervals * cellSize;
    const left = leftMargin + (availableWidth - plotWidth) / 2;
    const right = left + plotWidth;
    const top = topMargin + (availableHeight - plotHeight) / 2;
    const bottom = top + plotHeight;
    const verticalLabelStride = Math.ceil(16 / cellSize);
    const x = (ratio) => left + ratio * plotWidth;
    const y = (temperature) => bottom - (temperature - minimum) * cellSize / step;

    ctx.font = `12px ${font}`;
    ctx.fillStyle = text;
    ctx.strokeStyle = grid;
    ctx.textAlign = "left";
    ctx.fillText(`${labels.supplyTemperature} (${unit})`, left, 15);
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    // At most one grid line per pixel if a source supplies an extreme reading.
    const verticalGridStride = Math.ceil(1 / cellSize);
    for (let index = 0; index <= intervals; index += verticalGridStride) {
      const temperature = minimum + index * step;
      const lineY = y(temperature);
      ctx.beginPath();
      ctx.moveTo(left, lineY);
      ctx.lineTo(right, lineY);
      ctx.stroke();
      if (index % verticalLabelStride === 0) {
        ctx.fillText(this._format(temperature), left - 7, lineY);
      }
    }
    ctx.textAlign = "center";
    const tickLabels = ticks.map((tick) => this._format(tick));
    const labelWidth = Math.max(...tickLabels.map((label) => ctx.measureText(label).width));
    const horizontalLabelStride = Math.ceil((labelWidth + 6) / cellSize);
    for (const [index, tick] of ticks.entries()) {
      const ratio = (tick - axisStart) / (axisEnd - axisStart);
      const lineX = x(ratio);
      ctx.beginPath();
      ctx.moveTo(lineX, top);
      ctx.lineTo(lineX, bottom);
      ctx.stroke();
      if (index === outdoorIntervals
        || (index % horizontalLabelStride === 0 && outdoorIntervals - index >= horizontalLabelStride)) {
        ctx.fillText(tickLabels[index], lineX, bottom + 12);
      }
    }
    ctx.fillText(`${labels.outdoor} (${unit})`, (left + right) / 2, height - 12);

    ctx.strokeStyle = primary;
    ctx.lineWidth = 3;
    ctx.beginPath();
    for (const [index, temperature] of samples.entries()) {
      const pointX = x(index / (samples.length - 1));
      const pointY = y(temperature);
      if (index === 0) ctx.moveTo(pointX, pointY);
      else ctx.lineTo(pointX, pointY);
    }
    ctx.stroke();
    ctx.fillStyle = primary;
    const anchors = fixedTarget === null ? [[startOutdoor, startTarget], [endOutdoor, endTarget]] : [];
    for (const [reference, temperature] of anchors) {
      const ratio = (reference - axisStart) / (axisEnd - axisStart);
      if (ratio < 0 || ratio > 1) continue;
      ctx.beginPath();
      ctx.arc(x(ratio), y(temperature), 4, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.strokeStyle = text;
    ctx.lineWidth = 1;
    for (const [value, fill, radius] of markers) {
      ctx.fillStyle = fill;
      ctx.beginPath();
      ctx.arc(x(outdoorRatio), y(value), radius, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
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
