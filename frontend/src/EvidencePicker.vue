<script setup lang="ts">
import { Check } from '@lucide/vue'
import ToolPopover from './ToolPopover.vue'

defineProps<{ options: { key: number; label: string }[]; selected: number; label: string }>()
defineEmits<{ select: [number] }>()
</script>

<template>
  <ToolPopover v-if="options.length > 1" :label="label" :count="options.length">
    <div class="tool-card-grid">
      <article v-for="option in options" :key="option.key" class="tool-card" :class="{ 'is-active': selected === option.key }">
        <button class="tool-card-toggle" type="button" :aria-pressed="selected === option.key" @click="$emit('select', option.key)">
          <span>{{ option.label }}</span><Check v-if="selected === option.key" :size="14" aria-hidden="true" />
        </button>
      </article>
    </div>
  </ToolPopover>
</template>
