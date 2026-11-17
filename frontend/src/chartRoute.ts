import { marketIntervals, type MarketInterval } from './api'
import { parseDisabledLayers, type CandidateLayer } from './candidateLayers'
import { parseIndicators, type IndicatorSetting } from './indicators'

export interface ReplayAnchor {
  instrument: string
  interval: MarketInterval
  open_ms: number
}

export interface ChartSelection {
  instrument: string
  interval: MarketInterval
  indicators?: IndicatorSetting[]
  disabledCandidateLayers?: CandidateLayer[]
}

export function isMarketInstrumentSymbol(symbol: string): boolean {
  return /^HL:TESTNET:(?:PERP:[A-Za-z0-9_.+]{1,24}|SPOT:[A-Za-z0-9_.+]{1,24}-[A-Za-z0-9_.+]{1,24})$/.test(symbol)
}

export function readDetachedChart(hash: string): ChartSelection | null {
  const [route, query] = hash.split('?', 2)
  if (route !== '#/market/chart') return null

  const params = new URLSearchParams(query)
  const instrument = params.get('instrument') ?? ''
  const interval = params.get('interval')
  if (!isMarketInstrumentSymbol(instrument)) return null
  if (!marketIntervals.includes(interval as MarketInterval)) return null
  const indicators = parseIndicators(params.get('indicators'))
  const disabledCandidateLayers = parseDisabledLayers(params.get('hideCandidates'))
  return {
    instrument, interval: interval as MarketInterval,
    ...(indicators.length ? { indicators } : {}),
    ...(disabledCandidateLayers.length ? { disabledCandidateLayers } : {}),
  }
}

export function detachedChartHash(selection: ChartSelection): string {
  const params = new URLSearchParams({
    instrument: selection.instrument,
    interval: selection.interval,
  })
  if (selection.indicators?.length) params.set('indicators', JSON.stringify(selection.indicators))
  if (selection.disabledCandidateLayers?.length) params.set('hideCandidates', selection.disabledCandidateLayers.join(','))
  return '#/market/chart?' + params
}
