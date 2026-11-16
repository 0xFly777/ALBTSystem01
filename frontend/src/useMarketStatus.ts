import { computed, onMounted, onUnmounted, ref, shallowRef } from 'vue'
import { createSystemApi, type MarketInstrument, type MarketStatus } from './api'

export function useMarketStatus() {
  const api = createSystemApi()
  const status = shallowRef<MarketStatus>()
  const error = ref(false)
  const controller = new AbortController()
  let timer: number | undefined

  const instruments = computed(() => {
    const discovered = status.value?.instruments ?? []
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

  onMounted(() => void refresh())
  onUnmounted(() => {
    controller.abort()
    window.clearTimeout(timer)
  })
  return { status, error, instruments }
}
