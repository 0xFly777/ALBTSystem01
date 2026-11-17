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

From a live chart, choose **Choose replay candle**, then click a closed candle or choose its UTC time from the keyboard-accessible list. **Replay from selected candle** carries the instrument, interval and opening timestamp into replay. The initial frame includes that candle, and later candles remain hidden until stepped to. Return via **Market charts** to the mounted pane and its previous zoom and position.

The server freezes up to 500 locally cached closed candles when the session starts. Each request returns only the prefix at the selected step, including gaps visible within that prefix. The clock advances to the latest close or recorded observation time among the revealed bars. Backfilled bars may share an observation time and are revealed individually in chart order. The cache retains the latest revisions available at session creation, so replay cannot reconstruct missing revisions or original exchange arrival times.

The authenticated API starts at step zero with `POST /api/v1/market/replay` and reads a step through `GET /api/v1/market/replay/{id}?step=N`. Sessions are held in memory for up to one hour, with a maximum of eight per process. An expired or replaced session needs a fresh start. Open live charts use their own market endpoints. Passing an aligned `anchor_open_ms` to the start endpoint initializes the session at that exact closed candle. The query reserves part of the bounded window for later steps and returns 404 if the selected candle is absent. Anchors are independent of explicit start and end bounds.

The chart uses TradingView Lightweight Charts™. See the [attribution notice](../frontend/public/NOTICE-lightweight-charts.txt).

Windows installation belongs to the release milestone. A later launcher can prepare dependencies, start the localhost service, and add a Start menu shortcut. A browser-installed application can provide the window and taskbar entry. Native installer packaging requires a separate distribution decision.

## Chart context and sidebar

Live and replay charts use the same context header, with the instrument, venue, market type, interval, view and latest visible candle time. It distinguishes loading, feed/request failures, no coverage and stale market data, with a separate missing-bar count. Open **Evidence and data** to inspect the full instrument ID, data range, observation time and evidence from enabled candidate layers. The overlay keeps the chart mounted at its existing size and zoom.

## Chart overlays

Market Terminal puts confirmed swing highs and lows on the selected candle series. Each pane and detached chart has a swing marker toggle. The live chart requests candles and swing evidence in the same response, using the same instrument and interval. Historical replay computes swings from the revealed prefix, so evidence requiring later candles stays hidden until it is available.

Future order, fill, and price-action overlays attach to the matching instrument and chart time range. Trading events also carry execution environment and account scope. Replay uses events available at its current step. Chart overlays are display elements; trading actions use their own authorization and risk checks.

## Chart tools and instrument selection

- Use the instrument selector to search the Hyperliquid Testnet directory by symbol or market type. Star a result to save it to favorites on this browser. Live charts start collection when selected. Replay and structure research read cached data. Additional asset classes require their own data adapters and data rights.

## Indicators

Open **Indicators** in any chart pane and add Volume, SMA, EMA, Bollinger Bands, RSI, or MACD. Volume displays in a synchronized lower pane. SMA and EMA overlay the price chart with a configurable period from 2 through 200. Bollinger Bands overlay the price chart and default to 20 periods and 2 population standard deviations. RSI uses Wilder smoothing with a default period of 14 and reference lines at 30 and 70. MACD defaults to 12/26/9 and displays the MACD line, signal line and histogram. RSI and MACD each use a synchronized lower pane. Use the checkbox to hide an indicator and retain its settings, or Remove to delete the entry.

Each docked chart persists its own list with its layout. A detached window inherits the originating settings on open and retains independent settings on refresh. Replay has its own saved indicator list. It calculates from the revealed candle prefix, including its warmup bars. SMA uses the rolling mean and EMA starts at the first complete SMA. Bollinger Bands, moving averages, RSI and MACD restart warmup after a gap. The live chart can include the forming candle, so its latest indicator values can change before close.

## Candidate layers

Open **Candidate layers** below the chart controls to show as many candidate types as you need. The selection is saved separately for each pane and for replay. A detached chart inherits the originating pane's settings when opened. The wedge and flag evidence sections let you choose which instance to draw for each enabled layer.

### Export a candidate case

Pause replay, select an instance in any enabled candidate evidence card and click **Export candidate JSON**. Entry files retain the `replay-entry-case-v1` schema. Breakout, failed breakout, double turn, wedge and flag files use `replay-pattern-case-v1`. Their `outcome` contains a known result, its candle time, availability time and close, or is null when the replay has yet to reveal a result. A breakout links to its failed-breakout event when that event is visible. The browser downloads one versioned record containing the candidate and both scores, its rule version and availability time, and the revealed candle prefix at the selected step. The export excludes the replay session identifier and future candles. Exporting the same candidate from the same frozen step produces identical JSON. Keep exported market data outside the source repository.
