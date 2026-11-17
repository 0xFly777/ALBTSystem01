"""Compare versioned second-entry rules on one frozen candle prefix."""

import hashlib
import json
from collections.abc import Iterable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .entry_count import PATTERN_VERSION, STRICT_REARM_VERSION, EntryRule
from .market import Candle
from .market_query import Interval
from .security import require_session
from .structure import analyze

router = APIRouter(prefix="/api/v1/research", dependencies=[Depends(require_session)])
Timestamp = Annotated[int, Field(strict=True, ge=0, le=253402300799999)]
PriceText = Annotated[str, Field(max_length=80, pattern=r"^[0-9]+(?:\.[0-9]+)?$")]


class FrozenBar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    symbol: str | None = None
    interval: Interval | None = None
    open_ms: Timestamp
    end_ms: Timestamp
    observed_ms: Timestamp
    open: PriceText
    high: PriceText
    low: PriceText
    close: PriceText
    volume: PriceText
    closed: bool = Field(strict=True)


class FrozenEntrySample(BaseModel):
    model_config = ConfigDict(extra="forbid")
    instrument: str = Field(min_length=1, max_length=96, pattern=r"^[a-zA-Z0-9_:@.+/-]+$")
    interval: Interval
    clock_ms: Timestamp
    candles: list[FrozenBar] = Field(min_length=1, max_length=500)


def split_segments(rows: Iterable[Candle]) -> list[list[Candle]]:
    segments: list[list[Candle]] = []
    for row in rows:
        if not segments or row.open_ms != segments[-1][-1].end_ms:
            segments.append([])
        segments[-1].append(row)
    return segments


def frozen_segments(selection: FrozenEntrySample) -> list[list[Candle]]:
    rows: list[Candle] = []
    previous: Candle | None = None
    latest_observed = 0
    for raw in selection.candles:
        if not raw.closed:
            raise ValueError("Frozen candles must be closed")
        if ((raw.symbol is not None and raw.symbol != selection.instrument)
                or (raw.interval is not None and raw.interval != selection.interval)):
            raise ValueError("Mismatched candle source")
        row = Candle(selection.instrument, raw.open_ms, raw.open, raw.high, raw.low, raw.close,
                     raw.volume, raw.observed_ms, True, selection.interval)
        if row.end_ms != raw.end_ms or (previous is not None and row.open_ms < previous.end_ms):
            raise ValueError("Invalid frozen candle sequence")
        rows.append(row)
        previous = row
        latest_observed = max(latest_observed, row.observed_ms)
    if latest_observed != selection.clock_ms:
        raise ValueError("Invalid frozen observation clock")
    return split_segments(rows)


def second_entries(segments: list[list[Candle]], version: EntryRule) -> dict[tuple[int, str], dict]:
    return {
        (row["open_ms"], row["code"]): row
        for segment in segments
        for row in analyze(segment, entry_rule=version)["candidates"]
        if row["code"] in ("H2", "L2")
    }


def frozen_metadata(selection: FrozenEntrySample, segments: list[list[Candle]]) -> dict:
    candles = [row.as_dict() for segment in segments for row in segment]
    frozen = {
        "instrument": selection.instrument, "interval": selection.interval,
        "clock_ms": selection.clock_ms, "candles": candles,
    }
    canonical = json.dumps(frozen, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return {
        "input_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "input_encoding": "normalized-candles-json-v1",
        "sample": {
            "instrument": selection.instrument, "interval": selection.interval, "clock_ms": selection.clock_ms,
            "window_start_ms": candles[0]["open_ms"], "window_end_ms": candles[-1]["end_ms"],
            "bar_count": len(candles), "continuous_segment_count": len(segments),
        },
    }

@router.post("/entry-rule-comparison")
def compare_entries(selection: FrozenEntrySample) -> dict:
    try:
        segments = frozen_segments(selection)
    except ValueError as exc:
        raise HTTPException(422, "invalid_request") from exc

    baseline = second_entries(segments, PATTERN_VERSION)
    variant = second_entries(segments, STRICT_REARM_VERSION)
    additions = [variant[key] for key in sorted(variant.keys() - baseline.keys())]
    removals = [baseline[key] for key in sorted(baseline.keys() - variant.keys())]
    changed = []
    unchanged = 0
    for key in sorted(baseline.keys() & variant.keys()):
        before, after = baseline[key], variant[key]
        fields = sorted(field for field in before.keys() | after.keys()
                        if field != "rule_version" and before.get(field) != after.get(field))
        if fields:
            changed.append({"fields": fields, "baseline": before, "variant": after})
        else:
            unchanged += 1

    return {
        "schema_version": "research-entry-rule-comparison-v1",
        "pattern": "trend_pullback_second_entry",
        **frozen_metadata(selection, segments),
        "identity_fields": ["open_ms", "code"],
        "baseline": {"rule_version": PATTERN_VERSION, "candidate_count": len(baseline)},
        "variant": {"rule_version": STRICT_REARM_VERSION, "candidate_count": len(variant)},
        "added": additions, "removed": removals, "changed": changed, "unchanged_count": unchanged,
    }
