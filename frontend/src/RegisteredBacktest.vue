<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { readRun } from './researchRegistry'
import BacktestTrades from './BacktestTrades.vue'

const props = defineProps<{ run: Extract<ReturnType<typeof readRun>, { kind: 'backtest' }> }>()
const { t, d } = useI18n()
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })
const sections = computed(() => {
  const { full, periods, defaultCosts, groups } = props.run
  const result = [{ name: t('entryBacktest.fullSample'), ...defaultCosts, windows: [{ key: 'full', ...full }] }]
  if (!periods) return result
  const windows = (value: typeof periods) => [
    { key: 'research', ...value.research }, { key: 'validation', ...value.validation },
  ]
  return [...result,
    { name: t('entryBacktest.sensitivity.default'), ...defaultCosts, windows: windows(periods) },
    ...groups.map((group, index) => ({
      name: t('entryBacktest.sensitivity.scenario', { number: index + 1 }), ...group, windows: windows(group.periods),
    })),
  ]
})
</script>

<template>
  <div class="registered-backtest">
    <dl>
      <dt>{{ t('researchLab.registry.sampleHash') }}</dt><dd><code>{{ run.fingerprint }}</code></dd>
      <dt>{{ t('researchLab.registry.execution') }}</dt><dd>{{ run.execution }}</dd>
    </dl>
    <details v-for="group in sections" :key="group.name">
      <summary>{{ group.name }} · {{ t('entryBacktest.sensitivity.fee') }} {{ group.fee }} · {{ t('entryBacktest.sensitivity.slippage') }} {{ group.slippage }}</summary>
      <section v-for="window in group.windows" :key="window.key" class="registered-window">
        <h4>{{ window.key === 'full' ? t('entryBacktest.fullSample') : t('cases.periods.' + window.key) }} ·
          {{ utc(window.start) }} — {{ utc(window.end) }} UTC</h4>
        <section v-for="row in window.runs" :key="row.key">
          <h5>{{ t('researchLab.entryComparison.' + row.key) }} · {{ row.version }}</h5>
          <p>{{ t('researchLab.registry.backtestCounts', { completed: row.completed, skipped: row.skipped, net: row.net }) }}</p>
          <BacktestTrades v-if="row.trades.length" :trades="row.trades" />
        </section>
      </section>
    </details>
  </div>
</template>

<style scoped>
dt { font-weight: 600; }
dd { margin: 0 0 6px; }
details { margin: 8px 0; }
summary { cursor: pointer; }
.registered-window { border-top: 1px solid var(--border); margin-top: 8px; padding-top: 8px; }
h4, h5, p { margin: 6px 0; }
</style>
