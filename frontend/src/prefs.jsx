import { createContext, useCallback, useContext, useEffect, useState } from "react"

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

const SETTINGS_KEY = "bugsense-settings-v1"
const PROFILE_KEY = "bugsense-profile-v1"
const PrefsContext = createContext(null)

function readStored(key, fallback) {
  try {
    const value = localStorage.getItem(key)
    return value ? { ...fallback, ...JSON.parse(value) } : fallback
  } catch {
    return fallback
  }
}

function writeStored(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch (error) {
    throw new Error("Browser storage is unavailable. Check your browser privacy settings.")
  }
}

export function PrefsProvider({ children }) {
  const [settings, setSettings] = useState(() => readStored(SETTINGS_KEY, DEFAULT_SETTINGS))
  const [profile, setProfile] = useState(() => readStored(PROFILE_KEY, DEFAULT_PROFILE))
  const [status, setStatus] = useState("ready")

  const load = useCallback(async () => {
    setStatus("loading")
    setSettings(readStored(SETTINGS_KEY, DEFAULT_SETTINGS))
    setProfile(readStored(PROFILE_KEY, DEFAULT_PROFILE))
    setStatus("ready")
  }, [])

  useEffect(() => {
    setSettings(readStored(SETTINGS_KEY, DEFAULT_SETTINGS))
    setProfile(readStored(PROFILE_KEY, DEFAULT_PROFILE))
  }, [])

  const saveSettings = async (values) => {
    const next = { ...DEFAULT_SETTINGS, ...values }
    writeStored(SETTINGS_KEY, next)
    setSettings(next)
    return next
  }

  const resetSettings = async () => {
    writeStored(SETTINGS_KEY, DEFAULT_SETTINGS)
    setSettings(DEFAULT_SETTINGS)
    return DEFAULT_SETTINGS
  }

  const saveProfile = async (values) => {
    const next = { ...DEFAULT_PROFILE, ...values }
    writeStored(PROFILE_KEY, next)
    setProfile(next)
    return next
  }

  return (
    <PrefsContext.Provider value={{ settings, profile, status, reload: load, saveSettings, resetSettings, saveProfile }}>
      {children}
    </PrefsContext.Provider>
  )
}

export const usePrefs = () => {
  const value = useContext(PrefsContext)
  if (!value) throw new Error("usePrefs must be used inside PrefsProvider")
  return value
}

export const initials = (name = "") =>
  name.trim().split(/\\s+/).filter(Boolean).slice(0, 2).map((word) => word[0].toUpperCase()).join("") || "?"
