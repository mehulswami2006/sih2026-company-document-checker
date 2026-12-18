import { useState } from 'react'

const API = 'http://localhost:8000'

// Data
const ENTITY_TYPES = [
  'Individual / Proprietorship',
  'Partnership',
  'LLP',
  'Private Limited',
  'Public Limited',
  'Trust / Society / NGO',
]
const SECTORS = [
  'Manufacturing',
  'Food & Beverage',
  'Construction & Real Estate',
  'IT & Services',
  'Retail & Trading',
  'Logistics & Warehousing',
  'Healthcare',
  'Agriculture & Food Processing',
  'Textile',
  'Chemical & Pharma',
]
const DISTRICTS = [
  'Mumbai', 'Pune', 'Nashik', 'Nagpur', 'Aurangabad', 'Thane', 'Navi Mumbai',
  'Solapur', 'Kolhapur', 'Sangli', 'Satara', 'Raigad', 'Ratnagiri', 'Sindhudurg',
  'Dhule', 'Nandurbar', 'Jalgaon', 'Buldhana', 'Akola', 'Washim', 'Amravati',
  'Wardha', 'Yavatmal', 'Hingoli', 'Nanded', 'Latur', 'Osmanabad', 'Beed',
  'Jalna', 'Parbhani', 'Ahmednagar', 'Bhandara', 'Gondiya', 'Gadchiroli',
  'Chandrapur',
]
const SIZES = [
  'Micro (< ₹1 Cr)',
  'Small (₹1–10 Cr)',
  'Medium (₹10–50 Cr)',
  'Large (> ₹50 Cr)',
]
const STAGES = [
  'New Setup (Greenfield)',
  'Expansion',
  'Renewal / Compliance Update',
  'Closure',
]

// Map display values → API values
const SECTOR_MAP     = { 'Manufacturing': 'manufacturing', 'Food & Beverage': 'food', 'Construction & Real Estate': 'construction', 'IT & Services': 'it', 'Retail & Trading': 'retail', 'Logistics & Warehousing': 'logistics', 'Healthcare': 'healthcare', 'Agriculture & Food Processing': 'agriculture', 'Textile': 'textile', 'Chemical & Pharma': 'chemical' }
const ENTITY_MAP     = { 'Individual / Proprietorship': 'proprietorship', 'Partnership': 'partnership', 'LLP': 'llp', 'Private Limited': 'pvt_ltd', 'Public Limited': 'public_ltd', 'Trust / Society / NGO': 'trust' }
const SIZE_MAP       = { 'Micro (< ₹1 Cr)': 'micro', 'Small (₹1–10 Cr)': 'small', 'Medium (₹10–50 Cr)': 'medium', 'Large (> ₹50 Cr)': 'large' }
const STAGE_MAP      = { 'New Setup (Greenfield)': 'greenfield', 'Expansion': 'expansion', 'Renewal / Compliance Update': 'renewal', 'Closure': 'closure' }

// Primitives
function Mono({ children, size = 10, color = 'var(--muted)' }) {
  return (
    <span style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: size, letterSpacing: '0.10em', textTransform: 'uppercase', color }}>
      {children}
    </span>
  )
}

function FieldGroup({ label, required, children }) {
  return (
    <div>
      <label style={{
        fontFamily: 'IBM Plex Mono, monospace',
        fontSize: 9,
        letterSpacing: '0.12em',
        textTransform: 'uppercase',
        color: 'var(--muted)',
        display: 'block',
        marginBottom: 4,
      }}>
        {label}{required && <span style={{ color: 'var(--danger)', marginLeft: 2 }}>*</span>}
      </label>
      {children}
    </div>
  )
}

function Input({ value, onChange, placeholder, type = 'text' }) {
  return (
    <input
      type={type}
      value={value}
      onChange={e => onChange(e.target.value)}
      placeholder={placeholder}
      className="field-input"
    />
  )
}

function Select({ value, onChange, options, placeholder }) {
  return (
    <select value={value} onChange={e => onChange(e.target.value)} className="field-select">
      {placeholder && <option value="">{placeholder}</option>}
      {options.map(o => <option key={o} value={o}>{o}</option>)}
    </select>
  )
}

function Textarea({ value, onChange, placeholder, rows = 4 }) {
  return (
    <textarea
      value={value}
      onChange={e => onChange(e.target.value)}
      placeholder={placeholder}
      rows={rows}
      className="field-textarea"
    />
  )
}

// Step Indicator
function StepBar({ step }) {
  const steps = ['Business Profile', 'Project Details', 'Generating', 'Checklist']
  return (
    <div style={{ marginBottom: 48 }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 0 }}>
        {steps.map((s, i) => {
          const n = i + 1
          const done    = step > n
          const current = step === n
          return (
            <div key={s} style={{ display: 'flex', alignItems: 'flex-start', flex: i < steps.length - 1 ? 1 : 'none' }}>
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', minWidth: 0 }}>
                <div style={{
                  fontFamily: 'Playfair Display, serif',
                  fontWeight: 900,
                  fontSize: 32,
                  lineHeight: 1,
                  color: done ? 'var(--ok)' : current ? 'var(--ikb)' : 'var(--subtle)',
                  letterSpacing: '-0.04em',
                  transition: 'color 200ms',
                }}>
                  {String(n).padStart(2, '0')}
                </div>
                <div style={{
                  fontFamily: 'IBM Plex Mono, monospace',
                  fontSize: 9,
                  letterSpacing: '0.08em',
                  textTransform: 'uppercase',
                  color: current ? 'var(--ink)' : 'var(--muted)',
                  marginTop: 4,
                  transition: 'color 200ms',
                }}>
                  {done ? '✓ ' : ''}{s}
                </div>
              </div>
              {i < steps.length - 1 && (
                <div style={{
                  flex: 1,
                  height: 1,
                  background: done ? 'var(--ink)' : 'var(--subtle)',
                  marginTop: 16,
                  marginLeft: 12,
                  marginRight: 12,
                  transition: 'background 200ms',
                }} />
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}

// Step 1: Business Profile
function Step1({ data, onChange, onNext }) {
  function set(k, v) { onChange({ ...data, [k]: v }) }
  const valid = data.entity_name && data.entity_type && data.sector && data.contact_email && data.contact_phone

  return (
    <div>
      <div style={{ marginBottom: 32 }}>
        <h2 style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 28, letterSpacing: '-0.02em', color: 'var(--ink)', marginBottom: 4 }}>
          Business Profile
        </h2>
        <Mono>Tell us about your business to personalise your checklist</Mono>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 32 }}>
        <div style={{ gridColumn: '1 / -1' }}>
          <FieldGroup label="Entity / Business Name" required>
            <Input value={data.entity_name || ''} onChange={v => set('entity_name', v)} placeholder="e.g. Maharashtra Agro Foods Pvt Ltd" />
          </FieldGroup>
        </div>
        <FieldGroup label="Entity Type" required>
          <Select value={data.entity_type || ''} onChange={v => set('entity_type', v)} options={ENTITY_TYPES} placeholder="Select type" />
        </FieldGroup>
        <FieldGroup label="Sector" required>
          <Select value={data.sector || ''} onChange={v => set('sector', v)} options={SECTORS} placeholder="Select sector" />
        </FieldGroup>
        <div style={{ gridColumn: '1 / -1' }}>
          <FieldGroup label="Sub-Sector">
            <Input value={data.sub_sector || ''} onChange={v => set('sub_sector', v)} placeholder="e.g. Dairy Processing, Automobile Components" />
          </FieldGroup>
        </div>
        <FieldGroup label="Contact Email" required>
          <Input type="email" value={data.contact_email || ''} onChange={v => set('contact_email', v)} placeholder="admin@company.com" />
        </FieldGroup>
        <FieldGroup label="Contact Phone" required>
          <Input value={data.contact_phone || ''} onChange={v => set('contact_phone', v)} placeholder="+91 98000 00000" />
        </FieldGroup>
      </div>
      <div style={{ marginTop: 40, borderTop: '1px solid var(--subtle)', paddingTop: 24 }}>
        <button className="btn-primary" onClick={onNext} disabled={!valid} style={{ opacity: valid ? 1 : 0.4, cursor: valid ? 'pointer' : 'not-allowed' }}>
          Next: Project Details →
        </button>
      </div>
    </div>
  )
}

// Step 2: Project Details
function Step2({ data, onChange, onNext, onBack }) {
  function set(k, v) { onChange({ ...data, [k]: v }) }
  const valid = data.district && data.size && data.stage

  return (
    <div>
      <div style={{ marginBottom: 32 }}>
        <h2 style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 28, letterSpacing: '-0.02em', color: 'var(--ink)', marginBottom: 4 }}>
          Project Details
        </h2>
        <Mono>Location, scale, and stage determine which approvals apply</Mono>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 32 }}>
        <FieldGroup label="District (Maharashtra)" required>
          <Select value={data.district || ''} onChange={v => set('district', v)} options={DISTRICTS} placeholder="Select district" />
        </FieldGroup>
        <FieldGroup label="Project Size" required>
          <Select value={data.size || ''} onChange={v => set('size', v)} options={SIZES} placeholder="Select size" />
        </FieldGroup>
        <FieldGroup label="Stage" required>
          <Select value={data.stage || ''} onChange={v => set('stage', v)} options={STAGES} placeholder="Select stage" />
        </FieldGroup>
        <FieldGroup label="GSTIN">
          <Input value={data.gstin || ''} onChange={v => set('gstin', v)} placeholder="22AAAAA0000A1Z5" />
        </FieldGroup>
        <FieldGroup label="PAN">
          <Input value={data.pan || ''} onChange={v => set('pan', v)} placeholder="AAAAA0000A" />
        </FieldGroup>
        <div style={{ gridColumn: '1 / -1' }}>
          <FieldGroup label="Business Description">
            <Textarea value={data.description || ''} onChange={v => set('description', v)} placeholder="Briefly describe your business activity, products, and scale of operations…" rows={4} />
          </FieldGroup>
        </div>
      </div>
      <div style={{ marginTop: 40, borderTop: '1px solid var(--subtle)', paddingTop: 24, display: 'flex', gap: 12 }}>
        <button className="btn-ghost" onClick={onBack}>← Back</button>
        <button className="btn-primary" onClick={onNext} disabled={!valid} style={{ opacity: valid ? 1 : 0.4, cursor: valid ? 'pointer' : 'not-allowed' }}>
          Generate My Checklist →
        </button>
      </div>
    </div>
  )
}

// Step 3: Generating
function Step3() {
  return (
    <div style={{ padding: '64px 0', textAlign: 'center' }}>
      <div className="text-display" style={{ fontSize: 80, color: 'var(--subtle)', marginBottom: 24, letterSpacing: '-0.04em' }}>
        ···
      </div>
      <h2 style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 24, color: 'var(--ink)', letterSpacing: '-0.02em' }}>
        Analysing Your Profile
      </h2>
      <div style={{ marginTop: 12 }}>
        <Mono size={11}>Gemini AI is determining applicable approvals…</Mono>
      </div>
      <div style={{ marginTop: 32, display: 'flex', justifyContent: 'center', gap: 4 }}>
        {[0, 1, 2].map(i => (
          <div key={i} style={{
            width: 6, height: 6,
            background: 'var(--ikb)',
            borderRadius: '50%',
            animation: `pulse 1.2s ease-in-out ${i * 0.2}s infinite`,
          }} />
        ))}
      </div>
      <style>{`
        @keyframes pulse {
          0%, 80%, 100% { opacity: 0.2; transform: scale(0.8); }
          40% { opacity: 1; transform: scale(1); }
        }
      `}</style>
    </div>
  )
}

// Approval Card
function ApprovalCard({ approval, selected, onToggle, onApply }) {
  const [docsOpen, setDocsOpen] = useState(false)

  return (
    <div
      style={{
        borderTop: '1px solid var(--subtle)',
        padding: '20px 0',
        display: 'grid',
        gridTemplateColumns: 'auto 1fr auto',
        gap: '16px',
        alignItems: 'start',
      }}
    >
      {/* Checkbox col */}
      <div
        onClick={() => onToggle(approval.code)}
        style={{
          width: 18, height: 18,
          border: `2px solid ${selected ? 'var(--ikb)' : '#C8C5BE'}`,
          background: selected ? 'var(--ikb)' : 'transparent',
          cursor: 'pointer',
          flexShrink: 0,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          marginTop: 2,
          transition: 'all 80ms',
        }}
      >
        {selected && <span style={{ color: '#fff', fontSize: 11, lineHeight: 1 }}>✓</span>}
      </div>

      {/* Content col */}
      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
          <span style={{ fontWeight: 600, fontSize: 14, color: 'var(--ink)' }}>{approval.name}</span>
          <Mono size={9} color="var(--muted)">{approval.code}</Mono>
          {approval.is_mandatory && (
            <span style={{
              fontFamily: 'IBM Plex Mono, monospace',
              fontSize: 9,
              letterSpacing: '0.08em',
              textTransform: 'uppercase',
              color: 'var(--danger)',
              border: '1px solid var(--danger)',
              padding: '1px 6px',
            }}>Mandatory</span>
          )}
        </div>
        <div style={{ color: 'var(--muted)', fontSize: 12, marginBottom: 8 }}>{approval.authority}</div>
        <div style={{ display: 'flex', gap: 24, marginBottom: 8 }}>
          <div>
            <Mono size={9} color="#ABABAB">SLA</Mono>
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 12, color: 'var(--ink)', marginTop: 2 }}>{approval.sla_days}d</div>
          </div>
          <div>
            <Mono size={9} color="#ABABAB">Fee</Mono>
            <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: 12, color: 'var(--ink)', marginTop: 2 }}>{approval.fee_range || '—'}</div>
          </div>
          {approval.online_portal && (
            <div>
              <Mono size={9} color="#ABABAB">Portal</Mono>
              <a href={approval.online_portal} target="_blank" rel="noopener noreferrer" style={{ display: 'block', fontFamily: 'IBM Plex Mono, monospace', fontSize: 11, color: 'var(--ikb)', marginTop: 2 }}>
                Open ↗
              </a>
            </div>
          )}
        </div>

        {/* Collapsible docs */}
        {approval.required_documents?.length > 0 && (
          <div>
            <button
              onClick={() => setDocsOpen(p => !p)}
              style={{
                fontFamily: 'IBM Plex Mono, monospace',
                fontSize: 9,
                letterSpacing: '0.08em',
                textTransform: 'uppercase',
                color: 'var(--muted)',
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                padding: 0,
              }}
            >
              {docsOpen ? '▾' : '▸'} {approval.required_documents.length} Documents Required
            </button>
            {docsOpen && (
              <ul style={{ margin: '8px 0 0 0', padding: 0, listStyle: 'none' }}>
                {approval.required_documents.map((d, i) => (
                  <li key={i} style={{
                    fontFamily: 'DM Sans, sans-serif',
                    fontSize: 12,
                    color: 'var(--muted)',
                    padding: '3px 0',
                    borderBottom: '1px solid var(--subtle)',
                    display: 'flex', alignItems: 'center', gap: 8,
                  }}>
                    <span style={{ color: 'var(--subtle)', fontSize: 10 }}>—</span> {d}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>

      {/* Apply button col */}
      <button
        className="btn-ghost"
        onClick={() => onApply(approval)}
        style={{ fontSize: 11, padding: '6px 12px', whiteSpace: 'nowrap' }}
      >
        Apply →
      </button>
    </div>
  )
}

// Step 4: Checklist
function Step4({ result, formData, onNavigate }) {
  const [selected, setSelected] = useState(
    () => new Set((result?.checklist || []).filter(a => a.is_mandatory).map(a => a.code))
  )
  const [saving, setSaving] = useState(false)
  const [error, setError]   = useState(null)
  const [done, setDone]     = useState(false)

  const checklist   = result?.checklist || []
  const mandatory   = checklist.filter(a => a.is_mandatory)
  const recommended = checklist.filter(a => !a.is_mandatory)

  function toggle(code) {
    setSelected(prev => {
      const next = new Set(prev)
      next.has(code) ? next.delete(code) : next.add(code)
      return next
    })
  }

  async function handleCreate() {
    setSaving(true)
    setError(null)
    try {
      // Create applicant
      const sectorKey     = SECTOR_MAP[formData.sector] || formData.sector?.toLowerCase() || 'manufacturing'
      const entityKey     = ENTITY_MAP[formData.entity_type] || 'pvt_ltd'
      const sizeKey       = SIZE_MAP[formData.size] || 'small'
      const stageKey      = STAGE_MAP[formData.stage] || 'greenfield'

      const appRes = await fetch(`${API}/api/applicants`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: formData.entity_name,
          entity_type: entityKey,
          sector: sectorKey,
          location_district: formData.district,
          project_size: sizeKey,
          stage: stageKey,
          gstin: formData.gstin,
          pan: formData.pan,
          contact_email: formData.contact_email,
          contact_phone: formData.contact_phone,
        }),
      })
      if (!appRes.ok) throw new Error('Failed to create applicant profile')
      const applicant = await appRes.json()

      // Create one application per selected approval
      const selectedApprovals = checklist.filter(a => selected.has(a.code))
      for (const approval of selectedApprovals) {
        await fetch(`${API}/api/applications`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            applicant_id: applicant.id,
            approval_code: approval.code,
          }),
        })
      }
      setDone(true)
      setTimeout(() => onNavigate('applications'), 1200)
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  if (done) {
    return (
      <div style={{ padding: '64px 0', textAlign: 'center' }}>
        <div className="text-display" style={{ fontSize: 72, color: 'var(--ok)' }}>✓</div>
        <div style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 22, marginTop: 16 }}>Applications Created</div>
        <Mono size={10}>Redirecting to your applications…</Mono>
      </div>
    )
  }

  return (
    <div>
      <div style={{ marginBottom: 32 }}>
        <h2 style={{ fontFamily: 'Playfair Display, serif', fontWeight: 700, fontSize: 28, letterSpacing: '-0.02em', color: 'var(--ink)', marginBottom: 4 }}>
          Your Approval Checklist
        </h2>
        <div style={{ display: 'flex', gap: 20, alignItems: 'center', marginBottom: 16 }}>
          <Mono>{result?.total || 0} approvals identified</Mono>
          <span style={{ color: 'var(--subtle)' }}>·</span>
          <Mono color="var(--danger)">{result?.mandatory_count || 0} mandatory</Mono>
          <span style={{ color: 'var(--subtle)' }}>·</span>
          <Mono color="var(--muted)">{result?.optional_count || 0} recommended</Mono>
          <span style={{ color: 'var(--subtle)' }}>·</span>
          <Mono color="var(--warn)">Est. {result?.estimated_total_days || 0} days critical path</Mono>
        </div>
        {result?.ai_notes && (
          <div style={{
            borderLeft: '3px solid var(--ikb)',
            paddingLeft: 16,
            marginBottom: 24,
            background: '#F0F4FF',
            padding: '12px 16px',
          }}>
            <Mono size={9} color="var(--ikb)">AI Advisory</Mono>
            <p style={{ fontFamily: 'DM Sans, sans-serif', fontSize: 13, color: 'var(--ink)', marginTop: 6, lineHeight: 1.6 }}>
              {result.ai_notes}
            </p>
          </div>
        )}
      </div>

      {/* Mandatory */}
      {mandatory.length > 0 && (
        <div style={{ marginBottom: 32 }}>
          <div style={{ borderTop: '2px solid var(--ink)', paddingTop: 8, marginBottom: 8 }}>
            <Mono size={11} color="var(--danger)">● Mandatory Approvals</Mono>
          </div>
          {mandatory.map(a => (
            <ApprovalCard
              key={a.code}
              approval={a}
              selected={selected.has(a.code)}
              onToggle={toggle}
              onApply={ap => setSelected(prev => new Set([...prev, ap.code]))}
            />
          ))}
        </div>
      )}

      {/* Recommended */}
      {recommended.length > 0 && (
        <div style={{ marginBottom: 32 }}>
          <div style={{ borderTop: '2px solid var(--subtle)', paddingTop: 8, marginBottom: 8 }}>
            <Mono size={11} color="var(--warn)">● Recommended Approvals</Mono>
          </div>
          {recommended.map(a => (
            <ApprovalCard
              key={a.code}
              approval={a}
              selected={selected.has(a.code)}
              onToggle={toggle}
              onApply={ap => setSelected(prev => new Set([...prev, ap.code]))}
            />
          ))}
        </div>
      )}

      {error && (
        <div style={{ borderLeft: '3px solid var(--danger)', paddingLeft: 12, marginBottom: 16 }}>
          <Mono size={10} color="var(--danger)">{error}</Mono>
        </div>
      )}

      <div style={{ borderTop: '1px solid var(--ink)', paddingTop: 24, display: 'flex', alignItems: 'center', gap: 16 }}>
        <button
          className="btn-primary"
          onClick={handleCreate}
          disabled={saving || selected.size === 0}
          style={{ opacity: (saving || selected.size === 0) ? 0.4 : 1 }}
        >
          {saving ? 'Creating…' : `Create Profile & Start ${selected.size} Application${selected.size !== 1 ? 's' : ''} →`}
        </button>
        <Mono size={9}>{selected.size} selected</Mono>
      </div>
    </div>
  )
}

// Wizard Root
export default function ChecklistWizard({ onNavigate }) {
  const [step, setStep]     = useState(1)
  const [formData, setForm] = useState({})
  const [result, setResult] = useState(null)
  const [error, setError]   = useState(null)

  async function generate() {
    setStep(3)
    setError(null)
    try {
      const sectorKey = SECTOR_MAP[formData.sector]     || formData.sector?.toLowerCase()     || 'manufacturing'
      const entityKey = ENTITY_MAP[formData.entity_type]|| 'pvt_ltd'
      const sizeKey   = SIZE_MAP[formData.size]         || 'small'
      const stageKey  = STAGE_MAP[formData.stage]       || 'greenfield'

      const res = await fetch(`${API}/api/checklist/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sector: sectorKey,
          entity_type: entityKey,
          size: sizeKey,
          stage: stageKey,
          district: formData.district || 'Pune',
          description: formData.description || '',
        }),
      })
      if (!res.ok) throw new Error(`API error ${res.status}`)
      const data = await res.json()
      setResult(data)
      setStep(4)
    } catch (e) {
      setError(e.message)
      setStep(2)
    }
  }

  return (
    <div style={{ paddingTop: 48, paddingBottom: 64, maxWidth: 800 }}>
      <StepBar step={step} />

      {error && (
        <div style={{ borderLeft: '3px solid var(--danger)', paddingLeft: 12, marginBottom: 24 }}>
          <Mono size={10} color="var(--danger)">{error}</Mono>
        </div>
      )}

      {step === 1 && (
        <Step1
          data={formData}
          onChange={setForm}
          onNext={() => setStep(2)}
        />
      )}
      {step === 2 && (
        <Step2
          data={formData}
          onChange={setForm}
          onNext={generate}
          onBack={() => setStep(1)}
        />
      )}
      {step === 3 && <Step3 />}
      {step === 4 && result && (
        <Step4
          result={result}
          formData={formData}
          onNavigate={onNavigate}
        />
      )}
    </div>
  )
}
