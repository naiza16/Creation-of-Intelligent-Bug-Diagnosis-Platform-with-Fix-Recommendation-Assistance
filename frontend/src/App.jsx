
import "./App.css"
import { useEffect, useState } from "react"
import { Routes, Route, useLocation, useNavigate } from "react-router-dom"
import Sidebar from "./components/Sidebar"
import Dashboard from "./pages/Dashboard"
import SubmitBug from "./pages/SubmitBug"
import Report from "./pages/Report"
import BugHistory from "./pages/BugHistory"
import Agents from "./pages/Agents"
import Knowledge from "./pages/Knowledge"
import Analytics from "./pages/Analytics"
import Testing from "./pages/Testing"
import Settings from "./pages/Settings"
import Profile from "./pages/Profile"
import { API_URL, apiRequest } from "./api"
import { usePrefs } from "./prefs"

export default function App() {
  const [current, setCurrent] = useState(null)
  const navigate = useNavigate()
  const location = useLocation()
  const { profile, status } = usePrefs()

  useEffect(() => {
    if (status !== "ready" || sessionStorage.getItem("tracefix-start")) return

    sessionStorage.setItem("tracefix-start", "1")

    if (location.pathname === "/" && profile.start_page !== "/") {
      navigate(profile.start_page, { replace: true })
    }
  }, [status]) // eslint-disable-line react-hooks/exhaustive-deps

  // Keep receiving partial diagnosis results from the backend.
  useEffect(() => {
    const bugId = current?.bug_id ?? current?.id

    if (!bugId || !["processing"].includes(current?.analysis_status)) {
      return
    }

    let cancelled = false
    let timer = null

    const poll = async () => {
      try {
        const response = await fetch(
          `${API_URL}/bugs/${bugId}/status`,
          { cache: "no-store" }
        )

        if (!response.ok) {
          throw new Error(`Status API returned ${response.status}`)
        }

        const result = await response.json()

        if (cancelled) return

        const snapshot = result.analysis_result || {}

        // Merge each available stage without removing previous results.
        setCurrent((previous) => {
          if (!previous || String(previous.bug_id ?? previous.id) !== String(bugId)) {
            return previous
          }

          return {
            ...previous,
            ...snapshot,
            bug_id: result.bug_id ?? previous.bug_id,
            id: result.bug_id ?? previous.id,
            analysis_result: snapshot,
            analysis_status: result.analysis_status || snapshot.analysis_status || "processing",
            current_stage: result.current_stage || snapshot.current_stage,
            analysis_error: result.analysis_error || snapshot.analysis_error,
          }
        })

        const analysisStatus =
          result.analysis_status || snapshot.analysis_status || "processing"

        if (analysisStatus === "completed" || analysisStatus === "failed") {
          return
        }

        timer = setTimeout(poll, 1500)
      } catch (error) {
        console.error("Diagnosis polling error:", error)

        if (!cancelled) {
          timer = setTimeout(poll, 2000)
        }
      }
    }

    poll()

    return () => {
      cancelled = true
      if (timer) clearTimeout(timer)
    }
  }, [current?.bug_id, current?.id, current?.analysis_status])

  const handleAnalysisComplete = (data, meta = {}) => {
    setCurrent({
      ...meta,
      ...data,
      title: data.title ?? meta.title,
      bug_id: data.bug_id ?? data.id,
      analysis_status: data.analysis_status ?? "completed",
    })

    navigate("/report")
  }

  const openBug = async (bug) => {
    const bugId = bug.id ?? bug.bug_id
    if (!bugId) return

    // Render the lightweight row immediately, then fetch the full diagnosis.
    setCurrent({
      ...bug,
      id: bugId,
      bug_id: bugId,
      analysis_status: bug.analysis_status || "loading",
    })
    navigate("/report")

    try {
      const detail = await apiRequest(`/bugs/${bugId}`)
      const result = detail.analysis_result || {}
      setCurrent({
        ...detail,
        ...result,
        id: bugId,
        bug_id: bugId,
        analysis_result: result,
        analysis_status: result.analysis_status || detail.analysis_status || "completed",
      })
    } catch (error) {
      setCurrent((previous) => ({
        ...previous,
        analysis_status: "failed",
        analysis_error: error.message || "Could not load this bug report.",
      }))
    }
  }

  return (
    <div className="app">
      <Sidebar hasReport={Boolean(current)} />

      <main className="main">
        <div className="srch">
          <input
            className="in"
            aria-label="Search"
            placeholder="Search bugs, components or errors (press Enter)"
            onKeyDown={(e) =>
              e.key === "Enter" &&
              navigate(`/bug-history?q=${encodeURIComponent(e.target.value)}`)
            }
          />
        </div>

        <Routes>
          <Route path="/" element={<Dashboard onOpen={openBug} />} />

          <Route
            path="/submit-bug"
            element={<SubmitBug onAnalysisComplete={handleAnalysisComplete} />}
          />

          <Route path="/report" element={<Report data={current} />} />
          <Route path="/bug-history" element={<BugHistory onOpen={openBug} />} />
          <Route path="/agents" element={<Agents data={current} />} />
          <Route path="/knowledge" element={<Knowledge />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/testing" element={<Testing />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/profile" element={<Profile />} />
        </Routes>
      </main>
    </div>
  )
}
