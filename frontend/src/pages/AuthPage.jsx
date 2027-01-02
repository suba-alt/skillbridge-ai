
import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  BarChart3,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  User
} from 'lucide-react'

import api, { getErrorMessage } from '../services/api'
import { writeStoredJson } from '../utils/storage'

export default function AuthPage() {
  const location = useLocation()
  const navigate = useNavigate()

  const isRegister = location.pathname === '/register'

  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [form, setForm] = useState({
    name: '',
    email: '',
    password: ''
  })

  const handleChange = (event) => {
    const { name, value } = event.target

    setForm((previous) => ({
      ...previous,
      [name]: value
    }))
  }

  const submit = async (event) => {
    event.preventDefault()

    if (loading) return

    setError('')
    setLoading(true)

    try {
      if (isRegister) {
        await api.post('/api/auth/register', {
          name: form.name.trim(),
          email: form.email.trim(),
          password: form.password
        })

        navigate('/login', {
          replace: true,
          state: { registered: true }
        })

        return
      }

      const response = await api.post('/api/auth/login', {
        email: form.email.trim(),
        password: form.password
      })

      const data = response.data

      // Validate backend response
      if (!data || typeof data !== 'object') {
        throw new Error('Invalid login response from server.')
      }

      if (!data.access_token) {
        throw new Error(
          data.message || 'Login response did not include an access token.'
        )
      }

      // Save authentication token
      localStorage.setItem(
        'skillbridge_token',
        data.access_token
      )

      // Save user information
      if (data.user && typeof data.user === 'object') {
        writeStoredJson('skillbridge_user', data.user)
      } else {
        localStorage.removeItem('skillbridge_user')
      }

      // Navigate to dashboard
      navigate('/dashboard', {
        replace: true
      })

    } catch (err) {
      console.error('Authentication error:', err)

      setError(
        getErrorMessage(
          err,
          isRegister ? 'Registration failed.' : 'Login failed.'
        )
      )

    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">

      {/* Left showcase section */}
      <section className="auth-showcase">

        <div className="auth-brand">
          <div className="brand-mark">
            <BarChart3 size={22} />
          </div>

          <span>
            SkillBridge <b>AI</b>
          </span>
        </div>

        <div className="showcase-copy">
          <span className="eyebrow">
            Career intelligence platform
          </span>

          <h1>
            Turn your skills into
            <br />
            <em>your next opportunity.</em>
          </h1>

          <p>
            Discover skill gaps, build focused learning plans,
            and move confidently toward your ideal role.
          </p>
          <div className="showcase-benefits" aria-label="Platform benefits">
            <span><b>01</b> Map your current skills</span>
            <span><b>02</b> Compare target career roles</span>
            <span><b>03</b> Build a focused learning plan</span>
          </div>
        </div>

        <div className="showcase-metrics">
          <div>
            <strong>AI</strong>
            <span>Skill analysis</span>
          </div>

          <div>
            <strong>360°</strong>
            <span>Career visibility</span>
          </div>

          <div>
            <strong>1:1</strong>
            <span>Learning plan</span>
          </div>
        </div>

      </section>

      {/* Right authentication section */}
      <section className="auth-panel">

        <div className="auth-card">

          <div className="auth-heading">
            <div className="auth-mobile-brand">
              <div className="brand-mark"><BarChart3 size={19} /></div>
              <strong>SkillBridge <span>AI</span></strong>
            </div>
            <span>
              {isRegister ? 'Create account' : 'Welcome back'}
            </span>

            <h2>
              {isRegister
                ? 'Start your journey'
                : 'Sign in to SkillBridge'}
            </h2>
          </div>

          {location.state?.registered && (
            <div className="success-banner">
              Account created. Please sign in.
            </div>
          )}

          {error && (
            <div className="alert-error" role="alert">
              {error}
            </div>
          )}

          <form onSubmit={submit}>

            {isRegister && (
              <label>
                Full name

                <div className="input-wrap">
                  <User size={18} />

                  <input
                    type="text"
                    name="name"
                    value={form.name}
                    onChange={handleChange}
                    placeholder="Enter your full name"
                    autoComplete="name"
                    required
                  />
                </div>
              </label>
            )}

            <label>
              Email address

              <div className="input-wrap">
                <Mail size={18} />

                <input
                  type="email"
                  name="email"
                  value={form.email}
                  onChange={handleChange}
                  placeholder="you@example.com"
                  autoComplete="email"
                  required
                />
              </div>
            </label>

            <label>
              Password

              <div className="input-wrap">
                <LockKeyhole size={18} />

                <input
                  type={showPassword ? 'text' : 'password'}
                  name="password"
                  value={form.password}
                  onChange={handleChange}
                  placeholder={
                    isRegister
                      ? 'Minimum 8 characters'
                      : 'Enter your password'
                  }
                  autoComplete={
                    isRegister
                      ? 'new-password'
                      : 'current-password'
                  }
                  required
                />

                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={
                    showPassword ? 'Hide password' : 'Show password'
                  }
                >
                  {showPassword
                    ? <EyeOff size={18} />
                    : <Eye size={18} />}
                </button>
              </div>
            </label>

            <button
              type="submit"
              className="button primary auth-submit"
              disabled={loading}
            >
              {loading
                ? 'Please wait...'
                : isRegister
                  ? 'Create account'
                  : 'Sign in'}

              <ArrowRight size={18} />
            </button>

          </form>

          <p className="auth-switch">
            {isRegister
              ? 'Already have an account?'
              : 'New to SkillBridge?'}

            {' '}

            <Link to={isRegister ? '/login' : '/register'}>
              {isRegister ? 'Sign in' : 'Create account'}
            </Link>
          </p>

        </div>

      </section>

    </div>
  )
}
