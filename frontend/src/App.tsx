
import NameScreeningForm from './components/NameScreeningForm'
import './App.css'

function App() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a href="/" className="brand">
          <span className="brand-symbol">N</span>
          <span>
            NAAM
            <small>IDENTITY INTELLIGENCE</small>
          </span>
        </a>

        <div className="sidebar-section">
          <span className="sidebar-label">WORKSPACE</span>

          <a href="#overview" className="sidebar-link active">
            <span className="nav-icon">⌂</span>
            Overview
          </a>

          <a href="#screening" className="sidebar-link">
            <span className="nav-icon">⌕</span>
            Name screening
          </a>

          <a href="#technology" className="sidebar-link">
            <span className="nav-icon">✧</span>
            AI technology
          </a>
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className="status-dot" />
            <span>
              <strong>System ready</strong>
              <small>Screening workspace</small>
            </span>
          </div>

          <div className="sidebar-version">NAAM · AI PLATFORM</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="breadcrumb-divider">/</span>
            <strong>Overview</strong>
          </div>

          <div className="topbar-right">
            <span className="topbar-status">
              <span className="status-dot" />
              AI ENGINE
            </span>
            <div className="profile-avatar">N</div>
          </div>
        </header>

        <div className="dashboard-content" id="overview">
          <section className="hero-section">
            <div className="hero-copy">
              <div className="hero-badge">
                <span className="hero-badge-icon">✦</span>
                MULTILINGUAL AI INTELLIGENCE
              </div>

              <h1>
                Every script.
                <br />
                <span>One identity.</span>
              </h1>

              <p>
                Understand name variations across languages and writing
                systems with intelligent, explainable name matching.
              </p>

              <a href="#screening" className="hero-cta">
                Start screening
                <span>↗</span>
              </a>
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
                CROSS-SCRIPT INTELLIGENCE
              </div>
            </div>
          </section>

          <section className="feature-strip" id="technology">
            <div className="feature-item">
              <span className="feature-icon">文</span>
              <div>
                <strong>Multilingual</strong>
                <small>Across writing systems</small>
              </div>
            </div>

            <div className="feature-item">
              <span className="feature-icon">⌘</span>
              <div>
                <strong>Explainable AI</strong>
                <small>Understand every result</small>
              </div>
            </div>

            <div className="feature-item">
              <span className="feature-icon">◎</span>
              <div>
                <strong>Human review</strong>
                <small>Responsible screening</small>
              </div>
            </div>
          </section>

          <section className="workspace-section" id="screening">
            <div className="section-heading">
              <div>
                <span className="section-eyebrow">INTELLIGENCE WORKSPACE</span>
                <h2>Name screening</h2>
                <p>Compare two names and explore their matching signals.</p>
              </div>

              <span className="workspace-tag">
                <span className="status-dot" />
                READY TO ANALYZE
              </span>
            </div>

            <NameScreeningForm />
          </section>

          <footer className="app-footer">
            <span>NAAM · Multilingual Name Matching</span>
            <span>AI-assisted identity intelligence</span>
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App
