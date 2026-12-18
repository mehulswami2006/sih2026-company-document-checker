import { useState, useEffect, useCallback } from 'react'

const API = 'http://localhost:8000'

const STATUS_FILTERS = ['ALL', 'DRAFT', 'SUBMITTED', 'UNDER_REVIEW', 'APPROVED', 'REJECTED', 'RENEWAL_DUE']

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

function ScoreBar({ score }) {
  const pct   = Math.min(Math.max(score ?? 0, 0), 100)
  const color = pct >= 70 ? 'var(--ok)' : pct >= 40 ? 'var(--warn)' : 'var(--danger)'
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div style={{ width: 64, height: 2, background: 'var(--subtle)' }}>
        <div style={{ width: `${pct}%`, height: 2, background: color, transition: 'width 400ms' }} />
      </div>
      <Mono size={10} color={color}>{pct}%</Mono>
    </div>
  )
}

function SLAChip({ slaInfo }) {
  if (!slaInfo) return <Mono size={9}>—</Mono>
  const { status, days_remaining } = slaInfo
  if (status === 'NOT_SUBMITTED' || status === 'APPROVED' || status === 'REJECTED' || days_remaining == null) return <Mono size={9}>—</Mono>
  const color = status === 'BREACHED' ? 'var(--danger)' : status === 'AT_RISK' ? 'var(--warn)' : 'var(--ok)'
  const label = days_remaining < 0 ? `${Math.abs(days_remaining)}d over` : `${days_remaining}d left`
  return (
    <span style={{
      fontFamily: 'IBM Plex Mono, monospace',
      fontSize: 9,
      letterSpacing: '0.08em',
      textTransform: 'uppercase',
      color,
      border: `1px solid ${color}`,
      padding: '2px 6px',
      display: 'inline-block',
    }}>
      {label}
    </span>
  )
}

// Update Status Modal
function StatusModal({ app, onClose, onUpdated }) {
  const [status, setStatus] = useState(app.status)
  const [reason, setReason] = useState('')
  const [saving, setSaving] = useState(false)
  const [err, setErr]       = useState(null)
  const validStatuses = STATUS_FILTERS.filter(s => s !== 'ALL')

  async function save() {
    setSaving(true); setErr(null)
    try {
      const res = await fetch(`${API}/api/applications/${app.id}/status`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status, notes: reason }),
      })
      if (!res.ok) throw new Error(`Error ${res.status}`)
      onUpdated(); onClose()
    } catch (e) { setErr(e.message) }
    finally { setSaving(false) }
  }

  return (
    <div style={{
      position: 'fixed', inset: 0, background: 'rgba(13,13,13,0.7)',
      display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100,
    }}>
      <div style={{
        background: 'var(--paper)',
        border: '1px solid var(--ink)',
        width: '100%', maxWidth: 420,
        padding: 32,
      }}>
        <div style={{ borderBottom: '1px solid var(--ink)', paddingBottom: 12, marginBottom: 24 }}>
          <div style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 20, letterSpacing: '-0.02em' }}>
            Update Status
          </div>
          <Mono size={9}>Application #{app.id} — {app.approval_name}</Mono>
        </div>

        <div style={{ marginBottom: 24 }}>
          <label style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--muted)', display: 'block', marginBottom: 4 }}>New Status</label>
          <select value={status} onChange={e => setStatus(e.target.value)} className="field-select">
            {validStatuses.map(s => <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>)}
          </select>
        </div>

        <div style={{ marginBottom: 24 }}>
          <label style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--muted)', display: 'block', marginBottom: 4 }}>Notes / Reason</label>
          <textarea
            value={reason}
            onChange={e => setReason(e.target.value)}
            rows={3}
            className="field-textarea"
            placeholder="Add context or reason for this status change…"
          />
        </div>

        {err && <div style={{ borderLeft: '2px solid var(--danger)', paddingLeft: 8, marginBottom: 12 }}><Mono size={10} color="var(--danger)">{err}</Mono></div>}

        <div style={{ display: 'flex', gap: 12 }}>
          <button className="btn-primary" onClick={save} disabled={saving} style={{ opacity: saving ? 0.4 : 1 }}>
            {saving ? 'Saving…' : 'Update'}
          </button>
          <button className="btn-ghost" onClick={onClose}>Cancel</button>
        </div>
      </div>
    </div>
  )
}

// Doc Upload Zone
function DocUploadZone({ appId, checklist, onUploaded }) {
  const [dragging, setDragging]   = useState(false)
  const [docType, setDocType]     = useState('')
  const [file, setFile]           = useState(null)
  const [uploading, setUploading] = useState(false)
  const [result, setResult]       = useState(null)
  const [err, setErr]             = useState(null)
  const inputRef = useState(null)

  // Pull required docs from the checklist_item stored on the application
  const requiredDocs = checklist?.required_documents || [
    'PAN Card', 'Aadhaar Card', 'GST Certificate', 'FSSAI License',
    'Factory License', 'MSME Udyam Certificate', 'EPF Registration',
    'ESIC Registration', 'Incorporation Certificate',
  ]

  function onDragOver(e) { e.preventDefault(); setDragging(true) }
  function onDragLeave()  { setDragging(false) }
  function onDrop(e) {
    e.preventDefault(); setDragging(false)
    const dropped = e.dataTransfer.files[0]
    if (dropped) { setFile(dropped); setResult(null); setErr(null) }
  }
  function onPick(e) {
    const picked = e.target.files[0]
    if (picked) { setFile(picked); setResult(null); setErr(null) }
  }

  async function upload() {
    if (!file || !docType) return
    setUploading(true); setResult(null); setErr(null)
    try {
      const fd = new FormData()
      fd.append('doc_type', docType)
      fd.append('file', file)
      const res = await fetch(`${API}/api/applications/${appId}/documents`, {
        method: 'POST',
        body: fd,
      })
      if (!res.ok) {
        const d = await res.json().catch(() => ({}))
        throw new Error(d.detail || `Error ${res.status}`)
      }
      const data = await res.json()
      setResult(data)
      setFile(null)
      onUploaded()
    } catch (e) { setErr(e.message) }
    finally { setUploading(false) }
  }

  const gradeColor = result?.validation_status === 'VALID'      ? 'var(--ok)'
                   : result?.validation_status === 'SUSPICIOUS' ? 'var(--warn)'
                   : result?.validation_status === 'UNREADABLE' ? 'var(--danger)'
                   : 'var(--muted)'
  const gradeIcon  = result?.validation_status === 'VALID'      ? '✓'
                   : result?.validation_status === 'SUSPICIOUS' ? '⚠'
                   : '✕'

  return (
    <div>
      <Mono size={9} color="var(--muted)">Upload Document → OCR Grading</Mono>

      {/* Doc type selector */}
      <select
        value={docType}
        onChange={e => setDocType(e.target.value)}
        className="field-select"
        style={{ marginTop: 8, marginBottom: 12 }}
      >
        <option value="">Select document type…</option>
        {requiredDocs.map(d => <option key={d} value={d}>{d}</option>)}
      </select>

      {/* Drop zone */}
      <div
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        onClick={() => document.getElementById(`file-input-${appId}`)?.click()}
        style={{
          border: `1.5px dashed ${dragging ? 'var(--ikb)' : file ? 'var(--ok)' : '#C8C5BE'}`,
          padding: '20px 12px',
          textAlign: 'center',
          cursor: 'pointer',
          background: dragging ? '#F0F4FF' : 'transparent',
          transition: 'all 120ms',
        }}
      >
        <input
          id={`file-input-${appId}`}
          type="file"
          accept="image/*,.pdf"
          onChange={onPick}
          style={{ display: 'none' }}
        />
        {file ? (
          <div>
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 10, color: 'var(--ok)', letterSpacing: '0.08em' }}>
              ✓ {file.name}
            </div>
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, color: 'var(--muted)', marginTop: 2 }}>
              {(file.size / 1024).toFixed(0)} KB — click to change
            </div>
          </div>
        ) : (
          <div>
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 10, color: 'var(--muted)', letterSpacing: '0.08em', textTransform: 'uppercase' }}>
              Drop file here or click to browse
            </div>
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, color: '#C8C5BE', marginTop: 4 }}>
              JPG · PNG · PDF
            </div>
          </div>
        )}
      </div>

      {/* Upload button */}
      <button
        className="btn-primary"
        onClick={upload}
        disabled={uploading || !file || !docType}
        style={{ marginTop: 10, fontSize: 11, padding: '7px 14px', opacity: (!file || !docType || uploading) ? 0.4 : 1 }}
      >
        {uploading ? 'Scanning…' : 'Upload & Grade →'}
      </button>

      {/* OCR Grade Result */}
      {result && (
        <div style={{
          marginTop: 12,
          borderLeft: `3px solid ${gradeColor}`,
          paddingLeft: 12,
          paddingTop: 6,
          paddingBottom: 6,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
            <span style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 18, color: gradeColor, lineHeight: 1 }}>{gradeIcon}</span>
            <div>
              <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 11, fontWeight: 500, color: gradeColor, letterSpacing: '0.08em', textTransform: 'uppercase' }}>
                {result.validation_status}
              </div>
              <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, color: 'var(--muted)', marginTop: 2 }}>{result.doc_type}</div>
            </div>
          </div>
          {result.ocr_preview && result.ocr_preview.trim() && (
            <div style={{
              marginTop: 6,
              fontFamily: 'IBM Plex Mono, monospace',
              fontSize: 9,
              color: 'var(--muted)',
              background: '#EEE',
              padding: '6px 8px',
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-all',
              maxHeight: 60,
              overflow: 'hidden',
              lineHeight: 1.5,
            }}>
              OCR: {result.ocr_preview.slice(0, 120)}{result.ocr_preview.length > 120 ? '…' : ''}
            </div>
          )}
          {result.validation_message && (
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 9, color: 'var(--muted)', marginTop: 4 }}>
              {result.validation_message}
            </div>
          )}
        </div>
      )}

      {err && (
        <div style={{ marginTop: 8, borderLeft: '2px solid var(--danger)', paddingLeft: 8 }}>
          <Mono size={9} color="var(--danger)">{err}</Mono>
        </div>
      )}
    </div>
  )
}

// Expanded Row Detail
function ExpandedRow({ app, onValidate, regulatorMode, onStatusUpdate }) {
  const [validating, setValidating] = useState(false)
  const [valResult, setValResult]   = useState(null)
  const [docs, setDocs]             = useState(app.documents || [])
  const depts = app.department_tasks || []
  const checklist = app.checklist_item || {}

  async function runValidate() {
    setValidating(true)
    try {
      const res = await fetch(`${API}/api/applications/${app.id}/validate`, { method: 'PATCH' })
      const data = await res.json()
      setValResult(data)
      onValidate()
    } catch {} finally { setValidating(false) }
  }

  async function refreshDocs() {
    try {
      const res  = await fetch(`${API}/api/applications/${app.id}`)
      const data = await res.json()
      setDocs(data.documents || [])
      onValidate()
    } catch {}
  }

  return (
    <tr>
      <td colSpan={7} style={{ background: '#F4F2EE', padding: 0, borderBottom: '1px solid var(--ink)' }}>
        <div style={{ padding: '24px 32px', display: 'grid', gridTemplateColumns: '1.2fr 1.4fr 1fr', gap: 36, alignItems: 'start' }}>

          {/* Col 1: Validation score */}
          <div>
            <Mono size={9} color="var(--muted)">Pre-Validation Score</Mono>
            <div style={{ marginTop: 8, marginBottom: 12 }}>
              <ScoreBar score={valResult?.score ?? app.pre_validation_score} />
            </div>
            {valResult?.notes?.length > 0 && (
              <ul style={{ margin: '0 0 10px', padding: 0, listStyle: 'none' }}>
                {valResult.notes.map((n, i) => (
                  <li key={i} style={{ fontSize: 11, color: 'var(--muted)', padding: '2px 0', borderBottom: '1px solid var(--subtle)' }}>— {n}</li>
                ))}
              </ul>
            )}
            <button
              className="btn-ghost"
              onClick={runValidate}
              disabled={validating}
              style={{ fontSize: 10, padding: '4px 10px', opacity: validating ? 0.4 : 1 }}
            >
              {validating ? 'Validating…' : 'Run Validation'}
            </button>

            {/* Documents list */}
            {docs.length > 0 && (
              <div style={{ marginTop: 20 }}>
                <Mono size={9} color="var(--muted)">Uploaded Documents ({docs.length})</Mono>
                <div style={{ marginTop: 6 }}>
                  {docs.map((d, i) => (
                    <div key={i} style={{ fontSize: 11, padding: '4px 0', borderBottom: '1px solid var(--subtle)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                      <span style={{ color: 'var(--ink)' }}>{d.doc_type || d.filename}</span>
                      <span style={{
                        fontFamily: 'IBM Plex Mono, monospace',
                        fontSize: 9,
                        letterSpacing: '0.06em',
                        textTransform: 'uppercase',
                        color: d.validation_status === 'VALID' ? 'var(--ok)'
                             : d.validation_status === 'SUSPICIOUS' ? 'var(--warn)'
                             : d.validation_status === 'UNREADABLE' ? 'var(--danger)'
                             : 'var(--muted)',
                      }}>
                        {d.validation_status === 'VALID' ? '✓ ' : d.validation_status === 'SUSPICIOUS' ? '⚠ ' : ''}
                        {d.validation_status || '—'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Col 2: Document Upload */}
          <div>
            <DocUploadZone
              appId={app.id}
              checklist={checklist}
              onUploaded={refreshDocs}
            />
          </div>

          {/* Col 3: Department tasks + actions */}
          <div>
            <Mono size={9} color="var(--muted)">Department Tasks ({depts.length})</Mono>
            <div style={{ marginTop: 8 }}>
              {depts.length === 0 ? (
                <div style={{ fontSize: 11, color: 'var(--subtle)', paddingTop: 4 }}>No department tasks</div>
              ) : depts.map((d, i) => (
                <div key={i} style={{ fontSize: 12, padding: '4px 0', borderBottom: '1px solid var(--subtle)', display: 'flex', justifyContent: 'space-between' }}>
                  <span>{d.department}</span>
                  <Mono size={9} color={d.status === 'APPROVED' ? 'var(--ok)' : d.status === 'REJECTED' ? 'var(--danger)' : 'var(--muted)'}>
                    {d.status || 'PENDING'}
                  </Mono>
                </div>
              ))}
            </div>
            {regulatorMode && (
              <div style={{ marginTop: 12 }}>
                <button className="btn-primary" onClick={onStatusUpdate} style={{ fontSize: 10, padding: '4px 12px' }}>
                  Update Status →
                </button>
              </div>
            )}
          </div>
        </div>
      </td>
    </tr>
  )
}

// Application Table Root
export default function ApplicationTable({ regulatorMode }) {
  const [apps, setApps]           = useState([])
  const [loading, setLoading]     = useState(true)
  const [error, setError]         = useState(null)
  const [statusFilter, setStatus] = useState('ALL')
  const [search, setSearch]       = useState('')
  const [expanded, setExpanded]   = useState(null)
  const [modalApp, setModalApp]   = useState(null)

  const load = useCallback(() => {
    setLoading(true)
    const params = statusFilter !== 'ALL' ? `?status=${statusFilter}` : ''
    fetch(`${API}/api/applications${params}`)
      .then(r => r.json())
      .then(d => { setApps(d); setError(null) })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [statusFilter])

  useEffect(() => { load() }, [load])

  const filtered = apps.filter(a => {
    const q = search.toLowerCase()
    return !q || (a.approval_name || a.approval_type || '').toLowerCase().includes(q)
      || (a.authority || '').toLowerCase().includes(q)
  })

  return (
    <div style={{ paddingTop: 48, paddingBottom: 64 }}>
      {/* Page header */}
      <div style={{
        borderBottom: '1px solid var(--ink)',
        paddingBottom: 24,
        marginBottom: 32,
        display: 'flex',
        alignItems: 'flex-end',
        justifyContent: 'space-between',
      }}>
        <div>
          <Mono size={11} color="var(--muted)">Approval Management</Mono>
          <h1 style={{ fontFamily: 'Playfair Display, serif', fontWeight: 900, fontSize: 'clamp(36px, 5vw, 56px)', letterSpacing: '-0.03em', color: 'var(--ink)', lineHeight: 0.95, marginTop: 6 }}>
            Applications
          </h1>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 24 }}>
          <Mono size={11}>{filtered.length} Records</Mono>
          <button 
            className="btn-ghost" 
            onClick={() => window.open(`${API}/api/clearpath/export/pdf`, '_blank')}
            style={{ padding: '6px 16px', fontSize: 11 }}
          >
            Export PDF ▼
          </button>
        </div>
      </div>

      {/* Filter bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24, gap: 16 }}>
        {/* Status filters */}
        <div style={{ display: 'flex', gap: 0 }}>
          {STATUS_FILTERS.map(s => (
            <button
              key={s}
              onClick={() => setStatus(s)}
              style={{
                fontFamily: 'IBM Plex Mono, monospace',
                fontSize: 9,
                letterSpacing: '0.10em',
                textTransform: 'uppercase',
                padding: '6px 14px',
                background: statusFilter === s ? 'var(--ink)' : 'transparent',
                color: statusFilter === s ? 'var(--paper)' : 'var(--muted)',
                border: '1px solid var(--subtle)',
                borderRight: 'none',
                cursor: 'pointer',
                transition: 'all 80ms',
              }}
            >
              {s.replace(/_/g, ' ')}
            </button>
          ))}
          <div style={{ width: 1, background: 'var(--subtle)' }} />
        </div>

        {/* Search */}
        <input
          type="search"
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Search applications…"
          style={{
            fontFamily: 'DM Sans, sans-serif',
            fontSize: 13,
            border: 'none',
            borderBottom: '1.5px solid var(--subtle)',
            padding: '6px 0',
            background: 'transparent',
            outline: 'none',
            color: 'var(--ink)',
            width: 220,
          }}
        />
      </div>

      {error && (
        <div style={{ borderLeft: '3px solid var(--danger)', paddingLeft: 12, marginBottom: 16 }}>
          <Mono size={10} color="var(--danger)">{error}</Mono>
        </div>
      )}

      {/* Table */}
      <div style={{ borderTop: '1px solid var(--ink)' }}>
        {loading ? (
          <div style={{ padding: '48px 0', textAlign: 'center' }}>
            <Mono size={10}>Loading…</Mono>
          </div>
        ) : filtered.length === 0 ? (
          <div style={{ padding: '64px 0', textAlign: 'center' }}>
            <div className="text-display" style={{ fontSize: 72, color: 'var(--subtle)' }}>∅</div>
            <div style={{ marginTop: 12, fontFamily: 'DM Sans', fontSize: 13, color: 'var(--muted)' }}>
              No applications found.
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
                <th>Validation</th>
                <th>SLA</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map(app => {
                const isExpanded = expanded === app.id
                return (
                  <>
                    <tr
                      key={app.id}
                      style={{ cursor: 'pointer' }}
                      onClick={() => setExpanded(isExpanded ? null : app.id)}
                    >
                      <td><Mono size={11}>{app.id}</Mono></td>
                      <td style={{ fontWeight: 500 }}>{app.approval_name || app.approval_type}</td>
                      <td style={{ color: 'var(--muted)', fontSize: 12 }}>{app.authority}</td>
                      <td><Chip status={app.status} /></td>
                      <td><ScoreBar score={app.pre_validation_score} /></td>
                      <td><SLAChip slaInfo={app.sla_status} /></td>
                      <td onClick={e => e.stopPropagation()}>
                        <div style={{ display: 'flex', gap: 6 }}>
                          <button
                            className="btn-ghost"
                            style={{ fontSize: 10, padding: '3px 8px' }}
                            onClick={() => setExpanded(isExpanded ? null : app.id)}
                          >
                            {isExpanded ? 'Close' : 'View'}
                          </button>
                          {regulatorMode && (
                            <button
                              className="btn-primary"
                              style={{ fontSize: 10, padding: '3px 8px' }}
                              onClick={() => setModalApp(app)}
                            >
                              Update
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                    {isExpanded && (
                      <ExpandedRow
                        app={app}
                        onValidate={load}
                        regulatorMode={regulatorMode}
                        onStatusUpdate={() => setModalApp(app)}
                      />
                    )}
                  </>
                )
              })}
            </tbody>
          </table>
        )}
      </div>

      {modalApp && (
        <StatusModal
          app={modalApp}
          onClose={() => setModalApp(null)}
          onUpdated={load}
        />
      )}
    </div>
  )
}
