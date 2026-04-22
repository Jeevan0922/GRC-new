import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { getToken } from '../api/client'
import Navbar from '../components/Navbar'

interface OrgUser {
  user_id: number
  email: string
  full_name: string
  role: string
  is_active: boolean
  created_at: string
}

const ROLE_COLORS: Record<string, string> = {
  org_admin:   'bg-purple-100 text-purple-700',
  auditor:     'bg-blue-100 text-blue-700',
  viewer:      'bg-slate-100 text-slate-600',
  super_admin: 'bg-red-100 text-red-700',
}

const ROLE_ICONS: Record<string, string> = {
  org_admin:   '🟣',
  auditor:     '🔵',
  viewer:      '⚪',
  super_admin: '🔴',
}

export default function Users() {
  const [users, setUsers] = useState<OrgUser[]>([])
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ email: '', full_name: '', password: '', role: 'auditor' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const currentRole = sessionStorage.getItem('role')

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    if (currentRole !== 'org_admin' && currentRole !== 'super_admin') { navigate('/dashboard'); return }
    api.get('/api/v1/org/users').then(res => setUsers(res.data)).catch(() => {})
  }, [])

  const handleCreate = async () => {
    setLoading(true); setError('')
    try {
      const res = await api.post('/api/v1/org/users', form)
      setUsers(prev => [...prev, { ...res.data, is_active: true, created_at: new Date().toISOString() }])
      setShowForm(false)
      setForm({ email: '', full_name: '', password: '', role: 'auditor' })
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Failed to create user')
    } finally {
      setLoading(false)
    }
  }

  const handleRoleChange = async (userId: number, role: string) => {
    await api.patch(`/api/v1/org/users/${userId}`, { role })
    setUsers(prev => prev.map(u => u.user_id === userId ? { ...u, role } : u))
  }

  const handleDeactivate = async (userId: number, isActive: boolean) => {
    await api.patch(`/api/v1/org/users/${userId}`, { is_active: !isActive })
    setUsers(prev => prev.map(u => u.user_id === userId ? { ...u, is_active: !isActive } : u))
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <div className="max-w-5xl mx-auto px-6 py-8">
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-2xl font-bold text-slate-800">Team Members</h2>
          <button onClick={() => setShowForm(!showForm)}
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-semibold text-sm transition">
            + Add User
          </button>
        </div>

        {/* Add User Form */}
        {showForm && (
          <div className="bg-white rounded-2xl shadow p-6 mb-6">
            <h3 className="text-lg font-bold text-slate-800 mb-4">Add New Team Member</h3>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Full Name</label>
                <input type="text" value={form.full_name} onChange={e => setForm({...form, full_name: e.target.value})}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="John Smith" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Email</label>
                <input type="email" value={form.email} onChange={e => setForm({...form, email: e.target.value})}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="john@company.com" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Password</label>
                <input type="password" value={form.password} onChange={e => setForm({...form, password: e.target.value})}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="••••••••" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Role</label>
                <select value={form.role} onChange={e => setForm({...form, role: e.target.value})}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500">
                  <option value="auditor">🔵 Auditor</option>
                  <option value="viewer">⚪ Viewer</option>
                  <option value="org_admin">🟣 Org Admin</option>
                </select>
              </div>
            </div>
            {error && <p className="text-red-500 text-sm mt-2">{error}</p>}
            <div className="flex gap-3 mt-4">
              <button onClick={handleCreate} disabled={loading}
                className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg font-semibold transition disabled:opacity-50">
                {loading ? 'Creating...' : 'Create User'}
              </button>
              <button onClick={() => setShowForm(false)}
                className="bg-slate-200 hover:bg-slate-300 text-slate-700 px-6 py-2 rounded-lg font-semibold transition">
                Cancel
              </button>
            </div>
          </div>
        )}

        {/* Users Table */}
        <div className="bg-white rounded-2xl shadow overflow-hidden">
          <table className="w-full">
            <thead className="bg-slate-800 text-white text-sm">
              <tr>
                <th className="px-4 py-3 text-left">Name</th>
                <th className="px-4 py-3 text-left">Email</th>
                <th className="px-4 py-3 text-left">Role</th>
                <th className="px-4 py-3 text-center">Status</th>
                <th className="px-4 py-3 text-left">Joined</th>
                <th className="px-4 py-3 text-center">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map(u => (
                <tr key={u.user_id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-slate-800">{u.full_name || '—'}</td>
                  <td className="px-4 py-3 text-sm text-slate-600">{u.email}</td>
                  <td className="px-4 py-3">
                    <span className={`text-xs px-2 py-1 rounded-full font-semibold ${ROLE_COLORS[u.role] || ''}`}>
                      {ROLE_ICONS[u.role]} {u.role}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-center">
                    <span className={`text-xs px-2 py-1 rounded-full font-semibold ${u.is_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                      {u.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-sm text-slate-500">
                    {u.created_at ? new Date(u.created_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '—'}
                  </td>
                  <td className="px-4 py-3 text-center">
                    <div className="flex items-center justify-center gap-2">
                      <select value={u.role}
                        onChange={e => handleRoleChange(u.user_id, e.target.value)}
                        className="text-xs border border-slate-300 rounded px-2 py-1">
                        <option value="auditor">Auditor</option>
                        <option value="viewer">Viewer</option>
                        <option value="org_admin">Org Admin</option>
                      </select>
                      <button onClick={() => handleDeactivate(u.user_id, u.is_active)}
                        className={`text-xs px-2 py-1 rounded font-semibold transition ${u.is_active ? 'bg-red-100 text-red-700 hover:bg-red-200' : 'bg-green-100 text-green-700 hover:bg-green-200'}`}>
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
