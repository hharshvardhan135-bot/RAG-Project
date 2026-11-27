import { AlertCircle, X } from 'lucide-react'
export default function ErrorMessage({ message, onDismiss }) { if (!message) return null; return <div className="error-banner"><AlertCircle size={17} /><span>{message}</span>{onDismiss && <button aria-label="Dismiss error" onClick={onDismiss}><X size={16} /></button>}</div> }
