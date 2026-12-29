const configuredApiUrl = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"

export const API_URL = configuredApiUrl.replace(/\/+$/, "")

export async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      ...(options.body && !(options.body instanceof FormData)
        ? { "Content-Type": "application/json" }
        : {}),
      ...options.headers,
    },
  })

  const payload = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = typeof payload.detail === "string"
      ? payload.detail
      : `Request failed (HTTP ${response.status})`
    throw new Error(detail)
  }
  return payload
}

export const pct = (n) => (typeof n === "number" ? Math.round(n * 100) : null)
export const text = (x) => (typeof x === "string" ? x : JSON.stringify(x))
