"""Test setup: in-memory SQLite, seeded instruments/rules, no network, no scheduler."""

import os

os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["ADMIN_TOKEN"] = "test-token"

from collections.abc import Iterator  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import models  # noqa: E402, F401
from app.db import Base, get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.services import market_data, seed  # noqa: E402


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    maker = sessionmaker(bind=engine, expire_on_commit=False)
    with maker() as s:
        seed.seed_all(s)
        yield s


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def synthetic_prices(days: int = 400, start: float = 100.0, seed_: int = 1) -> pd.DataFrame:
    """SYNTHETIC test data (random walk). Never shown to users; tests only."""
    rng = np.random.default_rng(seed_)
    idx = pd.bdate_range(end="2025-06-30", periods=days)
    close = start * np.exp(np.cumsum(rng.normal(0.0003, 0.01, days)))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "volume": rng.integers(1_000, 5_000, days).astype(float),
        },
        index=idx,
    )


@pytest.fixture
def with_prices(session: Session) -> Session:
    def fake(ticker: str, period: str) -> pd.DataFrame:
        return synthetic_prices(days=3100, seed_=sum(map(ord, ticker)) % 1000)

    market_data.refresh_prices(session, fetch=fake)
    return session
