<div align="center">

<img src="logo.svg" alt="MacaiaInvest logo" width="120">

# MacaiaInvest

**Open-source financial market analysis and forecasting**

[![License](https://img.shields.io/badge/license-GPL--3.0-blue)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-blue)](requirements.txt)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)]()
[![Stars](https://img.shields.io/github/stars/macaiainvest/MacaiaInvest-app)](https://github.com/macaiainvest/MacaiaInvest-app/stargazers)

[Features](#features) · [Installation](#installation) · [Macaia-Fusion](#macaia-fusion) · [Quick start](#quick-start)

**[Visit the multilingual website](https://macaiainvest.github.io/MacaiaInvest-app/)** · Italian · English · French

The site is deployed automatically to GitHub Pages when files under `site/` change. Release packages for Windows, macOS, and Linux are built when a `v*` tag is published.

**Application version: 2.1.0**

</div>

---

MacaiaInvest is a **free, open-source desktop application** for exploring financial markets, including stocks, indices, commodities and cryptocurrencies. Built with Python and PyQt6, it brings price charts, technical analysis, statistical and machine-learning models, risk simulations and optional AI-assisted news analysis into one application.

The application is intended for people who want to explore market data, compare scenarios and experiment with forecasting methods. It is an analysis tool, not financial advice.

![MacaiaInvest desktop interface](docs/images/maciainvest-main-window.png)

## Features

- Searchable watchlist with quotes, percentage changes, sorting and indicative ratings.
- Historical price charts and forecast visualizations.
- Technical analysis and time-series models including ARIMA, Prophet and LSTM; XGBoost classification.
- Volatility and risk analysis with GARCH, Monte Carlo simulation and Value at Risk (VaR).
- Scenario analysis and walk-forward backtesting.
- Walk-forward reports with a buy-and-hold benchmark and configurable transaction costs.
- Equal-weight historical portfolio risk, including correlations, VaR, expected shortfall and drawdown.
- Monthly economic, earnings and dividend calendar; watchlist sentiment history and configurable price-crossing alerts.
- Market-data source and retrieval details, plus saved light/dark themes and visible keyboard focus.
- Strategic analysis using game theory and Nash equilibria.
- Investment-duration estimates using market data and, when configured, news analysis.
- News sentiment using Mistral AI when configured, with a local keyword-based fallback.
- CSV and JSON export, plus a local SQLite database.
- User interface in Italian, English and French.

### Macaia Fusion

Macaia Fusion combines technical signals, adaptive market regimes, drift, ARIMA, XGBoost and historical patterns. Its indicative output can be **buy, sell, hold, or abstain** when the signals are too weak. Model outputs are estimates and are not guarantees.

## Data sources and optional API keys

- **Yahoo Finance** (through `yfinance`): quotes, historical OHLCV data and company news. No application API key is required; coverage and availability depend on the provider.
- **Finnhub**: company news and economic/earnings calendars. A Finnhub API key is required.
- **Mistral AI**: optional AI-assisted sentiment analysis and other supported analysis. A Mistral API key is required.

Configure keys in **Tools → API Settings** or in a `.env` file:

```dotenv
FINNHUB_API_KEY=your_finnhub_key
MISTRAL_API_KEY=your_mistral_key
```

Do not publish or share API keys. Providers may change availability, coverage, rate limits and terms of use.

## Installation

### Requirements

- Python 3.11 or 3.12 (recommended for the dependencies in `requirements.txt`).
- Internet access to install dependencies and retrieve market data.
- Optional Finnhub and Mistral API keys for features that use those services.

### Run from source

On Windows, start the application with PowerShell:

```powershell
.\main.ps1
```

The script creates or repairs `.venv` using Python 3.12. To install and run manually:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Download packaged releases

Download the latest available package for Windows, macOS or Linux from [GitHub Releases](https://github.com/macaiainvest/MacaiaInvest-app/releases/latest). Packages are built for their target operating systems; cross-compilation is not supported.

To build locally, use `.\build.ps1` on Windows, `python3 scripts/build_macos.py` on macOS, or `python3 scripts/build_linux.py` on Linux. Follow the GPLv3 and the licenses of the bundled dependencies when distributing builds.

## Quick start

1. Launch MacaiaInvest and select an instrument from the watchlist.
2. Load available historical data and inspect the quote and chart.
3. Use the analysis tools to generate a forecast, compare scenarios or evaluate risk.
4. Configure API keys if you want to use Finnhub or Mistral features.
5. Export data as CSV or JSON when needed.

## Documentation and tests

User guides are available in [Italian](docs/guide_it.md), [English](docs/guide_en.md) and [French](docs/guide_fr.md). See the [forecast reliability notes](docs/forecast_reliability.md) for evaluation methodology and limitations.

Run the test suite with:

```powershell
python -m pytest tests/
```

## Contributing

Bug reports, feature suggestions and contributions are welcome. Open an [issue](https://github.com/macaiainvest/MacaiaInvest-app/issues/new) to discuss a change, then submit a pull request.

## Author and license

Created by **MacaiaInvest** and distributed under **GNU GPL-3.0-or-later**. See [LICENSE](LICENSE) for the full license text.

## Disclaimer

Analyses and forecasts are estimates based on available data and models. They may be inaccurate or incomplete and **do not guarantee future results**. MacaiaInvest is a study and analysis tool, not financial advice.
