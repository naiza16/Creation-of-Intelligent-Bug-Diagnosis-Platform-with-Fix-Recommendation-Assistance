import { useEffect, useState } from "react"
import { API_URL } from "../api"
import { Card, PageHead, Stat } from "../components/ui"
import { initials, usePrefs } from "../prefs"

const ZONES = ["UTC", "Asia/Kolkata", "Asia/Singapore", "Asia/Tokyo", "Europe/London", "Europe/Berlin", "America/New_York", "America/Chicago", "America/Los_Angeles", "Australia/Sydney"]
const PAGES = [["/", "Dashboard"], ["/submit-bug", "New bug"], ["/bug-history", "History"], ["/analytics", "Patterns"]]
const ROLES = ["Developer", "QA engineer", "Team lead", "Manager", "Student"]

export default function Profile() {
  const { profile, status, reload, saveProfile } = usePrefs()
  const [draft, setDraft] = useState(profile)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)
  const [activity, setActivity] = useState(null)

  useEffect(() => setDraft(profile), [profile])
  useEffect(() => {
    Promise.all([fetch(`${API_URL}/bugs/stats`).then((r) => r.json()), fetch(`${API_URL}/bugs/history`).then((r) => r.json())])
      .then(([s, h]) => {
        const latest = [...(h.bugs || [])].sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0]
        setActivity({ ...s, last: latest?.created_at })
      })
      .catch(() => setActivity(null))
  }, [])

  const dirty = JSON.stringify(draft) !== JSON.stringify(profile)
  const set = (k, v) => { setDraft({ ...draft, [k]: v }); setMsg(null) }
  const zones = ZONES.includes(draft.timezone) ? ZONES : [draft.timezone, ...ZONES]

  const save = async () => {
    if (draft.email.trim() && !/^\S+@\S+\.\S+$/.test(draft.email.trim())) {
      setMsg({ kind: "error", text: "Enter a valid email address." })
      return
    }
    setBusy(true)
    try { await saveProfile(draft); setMsg({ kind: "ok", text: "Profile saved." }) }
    catch (e) { setMsg({ kind: "error", text: e.message }) }
    finally { setBusy(false) }
  }

  return (
    <>
      <PageHead title="Profile" sub="Your details and how the app opens for you.">
        <button className="btn alt" disabled={!dirty || busy} onClick={() => { setDraft(profile); setMsg(null) }}>Discard</button>
        <button className="btn" disabled={!dirty || busy || status !== "ready"} onClick={save}>{busy ? "Saving…" : "Save changes"}</button>
      </PageHead>

      {status === "offline" && <div className="error">Cannot reach the backend, so your profile cannot be loaded or saved. <button className="btn alt" onClick={reload}>Retry</button></div>}
      {msg && <div className={msg.kind === "ok" ? "okbox" : "error"}>{msg.text}</div>}

      <div className="row">
        <Stat label="Bugs reported" value={activity?.total_bugs ?? "—"} note="In the database" />
        <Stat label="Analysed" value={activity?.analyzed_bugs ?? "—"} note="Diagnosis complete" />
        <Stat label="Critical" value={activity?.critical_bugs ?? "—"} note="Need attention" />
        <Stat label="Last report" value={activity?.last ? new Date(activity.last).toLocaleDateString() : "—"} note="Most recent submission" />
      </div>

      <div className="row top">
        <Card title="Personal details" className="grow2">
          <div className="row"><span className="av">{initials(draft.full_name)}</span><div><h2>{draft.full_name || "Your name"}</h2><p>{draft.role}{draft.team ? ` · ${draft.team}` : ""}</p></div></div>
          <div className="row">
            <label className="grow1">Full name<input className="in" maxLength={80} value={draft.full_name} onChange={(e) => set("full_name", e.target.value)} /></label>
            <label className="grow1">Email<input className="in" type="email" maxLength={120} value={draft.email} onChange={(e) => set("email", e.target.value)} /></label>
          </div>
          <div className="row">
            <label className="grow1">Role
              <select className="in" value={draft.role} onChange={(e) => set("role", e.target.value)}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select>
            </label>
            <label className="grow1">Team or project<input className="in" maxLength={80} value={draft.team} onChange={(e) => set("team", e.target.value)} /></label>
          </div>
        </Card>
        <Card title="Preferences" className="grow1">
          <label>Time zone
            <select className="in" value={draft.timezone} onChange={(e) => set("timezone", e.target.value)}>{zones.map((z) => <option key={z}>{z}</option>)}</select>
          </label>
          <button className="btn alt" onClick={() => set("timezone", Intl.DateTimeFormat().resolvedOptions().timeZone)}>Use my browser time zone</button>
          <label>Open this page when I start
            <select className="in" value={draft.start_page} onChange={(e) => set("start_page", e.target.value)}>{PAGES.map(([p, n]) => <option key={p} value={p}>{n}</option>)}</select>
          </label>
        </Card>
      </div>
    </>
  )
}