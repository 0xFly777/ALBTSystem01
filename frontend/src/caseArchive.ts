import { marketIntervals } from './api'
import { intervalMs } from './candleData'
import { measureExcursion } from './caseExcursion'

type Fields = Record<string, unknown>
const entries = ['H1', 'H2', 'L1', 'L2']
const patterns = ['breakout', 'failed_breakout', 'double_top', 'double_bottom', 'rising_wedge', 'falling_wedge', 'bull_flag', 'bear_flag']
const results = ['confirmed', 'invalidated', 'expired', 'failed_breakout']

function fields(value: unknown): Fields {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('fields')
  return value as Fields
}

function text(value: unknown): string {
  if (typeof value !== 'string' || !value.trim()) throw new Error('fields')
  return value
}

function time(value: unknown): number {
  if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 0 || value > 253402300799999) throw new Error('time')
  return value
}

export function readCase(value: unknown) {
  const record = fields(value)
  const schema = text(record.schema_version)
  const pattern = text(record.pattern)
  const entry = schema === 'replay-entry-case-v1'
  if ((!entry && schema !== 'replay-pattern-case-v1') || !(entry ? entries : patterns).includes(pattern)) throw new Error('schema')
  const instrument = text(record.instrument)
  const interval = marketIntervals.find((item) => item === record.interval)
  if (!interval) throw new Error('interval')
  const rule = text(record.rule_version)
  const open = time(record.candidate_open_ms)
  const available = time(record.available_ms)
  const replay = fields(record.replay)
  const evidence = fields(record.evidence)
  const clock = time(replay.clock_ms)
  const start = time(replay.window_start_ms)
  const end = time(replay.window_end_ms)
  const step = time(replay.step)
  if (!Array.isArray(replay.candles) || step < 1 || step > 500 || replay.candles.length !== step) throw new Error('candles')
  if (evidence.rule_version !== rule || (entry ? evidence.code : evidence.kind) !== pattern ||
      (evidence.open_ms ?? evidence.candidate_open_ms) !== open ||
      (evidence.available_ms ?? evidence.candidate_available_ms) !== available) throw new Error('evidence')
  for (const key of ['signal_bar_quality', 'context_score']) {
    const score = fields(evidence[key])
    text(score.rule_version)
    if (time(score.score) > 100) throw new Error('score')
  }
  const bars = new Map<number, number>()
  const observations: Parameters<typeof measureExcursion>[0][number][] = []
  const period = intervalMs[interval]
  let followUp = 0
  let followUpEnd: number | undefined
  let previousEnd = start
  let latestAvailable = 0
  let segmentAvailable = 0
  for (const [index, raw] of replay.candles.entries()) {
    const bar = fields(raw)
    const opened = time(bar.open_ms)
    const closed = time(bar.end_ms)
    const known = Math.max(closed, time(bar.observed_ms))
    if (bar.closed !== true || opened < previousEnd || closed <= opened || known > clock ||
        (index === 0 && opened !== start)) throw new Error('window')
    if (closed - opened === period) {
      if (opened === followUpEnd) followUp++
      if (opened === open || opened === followUpEnd) followUpEnd = closed
    }
    text(bar.open)
    text(bar.volume)
    observations.push({ open: opened, end: closed, close: text(bar.close), high: text(bar.high), low: text(bar.low) })
    latestAvailable = Math.max(latestAvailable, known)
    segmentAvailable = opened === previousEnd ? Math.max(segmentAvailable, known) : known
    bars.set(opened, segmentAvailable)
    previousEnd = closed
  }
  if (previousEnd !== end || latestAvailable !== clock || bars.get(open) !== available) throw new Error('window')
  const quality = fields(evidence.signal_bar_quality)
  const signal = time(quality.open_ms)
  const signalTime = bars.get(signal)
  if (signal > open || signalTime === undefined || signalTime > available) throw new Error('signal')
  const range = pattern === 'breakout' || pattern === 'failed_breakout'
  const double = pattern === 'double_top' || pattern === 'double_bottom'
  if ((entry || range) && evidence.status !== 'candidate') throw new Error('evidence')
  if (entry) {
    for (const key of ['previous_open_ms', 'pullback_open_ms', 'rearm_open_ms']) {
      if (key === 'rearm_open_ms' && evidence[key] === null) continue
      const referenced = time(evidence[key])
      if (referenced >= open || !bars.has(referenced)) throw new Error('evidence time')
    }
    text(evidence.trigger_price)
    text(evidence.observed_price)
  }
  if (range) {
    const original = time(evidence.breakout_open_ms)
    if (!bars.has(original) || (pattern === 'breakout' ? original !== open : original >= open)) throw new Error('breakout')
    for (const key of ['low', 'high', 'close', 'breakout_close', 'previous_close']) text(evidence[key])
  }
  const swings = double ? [evidence.first, evidence.neckline, evidence.second]
    : entry || range ? evidence.context_swings : evidence.pivots
  if (!Array.isArray(swings)) throw new Error('swings')
  const confirmedSwings = swings.map((raw) => {
    const swing = fields(raw)
    const pivot = time(swing.open_ms)
    const confirmed = time(swing.confirmed_ms)
    if (pivot > open || !bars.has(pivot) || confirmed <= pivot || confirmed > available) throw new Error('swing time')
    if (swing.kind !== 'high' && swing.kind !== 'low') throw new Error('swing')
    return { kind: swing.kind, price: text(swing.price), open: pivot, confirmed }
  })
  if (!entry && !range && !['candidate', ...results.slice(0, 3)].includes(text(evidence.state))) throw new Error('state')
  let result = 'pending'
  let resolvedOutcome: { open: number; available: number; close: string } | undefined
  if (!entry && record.outcome !== null) {
    const outcome = fields(record.outcome)
    result = text(outcome.state)
    const resolved = time(outcome.open_ms)
    const known = time(outcome.available_ms)
    if (!results.includes(result) || resolved < open || known < available || bars.get(resolved) !== known) throw new Error('outcome')
    resolvedOutcome = { open: resolved, available: known, close: text(outcome.close) }
    if (range !== (result === 'failed_breakout') || (pattern === 'failed_breakout' && resolved !== open)) throw new Error('outcome')
    if (!range && !('outcome_available_ms' in evidence)) throw new Error('outcome')
    if ('outcome_available_ms' in evidence && (evidence.outcome_available_ms !== known ||
        evidence.outcome_open_ms !== resolved || evidence.state !== result || evidence.outcome_close !== outcome.close)) throw new Error('outcome')
  } else if (evidence.outcome_available_ms != null || evidence.outcome_open_ms != null ||
             (evidence.state !== undefined && evidence.state !== 'candidate') ||
             (entry && record.outcome != null) || pattern === 'failed_breakout' || (!entry && !range && evidence.outcome_available_ms !== null)) throw new Error('outcome')
  const identity = [schema, instrument, interval, pattern, open, start, end, clock]
  const legacyId = JSON.stringify(identity)
  const id = JSON.stringify([...identity, rule])
  const excursion = measureExcursion(observations, open, intervalMs[interval], quality.direction)
  const replayCoverage = { followUp, step, clock, end }
  return { excursion, replayCoverage, id, legacyId, instrument, interval, pattern, open, available, rule, result, record, evidence, swings: confirmedSwings, outcome: resolvedOutcome }
}
