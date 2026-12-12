import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import ErrorMessage from '../components/ErrorMessage'
import SuccessMessage from '../components/SuccessMessage'
import { useAuth } from '../context/AuthContext'
import { extractApiErrorMessage } from '../services/api'
import { loginUser } from '../services/authService'

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export default function LoginPage() {
  const { isAuthenticated, setAuthToken } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const initialEmail = location.state?.prefillEmail || ''
  const registrationNotice = location.state?.successMessage || ''
  const redirectTarget = location.state?.from?.pathname || '/'

  const [email, setEmail] = useState(initialEmail)
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  if (isAuthenticated) {
    return <Navigate to={redirectTarget} replace />
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')

    const trimmedEmail = email.trim().toLowerCase()
    if (!trimmedEmail || !EMAIL_PATTERN.test(trimmedEmail)) {
      setError('Please enter a valid email address.')
      return
    }
    if (!password || !password.trim()) {
      setError('Password is required.')
      return
    }

    setLoading(true)
    try {
      const data = await loginUser({ email: trimmedEmail, password })
      if (!data?.access_token) {
        setError('Unexpected response from authentication server.')
        return
      }
      setAuthToken(data.access_token)
      navigate(redirectTarget, { replace: true })
    } catch (err) {
      setError(
        extractApiErrorMessage(err, 'Invalid email or password. Please try again.'),
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-md overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="bg-gradient-to-r from-indigo-600 to-violet-600 px-6 py-5 text-white sm:px-8">
        <h1 className="text-2xl font-bold">Welcome back</h1>
        <p className="mt-1 text-sm text-indigo-100">
          Sign in to browse upcoming events and manage your bookings.
        </p>
      </div>

      <form onSubmit={handleSubmit} noValidate className="space-y-4 p-6 sm:p-8">
        <SuccessMessage message={registrationNotice} />
        <ErrorMessage message={error} />

        <div>
          <label htmlFor="email" className="block text-sm font-medium text-slate-700">
            Email address
          </label>
          <input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            disabled={loading}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div>
          <label htmlFor="password" className="block text-sm font-medium text-slate-700">
            Password
          </label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
            disabled={loading}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-gradient-to-r from-indigo-600 to-violet-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:from-indigo-500 hover:to-violet-500 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? 'Signing in...' : 'Sign In'}
        </button>

        <p className="pt-2 text-center text-sm text-slate-500">
          Don&apos;t have an account?{' '}
          <Link to="/register" className="font-semibold text-indigo-600 hover:text-indigo-500">
            Create one
          </Link>
        </p>
      </form>
    </div>
  )
}
