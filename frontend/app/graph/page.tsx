'use client'
import { useState } from 'react'
import { fetchSubgraph, VENDORS } from '@/lib/api'
import dynamic from 'next/dynamic'
import ReactFlow, { Background, Controls, MiniMap, type Node, type Edge } from 'reactflow'
import 'reactflow/dist/style.css'

const NODE_COLORS: Record<string, string> = {
  Vendor: '#00d4ff', Application: '#3b82f6', BusinessUnit: '#8b5cf6',
  Database: '#f59e0b', CloudService: '#10b981', InsurancePolicy: '#ec4899',
  SecurityControl: '#6b7280', RegulatoryEntity: '#ef4444',
}

export default function GraphPage() {
  const [vendorId, setVendorId] = useState('vendor_acme')
  const [nodes, setNodes] = useState<Node[]>([])
  const [edges, setEdges] = useState<Edge[]>([])
  const [loading, setLoading] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const data = await fetchSubgraph(vendorId)
      const flowNodes: Node[] = data.nodes.map((n, i) => ({
        id: n.id,
        data: { label: n.label },
        position: { x: (i % 6) * 200 + Math.random() * 40, y: Math.floor(i / 6) * 120 + Math.random() * 20 },
        style: {
          background: '#0f1829', color: '#e2eaf5', fontSize: 11,
          border: `1.5px solid ${NODE_COLORS[n.node_type] || '#1e2d45'}`,
          borderRadius: 8, padding: '6px 12px',
        },
      }))
      const flowEdges: Edge[] = data.edges.map((e, i) => ({
        id: `e${i}`, source: e.source, target: e.target,
        label: e.relationship, labelStyle: { fontSize: 9, fill: '#4a6080' },
        style: { stroke: '#1e2d45', strokeWidth: 1 },
      }))
      setNodes(flowNodes); setEdges(flowEdges)
    } finally { setLoading(false) }
  }

  return (
    <div className="p-8 space-y-6 h-full flex flex-col">
      <div>
        <h1 className="text-2xl font-semibold">Dependency Graph Explorer</h1>
        <p className="text-muted text-sm mt-1">Visualize vendor and system dependency relationships</p>
      </div>

      <div className="flex gap-4 items-end">
        <div>
          <label className="block text-xs text-muted mb-1.5">Vendor</label>
          <select value={vendorId} onChange={e => setVendorId(e.target.value)}
            className="bg-surface border border-border rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-accent">
            {VENDORS.map(v => <option key={v.id} value={v.id}>{v.name}</option>)}
          </select>
        </div>
        <button onClick={load} disabled={loading}
          className="bg-accent text-bg px-5 py-2 rounded-lg text-sm font-semibold hover:bg-accent/90 transition-colors disabled:opacity-50">
          {loading ? 'Loading…' : 'Load Graph'}
        </button>
      </div>

      <div className="flex gap-3 flex-wrap">
        {Object.entries(NODE_COLORS).map(([type, color]) => (
          <div key={type} className="flex items-center gap-1.5 text-xs text-muted">
            <div className="w-2.5 h-2.5 rounded-full" style={{ background: color }} />
            {type}
          </div>
        ))}
      </div>

      <div className="flex-1 min-h-96 border border-border rounded-xl overflow-hidden">
        {nodes.length > 0 ? (
          <ReactFlow nodes={nodes} edges={edges} fitView>
            <Background color="#1e2d45" gap={20} size={1} />
            <Controls />
            <MiniMap style={{ background: '#090e1a' }} nodeColor={n => (n.style?.borderColor as string) || '#4a6080'} />
          </ReactFlow>
        ) : (
          <div className="flex items-center justify-center h-full text-muted text-sm flex-col gap-3">
            <div className="text-4xl">🕸️</div>
            <div>Select a vendor and click Load Graph</div>
          </div>
        )}
      </div>
    </div>
  )
}
