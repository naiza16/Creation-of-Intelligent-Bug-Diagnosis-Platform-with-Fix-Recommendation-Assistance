
import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { API_URL, pct, text } from "../api"
import { Card, Line, Ring, Tag, sevKind } from "../components/ui"
import { usePrefs } from "../prefs"

const STATUSES = ["Open", "In progress", "Resolved", "In knowledge base"]
const key = (d) => `tracefix-report-${d.id ?? d.bug_id ?? "new"}`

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
  const { settings } = usePrefs()
  const min = settings.min_confidence / 100
  const weak = (r) => !r || (typeof r.confidence === "number" && r.confidence < min)
  const Conf = ({ r }) =>
    weak(r) ? <Tag>Insufficient evidence</Tag> : <Tag kind="ai">{pct(r.confidence)}% confidence</Tag>

  const [latest, setLatest] = useState(null)
  const [loading, setLoading] = useState(false)
  const [copied, setCopied] = useState(false)
  const [editing, setEditing] = useState(false)
  const [after, setAfter] = useState(null)
  const [saved, setSaved] = useState({ status: "Open", owner: "", decision: "", worked: "", added: false })
  const [kb, setKb] = useState({ resolution: "", root_cause: "", fix: "" })
  const [kbBusy, setKbBusy] = useState(false)
  const [kbMsg, setKbMsg] = useState(null)
  const [chat, setChat] = useState([])
  const [question, setQuestion] = useState("")
  const [asking, setAsking] = useState(false)
  const [src, setSrc] = useState("")
  const [gen, setGen] = useState(null)
  const [genBusy, setGenBusy] = useState(false)
  const [genMsg, setGenMsg] = useState(null)

  useEffect(() => {
    if (selected) return
    const controller = new AbortController()
    setLoading(true)

    fetch(`${API_URL}/bugs/history/summary?limit=1&offset=0`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("Could not load recent reports.")
        return response.json()
      })
      .then(async (summary) => {
        const latestBug = summary.bugs?.[0]
        if (!latestBug) return
        const response = await fetch(`${API_URL}/bugs/${latestBug.id}`, { signal: controller.signal })
        if (!response.ok) throw new Error("Could not load the latest diagnosis.")
        const detail = await response.json()
        const result = detail.analysis_result || {}
        setLatest({ ...detail, ...result, id: detail.id, bug_id: detail.id, analysis_result: result })
      })
      .catch((error) => {
        if (error.name !== "AbortError") console.error("Report load failed:", error)
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })

    return () => controller.abort()
  }, [selected])

  const data = selected || latest

  useEffect(() => {
    if (!data) return

    try {
      setSaved((s) => ({
        ...s,
        ...JSON.parse(localStorage.getItem(key(data)) || "{}"),
      }))
    } catch {
      // Ignore invalid local storage data.
    }

    setAfter(null)
    setEditing(false)
    setKb({ resolution: "", root_cause: "", fix: "" })
    setKbMsg(null)
    setChat([])
    setQuestion("")
    setSrc("")
    setGen(null)
    setGenMsg(null)
  }, [data?.id, data?.bug_id])

  const update = (patch) => {
    const next = { ...saved, ...patch }
    setSaved(next)

    try {
      localStorage.setItem(key(data), JSON.stringify(next))
    } catch {
      // Ignore storage errors.
    }
  }

  if (!data) {
    return (
      <Card>
        <h2>Diagnosis report</h2>
        <p>{loading ? "Loading your latest report…" : "No analysed bugs yet."}</p>
        {!loading && (
          <div className="row">
            <Link className="btn" to="/submit-bug">Report a bug</Link>
            <Link className="btn alt" to="/bug-history">Open from history</Link>
          </div>
        )}
      </Card>
    )
  }

  const {
    triage: t,
    log_analysis: log,
    root_cause: rc,
    duplicate_detection: dup,
    remediation: fix,
  } = data

  const processing = data.analysis_status === "processing" || data.analysis_status === "loading"
  const failed = data.analysis_status === "failed"

  const before = gen?.code_before ?? fix?.code_before
  const afterCode = after ?? gen?.code_after ?? fix?.code_after
  const original = [data.description, data.stack_trace, data.logs].filter(Boolean).join("\n\n")
  const bugId = data.id ?? data.bug_id

  const maskText = (s) => {
    let out = s

    if (settings.mask_secrets) {
      out = out.replace(
        /(password|passwd|secret|token|api[_-]?key)\s*[=:]\s*\S+/gi,
        "$1=***"
      )
    }

    if (settings.mask_emails) {
      out = out.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, "***@***")
    }

    return out
  }

  const reportForAI = () => ({
    title: data.title,
    description: data.description,
    triage: t,
    log_analysis: log,
    root_cause: rc,
    duplicate_detection: dup
      ? {
          is_duplicate: dup.is_duplicate,
          similar_bug_id: dup.similar_bug_id,
          similarity: dup.similarity,
          reasoning: dup.reasoning,
        }
      : null,
    remediation: fix
      ? {
          recommended_fix: fix.recommended_fix,
          alternative_fixes: fix.alternative_fixes,
          investigation_steps: fix.investigation_steps,
          reasoning: fix.reasoning,
        }
      : null,
  })

  const callAI = async (path, body) => {
    const res = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    })

    const d = await res.json().catch(() => ({}))

    if (!res.ok) {
      throw new Error(
        typeof d.detail === "string"
          ? d.detail
          : res.status === 404
            ? "The assistant is not set up on the backend yet."
            : "Request failed. Please try again."
      )
    }

    return d
  }

  const ask = async () => {
    const q = question.trim()
    if (!q || processing || failed) return

    setAsking(true)
    setQuestion("")

    try {
      const d = await callAI("/ai/chat", {
        question: maskText(q),
        report: reportForAI(),
      })

      setChat((c) => [...c, { q, a: d.answer }])
    } catch (e) {
      setChat((c) => [...c, { q, a: e.message, error: true }])
    } finally {
      setAsking(false)
    }
  }

  const generate = async () => {
    if (!src.trim()) {
      setGenMsg({ kind: "error", text: "Paste the code first." })
      return
    }

    setGenBusy(true)
    setGenMsg(null)

    try {
      const d = await callAI("/ai/code-change", {
        source_code: maskText(src),
        report: reportForAI(),
      })

      setGen(d)
      setAfter(null)

      if (!d.code_before) {
        setGenMsg({
          kind: "error",
          text: d.explanation || "No code change could be suggested for this code.",
        })
      } else if (d.before_matches_source === false) {
        setGenMsg({
          kind: "error",
          text: "The before code does not exactly match what you pasted. Check it before using the change.",
        })
      }
    } catch (e) {
      setGenMsg({ kind: "error", text: e.message })
    } finally {
      setGenBusy(false)
    }
  }

  const chooseWorked = (v) => {
    update({ worked: v })

    if (v === "Yes") {
      setKb((k) => ({
        ...k,
        root_cause: k.root_cause || rc?.root_cause || "",
        fix: k.fix || fix?.recommended_fix || "",
      }))
    }
  }

  const submitKb = async () => {
    if (!kb.resolution.trim() || !kb.root_cause.trim() || !kb.fix.trim()) {
      setKbMsg({ kind: "error", text: "Please fill in all three fields." })
      return
    }

    setKbBusy(true)
    setKbMsg(null)

    try {
      const res = await fetch(`${API_URL}/bugs/${bugId}/knowledge-base`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          resolution: kb.resolution.trim(),
          root_cause: kb.root_cause.trim(),
          fix: kb.fix.trim(),
          confirmed_resolved: true,
        }),
      })

      const d = await res.json().catch(() => ({}))

      if (!res.ok) {
        throw new Error(
          typeof d.detail === "string"
            ? d.detail
            : "Unable to add this bug to the knowledge base."
        )
      }

      if (d.status === "duplicate_review") {
        setKbMsg({
          kind: "ok",
          text: "A similar bug already exists, so this record needs a manual duplicate review.",
        })
      } else {
        setKbMsg({ kind: "ok", text: "Added to the knowledge base." })
        update({ status: "In knowledge base", added: true })
      }
    } catch (e) {
      setKbMsg({ kind: "error", text: e.message })
    } finally {
      setKbBusy(false)
    }
  }

  const copyIssue = async () => {
    try {
      await navigator.clipboard.writeText(issueMarkdown(data))
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
      // Clipboard may be unavailable.
    }
  }

  const exportJson = () => {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(data, null, 2)], { type: "application/json" })
    )

    const a = document.createElement("a")
    a.href = url
    a.download = `report-${bugId ?? "new"}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <>
      <div className="page-head">
        <span className="crumb">
          <Link to="/">Dashboard</Link> / {bugId ? `#${bugId}` : "Report"}
        </span>

        <div className="row">
          <button className="btn alt" onClick={exportJson}>Export</button>
          <button className="btn" onClick={copyIssue}>
            {copied ? "Copied to clipboard" : "Create GitHub issue"}
          </button>
        </div>
      </div>

      {processing && (
        <Card>
          <div className="row">
            <span>⏳</span>
            <div>
              <h2>Diagnosis in progress</h2>
              <p className="note">
                AI agents are analysing your bug. This report will update automatically
                when the diagnosis is complete.
              </p>
            </div>
          </div>
        </Card>
      )}

      {failed && (
        <Card>
          <div className="error">
            <b>Diagnosis failed</b>
            <p>{data.analysis_error || "Something went wrong during diagnosis."}</p>
            <Link className="btn alt" to="/submit-bug">Submit another bug</Link>
          </div>
        </Card>
      )}

      <div className="hero">
        <div>
          <div className="row">
            {t?.severity && <Tag kind={sevKind(t.severity)}>Severity: {t.severity}</Tag>}
            {t?.priority && <Tag>{t.priority}</Tag>}
            {t?.component && <Tag>{t.component}</Tag>}
            {dup?.is_duplicate && <Tag kind="kb">Likely duplicate</Tag>}
          </div>

          <h1>{data.title || "Untitled bug"}</h1>

          <p>
            {processing
              ? "Diagnosis is running. Results will appear here automatically."
              : weak(rc)
                ? "Not enough evidence for a reliable root cause."
                : rc.root_cause}
          </p>
        </div>

        <div className="rings">
          <Ring value={rc?.confidence} label="Root cause" />
          <Ring value={dup?.similarity} label="Duplicate match" />
          <Ring value={fix?.confidence} label="Fix" />
        </div>
      </div>

      <div className="row">
        {[
          ["Triage", t],
          ["Log analysis", log],
          ["Root cause", rc],
          ["Duplicates", dup],
          ["Remediation", fix],
        ].map(([n, r]) => (
          <div className={`step ${r ? "" : "none"}`} key={n}>
            <b>{n}</b>
            <span>{r ? "Done" : processing ? "Waiting…" : "No output"}</span>
          </div>
        ))}
      </div>

      <p className="legend">
        <Tag kind="ai">Agent conclusion</Tag>{" "}
        <Tag kind="kb">From knowledge base</Tag>{" "}
        <Tag kind="ok">Recommendation</Tag>
      </p>

      <div className="row top">
        <div className="col grow2">
          <Card>
            <div className="card-head" style={{ justifyContent: "flex-start" }}>
              <h2>Suggested fix</h2>
              {!weak(fix) && <Tag kind="ok">{pct(fix.confidence)}% confidence</Tag>}
              {saved.decision && (
                <Tag kind={saved.decision === "Rejected" ? "hi" : "ok"}>
                  {saved.decision}
                </Tag>
              )}
            </div>

            {processing ? (
              <p className="note">Waiting for the Remediation Agent…</p>
            ) : weak(fix) ? (
              <Tag>Insufficient evidence</Tag>
            ) : (
              <>
                <p>{fix.recommended_fix}</p>

                {(before || afterCode) ? (
                  <>
                    <b>Before</b>
                    <pre className="code del">{before || "—"}</pre>

                    <b>After</b>
                    {editing ? (
                      <textarea
                        className="in mono"
                        rows={6}
                        value={afterCode || ""}
                        onChange={(e) => setAfter(e.target.value)}
                      />
                    ) : (
                      <pre className="code add">{afterCode || "—"}</pre>
                    )}

                    <div className="row">
                      <button className="btn" onClick={() => update({ decision: "Accepted" })}>
                        Accept
                      </button>

                      <button className="btn alt" onClick={() => setEditing(!editing)}>
                        {editing ? "Done" : "Edit"}
                      </button>

                      <button className="btn alt" onClick={() => update({ decision: "Rejected" })}>
                        Reject
                      </button>

                      {gen && (
                        <button
                          className="btn alt"
                          onClick={() => {
                            setGen(null)
                            setAfter(null)
                            setGenMsg(null)
                          }}
                        >
                          Start over
                        </button>
                      )}
                    </div>

                    {gen?.explanation && <p className="note">{gen.explanation}</p>}
                  </>
                ) : (
                  <>
                    <b>Before and after code</b>
                    <p className="note">
                      Paste the code around{" "}
                      {log?.file_name
                        ? `${log.file_name}:${log.line_number ?? "?"}`
                        : "the failure point"}{" "}
                      to get a suggested change.
                    </p>

                    <textarea
                      className="in mono"
                      rows={6}
                      value={src}
                      onChange={(e) => setSrc(e.target.value)}
                      placeholder="Paste the failing method or file here"
                    />

                    <div className="row">
                      <button className="btn" disabled={genBusy} onClick={generate}>
                        {genBusy ? "Generating…" : "Generate before and after"}
                      </button>
                    </div>
                  </>
                )}

                {genMsg && (
                  <div className={genMsg.kind === "ok" ? "okbox" : "error"}>
                    {genMsg.text}
                  </div>
                )}

                <p className="note">Suggestion only. Test it before merging.</p>

                {fix.alternative_fixes?.length > 0 && (
                  <details>
                    <summary>Other options ({fix.alternative_fixes.length})</summary>
                    <ul className="bullets">
                      {fix.alternative_fixes.map((x, i) => <li key={i}>{text(x)}</li>)}
                    </ul>
                  </details>
                )}

                {fix.investigation_steps?.length > 0 && (
                  <details>
                    <summary>Steps to check ({fix.investigation_steps.length})</summary>
                    <ul className="bullets">
                      {fix.investigation_steps.map((x, i) => <li key={i}>{text(x)}</li>)}
                    </ul>
                  </details>
                )}
              </>
            )}
          </Card>

          <Card title="Root cause">
            {processing ? (
              <p className="note">Waiting for Root Cause Agent…</p>
            ) : weak(rc) ? (
              <Tag>Insufficient evidence</Tag>
            ) : (
              <>
                <div><Tag kind="ai">Agent reasoning</Tag></div>
                <p>{rc.reasoning || rc.root_cause}</p>
              </>
            )}

            {rc?.supporting_evidence?.length > 0 && (
              <>
                <div><Tag kind="kb">Evidence</Tag></div>
                {rc.supporting_evidence.map((x, i) => (
                  <details key={i}>
                    <summary>
                      {text(x).slice(0, 70)}
                      {text(x).length > 70 ? "…" : ""}
                    </summary>
                    <p>{text(x)}</p>
                  </details>
                ))}
              </>
            )}
          </Card>

          <Card title="Duplicate matches">
            {processing ? (
              <p className="note">Checking historical bug reports…</p>
            ) : dup?.similar_bug_id ? (
              <div>
                <div className="line">
                  <span>
                    #{dup.similar_bug_id} · {dup.is_duplicate ? "Duplicate" : "Not a duplicate"}
                  </span>
                  <b>{pct(dup.similarity) ?? "—"}%</b>
                </div>

                <div className="track">
                  <div
                    className="bar"
                    style={{ width: `${pct(dup.similarity) ?? 0}%` }}
                  />
                </div>
              </div>
            ) : (
              <p>No similar bug found.</p>
            )}

            {dup?.reasoning && <p>{dup.reasoning}</p>}
          </Card>
        </div>

        <div className="col grow1">
          <Card title="Triage">
            {processing ? (
              <p className="note">Waiting for Triage Agent…</p>
            ) : (
              <>
                <div><Conf r={t} /></div>
                <p>{t?.reasoning}</p>
              </>
            )}
          </Card>

          <Card title="Log analysis">
            {processing ? (
              <p className="note">Waiting for Log Analysis Agent…</p>
            ) : (
              <>
                <div><Conf r={log} /></div>
                <Line label="Exception" value={log?.exception_type} />
                <Line label="Message" value={log?.error_message} />
                <Line
                  label="Failure point"
                  value={log?.file_name ? `${log.file_name}:${log.line_number ?? "?"}` : null}
                />
                {log?.code_path && (
                  <>
                    <b>Code path</b>
                    <pre>{log.code_path}</pre>
                  </>
                )}
              </>
            )}
          </Card>

          <Card title="Original submission">
            <details>
              <summary>Show description and log</summary>
              {original ? <pre>{original}</pre> : <p>Not available for this report.</p>}
            </details>
          </Card>

          <Card title="Did the fix work?">
            {processing ? (
              <p className="note">Available after diagnosis is complete.</p>
            ) : (
              <>
                <div className="row">
                  {["Yes", "No"].map((v) => (
                    <button
                      key={v}
                      className={`btn ${saved.worked === v ? "" : "alt"}`}
                      onClick={() => chooseWorked(v)}
                    >
                      {v}
                    </button>
                  ))}
                </div>

                {!saved.worked && (
                  <p className="note">
                    If it worked, you can add it to the knowledge base.
                  </p>
                )}

                {saved.worked === "No" && (
                  <p className="note">
                    Thanks. Try the other options or the steps to check above.
                  </p>
                )}

                {saved.added && (
                  <div><Tag kind="ok">In the knowledge base</Tag></div>
                )}

                {saved.worked === "Yes" && !saved.added && (
                  bugId ? (
                    <>
                      <p className="note">
                        Add this fix to the knowledge base so future bugs can use it.
                      </p>

                      <label>
                        How was it resolved?
                        <textarea
                          className="in"
                          rows={3}
                          value={kb.resolution}
                          onChange={(e) => setKb({ ...kb, resolution: e.target.value })}
                        />
                      </label>

                      <label>
                        Root cause
                        <textarea
                          className="in"
                          rows={3}
                          value={kb.root_cause}
                          onChange={(e) => setKb({ ...kb, root_cause: e.target.value })}
                        />
                      </label>

                      <label>
                        Fix applied
                        <textarea
                          className="in"
                          rows={3}
                          value={kb.fix}
                          onChange={(e) => setKb({ ...kb, fix: e.target.value })}
                        />
                      </label>

                      <button className="btn" disabled={kbBusy} onClick={submitKb}>
                        {kbBusy ? "Adding…" : "Add to knowledge base"}
                      </button>
                    </>
                  ) : (
                    <p className="note">
                      Open this bug from History to add it to the knowledge base.
                    </p>
                  )
                )}

                {kbMsg && (
                  <div className={kbMsg.kind === "ok" ? "okbox" : "error"}>
                    {kbMsg.text}
                  </div>
                )}
              </>
            )}
          </Card>

          <Card title="Status and owner">
            {STATUSES.map((s) => (
              <button
                key={s}
                className={`opt ${saved.status === s ? "on" : ""}`}
                onClick={() => update({ status: s })}
              >
                {s}
              </button>
            ))}

            <label>
              Assigned to
              <input
                className="in"
                value={saved.owner}
                onChange={(e) => update({ owner: e.target.value })}
                placeholder="Name of the developer"
              />
            </label>

            <p className="note">Saved in this browser only.</p>
          </Card>

          <Card title="Ask about this bug">
            {processing ? (
              <p className="note">AI Chat will be available after diagnosis completes.</p>
            ) : (
              <>
                {chat.map((m, i) => (
                  <div className="chat" key={i}>
                    <b>{m.q}</b>
                    <p className={m.error ? "chat-err" : ""}>{m.a}</p>
                  </div>
                ))}

                <div className="row">
                  <input
                    className="in"
                    style={{ flex: "1 1 200px", width: "auto" }}
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && ask()}
                    placeholder="Why this root cause? Explain the fix simply."
                  />

                  <button
                    className="btn"
                    disabled={asking || !question.trim()}
                    onClick={ask}
                  >
                    {asking ? "Asking…" : "Ask"}
                  </button>
                </div>

                <p className="note">Answers use only this report.</p>
              </>
            )}
          </Card>
        </div>
      </div>
    </>
  )
}
