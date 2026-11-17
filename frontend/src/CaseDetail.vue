<script setup lang="ts">
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import type { CandidateContextScore, SignalBarQuality } from './api'
import type { ArchiveRow, CaseAnnotation } from './archiveBackup'
import { excursionPolicy } from './caseExcursion'
import CandidateScores from './CandidateScores.vue'

const props = defineProps<{ row: ArchiveRow; saveAnnotation: (id: string, annotation: CaseAnnotation) => boolean; patternLabel: string; intervalLabel: string }>()
defineEmits<{ close: [] }>()
const { t, d, n } = useI18n()
const notes = ref('')
const tags = ref('')
const status = ref<'saved' | 'error'>()
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' }) + ' UTC'
const quality = props.row.evidence.signal_bar_quality as SignalBarQuality
const context = props.row.evidence.context_score as CandidateContextScore

watch(() => props.row.annotation, (annotation) => {
  notes.value = annotation?.notes ?? ''
  tags.value = annotation?.tags.join(', ') ?? ''
}, { immediate: true })

function save() {
  const labels = [...new Set(tags.value.split(/[,，]/).map((tag) => tag.trim()).filter(Boolean))]
  const saved = props.saveAnnotation(props.row.id, { notes: notes.value, tags: labels })
  status.value = saved ? 'saved' : 'error'
}
</script>

<template>
  <section class="case-detail" aria-labelledby="case-detail-title">
    <header>
      <h2 id="case-detail-title">{{ patternLabel }} · {{ row.instrument }} · {{ intervalLabel }}</h2>
      <button type="button" @click="$emit('close')">{{ t('cases.close') }}</button>
    </header>
    <dl>
      <dt>{{ t('cases.open') }}</dt><dd>{{ utc(row.open) }}</dd>
      <dt>{{ t('structure.available') }}</dt><dd>{{ utc(row.available) }} · {{ row.rule }}</dd>
      <dt>{{ t('cases.result') }}</dt><dd>{{ t('cases.results.' + row.result) }}</dd>
      <template v-if="row.outcome">
        <dt>{{ t('cases.outcomeCandle') }}</dt><dd>{{ utc(row.outcome.open) }} · {{ row.outcome.close }}</dd>
        <dt>{{ t('cases.outcomeAvailable') }}</dt><dd>{{ utc(row.outcome.available) }}</dd>
      </template>
      <CandidateScores :quality="quality" :context-score="context" />
    </dl>
    <h3>{{ t('cases.excursion.title') }}</h3>
    <p>{{ t('cases.excursion.policy', { count: excursionPolicy.window_bars }) }}</p>
    <dl>
      <template v-if="'referencePrice' in row.excursion">
        <dt>{{ t('cases.excursion.reference') }}</dt>
        <dd>{{ row.excursion.referencePrice }} · {{ t('structure.breakDirection.' + row.excursion.direction) }}</dd>
      </template>
      <template v-if="row.excursion.status === 'complete'">
        <dt>MFE</dt><dd>{{ n(row.excursion.mfe_percent, { maximumFractionDigits: 3 }) }}%</dd>
        <dt>MAE</dt><dd>{{ n(row.excursion.mae_percent, { maximumFractionDigits: 3 }) }}%</dd>
      </template>
      <template v-else>
        <dt>{{ t('cases.excursion.unavailable') }}</dt><dd>{{ t('cases.excursion.reason.' + row.excursion.status) }}</dd>
      </template>
    </dl>
    <h3>{{ t('structure.swings') }}</h3>
    <ul>
      <li v-for="(swing, index) in row.swings" :key="index">
        {{ t('structure.' + swing.kind) }} {{ swing.price }} · {{ utc(swing.open) }} ·
        {{ t('structure.confirmed') }} {{ utc(swing.confirmed) }}
      </li>
    </ul>
    <details>
      <summary>{{ t('cases.evidence') }}</summary>
      <pre>{{ JSON.stringify(row.evidence, null, 2) }}</pre>
    </details>
    <form @submit.prevent="save" @input="status = undefined">
      <label>{{ t('cases.notes') }}<textarea v-model="notes" rows="4" maxlength="5000" /></label>
      <label>{{ t('cases.tags') }}<input v-model="tags" maxlength="500" :placeholder="t('cases.tagsHint')" /></label>
      <button type="submit">{{ t('cases.save') }}</button>
      <span v-if="status === 'saved'" role="status">{{ t('cases.saved') }}</span>
      <span v-if="status === 'error'" role="alert">{{ t('cases.annotationError') }}</span>
    </form>
  </section>
</template>

<style scoped>
.case-detail { margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--border); overflow-wrap: anywhere; }
header { display: flex; align-items: start; justify-content: space-between; gap: 12px; }
h2, h3 { font-size: 1rem; }
dl { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 2fr); gap: 6px 16px; }
dt { font-weight: 600; }
dd { margin: 0; }
pre { max-height: 18rem; overflow: auto; }
form { display: grid; gap: 10px; margin-top: 14px; }
form label { display: grid; gap: 4px; }
form button { justify-self: start; }
</style>
