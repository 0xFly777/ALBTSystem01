<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { EntryCandidate } from './api'

const props = defineProps<{ candidates?: readonly EntryCandidate[] }>()
const { t, d } = useI18n()
const selected = ref<number>()
const rows = computed(() => [...(props.candidates ?? [])].reverse())
const evidence = computed(() => rows.value.find((row) => row.open_ms === selected.value) ?? rows.value[0])
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })
</script>

<template>
  <details v-if="evidence" class="candidate-evidence">
    <summary>{{ t('structure.candidateCount', { count: rows.length }) }}</summary>
    <select :value="evidence.open_ms" :aria-label="t('structure.candidate')" @change="selected = Number(($event.target as HTMLSelectElement).value)">
      <option v-for="row in rows" :key="row.open_ms" :value="row.open_ms">{{ row.code }} · {{ utc(row.open_ms) }} UTC</option>
    </select>
    <dl>
      <dt>{{ t('structure.candidate') }}</dt><dd>{{ evidence.code }} · {{ t('structure.state.' + evidence.context) }} · {{ evidence.rule_version }}</dd>
      <dt>{{ t('structure.trigger') }}</dt><dd>{{ evidence.observed_price }} {{ evidence.context === 'uptrend' ? '>' : '<' }} {{ evidence.trigger_price }} · {{ utc(evidence.previous_open_ms) }} UTC</dd>
      <dt>{{ t('structure.pullback') }}</dt><dd>{{ utc(evidence.pullback_open_ms) }} UTC</dd>
      <template v-if="evidence.rearm_open_ms !== null">
        <dt>{{ t('structure.rearm') }}</dt><dd>{{ utc(evidence.rearm_open_ms) }} UTC</dd>
      </template>
      <dt>{{ t('structure.available') }}</dt><dd>{{ utc(evidence.available_ms) }} UTC</dd>
      <dt>{{ t('structure.swings') }}</dt>
      <dd v-for="swing in evidence.context_swings" :key="swing.open_ms">
        {{ t('structure.' + swing.kind) }} {{ swing.price }} · {{ utc(swing.open_ms) }} UTC
      </dd>
    </dl>
  </details>
</template>

<style scoped>
.candidate-evidence { padding: 5px 9px; max-height: 150px; overflow: auto; border-top: 1px solid var(--border); font-size: 0.86rem; }
summary { cursor: pointer; }
select { width: auto; max-width: 100%; margin-top: 4px; }
dl { margin: 6px 0; }
dt { font-weight: 600; }
dd { margin: 0 0 4px; }
</style>
