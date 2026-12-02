import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { api, getErrorMessage } from '../../services/api.js'
import { useAuth } from '../auth/AuthContext.jsx'
import Notice from '../../components/Notice.jsx'
import Loading from '../../components/Loading.jsx'
import FieldError from '../../components/FieldError.jsx'

function PageHeading({ eyebrow, title, subtitle, action }) {
  return <div className="page-heading"><div><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{subtitle}</p></div>{action}</div>
}

function Panel({ children, className = '' }) { return <section className={`panel page-panel ${className}`}>{children}</section> }

function profileFormValues(data = {}) {
  return {
    ...data,
    university_name: data.university || '',
    department_name: data.department || '',
    cgpa: data.cgpa ?? '',
    graduation_year: data.graduation_year ?? '',
    career_interests: data.career_interests?.join(', ') || '',
  }
}

function ProfilePage() {
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [saving, setSaving] = useState(false)
  const [editing, setEditing] = useState(false)
  const { register, handleSubmit, reset, formState: { errors } } = useForm()

  useEffect(() => {
    api.get('/candidate/profile/').then(({ data }) => { setProfile(data); reset(profileFormValues(data)) })
      .catch((reason) => {
        if (reason.response?.status === 404) setEditing(true)
        else setError(getErrorMessage(reason))
      })
      .finally(() => setLoading(false))
  }, [reset])

  const save = async (values) => {
    setSaving(true); setError(''); setSuccess('')
    const payload = {
      ...values,
      cgpa: values.cgpa === '' || values.cgpa == null ? null : Number(values.cgpa),
      graduation_year: values.graduation_year === '' || values.graduation_year == null ? null : Number(values.graduation_year),
      career_interests: values.career_interests.split(',').map((item) => item.trim()).filter(Boolean),
    }
    try {
      const { data } = profile ? await api.patch('/candidate/profile/', payload) : await api.post('/candidate/profile/', payload)
      setProfile(data); reset(profileFormValues(data)); setEditing(false); setSuccess('Your profile has been saved.')
    } catch (reason) { setError(getErrorMessage(reason)) }
    finally { setSaving(false) }
  }

  if (loading) return <Loading label="Loading your profile…" />
  return <div className="feature-page">
    <PageHeading
      eyebrow="YOUR STORY, IN ONE PLACE"
      title="My profile"
      subtitle="Review and manage the details that shape your career guidance."
      action={profile && !editing ? <button className="button button-primary" onClick={() => { reset(profileFormValues(profile)); setEditing(true) }}>Edit profile <span>↗</span></button> : null}
    />
    <Notice>{error}</Notice><Notice tone="info">{success}</Notice>

    {profile && !editing ? <ProfileSummary profile={profile} /> : <Panel>
      <form className="feature-form" onSubmit={handleSubmit(save)} noValidate>
        <div className="form-section-title"><div><h2>{profile ? 'Edit your details' : 'Create your profile'}</h2><p>Only you can view and update this student profile.</p></div></div>
        <div className="form-grid-two">
          <Field label="Full name" error={errors.full_name?.message}><input autoComplete="name" {...register('full_name', { required: 'Enter your name.', maxLength: { value: 120, message: 'Keep this under 120 characters.' } })} /></Field>
          <Field label="Phone number" error={errors.phone_number?.message}><input type="tel" autoComplete="tel" placeholder="+880 1XXXXXXXXX" {...register('phone_number', { pattern: { value: /^$|^\+?[0-9\s().-]{7,30}$/, message: 'Enter a valid phone number.' } })} /></Field>
          <Field label="Location" error={errors.location?.message}><input autoComplete="address-level2" placeholder="City, country" {...register('location', { maxLength: { value: 120, message: 'Keep this under 120 characters.' } })} /></Field>
          <Field label="Professional headline" error={errors.headline?.message}><input placeholder="e.g. Computer science student" {...register('headline', { maxLength: { value: 160, message: 'Keep this under 160 characters.' } })} /></Field>
        </div>
        <Field label="About you" error={errors.summary?.message}><textarea rows="4" placeholder="A short introduction to your interests and experience" {...register('summary', { maxLength: { value: 2000, message: 'Keep this under 2,000 characters.' } })} /></Field>
        <div className="form-section-title form-section-spaced"><div><h2>Education & direction</h2><p>Your current university and academic summary.</p></div></div>
        <div className="form-grid-two">
          <Field label="University" error={errors.university_name?.message}><input {...register('university_name', { required: 'Enter your university.' })} /></Field>
          <Field label="Department" error={errors.department_name?.message}><input {...register('department_name', { required: 'Enter your department.' })} /></Field>
          <Field label="CGPA (out of 10)" error={errors.cgpa?.message}><input type="number" min="0" max="10" step="0.01" {...register('cgpa', { min: { value: 0, message: 'CGPA cannot be below 0.' }, max: { value: 10, message: 'CGPA cannot be above 10.' } })} /></Field>
          <Field label="Graduation year" error={errors.graduation_year?.message}><input type="number" min="1900" max="2100" {...register('graduation_year', { min: { value: 1900, message: 'Enter a valid year.' }, max: { value: 2100, message: 'Enter a valid year.' } })} /></Field>
        </div>
        <Field label="Career interests" hint="Separate interests with commas." error={errors.career_interests?.message}><input {...register('career_interests', { maxLength: { value: 2000, message: 'Please shorten this list.' } })} placeholder="Product design, software engineering" /></Field>
        <div className="form-actions">{profile && <button type="button" className="button button-secondary" onClick={() => { reset(profileFormValues(profile)); setEditing(false) }}>Cancel</button>}<button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : profile ? 'Save changes' : 'Create profile'} <span>↗</span></button></div>
      </form>
    </Panel>}

    {profile && <>
      <SkillsSection skills={profile.skills || []} onChanged={(skills) => setProfile((current) => ({ ...current, skills }))} />
      <EducationSection />
      <ExperienceSection />
      <ProjectsSection />
      <ResumeManager />
    </>}
  </div>
}

function ProfileSummary({ profile }) {
  const details = [
    ['Full name', profile.full_name], ['Phone', profile.phone_number], ['Location', profile.location],
    ['University', profile.university], ['Department', profile.department], ['CGPA', profile.cgpa],
    ['Graduation year', profile.graduation_year], ['Headline', profile.headline],
  ]
  return <Panel>
    <div className="form-section-title"><div><h2>Personal profile</h2><p>{profile.summary || 'Add a short introduction about yourself.'}</p></div></div>
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {details.map(([label, value]) => <div className="rounded-xl border border-slate-100 bg-slate-50 p-4" key={label}><span className="text-xs text-slate-500">{label}</span><p className="mt-1 text-sm font-semibold text-slate-800">{value || 'Not provided'}</p></div>)}
    </div>
    <div className="mt-5"><p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Career interests</p><div className="job-tags">{profile.career_interests?.length ? profile.career_interests.map((interest) => <span key={interest}>{interest}</span>) : <span>No interests added yet</span>}</div></div>
    <div className="mt-5"><p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Skills</p><div className="job-tags">{profile.skills?.length ? profile.skills.map((item) => <span key={item.id}>{item.skill} · {item.proficiency}</span>) : <span>No skills added yet</span>}</div><Link className="text-link mt-3 inline-block" to="/student/skills">Manage skills ↗</Link></div>
  </Panel>
}

function SkillsSection({ skills, onChanged }) {
  const [items, setItems] = useState(skills)
  const [editingId, setEditingId] = useState(null)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [catalogue, setCatalogue] = useState([])
  const { register, handleSubmit, reset, formState: { errors } } = useForm({ defaultValues: { skill_name: '', proficiency: 'beginner' } })
  useEffect(() => { setItems(skills) }, [skills])
  useEffect(() => {
    api.get('/skills/', { params: { page_size: 100 } })
      .then(({ data }) => setCatalogue(data.results || data))
      .catch(() => setCatalogue([]))
  }, [])
  const save = async (values) => {
    setSaving(true); setError('')
    try {
      if (editingId) await api.patch(`/candidate/skills/${editingId}/`, { proficiency: values.proficiency })
      else await api.post('/candidate/skills/', values)
      const { data } = await api.get('/candidate/skills/')
      const nextItems = data.results || data
      setItems(nextItems); onChanged(nextItems); setEditingId(null); reset({ skill_name: '', proficiency: 'beginner' })
    } catch (reason) { setError(getErrorMessage(reason)) }
    finally { setSaving(false) }
  }
  const remove = async (id) => {
    setError('')
    try {
      await api.delete(`/candidate/skills/${id}/`)
      const nextItems = items.filter((item) => item.id !== id)
      setItems(nextItems); onChanged(nextItems)
    } catch (reason) { setError(getErrorMessage(reason)) }
  }
  return <Panel>
    <div className="form-section-title"><div><h2>Skills & proficiency</h2><p>Add skills or update how confident you feel using them.</p></div></div>
    <Notice>{error}</Notice>
    <form className="feature-form" onSubmit={handleSubmit(save)}>
      <div className="form-grid-two">
        {!editingId && <Field label="Skill name" error={errors.skill_name?.message}><input list="skill-catalogue-options" {...register('skill_name', { required: 'Enter a skill name.', maxLength: { value: 80, message: 'Keep this under 80 characters.' } })} placeholder="e.g. Python" /><datalist id="skill-catalogue-options">{catalogue.map((skill) => <option key={skill.id} value={skill.name} />)}</datalist></Field>}
        <Field label="Proficiency"><select {...register('proficiency', { required: true })}><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option><option value="expert">Expert</option></select></Field>
      </div>
      <div className="flex flex-wrap gap-2"><button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : editingId ? 'Update proficiency' : 'Add skill'}</button>{editingId && <button type="button" className="button button-secondary" onClick={() => { setEditingId(null); reset({ skill_name: '', proficiency: 'beginner' }) }}>Cancel</button>}</div>
    </form>
    {items.length ? <div className="skill-list mt-5">{items.map((item) => <div className="skill-row" key={item.id}><span className="skill-bullet">✳</span><div className="skill-main"><strong>{item.skill}</strong><span>{item.proficiency}</span></div><button type="button" className="text-button" onClick={() => { setEditingId(item.id); reset({ skill_name: item.skill, proficiency: item.proficiency }) }}>Edit</button><button type="button" className="icon-button remove-button" onClick={() => remove(item.id)} aria-label={`Remove ${item.skill}`}>×</button></div>)}</div> : <div className="empty-panel"><strong>Add your first skill</strong><p>Include skills from classes, projects, and work.</p></div>}
  </Panel>
}

function EducationSection() {
  const endpoint = '/candidate/education/'
  const blank = { university_name: '', department_name: '', qualification: '', field_of_study: '', start_year: '', graduation_year: '', cgpa: '', is_current: false, description: '' }
  const [items, setItems] = useState([]); const [loading, setLoading] = useState(true); const [saving, setSaving] = useState(false); const [editingId, setEditingId] = useState(null); const [error, setError] = useState('')
  const { register, handleSubmit, reset, formState: { errors } } = useForm({ defaultValues: blank })
  const load = () => api.get(endpoint).then(({ data }) => setItems(data.results || data)).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])
  const save = async (values) => {
    setSaving(true); setError('')
    const payload = { ...values, start_year: Number(values.start_year), graduation_year: values.graduation_year ? Number(values.graduation_year) : null, cgpa: values.cgpa ? Number(values.cgpa) : null }
    try { if (editingId) await api.patch(`${endpoint}${editingId}/`, payload); else await api.post(endpoint, payload); reset(blank); setEditingId(null); await load() }
    catch (reason) { setError(getErrorMessage(reason)) } finally { setSaving(false) }
  }
  const edit = (item) => { setEditingId(item.id); reset({ ...item, university_name: item.university, department_name: item.department || '', graduation_year: item.graduation_year ?? '', cgpa: item.cgpa ?? '' }); document.getElementById('education-editor')?.scrollIntoView({ behavior: 'smooth', block: 'center' }) }
  const remove = async (id) => { setError(''); try { await api.delete(`${endpoint}${id}/`); await load() } catch (reason) { setError(getErrorMessage(reason)) } }
  return <Panel><div className="form-section-title"><div><h2>Education history</h2><p>Manage degrees, institutions, and academic results.</p></div></div><Notice>{error}</Notice>
    {loading ? <Loading label="Loading education…" /> : items.length ? <div className="skill-list">{items.map((item) => <article className="application-row" key={item.id}><div className="application-main"><strong>{item.qualification} · {item.field_of_study}</strong><span>{item.university}{item.department ? ` · ${item.department}` : ''} · {item.start_year}–{item.graduation_year || 'Present'}{item.cgpa ? ` · CGPA ${item.cgpa}` : ''}</span></div><button type="button" className="text-button" onClick={() => edit(item)}>Edit</button><button type="button" className="text-button text-danger" onClick={() => remove(item.id)}>Delete</button></article>)}</div> : <p className="form-hint">No education history added yet.</p>}
    <form id="education-editor" className="feature-form mt-5 border-t border-slate-100 pt-5" onSubmit={handleSubmit(save)}>
      <h3 className="text-sm font-semibold text-slate-800">{editingId ? 'Edit education' : 'Add education'}</h3>
      <div className="form-grid-two"><Field label="University" error={errors.university_name?.message}><input {...register('university_name', { required: 'Enter the university.' })} /></Field><Field label="Department"><input {...register('department_name')} /></Field><Field label="Qualification" error={errors.qualification?.message}><input {...register('qualification', { required: 'Enter your qualification.' })} /></Field><Field label="Field of study" error={errors.field_of_study?.message}><input {...register('field_of_study', { required: 'Enter your field of study.' })} /></Field><Field label="Start year" error={errors.start_year?.message}><input type="number" {...register('start_year', { required: 'Enter the start year.', valueAsNumber: true, min: 1900, max: 2100 })} /></Field><Field label="Graduation year"><input type="number" {...register('graduation_year')} /></Field><Field label="CGPA (out of 10)"><input type="number" min="0" max="10" step="0.01" {...register('cgpa')} /></Field></div>
      <Field label="Notes"><textarea rows="2" {...register('description')} /></Field><label className="flex items-center gap-2 text-sm text-slate-600"><input type="checkbox" {...register('is_current')} /> Currently studying here</label>
      <div className="flex flex-wrap gap-2"><button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : editingId ? 'Save education' : 'Add education'}</button>{editingId && <button type="button" className="button button-secondary" onClick={() => { setEditingId(null); reset(blank) }}>Cancel</button>}</div>
    </form>
  </Panel>
}

function ExperienceSection() {
  const endpoint = '/candidate/experience/'
  const blank = { company_name: '', job_title: '', description: '', start_date: '', end_date: '', is_current: false }
  const [items, setItems] = useState([]); const [loading, setLoading] = useState(true); const [saving, setSaving] = useState(false); const [editingId, setEditingId] = useState(null); const [error, setError] = useState('')
  const { register, handleSubmit, reset, watch, formState: { errors } } = useForm({ defaultValues: blank })
  const isCurrent = watch('is_current')
  const load = () => api.get(endpoint).then(({ data }) => setItems(data.results || data)).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])
  const save = async (values) => { setSaving(true); setError(''); const payload = { ...values, end_date: values.is_current ? null : values.end_date || null }; try { if (editingId) await api.patch(`${endpoint}${editingId}/`, payload); else await api.post(endpoint, payload); reset(blank); setEditingId(null); await load() } catch (reason) { setError(getErrorMessage(reason)) } finally { setSaving(false) } }
  const edit = (item) => { setEditingId(item.id); reset({ ...item, end_date: item.end_date || '' }); document.getElementById('experience-editor')?.scrollIntoView({ behavior: 'smooth', block: 'center' }) }
  const remove = async (id) => { setError(''); try { await api.delete(`${endpoint}${id}/`); await load() } catch (reason) { setError(getErrorMessage(reason)) } }
  return <Panel><div className="form-section-title"><div><h2>Work experience</h2><p>Record internships, part-time roles, and other work.</p></div></div><Notice>{error}</Notice>
    {loading ? <Loading label="Loading experience…" /> : items.length ? <div className="skill-list">{items.map((item) => <article className="application-row" key={item.id}><div className="application-main"><strong>{item.job_title} · {item.company_name}</strong><span>{item.start_date} – {item.is_current ? 'Present' : item.end_date || 'Date not set'}</span></div><button type="button" className="text-button" onClick={() => edit(item)}>Edit</button><button type="button" className="text-button text-danger" onClick={() => remove(item.id)}>Delete</button></article>)}</div> : <p className="form-hint">No work experience added yet.</p>}
    <form id="experience-editor" className="feature-form mt-5 border-t border-slate-100 pt-5" onSubmit={handleSubmit(save)}><h3 className="text-sm font-semibold text-slate-800">{editingId ? 'Edit experience' : 'Add experience'}</h3>
      <div className="form-grid-two"><Field label="Job title" error={errors.job_title?.message}><input {...register('job_title', { required: 'Enter a job title.' })} /></Field><Field label="Company" error={errors.company_name?.message}><input {...register('company_name', { required: 'Enter a company name.' })} /></Field><Field label="Start date" error={errors.start_date?.message}><input type="date" {...register('start_date', { required: 'Enter a start date.' })} /></Field><Field label="End date"><input type="date" disabled={isCurrent} {...register('end_date')} /></Field></div>
      <label className="flex items-center gap-2 text-sm text-slate-600"><input type="checkbox" {...register('is_current')} /> I currently work here</label><Field label="Description"><textarea rows="3" {...register('description')} /></Field>
      <div className="flex flex-wrap gap-2"><button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : editingId ? 'Save experience' : 'Add experience'}</button>{editingId && <button type="button" className="button button-secondary" onClick={() => { setEditingId(null); reset(blank) }}>Cancel</button>}</div>
    </form>
  </Panel>
}

function ProjectsSection() {
  const endpoint = '/candidate/projects/'
  const blank = { title: '', description: '', project_url: '', repository_url: '', skill_names: '' }
  const [items, setItems] = useState([]); const [loading, setLoading] = useState(true); const [saving, setSaving] = useState(false); const [editingId, setEditingId] = useState(null); const [error, setError] = useState('')
  const { register, handleSubmit, reset, formState: { errors } } = useForm({ defaultValues: blank })
  const load = () => api.get(endpoint).then(({ data }) => setItems(data.results || data)).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])
  const save = async (values) => { setSaving(true); setError(''); const payload = { ...values, skill_names: values.skill_names.split(',').map((skill) => skill.trim()).filter(Boolean) }; try { if (editingId) await api.patch(`${endpoint}${editingId}/`, payload); else await api.post(endpoint, payload); reset(blank); setEditingId(null); await load() } catch (reason) { setError(getErrorMessage(reason)) } finally { setSaving(false) } }
  const edit = (item) => { setEditingId(item.id); reset({ ...item, skill_names: item.skills?.join(', ') || '' }); document.getElementById('project-editor')?.scrollIntoView({ behavior: 'smooth', block: 'center' }) }
  const remove = async (id) => { setError(''); try { await api.delete(`${endpoint}${id}/`); await load() } catch (reason) { setError(getErrorMessage(reason)) } }
  return <Panel><div className="form-section-title"><div><h2>Projects & portfolio</h2><p>Show practical work and the skills you used.</p></div></div><Notice>{error}</Notice>
    {loading ? <Loading label="Loading projects…" /> : items.length ? <div className="skill-list">{items.map((item) => <article className="application-row" key={item.id}><div className="application-main"><strong>{item.title}</strong><span>{item.skills?.join(', ') || item.description || 'Project details'}</span>{item.project_url && <a className="text-link" href={item.project_url} target="_blank" rel="noreferrer">Project link ↗</a>}{item.repository_url && <a className="text-link" href={item.repository_url} target="_blank" rel="noreferrer">Repository ↗</a>}</div><button type="button" className="text-button" onClick={() => edit(item)}>Edit</button><button type="button" className="text-button text-danger" onClick={() => remove(item.id)}>Delete</button></article>)}</div> : <p className="form-hint">No projects added yet.</p>}
    <form id="project-editor" className="feature-form mt-5 border-t border-slate-100 pt-5" onSubmit={handleSubmit(save)}><h3 className="text-sm font-semibold text-slate-800">{editingId ? 'Edit project' : 'Add project'}</h3>
      <Field label="Project title" error={errors.title?.message}><input {...register('title', { required: 'Enter a project title.' })} /></Field><Field label="Description"><textarea rows="3" {...register('description')} /></Field><div className="form-grid-two"><Field label="Project URL"><input type="url" {...register('project_url')} /></Field><Field label="Repository URL"><input type="url" {...register('repository_url')} /></Field></div><Field label="Skills used" hint="Separate skill names with commas."><input {...register('skill_names')} /></Field>
      <div className="flex flex-wrap gap-2"><button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : editingId ? 'Save project' : 'Add project'}</button>{editingId && <button type="button" className="button button-secondary" onClick={() => { setEditingId(null); reset(blank) }}>Cancel</button>}</div>
    </form>
  </Panel>
}

function ResumeManager({ selectedId, onSelect, onItemsChange, showSelection = false, panel = true }) {
  const [items, setItems] = useState([]); const [loading, setLoading] = useState(true); const [uploading, setUploading] = useState(false); const [error, setError] = useState('')
  const load = () => api.get('/candidate/resumes/').then(({ data }) => { const nextItems = data.results || data; setItems(nextItems); onItemsChange?.(nextItems) }).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])
  useEffect(() => {
    if (!selectedId && items.length) onSelect?.(String(items[0].id))
  }, [items, selectedId, onSelect])
  const upload = async (event) => {
    const file = event.target.files?.[0]
    if (!file) return
    event.target.value = ''
    if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) { setError('Choose a PDF file.'); return }
    if (file.size > 5 * 1024 * 1024) { setError('The PDF must be 5 MB or smaller.'); return }
    setUploading(true); setError(''); const body = new FormData(); body.append('file', file)
    // Clear the shared JSON content type so axios leaves FormData untouched and
    // the browser can add the required multipart boundary.
    try { const { data } = await api.post('/candidate/resumes/', body, { headers: { 'Content-Type': undefined } }); const nextItems = [data, ...items]; setItems(nextItems); onItemsChange?.(nextItems); onSelect?.(String(data.id)) }
    catch (reason) { setError(getErrorMessage(reason)) } finally { setUploading(false) }
  }
  const download = async (resume) => {
    setError('')
    try { const { data } = await api.get(`/candidate/resumes/${resume.id}/download/`, { responseType: 'blob' }); const url = URL.createObjectURL(data); const anchor = document.createElement('a'); anchor.href = url; anchor.download = resume.original_filename; document.body.appendChild(anchor); anchor.click(); anchor.remove(); window.setTimeout(() => URL.revokeObjectURL(url), 1000) }
    catch (reason) { setError(getErrorMessage(reason)) }
  }
  const remove = async (resume) => {
    setError('')
    try { await api.delete(`/candidate/resumes/${resume.id}/`); const nextItems = items.filter((item) => item.id !== resume.id); setItems(nextItems); onItemsChange?.(nextItems); if (String(selectedId) === String(resume.id)) onSelect?.('') }
    catch (reason) { setError(getErrorMessage(reason)) }
  }
  const content = <><div className="form-section-title"><div><h2>Resume files</h2><p>PDF only, maximum 5 MB. Files are private and can be downloaded by you.</p></div></div><Notice>{error}</Notice>
    <label className="upload-zone"><input type="file" accept="application/pdf,.pdf" onChange={upload} disabled={uploading} /><span className="upload-icon">↑</span><strong>{uploading ? 'Uploading resume…' : 'Upload a resume PDF'}</strong><small>PDF only · maximum file size 5 MB</small></label>
    {showSelection && items.length > 0 && <Field label="Resume for this analysis"><select value={selectedId || ''} onChange={(event) => onSelect?.(event.target.value)}><option value="">Choose a resume</option>{items.map((resume) => <option value={resume.id} key={resume.id}>{resume.original_filename}</option>)}</select></Field>}
    {loading ? <Loading label="Loading resume files…" /> : items.length ? <div className="skill-list mt-4">{items.map((resume) => <article className="application-row" key={resume.id}><div className="application-main"><strong>{resume.original_filename}</strong><span>Uploaded {new Date(resume.uploaded_at).toLocaleDateString()}</span></div><button type="button" className="text-button" onClick={() => download(resume)}>Download</button><button type="button" className="text-button text-danger" onClick={() => remove(resume)}>Delete</button></article>)}</div> : <p className="form-hint mt-4">No resume uploaded yet.</p>}
  </>
  return panel ? <Panel>{content}</Panel> : content
}

function Field({ label, children, error, hint }) {
  return <label className="form-field feature-field"><span>{label}</span>{children}{hint && <small className="form-hint">{hint}</small>}<FieldError>{error}</FieldError></label>
}

function SkillsPage() {
  const [skills, setSkills] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const load = () => api.get('/candidate/skills/').then(({ data }) => setSkills(data.results || data)).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false))
  useEffect(() => { load() }, [])
  if (loading) return <Loading label="Loading your skills…" />
  return <div className="feature-page"><PageHeading eyebrow="YOUR EXPERIENCE, MADE VISIBLE" title="My skills" subtitle="Track the strengths you already bring and the ones you are growing." /><Notice>{error}</Notice><SkillsSection skills={skills} onChanged={setSkills} /></div>
}

function JobsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [search, setSearch] = useState(searchParams.get('search') || '')
  const [jobs, setJobs] = useState([])
  const [count, setCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const searchValue = searchParams.get('search') || ''
  useEffect(() => {
    let active = true
    setLoading(true); setError('')
    api.get('/jobs/', { params: { search: searchValue || undefined, page: searchParams.get('page') || 1 } })
      .then(({ data }) => { if (active) { setJobs(data.results || data); setCount(data.count ?? data.length ?? 0) } })
      .catch((reason) => { if (active) setError(getErrorMessage(reason)) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [searchValue, searchParams])
  const submit = (event) => { event.preventDefault(); setSearchParams(search ? { search } : {}) }
  return <div className="feature-page"><PageHeading eyebrow="OPPORTUNITIES THAT FIT YOUR NEXT STEP" title="Explore jobs" subtitle={`${count} published ${count === 1 ? 'opportunity' : 'opportunities'} to explore.`} />
    <Panel className="jobs-panel"><form className="job-search" onSubmit={submit}><label className="search-control"><span aria-hidden="true">⌕</span><input value={search} onChange={(event) => setSearch(event.target.value)} aria-label="Search jobs" placeholder="Search by role, company, or skill" /></label><button className="button button-dark">Search <span>⌕</span></button></form>
      <Notice>{error}</Notice>{loading ? <Loading label="Finding open roles…" /> : jobs.length ? <div className="jobs-list">{jobs.map((job) => <JobRow job={job} key={job.id} />)}</div> : <div className="empty-panel"><span>⌕</span><strong>No roles match that search yet.</strong><p>Try a different title or skill.</p></div>}
    </Panel></div>
}

function JobRow({ job }) {
  return <article className="job-row"><div className="company-avatar">{job.company?.name?.slice(0, 1)?.toUpperCase() || 'J'}</div><div className="job-row-main"><Link to={`/student/jobs/${job.id}`}><strong>{job.title}</strong></Link><span>{job.company?.name || 'Company'} <i>·</i> {job.location || 'Location flexible'}</span><div className="job-tags"><span>{(job.employment_type || '').replaceAll('_', ' ')}</span><span>{(job.work_mode || '').replaceAll('_', ' ')}</span>{job.required_skills?.slice(0, 3).map((skill) => <span key={skill}>{skill}</span>)}</div></div><Link className="button button-secondary job-view" to={`/student/jobs/${job.id}`}>View role <span>↗</span></Link></article>
}

function JobDetailPage() {
  const { jobId } = useParams()
  const [job, setJob] = useState(null)
  const [resumes, setResumes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [applying, setApplying] = useState(false)
  const { register, handleSubmit, formState: { errors } } = useForm()
  useEffect(() => {
    Promise.allSettled([api.get(`/jobs/${jobId}/`), api.get('/candidate/profile/')])
      .then(([jobResponse, profileResponse]) => {
        if (jobResponse.status === 'fulfilled') setJob(jobResponse.value.data)
        else setError(getErrorMessage(jobResponse.reason))
        if (profileResponse.status === 'fulfilled') setResumes(profileResponse.value.data.resumes || [])
      })
      .finally(() => setLoading(false))
  }, [jobId])
  const apply = async (values) => { setApplying(true); setError(''); setSuccess(''); try { await api.post(`/jobs/${jobId}/applications/`, { resume: Number(values.resume), cover_letter: values.cover_letter || '' }); setSuccess('Your application was submitted. You can follow its progress from My applications.') } catch (reason) { setError(getErrorMessage(reason)) } finally { setApplying(false) } }
  if (loading) return <Loading label="Loading role details…" />
  if (!job) return <div className="feature-page"><Notice>{error || 'This role could not be found.'}</Notice><Link className="text-link" to="/student/jobs">← Back to opportunities</Link></div>
  return <div className="feature-page"><Link className="back-link" to="/student/jobs">← All opportunities</Link><Notice>{error}</Notice><Notice tone="info">{success}</Notice>
    <Panel className="job-detail-card"><div className="job-detail-top"><div className="company-avatar company-avatar-large">{job.company?.name?.slice(0, 1)?.toUpperCase() || 'J'}</div><div><span className="eyebrow">{job.company?.name || 'CAREERMATE OPPORTUNITY'}</span><h1>{job.title}</h1><p>{job.location || 'Location flexible'} <i>·</i> {(job.work_mode || 'onsite').replaceAll('_', ' ')} <i>·</i> {(job.employment_type || '').replaceAll('_', ' ')}</p></div></div>
      <div className="job-detail-columns"><div className="job-description"><h2>About the role</h2><p>{job.description}</p>{job.required_skills?.length > 0 && <><h2>Skills for this role</h2><div className="job-tags">{job.required_skills.map((skill) => <span key={skill}>{skill}</span>)}</div></>}{job.education_requirements && <><h2>Education</h2><p>{job.education_requirements}</p></>}{job.experience_requirements && <><h2>Experience</h2><p>{job.experience_requirements}</p></>}</div>
        <aside className="apply-card"><span className="eyebrow">INTERESTED?</span><h2>Take the next step.</h2>{job.salary_min && <p className="salary-line">{job.salary_currency} {job.salary_min}{job.salary_max ? ` – ${job.salary_max}` : '+'}</p>}
          {resumes.length ? <form className="feature-form" onSubmit={handleSubmit(apply)}><Field label="Resume to share" error={errors.resume?.message}><select defaultValue="" {...register('resume', { required: 'Choose a resume.' })}><option value="" disabled>Select a resume</option>{resumes.map((resume) => <option key={resume.id} value={resume.id}>{resume.original_filename}</option>)}</select></Field><Field label="Cover letter (optional)"><textarea rows="4" {...register('cover_letter', { maxLength: { value: 3000, message: 'Keep this under 3,000 characters.' } })} placeholder="Share a short introduction" /></Field><button className="button button-primary button-full" disabled={applying}>{applying ? 'Submitting…' : 'Apply for this role'} <span>↗</span></button></form> : <div className="apply-empty"><p>Upload a resume to apply for this role.</p><Link className="button button-primary button-full" to="/student/resume">Add your resume <span>↗</span></Link></div>}
        </aside></div>
    </Panel></div>
}

function ApplicationsPage() {
  const [applications, setApplications] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => { api.get('/candidate/applications/').then(({ data }) => setApplications(data.results || data)).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false)) }, [])
  const withdraw = async (id) => { try { await api.post(`/candidate/applications/${id}/withdraw/`); setApplications((items) => items.map((item) => item.id === id ? { ...item, status: 'withdrawn' } : item)) } catch (reason) { setError(getErrorMessage(reason)) } }
  return <div className="feature-page"><PageHeading eyebrow="KEEP YOUR NEXT STEPS IN VIEW" title="My applications" subtitle="See where each opportunity stands and what you’ve already set in motion." /><Notice>{error}</Notice>
    <Panel>{loading ? <Loading label="Loading your applications…" /> : applications.length ? <div className="applications-list">{applications.map((application) => <article className="application-row" key={application.id}><div className="company-avatar">{application.job?.company_name?.slice(0, 1)?.toUpperCase() || 'J'}</div><div className="application-main"><strong>{application.job?.title || 'Role'}</strong><span>{application.job?.company_name || 'Company'} <i>·</i> Submitted {new Date(application.submitted_at).toLocaleDateString()}</span></div><span className={`status-pill status-${application.status}`}>{application.status?.replaceAll('_', ' ')}</span>{['submitted', 'under_review', 'shortlisted'].includes(application.status) && <button className="text-button" onClick={() => withdraw(application.id)}>Withdraw</button>}</article>)}</div> : <div className="empty-panel"><span>▤</span><strong>Your application list is ready when you are.</strong><p>When you apply for a role, you can follow its progress here.</p><Link className="button button-primary" to="/student/jobs">Explore open roles <span>↗</span></Link></div>}</Panel>
  </div>
}

function AIResult({ result }) {
  if (!result) return null
  const describe = (item) => typeof item === 'string' ? item : Object.entries(item || {}).map(([name, detail]) => `${name.replaceAll('_', ' ')}: ${Array.isArray(detail) ? detail.map(describe).join(', ') : typeof detail === 'object' && detail ? describe(detail) : detail}`).join(' · ')
  return <Panel className="ai-result"><span className="eyebrow">YOUR PERSONALIZED GUIDANCE</span>{Object.entries(result).map(([key, value]) => <section className="result-section" key={key}><h2>{key.replaceAll('_', ' ')}</h2>{Array.isArray(value) ? <ul>{value.map((item, index) => <li key={index}>{describe(item)}</li>)}</ul> : <p>{String(value)}</p>}</section>)}</Panel>
}

function JobRecommendationsPage() {
  const [matches, setMatches] = useState([])
  const [count, setCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    api.get('/candidate/recommendations/jobs/')
      .then(({ data }) => { setMatches(data.results || []); setCount(data.count || 0) })
      .catch((reason) => setError(getErrorMessage(reason)))
      .finally(() => setLoading(false))
  }, [])
  if (loading) return <Loading label="Matching your profile with open jobs…" />
  return <div className="feature-page">
    <PageHeading eyebrow="LOCAL SKILL AND TEXT MATCHING" title="Recommended jobs" subtitle="Compare your profile with open roles using your skills, experience, education, projects, and interests." />
    <Notice>{error}</Notice>
    {!error && matches.length === 0 && <Panel><p>No matching open jobs yet. Add skills to your profile or check back when new jobs are posted.</p></Panel>}
    {matches.length > 0 && <p className="form-hint">Showing {matches.length} of {count} open roles. Match scores are guidance, not hiring probabilities.</p>}
    <div className="profile-card-grid">
      {matches.map((match) => <Panel key={match.job.id} className="profile-card">
        <div className="form-section-title"><div><span className="eyebrow">{match.job.company?.name || 'Company'}</span><h2>{match.job.title}</h2></div><strong>{match.match_score}%</strong></div>
        <p>{match.job.location || 'Location not specified'} · {match.job.employment_type?.replaceAll('_', ' ')}</p>
        <div className="form-hint">Required skills matched: {match.score_factors.required_skill_match}% · Text relevance: {match.score_factors.text_similarity}%</div>
        <div><strong>Skills you have</strong><div className="skill-chip-list">{match.matched_required_skills.length ? match.matched_required_skills.map((skill) => <span className="skill-chip" key={skill}>{skill}</span>) : <span className="form-hint">No required skills matched yet.</span>}</div></div>
        {!!match.missing_required_skills.length && <div><strong>Skills to build</strong><div className="skill-chip-list">{match.missing_required_skills.map((skill) => <span className="skill-chip" key={skill}>{skill}</span>)}</div></div>}
        <Link className="button button-secondary" to={`/student/jobs/${match.job.id}`}>View job</Link>
      </Panel>)}
    </div>
  </div>
}

function SkillGapPage() {
  const [jobs, setJobs] = useState([])
  const [jobId, setJobId] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    api.get('/jobs/').then(({ data }) => setJobs(data.results || data))
      .catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false))
  }, [])
  const compare = async (event) => {
    event.preventDefault()
    if (!jobId) { setError('Choose a job to compare.'); return }
    setBusy(true); setError(''); setResult(null)
    try { const { data } = await api.post('/candidate/skill-gap/', { job_id: Number(jobId) }); setResult(data) }
    catch (reason) { setError(getErrorMessage(reason)) }
    finally { setBusy(false) }
  }
  if (loading) return <Loading label="Loading open jobs…" />
  return <div className="feature-page">
    <PageHeading eyebrow="YOUR NEXT LEARNING TARGETS" title="Skill gap analysis" subtitle="Choose an open role to see which required skills already match your profile and which ones to develop." />
    <Notice>{error}</Notice>
    <Panel><form className="feature-form" onSubmit={compare}><Field label="Job to compare with"><select value={jobId} onChange={(event) => setJobId(event.target.value)}><option value="">Choose an open job</option>{jobs.map((job) => <option value={job.id} key={job.id}>{job.title} · {job.company?.name}</option>)}</select></Field><button className="button button-primary" disabled={busy || !jobs.length}>{busy ? 'Comparing…' : 'Analyze skill gap'}</button></form>{!jobs.length && <p className="form-hint">There are no open jobs to compare right now.</p>}</Panel>
    {result && <Panel className="profile-card"><span className="eyebrow">{result.job.company?.name}</span><h2>{result.job.title}</h2><p className="form-hint">Overall profile match: {result.match_score}% · Required skill coverage: {result.score_factors.required_skill_match}% · Text relevance: {result.score_factors.text_similarity}%</p><h3>Skills that match</h3><div className="skill-chip-list">{result.matched_required_skills.length ? result.matched_required_skills.map((skill) => <span className="skill-chip" key={skill}>{skill}</span>) : <span className="form-hint">No required skills matched yet.</span>}</div><h3>Skills to develop</h3><div className="skill-chip-list">{result.missing_required_skills.length ? result.missing_required_skills.map((skill) => <span className="skill-chip" key={skill}>{skill}</span>) : <span className="form-hint">You match all listed required skills.</span>}</div>{!!result.matched_preferred_skills.length && <><h3>Additional preferred skills</h3><div className="skill-chip-list">{result.matched_preferred_skills.map((skill) => <span className="skill-chip" key={skill}>{skill}</span>)}</div></>}</Panel>}
  </div>
}

function AIRequestPage({ kind }) {
  const definitions = {
    assistant: { eyebrow: 'A THOUGHTFUL CAREER CONVERSATION', title: 'AI career assistant', subtitle: 'Ask a career question and get practical next steps.', endpoint: '/candidate/career-recommendations/', fields: 'question', submit: 'Ask CareerMate', questionLabel: 'What would you like help thinking through?' },
    roadmap: { eyebrow: 'A PLAN YOU CAN FOLLOW', title: 'Learning roadmap', subtitle: 'Turn a target role into manageable learning milestones.', endpoint: '/candidate/ai/learning-roadmap/', fields: 'target_role', submit: 'Create my roadmap' },
  }
  const definition = definitions[kind]
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { register, handleSubmit, formState: { errors } } = useForm({ defaultValues: { timeframe_weeks: 12, hours_per_week: 6, consent_to_external_ai: false } })
  const submit = async (values) => { setLoading(true); setError(''); setResult(null); try { const { data } = await api.post(definition.endpoint, values); setResult(data) } catch (reason) { setError(getErrorMessage(reason)) } finally { setLoading(false) } }
  return <div className="feature-page"><PageHeading eyebrow={definition.eyebrow} title={definition.title} subtitle={definition.subtitle} /><Notice>{error}</Notice><Panel className="ai-request-panel"><form className="feature-form" onSubmit={handleSubmit(submit)}>
    {kind === 'roadmap' ? <><Field label="Target role" error={errors.target_role?.message}><input {...register('target_role', { required: 'Enter a target role.', maxLength: 120 })} placeholder="e.g. Data analyst" /></Field><div className="form-grid-two"><Field label="Timeframe (weeks)"><input type="number" min="1" max="52" {...register('timeframe_weeks', { valueAsNumber: true, min: 1, max: 52 })} /></Field><Field label="Hours each week"><input type="number" min="1" max="80" {...register('hours_per_week', { valueAsNumber: true, min: 1, max: 80 })} /></Field></div></> : <Field label={definition.questionLabel} error={errors.question?.message}><textarea rows="4" {...register('question', { required: 'Write a question to get started.', maxLength: { value: 1200, message: 'Keep the question under 1,200 characters.' } })} placeholder="Share a question or goal…" /></Field>}
    <Field label="External AI consent" error={errors.consent_to_external_ai?.message}><label className="consent-choice"><input type="checkbox" {...register('consent_to_external_ai', { required: 'Consent is required before sending profile details to an AI provider.' })} /><span>If live AI mode is enabled, I agree to send the profile details needed for this request to the selected provider. Gemini's free tier may use submitted content to improve Google products. I will avoid including information I do not want shared.</span></label></Field>
    <p className="form-hint">AI guidance is a starting point. Use your judgment and verify important decisions.</p><button className="button button-primary" disabled={loading}>{loading ? 'Thinking…' : definition.submit} <span>✦</span></button>
  </form></Panel>{loading && <Loading label="Preparing personalized guidance…" />}<AIResult result={result} /></div>
}

function ResumePage() {
  const [resumes, setResumes] = useState([])
  const [resumeId, setResumeId] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [targetRole, setTargetRole] = useState('')
  const [consent, setConsent] = useState(false)
  useEffect(() => { api.get('/candidate/profile/').then(({ data }) => setResumes(data.resumes || [])).catch((reason) => setError(getErrorMessage(reason))).finally(() => setLoading(false)) }, [])
  const selectResume = (id) => { setResumeId(id); setError(''); setResult(null) }
  const analyze = async (mode = 'analysis') => { if (!resumeId) { setError('Choose a resume to analyze.'); return } if (!consent) { setError('Consent is required before sending your resume to an external AI provider.'); return } setBusy(true); setError(''); setResult(null); try { const endpoint = mode === 'improvement' ? '/candidate/ai/resume-improvement/' : '/candidate/ai/resume-analysis/'; const payload = { resume_id: Number(resumeId), target_role: targetRole, consent_to_external_ai: true }; const { data } = await api.post(endpoint, payload); setResult(data) } catch (reason) { setError(getErrorMessage(reason)) } finally { setBusy(false) } }
  if (loading) return <Loading label="Loading your resumes…" />
  return <div className="feature-page"><PageHeading eyebrow="A STRONGER STORY, ONE EDIT AT A TIME" title="Resume analyzer" subtitle="Get clear feedback and suggestions based on your own resume." /><Notice>{error}</Notice>
    <div className="resume-layout"><Panel><div className="form-section-title"><div><h2>Your resume</h2><p>Your selected resume is sent only after you give consent.</p></div></div>
      <ResumeManager selectedId={resumeId} onSelect={selectResume} onItemsChange={setResumes} showSelection panel={false} />
      <Field label="Target role (optional)"><input value={targetRole} onChange={(event) => setTargetRole(event.target.value)} placeholder="e.g. Product designer" /></Field>
      <Field label="External AI consent"><label className="consent-choice"><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} /><span>If live AI mode is enabled, I agree to send my selected resume and the profile details needed for analysis to the configured provider. Gemini's free tier may use submitted content to improve Google products. I will avoid uploading or sharing information I do not want sent externally.</span></label></Field>
      {!resumeId && resumes.length > 0 && <p className="form-hint">Select a resume above to enable analysis.</p>}
      <div className="resume-actions"><button className="button button-primary" onClick={() => analyze('analysis')} disabled={busy || !resumeId || !consent}>{busy ? 'Analyzing…' : 'Analyze resume'} <span>✦</span></button><button className="button button-secondary" onClick={() => analyze('improvement')} disabled={busy || !resumeId || !consent}>Suggest improvements <span>↗</span></button></div>
    </Panel><Panel className="resume-privacy"><span className="privacy-icon">⌑</span><h2>Review before sharing.</h2><p>CareerMate strips common email, phone, and account-name text from extracted resume text, but other identifying details may remain. Gemini free-tier prompts may be used to improve Google products. AI results are returned to your browser and are not saved as a profile record.</p><span>Use feedback as guidance; keep your resume honest and in your own voice.</span></Panel></div>
    {busy && <Loading label="Reviewing your experience…" />}<AIResult result={result} />
  </div>
}

function SettingsPage() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const leave = async () => { await logout(); navigate('/', { replace: true }) }
  return <div className="feature-page"><PageHeading eyebrow="YOUR ACCOUNT, YOUR CHOICES" title="Settings" subtitle="Review the account details tied to your CareerMate workspace." /><Panel className="settings-card"><div className="settings-avatar">{user?.full_name?.[0]?.toUpperCase() || 'S'}</div><div className="settings-user"><span className="eyebrow">SIGNED IN AS</span><h2>{user?.full_name}</h2><p>{user?.email}</p><span className="role-chip">{user?.role}</span></div><button className="button button-secondary" onClick={leave}>Sign out</button></Panel><Notice tone="info">Your session uses short-lived access tokens. Signing out revokes your refresh token with the backend.</Notice></div>
}

export default function StudentPages({ page }) {
  switch (page) {
    case 'profile': return <ProfilePage />
    case 'skills': return <SkillsPage />
    case 'jobs': return <JobsPage />
    case 'job-detail': return <JobDetailPage />
    case 'applications': return <ApplicationsPage />
    case 'recommendations': return <JobRecommendationsPage />
    case 'assistant': return <AIRequestPage kind="assistant" />
    case 'roadmap': return <AIRequestPage kind="roadmap" />
    case 'skill-gap': return <SkillGapPage />
    case 'resume': return <ResumePage />
    case 'settings': return <SettingsPage />
    default: return null
  }
}
