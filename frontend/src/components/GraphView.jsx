import React, { useCallback, useEffect, useRef, useState } from 'react'
import ForceGraph2D from 'react-force-graph-2d'
import axios from 'axios'

const NODE_TYPE_ORDER = [
  'customer', 'sales_order', 'sales_order_item', 'product',
  'delivery', 'delivery_item', 'billing_document', 'billing_item',
  'journal_entry', 'payment', 'plant',
]

export default function GraphView({ onNodeSelect, highlightIds = [] }) {
  const fgRef = useRef()
  const [graphData, setGraphData] = useState({ nodes: [], links: [] })
  const [meta, setMeta] = useState({ nodeColors: {}, nodeLabels: {} })
  const [search, setSearch] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [searching, setSearching] = useState(false)
  const [loading, setLoading] = useState(false)
  const [expandedIds, setExpandedIds] = useState(new Set())
  const [showLegend, setShowLegend] = useState(true)
  const searchRef = useRef()
  const debounceRef = useRef()

  // Load meta (colors, labels) and initial overview graph
  useEffect(() => {
    axios.get('/api/graph/meta').then(r => setMeta(r.data))
    loadOverview()
  }, [])

  const loadOverview = async () => {
    setLoading(true)
    try {
      const r = await axios.get('/api/graph/overview?sample=10')
      mergeGraph(r.data.nodes, r.data.links, true)
    } catch (e) {
      console.error('Overview load failed', e)
    } finally {
      setLoading(false)
    }
  }

  // Merge new nodes/links into the existing graph (deduplicate)
  const mergeGraph = useCallback((newNodes, newLinks, reset = false) => {
    setGraphData(prev => {
      const baseNodes = reset ? [] : prev.nodes
      const baseLinks = reset ? [] : prev.links

      const nodeMap = {}
      baseNodes.forEach(n => { nodeMap[n.id] = n })
      newNodes.forEach(n => { if (!nodeMap[n.id]) nodeMap[n.id] = n })

      const linkSet = new Set(baseLinks.map(l =>
        `${typeof l.source === 'object' ? l.source.id : l.source}||${typeof l.target === 'object' ? l.target.id : l.target}||${l.label}`
      ))
      const mergedLinks = [...baseLinks]
      newLinks.forEach(l => {
        const key = `${l.source}||${l.target}||${l.label}`
        if (!linkSet.has(key)) {
          mergedLinks.push(l)
          linkSet.add(key)
        }
      })

      return { nodes: Object.values(nodeMap), links: mergedLinks }
    })
  }, [])

  // Search with debounce
  useEffect(() => {
    clearTimeout(debounceRef.current)
    if (!search.trim()) { setSearchResults([]); return }
    debounceRef.current = setTimeout(async () => {
      setSearching(true)
      try {
        const r = await axios.get(`/api/graph/search?q=${encodeURIComponent(search)}`)
        setSearchResults(r.data.results)
      } catch (e) {
        setSearchResults([])
      } finally {
        setSearching(false)
      }
    }, 300)
  }, [search])

  // Expand a node: load its neighbors and add to graph
  const expandNode = useCallback(async (nodeType, nodeId) => {
    const key = `${nodeType}::${nodeId}`
    if (expandedIds.has(key)) return
    setExpandedIds(prev => new Set([...prev, key]))
    setLoading(true)
    try {
      const r = await axios.get(`/api/graph/node/${nodeType}/${encodeURIComponent(nodeId)}`)
      mergeGraph(r.data.nodes, r.data.links)
    } catch (e) {
      console.error('Expand failed', e)
    } finally {
      setLoading(false)
    }
  }, [expandedIds, mergeGraph])

  // Add a search result node to the graph and expand it
  const addFromSearch = async (result) => {
    setSearch('')
    setSearchResults([])
    await expandNode(result.type, result.id)
  }

  // Node click handler
  const handleNodeClick = useCallback((node) => {
    onNodeSelect && onNodeSelect(node)
    expandNode(node.type, node.nodeId)
    // Center camera on the clicked node
    fgRef.current?.centerAt(node.x, node.y, 400)
    fgRef.current?.zoom(2, 400)
  }, [expandNode, onNodeSelect])

  // Custom node rendering
  const drawNode = useCallback((node, ctx, globalScale) => {
    const isHighlighted = highlightIds.includes(node.id)
    const isExpanded = expandedIds.has(node.id)
    const label = node.label || node.nodeId
    const fontSize = Math.max(10 / globalScale, 3)
    const r = isHighlighted ? 9 : 7

    // Glow for highlighted
    if (isHighlighted) {
      ctx.beginPath()
      ctx.arc(node.x, node.y, r + 4, 0, 2 * Math.PI)
      ctx.fillStyle = 'rgba(255,255,100,0.25)'
      ctx.fill()
    }

    // Node circle
    ctx.beginPath()
    ctx.arc(node.x, node.y, r, 0, 2 * Math.PI)
    ctx.fillStyle = node.color || '#aaa'
    ctx.fill()

    // Expanded ring
    if (isExpanded) {
      ctx.beginPath()
      ctx.arc(node.x, node.y, r + 2, 0, 2 * Math.PI)
      ctx.strokeStyle = 'rgba(255,255,255,0.5)'
      ctx.lineWidth = 1 / globalScale
      ctx.stroke()
    }

    // Label (only when zoomed enough)
    if (globalScale > 0.8) {
      ctx.font = `${fontSize}px Inter, sans-serif`
      ctx.fillStyle = '#e2e8f0'
      ctx.textAlign = 'center'
      ctx.fillText(label.length > 18 ? label.slice(0, 17) + '…' : label, node.x, node.y + r + fontSize + 1)
    }
  }, [highlightIds, expandedIds])

  // Link rendering
  const drawLink = useCallback((link, ctx, globalScale) => {
    const start = link.source
    const end = link.target
    if (!start || !end || typeof start !== 'object') return

    ctx.beginPath()
    ctx.moveTo(start.x, start.y)
    ctx.lineTo(end.x, end.y)
    ctx.strokeStyle = 'rgba(100,120,180,0.35)'
    ctx.lineWidth = 1 / globalScale
    ctx.stroke()

    // Edge label
    if (globalScale > 1.2 && link.label) {
      const mx = (start.x + end.x) / 2
      const my = (start.y + end.y) / 2
      const fontSize = Math.max(8 / globalScale, 2)
      ctx.font = `${fontSize}px Inter, sans-serif`
      ctx.fillStyle = 'rgba(150,170,210,0.8)'
      ctx.textAlign = 'center'
      ctx.fillText(link.label, mx, my)
    }
  }, [])

  return (
    <div style={{ position: 'relative', width: '100%', height: '100%', background: '#0f1117' }}>
      {/* Toolbar */}
      <div style={{
        position: 'absolute', top: 12, left: 12, right: 12,
        zIndex: 10, display: 'flex', gap: 8, alignItems: 'flex-start'
      }}>
        {/* Search box */}
        <div style={{ position: 'relative', flex: 1, maxWidth: 360 }}>
          <input
            ref={searchRef}
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search: order ID, customer, product, billing doc…"
            style={{
              width: '100%', padding: '8px 36px 8px 12px',
              background: '#1a1d2e', border: '1px solid #2e3150',
              borderRadius: 8, color: '#e2e8f0', fontSize: 13,
              outline: 'none',
            }}
          />
          {search && (
            <button
              onClick={() => { setSearch(''); setSearchResults([]) }}
              style={{
                position: 'absolute', right: 8, top: '50%', transform: 'translateY(-50%)',
                background: 'none', border: 'none', color: '#8892b0', cursor: 'pointer', fontSize: 16
              }}
            >×</button>
          )}
          {/* Dropdown */}
          {searchResults.length > 0 && (
            <div style={{
              position: 'absolute', top: '100%', left: 0, right: 0, marginTop: 4,
              background: '#1a1d2e', border: '1px solid #2e3150', borderRadius: 8,
              overflow: 'hidden', boxShadow: '0 8px 24px rgba(0,0,0,0.4)', maxHeight: 280, overflowY: 'auto'
            }}>
              {searchResults.map((r, i) => (
                <button
                  key={i}
                  onClick={() => addFromSearch(r)}
                  style={{
                    width: '100%', padding: '8px 12px', display: 'flex', alignItems: 'center',
                    gap: 8, background: 'none', border: 'none', color: '#e2e8f0',
                    cursor: 'pointer', textAlign: 'left', borderBottom: '1px solid #2e3150',
                  }}
                  onMouseEnter={e => e.currentTarget.style.background = '#242840'}
                  onMouseLeave={e => e.currentTarget.style.background = 'none'}
                >
                  <span style={{
                    width: 10, height: 10, borderRadius: '50%', flexShrink: 0,
                    background: meta.nodeColors[r.type] || '#aaa'
                  }} />
                  <span style={{ fontSize: 11, color: '#8892b0', minWidth: 90 }}>
                    {meta.nodeLabels[r.type] || r.type}
                  </span>
                  <span style={{ fontSize: 13, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {r.label}
                  </span>
                </button>
              ))}
            </div>
          )}
          {searching && (
            <div style={{
              position: 'absolute', top: '100%', left: 0, right: 0, marginTop: 4,
              background: '#1a1d2e', border: '1px solid #2e3150', borderRadius: 8,
              padding: '10px 12px', color: '#8892b0', fontSize: 12
            }}>Searching…</div>
          )}
        </div>

        {/* Buttons */}
        <button
          onClick={loadOverview}
          style={{
            padding: '8px 14px', background: '#242840', border: '1px solid #2e3150',
            borderRadius: 8, color: '#e2e8f0', cursor: 'pointer', fontSize: 12, whiteSpace: 'nowrap'
          }}
        >⟳ Overview</button>

        <button
          onClick={() => setGraphData({ nodes: [], links: [] })}
          style={{
            padding: '8px 14px', background: '#242840', border: '1px solid #2e3150',
            borderRadius: 8, color: '#8892b0', cursor: 'pointer', fontSize: 12
          }}
        >✕ Clear</button>

        <button
          onClick={() => setShowLegend(v => !v)}
          style={{
            padding: '8px 14px', background: '#242840', border: '1px solid #2e3150',
            borderRadius: 8, color: '#8892b0', cursor: 'pointer', fontSize: 12
          }}
        >{showLegend ? 'Hide' : 'Show'} Legend</button>
      </div>

      {/* Loading indicator */}
      {loading && (
        <div style={{
          position: 'absolute', top: 60, left: '50%', transform: 'translateX(-50%)',
          background: '#242840', border: '1px solid #2e3150', borderRadius: 6,
          padding: '5px 14px', color: '#8892b0', fontSize: 12, zIndex: 10
        }}>Loading…</div>
      )}

      {/* Legend */}
      {showLegend && (
        <div style={{
          position: 'absolute', bottom: 16, left: 16, zIndex: 10,
          background: 'rgba(26,29,46,0.92)', border: '1px solid #2e3150',
          borderRadius: 8, padding: '10px 14px', backdropFilter: 'blur(8px)'
        }}>
          <div style={{ fontSize: 11, color: '#8892b0', marginBottom: 6, fontWeight: 600, letterSpacing: '0.05em', textTransform: 'uppercase' }}>Node Types</div>
          {NODE_TYPE_ORDER.filter(t => meta.nodeColors[t]).map(t => (
            <div key={t} style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
              <span style={{ width: 10, height: 10, borderRadius: '50%', background: meta.nodeColors[t], flexShrink: 0 }} />
              <span style={{ fontSize: 11, color: '#c0c8e0' }}>{meta.nodeLabels[t] || t}</span>
            </div>
          ))}
          <div style={{ fontSize: 10, color: '#8892b0', marginTop: 8, borderTop: '1px solid #2e3150', paddingTop: 6 }}>
            Click node to expand • {graphData.nodes.length} nodes • {graphData.links.length} edges
          </div>
        </div>
      )}

      {/* Empty state */}
      {graphData.nodes.length === 0 && !loading && (
        <div style={{
          position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%,-50%)',
          textAlign: 'center', color: '#8892b0', zIndex: 5, pointerEvents: 'none'
        }}>
          <div style={{ fontSize: 40, marginBottom: 12, opacity: 0.4 }}>⬡</div>
          <div style={{ fontSize: 15, fontWeight: 600, marginBottom: 6 }}>No nodes yet</div>
          <div style={{ fontSize: 13 }}>Search for an entity or click "Overview" to explore the O2C graph</div>
        </div>
      )}

      {/* Force Graph */}
      <ForceGraph2D
        ref={fgRef}
        graphData={graphData}
        nodeId="id"
        nodeLabel={node => `${node.typeLabel}: ${node.label}`}
        nodeCanvasObject={drawNode}
        nodeCanvasObjectMode={() => 'replace'}
        linkCanvasObject={drawLink}
        linkCanvasObjectMode={() => 'replace'}
        onNodeClick={handleNodeClick}
        backgroundColor="#0f1117"
        linkDirectionalArrowLength={4}
        linkDirectionalArrowRelPos={1}
        cooldownTicks={100}
        d3VelocityDecay={0.3}
        width={undefined}
        height={undefined}
      />
    </div>
  )
}
