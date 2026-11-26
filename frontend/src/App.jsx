import { useEffect, useState } from "react"
import { Routes, Route, useNavigate } from "react-router-dom"

import Sidebar from "./components/Sidebar"
import SubmitBug from "./pages/SubmitBug"
import BugHistory from "./pages/BugHistory"


function Dashboard() {
  const navigate = useNavigate()

  const [stats, setStats] = useState({
    total_bugs: 0,
    critical_bugs: 0,
    high_priority: 0,
    analyzed_bugs: 0,
  })

  const [loadingStats, setLoadingStats] = useState(true)
  const [statsError, setStatsError] = useState("")


  // -----------------------------------------
  // Fetch real-time bug statistics
  // -----------------------------------------

  const fetchStats = async () => {
    try {
      setStatsError("")

      const response = await fetch(
        "http://127.0.0.1:8000/bugs/stats"
      )

      if (!response.ok) {
        throw new Error("Failed to fetch dashboard statistics")
      }

      const data = await response.json()

      setStats(data)

    } catch (error) {
      console.error("Dashboard stats error:", error)

      setStatsError(
        "Unable to load live dashboard statistics."
      )

    } finally {
      setLoadingStats(false)
    }
  }


  // -----------------------------------------
  // Load stats when dashboard opens
  // -----------------------------------------

  useEffect(() => {
    fetchStats()
  }, [])


  // -----------------------------------------
  // Auto refresh every 5 seconds
  // -----------------------------------------

  useEffect(() => {
    const interval = setInterval(() => {
      fetchStats()
    }, 5000)

    return () => clearInterval(interval)
  }, [])


  return (
    <div className="min-h-screen bg-slate-950 text-white p-8">

      {/* Header */}

      <div className="flex items-center justify-between mb-8">

        <div>

          <h2 className="text-4xl font-bold text-cyan-400">
            Dashboard
          </h2>

          <p className="text-slate-400 mt-2">
            Monitor and analyze your software bugs.
          </p>

        </div>


        <button
          onClick={() => navigate("/submit-bug")}
          className="px-5 py-3 rounded-lg bg-cyan-500 text-slate-950 font-semibold hover:bg-cyan-400 transition"
        >
          + Submit New Bug
        </button>

      </div>


      {/* Error */}

      {statsError && (
        <div className="mb-6 p-4 rounded-lg border border-red-500/30 bg-red-500/10 text-red-400">
          {statsError}
        </div>
      )}


      {/* Live Status */}

      <div className="mb-5 flex items-center gap-2 text-xs text-slate-500">

        <span className="w-2 h-2 rounded-full bg-green-400"></span>

        Live database statistics

        {loadingStats && (
          <span className="text-cyan-400">
            Loading...
          </span>
        )}

      </div>


      {/* Stats */}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-5 mb-8">

        {/* Total Bugs */}

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">

          <p className="text-slate-400 text-sm">
            Total Bugs
          </p>

          <h3 className="text-3xl font-bold text-white mt-2">
            {stats.total_bugs}
          </h3>

          <p className="text-cyan-400 text-sm mt-2">
            From PostgreSQL
          </p>

        </div>


        {/* Critical Bugs */}

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">

          <p className="text-slate-400 text-sm">
            Critical Bugs
          </p>

          <h3 className="text-3xl font-bold text-red-400 mt-2">
            {stats.critical_bugs}
          </h3>

          <p className="text-red-400 text-sm mt-2">
            Requires attention
          </p>

        </div>


        {/* High Priority */}

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">

          <p className="text-slate-400 text-sm">
            High Priority
          </p>

          <h3 className="text-3xl font-bold text-orange-400 mt-2">
            {stats.high_priority}
          </h3>

          <p className="text-orange-400 text-sm mt-2">
            Needs review
          </p>

        </div>


        {/* Analyzed */}

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">

          <p className="text-slate-400 text-sm">
            Analyzed
          </p>

          <h3 className="text-3xl font-bold text-green-400 mt-2">
            {stats.analyzed_bugs}
          </h3>

          <p className="text-green-400 text-sm mt-2">
            Successfully analyzed
          </p>

        </div>

      </div>


      {/* Severity Overview */}

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 mb-8">

        <h3 className="text-xl font-semibold mb-6">
          Bug Severity Overview
        </h3>


        <div className="space-y-5">

          {/* Critical */}

          <div>

            <div className="flex justify-between text-sm mb-2">

              <span className="text-red-400">
                Critical
              </span>

              <span className="text-slate-400">
                {stats.critical_bugs}
              </span>

            </div>


            <div className="h-2 bg-slate-800 rounded-full">

              <div
                className="h-2 bg-red-500 rounded-full transition-all duration-500"
                style={{
                  width:
                    stats.total_bugs > 0
                      ? `${Math.min(
                          (stats.critical_bugs /
                            stats.total_bugs) *
                            100,
                          100
                        )}%`
                      : "0%",
                }}
              ></div>

            </div>

          </div>


          {/* High Priority */}

          <div>

            <div className="flex justify-between text-sm mb-2">

              <span className="text-orange-400">
                High Priority
              </span>

              <span className="text-slate-400">
                {stats.high_priority}
              </span>

            </div>


            <div className="h-2 bg-slate-800 rounded-full">

              <div
                className="h-2 bg-orange-500 rounded-full transition-all duration-500"
                style={{
                  width:
                    stats.total_bugs > 0
                      ? `${Math.min(
                          (stats.high_priority /
                            stats.total_bugs) *
                            100,
                          100
                        )}%`
                      : "0%",
                }}
              ></div>

            </div>

          </div>


          {/* Analyzed */}

          <div>

            <div className="flex justify-between text-sm mb-2">

              <span className="text-green-400">
                Analyzed
              </span>

              <span className="text-slate-400">
                {stats.analyzed_bugs}
              </span>

            </div>


            <div className="h-2 bg-slate-800 rounded-full">

              <div
                className="h-2 bg-green-500 rounded-full transition-all duration-500"
                style={{
                  width:
                    stats.total_bugs > 0
                      ? `${Math.min(
                          (stats.analyzed_bugs /
                            stats.total_bugs) *
                            100,
                          100
                        )}%`
                      : "0%",
                }}
              ></div>

            </div>

          </div>

        </div>

      </div>


      {/* Quick Actions */}

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 mb-8">

        <h3 className="text-xl font-semibold mb-6">
          Quick Actions
        </h3>


        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">

          {/* Submit Bug */}

          <button
            onClick={() => navigate("/submit-bug")}
            className="text-left p-5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 transition"
          >

            <div className="text-cyan-400 text-2xl mb-2">
              +
            </div>

            <h4 className="font-semibold">
              Submit Bug
            </h4>

            <p className="text-sm text-slate-400 mt-1">
              Analyze a new bug report.
            </p>

          </button>


          {/* Bug History */}

          <button
            onClick={() => navigate("/bug-history")}
            className="text-left p-5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 transition"
          >

            <div className="text-cyan-400 text-2xl mb-2">
              →
            </div>

            <h4 className="font-semibold">
              Bug History
            </h4>

            <p className="text-sm text-slate-400 mt-1">
              View previously analyzed bugs.
            </p>

          </button>

        </div>

      </div>


      {/* Recent Bugs */}

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">

        <div className="flex justify-between items-center mb-5">

          <h3 className="text-xl font-semibold">
            Recent Bug Reports
          </h3>

          <button
            onClick={() => navigate("/bug-history")}
            className="text-sm text-cyan-400 hover:text-cyan-300"
          >
            View All →
          </button>

        </div>


        <p className="text-slate-500 text-sm">
          Recent bug records are available in Bug History.
        </p>

      </div>

    </div>
  )
}


function App() {
  return (
    <div className="min-h-screen bg-slate-950 text-white flex">

      <Sidebar />

      <main className="flex-1">

        <Routes>

          {/* Dashboard */}

          <Route
            path="/"
            element={<Dashboard />}
          />


          {/* Submit Bug */}

          <Route
            path="/submit-bug"
            element={<SubmitBug />}
          />


          {/* Bug History */}

          <Route
            path="/bug-history"
            element={<BugHistory />}
          />

        </Routes>

      </main>

    </div>
  )
}


export default App