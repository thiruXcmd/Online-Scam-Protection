// Admin view: counts, a risk-over-time chart and the decision log.
import RiskChart from './RiskChart'

export default function Dashboard({ log }) {
  const count = (test) => log.filter((entry) => test(entry.outcome)).length
  const tiles = [
    ['Payments', log.length],
    ['Blocked or held', count((o) => o.startsWith('Blocked') || o.startsWith('Held'))],
    ['Code checks passed', count((o) => o === 'Approved after one-time code')],
    // Blocked, but the user proved it was them: the engine was wrong to block.
    ['False positives', count((o) => o.includes('It was me'))],
  ]

  return (
    <>
      <div className="tiles">
        {tiles.map(([label, value]) => (
          <div key={label} className="card tile">
            <p className="muted">{label}</p>
            <p className="big">{value}</p>
          </div>
        ))}
      </div>
      <RiskChart log={log} />
      <section className="card">
        <h2>Decision log</h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Day</th>
                <th>Receiver</th>
                <th>Amount (Rs)</th>
                <th>Risk</th>
                <th>Outcome</th>
              </tr>
            </thead>
            <tbody>
              {[...log].reverse().map((entry, i) => (
                <tr key={log.length - i}>
                  <td>{entry.day}</td>
                  <td>{entry.receiver}</td>
                  <td>{entry.amount.toLocaleString('en-IN')}</td>
                  <td>{entry.risk.toFixed(2)}</td>
                  <td>{entry.outcome}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
