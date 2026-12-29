import { useEffect, useState } from "react"
import { API_URL } from "../api"
import { Card, PageHead, Tag } from "../components/ui"
import { usePrefs } from "../prefs"

const DRAFT = "bugsense-draft"
const DURATION = "bugsense-last-duration"
const EMPTY = { title: "", component: "", version: "", description: "", stack_trace: "" }
const COMPONENTS = ["Project storage", "Billing", "Authentication", "Reports", "User interface", "Search"]
const CODE_FILE = /\.(java|py|js|jsx|ts|tsx|c|cpp|h|cs|go|rb|php|rs|kt|swift|sql|xml|json|yml|yaml|html|css)$/i

const readDraft = () => {
  try { return { ...EMPTY, ...JSON.parse(localStorage.getItem(DRAFT) || "{}") } } catch { return EMPTY }
}

const readDuration = () => {
  try { return localStorage.getItem(DURATION) } catch { return null }
}

const mask = (s, secrets, emails) => {
  let out = s
  if (secrets) out = out.replace(/(password|passwd|secret|token|api[_-]?key)(["']?\s*[=:]\s*)("[^"]*"|'[^']*'|[^\s,;]+)/gi, "$1$2***")
  if (emails) out = out.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, "***@***")
  return out
}

// Squared L2 distance on normalised vectors (Chroma default): 0 = identical
const toPercent = (distance) => Math.round(Math.max(0, Math.min(1, 1 - Number(distance) / 2)) * 100)

// Keep only the code around the line named in the stack trace
const around = (name, text, trace) => {
  const lines = text.split(/\r?\n/)
  const safe = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
  const hit = trace.match(new RegExp(`(?<![\\w-])${safe}(?::|", line )(\\d+)`))
  const line = hit ? Number(hit[1]) : 0
  const start = line ? Math.max(0, line - 16) : 0
  const end = line ? line + 15 : 60
  const body = lines.slice(start, end).map((l, i) => `${start + i + 1}: ${l}`).join("\n")
  return `File: ${name}${line ? ` (failing line ${line})` : ""}\n${body}`
}

const css = `
.nb { display: flex; flex-direction: column; gap: 20px; }
.nb .nb-cols { display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start; }
.nb label.nb-field { display: flex; flex-direction: column; gap: 6px; font-weight: 600; }
.nb .nb-pair { display: flex; flex-wrap: wrap; gap: 16px; }
.nb .nb-pair > label { flex: 1 1 220px; }
.nb label.nb-drop { display: flex; align-items: center; justify-content: center; text-align: center; min-height: 42px; padding: 10px; border: 2px dashed #9aa9bd; border-radius: 10px; background: #f7f9fc; color: #44546b; cursor: pointer; font-weight: 400; }
.nb label.nb-drop:focus-within { outline: 2px solid #2f6bff; }
.nb label.nb-drop input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.nb .card > .tag, .nb .nb-banner { align-self: stretch; }
.nb .nb-banner { background: #fdf0cc; color: #8a5a00; border-radius: 6px; padding: 4px 10px; font-size: 12px; font-weight: 600; }
.nb .nb-score { background: #fdf0cc; color: #8a5a00; border-radius: 999px; padding: 2px 10px; font-size: 12px; font-weight: 600; white-space: nowrap; }
.nb .nb-link { background: none; border: 0; padding: 0; color: #2f6bff; font: inherit; cursor: pointer; }
.nb .nb-ring { align-self: center; width: 56px; height: 56px; border-radius: 50%; display: grid; place-items: center; }
.nb .nb-ring span { width: 42px; height: 42px; border-radius: 50%; background: #14284a; color: #fff; display: grid; place-items: center; font-size: 12px; font-weight: 600; }
.nb .nb-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; border-top: 1px solid #e8edf3; padding-top: 10px; }
.nb .nb-meter { border-top: 1px solid #e8edf3; padding-top: 10px; }
.nb .nb-actions { display: flex; gap: 12px; flex-wrap: wrap; }
`

function Meter({ label, percent }) {
  return (
    <div className="nb-meter">
      <div style={{ display: "flex", justifyContent: "space-between" }}>
        <span>{label}</span>
        <span>{percent === 100 ? "Good" : percent > 0 ? "Keep typing" : "Missing"}</span>
      </div>
      <div className="track"><div className="bar" style={{ width: `${percent}%` }} /></div>
    </div>
  )
}

function Drop({ text, accept, onFile }) {
  const take = (files) => files?.[0] && onFile(files[0])
  return (
    <label className="nb-drop" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); take(e.dataTransfer.files) }}>
      {text}
      <input type="file" accept={accept} onChange={(e) => { take(e.target.files); e.target.value = "" }} />
    </label>
  )
}

export default function SubmitBug({ onAnalysisComplete }) {
  const [form, setForm] = useState(readDraft)
  const [shot, setShot] = useState({ name: "", text: "", busy: false })
  const [source, setSource] = useState(null)
  const [link, setLink] = useState("")
  const [similar, setSimilar] = useState([])
  const [searchState, setSearchState] = useState("idle")
  const [open, setOpen] = useState("")
  const [saved, setSaved] = useState(false)
  const [loading, setLoading] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [error, setError] = useState("")
  const { settings } = usePrefs()

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value })
  const hide = (s) => mask(s, settings.mask_secrets, settings.mask_emails)

  const save = () => {
    try {
      localStorage.setItem(DRAFT, JSON.stringify(form))
      setSaved(Boolean(form.title || form.description || form.stack_trace))
    } catch { setSaved(false) }
  }

  // auto-save the draft in this browser
  useEffect(save, [form])

  useEffect(() => {
    if (!loading) return
    setSeconds(0)
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000)
    return () => clearInterval(timer)
  }, [loading])

  // live search for similar bugs while typing or after pasting a trace
  const query = hide(`${form.title} ${form.description} ${form.stack_trace.split("\n")[0]}`.trim()).slice(0, 900)
  useEffect(() => {
    if (query.length < 15) { setSimilar([]); setSearchState("idle"); return }
    const controller = new AbortController()
    const timer = setTimeout(async () => {
      setSearchState("searching")
      try {
        const res = await fetch(`${API_URL}/bugs/knowledge-base/search?q=${encodeURIComponent(query)}`, { signal: controller.signal })
        if (!res.ok) throw new Error()
        const data = await res.json()
        setSimilar((data.results || []).slice(0, 3))
        setSearchState("done")
      } catch (err) {
        if (err.name === "AbortError") return
        setSimilar([])
        setSearchState("failed")
      }
    }, 600)
    return () => { controller.abort(); clearTimeout(timer) }
  }, [query])

  const readLog = async (file) => {
    if (!/\.(log|txt|json)$/i.test(file.name)) return setError("Only .log, .txt and .json files are supported.")
    if (file.size > 1_000_000) return setError("The log file must be smaller than 1 MB.")
    const content = await file.text()
    setError("")
    setForm((f) => ({ ...f, stack_trace: content }))
  }

  const readShot = async (file) => {
    if (!file.type.startsWith("image/")) return setError("The screenshot must be an image file.")
    setError("")
    setShot({ name: file.name, text: "", busy: true })
    try {
      const { recognize } = await import("tesseract.js")
      const { data } = await recognize(file, "eng")
      setShot({ name: file.name, text: data.text.trim().slice(0, 3000), busy: false })
    } catch {
      setShot({ name: "", text: "", busy: false })
      setError("Could not read the screenshot. Check your internet connection and try again.")
    }
  }

  const readSource = async (file) => {
    setError("")
    if (file.size > 5_000_000) return setError("The source file or zip must be smaller than 5 MB.")
    try {
      let name = file.name
      let text
      if (/\.zip$/i.test(name)) {
        const { default: JSZip } = await import("jszip")
        const zip = await JSZip.loadAsync(file)
        const files = Object.values(zip.files).filter((f) => !f.dir && CODE_FILE.test(f.name))
        const match = files.find((f) => form.stack_trace.includes(f.name.split("/").pop()))
        if (!match) return setError("No file in the zip is named in your stack trace. Paste the trace first, or drop the failing file.")
        name = match.name.split("/").pop()
        text = await match.async("string")
      } else {
        if (!CODE_FILE.test(name)) return setError("Drop a source code file or a zip.")
        text = await file.text()
      }
      setSource({ name, text })
    } catch {
      setError("Could not read that file.")
    }
  }

  const readLink = async () => {
    setError("")
    const m = link.trim().match(/^https:\/\/github\.com\/([^/]+)\/([^/]+)\/blob\/([^?#]+)/)
    if (!m) return setError("Paste a link to one file, like https://github.com/user/repo/blob/main/App.java")
    try {
      const res = await fetch(`https://raw.githubusercontent.com/${m[1]}/${m[2]}/${m[3]}`)
      if (!res.ok) throw new Error()
      setSource({ name: decodeURIComponent(m[3].split("/").pop()), text: await res.text() })
      setLink("")
    } catch {
      setError("Could not open that file. Only public repositories work.")
    }
  }

  const hasDescription = form.description.trim().length >= 10
  const hasTrace = form.stack_trace.trim().length > 0
  const quality = (hasDescription ? 50 : 0) + (hasTrace ? 50 : 0)
  const duplicates = similar.filter((b) => toPercent(b.distance) >= 70).length
  const lastDuration = readDuration()

  const submit = async (e) => {
    e.preventDefault()
    setError("")
    setLoading(true)
    const started = Date.now()
    const extra = [form.component && `Component: ${form.component}`, form.version && `Version: ${form.version}`].filter(Boolean)
    const logs = [
      shot.text && `Text from screenshot:\n${shot.text}`,
      source && around(source.name, source.text, form.stack_trace),
    ].filter(Boolean).join("\n\n")
    const body = {
      title: hide(form.title),
      description: hide([form.description, ...extra].join("\n\n")),
      stack_trace: hide(form.stack_trace),
      logs: hide(logs),
      environment: settings.default_environment || "Production",
    }
    try {
      const res = await fetch(`${API_URL}/bugs/async`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      const data = await res.json()
      if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Please check the title and description.")
      try {
        localStorage.removeItem(DRAFT)
        localStorage.setItem(DURATION, String(Math.max(1, Math.round((Date.now() - started) / 1000))))
      } catch { /* ignore */ }
      onAnalysisComplete(data, { title: body.title, description: body.description, stack_trace: body.stack_trace, logs: body.logs, analysis_status: "processing" })
    } catch (err) {
      setError(err.message || "Something went wrong while analysing the bug.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={submit} className="nb">
      <style>{css}</style>
      <PageHead title="Report a bug" sub="Add what you have. More detail gives a better diagnosis.">
        {saved && <Tag kind="ok">Auto-saved</Tag>}
      </PageHead>
      {error && <div className="error" role="alert">{error}</div>}

      <div className="nb-cols">
        <div className="col grow2">
          <Card title="1. Describe the problem">
            <label className="nb-field">Title<input className="in" name="title" value={form.title} onChange={change} placeholder="App crashes when saving a project" required minLength={3} maxLength={200} /></label>
            <div className="nb-pair">
              <label className="nb-field">Component
                <select className="in" name="component" value={form.component} onChange={change}>
                  <option value="">Not sure, let the agent decide</option>
                  {COMPONENTS.map((c) => <option key={c}>{c}</option>)}
                </select>
              </label>
              <label className="nb-field">Version<input className="in" name="version" value={form.version} onChange={change} placeholder="4.2.1" /></label>
            </div>
            <label className="nb-field">What happened?<textarea className="in" name="description" rows={3} value={form.description} onChange={change} required minLength={10} /></label>
          </Card>

          <Card title="2. Stack trace or error log">
            <textarea className="in mono" name="stack_trace" rows={5} value={form.stack_trace} onChange={change} aria-label="Stack trace or error log" placeholder="Paste the stack trace or log" />
            <Drop text="Drop a log file (.log, .txt, .json)" accept=".log,.txt,.json" onFile={readLog} />
            <Drop text={shot.busy ? `Reading ${shot.name}…` : shot.name ? `${shot.name}: ${shot.text ? "text read" : "no text found"}` : "Screenshot of the error (text is read automatically)"} accept="image/*" onFile={readShot} />
            {shot.text && <textarea className="in mono" rows={3} value={shot.text} onChange={(e) => setShot({ ...shot, text: e.target.value })} aria-label="Text read from screenshot" />}
            {(settings.mask_secrets || settings.mask_emails) && <Tag kind="ok">{settings.mask_secrets ? "Secrets in logs are hidden automatically" : "Email addresses are hidden automatically"}</Tag>}
          </Card>

          <Card title="3. Source code (optional)">
            <Drop text="Drop the failing file or a zip" onFile={readSource} />
            <div className="nb-pair">
              <input className="in" style={{ flex: 1 }} value={link} onChange={(e) => setLink(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); readLink() } }} placeholder="Or paste a GitHub file link" aria-label="GitHub file link" />
              <button type="button" className="btn alt" onClick={readLink} disabled={!link.trim()}>Attach link</button>
            </div>
            {source && (
              <div className="nb-row">
                <span>{source.name} · {source.text.split("\n").length} lines</span>
                <span><Tag kind="ok">Attached</Tag> <button type="button" className="nb-link" onClick={() => setSource(null)}>Remove</button></span>
              </div>
            )}
            <p>Only the code around the failing line is sent.</p>
          </Card>

          <div className="nb-actions">
            <button className="btn" disabled={loading || shot.busy}>{loading ? `Analysing… ${seconds}s` : "Diagnose bug"}</button>
            <button type="button" className="btn alt" onClick={save}>Save draft</button>
          </div>
        </div>

        <div className="col grow1">
          <Card title="Report quality">
            <div className="nb-ring" style={{ background: `conic-gradient(#2dd4bf ${quality}%, #e8edf4 0)` }}><span>{quality}%</span></div>
            <Meter label="Description" percent={Math.min(100, form.description.trim().length * 10)} />
            <Meter label="Stack trace" percent={hasTrace ? 100 : 0} />
          </Card>

          <Card title="Similar bugs found">
            {duplicates > 0 && <div className="nb-banner">{duplicates} possible duplicate{duplicates > 1 ? "s" : ""}</div>}
            {searchState === "idle" && <p>Matches from the knowledge base appear as you type.</p>}
            {searchState === "searching" && <p>Searching…</p>}
            {searchState === "failed" && <p>Search is unavailable. Check that the backend is running.</p>}
            {searchState === "done" && similar.length === 0 && <p>No similar bugs found.</p>}
            {similar.map((b) => (
              <div className="nb-row" key={b.bug_id}>
                <span>
                  <button type="button" className="nb-link" aria-expanded={open === b.bug_id} onClick={() => setOpen(open === b.bug_id ? "" : b.bug_id)}>{b.bug_id}</button>{" "}
                  {open === b.bug_id ? String(b.text) : String(b.text).replace(/^Bug ID:\s*\S+\s*Title:\s*/i, "").slice(0, 45)}
                </span>
                <span className="nb-score">{toPercent(b.distance)}%</span>
              </div>
            ))}
          </Card>

          <Card title="What happens next">
            <div className="nb-row"><span>Triage and log analysis</span><Tag kind="ai">together</Tag></div>
            <div className="nb-row"><span>Root cause and duplicates</span></div>
            <div className="nb-row"><span>Fix recommendation</span></div>
            {lastDuration && <p>Last run took {lastDuration} seconds.</p>}
          </Card>
        </div>
      </div>
    </form>
  )
}