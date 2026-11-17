<script setup lang="ts">
import { computed, reactive, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import CaseExperiments from './CaseExperiments.vue'
import { experimentFilterKeys as filterKeys, type ExperimentState } from './caseExperiment'
import CaseRuleTable from './CaseRuleTable.vue'
import { casePeriods, dateBounds, summarizePeriod, withinDates } from './casePeriods'
import CaseRuleComparison from './CaseRuleComparison.vue'
import { compareCaseRules } from './caseRuleComparison'
import CaseStatistics from './CaseStatistics.vue'
import { candidateSelection, selectSamples, type SampleUnit } from './caseSampleUnit'
import { excursionPolicy } from './caseExcursion'
import { summarizeCases } from './caseStatistics'
import CaseDetail from './CaseDetail.vue'
import { archiveDocument, mergeArchive, readAnnotation, readArchive, type ArchiveRow, type CaseAnnotation } from './archiveBackup'
import { downloadJson } from './downloadJson'
import { readCase } from './caseArchive'

const { t, d } = useI18n()
const storageKey = 'albt.caseArchive.v1'
const cases = shallowRef<ArchiveRow[]>([])
const selectedId = ref('')
const selected = computed(() => cases.value.find((row) => row.id === selectedId.value))
const storageError = ref(false)
const busy = ref(false)
const report = ref<{ added: number; rejected: number; conflicts: number }>()
const filters = reactive({ instrument: '', interval: '', pattern: '', result: '', rule: '' })
const dateRange = reactive({ start: '', end: '' })
const ranges = reactive({ research: { start: '', end: '' }, validation: { start: '', end: '' } })
const periodKeys = ['research', 'validation'] as const
const activeBounds = computed(() => dateBounds(dateRange))
const chosenTags = ref<string[]>([])
const tagOptions = computed(() => [...new Set([
  ...chosenTags.value, ...cases.value.flatMap((row) => row.annotation?.tags ?? []),
])].sort())

try {
  const saved: unknown = JSON.parse(localStorage.getItem(storageKey) ?? '[]')
  if (Array.isArray(saved)) {
    cases.value = saved.map((record) => {
      const row = readCase(record)
      const annotation = JSON.parse(localStorage.getItem('albt.caseAnnotation.v1:' + row.legacyId) ?? 'null')
      return { ...row, annotation: readAnnotation(annotation) }
    })
  } else {
    cases.value = readArchive(saved)
  }
} catch {
  storageError.value = true
}

function persist(rows: ArchiveRow[]) {
  try {
    localStorage.setItem(storageKey, JSON.stringify(archiveDocument(rows)))
    cases.value = rows
    storageError.value = false
    return true
  } catch {
    storageError.value = true
    return false
  }
}

function saveAnnotation(id: string, annotation: CaseAnnotation) {
  return persist(cases.value.map((row) => row.id === id ? { ...row, annotation } : row))
}

function backup() {
  downloadJson(archiveDocument(cases.value), 'albt-research-archive.json')
}

function options(key: typeof filterKeys[number]) {
  return [...new Set([filters[key], ...cases.value.map((row) => row[key])])].filter(Boolean).sort()
}
const visible = computed(() => cases.value
  .filter((row) => filterKeys.every((key) => !filters[key] || row[key] === filters[key]))
  .filter((row) => activeBounds.value && withinDates(row.open, activeBounds.value))
  .filter((row) => chosenTags.value.every((tag) => row.annotation?.tags.includes(tag)))
  .sort((a, b) => b.open - a.open))

const sampleUnit = ref<SampleUnit>('archived_replay_snapshot')
const experimentState = computed<ExperimentState>(() => ({
  filters: { ...filters },
  tags: [...chosenTags.value].sort(),
  sampleUnit: sampleUnit.value,
  candidateDates: { ...dateRange },
  periods: { research: { ...ranges.research }, validation: { ...ranges.validation } },
}))

function loadExperiment(state: ExperimentState) {
  Object.assign(filters, state.filters)
  Object.assign(dateRange, state.candidateDates)
  Object.assign(ranges.research, state.periods.research)
  Object.assign(ranges.validation, state.periods.validation)
  chosenTags.value = [...state.tags]
  sampleUnit.value = state.sampleUnit
}

const samples = computed(() => selectSamples(visible.value, sampleUnit.value))
const statistics = computed(() => summarizeCases(samples.value))
const comparisonReady = computed(() => Boolean(filters.instrument && filters.interval && filters.pattern))
const versions = computed(() => compareCaseRules(samples.value, filters))
const periodStats = computed(() => {
  const bounds = casePeriods(ranges.research, ranges.validation)
  if (!bounds || !activeBounds.value) return
  return {
    research: summarizePeriod(visible.value, bounds.research, sampleUnit.value),
    validation: summarizePeriod(visible.value, bounds.validation, sampleUnit.value),
  }
})
const unitLabel = computed(() => t(sampleUnit.value === 'candidate' ? 'cases.statistics.byCandidate' : 'cases.statistics.bySnapshot'))

function exportMetadata() {
  return {
    sample_unit: sampleUnit.value,
    filtered_snapshot_count: visible.value.length,
    candidate_selection: sampleUnit.value === 'candidate' ? candidateSelection : null,
    excursion_policy: excursionPolicy,
    filters: { ...filters, tags: [...chosenTags.value].sort(), candidate_time_utc: activeBounds.value },
  }
}

function downloadStatistics() {
  downloadJson({
    schema_version: 'research-case-statistics-v1',
    ...exportMetadata(),
    ...statistics.value,
  }, 'albt-case-statistics.json')
}

function downloadComparison() {
  if (versions.value.length < 2) return
  downloadJson({
    schema_version: 'research-case-rule-comparison-v1',
    ...exportMetadata(),
    versions: versions.value,
  }, 'albt-case-rule-comparison.json')
}

function downloadPeriods() {
  if (!periodStats.value) return
  downloadJson({
    schema_version: 'research-case-period-comparison-v1',
    ...exportMetadata(),
    period_policy: { date_timezone: 'UTC', candidate_time: 'open_ms', require_snapshot_end_within_period: true },
    periods: periodStats.value,
  }, 'albt-case-period-comparison.json')
}

async function importCases(event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = ''
  if (!files.length || busy.value) return
  busy.value = true
  report.value = undefined
  const incoming: ArchiveRow[] = []
  let rejected = 0
  try {
    for (const file of files) {
      try {
        if (file.size > 20_000_000) throw new Error('size')
        const value: unknown = JSON.parse(await file.text())
        if (value && typeof value === 'object' && 'cases' in value) {
          incoming.push(...readArchive(value))
        } else {
          incoming.push({ ...readCase(value), annotation: null })
        }
      } catch {
        rejected++
      }
    }
    const existingCount = cases.value.length
    const { rows, conflicts } = mergeArchive(cases.value, incoming)
    if (!incoming.length || persist(rows)) report.value = { added: rows.length - existingCount, rejected, conflicts }
  } finally {
    busy.value = false
  }
}

function label(key: typeof filterKeys[number], value: string) {
  if (key === 'result') return t('cases.results.' + value)
  if (key === 'interval') return t('chartPane.intervals.' + value)
  if (key === 'pattern' && value.length > 2) return t('cases.patterns.' + value)
  return value
}
</script>

<template>
  <section class="panel case-archive">
    <div class="archive-controls">
      <label>{{ t('cases.import') }}
        <input type="file" multiple accept=".json,application/json" :disabled="busy" @change="importCases" />
      </label>
      <button type="button" :disabled="busy || !cases.length" @click="backup">{{ t('cases.backup') }}</button>
      <label v-for="key in filterKeys" :key="key">{{ t('cases.' + key) }}
        <select v-model="filters[key]">
          <option value="">{{ t('cases.all') }}</option>
          <option v-for="item in options(key)" :key="item" :value="item">{{ label(key, item) }}</option>
        </select>
      </label>
    </div>
    <fieldset class="archive-dates">
      <legend>{{ t('cases.periods.candidateDates') }}</legend>
      <label>{{ t('cases.periods.start') }} <input v-model="dateRange.start" type="date" /></label>
      <label>{{ t('cases.periods.end') }} <input v-model="dateRange.end" type="date" /></label>
    </fieldset>
    <p v-if="!activeBounds" role="alert">{{ t('cases.periods.badDates') }}</p>
    <details v-if="tagOptions.length" class="tag-filter">
      <summary>{{ t('cases.tagFilter', { count: chosenTags.length }) }}</summary>
      <label v-for="tag in tagOptions" :key="tag"><input v-model="chosenTags" type="checkbox" :value="tag" /> {{ tag }}</label>
      <button v-if="chosenTags.length" type="button" @click="chosenTags = []">{{ t('cases.clearTags') }}</button>
    </details>
    <p v-if="storageError" role="alert">{{ t('cases.storageError') }}</p>
    <p v-if="report" role="status">{{ t('cases.importReport', report) }}</p>
    <CaseExperiments :state="experimentState" @load="loadExperiment" />
    <CaseStatistics v-if="cases.length && activeBounds" v-model:sample-unit="sampleUnit" :summary="statistics" :snapshot-count="visible.length"
      :pattern-label="(pattern) => label('pattern', pattern)" @download="downloadStatistics" />
    <CaseRuleComparison v-if="cases.length && activeBounds" :ready="comparisonReady" :versions="versions" :unit-label="unitLabel"
      @download="downloadComparison" />
    <details v-if="cases.length && activeBounds" class="period-comparison">
      <summary>{{ t('cases.periods.title') }} · {{ unitLabel }}</summary>
      <p>{{ t('cases.periods.policy') }}</p>
      <div class="period-dates">
        <fieldset v-for="key in periodKeys" :key="key" class="archive-dates">
          <legend>{{ t('cases.periods.' + key) }}</legend>
          <label>{{ t('cases.periods.start') }} <input v-model="ranges[key].start" type="date" /></label>
          <label>{{ t('cases.periods.end') }} <input v-model="ranges[key].end" type="date" /></label>
        </fieldset>
      </div>
      <p v-if="!periodStats">{{ t('cases.periods.validRanges') }}</p>
      <template v-else>
        <button type="button" @click="downloadPeriods">{{ t('cases.periods.download') }}</button>
        <section v-for="key in periodKeys" :key="key" class="period-summary">
          <h2>{{ t('cases.periods.' + key) }}</h2>
          <p>{{ t('cases.periods.counts', { count: periodStats[key].sample_count, excluded: periodStats[key].excluded_after_boundary_count }) }}</p>
          <CaseRuleTable :versions="periodStats[key].versions" />
        </section>
      </template>
    </details>
    <p v-if="!visible.length">{{ t(cases.length ? 'cases.noMatches' : 'cases.empty') }}</p>
    <div v-else class="archive-table">
      <table>
        <thead><tr>
          <th v-for="key in filterKeys" :key="key" scope="col">{{ t('cases.' + key) }}</th>
          <th scope="col">{{ t('cases.open') }} (UTC)</th>
          <th scope="col">{{ t('cases.tags') }}</th>
          <th scope="col">{{ t('cases.details') }}</th>
        </tr></thead>
        <tbody><tr v-for="row in visible" :key="row.id">
          <td v-for="key in filterKeys" :key="key">{{ label(key, row[key]) }}</td>
          <td>{{ d(new Date(row.open), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' }) }}</td>
          <td>{{ row.annotation?.tags.join(', ') }}</td>
          <td><button type="button" :aria-expanded="selectedId === row.id" @click="selectedId = row.id">{{ t('cases.details') }}</button></td>
        </tr></tbody>
      </table>
    </div>
    <CaseDetail v-if="selected" :key="selected.id" :row="selected" :save-annotation="saveAnnotation"
      :pattern-label="label('pattern', selected.pattern)" :interval-label="label('interval', selected.interval)" @close="selectedId = ''" />
  </section>
</template>

<style scoped>
.case-archive { padding: 16px; }
.archive-controls { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 14px; }
.archive-controls label { display: grid; gap: 4px; min-width: 0; }
.archive-controls input { max-width: 100%; }
.archive-dates { display: flex; flex-wrap: wrap; gap: 8px 12px; min-width: 0; margin: 0 0 12px; }
.archive-dates label { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
.period-comparison { margin-bottom: 14px; }
.period-comparison > summary { cursor: pointer; font-weight: 600; }
.period-comparison p { margin: 8px 0; }
.period-dates { display: flex; flex-wrap: wrap; gap: 8px 16px; }
.period-summary { margin-top: 12px; }
.period-summary h2 { font-size: 1rem; }
.tag-filter { margin-bottom: 14px; }
.tag-filter label { display: inline-block; margin: 6px 12px 6px 0; }
.archive-table { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 8px; border-bottom: 1px solid var(--border); text-align: start; white-space: nowrap; }
</style>
