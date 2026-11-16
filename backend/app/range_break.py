"""Close-based candidates against frozen, previously confirmed range bounds."""

from dataclasses import dataclass
from decimal import Decimal

from .candidate_context import candidate_context_score
from .market import Candle
from .signal_bar import signal_bar_quality

BREAKOUT_VERSION = "range-break-v1"
FAILURE_BARS = 3


@dataclass(slots=True)
class PendingBreak:
    event: dict
    bars_left: int = FAILURE_BARS


class RangeBreakCounter:
    def __init__(self) -> None:
        self.pending: PendingBreak | None = None

    def advance(self, previous: Candle, current: Candle, bounds: dict | None,
                swings: list[dict], available_ms: int, context: str) -> dict | None:
        close = Decimal(current.close)
        if self.pending is not None:
            pending = self.pending
            original = pending.event
            low, high = Decimal(original["low"]), Decimal(original["high"])
            if low <= close <= high:
                self.pending = None
                return {
                    **original, "kind": "failed_breakout", "open_ms": current.open_ms,
                    "close": current.close, "available_ms": available_ms,
                    "signal_bar_quality": signal_bar_quality(current, original["direction"] == "down"),
                    "context_score": candidate_context_score(
                        context, "range", original["direction"] == "down", current.close,
                        low=low, high=high, trigger=high if original["direction"] == "up" else low,
                    ),
                    "bars_since_break": FAILURE_BARS + 1 - pending.bars_left,
                }
            pending.bars_left -= 1
            if (pending.bars_left == 0
                    or (original["direction"] == "up" and close < low)
                    or (original["direction"] == "down" and close > high)):
                self.pending = None
            return None

        if bounds is None:
            return None
        low, high = Decimal(bounds["low"]), Decimal(bounds["high"])
        if not low <= Decimal(previous.close) <= high or low <= close <= high:
            return None
        event = {
            "kind": "breakout",
            "direction": "up" if close > high else "down",
            "status": "candidate",
            "rule_version": BREAKOUT_VERSION,
            "open_ms": current.open_ms,
            "available_ms": available_ms,
            "close": current.close,
            "signal_bar_quality": signal_bar_quality(current, close > high),
            "context_score": candidate_context_score(
                context, "range", close > high, current.close,
                low=low, high=high, trigger=high if close > high else low,
            ),
            "breakout_open_ms": current.open_ms,
            "breakout_close": current.close,
            "previous_close": previous.close,
            "low": bounds["low"],
            "high": bounds["high"],
            "bars_since_break": 0,
            "context_swings": [dict(row) for row in swings],
        }
        self.pending = PendingBreak(event)
        return event
