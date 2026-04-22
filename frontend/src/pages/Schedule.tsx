import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { getToken } from '../api/client'
import Navbar from '../components/Navbar'

interface Schedule {
  id: number
  framework: string
  label: string
  frequency_days: number
  frequency_label: string
  next_run: string
  last_run: string | null
  is_active: boolean
  notify_email: string | null
  days_until: number | null
  overdue: boolean
  due_soon: boolean
  created_at: string
}

const FW_COLORS: Record<string, string> = {
  DPDP: 'bg-blue-100 text-blue-700',
  SOC2: 'bg-green-100 text-green-700',
  GDPR: 'bg-purple-100 text-purple-700',
}

const FREQ_OPTIONS = [
  { value: 30,  label: 'Monthly (30 days)' },
  { value: 90,  label: 'Quarterly (90 days)' },
  { value: 180, label: 'Semi-Annual (180 days)' },
  { value: 365, label: 'Annual (365 days)' },
]

const today = new Date().toISOString().split('T')[0]

export default function Schedule() {
  const [schedules, setSchedules] = useState<Schedule[]>([])
  const [alerts, setAlerts]       = useState<{ overdue: Schedule[]; due_soon: Schedule[] }>({ overdue: [], due_soon: [] })
  const [loading, setLoading]     = useState(true)
  const [showForm, setShowForm]   = useState(false)
  const [form, setForm] = useState({
    framework: 'DPDP', label: '', frequency_days: 90,
    next_run: today, notify_email: '',
  })
  const [saving, setSaving] = useState(false)
  const [editId, setEditId] = useState<number | null>(null)
  const navigate = useNavigate()
  const role = sessionStorage.getItem('role') || ''
  const canManage = ['org_admin', 'super_admin'].includes(role)

  const load = async () => {
    setLoading(true)
    const [s, a] = await Promise.all([
      api.get('/api/v1/schedules'),
      api.get('/api/v1/schedules/alerts'),
    ])
    setSchedules(s.data)
    setAlerts(a.data)
    setLoading(false)
  }

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    load()
  }, [])

  const handleSave = async () => {
    if (!form.label || !form.next_run) return
    setSaving(true)
    try {
      const payload = { ...form, notify_email: form.notify_email || null }
      if (editId) {
        await api.patch(`/api/v1/schedules/${editId}`, payload)
      } else {
        await api.post('/api/v1/schedules', payload)
      }
      setShowForm(false)
      setEditId(null)
      setForm({ framework: 'DPDP', label: '', frequency_days: 90, next_run: today, notify_email: '' })
      load()
    } finally {
      setSaving(false)
    }
  }

  const handleMarkRun = async (id: number) => {
    await api.post(`/api/v1/schedules/${id}/mark-run`)
    load()
  }

  const handleToggle = async (s: Schedule) => {
    await api.patch(`/api/v1/schedules/${s.id}`, { is_active: !s.is_active })
    load()
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this schedule?')) return
    await api.delete(`/api/v1/schedules/${id}`)
    load()
  }

  const startEdit = (s: Schedule) => {
    setForm({
      framework: s.framework,
      label: s.label,
      frequency_days: s.frequency_days,
      next_run: s.next_run,
      notify_email: s.notify_email || '',
    })
    setEditId(s.id)
    setShowForm(true)
  }

  const countdownLabel = (s: Schedule) => {
    if (s.days_until === null) return '—'
    if (s.days_until < 0)  return `${Math.abs(s.days_until)}d overdue`
    if (s.days_until === 0) return 'Due today'
    return `${s.days_until}d remaining`
  }

  const countdownColor = (s: Schedule) => {
    if (!s.is_active) return 'text-slate-400'
    if (s.overdue)    return 'text-red-600 font-bold'
    if (s.due_soon)   return 'text-orange-600 font-semibold'
    return 'text-green-600 font-semibold'
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <div className="max-w-5xl mx-auto px-4 md:px-6 py-8">
        <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
          <div>
            <h2 className="text-2xl font-bold text-slate-800">Audit Schedules</h2>
            <p className="text-slate-500 text-sm mt-1">Set recurring audit reminders and track upcoming re-audits.</p>
          </div>
          {canManage && (
            <button onClick={() => { setShowForm(!showForm); setEditId(null); setForm({ framework: 'DPDP', label: '', frequency_days: 90, next_run: today, notify_email: '' }) }}
              className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-semibold text-sm transition">
              + New Schedule
            </button>
          )}
        </div>

        {/* Alert banners */}
        {alerts.overdue.length > 0 && (
          <div className="bg-red-50 border border-red-200 rounded-2xl p-4 mb-4">
            <p className="text-sm font-bold text-red-700 mb-2">🚨 Overdue Audits ({alerts.overdue.length})</p>
            <div className="flex flex-wrap gap-2">
              {alerts.overdue.map(s => (
                <span key={s.id} className="text-xs bg-red-100 text-red-700 px-3 py-1 rounded-full font-semibold">
                  {s.label} — {s.framework} ({Math.abs(s.days_until!)}d overdue)
                </span>
              ))}
            </div>
          </div>
        )}
        {alerts.due_soon.length > 0 && (
          <div className="bg-orange-50 border border-orange-200 rounded-2xl p-4 mb-6">
            <p className="text-sm font-bold text-orange-700 mb-2">⏰ Due Within 7 Days ({alerts.due_soon.length})</p>
            <div className="flex flex-wrap gap-2">
              {alerts.due_soon.map(s => (
                <span key={s.id} className="text-xs bg-orange-100 text-orange-700 px-3 py-1 rounded-full font-semibold">
                  {s.label} — {s.framework} ({s.days_until === 0 ? 'today' : `${s.days_until}d`})
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Create / Edit form */}
        {showForm && canManage && (
          <div className="bg-white rounded-2xl shadow p-6 mb-6 border border-slate-100">
            <h3 className="text-lg font-bold text-slate-800 mb-4">{editId ? 'Edit Schedule' : 'New Schedule'}</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Label</label>
                <input type="text" value={form.label} onChange={e => setForm({ ...form, label: e.target.value })}
                  placeholder="e.g. Quarterly DPDP Review"
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Framework</label>
                <select value={form.framework} onChange={e => setForm({ ...form, framework: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                  <option value="DPDP">DPDP Act 2023</option>
                  <option value="SOC2">SOC 2 Type II</option>
                  <option value="GDPR">GDPR (EU 2016/679)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Frequency</label>
                <select value={form.frequency_days} onChange={e => setForm({ ...form, frequency_days: Number(e.target.value) })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                  {FREQ_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Next Run Date</label>
                <input type="date" value={form.next_run} onChange={e => setForm({ ...form, next_run: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
              </div>
              <div className="md:col-span-2">
                <label className="block text-xs font-medium text-slate-600 mb-1">Reminder Email (optional)</label>
                <input type="email" value={form.notify_email} onChange={e => setForm({ ...form, notify_email: e.target.value })}
                  placeholder="compliance@company.com"
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
              </div>
            </div>
            <div className="flex gap-3 mt-4">
              <button onClick={handleSave} disabled={saving}
                className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg font-semibold text-sm transition disabled:opacity-50">
                {saving ? 'Saving...' : editId ? 'Update' : 'Create Schedule'}
              </button>
              <button onClick={() => { setShowForm(false); setEditId(null) }}
                className="bg-slate-100 hover:bg-slate-200 text-slate-700 px-6 py-2 rounded-lg font-semibold text-sm transition">
                Cancel
              </button>
            </div>
          </div>
        )}

        {/* Schedules list */}
        {loading ? (
          <div className="bg-white rounded-2xl shadow p-8 text-center text-slate-400">Loading schedules...</div>
        ) : schedules.length === 0 ? (
          <div className="text-center py-20">
            <div className="text-6xl mb-4">📅</div>
            <h3 className="text-xl font-bold text-slate-700 mb-2">No Schedules Yet</h3>
            <p className="text-slate-500 text-sm">Create a schedule to get reminders for upcoming re-audits.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {schedules.map(s => (
              <div key={s.id} className={`bg-white rounded-2xl shadow border ${s.overdue ? 'border-red-200' : s.due_soon ? 'border-orange-200' : 'border-slate-100'} p-5`}>
                <div className="flex items-start justify-between gap-4 flex-wrap">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1 flex-wrap">
                      <span className={`text-xs px-2 py-1 rounded-full font-semibold ${FW_COLORS[s.framework] || 'bg-slate-100 text-slate-600'}`}>{s.framework}</span>
                      <span className="text-xs bg-slate-100 text-slate-600 px-2 py-1 rounded-full font-semibold">{s.frequency_label}</span>
                      {!s.is_active && <span className="text-xs bg-slate-200 text-slate-500 px-2 py-1 rounded-full">Paused</span>}
                      {s.overdue  && <span className="text-xs bg-red-100 text-red-700 px-2 py-1 rounded-full font-bold">🚨 Overdue</span>}
                      {s.due_soon && !s.overdue && <span className="text-xs bg-orange-100 text-orange-700 px-2 py-1 rounded-full font-bold">⏰ Due Soon</span>}
                    </div>
                    <h3 className="font-bold text-slate-800">{s.label}</h3>
                    <div className="flex items-center gap-4 mt-2 text-xs text-slate-500 flex-wrap">
                      <span>Next: <span className="font-semibold text-slate-700">{new Date(s.next_run).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}</span></span>
                      {s.last_run && <span>Last run: {new Date(s.last_run).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}</span>}
                      {s.notify_email && <span>📧 {s.notify_email}</span>}
                    </div>
                  </div>

                  {/* Countdown */}
                  <div className="text-right flex-shrink-0">
                    <p className={`text-2xl font-bold ${countdownColor(s)}`}>{countdownLabel(s)}</p>
                    <div className="flex items-center gap-2 mt-2 justify-end flex-wrap">
                      <button onClick={() => handleMarkRun(s.id)}
                        className="text-xs bg-green-100 text-green-700 hover:bg-green-200 px-3 py-1.5 rounded-lg font-semibold transition">
                        ✓ Mark Run
                      </button>
                      {canManage && (
                        <>
                          <button onClick={() => startEdit(s)}
                            className="text-xs bg-blue-50 text-blue-600 hover:bg-blue-100 px-3 py-1.5 rounded-lg font-semibold transition">
                            Edit
                          </button>
                          <button onClick={() => handleToggle(s)}
                            className="text-xs bg-slate-100 text-slate-600 hover:bg-slate-200 px-3 py-1.5 rounded-lg font-semibold transition">
                            {s.is_active ? 'Pause' : 'Resume'}
                          </button>
                          <button onClick={() => handleDelete(s.id)}
                            className="text-xs bg-red-50 text-red-600 hover:bg-red-100 px-3 py-1.5 rounded-lg font-semibold transition">
                            Delete
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                </div>

                {/* Progress bar — days elapsed since last run */}
                {s.last_run && s.is_active && (
                  <div className="mt-4">
                    <div className="flex justify-between text-xs text-slate-400 mb-1">
                      <span>Last run</span>
                      <span>Next run</span>
                    </div>
                    <div className="w-full bg-slate-200 rounded-full h-1.5">
                      <div
                        className={`h-1.5 rounded-full transition-all ${s.overdue ? 'bg-red-500' : s.due_soon ? 'bg-orange-400' : 'bg-blue-500'}`}
                        style={{
                          width: `${Math.min(100, Math.max(0,
                            ((s.frequency_days - (s.days_until ?? 0)) / s.frequency_days) * 100
                          ))}%`
                        }}
                      />
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
