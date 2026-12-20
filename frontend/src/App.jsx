import "./App.css"
import { useState } from "react"
import { Routes, Route, useNavigate } from "react-router-dom"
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

export default function App() {
  const [current, setCurrent] = useState(null)
  const navigate = useNavigate()

  const handleAnalysisComplete = (data, meta = {}) => {
    setCurrent({ ...data, title: data.title ?? meta.title })
    navigate("/report")
  }

  const openBug = (bug) => {
    setCurrent({ id: bug.id, title: bug.title, ...(bug.analysis_result || {}) })
    navigate("/report")
  }

  return (
    <div className="app">
      <Sidebar hasReport={Boolean(current)} />
      <main className="main">
        <Routes>
          <Route path="/" element={<Dashboard onOpen={openBug} />} />
          <Route path="/submit-bug" element={<SubmitBug onAnalysisComplete={handleAnalysisComplete} />} />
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