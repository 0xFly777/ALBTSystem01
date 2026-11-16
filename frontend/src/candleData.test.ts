import { describe, expect, it } from 'vitest'
import type { MarketCandle } from './api'
import { prepareCandles, preserveTimeView } from './candleData'

const base = 1_700_000_100_000
const step = 300_000
const seconds = (index: number) => (base + index * step) / 1000

function candle(index: number, closed = true): MarketCandle {
  return {
    open_ms: base + index * step,
    end_ms: base + (index + 1) * step,
    open: '0.012345', high: '0.014', low: '0.011', close: '0.0125', volume: '1000',
    observed_ms: base + (index + 1) * step,
    closed,
  }
}

describe('candle data for the price chart', () => {
  it('plots real OHLC at UTC bucket times and keeps missing buckets empty', () => {
    const prepared = prepareCandles([candle(0), candle(3, false)], '5m')
    const ohlc = { open: 0.012345, high: 0.014, low: 0.011, close: 0.0125 }
    expect(prepared).toEqual({
      points: [
        { time: seconds(0), ...ohlc, closed: true },
        { time: seconds(1) },
        { time: seconds(2) },
        { time: seconds(3), ...ohlc, closed: false },
      ],
      precision: 6,
    })
  })

  it('keeps a long outage bounded while showing both ends of the missing period', () => {
    const { points } = prepareCandles([candle(0), candle(100_000)], '5m')
    const gap = points.slice(1, -1)
    expect(gap.length).toBe(12)
    expect(gap.at(0)).toEqual({ time: seconds(1) })
    expect(gap.at(-1)).toEqual({ time: seconds(99_999) })
    expect(gap.every((point) => !('open' in point))).toBe(true)
    expect(gap.every((point, index) => !index || point.time > gap[index - 1].time)).toBe(true)
  })

  it('preserves a panned window when the oldest candle rolls off a fixed response limit', () => {
    const before = prepareCandles([0, 1, 2, 3, 4, 5].map((index) => candle(index)), '5m').points
    const after = prepareCandles([1, 2, 3, 4, 5, 6].map((index) => candle(index)), '5m').points
    expect(preserveTimeView({ from: 1.2, to: 3.8 }, before, after)).toEqual({
      from: 1.2 - 1, to: 3.8 - 1,
    })
    expect(preserveTimeView({ from: 3, to: 6 }, before, after)).toEqual({ from: 3, to: 6 })
  })

  it('follows an appended candle while the chart is at the latest bar', () => {
    const before = prepareCandles([candle(0), candle(1, false)], '5m').points
    const after = prepareCandles([candle(0), candle(1), candle(2, false)], '5m').points
    expect(preserveTimeView({ from: -3, to: 2 }, before, after)).toEqual({ from: -2, to: 3 })
  })
})
