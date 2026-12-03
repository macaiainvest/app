# Guide d'utilisation de MacaiaInvest

## 1. Démarrage de l'application

Au démarrage, une fenêtre avec le logo et une barre de progression s'affiche :
MacaiaInvest vérifie les dépendances Python nécessaires et installe
automatiquement celles qui manquent. Une fois terminé, la fenêtre principale
s'ouvre.

## 2. Configurer les clés API

Avant d'utiliser les fonctionnalités en ligne (données de marché, actualités,
analyse IA), ouvrez **Outils -> Paramètres API** et saisissez :

- **Jeton Finnhub** : nécessaire pour les données historiques, les cotations,
  les actualités et le calendrier économique.
- **Jeton Mistral AI** : nécessaire pour l'analyse de sentiment, les rapports
  et l'estimation de la durée d'investissement.

Les clés sont enregistrées dans le fichier `.env` du dossier du projet.

## 3. Sélectionner un actif

Dans la fenêtre principale, utilisez les menus déroulants pour choisir :

- un **marché** (S&P 500, NASDAQ, FTSE MIB, Euro Stoxx 50, MIB, CAC 40) ;
- une **action** (ex. AAPL, MSFT, TSLA, AMZN) ;
- une **matière première** (or, pétrole, blé) ;
- une **cryptomonnaie** (Bitcoin, Ethereum).

Cliquez sur **Charger les données historiques** pour télécharger la dernière
année de cotations et les afficher sur le graphique.

## 4. Analyses disponibles

- **Analyser le sentiment** : récupère les actualités récentes sur le symbole
  sélectionné et analyse leur sentiment via Mistral AI.
- **Générer une prévision** : ouvre une fenêtre de configuration permettant de
  choisir le modèle prédictif (ARIMA, Prophet, LSTM, XGBoost, Monte Carlo,
  GARCH) et la période de prévision.
- **Estimer la durée d'investissement** : saisissez le symbole, l'horizon
  temporel et la tolérance au risque pour obtenir une durée de détention
  recommandée, basée sur la volatilité, la tendance prévue et l'analyse des
  actualités par Mistral AI.
- **Simulation de portefeuille** (menu Analyse) : exécute une simulation
  Monte Carlo sur les données actuelles pour estimer le risque (Value at
  Risk).

## 5. Exporter les données

Cliquez sur **Exporter les données** (ou menu Fichier) pour enregistrer les
données chargées au format CSV ou JSON à l'emplacement souhaité.

## 6. Changer de langue

Depuis **Outils -> Changer de langue**, vous pouvez sélectionner l'italien,
l'anglais ou le français. Redémarrez l'application pour appliquer la nouvelle
langue à toute l'interface.

## 7. À propos et licence

Le menu **Aide** contient :

- ce **Guide** ;
- **À propos de MacaiaInvest**, avec le logo et le crédit à l'auteur ;
- **Licence GPLv3**, qui ouvre le texte complet de la licence.

---
*MacaiaInvest - Un produit réalisé par MacaiaInvest. Distribué sous licence GNU GPLv3.*
