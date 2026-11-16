<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { createSystemApi, type MarketStatus } from './api'

const { t, d } = useI18n()
const api = createSystemApi()
const status = ref<MarketStatus>()
const error = ref(false)
const lastSync = computed(() => {
  const value = Math.max(0, ...(status.value?.instruments.map((row) => row.last_success_ms ?? 0) ?? []))
  return value > 0 ? new Date(value) : null
})
let timer: number | undefined
let active = false

async function refresh() {
  try {
    const result = await api.marketStatus()
    if (!active) return
    status.value = result
    error.value = false
  } catch {
    if (!active) return
    error.value = true
  } finally {
    if (active) timer = window.setTimeout(refresh, 15_000)
  }
}

onMounted(() => {
  active = true
  void refresh()
})
onUnmounted(() => {
  active = false
  window.clearTimeout(timer)
})
</script>

<template>
  <section :aria-label="t('marketFeed.title')">
    <h2>{{ t('marketFeed.title') }}</h2>
    <p>{{ t('marketFeed.description') }}</p>
    <p v-if="error" role="status">{{ t('marketFeed.unavailable') }}</p>
    <p v-else-if="!status" role="status">{{ t('marketFeed.loading') }}</p>
    <template v-else>
      <p role="status">{{ t('marketFeed.state.' + status.state) }}</p>
      <p v-if="status.transport">
        {{ t('marketFeed.transport.' + (status.transport === 'rest+websocket' ? 'streaming' : 'polling')) }}
      </p>
      <p v-if="lastSync !== null">
        {{ t('marketFeed.lastSync') }} {{ d(lastSync, { dateStyle: 'medium', timeStyle: 'medium', timeZone: 'UTC' }) }} UTC
      </p>
      <ul v-if="status.instruments.length" class="market-instruments">
        <li v-for="instrument in status.instruments" :key="instrument.symbol">
          <strong>{{ instrument.market === 'spot' ? instrument.base + '/' + instrument.quote : instrument.base }}</strong> · {{ t('marketFeed.kind.' + instrument.market) }}
          <div>{{ t('marketFeed.instrumentState.' + instrument.state) }}</div>
        </li>
      </ul>
      <p v-else-if="status.cached_instruments.length">{{ t('marketFeed.cached', { count: status.cached_instruments.length }) }}</p>
    </template>
  </section>
</template>

<style scoped>
.market-instruments {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr));
  gap: 0.75rem;
  padding: 0;
  list-style: none;
}
.market-instruments li {
  border: 1px solid var(--border);
  border-radius: 7px;
  padding: 0.75rem;
}
</style>
