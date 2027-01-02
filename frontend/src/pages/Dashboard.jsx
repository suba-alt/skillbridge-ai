import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Award, BookOpen, BriefcaseBusiness, Sparkles, Target, TrendingUp } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'
import { readStoredJson } from '../utils/storage'
import { normalizeProgressResponse } from '../services/progress'

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const user = readStoredJson('skillbridge_user')

  const load = async () => {
    setLoading(true); setError('')
    try {
      const [skills, progress, roles] = await Promise.all([
        api.get('/api/student/skills'), api.get('/api/progress'), api.get('/api/job-roles/')
      ])
      setData({
        skills: skills.data,
        progress: normalizeProgressResponse(progress.data, progress.status),
        roles: roles.data
      })
    } catch (err) { setError(getErrorMessage(err, 'Unable to load your dashboard')) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])
  if (loading) return <Loading label="Preparing your dashboard..." />
  if (error) return <ErrorState message={error} onRetry={load} />

  const completed = data.progress.filter((item) => item.status === 'Completed').length
  const inProgress = data.progress.filter((item) => item.status === 'In Progress').length

  return <div className="page">
    <section className="dashboard-hero">
      <div>
        <span className="hero-kicker"><Sparkles size={14} /> Career intelligence</span>
        <h1>Good to see you, {user.name?.split(' ')[0] || 'Student'}.</h1>
        <p>Turn your current skills into a focused career plan with a clear view of what to learn next.</p>
      </div>
      <Link className="button hero-action" to="/roles">Explore career roles <ArrowRight size={17} /></Link>
    </section>
    <div className="page-heading dashboard-section-heading"><div><span className="eyebrow">Your snapshot</span><h2>Career workspace</h2></div><span className="section-caption">Live data from your profile</span></div>
    <div className="metric-grid">
      <article className="metric-card"><div className="metric-icon violet"><Sparkles size={20} /></div><div><span>Skills mapped</span><strong>{data.skills.total_skills}</strong><small>Across your profile</small></div></article>
      <article className="metric-card"><div className="metric-icon blue"><BriefcaseBusiness size={20} /></div><div><span>Career roles</span><strong>{data.roles.count}</strong><small>Available to explore</small></div></article>
      <article className="metric-card"><div className="metric-icon amber"><BookOpen size={20} /></div><div><span>In progress</span><strong>{inProgress}</strong><small>Active learning tracks</small></div></article>
      <article className="metric-card"><div className="metric-icon green"><Award size={20} /></div><div><span>Completed</span><strong>{completed}</strong><small>Skills completed</small></div></article>
    </div>
    <div className="dashboard-grid">
      <section className="panel readiness-panel"><div className="panel-heading"><div><span className="eyebrow">Recommended next step</span><h2>Career readiness</h2></div><Link to="/analysis">Run analysis <ArrowRight size={15} /></Link></div><div className="readiness-card"><div className="readiness-ring"><Target size={27} /><strong>{data.skills.total_skills ? 'Active' : 'Start'}</strong></div><div><h3>{data.skills.total_skills ? 'Your profile is taking shape' : 'Build your skill profile'}</h3><p>{data.skills.total_skills ? 'Complete a role analysis to reveal your strongest opportunities and exact skill gaps.' : 'Add your current skills to unlock personalized career analysis.'}</p><Link className="text-link" to="/skills">Manage skills <ArrowRight size={14} /></Link></div></div></section>
      <section className="panel activity-panel"><div className="panel-heading"><div><span className="eyebrow">Recent activity</span><h2>Learning progress</h2></div><Link to="/progress">View all <ArrowRight size={14} /></Link></div>{data.progress.length ? <div className="activity-list">{data.progress.slice(0, 4).map((item) => <div className="activity-item" key={item.skill_id}><div className="skill-avatar">{item.skill_name?.charAt(0)}</div><div><strong>{item.skill_name}</strong><span>{item.status}</span></div><div className={`status-pill ${item.status.toLowerCase().replaceAll(' ', '-')}`}>{item.status}</div></div>)}</div> : <div className="empty-state"><BookOpen size={28} /><p>No learning progress yet.</p><Link to="/roles">Choose a career role</Link></div>}</section>
    </div>
    <section className="insight-strip"><div className="insight-icon"><TrendingUp size={22} /></div><div><span className="eyebrow">Career insight</span><h2>Keep momentum with a role-led plan</h2><p>Choose a target role, compare it with your current skills, then turn the gaps into a manageable learning sequence.</p></div><Link className="button secondary" to="/roles">View roles <ArrowRight size={16} /></Link></section>
  </div>
}
