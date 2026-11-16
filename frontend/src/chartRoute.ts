import { marketIntervals, type MarketInterval } from './api'

export interface ChartSelection {
  instrument: string
  interval: MarketInterval
}

export function isMarketInstrumentSymbol(symbol: string): boolean {
  return /^HL:TESTNET:(?:PERP:[A-Z0-9]{1,24}|SPOT:[A-Z0-9]{1,24}-[A-Z0-9]{1,24})$/.test(symbol)
}

export function readDetachedChart(hash: string): ChartSelection | null {
  const [route, query] = hash.split('?', 2)
  if (route !== '#/market/chart') return null

  const params = new URLSearchParams(query)
  const instrument = params.get('instrument') ?? ''
  const interval = params.get('interval')
  if (!isMarketInstrumentSymbol(instrument)) return null
  if (!marketIntervals.includes(interval as MarketInterval)) return null
  return { instrument, interval: interval as MarketInterval }
}

export function detachedChartHash(selection: ChartSelection): string {
  return '#/market/chart?' + new URLSearchParams({
    instrument: selection.instrument,
    interval: selection.interval,
  })
}
