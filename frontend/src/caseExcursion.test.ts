import { expect, it } from 'vitest'
import { measureExcursion } from './caseExcursion'

const interval = 60_000
const bars = Array.from({ length: 12 }, (_, index) => ({
  open: index * interval, end: (index + 1) * interval,
  close: '100', high: index === 11 ? '500' : index === 0 ? '150' : '103',
  low: index === 0 ? '50' : '98',
}))

it('uses exactly ten follow-up candles and reverses favorable and adverse moves for shorts', () => {
  expect(measureExcursion(bars, 0, interval, 'up')).toMatchObject({
    status: 'complete', referencePrice: '100', mfe_percent: 3, mae_percent: 2,
  })
  expect(measureExcursion(bars, 0, interval, 'down')).toMatchObject({
    status: 'complete', mfe_percent: 2, mae_percent: 3,
  })
})

it('keeps incomplete, gapped and invalid observations unavailable', () => {
  expect(measureExcursion(bars.slice(0, 10), 0, interval, 'up').status).toBe('incomplete')
  expect(measureExcursion(bars.filter((_, index) => index !== 4), 0, interval, 'up').status).toBe('gap')
  expect(measureExcursion([{ ...bars[0], close: '0' }, ...bars.slice(1)], 0, interval, 'up').status).toBe('price')
  expect(measureExcursion(bars, 0, interval, null).status).toBe('direction')
})
