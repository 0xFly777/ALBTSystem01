<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  CandlestickSeries, LineSeries, ColorType, CrosshairMode, LineStyle, createChart, createSeriesMarkers,
  type IChartApi, type IPriceLine, type ISeriesApi, type ISeriesMarkersPluginApi, type SeriesMarker, type Time, type UTCTimestamp,
} from 'lightweight-charts'
import type { MarketCandle, MarketInterval, MarketSwing, EntryCandidate, ChartRange, RangeBreak, DoubleTurn, ChannelPattern, SignalBarQuality } from './api'
import { atLatest, prepareCandles, preserveTimeView } from './candleData'
import type { IndicatorSetting } from './indicators'
import { ChartIndicators } from './chartIndicators'

const props = defineProps<{ candles: readonly MarketCandle[]; interval: MarketInterval; swings?: readonly MarketSwing[]; candidates?: readonly EntryCandidate[]; rangeBreaks?: readonly RangeBreak[]; chartRange?: ChartRange | null; doubleTurn?: DoubleTurn; indicators?: readonly IndicatorSetting[]; channelPatterns?: readonly (ChannelPattern | undefined)[] }>()
const emit = defineEmits<{ candleClick: [openMs: number] }>()
const { locale, t } = useI18n()
const surface = ref<HTMLDivElement>()
let chart: IChartApi | undefined
let series: ISeriesApi<'Candlestick'> | undefined
let indicatorSeries: ChartIndicators | undefined
let neckline: IPriceLine | undefined
const channelLines: ISeriesApi<'Line'>[] = []
let rangeLines: IPriceLine[] = []
let markers: ISeriesMarkersPluginApi<Time> | undefined
let chartMarkers: SeriesMarker<Time>[] = []
let markerFrame: number | undefined
let markerText: CanvasRenderingContext2D | null = null
let themeObserver: MutationObserver | undefined
let sizeObserver: ResizeObserver | undefined
let fitWhenShown = false
let plotted: ReturnType<typeof prepareCandles> = { points: [], precision: 2 }
let formingColor = ''
const rightGutter = 2

function applyTheme() {
  if (!surface.value || !chart || !series) return
  const styles = getComputedStyle(surface.value)
  const color = (name: string) => styles.getPropertyValue(name).trim()
  const axis = color('--border')
  const cursor = color('--control-border')
  const up = color('--chart-up')
  const down = color('--chart-down')
  formingColor = color('--chart-forming')
  chart.applyOptions({
    layout: {
      background: { type: ColorType.Solid, color: color('--surface') },
      textColor: color('--muted'),
      fontFamily: styles.fontFamily,
    },
    grid: { vertLines: { color: axis }, horzLines: { color: axis } },
    rightPriceScale: { borderColor: axis },
    timeScale: { borderColor: axis },
    crosshair: {
      vertLine: { color: cursor, labelBackgroundColor: color('--chart-crosshair-label') },
      horzLine: { color: cursor, labelBackgroundColor: color('--chart-crosshair-label') },
    },
  })
  series.applyOptions({
    upColor: up, borderUpColor: up, wickUpColor: up,
    downColor: down, borderDownColor: down, wickDownColor: down,
  })
}

function render(next: ReturnType<typeof prepareCandles>, refit = false) {
  if (!chart || !series) return
  const scale = chart.timeScale()
  const current = scale.getVisibleLogicalRange()
  const previous = plotted.points
  const hasNewTimes = previous.length !== next.points.length
    || previous.some((point, index) => point.time !== next.points[index]?.time)
  if (next.precision !== plotted.precision) {
    series.applyOptions({
      priceFormat: { type: 'price', precision: next.precision, minMove: 10 ** -next.precision },
    })
  }
  const latest = next.points.at(-1)
  const priceLineColor = latest && 'closed' in latest && !latest.closed ? formingColor : ''
  if (series.options().priceLineColor !== priceLineColor) series.applyOptions({ priceLineColor })
  series.setData(next.points.map((point) => 'closed' in point && !point.closed
    ? { ...point, color: 'transparent', borderColor: formingColor, wickColor: formingColor }
    : point))
  plotted = next
  syncIndicators()
  syncChannels()
  syncMarkers()

  if (!previous.length || refit) {
    reset()
  } else if (current && hasNewTimes && next.points.length) {
    const desired = preserveTimeView(current, previous, next.points)
    const actual = scale.getVisibleLogicalRange()
    if (actual?.from !== desired.from || actual?.to !== desired.to) scale.setVisibleLogicalRange(desired)
  }
}

function syncIndicators() {
  indicatorSeries?.sync(props.candles, props.interval, props.indicators ?? [], plotted.points.map((point) => point.time), plotted.precision)
}
function syncMarkers() {
  const candleTimes = new Set(plotted.points.filter((point) => 'closed' in point).map((point) => point.time))
  const swings = (props.swings ?? []).flatMap<SeriesMarker<Time>>((swing) => {
    const time = (swing.open_ms / 1000) as UTCTimestamp
    if (!candleTimes.has(time)) return []
    const high = swing.kind === 'high'
    return [{
      time, position: high ? 'aboveBar' : 'belowBar', shape: high ? 'arrowDown' : 'arrowUp',
      color: high ? '#d05f63' : '#18845c', text: t(high ? 'structure.highShort' : 'structure.lowShort'),
    }]
  })
  function qualityMarker(quality: SignalBarQuality | undefined, label: string, color: string): SeriesMarker<Time>[] {
    if (!quality) return []
    const time = (quality.open_ms / 1000) as UTCTimestamp
    if (!candleTimes.has(time)) return []
    return [{
      time, position: quality.direction === 'up' ? 'belowBar' : 'aboveBar', shape: 'square',
      color, text: label + ' · ' + quality.score + '/100',
    }]
  }

  const candidates = (props.candidates ?? []).flatMap<SeriesMarker<Time>>((candidate) => {
    const time = (candidate.open_ms / 1000) as UTCTimestamp
    if (!candleTimes.has(time)) return []
    const bullish = candidate.code.startsWith('H')
    const color = bullish ? '#2563eb' : '#9333a8'
    return [
      { time, position: bullish ? 'belowBar' : 'aboveBar', shape: 'circle', color, text: candidate.code },
      ...qualityMarker(candidate.signal_bar_quality, candidate.code, color),
    ]
  })
  const breaks = (props.rangeBreaks ?? []).flatMap<SeriesMarker<Time>>((event) => {
    const time = (event.open_ms / 1000) as UTCTimestamp
    if (!candleTimes.has(time)) return []
    const failed = event.kind === 'failed_breakout'
    return [{
      time, position: event.direction === 'up' ? 'aboveBar' : 'belowBar',
      shape: failed ? 'square' : event.direction === 'up' ? 'arrowUp' : 'arrowDown',
      color: failed ? '#bd641e' : '#396cc4',
      text: t('structure.breakShort.' + event.kind) + (event.signal_bar_quality ? ' · ' + event.signal_bar_quality.score + '/100' : ''),
    }]
  })
  const turn = props.doubleTurn
  const turns: SeriesMarker<Time>[] = []
  if (turn) {
    const position = turn.kind === 'double_top' ? 'aboveBar' : 'belowBar'
    const color = '#8e49b8'
    turns.push(...qualityMarker(turn.signal_bar_quality, t('structure.turnShort.' + turn.kind), color))
    const pivots = [
      [turn.first.open_ms, t('structure.turnShort.' + turn.kind) + ' 1'],
      [turn.second.open_ms, t('structure.turnShort.' + turn.kind) + ' 2'],
    ] as const
    for (const [opened, label] of pivots) {
      const time = (opened / 1000) as UTCTimestamp
      if (candleTimes.has(time)) turns.push({ time, position, color, text: label, shape: 'circle' })
    }
    if (turn.state === 'confirmed' && turn.outcome_open_ms !== null) {
      const time = (turn.outcome_open_ms / 1000) as UTCTimestamp
      if (candleTimes.has(time)) turns.push({
        time, position: turn.kind === 'double_top' ? 'belowBar' : 'aboveBar',
        color, text: t('structure.turnState.confirmed'), shape: 'square',
      })
    }
  }
  const channels: SeriesMarker<Time>[] = []
  for (const pattern of props.channelPatterns ?? []) {
    if (!pattern) continue
    channels.push(...qualityMarker(pattern.signal_bar_quality, t('structure.channelShort.' + pattern.kind), channelColor(pattern)))
    for (const [index, point] of pattern.pivots.entries()) {
      const time = (point.open_ms / 1000) as UTCTimestamp
      if (candleTimes.has(time)) channels.push({
        time, position: point.kind === 'high' ? 'aboveBar' : 'belowBar', shape: 'circle',
        color: channelColor(pattern), text: t('structure.channelShort.' + pattern.kind) + ' ' + (index + 1),
      })
    }
    if (pattern.state === 'confirmed' && pattern.outcome_open_ms !== null) {
      const time = (pattern.outcome_open_ms / 1000) as UTCTimestamp
      if (candleTimes.has(time)) channels.push({
        time, position: pattern.direction === 'up' ? 'aboveBar' : 'belowBar', shape: 'square',
        color: channelColor(pattern), text: t('structure.channelShort.' + pattern.kind) + ' · ' + t('structure.turnState.confirmed'),
      })
    }
  }
  chartMarkers = [...swings, ...candidates, ...breaks, ...turns, ...channels]
    .sort((left, right) => Number(left.time) - Number(right.time))
  scheduleMarkerLayout()
}

function scheduleMarkerLayout() {
  if (markerFrame !== undefined) return
  markerFrame = requestAnimationFrame(() => {
    markerFrame = undefined
    const scale = chart?.timeScale()
    if (!chart || !scale || !markers || !markerText) return

    const { fontFamily, fontSize } = chart.options().layout
    markerText.font = fontSize + 'px ' + fontFamily
    const width = scale.width()
    const visibleLabels = new Set<SeriesMarker<Time>>()
    const occupied = new Map<SeriesMarker<Time>['position'], { left: number; right: number }[]>()
    const latestFirst = [...chartMarkers].reverse()
    const scored = (marker: SeriesMarker<Time>) => marker.text?.endsWith('/100')
    const prioritized = [...latestFirst.filter(scored), ...latestFirst.filter((marker) => !scored(marker))]

    for (const marker of prioritized) {
      if (!marker.text) continue
      const x = scale.timeToCoordinate(marker.time)
      if (x === null || x < 0 || x > width) continue
      const half = markerText.measureText(marker.text).width / 2 + 4
      const left = x - half
      const right = x + half
      if (left < 0 || right > width) continue

      const nearby = occupied.get(marker.position) ?? []
      if (nearby.some((box) => left < box.right && right > box.left)) continue
      nearby.push({ left, right })
      occupied.set(marker.position, nearby)
      visibleLabels.add(marker)
    }
    markers.setMarkers(chartMarkers.map((marker) =>
      marker.text && !visibleLabels.has(marker) ? { ...marker, text: undefined } : marker,
    ))
  })
}

function channelColor(pattern: ChannelPattern) {
  return pattern.kind.endsWith('_flag') ? '#17887d' : '#7954ba'
}

function syncChannels() {
  if (!chart) return
  let count = 0

  for (const pattern of props.channelPatterns ?? []) {
    if (!pattern) continue
    for (const [first, last] of [pattern.upper, pattern.lower]) {
      const firstPrice = Number(first.price)
      const change = (Number(last.price) - firstPrice) / (last.open_ms - first.open_ms)
      const points = plotted.points.flatMap(({ time }) => {
        const opened = time * 1000
        if (opened < first.open_ms || (pattern.outcome_open_ms !== null && opened > pattern.outcome_open_ms)) return []
        return [{ time, value: firstPrice + change * (opened - first.open_ms) }]
      })
      if (points.length < 2) continue
      const line = channelLines[count] ??= chart.addSeries(LineSeries, {
        color: channelColor(pattern), lineStyle: LineStyle.Dashed, lineWidth: 2,
        lastValueVisible: false, priceLineVisible: false, crosshairMarkerVisible: false,
        autoscaleInfoProvider: () => null,
      })
      if (line.options().color !== channelColor(pattern)) line.applyOptions({ color: channelColor(pattern) })
      line.setData(points)
      count++
    }
  }

  for (const line of channelLines.splice(count)) chart.removeSeries(line)
}

function syncRange() {
  if (!series) return
  for (const line of rangeLines) series.removePriceLine(line)
  rangeLines = []
  const range = props.chartRange
  if (!range) return
  for (const [edge, amount] of [['upper', range.high], ['lower', range.low]] as const) {
    const price = Number(amount)
    if (!Number.isFinite(price)) continue
    rangeLines.push(series.createPriceLine({
      price, color: '#567ab1', lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true,
      title: t('structure.rangeKinds.' + range.kind) + ' · ' + t('structure.' + edge),
    }))
  }
}

function syncNeckline() {
  if (!series) return
  if (neckline) series.removePriceLine(neckline)
  neckline = undefined
  const price = Number(props.doubleTurn?.neckline.price)
  if (!Number.isFinite(price)) return
  neckline = series.createPriceLine({
    price, color: '#8e49b8', lineWidth: 1, lineStyle: LineStyle.Dashed,
    axisLabelVisible: true, title: t('structure.neckline'),
  })
}

function reset() {
  if (!chart) return
  for (const pane of chart.panes()) pane.priceScale('right').setAutoScale(true)
  const element = surface.value
  if (!element?.clientWidth || !element.clientHeight) {
    fitWhenShown = true
    return
  }
  fitWhenShown = false

  const recent = Math.max(12, Math.min(100, Math.floor(element.clientWidth / 6)))
  const last = plotted.points.length - 1
  const scale = chart.timeScale()
  if (last < recent) scale.fitContent()
  else scale.setVisibleLogicalRange({ from: last - recent + 1, to: last + rightGutter })
}

function zoom(factor: number) {
  const scale = chart?.timeScale()
  const range = scale?.getVisibleLogicalRange()
  if (!scale || !range) return
  const width = range.to - range.from
  const target = Math.min(Math.max(3, width * factor), Math.max(6, plotted.points.length + 3))
  if ((factor < 1 && target >= width) || (factor > 1 && target <= width)) return
  if (atLatest(range, plotted.points.length)) {
    scale.setVisibleLogicalRange({ from: range.to - target, to: range.to })
  } else {
    const center = (range.from + range.to) / 2
    scale.setVisibleLogicalRange({ from: center - target / 2, to: center + target / 2 })
  }
}

defineExpose({ reset, zoomIn: () => zoom(0.7), zoomOut: () => zoom(1 / 0.7) })

onMounted(() => {
  if (!surface.value) return
  chart = createChart(surface.value, {
    layout: { attributionLogo: true },
    localization: { locale: locale.value },
    crosshair: { mode: CrosshairMode.Normal },
    rightPriceScale: { scaleMargins: { top: 0.15, bottom: 0.15 } },
    timeScale: {
      timeVisible: props.interval !== '1d', secondsVisible: false, rightOffset: rightGutter,
      minBarSpacing: 0.1, fixLeftEdge: true, lockVisibleTimeRangeOnResize: true,
    },
  })
  series = chart.addSeries(CandlestickSeries)
  chart.subscribeClick(({ time }) => {
    if (typeof time === 'number') emit('candleClick', time * 1000)
  })
  indicatorSeries = new ChartIndicators(chart)
  markers = createSeriesMarkers(series, [], { autoScale: false })
  markerText = document.createElement('canvas').getContext('2d')
  chart.timeScale().subscribeVisibleLogicalRangeChange(scheduleMarkerLayout)
  sizeObserver = new ResizeObserver(([entry]) => {
    const { width, height } = entry.contentRect
    // Maximizing another pane hides this one; keep its last measurable chart width.
    if (width < 1 || height < 1) return
    chart?.resize(width, height, true)
    scheduleMarkerLayout()
    if (fitWhenShown) reset()
  })
  sizeObserver.observe(surface.value)
  applyTheme()
  render(prepareCandles(props.candles, props.interval))
  syncRange()
  syncNeckline()
  themeObserver = new MutationObserver(() => {
    applyTheme()
    render(plotted)
  })
  themeObserver.observe(document.documentElement, {
    attributes: true, attributeFilter: ['data-theme'],
  })
})

watch(() => [props.candles, props.interval] as const, ([candles, interval], [, oldInterval]) => {
  if (interval !== oldInterval) chart?.timeScale().applyOptions({ timeVisible: interval !== '1d' })
  render(prepareCandles(candles, interval), interval !== oldInterval)
})
watch(() => props.indicators, () => {
  const scale = chart?.timeScale()
  const before = scale?.getVisibleLogicalRange()
  syncIndicators()
  const after = scale?.getVisibleLogicalRange()
  if (before && (after?.from !== before.from || after?.to !== before.to)) scale?.setVisibleLogicalRange(before)
})
watch(() => [props.swings, props.candidates, props.rangeBreaks], syncMarkers)
watch(() => props.chartRange, syncRange)
watch(() => props.channelPatterns, () => {
  syncChannels()
  syncMarkers()
})
watch(() => props.doubleTurn, () => {
  syncMarkers()
  syncNeckline()
})
watch(locale, (language) => {
  chart?.applyOptions({ localization: { locale: language } })
  syncMarkers()
  syncRange()
  syncNeckline()
})

onUnmounted(() => {
  sizeObserver?.disconnect()
  themeObserver?.disconnect()
  chart?.timeScale().unsubscribeVisibleLogicalRangeChange(scheduleMarkerLayout)
  if (markerFrame !== undefined) cancelAnimationFrame(markerFrame)
  markers?.detach()
  chart?.remove()
  chart = undefined
  indicatorSeries = undefined
  series = undefined
})
</script>

<template>
  <div ref="surface" class="candle-chart" role="group" :aria-label="t('chartPane.title')"></div>
</template>

<style scoped>
.candle-chart {
  --chart-up: #76d9a6;
  --chart-down: #f18b8f;
  --chart-forming: #ffc46b;
  --chart-crosshair-label: #414b57;
  position: absolute;
  inset: 0;
  overflow: hidden;
}

:global(:root[data-theme="light"] .candle-chart) {
  --chart-up: #147a52;
  --chart-down: #b6434b;
  --chart-forming: #9c600d;
  --chart-crosshair-label: #4b5c54;
}
</style>
