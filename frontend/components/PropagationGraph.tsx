'use client'
import ReactFlow, { Background, Controls, MiniMap, type Node, type Edge } from 'reactflow'
import 'reactflow/dist/style.css'
import { type ImpactNode, type RiskScore, riskColor } from '@/lib/api'
import { useMemo } from 'react'

interface Props {
  nodes: ImpactNode[]
  riskScores: Record<string, RiskScore>
  vendorId: string
}

export default function PropagationGraph({ nodes, riskScores, vendorId }: Props) {
  const { flowNodes, flowEdges } = useMemo(() => {
    const hops: Record<number, ImpactNode[]> = {}
    for (const n of nodes) {
      if (!hops[n.hop_distance]) hops[n.hop_distance] = []
      hops[n.hop_distance].push(n)
    }

    const flowNodes: Node[] = [
      {
        id: vendorId,
        data: { label: vendorId.replace('vendor_', '').toUpperCase() },
        position: { x: 400, y: 20 },
        style: { background: '#ef4444', color: '#fff', border: '2px solid #ef4444', borderRadius: 8, padding: '8px 16px', fontSize: 12, fontWeight: 600 },
      },
    ]

    for (const [hop, hopNodes] of Object.entries(hops)) {
      const h = parseInt(hop)
      const y = h * 100 + 20
      const xStart = 400 - ((hopNodes.length - 1) * 150) / 2
      hopNodes.forEach((n, i) => {
        const score = riskScores[n.node_id]
        const color = score ? riskColor(score.composite_score) : '#4a6080'
        flowNodes.push({
          id: n.node_id,
          data: { label: n.name.length > 20 ? n.name.slice(0, 18) + '…' : n.name },
          position: { x: xStart + i * 150, y },
          style: {
            background: '#0f1829', color: '#e2eaf5',
            border: `1.5px solid ${color}`,
            borderRadius: 8, padding: '6px 12px', fontSize: 11,
            boxShadow: `0 0 8px ${color}30`,
          },
        })
      })
    }

    const flowEdges: Edge[] = nodes.map(n => ({
      id: `e-${vendorId}-${n.node_id}`,
      source: n.hop_distance === 1 ? vendorId : nodes.find(p => p.hop_distance === n.hop_distance - 1)?.node_id || vendorId,
      target: n.node_id,
      animated: n.propagation_probability > 0.6,
      style: { stroke: '#1e2d45', strokeWidth: 1.5 },
      label: `${(n.propagation_probability * 100).toFixed(0)}%`,
      labelStyle: { fontSize: 9, fill: '#4a6080' },
    }))

    return { flowNodes, flowEdges }
  }, [nodes, riskScores, vendorId])

  if (!nodes.length) {
    return <div className="flex items-center justify-center h-full text-muted text-sm">No propagation data</div>
  }

  return (
    <ReactFlow nodes={flowNodes} edges={flowEdges} fitView fitViewOptions={{ padding: 0.2 }}>
      <Background color="#1e2d45" gap={20} size={1} />
      <Controls />
      <MiniMap style={{ background: '#090e1a' }} nodeColor={n => n.style?.borderColor as string || '#4a6080'} />
    </ReactFlow>
  )
}
