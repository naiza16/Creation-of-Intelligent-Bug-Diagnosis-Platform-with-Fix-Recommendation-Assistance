
import { useCallback, useEffect, useState } from "react"
import { API_URL } from "../api"
import {
  Card,
  PageHead,
  Stat,
  Tag,
} from "../components/ui"

// Reuse the same initial request during React StrictMode's
// development-only effect re-run.
let knowledgeLoadPromise = null

function fetchKnowledgeData() {
  if (!knowledgeLoadPromise) {
    knowledgeLoadPromise = Promise.all([
      fetch(`${API_URL}/bugs/knowledge-base/stats`),
      fetch(`${API_URL}/bugs/knowledge-base/bugs`),
    ])
      .then(async ([statsResponse, bugsResponse]) => {
        if (!statsResponse.ok || !bugsResponse.ok) {
          throw new Error("Unable to load Knowledge Base data.")
        }

        const [statsData, bugsData] = await Promise.all([
          statsResponse.json(),
          bugsResponse.json(),
        ])

        return {
          stats: statsData,
          bugs: bugsData.bugs || [],
        }
      })
      .finally(() => {
        knowledgeLoadPromise = null
      })
  }

  return knowledgeLoadPromise
}

export default function Knowledge() {
  const [stats, setStats] = useState(null)
  const [bugs, setBugs] = useState([])

  const [search, setSearch] = useState("")
  const [searchResults, setSearchResults] = useState([])
  const [hasSearched, setHasSearched] = useState(false)
  const [searchLoading, setSearchLoading] = useState(false)

  const [selectedBug, setSelectedBug] = useState("")
  const [resolution, setResolution] = useState("")
  const [rootCause, setRootCause] = useState("")
  const [fix, setFix] = useState("")
  const [confirmed, setConfirmed] = useState(false)

  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState("")
  const [message, setMessage] = useState("")

  // LOAD KNOWLEDGE BASE DATA

  const loadData = useCallback(async () => {
    try {
      setLoading(true)
      setError("")

      const data = await fetchKnowledgeData()

      setStats(data.stats)
      setBugs(data.bugs)

    } catch (err) {
      setError(err.message || "Something went wrong.")

    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  // SEMANTIC SEARCH

  const handleSearch = async (event) => {
    event?.preventDefault()

    const query = search.trim()

    if (query.length < 3) {
      setError("Please enter at least 3 characters to search.")
      return
    }

    try {
      setSearchLoading(true)
      setError("")
      setMessage("")
      setHasSearched(false)

      const response = await fetch(
        `${API_URL}/bugs/knowledge-base/search?q=${encodeURIComponent(query)}`
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to search the Knowledge Base."
        )
      }

      setSearchResults(data.results || [])
      setHasSearched(true)

    } catch (err) {
      setError(err.message || "Semantic search failed.")
      setSearchResults([])
      setHasSearched(false)

    } finally {
      setSearchLoading(false)
    }
  }

  const clearSearch = () => {
    setSearch("")
    setSearchResults([])
    setHasSearched(false)
    setError("")
  }

  // BUG STATUS HELPERS

  const selectedBugData = bugs.find(
    (bug) => String(bug.id) === String(selectedBug)
  )

  const getStatus = (bug) => {
    return bug.knowledge_base_status || "NOT_ADDED"
  }

  const getStatusLabel = (status) => {
    const labels = {
      SYNCED: "Synced",
      PENDING_VECTOR_SYNC: "Pending sync",
      DUPLICATE_REVIEW: "Duplicate review",
      NOT_ADDED: "Not added",
    }

    return labels[status] || status
  }

  const getStatusKind = (status) => {
    if (status === "SYNCED") return "ok"
    if (status === "PENDING_VECTOR_SYNC") return "hi"
    if (status === "DUPLICATE_REVIEW") return "kb"
    return ""
  }

  // ADD VERIFIED RESOLUTION

  const handleApproval = async (event) => {
    event.preventDefault()

    if (!selectedBug) {
      setError("Please select a bug first.")
      return
    }

    if (!resolution.trim() || !rootCause.trim() || !fix.trim()) {
      setError("Please complete all resolution fields.")
      return
    }

    if (!confirmed) {
      setError("Please confirm that this bug has been resolved.")
      return
    }

    try {
      setSubmitting(true)
      setError("")
      setMessage("")

      const response = await fetch(
        `${API_URL}/bugs/${selectedBug}/knowledge-base`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            resolution: resolution.trim(),
            root_cause: rootCause.trim(),
            fix: fix.trim(),
            confirmed_resolved: true,
          }),
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to add the resolved bug."
        )
      }

      if (data.status === "duplicate_review") {
        setMessage(
          "Similar bug detected. This record requires manual duplicate review."
        )
      } else {
        setMessage(
          "Resolved bug successfully added to the Knowledge Base."
        )
      }

      setResolution("")
      setRootCause("")
      setFix("")
      setConfirmed(false)
      setSelectedBug("")

      await loadData()

    } catch (err) {
      setError(err.message || "Unable to submit the resolution.")

    } finally {
      setSubmitting(false)
    }
  }

  return (
    <>
      <PageHead
        title="Knowledge Base"
        sub="Explore historical defects and manage verified bug resolutions."
      >
        <button
          className="btn alt"
          onClick={loadData}
          disabled={loading}
        >
          {loading ? "Loading..." : "Refresh"}
        </button>
      </PageHead>

      {/* ERROR MESSAGE */}

      {error && (
        <div className="error">
          {error}
          <button
            className="btn alt"
            onClick={() => setError("")}
          >
            Dismiss
          </button>
        </div>
      )}

      {/* SUCCESS MESSAGE */}

      {message && (
        <div className="success">
          {message}
          <button
            className="btn alt"
            onClick={() => setMessage("")}
          >
            Dismiss
          </button>
        </div>
      )}

      {/* LIVE KNOWLEDGE BASE STATISTICS */}

      <div className="row">
        <Stat
          label="Historical dataset"
          value={
            loading
              ? "..."
              : stats?.historical_dataset_count?.toLocaleString("en-IN") ?? "—"
          }
          note="Processed historical defects"
        />

        <Stat
          label="ChromaDB records"
          value={
            loading
              ? "..."
              : stats?.chroma_collection_count?.toLocaleString("en-IN") ?? "—"
          }
          note="Actual vector collection count"
        />

        <Stat
          label="Added by team"
          value={loading ? "..." : stats?.team_added_count ?? "—"}
          note="Successfully synchronized"
        />

        <Stat
          label="Pending sync"
          value={loading ? "..." : stats?.pending_sync_count ?? "—"}
          note="Awaiting ChromaDB synchronization"
        />
      </div>

      <div className="row">
        <Stat
          label="Duplicate review"
          value={loading ? "..." : stats?.duplicate_review_count ?? "—"}
          note="Requires manual review"
        />
      </div>

      {/* SEMANTIC SEARCH AND VERIFIED FIX */}

      <div className="row top">
        <Card title="Search historical bugs" className="grow2">
          <form onSubmit={handleSearch}>
            <input
              className="in"
              type="search"
              placeholder="Describe the bug, error or UI issue..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              aria-label="Search historical bugs using semantic search"
              minLength={3}
            />

            <div className="row">
              <button
                type="submit"
                className="btn"
                disabled={searchLoading}
              >
                {searchLoading ? "Searching..." : "Search"}
              </button>

              <button
                type="button"
                className="btn alt"
                onClick={clearSearch}
                disabled={searchLoading}
              >
                Clear
              </button>
            </div>
          </form>

          <div className="line">
            <span>Matching records</span>
            <b>
              {searchLoading
                ? "Searching..."
                : hasSearched
                  ? searchResults.length
                  : "—"}
            </b>
          </div>

          {!hasSearched && !searchLoading && (
            <p>
              Enter a bug description or error message to find
              semantically similar historical defects.
            </p>
          )}

          {searchLoading && (
            <p>Searching the ChromaDB knowledge base...</p>
          )}

          {hasSearched && searchResults.length === 0 && (
            <p>No similar historical bugs found.</p>
          )}

          {/* SEMANTIC SEARCH RESULTS */}

          {hasSearched &&
            searchResults.map((bug, index) => {
              const metadata = bug.metadata || {}
              const titleMatch = bug.text?.match(/Title:\s*([^\n]+)/)
              const title = titleMatch?.[1] || "Historical bug"

              return (
                <div
                  className="line"
                  key={`${bug.bug_id}-${index}`}
                >
                  <span>
                    <b>
                      #{bug.bug_id} — {title}
                    </b>

                    <br />

                    <small>
                      Component: {metadata.component || "Unknown"}
                      {" · "}
                      Severity: {metadata.severity || "Unknown"}
                    </small>

                    <br />

                    <small>
                      Status: {metadata.status || "Unknown"}
                      {" · "}
                      Resolution: {metadata.resolution || "Unknown"}
                    </small>
                  </span>

                  <span>
                    <Tag kind="kb">
                      Distance: {Number(bug.distance).toFixed(3)}
                    </Tag>
                  </span>
                </div>
              )
            })}

          {hasSearched && searchResults.length > 0 && (
            <p>
              Results are ranked by vector distance.
              Lower distance indicates a closer semantic match.
            </p>
          )}
        </Card>

        {/* ADD A VERIFIED FIX */}

        <Card title="Add a verified fix" className="grow1">
          <form onSubmit={handleApproval}>
            <label htmlFor="bug-select">
              Select database bug
            </label>

            <select
              id="bug-select"
              className="in"
              value={selectedBug}
              onChange={(e) => setSelectedBug(e.target.value)}
              required
            >
              <option value="">Choose a bug</option>

              {bugs.map((bug) => (
                <option key={bug.id} value={bug.id}>
                  #{bug.id} - {bug.title}
                </option>
              ))}
            </select>

            {selectedBugData && (
              <div className="line">
                <span>Selected bug status</span>

                <Tag kind={getStatusKind(getStatus(selectedBugData))}>
                  {getStatusLabel(getStatus(selectedBugData))}
                </Tag>
              </div>
            )}

            <label htmlFor="resolution">
              Confirmed resolution
            </label>

            <textarea
              id="resolution"
              className="in"
              rows={3}
              placeholder="Describe how the issue was resolved..."
              value={resolution}
              onChange={(e) => setResolution(e.target.value)}
              required
            />

            <label htmlFor="root-cause">
              Root cause
            </label>

            <textarea
              id="root-cause"
              className="in"
              rows={3}
              placeholder="Explain the actual root cause..."
              value={rootCause}
              onChange={(e) => setRootCause(e.target.value)}
              required
            />

            <label htmlFor="verified-fix">
              Verified fix
            </label>

            <textarea
              id="verified-fix"
              className="in"
              rows={3}
              placeholder="Describe the tested and verified fix..."
              value={fix}
              onChange={(e) => setFix(e.target.value)}
              required
            />

            <label className="line">
              <input
                type="checkbox"
                checked={confirmed}
                onChange={(e) => setConfirmed(e.target.checked)}
              />

              I confirm that this bug has been resolved.
            </label>

            <button
              type="submit"
              className="btn"
              disabled={submitting || loading}
            >
              {submitting ? "Adding..." : "Approve and add"}
            </button>
          </form>
        </Card>
      </div>
    </>
  )
}
