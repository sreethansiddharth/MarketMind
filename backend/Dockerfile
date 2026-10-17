FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
COPY pyproject.toml ./
RUN pip install --no-cache-dir "fastapi>=0.110" "uvicorn[standard]>=0.29" "pydantic>=2.6" \
    "pydantic-settings>=2.2" "sqlalchemy>=2.0" "alembic>=1.13" "pandas>=2.0" "numpy>=1.26" \
    "pyyaml>=6" "apscheduler>=3.10" "yfinance>=0.2.40" "feedparser>=6" "httpx>=0.27" "psycopg[binary]>=3.1"
COPY . .
EXPOSE 8000
# Migrations run in the app lifespan too; running them first makes failures obvious.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
