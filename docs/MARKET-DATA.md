# Hyperliquid Testnet market data

Enable the collector for a run with PowerShell 7:

```powershell
.\scripts\start.ps1 -MarketData
```

Equivalently, start with the environment variable `ALBT_MARKET_DATA=1`. The collector uses only Hyperliquid Testnet public market routes. No exchange account or credentials are needed. With collection disabled the application can still read existing SQLite candles. Data is stored outside the checkout in the normal application data directory, or the directory set by `ALBT_DATA_DIR`.

## Local API

Use the same local session bearer token as system routes.

- `GET /api/v1/market/status` returns collection state, transport, and discovered instruments with Testnet symbols and freshness. A thin Testnet spot pair may have no candles during a particular interval.
- `GET /api/v1/market/candles?instrument=HL%3ATESTNET%3APERP%3ABTC&interval=5m&limit=200` returns locally stored candles in chronological order. Supported intervals are `1m`, `5m`, `15m`, `1h`, `4h` and `1d`. Limit is 1–500. Use `start_ms` inclusive and `end_ms` exclusive to filter by candle open time. `include_forming=false` requests closed candles only.

Timestamps are UTC epoch milliseconds, with exclusive candle ends. OHLCV values are decimal strings. A forming bar is provisional. Higher intervals require consecutive one-minute data from the bucket boundary; incomplete historical buckets are omitted and gaps between returned rows reported. No synthetic carry-forward candles are inserted. This cache keeps current revisions and their observation time. A lossless replay event log and full exchange history are future work.

On a fresh cache, collection backfills up to 48 hours in bounded pages. One WebSocket connection subscribes to the discovered instruments, reconnects on failure, and resubscribes. REST reads run on a 30-second polling cadence with a three-minute overlap to reconcile recent bars while the WebSocket is active or reconnecting. Cached instrument IDs remain discoverable while collection is disabled. Interval availability depends on local coverage, the available Testnet history, and the presence of trades. The Market Terminal shows feed status in E03. Chart rendering and multi-window layouts are scoped to [E04](CHART-WORKSPACE.md).
