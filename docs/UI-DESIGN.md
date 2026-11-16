# Trading workspace UI

The Vue app uses Ant Design Vue for controls, configuration and cards, and the Vue ProLayout component for the terminal shell. Route groups are Market and Trading, Research, and System. Keep SIM/Paper status and local connection visible in the header. Trading and risk screens only present the current verified mode and available actions. The shell fills at least the viewport height, and page sections use the available workspace width. Let content grow and scroll vertically, and stack columns or wrap controls on smaller screens.

Market pages prioritize usable chart area. Keep instrument, period, indicators, overlays and viewport actions in separate compact toolbar groups. Use card popovers for indicator catalogs and candidate filters. A single click toggles a card, while applicable parameters remain editable on that card. Store settings at the chart pane level and preserve the replay prefix boundary when rendering evidence or indicators. Collapse evidence and alerts into contextual areas below the chart. Chart panels must remain usable at narrow viewport widths and in detached windows.

Use shared color and spacing variables in the app stylesheet and Ant Design Vue theme tokens for new controls. Keep text in both locales. Use Simplified Chinese trading terms such as 现货, 永续, K 线, 周期 and 指标 where applicable. Expose action names to assistive technologies and use an active state on toggles.

Design references include [OKX chart settings](https://www.okx.com/zh-hans/help/candlestick-faqs-and-settings), [Binance technical indicators](https://www.binance.com/zh-CN/support/faq/detail/8419126024404348a1c6e4039fbed3fe) and [Kraken Pro layouts](https://support.kraken.com/articles/kraken-pro-trading-interface-guide).
