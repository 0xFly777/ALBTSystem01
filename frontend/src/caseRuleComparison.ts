import type { ArchiveRow } from './archiveBackup'
import { summarizeCases } from './caseStatistics'

export const comparisonResults = ['pending', 'confirmed', 'invalidated', 'expired', 'failed_breakout'] as const

type ComparisonSample = Pick<ArchiveRow, 'instrument' | 'interval' | 'pattern' | 'rule' | 'result' | 'evidence'> &
  Partial<Pick<ArchiveRow, 'excursion'>>

export function compareCaseRules(rows: readonly ComparisonSample[], scope: Pick<ComparisonSample, 'instrument' | 'pattern'> & { interval: string }) {
  if (!(scope.instrument && scope.interval && scope.pattern)) return []
  return summarizeRuleVersions(rows.filter((row) =>
    row.instrument === scope.instrument && row.interval === scope.interval && row.pattern === scope.pattern,
  ))
}

export function summarizeRuleVersions(rows: readonly ComparisonSample[]) {
  const versions = new Map<string, ComparisonSample[]>()
  for (const row of rows) {
    const group = versions.get(row.rule) ?? []
    group.push(row)
    versions.set(row.rule, group)
  }
  return [...versions.entries()].sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0).map(([rule_version, samples]) => {
    const { total, groups } = summarizeCases(samples)
    const counts = new Map<string, number>()
    for (const group of groups) counts.set(group.result, (counts.get(group.result) ?? 0) + group.sample_count)
    return {
      rule_version,
      ...total,
      result_counts: comparisonResults.map((result) => ({ result, count: counts.get(result) ?? 0 })),
    }
  })
}
