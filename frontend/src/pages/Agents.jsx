import { Card, Line, PageHead, Tag } from "../components/ui"

const agents = [
  { key: "triage", name: "Triage Agent", stage: "Stage 1", purpose: "Gives the first assessment of a bug.", receives: "Description and logs", returns: "Severity, priority, component, confidence, reasoning", kb: false },
  { key: "log_analysis", name: "Log Analysis Agent", stage: "Stage 1", purpose: "Reads stack traces and error logs.", receives: "Stack trace or log", returns: "Exception, message, failure point, code path, confidence", kb: false },
  { key: "root_cause", name: "Root Cause Agent", stage: "Stage 2", purpose: "Finds the most likely cause using past bugs.", receives: "Triage and log results", returns: "Root cause, confidence, evidence", kb: true },
  { key: "duplicate_detection", name: "Duplicate Detection Agent", stage: "Stage 2", purpose: "Checks whether the bug was reported before.", receives: "Bug text and embeddings", returns: "Duplicate status, similar bug, similarity", kb: true },
  { key: "remediation", name: "Remediation Agent", stage: "Stage 2", purpose: "Suggests fixes and what to check.", receives: "All earlier results", returns: "Recommended fix, alternatives, steps, confidence", kb: true },
]

export default function Agents({ data }) {
  return (
    <>
      <PageHead title="Agents" sub="Five agents work together. Triage and log analysis run first, then pass their results on." />
      <div className="row top">
        {agents.map((a) => (
          <Card key={a.key} className="grow1 min" title={a.name} tag={<Tag kind="ai">{a.stage}</Tag>}>
            <p>{a.purpose}</p>
            <Line label="Receives" value={a.receives} />
            <Line label="Returns" value={a.returns} />
            <Line label="Uses knowledge base" value={a.kb ? "Yes" : "No"} />
            <Line label="Current report" value={data?.[a.key] ? "Output available" : "No output yet"} />
            {data?.[a.key] && <details><summary>Raw output</summary><pre>{JSON.stringify(data[a.key], null, 2)}</pre></details>}
          </Card>
        ))}
      </div>
    </>
  )
}