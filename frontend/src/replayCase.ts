import type { ReplayFrame } from './api'

export function entryCase(frame: ReplayFrame, openMs: number) {
  const evidence = frame.candidates?.find((row) => row.open_ms === openMs)
  const first = frame.candles[0]
  const last = frame.candles.at(-1)
  if (!evidence || !first || !last || frame.clock_ms === null || evidence.available_ms > frame.clock_ms) return

  return {
    schema_version: 'replay-entry-case-v1',
    instrument: frame.instrument,
    interval: frame.interval,
    pattern: evidence.code,
    candidate_open_ms: evidence.open_ms,
    available_ms: evidence.available_ms,
    rule_version: evidence.rule_version,
    replay: {
      step: frame.step,
      clock_ms: frame.clock_ms,
      window_start_ms: first.open_ms,
      window_end_ms: last.end_ms,
      candles: frame.candles,
    },
    evidence,
  }
}
