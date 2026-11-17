"""Bounded historical replay over immutable snapshots of observed closed candles."""

import secrets
import time
from collections import OrderedDict
from dataclasses import dataclass
from threading import Lock
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .market import INTERVAL_MS, Candle, MarketRepository
from .market_api import candle_payload
from .market_query import Interval
from .security import require_session
from .structure import analyze

router = APIRouter(prefix="/api/v1/market/replay", dependencies=[Depends(require_session)])


class ReplayStart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    instrument: str = Field(pattern=r"^[a-zA-Z0-9_:@.+/-]+$", min_length=1, max_length=96)
    interval: Interval
    limit: int = Field(default=500, ge=1, le=500)
    start_ms: int | None = Field(default=None, ge=0, le=253402300799999)
    end_ms: int | None = Field(default=None, ge=1, le=253402300799999)

    anchor_open_ms: int | None = Field(default=None, ge=0, le=253402300799999)

    @model_validator(mode="after")
    def validate_range(self):
        if self.start_ms is not None and self.end_ms is not None and self.start_ms >= self.end_ms:
            raise ValueError("Replay range must be increasing")
        if self.anchor_open_ms is not None and (
            self.anchor_open_ms % INTERVAL_MS[self.interval] or self.start_ms is not None or self.end_ms is not None
        ):
            raise ValueError("An anchor must be aligned and independent of replay range bounds")
        return self


@dataclass(frozen=True, slots=True)
class Replay:
    instrument: str
    interval: Interval
    candles: tuple[Candle, ...]
    expires_at: float


class ReplayStore:
    def __init__(self, capacity: int = 8, ttl: float = 3600) -> None:
        self.sessions: OrderedDict[str, Replay] = OrderedDict()
        self.capacity = capacity
        self.ttl = ttl
        self.lock = Lock()

    def add(self, selection: ReplayStart, candles: list[Candle], step: int = 0) -> dict:
        identifier = secrets.token_urlsafe(24)
        replay = Replay(selection.instrument, selection.interval, tuple(candles), time.monotonic() + self.ttl)
        with self.lock:
            self.sessions[identifier] = replay
            if len(self.sessions) > self.capacity:
                self.sessions.popitem(last=False)
        return replay_frame(identifier, replay, step)

    def frame(self, identifier: str, step: int) -> dict:
        with self.lock:
            replay = self.sessions.get(identifier)
            if replay is None or replay.expires_at <= time.monotonic():
                self.sessions.pop(identifier, None)
                raise HTTPException(404, "not_found")

        return replay_frame(identifier, replay, step)


def replay_frame(identifier: str, replay: Replay, step: int) -> dict:
    if step > len(replay.candles):
        raise HTTPException(422, "invalid_request")
    # The ordinal is the tie-breaker when backfilled bars became observable together.
    prefix = replay.candles[:step]
    clock_ms = max((max(row.end_ms, row.observed_ms) for row in prefix), default=None)
    structure = analyze(prefix)
    return {
        **candle_payload(replay.instrument, replay.interval, prefix),
        "swings": structure["swings"],
        "candidates": structure["candidates"],
        "range_breaks": structure["range_breaks"],
        "chart_range": structure["chart_range"],
        "double_turns": structure["double_turns"],
        "channel_patterns": structure["channel_patterns"],
        "id": identifier,
        "clock_ms": clock_ms,
        "step": step,
        "total": len(replay.candles),
    }


@router.post("")
def start_replay(selection: ReplayStart, request: Request) -> dict:
    repository: MarketRepository = request.app.state.market_repository
    store: ReplayStore = request.app.state.replay_store
    anchor = selection.anchor_open_ms
    end_ms = selection.end_ms
    if anchor is not None:
        # Leave room for later steps while ensuring that the anchor remains within the query.
        end_ms = anchor + max(1, selection.limit // 2) * INTERVAL_MS[selection.interval]
    candles = repository.candles(
        selection.instrument, selection.interval, start_ms=selection.start_ms,
        end_ms=end_ms, limit=selection.limit, include_forming=False,
    )
    step = 0
    if anchor is not None:
        step = next((index for index, row in enumerate(candles, 1) if row.open_ms == anchor), 0)
        if not step:
            raise HTTPException(404, "not_found")
    return store.add(selection, candles, step)


@router.get("/{identifier}")
def read_replay(identifier: str, request: Request, step: Annotated[int, Query(ge=0, le=500)]) -> dict:
    store: ReplayStore = request.app.state.replay_store
    return store.frame(identifier, step)
