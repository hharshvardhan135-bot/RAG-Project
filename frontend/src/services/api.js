import axios from 'axios'

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api', timeout: 120000 })
api.interceptors.response.use((response) => response, (error) => {
  const detail = error.response?.data?.detail
  return Promise.reject(new Error(typeof detail === 'string' ? detail : error.message || 'Request failed.'))
})
export default api
