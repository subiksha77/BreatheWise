import axios from 'axios'

const configuredApiUrl = import.meta.env.VITE_API_BASE_URL?.trim()
  || import.meta.env.VITE_API_URL?.trim()
  || (import.meta.env.DEV ? 'http://localhost:5000/api' : '')

if (!configuredApiUrl) {
  throw new Error('VITE_API_BASE_URL must be configured for production builds.')
}

function normalizeApiBaseUrl(value) {
  let url
  try {
    url = new URL(value)
  } catch {
    throw new Error('VITE_API_BASE_URL must be an absolute backend URL.')
  }

  if (!['http:', 'https:'].includes(url.protocol)) {
    throw new Error('VITE_API_BASE_URL must use HTTP or HTTPS.')
  }

  const path = url.pathname.replace(/\/+$/, '').replace(/(?:\/api)+$/i, '')
  url.pathname = `${path}/api`
  url.search = ''
  url.hash = ''
  return url.toString().replace(/\/$/, '')
}

function getApiErrorMessage(error) {
  if (typeof error?.userMessage === 'string') return error.userMessage

  const response = error?.response
  const serverMessage = response?.data?.error || response?.data?.message
  if (typeof serverMessage === 'string' && serverMessage.trim()) return serverMessage

  if (error?.code === 'ECONNABORTED' || error?.code === 'ETIMEDOUT') {
    return 'The BreatheWise API request timed out. Please try again.'
  }

  if (response) {
    if (response.status === 401) return 'Your session may have expired. Please sign in again.'
    if (response.status === 403) return 'You are not allowed to perform this action.'
    if (response.status === 404) return 'The requested API route was not found. Check the backend URL configuration.'
    if (response.status === 429) return 'The service is receiving too many requests. Please try again shortly.'
    if (response.status >= 500) return 'The BreatheWise service is temporarily unavailable. Please try again shortly.'
    return `The API request failed (HTTP ${response.status}).`
  }

  if (error?.request) {
    return 'Unable to reach the BreatheWise API. Check VITE_API_BASE_URL, backend availability, and the backend CORS settings.'
  }

  return error?.message || 'Something went wrong. Please try again.'
}

const api = axios.create({
  baseURL: normalizeApiBaseUrl(configuredApiUrl),
  timeout: 60000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('breathewise_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    error.userMessage = getApiErrorMessage(error)
    return Promise.reject(error)
  },
)

export { getApiErrorMessage }
export default api
