<div align="center">

<img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/custom_components/vemer/brand/icon.png" alt="Icona Vemer" width="112">

# Vemer per Home Assistant

🌡️ I cronotermostati Wi-Fi Vemer in Home Assistant, programmi settimanali compresi.

[![Versione](https://img.shields.io/github/v/release/luca-martinelli-09/ha-vemer?label=versione)](https://github.com/luca-martinelli-09/ha-vemer/releases)
[![CI](https://github.com/luca-martinelli-09/ha-vemer/actions/workflows/ci.yml/badge.svg)](https://github.com/luca-martinelli-09/ha-vemer/actions/workflows/ci.yml)
[![HACS](https://img.shields.io/badge/HACS-personalizzato-41BDF5)](https://hacs.xyz)
[![Licenza MIT](https://img.shields.io/github/license/luca-martinelli-09/ha-vemer?label=licenza)](LICENSE)

<img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/program-card.png" alt="Scheda con la griglia settimanale: sette giorni per ventiquattro ore, colorate secondo i livelli T1, T2 e T3" width="820">

</div>

Integrazione **non ufficiale**: usa il cloud Vemer, con lo stesso account dell'app.

## ✨ Cosa puoi fare

- 🔥 Vedere temperatura e stato dell'impianto, cambiare temperatura, accendere e spegnere.
- 📋 Scegliere il programma settimanale dalla scheda del termostato o da un'automazione.
- 🗓️ Modificare gli orari dei programmi trascinando sulla griglia, anche dal telefono.
- 🎚️ Cambiare le temperature T1, T2 e T3 della stagione in corso.

> [!NOTE]
> Letture e comandi di base sono verificati su un termostato reale (firmware 3.3).
> Il salvataggio dei programmi e di T1-T3 è provato solo con un'API simulata.

## 📦 Installazione

Servono [HACS](https://hacs.xyz) e Home Assistant 2026.10 o successivo.

1. Aggiungi l'archivio a HACS e scarica **Vemer**:

   [![Apri in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=luca-martinelli-09&repository=ha-vemer&category=integration)

2. Riavvia Home Assistant.
3. Aggiungi l'integrazione e accedi con le credenziali dell'app Vemer:

   [![Aggiungi integrazione](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=vemer)

Se aggiungi un termostato all'account, ricarica l'integrazione per vederlo.

## 🗓️ Griglia dei programmi

<img src="https://raw.githubusercontent.com/luca-martinelli-09/ha-vemer/main/docs/images/program-card-mobile.png" alt="La stessa griglia sul telefono, con il tema scuro: i giorni sono in colonna" width="260" align="right">

In una plancia scegli **Aggiungi scheda → Vemer: programma settimanale**, poi il termostato.

1. Scegli il programma e un livello.
2. Trascina sulle ore da cambiare.
3. Premi **Salva**.

Da tastiera usa le frecce per muoverti e `1`, `2`, `3` per il livello.

- 🔒 I programmi predefiniti di Vemer sono in sola lettura.
- 🌡️ T1, T2 e T3 appartengono al termostato: valgono per **tutti** i programmi della stagione.
- 🛟 Se nel frattempo hai cambiato qualcosa dall'app, il salvataggio si ferma invece di
  sovrascriverlo.

Se la scheda non compare dopo un aggiornamento, ricarica la pagina svuotando la cache.

<br clear="right">

## ⚙️ Azioni per le automazioni

| Azione | Cosa fa |
|---|---|
| `vemer.get_programs` | Restituisce programmi, orari e temperature della stagione |
| `vemer.save_program` | Sostituisce gli orari di un programma creato da te |
| `vemer.set_temperatures` | Cambia T1, T2 o T3 |

```yaml
action: vemer.set_temperatures
target:
  entity_id: climate.casa
data:
  t3: 20.5
```

## 📱 Home Assistant e app Vemer insieme

Vemer ammette **una sola sessione per account**: quando accede Home Assistant l'app viene
scollegata, e viceversa. Quando apri l'app, Home Assistant sospende le letture per 15 minuti
e mostra gli ultimi dati. Un comando dato da Home Assistant scollega subito l'app.

Il termostato non riceve i comandi all'istante: possono servire diversi minuti.

## 🛠️ Sviluppo

```bash
uv sync
uv run pre-commit install
uv run ruff check && uv run ruff format --check && uv run mypy && uv run pytest
npx @biomejs/biome@2.6.12 check .
```

Per leggere lo stato reale senza cambiare nulla usa `python3 tools/read_status.py`, con
`programs` in coda per i programmi. Chiede la password nel terminale e non stampa token, nomi
o identificativi.

**Nuova versione:** aggiorna `manifest.json`, `pyproject.toml` e [CHANGELOG.md](CHANGELOG.md).
Quando arriva su `main` e la CI è verde, la release viene creata da sola.

## 📄 Licenza e marchio

Il codice ha licenza [MIT](LICENSE). Il nome e l'icona Vemer appartengono a Vemer S.p.A. e non
sono coperti da questa licenza.
