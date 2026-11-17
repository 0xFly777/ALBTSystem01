<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import InstrumentPicker from './InstrumentPicker.vue'
import { createSystemApi, marketIntervals, type MarketInstrument, type MarketInterval, type ReplayFrame } from './api'
import CandleChart from './CandleChart.vue'
import IndicatorMenu from './IndicatorMenu.vue'
import CandidateLayerMenu from './CandidateLayerMenu.vue'
import ChannelEvidence from './ChannelEvidence.vue'
import { useChannelPatterns } from './useChannelPatterns'
import { parseDisabledLayers, type CandidateLayer } from './candidateLayers'
import { parseIndicators, type IndicatorSetting } from './indicators'
import { downloadJson } from './downloadJson'
import { replayCase, type ReplayCandidate } from './replayCase'
import type { ReplayAnchor } from './chartRoute'
import EntryEvidence from './EntryEvidence.vue'
import RangeEvidence from './RangeEvidence.vue'
import DoubleTurnEvidence from './DoubleTurnEvidence.vue'

const props = defineProps<{ instruments: MarketInstrument[]; anchor?: ReplayAnchor }>()
const { t, d } = useI18n()
const api = createSystemApi()
const instrument = ref(props.anchor?.instrument ?? '')
const interval = ref<MarketInterval>(props.anchor?.interval ?? '1m')
const frame = shallowRef<ReplayFrame>()
const playing = ref(false)
const busy = ref(false)
const exportVisibleCase = computed(() => busy.value || playing.value ? undefined : exportCase)
const speed = ref(1)
const showSwings = ref(true)
const selectedTurn = ref<number>()
const disabled = computed(() => disabledLayers.value)
const { wedges, flags, wedge, flag, selectedWedge, selectedFlag, resetChannelSelection } = useChannelPatterns(() => frame.value)
const channels = computed(() => [disabled.value.includes('wedges') ? undefined : wedge.value, disabled.value.includes('flags') ? undefined : flag.value])
const turns = computed(() => frame.value?.double_turns ?? [])
const doubleTurn = computed(() => turns.value.find((row) => row.second.open_ms === selectedTurn.value) ?? turns.value.at(-1))
const failure = ref<'expired' | 'anchorMissing' | 'error'>()
let request: AbortController | undefined
const layerKey = 'albt.replayCandidateLayers.v1'
const disabledLayers = ref<CandidateLayer[]>([])
try {
  disabledLayers.value = parseDisabledLayers(window.localStorage.getItem(layerKey))
} catch {
  // Keep the default layers when storage is unavailable.
}

function updateLayers(value: CandidateLayer[]) {
  disabledLayers.value = value
  try {
    window.localStorage.setItem(layerKey, value.join(','))
  } catch {
    // Keep the selection for this session.
  }
}
const indicatorKey = 'albt.replayIndicators.v1'

function loadIndicators() {
  try {
    return parseIndicators(window.localStorage.getItem(indicatorKey))
  } catch {
    return []
  }
}

const indicators = ref(loadIndicators())
function updateIndicators(value: IndicatorSetting[]) {
  indicators.value = value
  try {
    window.localStorage.setItem(indicatorKey, JSON.stringify(value))
  } catch {
    // Replay remains usable in windows with storage disabled.
  }
}

watch(() => props.instruments, (items) => {
  if (!instrument.value) instrument.value = items[0]?.symbol ?? ''
}, { immediate: true })

function reset() {
  request?.abort()
  request = undefined
  playing.value = false
  busy.value = false
  failure.value = undefined
  frame.value = undefined
  selectedTurn.value = undefined
  resetChannelSelection()
}

watch([instrument, interval], reset)
onUnmounted(reset)

async function load(action: (signal: AbortSignal) => Promise<ReplayFrame>, missing: 'expired' | 'anchorMissing' = 'expired') {
  request?.abort()
  const controller = new AbortController()
  request = controller
  busy.value = true
  failure.value = undefined
  try {
    const result = await action(controller.signal)
    if (controller.signal.aborted) return
    frame.value = result
    if (result.step >= result.total) playing.value = false
  } catch (cause) {
    if (controller.signal.aborted) return
    playing.value = false
    failure.value = cause instanceof Error && cause.message === '404' ? missing : 'error'
  } finally {
    if (request === controller) {
      request = undefined
      busy.value = false
    }
  }
}

function start(anchorOpen?: number) {
  reset()
  void load((signal) => api.createReplay({
    instrument: instrument.value, interval: interval.value, anchor_open_ms: anchorOpen,
  }, signal), anchorOpen === undefined ? 'expired' : 'anchorMissing')
}
onMounted(() => { if (props.anchor) start(props.anchor.open_ms) })

function exportCase(evidence: ReplayCandidate) {
  const record = frame.value && replayCase(frame.value, evidence)
  if (!record || busy.value || playing.value) return
  downloadJson(record, `replay-${record.pattern}-${record.candidate_open_ms}.json`)
}

function seek(step: number, manual = true) {
  const current = frame.value
  if (!current || step < 0 || step > current.total) return
  if (manual) playing.value = false
  void load((signal) => api.replayStep(current.id, step, signal))
}

watch([playing, speed, busy, frame], (_, __, onCleanup) => {
  const current = frame.value
  if (!playing.value || busy.value || !current || current.step >= current.total) return
  const timer = window.setTimeout(() => seek(current.step + 1, false), 1000 / speed.value)
  onCleanup(() => window.clearTimeout(timer))
})
</script>

<template>
  <section class="replay-panel" :aria-label="t('replay.title')">
    <h2>{{ t('replay.title') }} · {{ t('marketFeed.title') }}</h2>
    <div class="replay-controls">
      <InstrumentPicker v-model="instrument" :instruments="instruments" />
      <select v-model="interval" :aria-label="t('chartPane.interval')">
        <option v-for="intervalOption in marketIntervals" :key="intervalOption" :value="intervalOption">
          {{ t('chartPane.intervals.' + intervalOption) }}
        </option>
      </select>
      <button type="button" :aria-pressed="showSwings" @click="showSwings = !showSwings">{{ t('structure.overlay') }}</button>
      <button type="button" :disabled="!instrument" @click="start()">{{ t('replay.start') }}</button>
      <template v-if="frame?.total">
        <button type="button" :disabled="busy || !frame.step" @click="seek(frame.step - 1)">{{ t('replay.previous') }}</button>
        <button type="button" :disabled="!playing && (busy || frame.step === frame.total || failure === 'expired')" @click="playing = !playing">
          {{ t(playing ? 'replay.pause' : 'replay.play') }}
        </button>
        <button type="button" :disabled="busy || frame.step === frame.total" @click="seek(frame.step + 1)">{{ t('replay.next') }}</button>
        <select v-model.number="speed" :aria-label="t('replay.speed')">
          <option v-for="rate in [0.5, 1, 2, 4]" :key="rate" :value="rate">{{ rate }}×</option>
        </select>
      </template>
    </div>
    <div v-if="frame?.total" class="replay-progress">
      <label>
        {{ t('replay.progress', { step: frame.step, total: frame.total }) }}
        <input type="range" min="0" :max="frame.total" :value="frame.step"
          :aria-label="t('replay.seek')" @change="seek(Number(($event.target as HTMLInputElement).value))" />
      </label>
      <span v-if="frame.candles.length">
        {{ t('replay.anchorTime') }} {{ d(new Date(frame.candles[frame.candles.length - 1].open_ms), { dateStyle: 'short', timeStyle: 'short', timeZone: 'UTC' }) }} UTC
      </span>
      <span v-if="frame.clock_ms !== null">
        {{ t('replay.clock') }} {{ d(new Date(frame.clock_ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' }) }} UTC
      </span>
      <span v-if="frame.gaps.length">{{ t('chartPane.gap', { count: frame.gaps.reduce((count, gap) => count + gap.missing, 0) }) }}</span>
    </div>
    <p v-if="failure" role="alert">{{ t('replay.' + failure) }}</p>
    <EntryEvidence v-if="!disabled.includes('entries')" :candidates="frame?.candidates"
      :export-case="exportVisibleCase" />
    <RangeEvidence v-if="!disabled.includes('breakouts')" :events="frame?.range_breaks" :range="frame?.chart_range" :export-case="exportVisibleCase" />
    <DoubleTurnEvidence v-if="!disabled.includes('doubleTurns')" v-model="selectedTurn" :patterns="turns" :pattern="doubleTurn" :export-case="exportVisibleCase" />
    <ChannelEvidence v-if="wedge && !disabled.includes('wedges')" v-model="selectedWedge" :patterns="wedges" :pattern="wedge" :export-case="exportVisibleCase" />
    <ChannelEvidence v-if="flag && !disabled.includes('flags')" v-model="selectedFlag" :patterns="flags" :pattern="flag" :export-case="exportVisibleCase" />
    <IndicatorMenu :model-value="indicators" @update:model-value="updateIndicators" />
    <CandidateLayerMenu :model-value="disabledLayers" @update:model-value="updateLayers" />
    <div class="replay-chart">
      <CandleChart v-if="frame?.candles.length" :key="frame.id" :candles="frame.candles" :interval="frame.interval" :swings="showSwings ? frame.swings : undefined" :candidates="disabled.includes('entries') ? undefined : frame.candidates" :chart-range="disabled.includes('breakouts') ? undefined : frame.chart_range" :range-breaks="disabled.includes('breakouts') ? undefined : frame.range_breaks" :double-turn="disabled.includes('doubleTurns') ? undefined : doubleTurn" :channel-patterns="channels" :indicators="indicators" />
      <p v-else role="status">
        {{ t(busy ? 'chartPane.loading' : frame?.total ? 'replay.ready' : frame ? 'replay.empty' : 'replay.initial') }}
      </p>
    </div>
  </section>
</template>

<style scoped>
.replay-panel { padding: 12px; border: 1px solid var(--border); border-radius: 10px; background: var(--surface); }
.replay-controls, .replay-progress { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; margin-block: 10px; }
.replay-controls :is(button, select) { width: auto; min-height: 35px; padding: 5px 9px; border: 1px solid var(--control-border); border-radius: 6px; background: var(--surface-control); }
.replay-controls button[aria-pressed="true"] { color: var(--accent); background: var(--selected); }
.replay-progress label { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.replay-progress input { width: min(52vw, 240px); accent-color: var(--accent); }
.replay-chart { display: grid; position: relative; min-height: max(300px, calc(100dvh - 365px)); place-items: center; border-top: 1px solid var(--border); }
.replay-chart p { text-align: center; padding: 16px; color: var(--muted); }
</style>
