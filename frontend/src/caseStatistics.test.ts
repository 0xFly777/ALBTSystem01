import { expect, it } from 'vitest'
import { summarizeCases } from './caseStatistics'

it('groups snapshots by pattern and outcome and counts score band boundaries', () => {
  const rows = [
    { pattern: 'breakout', result: 'pending', evidence: { signal_bar_quality: { score: 0 }, context_score: { score: 19 } } },
    { pattern: 'breakout', result: 'failed_breakout', evidence: { signal_bar_quality: { score: 20 }, context_score: { score: 80 } } },
    { pattern: 'breakout', result: 'pending', evidence: { signal_bar_quality: { score: 100 }, context_score: { score: 79 } } },
    { pattern: 'H1', result: 'pending', evidence: { signal_bar_quality: { score: 40 } } },
  ]
  const { groups, total } = summarizeCases(rows)
  expect(total.sample_count).toBe(4)
  expect(total.without_outcome_count).toBe(3)
  expect(total.signal_bar_quality.bands.map(({ count }) => count)).toEqual([1, 1, 1, 0, 1])
  expect(total.signal_bar_quality.mean).toBe(40)
  expect(total.context_score.bands.map(({ count }) => count)).toEqual([1, 0, 0, 1, 1])
  expect(total.context_score.missing).toBe(1)
  expect(groups.map(({ pattern, result, sample_count }) => [pattern, result, sample_count])).toEqual([
    ['H1', 'pending', 1], ['breakout', 'failed_breakout', 1], ['breakout', 'pending', 2],
  ])
  expect(summarizeCases([]).total.signal_bar_quality.mean).toBeNull()
})
