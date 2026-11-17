<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { compareCaseRules } from './caseRuleComparison'

defineProps<{
  ready: boolean
  versions: ReturnType<typeof compareCaseRules>
  unitLabel: string
}>()
defineEmits<{ download: [] }>()
const { t, n } = useI18n()
const format = (value: number | null) => value === null ? '—' : n(value, { maximumFractionDigits: 3 })
</script>

<template>
  <details class="rule-comparison">
    <summary>{{ t('cases.comparison.title') }} · {{ unitLabel }}</summary>
    <p v-if="!ready">{{ t('cases.comparison.scope') }}</p>
    <p v-else-if="versions.length < 2">{{ t('cases.comparison.needVersions') }}</p>
    <template v-else>
      <button type="button" @click="$emit('download')">{{ t('cases.comparison.download') }}</button>
      <div class="comparison-table">
        <table>
          <thead><tr>
            <th scope="col">{{ t('cases.statistics.metric') }}</th>
            <th v-for="version in versions" :key="version.rule_version" scope="col">{{ version.rule_version }}</th>
          </tr></thead>
          <tbody>
            <tr>
              <th scope="row">{{ t('cases.comparison.samples') }}</th>
              <td v-for="version in versions" :key="version.rule_version">{{ version.sample_count }}</td>
            </tr>
            <tr v-for="(outcome, index) in versions[0].result_counts" :key="outcome.result">
              <th scope="row">{{ t('cases.results.' + outcome.result) }}</th>
              <td v-for="version in versions" :key="version.rule_version">{{ version.result_counts[index].count }}</td>
            </tr>
            <tr>
              <th scope="row">{{ t('cases.statistics.signal_bar_quality') }} · {{ t('cases.statistics.mean') }}</th>
              <td v-for="version in versions" :key="version.rule_version">{{ format(version.signal_bar_quality.mean) }}</td>
            </tr>
            <tr>
              <th scope="row">{{ t('cases.statistics.context_score') }} · {{ t('cases.statistics.mean') }}</th>
              <td v-for="version in versions" :key="version.rule_version">{{ format(version.context_score.mean) }}</td>
            </tr>
            <tr>
              <th scope="row">MFE/MAE · {{ t('cases.excursion.calculated') }}</th>
              <td v-for="version in versions" :key="version.rule_version">{{ version.excursion.calculated_count }}</td>
            </tr>
            <tr>
              <th scope="row">{{ t('cases.statistics.mean') }} MFE (%)</th>
              <td v-for="version in versions" :key="version.rule_version">{{ format(version.excursion.mean_mfe_percent) }}</td>
            </tr>
            <tr>
              <th scope="row">{{ t('cases.statistics.mean') }} MAE (%)</th>
              <td v-for="version in versions" :key="version.rule_version">{{ format(version.excursion.mean_mae_percent) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </details>
</template>

<style scoped>
.rule-comparison { margin-bottom: 14px; }
summary { cursor: pointer; font-weight: 600; }
p, button { margin: 8px 0; }
.comparison-table { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: start; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
</style>
