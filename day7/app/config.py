"""Twelve-factor configuration loaded from environment variables with fail-early checks."""

import os
import secrets
from collections.abc import Mapping
from dataclasses import dataclass

DEV_ONLY_SECRET = "dev-only-secret-change-me-before-production"
MIN_PROD_SECRET_LEN = 32


@dataclass(frozen=True)
class Settings:
    """Immutable application settings for one PolicyDesk process."""

    env: str = "dev"
    secret_key: str = DEV_ONLY_SECRET
    database_path: str = "var/policydesk.db"
    llm_provider: str = "offline"
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    llm_api_url: str = ""
    embedding_provider: str = "offline"
    embedding_model: str = "gemini-embedding-2"
    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5
    monthly_token_budget: int = 2_000_000
    rate_limit_per_minute: int = 30
    login_limit_per_minute: int = 10
    session_minutes: int = 30
    max_question_chars: int = 500
    max_body_bytes: int = 64_000
    cache_ttl_seconds: int = 300
    metrics_token: str = ""
    offline_delay_ms: int = 0

    @property
    def is_prod(self) -> bool:
        return self.env.lower() in {"prod", "production"}


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Read settings from env (or os.environ) and fail fast on invalid config."""
    source = os.environ if env is None else env
    defaults = Settings()

    def text(name: str, default: str) -> str:
        return source.get(name, "").strip() or default

    def number(name: str, default: int) -> int:
        return int(text(name, str(default)))

    app_env = text("APP_ENV", defaults.env)
    secret_key = source.get("SECRET_KEY", "").strip()
    is_prod = app_env.lower() in {"prod", "production"}

    if is_prod and (len(secret_key) < MIN_PROD_SECRET_LEN or secret_key == DEV_ONLY_SECRET):
        raise RuntimeError(
            "SECRET_KEY must be set to at least 32 random characters in production."
        )
    if not secret_key:
        secret_key = secrets.token_urlsafe(48)

    llm_provider = text("LLM_PROVIDER", defaults.llm_provider).lower()
    llm_api_key = source.get("LLM_API_KEY", "").strip()
    llm_api_url = source.get("LLM_API_URL", "").strip()
    embedding_provider = text("EMBEDDING_PROVIDER", defaults.embedding_provider).lower()

    if llm_provider != "offline" and not llm_api_key:
        raise RuntimeError(f"LLM_API_KEY is required when LLM_PROVIDER={llm_provider}.")
    if llm_provider == "openai" and not llm_api_url:
        raise RuntimeError("LLM_API_URL is required when LLM_PROVIDER=openai.")
    if embedding_provider != "offline" and not llm_api_key:
        raise RuntimeError(
            f"LLM_API_KEY is required when EMBEDDING_PROVIDER={embedding_provider}."
        )

    return Settings(
        env=app_env,
        secret_key=secret_key,
        database_path=text("DATABASE_PATH", defaults.database_path),
        llm_provider=llm_provider,
        llm_api_key=llm_api_key,
        llm_model=text("LLM_MODEL", defaults.llm_model),
        llm_api_url=llm_api_url,
        embedding_provider=embedding_provider,
        embedding_model=text("EMBEDDING_MODEL", defaults.embedding_model),
        price_input_per_million=float(
            text("PRICE_INPUT_PER_MILLION", str(defaults.price_input_per_million))
        ),
        price_output_per_million=float(
            text("PRICE_OUTPUT_PER_MILLION", str(defaults.price_output_per_million))
        ),
        monthly_token_budget=number("MONTHLY_TOKEN_BUDGET", defaults.monthly_token_budget),
        rate_limit_per_minute=number("RATE_LIMIT_PER_MINUTE", defaults.rate_limit_per_minute),
        login_limit_per_minute=number(
            "LOGIN_LIMIT_PER_MINUTE", defaults.login_limit_per_minute
        ),
        session_minutes=number("SESSION_MINUTES", defaults.session_minutes),
        max_question_chars=number("MAX_QUESTION_CHARS", defaults.max_question_chars),
        max_body_bytes=number("MAX_BODY_BYTES", defaults.max_body_bytes),
        cache_ttl_seconds=number("CACHE_TTL_SECONDS", defaults.cache_ttl_seconds),
        metrics_token=source.get("METRICS_TOKEN", "").strip(),
        offline_delay_ms=number("OFFLINE_DELAY_MS", defaults.offline_delay_ms),
    )
