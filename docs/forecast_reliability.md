# Attendibilità delle previsioni sui prezzi — analisi e limiti

## 1. Perché "98% di attendibilità" non è un obiettivo raggiungibile

Prevedere il **prezzo futuro** di un titolo quotato con un errore quasi nullo
(98%+ di accuratezza) non è possibile con nessun modello statistico o di
machine learning conosciuto, indipendentemente da quanti parametri di taratura
si aggiungano. Questo non è un limite di implementazione di MacaiaInvest, ma
un risultato consolidato della letteratura finanziaria:

- **Efficient-Market Hypothesis (Fama, 1970)**: se un'informazione è
  pubblicamente disponibile (compresi tutti i prezzi storici), il mercato la
  incorpora immediatamente nel prezzo. Ciò implica che i prezzi seguano un
  **random walk** nel brevissimo/breve periodo: la miglior stima del prezzo di
  domani è (circa) il prezzo di oggi, e la parte "prevedibile" del rendimento
  giornaliero è statisticamente vicina al 50% di accuratezza direzionale.
- Studi empirici più recenti (weak-form tests) mostrano una prevedibilità
  **debole ma non nulla**: alcuni modelli riescono a guadagnare qualche punto
  percentuale sopra il 50% di accuratezza direzionale su orizzonti brevi,
  raramente oltre il 55-60%, e quasi mai in modo stabile nel tempo.
- Più l'orizzonte si allunga, più entra in gioco la componente di **drift
  esponenziale composto**: un piccolo errore giornaliero, capitalizzato su 90
  o 180 giorni, produce scarti di prezzo enormi (vedi report allegato:
  l'RMSE dell'Ensemble su AAPL passa da ~22 a 30gg a >100 a 180gg).

**Conclusione pratica**: qualunque tool (incluso questo) che promettesse una
precisione del 98% sul *livello di prezzo* futuro sarebbe o (a) marketing
ingannevole, o (b) frutto di overfitting sui dati storici che non si
generalizza al futuro. Questo documento descrive quindi cosa è stato fatto
per **massimizzare l'attendibilità nei limiti del possibile**, e come va
interpretata la parola "attendibile" in un contesto realistico.

## 2. Cosa significa "attendibile" per una previsione di prezzo

Invece di inseguire un'accuratezza puntuale irraggiungibile, l'attendibilità
va misurata su tre assi più realistici:

1. **Errore relativo (RMSE normalizzato)**: quanto la previsione si scosta dal
   prezzo reale, in percentuale del prezzo medio. Soglia adottata: **6%**
   (`_MAX_ACCEPTABLE_NORM_RMSE` in [models/calibration.py](../models/calibration.py)).
2. **Accuratezza direzionale/di classificazione** (XGBoost: sale/scende/stabile):
   soglia adottata **55%** (`_MIN_ACCEPTABLE_ACCURACY`), pochi punti sopra il
   50% di un lancio di moneta, coerente con la letteratura.
3. **Copertura dell'intervallo di confidenza**: la previsione deve fornire un
   range (basso/alto) tale che il prezzo reale vi ricada con la probabilità
   dichiarata (es. 90%), invece di dare un singolo numero "certo".

## 3. Modifiche apportate al sistema di taratura

File: [models/calibration.py](../models/calibration.py)

- **Soglie di qualità esplicite** (`_MAX_ACCEPTABLE_NORM_RMSE`,
  `_MIN_ACCEPTABLE_ACCURACY`) usate per decidere se una taratura è "buona
  abbastanza" o va approfondita.
- **Griglie di ricerca adattive**: `calibrate_arima`, `calibrate_lstm` e
  `calibrate_xgboost` ora, se il miglior candidato della griglia base non
  soddisfa la soglia, ripetono la ricerca su una **griglia estesa** (ordini
  ARIMA più alti/differenziazione doppia, rete LSTM più profonda e allenata
  più a lungo, iperparametri XGBoost aggiuntivi con subsampling/regolarizzazione).
- **GARCH**: oltre a (p, q) viene tarata anche la **distribuzione degli
  errori** (normale vs Student-t), utile per rendimenti con code pesanti.
- **Nuovo parametro di taratura per modello, non solo più candidati**: `dist`
  per GARCH ([models/simulation/garch_model.py](../models/simulation/garch_model.py)).

## 4. Nuovi modelli aggiunti

### 4.1 Modello custom: Drift/Volatility
File: [models/time_series/drift_volatility_model.py](../models/time_series/drift_volatility_model.py)

Realizzato internamente (nessuna libreria esterna per la logica di
previsione) perché ARIMA/LSTM tendono a "inventare" una forma nella serie
anche quando il prezzo si comporta come un random walk puro, con il rischio
di dare una falsa sensazione di precisione. Il modello invece:

- stima il **drift** (rendimento logaritmico medio, pesato esponenzialmente,
  `halflife` tarabile) e la **volatilità** storica;
- proietta il prezzo come `prezzo_attuale * exp(drift * t)`;
- fornisce una **banda di confidenza** che si allarga con `sqrt(t)` (come da
  teoria del moto browniano), invece di un singolo valore puntuale.

È onesto sui propri limiti: più l'orizzonte è lungo, più la banda si allarga,
segnalando esplicitamente la minore attendibilità - invece di restituire un
numero preciso ma arbitrario.

### 4.2 Ensemble pesato per performance
File: [models/time_series/ensemble_model.py](../models/time_series/ensemble_model.py)

Combina ARIMA, Prophet, LSTM e il modello Drift. Ogni componente viene
testato su una porzione di dati tenuta da parte (backtest) e riceve un peso
proporzionale a `1/RMSE`: i modelli che hanno sbagliato di più contano meno.
I componenti che falliscono (dipendenza mancante, dati insufficienti,
instabilità numerica) vengono esclusi automaticamente invece di far fallire
l'intera previsione.

Questo è l'approccio standard consigliato in letteratura ("forecast
combination") quando nessun singolo modello è affidabile in modo consistente:
l'ensemble tende a essere più stabile del peggior componente, anche se non
elimina il problema di fondo (l'orizzonte lungo resta rumoroso).

Entrambi sono stati integrati in `models/calibration.py` come
`calibrate_drift` e `calibrate_ensemble`, selezionabili con `model_name`
`"Drift"` e `"Ensemble"` in `calibrate_for_period`.

## 5. Risultati osservati (report reale, non ipotetico)

### 5.1 Verifica di coerenza taratura ↔ report (settembre 2026)

Il confronto fra le formule di `models/calibration.py` / `models/meta_model.py`
e i valori salvati in `logs/calibration_report.csv` ha evidenziato e corretto:

1. **Holdout non legato all'orizzonte**: 10gg e 30gg producevano lo *stesso*
   RMSE (es. AAPL ARIMA 14.87 in entrambi) perché il test set era limitato al
   15% della finestra (~9 righe). Ora il holdout è esattamente `period_days`
   e la finestra di taratura si allarga di conseguenza (`_MIN_WINDOW_ROWS +
   3*period`).
2. **Ensemble non confrontabile**: usava un holdout diverso dai singoli
   modelli (per questo appariva "98%" contro il 95% di ARIMA). Ora condivide
   lo stesso split.
3. **Macaia Fusion ignorava la taratura**: il segnale Drift usava
   `halflife=20` e ARIMA `(1,1,0)` fissi, mentre la taratura trovava ad es.
   `halflife=120`. Ora `calibrate_macaia` passa i parametri tarati al
   meta-modello e la UI li riusa.
4. **Affidabilità in-sample**: pesi e soglia erano stimati sulle stesse
   finestre poi usate per misurare l'hit-rate, e bastavano 3 decisioni (da qui
   i "100%" di MSFT a 7-10gg nel vecchio report). Ora il backtest è
   walk-forward a finestra espansiva (ogni finestra giudicata con i pesi
   stimati solo sul suo passato), la soglia è scelta massimizzando il limite
   inferiore di Wilson con almeno 5 decisioni, e le ancore sono distanziate di
   almeno un orizzonte (rendimenti futuri non sovrapposti).
5. **Rendimento atteso**: era `punteggio × |movimento medio|` (arbitrario).
   Ora è la regressione del rendimento realizzato sul punteggio out-of-sample,
   con intervallo 90% ricavato dai residui.

Effetto sul report (AAPL/MSFT, 30 ancore): l'affidabilità Macaia scende dai
75-100% in-sample a **50-80% out-of-sample**, con astensione automatica sotto
il 55%. È il valore onesto: quello precedente non si sarebbe ripetuto operando.

Eseguendo `python -m scripts.full_calibration_run --limit 2 --periods 30,180`
su AAPL e MSFT (dati reali scaricati da Yahoo Finance):

| Simbolo | Modello  | 30gg (RMSE) | 180gg (RMSE) |
|---|---|---|---|
| AAPL | ARIMA    | 22.36 (fuori soglia) | 18.76 (fuori soglia) |
| AAPL | Drift    | 27.84 | 30.35 |
| AAPL | Ensemble | **21.89** (migliore) | 120.85 (peggiore) |
| MSFT | ARIMA    | 79.86 (fuori soglia) | 31.80 (fuori soglia) |
| MSFT | Ensemble | 85.37 | 122.50 |

**Lettura onesta di questi numeri**: sul breve periodo (30gg) l'ensemble
tende a essere il migliore o comparabile ai singoli modelli. Sul lungo
periodo (180gg) l'errore esplode per tutti i modelli - inclusi quelli
"potenziati" - perché la composizione esponenziale del drift amplifica
qualunque errore di stima iniziale. **Nessuna combinazione di parametri
risolve questo problema**: è intrinseco alla non prevedibilità dei prezzi a
lungo termine (vedi §1). XGBoost resta vicino al 50% di accuratezza
direzionale (a tratti anche sotto), confermando che nemmeno la
classificazione (sale/scende) sfugge al limite teorico.

## 6. Raccomandazioni per l'uso pratico nell'app

1. La UI mostra il punteggio restituito dalla taratura e i relativi parametri.
   Il punteggio è specifico del modello: non è una probabilità di successo e
   metriche diverse non sono direttamente confrontabili. Non presentare una
   previsione come certa solo perché la taratura ha prodotto un valore.
2. Preferire l'**Ensemble** o il modello **Drift** per orizzonti brevi (fino
   a ~30-60 giorni), dove il loro errore relativo resta più contenuto.
3. Per orizzonti lunghi, **non usare la previsione di prezzo puntuale** come
   decisione di investimento: affidarsi invece a Monte Carlo / VaR
   (`models/simulation/monte_carlo.py`) e GARCH per il rischio, che
   comunicano un intervallo probabilistico anziché un numero secco.
4. Rieseguire periodicamente `scripts/full_calibration_run.py` (es. mensile)
   su tutto il paniere di `data/symbols.csv` per verificare se le soglie
   restano rispettate man mano che il mercato cambia regime.

## 7. Come riprodurre l'analisi

```powershell
python -m scripts.full_calibration_run --limit 10 --periods 30,90,180,365
```

Il report CSV con tutti gli score e le note di taratura viene scritto in
`logs/calibration_report.csv`.
