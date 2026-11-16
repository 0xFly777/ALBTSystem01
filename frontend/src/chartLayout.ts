import { marketIntervals } from './api'
import { normalizeDisabledLayers } from './candidateLayers'
import { normalizeIndicators } from './indicators'
import { isMarketInstrumentSymbol, type ChartSelection } from './chartRoute'

export type PaneCount = 1 | 2 | 4
export type Split = 'columns' | 'rows'

export interface ChartLayout {
  count: PaneCount
  columns: number
  rows: number
  panes: ChartSelection[]
}

export const minSplit = 30
export const maxSplit = 70
const storageKey = 'albt.chartWorkspace.v1'

export function limitSplit(value: number): number {
  return Math.round(Math.max(minSplit, Math.min(maxSplit, value)))
}

function storedSplit(value: unknown): number {
  return typeof value === 'number' && value >= minSplit && value <= maxSplit ? limitSplit(value) : 50
}

function record(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' ? value as Record<string, unknown> : {}
}

function selection(value: unknown): ChartSelection {
  const { instrument, interval, indicators, disabledCandidateLayers } = record(value)
  const restored = normalizeIndicators(indicators)
  const disabled = normalizeDisabledLayers(disabledCandidateLayers)
  return {
    instrument: typeof instrument === 'string' && isMarketInstrumentSymbol(instrument) ? instrument : '',
    interval: marketIntervals.find((candidate) => candidate === interval) ?? '1m',
    ...(restored.length ? { indicators: restored } : {}),
    ...(disabled.length ? { disabledCandidateLayers: disabled } : {}),
  }
}

export function parseChartLayout(raw: string | null): ChartLayout {
  let data: Record<string, unknown> = {}
  try {
    if (raw !== null) data = record(JSON.parse(raw))
  } catch {
    // Use the default layout when browser storage contains malformed JSON.
  }
  const savedPanes = Array.isArray(data.panes) ? data.panes : []
  return {
    count: data.count === 2 || data.count === 4 ? data.count : 1,
    columns: storedSplit(data.columns),
    rows: storedSplit(data.rows),
    panes: Array.from({ length: 4 }, (_, index) => selection(savedPanes[index])),
  }
}

export function loadChartLayout(): ChartLayout {
  try {
    return parseChartLayout(window.localStorage.getItem(storageKey))
  } catch {
    return parseChartLayout(null)
  }
}

export function saveChartLayout(layout: ChartLayout): void {
  try {
    window.localStorage.setItem(storageKey, JSON.stringify(layout))
  } catch {
    // The workspace remains usable when storage is unavailable or full.
  }
}
