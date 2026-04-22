import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, ReferenceLine } from 'recharts'
import api, { getToken } from '../api/client'
import Navbar from '../components/Navbar'

interface AuditRow {
  audit_id: number
  framework: string
  filename: string
  organisation_name: string
  compliance_percentage: number
  max_penalty_inr: number
  status: string
  created_at: string
}

interface TrendPoint {
  date: string
  compliance_percentage: number
  framework: string
  filename: string
}

interface AuditDetail {
  summary: any
  findings: any[]
}

export default function History() {
  const [audits, setAudits] = useState<AuditRow[]>([])
  const [selected, setSelected] = useState<AuditDetail | null>(null)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [trendData, setTrendData] = useState<TrendPoint[]>([])
  const [trendDirection, setTrendDirection] = useState<string>('flat')
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    Promise.all([
      api.get('/api/v1/audits/history'),
      api.get('/api/v1/audits/trend')
    ]).then(([histRes, trendRes]) => {
      setAudits(histRes.data)
      setTrendData(trendRes.data.points)
      setTrendDirection(trendRes.data.trend)
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  const loadDetail = async (audit_id: number) => {
    if (selectedId === audit_id) { setSelected(null); setSelectedId(null); return }
    const res = await api.get(`/api/v1/audits/history/${audit_id}`)
    setSelected(res.data)
    setSelectedId(audit_id)
  }

  const handleDownloadPDF = async (audit_id: number, org: string, framework: string, e: React.MouseEvent) => {
    e.stopPropagation()
    const res = await api.get(`/api/v1/reports/audit/${audit_id}`, { responseType: 'blob' })
    const url = URL.createObjectURL(res.data)
    const a = document.createElement('a'); a.href = url
    a.download = `ACGA_${org}_${framework}_${audit_id}.pdf`; a.click()
  }

  const scoreColor = (pct: number) =>
    pct >= 75 ? 'text-green-600' : pct >= 40 ? 'text-yellow-600' : 'text-red-600'

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <div className="max-w-6xl mx-auto px-6 py-8">
        <h2 className="text-2xl font-bold text-slate-800 mb-6">Past Compliance Audits</h2>

        {/* Trend Chart */}
        <div className="bg-white rounded-2xl shadow p-6 mb-8">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-bold text-slate-800">Compliance Trend</h3>
            <span className={`text-sm font-semibold px-3 py-1 rounded-full ${
              trendDirection === 'up' ? 'bg-green-100 text-green-700' :
              trendDirection === 'down' ? 'bg-red-100 text-red-700' :
              'bg-slate-100 text-slate-600'
            }`}>
              {trendDirection === 'up' ? '↑ Improving' : trendDirection === 'down' ? '↓ Declining' : '→ Stable'}
            </span>
          </div>

          {trendData.length < 2 ? (
            <div className="text-center py-8 text-slate-400">
              <p>Run more audits to see your compliance trend.</p>
              <p className="text-sm mt-1">You need at least 2 audits to generate a trend line.</p>
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={trendData.map(p => ({
                ...p,
                date: new Date(p.date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' }),
                score: p.compliance_percentage
              }))}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} tickFormatter={v => `${v}%`} />
                <Tooltip formatter={(value: any) => [`${value}%`, 'Compliance']
                } labelFormatter={(label, payload) => {
                  const p = payload?.[0]?.payload
                  return p ? `${label} — ${p.filename}` : label
                }} />
                <ReferenceLine y={75} stroke="#16a34a" strokeDasharray="4 4" label={{ value: 'Target 75%', position: 'right', fontSize: 11, fill: '#16a34a' }} />
                <Line
                  type="monotone" dataKey="score" strokeWidth={2} dot={{ r: 5 }}
                  stroke={trendDirection === 'up' ? '#16a34a' : trendDirection === 'down' ? '#dc2626' : '#3b82f6'}
                  activeDot={{ r: 7 }}
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>

        {loading && <p className="text-slate-500">Loading...</p>}

        {!loading && audits.length === 0 && (
          <div className="bg-white rounded-2xl shadow p-12 text-center">
            <p className="text-slate-400 text-lg">No audits yet.</p>
            <button onClick={() => navigate('/dashboard')}
              className="mt-4 bg-blue-600 text-white px-6 py-2 rounded-lg font-semibold">
              Run First Audit
            </button>
          </div>
        )}

        {audits.length > 0 && (
          <div className="bg-white rounded-2xl shadow overflow-hidden">
            <table className="w-full">
              <thead className="bg-slate-800 text-white text-sm">
                <tr>
                  <th className="px-4 py-3 text-left">Date</th>
                  <th className="px-4 py-3 text-left">Organisation</th>
                  <th className="px-4 py-3 text-left">File</th>
                  <th className="px-4 py-3 text-left">Framework</th>
                  <th className="px-4 py-3 text-center">Compliance</th>
                  <th className="px-4 py-3 text-right">Penalty Exposure</th>
                  <th className="px-4 py-3 text-center">Status</th>
                  <th className="px-4 py-3 text-center">Report</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {audits.map(a => (
                  <>
                    <tr key={a.audit_id}
                      onClick={() => loadDetail(a.audit_id)}
                      className="hover:bg-slate-50 cursor-pointer transition">
                      <td className="px-4 py-3 text-sm text-slate-600">
                        {new Date(a.created_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}
                      </td>
                      <td className="px-4 py-3 text-sm font-medium text-slate-800">{a.organisation_name}</td>
                      <td className="px-4 py-3 text-sm text-slate-500 max-w-xs truncate">{a.filename}</td>
                      <td className="px-4 py-3">
                        <span className="bg-blue-100 text-blue-700 text-xs px-2 py-1 rounded-full font-semibold">{a.framework}</span>
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span className={`font-bold text-lg ${scoreColor(a.compliance_percentage)}`}>
                          {a.compliance_percentage.toFixed(1)}%
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right text-sm text-red-600 font-semibold">
                        INR {(a.max_penalty_inr / 1e7).toFixed(0)} Cr
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span className="bg-green-100 text-green-700 text-xs px-2 py-1 rounded-full font-semibold">{a.status}</span>
                      </td>
                      <td className="px-4 py-3 text-center" onClick={e => e.stopPropagation()}>
                        <button
                          onClick={e => handleDownloadPDF(a.audit_id, a.organisation_name, a.framework, e)}
                          className="bg-slate-800 hover:bg-slate-900 text-white text-xs px-3 py-1 rounded-lg transition">
                          PDF
                        </button>
                      </td>
                    </tr>

                    {selectedId === a.audit_id && selected && (
                      <tr key={`detail-${a.audit_id}`}>
                        <td colSpan={8} className="px-6 py-6 bg-slate-50">
                          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                            <div className="bg-white rounded-xl p-4 text-center shadow-sm">
                              <p className="text-2xl font-bold text-slate-800">{selected.summary.total_controls}</p>
                              <p className="text-slate-500 text-xs mt-1">Total Controls</p>
                            </div>
                            <div className="bg-green-50 rounded-xl p-4 text-center shadow-sm">
                              <p className="text-2xl font-bold text-green-600">{selected.summary.compliant}</p>
                              <p className="text-slate-500 text-xs mt-1">Compliant</p>
                            </div>
                            <div className="bg-yellow-50 rounded-xl p-4 text-center shadow-sm">
                              <p className="text-2xl font-bold text-yellow-600">{selected.summary.partial}</p>
                              <p className="text-slate-500 text-xs mt-1">Partial</p>
                            </div>
                            <div className="bg-red-50 rounded-xl p-4 text-center shadow-sm">
                              <p className="text-2xl font-bold text-red-600">{selected.summary.non_compliant}</p>
                              <p className="text-slate-500 text-xs mt-1">Non-Compliant</p>
                            </div>
                          </div>

                          {selected.summary.critical_gaps?.length > 0 && (
                            <div className="mb-4">
                              <p className="text-sm font-semibold text-slate-700 mb-2">Critical Gaps:</p>
                              <div className="flex flex-wrap gap-2">
                                {selected.summary.critical_gaps.map((g: string) => (
                                  <span key={g} className="bg-red-100 text-red-700 text-xs px-2 py-1 rounded-full">{g}</span>
                                ))}
                              </div>
                            </div>
                          )}

                          <div className="space-y-2 max-h-64 overflow-y-auto">
                            {selected.findings.map((f: any) => (
                              <div key={f.control_id} className="flex items-center justify-between bg-white rounded-lg px-4 py-2 shadow-sm">
                                <div className="flex items-center gap-3">
                                  <span className="font-mono text-xs text-slate-500">{f.control_id}</span>
                                  <span className="text-sm text-slate-700">{f.title}</span>
                                </div>
                                <div className="flex items-center gap-2">
                                  <span className={`text-xs px-2 py-1 rounded-full font-semibold ${
                                    f.status === 'COMPLIANT' ? 'bg-green-100 text-green-700' :
                                    f.status === 'PARTIAL' ? 'bg-yellow-100 text-yellow-700' :
                                    'bg-red-100 text-red-700'}`}>{f.status}</span>
                                  <span className="text-xs text-slate-400">{((f.similarity_score || 0) * 100).toFixed(0)}%</span>
                                </div>
                              </div>
                            ))}
                          </div>
                        </td>
                      </tr>
                    )}
                  </>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
