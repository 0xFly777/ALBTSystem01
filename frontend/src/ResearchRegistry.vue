<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { downloadJsonText } from './downloadJson'
import RegisteredBacktest from './RegisteredBacktest.vue'
import { readRun, readRunRegistry } from './researchRegistry'

const { t } = useI18n()
const storageKey = 'albt.researchRuns.v1'
const runs = shallowRef<ReturnType<typeof readRun>[]>([])
const selectedId = ref('')
const selected = computed(() => runs.value.find((row) => row.id === selectedId.value))
const conclusion = ref('')
const busy = ref(false)
const status = ref<'imported' | 'duplicate' | 'conflict' | 'saved' | 'invalid' | 'storage'>()
const day = (ms: number) => new Date(ms).toISOString().slice(0, 10)
const periodKeys = ['research', 'validation'] as const

try {
  runs.value = readRunRegistry(JSON.parse(localStorage.getItem(storageKey) ?? '[]'))
} catch {
  status.value = 'storage'
}

function persist(next: typeof runs.value) {
  try {
    localStorage.setItem(storageKey, JSON.stringify(next.map(({ raw, conclusion }) => ({ raw, conclusion }))))
    runs.value = next
    return true
  } catch {
    status.value = 'storage'
    return false
  }
}

function view(run: ReturnType<typeof readRun>) {
  selectedId.value = run.id
  conclusion.value = run.conclusion
  status.value = undefined
}

async function importReport(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || busy.value) return
  busy.value = true
  try {
    if (file.size > 5_000_000) throw new Error('report size')
    const raw = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(await file.arrayBuffer())
    const run = readRun(raw)
    const previous = runs.value.find((row) => row.id === run.id)
    if (previous) {
      view(previous)
      status.value = previous.raw === raw ? 'duplicate' : 'conflict'
    } else if (persist([...runs.value, run])) {
      view(run)
      status.value = 'imported'
    }
  } catch {
    status.value = 'invalid'
  } finally {
    busy.value = false
  }
}

function save() {
  if (!selected.value) return
  if (persist(runs.value.map((row) => row.id === selectedId.value ? { ...row, conclusion: conclusion.value } : row))) {
    status.value = 'saved'
  }
}

function exportOriginal() {
  const run = selected.value
  if (!run) return
  downloadJsonText(run.raw, run.kind === 'backtest' ? 'albt-entry-backtest.json' : 'albt-research-lab-report.json')
}
</script>

<template>
  <section class="panel run-registry">
    <h2>{{ t('researchLab.registry.title') }}</h2>
    <label>{{ t('researchLab.registry.import') }}
      <input type="file" accept=".json,application/json" :disabled="busy" @change="importReport" />
    </label>
    <p v-if="status" :role="status === 'invalid' || status === 'storage' ? 'alert' : 'status'">
      {{ t('researchLab.registry.' + status) }}
    </p>
    <p v-if="!runs.length">{{ t('researchLab.registry.empty') }}</p>
    <ul v-else class="run-list">
      <li v-for="run in runs" :key="run.id">
        <button type="button" :aria-expanded="selectedId === run.id" @click="view(run)">
          {{ run.name }} · {{ run.kind === 'backtest' ? run.fingerprint.slice(0, 8) + ' · ' + t('researchLab.registry.backtest') : run.archive.slice(0, 8) + ' / ' + run.configuration.slice(0, 8) }}
          <small v-if="run.kind === 'backtest'">
            {{ run.execution }} · {{ run.full.runs.map((item) => item.version).join(' / ') }}
            · {{ run.periods ? day(run.periods.research.start) + ' — ' + day(run.periods.validation.end - 1) + ' UTC' : t('entryBacktest.fullSample') }}
            · {{ t('researchLab.registry.costPairs') }} {{ [run.defaultCosts, ...run.groups].map((costs) => costs.fee + '/' + costs.slippage).join(', ') }}
          </small>
        </button>
      </li>
    </ul>
    <section v-if="selected" class="saved-run">
      <h3>{{ selected.name }} · {{ selected.version }}</h3>
      <RegisteredBacktest v-if="selected.kind === 'backtest'" :key="selected.id" :run="selected" />
      <template v-else>
        <p>{{ t(selected.unit === 'candidate' ? 'cases.statistics.byCandidate' : 'cases.statistics.bySnapshot') }}</p>
        <dl>
          <dt>{{ t('researchLab.archiveHash') }}</dt><dd><code>{{ selected.archive }}</code></dd>
          <dt>{{ t('researchLab.configHash') }}</dt><dd><code>{{ selected.configuration }}</code></dd>
          <template v-for="key in periodKeys" :key="key">
            <dt>{{ t('cases.periods.' + key) }}</dt>
            <dd>{{ selected[key].dates.start }} — {{ selected[key].dates.end }} UTC · {{ t('researchLab.registry.samples', { count: selected[key].samples }) }}</dd>
            <dd v-if="selected[key].rules.length">{{ selected[key].rules.map((item) => item.version).join(', ') }}</dd>
          </template>
        </dl>
      </template>
      <details :key="selected.id">
        <summary>{{ t('researchLab.registry.viewOriginal') }}</summary>
        <pre>{{ selected.raw }}</pre>
      </details>
      <button type="button" @click="exportOriginal">{{ t('researchLab.registry.exportOriginal') }}</button>
      <form @submit.prevent="save" @input="status = undefined">
        <label>{{ t('researchLab.registry.conclusion') }}
          <textarea v-model="conclusion" rows="4" maxlength="5000" />
        </label>
        <button type="submit">{{ t('researchLab.registry.save') }}</button>
      </form>
    </section>
  </section>
</template>

<style scoped>
.run-registry { margin-top: 12px; padding: 16px; overflow-wrap: anywhere; }
h2, h3 { font-size: 1.1rem; }
label { display: grid; gap: 4px; max-width: 42rem; }
input { max-width: 100%; }
.run-list { padding-inline-start: 1.2rem; }
.run-list li + li { margin-top: 5px; }
.run-list button { text-align: start; }
.run-list small { display: block; }
.saved-run { border-top: 1px solid var(--border); margin-top: 12px; padding-top: 12px; }
dt { font-weight: 600; }
dd { margin: 0 0 6px; }
pre { max-height: 22rem; overflow: auto; }
form { margin-top: 12px; }
form button, .saved-run > button { margin-top: 8px; }
summary { cursor: pointer; }
</style>
