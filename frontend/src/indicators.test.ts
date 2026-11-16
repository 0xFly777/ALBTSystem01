import { describe, expect, it } from 'vitest'
import type { MarketCandle } from './api'
import { bollingerBands, macd, movingAverage, normalizeIndicators, parseIndicators, relativeStrength } from './indicators'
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

it('computes population bands and waits for warmup again after a gap', () => {
  const bands = bollingerBands(bars, '1m', 2, 2)
  expect(bands.middle.get(60_000)).toBe(3)
  expect(bands.upper.get(60_000)).toBe(5)
  expect(bands.lower.get(60_000)).toBe(1)
  expect(bands.middle.has(240_000)).toBe(false)
  expect(bands.middle.get(300_000)).toBe(9)
  expect(bollingerBands(bars.slice(0, 2), '1m', 2, 2).upper.get(60_000)).toBe(bands.upper.get(60_000))
})

it('applies Wilder RSI, including flat, one-way and gapped segments', () => {
  const data = [candle(0, 10), candle(1, 12), candle(2, 11), candle(3, 13), candle(5, 10), candle(6, 9), candle(7, 8)]
  const rsi = relativeStrength(data, '1m', 2)
  expect(rsi.get(120_000)).toBeCloseTo(200 / 3)
  expect(rsi.get(180_000)).toBeCloseTo(600 / 7)
  expect(rsi.has(360_000)).toBe(false)
  expect(rsi.get(420_000)).toBe(0)
  expect(relativeStrength([candle(0, 10), candle(1, 10), candle(2, 10)], '1m', 2).get(120_000)).toBe(50)
  expect(relativeStrength([candle(0, 10), candle(1, 11), candle(2, 12)], '1m', 2).get(120_000)).toBe(100)
})

it('seeds MACD and its signal separately and never uses later or missing candles', () => {
  const data = [candle(0, 1), candle(1, 2), candle(2, 3), candle(3, 4), candle(4, 6), candle(6, 8)]
  const setting = { kind: 'macd', visible: true, fast: 2, slow: 3, signal: 2 } as const
  const values = macd(data, '1m', setting)
  expect(values.line.get(120_000)).toBeCloseTo(0.5)
  expect(values.signal.has(120_000)).toBe(false)
  expect(values.signal.get(180_000)).toBeCloseTo(0.5)
  expect(values.histogram.get(240_000)).toBeCloseTo(1 / 18)
  expect(values.line.has(360_000)).toBe(false)
  const prefix = macd(data.slice(0, 4), '1m', setting)
  expect([...prefix.signal]).toEqual([...values.signal].slice(0, 1))
})

it('repairs malformed periods and preserves the new indicator options in detached charts', () => {
  const indicators = normalizeIndicators([
    { kind: 'bollinger', visible: true, period: 22, deviation: 2.5 },
    { kind: 'rsi', visible: false, period: 7 },
    { kind: 'macd', visible: true, fast: 30, slow: 20, signal: 5 },
  ])
  expect(indicators).toEqual([
    { kind: 'bollinger', visible: true, period: 22, deviation: 2.5 },
    { kind: 'rsi', visible: false, period: 7 },
    { kind: 'macd', visible: true, fast: 12, slow: 26, signal: 5 },
  ])
  const selection = { instrument: 'HL:TESTNET:PERP:BTC', interval: '1m', indicators } as const
  expect(readDetachedChart(detachedChartHash(selection))).toEqual(selection)
  expect(parseChartLayout(JSON.stringify({ panes: [selection] })).panes[0]).toEqual(selection)
})
