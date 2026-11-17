<script setup lang="ts">
import { computed, reactive, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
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
const chosenTags = ref<string[]>([])
const tagOptions = computed(() => [...new Set([
  ...chosenTags.value, ...cases.value.flatMap((row) => row.annotation?.tags ?? []),
])].sort())
const filterKeys = ['instrument', 'interval', 'pattern', 'result', 'rule'] as const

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
  return [...new Set(cases.value.map((row) => row[key]))].sort()
}
const visible = computed(() => cases.value
  .filter((row) => filterKeys.every((key) => !filters[key] || row[key] === filters[key]))
  .filter((row) => chosenTags.value.every((tag) => row.annotation?.tags.includes(tag)))
  .sort((a, b) => b.open - a.open))

const sampleUnit = ref<SampleUnit>('archived_replay_snapshot')
const samples = computed(() => selectSamples(visible.value, sampleUnit.value))
const statistics = computed(() => summarizeCases(samples.value))
const comparisonReady = computed(() => Boolean(filters.instrument && filters.interval && filters.pattern))
const versions = computed(() => compareCaseRules(samples.value, filters))
const unitLabel = computed(() => t(sampleUnit.value === 'candidate' ? 'cases.statistics.byCandidate' : 'cases.statistics.bySnapshot'))

function exportMetadata() {
  return {
    sample_unit: sampleUnit.value,
    filtered_snapshot_count: visible.value.length,
    candidate_selection: sampleUnit.value === 'candidate' ? candidateSelection : null,
    excursion_policy: excursionPolicy,
    filters: { ...filters, tags: [...chosenTags.value].sort() },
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
    <details v-if="tagOptions.length" class="tag-filter">
      <summary>{{ t('cases.tagFilter', { count: chosenTags.length }) }}</summary>
      <label v-for="tag in tagOptions" :key="tag"><input v-model="chosenTags" type="checkbox" :value="tag" /> {{ tag }}</label>
      <button v-if="chosenTags.length" type="button" @click="chosenTags = []">{{ t('cases.clearTags') }}</button>
    </details>
    <p v-if="storageError" role="alert">{{ t('cases.storageError') }}</p>
    <p v-if="report" role="status">{{ t('cases.importReport', report) }}</p>
    <CaseStatistics v-if="cases.length" v-model:sample-unit="sampleUnit" :summary="statistics" :snapshot-count="visible.length"
      :pattern-label="(pattern) => label('pattern', pattern)" @download="downloadStatistics" />
    <CaseRuleComparison v-if="cases.length" :ready="comparisonReady" :versions="versions" :unit-label="unitLabel"
      @download="downloadComparison" />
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
.tag-filter { margin-bottom: 14px; }
.tag-filter label { display: inline-block; margin: 6px 12px 6px 0; }
.archive-table { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 8px; border-bottom: 1px solid var(--border); text-align: start; white-space: nowrap; }
</style>
