"""Explainable setup context using only evidence available at detection."""

from decimal import Decimal
from fractions import Fraction
from typing import Literal

ContextFit = Literal["continuation", "reversal", "range"]
Price = str | Decimal | Fraction


def candidate_context_score(
    state: str,
    fit: ContextFit,
    bullish: bool,
    close: str,
    *,
    low: Price,
    high: Price,
    trigger: Price,
) -> dict:
    lower, upper, level, price = map(Fraction, (low, high, trigger, close))
    span = upper - lower
    position = (price - lower) / span
    distance = abs(price - level)
    outside = max(-position, position - 1, Fraction(0))
    expected = "range" if fit == "range" else "uptrend" if bullish == (fit == "continuation") else "downtrend"
    fit_points = 40 if state == expected else 20 if state == "range" else 0
    position_points = round(30 * max(0, 1 - outside))
    distance_points = round(30 * max(0, 1 - distance / span))

    def wire(value: Fraction) -> str:
        return str(Decimal(value.numerator) / Decimal(value.denominator))

    return {
        "rule_version": "candidate-context-v1",
        "state": state,
        "expected_state": expected,
        "score": fit_points + position_points + distance_points,
        "state_points": fit_points,
        "position_points": position_points,
        "distance_points": distance_points,
        "low": wire(lower),
        "high": wire(upper),
        "close": close,
        "trigger_price": wire(level),
        "distance": wire(distance),
        "position_percent": wire(round(position * 100, 1)),
    }
