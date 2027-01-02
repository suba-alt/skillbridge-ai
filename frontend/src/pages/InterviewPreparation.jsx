import { useEffect, useState } from 'react'
import { ArrowRight, CheckCircle2, Clock3, Trash2 } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'

export default function InterviewPreparation() {
  const [roles, setRoles] = useState([])
  const [history, setHistory] = useState([])
  const [roleId, setRoleId] = useState('')
  const [difficulty, setDifficulty] = useState('Beginner')
  const [category, setCategory] = useState('Technical')
  const [session, setSession] = useState(null)
  const [answer, setAnswer] = useState('')
  const [feedback, setFeedback] = useState(null)
  const [questionIndex, setQuestionIndex] = useState(0)
  const [loading, setLoading] = useState(true)
  const [working, setWorking] = useState('')
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [rolesResponse, historyResponse] = await Promise.all([
        api.get('/api/job-roles/'),
        api.get('/api/interviews/sessions')
      ])
      setRoles(rolesResponse.data.job_roles || [])
      setHistory(historyResponse.data.sessions || [])
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load interview preparation'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const start = async () => {
    setWorking('start')
    setError('')
    try {
      const { data } = await api.post('/api/interviews/sessions', {
        role_id: Number(roleId),
        difficulty,
        category
      })
      setSession(data)
      setQuestionIndex(0)
      setFeedback(null)
      setAnswer('')
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to start interview'))
    } finally {
      setWorking('')
    }
  }

  const submitAnswer = async () => {
    if (!answer.trim()) return
    setWorking('answer')
    setError('')
    try {
      const question = session.questions[questionIndex]
      const { data } = await api.post(`/api/interviews/sessions/${session.session_id}/answers`, {
        question_id: question.id,
        answer
      })
      setFeedback(data)
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to submit answer'))
    } finally {
      setWorking('')
    }
  }

  const nextQuestion = () => {
    setFeedback(null)
    setAnswer('')
    setQuestionIndex((current) => current + 1)
  }

  const finish = async () => {
    setWorking('finish')
    setError('')
    try {
      await api.post(`/api/interviews/sessions/${session.session_id}/finish`)
      setSession(null)
      setFeedback(null)
      await load()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to finish interview'))
    } finally {
      setWorking('')
    }
  }

  const removeSession = async (sessionId) => {
    setWorking(`delete-${sessionId}`)
    setError('')
    try {
      await api.delete(`/api/interviews/sessions/${sessionId}`)
      setHistory((current) => current.filter((item) => item.id !== sessionId))
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to delete interview history'))
    } finally {
      setWorking('')
    }
  }

  if (loading) return <Loading label="Loading interview preparation..." />
  if (error && !roles.length) return <ErrorState message={error} onRetry={load} />

  const question = session?.questions?.[questionIndex]
  const complete = session && questionIndex >= session.questions.length

  return <div className="page interview-page">
    <div className="page-heading"><div><span className="eyebrow">AI interview preparation</span><h1>Practice for your next role</h1><p>Work through role-focused questions and receive genuine feedback when the AI provider is configured.</p></div></div>
    {error && <div className="alert-error inline-alert">{error}</div>}
    {!session ? <section className="panel interview-start"><div className="panel-heading"><div><span className="eyebrow">Start a session</span><h2>Configure your interview</h2></div></div><div className="interview-controls"><label>Career role<select value={roleId} onChange={(event) => setRoleId(event.target.value)}><option value="">Select a role</option>{roles.map((role) => <option value={role.id} key={role.id}>{role.role_name}</option>)}</select></label><label>Difficulty<select value={difficulty} onChange={(event) => setDifficulty(event.target.value)}><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select></label><label>Category<select value={category} onChange={(event) => setCategory(event.target.value)}><option>Technical</option><option>Programming</option><option>Database</option><option>System design</option><option>HR and behavioral</option></select></label></div><button className="button primary" disabled={!roleId || working === 'start'} onClick={start}>{working === 'start' ? 'Starting...' : 'Start interview'}<ArrowRight size={16} /></button></section> : <section className="panel interview-session"><div className="panel-heading"><div><span className="eyebrow">{session.provider === 'rule-based' ? 'Curated question bank' : 'AI-generated questions'} · {session.difficulty}</span><h2>{session.role_name} · {session.category}</h2></div><span>{Math.min(questionIndex + 1, session.questions.length)} / {session.questions.length}</span></div>{complete ? <div className="empty-state"><CheckCircle2 size={34} /><h2>Practice session complete</h2><p>Finish the session to save your average score when evaluations exist.</p><button className="button primary" disabled={working === 'finish'} onClick={finish}>{working === 'finish' ? 'Saving...' : 'Finish interview'}</button></div> : question && <><div className="question-card"><span>Question {question.question_number}</span><h3>{question.question_text}</h3></div><label className="answer-label">Your answer<textarea value={answer} onChange={(event) => setAnswer(event.target.value)} rows={8} placeholder="Explain your reasoning. For programming questions, include code or pseudocode." /></label>{feedback && <div className={feedback.evaluation_available ? 'feedback-panel' : 'feedback-panel unavailable'}><h3>{feedback.evaluation_available ? `Practice score: ${feedback.evaluation.score}/100` : 'Automated evaluation unavailable'}</h3>{feedback.evaluation_available ? <><p><b>Strengths:</b> {feedback.evaluation.strengths.join(', ')}</p><p><b>Weaknesses:</b> {feedback.evaluation.weaknesses.join(', ')}</p><p><b>Missing concepts:</b> {feedback.evaluation.missing_concepts.join(', ')}</p><p><b>Suggested improvements:</b> {feedback.evaluation.suggested_improvements.join(' ')}</p><div><b>Improved sample answer</b><p>{feedback.evaluation.improved_answer}</p></div><small>Practice feedback only; not a guaranteed employer assessment.</small></> : <p>{feedback.message}</p>}</div>}<div className="interview-actions">{feedback ? <button className="button primary" onClick={nextQuestion}>Next question <ArrowRight size={16} /></button> : <button className="button primary" disabled={working === 'answer' || !answer.trim()} onClick={submitAnswer}>{working === 'answer' ? 'Evaluating...' : 'Submit answer'}</button>}</div></>}</section>}
    <section className="panel interview-history"><div className="panel-heading"><div><span className="eyebrow">Practice history</span><h2>Previous interview sessions</h2></div></div>{history.length ? <div className="history-list">{history.map((item) => <article key={item.id}><div><strong>{item.role_name}</strong><span>{item.difficulty} · {item.category}</span><small>{item.question_count} questions · {item.average_score == null ? 'No genuine evaluation score yet' : `${item.average_score}% average`}</small></div><button className="icon-button" aria-label={`Delete ${item.role_name} interview history`} disabled={working === `delete-${item.id}`} onClick={() => removeSession(item.id)}><Trash2 size={17} /></button></article>)}</div> : <div className="empty-state"><Clock3 size={28} /><p>No interview sessions yet.</p></div>}</section>
  </div>
}
