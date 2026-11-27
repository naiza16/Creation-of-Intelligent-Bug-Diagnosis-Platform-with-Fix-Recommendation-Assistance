import { useState } from "react"

function SubmitBug() {
  const [formData, setFormData] = useState({
    title: "",
    description: "",
    stack_trace: "",
    logs: "",
    environment: "Production",
  })

  const [selectedFile, setSelectedFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const [analysisResult, setAnalysisResult] = useState(null)

  // ==========================================
  // HANDLE TEXT INPUTS
  // ==========================================

  const handleChange = (event) => {
    const { name, value } = event.target

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }))
  }

  // ==========================================
  // HANDLE FILE SELECTION
  // ==========================================

  const handleFileChange = (event) => {
    const file = event.target.files[0]

    if (file) {
      setSelectedFile(file)
      setError("")
      setAnalysisResult(null)
    } else {
      setSelectedFile(null)
    }
  }

  // ==========================================
  // HANDLE BUG SUBMISSION
  // ==========================================

  const handleSubmit = async (event) => {
    event.preventDefault()

    setError("")
    setAnalysisResult(null)
    setLoading(true)

    try {
      let response

      // ======================================
      // FILE UPLOAD
      // ======================================

      if (selectedFile) {
        const uploadData = new FormData()

        uploadData.append("file", selectedFile)

        response = await fetch(
          "http://127.0.0.1:8000/bugs/upload",
          {
            method: "POST",
            body: uploadData,
          }
        )
      }

      // ======================================
      // NORMAL FORM SUBMISSION
      // ======================================

      else {
        response = await fetch(
          "http://127.0.0.1:8000/bugs/",
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify(formData),
          }
        )
      }

      // ======================================
      // READ RESPONSE
      // ======================================

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail || "Failed to analyze bug"
        )
      }

      console.log("Backend response:", data)

      // Show result on page
      setAnalysisResult(data)

    } catch (err) {
      console.error("API Error:", err)

      setError(
        err.message ||
          "Something went wrong while analyzing the bug."
      )

    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="w-full">

      {/* ========================================== */}
      {/* PAGE HEADER */}
      {/* ========================================== */}

      <div className="mb-8">
        <h2 className="text-3xl font-bold text-white">
          Submit a Bug
        </h2>

        <p className="mt-2 text-slate-400">
          Provide bug details for AI-powered diagnosis.
        </p>
      </div>


      {/* ========================================== */}
      {/* BUG SUBMISSION FORM */}
      {/* ========================================== */}

      <form
        onSubmit={handleSubmit}
        className="max-w-4xl rounded-xl border border-slate-800 bg-slate-900 p-8"
      >

        {/* ====================================== */}
        {/* BUG TITLE */}
        {/* ====================================== */}

        <div className="mb-6">

          <label className="mb-2 block text-sm font-medium text-slate-300">
            Bug Title
          </label>

          <input
            type="text"
            name="title"
            value={formData.title}
            onChange={handleChange}
            required={!selectedFile}
            placeholder="e.g. Login API returning 500 error"
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-500"
          />

        </div>


        {/* ====================================== */}
        {/* DESCRIPTION */}
        {/* ====================================== */}

        <div className="mb-6">

          <label className="mb-2 block text-sm font-medium text-slate-300">
            Description
          </label>

          <textarea
            name="description"
            value={formData.description}
            onChange={handleChange}
            required={!selectedFile}
            rows="5"
            placeholder="Describe what is going wrong..."
            className="w-full resize-none rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-500"
          />

        </div>


        {/* ====================================== */}
        {/* STACK TRACE */}
        {/* ====================================== */}

        <div className="mb-6">

          <label className="mb-2 block text-sm font-medium text-slate-300">
            Stack Trace
          </label>

          <textarea
            name="stack_trace"
            value={formData.stack_trace}
            onChange={handleChange}
            rows="7"
            placeholder="Paste exception or stack trace here..."
            className="w-full resize-none rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 font-mono text-sm text-white outline-none placeholder:text-slate-600 focus:border-cyan-500"
          />

        </div>


        {/* ====================================== */}
        {/* APPLICATION LOGS */}
        {/* ====================================== */}

        <div className="mb-6">

          <label className="mb-2 block text-sm font-medium text-slate-300">
            Application Logs
          </label>

          <textarea
            name="logs"
            value={formData.logs}
            onChange={handleChange}
            rows="7"
            placeholder="Paste application logs here..."
            className="w-full resize-none rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 font-mono text-sm text-white outline-none placeholder:text-slate-600 focus:border-cyan-500"
          />

        </div>


        {/* ====================================== */}
        {/* ENVIRONMENT */}
        {/* ====================================== */}

        <div className="mb-6">

          <label className="mb-2 block text-sm font-medium text-slate-300">
            Environment
          </label>

          <select
            name="environment"
            value={formData.environment}
            onChange={handleChange}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-cyan-500"
          >
            <option value="Production">
              Production
            </option>

            <option value="Staging">
              Staging
            </option>

            <option value="Development">
              Development
            </option>

            <option value="Testing">
              Testing
            </option>
          </select>

        </div>


        {/* ====================================== */}
        {/* FILE UPLOAD */}
        {/* ====================================== */}

        <div className="mb-8">

          <label className="mb-2 block text-sm font-medium text-slate-300">
            Upload Bug Report
          </label>

          <input
            type="file"
            accept=".txt,.log"
            onChange={handleFileChange}
            className="block w-full cursor-pointer rounded-lg border border-slate-700 bg-slate-950 text-sm text-slate-400 file:mr-4 file:border-0 file:bg-cyan-500 file:px-4 file:py-3 file:font-medium file:text-slate-950 hover:file:bg-cyan-400"
          />

          <p className="mt-2 text-xs text-slate-500">
            Supported formats: .txt, .log
          </p>

          {selectedFile && (
            <div className="mt-3 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-4 py-3">

              <p className="text-sm text-cyan-400">
                Selected file:
              </p>

              <p className="mt-1 text-sm font-medium text-white">
                {selectedFile.name}
              </p>

            </div>
          )}

        </div>


        {/* ====================================== */}
        {/* ERROR MESSAGE */}
        {/* ====================================== */}

        {error && (
          <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3">

            <p className="font-medium text-red-400">
              Analysis failed
            </p>

            <p className="mt-1 text-sm text-red-300">
              {error}
            </p>

          </div>
        )}


        {/* ====================================== */}
        {/* SUBMIT BUTTON */}
        {/* ====================================== */}

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-cyan-500 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading
            ? "Analyzing Bug..."
            : "🔍 Analyze Bug"}
        </button>

      </form>


      {/* ========================================== */}
      {/* ANALYSIS RESULT */}
      {/* ========================================== */}

      {analysisResult && (
        <div className="mt-8 max-w-4xl space-y-6">

          {/* ====================================== */}
          {/* SUCCESS HEADER */}
          {/* ====================================== */}

          <div className="rounded-xl border border-cyan-500/30 bg-slate-900 p-6">

            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">

              <div>

                <p className="text-sm font-semibold tracking-widest text-cyan-400">
                  ANALYSIS COMPLETE
                </p>

                <h3 className="mt-2 text-2xl font-bold text-white">
                  Bug Diagnosis Results
                </h3>

                <p className="mt-2 text-sm text-slate-400">
                  The bug has been analyzed by the available diagnosis agents.
                </p>

              </div>

              <div className="w-fit rounded-full bg-green-500/10 px-4 py-2 text-sm font-medium text-green-400">
                ✓ Analyzed
              </div>

            </div>

          </div>


          {/* ====================================== */}
          {/* TRIAGE ANALYSIS */}
          {/* ====================================== */}

          {analysisResult.triage && (
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">

              <div className="mb-6">

                <p className="text-xs font-semibold tracking-widest text-cyan-400">
                  AGENT 01
                </p>

                <h3 className="mt-1 text-xl font-semibold text-white">
                  Triage Analysis
                </h3>

              </div>


              {/* TRIAGE CARDS */}

              <div className="grid grid-cols-1 gap-4 md:grid-cols-3">

                {/* Severity */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-5">

                  <p className="text-sm text-slate-500">
                    Severity
                  </p>

                  <p
                    className={`mt-2 text-2xl font-bold ${
                      analysisResult.triage.severity === "Critical"
                        ? "text-red-500"
                        : analysisResult.triage.severity === "High"
                        ? "text-red-400"
                        : analysisResult.triage.severity === "Medium"
                        ? "text-yellow-400"
                        : "text-green-400"
                    }`}
                  >
                    {analysisResult.triage.severity}
                  </p>

                </div>


                {/* Priority */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-5">

                  <p className="text-sm text-slate-500">
                    Priority
                  </p>

                  <p className="mt-2 text-2xl font-bold text-orange-400">
                    {analysisResult.triage.priority}
                  </p>

                </div>


                {/* Component */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-5">

                  <p className="text-sm text-slate-500">
                    Affected Component
                  </p>

                  <p className="mt-2 text-lg font-semibold text-cyan-400">
                    {analysisResult.triage.component}
                  </p>

                </div>

              </div>


              {/* TRIAGE CONFIDENCE */}

              <div className="mt-6">

                <div className="mb-2 flex items-center justify-between">

                  <span className="text-sm text-slate-400">
                    Triage Confidence
                  </span>

                  <span className="text-sm font-semibold text-white">
                    {Math.round(
                      analysisResult.triage.confidence * 100
                    )}
                    %
                  </span>

                </div>

                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">

                  <div
                    className="h-full rounded-full bg-cyan-500 transition-all duration-700"
                    style={{
                      width: `${Math.min(
                        analysisResult.triage.confidence * 100,
                        100
                      )}%`,
                    }}
                  />

                </div>

              </div>


              {/* TRIAGE REASONING */}

              <div className="mt-6 rounded-lg border border-slate-800 bg-slate-950 p-5">

                <p className="mb-2 text-sm font-medium text-slate-400">
                  AI Reasoning
                </p>

                <p className="text-sm leading-6 text-slate-300">
                  {analysisResult.triage.reasoning}
                </p>

              </div>

            </div>
          )}


          {/* ====================================== */}
          {/* LOG ANALYSIS */}
          {/* ====================================== */}

          {analysisResult.log_analysis && (
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">

              <div className="mb-6">

                <p className="text-xs font-semibold tracking-widest text-cyan-400">
                  AGENT 02
                </p>

                <h3 className="mt-1 text-xl font-semibold text-white">
                  Log Analysis
                </h3>

              </div>


              {/* LOG INFORMATION */}

              <div className="grid grid-cols-1 gap-5 md:grid-cols-2">

                {/* Exception Type */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-4">

                  <p className="text-sm text-slate-500">
                    Exception Type
                  </p>

                  <p className="mt-2 font-mono text-sm text-cyan-400">
                    {analysisResult.log_analysis.exception_type ||
                      "Not detected"}
                  </p>

                </div>


                {/* Error Message */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-4">

                  <p className="text-sm text-slate-500">
                    Error Message
                  </p>

                  <p className="mt-2 text-sm leading-6 text-white">
                    {analysisResult.log_analysis.error_message ||
                      "Not detected"}
                  </p>

                </div>


                {/* File */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-4">

                  <p className="text-sm text-slate-500">
                    File
                  </p>

                  <p className="mt-2 font-mono text-sm text-white">
                    {analysisResult.log_analysis.file_name ||
                      "Not detected"}
                  </p>

                </div>


                {/* Class */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-4">

                  <p className="text-sm text-slate-500">
                    Class
                  </p>

                  <p className="mt-2 font-mono text-sm text-white">
                    {analysisResult.log_analysis.class_name ||
                      "Not detected"}
                  </p>

                </div>


                {/* Method */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-4">

                  <p className="text-sm text-slate-500">
                    Method
                  </p>

                  <p className="mt-2 font-mono text-sm text-white">
                    {analysisResult.log_analysis.method_name ||
                      "Not detected"}
                  </p>

                </div>


                {/* Line Number */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-4">

                  <p className="text-sm text-slate-500">
                    Line Number
                  </p>

                  <p className="mt-2 font-mono text-sm text-white">
                    {analysisResult.log_analysis.line_number ||
                      "Not detected"}
                  </p>

                </div>


                {/* Code Path */}

                <div className="rounded-lg border border-slate-800 bg-slate-950 p-4 md:col-span-2">

                  <p className="text-sm text-slate-500">
                    Code Path
                  </p>

                  <p className="mt-2 font-mono text-sm text-cyan-400">
                    {analysisResult.log_analysis.code_path ||
                      "Not detected"}
                  </p>

                </div>

              </div>


              {/* LOG CONFIDENCE */}

              <div className="mt-6">

                <div className="mb-2 flex items-center justify-between">

                  <span className="text-sm text-slate-400">
                    Log Analysis Confidence
                  </span>

                  <span className="text-sm font-semibold text-white">
                    {Math.round(
                      analysisResult.log_analysis.confidence * 100
                    )}
                    %
                  </span>

                </div>

                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">

                  <div
                    className="h-full rounded-full bg-cyan-500 transition-all duration-700"
                    style={{
                      width: `${Math.min(
                        analysisResult.log_analysis.confidence * 100,
                        100
                      )}%`,
                    }}
                  />

                </div>

              </div>


              {/* LOG REASONING */}

              <div className="mt-6 rounded-lg border border-slate-800 bg-slate-950 p-5">

                <p className="mb-2 text-sm font-medium text-slate-400">
                  Analysis Reasoning
                </p>

                <p className="text-sm leading-6 text-slate-300">
                  {analysisResult.log_analysis.reasoning}
                </p>

              </div>

            </div>
          )}


          {/* ====================================== */}
          {/* AI DIAGNOSIS */}
          {/* ====================================== */}

          {analysisResult.ai_diagnosis && (
            <div className="rounded-xl border border-purple-500/30 bg-slate-900 p-6">

              <div className="mb-6">

                <p className="text-xs font-semibold tracking-widest text-purple-400">
                  AI DIAGNOSIS
                </p>

                <div className="mt-1 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">

                  <h3 className="text-xl font-semibold text-white">
                    Root Cause & Fix Recommendation
                  </h3>

                  <span className="w-fit rounded-full bg-purple-500/10 px-3 py-1 text-xs font-medium text-purple-300">
                    {analysisResult.ai_diagnosis.model || "AI Model"}
                  </span>

                </div>

              </div>


              {/* GEMMA RESPONSE */}

              <div className="rounded-lg border border-slate-800 bg-slate-950 p-6">

                <div className="whitespace-pre-wrap text-sm leading-7 text-slate-200">
                  {analysisResult.ai_diagnosis.response ||
                    "No AI diagnosis was generated."}
                </div>

              </div>

            </div>
          )}


          {/* ====================================== */}
          {/* HISTORICAL BUGS / RAG */}
          {/* ====================================== */}

          {analysisResult.historical_bugs &&
            analysisResult.historical_bugs.length > 0 && (

            <div className="rounded-xl border border-amber-500/30 bg-slate-900 p-6">

              <div className="mb-6">

                <p className="text-xs font-semibold tracking-widest text-amber-400">
                  RAG / KNOWLEDGE BASE
                </p>

                <h3 className="mt-1 text-xl font-semibold text-white">
                  Similar Historical Bugs
                </h3>

                <p className="mt-2 text-sm text-slate-400">
                  Historical defects retrieved from the knowledge base
                  using semantic similarity.
                </p>

              </div>


              {/* HISTORICAL BUG CARDS */}

              <div className="space-y-4">

                {analysisResult.historical_bugs.map(
                  (bug, index) => {

                    const metadata = bug.metadata || {}

                    return (
                      <div
                        key={bug.bug_id || index}
                        className="rounded-lg border border-slate-800 bg-slate-950 p-5"
                      >

                        <div className="flex flex-col gap-4">

                          {/* HEADER */}

                          <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">

                            <div>

                              <p className="text-xs font-semibold tracking-widest text-amber-400">
                                HISTORICAL BUG #{index + 1}
                              </p>

                              <p className="mt-2 text-sm font-semibold text-white">
                                Bug ID: {bug.bug_id}
                              </p>

                            </div>

                            <div className="w-fit rounded-full bg-cyan-500/10 px-3 py-1 text-xs font-medium text-cyan-400">
                              Distance:{" "}
                              {typeof bug.distance === "number"
                                ? bug.distance.toFixed(3)
                                : "N/A"}
                            </div>

                          </div>


                          {/* BUG DETAILS */}

                          <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">

                            <p className="whitespace-pre-wrap text-sm leading-6 text-slate-300">
                              {bug.text || "No historical bug description available."}
                            </p>

                          </div>


                          {/* METADATA */}

                          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">

                            <div>
                              <p className="text-xs text-slate-500">
                                Severity
                              </p>

                              <p className="mt-1 text-sm font-medium text-white">
                                {metadata.severity || "Unknown"}
                              </p>
                            </div>


                            <div>
                              <p className="text-xs text-slate-500">
                                Priority
                              </p>

                              <p className="mt-1 text-sm font-medium text-white">
                                {metadata.priority || "Unknown"}
                              </p>
                            </div>


                            <div>
                              <p className="text-xs text-slate-500">
                                Component
                              </p>

                              <p className="mt-1 text-sm font-medium text-white">
                                {metadata.component || "Unknown"}
                              </p>
                            </div>


                            <div>
                              <p className="text-xs text-slate-500">
                                Resolution
                              </p>

                              <p className="mt-1 text-sm font-medium text-white">
                                {metadata.resolution || "Unknown"}
                              </p>
                            </div>

                          </div>

                        </div>

                      </div>
                    )
                  }
                )}

              </div>

            </div>
          )}


          {/* ====================================== */}
          {/* NO HISTORICAL BUGS */}
          {/* ====================================== */}

          {analysisResult.historical_bugs &&
            analysisResult.historical_bugs.length === 0 && (

            <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">

              <p className="text-sm text-slate-400">
                No similar historical bugs were found in the knowledge base.
              </p>

            </div>
          )}


          {/* ====================================== */}
          {/* AGENT ERRORS */}
          {/* ====================================== */}

          {analysisResult.errors &&
            analysisResult.errors.length > 0 && (

            <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-5">

              <h3 className="font-semibold text-red-400">
                Agent Errors
              </h3>

              <div className="mt-3 space-y-2">

                {analysisResult.errors.map(
                  (item, index) => (

                    <p
                      key={index}
                      className="text-sm text-red-300"
                    >

                      <span className="font-semibold">
                        {item.agent}:
                      </span>{" "}

                      {item.message}

                    </p>
                  )
                )}

              </div>

            </div>
          )}

        </div>
      )}

    </div>
  )
}

export default SubmitBug