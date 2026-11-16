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

export interface MarketStatus {
  state: 'disabled' | 'starting' | 'healthy' | 'degraded' | 'stale'
  transport: string | null
  cached_instruments: string[]
  instruments: {
    symbol: string
    market: 'spot' | 'perpetual'
    state: 'starting' | 'healthy' | 'degraded' | 'stale' | 'empty'
    base: string
    quote: string
    exchange_symbol: string
    last_success_ms: number | null
  }[]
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

  async function authorized<T>(path: string, method = 'GET', body?: object): Promise<T> {
    const send = async (accessToken: string) => read<T>(path, {
      method,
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
    marketStatus: () => authorized<MarketStatus>('/market/status'),
    health: () => read<{ status: 'ok' }>('/health'),
    config: () => authorized<Config>('/system/config'),
    save: (values: Partial<Config>) => authorized<Config>('/system/config', 'PATCH', values),
    info: () => authorized<SystemInfo>('/system/info'),
    status: () => authorized<SystemStatus>('/system/status'),
  }
}
