<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { candidateLayers, type CandidateLayer } from './candidateLayers'

const props = defineProps<{ modelValue?: readonly CandidateLayer[] }>()
const emit = defineEmits<{ 'update:modelValue': [CandidateLayer[]] }>()
const { t } = useI18n()

function change(layer: CandidateLayer, event: Event) {
  const disabled = props.modelValue ?? []
  const enabled = (event.target as HTMLInputElement).checked
  emit('update:modelValue', enabled ? disabled.filter((item) => item !== layer) : [...disabled, layer])
}
</script>

<template>
  <details class="layer-menu">
    <summary>{{ t('structure.candidateLayers') }}</summary>
    <div class="layer-options">
      <label v-for="layer in candidateLayers" :key="layer">
        <input type="checkbox" :checked="!modelValue?.includes(layer)" @change="change(layer, $event)" />
        {{ t('structure.layer.' + layer) }}
      </label>
    </div>
  </details>
</template>

<style scoped>
.layer-menu { padding: 5px 9px; border-bottom: 1px solid var(--border); font-size: 0.86rem; }
summary { cursor: pointer; width: fit-content; }
.layer-options { display: flex; flex-wrap: wrap; gap: 4px 12px; margin-top: 4px; }
</style>
