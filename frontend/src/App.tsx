import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import History from './pages/History'
import Questionnaire from './pages/Questionnaire'
import CrossMap from './pages/CrossMap'
import Users from './pages/Users'
import AdminPanel from './pages/AdminPanel'
import Timeline from './pages/Timeline'
import Diff from './pages/Diff'
import Remediation from './pages/Remediation'
import RiskHeatmap from './pages/RiskHeatmap'
import Schedule from './pages/Schedule'
import { ToastProvider } from './components/Toast'

export default function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login"         element={<Login />} />
          <Route path="/dashboard"     element={<Dashboard />} />
          <Route path="/history"       element={<History />} />
          <Route path="/questionnaire" element={<Questionnaire />} />
          <Route path="/crossmap"      element={<CrossMap />} />
          <Route path="/users"         element={<Users />} />
          <Route path="/admin"         element={<AdminPanel />} />
          <Route path="/timeline"      element={<Timeline />} />
          <Route path="/diff"          element={<Diff />} />
          <Route path="/remediation"   element={<Remediation />} />
          <Route path="/heatmap"       element={<RiskHeatmap />} />
          <Route path="/schedule"      element={<Schedule />} />
          <Route path="*"              element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  )
}
