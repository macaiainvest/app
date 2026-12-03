# 📜 **Specifiche per lo Sviluppo di MacaiaInvest con Python, Qt e Mistral AI**

---

## 🎯 **Obiettivo Generale**

Sviluppare un'applicazione **desktop in Python + PyQt6** chiamata **MacaiaInvest** che permetta all'utente di:

1. **Analizzare mercati, azioni, commodities e criptovalute** (es. S&amp;P 500, NASDAQ, FTSE MIB, Euro Stoxx 50, MIB, CAC 40).
2. **Visualizzare dati storici e in tempo reale** con grafici interattivi.
3. **Utilizzare Mistral AI** per:
  - Analisi sentimentale di notizie finanziarie.
  - Generazione di report e insight basati su dati.
  - Risposte a domande specifiche sui mercati o titoli.
  - **Stimare il periodo di durata di un investimento** (basato su modelli predittivi, analisi delle news con Mistral, o altri modelli di calcolo).
4. **Gestire token API** per l'accesso a servizi esterni (Mistral, Finnhub).
5. **Integrare modelli predittivi** per previsioni su dati finanziari.
6. **Auto-installazione delle dipendenze**:
  - All'avvio, il programma **verifica la presenza delle dipendenze**.
  - Se mancano, **le installa automaticamente** senza richiedere conferma all'utente.
  - **Finestra di avvio con progress bar** che mostra lo stato dell'installazione.
7. **Logo e informazioni**:
  - Utilizzare il file **`logo.svg`** presente nella **stessa cartella del progetto**.
  - Il logo deve essere visualizzato:
    - Nella **finestra di avvio** (insieme alla progress bar).
    - Nella voce di menu **Help -&gt; Informazioni su MacaiaInvest**, dove deve essere scritto: *"Un prodotto realizzato da MacaiaInvest".*
8. **Licenza GPLv3**:
  - Il programma deve essere **rilasciato con licenza GPLv3**.
  - Includere il **testo della licenza** in tutti i file sorgente (header).
  - Aggiungere un **link alla licenza** nella voce di menu **Help -&gt; Licenza GPLv3**.
9. **Localizzazione**:
  - Il programma deve supportare **3 lingue predefinite**: italiano (default), inglese, francese.
  - **Sistema per cambiare lingua** (menu o dialog dedicato).
  - I testi devono essere **tradotti** in tutte e 3 le lingue.

---

## 📁 **Struttura del Progetto**

```
MacaiaInvest/
│
├── main.py                      # Entry point dell'applicazione (con auto-installazione dipendenze)
├── config/
│   ├── settings.py              # Gestione token API e configurazioni generali
│   └── translations/            # File di traduzione (it, en, fr)
│       ├── macaiainvest_it.qm    # Traduzioni italiano
│       ├── macaiainvest_en.qm    # Traduzioni inglese
│       └── macaiainvest_fr.qm    # Traduzioni francese
│
├── api/
│   ├── mistral_client.py        # Client per interagire con Mistral AI
│   └── finnhub_client.py        # Client per recuperare dati da Finnhub
│
├── models/
│   ├── time_series/             # Modelli per analisi di serie temporali
│   │   ├── arima_model.py        # Modello ARIMA per previsioni
│   │   ├── prophet_model.py      # Modello Prophet per previsioni con trend e stagionalità
│   │   └── lstm_model.py         # Modello LSTM per previsioni complesse
│   │
│   ├── classification/          # Modelli per classificazione
│   │   └── xgboost_model.py      # Modello XGBoost per decisioni di compravendita
│   │
│   ├── simulation/              # Modelli per simulazioni
│   │   ├── monte_carlo.py        # Simulazioni Monte Carlo per valutazione rischi
│   │   └── garch_model.py        # Modello GARCH per volatilità
│   │
│   └── game_theory/              # Modelli basati su teoria dei giochi
│       └── nash_equilibrium.py   # Analisi strategiche con equilibrio di Nash
│
├── ui/
│   ├── main_window.py           # Finestra principale con menu e grafici
│   ├── startup_window.py        # Finestra di avvio con progress bar per l'installazione dipendenze
│   ├── charts.py                # Gestione dei grafici (Matplotlib/Plotly)
│   ├── dialogs/                 # Finestre di dialogo
│   │   ├── settings_dialog.py   # Dialog per impostare i token API
│   │   ├── analysis_dialog.py   # Dialog per analisi avanzate
│   │   ├── investment_duration_dialog.py  # Dialog per stima durata investimento
│   │   ├── export_dialog.py     # Dialog per esportare dati
│   │   └── language_dialog.py   # Dialog per cambiare lingua
│   └── styles.py                # Stili CSS per l'interfaccia
│
├── data/
│   └── database.py              # Gestione dati locali (SQLite)
│
├── logo.svg                     # Logo dell'applicazione (nella root del progetto)
│
├── utils/
│   ├── helpers.py               # Funzioni di utilità (es. parsing dati)
│   ├── logger.py                # Gestione logging
│   └── dependency_installer.py  # Gestione auto-installazione dipendenze
│
├── tests/                       # Test unitari (obbligatori)
│   ├── test_api.py              # Test per i client API
│   ├── test_models.py           # Test per i modelli predittivi
│   └── test_ui.py               # Test per l'interfaccia utente
│
├── .env                         # File per i token API
├── requirements.txt             # Dipendenze Python
├── LICENSE                      # Licenza GPLv3
└── README.md                    # Documentazione del progetto
```

---

## 📌 **Funzionalità Principali**

### 1. **Auto-Installazione Dipendenze**

- **All'avvio del programma**:
  - Verifica la presenza di tutte le dipendenze elencate in `requirements.txt`.
  - Se mancano, **installa automaticamente** le dipendenze usando `pip`.
  - **Finestra di avvio** con:
    - Logo `logo.svg` (centrato in alto).
    - **Progress bar** che mostra lo stato dell'installazione.
    - Messaggi di stato (es. "Installazione di pandas...", "Installazione completata!").
  - **Nessuna conferma richiesta** all'utente.

### 2. **Interfaccia Utente (PyQt6)**

- **Finestra principale** con:
  - **Menu a tendina** per selezionare:
    - **Mercati** (es. S&amp;P 500, NASDAQ, FTSE MIB, Euro Stoxx 50, MIB, CAC 40).
    - **Azioni** (es. AAPL, MSFT, TSLA, AMZN).
    - **Commodities** (es. oro `GC=F`, petrolio `CL=F`, grano `ZC=F`).
    - **Criptovalute** (es. Bitcoin `BTC-USD`, Ethereum `ETH-USD`).
  - **Pulsanti** per:
    - Caricare dati storici.
    - Analizzare sentiment con Mistral AI.
    - Generare previsioni con modelli selezionati.
    - **Stimare la durata di un investimento** (nuova funzionalità).
    - Salvare/esportare dati (CSV, PDF).
  - **Area grafici** per visualizzare:
    - Dati storici.
    - Previsioni.
    - Confronto tra più asset.
  - **Area testo** per visualizzare:
    - Risultati analisi Mistral.
    - Report generati.
    - Errori o messaggi di stato.
- **Finestre di dialogo**:
  - **Impostazioni API**: Inserimento/modifica token per Mistral e Finnhub.
  - **Analisi avanzata**: Parametri per modelli predittivi (es. periodo di previsione, tipo di modello).
  - **Stima durata investimento**:
    - Input: simbolo, orizzonte temporale, tolleranza al rischio.
    - Output: periodo consigliato (es. "3-6 mesi") + spiegazione basata su Mistral o modelli predittivi.
  - **Esporta dati**: Selezione formato (CSV, JSON) e percorso.
  - **Cambio lingua**: Selezione tra italiano, inglese, francese.
- **Menu bar** con voci per:
  - **File**: Apri, salva, esci.
  - **Analisi**: Dati storici, previsioni, analisi sentimentale, stima durata investimento, simulazione portafoglio.
  - **Strumenti**: Impostazioni API, gestione token, cambio lingua.
  - **Aiuto**: Guida, Informazioni su MacaiaInvest (con logo e autore), Licenza GPLv3.

### 3. **Logo e Informazioni**

- **Logo `logo.svg`**:
  - Deve essere visualizzato nella **finestra di avvio** (accanto alla progress bar).
  - Deve essere visualizzato nella **finestra "Informazioni su MacaiaInvest"** (menu Help).
  - Nella finestra "Informazioni su MacaiaInvest" deve essere scritto: *"Un prodotto realizzato da MacaiaInvest"*.

### 4. **Licenza GPLv3**

- **Header in tutti i file sorgente**:
  ```python
  # MacaiaInvest - A financial analysis tool
  # Copyright (C) 2026 MacaiaInvest
  #
  # This program is free software: you can redistribute it and/or modify
  # it under the terms of the GNU General Public License as published by
  # the Free Software Foundation, either version 3 of the License, or
  # (at your option) any later version.
  #
  # This program is distributed in the hope that it will be useful,
  # but WITHOUT ANY WARRANTY; without even the implied warranty of
  # MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
  # GNU General Public License for more details.
  #
  # You should have received a copy of the GNU General Public License
  # along with this program. If not, see <https://www.gnu.org/licenses/>.
  ```
- **Link alla licenza**:
  - Aggiungere una voce nel menu **Help -&gt; Licenza GPLv3** che apre il file `LICENSE` in una finestra di testo o nel browser.

### 5. **Localizzazione (3 Lingue)**

- **Lingue supportate**: Italiano (default), Inglese, Francese.
- **Sistema di traduzione**:
  - Usare **Qt Linguist** o **gettext** per gestire le traduzioni.
  - File di traduzione in `config/translations/`.
  - **Menu per cambiare lingua**: Voce in **Strumenti -&gt; Cambia Lingua** o dialog dedicato.
- **Testi da tradurre**:
  - Tutti i testi dell’interfaccia (menu, pulsanti, messaggi, ecc.).
  - Messaggi di errore e avviso.

---

## 📌 **Funzionalità Aggiuntive**

### **Modello Predittivo per Stima Durata Investimento**

- **Obiettivo**: Stimare il **periodo ottimale di detenzione** di un investimento (es. "3-6 mesi", "1-2 anni").
- **Input**:
  - Simbolo (es. `AAPL`).
  - Orizonte temporale (es. "breve termine", "lungo termine").
  - Tollerenza al rischio (es. "bassa", "media", "alta").
  - Dati storici e news recenti.
- **Metodologia**:
  - **Analisi delle news con Mistral AI**:
    - Mistral analizza le notizie recenti sul simbolo per identificare **tendenze macroeconomiche** o **eventi rilevanti** (es. "La Fed ha annunciato un aumento dei tassi, che potrebbe impattare il settore tech nei prossimi 6 mesi").
  - **Modelli predittivi**:
    - Usare **Prophet** o **ARIMA** per prevedere l’andamento futuro del prezzo.
    - Usare **Monte Carlo** per simulare scenari di rischio.
  - **Regole euristiche**:
    - Se la **volatilità** è alta, suggerire un periodo **breve**.
    - Se le **previsioni** mostrano un trend positivo, suggerire un periodo **medio-lungo**.
    - Se le **news** segnalano rischi (es. recessione), suggerire un periodo **breve** o "attendi".
- **Output**:
  - Periodo consigliato (es. "3-6 mesi").
  - Spiegazione testuale (es. "Basato sull’analisi delle news e sulle previsioni di Prophet, il periodo ottimale per detenzione è 3-6 mesi. La volatilità attuale suggerisce di evitare un orizzonte troppo lungo.").

---

## 📊 **Flusso di Lavoro**

1. **Avvio dell’applicazione**:
  - Mostra **finestra di avvio** con logo e progress bar.
  - Verifica e installa **dipendenze mancanti** automaticamente.
  - Al completamento, mostra la **finestra principale**.
2. **Utente seleziona un asset** (azione, commodity, cripto) dal menu a tendina.
3. **Caricamento dati**:
  - L’applicazione recupera **dati storici** da Finnhub.
  - Opzionalmente, salva i dati in **SQLite** per uso futuro.
4. **Visualizzazione**:
  - Grafico dell’andamento storico.
  - Tabella con dati numerici (es. prezzi, volumi).
5. **Analisi**:
  - **Mistral AI**: Analisi sentimentale di notizie o generazione report.
  - **Modelli predittivi**: Previsioni con ARIMA, Prophet, LSTM, ecc.
  - **Stima durata investimento**: Analisi basata su news, modelli predittivi e regole euristiche.
6. **Esportazione**:
  - Dati in CSV/JSON.
  - Grafici in immagine (PNG, SVG).
  - Report in PDF.

---

## 🛠 **Requisiti Tecnici**

### **Linguaggio e Framework**

- **Linguaggio**: Python 3.10+.
- **Framework UI**: PyQt6.
- **Librerie principali**:
  - `PyQt6` (interfaccia grafica).
  - `requests` (chiamate API).
  - `pandas` (manipolazione dati).
  - `matplotlib`/`plotly` (grafici).
  - `python-dotenv` (gestione token).
  - `statsmodels`, `fbprophet`, `tensorflow`, `xgboost`, `nashpy`, `arch` (modelli predittivi).
  - `sqlite3` (database locale).
  - `pip` (per auto-installazione dipendenze).

### **API Esterne**

- **Finnhub**:
  - **Token**: Richiesto (piano gratuito: 60 chiamate/minuto).
  - **Dati disponibili**: Dati storici, news, macroeconomia, calendario economico.
- **Mistral AI**:
  - **Token**: Richiesto (costi variabili).
  - **Modello**: `mistral-medium`.

### **Dipendenze**

```
PyQt6==6.4.0
requests==2.31.0
pandas==2.0.3
matplotlib==3.7.2
plotly==5.15.0
python-dotenv==1.0.0
statsmodels==0.14.0
fbprophet==1.1.4
tensorflow==2.12.0
xgboost==1.7.5
nashpy==0.0.19
arch==5.4.0
numpy==1.24.3
sqlite3==3.41.2
```

---

## 📌 **Specifiche Tecniche Dettagliate**

### **1. Auto-Installazione Dipendenze (`utils/dependency_installer.py`)**

- **Funzionalità**:
  - Legge `requirements.txt`.
  - Verifica se ogni dipendenza è installata (`pip list`).
  - Installa le dipendenze mancanti con `pip install`.
  - Mostra lo stato nella **progress bar** (es. "Installazione di pandas... 50%").
- **Gestione errori**:
  - Se l’installazione fallisce, mostra un messaggio di errore con il nome della dipendenza problematica.
  - Permette di **riprovare** o **usare l’applicazione senza la dipendenza** (se non critica).

### **2. Finestra di Avvio (`ui/startup_window.py`)**

- **Componenti**:
  - Logo `logo.svg` (centrato in alto).
  - Progress bar (centrata).
  - Label con messaggio di stato (es. "Verifica dipendenze...", "Installazione di numpy...").
  - Pulsante "Annulla" (opzionale, per interrompere l’installazione).
- **Comportamento**:
  - Viene mostrata **all’avvio** dell’applicazione.
  - Scompare automaticamente al completamento dell’installazione.

### **3. Modulo `config/settings.py`**

- **Funzionalità**:
  - Caricamento token API da `.env`.
  - Validazione presenza token.
  - Gestione errori (es. file `.env` mancante).

### **4. Modulo `api/finnhub_client.py`**

- **Metodi principali**:
  - `get_historical_data(symbol, resolution, from_date, to_date)`: Recupera dati storici.
  - `get_realtime_data(symbol)`: Recupera dati in tempo reale.
  - `get_news(symbol=None, category=None)`: Recupera notizie finanziarie.
  - `get_macro_data(indicator, from_date, to_date)`: Recupera dati macroeconomici.
  - `get_economic_calendar(from_date, to_date)`: Recupera eventi economici futuri.

### **5. Modulo `api/mistral_client.py`**

- **Metodi principali**:
  - `analyze_sentiment(text)`: Analizza il sentiment di un testo.
  - `generate_report(data)`: Genera un report finanziario.
  - `answer_question(question, context)`: Risponde a una domanda specifica.
  - `estimate_investment_duration(symbol, horizon, risk_tolerance)`: Stima la durata ottimale di un investimento.

### **6. Modulo `models/`**

- **Time Series Forecasting**:
  - `arima_model.py`: Implementazione ARIMA.
  - `prophet_model.py`: Implementazione Prophet.
  - `lstm_model.py`: Implementazione LSTM.
- **Classification**:
  - `xgboost_model.py`: Classificazione compravendita.
- **Simulation**:
  - `monte_carlo.py`: Simulazioni Monte Carlo.
  - `garch_model.py`: Modello GARCH per volatilità.
- **Game Theory**:
  - `nash_equilibrium.py`: Analisi strategiche.

### **7. Modulo `ui/main_window.py`**

- **Componenti principali**:
  - Menu a tendina per selezione asset.
  - Pulsanti per azioni (carica dati, analizza, prevedi, stima durata investimento, esporta).
  - Area grafici (Matplotlib/Plotly).
  - Area testo per risultati.
- **Segnali e slot**:
  - Connessione tra pulsanti e funzioni.
  - Aggiornamento grafici in tempo reale.

### **8. Modulo `ui/charts.py`**

- **Funzionalità**:
  - Creazione grafici con Matplotlib/Plotly.
  - Integrazione con Qt (`FigureCanvasQTAgg`).
  - Gestione interattività (zoom, pan).

### **9. Modulo `data/database.py`**

- **Funzionalità**:
  - Salvataggio dati storici in SQLite.
  - Recupero dati salvati.
  - Gestione tabelle per:
    - Dati storici (`stock_data`).
    - Risultati analisi (`analysis_results`).

### **10. Test Unitari (`tests/`)**

- **Obbligatori** per ogni modulo principale:
  - `test_api.py`: Test per i client API (Finnhub, Mistral).
  - `test_models.py`: Test per i modelli predittivi.
  - `test_ui.py`: Test per l’interfaccia utente (es. verifica che i pulsanti funzionino).
- **Strumenti**:
  - Usare `unittest` o `pytest`.
  - Mock delle API esterne per evitare chiamate reali.

---

## 🎯 **Casi d’Uso**

### **1. Analisi di un Titolo**

1. Utente seleziona un’azione (es. `AAPL`).
2. Applicazione recupera dati storici da Finnhub.
3. Utente visualizza grafico andamento prezzi.
4. Utente clicca "Analizza Sentiment":
  - Applicazione recupera notizie su `AAPL` da Finnhub.
  - Mistral AI analizza il sentiment delle notizie.
  - Risultati mostrati in area testo.
5. Utente clicca "Prevedi Andamento":
  - Applicazione usa Prophet per prevedere i prossimi 30 giorni.
  - Grafico previsioni mostrato.
  - Mistral AI genera un report basato sui dati.

### **2. Stima Durata Investimento**

1. Utente seleziona un asset (es. `AAPL`).
2. Utente clicca "Stima Durata Investimento".
3. Applicazione:
  - Recupera dati storici e news recenti.
  - Usa **Mistral AI** per analizzare le news e identificare tendenze.
  - Usa **Prophet/ARIMA** per prevedere l’andamento futuro.
  - Applica **regole euristiche** (volatilità, trend, rischio).
4. Output:
  - Periodo consigliato (es. "3-6 mesi").
  - Spiegazione testuale (es. "Basato sulle news recenti e sulle previsioni, il periodo ottimale è 3-6 mesi.").

### **3. Confronto tra Asset**

1. Utente seleziona due asset (es. `AAPL` e `MSFT`).
2. Applicazione recupera dati storici per entrambi.
3. Utente visualizza grafico comparativo.
4. Utente clicca "Analizza con Mistral":
  - Mistral AI confronta le performance dei due asset.
  - Suggerisce quale asset è più promettente.

### **4. Analisi Macroeconomica**

1. Utente seleziona "Dati Macroeconomici" dal menu.
2. Applicazione recupera dati su:
  - Inflazione (CPI).
  - Tassi di interesse (Fed, BCE).
  - PIL (GDP).
3. Utente visualizza grafici andamento.
4. Utente clicca "Analizza con Mistral":
  - Mistral AI spiega l’impatto dei dati macro sul mercato.

### **5. Simulazione di Portafoglio**

1. Utente inserisce composizione portafoglio (es. 50% AAPL, 30% MSFT, 20% oro).
2. Applicazione recupera dati storici per ogni asset.
3. Utente clicca "Simula Rischio":
  - Applicazione usa **Monte Carlo** per simulare scenari.
  - Mostra distribuzione dei rendimenti.
  - Mistral AI genera suggerimenti per ottimizzare il portafoglio.

---

## ⚙️ **Integrazione con Finnhub**

### **Endpoint Principali**


| **Endpoint**         | **Descrizione**                            | **Parametri Obbligatori**            | **Parametri Opzionali**            |
| -------------------- | ------------------------------------------ | ------------------------------------ | ---------------------------------- |
| `/quote`             | Dati in tempo reale per un simbolo         | `symbol`                             | -                                  |
| `/candle`            | Dati storici (candlestick)                 | `symbol`, `resolution`, `from`, `to` | `adjusted` (bool)                  |
| `/news`              | Notizie finanziarie                        | -                                    | `symbol`, `category`, `from`, `to` |
| `/economic-calendar` | Calendario economico                       | -                                    | `from`, `to`, `country`            |
| `/macro-indicators`  | Indicatori macroeconomici (CPI, GDP, ecc.) | `indicator`                          | `from`, `to`                       |


### **Gestione Errori**

- **Token non valido**: Messaggio "Token Finnhub non valido. Verificare in Impostazioni."
- **Limite API raggiunto**: Messaggio "Limite chiamate API raggiunto. Attendere o aggiornare piano."
- **Simbolo non trovato**: Messaggio "Simbolo non valido. Verificare il nome."
- **Dati non disponibili**: Messaggio "Nessun dato disponibile per il periodo selezionato."

---

## 📊 **Modelli Predittivi: Dettagli Implementazione**

### **1. ARIMA (`models/time_series/arima_model.py`)**

- **Input**: Serie temporale di prezzi (es. `close` di un’azione).
- **Output**: Previsione per `n` periodi futuri.
- **Parametri**: `p`, `d`, `q` (ordine del modello).
- **Libreria**: `statsmodels.tsa.arima.model.ARIMA`.

### **2. Prophet (`models/time_series/prophet_model.py`)**

- **Input**: Serie temporale con colonne `ds` (data) e `y` (valore).
- **Output**: Previsione con intervalli di confidenza.
- **Parametri**: `daily_seasonality`, `yearly_seasonality`, `seasonality_mode`.
- **Libreria**: `fbprophet.Prophet`.

### **3. LSTM (`models/time_series/lstm_model.py`)**

- **Input**: Serie temporale normalizzata.
- **Output**: Previsione per `n` periodi futuri.
- **Parametri**: `n_steps`, `n_features`, `epochs`, `batch_size`.
- **Libreria**: `tensorflow.keras.models.Sequential`.

### **4. XGBoost (`models/classification/xgboost_model.py`)**

- **Input**: Feature tabellari (es. prezzi, volumi, indicatori tecnici).
- **Output**: Classificazione (es. `buy`, `sell`, `hold`).
- **Parametri**: `n_estimators`, `max_depth`, `learning_rate`.
- **Libreria**: `xgboost.XGBClassifier`.

### **5. Nash Equilibrium (`models/game_theory/nash_equilibrium.py`)**

- **Input**: Matrice dei payoff per giocatori.
- **Output**: Equilibri di Nash (strategie ottimali).
- **Libreria**: `nashpy.Game`.

### **6. Monte Carlo (`models/simulation/monte_carlo.py`)**

- **Input**: Prezzo attuale, rendimento medio, deviazione standard, numero di simulazioni, orizzonte temporale.
- **Output**: Distribuzione dei prezzi futuri.
- **Libreria**: `numpy.random.normal`.

### **7. GARCH (`models/simulation/garch_model.py`)**

- **Input**: Serie temporale di rendimenti.
- **Output**: Previsione volatilità.
- **Parametri**: `p`, `q` (ordine del modello).
- **Libreria**: `arch.model.GARCH`.

---

## 🎨 **Interfaccia Utente: Dettagli**

### **1. Finestra Principale**

- **Layout**:
  - **Barra menu** in alto (File, Analisi, Strumenti, Aiuto).
  - **Area selezione asset** (menu a tendina + pulsanti).
  - **Area grafici** (centrale, 60% dello schermo).
  - **Area risultati** (testo, 20% dello schermo).
  - **Barra stato** (messaggi di errore/avviso).

### **2. Menu**

- **File**: Apri, salva, esci.
- **Analisi**: Dati storici, previsioni, analisi sentimentale, stima durata investimento, simulazione portafoglio.
- **Strumenti**: Impostazioni API, gestione token, cambio lingua.
- **Aiuto**: Guida, Informazioni su MacaiaInvest (con logo e autore), Licenza GPLv3.

### **3. Grafici**

- **Tipologie**: Linea, Candlestick, Istogramma, Box plot, Heatmap.
- **Interattività**: Zoom, pan, hover, selezione periodo.

### **4. Finestre di Dialogo**

- **Impostazioni API**: Campi per token Mistral e Finnhub + pulsante "Test Connessione".
- **Analisi Avanzata**: Selezione modello predittivo + parametri.
- **Stima Durata Investimento**: Input per simbolo, orizzonte temporale, tolleranza al rischio.
- **Esporta Dati**: Selezione formato (CSV, JSON, PDF) e percorso.
- **Cambio Lingua**: Selezione tra italiano, inglese, francese.

---

## 📥 **Gestione Dati Locali**

### **1. Database SQLite**

- **Tabelle**:
  - `stock_data`: Dati storici (symbol, date, open, high, low, close, volume).
  - `analysis_results`: Risultati analisi (symbol, analysis\_type, result, timestamp).

### **2. Funzionalità**

- Salvataggio automatico dati storici.
- Aggiornamento dati (evitare chiamate API ridondanti).
- Esportazione in CSV/JSON.

---

## 🔧 **Requisiti Non Funzionali**

### **1. Prestazioni**

- Caricamento dati storici: &lt; 2 secondi.
- Analisi Mistral: &lt; 5 secondi.
- Previsioni: &lt; 3 secondi.
- **Ottimizzazioni**: Caching dati, threading per operazioni lunghe.

### **2. Usabilità**

- Interfaccia intuitiva.
- Messaggi di errore chiari (in italiano, inglese, francese).
- Guida in-linea (tooltip).

### **3. Sicurezza**

- Token API in `.env` (non nel codice).
- Validazione input.
- Logging (senza dati sensibili).

### **4. Manutenibilità**

- Codice modulare.
- Commenti e docstring.
- Test unitari **obbligatori**.

---

## 📌 **Note Finali**

- **Token API**: Escludere `.env` da Git (`.gitignore`).
- **Limitazioni API**: Finnhub (60 chiamate/minuto), Mistral (verificare costi).
- **Estendibilità**: Progetto modulare per aggiungere:
  - Nuovi modelli predittivi.
  - Nuove fonti dati.
  - Nuove funzionalità (es. alert in tempo reale).

---

## 🚀 **Output Atteso**

Un’applicazione desktop **completa, moderna e professionale** che:

1. **Analizza mercati, azioni e commodities** con dati reali.
2. **Visualizza grafici interattivi** di andamento prezzi.
3. **Usa Mistral AI** per analisi sentimentale, report e **stima durata investimento**.
4. **Integra modelli predittivi** (ARIMA, Prophet, LSTM, ecc.).
5. **Gestisce token API** in modo sicuro.
6. **Si auto-installa** all’avvio (dipendenze).
7. **Supporta 3 lingue** (italiano, inglese, francese).
8. **È open-source con licenza GPLv3** (con link alla licenza nel menu).
9. **Include test unitari** per ogni modulo principale.

---

## 🔥 **Istruzioni per Claude Sonnet**

1. **Sviluppa il progetto** seguendo le specifiche sopra descritte.
2. **Assicurati che**:
  - Il nome del progetto sia **MacaiaInvest**.
  - L’applicazione **carichi i token API da `.env`**.
  - I **grafici siano interattivi** e ben integrati in Qt.
  - **Mistral AI** sia usato per:
    - Analisi sentimentale.
    - Generazione report.
    - **Stima durata investimento** (nuova funzionalità).
  - I **dati possano essere esportati** in CSV/JSON.
  - L’interfaccia sia **intuitiva** e con **menu completi**.
  - **Logo `logo.svg`** (presente nella cartella del progetto) sia visualizzato nella finestra di avvio e in "Informazioni su MacaiaInvest".
  - **Licenza GPLv3** sia inclusa in tutti i file sorgente e nel menu Aiuto.
  - **Test unitari** siano presenti per ogni modulo principale.
3. **Aggiungi commenti** al codice per spiegare le parti chiave.
4. **Testa il codice** con dati reali (es. `AAPL`, `GC=F`, `BTC-USD`).
5. **Ottimizza il codice** per:
  - **Gestione errori** (es. API non disponibili, token scaduti).
  - **Prestazioni** (es. caching dati, threading per operazioni lunghe).
  - **Usabilità** (es. messaggi di errore chiari, UI reattiva).
6. **Struttura il codice** in modo **modulare** per permettere future estensioni.
7. **Documenta** il codice con docstring e commenti.
8. **Implementa il sistema di localizzazione** per italiano, inglese e francese.

---

## 📜 **Esempio di Flusso di Lavoro**

1. **Utente avvia MacaiaInvest** → Vede **finestra di avvio** con logo e progress bar per l’installazione dipendenze.
2. **Dipendenze installate** → Mostra **finestra principale** con menu a tendina per selezionare un asset.
3. **Utente seleziona `AAPL`** → L’applicazione recupera dati storici da Finnhub e li mostra in un grafico.
4. **Utente clicca "Analizza Sentiment"** → L’applicazione:
  - Recupera notizie su `AAPL` da Finnhub.
  - Chiede a Mistral AI di analizzare il sentiment.
  - Mostra risultati in area testo.
5. **Utente clicca "Stima Durata Investimento"** → L’applicazione:
  - Analizza news e dati storici.
  - Stima il periodo ottimale (es. "3-6 mesi").
  - Mostra spiegazione testuale.
6. **Utente clicca "Esporta Dati"** → L’applicazione salva i dati in CSV.

---

## 🎯 **Obiettivo Finale**

Un **tool finanziario open-source, completo e professionale** che permetta all’utente di:

- **Analizzare dati di mercato** (azioni, commodities, cripto).
- **Visualizzare grafici interattivi**.
- **Usare Mistral AI** per analisi avanzate e **stima durata investimento**.
- **Generare previsioni** con modelli predittivi.
- **Esportare dati e report** per analisi successive.
- **Essere auto-installante** e **multi-lingua** (italiano, inglese, francese).
- **Rispettare la licenza GPLv3**.
- **Includere il logo `logo.svg`** nella finestra di avvio e in "Informazioni su MacaiaInvest".


Ottimizza il codice in modo da renderlo il più efficiente possibile sfruttando tutte le librerie del caso ad esempio per implementazione di Monte Carlo usa librerie come NumPy, SciPy, Pandas e parallelizzazione
implementa anche schema dei giochi di John Nash etc, proprio come fosse un sistema di alto livello come BlackRock: Aladdin, Renaissance Technologies (Medallion Fund), Bloomberg Terminal. Ma con le funzionalità indicate

in questa cartella docs, inserisci tutta la documentazione, schemi degli algoritmi che sviluppi e formule che hai sviluppato.
Predisponi anche una modalità grafica per inserire i token di mistral ed altri necessari