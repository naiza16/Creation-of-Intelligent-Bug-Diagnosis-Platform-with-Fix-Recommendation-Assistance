
import { Card, Line, PageHead, Tag } from "../components/ui"

const agents = [
  { key: "triage", name: "Triage Agent", stage: "Stage 1", purpose: "Classifies bug severity, priority and component.", receives: "Bug description and details", returns: "Severity, priority, component, confidence and reasoning", kb: false, timing: "triage" },
  { key: "log_analysis", name: "Log Analysis Agent", stage: "Stage 1", purpose: "Analyses stack traces and error logs.", receives: "Stack trace or error log", returns: "Exception, message, source location and method", kb: false, timing: "log_analysis" },
  { key: "root_cause", name: "Root Cause Agent", stage: "Stage 2", purpose: "Identifies likely causes using bug evidence and historical records.", receives: "Bug details, log analysis and historical bugs", returns: "Root cause, confidence and evidence", kb: true, timing: "root_cause" },
  { key: "duplicate_detection", name: "Duplicate Detection Agent", stage: "Stage 2", purpose: "Finds similar previously reported bugs.", receives: "Retrieved historical bugs", returns: "Duplicate status and similarity information", kb: true, timing: "duplicate_detection" },
  { key: "remediation", name: "Remediation Agent", stage: "Stage 2", purpose: "Generates structured fixes using the LLM.", receives: "Bug details and previous agent results", returns: "Recommended fix, alternatives and investigation steps", kb: true, timing: "combined_remediation_ai_diagnosis" },
]

export default function Agents({ data }) {
  const errors = data?.errors || []
  const timings = data?.timings || {}

  const getStatus = (key) => {
    if (!data) return "Not Run"
    if (errors.some((e) => e.agent === key || e.stage === key)) return "Failed"
    return data[key] ? "Completed" : "Not Run"
  }

  const duration = (key) =>
    typeof timings[key] === "number" ? `${timings[key].toFixed(2)} sec` : "—"

  return (
    <>
      <PageHead title="Agents" sub="Five agents process bug reports through a coordinated diagnosis workflow." />

      {data && (
        <Card title="Execution overview">
          <Line label="Total execution time" value={duration("total")} />
          <Line label="Historical bugs retrieved" value={data.analysis_metadata?.retrieved_bug_count ?? 0} />
          <Line label="LLM model" value={data.analysis_metadata?.llm_model ?? data.ai_diagnosis?.model ?? "Unavailable"} />
          <Line label="Failed stages" value={errors.length} />
        </Card>
      )}

      <div className="row top">
        {agents.map((a) => {
          const status = getStatus(a.key)
          return (
            <Card key={a.key} className="grow1 min" title={a.name} tag={<Tag kind={status === "Completed" ? "ok" : status === "Failed" ? "hi" : ""}>{status}</Tag>}>
              <p>{a.purpose}</p>
              <Line label="Stage" value={a.stage} />
              <Line label="Receives" value={a.receives} />
              <Line label="Returns" value={a.returns} />
              <Line label="Knowledge base" value={a.kb ? "Yes" : "No"} />
              <Line label="Execution time" value={duration(a.timing)} />
              {data?.[a.key] && (
                <details>
                  <summary>View agent output</summary>
                  <pre>{JSON.stringify(data[a.key], null, 2)}</pre>
                </details>
              )}
            </Card>
          )
        })}
      </div>

      {data?.errors?.length > 0 && (
        <Card title="Execution errors">
          {errors.map((e, i) => (
            <p key={i}>{e.agent || e.stage}: {e.error || e.message}</p>
          ))}
        </Card>
      )}

      {data?.quality_warnings?.length > 0 && (
        <Card title="Quality warnings">
          {data.quality_warnings.map((warning, i) => <p key={i}>{warning}</p>)}
        </Card>
      )}
    </>
  )
}
