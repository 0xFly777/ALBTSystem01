<script setup lang="ts">
import { nextTick, onUnmounted, ref, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, Tag } from 'ant-design-vue'
import ChartPane from './ChartPane.vue'
import ChartWorkspace from './ChartWorkspace.vue'
import MarketFeed from './MarketFeed.vue'
import ReplayWorkspace from './ReplayWorkspace.vue'
import type { ChartSelection, ReplayAnchor } from './chartRoute'
import { useMarketStatus } from './useMarketStatus'

const props = defineProps<{ detached?: ChartSelection }>()
const emit = defineEmits<{ selection: [ChartSelection] }>()
const { t } = useI18n()
const replay = ref(false)
const anchor = ref<ReplayAnchor>()
let returnFocus: HTMLElement | undefined
function openReplay(location?: ReplayAnchor) {
  returnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : undefined
  anchor.value = location
  replay.value = true
}
async function returnToChart() {
  replay.value = false
  await nextTick()
  returnFocus?.focus({ preventScroll: true })
  returnFocus = undefined
}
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
    <ChartPane v-show="!replay" :selection="detached" :instruments="instruments" :suspended="replay"
      detached @change="emit('selection', $event)" @replay="openReplay" />
    <template v-if="replay">
      <Button size="small" @click="returnToChart">{{ t('replay.live') }}</Button>
      <ReplayWorkspace :instruments="instruments" :anchor="anchor" />
    </template>
    <footer class="chart-attribution">
      <a href="https://www.tradingview.com/" target="_blank" rel="noopener noreferrer">TradingView Lightweight Charts™ · Copyright © 2025 TradingView, Inc.</a>
    </footer>
  </div>
  <div v-else class="market-terminal">
    <template v-if="replay">
      <div class="market-modes" role="group" :aria-label="t('modules.market')">
        <Button size="small" @click="returnToChart">{{ t('replay.live') }}</Button>
        <Button size="small" type="primary" :aria-pressed="true">{{ t('replay.title') }}</Button>
      </div>
      <ReplayWorkspace :instruments="instruments" :anchor="anchor" />
    </template>
    <ChartWorkspace v-show="!replay" :instruments="instruments" :suspended="replay" @replay="openReplay">
      <template #modes>
        <div class="market-modes" role="group" :aria-label="t('modules.market')">
          <Button size="small" type="primary" :aria-pressed="true">{{ t('replay.live') }}</Button>
          <Button size="small" @click="openReplay()">{{ t('replay.title') }}</Button>
          <Tag class="network-tag">Testnet</Tag>
        </div>
      </template>
    </ChartWorkspace>
    <details v-if="!replay" class="feed-details">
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
.market-modes { display: flex; flex-wrap: wrap; align-items: center; gap: 5px; margin-bottom: 5px; }
.layout-bar .market-modes { margin: 0; }
.network-tag { margin-inline: 2px 0; }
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
