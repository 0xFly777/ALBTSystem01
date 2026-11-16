import { afterEach, describe, expect, it, vi } from 'vitest'
import { limitSplit, loadChartLayout, parseChartLayout, saveChartLayout } from './chartLayout'

const bitcoin = { instrument: 'HL:TESTNET:PERP:BTC', interval: '1m' }
const ether = { instrument: 'HL:TESTNET:SPOT:UETH-USDC', interval: '4h' }

afterEach(() => vi.unstubAllGlobals())

describe('chart workspace layout', () => {
  it('preserves four selections when a smaller layout is selected', () => {
    const layout = parseChartLayout(JSON.stringify({
      count: 2, columns: 37, rows: 61, panes: [bitcoin, ether, ether, bitcoin],
    }))
    expect(layout).toEqual({
      count: 2, columns: 37, rows: 61, panes: [bitcoin, ether, ether, bitcoin],
    })
    expect(layout.panes[1]).not.toBe(layout.panes[2])
    const storage = new Map<string, string>()
    vi.stubGlobal('window', { localStorage: { setItem: storage.set.bind(storage), getItem: storage.get.bind(storage) } })
    saveChartLayout(layout)
    expect(loadChartLayout()).toEqual(layout)
  })

  it('restores valid fields alongside malformed fields', () => {
    const layout = parseChartLayout(JSON.stringify({
      count: 3, columns: 5, rows: 55,
      panes: [null, ether, { instrument: 'arbitrary', interval: 'wrong' }, { ...bitcoin, interval: 'wrong' }],
    }))
    expect(layout).toEqual({
      count: 1, columns: 50, rows: 55,
      panes: [{ instrument: '', interval: '1m' }, ether, { instrument: '', interval: '1m' }, bitcoin],
    })
  })

  it('falls back when storage is malformed or inaccessible', () => {
    expect(parseChartLayout('not JSON')).toEqual(parseChartLayout(null))
    vi.stubGlobal('window', { get localStorage() { throw new Error('Access denied') } })
    expect(loadChartLayout()).toEqual(parseChartLayout(null))
    expect(() => saveChartLayout(parseChartLayout(null))).not.toThrow()
  })

  it('keeps the split inside usable bounds', () => {
    expect([-5, 51.6, 101].map(limitSplit)).toEqual([30, 52, 70])
  })
})
