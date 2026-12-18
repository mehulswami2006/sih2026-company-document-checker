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
  const s = (status || '').toLowerCase()
  return <span className={`chip chip-${s}`}>{status?.replace(/_/g, ' ')}</span>
}

const STATUS_COLORS = {
  SCHEDULED: 'var(--ikb)',
  COMPLETED: 'var(--ok)',
  CANCELLED: 'var(--muted)',
}

// Schedule Form
function ScheduleForm({ applications, onScheduled }) {
  const [form, setForm] = useState({
    application_id: '',
    inspector_name: '',
    department: '',
    scheduled_at: '',
    notes: '',
  })
  const [saving, setSaving] = useState(false)
  const [err, setErr]       = useState(null)
  const [ok, setOk]         = useState(false)

  function set(k, v) { setForm(f => ({ ...f, [k]: v })); setErr(null); setOk(false) }

  async function submit(e) {
    e.preventDefault()
    if (!form.application_id || !form.inspector_name || !form.scheduled_at) {
      setErr('Application, inspector name, and date are required.'); return
    }
    setSaving(true); setErr(null)
    try {
      const res = await fetch(`${API}/api/inspections`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...form,
          application_id: Number(form.application_id),
          scheduled_at: new Date(form.scheduled_at).toISOString(),
        }),
      })
      if (!res.ok) {
        const d = await res.json().catch(() => ({}))
        throw new Error(d.detail || `Error ${res.status}`)
      }
      setOk(true)
      setForm({ application_id: '', inspector_name: '', department: '', scheduled_at: '', notes: '' })
      onScheduled()
    } catch (e) { setErr(e.message) }
    finally { setSaving(false) }
  }

  const labelStyle = {
    fontFamily: 'IBM Plex Mono, monospace',
    fontSize: 9,
    letterSpacing: '0.12em',
    textTransform: 'uppercase',
    color: 'var(--muted)',
    display: 'block',
    marginBottom: 4,
  }

  return (
    <div style={{ borderTop: '1px solid var(--subtle)', paddingTop: 24, marginTop: 24 }}>
      <Mono size={10} color="var(--ink)">Schedule New Inspection</Mono>
      <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: 16, marginTop: 16 }}>
        <div>
          <label style={labelStyle}>Linked Application *</label>
          <select value={form.application_id} onChange={e => set('application_id', e.target.value)} className="field-select" required>
            <option value="">Select application…</option>
            {applications.map(a => (
              <option key={a.id} value={a.id}>#{a.id} — {a.approval_type}</option>
            ))}
          </select>
        </div>
        <div>
          <label style={labelStyle}>Inspector Name *</label>
          <input value={form.inspector_name} onChange={e => set('inspector_name', e.target.value)} className="field-input" placeholder="e.g. Shri R.K. Sharma" required />
        </div>
        <div>
          <label style={labelStyle}>Department</label>
          <input value={form.department} onChange={e => set('department', e.target.value)} className="field-input" placeholder="e.g. Maharashtra Labour Department" />
        </div>
        <div>
          <label style={labelStyle}>Scheduled Date & Time *</label>
          <input
            type="datetime-local"
            value={form.scheduled_at}
            onChange={e => set('scheduled_at', e.target.value)}
            className="field-input"
            required
          />
        </div>
        <div>
          <label style={labelStyle}>Notes</label>
          <textarea value={form.notes} onChange={e => set('notes', e.target.value)} rows={3} className="field-textarea" placeholder="Purpose of inspection, documents to bring, etc." />
        </div>
        {err && <div style={{ borderLeft: '2px solid var(--danger)', paddingLeft: 8 }}><Mono size={10} color="var(--danger)">{err}</Mono></div>}
        {ok  && <div style={{ borderLeft: '2px solid var(--ok)', paddingLeft: 8 }}><Mono size={10} color="var(--ok)">Inspection scheduled successfully.</Mono></div>}
        <button type="submit" className="btn-primary" disabled={saving} style={{ opacity: saving ? 0.4 : 1, alignSelf: 'flex-start' }}>
          {saving ? 'Scheduling…' : 'Schedule Inspection →'}
        </button>
      </form>
    </div>
  )
}

// Inspection Detail
function InspectionDetail({ inspection, regulatorMode, onUpdate }) {
  const [status, setStatus] = useState(inspection.status)
  const [notes, setNotes]   = useState('')
  const [saving, setSaving] = useState(false)
  const [err, setErr]       = useState(null)

  async function act(newStatus) {
    setSaving(true); setErr(null)
    try {
      const res = await fetch(`${API}/api/inspections/${inspection.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus, notes: notes || undefined }),
      })
      if (!res.ok) throw new Error(`Error ${res.status}`)
      setStatus(newStatus)
      onUpdate()
    } catch (e) { setErr(e.message) }
    finally { setSaving(false) }
  }

  const scheduledDate = inspection.scheduled_at
    ? new Date(inspection.scheduled_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
    : '—'

  return (
    <div>
      {/* Header */}
      <div style={{ borderBottom: '1px solid var(--ink)', paddingBottom: 12, marginBottom: 20 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
          <Mono size={9} color="var(--muted)">#{String(inspection.id).padStart(4, '0')}</Mono>
          <Chip status={status} />
        </div>
        <div style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 18, letterSpacing: '-0.02em', lineHeight: 1.2 }}>
          {inspection.inspector_name}
        </div>
        {inspection.department && (
          <div style={{ fontFamily: 'DM Sans, sans-serif', fontSize: 12, color: 'var(--muted)', marginTop: 3 }}>
            {inspection.department}
          </div>
        )}
      </div>

      {/* Meta grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px 24px', marginBottom: 20 }}>
        {[
          { label: 'Scheduled', value: scheduledDate },
          { label: 'Application', value: `#${inspection.application_id}` },
          { label: 'Created', value: inspection.created_at ? new Date(inspection.created_at).toLocaleDateString('en-IN') : '—' },
          { label: 'Status', value: status },
        ].map(({ label, value }) => (
          <div key={label}>
            <Mono size={9} color="#ABABAB">{label}</Mono>
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 11, marginTop: 3, color: 'var(--ink)' }}>{value}</div>
          </div>
        ))}
      </div>

      {inspection.notes && (
        <div style={{ marginBottom: 20 }}>
          <Mono size={9} color="#ABABAB">Notes</Mono>
          <div style={{ fontFamily: 'DM Sans, sans-serif', fontSize: 13, lineHeight: 1.6, color: 'var(--ink)', marginTop: 6, borderLeft: '2px solid var(--subtle)', paddingLeft: 12 }}>
            {inspection.notes}
          </div>
        </div>
      )}

      {/* Regulator actions */}
      {regulatorMode && status === 'SCHEDULED' && (
        <div style={{ borderTop: '1px solid var(--subtle)', paddingTop: 16 }}>
          <Mono size={9} color="var(--muted)">Outcome Notes</Mono>
          <textarea
            value={notes}
            onChange={e => setNotes(e.target.value)}
            rows={3}
            className="field-textarea"
            placeholder="Record findings from this inspection…"
            style={{ marginTop: 8 }}
          />
          {err && <div style={{ borderLeft: '2px solid var(--danger)', paddingLeft: 8, marginTop: 8 }}><Mono size={10} color="var(--danger)">{err}</Mono></div>}
          <div style={{ display: 'flex', gap: 10, marginTop: 12 }}>
            <button className="btn-primary" onClick={() => act('COMPLETED')} disabled={saving} style={{ opacity: saving ? 0.4 : 1 }}>
              ✓ Mark Completed
            </button>
            <button className="btn-danger" onClick={() => act('CANCELLED')} disabled={saving}>
              ✕ Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

// Root
export default function InspectionPanel({ regulatorMode }) {
  const [inspections, setInspections] = useState([])
  const [applications, setApps]       = useState([])
  const [selected, setSelected]       = useState(null)
  const [loading, setLoading]         = useState(true)
  const [filter, setFilter]           = useState('ALL')

  const load = useCallback(() => {
    setLoading(true)
    Promise.all([
      fetch(`${API}/api/inspections`).then(r => r.json()),
      fetch(`${API}/api/applications`).then(r => r.json()),
    ]).then(([ins, apps]) => {
      const insList = Array.isArray(ins) ? ins : []
      setInspections(insList)
      setApps(Array.isArray(apps) ? apps : [])
      if (selected) {
        const updated = insList.find(i => i.id === selected.id)
        if (updated) setSelected(updated)
      }
    }).finally(() => setLoading(false))
  }, [selected?.id])

  useEffect(() => { load() }, [])

  const STATUS_FILTERS = ['ALL', 'SCHEDULED', 'COMPLETED', 'CANCELLED']
  const filtered = inspections.filter(i => filter === 'ALL' || i.status === filter)

  return (
    <div style={{ paddingTop: 48, paddingBottom: 64 }}>
      {/* Header */}
      <div style={{ borderBottom: '1px solid var(--ink)', paddingBottom: 24, marginBottom: 32 }}>
        <Mono size={11} color="var(--muted)">Field Inspection Management</Mono>
        <h1 style={{
          fontFamily: 'Playfair Display, serif',
          fontWeight: 900,
          fontSize: 'clamp(36px, 5vw, 56px)',
          letterSpacing: '-0.03em',
          color: 'var(--ink)',
          lineHeight: 0.95,
          marginTop: 6,
        }}>
          Inspections
          <span style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 14, fontWeight: 400, color: 'var(--muted)', marginLeft: 16, verticalAlign: 'middle' }}>
            {inspections.length} records
          </span>
        </h1>
      </div>

      {/* Filter pills */}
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

      {loading ? (
        <div style={{ padding: '48px 0' }}><Mono size={10}>Loading…</Mono></div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: '360px 1fr', borderTop: '1px solid var(--ink)' }}>

          {/* Left: list */}
          <div style={{ borderRight: '1px solid var(--subtle)', minHeight: 400 }}>
            {filtered.length === 0 ? (
              <div style={{ padding: '48px 16px', textAlign: 'center' }}>
                <div style={{ fontFamily: 'Playfair Display, serif', fontSize: 56, color: 'var(--subtle)' }}>∅</div>
                <div style={{ marginTop: 8, fontSize: 12, color: 'var(--muted)' }}>No inspections found</div>
              </div>
            ) : filtered.map(ins => {
              const dateStr = ins.scheduled_at
                ? new Date(ins.scheduled_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
                : '—'
              const timeStr = ins.scheduled_at
                ? new Date(ins.scheduled_at).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })
                : ''
              const isSelected = selected?.id === ins.id

              return (
                <div
                  key={ins.id}
                  onClick={() => setSelected(ins)}
                  style={{
                    padding: '14px 16px',
                    borderBottom: '1px solid var(--subtle)',
                    cursor: 'pointer',
                    background: isSelected ? '#F0EDE8' : 'transparent',
                    borderLeft: isSelected ? '3px solid var(--ikb)' : '3px solid transparent',
                    transition: 'all 80ms',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 6 }}>
                    <Mono size={9} color="var(--muted)">#{String(ins.id).padStart(4, '0')}</Mono>
                    <Chip status={ins.status} />
                  </div>
                  <div style={{ fontWeight: 500, fontSize: 13, color: 'var(--ink)', marginBottom: 4 }}>
                    {ins.inspector_name}
                  </div>
                  {ins.department && (
                    <div style={{ fontSize: 11, color: 'var(--muted)', marginBottom: 4 }}>{ins.department}</div>
                  )}
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <Mono size={8}>{dateStr} {timeStr}</Mono>
                    <Mono size={8} color="#ABABAB">App #{ins.application_id}</Mono>
                  </div>
                </div>
              )
            })}
          </div>

          {/* Right: detail + form */}
          <div style={{ padding: '24px 32px' }}>
            {selected ? (
              <InspectionDetail
                inspection={selected}
                regulatorMode={regulatorMode}
                onUpdate={load}
              />
            ) : (
              <div style={{ paddingTop: 48, paddingBottom: 32, textAlign: 'center' }}>
                <div style={{ fontFamily: 'Playfair Display, serif', fontSize: 64, color: 'var(--subtle)', letterSpacing: '-0.04em' }}>←</div>
                <div style={{ marginTop: 12, fontFamily: 'DM Sans', fontSize: 13, color: 'var(--muted)' }}>
                  Select an inspection to view details
                </div>
              </div>
            )}

            {/* Schedule form (regulator only) */}
            {regulatorMode && (
              <ScheduleForm applications={applications} onScheduled={load} />
            )}
          </div>
        </div>
      )}
    </div>
  )
}
