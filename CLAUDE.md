# CLAUDE.md — MarketMind

Guidance for Claude Code when building MarketMind: a web app that explains how news and events move markets, helps beginners learn, and supports (never replaces) their investment decisions.

---

## 1. Product summary

MarketMind is a web app with three jobs:

1. **Explain the news.** Pull current news, tag market-relevant events (war, sanctions, RBI/Fed decisions, budget, elections, oil and gold moves), and show which markets, sectors and stocks they touch, with sources and timestamps.
2. **Show the evidence.** For any stock or event, show a plain-language explanation, the price and news history, the signals used, and the known limits.
3. **Practise safely.** Risk calculator (position sizing from capital and max loss per trade) and a paper-trading portfolio.

### Non-negotiable product rules

- **No personal investment advice.** The app never says "buy X" or "invest ₹Y in Z". It gives frameworks, checklists and calculations. Show a visible disclaimer on every analysis page: *"Educational information only. Not investment advice. Consult a SEBI-registered adviser before investing."*
- **No false precision.** Never show a single confident percentage like "78% confidence" or a tight price target without a backtest and a caveat. Show scenarios, ranges and historical hit rates with sample sizes.
- **Uncertainty is always visible.** Every signal shows: the data age, the sample size behind the historical stat, and whether the news may already be priced in.
- **Sources for every claim.** Every news-derived statement links to its source article and timestamp.
- **Beginner first.** Every technical term (stock, stop-loss, VIX, RSI, etc.) has a tooltip or glossary link in plain language.
- **Data freshness is labelled.** Prices show "delayed by N minutes" or "as of <timestamp>". Never imply real-time exchange data.

---

## 2. Scope

### In scope (v1)
- Market dashboard: indices (NIFTY, SENSEX, VIX), commodities (oil, gold), USD/INR, interest-rate context.
- News feed with event tagging and market-impact mapping.
- Event explainer pages (e.g., "Oil spike" → affected sectors, past similar episodes).
- Stock explainer page: price chart, news timeline, key indicators, fundamentals snapshot, glossary.
- Historical reaction lookup: "After past oil spikes, what did these sectors do over 1, 5 and 20 trading days?" — shown as history with sample size.
- Risk calculator.
- Paper-trading portfolio with P&L and trade journal.
- Glossary and "What this app can't tell you" page.

### Stretch (v2, only after v1 is stable)
- Price-direction model with walk-forward evaluation and calibrated probabilities, shown as a *research* page with its full track record.
- SHAP-based explanation of model outputs in plain language.
- Watchlist alerts.

### Out of scope
- Real trading or broker integration.
- Personalised buy/sell recommendations or allocation of a user's real money.
- Intraday or high-frequency signals.
- Any claim of guaranteed or near-guaranteed returns.

---

## 3. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React + Vite + TypeScript, Recharts or Lightweight Charts, Tailwind CSS | Fast to build, good charts, polished UI |
| Backend | Python 3.12 + FastAPI, Pydantic v2 | Matches the data/ML ecosystem; typed APIs |
| Database | SQLite for dev, PostgreSQL for deploy (SQLAlchemy 2.x, Alembic migrations) | Simple start, clear upgrade path |
| Background jobs | APScheduler (in-process) for v1 | No extra infrastructure |
| Market data | `yfinance` (labelled as delayed/unofficial) | Free, adequate for learning |
| News | NewsAPI, GDELT, and RSS (Economic Times, Moneycontrol, Reuters) | Free tiers, broad coverage |
| NLP | `transformers` with FinBERT for sentiment; zero-shot or keyword rules for event tags | Finance-tuned sentiment |
| Testing | pytest (backend), Vitest + React Testing Library (frontend), Playwright (one smoke E2E) | Standard, low friction |
| Tooling | Ruff, mypy (strict on `services/`), ESLint, Prettier, pre-commit | Consistency |
| Deploy | Docker Compose (api, web, db); later Render/Railway/Fly.io | One command to run locally |

---

## 4. Repository structure

```
marketmind/
├── CLAUDE.md                     # this file
├── README.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── migrations/               # Alembic revisions
│   ├── app/
│   │   ├── main.py               # FastAPI app factory, router registration, CORS
│   │   ├── config.py             # Settings (pydantic-settings), reads .env
│   │   ├── db.py                 # engine, session, Base
│   │   ├── deps.py               # shared FastAPI dependencies
│   │   ├── api/
│   │   │   ├── routes_market.py
│   │   │   ├── routes_news.py
│   │   │   ├── routes_events.py
│   │   │   ├── routes_stocks.py
│   │   │   ├── routes_risk.py
│   │   │   ├── routes_paper.py
│   │   │   └── routes_glossary.py
│   │   ├── schemas/              # Pydantic request/response models
│   │   ├── models/               # SQLAlchemy ORM models
│   │   ├── services/
│   │   │   ├── market_data.py    # price ingestion + cache
│   │   │   ├── news_ingest.py    # fetch, dedupe, store articles
│   │   │   ├── tagging.py        # event tagging rules/classifier
│   │   │   ├── impact_map.py     # event → markets/sectors mapping
│   │   │   ├── sentiment.py      # FinBERT wrapper (lazy-loaded)
│   │   │   ├── historical.py     # reaction lookup over past events
│   │   │   ├── risk.py           # position sizing, max loss
│   │   │   └── paper.py          # paper portfolio logic
│   │   ├── jobs/
│   │   │   └── scheduler.py      # periodic ingest jobs
│   │   └── glossary/
│   │       └── terms.yaml        # plain-language term definitions
│   └── tests/
│       ├── unit/
│       ├── integration/
│       └── fixtures/             # saved API responses, sample articles
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── app/                  # router, layout, providers
│       ├── api/                  # typed API client (generated or hand-written)
│       ├── features/
│       │   ├── dashboard/
│       │   ├── news/
│       │   ├── events/
│       │   ├── stocks/
│       │   ├── risk/
│       │   ├── paper/
│       │   └── learn/            # glossary, "what this can't tell you"
│       ├── components/           # shared UI: Card, Tooltip, Disclaimer, SourceLink, DataAge
│       ├── lib/                  # formatters (₹, %), date utils
│       └── styles/
└── docs/
    ├── api.md
    └── methodology.md            # how tags, impact maps and historical stats are computed
```

---

## 5. Data model

All timestamps are stored in UTC and displayed in `Asia/Kolkata`.

```
Instrument
  id, symbol, name, exchange (NSE|BSE|GLOBAL), type (stock|index|commodity|fx|rate),
  sector, yf_ticker, is_active

PriceBar                      -- daily OHLCV
  instrument_id, date, open, high, low, close, volume, source, fetched_at
  PK (instrument_id, date)

Article
  id, url (unique), title, body_excerpt, publisher, published_at, fetched_at,
  language, content_hash, dedupe_group_id

ArticleInstrument             -- many-to-many with match confidence
  article_id, instrument_id, match_type (alias|ner|manual), confidence

Sentiment
  article_id, model, label (pos|neg|neu), score, created_at

Event
  id, type (war|sanction|rate_decision|budget|election|disaster|policy|company|macro|other),
  title, summary, started_at, ended_at (nullable), status (ongoing|resolved)

EventArticle                  -- which articles support which event
  event_id, article_id, relevance

ImpactRule                    -- curated mapping, human-editable
  event_type, instrument_or_sector, direction (up|down|mixed), rationale, source_url

HistoricalStudy               -- precomputed reaction stats
  id, event_type, instrument_or_sector, horizon_days (1|5|20),
  n_episodes, median_return, pct_positive, computed_at, method_version
  -- always shown together with n_episodes

PaperAccount
  id, name, starting_cash, cash, created_at

PaperTrade
  id, account_id, instrument_id, side (buy|sell), qty, price, executed_at,
  reason_note, risk_amount

PaperPosition                 -- derived or cached
  account_id, instrument_id, qty, avg_price

GlossaryTerm
  key, title, plain_explanation, example, related_terms[]
```

---

## 6. API

Base path: `/api/v1`. All responses are JSON. Errors use `{"error": {"code": "...", "message": "..."}}`. Every data response includes `as_of` (ISO timestamp) and, where relevant, `data_source` and `delay_minutes`.

### Market
- `GET /market/overview` — latest values for NIFTY, SENSEX, VIX, Brent/crude, gold, USD/INR, with change % and `as_of`.
- `GET /market/instruments/{symbol}/prices?from=&to=&interval=1d` — OHLCV history.
- `GET /market/instruments/{symbol}/summary` — plain-language summary: last move, 1/5/20-day change, volatility band, sector.

### News
- `GET /news?limit=&since=&tag=&instrument=` — articles, newest first, with tags and sentiment label.
- `GET /news/{article_id}` — full excerpt, sources, linked events and instruments.

### Events
- `GET /events?status=ongoing|resolved&type=` — list of tracked events.
- `GET /events/{event_id}` — summary, timeline of supporting articles, affected instruments/sectors (from `ImpactRule`), and reaction history.
- `GET /events/{event_id}/impact` — the impact map: each market/sector with direction, rationale and sources.
- `GET /events/history?type=oil_spike&horizon=5` — historical reaction stats with `n_episodes`, `median_return`, `pct_positive` and the method note. Never returns a stat without `n_episodes`.

### Stocks
- `GET /stocks/search?q=` — instrument search by name or symbol.
- `GET /stocks/{symbol}` — explainer page payload: summary, price chart data, related news, linked events, key indicators (RSI, 50/200-day moving averages, volume vs average), fundamentals snapshot, risk notes, disclaimer text.
- `GET /stocks/{symbol}/indicators?name=rsi&period=14` — a single indicator series, with a plain-language explanation of what it means and its limits.

### Risk calculator
- `POST /risk/position-size` — body: `{capital, max_loss_pct, entry_price, stop_loss_price}`. Returns: `risk_amount`, `per_share_risk`, `max_shares`, `position_value`, `position_pct_of_capital`, and warnings (e.g., stop too close, position > 25% of capital). Pure computation, no storage.

### Paper trading
- `POST /paper/accounts` — create account with starting cash (default ₹5,00,000).
- `GET /paper/accounts/{id}` — cash, positions, total value, P&L.
- `POST /paper/accounts/{id}/trades` — body: `{symbol, side, qty, reason_note, stop_loss_price?}`. Validates cash and max-loss-per-trade; records a journal entry.
- `GET /paper/accounts/{id}/trades` — trade history with reason notes.

### Glossary
- `GET /glossary` — all terms.
- `GET /glossary/{key}` — one term with explanation, example and related terms.

### Admin / jobs (internal; protect behind a simple token)
- `POST /admin/ingest/news` — trigger a news fetch.
- `POST /admin/ingest/prices` — trigger a price refresh.
- `POST /admin/rebuild/historical` — recompute `HistoricalStudy`.

---

## 7. Core logic

### 7.1 News ingestion
1. Fetch from each source on a schedule (every 15–30 minutes). Respect rate limits; cache responses.
2. Normalise URL (strip tracking params), compute `content_hash` of title + excerpt.
3. Dedupe by URL, then by near-duplicate title similarity (e.g., token Jaccard > 0.8 within 24 h) → same `dedupe_group_id`.
4. Match instruments by alias table (e.g., "Reliance", "RIL" → RELIANCE.NS) and sector keywords. Store `match_type` and `confidence`.
5. Run tagging and sentiment (7.2, 7.3). Store results.

### 7.2 Event tagging
- Start with **rules + keyword lists** per event type (war, sanctions, OPEC, RBI, Fed, budget, election, cyclone/flood, etc.). Rules are readable and debuggable.
- An article can have multiple tags. Tags carry a confidence score.
- Cluster articles with the same event tag within a time window into an `Event`. Mark `status=ongoing` while new articles keep appearing.
- Optional later upgrade: zero-shot classifier as a second opinion; keep the rules as the baseline.

### 7.3 Sentiment
- FinBERT returns positive/negative/neutral with a score. Lazy-load the model; cache results per article.
- Sentiment is a **feature shown for context**, not a standalone verdict.

### 7.4 Impact map
- `ImpactRule` is a **curated table**, not learned. Each row has a `rationale` and a `source_url` (e.g., a credible article explaining why oil spikes hurt airlines).
- Example rows: `war/middle-east → oil: up`, `oil: up → airlines: down`, `oil: up → upstream energy: up`, `USD/INR weakening → IT exporters: mixed`.
- Show the rationale next to every edge. The user should always see *why*.

### 7.5 Historical reaction lookup
For each `(event_type, instrument_or_sector, horizon)`:
1. Find past episodes of that event type (from the `Event` table or a curated list of dated episodes).
2. For each episode, measure the return from the event date close to the close `horizon` trading days later. Use the event's first article timestamp, and convert to the next trading day to avoid lookahead.
3. Compute `n_episodes`, median return, share of positive outcomes. Store in `HistoricalStudy` with a `method_version`.
4. The UI must show: the sample size, the dates of the episodes used, the range of outcomes, and the sentence "Past reactions do not predict future moves."

Do not report a historical average without its `n_episodes`. If `n_episodes < 5`, show "too few past episodes to say anything useful".

### 7.6 Technical indicators
Implement with `pandas` and `ta` (or hand-written): RSI(14), SMA(50), SMA(200), volume vs 20-day average, 20-day volatility. Each indicator has a glossary entry explaining what it measures and its limitations.

### 7.7 Risk calculator
```
risk_amount      = capital × max_loss_pct / 100
per_share_risk   = |entry_price − stop_loss_price|
max_shares       = floor(risk_amount / per_share_risk)
position_value   = max_shares × entry_price
position_pct     = position_value / capital × 100
```
Warnings:
- `position_pct > 25` → "This position is large relative to your capital."
- `stop_loss_price` missing → "Without a stop-loss, your loss on this trade is not limited."
- `per_share_risk / entry_price < 0.5%` → "Your stop is very close; normal price moves may trigger it."
- Invalid inputs (stop above entry for a buy, zero capital) → 422 with a clear message.

### 7.8 Paper trading
- Starting cash default ₹5,00,000. Fill price = last close (labelled as simulated, no slippage in v1; add a configurable slippage percentage).
- Reject trades that exceed cash, or whose `risk_amount` exceeds the account's max loss per trade (default 1%) when a stop-loss is given.
- Every trade requires a `reason_note` (min 10 characters). This is a deliberate learning feature.
- P&L is computed from latest stored close; show "as of" date.

### 7.9 Glossary
- `glossary/terms.yaml` holds term definitions. Loaded at startup, validated by a Pydantic model.
- Required terms for v1: stock, index, NIFTY, SENSEX, VIX, stop-loss, position size, diversification, volatility, RSI, moving average, volume, dividend, P/E ratio, sector, commodity, forex, FII/DII, repo rate, inflation, earnings, paper trading, backtest, sample size, lookahead bias, "priced in".

---

## 8. Frontend

### Screens
1. **Dashboard** (`/`) — market overview cards (NIFTY, SENSEX, VIX, oil, gold, USD/INR), today's top events, latest news with tags, data-age indicator.
2. **News** (`/news`) — filterable feed (by tag, sector, instrument), each item with publisher, time, tags, sentiment chip, and "why this matters" line.
3. **Event page** (`/events/:id`) — summary, timeline of articles, impact map (table or diagram: event → sectors → stocks, each edge with its rationale), historical reaction panel with sample size.
4. **Stock page** (`/stocks/:symbol`) — price chart with news markers, indicator panel (each with tooltip), related events, fundamentals snapshot, disclaimer.
5. **Risk calculator** (`/risk`) — form with live results and warnings.
6. **Paper trading** (`/paper`) — account summary, positions, trade form requiring a reason note, journal.
7. **Learn** (`/learn`) — glossary search, and "What MarketMind can't tell you" page.

### UI requirements
- Plain-language labels everywhere. Avoid jargon unless wrapped in a tooltip.
- Every number has a unit (₹, %, days) and an "as of" time.
- Every analysis panel has: data age, sample size where applicable, and a "why" section.
- Disclaimer component appears on event, stock and paper pages.
- Responsive layout (mobile-first grid); accessible colours (don't rely on red/green alone; use arrows and labels).
- Dark mode optional; light mode default.
- Loading, empty and error states on every data view. Show "data unavailable right now" instead of blank space.
- Charts: lightweight, with tooltips and no animated distractions.

### Components to build first
`Card`, `StatTile`, `DataAge`, `SourceLink`, `Tooltip` (with glossary link), `Disclaimer`, `ImpactMap`, `HistoricalPanel`, `SignalWhy`, `ChartPanel`, `WarningBanner`.

---

## 9. Non-functional requirements

- **Performance:** dashboard loads in under 2 s on a warm cache; API p95 under 300 ms for cached reads.
- **Reliability:** if a data source fails, the affected panel shows the last good value with its age; the rest of the app keeps working.
- **Rate limits:** respect provider limits; cache aggressively; exponential backoff on errors.
- **Security:** secrets only in `.env`; admin routes protected by a token; no user financial data stored beyond paper accounts; CORS restricted to the frontend origin.
- **Privacy:** no real account credentials or bank data collected.
- **Observability:** structured JSON logs; request IDs; a `/health` endpoint that reports DB and last-successful-ingest times.
- **Legal and ethics:** no use of content beyond short excerpts and links; no scraping behind paywalls; attribution on every article.

---

## 10. Testing and evaluation

### Backend
- **Unit:** risk calculator (including edge cases: zero stop distance, negative capital), tagging rules, dedupe logic, indicator math against known values.
- **Integration:** API routes against a test database; ingestion using saved fixtures (no live network in CI).
- **Historical stats:** a test that computes returns on a fixed synthetic series and checks the exact numbers.
- **Lookahead guard:** a test that fails if any historical calculation uses data from after the event date.

### Frontend
- Component tests for disclaimers, warnings, data-age labels.
- One Playwright smoke test: open dashboard → open an event → see impact map and sample size.

### Model/analysis evaluation (for the write-up)
- Walk-forward validation if a model is added in v2.
- Baselines: always-up, previous-direction, moving-average rule.
- Report per-stock and per-period results, not only the best case.

---

## 11. Build order

**Phase 0 — Setup (day 1)**
- Repo, Docker Compose, FastAPI skeleton with `/health`, Vite React skeleton, CI for lint and tests.

**Phase 1 — Data foundation**
- Instrument table and seed data (NIFTY, SENSEX, VIX, a few large stocks, oil, gold, USD/INR).
- Price ingestion with `yfinance` and caching. `GET /market/overview` and price history endpoints.
- Dashboard with market cards and data-age labels.

**Phase 2 — News and events**
- News ingestion, dedupe, alias matching. `GET /news`.
- Rules-based tagging and event clustering. `GET /events`.
- News feed page and event list.

**Phase 3 — Explanations**
- Curated `ImpactRule` table with rationales and sources. Impact map endpoint and UI.
- Historical reaction study for 3–5 event types. Historical panel with sample sizes.
- Stock page with indicators and glossary tooltips.

**Phase 4 — Practice tools**
- Risk calculator and its UI.
- Paper trading with reason notes and journal.
- Learn section and "What MarketMind can't tell you" page.

**Phase 5 — Polish and write-up**
- FinBERT sentiment as a context feature.
- Accessibility pass, loading/error states, README with screenshots.
- `docs/methodology.md` describing tagging, impact rules, historical method, limitations and disclaimers.
- Optional v2: walk-forward model page.

Each phase ends with a working, demoable state. Do not start a phase until the previous one passes its tests.

---

## 12. Conventions for Claude Code

- **Ask before big decisions** (new dependencies, schema changes that drop data, changing the product rules in §1).
- **Small commits** with clear messages. One feature per branch.
- **Write tests first for the risk calculator and historical stats**; these are the most error-prone.
- **Never hard-code API keys.** Read from `.env` via `config.py`; add new keys to `.env.example`.
- **Never claim a figure is real-time** in code comments, UI copy or docs.
- **Do not add features outside §2 scope** without updating this file first.
- **Keep disclaimers intact.** Do not remove or weaken them.
- **When a data source returns nothing**, the code must handle it visibly, never fill gaps with made-up numbers.
- Prefer boring, readable code. Document any non-obvious formula in `docs/methodology.md`.

---

## 13. Environment

`.env.example`:
```
APP_ENV=dev
DATABASE_URL=sqlite:///./marketmind.db
NEWSAPI_KEY=
ADMIN_TOKEN=change-me
CORS_ORIGINS=http://localhost:5173
NEWS_POLL_MINUTES=20
PRICE_POLL_MINUTES=15
MAX_LOSS_PER_TRADE_PCT=1
DEFAULT_PAPER_CASH=500000
FINBERT_MODEL=ProsusAI/finbert
```

Run locally:
```
docker compose up --build
# backend: http://localhost:8000/docs  (FastAPI interactive docs)
# frontend: http://localhost:5173
```

---

## 14. Definition of done (v1)

- [ ] Dashboard shows market overview with "as of" labels.
- [ ] News feed shows tagged articles with source links.
- [ ] At least 3 event types have an impact map with rationale and sources.
- [ ] Historical panel shows sample size, dates and range, and states its limits.
- [ ] Stock page explains each indicator in plain language.
- [ ] Risk calculator matches the formulas in §7.7 and has tests for them.
- [ ] Paper trading requires reason notes and enforces the 1% max-loss rule.
- [ ] Disclaimers appear on all analysis pages.
- [ ] No endpoint or screen gives personal buy/sell advice.
- [ ] README, `docs/api.md` and `docs/methodology.md` are complete.
