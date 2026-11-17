<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { MarketCandle } from './api'

const props = defineProps<{
  id: string
  instrument: string
  candles?: readonly MarketCandle[]
  observationMs?: number | null
  missing: number
  hasEvidence: boolean
}>()
const emit = defineEmits<{ close: [] }>()
const { t, d, n } = useI18n()
function close() {
  emit('close')
  document.querySelector<HTMLButtonElement>('button[aria-controls="' + CSS.escape(props.id) + '"]')?.focus()
}
const first = computed(() => props.candles?.[0])
const last = computed(() => props.candles?.at(-1))
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' }) + ' UTC'
</script>

<template>
  <aside :id="id" class="chart-details" :aria-label="t('chartContext.details')" @keydown.esc.stop="close">
    <header>
      <strong>{{ t('chartContext.details') }}</strong>
      <button type="button" @click="close">{{ t('chartContext.close') }}</button>
    </header>
    <section>
      <h3>{{ t('chartContext.data') }}</h3>
      <dl>
        <template v-if="instrument">
          <dt>{{ t('chartContext.instrument') }}</dt><dd>{{ instrument }}</dd>
        </template>
        <dt>{{ t('chartContext.candles') }}</dt><dd>{{ n(candles?.length ?? 0) }}</dd>
        <template v-if="first && last">
          <dt>{{ t('chartContext.window') }}</dt><dd>{{ utc(first.open_ms) }} — {{ utc(last.open_ms) }}</dd>
          <dt>{{ t('chartContext.lastCandle') }}</dt><dd>{{ t(last.closed ? 'chartContext.closed' : 'chartPane.forming') }}</dd>
        </template>
        <template v-if="observationMs != null">
          <dt>{{ t('chartContext.observation') }}</dt><dd>{{ utc(observationMs) }}</dd>
        </template>
        <dt>{{ t('chartContext.missing') }}</dt><dd>{{ n(missing) }}</dd>
      </dl>
      <slot name="data" />
    </section>
    <section>
      <h3>{{ t('workspace.chartEvidence') }}</h3>
      <slot v-if="hasEvidence" />
      <p v-else>{{ t('chartContext.noEvidence') }}</p>
    </section>
  </aside>
</template>

<style scoped>
.chart-details { position: absolute; inset-block: 0; inset-inline-end: 0; z-index: 3; width: min(100%, 340px); overflow: auto; background: var(--surface); border-inline-start: 1px solid var(--border); padding: 9px; text-align: start; font-size: .84rem; }
header { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
h3 { font-size: .9rem; margin: 8px 0 4px; }
section { margin-top: 8px; padding-top: 5px; border-top: 1px solid var(--border); }
dl { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 3px 8px; margin: 0; }
dd { margin: 0; overflow-wrap: anywhere; }
p { margin: 4px 0; }
</style>
