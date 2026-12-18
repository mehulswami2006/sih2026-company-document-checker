import { useState, useEffect, useCallback } from 'react'

const API = 'http://localhost:8000'

function Mono({ children, size = 10, color = 'var(--muted)' }) {
  return (
    <span style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: size, letterSpacing: '0.10em', textTransform: 'uppercase', color }}>
      {children}
    </span>
  )
}

function Chip({ status }) {
  const s = (status || '').toLowerCase().replace(/ /g, '_')
  return <span className={`chip chip-${s}`}>{status?.replace(/_/g, ' ')}</span>
}

// New Grievance Modal
function NewGrievanceModal({ applications, onClose, onSubmitted }) {
  const [appId, setAppId]      = useState('')
  const [title, setTitle]      = useState('')
  const [desc, setDesc]        = useState('')
  const [priority, setPriority]= useState('NORMAL')
  const [saving, setSaving]    = useState(false)
  const [err, setErr]          = useState(null)

  async function submit(e) {
    e.preventDefault()
    if (!title.trim()) return
    setSaving(true); setErr(null)
    try {
      const res = await fetch(`${API}/api/grievances`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          application_id: appId ? Number(appId) : null,
          applicant_id: 1, // hardcoded for MVP
          title: title.trim(),
          description: desc.trim(),
          priority,
        }),
      })
      if (!res.ok) throw new Error(`Error ${res.status}`)
      onSubmitted(); onClose()
    } catch (e) { setErr(e.message) }
    finally { setSaving(false) }
  }

  return (
    <div style={{
      position: 'fixed', inset: 0,
      background: 'rgba(13,13,13,0.75)',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      zIndex: 100,
    }}>
      <div style={{
        background: 'var(--paper)',
        border: '1px solid var(--ink)',
        width: '100%', maxWidth: 480,
        padding: 36,
      }}>
        <div style={{ borderBottom: '1px solid var(--ink)', paddingBottom: 12, marginBottom: 28 }}>
          <div style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 22, letterSpacing: '-0.02em' }}>
            Raise a Grievance
          </div>
          <Mono size={9}>Submit a query or complaint regarding an application</Mono>
        </div>

        <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
          <div>
            <label style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--muted)', display: 'block', marginBottom: 4 }}>
              Linked Application (Optional)
            </label>
            <select value={appId} onChange={e => setAppId(e.target.value)} className="field-select">
              <option value="">Not linked to a specific application</option>
              {applications.map(a => (
                <option key={a.id} value={a.id}>#{a.id} — {a.approval_name || a.approval_type}</option>
              ))}
            </select>
          </div>

          <div>
            <label style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--muted)', display: 'block', marginBottom: 4 }}>
              Subject *
            </label>
            <input
              value={title}
              onChange={e => setTitle(e.target.value)}
              placeholder="Brief description of the issue"
              required
              className="field-input"
            />
          </div>

          <div>
            <label style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--muted)', display: 'block', marginBottom: 4 }}>
              Priority
            </label>
            <select value={priority} onChange={e => setPriority(e.target.value)} className="field-select">
              {['LOW', 'NORMAL', 'HIGH', 'URGENT'].map(p => <option key={p} value={p}>{p}</option>)}
            </select>
          </div>

          <div>
            <label style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--muted)', display: 'block', marginBottom: 4 }}>
              Description
            </label>
            <textarea
              value={desc}
              onChange={e => setDesc(e.target.value)}
              rows={4}
              className="field-textarea"
              placeholder="Provide full details of the issue, including dates, application IDs, and what action was expected…"
            />
          </div>

          {err && (
            <div style={{ borderLeft: '2px solid var(--danger)', paddingLeft: 8 }}>
              <Mono size={10} color="var(--danger)">{err}</Mono>
            </div>
          )}

          <div style={{ display: 'flex', gap: 12 }}>
            <button type="submit" className="btn-primary" disabled={saving || !title.trim()} style={{ opacity: (saving || !title.trim()) ? 0.4 : 1 }}>
              {saving ? 'Submitting…' : 'Submit Grievance'}
            </button>
            <button type="button" className="btn-ghost" onClick={onClose}>Cancel</button>
          </div>
        </form>
      </div>
    </div>
  )
}

// Grievance Detail Panel
function DetailPanel({ grievance, regulatorMode, onUpdate }) {
  const [response, setResponse] = useState(grievance.response || '')
  const [saving, setSaving]     = useState(false)
  const [err, setErr]           = useState(null)

  async function act(action) {
    setSaving(true); setErr(null)
    const newStatus = action === 'resolve' ? 'RESOLVED' : 'ESCALATED'
    try {
      const res = await fetch(`${API}/api/grievances/${grievance.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus, response }),
      })
      if (!res.ok) throw new Error(`Error ${res.status}`)
      onUpdate()
    } catch (e) { setErr(e.message) }
    finally { setSaving(false) }
  }

  const priorityColor = {
    LOW: 'var(--muted)', NORMAL: 'var(--muted)', HIGH: 'var(--warn)', URGENT: 'var(--danger)'
  }[grievance.priority] || 'var(--muted)'

  return (
    <div style={{ padding: '0 0 0 32px', height: '100%' }}>
      {/* Header */}
      <div style={{ borderBottom: '1px solid var(--ink)', paddingBottom: 16, marginBottom: 24 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
          <Mono size={10} color="var(--muted)">#{String(grievance.id).padStart(4, '0')}</Mono>
          <Chip status={grievance.status} />
          <span style={{
            fontFamily: 'IBM Plex Mono, monospace',
            fontSize: 9,
            letterSpacing: '0.08em',
            textTransform: 'uppercase',
            color: priorityColor,
            border: `1px solid ${priorityColor}`,
            padding: '1px 6px',
          }}>{grievance.priority}</span>
        </div>
        <div style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 20, letterSpacing: '-0.02em', lineHeight: 1.2 }}>
          {grievance.title}
        </div>
      </div>

      {/* Meta */}
      <div style={{ display: 'flex', gap: 32, marginBottom: 24 }}>
        <div>
          <Mono size={9} color="#ABABAB">Raised</Mono>
          <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 11, marginTop: 3 }}>
            {new Date(grievance.raised_at).toLocaleDateString('en-IN')}
          </div>
        </div>
        {grievance.application_id && (
          <div>
            <Mono size={9} color="#ABABAB">Linked Application</Mono>
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 11, marginTop: 3 }}>
              #{grievance.application_id}
            </div>
          </div>
        )}
        {grievance.resolved_at && (
          <div>
            <Mono size={9} color="#ABABAB">Resolved</Mono>
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 11, marginTop: 3 }}>
              {new Date(grievance.resolved_at).toLocaleDateString('en-IN')}
            </div>
          </div>
        )}
      </div>

      {/* Description */}
      <div style={{ marginBottom: 24 }}>
        <Mono size={9} color="#ABABAB">Description</Mono>
        <div style={{
          fontFamily: 'DM Sans, sans-serif',
          fontSize: 13,
          lineHeight: 1.7,
          color: 'var(--ink)',
          marginTop: 8,
          borderLeft: '2px solid var(--subtle)',
          paddingLeft: 16,
        }}>
          {grievance.description || '—'}
        </div>
      </div>

      {/* Existing response */}
      {grievance.response && (
        <div style={{ marginBottom: 24 }}>
          <Mono size={9} color="var(--ok)">Official Response</Mono>
          <div style={{
            fontFamily: 'DM Sans, sans-serif',
            fontSize: 13,
            lineHeight: 1.7,
            color: 'var(--ink)',
            marginTop: 8,
            borderLeft: '2px solid var(--ok)',
            paddingLeft: 16,
          }}>
            {grievance.response}
          </div>
        </div>
      )}

      {/* Regulator actions */}
      {regulatorMode && grievance.status !== 'RESOLVED' && (
        <div style={{ borderTop: '1px solid var(--subtle)', paddingTop: 20 }}>
          <Mono size={9} color="var(--muted)">Official Response</Mono>
          <textarea
            value={response}
            onChange={e => setResponse(e.target.value)}
            rows={4}
            className="field-textarea"
            placeholder="Write an official response to this grievance…"
            style={{ marginTop: 8 }}
          />
          {err && <div style={{ borderLeft: '2px solid var(--danger)', paddingLeft: 8, marginTop: 8 }}><Mono size={10} color="var(--danger)">{err}</Mono></div>}
          <div style={{ marginTop: 12, display: 'flex', gap: 10 }}>
            <button className="btn-primary" onClick={() => act('resolve')} disabled={saving} style={{ opacity: saving ? 0.4 : 1 }}>
              ✓ Resolve
            </button>
            <button className="btn-danger" onClick={() => act('escalate')} disabled={saving}>
              ↑ Escalate
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

// Grievance Portal Root
export default function GrievancePortal({ regulatorMode }) {
  const [grievances, setGrievances]   = useState([])
  const [applications, setApps]       = useState([])
  const [selected, setSelected]       = useState(null)
  const [loading, setLoading]         = useState(true)
  const [showModal, setShowModal]     = useState(false)
  const [filter, setFilter]           = useState('ALL')

  const load = useCallback(() => {
    setLoading(true)
    Promise.all([
      fetch(`${API}/api/grievances`).then(r => r.json()),
      fetch(`${API}/api/applications`).then(r => r.json()),
    ]).then(([g, a]) => {
      setGrievances(Array.isArray(g) ? g : [])
      setApps(Array.isArray(a) ? a : [])
      if (selected && Array.isArray(g)) {
        const updated = g.find(x => x.id === selected.id)
        if (updated) setSelected(updated)
      }
    }).finally(() => setLoading(false))
  }, [selected?.id])

  useEffect(() => { load() }, [regulatorMode])

  const STATUS_FILTERS = ['ALL', 'OPEN', 'IN_PROGRESS', 'ESCALATED', 'RESOLVED']
  const filtered = grievances.filter(g => filter === 'ALL' || g.status === filter)

  const priorityColor = { LOW: 'var(--muted)', NORMAL: 'var(--muted)', HIGH: 'var(--warn)', URGENT: 'var(--danger)' }

  return (
    <div style={{ paddingTop: 48, paddingBottom: 64 }}>
      {/* Header */}
      <div style={{
        borderBottom: '1px solid var(--ink)',
        paddingBottom: 24,
        marginBottom: 32,
        display: 'flex',
        alignItems: 'flex-end',
        justifyContent: 'space-between',
      }}>
        <div>
          <Mono size={11} color="var(--muted)">Query & Grievance Management</Mono>
          <h1 style={{ fontFamily: 'Playfair Display, serif', fontWeight: 900, fontSize: 'clamp(36px, 5vw, 56px)', letterSpacing: '-0.03em', color: 'var(--ink)', lineHeight: 0.95, marginTop: 6 }}>
            Grievances
          </h1>
        </div>
        {!regulatorMode && (
          <button className="btn-primary" onClick={() => setShowModal(true)}>
            + Raise Grievance
          </button>
        )}
      </div>

      {/* Status filter */}
      <div style={{ display: 'flex', marginBottom: 32, gap: 0 }}>
        {STATUS_FILTERS.map(s => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            style={{
              fontFamily: 'IBM Plex Mono, monospace',
              fontSize: 9,
              letterSpacing: '0.10em',
              textTransform: 'uppercase',
              padding: '6px 14px',
              background: filter === s ? 'var(--ink)' : 'transparent',
              color: filter === s ? 'var(--paper)' : 'var(--muted)',
              border: '1px solid var(--subtle)',
              borderRight: 'none',
              cursor: 'pointer',
              transition: 'all 80ms',
            }}
          >
            {s}
          </button>
        ))}
        <div style={{ width: 1, background: 'var(--subtle)' }} />
      </div>

      {/* Body: two-panel layout */}
      {loading ? (
        <div style={{ padding: '48px 0' }}><Mono size={10}>Loading…</Mono></div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: '340px 1fr', gap: 0, alignItems: 'start', borderTop: '1px solid var(--ink)' }}>

          {/* Left: list */}
          <div style={{ borderRight: '1px solid var(--subtle)', minHeight: 400 }}>
            {filtered.length === 0 ? (
              <div style={{ padding: '48px 16px', textAlign: 'center' }}>
                <div className="text-display" style={{ fontSize: 56, color: 'var(--subtle)' }}>∅</div>
                <div style={{ marginTop: 8, fontSize: 12, color: 'var(--muted)' }}>No grievances found</div>
              </div>
            ) : filtered.map(g => (
              <div
                key={g.id}
                onClick={() => setSelected(g)}
                style={{
                  padding: '16px',
                  borderBottom: '1px solid var(--subtle)',
                  cursor: 'pointer',
                  background: selected?.id === g.id ? '#F0EDE8' : 'transparent',
                  borderLeft: selected?.id === g.id ? '3px solid var(--ikb)' : '3px solid transparent',
                  transition: 'all 80ms',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 6 }}>
                  <Mono size={9} color="var(--muted)">#{String(g.id).padStart(4, '0')}</Mono>
                  <Chip status={g.status} />
                </div>
                <div style={{ fontWeight: 500, fontSize: 13, color: 'var(--ink)', lineHeight: 1.3, marginBottom: 6 }}>
                  {g.title}
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Mono size={9} color={priorityColor[g.priority] || 'var(--muted)'}>{g.priority}</Mono>
                  <Mono size={9}>{new Date(g.raised_at).toLocaleDateString('en-IN')}</Mono>
                </div>
              </div>
            ))}
          </div>

          {/* Right: detail */}
          <div style={{ paddingTop: 24 }}>
            {selected ? (
              <DetailPanel
                grievance={selected}
                regulatorMode={regulatorMode}
                onUpdate={load}
              />
            ) : (
              <div style={{ padding: '80px 32px', textAlign: 'center' }}>
                <div className="text-display" style={{ fontSize: 64, color: 'var(--subtle)', letterSpacing: '-0.04em' }}>←</div>
                <div style={{ marginTop: 12, fontFamily: 'DM Sans', fontSize: 13, color: 'var(--muted)' }}>
                  Select a grievance to view details
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {showModal && (
        <NewGrievanceModal
          applications={applications}
          onClose={() => setShowModal(false)}
          onSubmitted={load}
        />
      )}
    </div>
  )
}
