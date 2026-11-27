import { FileText, MessageSquare, Plus, Trash2, Upload, X } from 'lucide-react'
import { formatBytes, shortDate } from '../../utils/formatters'

export default function Sidebar({ open, onClose, documents, sessions, activeSession, onNewChat, onOpenSession, onDeleteSession, onDeleteDocument, onUpload }) {
  return <><div className={`mobile-scrim ${open ? 'visible' : ''}`} onClick={onClose} /><aside className={`sidebar ${open ? 'sidebar-open' : 'sidebar-closed'}`}>
    <div className="brand-row"><div className="brand-mark"><FileText size={19} /></div><div><div className="brand-name">DocGPT</div><div className="brand-caption">DOCUMENT INTELLIGENCE</div></div><button className="icon-button mobile-close" onClick={onClose}><X size={18} /></button></div>
    <button className="new-chat-button" onClick={onNewChat}><Plus size={17} /><span>New chat</span><kbd>⌘ K</kbd></button>
    <div className="sidebar-section"><div className="section-heading"><span>YOUR LIBRARY</span><span className="count-pill">{documents.length}</span></div>
      <button className="upload-link" onClick={onUpload}><Upload size={15} /> Manage documents</button>
      <div className="sidebar-list">{documents.map((doc) => <div className="document-row" key={doc.id}><div className="pdf-icon">PDF</div><div className="row-copy"><span className="row-title" title={doc.filename}>{doc.filename}</span><span className="row-meta">{formatBytes(doc.file_size)} <span className="status-dot" /></span></div><button className="row-action" onClick={() => onDeleteDocument(doc)} aria-label={`Delete ${doc.filename}`}><Trash2 size={14} /></button></div>)}{documents.length === 0 && <p className="sidebar-empty">Your documents will appear here.</p>}</div>
    </div>
    <div className="sidebar-section session-section"><div className="section-heading"><span>RECENT CHATS</span></div><div className="sidebar-list">{sessions.map((session) => <div key={session.id} className={`session-row ${activeSession === session.id ? 'session-active' : ''}`}><button className="session-open" onClick={() => onOpenSession(session.id)}><MessageSquare size={15} /><span>{session.title}</span><time>{shortDate(session.updated_at)}</time></button><button className="session-delete" onClick={() => onDeleteSession(session.id)} aria-label={`Delete chat ${session.title}`} title="Delete chat"><Trash2 size={14} /></button></div>)}{sessions.length === 0 && <p className="sidebar-empty">No conversations yet.</p>}</div></div>
    <div className="sidebar-footer"><div className="avatar">DG</div><div className="footer-copy"><strong>Personal workspace</strong><span>Running locally</span></div><span className="local-badge">LOCAL</span></div>
  </aside></>
}
