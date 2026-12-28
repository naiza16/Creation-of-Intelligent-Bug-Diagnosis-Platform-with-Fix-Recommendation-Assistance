import { createContext, useCallback, useContext, useEffect, useState } from "react"
import { API_URL } from "./api"

export const DEFAULT_SETTINGS = {
  duplicate_threshold: 85,
  related_threshold: 65,
  min_confidence: 40,
  similar_bugs_to_retrieve: 5,
  run_duplicate_check: true,
  suggest_fixes: true,
  mask_secrets: true,
  mask_emails: true,
  require_approval: true,
  block_duplicates: true,
  require_confirmed_fix: true,
  default_environment: "Production",
  default_months: 12,
  alert_critical: true,
  alert_fix_ready: false,
  weekly_summary: true,
}

export const DEFAULT_PROFILE = {
  full_name: "",
  email: "",
  role: "Developer",
  team: "",
  timezone: "UTC",
  start_page: "/",
}

const PrefsContext = createContext(null)

async function request(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, { headers: { "Content-Type": "application/json" }, ...options })
  const body = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Could not save. Check the values and try again.")
  return body
}

export function PrefsProvider({ children }) {
  const [settings, setSettings] = useState(DEFAULT_SETTINGS)
  const [profile, setProfile] = useState(DEFAULT_PROFILE)
  const [status, setStatus] = useState("loading")

  const load = useCallback(async () => {
    try {
      const [s, p] = await Promise.all([request("/settings"), request("/profile")])
      setSettings({ ...DEFAULT_SETTINGS, ...s })
      setProfile({ ...DEFAULT_PROFILE, ...p })
      setStatus("ready")
    } catch {
      setStatus("offline")
    }
  }, [])
  useEffect(() => { load() }, [load])

  const saveSettings = async (values) => {
    const s = await request("/settings", { method: "PUT", body: JSON.stringify(values) })
    setSettings(s)
    return s
  }
  const resetSettings = async () => {
    const s = await request("/settings/reset", { method: "POST" })
    setSettings(s)
    return s
  }
  const saveProfile = async (values) => {
    const p = await request("/profile", { method: "PUT", body: JSON.stringify(values) })
    setProfile(p)
    return p
  }

  return (
    <PrefsContext.Provider value={{ settings, profile, status, reload: load, saveSettings, resetSettings, saveProfile }}>
      {children}
    </PrefsContext.Provider>
  )
}

export const usePrefs = () => useContext(PrefsContext)

export const initials = (name = "") =>
  name.trim().split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("") || "?"