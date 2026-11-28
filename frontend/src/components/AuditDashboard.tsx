import './Workbench.css'
import type { ComprehensiveEvaluationResponse } from '../types'

function pct(v: number): string {
  return `${(v * 100).toFixed(1)}%`
}

function AuditDashboard({
  report,
  alpha,
  onAlphaChange,
}: {
  report: ComprehensiveEvaluationResponse | null
  alpha: number
  onAlphaChange: (nextAlpha: number) => void
}) {
  if (!report) {
    return (
      <section className="wb-card">
        <p className="eval-state">Loading statistical risk &amp; fairness audits…</p>
      </section>
    )
  }

  const rc = report.risk_control
  const fair = report.fairness_audit

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 22 }}>
      <section className="wb-card">
        <div className="wb-header">
          <div>
            <span className="eyebrow">CONFORMAL RISK CONTROL · AUDITOR</span>
            <h3>Statistical Missed-Match Risk Control</h3>
            <p>{rc.risk_definition}</p>
          </div>
          <div style={{ minWidth: 190 }}>
            <label htmlFor="risk-alpha-select" style={{ display: 'block', fontSize: 11, marginBottom: 4, color: '#b5b4d3' }}>
              Target risk level (α)
            </label>
            <select
              id="risk-alpha-select"
              className="wb-select"
              value={alpha}
              onChange={(e) => onAlphaChange(Number(e.target.value))}
            >
              <option value={0.05}>α = 0.05 (strict)</option>
              <option value={0.1}>α = 0.10</option>
              <option value={0.15}>α = 0.15 (default)</option>
              <option value={0.2}>α = 0.20</option>
            </select>
          </div>
        </div>

        <div className="wb-warning" role="note">
          <strong>Status: Preliminary Experimental (Not Certified).</strong>{' '}
          Calibrated on {rc.calibration_sample_size} synthetic positive pairs and
          evaluated on {rc.test_positive_sample_size} held-out positive pairs at{' '}
          {pct(rc.confidence_level)} confidence. Not a production compliance guarantee.
        </div>

        <div className="wb-grid-4">
          <div className="wb-stat">
            <strong>τ = {rc.selected_threshold}</strong>
            <span>Calibrated alert threshold</span>
          </div>
          <div className="wb-stat">
            <strong>{pct(rc.observed_miss_rate_test)}</strong>
            <span>Observed test FNR</span>
          </div>
          <div className="wb-stat">
            <strong>{pct(rc.clopper_pearson_ucb_test)}</strong>
            <span>95% Clopper-Pearson UCB</span>
          </div>
          <div className="wb-stat">
            <strong>{pct(rc.observed_false_alert_rate_test)}</strong>
            <span>
              Test FPR ({rc.manual_review_volume_test} manual reviews)
            </span>
          </div>
        </div>

        <div className="wb-table-wrap">
          <table className="wb-table">
            <thead>
              <tr>
                <th>Threshold τ</th>
                <th>Cal. FNR</th>
                <th>Cal. 95% UCB</th>
                <th>Test FNR</th>
                <th>Test 95% UCB</th>
                <th>Test FPR (False Alert)</th>
                <th>Manual Review Vol.</th>
              </tr>
            </thead>
            <tbody>
              {rc.threshold_sweep.map((row) => (
                <tr
                  key={row.threshold}
                  style={
                    row.threshold === rc.selected_threshold
                      ? { background: 'rgba(139, 92, 246, 0.18)' }
                      : undefined
                  }
                >
                  <td>
                    <strong>{row.threshold}</strong>
                    {row.threshold === rc.selected_threshold && ' ★'}
                  </td>
                  <td>{pct(row.cal_fnr)}</td>
                  <td>{pct(row.cal_cp_ucb)}</td>
                  <td>{pct(row.test_fnr)}</td>
                  <td>{pct(row.test_cp_ucb)}</td>
                  <td>{pct(row.test_fpr)}</td>
                  <td>
                    {row.manual_review_volume} ({pct(row.manual_review_rate)})
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="wb-grid-2" style={{ marginTop: 14 }}>
          <div className="wb-subpanel" style={{ marginTop: 0 }}>
            <h4>Assumptions</h4>
            <ul className="wb-list">
              {rc.assumptions.map((a, i) => (
                <li key={i}>{a}</li>
              ))}
            </ul>
          </div>
          <div className="wb-subpanel" style={{ marginTop: 0 }}>
            <h4>Limitations</h4>
            <ul className="wb-list">
              {rc.limitations.map((l, i) => (
                <li key={i}>{l}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="wb-card">
        <div className="wb-header">
          <div>
            <span className="eyebrow">FAIRNESS AUDITOR · GROUP DISPARITY</span>
            <h3>Fairness Audit Across Documented Origin Groups</h3>
            <p>{fair.mitigation_description}</p>
          </div>
        </div>

        <div className="wb-notice" role="note">
          <strong>Strict Fairness Governance:</strong> Origin metadata used in
          matching: <strong>{fair.origin_metadata_used_in_matching ? 'Yes' : 'No'}</strong> ·
          Ethnicity/religion inferred from names:{' '}
          <strong>{fair.ethnicity_or_religion_inferred ? 'Yes' : 'No'}</strong>.
          Used strictly for post-hoc disparity auditing.
        </div>

        <div className="wb-grid-4">
          <div className="wb-stat">
            <strong>{pct(fair.before_mitigation.fpr_gap)}</strong>
            <span>FPR gap (before mitigation)</span>
          </div>
          <div className="wb-stat">
            <strong>{pct(fair.after_mitigation.fpr_gap)}</strong>
            <span>FPR gap (after mitigation)</span>
          </div>
          <div className="wb-stat">
            <strong>{pct(fair.before_mitigation.fnr_gap)}</strong>
            <span>FNR gap (before mitigation)</span>
          </div>
          <div className="wb-stat">
            <strong>{pct(fair.after_mitigation.fnr_gap)}</strong>
            <span>FNR gap (after mitigation)</span>
          </div>
        </div>

        <div className="wb-table-wrap">
          <table className="wb-table">
            <thead>
              <tr>
                <th>Origin Group (Audit Only)</th>
                <th>Sample (Pos / Neg)</th>
                <th>Before FPR → After FPR</th>
                <th>After FPR 95% CI</th>
                <th>Before FNR → After FNR</th>
                <th>Review Rate</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(fair.after_mitigation.groups).map(([grp, g]) => {
                const b = fair.before_mitigation.groups[grp]
                return (
                  <tr key={grp}>
                    <td>
                      <strong>{grp.replaceAll('_', ' ')}</strong>
                    </td>
                    <td>
                      {g.sample_size} ({g.positive_count} / {g.negative_count})
                    </td>
                    <td>
                      {pct(b?.fpr ?? 0)} → <strong>{pct(g.fpr)}</strong>
                    </td>
                    <td>
                      [{pct(g.fpr_wilson_95_ci[0])}, {pct(g.fpr_wilson_95_ci[1])}]
                    </td>
                    <td>
                      {pct(b?.fnr ?? 0)} → <strong>{pct(g.fnr)}</strong>
                    </td>
                    <td>{pct(g.manual_review_rate)}</td>
                    <td>
                      <span
                        className={`wb-badge ${
                          g.insufficient_data_warning ? 'wb-badge-warn' : 'wb-badge-good'
                        }`}
                      >
                        {g.insufficient_data_warning ? 'Small sample warning' : 'Adequate'}
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        <div className="wb-subpanel">
          <h4>Statistical Uncertainty &amp; Limitations</h4>
          <ul className="wb-list">
            {fair.limitations.map((l, i) => (
              <li key={i}>{l}</li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  )
}

export default AuditDashboard
