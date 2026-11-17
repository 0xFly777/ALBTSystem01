<script setup lang="ts">
import { useI18n } from 'vue-i18n'

interface Fill {
  fill_ms: number
  notice_ms: number
  fill_price: string
}

defineProps<{
  trades: readonly { candidate: { code: string; open_ms: number }; entry: Fill; exit: Fill; net_pnl: string }[]
}>()

const { t, d } = useI18n()
const utc = (ms: number) => d(new Date(ms), { dateStyle: 'short', timeStyle: 'medium', timeZone: 'UTC' })
</script>

<template>
  <div class="backtest-table">
    <table>
      <thead><tr>
        <th scope="col">{{ t('structure.candidate') }} (UTC)</th>
        <th scope="col">{{ t('entryBacktest.entry') }} (UTC)</th>
        <th scope="col">{{ t('entryBacktest.exit') }} (UTC)</th>
        <th scope="col">{{ t('entryBacktest.net') }}</th>
      </tr></thead>
      <tbody>
        <tr v-for="trade in trades" :key="trade.candidate.code + ':' + trade.candidate.open_ms">
          <td>{{ trade.candidate.code }} · {{ utc(trade.candidate.open_ms) }}</td>
          <td>{{ utc(trade.entry.fill_ms) }} · {{ trade.entry.fill_price }}<br />{{ t('entryBacktest.notice') }} {{ utc(trade.entry.notice_ms) }}</td>
          <td>{{ utc(trade.exit.fill_ms) }} · {{ trade.exit.fill_price }}<br />{{ t('entryBacktest.notice') }} {{ utc(trade.exit.notice_ms) }}</td>
          <td>{{ trade.net_pnl }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.backtest-table { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: start; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
</style>
