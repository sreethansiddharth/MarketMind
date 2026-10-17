"""Recent headlines: yfinance news first, a small hardcoded set if that fails."""
import logging

log = logging.getLogger("marketmind.news")

# Generic, evergreen placeholders (NOT real recent news). Shown only when the
# live fetch fails, and always labelled source="placeholder".
_PLACEHOLDERS = {
    "AAPL": ["Apple's product cycle and services growth remain key themes for investors",
             "Analysts debate iPhone demand and the pace of AI features rolling out",
             "Regulatory scrutiny of app store fees continues to draw attention"],
    "MSFT": ["Microsoft's cloud and AI business remains the main growth driver in focus",
             "Enterprise demand for AI assistants is a closely watched metric",
             "Capital spending on data centers is weighed against future returns"],
    "GOOGL": ["Alphabet balances search advertising strength with AI competition",
              "Cloud segment growth and margins are in focus for investors",
              "Antitrust cases remain a long-running overhang"],
    "AMZN": ["Amazon's AWS growth and retail margins drive the investment story",
             "Logistics efficiency and advertising revenue are key profit levers",
             "Heavy AI infrastructure spending is under investor review"],
    "TSLA": ["Tesla's vehicle deliveries and pricing pressure are watched closely",
             "Investors weigh autonomy and robotics ambitions against current sales",
             "Competition in electric vehicles continues to intensify"],
    "NVDA": ["NVIDIA's data-center chip demand is the core of the growth narrative",
             "Investors track supply, export rules, and competition from custom chips",
             "Valuation expectations remain high going into each earnings report"],
    "META": ["Meta's advertising revenue and AI investments are the main focus",
             "Spending on AI and the metaverse is weighed against profit growth",
             "Regulatory and privacy issues remain ongoing risks"],
    "JPM": ["JPMorgan's earnings are sensitive to interest rates and loan quality",
            "Investors watch investment banking activity and consumer credit trends",
            "Bank regulation and capital requirements remain a theme"],
}


def _parse_item(item: dict) -> dict | None:
    # yfinance has changed its news schema over time; handle both shapes.
    c = item.get("content") or item
    title = c.get("title")
    if not title:
        return None
    url = ((c.get("canonicalUrl") or {}).get("url")) or c.get("link") or c.get("url")
    publisher = ((c.get("provider") or {}).get("displayName")) or c.get("publisher")
    return {"title": title.strip(), "publisher": publisher, "url": url}


def fetch_news(ticker: str, limit: int = 5) -> dict:
    try:
        import yfinance as yf

        items = [h for h in (_parse_item(i) for i in (yf.Ticker(ticker).news or [])) if h]
        if items:
            return {"source": "yfinance", "headlines": items[:limit]}
        raise ValueError("no headlines returned")
    except Exception as exc:
        log.warning("news fetch failed for %s (%s); using placeholders", ticker, exc)
        titles = _PLACEHOLDERS.get(ticker, ["No headlines available"])
        return {"source": "placeholder",
                "headlines": [{"title": t, "publisher": None, "url": None} for t in titles]}
