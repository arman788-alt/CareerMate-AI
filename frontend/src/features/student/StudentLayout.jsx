import { useState } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import Brand from '../../components/Brand.jsx'
import NotificationBell from '../../components/NotificationBell.jsx'
import { useAuth } from '../auth/AuthContext.jsx'

const navigation = [
  { label: 'Overview', to: '/student', glyph: '▦', end: true },
  { label: 'Explore jobs', to: '/student/jobs', glyph: '⌕' },
  { label: 'My applications', to: '/student/applications', glyph: '▤' },
  { label: 'My profile', to: '/student/profile', glyph: '◉' },
  { label: 'My skills', to: '/student/skills', glyph: '✳' },
  { label: 'Career recommendations', to: '/student/recommendations', glyph: '↗' },
  { label: 'Skill gap analysis', to: '/student/skill-gap', glyph: '⌁' },
  { label: 'Resume analyzer', to: '/student/resume', glyph: '▧' },
  { label: 'AI career assistant', to: '/student/assistant', glyph: '✦' },
  { label: 'Learning roadmap', to: '/student/roadmap', glyph: '⌖' },
  { label: 'Settings', to: '/student/settings', glyph: '⚙' },
]

export default function StudentLayout({ children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const doLogout = async () => { await logout(); navigate('/') }

  return <div className="workspace-shell">
    {menuOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setMenuOpen(false)} />}
    <aside className={`workspace-sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
      <div className="sidebar-brand-row"><Brand /><button className="icon-button sidebar-close" aria-label="Close navigation" onClick={() => setMenuOpen(false)}>×</button></div>
      <div className="sidebar-label">YOUR WORKSPACE</div>
      <nav className="sidebar-nav" aria-label="Student navigation">
        {navigation.map((item) => <NavLink key={item.label} to={item.to} end={item.end} onClick={() => setMenuOpen(false)} className={({ isActive }) => `sidebar-link ${isActive ? 'sidebar-active' : ''}`}><span className="nav-glyph">{item.glyph}</span><span>{item.label}</span></NavLink>)}
      </nav>
      <div className="sidebar-bottom"><div className="sidebar-tip"><span className="tip-star">✳</span><p>Your path is yours.<br /><strong>Make it a good one.</strong></p></div><button className="sidebar-link" onClick={doLogout}><span className="nav-glyph">↪</span><span>Sign out</span></button></div>
    </aside>
    <div className="workspace-main">
      <header className="workspace-header">
        <button className="icon-button mobile-menu" aria-label="Open navigation" onClick={() => setMenuOpen(true)}>☰</button>
        <div className="header-greeting"><span>CAREERMATE AI <span className="header-divider">/</span> STUDENT</span><strong>Make your next move matter.</strong></div>
        <div className="header-actions"><span className="header-date">A space for your next step</span><NotificationBell /><div className="user-avatar" aria-label={user?.full_name}>{user?.full_name?.slice(0, 1)?.toUpperCase() || 'S'}</div><div className="header-user"><strong>{user?.full_name}</strong><span>Student</span></div><button className="icon-button header-signout" onClick={doLogout} aria-label="Sign out" title="Sign out">↪</button></div>
      </header>
      <main className="workspace-content">{children}</main>
    </div>
  </div>
}
