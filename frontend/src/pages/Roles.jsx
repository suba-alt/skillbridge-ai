import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, BriefcaseBusiness, Search } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'

export default function Roles() {
  const [roles, setRoles] = useState([])
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)
  const [analyzing, setAnalyzing] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const load = async () => {
    setLoading(true); setError('')
    try { const { data } = await api.get('/api/job-roles/'); setRoles(data.job_roles || []) }
    catch (err) { setError(getErrorMessage(err, 'Unable to load career roles')) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const runAnalysis = async () => {
    if (!selected) return
    setAnalyzing(true); setError('')
    try {
      const { data } = await api.post('/api/analysis', { role_id: selected })
      navigate('/analysis', { state: { result: data } })
    } catch (err) { setError(getErrorMessage(err, 'Analysis could not be completed')) }
    finally { setAnalyzing(false) }
  }

  if (loading) return <Loading label="Loading career opportunities..." />
  if (error && !roles.length) return <ErrorState message={error} onRetry={load} />

  const visible = roles.filter((role) => role.role_name.toLowerCase().includes(search.toLowerCase()))

  return <div className="page"><div className="page-heading"><div><span className="eyebrow">Career explorer</span><h1>Choose your target role</h1><p>Select a role to compare your skills and identify the gap.</p></div></div>
    {error && <div className="alert-error inline-alert">{error}</div>}
    <div className="role-toolbar"><div className="search-box large"><Search size={17} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search career roles" /></div><button className="button primary" disabled={!selected || analyzing} onClick={runAnalysis}>{analyzing ? 'Analyzing...' : 'Analyze selected role'}<ArrowRight size={17} /></button></div>
    <div className="roles-grid">{visible.map((role) => <button type="button" className={selected === role.id ? 'role-card selected' : 'role-card'} key={role.id} onClick={() => setSelected(role.id)}><div className="role-card-top"><div className="role-icon"><BriefcaseBusiness size={20} /></div>{selected === role.id && <span className="selected-check">Selected</span>}</div><h2>{role.role_name}</h2><p>{role.description || 'Explore the skills and experience needed for this career path.'}</p><div className="role-requirements"><span>Required skills ({role.required_skills?.length || 0})</span><small>{role.required_skills?.map((skill) => skill.skill_name).join(', ') || 'No requirements configured'}</small></div><span className="role-link">View skill requirements <ArrowRight size={14} /></span></button>)}</div>
    {!visible.length && <div className="empty-state"><BriefcaseBusiness size={28} /><p>No roles match your search.</p></div>}
  </div>
}
