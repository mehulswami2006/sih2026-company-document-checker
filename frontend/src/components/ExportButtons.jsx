import { useState } from 'react'

const IconDownload = ({ light }) => (
  <svg className={`w-4 h-4 ${light ? 'text-white' : 'text-ink-700'}`} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
    <path strokeLinecap="round" strokeLinejoin="round"
      d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
  </svg>
)

const IconSpinner = () => (
  <div className="spinner !border-white/30 !border-t-white" style={{ width: 14, height: 14, borderWidth: 2 }} />
)

export default function ExportButtons({ showNotification, onDark = true }) {
  const [csvLoading, setCsvLoading] = useState(false)
  const [pdfLoading, setPdfLoading] = useState(false)

  const triggerDownload = (blob, filename) => {
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  const handleExportCSV = async () => {
    setCsvLoading(true)
    try {
      const res = await fetch('/api/export/csv')
      if (!res.ok) throw new Error('Export failed')
      const blob = await res.blob()
      triggerDownload(blob, 'compliance_report.csv')
      showNotification('CSV report exported successfully!', 'success')
    } catch (err) {
      showNotification(`CSV export failed: ${err.message}`, 'error')
    } finally {
      setCsvLoading(false)
    }
  }

  const handleExportPDF = async () => {
    setPdfLoading(true)
    try {
      const res = await fetch('/api/export/pdf')
      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.detail || 'Export failed')
      }
      const blob = await res.blob()
      triggerDownload(blob, 'compliance_report.pdf')
      showNotification('PDF audit report exported successfully!', 'success')
    } catch (err) {
      showNotification(`PDF export failed: ${err.message}`, 'error')
    } finally {
      setPdfLoading(false)
    }
  }

  const btnClass = onDark
    ? "inline-flex items-center gap-2 px-3.5 py-2 rounded-md font-semibold text-xs sm:text-sm bg-white/15 hover:bg-white/25 text-white border border-white/30 transition-all duration-150 active:scale-95 disabled:opacity-40"
    : "btn-secondary"

  return (
    <div className="flex items-center gap-2">
      <button
        id="export-csv-btn"
        onClick={handleExportCSV}
        disabled={csvLoading}
        className={btnClass}
        title="Download compliance data as CSV"
      >
        {csvLoading ? <IconSpinner /> : <IconDownload light={onDark} />}
        <span>Export CSV</span>
      </button>
      <button
        id="export-pdf-btn"
        onClick={handleExportPDF}
        disabled={pdfLoading}
        className={btnClass}
        title="Download formatted PDF report for regulators"
      >
        {pdfLoading ? <IconSpinner /> : <IconDownload light={onDark} />}
        <span>PDF Report</span>
      </button>
    </div>
  )
}
