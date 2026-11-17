<script setup lang="ts">
import { computed, reactive, ref, shallowRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { createSystemApi, type EntryBacktestReport } from './api'
import { casePeriods } from './casePeriods'
import { readFrozenCase } from './frozenCase'
import { downloadJson } from './downloadJson'

const { t, d } = useI18n()
const api = createSystemApi()
const periodKeys = ['research', 'validation'] as const
const ranges = reactive({ research: { start: '', end: '' }, validation: { start: '', end: '' } })
const periods = computed(() => casePeriods(ranges.research, ranges.validation))
const invalidPeriods = computed(() => periodKeys.some((key) => ranges[key].start || ranges[key].end) && !periods.value)
const file = shallowRef<File>()
const report = shallowRef<EntryBacktestReport>()
const busy = ref(false)
const error = ref<'invalid' | 'unavailable'>()
const rules = ['baseline', 'variant'] as const
const utcDay = (ms: number) => new Date(ms).toISOString().slice(0, 10)
const sections = computed(() => {
  const data = report.value
  if (!data) return []
  if (!data.periods) return [{ label: t('entryBacktest.fullSample'), runs: data }]
  const groups = data.periods
  return periodKeys.map((key) => ({
    label: t('cases.periods.' + key) + ' · ' + utcDay(groups[key].start_ms) + ' — ' + utcDay(groups[key].end_exclusive_ms - 1) + ' UTC',
    runs: groups[key],
  }))
})
watch(ranges, () => { report.value = undefined; error.value = undefined })
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })

function select(event: Event) {
  file.value = (event.target as HTMLInputElement).files?.[0]
  report.value = undefined
  error.value = undefined
}

async function run() {
  if (!file.value || busy.value || invalidPeriods.value) return
  busy.value = true
  report.value = undefined
  error.value = undefined
  try {
    report.value = await api.runEntryBacktest({ ...await readFrozenCase(file.value), periods: periods.value })
  } catch (failure) {
    error.value = failure instanceof Error && failure.message === '404' ? 'unavailable' : 'invalid'
  } finally {
    busy.value = false
  }
}

function download() {
  if (report.value) downloadJson(report.value, 'albt-entry-backtest.json')
}
</script>

<template>
  <section class="panel backtest-workspace">
    <h2>{{ t('entryBacktest.title') }}</h2>
    <ul>
      <li>{{ t('entryBacktest.entryPolicy') }}</li>
      <li>{{ t('entryBacktest.exitPolicy') }}</li>
      <li>{{ t('entryBacktest.costPolicy') }}</li>
    </ul>
    <form @submit.prevent="run">
      <label>{{ t('researchLab.entryComparison.input') }}
        <input type="file" accept=".json,application/json" :disabled="busy" @change="select" />
      </label>
      <div class="backtest-periods">
        <fieldset v-for="key in periodKeys" :key="key" :disabled="busy">
          <legend>{{ t('cases.periods.' + key) }} (UTC)</legend>
          <label>{{ t('cases.periods.start') }} <input v-model="ranges[key].start" type="date" /></label>
          <label>{{ t('cases.periods.end') }} <input v-model="ranges[key].end" type="date" /></label>
        </fieldset>
      </div>
      <button type="submit" :disabled="!file || busy || invalidPeriods">{{ t('entryBacktest.run') }}</button>
    </form>
    <p>{{ t('entryBacktest.periodPolicy') }}</p>
    <p v-if="invalidPeriods" role="alert">{{ t('cases.periods.validRanges') }}</p>
    <p v-if="busy" role="status">{{ t('entryBacktest.running') }}</p>
    <p v-if="error" role="alert">{{ t('entryBacktest.' + error) }}</p>
    <template v-if="report">
      <p>{{ report.sample.instrument }} · {{ t('chartPane.intervals.' + report.sample.interval) }} ·
        {{ utc(report.sample.window_start_ms) }} — {{ utc(report.sample.window_end_ms) }} UTC ·
        {{ t('researchLab.entryComparison.bars', { count: report.sample.bar_count }) }}</p>
      <p>SHA-256 <code>{{ report.input_sha256 }}</code></p>
      <button type="button" @click="download">{{ t('entryBacktest.download') }}</button>
      <section v-for="section in sections" :key="section.label" class="backtest-period-result">
        <h3>{{ section.label }}</h3>
        <section v-for="rule in rules" :key="rule" class="backtest-result">
          <h3>{{ t('researchLab.entryComparison.' + rule) }} · {{ section.runs[rule].rule_version }}</h3>
          <p>{{ t('entryBacktest.counts', { candidates: section.runs[rule].candidate_count, completed: section.runs[rule].completed_count, skipped: section.runs[rule].skipped_count, positive: section.runs[rule].positive_net_count }) }}</p>
          <p>{{ t('entryBacktest.pnl', { gross: section.runs[rule].gross_pnl, net: section.runs[rule].net_pnl, fees: section.runs[rule].fees, slippage: section.runs[rule].slippage_cost }) }}</p>
          <p>{{ t('entryBacktest.distribution', {
            expectancy: section.runs[rule].net_expectancy ?? '—', positive: section.runs[rule].net_distribution.positive_count,
            neutral: section.runs[rule].net_distribution.zero_count, negative: section.runs[rule].net_distribution.negative_count,
          }) }}</p>
          <details v-if="section.runs[rule].trades.length">
            <summary>{{ t('entryBacktest.trades') }}</summary>
            <div class="backtest-table">
              <table>
                <thead><tr>
                  <th scope="col">{{ t('structure.candidate') }} (UTC)</th>
                  <th scope="col">{{ t('entryBacktest.entry') }} (UTC)</th>
                  <th scope="col">{{ t('entryBacktest.exit') }} (UTC)</th>
                  <th scope="col">{{ t('entryBacktest.net') }}</th>
                </tr></thead>
                <tbody>
                  <tr v-for="trade in section.runs[rule].trades" :key="trade.candidate.open_ms">
                    <td>{{ trade.candidate.code }} · {{ utc(trade.candidate.open_ms) }}</td>
                    <td>{{ utc(trade.entry.fill_ms) }} · {{ trade.entry.fill_price }}<br />{{ t('entryBacktest.notice') }} {{ utc(trade.entry.notice_ms) }}</td>
                    <td>{{ utc(trade.exit.fill_ms) }} · {{ trade.exit.fill_price }}<br />{{ t('entryBacktest.notice') }} {{ utc(trade.exit.notice_ms) }}</td>
                    <td>{{ trade.net_pnl }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </details>
          <details v-if="section.runs[rule].skipped.length">
            <summary>{{ t('entryBacktest.skipped') }}</summary>
            <ul><li v-for="row in section.runs[rule].skipped" :key="row.candidate.open_ms">
              {{ row.candidate.code }} · {{ utc(row.candidate.open_ms) }} UTC · {{ t('entryBacktest.reason.' + row.reason) }}
            </li></ul>
          </details>
        </section>
      </section>
    </template>
  </section>
</template>

<style scoped>
.backtest-workspace { padding: 16px; overflow-wrap: anywhere; }
h2, h3 { font-size: 1.1rem; }
li + li { margin-top: 4px; }
p { margin: 8px 0; }
form { display: flex; flex-wrap: wrap; align-items: end; gap: 12px; }
label { display: grid; gap: 4px; min-width: 0; }
input { max-width: 100%; }
.backtest-periods { display: flex; flex-wrap: wrap; gap: 8px 12px; }
.backtest-periods fieldset { min-width: 0; }
.backtest-period-result { margin-top: 16px; }
.backtest-result { border-top: 1px solid var(--border); margin-top: 14px; padding-top: 14px; }
.backtest-table { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: start; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
summary { cursor: pointer; }
</style>
