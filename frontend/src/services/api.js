import axios from 'axios'

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || '/api', timeout: 120000 })
api.interceptors.response.use((response) => response, (error) => {
  const detail = error.response?.data?.detail
  if (!error.response && error.code === 'ECONNABORTED') {
    return Promise.reject(new Error('The request took too long. Document indexing can take several minutes on its first run.'))
  }
  if (!error.response) {
    return Promise.reject(new Error('Could not reach the DocGPT API. Make sure the backend is running and reachable.'))
  }
  if (error.response.status >= 500 && !detail && api.defaults.baseURL.startsWith('/api')) {
    return Promise.reject(new Error('The development proxy could not contact the backend. Start the API at http://localhost:8000 and retry.'))
  }
  return Promise.reject(new Error(typeof detail === 'string' ? detail : error.message || 'Request failed.'))
})
export default api
