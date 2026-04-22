import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { getToken } from '../api/client'
import Navbar from '../components/Navbar'

interface Stats {
  total_organisations: number
  total_users: number
  total_audits: number
  total_evidence: number
  active_users: number
}

interface OrgRow {
  org_id: number
  name: string
  industry: string
  is_active: boolean
  user_count: number
  audit_count: number
  created_at: string
}

interface UserRow {
  user_id: number
  email: string
  full_name: string
  role: string
  org_name: string
  is_active: boolean
}

interface AuditRow {
  audit_id: number
  organisation_name: string
  framework: string
  filename: string
  audit_type: string
  compliance_percentage: number
  status: string
  created_at: string
}

const ROLE_COLORS: Record<string, string> = {
  org_admin:   'bg-purple-100 text-purple-700',
  auditor:     'bg-blue-100 text-blue-700',
  viewer:      'bg-slate-100 text-slate-600',
  super_admin: 'bg-red-100 text-red-700',
}

export default function AdminPanel() {
  const [stats, setStats]   = useState<Stats | null>(null)
  const [orgs, setOrgs]     = useState<OrgRow[]>([])
  const [users, setUsers]   = useState<UserRow[]>([])
  const [audits, setAudits] = useState<AuditRow[]>([])
  const [tab, setTab]       = useState<'orgs' | 'users' | 'audits'>('orgs')
  const navigate = useNavigate()

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    if (sessionStorage.getItem('role') !== 'super_admin') { navigate('/dashboard'); return }
    Promise.all([
      api.get('/api/v1/admin/stats'),
      api.get('/api/v1/admin/orgs'),
      api.get('/api/v1/admin/users'),
      api.get('/api/v1/admin/audits'),
    ]).then(([s, o, u, a]) => {
      setStats(s.data); setOrgs(o.data); setUsers(u.data); setAudits(a.data)
    }).catch(() => {})
  }, [])

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <div className="max-w-6xl mx-auto px-6 py-8">
        <h2 className="text-2xl font-bold text-slate-800 mb-6">Platform Administration</h2>

        {/* Stats */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
            {[
              { label: 'Organisations', value: stats.total_organisations, color: 'text-blue-600' },
              { label: 'Total Users', value: stats.total_users, color: 'text-purple-600' },
              { label: 'Active Users', value: stats.active_users, color: 'text-green-600' },
              { label: 'Total Audits', value: stats.total_audits, color: 'text-orange-600' },
              { label: 'Evidence Files', value: stats.total_evidence, color: 'text-slate-600' },
            ].map(s => (
              <div key={s.label} className="bg-white rounded-2xl shadow p-5 text-center">
                <p className={`text-3xl font-bold ${s.color}`}>{s.value}</p>
                <p className="text-slate-500 text-sm mt-1">{s.label}</p>
              </div>
            ))}
          </div>
        )}

        {/* Tabs */}
        <div className="flex gap-2 mb-4">
          {(['orgs', 'users', 'audits'] as const).map(t => (
            <button key={t} onClick={() => setTab(t)}
              className={`px-4 py-2 rounded-lg text-sm font-semibold transition ${tab === t ? 'bg-slate-800 text-white' : 'bg-white text-slate-600 border border-slate-300 hover:bg-slate-50'}`}>
              {t === 'orgs' ? 'Organisations' : t === 'users' ? 'All Users' : 'All Audits'}
            </button>
          ))}
        </div>

        {/* Organisations */}
        {tab === 'orgs' && (
          <div className="bg-white rounded-2xl shadow overflow-hidden">
            <table className="w-full">
              <thead className="bg-slate-800 text-white text-sm">
                <tr>
                  <th className="px-4 py-3 text-left">Organisation</th>
                  <th className="px-4 py-3 text-left">Industry</th>
                  <th className="px-4 py-3 text-center">Users</th>
                  <th className="px-4 py-3 text-center">Audits</th>
                  <th className="px-4 py-3 text-center">Status</th>
                  <th className="px-4 py-3 text-left">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {orgs.map(o => (
                  <tr key={o.org_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-800">{o.name}</td>
                    <td className="px-4 py-3 text-sm text-slate-600">{o.industry || '—'}</td>
                    <td className="px-4 py-3 text-center text-sm">{o.user_count}</td>
                    <td className="px-4 py-3 text-center text-sm">{o.audit_count}</td>
                    <td className="px-4 py-3 text-center">
                      <span className={`text-xs px-2 py-1 rounded-full font-semibold ${o.is_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                        {o.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-500">
                      {o.created_at ? new Date(o.created_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Users */}
        {tab === 'users' && (
          <div className="bg-white rounded-2xl shadow overflow-hidden">
            <table className="w-full">
              <thead className="bg-slate-800 text-white text-sm">
                <tr>
                  <th className="px-4 py-3 text-left">Name</th>
                  <th className="px-4 py-3 text-left">Email</th>
                  <th className="px-4 py-3 text-left">Role</th>
                  <th className="px-4 py-3 text-left">Organisation</th>
                  <th className="px-4 py-3 text-center">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map(u => (
                  <tr key={u.user_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-800">{u.full_name || '—'}</td>
                    <td className="px-4 py-3 text-sm text-slate-600">{u.email}</td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-1 rounded-full font-semibold ${ROLE_COLORS[u.role] || ''}`}>{u.role}</span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600">{u.org_name || '—'}</td>
                    <td className="px-4 py-3 text-center">
                      <span className={`text-xs px-2 py-1 rounded-full font-semibold ${u.is_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                        {u.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Audits */}
        {tab === 'audits' && (
          <div className="bg-white rounded-2xl shadow overflow-hidden">
            <table className="w-full">
              <thead className="bg-slate-800 text-white text-sm">
                <tr>
                  <th className="px-4 py-3 text-left">Organisation</th>
                  <th className="px-4 py-3 text-left">Framework</th>
                  <th className="px-4 py-3 text-left">File</th>
                  <th className="px-4 py-3 text-left">Type</th>
                  <th className="px-4 py-3 text-center">Score</th>
                  <th className="px-4 py-3 text-left">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {audits.map(a => (
                  <tr key={a.audit_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-slate-800">{a.organisation_name}</td>
                    <td className="px-4 py-3">
                      <span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-full font-semibold">{a.framework}</span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-500 max-w-xs truncate">{a.filename}</td>
                    <td className="px-4 py-3 text-xs text-slate-500">{a.audit_type}</td>
                    <td className="px-4 py-3 text-center">
                      <span className={`font-bold text-sm ${a.compliance_percentage >= 75 ? 'text-green-600' : a.compliance_percentage >= 40 ? 'text-yellow-600' : 'text-red-600'}`}>
                        {a.compliance_percentage.toFixed(1)}%
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-500">
                      {a.created_at ? new Date(a.created_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' }) : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
