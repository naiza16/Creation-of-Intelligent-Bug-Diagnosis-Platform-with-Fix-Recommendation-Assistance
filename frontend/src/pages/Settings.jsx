import { useEffect, useState } from "react"
import { Card, PageHead } from "../components/ui"
import { usePrefs } from "../prefs"

const Toggle = ({ label, hint, checked, onChange }) => (
  <label className="line">
    <span>{label}{hint && <><br /><small>{hint}</small></>}</span>
    <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
  </label>
)

const Num = ({ label, hint, value, min, max, onChange }) => (
  <label>
    {label}
    <input className="in" type="number" min={min} max={max} value={value} onChange={(e) => onChange(Number(e.target.value))} />
    {hint && <small>{hint}</small>}
  </label>
)

export default function Settings() {
  const { settings, status, reload, saveSettings, resetSettings } = usePrefs()
  const [draft, setDraft] = useState(settings)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => setDraft(settings), [settings])
  const dirty = JSON.stringify(draft) !== JSON.stringify(settings)
  const set = (k, v) => { setDraft({ ...draft, [k]: v }); setMsg(null) }

  const save = async () => {
    if (draft.related_threshold >= draft.duplicate_threshold) {
      setMsg({ kind: "error", text: "The related threshold must be lower than the duplicate threshold." })
      return
    }
    setBusy(true)
    try { await saveSettings(draft); setMsg({ kind: "ok", text: "Settings saved." }) }
    catch (e) { setMsg({ kind: "error", text: e.message }) }
    finally { setBusy(false) }
  }
  const reset = async () => {
    if (!window.confirm("Reset all settings to their default values?")) return
    setBusy(true)
    try { await resetSettings(); setMsg({ kind: "ok", text: "Settings reset to defaults." }) }
    catch (e) { setMsg({ kind: "error", text: e.message }) }
    finally { setBusy(false) }
  }

  return (
    <>
      <PageHead title="Settings" sub="Control how bugs are analysed and how the platform behaves.">
        <button className="btn alt" disabled={!dirty || busy} onClick={() => { setDraft(settings); setMsg(null) }}>Discard</button>
        <button className="btn" disabled={!dirty || busy || status !== "ready"} onClick={save}>{busy ? "Saving…" : "Save changes"}</button>
      </PageHead>

      {status === "offline" && <div className="error">Cannot reach the backend, so settings cannot be loaded or saved. <button className="btn alt" onClick={reload}>Retry</button></div>}
      {msg && <div className={msg.kind === "ok" ? "okbox" : "error"}>{msg.text}</div>}

      <div className="row top">
        <Card title="Duplicate detection" className="grow1 min">
          <Num label="Duplicate from (%)" hint="At or above this similarity a bug is a duplicate." min={50} max={100} value={draft.duplicate_threshold} onChange={(v) => set("duplicate_threshold", v)} />
          <Num label="Related from (%)" hint="Between this and the duplicate level a bug is related. Below it, the bug is new." min={30} max={99} value={draft.related_threshold} onChange={(v) => set("related_threshold", v)} />
          <Toggle label="Run duplicate check on every bug" checked={draft.run_duplicate_check} onChange={(v) => set("run_duplicate_check", v)} />
        </Card>
        <Card title="Analysis" className="grow1 min">
          <Num label="Minimum confidence to show a result (%)" hint="Below this the report says Insufficient evidence." min={0} max={100} value={draft.min_confidence} onChange={(v) => set("min_confidence", v)} />
          <Num label="Similar past bugs to retrieve" hint="Higher gives more evidence but is slower." min={1} max={20} value={draft.similar_bugs_to_retrieve} onChange={(v) => set("similar_bugs_to_retrieve", v)} />
          <Toggle label="Suggest fixes" checked={draft.suggest_fixes} onChange={(v) => set("suggest_fixes", v)} />
        </Card>
        <Card title="Privacy" className="grow1 min">
          <Toggle label="Hide passwords and keys" hint="Applied to pasted text before it is sent." checked={draft.mask_secrets} onChange={(v) => set("mask_secrets", v)} />
          <Toggle label="Hide email addresses" checked={draft.mask_emails} onChange={(v) => set("mask_emails", v)} />
        </Card>
      </div>

      <div className="row top">
        <Card title="Knowledge base growth" className="grow1 min">
          <Toggle label="Require approval before adding a fix" checked={draft.require_approval} onChange={(v) => set("require_approval", v)} />
          <Toggle label="Block duplicate records" checked={draft.block_duplicates} onChange={(v) => set("block_duplicates", v)} />
          <Toggle label="Require a confirmed fix" checked={draft.require_confirmed_fix} onChange={(v) => set("require_confirmed_fix", v)} />
        </Card>
        <Card title="Defaults" className="grow1 min">
          <label>Environment for new bugs
            <select className="in" value={draft.default_environment} onChange={(e) => set("default_environment", e.target.value)}>
              {["Production", "Staging", "Development"].map((x) => <option key={x}>{x}</option>)}
            </select>
          </label>
          <label>Time range on the Patterns page
            <select className="in" value={draft.default_months} onChange={(e) => set("default_months", Number(e.target.value))}>
              {[3, 6, 12, 24, 60].map((m) => <option key={m} value={m}>Last {m} months</option>)}
            </select>
          </label>
        </Card>
        <Card title="Notifications" className="grow1 min">
          <Toggle label="Alert on a new critical bug" checked={draft.alert_critical} onChange={(v) => set("alert_critical", v)} />
          <Toggle label="Alert when a fix is ready" checked={draft.alert_fix_ready} onChange={(v) => set("alert_fix_ready", v)} />
          <Toggle label="Weekly summary" checked={draft.weekly_summary} onChange={(v) => set("weekly_summary", v)} />
          <small>These choices are saved. Sending messages needs an email service on your backend.</small>
        </Card>
      </div>

      <Card title="Reset">
        <p>Return every setting to its original value.</p>
        <div className="row"><button className="btn alt" disabled={busy || status !== "ready"} onClick={reset}>Reset to defaults</button></div>
      </Card>
    </>
  )
}