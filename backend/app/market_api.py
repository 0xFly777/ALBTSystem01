from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from .market import INTERVAL_MS, Candle, MarketRepository
from .market_query import InstrumentQuery, Interval
from .security import require_session
from .structure import analyze

router = APIRouter(prefix="/api/v1/market", dependencies=[Depends(require_session)])


@router.get("/status")
def market_status(request: Request) -> dict:
    collector = request.app.state.market_collector
    repository: MarketRepository = request.app.state.market_repository
    if collector is None:
        return {
            "source": "hyperliquid",
            "network": "testnet",
            "state": "disabled",
            "transport": None,
            "stream_state": "disabled",
            "error": None,
            "checked_at_ms": None,
            "instruments": [],
            "cached_instruments": repository.symbols(),
        }
    return {**collector.status(), "cached_instruments": repository.symbols()}


@router.get("/candles")
def candles(
    request: Request,
    instrument: InstrumentQuery,
    interval: Interval = "1m",
    start_ms: Annotated[int | None, Query(ge=0, le=253402300799999)] = None,
    end_ms: Annotated[int | None, Query(ge=1, le=253402300799999)] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
    include_forming: bool = True,
    include_structure: bool = False,
) -> dict:
    if start_ms is not None and end_ms is not None and start_ms >= end_ms:
        raise HTTPException(422, "invalid_request")

    repository: MarketRepository = request.app.state.market_repository
    rows = repository.candles(
        instrument,
        interval,
        start_ms=start_ms,
        end_ms=end_ms,
        limit=limit,
        include_forming=include_forming,
    )
    payload = candle_payload(instrument, interval, rows)
    if include_structure:
        structure = analyze(rows)
        payload.update({key: structure[key] for key in ("swings", "candidates", "range_breaks", "chart_range", "double_turns")})
    return payload


def candle_payload(instrument: str, interval: Interval, rows: Sequence[Candle]) -> dict:
    interval_ms = INTERVAL_MS[interval]
    gaps = [
        {"start_ms": before.end_ms, "end_ms": after.open_ms, "missing": (after.open_ms - before.end_ms) // interval_ms}
        for before, after in zip(rows, rows[1:])
        if before.end_ms < after.open_ms
    ]
    return {
        "source": "hyperliquid_testnet",
        "instrument": instrument,
        "interval": interval,
        "candles": [row.as_dict() for row in rows],
        "gaps": gaps,
    }
