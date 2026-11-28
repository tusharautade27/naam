import { useEffect, useState } from 'react'
import './EvaluationDashboard.css'
import './Workbench.css'
import { fetchEvaluation } from '../api'
import type {
  ComprehensiveEvaluationResponse,
  EvaluationReport,
  EvaluationResponse,
} from '../types'

function percent(value: number): string {
  return `${(value * 100).toFixed(1)}%`
}

function metric(value: number, defined: boolean): string {
  return defined ? value.toFixed(2) : 'n/a'
}

function ReportTable({ title, report }: { title: string; report: EvaluationReport }) {
  const rows = [
    ...Object.entries(report.by_category),
    ['Overall', report.overall] as const,
  ]

  return (
    <div className="eval-report">
      <h3>{title}</h3>
      <div className="eval-stats">
        <div><strong>{report.overall.total}</strong><span>Pairs</span></div>
        <div>
          <strong>{percent(report.overall.automatic_coverage)}</strong>
          <span>Automatic coverage</span>
        </div>
        <div>
          <strong>{percent(report.overall.manual_review_rate)}</strong>
          <span>Manual review</span>
        </div>
        <div>
          <strong>
            {report.overall.false_positive} / {report.overall.false_negative}
          </strong>
          <span>False pos. / neg.</span>
        </div>
      </div>

      <div className="eval-table-wrap">
        <table className="eval-table">
          <thead>
            <tr>
              <th>Category</th>
              <th>Total</th>
              <th>Review</th>
              <th>FP</th>
              <th>FN</th>
              <th>Precision</th>
              <th>Recall</th>
              <th>F1</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(([name, m]) => {
              const hasPositive = m.true_positive + m.false_positive > 0
              const hasRelevant = m.true_positive + m.false_negative > 0
              return (
                <tr key={name}>
                  <th scope="row">{name.replaceAll('_', ' ')}</th>
                  <td>{m.total}</td>
                  <td>{m.manual_review}</td>
                  <td>{m.false_positive}</td>
                  <td>{m.false_negative}</td>
                  <td>{metric(m.precision, hasPositive)}</td>
                  <td>{metric(m.recall, hasRelevant)}</td>
                  <td>{metric(m.f1_score, hasPositive && hasRelevant)}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function EvaluationDashboard({
  comprehensive,
}: {
  comprehensive: ComprehensiveEvaluationResponse | null
}) {
  const [data, setData] = useState<EvaluationResponse | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [scriptFilter, setScriptFilter] = useState('')

  useEffect(() => {
    let cancelled = false

    fetchEvaluation()
      .then((response) => {
        if (!cancelled) setData(response)
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : 'Unable to load evaluation.',
          )
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [])

  const proposedScriptPairs = Object.entries(
    comprehensive?.baselines_test.methods.proposed_naam?.by_script_pair ?? {},
  ).filter(([sp]) => sp.toLowerCase().includes(scriptFilter.trim().toLowerCase()))

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 22 }}>
      {comprehensive && (
        <section className="wb-card">
          <div className="wb-header">
            <div>
              <span className="eyebrow">NAME ATLAS · SIX-SCRIPT BENCHMARK</span>
              <h3>Baselines, Cross-Script Retriever &amp; Performance</h3>
              <p>{comprehensive.governance_notice}</p>
            </div>
          </div>

          <div className="wb-grid-4">
            <div className="wb-stat">
              <strong>{comprehensive.dataset_statistics.total_pairs}</strong>
              <span>
                Name Atlas pairs ({comprehensive.dataset_statistics.unique_entities} entity clusters,{' '}
                {comprehensive.dataset_statistics.leakage_check.train_test_overlap} leakage)
              </span>
            </div>
            <div className="wb-stat">
              <strong>
                {comprehensive.baselines_test.methods.proposed_naam?.overall.f1.toFixed(3)}
              </strong>
              <span>Proposed NAAM test F1 (6 scripts)</span>
            </div>
            <div className="wb-stat">
              <strong>
                {percent(comprehensive.retriever_trained_test.recall_at_10)}
              </strong>
              <span>
                Retriever Recall@10 (R@1 {percent(comprehensive.retriever_trained_test.recall_at_1)})
              </span>
            </div>
            <div className="wb-stat">
              <strong>{comprehensive.performance.p95_latency_ms} ms</strong>
              <span>
                P95 pair latency (${comprehensive.performance.cost_per_1000_checks_usd.toFixed(2)}/1k checks)
              </span>
            </div>
          </div>

          <h4 style={{ margin: '14px 0 10px' }}>7-Method Baseline Comparison (Held-out Test Split, n={comprehensive.baselines_test.total_pairs})</h4>
          <div className="wb-table-wrap">
            <table className="wb-table">
              <thead>
                <tr>
                  <th>Method</th>
                  <th>Coverage</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1</th>
                  <th>FP</th>
                  <th>FN</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(comprehensive.baselines_test.methods).map(([name, m]) => (
                  <tr key={name}>
                    <td>
                      <strong>{name.replaceAll('_', ' ')}</strong>
                    </td>
                    <td>{percent(m.overall.coverage)}</td>
                    <td>{m.overall.precision.toFixed(3)}</td>
                    <td>{m.overall.recall.toFixed(3)}</td>
                    <td>
                      <strong>{m.overall.f1.toFixed(3)}</strong>
                    </td>
                    <td>{m.overall.false_positive}</td>
                    <td>{m.overall.false_negative}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h4 style={{ margin: '20px 0 10px' }}>
            Cross-Script Retriever ({comprehensive.retriever_trained_test.index_backend})
          </h4>
          <div className="wb-table-wrap">
            <table className="wb-table">
              <thead>
                <tr>
                  <th>Model Variant</th>
                  <th>Status</th>
                  <th>Recall@1</th>
                  <th>Recall@5</th>
                  <th>Recall@10</th>
                  <th>MRR</th>
                  <th>P95 Latency</th>
                </tr>
              </thead>
              <tbody>
                {[
                  ['Untrained char/phonetic baseline', comprehensive.retriever_untrained_test],
                  ['Trained contrastive projection', comprehensive.retriever_trained_test],
                ].map(([label, r]) => {
                  const row = r as ComprehensiveEvaluationResponse['retriever_trained_test']
                  return (
                    <tr key={String(label)}>
                      <td>{String(label)}</td>
                      <td>
                        <span className="wb-badge">{row.model_status.replaceAll('_', ' ')}</span>
                      </td>
                      <td>{percent(row.recall_at_1)}</td>
                      <td>{percent(row.recall_at_5)}</td>
                      <td>{percent(row.recall_at_10)}</td>
                      <td>{row.mrr.toFixed(3)}</td>
                      <td>{row.p95_latency_ms} ms</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          <div className="wb-toolbar" style={{ marginTop: 20 }}>
            <h4 style={{ margin: 0 }}>Proposed NAAM Performance by Script Pair</h4>
            <input
              className="wb-input"
              style={{ maxWidth: 240 }}
              placeholder="Filter script pair (e.g. Arabic, Han)…"
              value={scriptFilter}
              onChange={(e) => setScriptFilter(e.target.value)}
            />
          </div>
          <div className="wb-table-wrap">
            <table className="wb-table">
              <thead>
                <tr>
                  <th>Script Pair</th>
                  <th>Total</th>
                  <th>TP</th>
                  <th>TN</th>
                  <th>FP</th>
                  <th>FN</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1</th>
                </tr>
              </thead>
              <tbody>
                {proposedScriptPairs.map(([sp, s]) => (
                  <tr key={sp}>
                    <td>
                      <strong>{sp}</strong>
                    </td>
                    <td>{s.total}</td>
                    <td>{s.true_positive}</td>
                    <td>{s.true_negative}</td>
                    <td>{s.false_positive}</td>
                    <td>{s.false_negative}</td>
                    <td>{s.precision.toFixed(3)}</td>
                    <td>{s.recall.toFixed(3)}</td>
                    <td>
                      <strong>{s.f1.toFixed(3)}</strong>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="wb-subpanel">
            <h4>Explanation Quality &amp; Runtime Notes</h4>
            <p style={{ fontSize: 12, margin: 0, color: '#c4c3de', lineHeight: 1.7 }}>
              Audited {comprehensive.explanation_quality.samples_audited} test pairs:
              schema completeness{' '}
              <strong>{percent(comprehensive.explanation_quality.schema_completeness_rate)}</strong> ·
              mandatory manual-review compliance{' '}
              <strong>{percent(comprehensive.explanation_quality.manual_review_compliance_rate)}</strong> ·{' '}
              {comprehensive.performance.cost_note}
            </p>
          </div>
        </section>
      )}

      <section className="eval-card">
        <div className="eval-notice" role="note">
          <strong>Legacy Synthetic Evaluation (PR 1–6 Regression Benchmark).</strong>{' '}
          {data?.benchmark.label_notice ??
            'Labels are synthetic assumed labels, not verified identity ground truth.'}
        </div>

        {loading && <p className="eval-state">Loading evaluation…</p>}

        {error && (
          <div className="result-error" role="alert">
            {error}
          </div>
        )}

        {data && (
          <>
            <p className="eval-explainer">
              Precision, recall and F1 cover only pairs classified automatically.
              Pairs sent to manual review are counted separately.
            </p>
            <ReportTable title="Benchmark (150 synthetic pairs)" report={data.benchmark} />
            <ReportTable
              title="Supplementary (order, punctuation, multi-part, mixed script)"
              report={data.supplementary}
            />
          </>
        )}
      </section>
    </div>
  )
}

export default EvaluationDashboard
