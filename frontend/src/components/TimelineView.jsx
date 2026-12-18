import { useState, useEffect } from 'react'

const API = 'http://localhost:8000'

function Mono({ children, size = 10, color = 'var(--muted)' }) {
  return (
    <span style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: size, letterSpacing: '0.10em', textTransform: 'uppercase', color }}>
      {children}
    </span>
  )
}

// Normalize all bars: the max sla_days = 100% width
function getBarProps(app, maxDays) {
  const slaDays = app.sla_days || 30
  const widthPct = (slaDays / maxDays) * 100

  const st = app.status?.toUpperCase()
  const sla = app.sla_status || {}

  let fillPct = 0
  let color = 'var(--muted)'
  let opacity = 0.35
  let isDraft = false
  let isDone = false

  if (st === 'DRAFT') {
    fillPct = 0; color = '#C8C5BE'; opacity = 1; isDraft = true
  } else if (st === 'APPROVED') {
    fillPct = 100; color = 'var(--ok)'; opacity = 1; isDone = true
  } else if (st === 'REJECTED') {
    fillPct = 100; color = 'var(--danger)'; opacity = 1; isDone = true
  } else {
    fillPct = Math.min(sla.percent_elapsed ?? 0, 100)
    color = sla.color === 'green' ? 'var(--ok)'
          : sla.color === 'amber' ? 'var(--warn)'
          : sla.color === 'red'   ? 'var(--danger)'
          : 'var(--muted)'
    opacity = 1
  }

  return { widthPct, fillPct, color, opacity, isDraft, isDone, slaDays }
}

export default function TimelineView({ regulatorMode }) {
  const [apps, setApps]     = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError]   = useState(null)

  useEffect(() => {
    fetch(`${API}/api/applications`)
      .then(r => r.json())
      .then(d => { setApps(Array.isArray(d) ? d : []); setLoading(false) })
      .catch(e => { setError(e.message); setLoading(false) })
  }, [])

  if (loading) return <div style={{ padding: '64px 0' }}><Mono>Loading timeline…</Mono></div>
  if (error)   return <div style={{ padding: '64px 0', borderLeft: '2px solid var(--danger)', paddingLeft: 12 }}><Mono color="var(--danger)">{error}</Mono></div>

  const maxDays = apps.length > 0 ? Math.max(...apps.map(a => a.sla_days || 30)) : 90

  // Summary counts
  const counts = { on_track: 0, at_risk: 0, breached: 0, draft: 0, done: 0 }
  apps.forEach(a => {
    const st = a.status?.toUpperCase()
    const sla = a.sla_status?.status
    if (st === 'DRAFT') counts.draft++
    else if (st === 'APPROVED' || st === 'REJECTED') counts.done++
    else if (sla === 'BREACHED') counts.breached++
    else if (sla === 'AT_RISK') counts.at_risk++
    else counts.on_track++
  })

  // Time axis ticks (in days), capped to maxDays
  const rawTicks = [0, 7, 14, 21, 30, 45, 60, 90, 120, 180]
  const ticks = rawTicks.filter(t => t <= maxDays)
  if (!ticks.includes(maxDays)) ticks.push(maxDays)

  return (
    <div style={{ paddingTop: 48, paddingBottom: 80 }}>
      {/* Header */}
      <div style={{ borderBottom: '1px solid var(--ink)', paddingBottom: 24, marginBottom: 32 }}>
        <Mono size={11} color="var(--muted)">Statutory Approval Progress</Mono>
        <h1 style={{
          fontFamily: 'Playfair Display, serif',
          fontWeight: 900,
          fontSize: 'clamp(36px, 5vw, 56px)',
          letterSpacing: '-0.03em',
          color: 'var(--ink)',
          lineHeight: 0.95,
          marginTop: 6,
        }}>
          Approval Timeline
        </h1>
      </div>

      {/* Summary bar */}
      <div style={{ display: 'flex', gap: 32, marginBottom: 40 }}>
        {[
          { label: 'On Track', count: counts.on_track, color: 'var(--ok)' },
          { label: 'At Risk',  count: counts.at_risk,  color: 'var(--warn)' },
          { label: 'Breached', count: counts.breached, color: 'var(--danger)' },
          { label: 'Not Started', count: counts.draft, color: 'var(--muted)' },
          { label: 'Resolved', count: counts.done,    color: 'var(--ink)' },
        ].map(({ label, count, color }) => (
          <div key={label} style={{ borderLeft: `3px solid ${color}`, paddingLeft: 10 }}>
            <div style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 28, color: 'var(--ink)', lineHeight: 1 }}>{count}</div>
            <Mono size={9} color={color}>{label}</Mono>
          </div>
        ))}
      </div>

      {apps.length === 0 ? (
        <div style={{ padding: '64px 0', textAlign: 'center' }}>
          <div style={{ fontFamily: 'Playfair Display, serif', fontSize: 64, color: 'var(--subtle)' }}>∅</div>
          <div style={{ marginTop: 8, fontSize: 13, color: 'var(--muted)' }}>No applications to display</div>
        </div>
      ) : (
        <div style={{ border: '1px solid var(--ink)' }}>
          {/* Column headers */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: '220px 1fr',
            borderBottom: '1px solid var(--ink)',
            background: '#F4F2EE',
          }}>
            <div style={{ padding: '8px 12px', borderRight: '1px solid var(--subtle)' }}>
              <Mono size={9} color="var(--muted)">Approval</Mono>
            </div>
            {/* Time axis */}
            <div style={{ position: 'relative', height: 28 }}>
              {ticks.map(t => (
                <div key={t} style={{
                  position: 'absolute',
                  left: `${(t / maxDays) * 100}%`,
                  top: 0, bottom: 0,
                  display: 'flex', flexDirection: 'column', alignItems: 'center',
                }}>
                  <div style={{ flex: 1, borderLeft: t === 0 ? 'none' : '1px dashed #D8D5CE' }} />
                  <Mono size={8} color="#ABABAB">{t}d</Mono>
                </div>
              ))}
              {/* AT RISK threshold line at 75% */}
              <div style={{
                position: 'absolute',
                left: '75%',
                top: 0, bottom: 0,
                borderLeft: '1.5px dashed var(--ikb)',
                display: 'flex', alignItems: 'flex-start', paddingTop: 2,
              }}>
                <span style={{
                  fontFamily: 'IBM Plex Mono, monospace',
                  fontSize: 7,
                  color: 'var(--ikb)',
                  letterSpacing: '0.08em',
                  textTransform: 'uppercase',
                  paddingLeft: 3,
                  whiteSpace: 'nowrap',
                }}>At Risk ⚑</span>
              </div>
            </div>
          </div>

          {/* Rows */}
          {apps.map((app, idx) => {
            const { widthPct, fillPct, color, isDraft, isDone, slaDays } = getBarProps(app, maxDays)
            const sla = app.sla_status || {}
            const daysLeft = sla.days_remaining

            return (
              <div
                key={app.id}
                style={{
                  display: 'grid',
                  gridTemplateColumns: '220px 1fr',
                  borderBottom: idx < apps.length - 1 ? '1px solid var(--subtle)' : 'none',
                  minHeight: 48,
                }}
              >
                {/* Label */}
                <div style={{
                  padding: '8px 12px',
                  borderRight: '1px solid var(--subtle)',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'center',
                  gap: 2,
                }}>
                  <div style={{
                    fontFamily: 'DM Sans, sans-serif',
                    fontSize: 11,
                    fontWeight: 500,
                    color: 'var(--ink)',
                    lineHeight: 1.3,
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                  }}>
                    {app.approval_type}
                  </div>
                  <Mono size={8} color="var(--muted)">{slaDays}d SLA</Mono>
                </div>

                {/* Bar */}
                <div style={{ display: 'flex', alignItems: 'center', padding: '0 12px', position: 'relative' }}>
                  {/* AT RISK threshold vertical line */}
                  <div style={{
                    position: 'absolute',
                    left: 'calc(12px + 75%)',
                    top: 0, bottom: 0,
                    borderLeft: '1px dashed var(--ikb)',
                    opacity: 0.3,
                  }} />

                  {/* Bar track */}
                  <div style={{ width: `${widthPct}%`, position: 'relative' }}>
                    {/* Background track */}
                    <div style={{
                      height: 8,
                      background: isDraft ? 'transparent' : '#EEE',
                      border: isDraft ? '1px dashed #C8C5BE' : 'none',
                    }}>
                      {/* Fill */}
                      {!isDraft && (
                        <div style={{
                          height: '100%',
                          width: `${fillPct}%`,
                          background: color,
                          transition: 'width 600ms ease',
                        }} />
                      )}
                    </div>
                  </div>

                  {/* Label after bar */}
                  <div style={{ marginLeft: 10, flexShrink: 0 }}>
                    {isDraft ? (
                      <Mono size={9} color="var(--muted)">Not submitted</Mono>
                    ) : isDone ? (
                      <Mono size={9} color={color}>
                        {app.status === 'APPROVED' ? '✓ Approved' : '✕ Rejected'}
                      </Mono>
                    ) : daysLeft != null ? (
                      <Mono size={9} color={color}>
                        {daysLeft < 0 ? `${Math.abs(daysLeft)}d over` : `${daysLeft}d left`}
                      </Mono>
                    ) : null}
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Legend */}
      <div style={{ marginTop: 20, display: 'flex', gap: 24, alignItems: 'center' }}>
        {[
          { color: 'var(--ok)',     label: 'On Track' },
          { color: 'var(--warn)',   label: 'At Risk (≥75% elapsed)' },
          { color: 'var(--danger)', label: 'SLA Breached' },
          { color: '#C8C5BE',       label: 'Not Started (Draft)', dashed: true },
        ].map(({ color, label, dashed }) => (
          <div key={label} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <div style={{
              width: 24, height: 8,
              background: dashed ? 'transparent' : color,
              border: dashed ? `1px dashed ${color}` : 'none',
            }} />
            <Mono size={9} color="var(--muted)">{label}</Mono>
          </div>
        ))}
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <div style={{ width: 2, height: 14, borderLeft: '1.5px dashed var(--ikb)' }} />
          <Mono size={9} color="var(--ikb)">At Risk Threshold</Mono>
        </div>
      </div>
    </div>
  )
}
