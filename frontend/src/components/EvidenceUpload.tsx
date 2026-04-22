import { useState, useEffect } from 'react'
import api from '../api/client'

interface EvidenceRecord {
  evidence_id: number
  filename: string
  version: number
  evidence_type: string
  sufficiency_verdict: string
  confidence: number
  what_missing: string
  ai_reasoning: string
  recommendations: string
  created_at: string
}

const VERDICT_COLORS: Record<string, string> = {
  SUFFICIENT:   'bg-green-100 text-green-700',
  PARTIAL:      'bg-yellow-100 text-yellow-700',
  INSUFFICIENT: 'bg-red-100 text-red-700',
}

const VERDICT_ICONS: Record<string, string> = {
  SUFFICIENT:   '✅',
  PARTIAL:      '⚠️',
  INSUFFICIENT: '❌',
}

interface Props {
  controlId: string
  framework: string
}

function computeCoverage(records: EvidenceRecord[]): { score: number; label: string; color: string } {
  if (records.length === 0) return { score: 0, label: 'No Evidence', color: 'text-slate-400' }
  const weights = { SUFFICIENT: 1.0, PARTIAL: 0.5, INSUFFICIENT: 0.0 }
  const total = records.reduce((sum, r) => sum + (weights[r.sufficiency_verdict as keyof typeof weights] || 0), 0)
  const score = Math.round((total / records.length) * 100)
  if (score >= 75) return { score, label: 'Well Covered', color: 'text-green-600' }
  if (score >= 40) return { score, label: 'Partially Covered', color: 'text-yellow-600' }
  return { score, label: 'Insufficient Coverage', color: 'text-red-600' }
}

export default function EvidenceUpload({ controlId, framework }: Props) {
  const [records, setRecords]   = useState<EvidenceRecord[]>([])
  const [files, setFiles]       = useState<FileList | null>(null)
  const [loading, setLoading]   = useState(false)
  const [uploading, setUploading] = useState<string[]>([])
  const [expanded, setExpanded] = useState<number | null>(null)
  const [dupWarning, setDupWarning] = useState<string>('')

  useEffect(() => {
    api.get(`/api/v1/evidence/${controlId}`).then(res => setRecords(res.data)).catch(() => {})
  }, [controlId])

  const handleUpload = async () => {
    if (!files || files.length === 0) return
    setLoading(true)
    const newRecords: EvidenceRecord[] = []

    for (let i = 0; i < Math.min(files.length, 5); i++) {
      const file = files[i]
      setUploading(prev => [...prev, file.name])
      try {
        const form = new FormData()
        form.append('file', file)
        form.append('control_id', controlId)
        form.append('framework', framework)
        const res = await api.post('/api/v1/evidence/upload', form)
        newRecords.push(res.data)
      } catch (err: any) {
        const detail = err.response?.data?.detail
        if (detail?.message) {
          setDupWarning(`Duplicate detected: "${file.name}" is ${detail.similarity}% similar to "${detail.similar_to}"`)
        }
      }
      setUploading(prev => prev.filter(n => n !== file.name))
    }

    setRecords(prev => [...newRecords, ...prev])
    setFiles(null)
    setLoading(false)
  }

  const coverage = computeCoverage(records)

  return (
    <div className="mt-3 border-t border-slate-100 pt-3">
      <div className="flex items-center justify-between mb-2">
        <p className="text-sm font-semibold text-slate-700">Evidence</p>
        {records.length > 0 && (
          <div className="flex items-center gap-2">
            <div className="w-20 bg-slate-200 rounded-full h-1.5">
              <div className="bg-blue-500 h-1.5 rounded-full" style={{ width: `${coverage.score}%` }} />
            </div>
            <span className={`text-xs font-semibold ${coverage.color}`}>{coverage.score}% — {coverage.label}</span>
          </div>
        )}
      </div>

      {/* Upload */}
      <div className="flex gap-2 mb-3">
        <input type="file" accept=".pdf,.txt" multiple
          onChange={e => setFiles(e.target.files)}
          className="text-xs border border-slate-300 rounded-lg px-2 py-1 flex-1"
        />
        <button onClick={handleUpload} disabled={!files || loading}
          className="bg-blue-600 hover:bg-blue-700 text-white text-xs px-3 py-1 rounded-lg disabled:opacity-50 transition flex items-center gap-1">
          {loading ? (
            <><span className="w-3 h-3 border border-white border-t-transparent rounded-full animate-spin" /> Assessing...</>
          ) : 'Upload & Assess'}
        </button>
      </div>

      {/* Uploading progress */}
      {uploading.map(name => (
        <div key={name} className="flex items-center gap-2 text-xs text-slate-500 mb-1 animate-pulse">
          <span className="w-3 h-3 border border-blue-500 border-t-transparent rounded-full animate-spin" />
          Assessing {name}...
        </div>
      ))}

      {dupWarning && (
        <div className="mb-2 bg-orange-50 border border-orange-200 rounded-lg px-3 py-2">
          <p className="text-xs text-orange-700">{dupWarning}</p>
        </div>
      )}

      {records.length === 0 && !loading && (
        <p className="text-xs text-slate-400">No evidence uploaded yet. Upload up to 5 files.</p>
      )}

      {records.map(r => (
        <div key={r.evidence_id} className="border border-slate-200 rounded-lg mb-2 overflow-hidden">
          <div className="flex items-center justify-between px-3 py-2 bg-slate-50 cursor-pointer"
            onClick={() => setExpanded(expanded === r.evidence_id ? null : r.evidence_id)}>
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-400">v{r.version}</span>
              <span className="text-xs font-medium text-slate-700 truncate max-w-xs">{r.filename}</span>
              <span className="text-xs text-slate-400">{r.evidence_type}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${VERDICT_COLORS[r.sufficiency_verdict]}`}>
                {VERDICT_ICONS[r.sufficiency_verdict]} {r.sufficiency_verdict}
              </span>
              <span className="text-xs text-slate-400">{(r.confidence * 100).toFixed(0)}%</span>
              <span className="text-slate-400 text-xs">{expanded === r.evidence_id ? '▲' : '▼'}</span>
            </div>
          </div>
          {expanded === r.evidence_id && (
            <div className="px-3 py-3 space-y-2">
              {r.ai_reasoning && (
                <div>
                  <p className="text-xs font-semibold text-slate-600">AI Reasoning:</p>
                  <p className="text-xs text-slate-600">{r.ai_reasoning}</p>
                </div>
              )}
              {r.what_missing && (
                <div>
                  <p className="text-xs font-semibold text-red-600">What's Missing:</p>
                  <p className="text-xs text-red-600">{r.what_missing}</p>
                </div>
              )}
              {r.recommendations && (
                <div>
                  <p className="text-xs font-semibold text-blue-600">Recommendations:</p>
                  <p className="text-xs text-blue-600">{r.recommendations}</p>
                </div>
              )}
              <p className="text-xs text-slate-400">{new Date(r.created_at).toLocaleString()}</p>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
