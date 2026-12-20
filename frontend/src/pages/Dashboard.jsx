import { useCallback, useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { API_URL } from "../api"
import { Card, Line, PageHead, Stat, Tag, sevKind } from "../components/ui"

export default function Dashboard({ onOpen }) {
  const [stats, setStats] = useState({})
  const [bugs, setBugs] = useState([])
  const [error, setError] = useState("")

  const load = useCallback(async () => {
    try {
      setError("")
      const [s, h] = await Promise.all([fetch(`${API_URL}/bugs/stats`), fetch(`${API_URL}/bugs/history`)])
      if (!s.ok || !h.ok) throw new Error("The server did not respond correctly.")
      setStats(await s.json())
      setBugs((await h.json()).bugs || [])
    } catch (e) {
      setError(e.message || "Unable to load dashboard data.")
    }
  }, [])
  useEffect(() => { load() }, [load])

  return (
    <>
      <PageHead title="Dashboard" sub="What needs your attention today.">
        <button className="btn alt" onClick={load}>Refresh</button>
        <Link className="btn" to="/submit-bug">Report a bug</Link>
      </PageHead>
      {error && <div className="error">{error} <button className="btn alt" onClick={load}>Retry</button></div>}
      <div className="row">
        <Stat label="Total bugs" value={stats.total_bugs ?? "—"} note="In the database" />
        <Stat label="Critical" value={stats.critical_bugs ?? "—"} note="Need attention" />
        <Stat label="High priority" value={stats.high_priority ?? "—"} note="Need review" />
        <Stat label="Analysed" value={stats.analyzed_bugs ?? "—"} note="Diagnosis complete" />
      </div>
      <div className="row top">
        <Card title="Recent bugs" className="grow2">
          {bugs.length === 0 && <p>No bugs yet. Report your first bug to start.</p>}
          {bugs.slice(0, 6).map((b) => (
            <div className="line" key={b.id}>
              <span><button className="link" onClick={() => onOpen(b)}>{b.title}</button><br /><small>{b.component || "Unknown component"}</small></span>
              <span>{b.severity && <Tag kind={sevKind(b.severity)}>{b.severity}</Tag>}</span>
            </div>
          ))}
        </Card>
        <Card title="How a diagnosis works" className="grow1">
          <Line label="1. Triage and log analysis" value="together" />
          <Line label="2. Root cause" value="uses both" />
          <Line label="3. Duplicate check" value="past bugs" />
          <Line label="4. Recommended fix" value="last" />
          <Link className="btn alt" to="/agents">See the agents</Link>
        </Card>
      </div>
    </>
  )
}