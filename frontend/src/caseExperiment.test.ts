import { expect, it } from 'vitest'
import { experimentDocument, readExperiment, type ExperimentState } from './caseExperiment'

const state: ExperimentState = {
  filters: { instrument: 'BTC', interval: '1m', pattern: 'H1', result: '', rule: 'entry-count-v1' },
  tags: ['review'],
  sampleUnit: 'candidate',
  candidateDates: { start: '2026-11-01', end: '2026-11-30' },
  periods: {
    research: { start: '2026-11-01', end: '2026-11-10' },
    validation: { start: '2026-11-11', end: '2026-11-20' },
  },
}

it('round trips a named configuration and its canonical UTC boundaries', () => {
  const configuration = experimentDocument(' Replay test ', state)
  const restored = readExperiment(JSON.parse(JSON.stringify(configuration)))
  expect(restored.name).toBe('Replay test')
  expect(restored.state).toEqual(state)
  expect(restored.utc_bounds.research.end_exclusive_ms).toBe(Date.UTC(2026, 10, 11))
  expect(restored.utc_bounds.validation.start_ms).toBe(Date.UTC(2026, 10, 11))
})

it('rejects overlapping periods and inconsistent exported bounds', () => {
  expect(experimentDocument('overlap', { ...state, periods: { ...state.periods, validation: state.periods.research } })).toBeUndefined()
  const config = experimentDocument('valid', state)!
  config.utc_bounds.research.end_exclusive_ms = 0
  expect(() => readExperiment(config)).toThrow('experiment bounds')
})
