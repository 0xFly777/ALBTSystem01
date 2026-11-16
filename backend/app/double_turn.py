"""Conservative double-top and double-bottom candidates over confirmed swings."""

from decimal import Decimal

from .candidate_context import candidate_context_score
from .market import Candle
from .signal_bar import signal_bar_quality

RULE_VERSION = "double-turn-v1"
MAX_DIFFERENCE = Decimal("0.003")
MIN_DEPTH = Decimal("0.005")
MAX_SPAN = 80
CONFIRMATION_BARS = 20


class DoubleTurnCounter:
    def __init__(self) -> None:
        self.patterns: list[dict] = []
        self.pending: list[tuple[int, dict]] = []

    def observe(self, index: int, row: Candle, available_ms: int) -> None:
        close = Decimal(row.close)
        active = []
        for detected_index, pattern in self.pending:
            top = pattern["kind"] == "double_top"
            neckline = Decimal(pattern["neckline"]["price"])
            invalidation = Decimal(pattern["invalidation_price"])
            confirms = close < neckline if top else close > neckline
            invalidates = close > invalidation if top else close < invalidation
            if confirms or invalidates or index - detected_index >= CONFIRMATION_BARS:
                pattern.update(
                    state="confirmed" if confirms else "invalidated" if invalidates else "expired",
                    outcome_open_ms=row.open_ms, outcome_close=row.close, outcome_available_ms=available_ms,
                )
            else:
                active.append((detected_index, pattern))
        self.pending = active

    def detect(self, index: int, swings: list[dict], interval_ms: int,
               current: Candle, available_ms: int, context: str) -> None:
        if len(swings) < 3:
            return
        first, neckline, second = swings[-3:]
        if first["kind"] != second["kind"] or first["kind"] == neckline["kind"]:
            return
        if second["open_ms"] - first["open_ms"] > MAX_SPAN * interval_ms:
            return
        left, neck, right = (Decimal(swing["price"]) for swing in (first, neckline, second))
        reference = min(left, right)
        top = second["kind"] == "high"
        depth = reference - neck if top else neck - max(left, right)
        if abs(left - right) > reference * MAX_DIFFERENCE or depth < reference * MIN_DEPTH:
            return

        # An already-breached neckline does not create a fresh waiting candidate.
        # Check this before registration so a close on this bar cannot backdate confirmation.
        invalidation = max(left, right) if top else min(left, right)
        close = Decimal(current.close)
        if not (neck <= close <= invalidation if top else invalidation <= close <= neck):
            return
        pattern = {
            "kind": "double_top" if top else "double_bottom",
            "state": "candidate",
            "rule_version": RULE_VERSION,
            "first": dict(first),
            "neckline": dict(neckline),
            "second": dict(second),
            "signal_bar_quality": signal_bar_quality(current, not top),
            "context_score": candidate_context_score(
                context, "reversal", not top, current.close,
                low=min(neck, invalidation), high=max(neck, invalidation), trigger=neck,
            ),
            "candidate_open_ms": current.open_ms,
            "candidate_available_ms": available_ms,
            "invalidation_price": str(invalidation),
            "outcome_open_ms": None,
            "outcome_close": None,
            "outcome_available_ms": None,
        }
        self.patterns.append(pattern)
        self.pending.append((index, pattern))
