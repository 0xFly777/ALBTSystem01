# Trading chart workspace

Open **Market Terminal** at http://127.0.0.1:9058/#/market. Start with `scripts/start.ps1 -MarketData` for public Hyperliquid Testnet updates. Previously cached candles are available when collection is disabled.

- Choose one, two, or four charts. On wider workspaces, drag the separators to resize the columns and rows. With keyboard focus on a separator, use its arrow keys to adjust it or Home/End for its limits. On narrow workspaces, charts stack vertically.
- Choose each chart’s instrument and interval independently. The Zoom In and Zoom Out buttons adjust the time range. Use the wheel or time axis for horizontal zoom and drag the right price scale to adjust vertical zoom. Reset restores the default view and automatic price scaling.
- Maximize a pane and restore the split using the pane’s last action button. Current pane instances remain mounted during this operation.
- Choose **Open separate chart window** to open that instrument and interval in its own same-origin chart view. Browser settings determine window presentation. The detached view follows the viewport as it is resized and keeps its own selection. If a pop-up is blocked, the workspace shows a message and the original chart stays usable.
- Layout size, divider proportions, and selections persist in the browser’s local storage. Detached windows open from an explicit click. Chart zoom and screen coordinates are session state. All views use the same local API and collector.

The workspace reads the newest 500 cached candles per pane. It labels forming bars and reported gaps; whitespace on the chart represents missing periods. A cache miss displays an empty state. Chart reads never place orders or connect to Mainnet.

## Historical replay

Switch to **Historical replay**, select an instrument and interval, then start a replay. Use Previous and Next for single-bar steps, Play or Pause with 0.5×, 1×, 2× or 4× speed, or the progress slider to seek. The displayed clock is the simulated observation time in UTC.

The server freezes up to 500 locally cached closed candles when the session starts. Each request returns only the prefix at the selected step, including gaps visible within that prefix. The clock advances to the latest close or recorded observation time among the revealed bars. Backfilled bars may share an observation time and are revealed individually in chart order. The cache retains the latest revisions available at session creation, so replay cannot reconstruct missing revisions or original exchange arrival times.

The authenticated API starts at step zero with `POST /api/v1/market/replay` and reads a step through `GET /api/v1/market/replay/{id}?step=N`. Sessions are held in memory for up to one hour, with a maximum of eight per process. An expired or replaced session needs a fresh start. Open live charts use their own market endpoints.

The chart uses TradingView Lightweight Charts™. See the [attribution notice](../frontend/public/NOTICE-lightweight-charts.txt).

Windows installation belongs to the release milestone. A later launcher can prepare dependencies, start the localhost service, and add a Start menu shortcut. A browser-installed application can provide the window and taskbar entry. Native installer packaging requires a separate distribution decision.

## Chart overlays

Market Terminal puts confirmed swing highs and lows on the selected candle series. Each pane and detached chart has a swing marker toggle. The live chart requests candles and swing evidence in the same response, using the same instrument and interval. Historical replay computes swings from the revealed prefix, so evidence requiring later candles stays hidden until it is available.

Future order, fill, and price-action overlays attach to the matching instrument and chart time range. Trading events also carry execution environment and account scope. Replay uses events available at its current step. Chart overlays are display elements; trading actions use their own authorization and risk checks.

## Planned chart tools and instrument selection

- Expand the indicator menu with Bollinger Bands, RSI, and MACD, keeping each chart configuration independent and replay calculations limited to revealed candles.
- Replace the fixed instrument selector with a searchable directory and favorites. Discover supported spot and perpetual instruments from the configured source metadata. Start collection on demand for selected instruments while keeping concurrency bounded. Show source, network, contract type, and availability separately. Additional asset classes require their own data adapters and data rights.

## Indicators

Open **Indicators** in any chart pane and add Volume, SMA or EMA. Volume displays in a synchronized lower pane. SMA and EMA overlay the price chart with a configurable period from 2 through 200. Use the checkbox to hide an indicator and retain its settings, or Remove to delete the entry.

Each docked chart persists its own list with its layout. A detached window inherits the originating settings on open and retains independent settings on refresh. Replay has its own saved indicator list. It calculates from the revealed candle prefix, including its warmup bars. SMA uses the rolling mean and EMA starts at the first complete SMA. Moving averages restart warmup after a gap. The live chart can include the forming candle, so its latest indicator values can change before close.
