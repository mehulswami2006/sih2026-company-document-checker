/**
 * ComplianceBadge — Compliant is #1A6B1A (rich green), Non-Compliant is #CC2229 (red).
 */
const IconCheck = () => (
  <svg className="w-3 h-3 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2.5}>
    <path strokeLinecap="round" strokeLinejoin="round" d="M2 8l4 4 8-8" />
  </svg>
)

const IconX = () => (
  <svg className="w-3 h-3 shrink-0" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2.5}>
    <path strokeLinecap="round" strokeLinejoin="round" d="M4 4l8 8M12 4l-8 8" />
  </svg>
)

export default function ComplianceBadge({ status }) {
  if (status === 'COMPLIANT') {
    return (
      <span
        className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-[#D8ECDC] text-[#1A6B1A] border border-[#B4DAB9] shadow-xs"
        role="status"
        aria-label="Compliant"
      >
        <IconCheck />
        Compliant
      </span>
    )
  }
  if (status === 'NON_COMPLIANT') {
    return (
      <span
        className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-[#FEE2E2] text-[#CC2229] border border-[#FCA5A5] shadow-xs"
        role="status"
        aria-label="Non-compliant"
      >
        <IconX />
        Non-Compliant
      </span>
    )
  }
  return (
    <span
      className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-canvas-200 text-ink-700 border border-ink-200 shadow-xs"
      role="status"
      aria-label="Pending"
    >
      Pending
    </span>
  )
}
