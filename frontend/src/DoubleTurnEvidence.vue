<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import CandidateScores from './CandidateScores.vue'
import type { ExportReplayCase } from './replayCase'
import EvidencePicker from './EvidencePicker.vue'
import type { DoubleTurn } from './api'

const props = defineProps<{ patterns?: readonly DoubleTurn[]; pattern?: DoubleTurn; exportCase?: ExportReplayCase }>()
const selection = defineModel<number>()
const { t, d } = useI18n()
const rows = computed(() => [...(props.patterns ?? [])].reverse())
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })
</script>

<template>
  <details v-if="pattern" class="turn-evidence">
    <summary>{{ t('structure.turnKind.' + pattern.kind) }} · {{ t('structure.turnState.' + pattern.state) }} · {{ t('structure.turnEvidence') }}</summary>
    <EvidencePicker :selected="pattern.second.open_ms" :label="t('structure.turnEvidence')"
      :options="rows.map((row) => ({ key: row.second.open_ms, label: t('structure.turnKind.' + row.kind) + ' · ' + utc(row.second.open_ms) }))" @select="selection = $event" />
    <button v-if="exportCase" type="button" @click="exportCase(pattern)">{{ t('replay.exportCase') }}</button>
    <dl>
      <CandidateScores :quality="pattern.signal_bar_quality" :context-score="pattern.context_score" />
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
dl { margin: 6px 0; }
dt { font-weight: 600; }
dd { margin: 0 0 4px; }
</style>
