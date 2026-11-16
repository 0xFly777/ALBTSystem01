<script setup lang="ts">
import { Button, Popover } from 'ant-design-vue'

defineProps<{ label: string; count?: number }>()
</script>

<template>
  <Popover trigger="click" placement="bottomLeft">
    <template #content><div class="tool-popover-panel"><slot /></div></template>
    <Button size="small" class="tool-trigger">
      <slot name="icon" />
      {{ label }}<span v-if="count !== undefined" class="tool-count">{{ count }}</span>
    </Button>
  </Popover>
</template>
