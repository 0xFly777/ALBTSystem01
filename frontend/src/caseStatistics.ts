import type { ArchiveRow } from './archiveBackup'

type Sample = Pick<ArchiveRow, 'pattern' | 'result' | 'evidence'> & Partial<Pick<ArchiveRow, 'excursion'>>

const scoreBands = [
  { min: 0, max: 19 }, { min: 20, max: 39 }, { min: 40, max: 59 },
  { min: 60, max: 79 }, { min: 80, max: 100 },
] as const

function distribution(rows: readonly Sample[], key: 'signal_bar_quality' | 'context_score') {
  const bands = scoreBands.map((band) => ({ ...band, count: 0 }))
  let count = 0
  let sum = 0
  for (const row of rows) {
    const evidence = row.evidence[key]
    if (!evidence || typeof evidence !== 'object' || !('score' in evidence)) continue
    const score = evidence.score
    if (typeof score !== 'number' || !Number.isInteger(score) || score < 0 || score > 100) continue
    bands[Math.min(Math.floor(score / 20), bands.length - 1)].count++
    count++
    sum += score
  }
  return { count, missing: rows.length - count, mean: count ? sum / count : null, bands }
}

function describe(rows: readonly Sample[]) {
  const complete = rows.flatMap(({ excursion }) => excursion?.status === 'complete' ? [excursion] : [])
  const mean = (key: 'mfe_percent' | 'mae_percent') =>
    complete.length ? complete.reduce((sum, sample) => sum + sample[key] / complete.length, 0) : null
  return {
    sample_count: rows.length,
    excursion: {
      calculated_count: complete.length,
      unavailable_count: rows.length - complete.length,
      mean_mfe_percent: mean('mfe_percent'),
      mean_mae_percent: mean('mae_percent'),
    },
    without_outcome_count: rows.filter((row) => row.result === 'pending').length,
    signal_bar_quality: distribution(rows, 'signal_bar_quality'),
    context_score: distribution(rows, 'context_score'),
  }
}

export function summarizeCases(rows: readonly Sample[]) {
  const groups = new Map<string, Sample[]>()
  for (const row of rows) {
    const key = JSON.stringify([row.pattern, row.result])
    const group = groups.get(key) ?? []
    group.push(row)
    groups.set(key, group)
  }
  return {
    total: describe(rows),
    groups: [...groups.entries()].sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0)
      .map(([, group]) => ({ pattern: group[0].pattern, result: group[0].result, ...describe(group) })),
  }
}
