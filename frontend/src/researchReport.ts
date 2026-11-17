import { mergeArchive, readArchive } from './archiveBackup'
import { filterExperimentCases, readExperiment } from './caseExperiment'
import { periodPolicy, summarizePeriod } from './casePeriods'
import { candidateSelection } from './caseSampleUnit'
import { excursionPolicy } from './caseExcursion'

export const researchReportSchema = 'research-lab-report-v1'

export function researchReport(archive: unknown, configuration: unknown, fingerprints: { archive: string; configuration: string }) {
  const experiment = readExperiment(configuration)
  const { rows } = mergeArchive([], readArchive(archive))
  const visible = filterExperimentCases(rows, experiment.state)
  const unit = experiment.state.sampleUnit
  const periods = {
    research: summarizePeriod(visible, experiment.utc_bounds.research, unit),
    validation: summarizePeriod(visible, experiment.utc_bounds.validation, unit),
  }
  const ruleVersions = new Set([
    ...periods.research.versions.map((row) => row.rule_version),
    ...periods.validation.versions.map((row) => row.rule_version),
  ])
  return {
    schema_version: researchReportSchema,
    input_sha256: fingerprints,
    experiment,
    archive_snapshot_count: rows.length,
    filtered_snapshot_count: visible.length,
    sample_unit: unit,
    rule_versions: [...ruleVersions].sort(),
    candidate_selection: unit === 'candidate' ? candidateSelection : null,
    period_policy: periodPolicy,
    excursion_policy: excursionPolicy,
    periods,
  }
}

export async function readFrozenInput(file: File, maxBytes: number) {
  if (file.size > maxBytes) throw new Error('input size')
  const bytes = await file.arrayBuffer()
  const data: unknown = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes))
  const digest = await crypto.subtle.digest('SHA-256', bytes)
  const sha256 = Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('')
  return { data, sha256 }
}
