"""Settings. Everything configurable comes from the environment / .env, never from code."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)

    app_env: str = "dev"
    database_url: str = "sqlite:///./marketmind.db"
    newsapi_key: str = ""
    admin_token: str = "change-me"
    cors_origins: str = "http://localhost:5173"
    news_poll_minutes: int = 20
    price_poll_minutes: int = 15
    max_loss_per_trade_pct: float = 1.0
    default_paper_cash: float = 500000
    paper_slippage_pct: float = 0.0
    finbert_model: str = "ProsusAI/finbert"
    # Turn off in tests / one-off scripts so no background threads start.
    enable_scheduler: bool = True
    # Optional curated context shown on the dashboard. Left unset = shown as "unavailable".
    repo_rate_pct: float | None = None
    repo_rate_as_of: str = ""
    news_rss_feeds: list[str] = Field(
        default_factory=lambda: [
            "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
            "https://www.moneycontrol.com/rss/latestnews.xml",
            "https://feeds.reuters.com/reuters/businessNews",
        ]
    )

    @field_validator("repo_rate_pct", mode="before")
    @classmethod
    def _blank_is_unset(cls, v: object) -> object:
        # A blank `REPO_RATE_PCT=` line in .env means "not set", on any pydantic-settings version.
        return None if isinstance(v, str) and not v.strip() else v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
