from __future__ import annotations

import time
from collections.abc import Iterable
from contextlib import closing
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation, localcontext
from itertools import groupby, islice
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .database import Database


MINUTE_MS = 60_000
INTERVAL_MS = {
    "1m": MINUTE_MS,
    "5m": 5 * MINUTE_MS,
    "15m": 15 * MINUTE_MS,
    "1h": 60 * MINUTE_MS,
    "4h": 240 * MINUTE_MS,
    "1d": 1_440 * MINUTE_MS,
}
MARKET_MIGRATION = (
    """CREATE TABLE market_candles (
        symbol TEXT NOT NULL,
        open_ms INTEGER NOT NULL,
        open TEXT NOT NULL,
        high TEXT NOT NULL,
        low TEXT NOT NULL,
        close TEXT NOT NULL,
        volume TEXT NOT NULL,
        observed_ms INTEGER NOT NULL,
        seen_ms INTEGER NOT NULL,
        closed INTEGER NOT NULL CHECK (closed IN (0, 1)),
        PRIMARY KEY (symbol, open_ms)
    ) WITHOUT ROWID""",
)


def _decimal(value: str | int | Decimal) -> Decimal:
    if not isinstance(value, (str, int, Decimal)) or isinstance(value, bool):
        raise ValueError("Candle values must use exact decimals")
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Invalid candle decimal") from exc
    if not amount.is_finite():
        raise ValueError("Candle values must be finite")
    # Bound the size of the plain decimal representation of untrusted input.
    if abs(amount.as_tuple().exponent) > 1_000:
        raise ValueError("Candle decimal is outside the supported range")
    return amount


def _valid_timestamp(value: int) -> bool:
    return type(value) is int and 0 <= value < 1 << 63


def _decimal_string(value: Decimal) -> str:
    if value.is_zero():
        return "0"
    plain = format(value, "f")
    return plain.rstrip("0").rstrip(".") if "." in plain else plain


@dataclass(frozen=True, slots=True)
class Candle:
    symbol: str
    open_ms: int
    open: str
    high: str
    low: str
    close: str
    volume: str
    observed_ms: int
    closed: bool
    interval: str = "1m"

    def __post_init__(self) -> None:
        if not isinstance(self.symbol, str) or not self.symbol.strip():
            raise ValueError("A candle instrument ID is required")
        if self.interval not in INTERVAL_MS:
            raise ValueError("Unsupported candle interval")
        if not _valid_timestamp(self.open_ms) or self.open_ms % INTERVAL_MS[self.interval]:
            raise ValueError("Candle open must align to a UTC interval")
        if not _valid_timestamp(self.observed_ms) or self.observed_ms < self.open_ms:
            raise ValueError("Invalid candle observation time")
        if type(self.closed) is not bool or (self.closed and self.observed_ms < self.end_ms):
            raise ValueError("A candle cannot close before its interval ends")

        opening, high, low, close, volume = values = tuple(
            _decimal(getattr(self, field)) for field in ("open", "high", "low", "close", "volume")
        )
        if low <= 0 or not low <= min(opening, close) <= max(opening, close) <= high or volume < 0:
            raise ValueError("Invalid candle price or volume range")
        for field, value in zip(("open", "high", "low", "close", "volume"), values, strict=True):
            object.__setattr__(self, field, _decimal_string(value))

    @property
    def end_ms(self) -> int:
        return self.open_ms + INTERVAL_MS[self.interval]

    def as_dict(self) -> dict[str, str | int | bool]:
        return {**asdict(self), "end_ms": self.end_ms}


def _sum_volumes(values: list[Decimal]) -> Decimal:
    # Allow the full span of the input digits plus carry so addition is exact.
    with localcontext() as context:
        unit_exponent = min(value.as_tuple().exponent for value in values)
        significant_exponent = max(value.adjusted() for value in values)
        context.prec = significant_exponent - unit_exponent + 1 + len(str(len(values)))
        return sum(values, Decimal(0))


def _aggregate(minutes: list[Candle], interval: str, as_of_ms: int) -> Candle | None:
    duration_ms = INTERVAL_MS[interval]
    first, last = minutes[0], minutes[-1]
    if first.open_ms % duration_ms or last.end_ms - first.open_ms != len(minutes) * MINUTE_MS:
        return None
    if any(not minute.closed for minute in minutes[:-1]):
        return None

    end_ms = first.open_ms + duration_ms
    closed = last.closed and last.end_ms == end_ms
    if not closed and as_of_ms >= end_ms:
        return None

    return Candle(
        symbol=first.symbol,
        open_ms=first.open_ms,
        open=first.open,
        high=str(max(Decimal(minute.high) for minute in minutes)),
        low=str(min(Decimal(minute.low) for minute in minutes)),
        close=last.close,
        volume=str(_sum_volumes([Decimal(minute.volume) for minute in minutes])),
        observed_ms=max(minute.observed_ms for minute in minutes),
        closed=closed,
        interval=interval,
    )


class MarketRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def symbols(self) -> list[str]:
        with closing(self.database._connect()) as connection:
            rows = connection.execute("SELECT DISTINCT symbol FROM market_candles ORDER BY symbol")
            return [row[0] for row in rows]

    def upsert(self, candles: Iterable[Candle]) -> int:
        """Store revisions atomically and count changed candle values."""
        changed = 0
        with closing(self.database._connect()) as connection, connection:
            for candle in candles:
                if candle.interval != "1m":
                    raise ValueError("Only one-minute source candles can be stored")
                stored = connection.execute(
                    """INSERT INTO market_candles (
                        symbol, open_ms, open, high, low, close, volume, observed_ms, seen_ms, closed
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(symbol, open_ms) DO UPDATE SET
                        open = excluded.open, high = excluded.high, low = excluded.low,
                        close = excluded.close, volume = excluded.volume, seen_ms = excluded.seen_ms,
                        closed = excluded.closed,
                        observed_ms = CASE WHEN
                            (open, high, low, close, volume, closed) <>
                            (excluded.open, excluded.high, excluded.low, excluded.close, excluded.volume, excluded.closed)
                        THEN excluded.observed_ms ELSE observed_ms END
                    WHERE excluded.closed >= market_candles.closed AND (
                        excluded.seen_ms > market_candles.seen_ms OR (
                            excluded.seen_ms = market_candles.seen_ms AND excluded.closed > market_candles.closed
                        )
                    )
                    RETURNING observed_ms""",
                    (
                        candle.symbol, candle.open_ms, candle.open, candle.high, candle.low,
                        candle.close, candle.volume, candle.observed_ms, candle.observed_ms, int(candle.closed),
                    ),
                ).fetchone()
                if stored is not None and stored[0] == candle.observed_ms:
                    changed += 1
        return changed

    def candles(
        self,
        symbol: str,
        interval: str,
        *,
        start_ms: int | None = None,
        end_ms: int | None = None,
        limit: int = 500,
        include_forming: bool = True,
        as_of_ms: int | None = None,
    ) -> list[Candle]:
        """Return the newest available candles in chronological order, bounded by opening time."""
        if interval not in INTERVAL_MS:
            raise ValueError("Unsupported candle interval")
        if type(limit) is not int or limit < 1:
            raise ValueError("Candle limit must be positive")
        as_of_ms = time.time_ns() // 1_000_000 if as_of_ms is None else as_of_ms
        if any(value is not None and not _valid_timestamp(value) for value in (start_ms, end_ms, as_of_ms)):
            raise ValueError("Invalid candle query timestamp")
        if start_ms is not None and end_ms is not None and start_ms >= end_ms:
            raise ValueError("Candle range must be increasing")

        duration_ms = INTERVAL_MS[interval]
        clauses = ["symbol = ?", "observed_ms <= ?"]
        parameters: list[str | int] = [symbol, as_of_ms]
        for boundary, operator in ((start_ms, ">="), (end_ms, "<")):
            if boundary is not None:
                # Opening-time bounds may include the full final bucket.
                aligned = boundary + (-boundary % duration_ms)
                if aligned < 1 << 63:
                    clauses.append(f"open_ms {operator} ?")
                    parameters.append(aligned)
                elif operator == ">=":
                    return []

        with closing(self.database._connect()) as connection:
            rows = connection.execute(
                f"""SELECT symbol, open_ms, open, high, low, close, volume, observed_ms, closed
                FROM market_candles WHERE {' AND '.join(clauses)} ORDER BY open_ms DESC""",
                parameters,
            )
            minutes = (
                Candle(*row[:-1], closed=bool(row[-1]))
                for row in rows
            )
            if interval == "1m":
                bars = (minute for minute in minutes if minute.closed or as_of_ms < minute.end_ms)
            else:
                buckets = groupby(minutes, key=lambda candle: candle.open_ms // duration_ms)
                bars = (_aggregate(list(reversed(list(bucket))), interval, as_of_ms) for _, bucket in buckets)
            available = (bar for bar in bars if bar is not None and (include_forming or bar.closed))
            return list(reversed(list(islice(available, limit))))
