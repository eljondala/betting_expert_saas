# Documentation Complète - Betting Expert SaaS

## 1. Introduction et Objectif
**Betting Expert SaaS** est une plateforme SaaS orientée données et intelligence artificielle, spécialisée dans l'analyse de matchs sportifs (Football, Basketball, Tennis, etc.) et la détection de *Value Bets* (opportunités de paris). 
Le système récolte des données de diverses sources (cotes de bookmakers, statistiques d'équipes en direct et pré-match), les consolide, et utilise des modèles d'IA (Google Gemini) pour fournir des pronostics accompagnés de pourcentages de confiance et d'arguments clés.

## 2. Architecture Technique
Le projet suit une architecture monolithique modulaire (Flask Application Factory) pour faciliter l'évolutivité.

### Stack Technologique
- **Backend :** Python 3.11+, Flask 3.x
- **Base de données :** SQLAlchemy (ORM), compatible SQLite (développement) et PostgreSQL (production via `psycopg`).
- **Scraping & Requêtes :** `httpx`, `beautifulsoup4`, `urllib` standard.
- **Tâches planifiées :** APScheduler (pour exécuter des tâches en arrière-plan comme le scan quotidien des algorithmes).
- **Intelligence Artificielle :** SDK Google GenAI (`google-genai`), modèle par défaut `gemini-flash-latest` / `gemini-pro`.
- **Frontend :** Templates HTML Jinja2, Tailwind CSS (via le CDN ou build local), Alpine.js, Dark Mode natif.

### Structure des Dossiers
```text
betting_expert_saas/
├── app/
│   ├── extensions.py       # Configuration des extensions (db, scheduler)
│   ├── models/             # Modèles de données (Match, Prediction, Imbalance)
│   ├── schemas/            # Validation des données (ex: BettingAnalysis)
│   ├── scrapers/           # Clients de récupération de données (BetikaClient, BaseScraper)
│   ├── services/           # Logique métier (AIEngine, MatchReconciliation, SofascoreClient)
│   ├── web/                # Contrôleurs et Routes API / Web
│   ├── static/             # Assets (CSS, JS)
│   └── templates/          # Vues HTML (Dashboard)
├── config.py               # Paramètres de configuration par environnement
├── daily_algo_scanner.py   # Script / Tâche de scan des matchs
├── run.py                  # Point d'entrée serveur (Flask)
└── requirements.txt        # Dépendances du projet
```

## 3. Composants Principaux

### 3.1. Les Sources de Données (`app/scrapers/` & `app/services/`)
L'application collecte les données de différentes sources :
- **BetikaClient (`betika_client.py`) :** Interroge l'API non officielle / publique de Betika pour récupérer les matchs et les cotes en temps réel (1X2, Winner, etc.). Il normalise les identifiants de marchés et convertit les cotes en format standardisé.
- **SofascoreClient (`sofascore_client.py`) :** Récupère les statistiques détaillées (classements, points, victoires/défaites) pour analyser la dynamique des équipes.
- **API-Football (`api_football.py`) :** Source officielle utilisée pour la page web des matchs du jour / demain via l'endpoint `https://v3.football.api-sports.io/fixtures`.

### 3.2. Le Moteur d'IA (`app/services/ai_engine.py`)
Le composant `BettingExpertAI` orchestre l'interaction avec **Google Gemini**.
- **Analyse de Déséquilibre (`analyze_match_imbalance`) :** Demande à l'IA d'évaluer si un match présente un grand déséquilibre de niveau (basé sur le classement, les points et l'historique), ce qui est utile pour filtrer les matchs pertinents.
- **Évaluation des Paris (`evaluate_bet`) :** Génère un pronostic. L'IA joue le rôle de "QuantEdge", un analyste de trading sportif, en s'appuyant sur les données H2H, la forme récente, et les cotes en direct.
- **Fallback Heuristique :** En cas de non-disponibilité de l'API Gemini ou de panne réseau, l'application bascule sur un algorithme mathématique interne calculant l'*overround* (la marge du bookmaker) et évaluant statistiquement l'avantage (edge).

### 3.3. Réconciliation des Matchs (`match_reconciliation.py`)
Un défi majeur dans les paris sportifs est la différence de nommage des équipes entre les bookmakers (ex: "Man Utd" vs "Manchester United"). Ce service utilise des algorithmes de similarité lexicale pour lier les données de cotes (Betika) avec les données de statistiques (Sofascore) afin de créer une entité unifiée avant analyse.

## 4. Flux de Données (Data Flow)
1. **Planification :** Le fichier `daily_algo_scanner.py` (ou APScheduler) déclenche une recherche à intervalles réguliers.
2. **Collecte :** 
   - Les matchs disponibles sont récupérés via `BetikaClient`.
   - Pour chaque match, les statistiques des équipes sont cherchées via `SofascoreClient`.
3. **Réconciliation :** Le `MatchReconciliation` relie les entités des deux sources.
4. **Filtrage IA :** L'AIEngine vérifie s'il y a un déséquilibre (`desequilibre_valide`).
5. **Génération du Pronostic :** Si le match est jugé intéressant, un appel à Gemini est fait pour évaluer le pari.
6. **Stockage et Affichage :** Le résultat est stocké en base de données et exposé au Frontend (Dashboard).

## 5. API Endpoints Principaux
L'application expose des routes REST (dans `app/web/api.py`) :
- `GET /` : Interface utilisateur principale (Dashboard).
- `GET /api/health` : Vérification du fonctionnement du backend.
- `GET /api/sports` : Liste des sports pris en charge.
- `GET /api/matches/<sport_slug>` : Liste des matchs par sport.
- `GET /api/live/<sport_slug>/<match_id>` : Détails et cotes en direct.
- `GET /api/analyze/<match_id>` : Déclenche l'analyse IA asynchrone sur un match spécifique.

## 6. Installation et Configuration

### Prérequis
- Python 3.11 ou plus récent.
- Une clé API Google Gemini (`GOOGLE_API_KEY`).
- Optionnel mais recommandé: une clé API-Football via RapidAPI (`APISPORTS_API_KEY`) pour alimenter la page des matchs du jour/demain sans dépendre du scraping HTML.

### Étapes
1. **Créer un environnement virtuel :**
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
2. **Installer les dépendances :**
   ```bash
   pip install -r requirements.txt
   ```
3. **Configurer les variables d'environnement :**
   Créez un fichier `.env` à la racine (basé sur `.env.example`) :
   ```env
   SECRET_KEY=votre_secret
   DATABASE_URL=sqlite:///app.db
   GOOGLE_API_KEY=votre_cle_api_gemini
   GEMINI_MODEL=gemini-flash-latest
   API_FOOTBALL_KEY=votre_cle_api_football
   FLASK_ENV=development
   ```
4. **Lancer le serveur :**
   ```bash
   python run.py
   ```
   L'application sera accessible sur `http://localhost:5000`.

## 6.1. Page Matchs du Jour / Demain

Route Web:
- `GET /matchs-du-jour?day=today`
- `GET /matchs-du-jour?day=tomorrow`

Comportement de la source de données:
- La route web utilise le service `app/services/api_football.py` et la variable `API_FOOTBALL_KEY`.
- Aucun fallback scraper n'est utilisé sur cette page.

Format attendu de la donnée affichée:
- Équipe domicile
- Heure / Score
- Équipe visiteur

## 7. Pistes d'Évolution (Roadmap)
- **Websockets :** Remplacer le polling par des WebSockets pour une mise à jour en temps réel des cotes sur le dashboard.
- **Support de nouveaux bookmakers :** Ajouter des Scrapers pour 1xBet, Bet365, etc.
- **Backtesting :** Enregistrer les résultats finaux des matchs pour comparer avec les prédictions et ajuster automatiquement le prompt du modèle IA.
- **Authentification :** Ajouter un système de login pour gérer les abonnements des utilisateurs SaaS (Stripe).
