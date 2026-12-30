const invalidResponse = () => new Error('Invalid progress API response')

export function normalizeProgressResponse(data, status) {
  if (status === 204) return []

  const progress = Array.isArray(data)
    ? data
    : data && typeof data === 'object' && Array.isArray(data.progress)
      ? data.progress
      : null

  if (!progress) throw invalidResponse()

  const valid = progress.every((item) =>
    item &&
    typeof item === 'object' &&
    item.skill_id != null &&
    typeof item.skill_name === 'string' &&
    typeof item.status === 'string'
  )

  if (!valid) throw invalidResponse()
  return progress
}
