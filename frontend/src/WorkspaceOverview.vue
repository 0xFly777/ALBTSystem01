<script setup lang="ts">
import { Card, Button, Tag } from 'ant-design-vue'
import { Activity, ChartCandlestick, Database, ShieldCheck } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { SystemInfo, SystemStatus } from './api'
import SystemSummary from './SystemSummary.vue'

const props = defineProps<{
  info?: SystemInfo
  status?: SystemStatus
  health: 'loading' | 'ok' | 'unavailable'
}>()
const { t } = useI18n()
const items = computed(() => [
  { label: 'backend', value: props.health === 'ok' ? 'healthy' : props.health === 'loading' ? 'connecting' : 'unavailable', icon: Activity },
  { label: 'database', value: props.status?.database === 'ok' ? 'healthy' : props.health === 'loading' ? 'connecting' : 'unavailable', icon: Database },
  { label: 'mode', value: props.status?.mode === 'PAPER' ? 'paper' : 'unavailable', icon: ShieldCheck },
])
</script>

<template>
  <div class="overview">
    <div class="overview-status">
      <Card v-for="item in items" :key="item.label" size="small">
        <div class="overview-metric">
          <div class="overview-icon"><component :is="item.icon" :size="19" aria-hidden="true" /></div>
          <div><p>{{ t(item.label) }}</p><strong>{{ t(item.value) }}</strong></div>
        </div>
      </Card>
    </div>
    <div class="overview-work">
      <Card :title="t('modules.market')" size="small">
        <template #extra><Tag>Testnet</Tag></template>
        <p>{{ t('workspace.marketDescription') }}</p>
        <Button href="#/market" type="primary"><template #icon><ChartCandlestick :size="15" /></template>{{ t('workspace.openMarket') }}</Button>
      </Card>
      <Card :title="t('modules.priceAction')" size="small">
        <p>{{ t('workspace.researchDescription') }}</p>
        <Button href="#/priceAction">{{ t('structure.title') }}</Button>
      </Card>
    </div>
    <Card :title="t('sections.diagnostics')" size="small">
      <template #extra><a href="#/settings/diagnostics">{{ t('workspace.details') }}</a></template>
      <SystemSummary :info="info" :status="status" :health="health" />
    </Card>
  </div>
</template>

<style scoped>
.overview { display: grid; gap: 12px; max-width: 1160px; }
.overview-status, .overview-work { display: grid; gap: 12px; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.overview-work { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.overview-work p { margin-bottom: 12px; }
.overview-metric { display: flex; align-items: center; gap: 10px; }
.overview-metric strong { font-size: 18px; font-weight: 680; }
.overview-icon { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 7px; color: var(--accent); background: var(--selected); }
@media (max-width: 620px) { .overview-status { grid-template-columns: 1fr; gap: 7px; } .overview-work { grid-template-columns: 1fr; } }
</style>
