<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue'
import { ExternalLink, Minus, Plus, RotateCcw, MapPin } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { createSystemApi, marketIntervals, type MarketCandles, type MarketInstrument, type MarketInterval, type WatchState } from './api'
import CandleChart from './CandleChart.vue'
import IndicatorMenu from './IndicatorMenu.vue'
import CandidateLayerMenu from './CandidateLayerMenu.vue'
import ChannelEvidence from './ChannelEvidence.vue'
import { useChannelPatterns } from './useChannelPatterns'
import InstrumentPicker from './InstrumentPicker.vue'
import EntryEvidence from './EntryEvidence.vue'
import RangeEvidence from './RangeEvidence.vue'
import DoubleTurnEvidence from './DoubleTurnEvidence.vue'
import type { ChartSelection, ReplayAnchor } from './chartRoute'

const props = defineProps<{ selection: ChartSelection; instruments: MarketInstrument[]; detached?: boolean; collect?: boolean; suspended?: boolean }>()
const emit = defineEmits<{ change: [ChartSelection]; detach: []; replay: [ReplayAnchor] }>()
const { t, d, n } = useI18n()
const api = createSystemApi()
const replayPicker = ref(false)
const replayOpen = ref<number>()
const chart = ref<InstanceType<typeof CandleChart>>()
const data = shallowRef<MarketCandles>()
const error = ref(false)
const busy = ref(false)
const watchState = ref<WatchState>()
const showSwings = ref(true)
const selectedTurn = ref<number>()
const disabled = computed(() => props.selection.disabledCandidateLayers ?? [])
const { wedges, flags, wedge, flag, selectedWedge, selectedFlag, resetChannelSelection } = useChannelPatterns(() => data.value)
const channels = computed(() => [disabled.value.includes('wedges') ? undefined : wedge.value, disabled.value.includes('flags') ? undefined : flag.value])
const turns = computed(() => data.value?.double_turns ?? [])
const doubleTurn = computed(() => turns.value.find((row) => row.second.open_ms === selectedTurn.value) ?? turns.value.at(-1))
const selected = computed(() => props.instruments.find((item) => item.symbol === props.selection.instrument))
const replayCandles = computed(() => (data.value?.candles ?? []).filter((row) => row.closed).reverse())
function pickReplay(open: number) {
  if (replayPicker.value && replayCandles.value.some((row) => row.open_ms === open)) replayOpen.value = open
}
function toggleReplayPicker() {
  replayPicker.value = !replayPicker.value
  if (replayPicker.value) replayOpen.value = replayCandles.value[0]?.open_ms
}
function openReplay() {
  const open = replayOpen.value
  if (open === undefined || !replayCandles.value.some((row) => row.open_ms === open)) return
  emit('replay', { instrument: props.selection.instrument, interval: props.selection.interval, open_ms: open })
}
const lastCandle = computed(() => data.value?.candles.at(-1))
const missing = computed(() => data.value?.gaps.reduce((sum, gap) => sum + gap.missing, 0) ?? 0)
const evidenceCount = computed(() =>
  (disabled.value.includes('entries') ? 0 : data.value?.candidates?.length ?? 0)
  + (disabled.value.includes('breakouts') ? 0 : data.value?.range_breaks?.length ?? 0)
  + (disabled.value.includes('doubleTurns') ? 0 : turns.value.length)
  + (disabled.value.includes('wedges') ? 0 : wedges.value.length)
  + (disabled.value.includes('flags') ? 0 : flags.value.length),
)
const syncTime = computed(() => selected.value?.last_success_ms ?? lastCandle.value?.observed_ms)

watch([() => props.selection.instrument, () => props.selection.interval], ([instrument, interval], _, onCleanup) => {
  const controller = new AbortController()
  let timer: number | undefined
  replayPicker.value = false
  replayOpen.value = undefined
  data.value = undefined
  selectedTurn.value = undefined
  resetChannelSelection()
  error.value = false
  busy.value = !!instrument
  onCleanup(() => {
    controller.abort()
    window.clearTimeout(timer)
  })

  async function refresh() {
    if (props.suspended) {
      timer = window.setTimeout(refresh, 7000)
      return
    }
    try {
      const result = await api.marketCandles(instrument, interval, controller.signal, true)
      if (controller.signal.aborted || props.suspended) return
      data.value = result
      error.value = false
    } catch {
      if (!controller.signal.aborted) error.value = true
    } finally {
      if (!controller.signal.aborted) {
        busy.value = false
        timer = window.setTimeout(refresh, 7000)
      }
    }
  }

  if (instrument) void refresh()
}, { immediate: true })

watch([() => props.selection.instrument, () => props.collect !== false], ([instrument, collect], _, onCleanup) => {
  watchState.value = undefined
  if (!instrument || !collect) return
  const client = crypto.randomUUID()
  let stopped = false
  let timer: number | undefined
  let pending: Promise<void> | undefined

  async function renew() {
    try {
      const response = await api.watchMarket(client, instrument)
      if (!stopped) watchState.value = response.state
    } catch {
      if (!stopped) watchState.value = 'unavailable'
    } finally {
      if (!stopped) timer = window.setTimeout(refreshLease, watchState.value === 'selected' || watchState.value === 'disabled' ? 15_000 : 3000)
    }
  }

  function refreshLease() {
    pending = renew()
  }

  onCleanup(() => {
    stopped = true
    window.clearTimeout(timer)
    void pending?.then(() => api.releaseMarket(client)).catch(() => {
      // Closed browser windows leave a short server-side lease that expires automatically.
    })
  })
  refreshLease()
}, { immediate: true })

function changeInterval(event: Event) {
  emit('change', { ...props.selection, interval: (event.target as HTMLSelectElement).value as MarketInterval })
}

</script>

<template>
  <article class="chart-pane" :aria-label="t('chartPane.title')">
    <div class="chart-toolbar">
      <InstrumentPicker :model-value="selection.instrument" :instruments="instruments"
        @update:model-value="emit('change', { ...selection, instrument: $event })" />
      <select :aria-label="t('chartPane.interval')" :value="selection.interval" @change="changeInterval">
        <option v-for="interval in marketIntervals" :key="interval" :value="interval">{{ t('chartPane.intervals.' + interval) }}</option>
      </select>
      <div class="chart-tools">
        <IndicatorMenu :model-value="selection.indicators" @update:model-value="emit('change', { ...selection, indicators: $event })" />
        <CandidateLayerMenu :model-value="selection.disabledCandidateLayers" @update:model-value="emit('change', { ...selection, disabledCandidateLayers: $event })" />
      </div>
      <div class="chart-actions">
        <button type="button" :aria-label="t('chartPane.zoomIn')" :title="t('chartPane.zoomIn')" :disabled="!lastCandle" @click="chart?.zoomIn()"><Plus aria-hidden="true" /></button>
        <button type="button" :aria-label="t('chartPane.zoomOut')" :title="t('chartPane.zoomOut')" :disabled="!lastCandle" @click="chart?.zoomOut()"><Minus aria-hidden="true" /></button>
        <button type="button" :aria-label="t('chartPane.reset')" :title="t('chartPane.reset')" :disabled="!lastCandle" @click="chart?.reset()"><RotateCcw aria-hidden="true" /></button>
        <button v-if="!detached" type="button" :aria-label="t('chartPane.detach')" :title="t('chartPane.detach')" :disabled="!selection.instrument" @click="emit('detach')"><ExternalLink aria-hidden="true" /></button>
        <button type="button" :aria-label="t('structure.overlay')" :title="t('structure.overlay')" :aria-pressed="showSwings" @click="showSwings = !showSwings"><MapPin aria-hidden="true" /></button>
        <button type="button" class="replay-pick" :aria-expanded="replayPicker" :disabled="!replayCandles.length" @click="toggleReplayPicker">{{ t('replay.pickCandle') }}</button>
        <slot name="actions" />
      </div>
    </div>


    <div v-if="replayPicker" class="replay-picker">
      <label>{{ t('replay.anchorTime') }} <select v-model="replayOpen">
        <option v-for="row in replayCandles" :key="row.open_ms" :value="row.open_ms">
          {{ d(new Date(row.open_ms), { dateStyle: 'short', timeStyle: 'short', timeZone: 'UTC' }) }} UTC
        </option>
      </select></label>
      <button type="button" :disabled="!replayCandles.some((row) => row.open_ms === replayOpen)" @click="openReplay">{{ t('replay.openAnchor') }}</button>
    </div>
    <div class="chart-canvas">
      <CandleChart
        v-if="data?.candles.length"
        :key="selection.instrument + ':' + selection.interval"
        ref="chart" @candle-click="pickReplay" :candles="data.candles" :interval="selection.interval" :swings="showSwings ? data.swings : undefined" :candidates="disabled.includes('entries') ? undefined : data.candidates" :chart-range="disabled.includes('breakouts') ? undefined : data.chart_range" :range-breaks="disabled.includes('breakouts') ? undefined : data.range_breaks" :double-turn="disabled.includes('doubleTurns') ? undefined : doubleTurn" :channel-patterns="channels" :indicators="selection.indicators"
      />
      <p v-else class="chart-empty" role="status">
        {{ t(busy ? 'chartPane.loading' : error ? 'chartPane.error' : 'chartPane.empty') }}
      </p>
    </div>
    <details v-if="evidenceCount || (!disabled.includes('breakouts') && data?.chart_range)" class="chart-evidence">
      <summary>{{ t('workspace.chartEvidence') }} <span v-if="evidenceCount">· {{ evidenceCount }}</span></summary>
      <EntryEvidence v-if="!disabled.includes('entries')" :candidates="data?.candidates" />
      <RangeEvidence v-if="!disabled.includes('breakouts')" :events="data?.range_breaks" :range="data?.chart_range" />
      <DoubleTurnEvidence v-if="!disabled.includes('doubleTurns')" v-model="selectedTurn" :patterns="turns" :pattern="doubleTurn" />
      <ChannelEvidence v-if="wedge && !disabled.includes('wedges')" v-model="selectedWedge" :patterns="wedges" :pattern="wedge" />
      <ChannelEvidence v-if="flag && !disabled.includes('flags')" v-model="selectedFlag" :patterns="flags" :pattern="flag" />
    </details>
    <footer class="chart-footer">
      <span v-if="watchState && watchState !== 'selected'" role="status">{{ t('directory.watch.' + watchState) }}</span>
      <span v-if="error && lastCandle" role="status">{{ t('chartPane.cachedError') }}</span>
      <span v-if="selected && !error">{{ t('marketFeed.instrumentState.' + selected.state) }}</span>
      <span v-if="syncTime" :title="t('marketFeed.lastSync')">
        {{ d(new Date(syncTime), { dateStyle: 'short', timeStyle: 'short', timeZone: 'UTC' }) }} UTC
      </span>
      <span v-if="showSwings && data?.swings?.length">{{ t('structure.overlayCount', { count: data.swings.length }) }}</span>
      <span v-if="missing" role="status">{{ t('chartPane.gap', { count: n(missing) }) }}</span>
      <span v-if="lastCandle && !lastCandle.closed">{{ t('chartPane.forming') }}</span>

    </footer>
  </article>
</template>

<style scoped>
.replay-picker { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 5px 9px; }
.chart-pane {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-inline-size: 0;
  min-block-size: 0;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
  overflow: hidden;
}
.chart-toolbar, .chart-footer, .chart-actions, .chart-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
}
.chart-toolbar, .chart-footer { padding: 7px 9px; }
.chart-toolbar { border-bottom: 1px solid var(--border); }
.chart-evidence { max-height: 165px; overflow: auto; border-top: 1px solid var(--border); }
.chart-evidence summary { padding: 4px 9px; font-size: .82rem; }
.chart-evidence span { color: var(--muted); }
.chart-footer { border-top: 1px solid var(--border); color: var(--muted); font-size: 0.78rem; gap: 4px 12px; }

.chart-toolbar select { width: auto; min-width: 0; max-width: 100%; min-height: 29px; font-size: 12px; }
.chart-actions { margin-inline-start: auto; }
.chart-actions :is(button, a) {
  display: inline-grid;
  place-items: center;
  border: 1px solid var(--border);
  border-radius: 6px;
  color: inherit;
  background: transparent;
  width: 29px;
  height: 29px;
  cursor: pointer;
}
.chart-actions .replay-pick { width: auto; padding-inline: 6px; }
.chart-actions button[aria-expanded="true"], .chart-actions button[aria-pressed="true"] { color: var(--accent); background: var(--selected); }
.chart-actions button:disabled { cursor: default; opacity: 0.48; }
.chart-actions button:hover:not(:disabled) { background: var(--hover); }
.chart-actions svg { width: 16px; height: 16px; }
.chart-canvas { display: flex; position: relative; flex: 1; min-height: 100px; }
.chart-empty { margin: auto; padding: 12px; text-align: center; color: var(--muted); }

@media (max-width: 480px) {
  .chart-actions { margin-inline-start: 0; }
}
</style>
