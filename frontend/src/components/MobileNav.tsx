import { useNavigate, useLocation } from 'react-router-dom'
import { useEffect, useState } from 'react'
import api from '../api/client'

export default function MobileNav() {
  const navigate  = useNavigate()
  const location  = useLocation()
  const _role     = localStorage.getItem('role') || ''  // reserved for future role-based nav items
  void _role
  const [overdueCount, setOverdueCount] = useState(0)
  const [openTasks, setOpenTasks]       = useState(0)

  useEffect(() => {
    api.get('/api/v1/schedules/alerts').then(r => {
      setOverdueCount(r.data.overdue.length + r.data.due_soon.length)
    }).catch(() => {})
    api.get('/api/v1/remediation/stats').then(r => {
      setOpenTasks(r.data.open + r.data.overdue)
    }).catch(() => {})
  }, [])

  const items = [
    { path: '/dashboard',    icon: '🏠', label: 'Home',       badge: 0 },
    { path: '/questionnaire', icon: '📝', label: 'Assess',    badge: 0 },
    { path: '/remediation',  icon: '🛠', label: 'Tasks',      badge: openTasks },
    { path: '/heatmap',      icon: '🗺', label: 'Risk Map',   badge: 0 },
    { path: '/schedule',     icon: '📅', label: 'Schedules',  badge: overdueCount },
  ]

  return (
    <div className="fixed bottom-0 left-0 right-0 bg-slate-900 border-t border-slate-700 flex md:hidden z-40">
      {items.map(item => (
        <button key={item.path} onClick={() => navigate(item.path)}
          className={`flex-1 flex flex-col items-center py-2 text-xs transition relative ${
            location.pathname === item.path ? 'text-blue-400' : 'text-slate-400'}`}>
          <span className="text-lg">{item.icon}</span>
          <span>{item.label}</span>
          {item.badge > 0 && (
            <span className="absolute top-1 right-1/4 w-4 h-4 bg-red-500 text-white text-xs rounded-full flex items-center justify-center font-bold">
              {item.badge > 9 ? '9+' : item.badge}
            </span>
          )}
        </button>
      ))}
    </div>
  )
}
