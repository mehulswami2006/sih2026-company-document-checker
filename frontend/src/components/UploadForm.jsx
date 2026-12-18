import { useState, useRef } from 'react'
import ScreenCapture from './ScreenCapture'

const IMAGE_LABELS = [
  'Front packaging',
  'Back packaging',
  'Side panel',
  'Nutrition panel',
  'Ingredients panel',
  'Other',
]

const IconUpload = () => (
  <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
    <path strokeLinecap="round" strokeLinejoin="round"
      d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
  </svg>
)

const IconImage = () => (
  <svg className="w-8 h-8 text-ink-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.4}>
    <path strokeLinecap="round" strokeLinejoin="round"
      d="M2.25 15.75l5.159-5.159a2.25 2.25 0 013.182 0l5.159 5.159m-1.5-1.5l1.409-1.409a2.25 2.25 0 013.182 0l2.909 2.909m-18 3.75h16.5a1.5 1.5 0 001.5-1.5V6a1.5 1.5 0 00-1.5-1.5H3.75A1.5 1.5 0 002.25 6v12a1.5 1.5 0 001.5 1.5zm10.5-11.25h.008v.008h-.008V8.25zm.375 0a.375.375 0 11-.75 0 .375.375 0 01.75 0z" />
  </svg>
)

export default function UploadForm({ onSuccess, showNotification }) {
  const [mode, setMode] = useState('single') // 'single' | 'batch'
  const [dragging, setDragging] = useState(false)
  const [imageItems, setImageItems] = useState([])
  const [productName, setProductName] = useState('')
  const [listingText, setListingText] = useState('')
  const [productUrl, setProductUrl] = useState('')
  const [snapshot, setSnapshot] = useState(null)
  const [scrapedFilenames, setScrapedFilenames] = useState([])
  const [scrapeWarning, setScrapeWarning] = useState('')
  const [scraping, setScraping] = useState(false)
  const [uploading, setUploading] = useState(false)
  const fileInputRef = useRef(null)
  const abortControllerRef = useRef(null)

  // Batch upload state
  const [batchItems, setBatchItems] = useState([])
  const [batchUrlInput, setBatchUrlInput] = useState('')
  const [batchScraping, setBatchScraping] = useState(false)
  const [batchScrapeWarning, setBatchScrapeWarning] = useState('')
  const [batchUploading, setBatchUploading] = useState(false)
  const [expandedBatchKey, setExpandedBatchKey] = useState(null)
  const batchFileInputRef = useRef(null)

  const handleCancelAudit = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
      abortControllerRef.current = null
    }
    setUploading(false)
    setBatchUploading(false)
    showNotification('Audit stopped. Your items and details are preserved so you can edit them.', 'info')
  }

  const addFiles = (fileList) => {
    const incoming = Array.from(fileList || []).filter(f => f && f.type.startsWith('image/'))
    if (!incoming.length) {
      showNotification('Please select valid image files.', 'error')
      return
    }
    const next = incoming.map((file, i) => ({
      key: `${Date.now()}-${i}-${file.name}`,
      file,
      preview: URL.createObjectURL(file),
      label: IMAGE_LABELS[Math.min(i, IMAGE_LABELS.length - 1)],
      scrapedFilename: null,
    }))
    setImageItems(prev => [...prev, ...next])
    if (!productName && incoming[0]) {
      setProductName(incoming[0].name.replace(/\.[^.]+$/, '').replace(/[-_]/g, ' '))
    }
  }

  const addBatchFiles = (fileList) => {
    const incoming = Array.from(fileList || []).filter(f => f && f.type.startsWith('image/'))
    if (!incoming.length) {
      showNotification('Please select valid image files.', 'error')
      return
    }
    const next = incoming.map((file, i) => {
      const cleanName = file.name.replace(/\.[^.]+$/, '').replace(/[-_]/g, ' ')
      return {
        key: `batch-${Date.now()}-${i}-${file.name}`,
        type: 'file',
        file,
        preview: URL.createObjectURL(file),
        productName: cleanName.length > 2 ? cleanName : `Product ${batchItems.length + i + 1}`,
        listingText: '',
      }
    })
    setBatchItems(prev => [...prev, ...next])
    showNotification(`Added ${incoming.length} product image(s) to batch queue.`, 'info')
  }

  const handleBatchCapture = (file) => {
    addBatchFiles([file])
    showNotification('Screen capture added to batch queue!', 'success')
  }

  const handleBatchUrlAdd = async () => {
    if (!batchUrlInput.trim()) {
      showNotification('Paste one or more Amazon, Flipkart, or Blinkit product URLs.', 'error')
      return
    }

    const rawUrls = batchUrlInput
      .split(/[\n,]+/)
      .map(u => u.trim())
      .filter(u => u.startsWith('http://') || u.startsWith('https://'))

    if (!rawUrls.length) {
      showNotification('Please enter valid product URLs (http/https).', 'error')
      return
    }

    setBatchScraping(true)
    setBatchScrapeWarning('')
    showNotification(`Fetching ${rawUrls.length} product listing(s)…`, 'info')

    let fetchedCount = 0
    let failedCount = 0

    for (let i = 0; i < rawUrls.length; i++) {
      const u = rawUrls[i]
      try {
        const res = await fetch('/api/scrape', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url: u }),
        })
        const data = await res.json()
        if (!res.ok || data.ok === false) {
          failedCount++
          continue
        }

        const newItem = {
          key: `batch-url-${Date.now()}-${i}`,
          type: 'scraped',
          file: null,
          productName: data.product_name || `Scraped Product ${batchItems.length + fetchedCount + 1}`,
          preview: data.images?.[0]?.url || '',
          sourceUrl: data.source_url || u,
          listingText: data.listing_text || '',
          snapshot: data.snapshot || null,
          scrapedFilenames: data.scraped_filenames || [],
          platform: data.snapshot?.platform || 'e-commerce',
          imagesCount: (data.images || []).length,
        }

        setBatchItems(prev => [...prev, newItem])
        fetchedCount++
      } catch (err) {
        failedCount++
      }
    }

    setBatchScraping(false)
    setBatchUrlInput('')

    if (fetchedCount > 0) {
      showNotification(`Successfully added ${fetchedCount} product(s) from URL(s) to batch queue!`, 'success')
    }
    if (failedCount > 0) {
      setBatchScrapeWarning(`${failedCount} URL(s) could not be fetched. You can upload photos manually.`)
      showNotification(`${failedCount} URL(s) failed to scrape.`, 'error')
    }
  }

  const handleCapture = (file) => {
    addFiles([file])
    showNotification('Screen region captured! Add a product name and run the audit.', 'success')
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    if (mode === 'single') {
      addFiles(e.dataTransfer.files)
    } else {
      addBatchFiles(e.dataTransfer.files)
    }
  }

  const removeImage = (key) => {
    setImageItems(prev => prev.filter(item => item.key !== key))
  }

  const removeBatchItem = (key) => {
    setBatchItems(prev => prev.filter(item => item.key !== key))
    if (expandedBatchKey === key) setExpandedBatchKey(null)
  }

  const updateBatchItemName = (key, name) => {
    setBatchItems(prev => prev.map(item => item.key === key ? { ...item, productName: name } : item))
  }

  const updateBatchItemDescription = (key, desc) => {
    setBatchItems(prev => prev.map(item => item.key === key ? { ...item, listingText: desc } : item))
  }

  const setLabel = (key, label) => {
    setImageItems(prev => prev.map(item => item.key === key ? { ...item, label } : item))
  }

  const handleScrape = async () => {
    if (!productUrl.trim()) {
      showNotification('Paste an Amazon India, Flipkart, or Blinkit product URL.', 'error')
      return
    }
    setScraping(true)
    setScrapeWarning('')
    try {
      const res = await fetch('/api/scrape', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: productUrl.trim() }),
      })
      const data = await res.json()
      if (!res.ok || data.ok === false) {
        setScrapeWarning(data.detail || 'Could not fetch this product page. Upload packaging photos manually.')
        showNotification(data.detail || 'Scrape failed — continue with a manual upload.', 'error')
        return
      }
      setSnapshot(data.snapshot || null)
      setScrapedFilenames(data.scraped_filenames || [])
      if (data.product_name) setProductName(data.product_name)
      if (data.listing_text) setListingText(data.listing_text)
      const remote = (data.images || []).map((img, i) => ({
        key: `scrape-${img.filename}-${i}`,
        file: null,
        preview: img.url,
        label: img.label || IMAGE_LABELS[Math.min(i, IMAGE_LABELS.length - 1)],
        scrapedFilename: img.filename,
      }))
      if (remote.length) {
        setImageItems(prev => [...prev, ...remote])
      }
      const warn = (data.warnings || []).join(' ')
      if (warn) setScrapeWarning(warn)
      showNotification('Product listing fetched. Review images, then run the audit.', 'success')
    } catch (err) {
      setScrapeWarning(`Could not fetch the listing (${err.message}). Continue with a manual upload.`)
      showNotification('Scrape failed — you can still upload photos manually.', 'error')
    } finally {
      setScraping(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!productName.trim()) {
      showNotification('Please enter a product name.', 'error')
      return
    }
    const hasImages = imageItems.length > 0 || scrapedFilenames.length > 0
    if (!hasImages && !listingText.trim()) {
      showNotification('Upload packaging images, or paste a product URL / listing text.', 'error')
      return
    }

    const controller = new AbortController()
    abortControllerRef.current = controller
    setUploading(true)

    try {
      const formData = new FormData()
      formData.append('product_name', productName.trim())
      if (listingText.trim()) formData.append('listing_text', listingText.trim())
      if (productUrl.trim()) formData.append('source_url', productUrl.trim())
      if (snapshot) formData.append('listing_snapshot', JSON.stringify(snapshot))

      const labels = []
      imageItems.forEach(item => {
        if (item.file) {
          formData.append('images', item.file)
          labels.push(item.label)
        }
      })
      formData.append('image_labels', JSON.stringify(labels))
      const names = [
        ...scrapedFilenames,
        ...imageItems.map(i => i.scrapedFilename).filter(Boolean),
      ]
      if (names.length) {
        formData.append('scraped_filenames', JSON.stringify([...new Set(names)]))
      }

      const res = await fetch('/api/upload', {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Upload failed')

      // ONLY clear form on successful completion
      setImageItems([])
      setProductName('')
      setListingText('')
      setProductUrl('')
      setSnapshot(null)
      setScrapedFilenames([])
      if (fileInputRef.current) fileInputRef.current.value = ''

      if (data.warnings?.length) {
        showNotification(data.warnings[0], 'info')
      }
      onSuccess()
    } catch (err) {
      if (err.name === 'AbortError') {
        // Handled cleanly by handleCancelAudit without clearing items
        return
      }
      showNotification(`Audit failed: ${err.message}`, 'error')
    } finally {
      setUploading(false)
      abortControllerRef.current = null
    }
  }

  const handleBatchSubmit = async (e) => {
    e.preventDefault()
    if (!batchItems.length) {
      showNotification('Please add at least one product (via URL or image upload) for batch auditing.', 'error')
      return
    }

    const controller = new AbortController()
    abortControllerRef.current = controller
    setBatchUploading(true)

    try {
      const formData = new FormData()
      const fileNames = []
      const fileDescriptions = []
      const scrapedList = []

      batchItems.forEach(item => {
        if (item.type === 'file' && item.file) {
          formData.append('images', item.file)
          fileNames.push(item.productName || item.file.name)
          fileDescriptions.push(item.listingText || '')
        } else if (item.type === 'scraped') {
          scrapedList.push({
            product_name: item.productName,
            source_url: item.sourceUrl,
            listing_text: item.listingText,
            snapshot: item.snapshot,
            scraped_filenames: item.scrapedFilenames,
          })
        }
      })

      if (fileNames.length) {
        formData.append('product_names', JSON.stringify(fileNames))
        formData.append('listing_texts', JSON.stringify(fileDescriptions))
      }
      if (scrapedList.length) {
        formData.append('scraped_items', JSON.stringify(scrapedList))
      }

      const res = await fetch('/api/batch-upload', {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Batch upload failed')

      // ONLY clear batch items on successful completion
      setBatchItems([])
      setBatchUrlInput('')
      setBatchScrapeWarning('')
      if (batchFileInputRef.current) batchFileInputRef.current.value = ''

      showNotification(
        `Batch complete: ${data.total_processed} products audited and grouped into ${data.clusters?.length || 1} similarity clusters!`,
        'success'
      )
      onSuccess()
    } catch (err) {
      if (err.name === 'AbortError') {
        // Handled cleanly by handleCancelAudit without clearing items
        return
      }
      showNotification(`Batch audit failed: ${err.message}`, 'error')
    } finally {
      setBatchUploading(false)
      abortControllerRef.current = null
    }
  }

  return (
    <div className="bg-white rounded-md p-5 border border-ink-200 shadow-xs">
      {/* Mode Switcher Tabs */}
      <div className="flex border-b border-ink-200 mb-4">
        <button
          type="button"
          onClick={() => setMode('single')}
          className={`pb-2 px-3 text-xs font-bold transition-all border-b-2 ${
            mode === 'single'
              ? 'border-[#E87B2A] text-[#E87B2A]'
              : 'border-transparent text-ink-600 hover:text-ink-900'
          }`}
        >
          Single Product (Multi-Panel)
        </button>
        <button
          type="button"
          onClick={() => setMode('batch')}
          className={`pb-2 px-3 text-xs font-bold transition-all border-b-2 flex items-center gap-1.5 ${
            mode === 'batch'
              ? 'border-[#E87B2A] text-[#E87B2A]'
              : 'border-transparent text-ink-600 hover:text-ink-900'
          }`}
        >
          <span>Batch Upload (Different Products)</span>
          <span className="bg-[#E87B2A]/15 text-[#E87B2A] text-[10px] px-1.5 py-0.2 rounded-full font-bold">
            Group Similar
          </span>
        </button>
      </div>

      {mode === 'single' ? (
        <form onSubmit={handleSubmit} className="space-y-4" id="upload-form">
          <div>
            <label className="label text-xs font-bold text-ink-900 uppercase tracking-wider block mb-1.5" htmlFor="product-url-input">
              Product URL <span className="text-ink-500 font-normal lowercase">(Amazon / Flipkart / Blinkit)</span>
            </label>
            <div className="flex gap-2">
              <input
                id="product-url-input"
                type="url"
                className="input-field font-medium flex-1"
                placeholder="https://www.amazon.in/…"
                value={productUrl}
                onChange={(e) => setProductUrl(e.target.value)}
              />
              <button
                type="button"
                onClick={handleScrape}
                disabled={scraping}
                className="btn-secondary shrink-0 px-3 font-bold text-xs"
              >
                {scraping ? 'Fetching…' : 'Fetch'}
              </button>
            </div>
            <p className="text-[11px] text-ink-600 mt-1 font-medium leading-relaxed">
              Optional. If fetch fails, continue with packaging photos below.
            </p>
            {scrapeWarning && (
              <div className="mt-2 text-[11px] font-medium text-[#A34B0B] bg-[#FDF4EC] border border-[#E87B2A]/40 rounded px-2.5 py-1.5">
                {scrapeWarning}
              </div>
            )}
          </div>

          <ScreenCapture onCapture={handleCapture} showNotification={showNotification} />
          <div className="flex items-center gap-2 my-1">
            <div className="flex-1 h-px bg-ink-200" />
            <span className="text-xs text-ink-400 font-medium">or</span>
            <div className="flex-1 h-px bg-ink-200" />
          </div>

          <div>
            <label className="label text-xs font-bold text-ink-900 uppercase tracking-wider block mb-1.5">
              Packaging Photos <span className="text-ink-500 font-normal lowercase">(multiple panels, one product)</span>
            </label>
            <div
              onDrop={handleDrop}
              onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
              onDragLeave={() => setDragging(false)}
              onClick={() => fileInputRef.current?.click()}
              className={`
                relative border-2 border-dashed rounded-md cursor-pointer
                flex flex-col items-center justify-center p-4 text-center
                transition-all duration-150 min-h-[120px]
                ${dragging
                  ? 'border-[#E87B2A] bg-[#FDF4EC]'
                  : imageItems.length
                  ? 'border-ink-200 bg-canvas-50'
                  : 'border-ink-200 hover:border-[#E87B2A] bg-canvas-50 hover:bg-[#FDF4EC]/40'
                }
              `}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                multiple
                className="hidden"
                id="image-file-input"
                onChange={(e) => { addFiles(e.target.files); e.target.value = '' }}
              />
              <IconImage />
              <p className="text-xs text-ink-900 font-medium mt-2">
                <span className="text-[#E87B2A] font-bold hover:underline">Click to upload</span> front, back, nutrition, ingredients…
              </p>
              <p className="text-[11px] text-ink-600 font-medium mt-0.5">JPG, PNG, WebP — all images stay on one audit</p>
            </div>

            {imageItems.length > 0 && (
              <div className="mt-3 grid grid-cols-2 gap-2">
                {imageItems.map(item => (
                  <div key={item.key} className="relative bg-white border border-ink-200 rounded-md p-1.5">
                    <img
                      src={item.preview}
                      alt={item.label}
                      className="w-full h-24 object-contain rounded bg-canvas-50"
                    />
                    <button
                      type="button"
                      onClick={(e) => { e.stopPropagation(); removeImage(item.key) }}
                      className="absolute top-1 right-1 bg-black text-white rounded-full p-1 shadow-sm hover:bg-ink-800"
                      title="Remove image"
                    >
                      <svg className="w-3 h-3" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M4 4l8 8M12 4l-8 8" />
                      </svg>
                    </button>
                    <select
                      className="mt-1 w-full text-[11px] font-semibold border border-ink-200 rounded px-1 py-1 bg-white"
                      value={item.label}
                      onClick={e => e.stopPropagation()}
                      onChange={e => setLabel(item.key, e.target.value)}
                    >
                      {IMAGE_LABELS.map(l => <option key={l} value={l}>{l}</option>)}
                    </select>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div>
            <label className="label text-xs font-bold text-ink-900 uppercase tracking-wider block mb-1.5" htmlFor="product-name-input">
              Product Title *
            </label>
            <input
              id="product-name-input"
              type="text"
              className="input-field font-medium"
              placeholder="e.g. Britannia Good Day Cookies 600g"
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              required
            />
          </div>

          <div>
            <label className="label text-xs font-bold text-ink-900 uppercase tracking-wider block mb-1.5" htmlFor="listing-text-input">
              Listing Description <span className="text-ink-500 font-normal lowercase">(optional)</span>
            </label>
            <textarea
              id="listing-text-input"
              className="input-field resize-none font-normal"
              rows={3}
              placeholder="Paste title, description, or bullet points from Amazon/Flipkart listing…"
              value={listingText}
              onChange={(e) => setListingText(e.target.value)}
            />
            <p className="text-[11px] text-ink-600 mt-1 font-medium leading-relaxed">
              Auto-filled from a product URL when fetch succeeds. Also used to compare the listing against the physical pack.
            </p>
          </div>

          {uploading ? (
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled
                className="btn-primary flex-1 justify-center py-2.5 font-bold cursor-wait"
              >
                <div className="spinner !border-white/30 !border-t-white" />
                <span>Analyzing Compliance…</span>
              </button>
              <button
                type="button"
                onClick={handleCancelAudit}
                className="px-4 py-2.5 bg-[#CC2229] hover:bg-[#A81B21] text-white font-bold text-xs rounded-md shadow-xs transition-all active:scale-95 flex items-center gap-1.5 shrink-0 cursor-pointer"
                title="Stop the current audit without clearing your items"
              >
                <svg className="w-3.5 h-3.5" viewBox="0 0 16 16" fill="currentColor">
                  <rect x="3" y="3" width="10" height="10" rx="1.5" />
                </svg>
                <span>Stop</span>
              </button>
            </div>
          ) : (
            <button
              id="submit-upload-btn"
              type="submit"
              disabled={scraping}
              className="btn-primary w-full justify-center py-2.5 font-bold cursor-pointer"
            >
              <IconUpload />
              <span>Run Compliance Audit</span>
            </button>
          )}
        </form>
      ) : (
        /* Batch Upload Form for Multiple Different Products */
        <form onSubmit={handleBatchSubmit} className="space-y-4" id="batch-upload-form">
          <div>
            <label className="label text-xs font-bold text-ink-900 uppercase tracking-wider block mb-1.5" htmlFor="batch-url-input">
              Product URL(s) <span className="text-ink-500 font-normal lowercase">(Amazon / Flipkart / Blinkit — paste one or multiple)</span>
            </label>
            <div className="flex gap-2">
              <input
                id="batch-url-input"
                type="url"
                className="input-field font-medium flex-1"
                placeholder="https://www.amazon.in/… or https://blinkit.com/…"
                value={batchUrlInput}
                onChange={(e) => setBatchUrlInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault()
                    handleBatchUrlAdd()
                  }
                }}
              />
              <button
                type="button"
                onClick={handleBatchUrlAdd}
                disabled={batchScraping}
                className="btn-secondary shrink-0 px-3 font-bold text-xs"
              >
                {batchScraping ? 'Fetching…' : '+ Add URL'}
              </button>
            </div>
            <p className="text-[11px] text-ink-600 mt-1 font-medium leading-relaxed">
              Paste product links to auto-fetch packaging images &amp; listing details directly into the batch queue.
            </p>
            {batchScrapeWarning && (
              <div className="mt-2 text-[11px] font-medium text-[#A34B0B] bg-[#FDF4EC] border border-[#E87B2A]/40 rounded px-2.5 py-1.5">
                {batchScrapeWarning}
              </div>
            )}
          </div>

          <ScreenCapture onCapture={handleBatchCapture} showNotification={showNotification} />
          <div className="flex items-center gap-2 my-1">
            <div className="flex-1 h-px bg-ink-200" />
            <span className="text-xs text-ink-400 font-medium">or</span>
            <div className="flex-1 h-px bg-ink-200" />
          </div>

          <div>
            <label className="label text-xs font-bold text-ink-900 uppercase tracking-wider block mb-1.5">
              Assorted Product Photos <span className="text-ink-500 font-normal lowercase">(upload multiple distinct products)</span>
            </label>
            <div
              onDrop={handleDrop}
              onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
              onDragLeave={() => setDragging(false)}
              onClick={() => batchFileInputRef.current?.click()}
              className={`
                relative border-2 border-dashed rounded-md cursor-pointer
                flex flex-col items-center justify-center p-5 text-center
                transition-all duration-150 min-h-[120px]
                ${dragging
                  ? 'border-[#E87B2A] bg-[#FDF4EC]'
                  : batchItems.length
                  ? 'border-ink-200 bg-canvas-50'
                  : 'border-ink-200 hover:border-[#E87B2A] bg-canvas-50 hover:bg-[#FDF4EC]/40'
                }
              `}
            >
              <input
                ref={batchFileInputRef}
                type="file"
                accept="image/*"
                multiple
                className="hidden"
                id="batch-file-input"
                onChange={(e) => { addBatchFiles(e.target.files); e.target.value = '' }}
              />
              <IconImage />
              <p className="text-xs text-ink-900 font-medium mt-2">
                <span className="text-[#E87B2A] font-bold hover:underline">Select multiple product images</span> or drag them here
              </p>
              <p className="text-[11px] text-ink-600 font-medium mt-0.5">
                The engine will audit each item and automatically group similar products together
              </p>
            </div>
          </div>

          {batchItems.length > 0 && (
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-bold text-ink-900 uppercase tracking-wider">
                  Queued Products ({batchItems.length})
                </span>
                <button
                  type="button"
                  onClick={() => setBatchItems([])}
                  className="text-[11px] font-bold text-[#CC2229] hover:underline"
                >
                  Clear All
                </button>
              </div>

              <div className="max-h-72 overflow-y-auto space-y-2 pr-1">
                {batchItems.map(item => {
                  const isExpanded = expandedBatchKey === item.key

                  return (
                    <div
                      key={item.key}
                      className={`transition-all rounded-md border ${
                        isExpanded
                          ? 'bg-white border-[#E87B2A] shadow-sm p-3'
                          : 'bg-canvas-50 border-ink-200 hover:border-ink-300 p-2'
                      }`}
                    >
                      {/* Top Header / Collapsed Row */}
                      <div className="flex items-center gap-2">
                        {item.preview ? (
                          <img
                            src={item.preview}
                            alt={item.productName}
                            className="w-10 h-10 object-contain rounded bg-white border border-ink-200 shrink-0"
                          />
                        ) : (
                          <div className="w-10 h-10 rounded bg-canvas-200 border border-ink-200 flex items-center justify-center text-xs shrink-0">
                            📦
                          </div>
                        )}

                        <div
                          className="flex-1 min-w-0 cursor-pointer"
                          onClick={() => setExpandedBatchKey(isExpanded ? null : item.key)}
                        >
                          <div className="flex items-center gap-1.5">
                            <span className="text-xs font-bold text-ink-900 truncate block">
                              {item.productName || 'Untitled Product'}
                            </span>
                            {!isExpanded && (
                              <span className="text-[10px] text-[#E87B2A] font-bold hover:underline shrink-0">
                                ✏️ Customize
                              </span>
                            )}
                          </div>

                          <div className="flex items-center gap-1.5 mt-0.5 flex-wrap">
                            {item.type === 'scraped' ? (
                              <span className="text-[10px] font-bold bg-[#E87B2A]/15 text-[#A34B0B] px-1.5 py-0.2 rounded">
                                🔗 {item.platform || 'URL'} ({item.imagesCount || 1} img)
                              </span>
                            ) : (
                              <span className="text-[10px] font-bold bg-ink-200/80 text-ink-700 px-1.5 py-0.2 rounded">
                                📁 Image ({(item.file.size / 1024).toFixed(0)} KB)
                              </span>
                            )}
                            {item.listingText && !isExpanded && (
                              <span className="text-[10px] font-semibold text-forest-700 bg-forest-100/70 px-1.5 py-0.2 rounded">
                                ✓ Custom text
                              </span>
                            )}
                          </div>
                        </div>

                        <div className="flex items-center gap-1 shrink-0">
                          <button
                            type="button"
                            onClick={() => setExpandedBatchKey(isExpanded ? null : item.key)}
                            className="p-1 text-ink-500 hover:text-ink-900 rounded hover:bg-canvas-200 transition-colors cursor-pointer"
                            title={isExpanded ? 'Collapse' : 'Customize details'}
                          >
                            <svg className={`w-4 h-4 transition-transform ${isExpanded ? 'rotate-180 text-[#E87B2A]' : ''}`} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2}>
                              <path strokeLinecap="round" strokeLinejoin="round" d="M4 6l4 4 4-4" />
                            </svg>
                          </button>
                          <button
                            type="button"
                            onClick={() => removeBatchItem(item.key)}
                            className="text-ink-400 hover:text-[#CC2229] p-1 rounded hover:bg-canvas-200 transition-colors cursor-pointer"
                            title="Remove product"
                          >
                            <svg className="w-4 h-4" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={2}>
                              <path strokeLinecap="round" strokeLinejoin="round" d="M4 4l8 8M12 4l-8 8" />
                            </svg>
                          </button>
                        </div>
                      </div>

                      {/* In-Place Expanded Customizer Panel (only shown when clicked) */}
                      {isExpanded && (
                        <div className="mt-3 pt-2.5 border-t border-ink-100 space-y-2.5">
                          <div>
                            <label className="text-[10px] font-bold uppercase tracking-wider text-ink-700 block mb-1">
                              Product Title
                            </label>
                            <input
                              type="text"
                              value={item.productName}
                              onChange={(e) => updateBatchItemName(item.key, e.target.value)}
                              placeholder="e.g. Britannia Good Day Butter Cookies 600g"
                              className="w-full text-xs font-semibold px-2.5 py-1.5 border border-ink-200 rounded bg-canvas-50 focus:bg-white focus:border-[#E87B2A] focus:outline-none"
                            />
                          </div>

                          <div>
                            <label className="text-[10px] font-bold uppercase tracking-wider text-ink-700 block mb-1">
                              Product Description / Listing Text <span className="font-normal text-ink-500 lowercase">(optional)</span>
                            </label>
                            <textarea
                              rows={2}
                              value={item.listingText || ''}
                              onChange={(e) => updateBatchItemDescription(item.key, e.target.value)}
                              placeholder="Add e-commerce description, MRP claim, net weight, or manufacturer details…"
                              className="w-full text-xs font-normal px-2.5 py-1.5 border border-ink-200 rounded bg-canvas-50 focus:bg-white focus:border-[#E87B2A] focus:outline-none resize-none leading-relaxed"
                            />
                          </div>

                          <div className="flex items-center justify-between pt-1">
                            <button
                              type="button"
                              onClick={() => removeBatchItem(item.key)}
                              className="text-[11px] font-bold text-[#CC2229] hover:underline cursor-pointer"
                            >
                              Remove Item
                            </button>
                            <button
                              type="button"
                              onClick={() => setExpandedBatchKey(null)}
                              className="text-[11px] font-bold bg-[#E87B2A] hover:bg-[#D96E1F] text-white px-3 py-1 rounded transition-colors shadow-xs cursor-pointer"
                            >
                              Done Editing
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            </div>
          )}

          {batchUploading ? (
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled
                className="btn-primary flex-1 justify-center py-2.5 font-bold cursor-wait"
              >
                <div className="spinner !border-white/30 !border-t-white" />
                <span>Auditing &amp; Grouping Products…</span>
              </button>
              <button
                type="button"
                onClick={handleCancelAudit}
                className="px-4 py-2.5 bg-[#CC2229] hover:bg-[#A81B21] text-white font-bold text-xs rounded-md shadow-xs transition-all active:scale-95 flex items-center gap-1.5 shrink-0 cursor-pointer"
                title="Stop the batch audit without clearing queued items"
              >
                <svg className="w-3.5 h-3.5" viewBox="0 0 16 16" fill="currentColor">
                  <rect x="3" y="3" width="10" height="10" rx="1.5" />
                </svg>
                <span>Stop</span>
              </button>
            </div>
          ) : (
            <button
              type="submit"
              disabled={!batchItems.length}
              className="btn-primary w-full justify-center py-2.5 font-bold cursor-pointer"
            >
              <IconUpload />
              <span>Audit &amp; Group {batchItems.length} Products</span>
            </button>
          )}
        </form>
      )}
    </div>
  )
}
