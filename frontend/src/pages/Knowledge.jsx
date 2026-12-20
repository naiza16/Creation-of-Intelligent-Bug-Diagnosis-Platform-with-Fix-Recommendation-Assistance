import { Card, Line, PageHead, Stat, Tag } from "../components/ui"

const records = [
  ["HB-1042", "Null workspace on save", "Eclipse"],
  ["HB-0788", "Workspace setup skipped", "Eclipse"],
  ["HB-0531", "Session expires too early", "Apache"],
  ["HB-0217", "Toolbar icons overlap", "Mozilla"],
]
const checks = ["Description and component", "Error information", "Root cause", "Confirmed fix", "Not a duplicate"]

export default function Knowledge() {
  return (
    <>
      <PageHead title="Knowledge base" sub="Past bugs the agents learn from. Sample data: connect this screen to your knowledge base API.">
        <button className="btn alt">Import dataset</button>
      </PageHead>
      <div className="row">
        <Stat label="Defects" value="12,480" note="Mozilla, Apache, Eclipse" />
        <Stat label="Added by the team" value="21" note="This month" />
        <Stat label="Waiting for approval" value="3" note="" />
      </div>
      <div className="row top">
        <Card title="Search past bugs" className="grow2">
          <input className="in" aria-label="Search" placeholder="Search by meaning, for example: crash on first save" />
          {records.map(([id, title, src]) => (
            <div className="line" key={id}><span><b>{id}</b> {title}</span><span><Tag kind="kb">{src}</Tag> <Tag kind="ok">Fixed</Tag></span></div>
          ))}
        </Card>
        <Card title="Approve a new fix" className="grow1">
          {checks.map((c) => <Line key={c} label={c} value="✓" />)}
          <button className="btn">Approve and add</button>
        </Card>
      </div>
    </>
  )
}