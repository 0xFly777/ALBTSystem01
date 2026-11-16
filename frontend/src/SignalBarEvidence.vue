<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { SignalBarQuality } from './api'

defineProps<{ quality?: SignalBarQuality }>()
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
</template>
