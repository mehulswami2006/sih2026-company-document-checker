import { useState } from 'react'
import ComplianceBadge from './ComplianceBadge.jsx'

// Clean Icons
const IconChevron = ({ open, isNonCompliant }) => (
  <svg className={`w-4 h-4 transition-transform duration-200 ${
    open ? `rotate-90 ${isNonCompliant ? 'text-[#CC2229]' : 'text-[#1A6B1A]'}` : 'text-ink-700'
  }`} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2.5}>
    <path strokeLinecap="round" strokeLinejoin="round" d="M6 4l4 4-4 4" />
  </svg>
)

const IconTrash = ({ isNonCompliant }) => (
  <svg className={`w-3.5 h-3.5 ${isNonCompliant ? 'text-[#CC2229]' : 'text-ink-500 hover:text-[#CC2229]'}`} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={1.8}>
    <path strokeLinecap="round" strokeLinejoin="round"
      d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H4.084a2.25 2.25 0 01-2.244-2.077L1.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" />
  </svg>
)

const IconCheckCircle = () => (
  <span className="w-5 h-5 rounded-full bg-[#D8ECDC] text-[#1A6B1A] border border-[#B4DAB9] flex items-center justify-center shrink-0 mt-0.5 shadow-xs">
    <svg className="w-3 h-3" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M2 8l4 4 8-8" />
    </svg>
  </span>
)

const IconXCircle = () => (
  <span className="w-5 h-5 rounded-full bg-[#FEE2E2] text-[#CC2229] border border-[#FCA5A5] flex items-center justify-center shrink-0 mt-0.5 shadow-xs">
    <svg className="w-3 h-3" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 4l8 8M12 4l-8 8" />
    </svg>
  </span>
)

const IconAlertCircle = () => (
  <span className="w-5 h-5 rounded-full bg-[#FDF4EC] text-[#E87B2A] border border-[#E87B2A]/50 flex items-center justify-center shrink-0 mt-0.5 shadow-xs">
    <svg className="w-3 h-3" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M8 4v5M8 12v.5" />
    </svg>
  </span>
)

const IconRefresh = () => (
  <svg className="w-3.5 h-3.5" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2}>
    <path strokeLinecap="round" strokeLinejoin="round" d="M13.5 2.5A7 7 0 102 9.5M2 4v5.5h5.5" />
  </svg>
)

const IconEye = () => (
  <svg className="w-3.5 h-3.5" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2}>
    <path strokeLinecap="round" strokeLinejoin="round" d="M1 8s3-5 7-5 7 5 7 5-3 5-7 5-7-5-7-5z" />
    <circle cx="8" cy="8" r="2" />
  </svg>
)

const IconDownloadPdf = () => (
  <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
    <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
  </svg>
)

// Rule metadata & Legal Citations (LM PC Rules, 2011)
const RULE_META = {
  'LM-01': {
    severity: 'critical',
    ref: 'Rule 6(1)(a)',
    citation: 'Mandatory declaration of Maximum Retail Price (MRP) on package.',
    field: 'mrp',
    label: 'MRP Declaration',
  },
  'LM-02': {
    severity: 'critical',
    ref: 'Rule 6(1)(a)',
    citation: 'MRP must explicitly include "Inclusive of all taxes" or "Incl. of all taxes" wording.',
    field: 'mrp_text_raw',
    label: 'MRP Tax Inclusivity',
  },
  'LM-03': {
    severity: 'critical',
    ref: 'Rule 6(1)(b)',
    citation: 'Net quantity declaration in terms of standard weight, measure, or number.',
    field: 'net_quantity',
    label: 'Net Quantity Declaration',
  },
  'LM-04': {
    severity: 'critical',
    ref: 'Rule 6(1)(b)',
    citation: 'Standard metric measurement units (g, kg, ml, l, N, nos, pcs).',
    field: 'net_quantity_unit',
    label: 'Quantity Unit Validity',
  },
  'LM-05': {
    severity: 'critical',
    ref: 'Rule 6(1)(c)',
    citation: 'Full legal name of the manufacturer, packer, or importer.',
    field: 'manufacturer_name',
    label: 'Manufacturer / Packer Name',
  },
  'LM-06': {
    severity: 'critical',
    ref: 'Rule 6(1)(c)',
    citation: 'Complete address with PIN code / postal identification.',
    field: 'manufacturer_address',
    label: 'Manufacturer / Packer Address',
  },
  'LM-07': {
    severity: 'minor',
    ref: 'Rule 6(1)(d)',
    citation: 'Unit sale price declaration (price per g/kg/ml/l) alongside MRP for packaged goods.',
    field: 'unit_price',
    label: 'Unit Sale Price Declaration',
  },
}

function inferOcrConfidence(rule, fields, rawOcr) {
  const meta = RULE_META[rule.rule_id]
  if (!meta) return 'normal'
  if (rule.passed) return 'pass'
  const fieldVal = fields[meta.field]
  if (!fieldVal && rawOcr && rawOcr.length > 40) return 'unclear'
  return 'fail'
}

function imageUrlFromPath(path) {
  if (!path) return null
  const name = String(path).split(/[/\\]/).pop()
  if (!name) return null
  return String(path).includes('sample_data')
    ? `/sample-images/${name}`
    : `/images/${name}`
}

function listingImages(listing) {
  if (Array.isArray(listing.images) && listing.images.length) {
    return listing.images.map(img => ({
      filename: img.filename || String(img.path || '').split(/[/\\]/).pop(),
      url: imageUrlFromPath(img.path || img.filename),
      label: img.label || '',
    })).filter(i => i.url)
  }
  const url = imageUrlFromPath(listing.image_path)
  return url ? [{
    filename: String(listing.image_path).split(/[/\\]/).pop(),
    url,
    label: '',
  }] : []
}

function ImageWithBoxes({ src, alt, boxes = [], className = '' }) {
  return (
    <div className={`relative ${className}`}>
      <img src={src} alt={alt} className="w-full rounded object-contain max-h-48 bg-white" />
      {boxes.filter(b => Array.isArray(b) && b.length === 4).map((b, i) => (
        <div
          key={i}
          className="absolute border-2 border-[#E87B2A] bg-[#E87B2A]/15 pointer-events-none"
          style={{
            left: `${b[0] * 100}%`,
            top: `${b[1] * 100}%`,
            width: `${Math.max(0, (b[2] - b[0]) * 100)}%`,
            height: `${Math.max(0, (b[3] - b[1]) * 100)}%`,
          }}
        />
      ))}
    </div>
  )
}

function getFieldOcrSnippet(ruleId, fields, rawOcr) {
  if (!rawOcr) return null
  const snippets = {
    'LM-01': /(?:MRP|M\.R\.P).{0,60}/i,
    'LM-02': /(?:MRP|M\.R\.P).{0,80}/i,
    'LM-03': /(?:Net\s*(?:Qty|Quantity|Wt|Content|Vol)).{0,40}/i,
    'LM-04': /(?:Net\s*(?:Qty|Quantity|Wt|Content|Vol)).{0,40}/i,
    'LM-05': /(?:Manufactured|Packed|Mfg|Marketed|Imported)\s*by.{0,60}/i,
    'LM-06': /(?:Manufactured|Packed|Mfg|Marketed|Imported)\s*by.{0,120}/i,
    'LM-07': /(?:Unit\s*Price|Price\s*per).{0,50}/i,
  }
  const pattern = snippets[ruleId]
  if (!pattern) return null
  const match = rawOcr.match(pattern)
  return match ? match[0].trim() : null
}

// Checklist-Style Rule Item
function RuleChecklistItem({ rule, fields, rawOcr }) {
  const meta = RULE_META[rule.rule_id] || {
    severity: 'minor',
    ref: 'LM PC Rules',
    citation: 'Packaged Commodities compliance check.',
    label: rule.rule_name,
  }
  const confidence = inferOcrConfidence(rule, fields, rawOcr)
  const ocrSnippet = !rule.passed ? getFieldOcrSnippet(rule.rule_id, fields, rawOcr) : null
  const extractedVal = fields[meta.field]

  return (
    <div className="py-3 border-b border-ink-200 last:border-b-0">
      <div className="flex items-start gap-3">
        {confidence === 'pass' && <IconCheckCircle />}
        {confidence === 'fail' && <IconXCircle />}
        {confidence === 'unclear' && <IconAlertCircle />}

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-xs font-bold text-ink-900">{meta.label}</span>
            <span className="font-mono text-[10px] font-semibold text-ink-800 bg-canvas-100 px-1.5 py-0.5 rounded border border-ink-200">
              {rule.rule_id} &bull; {meta.ref}
            </span>

            {confidence === 'pass' && (
              <span className="text-[10px] font-bold text-[#1A6B1A] bg-[#D8ECDC] px-2 py-0.5 rounded border border-[#B4DAB9]">
                Complies
              </span>
            )}
            {confidence === 'fail' && (
              <span className="text-[10px] font-bold text-[#CC2229] bg-[#FEE2E2] px-2 py-0.5 rounded border border-[#FCA5A5]">
                Violation
              </span>
            )}
            {confidence === 'unclear' && (
              <span className="text-[10px] font-bold text-[#A34B0B] bg-[#FDF4EC] px-2 py-0.5 rounded border border-[#E87B2A]/40">
                Needs Manual Review
              </span>
            )}
          </div>

          {/* Legal Citation line */}
          <div className="text-[11px] text-ink-700 mt-0.5 font-medium">
            {meta.citation}
          </div>

          {/* Explanation */}
          <div className={`text-xs mt-1 leading-relaxed ${rule.passed ? 'text-ink-800 font-normal' : 'text-[#CC2229] font-bold'}`}>
            {rule.reason}
          </div>

          <div className="mt-1.5 flex flex-wrap gap-1.5">
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded border ${
              meta.severity === 'critical'
                ? 'bg-[#FEE2E2] text-[#CC2229] border-[#FCA5A5]'
                : 'bg-canvas-100 text-ink-700 border-ink-200'
            }`}>
              {(rule.severity || meta.severity || 'minor').toUpperCase()}
            </span>
            {typeof rule.confidence === 'number' && (
              <span className="text-[10px] font-bold text-ink-700 bg-canvas-100 px-2 py-0.5 rounded border border-ink-200">
                Confidence {Math.round(rule.confidence * 100)}%
              </span>
            )}
            {rule.image_filename && (
              <span className="text-[10px] font-bold text-ink-700 bg-canvas-100 px-2 py-0.5 rounded border border-ink-200">
                Panel: {rule.image_filename}
              </span>
            )}
          </div>

          {!rule.passed && rule.why && (
            <div className="mt-1.5 text-[11px] text-ink-800 leading-relaxed">
              <span className="font-bold">Why it may be non-compliant: </span>{rule.why}
            </div>
          )}
          {(rule.regulation || meta.citation) && (
            <div className="mt-0.5 text-[11px] text-ink-700 leading-relaxed">
              <span className="font-bold">Regulation: </span>{rule.regulation || `${meta.ref} — ${meta.citation}`}
            </div>
          )}
          {!rule.passed && rule.correction && (
            <div className="mt-0.5 text-[11px] text-[#1A6B1A] leading-relaxed font-medium">
              <span className="font-bold">Recommended correction: </span>{rule.correction}
            </div>
          )}

          {confidence === 'unclear' && (
            <div className="mt-1 text-[11px] text-[#A34B0B] bg-[#FDF4EC] border border-[#E87B2A]/30 rounded px-2.5 py-1 inline-block font-medium">
              &bull; Text on label may be obscured or low resolution — please verify against packaging.
            </div>
          )}

          {/* Evidence verification box */}
          {!rule.passed && (ocrSnippet || extractedVal != null || rule.evidence) && (
            <div className="mt-2.5 grid grid-cols-1 sm:grid-cols-2 gap-2 bg-white rounded-md p-2.5 border border-[#FCA5A5] text-xs">
              {(rule.evidence || ocrSnippet) && (
                <div>
                  <div className="text-[10px] font-bold text-ink-700 uppercase tracking-wider mb-1">
                    Evidence from product
                  </div>
                  <div className="font-mono text-ink-900 font-semibold text-[11px] bg-canvas-50 p-2 rounded border border-ink-200 break-all shadow-xs">
                    "{rule.evidence || ocrSnippet}"
                  </div>
                </div>
              )}
              {extractedVal != null && (
                <div>
                  <div className="text-[10px] font-bold text-ink-700 uppercase tracking-wider mb-1">
                    Extracted Value
                  </div>
                  <div className="font-mono text-ink-900 font-semibold text-[11px] bg-canvas-50 p-2 rounded border border-ink-200 break-all shadow-xs">
                    {String(extractedVal)}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

// Expanded Detail View
function ExpandedRow({ listing, onRefresh }) {
  const isNonCompliant = listing.overall_status === 'NON_COMPLIANT'
  const ef = listing.extracted_fields || {}
  const cr = listing.compliance_result || {}
  const rules = cr.rule_results || []
  const [reviewing, setReviewing] = useState(false)
  const [rechecking, setRechecking] = useState(false)
  const [reviewed, setReviewed] = useState(!!cr.reviewed_at)

  const imageUrl = listing.image_path
    ? listing.image_path.includes('sample_data')
      ? `/sample-images/${listing.image_path.split(/[/\\]/).pop()}`
      : `/images/${listing.image_path.split(/[/\\]/).pop()}`
    : null
  const gallery = listingImages(listing)
  const comparison = listing.comparison || cr.comparison || null
  const ocrPages = listing.ocr_results || []

  const criticalRules = rules.filter(r => (RULE_META[r.rule_id]?.severity ?? 'minor') === 'critical')
  const minorRules    = rules.filter(r => (RULE_META[r.rule_id]?.severity ?? 'minor') === 'minor')

  const handleMarkReviewed = async () => {
    setReviewing(true)
    try {
      const res = await fetch(`/api/listings/${listing.id}/review`, { method: 'PATCH' })
      if (res.ok) { setReviewed(true) }
    } finally { setReviewing(false) }
  }

  const handleRecheck = async () => {
    setRechecking(true)
    try {
      const res = await fetch(`/api/listings/${listing.id}/recheck`, { method: 'POST' })
      if (res.ok) { onRefresh?.() }
    } finally { setRechecking(false) }
  }

  return (
    <div className={`p-4 sm:p-5 border-t space-y-4 ${
      isNonCompliant
        ? 'bg-[#FFF8F8] border-t-[#CC2229] border-l-4 border-l-[#CC2229]'
        : 'bg-[#F4F9F4] border-t-[#1A6B1A] border-l-4 border-l-[#1A6B1A]'
    }`}>
      {/* Top Header Strip: Thumbnail + Product Name + Status */}
      <div className={`flex items-center gap-3.5 pb-3 border-b flex-wrap ${
        isNonCompliant ? 'border-[#FED7D7]' : 'border-[#D4DFD6]'
      }`}>
        {imageUrl ? (
          <img
            src={imageUrl}
            alt={listing.product_name}
            className="w-14 h-14 rounded-md object-cover bg-white shrink-0 shadow-xs border-2 border-[#E87B2A]/60 ring-1 ring-[#E87B2A]/20"
            onError={e => { e.target.style.display = 'none' }}
          />
        ) : (
          <div className="w-14 h-14 rounded-md border border-ink-200 bg-canvas-100 flex items-center justify-center text-ink-600 text-xs font-medium shrink-0">
            No image
          </div>
        )}

        <div className="flex-1 min-w-0">
          <div className="text-sm font-bold text-ink-900 leading-snug">{listing.product_name}</div>
          {listing.source_url && (
            <a
              href={listing.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-[11px] text-[#1A6B1A] underline font-medium break-all"
              onClick={e => e.stopPropagation()}
            >
              {listing.source_url}
            </a>
          )}
          {listing.created_at && (
            <div className="text-[11px] text-ink-600 mt-0.5 font-medium">
              Audited: {new Date(listing.created_at).toLocaleString('en-IN', {
                day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'
              })}
            </div>
          )}
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <ComplianceBadge status={listing.overall_status} />
          {(listing.overall_score != null || cr.overall_score != null) && (
            <span className="text-[11px] font-bold text-ink-800 bg-white px-2.5 py-0.5 rounded-full border border-ink-300">
              Score {listing.overall_score ?? cr.overall_score}%
            </span>
          )}
          {reviewed && (
            <span className="text-[11px] font-bold text-ink-800 bg-canvas-200 px-2.5 py-0.5 rounded-full border border-ink-300">
              &bull; Reviewed
            </span>
          )}
        </div>
      </div>

      {/* Main Two-Column View */}
      <div className="grid grid-cols-1 md:grid-cols-[210px_1fr] gap-5 items-start">
        
        {/* Left column: Label preview + Extracted fields data */}
        <div className="space-y-3">
          {gallery.length > 0 ? (
            <div className="space-y-2">
              {gallery.map(img => {
                const boxes = (cr.rule_results || [])
                  .filter(r => r.image_filename === img.filename && Array.isArray(r.bbox))
                  .map(r => r.bbox)
                return (
                  <div key={img.filename} className="bg-white p-2 rounded-md shadow-xs border-2 border-[#E87B2A]/50 ring-1 ring-[#E87B2A]/15">
                    {img.label && (
                      <div className="text-[10px] font-bold text-ink-700 uppercase tracking-wider mb-1">{img.label}</div>
                    )}
                    <ImageWithBoxes src={img.url} alt={listing.product_name} boxes={boxes} />
                  </div>
                )
              })}
            </div>
          ) : imageUrl ? (
            <div className="bg-white p-2 rounded-md shadow-xs border-2 border-[#E87B2A]/50 ring-1 ring-[#E87B2A]/15">
              <img
                src={imageUrl}
                alt={listing.product_name}
                className="w-full rounded object-contain max-h-48"
              />
            </div>
          ) : null}

          {ocrPages.length > 1 && (
            <details className="text-xs bg-white rounded-md p-2.5 border border-ink-200 shadow-xs">
              <summary className={`font-bold cursor-pointer hover:underline select-none ${
                isNonCompliant ? 'text-[#CC2229]' : 'text-[#1A6B1A]'
              }`}>
                OCR by image ({ocrPages.length} panels)
              </summary>
              <div className="mt-2 space-y-2 max-h-40 overflow-auto">
                {ocrPages.map((page, i) => (
                  <pre key={i} className="text-[10px] font-mono text-ink-900 bg-canvas-50 p-2 rounded whitespace-pre-wrap border border-ink-200">
                    {page.label || page.filename}: {page.text || '(no text)'}
                  </pre>
                ))}
              </div>
            </details>
          )}

          {listing.raw_ocr_text && (
            <details className="text-xs bg-white rounded-md p-2.5 border border-ink-200 shadow-xs">
              <summary className={`font-bold cursor-pointer hover:underline select-none ${
                isNonCompliant ? 'text-[#CC2229]' : 'text-[#1A6B1A]'
              }`}>
                View Raw OCR Text ({listing.raw_ocr_text.length} chars)
              </summary>
              <pre className="mt-2 text-[10px] font-mono text-ink-900 bg-canvas-50 p-2 rounded max-h-36 overflow-auto whitespace-pre-wrap leading-relaxed border border-ink-200">
                {listing.raw_ocr_text}
              </pre>
            </details>
          )}

          <div className={`bg-white rounded-md p-3 shadow-xs space-y-1.5 text-xs border ${
            isNonCompliant ? 'border-[#FED7D7]' : 'border-[#B4DAB9]'
          }`}>
            <div className="text-[10px] font-bold text-ink-700 uppercase tracking-wider pb-1 border-b border-ink-100 flex items-center justify-between">
              <span>Extracted Parameters</span>
              <span className="text-[9px] font-semibold text-ink-500 lowercase">(from pack/listing)</span>
            </div>
            {[
              ['MRP', ef.mrp != null ? `₹ ${ef.mrp}` : null],
              ['Net Quantity', ef.net_quantity != null ? `${ef.net_quantity} ${ef.net_quantity_unit || ''}` : null],
              ['Unit Sale Price', ef.unit_price != null ? `₹ ${ef.unit_price}${ef.unit_price_basis ? ` / ${ef.unit_price_basis}` : ''}` : null],
              ['Company / Marketer', ef.manufacturer_name],
            ].map(([label, val]) => (
              <div key={label} className="flex justify-between items-center gap-2 py-1 border-b border-ink-50 last:border-0">
                <span className="text-ink-700 font-semibold shrink-0">{label}:</span>
                <span className={`font-mono text-right font-bold break-words ${val ? 'text-ink-900 bg-canvas-50 px-1.5 py-0.5 rounded border border-ink-200/60' : 'text-ink-500 italic font-normal'}`}>
                  {val ?? 'Not declared'}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Right column: Regulatory Checklist grouped by Critical vs Minor */}
        <div className="space-y-4">
          
          {/* Critical Regulations Section */}
          <div className={`rounded-md p-4 shadow-xs border ${
            isNonCompliant ? 'bg-white border-[#FCA5A5]' : 'bg-white border-[#B4DAB9]'
          }`}>
            <div className={`flex items-center justify-between gap-2 pb-2 mb-1 border-b ${
              isNonCompliant ? 'border-[#FED7D7]' : 'border-[#D4DFD6]'
            }`}>
              <div className="flex items-center gap-2">
                <span className={`text-xs font-bold uppercase tracking-wider ${
                  isNonCompliant ? 'text-[#CC2229]' : 'text-[#1A6B1A]'
                }`}>
                  Critical Compliance Rules
                </span>
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                  isNonCompliant
                    ? 'bg-[#CC2229] text-white border-[#CC2229]'
                    : 'bg-[#1A6B1A] text-white border-[#1A6B1A]'
                }`}>
                  Mandatory
                </span>
              </div>
              <span className={`text-[11px] font-bold ${
                isNonCompliant ? 'text-[#CC2229]' : 'text-[#1A6B1A]'
              }`}>
                {criticalRules.filter(r => r.passed).length}/{criticalRules.length} passing
              </span>
            </div>

            <div className="divide-y divide-ink-100">
              {criticalRules.map(rule => (
                <RuleChecklistItem key={rule.rule_id} rule={rule} fields={ef} rawOcr={listing.raw_ocr_text} />
              ))}
            </div>
          </div>

          {/* Minor / Recommended Regulations Section */}
          {minorRules.length > 0 && (
            <div className={`bg-white rounded-md p-4 shadow-xs border ${
              isNonCompliant ? 'border-ink-200' : 'border-[#B4DAB9]'
            }`}>
              <div className="flex items-center justify-between gap-2 pb-2 mb-1 border-b border-ink-200">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-ink-900">
                    Additional Statutory Rules
                  </span>
                  <span className="text-[10px] font-bold text-ink-700 bg-canvas-200 px-2 py-0.5 rounded-full border border-ink-200">
                    Recommended
                  </span>
                </div>
                <span className="text-[11px] text-ink-700 font-bold">
                  {minorRules.filter(r => r.passed).length}/{minorRules.length} passing
                </span>
              </div>

              <div className="divide-y divide-ink-100">
                {minorRules.map(rule => (
                  <RuleChecklistItem key={rule.rule_id} rule={rule} fields={ef} rawOcr={listing.raw_ocr_text} />
                ))}
              </div>
            </div>
          )}

          {comparison?.has_listing && (
            <div className="bg-white rounded-md p-4 shadow-xs border border-ink-200">
              <div className="flex items-center justify-between gap-2 pb-2 mb-2 border-b border-ink-200">
                <span className="text-xs font-bold uppercase tracking-wider text-ink-900">
                  Online listing vs physical packaging
                </span>
                <span className="text-[10px] font-bold text-ink-700 bg-canvas-200 px-2 py-0.5 rounded-full border border-ink-200">
                  {(comparison.mismatches || []).length} mismatch{(comparison.mismatches || []).length === 1 ? '' : 'es'}
                </span>
              </div>
              {(comparison.mismatches || []).length === 0 ? (
                <p className="text-xs text-[#1A6B1A] font-semibold">No material listing/pack differences detected.</p>
              ) : (
                <div className="space-y-2">
                  {(comparison.mismatches || []).map((m, i) => (
                    <div key={i} className="text-xs border border-ink-200 rounded-md p-2.5 bg-canvas-50">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-bold text-ink-900">{m.label}</span>
                        <span className="text-[10px] font-bold uppercase px-1.5 py-0.5 rounded border border-ink-200 text-ink-700">
                          {m.severity}
                        </span>
                      </div>
                      <div className="mt-1 text-[11px] text-ink-800">{m.explanation}</div>
                      <div className="mt-1.5 grid grid-cols-1 sm:grid-cols-2 gap-2">
                        <div>
                          <div className="text-[10px] font-bold uppercase text-ink-600">Listing</div>
                          <div className="font-mono text-[11px]">{m.listing_value || '—'}</div>
                        </div>
                        <div>
                          <div className="text-[10px] font-bold uppercase text-ink-600">Packaging</div>
                          <div className="font-mono text-[11px]">{m.packaging_value || '—'}</div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Action Row */}
          <div className="flex items-center gap-2.5 pt-2 flex-wrap">
            <button
              onClick={handleMarkReviewed}
              disabled={reviewing || reviewed}
              className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-md text-xs font-bold transition-all duration-150 active:scale-95 disabled:opacity-50 ${
                reviewed
                  ? 'bg-canvas-200 text-black border border-ink-300'
                  : 'bg-[#E87B2A] hover:bg-[#D96E1F] text-black border border-[#D96E1F] shadow-xs'
              }`}
            >
              <IconEye />
              <span>{reviewed ? 'Marked as Reviewed' : reviewing ? 'Saving…' : 'Mark as Reviewed'}</span>
            </button>

            <button
              onClick={handleRecheck}
              disabled={rechecking}
              className="btn-secondary text-xs px-3.5 py-1.5 font-bold"
            >
              {rechecking ? (
                <><div className="spinner !w-3 !h-3 !border-t-ink-900" /> Auditing…</>
              ) : (
                <><IconRefresh /> Re-run Check</>
              )}
            </button>

            <a
              href={`/api/listings/${listing.id}/pdf`}
              download
              className="btn-secondary text-xs px-3.5 py-1.5 font-bold inline-flex items-center gap-1.5 bg-white text-ink-900 border border-ink-300 hover:border-[#1A6B1A] hover:text-[#1A6B1A] shadow-xs"
              title="Download individual product compliance audit report as PDF"
            >
              <IconDownloadPdf />
              <span>Download PDF Report</span>
            </a>

            {cr.reviewed_at && (
              <span className="text-[11px] text-ink-700 font-medium ml-auto">
                Audited &amp; marked by inspector on {new Date(cr.reviewed_at).toLocaleDateString('en-IN')}
              </span>
            )}
          </div>

        </div>
      </div>
    </div>
  )
}

// ListingRow Component
function ListingRow({ listing, onDelete, onRefresh }) {
  const [expanded, setExpanded] = useState(false)
  const isNonCompliant = listing.overall_status === 'NON_COMPLIANT'
  const cr = listing.compliance_result || {}
  const rules = cr.rule_results || []
  const failedRules = rules.filter(r => !r.passed)
  const date = listing.created_at
    ? new Date(listing.created_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
    : '—'
  const category = listing.category || 'General Packaged Goods'

  return (
    <>
      <tr
        className={`border-b transition-colors cursor-pointer ${
          isNonCompliant
            ? expanded ? 'bg-[#FEF2F2] border-[#FCA5A5]' : 'bg-white hover:bg-[#FFF5F5] border-ink-200'
            : expanded ? 'bg-[#F4F9F4] border-[#B4DAB9]' : 'bg-white hover:bg-[#F2F8F3] border-ink-200'
        }`}
        onClick={() => setExpanded(!expanded)}
        id={`listing-row-${listing.id}`}
      >
        <td className="px-3.5 py-3 w-8 text-center">
          <IconChevron open={expanded} isNonCompliant={isNonCompliant} />
        </td>
        <td className="px-3.5 py-3">
          <div className="flex items-center gap-1.5 flex-wrap">
            <span className="font-bold text-ink-900 text-sm line-clamp-2 max-w-xs leading-snug">
              {listing.product_name}
            </span>
            {category && category !== 'General Packaged Goods' && (
              <span className="text-[10px] font-bold text-ink-700 bg-canvas-100 px-1.5 py-0.5 rounded border border-ink-200 whitespace-nowrap">
                {category}
              </span>
            )}
          </div>
          <div className="text-[11px] text-ink-600 mt-0.5 font-medium">{date}</div>
        </td>
        <td className="px-3.5 py-3">
          <ComplianceBadge status={listing.overall_status} />
        </td>
        <td className="px-3.5 py-3 max-w-xs">
          {failedRules.length === 0 ? (
            <span className="text-xs font-bold text-[#1A6B1A] flex items-center gap-1">
              <svg className="w-3.5 h-3.5" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M2 8l4 4 8-8" />
              </svg>
              All 7 checks passing
            </span>
          ) : (
            <div className="space-y-1">
              {failedRules.slice(0, 2).map(r => (
                <div key={r.rule_id} className="text-xs text-[#CC2229] flex items-center gap-1.5 font-semibold">
                  <span className="font-mono text-[10px] bg-[#FEE2E2] text-[#CC2229] px-1 py-0.2 rounded border border-[#FCA5A5] font-bold">
                    {r.rule_id}
                  </span>
                  <span className="truncate">{r.rule_name}</span>
                </div>
              ))}
              {failedRules.length > 2 && (
                <div className="text-[11px] text-[#CC2229] font-bold">
                  +{failedRules.length - 2} more failed rules
                </div>
              )}
            </div>
          )}
        </td>
        <td className="px-3.5 py-3 text-center">
          <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${
            failedRules.length > 0
              ? 'bg-[#FEE2E2] text-[#CC2229] border border-[#FCA5A5]'
              : 'bg-[#D8ECDC] text-[#1A6B1A] border border-[#B4DAB9]'
          }`}>
            {failedRules.length} / {rules.length}
          </span>
        </td>
        <td className="px-3.5 py-3 text-right">
          <div className="flex items-center justify-end gap-1">
            <a
              href={`/api/listings/${listing.id}/pdf`}
              download
              onClick={(e) => e.stopPropagation()}
              className="p-1.5 rounded text-ink-600 hover:text-[#1A6B1A] hover:bg-canvas-200 transition-colors inline-block"
              title="Download individual product PDF report"
            >
              <IconDownloadPdf />
            </a>
            <button
              id={`delete-listing-${listing.id}`}
              onClick={(e) => { e.stopPropagation(); onDelete(listing.id) }}
              className="p-1.5 rounded hover:bg-canvas-200 transition-colors"
              title="Delete listing"
            >
              <IconTrash isNonCompliant={isNonCompliant} />
            </button>
          </div>
        </td>
      </tr>

      {expanded && (
        <tr>
          <td colSpan={6} className="p-0">
            <ExpandedRow listing={listing} onRefresh={onRefresh} />
          </td>
        </tr>
      )}
    </>
  )
}

// ListingTable Component
export default function ListingTable({ listings, loading, onDelete, onRefresh }) {
  const [viewMode, setViewMode] = useState('table') // 'table' | 'grouped'
  const [collapsedClusters, setCollapsedClusters] = useState({})

  const toggleCluster = (clusterKey) => {
    setCollapsedClusters(prev => ({ ...prev, [clusterKey]: !prev[clusterKey] }))
  }

  if (loading) {
    return (
      <div className="bg-white rounded-md border border-ink-200 p-16 flex flex-col items-center justify-center gap-3 shadow-xs">
        <div className="spinner !w-7 !h-7 !border-t-[#1A6B1A]" />
        <span className="text-xs font-bold text-ink-700">Loading audit records…</span>
      </div>
    )
  }

  if (listings.length === 0) {
    return (
      <div className="bg-white rounded-md border border-ink-200 p-12 text-center shadow-xs">
        <div className="text-3xl mb-2 text-ink-600">📋</div>
        <h3 className="text-base font-bold text-ink-900 mb-1">No Audit Records Found</h3>
        <p className="text-xs text-ink-700 max-w-sm mx-auto mb-4 leading-relaxed font-medium">
          Click "Load 15 Sample Products" to audit standard e-commerce listings, or upload product photos to run a live compliance check.
        </p>
      </div>
    )
  }

  // Group listings by category / similarity cluster
  const clusterMap = {}
  listings.forEach(item => {
    const cat = item.category || 'General Packaged Goods'
    if (!clusterMap[cat]) {
      clusterMap[cat] = []
    }
    clusterMap[cat].push(item)
  })

  const clusterKeys = Object.keys(clusterMap).sort((a, b) => clusterMap[b].length - clusterMap[a].length)

  return (
    <div className="space-y-3">
      {/* View Switcher Controls */}
      <div className="flex items-center justify-between bg-white px-4 py-2.5 rounded-md border border-ink-200 shadow-xs">
        <div className="flex items-center gap-2">
          <span className="text-xs font-bold text-ink-800 uppercase tracking-wider">
            Display Mode:
          </span>
          <div className="inline-flex rounded-md border border-ink-200 p-0.5 bg-canvas-50">
            <button
              type="button"
              onClick={() => setViewMode('table')}
              className={`px-3 py-1 text-xs font-bold rounded transition-all ${
                viewMode === 'table'
                  ? 'bg-white text-ink-900 shadow-xs border border-ink-200'
                  : 'text-ink-600 hover:text-ink-900'
              }`}
            >
              All Listings (Table)
            </button>
            <button
              type="button"
              onClick={() => setViewMode('grouped')}
              className={`px-3 py-1 text-xs font-bold rounded transition-all flex items-center gap-1.5 ${
                viewMode === 'grouped'
                  ? 'bg-[#E87B2A] text-white shadow-xs'
                  : 'text-ink-600 hover:text-ink-900'
              }`}
            >
              <span>Group by Similarity</span>
              <span className={`text-[10px] px-1.5 py-0.2 rounded-full font-extrabold ${
                viewMode === 'grouped' ? 'bg-black/20 text-white' : 'bg-[#E87B2A]/15 text-[#E87B2A]'
              }`}>
                {clusterKeys.length} Groups
              </span>
            </button>
          </div>
        </div>

        <span className="text-xs text-ink-600 font-semibold">
          {listings.length} Product{listings.length !== 1 ? 's' : ''} Audited
        </span>
      </div>

      {viewMode === 'table' ? (
        /* Flat Table View */
        <div className="bg-white rounded-md border border-ink-200 shadow-xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left" id="listings-table">
              <thead>
                <tr className="border-b border-ink-200 bg-canvas-100/90 text-ink-800">
                  <th className="px-3.5 py-2.5 w-8"></th>
                  <th className="px-3.5 py-2.5 text-[11px] font-bold uppercase tracking-wider">Product Name & Category</th>
                  <th className="px-3.5 py-2.5 text-[11px] font-bold uppercase tracking-wider">Compliance Status</th>
                  <th className="px-3.5 py-2.5 text-[11px] font-bold uppercase tracking-wider">Statutory Findings</th>
                  <th className="px-3.5 py-2.5 text-[11px] font-bold uppercase tracking-wider text-center">Violations</th>
                  <th className="px-3.5 py-2.5 text-[11px] font-bold uppercase tracking-wider text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {listings.map(listing => (
                  <ListingRow
                    key={listing.id}
                    listing={listing}
                    onDelete={onDelete}
                    onRefresh={onRefresh}
                  />
                ))}
              </tbody>
            </table>
          </div>
          <div className="px-4 py-2.5 border-t border-ink-200 text-xs text-ink-700 bg-canvas-50 flex items-center justify-between font-medium">
            <span>Showing {listings.length} product listing{listings.length !== 1 ? 's' : ''}</span>
            <span className="text-[11px] text-ink-600 font-semibold">&bull; Click row to expand checklist &amp; label evidence</span>
          </div>
        </div>
      ) : (
        /* Grouped by Similarity / Category Clusters View */
        <div className="space-y-4">
          {clusterKeys.map(catName => {
            const items = clusterMap[catName]
            const isCollapsed = collapsedClusters[catName]
            const compliantCount = items.filter(x => x.overall_status === 'COMPLIANT').length
            const nonCompliantCount = items.length - compliantCount
            const avgScore = Math.round(
              items.reduce((acc, cur) => acc + (cur.overall_score || (cur.overall_status === 'COMPLIANT' ? 100 : 50)), 0) / items.length
            )

            return (
              <div key={catName} className="bg-white rounded-md border border-ink-200 shadow-xs overflow-hidden">
                {/* Cluster Header Banner */}
                <div
                  onClick={() => toggleCluster(catName)}
                  className="px-4 py-3 bg-canvas-100/90 border-b border-ink-200 flex items-center justify-between cursor-pointer hover:bg-canvas-200/70 transition-colors"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className="text-base font-bold text-ink-900 truncate">
                      {catName}
                    </span>
                    <span className="text-xs font-extrabold bg-canvas-200 text-ink-800 px-2 py-0.5 rounded-full border border-ink-300">
                      {items.length} product{items.length !== 1 ? 's' : ''}
                    </span>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <span className="text-[11px] font-bold text-[#1A6B1A] bg-[#D8ECDC] px-2 py-0.5 rounded border border-[#B4DAB9]">
                      {compliantCount} Compliant
                    </span>
                    {nonCompliantCount > 0 && (
                      <span className="text-[11px] font-bold text-[#CC2229] bg-[#FEE2E2] px-2 py-0.5 rounded border border-[#FCA5A5]">
                        {nonCompliantCount} Non-Compliant
                      </span>
                    )}
                    <span className="text-[11px] font-bold text-ink-700 bg-white px-2 py-0.5 rounded border border-ink-200">
                      Score: {avgScore}%
                    </span>
                    <span className="text-xs text-ink-500 font-bold ml-1">
                      {isCollapsed ? '▼' : '▲'}
                    </span>
                  </div>
                </div>

                {/* Cluster Listings Table */}
                {!isCollapsed && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left">
                      <thead>
                        <tr className="border-b border-ink-200 bg-canvas-50 text-ink-700 text-[10px] uppercase font-bold tracking-wider">
                          <th className="px-3.5 py-2 w-8"></th>
                          <th className="px-3.5 py-2">Product Name</th>
                          <th className="px-3.5 py-2">Compliance Status</th>
                          <th className="px-3.5 py-2">Statutory Findings</th>
                          <th className="px-3.5 py-2 text-center">Violations</th>
                          <th className="px-3.5 py-2 text-right">Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {items.map(listing => (
                          <ListingRow
                            key={listing.id}
                            listing={listing}
                            onDelete={onDelete}
                            onRefresh={onRefresh}
                          />
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
