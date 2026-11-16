import { describe, expect, it } from 'vitest'
import { detachedChartHash, readDetachedChart } from './chartRoute'

describe('detached chart route', () => {
  it('round-trips a market instrument and time frame', () => {
    const selection = { instrument: 'HL:TESTNET:SPOT:UETH-USDC', interval: '15m' } as const
    expect(readDetachedChart(detachedChartHash(selection))).toEqual(selection)
  })

  it('rejects non-market paths, Mainnet IDs, and unsupported intervals', () => {
    expect(readDetachedChart('#/market')).toBeNull()
    expect(readDetachedChart('#/market/chart?instrument=HL:MAINNET:PERP:BTC&interval=5m')).toBeNull()
    expect(readDetachedChart('#/market/chart?instrument=HL:TESTNET:PERP:BTC&interval=2h')).toBeNull()
  })
})

it('round-trips pane-specific hidden candidate layers including all layers disabled', () => {
  const selection = {
    instrument: 'HL:TESTNET:PERP:BTC', interval: '1m',
    disabledCandidateLayers: ['entries', 'breakouts', 'doubleTurns', 'wedges', 'flags'],
  } as const
  const options = { ...selection, disabledCandidateLayers: [...selection.disabledCandidateLayers] }
  expect(readDetachedChart(detachedChartHash(options))).toEqual(options)
  const hash = detachedChartHash(options) + ',wedges,unknown'
  expect(readDetachedChart(hash)).toEqual(options)
})
