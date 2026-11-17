import { readCase } from './caseArchive'

export interface CaseAnnotation {
  notes: string
  tags: string[]
}

export type ArchiveRow = ReturnType<typeof readCase> & { annotation: CaseAnnotation | null }
const version = 'research-case-archive-v1'

export function readAnnotation(value: unknown): CaseAnnotation | null {
  if (value === null) return null
  if (!value || typeof value !== 'object' || !('notes' in value) || !('tags' in value) ||
      typeof value.notes !== 'string' || value.notes.length > 5000 || !Array.isArray(value.tags) ||
      value.tags.some((tag) => typeof tag !== 'string' || /[,，]/.test(tag))) throw new Error('annotation')
  const tags = [...new Set<string>(value.tags.map((tag) => tag.trim()).filter(Boolean))]
  if (tags.join(', ').length > 1000) throw new Error('annotation')
  return { notes: value.notes, tags }
}

export function readArchive(value: unknown): ArchiveRow[] {
  if (!value || typeof value !== 'object' || !('schema_version' in value) ||
      value.schema_version !== version || !('cases' in value) || !Array.isArray(value.cases)) throw new Error('archive')
  return value.cases.map((item: unknown) => {
    if (!item || typeof item !== 'object' || !('record' in item) || !('annotation' in item)) throw new Error('archive')
    return { ...readCase(item.record), annotation: readAnnotation(item.annotation) }
  })
}

export function archiveDocument(rows: readonly ArchiveRow[]) {
  return { schema_version: version, cases: rows.map(({ record, annotation }) => ({ record, annotation })) }
}

export function mergeArchive(rows: readonly ArchiveRow[], incoming: readonly ArchiveRow[]) {
  const merged = new Map(rows.map((row) => [row.id, row]))
  const conflicts = new Set<string>()
  for (const row of incoming) {
    const existing = merged.get(row.id)
    if (!existing) merged.set(row.id, row)
    else if (!existing.annotation && row.annotation) merged.set(row.id, { ...existing, annotation: row.annotation })
    else if (existing.annotation && row.annotation &&
        JSON.stringify(existing.annotation) !== JSON.stringify(row.annotation)) conflicts.add(row.id)
  }
  return { rows: [...merged.values()], conflicts: conflicts.size }
}
