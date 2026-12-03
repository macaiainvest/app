# Guida all'uso di MacaiaInvest

## 1. Avvio dell'applicazione

All'avvio viene mostrata una finestra con logo e barra di progresso: MacaiaInvest
verifica le dipendenze Python necessarie e installa automaticamente quelle
mancanti. Al termine si apre la finestra principale.

## 2. Configurare le chiavi API

Prima di usare le funzioni online (dati di mercato, notizie, analisi AI) apri
**Strumenti -> Impostazioni API** e inserisci:

- **Token Finnhub**: necessario per dati storici, quotazioni, news e calendario economico.
- **Token Mistral AI**: necessario per analisi sentimentale, report e stima durata investimento.

Le chiavi vengono salvate nel file `.env` nella cartella del progetto.

## 3. Selezionare un asset

Nella finestra principale usa i menu a tendina per scegliere:

- un **mercato** (S&P 500, NASDAQ, FTSE MIB, Euro Stoxx 50, MIB, CAC 40);
- un'**azione** (es. AAPL, MSFT, TSLA, AMZN);
- una **commodity** (oro, petrolio, grano);
- una **criptovaluta** (Bitcoin, Ethereum).

Premi **Carica dati storici** per scaricare l'ultimo anno di quotazioni e
visualizzarle nel grafico.

## 4. Analisi disponibili

- **Analizza sentiment**: recupera le news recenti sul simbolo selezionato e
  ne analizza il sentiment tramite Mistral AI.
- **Genera previsione**: apre una finestra di configurazione dove scegliere il
  modello predittivo (ARIMA, Prophet, LSTM, XGBoost, Monte Carlo, GARCH) e il
  periodo di previsione.
- **Stima durata investimento**: inserisci simbolo, orizzonte temporale e
  tolleranza al rischio per ottenere un periodo di detenzione consigliato,
  basato su volatilità, trend previsto e analisi delle news con Mistral AI.
- **Simulazione portafoglio** (menu Analisi): esegue una simulazione Monte
  Carlo sui dati correnti per stimare il rischio (Value at Risk).

## 5. Esportare i dati

Premi **Esporta dati** (o menu File) per salvare i dati caricati in formato
CSV o JSON nel percorso desiderato.

## 6. Cambiare lingua

Da **Strumenti -> Cambia lingua** puoi selezionare Italiano, Inglese o
Francese. Riavvia l'applicazione per applicare la nuova lingua a tutta
l'interfaccia.

## 7. Informazioni e licenza

Il menu **Aiuto** contiene:

- questa **Guida**;
- **Informazioni su MacaiaInvest**, con il logo e il credito all'autore;
- **Licenza GPLv3**, che apre il testo completo della licenza.

---
*MacaiaInvest - Un prodotto realizzato da MacaiaInvest. Distribuito con licenza GNU GPLv3.*
