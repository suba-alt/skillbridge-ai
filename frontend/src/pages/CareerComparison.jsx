import { useEffect, useState } from 'react'
import { ArrowRight, BriefcaseBusiness, CheckCircle2, CircleDashed, GitCompareArrows } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'

export default function CareerComparison() {
  const [roles, setRoles] = useState([])
  const [selected, setSelected] = useState([])
  const [comparisons, setComparisons] = useState([])
  const [calculation, setCalculation] = useState('')
  const [recommended, setRecommended] = useState(null)
  const [loading, setLoading] = useState(true)
  const [working, setWorking] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const { data } = await api.get('/api/job-roles/')
      setRoles(data.job_roles || [])
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load career roles'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const toggleRole = (roleId) => {
    setSelected((current) => current.includes(roleId)
      ? current.filter((id) => id !== roleId)
      : current.length < 3 ? [...current, roleId] : current)
  }

  const compare = async () => {
    setWorking(true)
    setError('')
    try {
      const { data } = await api.post('/api/career/compare', { role_ids: selected })
      setComparisons(data.comparisons || [])
      setCalculation(data.calculation)
      setRecommended(data.recommended_role)
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to compare career paths'))
    } finally {
      setWorking(false)
    }
  }

  if (loading) return <Loading label="Loading career comparison data..." />
  if (error && !roles.length) return <ErrorState message={error} onRetry={load} />

  return <div className="page comparison-page">
    <div className="page-heading"><div><span className="eyebrow">Career path comparison</span><h1>Compare career paths</h1><p>Select two or three roles and compare readiness using actual role requirements.</p></div><GitCompareArrows size={30} /></div>
    {error && <div className="alert-error inline-alert">{error}</div>}
    <section className="panel role-picker"><div className="panel-heading"><div><span className="eyebrow">Choose roles</span><h2>Career options</h2></div><span className="section-caption">{selected.length}/3 selected</span></div><div className="role-choice-grid">{roles.map((role) => <button type="button" className={selected.includes(role.id) ? 'role-choice selected' : 'role-choice'} key={role.id} onClick={() => toggleRole(role.id)}><BriefcaseBusiness size={18} /><div><strong>{role.role_name}</strong><small>{role.description || 'Career role'}</small></div>{selected.includes(role.id) && <CheckCircle2 size={17} />}</button>)}</div><button className="button primary" disabled={selected.length < 2 || working} onClick={compare}>{working ? 'Comparing...' : 'Compare selected roles'}<ArrowRight size={16} /></button></section>
    {comparisons.length ? <>
      {recommended && <section className="comparison-recommendation"><SparkIcon /><div><span className="eyebrow">Highest current readiness</span><h2>{recommended.role_name}</h2><p>{recommended.readiness_percentage}% readiness. This is a data-based starting point, not a guarantee of suitability.</p></div></section>}
      <div className="comparison-grid">{comparisons.map((role) => <article className="panel comparison-card" key={role.id}><div className="comparison-role"><BriefcaseBusiness size={20} /><div><h2>{role.role_name}</h2><p>{role.description || 'Career role'}</p></div></div><div className="comparison-readiness"><strong>{role.readiness_percentage}%</strong><div className="progress-track"><span style={{ width: `${role.readiness_percentage}%` }} /></div><small>{role.matched_count} matched · {role.missing_count} missing · {role.additional_count} additional</small></div><div className="comparison-skills"><h3>Matched skills</h3>{role.matched_skills.map((skill) => <span key={`m-${skill.skill_id}`}><CheckCircle2 size={13} />{skill.skill_name} · {skill.proficiency_level}</span>)}</div><div className="comparison-skills missing"><h3>Missing skills</h3>{role.missing_skills.map((skill) => <span key={`x-${skill.skill_id}`}><CircleDashed size={13} />{skill.skill_name}</span>)}</div><div className="comparison-skills"><h3>Additional profile skills</h3>{role.additional_skills.map((skill) => <span key={`a-${skill.skill_id}`}><SparkIcon />{skill.skill_name} · {skill.proficiency_level}</span>)}</div><div className="priority-box"><b>Learning priorities</b>{role.recommended_priorities.map((skill) => <small key={skill}>{skill}</small>)}</div></article>)}</div>
      <section className="panel comparison-table-panel"><div className="panel-heading"><div><span className="eyebrow">Clear comparison</span><h2>Role requirement table</h2></div></div><div className="comparison-table-wrap"><table><thead><tr><th>Role</th><th>Required</th><th>Matched</th><th>Missing</th><th>Readiness</th></tr></thead><tbody>{comparisons.map((role) => <tr key={role.id}><td>{role.role_name}</td><td>{role.required_count}</td><td>{role.matched_count}</td><td>{role.missing_count}</td><td>{role.readiness_percentage}%</td></tr>)}</tbody></table></div><p className="calculation-note">{calculation}</p></section>
    </> : <section className="panel empty-state comparison-empty"><GitCompareArrows size={34} /><h2>Compare your next career move</h2><p>Select at least two roles with available skill requirements.</p></section>}
  </div>
}

function SparkIcon() {
  return <div className="recommendation-icon">★</div>
}
