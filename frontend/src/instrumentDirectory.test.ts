import { expect, it } from 'vitest'
import type { MarketInstrument } from './api'
import { parseFavorites, searchInstruments } from './instrumentDirectory'
import { detachedChartHash, readDetachedChart } from './chartRoute'

const rows: MarketInstrument[] = [
  { symbol: 'HL:TESTNET:PERP:HYPE', market: 'perpetual', base: 'HYPE', quote: 'USDC', exchange_symbol: 'HYPE', state: 'available', last_success_ms: null },
  { symbol: 'HL:TESTNET:SPOT:HYPE-USDC', market: 'spot', base: 'HYPE', quote: 'USDC', exchange_symbol: '@1035', state: 'available', last_success_ms: null },
]

it('matches case-insensitive tokens, market kind and venue ID, and lists favorites first', () => {
  const stars = [rows[1].symbol]
  expect(searchInstruments(rows, 'hYpE', stars, false)).toEqual([rows[1], rows[0]])
  expect(searchInstruments(rows, 'hype perpetual', stars, false)).toEqual([rows[0]])
  expect(searchInstruments(rows, '@1035', stars, true)).toEqual([rows[1]])
  expect(searchInstruments(rows, 'HYPE/USDC 现货', stars, false)).toEqual([rows[1]])
  expect(searchInstruments(rows, 'HYPE perpetual', stars, true)).toEqual([])
})

it('rejects foreign identifiers without dropping valid custom punctuation', () => {
  const selection = { instrument: 'HL:TESTNET:PERP:ABC.1', interval: '5m' } as const
  expect(parseFavorites(JSON.stringify([selection.instrument, selection.instrument, 'HL:MAINNET:PERP:BTC']))).toEqual([selection.instrument])
  expect(readDetachedChart(detachedChartHash(selection))).toEqual(selection)
})
