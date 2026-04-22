import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { getToken } from '../api/client'

interface Question {
  control_id: string
  title: string
  section: string
  question: string
  severity_band: string
  risk_weight: number
  category: string
  sdf_only: boolean
}

const ANSWER_OPTIONS = [
  { value: 'YES',     label: '✅ Yes',     color: 'bg-green-100 text-green-700 border-green-300 hover:bg-green-200' },
  { value: 'PARTIAL', label: '⚠️ Partial', color: 'bg-yellow-100 text-yellow-700 border-yellow-300 hover:bg-yellow-200' },
  { value: 'NO',      label: '❌ No',      color: 'bg-red-100 text-red-700 border-red-300 hover:bg-red-200' },
  { value: 'NA',      label: '➖ N/A',     color: 'bg-slate-100 text-slate-600 border-slate-300 hover:bg-slate-200' },
]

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
  NOT_APPLICABLE: 'bg-slate-100 text-slate-500',
}

export default function Questionnaire() {
  const [categories, setCategories] = useState<Record<string, Question[]>>({})
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [orgName, setOrgName] = useState('')
  const [framework, setFramework] = useState('DPDP')
  const [result, setResult] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [expanded, setExpanded] = useState<string | null>(null)
  const navigate = useNavigate()

  useEffect(() => {
    if (!getToken()) { navigate('/login'); return }
    api.get(`/api/v1/questionnaire/controls?framework=${framework}`).then(res => {
      setCategories(res.data.categories)
      setAnswers({})
    })
  }, [framework])

  const allQuestions = Object.values(categories).flat()
  const answered = Object.keys(answers).length
  const total = allQuestions.length
  const progress = total > 0 ? Math.round((answered / total) * 100) : 0

  const handleSubmit = async () => {
    if (!orgName) { alert('Please enter organisation name'); return }
    if (answered < total) { alert(`Please answer all ${total} questions (${total - answered} remaining)`); return }
    setLoading(true)
    try {
      const res = await api.post('/api/v1/questionnaire/submit', {
        organisation_name: orgName,
        framework: framework,
        answers: Object.entries(answers).map(([control_id, answer]) => ({ control_id, answer }))
      })
      setResult(res.data)
    } catch {
      alert('Submission failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleDownloadPDF = async () => {
    const res = await api.get(`/api/v1/reports/audit/${result.audit_id}`, { responseType: 'blob' })
    const url = URL.createObjectURL(res.data)
    const a = document.createElement('a'); a.href = url
    a.download = `ACGA_${result.organisation}_${result.framework}_Questionnaire.pdf`; a.click()
  }

  if (result) {
    const s = result.summary
    return (
      <div className="min-h-screen bg-slate-50">
        <nav className="bg-slate-900 text-white px-6 py-4 flex justify-between items-center">
          <div>
            <span className="font-bold text-lg">ACGA v4.0</span>
            <span className="text-slate-400 text-sm ml-3">Questionnaire Results</span>
          </div>
          <div className="flex gap-4">
            <button onClick={() => setResult(null)} className="text-slate-400 hover:text-white text-sm">Retake</button>
            <button onClick={() => navigate('/dashboard')} className="text-slate-400 hover:text-white text-sm">Dashboard</button>
            <button onClick={() => navigate('/history')} className="text-slate-400 hover:text-white text-sm">History</button>
          </div>
        </nav>
        <div className="max-w-5xl mx-auto px-6 py-8">
          <h2 className="text-2xl font-bold text-slate-800 mb-2">Assessment Results</h2>
          <div className="flex gap-3 mb-6">
            <button onClick={() => setResult(null)}
              className="bg-slate-200 hover:bg-slate-300 text-slate-700 px-5 py-2 rounded-lg font-semibold transition">
              Retake Assessment
            </button>
            <button onClick={handleDownloadPDF}
              className="bg-slate-800 hover:bg-slate-900 text-white px-6 py-2 rounded-lg font-semibold transition">
              Download PDF Report
            </button>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <div className="bg-white rounded-2xl shadow p-5 text-center">
              <p className="text-3xl font-bold text-slate-800">{s.total_controls}</p>
              <p className="text-slate-500 text-sm mt-1">Total Controls</p>
            </div>
            <div className="bg-green-50 rounded-2xl shadow p-5 text-center">
              <p className="text-3xl font-bold text-green-600">{s.compliant}</p>
              <p className="text-slate-500 text-sm mt-1">Compliant</p>
            </div>
            <div className="bg-yellow-50 rounded-2xl shadow p-5 text-center">
              <p className="text-3xl font-bold text-yellow-600">{s.partial}</p>
              <p className="text-slate-500 text-sm mt-1">Partial</p>
            </div>
            <div className="bg-red-50 rounded-2xl shadow p-5 text-center">
              <p className="text-3xl font-bold text-red-600">{s.non_compliant}</p>
              <p className="text-slate-500 text-sm mt-1">Non-Compliant</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
            <div className="bg-white rounded-2xl shadow p-5">
              <p className="text-slate-500 text-sm">Compliance Score</p>
              <p className="text-4xl font-bold text-blue-600 mt-1">{s.compliance_percentage}%</p>
              <div className="w-full bg-slate-200 rounded-full h-2 mt-3">
                <div className="bg-blue-600 h-2 rounded-full" style={{ width: `${s.compliance_percentage}%` }} />
              </div>
            </div>
            <div className="bg-red-50 rounded-2xl shadow p-5">
              <p className="text-slate-500 text-sm">Max Penalty Exposure</p>
              <p className="text-2xl font-bold text-red-600 mt-1">INR {(s.max_penalty_exposure_inr / 1e7).toFixed(0)} Cr</p>
            </div>
            <div className="bg-orange-50 rounded-2xl shadow p-5">
              <p className="text-slate-500 text-sm">Critical Gaps</p>
              <div className="flex flex-wrap gap-1 mt-2">
                {s.critical_gaps.map((g: string) => (
                  <span key={g} className="bg-red-100 text-red-700 text-xs px-2 py-1 rounded-full">{g}</span>
                ))}
                {s.critical_gaps.length === 0 && <span className="text-green-600 font-semibold">None</span>}
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl shadow overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-100">
              <h3 className="text-lg font-bold text-slate-800">Detailed Findings</h3>
            </div>
            <div className="divide-y divide-slate-100">
              {result.matches.filter((m: any) => m.status !== 'NOT_APPLICABLE').map((m: any) => (
                <div key={m.control_id} className="px-6 py-4">
                  <div className="flex items-center justify-between cursor-pointer"
                    onClick={() => setExpanded(expanded === m.control_id ? null : m.control_id)}>
                    <div className="flex items-center gap-3">
                      <span className="font-mono text-sm text-slate-500">{m.control_id}</span>
                      <span className="font-semibold text-slate-800">{m.title}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`text-xs px-2 py-1 rounded-full font-semibold ${SEVERITY_COLORS[m.severity_band]}`}>{m.severity_band}</span>
                      <span className={`text-xs px-2 py-1 rounded-full font-semibold ${STATUS_COLORS[m.status]}`}>{m.status}</span>
                      <span className="text-slate-400">{expanded === m.control_id ? '▲' : '▼'}</span>
                    </div>
                  </div>
                  {expanded === m.control_id && m.status !== 'COMPLIANT' && (
                    <div className="mt-3 pl-4 border-l-2 border-blue-200">
                      <p className="text-sm font-semibold text-slate-700 mb-1">Remediation Steps:</p>
                      <ul className="space-y-1">
                        {m.remediation.map((r: string, i: number) => <li key={i} className="text-sm text-slate-600">• {r}</li>)}
                      </ul>
                      {m.penalty_max_inr > 0 && (
                        <p className="text-sm text-red-600 mt-2 font-medium">Max Penalty: INR {m.penalty_max_inr.toLocaleString()}</p>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <nav className="bg-slate-900 text-white px-6 py-4 flex justify-between items-center">
        <div>
          <span className="font-bold text-lg">ACGA v4.0</span>
          <span className="text-slate-400 text-sm ml-3">Compliance Questionnaire</span>
        </div>
        <div className="flex gap-4">
          <button onClick={() => navigate('/dashboard')} className="text-slate-400 hover:text-white text-sm">Dashboard</button>
          <button onClick={() => { navigate('/login') }} className="text-slate-400 hover:text-white text-sm">Logout</button>
        </div>
      </nav>

      <div className="max-w-4xl mx-auto px-6 py-8">
        <h2 className="text-2xl font-bold text-slate-800 mb-2">{framework === 'SOC2' ? 'SOC 2 Type II' : framework === 'GDPR' ? 'GDPR (EU 2016/679)' : 'DPDP Act 2023'} Compliance Assessment</h2>
        <p className="text-slate-500 mb-6">Answer each question based on your organisation's current practices.</p>

        {/* Org Name + Progress */}
        <div className="bg-white rounded-2xl shadow p-6 mb-6">
          <input type="text" placeholder="Organisation Name" value={orgName}
            onChange={e => setOrgName(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-4 py-2 mb-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <select value={framework} onChange={e => setFramework(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-4 py-2 mb-4 focus:outline-none focus:ring-2 focus:ring-blue-500">
            <option value="DPDP">DPDP Act 2023</option>
            <option value="SOC2">SOC 2 Type II</option>
            <option value="GDPR">GDPR (EU 2016/679)</option>
          </select>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-slate-600">{answered} of {total} answered</span>
            <span className="text-sm font-semibold text-blue-600">{progress}%</span>
          </div>
          <div className="w-full bg-slate-200 rounded-full h-2">
            <div className="bg-blue-600 h-2 rounded-full transition-all" style={{ width: `${progress}%` }} />
          </div>
        </div>

        {/* Questions by Category */}
        {Object.entries(categories).map(([category, questions]) => (
          <div key={category} className="mb-6">
            <h3 className="text-lg font-bold text-slate-700 mb-3 flex items-center gap-2">
              <span className="w-2 h-2 bg-blue-600 rounded-full inline-block"></span>
              {category}
            </h3>
            <div className="space-y-4">
              {questions.map(q => (
                <div key={q.control_id} className={`bg-white rounded-xl shadow p-5 border-l-4 ${
                  answers[q.control_id] === 'YES' ? 'border-green-400' :
                  answers[q.control_id] === 'PARTIAL' ? 'border-yellow-400' :
                  answers[q.control_id] === 'NO' ? 'border-red-400' :
                  answers[q.control_id] === 'NA' ? 'border-slate-300' :
                  'border-slate-200'}`}>
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="font-mono text-xs text-slate-400">{q.control_id}</span>
                        <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${SEVERITY_COLORS[q.severity_band]}`}>{q.severity_band}</span>
                      </div>
                      <p className="text-slate-800 font-medium text-sm">{q.question}</p>
                    </div>
                  </div>
                  <div className="flex gap-2 flex-wrap">
                    {ANSWER_OPTIONS.map(opt => (
                      <button key={opt.value}
                        onClick={() => setAnswers(prev => ({ ...prev, [q.control_id]: opt.value }))}
                        className={`px-4 py-1.5 rounded-lg border text-sm font-medium transition ${opt.color} ${
                          answers[q.control_id] === opt.value ? 'ring-2 ring-offset-1 ring-blue-500' : ''}`}>
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}

        {/* Submit */}
        <div className="sticky bottom-6 flex justify-end">
          <button onClick={handleSubmit} disabled={loading || answered < total}
            className="bg-blue-600 hover:bg-blue-700 text-white font-bold px-8 py-3 rounded-xl shadow-lg transition disabled:opacity-50">
            {loading ? 'Submitting...' : `Submit Assessment (${answered}/${total})`}
          </button>
        </div>
      </div>
    </div>
  )
}
