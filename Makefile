# Makefile - KisanSahayak (complete)
# Usage examples:
#   make help
#   make dev          # runs docker-compose (backend + qdrant + postgres)
#   make backend/run  # run backend locally (uvicorn)
#   make ingest       # run ingestion scripts locally
#   make qdrant/init  # initialize qdrant collections
#   make frontend     # start expo frontend
#   make whisper/build && make whisper/run

SHELL := /bin/bash
.PHONY: help dev backend/run backend/docker-build whisper/build whisper/run qdrant/init db/migrate ingest ingest/docs ingest/prices ingest/weather frontend start-frontend test clean logs docker/up docker/down

# Helper env
ENV_FILE := .env
export $(shell test -f $(ENV_FILE) && sed -n 's/#.*//; /^$$/d; s/"/\"/g; p' $(ENV_FILE) | xargs ) || true

# ---------- Help ----------
help:
	@echo "KisanSahayak Makefile"
	@echo ""
	@echo "Targets:"
	@echo "  help               - show this help"
	@echo "  dev                - docker-compose up (backend + qdrant + postgres)"
	@echo "  docker/up          - alias for dev"
	@echo "  docker/down        - docker-compose down (remove containers)"
	@echo "  backend/run        - run backend locally (uvicorn)"
	@echo "  backend/docker-build - build backend docker image"
	@echo "  qdrant/init        - initialize qdrant collections (python script)"
	@echo "  db/migrate         - apply SQL migrations to DATABASE_URL"
	@echo "  ingest             - run all ingestion (docs, prices, weather)"
	@echo "  ingest/docs        - ingest documents (PDFs -> Qdrant)"
	@echo "  ingest/prices      - ingest mandi/price data"
	@echo "  ingest/weather     - ingest weather snapshots"
	@echo "  frontend           - start mobile Expo frontend"
	@echo "  whisper/build      - build whisper container (if using container)"
	@echo "  whisper/run        - run whisper container (if built)"
	@echo "  test               - run tests"
	@echo "  logs               - docker-compose logs -f backend"
	@echo "  clean              - remove pycache, node cache, docker prunes (careful)"
	@echo ""

# ---------- Docker compose (dev) ----------
dev:
	docker-compose up --build

docker/up: dev

docker/down:
	docker-compose down --remove-orphans

logs:
	docker-compose logs -f backend

# ---------- Backend (local) ----------
backend/run:
	# Run backend locally for development (requires Python venv with requirements installed)
	cd backend && \
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

backend/docker-build:
	docker build -t kisansahayak-backend:dev backend

# ---------- Qdrant init ----------
qdrant/init:
	@echo "Initializing Qdrant collections..."
	python qdrant/init_collections.py

# ---------- Database migrations ----------
db/migrate:
	@if [ -z "$$DATABASE_URL" ]; then echo "DATABASE_URL not set. Copy .env.example to .env and set DATABASE_URL"; exit 1; fi
	@echo "Applying SQL migrations to $$DATABASE_URL"
	psql "$$DATABASE_URL" -f sql/migrations/001_create_tables.sql

# ---------- Ingestion ----------
ingest: ingest/docs ingest/prices ingest/weather

ingest/docs:
	@echo "Running document ingestion..."
	python backend/scripts/ingest/ingest_runner.py

ingest/prices:
	@echo "Running price ingestion..."
	python backend/scripts/ingest/ingest_prices.py

ingest/weather:
	@echo "Running weather ingestion..."
	python backend/scripts/ingest/ingest_weather.py

# ---------- Whisper (optional container) ----------
whisper/build:
	@echo "Building whisper image..."
	docker build -t kisansahayak-whisper:latest ./whisper

whisper/run:
	@echo "Running whisper container (make sure /models is mounted)..."
	docker run --rm -it -p 5001:5001 -v $(shell pwd)/whisper/models:/models --name kisansahayak-whisper kisansahayak-whisper:latest

# ---------- Frontend (Expo) ----------
frontend:
	cd mobile && npm install
	cd mobile && npx expo start

start-frontend: frontend

# ---------- Tests ----------
test:
	pytest -q

# ---------- Cleanup ----------
clean:
	@echo "Cleaning Python caches and node modules (local)..."
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	# optionally remove node_modules in mobile
	-if [ -d mobile/node_modules ]; then rm -rf mobile/node_modules; fi
	@echo "Done."

# ---------- Misc ----------
build: backend/docker-build whisper/build
