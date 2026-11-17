"""Deterministic market structure over closed, observed candles."""

from collections.abc import Sequence
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request

from .channel_patterns import ChannelCounter
from .double_turn import DoubleTurnCounter
from .entry_count import PATTERN_VERSION, EntryCounter, EntryRule
from .market import Candle, MarketRepository
from .market_query import InstrumentQuery, Interval
from .range_break import RangeBreakCounter
from .security import require_session

router = APIRouter(prefix="/api/v1/structure", dependencies=[Depends(require_session)])
RULE_VERSION = "structure-v1"
WING = 2
SwingKind = Literal["high", "low"]


def classify(swings: list[dict]) -> tuple[str, str, dict | None]:
    highs = [Decimal(swing["price"]) for swing in swings if swing["kind"] == "high"]
    lows = [Decimal(swing["price"]) for swing in swings if swing["kind"] == "low"]
    if len(highs) < 2 or len(lows) < 2:
        return "insufficient", "need_swings", None

    previous_high, high = highs[-2:]
    previous_low, low = lows[-2:]
    if high > previous_high and low > previous_low:
        return "uptrend", "higher_highs_lows", None
    if high < previous_high and low < previous_low:
        return "downtrend", "lower_highs_lows", None
    if previous_low <= low < high <= previous_high:
        return "range", "contained_swings", {"low": str(previous_low), "high": str(previous_high)}
    return "unclear", "mixed_swings", None


def analyze(rows: Sequence[Candle], *, entry_rule: EntryRule = PATTERN_VERSION) -> dict:
    # A gap ends the preceding context. Never compare windows across missing bars.
    continuous: list[Candle] = []
    for row in rows:
        if not row.closed:
            continue
        if continuous and continuous[-1].end_ms != row.open_ms:
            continuous.clear()
        continuous.append(row)

    swings: list[dict] = []
    candidates: list[dict] = []
    evidence: dict[str, list[dict]] = {"high": [], "low": []}
    counter = EntryCounter(entry_rule)
    range_breaks: list[dict] = []
    breakout_counter = RangeBreakCounter()
    double_turn = DoubleTurnCounter()
    channel_patterns = ChannelCounter()
    available_ms = 0
    for right, current in enumerate(continuous):
        available_ms = max(available_ms, current.end_ms, current.observed_ms)
        double_turn.observe(right, current, available_ms)
        channel_patterns.observe(right, current, available_ms)
        context_swings = sorted(evidence["high"] + evidence["low"], key=lambda row: row["open_ms"])
        context, _, prior_bounds = classify(context_swings)
        if right:
            candidate = counter.advance(continuous[right - 1], current, context, context_swings, available_ms)
            if candidate is not None:
                candidates.append(candidate)
            breakout = breakout_counter.advance(continuous[right - 1], current, prior_bounds, context_swings, available_ms, context)
            if breakout is not None:
                range_breaks.append(breakout)

        # Confirm new pivots after processing this bar against the prior context.
        if right < WING * 2:
            continue
        window = continuous[right - WING * 2:right + 1]
        center = window[WING]
        neighbors = window[:WING] + window[WING + 1:]
        is_high = all(Decimal(center.high) > Decimal(row.high) for row in neighbors)
        is_low = all(Decimal(center.low) < Decimal(row.low) for row in neighbors)
        if is_high == is_low:
            # Equal extrema don't qualify. A double pivot has no reliable intrabar order.
            continue
        kind: SwingKind = "high" if is_high else "low"
        swing = {
            "kind": kind,
            "price": center.high if is_high else center.low,
            "open_ms": center.open_ms,
            "confirmed_ms": max(window[-1].end_ms, *(row.observed_ms for row in window)),
        }
        swings.append(swing)
        double_turn.detect(right, swings, current.end_ms - current.open_ms, current, available_ms, context)
        channel_patterns.detect(right, swings, current, available_ms, context)
        evidence[kind] = (evidence[kind] + [swing])[-2:]

    state, reason, bounds = classify(swings)
    chart_range = None
    if breakout_counter.pending is not None:
        source = breakout_counter.pending.event
        chart_range = {"low": source["low"], "high": source["high"], "kind": "break_reference"}
    elif bounds is not None:
        chart_range = {**bounds, "kind": "confirmed_range"}
    elif range_breaks:
        source = range_breaks[-1]
        chart_range = {"low": source["low"], "high": source["high"], "kind": "break_reference"}
    return {
        "rule_version": RULE_VERSION,
        "state": state,
        "reason": reason,
        "bounds": bounds,
        "window_start_ms": continuous[0].open_ms if continuous else None,
        "window_end_ms": continuous[-1].end_ms if continuous else None,
        "bar_count": len(continuous),
        "swings": swings,
        "candidates": candidates,
        "range_breaks": range_breaks,
        "chart_range": chart_range,
        "double_turns": double_turn.patterns,
        "channel_patterns": channel_patterns.patterns,
    }


@router.get("")
def market_structure(
    request: Request,
    instrument: InstrumentQuery,
    interval: Interval = "1m",
    as_of_ms: Annotated[int | None, Query(ge=0, le=253402300799999)] = None,
) -> dict:
    repository: MarketRepository = request.app.state.market_repository
    rows = repository.candles(
        instrument, interval, limit=500, include_forming=False, as_of_ms=as_of_ms,
    )
    return {"instrument": instrument, "interval": interval, **analyze(rows)}
