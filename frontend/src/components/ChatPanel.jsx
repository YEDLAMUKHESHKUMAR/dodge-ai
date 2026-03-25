import React, { useEffect, useRef, useState } from 'react'
import axios from 'axios'

const EXAMPLE_QUERIES = [
  'Which products are associated with the highest number of billing documents?',
  'Trace the full flow of billing document 90504248',
  'Which sales orders have been delivered but not billed?',
  'Show me the top 5 customers by total order value',
  'Which billing documents are cancelled?',
  'How many deliveries were completed this year?',
]

export default function ChatPanel({ onHighlightNodes }) {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hello! Ask me anything about the SAP Order-to-Cash dataset — orders, deliveries, billing documents, payments, customers, or products.',
      sql: null,
      rows: [],
      columns: [],
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [expandedSql, setExpandedSql] = useState({})
  const [expandedTable, setExpandedTable] = useState({})
  const bottomRef = useRef()
  const inputRef = useRef()

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const sendMessage = async (question) => {
    const q = (question || input).trim()
    if (!q || loading) return
    setInput('')

    const userMsg = { role: 'user', content: q }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)

    try {
      const r = await axios.post('/api/chat', { question: q })
      const { answer, sql, rows, columns, is_on_topic, total_rows } = r.data
      const assistantMsg = {
        role: 'assistant',
        content: answer,
        sql,
        rows: rows || [],
        columns: columns || [],
        is_on_topic,
        total_rows,
      }
      setMessages(prev => [...prev, assistantMsg])
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, something went wrong. Please try again.',
        sql: null, rows: [], columns: [],
      }])
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  const msgIndex = (idx) => `msg_${idx}`

  return (
    <div style={{
      display: 'flex', flexDirection: 'column', height: '100%',
      background: '#1a1d2e', borderLeft: '1px solid #2e3150'
    }}>
      {/* Header */}
      <div style={{
        padding: '14px 16px', borderBottom: '1px solid #2e3150',
        display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0
      }}>
        <span style={{ fontSize: 18 }}>💬</span>
        <div>
          <div style={{ fontWeight: 600, fontSize: 13, color: '#e2e8f0' }}>Query Assistant</div>
          <div style={{ fontSize: 11, color: '#8892b0' }}>Natural language → SQL → Answer</div>
        </div>
      </div>

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '12px 14px' }}>
        {messages.map((msg, idx) => (
          <div key={idx} style={{ marginBottom: 16 }}>
            {/* Role label */}
            <div style={{
              fontSize: 10, fontWeight: 700, letterSpacing: '0.08em',
              textTransform: 'uppercase', marginBottom: 5,
              color: msg.role === 'user' ? '#6c63ff' : '#4A90D9'
            }}>
              {msg.role === 'user' ? 'You' : 'Assistant'}
            </div>

            {/* Bubble */}
            <div style={{
              background: msg.role === 'user' ? '#242840' : 'transparent',
              border: msg.role === 'user' ? '1px solid #2e3150' : 'none',
              borderRadius: 8, padding: msg.role === 'user' ? '8px 12px' : '0',
              color: msg.is_on_topic === false ? '#F39C12' : '#e2e8f0',
              fontSize: 13, lineHeight: 1.6, whiteSpace: 'pre-wrap'
            }}>
              {msg.content}
            </div>

            {/* SQL accordion */}
            {msg.sql && (
              <div style={{ marginTop: 8 }}>
                <button
                  onClick={() => setExpandedSql(p => ({ ...p, [idx]: !p[idx] }))}
                  style={{
                    background: 'none', border: 'none', color: '#8892b0',
                    cursor: 'pointer', fontSize: 11, padding: 0, display: 'flex',
                    alignItems: 'center', gap: 4
                  }}
                >
                  <span style={{ fontSize: 9 }}>{expandedSql[idx] ? '▼' : '▶'}</span>
                  View SQL
                </button>
                {expandedSql[idx] && (
                  <pre style={{
                    marginTop: 6, padding: '10px 12px', background: '#0f1117',
                    border: '1px solid #2e3150', borderRadius: 6,
                    fontSize: 11, color: '#a8d8a8', overflowX: 'auto',
                    lineHeight: 1.5, whiteSpace: 'pre-wrap', wordBreak: 'break-all'
                  }}>{msg.sql}</pre>
                )}
              </div>
            )}

            {/* Data table accordion */}
            {msg.rows && msg.rows.length > 0 && (
              <div style={{ marginTop: 6 }}>
                <button
                  onClick={() => setExpandedTable(p => ({ ...p, [idx]: !p[idx] }))}
                  style={{
                    background: 'none', border: 'none', color: '#8892b0',
                    cursor: 'pointer', fontSize: 11, padding: 0, display: 'flex',
                    alignItems: 'center', gap: 4
                  }}
                >
                  <span style={{ fontSize: 9 }}>{expandedTable[idx] ? '▼' : '▶'}</span>
                  Show data ({msg.total_rows ?? msg.rows.length} rows)
                </button>
                {expandedTable[idx] && (
                  <div style={{
                    marginTop: 6, overflowX: 'auto',
                    border: '1px solid #2e3150', borderRadius: 6
                  }}>
                    <table style={{
                      width: '100%', borderCollapse: 'collapse',
                      fontSize: 11, color: '#c0c8e0'
                    }}>
                      <thead>
                        <tr style={{ background: '#242840' }}>
                          {msg.columns.map(c => (
                            <th key={c} style={{
                              padding: '6px 8px', textAlign: 'left',
                              borderBottom: '1px solid #2e3150', fontWeight: 600,
                              whiteSpace: 'nowrap', color: '#8892b0'
                            }}>{c}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {msg.rows.slice(0, 20).map((row, ri) => (
                          <tr key={ri} style={{ borderBottom: '1px solid #1e2235' }}>
                            {msg.columns.map(c => (
                              <td key={c} style={{
                                padding: '5px 8px', maxWidth: 180,
                                overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'
                              }} title={String(row[c] ?? '')}>
                                {row[c] != null ? String(row[c]) : '—'}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {msg.rows.length > 20 && (
                      <div style={{ padding: '6px 8px', color: '#8892b0', fontSize: 10 }}>
                        Showing 20 of {msg.total_rows ?? msg.rows.length} rows
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}

        {/* Loading bubble */}
        {loading && (
          <div style={{ marginBottom: 16 }}>
            <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: 5, color: '#4A90D9' }}>Assistant</div>
            <div style={{ display: 'flex', gap: 4, alignItems: 'center', padding: '8px 0' }}>
              {[0, 1, 2].map(i => (
                <span key={i} style={{
                  width: 6, height: 6, borderRadius: '50%', background: '#4A90D9',
                  animation: `bounce 1s ease-in-out ${i * 0.15}s infinite`,
                }} />
              ))}
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Example queries */}
      {messages.length <= 1 && (
        <div style={{ padding: '0 14px 8px', flexShrink: 0 }}>
          <div style={{ fontSize: 11, color: '#8892b0', marginBottom: 6 }}>Try these:</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {EXAMPLE_QUERIES.map((q, i) => (
              <button
                key={i}
                onClick={() => sendMessage(q)}
                style={{
                  background: '#0f1117', border: '1px solid #2e3150',
                  borderRadius: 6, padding: '6px 10px', color: '#8892b0',
                  cursor: 'pointer', fontSize: 11, textAlign: 'left',
                  transition: 'all 0.15s'
                }}
                onMouseEnter={e => { e.currentTarget.style.borderColor = '#4A90D9'; e.currentTarget.style.color = '#e2e8f0' }}
                onMouseLeave={e => { e.currentTarget.style.borderColor = '#2e3150'; e.currentTarget.style.color = '#8892b0' }}
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input area */}
      <div style={{
        padding: '10px 14px', borderTop: '1px solid #2e3150',
        flexShrink: 0, display: 'flex', gap: 8, alignItems: 'flex-end'
      }}>
        <textarea
          ref={inputRef}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Ask about orders, deliveries, billing, payments…"
          rows={2}
          style={{
            flex: 1, background: '#0f1117', border: '1px solid #2e3150',
            borderRadius: 8, padding: '8px 12px', color: '#e2e8f0',
            fontSize: 13, resize: 'none', outline: 'none',
            fontFamily: 'inherit', lineHeight: 1.5
          }}
          onFocus={e => e.target.style.borderColor = '#4A90D9'}
          onBlur={e => e.target.style.borderColor = '#2e3150'}
        />
        <button
          onClick={() => sendMessage()}
          disabled={loading || !input.trim()}
          style={{
            padding: '8px 16px', background: loading || !input.trim() ? '#2e3150' : '#4A90D9',
            border: 'none', borderRadius: 8, color: '#fff',
            cursor: loading || !input.trim() ? 'not-allowed' : 'pointer',
            fontSize: 13, fontWeight: 600, transition: 'background 0.15s', flexShrink: 0
          }}
        >
          {loading ? '…' : 'Send'}
        </button>
      </div>

      <style>{`
        @keyframes bounce {
          0%, 80%, 100% { transform: scale(0.7); opacity: 0.5; }
          40% { transform: scale(1.1); opacity: 1; }
        }
      `}</style>
    </div>
  )
}
