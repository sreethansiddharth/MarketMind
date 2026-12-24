"""FinBERT sentiment (CLAUDE.md 7.3). Context only, never a verdict.

The model is optional and lazy-loaded. If `transformers` is not installed or the model
cannot be downloaded, sentiment is simply absent ("unavailable") and nothing else breaks.
"""

import logging
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Article, Sentiment

log = logging.getLogger("marketmind.sentiment")
_LABELS = {"positive": "pos", "negative": "neg", "neutral": "neu"}
_pipeline: Any = None
_failed = False


@dataclass(frozen=True)
class SentimentResult:
    label: str  # pos | neg | neu
    score: float


def _get_pipeline(model_name: str) -> Any:
    global _pipeline, _failed
    if _pipeline is not None or _failed:
        return _pipeline
    try:
        from transformers import pipeline

        _pipeline = pipeline("text-classification", model=model_name)
    except Exception as exc:  # not installed, offline, out of memory...
        _failed = True
        log.warning("FinBERT unavailable (%s); sentiment will be shown as unavailable", exc)
    return _pipeline


def classify(texts: list[str], model_name: str) -> list[SentimentResult | None]:
    pipe = _get_pipeline(model_name)
    if pipe is None:
        return [None for _ in texts]
    out: list[SentimentResult | None] = []
    for raw in pipe([t[:512] for t in texts]):
        label = _LABELS.get(str(raw["label"]).lower())
        out.append(SentimentResult(label, float(raw["score"])) if label else None)
    return out


def score_pending(session: Session, model_name: str, limit: int = 50) -> int:
    """Score articles that have no sentiment yet (results are cached in the DB)."""
    todo = session.scalars(
        select(Article)
        .outerjoin(Sentiment, Sentiment.article_id == Article.id)
        .where(Sentiment.article_id.is_(None))
        .order_by(Article.published_at.desc())
        .limit(limit)
    ).all()
    if not todo:
        return 0
    results = classify([f"{a.title}. {a.body_excerpt}" for a in todo], model_name)
    n = 0
    for art, res in zip(todo, results, strict=True):
        if res is not None:
            session.add(
                Sentiment(article_id=art.id, model=model_name, label=res.label, score=res.score)
            )
            n += 1
    session.commit()
    return n
