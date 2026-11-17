import { expect, it } from 'vitest'
import { casePeriods, dateBounds, summarizePeriod, withinDates } from './casePeriods'

it('uses inclusive UTC dates and rejects overlapping or reversed periods', () => {
  const research = { start: '2026-11-16', end: '2026-11-16' }
  const validation = { start: '2026-11-17', end: '2026-11-18' }
  const bounds = casePeriods(research, validation)
  expect(bounds?.research.end_exclusive_ms).toBe(Date.UTC(2026, 10, 17))
  expect(withinDates(Date.UTC(2026, 10, 17) - 1, bounds!.research)).toBe(true)
  expect(withinDates(Date.UTC(2026, 10, 17), bounds!.research)).toBe(false)
  expect(casePeriods(research, { ...validation, start: '2026-11-16' })).toBeUndefined()
  expect(casePeriods(validation, research)).toBeUndefined()
  expect(dateBounds({ start: '2026-02-30', end: '' })).toBeUndefined()
})

it('excludes snapshots revealing later candles before choosing a candidate representative', () => {
  const start = Date.UTC(2026, 10, 16)
  const end = Date.UTC(2026, 10, 17)
  const before = {
    id: 'early', instrument: 'BTC', interval: '1m' as const, pattern: 'H1', rule: 'v1', open: start,
    result: 'pending', evidence: {},
    excursion: { status: 'incomplete' as const },
    replayCoverage: { followUp: 1, step: 2, clock: end, end },
  }
  const after = { ...before, id: 'later', result: 'confirmed',
    replayCoverage: { followUp: 10, step: 11, clock: end + 60_000, end: end + 60_000 } }
  const period = summarizePeriod([before, after], { start_ms: start, end_exclusive_ms: end }, 'candidate')
  expect(period).toMatchObject({ matching_snapshot_count: 2, sample_count: 1, excluded_after_boundary_count: 1 })
  expect(period.versions[0].result_counts).toContainEqual({ result: 'pending', count: 1 })
})
