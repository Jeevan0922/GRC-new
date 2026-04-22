import { useState, useEffect } from 'react'
import api from '../api/client'
import Navbar from '../components/Navbar'
import MobileNav from '../components/MobileNav'
import { SkeletonRow } from '../components/Skeleton'

interface DiffSummary {
  total: number; improved: number; regressed: number
  unchanged: number; new: number; resolved: number
  overall_delta: number; old_score: number; new_score: number
}
interface DiffResult {
  control_id: string; title: string; section: string; severity_band: string
  old_status: string; new_status: string; old_score: number; new_score: number
  score_delta: number; change_type: string; old_chunk: string; new_chunk: string
  text_diff: string[]; word_diff: Array<{type: string; text: string}>; remediation: string[]
}
interface PolicyVersion {
  id: number; policy_name: string; version_number: number
  filename: string; framework: string; compliance_percentage: number; created_at: string
}

const CHANGE_COLORS: Record<string, string> = {
  IMPROVED: 'bg-green-100 text-green-700 border-green-200',
  REGRESSED: 'bg-red-100 text-red-700 border-red-200',
  UNCHANGED: 'bg-slate-100 text-slate-600 border-slate-200',
  NEW: 'bg-blue-100 text-blue-700 border-blue-200',
  RESOLVED: 'bg-purple-100 text-purple-700 border-purple-200',
}
const CHANGE_ICONS: Record<string, string> = {
  IMPROVED: '↑', REGRESSED: '↓', UNCHANGED: '→', NEW: '+', RESOLVED: '✓',
}
const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: 'bg-red-100 text-red-700', HIGH: 'bg-orange-100 text-orange-700',
  MEDIUM: 'bg-yellow-100 text-yellow-700', LOW: 'bg-green-100 text-green-700',
}

export default function Diff() {
  const [tab, setTab] = useState<'upload' | 'versions'>('upload')

  // ── File upload tab state ──
  const [oldFile, setOldFile] = useState<File | null>(null)
  const [newFile, setNewFile] = useState<File | null>(null)
  const [framework, setFramework] = useState('DPDP')
  const [orgName, setOrgName] = useState('')

  // ── Versions tab state ──
  const [versions, setVersions] = useState<PolicyVersion[]>([])
  const [versionsLoading, setVersionsLoading] = useState(false)
  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [uploadPolicyName, setUploadPolicyName] = useState('')
  const [uploadFramework, setUploadFramework] = useState('DPDP')
  const [uploading, setUploading] = useState(false)
  const [uploadMsg, setUploadMsg] = useState('')
  const [oldVersionId, setOldVersionId] = useState<number | ''>('')
  const [newVersionId, setNewVersionId] = useState<number | ''>('')

  // ── Shared results state ──
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [summary, setSummary] = useState<DiffSummary | null>(null)
  const [results, setResults] = useState<DiffResult[]>([])
  const [filter, setFilter] = useState('ALL')
  const [expanded, setExpanded] = useState<string | null>(null)
  const [diffMeta, setDiffMeta] = useState<{ old: string; new: string } | null>(null)

  // Load versions when tab switches
  useEffect(() => {
    if (tab === 'versions') fetchVersions()
  }, [tab])

  const fetchVersions = async () => {
    setVersionsLoading(true)
    try {
      const res = await api.get('/api/v1/policies/versions')
      setVersions(res.data)
    } catch { /* silent */ }
    finally { setVersionsLoading(false) }
  }

  const handleUploadVersion = async () => {
    if (!uploadFile || !uploadPolicyName) { setUploadMsg('Fill in policy name and select a file.'); return }
    setUploading(true); setUploadMsg('')
    try {
      const form = new FormData()
      form.append('file', uploadFile)
      form.append('policy_name', uploadPolicyName)
      form.append('framework', uploadFramework)
      await api.post('/api/v1/policies/versions', form)
      setUploadMsg('✅ Version saved!')
      setUploadFile(null); setUploadPolicyName('')
      fetchVersions()
    } catch { setUploadMsg('❌ Upload failed.') }
    finally { setUploading(false) }
  }

  const handleDeleteVersion = async (id: number) => {
    if (!confirm('Delete this version?')) return
    await api.delete(`/api/v1/policies/versions/${id}`)
    fetchVersions()
  }

  // ── File upload diff ──
  const handleFileDiff = async () => {
    if (!oldFile || !newFile || !orgName) { setError('Fill in all fields and select both files'); return }
    setLoading(true); setError(''); setSummary(null); setResults([])
    try {
      const form = new FormData()
      form.append('old_file', oldFile)
      form.append('new_file', newFile)
      form.append('framework', framework)
      form.append('organisation_name', orgName)
      const res = await api.post('/api/v1/policies/diff', form)
      setSummary(res.data.summary); setResults(res.data.results)
      setDiffMeta({ old: oldFile.name, new: newFile.name })
    } catch { setError('Diff analysis failed. Check your files and try again.') }
    finally { setLoading(false) }
  }

  // ── Version diff ──
  const handleVersionDiff = async () => {
    if (!oldVersionId || !newVersionId) { setError('Select both versions to compare'); return }
    if (oldVersionId === newVersionId) { setError('Select two different versions'); return }
    setLoading(true); setError(''); setSummary(null); setResults([])
    try {
      const form = new FormData()
      form.append('old_version_id', String(oldVersionId))
      form.append('new_version_id', String(newVersionId))
      const res = await api.post('/api/v1/policies/diff/versions', form)
      setSummary(res.data.summary); setResults(res.data.results)
      setDiffMeta({
        old: `${res.data.old_version.policy_name} v${res.data.old_version.version_number}`,
        new: `${res.data.new_version.policy_name} v${res.data.new_version.version_number}`,
      })
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Diff failed.')
    } finally { setLoading(false) }
  }

  const filtered = results.filter(r => filter === 'ALL' || r.change_type === filter)

  // Group versions by policy_name for the dropdowns
  const grouped = versions.reduce<Record<string, PolicyVersion[]>>((acc, v) => {
    if (!acc[v.policy_name]) acc[v.policy_name] = []
    acc[v.policy_name].push(v)
    return acc
  }, {})

  return (
    <div className="min-h-screen bg-slate-50 pb-20 md:pb-0">
      <Navbar />
      <div className="max-w-6xl mx-auto px-4 md:px-6 py-8">
        <h2 className="text-2xl font-bold text-slate-800 mb-2">Policy Diff Analyser</h2>
        <p className="text-slate-500 text-sm mb-6">Compare two versions of a policy to see what improved, regressed or changed.</p>

        {/* Tab switcher */}
        <div className="flex gap-2 mb-6">
          <button onClick={() => setTab('upload')}
            className={`px-4 py-2 rounded-lg text-sm font-semibold transition ${tab === 'upload' ? 'bg-blue-600 text-white' : 'bg-white border border-slate-300 text-slate-600 hover:bg-slate-50'}`}>
            📂 Upload Files
          </button>
          <button onClick={() => setTab('versions')}
            className={`px-4 py-2 rounded-lg text-sm font-semibold transition ${tab === 'versions' ? 'bg-blue-600 text-white' : 'bg-white border border-slate-300 text-slate-600 hover:bg-slate-50'}`}>
            🗂 Saved Versions
          </button>
        </div>

        {/* ── Upload Files Tab ── */}
        {tab === 'upload' && (
          <div className="bg-white rounded-2xl shadow p-6 mb-8 border border-slate-100">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Old Policy Version</label>
                <input type="file" accept=".pdf,.txt" onChange={e => setOldFile(e.target.files?.[0] || null)}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm" />
                {oldFile && <p className="text-xs text-slate-500 mt-1">📄 {oldFile.name}</p>}
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">New Policy Version</label>
                <input type="file" accept=".pdf,.txt" onChange={e => setNewFile(e.target.files?.[0] || null)}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm" />
                {newFile && <p className="text-xs text-slate-500 mt-1">📄 {newFile.name}</p>}
              </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <input type="text" placeholder="Organisation Name" value={orgName}
                onChange={e => setOrgName(e.target.value)}
                className="border border-slate-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
              <select value={framework} onChange={e => setFramework(e.target.value)}
                className="border border-slate-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                <option value="DPDP">DPDP Act 2023</option>
                <option value="SOC2">SOC 2 Type II</option>
                <option value="GDPR">GDPR (EU 2016/679)</option>
              </select>
              <button onClick={handleFileDiff} disabled={loading}
                className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2.5 rounded-lg transition disabled:opacity-50 text-sm flex items-center justify-center gap-2">
                {loading ? <><span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />Analysing...</> : '🔍 Compare Policies'}
              </button>
            </div>
            {error && <div className="mt-3 bg-red-50 border border-red-200 rounded-lg px-4 py-2"><p className="text-red-600 text-sm">{error}</p></div>}
          </div>
        )}

        {/* ── Saved Versions Tab ── */}
        {tab === 'versions' && (
          <div className="space-y-6 mb-8">

            {/* Save a new version */}
            <div className="bg-white rounded-2xl shadow p-6 border border-slate-100">
              <h3 className="font-semibold text-slate-800 mb-4">💾 Save a Policy Version</h3>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                <input type="text" placeholder="Policy Name (e.g. Privacy Policy)"
                  value={uploadPolicyName} onChange={e => setUploadPolicyName(e.target.value)}
                  className="border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
                <select value={uploadFramework} onChange={e => setUploadFramework(e.target.value)}
                  className="border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                  <option value="DPDP">DPDP Act 2023</option>
                  <option value="SOC2">SOC 2 Type II</option>
                  <option value="GDPR">GDPR (EU 2016/679)</option>
                </select>
                <input type="file" accept=".pdf,.txt" onChange={e => setUploadFile(e.target.files?.[0] || null)}
                  className="border border-slate-300 rounded-lg px-3 py-2 text-sm" />
                <button onClick={handleUploadVersion} disabled={uploading}
                  className="bg-green-600 hover:bg-green-700 text-white font-semibold py-2 rounded-lg transition disabled:opacity-50 text-sm flex items-center justify-center gap-2">
                  {uploading ? <><span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />Saving...</> : '⬆ Save Version'}
                </button>
              </div>
              {uploadMsg && <p className={`mt-2 text-sm ${uploadMsg.startsWith('✅') ? 'text-green-600' : 'text-red-600'}`}>{uploadMsg}</p>}
            </div>

            {/* Compare two saved versions */}
            <div className="bg-white rounded-2xl shadow p-6 border border-slate-100">
              <h3 className="font-semibold text-slate-800 mb-4">🔍 Compare Saved Versions</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Old Version</label>
                  <select value={oldVersionId} onChange={e => setOldVersionId(Number(e.target.value) || '')}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                    <option value="">Select version...</option>
                    {Object.entries(grouped).map(([name, vers]) => (
                      <optgroup key={name} label={name}>
                        {vers.map(v => (
                          <option key={v.id} value={v.id}>
                            v{v.version_number} — {v.filename} ({v.compliance_percentage.toFixed(1)}%)
                          </option>
                        ))}
                      </optgroup>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">New Version</label>
                  <select value={newVersionId} onChange={e => setNewVersionId(Number(e.target.value) || '')}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                    <option value="">Select version...</option>
                    {Object.entries(grouped).map(([name, vers]) => (
                      <optgroup key={name} label={name}>
                        {vers.map(v => (
                          <option key={v.id} value={v.id}>
                            v{v.version_number} — {v.filename} ({v.compliance_percentage.toFixed(1)}%)
                          </option>
                        ))}
                      </optgroup>
                    ))}
                  </select>
                </div>
                <div className="flex items-end">
                  <button onClick={handleVersionDiff} disabled={loading}
                    className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 rounded-lg transition disabled:opacity-50 text-sm flex items-center justify-center gap-2">
                    {loading ? <><span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />Analysing...</> : '🔍 Compare Versions'}
                  </button>
                </div>
              </div>
              {error && <div className="mt-3 bg-red-50 border border-red-200 rounded-lg px-4 py-2"><p className="text-red-600 text-sm">{error}</p></div>}
            </div>

            {/* Saved versions list */}
            <div className="bg-white rounded-2xl shadow border border-slate-100 overflow-hidden">
              <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
                <h3 className="font-semibold text-slate-800">Saved Versions ({versions.length})</h3>
                <button onClick={fetchVersions} className="text-xs text-blue-600 hover:underline">Refresh</button>
              </div>
              {versionsLoading ? (
                <div className="p-4 space-y-2">{[...Array(3)].map((_, i) => <SkeletonRow key={i} />)}</div>
              ) : versions.length === 0 ? (
                <div className="p-8 text-center text-slate-400 text-sm">No saved versions yet. Upload a policy above to get started.</div>
              ) : (
                <div className="divide-y divide-slate-100">
                  {versions.map(v => (
                    <div key={v.id} className="px-6 py-3 flex items-center justify-between hover:bg-slate-50">
                      <div className="flex items-center gap-3">
                        <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full font-semibold">v{v.version_number}</span>
                        <div>
                          <p className="text-sm font-semibold text-slate-800">{v.policy_name}</p>
                          <p className="text-xs text-slate-500">{v.filename} · {v.framework} · {v.compliance_percentage.toFixed(1)}% compliant</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="text-xs text-slate-400">{new Date(v.created_at).toLocaleDateString()}</span>
                        <button onClick={() => handleDeleteVersion(v.id)}
                          className="text-xs text-red-500 hover:text-red-700 transition">Delete</button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* ── Loading skeletons ── */}
        {loading && (
          <div className="bg-white rounded-2xl shadow overflow-hidden">
            {[...Array(6)].map((_, i) => <SkeletonRow key={i} />)}
          </div>
        )}

        {/* ── Results ── */}
        {!loading && summary && (
          <>
            {/* Score Delta Banner */}
            <div className={`rounded-2xl p-6 mb-8 border ${summary.overall_delta >= 0 ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'}`}>
              <div className="flex items-center justify-between flex-wrap gap-4">
                <div>
                  <h3 className="text-lg font-bold text-slate-800">Overall Compliance Change</h3>
                  {diffMeta && <p className="text-slate-500 text-sm">{diffMeta.old} → {diffMeta.new}</p>}
                </div>
                <div className="flex items-center gap-6">
                  <div className="text-center">
                    <p className="text-xs text-slate-500">Old Score</p>
                    <p className="text-2xl font-bold text-slate-700">{summary.old_score}%</p>
                  </div>
                  <div className="text-center">
                    <p className={`text-4xl font-bold ${summary.overall_delta >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                      {summary.overall_delta >= 0 ? '+' : ''}{summary.overall_delta}%
                    </p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs text-slate-500">New Score</p>
                    <p className="text-2xl font-bold text-slate-700">{summary.new_score}%</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Change Summary Cards */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-8">
              {[
                { key: 'improved',  label: 'Improved',  color: 'text-green-600',  bg: 'bg-green-50',  value: summary.improved },
                { key: 'regressed', label: 'Regressed', color: 'text-red-600',    bg: 'bg-red-50',    value: summary.regressed },
                { key: 'unchanged', label: 'Unchanged', color: 'text-slate-600',  bg: 'bg-slate-50',  value: summary.unchanged },
                { key: 'new',       label: 'New',       color: 'text-blue-600',   bg: 'bg-blue-50',   value: summary.new },
                { key: 'resolved',  label: 'Resolved',  color: 'text-purple-600', bg: 'bg-purple-50', value: summary.resolved },
              ].map(s => (
                <div key={s.key} className={`${s.bg} rounded-2xl shadow p-4 text-center border border-slate-100`}>
                  <p className={`text-3xl font-bold ${s.color}`}>{s.value}</p>
                  <p className="text-slate-500 text-xs mt-1">{s.label}</p>
                </div>
              ))}
            </div>

            {/* Filter */}
            <div className="flex gap-2 mb-4 flex-wrap">
              {['ALL', 'IMPROVED', 'REGRESSED', 'UNCHANGED', 'NEW', 'RESOLVED'].map(f => (
                <button key={f} onClick={() => setFilter(f)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${filter === f ? 'bg-slate-800 text-white' : 'bg-white text-slate-600 border border-slate-300 hover:bg-slate-50'}`}>
                  {CHANGE_ICONS[f] || '🔍'} {f}
                </button>
              ))}
            </div>

            {/* Diff Table */}
            <div className="bg-white rounded-2xl shadow overflow-hidden border border-slate-100">
              <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
                <h3 className="text-lg font-bold text-slate-800">Control Changes</h3>
                <span className="text-sm text-slate-500">{filtered.length} controls</span>
              </div>
              <div className="divide-y divide-slate-100">
                {filtered.map(r => (
                  <div key={r.control_id} className="px-6 py-4 hover:bg-slate-50 transition">
                    <div className="flex items-center justify-between cursor-pointer"
                      onClick={() => setExpanded(expanded === r.control_id ? null : r.control_id)}>
                      <div className="flex items-center gap-3 flex-wrap">
                        <span className="font-mono text-xs text-slate-400 bg-slate-100 px-2 py-0.5 rounded">{r.control_id}</span>
                        <span className="font-semibold text-slate-800 text-sm">{r.title}</span>
                        <span className={`text-xs px-2 py-1 rounded-full font-semibold ${SEVERITY_COLORS[r.severity_band] || ''}`}>{r.severity_band}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-slate-500">{(r.old_score * 100).toFixed(0)}%</span>
                        <span className="text-slate-400">→</span>
                        <span className="text-xs text-slate-500">{(r.new_score * 100).toFixed(0)}%</span>
                        <span className={`text-xs px-2 py-1 rounded-full font-semibold border ${CHANGE_COLORS[r.change_type] || ''}`}>
                          {CHANGE_ICONS[r.change_type]} {r.change_type}
                        </span>
                        <span className="text-slate-400 text-xs">{expanded === r.control_id ? '▲' : '▼'}</span>
                      </div>
                    </div>

                    {expanded === r.control_id && (
                      <div className="mt-4 space-y-3">
                        <div className="grid grid-cols-2 gap-3">
                          <div className="bg-slate-50 rounded-lg p-3">
                            <p className="text-xs font-semibold text-slate-500 mb-1">Old Policy</p>
                            <p className="text-xs text-slate-700 italic">"{r.old_chunk}"</p>
                            <p className="text-xs text-slate-500 mt-1">Status: <span className="font-semibold">{r.old_status}</span></p>
                          </div>
                          <div className="bg-slate-50 rounded-lg p-3">
                            <p className="text-xs font-semibold text-slate-500 mb-1">New Policy</p>
                            <p className="text-xs text-slate-700 italic">"{r.new_chunk}"</p>
                            <p className="text-xs text-slate-500 mt-1">Status: <span className="font-semibold">{r.new_status}</span></p>
                          </div>
                        </div>
                        {r.word_diff && r.word_diff.length > 0 && (
                          <div className="bg-slate-50 rounded-lg p-3">
                            <p className="text-xs font-semibold text-slate-600 mb-2">📝 Word-level Changes:</p>
                            <p className="text-xs leading-relaxed font-mono">
                              {r.word_diff.map((token, i) => (
                                <span key={i} className={
                                  token.type === 'insert' ? 'bg-green-200 text-green-800 rounded px-0.5' :
                                  token.type === 'delete' ? 'bg-red-200 text-red-800 line-through rounded px-0.5' :
                                  'text-slate-700'
                                }>{token.text}</span>
                              ))}
                            </p>
                          </div>
                        )}
                        {r.change_type === 'REGRESSED' && r.remediation.length > 0 && (
                          <div className="bg-red-50 rounded-lg p-3">
                            <p className="text-xs font-semibold text-red-700 mb-1">⚠ Remediation Required:</p>
                            {r.remediation.map((step, i) => (
                              <p key={i} className="text-xs text-red-600">• {step}</p>
                            ))}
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
      <MobileNav />
    </div>
  )
}
