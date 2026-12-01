# Akane (茜)

Akane est une appli web pour apprendre le japonais, faite pour un seul apprenant francophone (Brian), d'abord sur téléphone. Chaque jour, une session d'environ 15 minutes : des révisions planifiées par répétition espacée (FSRS), puis une courte histoire originale avec furigana. La progression se mesure en « mots solides » (mots vérifiés dont la mémorisation tient au moins 21 jours) et un objectif de 5 jours sur 7.

Ce que l'appli n'est pas : pas de série de jours, pas de points ni de classement, pas d'appel à une IA en production (le contenu est préparé à l'avance), pas encore d'audio.

Adresse : https://akane-akane.3istor.com (derrière la connexion de l'entreprise).

Elle repose sur le modèle CNP FastAPI + React (voir plus bas). Pour les décisions, la feuille de route et les licences : [docs/roadmap.md](docs/roadmap.md), [docs/decisions/](docs/decisions/), [docs/content-sources.md](docs/content-sources.md). La conception complète est dans [docs/superpowers/specs/2026-11-30-akane-design.md](docs/superpowers/specs/2026-11-30-akane-design.md).

## Lancer en local

```bash
make install            # venv backend et node_modules frontend
make check              # tests backend, puis build frontend
docker compose up --build
```

Frontend sur http://localhost:3001, API sur http://localhost:8081/docs. SQLite par défaut.

## Organisation du dépôt

```text
backend/
  migrate               # Alembic, puis synchronisation du contenu
  content/              # mots et histoires en JSON
  app/
    routers/            # me, placement, session, stories, stats
    services/           # srs (FSRS), session, placement, stats, days, users
    schemas/            # modèles Pydantic des réponses
    content/            # validation (schema.py) et chargement (sync.py)
    security.py         # identité de l'utilisateur depuis le jeton SSO
frontend/src/           # React (Vite)
scripts/check_readings.py
docs/                   # feuille de route, décisions, sources, conception, recherche
deploy/                 # géré par la plateforme
```

Points d'entrée de l'API : `GET /api/me`, `PATCH /api/me/settings`, `GET` et `POST /api/placement`, `POST /api/session/start`, `POST /api/reviews`, `POST /api/session/complete`, `GET /api/stories`, `GET /api/stories/{slug}`, `POST /api/stories/{slug}/finish`, `GET /api/stats`, `POST /api/lookups`, `GET /api/pitfalls`, `POST /api/pitfalls/review-now`, plus `GET /health`.

## Ajouter du contenu

Les fichiers sont dans `backend/content/`. Les règles complètes sont dans `backend/content/README.md`.

Mots, `words/*.json` : un tableau d'objets

```json
{"slug": "iku", "jp": "行く", "reading": "いく", "meaning_fr": "aller", "pos": "verbe",
 "example_jp": "明日、駅に行きます。", "example_fr": "Demain, je vais à la gare.",
 "freq_rank": 6, "tags": ["actions", "jlpt-n5"]}
```

Histoires, `stories/*.json` : un objet par fichier

```json
{"slug": "ramen-sous-la-pluie", "title_jp": "...", "title_fr": "...", "theme": "cuisine",
 "level": 1, "sort_order": 1,
 "segments": [{"t": "金曜日", "r": "きんようび", "g": "vendredi"}, {"t": "の"}],
 "translation_fr": "...", "word_slugs": ["iku"]}
```

`r` est la lecture (obligatoire si le segment contient un kanji), `g` la glose française au toucher. Les `word_slugs` doivent exister dans les mots.

Ensuite :

```bash
(cd backend && .venv/bin/python -m pytest app/test_content.py -q)   # valide le contenu
pip install jamdict jamdict-data
python3 scripts/check_readings.py   # depuis la racine du dépôt; lectures contre JMdict
```

Le contenu est chargé en base par `backend/migrate` : un commit, puis une release.

## Faire une release sur CNP

1. Fusionner sur `main` avec la CI au vert.
2. Poser un tag `vX.Y.Z`, depuis la CMP (https://cmp.3istor.com) ou avec l'outil `cut_release` du MCP `cnp`.
3. La CI construit les images, puis la plateforme lance `backend/migrate` (Alembic, puis synchronisation du contenu) avant de démarrer la nouvelle version. Si la migration échoue, l'ancienne version continue de tourner.

# Modèle d'origine (CNP FastAPI + React)

Les sections suivantes viennent du modèle et restent valables.

### Installation & Démarrage

#### Prérequis

- Python 3.11 ou supérieur
- Node.js compatible avec la version de Vite du `frontend/package.json` (le Dockerfile utilise Node.js 26)
- pip et virtualenv/venv

#### Backend en local

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend en local

```bash
cd frontend
npm install
npm run dev
```

#### Démarrage avec Docker

```bash
docker compose up --build
```

Le backend est exposé sur http://localhost:8081 et le frontend sur http://localhost:3001.

#### Base de données

La configuration est pilotée par variables d’environnement. Le backend accepte trois modes :

- `DB_ENABLED=true` et `DB_TYPE=sqlite` pour un mode local sans dépendance externe
- `DB_ENABLED=true` et `DB_TYPE=postgres` pour PostgreSQL
- `DB_ENABLED=false` pour désactiver toute connexion à la base

Exemple minimal pour SQLite :

```env
DB_ENABLED=true
DB_TYPE=sqlite
SQLITE_PATH=./app.db
```

Pour PostgreSQL avec Docker, activez le profil dédié :

```bash
docker compose --profile postgres up --build
```

#### Migrations de base de données

Le schéma est géré par [Alembic](https://alembic.sqlalchemy.org/), selon le standard de migration CNP v1. `docker compose up` applique les migrations avant de démarrer le backend, comme la plateforme le fait avant chaque release.

| Règle | Concrètement |
|---|---|
| M-1 | Les migrations sont des fichiers versionnés dans `backend/migrations/versions/`. |
| M-2 | Aucune modification de schéma au démarrage : pas de `Base.metadata.create_all()`. |
| M-3 | Un seul point d'entrée, `backend/migrate`, idempotent : relancé sans rien à faire, il sort en 0. |
| M-4 | En prod, seule la plateforme lance les migrations, dans un Job exécuté après une sauvegarde de la base. |
| M-5 | **Toute migration de la release N fonctionne avec le code de la release N-1**, qui tourne encore pendant le déploiement. |
| M-6 | Pas de migration descendante en prod : on corrige avec une nouvelle migration. |
| M-7 | Pas de traitement de données lourd dans une migration (le Job est arrêté après `migrations.timeout`, 5 min par défaut). Les backfills se font dans le code, par lots. |

Ce qui passe en une release et ce qui se découpe :

| Opération | Releases | Comment |
|---|---|---|
| Ajouter une table, une colonne nullable ou avec défaut | 1 | Direct. |
| Ajouter un index | 1 | `postgresql_concurrently=True` dans `op.get_context().autocommit_block()`. |
| Rendre une colonne obligatoire | 2 | N : le code écrit toujours la valeur, backfill. N+1 : `nullable=False`. |
| Supprimer une colonne ou une table | 2 | N : le code ne la lit plus. N+1 : `drop_column`. |
| Renommer ou changer le type d'une colonne | 3 | N : nouvelle colonne, écriture dans les deux, backfill. N+1 : lecture de la nouvelle. N+2 : suppression de l'ancienne. |

Au quotidien :

1. Modifier les modèles dans `backend/app/models.py`.
2. `make migration name="add email_verified"` génère la révision avec `alembic revision --autogenerate`.
3. Relire le fichier généré. L'autogenerate prend un renommage pour une suppression suivie d'un ajout.
4. `docker compose up` applique la migration en local.
5. Ouvrir la PR. La CI vérifie la règle M-5 avec [squawk](https://squawkhq.com/) sur le SQL PostgreSQL de chaque nouvelle révision.

La révision qui termine un découpage, par exemple le `drop_column` de la release N+1, le déclare dans son fichier : `squawk_ignore = ["ban-drop-column"]`. Une migration qui casse vraiment la version en cours demande le label de PR `migration:breaking`, puis la validation d'un admin du projet au moment de la release.

Pour lancer une release, poser un tag `vX.Y.Z` sur main. La CI publie les images avec le tag `X.Y.Z`.

### Structure du projet

Structure actuelle du dépôt :

```text
template-app-webapp-python-fastapi-react/
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── migrate                   # point d'entrée des migrations
│   ├── .squawk.toml              # règles du lint de migration
│   ├── migrations/
│   │   ├── env.py
│   │   └── versions/
│   ├── scripts/
│   │   └── lint_migrations.py
│   └── app/
│       ├── __init__.py
│       ├── config.py
│       ├── database.py
│       ├── models.py
│       ├── main.py
│       ├── test_main.py
│       └── test_migrations.py
├── deploy/
│   ├── values-backend.yaml
│   └── values-frontend.yaml
├── frontend/
│   ├── Dockerfile
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       ├── main.jsx
│       └── style.css
├── docker-compose.yml
├── Makefile
└── README.md
```

Structure cible recommandée pour faire évoluer le backend sans casser l’architecture :

```text
backend/app/
├── core/
│   └── config.py
├── database/
│   ├── base.py
│   └── session.py
├── models/
├── schemas/
├── routers/
├── services/
└── main.py
```

Règle pratique : les routes restent fines, les validations vivent dans les schémas Pydantic, et la logique métier doit sortir du router dès qu’elle devient non triviale.

### Documentation interactive

Une fois le backend démarré, ouvrez :

- http://localhost:8000/docs pour Swagger UI
- http://localhost:8000/redoc pour ReDoc

Si vous passez par Docker Compose, l’API reste accessible via http://localhost:8081/docs et http://localhost:8081/redoc.

### Observabilité

Le backend arrive instrumenté (`backend/app/telemetry.py`) :

- **Logs JSON** sur stdout, une ligne par événement, avec `trace_id` et `span_id` de la requête en cours. Chaque requête produit une ligne `app.request` (méthode, route, statut, durée).
- **Métriques Prometheus** sur `GET /metrics` : `http_server_request_duration_seconds` par méthode, modèle de route (jamais le chemin brut) et statut. `/health` et `/metrics` ne sont pas comptés.
- **Traces OpenTelemetry** : FastAPI, appels httpx et requêtes PostgreSQL, envoyées en OTLP/gRPC à `OTEL_EXPORTER_OTLP_ENDPOINT` (par défaut la passerelle de la plateforme). Échantillonnage parent-based, ratio `OTEL_TRACES_SAMPLER_ARG` (1.0 par défaut). `OTEL_SDK_DISABLED=true` coupe les traces ; en local, Docker Compose met `OTEL_TRACES_EXPORTER=none`.

L'app ne déclare que `service.name` (`OTEL_SERVICE_NAME`) et `service.version` (`APP_VERSION`) : le collecteur ajoute lui-même le projet, le namespace et le pod.

### Tests

```bash
cd backend
pytest
```

### 🤖 Tu travailles avec une IA ?

Le dépôt contient un harnais d'agent : l'agent trouve seul les commandes, les conventions et l'usage des services de la plateforme, sans qu'on ait à les lui rappeler.

| Fichier | Rôle |
|---|---|
| [AGENTS.md](AGENTS.md) | Lu par tous les agents (Claude Code, Codex, Cursor, Copilot) à chaque session : commandes, contrat avec la plateforme, conventions, pièges. À compléter avec ce que fait l'app. |
| [CLAUDE.md](CLAUDE.md) | Importe `AGENTS.md` et ajoute les consignes propres à Claude Code. |
| `.claude/skills/using-cnp-services/` | Base de données, sauvegardes, secrets, SSO et utilisateur connecté, releases, logs, mise en veille. Chargée quand la tâche les concerne. |
| `.claude/rules/migrations.md` | Règles de migration, chargées quand l'agent touche les modèles ou les migrations. |
| `.claude/settings.json` | Ce qui doit tenir à chaque fois : lecture des `.env` interdite, confirmation avant d'éditer les fichiers gérés par la plateforme, plugin `cnp` (MCP de la CMP et guides de la plateforme). |

Vérification : `make install` une fois, puis `make check`. Une erreur qu'un agent fait deux fois s'ajoute dans la section « Gotchas » d'`AGENTS.md`, ou devient une règle de `.claude/settings.json` si elle ne souffre aucune exception.
