import { useCallback, useEffect, useState } from "react"
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"
import { API_URL } from "../api"
import { Card, Line as Row, Meter, PageHead, Stat, Tag } from "../components/ui"
import { usePrefs } from "../prefs"

const normalize = (data) =>
  Array.isArray(data) ? data.map((i) => ({ name: i.name ?? i.month ?? "Unknown", count: Number(i.count ?? 0) })) : []

const tip = { background: "#fff", border: "1px solid #e1e7ef", borderRadius: 8 }

function Dist({ title, data, color }) {
  return (
    <Card title={title} className="grow2">
      {data.length === 0 ? <p>No data available.</p> : (
        <ResponsiveContainer width="100%" height={270}>
          <BarChart data={data} margin={{ top: 10, right: 10, left: -15, bottom: 45 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e8edf4" />
            <XAxis dataKey="name" stroke="#44546b" angle={-25} textAnchor="end" interval={0} tick={{ fontSize: 11 }} />
            <YAxis stroke="#44546b" />
            <Tooltip contentStyle={tip} />
            <Bar dataKey="count" fill={color} radius={[6, 6, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </Card>
  )
}

export default function Analytics() {
  const [data, setData] = useState(null)
  const { settings } = usePrefs()
  const [months, setMonths] = useState(settings.default_months)
  useEffect(() => setMonths(settings.default_months), [settings.default_months])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  const load = useCallback(async () => {
    setLoading(true)
    setError("")
    try {
      const res = await fetch(`${API_URL}/analytics/defects?months=${months}`)
      if (!res.ok) throw new Error(`Server returned HTTP ${res.status}`)
      setData(await res.json())
    } catch (e) {
      setError(e.message || "Unable to load analytics. Please check the backend server.")
    } finally {
      setLoading(false)
    }
  }, [months])
  useEffect(() => { load() }, [load])

  const dup = data?.duplicate_analytics || {}
  const clustering = data?.clustering_analytics || {}
  const trend = (data?.monthly_trends || []).map((i) => ({ month: i.month, count: Number(i.count ?? 0) }))

  return (
    <>
      <PageHead title="Defect patterns" sub="Trends, recurring problems, root causes and groups of similar bugs.">
        <select className="in" style={{ width: "auto" }} value={months} onChange={(e) => setMonths(Number(e.target.value))} aria-label="Time range">
          {[3, 6, 12, 24, 60].map((m) => <option key={m} value={m}>Last {m} months</option>)}
        </select>
        <button className="btn" onClick={load} disabled={loading}>{loading ? "Refreshing…" : "Refresh"}</button>
      </PageHead>

      {error && <div className="error">{error} <button className="btn alt" onClick={load}>Retry</button></div>}
      {loading && !data && <p>Loading defect analytics…</p>}

      {data && (
        <>
          <div className="row">
            <Stat label="Total bugs" value={(data.summary?.total_bugs ?? 0).toLocaleString()} note="Recorded reports" />
            <Stat label="Analysed" value={(data.summary?.analyzed_bugs ?? 0).toLocaleString()} note="Processed by the agents" />
            <Stat label="Duplicates" value={dup.duplicate_bugs ?? 0} note="Flagged by duplicate detection" />
            <Stat label="Detection rate" value={`${dup.duplicate_detection_rate ?? 0}%`} note={`${dup.duplicate_checked ?? 0} bugs checked`} />
          </div>

          <div className="row top">
            <Dist title="Severity" data={normalize(data.severity_distribution)} color="#ef4444" />
            <Dist title="Priority" data={normalize(data.priority_distribution)} color="#2f6bff" />
            <Dist title="Components" data={normalize(data.component_distribution)} color="#14b8a6" />
            <Dist title="Programming languages" data={normalize(data.language_distribution)} color="#8b5cf6" />
          </div>

          <Card title="Bugs per month">
            {trend.length === 0 ? <p>No data available.</p> : (
              <ResponsiveContainer width="100%" height={280}>
                <LineChart data={trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8edf4" />
                  <XAxis dataKey="month" stroke="#44546b" />
                  <YAxis stroke="#44546b" />
                  <Tooltip contentStyle={tip} />
                  <Line type="monotone" dataKey="count" name="Reported bugs" stroke="#2f6bff" strokeWidth={3} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </Card>

          <div className="row top">
            <Dist title="Common root causes" data={normalize(data.root_cause_patterns)} color="#f59e0b" />
            <Dist title="Common exceptions" data={normalize(data.exception_patterns)} color="#ec4899" />
          </div>

          <div className="row top">
            <Card title="Duplicate detection" className="grow1">
              <Meter label="Detection rate" value={Number(dup.duplicate_detection_rate ?? 0)} />
              <Row label="Duplicate reports" value={dup.duplicate_bugs ?? 0} />
              <Row label="Non-duplicate reports" value={dup.non_duplicate_bugs ?? 0} />
              <Row label="Reports checked" value={dup.duplicate_checked ?? 0} />
            </Card>
            <Card title="Most often matched past bugs" className="grow1">
              {(dup.matched_historical_bugs || []).length === 0 && <p>No matches yet.</p>}
              {(dup.matched_historical_bugs || []).map((m) => <Row key={m.bug_id} label={`#${m.bug_id}`} value={`${m.count} matches`} />)}
            </Card>
          </div>

          <Card title="Groups of similar bugs" tag={clustering.status === "success" && <Tag kind="ai">{clustering.number_of_clusters ?? 0} groups</Tag>}>
            {clustering.status !== "success" ? (
              <p>Clustering is unavailable: {clustering.message || "no results returned."}</p>
            ) : (
              <>
                <p>Exploratory grouping using {clustering.embedding_model || "stored embeddings"} on {(clustering.sampled_records ?? 0).toLocaleString()} of {(clustering.total_historical_records ?? 0).toLocaleString()} records. It is not a validated sample of the whole dataset.</p>
                <div className="row top">
                  {(clustering.clusters || []).map((c) => (
                    <div className="card grow1 min" key={c.cluster_id}>
                      <div className="card-head"><h2>Group {c.cluster_id}</h2><Tag kind="kb">{c.bug_count.toLocaleString()} bugs</Tag></div>
                      <b>Top components</b>
                      {(c.top_components || []).map((x) => <Row key={x.name} label={x.name} value={x.count} />)}
                      <b>Severity</b>
                      <div className="row">{(c.severity_distribution || []).map((s) => <Tag key={s.name}>{s.name}: {s.count}</Tag>)}</div>
                      <p className="note">Sample bugs: {(c.sample_bug_ids || []).map((id) => `#${id}`).join(", ") || "none"}</p>
                    </div>
                  ))}
                </div>
              </>
            )}
          </Card>
        </>
      )}
    </>
  )
}