import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import axios from 'axios'
import { api, clearTokens, getErrorMessage, restoreSession, setTokens } from '../../services/api.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  const loadUser = useCallback(async () => {
    const { data } = await api.get('/auth/me/')
    setUser(data)
    return data
  }, [])

  useEffect(() => {
    let active = true
    restoreSession()
      .then((tokens) => tokens ? loadUser() : null)
      .catch(() => clearTokens())
      .finally(() => { if (active) setLoading(false) })
    const onExpired = () => { clearTokens(); setUser(null) }
    window.addEventListener('careermate:session-expired', onExpired)
    return () => {
      active = false
      window.removeEventListener('careermate:session-expired', onExpired)
    }
  }, [loadUser])

  const login = useCallback(async (credentials) => {
    const { data } = await api.post('/auth/login/', credentials)
    setTokens(data)
    await loadUser()
  }, [loadUser])

  const register = useCallback(async (formData) => {
    const { data } = await api.post('/auth/register/', formData)
    if (!data.access) {
      return { verificationRequired: Boolean(data.verification_required), user: data.user }
    }
    setTokens(data)
    setUser(data.user)
    return { verificationRequired: false, user: data.user }
  }, [])

  const logout = useCallback(async () => {
    const refresh = sessionStorage.getItem('careermate.refresh')
    try {
      if (refresh) await api.post('/auth/logout/', { refresh })
    } catch (error) {
      // Clear local credentials even if the network is unavailable.
      if (!axios.isAxiosError(error)) throw error
    } finally {
      clearTokens()
      setUser(null)
    }
  }, [])

  const value = useMemo(() => ({ user, loading, login, register, logout, reloadUser: loadUser }), [user, loading, login, register, logout, loadUser])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}

export { getErrorMessage }
