import type { CandlestickData, IRange, UTCTimestamp, WhitespaceData } from 'lightweight-charts'
import type { MarketCandle, MarketInterval } from './api'

const minute = 60_000
export const intervalMs: Record<MarketInterval, number> = {
  '1m': minute, '5m': 5 * minute, '15m': 15 * minute,
  '1h': 60 * minute, '4h': 240 * minute, '1d': 1440 * minute,
}
const maxGapSlots = 12
type CandlePoint = CandlestickData<UTCTimestamp> & { closed: boolean }
type ChartPoint = CandlePoint | WhitespaceData<UTCTimestamp>

export function prepareCandles(candles: readonly MarketCandle[], interval: MarketInterval) {
  const points: ChartPoint[] = []
  const step = intervalMs[interval]
  let previous: number | undefined
  let precision = 2

  // The API returns unique, UTC-aligned candles in ascending order with exact decimal strings.
  for (const candle of candles) {
    const { open_ms: opened, closed } = candle
    const [open, high, low, close] = [candle.open, candle.high, candle.low, candle.close].map(Number)
    if (![open, high, low, close].every((value) => Number.isFinite(value) && value > 0)) continue

    if (previous !== undefined) {
      const missing = (opened - previous) / step - 1
      const slots = Math.min(missing, maxGapSlots)
      for (let slot = 0; slot < slots; slot++) {
        // Keep outages visible without turning years of missing data into millions of points.
        const offset = slots === missing ? slot : Math.round(slot * (missing - 1) / (slots - 1))
        points.push({ time: ((previous + (offset + 1) * step) / 1000) as UTCTimestamp })
      }
    }
    points.push({ time: (opened / 1000) as UTCTimestamp, open, high, low, close, closed })
    previous = opened

    for (const price of [candle.open, candle.high, candle.low, candle.close]) {
      precision = Math.max(precision, price.split('.')[1]?.length ?? 0)
    }
  }
  return { points, precision: Math.min(precision, 12) }
}

export function atLatest(range: IRange<number>, length: number) {
  return range.to >= length - 1.5
}

export function preserveTimeView(range: IRange<number>, before: ChartPoint[], after: ChartPoint[]) {
  // Keep following the forming candle only while the view still reaches the newest candle.
  let shift = after.length - before.length
  if (!atLatest(range, before.length)) {
    const nextIndex = new Map(after.map(({ time }, index) => [time, index]))
    const center = (range.from + range.to) / 2
    let nearest = Infinity
    for (let index = 0; index < before.length; index++) {
      const match = nextIndex.get(before[index].time)
      const distance = Math.abs(index - center)
      if (match === undefined || distance >= nearest) continue
      shift = match - index
      nearest = distance
    }
  }
  return { from: range.from + shift, to: range.to + shift }
}
