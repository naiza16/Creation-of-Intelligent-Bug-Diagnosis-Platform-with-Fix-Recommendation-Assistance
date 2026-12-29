import { useCallback, useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { API_URL, apiRequest } from "../api"
import { Card, Line, PageHead, Stat, Tag, sevKind } from "../components/ui"

function Lifecycle({ bugs }) {
  const count = (predicate) => bugs.filter(predicate).length
  const stages = [
    { label: "Open", value: count((bug) => !["completed", "failed"].includes(bug.analysis_status)), color: "#2f6bff" },
    { label: "Analysed", value: count((bug) => bug.analysis_status === "completed"), color: "#14b8a6" },
    { label: "Failed", value: count((bug) => bug.analysis_status === "failed"), color: "#ef4444" },
    { label: "In knowledge base", value: count((bug) => bug.knowledge_base_status === "SYNCED"), color: "#8b5cf6" },
  ]
  const max = Math.max(1, ...stages.map((stage) => stage.value))
  return (
    <Card title="Bug lifecycle">
      {stages.map((stage) => (
        <div className="life-row" key={stage.label}>
          <div className="life-label"><span>{stage.label}</span><b>{stage.value}</b></div>
          <div className="track"><div className="bar" style={{ width: `${stage.value / max * 100}%`, background: stage.color }} /></div>
        </div>
      ))}
      <small className="muted">Counts reflect the latest page of loaded reports.</small>
    </Card>
  )
}

export default function Dashboard({ onOpen }) {
  const [stats, setStats] = useState(null)
  const [bugs, setBugs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  const load = useCallback(async () => {
    setLoading(true)
    setError("")
    try {
      const [summary, history] = await Promise.all([
        apiRequest("/bugs/stats"),
        apiRequest("/bugs/history/summary?limit=8&offset=0"),
      ])
      setStats(summary)
      setBugs(history.bugs || [])
    } catch (err) {
      setError(err.message || "Unable to load dashboard data.")
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  return (
    <>
      <PageHead title="Good morning" sub="Here is what needs your attention today.">
        <Link className="btn" to="/submit-bug">＋ Report a bug</Link>
      </PageHead>

      {error && <div className="error" role="alert">{error}<button className="btn alt" onClick={load}>Retry</button></div>}

      <div className="row dashboard-stats">
        <Stat label="Open bugs" value={loading ? "…" : stats?.total_bugs ?? "—"} note="Reports in PostgreSQL" />
        <Stat label="Critical" value={loading ? "…" : stats?.critical_bugs ?? "—"} note="Need attention" />
        <Stat label="High priority" value={loading ? "…" : stats?.high_priority ?? "—"} note="P0 / P1 reports" />
        <Stat label="Analysed" value={loading ? "…" : stats?.analyzed_bugs ?? "—"} note="Triage result stored" />
      </div>

      <div className="row top dashboard-grid">
        <Card title="Needs attention" className="grow2">
          <div className="card-toolbar">
            <span className="muted">{loading ? "Loading recent reports…" : `${bugs.length} latest reports`}</span>
            <button className="btn alt" onClick={load} disabled={loading}>{loading ? "Refreshing…" : "Refresh"}</button>
          </div>
          {!loading && bugs.length === 0 && <p>No bug reports yet. Submit your first report to begin.</p>}
          {bugs.map((bug) => (
            <div className="line dashboard-bug" key={bug.id}>
              <span className="bug-title-wrap">
                <button className="link" onClick={() => onOpen(bug)}>{bug.title}</button>
                <small>{bug.component || "Component not classified"} · #{bug.id}</small>
              </span>
              <span className="row compact">
                {bug.severity && <Tag kind={sevKind(bug.severity)}>{bug.severity}</Tag>}
                <Tag kind={bug.analysis_status === "completed" ? "ok" : bug.analysis_status === "failed" ? "hi" : "ai"}>
                  {bug.analysis_status || "Pending"}
                </Tag>
              </span>
            </div>
          ))}
          <Link className="btn alt" to="/bug-history">View all history</Link>
        </Card>

        <div className="col grow1">
          <Lifecycle bugs={bugs} />
          <Card title="How diagnosis works">
            <Line label="1. Triage and log analysis" value="First" />
            <Line label="2. Historical retrieval" value="Context" />
            <Line label="3. Root cause and duplicates" value="Analysis" />
            <Line label="4. Remediation suggestion" value="Review" />
            <Link className="btn alt" to="/agents">Explore agents</Link>
          </Card>
        </div>
      </div>
    </>
  )
}
