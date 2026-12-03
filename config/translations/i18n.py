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
"""Lightweight in-app translation system (it / en / fr).

Real Qt .qm binary catalogs require Qt Linguist's `lrelease` tool to build.
To keep the application self-contained and fully functional out of the box,
translations are stored here as plain Python dictionaries and applied via
the `tr()` helper. The public API mirrors what a Qt Linguist based i18n
manager would offer, so it can be swapped for real .qm files later.
"""

from __future__ import annotations

TRANSLATIONS: dict[str, dict[str, str]] = {
    "app.title": {"it": "MacaiaInvest", "en": "MacaiaInvest", "fr": "MacaiaInvest"},
    "menu.file": {"it": "File", "en": "File", "fr": "Fichier"},
    "menu.file.open": {"it": "Apri", "en": "Open", "fr": "Ouvrir"},
    "menu.file.save": {"it": "Salva", "en": "Save", "fr": "Enregistrer"},
    "menu.file.exit": {"it": "Esci", "en": "Exit", "fr": "Quitter"},
    "menu.analysis": {"it": "Analisi", "en": "Analysis", "fr": "Analyse"},
    "menu.analysis.historical": {"it": "Dati storici", "en": "Historical data", "fr": "Données historiques"},
    "menu.analysis.forecast": {"it": "Previsioni", "en": "Forecast", "fr": "Prévisions"},
    "menu.analysis.sentiment": {"it": "Analisi sentimentale", "en": "Sentiment analysis", "fr": "Analyse de sentiment"},
    "menu.analysis.sentiment_dashboard": {"it": "Sentiment della watchlist", "en": "Watchlist sentiment", "fr": "Sentiment de la liste de suivi"},
    "menu.analysis.duration": {"it": "Stima durata investimento", "en": "Investment duration estimate", "fr": "Estimation de la durée d'investissement"},
    "menu.analysis.portfolio": {"it": "Simulazione portafoglio", "en": "Portfolio simulation", "fr": "Simulation de portefeuille"},
    "portfolio.title": {"it": "Rischio del portafoglio", "en": "Portfolio risk", "fr": "Risque du portefeuille"},
    "portfolio.insufficient_assets": {
        "it": "Carica i dati storici di almeno due strumenti prima di analizzare il portafoglio.",
        "en": "Load historical data for at least two assets before analyzing a portfolio.",
        "fr": "Chargez les données historiques d'au moins deux actifs avant d'analyser le portefeuille.",
    },
    "portfolio.select_assets": {
        "it": "Seleziona almeno due strumenti con dati storici caricati. Pesi uguali.",
        "en": "Select at least two assets with loaded historical data. Equal weights.",
        "fr": "Sélectionnez au moins deux actifs dont les données historiques sont chargées. Pondération égale.",
    },
    "portfolio.run": {"it": "Calcola il rischio", "en": "Calculate risk", "fr": "Calculer le risque"},
    "portfolio.summary": {
        "it": "Analisi storica a pesi uguali su {count} strumenti.\nPesi:\n{weights}\nVolatilità annualizzata: {volatility:.1%}\nVaR storico al {confidence}%: {var:.1%}\nPerdita media oltre il VaR (ES): {expected_shortfall:.1%}\nDrawdown massimo: {drawdown:.1%}\nLe metriche descrivono il campione storico, non una previsione.",
        "en": "Equal-weight historical analysis of {count} assets.\nWeights:\n{weights}\nAnnualized volatility: {volatility:.1%}\nHistorical {confidence}% VaR: {var:.1%}\nAverage loss beyond VaR (ES): {expected_shortfall:.1%}\nMaximum drawdown: {drawdown:.1%}\nThese metrics describe historical data, not a forecast.",
        "fr": "Analyse historique à pondération égale sur {count} actifs.\nPondérations :\n{weights}\nVolatilité annualisée : {volatility:.1%}\nVaR historique à {confidence} % : {var:.1%}\nPerte moyenne au-delà de la VaR (ES) : {expected_shortfall:.1%}\nDrawdown maximal : {drawdown:.1%}\nCes mesures décrivent les données historiques, pas une prévision.",
    },
    "menu.analysis.nash": {"it": "Analisi strategica (Nash)", "en": "Strategic analysis (Nash)", "fr": "Analyse stratégique (Nash)"},
    "menu.analysis.scenario": {"it": "Simulazione scenari", "en": "Scenario simulation", "fr": "Simulation de scénarios"},
    "menu.analysis.backtest": {"it": "Backtest walk-forward", "en": "Walk-forward backtest", "fr": "Backtest walk-forward"},
    "menu.analysis.calendar": {"it": "Calendario economico", "en": "Economic calendar", "fr": "Calendrier économique"},
    "calendar.title": {"it": "Calendario economico e societario", "en": "Economic and company calendar", "fr": "Calendrier économique et des entreprises"},
    "calendar.economic": {"it": "Eventi economici", "en": "Economic events", "fr": "Événements économiques"},
    "calendar.earnings": {"it": "Risultati societari", "en": "Company earnings", "fr": "Résultats des entreprises"},
    "calendar.dividends": {"it": "Dividendi", "en": "Dividends", "fr": "Dividendes"},
    "calendar.previous_month": {"it": "← Mese", "en": "← Month", "fr": "← Mois"},
    "calendar.next_month": {"it": "Mese →", "en": "Month →", "fr": "Mois →"},
    "calendar.filter_placeholder": {"it": "Filtra simbolo o evento...", "en": "Filter symbol or event...", "fr": "Filtrer par symbole ou événement..."},
    "calendar.refresh": {"it": "Aggiorna", "en": "Refresh", "fr": "Actualiser"},
    "calendar.date": {"it": "Data", "en": "Date", "fr": "Date"},
    "calendar.symbol": {"it": "Simbolo", "en": "Symbol", "fr": "Symbole"},
    "calendar.eps_estimate": {"it": "EPS stimato", "en": "EPS estimate", "fr": "BPA estimé"},
    "calendar.eps_actual": {"it": "EPS effettivo", "en": "EPS actual", "fr": "BPA réel"},
    "calendar.amount": {"it": "Importo", "en": "Amount", "fr": "Montant"},
    "calendar.pay_date": {"it": "Data pagamento", "en": "Pay date", "fr": "Date de paiement"},
    "calendar.record_date": {"it": "Data registrazione", "en": "Record date", "fr": "Date d'enregistrement"},
    "calendar.declaration_date": {"it": "Data annuncio", "en": "Declaration date", "fr": "Date d'annonce"},
    "calendar.time": {"it": "Ora", "en": "Time", "fr": "Heure"},
    "calendar.country": {"it": "Paese", "en": "Country", "fr": "Pays"},
    "calendar.event": {"it": "Evento", "en": "Event", "fr": "Événement"},
    "calendar.estimate": {"it": "Stima", "en": "Estimate", "fr": "Estimation"},
    "calendar.actual": {"it": "Effettivo", "en": "Actual", "fr": "Réel"},
    "calendar.previous": {"it": "Precedente", "en": "Previous", "fr": "Précédent"},
    "calendar.source": {"it": "Fonte", "en": "Source", "fr": "Source"},
    "calendar.month_results": {
        "it": "{count} eventi per {month} · fonte: {source}",
        "en": "{count} events for {month} · source: {source}",
        "fr": "{count} événements pour {month} · source : {source}",
    },
    "calendar.unavailable": {
        "it": "Calendario non disponibile: {error}",
        "en": "Calendar unavailable: {error}",
        "fr": "Calendrier indisponible : {error}",
    },
    "calendar.dividend_symbol_required": {
        "it": "Per consultare i dividendi inserisci il simbolo dell'azienda nel filtro.",
        "en": "Enter a company symbol in the filter to view dividends.",
        "fr": "Saisissez le symbole d'une entreprise dans le filtre pour consulter les dividendes.",
    },
    "sentiment.dashboard.title": {
        "it": "Sentiment della watchlist",
        "en": "Watchlist sentiment",
        "fr": "Sentiment de la liste de suivi",
    },
    "sentiment.dashboard.symbol": {"it": "Simbolo", "en": "Symbol", "fr": "Symbole"},
    "sentiment.dashboard.source": {"it": "Fonte", "en": "Source", "fr": "Source"},
    "sentiment.dashboard.summary": {"it": "Ultimo riepilogo", "en": "Latest summary", "fr": "Dernier résumé"},
    "sentiment.dashboard.updated": {"it": "Analizzato il", "en": "Analyzed at", "fr": "Analysé le"},
    "sentiment.dashboard.freshness": {"it": "Aggiornamento", "en": "Freshness", "fr": "Fraîcheur"},
    "sentiment.dashboard.empty": {
        "it": "Nessuna analisi salvata. Esegui prima l'analisi del sentiment su un titolo.",
        "en": "No saved analyses yet. Run sentiment analysis for a symbol first.",
        "fr": "Aucune analyse enregistrée. Lancez d'abord l'analyse de sentiment d'un titre.",
    },
    "sentiment.dashboard.unspecified": {"it": "Non specificata", "en": "Not specified", "fr": "Non précisée"},
    "sentiment.dashboard.no_summary": {"it": "Riepilogo non disponibile", "en": "No summary available", "fr": "Résumé indisponible"},
    "sentiment.dashboard.unknown_age": {"it": "Data sconosciuta", "en": "Unknown date", "fr": "Date inconnue"},
    "sentiment.dashboard.stale": {"it": "Obsoleto · {days} giorni", "en": "Stale · {days} days", "fr": "Ancien · {days} jours"},
    "sentiment.dashboard.recent": {"it": "Recente · {days} giorni", "en": "Recent · {days} days", "fr": "Récent · {days} jours"},
    "sentiment.dashboard.count": {
        "it": "{count} analisi storiche mostrate; {stale} da verificare per anzianità.",
        "en": "{count} saved analysis records shown; {stale} may need refreshing.",
        "fr": "{count} analyses enregistrées affichées ; {stale} à actualiser.",
    },
    "menu.tools": {"it": "Strumenti", "en": "Tools", "fr": "Outils"},
    "menu.tools.settings": {"it": "Impostazioni API", "en": "API Settings", "fr": "Paramètres API"},
    "menu.tools.language": {"it": "Cambia lingua", "en": "Change language", "fr": "Changer de langue"},
    "menu.tools.theme": {"it": "Tema", "en": "Theme", "fr": "Thème"},
    "menu.tools.alerts": {"it": "Avvisi di prezzo", "en": "Price alerts", "fr": "Alertes de prix"},
    "theme.light": {"it": "Tema chiaro", "en": "Light theme", "fr": "Thème clair"},
    "theme.dark": {"it": "Tema scuro", "en": "Dark theme", "fr": "Thème sombre"},
    "alerts.title": {"it": "Avvisi di prezzo", "en": "Price alerts", "fr": "Alertes de prix"},
    "alerts.symbol": {"it": "Simbolo", "en": "Symbol", "fr": "Symbole"},
    "alerts.symbol_placeholder": {"it": "es. AAPL", "en": "e.g. AAPL", "fr": "ex. AAPL"},
    "alerts.direction": {"it": "Condizione", "en": "Condition", "fr": "Condition"},
    "alerts.above": {"it": "Attraversa verso l'alto", "en": "Crosses above", "fr": "Franchit à la hausse"},
    "alerts.below": {"it": "Attraversa verso il basso", "en": "Crosses below", "fr": "Franchit à la baisse"},
    "alerts.threshold": {"it": "Prezzo soglia", "en": "Price threshold", "fr": "Seuil de prix"},
    "alerts.last_price": {"it": "Ultimo prezzo osservato", "en": "Last observed price", "fr": "Dernier prix observé"},
    "alerts.add": {"it": "Aggiungi avviso", "en": "Add alert", "fr": "Ajouter une alerte"},
    "alerts.remove": {"it": "Rimuovi selezionato", "en": "Remove selected", "fr": "Supprimer la sélection"},
    "alerts.symbol_required": {"it": "Inserisci un simbolo valido.", "en": "Enter a valid symbol.", "fr": "Saisissez un symbole valide."},
    "alerts.refresh_hint": {
        "it": "Gli avvisi vengono controllati quando aggiorni le quotazioni; non sono notifiche in tempo reale.",
        "en": "Alerts are checked when quotes are refreshed; they are not real-time notifications.",
        "fr": "Les alertes sont vérifiées lors de l'actualisation des cotations ; elles ne sont pas en temps réel.",
    },
    "alerts.triggered": {
        "it": "Avviso prezzo attivato per {symbol}: {price:.4f} ha attraversato la soglia {threshold:.4f}.",
        "en": "Price alert triggered for {symbol}: {price:.4f} crossed threshold {threshold:.4f}.",
        "fr": "Alerte de prix pour {symbol} : {price:.4f} a franchi le seuil de {threshold:.4f}.",
    },
    "menu.help": {"it": "Aiuto", "en": "Help", "fr": "Aide"},
    "menu.help.guide": {"it": "Guida", "en": "Guide", "fr": "Guide"},
    "menu.help.about": {"it": "Informazioni su MacaiaInvest", "en": "About MacaiaInvest", "fr": "À propos de MacaiaInvest"},
    "menu.help.license": {"it": "Licenza GPLv3", "en": "GPLv3 License", "fr": "Licence GPLv3"},
    "label.markets": {"it": "Mercati", "en": "Markets", "fr": "Marchés"},
    "label.stocks": {"it": "Azioni", "en": "Stocks", "fr": "Actions"},
    "label.commodities": {"it": "Commodities", "en": "Commodities", "fr": "Matières premières"},
    "label.crypto": {"it": "Criptovalute", "en": "Cryptocurrencies", "fr": "Cryptomonnaies"},
    "label.no_symbol_selected": {"it": "Nessun simbolo selezionato", "en": "No symbol selected", "fr": "Aucun symbole sélectionné"},
    "button.select_symbol": {"it": "Seleziona titolo...", "en": "Select asset...", "fr": "Sélectionner un actif..."},
    "dialog.symbol_picker.title": {"it": "Seleziona un titolo", "en": "Select an asset", "fr": "Sélectionner un actif"},
    "dialog.symbol_picker.search": {"it": "Cerca:", "en": "Search:", "fr": "Rechercher :"},
    "dialog.symbol_picker.search_placeholder": {"it": "Simbolo, nome o categoria...", "en": "Symbol, name or category...", "fr": "Symbole, nom ou catégorie..."},
    "dialog.symbol_picker.col_symbol": {"it": "Simbolo", "en": "Symbol", "fr": "Symbole"},
    "dialog.symbol_picker.col_name": {"it": "Nome", "en": "Name", "fr": "Nom"},
    "dialog.symbol_picker.col_category": {"it": "Categoria", "en": "Category", "fr": "Catégorie"},
    "button.load_data": {"it": "Carica dati storici", "en": "Load historical data", "fr": "Charger les données historiques"},
    "button.sentiment": {"it": "Analizza sentiment", "en": "Analyze sentiment", "fr": "Analyser le sentiment"},
    "button.forecast": {"it": "Genera previsione", "en": "Generate forecast", "fr": "Générer une prévision"},
    "button.duration": {"it": "Stima durata investimento", "en": "Estimate investment duration", "fr": "Estimer la durée d'investissement"},
    "button.export": {"it": "Esporta dati", "en": "Export data", "fr": "Exporter les données"},
    "status.ready": {"it": "Pronto.", "en": "Ready.", "fr": "Prêt."},
    "status.loading": {"it": "Caricamento dati per {symbol}...", "en": "Loading data for {symbol}...", "fr": "Chargement des données pour {symbol}..."},
    "status.loaded": {"it": "Dati caricati per {symbol}.", "en": "Data loaded for {symbol}.", "fr": "Données chargées pour {symbol}."},
    "status.loaded_provenance": {
        "it": "Dati {symbol} da {source}: {rows} righe fino al {observed}; recuperati il {retrieved}.",
        "en": "{symbol} data from {source}: {rows} rows through {observed}; retrieved {retrieved}.",
        "fr": "Données {symbol} de {source} : {rows} lignes jusqu'au {observed} ; récupérées le {retrieved}.",
    },
    "status.error": {"it": "Errore: {error}", "en": "Error: {error}", "fr": "Erreur : {error}"},
    "forecast.reliability_notice": {
        "it": "La taratura usa dati storici e metriche specifiche del modello, non sempre confrontabili. Il punteggio non è una probabilità di successo; le prestazioni passate non garantiscono risultati futuri.",
        "en": "Calibration uses historical data and model-specific metrics that are not always comparable. The score is not a probability of success; past performance does not guarantee future results.",
        "fr": "Le calibrage utilise des données historiques et des métriques propres au modèle, qui ne sont pas toujours comparables. Le score n'est pas une probabilité de réussite ; les performances passées ne garantissent pas les résultats futurs.",
    },
    "watchlist.search_placeholder": {"it": "Cerca simbolo, nome o categoria...", "en": "Search symbol, name or category...", "fr": "Rechercher symbole, nom ou catégorie..."},
    "watchlist.refresh": {"it": "Aggiorna quotazioni", "en": "Refresh quotes", "fr": "Actualiser les cotations"},
    "watchlist.refreshing": {"it": "Aggiornamento quotazioni in corso...", "en": "Refreshing quotes...", "fr": "Actualisation des cotations..."},
    "watchlist.refreshed": {"it": "Quotazioni aggiornate ({count} titoli).", "en": "Quotes refreshed ({count} assets).", "fr": "Cotations actualisées ({count} actifs)."},
    "watchlist.refresh_failed": {"it": "Aggiornamento quotazioni non riuscito: {error}", "en": "Quote refresh failed: {error}", "fr": "Échec de l'actualisation des cotations : {error}"},
    "watchlist.ratings_refreshing": {"it": "Calcolo valutazioni... ({done}/{total})", "en": "Computing ratings... ({done}/{total})", "fr": "Calcul des évaluations... ({done}/{total})"},
    "watchlist.ratings_refreshed": {"it": "Valutazioni aggiornate ({count} titoli).", "en": "Ratings refreshed ({count} assets).", "fr": "Évaluations actualisées ({count} actifs)."},
    "watchlist.col_price": {"it": "Prezzo", "en": "Price", "fr": "Prix"},
    "watchlist.col_change": {"it": "Var. %", "en": "Change %", "fr": "Var. %"},
    "watchlist.col_rating": {"it": "Valutazione", "en": "Rating", "fr": "Évaluation"},
    "watchlist.col_suggestion": {"it": "Suggerimento operativo", "en": "Operational suggestion", "fr": "Suggestion opérationnelle"},
    "watchlist.quote_provenance": {
        "it": "Fonte: {source}\nRecuperato: {retrieved_at}",
        "en": "Source: {source}\nRetrieved: {retrieved_at}",
        "fr": "Source : {source}\nRécupéré : {retrieved_at}",
    },
    "watchlist.forecast_days": {"it": "Orizzonte previsione:", "en": "Forecast horizon:", "fr": "Horizon de prévision :"},
    "watchlist.sort_alpha": {"it": "Ordine alfabetico", "en": "Alphabetical order", "fr": "Ordre alphabétique"},
    "watchlist.sort_perf": {"it": "Ordine per rendimento", "en": "Sort by performance", "fr": "Trier par performance"},
    "startup.checking": {"it": "Verifica dipendenze...", "en": "Checking dependencies...", "fr": "Vérification des dépendances..."},
    "startup.installing": {"it": "Installazione di {package}...", "en": "Installing {package}...", "fr": "Installation de {package}..."},
    "startup.done": {"it": "Installazione completata!", "en": "Installation complete!", "fr": "Installation terminée !"},
    "startup.cancel": {"it": "Annulla", "en": "Cancel", "fr": "Annuler"},
    "about.text": {
        "it": "Versione {version}\nUn prodotto realizzato da {author}.\nLicenza: GPL-3.0-or-later.",
        "en": "Version {version}\nA product created by {author}.\nLicense: GPL-3.0-or-later.",
        "fr": "Version {version}\nUn produit réalisé par {author}.\nLicence : GPL-3.0-or-later.",
    },
    "settings.title": {"it": "Impostazioni API", "en": "API Settings", "fr": "Paramètres API"},
    "settings.finnhub": {"it": "Token Finnhub", "en": "Finnhub Token", "fr": "Jeton Finnhub"},
    "settings.mistral": {"it": "Token Mistral AI", "en": "Mistral AI Token", "fr": "Jeton Mistral AI"},
    "settings.token.show": {"it": "Mostra", "en": "Show", "fr": "Afficher"},
    "settings.token.hide": {"it": "Nascondi", "en": "Hide", "fr": "Masquer"},
    "settings.finnhub.configured": {
        "it": "Token Finnhub inserito: verrà usato per le notizie, con Yahoo Finance come riserva.",
        "en": "Finnhub token entered: it will be used for news, with Yahoo Finance as fallback.",
        "fr": "Jeton Finnhub saisi : il sera utilisé pour les actualités, avec Yahoo Finance en secours.",
    },
    "settings.finnhub.fallback": {
        "it": "Nessun token Finnhub: le notizie verranno cercate su Yahoo Finance.",
        "en": "No Finnhub token: news will be fetched from Yahoo Finance.",
        "fr": "Aucun jeton Finnhub : les actualités seront recherchées sur Yahoo Finance.",
    },
    "settings.mistral.configured": {
        "it": "Token Mistral inserito: verrà provata l'analisi AI, con classificatore locale come riserva.",
        "en": "Mistral token entered: AI analysis will be tried, with the local classifier as fallback.",
        "fr": "Jeton Mistral saisi : l'analyse IA sera essayée, avec le classificateur local en secours.",
    },
    "settings.mistral.fallback": {
        "it": "Nessun token Mistral: verrà usato il classificatore locale delle notizie.",
        "en": "No Mistral token: the local news classifier will be used.",
        "fr": "Aucun jeton Mistral : le classificateur local des actualités sera utilisé.",
    },
    "settings.save": {"it": "Salva", "en": "Save", "fr": "Enregistrer"},
    "settings.cancel": {"it": "Annulla", "en": "Cancel", "fr": "Annuler"},
    "language.title": {"it": "Cambia lingua", "en": "Change language", "fr": "Changer de langue"},
    "language.select": {"it": "Seleziona lingua:", "en": "Select language:", "fr": "Sélectionner la langue :"},
    "duration.title": {"it": "Stima durata investimento", "en": "Investment duration estimate", "fr": "Estimation de la durée d'investissement"},
    "duration.symbol": {"it": "Simbolo", "en": "Symbol", "fr": "Symbole"},
    "duration.horizon": {"it": "Orizzonte temporale", "en": "Time horizon", "fr": "Horizon temporel"},
    "duration.risk": {"it": "Tolleranza al rischio", "en": "Risk tolerance", "fr": "Tolérance au risque"},
    "duration.run": {"it": "Calcola", "en": "Calculate", "fr": "Calculer"},
    "export.title": {"it": "Esporta dati", "en": "Export data", "fr": "Exporter les données"},
    "export.format": {"it": "Formato", "en": "Format", "fr": "Format"},
    "export.path": {"it": "Percorso", "en": "Path", "fr": "Chemin"},
    "export.browse": {"it": "Sfoglia...", "en": "Browse...", "fr": "Parcourir..."},
    "export.run": {"it": "Esporta", "en": "Export", "fr": "Exporter"},
    "analysis.title": {"it": "Analisi avanzata", "en": "Advanced analysis", "fr": "Analyse avancée"},
    "analysis.model": {"it": "Modello", "en": "Model", "fr": "Modèle"},
    "analysis.period": {"it": "Periodo di previsione (giorni)", "en": "Forecast period (days)", "fr": "Période de prévision (jours)"},
    "analysis.run": {"it": "Esegui", "en": "Run", "fr": "Exécuter"},
}

_current_language = "it"


def set_current_language(language: str) -> None:
    global _current_language
    _current_language = language


def get_current_language() -> str:
    return _current_language


def tr(key: str, language: str | None = None, **kwargs) -> str:
    """Translate `key` into the given (or current) language, formatting placeholders."""
    lang = language or _current_language
    entry = TRANSLATIONS.get(key)
    if entry is None:
        return key
    text = entry.get(lang) or entry.get("en") or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError):
            return text
    return text
