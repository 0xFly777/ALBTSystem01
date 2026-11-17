import type { ArchiveRow } from './archiveBackup'
import { summarizeCases } from './caseStatistics'

export const comparisonResults = ['pending', 'confirmed', 'invalidated', 'expired', 'failed_breakout'] as const

type ComparisonSample = Pick<ArchiveRow, 'instrument' | 'interval' | 'pattern' | 'rule' | 'result' | 'evidence'> &
  Partial<Pick<ArchiveRow, 'excursion'>>

export function compareCaseRules(rows: readonly ComparisonSample[], scope: Pick<ComparisonSample, 'instrument' | 'pattern'> & { interval: string }) {
  const versions = new Map<string, ComparisonSample[]>()
  if (!(scope.instrument && scope.interval && scope.pattern)) return []
  for (const row of rows) {
    if (row.instrument !== scope.instrument || row.interval !== scope.interval || row.pattern !== scope.pattern) continue
    const group = versions.get(row.rule) ?? []
    group.push(row)
    versions.set(row.rule, group)
  }
  return [...versions.keys()].sort().map((rule_version) => {
    const { total, groups } = summarizeCases(versions.get(rule_version)!)
    const counts = new Map(groups.map((group) => [group.result, group.sample_count]))
    return {
      rule_version,
      ...total,
      result_counts: comparisonResults.map((result) => ({ result, count: counts.get(result) ?? 0 })),
    }
  })
}
