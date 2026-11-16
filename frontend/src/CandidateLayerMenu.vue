<script setup lang="ts">
import { Check, Layers3, Plus } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { candidateLayers, type CandidateLayer } from './candidateLayers'
import ToolPopover from './ToolPopover.vue'

const props = defineProps<{ modelValue?: readonly CandidateLayer[] }>()
const emit = defineEmits<{ 'update:modelValue': [CandidateLayer[]] }>()
const { t } = useI18n()

function toggle(layer: CandidateLayer) {
  const disabled = props.modelValue ?? []
  emit('update:modelValue', disabled.includes(layer) ? disabled.filter((item) => item !== layer) : [...disabled, layer])
}
</script>

<template>
  <ToolPopover :label="t('structure.candidateLayers')" :count="candidateLayers.length - (modelValue?.length ?? 0)">
    <template #icon><Layers3 :size="14" aria-hidden="true" /></template>
    <div class="tool-card-grid" :aria-label="t('structure.candidateLayers')">
      <article v-for="layer in candidateLayers" :key="layer" class="tool-card" :class="{ 'is-active': !modelValue?.includes(layer) }">
        <button class="tool-card-toggle" type="button" :aria-pressed="!modelValue?.includes(layer)" @click="toggle(layer)">
          <strong>{{ t('structure.layer.' + layer) }}</strong>
          <component :is="!modelValue?.includes(layer) ? Check : Plus" :size="15" aria-hidden="true" />
        </button>
      </article>
    </div>
  </ToolPopover>
</template>
