import { useEffect, useState } from 'react'
import { Award, CheckCircle2, LockKeyhole, Plus, Target, Trash2 } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'

export default function AchievementsGoals() {
  const [tab, setTab] = useState('achievements')
  const [achievements, setAchievements] = useState([])
  const [goals, setGoals] = useState([])
  const [streak, setStreak] = useState(null)
  const [skills, setSkills] = useState([])
  const [targetHours, setTargetHours] = useState(5)
  const [skillIds, setSkillIds] = useState([])
  const [activityHours, setActivityHours] = useState(1)
  const [loading, setLoading] = useState(true)
  const [working, setWorking] = useState('')
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [achievementResponse, goalResponse, streakResponse, skillResponse] = await Promise.all([
        api.get('/api/product/achievements'),
        api.get('/api/product/weekly-goals'),
        api.get('/api/product/streak'),
        api.get('/api/student/skills')
      ])
      setAchievements(achievementResponse.data.achievements || [])
      setGoals(goalResponse.data.goals || [])
      setStreak(streakResponse.data)
      setSkills(skillResponse.data.skills || [])
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load achievements and goals'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const saveGoal = async (event) => {
    event.preventDefault()
    setWorking('goal')
    setError('')
    try {
      await api.post('/api/product/weekly-goals', {
        target_hours: Number(targetHours),
        skill_ids: skillIds
      })
      await load()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to save weekly goal'))
    } finally {
      setWorking('')
    }
  }

  const deleteGoal = async (goalId) => {
    setWorking(`delete-${goalId}`)
    setError('')
    try {
      await api.delete(`/api/product/weekly-goals/${goalId}`)
      setGoals((current) => current.filter((goal) => goal.id !== goalId))
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to delete weekly goal'))
    } finally {
      setWorking('')
    }
  }

  const recordActivity = async () => {
    setWorking('activity')
    setError('')
    try {
      await api.post('/api/product/activity', {
        activity_type: 'Learning',
        skill_id: skillIds[0] || null,
        duration_hours: Number(activityHours),
        source_type: 'manual',
        source_id: null,
        goal_id: goals[0]?.id || null
      })
      await load()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to record learning activity'))
    } finally {
      setWorking('')
    }
  }

  if (loading) return <Loading label="Loading achievements and learning goals..." />

  return <div className="page achievements-page">
    <div className="page-heading"><div><span className="eyebrow">Learning engagement</span><h1>Achievements & goals</h1><p>Earn badges and track progress only from genuine recorded activity.</p></div></div>
    {error && <div className="alert-error inline-alert">{error}</div>}
    <div className="ai-tabs" role="tablist"><button className={tab === 'achievements' ? 'active' : ''} onClick={() => setTab('achievements')}>Achievements</button><button className={tab === 'goals' ? 'active' : ''} onClick={() => setTab('goals')}>Weekly goals</button><button className={tab === 'streak' ? 'active' : ''} onClick={() => setTab('streak')}>Learning streak</button></div>
    {tab === 'achievements' && <div className="achievement-grid">{achievements.map((item) => <article className={item.earned_at ? 'panel achievement-card earned' : 'panel achievement-card'} key={item.id}>{item.earned_at ? <CheckCircle2 size={24} /> : <LockKeyhole size={24} />}<span className="eyebrow">{item.category}</span><h2>{item.name}</h2><p>{item.description}</p><small>{item.earned_at ? `Earned ${new Date(item.earned_at).toLocaleDateString()}` : item.unlock_condition}</small></article>)}</div>}
    {tab === 'goals' && <><section className="panel goal-form"><div className="panel-heading"><div><span className="eyebrow">This week</span><h2>Set a weekly learning target</h2></div></div><form onSubmit={saveGoal}><label>Target learning hours<input type="number" min="0.5" max="168" step="0.5" value={targetHours} onChange={(event) => setTargetHours(event.target.value)} /></label><fieldset><legend>Skills to focus on</legend>{skills.map((skill) => <label className="goal-skill" key={skill.skill_id}><input type="checkbox" checked={skillIds.includes(skill.skill_id)} onChange={(event) => setSkillIds(event.target.checked ? [...skillIds, skill.skill_id] : skillIds.filter((id) => id !== skill.skill_id))} />{skill.skill_name}</label>)}</fieldset><button className="button primary" disabled={working === 'goal'} type="submit"><Plus size={16} />Save weekly goal</button></form></section><section className="panel"><div className="panel-heading"><div><span className="eyebrow">Progress</span><h2>Weekly goals</h2></div></div>{goals.length ? <div className="goal-list">{goals.map((goal) => <article key={goal.id}><div><strong>Week of {new Date(`${goal.week_start}T00:00:00`).toLocaleDateString()}</strong><span>{goal.completed_hours} of {goal.target_hours} hours · {goal.completion_percentage}%</span></div><div className="progress-track"><span style={{ width: `${Math.min(goal.completion_percentage, 100)}%` }} /></div><div className="goal-skills">{goal.skills.map((skill) => <b key={skill.skill_id}>{skill.skill_name}</b>)}</div><button className="icon-button" aria-label="Delete weekly goal" disabled={working === `delete-${goal.id}`} onClick={() => deleteGoal(goal.id)}><Trash2 size={17} /></button></article>)}</div> : <div className="empty-state"><Target size={28} /><p>No weekly goal yet.</p></div>}<div className="manual-activity"><label>Record completed learning hours<input type="number" min="0.5" max="24" step="0.5" value={activityHours} onChange={(event) => setActivityHours(event.target.value)} /></label><button className="button secondary" disabled={working === 'activity'} onClick={recordActivity}>Record activity</button></div></section></>}
    {tab === 'streak' && streak && <section className="panel streak-panel"><div className="streak-metrics"><article><span>Current streak</span><strong>{streak.current_streak} days</strong></article><article><span>Longest streak</span><strong>{streak.longest_streak} days</strong></article></div><div className="streak-calendar">{streak.active_days.map((day) => <span key={day} title={day}>{new Date(`${day}T00:00:00`).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</span>)}</div><p>Streaks increase only from verified learning activities recorded for each date.</p></section>}
  </div>
}
