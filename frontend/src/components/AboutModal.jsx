import { useEffect } from 'react'

export default function AboutModal({ isOpen, onClose }) {
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose()
    }
    if (isOpen) {
      document.body.style.overflow = 'hidden'
      window.addEventListener('keydown', handleKeyDown)
    }
    return () => {
      document.body.style.overflow = 'unset'
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [isOpen, onClose])

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 overflow-y-auto">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/60 backdrop-blur-xs transition-opacity animate-fade-in"
        onClick={onClose}
      />

      {/* Modal Dialog */}
      <div className="relative bg-white rounded-xl shadow-2xl border border-ink-200 w-full max-w-3xl overflow-hidden z-10 animate-slide-up max-h-[90vh] flex flex-col my-auto">
        
        {/* Modal Header */}
        <div className="bg-[#1A6B1A] text-white p-5 sm:p-6 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-bold uppercase tracking-wider bg-ember-500 text-white px-2.5 py-0.5 rounded-full shadow-xs">
                About the Initiative
              </span>
              <span className="text-xs text-forest-100 font-medium hidden sm:inline">
                Axelion Group
              </span>
            </div>
            <h2 className="text-xl sm:text-2xl font-extrabold text-white mt-1.5 tracking-tight">
              Legal Metrology Compliance Checker
            </h2>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-full bg-white/15 hover:bg-white/25 flex items-center justify-center text-white transition-colors cursor-pointer shrink-0"
            title="Close"
          >
            <svg className="w-4 h-4" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 3l10 10M13 3L3 13" />
            </svg>
          </button>
        </div>

        {/* Modal Body (Scrollable) */}
        <div className="p-5 sm:p-6 overflow-y-auto space-y-6 text-ink-900 text-sm">
          
          {/* Mission & Background */}
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-forest-700 mb-1">
              Why We Built This
            </h3>
            <p className="text-black font-medium leading-relaxed">
              Created by <strong className="text-forest-700">Axelion Group</strong>, this platform is an automated compliance intelligence tool built to protect Indian consumers from predatory and non-compliant packaging practices across major e-commerce marketplaces (Amazon, Flipkart, Blinkit, Zepto, and Instamart).
            </p>
          </div>

          {/* Problems Faced by Regular Customers */}
          <div className="bg-[#FFF5F5] border border-[#FCA5A5] rounded-lg p-4 space-y-2.5">
            <h3 className="text-xs font-bold uppercase tracking-wider text-[#CC2229] flex items-center gap-1.5">
              <span>⚠️</span>
              <span>Consumer Problems We Are Tackling</span>
            </h3>
            <p className="text-xs text-black font-medium leading-relaxed">
              Millions of packaged goods sold online violate statutory provisions of the <strong>Legal Metrology (Packaged Commodities) Rules, 2011</strong>, directly harming everyday consumers:
            </p>
            <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs text-black font-medium pt-1">
              <li className="bg-white p-2.5 rounded border border-[#FED7D7] shadow-xs">
                <span className="font-bold text-[#CC2229] block mb-0.5">&bull; Hidden Surcharges & Taxes</span>
                Sellers omit <em>"Inclusive of all taxes"</em> or add hidden delivery/handling fees above the printed MRP.
              </li>
              <li className="bg-white p-2.5 rounded border border-[#FED7D7] shadow-xs">
                <span className="font-bold text-[#CC2229] block mb-0.5">&bull; Shrinkflation & Deceptive Quantities</span>
                Products use non-standard units (e.g. "pack of 1" instead of grams/millilitres) to obscure price-per-quantity increases.
              </li>
              <li className="bg-white p-2.5 rounded border border-[#FED7D7] shadow-xs">
                <span className="font-bold text-[#CC2229] block mb-0.5">&bull; Ghost Manufacturers & Zero Redressal</span>
                Missing or partial manufacturer addresses leave consumers with no consumer court recourse or refund address.
              </li>
              <li className="bg-white p-2.5 rounded border border-[#FED7D7] shadow-xs">
                <span className="font-bold text-[#CC2229] block mb-0.5">&bull; Missing Unit Sale Pricing</span>
                Absence of mandatory price-per-gram (₹/g) or price-per-ml prevents consumers from comparing actual product value across brands.
              </li>
            </ul>
          </div>

          {/* End-to-End System Workflow */}
          <div className="space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-forest-700">
              System Architecture &amp; Workflow
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <div className="bg-[#F4F9F4] border border-[#B4DAB9] rounded-lg p-3 space-y-1">
                <div className="w-6 h-6 rounded-full bg-[#1A6B1A] text-white font-bold text-xs flex items-center justify-center">
                  1
                </div>
                <div className="font-bold text-xs text-[#1A6B1A]">Image &amp; OCR Engine</div>
                <div className="text-[11px] text-ink-700 leading-relaxed font-medium">
                  Processes physical label photos using Tesseract OCR with adaptive image binarization and contrast filtering.
                </div>
              </div>

              <div className="bg-[#F4F9F4] border border-[#B4DAB9] rounded-lg p-3 space-y-1">
                <div className="w-6 h-6 rounded-full bg-[#1A6B1A] text-white font-bold text-xs flex items-center justify-center">
                  2
                </div>
                <div className="font-bold text-xs text-[#1A6B1A]">LLM + Regex Parser</div>
                <div className="text-[11px] text-ink-700 leading-relaxed font-medium">
                  Dual-tier parsing (Gemini Flash + deterministic regex) extracts MRP, tax language, net weight, units, and manufacturer PIN.
                </div>
              </div>

              <div className="bg-[#F4F9F4] border border-[#B4DAB9] rounded-lg p-3 space-y-1">
                <div className="w-6 h-6 rounded-full bg-[#1A6B1A] text-white font-bold text-xs flex items-center justify-center">
                  3
                </div>
                <div className="font-bold text-xs text-[#1A6B1A]">Rule Audit &amp; Export</div>
                <div className="text-[11px] text-ink-700 leading-relaxed font-medium">
                  Evaluates Rule 6(1)(a)-(d) &amp; Rule 18 mandates, flags violations, and exports regulator-ready PDF and CSV reports.
                </div>
              </div>
            </div>
          </div>

          {/* Statutory Mandates Checked */}
          <div className="bg-canvas-50 rounded-lg p-3.5 border border-ink-200">
            <h4 className="text-xs font-bold text-black uppercase tracking-wider mb-2">
              Statutory Rules Verified Under Indian Law
            </h4>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[11px] text-black font-medium">
              <div>&bull; <strong>Rule 6(1)(a):</strong> Maximum Retail Price (MRP) Declaration</div>
              <div>&bull; <strong>Rule 6(1)(a):</strong> "Inclusive of all taxes" Tax Disclosure</div>
              <div>&bull; <strong>Rule 6(1)(b):</strong> Net Quantity in Standard Metric Units</div>
              <div>&bull; <strong>Rule 6(1)(c):</strong> Complete Manufacturer / Packer Name</div>
              <div>&bull; <strong>Rule 6(1)(c):</strong> Manufacturer Postal Address &amp; PIN</div>
              <div>&bull; <strong>Rule 18:</strong> Unit Sale Price (Price per g/kg/ml/L)</div>
            </div>
          </div>

        </div>

        {/* Modal Footer */}
        <div className="bg-canvas-100 p-4 border-t border-ink-200 flex items-center justify-between flex-wrap gap-2 text-xs">
          <span className="font-bold text-ink-700">
            Engineered by <strong className="text-forest-700">Axelion Group</strong>
          </span>
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-black hover:bg-ink-800 text-white font-bold rounded-md shadow-xs transition-colors cursor-pointer"
          >
            Close
          </button>
        </div>

      </div>
    </div>
  )
}
