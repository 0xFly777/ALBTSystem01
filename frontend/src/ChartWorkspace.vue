<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'
import { Maximize, Minimize } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { MarketInstrument } from './api'
import ChartPane from './ChartPane.vue'
import { limitSplit, loadChartLayout, maxSplit, minSplit, saveChartLayout, type PaneCount, type Split } from './chartLayout'
import { detachedChartHash, type ChartSelection } from './chartRoute'

const props = defineProps<{ instruments: MarketInstrument[] }>()
const { t } = useI18n()
const workspaceId = useId()
const layout = ref(loadChartLayout())
const mountedPanes = ref(layout.value.count)
const maximized = ref<number | null>(null)
const popupBlocked = ref(false)
const grid = ref<HTMLElement>()
const layoutOptions = [
  { count: 1, label: 'one' }, { count: 2, label: 'two' }, { count: 4, label: 'four' },
] as const
const splits = computed<Split[]>(() => {
  if (maximized.value !== null || layout.value.count === 1) return []
  return layout.value.count === 2 ? ['columns'] : ['columns', 'rows']
})
const gridStyle = computed(() => ({
  '--left': `${layout.value.columns}fr`,
  '--right': `${100 - layout.value.columns}fr`,
  '--top': `${layout.value.rows}fr`,
  '--bottom': `${100 - layout.value.rows}fr`,
}))

watch(() => props.instruments, (instruments) => {
  if (instruments.length === 0) return
  let changed = false
  layout.value.panes.forEach((selection, index) => {
    if (selection.instrument) return
    selection.instrument = instruments[index % instruments.length].symbol
    changed = true
  })
  if (changed) saveChartLayout(layout.value)
}, { immediate: true })

function setCount(count: PaneCount) {
  layout.value.count = count
  if (count > mountedPanes.value) mountedPanes.value = count
  maximized.value = null
  saveChartLayout(layout.value)
}

function updateSelection(index: number, selection: ChartSelection) {
  layout.value.panes[index] = selection
  saveChartLayout(layout.value)
}

function detach(selection: ChartSelection) {
  popupBlocked.value = false
  try {
    const popup = window.open(detachedChartHash(selection), '_blank', 'popup')
    if (popup) {
      popup.opener = null
      return
    }
  } catch {
    // Display the same feedback if the browser rejects window creation.
  }
  popupBlocked.value = true
}

let drag: { id: number; split: Split; start: number; percent: number; extent: number } | undefined

function startDrag(event: PointerEvent, split: Split) {
  if (event.button !== 0 || drag || !grid.value) return
  const separator = event.currentTarget as HTMLElement
  const columnSplit = split === 'columns'
  const extent = columnSplit
    ? grid.value.clientWidth - separator.offsetWidth
    : grid.value.clientHeight - separator.offsetHeight
  if (extent <= 0) return
  separator.setPointerCapture(event.pointerId)
  drag = {
    id: event.pointerId, split, extent,
    start: columnSplit ? event.clientX : event.clientY,
    percent: layout.value[split],
  }
}

function moveDrag(event: PointerEvent) {
  if (!drag || drag.id !== event.pointerId) return
  const position = drag.split === 'columns' ? event.clientX : event.clientY
  layout.value[drag.split] = limitSplit(drag.percent + 100 * (position - drag.start) / drag.extent)
}

function finishDrag(event: PointerEvent) {
  if (!drag || drag.id !== event.pointerId) return
  drag = undefined
  saveChartLayout(layout.value)
}

function resizeByKey(event: KeyboardEvent, split: Split) {
  const earlier = split === 'columns' ? 'ArrowLeft' : 'ArrowUp'
  const later = split === 'columns' ? 'ArrowRight' : 'ArrowDown'
  const adjustments: Record<string, number> = {
    [earlier]: layout.value[split] - 5,
    [later]: layout.value[split] + 5,
    Home: minSplit,
    End: maxSplit,
  }
  if (!Object.hasOwn(adjustments, event.key)) return
  event.preventDefault()
  layout.value[split] = limitSplit(adjustments[event.key])
  saveChartLayout(layout.value)
}
</script>

<template>
  <section class="chart-workspace" :aria-label="t('chartLayout.title')">
    <div class="layout-bar">
      <h2>{{ t('chartLayout.title') }}</h2>
      <div class="layout-options" role="group" :aria-label="t('chartLayout.layouts')">
        <button v-for="option in layoutOptions" :key="option.count" type="button"
          :aria-pressed="layout.count === option.count" @click="setCount(option.count)">
          {{ t('chartLayout.' + option.label) }}
        </button>
      </div>
    </div>
    <p v-if="popupBlocked" class="popup-status" role="status">{{ t('chartLayout.popupBlocked') }}</p>
    <div ref="grid" class="chart-grid" :class="[`count-${layout.count}`, { maximized: maximized !== null }]" :style="gridStyle">
      <div v-for="index in mountedPanes" v-show="maximized === null ? index <= layout.count : index === maximized"
        :id="`${workspaceId}-pane-${index}`" :key="index" class="chart-slot" :class="`pane-${index}`">
        <ChartPane :selection="layout.panes[index - 1]" :instruments="instruments" :collect="index <= layout.count"
          @change="updateSelection(index - 1, $event)" @detach="detach(layout.panes[index - 1])">
          <template v-if="layout.count > 1" #actions>
            <button type="button"
              :aria-label="t(maximized === index ? 'chartLayout.restore' : 'chartLayout.maximize', { number: index })"
              :title="t(maximized === index ? 'chartLayout.restore' : 'chartLayout.maximize', { number: index })"
              @click="maximized = maximized === index ? null : index">
              <Minimize v-if="maximized === index" aria-hidden="true" />
              <Maximize v-else aria-hidden="true" />
            </button>
          </template>
        </ChartPane>
      </div>
      <div v-for="split in splits" :key="split" class="split-handle" :class="split" role="separator" tabindex="0"
        :aria-label="t('chartLayout.' + split)" :aria-orientation="split === 'columns' ? 'vertical' : 'horizontal'"
        :aria-controls="`${workspaceId}-pane-1`" :aria-valuemin="minSplit" :aria-valuemax="maxSplit"
        :aria-valuenow="layout[split]" @keydown="resizeByKey($event, split)" @pointerdown="startDrag($event, split)"
        @pointermove="moveDrag" @pointerup="finishDrag" @pointercancel="finishDrag" @lostpointercapture="finishDrag" />
    </div>
  </section>
</template>

<style scoped>
.chart-workspace { container: trading-charts / inline-size; margin-block: 16px; }
.layout-bar, .layout-options { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.layout-bar { justify-content: space-between; margin-bottom: 10px; }
.layout-bar h2 { font-size: 1.15rem; }
.layout-options button {
  min-height: 35px;
  padding: 4px 10px;
  background: var(--surface-control);
  border: 1px solid var(--control-border);
  border-radius: 6px;
  font-size: 0.88rem;
}
.layout-options button:hover { background: var(--hover); }
.layout-options button[aria-pressed='true'] { color: var(--accent); background: var(--selected); border-color: var(--accent); }
.popup-status { margin-bottom: 10px; color: var(--warning); }
.chart-grid { display: grid; grid-template: minmax(0, 1fr) / minmax(0, 1fr); height: max(410px, calc(100dvh - 255px)); }
.chart-grid:is(.count-2, .count-4):not(.maximized) { grid-template-columns: minmax(0, var(--left)) 12px minmax(0, var(--right)); }
.chart-grid.count-4:not(.maximized) {
  grid-template-rows: minmax(0, var(--top)) 12px minmax(0, var(--bottom));
  min-height: 750px;
}
.chart-slot { display: flex; min-width: 0; min-height: 0; }
.pane-1 { grid-area: 1 / 1; }
.pane-2 { grid-area: 1 / 3; }
.pane-3 { grid-area: 3 / 1; }
.pane-4 { grid-area: 3 / 3; }
.maximized .chart-slot { grid-area: 1 / 1; }
.split-handle { position: relative; touch-action: none; user-select: none; }
.split-handle::after { content: ''; position: absolute; background: var(--control-border); border-radius: 2px; }
.split-handle:hover::after, .split-handle:focus-visible::after { background: var(--accent); }
.columns { grid-area: 1 / 2; cursor: col-resize; }
.count-4 .columns { grid-row: 1 / -1; }
.columns::after { inset: 3px 5px; }
.rows { grid-area: 2 / 1 / 3 / -1; cursor: row-resize; }
.rows::after { inset: 5px 3px; }

@container trading-charts (width < 670px) {
  .chart-grid:is(.count-2, .count-4):not(.maximized) {
    grid-template: none / minmax(0, 1fr);
    grid-auto-rows: 310px;
    gap: 8px;
    height: auto;
    min-height: 0;
  }
  .chart-slot { grid-area: auto; }
  .split-handle { display: none; }
}
</style>
