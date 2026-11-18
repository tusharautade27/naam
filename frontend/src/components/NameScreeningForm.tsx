import { useState, type FormEvent } from 'react'
import './NameScreeningForm.css'

interface TransliterationEvidence {
  similarity_score: number
  transliterated_name: string
  matched_candidate: string
  transliteration_scheme: string
  source_script: string
  target_script: string
  candidate_generation_truncated: boolean
}

interface ScreeningResult {
  original_name: string
  candidate_name: string
  normalized_original: string
  normalized_candidate: string
  similarity_score: number
  verdict: string
  method: string
  reasons: string[]
  detected_scripts: {
    original: string
    candidate: string
  }
  transliteration_evidence: TransliterationEvidence | null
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
  recommendation: 'manual_review'
  explanation: string
}

function getReviewGuidance() {
  return 'Human review is recommended.'
}

function NameScreeningForm() {
  const [originalName, setOriginalName] = useState('')
  const [candidateName, setCandidateName] = useState('')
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
        <span className="eyebrow">NAME SCREENING</span>
        <h2>Compare two names</h2>
        <p>
          Check name similarity across different writing systems and review the
          matching evidence.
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
            maxLength={200}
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
            maxLength={200}
            required
          />
        </div>

        <div className="script-detection-note">
          <strong>Automatic script detection</strong>
          <p>
            NAAM automatically detects the writing system of each name.
            Cross-script comparison currently supports Latin and Devanagari.
          </p>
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
            <p>
              <strong>Normalized original:</strong>{' '}
              {result.normalized_original}
            </p>
            <p>
              <strong>Normalized candidate:</strong>{' '}
              {result.normalized_candidate}
            </p>
            <p><strong>Method:</strong> {result.method}</p>
            <p>
              <strong>Original script:</strong>{' '}
              {result.detected_scripts.original}
            </p>
            <p>
              <strong>Candidate script:</strong>{' '}
              {result.detected_scripts.candidate}
            </p>
          </div>

          {result.transliteration_evidence && (
            <div className="result-evidence">
              <strong>Cross-script transliteration evidence</strong>

              <p>
                <strong>Scheme:</strong>{' '}
                {result.transliteration_evidence.transliteration_scheme}
              </p>

              <p>
                <strong>Source script:</strong>{' '}
                {result.transliteration_evidence.source_script}
              </p>

              <p>
                <strong>Target script:</strong>{' '}
                {result.transliteration_evidence.target_script}
              </p>

              <p>
                <strong>Generated transliteration:</strong>{' '}
                {result.transliteration_evidence.transliterated_name}
              </p>

              <p>
                <strong>Best matching candidate:</strong>{' '}
                {result.transliteration_evidence.matched_candidate}
              </p>

              <p>
                <strong>Transliteration similarity:</strong>{' '}
                {result.transliteration_evidence.similarity_score}%
              </p>
              <p>
                This percentage measures spelling similarity, not confidence
                that both names identify the same person.
              </p>
              {result.transliteration_evidence.candidate_generation_truncated && (
                <p>
                  Candidate generation reached its limit. Other possible
                  spellings may not have been evaluated.
                </p>
              )}
            </div>
          )}

          {!result.transliteration_evidence && (
            <div className="result-evidence">
              <strong>Cross-script evidence</strong>
              <p>
                Transliteration was not applied to this name pair.
              </p>
            </div>
          )}

          <div className="result-reason">
            <strong>Screening explanation</strong>
            {result.reasons.map((reason) => (
              <p key={reason}>{reason}</p>
            ))}
          </div>

          <div className="analysis-section">
            <span className="eyebrow">SCRIPT DETECTION</span>
            <h3>Detected writing systems</h3>

            <div className="evidence-group">
              <p><strong>Original name:</strong> {result.detected_scripts.original}</p>
              <p><strong>Candidate name:</strong> {result.detected_scripts.candidate}</p>
            </div>

            {result.transliteration_evidence && (
              <>
                <span className="eyebrow">TRANSLITERATION EVIDENCE</span>
                <div className="evidence-group">
                  <p>
                    <strong>Transliteration:</strong>{' '}
                    {result.transliteration_evidence.transliterated_name}
                  </p>
                  <p>
                    <strong>Matched candidate:</strong>{' '}
                    {result.transliteration_evidence.matched_candidate}
                  </p>
                  <p>
                    <strong>Script direction:</strong>{' '}
                    {result.transliteration_evidence.source_script} →{' '}
                    {result.transliteration_evidence.target_script}
                  </p>
                  <p>
                    <strong>Scheme:</strong>{' '}
                    {result.transliteration_evidence.transliteration_scheme}
                  </p>
                  <p>
                    <strong>Transliteration similarity:</strong>{' '}
                    {result.transliteration_evidence.similarity_score}%
                  </p>
                  <p>
                    <strong>Candidate generation limited:</strong>{' '}
                    {result.transliteration_evidence.candidate_generation_truncated
                      ? 'Yes'
                      : 'No'}
                  </p>
                </div>
              </>
            )}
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

          <div className="assessment-card">
            <span className="eyebrow">MATCHING ASSESSMENT</span>
            <h3>Review guidance</h3>
            <p>{getReviewGuidance()}</p>
            <p>{explanation.explanation}</p>
          </div>

          <p className="result-disclaimer">
            Similarity, transliteration, and rule-based analysis are supporting
            evidence only. They do not establish identity or prove fraud. Human
            review is required before making an identity decision or taking action.
          </p>
        </div>
      )}
    </section>
  )
}

export default NameScreeningForm
