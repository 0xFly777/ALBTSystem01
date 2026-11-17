import {
  Activity, Bell, Bot, Brain, ChartCandlestick, CircleGauge, Database, FlaskConical,
  Globe2, House, Layers, Monitor, Play, Plug, Settings, Shield, Terminal, Wallet,
  ArrowLeftRight, BookOpen, Archive,
} from '@lucide/vue'

export const modules = {
  dashboard: House,
  market: Terminal,
  priceAction: ChartCandlestick,
  intelligence: Brain,
  strategies: Layers,
  backtests: Play,
  trading: ArrowLeftRight,
  risk: Shield,
  lab: FlaskConical,
  settings: Settings,
  usage: BookOpen,
  cases: Archive,
}

export const sections = {
  language: Globe2,
  appearance: Monitor,
  providers: Plug,
  agents: Bot,
  marketData: Activity,
  accounts: Wallet,
  modes: Layers,
  limits: Shield,
  notifications: Bell,
  storage: Database,
  diagnostics: CircleGauge,
}

export type Module = keyof typeof modules
export type Section = keyof typeof sections

export function readRoute(hash: string): { module: Module; section: Section } | null {
  const [module = '', section = 'language'] = hash.replace(/^#\//, '').split('/')
  if (!Object.hasOwn(modules, module)) return null
  return {
    module: module as Module,
    section: Object.hasOwn(sections, section) ? section as Section : 'language',
  }
}
