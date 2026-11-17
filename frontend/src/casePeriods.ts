import type { ArchiveRow } from './archiveBackup'
import { selectSamples, type SampleUnit } from './caseSampleUnit'
import { summarizeRuleVersions } from './caseRuleComparison'

export const periodPolicy = {
  date_timezone: 'UTC',
  candidate_time: 'open_ms',
  require_snapshot_end_within_period: true,
} as const

export interface DateRange {
  start: string
  end: string
}

interface Bounds {
  start_ms: number | null
  end_exclusive_ms: number | null
}

function utcDay(value: string) {
  const ms = Date.parse(value + 'T00:00:00Z')
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || !Number.isFinite(ms) ||
      new Date(ms).toISOString().slice(0, 10) !== value) return NaN
  return ms
}

export function dateBounds(range: DateRange): Bounds | undefined {
  const start = range.start ? utcDay(range.start) : null
  const end = range.end ? utcDay(range.end) + 86_400_000 : null
  if (Number.isNaN(start) || Number.isNaN(end) || (start !== null && end !== null && start >= end)) return
  return { start_ms: start, end_exclusive_ms: end }
}

export function withinDates(open: number, bounds: Bounds) {
  return (bounds.start_ms === null || open >= bounds.start_ms) &&
    (bounds.end_exclusive_ms === null || open < bounds.end_exclusive_ms)
}

export function casePeriods(research: DateRange, validation: DateRange) {
  const early = dateBounds(research)
  const late = dateBounds(validation)
  if (!early || !late || early.start_ms === null || early.end_exclusive_ms === null ||
      late.start_ms === null || late.end_exclusive_ms === null || early.end_exclusive_ms > late.start_ms) return
  return {
    research: { start_ms: early.start_ms, end_exclusive_ms: early.end_exclusive_ms },
    validation: { start_ms: late.start_ms, end_exclusive_ms: late.end_exclusive_ms },
  }
}

type PeriodSample = Pick<ArchiveRow, 'id' | 'instrument' | 'interval' | 'pattern' | 'rule' | 'open' | 'result' | 'evidence' | 'excursion' | 'replayCoverage'>

export function summarizePeriod(rows: readonly PeriodSample[], bounds: Bounds, unit: SampleUnit) {
  const inPeriod = rows.filter((row) => withinDates(row.open, bounds))
  const cutoff = bounds.end_exclusive_ms
  const observable = inPeriod.filter((row) => cutoff === null || row.replayCoverage.end <= cutoff)
  const samples = selectSamples(observable, unit)
  return {
    ...bounds,
    matching_snapshot_count: inPeriod.length,
    excluded_after_boundary_count: inPeriod.length - observable.length,
    sample_count: samples.length,
    sample_ids: samples.map((row) => row.id).sort(),
    versions: summarizeRuleVersions(samples),
  }
}
