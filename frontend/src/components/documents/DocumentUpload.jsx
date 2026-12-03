import { useRef, useState } from 'react'
import { FileUp, UploadCloud } from 'lucide-react'
import { formatBytes } from '../../utils/formatters'
import ErrorMessage from '../common/ErrorMessage'

export default function DocumentUpload({ onUpload, compact = false }) {
  const inputRef = useRef(null); const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [progress, setProgress] = useState(0); const [dragging, setDragging] = useState(false)
  const process = async (files) => {
    const file = files?.[0]; if (!file) return
    if (!file.name.toLowerCase().endsWith('.pdf')) { setError('Please choose a PDF file.'); return }
    if (file.size > 25 * 1024 * 1024) { setError('Files must be smaller than 25 MB.'); return }
    setBusy(true); setError(''); setProgress(0)
    try { await onUpload(file, (event) => setProgress(event.total ? Math.round(event.loaded * 100 / event.total) : 0)) }
    catch (e) { setError(e.message) }
    finally { setBusy(false); setProgress(0); if (inputRef.current) inputRef.current.value = '' }
  }
  return <div className={`upload-wrap ${compact ? 'upload-compact' : ''}`}><input ref={inputRef} type="file" accept="application/pdf,.pdf" hidden onChange={(e) => process(e.target.files)} /><button className={`drop-zone ${dragging ? 'drop-active' : ''} ${compact ? 'drop-compact' : ''}`} disabled={busy} onClick={() => inputRef.current?.click()} onDragOver={(e) => { e.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={(e) => { e.preventDefault(); setDragging(false); process(e.dataTransfer.files) }}>
    <span className="upload-icon">{busy ? <FileUp size={21} /> : <UploadCloud size={21} />}</span><span className="drop-copy"><strong>{busy ? progress >= 100 ? 'Indexing PDF…' : `Uploading PDF${progress ? ` · ${progress}%` : '…'}` : compact ? 'Add documents' : 'Drop your documents here'}</strong>{!compact && <small>or <em>browse files</em> from your computer</small>}</span>{!compact && <span className="file-limit">PDF <i>·</i> Max 25 MB</span>}{busy && <span className="progress-track"><span style={{ width: `${progress || 12}%` }} /></span>}
  </button><ErrorMessage message={error} onDismiss={() => setError('')} /></div>
}
