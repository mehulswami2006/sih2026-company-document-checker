import { useState, useEffect } from 'react'

const API = 'http://localhost:8000'

// Shared Primitives

function Mono({ children, size = 10, color = 'var(--muted)' }) {
  return (
    <span style={{
      fontFamily: 'IBM Plex Mono, monospace',
      fontSize: size,
      letterSpacing: '0.10em',
      textTransform: 'uppercase',
      color,
    }}>{children}</span>
  )
}

function Chip({ status }) {
  const s = (status || '').toLowerCase().replace(/ /g, '_')
  return <span className={`chip chip-${s}`}>{status?.replace(/_/g, ' ')}</span>
}

function SectionRule({ label }) {
  return (
    <div style={{
      borderTop: '1px solid var(--ink)',
      paddingTop: 6,
      marginBottom: 24,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
    }}>
      <Mono>{label}</Mono>
    </div>
  )
}

// Big Stat
function BigStat({ value, label, sub, accent }) {
  return (
    <div style={{
      borderRight: '1px solid var(--subtle)',
      padding: '24px 32px 24px 0',
      minWidth: 0,
    }}>
      <div style={{
        fontFamily: 'Playfair Display, serif',
        fontWeight: 900,
        fontSize: 56,
        lineHeight: 0.9,
        letterSpacing: '-0.04em',
        color: accent || 'var(--ink)',
      }}>
        {value ?? '—'}
      </div>
      <div style={{
        fontFamily: 'DM Sans, sans-serif',
        fontWeight: 600,
        fontSize: 13,
        color: 'var(--ink)',
        marginTop: 8,
      }}>{label}</div>
      {sub && (
        <div style={{ marginTop: 2 }}>
          <Mono size={9} color="#ABABAB">{sub}</Mono>
        </div>
      )}
    </div>
  )
}

// SLA Row bar
function SLABar({ pct, status }) {
  const color = status === 'BREACHED' ? 'var(--danger)'
              : status === 'AT_RISK'  ? 'var(--warn)'
              : 'var(--ok)'
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div style={{ flex: 1, height: 2, background: 'var(--subtle)' }}>
        <div style={{ width: `${pct}%`, height: 2, background: color, transition: 'width 400ms' }} />
      </div>
      <Mono size={9} color={color}>{status}</Mono>
    </div>
  )
}

// Quick Links
const PORTALS = [
  { label: 'GST Portal',       url: 'https://www.gst.gov.in',                code: 'GST' },
  { label: 'MSME Udyam',       url: 'https://udyamregistration.gov.in',      code: 'MSME' },
  { label: 'FSSAI FOSCOS',     url: 'https://foscos.fssai.gov.in',           code: 'FSSAI' },
  { label: 'MCA21',            url: 'https://www.mca.gov.in',                code: 'MCA' },
  { label: 'Maha Industries',  url: 'https://industries.maharashtra.gov.in', code: 'MII' },
  { label: 'MPCB',             url: 'https://mpcb.gov.in',                   code: 'PCB' },
]

// APPLICANT DASHBOARD
function ApplicantDashboard({ stats, alerts, loading, onNavigate }) {
  const recent = stats?.recent_applications || []

  return (
    <div>
      {/* Editorial header block */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: '1fr auto',
        alignItems: 'end',
        gap: 24,
        paddingTop: 48,
        paddingBottom: 32,
        borderBottom: '1px solid var(--ink)',
        marginBottom: 40,
      }}>
        <div>
          <Mono size={11} color="var(--muted)">Maharashtra Single Window — Industrial Approvals</Mono>
          <h1 className="text-display" style={{ fontSize: 'clamp(48px, 7vw, 80px)', marginTop: 8, color: 'var(--ink)' }}>
            ClearPath<br />
            <span style={{ color: 'var(--ikb)' }}>Approval</span><br />
            Portal
          </h1>
        </div>
        <div style={{ paddingBottom: 4, display: 'flex', gap: 16 }}>
          <button 
            className="btn-ghost" 
            onClick={() => window.open(`${API}/api/clearpath/export/pdf`, '_blank')}
          >
            Export PDF ▼
          </button>
          <button className="btn-primary" onClick={() => onNavigate('apply')}>
            Start Application →
          </button>
        </div>
      </div>

      {/* Stats strip */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(4, 1fr)',
        gap: 0,
        marginBottom: 48,
        borderBottom: '1px solid var(--subtle)',
        paddingBottom: 32,
      }}>
        <BigStat value={loading ? '…' : stats?.total_applications ?? 0}    label="Total Applications"   sub="All time" />
        <BigStat value={loading ? '…' : stats?.pending_approvals ?? 0}     label="Pending Action"        sub="Awaiting review" accent="var(--warn)" />
        <BigStat value={loading ? '…' : stats?.approved_count ?? 0}        label="Approved"              sub="Successfully cleared" accent="var(--ok)" />
        <BigStat value={loading ? '…' : stats?.sla_alert_count ?? 0}       label="SLA Alerts"            sub="Near / past deadline" accent="var(--danger)" />
      </div>

      {/* Two-column lower section */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 360px', gap: 40, alignItems: 'start' }}>

        {/* Recent applications — left */}
        <div>
          <SectionRule label="Recent Applications" />
          {loading ? (
            <div style={{ color: 'var(--muted)', fontFamily: 'IBM Plex Mono, monospace', fontSize: 11 }}>
              Loading…
            </div>
          ) : recent.length === 0 ? (
            <div style={{ padding: '48px 0', textAlign: 'center' }}>
              <div className="text-display" style={{ fontSize: 64, color: 'var(--subtle)' }}>∅</div>
              <div style={{ marginTop: 12, fontFamily: 'DM Sans', fontSize: 13, color: 'var(--muted)' }}>
                No applications yet.{' '}
                <span
                  onClick={() => onNavigate('apply')}
                  style={{ color: 'var(--ikb)', cursor: 'pointer', textDecoration: 'underline' }}
                >
                  Start your first one.
                </span>
              </div>
            </div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Approval Type</th>
                  <th>Authority</th>
                  <th>Status</th>
                  <th>Submitted</th>
                </tr>
              </thead>
              <tbody>
                {recent.slice(0, 6).map(app => (
                  <tr key={app.id}>
                    <td><Mono size={11} color="var(--muted)">{app.id}</Mono></td>
                    <td style={{ fontWeight: 500 }}>{app.approval_name || app.approval_type}</td>
                    <td style={{ color: 'var(--muted)' }}>{app.authority}</td>
                    <td><Chip status={app.status} /></td>
                    <td><Mono size={10}>{app.submitted_at ? new Date(app.submitted_at).toLocaleDateString('en-IN') : '—'}</Mono></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div style={{ marginTop: 16 }}>
            <button className="btn-ghost" onClick={() => onNavigate('applications')}>
              View All Applications →
            </button>
          </div>
        </div>

        {/* Right sidebar */}
        <div>
          {/* SLA Alerts */}
          <SectionRule label="SLA Alerts" />
          {!alerts || alerts.length === 0 ? (
            <div style={{ padding: '24px 0', borderBottom: '1px solid var(--subtle)', marginBottom: 32 }}>
              <Mono size={10} color="var(--ok)">✓ No Active SLA Breaches</Mono>
            </div>
          ) : (
            <div style={{ marginBottom: 32 }}>
              {alerts.slice(0, 4).map((a, i) => (
                <div key={i} style={{
                  borderBottom: '1px solid var(--subtle)',
                  padding: '12px 0',
                }}>
                  <div style={{ fontWeight: 500, fontSize: 13, marginBottom: 4 }}>
                    {a.approval_name || a.approval_type}
                  </div>
                  <SLABar pct={a.percent_elapsed ?? 0} status={a.sla_status} />
                  <div style={{ marginTop: 4 }}>
                    <Mono size={9} color="var(--muted)">{a.days_remaining < 0 ? `${Math.abs(a.days_remaining)}d overdue` : `${a.days_remaining}d remaining`}</Mono>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Portals */}
          <SectionRule label="Government Portals" />
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 0 }}>
            {PORTALS.map(p => (
              <a
                key={p.code}
                href={p.url}
                target="_blank"
                rel="noopener noreferrer"
                style={{
                  display: 'block',
                  padding: '12px 8px',
                  borderBottom: '1px solid var(--subtle)',
                  textDecoration: 'none',
                }}
              >
                <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 10, color: 'var(--ikb)', letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: 2 }}>{p.code}</div>
                <div style={{ fontSize: 12, color: 'var(--ink)', fontWeight: 500 }}>{p.label}</div>
              </a>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

// REGULATOR DASHBOARD
function RegulatorDashboard({ stats, alerts, loading }) {
  const byStatus = stats?.by_status || {}
  const statusOrder = ['SUBMITTED', 'UNDER_REVIEW', 'APPROVED', 'REJECTED', 'RENEWAL_DUE', 'DRAFT']
  const maxVal = Math.max(...statusOrder.map(k => byStatus[k] || 0), 1)

  const statusColors = {
    APPROVED:     'var(--ok)',
    SUBMITTED:    'var(--ikb)',
    UNDER_REVIEW: 'var(--warn)',
    REJECTED:     'var(--danger)',
    DRAFT:        'var(--subtle)',
    RENEWAL_DUE:  '#8B4000',
  }

  return (
    <div>
      {/* Editorial header */}
      <div style={{
        paddingTop: 48,
        paddingBottom: 32,
        borderBottom: '1px solid var(--ink)',
        marginBottom: 40,
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'flex-end',
      }}>
        <div>
          <Mono size={11} color="var(--muted)">Regulatory Intelligence Dashboard</Mono>
          <h1 className="text-display" style={{ fontSize: 'clamp(40px, 6vw, 72px)', marginTop: 8, color: 'var(--ink)' }}>
            Oversight<br />
            &amp; <span style={{ color: 'var(--ikb)' }}>Scrutiny</span>
          </h1>
        </div>
        <div style={{ paddingBottom: 4 }}>
          <button 
            className="btn-ghost" 
            onClick={() => window.open(`${API}/api/clearpath/export/pdf`, '_blank')}
          >
            Export PDF ▼
          </button>
        </div>
      </div>

      {/* Stat strip */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(4, 1fr)',
        borderBottom: '1px solid var(--subtle)',
        paddingBottom: 32,
        marginBottom: 48,
      }}>
        <BigStat value={loading ? '…' : stats?.total_applications ?? 0}   label="Total Applications" sub="All time" />
        <BigStat value={loading ? '…' : (stats?.by_status?.UNDER_REVIEW ?? 0)} label="Under Review" sub="Pending action" accent="var(--warn)" />
        <BigStat value={loading ? '…' : (stats?.sla?.breached ?? 0)}      label="SLA Breached" sub="Overdue applications" accent="var(--danger)" />
        <BigStat value={loading ? '…' : Math.round(stats?.avg_pre_validation_score ?? 0)} label="Avg. Validation Score" sub="Out of 100" />
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 48 }}>

        {/* Status bar chart */}
        <div>
          <SectionRule label="Status Breakdown" />
          <div>
            {statusOrder.map(key => {
              const val = byStatus[key] || 0
              const pct = (val / maxVal) * 100
              return (
                <div key={key} style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 14 }}>
                  <div style={{
                    fontFamily: 'IBM Plex Mono, monospace',
                    fontSize: 9,
                    letterSpacing: '0.1em',
                    textTransform: 'uppercase',
                    color: 'var(--muted)',
                    width: 96,
                    flexShrink: 0,
                    textAlign: 'right',
                  }}>
                    {key.replace(/_/g, ' ')}
                  </div>
                  <div style={{ flex: 1, height: 20, background: 'var(--subtle)', position: 'relative' }}>
                    <div style={{
                      width: `${pct}%`,
                      height: '100%',
                      background: statusColors[key] || 'var(--ink)',
                      transition: 'width 500ms ease',
                    }} />
                  </div>
                  <div style={{
                    fontFamily: 'Playfair Display, serif',
                    fontWeight: 700,
                    fontSize: 18,
                    width: 28,
                    textAlign: 'right',
                    color: 'var(--ink)',
                  }}>{val}</div>
                </div>
              )
            })}
          </div>
        </div>

        {/* SLA breach list */}
        <div>
          <SectionRule label="SLA Breaches & At-Risk" />
          {!alerts || alerts.length === 0 ? (
            <div style={{ padding: '24px 0' }}>
              <Mono size={10} color="var(--ok)">✓ All Applications Within SLA</Mono>
            </div>
          ) : (
            <div>
              {alerts.map((a, i) => (
                <div key={i} style={{
                  borderBottom: '1px solid var(--subtle)',
                  padding: '14px 0',
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 6 }}>
                    <div>
                      <div style={{ fontWeight: 500, fontSize: 13 }}>{a.approval_name || a.approval_type}</div>
                      <Mono size={9} color="var(--muted)">App #{a.application_id}</Mono>
                    </div>
                    <Chip status={a.sla_status} />
                  </div>
                  <SLABar pct={a.percent_elapsed ?? 0} status={a.sla_status} />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Risk scrutiny */}
        <div style={{ gridColumn: '1 / -1' }}>
          <SectionRule label="Risk-Based Scrutiny" />
          <table className="data-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Application</th>
                <th>Authority</th>
                <th>Status</th>
                <th>Validation Score</th>
                <th>SLA</th>
              </tr>
            </thead>
            <tbody>
              {(alerts || []).length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ textAlign: 'center', color: 'var(--muted)', padding: '32px 0' }}>
                    <Mono size={10}>No high-risk applications at this time</Mono>
                  </td>
                </tr>
              ) : (
                alerts.map((a, i) => (
                  <tr key={i}>
                    <td><Mono size={11}>{a.application_id}</Mono></td>
                    <td style={{ fontWeight: 500 }}>{a.approval_name || '—'}</td>
                    <td style={{ color: 'var(--muted)' }}>{a.authority || '—'}</td>
                    <td><Chip status={a.status} /></td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <div style={{ width: 80, height: 2, background: 'var(--subtle)' }}>
                          <div style={{
                            width: `${a.pre_validation_score ?? 0}%`,
                            height: 2,
                            background: (a.pre_validation_score ?? 0) > 70 ? 'var(--ok)' : (a.pre_validation_score ?? 0) > 40 ? 'var(--warn)' : 'var(--danger)',
                          }} />
                        </div>
                        <Mono size={10}>{a.pre_validation_score ?? 0}%</Mono>
                      </div>
                    </td>
                    <td><Chip status={a.sla_status} /></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

// Dashboard Root
export default function Dashboard({ regulatorMode, onNavigate }) {
  const [stats, setStats]   = useState(null)
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError]   = useState(null)

  useEffect(() => {
    setLoading(true)
    setError(null)
    Promise.all([
      fetch(`${API}/api/clearpath/stats`).then(r => r.json()),
      fetch(`${API}/api/clearpath/alerts`).then(r => r.json()),
    ]).then(([s, a]) => {
      const alertsArray = Array.isArray(a) ? a : (a?.alerts || [])
      setStats({
        ...s,
        pending_approvals: (s.by_status?.SUBMITTED || 0) + (s.by_status?.UNDER_REVIEW || 0),
        approved_count:    s.by_status?.APPROVED || 0,
        sla_alert_count:   (s.sla?.at_risk || 0) + (s.sla?.breached || 0),
        recent_applications: alertsArray.slice(0, 6),
      })
      setAlerts(alertsArray)
    }).catch(e => setError(e.message))
    .finally(() => setLoading(false))
  }, [regulatorMode])

  if (error) {
    return (
      <div style={{ padding: '48px 0' }}>
        <div style={{ borderLeft: '3px solid var(--danger)', paddingLeft: 16 }}>
          <Mono size={10} color="var(--danger)">Error Loading Dashboard</Mono>
          <div style={{ fontSize: 13, marginTop: 4, color: 'var(--muted)' }}>{error}</div>
        </div>
      </div>
    )
  }

  return regulatorMode
    ? <RegulatorDashboard stats={stats} alerts={alerts} loading={loading} />
    : <ApplicantDashboard stats={stats} alerts={alerts} loading={loading} onNavigate={onNavigate} />
}
