
import { useEffect, useState } from "react"
import { API_URL } from "../api"
import { Card, Meter, PageHead, Stat } from "../components/ui"

export default function Testing() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")

  const loadResults = async () => {
    try {
      setLoading(true)
      setError("")
      const res = await fetch(`${API_URL}/evaluations/results`)
      if (!res.ok) throw new Error("Failed to load evaluation results")
      const json = await res.json()
      setData(json.evaluations)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadResults()
  }, [])

  const report = (name) => data?.[name]?.available ? data[name].report : null
  const triage = report("triage")
  const log = report("log_analysis")
  const root = report("root_cause")
  const duplicate = report("duplicate_detection")
  const remediation = report("remediation")
  const actual = report("actual_remediation")

  return (
    <>
      <PageHead title="Accuracy tests" sub="Evaluation results from backend test reports.">
        <button className="btn alt" onClick={loadResults} disabled={loading}>
          {loading ? "Refreshing..." : "Refresh results"}
        </button>
      </PageHead>

      {error && <p>{error}</p>}

      <div className="row">
        <Stat label="Triage severity" value={triage ? `${triage.severity_accuracy}%` : "N/A"} note={triage ? `${triage.total_cases} test cases` : "No report"} />
        <Stat label="Log analysis" value={log ? `${log.field_accuracy}%` : "N/A"} note={log ? `${log.passed_checks}/${log.total_checks} checks passed` : "No report"} />
        <Stat label="Root cause" value={root ? `${root.accuracy}%` : "N/A"} note={root ? `${root.passed_checks}/${root.total_checks} checks passed` : "No report"} />
        <Stat label="Duplicate detection" value={duplicate ? `${duplicate.accuracy}%` : "N/A"} note={duplicate ? `${duplicate.passed_checks}/${duplicate.total_checks} checks passed` : "No report"} />
      </div>

      <Card title="Evaluation metrics">
        <Meter label="Triage priority" value={triage?.priority_accuracy ?? 0} />
        <Meter label="Triage component" value={triage?.component_accuracy ?? 0} />
        <Meter label="Remediation schema validation" value={remediation?.accuracy ?? 0} />
        <Meter label="Actual AI remediation" value={actual?.evaluation_score ?? 0} />
      </Card>
    </>
  )
}
