.PHONY: install check monde-check episodes-check migrate migration qos qos-db qos-backend qos-browser

# Agents run each command in a fresh shell, so use the venv's python directly.
PYTHON := $(if $(wildcard backend/.venv/bin/python),.venv/bin/python,python3)

install:
	cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
	cd frontend && npm install

check:
	cd backend && $(PYTHON) -m pytest -q
	cd backend && $(PYTHON) -m pytest -q -p no:cacheprovider ../tools/kanji ../tools/voice ../tools/fonts ../tools/content
	cd frontend && npm run build

# Le monde: the checks of the content sync with the warnings and the count of lines (docs/monde/guide-auteur.md).
# `make monde-check LINES=1` also lists every line, to have the Japanese reviewed.
monde-check:
	cd backend && $(PYTHON) -m app.content.monde_check $(if $(LINES),--lines,)

# The lore's episodes (backend/content/episodes/): the same checks as the content sync, the register warnings, and
# with LINES=1 every line and choice to have the Japanese reviewed.
episodes-check:
	cd backend && $(PYTHON) -m app.content.episodes $(if $(LINES),--lines,)

migrate:
	docker compose run --rm migrate

migration:
	@test -n "$(name)" || { echo 'usage: make migration name="add email_verified"'; exit 1; }
	docker compose run --rm -e MIGRATION_NAME="$(name)" migrate \
		sh -c '/app/migrate && alembic revision --autogenerate -m "$$MIGRATION_NAME"'

# Service levels (docs/qualite-de-service.md), on PostgreSQL with the heavy dataset (seeded by the tests).
# `make qos-db` starts a throwaway PostgreSQL in Docker on QOS_DB_PORT; any other one works with QOS_DB_*.
# The browser part needs a Python with Playwright (QOS_PYTHON) and Chrome or Playwright's Chromium.
QOS_DB_HOST ?= 127.0.0.1
QOS_DB_PORT ?= 54330
QOS_DB_NAME ?= akane_qos
QOS_DB_USER ?= akane
QOS_DB_PASSWORD ?= akane
QOS_PYTHON ?= python3
QOS_ENV = DB_TYPE=postgres DB_HOST=$(QOS_DB_HOST) DB_PORT=$(QOS_DB_PORT) DB_NAME=$(QOS_DB_NAME) \
	DB_USER=$(QOS_DB_USER) DB_PASSWORD=$(QOS_DB_PASSWORD)

qos: qos-backend qos-browser

qos-db:
	docker run -d --rm --name akane-qos-db -p $(QOS_DB_PORT):5432 -e POSTGRES_USER=$(QOS_DB_USER) \
		-e POSTGRES_PASSWORD=$(QOS_DB_PASSWORD) -e POSTGRES_DB=$(QOS_DB_NAME) postgres:16

qos-backend:
	cd backend && $(QOS_ENV) $(PYTHON) -m pytest -q -p no:cacheprovider ../tools/qos/test_backend_latency.py

qos-browser:
	cd frontend && BUDGET_JSON=$(CURDIR)/frontend/dist/budget-report.json npm run build
	cd backend && $(QOS_ENV) QOS_REQUIRE_BROWSER=1 \
		$(QOS_PYTHON) -m pytest -q -s -p no:cacheprovider ../tools/qos/test_browser_home.py
