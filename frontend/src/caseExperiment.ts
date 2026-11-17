import { casePeriods, dateBounds, withinDates, type DateRange } from './casePeriods'
import type { ArchiveRow } from './archiveBackup'
import type { SampleUnit } from './caseSampleUnit'

export const experimentSchema = 'research-case-experiment-v1'
export const experimentFilterKeys = ['instrument', 'interval', 'pattern', 'result', 'rule'] as const
export type ExperimentFilters = Record<typeof experimentFilterKeys[number], string>

export interface ExperimentState {
  filters: ExperimentFilters
  tags: string[]
  sampleUnit: SampleUnit
  candidateDates: DateRange
  periods: { research: DateRange; validation: DateRange }
}

export function experimentDocument(name: string, state: ExperimentState) {
  const title = name.trim()
  const bounds = casePeriods(state.periods.research, state.periods.validation)
  const candidateBounds = dateBounds(state.candidateDates)
  if (!title || title.length > 100 || !bounds || !candidateBounds) return
  return {
    schema_version: experimentSchema,
    name: title,
    state,
    utc_bounds: { candidate: candidateBounds, ...bounds },
  }
}

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('experiment')
  return value as Record<string, unknown>
}

function string(value: unknown): string {
  if (typeof value !== 'string') throw new Error('experiment')
  return value
}

function range(value: unknown): DateRange {
  const fields = object(value)
  return { start: string(fields.start), end: string(fields.end) }
}

export function readExperiment(value: unknown) {
  const fields = object(value)
  if (fields.schema_version !== experimentSchema) throw new Error('experiment schema')
  const state = object(fields.state)
  const rawFilters = object(state.filters)
  const periods = object(state.periods)
  const { sampleUnit, tags } = state
  if ((sampleUnit !== 'archived_replay_snapshot' && sampleUnit !== 'candidate') ||
      !Array.isArray(tags) || tags.some((tag: unknown) => typeof tag !== 'string' || !tag.trim())) throw new Error('experiment state')

  const filters = Object.fromEntries(experimentFilterKeys.map((key) => [key, string(rawFilters[key])])) as ExperimentFilters
  const document = experimentDocument(string(fields.name), {
    filters, tags: [...new Set<string>(tags)].sort(), sampleUnit,
    candidateDates: range(state.candidateDates),
    periods: { research: range(periods.research), validation: range(periods.validation) },
  })
  if (!document) throw new Error('experiment dates')
  const supplied = object(fields.utc_bounds)
  for (const key of ['candidate', 'research', 'validation'] as const) {
    const bounds = object(supplied[key])
    if (bounds.start_ms !== document.utc_bounds[key].start_ms ||
        bounds.end_exclusive_ms !== document.utc_bounds[key].end_exclusive_ms) throw new Error('experiment bounds')
  }
  return document
}


export function filterExperimentCases(rows: readonly ArchiveRow[], state: ExperimentState) {
  const bounds = dateBounds(state.candidateDates)
  if (!bounds) return []
  return rows.filter((row) =>
    withinDates(row.open, bounds) &&
    experimentFilterKeys.every((key) => !state.filters[key] || row[key] === state.filters[key]) &&
    state.tags.every((tag) => row.annotation?.tags.includes(tag)),
  ).sort((a, b) => b.open - a.open)
}
