import { pct } from "../api"

export const sevKind = (s = "") =>
  ({ critical: "hi", high: "hi", medium: "kb", low: "ok" })[String(s).toLowerCase()] || ""

export const Tag = ({ kind = "", children }) => <span className={`tag ${kind}`}>{children}</span>

export const PageHead = ({ title, sub, children }) => (
  <header className="page-head">
    <div><h1>{title}</h1>{sub && <p>{sub}</p>}</div>
    <div className="row">{children}</div>
  </header>
)

export const Card = ({ title, tag, className = "", children }) => (
  <section className={`card ${className}`}>
    {(title || tag) && <div className="card-head"><h2>{title}</h2>{tag}</div>}
    {children}
  </section>
)

export const Line = ({ label, value }) => (
  <div className="line"><span>{label}</span><b>{value ?? "—"}</b></div>
)

export const Stat = ({ label, value, note }) => (
  <div className="card stat"><span>{label}</span><strong>{value}</strong><small>{note}</small></div>
)

export const Ring = ({ value, label }) => (
  <div className="rg">
    <div className="ring" style={{ "--p": pct(value) ?? 0 }}><span>{pct(value) == null ? "—" : `${pct(value)}%`}</span></div>
    <small>{label}</small>
  </div>
)

export const Meter = ({ label, value, note }) => {
  const p = Math.min(Math.max(typeof value === "number" ? value : 0, 0), 100)
  return (
    <div>
      <div className="line"><span>{label}</span><b>{note ?? `${p}%`}</b></div>
      <div className="track"><div className="bar" style={{ width: `${p}%` }} /></div>
    </div>
  )
}

export const Bullets = ({ items }) =>
  Array.isArray(items) && items.length > 0 ? (
    <ul className="bullets">
      {items.map((x, i) => <li key={i}>{typeof x === "string" ? x : JSON.stringify(x)}</li>)}
    </ul>
  ) : null