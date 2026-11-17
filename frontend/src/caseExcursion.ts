export const excursionPolicy = {
  window_bars: 10,
  reference: 'candidate_close',
  direction: 'signal_bar_direction',
  unit: 'percent',
} as const

interface ObservedBar {
  open: number
  end: number
  close: string
  high: string
  low: string
}

export function measureExcursion(bars: readonly ObservedBar[], candidateOpen: number, interval: number, direction: unknown) {
  const start = bars.findIndex((bar) => bar.open === candidateOpen)
  const anchor = bars[start]
  if (direction !== 'up' && direction !== 'down') return { status: 'direction' } as const
  if (!anchor) return { status: 'incomplete' } as const
  const reference = Number(anchor.close)
  const referencePrice = anchor.close
  const metadata = { direction, referencePrice }
  if (!Number.isFinite(reference) || reference <= 0) return { status: 'price', ...metadata } as const
  const followUp = bars.slice(start + 1, start + 1 + excursionPolicy.window_bars)
  if (anchor.end - anchor.open !== interval || followUp.some((bar, index) =>
    bar.open !== anchor.end + index * interval || bar.end - bar.open !== interval,
  )) return { status: 'gap', ...metadata } as const
  if (followUp.length < excursionPolicy.window_bars) return { status: 'incomplete', ...metadata } as const

  let highest = reference
  let lowest = reference
  for (const bar of followUp) {
    const high = Number(bar.high)
    const low = Number(bar.low)
    if (!Number.isFinite(high) || !Number.isFinite(low) || low <= 0 || high < low) {
      return { status: 'price', ...metadata } as const
    }
    highest = Math.max(highest, high)
    lowest = Math.min(lowest, low)
  }
  const above = ((highest - reference) / reference) * 100
  const below = ((reference - lowest) / reference) * 100
  if (!Number.isFinite(above)) return { status: 'price', ...metadata } as const
  return {
    status: 'complete',
    ...metadata,
    mfe_percent: direction === 'up' ? above : below,
    mae_percent: direction === 'up' ? below : above,
  } as const
}
