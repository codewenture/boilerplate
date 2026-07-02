# DB_DRIVER controls which async + sync driver pair gets installed.
# Build with:  docker build --build-arg DB_DRIVER=mysql .
#              docker build --build-arg DB_DRIVER=postgres .
ARG DB_DRIVER=mysql

FROM python:3.13-slim

ARG DB_DRIVER

# System deps — install DB client tool matching the driver
RUN apt-get update && apt-get install -y \
    build-essential gcc g++ curl \
    && case "${DB_DRIVER}" in \
         mysql)    apt-get install -y default-mysql-client ;; \
         postgres) apt-get install -y postgresql-client ;; \
       esac \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV PYTHONUNBUFFERED=1

# Install base Python deps (no DB driver yet)
COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

# Install the right DB driver based on build arg
RUN case "${DB_DRIVER}" in \
      mysql)    pip install --no-cache-dir "aiomysql>=0.2.0" "pymysql>=1.1.3" ;; \
      postgres) pip install --no-cache-dir "asyncpg>=0.29.0" "psycopg2-binary>=2.9.9" ;; \
      sqlite)   pip install --no-cache-dir "aiosqlite>=0.20.0" ;; \
    esac

# Copy application code
COPY config/ ./config/
COPY core/ ./core/
COPY db/ ./db/
COPY src/ ./src/
COPY alembic/ ./alembic/
COPY alembic.ini .
COPY main.py .
COPY scripts/ ./scripts/

RUN pip install --no-cache-dir --no-deps .

COPY deploy/entrypoint.sh .
RUN chmod +x entrypoint.sh

ENTRYPOINT ["./entrypoint.sh"]
