import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { ArrowRight, BarChart3, Eye, EyeOff, LockKeyhole, Mail, User } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { writeStoredJson } from '../utils/storage'

export default function AuthPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const isRegister = location.pathname === '/register'
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ name: '', email: '', password: '' })

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (isRegister) {
        await api.post('/api/auth/register', form)
        navigate('/login', { replace: true, state: { registered: true } })
      } else {
        const { data } = await api.post('/api/auth/login', { email: form.email, password: form.password })
        if (!data.access_token) throw new Error('Login response did not include an access token')
        localStorage.setItem('skillbridge_token', data.access_token)
        writeStoredJson('skillbridge_user', data.user)
        navigate('/dashboard', { replace: true })
      }
    } catch (err) {
      setError(getErrorMessage(err, isRegister ? 'Registration failed' : 'Login failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <section className="auth-showcase">
        <div className="auth-brand"><div className="brand-mark"><BarChart3 size={22} /></div><span>SkillBridge <b>AI</b></span></div>
        <div className="showcase-copy">
          <span className="eyebrow">Career intelligence platform</span>
          <h1>Turn your skills into<br /><em>your next opportunity.</em></h1>
          <p>Discover skill gaps, build focused learning plans, and move confidently toward your ideal role.</p>
        </div>
        <div className="showcase-metrics"><div><strong>AI</strong><span>Skill analysis</span></div><div><strong>360°</strong><span>Career visibility</span></div><div><strong>1:1</strong><span>Learning plan</span></div></div>
      </section>
      <section className="auth-panel">
        <div className="auth-card">
          <div className="auth-heading"><span>{isRegister ? 'Create account' : 'Welcome back'}</span><h2>{isRegister ? 'Start your journey' : 'Sign in to SkillBridge'}</h2></div>
          {location.state?.registered && <div className="success-banner">Account created. Please sign in.</div>}
          {error && <div className="alert-error">{error}</div>}
          <form onSubmit={submit}>
            {isRegister && <label>Full name<div className="input-wrap"><User size={18} /><input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Alex Morgan" required /></div></label>}
            <label>Email address<div className="input-wrap"><Mail size={18} /><input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="you@example.com" required /></div></label>
            <label>Password<div className="input-wrap"><LockKeyhole size={18} /><input type={showPassword ? 'text' : 'password'} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder={isRegister ? 'Minimum 8 characters' : 'Enter your password'} required /><button type="button" onClick={() => setShowPassword(!showPassword)} aria-label="Toggle password">{showPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button></div></label>
            <button className="button primary auth-submit" disabled={loading}>{loading ? 'Please wait...' : (isRegister ? 'Create account' : 'Sign in')}<ArrowRight size={18} /></button>
          </form>
          <p className="auth-switch">{isRegister ? 'Already have an account?' : "New to SkillBridge?"} <Link to={isRegister ? '/login' : '/register'}>{isRegister ? 'Sign in' : 'Create account'}</Link></p>
        </div>
      </section>
    </div>
  )
}
