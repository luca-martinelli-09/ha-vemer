const LEVELS = ["T1", "T2", "T3"];
const DAYS = 7;
const HOURS = 24;
// Meno del lato più corto di una cella, così il trascinamento non ne salta.
const DRAG_STEP = 8;

const STRINGS = {
  it: {
    title: "Programma settimanale",
    program: "Programma",
    active: "in uso",
    level: "Livello da applicare",
    hint: "Scegli un livello, poi trascina sulle ore. Da tastiera: frecce per muoverti, 1-3 per il livello.",
    readOnly: "Programma predefinito: sola lettura.",
    save: "Salva",
    cancel: "Annulla",
    saving: "Salvataggio…",
    saved: "Programma salvato.",
    temperatures: "Temperature T1-T3",
    temperaturesHint: "Valgono per tutti i programmi di questa stagione.",
    temperaturesSaved: "Temperature salvate.",
    unavailable: "Termostato non disponibile.",
    empty: "Nessun programma da mostrare per questa stagione.",
    cardDescription: "Modifica i programmi settimanali del termostato",
  },
  en: {
    title: "Weekly program",
    program: "Program",
    active: "in use",
    level: "Level to apply",
    hint: "Pick a level, then drag over the hours. Keyboard: arrows to move, 1-3 for the level.",
    readOnly: "Default program: read-only.",
    save: "Save",
    cancel: "Cancel",
    saving: "Saving…",
    saved: "Program saved.",
    temperatures: "T1-T3 temperatures",
    temperaturesHint: "They apply to every program of this season.",
    temperaturesSaved: "Temperatures saved.",
    unavailable: "Thermostat unavailable.",
    empty: "No programs to show for this season.",
    cardDescription: "Edit the weekly programs of the thermostat",
  },
};

const STYLE = `
  :host { display: block; }
  .body { container-type: inline-size; padding: 0 16px 16px; }
  .row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; margin-bottom: 12px; }
  [hidden] { display: none !important; }
  select, button.action {
    font: inherit; min-height: 40px; padding: 0 12px; border-radius: 8px;
    color: var(--primary-text-color); background: var(--card-background-color);
    border: 1px solid var(--divider-color);
  }
  button.action { cursor: pointer; }
  button.primary { color: var(--text-primary-color); background: var(--primary-color); border-color: var(--primary-color); }
  :disabled { opacity: 0.5; cursor: default; }
  fieldset { border: 0; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 8px; }
  legend { padding: 0; margin-bottom: 4px; color: var(--secondary-text-color); }
  fieldset label { position: relative; cursor: pointer; }
  fieldset input { position: absolute; opacity: 0; }
  fieldset span { display: block; padding: 8px 12px; border-radius: 8px; color: #111; border: 2px solid transparent; }
  fieldset input:checked + span { border-color: var(--primary-text-color); font-weight: 600; }
  [data-level="T1"] { background: #a5cdf5; }
  [data-level="T2"] { background: #fbd34d; }
  [data-level="T3"] { background: #f98b3c; }
  details { margin-bottom: 12px; }
  summary { cursor: pointer; min-height: 32px; align-content: center; }
  form label { display: flex; align-items: center; gap: 8px; }
  input[type="number"] {
    font: inherit; width: 5em; min-height: 40px; box-sizing: border-box; padding: 0 8px; border-radius: 8px;
    color: var(--primary-text-color); background: var(--card-background-color); border: 1px solid var(--divider-color);
  }
  .grid { display: grid; gap: 1px; grid-template-columns: auto repeat(24, minmax(0, 1fr)); user-select: none; }
  .label { font-size: 11px; color: var(--secondary-text-color); text-align: center; align-self: center; }
  .hour { grid-row: 1; grid-column: calc(var(--hour) + 2); }
  .day { grid-row: calc(var(--day) + 2); grid-column: 1; padding-right: 8px; text-align: left; }
  .cell {
    grid-row: calc(var(--day) + 2); grid-column: calc(var(--hour) + 2);
    height: 28px; min-width: 0; padding: 0; border: 0; border-radius: 2px;
    font-family: inherit; font-size: 12px; line-height: 1; color: #111; cursor: pointer; touch-action: none;
  }
  .readonly .cell { cursor: default; touch-action: auto; }
  .cell:focus-visible, select:focus-visible, summary:focus-visible, input[type="number"]:focus-visible, button.action:focus-visible, fieldset input:focus-visible + span {
    outline: 3px solid var(--primary-color); outline-offset: 1px; z-index: 1;
  }
  .note { color: var(--secondary-text-color); margin: 12px 0; font-size: 14px; }
  .error { color: var(--error-color); }
  /* Su schermi stretti i giorni diventano colonne, così le celle restano toccabili. */
  @container (max-width: 560px) {
    .grid { --transposed: 1; grid-template-columns: auto repeat(7, minmax(0, 1fr)); }
    .hour { grid-row: calc(var(--hour) + 2); grid-column: 1; padding-right: 8px; }
    .day { grid-row: 1; grid-column: calc(var(--day) + 2); padding: 0; text-align: center; }
    .cell { grid-row: calc(var(--hour) + 2); grid-column: calc(var(--day) + 2); }
  }
`;

const copyWeek = (week) => week.map((day) => [...day]);

class VemerProgramCard extends HTMLElement {
  #config;
  #hass;
  #entityKey;
  #data = null;
  #programId = null;
  #week = null;
  #level = "T2";
  #dirty = false;
  #temperaturesDirty = false;
  #expectedTemperatures = null;
  #busy = false;
  #dragPoint = null;
  #message = "";
  #failed = false;
  #cells = [];

  static getConfigForm() {
    const selector = { entity: { domain: "climate", integration: "vemer" } };
    return { schema: [{ name: "entity", required: true, selector }] };
  }

  static getStubConfig(hass) {
    const entity = Object.values(hass.entities).find(
      (entry) =>
        entry.platform === "vemer" && entry.entity_id.startsWith("climate."),
    );
    return { entity: entity?.entity_id ?? "" };
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return { columns: "full", min_columns: 6 };
  }

  setConfig(config) {
    if (!config.entity?.startsWith("climate.")) {
      throw new Error("entity: climate.…");
    }
    this.#config = config;
    this.#entityKey = undefined;
    this.#dirty = false;
    this.#temperaturesDirty = false;
    if (this.#hass) this.hass = this.#hass;
  }

  set hass(hass) {
    this.#hass = hass;
    if (!this.shadowRoot) this.#build();
    const state = hass.states[this.#config.entity];
    const { preset_modes, preset_mode } = state?.attributes ?? {};
    const available = state !== undefined && state.state !== "unavailable";
    const key = JSON.stringify([available, preset_modes, preset_mode]);
    // Le modifiche non salvate hanno la precedenza: ricarica dopo Salva o Annulla.
    const editing = this.#dirty || this.#temperaturesDirty || this.#busy;
    if (key === this.#entityKey || editing) return;
    this.#entityKey = key;
    this.#load();
  }

  get #program() {
    return this.#data?.programs.find(({ id }) => id === this.#programId);
  }

  get #editable() {
    return Boolean(this.#program?.editable) && !this.#busy;
  }

  #text(key) {
    const language = this.#hass.language?.startsWith("it") ? "it" : "en";
    return STRINGS[language][key];
  }

  #call(service, data, returnResponse = false) {
    return this.#hass.callWS({
      type: "call_service",
      domain: "vemer",
      service,
      service_data: data,
      target: { entity_id: this.#config.entity },
      return_response: returnResponse,
    });
  }

  async #load() {
    const { entity } = this.#config;
    try {
      const { response } = await this.#call("get_programs", {}, true);
      if (entity !== this.#config.entity) return;
      const data = response?.[entity] ?? null;
      if (this.#dirty && data) {
        // Conserva gli orari non salvati e aggiorna solo le temperature.
        this.#data = { ...this.#data, temperatures: data.temperatures };
        this.#update();
        return;
      }
      this.#data = data;
      this.#show(this.#data ? "" : this.#text("unavailable"));
    } catch (error) {
      this.#data = null;
      this.#show(error.message, true);
    }
    const programs = this.#data?.programs ?? [];
    if (this.#data && programs.length === 0) this.#show(this.#text("empty"));
    if (!this.#program) {
      const active = programs.find(
        ({ id }) => id === this.#data.active_program_id,
      );
      this.#programId = (active ?? programs[0])?.id ?? null;
    }
    this.#reset();
  }

  #saveProgram() {
    const data = {
      program_id: this.#programId,
      week: this.#week,
      expected_week: this.#program.week,
    };
    return this.#save("save_program", data, "saved", () => {
      this.#dirty = false;
    });
  }

  #saveTemperatures() {
    const changed = this.#temperatureInputs.filter(
      (input) => input.value !== input.defaultValue,
    );
    if (!changed.length || !changed.every((input) => input.reportValidity())) {
      return;
    }
    const data = { expected_temperatures: this.#expectedTemperatures };
    for (const input of changed) data[input.name] = input.valueAsNumber;
    this.#save("set_temperatures", data, "temperaturesSaved", () => {
      this.#temperaturesDirty = false;
    });
  }

  async #save(service, data, doneKey, onSaved) {
    this.#busy = true;
    this.#show(this.#text("saving"));
    this.#update();
    try {
      await this.#call(service, data);
      onSaved();
      await this.#load();
      this.#show(this.#text(doneKey));
    } catch (error) {
      this.#show(error.message, true);
    } finally {
      this.#busy = false;
      this.#update();
    }
  }

  get #temperatureInputs() {
    return [...this.shadowRoot.querySelectorAll("form input")];
  }

  #show(message, failed = false) {
    this.#message = message;
    this.#failed = failed;
  }

  #reset() {
    this.#dirty = false;
    this.#week = this.#program ? copyWeek(this.#program.week) : null;
    this.#update();
  }

  #paint(cell, level = this.#level) {
    if (!cell || !this.#editable) return;
    const { day, hour } = cell.dataset;
    if (this.#week[day][hour] === level) return;
    this.#week[day][hour] = level;
    this.#dirty = true;
    this.#show("");
    this.#update();
  }

  #paintTo({ clientX: x, clientY: y }) {
    const [startX, startY] = this.#dragPoint;
    const distance = Math.hypot(x - startX, y - startY);
    const steps = Math.max(1, Math.ceil(distance / DRAG_STEP));
    for (let step = 1; step <= steps; step++) {
      const element = this.shadowRoot.elementFromPoint(
        startX + ((x - startX) * step) / steps,
        startY + ((y - startY) * step) / steps,
      );
      this.#paint(element?.closest(".cell"));
    }
    this.#dragPoint = [x, y];
  }

  #focus(cell) {
    for (const other of this.#cells) other.tabIndex = other === cell ? 0 : -1;
    cell.focus();
  }

  #onKey(event) {
    const cell = event.target.closest(".cell");
    if (!cell || event.ctrlKey || event.metaKey || event.altKey) return;
    const level = LEVELS[Number(event.key) - 1];
    if (level) {
      this.#paint(cell, level);
      return;
    }
    const moves = {
      ArrowUp: [-1, 0],
      ArrowDown: [1, 0],
      ArrowLeft: [0, -1],
      ArrowRight: [0, 1],
    };
    const move = moves[event.key];
    if (!move) return;
    event.preventDefault();
    const grid = getComputedStyle(event.currentTarget);
    const transposed = grid.getPropertyValue("--transposed").trim() === "1";
    const [days, hours] = transposed ? [move[1], move[0]] : move;
    const day = Number(cell.dataset.day) + days;
    const hour = Number(cell.dataset.hour) + hours;
    if (day < 0 || day >= DAYS || hour < 0 || hour >= HOURS) return;
    this.#focus(this.#cells[day * HOURS + hour]);
  }

  #build() {
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="body">
          <div class="content">
            <div class="row"><label><span class="program-label"></span> <select></select></label></div>
            <fieldset class="row"><legend></legend></fieldset>
            <details>
              <summary></summary>
              <p class="note temperatures-hint"></p>
              <form class="row" novalidate>
                <button class="action primary save-temperatures"></button>
                <button type="button" class="action cancel-temperatures"></button>
              </form>
            </details>
            <div class="grid" role="group"></div>
            <p class="note hint"></p>
            <div class="row actions">
              <button type="button" class="action primary save"></button>
              <button type="button" class="action cancel"></button>
            </div>
          </div>
          <div class="note message" role="status"></div>
        </div>
      </ha-card>`;
    const $ = (selector) => root.querySelector(selector);
    $("ha-card").header = this.#text("title");
    $(".program-label").textContent = this.#text("program");
    $("legend").textContent = this.#text("level");
    $(".save").textContent = this.#text("save");
    $(".cancel").textContent = this.#text("cancel");
    $("summary").textContent = this.#text("temperatures");
    $(".temperatures-hint").textContent = this.#text("temperaturesHint");
    $(".save-temperatures").textContent = this.#text("save");
    $(".cancel-temperatures").textContent = this.#text("cancel");

    for (const level of LEVELS) {
      const label = document.createElement("label");
      const input = document.createElement("input");
      const text = document.createElement("span");
      Object.assign(input, { type: "radio", name: "level", value: level });
      input.checked = level === this.#level;
      input.addEventListener("change", () => {
        this.#level = level;
      });
      text.dataset.level = level;
      label.append(input, text);
      $("fieldset").append(label);

      const field = document.createElement("label");
      const number = document.createElement("input");
      Object.assign(number, {
        type: "number",
        name: level.toLowerCase(),
        min: 5,
        max: 35,
        step: 0.1,
        required: true,
      });
      field.append(level, number, "°C");
      $(".save-temperatures").before(field);
    }
    $("form").addEventListener("input", () => {
      this.#temperaturesDirty = true;
      this.#update();
    });
    $("form").addEventListener("submit", (event) => {
      event.preventDefault();
      this.#saveTemperatures();
    });
    $(".cancel-temperatures").addEventListener("click", () => {
      this.#temperaturesDirty = false;
      this.#show("");
      this.#load();
    });

    this.#buildGrid($(".grid"));
    $("select").addEventListener("change", (event) => {
      this.#programId = Number(event.target.value);
      this.#show("");
      this.#reset();
    });
    $(".save").addEventListener("click", () => this.#saveProgram());
    $(".cancel").addEventListener("click", () => {
      this.#dirty = false;
      this.#load();
    });
  }

  #buildGrid(grid) {
    grid.setAttribute("aria-label", this.#text("title"));
    const addLabel = (kind, index, text) => {
      const label = document.createElement("div");
      label.className = `label ${kind}`;
      label.style.setProperty(`--${kind}`, index);
      label.textContent = text;
      label.ariaHidden = "true";
      grid.append(label);
    };
    for (let hour = 0; hour < HOURS; hour++) addLabel("hour", hour, hour);
    for (let day = 0; day < DAYS; day++) {
      addLabel("day", day, this.#dayName(day, "short"));
      for (let hour = 0; hour < HOURS; hour++) {
        const cell = document.createElement("button");
        cell.type = "button";
        cell.className = "cell";
        cell.tabIndex = this.#cells.length === 0 ? 0 : -1;
        Object.assign(cell.dataset, { day, hour });
        cell.style.setProperty("--day", day);
        cell.style.setProperty("--hour", hour);
        this.#cells.push(cell);
        grid.append(cell);
      }
    }
    grid.addEventListener("pointerdown", (event) => {
      const cell = event.target.closest(".cell");
      if (!cell || event.button !== 0 || !this.#editable) return;
      event.preventDefault();
      grid.setPointerCapture(event.pointerId);
      this.#dragPoint = [event.clientX, event.clientY];
      this.#focus(cell);
      this.#paint(cell);
    });
    grid.addEventListener("pointermove", (event) => {
      if (this.#dragPoint) this.#paintTo(event);
    });
    grid.addEventListener("lostpointercapture", () => {
      this.#dragPoint = null;
    });
    // Invio e Spazio generano un click.
    grid.addEventListener("click", (event) =>
      this.#paint(event.target.closest(".cell")),
    );
    grid.addEventListener("keydown", (event) => this.#onKey(event));
  }

  #dayName(day, weekday) {
    // Il 1° gennaio 2024 era un lunedì, il giorno 1 di Vemer.
    return new Date(2024, 0, 1 + day).toLocaleDateString(this.#hass.language, {
      weekday,
    });
  }

  #temperature(level) {
    const value = this.#data?.temperatures[level];
    if (value == null) return "";
    return ` ${value.toLocaleString(this.#hass.language)} °C`;
  }

  #update() {
    const $ = (selector) => this.shadowRoot.querySelector(selector);
    const program = this.#program;
    const readOnly = program && !program.editable;
    $(".content").hidden = !program;
    $(".message").textContent = this.#message;
    $(".message").classList.toggle("error", this.#failed);
    if (!program) return;

    $("select").replaceChildren(
      ...this.#data.programs.map(({ id, name }) => {
        const active = id === this.#data.active_program_id;
        const text = active ? `${name} (${this.#text("active")})` : name;
        return new Option(text, id, false, id === this.#programId);
      }),
    );
    $("select").disabled = this.#dirty || this.#busy;
    $("fieldset").hidden = readOnly;
    $(".actions").hidden = readOnly;
    $(".hint").textContent = this.#text(readOnly ? "readOnly" : "hint");
    $(".grid").classList.toggle("readonly", !this.#editable);
    $(".save").disabled = !this.#dirty || this.#busy;
    $(".cancel").disabled = !this.#dirty || this.#busy;
    if (!this.#temperaturesDirty) {
      this.#expectedTemperatures = this.#data.temperatures;
      for (const input of this.#temperatureInputs) {
        const value = this.#data.temperatures[input.name.toUpperCase()];
        input.defaultValue = value ?? "";
        input.value = input.defaultValue;
      }
    }
    for (const input of this.#temperatureInputs) input.disabled = this.#busy;
    const idle = !this.#temperaturesDirty || this.#busy;
    $(".save-temperatures").disabled = idle;
    $(".cancel-temperatures").disabled = idle;
    for (const text of this.shadowRoot.querySelectorAll("fieldset span")) {
      const { level } = text.dataset;
      text.textContent = `${level}${this.#temperature(level)}`;
    }
    for (const cell of this.#cells) {
      const { day, hour } = cell.dataset;
      const level = this.#week[day][hour];
      cell.dataset.level = level;
      cell.textContent = level.slice(1);
      cell.ariaLabel = `${this.#dayName(Number(day), "long")} ${hour.padStart(2, "0")}:00, ${level}${this.#temperature(level)}`;
    }
  }
}

if (!customElements.get("vemer-program-card")) {
  customElements.define("vemer-program-card", VemerProgramCard);
  const language = navigator.language.startsWith("it") ? "it" : "en";
  window.customCards = window.customCards ?? [];
  window.customCards.push({
    type: "vemer-program-card",
    name: `Vemer: ${STRINGS[language].title.toLowerCase()}`,
    description: STRINGS[language].cardDescription,
  });
}
