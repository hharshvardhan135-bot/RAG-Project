import api from './api'

export const listDocuments = () => api.get('/documents/').then((r) => r.data)
export const uploadDocument = (file, onUploadProgress) => {
  const body = new FormData(); body.append('file', file)
  return api.post('/documents/upload', body, { onUploadProgress, timeout: 15 * 60 * 1000 }).then((r) => r.data)
}
export const deleteDocument = (id) => api.delete(`/documents/${id}`)
