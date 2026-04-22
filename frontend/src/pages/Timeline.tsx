import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { getToken } from '../api/client'
import Navbar from '../components/Navbar'
import MobileNav from '../components/MobileNav'
import { SkeletonRow } from '../components/Skeleton'

interface TimelineEvent {
  event_id: string
  event_type: string
  icon: string
  title: string
  description: string
  score: number
  score_delta: number | null
  framework: string
  audit_id: number | null
  created_at: string
}

const FRAMEWORK_COLORS: Record<string, string> = {
  DPDP: 'bg-blue-100 text-blue-700',
  SOC2: 'bg-green-100 text-green-700',
  GDPR: 'bg-purple-100 text-purple-700',
}

const VERDICT_COLORS: Record<string, string> = {
  SUFFICIENT:   'text-green-600',
  PARTIAL:      'text-yellow-600',
  INSUFFICIENT: 'text-red-600',
}

export default function Timeline() {
  const [events, setEvents]   = useState<TimelineEvent[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter]   = useState('ALL')
  const navigate = useNavigate()

  const fetchEvents = (type: string) => {
    setLoading(true)
    api.get(`/api/v1/timeline?event_type=${type}`).then(res => {
      setEvents(res.data.events)
      setLoading(false)
    }).catch(() => setLoading(false))
  }

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    fetchEvents('ALL')
  }, [])

  const handleFilter = (type: string) => {
    setFilter(type)
    fetchEvents(type)
  }

  const formatDate = (iso: string) => {
    const d = new Date(iso)
    return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) +
      ' ' + d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })
  }

  return (
    <div className="min-h-screen bg-slate-50 pb-20 md:pb-0">
      <Navbar />
      <div className="max-w-3xl mx-auto px-4 md:px-6 py-8">
        <h2 className="text-2xl font-bold text-slate-800 mb-2">Compliance Timeline</h2>
        <p className="text-slate-500 text-sm mb-6">Chronological history of all compliance activities in your organisation.</p>

        {/* Filter */}
        <div className="flex gap-2 mb-8">
          {[
            { key: 'ALL',      label: '🔍 All Events' },
            { key: 'AUDIT',    label: '📋 Audits' },
            { key: 'EVIDENCE', label: '📄 Evidence' },
          ].map(f => (
            <button key={f.key} onClick={() => handleFilter(f.key)}
              className={`px-4 py-2 rounded-lg text-sm font-semibold transition ${
                filter === f.key ? 'bg-slate-800 text-white' : 'bg-white text-slate-600 border border-slate-300 hover:bg-slate-50'}`}>
              {f.label}
            </button>
          ))}
        </div>

        {/* Loading */}
        {loading && (
          <div className="bg-white rounded-2xl shadow overflow-hidden">
            {[...Array(5)].map((_, i) => <SkeletonRow key={i} />)}
          </div>
        )}

        {/* Empty */}
        {!loading && events.length === 0 && (
          <div className="text-center py-20">
            <div className="text-6xl mb-4">⏱</div>
            <h3 className="text-xl font-bold text-slate-700 mb-2">No Events Yet</h3>
            <p className="text-slate-500 text-sm">Run your first audit or upload evidence to start your compliance timeline.</p>
          </div>
        )}

        {/* Timeline */}
        {!loading && events.length > 0 && (
          <div className="relative">
            <div className="absolute left-6 top-0 bottom-0 w-0.5 bg-slate-200" />
            <div className="space-y-4">
              {events.map((event) => (
                <div key={event.event_id} className="relative flex gap-4">
                  {/* Icon */}
                  <div className="relative z-10 flex-shrink-0 w-12 h-12 bg-white border-2 border-slate-200 rounded-full flex items-center justify-center text-xl shadow-sm">
                    {event.icon}
                  </div>

                  {/* Content */}
                  <div className={`flex-1 bg-white rounded-2xl shadow p-4 border border-slate-100 ${
                    event.audit_id ? 'cursor-pointer hover:border-blue-200 hover:shadow-md transition' : ''}`}
                    onClick={() => event.audit_id && navigate('/history')}>
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 flex-wrap mb-1">
                          <span className="font-semibold text-slate-800 text-sm">{event.title}</span>
                          {event.framework && (
                            <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${FRAMEWORK_COLORS[event.framework] || 'bg-slate-100 text-slate-600'}`}>
                              {event.framework}
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-500">{event.description}</p>
                      </div>
                      <div className="text-right flex-shrink-0">
                        {event.event_type === 'AUDIT' && (
                          <div>
                            <p className={`text-lg font-bold ${event.score >= 75 ? 'text-green-600' : event.score >= 40 ? 'text-yellow-600' : 'text-red-600'}`}>
                              {event.score.toFixed(1)}%
                            </p>
                            {event.score_delta !== null && (
                              <p className={`text-xs font-semibold ${event.score_delta > 0 ? 'text-green-600' : event.score_delta < 0 ? 'text-red-600' : 'text-slate-400'}`}>
                                {event.score_delta > 0 ? '↑' : event.score_delta < 0 ? '↓' : '→'} {Math.abs(event.score_delta)}%
                              </p>
                            )}
                          </div>
                        )}
                        {event.event_type === 'EVIDENCE' && (
                          <p className={`text-sm font-bold ${VERDICT_COLORS[event.description.split(' — ')[1]?.split(' ')[0]] || 'text-slate-600'}`}>
                            {event.score.toFixed(0)}% conf
                          </p>
                        )}
                      </div>
                    </div>
                    <p className="text-xs text-slate-400 mt-2">{formatDate(event.created_at)}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
      <MobileNav />
    </div>
  )
}
