import { useCallback, useEffect, useRef, useState } from 'react'
import { deleteSession, getMessages, listSessions, sendChat } from '../services/chatService'

export function useChat() {
  const [sessions, setSessions] = useState([])
  const [sessionId, setSessionId] = useState(null)
  const [messages, setMessages] = useState([])
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const abortRef = useRef(null)
  const refreshSessions = useCallback(async () => { try { setSessions(await listSessions()) } catch (e) { setError(e.message) } }, [])
  useEffect(() => { refreshSessions() }, [refreshSessions])
  const openSession = async (id) => {
    abortRef.current?.abort()
    try { setMessages(await getMessages(id)); setSessionId(id); setError('') }
    catch (e) { setError(e.message) }
  }
  const newChat = () => { abortRef.current?.abort(); setSessionId(null); setMessages([]); setError('') }
  const stop = () => abortRef.current?.abort()
  const removeSession = async (id) => {
    if (sending && sessionId === id) {
      setError('Stop the response before deleting this chat.')
      return
    }
    try {
      await deleteSession(id)
      setSessions((current) => current.filter((session) => session.id !== id))
      if (sessionId === id) newChat()
    } catch (e) { setError(e.message) }
  }
  const send = async (question, documentIds) => {
    const draft = { id: crypto.randomUUID(), role: 'user', content: question }
    const assistantId = crypto.randomUUID()
    const controller = new AbortController()
    abortRef.current = controller
    setMessages((current) => [...current, draft, { id: assistantId, role: 'assistant', content: '', streaming: true }]); setSending(true); setError('')
    try {
      const result = await sendChat({ session_id: sessionId, question, document_ids: documentIds }, (event) => {
        if (event.type === 'start') {
          setSessionId(event.session_id)
          setMessages((current) => current.map((message) => message.id === assistantId
            ? { ...message, response_type: event.response_type, sources: event.sources }
            : message))
        }
        if (event.type === 'token') setMessages((current) => current.map((message) => message.id === assistantId
          ? { ...message, content: message.content + event.content }
          : message))
      }, controller.signal)
      setSessionId(result.session_id)
      setMessages((current) => current.map((message) => message.id === assistantId
        ? { ...message, streaming: false, response_type: result.response_type, sources: result.sources }
        : message))
      await refreshSessions()
    } catch (e) {
      if (e.name === 'AbortError') {
        setMessages((current) => current.flatMap((message) => message.id !== assistantId
          ? [message]
          : message.content ? [{ ...message, streaming: false }] : []))
        await refreshSessions()
        return
      }
      setError(e.message)
      setMessages((current) => current.filter((message) => message.id !== assistantId))
      await refreshSessions()
    }
    finally { abortRef.current = null; setSending(false) }
  }
  return { sessions, sessionId, messages, sending, error, setError, openSession, newChat, send, stop, removeSession, refreshSessions }
}
