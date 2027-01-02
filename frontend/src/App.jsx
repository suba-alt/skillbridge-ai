import { Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './components/AppLayout'
import AuthPage from './pages/AuthPage'
import Dashboard from './pages/Dashboard'
import Skills from './pages/Skills'
import Roles from './pages/Roles'
import Analysis from './pages/Analysis'
import Progress from './pages/Progress'
import AIWorkspace from './pages/AIWorkspace'
import CareerComparison from './pages/CareerComparison'
import InterviewPreparation from './pages/InterviewPreparation'
import AchievementsGoals from './pages/AchievementsGoals'
import ProfileSettings from './pages/ProfileSettings'

function ProtectedRoute({ children }) {
  return localStorage.getItem('skillbridge_token') ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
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
  )
}
