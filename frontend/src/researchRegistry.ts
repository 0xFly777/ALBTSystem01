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

export function readRun(raw: string, conclusion = '') {
  const report = object(JSON.parse(raw.replace(/^\uFEFF/, '')))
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
  return { id, raw, conclusion, version, archive, configuration, name: experiment.name, unit: experiment.state.sampleUnit, research, validation }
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
