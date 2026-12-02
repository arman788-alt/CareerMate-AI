import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, getErrorMessage } from '../../services/api.js'
import Loading from '../../components/Loading.jsx'
import Notice from '../../components/Notice.jsx'
import { useAuth } from '../auth/AuthContext.jsx'

function MetricCard({ label, value, detail, symbol, tone }) {
  return <article className={`metric-card metric-${tone}`}><div className="metric-top"><span>{label}</span><span className="metric-symbol" aria-hidden="true">{symbol}</span></div><strong className="metric-value">{value}</strong><span className="metric-detail">{detail}</span></article>
}

function StatusChart({ applications }) {
  const data = useMemo(() => {
    const groups = new Map()
    applications.forEach((application) => {
      const label = application.status.replaceAll('_', ' ')
      groups.set(label, (groups.get(label) || 0) + 1)
    })
    return [...groups.entries()].map(([status, count]) => ({ status: status.replace(/\b\w/g, (letter) => letter.toUpperCase()), count }))
  }, [applications])

  if (!data.length) return <div className="chart-empty"><span>▤</span><p>Your application activity will appear here.</p><Link to="/student" className="text-link">Explore your career workspace</Link></div>
  return <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><AreaChart data={data} margin={{ top: 14, right: 12, bottom: 4, left: -18 }}>
    <defs><linearGradient id="applicationFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#7467dc" stopOpacity={0.24} /><stop offset="100%" stopColor="#7467dc" stopOpacity={0.02} /></linearGradient></defs>
    <CartesianGrid stroke="#eeedf4" vertical={false} /><XAxis dataKey="status" tickLine={false} axisLine={false} tick={{ fill: '#88879a', fontSize: 11 }} /><YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fill: '#aaa9b7', fontSize: 11 }} /><Tooltip contentStyle={{ border: '1px solid #eeedf4', borderRadius: 14, boxShadow: '0 12px 30px #1b16401a' }} />
    <Area type="monotone" dataKey="count" name="Applications" stroke="#7668dc" strokeWidth={3} fill="url(#applicationFill)" activeDot={{ r: 5 }} />
  </AreaChart></ResponsiveContainer></div>
}

export default function StudentDashboard() {
  const { user } = useAuth()
  const [state, setState] = useState({ loading: true, profile: null, jobs: [], jobCount: 0, applications: [], profileError: '', jobsError: '', applicationsError: '' })

  useEffect(() => {
    let active = true
    Promise.allSettled([
      api.get('/candidate/profile/'),
      api.get('/jobs/'),
      api.get('/candidate/applications/'),
    ]).then(([profileResult, jobsResult, applicationsResult]) => {
      if (!active) return
      const profile = profileResult.status === 'fulfilled' ? profileResult.value.data : null
      const jobsPage = jobsResult.status === 'fulfilled' ? jobsResult.value.data : { results: [], count: 0 }
      const applicationsPage = applicationsResult.status === 'fulfilled' ? applicationsResult.value.data : { results: [] }
      setState({
        loading: false,
        profile,
        jobs: jobsPage.results || [],
        jobCount: jobsPage.count ?? jobsPage.results?.length ?? 0,
        applications: applicationsPage.results || [],
        profileError: profileResult.status === 'rejected' && profileResult.reason.response?.status !== 404 ? getErrorMessage(profileResult.reason) : '',
        jobsError: jobsResult.status === 'rejected' ? getErrorMessage(jobsResult.reason) : '',
        applicationsError: applicationsResult.status === 'rejected' ? getErrorMessage(applicationsResult.reason) : '',
      })
    })
    return () => { active = false }
  }, [])

  if (state.loading) return <Loading label="Gathering your career workspace…" />
  const { profile, jobs, jobCount, applications, profileError, jobsError, applicationsError } = state
  const profileFields = profile ? ['headline', 'summary', 'university', 'department', 'graduation_year'].filter((field) => Boolean(profile[field])).length : 0
  const completion = profile ? Math.round((profileFields / 5) * 100) : 0
  const firstName = user?.full_name?.trim().split(/\s+/)[0] || 'there'

  return <div className="dashboard-page">
    <div className="dashboard-heading"><div><span className="eyebrow"><span className="eyebrow-dot" /> YOUR CAREER, IN FOCUS</span><h1>Good to see you, {firstName}<span className="heading-period">.</span></h1><p>Every strong career starts with one thoughtful next step.</p></div><Link to="/student/profile" className="button button-primary dashboard-primary-action">Complete your profile <span>↗</span></Link></div>
    <Notice>{profileError || jobsError || applicationsError}</Notice>
    {!profile && <div className="profile-setup-banner"><div className="setup-icon">✳</div><div><strong>Your story starts with a profile.</strong><p>Add your education and skills to get more relevant career guidance.</p></div><Link to="/student/profile" className="text-link">Set up profile <span>↗</span></Link></div>}
    <section className="metrics-grid" aria-label="Career dashboard summary">
      <MetricCard label="Open opportunities" value={jobsError ? '—' : jobCount} detail={jobsError ? 'Could not load open roles' : 'Published roles to explore'} symbol="↗" tone="lilac" />
      <MetricCard label="Applications in motion" value={applicationsError ? '—' : applications.length} detail={applicationsError ? 'Could not load applications' : 'Your tracked applications'} symbol="▤" tone="mint" />
      <MetricCard label="Profile progress" value={`${completion}%`} detail={profile ? 'Keep adding your experience' : 'Create your student profile'} symbol="◉" tone="peach" />
    </section>
    <section className="dashboard-grid">
      <article className="panel activity-panel"><div className="panel-heading"><div><span className="eyebrow">YOUR MOMENTUM</span><h2>Application activity</h2></div><span className="panel-period">All time</span></div>{applicationsError ? <div className="chart-empty"><p>Application activity is temporarily unavailable.</p></div> : <StatusChart applications={applications} />}</article>
      <article className="panel next-step-panel"><span className="eyebrow">A GOOD PLACE TO BEGIN</span><div className="next-step-icon">✦</div><h2>Make space for your next step.</h2><p>Build a clear profile, explore open roles, and use your skills to shape the direction you want to take.</p><Link className="button button-dark" to="/student/jobs">Explore open roles <span>↗</span></Link><span className="next-step-decoration" aria-hidden="true">✳</span></article>
    </section>
    <section className="panel opportunities-panel"><div className="panel-heading"><div><span className="eyebrow">A PLACE TO START</span><h2>Recently posted roles</h2></div><Link to="/student/jobs" className="text-link">View all opportunities <span>↗</span></Link></div>
      {jobsError ? <div className="empty-inline"><span>⌁</span><div><strong>Open roles could not be loaded.</strong><p>Try again from the job board in a moment.</p></div></div> : jobs.length ? <div className="job-preview-list">{jobs.slice(0, 3).map((job) => <article className="job-preview" key={job.id}><div className="company-avatar">{job.company?.name?.slice(0, 1)?.toUpperCase() || 'J'}</div><div className="job-preview-main"><strong>{job.title}</strong><span>{job.company?.name || job.company_name || 'Company'} <i>·</i> {job.location || 'Location flexible'}</span></div><span className="job-type">{(job.employment_type || '').replaceAll('_', ' ')}</span><Link className="job-arrow" to={`/student/jobs/${job.id}`} aria-label={`View ${job.title}`}>↗</Link></article>)}</div> : <div className="empty-inline"><span>✳</span><div><strong>No open jobs to show yet</strong><p>When roles are published, you’ll find them here.</p></div></div>}
    </section>
    <footer className="dashboard-footer"><span>Keep going at your own pace.</span><span>CareerMate AI <i>·</i> Your next chapter starts here</span></footer>
  </div>
}
