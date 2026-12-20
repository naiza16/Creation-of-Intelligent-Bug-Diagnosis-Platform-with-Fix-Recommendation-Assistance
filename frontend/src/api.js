export const API_URL = "http://127.0.0.1:8000"
export const pct = (n) => (typeof n === "number" ? Math.round(n * 100) : null)
export const text = (x) => (typeof x === "string" ? x : JSON.stringify(x))