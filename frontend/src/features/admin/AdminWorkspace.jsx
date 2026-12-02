import { Link, NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'
import { useCallback, useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, getErrorMessage } from '../../services/api.js'
import Notice from '../../components/Notice.jsx'
import Loading from '../../components/Loading.jsx'

const sections = [
  { path: '/admin', label: 'Overview', icon: '▦', end: true },
  { path: '/admin/users', label: 'User management', icon: '◉' },
  { path: '/admin/companies', label: 'Company management', icon: '▣' },
  { path: '/admin/jobs', label: 'Job management', icon: '▤' },
  { path: '/admin/audit-events', label: 'Audit events', icon: '?' },
]

function isRecord(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
}

function isDelta(value) {
  return isRecord(value) && 'from' in value && 'to' in value
}

function formatDeltaValue(value) {
  return value === null || value === undefined || value === '' ? '—' : String(value)
}

function formatAuditMetadata(metadata) {
  if (!isRecord(metadata)) return ''

  const parts = []

  if (isRecord(metadata.changes)) {
    for (const [field, delta] of Object.entries(metadata.changes)) {
      if (!isDelta(delta)) continue
      parts.push(`${field.replaceAll('_', ' ')}: ${formatDeltaValue(delta.from)} → ${formatDeltaValue(delta.to)}`)
    }
  }

  for (const [field, value] of Object.entries(metadata)) {
    if (field === 'changes') continue
    if (!isDelta(value)) continue
    parts.push(`${field.replaceAll('_', ' ')}: ${formatDeltaValue(value.from)} → ${formatDeltaValue(value.to)}`)
  }

  return parts.join(' · ')
}

function AdminShell({ children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  return <div className="workspace-shell">
    {menuOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setMenuOpen(false)} />}
    <aside className={`workspace-sidebar admin-sidebar ${menuOpen ? 'sidebar-open' : ''}`}><div className="sidebar-brand-row"><Link className="brand" to="/admin"><span className="brand-mark"><span /><span /><span /></span><span>CareerMate<span className="brand-ai"> AI</span></span></Link><button className="icon-button sidebar-close" aria-label="Close navigation" onClick={() => setMenuOpen(false)}>×</button></div><div className="sidebar-label">ADMINISTRATION</div><nav className="sidebar-nav" onClick={() => setMenuOpen(false)}>{sections.map((section) => <NavLink key={section.path} end={section.end} to={section.path} className={({ isActive }) => `sidebar-link ${isActive ? 'sidebar-active' : ''}`}><span className="nav-glyph">{section.icon}</span>{section.label}</NavLink>)}</nav><div className="sidebar-bottom"><button className="sidebar-link" onClick={async () => { await logout(); navigate('/') }}><span className="nav-glyph">↪</span>Sign out</button></div></aside>
    <div className="workspace-main"><header className="workspace-header"><button className="icon-button mobile-menu" aria-label="Open navigation" onClick={() => setMenuOpen(true)}>☰</button><div className="header-greeting"><span>CAREERMATE AI <span className="header-divider">/</span> ADMINISTRATOR</span><strong>Platform operations</strong></div><div className="header-actions"><div className="user-avatar">{user?.full_name?.[0]?.toUpperCase() || 'A'}</div><div className="header-user"><strong>{user?.full_name}</strong><span>Administrator</span></div></div></header><main className="workspace-content">{children}</main></div>
  </div>
}

function AdminUnavailable({ section = 'platform analytics' }) {
  return <div className="feature-page"><div className="page-heading"><div><span className="eyebrow">ADMINISTRATION</span><h1>{section}</h1><p>Manage CareerMate AI platform activity and records.</p></div></div><section className="panel page-panel admin-api-notice"><span className="admin-notice-icon">⌁</span><h2>Administrative data APIs are not available yet.</h2><p>This page needs backend administrator endpoints before it can safely read or change platform records. The current backend does not expose user, company, job moderation, or analytics APIs, so this workspace avoids showing sample counts or attempting unsupported requests.</p><Link to="/admin" className="text-link">Back to admin overview</Link></section></div>
}

function AdminOverview() {
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    api.get('/admin/analytics/summary/')
      .then(({ data }) => { if (active) setSummary(data) })
      .catch((reason) => { if (active) setError(getErrorMessage(reason)) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  if (loading) return <div className="feature-page"><Loading label="Loading platform summary…" /></div>
  return <div className="feature-page">
    <div className="page-heading"><div><span className="eyebrow">ADMINISTRATION</span><h1>Platform overview</h1><p>Aggregated platform activity. Personal profile and resume details are not shown here.</p></div></div>
    <Notice>{error}</Notice>
    {summary && <>
      <section className="admin-metric-grid" aria-label="Platform totals">
        <article className="panel admin-metric-card"><span>Registered users</span><strong>{summary.users.total}</strong><small>{summary.users.students} students · {summary.users.recruiters} recruiters</small></article>
        <article className="panel admin-metric-card"><span>Active companies</span><strong>{summary.companies.active}</strong><small>{summary.companies.total} total companies</small></article>
        <article className="panel admin-metric-card"><span>Published jobs</span><strong>{summary.jobs.published}</strong><small>{summary.jobs.total} total postings</small></article>
        <article className="panel admin-metric-card"><span>Applications</span><strong>{summary.applications.total}</strong><small>{summary.recent_activity.audit_events} admin actions this week</small></article>
      </section>
      <div className="admin-analytics-grid">
        <section className="panel page-panel admin-chart-panel"><div className="form-section-title"><div><h2>Jobs and applications</h2><p>Daily activity over the last seven days</p></div></div>
          <div className="admin-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={summary.recent_activity.daily} margin={{ top: 12, right: 8, left: -20, bottom: 0 }}><CartesianGrid stroke="#efedf5" vertical={false} /><XAxis dataKey="date" tickFormatter={(value) => new Date(`${value}T00:00:00`).toLocaleDateString(undefined, { weekday: 'short' })} tickLine={false} axisLine={false} fontSize={10} /><YAxis allowDecimals={false} tickLine={false} axisLine={false} fontSize={10} /><Tooltip labelFormatter={(value) => new Date(`${value}T00:00:00`).toLocaleDateString()} /><Bar dataKey="applications" name="Applications" fill="#7668d4" radius={[5, 5, 0, 0]} /><Bar dataKey="jobs" name="Jobs posted" fill="#42a77a" radius={[5, 5, 0, 0]} /></BarChart></ResponsiveContainer></div>
        </section>
        <section className="panel page-panel admin-status-panel"><div className="form-section-title"><div><h2>Job status</h2><p>Current posting distribution</p></div></div>
          {Object.entries(summary.jobs.by_status).map(([key, value]) => <div className="admin-status-row" key={key}><span>{key.replace('_', ' ')}</span><strong>{value}</strong></div>)}
          <div className="form-section-title admin-application-title"><div><h2>Application status</h2></div></div>
          {Object.entries(summary.applications.by_status).map(([key, value]) => <div className="admin-status-row" key={key}><span>{key.replace('_', ' ')}</span><strong>{value}</strong></div>)}
        </section>
      </div>
    </>}
    {!summary && !error && <div className="empty-panel">Analytics are not available yet.</div>}
  </div>
}

function AdminUsersPage() {
  const { user: signedInUser } = useAuth()
  const [users, setUsers] = useState([])
  const [count, setCount] = useState(0)
  const [search, setSearch] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const [role, setRole] = useState('')
  const [active, setActive] = useState('')
  const [page, setPage] = useState(1)
  const [hasNext, setHasNext] = useState(false)
  const [hasPrevious, setHasPrevious] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const loadUsers = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const { data } = await api.get('/admin/users/', { params: {
        search: appliedSearch || undefined,
        role: role || undefined,
        is_active: active || undefined,
        page,
      } })
      setUsers(data.results || []); setCount(data.count || 0)
      setHasNext(Boolean(data.next)); setHasPrevious(Boolean(data.previous))
    } catch (reason) { setError(getErrorMessage(reason)) }
    finally { setLoading(false) }
  }, [active, appliedSearch, page, role])
  useEffect(() => { loadUsers() }, [loadUsers])

  const updateUser = async (target, changes, message) => {
    setError(''); setSuccess('')
    try {
      const { data } = await api.patch(`/admin/users/${target.id}/`, changes)
      setUsers((current) => current.map((item) => item.id === data.id ? { ...item, ...data } : item))
      setSuccess(message)
    } catch (reason) {
      setError(getErrorMessage(reason))
      loadUsers()
    }
  }

  const applySearch = (event) => { event.preventDefault(); setPage(1); setAppliedSearch(search.trim()) }
  const changeRole = (target, nextRole) => updateUser(target, { role: nextRole }, 'User role updated and logged.')
  const toggleActive = (target) => updateUser(
    target,
    { is_active: !target.is_active },
    target.is_active ? 'User account deactivated and logged.' : 'User account reactivated and logged.',
  )

  return <div className="feature-page">
    <div className="page-heading"><div><span className="eyebrow">ADMINISTRATION</span><h1>User management</h1><p>Search accounts and make limited role or access changes.</p></div></div>
    <Notice>{error}</Notice><Notice tone="info">{success}</Notice>
    <section className="panel page-panel admin-users-panel">
      <form className="admin-user-filters" onSubmit={applySearch}>
        <label className="admin-search"><span>⌕</span><input aria-label="Search users" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name or email" /></label>
        <label className="admin-filter"><span>Role</span><select value={role} onChange={(event) => { setRole(event.target.value); setPage(1) }}><option value="">All roles</option><option value="student">Student</option><option value="recruiter">Recruiter</option><option value="administrator">Administrator</option></select></label>
        <label className="admin-filter"><span>Account</span><select value={active} onChange={(event) => { setActive(event.target.value); setPage(1) }}><option value="">All states</option><option value="true">Active</option><option value="false">Inactive</option></select></label>
        <button className="button button-primary" type="submit">Search</button>
      </form>
      {loading ? <Loading label="Loading accounts…" /> : users.length ? <>
        <div className="admin-table-scroll"><table className="admin-user-table"><thead><tr><th>User</th><th>Role</th><th>Account</th><th>Joined</th><th>Actions</th></tr></thead><tbody>
          {users.map((item) => {
            const privileged = item.role === 'administrator'
            const self = item.id === signedInUser?.id
            return <tr key={item.id}><td><strong>{item.full_name}</strong><span>{item.email}</span></td><td>
              {privileged ? <span className="admin-role-pill">Administrator</span> : <select aria-label={`Role for ${item.email}`} value={item.role} onChange={(event) => changeRole(item, event.target.value)}><option value="student">Student</option><option value="recruiter">Recruiter</option></select>}
            </td><td><span className={`admin-state-pill ${item.is_active ? 'is-active' : 'is-inactive'}`}>{item.is_active ? 'Active' : 'Inactive'}</span></td><td>{new Date(item.created_at).toLocaleDateString()}</td><td><button className="button button-secondary admin-action" disabled={privileged || self} onClick={() => toggleActive(item)}>{item.is_active ? 'Deactivate' : 'Reactivate'}</button></td></tr>
          })}
        </tbody></table></div>
        <div className="admin-list-footer"><span>{count} account{count === 1 ? '' : 's'} found · page {page}</span><div><button className="button button-secondary" disabled={!hasPrevious || loading} onClick={() => setPage((current) => current - 1)}>Previous</button><button className="button button-secondary" disabled={!hasNext || loading} onClick={() => setPage((current) => current + 1)}>Next</button></div></div>
      </> : <div className="empty-panel"><span>⌕</span><strong>No accounts found.</strong><p>Try changing the search or filter values.</p></div>}
    </section>
    <p className="admin-safety-note">Administrator and superuser accounts cannot be changed here. Changes are recorded in the audit trail.</p>
  </div>
}

function AdminCompaniesPage() {
  const [companies, setCompanies] = useState([])
  const [count, setCount] = useState(0)
  const [search, setSearch] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const [active, setActive] = useState('')
  const [page, setPage] = useState(1)
  const [hasNext, setHasNext] = useState(false)
  const [hasPrevious, setHasPrevious] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadCompanies = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const { data } = await api.get('/admin/companies/', { params: {
        search: appliedSearch || undefined,
        is_active: active || undefined,
        page,
      } })
      setCompanies(data.results || []); setCount(data.count || 0)
      setHasNext(Boolean(data.next)); setHasPrevious(Boolean(data.previous))
    } catch (reason) { setError(getErrorMessage(reason)) }
    finally { setLoading(false) }
  }, [active, appliedSearch, page])

  useEffect(() => { loadCompanies() }, [loadCompanies])

  const toggleCompany = async (company) => {
    setError(''); setSuccess('')
    try {
      const { data } = await api.patch(`/admin/companies/${company.id}/status/`, { is_active: !company.is_active })
      setCompanies((current) => current.map((item) => item.id === data.id ? data : item))
      setSuccess(company.is_active ? 'Company suspended and action logged.' : 'Company reactivated and action logged.')
    } catch (reason) {
      setError(getErrorMessage(reason))
      loadCompanies()
    }
  }

  return <div className="feature-page">
    <div className="page-heading"><div><span className="eyebrow">ADMINISTRATION</span><h1>Company management</h1><p>Review company profiles and control whether their jobs remain active.</p></div></div>
    <Notice>{error}</Notice><Notice tone="info">{success}</Notice>
    <section className="panel page-panel admin-users-panel">
      <form className="admin-user-filters" onSubmit={(event) => { event.preventDefault(); setPage(1); setAppliedSearch(search.trim()) }}>
        <label className="admin-search"><span>⌕</span><input aria-label="Search companies" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search company or location" /></label>
        <label className="admin-filter"><span>Status</span><select value={active} onChange={(event) => { setActive(event.target.value); setPage(1) }}><option value="">All states</option><option value="true">Active</option><option value="false">Suspended</option></select></label>
        <button className="button button-primary" type="submit">Search</button>
      </form>
      {loading ? <Loading label="Loading companies…" /> : companies.length ? <>
        <div className="admin-table-scroll"><table className="admin-user-table"><thead><tr><th>Company</th><th>Location</th><th>Recruiters</th><th>Status</th><th>Created</th><th>Action</th></tr></thead><tbody>
          {companies.map((company) => <tr key={company.id}><td><strong>{company.name}</strong><span>{company.website || 'No website listed'}</span></td><td>{company.location || 'Not provided'}</td><td>{company.recruiter_count}</td><td><span className={`admin-state-pill ${company.is_active ? 'is-active' : 'is-inactive'}`}>{company.is_active ? 'Active' : 'Suspended'}</span></td><td>{new Date(company.created_at).toLocaleDateString()}</td><td><button className="button button-secondary admin-action" onClick={() => toggleCompany(company)}>{company.is_active ? 'Suspend' : 'Reactivate'}</button></td></tr>)}
        </tbody></table></div>
        <div className="admin-list-footer"><span>{count} compan{count === 1 ? 'y' : 'ies'} found · page {page}</span><div><button className="button button-secondary" disabled={!hasPrevious || loading} onClick={() => setPage((current) => current - 1)}>Previous</button><button className="button button-secondary" disabled={!hasNext || loading} onClick={() => setPage((current) => current + 1)}>Next</button></div></div>
      </> : <div className="empty-panel"><span>⌕</span><strong>No companies found.</strong><p>Try changing the search or status filter.</p></div>}
    </section>
    <p className="admin-safety-note">Suspending a company is recorded in the audit trail and removes its jobs from active public listings.</p>
  </div>
}

function AdminJobsPage() {
  const [jobs, setJobs] = useState([])
  const [count, setCount] = useState(0)
  const [search, setSearch] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const [hasNext, setHasNext] = useState(false)
  const [hasPrevious, setHasPrevious] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadJobs = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const { data } = await api.get('/admin/jobs/', { params: {
        search: appliedSearch || undefined,
        status: status || undefined,
        page,
      } })
      setJobs(data.results || []); setCount(data.count || 0)
      setHasNext(Boolean(data.next)); setHasPrevious(Boolean(data.previous))
    } catch (reason) { setError(getErrorMessage(reason)) }
    finally { setLoading(false) }
  }, [appliedSearch, page, status])

  useEffect(() => { loadJobs() }, [loadJobs])

  const moderateJob = async (job) => {
    const nextStatus = {
      draft: 'archived',
      published: 'closed',
      closed: 'draft',
      archived: 'draft',
    }[job.status]
    const action = {
      draft: 'Archive',
      published: 'Close',
      closed: 'Reopen as draft',
      archived: 'Restore as draft',
    }[job.status]
    setError(''); setSuccess('')
    try {
      const { data } = await api.patch(`/admin/jobs/${job.id}/status/`, { status: nextStatus })
      setJobs((current) => current.map((item) => item.id === data.id ? data : item))
      setSuccess(`Job ${action.toLowerCase()} action completed and logged.`)
    } catch (reason) {
      setError(getErrorMessage(reason))
      loadJobs()
    }
  }

  return <div className="feature-page">
    <div className="page-heading"><div><span className="eyebrow">ADMINISTRATION</span><h1>Job management</h1><p>Review job postings and moderate their publishing status.</p></div></div>
    <Notice>{error}</Notice><Notice tone="info">{success}</Notice>
    <section className="panel page-panel admin-users-panel">
      <form className="admin-user-filters" onSubmit={(event) => { event.preventDefault(); setPage(1); setAppliedSearch(search.trim()) }}>
        <label className="admin-search"><span>⌕</span><input aria-label="Search jobs" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search job, company or location" /></label>
        <label className="admin-filter"><span>Status</span><select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1) }}><option value="">All statuses</option><option value="draft">Draft</option><option value="published">Published</option><option value="closed">Closed</option><option value="archived">Archived</option></select></label>
        <button className="button button-primary" type="submit">Search</button>
      </form>
      {loading ? <Loading label="Loading jobs…" /> : jobs.length ? <>
        <div className="admin-table-scroll"><table className="admin-user-table"><thead><tr><th>Job</th><th>Company</th><th>Location</th><th>Type</th><th>Status</th><th>Deadline</th><th>Moderation</th></tr></thead><tbody>
          {jobs.map((job) => <tr key={job.id}><td><strong>{job.title}</strong><span>Posted {new Date(job.created_at).toLocaleDateString()}</span></td><td>{job.company_name}</td><td>{job.location || 'Not provided'}</td><td>{job.employment_type.replace('_', ' ')}</td><td><span className={`admin-state-pill ${job.status === 'published' ? 'is-active' : 'is-inactive'}`}>{job.status.replace('_', ' ')}</span></td><td>{job.application_deadline ? new Date(`${job.application_deadline}T00:00:00`).toLocaleDateString() : 'No deadline'}</td><td><button className="button button-secondary admin-action" onClick={() => moderateJob(job)}>{({ draft: 'Archive', published: 'Close', closed: 'Reopen', archived: 'Restore' })[job.status]}</button></td></tr>)}
        </tbody></table></div>
        <div className="admin-list-footer"><span>{count} job{count === 1 ? '' : 's'} found · page {page}</span><div><button className="button button-secondary" disabled={!hasPrevious || loading} onClick={() => setPage((current) => current - 1)}>Previous</button><button className="button button-secondary" disabled={!hasNext || loading} onClick={() => setPage((current) => current + 1)}>Next</button></div></div>
      </> : <div className="empty-panel"><span>⌕</span><strong>No jobs found.</strong><p>Try changing the search or status filter.</p></div>}
    </section>
    <p className="admin-safety-note">Admins can close, archive, or restore postings as drafts. Publishing remains a recruiter action. Each moderation change is audited.</p>
  </div>
}

function AdminAuditEventsPage() {
  const [events, setEvents] = useState([])
  const [count, setCount] = useState(0)
  const [search, setSearch] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const [entityType, setEntityType] = useState('')
  const [page, setPage] = useState(1)
  const [hasNext, setHasNext] = useState(false)
  const [hasPrevious, setHasPrevious] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadEvents = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const { data } = await api.get('/admin/audit-events/', { params: {
        search: appliedSearch || undefined,
        entity_type: entityType || undefined,
        page,
      } })
      setEvents(data.results || []); setCount(data.count || 0)
      setHasNext(Boolean(data.next)); setHasPrevious(Boolean(data.previous))
    } catch (reason) { setError(getErrorMessage(reason)) }
    finally { setLoading(false) }
  }, [appliedSearch, entityType, page])

  useEffect(() => { loadEvents() }, [loadEvents])

  return <div className="feature-page">
    <div className="page-heading"><div><span className="eyebrow">ADMINISTRATION</span><h1>Audit events</h1><p>Read-only history of administrative changes. Sensitive resume and account data is excluded.</p></div></div>
    <Notice>{error}</Notice>
    <section className="panel page-panel admin-users-panel">
      <form className="admin-user-filters" onSubmit={(event) => { event.preventDefault(); setPage(1); setAppliedSearch(search.trim()) }}>
        <label className="admin-search"><span>⌕</span><input aria-label="Search audit events" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search administrator or record ID" /></label>
        <label className="admin-filter"><span>Record type</span><select value={entityType} onChange={(event) => { setEntityType(event.target.value); setPage(1) }}><option value="">All record types</option><option value="user">User</option><option value="company">Company</option><option value="job">Job</option></select></label>
        <button className="button button-primary" type="submit">Search</button>
      </form>
      {loading ? <Loading label="Loading audit events…" /> : events.length ? <>
        <div className="admin-table-scroll"><table className="admin-user-table"><thead><tr><th>Time</th><th>Administrator</th><th>Action</th><th>Record</th><th>Change</th></tr></thead><tbody>
          {events.map((event) => <tr key={event.id}><td>{new Date(event.created_at).toLocaleString()}</td><td>{event.actor_name || 'Former account'}</td><td>{event.action.replaceAll('_', ' ')}</td><td><span className="admin-role-pill">{event.entity_type} #{event.entity_id}</span></td><td>{formatAuditMetadata(event.metadata) || '—'}</td></tr>)}
        </tbody></table></div>
        <div className="admin-list-footer"><span>{count} event{count === 1 ? '' : 's'} found · page {page}</span><div><button className="button button-secondary" disabled={!hasPrevious || loading} onClick={() => setPage((current) => current - 1)}>Previous</button><button className="button button-secondary" disabled={!hasNext || loading} onClick={() => setPage((current) => current + 1)}>Next</button></div></div>
      </> : <div className="empty-panel"><span>◷</span><strong>No audit events found.</strong><p>Administrative changes will appear here when they occur.</p></div>}
    </section>
    <p className="admin-safety-note">Audit history is read-only. The API returns only approved status changes, not arbitrary stored metadata.</p>
  </div>
}

export default function AdminWorkspace() {
  return <AdminShell><Routes><Route index element={<AdminOverview />} /><Route path="users" element={<AdminUsersPage />} /><Route path="companies" element={<AdminCompaniesPage />} /><Route path="jobs" element={<AdminJobsPage />} /><Route path="audit-events" element={<AdminAuditEventsPage />} /><Route path="*" element={<AdminOverview />} /></Routes></AdminShell>
}
