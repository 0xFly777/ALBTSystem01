<script setup lang="ts">
import { ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import EntryRuleLab from './EntryRuleLab.vue'
import ResearchRegistry from './ResearchRegistry.vue'
import CaseRuleTable from './CaseRuleTable.vue'
import { downloadJson } from './downloadJson'
import { readFrozenInput, researchReport } from './researchReport'

const { t } = useI18n()
const archive = shallowRef<File>()
const configuration = shallowRef<File>()
const busy = ref(false)
const failed = ref(false)
const report = shallowRef<ReturnType<typeof researchReport>>()
const periodKeys = ['research', 'validation'] as const

function select(event: Event, key: 'archive' | 'configuration') {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (key === 'archive') archive.value = file
  else configuration.value = file
  report.value = undefined
  failed.value = false
}

async function run() {
  if (!archive.value || !configuration.value || busy.value) return
  busy.value = true
  failed.value = false
  report.value = undefined
  try {
    const [dataset, config] = await Promise.all([
      readFrozenInput(archive.value, 20_000_000),
      readFrozenInput(configuration.value, 256_000),
    ])
    report.value = researchReport(dataset.data, config.data, { archive: dataset.sha256, configuration: config.sha256 })
  } catch {
    failed.value = true
  } finally {
    busy.value = false
  }
}

function exportReport() {
  if (report.value) downloadJson(report.value, 'albt-research-lab-report.json')
}
</script>

<template>
  <section class="panel lab-workspace">
    <h2>{{ t('researchLab.title') }}</h2>
    <p>{{ t('researchLab.instructions') }}</p>
    <form @submit.prevent="run">
      <label>{{ t('researchLab.archive') }}
        <input type="file" accept=".json,application/json" :disabled="busy" @change="select($event, 'archive')" />
      </label>
      <label>{{ t('researchLab.configuration') }}
        <input type="file" accept=".json,application/json" :disabled="busy" @change="select($event, 'configuration')" />
      </label>
      <button type="submit" :disabled="busy || !archive || !configuration">{{ t('researchLab.run') }}</button>
    </form>
    <p v-if="busy" role="status">{{ t('researchLab.running') }}</p>
    <p v-if="failed" role="alert">{{ t('researchLab.invalid') }}</p>
    <section v-if="report" class="lab-results">
      <h2>{{ report.experiment.name }}</h2>
      <p>{{ t('researchLab.counts', { total: report.archive_snapshot_count, filtered: report.filtered_snapshot_count }) }}
        · {{ t(report.sample_unit === 'candidate' ? 'cases.statistics.byCandidate' : 'cases.statistics.bySnapshot') }}</p>
      <dl>
        <dt>{{ t('researchLab.archiveHash') }}</dt><dd><code>{{ report.input_sha256.archive }}</code></dd>
        <dt>{{ t('researchLab.configHash') }}</dt><dd><code>{{ report.input_sha256.configuration }}</code></dd>
      </dl>
      <button type="button" @click="exportReport">{{ t('researchLab.download') }}</button>
      <section v-for="key in periodKeys" :key="key" class="lab-period">
        <h3>{{ t('cases.periods.' + key) }} · {{ report.experiment.state.periods[key].start }} — {{ report.experiment.state.periods[key].end }} UTC</h3>
        <p>{{ t('cases.periods.counts', { count: report.periods[key].sample_count, excluded: report.periods[key].excluded_after_boundary_count }) }}</p>
        <CaseRuleTable :versions="report.periods[key].versions" />
        <details v-if="report.periods[key].sample_ids.length">
          <summary>{{ t('researchLab.samples') }}</summary>
          <ul><li v-for="id in report.periods[key].sample_ids" :key="id"><code>{{ id }}</code></li></ul>
        </details>
      </section>
    </section>
  </section>
  <EntryRuleLab />
  <ResearchRegistry />
</template>

<style scoped>
.lab-workspace { padding: 16px; overflow-wrap: anywhere; }
h2 { font-size: 1.1rem; }
h3 { font-size: 1rem; }
p { margin: 8px 0; }
form { display: flex; flex-wrap: wrap; align-items: end; gap: 12px; }
label { display: grid; gap: 4px; min-width: 0; }
input { max-width: 100%; }
.lab-results, .lab-period { margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--border); }
dt { font-weight: 600; }
dd { margin: 0 0 6px; }
details { margin-top: 8px; }
summary { cursor: pointer; }
</style>
