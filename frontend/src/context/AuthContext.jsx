import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { AUTH_EXPIRED_EVENT, TOKEN_STORAGE_KEY } from '../services/api'

const AuthContext = createContext(null)

function decodeTokenPayload(token) {
  if (!token) return null
  try {
    const parts = token.split('.')
    if (parts.length !== 3) return null
    const base64Url = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const jsonPayload = decodeURIComponent(
      atob(base64Url)
        .split('')
        .map((char) => `%${(`00${char.charCodeAt(0).toString(16)}`).slice(-2)}`)
        .join(''),
    )
    const claims = JSON.parse(jsonPayload)
    if (claims.exp && claims.exp * 1000 <= Date.now()) {
      return null
    }
    return {
      id: claims.user_id ?? claims.sub,
      email: claims.email ?? '',
      role: claims.role ?? 'user',
    }
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => {
    const stored = localStorage.getItem(TOKEN_STORAGE_KEY)
    if (!stored || !decodeTokenPayload(stored)) {
      localStorage.removeItem(TOKEN_STORAGE_KEY)
      return null
    }
    return stored
  })

  const user = useMemo(() => decodeTokenPayload(token), [token])

  const setAuthToken = useCallback((newToken) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, newToken)
    setToken(newToken)
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    setToken(null)
  }, [])

  useEffect(() => {
    const handleExpired = () => logout()
    window.addEventListener(AUTH_EXPIRED_EVENT, handleExpired)
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, handleExpired)
  }, [logout])

  const value = useMemo(
    () => ({
      token,
      user,
      isAuthenticated: Boolean(user),
      isAdmin: user?.role === 'admin',
      setAuthToken,
      logout,
    }),
    [token, user, setAuthToken, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
