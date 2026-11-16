"""Public Hyperliquid Testnet market data."""

import asyncio
import json
import re
import sqlite3
import time
from dataclasses import dataclass, field

import httpx2
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from .market import MINUTE_MS, Candle, MarketRepository

INFO_URL = "https://api.hyperliquid-testnet.xyz/info"
STREAM_URL = "wss://api.hyperliquid-testnet.xyz/ws"
INTERVAL_MS = MINUTE_MS
LOOKBACK_MS = 48 * 60 * INTERVAL_MS
PAGE_MS = 480 * INTERVAL_MS
OVERLAP_MS = 3 * INTERVAL_MS
STALE_MS = 4 * INTERVAL_MS
POLL_SECONDS = 30
MAX_ACTIVE = 6
MAX_CLIENTS = 32
LEASE_MS = 45_000
REQUEST_SPACING = 1.65
CODE = re.compile(r"[A-Za-z0-9_.+]{1,24}")
PREFERRED = ("BTC", "ETH", "SOL")

def epoch_ms() -> int:
    return time.time_ns() // 1_000_000


@dataclass(frozen=True)
class Instrument:
    market: str
    base: str
    quote: str
    exchange_symbol: str

    @property
    def symbol(self) -> str:
        if self.market == "perpetual":
            return f"HL:TESTNET:PERP:{self.base}"
        return f"HL:TESTNET:SPOT:{self.base}-{self.quote}"


def discover_instruments(meta: dict, spot_meta: dict) -> list[Instrument]:
    result = [
        Instrument("perpetual", name, "USDC", name)
        for row in meta["universe"]
        if isinstance(name := row.get("name"), str) and CODE.fullmatch(name) and not row.get("isDelisted")
    ]
    tokens = {row["index"]: row["name"] for row in spot_meta["tokens"]}
    pairs: dict[str, Instrument] = {}
    # Keep an existing pair's stable symbol ID and prefer canonical venue rows.
    for row in sorted(spot_meta["universe"], key=lambda pair: (not pair.get("isCanonical"), pair["index"])):
        legs = row.get("tokens", [])
        if len(legs) != 2:
            continue
        base, quote = (tokens.get(index, "") for index in legs)
        if not all(isinstance(name, str) and CODE.fullmatch(name) for name in (base, quote)):
            continue
        index = row["index"]
        coin = "PURR/USDC" if (base, quote) == ("PURR", "USDC") else f"@{index}"
        instrument = Instrument("spot", base, quote, coin)
        pairs.setdefault(instrument.symbol, instrument)
    result.extend(pairs.values())
    return sorted(result, key=lambda row: (row.market, row.base not in PREFERRED, row.base, row.quote))

def parse_candle(row: dict, instrument: Instrument, observed_ms: int, *, finalized_as_of: int = 0) -> Candle:
    opened = row["t"]
    if (
        type(opened) is not int
        or opened < 0
        or opened > observed_ms
        or opened % INTERVAL_MS
        or row["T"] != opened + INTERVAL_MS - 1
        or row["s"] != instrument.exchange_symbol
        or row["i"] != "1m"
    ):
        raise ValueError("Unexpected candle symbol, interval, or timestamp")
    return Candle(
        symbol=instrument.symbol,
        open_ms=opened,
        open=row["o"],
        high=row["h"],
        low=row["l"],
        close=row["c"],
        volume=row["v"],
        observed_ms=observed_ms,
        closed=finalized_as_of >= opened + INTERVAL_MS,
    )


class HyperliquidInfo:
    def __init__(self, client: httpx2.AsyncClient, *, pace: bool = False) -> None:
        self.client = client
        self.pace = pace
        self.next_request = 0.0
        self.request_lock = asyncio.Lock()

    async def _info(self, payload: dict):
        if self.pace:
            async with self.request_lock:
                delay = self.next_request - time.monotonic()
                if delay > 0:
                    await asyncio.sleep(delay)
                self.next_request = time.monotonic() + REQUEST_SPACING
        async with asyncio.timeout(12):
            response = await self.client.post(INFO_URL, json=payload, follow_redirects=False)
            response.raise_for_status()
            return response.json()

    async def instruments(self) -> list[Instrument]:
        meta = await self._info({"type": "meta"})
        spot_meta = await self._info({"type": "spotMeta"})
        return discover_instruments(meta, spot_meta)

    async def candles(self, instrument: Instrument, start: int, end: int) -> tuple[list[Candle], int]:
        requested_ms = epoch_ms()
        rows = await self._info({
            "type": "candleSnapshot",
            "req": {"coin": instrument.exchange_symbol, "interval": "1m", "startTime": start, "endTime": end},
        })
        if not isinstance(rows, list) or len(rows) > 500:
            raise ValueError("Unexpected candle snapshot")
        observed_ms = epoch_ms()
        finalized_as_of = min(requested_ms, end + 1)
        candles = [parse_candle(row, instrument, observed_ms, finalized_as_of=finalized_as_of) for row in rows]
        if any(not start <= row.open_ms <= end for row in candles):
            raise ValueError("Candle falls outside requested range")
        return candles, observed_ms


@dataclass
class Feed:
    instrument: Instrument
    latest_open_ms: int | None = None
    last_success_ms: int | None = None
    through_ms: int | None = None
    error: str | None = None
    retry_at_ms: int = 0
    failures: int = 0
    active: bool = True
    write_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    stream_updates: dict[int, int] = field(default_factory=dict)

    def received(self, candles: list[Candle], observed_ms: int) -> None:
        if candles:
            latest = max(candle.open_ms for candle in candles)
            if self.latest_open_ms is None or latest > self.latest_open_ms:
                self.latest_open_ms = latest
        self.last_success_ms = max(self.last_success_ms or 0, observed_ms)

    def status(self, now: int) -> dict:
        state = "starting"
        if self.error:
            state = "degraded"
        elif self.last_success_ms is not None:
            if now - self.last_success_ms > STALE_MS:
                state = "stale"
            elif self.latest_open_ms is None:
                state = "empty"
            elif now - self.latest_open_ms > STALE_MS:
                state = "stale"
            else:
                state = "healthy"
        return {
            "symbol": self.instrument.symbol,
            "market": self.instrument.market,
            "base": self.instrument.base,
            "quote": self.instrument.quote,
            "exchange_symbol": self.instrument.exchange_symbol,
            "state": state,
            "latest_open_ms": self.latest_open_ms,
            "last_success_ms": self.last_success_ms,
            "error": self.error,
        }


REQUEST_ERRORS = (httpx2.HTTPError, OSError, ValueError, KeyError, TypeError, AttributeError)


def error_code(error: Exception) -> str:
    if isinstance(error, sqlite3.Error):
        return "storage_error"
    if isinstance(error, httpx2.HTTPStatusError) and error.response.status_code == 429:
        return "rate_limited"
    if isinstance(error, (httpx2.HTTPError, OSError)):
        return "request_failed"
    return "invalid_response"


class TestnetConnection(connect):
    def process_redirect(self, exc: Exception) -> Exception:
        # Match the fixed endpoint policy of the REST adapter.
        return exc


class MarketCollector:
    def __init__(self, repository: MarketRepository) -> None:
        self.repository = repository
        self.feeds: tuple[Feed, ...] = ()
        self.checked_at_ms: int | None = None
        self.discovery_error: str | None = None
        self.next_discovery_ms = 0
        self.stream_state = "starting"
        self.feeds_ready = asyncio.Event()
        self.poll_wakeup = asyncio.Event()
        self.catalog: dict[str, Instrument] = {}
        self.leases: dict[str, tuple[str, int]] = {}

    def catalog_status(self) -> list[dict]:
        now = epoch_ms()
        current = {feed.instrument.symbol: feed.status(now) for feed in self.feeds}
        return [
            current.get(symbol) or {
                "symbol": symbol, "market": item.market, "base": item.base, "quote": item.quote,
                "exchange_symbol": item.exchange_symbol, "state": "available", "last_success_ms": None,
            }
            for symbol, item in self.catalog.items()
        ]

    def select(self, client: str, symbol: str) -> str:
        now = epoch_ms()
        self.expire(now)
        if symbol not in self.catalog:
            return "unknown" if self.catalog else "unavailable"
        accepted = {entry[0] for key, entry in self.leases.items() if key != client}
        if (client not in self.leases and len(self.leases) >= MAX_CLIENTS) or (
            symbol not in accepted and len(accepted) >= MAX_ACTIVE
        ):
            return "limit"
        self.leases[client] = (symbol, now + LEASE_MS)
        self.update_feeds()
        return "selected"

    def release(self, client: str) -> None:
        self.leases.pop(client, None)
        self.update_feeds()

    def expire(self, now: int) -> None:
        self.leases = {client: entry for client, entry in self.leases.items() if entry[1] > now}
        self.update_feeds()

    def update_feeds(self) -> None:
        existing = {feed.instrument: feed for feed in self.feeds}
        watched = sorted({symbol for symbol, _ in self.leases.values()})
        active = tuple(existing.get(item) or Feed(item) for symbol in watched if (item := self.catalog.get(symbol)))
        if active == self.feeds:
            return
        for feed in self.feeds:
            if feed not in active:
                feed.active = False
        self.feeds = active
        if active:
            self.feeds_ready.set()
        else:
            self.feeds_ready.clear()
        self.poll_wakeup.set()

    def status(self, *, enabled: bool = True) -> dict:
        now = epoch_ms()
        instruments = [feed.status(now) for feed in self.feeds] if enabled else []
        states = {instrument["state"] for instrument in instruments}
        if not enabled:
            state = "disabled"
        elif self.discovery_error or states & {"degraded", "empty"}:
            state = "degraded"
        elif "stale" in states:
            state = "stale"
        elif not instruments and self.catalog:
            state = "idle"
        elif states == {"healthy"}:
            state = "healthy"
        else:
            state = "starting"
        return {
            "source": "hyperliquid",
            "network": "testnet",
            "state": state,
            "transport": "rest+websocket" if enabled and self.stream_state == "streaming" else "rest",
            "stream_state": self.stream_state if enabled else "disabled",
            "checked_at_ms": self.checked_at_ms,
            "error": self.discovery_error,
            "instruments": instruments,
        }

    async def poll_once(self, api: HyperliquidInfo) -> None:
        now = epoch_ms()
        self.checked_at_ms = now
        self.expire(now)
        if now >= self.next_discovery_ms:
            try:
                discovered = await api.instruments()
            except REQUEST_ERRORS as error:
                self.discovery_error = error_code(error)
                self.next_discovery_ms = now + 60_000
            else:
                self.catalog = {item.symbol: item for item in discovered}
                self.discovery_error = None if self.catalog else "missing_instruments"
                self.next_discovery_ms = now + (900_000 if self.catalog else 60_000)
                self.update_feeds()
        await asyncio.gather(*(self._poll_feed(api, feed) for feed in self.feeds if now >= feed.retry_at_ms))
        if self.feeds:
            self.feeds_ready.set()

    async def _poll_feed(self, api: HyperliquidInfo, feed: Feed) -> None:
        until = epoch_ms()
        floor = max(0, until // INTERVAL_MS * INTERVAL_MS - LOOKBACK_MS + INTERVAL_MS)
        try:
            cursor = feed.through_ms
            if cursor is None:
                cached = await asyncio.to_thread(self.repository.candles, feed.instrument.symbol, "1m", limit=1, include_forming=False)
                if cached:
                    feed.latest_open_ms = max(feed.latest_open_ms or 0, cached[0].open_ms)
                    cursor = cached[0].open_ms
            start = floor if cursor is None else min(max(floor, cursor - OVERLAP_MS), until)
            start = start // INTERVAL_MS * INTERVAL_MS
            while start <= until and feed.active:
                end = min(until, start + PAGE_MS - 1)
                requested_ms = epoch_ms()
                candles, observed_ms = await api.candles(feed.instrument, start, end)
                if not feed.active:
                    return
                async with feed.write_lock:
                    candles = [
                        row for row in candles
                        if row.closed or feed.stream_updates.get(row.open_ms, -1) < requested_ms
                    ]
                    if candles:
                        await asyncio.to_thread(self.repository.upsert, candles)
                feed.received(candles, observed_ms)
                feed.through_ms = end
                start = end + 1
        except (*REQUEST_ERRORS, sqlite3.Error, ArithmeticError) as error:
            feed.error = error_code(error)
            feed.failures += 1
            delay = 60 if feed.error == "rate_limited" else POLL_SECONDS
            feed.retry_at_ms = epoch_ms() + min(120, delay * 2 ** min(feed.failures - 1, 4)) * 1000
        else:
            feed.error = None
            feed.failures = 0
            feed.retry_at_ms = 0

    async def _poll(self, api: HyperliquidInfo) -> None:
        while True:
            self.poll_wakeup.clear()
            await self.poll_once(api)
            try:
                await asyncio.wait_for(self.poll_wakeup.wait(), POLL_SECONDS)
            except TimeoutError:
                pass

    async def _stream(self) -> None:
        await self.feeds_ready.wait()
        delay = 1
        while True:
            feeds = {feed.instrument.exchange_symbol: feed for feed in self.feeds}
            if feeds:
                self.stream_state = "connecting"
                try:
                    await self._stream_session(feeds)
                except (*REQUEST_ERRORS, WebSocketException, sqlite3.Error, ArithmeticError):
                    if self.stream_state == "streaming":
                        delay = 1
                    self.stream_state = "reconnecting"
                    await asyncio.sleep(delay)
                    delay = min(60, delay * 2)
                else:
                    delay = 1
                    await asyncio.sleep(2.5)
            else:
                self.stream_state = "idle"
                await self.feeds_ready.wait()

    async def _stream_session(self, feeds: dict[str, Feed]) -> None:
        async with TestnetConnection(STREAM_URL, open_timeout=10, close_timeout=2, max_size=1_048_576) as socket:
            pending = set(feeds)
            for coin in feeds:
                await socket.send(json.dumps({
                    "method": "subscribe",
                    "subscription": {"type": "candle", "coin": coin, "interval": "1m"},
                }))
            ack_deadline = time.monotonic() + 15
            while tuple(feeds.values()) == self.feeds:
                timeout = min(20, ack_deadline - time.monotonic()) if pending else 20
                try:
                    raw = await asyncio.wait_for(socket.recv(), timeout)
                except TimeoutError:
                    if pending:
                        raise
                    await socket.send('{"method":"ping"}')
                    raw = await asyncio.wait_for(socket.recv(), 15)
                message = json.loads(raw)
                if message["channel"] == "subscriptionResponse":
                    subscription = message.get("data", {}).get("subscription", {})
                    if subscription.get("type") == "candle" and subscription.get("interval") == "1m":
                        pending.discard(subscription.get("coin"))
                    if not pending:
                        self.stream_state = "streaming"
                elif message["channel"] == "candle":
                    await self._store_stream_message(message["data"], feeds)

    async def _store_stream_message(self, payload: dict | list, feeds: dict[str, Feed]) -> None:
        rows = payload if isinstance(payload, list) else [payload]
        observed_ms = epoch_ms()
        updates = []
        for row in rows:
            feed = feeds.get(row["s"])
            if feed is None or not feed.active:
                continue
            updates.append((feed, parse_candle(row, feed.instrument, observed_ms)))
        for feed, candle in updates:
            async with feed.write_lock:
                await asyncio.to_thread(self.repository.upsert, [candle])
                cutoff = observed_ms - OVERLAP_MS
                feed.stream_updates = {opened: seen for opened, seen in feed.stream_updates.items() if opened >= cutoff}
                feed.stream_updates[candle.open_ms] = observed_ms
                feed.received([candle], observed_ms)

    async def run(self) -> None:
        async with httpx2.AsyncClient(timeout=8) as client:
            async with asyncio.TaskGroup() as tasks:
                tasks.create_task(self._poll(HyperliquidInfo(client, pace=True)))
                tasks.create_task(self._stream())
