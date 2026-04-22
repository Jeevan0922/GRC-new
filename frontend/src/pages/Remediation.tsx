import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { getToken } from '../api/client'
import Navbar from '../components/Navbar'
import { SkeletonRow } from '../components/Skeleton'

interface Assignee { user_id: number; full_name: string; email: string }
interface Task {
  id: number
  control_id: string
  framework: string
  title: string
  severity: string
  status: string
  priority: string
  notes: string | null
  due_date: string | null
  resolved_at: string | null
  created_at: string
  assigned_to: Assignee | null
  overdue: boolean
}
interface Stats {
  total: number; open: number; in_progress: number
  resolved: number; wont_fix: number; overdue: number; critical_open: number
}
interface OrgUser { user_id: number; full_name: string; email: string }

const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: 'bg-red-100 text-red-700',
  HIGH:     'bg-orange-100 text-orange-700',
  MEDIUM:   'bg-yellow-100 text-yellow-700',
  LOW:      'bg-green-100 text-green-700',
}
const PRIORITY_COLORS: Record<string, string> = {
  HIGH:   'text-red-600 font-bold',
  MEDIUM: 'text-yellow-600 font-semibold',
  LOW:    'text-slate-500',
}
const STATUS_COLS = [
  { key: 'OPEN',        label: 'Open',        color: 'border-red-400',    bg: 'bg-red-50' },
  { key: 'IN_PROGRESS', label: 'In Progress', color: 'border-yellow-400', bg: 'bg-yellow-50' },
  { key: 'RESOLVED',    label: 'Resolved',    color: 'border-green-400',  bg: 'bg-green-50' },
  { key: 'WONT_FIX',   label: "Won't Fix",   color: 'border-slate-400',  bg: 'bg-slate-50' },
]

export default function Remediation() {
  const [tasks, setTasks]       = useState<Task[]>([])
  const [stats, setStats]       = useState<Stats | null>(null)
  const [users, setUsers]       = useState<OrgUser[]>([])
  const [loading, setLoading]   = useState(true)
  const [bulkAuditId, setBulkAuditId] = useState('')
  const [bulkMsg, setBulkMsg]   = useState('')
  const [filterFw, setFilterFw] = useState('ALL')
  const [filterSev, setFilterSev] = useState('ALL')
  const [editTask, setEditTask] = useState<Task | null>(null)
  const navigate = useNavigate()
  const role = sessionStorage.getItem('role') || ''
  const canEdit = ['auditor', 'org_admin', 'super_admin'].includes(role)

  const load = async () => {
    setLoading(true)
    const params = new URLSearchParams()
    if (filterFw !== 'ALL')  params.set('framework', filterFw)
    if (filterSev !== 'ALL') params.set('severity', filterSev)
    const [t, s] = await Promise.all([
      api.get(`/api/v1/remediation?${params}`),
      api.get('/api/v1/remediation/stats'),
    ])
    setTasks(t.data)
    setStats(s.data)
    setLoading(false)
  }

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    api.get('/api/v1/org/users').then(r => setUsers(r.data)).catch(() => {})
    load()
  }, [filterFw, filterSev])

  const updateStatus = async (id: number, status: string) => {
    await api.patch(`/api/v1/remediation/${id}`, { status })
    setTasks(prev => prev.map(t => t.id === id ? { ...t, status } : t))
    load()
  }

  const updateAssignee = async (id: number, assigned_to: number | null) => {
    await api.patch(`/api/v1/remediation/${id}`, { assigned_to })
    load()
  }

  const saveEdit = async () => {
    if (!editTask) return
    await api.patch(`/api/v1/remediation/${editTask.id}`, {
      notes:    editTask.notes,
      due_date: editTask.due_date,
      priority: editTask.priority,
    })
    setEditTask(null)
    load()
  }

  const handleBulkCreate = async () => {
    if (!bulkAuditId) return
    setBulkMsg('')
    try {
      const res = await api.post(`/api/v1/remediation/bulk-create?audit_id=${bulkAuditId}`)
      setBulkMsg(`✅ Created ${res.data.created} new tasks from audit #${bulkAuditId}`)
      load()
    } catch (e: any) {
      setBulkMsg(`❌ ${e.response?.data?.detail || 'Failed'}`)
    }
  }

  const tasksByStatus = (status: string) => tasks.filter(t => t.status === status)

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <div className="max-w-7xl mx-auto px-4 md:px-6 py-8">
        <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
          <div>
            <h2 className="text-2xl font-bold text-slate-800">Remediation Tracker</h2>
            <p className="text-slate-500 text-sm mt-1">Assign and track gap remediation tasks across your team.</p>
          </div>
          {/* Bulk create from audit */}
          {canEdit && (
            <div className="flex items-center gap-2">
              <input type="number" placeholder="Audit ID" value={bulkAuditId}
                onChange={e => setBulkAuditId(e.target.value)}
                className="border border-slate-300 rounded-lg px-3 py-2 text-sm w-28 focus:outline-none focus:ring-2 focus:ring-blue-500" />
              <button onClick={handleBulkCreate}
                className="bg-blue-600 hover:bg-blue-700 text-white text-sm px-4 py-2 rounded-lg font-semibold transition">
                Import from Audit
              </button>
            </div>
          )}
        </div>

        {bulkMsg && (
          <div className={`mb-4 px-4 py-2 rounded-lg text-sm font-medium ${bulkMsg.startsWith('✅') ? 'bg-green-50 text-green-700 border border-green-200' : 'bg-red-50 text-red-700 border border-red-200'}`}>
            {bulkMsg}
          </div>
        )}

        {/* Stats */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3 mb-6">
            {[
              { label: 'Total',         value: stats.total,         color: 'text-slate-700' },
              { label: 'Open',          value: stats.open,          color: 'text-red-600' },
              { label: 'In Progress',   value: stats.in_progress,   color: 'text-yellow-600' },
              { label: 'Resolved',      value: stats.resolved,      color: 'text-green-600' },
              { label: "Won't Fix",     value: stats.wont_fix,      color: 'text-slate-500' },
              { label: 'Overdue',       value: stats.overdue,       color: 'text-red-700' },
              { label: 'Critical Open', value: stats.critical_open, color: 'text-red-800' },
            ].map(s => (
              <div key={s.label} className="bg-white rounded-xl shadow p-4 text-center border border-slate-100">
                <p className={`text-2xl font-bold ${s.color}`}>{s.value}</p>
                <p className="text-slate-500 text-xs mt-1">{s.label}</p>
              </div>
            ))}
          </div>
        )}

        {/* Filters */}
        <div className="flex gap-2 mb-6 flex-wrap">
          {['ALL', 'DPDP', 'SOC2', 'GDPR'].map(fw => (
            <button key={fw} onClick={() => setFilterFw(fw)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${filterFw === fw ? 'bg-slate-800 text-white' : 'bg-white border border-slate-300 text-slate-600 hover:bg-slate-50'}`}>
              {fw}
            </button>
          ))}
          <span className="w-px bg-slate-300 mx-1" />
          {['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(sev => (
            <button key={sev} onClick={() => setFilterSev(sev)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${filterSev === sev ? 'bg-slate-800 text-white' : 'bg-white border border-slate-300 text-slate-600 hover:bg-slate-50'}`}>
              {sev}
            </button>
          ))}
        </div>

        {loading ? (
          <div className="bg-white rounded-2xl shadow overflow-hidden">
            {[...Array(5)].map((_, i) => <SkeletonRow key={i} />)}
          </div>
        ) : tasks.length === 0 ? (
          <div className="text-center py-20">
            <div className="text-6xl mb-4">✅</div>
            <h3 className="text-xl font-bold text-slate-700 mb-2">No Tasks Yet</h3>
            <p className="text-slate-500 text-sm">Import tasks from an audit using the "Import from Audit" button above.</p>
          </div>
        ) : (
          /* Kanban columns */
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
            {STATUS_COLS.map(col => (
              <div key={col.key} className={`rounded-2xl border-t-4 ${col.color} ${col.bg} p-4`}>
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-bold text-slate-700 text-sm">{col.label}</h3>
                  <span className="bg-white text-slate-600 text-xs px-2 py-0.5 rounded-full font-semibold shadow-sm">
                    {tasksByStatus(col.key).length}
                  </span>
                </div>
                <div className="space-y-3">
                  {tasksByStatus(col.key).map(task => (
                    <div key={task.id} className="bg-white rounded-xl shadow-sm p-4 border border-slate-100">
                      {/* Header */}
                      <div className="flex items-start justify-between gap-2 mb-2">
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-1.5 mb-1 flex-wrap">
                            <span className="font-mono text-xs text-slate-400">{task.control_id}</span>
                            <span className={`text-xs px-1.5 py-0.5 rounded-full font-semibold ${SEVERITY_COLORS[task.severity] || ''}`}>
                              {task.severity}
                            </span>
                            {task.overdue && (
                              <span className="text-xs bg-red-100 text-red-700 px-1.5 py-0.5 rounded-full font-semibold">⚠ Overdue</span>
                            )}
                          </div>
                          <p className="text-sm font-semibold text-slate-800 leading-tight">{task.title}</p>
                        </div>
                      </div>

                      {/* Priority + Due */}
                      <div className="flex items-center gap-3 text-xs mb-3">
                        <span className={PRIORITY_COLORS[task.priority]}>{task.priority}</span>
                        {task.due_date && (
                          <span className={`${task.overdue ? 'text-red-600 font-semibold' : 'text-slate-500'}`}>
                            📅 {new Date(task.due_date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' })}
                          </span>
                        )}
                        <span className="text-xs bg-blue-50 text-blue-600 px-1.5 py-0.5 rounded font-medium">{task.framework}</span>
                      </div>

                      {/* Assignee */}
                      {canEdit ? (
                        <select
                          value={task.assigned_to?.user_id ?? ''}
                          onChange={e => updateAssignee(task.id, e.target.value ? Number(e.target.value) : null)}
                          className="w-full text-xs border border-slate-200 rounded-lg px-2 py-1.5 mb-3 focus:outline-none focus:ring-1 focus:ring-blue-400">
                          <option value="">Unassigned</option>
                          {users.map(u => (
                            <option key={u.user_id} value={u.user_id}>{u.full_name || u.email}</option>
                          ))}
                        </select>
                      ) : task.assigned_to ? (
                        <p className="text-xs text-slate-500 mb-3">👤 {task.assigned_to.full_name}</p>
                      ) : (
                        <p className="text-xs text-slate-400 mb-3">Unassigned</p>
                      )}

                      {/* Notes */}
                      {task.notes && (
                        <p className="text-xs text-slate-500 italic mb-3 line-clamp-2">"{task.notes}"</p>
                      )}

                      {/* Actions */}
                      {canEdit && (
                        <div className="flex gap-1.5 flex-wrap">
                          {col.key !== 'IN_PROGRESS' && col.key !== 'RESOLVED' && col.key !== 'WONT_FIX' && (
                            <button onClick={() => updateStatus(task.id, 'IN_PROGRESS')}
                              className="text-xs bg-yellow-100 text-yellow-700 px-2 py-1 rounded-lg hover:bg-yellow-200 transition font-medium">
                              Start
                            </button>
                          )}
                          {col.key !== 'RESOLVED' && (
                            <button onClick={() => updateStatus(task.id, 'RESOLVED')}
                              className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded-lg hover:bg-green-200 transition font-medium">
                              Resolve
                            </button>
                          )}
                          {col.key === 'RESOLVED' && (
                            <button onClick={() => updateStatus(task.id, 'OPEN')}
                              className="text-xs bg-slate-100 text-slate-600 px-2 py-1 rounded-lg hover:bg-slate-200 transition font-medium">
                              Reopen
                            </button>
                          )}
                          {col.key !== 'WONT_FIX' && (
                            <button onClick={() => updateStatus(task.id, 'WONT_FIX')}
                              className="text-xs bg-slate-100 text-slate-500 px-2 py-1 rounded-lg hover:bg-slate-200 transition font-medium">
                              Won't Fix
                            </button>
                          )}
                          <button onClick={() => setEditTask({ ...task })}
                            className="text-xs bg-blue-50 text-blue-600 px-2 py-1 rounded-lg hover:bg-blue-100 transition font-medium">
                            Edit
                          </button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Edit modal */}
      {editTask && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 px-4">
          <div className="bg-white rounded-2xl shadow-2xl p-6 w-full max-w-md">
            <h3 className="text-lg font-bold text-slate-800 mb-4">Edit Task — {editTask.control_id}</h3>
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Priority</label>
                <select value={editTask.priority}
                  onChange={e => setEditTask({ ...editTask, priority: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                  <option value="HIGH">High</option>
                  <option value="MEDIUM">Medium</option>
                  <option value="LOW">Low</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Due Date</label>
                <input type="date" value={editTask.due_date || ''}
                  onChange={e => setEditTask({ ...editTask, due_date: e.target.value || null })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Notes</label>
                <textarea value={editTask.notes || ''} rows={3}
                  onChange={e => setEditTask({ ...editTask, notes: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
                  placeholder="Add context or instructions..." />
              </div>
            </div>
            <div className="flex gap-3 mt-5">
              <button onClick={saveEdit}
                className="flex-1 bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 rounded-lg transition text-sm">
                Save
              </button>
              <button onClick={() => setEditTask(null)}
                className="flex-1 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold py-2 rounded-lg transition text-sm">
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
