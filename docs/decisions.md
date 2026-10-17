# Decisions, additions and deviations from CLAUDE.md

CLAUDE.md is the spec. This file records every place the build **adds to it, interprets it, or differs from it**, plus what is
deliberately not built, so nothing is a surprise. (CLAUDE.md §12 asks that new dependencies and schema additions be flagged.)

## What was done with the earlier prototype
The repo previously held "MarketMind Lite", a small hackathon app. It was **moved, not deleted**, to `legacy/lite/`
(`git log --follow` still works). The new build replaces it at the repo root. Its RSI maths was reused and re-tested.

## Additions to the data model (§5)
| Addition | Why |
|---|---|
| Table `article_tag` | The spec says articles carry tags with confidence; it did not give them a table. Stores tag, confidence band input and the matched keywords. |
| Table `fundamentals` | Stock page needs a fundamentals snapshot with its own age. |
| Table `ingest_run` | `/health` must report "last successful ingest" and failures must be visible, not silent. |
| `historical_study.min_return`, `max_return`, `episodes` (JSON) | §7.5 requires showing the range of outcomes and the dates used, so they are stored with the stat. |
| `paper_account.max_loss_pct` | §7.8 says "the account's max loss per trade", so it lives on the account. |
| `paper_trade.stop_loss_price`, `price_as_of` | Journal shows the stop and the date of the close used as the simulated fill. |
| Event types `oil_spike`, `gold_move` | §1 and §6 use `oil_spike` and "oil and gold moves" as tagged events, but §5's list omits them. |

## Additions to the API and UI
- `GET /events` also accepts `limit`. Nothing was removed from §6.
- Admin routes return `202` and run as background tasks (a first price load can take minutes).
- Frontend pages beyond §8: `/events` (list + "explore past reactions" so history can be shown even before a live event exists), `/stocks` (search/index) and `/learn/limits` ("What MarketMind can't tell you" as its own page).

## Configuration added to `.env.example`
`PAPER_SLIPPAGE_PCT` (§7.8 says slippage should be configurable), `REPO_RATE_PCT` / `REPO_RATE_AS_OF` (see below),
`POSTGRES_PASSWORD` (Compose). `ENABLE_SCHEDULER` exists only so tests and scripts can switch background jobs off.

## New dependencies (flag per §12)
Beyond the stack table in §3: `pydantic-settings` (the spec's `config.py`), `feedparser` (RSS parsing), `httpx`
(HTTP with timeouts), `psycopg[binary]` (the PostgreSQL deploy path). `transformers`/`torch` are an **optional extra** (`.[nlp]`)
so the app runs without them. The `ta` library mentioned in §7.6 is *not* used: indicators are hand-written and tested.

## Interpretations
- **Interest-rate context (§2)** has no free, reliable API. The dashboard shows the repo rate only if the operator sets `REPO_RATE_PCT`; otherwise it says "unavailable" and links to rbi.org.in. No rate is hard-coded.
- **Impact-rule sources (§7.4)**: `source_url`s are reference-institution home pages, not specific articles (I cannot verify deep links offline). They are flagged as such in `methodology.md` for a curator to improve.
- **Historical anchor (§7.5)**: "convert to the next trading day" is implemented as *first trading day strictly after the event date* (the most conservative reading). Same-day moves are excluded by design.
- **`delay_minutes`** is reported as 15 for Yahoo-sourced data, described as "at least", because the true delay is not published.
- **Risk calculator** is long-only in v1 (stop must be below entry), matching "stop above entry for a buy → 422".
- **Confidence** in the API is a band (`low/medium/high`), never a percentage, to respect "no false precision".
- **mypy strict** is applied to `app/services/` as specified; route modules are checked more loosely.
- **Python**: spec says 3.12. Docker and CI use 3.12; local development here ran 3.13 (no 3.13-only syntax is used).

## Deliberately not built
v2 items: price-direction model, SHAP explanations, watchlist alerts (§2 says only after v1 is stable). Also out of scope per §2: real trading, personalised advice, intraday data.

## Not verified in the build environment
The sandbox blocked Yahoo Finance, news hosts and Docker registries (proxy returned HTTP 403). Therefore these were written
defensively and tested with fixtures/fakes, but **not run against the live services**:
live `yfinance` ingestion and `fundamentals`; live RSS/NewsAPI/GDELT fetches (the Reuters RSS URL in particular may have changed);
FinBERT model download and scoring; the PostgreSQL path; `docker compose up --build` (the Compose file does validate with `docker compose config`).
The checklist in the README covers a first run on a normal connection.

## Things worth a human decision next
1. Replace home-page `source_url`s with specific explanatory pages, and review the dated episodes in `episodes.yaml`.
2. Decide whether to keep Reuters' RSS endpoint (public RSS availability has changed over time) or swap in another source.
3. Pick a deployment target (Render / Railway / Fly.io) and set a real `ADMIN_TOKEN`.
