import { useCallback, useEffect, useMemo, useState } from "react"
import { API_URL, apiRequest } from "../api"
import { Card, PageHead, Tag, sevKind } from "../components/ui"

const PAGE_SIZE = 20

export default function BugHistory({ onOpen }) {
  const [bugs, setBugs] = useState([])
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [q, setQ] = useState("")
  const [sev, setSev] = useState("All")
  const [status, setStatus] = useState("All")

  const load = useCallback(async (nextOffset = offset) => {
    setLoading(true)
    setError("")
    try {
      const data = await apiRequest(`/bugs/history/summary?limit=${PAGE_SIZE}&offset=${nextOffset}`)
      setBugs(data.bugs || [])
      setTotal(data.total || 0)
      setOffset(nextOffset)
    } catch (err) {
      setError(err.message || "Failed to load bug history.")
    } finally {
      setLoading(false)
    }
  }, [offset])

  useEffect(() => { load(0) }, []) // initial page only

  const shown = useMemo(() => bugs.filter((bug) => {
    const matchesText = `${bug.title} ${bug.component || ""} ${bug.description || ""}`.toLowerCase().includes(q.toLowerCase())
    const matchesSeverity = sev === "All" || bug.severity === sev
    const matchesStatus = status === "All" || bug.analysis_status === status.toLowerCase()
    return matchesText && matchesSeverity && matchesStatus
  }), [bugs, q, sev, status])

  const start = total === 0 ? 0 : offset + 1
  const end = Math.min(offset + PAGE_SIZE, total)

  return (
    <>
      <PageHead title="History" sub="Every bug submitted to the platform, with its diagnosis.">
        <button className="btn alt" onClick={() => load(offset)} disabled={loading}>{loading ? "Loading…" : "Refresh"}</button>
        <a className="btn" href={`${API_URL}/bugs/history`} target="_blank" rel="noreferrer">Open JSON</a>
      </PageHead>

      <div className="row filters">
        <label className="grow2">Search<input className="in" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Title, component or description" /></label>
        <label className="grow1">Severity
          <select className="in" value={sev} onChange={(e) => setSev(e.target.value)}>
            {["All", "Critical", "High", "Medium", "Low"].map((value) => <option key={value}>{value}</option>)}
          </select>
        </label>
        <label className="grow1">Analysis status
          <select className="in" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="All">All</option>
            <option value="processing">Processing</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
          </select>
        </label>
      </div>

      {error && <div className="error" role="alert">{error}<button className="btn alt" onClick={() => load(offset)}>Retry</button></div>}

      <Card title={`Past bugs (${total.toLocaleString()})`}>
        {loading && <p>Loading reports…</p>}
        {!loading && shown.length === 0 && <p>No bug reports match these filters on this page.</p>}
        {shown.map((bug) => (
          <div className="line history-row" key={bug.id}>
            <span className="bug-title-wrap">
              <b>#{bug.id} · {bug.title}</b>
              <small>{bug.component || "Unknown component"} · {bug.environment || "Unknown environment"} · {bug.created_at ? new Date(bug.created_at).toLocaleString() : "Date unavailable"}</small>
            </span>
            <span className="row compact">
              {bug.severity && <Tag kind={sevKind(bug.severity)}>{bug.severity}</Tag>}
              {bug.priority && <Tag>{bug.priority}</Tag>}
              <Tag kind={bug.analysis_status === "completed" ? "ok" : bug.analysis_status === "failed" ? "hi" : "ai"}>{bug.analysis_status || "Pending"}</Tag>
              <button className="btn alt" onClick={() => onOpen(bug)}>Open report</button>
            </span>
          </div>
        ))}
        <div className="pagination">
          <span className="muted">Showing {start}–{end} of {total}</span>
          <div className="row compact">
            <button className="btn alt" disabled={loading || offset === 0} onClick={() => load(Math.max(0, offset - PAGE_SIZE))}>Previous</button>
            <button className="btn alt" disabled={loading || offset + PAGE_SIZE >= total} onClick={() => load(offset + PAGE_SIZE)}>Next</button>
          </div>
        </div>
      </Card>
    </>
  )
}
