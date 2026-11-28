import { useEffect, useState } from 'react'
import NameScreeningForm from './components/NameScreeningForm'
import WatchlistWorkbench from './components/WatchlistWorkbench'
import BulkScreeningPanel from './components/BulkScreeningPanel'
import EvaluationDashboard from './components/EvaluationDashboard'
import AdversaryDashboard from './components/AdversaryDashboard'
import AuditDashboard from './components/AuditDashboard'
import { fetchComprehensiveEvaluation } from './api'
import type { ComprehensiveEvaluationResponse } from './types'
import './App.css'
import './components/Workbench.css'

type ActiveView =
  | 'pair'
  | 'watchlist'
  | 'bulk'
  | 'evaluation'
  | 'adversary'
  | 'audit'

const NAV_ITEMS: { id: ActiveView; label: string; icon: string }[] = [
  { id: 'pair', label: 'Pair screening', icon: '⌕' },
  { id: 'watchlist', label: 'UN/OFAC watchlist', icon: '⚑' },
  { id: 'bulk', label: 'Bulk CSV', icon: '⇪' },
  { id: 'evaluation', label: 'Evaluation & baselines', icon: '▤' },
  { id: 'adversary', label: 'Adversary red team', icon: '⚡' },
  { id: 'audit', label: 'Risk & fairness audit', icon: '⚖' },
]

function App() {
  const [activeView, setActiveView] = useState<ActiveView>('pair')
  const [comprehensive, setComprehensive] =
    useState<ComprehensiveEvaluationResponse | null>(null)
  const [riskAlpha, setRiskAlpha] = useState<number>(0.15)
  const [compError, setCompError] = useState('')

  useEffect(() => {
    let cancelled = false
    fetchComprehensiveEvaluation(riskAlpha)
      .then((res) => {
        if (!cancelled) {
          setComprehensive(res)
          setCompError('')
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setCompError(
            err instanceof Error ? err.message : 'Unable to load comprehensive metrics.',
          )
        }
      })
    return () => {
      cancelled = true
    }
  }, [riskAlpha])

  const activeLabel = NAV_ITEMS.find((n) => n.id === activeView)?.label ?? 'Overview'

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a href="#overview" className="brand" onClick={() => setActiveView('pair')}>
          <span className="brand-symbol">N</span>
          <span>
            NAAM
            <small>IDENTITY INTELLIGENCE</small>
          </span>
        </a>

        <div className="sidebar-section">
          <span className="sidebar-label">WORKBENCH</span>
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`sidebar-link ${activeView === item.id ? 'active' : ''}`}
              style={{ width: '100%', background: activeView === item.id ? undefined : 'transparent', textAlign: 'left' }}
              onClick={() => setActiveView(item.id)}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className="status-dot" />
            <span>
              <strong>System ready</strong>
              <small>6-script local CPU engine</small>
            </span>
          </div>

          <div className="sidebar-version">NAAM · CAPSTONE 2026</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="breadcrumb-divider">/</span>
            <strong>{activeLabel}</strong>
          </div>

          <div className="topbar-right">
            <span className="topbar-status">
              <span className="status-dot" />
              HUMAN-IN-THE-LOOP
            </span>
            <div className="profile-avatar">N</div>
          </div>
        </header>

        <nav className="wb-mobile-nav" aria-label="Mobile navigation">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`wb-tab ${activeView === item.id ? 'active' : ''}`}
              onClick={() => setActiveView(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="dashboard-content" id="overview">
          <section className="hero-section">
            <div className="hero-copy">
              <div className="hero-badge">
                <span className="hero-badge-icon">✦</span>
                SIX-SCRIPT CROSS-LINGUAL SCREENING
              </div>

              <h1>
                Across scripts.
                <br />
                <span>Understand names.</span>
              </h1>

              <p>
                Latin, Devanagari, Tamil, Arabic, Cyrillic, and Han name screening
                with FAISS retrieval, Linguist &amp; Adjudicator agents, adversarial
                testing, and statistical risk &amp; fairness auditing.
              </p>

              <button
                type="button"
                className="hero-cta"
                onClick={() => setActiveView('watchlist')}
              >
                Screen UN/OFAC Watchlist
                <span>↗</span>
              </button>
            </div>

            <div className="hero-visual" aria-hidden="true">
              <div className="orb-glow" />
              <div className="orb-ring orb-ring-one" />
              <div className="orb-ring orb-ring-two" />
              <div className="orb-ring orb-ring-three" />

              <div className="ai-orb">
                <div className="orb-core">
                  <span>✳</span>
                </div>
              </div>

              <span className="orbit-label orbit-label-one">Aa</span>
              <span className="orbit-label orbit-label-two">अ</span>
              <span className="orbit-label orbit-label-three">文</span>
              <span className="orbit-label orbit-label-four">ع</span>

              <div className="visual-caption">
                <span className="status-dot" />
                6-SCRIPT INTELLIGENCE
              </div>
            </div>
          </section>

          <div className="wb-tabs" role="tablist" aria-label="Workbench views">
            {NAV_ITEMS.map((item) => (
              <button
                key={item.id}
                type="button"
                role="tab"
                aria-selected={activeView === item.id}
                className={`wb-tab ${activeView === item.id ? 'active' : ''}`}
                onClick={() => setActiveView(item.id)}
              >
                {item.icon} {item.label}
              </button>
            ))}
          </div>

          {compError && (
            <div className="result-error" role="alert" style={{ marginBottom: 16 }}>
              {compError}
            </div>
          )}

          {activeView === 'pair' && <NameScreeningForm />}
          {activeView === 'watchlist' && <WatchlistWorkbench />}
          {activeView === 'bulk' && <BulkScreeningPanel />}
          {activeView === 'evaluation' && (
            <EvaluationDashboard comprehensive={comprehensive} />
          )}
          {activeView === 'adversary' && (
            <AdversaryDashboard report={comprehensive} />
          )}
          {activeView === 'audit' && (
            <AuditDashboard
              report={comprehensive}
              alpha={riskAlpha}
              onAlphaChange={setRiskAlpha}
            />
          )}

          <footer className="app-footer">
            <span>NAAM · Multilingual Six-Script Name Matching &amp; Screening</span>
            <span>Human approval mandatory · No automated sanctions decisions</span>
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
