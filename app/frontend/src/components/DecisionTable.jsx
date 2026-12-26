// The saved decision log as a table, newest first, with a filter.
import { useState } from 'react'

const MAX_ROWS = 50

const FILTERS = {
  'All payments': () => true,
  'Asked for a check': (p) => p.action === 'verify',
  'Blocked by the engine': (p) => p.action === 'block',
  'False positives': (p) => p.action === 'block' && p.status === 'approved',
}

const DECISION = { approve: 'Approve', verify: 'Check', block: 'Block' }

// Columns of the log that are 1 for "yes", with the words to show.
const SIGNS = {
  new_receiver: 'new receiver',
  new_device: 'new device',
  away_from_home: 'away from home',
  new_city: 'new city',
  new_country: 'new country',
  impossible_travel: 'impossible travel',
  travel_mode: 'travel mode on',
}

function signs(payment) {
  const found = Object.keys(SIGNS).filter((name) => payment[name] === 1).map((name) => SIGNS[name])
  // Without location the location signs are unknown, which is not the same as "none".
  if (!payment.location_shared) found.push('location not shared')
  else if (payment.new_city === null) found.push('location data deleted') // too old, see app/decision_log.py
  return found.join(', ') || 'none'
}

// Results of the face checks of a payment, e.g. "not_live, ok" -> "not live, ok".
function faceResult(payment) {
  return payment.face_result?.replaceAll('_', ' ') ?? 'none'
}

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
                <th className="number">Amount (Rs)</th>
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
                  <td>
                    {new Date(p.time).toLocaleString('en-GB', {
                      day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
                    })}
                  </td>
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
