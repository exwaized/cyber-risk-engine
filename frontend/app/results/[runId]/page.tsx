'use client'
import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import type { QueryResponse } from '@/lib/api'
import { fmt, riskColor } from '@/lib/api'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'
import { AlertTriangle, Shield, TrendingUp, ChevronDown, ChevronUp, FileText } from 'lucide-react'
import dynamic from 'next/dynamic'

const PropagationGraph = dynamic(() => import('@/components/PropagationGraph'), { ssr: false })

function Skeleton({ className = '' }: { className?: string }) {
  return <div className={`bg-border/40 rounded animate-pulse ${className}`} />
}

function Section({ title, icon: Icon, children }: { title: string; icon?: React.ElementType; children: React.ReactNode }) {
  return (
    <div className="bg-surface border border-border rounded-xl overflow-hidden">
      <div className="px-5 py-4 border-b border-border flex items-center gap-2">
        {Icon && <Icon size={15} className="text-accent" />}
        <h2 className="text-sm font-semibold">{title}</h2>
      </div>
      <div className="p-5">{children}</div>
    </div>
  )
}

function CitationCard({ chunk }: { chunk: { source_name: string; excerpt: string; confidence: number; source_type: string } }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="border border-border rounded-lg overflow-hidden">
      <button onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between px-4 py-3 text-sm hover:bg-border/20 transition-colors">
        <div className="flex items-center gap-2 min-w-0">
          <FileText size={13} className="text-muted flex-shrink-0" />
          <span className="text-text font-medium truncate">{chunk.source_name}</span>
          <span className="text-xs text-muted flex-shrink-0 font-mono bg-bg px-1.5 py-0.5 rounded">{chunk.source_type}</span>
        </div>
        <div className="flex items-center gap-3 flex-shrink-0">
          <span className="text-xs text-success font-mono">{(chunk.confidence * 100).toFixed(0)}%</span>
          {open ? <ChevronUp size={13} className="text-muted" /> : <ChevronDown size={13} className="text-muted" />}
        </div>
      </button>
      {open && <div className="px-4 pb-4 text-xs text-muted leading-relaxed border-t border-border pt-3">{chunk.excerpt}</div>}
    </div>
  )
}

export default function ResultsPage() {
  const { runId } = useParams<{ runId: string }>()
  const [data, setData] = useState<QueryResponse | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const stored = sessionStorage.getItem(`run_${runId}`)
    if (stored) { setData(JSON.parse(stored)); setLoading(false) }
    else setLoading(false)
  }, [runId])

  if (loading) return (
    <div className="p-8 space-y-4">
      <Skeleton className="h-8 w-64" />
      <div className="grid grid-cols-3 gap-4">{[...Array(3)].map((_, i) => <Skeleton key={i} className="h-32" />)}</div>
      <Skeleton className="h-64" />
      <Skeleton className="h-96" />
    </div>
  )

  if (!data) return (
    <div className="p-8 text-muted text-sm">Result not found. <a href="/query" className="text-accent hover:underline">Run a new query</a></div>
  )

  const { propagation_chain, risk_scores, financial_breakdown: fb, coverage_analysis: ca, executive_report: er, citations } = data

  // Financial chart data
  const financialData = fb?.line_items.map(i => ({ name: i.category.replace(/ /g, '\n'), p50: i.p50, p90: i.p90, p99: i.p99 })) || []

  // Coverage donut data
  const coverageData = ca ? [
    { name: 'Insured', value: ca.total_insured, color: '#10b981' },
    { name: 'Uninsured', value: ca.total_uninsured, color: '#ef4444' },
  ] : []

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold">Risk Analysis Report</h1>
            <span className={`text-xs px-2 py-1 rounded font-mono border ${data.status === 'complete' ? 'text-success border-success/30 bg-success/10' : 'text-warn border-warn/30 bg-warn/10'}`}>
              {data.status}
            </span>
          </div>
          <p className="text-muted text-sm mt-1 font-mono">{data.vendor_id} · {data.attack_type} · {data.duration_seconds}s</p>
        </div>
        {data.errors.length > 0 && (
          <div className="text-xs text-warn border border-warn/30 bg-warn/10 px-3 py-2 rounded-lg">
            {data.errors.length} partial error(s)
          </div>
        )}
      </div>

      {/* KPI row */}
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: 'Blast Radius', value: `${data.blast_radius} systems`, color: 'text-warn', icon: AlertTriangle },
          { label: 'P90 Exposure', value: fb ? fmt(fb.total_p90) : '—', color: 'text-danger', icon: TrendingUp },
          { label: 'Total Insured', value: ca ? fmt(ca.total_insured) : '—', color: 'text-success', icon: Shield },
          { label: 'Coverage Gap', value: ca ? `${ca.coverage_gap_pct.toFixed(1)}%` : '—', color: 'text-accent', icon: Shield },
        ].map(({ label, value, color, icon: Icon }) => (
          <div key={label} className="bg-surface border border-border rounded-xl p-5">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs text-muted uppercase tracking-wider">{label}</span>
              <Icon size={14} className={color} />
            </div>
            <div className={`text-xl font-semibold font-mono ${color}`}>{value}</div>
          </div>
        ))}
      </div>

      {/* 1. Propagation Graph */}
      <Section title="Dependency Propagation Graph">
        <div className="h-80 border border-border rounded-lg overflow-hidden">
          <PropagationGraph nodes={propagation_chain} riskScores={risk_scores} vendorId={data.vendor_id} />
        </div>
      </Section>

      {/* 2. Impacted Systems Table */}
      <Section title="Impacted Systems" icon={AlertTriangle}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-muted border-b border-border">
                <th className="text-left pb-3">System</th>
                <th className="text-left pb-3">Type</th>
                <th className="text-left pb-3">Hop</th>
                <th className="text-left pb-3">Propagation %</th>
                <th className="text-left pb-3">Risk Score</th>
                <th className="text-left pb-3">Est. Downtime</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/50">
              {propagation_chain.map(node => {
                const score = risk_scores[node.node_id]
                return (
                  <tr key={node.node_id} className="hover:bg-border/10 transition-colors">
                    <td className="py-3 font-medium text-text">{node.name}</td>
                    <td className="py-3 text-muted text-xs font-mono">{node.node_type}</td>
                    <td className="py-3 text-muted">+{node.hop_distance}</td>
                    <td className="py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-16 bg-border rounded-full h-1.5">
                          <div className="h-1.5 rounded-full bg-accent" style={{ width: `${node.propagation_probability * 100}%` }} />
                        </div>
                        <span className="text-xs font-mono">{(node.propagation_probability * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td className="py-3">
                      {score ? (
                        <span className="font-mono text-sm font-semibold" style={{ color: riskColor(score.composite_score) }}>
                          {score.composite_score.toFixed(1)}
                        </span>
                      ) : '—'}
                    </td>
                    <td className="py-3 text-muted text-xs font-mono">
                      {node.estimated_downtime_hours ? `${node.estimated_downtime_hours}h` : '—'}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </Section>

      {/* 3. Financial + 4. Insurance side by side */}
      <div className="grid grid-cols-2 gap-6">
        <Section title="Financial Exposure" icon={TrendingUp}>
          <div className="space-y-4">
            <div className="grid grid-cols-3 gap-3 text-center">
              {fb && [
                { label: 'P50', val: fb.total_p50, color: 'text-text' },
                { label: 'P90', val: fb.total_p90, color: 'text-warn' },
                { label: 'P99', val: fb.total_p99, color: 'text-danger' },
              ].map(({ label, val, color }) => (
                <div key={label} className="bg-bg border border-border rounded-lg p-3">
                  <div className="text-xs text-muted mb-1">{label}</div>
                  <div className={`font-mono font-semibold ${color}`}>{fmt(val)}</div>
                </div>
              ))}
            </div>
            <ResponsiveContainer width="100%" height={160}>
              <BarChart data={financialData} margin={{ left: -20 }}>
                <XAxis dataKey="name" tick={{ fontSize: 9, fill: '#4a6080' }} />
                <YAxis tickFormatter={v => `$${(v/1000).toFixed(0)}K`} tick={{ fontSize: 9, fill: '#4a6080' }} />
                <Tooltip formatter={(v: number) => fmt(v)} contentStyle={{ background: '#0f1829', border: '1px solid #1e2d45', borderRadius: 8 }} />
                <Bar dataKey="p50" fill="#3b82f6" radius={[2, 2, 0, 0]} />
                <Bar dataKey="p90" fill="#f59e0b" radius={[2, 2, 0, 0]} />
                <Bar dataKey="p99" fill="#ef4444" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Section>

        <Section title="Insurance Coverage" icon={Shield}>
          {ca ? (
            <div className="space-y-4">
              <div className="flex items-center justify-center">
                <PieChart width={160} height={160}>
                  <Pie data={coverageData} cx={80} cy={80} innerRadius={50} outerRadius={75} dataKey="value" strokeWidth={0}>
                    {coverageData.map((entry, i) => <Cell key={i} fill={entry.color} />)}
                  </Pie>
                </PieChart>
                <div className="space-y-2 ml-4">
                  <div><div className="text-xs text-muted">Insured</div><div className="font-mono text-success font-semibold">{fmt(ca.total_insured)}</div></div>
                  <div><div className="text-xs text-muted">Uninsured</div><div className="font-mono text-danger font-semibold">{fmt(ca.total_uninsured)}</div></div>
                  <div><div className="text-xs text-muted">Gap</div><div className="font-mono text-warn font-semibold">{ca.coverage_gap_pct.toFixed(1)}%</div></div>
                </div>
              </div>
              <p className="text-xs text-muted leading-relaxed border-t border-border pt-3">{ca.gap_summary}</p>
            </div>
          ) : <div className="text-muted text-sm">No coverage data</div>}
        </Section>
      </div>

      {/* 5. Executive Summary */}
      {er && (
        <Section title="Executive Summary">
          <div className="space-y-4 text-sm leading-relaxed">
            <div className="bg-accent/5 border border-accent/20 rounded-lg p-4">
              <p className="text-text">{er.executive_summary}</p>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div><h3 className="text-xs text-muted uppercase tracking-wider mb-2">Incident Scope</h3><p className="text-sm text-text/80">{er.incident_scope}</p></div>
              <div><h3 className="text-xs text-muted uppercase tracking-wider mb-2">Impact Analysis</h3><p className="text-sm text-text/80">{er.impact_analysis}</p></div>
            </div>
          </div>
        </Section>
      )}

      {/* 6. Mitigation Recommendations */}
      {er?.recommended_actions && er.recommended_actions.length > 0 && (
        <Section title="Mitigation Recommendations">
          <div className="space-y-3">
            {er.recommended_actions.map((action, i) => (
              <div key={i} className="flex gap-4 p-4 border border-border rounded-lg hover:border-accent/30 transition-colors">
                <div className="flex-shrink-0 w-7 h-7 rounded-full bg-accent/10 border border-accent/30 flex items-center justify-center text-xs font-mono text-accent font-bold">
                  {action.priority}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-sm text-text">{action.action}</div>
                  {action.rationale && <div className="text-xs text-muted mt-1">{action.rationale}</div>}
                </div>
                <div className="flex-shrink-0 text-right space-y-1">
                  <div className="text-xs font-mono text-warn">{action.estimated_cost}</div>
                  <div className="text-xs text-muted">{action.timeline}</div>
                </div>
              </div>
            ))}
          </div>
        </Section>
      )}

      {/* 7. Evidence Citations */}
      {citations.length > 0 && (
        <Section title="Supporting Evidence" icon={FileText}>
          <div className="space-y-2">
            {citations.map((c, i) => <CitationCard key={i} chunk={c} />)}
          </div>
        </Section>
      )}
    </div>
  )
}
