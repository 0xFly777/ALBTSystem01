<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { defaultIndicator, indicatorKinds, maxPeriod, minPeriod, type IndicatorKind, type IndicatorSetting } from './indicators'

const props = defineProps<{ modelValue?: readonly IndicatorSetting[] }>()
const emit = defineEmits<{ 'update:modelValue': [IndicatorSetting[]] }>()
const { t } = useI18n()
const choice = ref<IndicatorKind | ''>('')
const settings = computed(() => props.modelValue ?? [])
const options = computed(() => indicatorKinds.filter((kind) => !settings.value.some((row) => row.kind === kind)))

function add() {
  if (!choice.value || !options.value.includes(choice.value)) return
  emit('update:modelValue', [...settings.value, defaultIndicator(choice.value)])
  choice.value = ''
}

function update(next: IndicatorSetting) {
  emit('update:modelValue', settings.value.map((row) => row.kind === next.kind ? next : row))
}

type NumericField = { key: 'period' | 'deviation' | 'fast' | 'slow' | 'signal'; value: number; min: number; max: number; step: number }

function fields(row: IndicatorSetting): NumericField[] {
  if (row.kind === 'volume') return []
  if (row.kind === 'macd') return [
    { key: 'fast', value: row.fast, min: minPeriod, max: row.slow - 1, step: 1 },
    { key: 'slow', value: row.slow, min: row.fast + 1, max: maxPeriod, step: 1 },
    { key: 'signal', value: row.signal, min: minPeriod, max: maxPeriod, step: 1 },
  ]
  const period: NumericField = { key: 'period', value: row.period, min: minPeriod, max: maxPeriod, step: 1 }
  return row.kind === 'bollinger'
    ? [period, { key: 'deviation', value: row.deviation, min: 0.5, max: 5, step: 0.1 }]
    : [period]
}

function changeNumber(row: IndicatorSetting, field: NumericField, event: Event, finalize = false) {
  const input = event.target as HTMLInputElement
  const value = input.valueAsNumber
  if (Number.isFinite(value) && value >= field.min && value <= field.max && (field.step !== 1 || Number.isInteger(value))) {
    update({ ...row, [field.key]: value })
  } else if (finalize) input.value = String(field.value)
}
</script>

<template>
  <details class="indicator-menu">
    <summary>{{ t('indicator.title') }} <span v-if="settings.length">· {{ settings.length }}</span></summary>
    <div class="indicator-controls">
      <select v-model="choice" :disabled="!options.length" :aria-label="t('indicator.choose')">
        <option disabled value="">{{ t('indicator.choose') }}</option>
        <option v-for="kind in options" :key="kind" :value="kind">{{ t('indicator.kind.' + kind) }}</option>
      </select>
      <button type="button" :disabled="!choice" @click="add">{{ t('indicator.add') }}</button>
    </div>
    <ul v-if="settings.length">
      <li v-for="row in settings" :key="row.kind" class="indicator-controls">
        <label>
          <input type="checkbox" :checked="row.visible" @change="update({ ...row, visible: ($event.target as HTMLInputElement).checked })" />
          {{ t('indicator.kind.' + row.kind) }}
        </label>
        <label v-for="field in fields(row)" :key="field.key">
          {{ t('indicator.field.' + field.key) }}
          <input type="number" :min="field.min" :max="field.max" :step="field.step" :value="field.value"
            :aria-label="t('indicator.fieldFor', { name: t('indicator.kind.' + row.kind), field: t('indicator.field.' + field.key) })"
            @input="changeNumber(row, field, $event)" @change="changeNumber(row, field, $event, true)" />
        </label>
        <button type="button" :aria-label="t('indicator.removeFor', { name: t('indicator.kind.' + row.kind) })"
          @click="emit('update:modelValue', settings.filter((item) => item.kind !== row.kind))">{{ t('indicator.remove') }}</button>
      </li>
    </ul>
  </details>
</template>

<style scoped>
.indicator-menu { max-height: 135px; overflow: auto; padding: 5px 9px; border-bottom: 1px solid var(--border); font-size: .86rem; }
summary { cursor: pointer; width: fit-content; }
.indicator-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 5px; }
ul { margin: 0; padding: 0; list-style: none; }
select, button, input[type='number'] { border: 1px solid var(--control-border); border-radius: 5px; background: var(--surface-control); color: inherit; }
select, button { width: auto; min-height: 28px; padding: 3px 6px; }
input[type='number'] { width: 60px; font: inherit; }
</style>
