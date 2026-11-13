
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

interface ExplanationResult {
  common_parts: string[]
  missing_parts: string[]
  additional_parts: string[]
  spelling_differences: {
    original_part: string
    candidate_part: string
    similarity_score: number
  }[]
  name_order_changed: boolean
  risk_level: 'low' | 'medium' | 'high'
  recommendation: 'accept' | 'manual_review' | 'reject'
  explanation: string
}

function NameScreeningForm() {
  const [originalName, setOriginalName] = useState('')
  const [candidateName, setCandidateName] = useState('')
  const [script, setScript] = useState('Latin')
  const [result, setResult] = useState<ScreeningResult | null>(null)
  const [explanation, setExplanation] = useState<ExplanationResult | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setResult(null)
    setExplanation(null)
    setError('')
    setLoading(true)

    try {
      const requestBody = JSON.stringify({
        original_name: originalName,
        candidate_name: candidateName,
      })

      const [screenResponse, explainResponse] = await Promise.all([
        fetch('http://localhost:8000/api/v1/screen', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: requestBody,
        }),
        fetch('http://localhost:8000/api/v1/explain', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: requestBody,
        }),
      ])

      const screenData = await screenResponse.json()
      const explainData = await explainResponse.json()

      if (!screenResponse.ok) {
        throw new Error(screenData.detail || 'Name screening failed.')
      }

      if (!explainResponse.ok) {
        throw new Error(explainData.detail || 'Name explanation failed.')
      }

      setResult(screenData as ScreeningResult)
      setExplanation(explainData as ExplanationResult)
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

      {result && explanation && (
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
            <strong>Original screening explanation</strong>
            {result.reasons.map((reason) => (
              <p key={reason}>{reason}</p>
            ))}
          </div>

          <div className="analysis-section">
            <span className="eyebrow">EXPLAINABLE MATCHING</span>
            <h3>Name comparison evidence</h3>

            <div className="evidence-group">
              <strong>Common name parts</strong>
              <p>{explanation.common_parts.join(', ') || 'No common parts found.'}</p>
            </div>

            <div className="evidence-group">
              <strong>Spelling differences</strong>
              {explanation.spelling_differences.length > 0 ? (
                explanation.spelling_differences.map((difference, index) => (
                  <p key={`${difference.original_part}-${index}`}>
                    {difference.original_part} → {difference.candidate_part}
                    {' '}({difference.similarity_score}% similar)
                  </p>
                ))
              ) : (
                <p>No spelling differences detected.</p>
              )}
            </div>

            <div className="evidence-group">
              <strong>Missing name parts</strong>
              <p>{explanation.missing_parts.join(', ') || 'None'}</p>
            </div>

            <div className="evidence-group">
              <strong>Additional name parts</strong>
              <p>{explanation.additional_parts.join(', ') || 'None'}</p>
            </div>

            <div className="evidence-group">
              <strong>Name order changed</strong>
              <p>{explanation.name_order_changed ? 'Yes' : 'No'}</p>
            </div>
          </div>

          <div className={`risk-card risk-${explanation.risk_level}`}>
            <span className="eyebrow">RISK ANALYSIS</span>
            <h3>{explanation.risk_level.toUpperCase()} RISK</h3>
            <p>
              <strong>Recommendation: </strong>
              {explanation.recommendation.replaceAll('_', ' ').toUpperCase()}
            </p>
            <p>{explanation.explanation}</p>
          </div>

          <p className="result-disclaimer">
            This is a preliminary rule-based assessment, not a fraud or identity
            decision. Human review is required before taking action.
          </p>
        </div>
      )}
    </section>
  )
}

export default NameScreeningForm
