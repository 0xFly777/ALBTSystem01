<script setup lang="ts">
import { onUnmounted, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'
import ChartPane from './ChartPane.vue'
import ChartWorkspace from './ChartWorkspace.vue'
import MarketFeed from './MarketFeed.vue'
import type { ChartSelection } from './chartRoute'
import { useMarketStatus } from './useMarketStatus'

const props = defineProps<{ detached?: ChartSelection }>()
const emit = defineEmits<{ selection: [ChartSelection] }>()
const { t } = useI18n()
const { status, error, instruments } = useMarketStatus()

watchEffect(() => {
  if (props.detached) document.title = 'ALBTSystem · ' + t('chartPane.title')
})
onUnmounted(() => { document.title = 'ALBTSystem' })
</script>

<template>
  <div v-if="detached" class="detached-market">
    <header>
      <strong>{{ t('marketFeed.title') }}</strong>
      <a href="#/market">{{ t('chartPane.back') }}</a>
    </header>
    <ChartPane :selection="detached" :instruments="instruments" detached @change="emit('selection', $event)" />
    <footer class="chart-attribution">
      <a href="https://www.tradingview.com/" target="_blank" rel="noopener noreferrer">TradingView Lightweight Charts™ · Copyright © 2025 TradingView, Inc.</a>
    </footer>
  </div>
  <div v-else class="market-terminal">
    <ChartWorkspace :instruments="instruments" />
    <details class="feed-details">
      <summary>{{ t('chartPane.feed') }} · {{ t('marketFeed.title') }}</summary>
      <MarketFeed :status="status" :error="error" />
    </details>
    <footer class="chart-attribution">
      <a href="https://www.tradingview.com/" target="_blank" rel="noopener noreferrer">TradingView Lightweight Charts™ · Copyright © 2025 TradingView, Inc.</a>
    </footer>
  </div>
</template>

<style scoped>
.detached-market {
  height: 100dvh;
  min-height: 315px;
  display: flex;
  flex-direction: column;
  padding: 10px;
  gap: 8px;
}
.detached-market header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px 12px;
}
.detached-market header a, .chart-attribution a { text-decoration: underline; }
.detached-market :deep(.chart-pane) { min-height: 245px; }
.feed-details {
  margin-top: 12px;
  padding: 10px 14px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--surface);
}
.feed-details summary { cursor: pointer; }
.feed-details :deep(section) { margin-block: 10px; }
.chart-attribution { color: var(--muted); font-size: 12px; padding-top: 5px; }
</style>
