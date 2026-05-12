'use client'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { Shield, Search, GitBranch, Upload, Activity } from 'lucide-react'

const nav = [
  { href: '/',        label: 'Dashboard',   icon: Activity },
  { href: '/query',   label: 'Risk Query',  icon: Search },
  { href: '/graph',   label: 'Graph View',  icon: GitBranch },
  { href: '/ingest',  label: 'Ingest Docs', icon: Upload },
]

export function Sidebar() {
  const path = usePathname()
  return (
    <aside className="w-56 flex-shrink-0 border-r border-border bg-surface flex flex-col">
      <div className="p-5 border-b border-border flex items-center gap-3">
        <Shield className="text-accent" size={22} />
        <div>
          <div className="text-sm font-semibold text-text">CyberRisk</div>
          <div className="text-[10px] text-muted font-mono uppercase tracking-widest">AI Engine</div>
        </div>
      </div>
      <nav className="flex-1 p-3 space-y-1">
        {nav.map(({ href, label, icon: Icon }) => {
          const active = path === href || (href !== '/' && path.startsWith(href))
          return (
            <Link key={href} href={href}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all
                ${active ? 'bg-accent/10 text-accent border border-accent/20' : 'text-muted hover:text-text hover:bg-border/40'}`}>
              <Icon size={16} />
              {label}
            </Link>
          )
        })}
      </nav>
      <div className="p-4 border-t border-border">
        <div className="text-[10px] text-muted font-mono">v1.0.0 · GPT-4.1</div>
      </div>
    </aside>
  )
}
