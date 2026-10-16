# MarketMind Lite

Stock analysis with plain-English AI explanations. Built for a 48-hour hackathon.

**Educational project, not financial advice. Predictions are not guaranteed.**
The "lean" is a rule-based heuristic (RSI + 20-day average), not a trained model.

See **[DOCS.md](DOCS.md)** for how everything works, in plain language (also usable as talking points).

## Run it

```bash
cd backend
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-...        # optional: without it you get a template explanation
uvicorn app.main:app --port 8000
```

Open http://localhost:8000.

Optional: `MARKETMIND_MODEL` picks the Claude model (default `claude-haiku-5-5`).

## Try the API

```bash
curl localhost:8000/stock/AAPL?explain=false   # V1+V2: prices, SMA, RSI, signal
curl localhost:8000/stock/AAPL                 # V3: + news + explanation
curl localhost:8000/watchlist
```

## Tests

```bash
cd backend && python -m pytest -q
```

## Fallbacks (so the demo doesn't crash)

| Failure | Behaviour |
|---|---|
| Yahoo prices unreachable | Labelled sample data (`data_source: "sample"`) |
| News unreachable | Labelled generic placeholders |
| No API key / LLM error / bad reply | Template explanation (tagged in the UI) |
