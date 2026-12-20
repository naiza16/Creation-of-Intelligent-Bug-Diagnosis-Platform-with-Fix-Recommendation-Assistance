import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { API_URL, pct, text } from "../api"
import { Card, Line, Ring, Tag, sevKind } from "../components/ui"

const STATUSES = ["Open", "In progress", "Resolved", "In knowledge base"]
const weak = (r) => !r || (typeof r.confidence === "number" && r.confidence < 0.4)
const Conf = ({ r }) => (weak(r) ? <Tag>Insufficient evidence</Tag> : <Tag kind="ai">{pct(r.confidence)}% confidence</Tag>)
const key = (d) => `tracefix-report-${d.id ?? "new"}`

function issueMarkdown(d) {
  const { triage: t, log_analysis: l, root_cause: rc, remediation: f } = d
  return [
    `## ${d.title || "Bug report"}`,
    `**Severity:** ${t?.severity ?? "-"}  **Priority:** ${t?.priority ?? "-"}  **Component:** ${t?.component ?? "-"}`,
    `### Error\n${l?.exception_type ?? ""}: ${l?.error_message ?? ""}\n${l?.file_name ?? ""}:${l?.line_number ?? ""}`,
    `### Root cause\n${rc?.root_cause ?? "Not established"}`,
    `### Suggested fix\n${f?.recommended_fix ?? "None"}`,
  ].join("\n\n")
}

export default function Report({ data: selected }) {
  const [latest, setLatest] = useState(null)
  const [loading, setLoading] = useState(false)
  const [copied, setCopied] = useState(false)
  const [editing, setEditing] = useState(false)
  const [after, setAfter] = useState(null)
  const [saved, setSaved] = useState({ status: "Open", owner: "", decision: "", worked: "" })

  useEffect(() => {
    if (selected) return
    setLoading(true)
    fetch(`${API_URL}/bugs/history`)
      .then((r) => r.json())
      .then((d) => {
        const bug = [...(d.bugs || [])]
          .filter((b) => b.analysis_result)
          .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0]
        if (bug) setLatest({ ...bug, ...bug.analysis_result })
      })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [selected])

  const data = selected || latest

  useEffect(() => {
    if (!data) return
    try { setSaved((s) => ({ ...s, ...JSON.parse(localStorage.getItem(key(data)) || "{}") })) } catch { /* ignore */ }
    setAfter(null)
    setEditing(false)
  }, [data])

  const update = (patch) => {
    const next = { ...saved, ...patch }
    setSaved(next)
    try { localStorage.setItem(key(data), JSON.stringify(next)) } catch { /* ignore */ }
  }

  if (!data) {
    return (
      <Card>
        <h2>Diagnosis report</h2>
        <p>{loading ? "Loading your latest report…" : "No analysed bugs yet."}</p>
        {!loading && <div className="row"><Link className="btn" to="/submit-bug">Report a bug</Link><Link className="btn alt" to="/bug-history">Open from history</Link></div>}
      </Card>
    )
  }

  const { triage: t, log_analysis: log, root_cause: rc, duplicate_detection: dup, remediation: fix } = data
  const before = fix?.code_before
  const afterCode = after ?? fix?.code_after
  const original = [data.description, data.stack_trace, data.logs].filter(Boolean).join("\n\n")

  const copyIssue = async () => {
    try { await navigator.clipboard.writeText(issueMarkdown(data)); setCopied(true); setTimeout(() => setCopied(false), 2500) } catch { /* ignore */ }
  }
  const exportJson = () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }))
    const a = document.createElement("a")
    a.href = url
    a.download = `report-${data.id ?? "new"}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <>
      <div className="page-head">
        <span className="crumb"><Link to="/">Dashboard</Link> / {data.id ? `#${data.id}` : "Report"}{selected ? "" : " · your most recent analysed bug"}</span>
        <div className="row">
          <button className="btn alt" onClick={exportJson}>Export</button>
          <button className="btn" onClick={copyIssue}>{copied ? "Copied to clipboard" : "Create GitHub issue"}</button>
        </div>
      </div>

      <div className="hero">
        <div>
          <div className="row">
            {t?.severity && <Tag kind={sevKind(t.severity)}>Severity: {t.severity}</Tag>}
            {t?.priority && <Tag>{t.priority}</Tag>}
            {t?.component && <Tag>{t.component}</Tag>}
            {dup?.is_duplicate && <Tag kind="kb">Likely duplicate</Tag>}
          </div>
          <h1>{data.title || "Untitled bug"}</h1>
          <p>{weak(rc) ? "Not enough evidence for a reliable root cause." : rc.root_cause}</p>
        </div>
        <div className="rings">
          <Ring value={rc?.confidence} label="Root cause" />
          <Ring value={dup?.similarity} label="Duplicate match" />
          <Ring value={fix?.confidence} label="Fix" />
        </div>
      </div>

      <div className="row">
        {[["Triage", t], ["Log analysis", log], ["Root cause", rc], ["Duplicates", dup], ["Remediation", fix]].map(([n, r]) => (
          <div className={`step ${r ? "" : "none"}`} key={n}><b>{n}</b><span>{r ? "Done" : "No output"}</span></div>
        ))}
      </div>

      <p className="legend"><Tag kind="ai">Agent conclusion</Tag> <Tag kind="kb">From knowledge base</Tag> <Tag kind="ok">Recommendation</Tag></p>

      <div className="row top">
        <div className="col grow2">
          <Card>
            <div className="card-head" style={{ justifyContent: "flex-start" }}>
              <h2>Suggested fix</h2>
              {!weak(fix) && <Tag kind="ok">{pct(fix.confidence)}% confidence</Tag>}
              {saved.decision && <Tag kind={saved.decision === "Rejected" ? "hi" : "ok"}>{saved.decision}</Tag>}
            </div>
            {weak(fix) ? <Tag>Insufficient evidence</Tag> : (
              <>
                <p>{fix.recommended_fix}</p>
                {(before || afterCode) ? (
                  <>
                    <b>Before</b><pre className="code del">{before || "—"}</pre>
                    <b>After</b>
                    {editing
                      ? <textarea className="in mono" rows={6} value={afterCode || ""} onChange={(e) => setAfter(e.target.value)} />
                      : <pre className="code add">{afterCode || "—"}</pre>}
                    <div className="row">
                      <button className="btn" onClick={() => update({ decision: "Accepted" })}>Accept</button>
                      <button className="btn alt" onClick={() => setEditing(!editing)}>{editing ? "Done" : "Edit"}</button>
                      <button className="btn alt" onClick={() => update({ decision: "Rejected" })}>Reject</button>
                    </div>
                  </>
                ) : (
                  <p className="note">No code change was returned for this bug. Before and after code appears here when the Remediation Agent returns <code>code_before</code> and <code>code_after</code>.</p>
                )}
                <p className="note">Suggestion only. Test it before merging.</p>
                {fix.alternative_fixes?.length > 0 && <details><summary>Other options ({fix.alternative_fixes.length})</summary><ul className="bullets">{fix.alternative_fixes.map((x, i) => <li key={i}>{text(x)}</li>)}</ul></details>}
                {fix.investigation_steps?.length > 0 && <details><summary>Steps to check ({fix.investigation_steps.length})</summary><ul className="bullets">{fix.investigation_steps.map((x, i) => <li key={i}>{text(x)}</li>)}</ul></details>}
              </>
            )}
          </Card>

          <Card title="Root cause">
            {weak(rc) ? <Tag>Insufficient evidence</Tag> : (
              <>
                <div><Tag kind="ai">Agent reasoning</Tag></div>
                <p>{rc.reasoning || rc.root_cause}</p>
              </>
            )}
            {rc?.supporting_evidence?.length > 0 && (
              <>
                <div><Tag kind="kb">Evidence</Tag></div>
                {rc.supporting_evidence.map((x, i) => <details key={i}><summary>{text(x).slice(0, 70)}{text(x).length > 70 ? "…" : ""}</summary><p>{text(x)}</p></details>)}
              </>
            )}
          </Card>

          <Card title="Duplicate matches">
            {dup?.similar_bug_id ? (
              <div>
                <div className="line"><span>#{dup.similar_bug_id} · {dup.is_duplicate ? "Duplicate" : "Not a duplicate"}</span><b>{pct(dup.similarity) ?? "—"}%</b></div>
                <div className="track"><div className="bar" style={{ width: `${pct(dup.similarity) ?? 0}%` }} /></div>
              </div>
            ) : <p>No similar bug found.</p>}
            {dup?.reasoning && <p>{dup.reasoning}</p>}
          </Card>
        </div>

        <div className="col grow1">
          <Card title="Triage">
            <div><Conf r={t} /></div>
            <p>{t?.reasoning}</p>
          </Card>
          <Card title="Log analysis">
            <div><Conf r={log} /></div>
            <Line label="Exception" value={log?.exception_type} />
            <Line label="Message" value={log?.error_message} />
            <Line label="Failure point" value={log?.file_name ? `${log.file_name}:${log.line_number ?? "?"}` : null} />
            {log?.code_path && <><b>Code path</b><pre>{log.code_path}</pre></>}
          </Card>
          <Card title="Original submission">
            <details><summary>Show description and log</summary>{original ? <pre>{original}</pre> : <p>Not available for this report.</p>}</details>
          </Card>
          <Card title="Did the fix work?">
            <div className="row">
              {["Yes", "No"].map((v) => <button key={v} className={`btn ${saved.worked === v ? "" : "alt"}`} onClick={() => update({ worked: v })}>{v}</button>)}
            </div>
            <p className="note">Confirmed fixes can be added to the knowledge base after approval.</p>
          </Card>
          <Card title="Status and owner">
            {STATUSES.map((s) => <button key={s} className={`opt ${saved.status === s ? "on" : ""}`} onClick={() => update({ status: s })}>{s}</button>)}
            <label>Assigned to<input className="in" value={saved.owner} onChange={(e) => update({ owner: e.target.value })} placeholder="Name of the developer" /></label>
            <p className="note">Saved in this browser only.</p>
          </Card>
          <Card title="Ask about this bug">
            <input className="in" disabled placeholder="Ask a question about this report" />
            <p className="note">Needs a chat endpoint on the backend.</p>
          </Card>
        </div>
      </div>
    </>
  )
}