import api from './api'

export async function sendChat(payload, onEvent, signal) {
  const response = await fetch(`${api.defaults.baseURL}/chat/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify(payload),
    signal,
  })
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `Request failed (${response.status}).`)
  }
  if (!response.body) throw new Error('This browser does not support streamed responses.')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let result = null

  const handleEvent = (block) => {
    const data = block.split(/\r?\n/).filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trimStart()).join('\n')
    if (!data) return
    const event = JSON.parse(data)
    if (event.type === 'error') throw new Error(event.detail || 'The response could not be generated.')
    if (event.type === 'done') result = event
    onEvent?.(event)
  }

  while (true) {
    const { value, done } = await reader.read()
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done })
    let boundary
    while ((boundary = /\r?\n\r?\n/.exec(buffer))) {
      const block = buffer.slice(0, boundary.index)
      buffer = buffer.slice(boundary.index + boundary[0].length)
      handleEvent(block)
    }
    if (done) break
  }
  if (buffer.trim()) handleEvent(buffer)
  if (!result) throw new Error('The response stream ended before completion.')
  return result
}
export const listSessions = () => api.get('/chat/sessions').then((r) => r.data)
export const getMessages = (id) => api.get(`/chat/sessions/${id}/messages`).then((r) => r.data)
export const createSession = (title = 'New chat') => api.post('/chat/sessions', { title }).then((r) => r.data)
export const deleteSession = (id) => api.delete(`/chat/sessions/${id}`)
