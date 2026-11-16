<script setup lang="ts">
import { ref, shallowRef, watch, onUnmounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { createSystemApi, marketIntervals, type MarketInterval, type MarketStructure } from './api'
import { useMarketStatus } from './useMarketStatus'

const { t, d } = useI18n()
const { instruments, error: instrumentsError } = useMarketStatus()
const api = createSystemApi()
const instrument = ref('')
const interval = ref<MarketInterval>('1m')
const result = shallowRef<MarketStructure>()
const busy = ref(false)
const failed = ref(false)
let request: AbortController | undefined

watch(instruments, (items) => {
  if (!instrument.value) instrument.value = items[0]?.symbol ?? ''
})

async function refresh() {
  request?.abort()
  if (!instrument.value) return
  const controller = new AbortController()
  request = controller
  busy.value = true
  failed.value = false
  try {
    const response = await api.structure(instrument.value, interval.value, controller.signal)
    if (!controller.signal.aborted) result.value = response
  } catch {
    if (!controller.signal.aborted) failed.value = true
  } finally {
    if (!controller.signal.aborted) busy.value = false
  }
}

watch([instrument, interval], () => {
  result.value = undefined
  void refresh()
})
onUnmounted(() => request?.abort())
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })
</script>

<template>
  <section class="panel structure" :aria-label="t('structure.title')">
    <h2>{{ t('structure.title') }}</h2>
    <p class="source">{{ t('marketFeed.title') }} · {{ t('structure.closed') }}</p>
    <div class="controls">
      <select v-model="instrument" :aria-label="t('chartPane.instrument')">
        <option v-if="!instrument" value="" disabled>{{ t('chartPane.instrument') }}</option>
        <option v-for="row in instruments" :key="row.symbol" :value="row.symbol">
          {{ row.market === 'spot' ? row.base + '/' + row.quote : row.base }} · {{ t('marketFeed.kind.' + row.market) }}
        </option>
      </select>
      <select v-model="interval" :aria-label="t('chartPane.interval')">
        <option v-for="value in marketIntervals" :key="value" :value="value">{{ t('chartPane.intervals.' + value) }}</option>
      </select>
      <button type="button" :disabled="!instrument || busy" @click="refresh">{{ t('refresh') }}</button>
    </div>
    <p v-if="instrumentsError || failed" role="alert">{{ t('structure.error') }}</p>
    <p v-else-if="busy" role="status">{{ t('chartPane.loading') }}</p>
    <div v-if="result && !failed">
      <p class="result"><strong>{{ t('structure.state.' + result.state) }}</strong> · {{ t('structure.reason.' + result.reason) }}</p>
      <p>{{ t('structure.evidence', { count: result.bar_count, rule: result.rule_version }) }}</p>
      <p v-if="result.window_start_ms !== null && result.window_end_ms !== null">
        {{ utc(result.window_start_ms) }} – {{ utc(result.window_end_ms) }} UTC
      </p>
      <p v-if="result.bounds">{{ t('structure.bounds', result.bounds) }}</p>
      <div v-if="result.swings.length" class="table-scroll">
        <table>
          <caption>{{ t('structure.swings') }} (UTC)</caption>
          <thead><tr><th scope="col">{{ t('structure.kind') }}</th><th scope="col">{{ t('structure.price') }}</th><th scope="col">{{ t('structure.open') }}</th><th scope="col">{{ t('structure.confirmed') }}</th></tr></thead>
          <tbody>
            <tr v-for="swing in [...result.swings].reverse()" :key="swing.open_ms">
              <td>{{ t('structure.' + swing.kind) }}</td><td>{{ swing.price }}</td><td>{{ utc(swing.open_ms) }}</td><td>{{ utc(swing.confirmed_ms) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <p v-else-if="!instrument && !instrumentsError">{{ t('structure.empty') }}</p>
  </section>
</template>

<style scoped>
.structure { padding: 16px; }
.source { color: var(--muted); }
.controls { display: flex; flex-wrap: wrap; gap: 8px; margin-block: 12px; }
.controls :is(button, select) { width: auto; min-height: 35px; padding: 5px 9px; border: 1px solid var(--control-border); border-radius: 6px; background: var(--surface-control); }
.result { margin-block: 8px; }
.table-scroll { overflow: auto; margin-top: 14px; }
table { text-align: left; border-collapse: collapse; width: 100%; }
caption { text-align: left; font-weight: 600; margin-bottom: 6px; }
th, td { padding: 6px 8px; border-bottom: 1px solid var(--border); }
</style>
