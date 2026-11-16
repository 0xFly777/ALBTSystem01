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
