import { useEffect, useState } from "react"
import { API_URL } from "../api"
import { Card, Meter, PageHead, Tag } from "../components/ui"
import { usePrefs } from "../prefs"

const mask = (s, secrets, emails) => {
  let out = s
  if (secrets) out = out.replace(/(password|passwd|secret|token|api[_-]?key)\s*[=:]\s*\S+/gi, "$1=***")
  if (emails) out = out.replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, "***@***")
  return out
}

export default function SubmitBug({ onAnalysisComplete }) {
  const [form, setForm] = useState({ title: "", description: "", stack_trace: "", logs: "", environment: "Production" })
  const [file, setFile] = useState(null)
  const [hide, setHide] = useState(true)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const { settings } = usePrefs()

  useEffect(() => {
    setForm((f) => ({ ...f, environment: settings.default_environment }))
    setHide(settings.mask_secrets || settings.mask_emails)
  }, [settings.default_environment, settings.mask_secrets, settings.mask_emails])

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  const score =
    (form.title ? 15 : 0) +
    (form.description.length > 40 ? 35 : form.description ? 15 : 0) +
    (form.stack_trace ? 30 : 0) +
    (form.logs ? 20 : 0)
  const tips = [
    !form.title && "Add a short title",
    form.description.length <= 40 && "Describe what happened in more detail",
    !form.stack_trace && "Paste the stack trace if you have one",
    !form.logs && "Add error logs if you have them",
  ].filter(Boolean)

  const submit = async (e) => {
    e.preventDefault()
    setError("")
    setLoading(true)
    try {
      let res
      if (file) {
        const body = new FormData()
        body.append("file", file)
        res = await fetch(`${API_URL}/bugs/upload`, { method: "POST", body })
      } else {
        const clean = hide ? Object.fromEntries(Object.entries(form).map(([k, v]) => [k, mask(v, settings.mask_secrets, settings.mask_emails)])) : form
        res = await fetch(`${API_URL}/bugs/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(clean) })
      }
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || "Failed to analyse the bug")
      onAnalysisComplete(data, { title: form.title, description: form.description, stack_trace: form.stack_trace, logs: form.logs })
    } catch (err) {
      setError(err.message || "Something went wrong while analysing the bug.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={submit}>
      <PageHead title="Report a bug" sub="Add what you have. More detail gives a better diagnosis." />
      {error && <div className="error">{error}</div>}
      <div className="row top">
        <div className="col grow2">
          <Card title="1. Describe the problem">
            <label>Title<input className="in" name="title" value={form.title} onChange={change} required /></label>
            <label>Environment
              <select className="in" name="environment" value={form.environment} onChange={change}>
                <option>Production</option><option>Staging</option><option>Development</option>
              </select>
            </label>
            <label>What happened?<textarea className="in" name="description" rows={4} value={form.description} onChange={change} required /></label>
          </Card>
          <Card title="2. Stack trace and error log">
            <label>Stack trace<textarea className="in mono" name="stack_trace" rows={5} value={form.stack_trace} onChange={change} /></label>
            <label>Error log<textarea className="in mono" name="logs" rows={4} value={form.logs} onChange={change} /></label>
            <label>Or upload a report or log file<input className="in" type="file" onChange={(e) => setFile(e.target.files[0] || null)} /></label>
            {file && <p>Uploaded files are analysed as they are. The text fields above are ignored.</p>}
            <label className="line"><span>Hide sensitive data before sending (see Settings)</span>
              <input type="checkbox" checked={hide} onChange={(e) => setHide(e.target.checked)} />
            </label>
          </Card>
          <div className="row">
            <button className="btn" disabled={loading}>{loading ? "Analysing…" : "Diagnose bug"}</button>
          </div>
        </div>
        <div className="col grow1">
          <Card title="Report quality">
            <Meter label="Completeness" value={score} />
            {tips.length === 0 ? <Tag kind="ok">Looks complete</Tag> : <ul className="bullets">{tips.map((t) => <li key={t}>{t}</li>)}</ul>}
          </Card>
          <Card title="What happens next">
            <p>Triage and log analysis run together. Root cause, duplicate check and the recommended fix follow. You will see the full report when it is ready.</p>
          </Card>
        </div>
      </div>
    </form>
  )
}