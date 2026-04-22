import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { getToken } from '../api/client'
import Navbar from '../components/Navbar'

interface Mapping {
  target_control_id: string
  target_framework: string
  target_title: string
  relationship: string
}

interface MatrixRow {
  control_id: string
  framework: string
  title: string
  category: string
  severity: string
  mappings: Mapping[]
}

interface MatrixData {
  total_controls: number
  total_mappings: number
  equivalent: number
  conflicts: number
  matrix: MatrixRow[]
  org_frameworks?: string[]
}

const FRAMEWORK_COLORS: Record<string, string> = {
  DPDP:  'bg-blue-100 text-blue-700',
  SOC2:  'bg-green-100 text-green-700',
  GDPR:  'bg-purple-100 text-purple-700',
}

const REL_COLORS: Record<string, string> = {
  equivalent: 'bg-blue-100 text-blue-700',
  subset:     'bg-yellow-100 text-yellow-700',
  overlap:    'bg-orange-100 text-orange-700',
  conflict:   'bg-red-100 text-red-700',
}

const REL_ICONS: Record<string, string> = {
  equivalent: '≡',
  subset:     '⊂',
  overlap:    '≈',
  conflict:   '✗',
}

const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: 'bg-red-100 text-red-700',
  HIGH:     'bg-orange-100 text-orange-700',
  MEDIUM:   'bg-yellow-100 text-yellow-700',
  LOW:      'bg-green-100 text-green-700',
}

export default function CrossMap() {
  const [data, setData] = useState<MatrixData | null>(null)
  const [loading, setLoading] = useState(true)
  const [expanded, setExpanded] = useState<string | null>(null)
  const [filterFramework, setFilterFramework] = useState('ALL')
  const [orgScoped, setOrgScoped] = useState(true)
  const navigate = useNavigate()

  const fetchData = (scoped: boolean) => {
    setLoading(true)
    api.get(`/api/v1/crossmap/matrix?org_scoped=${scoped}`).then(res => {
      setData(res.data)
      setLoading(false)
    }).catch(() => setLoading(false))
  }

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    fetchData(true)
  }, [])

  const handleToggle = (scoped: boolean) => {
    setOrgScoped(scoped)
    setFilterFramework('ALL')
    fetchData(scoped)
  }

  const filtered = data?.matrix.filter(r =>
    filterFramework === 'ALL' || r.framework === filterFramework
  ) || []

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <div className="max-w-6xl mx-auto px-6 py-8">
        <h2 className="text-2xl font-bold text-slate-800 mb-2">Cross-Framework Control Mapper</h2>
        <p className="text-slate-500 mb-4">See which controls across DPDP, SOC 2 and GDPR map to each other — one piece of evidence may satisfy multiple frameworks.</p>

        {/* Scope Toggle */}
        <div className="bg-white rounded-2xl shadow p-4 mb-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-sm font-semibold text-slate-700">View:</span>
            <button onClick={() => handleToggle(true)}
              className={`px-4 py-1.5 rounded-lg text-sm font-semibold transition ${
                orgScoped ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>
              My Frameworks
            </button>
            <button onClick={() => handleToggle(false)}
              className={`px-4 py-1.5 rounded-lg text-sm font-semibold transition ${
                !orgScoped ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>
              Full Reference Library
            </button>
          </div>
          {data?.org_frameworks && data.org_frameworks.length > 0 && (
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-500">Your frameworks:</span>
              {data.org_frameworks.map(f => (
                <span key={f} className={`text-xs px-2 py-1 rounded-full font-semibold ${FRAMEWORK_COLORS[f] || 'bg-slate-100 text-slate-600'}`}>{f}</span>
              ))}
            </div>
          )}
          {orgScoped && data?.org_frameworks?.length === 0 && (
            <p className="text-xs text-slate-400">No audits run yet — showing full library</p>
          )}
        </div>

        {loading && <p className="text-slate-500">Loading mappings...</p>}

        {data && (
          <>
            {/* Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
              <div className="bg-white rounded-2xl shadow p-5 text-center">
                <p className="text-3xl font-bold text-slate-800">{data.total_controls}</p>
                <p className="text-slate-500 text-sm mt-1">Total Controls</p>
              </div>
              <div className="bg-blue-50 rounded-2xl shadow p-5 text-center">
                <p className="text-3xl font-bold text-blue-600">{data.total_mappings}</p>
                <p className="text-slate-500 text-sm mt-1">Total Mappings</p>
              </div>
              <div className="bg-green-50 rounded-2xl shadow p-5 text-center">
                <p className="text-3xl font-bold text-green-600">{data.equivalent}</p>
                <p className="text-slate-500 text-sm mt-1">Equivalent Controls</p>
              </div>
              <div className="bg-red-50 rounded-2xl shadow p-5 text-center">
                <p className="text-3xl font-bold text-red-600">{data.conflicts}</p>
                <p className="text-slate-500 text-sm mt-1">Conflicts Detected</p>
              </div>
            </div>

            {/* Legend */}
            <div className="bg-white rounded-2xl shadow p-4 mb-6 flex flex-wrap gap-3">
              <span className="text-sm font-semibold text-slate-700 mr-2">Relationship Types:</span>
              {Object.entries(REL_ICONS).map(([rel, icon]) => (
                <span key={rel} className={`text-xs px-3 py-1 rounded-full font-semibold ${REL_COLORS[rel]}`}>
                  {icon} {rel.charAt(0).toUpperCase() + rel.slice(1)}
                </span>
              ))}
            </div>

            {/* Filter */}
            <div className="flex gap-2 mb-4">
              {['ALL', 'DPDP', 'SOC2', 'GDPR'].map(fw => (
                <button key={fw}
                  onClick={() => setFilterFramework(fw)}
                  className={`px-4 py-1.5 rounded-lg text-sm font-semibold transition ${
                    filterFramework === fw ? 'bg-slate-800 text-white' : 'bg-white text-slate-600 border border-slate-300 hover:bg-slate-50'
                  }`}>
                  {fw}
                </button>
              ))}
            </div>

            {/* Matrix */}
            <div className="bg-white rounded-2xl shadow overflow-hidden">
              <div className="divide-y divide-slate-100">
                {filtered.map(row => (
                  <div key={row.control_id}>
                    <div className="px-6 py-4 flex items-center justify-between cursor-pointer hover:bg-slate-50"
                      onClick={() => setExpanded(expanded === row.control_id ? null : row.control_id)}>
                      <div className="flex items-center gap-3">
                        <span className={`text-xs px-2 py-1 rounded-full font-semibold ${FRAMEWORK_COLORS[row.framework] || ''}`}>{row.framework}</span>
                        <span className="font-mono text-sm text-slate-500">{row.control_id}</span>
                        <span className="font-semibold text-slate-800">{row.title}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className={`text-xs px-2 py-1 rounded-full font-semibold ${SEVERITY_COLORS[row.severity] || ''}`}>{row.severity}</span>
                        <span className="text-xs text-slate-500">{row.mappings.length} mapping{row.mappings.length !== 1 ? 's' : ''}</span>
                        <span className="text-slate-400">{expanded === row.control_id ? '▲' : '▼'}</span>
                      </div>
                    </div>
                    {expanded === row.control_id && (
                      <div className="px-6 pb-4 bg-slate-50">
                        <div className="space-y-2">
                          {row.mappings.map((m, i) => (
                            <div key={i} className="flex items-center gap-3 bg-white rounded-lg px-4 py-2 border border-slate-100">
                              <span className={`text-xs px-2 py-1 rounded-full font-semibold ${REL_COLORS[m.relationship]}`}>
                                {REL_ICONS[m.relationship]} {m.relationship}
                              </span>
                              <span className={`text-xs px-2 py-1 rounded-full font-semibold ${FRAMEWORK_COLORS[m.target_framework] || ''}`}>{m.target_framework}</span>
                              <span className="font-mono text-xs text-slate-500">{m.target_control_id}</span>
                              <span className="text-sm text-slate-700">{m.target_title}</span>
                            </div>
                          ))}
                        </div>
                        {row.mappings.some(m => m.relationship === 'equivalent' || m.relationship === 'overlap') && (
                          <div className="mt-3 bg-green-50 rounded-lg px-4 py-2">
                            <p className="text-xs text-green-700 font-semibold">
                              💡 Evidence saving opportunity — one document may satisfy {row.control_id} and {row.mappings.filter(m => ['equivalent','overlap'].includes(m.relationship)).length} related control(s) across frameworks.
                            </p>
                          </div>
                        )}
                        {row.mappings.some(m => m.relationship === 'conflict') && (
                          <div className="mt-2 bg-red-50 rounded-lg px-4 py-2">
                            <p className="text-xs text-red-700 font-semibold">
                              ⚠ Conflict detected — separate compliance procedures required for different jurisdictions.
                            </p>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
