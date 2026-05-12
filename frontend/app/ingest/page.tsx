'use client'
import { useState, useRef } from 'react'
import { Upload, CheckCircle, AlertCircle, Loader2 } from 'lucide-react'

const DOC_TYPES = [
  'incident_report', 'ransomware_report', 'vendor_contract',
  'insurance_policy', 'soc2_report', 'sec_filing', 'mitre_attack', 'security_policy',
]

interface Result { document_id: string; chunks_created: number; status: string }

export default function IngestPage() {
  const [docType, setDocType] = useState('incident_report')
  const [sourceName, setSourceName] = useState('')
  const [vendorName, setVendorName] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<Result | null>(null)
  const [error, setError] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)

  const toBase64 = (f: File): Promise<string> => new Promise((res, rej) => {
    const r = new FileReader()
    r.onload = () => res((r.result as string).split(',')[1])
    r.onerror = rej
    r.readAsDataURL(f)
  })

  const handleSubmit = async () => {
    if (!file) { setError('Please select a file'); return }
    setLoading(true); setError(''); setResult(null)
    try {
      const base64 = await toBase64(file)
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/ingest`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          document_type: docType,
          file_base64: base64,
          metadata: { source_name: sourceName || file.name, vendor_name: vendorName, date: new Date().toISOString().split('T')[0] },
        }),
      })
      if (!res.ok) throw new Error(await res.text())
      setResult(await res.json())
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e))
    } finally { setLoading(false) }
  }

  return (
    <div className="p-8 max-w-2xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-semibold">Document Ingestion</h1>
        <p className="text-muted text-sm mt-1">Upload cyber incident reports, insurance policies, and compliance documents</p>
      </div>

      <div className="bg-surface border border-border rounded-xl p-6 space-y-5">
        <div>
          <label className="block text-xs text-muted mb-1.5 uppercase tracking-wider">Document Type</label>
          <select value={docType} onChange={e => setDocType(e.target.value)}
            className="w-full bg-bg border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-accent">
            {DOC_TYPES.map(t => <option key={t} value={t}>{t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}</option>)}
          </select>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-xs text-muted mb-1.5">Source Name</label>
            <input value={sourceName} onChange={e => setSourceName(e.target.value)} placeholder="e.g. ACME Ransomware 2024"
              className="w-full bg-bg border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-accent" />
          </div>
          <div>
            <label className="block text-xs text-muted mb-1.5">Vendor Name (optional)</label>
            <input value={vendorName} onChange={e => setVendorName(e.target.value)} placeholder="e.g. vendor_acme"
              className="w-full bg-bg border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-accent" />
          </div>
        </div>

        <div>
          <label className="block text-xs text-muted mb-1.5">File (PDF or TXT)</label>
          <div onClick={() => fileRef.current?.click()}
            className="border-2 border-dashed border-border rounded-lg p-8 text-center cursor-pointer hover:border-accent/50 transition-colors">
            <Upload size={24} className="mx-auto mb-2 text-muted" />
            <p className="text-sm text-muted">{file ? file.name : 'Click to upload or drag & drop'}</p>
            {file && <p className="text-xs text-muted mt-1">{(file.size / 1024).toFixed(0)} KB</p>}
          </div>
          <input ref={fileRef} type="file" accept=".pdf,.txt,.md" className="hidden"
            onChange={e => setFile(e.target.files?.[0] || null)} />
        </div>

        {error && <div className="bg-danger/10 border border-danger/30 rounded-lg p-3 text-sm text-danger flex items-center gap-2"><AlertCircle size={14} />{error}</div>}

        {result && (
          <div className="bg-success/10 border border-success/30 rounded-lg p-4 flex items-start gap-3">
            <CheckCircle size={16} className="text-success flex-shrink-0 mt-0.5" />
            <div>
              <div className="text-sm text-success font-medium">Document ingested successfully</div>
              <div className="text-xs text-muted mt-1 font-mono">{result.document_id}</div>
              <div className="text-xs text-muted">{result.chunks_created} chunks created</div>
            </div>
          </div>
        )}

        <button onClick={handleSubmit} disabled={loading || !file}
          className="w-full bg-accent text-bg font-semibold py-3 rounded-lg flex items-center justify-center gap-2 hover:bg-accent/90 transition-colors disabled:opacity-50">
          {loading ? <><Loader2 size={16} className="animate-spin" />Ingesting…</> : <><Upload size={16} />Ingest Document</>}
        </button>
      </div>

      <div className="bg-surface border border-border rounded-xl p-5">
        <div className="text-xs text-muted uppercase tracking-wider mb-3">Supported Document Types</div>
        <div className="grid grid-cols-2 gap-2">
          {[
            ['Incident Reports', 'Ransomware and breach reports'],
            ['Insurance Policies', 'Coverage terms and exclusions'],
            ['SOC 2 Reports', 'Vendor compliance documentation'],
            ['SEC Filings', '8-K and 10-K cyber disclosures'],
            ['Vendor Contracts', 'SLAs and security addendums'],
            ['MITRE ATT&CK', 'Threat intelligence framework'],
          ].map(([title, desc]) => (
            <div key={title} className="text-xs">
              <div className="text-text font-medium">{title}</div>
              <div className="text-muted">{desc}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
