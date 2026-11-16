"""Versioned wedge and flag candidates from confirmed, consecutive pivots."""

from decimal import Decimal
from fractions import Fraction

from .candidate_context import candidate_context_score
from .market import Candle
from .signal_bar import signal_bar_quality

RULE_VERSION = "channel-pattern-v1"
MAX_BARS = 100
WAIT_BARS = 20


def slope(rail: list[dict]) -> Fraction:
    first, last = rail
    return (Fraction(last["price"]) - Fraction(first["price"])) / (last["open_ms"] - first["open_ms"])


def projected(rail: list[dict], open_ms: int) -> Fraction:
    return Fraction(rail[0]["price"]) + slope(rail) * (open_ms - rail[0]["open_ms"])


def describe(swings: list[dict]) -> tuple[str, str, list[dict], list[dict]] | None:
    first, second, third, fourth, fifth = swings
    if any(left["kind"] == right["kind"] for left, right in zip(swings, swings[1:])):
        return None

    top = first["kind"] == "high"
    a, b, c, d, e = (Decimal(row["price"]) * (1 if top else -1) for row in swings)
    outer = [first, fifth]
    inner = [second, fourth]
    upper, lower = (outer, inner) if top else (inner, outer)
    # Three extensions in the same direction with a converging opposite rail.
    if a < c < e and b < d and slope(upper) < slope(lower):
        return ("rising_wedge", "down", upper, lower) if top else ("falling_wedge", "up", upper, lower)

    # A flag uses the first two pivots as the impulse and the next three as the correction.
    impulse = a - b
    depth = e - b
    if impulse < abs(b) * Decimal("0.005") or not impulse * Decimal("0.1") <= depth <= impulse * Decimal("0.6"):
        return None
    if not (c < e and b < d and b < c and d < e):
        return None
    outside, inside = [third, fifth], [second, fourth]
    upper, lower = (outside, inside) if top else (inside, outside)
    ratio = slope(upper) / slope(lower)
    if Decimal("0.5") <= ratio <= 2:
        return ("bear_flag", "down", upper, lower) if top else ("bull_flag", "up", upper, lower)
    return None


class ChannelCounter:
    def __init__(self) -> None:
        self.patterns: list[dict] = []
        self.pending: list[tuple[int, dict]] = []

    def observe(self, index: int, row: Candle, available_ms: int) -> None:
        close = Decimal(row.close)
        active = []
        for detected, pattern in self.pending:
            upper = projected(pattern["upper"], row.open_ms)
            lower = projected(pattern["lower"], row.open_ms)
            up = pattern["direction"] == "up"
            target, opposite = (upper, lower) if up else (lower, upper)
            if upper <= lower:
                state = "expired"
            elif (close > target if up else close < target):
                state = "confirmed"
            elif (close < opposite if up else close > opposite):
                state = "invalidated"
            elif index - detected >= WAIT_BARS:
                state = "expired"
            else:
                active.append((detected, pattern))
                continue
            line = opposite if state == "invalidated" else target
            line_value = Decimal(line.numerator) / Decimal(line.denominator)
            pattern.update(state=state, outcome_open_ms=row.open_ms, outcome_close=row.close,
                           outcome_line=str(line_value), outcome_available_ms=available_ms)
        self.pending = active

    def detect(self, index: int, swings: list[dict], current: Candle, available_ms: int, context: str) -> None:
        pivots = swings[-5:]
        if len(pivots) < 5 or pivots[-1]["open_ms"] - pivots[0]["open_ms"] > MAX_BARS * (current.end_ms - current.open_ms):
            return
        shape = describe(pivots)
        if shape is None:
            return
        kind, direction, upper, lower = shape
        start = max(upper[0]["open_ms"], lower[0]["open_ms"])
        upper_now = projected(upper, current.open_ms)
        lower_now = projected(lower, current.open_ms)
        if (projected(upper, start) <= projected(lower, start) or upper_now <= lower_now
                or not lower_now <= Decimal(current.close) <= upper_now):
            return
        pattern = {
            "signal_bar_quality": signal_bar_quality(current, direction == "up"),
            "context_score": candidate_context_score(
                context, "reversal" if kind.endswith("_wedge") else "continuation", direction == "up",
                current.close, low=lower_now, high=upper_now, trigger=upper_now if direction == "up" else lower_now,
            ),
            "kind": kind, "direction": direction, "state": "candidate", "rule_version": RULE_VERSION,
            "pivots": [dict(row) for row in pivots], "upper": [dict(row) for row in upper],
            "lower": [dict(row) for row in lower], "candidate_open_ms": current.open_ms,
            "candidate_available_ms": available_ms, "outcome_open_ms": None,
            "outcome_close": None, "outcome_line": None, "outcome_available_ms": None,
        }
        self.patterns.append(pattern)
        self.pending.append((index, pattern))
