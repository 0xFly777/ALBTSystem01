import { expect, it, vi } from 'vitest'
import { createSystemApi, type Config } from './api'

it('loads and saves preferences through the local session without resending safety fields', async () => {
  let stored: Config = { language: null, ai_output_language: 'follow', appearance: 'system' }
  const request = vi.fn<typeof fetch>(async (input, init) => {
    if (input === '/api/v1/session') return Response.json({ token: 'test-token' })
    expect(input).toBe('/api/v1/system/config')
    expect(init?.headers).toMatchObject({ Authorization: 'Bearer test-token' })
    if (init?.method === 'PATCH') {
      const values = JSON.parse(String(init.body)) as Partial<Config>
      expect(values).toEqual({ language: 'zh-CN', ai_output_language: 'en' })
      stored = { ...stored, ...values }
    }
    return Response.json(stored)
  })

  const api = createSystemApi(request)
  expect((await api.config()).language).toBeNull()
  await api.save({ language: 'zh-CN', ai_output_language: 'en' })
  expect(await api.config()).toEqual({ language: 'zh-CN', ai_output_language: 'en', appearance: 'system' })
  expect(request.mock.calls.filter(([path]) => path === '/api/v1/session')).toHaveLength(1)
})

it('refreshes an expired in-memory session and retries once', async () => {
  const request = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({ token: 'expired' }))
    .mockResolvedValueOnce(new Response(null, { status: 401 }))
    .mockResolvedValueOnce(Response.json({ token: 'renewed' }))
    .mockResolvedValueOnce(Response.json({ mode: 'PAPER', live_enabled: false, auto_execution_enabled: false }))

  const api = createSystemApi(request)
  expect(await api.status()).toMatchObject({ mode: 'PAPER', live_enabled: false, auto_execution_enabled: false })
  expect(request.mock.calls[3]?.[1]?.headers).toMatchObject({ Authorization: 'Bearer renewed' })
})

it('requests only the selected candles with a cancellable local session read', async () => {
  const signal = new AbortController().signal
  const request = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({ token: 'local' }))
    .mockResolvedValueOnce(Response.json({ candles: [], gaps: [] }))

  await createSystemApi(request).marketCandles('HL:TESTNET:SPOT:UETH-USDC', '15m', signal)
  expect(request.mock.calls[1]?.[0]).toBe('/api/v1/market/candles?instrument=HL%3ATESTNET%3ASPOT%3AUETH-USDC&interval=15m&limit=500')
  expect(request.mock.calls[1]?.[1]).toMatchObject({ method: 'GET', signal, headers: { Authorization: 'Bearer local' } })
})
