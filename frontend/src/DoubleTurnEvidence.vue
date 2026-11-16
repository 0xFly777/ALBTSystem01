<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { DoubleTurn } from './api'

const props = defineProps<{ patterns?: readonly DoubleTurn[]; pattern?: DoubleTurn }>()
const selection = defineModel<number>()
const { t, d } = useI18n()
const rows = computed(() => [...(props.patterns ?? [])].reverse())
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })
</script>

<template>
  <details v-if="pattern" class="turn-evidence">
    <summary>{{ t('structure.turnKind.' + pattern.kind) }} · {{ t('structure.turnState.' + pattern.state) }} · {{ t('structure.turnEvidence') }}</summary>
    <select :value="pattern.second.open_ms" :aria-label="t('structure.turnEvidence')" @change="selection = Number(($event.target as HTMLSelectElement).value)">
      <option v-for="row in rows" :key="row.second.open_ms" :value="row.second.open_ms">
        {{ t('structure.turnKind.' + row.kind) }} · {{ utc(row.second.open_ms) }} UTC
      </option>
    </select>
    <dl>
      <dt>{{ t('structure.turnFirst') }}</dt><dd>{{ pattern.first.price }} · {{ utc(pattern.first.open_ms) }} UTC</dd>
      <dt>{{ t('structure.turnSecond') }}</dt><dd>{{ pattern.second.price }} · {{ utc(pattern.second.open_ms) }} UTC</dd>
      <dt>{{ t('structure.neckline') }}</dt><dd>{{ pattern.neckline.price }} · {{ utc(pattern.neckline.open_ms) }} UTC</dd>
      <dt>{{ t('structure.turnCondition') }}</dt>
      <dd>{{ t('structure.' + (pattern.kind === 'double_top' ? 'confirmBelow' : 'confirmAbove'), { price: pattern.neckline.price }) }}</dd>
      <dt>{{ t('structure.available') }}</dt><dd>{{ utc(pattern.candidate_available_ms) }} UTC · {{ pattern.rule_version }}</dd>
      <template v-if="pattern.outcome_available_ms !== null">
        <dt>{{ t('structure.turnState.' + pattern.state) }}</dt><dd>{{ pattern.outcome_close }} · {{ utc(pattern.outcome_available_ms) }} UTC</dd>
      </template>
    </dl>
  </details>
</template>

<style scoped>
.turn-evidence { padding: 5px 9px; max-height: 135px; overflow: auto; border-top: 1px solid var(--border); font-size: 0.86rem; }
summary { cursor: pointer; }
select { width: auto; max-width: 100%; margin-top: 4px; }
dl { margin: 6px 0; }
dt { font-weight: 600; }
dd { margin: 0 0 4px; }
</style>
