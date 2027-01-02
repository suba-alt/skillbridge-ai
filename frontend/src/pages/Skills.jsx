import { useEffect, useState } from 'react'
import { Check, Plus, Search, Sparkles, Trash2 } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'

const levels = ['Beginner', 'Intermediate', 'Advanced']

export default function Skills() {
  const [catalog, setCatalog] = useState([])
  const [mine, setMine] = useState([])
  const [levelsMap, setLevelsMap] = useState({})
  const [search, setSearch] = useState('')
  const [skillName, setSkillName] = useState('')
  const [proficiency, setProficiency] = useState('Beginner')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = async () => {
    setLoading(true); setError('')
    try {
      const [all, student] = await Promise.all([api.get('/api/skills'), api.get('/api/student/skills')])
      setCatalog(all.data.skills || [])
      setMine(student.data.skills || [])
      setLevelsMap(Object.fromEntries((student.data.skills || []).map((item) => [item.skill_id, item.proficiency_level])))
    } catch (err) { setError(getErrorMessage(err, 'Unable to load skills')) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const addSkill = async (skill) => {
    setSaving(true); setError(''); setNotice('')
    try {
      await api.post('/api/student/skills', { skills: [{ skill_id: skill.id, proficiency_level: levelsMap[skill.id] || 'Beginner' }] })
      setNotice(`${skill.skill_name} added to your profile`)
      await load()
    } catch (err) { setError(getErrorMessage(err, 'Unable to add skill')) }
    finally { setSaving(false) }
  }

  const addCustomSkill = async (event) => {
    event.preventDefault()
    const trimmed = skillName.trim().replace(/\s+/g, ' ')
    if (!trimmed) { setError('Enter a skill name'); return }
    if (trimmed.length > 100) { setError('Skill names must be 100 characters or fewer'); return }
    setSaving(true); setError(''); setNotice('')
    try {
      const response = await api.post('/api/student/skills', {
        skill_name: trimmed,
        proficiency_level: proficiency,
      })
      const saved = response.data.skill
      setSkillName('')
      setNotice(response.data.already_added ? `${saved.skill_name} is already in your profile` : `${saved.skill_name} added to your profile`)
      await load()
    } catch (err) { setError(getErrorMessage(err, 'Unable to add skill')) }
    finally { setSaving(false) }
  }

  const updateSkill = async (skill) => {
    setSaving(true); setError(''); setNotice('')
    try {
      await api.put('/api/student/skills', { skills: [{ skill_id: skill.skill_id, proficiency_level: levelsMap[skill.skill_id] }] })
      setNotice(`${skill.skill_name} updated`)
      await load()
    } catch (err) { setError(getErrorMessage(err, 'Unable to update skill')) }
    finally { setSaving(false) }
  }

  const deleteSkill = async (skill) => {
    setSaving(true); setError(''); setNotice('')
    try {
      await api.delete(`/api/student/skills/${skill.skill_id}`)
      setNotice(`${skill.skill_name} removed from your profile`)
      await load()
    } catch (err) { setError(getErrorMessage(err, 'Unable to remove skill')) }
    finally { setSaving(false) }
  }

  if (loading) return <Loading label="Loading your skill profile..." />
  if (error && !catalog.length) return <ErrorState message={error} onRetry={load} />

  const mineIds = new Set(mine.map((item) => item.skill_id))
  const query = search.trim().toLowerCase()
  const visible = catalog.filter((item) => item.skill_name.toLowerCase().includes(query))

  return <div className="page"><div className="page-heading"><div><span className="eyebrow">Skill profile</span><h1>Skills & proficiency</h1><p>Map what you know and keep your experience current.</p></div></div>
    {error && <div className="alert-error inline-alert">{error}</div>}{notice && <div className="success-banner">{notice}</div>}
    <div className="skills-layout"><section className="panel"><div className="panel-heading"><div><span className="eyebrow">Platform catalog</span><h2>Add skills</h2></div><div className="search-box"><Search size={16} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search skills" aria-label="Search skills" /></div></div>
      <form className="custom-skill-form" onSubmit={addCustomSkill}><div className="custom-skill-input"><Sparkles size={16} /><input value={skillName} onChange={(e) => setSkillName(e.target.value)} list="skill-suggestions" maxLength={100} placeholder="Type any skill, e.g. AI Agents" aria-label="Skill name" /><datalist id="skill-suggestions">{visible.slice(0, 8).map((skill) => <option key={skill.id} value={skill.skill_name} />)}</datalist></div><select value={proficiency} onChange={(e) => setProficiency(e.target.value)} aria-label="New skill proficiency"><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select><button className="button primary" disabled={saving || !skillName.trim()} type="submit"><Plus size={16} />{saving ? 'Adding...' : 'Add skill'}</button></form>
      <p className="skill-input-help">Suggestions are optional—you can save a custom skill even when there is no match.</p><div className="catalog-list">{visible.map((skill) => { const owned = mineIds.has(skill.id); return <div className="catalog-row" key={skill.id}><div className="skill-avatar"><Sparkles size={16} /></div><div className="catalog-info"><strong>{skill.skill_name}</strong><span>{skill.category || 'General skill'}</span></div>{owned ? <span className="owned-label"><Check size={14} />Added</span> : <><select value={levelsMap[skill.id] || 'Beginner'} onChange={(e) => setLevelsMap({ ...levelsMap, [skill.id]: e.target.value })} aria-label={`Level for ${skill.skill_name}`}><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select><button className="icon-button add-button" disabled={saving} onClick={() => addSkill(skill)} aria-label={`Add ${skill.skill_name}`}><Plus size={18} /></button></>}</div>})}</div>{!visible.length && <div className="empty-state compact"><p>No catalog match. Use the input above to add it as a custom skill.</p></div>}</section>
    <section className="panel"><div className="panel-heading"><div><span className="eyebrow">Your expertise</span><h2>My skills</h2></div><span className="count-badge">{mine.length}</span></div>{mine.length ? <div className="mine-list">{mine.map((skill) => <div className="mine-row" key={skill.skill_id}><div><strong>{skill.skill_name}</strong><span>{skill.category || 'General skill'}</span></div><select value={levelsMap[skill.skill_id] || skill.proficiency_level} onChange={(e) => setLevelsMap({ ...levelsMap, [skill.skill_id]: e.target.value })}><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select><button className="button secondary small" disabled={saving} onClick={() => updateSkill(skill)}>Save</button><button className="icon-button delete-skill-button" disabled={saving} onClick={() => deleteSkill(skill)} aria-label={`Remove ${skill.skill_name}`}><Trash2 size={16} /></button></div>)}</div> : <div className="empty-state"><Sparkles size={28} /><p>Your skill profile is empty.</p></div>}</section></div></div>
}
