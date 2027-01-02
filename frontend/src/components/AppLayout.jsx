import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { Award, BarChart3, Bell, BriefcaseBusiness, CheckCircle2, LayoutDashboard, LogOut, Menu, MessageSquareText, Settings, Sparkles, Target, UserRoundSearch, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { readStoredJson } from '../utils/storage'
import api from '../services/api'

const navItems = [
  { to: '/dashboard', label: 'Overview', icon: LayoutDashboard },
  { to: '/skills', label: 'My Skills', icon: Sparkles },
  { to: '/roles', label: 'Career Roles', icon: BriefcaseBusiness },
  { to: '/analysis', label: 'Skill Gap', icon: Target },
  { to: '/progress', label: 'Learning', icon: CheckCircle2 },
  { to: '/ai', label: 'AI Career Coach', icon: MessageSquareText },
  { to: '/career-comparison', label: 'Career Comparison', icon: UserRoundSearch },
  { to: '/interview', label: 'Interview Prep', icon: BriefcaseBusiness },
  { to: '/achievements', label: 'Achievements', icon: Award },
  { to: '/goals', label: 'Weekly Goals', icon: CheckCircle2 },
  { to: '/profile', label: 'Profile & Settings', icon: Settings },
]

export default function AppLayout() {
  const [open, setOpen] = useState(false)
  const [notifications, setNotifications] = useState([])
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const [notificationError, setNotificationError] = useState('')
  const navigate = useNavigate()
  const user = readStoredJson('skillbridge_user')

  useEffect(() => {
    let active = true
    setNotificationError('')
    api.get('/api/product/notifications')
      .then(({ data }) => {
        if (active) setNotifications(data.notifications || [])
      })
      .catch(() => {
        if (active) setNotificationError('Notifications could not be loaded.')
      })
    return () => { active = false }
  }, [])

  const markRead = async (notification) => {
    if (notification.is_read) return
    try {
      await api.put(`/api/product/notifications/${notification.id}/read`)
      setNotifications((current) => current.map((item) =>
        item.id === notification.id ? { ...item, is_read: true } : item
      ))
    } catch {
      // Keep the notification visible when marking it read fails.
    }

    const retryNotifications = () => {
      setNotificationError('')
      api.get('/api/product/notifications')
        .then(({ data }) => setNotifications(data.notifications || []))
        .catch(() => setNotificationError('Notifications could not be loaded.'))
    }
  }

  const logout = () => {
    localStorage.removeItem('skillbridge_token')
    localStorage.removeItem('skillbridge_user')
    navigate('/login')
  }

  return (
    <div className="app-shell">
      <aside className={open ? 'sidebar open' : 'sidebar'}>
        <div className="brand-row">
          <div className="brand-mark"><BarChart3 size={21} /></div>
          <div className="brand-copy"><strong>SkillBridge</strong><span>AI</span></div>
          <button className="icon-button sidebar-close" onClick={() => setOpen(false)} aria-label="Close navigation"><X size={20} /></button>
        </div>
        <div className="sidebar-context">
          <span>Career workspace</span>
          <strong>Build with clarity</strong>
        </div>
        <nav>
          <span className="nav-section-label">Workspace</span>
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'} onClick={() => setOpen(false)}>
              <Icon size={18} /><span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="avatar">{user.name?.charAt(0)?.toUpperCase() || 'S'}</div>
          <div className="user-meta"><strong>{user.name || 'Student'}</strong><span>{user.email || 'SkillBridge member'}</span></div>
          <button className="icon-button" onClick={logout} aria-label="Log out"><LogOut size={18} /></button>
        </div>
      </aside>
      {open && <button className="sidebar-backdrop" onClick={() => setOpen(false)} aria-label="Close navigation" />}
      <main className="main-content">
        <header className="topbar">
          <button className="icon-button menu-button" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu size={21} /></button>
          <div className="topbar-context"><span>Career intelligence</span><strong>Student workspace</strong></div>
          <div className="notification-wrapper">
            <button className="icon-button notification-button" onClick={() => setNotificationsOpen((current) => !current)} aria-label="Open notifications" aria-expanded={notificationsOpen}>
              <Bell size={18} />
              {notifications.some((item) => !item.is_read) && <span className="notification-dot" />}
            </button>
            {notificationsOpen && <div className="notification-popover"><div className="notification-heading"><strong>Notifications</strong><span>{notifications.filter((item) => !item.is_read).length} unread</span></div>{notificationError ? <div className="notification-error"><p>{notificationError}</p><button className="button secondary small" onClick={retryNotifications}>Retry</button></div> : notifications.length ? notifications.map((item) => <button key={item.id} className={item.is_read ? 'notification-item read' : 'notification-item'} onClick={() => markRead(item)}>{item.title}<span>{item.message}</span><time>{new Date(item.created_at).toLocaleDateString()}</time></button>) : <p>No new notifications.</p>}</div>}
          </div>
          <div className="topbar-status"><span className="live-dot" /><span>Workspace ready</span></div>
        </header>
        <Outlet />
      </main>
    </div>
  )
}
