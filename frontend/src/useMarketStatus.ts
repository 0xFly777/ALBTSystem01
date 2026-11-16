import { computed, onMounted, onUnmounted, ref, shallowRef } from 'vue'
import { createSystemApi, type MarketDirectory, type MarketInstrument, type MarketStatus } from './api'

export function useMarketStatus() {
  const api = createSystemApi()
  const status = shallowRef<MarketStatus>()
  const error = ref(false)
  const directory = shallowRef<MarketDirectory>()
  let directoryTimer: number | undefined
  const controller = new AbortController()
  let timer: number | undefined

  const instruments = computed(() => {
    const active = new Map((status.value?.instruments ?? []).map((row) => [row.symbol, row]))
    const catalog = directory.value?.instruments ?? []
    const discovered = catalog.length ? catalog.map((row) => active.get(row.symbol) ?? { ...row, state: 'available' as const }) : [...active.values()]
    const known = new Set(discovered.map((row) => row.symbol))
    const cached = (status.value?.cached_instruments ?? [])
      .filter((symbol) => !known.has(symbol))
      .map((symbol): MarketInstrument => {
        const [, , kind, pair = ''] = symbol.split(':')
        const [base = pair, quote = 'USDC'] = pair.split('-')
        return {
          symbol, market: kind === 'SPOT' ? 'spot' : 'perpetual',
          base, quote, state: 'cached', last_success_ms: null, exchange_symbol: '',
        }
      })
    return [...discovered, ...cached]
  })

  async function refresh() {
    try {
      const result = await api.marketStatus(controller.signal)
      if (controller.signal.aborted) return
      status.value = result
      error.value = false
    } catch {
      if (!controller.signal.aborted) error.value = true
    } finally {
      if (!controller.signal.aborted) timer = window.setTimeout(refresh, 15_000)
    }
  }

  async function refreshDirectory() {
    try {
      const result = await api.marketDirectory(controller.signal)
      if (!controller.signal.aborted) directory.value = result
    } catch {
      // Live status and the cache remain available if directory discovery fails.
    } finally {
      if (!controller.signal.aborted) {
        directoryTimer = window.setTimeout(refreshDirectory, directory.value?.state === 'loading' || !directory.value ? 3000 : 120_000)
      }
    }
  }

  onMounted(() => {
    void refresh()
    void refreshDirectory()
  })
  onUnmounted(() => {
    controller.abort()
    window.clearTimeout(timer)
    window.clearTimeout(directoryTimer)
  })
  return { status, error, instruments }
}
