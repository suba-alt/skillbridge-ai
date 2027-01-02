import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { Loading } from './components/Loading'

const AppLayout = lazy(() => import('./components/AppLayout'))
const AuthPage = lazy(() => import('./pages/AuthPage'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const Skills = lazy(() => import('./pages/Skills'))
const Roles = lazy(() => import('./pages/Roles'))
const Analysis = lazy(() => import('./pages/Analysis'))
const Progress = lazy(() => import('./pages/Progress'))
const AIWorkspace = lazy(() => import('./pages/AIWorkspace'))
const CareerComparison = lazy(() => import('./pages/CareerComparison'))
const InterviewPreparation = lazy(() => import('./pages/InterviewPreparation'))
const AchievementsGoals = lazy(() => import('./pages/AchievementsGoals'))
const ProfileSettings = lazy(() => import('./pages/ProfileSettings'))

function ProtectedRoute({ children }) {
  return localStorage.getItem('skillbridge_token') ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <Suspense fallback={<Loading label="Loading SkillBridge..." />}>
      <Routes>
        <Route path="/login" element={<AuthPage />} />
        <Route path="/register" element={<AuthPage />} />
        <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/skills" element={<Skills />} />
          <Route path="/roles" element={<Roles />} />
          <Route path="/analysis" element={<Analysis />} />
          <Route path="/progress" element={<Progress />} />
          <Route path="/ai" element={<AIWorkspace />} />
          <Route path="/career-comparison" element={<CareerComparison />} />
          <Route path="/interview" element={<InterviewPreparation />} />
          <Route path="/achievements" element={<AchievementsGoals />} />
          <Route path="/goals" element={<AchievementsGoals />} />
          <Route path="/profile" element={<ProfileSettings />} />
        </Route>
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Suspense>
  )
}
