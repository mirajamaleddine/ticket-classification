import { useState } from 'react'
import './App.css'

interface TriageResult {
  category: string
  severity: string
  recommended_team: string
  reasoning: string
  response_draft: string
  confidence_score: number
}

function App() {
  const [message, setMessage] = useState('')
  const [result, setResult] = useState<TriageResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setResult(null)
    setLoading(true)
    try {
      const ticketId = `t-${Date.now()}`
      const customerId = `c-${Date.now()}`
      const res = await fetch('/triage', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ticket_id: ticketId,
          customer_id: customerId,
          message: message.trim() || 'No message provided.',
        }),
      })
      if (!res.ok) {
        const data = await res.json().catch(() => ({}))
        throw new Error(data.detail || `HTTP ${res.status}`)
      }
      const data: TriageResult = await res.json()
      setResult(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <h1>AI Support Triage</h1>
      <p className="subtitle">Paste a ticket message and get category, severity, and response draft.</p>

      <form onSubmit={handleSubmit}>
        <label htmlFor="message">Ticket message</label>
        <textarea
          id="message"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Paste support ticket text here..."
          rows={6}
          disabled={loading}
        />
        <button type="submit" disabled={loading}>
          {loading ? 'Triage…' : 'Triage'}
        </button>
      </form>

      {error && <div className="error">{error}</div>}

      {result && (
        <section className="result">
          <h2>Result</h2>
          <dl>
            <dt>Category</dt>
            <dd>{result.category}</dd>
            <dt>Severity</dt>
            <dd>{result.severity}</dd>
            <dt>Recommended team</dt>
            <dd>{result.recommended_team}</dd>
            <dt>Reasoning</dt>
            <dd>{result.reasoning}</dd>
            <dt>Confidence</dt>
            <dd>{(result.confidence_score * 100).toFixed(0)}%</dd>
            <dt>Response draft</dt>
            <dd className="draft">{result.response_draft}</dd>
          </dl>
        </section>
      )}
    </div>
  )
}

export default App
