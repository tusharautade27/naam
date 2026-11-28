import { useState, type FormEvent } from 'react'
import './Workbench.css'
import { screenWatchlist, updateReviewStatus } from '../api'
import type { WatchlistCandidate, WatchlistResponse } from '../types'

const WATCHLIST_EXAMPLES = [
  { label: 'Rahul Sharma (Devanagari list)', name: 'Rahul Sharma', dob: '1985-09-14', loc: 'India' },
  { label: 'Muhammad Ali (Arabic list)', name: 'Muhammad Ali', dob: '1981-07-04', loc: 'Libya' },
  { label: 'Zhang Wei (Han list)', name: 'Zhang Wei', dob: '', loc: 'China' },
  { label: 'Ivan Petrov (Cyrillic list)', name: 'Ivan Petrov', dob: '', loc: 'Russia' },
  { label: 'Suresh Krishnan (Tamil list)', name: 'Suresh Krishnan', dob: '', loc: 'Sri Lanka' },
  { label: 'ط. المنصور (Arabic query)', name: 'طارق المنصور', dob: '', loc: '' },
]

const REVIEW_OPTIONS = [
  { value: 'pending_review', label: 'Pending review' },
  { value: 'escalated', label: 'Escalated' },
  { value: 'confirmed_review', label: 'Confirmed match (human)' },
  { value: 'cleared_by_reviewer', label: 'Cleared (false positive)' },
]

function WatchlistWorkbench() {
  const [queryName, setQueryName] = useState('')
  const [dob, setDob] = useState('')
  const [location, setLocation] = useState('')
  const [data, setData] = useState<WatchlistResponse | null>(null)
  const [selected, setSelected] = useState<WatchlistCandidate | null>(null)
  const [searchFilter, setSearchFilter] = useState('')
  const [scriptFilter, setScriptFilter] = useState('ALL')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (!queryName.trim()) {
      setError('Enter a name to screen against the UN/OFAC sample watchlist.')
      return
    }
    setLoading(true)
    setSelected(null)
    try {
      const res = await screenWatchlist({
        query_name: queryName.trim(),
        dob: dob.trim() || undefined,
        location: location.trim() || undefined,
        top_k: 10,
      })
      setData(res)
      if (res.candidates.length > 0) setSelected(res.candidates[0])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Watchlist screening failed.')
    } finally {
      setLoading(false)
    }
  }

  async function handleStatusChange(candidate: WatchlistCandidate, status: string) {
    if (!data) return
    const caseKey = `${data.query_name}::${candidate.record_id}`
    try {
      await updateReviewStatus({ case_key: caseKey, status })
      setData({
        ...data,
        candidates: data.candidates.map((c) =>
          c.record_id === candidate.record_id ? { ...c, review_status: status } : c,
        ),
      })
      if (selected?.record_id === candidate.record_id) {
        setSelected({ ...selected, review_status: status })
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update review status.')
    }
  }

  const filteredCandidates = (data?.candidates ?? []).filter((c) => {
    const matchesScript = scriptFilter === 'ALL' || c.script === scriptFilter
    const q = searchFilter.trim().toLowerCase()
    const matchesSearch =
      !q ||
      c.primary_name.toLowerCase().includes(q) ||
      c.record_id.toLowerCase().includes(q) ||
      c.aliases.some((a) => a.toLowerCase().includes(q)) ||
      (c.country ?? '').toLowerCase().includes(q)
    return matchesScript && matchesSearch
  })

  return (
    <section className="wb-card">
      <div className="wb-header">
        <div>
          <span className="eyebrow">CROSS-SCRIPT RETRIEVAL + WATCHLIST</span>
          <h3>UN &amp; OFAC Sample Watchlist Screening (Top-10 FAISS)</h3>
          <p>
            Retrieve Top-10 cross-script candidates using the trained contrastive
            retriever and investigate matches with the Linguist and Adjudicator agents.
          </p>
        </div>
      </div>

      <div className="wb-notice" role="note">
        <strong>Documented Local Sample Fallback:</strong> Screening runs locally
        against <code>data/raw/sanctions_sample.json</code> (16 records modeled on
        UN Consolidated &amp; OFAC SDN schemas across all 6 scripts). External live
        sanctions feeds are not queried offline.
      </div>

      <div className="example-row" aria-label="Watchlist examples">
        <span className="example-label">Quick query</span>
        {WATCHLIST_EXAMPLES.map((ex) => (
          <button
            key={ex.label}
            type="button"
            className="example-chip"
            onClick={() => {
              setQueryName(ex.name)
              setDob(ex.dob)
              setLocation(ex.loc)
            }}
          >
            {ex.label}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit}>
        <div className="wb-form-row">
          <div className="wb-field">
            <label htmlFor="wl-query">Subject name (any script)</label>
            <input
              id="wl-query"
              className="wb-input"
              value={queryName}
              onChange={(e) => setQueryName(e.target.value)}
              placeholder="e.g. Rahul Sharma, محمد علي, 张伟, Иван Петров"
            />
          </div>
          <div className="wb-field" style={{ maxWidth: 165 }}>
            <label htmlFor="wl-dob">DOB (optional)</label>
            <input
              id="wl-dob"
              className="wb-input"
              value={dob}
              onChange={(e) => setDob(e.target.value)}
              placeholder="YYYY-MM-DD"
            />
          </div>
          <div className="wb-field" style={{ maxWidth: 185 }}>
            <label htmlFor="wl-loc">Country / Location (optional)</label>
            <input
              id="wl-loc"
              className="wb-input"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="e.g. India, Syria"
            />
          </div>
          <button type="submit" className="wb-btn" disabled={loading}>
            {loading ? 'Retrieving…' : 'Screen Watchlist'}
          </button>
        </div>
      </form>

      {error && (
        <div className="result-error" role="alert">
          {error}
        </div>
      )}

      {data && (
        <>
          <div className="wb-grid-4">
            <div className="wb-stat">
              <strong>{data.candidates.length}</strong>
              <span>Top-K candidates</span>
            </div>
            <div className="wb-stat">
              <strong>{data.retrieval_latency_ms} ms</strong>
              <span>FAISS query latency</span>
            </div>
            <div className="wb-stat">
              <strong>{data.index_backend.includes('faiss') ? 'FAISS' : 'NumPy'}</strong>
              <span>{data.model_status.replaceAll('_', ' ')}</span>
            </div>
            <div className="wb-stat">
              <strong>{data.total_watchlist_records}</strong>
              <span>Indexed sample records</span>
            </div>
          </div>

          <div className="wb-toolbar">
            <div className="wb-filters">
              <input
                className="wb-input"
                style={{ maxWidth: 260 }}
                placeholder="Search candidates, ID, alias, country…"
                value={searchFilter}
                onChange={(e) => setSearchFilter(e.target.value)}
              />
              <select
                className="wb-select"
                style={{ maxWidth: 170 }}
                value={scriptFilter}
                onChange={(e) => setScriptFilter(e.target.value)}
                aria-label="Filter by script"
              >
                <option value="ALL">All scripts</option>
                <option value="Latin">Latin</option>
                <option value="Devanagari">Devanagari</option>
                <option value="Tamil">Tamil</option>
                <option value="Arabic">Arabic</option>
                <option value="Cyrillic">Cyrillic</option>
                <option value="Han">Han</option>
              </select>
            </div>
          </div>

          <div className="wb-table-wrap">
            <table className="wb-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Record / Source</th>
                  <th>Watchlist Name</th>
                  <th>Script</th>
                  <th>Match Score</th>
                  <th>Retriever</th>
                  <th>Adjudicator Verdict</th>
                  <th>Human Review</th>
                  <th>Inspect</th>
                </tr>
              </thead>
              <tbody>
                {filteredCandidates.map((cand) => (
                  <tr key={cand.record_id}>
                    <td>{cand.rank}</td>
                    <td>
                      <strong>{cand.record_id}</strong>
                      <div style={{ fontSize: 11, color: '#9493b2' }}>
                        {cand.list_source}
                      </div>
                    </td>
                    <td>
                      <strong>{cand.primary_name}</strong>
                      <div style={{ fontSize: 11, color: '#9493b2' }}>
                        Matched via {cand.matched_on}: {cand.matched_surface}
                      </div>
                    </td>
                    <td>
                      <span className="wb-badge">{cand.script}</span>
                    </td>
                    <td>
                      <strong>{cand.similarity_score}%</strong>
                    </td>
                    <td>{(cand.retrieval_score * 100).toFixed(0)}%</td>
                    <td>
                      <span
                        className={`wb-badge ${
                          cand.verdict.includes('escalate')
                            ? 'wb-badge-warn'
                            : cand.verdict.includes('inconclusive')
                              ? ''
                              : 'wb-badge-good'
                        }`}
                      >
                        {cand.verdict.replaceAll('_', ' ')}
                      </span>
                    </td>
                    <td>
                      <select
                        className="wb-select"
                        aria-label={`Human review status for ${cand.record_id}`}
                        value={cand.review_status}
                        onChange={(e) => handleStatusChange(cand, e.target.value)}
                      >
                        {REVIEW_OPTIONS.map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {opt.label}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="wb-btn-secondary"
                        onClick={() => setSelected(cand)}
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {selected && (
            <div className="wb-subpanel">
              <h4>
                Adjudicator Investigation: {selected.record_id} ({selected.primary_name})
              </h4>
              <p style={{ fontSize: 12, color: '#a7a6c5', marginTop: 0 }}>
                Confidence (heuristic):{' '}
                <strong>{(selected.confidence * 100).toFixed(1)}%</strong> · Human
                approval mandatory: <strong>Yes</strong> · DOB:{' '}
                {selected.dob ?? 'N/A'} · Country: {selected.country ?? 'N/A'}
              </p>
              <div className="wb-grid-2">
                <div>
                  <strong>Supporting Evidence</strong>
                  <ul className="wb-list">
                    {selected.adjudication.supporting_evidence.map((ev, i) => (
                      <li key={i}>{ev}</li>
                    ))}
                  </ul>
                  <strong style={{ display: 'block', marginTop: 10 }}>
                    Missing Information
                  </strong>
                  <ul className="wb-list">
                    {selected.adjudication.missing_information.length > 0 ? (
                      selected.adjudication.missing_information.map((m, i) => (
                        <li key={i}>{m}</li>
                      ))
                    ) : (
                      <li>All supplied metadata fields checked.</li>
                    )}
                  </ul>
                </div>
                <div>
                  <strong>Conflicting Evidence</strong>
                  <ul className="wb-list">
                    {selected.adjudication.conflicting_evidence.length > 0 ? (
                      selected.adjudication.conflicting_evidence.map((c, i) => (
                        <li key={i}>{c}</li>
                      ))
                    ) : (
                      <li>No conflicting attributes detected.</li>
                    )}
                  </ul>
                  <strong style={{ display: 'block', marginTop: 10 }}>
                    Counterfactual Checks
                  </strong>
                  <ul className="wb-list">
                    {selected.adjudication.counterfactual_checks.map((cf, i) => (
                      <li key={i}>{cf}</li>
                    ))}
                  </ul>
                </div>
              </div>
              <p style={{ fontSize: 12, color: '#cbd5f5', marginTop: 12, marginBottom: 0 }}>
                <strong>Guidance:</strong> {selected.adjudication.review_guidance}
              </p>
            </div>
          )}
        </>
      )}
    </section>
  )
}

export default WatchlistWorkbench
