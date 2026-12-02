import { lazy, Suspense } from 'react'
import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { useAuth } from './features/auth/AuthContext.jsx'
import ProtectedRoute from './components/ProtectedRoute.jsx'
import Loading from './components/Loading.jsx'
import { ForgotPasswordPage, LoginPage, RegisterPage, ResetPasswordPage, VerifyEmailPage } from './features/auth/AuthPages.jsx'
import { AboutPage, LandingPage } from './features/public/PublicPages.jsx'
import StudentLayout from './features/student/StudentLayout.jsx'
const StudentDashboard = lazy(() => import('./features/student/StudentDashboard.jsx'))
const StudentPages = lazy(() => import('./features/student/StudentPages.jsx'))
const RecruiterWorkspace = lazy(() => import('./features/recruiter/RecruiterWorkspace.jsx'))
const AdminWorkspace = lazy(() => import('./features/admin/AdminWorkspace.jsx'))

function DashboardRedirect() {
  const { user, loading } = useAuth()
  if (loading) return <Loading />
  if (!user) return <Navigate to="/login" replace />
  if (user.role === 'student') return <Navigate to="/student" replace />
  if (user.role === 'recruiter') return <Navigate to="/recruiter" replace />
  return <Navigate to="/admin" replace />
}

function StudentRoutes() {
  return <StudentLayout><Outlet /></StudentLayout>
}

export default function App() {
  return <Routes>
    <Route path="/" element={<LandingPage />} />
    <Route path="/about" element={<AboutPage />} />
    <Route path="/login" element={<LoginPage />} />
    <Route path="/register" element={<RegisterPage />} />
    <Route path="/forgot-password" element={<ForgotPasswordPage />} />
    <Route path="/reset-password" element={<ResetPasswordPage />} />
    <Route path="/verify-email" element={<VerifyEmailPage />} />
    <Route path="/dashboard" element={<DashboardRedirect />} />
    <Route element={<ProtectedRoute roles={['student']} />}>
      <Route path="/student" element={<StudentRoutes />}>
        <Route index element={<Suspense fallback={<Loading label="Preparing your dashboard…" />}><StudentDashboard /></Suspense>} />
        <Route path="profile" element={<Suspense fallback={<Loading />}><StudentPages page="profile" /></Suspense>} />
        <Route path="skills" element={<Suspense fallback={<Loading />}><StudentPages page="skills" /></Suspense>} />
        <Route path="jobs" element={<Suspense fallback={<Loading />}><StudentPages page="jobs" /></Suspense>} />
        <Route path="jobs/:jobId" element={<Suspense fallback={<Loading />}><StudentPages page="job-detail" /></Suspense>} />
        <Route path="applications" element={<Suspense fallback={<Loading />}><StudentPages page="applications" /></Suspense>} />
        <Route path="recommendations" element={<Suspense fallback={<Loading />}><StudentPages page="recommendations" /></Suspense>} />
        <Route path="skill-gap" element={<Suspense fallback={<Loading />}><StudentPages page="skill-gap" /></Suspense>} />
        <Route path="resume" element={<Suspense fallback={<Loading />}><StudentPages page="resume" /></Suspense>} />
        <Route path="assistant" element={<Suspense fallback={<Loading />}><StudentPages page="assistant" /></Suspense>} />
        <Route path="roadmap" element={<Suspense fallback={<Loading />}><StudentPages page="roadmap" /></Suspense>} />
        <Route path="settings" element={<Suspense fallback={<Loading />}><StudentPages page="settings" /></Suspense>} />
      </Route>
    </Route>
    <Route element={<ProtectedRoute roles={['recruiter']} />}>
      <Route path="/recruiter/*" element={<Suspense fallback={<Loading />}><RecruiterWorkspace /></Suspense>} />
    </Route>
    <Route element={<ProtectedRoute roles={['administrator']} />}>
      <Route path="/admin/*" element={<Suspense fallback={<Loading />}><AdminWorkspace /></Suspense>} />
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
}
