import { useEffect, useState } from "react"
import { useSearchParams } from "react-router-dom"
import { API_URL } from "../api"
import { Card, PageHead, Tag, sevKind } from "../components/ui"

export default function BugHistory({ onOpen }) {
  const [bugs, setBugs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [params] = useSearchParams()
  const [q, setQ] = useState(params.get("q") || "")
  const [sev, setSev] = useState("All")

  useEffect(() => {
    fetch(`${API_URL}/bugs/history`)
      .then(async (r) => {
        const d = await r.json()
        if (!r.ok) throw new Error(d.detail || "Failed to fetch bug history")
        setBugs(d.bugs || [])
      })
      .catch((e) => setError(e.message || "Failed to load bug history"))
      .finally(() => setLoading(false))
  }, [])

  const shown = bugs.filter(
    (b) =>
      (sev === "All" || b.severity === sev) &&
      `${b.title} ${b.component} ${b.description}`.toLowerCase().includes(q.toLowerCase())
  )

  return (
    <>
      <PageHead title="History" sub="Every bug you have submitted, with its diagnosis." />
      <div className="row">
        <label className="grow1">Search<input className="in" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Title, component or description" /></label>
        <label className="grow1">Severity
          <select className="in" value={sev} onChange={(e) => setSev(e.target.value)}>
            {["All", "Critical", "High", "Medium", "Low"].map((s) => <option key={s}>{s}</option>)}
          </select>
        </label>
      </div>
      {error && <div className="error">{error}</div>}
      <Card title={`Past bugs (${shown.length})`}>
        {loading && <p>Loading…</p>}
        {!loading && !error && shown.length === 0 && <p>No bugs found.</p>}
        {shown.map((b) => (
          <div className="line" key={b.id}>
            <span>
              <b>#{b.id}</b> {b.title}<br />
              <small>{b.component || "Unknown"} · {b.environment || "Unknown"} · {b.created_at && new Date(b.created_at).toLocaleString()}</small>
            </span>
            <span className="row">
              {b.severity && <Tag kind={sevKind(b.severity)}>{b.severity}</Tag>}
              {b.priority && <Tag>{b.priority}</Tag>}
              <button className="btn alt" disabled={!b.analysis_result} onClick={() => onOpen(b)}>Open report</button>
            </span>
          </div>
        ))}
      </Card>
    </>
  )
}