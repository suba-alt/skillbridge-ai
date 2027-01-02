import axios from 'axios'

const productionApiUrl = 'https://skillbridge-ai-qptz.onrender.com'

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    import.meta.env.VITE_API_URL ||
    (import.meta.env.PROD ? productionApiUrl : '') ||
    '',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('skillbridge_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 || error.response?.status === 422) {
      localStorage.removeItem('skillbridge_token')
      localStorage.removeItem('skillbridge_user')
      if (window.location.pathname !== '/login') window.location.replace('/login')
    }
    return Promise.reject(error)
  }
)

export const getErrorMessage = (error, fallback = 'Something went wrong') =>
  error.response?.data?.message || error.response?.data?.detail || fallback

export default api
