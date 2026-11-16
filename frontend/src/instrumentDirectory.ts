import { ref } from 'vue'
import type { MarketInstrument } from './api'
import { isMarketInstrumentSymbol } from './chartRoute'

const key = 'albt.marketFavorites.v1'

export function parseFavorites(raw: string | null): string[] {
  if (!raw || raw.length > 12000) return []
  try {
    const value: unknown = JSON.parse(raw)
    if (!Array.isArray(value)) return []
    return [...new Set(value.filter((id): id is string => typeof id === 'string' && isMarketInstrumentSymbol(id)))].slice(0, 100)
  } catch {
    return []
  }
}

function loadFavorites(): string[] {
  try {
    return parseFavorites(window.localStorage.getItem(key))
  } catch {
    return []
  }
}

export const favorites = ref(loadFavorites())
if (typeof window !== 'undefined') {
  window.addEventListener('storage', (event) => {
    if (event.key === key || event.key === null) favorites.value = parseFavorites(event.newValue)
  })
}

export function toggleFavorite(symbol: string) {
  favorites.value = favorites.value.includes(symbol)
    ? favorites.value.filter((value) => value !== symbol)
    : [...favorites.value, symbol].slice(-100)
  try {
    window.localStorage.setItem(key, JSON.stringify(favorites.value))
  } catch {
    // Keep the in-memory favorites when storage is unavailable.
  }
}

export function searchInstruments(items: readonly MarketInstrument[], query: string, starred: readonly string[], onlyFavorites: boolean) {
  const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean)
  const preferred = new Set(starred)
  return items.filter((row) => {
    if (onlyFavorites && !preferred.has(row.symbol)) return false
    const category = row.market === 'spot' ? 'spot 现货' : 'perpetual perp 永续'
    const terms = [row.base, row.quote, row.base + '/' + row.quote, category, row.symbol, row.exchange_symbol].join(' ').toLowerCase()
    return words.every((word) => terms.includes(word))
  }).sort((left, right) => Number(preferred.has(right.symbol)) - Number(preferred.has(left.symbol)))
}
