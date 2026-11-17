import { expect, it } from 'vitest'
import type { MarketCandle } from './api'
import { chartState, marketIsStale } from './chartContext'

it('distinguishes loading, failures, coverage, and stale data', () => {
  expect(chartState({ loading: true, failed: false })).toBe('loading')
  expect(chartState({ loading: false, failed: true, coverage: true })).toBe('failed')
  expect(chartState({ loading: false, failed: false, coverage: false })).toBe('noCoverage')
  expect(chartState({ loading: false, failed: false, coverage: true, stale: true })).toBe('stale')
  expect(chartState({ loading: false, failed: false, coverage: true })).toBe('ready')
  expect(chartState({ loading: false, failed: false })).toBe('idle')
})

it('uses market-specific interval age or the collector status to mark stale data', () => {
  const closed: MarketCandle = { open_ms: 0, end_ms: 3_600_000, observed_ms: 3_600_000, closed: true,
    open: '1', high: '1', low: '1', close: '1', volume: '0' }
  expect(marketIsStale(closed, '1h', 'cached', 10_800_000)).toBe(false)
  expect(marketIsStale(closed, '1h', 'cached', 10_800_001)).toBe(true)
  expect(marketIsStale(closed, '1h', 'stale', 3_600_000)).toBe(true)
  expect(marketIsStale(undefined, '1h', 'stale', 10_800_000)).toBe(false)
})
