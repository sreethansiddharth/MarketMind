# MarketMind

A web app that **explains how news and events move markets**, helps beginners learn, and supports (never replaces) their own
decisions. It tags market-relevant news, shows which sectors and stocks events usually touch **and why**, shows past
reactions **with sample sizes**, and lets you practise with a risk calculator and a paper-trading portfolio.

> **Educational information only. Not investment advice. Consult a SEBI-registered adviser before investing.**

It never says "buy X". It shows ranges and history instead of confident predictions, labels data age everywhere, links every
news-derived claim to its source, and says "data unavailable" rather than guessing.

## What it looks like

Real screenshots of the running app (no mock data; the build sandbox had no market-data access, so the dashboard shows its honest empty state):

| Dashboard with no data loaded | Risk calculator with warnings |
|---|---|
| ![Dashboard shows "Data unavailable right now" instead of guessing](docs/screenshots/dashboard-no-data.png) | ![Risk calculator warns when the stop is very close](docs/screenshots/risk-warning.png) |

## Documentation (start here)

| Doc | For |
|---|---|
| **[docs/overview.md](docs/overview.md)** | Explaining the project to anyone: pitch, rules, demo script, tough Q&A, status |
| [docs/api.md](docs/api.md) | Every endpoint, with examples and error codes |
| [docs/methodology.md](docs/methodology.md) | Exactly how tags, impact maps, historical stats, indicators and risk maths work, and their limits |
| [docs/decisions.md](docs/decisions.md) | Where the build adds to or differs from the spec; what is not verified |
| [CLAUDE.md](CLAUDE.md) | The product spec the build follows |

## Run it

### One command (Docker)
```bash
cp .env.example .env          # set ADMIN_TOKEN to something other than "change-me"
docker compose up --build
# backend:  http://localhost:8000/docs
# frontend: http://localhost:5173
```

### Locally, without Docker
```bash
cp .env.example backend/.env

# backend (Python 3.12+)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # add ".[nlp]" for FinBERT sentiment (large download)
alembic upgrade head               # also runs automatically on startup
uvicorn app.main:app --reload --port 8000

# frontend (Node 20+), in another terminal
cd frontend
npm install
npm run dev                        # http://localhost:5173
```
On first start the server seeds instruments and impact rules, then loads prices (~5 s after start) and news (~35 s after start),
and recomputes historical studies after about 5 minutes. Until prices exist, the dashboard honestly shows "Data unavailable right now".
To trigger jobs by hand:
```bash
curl -X POST localhost:8000/api/v1/admin/ingest/prices    -H "X-Admin-Token: $ADMIN_TOKEN"
curl -X POST localhost:8000/api/v1/admin/ingest/news      -H "X-Admin-Token: $ADMIN_TOKEN"
curl -X POST localhost:8000/api/v1/admin/rebuild/historical -H "X-Admin-Token: $ADMIN_TOKEN"
curl localhost:8000/health        # shows last successful ingest times
```

### First run checklist (needs a normal internet connection)
- [ ] `/health` reports `database: ok`
- [ ] After prices job: dashboard tiles show values with "As of ... delayed by at least 15 minutes"
- [ ] After news job: `/news` has tagged articles with working source links
- [ ] After the historical rebuild: `/events/history?type=oil_spike` returns studies, and `election` shows "too few"
- [ ] Optional: install `.[nlp]` and confirm sentiment chips appear on new articles

## Tests and checks

```bash
cd backend  && pytest -q && ruff check . && ruff format --check . && mypy app/services
cd frontend && npm run lint && npm run format:check && npm run typecheck && npm test && npm run build
cd frontend && npm run e2e         # Playwright smoke test (API mocked; set CHROMIUM_PATH to reuse an installed Chromium)
```
Tests never touch the live network: ingestion runs on saved fixtures in `backend/tests/fixtures/`, prices in tests are
clearly-synthetic series. Current status: **79 backend tests, 18 frontend tests, 1 end-to-end smoke test**, all passing.

## Project layout

```
backend/app/
  main.py            app factory, CORS, request IDs, JSON logs, /health
  api/               routes_market | news | events | stocks | risk | paper | glossary | admin
  services/          market_data, news_ingest, tagging, impact_map, sentiment,
                     historical, indicators, risk, paper, glossary, seed
  models/            SQLAlchemy models (spec section 5)
  jobs/scheduler.py  APScheduler jobs (prices, news, historical)
  data/              curated YAML: instruments, impact rules, dated episodes, targets
  glossary/terms.yaml  30 plain-language terms
backend/migrations/  Alembic
backend/tests/       unit/, integration/, fixtures/
frontend/src/
  app/               router, layout, providers      features/   dashboard, news, events, stocks, risk, paper, learn
  components/        Card, StatTile, DataAge, SourceLink, Tooltip/Term, Disclaimer, ImpactMap,
                     HistoricalPanel, SignalWhy, ChartPanel, WarningBanner, AsyncView
  api/               typed client + response types     lib/        ₹/% formatters, IST dates
docs/                overview, api, methodology, decisions
legacy/lite/         the earlier hackathon prototype (kept for reference)
```

## Configuration

See `.env.example`. Secrets only ever come from `.env`; never commit it. `NEWSAPI_KEY` is optional (RSS and GDELT work without it).

## Scope

In scope (v1): dashboard, news with event tagging, event explainers with impact maps, stock explainers, historical reaction
lookup, risk calculator, paper trading, glossary. **Not built:** the v2 research model, SHAP explanations, watchlist alerts.
Out of scope for good: real trading, personalised recommendations, intraday signals, any return guarantee.
