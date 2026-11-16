import type { MarketCandle, MarketInterval } from './api'
import { intervalMs } from './candleData'

export const indicatorKinds = ['volume', 'sma', 'ema', 'bollinger', 'rsi', 'macd'] as const
export type IndicatorKind = typeof indicatorKinds[number]
export type IndicatorSetting = { kind: 'volume'; visible: boolean }
  | { kind: 'sma' | 'ema'; visible: boolean; period: number }
  | { kind: 'bollinger'; visible: boolean; period: number; deviation: number }
  | { kind: 'rsi'; visible: boolean; period: number }
  | { kind: 'macd'; visible: boolean; fast: number; slow: number; signal: number }
type MovingAverageSetting = Extract<IndicatorSetting, { kind: 'sma' | 'ema' }>

export const minPeriod = 2
export const maxPeriod = 200

export function defaultIndicator(kind: IndicatorKind): IndicatorSetting {
  switch (kind) {
    case 'volume': return { kind, visible: true }
    case 'bollinger': return { kind, visible: true, period: 20, deviation: 2 }
    case 'rsi': return { kind, visible: true, period: 14 }
    case 'macd': return { kind, visible: true, fast: 12, slow: 26, signal: 9 }
    default: return { kind, visible: true, period: 20 }
  }
}

function validPeriod(value: unknown): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value >= minPeriod && value <= maxPeriod
}

export function normalizeIndicators(value: unknown): IndicatorSetting[] {
  if (!Array.isArray(value)) return []
  const settings: IndicatorSetting[] = []
  for (const row of value.slice(0, 12)) {
    if (typeof row !== 'object' || row === null) continue
    const kind = row.kind as IndicatorKind
    if (!indicatorKinds.includes(kind) || settings.some((item) => item.kind === kind)) continue
    const fallback = defaultIndicator(kind)
    fallback.visible = row.visible !== false
    if ('period' in fallback && validPeriod(row.period)) fallback.period = row.period
    if (fallback.kind === 'bollinger' && typeof row.deviation === 'number' && row.deviation >= 0.5 && row.deviation <= 5) {
      fallback.deviation = row.deviation
    }
    if (fallback.kind === 'macd') {
      if (validPeriod(row.fast) && validPeriod(row.slow) && row.fast < row.slow) {
        fallback.fast = row.fast
        fallback.slow = row.slow
      }
      if (validPeriod(row.signal)) fallback.signal = row.signal
    }
    settings.push(fallback)
  }
  return settings
}

export function parseIndicators(text: string | null): IndicatorSetting[] {
  if (!text || text.length > 1200) return []
  try {
    return normalizeIndicators(JSON.parse(text))
  } catch {
    return []
  }
}

export function movingAverage(candles: readonly MarketCandle[], interval: MarketInterval,
                              setting: MovingAverageSetting): Map<number, number> {
  const result = new Map<number, number>()
  const prices: number[] = []
  const period = setting.period
  const alpha = 2 / (period + 1)
  let previousTime: number | undefined
  let count = 0
  let sum = 0
  let ema = 0

  for (const candle of candles) {
    const value = Number(candle.close)
    const valid = Number.isFinite(value) && value > 0
    if ((previousTime !== undefined && candle.open_ms - previousTime !== intervalMs[interval]) || !valid) {
      count = 0
      sum = 0
      prices.length = 0
    }
    previousTime = candle.open_ms
    if (!valid) continue
    const index = count % period
    sum += value - (prices[index] ?? 0)
    prices[index] = value
    count++
    if (count < period) continue
    if (setting.kind === 'sma') result.set(candle.open_ms, sum / period)
    else {
      ema = count === period ? sum / period : value * alpha + ema * (1 - alpha)
      result.set(candle.open_ms, ema)
    }
  }
  return result
}

function* closeSegments(candles: readonly MarketCandle[], interval: MarketInterval) {
  let segment: { time: number; close: number }[] = []
  for (const candle of candles) {
    const close = Number(candle.close)
    const valid = Number.isFinite(close) && close > 0
    const last = segment.at(-1)
    if (last && (!valid || candle.open_ms - last.time !== intervalMs[interval])) {
      yield segment
      segment = []
    }
    if (valid) segment.push({ time: candle.open_ms, close })
  }
  if (segment.length) yield segment
}

export function bollingerBands(candles: readonly MarketCandle[], interval: MarketInterval, period: number, deviation: number) {
  const middle = new Map<number, number>()
  const upper = new Map<number, number>()
  const lower = new Map<number, number>()
  for (const segment of closeSegments(candles, interval)) {
    for (let i = period - 1; i < segment.length; i++) {
      const start = i + 1 - period
      let sum = 0
      for (let j = start; j <= i; j++) sum += segment[j].close
      const mean = sum / period
      let squares = 0
      for (let j = start; j <= i; j++) squares += (segment[j].close - mean) ** 2
      const width = deviation * Math.sqrt(squares / period)
      const time = segment[i].time
      middle.set(time, mean)
      upper.set(time, mean + width)
      lower.set(time, mean - width)
    }
  }
  return { middle, upper, lower }
}

export function relativeStrength(candles: readonly MarketCandle[], interval: MarketInterval, period: number) {
  const result = new Map<number, number>()
  for (const segment of closeSegments(candles, interval)) {
    let gain = 0
    let loss = 0
    for (let i = 1; i < segment.length; i++) {
      const change = segment[i].close - segment[i - 1].close
      const up = Math.max(change, 0)
      const down = Math.max(-change, 0)
      if (i <= period) {
        gain += up / period
        loss += down / period
      } else {
        gain = (gain * (period - 1) + up) / period
        loss = (loss * (period - 1) + down) / period
      }
      if (i >= period) result.set(segment[i].time, loss === 0 ? (gain === 0 ? 50 : 100) : 100 - 100 / (1 + gain / loss))
    }
  }
  return result
}

function ema(period: number) {
  let count = 0
  let value = 0
  const alpha = 2 / (period + 1)
  return (sample: number) => {
    count++
    if (count <= period) value += sample / period
    else value += alpha * (sample - value)
    return count < period ? undefined : value
  }
}

export function macd(candles: readonly MarketCandle[], interval: MarketInterval,
                     setting: Extract<IndicatorSetting, { kind: 'macd' }>) {
  const line = new Map<number, number>()
  const signal = new Map<number, number>()
  const histogram = new Map<number, number>()
  for (const segment of closeSegments(candles, interval)) {
    const fast = ema(setting.fast)
    const slow = ema(setting.slow)
    const smooth = ema(setting.signal)
    for (const { time, close } of segment) {
      const quick = fast(close)
      const long = slow(close)
      if (quick === undefined || long === undefined) continue
      const difference = quick - long
      line.set(time, difference)
      const average = smooth(difference)
      if (average === undefined) continue
      signal.set(time, average)
      histogram.set(time, difference - average)
    }
  }
  return { line, signal, histogram }
}
