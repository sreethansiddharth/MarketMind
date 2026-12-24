# Methodology: how MarketMind's numbers and labels are produced

Everything non-obvious is written down here so it can be audited. Where a choice was a judgement call, it says so.
Code references point to the file that implements each step.

> Educational information only. Not investment advice. Consult a SEBI-registered adviser before investing.

---

## 1. News ingestion (`services/news_ingest.py`)

1. **Fetch** every `NEWS_POLL_MINUTES` (default 20) from RSS feeds (Economic Times, Moneycontrol, Reuters), NewsAPI (only if `NEWSAPI_KEY` is set) and GDELT. Each request has a 15-second timeout and up to 3 attempts with exponential back-off (1 s, 2 s). One failing source never stops the others; failures are written to the ingest log.
2. **Skip incomplete items.** An item without a link, title or timestamp is dropped, because it could not be shown with a source and a time.
3. **Normalise the URL.** Tracking parameters (`utm_*`, `fbclid`, `gclid`, `ref`...) and fragments are stripped; host is lower-cased; trailing slash removed.
4. **Store only short excerpts** (≤300 characters, HTML removed) plus the link. Nothing behind a paywall is scraped.
5. **Dedupe.** Exact URL match first. Then a story joins an existing *dedupe group* if, within ±24 h, it has the same content hash or its title tokens have **Jaccard similarity > 0.8**. (Tokens: lower-case words of length >2 minus a small stop-word list.) The first story is the group's primary; the feed shows one row per group and lists the others as "also reported by".
6. **Match instruments** by alias table (`data/instruments.yaml`):
   - Alias in the title → confidence 0.9; only in the excerpt → 0.6; a sector phrase such as "banking stocks" → the sector index at 0.5.
   - Aliases of four characters or fewer (TCS, ITC, SBI, RIL, HUL) match **upper-case only**, to avoid matching ordinary words.
   - `match_type` is stored (`alias`; `ner` and `manual` are reserved for later).

## 2. Event tagging and clustering (`services/tagging.py`)

**Rules, not a classifier.** Each event type has a readable keyword list (e.g. `rate_decision`: RBI, repo rate, MPC, Fed, FOMC, rate cut, rate hike...). Keywords in capitals (RBI, GST, CPI) match case-sensitively so "fed up" is not the Fed.

**Compound rules.** `oil_spike` needs an oil term (Brent, crude, OPEC, oil prices) **and** a rise term (surge, spike, jump, soar, rally, lift...). `gold_move` needs "gold" and a movement word. So "crude oil stocks reviewed" or "gold medal" are not tagged.

**Confidence (transparent heuristic, not a probability):**

```
score      = 2 × (distinct keyword hits in the title) + 1 × (distinct hits only in the excerpt)
confidence = min(0.9, 0.35 + 0.15 × score)        # tags below 0.5 are discarded
```
The API exposes only a **band**: `high ≥ 0.8`, `medium ≥ 0.6`, otherwise `low`. The matched keywords are stored on the tag so any tag can be traced.

**Clustering into events.** For each tagged, *primary* (non-duplicate) article in time order: attach it to an existing event of the same type whose latest article is within **48 hours**, otherwise start a new event. An event is `ongoing` while its latest article is ≤48 h old, else `resolved`. The event title is the first report's headline and the summary is a factual count of articles and publishers; no text is generated that could make an unsourced claim.

## 3. Sentiment (`services/sentiment.py`)

FinBERT (`ProsusAI/finbert`) labels each article positive / negative / neutral. It is **optional** and **lazy-loaded**: if `transformers` is not installed or the model cannot be downloaded, sentiment is simply absent and shown as nothing. Results are cached per article in the database. Sentiment is shown as a small "tone" chip, labelled *context only*, and is never used to decide tags, events or impact. Install with `pip install ".[nlp]"`.

## 4. Impact map (`data/impact_rules.yaml`, `services/impact_map.py`)

A **curated table** of `(event type, market or sector) → direction` with a one-sentence `rationale` and a `source_url`. It is written by people and is not learned from data. Directions are `up`, `down` or `mixed`; `mixed` is used wherever the honest answer is "it depends".

Limitations to state out loud:
- **`source_url` values are institutional home pages** (RBI, EIA, IATA, World Gold Council, Union Budget site, ECI, NDMA) used as reference points. A curator should replace each with a specific explanatory page. The *rationale* text is the substantive claim; the link is where to read more.
- A direction is the *usual* economic link, not what happened in any given episode. The historical panel next to it shows how inconsistent real reactions can be.

**Proxies.** A "sector" in the map or history is represented by an index or a single large company (`data/targets.yaml`): Airlines → IndiGo, Oil producers → ONGC, Fuel retailers → BPCL, Banks → NIFTY Bank, and so on. A single company is an imperfect stand-in for its sector, and the label says "proxy".

## 5. Historical reaction lookup (`services/historical.py`)

For each `(event type, target, horizon ∈ {1, 5, 20} trading days)`:

1. **Episodes** are hand-curated, dated events in `data/episodes.yaml` (e.g. every Union Budget since July 2019, RBI repo-rate changes since 2019, selected oil shocks).
2. **Anchor (lookahead rule).** The anchor is the **first trading day strictly after the event's calendar date**.
   - Weekend/holiday events roll to the next trading day.
   - This is conservative: part of the reaction on the event day itself is excluded on purpose. A Budget read at 11 am does most of its moving that same day; that move is *not* in these numbers.
3. **Return** = `close[anchor + h] / close[anchor] − 1`.
4. An episode is **skipped** if price data does not cover the anchor or the full window. It is not estimated.
5. **Statistics:** `n_episodes`, median return, share of positive outcomes, min and max (the range of outcomes), and the dated list of episodes used.
6. **Too few:** if `n_episodes < 5`, only the count is stored and the UI says *"Too few past episodes to say anything useful"*.
7. Rows carry `method_version` (currently `v1`) and `computed_at`. They are fully rebuilt daily and on demand (`POST /admin/rebuild/historical`).

**Why the median, not the mean?** One extreme episode (e.g. March 2020) would otherwise dominate a handful of cases.

**What is guarded by tests** (`tests/unit/test_historical.py`):
- exact returns on a fixed synthetic series (hand-checkable numbers);
- the anchor is the next trading day, skipping weekends;
- *Lookahead guard 1:* changing prices **after** the end of the window does not change the result;
- *Lookahead guard 2:* changing prices **on or before** the event date does not change the result;
- fewer than 5 episodes → statistics withheld.

**Known biases (also shown in the UI note):**
- *Selection bias:* episodes were chosen because we already know they were notable. The `oil_spike` list is "times oil rose sharply", so the study describes the aftermath of spikes, not whether a spike can be anticipated.
- *Overlap:* some dates appear under several types (e.g. 24 Feb 2022 is both a war and an oil spike). Types are not independent.
- *Mixed situations:* `rate_decision` combines cuts and hikes, so its median blends opposite cases. `war` combines very different conflicts.
- *Small n:* even with 8 episodes, one outlier changes a lot.
- *Dates are editorial.* Check them before relying on them. They live in a plain YAML file for that reason.
- Some proxies have shorter histories (e.g. IndiGo listed in 2015), so their `n` can be lower.

## 6. Technical indicators (`services/indicators.py`)

Implemented by hand in pandas (no external TA library) and tested against known values.

| Indicator | Definition | Note |
|---|---|---|
| **SMA(N)** | mean of the last N closes (N = 50, 200) | lags the price by design |
| **RSI(14)** | Wilder smoothing, seeded with the simple average of the first 14 changes; `RSI = 100 − 100/(1+RS)` | all-up window → 100; flat → 50. Tested against the classic textbook series (first value ≈ 70.46). |
| **Volume vs average** | today's volume ÷ mean of the **previous** 20 days (today excluded) | excluding today stops a spike from raising its own baseline |
| **20-day volatility** | standard deviation of daily % returns over 20 days | describes bumpiness, not direction |

Each indicator ships with a plain-language `meaning`, its `limits`, a glossary link, and a neutral `reading` of the latest value. None of these texts contains buy/sell language, and a test scans API responses for advice phrases.

## 7. Risk calculator (`services/risk.py`)

```
risk_amount      = capital × max_loss_pct / 100
per_share_risk   = |entry_price − stop_loss_price|
max_shares       = floor(risk_amount / per_share_risk)
position_value   = max_shares × entry_price
position_pct     = position_value / capital × 100
```
- Computed with `Decimal` so values such as ₹1,000 ÷ ₹7 floor exactly (142, not 143).
- Shares are always **rounded down**, so risk never exceeds the budget.
- Warnings: position >25% of capital (exactly 25% is not flagged); position costing more than 100% of capital (a very tight stop makes the share count huge, and it could not be bought without borrowing); stop distance <0.5% of entry (exactly 0.5% is not flagged); no stop-loss; budget too small for one share.
- v1 supports long (buy) positions only: a stop at or above the entry is rejected.
- A stop-loss does not guarantee that loss: gaps can jump over it. The UI says so.

## 8. Paper trading (`services/paper.py`)

- Start with ₹5,00,000 (`DEFAULT_PAPER_CASH`).
- **Fill price** = last stored daily close, ± `PAPER_SLIPPAGE_PCT` (default 0). It is labelled as simulated, and the close's date is recorded on every trade.
- **Reason note** ≥ 10 characters is mandatory. This is a deliberate learning feature.
- **Max-loss rule** (when a stop-loss is given): `(fill − stop) × qty ≤ max_loss_pct × total account value`. Total value = cash + positions at last close.
- No shorting; no selling more than held; cannot spend more than cash.
- **P&L** = total value − starting cash, from the latest stored closes. The displayed `as_of` is the **oldest** price date among holdings, so the page never looks fresher than it is. Holdings with no price are listed and excluded.
- Average price is updated on buys; sells reduce quantity without changing the average.

## 9. Market data (`services/market_data.py`)

- Source: `yfinance`, an unofficial Yahoo Finance wrapper. Daily bars only. Described everywhere as "delayed by at least 15 minutes, unofficial, can be revised".
- First load per instrument fetches maximum history (needed for 200-day averages and old episodes); afterwards a 1-month window is re-fetched and upserted (recent bars can be revised).
- **On failure** the previous stored bars remain and the failing symbol is named in the ingest log (`/health` shows the last *successful* run). **Nothing is interpolated or invented.**
- Fundamentals (P/E, market cap, dividend yield, 52-week range) are best-effort snapshots with their own timestamp; any missing field is shown as "n/a".
- Everything is stored in UTC and shown in Asia/Kolkata.

## 10. What the app deliberately does not do

- It does not forecast prices, and shows no price targets or single "confidence %".
- It gives no personal recommendation, allocation or "buy/sell" wording.
- It has no real trading or broker integration, and no intraday data.
- It does not stand in for a SEBI-registered adviser.

## 11. If a v2 prediction model were ever added (not built)

Per the project spec it would be a clearly separate **research page** and would need: walk-forward validation; calibrated probabilities; baselines (always-up, previous-direction, moving-average rule); per-stock and per-period results rather than only the best case; and its full track record on display.
