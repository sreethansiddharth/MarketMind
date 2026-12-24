from pathlib import Path

from app.config import Settings

ENV_EXAMPLE = Path(__file__).resolve().parents[3] / ".env.example"


def test_shipped_env_example_loads():
    """Blank optional values in .env.example (e.g. REPO_RATE_PCT=) must not break startup."""
    s = Settings(_env_file=ENV_EXAMPLE)
    assert s.repo_rate_pct is None
    assert s.newsapi_key == ""
    assert s.max_loss_per_trade_pct == 1


def test_blank_env_var_uses_default(monkeypatch):
    monkeypatch.setenv("REPO_RATE_PCT", "")
    assert Settings(_env_file=None).repo_rate_pct is None


def test_repo_rate_can_be_set(monkeypatch):
    monkeypatch.setenv("REPO_RATE_PCT", "5.5")
    assert Settings(_env_file=None).repo_rate_pct == 5.5


def test_blank_repo_rate_is_none_even_if_env_ignore_empty_is_off():
    assert Settings(_env_file=None, repo_rate_pct="  ").repo_rate_pct is None  # type: ignore[arg-type]
