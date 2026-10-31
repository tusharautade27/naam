import NameScreeningForm from './components/NameScreeningForm'
import './App.css'

function App() {
  return (
    <div className="app">
      <header className="navbar">
        <a href="/" className="brand">
          <span className="brand-icon">N</span>
          NAAM
        </a>
        <span className="nav-label">Identity Intelligence</span>
      </header>

      <main className="main-content">
        <div className="hero-section">
          <span className="hero-tag">MULTILINGUAL NAME MATCHING</span>
          <h1>
            One identity.
            <br />
            <span>Across every script.</span>
          </h1>
          <p>
            Intelligent name matching across languages, scripts
            and naming conventions.
          </p>
        </div>

        <NameScreeningForm />

        <footer>NAAM · AI-powered identity matching</footer>
      </main>
    </div>
  )
}

export default App
