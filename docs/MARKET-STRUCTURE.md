# Market structure rules

The Price Action page analyzes up to 500 cached closed candles for the chosen instrument and interval. It uses the latest contiguous segment. A gap starts a new segment, so earlier structure does not influence the new classification.

A swing high or low must strictly exceed or fall below the corresponding price in the two closed bars on each side. Equal extrema and bars that qualify as both kinds are omitted. A swing is available when that five-bar window is closed and observed. The API reports the pivot opening time separately from its confirmation time.

| State | Evidence |
| --- | --- |
| Uptrend | The latest confirmed high and low are both higher than their previous counterparts. |
| Downtrend | The latest confirmed high and low are both lower than their previous counterparts. |
| Range | The latest high and low lie within the prior swing bounds, including equality. |
| Unclear | The remaining mixed or expanding structures. |
| Insufficient | Fewer than two confirmed highs or two confirmed lows. |

The authenticated `GET /api/v1/structure` accepts `instrument`, `interval`, and optional UTC epoch milliseconds `as_of_ms`. The repository filters out later observations and forming bars before evaluation. It retains the latest stored candle revisions, so a historical query can omit a bar whose available older revision was overwritten. These project-specific rules are versioned as `structure-v1` and provide research context. Pattern recognition and trading decisions are outside this rule set.

## Trend pullback entry candidates

The `entry-count-v1` rules implement a conservative subset of [Brooks bar counting](https://www.brookstradingcourse.com/analysis/emini-october-wedge-rally-testing-july-all-time-high/). The detector requires a trend established by already-confirmed swings. It recognizes trend continuations in the latest uninterrupted segment and leaves range-edge and countertrend variants for later work.

In an uptrend, a lower-high and lower-low bar starts a pullback above the last confirmed swing low. H1 is the first later bar whose high exceeds the previous bar's high. After H1, a lower high rearms the count; the next qualifying break is H2. L1 and L2 mirror the rule in a downtrend. Leaving the trend context, reaching the starting impulse extreme, breaking the protected swing, or a bar that simultaneously makes a trigger break and a new adverse extreme ends the current count. Only the first two attempts are labeled.

The chart marker is placed on the trigger candle. Expand **View evidence** below the relevant pane to see the actual high or low versus the preceding bar, pullback start, rearm time when applicable, the four context swings, and candidate availability. Live panes and detached windows use the structure accompanying their own candle response. Replay computes candidates from the revealed prefix and can label a bar only once its evidence is available. The labels represent research candidates.

## Range breakout candidates

`range-break-v1` uses the bounds confirmed before the trigger candle. A breakout requires the previous close to be within the inclusive bounds and the current close to be strictly outside. A wick alone does not qualify. The direction and boundaries are frozen when the breakout occurs.

The first close back inside those same bounds within the next three closed candles records a failed breakout. A gap or a close beyond the opposite boundary ends tracking. A close exactly on either boundary qualifies for reentry. An unresolved breakout expires after the third subsequent candle.

The chart shows the current confirmed range, the active breakout's frozen bounds, or, when neither remains, the latest event's historical reference bounds. The evidence control lists the exact bounds for each event, the previous and breakout closes, reentry time and close, and the supporting swing confirmations. The replay endpoint computes all of these from the revealed bars.

## Double top and double bottom candidates

`double-turn-v1` is a project-specific rule for the neckline breakout convention. It uses three consecutive confirmed swings forming high-low-high or low-high-low. The first and second extrema must differ by at most 0.3% of the lower price. The middle swing must be at least 0.5% of the lower extremum price away from both extrema. The extrema can be at most 80 bars apart. Those thresholds are development defaults and are not performance estimates.

A candidate first appears when the second extremum is confirmed and the confirmation bar closes between the neckline and the outer extremum, inclusive. A later close must cross strictly below the double-top neckline or above the double-bottom neckline within 20 closed candles. A close beyond the outer extremum invalidates the candidate. If neither occurs by the twentieth subsequent bar, it expires. Missing candles end the structure context.

The chart labels the selected pattern's first and second extrema and draws its neckline. A confirmed pattern gets an additional label on its neckline-break candle. Expand **Pattern evidence** to choose the pattern and inspect the pivot prices, neckline, required close, and the observed outcome. Replay recomputes these from the revealed prefix. See Al Brooks's [discussion of a double-top neckline break](https://www.brookstradingcourse.com/pt-br/analysis/market-update/emini-day-trading-november-14-2014-broad-bull-channel/).
