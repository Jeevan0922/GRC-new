import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { getToken } from '../api/client'
import Navbar from '../components/Navbar'

interface HeatmapControl {
  control_id: string
  title: string
  framework: string
  severity: string
  status: string
  score: number
  penalty: number
  audit_id: number
  audit_date: string
}

const SEVERITIES = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']
const STATUSES   = ['NON_COMPLIANT', 'PARTIAL', 'COMPLIANT']

const CELL_BG: Record<string, Record<string, string>> = {
  CRITICAL:  { NON_COMPLIANT: 'bg-red-200',    PARTIAL: 'bg-orange-100',  COMPLIANT: 'bg-green-50' },
  HIGH:      { NON_COMPLIANT: 'bg-orange-200',  PARTIAL: 'bg-yellow-100', COMPLIANT: 'bg-green-50' },
  MEDIUM:    { NON_COMPLIANT: 'bg-yellow-200',  PARTIAL: 'bg-yellow-50',  COMPLIANT: 'bg-green-50' },
  LOW:       { NON_COMPLIANT: 'bg-yellow-100',  PARTIAL: 'bg-slate-100',  COMPLIANT: 'bg-green-50' },
}

const DOT_COLOR: Record<string, string> = {
  CRITICAL: 'bg-red-600',
  HIGH:     'bg-orange-500',
  MEDIUM:   'bg-yellow-500',
  LOW:      'bg-green-500',
}

const FW_COLORS: Record<string, string> = {
  DPDP: 'bg-blue-100 text-blue-700',
  SOC2: 'bg-green-100 text-green-700',
  GDPR: 'bg-purple-100 text-purple-700',
}

const STATUS_LABEL: Record<string, string> = {
  NON_COMPLIANT: 'Non-Compliant',
  PARTIAL:       'Partial',
  COMPLIANT:     'Compliant',
}

export default function RiskHeatmap() {
  const [controls, setControls] = useState<HeatmapControl[]>([])
  const [loading, setLoading]   = useState(true)
  const [tooltip, setTooltip]   = useState<HeatmapControl | null>(null)
  const [filterFw, setFilterFw] = useState('ALL')
  const navigate = useNavigate()

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    api.get('/api/v1/audits/heatmap').then(res => {
      setControls(res.data)
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  const filtered = filterFw === 'ALL' ? controls : controls.filter(c => c.framework === filterFw)

  const cell = (severity: string, status: string) =>
    filtered.filter(c => c.severity === severity && c.status === status)

  const totalPenalty = filtered
    .filter(c => c.status !== 'COMPLIANT')
    .reduce((s, c) => s + (c.penalty || 0), 0)

  const nonCompliantCount = filtered.filter(c => c.status === 'NON_COMPLIANT').length
  const criticalCount     = filtered.filter(c => c.severity === 'CRITICAL' && c.status === 'NON_COMPLIANT').length

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <div className="max-w-6xl mx-auto px-4 md:px-6 py-8">
        <h2 className="text-2xl font-bold text-slate-800 mb-1">Risk Heatmap</h2>
        <p className="text-slate-500 text-sm mb-6">
          Controls plotted by severity × compliance status. Darker cells = higher risk concentration.
        </p>

        {/* Summary strip */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="bg-white rounded-2xl shadow p-4 text-center border border-slate-100">
            <p className="text-2xl font-bold text-slate-800">{filtered.length}</p>
            <p className="text-slate-500 text-xs mt-1">Controls Mapped</p>
          </div>
          <div className="bg-red-50 rounded-2xl shadow p-4 text-center border border-red-100">
            <p className="text-2xl font-bold text-red-600">{criticalCount}</p>
            <p className="text-slate-500 text-xs mt-1">Critical Non-Compliant</p>
          </div>
          <div className="bg-orange-50 rounded-2xl shadow p-4 text-center border border-orange-100">
            <p className="text-2xl font-bold text-orange-600">{nonCompliantCount}</p>
            <p className="text-slate-500 text-xs mt-1">Total Non-Compliant</p>
          </div>
          <div className="bg-red-50 rounded-2xl shadow p-4 text-center border border-red-100">
            <p className="text-xl font-bold text-red-700">INR {(totalPenalty / 1e7).toFixed(0)} Cr</p>
            <p className="text-slate-500 text-xs mt-1">Penalty Exposure</p>
          </div>
        </div>

        {/* Framework filter */}
        <div className="flex gap-2 mb-6">
          {['ALL', 'DPDP', 'SOC2', 'GDPR'].map(fw => (
            <button key={fw} onClick={() => setFilterFw(fw)}
              className={`px-4 py-1.5 rounded-lg text-sm font-semibold transition ${filterFw === fw ? 'bg-slate-800 text-white' : 'bg-white border border-slate-300 text-slate-600 hover:bg-slate-50'}`}>
              {fw}
            </button>
          ))}
        </div>

        {loading ? (
          <div className="bg-white rounded-2xl shadow p-12 text-center text-slate-400">Loading heatmap...</div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-20">
            <div className="text-6xl mb-4">🗺</div>
            <h3 className="text-xl font-bold text-slate-700 mb-2">No Data Yet</h3>
            <p className="text-slate-500 text-sm">Run at least one audit to populate the risk heatmap.</p>
          </div>
        ) : (
          <div className="bg-white rounded-2xl shadow border border-slate-100 overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr>
                  <th className="px-4 py-3 text-left text-sm font-bold text-slate-600 w-28">Severity ↓ / Status →</th>
                  {STATUSES.map(s => (
                    <th key={s} className="px-4 py-3 text-center text-sm font-bold text-slate-600">
                      {STATUS_LABEL[s]}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {SEVERITIES.map(sev => (
                  <tr key={sev} className="border-t border-slate-100">
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-1 rounded-full font-bold ${
                        sev === 'CRITICAL' ? 'bg-red-100 text-red-700' :
                        sev === 'HIGH'     ? 'bg-orange-100 text-orange-700' :
                        sev === 'MEDIUM'   ? 'bg-yellow-100 text-yellow-700' :
                                             'bg-green-100 text-green-700'}`}>
                        {sev}
                      </span>
                    </td>
                    {STATUSES.map(status => {
                      const items = cell(sev, status)
                      return (
                        <td key={status}
                          className={`px-3 py-3 text-center align-top ${CELL_BG[sev]?.[status] || ''}`}>
                          {items.length === 0 ? (
                            <span className="text-slate-300 text-xs">—</span>
                          ) : (
                            <div className="flex flex-wrap gap-1 justify-center">
                              {items.map(c => (
                                <div key={c.control_id} className="relative group">
                                  <button
                                    onClick={() => setTooltip(tooltip?.control_id === c.control_id ? null : c)}
                                    className={`w-7 h-7 rounded-full ${DOT_COLOR[c.severity]} text-white text-xs font-bold flex items-center justify-center shadow hover:scale-110 transition-transform`}
                                    title={c.control_id}>
                                    {c.control_id.replace(/[^0-9]/g, '').slice(-2) || '?'}
                                  </button>
                                </div>
                              ))}
                              <div className="w-full text-center mt-1">
                                <span className="text-xs font-bold text-slate-600">{items.length}</span>
                              </div>
                            </div>
                          )}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>

            {/* Legend */}
            <div className="px-4 py-3 border-t border-slate-100 flex items-center gap-4 flex-wrap">
              <span className="text-xs font-semibold text-slate-500">Legend:</span>
              {SEVERITIES.map(s => (
                <div key={s} className="flex items-center gap-1.5">
                  <div className={`w-3 h-3 rounded-full ${DOT_COLOR[s]}`} />
                  <span className="text-xs text-slate-600">{s}</span>
                </div>
              ))}
              <span className="text-xs text-slate-400 ml-auto">Click a dot for details</span>
            </div>
          </div>
        )}

        {/* Detail panel */}
        {tooltip && (
          <div className="mt-6 bg-white rounded-2xl shadow border border-slate-100 p-6">
            <div className="flex items-start justify-between mb-4">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-mono text-sm text-slate-500 bg-slate-100 px-2 py-0.5 rounded">{tooltip.control_id}</span>
                  <span className={`text-xs px-2 py-1 rounded-full font-semibold ${FW_COLORS[tooltip.framework] || 'bg-slate-100 text-slate-600'}`}>{tooltip.framework}</span>
                  <span className={`text-xs px-2 py-1 rounded-full font-semibold ${
                    tooltip.severity === 'CRITICAL' ? 'bg-red-100 text-red-700' :
                    tooltip.severity === 'HIGH'     ? 'bg-orange-100 text-orange-700' :
                    tooltip.severity === 'MEDIUM'   ? 'bg-yellow-100 text-yellow-700' :
                                                      'bg-green-100 text-green-700'}`}>
                    {tooltip.severity}
                  </span>
                  <span className={`text-xs px-2 py-1 rounded-full font-semibold ${
                    tooltip.status === 'NON_COMPLIANT' ? 'bg-red-100 text-red-700' :
                    tooltip.status === 'PARTIAL'       ? 'bg-yellow-100 text-yellow-700' :
                                                         'bg-green-100 text-green-700'}`}>
                    {STATUS_LABEL[tooltip.status]}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-slate-800">{tooltip.title}</h3>
              </div>
              <button onClick={() => setTooltip(null)} className="text-slate-400 hover:text-slate-600 text-xl leading-none">×</button>
            </div>
            <div className="grid grid-cols-3 gap-4">
              <div className="bg-slate-50 rounded-xl p-3 text-center">
                <p className="text-xs text-slate-500">Compliance Score</p>
                <p className="text-xl font-bold text-slate-800 mt-1">{tooltip.score}%</p>
              </div>
              <div className="bg-red-50 rounded-xl p-3 text-center">
                <p className="text-xs text-slate-500">Max Penalty</p>
                <p className="text-lg font-bold text-red-600 mt-1">INR {(tooltip.penalty / 1e7).toFixed(0)} Cr</p>
              </div>
              <div className="bg-blue-50 rounded-xl p-3 text-center">
                <p className="text-xs text-slate-500">Last Audited</p>
                <p className="text-sm font-bold text-blue-700 mt-1">
                  {tooltip.audit_date ? new Date(tooltip.audit_date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '—'}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
