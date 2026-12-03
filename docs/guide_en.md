# MacaiaInvest User Guide

## 1. Starting the application

On startup a window with the logo and a progress bar is shown: MacaiaInvest
checks required Python dependencies and automatically installs any that are
missing. Once done, the main window opens.

## 2. Configuring API keys

Before using online features (market data, news, AI analysis) open
**Tools -> API Settings** and enter:

- **Finnhub Token**: required for historical data, quotes, news and the
  economic calendar.
- **Mistral AI Token**: required for sentiment analysis, reports and the
  investment duration estimate.

Keys are stored in the `.env` file in the project folder.

## 3. Selecting an asset

In the main window, use the drop-down menus to choose:

- a **market** (S&P 500, NASDAQ, FTSE MIB, Euro Stoxx 50, MIB, CAC 40);
- a **stock** (e.g. AAPL, MSFT, TSLA, AMZN);
- a **commodity** (gold, oil, wheat);
- a **cryptocurrency** (Bitcoin, Ethereum).

Click **Load historical data** to download the last year of quotes and
display them on the chart.

## 4. Available analyses

- **Analyze sentiment**: retrieves recent news for the selected symbol and
  analyzes its sentiment via Mistral AI.
- **Generate forecast**: opens a configuration window to pick a predictive
  model (ARIMA, Prophet, LSTM, XGBoost, Monte Carlo, GARCH) and the forecast
  period.
- **Estimate investment duration**: enter symbol, time horizon and risk
  tolerance to get a recommended holding period, based on volatility, the
  forecasted trend and Mistral AI news analysis.
- **Portfolio simulation** (Analysis menu): runs a Monte Carlo simulation on
  the current data to estimate risk (Value at Risk).

## 5. Exporting data

Click **Export data** (or File menu) to save the loaded data as CSV or JSON
to the desired location.

## 6. Changing language

From **Tools -> Change language** you can select Italian, English or French.
Restart the application to apply the new language across the whole
interface.

## 7. About and license

The **Help** menu contains:

- this **Guide**;
- **About MacaiaInvest**, with the logo and author credit;
- **GPLv3 License**, which opens the full license text.

---
*MacaiaInvest - A product created by MacaiaInvest. Distributed under the GNU GPLv3 license.*
