import type { ArchiveRow } from './archiveBackup'

export type SampleUnit = 'archived_replay_snapshot' | 'candidate'

type Snapshot = Pick<ArchiveRow, 'id' | 'instrument' | 'interval' | 'pattern' | 'open' | 'rule' | 'replayCoverage'>

export const candidateSelection = {
  identity: ['instrument', 'interval', 'pattern', 'candidate_open_ms', 'rule_version'],
  priority: ['consecutive_followup_bars_desc', 'revealed_bars_desc', 'clock_ms_desc', 'snapshot_id_asc'],
  scope: 'after_filters',
} as const

function prefers(incoming: Snapshot, current: Snapshot) {
  const a = incoming.replayCoverage
  const b = current.replayCoverage
  const coverage = a.followUp - b.followUp || a.step - b.step || a.clock - b.clock
  return coverage > 0 || (coverage === 0 && incoming.id < current.id)
}

export function selectSamples<T extends Snapshot>(rows: readonly T[], unit: SampleUnit): readonly T[] {
  if (unit === 'archived_replay_snapshot') return rows

  const byCandidate = new Map<string, T>()
  for (const row of rows) {
    const key = JSON.stringify([row.instrument, row.interval, row.pattern, row.open, row.rule])
    const current = byCandidate.get(key)
    if (!current || prefers(row, current)) byCandidate.set(key, row)
  }
  return [...byCandidate.values()]
}
