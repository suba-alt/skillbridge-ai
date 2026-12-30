export function readStoredJson(key, fallback = {}) {
  try {
    const value = localStorage.getItem(key)
    if (!value || value === 'undefined' || value === 'null') return fallback

    const parsed = JSON.parse(value)
    return parsed && typeof parsed === 'object' ? parsed : fallback
  } catch {
    return fallback
  }
}

export function writeStoredJson(key, value) {
  try {
    if (value == null) {
      localStorage.removeItem(key)
      return false
    }

    const serialized = JSON.stringify(value)
    if (serialized == null) {
      localStorage.removeItem(key)
      return false
    }

    localStorage.setItem(key, serialized)
    return true
  } catch {
    localStorage.removeItem(key)
    return false
  }
}
