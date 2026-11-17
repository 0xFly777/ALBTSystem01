<script setup lang="ts">
import { ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { createSystemApi, type EntryRuleReport, type MarketCandle } from './api'
import { readCase } from './caseArchive'
import { downloadJson } from './downloadJson'

const { t, d } = useI18n()
const api = createSystemApi()
const input = shallowRef<File>()
const report = shallowRef<EntryRuleReport>()
const busy = ref(false)
const failure = ref<'invalid' | 'unavailable'>()
const groups = ['added', 'removed', 'changed'] as const
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })

function select(event: Event) {
  input.value = (event.target as HTMLInputElement).files?.[0]
  report.value = undefined
  failure.value = undefined
}

async function compare() {
  if (!input.value || busy.value) return
  busy.value = true
  failure.value = undefined
  report.value = undefined
  try {
    if (input.value.size > 2_000_000) throw new Error('input size')
    const row = readCase(JSON.parse(await input.value.text()))
    const replay = row.record.replay as { clock_ms: number; candles: MarketCandle[] }
    report.value = await api.compareEntryRules({
      instrument: row.instrument, interval: row.interval, clock_ms: replay.clock_ms, candles: replay.candles,
    })
  } catch (error) {
    failure.value = error instanceof Error && error.message === '404' ? 'unavailable' : 'invalid'
  } finally {
    busy.value = false
  }
}

function exportReport() {
  if (report.value) downloadJson(report.value, 'albt-entry-rule-comparison.json')
}
</script>

<template>
  <section class="panel rule-experiment">
    <h2>{{ t('researchLab.entryComparison.title') }}</h2>
    <p>{{ t('researchLab.entryComparison.policy') }}</p>
    <form @submit.prevent="compare">
      <label>{{ t('researchLab.entryComparison.input') }}
        <input type="file" accept=".json,application/json" :disabled="busy" @change="select" />
      </label>
      <button type="submit" :disabled="!input || busy">{{ t('researchLab.entryComparison.run') }}</button>
    </form>
    <p v-if="busy" role="status">{{ t('researchLab.running') }}</p>
    <p v-if="failure" role="alert">{{ t('researchLab.entryComparison.' + failure) }}</p>
    <template v-if="report">
      <p>{{ report.sample.instrument }} · {{ t('chartPane.intervals.' + report.sample.interval) }} ·
        {{ utc(report.sample.window_start_ms) }} — {{ utc(report.sample.window_end_ms) }} UTC ·
        {{ t('researchLab.entryComparison.bars', { count: report.sample.bar_count }) }}</p>
      <p>{{ t('researchLab.entryComparison.baseline') }} {{ report.baseline.rule_version }} ({{ report.baseline.candidate_count }}) ·
        {{ t('researchLab.entryComparison.variant') }} {{ report.variant.rule_version }} ({{ report.variant.candidate_count }})</p>
      <p>SHA-256 <code>{{ report.input_sha256 }}</code></p>
      <p>{{ t('researchLab.entryComparison.unchanged', { count: report.unchanged_count }) }}</p>
      <details v-for="group in groups" :key="group">
        <summary>{{ t('researchLab.entryComparison.' + group) }} · {{ report[group].length }}</summary>
        <ul v-if="group === 'changed'">
          <li v-for="row in report.changed" :key="row.baseline.open_ms">
            {{ row.baseline.code }} · {{ utc(row.baseline.open_ms) }} UTC · {{ row.fields.join(', ') }}
          </li>
        </ul>
        <ul v-else>
          <li v-for="row in report[group]" :key="row.open_ms">{{ row.code }} · {{ utc(row.open_ms) }} UTC</li>
        </ul>
      </details>
      <button type="button" @click="exportReport">{{ t('researchLab.entryComparison.download') }}</button>
    </template>
  </section>
</template>

<style scoped>
.rule-experiment { margin-top: 12px; padding: 16px; overflow-wrap: anywhere; }
h2 { font-size: 1.1rem; }
p { margin: 8px 0; }
form { display: flex; flex-wrap: wrap; align-items: end; gap: 12px; }
label { display: grid; gap: 4px; min-width: 0; }
input { max-width: 100%; }
details { margin-bottom: 6px; }
summary { cursor: pointer; }
</style>
