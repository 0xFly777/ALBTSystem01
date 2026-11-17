import { expect, it } from 'vitest'
import { selectSamples } from './caseSampleUnit'

it('keeps each snapshot in snapshot mode and selects the most complete candidate after filtering', () => {
  const base = { id: 'a', instrument: 'BTC', interval: '1m' as const, pattern: 'H1', open: 60_000, rule: 'entry-v1',
    replayCoverage: { followUp: 2, step: 20, clock: 75, end: 75 } }
  const longer = { ...base, id: 'b', replayCoverage: { followUp: 10, step: 15, clock: 80, end: 80 } }
  const moreHistory = { ...longer, id: 'c', replayCoverage: { followUp: 10, step: 17, clock: 80, end: 80 } }
  const tie = { ...moreHistory, id: 'z' }
  const otherRule = { ...base, id: 'd', rule: 'entry-v2' }
  const rows = [base, longer, tie, moreHistory, otherRule]
  expect(selectSamples(rows, 'archived_replay_snapshot')).toBe(rows)
  expect(selectSamples(rows, 'candidate').map((row) => row.id)).toEqual(['c', 'd'])
  expect(selectSamples([base], 'candidate')).toEqual([base])
})
