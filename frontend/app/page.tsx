import { Shield, AlertTriangle, TrendingUp, Clock } from 'lucide-react'
import Link from 'next/link'

const stats = [
  { label: 'Active Risks', value: '3', icon: AlertTriangle, color: 'text-warn' },
  { label: 'Avg Exposure', value: '$14.2M', icon: TrendingUp, color: 'text-danger' },
  { label: 'Coverage Gap', value: '47%', icon: Shield, color: 'text-accent' },
  { label: 'Last Scan', value: '2h ago', icon: Clock, color: 'text-muted' },
]

const recentQueries = [
  { vendor: 'ACME Cloud Solutions', attack: 'ransomware', exposure: '$16.8M', gap: '52%', time: '2h ago' },
  { vendor: 'Bolt Payment Gateway', attack: 'supply_chain', exposure: '$11.2M', gap: '38%', time: '5h ago' },
  { vendor: 'Nexus Identity Provider', attack: 'data_breach', exposure: '$9.4M', gap: '61%', time: '1d ago' },
]

export default function Dashboard() {
  return (
    <div className="p-8 max-w-6xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-text">Risk Intelligence Dashboard</h1>
        <p className="text-muted text-sm mt-1">Enterprise cyber risk propagation & exposure analysis</p>
      </div>

      <div className="grid grid-cols-4 gap-4">
        {stats.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="bg-surface border border-border rounded-xl p-5">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs text-muted uppercase tracking-wider">{label}</span>
              <Icon size={16} className={color} />
            </div>
            <div className={`text-2xl font-semibold font-mono ${color}`}>{value}</div>
          </div>
        ))}
      </div>

      <div className="bg-surface border border-border rounded-xl">
        <div className="p-5 border-b border-border flex items-center justify-between">
          <h2 className="text-sm font-semibold">Recent Risk Analyses</h2>
          <Link href="/query" className="text-xs text-accent hover:underline">+ New Query</Link>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border text-muted text-xs">
              <th className="text-left p-4">Vendor</th>
              <th className="text-left p-4">Attack Type</th>
              <th className="text-left p-4">P90 Exposure</th>
              <th className="text-left p-4">Coverage Gap</th>
              <th className="text-left p-4">Time</th>
            </tr>
          </thead>
          <tbody>
            {recentQueries.map((q, i) => (
              <tr key={i} className="border-b border-border/50 hover:bg-border/20 transition-colors">
                <td className="p-4 font-medium text-text">{q.vendor}</td>
                <td className="p-4">
                  <span className="px-2 py-0.5 rounded text-xs font-mono bg-accent/10 text-accent border border-accent/20">
                    {q.attack}
                  </span>
                </td>
                <td className="p-4 text-danger font-mono font-medium">{q.exposure}</td>
                <td className="p-4 text-warn font-mono">{q.gap}</td>
                <td className="p-4 text-muted">{q.time}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="bg-surface border border-border rounded-xl p-6">
        <h2 className="text-sm font-semibold mb-4">Quick Start</h2>
        <div className="grid grid-cols-3 gap-4">
          {[
            { title: 'Run Risk Query', desc: 'Simulate a vendor attack and get full propagation analysis', href: '/query', cta: 'Start Query' },
            { title: 'Explore Graph', desc: 'Visualize dependency relationships across vendors and systems', href: '/graph', cta: 'Open Graph' },
            { title: 'Ingest Documents', desc: 'Upload incident reports, policies, and SOC2 reports', href: '/ingest', cta: 'Upload Docs' },
          ].map(({ title, desc, href, cta }) => (
            <div key={href} className="border border-border rounded-lg p-4 space-y-3">
              <div className="font-medium text-sm">{title}</div>
              <div className="text-xs text-muted leading-relaxed">{desc}</div>
              <Link href={href} className="inline-block text-xs text-accent border border-accent/30 px-3 py-1.5 rounded hover:bg-accent/10 transition-colors">
                {cta} →
              </Link>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
