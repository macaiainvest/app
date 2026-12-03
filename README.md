<!-- README ottimizzato per la repository GitHub macaiainvest/MacaiaInvest-app.
     Copia tutto il contenuto sotto questo commento in README.md.
     Prima di pubblicare: sostituisci i segnaposto immagine/GIF con i file reali. -->

<div align="center">

<!-- Sostituisci logo.svg con il percorso reale del tuo logo, se vuoi usarlo in cima -->
<img src="logo.svg" alt="Logo MacaiaInvest" width="120">

# MacaiaInvest

**Analisi finanziaria e previsioni di mercato con Python**

[![License](https://img.shields.io/badge/license-GPL--3.0-blue)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue)](requirements.txt)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)]()
[![Stars](https://img.shields.io/github/stars/macaiainvest/MacaiaInvest-app)](https://github.com/macaiainvest/MacaiaInvest-app/stargazers)
[![Last Commit](https://img.shields.io/github/last-commit/macaiainvest/MacaiaInvest-app)]()
[![Made with PyQt6](https://img.shields.io/badge/GUI-PyQt6-green)]()

[Funzionalità](#funzionalità) · [Installazione](#installazione-e-avvio) · [Macaia Fusion](#macaia-fusion) · [Uso rapido](#uso-rapido)

## Scarica subito per Windows

**[Scarica MacaiaInvest.exe](download/MacaiaInvest.exe)** — eseguibile standalone per Windows, nessuna installazione di Python richiesta.

Versioni per macOS e Linux vengono pubblicate nei pacchetti della release:

- [Scarica il pacchetto macOS DMG](https://github.com/macaiainvest/MacaiaInvest-app/releases/latest)
- [Scarica il pacchetto Flatpak per Linux](https://github.com/macaiainvest/MacaiaInvest-app/releases/latest)

Puoi anche scaricare la versione pubblicata nella pagina [Releases](https://github.com/macaiainvest/MacaiaInvest-app/releases).

**English version: [README.en.md](README.en.md)** *(crea il file in inglese e linkalo qui)*

</div>

---

MacaiaInvest è un'applicazione desktop **gratuita e open source** per l'analisi di mercati finanziari: azioni, indici, materie prime e criptovalute. Realizzata in Python e PyQt6, riunisce in un'unica interfaccia grafici dei prezzi, strumenti di analisi tecnica, modelli statistici e machine learning, simulazioni di rischio e analisi delle notizie assistita da Mistral AI.

Il progetto è pensato per chi desidera esplorare i dati di mercato, confrontare scenari e sperimentare metodi di previsione da un'applicazione desktop per Windows e altri sistemi compatibili con Python.

**[Visita il sito web multilingue](https://macaiainvest.github.io/MacaiaInvest-app/)** — italiano, inglese e francese.

Il sito viene pubblicato automaticamente su GitHub Pages da `.github/workflows/deploy-pages.yml` quando cambiano i file in `site/`. I pacchetti Windows, macOS e Linux vengono creati da `.github/workflows/build-release.yml` quando pubblichi un tag `v*`.

**Versione applicativa: 2.1.0**

<!-- Sostituisci con una GIF animata di 10–15 secondi dell'interfaccia: converte più di ogni testo -->
![Finestra principale di MacaiaInvest](docs/images/maciainvest-main-window.png)

> 🌟 **Ti piace il progetto?** Una [stellina su GitHub](https://github.com/macaiainvest/MacaiaInvest-app/stargazers) aiuta altre persone a scoprirlo.

## Indice

- [Funzionalità](#funzionalità)
- [Macaia Fusion](#macaia-fusion)
- [Fonti dati e servizi esterni](#fonti-dati-e-servizi-esterni)
- [Installazione e avvio](#installazione-e-avvio)
- [Uso rapido](#uso-rapido)
- [Test](#test)
- [Tecnologie](#tecnologie)
- [Storia e sviluppi futuri](docs/storia-sviluppi.md)
- [Roadmap](#roadmap)
- [Contributi](#contributi)
- [Autore e licenza](#autore-e-licenza)
- [Disclaimer](#disclaimer)

## Funzionalità

- **Watchlist ricercabile** di strumenti finanziari, con quotazioni, variazioni percentuali e ordinamento alfabetico o per performance.
- **Analisi di azioni, indici, materie prime e criptovalute**, secondo gli strumenti disponibili nella watchlist e i simboli supportati dalle fonti dati.
- **Grafici dei prezzi storici** e visualizzazione delle previsioni insieme all'andamento osservato.
- **Analisi tecnica**, valutazioni e segnali indicativi basati sui dati di mercato e sull'orizzonte di previsione selezionato.
- **Previsioni di serie temporali** con modelli quali ARIMA, Prophet e LSTM; classificazione con XGBoost.
- **Analisi della volatilità e del rischio** con modelli GARCH e simulazioni Monte Carlo, inclusa la stima del Value at Risk (VaR).
- **Analisi strategica basata sulla teoria dei giochi**, con calcolo di equilibri di Nash.
- **Stima euristica della durata di un investimento**, che combina dati, previsioni e, quando configurati, notizie e analisi AI.
- **Analisi del sentiment delle notizie finanziarie** tramite Mistral AI quando configurato; senza credenziali usa le notizie di Yahoo Finance e un classificatore locale trasparente, con analisi tecnica di ripiego se le notizie non sono disponibili.
- **Esportazione dei dati** in formato CSV o JSON.
- **Archivio locale SQLite** per dati e risultati dell'applicazione.
- **Storico del sentiment**, avvisi di prezzo configurabili e provenienza/aggiornamento dei dati.
- **Calendario mensile** economico, utili e dividendi; analisi storica di portafoglio a pesi uguali.
- **Backtest walk-forward** con benchmark e costi di transazione, oltre a temi chiaro/scuro e focus da tastiera.
- **Interfaccia in italiano, inglese e francese.**
- **Avvio automatico** con verifica e installazione delle dipendenze Python necessarie.

## Macaia Fusion

Il cuore del progetto: un **modello ibrido proprietario** che combina in un unico segnale:

| Componente | Contributo |
| --- | --- |
| Analisi tecnica | Segnali su trend e momentum |
| Regime di mercato adattivo | Rileva cambi di contesto (bull/bear/side) |
| Drift | Deriva statistica dei prezzi |
| ARIMA | Forecast statistico di serie temporali |
| XGBoost | Classificazione delle condizioni di mercato |
| Pattern storici | Analogie con episodi passati |

Il risultato è una decisione indicativa (**COMPRA**, **VENDI** o **MANTIENI**), con pesi calibrati tramite backtest walk-forward sui dati disponibili. Quando il consenso tra i segnali è debole, il modello **può astenersi** invece di forzare una decisione: una cautela rara in questo tipo di strumenti.

<!-- Sostituisci con uno screenshot reale dell'output di Macaia Fusion -->
<!-- ![Esempio di output di Macaia Fusion](docs/images/maciainvest-fusion.png) -->

## Fonti dati e servizi esterni

- **Yahoo Finance** (tramite `yfinance`): quotazioni e dati storici OHLCV. Non richiede una chiave API nell'applicazione; la disponibilità e la copertura dipendono dal provider.
- **Finnhub**: notizie finanziarie e calendario economico. Richiede una chiave API; per il sentiment, le notizie societarie possono essere recuperate anche da Yahoo Finance senza chiave.
- **Mistral AI**: analisi AI del sentiment e supporto alle analisi. Richiede una chiave API Mistral; senza chiave, il sentiment delle notizie viene stimato localmente con parole chiave finanziarie.

Le chiavi API si configurano dall'applicazione, in **Strumenti → Impostazioni API**, oppure nel file `.env` nella cartella del progetto:

```dotenv
FINNHUB_API_KEY=la_tua_chiave_finnhub
MISTRAL_API_KEY=la_tua_chiave_mistral
```

> ⚠️ Non pubblicare né condividere le tue chiavi API. Le fonti esterne possono modificare disponibilità, copertura, limiti e condizioni d'uso.

<details>
<summary><b>Perché l'aggiornamento della watchlist può essere lento?</b></summary>

Quando aggiorna i dati storici e le valutazioni della watchlist, MacaiaInvest scarica gli strumenti in sequenza e attende **almeno un secondo tra una richiesta e la successiva**. Questo intervallo prudenziale serve a contenere il numero di richieste al provider, ridurre il rischio di essere temporaneamente rallentati o bloccati e usare con attenzione l'accesso ai dati senza chiave API. Di conseguenza, l'aggiornamento di una watchlist ampia può richiedere diversi minuti.

L'attesa è una cautela implementata nell'applicazione, non una quota ufficiale o una garanzia sui limiti imposti dal fornitore: disponibilità e condizioni del servizio restano sotto il controllo del provider.
</details>

## Installazione e avvio

### Requisiti

- Python 3.11 o 3.12 (versioni consigliate per le dipendenze elencate in `requirements.txt`).
- Connessione Internet per scaricare dipendenze e dati aggiornati.
- Chiavi API Finnhub e Mistral per le funzionalità che richiedono tali servizi.

### Avvio dal sorgente (Windows)

```powershell
.\main.ps1
```

Lo script crea o ripara `.venv` con Python 3.12. La finestra iniziale verifica e installa le dipendenze runtime mancanti.

Configurazione manuale:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### macOS e Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

In alternativa, avvia `python main.py`: all'avvio MacaiaInvest controlla le dipendenze e può installare quelle mancanti.

### Eseguibile Windows

```powershell
.\build.ps1
```

Lo script crea o ripara `.venv`, installa e verifica le dipendenze runtime e PyInstaller, quindi genera `download/MacaiaInvest.exe`. In caso di installazione o verifica non riuscita, tenta un ripristino automatico prima di interrompere la build. Quando distribuisci l'eseguibile, rispetta la GPLv3 e gli obblighi delle licenze delle dipendenze incluse.

### Pacchetti macOS e Linux

- macOS: esegui `python3 scripts/build_macos.py` su un Mac. Lo script crea `download/MacaiaInvest.dmg`.
- Linux: esegui `python3 scripts/build_linux.py` su Linux con PyInstaller e `flatpak-builder` disponibili nel PATH. Lo script crea `download/MacaiaInvest-x86_64.flatpak`.

Su macOS e Linux è possibile usare lo stesso comando `.\build.ps1` da PowerShell: il script rileva il sistema operativo e avvia la build nativa. Non tenta una compilazione incrociata da Windows.

> 💡 L'eseguibile precompilato è disponibile anche nella pagina [**Releases**](https://github.com/macaiainvest/MacaiaInvest-app/releases).

## Uso rapido

1. Avvia MacaiaInvest e seleziona uno strumento dalla watchlist.
2. Esamina quotazioni, variazione, valutazione indicativa e grafico dei dati storici.
3. Usa le funzioni di analisi per generare una previsione, simulare scenari, analizzare il sentiment o stimare una durata d'investimento.
4. Configura le chiavi API in **Strumenti → Impostazioni API** per abilitare le funzioni che si basano su Finnhub e Mistral AI.
5. Esporta i dati caricati in CSV o JSON quando necessario.

## Test

```powershell
python -m pytest tests/
```

## Tecnologie

**Linguaggi e GUI:** Python · PyQt6

**Dati e grafici:** Pandas · NumPy · Matplotlib · SQLite

**Fonti di mercato:** yfinance (Yahoo Finance) · Finnhub

**Modelli e previsioni:** ARIMA · Prophet · LSTM · XGBoost · GARCH · Monte Carlo

**AI:** Mistral AI (analisi del sentiment e supporto alle analisi)

## Roadmap

Le proposte per l'evoluzione del progetto e la ricostruzione delle versioni
sono raccolte in [Storia e sviluppi futuri](docs/storia-sviluppi.md).

*(Segnala una funzionalità con una [issue](https://github.com/macaiainvest/MacaiaInvest-app/issues/new).)*

## Contributi

Contributi, segnalazioni di bug e suggerimenti sono benvenuti:

1. Apri una [issue](https://github.com/macaiainvest/MacaiaInvest-app/issues/new) per discutere la modifica.
2. Fai fork del progetto e crea un branch (`git checkout -b feature/nuova-funzione`).
3. Invia una pull request.

## Autore e licenza

MacaiaInvest è stato creato da **MacaiaInvest**.

Il progetto è distribuito secondo la **GNU General Public License, versione 3 o, a scelta, una versione successiva (GPL-3.0-or-later)**. Puoi usarlo, modificarlo e ridistribuirlo nel rispetto dei termini della licenza. Vedi il file [LICENSE](LICENSE) per il testo completo.

## Disclaimer

Le analisi e le previsioni sono stime prodotte da modelli e dati disponibili: possono essere inesatte o incomplete e **non garantiscono risultati futuri**. Questo software è uno strumento di studio e analisi, non un consiglio finanziario. Le fonti esterne possono modificare disponibilità, copertura, limiti e condizioni d'uso in qualsiasi momento.
