"""Deterministic market structure over closed, observed candles."""

from collections.abc import Sequence
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request

from .market import Candle, MarketRepository
from .market_query import InstrumentQuery, Interval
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


def analyze(rows: Sequence[Candle]) -> dict:
    # A gap ends the preceding context. Never compare windows across missing bars.
    continuous: list[Candle] = []
    for row in rows:
        if not row.closed:
            continue
        if continuous and continuous[-1].end_ms != row.open_ms:
            continuous.clear()
        continuous.append(row)

    swings: list[dict] = []
    for index in range(WING, len(continuous) - WING):
        window = continuous[index - WING:index + WING + 1]
        center = window[WING]
        neighbors = window[:WING] + window[WING + 1:]
        is_high = all(Decimal(center.high) > Decimal(row.high) for row in neighbors)
        is_low = all(Decimal(center.low) < Decimal(row.low) for row in neighbors)
        if is_high == is_low:
            # Equal extrema don't qualify. A double pivot has no reliable intrabar order.
            continue
        kind: SwingKind = "high" if is_high else "low"
        swings.append({
            "kind": kind,
            "price": center.high if is_high else center.low,
            "open_ms": center.open_ms,
            "confirmed_ms": max(window[-1].end_ms, *(row.observed_ms for row in window)),
        })

    state, reason, bounds = classify(swings)
    return {
        "rule_version": RULE_VERSION,
        "state": state,
        "reason": reason,
        "bounds": bounds,
        "window_start_ms": continuous[0].open_ms if continuous else None,
        "window_end_ms": continuous[-1].end_ms if continuous else None,
        "bar_count": len(continuous),
        "swings": swings,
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
