import asyncio
import json

import httpx2
import pytest

from backend.app import hyperliquid as hl
from backend.app.database import Database
from backend.app.market import MarketRepository


NOW = 1_800_000_000_001
BTC = hl.Instrument("perpetual", "BTC", "USDC", "BTC")
META = {"universe": [{"name": "SOL"}, {"name": "BTC"}, {"name": "ETH"}, {"name": "OTHER"}]}
SPOT = {
    "tokens": [
        {"index": 69, "name": "BTC"},
        {"index": 0, "name": "USDC"},
        {"index": 1242, "name": "UETH"},
        {"index": 1279, "name": "USOL"},
        {"index": 1280, "name": "FAKEETH"},
    ],
    "universe": [
        {"index": 50, "tokens": [69, 0]},
        {"index": 1137, "tokens": [1242, 0]},
        {"index": 1165, "tokens": [1279, 0]},
        {"index": 1166, "tokens": [1280, 0]},
        {"index": 1167, "tokens": [69, 1242]},
    ],
}


def row(coin, opened, close="2"):
    return {
        "t": opened, "T": opened + 59_999, "s": coin, "i": "1m",
        "o": "2", "h": "3", "l": "1", "c": close, "v": "0.00123", "n": 2,
    }


@pytest.fixture
def collector(tmp_path, monkeypatch):
    monkeypatch.setattr(hl, "epoch_ms", lambda: NOW)
    database = Database(tmp_path)
    database.initialize()
    return hl.MarketCollector(MarketRepository(database))


def test_metadata_uses_real_pair_index_and_token_names():
    instruments = hl.discover_instruments(META, SPOT)
    found = {item.symbol: item.exchange_symbol for item in instruments}
    assert found["HL:TESTNET:PERP:OTHER"] == "OTHER"
    assert found["HL:TESTNET:SPOT:UETH-USDC"] == "@1137"
    assert found["HL:TESTNET:SPOT:BTC-UETH"] == "@1167"
    assert len(found) == 9

def test_rest_paginates_bounded_history_and_reuses_overlap(collector):
    requests = []

    def handler(request):
        assert str(request.url) == hl.INFO_URL
        assert request.method == "POST"
        assert "authorization" not in request.headers
        payload = json.loads(request.content)
        if payload["type"] == "meta":
            return httpx2.Response(200, json=META)
        if payload["type"] == "spotMeta":
            return httpx2.Response(200, json=SPOT)
        assert payload["type"] == "candleSnapshot"
        req = payload["req"]
        assert req["interval"] == "1m"
        assert 0 <= req["endTime"] - req["startTime"] < hl.PAGE_MS
        requests.append(req)
        if req["coin"] != "BTC":
            return httpx2.Response(200, json=[])
        # The last open of a historical page is eligible for finalization.
        opened = req["endTime"] // hl.INTERVAL_MS * hl.INTERVAL_MS
        return httpx2.Response(200, json=[row("BTC", opened)])

    async def exercise():
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as client:
            api = hl.HyperliquidInfo(client)
            await collector.poll_once(api)
            assert requests == []
            assert len(collector.catalog_status()) == 9
            assert collector.select("chart-one", BTC.symbol) == "selected"
            assert collector.select("chart-two", BTC.symbol) == "selected"
            await collector.poll_once(api)
            assert len(requests) == 6
            assert {row["coin"] for row in requests} == {"BTC"}
            assert min(req["startTime"] for req in requests) == NOW - 1 - hl.LOOKBACK_MS + hl.INTERVAL_MS
            bars = collector.repository.candles(BTC.symbol, "1m", as_of_ms=NOW)
            assert len(bars) == 6
            assert all(bar.closed for bar in bars[:-1])
            assert not bars[-1].closed
            assert bars[-1].observed_ms == NOW
            await collector.poll_once(api)
            assert len(requests) == 7
            assert all(req["startTime"] == NOW - 1 - hl.OVERLAP_MS for req in requests[-1:])

    asyncio.run(exercise())
    status = collector.status()
    assert status["instruments"][0]["state"] == "healthy"


def test_rest_failure_backs_off_without_losing_healthy_feeds(collector):
    class API:
        async def instruments(self):
            return hl.discover_instruments(META, SPOT)

        async def candles(self, instrument, start, end):
            calls.append(instrument.exchange_symbol)
            if instrument == BTC:
                response = httpx2.Response(429, request=httpx2.Request("POST", hl.INFO_URL))
                response.raise_for_status()
            return [], NOW

    calls = []

    async def exercise():
        await collector.poll_once(API())
        assert collector.select("btc", BTC.symbol) == "selected"
        assert collector.select("eth", "HL:TESTNET:PERP:ETH") == "selected"
        await collector.poll_once(API())
        assert collector.feeds[0].retry_at_ms == NOW + 60_000
        await collector.poll_once(API())

    asyncio.run(exercise())
    assert calls.count("BTC") == 1
    assert calls.count("ETH") == 7
    statuses = collector.status()["instruments"]
    assert statuses[0]["error"] == "rate_limited"
    assert statuses[1]["state"] == "empty"


def test_websocket_reconnects_and_rest_recovers_overlap(collector, monkeypatch):
    feed = hl.Feed(BTC, through_ms=NOW)
    collector.feeds = (feed,)
    collector.feeds_ready.set()
    sent = []
    delays = []

    class Socket:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            pass

        async def send(self, raw):
            sent.append(json.loads(raw))

        async def recv(self):
            if len(sent) == 1:
                raise OSError("disconnected")
            return json.dumps(next(messages))

    subscription = {"type": "candle", "coin": "BTC", "interval": "1m"}
    messages = iter([
        {"channel": "subscriptionResponse", "data": {"method": "subscribe", "subscription": subscription}},
        {"channel": "candle", "data": row("BTC", NOW - 1)},
    ])

    def connection(url, **options):
        assert url == hl.STREAM_URL
        return Socket()

    monkeypatch.setattr(hl, "TestnetConnection", connection)
    store = collector._store_stream_message

    async def store_then_cancel(payload, feeds):
        await store(payload, feeds)
        raise asyncio.CancelledError

    async def sleep(seconds):
        delays.append(seconds)

    monkeypatch.setattr(collector, "_store_stream_message", store_then_cancel)
    monkeypatch.setattr(hl.asyncio, "sleep", sleep)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(collector._stream())
    assert sent == [{"method": "subscribe", "subscription": subscription}] * 2
    assert delays == [1]
    assert collector.status()["transport"] == "rest+websocket"
    bar, = collector.repository.candles(BTC.symbol, "1m", as_of_ms=NOW)
    assert bar.close == "2" and not bar.closed

    later = NOW + hl.INTERVAL_MS
    monkeypatch.setattr(hl, "epoch_ms", lambda: later)

    class REST:
        async def candles(self, instrument, start, end):
            assert start < bar.open_ms < end
            recovered = hl.parse_candle(row("BTC", bar.open_ms, close="3"), BTC, later, finalized_as_of=later)
            return [recovered], later

    asyncio.run(collector._poll_feed(REST(), feed))
    recovered, = collector.repository.candles(BTC.symbol, "1m", as_of_ms=later)
    assert recovered.close == "3" and recovered.closed


def test_delayed_rest_forming_does_not_revert_websocket_update(collector):
    feed = hl.Feed(BTC, through_ms=NOW)

    class API:
        async def candles(self, instrument, start, end):
            await collector._store_stream_message(row("BTC", NOW - 1, close="3"), {"BTC": feed})
            return [hl.parse_candle(row("BTC", NOW - 1), BTC, NOW + 1)], NOW + 1

    asyncio.run(collector._poll_feed(API(), feed))
    assert collector.repository.candles(BTC.symbol, "1m", as_of_ms=NOW + 1)[0].close == "3"

def test_leases_replace_release_and_expire_without_activating_catalog(collector, monkeypatch):
    collector.catalog = {item.symbol: item for item in hl.discover_instruments(META, SPOT)}
    assert collector.feeds == ()
    assert collector.select("a", "HL:TESTNET:PERP:NOPE") == "unknown"
    assert collector.select("a", BTC.symbol) == "selected"
    assert collector.select("b", BTC.symbol) == "selected"
    assert len(collector.feeds) == 1
    retired = collector.feeds[0]
    collector.release("b")
    assert retired.active
    assert collector.select("a", "HL:TESTNET:PERP:OTHER") == "selected"
    assert not retired.active and len(collector.feeds) == 1
    assert collector.feeds[0].instrument.exchange_symbol == "OTHER"
    monkeypatch.setattr(hl, "MAX_ACTIVE", 1)
    assert collector.select("c", BTC.symbol) == "limit"
    now = NOW + hl.LEASE_MS
    collector.expire(now)
    assert collector.feeds == ()


def test_snapshot_holds_source_symbol_even_for_public_purr_alias():
    spot = {
        "tokens": [{"index": 1, "name": "PURR"}, {"index": 0, "name": "USDC"}],
        "universe": [{"index": 0, "tokens": [1, 0]}],
    }
    purr, = hl.discover_instruments({"universe": []}, spot)
    assert purr.symbol == "HL:TESTNET:SPOT:PURR-USDC"
    assert purr.exchange_symbol == "PURR/USDC"
