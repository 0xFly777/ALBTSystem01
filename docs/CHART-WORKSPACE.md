# Trading chart workspace

Milestone E04 builds on the market data endpoints introduced by E03.

- Draw candles with Lightweight Charts. Display the exchange environment, actual instrument symbol, selected interval, last synchronization time, and gaps.
- Provide one-, two-, and four-chart layouts with draggable dividers. Each chart has independent instrument, interval, time scale, and price scale. Maximizing one chart restores the previous split when closed.
- Open a single chart in a separate same-origin window from a user click. The window keeps its chart state when moved or resized, including across monitors. If the browser blocks the window, the original chart remains usable.
- Persist chart selections and split proportions locally. Restore panels at launch; reopen detached windows from user actions. All chart windows read from the same backend so the number of windows does not increase exchange subscriptions.
- Accept after testing actual candles, two independent chart selections, full-screen and restore, detached window resizing, popup denial, layout persistence, and keyboard-accessible controls.

Windows installation belongs to the release milestone. A later Windows launcher can prepare dependencies, start the localhost service, and add a Start menu shortcut. A browser-installed application can provide the window and taskbar entry. Native installer packaging requires a separate decision about distribution.
