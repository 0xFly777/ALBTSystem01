# Changelog

## Unreleased

- Unified market and replay chart context and added an overlay sidebar for evidence and data.

- Added replay from a selected closed chart candle and preserved the live chart viewport on return.

- Added period and cost-sensitivity backtest reports to the local run registry with trade review and original JSON export.

- Added fee and slippage sensitivity scenarios using shared backtest paths in both research and validation periods.

- Added bounded research and validation backtests with net expectancy and win/flat/loss summaries.

- Added a fixed-horizon offline H2/L2 backtest with deterministic fills, notices, trading costs and trade-level JSON export.

- Added a frozen-candle comparison for the H2/L2 baseline and strict rearm variant with versioned evidence diffs.

- Added a browser-local experiment run registry with version-and-fingerprint deduplication, research conclusions and byte-preserving report export.

- Added the Research Lab offline experiment workspace with frozen JSON inputs, SHA-256 fingerprints and deterministic period reports.

- Completed the case archive milestone with named local experiment configurations, portable JSON and validated UTC bounds.

- Added UTC candidate date filters and non-overlapping research/validation period summaries with snapshot cutoff validation and JSON export.

- Added rule version filters and scoped side-by-side comparisons with a versioned JSON export.

- Added snapshot and deduplicated candidate counting modes with coverage-based snapshot selection in statistics exports.

- Added a bilingual About ALBT section to the Usage Center with product principles, current capabilities, research practices and dated updates, and grouped operating guides into expandable categories.

- Added fixed-window MFE/MAE for archived replay cases and filtered statistics, including availability counts.

- Added filtered replay-case summaries by pattern and outcome, with two score distributions and a versioned aggregate JSON export.

- Added all-tags filtering and versioned case archive backup and restore, preserving conflicting local annotations.

- Added case details with both scores, structure evidence and replay outcomes, plus browser-local research notes and tags.

- Added a browser-local case archive with validated replay JSON import and instrument, interval, pattern and outcome filters.

- Extended replay case export to breakout, double turn and channel evidence with outcomes limited to the selected step.

- Added versioned JSON export for a selected replay entry candidate and its revealed candle prefix.

- Added H1/H2 and L1/L2 entries, range breakouts and failures, double turns, wedges and flags with chart evidence and selectable layers.
- Added signal bar quality markers and candidate context score breakdowns based on market structure, reference bounds and trigger distance. Crowded chart markers keep their symbols and prioritize labels that fit.
- Added a bilingual Usage Center covering charts, replay, price action, operating notes and local restart.
- Allowed external top-level links to open the local app shell while preserving cross-site API and iframe restrictions.
- Expanded the chart workspace with instrument search, per-pane indicators and a responsive navigation shell.

- Added closed-candle market structure with trend and range classification, confirmed swing evidence, and an observation-time cutoff.

- Added closed-candle historical replay with single-bar steps, playback speed, seeking, and server-enforced per-step snapshot visibility.

- Added an opt-in Hyperliquid Testnet public market feed with SQLite candle storage, overlapping backfill, and local availability status.
- Added protected market API reads and gap-aware 1m through 1d candle views.
- Added a Lightweight Charts workspace with live Testnet candles, independent pane selection and scaling, draggable layouts, detached charts, and local layout persistence.

- Added the Vue and FastAPI local application, served on `127.0.0.1:9058`.
- Added English and Simplified Chinese navigation and SQLite-backed preferences for language, AI response language, and appearance.
- Added system diagnostics, local session protection, and read-only Paper safety defaults.
- Added PowerShell setup, check, start, and stop scripts and a guide for fresh clones.
