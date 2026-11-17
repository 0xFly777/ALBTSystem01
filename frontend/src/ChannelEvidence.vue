<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import CandidateScores from './CandidateScores.vue'
import type { ExportReplayCase } from './replayCase'
import EvidencePicker from './EvidencePicker.vue'
import type { ChannelPattern } from './api'

const props = defineProps<{ patterns: readonly ChannelPattern[]; pattern: ChannelPattern; exportCase?: ExportReplayCase }>()
const selection = defineModel<number>()
const { t, d } = useI18n()
const rows = computed(() => [...props.patterns].reverse())
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })
const shortPrice = (value: string) => Number(value).toPrecision(9)
</script>

<template>
  <details class="channel-evidence">
    <summary>{{ t('structure.channelKind.' + pattern.kind) }} · {{ t('structure.turnState.' + pattern.state) }} · {{ t('structure.channelEvidence') }}</summary>
    <EvidencePicker :selected="pattern.candidate_open_ms" :label="t('structure.channelEvidence')"
      :options="rows.map((row) => ({ key: row.candidate_open_ms, label: t('structure.channelKind.' + row.kind) + ' · ' + utc(row.candidate_open_ms) }))" @select="selection = $event" />
    <button v-if="exportCase" type="button" @click="exportCase(pattern)">{{ t('replay.exportCase') }}</button>
    <dl>
      <CandidateScores :quality="pattern.signal_bar_quality" :context-score="pattern.context_score" />
      <dt>{{ t('structure.turnCondition') }}</dt>
      <dd>{{ t('structure.' + (pattern.direction === 'up' ? 'closeAboveRail' : 'closeBelowRail')) }}</dd>
      <dt>{{ t('structure.available') }}</dt><dd>{{ utc(pattern.candidate_available_ms) }} UTC · {{ pattern.rule_version }}</dd>
      <template v-if="pattern.outcome_available_ms !== null">
        <dt>{{ t('structure.turnState.' + pattern.state) }}</dt>
        <dd>{{ t('structure.channelOutcome', { close: pattern.outcome_close, rail: shortPrice(pattern.outcome_line!) }) }} · {{ utc(pattern.outcome_available_ms) }} UTC</dd>
      </template>
      <dt>{{ t('structure.channelPivots') }}</dt>
      <dd v-for="(point, index) in pattern.pivots" :key="point.open_ms">
        {{ index + 1 }} · {{ t('structure.' + point.kind) }} {{ point.price }} · {{ utc(point.open_ms) }} UTC
      </dd>
    </dl>
  </details>
</template>

<style scoped>
.channel-evidence { padding: 5px 9px; max-height: 135px; overflow: auto; border-top: 1px solid var(--border); font-size: .86rem; }
summary { cursor: pointer; }
dl { margin: 6px 0; }
dt { font-weight: 600; }
dd { margin: 0 0 4px; }
</style>
