import { readExperiment } from './caseExperiment'
import { researchReportSchema } from './researchReport'

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('report')
  return value as Record<string, unknown>
}

function count(value: unknown) {
  if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 0) throw new Error('report count')
  return value
}

function fingerprint(value: unknown) {
  if (typeof value !== 'string' || !/^[a-f0-9]{64}$/.test(value)) throw new Error('report fingerprint')
  return value
}

const backtestSchema = 'research-entry-backtest-v1'
const ruleKeys = ['baseline', 'variant'] as const

function text(value: unknown): string {
  if (typeof value !== 'string' || !value.trim()) throw new Error('report text')
  return value
}

function decimal(value: unknown) {
  const amount = text(value)
  if (!/^-?\d+(?:\.\d+)?$/.test(amount)) throw new Error('report decimal')
  return amount
}

function timestamp(value: unknown) {
  const ms = count(value)
  if (ms > 253402300799999) throw new Error('report time')
  return ms
}

function canonicalPolicy(value: unknown) {
  return Object.entries(object(value)).sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0).map(([key, item]) => {
    if (typeof item !== 'string' && (typeof item !== 'number' || !Number.isFinite(item))) throw new Error('report policy')
    return [key, item]
  })
}

function cost(value: unknown) {
  if (typeof value !== 'string' && typeof value !== 'number') throw new Error('report costs')
  if (!/^\d+(?:\.\d+)?$/.test(String(value)) || !(Number(value) < 10_000)) throw new Error('report costs')
  return String(Number(value))
}

function readBacktestRun(value: unknown, version: string, start: number, end: number) {
  const run = object(value)
  const completed = count(run.completed_count)
  const skipped = count(run.skipped_count)
  if (run.rule_version !== version || !Array.isArray(run.trades) || !Array.isArray(run.skipped) ||
      run.trades.length !== completed || run.skipped.length !== skipped ||
      count(run.candidate_count) !== completed + skipped) throw new Error('backtest run')
  const trades = run.trades.map((value: unknown) => {
    const trade = object(value)
    const signal = object(trade.candidate)
    const candidate = { code: text(signal.code), open_ms: timestamp(signal.open_ms) }
    if (!['H2', 'L2'].includes(candidate.code) || candidate.open_ms < start || candidate.open_ms >= end ||
        signal.rule_version !== version) throw new Error('backtest candidate')
    function readFill(value: unknown) {
      const fill = object(value)
      const fill_ms = timestamp(fill.fill_ms)
      const notice_ms = timestamp(fill.notice_ms)
      if (notice_ms < fill_ms || notice_ms > end) throw new Error('backtest fill')
      return { fill_ms, notice_ms, fill_price: decimal(fill.fill_price) }
    }
    const entry = readFill(trade.entry)
    const exit = readFill(trade.exit)
    if (entry.fill_ms <= candidate.open_ms || entry.fill_ms < timestamp(signal.available_ms) ||
        exit.fill_ms <= entry.fill_ms || exit.notice_ms < entry.notice_ms) throw new Error('backtest chronology')
    return { candidate, entry, exit, net_pnl: decimal(trade.net_pnl) }
  })
  return { version, trades, completed, skipped, net: decimal(run.net_pnl) }
}

function readBacktest(report: Record<string, unknown>, raw: string, conclusion: string) {
  const fingerprintValue = fingerprint(report.input_sha256)
  const sample = object(report.sample)
  const instrument = text(sample.instrument)
  const interval = text(sample.interval)
  const start = timestamp(sample.window_start_ms)
  const end = timestamp(sample.window_end_ms)
  const clock = timestamp(sample.clock_ms)
  if (start >= end || clock < end) throw new Error('backtest sample')
  const ruleVersions = {
    baseline: text(object(report.baseline).rule_version),
    variant: text(object(report.variant).rule_version),
  }
  const policy = object(report.execution_policy)
  const execution = text(policy.rule_version)
  const defaultCosts = { fee: cost(policy.fee_bps_per_fill), slippage: cost(policy.adverse_slippage_bps_per_fill) }

  function pair(data: Record<string, unknown>, start: number, end: number) {
    return ruleKeys.map((key) => ({ key, ...readBacktestRun(data[key], ruleVersions[key], start, end) }))
  }

  function window(value: unknown) {
    const fields = object(value)
    const start = timestamp(fields.start_ms)
    const end = timestamp(fields.end_exclusive_ms)
    if (start >= end || start % 86400000 || end % 86400000) throw new Error('backtest period')
    return { start, end, runs: pair(fields, start, end) }
  }

  function periodPair(value: unknown) {
    const fields = object(value)
    const research = window(fields.research)
    const validation = window(fields.validation)
    if (research.end > validation.start) throw new Error('backtest periods')
    return { research, validation }
  }

  const full = pair(report, start, clock)
  const periods = report.periods == null ? null : periodPair(report.periods)
  const bounds = periods ? [periods.research.start, periods.research.end, periods.validation.start, periods.validation.end] : null
  const scenarios: unknown = report.cost_sensitivity ?? []
  if (!Array.isArray(scenarios) || scenarios.length > 6 || (scenarios.length && !periods)) throw new Error('backtest costs')
  const groups = scenarios.map((value: unknown) => {
    const group = object(value)
    const costs = object(group.costs)
    const fee = cost(costs.fee_bps)
    const slippage = cost(costs.slippage_bps)
    const windows = periodPair(group.periods)
    if (!periods || windows.research.start !== periods.research.start || windows.research.end !== periods.research.end ||
        windows.validation.start !== periods.validation.start || windows.validation.end !== periods.validation.end) throw new Error('backtest scenario bounds')
    return { fee, slippage, periods: windows }
  })
  const costKeys = groups.map((group) => group.fee + ':' + group.slippage).sort()
  if (new Set(costKeys).size !== costKeys.length) throw new Error('duplicate costs')
  const id = JSON.stringify([backtestSchema, fingerprintValue, ruleVersions, canonicalPolicy(policy), bounds,
    periods ? canonicalPolicy(report.period_policy) : null, costKeys])
  return {
    kind: 'backtest' as const, id, raw, conclusion, version: backtestSchema,
    name: instrument + ' · ' + interval, fingerprint: fingerprintValue, execution, defaultCosts,
    full: { start, end, runs: full }, periods, groups,
  }
}

export function readRun(raw: string, conclusion = '') {
  const report = object(JSON.parse(raw.replace(/^\uFEFF/, '')))
  if (report.schema_version === backtestSchema) return readBacktest(report, raw, conclusion)
  return readExperimentRun(report, raw, conclusion)
}

function readExperimentRun(report: Record<string, unknown>, raw: string, conclusion: string) {
  const version = report.schema_version
  if (version !== researchReportSchema) throw new Error('report schema')
  const input = object(report.input_sha256)
  const archive = fingerprint(input.archive)
  const configuration = fingerprint(input.configuration)
  const experiment = readExperiment(report.experiment)
  if (report.sample_unit !== experiment.state.sampleUnit) throw new Error('report unit')
  const total = count(report.archive_snapshot_count)
  const filtered = count(report.filtered_snapshot_count)
  if (filtered > total) throw new Error('report count')

  const periods = object(report.periods)
  function readPeriod(key: 'research' | 'validation') {
    const period = object(periods[key])
    const bounds = experiment.utc_bounds[key]
    const samples = count(period.sample_count)
    const matching = count(period.matching_snapshot_count)
    const excluded = count(period.excluded_after_boundary_count)
    if (period.start_ms !== bounds.start_ms || period.end_exclusive_ms !== bounds.end_exclusive_ms ||
        !Array.isArray(period.sample_ids) || period.sample_ids.length !== samples ||
        period.sample_ids.some((id) => typeof id !== 'string' || !id) || new Set(period.sample_ids).size !== samples ||
        !Array.isArray(period.versions) || matching > filtered || samples + excluded > matching) throw new Error('report period')
    const rules = period.versions.map((item: unknown) => {
      const row = object(item)
      if (typeof row.rule_version !== 'string' || !row.rule_version) throw new Error('report rule')
      return { version: row.rule_version, count: count(row.sample_count) }
    })
    if (rules.reduce((sum, row) => sum + row.count, 0) !== samples) throw new Error('report rule count')
    return { dates: experiment.state.periods[key], samples, rules }
  }

  const research = readPeriod('research')
  const validation = readPeriod('validation')
  const rules = [...new Set([...research.rules, ...validation.rules].map((row) => row.version))].sort()
  if (!Array.isArray(report.rule_versions) ||
      JSON.stringify(report.rule_versions) !== JSON.stringify(rules)) throw new Error('report rules')
  const id = JSON.stringify([version, archive, configuration])
  return { kind: 'experiment' as const, id, raw, conclusion, version, archive, configuration, name: experiment.name, unit: experiment.state.sampleUnit, research, validation }
}

export function readRunRegistry(value: unknown) {
  if (!Array.isArray(value)) throw new Error('registry')
  const rows = new Map<string, ReturnType<typeof readRun>>()
  for (const stored of value) {
    const row = object(stored)
    if (typeof row.raw !== 'string' || typeof row.conclusion !== 'string' || row.conclusion.length > 5000) throw new Error('registry row')
    const run = readRun(row.raw, row.conclusion)
    if (!rows.has(run.id)) rows.set(run.id, run)
  }
  return [...rows.values()]
}
