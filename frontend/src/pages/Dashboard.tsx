import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import api, { getToken } from '../api/client'
import EvidenceUpload from '../components/EvidenceUpload'
import Navbar from '../components/Navbar'
import { SkeletonCard, SkeletonRow, SkeletonChart } from '../components/Skeleton'

interface ScheduleAlert {
  id: number
  label: string
  framework: string
  days_until: number | null
  overdue: boolean
  due_soon: boolean
  next_run: string
}
interface RemediationStats {
  open: number
  in_progress: number
  overdue: number
  critical_open: number
}

interface Summary {
  total_controls: number
  compliant: number
  partial: number
  non_compliant: number
  overall_score: number
  compliance_percentage: number
  critical_gaps: string[]
  max_penalty_exposure_inr: number
}

interface Match {
  control_id: string
  title: string
  section: string
  severity_band: string
  status: string
  similarity_score: number
  remediation: string[]
  penalty_max_inr: number
  llm_explanation?: string
  llm_priority_action?: string
  ml_severity?: string
  ml_confidence?: number
  ml_shap_factors?: Array<{feature: string, value: number, shap: number}>
  rule_score?: number
  nlp_score?: number
  hybrid_score?: number
  hybrid_severity?: string
  disagreement?: boolean
}

const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: 'bg-red-100 text-red-700',
  HIGH: 'bg-orange-100 text-orange-700',
  MEDIUM: 'bg-yellow-100 text-yellow-700',
  LOW: 'bg-green-100 text-green-700',
}

const STATUS_COLORS: Record<string, string> = {
  NON_COMPLIANT: 'bg-red-100 text-red-700',
  PARTIAL: 'bg-yellow-100 text-yellow-700',
  COMPLIANT: 'bg-green-100 text-green-700',
}

export default function Dashboard() {
  const [file, setFile] = useState<File | null>(null)
  const [orgName, setOrgName] = useState('')
  const [framework, setFramework] = useState('DPDP')
  const [summary, setSummary] = useState<Summary | null>(null)
  const [matches, setMatches] = useState<Match[]>([])
  const [executiveSummary, setExecutiveSummary] = useState('')
  const [auditId, setAuditId] = useState<number | null>(null)
  const [useLLM, setUseLLM] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [expanded, setExpanded] = useState<string | null>(null)
  const [remediationMsg, setRemediationMsg] = useState('')
  const [scheduleAlerts, setScheduleAlerts] = useState<{ overdue: ScheduleAlert[]; due_soon: ScheduleAlert[] }>({ overdue: [], due_soon: [] })
  const [remStats, setRemStats] = useState<RemediationStats | null>(null)
  const navigate = useNavigate()

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    api.get('/api/v1/schedules/alerts').then(r => setScheduleAlerts(r.data)).catch(() => {})
    api.get('/api/v1/remediation/stats').then(r => setRemStats(r.data)).catch(() => {})
  }, [])

  const handleAnalyse = async () => {
    if (!file || !orgName) { setError('Please enter organisation name and select a file'); return }
    setLoading(true); setError(''); setSummary(null); setMatches([]); setExecutiveSummary('')
    try {
      const form = new FormData()
      form.append('file', file)
      form.append('framework', framework)
      form.append('organisation_name', orgName)
      const endpoint = useLLM ? '/api/v1/upload/policy/llm-analyse' : '/api/v1/upload/policy'
      const res = await api.post(endpoint, form)
      setSummary(res.data.summary)
      setMatches(res.data.matches)
      if (res.data.audit_id) setAuditId(res.data.audit_id)
      if (res.data.executive_summary) setExecutiveSummary(res.data.executive_summary)
    } catch {
      setError('Analysis failed. Please check your file and try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleCreateRemediationTasks = async () => {
    if (!auditId) return
    setRemediationMsg('')
    try {
      const res = await api.post(`/api/v1/remediation/bulk-create?audit_id=${auditId}`)
      setRemediationMsg(`✅ ${res.data.created} remediation tasks created`)
    } catch {
      setRemediationMsg('❌ Failed to create tasks')
    }
  }

  const handleDownloadReport = async () => {
    if (!auditId) return
    const res = await api.get(`/api/v1/reports/audit/${auditId}`, { responseType: 'blob' })
    const url = URL.createObjectURL(res.data)
    const a = document.createElement('a'); a.href = url
    a.download = `ACGA_${orgName}_${framework}.pdf`; a.click()
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />

      <div className="max-w-6xl mx-auto px-6 py-8">

        {/* Upload Section */}
        <div className="bg-white rounded-2xl shadow p-6 mb-8 border border-slate-100">
          <h2 className="text-xl font-bold text-slate-800 mb-1">Analyse Policy Document</h2>
          <p className="text-slate-500 text-sm mb-4">Upload a privacy policy or compliance document to run AI-powered analysis.</p>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <input type="text" placeholder="Organisation Name"
              value={orgName} onChange={e => setOrgName(e.target.value)}
              className="border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
            />
            <select value={framework} onChange={e => setFramework(e.target.value)}
              className="border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm">
              <option value="DPDP">DPDP Act 2023</option>
              <option value="SOC2">SOC 2 Type II</option>
              <option value="GDPR">GDPR (EU 2016/679)</option>
            </select>
            <input type="file" accept=".pdf,.txt"
              onChange={e => setFile(e.target.files?.[0] || null)}
              className="border border-slate-300 rounded-lg px-4 py-2.5 text-sm"
            />
            <button onClick={handleAnalyse} disabled={loading}
              className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2.5 rounded-lg transition disabled:opacity-50 text-sm flex items-center justify-center gap-2">
              {loading ? (
                <>
                  <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  {useLLM ? 'AI Analysing...' : 'Analysing...'}
                </>
              ) : 'Run Analysis'}
            </button>
          </div>
          <div className="mt-3 flex items-center gap-2">
            <input type="checkbox" id="llm" checked={useLLM} onChange={e => setUseLLM(e.target.checked)}
              className="w-4 h-4 accent-blue-600" />
            <label htmlFor="llm" className="text-sm text-slate-600 cursor-pointer">
              Enable <span className="text-blue-600 font-semibold">AI Reasoning (LLaMA 3.2)</span> — explains each gap in plain language
            </label>
          </div>
          {error && (
            <div className="mt-3 bg-red-50 border border-red-200 rounded-lg px-4 py-2">
              <p className="text-red-600 text-sm">{error}</p>
            </div>
          )}
        </div>

        {/* Loading Skeletons */}
        {loading && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
              {[...Array(4)].map((_, i) => <SkeletonCard key={i} />)}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
              <SkeletonChart /><SkeletonChart />
            </div>
            <div className="bg-white rounded-2xl shadow overflow-hidden">
              {[...Array(5)].map((_, i) => <SkeletonRow key={i} />)}
            </div>
          </>
        )}

        {/* Schedule alerts — always visible */}
        {(scheduleAlerts.overdue.length > 0 || scheduleAlerts.due_soon.length > 0) && (
          <div className="mb-6 space-y-3">
            {scheduleAlerts.overdue.length > 0 && (
              <div className="bg-red-50 border border-red-200 rounded-2xl px-5 py-4 flex items-start gap-3">
                <span className="text-xl">🚨</span>
                <div className="flex-1">
                  <p className="text-sm font-bold text-red-700 mb-1">Overdue Audits ({scheduleAlerts.overdue.length})</p>
                  <div className="flex flex-wrap gap-2">
                    {scheduleAlerts.overdue.map(s => (
                      <span key={s.id} className="text-xs bg-red-100 text-red-700 px-3 py-1 rounded-full font-semibold">
                        {s.label} — {s.framework} ({Math.abs(s.days_until!)}d overdue)
                      </span>
                    ))}
                  </div>
                </div>
                <button onClick={() => navigate('/schedule')} className="text-xs text-red-600 hover:underline font-semibold whitespace-nowrap">View Schedules →</button>
              </div>
            )}
            {scheduleAlerts.due_soon.length > 0 && (
              <div className="bg-orange-50 border border-orange-200 rounded-2xl px-5 py-4 flex items-start gap-3">
                <span className="text-xl">⏰</span>
                <div className="flex-1">
                  <p className="text-sm font-bold text-orange-700 mb-1">Due Within 7 Days ({scheduleAlerts.due_soon.length})</p>
                  <div className="flex flex-wrap gap-2">
                    {scheduleAlerts.due_soon.map(s => (
                      <span key={s.id} className="text-xs bg-orange-100 text-orange-700 px-3 py-1 rounded-full font-semibold">
                        {s.label} — {s.framework} ({s.days_until === 0 ? 'today' : `${s.days_until}d`})
                      </span>
                    ))}
                  </div>
                </div>
                <button onClick={() => navigate('/schedule')} className="text-xs text-orange-600 hover:underline font-semibold whitespace-nowrap">View Schedules →</button>
              </div>
            )}
          </div>
        )}

        {/* Remediation stats strip — always visible when tasks exist */}
        {remStats && remStats.open + remStats.in_progress > 0 && (
          <div className="bg-white rounded-2xl shadow border border-slate-100 px-6 py-4 mb-6 flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-6 flex-wrap">
              <span className="text-sm font-bold text-slate-700">🛠 Remediation</span>
              <span className="text-sm text-slate-600"><span className="font-bold text-red-600">{remStats.open}</span> open</span>
              <span className="text-sm text-slate-600"><span className="font-bold text-yellow-600">{remStats.in_progress}</span> in progress</span>
              {remStats.overdue > 0 && (
                <span className="text-xs bg-red-100 text-red-700 px-2 py-1 rounded-full font-semibold">⚠ {remStats.overdue} overdue</span>
              )}
              {remStats.critical_open > 0 && (
                <span className="text-xs bg-red-100 text-red-800 px-2 py-1 rounded-full font-bold">{remStats.critical_open} critical open</span>
              )}
            </div>
            <button onClick={() => navigate('/remediation')} className="text-sm text-blue-600 hover:underline font-semibold">View Tracker →</button>
          </div>
        )}

        {/* Empty State */}
        {!loading && !summary && (
          <div className="text-center py-20">
            <div className="text-6xl mb-4">📋</div>
            <h3 className="text-xl font-bold text-slate-700 mb-2">No Analysis Yet</h3>
            <p className="text-slate-500 text-sm">Upload a policy document above to run your first compliance analysis.</p>
          </div>
        )}

        {!loading && summary && (
          <>
            {executiveSummary && (
              <div className="bg-blue-50 border border-blue-200 rounded-2xl p-6 mb-8">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-blue-600">🤖</span>
                  <h3 className="text-lg font-bold text-blue-800">AI Executive Summary</h3>
                </div>
                <p className="text-slate-700 text-sm leading-relaxed">{executiveSummary}</p>
              </div>
            )}

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
              <div className="bg-white rounded-2xl shadow p-5 text-center border border-slate-100">
                <p className="text-3xl font-bold text-slate-800">{summary.total_controls}</p>
                <p className="text-slate-500 text-sm mt-1">Total Controls</p>
              </div>
              <div className="bg-green-50 rounded-2xl shadow p-5 text-center border border-green-100">
                <p className="text-3xl font-bold text-green-600">{summary.compliant}</p>
                <p className="text-slate-500 text-sm mt-1">Compliant</p>
              </div>
              <div className="bg-yellow-50 rounded-2xl shadow p-5 text-center border border-yellow-100">
                <p className="text-3xl font-bold text-yellow-600">{summary.partial}</p>
                <p className="text-slate-500 text-sm mt-1">Partial</p>
              </div>
              <div className="bg-red-50 rounded-2xl shadow p-5 text-center border border-red-100">
                <p className="text-3xl font-bold text-red-600">{summary.non_compliant}</p>
                <p className="text-slate-500 text-sm mt-1">Non-Compliant</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
              <div className="bg-white rounded-2xl shadow p-5 border border-slate-100">
                <p className="text-slate-500 text-sm">Compliance Score</p>
                <p className="text-4xl font-bold text-blue-600 mt-1">{summary.compliance_percentage}%</p>
                <div className="w-full bg-slate-200 rounded-full h-2 mt-3">
                  <div className="bg-blue-600 h-2 rounded-full transition-all duration-500"
                    style={{ width: `${summary.compliance_percentage}%` }} />
                </div>
              </div>
              <div className="bg-red-50 rounded-2xl shadow p-5 border border-red-100">
                <p className="text-slate-500 text-sm">Max Penalty Exposure</p>
                <p className="text-2xl font-bold text-red-600 mt-1">
                  INR {(summary.max_penalty_exposure_inr / 1e7).toFixed(0)} Cr
                </p>
              </div>
              <div className="bg-orange-50 rounded-2xl shadow p-5 border border-orange-100">
                <p className="text-slate-500 text-sm">Critical Gaps</p>
                <div className="flex flex-wrap gap-1 mt-2">
                  {summary.critical_gaps.map(g => (
                    <span key={g} className="bg-red-100 text-red-700 text-xs px-2 py-1 rounded-full">{g}</span>
                  ))}
                  {summary.critical_gaps.length === 0 && <span className="text-green-600 font-semibold text-sm">✅ None</span>}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
              <div className="bg-white rounded-2xl shadow p-6 border border-slate-100">
                <h3 className="text-lg font-bold text-slate-800 mb-4">Compliance Breakdown</h3>
                <ResponsiveContainer width="100%" height={220}>
                  <PieChart>
                    <Pie data={[
                      { name: 'Compliant', value: summary.compliant },
                      { name: 'Partial', value: summary.partial },
                      { name: 'Non-Compliant', value: summary.non_compliant },
                    ]} cx="50%" cy="50%" outerRadius={80} dataKey="value"
                      label={({ name, percent }: { name?: string; percent?: number }) => `${name ?? ''} ${((percent ?? 0) * 100).toFixed(0)}%`}>
                      <Cell fill="#16a34a" /><Cell fill="#d97706" /><Cell fill="#dc2626" />
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="bg-white rounded-2xl shadow p-6 border border-slate-100">
                <h3 className="text-lg font-bold text-slate-800 mb-4">Findings by Severity</h3>
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={[
                    { severity: 'CRITICAL', count: matches.filter(m => m.severity_band === 'CRITICAL' && m.status !== 'COMPLIANT').length },
                    { severity: 'HIGH', count: matches.filter(m => m.severity_band === 'HIGH' && m.status !== 'COMPLIANT').length },
                    { severity: 'MEDIUM', count: matches.filter(m => m.severity_band === 'MEDIUM' && m.status !== 'COMPLIANT').length },
                    { severity: 'LOW', count: matches.filter(m => m.severity_band === 'LOW' && m.status !== 'COMPLIANT').length },
                  ]}>
                    <XAxis dataKey="severity" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                      <Cell fill="#dc2626" /><Cell fill="#ea580c" /><Cell fill="#d97706" /><Cell fill="#16a34a" />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-2xl shadow p-6 mb-8 border border-slate-100">
              <h3 className="text-lg font-bold text-slate-800 mb-4">Top 5 Highest Risk Controls</h3>
              <div className="space-y-3">
                {[...matches].filter(m => m.status !== 'COMPLIANT')
                  .sort((a, b) => b.penalty_max_inr - a.penalty_max_inr).slice(0, 5)
                  .map(m => (
                    <div key={m.control_id} className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <span className={`text-xs px-2 py-1 rounded-full font-semibold ${SEVERITY_COLORS[m.severity_band]}`}>{m.severity_band}</span>
                        <span className="text-sm font-medium text-slate-700">{m.control_id} — {m.title}</span>
                      </div>
                      <div className="flex items-center gap-3">
                        <div className="w-32 bg-slate-200 rounded-full h-2">
                          <div className="bg-red-500 h-2 rounded-full" style={{ width: `${m.similarity_score * 100}%` }} />
                        </div>
                        <span className="text-sm text-red-600 font-semibold">INR {(m.penalty_max_inr / 1e7).toFixed(0)} Cr</span>
                      </div>
                    </div>
                  ))}
              </div>
            </div>

            <div className="flex justify-end gap-3 mb-4">
              {auditId && (
                <div className="flex items-center gap-3">
                  {remediationMsg && (
                    <span className={`text-sm font-medium ${remediationMsg.startsWith('✅') ? 'text-green-600' : 'text-red-600'}`}>
                      {remediationMsg}
                    </span>
                  )}
                  <button onClick={handleCreateRemediationTasks}
                    className="bg-orange-500 hover:bg-orange-600 text-white px-5 py-2.5 rounded-lg font-semibold transition text-sm">
                    🛠 Create Remediation Tasks
                  </button>
                </div>
              )}
              <button onClick={handleDownloadReport} disabled={!auditId}
                className="bg-slate-800 hover:bg-slate-900 text-white px-6 py-2.5 rounded-lg font-semibold transition text-sm disabled:opacity-50">
                ⬇ Download PDF Report
              </button>
            </div>

            <div className="bg-white rounded-2xl shadow overflow-hidden border border-slate-100">
              <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
                <h2 className="text-xl font-bold text-slate-800">Detailed Findings</h2>
                <span className="text-sm text-slate-500">{matches.length} controls evaluated</span>
              </div>
              <div className="divide-y divide-slate-100">
                {matches.map(m => (
                  <div key={m.control_id} className="px-6 py-4 hover:bg-slate-50 transition">
                    <div className="flex items-center justify-between cursor-pointer"
                      onClick={() => setExpanded(expanded === m.control_id ? null : m.control_id)}>
                      <div className="flex items-center gap-3">
                        <span className="font-mono text-xs text-slate-400 bg-slate-100 px-2 py-0.5 rounded">{m.control_id}</span>
                        <span className="font-semibold text-slate-800 text-sm">{m.title}</span>
                        <span className="text-slate-400 text-xs hidden md:block">{m.section}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className={`text-xs px-2 py-1 rounded-full font-semibold ${SEVERITY_COLORS[m.severity_band] || ''}`}>{m.severity_band}</span>
                        {m.ml_severity && m.ml_severity !== m.severity_band && (
                          <span className={`text-xs px-2 py-1 rounded-full font-semibold border ${SEVERITY_COLORS[m.ml_severity] || ''}`}
                            title={`ML: ${m.ml_severity} (${((m.ml_confidence || 0) * 100).toFixed(0)}%)`}>
                            ML: {m.ml_severity}
                          </span>
                        )}
                        <span className={`text-xs px-2 py-1 rounded-full font-semibold ${STATUS_COLORS[m.status] || ''}`}>{m.status}</span>
                        <span className="text-slate-400 text-xs">{(m.similarity_score * 100).toFixed(0)}%</span>
                        <span className="text-slate-400 text-xs">{expanded === m.control_id ? '▲' : '▼'}</span>
                      </div>
                    </div>
                    {expanded === m.control_id && (
                      <div className="mt-4 pl-4 border-l-2 border-blue-200 space-y-3">
                        {m.llm_explanation && (
                          <div className="bg-blue-50 rounded-lg p-3">
                            <p className="text-xs font-bold text-blue-700 mb-1">🤖 AI Explanation</p>
                            <p className="text-sm text-slate-700">{m.llm_explanation}</p>
                            {m.llm_priority_action && (
                              <p className="text-sm text-blue-700 font-semibold mt-2">Priority: {m.llm_priority_action}</p>
                            )}
                          </div>
                        )}
                        {(m.rule_score !== undefined || m.hybrid_score !== undefined) && (
                          <div className="bg-slate-50 rounded-lg p-3">
                            <p className="text-xs font-bold text-slate-700 mb-2">📊 Hybrid Score Breakdown</p>
                            <div className="space-y-1">
                              {[
                                { label: 'Rule Engine', score: m.rule_score || 0, weight: '35%', color: 'bg-blue-500' },
                                { label: 'NLP Semantic', score: m.nlp_score || 0, weight: '35%', color: 'bg-green-500' },
                                { label: 'ML Classifier', score: m.hybrid_score || 0, weight: '30%', color: 'bg-purple-500' },
                              ].map(s => (
                                <div key={s.label} className="flex items-center gap-2">
                                  <span className="text-xs text-slate-500 w-28">{s.label}</span>
                                  <div className="flex-1 bg-slate-200 rounded-full h-1.5">
                                    <div className={`${s.color} h-1.5 rounded-full`} style={{ width: `${s.score * 100}%` }} />
                                  </div>
                                  <span className="text-xs text-slate-600 w-8">{(s.score * 100).toFixed(0)}%</span>
                                  <span className="text-xs text-slate-400">{s.weight}</span>
                                </div>
                              ))}
                            </div>
                            {m.hybrid_score !== undefined && (
                              <div className="mt-2 flex items-center justify-between">
                                <span className="text-xs font-bold text-slate-700">Combined: {(m.hybrid_score * 100).toFixed(0)}%</span>
                                {m.disagreement && (
                                  <span className="text-xs bg-orange-100 text-orange-700 px-2 py-0.5 rounded-full font-semibold">⚠ Signals Disagree</span>
                                )}
                              </div>
                            )}
                          </div>
                        )}
                        {m.ml_shap_factors && m.ml_shap_factors.length > 0 && (
                          <div className="bg-purple-50 rounded-lg p-3">
                            <p className="text-xs font-bold text-purple-700 mb-2">🧠 ML Severity Factors (SHAP)</p>
                            <div className="space-y-1">
                              {m.ml_shap_factors.map((f, i) => (
                                <div key={i} className="flex items-center justify-between">
                                  <span className="text-xs text-slate-600 font-mono">{f.feature}</span>
                                  <div className="flex items-center gap-2">
                                    <span className="text-xs text-slate-500">val: {typeof f.value === 'number' ? f.value.toFixed(2) : f.value}</span>
                                    <div className="w-20 bg-slate-200 rounded-full h-1.5">
                                      <div className={`h-1.5 rounded-full ${f.shap > 0 ? 'bg-red-500' : 'bg-blue-500'}`}
                                        style={{ width: `${Math.min(Math.abs(f.shap) * 100, 100)}%` }} />
                                    </div>
                                    <span className={`text-xs font-semibold ${f.shap > 0 ? 'text-red-600' : 'text-blue-600'}`}>
                                      {f.shap > 0 ? '+' : ''}{f.shap.toFixed(3)}
                                    </span>
                                  </div>
                                </div>
                              ))}
                            </div>
                            {m.ml_severity && (
                              <p className="text-xs text-purple-600 mt-2 font-semibold">
                                ML Prediction: {m.ml_severity} ({((m.ml_confidence || 0) * 100).toFixed(0)}% confidence)
                              </p>
                            )}
                          </div>
                        )}
                        <div>
                          <p className="text-sm font-semibold text-slate-700 mb-1">Remediation Steps:</p>
                          <ul className="space-y-1">
                            {m.remediation.map((r, i) => <li key={i} className="text-sm text-slate-600">• {r}</li>)}
                          </ul>
                        </div>
                        {m.penalty_max_inr > 0 && (
                          <p className="text-sm text-red-600 font-medium">⚠ Max Penalty: INR {m.penalty_max_inr.toLocaleString()}</p>
                        )}
                        <EvidenceUpload controlId={m.control_id} framework={framework} />
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        {/* Footer */}
        <div className="text-center mt-12 pb-6">
          <p className="text-xs text-slate-400">ACGA v4.0 — Automated Compliance Governance & Audit — Not Legal Advice</p>
        </div>
      </div>
    </div>
  )
}
