# Hyperliquid Testnet market data

Enable the collector for a run with PowerShell 7:

```powershell
.\scripts\start.ps1 -MarketData
```

Equivalently, start with the environment variable `ALBT_MARKET_DATA=1`. The collector uses only Hyperliquid Testnet public market routes. No exchange account or credentials are needed. With collection disabled the application can still read existing SQLite candles. Data is stored outside the checkout in the normal application data directory, or the directory set by `ALBT_DATA_DIR`.

## Local API

Use the same local session bearer token as system routes.

- `GET /api/v1/market/status` returns collection state, transport, and actively watched instruments with Testnet symbols and freshness. A thin Testnet spot pair may have no candles during a particular interval.
- `GET /api/v1/market/candles?instrument=HL%3ATESTNET%3APERP%3ABTC&interval=5m&limit=200` returns locally stored candles in chronological order. Supported intervals are `1m`, `5m`, `15m`, `1h`, `4h` and `1d`. Limit is 1–500. Use `start_ms` inclusive and `end_ms` exclusive to filter by candle open time. `include_forming=false` requests closed candles only.

Timestamps are UTC epoch milliseconds, with exclusive candle ends. OHLCV values are decimal strings. A forming bar is provisional. Higher intervals require consecutive one-minute data from the bucket boundary; incomplete historical buckets are omitted and gaps between returned rows reported. No synthetic carry-forward candles are inserted. This cache keeps current revisions and their observation time. A lossless replay event log and full exchange history are future work.

On a fresh cache, collection backfills up to 48 hours in bounded pages. One WebSocket connection subscribes to the selected instruments, reconnects on failure, and resubscribes. REST reads run on a 30-second polling cadence with a three-minute overlap to reconcile recent bars while the WebSocket is active or reconnecting. Cached instrument IDs remain discoverable while collection is disabled. Interval availability depends on local coverage, the available Testnet history, and the presence of trades. The Market Terminal includes [chart layouts, detached windows, and feed status](CHART-WORKSPACE.md).

## Instrument directory and active charts

The catalog is discovered from the default Testnet perpetual universe and Testnet spot metadata. Search by symbol, market type, or exchange identifier. The directory supports symbol names representable by this workspace's symbol format and prefers the canonical venue entry when the same spot pair is listed multiple times. Selecting a listed instrument does not guarantee the venue has trades or K lines.

Authenticated `GET /api/v1/market/instruments` reads the catalog. Live panes renew a short lease using `PUT /api/v1/market/watch/{client}`; `DELETE` releases it and an abandoned lease expires after 45 seconds. Multiple panes showing the same instrument share a subscription. The collector limits active instruments to six and spaces REST requests; this limit does not restrict the search directory. Favorites are saved in the browser and do not start collection on their own.
