import type { ChannelPattern, DoubleTurn, EntryCandidate, RangeBreak, ReplayFrame } from './api'

export type ReplayCandidate = EntryCandidate | RangeBreak | DoubleTurn | ChannelPattern
export type ExportReplayCase = (evidence: ReplayCandidate) => void

export function replayCase(frame: ReplayFrame, evidence: ReplayCandidate) {
  const first = frame.candles[0]
  const last = frame.candles.at(-1)
  const open = 'open_ms' in evidence ? evidence.open_ms : evidence.candidate_open_ms
  const available = 'available_ms' in evidence ? evidence.available_ms : evidence.candidate_available_ms
  if (!first || !last || frame.clock_ms === null || available > frame.clock_ms || open > last.open_ms) return

  const snapshot = {
    instrument: frame.instrument,
    interval: frame.interval,
    candidate_open_ms: open,
    available_ms: available,
    rule_version: evidence.rule_version,
    replay: {
      step: frame.step,
      clock_ms: frame.clock_ms,
      window_start_ms: first.open_ms,
      window_end_ms: last.end_ms,
      candles: frame.candles,
    },
  }
  if ('code' in evidence) {
    return { schema_version: 'replay-entry-case-v1', ...snapshot, pattern: evidence.code, evidence }
  }
  if ('outcome_available_ms' in evidence) {
    if (evidence.outcome_available_ms !== null && evidence.outcome_available_ms > frame.clock_ms) return
    const outcome = evidence.outcome_available_ms === null ? null : {
      state: evidence.state,
      open_ms: evidence.outcome_open_ms,
      available_ms: evidence.outcome_available_ms,
      close: evidence.outcome_close,
    }
    return { schema_version: 'replay-pattern-case-v1', ...snapshot, pattern: evidence.kind, evidence, outcome }
  }
  const failure = evidence.kind === 'failed_breakout' ? evidence : frame.range_breaks?.find(
    (row) => row.kind === 'failed_breakout' && row.breakout_open_ms === open,
  )
  const outcome = failure && failure.available_ms <= frame.clock_ms ? {
    state: 'failed_breakout',
    open_ms: failure.open_ms,
    available_ms: failure.available_ms,
    close: failure.close,
  } : null
  return { schema_version: 'replay-pattern-case-v1', ...snapshot, pattern: evidence.kind, evidence, outcome }
}
