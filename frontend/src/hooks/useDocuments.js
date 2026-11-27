import { useCallback, useEffect, useState } from 'react'
import { deleteDocument, listDocuments, uploadDocument } from '../services/documentService'

export function useDocuments() {
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const refresh = useCallback(async () => {
    try { setDocuments(await listDocuments()); setError('') }
    catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }, [])
  useEffect(() => { refresh() }, [refresh])
  const upload = async (file, progress) => { const doc = await uploadDocument(file, progress); await refresh(); return doc }
  const remove = async (id) => { await deleteDocument(id); await refresh() }
  return { documents, loading, error, refresh, upload, remove }
}
