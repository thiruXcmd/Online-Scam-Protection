// The saved decision log as a table, newest first, with a filter.
import { useState } from 'react'
import { faceResult, signs, when } from '../../format'

const MAX_ROWS = 50

const FILTERS = {
  'All payments': () => true,
  'Asked for a check': (p) => p.action === 'verify',
  'Blocked by the engine': (p) => p.action === 'block',
  'False positives': (p) => p.action === 'block' && p.status === 'approved',
}

const DECISION = { approve: 'Approve', verify: 'Check', block: 'Block' }

export default function DecisionTable({ payments }) {
  const [filter, setFilter] = useState('All payments')
  const found = payments.filter(FILTERS[filter]).reverse()

  return (
    <section className="card">
      <h2>Decision log</h2>
      <label>
        Show
        <select value={filter} onChange={(e) => setFilter(e.target.value)}>
          {Object.keys(FILTERS).map((name) => (
            <option key={name}>{name}</option>
          ))}
        </select>
      </label>
      <p className="muted">
        {found.length > MAX_ROWS ? `Newest ${MAX_ROWS} of ${found.length}.` : `${found.length} found.`}
      </p>
      {found.length > 0 && (
        <div className="scroll" tabIndex="0" role="region" aria-label="Decision log table">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Receiver</th>
                <th className="number">Amount (₹)</th>
                <th className="number">Risk</th>
                <th>Decision</th>
                <th>Outcome</th>
                <th>Face check</th>
                <th>Link opened before</th>
                <th>Signs</th>
              </tr>
            </thead>
            <tbody>
              {found.slice(0, MAX_ROWS).map((p) => (
                <tr key={p.id}>
                  <td>{when(p.time)}</td>
                  <td className="receiver">{p.receiver}</td>
                  <td className="number">{p.amount.toLocaleString('en-IN')}</td>
                  <td className="number">{p.risk.toFixed(2)}</td>
                  <td>{DECISION[p.action]}</td>
                  <td>{p.outcome}</td>
                  <td>{faceResult(p)}</td>
                  <td>{p.link ? `yes, scanner: ${p.link}` : 'no'}</td>
                  <td>{signs(p)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
