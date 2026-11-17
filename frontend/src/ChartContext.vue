<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { MarketInstrument, MarketInterval } from './api'
import type { ChartState } from './chartContext'

const props = defineProps<{
  instrument: string
  product?: MarketInstrument
  interval: MarketInterval
  mode: 'market' | 'replay'
  dataMs?: number
  state: ChartState
  missing: number
  detailsOpen: boolean
  detailsId: string
}>()
defineEmits<{ toggleDetails: [] }>()
const { t, d, n } = useI18n()
const market = computed(() => props.product?.market ?? (
  props.instrument.includes(':SPOT:') ? 'spot' : props.instrument.includes(':PERP:') ? 'perpetual' : undefined
))
const displaySymbol = computed(() => props.product?.base ?? props.instrument.split(':').at(-1))
</script>

<template>
  <header class="chart-context">
    <div class="context-main">
      <strong :title="instrument">{{ displaySymbol || t('chartContext.noInstrument') }}</strong>
      <span v-if="instrument">Hyperliquid Testnet</span>
      <span v-if="market">{{ t('chartContext.' + market) }}</span>
      <span>{{ t('chartPane.intervals.' + interval) }}</span>
      <span>{{ t('chartContext.' + mode) }}</span>
      <span v-if="dataMs !== undefined">
        {{ t('chartContext.dataTime') }} {{ d(new Date(dataMs), { dateStyle: 'short', timeStyle: 'short', timeZone: 'UTC' }) }} UTC
      </span>
    </div>
    <div class="context-controls">
      <div class="context-state" role="status">
        <span class="state-label" :data-state="state">{{ t('chartContext.state.' + state) }}</span>
        <span v-if="missing" class="state-label" data-state="gap">{{ t('chartContext.gaps', { count: n(missing) }) }}</span>
      </div>
      <button type="button" :aria-expanded="detailsOpen" :aria-controls="detailsId" @click="$emit('toggleDetails')">
        {{ t('chartContext.details') }}
      </button>
    </div>
  </header>
</template>

<style scoped>
.chart-context, .context-main, .context-controls, .context-state { display: flex; flex-wrap: wrap; align-items: center; gap: 5px 10px; min-width: 0; }
.chart-context { justify-content: space-between; padding: 7px 9px; border-bottom: 1px solid var(--border); font-size: .82rem; }
.context-main { color: var(--muted); }
.context-main strong { color: var(--text); font-size: .95rem; overflow-wrap: anywhere; }
.state-label { padding: 1px 6px; border: 1px solid var(--border); border-radius: 4px; }
.state-label[data-state=failed] { color: var(--chart-down, var(--text)); font-weight: 650; }
.state-label[data-state=stale], .state-label[data-state=gap] { font-weight: 650; }
button { padding: 3px 8px; color: inherit; background: var(--surface-control); border: 1px solid var(--control-border); border-radius: 5px; cursor: pointer; }
button[aria-expanded=true] { color: var(--accent); background: var(--selected); }
</style>
