import { expect, it } from 'vitest'
import { readRun, readRunRegistry } from './researchRegistry'

const day = 86_400_000
const run = (rule_version: string) => ({
  rule_version, candidate_count: 0, completed_count: 0, skipped_count: 0, trades: [], skipped: [], net_pnl: '0',
})
const baseline = run('entry-count-v1')
const variant = run('entry-count-strict-rearm-v1')
const periods = {
  research: { start_ms: 0, end_exclusive_ms: day, baseline, variant },
  validation: { start_ms: day, end_exclusive_ms: day * 2, baseline, variant },
}
const group = (fee_bps: string, slippage_bps: string) => ({ costs: { fee_bps, slippage_bps }, periods })
const report = {
  schema_version: 'research-entry-backtest-v1', input_sha256: 'a'.repeat(64),
  sample: { instrument: 'BTC', interval: '1m', window_start_ms: 0, window_end_ms: day, clock_ms: day },
  baseline, variant, periods, cost_sensitivity: [group('0', '0'), group('10', '4')],
  execution_policy: { rule_version: 'fixed-v1', fee_bps_per_fill: 5, adverse_slippage_bps_per_fill: 2 },
  period_policy: { timezone: 'UTC' },
}

it('keys backtests by the sample, rules, execution and normalized period costs', () => {
  const raw = '\uFEFF' + JSON.stringify(report, null, 2).replace(/\n/g, '\r\n')
  const first = readRun(raw, 'original conclusion')
  expect(first.raw).toBe(raw)
  const reordered = JSON.stringify({ ...report, cost_sensitivity: [group('10.00', '4'), group('0', '0.0')] })
  expect(readRun(reordered).id).toBe(first.id)
  expect(readRun(JSON.stringify({ ...report, cost_sensitivity: [group('0', '0')] })).id).not.toBe(first.id)
  expect(readRun(JSON.stringify({ ...report, execution_policy: { ...report.execution_policy, rule_version: 'fixed-v2' } })).id).not.toBe(first.id)
  const rows = readRunRegistry([{ raw, conclusion: first.conclusion }, { raw: reordered, conclusion: 'other' }])
  expect(rows.map((row) => row.conclusion)).toEqual(['original conclusion'])
})

it('rejects a cost scenario whose period differs from the default execution', () => {
  const other = { ...periods, validation: { ...periods.validation, end_exclusive_ms: day * 3 } }
  expect(() => readRun(JSON.stringify({ ...report, cost_sensitivity: [{ ...group('0', '0'), periods: other }] })))
    .toThrow('backtest scenario bounds')
})
