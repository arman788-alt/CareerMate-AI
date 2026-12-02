import { useEffect, useState } from 'react'
import { Link, NavLink, Route, Routes, useNavigate, useParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { api, getErrorMessage } from '../../services/api.js'
import { useAuth } from '../auth/AuthContext.jsx'
import Loading from '../../components/Loading.jsx'
import Notice from '../../components/Notice.jsx'
import FieldError from '../../components/FieldError.jsx'
import NotificationBell from '../../components/NotificationBell.jsx'

function RField({ label, children, error }) { return <label className="form-field feature-field"><span>{label}</span>{children}<FieldError>{error}</FieldError></label> }
function RPanel({ children, className = '' }) { return <section className={`panel page-panel ${className}`}>{children}</section> }
function RHeading({ title, subtitle, action }) { return <div className="page-heading"><div><span className="eyebrow">RECRUITER WORKSPACE</span><h1>{title}</h1><p>{subtitle}</p></div>{action}</div> }

function RecruiterLayout({ children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  return <div className="workspace-shell">
    {menuOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setMenuOpen(false)} />}
    <aside className={`workspace-sidebar recruiter-sidebar ${menuOpen ? 'sidebar-open' : ''}`}><div className="sidebar-brand-row"><Link className="brand" to="/recruiter"><span className="brand-mark"><span /><span /><span /></span><span>CareerMate<span className="brand-ai"> AI</span></span></Link><button className="icon-button sidebar-close" aria-label="Close navigation" onClick={() => setMenuOpen(false)}>×</button></div><div className="sidebar-label">COMPANY WORKSPACE</div><nav className="sidebar-nav" onClick={() => setMenuOpen(false)}>
    <NavLink end to="/recruiter" className={({ isActive }) => `sidebar-link ${isActive ? 'sidebar-active' : ''}`}><span className="nav-glyph">▦</span>Overview</NavLink>
    <NavLink to="/recruiter/company" className={({ isActive }) => `sidebar-link ${isActive ? 'sidebar-active' : ''}`}><span className="nav-glyph">▣</span>Company profile</NavLink>
    <NavLink to="/recruiter/jobs" className={({ isActive }) => `sidebar-link ${isActive ? 'sidebar-active' : ''}`}><span className="nav-glyph">▤</span>Manage jobs</NavLink>
    <NavLink to="/recruiter/jobs/create" className={({ isActive }) => `sidebar-link ${isActive ? 'sidebar-active' : ''}`}><span className="nav-glyph">＋</span>Create a job</NavLink>
    <NavLink to="/recruiter/team" className={({ isActive }) => `sidebar-link ${isActive ? 'sidebar-active' : ''}`}><span className="nav-glyph">◉</span>Team</NavLink>
  </nav><div className="sidebar-bottom"><button className="sidebar-link" onClick={async () => { await logout(); navigate('/') }}><span className="nav-glyph">↪</span>Sign out</button></div></aside>
    <div className="workspace-main"><header className="workspace-header"><button className="icon-button mobile-menu" aria-label="Open navigation" onClick={() => setMenuOpen(true)}>☰</button><div className="header-greeting"><span>CAREERMATE AI <span className="header-divider">/</span> RECRUITER</span><strong>Build a team that moves things forward.</strong></div><div className="header-actions"><NotificationBell /><div className="user-avatar">{user?.full_name?.[0]?.toUpperCase() || 'R'}</div><div className="header-user"><strong>{user?.full_name}</strong><span>Recruiter</span></div></div></header><main className="workspace-content"><div className="feature-page">{children}</div></main></div>
  </div>
}

function RecruiterOverview() {
  const [jobs, setJobs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => { api.get('/recruiter/jobs/').then(({ data }) => setJobs(data.results || data)).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false)) }, [])
  if (loading) return <Loading label="Loading your recruiter workspace…" />
  const published = jobs.filter((job) => job.status === 'published').length
  return <><RHeading title="Recruiter overview" subtitle="A clear view of the roles you are building your team around." action={<Link to="/recruiter/jobs/create" className="button button-primary">Create a job <span>＋</span></Link>} /><Notice>{error}</Notice>
    <section className="metrics-grid"><article className="metric-card metric-lilac"><div className="metric-top">Your job postings <span className="metric-symbol">▤</span></div><strong className="metric-value">{jobs.length}</strong><span className="metric-detail">Roles across your companies</span></article><article className="metric-card metric-mint"><div className="metric-top">Published roles <span className="metric-symbol">↗</span></div><strong className="metric-value">{published}</strong><span className="metric-detail">Currently open to applications</span></article><article className="metric-card metric-peach"><div className="metric-top">Draft roles <span className="metric-symbol">◷</span></div><strong className="metric-value">{jobs.filter((job) => job.status === 'draft').length}</strong><span className="metric-detail">Ready for your next review</span></article></section>
    <RPanel><div className="form-section-title"><div><h2>Recent job postings</h2><p>Manage roles attached to your recruiter account.</p></div><Link to="/recruiter/jobs" className="text-link">View all ↗</Link></div>{jobs.length ? <div className="jobs-list">{jobs.slice(0, 5).map((job) => <RecruiterJobRow key={job.id} job={job} />)}</div> : <div className="empty-panel"><span>▤</span><strong>Your first role can start here.</strong><p>Create a job posting to begin reaching candidates.</p><Link className="button button-primary" to="/recruiter/jobs/create">Create a job <span>＋</span></Link></div>}</RPanel>
  </>
}

function CompanyPage() {
  const [company, setCompany] = useState(null)
  const [companies, setCompanies] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const { register, handleSubmit, reset, formState: { errors } } = useForm()
  const load = () => api.get('/companies/').then(({ data }) => { const rows = data.results || data; setCompanies(rows); const item = rows[0] || null; setCompany(item); reset(item || { name: '', description: '', website: '', location: '' }) }).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])
  const save = async (data) => { setSaving(true); setError(''); setSuccess(''); try { const response = company ? await api.patch(`/companies/${company.id}/`, data) : await api.post('/companies/', data); setCompany(response.data); setSuccess('Company profile saved.') } catch (reason) { setError(getErrorMessage(reason)) } finally { setSaving(false) } }
  if (loading) return <Loading label="Loading company profile…" />
  return <><RHeading title="Company profile" subtitle="Introduce your organization to the people who may join it." /><Notice>{error}</Notice><Notice tone="info">{success}</Notice><RPanel><form className="feature-form" onSubmit={handleSubmit(save)}>
    <div className="form-section-title"><div><h2>Company information</h2><p>Keep these details current so candidates know what to expect.</p></div></div>
    <RField label="Company name" error={errors.name?.message}><input {...register('name', { required: 'Enter a company name.', maxLength: 180 })} /></RField><RField label="Description"><textarea rows="5" {...register('description', { maxLength: { value: 3000, message: 'Keep this under 3,000 characters.' } })} placeholder="What does your organization do?" /></RField>
    <div className="form-grid-two"><RField label="Website" error={errors.website?.message}><input type="url" placeholder="https://example.com" {...register('website', { pattern: { value: /^$|^https?:\/\/.+/, message: 'Enter a full URL starting with http or https.' } })} /></RField><RField label="Location"><input {...register('location', { maxLength: 160 })} placeholder="City, country" /></RField></div>
    <div className="form-actions"><button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : 'Save company profile'} <span>↗</span></button></div>
  </form></RPanel></>
}

const jobDefaults = { title: '', description: '', required_skills: '', preferred_skills: '', education_requirements: '', experience_requirements: '', minimum_experience_years: '', employment_type: 'full_time', experience_level: 'entry_level', work_mode: 'onsite', location: '', salary_min: '', salary_max: '', salary_currency: 'BDT', application_deadline: '' }
function CreateJobPage() {
  const navigate = useNavigate()
  const { jobId } = useParams()
  const [companies, setCompanies] = useState([])
  const [editing, setEditing] = useState(false)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const { register, handleSubmit, reset, formState: { errors } } = useForm({ defaultValues: jobDefaults })
  useEffect(() => {
    const requests = [api.get('/companies/')]
    if (jobId) requests.push(api.get(`/recruiter/jobs/${jobId}/`))
    Promise.all(requests).then(([companyResponse, jobResponse]) => {
      setCompanies(companyResponse.data.results || companyResponse.data)
      if (jobResponse) {
        const job = jobResponse.data
        setEditing(true)
        reset({ ...jobDefaults, ...job, required_skills: job.required_skills?.join(', ') || '', preferred_skills: job.preferred_skills?.join(', ') || '', application_deadline: job.application_deadline || '' })
      }
    }).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false))
  }, [jobId, reset])
  const submit = async (values) => { if (!companies.length) { setError('Create a company profile before posting a job.'); return } setSaving(true); setError(''); const list = (value) => value.split(',').map((item) => item.trim()).filter(Boolean); const payload = { ...values, required_skills: list(values.required_skills), preferred_skills: list(values.preferred_skills), minimum_experience_years: values.minimum_experience_years === '' ? null : Number(values.minimum_experience_years), salary_min: values.salary_min === '' ? null : Number(values.salary_min), salary_max: values.salary_max === '' ? null : Number(values.salary_max), application_deadline: values.application_deadline || null }; try { const { data } = editing ? await api.patch(`/recruiter/jobs/${jobId}/`, payload) : await api.post(`/companies/${companies[0].id}/jobs/`, payload); navigate('/recruiter/jobs', { state: { notice: editing ? 'Job details saved.' : 'Draft created. Publish it when it is ready.' } }) } catch (reason) { setError(getErrorMessage(reason)) } finally { setSaving(false) } }
  if (loading) return <Loading label="Preparing your job form…" />
  return <><RHeading title={editing ? 'Edit job posting' : 'Create a job'} subtitle="Describe the role clearly so candidates can decide if it fits." /><Notice>{error}</Notice>{!companies.length && <Notice tone="info">Start by creating a company profile. Your job posting will be connected to that company.</Notice>}
    <RPanel><form className="feature-form" onSubmit={handleSubmit(submit)} noValidate><div className="form-grid-two"><RField label="Job title" error={errors.title?.message}><input {...register('title', { required: 'Enter a job title.', maxLength: 180 })} placeholder="e.g. Junior software engineer" /></RField><RField label="Location"><input {...register('location')} placeholder="Dhaka / Remote" /></RField></div>
      <RField label="Job description" error={errors.description?.message}><textarea rows="7" {...register('description', { required: 'Describe the role.', maxLength: 8000 })} placeholder="Responsibilities, team context, and what success looks like…" /></RField>
      <div className="form-grid-two"><RField label="Required skills" error={errors.required_skills?.message}><input {...register('required_skills', { required: 'List at least one required skill.' })} placeholder="Python, Django, SQL" /><small className="form-hint">Separate skills with commas. At least one is required to publish.</small></RField><RField label="Preferred skills"><input {...register('preferred_skills')} placeholder="Docker, AWS" /></RField></div>
      <div className="form-grid-two"><RField label="Employment type"><select {...register('employment_type')}><option value="full_time">Full time</option><option value="part_time">Part time</option><option value="contract">Contract</option><option value="internship">Internship</option></select></RField><RField label="Experience level"><select {...register('experience_level')}><option value="entry_level">Entry level</option><option value="junior">Junior</option><option value="mid_level">Mid level</option><option value="senior">Senior</option><option value="executive">Executive</option></select></RField><RField label="Work mode"><select {...register('work_mode')}><option value="onsite">On site</option><option value="hybrid">Hybrid</option><option value="remote">Remote</option></select></RField><RField label="Minimum experience (years)"><input type="number" min="0" max="60" {...register('minimum_experience_years')} /></RField></div>
      <div className="form-section-title form-section-spaced"><div><h2>Compensation & requirements</h2><p>Share a range where you can. Clear expectations help everyone.</p></div></div>
      <div className="form-grid-two"><RField label="Education requirements"><textarea rows="3" {...register('education_requirements')} /></RField><RField label="Experience requirements"><textarea rows="3" {...register('experience_requirements')} /></RField><RField label="Salary minimum"><input type="number" min="0" step="0.01" {...register('salary_min')} /></RField><RField label="Salary maximum"><input type="number" min="0" step="0.01" {...register('salary_max')} /></RField><RField label="Salary currency"><input maxLength="3" {...register('salary_currency')} /></RField><RField label="Application deadline"><input type="date" {...register('application_deadline')} /></RField></div>
      <div className="form-actions"><button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : editing ? 'Save job changes' : 'Create job draft'} <span>↗</span></button></div>
    </form></RPanel></>
}

function RecruiterJobRow({ job, onChanged }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const run = async (action) => { setBusy(true); setError(''); try { if (action === 'archive') await api.delete(`/recruiter/jobs/${job.id}/`); else await api.post(`/recruiter/jobs/${job.id}/${action}/`); onChanged?.() } catch (reason) { setError(getErrorMessage(reason)) } finally { setBusy(false) } }
  return <div className="recruiter-job-entry"><article className="job-row"><div className="company-avatar">{job.title?.[0]?.toUpperCase() || 'J'}</div><div className="job-row-main"><strong>{job.title}</strong><span>{job.company?.name} <i>·</i> {job.location || 'Location flexible'}</span><div className="job-tags"><span className={`status-pill status-${job.status}`}>{job.status}</span><span>{job.employment_type?.replaceAll('_', ' ')}</span></div></div><div className="recruiter-job-actions"><Link className="text-link" to={`/recruiter/jobs/${job.id}/applicants`}>Applicants ↗</Link>{job.status !== 'archived' && <Link className="text-button" to={`/recruiter/jobs/${job.id}/edit`}>Edit</Link>}{job.status === 'draft' && <button className="text-button" disabled={busy} onClick={() => run('publish')}>Publish</button>}{job.status === 'published' && <button className="text-button" disabled={busy} onClick={() => run('close')}>Close</button>}<button className="text-button text-danger" disabled={busy} onClick={() => run('archive')}>Archive</button></div></article>{error && <Notice>{error}</Notice>}</div>
}

function ManageJobsPage() {
  const [jobs, setJobs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const load = () => { setLoading(true); api.get('/recruiter/jobs/').then(({ data }) => setJobs(data.results || data)).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false)) }
  useEffect(() => { load() }, [])
  return <><RHeading title="Manage jobs" subtitle="Keep your roles up to date, and review the candidates who are interested." action={<Link to="/recruiter/jobs/create" className="button button-primary">Create a job <span>＋</span></Link>} /><Notice>{error}</Notice><RPanel>{loading ? <Loading label="Loading job postings…" /> : jobs.length ? <div className="jobs-list">{jobs.map((job) => <RecruiterJobRow key={job.id} job={job} onChanged={load} />)}</div> : <div className="empty-panel"><span>▤</span><strong>No job postings yet.</strong><p>Build your first role and publish it when it’s ready.</p><Link className="button button-primary" to="/recruiter/jobs/create">Create a job <span>＋</span></Link></div>}</RPanel></>
}

function ApplicantsPage() {
  const { jobId } = useParams()
  const [applications, setApplications] = useState([])
  const [job, setJob] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const load = () => Promise.all([api.get(`/recruiter/jobs/${jobId}/applications/`), api.get(`/recruiter/jobs/${jobId}/`)]).then(([appsResponse, jobResponse]) => { setApplications(appsResponse.data.results || appsResponse.data); setJob(jobResponse.data) }).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false))
  useEffect(() => { load() }, [jobId])
  const updateStatus = async (id, status) => { setError(''); try { const { data } = await api.patch(`/recruiter/applications/${id}/status/`, { status }); setApplications((current) => current.map((item) => item.id === id ? data : item)) } catch (reason) { setError(getErrorMessage(reason)) } }
  if (loading) return <Loading label="Loading candidate applications…" />
  const transitions = { submitted: ['under_review', 'shortlisted', 'rejected'], under_review: ['shortlisted', 'rejected', 'hired'], shortlisted: ['under_review', 'rejected', 'hired'] }
  return <><RHeading title="Applicants" subtitle={job ? `Candidates who applied for ${job.title}.` : 'Applications for this role.'} action={<Link to="/recruiter/jobs" className="text-link">← Manage jobs</Link>} /><Notice>{error}</Notice><RPanel>{applications.length ? <div className="applications-list">{applications.map((application) => <article className="recruiter-applicant" key={application.id}><div className="user-avatar">{application.candidate?.full_name?.[0]?.toUpperCase() || 'C'}</div><div className="application-main"><strong>{application.candidate?.full_name}</strong><span>{application.candidate?.university || 'Education not provided'} <i>·</i> {application.candidate?.department || 'Student'}</span><div className="candidate-skills">{application.candidate?.skills?.slice(0, 5).map((skill) => <span key={skill.name}>{skill.name}</span>)}</div></div><span className={`status-pill status-${application.status}`}>{application.status?.replaceAll('_', ' ')}</span>{transitions[application.status]?.length > 0 && <label className="sr-label">Update application status<select aria-label={`Status for ${application.candidate?.full_name}`} value={application.status} onChange={(event) => updateStatus(application.id, event.target.value)}><option value={application.status}>{application.status?.replaceAll('_', ' ')}</option>{transitions[application.status].map((status) => <option value={status} key={status}>{status.replaceAll('_', ' ')}</option>)}</select></label>}</article>)}</div> : <div className="empty-panel"><span>◉</span><strong>No applications for this role yet.</strong><p>New candidate submissions will appear here.</p></div>}</RPanel></>
}

function TeamPage() {
  const [company, setCompany] = useState(null)
  const [members, setMembers] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteRole, setInviteRole] = useState('recruiter')

  const load = async () => {
    setLoading(true); setError('')
    try {
      const { data } = await api.get('/companies/')
      const rows = data.results || data
      const first = rows[0] || null
      setCompany(first)
      if (first) {
        const response = await api.get(`/companies/${first.id}/members/`)
        setMembers(response.data.results || response.data)
      }
    } catch (reason) { setError(getErrorMessage(reason)) }
    finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])

  const addMember = async (event) => {
    event.preventDefault()
    if (!company) return
    setSaving(true); setError(''); setSuccess('')
    try {
      const { data } = await api.post(`/companies/${company.id}/members/`, { email: inviteEmail.trim(), role: inviteRole })
      setMembers((current) => [...current, data])
      setInviteEmail('')
      setSuccess('Recruiter added to the company team.')
    } catch (reason) { setError(getErrorMessage(reason)) }
    finally { setSaving(false) }
  }

  const updateMember = async (member, changes) => {
    setError(''); setSuccess('')
    try {
      const { data } = await api.patch(`/companies/${company.id}/members/${member.id}/`, changes)
      setMembers((current) => current.map((item) => item.id === data.id ? data : item))
      setSuccess('Team member updated.')
    } catch (reason) { setError(getErrorMessage(reason)); load() }
  }

  const removeMember = async (member) => {
    setError(''); setSuccess('')
    try {
      await api.delete(`/companies/${company.id}/members/${member.id}/`)
      setMembers((current) => current.filter((item) => item.id !== member.id))
      setSuccess('Team member removed.')
    } catch (reason) { setError(getErrorMessage(reason)) }
  }

  if (loading) return <Loading label="Loading your company team…" />
  return <><RHeading title="Company team" subtitle="Manage which recruiters can work with your company." action={<Link to="/recruiter/company" className="text-link">Company profile ↗</Link>} /><Notice>{error}</Notice><Notice tone="info">{success}</Notice>
    {!company ? <RPanel><div className="empty-panel"><span>◉</span><strong>Create a company profile first.</strong><p>Team members belong to a company, so start by saving your company profile.</p><Link className="button button-primary" to="/recruiter/company">Go to company profile</Link></div></RPanel> : <>
      <RPanel><div className="form-section-title"><div><h2>Add a recruiter</h2><p>Only an active owner can change the team. The recruiter must already have an account.</p></div></div>
        <form className="feature-form" onSubmit={addMember}>
          <div className="form-grid-two"><RField label="Recruiter email"><input type="email" value={inviteEmail} onChange={(event) => setInviteEmail(event.target.value)} required placeholder="recruiter@example.com" /></RField><RField label="Role"><select value={inviteRole} onChange={(event) => setInviteRole(event.target.value)}><option value="recruiter">Recruiter</option><option value="viewer">Viewer</option></select></RField></div>
          <div className="form-actions"><button className="button button-primary" disabled={saving}>{saving ? 'Adding…' : 'Add to team'} <span>＋</span></button></div>
        </form>
      </RPanel>
      <RPanel><div className="form-section-title"><div><h2>Team members</h2><p>{members.length} {members.length === 1 ? 'person' : 'people'} can access this company.</p></div></div>
        {members.length ? <div className="applications-list">{members.map((member) => <article className="recruiter-applicant" key={member.id}>
          <div className="user-avatar">{member.full_name?.[0]?.toUpperCase() || 'R'}</div>
          <div className="application-main"><strong>{member.full_name}{member.is_active ? '' : ' (inactive)'}</strong><span>{member.email}</span></div>
          <label className="sr-label">Role for {member.full_name}<select aria-label={`Role for ${member.full_name}`} value={member.role} onChange={(event) => updateMember(member, { role: event.target.value })}><option value="owner">Owner</option><option value="recruiter">Recruiter</option><option value="viewer">Viewer</option></select></label>
          <button className="text-button" onClick={() => updateMember(member, { is_active: !member.is_active })}>{member.is_active ? 'Deactivate' : 'Reactivate'}</button>
          <button className="text-button text-danger" onClick={() => removeMember(member)}>Remove</button>
        </article>)}</div> : <div className="empty-panel"><span>◉</span><strong>No team members yet.</strong><p>Add an existing recruiter account using the form above.</p></div>}
      </RPanel>
    </>}
  </>
}

export default function RecruiterWorkspace() {
  return <RecruiterLayout><Routes><Route index element={<RecruiterOverview />} /><Route path="company" element={<CompanyPage />} /><Route path="jobs" element={<ManageJobsPage />} /><Route path="jobs/create" element={<CreateJobPage />} /><Route path="jobs/:jobId/edit" element={<CreateJobPage />} /><Route path="jobs/:jobId/applicants" element={<ApplicantsPage />} /><Route path="team" element={<TeamPage />} /><Route path="*" element={<RecruiterOverview />} /></Routes></RecruiterLayout>
}
