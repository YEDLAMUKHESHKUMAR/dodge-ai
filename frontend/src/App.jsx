import React, { useState, useEffect } from 'react'
import axios from 'axios'
import GraphView from './components/GraphView'
import ChatPanel from './components/ChatPanel'
import NodeDetail from './components/NodeDetail'

export default function App() {
  const [selectedNode, setSelectedNode] = useState(null)
  const [highlightIds, setHighlightIds] = useState([])
  const [stats, setStats] = useState(null)
  const [chatOpen, setChatOpen] = useState(true)

  useEffect(() => {
    axios.get('/api/stats')
      .then(r => setStats(r.data))
      .catch(() => {})
  }, [])

  const handleNodeSelect = (node) => {
    setSelectedNode(node)
  }

  const formatNum = (n) => n != null ? n.toLocaleString() : '—'

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', overflow: 'hidden' }}>
      {/* Top Bar */}
      <header style={{
        height: 48, background: '#1a1d2e', borderBottom: '1px solid #2e3150',
        display: 'flex', alignItems: 'center', padding: '0 16px',
        gap: 16, flexShrink: 0, zIndex: 100
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 20 }}>⬡</span>
          <span style={{ fontWeight: 700, fontSize: 14, color: '#e2e8f0', letterSpacing: '-0.01em' }}>
            SAP O2C Graph Intelligence
          </span>
        </div>

        {/* Stats pills */}
        {stats && (
          <div style={{ display: 'flex', gap: 8, marginLeft: 8 }}>
            {[
              ['Orders', stats.sales_order_headers],
              ['Deliveries', stats.outbound_delivery_headers],
              ['Billing Docs', stats.billing_document_headers],
              ['Customers', stats.business_partners],
              ['Products', stats.products],
            ].map(([label, val]) => (
              <div key={label} style={{
                padding: '3px 10px', background: '#242840', borderRadius: 20,
                fontSize: 11, color: '#8892b0', display: 'flex', gap: 5, alignItems: 'center'
              }}>
                <span style={{ color: '#e2e8f0', fontWeight: 600 }}>{formatNum(val)}</span>
                <span>{label}</span>
              </div>
            ))}
          </div>
        )}

        <div style={{ marginLeft: 'auto', display: 'flex', gap: 8, alignItems: 'center' }}>
          <button
            onClick={() => setChatOpen(v => !v)}
            style={{
              padding: '5px 12px', background: chatOpen ? '#4A90D9' : '#242840',
              border: '1px solid #2e3150', borderRadius: 6,
              color: '#e2e8f0', cursor: 'pointer', fontSize: 12, fontWeight: 600
            }}
          >
            {chatOpen ? '💬 Chat' : '💬 Open Chat'}
          </button>
        </div>
      </header>

      {/* Main content */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden', position: 'relative' }}>
        {/* Graph pane */}
        <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
          <GraphView
            onNodeSelect={handleNodeSelect}
            highlightIds={highlightIds}
          />
          {/* Node detail panel overlaid on graph */}
          {selectedNode && (
            <NodeDetail
              node={selectedNode}
              onClose={() => setSelectedNode(null)}
            />
          )}
        </div>

        {/* Chat pane */}
        {chatOpen && (
          <div style={{ width: 380, flexShrink: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
            <ChatPanel onHighlightNodes={setHighlightIds} />
          </div>
        )}
      </div>
    </div>
  )
}
