import { useState, type FormEvent } from 'react'
import './NameScreeningForm.css'
import './Workbench.css'
import { analyzeNames, investigateNames, updateReviewStatus } from '../api'
import type {
  ExplanationResult,
  InvestigateResponse,
  PartPair,
  ScreeningResult,
} from '../types'

const MAX_NAME_LENGTH = 200

const EXAMPLES = [
  { label: 'Latin ↔ Devanagari', original: 'Rahul Sharma', candidate: 'राहुल शर्मा', dob1: '1985-09-14', dob2: '1985-09-14', loc1: 'India', loc2: 'India' },
  { label: 'Latin ↔ Arabic', original: 'Muhammad Ali', candidate: 'محمد علي', dob1: '', dob2: '', loc1: '', loc2: '' },
  { label: 'Latin ↔ Cyrillic', original: 'Ivan Petrov', candidate: 'Иван Петров', dob1: '', dob2: '', loc1: '', loc2: '' },
  { label: 'Latin ↔ Han', original: 'Zhang Wei', candidate: '张伟', dob1: '', dob2: '', loc1: '', loc2: '' },
  { label: 'Latin ↔ Tamil', original: 'Suresh Krishnan', candidate: 'சுரேஷ் கிருஷ்ணன்', dob1: '', dob2: '', loc1: '', loc2: '' },
  { label: 'Homoglyph attack', original: 'Rahul Sharma', candidate: 'Rаhul Shаrma', dob1: '', dob2: '', loc1: '', loc2: '' },
  { label: 'Reverse + order', original: 'शर्मा राहुल', candidate: 'Rahul Sharma', dob1: '', dob2: '', loc1: '', loc2: '' },
]

const STATUS_LABELS: Record<PartPair['status'], string> = {
  exact: 'Exact',
  transliteration_match: 'Transliteration match',
  similar: 'Similar spelling',
  transliteration_similar: 'Partial transliteration',
  initial_match: 'Initial expansion',
}

function validateName(value: string, label: string): string {
  if (!value.trim()) return `${label} is required.`
  if (value.length > MAX_NAME_LENGTH) {
    return `${label} must be at most ${MAX_NAME_LENGTH} characters.`
  }
  if (!/[\p{L}\p{N}]/u.test(value)) {
    return `${label} must contain at least one letter or number.`
  }
  return ''
}

function NameScreeningForm() {
  const [originalName, setOriginalName] = useState('')
  const [candidateName, setCandidateName] = useState('')
  const [showMetadata, setShowMetadata] = useState(false)
  const [originalDob, setOriginalDob] = useState('')
  const [candidateDob, setCandidateDob] = useState('')
  const [originalLocation, setOriginalLocation] = useState('')
  const [candidateLocation, setCandidateLocation] = useState('')
  const [candidateAlias, setCandidateAlias] = useState('')

  const [result, setResult] = useState<ScreeningResult | null>(null)
  const [explanation, setExplanation] = useState<ExplanationResult | null>(null)
  const [investigation, setInvestigation] = useState<InvestigateResponse | null>(null)
  const [reviewStatus, setReviewStatus] = useState('pending_review')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const [fieldErrors, setFieldErrors] = useState({ original: '', candidate: '' })

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setResult(null)
    setExplanation(null)
    setInvestigation(null)
    setError('')

    const errors = {
      original: validateName(originalName, 'Original name'),
      candidate: validateName(candidateName, 'Candidate name'),
    }
    setFieldErrors(errors)
    if (errors.original || errors.candidate) return

    setLoading(true)

    try {
      const [legacyData, advData] = await Promise.all([
        analyzeNames(originalName, candidateName),
        investigateNames({
          original_name: originalName,
          candidate_name: candidateName,
          original_dob: originalDob.trim() || undefined,
          candidate_dob: candidateDob.trim() || undefined,
          original_location: originalLocation.trim() || undefined,
          candidate_location: candidateLocation.trim() || undefined,
          candidate_aliases: candidateAlias.trim()
            ? candidateAlias.split(',').map((s) => s.trim()).filter(Boolean)
            : [],
        }),
      ])
      setResult(legacyData.screening)
      setExplanation(legacyData.explanation)
      setInvestigation(advData)
      setReviewStatus(advData.review_status || 'pending_review')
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

  function applyExample(ex: (typeof EXAMPLES)[number]) {
    setOriginalName(ex.original)
    setCandidateName(ex.candidate)
    setOriginalDob(ex.dob1)
    setCandidateDob(ex.dob2)
    setOriginalLocation(ex.loc1)
    setCandidateLocation(ex.loc2)
    if (ex.dob1 || ex.loc1) setShowMetadata(true)
    setFieldErrors({ original: '', candidate: '' })
    setResult(null)
    setExplanation(null)
    setInvestigation(null)
    setError('')
  }

  async function handleReviewStatusChange(nextStatus: string) {
    setReviewStatus(nextStatus)
    if (!investigation) return
    const caseKey = `${investigation.screening.original_name}::${investigation.screening.candidate_name}`
    try {
      await updateReviewStatus({ case_key: caseKey, status: nextStatus })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save review status.')
    }
  }

  const activeScreening = investigation?.screening ?? null

  return (
    <section className="screening-card">
      <div className="card-heading">
        <span className="eyebrow">SIX-SCRIPT PAIR SCREENING · LINGUIST + ADJUDICATOR</span>
        <h2>Compare two names</h2>
        <p>
          Screen across Latin, Devanagari, Tamil, Arabic, Cyrillic, and Han with
          transliteration evidence, cultural name-structure parsing, and Adjudicator
          counterfactual checks.
        </p>
      </div>

      <div className="example-row" aria-label="Example screening cases">
        <span className="example-label">Try an example</span>
        {EXAMPLES.map((example) => (
          <button
            key={example.label}
            type="button"
            className="example-chip"
            onClick={() => applyExample(example)}
          >
            {example.label}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit} noValidate>
        <div className="form-group">
          <label htmlFor="original-name">Original name</label>
          <input
            id="original-name"
            value={originalName}
            onChange={(event) => {
              setOriginalName(event.target.value)
              setFieldErrors((previous) => ({ ...previous, original: '' }))
            }}
            aria-invalid={fieldErrors.original ? true : undefined}
            aria-describedby="original-name-hint"
            placeholder="Enter original name in any of the 6 scripts"
            maxLength={MAX_NAME_LENGTH}
          />
          <span
            id="original-name-hint"
            className={fieldErrors.original ? 'field-hint field-hint-error' : 'field-hint'}
          >
            {fieldErrors.original || `${originalName.length}/${MAX_NAME_LENGTH}`}
          </span>
        </div>

        <div className="form-group">
          <label htmlFor="candidate-name">Candidate name</label>
          <input
            id="candidate-name"
            value={candidateName}
            onChange={(event) => {
              setCandidateName(event.target.value)
              setFieldErrors((previous) => ({ ...previous, candidate: '' }))
            }}
            aria-invalid={fieldErrors.candidate ? true : undefined}
            aria-describedby="candidate-name-hint"
            placeholder="Enter candidate name in any of the 6 scripts"
            maxLength={MAX_NAME_LENGTH}
          />
          <span
            id="candidate-name-hint"
            className={fieldErrors.candidate ? 'field-hint field-hint-error' : 'field-hint'}
          >
            {fieldErrors.candidate || `${candidateName.length}/${MAX_NAME_LENGTH}`}
          </span>
        </div>

        <div style={{ marginBottom: 14 }}>
          <button
            type="button"
            className="wb-btn-secondary"
            onClick={() => setShowMetadata((v) => !v)}
          >
            {showMetadata
              ? 'Hide optional Adjudicator metadata (DOB, location, aliases)'
              : '+ Add optional Adjudicator metadata (DOB, location, aliases)'}
          </button>
        </div>

        {showMetadata && (
          <div className="wb-subpanel" style={{ marginBottom: 16 }}>
            <div className="wb-grid-2">
              <div className="wb-field">
                <label htmlFor="orig-dob">Original DOB (optional)</label>
                <input
                  id="orig-dob"
                  className="wb-input"
                  value={originalDob}
                  onChange={(e) => setOriginalDob(e.target.value)}
                  placeholder="YYYY-MM-DD"
                />
              </div>
              <div className="wb-field">
                <label htmlFor="cand-dob">Candidate DOB (optional)</label>
                <input
                  id="cand-dob"
                  className="wb-input"
                  value={candidateDob}
                  onChange={(e) => setCandidateDob(e.target.value)}
                  placeholder="YYYY-MM-DD"
                />
              </div>
              <div className="wb-field">
                <label htmlFor="orig-loc">Original Location (optional)</label>
                <input
                  id="orig-loc"
                  className="wb-input"
                  value={originalLocation}
                  onChange={(e) => setOriginalLocation(e.target.value)}
                  placeholder="e.g. India"
                />
              </div>
              <div className="wb-field">
                <label htmlFor="cand-loc">Candidate Location (optional)</label>
                <input
                  id="cand-loc"
                  className="wb-input"
                  value={candidateLocation}
                  onChange={(e) => setCandidateLocation(e.target.value)}
                  placeholder="e.g. India"
                />
              </div>
            </div>
            <div className="wb-field" style={{ marginTop: 10 }}>
              <label htmlFor="cand-alias">Candidate Aliases (comma-separated, optional)</label>
              <input
                id="cand-alias"
                className="wb-input"
                value={candidateAlias}
                onChange={(e) => setCandidateAlias(e.target.value)}
                placeholder="e.g. R. Sharma, Sharma Rahul"
              />
            </div>
          </div>
        )}

        <div className="script-detection-note">
          <strong>Six-script detection &amp; homoglyph defense</strong>
          <p>
            Automatically detects Latin, Devanagari, Tamil, Arabic, Cyrillic, Han,
            and mixed-script homoglyphs, routing every alert through human review.
          </p>
        </div>
        <button
          type="submit"
          aria-busy={loading}
          className="screening-button"
          disabled={loading}
        >
          {loading ? 'Analyzing names…' : 'Run name screening'}
        </button>
      </form>

      {error && (
        <div className="result-error" role="alert">
          {error}
        </div>
      )}

      {!result && !error && !loading && (
        <p className="empty-state">
          Enter two names, or pick an example across any of the 6 scripts, to see
          similarity scores, Linguist structure analysis, and Adjudicator evidence.
        </p>
      )}

      {result && explanation && activeScreening && investigation && (
        <div className="result-panel" aria-live="polite">
          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: 12, alignItems: 'center' }}>
            <div>
              <span className="eyebrow">SCREENING RESULT</span>
              <h3 style={{ marginBottom: 4 }}>
                {activeScreening.verdict.replaceAll('_', ' ').toUpperCase()}
              </h3>
            </div>
            <div style={{ minWidth: 200 }}>
              <label htmlFor="pair-review-status" style={{ display: 'block', fontSize: 11, color: '#9c9bb9', marginBottom: 4 }}>
                Human-review status
              </label>
              <select
                id="pair-review-status"
                className="wb-select"
                value={reviewStatus}
                onChange={(e) => handleReviewStatusChange(e.target.value)}
              >
                <option value="pending_review">Pending review</option>
                <option value="escalated">Escalated</option>
                <option value="confirmed_review">Confirmed (human)</option>
                <option value="cleared_by_reviewer">Cleared (false positive)</option>
              </select>
            </div>
          </div>

          <div className="score">
            <strong>{activeScreening.similarity_score}%</strong>
            <span>
              Six-script similarity · Retriever cosine:{' '}
              {(investigation.embedding_cosine * 100).toFixed(0)}%
            </span>
          </div>

          {activeScreening.homoglyph_detected && (
            <div className="wb-warning" role="alert">
              <strong>Security Alert — Mixed-Script Homoglyph Detected:</strong>{' '}
              Lookalike characters (raw scripts: {activeScreening.detected_scripts.raw_original} /{' '}
              {activeScreening.detected_scripts.raw_candidate}) were folded for comparison.
            </div>
          )}

          <div className="result-detail">
            <p><strong>Original:</strong> {activeScreening.original_name}</p>
            <p><strong>Candidate:</strong> {activeScreening.candidate_name}</p>
            <p><strong>Normalized original:</strong> {activeScreening.normalized_original}</p>
            <p><strong>Normalized candidate:</strong> {activeScreening.normalized_candidate}</p>
            <p>
              <strong>Detected scripts (6-script):</strong>{' '}
              {activeScreening.detected_scripts.original} ↔{' '}
              {activeScreening.detected_scripts.candidate}
            </p>
          </div>

          {activeScreening.transliteration_evidence && (
            <div className="result-evidence">
              <strong>Cross-script transliteration evidence</strong>
              <p>
                <strong>Schemes:</strong>{' '}
                {activeScreening.transliteration_evidence.schemes.join(', ')}
              </p>
              <p>
                <strong>Romanized original:</strong>{' '}
                {activeScreening.transliteration_evidence.romanized_original}
              </p>
              <p>
                <strong>Romanized candidate:</strong>{' '}
                {activeScreening.transliteration_evidence.romanized_candidate}
              </p>
              <p>
                <strong>Transliteration similarity:</strong>{' '}
                {activeScreening.transliteration_evidence.similarity_score}%
              </p>
            </div>
          )}

          <div className="analysis-section">
            <span className="eyebrow">EXPLAINABLE PART ALIGNMENT</span>
            <h3>Name comparison evidence</h3>

            {activeScreening.alignment.pairs.length > 0 && (
              <div className="evidence-group">
                <strong>Name part alignment</strong>
                <div className="alignment-table" role="table">
                  {activeScreening.alignment.pairs.map((pair) => (
                    <div
                      className="alignment-row"
                      role="row"
                      key={`${pair.original_index}-${pair.candidate_index}`}
                    >
                      <span role="cell">
                        {pair.original_part} ↔ {pair.candidate_part}
                      </span>
                      <span role="cell" className="alignment-status">
                        {STATUS_LABELS[pair.status] ?? pair.status} · {pair.similarity_score}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="evidence-group">
              <strong>Missing / additional parts</strong>
              <p>
                Missing from candidate: {activeScreening.alignment.unmatched_original.join(', ') || 'None'} ·
                Additional in candidate: {activeScreening.alignment.unmatched_candidate.join(', ') || 'None'}
              </p>
            </div>
            <div className="evidence-group">
              <strong>Name order changed</strong>
              <p>{activeScreening.alignment.order_changed ? 'Yes' : 'No'}</p>
            </div>
          </div>

          <div className="analysis-section">
            <span className="eyebrow">LINGUIST AGENT</span>
            <h3>Cultural &amp; structural name parsing</h3>
            <div className="wb-grid-2">
              <div className="wb-subpanel" style={{ marginTop: 0 }}>
                <h4>Original: {investigation.linguist.original.input_name}</h4>
                <p style={{ fontSize: 12, margin: '4px 0' }}>
                  <strong>Script:</strong> {investigation.linguist.original.detected_script} ·{' '}
                  <strong>Convention:</strong> {investigation.linguist.original.naming_convention.replaceAll('_', ' ')}
                </p>
                <p style={{ fontSize: 12, margin: '4px 0' }}>
                  <strong>Parts:</strong> {investigation.linguist.original.parts.join(' | ')}
                </p>
                <ul className="wb-list">
                  {investigation.linguist.original.explanations.map((ex, i) => (
                    <li key={i}>{ex}</li>
                  ))}
                </ul>
              </div>
              <div className="wb-subpanel" style={{ marginTop: 0 }}>
                <h4>Candidate: {investigation.linguist.candidate.input_name}</h4>
                <p style={{ fontSize: 12, margin: '4px 0' }}>
                  <strong>Script:</strong> {investigation.linguist.candidate.detected_script} ·{' '}
                  <strong>Convention:</strong> {investigation.linguist.candidate.naming_convention.replaceAll('_', ' ')}
                </p>
                <p style={{ fontSize: 12, margin: '4px 0' }}>
                  <strong>Parts:</strong> {investigation.linguist.candidate.parts.join(' | ')}
                </p>
                <ul className="wb-list">
                  {investigation.linguist.candidate.explanations.map((ex, i) => (
                    <li key={i}>{ex}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          <div className="assessment-card">
            <span className="eyebrow">ADJUDICATOR AGENT · HUMAN APPROVAL MANDATORY</span>
            <h3>
              {investigation.verdict.replaceAll('_', ' ').toUpperCase()} · Heuristic
              confidence {(investigation.confidence * 100).toFixed(1)}%
            </h3>
            <div className="wb-grid-2" style={{ marginTop: 10 }}>
              <div>
                <strong>Supporting Evidence</strong>
                <ul className="wb-list">
                  {investigation.supporting_evidence.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
                <strong style={{ display: 'block', marginTop: 8 }}>Missing Information</strong>
                <ul className="wb-list">
                  {investigation.missing_information.length > 0 ? (
                    investigation.missing_information.map((m, i) => <li key={i}>{m}</li>)
                  ) : (
                    <li>All supplied metadata fields checked.</li>
                  )}
                </ul>
              </div>
              <div>
                <strong>Conflicting Evidence</strong>
                <ul className="wb-list">
                  {investigation.conflicting_evidence.length > 0 ? (
                    investigation.conflicting_evidence.map((c, i) => <li key={i}>{c}</li>)
                  ) : (
                    <li>No conflicting evidence observed.</li>
                  )}
                </ul>
                <strong style={{ display: 'block', marginTop: 8 }}>Counterfactual Checks</strong>
                <ul className="wb-list">
                  {investigation.counterfactual_checks.map((cf, i) => (
                    <li key={i}>{cf}</li>
                  ))}
                </ul>
              </div>
            </div>
            <p style={{ marginTop: 12 }}>{investigation.review_guidance}</p>
          </div>

          <p className="result-disclaimer">
            Similarity, transliteration, and agent analysis are supporting evidence
            only. They do not establish identity or prove sanctions matches. Human
            approval is mandatory before taking action.
          </p>
        </div>
      )}
    </section>
  )
}

export default NameScreeningForm
