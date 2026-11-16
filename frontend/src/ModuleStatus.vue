<script setup lang="ts">
import { Button, Card, Tag } from 'ant-design-vue'
import { useI18n } from 'vue-i18n'
import { computed } from 'vue'
import type { SystemStatus } from './api'
import { modules, type Module } from './routes'
import SystemSummary from './SystemSummary.vue'

const props = defineProps<{ module: Module; status?: SystemStatus }>()
const { t } = useI18n()
const destinations: Partial<Record<Module, { route: string; label: string }>> = {
  intelligence: { route: '#/settings/providers', label: 'sections.providers' },
  strategies: { route: '#/priceAction', label: 'modules.priceAction' },
  backtests: { route: '#/market', label: 'modules.market' },
  trading: { route: '#/settings/modes', label: 'sections.modes' },
  risk: { route: '#/settings/limits', label: 'sections.limits' },
  lab: { route: '#/priceAction', label: 'modules.priceAction' },
}
const destination = computed(() => destinations[props.module])
</script>

<template>
  <Card size="small" class="module-status">
    <div class="module-status-heading">
      <component :is="modules[module]" :size="22" aria-hidden="true" />
      <p>{{ t('moduleEmpty.' + module) }}</p>
    </div>
    <template v-if="module === 'trading' || module === 'risk'">
      <div class="module-safety">
        <Tag v-if="status?.mode === 'PAPER'" color="cyan">{{ t('paper') }}</Tag>
        <SystemSummary :status="status" modes-only />
      </div>
    </template>
    <Button v-if="destination" size="small" :href="destination.route">{{ t(destination.label) }}</Button>
  </Card>
</template>

<style scoped>
.module-status-heading { display: flex; align-items: center; gap: 9px; margin-bottom: 11px; }
.module-status-heading svg { color: var(--accent); }
.module-safety { border-block: 1px solid var(--border); margin-bottom: 12px; padding: 8px 0; }
</style>
