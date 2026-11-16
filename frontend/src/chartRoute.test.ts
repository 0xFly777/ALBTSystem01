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
