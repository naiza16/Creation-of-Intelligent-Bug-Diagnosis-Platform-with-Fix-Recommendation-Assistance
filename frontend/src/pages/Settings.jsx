import { useState } from "react"
import { Card, PageHead } from "../components/ui"

const groups = {
  Privacy: ["Hide passwords and keys in logs", "Hide email addresses"],
  "Knowledge base growth": ["Require approval before adding fixes", "Block duplicates", "Require a confirmed fix"],
  Notifications: ["Weekly summary email", "Alert on new critical bug"],
}

export default function Settings() {
  const [on, setOn] = useState({})
  const get = (k) => on[k] ?? true
  return (
    <>
      <PageHead title="Settings" sub="Control how the platform works. These settings are not saved yet.">
        <button className="btn">Save</button>
      </PageHead>
      <div className="row top">
        <Card title="Similarity thresholds" className="grow1 min">
          <label>Duplicate from (%)<input className="in" type="number" defaultValue={85} /></label>
          <label>Related from (%)<input className="in" type="number" defaultValue={65} /></label>
        </Card>
        {Object.entries(groups).map(([name, items]) => (
          <Card key={name} title={name} className="grow1 min">
            {items.map((i) => (
              <label className="line" key={i}><span>{i}</span>
                <input type="checkbox" checked={get(i)} onChange={(e) => setOn({ ...on, [i]: e.target.checked })} />
              </label>
            ))}
          </Card>
        ))}
      </div>
    </>
  )
}