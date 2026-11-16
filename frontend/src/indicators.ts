import type { MarketCandle, MarketInterval } from './api'
import { intervalMs } from './candleData'

export const indicatorKinds = ['volume', 'sma', 'ema'] as const
export type IndicatorKind = typeof indicatorKinds[number]
export type IndicatorSetting = { kind: 'volume'; visible: boolean }
  | { kind: 'sma' | 'ema'; visible: boolean; period: number }

export const minPeriod = 2
export const maxPeriod = 200

export function defaultIndicator(kind: IndicatorKind): IndicatorSetting {
  return kind === 'volume' ? { kind, visible: true } : { kind, visible: true, period: 20 }
}

export function normalizeIndicators(value: unknown): IndicatorSetting[] {
  if (!Array.isArray(value)) return []
  const settings: IndicatorSetting[] = []
  for (const row of value.slice(0, 12)) {
    if (typeof row !== 'object' || row === null) continue
    const kind = row.kind as IndicatorKind
    if (!indicatorKinds.includes(kind) || settings.some((item) => item.kind === kind)) continue
    if (kind === 'volume') {
      settings.push({ kind, visible: row.visible !== false })
    } else {
      const period = Number.isInteger(row.period) && row.period >= minPeriod && row.period <= maxPeriod ? row.period : 20
      settings.push({ kind, visible: row.visible !== false, period })
    }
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
                              setting: Extract<IndicatorSetting, { period: number }>): Map<number, number> {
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
