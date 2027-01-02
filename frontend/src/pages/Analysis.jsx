import { useEffect, useState } from 'react'
import { useLocation, Link } from 'react-router-dom'
import { ArrowRight, CheckCircle2, CircleDashed, Target } from 'lucide-react'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts'

export default function Analysis() {
  const location = useLocation()
  const [result, setResult] = useState(location.state?.result || null)

  useEffect(() => { if (location.state?.result) setResult(location.state.result) }, [location.state])

  if (!result) return <div className="page"><div className="empty-analysis"><div className="empty-icon"><Target size={34} /></div><span className="eyebrow">Skill gap analysis</span><h1>No analysis yet</h1><p>Choose a career role and we’ll compare it against your skill profile.</p><Link className="button primary" to="/roles">Choose a role <ArrowRight size={17} /></Link></div></div>

  const chartData = [{ name: 'Matched', value: result.matched_count }, { name: 'Missing', value: result.missing_count }]
  const barData = [...(result.matched_skills || []).map((item) => ({ name: item.skill_name, value: 100 })), ...(result.missing_skills || []).map((item) => ({ name: item.skill_name, value: 0 }))]

  return <div className="page"><div className="page-heading"><div><span className="eyebrow">Analysis #{result.analysis_id}</span><h1>{result.job_role} readiness</h1><p>A clear view of your strongest matches and most important gaps.</p></div><Link className="button secondary" to="/roles">New analysis</Link></div>
    <div className="analysis-metrics"><div className="analysis-score"><div><span>Match score</span><strong>{result.match_percentage}%</strong></div><div className="progress-track"><span style={{ width: `${result.match_percentage}%` }} /></div></div><div><span>Required skills</span><strong>{result.total_required}</strong></div><div><span>Matched</span><strong className="green-text">{result.matched_count}</strong></div><div><span>Missing</span><strong className="amber-text">{result.missing_count}</strong></div></div>
    <div className="charts-grid"><section className="panel chart-panel"><div className="panel-heading"><div><span className="eyebrow">Coverage</span><h2>Skill match</h2></div></div><div className="pie-wrap"><ResponsiveContainer width="100%" height={260}><PieChart><Pie data={chartData} dataKey="value" innerRadius={68} outerRadius={98} paddingAngle={4}>{chartData.map((entry, index) => <Cell key={entry.name} fill={index === 0 ? '#6f63df' : '#f2a93b'} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer><div className="chart-center"><strong>{result.match_percentage}%</strong><span>match</span></div></div></section>
      <section className="panel chart-panel"><div className="panel-heading"><div><span className="eyebrow">Requirements</span><h2>Skill breakdown</h2></div></div><div className="bar-wrap"><ResponsiveContainer width="100%" height={260}><BarChart data={barData} layout="vertical" margin={{ left: 8, right: 20 }}><CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e8eaf2" /><XAxis type="number" domain={[0, 100]} hide /><YAxis type="category" dataKey="name" width={95} tick={{ fontSize: 12 }} /><Tooltip /><Bar dataKey="value" radius={[0, 6, 6, 0]} fill="#6f63df" /></BarChart></ResponsiveContainer></div></section></div>
    <div className="dashboard-grid analysis-details"><section className="panel"><div className="panel-heading"><div><span className="eyebrow">Strong matches</span><h2>Matched skills</h2></div></div><div className="skill-detail-list">{result.matched_skills?.length ? result.matched_skills.map((skill) => <div key={skill.skill_id}><CheckCircle2 size={18} /><strong>{skill.skill_name}</strong><span>Current: {skill.proficiency_level || 'Saved'} · Required: {skill.required_proficiency || 'Beginner'} · Importance: {skill.importance || 3}/5</span></div>) : <div className="empty-state compact"><p>No matched skills yet.</p></div>}</div></section><section className="panel"><div className="panel-heading"><div><span className="eyebrow">Recommended focus</span><h2>Missing skills</h2></div></div><div className="recommendation-list">{result.recommendations?.length ? result.recommendations.map((item) => <a key={item.skill} href={item.resource_url} target="_blank" rel="noreferrer"><div><CircleDashed size={18} /><strong>{item.skill}</strong></div><ArrowRight size={16} /></a>) : <div className="empty-state compact"><p>No gaps identified.</p></div>}</div></section></div>
    {result.unmatched_skills?.length > 0 && <div className="analysis-note"><strong>Saved profile skills not required for this role:</strong> {result.unmatched_skills.map((skill) => skill.skill_name).join(', ')}. {result.unmatched_skills_note}</div>}
  </div>
}
