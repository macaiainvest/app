# Storia degli sviluppi di MacaiaInvest

Questo documento ricostruisce l'evoluzione del progetto usando i commit e i
file presenti nel repository. La cronologia Git consultata non contiene tag di
release e riporta date non attendibili; per questo gli sviluppi sono presentati
in ordine di commit, senza date.

La dicitura **1.0.0** indica qui la prima versione funzionale del progetto,
come riferimento descrittivo: non risulta una release ufficiale numerata o un
tag Git `v1.0.0`.

## Versione iniziale — baseline 1.0.0 non numerata

Il progetto parte da una specifica e arriva alla prima applicazione desktop
pubblicata, realizzata in Python e PyQt6. La base iniziale comprende:

- watchlist e analisi di strumenti finanziari con grafici dei prezzi;
- analisi tecnica e modelli di previsione, tra cui ARIMA, Prophet e LSTM;
- classificazione con XGBoost e modelli di volatilità e simulazione, inclusi
  GARCH e Monte Carlo;
- strumenti basati sulla teoria dei giochi e calcolo di equilibri di Nash;
- stima della durata di un investimento;
- collegamenti a Finnhub e Mistral AI per dati e analisi;
- impostazioni, traduzioni in italiano, inglese e francese, archivio locale
  SQLite ed esportazione dei dati;
- organizzazione modulare del codice e primi test.

La baseline è documentata dai commit iniziali, in particolare `4a1f503`,
`a496d9b` e `6b2c208`.

## Consolidamento e distribuzione

I passaggi successivi hanno reso più semplice installare, avviare e distribuire
l'applicazione:

- documentazione delle procedure di compilazione per Windows;
- controllo e installazione delle dipendenze all'avvio, con miglioramenti agli
  script di setup e di build;
- aggiunta di un eseguibile Windows;
- predisposizione di build e workflow di rilascio per Windows, macOS e Linux;
- aggiornamento della documentazione d'uso e dei test associati.

Questi interventi sono rintracciabili, tra gli altri, nei commit `edb81b8`,
`53b8df9`, `75b9d51` e `3e10d91`.

## Versione 2.0.0

Con la versione `2.0.0` il progetto amplia le analisi e aggiorna l'interfaccia.
Tra gli sviluppi registrati nella cronologia:

- analisi di scenario e backtesting;
- calendario economico e nuove finestre per simulazioni e backtest;
- visualizzazioni e grafici aggiuntivi per i risultati delle analisi;
- evoluzione dei modelli di previsione e della simulazione Monte Carlo;
- aggiornamenti all'interfaccia, alle traduzioni e ai test;
- impostazione esplicita della versione applicativa `2.0.0`.

I commit `7344384` e `5809828` documentano rispettivamente l'introduzione delle
funzionalità di analisi e l'impostazione della versione.

## Aggiornamenti successivi inclusi nell'attuale 2.0.0

La cronologia prosegue con miglioramenti alla gestione delle fonti esterne:

- maggiore continuità nell'accesso ai dati quando non sono configurate le
  credenziali Finnhub o Mistral, usando Yahoo Finance dove disponibile;
- analisi del sentiment delle notizie con un metodo locale quando Mistral non è
  configurato, con alternative quando le notizie non sono disponibili;
- aggiornamenti alle impostazioni, all'interfaccia e ai test relativi a questi
  percorsi.

Questi interventi risultano nel commit `6d6557d`. La versione applicativa
rimane `2.0.0`.

## Versione 2.1.0

La versione applicativa `2.1.0` raccoglie gli sviluppi della roadmap in
strumenti più trasparenti e verificabili:

- **Documentazione inglese:** aggiunto un README completo in inglese, in linea
  con le guide disponibili in italiano, inglese e francese.
- **Temi e accessibilità:** selezione persistente del tema chiaro o scuro,
  inclusi i grafici; indicatori di focus visibili per la navigazione da
  tastiera.
- **Report di backtesting:** confronti con il benchmark compra-e-mantieni,
  costi di transazione configurabili per lato, rendimenti e volatilità
  annualizzati, rapporto di Sharpe e drawdown. Le finestre sono non
  sovrapposte; il modello non include slippage, finanziamento o costi di
  prestito titoli.
- **Analisi di portafoglio:** analisi storica a pesi uguali dei titoli con dati
  già caricati, matrice di correlazione, volatilità annualizzata, VaR storico,
  expected shortfall e drawdown massimo. Sono statistiche del campione, non
  previsioni.
- **Calendario mensile:** navigazione per mese e filtro locale per simbolo o
  evento; viste per indicatori economici, risultati societari e dividendi
  tramite Finnhub. La vista dividendi richiede il simbolo dell'azienda.
- **Storico del sentiment:** riepilogo delle analisi già salvate per i titoli,
  con fonte, data e indicazione di anzianità. Non genera analisi né notizie
  nuove in background.
- **Avvisi di prezzo:** soglie configurabili sopra o sotto il prezzo; gli
  attraversamenti vengono controllati quando si aggiornano le quotazioni, non
  in tempo reale.
- **Provenienza dei dati:** fonte, ora di recupero, ultimo dato osservato e
  numero di righe sono mostrati nell'interfaccia. L'ora di recupero non
  certifica l'ora di pubblicazione del provider.
- **Affidabilità delle previsioni:** l'interfaccia espone il punteggio storico
  restituito dalla taratura e specifica che la metrica dipende dal modello e
  non è sempre confrontabile; il punteggio non è una probabilità di successo.
  Vedi [Attendibilità delle previsioni](forecast_reliability.md).
- **Sito web statico:** vetrina responsive con pagine indicizzabili in tre
  lingue, selezione della lingua del browser, metadati SEO e pubblicazione
  configurata tramite GitHub Pages Actions.

Gli avvisi dipendono dall'aggiornamento manuale delle quotazioni; disponibilità
di calendari e dati dipende dal provider e dalle credenziali configurate.
L'assenza di dati non viene interpretata come un risultato neutro.

## Sviluppi successivi

Le proposte per le versioni successive non sono impegni di rilascio: possono
essere discusse e prioritarizzate tramite le issue del progetto.
