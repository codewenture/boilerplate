.PHONY: install sync run run-prod migrate downgrade history migration fernet-key docker-up docker-down docker-dev lint format

# ── Dependencies ──────────────────────────────────────────────────────────────
# Install base deps + a DB driver. Default: mysql.
# Usage: make install           → base + MySQL driver
#        make install DB=postgres
#        make install DB=sqlite

DB ?= mysql

install:
	pip install -r requirements.txt
	$(MAKE) _install-driver-$(DB)

_install-driver-mysql:
	pip install --no-cache-dir "aiomysql>=0.2.0" "pymysql>=1.1.3"

_install-driver-postgres:
	pip install --no-cache-dir "asyncpg>=0.29.0" "psycopg2-binary>=2.9.9"

_install-driver-sqlite:
	pip install --no-cache-dir "aiosqlite>=0.20.0"

sync:
	uv sync --extra $(DB)

# ── Development server ────────────────────────────────────────────────────────

run:
	uvicorn main:app --reload --host 0.0.0.0 --port 8000 --reload-dir src --reload-dir core --reload-dir config --reload-dir db

run-prod:
	uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4

# ── Database migrations ───────────────────────────────────────────────────────

migrate:
	alembic upgrade head

downgrade:
	alembic downgrade -1

history:
	alembic history --verbose

# make migration msg="add users table"
migration:
	alembic revision --autogenerate -m "$(msg)"

# ── Docker ────────────────────────────────────────────────────────────────────
# ENV_FILE controls which .env is loaded into the container (default: .env.local)
# Usage: make docker-prod   → uses .env.prod
#        make docker-dev    → uses .env.local  (with live source mounts)
#        ENV_FILE=.env.staging make docker-up  → override manually

docker-up:
	ENV_FILE=.env.prod docker compose -f deploy/docker-compose.yml up -d --build

docker-down:
	docker compose -f deploy/docker-compose.yml down

docker-dev:
	ENV_FILE=.env.local docker compose -f deploy/docker-compose.dev.yml up --build

deploy:
	@bash scripts/deploy.sh

# ── Code quality ──────────────────────────────────────────────────────────────

lint:
	ruff check .

lint-fix:
	ruff check --fix .

format:
	ruff format .

pre-commit-install:
	pre-commit install

pre-commit-run:
	pre-commit run --all-files

# ── Utilities ─────────────────────────────────────────────────────────────────

fernet-key:
	python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
