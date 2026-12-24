# MarketMind API reference

Interactive docs (Swagger UI) are served by the running backend at <http://localhost:8000/docs>.

- **Base path:** `/api/v1` (plus `GET /health` at the root).
- **Format:** JSON. Datetimes are ISO-8601 in **UTC** with a `Z` suffix; the UI shows them in `Asia/Kolkata`. Plain dates are `YYYY-MM-DD`.
- **Errors:** always `{"error": {"code": "...", "message": "..."}}` with an appropriate HTTP status.
- **Freshness:** every data response has `as_of`. Market data responses also have `data_source`, `delay_minutes` (15) and a `delay_note`. Nothing is real-time.
- **Missing data:** when nothing is stored, responses say `"status": "unavailable"` (or `null` values). They never contain invented numbers.

## Error codes

| HTTP | `code` | Meaning |
|---|---|---|
| 401 | `unauthorized` | Missing/wrong `X-Admin-Token` on an admin route |
| 404 | `not_found` | Unknown symbol, article, event or account |
| 409 | `insufficient_cash`, `insufficient_shares`, `risk_limit_exceeded`, `no_price` | Paper-trade rule violations / no price stored |
| 422 | `validation_error` | Bad request shape or type |
| 422 | `invalid_input` | Risk calculator input rejected (e.g. stop above entry) |
| 422 | `reason_required`, `invalid_qty`, `invalid_side`, `invalid_stop` | Paper-trade input problems |
| 422 | `unsupported_interval`, `invalid_horizon`, `unknown_indicator`, `invalid_period` | Bad query parameter |

---

## Ops

### `GET /health`
Database status and the time of the last **successful** ingest per job.
```json
{"status": "ok", "database": "ok",
 "last_successful_ingest": {"prices": "2025-10-15T10:00:00Z", "news": null, "historical": null}}
```
Every response carries an `x-request-id` header (echoes the one you send, or generates one). Logs are structured JSON.

---

## Market

### `GET /market/overview`
Latest stored close and change vs the previous close for NIFTY, SENSEX, INDIAVIX, BRENT, GOLD, USDINR, plus repo-rate context.

```json
{
  "as_of": "2025-10-15T10:00:00Z", "data_source": "yfinance", "delay_minutes": 15,
  "delay_note": "Unofficial data source: ... not real-time exchange quotes. Daily closes only.",
  "items": [
    {"symbol": "NIFTY", "name": "NIFTY 50", "type": "index", "status": "ok",
     "value": 24500.1, "prev_value": 24410.0, "change_pct": 0.37,
     "value_date": "2025-10-15", "fetched_at": "2025-10-15T10:00:00Z"}
  ],
  "rate_context": {"label": "RBI repo rate", "status": "unavailable", "value_pct": null,
                   "note": "Not configured. Check rbi.org.in for the current rate."}
}
```
`status` is `"unavailable"` (with `null` numbers) for any instrument with no stored bars. `rate_context` is only populated if `REPO_RATE_PCT` is set in `.env`.

### `GET /market/instruments/{symbol}/prices?from=&to=&interval=1d`
Daily OHLCV. `from`/`to` are dates. Only `interval=1d` is supported (otherwise 422 `unsupported_interval`).
Returns `{"symbol", "interval", "status", "bars": [{"date","open","high","low","close","volume"}], ...meta}`.

### `GET /market/instruments/{symbol}/summary`
`last_close`, `as_of`, `change_1d_pct`, `change_5d_pct`, `change_20d_pct`, `typical_daily_move_pct` (standard deviation of the last 20 daily moves; a description of bumpiness, not a forecast), `bars_available`, plus `name` and `sector`.

---

## News

### `GET /news?limit=&since=&tag=&instrument=`
Newest first, **one row per story** (near-duplicates are collapsed; see `duplicates`/`also_reported_by`). `limit` max 100. `since` is an ISO datetime. `tag` is an event tag (`war`, `sanction`, `rate_decision`, `budget`, `election`, `disaster`, `policy`, `company`, `macro`, `oil_spike`, `gold_move`). `instrument` is a symbol.

```json
{"as_of": "...", "data_source": "NewsAPI / GDELT / RSS feeds", "count": 1, "items": [{
  "id": 7, "title": "Brent crude surges 5% as Middle East war fears grow",
  "excerpt": "Oil prices jumped ...", "publisher": "example.com",
  "url": "https://example.com/news/oil-surge?id=1", "published_at": "2025-10-15T08:30:00Z",
  "tags": [{"type": "oil_spike", "label": "Oil move", "confidence": "high", "matched": "Brent, crude, surges"}],
  "sentiment": null,
  "instruments": [{"symbol": "ONGC", "name": "Oil and Natural Gas Corporation", "match_type": "alias"}],
  "also_reported_by": ["example.com"],
  "duplicates": [{"publisher": "example.com", "url": "...", "published_at": "..."}],
  "why_it_matters": "Past 'Oil move' events are linked to: Brent crude oil price ▲ up; ... Open the event page to see why."
}]}
```
- `confidence` is a **band** (`low|medium|high`) describing keyword-match strength, never a precise percentage.
- `sentiment` is `null` unless the optional FinBERT model is installed.

### `GET /news/{article_id}`
Same item plus `sources` (every publisher that carried the story, with link and time) and `events` (events it supports).

---

## Events

### `GET /events?status=&type=&limit=`
`status`: `ongoing|resolved`. Returns `items[]` with `id, type, type_label, title, status, started_at, ended_at, article_count, publisher_count`.

### `GET /events/history?type=&horizon=`
Historical reactions for an event type. `horizon` is `1`, `5` or `20` trading days (omit for all). **Never returns a statistic without `n_episodes`.**

```json
{"event_type": "oil_spike", "status": "ok",
 "method": "Return from the close of the first trading day AFTER the event date ...",
 "limits": "Past reactions do not predict future moves.",
 "note": "Episodes were picked because oil rose sharply, so this study describes aftermath only.",
 "studies": [{
   "target": "airlines", "label": "Airlines (proxy - InterGlobe Aviation / IndiGo)", "horizon_days": 5,
   "n_episodes": 8, "too_few": false,
   "median_return_pct": -1.9, "pct_positive": 37.5, "min_return_pct": -7.4, "max_return_pct": 4.2,
   "episodes": [{"event_date": "2022-02-24", "start": "2022-02-25", "end": "2022-03-04",
                 "return_pct": -3.1, "label": "Russia invades Ukraine"}],
   "message": "Based on 8 past episodes. Past reactions do not predict future moves.",
   "method_version": "v1", "computed_at": "..."}]}
```
(Numbers above are illustrative of the shape only.) If `n_episodes < 5`: `too_few: true`, the statistics are `null`, and `message` reads *"Too few past episodes to say anything useful ..."*. If studies have not been computed yet, `status` is `"not_computed"` and `studies` is empty.

> Route order matters: `/events/history` is registered before `/events/{event_id}`.

### `GET /events/{event_id}`
`title`, `summary` (a factual count of articles/publishers, not generated claims), `status`, `timeline[]` (each article with `url`, `publisher`, `published_at`), `impact[]`, `priced_in_caveat`, `history` (same shape as `/events/history`, all horizons), `disclaimer`.

### `GET /events/{event_id}/impact`
The impact map: `edges[]` each with `target`, `label`, `direction` (`up|down|mixed`), `direction_label`, `rationale`, `source_url`; plus `priced_in_caveat`. If no curated rules exist for the event type, `edges` is empty and `note` says so.

---

## Stocks

### `GET /stocks/search?q=`
Matches name or symbol (case-insensitive substring), max 20.

### `GET /stocks/{symbol}`
The explainer payload: `summary`, `chart[]` (last ~260 closes), `news[]`, `events[]`, `indicators[]`, `fundamentals` (or `null`), `risk_notes[]`, `disclaimer`, plus market meta. `status` is `"unavailable"` if no prices are stored.

Each indicator: `{name, title, period, value, unit, meaning, limits, glossary_key, glossary_title, reading}`. `reading` is a neutral description such as *"RSI is 74, above 70, a zone often called 'overbought'. This describes recent price action only; it does not tell you what the price will do next."* It never says buy or sell.

Included: RSI(14), SMA(50), SMA(200), volume vs 20-day average, 20-day volatility.

### `GET /stocks/{symbol}/indicators?name=rsi&period=14`
`name`: `rsi | sma | volume | volatility`. `period` 2–400. Returns `series[{date,value}]` (last ~260 points), `meaning`, `limits`, `glossary_key`.

---

## Risk calculator

### `POST /risk/position-size`
Pure computation; nothing is stored.

```json
// request
{"capital": 500000, "max_loss_pct": 1, "entry_price": 100, "stop_loss_price": 95}
// response
{"risk_amount": 5000.0, "per_share_risk": 5.0, "max_shares": 1000,
 "position_value": 100000.0, "position_pct_of_capital": 20.0, "warnings": [],
 "formulas": {"risk_amount": "capital × max_loss_pct / 100", "...": "..."},
 "disclaimer": "Educational information only. ..."}
```
`stop_loss_price` is optional. If omitted, only `risk_amount` is computed and a warning explains that without a stop-loss the loss is not limited.

Warnings: position > 25% of capital; position costing more than 100% of capital (could not be bought without borrowing); stop closer than 0.5% of entry; risk budget too small for even one share.
Rejected (422 `invalid_input`): capital ≤ 0, max loss outside (0, 100], entry ≤ 0, stop ≤ 0, stop equal to entry, stop above entry (long positions only in v1).

---

## Paper trading

Simulated. Fills use the **last stored daily close** (plus optional `PAPER_SLIPPAGE_PCT`), never a live price. Positions are long-only: you cannot sell more than you hold.

| Endpoint | Purpose |
|---|---|
| `POST /paper/accounts` body `{name?, starting_cash?, max_loss_pct?}` | Create an account (defaults ₹5,00,000 and 1%). `201`. |
| `GET /paper/accounts/{id}` | `cash`, `positions[]`, `total_value`, `pnl`, `pnl_pct`, `as_of` (the oldest price date used), `unpriced_symbols[]`. |
| `POST /paper/accounts/{id}/trades` body `{symbol, side, qty, reason_note, stop_loss_price?}` | Place a trade. `201` returns `trade` and updated `account`. |
| `GET /paper/accounts/{id}/trades` | Journal, newest first, each with its `reason_note`. |

Trade rules (all enforced server-side):
1. `reason_note` must be at least **10 characters** (else 422 `reason_required`).
2. A buy cannot cost more than cash (409 `insufficient_cash`).
3. If `stop_loss_price` is given on a buy, it must be below the fill price, and `(fill − stop) × qty` must not exceed `max_loss_pct` of **total account value** (409 `risk_limit_exceeded`).
4. A sell cannot exceed shares held (409 `insufficient_shares`).
5. No stored price for the symbol: 409 `no_price`.

---

## Glossary

- `GET /glossary` → `{"items": [{key, title, plain_explanation, example, related_terms[]}]}` sorted by title.
- `GET /glossary/{key}` → one term (404 if unknown). Keys are snake_case, e.g. `stop_loss`, `pe_ratio`, `fii_dii`.

---

## Admin (internal)

Require header `X-Admin-Token: <ADMIN_TOKEN>`. Each returns `202 {"status": "started", "job": "..."}` and runs in the background; check `/health` for the outcome.

| Endpoint | Does |
|---|---|
| `POST /admin/ingest/news` | Fetch news, dedupe, tag, cluster events, score sentiment (if model available) |
| `POST /admin/ingest/prices` | Refresh daily prices and fundamentals |
| `POST /admin/rebuild/historical` | Recompute all `HistoricalStudy` rows from stored prices |

```bash
curl -X POST http://localhost:8000/api/v1/admin/ingest/prices -H "X-Admin-Token: change-me"
```

Change `ADMIN_TOKEN` from the default before deploying.
