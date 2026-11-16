<script setup lang="ts">
import { computed } from 'vue'
import { ChartNoAxesCombined, Check, Plus } from '@lucide/vue'
import { Button } from 'ant-design-vue'
import ToolPopover from './ToolPopover.vue'
import { useI18n } from 'vue-i18n'
import { defaultIndicator, indicatorKinds, maxPeriod, minPeriod, type IndicatorKind, type IndicatorSetting } from './indicators'

const props = defineProps<{ modelValue?: readonly IndicatorSetting[] }>()
const emit = defineEmits<{ 'update:modelValue': [IndicatorSetting[]] }>()
const { t } = useI18n()
const settings = computed(() => props.modelValue ?? [])
const cards = computed(() => indicatorKinds.map((kind) => ({
  kind, setting: settings.value.find((row) => row.kind === kind),
})))

function toggle(kind: IndicatorKind, setting?: IndicatorSetting) {
  if (setting) update({ ...setting, visible: !setting.visible })
  else emit('update:modelValue', [...settings.value, defaultIndicator(kind)])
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
  <ToolPopover :label="t('indicator.title')" :count="settings.filter((row) => row.visible).length">
    <template #icon><ChartNoAxesCombined :size="14" aria-hidden="true" /></template>
    <div class="tool-card-grid" :aria-label="t('indicator.title')">
      <article v-for="card in cards" :key="card.kind" class="tool-card" :class="{ 'is-active': card.setting?.visible }">
        <button class="tool-card-toggle" type="button" :aria-pressed="Boolean(card.setting?.visible)"
          @click="toggle(card.kind, card.setting)">
          <strong>{{ t('indicator.kind.' + card.kind) }}</strong>
          <component :is="card.setting?.visible ? Check : Plus" :size="15" aria-hidden="true" />
        </button>
        <template v-if="card.setting">
          <label v-for="field in fields(card.setting)" :key="field.key" class="tool-number">
            <span>{{ t('indicator.field.' + field.key) }}</span>
            <input type="number" :min="field.min" :max="field.max" :step="field.step" :value="field.value"
              :aria-label="t('indicator.fieldFor', { name: t('indicator.kind.' + card.kind), field: t('indicator.field.' + field.key) })"
              @input="changeNumber(card.setting!, field, $event)" @change="changeNumber(card.setting!, field, $event, true)" />
          </label>
          <Button type="text" size="small" :aria-label="t('indicator.removeFor', { name: t('indicator.kind.' + card.kind) })"
            @click="emit('update:modelValue', settings.filter((item) => item.kind !== card.kind))">{{ t('indicator.remove') }}</Button>
        </template>
      </article>
    </div>
  </ToolPopover>
</template>
