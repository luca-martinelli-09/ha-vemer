<div align="center">

<img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/custom_components/vemer/brand/icon.png" alt="Icona Vemer" width="112">

# Vemer per Home Assistant

🌡️ I cronotermostati Wi-Fi Vemer in Home Assistant, programmi settimanali compresi.

[English](README.md) · **Italiano**

[![Versione](https://img.shields.io/github/v/release/luca-martinelli-09/ha-vemer?label=versione)](https://github.com/luca-martinelli-09/ha-vemer/releases)
[![CI](https://github.com/luca-martinelli-09/ha-vemer/actions/workflows/ci.yml/badge.svg)](https://github.com/luca-martinelli-09/ha-vemer/actions/workflows/ci.yml)
[![HACS](https://img.shields.io/badge/HACS-personalizzato-41BDF5)](https://hacs.xyz)
[![Licenza MIT](https://img.shields.io/github/license/luca-martinelli-09/ha-vemer?label=licenza)](LICENSE)

<img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/program-card.png" alt="Scheda con la griglia settimanale: per ogni giorno le fasce orarie, colorate e con la temperatura; l'ora corrente è evidenziata" width="820">

</div>

Integrazione **non ufficiale**: usa il cloud Vemer, con lo stesso account dell'app.

## ✨ Cosa puoi fare

- 🔥 Vedere temperatura e stato dell'impianto, cambiare temperatura, accendere e spegnere.
- 📋 Scegliere il programma settimanale dalla scheda del termostato o da un'automazione.
- 🗓️ Creare programmi e modificarne gli orari trascinando sulla griglia, anche dal telefono.
- 🎚️ Cambiare le temperature T1, T2 e T3 della stagione in corso.
- ☀️ Passare da inverno a estate e viceversa.
- 🌴 Segnare le vacanze nel calendario di Home Assistant.
- ⏱️ Tenere una temperatura per un tempo limitato, per esempio 20 °C per 2 ore.
- 📶 Controllare ultima comunicazione, segnale Wi-Fi e firmware.

> [!NOTE]
> Tutte le funzioni sono verificate su un termostato reale (firmware 3.3). L'interfaccia è in
> italiano e in inglese; i messaggi di errore sono in inglese.

## 📦 Installazione

Servono [HACS](https://hacs.xyz) e Home Assistant 2026.10 o successivo.

1. Aggiungi l'archivio a HACS e scarica **Vemer**:

   [![Apri in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=luca-martinelli-09&repository=ha-vemer&category=integration)

2. Riavvia Home Assistant.
3. Aggiungi l'integrazione e accedi con le credenziali dell'app Vemer:

   [![Aggiungi integrazione](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=vemer)

Se aggiungi un termostato all'account, ricarica l'integrazione per vederlo.

## 🗓️ Griglia dei programmi

<img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/program-card-mobile.png" alt="La stessa griglia in modifica sul telefono, con il tema scuro: i giorni sono in colonna e sotto ci sono Annulla e Salva" width="260" align="right">

La griglia è una scheda da plancia: non compare nella finestra del termostato.

In una plancia scegli **Aggiungi scheda → Vemer: programma settimanale**, poi il termostato.

1. Scegli il programma e premi **Modifica**: finché non lo fai, scorrere col dito non cambia
   nulla.
2. Scegli un livello e trascina sulle ore da cambiare.
3. Premi **Salva**, oppure **Annulla** per tornare agli orari di prima.

Da tastiera usa le frecce per muoverti e, in modifica, `1`, `2`, `3` per il livello.

- 🔄 Il pulsante in alto rilegge subito tutto da Vemer, per esempio dopo una modifica dall'app.
- 📍 La casella bordata è l'ora corrente. Il programma che il termostato sta seguendo ha
  accanto **(in uso)**: in manuale o da spento non lo ha nessuno.
- ➕ **Nuovo** crea un programma partendo dagli orari mostrati e lo apre in modifica. Per usarlo,
  sceglilo nella scheda del termostato alla voce **Preimpostato**.
- 🗑️ **Elimina**, in modifica, cancella il programma anche dall'account Vemer. Non si può
  eliminare quello in uso, né l'ultimo usato di ogni stagione.
- 🔒 I programmi predefiniti di Vemer sono in sola lettura: usa **Duplica** per averne una
  copia modificabile.
- 🌡️ T1, T2 e T3 appartengono al termostato: valgono per **tutti** i programmi della stagione.
- 🛟 Se nel frattempo hai cambiato qualcosa dall'app, il salvataggio si ferma invece di
  sovrascriverlo.

Se la scheda non compare dopo un aggiornamento, ricarica la pagina svuotando la cache.

<br clear="right">

| Scegliere il programma: **Preimpostato** nel termostato | Creare un programma: **Nuovo** nella griglia |
|:---:|:---:|
| <img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/thermostat.png" alt="Finestra del termostato con temperatura, modalità Automatico e programma Casa alla voce Preimpostato" width="380"> | <img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/new-program.png" alt="Finestra Nuovo programma con il campo per il nome e i pulsanti Annulla e Crea" width="380"> |

## 🌴 Vacanze

Ogni termostato ha un calendario **Vacanze** nella pagina **Calendario** di Home Assistant.

- Per aggiungerne una premi **Aggiungi evento** e attiva **Tutto il giorno**. Il titolo non
  viene salvato: Vemer registra solo le date.
- Per cancellarla aprila e premi **Elimina evento**.
- I periodi attaccati diventano una vacanza sola.

## ⚙️ Azioni per le automazioni

| Azione | Cosa fa |
|---|---|
| `vemer.get_programs` | Restituisce programmi, orari e temperature della stagione |
| `vemer.refresh` | Rilegge subito stato, programmi e vacanze |
| `vemer.create_program` | Crea un programma nella stagione in corso, senza avviarlo |
| `vemer.save_program` | Sostituisce gli orari di un programma creato da te |
| `vemer.delete_program` | Elimina un programma creato da te che non è in uso |
| `vemer.set_manual` | Tiene una temperatura per il tempo indicato, da 1 minuto a 24 ore |
| `vemer.set_temperatures` | Cambia T1, T2 o T3 |

```yaml
action: vemer.set_temperatures
target:
  entity_id: climate.casa
data:
  t3: 20.5
```

Per avere in plancia un pulsante "20 °C per 2 ore", aggiungi una scheda **Manuale** con:

```yaml
type: button
name: 20 °C per 2 ore
icon: mdi:timer-outline
tap_action:
  action: perform-action
  perform_action: vemer.set_manual
  target:
    entity_id: climate.casa
  data:
    temperature: 20
    duration:
      hours: 2
```

La stagione si cambia con l'entità **Stagione** del termostato e l'azione
`select.select_option` (`winter` o `summer`).

## 📱 Home Assistant e app Vemer insieme

Vemer ammette **una sola sessione per account**: quando accede Home Assistant l'app viene
scollegata, e viceversa. Quando apri l'app, Home Assistant sospende le letture per 15 minuti
e mostra gli ultimi dati. Per non aspettare usa il pulsante 🔄 della scheda dei programmi o
`vemer.refresh`. Come ogni comando dato da Home Assistant, scollega subito l'app.

Il termostato non riceve i comandi all'istante: possono servire diversi minuti. Si sincronizza
da solo circa ogni ora, quindi risulta non disponibile solo dopo 3 ore di silenzio. Il sensore
**Ultima comunicazione** resta sempre visibile.

## 🛠️ Sviluppo

```bash
uv sync
uv run pre-commit install
uv run ruff check && uv run ruff format --check && uv run mypy && uv run pytest
npx @biomejs/biome@2.6.12 check .
```

Per leggere lo stato reale senza cambiare nulla usa `python3 tools/read_status.py`, con
`programs` in coda per i programmi o `details` per vacanze e diagnostica. Chiede la password nel
terminale e non stampa token, nomi o identificativi.

**Nuova versione:** aggiorna `manifest.json`, `pyproject.toml` e [CHANGELOG.md](CHANGELOG.md).
Quando arriva su `main` e la CI è verde, la release viene creata da sola.

## 📄 Licenza e marchio

Il codice ha licenza [MIT](LICENSE). Il nome e l'icona Vemer appartengono a Vemer S.p.A. e non
sono coperti da questa licenza.
