export type Language = 'en' | 'zh-CN'
export type OutputLanguage = Language | 'follow'
export type Appearance = 'system' | 'light' | 'dark'

export interface Config {
  language: Language | null
  ai_output_language: OutputLanguage
  appearance: Appearance
}

export interface SystemInfo {
  name: string
  version: string
}

export interface SystemStatus {
  status: 'ok'
  database: 'ok'
  migration_version: number
  mode: 'PAPER'
  live_enabled: boolean
  auto_execution_enabled: boolean
  exchange_connections: unknown[]
  ai_provider: 'not_configured'
  credentials: 'not_configured'
}

export const marketIntervals = ['1m', '5m', '15m', '1h', '4h', '1d'] as const
export type MarketInterval = typeof marketIntervals[number]

export interface MarketInstrument {
  symbol: string
  market: 'spot' | 'perpetual'
  state: 'starting' | 'healthy' | 'degraded' | 'stale' | 'empty' | 'cached' | 'available'
  base: string
  quote: string
  exchange_symbol: string
  last_success_ms: number | null
}

export type WatchState = 'selected' | 'disabled' | 'unknown' | 'unavailable' | 'limit'

export interface MarketDirectory {
  instruments: MarketInstrument[]
  state: 'disabled' | 'ready' | 'loading'
}

export interface MarketStatus {
  state: 'disabled' | 'idle' | 'starting' | 'healthy' | 'degraded' | 'stale'
  transport: string | null
  cached_instruments: string[]
  instruments: MarketInstrument[]
}

export interface MarketCandle {
  open_ms: number
  end_ms: number
  open: string
  high: string
  low: string
  close: string
  volume: string
  observed_ms: number
  closed: boolean
}

export interface MarketSwing {
  kind: 'high' | 'low'
  price: string
  open_ms: number
  confirmed_ms: number
}

export interface CandidateContextScore {
  rule_version: string
  state: string
  expected_state: string
  score: number
  state_points: number
  position_points: number
  distance_points: number
  low: string
  high: string
  close: string
  trigger_price: string
  distance: string
  position_percent: string
}

export interface SignalBarQuality {
  rule_version: string
  open_ms: number
  direction: 'up' | 'down'
  score: number
  body: number
  close_position: number
  rejection_wick: number
}

export interface EntryCandidate {
  signal_bar_quality?: SignalBarQuality
  context_score?: CandidateContextScore
  code: 'H1' | 'H2' | 'L1' | 'L2'
  status: 'candidate'
  rule_version: string
  context: 'uptrend' | 'downtrend'
  open_ms: number
  available_ms: number
  previous_open_ms: number
  trigger_price: string
  observed_price: string
  pullback_open_ms: number
  rearm_open_ms: number | null
  context_swings: MarketSwing[]
}

export interface ChartRange {
  low: string
  high: string
  kind: 'confirmed_range' | 'break_reference'
}

export interface RangeBreak {
  signal_bar_quality?: SignalBarQuality
  context_score?: CandidateContextScore
  kind: 'breakout' | 'failed_breakout'
  direction: 'up' | 'down'
  open_ms: number
  available_ms: number
  close: string
  breakout_open_ms: number
  breakout_close: string
  previous_close: string
  low: string
  high: string
  bars_since_break: number
  rule_version: string
  context_swings: MarketSwing[]
}

export interface DoubleTurn {
  signal_bar_quality?: SignalBarQuality
  context_score?: CandidateContextScore
  kind: 'double_top' | 'double_bottom'
  state: 'candidate' | 'confirmed' | 'invalidated' | 'expired'
  rule_version: string
  first: MarketSwing
  neckline: MarketSwing
  second: MarketSwing
  candidate_open_ms: number
  candidate_available_ms: number
  invalidation_price: string
  outcome_open_ms: number | null
  outcome_close: string | null
  outcome_available_ms: number | null
}

export interface ChannelPattern {
  signal_bar_quality?: SignalBarQuality
  context_score?: CandidateContextScore
  kind: 'rising_wedge' | 'falling_wedge' | 'bull_flag' | 'bear_flag'
  direction: 'up' | 'down'
  state: 'candidate' | 'confirmed' | 'invalidated' | 'expired'
  rule_version: string
  pivots: MarketSwing[]
  upper: [MarketSwing, MarketSwing]
  lower: [MarketSwing, MarketSwing]
  candidate_open_ms: number
  candidate_available_ms: number
  outcome_open_ms: number | null
  outcome_close: string | null
  outcome_line: string | null
  outcome_available_ms: number | null
}

export interface MarketCandles {
  instrument: string
  interval: MarketInterval
  candles: MarketCandle[]
  swings?: MarketSwing[]
  candidates?: EntryCandidate[]
  range_breaks?: RangeBreak[]
  chart_range?: ChartRange | null
  double_turns?: DoubleTurn[]
  channel_patterns?: ChannelPattern[]
  gaps: { start_ms: number; end_ms: number; missing: number }[]
}

export interface FrozenEntryInput {
  instrument: string
  interval: MarketInterval
  clock_ms: number
  candles: MarketCandle[]
}

interface BacktestFill {
  fill_ms: number
  notice_ms: number
  reference_price: string
  fill_price: string
}

interface EntryBacktestRun {
  rule_version: string
  candidate_count: number
  completed_count: number
  skipped_count: number
  positive_net_count: number
  net_expectancy: string | null
  net_distribution: { positive_count: number; zero_count: number; negative_count: number; positive_sum: string; negative_sum: string }
  gross_pnl: string
  fees: string
  slippage_cost: string
  net_pnl: string
  trades: { candidate: EntryCandidate; direction: 'long' | 'short'; entry: BacktestFill; exit: BacktestFill;
    gross_pnl: string; fees: string; slippage_cost: string; net_pnl: string }[]
  skipped: { candidate: EntryCandidate; reason: 'no_eligible_entry' | 'incomplete_exit_window' }[]
}

interface BacktestPeriodBounds {
  start_ms: number
  end_exclusive_ms: number
}

interface BacktestPeriod extends BacktestPeriodBounds {
  baseline: EntryBacktestRun
  variant: EntryBacktestRun
}

export interface BacktestCosts {
  fee_bps: string
  slippage_bps: string
}

export interface EntryBacktestReport {
  schema_version: 'research-entry-backtest-v1'
  input_sha256: string
  sample: EntryRuleReport['sample']
  execution_policy: Record<string, string | number>
  period_policy: Record<string, string> | null
  periods: { research: BacktestPeriod; validation: BacktestPeriod } | null
  cost_sensitivity: { costs: BacktestCosts; periods: { research: BacktestPeriod; validation: BacktestPeriod } }[]
  baseline: EntryBacktestRun
  variant: EntryBacktestRun
}

export interface EntryRuleReport {
  schema_version: 'research-entry-rule-comparison-v1'
  input_sha256: string
  sample: { instrument: string; interval: MarketInterval; clock_ms: number; window_start_ms: number; window_end_ms: number; bar_count: number }
  baseline: { rule_version: string; candidate_count: number }
  variant: { rule_version: string; candidate_count: number }
  added: EntryCandidate[]
  removed: EntryCandidate[]
  changed: { fields: string[]; baseline: EntryCandidate; variant: EntryCandidate }[]
  unchanged_count: number
}

export interface ReplayFrame extends MarketCandles {
  id: string
  step: number
  total: number
  clock_ms: number | null
}

export interface MarketStructure {
  rule_version: string
  state: 'uptrend' | 'downtrend' | 'range' | 'unclear' | 'insufficient'
  reason: 'higher_highs_lows' | 'lower_highs_lows' | 'contained_swings' | 'mixed_swings' | 'need_swings'
  bounds: { low: string; high: string } | null
  window_start_ms: number | null
  window_end_ms: number | null
  bar_count: number
  swings: MarketSwing[]
}

export function createSystemApi(request: typeof fetch = fetch) {
  let session: Promise<string> | undefined

  async function read<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await request('/api/v1' + path, { cache: 'no-store', ...init })
    if (!response.ok) throw new Error(String(response.status))
    return response.json() as Promise<T>
  }

  function token() {
    session ??= read<{ token: string }>('/session')
      .then((response) => response.token)
      .catch((error: unknown) => {
        session = undefined
        throw error
      })
    return session
  }

  async function authorized<T>(path: string, method = 'GET', body?: object, signal?: AbortSignal): Promise<T> {
    const send = async (accessToken: string) => read<T>(path, {
      method,
      signal,
      headers: { Authorization: 'Bearer ' + accessToken, 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    })
    const currentSession = token()
    try {
      return await send(await currentSession)
    } catch (error) {
      if (!(error instanceof Error) || error.message !== '401') throw error
      if (session === currentSession) session = undefined
      return send(await token())
    }
  }

  return {
    runEntryBacktest: (input: FrozenEntryInput & { periods?: { research: BacktestPeriodBounds; validation: BacktestPeriodBounds }; cost_scenarios?: BacktestCosts[] }) =>
      authorized<EntryBacktestReport>('/research/entry-backtest', 'POST', input),
    compareEntryRules: (input: FrozenEntryInput) =>
      authorized<EntryRuleReport>('/research/entry-rule-comparison', 'POST', input),
    createReplay: (selection: { instrument: string; interval: MarketInterval; anchor_open_ms?: number }, signal?: AbortSignal) =>
      authorized<ReplayFrame>('/market/replay', 'POST', selection, signal),
    replayStep: (id: string, step: number, signal?: AbortSignal) =>
      authorized<ReplayFrame>('/market/replay/' + encodeURIComponent(id) + '?step=' + step, 'GET', undefined, signal),
    structure: (instrument: string, interval: MarketInterval, signal?: AbortSignal) => {
      const query = new URLSearchParams({ instrument, interval })
      return authorized<MarketStructure>('/structure?' + query, 'GET', undefined, signal)
    },
    marketDirectory: (signal?: AbortSignal) => authorized<MarketDirectory>('/market/instruments', 'GET', undefined, signal),
    watchMarket: (client: string, instrument: string) =>
      authorized<{ state: WatchState }>('/market/watch/' + encodeURIComponent(client), 'PUT', { instrument }),
    releaseMarket: (client: string) =>
      authorized<{ state: 'released' }>('/market/watch/' + encodeURIComponent(client), 'DELETE'),
    marketStatus: (signal?: AbortSignal) => authorized<MarketStatus>('/market/status', 'GET', undefined, signal),
    marketCandles: (instrument: string, interval: MarketInterval, signal?: AbortSignal, includeStructure = false) => {
      const query = new URLSearchParams({ instrument, interval, limit: '500' })
      if (includeStructure) query.set('include_structure', 'true')
      return authorized<MarketCandles>('/market/candles?' + query, 'GET', undefined, signal)
    },
    health: () => read<{ status: 'ok' }>('/health'),
    config: () => authorized<Config>('/system/config'),
    save: (values: Partial<Config>) => authorized<Config>('/system/config', 'PATCH', values),
    info: () => authorized<SystemInfo>('/system/info'),
    status: () => authorized<SystemStatus>('/system/status'),
  }
}
