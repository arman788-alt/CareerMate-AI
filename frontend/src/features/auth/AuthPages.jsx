import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import Brand from '../../components/Brand.jsx'
import FieldError from '../../components/FieldError.jsx'
import Notice from '../../components/Notice.jsx'
import { api, clearTokens } from '../../services/api.js'
import { useAuth, getErrorMessage } from './AuthContext.jsx'

function AuthFrame({ title, subtitle, children, footer }) {
  return <main className="auth-page">
    <div className="auth-top"><Brand /><Link to="/" className="text-link">Back to home</Link></div>
    <section className="auth-card">
      <div className="auth-card-heading"><span className="eyebrow">CAREERMATE AI</span><h1>{title}</h1><p>{subtitle}</p></div>
      {children}
      <div className="auth-footer">{footer}</div>
    </section>
    <p className="auth-note">Your career journey, with a little more clarity.</p>
  </main>
}

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [success] = useState(
    location.state?.passwordReset
      ? 'Your password has been reset. Sign in with your new password.'
      : ''
  )
  const { register, handleSubmit, formState: { errors } } = useForm({ defaultValues: { email: '', password: '' } })

  const submit = async (values) => {
    setSubmitting(true); setServerError('')
    try {
      await login(values)
      navigate(location.state?.from?.pathname || '/dashboard', { replace: true })
    } catch (error) { setServerError(getErrorMessage(error)) }
    finally { setSubmitting(false) }
  }

  return <AuthFrame title="Welcome back" subtitle="Sign in to pick up where your next chapter begins."
    footer={<>New to CareerMate? <Link to="/register">Create an account</Link></>}>
    <form className="auth-form" onSubmit={handleSubmit(submit)} noValidate>
      <Notice>{serverError}</Notice><Notice tone="info">{success}</Notice>
      <label className="form-field"><span>Email address</span><input autoComplete="email" type="email" placeholder="you@example.com" {...register('email', { required: 'Enter your email address.', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email address.' } })} /> <FieldError>{errors.email?.message}</FieldError></label>
      <label className="form-field"><span>Password</span><input autoComplete="current-password" type="password" placeholder="Your password" {...register('password', { required: 'Enter your password.' })} /><FieldError>{errors.password?.message}</FieldError></label>
      <p className="form-hint"><Link to="/forgot-password">Forgot your password?</Link> · <Link to="/verify-email">Verify your email</Link></p>
      <button className="button button-primary button-full" disabled={submitting}>{submitting ? 'Signing in…' : 'Sign in'} <span aria-hidden="true">↗</span></button>
    </form>
  </AuthFrame>
}

export function RegisterPage() {
  const { register: createAccount } = useAuth()
  const navigate = useNavigate()
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const { register, handleSubmit, watch, formState: { errors } } = useForm({ defaultValues: { full_name: '', email: '', role: 'student', password: '', password_confirm: '' } })
  const password = watch('password')

  const submit = async (values) => {
    setSubmitting(true); setServerError('')
    try {
      const result = await createAccount(values)
      if (result?.verificationRequired) {
        navigate('/verify-email', { replace: true, state: { email: values.email } })
      } else {
        navigate('/dashboard', { replace: true })
      }
    } catch (error) { setServerError(getErrorMessage(error)) }
    finally { setSubmitting(false) }
  }

  return <AuthFrame title="Create your account" subtitle="A thoughtful next step toward work that fits you."
    footer={<>Already have an account? <Link to="/login">Sign in</Link></>}>
    <form className="auth-form" onSubmit={handleSubmit(submit)} noValidate>
      <Notice>{serverError}</Notice>
      <label className="form-field"><span>Full name</span><input autoComplete="name" placeholder="Your name" {...register('full_name', { required: 'Enter your name.', maxLength: { value: 120, message: 'Name must be 120 characters or fewer.' } })} /><FieldError>{errors.full_name?.message}</FieldError></label>
      <label className="form-field"><span>Email address</span><input autoComplete="email" type="email" placeholder="you@example.com" {...register('email', { required: 'Enter your email address.', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email address.' } })} /><FieldError>{errors.email?.message}</FieldError></label>
      <label className="form-field"><span>I am joining as</span><select {...register('role', { required: true })}><option value="student">Student / job seeker</option><option value="recruiter">Company / recruiter</option></select><FieldError>{errors.role?.message}</FieldError></label>
      <div className="form-grid-two">
        <label className="form-field"><span>Password</span><input autoComplete="new-password" type="password" placeholder="At least 8 characters" {...register('password', { required: 'Create a password.', minLength: { value: 8, message: 'Use at least 8 characters.' } })} /><FieldError>{errors.password?.message}</FieldError></label>
        <label className="form-field"><span>Confirm password</span><input autoComplete="new-password" type="password" placeholder="Repeat password" {...register('password_confirm', { required: 'Confirm your password.', validate: (value) => value === password || 'Passwords do not match.' })} /><FieldError>{errors.password_confirm?.message}</FieldError></label>
      </div>
      <p className="form-hint">Use a unique password you do not use on other sites.</p>
      <button className="button button-primary button-full" disabled={submitting}>{submitting ? 'Creating account…' : 'Create account'} <span aria-hidden="true">↗</span></button>
    </form>
  </AuthFrame>
}

export function ForgotPasswordPage() {
  const [serverError, setServerError] = useState('')
  const [success, setSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const { register, handleSubmit, formState: { errors } } = useForm({ defaultValues: { email: '' } })

  const submit = async (values) => {
    setSubmitting(true); setServerError(''); setSuccess('')
    try {
      await api.post('/auth/password-reset/', { email: values.email.trim().toLowerCase() })
      setSuccess('If an account exists for that email, a reset link has been sent.')
    } catch (error) { setServerError(getErrorMessage(error)) }
    finally { setSubmitting(false) }
  }

  return <AuthFrame title="Reset your password" subtitle="Enter your email and we will send you a secure reset link."
    footer={<>Remembered your password? <Link to="/login">Back to sign in</Link></>}>
    <form className="auth-form" onSubmit={handleSubmit(submit)} noValidate>
      <Notice>{serverError}</Notice><Notice tone="info">{success}</Notice>
      <label className="form-field"><span>Email address</span><input autoComplete="email" type="email" placeholder="you@example.com" {...register('email', { required: 'Enter your email address.', pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter a valid email address.' } })} /><FieldError>{errors.email?.message}</FieldError></label>
      <button className="button button-primary button-full" disabled={submitting}>{submitting ? 'Sending link…' : 'Send reset link'} <span aria-hidden="true">↗</span></button>
    </form>
  </AuthFrame>
}

export function ResetPasswordPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const params = new URLSearchParams(location.hash.replace(/^#/, ''))
  const uid = params.get('uid') || ''
  const token = params.get('token') || ''
  const hasResetLink = Boolean(uid && token)
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const { register, handleSubmit, watch, formState: { errors } } = useForm({ defaultValues: { password: '', password_confirm: '' } })
  const password = watch('password')

  const submit = async (values) => {
    if (!hasResetLink) return
    setSubmitting(true); setServerError('')
    try {
      await api.post('/auth/password-reset/confirm/', {
        uid,
        token,
        password: values.password,
        password_confirm: values.password_confirm,
      })
      clearTokens()
      window.dispatchEvent(new Event('careermate:session-expired'))
      navigate('/login', { replace: true, state: { passwordReset: true } })
    } catch (error) { setServerError(getErrorMessage(error)) }
    finally { setSubmitting(false) }
  }

  if (!hasResetLink) {
    return <AuthFrame title="Choose a new password" subtitle="This reset link is missing or invalid."
      footer={<>Need a new link? <Link to="/forgot-password">Request a reset link</Link></>}>
      <Notice>This reset link is missing or invalid. Please request a new one.</Notice>
    </AuthFrame>
  }

  return <AuthFrame title="Choose a new password" subtitle="Use a strong password you have not used here before."
    footer={<>Remembered your password? <Link to="/login">Back to sign in</Link></>}>
    <form className="auth-form" onSubmit={handleSubmit(submit)} noValidate>
      <Notice>{serverError}</Notice>
      <div className="form-grid-two">
        <label className="form-field"><span>New password</span><input autoComplete="new-password" type="password" placeholder="At least 8 characters" {...register('password', { required: 'Create a new password.', minLength: { value: 8, message: 'Use at least 8 characters.' } })} /><FieldError>{errors.password?.message}</FieldError></label>
        <label className="form-field"><span>Confirm password</span><input autoComplete="new-password" type="password" placeholder="Repeat password" {...register('password_confirm', { required: 'Confirm your password.', validate: (value) => value === password || 'Passwords do not match.' })} /><FieldError>{errors.password_confirm?.message}</FieldError></label>
      </div>
      <p className="form-hint">Use a unique password you do not use on other sites.</p>
      <button className="button button-primary button-full" disabled={submitting}>{submitting ? 'Saving password…' : 'Reset password'} <span aria-hidden="true">↗</span></button>
    </form>
  </AuthFrame>
}

export function VerifyEmailPage() {
  const location = useLocation()
  const params = new URLSearchParams(location.hash.replace(/^#/, ''))
  const uid = params.get('uid') || ''
  const token = params.get('token') || ''
  const hasLink = Boolean(uid && token)
  const [status, setStatus] = useState(hasLink ? 'checking' : 'idle')
  const [serverError, setServerError] = useState('')
  const [success, setSuccess] = useState('')
  const [email, setEmail] = useState(location.state?.email || '')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (!hasLink) return undefined
    let active = true
    api.post('/auth/email-verification/confirm/', { uid, token })
      .then(({ data }) => { if (active) { setStatus('verified'); setSuccess(data.detail) } })
      .catch((error) => { if (active) { setStatus('error'); setServerError(getErrorMessage(error)) } })
    return () => { active = false }
  }, [hasLink, token, uid])

  const resend = async (event) => {
    event.preventDefault()
    setSubmitting(true); setServerError(''); setSuccess('')
    try {
      const { data } = await api.post('/auth/email-verification/', { email: email.trim().toLowerCase() })
      setSuccess(data.detail)
    } catch (error) { setServerError(getErrorMessage(error)) }
    finally { setSubmitting(false) }
  }

  if (hasLink) {
    return <AuthFrame title="Verify your email" subtitle="Confirming the address linked to your account."
      footer={<Link to="/login">Back to sign in</Link>}>
      {status === 'checking' && <p className="form-hint">Checking your verification link…</p>}
      <Notice>{serverError}</Notice><Notice tone="info">{success}</Notice>
      {status === 'verified' && <Link className="button button-primary button-full" to="/login">Continue to sign in</Link>}
      {status === 'error' && <Link className="text-link" to="/verify-email">Request a new verification link</Link>}
    </AuthFrame>
  }

  return <AuthFrame title="Verify your email" subtitle="Request a new confirmation link for your account."
    footer={<>Already verified? <Link to="/login">Sign in</Link></>}>
    <form className="auth-form" onSubmit={resend} noValidate>
      <Notice>{serverError}</Notice><Notice tone="info">{success}</Notice>
      <label className="form-field"><span>Email address</span><input autoComplete="email" type="email" placeholder="you@example.com" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
      <p className="form-hint">If an account exists and is not verified, we will send a new link.</p>
      <button className="button button-primary button-full" disabled={submitting}>{submitting ? 'Sending link…' : 'Send verification link'} <span aria-hidden="true">↗</span></button>
    </form>
  </AuthFrame>
}
