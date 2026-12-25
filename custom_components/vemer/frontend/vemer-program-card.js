// Home Assistant sostituisce customElements e HTMLElement mentre si avvia: definita
// prima, la scheda andrebbe persa ("Custom element doesn't exist").
await customElements.whenDefined("home-assistant");

const LEVELS = ["T1", "T2", "T3"];
const DAYS = 7;
const HOURS = 24;
const MIN_TEMP = 5;
const MAX_TEMP = 35;
// Meno del lato più corto di una cella, così il trascinamento non ne salta.
const DRAG_STEP = 8;

const STRINGS = {
  it: {
    title: "Programma settimanale",
    program: "Programma",
    active: "in uso",
    now: "ora corrente",
    season: "Stagione",
    level: "Livello da applicare",
    hint: "Scegli un livello e trascina sulle ore.",
    keyboardHint:
      "Frecce per muoverti; in modifica, 1-3 per scegliere il livello dell'ora.",
    edit: "Modifica",
    readOnly: "I programmi predefiniti sono in sola lettura.",
    copy: "Duplica",
    new: "Nuovo",
    refresh: "Rileggi da Vemer",
    refreshed: "Dati aggiornati.",
    newTitle: "Nuovo programma",
    newText: "Parte dagli orari mostrati ora, poi puoi modificarli.",
    newName: "Nome",
    create: "Crea",
    created: "Programma creato.",
    delete: "Elimina",
    deleteTitle: "Eliminare il programma?",
    deleteText:
      "Verrà eliminato anche dall'account Vemer. Non si può annullare.",
    deleted: "Programma eliminato.",
    temperatures: "Temperature",
    temperaturesHint: "Valgono per tutti i programmi di questa stagione",
    range: `T1, T2 e T3 devono essere tra ${MIN_TEMP} e ${MAX_TEMP} °C.`,
    save: "Salva",
    cancel: "Annulla",
    saved: "Modifiche salvate.",
    seasonTitle: "Cambiare stagione?",
    toSummer: "Il termostato passerà a estate e userà il raffrescamento.",
    toWinter: "Il termostato passerà a inverno e userà il riscaldamento.",
    change: "Cambia",
    unavailable: "Termostato non disponibile.",
    empty: "Nessun programma da mostrare per questa stagione.",
    cardDescription: "Modifica i programmi settimanali del termostato",
  },
  en: {
    title: "Weekly program",
    program: "Program",
    active: "in use",
    now: "current hour",
    season: "Season",
    level: "Level to apply",
    hint: "Pick a level and drag over the hours.",
    keyboardHint:
      "Arrows to move; while editing, 1-3 to set the level of the hour.",
    edit: "Edit",
    readOnly: "Default programs are read-only.",
    copy: "Duplicate",
    new: "New",
    refresh: "Reload from Vemer",
    refreshed: "Data updated.",
    newTitle: "New program",
    newText: "It starts from the schedule shown now, then you can edit it.",
    newName: "Name",
    create: "Create",
    created: "Program created.",
    delete: "Delete",
    deleteTitle: "Delete the program?",
    deleteText:
      "It will be deleted from the Vemer account too. This cannot be undone.",
    deleted: "Program deleted.",
    temperatures: "Temperatures",
    temperaturesHint: "They apply to every program of this season",
    range: `T1, T2 and T3 must be between ${MIN_TEMP} and ${MAX_TEMP} °C.`,
    save: "Save",
    cancel: "Cancel",
    saved: "Changes saved.",
    seasonTitle: "Change season?",
    toSummer: "The thermostat will switch to summer and use cooling.",
    toWinter: "The thermostat will switch to winter and use heating.",
    change: "Change",
    unavailable: "Thermostat unavailable.",
    empty: "No programs to show for this season.",
    cardDescription: "Edit the weekly programs of the thermostat",
  },
};

const STYLE = `
  :host {
    --t1-color: var(--light-blue-color, #03a9f4);
    --t2-color: var(--amber-color, #ffc107);
    --t3-color: var(--deep-orange-color, #ff6f22);
    display: block;
  }
  [hidden] { display: none !important; }
  .header { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 12px 16px 0; }
  h2 { margin: 0; flex: 1; font-size: var(--ha-font-size-l, 16px); font-weight: var(--ha-font-weight-medium, 500); }
  .refresh { --ha-icon-button-size: 36px; }
  .body { container-type: inline-size; display: grid; gap: 16px; padding: 12px 16px 16px; }
  ha-control-select { --control-select-thickness: 40px; --control-select-border-radius: var(--ha-border-radius-lg, 12px); }
  .content { display: grid; gap: 16px; }
  .grid {
    display: grid; row-gap: 4px; user-select: none;
    grid-template-columns: auto repeat(24, minmax(0, 1fr));
  }
  .label { font-size: var(--ha-font-size-xs, 11px); color: var(--secondary-text-color); align-self: center; }
  .hour { grid-row: 1; grid-column: calc(var(--hour) + 2); }
  .hour.odd:not(.current) { visibility: hidden; }
  .day { grid-row: calc(var(--day) + 2); grid-column: 1; padding-right: 12px; }
  .current { color: var(--primary-color); font-weight: var(--ha-font-weight-bold, 700); }
  .cell {
    --radius: var(--ha-border-radius-md, 8px);
    grid-row: calc(var(--day) + 2); grid-column: calc(var(--hour) + 2);
    height: 32px; min-width: 0; margin: 0; padding: 0; border: 0;
    font-family: inherit; font-size: var(--ha-font-size-s, 12px); line-height: 1;
    font-weight: var(--ha-font-weight-medium, 500); text-align: left; white-space: nowrap;
    color: #141414; background: var(--level-color); cursor: pointer; touch-action: none;
  }
  .cell[data-level="T1"] { --level-color: var(--t1-color); }
  .cell[data-level="T2"] { --level-color: var(--t2-color); }
  .cell[data-level="T3"] { --level-color: var(--t3-color); }
  .start { position: relative; z-index: 1; margin-left: 1px; padding-left: 6px; border-radius: var(--radius) 0 0 var(--radius); }
  .end { margin-right: 1px; border-top-right-radius: var(--radius); border-bottom-right-radius: var(--radius); }
  .start.end { padding: 0; overflow: hidden; text-align: center; }
  .cell:not(.start) { margin-left: -0.5px; box-shadow: inset 1px 0 rgb(0 0 0 / 12%); }
  /* Doppio bordo, chiaro e scuro: si vede su tutti i livelli e in entrambi i temi. */
  .cell.now { position: relative; z-index: 1; overflow: visible; }
  .cell.now::after {
    content: ""; position: absolute; inset: 0; pointer-events: none;
    border: 2px solid #141414; border-radius: 6px; outline: 2px solid #fff; outline-offset: -4px;
  }
  .readonly .cell { cursor: default; touch-action: auto; }
  .cell:focus-visible { outline: 2px solid var(--primary-text-color); outline-offset: 1px; z-index: 2; }
  .footer { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .edit { margin-left: auto; }
  .delete { margin-right: auto; }
  .hint { margin: 0; color: var(--secondary-text-color); font-size: var(--ha-font-size-s, 12px); }
  ha-expansion-panel { --expansion-panel-summary-padding: 8px 16px; --expansion-panel-content-padding: 0 16px; }
  .temperatures { display: block; padding: 16px 0; }
  .actions { display: flex; justify-content: flex-end; gap: 8px; }
  @container (max-width: 760px) {
    .start.end { font-size: 0; }
  }
  /* Su schermi stretti i giorni diventano colonne, così le celle restano toccabili. */
  @container (max-width: 560px) {
    .grid { --transposed: 1; column-gap: 4px; row-gap: 0; grid-template: auto repeat(24, 26px) / auto repeat(7, minmax(0, 1fr)); }
    .hour { grid-row: calc(var(--hour) + 2); grid-column: 1; padding-right: 8px; text-align: right; }
    .day { grid-row: 1; grid-column: calc(var(--day) + 2); padding: 0 0 4px; text-align: center; }
    .cell { grid-row: calc(var(--hour) + 2); grid-column: calc(var(--day) + 2); height: auto; align-self: stretch; text-align: center; }
    .start { margin: 1px 0 0; padding: 0; border-radius: var(--radius) var(--radius) 0 0; }
    .cell:not(.start) { margin: -0.5px 0 0; box-shadow: inset 0 1px rgb(0 0 0 / 12%); }
    .end:not(.start) { margin: -0.5px 0 1px; border-radius: 0 0 var(--radius) var(--radius); }
    .start.end { margin: 1px 0; border-radius: var(--radius); font-size: var(--ha-font-size-s, 12px); }
  }
`;

const copyWeek = (week) => week.map((day) => [...day]);

/** Carica i componenti di Home Assistant, che arrivano solo quando servono. */
async function loadComponents() {
  const helpers = await window.loadCardHelpers();
  const needed = ["ha-form", "ha-expansion-panel", "ha-alert"];
  if (!needed.every((name) => customElements.get(name))) {
    helpers.createCardElement({ type: "entities", entities: [] });
    await customElements.whenDefined("hui-entities-card");
    await customElements.get("hui-entities-card").getConfigElement();
  }
  return helpers;
}

class VemerProgramCard extends HTMLElement {
  #config;
  #hass;
  #entityKey;
  #helpers = null;
  #data = null;
  #programId = null;
  #week = null;
  #temperatures = {};
  #level = "T2";
  #weekDirty = false;
  #editing = false;
  #busy = false;
  #dragPoint = null;
  #error = "";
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
    this.#discard();
    if (this.#hass) this.hass = this.#hass;
  }

  set hass(hass) {
    this.#hass = hass;
    if (!this.shadowRoot) this.#build();
    for (const form of this.shadowRoot.querySelectorAll("ha-form")) {
      form.hass = hass;
    }
    const state = hass.states[this.#config.entity];
    const { preset_modes, preset_mode } = state?.attributes ?? {};
    const season = hass.states[this.#seasonEntity]?.state;
    const key = JSON.stringify([
      state?.state,
      preset_modes,
      preset_mode,
      season,
    ]);
    this.#markNow();
    // Le modifiche non salvate hanno la precedenza: ricarica dopo Salva o Annulla.
    if (key === this.#entityKey || this.#dirty || this.#busy) return;
    this.#entityKey = key;
    this.#load();
  }

  get #program() {
    return this.#data?.programs.find(({ id }) => id === this.#programId);
  }

  get #dirty() {
    return this.#weekDirty || Object.keys(this.#temperatures).length > 0;
  }

  /** Gli orari cambiano solo in modifica: scorrendo col dito non si tocca nulla. */
  get #editable() {
    return this.#editing && Boolean(this.#program?.editable) && !this.#busy;
  }

  /** Blocca ciò che farebbe perdere le modifiche in corso. */
  get #locked() {
    return this.#editing || this.#dirty || this.#busy;
  }

  get #seasonEntity() {
    const { entities } = this.#hass;
    const device = entities[this.#config.entity]?.device_id;
    return Object.values(entities).find(
      (entry) =>
        device &&
        entry.device_id === device &&
        entry.platform === "vemer" &&
        entry.entity_id.startsWith("select."),
    )?.entity_id;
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

  #discard() {
    this.#editing = false;
    this.#weekDirty = false;
    this.#temperatures = {};
  }

  async #load() {
    const { entity } = this.#config;
    this.#error = "";
    try {
      const { response } = await this.#call("get_programs", {}, true);
      if (entity !== this.#config.entity || this.#dirty) return;
      this.#data = response?.[entity] ?? null;
      if (!this.#data) this.#error = this.#text("unavailable");
    } catch (error) {
      this.#data = null;
      this.#error = error.message;
    }
    const programs = this.#data?.programs ?? [];
    if (!this.#program) {
      const active = programs.find(
        ({ id }) => id === this.#data.active_program_id,
      );
      this.#programId = (active ?? programs[0])?.id ?? null;
    }
    this.#resetWeek();
  }

  #resetWeek() {
    this.#weekDirty = false;
    this.#week = this.#program ? copyWeek(this.#program.week) : null;
    this.#update();
  }

  /** Esegue un'azione bloccando la scheda; restituisce false se fallisce. */
  async #run(action, doneKey) {
    this.#busy = true;
    this.#error = "";
    this.#update();
    let message = "";
    try {
      await action();
      await this.#load();
      if (!this.#error) this.#notify(this.#text(doneKey));
    } catch (error) {
      // Prefisso aggiunto da Home Assistant, sempre in inglese.
      message = error.message.replace(/^Validation error: /, "");
    }
    this.#busy = false;
    if (message) this.#error = message;
    this.#update();
  }

  #notify(message) {
    this.dispatchEvent(
      new CustomEvent("hass-notification", {
        detail: { message },
        bubbles: true,
        composed: true,
      }),
    );
  }

  #save() {
    const valid = Object.values(this.#temperatures).every(
      (value) => value >= MIN_TEMP && value <= MAX_TEMP,
    );
    if (!valid) {
      this.#error = this.#text("range");
      this.#update();
      return;
    }
    this.#run(async () => {
      if (Object.keys(this.#temperatures).length) {
        await this.#call("set_temperatures", {
          ...this.#temperatures,
          expected_temperatures: this.#data.temperatures,
        });
        this.#temperatures = {};
      }
      if (this.#weekDirty) {
        await this.#call("save_program", {
          program_id: this.#programId,
          week: this.#week,
          expected_week: this.#program.week,
        });
        this.#weekDirty = false;
      }
      this.#editing = false;
    }, "saved");
  }

  async #create() {
    const name = await this.#helpers.showPromptDialog(this, {
      title: this.#text("newTitle"),
      text: this.#text("newText"),
      inputLabel: this.#text("newName"),
      confirmText: this.#text("create"),
    });
    if (!name?.trim()) return;
    const week = this.#week ?? Array(DAYS).fill(Array(HOURS).fill("T2"));
    this.#run(async () => {
      const { response } = await this.#call(
        "create_program",
        { name, week },
        true,
      );
      this.#programId = response[this.#config.entity].program_id;
      this.#editing = true;
    }, "created");
  }

  async #delete() {
    const { id, name } = this.#program;
    const confirmed = await this.#helpers.showConfirmationDialog(this, {
      title: this.#text("deleteTitle"),
      text: `${name}. ${this.#text("deleteText")}`,
      confirmText: this.#text("delete"),
      destructive: true,
    });
    if (!confirmed) return;
    this.#run(async () => {
      await this.#call("delete_program", { program_id: id });
      this.#editing = false;
    }, "deleted");
  }

  async #changeSeason(option) {
    const confirmed = await this.#helpers.showConfirmationDialog(this, {
      title: this.#text("seasonTitle"),
      text: this.#text(option === "summer" ? "toSummer" : "toWinter"),
      confirmText: this.#text("change"),
    });
    if (!confirmed) {
      this.#update();
      return;
    }
    this.#run(async () => {
      await this.#hass.callService(
        "select",
        "select_option",
        { option },
        { entity_id: this.#seasonEntity },
      );
    }, "saved");
  }

  #paint(cell, level = this.#level) {
    if (!cell || !this.#editable) return;
    const { day, hour } = cell.dataset;
    if (this.#week[day][hour] === level) return;
    this.#week[day][hour] = level;
    this.#weekDirty = true;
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
        <div class="header">
          <h2></h2>
          <ha-icon-button class="refresh"><ha-icon icon="mdi:refresh"></ha-icon></ha-icon-button>
          <ha-button class="new" appearance="plain" size="s">
            <ha-icon slot="start" icon="mdi:plus"></ha-icon><span></span>
          </ha-button>
        </div>
        <div class="body">
          <ha-alert class="error" alert-type="error" role="alert"></ha-alert>
          <ha-form class="choices"></ha-form>
          <ha-alert class="empty" alert-type="info"></ha-alert>
          <div class="content">
            <ha-alert class="read-only" alert-type="info">
              <span></span>
              <ha-button slot="action" class="copy" appearance="plain" size="s"></ha-button>
            </ha-alert>
            <ha-control-select></ha-control-select>
            <div class="grid" role="group"></div>
            <div class="footer">
              <p class="hint"></p>
              <ha-button class="edit" appearance="plain" size="s">
                <ha-icon slot="start" icon="mdi:pencil"></ha-icon><span></span>
              </ha-button>
            </div>
          </div>
          <ha-expansion-panel outlined>
            <ha-form class="temperatures"></ha-form>
          </ha-expansion-panel>
          <div class="actions">
            <ha-button class="delete" appearance="plain" variant="danger"></ha-button>
            <ha-button class="cancel" appearance="plain"></ha-button>
            <ha-button class="save"></ha-button>
          </div>
        </div>
      </ha-card>`;
    const $ = (selector) => root.querySelector(selector);
    // Senza uno schema ha-form va in errore finché non arrivano i dati.
    for (const form of root.querySelectorAll("ha-form")) form.schema = [];
    $("h2").textContent = this.#text("title");
    $(".new span").textContent = this.#text("new");
    $(".refresh").label = this.#text("refresh");
    $(".read-only span").textContent = this.#text("readOnly");
    $(".copy").textContent = this.#text("copy");
    $(".empty").textContent = this.#text("empty");
    $(".delete").textContent = this.#text("delete");
    $(".edit span").textContent = this.#text("edit");
    $(".hint").textContent = this.#text("hint");
    $(".cancel").textContent = this.#text("cancel");
    $(".save").textContent = this.#text("save");
    $("ha-control-select").ariaLabel = this.#text("level");
    $("ha-expansion-panel").header = this.#text("temperatures");
    $("ha-expansion-panel").secondary = this.#text("temperaturesHint");

    this.#buildGrid($(".grid"));
    $("ha-control-select").addEventListener("value-changed", (event) => {
      this.#level = event.detail.value;
      this.#update();
    });
    $(".choices").computeLabel = ({ name }) => this.#text(name);
    $(".choices").addEventListener("value-changed", (event) => {
      const { program, season } = event.detail.value;
      const current = this.#hass.states[this.#seasonEntity]?.state;
      if (season && season !== current) {
        this.#changeSeason(season);
      } else if (program && Number(program) !== this.#programId) {
        this.#programId = Number(program);
        this.#error = "";
        this.#resetWeek();
      }
    });
    $(".temperatures").computeLabel = ({ name }) => name.toUpperCase();
    $(".temperatures").addEventListener("value-changed", (event) => {
      const saved = this.#data.temperatures;
      this.#temperatures = Object.fromEntries(
        LEVELS.map((level) => [level, event.detail.value[level.toLowerCase()]])
          .filter(([level, value]) => value !== saved[level])
          .map(([level, value]) => [level.toLowerCase(), value]),
      );
      this.#update();
    });
    $(".refresh").addEventListener("click", () =>
      this.#run(() => this.#call("refresh", {}), "refreshed"),
    );
    $(".new").addEventListener("click", () => this.#create());
    $(".copy").addEventListener("click", () => this.#create());
    $(".delete").addEventListener("click", () => this.#delete());
    $(".edit").addEventListener("click", () => {
      this.#editing = true;
      this.#update();
      // Il pulsante premuto sparisce: sposta il focus per chi usa la tastiera.
      this.#cells
        .find((cell) => cell.tabIndex === 0)
        .focus({ preventScroll: true });
    });
    $(".save").addEventListener("click", () => this.#save());
    $(".cancel").addEventListener("click", () => {
      this.#discard();
      this.#load();
    });
    loadComponents().then((helpers) => {
      this.#helpers = helpers;
      this.#update();
    });
  }

  #buildGrid(grid) {
    grid.setAttribute("aria-label", this.#text("title"));
    grid.setAttribute("aria-description", this.#text("keyboardHint"));
    const addLabel = (kind, index, text) => {
      const label = document.createElement("div");
      label.className = `label ${kind}`;
      label.style.setProperty(`--${kind}`, index);
      label.textContent = text;
      label.ariaHidden = "true";
      grid.append(label);
      return label;
    };
    for (let hour = 0; hour < HOURS; hour++) {
      addLabel("hour", hour, hour).classList.toggle("odd", hour % 2 === 1);
    }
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
    return value == null
      ? level
      : `${value.toLocaleString(this.#hass.language)}°`;
  }

  #choicesSchema() {
    const disabled = this.#locked || !this.#helpers;
    const select = (name, options) => ({
      name,
      disabled,
      required: true,
      selector: { select: { mode: "dropdown", options } },
    });
    const programs = this.#data?.programs ?? [];
    const fields = [];
    if (programs.length) {
      const options = programs.map(({ id, name }) => {
        const label = this.#isRunning(id)
          ? `${name} (${this.#text("active")})`
          : name;
        return { value: String(id), label };
      });
      fields.push(select("program", options));
    }
    const season = this.#hass.states[this.#seasonEntity];
    if (season?.attributes.options) {
      const options = season.attributes.options.map((value) => ({
        value,
        label: this.#hass.formatEntityState(season, value),
      }));
      fields.push(select("season", options));
    }
    return [{ type: "grid", name: "", schema: fields }];
  }

  #temperaturesSchema() {
    const selector = {
      number: {
        min: MIN_TEMP,
        max: MAX_TEMP,
        step: 0.1,
        mode: "box",
        unit_of_measurement: "°C",
      },
    };
    const schema = LEVELS.map((level) => ({
      name: level.toLowerCase(),
      selector,
    }));
    return [{ type: "grid", name: "", column_min_width: "80px", schema }];
  }

  #update() {
    const $ = (selector) => this.shadowRoot.querySelector(selector);
    const program = this.#program;
    const ready = Boolean(this.#data);
    $(".error").hidden = !this.#error;
    $(".error").textContent = this.#error;
    $(".empty").hidden = !ready || Boolean(program);
    $(".content").hidden = !program;
    $("ha-expansion-panel").hidden = !ready;
    $(".actions").hidden = !this.#editing && !this.#dirty;
    $(".save").disabled = !this.#dirty;
    $(".delete").hidden = !this.#editing;
    $(".save").loading = this.#busy;
    $(".cancel").disabled = this.#busy;
    $(".refresh").disabled = this.#locked;
    for (const button of [$(".new"), $(".copy")]) {
      button.disabled = !ready || !this.#helpers || this.#locked;
    }

    $(".choices").schema = this.#choicesSchema();
    $(".choices").data = {
      program: program && String(program.id),
      season: this.#hass.states[this.#seasonEntity]?.state,
    };
    if (!ready) return;

    $(".temperatures").schema = this.#temperaturesSchema();
    $(".temperatures").disabled = this.#busy;
    $(".temperatures").data = {
      ...Object.fromEntries(
        LEVELS.map((level) => [
          level.toLowerCase(),
          this.#data.temperatures[level],
        ]),
      ),
      ...this.#temperatures,
    };
    if (program) this.#updateGrid(program);
  }

  #updateGrid(program) {
    const $ = (selector) => this.shadowRoot.querySelector(selector);
    const levels = $("ha-control-select");
    $(".read-only").hidden = program.editable;
    levels.hidden = !program.editable || !this.#editing;
    $(".footer").hidden = !program.editable;
    $(".hint").hidden = !this.#editing;
    $(".edit").hidden = this.#editing;
    $(".edit").disabled = this.#busy;
    $(".delete").disabled =
      !this.#helpers ||
      this.#dirty ||
      this.#busy ||
      this.#isRunning(program.id);
    levels.value = this.#level;
    levels.disabled = this.#busy;
    levels.options = LEVELS.map((value) => ({
      value,
      label: `${value} · ${this.#temperature(value)}`,
    }));
    levels.style.setProperty(
      "--control-select-color",
      // Il testo del selettore è bianco: scurisce il colore perché resti leggibile.
      `color-mix(in srgb, var(--${this.#level.toLowerCase()}-color) 55%, black)`,
    );
    $(".grid").classList.toggle("readonly", !this.#editable);

    for (const cell of this.#cells) {
      const day = Number(cell.dataset.day);
      const hour = Number(cell.dataset.hour);
      const levels = this.#week[day];
      const level = levels[hour];
      const start = levels[hour - 1] !== level;
      cell.dataset.level = level;
      cell.classList.toggle("start", start);
      cell.classList.toggle("end", levels[hour + 1] !== level);
      cell.textContent = start ? this.#temperature(level) : "";
      const label = `${this.#dayName(day, "long")} ${String(hour).padStart(2, "0")}:00, ${level}, ${this.#temperature(level)}`;
      cell.ariaLabel = label;
    }
    this.#markNow();
  }

  /** Evidenzia l'ora corrente, qualunque sia il programma mostrato. */
  #markNow() {
    const now = new Date().toLocaleString("en-GB", {
      timeZone: this.#hass.config.time_zone,
      weekday: "short",
      hour: "2-digit",
    });
    const day = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].indexOf(
      now.slice(0, 3),
    );
    const hour = Number.parseInt(now.match(/\d+/)[0], 10);
    const root = this.shadowRoot;
    for (const [index, label] of root.querySelectorAll(".day").entries()) {
      label.classList.toggle("current", index === day);
    }
    for (const [index, label] of root.querySelectorAll(".hour").entries()) {
      label.classList.toggle("current", index === hour);
    }
    for (const [index, cell] of this.#cells.entries()) {
      const current = index === day * HOURS + hour;
      cell.classList.toggle("now", current);
      cell.ariaDescription = current ? this.#text("now") : null;
    }
  }

  #isRunning(programId) {
    const mode = this.#hass.states[this.#config.entity]?.state;
    return mode === "auto" && programId === this.#data?.active_program_id;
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
