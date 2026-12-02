import axios from 'axios'

const baseURL = (import.meta.env.VITE_API_BASE_URL || window.location.origin).replace(/\/+$/, '')
export const api = axios.create({ baseURL, headers: { 'Content-Type': 'application/json' } })

let accessToken = null
let refreshPromise = null
let restorePromise = null

export function setAccessToken(token) {
  accessToken = token
}

export function getRefreshToken() {
  return sessionStorage.getItem('careermate.refresh')
}

export function setTokens({ access, refresh }) {
  accessToken = access
  if (refresh) sessionStorage.setItem('careermate.refresh', refresh)
}

export function clearTokens() {
  accessToken = null
  sessionStorage.removeItem('careermate.refresh')
}

api.interceptors.request.use((config) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    const isAuthRequest = original?.url?.includes('/auth/login/')
      || original?.url?.includes('/auth/register/')
      || original?.url?.includes('/auth/password-reset/')
    if (error.response?.status !== 401 || !original || original._retried || isAuthRequest) {
      return Promise.reject(error)
    }
    const refresh = getRefreshToken()
    if (!refresh) return Promise.reject(error)
    original._retried = true
    try {
      refreshPromise ??= axios.post(`${baseURL}/auth/token/refresh/`, { refresh })
      const { data } = await refreshPromise
      setTokens(data)
      refreshPromise = null
      original.headers.Authorization = `Bearer ${data.access}`
      return api(original)
    } catch (refreshError) {
      refreshPromise = null
      clearTokens()
      window.dispatchEvent(new Event('careermate:session-expired'))
      return Promise.reject(refreshError)
    }
  },
)

export async function restoreSession() {
  const refresh = getRefreshToken()
  if (!refresh) return null
  // React StrictMode runs mount effects twice in development. Share one refresh
  // request so the same rotating token is never submitted twice.
  restorePromise ??= axios.post(`${baseURL}/auth/token/refresh/`, { refresh })
    .then(({ data }) => {
      setTokens(data)
      return data
    })
    .finally(() => { restorePromise = null })
  return restorePromise
}

export function getErrorMessage(error) {
  const data = error?.response?.data
  if (typeof data?.detail === 'string') return data.detail
  if (typeof data === 'object' && data) {
    const first = Object.values(data).flat(Infinity).find((value) => typeof value === 'string')
    if (first) return first
  }
  return error?.message || 'Something went wrong. Please try again.'
}
