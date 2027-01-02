import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Award,
  BookOpen,
  BriefcaseBusiness,
  CheckCircle2,
  CircleDashed,
  RefreshCw,
  Sparkles,
  Target,
  TrendingUp
} from 'lucide-react'
import { BarChart, Bar, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'
import { readStoredJson } from '../utils/storage'

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const user = readStoredJson('skillbridge_user')

  const load = async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true)
    else setLoading(true)
    setError('')
    try {
      const response = await api.get('/api/dashboard')
      setData(response.data)
    } catch (err) { setError(getErrorMessage(err, 'Unable to load your dashboard')) }
    finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  const weeklyActivity = useMemo(() => {
    const days = Array.from({ length: 7 }, (_, index) => {
      const date = new Date()
      date.setHours(0, 0, 0, 0)
      date.setDate(date.getDate() - (6 - index))
      return {
        key: date.toISOString().slice(0, 10),
        label: date.toLocaleDateString(undefined, { weekday: 'short' }),
        value: 0
      }
    })
    const activityByDay = new Map(days.map((day) => [day.key, day]));
    (data?.activity || []).forEach((item) => {
      const key = new Date(item.timestamp).toISOString().slice(0, 10)
      if (activityByDay.has(key)) activityByDay.get(key).value += 1
    })
    return days
  }, [data])

  const hasWeeklyActivity = weeklyActivity.some((day) => day.value > 0)

  useEffect(() => { load() }, [])
  if (loading) return <Loading label="Preparing your dashboard..." />
  if (error) return <ErrorState message={error} onRetry={load} />
  if (!data) return <ErrorState message="Dashboard data is unavailable." onRetry={load} />

  const readiness = data.readiness || {}
  const metrics = data.metrics || {}
  const selectedRole = data.selected_role
  const rawSkillGap = data.skill_gap || {}
  const skillGap = {
    matched: Array.isArray(rawSkillGap.matched) ? rawSkillGap.matched : [],
    missing: Array.isArray(rawSkillGap.missing) ? rawSkillGap.missing : [],
    additional: Array.isArray(rawSkillGap.additional) ? rawSkillGap.additional : []
  }
  const activity = Array.isArray(data.activity) ? data.activity : []
  const nextActions = Array.isArray(data.next_actions) ? data.next_actions : []
  const studentSkills = Array.isArray(data.student_skills) ? data.student_skills : []
  const totalGoals = Number(metrics.total_goals) || 0
  const completedGoals = Number(metrics.completed_goals) || 0
  const pendingGoals = Math.max(totalGoals - completedGoals, 0)
  const progressChart = [
    { name: 'Completed', value: completedGoals },
    { name: 'Pending', value: pendingGoals }
  ]
  const gapChart = [
    { name: 'Matched', value: Number(readiness.matched_count) || 0 },
    { name: 'Missing', value: Number(readiness.missing_count) || 0 }
  ]
  const proficiencyBySkill = Object.fromEntries(
    studentSkills.map((skill) => [skill.skill_id, skill.proficiency_level])
  )

  return <div className="page">
    <section className="dashboard-hero">
      <div>
        <span className="hero-kicker"><Sparkles size={14} /> Career intelligence</span>
        <h1>Good to see you, {user.name?.split(' ')[0] || 'Student'}.</h1>
        <p>Turn your current skills into a focused career plan with a clear view of what to learn next.</p>
      </div>
      <div className="hero-actions">
        <button className="button hero-refresh" onClick={() => load(true)} disabled={refreshing}>
          <RefreshCw size={16} className={refreshing ? 'spinning' : ''} />
          {refreshing ? 'Refreshing...' : 'Refresh'}
        </button>
        <Link className="button hero-action" to="/roles">Explore career roles <ArrowRight size={17} /></Link>
      </div>
    </section>
    <div className="page-heading dashboard-section-heading">
      <div><span className="eyebrow">Your snapshot</span><h2>Career workspace</h2></div>
      <span className="section-caption">{selectedRole ? selectedRole.role_name : 'No career role selected'}</span>
    </div>
    <div className="metric-grid">
      <article className="metric-card"><div className="metric-icon violet"><Sparkles size={20} /></div><div><span>Total skills</span><strong>{metrics.total_skills}</strong><small>Added to your profile</small></div></article>
      <article className="metric-card"><div className="metric-icon blue"><CheckCircle2 size={20} /></div><div><span>Matched skills</span><strong>{readiness.matched_count}</strong><small>For selected role</small></div></article>
      <article className="metric-card"><div className="metric-icon amber"><CircleDashed size={20} /></div><div><span>Missing skills</span><strong>{readiness.missing_count}</strong><small>Role requirements</small></div></article>
      <article className="metric-card"><div className="metric-icon green"><Award size={20} /></div><div><span>Learning progress</span><strong>{metrics.learning_progress}%</strong><small>{metrics.completed_goals} of {metrics.total_goals} goals completed</small></div></article>
    </div>
    <div className="dashboard-grid">
      <section className="panel readiness-panel">
        <div className="panel-heading"><div><span className="eyebrow">Role readiness</span><h2>{selectedRole?.role_name || 'Career readiness'}</h2></div><Link to="/roles">Select role <ArrowRight size={15} /></Link></div>
        {selectedRole && readiness.total_required ? <div className="readiness-card">
          <div className="readiness-ring" style={{ '--readiness': `${readiness.percentage * 3.6}deg` }}>
            <strong>{readiness.percentage}%</strong><span>{readiness.status}</span>
          </div>
          <div>
            <h3>{readiness.status}</h3>
            <p>{readiness.matched_count} of {readiness.total_required} required skills are already in your profile.</p>
            <div className="readiness-breakdown"><span><b>{readiness.matched_count}</b> matched</span><span><b>{readiness.missing_count}</b> missing</span></div>
          </div>
        </div> : <div className="empty-state"><Target size={30} /><h3>{selectedRole ? 'No required skills available' : 'No career role selected'}</h3><p>{selectedRole ? 'This role does not have required skills yet.' : 'Choose a role to calculate your real readiness score.'}</p><Link to="/roles">Choose a role</Link></div>}
      </section>
      <section className="panel activity-panel">
        <div className="panel-heading"><div><span className="eyebrow">Learning overview</span><h2>Progress analytics</h2></div><Link to="/progress">View all <ArrowRight size={14} /></Link></div>
        {metrics.total_goals ? <div className="dashboard-chart">
          <ResponsiveContainer width="100%" height={210}><BarChart data={progressChart} margin={{ top: 12, right: 8, left: -18, bottom: 0 }}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e8eaf2" /><XAxis dataKey="name" tick={{ fontSize: 12 }} /><YAxis allowDecimals={false} tick={{ fontSize: 11 }} /><Tooltip /><Bar dataKey="value" fill="#6958db" radius={[7, 7, 0, 0]} /></BarChart></ResponsiveContainer>
        </div> : <div className="empty-state"><BookOpen size={28} /><p>No learning goals yet.</p><Link to="/roles">Find a role to begin</Link></div>}
      </section>
    </div>
    <div className="dashboard-grid phase-two-grid">
      <section className="panel"><div className="panel-heading"><div><span className="eyebrow">Skill gap analysis</span><h2>Role requirements</h2></div><span className="section-caption">{readiness.total_required} required</span></div>
        {readiness.total_required ? <><div className="gap-summary"><span><b>{readiness.matched_count}</b> matched</span><span><b>{readiness.missing_count}</b> missing</span></div><div className="gap-chart"><ResponsiveContainer width="100%" height={150}><BarChart data={gapChart} layout="vertical" margin={{ left: 8, right: 24 }}><CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e8eaf2" /><XAxis type="number" allowDecimals={false} hide /><YAxis type="category" dataKey="name" width={72} tick={{ fontSize: 12 }} /><Tooltip /><Bar dataKey="value" radius={[0, 6, 6, 0]} fill="#6958db" /></BarChart></ResponsiveContainer></div><div className="skill-gap-list">{skillGap.matched.map((skill) => <div key={`matched-${skill.skill_id}`}><span className="gap-dot matched" /><div><strong>{skill.skill_name}</strong><small>{skill.category || 'General skill'} · {proficiencyBySkill[skill.skill_id] || 'Level unavailable'}</small></div><span className="matched-pill">Matched</span></div>)}{skillGap.missing.map((skill) => <div key={`missing-${skill.skill_id}`}><span className="gap-dot" /><div><strong>{skill.skill_name}</strong><small>{skill.category || 'General skill'} · Missing</small></div><span className="priority-pill">Next focus</span></div>)}{skillGap.additional.map((skill) => <div key={`additional-${skill.skill_id}`}><span className="gap-dot" /><div><strong>{skill.skill_name}</strong><small>{skill.category || 'General skill'} · Additional profile skill</small></div><span className="priority-pill">Additional</span></div>)}</div></> : <div className="empty-state"><CircleDashed size={28} /><p>{selectedRole ? 'No required skills are configured for this role.' : 'Select a role to view the skill gap.'}</p></div>}
      </section>
      <section className="panel"><div className="panel-heading"><div><span className="eyebrow">Rule-based guidance</span><h2>Recommended Next Steps</h2></div><span className="section-caption">Based on your data</span></div>
        {nextActions.length ? <div className="next-actions">{nextActions.map((item) => <div key={`${item.type}-${item.skill_id}`}><div className="next-action-icon"><TrendingUp size={18} /></div><div><strong>{item.title}</strong><p>{item.description}</p></div><ArrowRight size={16} /></div>)}</div> : <div className="empty-state"><CheckCircle2 size={28} /><p>No next actions are needed right now.</p><span>Add skills or select a role to receive recommendations.</span></div>}
      </section>
    </div>
    <div className="dashboard-grid phase-two-grid">
      <section className="panel"><div className="panel-heading"><div><span className="eyebrow">Recent verified events</span><h2>Career activity timeline</h2></div></div>
        {activity.length ? <div className="timeline">{activity.map((item, index) => <div className="timeline-item" key={`${item.type}-${item.timestamp}-${index}`}><span className="timeline-dot" /><div><strong>{item.title}</strong><time>{new Date(item.timestamp).toLocaleString()}</time></div></div>)}</div> : <div className="empty-state"><Target size={28} /><p>No verified activity yet.</p><span>Skill, progress, and analysis events will appear here.</span></div>}
      </section>
      <section className="panel"><div className="panel-heading"><div><span className="eyebrow">Historical activity</span><h2>Weekly learning activity</h2></div><span className="section-caption">Last 7 days</span></div>
        {hasWeeklyActivity ? <div className="dashboard-chart"><ResponsiveContainer width="100%" height={220}><BarChart data={weeklyActivity} margin={{ top: 12, right: 8, left: -18, bottom: 0 }}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e8eaf2" /><XAxis dataKey="label" tick={{ fontSize: 11 }} /><YAxis allowDecimals={false} tick={{ fontSize: 11 }} /><Tooltip /><Bar dataKey="value" fill="#6958db" radius={[7, 7, 0, 0]} /></BarChart></ResponsiveContainer></div> : <div className="empty-state"><TrendingUp size={28} /><p>No activity recorded this week.</p><span>Verified events from the last seven days will appear here.</span></div>}
      </section>
    </div>
    <section className="insight-strip"><div className="insight-icon"><TrendingUp size={22} /></div><div><span className="eyebrow">Career insight</span><h2>Keep momentum with a role-led plan</h2><p>Recommendations are rule-based and derived only from your selected role's missing skills and current learning progress.</p></div><Link className="button secondary" to="/roles">View roles <ArrowRight size={16} /></Link></section>
  </div>
}
