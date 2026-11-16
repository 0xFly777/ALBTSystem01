<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { CandidateContextScore, SignalBarQuality } from './api'

defineProps<{ quality?: SignalBarQuality; contextScore?: CandidateContextScore }>()
const { t, d } = useI18n()
</script>

<template>
  <template v-if="quality">
    <dt>{{ t('structure.signalBarQuality') }} · {{ quality.score }}/100</dt>
    <dd>{{ d(new Date(quality.open_ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' }) }} UTC · {{ t('structure.breakDirection.' + quality.direction) }} · {{ quality.rule_version }}</dd>
    <dt>{{ t('structure.signalBarBody') }}</dt><dd>{{ quality.body }}/50</dd>
    <dt>{{ t('structure.signalBarClose') }}</dt><dd>{{ quality.close_position }}/30</dd>
    <dt>{{ t('structure.signalBarWick') }}</dt><dd>{{ quality.rejection_wick }}/20</dd>
  </template>
  <template v-if="contextScore">
    <dt>{{ t('structure.contextScore') }} · {{ contextScore.score }}/100</dt>
    <dd>{{ contextScore.rule_version }}</dd>
    <dt>{{ t('structure.contextFit') }} · {{ contextScore.state_points }}/40</dt>
    <dd>{{ t('structure.contextStates', {
      state: t('structure.state.' + contextScore.state),
      expected: t('structure.state.' + contextScore.expected_state),
    }) }}</dd>
    <dt>{{ t('structure.contextPosition') }} · {{ contextScore.position_points }}/30</dt>
    <dd>{{ t('structure.contextPositionDetails', {
      close: contextScore.close, low: contextScore.low, high: contextScore.high, percent: contextScore.position_percent,
    }) }}</dd>
    <dt>{{ t('structure.contextDistance') }} · {{ contextScore.distance_points }}/30</dt>
    <dd>{{ t('structure.contextDistanceDetails', { trigger: contextScore.trigger_price, distance: contextScore.distance }) }}</dd>
  </template>
</template>
