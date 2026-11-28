import { useState, type FormEvent } from 'react'
import './Workbench.css'
import { runAdversaryOnName } from '../api'
import type { ComprehensiveEvaluationResponse, SingleAdversaryResponse } from '../types'

function pct(v: number): string {
  return `${(v * 100).toFixed(1)}%`
}

function AdversaryDashboard({
  report,
}: {
  report: ComprehensiveEvaluationResponse | null
}) {
  const [inputName, setInputName] = useState('Rahul Sharma')
  const [liveResult, setLiveResult] = useState<SingleAdversaryResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleRun(e: FormEvent) {
    e.preventDefault()
    setError('')
    if (!inputName.trim()) {
      setError('Enter a name to generate 12 adversarial attacks.')
      return
    }
    setLoading(true)
    try {
      const res = await runAdversaryOnName(inputName.trim())
      setLiveResult(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Adversarial test failed.')
    } finally {
      setLoading(false)
    }
  }

  const adv = report?.adversary_red_team

  return (
    <section className="wb-card">
      <div className="wb-header">
        <div>
          <span className="eyebrow">RED TEAM · ADVERSARIAL ROBUSTNESS</span>
          <h3>Adversary Agent &amp; Hardening Evaluation</h3>
          <p>
            Evaluates 12 adversarial evasion vectors including Unicode confusables,
            Cyrillic homoglyphs, dropped/added parts, and cross-script mixing.
          </p>
        </div>
      </div>

      <div className="wb-warning" role="note">
        <strong>Human Validation Gate:</strong> Adversarial lookalikes are never
        auto-labeled as genuine identity matches. Human validation is required
        before adding attack variants to training splits.
      </div>

      <form onSubmit={handleRun} className="wb-form-row">
        <div className="wb-field">
          <label htmlFor="adv-name">Test 12 live adversarial attacks on any name</label>
          <input
            id="adv-name"
            className="wb-input"
            value={inputName}
            onChange={(e) => setInputName(e.target.value)}
            placeholder="e.g. Rahul Sharma, Muhammad Ali, Elena Volkova"
          />
        </div>
        <button type="submit" className="wb-btn" disabled={loading}>
          {loading ? 'Generating attacks…' : 'Run Red-Team Probe'}
        </button>
      </form>

      {error && (
        <div className="result-error" role="alert">
          {error}
        </div>
      )}

      {liveResult && (
        <div className="wb-subpanel" style={{ marginBottom: 20 }}>
          <h4>
            Live Probe for "{liveResult.input_name}" — Before ASR:{' '}
            {pct(liveResult.before_asr)} → After Hardening ASR:{' '}
            {pct(liveResult.after_asr)}
          </h4>
          <div className="wb-table-wrap">
            <table className="wb-table">
              <thead>
                <tr>
                  <th>Attack Category</th>
                  <th>Perturbed Input</th>
                  <th>Before Score</th>
                  <th>After Score / Verdict</th>
                  <th>Homoglyph Flag</th>
                  <th>Validation Status</th>
                </tr>
              </thead>
              <tbody>
                {liveResult.attacks.map((a) => (
                  <tr key={a.category}>
                    <td>{a.category.replaceAll('_', ' ')}</td>
                    <td>
                      <code>{a.attacked}</code>
                    </td>
                    <td>
                      {a.before_score}%{' '}
                      <span className={`wb-badge ${a.before_evaded ? 'wb-badge-alert' : 'wb-badge-good'}`}>
                        {a.before_evaded ? 'Evaded' : 'Caught'}
                      </span>
                    </td>
                    <td>
                      {a.after_score}% ({a.after_verdict.replaceAll('_', ' ')})
                      {' '}
                      <span className={`wb-badge ${a.after_evaded ? 'wb-badge-alert' : 'wb-badge-good'}`}>
                        {a.after_evaded ? 'Evaded' : 'Defended'}
                      </span>
                    </td>
                    <td>{a.homoglyph_detected ? 'Detected' : '—'}</td>
                    <td>{a.human_validation_status.replaceAll('_', ' ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {adv && (
        <>
          <div className="wb-grid-4">
            <div className="wb-stat">
              <strong>{adv.total_attacks}</strong>
              <span>Held-out test attacks</span>
            </div>
            <div className="wb-stat">
              <strong>{pct(adv.overall_before_asr)}</strong>
              <span>Baseline ASR (before)</span>
            </div>
            <div className="wb-stat">
              <strong>{pct(adv.overall_after_asr)}</strong>
              <span>Hardened ASR (after)</span>
            </div>
            <div className="wb-stat">
              <strong>
                {pct(adv.retraining_cycle.retriever_top10_recall_after)}
              </strong>
              <span>
                Retrained Retriever Top-10 Recall ({adv.retraining_cycle.train_attack_pairs_human_validated} human-validated train pairs)
              </span>
            </div>
          </div>

          <div className="wb-table-wrap">
            <table className="wb-table">
              <thead>
                <tr>
                  <th>Category</th>
                  <th>Cases</th>
                  <th>Before ASR</th>
                  <th>After ASR</th>
                  <th>Sample Defended / Evaded Case</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(adv.by_category).map(([cat, stats]) => {
                  const sample =
                    stats.successful_examples[0] ?? stats.unsuccessful_examples[0]
                  return (
                    <tr key={cat}>
                      <td>{cat.replaceAll('_', ' ')}</td>
                      <td>{stats.total}</td>
                      <td>{pct(stats.before_asr)}</td>
                      <td>
                        <span
                          className={`wb-badge ${
                            stats.after_asr === 0 ? 'wb-badge-good' : 'wb-badge-warn'
                          }`}
                        >
                          {pct(stats.after_asr)}
                        </span>
                      </td>
                      <td>
                        {sample ? (
                          <span style={{ fontSize: 11 }}>
                            <code>{sample.original}</code> →{' '}
                            <code>{sample.attacked}</code> ({sample.after_score}%{' '}
                            {sample.after_verdict})
                          </span>
                        ) : (
                          '—'
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  )
}

export default AdversaryDashboard
