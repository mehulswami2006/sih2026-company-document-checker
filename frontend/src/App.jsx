import { useState } from 'react'
import Dashboard from './components/Dashboard.jsx'
import ChecklistWizard from './components/ChecklistWizard.jsx'
import ApplicationTable from './components/ApplicationTable.jsx'
import GrievancePortal from './components/GrievancePortal.jsx'
import InspectionPanel from './components/InspectionPanel.jsx'
import TimelineView from './components/TimelineView.jsx'

// Logo SVG
const LogoMark = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
    <rect x="3" y="10" width="18" height="11" stroke="#FAF9F6" strokeWidth="1.5"/>
    <path d="M1 10L12 2L23 10" stroke="#FAF9F6" strokeWidth="1.5" strokeLinecap="square"/>
    <rect x="9" y="15" width="6" height="6" stroke="#0038FF" strokeWidth="1.5"/>
    <line x1="12" y1="15" x2="12" y2="21" stroke="#0038FF" strokeWidth="1.5"/>
  </svg>
)

// Nav Item
function NavItem({ label, view, current, onClick }) {
  return (
    <button
      className={`nav-link ${current === view ? 'active' : ''}`}
      onClick={() => onClick(view)}
    >
      {label}
    </button>
  )
}

export default function App() {
  const [view, setView]             = useState('dashboard')
  const [regulatorMode, setMode]    = useState(false)
  const [pendingApproval, setPending] = useState(null)

  function handleStartApplication(approval) {
    setPending(approval)
    setView('apply')
  }

  function handleNavigate(v) {
    if (v !== 'apply') setPending(null)
    setView(v)
  }

  return (
    <div style={{ minHeight: '100vh', background: 'var(--paper)' }}>

      {/* Top strip: Gov branding */}
      <div style={{
        background: '#1A1A1A',
        borderBottom: '1px solid #333',
        padding: '4px 32px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
      }}>
        <span style={{
          fontFamily: 'IBM Plex Mono, monospace',
          fontSize: 10,
          letterSpacing: '0.12em',
          textTransform: 'uppercase',
          color: '#888',
        }}>
          Government of Maharashtra — Ministry of Industries
        </span>
        <span style={{
          fontFamily: 'IBM Plex Mono, monospace',
          fontSize: 10,
          letterSpacing: '0.08em',
          color: '#666',
        }}>
          SIH26130
        </span>
      </div>

      {/* Primary Nav */}
      <nav style={{
        background: '#0D0D0D',
        borderBottom: '3px solid #0038FF',
        padding: '0 32px',
        display: 'flex',
        alignItems: 'center',
        gap: 0,
        height: 52,
      }}>
        {/* Brand */}
        <button
          onClick={() => handleNavigate('dashboard')}
          style={{
            display: 'flex', alignItems: 'center', gap: 10,
            background: 'none', border: 'none', cursor: 'pointer',
            marginRight: 40, padding: '4px 0',
          }}
        >
          <LogoMark />
          <div style={{ textAlign: 'left' }}>
            <div style={{
              fontFamily: 'Playfair Display, serif',
              fontWeight: 900,
              fontSize: 16,
              color: '#FAF9F6',
              lineHeight: 1,
              letterSpacing: '-0.02em',
            }}>ClearPath</div>
            <div style={{
              fontFamily: 'IBM Plex Mono, monospace',
              fontSize: 9,
              color: '#555',
              letterSpacing: '0.08em',
              textTransform: 'uppercase',
              lineHeight: 1,
              marginTop: 2,
            }}>Single Window · Maharashtra</div>
          </div>
        </button>

        {/* Nav links */}
        <div style={{ display: 'flex', gap: 28, flex: 1 }}>
          <NavItem label="Dashboard"    view="dashboard"    current={view} onClick={handleNavigate} />
          <NavItem label="New Application" view="apply"     current={view} onClick={handleNavigate} />
          <NavItem label="Applications" view="applications" current={view} onClick={handleNavigate} />
          <NavItem label="Timeline"     view="timeline"     current={view} onClick={handleNavigate} />
          <NavItem label="Inspections"  view="inspections"  current={view} onClick={handleNavigate} />
          <NavItem label="Grievances"   view="grievances"   current={view} onClick={handleNavigate} />
        </div>

        {/* Mode toggle */}
        <div style={{
          display: 'flex',
          border: '1px solid #333',
          overflow: 'hidden',
        }}>
          <button
            onClick={() => setMode(false)}
            style={{
              fontFamily: 'IBM Plex Mono, monospace',
              fontSize: 10,
              letterSpacing: '0.08em',
              textTransform: 'uppercase',
              padding: '6px 14px',
              background: !regulatorMode ? '#FAF9F6' : 'transparent',
              color: !regulatorMode ? '#0D0D0D' : '#555',
              border: 'none',
              cursor: 'pointer',
              transition: 'all 80ms',
            }}
          >Applicant</button>
          <button
            onClick={() => setMode(true)}
            style={{
              fontFamily: 'IBM Plex Mono, monospace',
              fontSize: 10,
              letterSpacing: '0.08em',
              textTransform: 'uppercase',
              padding: '6px 14px',
              background: regulatorMode ? '#0038FF' : 'transparent',
              color: regulatorMode ? '#fff' : '#555',
              border: 'none',
              cursor: 'pointer',
              transition: 'all 80ms',
            }}
          >Regulator</button>
        </div>
      </nav>

      {/* Page Content */}
      <main style={{ maxWidth: 1280, margin: '0 auto', padding: '0 32px' }}>
        {view === 'dashboard' && (
          <Dashboard
            regulatorMode={regulatorMode}
            onNavigate={handleNavigate}
          />
        )}
        {view === 'apply' && (
          <ChecklistWizard
            initialApproval={pendingApproval}
            onNavigate={handleNavigate}
          />
        )}
        {view === 'applications' && (
          <ApplicationTable regulatorMode={regulatorMode} />
        )}
        {view === 'timeline' && (
          <TimelineView regulatorMode={regulatorMode} />
        )}
        {view === 'inspections' && (
          <InspectionPanel regulatorMode={regulatorMode} />
        )}
        {view === 'grievances' && (
          <GrievancePortal regulatorMode={regulatorMode} />
        )}
      </main>

      {/* Footer */}
      <footer style={{
        borderTop: '1px solid var(--subtle)',
        padding: '20px 32px',
        marginTop: 64,
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
      }}>
        <span style={{
          fontFamily: 'IBM Plex Mono, monospace',
          fontSize: 10,
          color: '#ABABAB',
          letterSpacing: '0.06em',
          textTransform: 'uppercase',
        }}>
          © 2025 ClearPath — Government of Maharashtra
        </span>
        <div style={{ display: 'flex', gap: 20 }}>
          {['Privacy Policy', 'Terms of Use', 'RTI', 'Help'].map(l => (
            <span key={l} style={{
              fontFamily: 'IBM Plex Mono, monospace',
              fontSize: 10,
              color: '#ABABAB',
              letterSpacing: '0.06em',
              textTransform: 'uppercase',
              cursor: 'pointer',
              textDecoration: 'none',
            }}>{l}</span>
          ))}
        </div>
      </footer>
    </div>
  )
}
