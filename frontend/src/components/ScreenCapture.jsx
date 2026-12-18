import { useState, useRef, useEffect } from 'react'

const IconScreen = () => (
  <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
    <rect x="2" y="3" width="20" height="14" rx="2" />
    <path strokeLinecap="round" strokeLinejoin="round" d="M8 21h8M12 17v4" />
  </svg>
)

export default function ScreenCapture({ onCapture, showNotification }) {
  const [selecting, setSelecting] = useState(false)
  const [startPos, setStartPos] = useState(null)
  const [rect, setRect] = useState(null)
  const screenshotCanvasRef = useRef(null)
  const overlayRef = useRef(null)

  const startCapture = async () => {
    try {
      // Ask user to pick a screen/window/tab
      const stream = await navigator.mediaDevices.getDisplayMedia({ video: true })
      const video = document.createElement('video')
      video.srcObject = stream

      video.onloadedmetadata = () => {
        video.play()
        // Draw one frame to a hidden canvas
        const canvas = document.createElement('canvas')
        canvas.width = video.videoWidth
        canvas.height = video.videoHeight
        const ctx = canvas.getContext('2d')
        ctx.drawImage(video, 0, 0)
        // Stop the stream immediately
        stream.getTracks().forEach(t => t.stop())
        screenshotCanvasRef.current = canvas
        // Now show the selection overlay
        setSelecting(true)
      }
    } catch (err) {
      if (err.name !== 'NotAllowedError') {
        showNotification('Screen capture failed: ' + err.message, 'error')
      }
    }
  }

  const handleMouseDown = (e) => {
    const bounds = overlayRef.current.getBoundingClientRect()
    setStartPos({ x: e.clientX - bounds.left, y: e.clientY - bounds.top })
    setRect(null)
  }

  const handleMouseMove = (e) => {
    if (!startPos) return
    const bounds = overlayRef.current.getBoundingClientRect()
    const x = e.clientX - bounds.left
    const y = e.clientY - bounds.top
    setRect({
      x: Math.min(startPos.x, x),
      y: Math.min(startPos.y, y),
      w: Math.abs(x - startPos.x),
      h: Math.abs(y - startPos.y),
    })
  }

  const handleMouseUp = () => {
    if (!rect || rect.w < 10 || rect.h < 10) {
      setStartPos(null)
      return
    }
    cropAndSend()
  }

  const cropAndSend = () => {
    const screenshot = screenshotCanvasRef.current
    if (!screenshot || !rect) return

    // Scale selection coords from screen pixels to actual screenshot resolution
    const scaleX = screenshot.width / window.screen.width
    const scaleY = screenshot.height / window.screen.height

    const cropCanvas = document.createElement('canvas')
    cropCanvas.width = rect.w * scaleX
    cropCanvas.height = rect.h * scaleY
    const ctx = cropCanvas.getContext('2d')
    ctx.drawImage(
      screenshot,
      rect.x * scaleX, rect.y * scaleY,
      rect.w * scaleX, rect.h * scaleY,
      0, 0,
      cropCanvas.width, cropCanvas.height
    )

    cropCanvas.toBlob((blob) => {
      const file = new File([blob], `screen-capture-${Date.now()}.png`, { type: 'image/png' })
      onCapture(file)
      setSelecting(false)
      setStartPos(null)
      setRect(null)
      screenshotCanvasRef.current = null
    }, 'image/png')
  }

  const cancelCapture = () => {
    setSelecting(false)
    setStartPos(null)
    setRect(null)
    screenshotCanvasRef.current = null
  }

  return (
    <>
      {/* The button */}
      <button
        type="button"
        onClick={startCapture}
        className="btn-secondary w-full justify-center py-2 font-semibold text-sm gap-2 flex items-center"
        title="Select an area of your screen to use as the label image"
      >
        <IconScreen />
        Capture Screen Region
      </button>

      {/* Full-screen selection overlay */}
      {selecting && (
        <div
          ref={overlayRef}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          style={{
            position: 'fixed', inset: 0, zIndex: 9999,
            background: 'rgba(0,0,0,0.55)',
            cursor: 'crosshair',
          }}
        >
          {/* Instruction text */}
          <div style={{
            position: 'absolute', top: 20, left: '50%', transform: 'translateX(-50%)',
            background: 'white', borderRadius: 8, padding: '8px 16px',
            fontWeight: 600, fontSize: 14, color: '#1a1a1a', pointerEvents: 'none',
          }}>
            🖱️ Drag to select the label area &nbsp;|&nbsp;
            <span
              onMouseDown={e => { e.stopPropagation(); cancelCapture() }}
              style={{ color: '#E87B2A', cursor: 'pointer', pointerEvents: 'all' }}
            >
              Cancel
            </span>
          </div>

          {/* Live selection rectangle */}
          {rect && (
            <div style={{
              position: 'absolute',
              left: rect.x, top: rect.y,
              width: rect.w, height: rect.h,
              border: '2px solid #E87B2A',
              background: 'rgba(232, 123, 42, 0.12)',
              pointerEvents: 'none',
            }} />
          )}
        </div>
      )}
    </>
  )
}