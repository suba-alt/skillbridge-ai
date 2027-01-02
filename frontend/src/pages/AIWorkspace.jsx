import { useEffect, useState } from 'react'
import { Bot, CheckCircle2, Clock3, Sparkles, Target } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'

const tabs = [
  { id: 'explanation', label: 'Skill-gap explanation' },
  { id: 'roadmap', label: 'Learning roadmap' },
  { id: 'recommendations', label: 'Career recommendations' },
  { id: 'assistant', label: 'AI learning assistant' }
]

export default function AIWorkspace() {
  const [tab, setTab] = useState('explanation')
  const [status, setStatus] = useState(null)
  const [explanation, setExplanation] = useState(null)
  const [roadmaps, setRoadmaps] = useState([])
  const [recommendations, setRecommendations] = useState([])
  const [discoveredRoles, setDiscoveredRoles] = useState([])
  const [discoverySource, setDiscoverySource] = useState('')
  const [messages, setMessages] = useState([])
  const [duration, setDuration] = useState(30)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(true)
  const [working, setWorking] = useState('')
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [statusResult, explanationResult, roadmapResult, recommendationResult, discoveryResult, chatResult] =
        await Promise.allSettled([
          api.get('/api/ai/status'),
          api.post('/api/ai/skill-gap-explanation'),
          api.get('/api/ai/roadmaps'),
          api.post('/api/ai/career-recommendations'),
          api.post('/api/ai/career-discovery'),
          api.get('/api/ai/chat')
        ])
      const errors = []
      const read = (result, fallback, label) => {
        if (result.status === 'fulfilled') return result.value.data
        errors.push(label)
        return fallback
      }
      setStatus(read(statusResult, { configured: false }, 'provider status'))
      setExplanation(read(explanationResult, null, 'skill-gap explanation'))
      setRoadmaps(read(roadmapResult, { roadmaps: [] }, 'roadmaps').roadmaps || [])
      setRecommendations(read(recommendationResult, { recommendations: [] }, 'recommendations').recommendations || [])
      const discovery = read(discoveryResult, { suggestions: [], source: '' }, 'career discovery')
      setDiscoveredRoles(discovery.suggestions || [])
      setDiscoverySource(discovery.source || '')
      setMessages(read(chatResult, { messages: [] }, 'chat history').messages || [])
      setError(errors.length ? `Some AI sections are temporarily unavailable: ${errors.join(', ')}.` : '')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const generateRoadmap = async () => {
    setWorking('roadmap')
    setError('')
    try {
      const { data } = await api.post('/api/ai/roadmaps', { duration_days: duration })
      setRoadmaps((current) => [{
        id: data.roadmap_id,
        role_name: data.plan.role_name,
        duration_days: data.plan.duration_days,
        provider: data.plan.mode,
        plan: data.plan
      }, ...current])
      setTab('roadmap')
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to generate roadmap'))
    } finally {
      setWorking('')
    }
  }

  const updateMilestone = async (roadmapId, milestoneId, completed) => {
    setWorking(`milestone-${milestoneId}`)
    setError('')
    try {
      await api.put(`/api/ai/roadmaps/${roadmapId}/milestones/${milestoneId}`, { completed })
      setRoadmaps((current) => current.map((roadmap) => roadmap.id === roadmapId ? {
        ...roadmap,
        plan: {
          ...roadmap.plan,
          milestones: roadmap.plan.milestones.map((item) =>
            item.id === milestoneId ? { ...item, completed } : item
          )
        }
      } : roadmap))
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to update milestone'))
    } finally {
      setWorking('')
    }
  }

  const sendMessage = async (event) => {
    event.preventDefault()
    if (!message.trim()) return
    setWorking('assistant')
    setError('')
    const text = message.trim()
    setMessage('')
    const pendingId = `pending-${Date.now()}`
    setMessages((current) => [...current, {
      id: pendingId,
      role: 'user',
      content: text,
      provider: 'pending'
    }])
    try {
      const { data } = await api.post('/api/ai/chat', { message: text })
      setMessages((current) => [
        ...current.filter((item) => item.id !== pendingId),
        {
          id: `assistant-${Date.now()}`,
          role: 'assistant',
          content: data.message,
          provider: data.provider
        }
      ])
    } catch (err) {
      setMessages((current) => current.filter((item) => item.id !== pendingId))
      setError(getErrorMessage(err, 'Unable to send message'))
    } finally {
      setWorking('')
    }
  }

  const clearChat = async () => {
    setWorking('clear')
    setError('')
    try {
      await api.delete('/api/ai/chat')
      setMessages([])
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to clear conversation'))
    } finally {
      setWorking('')
    }
  }

  if (loading) return <Loading label="Preparing your AI career workspace..." />

  return <div className="page ai-page">
    <div className="page-heading">
      <div><span className="eyebrow">Phase 3 · AI career intelligence</span><h1>Career learning workspace</h1><p>Personalized guidance built from your verified SkillBridge profile.</p></div>
      <span className={`provider-pill ${status?.configured ? 'configured' : ''}`}>
        {status?.configured ? 'Gemini configured' : 'Rule-based fallback'}
      </span>
    </div>
    {error && <div className="alert-error inline-alert">{error}</div>}
    {!status?.configured && <div className="ai-notice"><Sparkles size={18} /><div><strong>Rule-based mode</strong><p>No AI provider key is configured. Recommendations are transparently generated from your real skill and progress data.</p></div></div>}
    <div className="ai-tabs" role="tablist">
      {tabs.map((item) => <button key={item.id} role="tab" aria-selected={tab === item.id} className={tab === item.id ? 'active' : ''} onClick={() => setTab(item.id)}>{item.label}</button>)}
    </div>

    {tab === 'explanation' && <section className="panel ai-panel">
      <div className="panel-heading"><div><span className="eyebrow">{explanation?.mode === 'ai' ? 'AI-generated' : 'Rule-based explanation'}</span><h2>{explanation?.title || 'Skill-gap explanation'}</h2></div><Target size={22} /></div>
      <p className="ai-summary">{explanation?.summary}</p>
      <div className="ai-explanation-grid">
        <div><h3>Skills you already have</h3>{explanation?.matched?.map((item) => <div className="ai-list-item" key={item.skill}><CheckCircle2 size={16} /><div><strong>{item.skill}</strong><span>{item.explanation}</span></div></div>)}</div>
         <div><h3>Skills to prioritize</h3>{explanation?.missing?.map((item) => <div className="ai-list-item missing" key={item.skill}><Clock3 size={16} /><div><strong>{item.skill}</strong><span>{item.why_it_matters}</span><small>{item.priority} priority</small></div></div>)}</div>
         {explanation?.additional?.length > 0 && <div><h3>Additional profile skills</h3>{explanation.additional.map((item) => <div className="ai-list-item" key={item.skill}><CheckCircle2 size={16} /><div><strong>{item.skill}</strong><span>{item.explanation}</span></div></div>)}</div>}
      </div>
      <div className="next-steps"><h3>What to do next</h3>{explanation?.next_steps?.map((item) => <span key={item}>{item}</span>)}</div>
    </section>}

    {tab === 'roadmap' && <section className="ai-panel">
      <div className="roadmap-controls panel"><div><span className="eyebrow">Personalized roadmap</span><h2>Choose a learning horizon</h2><p>Generated from your selected role, missing skills, and current progress.</p></div><div><select value={duration} onChange={(event) => setDuration(Number(event.target.value))}><option value={30}>30 days</option><option value={60}>60 days</option><option value={90}>90 days</option></select><button className="button primary" disabled={working === 'roadmap'} onClick={generateRoadmap}>{working === 'roadmap' ? 'Generating...' : 'Generate roadmap'}</button></div></div>
      {roadmaps.length ? <div className="roadmap-list">{roadmaps.map((roadmap) => <article className="panel roadmap-card" key={roadmap.id}><div className="panel-heading"><div><span className="eyebrow">{roadmap.provider === 'rule-based' ? 'Rule-based roadmap' : 'AI roadmap'} · {roadmap.duration_days} days</span><h2>{roadmap.role_name}</h2></div></div><p>{roadmap.plan.summary}</p><div className="milestone-grid">{roadmap.plan.milestones?.map((item) => <div className={item.completed ? 'milestone completed' : 'milestone'} key={item.id || `${roadmap.id}-${item.week_number}`}><span>Week {item.week_number}</span><h3>{item.title}</h3><p>{item.objective}</p><div className="milestone-tags">{item.skills?.map((skill) => <b key={skill}>{skill}</b>)}</div><strong>Practical exercise</strong><p>{item.exercises?.join(' ')}</p><strong>Mini project</strong><p>{item.project}</p><strong>Milestone</strong><p>{item.milestone}</p><small>{item.estimated_hours} estimated hours</small>{item.id && <button className="button secondary small" disabled={working === `milestone-${item.id}`} onClick={() => updateMilestone(roadmap.id, item.id, !item.completed)}>{item.completed ? 'Mark incomplete' : 'Mark complete'}</button>}</div>)}</div></article>)}</div> : <div className="panel empty-state"><Target size={30} /><h3>No roadmap yet</h3><p>Generate a 30-, 60-, or 90-day plan from your verified profile.</p></div>}
    </section>}

    {tab === 'recommendations' && <section className="panel ai-panel"><div className="panel-heading"><div><span className="eyebrow">Database career match</span><h2>Intelligent career recommendations</h2></div></div><p className="ai-summary">Scores are calculated from your complete profile and verified database role requirements.</p>{recommendations.length ? <div className="recommendation-cards">{recommendations.map((item) => <article key={item.role_name}><div><span>{item.readiness_percentage}% readiness</span><h3>{item.role_name}</h3></div><p>{item.reason}</p><div className="recommendation-columns"><div><b>Matching</b>{item.matching_skills?.map((skill) => <span key={skill}>{skill}</span>)}</div><div><b>Missing</b>{item.missing_skills?.map((skill) => <span key={skill}>{skill}</span>)}</div></div><small>{item.calculation}</small></article>)}</div> : <div className="empty-state"><Target size={28} /><p>No career recommendation is available yet.</p><span>Complete a skill-gap analysis for a career role.</span></div>}{discoveredRoles.length > 0 && <div className="discovery-section"><div className="panel-heading"><div><span className="eyebrow">{discoverySource === 'google-gemini' ? 'Gemini discovery' : 'Discovery fallback'}</span><h2>New role possibilities</h2></div></div><p className="ai-summary">These are unverified suggestions. Their required skills were restricted to the existing skill catalogue and they were not saved automatically.</p><div className="recommendation-cards">{discoveredRoles.map((item) => <article key={item.role_name}><span>{item.domain}</span><h3>{item.role_name}</h3><p>{item.why_relevant}</p><small>Catalogue-backed skills: {item.required_skills.join(', ')}</small></article>)}</div></div>}</section>}

    {tab === 'assistant' && <section className="panel ai-chat"><div className="panel-heading"><div><span className="eyebrow">{status?.configured ? 'Gemini assistant' : 'Rule-based assistant'}</span><h2>Career learning assistant</h2></div><button className="button secondary small" disabled={working === 'clear'} onClick={clearChat}>Clear chat</button></div><div className="chat-history">{messages.length ? messages.map((item) => <div className={`chat-message ${item.role}`} key={item.id}><span>{item.role === 'user' ? 'You' : 'SkillBridge'}</span><p>{item.content}</p></div>) : <div className="empty-state"><Bot size={30} /><p>Ask about a skill, job requirement, study plan, project, or interview.</p></div>}</div>{working === 'assistant' && <div className="chat-loading"><span className="spinner" />Preparing a response...</div>}<form className="chat-form" onSubmit={sendMessage}><textarea value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Ask a career or technical learning question..." rows={3} /><button className="button primary" disabled={working === 'assistant' || !message.trim()} type="submit">Send</button></form></section>}
  </div>
}
