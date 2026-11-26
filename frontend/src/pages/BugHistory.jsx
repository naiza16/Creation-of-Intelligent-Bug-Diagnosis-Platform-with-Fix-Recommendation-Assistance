import { useEffect, useState } from "react"

function BugHistory() {
  const [bugs, setBugs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  useEffect(() => {
    fetch("http://127.0.0.1:8000/bugs/history")
      .then(async (response) => {
        const data = await response.json()

        if (!response.ok) {
          throw new Error(data.detail || "Failed to fetch bug history")
        }

        return data
      })
      .then((data) => {
        setBugs(data.bugs || [])
      })
      .catch((err) => {
        console.error("Bug History API Error:", err)
        setError(err.message || "Failed to load bug history")
      })
      .finally(() => {
        setLoading(false)
      })
  }, [])

  return (
    <div className="min-h-screen bg-slate-950 text-white p-8">

      <div className="mb-8">
        <h2 className="text-3xl font-bold text-cyan-400">
          Bug History
        </h2>

        <p className="text-slate-400 mt-2">
          Previously submitted and analyzed bugs.
        </p>
      </div>

      {/* Loading */}
      {loading && (
        <div className="text-slate-400">
          Loading bug history...
        </div>
      )}

      {/* Error */}
      {!loading && error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-400">
          {error}
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && bugs.length === 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-8 text-center">
          <p className="text-slate-400">
            No bugs have been submitted yet.
          </p>
        </div>
      )}

      {/* Bug List */}
      {!loading && !error && bugs.length > 0 && (
        <div className="space-y-4">

          {bugs.map((bug) => (
            <div
              key={bug.id}
              className="bg-slate-900 border border-slate-800 rounded-xl p-6 hover:border-cyan-500/40 transition"
            >

              <div className="flex justify-between items-start gap-4">

                <div>
                  <h3 className="text-lg font-semibold text-white">
                    {bug.title}
                  </h3>

                  <p className="text-sm text-slate-500 mt-1">
                    Bug ID: #{bug.id}
                  </p>
                </div>

                <div className="flex gap-2">

                  {bug.severity && (
                    <span className="px-3 py-1 rounded-full text-xs font-medium bg-red-500/10 text-red-400 border border-red-500/20">
                      {bug.severity}
                    </span>
                  )}

                  {bug.priority && (
                    <span className="px-3 py-1 rounded-full text-xs font-medium bg-yellow-500/10 text-yellow-400 border border-yellow-500/20">
                      {bug.priority}
                    </span>
                  )}

                </div>

              </div>

              <p className="text-slate-400 mt-4 leading-relaxed">
                {bug.description}
              </p>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">

                <div>
                  <p className="text-xs text-slate-500">
                    Component
                  </p>

                  <p className="text-sm text-slate-300 mt-1">
                    {bug.component || "Unknown"}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500">
                    Environment
                  </p>

                  <p className="text-sm text-slate-300 mt-1">
                    {bug.environment || "Unknown"}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500">
                    Submitted
                  </p>

                  <p className="text-sm text-slate-300 mt-1">
                    {new Date(bug.created_at).toLocaleString()}
                  </p>
                </div>

              </div>

            </div>
          ))}

        </div>
      )}

    </div>
  )
}

export default BugHistory