export const candidateLayers = ['entries', 'breakouts', 'doubleTurns', 'wedges', 'flags'] as const
export type CandidateLayer = typeof candidateLayers[number]

export function normalizeDisabledLayers(value: unknown): CandidateLayer[] {
  return Array.isArray(value) ? candidateLayers.filter((layer) => value.includes(layer)) : []
}

export function parseDisabledLayers(value: string | null): CandidateLayer[] {
  return normalizeDisabledLayers(value?.split(','))
}
