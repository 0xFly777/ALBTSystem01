# Trading chart workspace

Open **Market Terminal** at http://127.0.0.1:9058/#/market. Start with `scripts/start.ps1 -MarketData` for public Hyperliquid Testnet updates. Previously cached candles are available when collection is disabled.

- Choose one, two, or four charts. On wider workspaces, drag the separators to resize the columns and rows. With keyboard focus on a separator, use its arrow keys to adjust it or Home/End for its limits. On narrow workspaces, charts stack vertically.
- Choose each chart’s instrument and interval independently. The Zoom In and Zoom Out buttons adjust the time range. Use the wheel or time axis for horizontal zoom and drag the right price scale to adjust vertical zoom. Reset restores the default view and automatic price scaling.
- Maximize a pane and restore the split using the pane’s last action button. Current pane instances remain mounted during this operation.
- Choose **Open separate chart window** to open that instrument and interval in its own same-origin chart view. Browser settings determine window presentation. The detached view follows the viewport as it is resized and keeps its own selection. If a pop-up is blocked, the workspace shows a message and the original chart stays usable.
- Layout size, divider proportions, and selections persist in the browser’s local storage. Detached windows open from an explicit click. Chart zoom and screen coordinates are session state. All views use the same local API and collector.

The workspace reads the newest 500 cached candles per pane. It labels forming bars and reported gaps; whitespace on the chart represents missing periods. A cache miss displays an empty state. Chart reads never place orders or connect to Mainnet. Sequential historical replay and full revision history are future work.

The chart uses TradingView Lightweight Charts™. See the [attribution notice](../frontend/public/NOTICE-lightweight-charts.txt).

Windows installation belongs to the release milestone. A later launcher can prepare dependencies, start the localhost service, and add a Start menu shortcut. A browser-installed application can provide the window and taskbar entry. Native installer packaging requires a separate distribution decision.
