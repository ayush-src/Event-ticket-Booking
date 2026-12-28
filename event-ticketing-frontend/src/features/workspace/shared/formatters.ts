export function resourceRows(data: unknown): Record<string, unknown>[] {
  if (Array.isArray(data)) {
    return data.filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object')
  }
  if (data && typeof data === 'object') {
    const record = data as Record<string, unknown>
    for (const value of Object.values(record)) {
      if (Array.isArray(value)) {
        return value.filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object')
      }
    }
    return [record]
  }
  return []
}
