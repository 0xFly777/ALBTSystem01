import { describe, expect, it } from 'vitest'
import type { MarketCandle } from './api'
import { movingAverage, normalizeIndicators, parseIndicators } from './indicators'
import { parseChartLayout } from './chartLayout'
import { detachedChartHash, readDetachedChart } from './chartRoute'

const candle = (minute: number, price: number): MarketCandle => ({
  open_ms: minute * 60_000, end_ms: (minute + 1) * 60_000, observed_ms: (minute + 1) * 60_000,
  open: String(price), high: String(price), low: String(price), close: String(price), volume: '1', closed: true,
})
const bars = [candle(0, 2), candle(1, 4), candle(2, 9), candle(4, 8), candle(5, 10), candle(6, 4)]

describe('chart indicators', () => {
  it('calculates rolling SMA and restarts warmup after a gap', () => {
    const values = movingAverage(bars, '1m', { kind: 'sma', visible: true, period: 2 })
    expect([...values]).toEqual([[60_000, 3], [120_000, 6.5], [300_000, 9], [360_000, 7]])
  })

  it('seeds EMA from SMA and never revises prior steps using later prices', () => {
    const setting = { kind: 'ema', visible: true, period: 2 } as const
    const initial = movingAverage(bars.slice(0, 2), '1m', setting)
    const full = movingAverage(bars, '1m', setting)
    expect([...initial]).toEqual([[60_000, 3]])
    expect(full.get(60_000)).toBe(initial.get(60_000))
    expect(full.get(120_000)).toBeCloseTo(7)
    expect(full.has(240_000)).toBe(false)
    expect(full.get(300_000)).toBe(9)
    expect(full.get(360_000)).toBeCloseTo(17 / 3)
  })

  it('validates settings and preserves each chart and detached copy independently', () => {
    const indicators = normalizeIndicators([
      { kind: 'volume', visible: true }, { kind: 'sma', period: 5, visible: false },
      { kind: 'sma', period: 99 }, { kind: 'unknown' }, { kind: 'ema', period: '999' },
    ])
    expect(indicators).toEqual([
      { kind: 'volume', visible: true }, { kind: 'sma', visible: false, period: 5 },
      { kind: 'ema', visible: true, period: 20 },
    ])
    const selection = { instrument: 'HL:TESTNET:PERP:BTC', interval: '1m', indicators } as const
    const layout = parseChartLayout(JSON.stringify({ panes: [selection, { ...selection, indicators: [] }] }))
    expect(layout.panes[0]).toEqual(selection)
    expect(layout.panes[1].indicators).toBeUndefined()
    expect(readDetachedChart(detachedChartHash(selection))).toEqual(selection)
    expect(parseIndicators('garbled')).toEqual([])
  })
})
