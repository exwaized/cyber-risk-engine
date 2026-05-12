'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { runQuery, VENDORS, type AttackType } from '@/lib/api'
import { Loader2, Play } from 'lucide-react'

const ATTACK_TYPES: { value: AttackType; label: string }[] = [
  { value: 'ransomware',      label: '🔒 Ransomware' },
  { value: 'data_breach',     label: '💾 Data Breach' },
  { value: 'supply_chain',    label: '🔗 Supply Chain' },
  { value: 'ddos',            label: '💥 DDoS' },
  { value: 'insider_threat',  label: '👤 Insider Threat' },
  { value: 'phishing',        label: '🎣 Phishing' },
]

export default function QueryPage() {
  const router = useRouter()
  const [vendorId, setVendorId] = useState('vendor_acme')
  const [attackType, setAttackType] = useState<AttackType>('ransomware')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [assumptions, setAssumptions] = useState({
    hourly_downtime_cost: 150000,
    recovery_cost_multiplier: 2.5,
    ransom_payment_estimate: 2300000,
    revenue_at_risk_per_hour: 200000,
    legal_penalty_rate: 0.02,
  })

  const handleSubmit = async () => {
    setLoading(true)
    setError('')
    try {
      const result = await runQuery({ vendor_id: vendorId, attack_type: attackType, financial_assumptions: assumptions })
      // Store result in sessionStorage for results page
      sessionStorage.setItem(`run_${result.run_id}`, JSON.stringify(result))
      router.push(`/results/${result.run_id}`)
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setLoading(false)
    }
  }

  const field = (label: string, key: keyof typeof assumptions, prefix = '$', step = 1000) => (
    <div>
      <label className="block text-xs text-muted mb-1.5">{label}</label>
      <div className="relative">
        <span className="absolute left-3 top-1/2 -translate-y-1/2 text-muted text-sm">{prefix}</span>
        <input type="number" step={step}
          value={assumptions[key]}
          onChange={e => setAssumptions(a => ({ ...a, [key]: parseFloat(e.target.value) || 0 }))}
          className="w-full bg-bg border border-border rounded-lg pl-7 pr-4 py-2.5 text-sm text-text focus:outline-none focus:border-accent transition-colors" />
      </div>
    </div>
  )

  return (
    <div className="p-8 max-w-3xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-semibold">Risk Query</h1>
        <p className="text-muted text-sm mt-1">Simulate a vendor cyber attack and analyze downstream impact</p>
      </div>

      <div className="bg-surface border border-border rounded-xl p-6 space-y-6">
        <div>
          <label className="block text-xs text-muted mb-1.5 uppercase tracking-wider">Target Vendor</label>
          <select value={vendorId} onChange={e => setVendorId(e.target.value)}
            className="w-full bg-bg border border-border rounded-lg px-4 py-2.5 text-sm text-text focus:outline-none focus:border-accent transition-colors">
            {VENDORS.map(v => <option key={v.id} value={v.id}>{v.name}</option>)}
          </select>
        </div>

        <div>
          <label className="block text-xs text-muted mb-2 uppercase tracking-wider">Attack Type</label>
          <div className="grid grid-cols-3 gap-2">
            {ATTACK_TYPES.map(({ value, label }) => (
              <button key={value} onClick={() => setAttackType(value)}
                className={`px-3 py-2.5 rounded-lg text-sm border transition-all text-left
                  ${attackType === value ? 'bg-accent/10 border-accent/40 text-accent' : 'border-border text-muted hover:border-border hover:text-text'}`}>
                {label}
              </button>
            ))}
          </div>
        </div>

        <div>
          <div className="text-xs text-muted uppercase tracking-wider mb-3">Financial Assumptions</div>
          <div className="grid grid-cols-2 gap-4">
            {field('Hourly Downtime Cost', 'hourly_downtime_cost')}
            {field('Revenue at Risk/hr', 'revenue_at_risk_per_hour')}
            {field('Ransom Payment Estimate', 'ransom_payment_estimate')}
            {field('Recovery Cost Multiplier', 'recovery_cost_multiplier', '×', 0.1)}
            {field('Legal Penalty Rate', 'legal_penalty_rate', '%', 0.01)}
          </div>
        </div>

        {error && (
          <div className="bg-danger/10 border border-danger/30 rounded-lg p-3 text-sm text-danger">{error}</div>
        )}

        <button onClick={handleSubmit} disabled={loading}
          className="w-full bg-accent text-bg font-semibold py-3 rounded-lg flex items-center justify-center gap-2 hover:bg-accent/90 transition-colors disabled:opacity-50">
          {loading ? <><Loader2 size={16} className="animate-spin" /> Analyzing...</> : <><Play size={16} /> Run Risk Analysis</>}
        </button>
      </div>

      <div className="bg-surface border border-border rounded-xl p-5 space-y-2">
        <div className="text-xs text-muted uppercase tracking-wider mb-3">Demo Scenarios</div>
        {[
          { vendor: 'vendor_acme',  attack: 'ransomware' as AttackType,    label: 'ACME Ransomware Attack' },
          { vendor: 'vendor_bolt',  attack: 'supply_chain' as AttackType,  label: 'Bolt Supply Chain Compromise' },
          { vendor: 'vendor_nexus', attack: 'data_breach' as AttackType,   label: 'Nexus Identity Breach' },
        ].map(s => (
          <button key={s.vendor} onClick={() => { setVendorId(s.vendor); setAttackType(s.attack) }}
            className="w-full text-left px-4 py-2.5 rounded-lg text-sm border border-border text-muted hover:border-accent/40 hover:text-text transition-all">
            {s.label}
          </button>
        ))}
      </div>
    </div>
  )
}
