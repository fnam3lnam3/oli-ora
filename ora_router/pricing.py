"""USD prices per million tokens and the cost formula.

Anthropic first-party list prices as of 2026-11. Override or extend any entry in the
config file under ``[prices."<upstream model id>"]``; verify against the provider's
pricing page before relying on the ledger for billing decisions.
"""

from __future__ import annotations

from dataclasses import dataclass

CACHE_WRITE_5M = 1.25  # multiplier on the input price
CACHE_WRITE_1H = 2.0


@dataclass(frozen=True)
class Price:
    input: float
    output: float
    cache_read: float


DEFAULT_PRICES: dict[str, Price] = {
    "claude-fable-5-2": Price(8.0, 40.0, 0.20),
    "claude-opus-5-5": Price(4.0, 20.0, 0.20),
    "claude-opus-5": Price(5.0, 25.0, 0.50),
    "claude-opus-4-8": Price(5.0, 25.0, 0.50),
    "claude-opus-4-7": Price(5.0, 25.0, 0.50),
    "claude-opus-4-6": Price(5.0, 25.0, 0.50),
    "claude-sonnet-5-5": Price(2.0, 10.0, 0.10),
    "claude-sonnet-5": Price(2.0, 10.0, 0.20),
    "claude-sonnet-4-6": Price(3.0, 15.0, 0.30),
    "claude-haiku-5-5": Price(0.10, 0.50, 0.01),
    "claude-haiku-4-5": Price(1.0, 5.0, 0.10),
}

FREE = Price(0.0, 0.0, 0.0)


def cost_usd(
    price: Price,
    *,
    uncached_input: int,
    cache_read: int,
    cache_write_5m: int,
    cache_write_1h: int,
    output: int,
) -> float:
    total = (
        uncached_input * price.input
        + cache_read * price.cache_read
        + cache_write_5m * price.input * CACHE_WRITE_5M
        + cache_write_1h * price.input * CACHE_WRITE_1H
        + output * price.output
    )
    return total / 1_000_000
