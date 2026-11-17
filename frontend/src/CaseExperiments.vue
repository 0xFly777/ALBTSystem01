<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { experimentDocument, readExperiment, type ExperimentState } from './caseExperiment'
import { downloadJson } from './downloadJson'

const props = defineProps<{ state: ExperimentState }>()
const emit = defineEmits<{ load: [state: ExperimentState] }>()
const { t } = useI18n()
const storageKey = 'albt.caseExperiments.v1'
const name = ref('')
const selected = ref('')
const documents = shallowRef<ReturnType<typeof readExperiment>[]>([])
const status = ref<'saved' | 'loaded' | 'invalid' | 'storage'>()
const draft = computed(() => experimentDocument(name.value, props.state))

try {
  const saved: unknown = JSON.parse(localStorage.getItem(storageKey) ?? '[]')
  if (!Array.isArray(saved)) throw new Error('experiments')
  documents.value = saved.map(readExperiment)
} catch {
  status.value = 'storage'
}

function save() {
  if (!draft.value) return
  const doc = readExperiment(draft.value)
  const next = documents.value.filter((item) => item.name !== doc.name)
  next.push(doc)
  try {
    localStorage.setItem(storageKey, JSON.stringify(next))
    documents.value = next
    selected.value = doc.name
    status.value = 'saved'
  } catch {
    status.value = 'storage'
  }
}

function apply(doc: ReturnType<typeof readExperiment>) {
  name.value = doc.name
  emit('load', doc.state)
  status.value = 'loaded'
}

function loadSaved() {
  const doc = documents.value.find((item) => item.name === selected.value)
  if (doc) apply(doc)
}

async function loadFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  try {
    if (file.size > 256_000) throw new Error('experiment size')
    apply(readExperiment(JSON.parse(await file.text())))
    selected.value = ''
  } catch {
    status.value = 'invalid'
  }
}

function download() {
  if (draft.value) downloadJson(draft.value, 'albt-research-experiment.json')
}
</script>

<template>
  <details class="case-experiments">
    <summary>{{ t('cases.experiment.title') }}</summary>
    <p>{{ t('cases.experiment.hint') }}</p>
    <div class="experiment-controls">
      <label>{{ t('cases.experiment.name') }} <input v-model="name" maxlength="100" /></label>
      <button type="button" :disabled="!draft" @click="save">{{ t('cases.experiment.save') }}</button>
      <button type="button" :disabled="!draft" @click="download">{{ t('cases.experiment.download') }}</button>
    </div>
    <div class="experiment-controls">
      <label>{{ t('cases.experiment.savedList') }}
        <select v-model="selected">
          <option value="">{{ t('cases.experiment.choose') }}</option>
          <option v-for="doc in documents" :key="doc.name" :value="doc.name">{{ doc.name }}</option>
        </select>
      </label>
      <button type="button" :disabled="!selected" @click="loadSaved">{{ t('cases.experiment.load') }}</button>
      <label>{{ t('cases.experiment.loadFile') }} <input type="file" accept=".json,application/json" @change="loadFile" /></label>
    </div>
    <p v-if="status" :role="status === 'invalid' || status === 'storage' ? 'alert' : 'status'">{{ t('cases.experiment.' + status) }}</p>
  </details>
</template>

<style scoped>
.case-experiments { margin-bottom: 14px; }
summary { cursor: pointer; font-weight: 600; }
p { margin: 8px 0; }
.experiment-controls { display: flex; flex-wrap: wrap; gap: 8px 12px; margin-top: 8px; }
label { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; min-width: 0; }
input, select { max-width: 100%; }
</style>
