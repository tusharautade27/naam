import { useState, type FormEvent } from 'react'
import './NameScreeningForm.css'

interface ScreeningResult {
  original_name: string
  candidate_name: string
  normalized_original: string
  normalized_candidate: string
  similarity_score: number
  verdict: string
  method: string
  reasons: string[]
}

function NameScreeningForm() {
  const [originalName, setOriginalName] = useState('')
  const [candidateName, setCandidateName] = useState('')
  const [script, setScript] = useState('Latin')
  const [result, setResult] = useState<ScreeningResult | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setResult(null)
    setError('')
    setLoading(true)

    try {
      const response = await fetch('http://localhost:8000/api/v1/screen', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          original_name: originalName,
          candidate_name: candidateName,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Name screening failed.')
      }

      setResult(data as ScreeningResult)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to connect to the NAAM API.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="screening-card">
      <div className="card-heading">
        <span className="eyebrow">IDENTITY VERIFICATION</span>
        <h2>Compare two names</h2>
        <p>
          Check whether differently written names may belong to the same person.
        </p>
      </div>

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="original-name">Original name</label>
          <input
            id="original-name"
            value={originalName}
            onChange={(event) => setOriginalName(event.target.value)}
            placeholder="Enter original name"
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="candidate-name">Candidate name</label>
          <input
            id="candidate-name"
            value={candidateName}
            onChange={(event) => setCandidateName(event.target.value)}
            placeholder="Enter candidate name"
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="script">Primary script</label>
          <select
            id="script"
            value={script}
            onChange={(event) => setScript(event.target.value)}
          >
            <option>Latin</option>
            <option>Devanagari</option>
            <option>Tamil</option>
            <option>Arabic</option>
            <option>Cyrillic</option>
            <option>Han</option>
          </select>
        </div>

        <button
          type="submit"
          className="screening-button"
          disabled={loading}
        >
          {loading ? 'Screening...' : 'Run name screening'}
        </button>
      </form>

      {error && (
        <div className="result-error" role="alert">
          {error}
        </div>
      )}

      {result && (
        <div className="result-panel" aria-live="polite">
          <span className="eyebrow">SCREENING RESULT</span>
          <h3>{result.verdict.replaceAll('_', ' ').toUpperCase()}</h3>

          <div className="score">
            <strong>{result.similarity_score}%</strong>
            <span>Similarity score</span>
          </div>

          <div className="result-detail">
            <p><strong>Original:</strong> {result.original_name}</p>
            <p><strong>Candidate:</strong> {result.candidate_name}</p>
            <p><strong>Normalized original:</strong> {result.normalized_original}</p>
            <p><strong>Normalized candidate:</strong> {result.normalized_candidate}</p>
            <p><strong>Method:</strong> {result.method}</p>
          </div>

          <div className="result-reason">
            <strong>Explanation</strong>
            {result.reasons.map((reason) => (
              <p key={reason}>{reason}</p>
            ))}
          </div>

          <p className="result-disclaimer">
            Baseline similarity only. This result does not establish identity.
            Human review is required.
          </p>
        </div>
      )}
    </section>
  )
}

export default NameScreeningForm
