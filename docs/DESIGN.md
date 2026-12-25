# Vemer per Home Assistant: design e piano

**Scopo:** leggere e comandare i cronotermostati Vemer da Home Assistant tramite l'API cloud `https://ws.vemer.it`.

## Approcci
- **Cloud (scelto):** nessuna modifica alla rete di casa; dipende dai server Vemer.
- **Locale (`vemer-gw`):** indipendente dal cloud, ma richiede DNS, MQTT e un server; provato su due soli moduli.

## Comportamento
- Configurazione dall'interfaccia con email e password; un'entità clima per termostato.
- Modalità: spento, auto (ultimo programma della stagione), manuale (caldo o freddo secondo la stagione del termostato).
- Cambiare temperatura porta in manuale. Lettura ogni 60 secondi.
- Se un altro login chiude la sessione, le letture si fermano 15 minuti per non scollegare
  l'app; un comando riapre subito la sessione. `vemer.refresh`, anche dalla scheda, rilegge
  subito tutto.
- Menu dei programmi della stagione attuale; riletti all'avvio e dopo ogni uso dell'app.
- Griglia per modificare i programmi creati dall'utente; i predefiniti sono in sola lettura.
  La scheda usa i dati già letti, così aprirla non scollega l'app.
- La griglia si modifica solo dopo aver premuto Modifica; in modifica sono bloccati i comandi
  che farebbero perdere il lavoro. T1-T3 no: sono campi da scrivere, in un riquadro chiuso.
- T1-T3 della stagione attuale si cambiano dalla stessa scheda.
- Un programma nuovo parte dagli orari mostrati, vale per la stagione attuale e non viene
  avviato. La stagione è un'entità `select`; la scheda chiede conferma prima di cambiarla.
- La scheda usa i componenti nativi e si registra solo dopo `home-assistant`, che
  all'avvio sostituisce `customElements`.
- Icona: `brand/` vale in Home Assistant. HACS 2.0.5 la cerca invece su
  `brands.home-assistant.io`, che non accetta più nuove integrazioni personalizzate.
- Non si eliminano i programmi predefiniti, quello in uso e l'ultimo usato di ogni stagione:
  è quello che riparte tornando in automatico.
- Vacanze: un calendario per termostato, a giorni interi. Dopo ogni modifica le date vengono
  rilette da Vemer; se non corrispondono, l'utente vede un errore.
- Non disponibile dopo 3 ore senza comunicazioni: il termostato si sincronizza circa ogni ora,
  mentre `flRitardoComunicazione` scatta già dopo 30 minuti.
- Il segnale Wi-Fi richiede una lettura in più, fatta solo dopo una nuova comunicazione.
- Fuori: gruppi, allarmi, correzione della sonda, antigelo, blocco tastiera, display.

## API
- Ogni chiamata è un POST JSON con `idUtente` e `tokenGUID`, ottenuti da `/User/Login`.
- `StatusCode` 0 = ok; 11 = sessione non valida (osservato con un token inesistente): nei
  comandi un nuovo login e un solo nuovo tentativo, nelle letture la pausa.
- Campi `...User` = richiesto dal cloud; `...Mithos` = riferito dal termostato.

## Verificato sul termostato reale (firmware 3.3, 2026-12-25)
- `cdStato*`: 1 programma, 2 manuale, 3 spento. Manuale senza scadenza: `vlMinutiManuale` nullo.
- Dopo un comando `...User` cambia subito, `...Mithos` alla comunicazione successiva
  (osservati oltre 6 minuti di attesa).
- Dopo una modifica dal pannello i campi `...User` e `...Mithos` coincidono e
  `flFunzionamentoLocale*` è vero.
- Una sola sessione per account: ogni nuovo login scollega l'altro, app compresa.
- Comandi da Home Assistant, compreso `Unlock` dopo una modifica dal pannello.
- Un programma ha un livello T1-T3 per 7 giorni (1 = lunedì) e 24 ore, con `vlOffset` 0.
- Le temperature T1-T3 stanno nelle impostazioni del termostato, distinte per stagione, non
  nel programma. `SaveAdvancedSettings` le salva insieme a tutte le altre impostazioni:
  l'integrazione rilegge tutto subito prima, lo confronta dopo e segnala le differenze.
  `flToFlush` viene rimandato com'è: il suo significato non è documentato.
- `SaveUserProgram` e `SaveAdvancedSettings`, provati dalla scheda. Il programma in corso
  viene riapplicato dopo il salvataggio.
- Vacanze: `Holidays/ViewYearHolidays` restituisce un giorno per elemento, `AAAA-MM-GG`, ultimo
  giorno compreso, anche mentre il termostato è in ritardo.
- `dtLastCommunicationUTC` è `AAAA-MM-GG HH:MM:SS`; `WiFiFieldStrength` è in dBm (-64).
- Sincronizzazione osservata ogni ora (l'app mostra ultima 00:16, prossima 1:16).
- Provati dall'utente con la 0.4.0: `CreateUserProgram` con `id` 0, `DeleteUserProgram`,
  `SetSeason`, `SetMode` con `vlMinutiManuale`, `SaveHolidayFlutter` e `DeleteHolidayFlutter`.

## Piano
1. `tools/read_status.py`: sola lettura, verifica le ipotesi.
2. `api.py`: login, rinnovo sessione, letture e comandi.
3. `coordinator.py`, `config_flow.py`, `climate.py`.
4. Test con API simulata; poi prova dei comandi sul termostato reale.
