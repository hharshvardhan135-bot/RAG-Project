import { BookOpen, FileText, MessageCircle, Sparkles } from 'lucide-react'
import { useEffect, useRef } from 'react'
import ChatMessage from './ChatMessage'
import TypingIndicator from './TypingIndicator'
import ChatInput from './ChatInput'
import ErrorMessage from '../common/ErrorMessage'
import EmptyState from '../common/EmptyState'

export default function ChatWindow({ messages, sending, error, onDismissError, onSend, onStop, onUpload, documents, selectedIds, onToggleDocument }) {
  const scrollRef = useRef(null)
  const followTail = useRef(true)
  useEffect(() => {
    const element = scrollRef.current
    if (element && followTail.current) element.scrollTop = element.scrollHeight
  }, [messages, sending])
  const hasDocs = documents.length > 0
  return <><div className="chat-scroll" id="chat-scroll" ref={scrollRef} onScroll={(event) => { const el = event.currentTarget; followTail.current = el.scrollHeight - el.scrollTop - el.clientHeight < 120 }}>{messages.length === 0 ? <div className="welcome"><div className="welcome-eyebrow"><span className="welcome-spark"><Sparkles size={13} /></span> YOUR PRIVATE AI WORKSPACE</div><h1>Good questions<br />start <span>with your documents.</span></h1><p>Upload PDFs, ask questions in plain language, and get clear answers grounded in the information that matters.</p>
    {hasDocs ? <div className="suggestion-grid"><button onClick={() => onSend('Summarize the uploaded documents.')}><BookOpen size={17} /><span><strong>Summarize my files</strong><small>Get the key ideas at a glance</small></span></button><button onClick={() => onSend('What are the main findings in the documents?')}><FileText size={17} /><span><strong>Find key information</strong><small>Pull out the important details</small></span></button><button onClick={() => onSend('What questions can you answer from these documents?')}><MessageCircle size={17} /><span><strong>Explore your sources</strong><small>Discover what your files cover</small></span></button></div> : <div className="first-upload-hint"><span><FileText size={16} /></span> Start by adding a PDF below, or ask me a general question.</div>}
  </div> : <div className="message-list">{messages.map((message) => <ChatMessage key={message.id} message={message} />)}{sending && messages.some((message) => message.streaming && !message.content) && <TypingIndicator />}</div>}</div><div className="chat-bottom"><ErrorMessage message={error} onDismiss={onDismissError} />{hasDocs && <div className="selected-docs"><span className="selected-label">SEARCH IN</span>{documents.map((doc) => <button className={`selected-doc ${selectedIds.includes(doc.id) ? 'selected' : ''}`} key={doc.id} onClick={() => onToggleDocument(doc.id)} title={doc.filename}><span className="selected-indicator">{selectedIds.includes(doc.id) ? '✓' : '+'}</span>{doc.filename}</button>)}</div>}<ChatInput onSend={onSend} onStop={onStop} onUpload={onUpload} disabled={sending} selectedCount={selectedIds.length} /><div className="privacy-footnote"><span className="lock-icon">●</span> Your documents stay on this device <span>·</span> Responses may be inaccurate</div></div></>
}
