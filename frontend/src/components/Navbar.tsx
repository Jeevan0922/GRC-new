import { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import api, { getToken, clearToken } from '../api/client'

const ROLE_BADGES: Record<string, { label: string; color: string }> = {
  super_admin: { label: 'Super Admin', color: 'bg-red-500 text-white' },
  org_admin:   { label: 'Org Admin',   color: 'bg-purple-500 text-white' },
  auditor:     { label: 'Auditor',     color: 'bg-blue-500 text-white' },
  viewer:      { label: 'Viewer',      color: 'bg-slate-500 text-white' },
}

export default function Navbar() {
  const navigate  = useNavigate()
  const location  = useLocation()
  const role      = sessionStorage.getItem('role') || ''
  const token     = getToken()
  const [menuOpen, setMenuOpen] = useState(false)

  let userName = 'User'
  try {
    const payload = JSON.parse(atob(token!.split('.')[1]))
    userName = payload.name || payload.email?.split('@')[0] || 'User'
  } catch {}

  const badge = ROLE_BADGES[role]

  const handleLogout = async () => {
    try { await api.post('/auth/logout') } catch {}
    clearToken()
    sessionStorage.clear()
    navigate('/login')
  }

  const navItems = [
    { path: '/dashboard',     label: 'Dashboard',   show: true },
    { path: '/questionnaire', label: 'Assessment',  show: true },
    { path: '/crossmap',      label: 'Cross-Map',   show: true },
    { path: '/history',       label: 'History',     show: true },
    { path: '/timeline',      label: 'Timeline',    show: true },
    { path: '/diff',          label: 'Policy Diff', show: role === 'auditor' || role === 'org_admin' || role === 'super_admin' },
    { path: '/remediation',   label: 'Remediation', show: true },
    { path: '/heatmap',       label: 'Risk Map',    show: true },
    { path: '/schedule',      label: 'Schedules',   show: role === 'org_admin' || role === 'super_admin' || role === 'auditor' },
    { path: '/users',         label: 'Team',        show: role === 'org_admin' || role === 'super_admin' },
    { path: '/admin',         label: 'Admin',       show: role === 'super_admin' },
  ]

  const navLink = (path: string, label: string, mobile = false) => {
    const active = location.pathname === path
    const isAdmin = path === '/admin'
    return (
      <button key={path} onClick={() => { navigate(path); setMenuOpen(false) }}
        className={`text-sm transition px-3 py-1.5 rounded-lg ${mobile ? 'w-full text-left' : ''} ${
          active ? 'bg-slate-700 text-white font-semibold' :
          isAdmin ? 'text-red-400 hover:text-red-300 hover:bg-slate-800' :
          'text-slate-400 hover:text-white hover:bg-slate-800'
        }`}>
        {label}
      </button>
    )
  }

  return (
    <nav className="bg-slate-900 text-white shadow-lg">
      <div className="px-4 md:px-6 py-3 flex justify-between items-center">
        <div className="flex items-center gap-6">
          <button onClick={() => navigate('/dashboard')} className="flex items-center gap-1">
            <span className="font-bold text-lg tracking-tight">ACGA</span>
            <span className="text-blue-400 font-bold text-lg"> v4.0</span>
          </button>
          <div className="hidden md:flex items-center gap-1">
            {navItems.filter(i => i.show).map(i => navLink(i.path, i.label))}
          </div>
        </div>

        <div className="flex items-center gap-3">
          {badge && (
            <span className={`hidden md:block text-xs px-2 py-1 rounded-full font-semibold ${badge.color}`}>
              {badge.label}
            </span>
          )}
          <span className="hidden md:block text-sm text-slate-300 capitalize">{userName}</span>
          <button onClick={handleLogout}
            className="hidden md:block text-xs bg-slate-700 hover:bg-slate-600 px-3 py-1.5 rounded-lg transition">
            Logout
          </button>
          <button onClick={() => setMenuOpen(!menuOpen)}
            className="md:hidden p-2 rounded-lg hover:bg-slate-700 transition">
            <div className="space-y-1">
              <span className={`block w-5 h-0.5 bg-white transition-transform ${menuOpen ? 'rotate-45 translate-y-1.5' : ''}`} />
              <span className={`block w-5 h-0.5 bg-white transition-opacity ${menuOpen ? 'opacity-0' : ''}`} />
              <span className={`block w-5 h-0.5 bg-white transition-transform ${menuOpen ? '-rotate-45 -translate-y-1.5' : ''}`} />
            </div>
          </button>
        </div>
      </div>

      {menuOpen && (
        <div className="md:hidden px-4 pb-4 space-y-1 border-t border-slate-700 pt-3">
          {navItems.filter(i => i.show).map(i => navLink(i.path, i.label, true))}
          <div className="flex items-center justify-between pt-2 border-t border-slate-700 mt-2">
            <div className="flex items-center gap-2">
              {badge && <span className={`text-xs px-2 py-1 rounded-full font-semibold ${badge.color}`}>{badge.label}</span>}
              <span className="text-sm text-slate-300 capitalize">{userName}</span>
            </div>
            <button onClick={handleLogout}
              className="text-xs bg-slate-700 hover:bg-slate-600 px-3 py-1.5 rounded-lg transition">
              Logout
            </button>
          </div>
        </div>
      )}
    </nav>
  )
}
