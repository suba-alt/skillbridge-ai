import { useEffect, useState } from 'react'
import { CalendarDays, ExternalLink, Search } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'
import { normalizeProgressResponse } from '../services/progress'

export default function Progress() {
  const [progress, setProgress] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [drafts, setDrafts] = useState({})

  const load = async () => {
    setLoading(true); setError('')
    try {
      const response = await api.get('/api/progress')
      const normalized = normalizeProgressResponse(response.data, response.status)
      setProgress(normalized)
      setDrafts(Object.fromEntries(normalized.map((item) => [item.skill_id, {
        status: item.status,
        resource_url: item.resource_url || '',
        target_date: item.target_date || ''
      }])))
    } catch (err) { setError(getErrorMessage(err, 'Unable to load learning progress')) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const updateDraft = (skillId, field, value) => setDrafts({ ...drafts, [skillId]: { ...drafts[skillId], [field]: value } })

  const save = async (skillId) => {
    setSaving(true); setError('')
    try {
      await api.put('/api/progress', { skill_id: skillId, ...drafts[skillId] })
      await load()
    } catch (err) { setError(getErrorMessage(err, 'Unable to update progress')) }
    finally { setSaving(false) }
  }

  if (loading) return <Loading label="Loading your learning plan..." />
  if (error && !progress.length) return <ErrorState message={error} onRetry={load} />

  const visible = progress.filter((item) => item.skill_name.toLowerCase().includes(search.toLowerCase()))

  return <div className="page"><div className="page-heading"><div><span className="eyebrow">Learning workspace</span><h1>Track your progress</h1><p>Organize resources, set targets, and mark skills complete.</p></div></div>
    {error && <div className="alert-error inline-alert">{error}</div>}
    <div className="progress-toolbar"><div className="search-box large"><Search size={17} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search learning topics" /></div><div className="progress-summary"><span><b>{progress.filter((p) => p.status === 'Completed').length}</b> completed</span><span><b>{progress.length}</b> total</span></div></div>
    {visible.length ? <div className="progress-list">{visible.map((item) => {
      const draft = drafts[item.skill_id] || {}
      return <article className="progress-card" key={item.skill_id}><div className="progress-card-main"><div className="skill-avatar large">{item.skill_name?.charAt(0)}</div><div><span className="eyebrow">Learning track</span><h2>{item.skill_name}</h2></div></div><div className="progress-fields"><label>Status<select value={draft.status || 'Not Started'} onChange={(e) => updateDraft(item.skill_id, 'status', e.target.value)}><option>Not Started</option><option>In Progress</option><option>Completed</option></select></label><label>Resource URL<input type="url" value={draft.resource_url || ''} onChange={(e) => updateDraft(item.skill_id, 'resource_url', e.target.value)} placeholder="https://example.com/course" /></label><label>Target date<div className="date-input"><CalendarDays size={16} /><input type="date" value={draft.target_date || ''} onChange={(e) => updateDraft(item.skill_id, 'target_date', e.target.value)} /></div></label></div><div className="progress-actions">{draft.resource_url && <a className="icon-button" href={draft.resource_url} target="_blank" rel="noreferrer" aria-label="Open resource"><ExternalLink size={17} /></a>}<button className="button primary small" disabled={saving} onClick={() => save(item.skill_id)}>Save progress</button></div></article>
    })}</div> : <div className="empty-state progress-empty"><CalendarDays size={30} /><h2>Your learning plan is empty</h2><p>Run a skill-gap analysis to add recommended topics.</p></div>}
  </div>
}
