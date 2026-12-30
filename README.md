# Betting Expert SaaS - Documentation Complète

## 📖 Introduction
**Betting Expert SaaS** est une plateforme avancée de pronostics sportifs (Football, Basketball, Tennis). Elle collecte les données des matchs via des scrapers automatisés (ex: Betika), les analyse à l'aide de l'IA (Google Gemini) et présente les pronostics dans un tableau de bord moderne et élégant (Dark Mode).

## 🚀 Architecture Globale
Le projet utilise une architecture **Flask Application Factory** orientée objet pour assurer la modularité et l'évolutivité.

### Structure du projet
```text
betting_expert_saas/
├── app/
│   ├── extensions.py       # Initialisation des extensions Flask (SQLAlchemy, APScheduler, etc.)
│   ├── models/             # Modèles de base de données (SQLAlchemy ORM)
│   ├── schemas/            # Schémas de validation (Marshmallow/Pydantic si applicable)
│   ├── scrapers/           # Moteurs de scraping (Factory Pattern, BaseScraper)
│   ├── services/           # Logique métier (IA Engine, Planification de tâches)
│   ├── web/                # Routes et APIs Flask (Blueprints)
│   ├── templates/          # Vues HTML (Jinja2)
│   └── static/             # Fichiers CSS/JS (Tailwind, Alpine.js)
├── config.py               # Configuration de l'application (Dev, Prod, Test)
├── requirements.txt        # Dépendances Python
└── run.py                  # Point d'entrée de l'application
```

## 🛠 Prérequis et Installation
1. **Python 3.11+**
2. Cloner le projet et créer un environnement virtuel :
   ```bash
   python -m venv venv
   source venv/bin/activate  # Sur Windows: venv\Scripts\activate
   ```
3. Installer les dépendances :
   ```bash
   pip install -r requirements.txt
   ```
4. Configuration :
   Copier le fichier `.env.example` en `.env` et remplir les variables :
   ```env
   SECRET_KEY=votre_cle_secrete
   DATABASE_URL=sqlite:///app.db
   GOOGLE_API_KEY=votre_cle_gemini
   GEMINI_MODEL=gemini-pro
   FLASK_ENV=development
   ```
5. Lancement :
   ```bash
   python run.py
   ```

## 🧠 Modèles de conception utilisés
- **Factory Pattern** : Utilisé dans `scrapers/factory.py` pour instancier dynamiquement le bon scraper en fonction du sport.
- **Repository/ORM** : Les données sont gérées par SQLAlchemy (`models/`).
- **Dependency Injection** : Via les Blueprints Flask et le registre d'extensions.

## 📡 API Endpoints (Routes REST)
- `GET /` : Affiche le Dashboard principal.
- `GET /api/health` : Vérifie l'état de santé de l'API.
- `GET /api/sports` : Récupère la liste des sports supportés.
- `GET /api/matches/<sport_slug>` : Récupère les matchs pour un sport spécifique.
- `GET /api/live/<sport_slug>/<match_external_id>` : Récupère les données en direct.
- `GET /api/analyze/<match_id>` : Déclenche l'analyse IA pour un match donné.

## 🤖 Moteur IA et Scraping
- Le module `scrapers` récupère les cotes et les statistiques. Chaque sport a son propre scraper qui hérite de `base_scraper.py`.
- Le module `services/ai_engine.py` structure les requêtes vers l'API Gemini pour fournir un pourcentage de confiance et des pronostics détaillés.
- Le module `services/task_scheduler.py` gère les mises à jour en arrière-plan via APScheduler.
