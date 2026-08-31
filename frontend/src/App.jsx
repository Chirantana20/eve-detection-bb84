import { NavLink, Route, Routes } from 'react-router-dom'
import About from './pages/About.jsx'
import BB84Demo from './pages/BB84Demo.jsx'
import Dashboard from './pages/Dashboard.jsx'
import SessionDetail from './pages/SessionDetail.jsx'
import Sessions from './pages/Sessions.jsx'
import FaultLibrary from './pages/FaultLibrary.jsx'

function App() {
  return (
    <div className="app-shell">
      <header className="site-header">
        <NavLink className="brand" to="/">
          QKD Monitor
        </NavLink>
        <nav aria-label="Primary navigation" className="main-nav">
          <NavLink end to="/">Dashboard</NavLink>
          <NavLink to="/sessions">Sessions</NavLink>
          <NavLink to="/about">About</NavLink>
          <NavLink to="/fault-library">Fault Library</NavLink>
          <NavLink to="/demo">Live BB84 Demo</NavLink>
        </nav>
      </header>

      <main className="page-content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/sessions" element={<Sessions />} />
          <Route path="/sessions/:id" element={<SessionDetail />} />
          <Route path="/about" element={<About />} />
          <Route path="/fault-library" element={<FaultLibrary />} />
          <Route path="/demo" element={<BB84Demo />} />
          <Route path="*" element={<Dashboard />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
