<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { EntryBacktestReport } from './api'

const props = defineProps<{ report: EntryBacktestReport }>()
const { t } = useI18n()
const periods = ['research', 'validation'] as const
const rules = ['baseline', 'variant'] as const
const scenarios = computed(() => {
  if (!props.report.periods) return []
  return [
    {
      costs: {
        fee_bps: String(props.report.execution_policy.fee_bps_per_fill),
        slippage_bps: String(props.report.execution_policy.adverse_slippage_bps_per_fill),
      },
      periods: props.report.periods,
      label: t('entryBacktest.sensitivity.default'),
    },
    ...props.report.cost_sensitivity.map((row, index) => ({
      ...row, label: t('entryBacktest.sensitivity.scenario', { number: index + 1 }),
    })),
  ]
})
</script>

<template>
  <section class="backtest-sensitivity">
    <h3>{{ t('entryBacktest.sensitivity.title') }}</h3>
    <p>{{ t('entryBacktest.sensitivity.shared') }}</p>
    <section v-for="period in periods" :key="period" class="cost-period">
      <h4>{{ t('cases.periods.' + period) }}</h4>
      <div class="cost-table">
        <table>
          <thead><tr>
            <th scope="col">{{ t('cases.statistics.metric') }}</th>
            <th scope="col">{{ t('entryBacktest.sensitivity.fee') }}</th>
            <th scope="col">{{ t('entryBacktest.sensitivity.slippage') }}</th>
            <th scope="col">{{ t('cases.rule') }}</th>
            <th scope="col">{{ t('entryBacktest.sensitivity.completed') }}</th>
            <th scope="col">{{ t('entryBacktest.sensitivity.expectancy') }}</th>
            <th scope="col">{{ t('entryBacktest.sensitivity.distribution') }}</th>
          </tr></thead>
          <tbody v-for="scenario in scenarios" :key="scenario.label">
            <tr v-for="(rule, index) in rules" :key="rule">
              <th v-if="index === 0" scope="rowgroup" rowspan="2">{{ scenario.label }}</th>
              <td v-if="index === 0" rowspan="2">{{ scenario.costs.fee_bps }}</td>
              <td v-if="index === 0" rowspan="2">{{ scenario.costs.slippage_bps }}</td>
              <th scope="row">{{ t('researchLab.entryComparison.' + rule) }}</th>
              <td>{{ scenario.periods[period][rule].completed_count }}</td>
              <td>{{ scenario.periods[period][rule].net_expectancy ?? '—' }}</td>
              <td>{{ scenario.periods[period][rule].net_distribution.positive_count }} /
                {{ scenario.periods[period][rule].net_distribution.zero_count }} /
                {{ scenario.periods[period][rule].net_distribution.negative_count }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </section>
</template>

<style scoped>
.backtest-sensitivity { margin-top: 16px; }
h3, h4 { font-size: 1rem; }
.cost-period { margin-top: 12px; }
.cost-table { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: start; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
</style>
