<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { ChartRange, RangeBreak } from './api'

const props = defineProps<{ events?: readonly RangeBreak[]; range?: ChartRange | null }>()
const { t, d } = useI18n()
const selected = ref<number>()
const rows = computed(() => [...(props.events ?? [])].reverse())
const evidence = computed(() => rows.value.find((row) => row.open_ms === selected.value) ?? rows.value[0])
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })
</script>

<template>
  <div v-if="range || evidence" class="range-evidence">
    <p v-if="range">{{ t('structure.rangeKinds.' + range.kind) }} · {{ range.low }} – {{ range.high }}</p>
    <details v-if="evidence">
      <summary>{{ t('structure.breakCount', { count: rows.length }) }}</summary>
      <select :aria-label="t('structure.breakEvidence')" :value="evidence.open_ms" @change="selected = Number(($event.target as HTMLSelectElement).value)">
        <option v-for="row in rows" :key="row.open_ms" :value="row.open_ms">
          {{ t('structure.breakKind.' + row.kind) }} · {{ t('structure.breakDirection.' + row.direction) }} · {{ utc(row.open_ms) }} UTC
        </option>
      </select>
      <dl>
        <dt>{{ t('structure.bounds', { low: evidence.low, high: evidence.high }) }}</dt>
        <dd>{{ t('structure.breakPrice', { before: evidence.previous_close, close: evidence.breakout_close }) }} · {{ utc(evidence.breakout_open_ms) }} UTC</dd>
        <template v-if="evidence.kind === 'failed_breakout'">
          <dt>{{ t('structure.reentry', { count: evidence.bars_since_break, close: evidence.close }) }}</dt>
          <dd>{{ utc(evidence.open_ms) }} UTC</dd>
        </template>
        <dt>{{ t('structure.available') }}</dt><dd>{{ utc(evidence.available_ms) }} UTC · {{ evidence.rule_version }}</dd>
        <dt>{{ t('structure.swings') }}</dt>
        <dd v-for="row in evidence.context_swings" :key="row.open_ms">{{ t('structure.' + row.kind) }} {{ row.price }} · {{ utc(row.confirmed_ms) }} UTC</dd>
      </dl>
    </details>
  </div>
</template>

<style scoped>
.range-evidence { padding: 4px 9px; max-height: 135px; overflow: auto; border-top: 1px solid var(--border); font-size: 0.86rem; }
summary { cursor: pointer; }
select { width: auto; max-width: 100%; margin-top: 4px; }
dl { margin: 6px 0; }
dt { font-weight: 600; }
dd { margin: 0 0 4px; }
</style>
