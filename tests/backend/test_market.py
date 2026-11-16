from dataclasses import replace
from pathlib import Path

import pytest

from backend.app.database import Database
from backend.app.market import INTERVAL_MS, MINUTE_MS, Candle, MarketRepository


SYMBOL = "testnet:perp:BTC"
DAY = INTERVAL_MS["1d"]


def source(minute: int = 0, *, closed: bool = True) -> Candle:
    open_ms = DAY + minute * MINUTE_MS
    return Candle(
        symbol=SYMBOL,
        open_ms=open_ms,
        open="9",
        high="11",
        low="8",
        close="10",
        volume="0.1",
        observed_ms=open_ms + (MINUTE_MS if closed else 2_000),
        closed=closed,
    )


@pytest.fixture
def repository(tmp_path: Path) -> MarketRepository:
    database = Database(tmp_path)
    database.initialize()
    return MarketRepository(database)


def test_normalizes_decimal_strings_and_exclusive_end() -> None:
    candle = replace(source(), high="1.01e1", volume="1e-9")
    assert candle.as_dict() == {
        "symbol": SYMBOL,
        "interval": "1m",
        "open_ms": DAY,
        "end_ms": DAY + MINUTE_MS,
        "observed_ms": DAY + MINUTE_MS,
        "open": "9",
        "high": "10.1",
        "low": "8",
        "close": "10",
        "volume": "0.000000001",
        "closed": True,
    }


@pytest.mark.parametrize(
    "changes",
    [
        {"open_ms": DAY + 1},
        {"observed_ms": DAY + MINUTE_MS - 1},
        {"observed_ms": DAY - 1, "closed": False},
        {"open": "Infinity"},
        {"high": "9.5"},
        {"low": "10.5"},
        {"volume": "-0.001"},
        {"volume": 0.1},
    ],
)
def test_rejects_invalid_source_candles(changes: dict) -> None:
    with pytest.raises(ValueError):
        replace(source(), **changes)


def test_upsert_deduplicates_and_preserves_newer_closed_revisions(repository: MarketRepository) -> None:
    forming = source(closed=False)
    revised = replace(forming, volume="0.2", observed_ms=forming.observed_ms + 10)
    closed = source()
    correction = replace(closed, volume="0.3", observed_ms=closed.observed_ms + 10)
    assert repository.upsert([forming, forming, revised, forming]) == 2
    assert repository.candles(SYMBOL, "1m", as_of_ms=revised.observed_ms) == [revised]
    assert repository.candles(SYMBOL, "1m", as_of_ms=closed.observed_ms) == []
    assert repository.upsert([closed, correction, closed, correction]) == 2
    assert repository.upsert([replace(forming, observed_ms=correction.observed_ms + 10)]) == 0
    assert repository.candles(SYMBOL, "1m") == [correction]
    assert MarketRepository(repository.database).symbols() == [SYMBOL]


def test_upsert_rolls_back_batch_on_invalid_interval(repository: MarketRepository) -> None:
    aggregated = replace(source(closed=False), interval="5m")
    with pytest.raises(ValueError, match="one-minute"):
        repository.upsert([source(), aggregated])
    assert repository.symbols() == []


def test_repeat_observations_preserve_availability_and_reject_stale_revisions(repository: MarketRepository) -> None:
    candle = source()
    duplicate = replace(candle, volume="0.10", observed_ms=candle.observed_ms + 20)
    stale = replace(candle, volume="0.2", observed_ms=candle.observed_ms + 10)
    correction = replace(candle, volume="0.3", observed_ms=candle.observed_ms + 30)

    assert repository.upsert([candle, duplicate, stale]) == 1
    assert repository.candles(SYMBOL, "1m", as_of_ms=candle.observed_ms) == [candle]
    assert repository.upsert([correction]) == 1
    assert repository.candles(SYMBOL, "1m") == [correction]


def test_aggregates_exact_ohlcv_and_latest_observation(repository: MarketRepository) -> None:
    candles = [source(i) for i in range(5)]
    candles[0] = replace(candles[0], volume="123456789012345678901234567890.123", observed_ms=DAY + 6 * MINUTE_MS)
    candles[1] = replace(candles[1], high="100", volume="0.00000001")
    candles[2] = replace(candles[2], low="0.003", volume="0.00000002")
    candles[3] = replace(candles[3], volume="0.00000003")
    candles[4] = replace(candles[4], close="10.5", volume="0.00000004")
    repository.upsert(reversed(candles))
    other_symbol = replace(source(), symbol="testnet:perp:ETH")
    repository.upsert([other_symbol])

    assert repository.symbols() == [SYMBOL, other_symbol.symbol]
    assert repository.candles(SYMBOL, "5m", as_of_ms=DAY + 5 * MINUTE_MS) == []
    assert repository.candles(SYMBOL, "5m") == [Candle(
        symbol=SYMBOL,
        interval="5m",
        open_ms=DAY,
        open="9",
        high="100",
        low="0.003",
        close="10.5",
        volume="123456789012345678901234567890.1230001",
        observed_ms=DAY + 6 * MINUTE_MS,
        closed=True,
    )]


@pytest.mark.parametrize("interval", ["5m", "15m", "1h", "4h", "1d"])
def test_buckets_align_to_fixed_utc_intervals(repository: MarketRepository, interval: str) -> None:
    minutes_per_bucket = INTERVAL_MS[interval] // MINUTE_MS
    repository.upsert(source(i) for i in range(-1, minutes_per_bucket + 1))
    bars = repository.candles(SYMBOL, interval)
    assert len(bars) == 1
    assert bars[0].open_ms == DAY
    assert bars[0].end_ms == DAY + INTERVAL_MS[interval]
    assert bars[0].closed


def test_gaps_and_forming_candles(repository: MarketRepository) -> None:
    missing = 2
    repository.upsert(source(i) for i in range(13) if i != missing)
    repository.upsert([source(13, closed=False)])
    as_of = DAY + 13 * MINUTE_MS + 5_000
    bars = repository.candles(SYMBOL, "5m", as_of_ms=as_of)
    assert [(bar.open_ms, bar.closed, bar.volume) for bar in bars] == [
        (DAY + 5 * MINUTE_MS, True, "0.5"),
        (DAY + 10 * MINUTE_MS, False, "0.4"),
    ]
    assert repository.candles(SYMBOL, "5m", include_forming=False, as_of_ms=as_of) == bars[:1]
    assert repository.candles(SYMBOL, "5m", as_of_ms=DAY + 15 * MINUTE_MS) == bars[:1]
    assert repository.candles(SYMBOL, "5m", limit=1, as_of_ms=as_of) == bars[1:]
    assert repository.candles(SYMBOL, "5m", start_ms=DAY + 1, end_ms=DAY + 9 * MINUTE_MS) == bars[:1]
    assert repository.candles(SYMBOL, "5m", end_ms=DAY + 6 * MINUTE_MS) == bars[:1]

    repository.upsert([source(missing)])
    assert [bar.open_ms for bar in repository.candles(SYMBOL, "5m")] == [DAY, DAY + 5 * MINUTE_MS]


def test_forming_aggregation_requires_contiguous_prefix(repository: MarketRepository) -> None:
    repository.upsert([source(), source(2, closed=False)])
    assert repository.candles(SYMBOL, "5m", as_of_ms=DAY + 2 * MINUTE_MS + 2_000) == []
