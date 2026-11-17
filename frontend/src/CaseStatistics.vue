<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { SampleUnit } from './caseSampleUnit'
import { excursionPolicy } from './caseExcursion'
import type { summarizeCases } from './caseStatistics'

defineProps<{
  summary: ReturnType<typeof summarizeCases>
  snapshotCount: number
  patternLabel: (pattern: string) => string
}>()
const sampleUnit = defineModel<SampleUnit>('sampleUnit', { required: true })
defineEmits<{ download: [] }>()
const { t, n } = useI18n()
const scores = ['signal_bar_quality', 'context_score'] as const
</script>

<template>
  <details class="case-statistics">
    <summary>{{ t('cases.statistics.title') }} · {{ t('cases.statistics.counts', { count: summary.total.sample_count, pending: summary.total.without_outcome_count }) }}</summary>
    <label class="sample-unit">{{ t('cases.statistics.unit') }}
      <select v-model="sampleUnit">
        <option value="archived_replay_snapshot">{{ t('cases.statistics.bySnapshot') }}</option>
        <option value="candidate">{{ t('cases.statistics.byCandidate') }}</option>
      </select>
    </label>
    <p>{{ t(sampleUnit === 'candidate' ? 'cases.statistics.candidateScope' : 'cases.statistics.scope', { count: snapshotCount }) }}</p>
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
    <p>{{ t('cases.excursion.policy', { count: excursionPolicy.window_bars }) }}</p>
    <div class="statistics-table">
      <table>
        <thead><tr>
          <th scope="col">{{ t('cases.statistics.group') }}</th>
          <th scope="col">{{ t('cases.excursion.calculated') }}</th>
          <th scope="col">{{ t('cases.excursion.unavailable') }}</th>
          <th scope="col">{{ t('cases.statistics.mean') }} MFE (%)</th>
          <th scope="col">{{ t('cases.statistics.mean') }} MAE (%)</th>
        </tr></thead>
        <tbody>
          <tr v-for="(group, index) in [summary.total, ...summary.groups]" :key="index">
            <th scope="row">{{ 'pattern' in group ? patternLabel(group.pattern) + ' · ' + t('cases.results.' + group.result) : t('cases.statistics.total') }}</th>
            <td>{{ group.excursion.calculated_count }}</td>
            <td>{{ group.excursion.unavailable_count }}</td>
            <td>{{ group.excursion.mean_mfe_percent === null ? '—' : n(group.excursion.mean_mfe_percent, { maximumFractionDigits: 3 }) }}</td>
            <td>{{ group.excursion.mean_mae_percent === null ? '—' : n(group.excursion.mean_mae_percent, { maximumFractionDigits: 3 }) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </details>
</template>

<style scoped>
.case-statistics { margin-bottom: 14px; }
summary { cursor: pointer; font-weight: 600; }
.sample-unit { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 8px; }
p { margin: 8px 0; }
.statistics-table { overflow-x: auto; margin-top: 8px; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: start; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
small { display: block; font-weight: normal; }
</style>
