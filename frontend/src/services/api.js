import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 300000,
  headers: { 'Content-Type': 'application/json' },
})

apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message = error.response?.data?.error || error.response?.data?.detail || error.message || '请求失败'
    return Promise.reject(new Error(message))
  }
)

const apiService = {
  health: () => apiClient.get('/health'),

  knowledge: {
    sync: () => apiClient.post('/api/v1/knowledge/sync'),
    list: (limit = 100) => apiClient.get('/api/v1/knowledge/documents', { params: { limit } }),
    delete: (documentId) => apiClient.delete(`/api/v1/knowledge/documents/${documentId}`),
  },

  articles: {
    generate: (data) => apiClient.post('/api/v1/articles/generate', data),
    revise: (data) => apiClient.post('/api/v1/articles/revise', data),
  },
}

export { apiClient }
export default apiService
