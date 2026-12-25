# Changelog

Le versioni seguono [Semantic Versioning](https://semver.org/lang/it/).

## 0.6.0

- ✏️ La scheda dei programmi si apre in sola visualizzazione: gli orari si cambiano solo dopo
  aver premuto **Modifica**, così scorrendo col dito non si toccano per sbaglio.

## 0.5.0

- 🔄 Pulsante nella scheda dei programmi e azione `vemer.refresh` per rileggere subito da Vemer,
  senza aspettare i 15 minuti di pausa dopo l'uso dell'app.
- 📍 L'ora corrente è bordata nella griglia anche in manuale, da spento e negli altri programmi.

## 0.4.0

- 🎨 Scheda ridisegnata con i componenti di Home Assistant, con le fasce orarie e le loro
  temperature.
- 📍 Ora e giorno correnti evidenziati, e la casella in uso quando il programma è attivo.
- ➕ Creazione di un programma, anche come copia di uno predefinito, e azione
  `vemer.create_program`.
- ☀️ Cambio di stagione dalla scheda o con la nuova entità **Stagione**.
- 🗑️ Eliminazione dei programmi dalla scheda o con `vemer.delete_program`.
- 🌴 Calendario **Vacanze** per ogni termostato.
- ⏱️ Azione `vemer.set_manual` per una temperatura a tempo.
- 📶 Sensori **Ultima comunicazione** e **Segnale Wi-Fi**, e firmware nella pagina del
  dispositivo.
- 🐛 Il termostato non risulta più non disponibile tra una sincronizzazione oraria e l'altra.
- 🐛 La scheda non dà più errore quando si carica prima di Home Assistant.

## 0.3.0

- 🗓️ Scheda **Vemer: programma settimanale** per modificare gli orari dei programmi.
- 🌡️ Modifica delle temperature T1, T2 e T3 della stagione, dalla scheda.
- ⚙️ Azioni `vemer.get_programs`, `vemer.save_program` e `vemer.set_temperatures`.
- 🖼️ Icona nelle due dimensioni richieste da Home Assistant.

## 0.2.0

- 📋 Scelta del programma dalla scheda del termostato.
- 🖼️ Icona Vemer.

## 0.1.0

- 🎉 Prima versione: temperatura, accensione, spegnimento, automatico e manuale.
