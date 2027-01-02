import { useEffect, useState } from 'react'
import { Save, UserRound } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { Loading, ErrorState } from '../components/Loading'

export default function ProfileSettings() {
  const [profile, setProfile] = useState(null)
  const [roles, setRoles] = useState([])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = async () => {
    setError('')
    try {
      const [profileResponse, rolesResponse] = await Promise.all([
        api.get('/api/product/profile'),
        api.get('/api/job-roles/')
      ])
      setProfile(profileResponse.data)
      setRoles(rolesResponse.data.job_roles || [])
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load profile'))
    }
  }

  useEffect(() => { load() }, [])

  const save = async (event) => {
    event.preventDefault()
    setSaving(true)
    setError('')
    setNotice('')
    try {
      const { data } = await api.put('/api/product/profile', {
        career_interests: profile.career_interests || '',
        target_role_id: profile.target_role_id ? Number(profile.target_role_id) : null,
        learning_preferences: profile.learning_preferences || ''
      })
      setProfile(data)
      setNotice('Profile settings saved.')
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to save profile'))
    } finally {
      setSaving(false)
    }
  }

  if (!profile && !error) return <Loading label="Loading profile settings..." />
  if (error && !profile) return <ErrorState message={error} onRetry={load} />

  return <div className="page profile-page">
    <div className="page-heading"><div><span className="eyebrow">Account settings</span><h1>Profile & preferences</h1><p>Manage the information used to personalize your career workspace.</p></div></div>
    {error && <div className="alert-error inline-alert">{error}</div>}
    {notice && <div className="success-banner">{notice}</div>}
    <form className="panel profile-form" onSubmit={save}>
      <div className="profile-summary"><div className="profile-avatar"><UserRound size={28} /></div><div><h2>{profile.name}</h2><p>{profile.email}</p><small>Account identity fields cannot be changed here.</small></div></div>
      <label>Career interests<textarea value={profile.career_interests || ''} onChange={(event) => setProfile({ ...profile, career_interests: event.target.value })} rows={3} maxLength={500} placeholder="Example: AI products, backend systems, data platforms" /></label>
      <label>Target job role<select value={profile.target_role_id || ''} onChange={(event) => setProfile({ ...profile, target_role_id: event.target.value ? Number(event.target.value) : null })}><option value="">No target role selected</option>{roles.map((role) => <option value={role.id} key={role.id}>{role.role_name}</option>)}</select></label>
      <label>Learning preferences<textarea value={profile.learning_preferences || ''} onChange={(event) => setProfile({ ...profile, learning_preferences: event.target.value })} rows={3} maxLength={500} placeholder="Example: practical projects, short daily sessions, technical readings" /></label>
      <button className="button primary" disabled={saving} type="submit"><Save size={16} />{saving ? 'Saving...' : 'Save profile'}</button>
    </form>
  </div>
}
