"""Rule-based lean. A transparent heuristic, NOT a trained model or a forecast."""
from .config import RSI_OVERBOUGHT, RSI_OVERSOLD


def compute_signal(price: float, sma20: float | None, rsi14: float | None) -> dict:
    """Two votes, each -1 / 0 / +1, added together.

    Vote 1 (RSI):   > 70 -> -1 (overbought), < 30 -> +1 (oversold), else 0
    Vote 2 (trend): price above 20-day average -> +1, below -> -1
    Total >= +1 positive, <= -1 negative, 0 neutral.
    """
    reasons, score = [], 0

    if rsi14 is None:
        reasons.append({"rule": "RSI", "vote": 0, "text": "Not enough history to compute RSI."})
    elif rsi14 > RSI_OVERBOUGHT:
        score -= 1
        reasons.append({"rule": "RSI", "vote": -1,
                        "text": f"RSI is {rsi14:.1f} (above {RSI_OVERBOUGHT}): overbought, so a pullback is more likely."})
    elif rsi14 < RSI_OVERSOLD:
        score += 1
        reasons.append({"rule": "RSI", "vote": 1,
                        "text": f"RSI is {rsi14:.1f} (below {RSI_OVERSOLD}): oversold, so a bounce is more likely."})
    else:
        reasons.append({"rule": "RSI", "vote": 0,
                        "text": f"RSI is {rsi14:.1f}, between {RSI_OVERSOLD} and {RSI_OVERBOUGHT}: no extreme."})

    if sma20 is None:
        reasons.append({"rule": "Trend", "vote": 0, "text": "Not enough history for the 20-day average."})
    elif price > sma20:
        score += 1
        reasons.append({"rule": "Trend", "vote": 1,
                        "text": f"Price {price:.2f} is above its 20-day average {sma20:.2f}: short-term uptrend."})
    elif price < sma20:
        score -= 1
        reasons.append({"rule": "Trend", "vote": -1,
                        "text": f"Price {price:.2f} is below its 20-day average {sma20:.2f}: short-term downtrend."})
    else:
        reasons.append({"rule": "Trend", "vote": 0, "text": "Price equals its 20-day average."})

    label = "positive" if score >= 1 else "negative" if score <= -1 else "neutral"
    return {
        "label": label,
        "score": score,
        "reasons": reasons,
        "method": "Rule-based heuristic (RSI + 20-day average). Not a trained model; not validated against past accuracy.",
    }
