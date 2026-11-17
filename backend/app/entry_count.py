"""Trend-pullback entry candidates based on already-confirmed structure."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from .candidate_context import candidate_context_score
from .market import Candle
from .signal_bar import signal_bar_quality

PATTERN_VERSION = "entry-count-v1"
STRICT_REARM_VERSION = "entry-count-strict-rearm-v1"
EntryRule = Literal["entry-count-v1", "entry-count-strict-rearm-v1"]
Direction = Literal["uptrend", "downtrend"]


@dataclass(slots=True)
class Pullback:
    start_ms: int
    impulse: Decimal
    support: Decimal
    attempts: int = 0
    rearmed_ms: int | None = None


class EntryCounter:
    def __init__(self, version: EntryRule = PATTERN_VERSION) -> None:
        self.version = version
        self.direction: Direction | None = None
        self.pullback: Pullback | None = None

    def advance(self, previous: Candle, current: Candle, context: str, swings: list[dict], available_ms: int) -> dict | None:
        if context not in ("uptrend", "downtrend"):
            self.direction = None
            self.pullback = None
            return None
        if self.direction != context:
            self.direction = context
            self.pullback = None

        bullish = context == "uptrend"
        old_top, old_bottom = self.extremes(previous, bullish)
        top, bottom = self.extremes(current, bullish)
        if self.pullback is None:
            if top < old_top and bottom < old_bottom:
                opposite = "low" if bullish else "high"
                price = next(Decimal(row["price"]) for row in reversed(swings) if row["kind"] == opposite)
                support = price if bullish else -price
                if bottom > support:
                    self.pullback = Pullback(current.open_ms, old_top, support)
            return None

        pullback = self.pullback
        if bottom <= pullback.support or top >= pullback.impulse or (top > old_top and bottom < old_bottom):
            self.pullback = None
            return None
        rearmed = top < old_top and (self.version == PATTERN_VERSION or bottom < old_bottom)
        if pullback.attempts == 1 and rearmed and pullback.rearmed_ms is None:
            pullback.rearmed_ms = current.open_ms
        if top <= old_top or pullback.attempts >= 2 or (pullback.attempts == 1 and pullback.rearmed_ms is None):
            return None

        low, high = (pullback.support, pullback.impulse) if bullish else (-pullback.impulse, -pullback.support)
        trigger = previous.high if bullish else previous.low
        pullback.attempts += 1
        return {
            "code": f"{'H' if bullish else 'L'}{pullback.attempts}",
            "status": "candidate",
            "rule_version": self.version,
            "context": context,
            "open_ms": current.open_ms,
            "available_ms": available_ms,
            "signal_bar_quality": signal_bar_quality(previous, bullish),
            "previous_open_ms": previous.open_ms,
            "trigger_price": trigger,
            "context_score": candidate_context_score(
                context, "continuation", bullish, current.close, low=low, high=high, trigger=trigger,
            ),
            "observed_price": current.high if bullish else current.low,
            "pullback_open_ms": pullback.start_ms,
            "rearm_open_ms": pullback.rearmed_ms,
            "context_swings": [dict(row) for row in swings],
        }

    @staticmethod
    def extremes(row: Candle, bullish: bool) -> tuple[Decimal, Decimal]:
        if bullish:
            return Decimal(row.high), Decimal(row.low)
        return -Decimal(row.low), -Decimal(row.high)
