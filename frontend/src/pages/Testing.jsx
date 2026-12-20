import { Card, Meter, PageHead, Stat } from "../components/ui"

export default function Testing() {
  return (
    <>
      <PageHead title="Accuracy tests" sub="Sample data: connect this screen to your evaluation results.">
        <button className="btn alt">Run test set</button>
      </PageHead>
      <div className="row">
        <Stat label="Triage severity" value="82%" note="41 of 50 correct" />
        <Stat label="Log analysis" value="94%" note="47 of 50 correct" />
        <Stat label="Root cause" value="74%" note="37 of 50 correct" />
        <Stat label="Duplicate detection" value="88%" note="44 of 50 correct" />
      </div>
      <Card title="Accuracy by input type">
        <Meter label="Description and stack trace" value={91} />
        <Meter label="Description only" value={72} />
        <Meter label="Log only" value={80} />
        <Meter label="Messy or unstructured log" value={63} />
      </Card>
    </>
  )
}