import { computed, ref } from 'vue'
import type { MarketCandles } from './api'

export function useChannelPatterns(read: () => MarketCandles | undefined) {
  const selectedWedge = ref<number>()
  const selectedFlag = ref<number>()
  const wedges = computed(() => (read()?.channel_patterns ?? []).filter((row) => row.kind.endsWith('_wedge')))
  const flags = computed(() => (read()?.channel_patterns ?? []).filter((row) => row.kind.endsWith('_flag')))
  const wedge = computed(() => wedges.value.find((row) => row.candidate_open_ms === selectedWedge.value) ?? wedges.value.at(-1))
  const flag = computed(() => flags.value.find((row) => row.candidate_open_ms === selectedFlag.value) ?? flags.value.at(-1))

  function resetChannelSelection() {
    selectedWedge.value = undefined
    selectedFlag.value = undefined
  }

  return { wedges, flags, wedge, flag, selectedWedge, selectedFlag, resetChannelSelection }
}
