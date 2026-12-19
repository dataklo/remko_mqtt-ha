const REMKO_HK1_SCHEDULES = ["1784", "1943", "1944"];

class RemkoTimeprogramCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._timeprogram = null;
    this._original_timeprogram = null;
    this._dirty = false;
    this._saving = false;
    this._feedback = "";
    this._new_slots = {};
    this._collapsed = false;
    this._localize = null;
  }

  setConfig(config) {
    if (typeof config.entity !== "string" || !config.entity.startsWith("sensor.")) {
      throw new Error("Select a REMKO time program sensor.");
    }
    if (this.config?.entity !== config.entity) {
      this._timeprogram = null;
      this._original_timeprogram = null;
      this._dirty = false;
      this._feedback = "";
    }
    this.config = config;
    this.render();
  }

  set hass(hass) {
    if (!this._localize) {
      this._localize = new Localization(hass);
    } else {
      this._localize.language = hass?.language || this._localize.language;
    }

    const oldState = this._hass?.states?.[this.config?.entity];
    const newState = hass.states[this.config?.entity];
    this._hass = hass;
    if (oldState === newState && this._timeprogram) return;
    if (!this._dirty && !this._saving) this._timeprogram = null;
    this.render();
  }

  getTheme() {
    const s = getComputedStyle(this);
    const g = (v, f) => s.getPropertyValue(v)?.trim() || f;
    return {
      bg: g("--card-background-color", "#fff"),
      text: g("--primary-text-color", "#111"),
      divider: g("--divider-color", "#ccc"),
      primary: g("--primary-color", "#2196F3"),
      success: g("--success-color", "#4CAF50"),
      error: g("--error-color", "#E53935"),
      radius: g("--ha-card-border-radius", "12px"),
      shadow: g("--ha-card-box-shadow", "var(--mdc-elevation-z2)"),
    };
  }

  getCardTitle() {
    if (this.config?.title) {
      return this.config.title;
    }
    if (!this._hass || !this.config?.entity) return "Remko Zeitplan";
    const entity = this._hass.states[this.config.entity];
    return entity?.attributes?.friendly_name || this.config.entity;
  }

  statusLabel(on) {
    const code = this._hass.states[this.config.entity]?.attributes?.remko_code;
    const hk1 = REMKO_HK1_SCHEDULES.includes(code);
    return this._localize._(hk1 ? (on ? "normal" : "reduced") : (on ? "on" : "off"));
  }

  render() {
    if (!this._hass || !this.config?.entity) return;
    const confirmed = this._hass.states[this.config.entity]?.attributes?.timeprogram;
    if (!this._timeprogram && !confirmed) {
      this.shadowRoot.innerHTML = "<ha-card><div style='padding:16px'></div></ha-card>";
      this.shadowRoot.querySelector("div").textContent = this._localize._("waiting");
      return;
    }

    if (!this._timeprogram) {
      this._timeprogram = structuredClone(confirmed);
      this._original_timeprogram = structuredClone(this._timeprogram);
      for (let d of ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]) {
        this._new_slots[d] = [];
      }
    }

    const theme = this.getTheme();

    this.shadowRoot.innerHTML = `
      <ha-card>
        <style>
          :host {
            display: block;
            color: ${theme.text};
            font-family: "Roboto", sans-serif;
          }
          h2 { margin: 0; font-size: 20px; overflow-wrap: anywhere; }
          h3 { margin: 0; font-size: 16px; }
          .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 16px;
          }
          .header-title {
            display: flex;
            align-items: center;
            gap: 12px;
            flex: 1;
            min-width: 0;
          }
          .collapse-btn {
            background: none;
            border: none;
            cursor: pointer;
            color: var(--secondary-text-color, #999);
            font-size: 20px;
            padding: 4px 8px;
            display: flex;
            align-items: center;
            transition: transform 0.3s ease, color 0.3s ease;
          }
          .collapse-btn:hover {
            color: ${theme.primary};
          }
          .collapse-btn.collapsed {
            transform: rotate(180deg);
          }
          .timeprogram {
            padding: 0 16px 16px;
            display: flex;
            flex-direction: column;
            gap: 12px;
          }
          .day {
            background: ${theme.bg};
            border: 1px solid ${theme.divider};
            border-radius: ${theme.radius};
            box-shadow: ${theme.shadow};
            padding: 12px;
            transition: max-height 0.3s ease, opacity 0.3s ease, padding 0.3s ease;
            max-height: 1000px;
            opacity: 1;
            overflow: hidden;
          }
          .day.collapsed {
            padding: 8px 12px;
            max-height: 60px;
            opacity: 0.8;
          }
          .day-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
            transition: margin-bottom 0.3s ease;
          }
          .day.collapsed .day-header {
            margin-bottom: 0;
          }
          .day-title { flex: 1; }
          .day-count {
            font-size: 12px;
            color: var(--secondary-text-color, #999);
            margin-right: 12px;
          }
          .bar {
            display: flex;
            height: 8px;
            background: ${theme.divider};
            border-radius: 4px;
            overflow: hidden;
            margin: 8px 0;
            transition: margin 0.3s ease;
          }
          .day.collapsed .bar {
            margin: 4px 0;
          }
          .slot { flex: 1; }
          .slot.on { background: ${theme.primary}; }
          .slot.off { background: ${theme.error}; }
          .timeslot {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: var(--ha-card-background, ${theme.bg});
            border: 2px solid ${theme.divider};
            border-radius: 6px;
            padding: 8px 10px;
            font-size: 13px;
            margin-bottom: 6px;
          }
          .timeslot.new-on {
            border-color: ${theme.success};
            background: var(--ha-card-background, ${theme.bg});
          }
          .timeslot.new-off {
            border-color: ${theme.error};
            background: var(--ha-card-background, ${theme.bg});
          }
          .timeslot-content {
            display: flex;
            align-items: center;
            flex: 1;
            gap: 8px;
          }
          .timeslot-time {
            flex: 1;
          }
          .timeslot-actions {
            display: flex;
            align-items: center;
            gap: 8px;
          }
          .status {
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 11px;
            font-weight: bold;
            color: white;
          }
          .status.on { background: ${theme.success}; }
          .status.off { background: ${theme.error}; }
          .footer {
            display: flex;
            justify-content: flex-end;
            flex-wrap: wrap;
            gap: 8px;
            padding: 8px 16px 16px;
          }
          .feedback {
            color: var(--secondary-text-color, #666);
            margin: 0 16px 12px;
          }
          .feedback:empty { display: none; }
          ha-icon {
            color: var(--secondary-text-color);
            cursor: pointer;
            font-size: 22px;
          }
          ha-icon:hover {
            color: ${theme.primary};
          }
          ha-icon.delete {
            font-size: 20px;
          }
          .day-content {
            display: block;
          }
          .day.collapsed .day-content {
            display: none;
          }
        </style>

        <div class="header">
          <div class="header-title">
            <h2></h2>
          </div>
          <button class="collapse-btn ${this._collapsed ? 'collapsed' : ''}" id="collapse-btn">${this._collapsed ? '▼' : '▲'}</button>
        </div>

        <div class="timeprogram" id="timeprogram">
          ${this.renderDays()}
        </div>

        <div class="footer">
          <ha-button variant="brand" appearance="plain" id="cancel" ${this._saving || !this._dirty ? "disabled" : ""}>${this._localize._("cancel")}</ha-button>
          <ha-button variant="brand" appearance="accent" id="save" ${this._saving || !this._dirty || !confirmed ? "disabled" : ""}>${this._localize._("save")}</ha-button>
        </div>
        <p class="feedback" role="status"></p>
      </ha-card>
    `;

    this.shadowRoot.querySelector("h2").textContent = this.getCardTitle();
    this.shadowRoot.querySelector(".feedback").textContent = this._saving
      ? this._localize._("saving") : this._feedback;
    this.shadowRoot.querySelector("#save").addEventListener("click", () => this.saveTimeprogram());
    this.shadowRoot.querySelector("#cancel").addEventListener("click", () => this.cancelTimeprogram());
    this.shadowRoot.querySelector("#collapse-btn").addEventListener("click", () => this.toggleCollapse());
    this.shadowRoot.querySelectorAll(".add").forEach(btn =>
      btn.addEventListener("click", e => this.addTimeslot(e.target.dataset.day))
    );
    this.shadowRoot.querySelectorAll(".delete").forEach(btn =>
      btn.addEventListener("click", e => this.deleteTimeslot(e.target.dataset.day, parseInt(e.target.dataset.index)))
    );
  }

  toggleCollapse() {
    this._collapsed = !this._collapsed;
    const timeprogram = this.shadowRoot.querySelector("#timeprogram");
    const btn = this.shadowRoot.querySelector("#collapse-btn");

    timeprogram.querySelectorAll(".day").forEach(day => {
      if (this._collapsed) {
        day.classList.add("collapsed");
      } else {
        day.classList.remove("collapsed");
      }
    });

    btn.classList.toggle("collapsed");
    btn.textContent = this._collapsed ? '▼' : '▲';
  }

  renderDays() {
    const dayNames = this._localize.getDayNames();
    return Object.entries(dayNames)
      .map(([key, label]) => {
        const data = this._timeprogram[key] || { timeslots: [] };
        const sorted = (data.timeslots || []).slice().sort((a, b) => this.timeToMinutes(a.start) - this.timeToMinutes(b.start));

        return `
          <div class="day ${this._collapsed ? 'collapsed' : ''}">
            <div class="day-header">
              <h3 class="day-title">${label}</h3>
              <span class="day-count">${sorted.length}</span>
              <ha-icon icon="mdi:plus-circle-outline" class="add" data-day="${key}"></ha-icon>
            </div>
            <div class="bar">${this.renderBar(sorted)}</div>
            <div class="day-content">
              ${sorted.length > 0
                ? sorted.map((ts, i) => {
                    const isNew = this.isTimeslotNew(key, ts);
                    const borderClass = isNew ? (ts.on ? 'new-on' : 'new-off') : '';
                    return `
                      <div class="timeslot ${borderClass}">
                        <div class="timeslot-content">
                          <span class="timeslot-time">${ts.start} - ${ts.stop === "00:00" ? "24:00" : ts.stop}${isNew ? ' 🟢 ' + this._localize._("new") : ''}</span>
                        </div>
                        <div class="timeslot-actions">
                          <span class="status ${ts.on ? 'on' : 'off'}">${this.statusLabel(ts.on)}</span>
                          <ha-icon icon="mdi:delete-outline" class="delete" data-day="${key}" data-index="${i}"></ha-icon>
                        </div>
                      </div>
                    `;
                  }).join("")
                : '<div style="color: var(--secondary-text-color, #999); font-size: 13px;">' + this._localize._("noData") + '</div>'
              }
            </div>
          </div>`;
      })
      .join("");
  }

  renderBar(timeslots) {
    const slots = Array.from({ length: 96 }, (_, i) => {
      const active = timeslots.find(ts => {
        const s = this.getSlotFromTime(ts.start);
        let e = this.getSlotFromTime(ts.stop);
        if (e === 0) e = 96;
        return i >= s && i < e;
      });
      return `<div class="slot ${active ? (active.on ? "on" : "off") : ""}"></div>`;
    });
    return slots.join("");
  }

  getSlotFromTime(time) {
    const [h, m] = time.split(":").map(Number);
    return h * 4 + m / 15;
  }

  timeToMinutes(t) {
    const [h, m] = t.split(":").map(Number);
    return h * 60 + m;
  }

  isTimeslotNew(day, slot) {
    if (!this._new_slots[day]) return false;
    return this._new_slots[day].some(s =>
      s.start === slot.start && s.stop === slot.stop && s.on === slot.on
    );
  }

  trackNewSlots(day, slot) {
    if (!this._new_slots[day]) this._new_slots[day] = [];
    const exists = this._new_slots[day].some(s =>
      s.start === slot.start && s.stop === slot.stop && s.on === slot.on
    );
    if (!exists) {
      this._new_slots[day].push({ start: slot.start, stop: slot.stop, on: slot.on });
    }
  }

  async addTimeslot(day) {
    if (this._saving) return;
    const entityId = this.config.entity;
    const start = await this.showTimeDialog(this._localize._("selectStartTime"), "08:00");
    if (!start) return;
    const stop = await this.showTimeDialog(this._localize._("selectEndTime"), "12:00", start);
    if (!stop) return;
    const on = await this.showOnOffDialog();
    if (on === null || this._saving || this.config.entity !== entityId || !this._timeprogram) return;

    if (!this._timeprogram[day]) this._timeprogram[day] = { timeslots: [] };

    const newSlot = { start, stop, on };
    this.trackNewSlots(day, newSlot);

    this._timeprogram[day].timeslots.push(newSlot);
    this._timeprogram[day].timeslots = this.cleanAndMergeTimeprogram(this._timeprogram[day].timeslots);

    this._dirty = true;
    this.render();
  }

  cleanAndMergeTimeprogram(timeslots) {
    const slots = Array(96).fill(null);
    for (const range of timeslots) {
      slots.fill(range.on, this.getSlotFromTime(range.start), this.getSlotFromTime(range.stop) || 96);
    }

    const format = (slot) => {
      const hours = String(Math.floor(slot / 4) % 24).padStart(2, "0");
      const minutes = String(slot % 4 * 15).padStart(2, "0");
      return `${hours}:${minutes}`;
    };
    const result = [];
    let start = 0;
    for (let index = 1; index <= slots.length; index += 1) {
      const on = slots[start];
      if (slots[index] === on) continue;
      if (on !== null) result.push({ start: format(start), stop: format(index), on });
      start = index;
    }
    return result;
  }

  async showTimeDialog(title, defaultTime = "08:00", minStart = null) {
    return new Promise(resolve => {
      const maxHour = minStart ? 24 : 23;
      const dialog = document.createElement("ha-dialog");
      dialog.open = true;
      dialog.heading = title;
      dialog.style.setProperty("--mdc-dialog-min-width", "330px");
      dialog.style.setProperty("--mdc-dialog-max-width", "360px");
      dialog.style.setProperty("--mdc-dialog-max-height", "420px");

      const [defH, defM] = defaultTime.split(":").map(Number);
      let minHour = 0;
      let minMinute = 0;
      if (minStart) {
        const [minH, minM] = minStart.split(":").map(Number);
        minHour = minH;
        minMinute = minM;
      }

      const wrapper = document.createElement("div");
      wrapper.innerHTML = `
        <style>
          .time-picker-container {
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 16px;
            margin: 16px 0;
            padding: 0 16px;
          }
          .time-unit {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 8px;
          }
          .time-input {
            width: 60px;
            padding: 8px;
            font-size: 36px;
            text-align: center;
            font-family: 'Courier New', monospace;
            color: var(--primary-text-color, #111);
            background: var(--ha-card-background, #fff);
            border: 1px solid var(--divider-color, #ccc);
            border-radius: 6px;
          }
          .time-input::-webkit-outer-spin-button,
          .time-input::-webkit-inner-spin-button {
            -webkit-appearance: none;
            margin: 0;
          }
          .time-input[type=number] {
            -moz-appearance: textfield;
          }
          .chevron-button {
            width: 48px;
            height: 48px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            color: var(--primary-color, #2196F3);
            background: transparent;
            border: none;
            padding: 0;
            font-size: 28px;
          }
          .chevron-button:hover {
            opacity: 0.7;
          }
          .chevron-button:disabled {
            opacity: 0.3;
            cursor: not-allowed;
          }
          .separator {
            font-size: 36px;
            font-weight: 300;
            height: 48px;
            display: flex;
            align-items: center;
            margin: 0 8px;
          }
          .button-row {
            display: flex;
            justify-content: center;
            gap: 12px;
            margin-top: 8px;
            padding: 0;
          }
        </style>
        <div class="time-picker-container">
          <div class="time-unit">
            <button class="chevron-button" id="hour-up">▲</button>
            <input class="time-input" id="hour-input" type="number" min="0" max="${maxHour}" value="${String(defH).padStart(2, "0")}" />
            <button class="chevron-button" id="hour-down">▼</button>
          </div>
          <div class="separator">:</div>
          <div class="time-unit">
            <button class="chevron-button" id="minute-up">▲</button>
            <input class="time-input" id="minute-input" type="number" min="0" max="59" step="15" value="${String(defM).padStart(2, "0")}" />
            <button class="chevron-button" id="minute-down">▼</button>
          </div>
        </div>
        <div class="button-row">
          <ha-button variant="brand" appearance="plain" id="cancel">${this._localize._("cancel")}</ha-button>
          <ha-button variant="brand" appearance="accent" id="ok">OK</ha-button>
        </div>
      `;
      dialog.appendChild(wrapper);
      document.body.appendChild(dialog);

      const hourInput = wrapper.querySelector("#hour-input");
      const minuteInput = wrapper.querySelector("#minute-input");
      const hourUpBtn = wrapper.querySelector("#hour-up");
      const hourDownBtn = wrapper.querySelector("#hour-down");
      const minuteUpBtn = wrapper.querySelector("#minute-up");
      const minuteDownBtn = wrapper.querySelector("#minute-down");

      const updateButtonStates = () => {
        const currentHour = parseInt(hourInput.value) || 0;
        const currentMinute = parseInt(minuteInput.value) || 0;
        const currentTimeMinutes = currentHour * 60 + currentMinute;
        const minTimeMinutes = minHour * 60 + minMinute;

        const oneHourBack = (currentHour - 1 + 24) % 24;
        const oneHourBackMinutes = oneHourBack * 60 + currentMinute;
        hourDownBtn.disabled = minStart && oneHourBackMinutes <= minTimeMinutes;

        let oneMinuteBackMinutes = currentTimeMinutes - 15;
        if (oneMinuteBackMinutes < 0) oneMinuteBackMinutes += 24 * 60;
        minuteDownBtn.disabled = minStart && oneMinuteBackMinutes <= minTimeMinutes;
        hourUpBtn.disabled = currentHour >= maxHour;
        minuteUpBtn.disabled = currentHour === 24;
      };

      hourUpBtn.addEventListener("click", () => {
        let h = parseInt(hourInput.value) || 0;
        h = Math.min(h + 1, maxHour);
        if (h === 24) minuteInput.value = "00";
        hourInput.value = String(h).padStart(2, "0");
        updateButtonStates();
      });

      hourDownBtn.addEventListener("click", () => {
        let h = parseInt(hourInput.value) || 0;
        h = h === 0 ? 23 : h - 1;
        hourInput.value = String(h).padStart(2, "0");
        updateButtonStates();
      });

      minuteUpBtn.addEventListener("click", () => {
        let m = parseInt(minuteInput.value) || 0;
        if (m === 45) {
          m = 0;
          let h = parseInt(hourInput.value) || 0;
          h = Math.min(h + 1, maxHour);
          hourInput.value = String(h).padStart(2, "0");
        } else {
          m += 15;
        }
        minuteInput.value = String(m).padStart(2, "0");
        updateButtonStates();
      });

      minuteDownBtn.addEventListener("click", () => {
        let m = parseInt(minuteInput.value) || 0;
        let h = parseInt(hourInput.value) || 0;
        if (m === 0) {
          m = 45;
          h = h === 0 ? 23 : h - 1;
        } else {
          m -= 15;
        }
        hourInput.value = String(h).padStart(2, "0");
        minuteInput.value = String(m).padStart(2, "0");
        updateButtonStates();
      });

      hourInput.addEventListener("change", updateButtonStates);
      minuteInput.addEventListener("change", updateButtonStates);
      updateButtonStates();

      wrapper.querySelector("#ok").addEventListener("click", () => {
        const h = Number(hourInput.value);
        const m = Number(minuteInput.value);
        if (!hourInput.value || !minuteInput.value
          || !Number.isInteger(h) || h < 0 || h > maxHour
          || ![0, 15, 30, 45].includes(m) || (h === 24 && m !== 0)) {
          alert(this._localize._("quarterHour"));
          return;
        }
        const time = `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
        if (minStart && this.timeToMinutes(time) <= this.timeToMinutes(minStart)) {
          alert(this._localize._("mustAfter"));
          return;
        }
        dialog.close();
        resolve(time);
      });

      wrapper.querySelector("#cancel").addEventListener("click", () => {
        dialog.close();
        resolve(null);
      });

      dialog.addEventListener("closed", () => {
        dialog.remove();
      });
    });
  }

  async showOnOffDialog() {
    return new Promise(resolve => {
      const dialog = document.createElement("ha-dialog");
      dialog.open = true;
      dialog.heading = this._localize._("selectStatus");
      dialog.style.setProperty("--mdc-dialog-min-width", "300px");
      dialog.style.setProperty("--mdc-dialog-max-width", "330px");
      dialog.style.setProperty("--mdc-dialog-max-height", "280px");

      const wrapper = document.createElement("div");
      wrapper.innerHTML = `
        <style>
          .status-options {
            display: flex;
            flex-direction: column;
            gap: 12px;
            margin: 16px auto;
            max-width: 150px;
          }
          .status-button {
            padding: 14px 20px;
            font-size: 16px;
            border: 2px solid var(--divider-color, #ccc);
            border-radius: 6px;
            background: var(--ha-card-background, #fff);
            color: var(--primary-text-color, #111);
            cursor: pointer;
            transition: all 0.3s ease;
            text-align: center;
          }
          .status-button:hover {
            border-color: var(--primary-color, #2196F3);
            background: rgba(33, 150, 243, 0.05);
          }
          .status-button.on {
            background: var(--success-color, #4CAF50);
            color: white;
            border-color: var(--success-color, #4CAF50);
          }
          .status-button.off {
            background: var(--error-color, #E53935);
            color: white;
            border-color: var(--error-color, #E53935);
          }
          .button-row {
            display: flex;
            justify-content: center;
            gap: 12px;
            margin-top: 8px;
            padding: 0;
          }
        </style>
        <div class="status-options">
          <button class="status-button on" id="btn-on">${this.statusLabel(true)}</button>
          <button class="status-button off" id="btn-off">${this.statusLabel(false)}</button>
        </div>
        <div class="button-row">
          <ha-button variant="brand" appearance="plain" id="cancel">${this._localize._("cancel")}</ha-button>
          <ha-button variant="brand" appearance="accent" id="ok">OK</ha-button>
        </div>
      `;
      dialog.appendChild(wrapper);
      document.body.appendChild(dialog);

      wrapper.querySelector("#btn-on").addEventListener("click", () => {
        dialog.close();
        resolve(true);
      });

      wrapper.querySelector("#btn-off").addEventListener("click", () => {
        dialog.close();
        resolve(false);
      });

      wrapper.querySelector("#ok").addEventListener("click", () => {
        dialog.close();
        resolve(true);
      });

      wrapper.querySelector("#cancel").addEventListener("click", () => {
        dialog.close();
        resolve(null);
      });

      dialog.addEventListener("closed", () => {
        dialog.remove();
      });
    });
  }

  deleteTimeslot(day, index) {
    if (!this._saving && this._timeprogram[day]) {
      this._timeprogram[day].timeslots.splice(index, 1);
      this._dirty = true;
      this.render();
    }
  }

  async saveTimeprogram() {
    if (this._saving || !this._dirty) return;
    const entityId = this.config.entity;
    const attrs = this._hass.states[entityId]?.attributes;
    if (!attrs?.timeprogram) return;
    const isHK1 = REMKO_HK1_SCHEDULES.includes(attrs.remko_code);
    const cleanedTimeprogram = {};
    for (let day in this._timeprogram) {
      cleanedTimeprogram[day] = {
        timeslots: this._timeprogram[day].timeslots.filter(slot => slot.on)
      };
    }

    let changes = cleanedTimeprogram;
    if (isHK1) {
      changes = Object.fromEntries(Object.entries(cleanedTimeprogram).filter(([day, value]) =>
        JSON.stringify(value) !== JSON.stringify(this._original_timeprogram[day])
      ));
      if (!Object.keys(changes).length) {
        this.cancelTimeprogram();
        return;
      }
      if (Object.keys(changes).some((day) =>
        JSON.stringify(attrs.timeprogram[day]) !== JSON.stringify(this._original_timeprogram[day])
      )) {
        this._feedback = this._localize._("conflict");
        this.render();
        return;
      }
    }

    this._saving = true;
    this.render();
    try {
      await this._hass.callService("remko_mqtt", "update_timeprogram", {
        entity_id: entityId,
        timeprogram: changes,
      });
      if (this.config.entity === entityId) {
        this._original_timeprogram = structuredClone({ ...attrs.timeprogram, ...changes });
        this._timeprogram = structuredClone(this._original_timeprogram);
        this._new_slots = {};
        this._dirty = false;
        this._feedback = this._localize._(isHK1 ? "saved" : "sent");
      }
    } catch (error) {
      if (this.config.entity === entityId) {
        this._feedback = `${this._localize._("failed")} ${error.message || ""}`.trim();
      }
    } finally {
      this._saving = false;
      this.render();
    }
  }

  cancelTimeprogram() {
    if (this._saving) return;
    this._timeprogram = null;
    this._feedback = "";
    this._dirty = false;
    this.render();
  }

  getCardSize() {
    return 6;
  }

  static getStubConfig(hass) {
    const schedule = Object.values(hass?.states || {}).find(
      (state) => state.attributes?.remko_code === "1784"
    );
    return {
      entity: schedule?.entity_id || "sensor.remko_mqtt_timeprogram_dhw_a",
    };
  }

  static getConfigForm() {
    return {
      schema: [
        {
          name: "entity",
          required: true,
          selector: {
            entity: {
              filter: [{ domain: "sensor", integration: "remko_mqtt" }],
              multiple: false
            }
          }
        },
        {
          name: "title",
          selector: {
            text: {
              multiline: false
            }
          }
        }
      ],
      computeLabel: (schema) => {
        const localize = new Localization({ language: "en" });
        switch (schema.name) {
          case "entity":
            return localize._("entity");
          case "title":
            return localize._("title");
          default:
            return undefined;
        }
      }
    };
  }
}

const TRANSLATIONS = {
  en: {
    waiting: "Waiting for the REMKO time program.",
    saving: "Saving time program…",
    saved: "Heat pump confirmed the time program.",
    sent: "Time program sent.",
    failed: "Time program could not be saved.",
    conflict: "The time program changed on the heat pump. Discard the draft and try again.",
    quarterHour: "Choose a time in 15-minute increments.",
    normal: "Normal",
    reduced: "Reduced / off",
    entity: "Entity (required)",
    title: "Card title (optional)",
    noData: "No time slots",
    monday: "Monday",
    tuesday: "Tuesday",
    wednesday: "Wednesday",
    thursday: "Thursday",
    friday: "Friday",
    saturday: "Saturday",
    sunday: "Sunday",
    cancel: "Cancel",
    save: "Save",
    on: "ON",
    off: "OFF",
    new: "NEW",
    selectStartTime: "Select start time",
    selectEndTime: "Select end time",
    selectStatus: "Select status",
    startTime: "Start time",
    endTime: "End time",
    mustAfter: "End time must be after start time!",
  },
  de: {
    waiting: "Warte auf das REMKO-Zeitprogramm.",
    saving: "Zeitprogramm wird gespeichert …",
    saved: "Die Wärmepumpe hat das Zeitprogramm bestätigt.",
    sent: "Zeitprogramm gesendet.",
    failed: "Zeitprogramm konnte nicht gespeichert werden.",
    conflict: "Die Wärmepumpe hat das Zeitprogramm geändert. Verwirf den Entwurf und versuche es erneut.",
    quarterHour: "Wähle eine Uhrzeit in 15-Minuten-Schritten.",
    normal: "Normal",
    reduced: "Reduziert / Aus",
    entity: "Entität (erforderlich)",
    title: "Kartentitel (optional)",
    noData: "Keine Zeitabschnitte",
    monday: "Montag",
    tuesday: "Dienstag",
    wednesday: "Mittwoch",
    thursday: "Donnerstag",
    friday: "Freitag",
    saturday: "Samstag",
    sunday: "Sonntag",
    cancel: "Abbrechen",
    save: "Speichern",
    on: "AN",
    off: "AUS",
    new: "NEU",
    selectStartTime: "Startzeit wählen",
    selectEndTime: "Endzeit wählen",
    selectStatus: "Status wählen",
    startTime: "Startzeit",
    endTime: "Endzeit",
    mustAfter: "Endzeit muss nach der Startzeit liegen!",
  },
  fr: {
    entity: "Entité (obligatoire)",
    title: "Titre de la carte (optionnel)",
    noData: "Aucun créneau horaire",
    monday: "Lundi",
    tuesday: "Mardi",
    wednesday: "Mercredi",
    thursday: "Jeudi",
    friday: "Vendredi",
    saturday: "Samedi",
    sunday: "Dimanche",
    cancel: "Annuler",
    save: "Enregistrer",
    on: "ON",
    off: "OFF",
    new: "NOUVEAU",
    selectStartTime: "Sélectionner l'heure de début",
    selectEndTime: "Sélectionner l'heure de fin",
    selectStatus: "Sélectionner le statut",
    startTime: "Heure de début",
    endTime: "Heure de fin",
    mustAfter: "L'heure de fin doit être après l'heure de début!",
  },
  es: {
    entity: "Entidad (requerida)",
    title: "Título de la tarjeta (opcional)",
    noData: "Sin franjas horarias",
    monday: "Lunes",
    tuesday: "Martes",
    wednesday: "Miércoles",
    thursday: "Jueves",
    friday: "Viernes",
    saturday: "Sábado",
    sunday: "Domingo",
    cancel: "Cancelar",
    save: "Guardar",
    on: "ON",
    off: "OFF",
    new: "NUEVO",
    selectStartTime: "Seleccionar hora de inicio",
    selectEndTime: "Seleccionar hora de finalización",
    selectStatus: "Seleccionar estado",
    startTime: "Hora de inicio",
    endTime: "Hora de finalización",
    mustAfter: "¡La hora de fin debe ser posterior a la hora de inicio!",
  },
  nl: {
    entity: "Entiteit (vereist)",
    title: "Kaarttitel (optioneel)",
    noData: "Geen tijdsleuven",
    monday: "Maandag",
    tuesday: "Dinsdag",
    wednesday: "Woensdag",
    thursday: "Donderdag",
    friday: "Vrijdag",
    saturday: "Zaterdag",
    sunday: "Zondag",
    cancel: "Annuleren",
    save: "Opslaan",
    on: "AAN",
    off: "UIT",
    new: "NIEUW",
    selectStartTime: "Begintijd selecteren",
    selectEndTime: "Eindtijd selecteren",
    selectStatus: "Status selecteren",
    startTime: "Begintijd",
    endTime: "Eindtijd",
    mustAfter: "Eindtijd moet na starttijd liggen!",
  },
};

class Localization {
  constructor(hass) {
    this.hass = hass;
    this.language = hass?.language || navigator.language?.split("-")[0] || "en";
  }

  t(key, fallback = key) {
    const lang = this.language;
    const translations = TRANSLATIONS[lang];

    if (!translations) {
      return TRANSLATIONS.en[key] || fallback;
    }

    return translations[key] || TRANSLATIONS.en[key] || fallback;
  }

  _(key) {
    return this.t(key);
  }

  setLanguage(lang) {
    if (TRANSLATIONS[lang]) {
      this.language = lang;
    }
  }

  getSupportedLanguages() {
    return Object.keys(TRANSLATIONS);
  }

  getDayNames() {
    return {
      mon: this._("monday"),
      tue: this._("tuesday"),
      wed: this._("wednesday"),
      thu: this._("thursday"),
      fri: this._("friday"),
      sat: this._("saturday"),
      sun: this._("sunday"),
    };
  }
}

if (!customElements.get("remko-timeprogram-card")) {
  customElements.define("remko-timeprogram-card", RemkoTimeprogramCard);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "remko-timeprogram-card")) {
  window.customCards.push({
    type: "remko-timeprogram-card",
    name: "Remko time program",
    preview: true,
    description: "Card for Remko time programs",
  });
}
