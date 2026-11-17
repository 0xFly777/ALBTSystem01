import type { FrozenEntryInput, MarketCandle } from './api'
import { readCase } from './caseArchive'

export async function readFrozenCase(file: File): Promise<FrozenEntryInput> {
  if (file.size > 2_000_000) throw new Error('input size')
  const row = readCase(JSON.parse(await file.text()))
  const replay = row.record.replay as { clock_ms: number; candles: MarketCandle[] }
  return { instrument: row.instrument, interval: row.interval, clock_ms: replay.clock_ms, candles: replay.candles }
}
