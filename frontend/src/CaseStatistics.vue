<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { summarizeCases } from './caseStatistics'

defineProps<{
  summary: ReturnType<typeof summarizeCases>
  patternLabel: (pattern: string) => string
}>()
defineEmits<{ download: [] }>()
const { t, n } = useI18n()
const scores = ['signal_bar_quality', 'context_score'] as const
</script>

<template>
  <details class="case-statistics">
    <summary>{{ t('cases.statistics.title') }} · {{ t('cases.statistics.counts', { count: summary.total.sample_count, pending: summary.total.without_outcome_count }) }}</summary>
    <p>{{ t('cases.statistics.scope') }}</p>
    <button type="button" @click="$emit('download')">{{ t('cases.statistics.download') }}</button>
    <div class="statistics-table">
      <table>
        <thead>
          <tr>
            <th scope="col">{{ t('cases.statistics.group') }}</th>
            <th scope="col">{{ t('cases.statistics.metric') }}</th>
            <th scope="col">{{ t('cases.statistics.mean') }}</th>
            <th v-for="band in summary.total.signal_bar_quality.bands" :key="band.min" scope="col">{{ band.min }}–{{ band.max }}</th>
          </tr>
        </thead>
        <tbody v-for="(group, index) in [summary.total, ...summary.groups]" :key="index">
          <tr v-for="(score, row) in scores" :key="score">
            <th v-if="row === 0" scope="rowgroup" :rowspan="scores.length">
              {{ 'pattern' in group ? patternLabel(group.pattern) + ' · ' + t('cases.results.' + group.result) : t('cases.statistics.total') }}
              <small>{{ t('cases.statistics.counts', { count: group.sample_count, pending: group.without_outcome_count }) }}</small>
            </th>
            <th scope="row">{{ t('cases.statistics.' + score) }}</th>
            <td>{{ group[score].mean === null ? '—' : n(group[score].mean, { maximumFractionDigits: 1 }) }}</td>
            <td v-for="band in group[score].bands" :key="band.min">{{ band.count }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </details>
</template>

<style scoped>
.case-statistics { margin-bottom: 14px; }
summary { cursor: pointer; font-weight: 600; }
p { margin: 8px 0; }
.statistics-table { overflow-x: auto; margin-top: 8px; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: start; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
small { display: block; font-weight: normal; }
</style>
