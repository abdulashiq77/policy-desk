"""Back-of-the-envelope capacity, concurrency, and unit-cost estimator (pure, no I/O)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Load:
    """Traffic, token, latency, cache, and pricing assumptions for one deployment."""

    users: int = 10000
    daily_active_share: float = 0.2
    questions_per_active_user: float = 5.0
    peak_hour_share: float = 0.15
    burst_factor: float = 5.0
    input_tokens: int = 3000
    output_tokens: int = 500
    model_seconds: float = 2.0
    cache_hit_share: float = 0.0
    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5


def estimate(load: Load) -> dict[str, float]:
    """Estimate daily volume, request rates, in-flight model calls, and model cost."""
    # Daily questions = total users * fraction active today * questions per active user.
    questions = load.users * load.daily_active_share * load.questions_per_active_user
    # Peak-hour per-second rate = daily questions * peak-hour share / 3,600 seconds per hour.
    peak = questions * load.peak_hour_share / 3600
    # Burst arrival rate = peak-hour rate multiplied by the short-spike burst factor.
    burst = peak * load.burst_factor
    # Only cache misses call the LLM: daily calls = daily questions * (1 - cache hit share).
    calls = questions * (1 - load.cache_hit_share)
    # Daily token totals = model calls per day * average tokens per call.
    input_tokens, output_tokens = calls * load.input_tokens, calls * load.output_tokens
    # Daily model cost = (input_tokens * input_rate + output_tokens * output_rate) / 1,000,000.
    cost_day = (
        input_tokens * load.price_input_per_million
        + output_tokens * load.price_output_per_million
    ) / 1_000_000
    return {
        "questions_per_day": questions,
        # Average per-second rate spreads daily questions over 86,400 seconds per day.
        "average_per_second": questions / 86_400,
        "peak_per_second": peak,
        "burst_per_second": burst,
        # Little's law: calls in progress = arrival rate (misses/sec) * model latency.
        "model_calls_in_flight": burst * (1 - load.cache_hit_share) * load.model_seconds,
        "input_tokens_per_day": input_tokens,
        "output_tokens_per_day": output_tokens,
        "model_cost_per_day": cost_day,
        # Monthly model cost scales the daily run rate by 30 days.
        "model_cost_per_month": cost_day * 30,
    }


def price_per_user(
    model_month: float, fixed_month: float, users: int, gross_margin: float
) -> dict[str, float]:
    """Compute monthly cost and target subscription price per user for a target margin."""
    if users <= 0:
        raise ValueError("users must be positive")
    if not 0 <= gross_margin < 1:
        raise ValueError("gross_margin must be in [0, 1)")
    # Total monthly cost split equally across all users: (variable model + fixed infra) / users.
    cost_per_user = (model_month + fixed_month) / users
    # Price needed to keep gross_margin = (price - cost) / price -> price = cost / (1 - margin).
    price = cost_per_user / (1 - gross_margin)
    return {"cost_per_user": cost_per_user, "price_per_user": price}
