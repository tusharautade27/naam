import { useState, type ChangeEvent } from 'react'
import './Workbench.css'
import { bulkScreenCsv, exportBulkResultsCsv, updateReviewStatus } from '../api'
import type { BulkRowResult, BulkScreenResponse } from '../types'

const SAMPLE_CSV_CONTENT = `original_name,candidate_name,dob,location
Rahul Sharma,राहुल शर्मा,1985-09-14,India
Muhammad Ali,محمد علي,1981-07-04,Libya
Zhang Wei,张伟,1978-05-11,China
Ivan Petrov,Иван Петров,1969-11-22,Russia
Suresh Krishnan,சுரேஷ் கிருஷ்ணன்,1976-01-30,Sri Lanka
Rаhul Sharma,Rahul Sharma,,India
Rahul Sharma,Amit Kumar,,India
`

function BulkScreeningPanel() {
  const [data, setData] = useState<BulkScreenResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [verdictFilter, setVerdictFilter] = useState('ALL')

  async function runFileUpload(file: File) {
    setError('')
    if (!file.name.toLowerCase().endsWith('.csv')) {
      setError('Only .csv files are supported.')
      return
    }
    setLoading(true)
    try {
      const res = await bulkScreenCsv(file)
      setData(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Bulk CSV screening failed.')
    } finally {
      setLoading(false)
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    if (file) runFileUpload(file)
  }

  function handleRunSampleCsv() {
    const file = new File([SAMPLE_CSV_CONTENT], 'sample_bulk_screening.csv', {
      type: 'text/csv',
    })
    runFileUpload(file)
  }

  async function handleStatusChange(row: BulkRowResult, status: string) {
    if (!data) return
    try {
      await updateReviewStatus({ case_key: row.case_key, status })
      setData({
        ...data,
        results: data.results.map((r) =>
          r.row === row.row ? { ...r, human_review_status: status } : r,
        ),
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update status.')
    }
  }

  async function handleExport() {
    if (!data) return
    try {
      const blob = await exportBulkResultsCsv(filteredRows)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'naam_bulk_screening_results.csv'
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'CSV export failed.')
    }
  }

  const filteredRows = (data?.results ?? []).filter((r) => {
    const matchesVerdict = verdictFilter === 'ALL' || r.verdict === verdictFilter
    const q = search.trim().toLowerCase()
    const matchesSearch =
      !q ||
      r.original_name.toLowerCase().includes(q) ||
      r.candidate_name.toLowerCase().includes(q) ||
      r.original_script.toLowerCase().includes(q) ||
      r.candidate_script.toLowerCase().includes(q)
    return matchesVerdict && matchesSearch
  })

  return (
    <section className="wb-card">
      <div className="wb-header">
        <div>
          <span className="eyebrow">BATCH SCREENING &amp; EXPORT</span>
          <h3>Bulk CSV Screening</h3>
          <p>
            Upload a CSV with <code>original_name</code> (and optional{' '}
            <code>candidate_name</code>, <code>dob</code>, <code>location</code>). If{' '}
            <code>candidate_name</code> is omitted, NAAM screens each row against the
            UN/OFAC sample watchlist.
          </p>
        </div>
        <button type="button" className="wb-btn-secondary" onClick={handleRunSampleCsv}>
          Run 7-Row Six-Script Sample CSV
        </button>
      </div>

      <div className="wb-dropzone">
        <label htmlFor="bulk-csv-input" style={{ display: 'block', marginBottom: 8, fontWeight: 600 }}>
          Choose a UTF-8 CSV file (max 2 MB / 1,000 rows)
        </label>
        <input
          id="bulk-csv-input"
          type="file"
          accept=".csv,text/csv"
          onChange={handleFileChange}
          disabled={loading}
        />
        {loading && <p style={{ marginTop: 10, fontSize: 12 }}>Validating and screening CSV…</p>}
      </div>

      {error && (
        <div className="result-error" role="alert">
          {error}
        </div>
      )}

      {data && (
        <>
          <div className="wb-grid-3" style={{ marginBottom: 16 }}>
            <div className="wb-stat">
              <strong>{data.total_valid_rows}</strong>
              <span>Valid rows screened</span>
            </div>
            <div className="wb-stat">
              <strong>{data.validation_errors.length}</strong>
              <span>Validation errors</span>
            </div>
            <div className="wb-stat">
              <strong>{data.mode.replaceAll('_', ' ')}</strong>
              <span>Screening mode</span>
            </div>
          </div>

          {data.validation_errors.length > 0 && (
            <div className="wb-warning">
              <strong>Row Validation Errors:</strong>
              <ul className="wb-list">
                {data.validation_errors.map((ve) => (
                  <li key={ve.row}>
                    Row {ve.row}: {ve.error}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="wb-toolbar">
            <div className="wb-filters">
              <input
                className="wb-input"
                style={{ maxWidth: 250 }}
                placeholder="Search names or scripts…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <select
                className="wb-select"
                style={{ maxWidth: 190 }}
                value={verdictFilter}
                onChange={(e) => setVerdictFilter(e.target.value)}
                aria-label="Filter by verdict"
              >
                <option value="ALL">All verdicts</option>
                <option value="exact_match">Exact match</option>
                <option value="possible_match">Possible match</option>
                <option value="manual_review">Manual review</option>
                <option value="no_match">No match</option>
              </select>
            </div>
            <button type="button" className="wb-btn" onClick={handleExport}>
              Export CSV ({filteredRows.length})
            </button>
          </div>

          <div className="wb-table-wrap">
            <table className="wb-table">
              <thead>
                <tr>
                  <th>Row</th>
                  <th>Original</th>
                  <th>Candidate / Match</th>
                  <th>Scripts</th>
                  <th>Score</th>
                  <th>Verdict</th>
                  <th>Human Review</th>
                </tr>
              </thead>
              <tbody>
                {filteredRows.map((r) => (
                  <tr key={r.row}>
                    <td>{r.row}</td>
                    <td>{r.original_name}</td>
                    <td>
                      <strong>{r.candidate_name}</strong>
                      <div style={{ fontSize: 11, color: '#9493b2' }}>{r.matched_source}</div>
                    </td>
                    <td>
                      <span className="wb-badge">
                        {r.original_script} ↔ {r.candidate_script}
                      </span>
                    </td>
                    <td>
                      <strong>{r.similarity_score}%</strong>
                    </td>
                    <td>{r.verdict.replaceAll('_', ' ')}</td>
                    <td>
                      <select
                        className="wb-select"
                        aria-label={`Review status for row ${r.row}`}
                        value={r.human_review_status}
                        onChange={(e) => handleStatusChange(r, e.target.value)}
                      >
                        <option value="pending_review">Pending review</option>
                        <option value="escalated">Escalated</option>
                        <option value="confirmed_review">Confirmed (human)</option>
                        <option value="cleared_by_reviewer">Cleared (FP)</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  )
}

export default BulkScreeningPanel
