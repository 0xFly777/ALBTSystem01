import type { MarketCandle, MarketInstrument, MarketInterval } from './api'
import { intervalMs } from './candleData'

export type ChartState = 'loading' | 'failed' | 'noCoverage' | 'stale' | 'ready' | 'idle'

export function chartState(input: {
  loading: boolean
  failed: boolean
  coverage?: boolean
  stale?: boolean
}): ChartState {
  if (input.loading) return 'loading'
  if (input.failed) return 'failed'
  if (input.coverage === undefined) return 'idle'
  if (!input.coverage) return 'noCoverage'
  return input.stale ? 'stale' : 'ready'
}

export function marketIsStale(latest: MarketCandle | undefined, interval: MarketInterval, state: MarketInstrument['state'] | undefined, now: number) {
  return latest !== undefined && (state === 'stale' || latest.end_ms + 2 * intervalMs[interval] < now)
}
