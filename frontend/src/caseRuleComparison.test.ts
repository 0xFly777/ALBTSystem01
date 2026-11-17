import { expect, it } from 'vitest'
import { compareCaseRules } from './caseRuleComparison'

it('only compares versions inside the same instrument, interval and pattern', () => {
  const scope = { instrument: 'BTC', interval: '1m' as const, pattern: 'H1' }
  const first = { ...scope, rule: 'entry-v1', result: 'pending', evidence: { signal_bar_quality: { score: 40 } } }
  const second = { ...scope, rule: 'entry-v2', result: 'confirmed', evidence: { context_score: { score: 60 } },
    excursion: { status: 'complete', direction: 'up', referencePrice: '100', mfe_percent: 2, mae_percent: 1 } as const }
  const samples = [first, second, { ...first, interval: '5m' as const }, { ...first, instrument: 'ETH' }, { ...first, pattern: 'H2' }]
  expect(compareCaseRules(samples, { ...scope, pattern: '' })).toEqual([])
  const [old, updated] = compareCaseRules(samples, scope)
  expect(old).toMatchObject({ rule_version: 'entry-v1', sample_count: 1, signal_bar_quality: { mean: 40 } })
  expect(old.result_counts).toContainEqual({ result: 'pending', count: 1 })
  expect(updated).toMatchObject({
    rule_version: 'entry-v2', sample_count: 1, context_score: { mean: 60 },
    excursion: { calculated_count: 1, mean_mfe_percent: 2, mean_mae_percent: 1 },
  })
  expect(updated.result_counts).toContainEqual({ result: 'confirmed', count: 1 })
})
