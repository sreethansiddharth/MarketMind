# MarketMind explained: a guide for presenting it to anyone

This document is written so you can explain MarketMind to a friend, a teacher, a recruiter or an investor without any
technical or finance background. Each section is short enough to say out loud. Technical readers can follow the links
to [`api.md`](api.md), [`methodology.md`](methodology.md) and [`decisions.md`](decisions.md).

---

## 1. The 30-second pitch

> News moves markets, but beginners can't tell which news matters, why, or how much to trust a "hot tip".
> **MarketMind** reads the news, tags the events that move markets (war, oil, interest rates, the Budget, elections),
> and shows **which sectors and stocks they usually touch and why**, with every claim linked to its source.
> It then lets you **practise safely**: a risk calculator and a pretend-money portfolio.
> It teaches and shows evidence. It **never** tells you what to buy.

**One sentence:** *a learning tool that explains why markets move, shows the evidence and its limits, and lets you
practise without risking real money.*

---

## 2. The problem it solves

| Beginner's problem | What MarketMind does |
|---|---|
| "There's so much news. What actually matters for markets?" | Tags headlines by event type (war, RBI, Budget, oil...) and groups repeated stories into one event. |
| "Why would oil going up hurt an airline?" | An **impact map** shows each link (event → sector) with a plain-English reason and a source. |
| "Has this happened before? What then?" | A **historical panel** shows what sectors did after past similar events, always with the number of past cases. |
| "Is this indicator saying buy?" | Every indicator (RSI, moving averages...) is explained in plain language, **with its limits**. It never says buy or sell. |
| "How much should I put in one trade?" | A **risk calculator** turns your capital and the loss you can accept into a share count. |
| "I'm scared to try with real money." | **Paper trading** with pretend ₹5,00,000, and a journal that forces you to write why you traded. |

---

## 3. The six rules it will not break

These are the heart of the project. If someone asks "how is this different from a stock-tips app?", this is the answer.

1. **No personal advice.** It never says "buy X" or "invest ₹Y in Z". Every analysis page carries the disclaimer
   *"Educational information only. Not investment advice. Consult a SEBI-registered adviser before investing."*
2. **No false precision.** No "78% confident" or tight price targets. It shows ranges, scenarios and hit rates *with sample sizes*.
3. **Uncertainty is always visible.** Each signal shows the age of the data, how many past cases back it, and whether the news may already be "priced in".
4. **Sources for every claim.** Anything that comes from the news links to the article and shows its time.
5. **Beginner first.** Jargon (stop-loss, VIX, RSI...) has a hover/tap explanation and a glossary entry.
6. **Freshness is labelled.** Prices say "as of <time>, delayed by at least 15 minutes". It never pretends to be real-time.

Also: **when data is missing, it says so** ("Data unavailable right now") instead of guessing or filling gaps with
made-up numbers. This is tested.

---

## 4. A tour of the app (what you would click in a demo)

| Screen | What you see | The talking point |
|---|---|---|
| **Dashboard** `/` | NIFTY, SENSEX, India VIX, oil, gold, USD/INR with "as of" and arrows (▲/▼), top events, latest news. | "Every number has a unit and an age. Colour is never the only signal: there's always an arrow and a word." |
| **News** `/news` | Headlines with topic tags, a tone chip, related stocks, a "why this matters" line, and a source link. | "Tags come from simple keyword rules you can read. Sentiment is shown as context, not a verdict." |
| **Events** `/events` | Tracked events, plus "Explore past reactions" for oil spikes, wars, RBI changes, Budgets, elections. | "Seven near-identical stories about one oil spike are counted as one event, not seven signals." |
| **Event page** `/events/:id` | Timeline of reports, the **impact map**, the **historical panel**, the "priced in?" caveat, disclaimer. | "Each arrow in the map has a reason and a source. The history panel shows sample size and range." |
| **Stock page** `/stocks/SYMBOL` | Price chart with news dates, five indicators each explained, fundamentals, related events and news, risk notes. | "It describes what already happened. It says outright that none of this is a signal to buy or sell." |
| **Risk calculator** `/risk` | Capital, max loss %, entry, stop → shares, money at risk, % of capital, warnings. | "Pure maths with the formulas shown. Warns if the position is huge or the stop is too tight." |
| **Paper trading** `/paper` | Pretend account, positions, P&L, and a journal. A trade is rejected without a written reason. | "The reason note is deliberate: you learn by explaining your thinking." |
| **Learn** `/learn` | Searchable glossary (30 terms) and "What MarketMind can't tell you". | "The app lists its own limits on a dedicated page." |

---

## 5. How it works, end to end

```mermaid
flowchart LR
  subgraph Sources
    N1[RSS feeds<br/>ET, Moneycontrol, Reuters]
    N2[NewsAPI]
    N3[GDELT]
    P[Yahoo Finance<br/>via yfinance]
  end
  subgraph Backend [Backend - FastAPI + APScheduler]
    I[News ingest<br/>clean, dedupe, match stocks]
    T[Tagging rules<br/>war, oil, RBI, budget...]
    E[Event clustering]
    S[Sentiment<br/>FinBERT optional]
    M[Price ingest<br/>daily bars]
    H[Historical studies<br/>lookahead-safe]
    R[(Impact rules<br/>curated YAML)]
    DB[(SQLite / PostgreSQL)]
    API[/REST API /api/v1/]
  end
  subgraph Frontend [Frontend - React + Vite]
    UI[Dashboard, News, Events,<br/>Stocks, Risk, Paper, Learn]
  end
  N1 & N2 & N3 --> I --> T --> E --> DB
  I --> S --> DB
  P --> M --> DB
  M --> H --> DB
  R --> DB
  DB --> API --> UI
```

**In words**

1. **Every ~20 minutes** the server fetches headlines. It removes tracking junk from links, spots near-identical
   headlines from different publishers (so one story is counted once), and links stories to companies by name
   ("Reliance", "IndiGo", "SBI").
2. **Tagging:** each headline is checked against readable keyword lists. "Brent crude surges" + "missile" gives *oil move* and *war*.
   Each tag records which words triggered it, so any tag can be explained.
3. **Events:** headlines with the same tag within 48 hours become one **event**, marked *ongoing* while new reports keep arriving.
4. **Every ~15 minutes** daily prices are refreshed and stored, so the app keeps showing the last good value (with its age) if Yahoo is down.
5. **Daily** it recomputes the **historical studies**: for each past episode (e.g. the Budget on 1 Feb 2023), what did each
   sector do 1, 5 and 20 trading days later?
6. **The impact map** is not machine-learned. People wrote each cause-and-effect link, with a reason and a reference.
7. The **React app** reads the API and shows everything with its dates, sources and caveats.

---

## 6. The key ideas, in plain language

### "Lookahead bias": the trap we avoid
If you test "what happened after the Budget?" using the price from *before* the Budget was announced, you're using
information nobody could have acted on. Our rule: measure from the **close of the first trading day after** the event.
A test fails if any result changes when we tamper with data from the event day or after the measurement window.

### "Sample size": why we hide small numbers
"Airlines fell after 6 of 8 oil spikes" means something. "...after 2 of 3" does not. Every historical figure shows
*n*. If *n* is below 5, the app shows **"Too few past episodes to say anything useful"** and withholds the statistics.
(Election results deliberately show this: only three general elections are in range.)

### "Priced in": why a headline may not move prices
If everyone expects an RBI rate cut and it happens, prices may barely react. Every impact map carries this caveat.

### The risk calculator formula
```
money at risk   = capital × max loss % ÷ 100
risk per share  = entry price − stop-loss price
max shares      = floor(money at risk ÷ risk per share)      (rounded DOWN, never up)
```
Example: ₹5,00,000 × 1% = ₹5,000 at risk; buy at ₹100 with a stop at ₹95 → risk ₹5 per share → at most **1,000 shares**
(₹1,00,000, i.e. 20% of capital).

### RSI and moving averages, one breath each
- **RSI** (0–100): how one-sided recent trading has been. Above 70 = "rose a lot lately", below 30 = "fell a lot lately". In strong trends it stays extreme for weeks, so it is a description, not a signal.
- **Moving average**: the average closing price over the last 50 or 200 days. It smooths noise but lags behind the price.

---

## 7. Why these technology choices (for technical audiences)

| Choice | Reason in one line |
|---|---|
| **Python + FastAPI + Pydantic v2** | The data/finance ecosystem is Python; FastAPI gives typed validation and automatic docs at `/docs`. |
| **SQLAlchemy 2 + Alembic** | Start on SQLite, deploy on PostgreSQL with versioned migrations and no rewrite. |
| **APScheduler (in-process)** | Periodic jobs with zero extra infrastructure for v1. |
| **yfinance** | Free daily prices, honestly labelled unofficial and delayed. |
| **Keyword-rule tagging** | Readable, debuggable, testable; a classifier can be added later as a second opinion. |
| **FinBERT (optional, lazy)** | Finance-tuned tone labels; app works fully without it. |
| **React + Vite + TypeScript + Tailwind** | Fast development, typed API client, responsive UI. |
| **Recharts** | Lightweight charts with tooltips and no distracting animation. |
| **pytest / Vitest / Playwright** | Standard tooling; CI never touches the live network. |
| **Docker Compose** | One command (`docker compose up --build`) runs API, web and PostgreSQL. |

---

## 8. Tough questions, with honest answers

**"Does it predict the market?"** No. It explains and shows history. Predictive models are explicitly a possible v2, and
only with walk-forward testing and a published track record.

**"Can I make money with it?"** It is built for learning. It makes no return claims, and it shows its own limits on a dedicated page.

**"Where does the data come from, and is it live?"** Prices come from Yahoo Finance through `yfinance` (unofficial, delayed
by at least ~15 minutes, daily closes). News comes from RSS feeds, NewsAPI and GDELT. Nothing is real-time and the UI says so.

**"Is the AI making the decisions?"** The impact map and tags are human-written rules. The only AI model is the optional
sentiment labeller, shown as context.

**"What if a data source is down?"** That panel shows the last good value with its age, or "Data unavailable right now".
The rest of the app keeps working. Nothing is invented.

**"How do you know the maths is right?"** The risk calculator and historical returns were written test-first, checked against
hand-computed numbers on synthetic series, and RSI is checked against the textbook Wilder example (≈70.46).

**"Are the historical episodes cherry-picked?"** They are hand-curated dates, which is a selection bias. The app says so on
the page, shows every date used, and hides results when there are fewer than 5. See [`methodology.md`](methodology.md).

**"Is it secure / private?"** Secrets live in `.env`; admin endpoints need a token; CORS is limited to the frontend origin;
the only user data stored is paper-trading accounts. No bank or broker credentials are ever collected.

**"What does it cost to run?"** Free tiers only. A NewsAPI key is optional.

---

## 9. A five-minute demo script

1. **(30s) Frame it.** Show the dashboard. Point at "As of ... delayed by at least 15 minutes" and an arrow-plus-word change.
2. **(60s) News → event.** Open News, show tags and "why this matters". Click an event.
3. **(90s) Evidence.** On the event page: read one impact-map row (reason + source). Then the historical panel: point at *n*, the range, and "Past reactions do not predict future moves." Switch 1/5/20 days. Open "Show dates".
4. **(45s) A stock.** Open a stock page. Hover "RSI" for the definition, open "Why am I seeing this?", show the limits.
5. **(60s) Practise.** Risk calculator: ₹5,00,000, 1%, entry 100, stop 95 → 1,000 shares. Move the stop to 99.8 to trigger the "stop is very close" warning. Then try a paper trade with a 3-word reason and show it being refused.
6. **(15s) Close** on **Learn → What MarketMind can't tell you.**

> Tip for an offline demo: if live prices can't load, the dashboard honestly shows "Data unavailable right now". That is a feature worth showing.

---

## 10. Where the project stands against its own "definition of done"

| Requirement (CLAUDE.md §14) | Status | Where verified |
|---|---|---|
| Dashboard shows overview with "as of" labels | Done | `DataAge`, tests in `components.test.tsx`, `test_overview_*` |
| News feed with tagged articles and source links | Done | `test_news_ingest_dedupes_tags_and_links_sources` |
| ≥3 event types have impact maps with rationale and sources | Done (8 event types, 29 rules; 7 types have 3+ links) | `test_every_event_type_in_history_has_at_least_three_impact_maps` |
| Historical panel shows sample size, dates, range, limits | Done | `HistoricalPanel` tests, `test_history_never_returns_a_stat_without_n_episodes` |
| Stock page explains each indicator in plain language | Done | `test_stock_page_has_indicators_with_explanations_and_disclaimer` |
| Risk calculator matches §7.7 formulas, with tests | Done | `tests/unit/test_risk.py` (written first) |
| Paper trading requires reason notes, enforces 1% max-loss | Done | `test_paper_requires_reason_note`, `test_paper_enforces_one_percent_max_loss_when_stop_given` |
| Disclaimers on all analysis pages | Done | event, stock, risk, paper, events pages |
| No endpoint or screen gives buy/sell advice | Done | `test_no_endpoint_gives_personal_advice` |
| README, `api.md`, `methodology.md` complete | Done | this folder |

**Honest caveats about what was and was not verified.** The backend (79 tests), frontend (18 tests) and a Playwright smoke test
all pass, and the real server boots, migrates and seeds itself. But the build environment could not reach Yahoo Finance, news
sites, or Docker registries, so: live price ingestion, live news fetching, FinBERT sentiment, the PostgreSQL path and
`docker compose up --build` were **not exercised end to end**. Those code paths are written defensively and tested against
saved fixtures and fakes. Run them once on a normal connection before presenting live (see README → "First run checklist").

---

## 11. Glossary of project words

- **Event**: a cluster of articles about the same kind of happening within 48 hours.
- **Tag**: a label like *Interest rates* or *Oil move* assigned by keyword rules.
- **Impact rule**: one curated link such as *oil spike → airlines: down, because fuel is a big cost*.
- **Historical study**: precomputed reaction stats for (event type, sector, 1/5/20 days).
- **Proxy**: a market series standing in for a sector (e.g. IndiGo stands in for "airlines"). It is imperfect.
- **Paper trading**: practice trading with pretend money at real (delayed) prices.
